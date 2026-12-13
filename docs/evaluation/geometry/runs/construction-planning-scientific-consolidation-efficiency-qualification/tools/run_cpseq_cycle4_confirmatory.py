# -*- coding: utf-8 -*-
"""CPSEQ Cycle 4 Step 2 (H5-H6): Locked Single-Shot Confirmatory Evaluation Across 12 Brand-New Regimes,
ALL-Arm Uncached L0-L4 & Zero-Leak Check, Full Canonical Operator Sequence Invariance (H6), and Cluster Stats.

Output: FRESH_STRUCTURAL_CONFIRMATORY_EVALUATION.json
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

import cpseq_common as C  # noqa: E402
from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402


def _extract_goal_answers(plan: Any) -> list[str]:
    gnodes = [n for n in plan.proof_graph.nodes if n.node_type == "GOAL"]
    out = [str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None]
    return out or ([str(plan.answer)] if plan.answer is not None else [])


def _answers_match(pred: list[str], exp: list[str]) -> bool:
    if not exp:
        return True
    if len(pred) != len(exp):
        return False
    return all(a == b for a, b in zip(pred, exp)) or (sorted(pred) == sorted(exp))


def main() -> None:
    dirs = C.make_run_dirs()
    lock_p = dirs["manifests"] / "CPSEQ_CANDIDATE_LOCK.json"
    assert lock_p.is_file(), "CPSEQ_CANDIDATE_LOCK.json missing! Run build_cpseq_fresh_corpus.py --lock first."
    lock = json.loads(lock_p.read_text(encoding="utf-8"))

    corpus_p = dirs["inputs"] / "fresh_cpseq_structural_corpus.json"
    assert C.sha256_file(corpus_p) == lock["fresh_corpus_sha256"], "Fresh corpus SHA-256 mismatch vs lock!"
    assert C.sha256_file(dirs["preregistered"] / "CPSEQ_EVALUATION_PROTOCOL.json") == lock["protocol_sha256"], "Protocol SHA mismatch!"
    m2_path = C.BACKEND_DIR / C.P.UNIFIED_REL98_MODEL2_POLICY_PATH
    assert C.sha256_file(m2_path) == lock["selected_model2_sha256"], "Locked Model 2 SHA mismatch!"

    corpus = json.loads(corpus_p.read_text(encoding="utf-8"))
    all_specs = [sp for arr in corpus["cohorts"].values() for sp in arr]
    items = [hydrate_csisv_spec(sp) for sp in all_specs]

    gf_rel98 = C.guide_factory(lock["selected_model2_profile"])
    gf_v5 = C.guide_factory("v5_shipped")
    wu = dict(lock["work_units_policy"])

    arms = (
        ("B0_HeuristicDisabled_M0", C.UCS_ENGINE, None, None),
        ("B1_Shipped_Optimized_M0", "optimized", None, None),
        ("B2_Shipped_V5_Guided", "optimized", gf_v5, None),
        ("B4b_Reconciled_W128_Rel98", C.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5b_Frozen_CSISV_Rel98", C.STRATEGY_ENGINE, gf_rel98, wu),
        ("B7_CPSEQ_M0", lock["selected_m0_engine"], None, None),
        ("CPSEQ_SELECTED", lock["selected_m0_engine"], gf_rel98, wu),
    )

    pl = C.DynamicConstructionPlanner(mode="v2")
    arm_recs: dict[str, list[dict[str, Any]]] = {}
    arm_summaries: dict[str, Any] = {}
    by_cohort: dict[str, dict[str, Any]] = {}

    for aname, eng, g_fac, g_ov in arms:
        recs = []
        pos_total = pos_solved = pos_ans_exact = 0
        neg_total = neg_refused = 0
        l0_l4_ok = plans_tot = stu_leak_ok = stu_proj_ok = 0
        fp_vals, tot_vals, ops_vals, wall_vals = [], [], [], []
        v2_tot = 0
        coh_bins: dict[str, list[dict[str, Any]]] = {}

        for it in items:
            coh = it["cohort"]
            is_pos = it["expected_positive"]
            if is_pos:
                pos_total += 1
            else:
                neg_total += 1

            if it.get("expected_bridge_refusal"):
                solved = bool(it.get("bridge_accepted", False))
                if not solved:
                    neg_refused += 1
                rec = {
                    "case_id": it["case_id"], "cohort": coh, "cluster_id": it["cluster_id"],
                    "expected_pos": False, "solved": solved, "answer_exact": False,
                    "l0_l4_ok": False, "student_zero_leak": False, "fp": 0, "tot": 0, "plans": 0, "v2": 0, "ops_traces": (), "wall_ms": 0.0,
                }
                recs.append(rec)
                coh_bins.setdefault(coh, []).append(rec)
                continue

            res, ms = C.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
            solved = res.status == "GOAL_VERIFIED"
            fp = int(res.telemetry.get("first_plan_expanded_states") or res.telemetry.get("expanded_states") or 0)
            tot = int(res.telemetry.get("expanded_states") or 0)
            ops = int(res.telemetry.get("candidate_operators_evaluated") or 0)
            v2_c = len({PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans}) if res.plans else 0
            ops_traces = tuple(tuple(p.operator_lineage) for p in res.plans) if res.plans else ()
            ans_ok = False
            case_l0_l4 = case_leak = False

            if solved and res.plans:
                ans_ok = _answers_match(_extract_goal_answers(res.plans[0]), it.get("analytic_answers") or [])
                vv = C.verify_plans_uncached_l0_l4_and_student(it["frame"], res.plans, problem_text=it.get("problem_text", ""))
                plans_tot += vv["plans_checked"]
                l0_l4_ok += vv["plans_l0_l4_passed"]
                case_l0_l4 = vv["all_l0_l4_passed"]
                case_leak = vv["student_leak_clean"] and vv["student_proj_valid"]
                if vv["student_leak_clean"]:
                    stu_leak_ok += 1
                if vv["student_proj_valid"]:
                    stu_proj_ok += 1
                v2_tot += v2_c
                if is_pos:
                    pos_solved += 1
                    if ans_ok:
                        pos_ans_exact += 1
                    fp_vals.append(fp); tot_vals.append(tot); ops_vals.append(ops); wall_vals.append(ms)
            else:
                if not is_pos:
                    neg_refused += 1

            rec = {
                "case_id": it["case_id"], "cohort": coh, "cluster_id": it["cluster_id"],
                "expected_pos": is_pos, "solved": solved, "answer_exact": ans_ok,
                "l0_l4_ok": case_l0_l4, "student_zero_leak": case_leak,
                "fp": fp, "tot": tot, "plans": len(res.plans), "v2": v2_c, "ops_traces": ops_traces, "wall_ms": round(ms, 3),
            }
            recs.append(rec)
            coh_bins.setdefault(coh, []).append(rec)

        arm_recs[aname] = recs
        arm_summaries[aname] = {
            "pos_total": pos_total, "pos_solved": pos_solved, "pos_analytic_exact": pos_ans_exact,
            "neg_total": neg_total, "neg_fail_closed_refused": neg_refused,
            "plans_total": plans_tot, "uncached_l0_l4_passed_plans": l0_l4_ok,
            "student_leak_clean_cases": stu_leak_ok, "student_proj_valid_cases": stu_proj_ok,
            "distinct_methods_v2_total": v2_tot,
            "fp_mean": round(sum(fp_vals) / len(fp_vals), 4) if fp_vals else 0.0,
            "tot_mean": round(sum(tot_vals) / len(tot_vals), 4) if tot_vals else 0.0,
            "cand_ops_mean": round(sum(ops_vals) / len(ops_vals), 4) if ops_vals else 0.0,
            "wall_sum_ms": round(sum(wall_vals), 2),
        }
        by_cohort[aname] = {
            cn: {
                "cases": len(rs),
                "solved": sum(1 for r in rs if r["solved"]),
                "analytic_exact": sum(1 for r in rs if r["answer_exact"]),
                "fp_mean": round(sum(r["fp"] for r in rs if r["solved"]) / max(1, sum(1 for r in rs if r["solved"])), 3),
                "tot_mean": round(sum(r["tot"] for r in rs if r["solved"]) / max(1, sum(1 for r in rs if r["solved"])), 3),
            }
            for cn, rs in sorted(coh_bins.items())
        }
        print(f"CYCLE4_CONF {aname}: pos={pos_solved}/{pos_total} exact={pos_ans_exact}/{pos_total} neg_ref={neg_refused}/{neg_total} fp={arm_summaries[aname]['fp_mean']} tot={arm_summaries[aname]['tot_mean']}", flush=True)

    # H6 Canonical Operator Sequence Invariance Check: CPSEQ_SELECTED vs B5b_Frozen_CSISV_Rel98
    sel_rows = arm_recs["CPSEQ_SELECTED"]
    b5b_rows = arm_recs["B5b_Frozen_CSISV_Rel98"]
    h6_ops_exact = sum(
        1 for a, b in zip(sel_rows, b5b_rows)
        if (a["solved"], a["fp"], a["tot"], a["plans"], a["v2"], a["ops_traces"]) == (b["solved"], b["fp"], b["tot"], b["plans"], b["v2"], b["ops_traces"])
    )

    # Paired Stats with Cluster Permutation + Wilcoxon + Holm + r_rb + Cliff's delta + Bootstrap
    contrasts = []
    for cname, ca, cb in (
        ("CPSEQ_SELECTED_vs_B0_HeuristicDisabled", "CPSEQ_SELECTED", "B0_HeuristicDisabled_M0"),
        ("CPSEQ_SELECTED_vs_B1_Shipped_M0", "CPSEQ_SELECTED", "B1_Shipped_Optimized_M0"),
        ("CPSEQ_SELECTED_vs_B2_Shipped_V5", "CPSEQ_SELECTED", "B2_Shipped_V5_Guided"),
        ("CPSEQ_SELECTED_vs_B4b_Reconciled_Rel98", "CPSEQ_SELECTED", "B4b_Reconciled_W128_Rel98"),
        ("CPSEQ_SELECTED_vs_B7_CPSEQ_M0", "CPSEQ_SELECTED", "B7_CPSEQ_M0"),
        ("CPSEQ_SELECTED_vs_B5b_Frozen_CSISV_Rel98", "CPSEQ_SELECTED", "B5b_Frozen_CSISV_Rel98"),
    ):
        ra, rb = arm_recs[ca], arm_recs[cb]
        fp_a, fp_b, tot_a, tot_b = [], [], [], []
        cfa, cfb, cta, ctb = {}, {}, {}, {}
        for x, y in zip(ra, rb):
            if x["expected_pos"] and x["solved"] and y["solved"]:
                fa, fb = float(x["fp"]), float(y["fp"])
                ta, tb = float(x["tot"]), float(y["tot"])
                fp_a.append(fa); fp_b.append(fb); tot_a.append(ta); tot_b.append(tb)
                ck = x["cluster_id"]
                cfa.setdefault(ck, []).append(fa); cfb.setdefault(ck, []).append(fb)
                cta.setdefault(ck, []).append(ta); ctb.setdefault(ck, []).append(tb)
        contrasts.append({
            "contrast": cname, "common_solved_pos": len(fp_a),
            "stage_a_fp": {
                "wtl": C.paired_win_tie_loss(fp_a, fp_b),
                "wilcoxon": C.exact_wilcoxon_signed_rank(fp_a, fp_b),
                "cluster_permutation": C.exact_cluster_permutation_test(cfa, cfb),
                "paired_rank_biserial": C.paired_rank_biserial(fp_a, fp_b),
                "unpaired_cliffs_delta": C.cliffs_delta_unpaired(fp_a, fp_b),
                "cluster_bootstrap_4000": C.cluster_bootstrap(cfa, cfb, n_boot=4000, seed=C.SEED),
            },
            "total_expanded": {
                "wtl": C.paired_win_tie_loss(tot_a, tot_b),
                "wilcoxon": C.exact_wilcoxon_signed_rank(tot_a, tot_b),
                "cluster_permutation": C.exact_cluster_permutation_test(cta, ctb),
                "paired_rank_biserial": C.paired_rank_biserial(tot_a, tot_b),
                "unpaired_cliffs_delta": C.cliffs_delta_unpaired(tot_a, tot_b),
                "cluster_bootstrap_4000": C.cluster_bootstrap(cta, ctb, n_boot=4000, seed=C.SEED),
            },
        })
    p_fw = C.holm_bonferroni([c["stage_a_fp"]["wilcoxon"]["p_value"] for c in contrasts])
    p_fc = C.holm_bonferroni([c["stage_a_fp"]["cluster_permutation"]["p_value"] for c in contrasts])
    p_tw = C.holm_bonferroni([c["total_expanded"]["wilcoxon"]["p_value"] for c in contrasts])
    p_tc = C.holm_bonferroni([c["total_expanded"]["cluster_permutation"]["p_value"] for c in contrasts])
    for c, a1, a2, a3, a4 in zip(contrasts, p_fw, p_fc, p_tw, p_tc):
        c["stage_a_fp"]["wilcoxon_p_holm"] = a1
        c["stage_a_fp"]["cluster_perm_p_holm"] = a2
        c["total_expanded"]["wilcoxon_p_holm"] = a3
        c["total_expanded"]["cluster_perm_p_holm"] = a4

    all_arms_l0_l4_clean = all(v["uncached_l0_l4_passed_plans"] == v["plans_total"] for v in arm_summaries.values())
    all_arms_stu_clean = all(v["student_leak_clean_cases"] == v["pos_solved"] and v["student_proj_valid_cases"] == v["pos_solved"] for v in arm_summaries.values())

    report = {
        "schema_version": "cpseq-fresh-structural-confirmatory-evaluation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "lock_receipt": lock,
        "regimes_12_counts": corpus["regime_sizes"],
        "arm_summaries": arm_summaries,
        "by_regime": by_cohort,
        "h6_canonical_operator_sequence_invariance": {
            "compared_arms": ["CPSEQ_SELECTED", "B5b_Frozen_CSISV_Rel98"],
            "total_cases": len(items),
            "exact_operator_lineage_and_work_matches": h6_ops_exact,
            "invariant_100pct": h6_ops_exact == len(items),
        },
        "all_arm_verification_and_zero_leak_gate": {
            "all_7_arms_uncached_l0_l4_clean": all_arms_l0_l4_clean,
            "all_7_arms_student_zero_leak_clean": all_arms_stu_clean,
        },
        "paired_statistical_contrasts": contrasts,
    }
    C.write_json_clean(dirs["run"] / "FRESH_STRUCTURAL_CONFIRMATORY_EVALUATION.json", report)
    print(f"CYCLE4_CONFIRMATORY_COMPLETE h6_ops={h6_ops_exact}/{len(items)} all_l0_l4={all_arms_l0_l4_clean} all_stu={all_arms_stu_clean}", flush=True)


if __name__ == "__main__":
    main()
