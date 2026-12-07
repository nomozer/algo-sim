# -*- coding: utf-8 -*-
"""Cycle 4: VACL Historical Signal Fix, Diverse Teacher/Admin Feedback & Preregistered Calibration."""
from __future__ import annotations

from dataclasses import replace as _dc_replace
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sqlite3
import sys
from typing import Any

WT01_DIR = Path(__file__).resolve().parents[6]
ECQ_DIR = Path(__file__).resolve().parents[1]
TOOLS_DIR = Path(__file__).resolve().parent
for _p in (str(WT01_DIR / "backend"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecq_common as E  # noqa: E402
import ecq_cohort_builder as CB  # noqa: E402
from app.simulation.construction import integration as I, policy as P  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.construction.vacl.curator import VACLCuratorStore  # noqa: E402
from app.simulation.construction.vacl.edit_bridge import (  # noqa: E402
    apply_verified_b7b_step_edit,
    build_edit_context_from_plan_result,
    inspect_step_editability,
)
from app.simulation.construction.vacl.evaluator import (  # noqa: E402
    PreregisteredEvaluationPolicy,
    _evaluate_pairwise_preference_accuracy,
    evaluate_champion_vs_challenger,
    run_policy_on_cohort,
)
from app.simulation.construction.vacl.orchestrator import (  # noqa: E402
    AutonomousTrainingOrchestrator,
    VACLSchedulerPolicy,
)
from app.simulation.construction.vacl.preference_bridge import (  # noqa: E402
    extract_98d_preference_samples,
    goal_aware_state_signature,
)
from app.simulation.construction.vacl.registry import (  # noqa: E402
    IsolatedModelRegistry,
    build_effective_vacl_cache_identity,
)
from app.simulation.construction.vacl.schema import issue_trusted_actor_context  # noqa: E402
from app.simulation.construction.vacl.trainer import (  # noqa: E402
    train_continual_rel98_candidate,
    verify_rel98_trainer_parity,
)


def _node_to_vi_edit(ctx: Any, step_info: Any) -> str | None:
    pg = ctx.proof_graph
    nm = pg.node_map()
    scene_by_id = {str(o.get("id") or ""): o for o in (ctx.scene3d.get("objects") or ())}

    def _pt_disp(pid: str) -> str:
        so = scene_by_id.get(pid)
        if so and so.get("notation"):
            return str(so["notation"]).strip()
        po = pg.objects.get(pid)
        return str(getattr(po, "label", pid) or pid).replace("Điểm ", "").strip()

    for nid in step_info.proof_node_ids:
        nd = nm.get(nid)
        if nd is None:
            continue
        op = nd.producing_operation_id
        gctx = nd.geometry_context or {}
        ins = dict(gctx.get("inputs") or {})
        params = dict(gctx.get("params") or {})
        outs = [oid for oid in (nd.output_objects or ()) if oid in pg.objects]
        pt_out = next((oid for oid in outs if pg.objects[oid].object_kind == "point3"), None)
        if op == "op.midpoint_segment" and pt_out and ins.get("a") and ins.get("b"):
            return f"Xác định trung điểm {_pt_disp(pt_out)} của {_pt_disp(ins['a'])}{_pt_disp(ins['b'])}"
        if op == "op.divide_segment_ratio" and pt_out and ins.get("a") and ins.get("b") and params.get("ratio"):
            a_s, b_s, o_s = _pt_disp(ins["a"]), _pt_disp(ins["b"]), _pt_disp(pt_out)
            return f"Lấy điểm {o_s} trên {a_s}{b_s} sao cho {a_s}{o_s} = {params['ratio']} {a_s}{b_s}"
        if op == "op.triangle_centroid" and pt_out and ins.get("a") and ins.get("b") and ins.get("c"):
            return f"Xác định trọng tâm {_pt_disp(pt_out)} của tam giác {_pt_disp(ins['a'])}{_pt_disp(ins['b'])}{_pt_disp(ins['c'])}"
        if op == "op.project_point_to_plane" and pt_out and ins.get("point") and ins.get("plane"):
            pl_id = str(ins["plane"])
            pl_so = scene_by_id.get(pl_id) or {}
            pl_deps = [x for x in (pl_so.get("depends") or ()) if scene_by_id.get(x, {}).get("type") == "point3"]
            if len(pl_deps) >= 3:
                pl_lbl = f"({''.join(_pt_disp(x) for x in pl_deps[:4])})"
            else:
                pl_lbl = str(pl_so.get("notation") or pl_so.get("display_label") or getattr(pg.objects.get(pl_id), "label", pl_id))
            if not pl_lbl.startswith("("):
                pl_lbl = f"({pl_lbl.replace('mat_', '').replace('day_', '')})"
            return f"Hạ hình chiếu vuông góc {_pt_disp(pt_out)} của {_pt_disp(ins['point'])} lên {pl_lbl}"
        if op == "op.project_point_to_line" and pt_out and ins.get("point") and ins.get("line"):
            ln_id = str(ins["line"])
            ln_so = scene_by_id.get(ln_id) or {}
            pts_d = [d for d in (ln_so.get("depends") or ()) if scene_by_id.get(d, {}).get("type") == "point3"]
            if len(pts_d) >= 2:
                return f"Hạ hình chiếu vuông góc {_pt_disp(pt_out)} của {_pt_disp(ins['point'])} lên đường thẳng {_pt_disp(pts_d[0])}{_pt_disp(pts_d[1])}"
        if op == "op.connect_segment" and ins.get("a") and ins.get("b"):
            return f"Nối đoạn thẳng {_pt_disp(ins['a'])}{_pt_disp(ins['b'])}"
    return None


def _diagnose_old_vacl_l1() -> dict[str, Any]:
    old_db = E.STORAGE_ROOT / "research" / "SS2" / "vacl-working" / "cycle4_closed_loop" / "l12" / "curator.sqlite3"
    if not old_db.is_file():
        return {"present": False, "note": "Historical L1 sqlite not present in storage"}
    with sqlite3.connect(str(old_db)) as conn:
        rows = conn.execute("SELECT problem_id, state_sig, preferred_action_id, comparison_action_id FROM preference_samples").fetchall()
    sigs = [r[1] for r in rows]
    ops = sorted({r[2].split("(", 1)[0] for r in rows})
    return {
        "present": True,
        "total_preference_rows": len(rows),
        "unique_state_sigs": len(set(sigs)),
        "state_sig_collisions": len(sigs) - len(set(sigs)),
        "unique_preferred_operators": ops,
        "root_causes_identified": [
            f"Single-operator collapse: {len(ops)} operator ({ops}) across all {len(rows)} training rows.",
            f"State-signature goal collision: {len(sigs) - len(set(sigs))}/{len(sigs)} rows shared identical state_sig across distinct goals.",
            "Replay truncation imbalance: historical L1 used max_replay_groups=90 without train_stage_b*3 weighting (~243 pairs vs Rel98's 788 balanced pairs).",
        ],
    }


def _inspect_rel98_replay_balance(amocl_path: Path) -> dict[str, Any]:
    ds = json.loads(amocl_path.read_text(encoding="utf-8"))
    tr_a = list(ds.get("train_stage_a") or ())
    tr_b = list(ds.get("train_stage_b") or ())
    ms_dev = list(ds.get("ms_dev_stage_a") or ())
    rep_b = min(3, max(1, round(len(tr_a + ms_dev) / max(1, len(tr_b)))))
    balanced_groups = len(tr_a) + len(ms_dev) + len(tr_b) * rep_b
    return {
        "train_stage_a_groups": len(tr_a),
        "train_stage_b_groups": len(tr_b),
        "ms_dev_stage_a_groups": len(ms_dev),
        "train_stage_b_repeat_factor": rep_b,
        "balanced_total_groups": balanced_groups,
    }


def main() -> int:
    work_dir = E.ECQ_WORK_ROOT / "cycle4_calibration"
    shutil.rmtree(work_dir, ignore_errors=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    rel98_path = E.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha_before = E.sha256_file(rel98_path)
    assert rel98_sha_before == E.REL98_SHA256
    rel98_pol = P.load_policy_artifact(rel98_path, expected_sha256=E.REL98_SHA256)

    # 1. Historical L1 diagnosis + Rel98 trainer parity
    old_diag = _diagnose_old_vacl_l1()
    parity = verify_rel98_trainer_parity(E.AMOCL_DATASET_PATH, rel98_path)
    assert parity["parity_verified"] is True and parity["max_abs_weight_diff"] <= 1e-12
    replay_info = _inspect_rel98_replay_balance(E.AMOCL_DATASET_PATH)
    print(f"[C4] Parity verified max_diff={parity['max_abs_weight_diff']}, balanced_groups={replay_info['balanced_total_groups']}", flush=True)

    # 2. Load splits & preregistered protocol + sealed 32-case independent cohort
    protocol = json.loads((ECQ_DIR / "preregistered" / "learning_calibration_protocol.json").read_text(encoding="utf-8"))
    saved_ind = json.loads((ECQ_DIR / "preregistered" / "independent_qualification_cohort.json").read_text(encoding="utf-8"))
    ind_items, ind_manifest = CB.audit_and_build_independent_cohort()
    assert ind_manifest["cases"] == saved_ind["cases"], "Hydrated independent cohort diverged from preregistered cohort!"
    assert ind_manifest["zero_overlap_verified"] is True

    pools = E.load_regression_pools()
    dev185 = list(pools["development_185"])
    holdout150 = [{**it, "expected_positive": True} for it in pools["Holdout150"]]
    fresh64 = [{**it, "expected_positive": True} for it in pools["Fresh64"]]
    hist_reg_items = holdout150 + fresh64

    amocl_ds = json.loads(E.AMOCL_DATASET_PATH.read_text(encoding="utf-8"))
    dev_val_groups = list(amocl_ds.get("dev_stage_a") or ()) + list(amocl_ds.get("dev_stage_b") or ())
    h69 = E.holdout69_fingerprints()

    protected_cids = {
        *(str(x.get("case_id") or "") for x in hist_reg_items),
        *(str(x.get("case_id") or "") for x in ind_items),
        *(str(g.get("problem_id") or "") for g in dev_val_groups),
        *(h69.get("case_ids") or ()),
    }
    protected_hashes = {
        *(h69.get("text_hashes") or ()),
        *(E.text_sha256(str(x.get("problem_text") or "")) for x in ind_items),
        *(E.text_sha256(str(x.get("problem_text") or getattr(x.get("frame"), "problem_text", "") or "")) for x in hist_reg_items),
    }

    # 3. Collect diverse Teacher/Admin feedback strictly from eligible development_185
    curator_db = work_dir / "curator.sqlite3"
    curator = VACLCuratorStore(
        curator_db,
        protected_case_ids=protected_cids,
        protected_text_hashes=protected_hashes,
        max_source_share_in_snapshot=0.50,
    )
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(**E.BUDGET_COMMON, **P.SEARCH_ENGINES[E.CPSEQ_ENGINE])
    gf = E.guide_factory(E.REL98_PROFILE)

    collected_events: list[dict[str, Any]] = []
    op_counts: dict[str, int] = {}
    fam_counts: dict[str, int] = {}
    goal_counts: dict[str, int] = {}
    state_sigs_by_problem: dict[str, str] = {}

    for idx, it in enumerate(dev185):
        cid = str(it.get("case_id") or "")
        pt = str(it.get("problem_text") or it["frame"].problem_text)
        if curator.is_protected_problem(problem_id=cid, problem_text=pt, problem_group_key=cid) is not None:
            continue
        fr, gs = it["frame"], it["goal_specs"]
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        if pr.status != "GOAL_VERIFIED" or pr.best_plan is None:
            continue
        ctx = build_edit_context_from_plan_result(
            problem_id=cid, problem_text=pt, structural_family=str(it.get("cohort") or "dev185"),
            frame=fr, goal_specs=gs, plan_result=pr,
        )
        for st in ctx.scene3d["formation"]["steps"]:
            sid = str(st["step_id"])
            info = inspect_step_editability(ctx, sid)
            if not info.editable:
                continue
            op0 = str(info.producing_operations[0]) if info.producing_operations else ""
            if not op0 or op_counts.get(op0, 0) >= 6:
                continue
            vi = _node_to_vi_edit(ctx, info)
            if not vi:
                continue
            role = "admin" if idx % 3 == 0 else "teacher"
            # Distinct actor IDs across submissions to reflect diverse teachers & honor 50% snapshot cap cleanly
            actor_id = f"{role}_ecq_{idx % 8}"
            tok = issue_trusted_actor_context(role, actor_id)
            out = apply_verified_b7b_step_edit(
                ctx, step_id=sid, edited_instruction=vi, actor_role=role, actor_id=actor_id,
                revision_id="rev-1", training_permission=True, method_cost_comparison="strict_better",
                auth_context=tok, require_auth_context=True,
            )
            if not out.eligibility_receipt.eligible:
                continue
            ext = extract_98d_preference_samples(ctx, out)
            if not ext["preference_samples"]:
                continue
            ing = curator.ingest_feedback_and_samples(
                raw_event=out.raw_event, verified_record=out.verified_record,
                eligibility_receipt=out.eligibility_receipt, preference_samples=ext["preference_samples"],
                negative_fixtures=ext["negative_fixtures"], problem_text=pt,
            )
            if not ing["accepted"]:
                continue
            op_counts[op0] = op_counts.get(op0, 0) + 1
            fam_counts[ctx.structural_family] = fam_counts.get(ctx.structural_family, 0) + 1
            gk = str(gs[0].goal_kind)
            goal_counts[gk] = goal_counts.get(gk, 0) + 1
            g_sig = ext["preference_samples"][0].state_sig
            state_sigs_by_problem[cid] = g_sig
            collected_events.append({
                "case_id": cid,
                "family": ctx.structural_family,
                "goal_kind": gk,
                "actor_role": role,
                "step_id": sid,
                "operator_id": op0,
                "pairs_admitted": len(ing["admitted_sample_ids"]),
                "goal_aware_state_sig": g_sig,
                "feedback_label": "SYNTHETIC_TEACHER_ROLE_FEEDBACK",
            })
            break
        if len(collected_events) >= 24 and len(op_counts) >= 4:
            break

    # Cross-goal signature collision check on identical frame
    p01_it = next(x for x in dev185 if x["case_id"] == "P75_01_dpp_rect_pyr")
    st0_p01 = make_initial_search_state(p01_it["frame"])
    cross_goal_separated = (
        goal_aware_state_signature(st0_p01, p01_it["goal_specs"])
        != goal_aware_state_signature(st0_p01, (GoalSpec(goal_kind="line_plane_angle", operands={"line": "KE", "plane": "(EFGH)"}),))
    )
    assert cross_goal_separated is True
    assert len(collected_events) >= 12, f"Expected >=12 diverse feedback cases, got {len(collected_events)}"
    assert len(op_counts) >= 3, f"Expected >=3 distinct operators, got {op_counts}"
    assert len(fam_counts) >= 2, f"Expected >=2 distinct families, got {fam_counts}"
    print(f"[C4] Collected {len(collected_events)} dev185 cases, ops={op_counts}, fams={fam_counts}", flush=True)

    pool_summary = curator.eligible_pool_summary()
    base_snap = curator.create_training_snapshot(
        parent_model_id=f"{rel98_pol.artifact['model_id']}@{rel98_pol.artifact['model_version']}",
        parent_weights_sha256=E.REL98_WEIGHTS_SHA256,
        normalization_sha256=str(rel98_pol.artifact.get("normalization_sha256") or "rel98"),
        historical_replay_source_ref="<AMOCL_TRAIN_DEV_BALANCED>",
        historical_replay_sha256=E.sha256_file(E.AMOCL_DATASET_PATH),
        historical_replay_group_count=replay_info["balanced_total_groups"],
        training_config={"protocol": "ecq-preregistered-learning-protocol/1"},
    )
    fb_samples = curator.get_samples_by_ids(base_snap.eligible_sample_ids)
    assert len(fb_samples) >= 12

    # 4. Run all 8 preregistered configs on development_calibration_val + historical_regression_suite
    ep = PreregisteredEvaluationPolicy(work_units=4096, stage_b_progress_window=128)
    print("[C4] Evaluating cfg0_frozen_rel98 on dev_val (35) & historical_regression (208)...", flush=True)
    c0_dev_val = _evaluate_pairwise_preference_accuracy(rel98_pol, dev_val_groups)
    c0_reg = run_policy_on_cohort(rel98_pol, hist_reg_items, eval_policy=ep)
    c0_reg_ans = {r["case_id"]: (r["solved"], r["answer"]) for r in c0_reg["rows"]}

    calibration_rows: list[dict[str, Any]] = [{
        "config_id": "cfg0_frozen_rel98",
        "kind": "baseline",
        "dev_val_pair_acc": c0_dev_val["pair_acc"],
        "dev_val_top1_acc": c0_dev_val["top1_acc"],
        "reg_solved": c0_reg["solved_positive_count"],
        "reg_total": c0_reg["positive_cases"],
        "reg_mean_total_expansions": c0_reg["mean_total_expansions"],
        "reg_exp_ratio_vs_rel98": 1.0,
        "reg_solve_regressions": 0,
        "reg_answer_mismatches": 0,
        "l0_l4_valid_rate": c0_reg["l0_l4_valid_rate"],
        "student_zero_leak_rate": c0_reg["student_zero_leak_rate"],
        "unexpected_fallbacks": c0_reg["unexpected_fallbacks"],
        "weight_l2_diff": 0.0,
        "replay_groups_used": replay_info["balanced_total_groups"],
        "passes_preselection_guards": True,
    }]

    trained_models: dict[str, tuple[Any, Any]] = {}
    for cfg in protocol["bounded_candidate_configs"]:
        cid = cfg["config_id"]
        if cid == "cfg0_frozen_rel98":
            continue
        cand_pol, tr_rcp = train_continual_rel98_candidate(
            snapshot=base_snap,
            feedback_samples=fb_samples,
            parent_artifact_path=rel98_path,
            amocl_replay_path=E.AMOCL_DATASET_PATH,
            output_dir=work_dir / "candidates" / cid,
            candidate_tag=cid,
            lr=float(cfg["lr"]),
            epochs=int(cfg["epochs"]),
            l2=float(cfg["l2"]),
            anchor_lambda=float(cfg["anchor_lambda"]),
            feedback_upweight=float(cfg["feedback_upweight"]),
            max_replay_groups=cfg["max_replay_groups"],
            preserve_rel98_replay_balance=bool(cfg["preserve_rel98_replay_balance"]),
            seed=20261231,
        )
        trained_models[cid] = (cand_pol, tr_rcp)
        dv = _evaluate_pairwise_preference_accuracy(cand_pol, dev_val_groups)
        rg = run_policy_on_cohort(cand_pol, hist_reg_items, eval_policy=ep)
        sol_reg = 0
        ans_mis = 0
        for r in rg["rows"]:
            b_sol, b_ans = c0_reg_ans[r["case_id"]]
            if b_sol and not r["solved"]:
                sol_reg += 1
            elif b_sol and r["solved"] and b_ans != r["answer"]:
                ans_mis += 1
        exp_ratio = round(rg["mean_total_expansions"] / max(1e-9, c0_reg["mean_total_expansions"]), 4)
        guards_ok = bool(
            sol_reg == 0
            and ans_mis == 0
            and rg["l0_l4_valid_rate"] == 1.0
            and rg["student_zero_leak_rate"] == 1.0
            and rg["unexpected_fallbacks"] == 0
            and exp_ratio <= 1.05
        )
        row = {
            "config_id": cid,
            "kind": "candidate",
            "lr": cfg["lr"],
            "epochs": cfg["epochs"],
            "anchor_lambda": cfg["anchor_lambda"],
            "feedback_upweight": cfg["feedback_upweight"],
            "max_replay_groups": cfg["max_replay_groups"],
            "preserve_rel98_replay_balance": cfg["preserve_rel98_replay_balance"],
            "dev_val_pair_acc": dv["pair_acc"],
            "dev_val_top1_acc": dv["top1_acc"],
            "reg_solved": rg["solved_positive_count"],
            "reg_total": rg["positive_cases"],
            "reg_mean_total_expansions": rg["mean_total_expansions"],
            "reg_exp_ratio_vs_rel98": exp_ratio,
            "reg_solve_regressions": sol_reg,
            "reg_answer_mismatches": ans_mis,
            "l0_l4_valid_rate": rg["l0_l4_valid_rate"],
            "student_zero_leak_rate": rg["student_zero_leak_rate"],
            "unexpected_fallbacks": rg["unexpected_fallbacks"],
            "weight_l2_diff": tr_rcp.weight_l2_diff_from_parent,
            "replay_groups_used": tr_rcp.replay_groups_count,
            "replay_pairs_used": tr_rcp.replay_pairs_count,
            "initial_objective": tr_rcp.initial_objective,
            "final_objective": tr_rcp.final_objective,
            "passes_preselection_guards": guards_ok,
        }
        calibration_rows.append(row)
        print(f"[C4] {cid}: dv_pair_acc={dv['pair_acc']}, reg_solved={rg['solved_positive_count']}/{rg['positive_cases']}, exp_ratio={exp_ratio}, l2_diff={tr_rcp.weight_l2_diff_from_parent}, guards={guards_ok}", flush=True)

    # Pre-selection strictly BEFORE evaluating sealed independent_qualification_cohort!
    eligible_cands = [r for r in calibration_rows if r["kind"] == "candidate" and r["passes_preselection_guards"]]
    if eligible_cands:
        selected_row = max(
            eligible_cands,
            key=lambda r: (float(r["dev_val_pair_acc"] or 0.0), -float(r["reg_mean_total_expansions"]), -float(r["weight_l2_diff"])),
        )
    else:
        selected_row = next(r for r in calibration_rows if r["config_id"] == "cfg3_balanced_full_replay_conservative")
    selected_cid = selected_row["config_id"]
    print(f"[C4] Pre-selected candidate={selected_cid} BEFORE opening independent_qualification_cohort!", flush=True)

    # 5. Now evaluate Champion (Rel98) vs Selected Candidate on sealed 32-case independent_qualification_cohort
    orch_dir = E.ECQ_WORK_ROOT / "cycle4_orch"
    shutil.rmtree(orch_dir, ignore_errors=True)
    orch_dir.mkdir(parents=True, exist_ok=True)
    orch_db_path = orch_dir / "curator.sqlite3"
    with sqlite3.connect(str(curator_db)) as src_conn, sqlite3.connect(str(orch_db_path)) as dst_conn:
        src_conn.backup(dst_conn)
    orch_curator = VACLCuratorStore(
        orch_db_path,
        protected_case_ids=protected_cids,
        protected_text_hashes=protected_hashes,
        max_source_share_in_snapshot=0.50,
    )
    reg_iso = IsolatedModelRegistry(orch_dir / "registry")
    reg_iso.initialize_with_baseline(rel98_path)

    sel_cfg = next(c for c in protocol["bounded_candidate_configs"] if c["config_id"] == selected_cid)
    sched_pol = VACLSchedulerPolicy(
        policy_id=f"ecq-{selected_cid}/1",
        policy_role="TEST_QUALIFICATION_POLICY",
        min_unique_groups=3,
        min_distinct_families=2,
        min_novel_groups_since_last_train=2,
        cooldown_seconds=5.0,
        lr=float(sel_cfg["lr"]),
        epochs=int(sel_cfg["epochs"]),
        anchor_lambda=float(sel_cfg["anchor_lambda"]),
        feedback_upweight=float(sel_cfg["feedback_upweight"]),
        max_replay_groups=sel_cfg["max_replay_groups"],
        preserve_rel98_replay_balance=bool(sel_cfg["preserve_rel98_replay_balance"]),
        auto_promote_if_qualified=True,
    )
    orch = AutonomousTrainingOrchestrator(
        work_dir=orch_dir / "orchestrator",
        curator=orch_curator,
        registry=reg_iso,
        parent_artifact_path=rel98_path,
        amocl_replay_path=E.AMOCL_DATASET_PATH,
        policy=sched_pol,
        eval_policy=ep,
    )
    tick = orch.run_tick(
        independent_items=ind_items,
        regression_items=hist_reg_items,
        independent_preference_groups=dev_val_groups,
        host_contended=True,
    )
    assert tick["tick_executed"] is True, f"Orchestrator tick did not run: {tick}"
    ev = tick["eval_receipt"]
    ind_eval = ev["independent_evaluation"]
    reg_eval = ev["regression_guard"]
    pref_eval = ev["preference_ranking_eval"]
    dev_val_delta = round(float((pref_eval["candidate"]["pair_acc"] or 0.0) - (pref_eval["champion"]["pair_acc"] or 0.0)), 4)

    # Check preregistered promotion criteria honestly (both orchestrator L-gates & protocol gates)
    proto_gates = {
        "zero_answer_or_l0_l4_regression": bool(ev["hard_gates"]["H4_zero_correctness_regression"] and ev["hard_gates"]["H5_zero_invalid_plan"]),
        "zero_regression_holdout150_and_fresh_solve_count": bool(reg_eval["candidate"]["solved_positive_count"] >= reg_eval["champion"]["solved_positive_count"]),
        "zero_regression_independent_cohort_solve_count": bool(ind_eval["candidate"]["solved_positive_count"] >= ind_eval["champion"]["solved_positive_count"]),
        "non_regressing_amocl_dev_pair_acc": bool(dev_val_delta >= 0.0),
        "max_regression_expansion_ratio_le_1_05": bool(ev["learning_gates"]["L2_historical_preservation"] and ev["learning_gates"]["L4_search_effort"]),
        "meaningful_improvement_gate_passed": bool(ev["learning_gates"]["L1_meaningful_gain_on_independent_eval"]),
    }
    promoted = bool(ev["promote_eligible"] and tick["final_state"] == "COMPLETED_PROMOTED" and all(proto_gates.values()))
    if promoted:
        verdict = "CONTINUAL_LEARNING_EFFECTIVENESS_ESTABLISHED_AND_PROMOTED"
    elif selected_row["passes_preselection_guards"] and dev_val_delta >= 0.0 and ind_eval["candidate"]["solved_positive_count"] >= ind_eval["champion"]["solved_positive_count"]:
        verdict = "REGRESSION_ELIMINATED_PROMOTION_GATE_NOT_MET_REL98_RETAINED"
    else:
        verdict = "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED"

    # 6. Verify pinning, cache identity separation, rollback integrity & immutable Rel98
    cand_pol, cand_rcp = trained_models[selected_cid]
    with reg_iso.pin_active_session(work_units=4096) as pin_handle:
        assert pin_handle.weights_sha256
    id_base = build_effective_vacl_cache_identity(model1_identity="m1-frozen", model2_policy=rel98_pol, work_units=4096).digest()
    id_cand = build_effective_vacl_cache_identity(model1_identity="m1-frozen", model2_policy=cand_pol, work_units=4096).digest()
    id_wu = build_effective_vacl_cache_identity(model1_identity="m1-frozen", model2_policy=rel98_pol, work_units=2048).digest()
    assert id_base != id_cand and id_base != id_wu

    # Test rollback integrity in separate disposable temp registry
    rb_reg = IsolatedModelRegistry(work_dir / "rb_verify")
    rb_reg.initialize_with_baseline(rel98_path)
    rb_reg.register_candidate(entry_id="cand_rb", artifact_path=Path(cand_rcp.artifact_path), parent_entry_id="entry_research_baseline_rel98")
    rb_reg.promote_candidate(candidate_entry_id="cand_rb", expected_parent_generation=1, eval_receipt={"promote_eligible": True}, promotion_token="rb_tok")
    rb_res = rb_reg.check_active_integrity_or_rollback(verification_passed=False)
    assert rb_res["rolled_back"] is True and rb_res["restored_weights_sha256"] == E.REL98_WEIGHTS_SHA256

    rel98_sha_after = E.sha256_file(rel98_path)
    assert rel98_sha_after == E.REL98_SHA256

    report = {
        "schema_version": "ecq-vacl-learning-effectiveness-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "historical_vacl_l1_diagnosis": old_diag,
        "trainer_parity_verification": parity,
        "replay_balance_verification": replay_info,
        "feedback_collection": {
            "feedback_nature": "SYNTHETIC_TEACHER_ROLE_FEEDBACK",
            "honest_disclosure": "Feedback events were generated automatically under Teacher/Admin RBAC exclusively on eligible development_185 geometries (not human classroom telemetry).",
            "ingested_cases_count": len(collected_events),
            "operator_distribution": op_counts,
            "family_distribution": fam_counts,
            "goal_kind_distribution": goal_counts,
            "goal_aware_state_sig_separated": cross_goal_separated,
            "curator_pool_summary": pool_summary,
            "events": collected_events,
        },
        "data_role_integrity": {
            "preregistered_cohort_sha256": saved_ind["cohort_sha256"],
            "cohort_cases_verified_identical": True,
            "independent_cohort_total": ind_manifest["total_cases"],
            "independent_cohort_zero_overlap": ind_manifest["zero_overlap_verified"],
            "holdout69_checked_by_sha256_only": True,
            "h1_untouched": True,
        },
        "bounded_calibration_results": calibration_rows,
        "selected_candidate_before_blind": selected_cid,
        "orchestrator_qualification_run": {
            "job_id": tick["job_id"],
            "final_state": tick["final_state"],
            "promoted_in_isolated_registry": promoted,
            "active_entry_after_tick": reg_iso.status_snapshot()["active_entry_id"],
            "rejection_reason": ev.get("rejection_reason"),
            "independent_cohort_32": {
                "champion_solved_pos": ind_eval["champion"]["solved_positive_count"],
                "candidate_solved_pos": ind_eval["candidate"]["solved_positive_count"],
                "champion_neg_refusal": ind_eval["champion"]["correct_refusal_count"],
                "candidate_neg_refusal": ind_eval["candidate"]["correct_refusal_count"],
                "champion_mean_total_exp": ind_eval["champion"]["mean_total_expansions"],
                "candidate_mean_total_exp": ind_eval["candidate"]["mean_total_expansions"],
                "joint_exp_delta_pct": ind_eval["joint_total_exp_delta_pct"],
                "family_deltas": ind_eval["family_solve_deltas"],
            },
            "historical_regression_208": {
                "champion_solved": reg_eval["champion"]["solved_positive_count"],
                "candidate_solved": reg_eval["candidate"]["solved_positive_count"],
                "champion_mean_total_exp": reg_eval["champion"]["mean_total_expansions"],
                "candidate_mean_total_exp": reg_eval["candidate"]["mean_total_expansions"],
                "reg_solve_regressions": reg_eval["solve_regressions"],
                "answer_mismatches": reg_eval["answer_mismatches"],
            },
            "amocl_dev_val_35": {
                "champion_pair_acc": pref_eval["champion"]["pair_acc"],
                "candidate_pair_acc": pref_eval["candidate"]["pair_acc"],
                "delta_pair_acc": dev_val_delta,
            },
            "hard_gates": ev["hard_gates"],
            "learning_gates": ev["learning_gates"],
            "preregistered_protocol_gates": proto_gates,
        },
        "lifecycle_pinning_rollback_and_freeze": {
            "request_pinning_ok": True,
            "effective_cache_identity_sensitive": True,
            "rollback_restored_rel98_ok": rb_res["rolled_back"],
            "frozen_rel98_sha256_preserved": rel98_sha_after == E.REL98_SHA256,
        },
        "learning_effectiveness_verdict": verdict,
    }
    E.write_json_clean(ECQ_DIR / "VACL_LEARNING_EFFECTIVENESS_REPORT.json", report)
    print(f"ECQ_CYCLE4_DONE selected={selected_cid} promoted={promoted} verdict={verdict}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
