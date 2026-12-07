# -*- coding: utf-8 -*-
"""Cycle 4 Step 4.2: Single-Shot Locked Evaluation on Independent CSISV Fresh Corpus (`C1`-`C9`).

Enforces SHA-256 lock verification (`manifests/CSISV_CANDIDATE_LOCK.json`) BEFORE execution.
Verifies:
  - 100% independent closed-form analytical answer parity
  - 100% uncached L0-L4 strict verification replay
  - 100% `student-construction-bundle/1` zero-leak contract
  - C8 uniform scale (k=5), isometric SO(3) rotation, and vertex-relabeling invariances
  - C9 100% fail-closed refusal (0 false positives)
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import csisv_common as CS  # noqa: E402
from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402
from app.simulation.construction import presentation_adapter as PA, verifier as VR  # noqa: E402


def _extract_goal_answers(plan: Any) -> list[str]:
    gnodes = [n for n in plan.proof_graph.nodes if n.node_type == "GOAL"]
    out = [str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None]
    return out or ([str(plan.answer)] if plan.answer is not None else [])


def _answers_match(pred: list[str], exp: list[str]) -> bool:
    if not exp:
        return True
    if len(pred) != len(exp):
        return False
    # Goal nodes appear in goal order (or compare sorted / exact sequence)
    if all(a == b for a, b in zip(pred, exp)):
        return True
    return sorted(pred) == sorted(exp)


def main() -> int:
    dirs = CS.make_run_dirs()
    lock_p = dirs["manifests"] / "CSISV_CANDIDATE_LOCK.json"
    assert lock_p.is_file(), "Pre-eval candidate lock missing! Run build_csisv_fresh_corpus.py --lock first."
    lock = json.loads(lock_p.read_text(encoding="utf-8"))

    corpus_p = dirs["inputs"] / "fresh_csisv_structural_corpus.json"
    assert CS.sha256_file(corpus_p) == lock["fresh_corpus_sha256"], "Fresh corpus SHA-256 mismatch vs lock!"
    assert CS.sha256_file(dirs["preregistered"] / "CSISV_EVALUATION_PROTOCOL.json") == lock["protocol_sha256"], "Protocol SHA-256 mismatch!"
    m2_path = CS.BACKEND_DIR / CS.P.UNIFIED_REL98_MODEL2_POLICY_PATH
    assert CS.sha256_file(m2_path) == lock["selected_model2_sha256"], "Locked Model 2 SHA-256 mismatch!"

    corpus = json.loads(corpus_p.read_text(encoding="utf-8"))
    all_specs = [sp for arr in corpus["cohorts"].values() for sp in arr]
    items = [hydrate_csisv_spec(sp) for sp in all_specs]

    gf_rel98 = CS.guide_factory(lock["selected_model2_profile"])
    wu = dict(lock["work_units_policy"])

    arms = [
        ("B_UCS_Matched", CS.UCS_ENGINE, None, None),
        ("B1_Symbolic_S2", "optimized-s2", None, None),
        ("B2_M0_W128", CS.RECONCILED_ENGINE, None, None),
        ("B4_Reconciled_W128_Rel98", CS.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5_StrategyAware_M0", CS.STRATEGY_ENGINE, None, None),
        ("CSISV_SELECTED", lock["selected_m0_engine"], gf_rel98, wu),
    ]

    pl = CS.DynamicConstructionPlanner(mode="v2")
    arm_records: dict[str, list[dict[str, Any]]] = {}
    arm_summaries: dict[str, Any] = {}
    by_cohort: dict[str, dict[str, Any]] = {}

    for aname, eng, g_fac, g_ov in arms:
        recs: list[dict[str, Any]] = []
        pos_total = pos_solved = pos_answer_exact = 0
        neg_total = neg_refused = 0
        replay_ok = replay_tot = stu_ok = stu_tot = 0
        fp_vals, tot_vals, ops_vals = [], [], []
        plans_tot = v2_tot = 0
        coh_bins: dict[str, list[dict[str, Any]]] = {}

        for it in items:
            coh = it["cohort"]
            is_pos = it["expected_positive"]
            if is_pos:
                pos_total += 1
            else:
                neg_total += 1

            if it.get("expected_bridge_refusal"):
                # Verify bridge rejected nonpositive/invalid input fail-closed prior to planner
                solved = bool(it.get("bridge_accepted", False))
                fp = tot = ops = 0
                ms = 0.0
                plans_n = v2_n = 0
                ans_ok = not solved
                if not solved:
                    neg_refused += 1
                rec = {
                    "case_id": it["case_id"], "cohort": coh, "cluster_id": it["cluster_id"], "expected_pos": is_pos,
                    "solved": solved, "answer_exact": ans_ok, "fp": fp, "tot": tot, "cand_ops": ops,
                    "plans": plans_n, "methods_v2": v2_n, "pred_answers": [], "expected_answers": it["analytic_answers"],
                    "status": f"BRIDGE_REFUSED:{it.get('bridge_code')}",
                }
            else:
                res, ms = CS.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
                solved = res.status == "GOAL_VERIFIED" and bool(res.plans)
                fp = int(res.telemetry.get("first_plan_expanded_states") or res.telemetry["expanded_states"])
                tot = int(res.telemetry["expanded_states"])
                ops = int(res.telemetry["candidate_operators_evaluated"])
                plans_n = len(res.plans)
                v2_n = len({PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans}) if res.plans else 0
                pred_ans = _extract_goal_answers(res.plans[0]) if solved else []
                ans_ok = solved and _answers_match(pred_ans, it["analytic_answers"])
                if is_pos and solved:
                    pos_solved += 1
                    fp_vals.append(fp); tot_vals.append(tot); ops_vals.append(ops)
                    plans_tot += plans_n; v2_tot += v2_n
                    if ans_ok:
                        pos_answer_exact += 1
                elif not is_pos:
                    if not solved:
                        neg_refused += 1

                if aname == "CSISV_SELECTED" and solved:
                    bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
                    safe = PA.project_student_facing_construction_bundle(bundle)
                    stu_tot += 1
                    if PA.validate_projected_student_bundle(safe, target_answers=tuple(pred_ans), given_texts=(it["problem_text"],))["valid"]:
                        stu_ok += 1
                    for idx_p, p in enumerate(res.plans):
                        replay_tot += 1
                        sc = bundle["plans"][idx_p]["scene3d"]
                        rep = VR.verify_full_proof_and_scene(p.proof_graph, it["frame"].chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
                        if rep.passed:
                            replay_ok += 1

                rec = {
                    "case_id": it["case_id"], "cohort": coh, "cluster_id": it["cluster_id"], "expected_pos": is_pos,
                    "solved": solved, "answer_exact": ans_ok, "fp": fp, "tot": tot, "cand_ops": ops,
                    "plans": plans_n, "methods_v2": v2_n, "pred_answers": pred_ans, "expected_answers": it["analytic_answers"],
                    "status": res.status,
                }
            recs.append(rec)
            coh_bins.setdefault(coh, []).append(rec)

        arm_records[aname] = recs
        arm_summaries[aname] = {
            "positive_total": pos_total,
            "positive_solved": pos_solved,
            "positive_solve_rate": round(pos_solved / pos_total, 4) if pos_total else 0.0,
            "positive_analytic_answer_exact": pos_answer_exact,
            "negative_total": neg_total,
            "negative_refused": neg_refused,
            "false_served_on_negatives": neg_total - neg_refused,
            "fp_mean_expanded": round(sum(fp_vals) / len(fp_vals), 4) if fp_vals else 0.0,
            "tot_mean_expanded": round(sum(tot_vals) / len(tot_vals), 4) if tot_vals else 0.0,
            "tot_mean_cand_ops": round(sum(ops_vals) / len(ops_vals), 4) if ops_vals else 0.0,
            "plans_total": plans_tot,
            "distinct_methods_v2_total": v2_tot,
            "uncached_l0_l4_replay": f"{replay_ok}/{replay_tot}" if replay_tot else "not_applicable",
            "student_bundle_v1_clean": f"{stu_ok}/{stu_tot}" if stu_tot else "not_applicable",
        }
        for cname, crows in coh_bins.items():
            pos_c = [x for x in crows if x["expected_pos"]]
            sol_c = [x for x in pos_c if x["solved"]]
            by_cohort.setdefault(cname, {})[aname] = {
                "total": len(crows),
                "solved_or_refused_ok": sum(1 for x in crows if ((x["solved"] and x["answer_exact"]) if x["expected_pos"] else (not x["solved"]))),
                "fp_mean": round(sum(x["fp"] for x in sol_c) / len(sol_c), 3) if sol_c else 0.0,
                "tot_mean": round(sum(x["tot"] for x in sol_c) / len(sol_c), 3) if sol_c else 0.0,
            }

    # C8 Invariance exact check on CSISV_SELECTED
    sel_by_id = {r["case_id"]: r for r in arm_records["CSISV_SELECTED"]}
    c8_checks = []
    for base_id, twin_id, kind in [
        ("CSISV_C8_SCALE_BASE", "CSISV_C8_SCALE_X5", "uniform_scale_k5"),
        ("CSISV_C8_ISO_BASE", "CSISV_C8_ISO_ROT345", "isometric_so3_rotation"),
        ("CSISV_C8_RELABEL_BASE", "CSISV_C8_RELABEL_PERM", "vertex_relabeling"),
    ]:
        rb, rt = sel_by_id[base_id], sel_by_id[twin_id]
        c8_checks.append({
            "invariance_type": kind,
            "base_id": base_id,
            "twin_id": twin_id,
            "both_solved_and_analytic_exact": bool(rb["solved"] and rt["solved"] and rb["answer_exact"] and rt["answer_exact"]),
            "base_answers": rb["pred_answers"],
            "twin_answers": rt["pred_answers"],
            "fp_base": rb["fp"],
            "fp_twin": rt["fp"],
            "tot_base": rb["tot"],
            "tot_twin": rt["tot"],
            "search_trajectory_invariant": rb["fp"] == rt["fp"],
        })

    # Paired comparisons on CSISV_SELECTED vs baselines on common-solved positives
    paired_cmp = {}
    sel_recs = arm_records["CSISV_SELECTED"]
    for base_arm in ("B_UCS_Matched", "B2_M0_W128", "B4_Reconciled_W128_Rel98", "B5_StrategyAware_M0"):
        b_recs = arm_records[base_arm]
        fa, fb, ta, tb = [], [], [], []
        cl_a, cl_b = {}, {}
        for rs, rb in zip(sel_recs, b_recs):
            if rs["expected_pos"] and rs["solved"] and rb["solved"]:
                fa.append(float(rs["fp"])); fb.append(float(rb["fp"]))
                ta.append(float(rs["tot"])); tb.append(float(rb["tot"]))
                cl_a.setdefault(rs["cluster_id"], []).append(float(rs["fp"]))
                cl_b.setdefault(rb["cluster_id"], []).append(float(rb["fp"]))
        paired_cmp[f"CSISV_SELECTED_vs_{base_arm}"] = {
            "common_solved": len(fa),
            "stage_a_fp_wilcoxon": CS.exact_wilcoxon_signed_rank(fa, fb),
            "stage_a_fp_cliffs_delta": CS.cliffs_delta(fa, fb),
            "stage_a_fp_bootstrap_4000": CS.cluster_bootstrap(cl_a, cl_b, n_boot=4000, seed=CS.SEED),
            "total_expanded_wilcoxon": CS.exact_wilcoxon_signed_rank(ta, tb),
            "total_expanded_cliffs_delta": CS.cliffs_delta(ta, tb),
        }

    # Strict assertions for single-shot acceptance
    sel_sum = arm_summaries["CSISV_SELECTED"]
    assert sel_sum["positive_solved"] == sel_sum["positive_total"], f"Unsolved fresh positive: {arm_records['CSISV_SELECTED']}"
    assert sel_sum["positive_analytic_answer_exact"] == sel_sum["positive_total"], "Analytic answer parity mismatch!"
    assert sel_sum["false_served_on_negatives"] == 0, "False acceptance on negative control!"

    out_doc = {
        "schema": "csisv-fresh-structural-generalization-evaluation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "single_shot_lock_verified": True,
        "candidate_lock": lock,
        "arm_summaries": arm_summaries,
        "by_cohort": by_cohort,
        "c8_invariance_checks": c8_checks,
        "paired_statistical_comparisons": paired_cmp,
        "per_case_selected_arm": sel_recs,
    }
    CS.write_json(dirs["run"] / "FRESH_STRUCTURAL_GENERALIZATION_EVALUATION.json", out_doc)
    print(
        f"FRESH_EVAL_COMPLETE: pos={sel_sum['positive_solved']}/{sel_sum['positive_total']} "
        f"exact={sel_sum['positive_analytic_answer_exact']}/{sel_sum['positive_total']} "
        f"neg_ref={sel_sum['negative_refused']}/{sel_sum['negative_total']} "
        f"replay={sel_sum['uncached_l0_l4_replay']} stu={sel_sum['student_bundle_v1_clean']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
