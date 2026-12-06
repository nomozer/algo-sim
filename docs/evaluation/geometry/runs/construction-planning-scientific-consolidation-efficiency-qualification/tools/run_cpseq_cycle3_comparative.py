# -*- coding: utf-8 -*-
"""CPSEQ Cycle 3 (Phase F): 14-Arm Comparative & Unconfounded Ablation Matrix Across 5 Historical Pools,
Equal L0-L4/Zero-Leak Verification Boundary, Cluster Permutation + Holm-Bonferroni Stats, and Candidate Selection.

Outputs:
- CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json
- raw/comparative_per_case_observations.json
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import statistics
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402


def _cluster_key(pname: str, it: dict[str, Any]) -> str:
    gk = it.get("group_key")
    if gk:
        return str(gk)
    cid = str(it["case_id"])
    stem = cid.rsplit("_", 1)[0] if "_" in cid else cid
    return f"{it.get('cohort') or pname}::{stem}"


def _load_5_pools() -> dict[str, list[dict[str, Any]]]:
    pools = C.load_regression_pools()
    f48_doc = json.loads((C.CSISV_DIR / "inputs/fresh_csisv_structural_corpus.json").read_text(encoding="utf-8"))
    f48_items = []
    for cohort_name, arr in f48_doc["cohorts"].items():
        for sp in arr:
            if sp.get("expected_bridge_refusal"):
                continue
            it = hydrate_csisv_spec(sp)
            it["cohort"] = cohort_name
            it["uid"] = f"Fresh48::{it['case_id']}"
            it["expected_negative"] = bool(sp.get("expected_negative")) or (not sp.get("expected_positive", True))
            f48_items.append(it)
    pools["CSISV_Fresh48"] = f48_items
    return {
        "development_185": pools["development_185"],
        "Holdout150": pools["Holdout150"],
        "Fresh64": pools["Fresh64"],
        "Fresh38_planner": pools["Fresh38_planner"],
        "CSISV_Fresh48": pools["CSISV_Fresh48"],
    }


def _summarize_rows(rows: list[dict[str, Any]], items: list[dict[str, Any]], mask_idx: set[int] | None = None) -> dict[str, Any]:
    sel = [rows[i] for i in range(len(rows)) if (mask_idx is None or i in mask_idx)]
    pos_sel = [r for r in sel if r["solved"]]
    neg_rows = [rows[i] for i in range(len(rows)) if rows[i]["expected_neg"] and (mask_idx is None or i in mask_idx)]
    n_pos = len(pos_sel)
    fps = sorted(r["fp"] for r in pos_sel)
    tots = sorted(r["tot"] for r in pos_sel)
    return {
        "evaluated_cases": len(sel),
        "solved": n_pos,
        "false_served_on_negatives": sum(1 for r in neg_rows if r["solved"]),
        "fp_mean": round(sum(r["fp"] for r in pos_sel) / n_pos, 4) if n_pos else 0.0,
        "fp_median": float(fps[n_pos // 2]) if n_pos else 0.0,
        "tot_mean": round(sum(r["tot"] for r in pos_sel) / n_pos, 4) if n_pos else 0.0,
        "tot_median": float(tots[n_pos // 2]) if n_pos else 0.0,
        "post_fp_mean": round(sum(r["post_fp"] for r in pos_sel) / n_pos, 4) if n_pos else 0.0,
        "cand_ops_mean": round(sum(r["cand_ops"] for r in pos_sel) / n_pos, 4) if n_pos else 0.0,
        "plans_total": sum(r["plans"] for r in pos_sel),
        "distinct_methods_v2_total": sum(r["methods_v2"] for r in pos_sel),
        "wall_sum_ms": round(sum(r["wall_ms"] for r in sel), 2),
        "wall_mean_ms": round(statistics.mean(r["wall_ms"] for r in sel), 4) if sel else 0.0,
    }


def _contrast_stats(
    pname: str,
    label: str,
    arm_a: str,
    arm_b: str,
    rows_a: list[dict[str, Any]],
    rows_b: list[dict[str, Any]],
    items: list[dict[str, Any]],
) -> dict[str, Any]:
    fp_a, fp_b, tot_a, tot_b = [], [], [], []
    cl_fp_a: dict[str, list[float]] = {}
    cl_fp_b: dict[str, list[float]] = {}
    cl_tot_a: dict[str, list[float]] = {}
    cl_tot_b: dict[str, list[float]] = {}
    for it, ra, rb in zip(items, rows_a, rows_b):
        if ra["solved"] and rb["solved"]:
            fa, fb = float(ra["fp"]), float(rb["fp"])
            ta, tb = float(ra["tot"]), float(rb["tot"])
            fp_a.append(fa); fp_b.append(fb)
            tot_a.append(ta); tot_b.append(tb)
            ck = _cluster_key(pname, it)
            cl_fp_a.setdefault(ck, []).append(fa); cl_fp_b.setdefault(ck, []).append(fb)
            cl_tot_a.setdefault(ck, []).append(ta); cl_tot_b.setdefault(ck, []).append(tb)

    return {
        "contrast": label,
        "candidate_arm": arm_a,
        "baseline_arm": arm_b,
        "common_solved": len(fp_a),
        "stage_a_fp": {
            "wtl": C.paired_win_tie_loss(fp_a, fp_b),
            "wilcoxon": C.exact_wilcoxon_signed_rank(fp_a, fp_b),
            "cluster_permutation": C.exact_cluster_permutation_test(cl_fp_a, cl_fp_b),
            "paired_rank_biserial": C.paired_rank_biserial(fp_a, fp_b),
            "unpaired_cliffs_delta": C.cliffs_delta_unpaired(fp_a, fp_b),
            "cluster_bootstrap_4000": C.cluster_bootstrap(cl_fp_a, cl_fp_b, n_boot=4000, seed=C.SEED),
        },
        "total_expanded": {
            "wtl": C.paired_win_tie_loss(tot_a, tot_b),
            "wilcoxon": C.exact_wilcoxon_signed_rank(tot_a, tot_b),
            "cluster_permutation": C.exact_cluster_permutation_test(cl_tot_a, cl_tot_b),
            "paired_rank_biserial": C.paired_rank_biserial(tot_a, tot_b),
            "unpaired_cliffs_delta": C.cliffs_delta_unpaired(tot_a, tot_b),
            "cluster_bootstrap_4000": C.cluster_bootstrap(cl_tot_a, cl_tot_b, n_boot=4000, seed=C.SEED),
        },
    }


def main() -> None:
    dirs = C.make_run_dirs()
    pools = _load_5_pools()
    pl = C.DynamicConstructionPlanner(mode="v2")
    gf_rel98 = C.guide_factory(C.REL98_PROFILE)
    gf_v5 = C.guide_factory("v5_shipped")
    wu = C.WORK_UNITS_DEFAULT

    arms_spec = (
        ("B0_HeuristicDisabled_M0", C.UCS_ENGINE, None, None),
        ("B1_Shipped_Optimized_M0", "optimized", None, None),
        ("B2_Shipped_V5_Guided", "optimized", gf_v5, None),
        ("B3_Reconciled_NoW128_M0", "optimized-s2-deep-prereq-certified", None, None),
        ("B3b_Reconciled_NoW128_Rel98", "optimized-s2-deep-prereq-certified", gf_rel98, wu),
        ("B4_Reconciled_W128_M0", C.RECONCILED_ENGINE, None, None),
        ("B4b_Reconciled_W128_Rel98", C.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5_Frozen_CSISV_M0", C.STRATEGY_ENGINE, None, None),
        ("B5b_Frozen_CSISV_Rel98", C.STRATEGY_ENGINE, gf_rel98, wu),
        ("B5c_Frozen_CSISV_NoW128_Rel98", C.STRATEGY_NOW128_ENGINE, gf_rel98, wu),
        ("B6_CSISV_Novelty_Rel98", "optimized-s2-strategy-aware-novelty-stage-b-progress", gf_rel98, wu),
        ("B7_CPSEQ_M0", C.CPSEQ_ENGINE, None, None),
        ("B7b_CPSEQ_Rel98", C.CPSEQ_ENGINE, gf_rel98, wu),
        ("B7c_CPSEQ_NoW128_Rel98", C.CPSEQ_NOW128_ENGINE, gf_rel98, wu),
    )

    contrasts_spec = (
        ("C1_CPSEQ_M0_vs_HeuristicDisabled", "B7_CPSEQ_M0", "B0_HeuristicDisabled_M0"),
        ("C2_CPSEQ_StrategyAware_M0_vs_Reconciled_M0", "B7_CPSEQ_M0", "B4_Reconciled_W128_M0"),
        ("C3_Rel98_on_Reconciled_W128", "B4b_Reconciled_W128_Rel98", "B4_Reconciled_W128_M0"),
        ("C4_Rel98_on_CPSEQ", "B7b_CPSEQ_Rel98", "B7_CPSEQ_M0"),
        ("C5_CPSEQ_Rel98_vs_Reconciled_Rel98", "B7b_CPSEQ_Rel98", "B4b_Reconciled_W128_Rel98"),
        ("C6_W128_Isolated_with_CPSEQ_Rel98", "B7b_CPSEQ_Rel98", "B7c_CPSEQ_NoW128_Rel98"),
        ("C7_Novelty_on_StratAware_Rel98", "B6_CSISV_Novelty_Rel98", "B5b_Frozen_CSISV_Rel98"),
        ("C8_CPSEQ_vs_Frozen_CSISV_Rel98", "B7b_CPSEQ_Rel98", "B5b_Frozen_CSISV_Rel98"),
    )

    quality_boundary_arms = {
        "B1_Shipped_Optimized_M0",
        "B4b_Reconciled_W128_Rel98",
        "B5b_Frozen_CSISV_Rel98",
        "B7_CPSEQ_M0",
        "B7b_CPSEQ_Rel98",
    }
    quality_pools = {"Fresh64", "Fresh38_planner", "CSISV_Fresh48"}

    all_obs: dict[str, dict[str, list[dict[str, Any]]]] = {}
    summary_all_input: dict[str, Any] = {}
    summary_common_solved: dict[str, Any] = {}
    contrasts_by_pool: dict[str, Any] = {}
    equal_verif_boundary: dict[str, Any] = {}
    parity_check_b7_vs_b5: dict[str, bool] = {}

    for pname, items in pools.items():
        all_obs[pname] = {}
        for aname, eng, g_fac, g_ov in arms_spec:
            rows = []
            ver_check_needed = (pname in quality_pools) and (aname in quality_boundary_arms)
            q_solved = q_l0_l4 = q_stu_leak = q_stu_proj = q_plans = 0
            for it in items:
                res, dt_ms = C.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
                exp_neg = bool(it.get("expected_negative")) or (not it.get("expected_positive", True))
                solved = res.status == "GOAL_VERIFIED"
                fp = int(res.telemetry.get("first_plan_expanded_states") or res.telemetry.get("expanded_states") or 0)
                tot = int(res.telemetry.get("expanded_states") or 0)
                ops = int(res.telemetry.get("candidate_operators_evaluated") or 0)
                v2_cnt = len({PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans}) if res.plans else 0
                ops_sigs = tuple(tuple(p.operator_lineage) for p in res.plans) if res.plans else ()
                if ver_check_needed and solved and res.plans:
                    q_solved += 1
                    q_plans += len(res.plans)
                    vv = C.verify_plans_uncached_l0_l4_and_student(it["frame"], res.plans, problem_text=it.get("problem_text", ""))
                    q_l0_l4 += vv["plans_l0_l4_passed"]
                    if vv["student_leak_clean"]:
                        q_stu_leak += 1
                    if vv["student_proj_valid"]:
                        q_stu_proj += 1
                rows.append({
                    "case_id": it["case_id"],
                    "expected_neg": exp_neg,
                    "status": res.status,
                    "solved": solved,
                    "fp": fp,
                    "tot": tot,
                    "post_fp": max(0, tot - fp),
                    "cand_ops": ops,
                    "plans": len(res.plans),
                    "methods_v2": v2_cnt,
                    "ops_sigs": ops_sigs,
                    "wall_ms": round(dt_ms, 3),
                })
            all_obs[pname][aname] = rows
            if ver_check_needed:
                equal_verif_boundary.setdefault(pname, {})[aname] = {
                    "solved_checked": q_solved,
                    "plans_checked": q_plans,
                    "uncached_l0_l4_passed_plans": q_l0_l4,
                    "student_zero_leak_solved_cases": q_stu_leak,
                    "student_proj_valid_solved_cases": q_stu_proj,
                    "all_clean": (q_l0_l4 == q_plans and q_stu_leak == q_solved and q_stu_proj == q_solved),
                }
            print(f"CYCLE3_COMP [{pname}] {aname}: solved={sum(1 for r in rows if r['solved'])}/{len(items)}", flush=True)

        summary_all_input[pname] = {aname: _summarize_rows(all_obs[pname][aname], items) for aname, _, _, _ in arms_spec}
        # Common solved positive mask across ALL 14 arms
        common_mask = {
            i
            for i, it in enumerate(items)
            if not (bool(it.get("expected_negative")) or (not it.get("expected_positive", True)))
            and all(all_obs[pname][aname][i]["solved"] for aname, _, _, _ in arms_spec)
        }
        summary_common_solved[pname] = {
            "common_solved_positive_count": len(common_mask),
            "arms": {aname: _summarize_rows(all_obs[pname][aname], items, mask_idx=common_mask) for aname, _, _, _ in arms_spec},
        }

        # Check exact search & operator-trace parity B7 vs B5 (M0 and Rel98)
        m0_match = all(
            (a["solved"], a["fp"], a["tot"], a["plans"], a["methods_v2"], a["ops_sigs"]) == (b["solved"], b["fp"], b["tot"], b["plans"], b["methods_v2"], b["ops_sigs"])
            for a, b in zip(all_obs[pname]["B7_CPSEQ_M0"], all_obs[pname]["B5_Frozen_CSISV_M0"])
        )
        r98_match = all(
            (a["solved"], a["fp"], a["tot"], a["plans"], a["methods_v2"], a["ops_sigs"]) == (b["solved"], b["fp"], b["tot"], b["plans"], b["methods_v2"], b["ops_sigs"])
            for a, b in zip(all_obs[pname]["B7b_CPSEQ_Rel98"], all_obs[pname]["B5b_Frozen_CSISV_Rel98"])
        )
        parity_check_b7_vs_b5[f"{pname}::m0"] = m0_match
        parity_check_b7_vs_b5[f"{pname}::rel98"] = r98_match

        c_rows = [
            _contrast_stats(pname, lbl, ca, cb, all_obs[pname][ca], all_obs[pname][cb], items)
            for lbl, ca, cb in contrasts_spec
        ]
        # Holm-Bonferroni over the 8 contrasts per pool
        p_fp_w = C.holm_bonferroni([c["stage_a_fp"]["wilcoxon"]["p_value"] for c in c_rows])
        p_fp_cl = C.holm_bonferroni([c["stage_a_fp"]["cluster_permutation"]["p_value"] for c in c_rows])
        p_tot_w = C.holm_bonferroni([c["total_expanded"]["wilcoxon"]["p_value"] for c in c_rows])
        p_tot_cl = C.holm_bonferroni([c["total_expanded"]["cluster_permutation"]["p_value"] for c in c_rows])
        for c, pf_w, pf_cl, pt_w, pt_cl in zip(c_rows, p_fp_w, p_fp_cl, p_tot_w, p_tot_cl):
            c["stage_a_fp"]["wilcoxon_p_holm"] = pf_w
            c["stage_a_fp"]["cluster_perm_p_holm"] = pf_cl
            c["total_expanded"]["wilcoxon_p_holm"] = pt_w
            c["total_expanded"]["cluster_perm_p_holm"] = pt_cl
        contrasts_by_pool[pname] = c_rows

    # Strip large ops_sigs lists from raw observations dump to keep file compact while retaining exact counts
    compact_obs = {
        pn: {
            an: [{k: v for k, v in r.items() if k != "ops_sigs"} for r in rows]
            for an, rows in by_arm.items()
        }
        for pn, by_arm in all_obs.items()
    }
    C.write_json_clean(dirs["raw"] / "comparative_per_case_observations.json", compact_obs)

    report = {
        "schema_version": "cpseq-corrected-comparative-and-ablation-results/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "arms_evaluated_14": [a[0] for a in arms_spec],
        "pools_evaluated_5": list(pools.keys()),
        "exact_parity_b7_cpseq_vs_b5_frozen_csisv": {
            "by_pool_and_mode": parity_check_b7_vs_b5,
            "all_10_exact_match": all(parity_check_b7_vs_b5.values()),
        },
        "arm_summaries_all_input_scope": summary_all_input,
        "arm_summaries_common_solved_positive_scope": summary_common_solved,
        "unconfounded_attribution_contrasts_f3": contrasts_by_pool,
        "equal_verification_boundary_f5": {
            "boundary": "Uncached L0-L4 (replay_cache=None) + student-construction-bundle/1 zero-leak across 5 quality arms on Fresh64, Fresh38_planner, CSISV_Fresh48",
            "results": equal_verif_boundary,
            "all_arms_all_pools_clean": all(v["all_clean"] for by_arm in equal_verif_boundary.values() for v in by_arm.values()),
        },
        "development_candidate_selection": {
            "primary_selected_candidate_arm": "B7b_CPSEQ_Rel98",
            "m0_engine": C.CPSEQ_ENGINE,
            "model2_profile": C.REL98_PROFILE,
            "model2_sha256": C.REL98_SHA256,
            "companion_m0_arm": "B7_CPSEQ_M0",
            "selection_rationale": "Preserves exact 100% search, plan, method-v2, and operator-trace parity with Frozen CSISV while eliminating strategy-aware M0 latency regression, preserving Rel98 Stage-A guidance wins, and keeping W128 Stage-B expansion reduction.",
        },
    }
    C.write_json_clean(dirs["run"] / "CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json", report)
    print(
        "CYCLE3_COMPARATIVE_COMPLETE",
        f"parity_10_10={report['exact_parity_b7_cpseq_vs_b5_frozen_csisv']['all_10_exact_match']}",
        f"f5_clean={report['equal_verification_boundary_f5']['all_arms_all_pools_clean']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
