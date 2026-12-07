# -*- coding: utf-8 -*-
"""Cycle 4: VACL Eligibility Clarification, Adam Replay Shock Diagnosis & Bounded Saturation Audit."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
WT01_DIR = TOOLS_DIR.parents[5]
for _p in (str(WT01_DIR / "backend"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ucp_common as U  # noqa: E402
import ecq_cohort_builder as CB  # noqa: E402
import run_ecq_cycle4_learning_qualification as EC4  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.evaluator import (  # noqa: E402
    PreregisteredEvaluationPolicy,
    _evaluate_pairwise_preference_accuracy,
    run_policy_on_cohort,
)
from app.simulation.construction.vacl.preference_bridge import extract_98d_preference_samples  # noqa: E402
from app.simulation.construction.vacl.schema import issue_trusted_actor_context  # noqa: E402
from app.simulation.construction.vacl.trainer import (  # noqa: E402
    train_continual_rel98_candidate,
    verify_rel98_trainer_parity,
)


def main() -> int:
    work_dir = U.UCP_WORK_ROOT / "vacl_diag"
    shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    rel98_path = U.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = U.sha256_file(rel98_path)
    assert rel98_sha == U.REL98_SHA256
    rel98_pol = P.load_policy_artifact(rel98_path, expected_sha256=U.REL98_SHA256)

    # 1. Verify Rel98 trainer bit-exact parity remains intact after trainer.py optimizer_mode addition
    parity = verify_rel98_trainer_parity(U.AMOCL_DATASET_PATH, rel98_path)
    assert parity["parity_verified"] is True and parity["max_abs_weight_diff"] <= 1e-12

    # 2. Load protected sets + strictly disjoint development_185 partition
    pools = U.load_regression_pools()
    dev185 = list(pools["development_185"])
    holdout150 = [{**it, "expected_positive": True} for it in pools["Holdout150"]]
    fresh64 = [{**it, "expected_positive": True} for it in pools["Fresh64"]]
    hist_reg_items = holdout150 + fresh64
    _, ind_manifest = CB.audit_and_build_independent_cohort()
    ecq32_cids = {str(r.get("case_id") or "") for r in ind_manifest["cases"]}
    amocl_ds = json.loads(U.AMOCL_DATASET_PATH.read_text(encoding="utf-8"))
    dev_val_groups = list(amocl_ds.get("dev_stage_a") or ()) + list(amocl_ds.get("dev_stage_b") or ())
    h69 = U.holdout69_fingerprints()

    protected_cids = {
        *(str(x.get("case_id") or "") for x in hist_reg_items),
        *ecq32_cids,
        *(str(g.get("problem_id") or "") for g in dev_val_groups),
        *(h69.get("case_ids") or ()),
    }
    protected_hashes = {
        *(h69.get("text_hashes") or ()),
        *(U.text_sha256(str(x.get("problem_text") or getattr(x.get("frame"), "problem_text", "") or "")) for x in hist_reg_items),
    }

    # Split non-protected development_185 deterministically into train_feedback (70%) and blind_dev_eval (30%)
    eligible_dev = [
        it for it in dev185
        if str(it.get("case_id") or "") not in protected_cids
        and U.text_sha256(str(it.get("problem_text") or it["frame"].problem_text)) not in protected_hashes
    ]
    train_dev = [it for idx, it in enumerate(eligible_dev) if idx % 10 < 7]
    blind_dev = [{**it, "expected_positive": True} for idx, it in enumerate(eligible_dev) if idx % 10 >= 7]

    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(**U.BUDGET_COMMON, **P.SEARCH_ENGINES[U.CPSEQ_ENGINE])
    gf_rel98 = U.guide_factory(U.REL98_PROFILE)
    ep = PreregisteredEvaluationPolicy(work_units=4096, stage_b_progress_window=128)

    # 3. Measure Rel98 baseline saturation on train_dev + blind_dev + dev_val_groups + hist_reg_items
    rel98_blind = run_policy_on_cohort(rel98_pol, blind_dev, eval_policy=ep)
    rel98_dev_val = _evaluate_pairwise_preference_accuracy(rel98_pol, dev_val_groups)
    rel98_reg = run_policy_on_cohort(rel98_pol, hist_reg_items, eval_policy=ep)

    # Measure genuine non-saturated weakness signals on train_dev under Rel98
    saturation_details: list[dict[str, Any]] = []
    curator = VACLCuratorStore(
        work_dir / "curator.sqlite3",
        protected_case_ids=protected_cids,
        protected_text_hashes=protected_hashes,
        max_source_share_in_snapshot=0.50,
    )
    op_counts: dict[str, int] = {}
    feedback_cases = 0
    invalid_neg_captured = 0
    non_saturated_cases = 0

    for idx, it in enumerate(train_dev):
        cid = str(it.get("case_id") or "")
        pt = str(it.get("problem_text") or it["frame"].problem_text)
        fr, gs = it["frame"], it["goal_specs"]
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf_rel98())
        solved = pr.status == "GOAL_VERIFIED" and pr.best_plan is not None
        has_room = (not solved) or (len(pr.plans) >= 2 and getattr(pr.best_plan, "total_work_units", 0) > 0)
        if not solved:
            non_saturated_cases += 1
        saturation_details.append({"case_id": cid, "solved": solved, "plan_count": len(pr.plans)})
        if not solved:
            continue
        ctx = build_edit_context_from_plan_result(
            problem_id=cid, problem_text=pt, structural_family=str(it.get("cohort") or "dev185"),
            frame=fr, goal_specs=gs, plan_result=pr,
        )
        # Capture 1 invalid sample once to confirm explicit VERIFIED_INVALID flags in eligibility & extraction pipeline
        if invalid_neg_captured == 0:
            pts_list = [str(p) for p in sorted(getattr(fr, "points", None) or ()) if str(p).isalpha()]
            for st in ctx.scene3d["formation"]["steps"]:
                info = inspect_step_editability(ctx, str(st["step_id"]))
                if info.editable and len(pts_list) >= 2:
                    tgt_pt = next((str(x) for x in (info.target_ids or ()) if len(str(x)) == 1 and str(x).isalpha()), pts_list[0])
                    pair_pts = [p for p in pts_list if p != tgt_pt][:2]
                    if len(pair_pts) < 2:
                        pair_pts = pts_list[:2]
                    inv_instr = f"Xác định trung điểm I của {pair_pts[0]}{pair_pts[1]}"
                    tok = issue_trusted_actor_context("teacher", "t_diag_inv")
                    out_inv = apply_verified_b7b_step_edit(
                        ctx, step_id=str(st["step_id"]), edited_instruction=inv_instr,
                        actor_role="teacher", actor_id="t_diag_inv", revision_id=ctx.revision_id, training_permission=True,
                        auth_context=tok, require_auth_context=True,
                    )
                    if out_inv.verified_record.classification == "VERIFIED_INVALID":
                        assert out_inv.eligibility_receipt.eligible is False
                        assert out_inv.eligibility_receipt.preference_training_eligible is False
                        assert out_inv.eligibility_receipt.negative_validation_eligible is True
                        assert out_inv.eligibility_receipt.diagnostic_storage_eligible is True
                        ext_inv = extract_98d_preference_samples(ctx, out_inv)
                        assert ext_inv["preference_samples"] == [] and len(ext_inv["negative_fixtures"]) == 1
                        invalid_neg_captured += 1
                        break

        if feedback_cases >= 24 and len(op_counts) >= 4:
            continue
        for st in ctx.scene3d["formation"]["steps"]:
            sid = str(st["step_id"])
            info = inspect_step_editability(ctx, sid)
            if not info.editable:
                continue
            op0 = str(info.producing_operations[0]) if info.producing_operations else ""
            if not op0 or op_counts.get(op0, 0) >= 6:
                continue
            vi = EC4._node_to_vi_edit(ctx, info)
            if not vi:
                continue
            role = "admin" if idx % 3 == 0 else "teacher"
            actor_id = f"{role}_ucp_{idx % 8}"
            tok = issue_trusted_actor_context(role, actor_id)
            out = apply_verified_b7b_step_edit(
                ctx, step_id=sid, edited_instruction=vi, actor_role=role, actor_id=actor_id,
                revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better",
                auth_context=tok, require_auth_context=True,
            )
            if not (out.eligibility_receipt.eligible and out.eligibility_receipt.preference_training_eligible):
                continue
            ext = extract_98d_preference_samples(ctx, out)
            if not ext["preference_samples"]:
                continue
            ing = curator.ingest_feedback_and_samples(
                raw_event=out.raw_event, verified_record=out.verified_record,
                eligibility_receipt=out.eligibility_receipt, preference_samples=ext["preference_samples"],
                negative_fixtures=ext["negative_fixtures"], problem_text=pt,
            )
            if ing["accepted"]:
                op_counts[op0] = op_counts.get(op0, 0) + 1
                feedback_cases += 1
                break

    snap = curator.create_training_snapshot(
        parent_model_id=f"{rel98_pol.artifact['model_id']}@{rel98_pol.artifact['model_version']}",
        parent_weights_sha256=U.REL98_WEIGHTS_SHA256,
        normalization_sha256=str(rel98_pol.artifact.get("normalization_sha256") or "rel98"),
        historical_replay_source_ref="<AMOCL_TRAIN_DEV_BALANCED>",
        historical_replay_sha256=U.sha256_file(U.AMOCL_DATASET_PATH),
        historical_replay_group_count=0,
        training_config={"protocol": "ucp-vacl-diagnosis/1"},
    )
    fb_samples = curator.get_samples_by_ids(snap.eligible_sample_ids)

    # 4. Run 1 Adam vs 1 Proximal-Anchored qualification experiment (strictly bounded, NEVER on Fresh56/Holdout150 as blind set, NEVER H-1)
    adam_pol, adam_rcp = train_continual_rel98_candidate(
        snapshot=snap, feedback_samples=fb_samples, parent_artifact_path=rel98_path,
        amocl_replay_path=U.AMOCL_DATASET_PATH, output_dir=work_dir / "cand_adam",
        candidate_tag="diag_adam_e12", lr=0.012, epochs=12, l2=1e-3, anchor_lambda=0.02,
        feedback_upweight=2.0, max_replay_groups=None, preserve_rel98_replay_balance=True,
        optimizer_mode="adam",
    )
    adam_dv = _evaluate_pairwise_preference_accuracy(adam_pol, dev_val_groups)

    prox_pol, prox_rcp = train_continual_rel98_candidate(
        snapshot=snap, feedback_samples=fb_samples, parent_artifact_path=rel98_path,
        amocl_replay_path=U.AMOCL_DATASET_PATH, output_dir=work_dir / "cand_prox",
        candidate_tag="ucp_proximal_anchored", lr=0.05, epochs=8, l2=1e-3, anchor_lambda=0.5,
        feedback_upweight=2.0, max_replay_groups=None, preserve_rel98_replay_balance=True,
        optimizer_mode="proximal_anchored",
    )
    prox_dv = _evaluate_pairwise_preference_accuracy(prox_pol, dev_val_groups)
    prox_blind = run_policy_on_cohort(prox_pol, blind_dev, eval_policy=ep)
    prox_reg = run_policy_on_cohort(prox_pol, hist_reg_items, eval_policy=ep)

    rel98_reg_ans = {r["case_id"]: (r["solved"], r["answer"]) for r in rel98_reg["rows"]}
    reg_sol_regress = 0
    reg_ans_mismatch = 0
    for r in prox_reg["rows"]:
        bs, ba = rel98_reg_ans[r["case_id"]]
        if bs and not r["solved"]:
            reg_sol_regress += 1
        elif bs and r["solved"] and ba != r["answer"]:
            reg_ans_mismatch += 1

    blind_solved_delta = prox_blind["solved_positive_count"] - rel98_blind["solved_positive_count"]
    exp_ratio_blind = round(prox_blind["mean_total_expansions"] / max(1e-9, rel98_blind["mean_total_expansions"]), 4)
    exp_ratio_reg = round(prox_reg["mean_total_expansions"] / max(1e-9, rel98_reg["mean_total_expansions"]), 4)

    # Strict preregistered promotion gate: zero regressions on solved historical cases + retain/improve dev_val + genuine blind solved/expansion improvement (e.g., solved_delta >= 2 or exp_ratio <= 0.90)
    gate_zero_reg = (reg_sol_regress == 0 and reg_ans_mismatch == 0)
    gate_no_forget = prox_dv["pair_acc"] >= rel98_dev_val["pair_acc"]
    gate_real_gain = (blind_solved_delta >= 2) or (blind_solved_delta >= 0 and exp_ratio_blind <= 0.90)
    qualified = bool(gate_zero_reg and gate_no_forget and gate_real_gain)
    verdict = "CONTINUAL_LEARNING_EFFECTIVENESS_ESTABLISHED" if qualified else "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED"

    out_doc = {
        "schema_version": "ucp-vacl-diagnosis-and-qualification/1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "parity_check": parity,
        "frozen_rel98_sha256_verified": U.sha256_file(rel98_path) == U.REL98_SHA256,
        "cohort_isolation": {
            "eligible_non_protected_dev185": len(eligible_dev),
            "train_dev_count": len(train_dev),
            "blind_dev_count": len(blind_dev),
            "hist_regression_count": len(hist_reg_items),
            "dev_val_pair_count": len(dev_val_groups),
            "h1_untouched": True,
            "fresh_and_holdout_excluded_from_training": True,
        },
        "rel98_saturation_audit": {
            "train_dev_total": len(train_dev),
            "train_dev_unsolved_under_rel98": non_saturated_cases,
            "train_dev_solved_rate": round((len(train_dev) - non_saturated_cases) / max(1, len(train_dev)), 4),
            "blind_dev_solved": f"{rel98_blind['solved_positive_count']}/{rel98_blind['positive_cases']}",
            "blind_dev_mean_expansions": rel98_blind["mean_total_expansions"],
            "hist_reg_solved": f"{rel98_reg['solved_positive_count']}/{rel98_reg['positive_cases']}",
            "hist_reg_mean_expansions": rel98_reg["mean_total_expansions"],
        },
        "root_cause_comparison": {
            "frozen_rel98": {
                "dev_val_pair_acc": rel98_dev_val["pair_acc"],
                "dev_val_top1_acc": rel98_dev_val["top1_acc"],
            },
            "adam_zero_moment_reset": {
                "dev_val_pair_acc": adam_dv["pair_acc"],
                "dev_val_top1_acc": adam_dv["top1_acc"],
                "weight_l2_diff": adam_rcp.weight_l2_diff_from_parent,
                "root_cause_note": "Adam initialized (mw, vw) = (0, 0) from w_parent, producing first-step unit-sign jumps (+/-lr) on all 98 coordinates across full replay and erasing Rel98 calibration scale.",
            },
            "proximal_anchored_sgd": {
                "dev_val_pair_acc": prox_dv["pair_acc"],
                "dev_val_top1_acc": prox_dv["top1_acc"],
                "weight_l2_diff": prox_rcp.weight_l2_diff_from_parent,
                "blind_dev_solved": f"{prox_blind['solved_positive_count']}/{prox_blind['positive_cases']}",
                "blind_dev_mean_expansions": prox_blind["mean_total_expansions"],
                "blind_dev_exp_ratio_vs_rel98": exp_ratio_blind,
                "hist_reg_solved": f"{prox_reg['solved_positive_count']}/{prox_reg['positive_cases']}",
                "hist_reg_exp_ratio_vs_rel98": exp_ratio_reg,
                "hist_reg_solve_regressions": reg_sol_regress,
                "hist_reg_answer_mismatches": reg_ans_mismatch,
            },
        },
        "eligibility_clarification_verified": {
            "teacher_verified_invalid_captured_neg_fixtures": invalid_neg_captured,
            "verified_invalid_eligible_flag": False,
            "verified_invalid_preference_training_eligible": False,
            "verified_invalid_negative_validation_eligible": True,
            "verified_invalid_diagnostic_storage_eligible": True,
        },
        "gates": {
            "zero_regression_on_historical": gate_zero_reg,
            "no_dev_val_forgetting": gate_no_forget,
            "genuine_blind_improvement": gate_real_gain,
            "blind_solved_delta": blind_solved_delta,
        },
        "verdict": verdict,
        "production_policy_unchanged": P.DEFAULT_MODEL2_POLICY_PROFILE,
        "vacl_mode_default": "off",
    }
    U.write_json_clean(work_dir / "diagnosis_and_qualification.json", out_doc)
    print(f"[UCP-VACL] rel98_dv={rel98_dev_val['pair_acc']} adam_dv={adam_dv['pair_acc']} (l2={adam_rcp.weight_l2_diff_from_parent:.4f}) prox_dv={prox_dv['pair_acc']} (l2={prox_rcp.weight_l2_diff_from_parent:.4f})")
    print(f"[UCP-VACL] train_dev_unsolved={non_saturated_cases}/{len(train_dev)} blind_rel98={rel98_blind['solved_positive_count']}/{rel98_blind['positive_cases']} ({rel98_blind['mean_total_expansions']}) vs prox={prox_blind['solved_positive_count']}/{prox_blind['positive_cases']} ({prox_blind['mean_total_expansions']})")
    print(f"[UCP-VACL] verdict={verdict}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
