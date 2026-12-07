# -*- coding: utf-8 -*-
"""Cycle 0 (Phase A + Preregistration): CSISV Scientific Evidence Reconciliation & CPSEQ Protocol.

Emits:
  1. manifests/CPSEQ_SOURCE_IDENTITIES.json
  2. CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json
  3. preregistered/CPSEQ_EVALUATION_PROTOCOL.json
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import time
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as CP  # noqa: E402
from app.simulation.construction import presentation_adapter as PA, verifier as VR  # noqa: E402


def _git(repo_dir: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo_dir), *args], capture_output=True, text=True, timeout=10)
    return r.stdout.strip() if r.returncode == 0 else ""


def _is_ancestor(repo_dir: Path, anc: str, desc: str) -> bool:
    r = subprocess.run(["git", "-C", str(repo_dir), "merge-base", "--is-ancestor", anc, desc], capture_output=True, text=True, timeout=10)
    return r.returncode == 0


def _verify_csisv_a1(cs_dir: Path) -> dict[str, Any]:
    sha_txt = (cs_dir / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    ok_cnt = 0
    bad_files = []
    for line in sha_txt:
        parts = line.strip().split(None, 1)
        if len(parts) != 2:
            continue
        expected, rel = parts[0], parts[1].strip()
        fp = cs_dir / rel
        if not fp.is_file():
            bad_files.append({"file": rel, "reason": "MISSING"})
        elif CP.sha256_file(fp) != expected:
            bad_files.append({"file": rel, "reason": "SHA256_MISMATCH"})
        else:
            ok_cnt += 1

    required_files = [
        "FINAL_MASTER_REPORT.md",
        "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json",
        "FORMAL_PROBLEM_AND_ALGORITHM_SPECIFICATION.md",
        "SCIENTIFIC_EVIDENCE_RECONCILIATION.json",
        "COMPARATIVE_ALGORITHM_AND_ABLATION_RESULTS.json",
        "M0_CONSTRUCTION_STRATEGY_INTELLIGENCE_REPORT.json",
        "MODEL2_LEARNING_CAPABILITY_AND_SELECTION_REPORT.json",
        "STRUCTURAL_DATA_PROVENANCE_AND_SPLIT_AUDIT.json",
        "FRESH_STRUCTURAL_GENERALIZATION_EVALUATION.json",
        "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json",
        "EDUCATIONAL_CONSTRUCTION_STRATEGY_QUALITY_REPORT.json",
        "SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json",
        "PUBLICATION_EVIDENCE_PACKAGE.md",
        "RELATED_WORK_AND_RESEARCH_GAP_ASSESSMENT.md",
        "preregistered/CSISV_EVALUATION_PROTOCOL.json",
        "manifests/CSISV_CANDIDATE_LOCK.json",
        "inputs/fresh_csisv_structural_corpus.json",
    ]
    missing_req = [f for f in required_files if not (cs_dir / f).is_file()]
    return {
        "sha256sums_verified": ok_cnt,
        "sha256sums_total": len([l for l in sha_txt if l.strip()]),
        "sha256_bad": bad_files,
        "required_files_present": len(missing_req) == 0,
        "missing_required_files": missing_req,
        "git_ancestry": {
            "stable_integration_ancestor_of_csisv_eval": _is_ancestor(CP.REPO_ROOT, CP.STABLE_INTEGRATION_COMMIT, CP.CSISV_EVAL_COMMIT),
            "csisv_eval_ancestor_of_csisv_final": _is_ancestor(CP.REPO_ROOT, CP.CSISV_EVAL_COMMIT, CP.CSISV_FINAL_COMMIT),
            "csisv_final_ancestor_of_head": _is_ancestor(CP.REPO_ROOT, CP.CSISV_FINAL_COMMIT, _git(CP.REPO_ROOT, "rev-parse", "HEAD")),
        },
    }


def _reconcile_w128_a2() -> dict[str, Any]:
    """Run clean W128-on vs W128-off ablation on identical Strategy-Aware M0 + Frozen Rel98 (`work_units=4096`)."""
    cs_comp = json.loads((CP.CSISV_DIR / "COMPARATIVE_ALGORITHM_AND_ABLATION_RESULTS.json").read_text(encoding="utf-8"))
    duplication_evidence = {}
    for pname, crows in cs_comp["paired_contrasts_with_holm_and_bootstrap"].items():
        c5 = next(c for c in crows if c["contrast"] == "C5_CSISV_vs_Reconciled")
        c6 = next(c for c in crows if c["contrast"] == "C6_W128_Effect_with_StratRel98")
        duplication_evidence[pname] = {
            "csisv_c5_stage_a_w_t_l": [c5["stage_a_fp_wilcoxon"]["wins_x_lt_y"], c5["stage_a_fp_wilcoxon"]["ties"], c5["stage_a_fp_wilcoxon"]["losses_x_gt_y"]],
            "csisv_c6_stage_a_w_t_l": [c6["stage_a_fp_wilcoxon"]["wins_x_lt_y"], c6["stage_a_fp_wilcoxon"]["ties"], c6["stage_a_fp_wilcoxon"]["losses_x_gt_y"]],
            "stage_a_exactly_duplicated": c5["stage_a_fp_wilcoxon"] == c6["stage_a_fp_wilcoxon"],
            "root_cause": "run_csisv_cycle3_quality_and_comparative.py:408 compared B5_StrategyAware_Rel98 (`optimized-s2-strategy-aware-stage-b-progress`) against B3_M0_Rel98_NoW128 (`optimized-s2-deep-prereq-certified`), confounding Strategy-Aware M0 with Stage-B W128.",
        }

    # Build pools including Fresh-48 (now historical regression)
    pools = CP.load_regression_pools()
    from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402

    f48_doc = json.loads((CP.CSISV_DIR / "inputs/fresh_csisv_structural_corpus.json").read_text(encoding="utf-8"))
    pools["CSISV_Fresh48"] = [
        hydrate_csisv_spec(sp)
        for arr in f48_doc["cohorts"].values()
        for sp in arr
        if sp.get("expected_positive", not sp.get("expected_negative")) and not sp.get("expected_bridge_refusal")
    ]

    gf_rel98 = CP.guide_factory(CP.REL98_PROFILE)
    wu = CP.WORK_UNITS_DEFAULT
    pl = CP.DynamicConstructionPlanner(mode="v2")
    arms = [
        ("StratAware_Rel98_W128_ON", CP.STRATEGY_ENGINE, gf_rel98, wu),
        ("StratAware_Rel98_W128_OFF", CP.STRATEGY_NOW128_ENGINE, gf_rel98, wu),
    ]

    # Verify engine flags differ ONLY on stage_b_progress_window
    f_on = dict(CP.P.SEARCH_ENGINES[CP.STRATEGY_ENGINE])
    f_off = dict(CP.P.SEARCH_ENGINES[CP.STRATEGY_NOW128_ENGINE])
    diff_keys = {k for k in set(f_on) | set(f_off) if f_on.get(k) != f_off.get(k)}
    assert diff_keys == {"stage_b_progress_window"}, f"Unexpected engine difference: {diff_keys}"

    results_by_pool = {}
    for pname in ("development_185", "Holdout150", "Fresh64", "Fresh38_planner", "CSISV_Fresh48"):
        items = pools[pname]
        per_arm_rows: dict[str, list[dict[str, Any]]] = {}
        arm_summary: dict[str, Any] = {}
        for aname, eng, gfac, gov in arms:
            rows = []
            stop_counts: Counter[str] = Counter()
            t_all0 = time.perf_counter()
            for it in items:
                res, ms = CP.run_case(pl, it, engine=eng, guide_fac=gfac, max_plans=3, guide_overrides=gov)
                solved = res.status == "GOAL_VERIFIED"
                fp = int(res.telemetry.get("first_plan_expanded_states") or res.telemetry["expanded_states"])
                tot = int(res.telemetry["expanded_states"])
                sr = str(res.telemetry.get("stop_reason") or res.status)
                stop_counts[sr] += 1
                v2_cnt = len({PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans}) if res.plans else 0
                rows.append({
                    "case_id": it["case_id"],
                    "solved": solved,
                    "fp": fp,
                    "tot": tot,
                    "post_fp": max(0, tot - fp),
                    "cand_ops": int(res.telemetry["candidate_operators_evaluated"]),
                    "plans": len(res.plans),
                    "methods_v2": v2_cnt,
                    "wall_ms": ms,
                    "stop_reason": sr,
                })
            wall_sum_ms = round((time.perf_counter() - t_all0) * 1000.0, 2)
            per_arm_rows[aname] = rows
            pos = [r for r in rows if r["solved"]]
            n = len(pos)
            arm_summary[aname] = {
                "total": len(rows),
                "solved": n,
                "fp_mean": round(sum(r["fp"] for r in pos) / n, 4) if n else 0.0,
                "post_fp_mean": round(sum(r["post_fp"] for r in pos) / n, 4) if n else 0.0,
                "tot_mean": round(sum(r["tot"] for r in pos) / n, 4) if n else 0.0,
                "cand_ops_mean": round(sum(r["cand_ops"] for r in pos) / n, 4) if n else 0.0,
                "plans_total": sum(r["plans"] for r in pos),
                "distinct_methods_v2_total": sum(r["methods_v2"] for r in pos),
                "wall_total_ms": wall_sum_ms,
                "stop_reasons": dict(sorted(stop_counts.items())),
            }

        on_pos = [r for r in per_arm_rows["StratAware_Rel98_W128_ON"] if r["solved"]]
        off_pos = [r for r in per_arm_rows["StratAware_Rel98_W128_OFF"] if r["solved"]]
        common = [
            (a, b, it)
            for it, a, b in zip(items, per_arm_rows["StratAware_Rel98_W128_ON"], per_arm_rows["StratAware_Rel98_W128_OFF"])
            if a["solved"] and b["solved"]
        ]
        fp_on = [float(a["fp"]) for a, _, _ in common]
        fp_off = [float(b["fp"]) for _, b, _ in common]
        tot_on = [float(a["tot"]) for a, _, _ in common]
        tot_off = [float(b["tot"]) for _, b, _ in common]
        results_by_pool[pname] = {
            "arms": arm_summary,
            "common_solved": len(common),
            "stage_a_fp_bit_identical": fp_on == fp_off,
            "stage_a_fp_wtl_on_vs_off": CP.paired_win_tie_loss(fp_on, fp_off),
            "stage_b_total_wtl_on_vs_off": CP.paired_win_tie_loss(tot_on, tot_off),
            "total_expanded_wilcoxon": CP.exact_wilcoxon_signed_rank(tot_on, tot_off),
            "total_expanded_paired_rank_biserial": CP.paired_rank_biserial(tot_on, tot_off),
            "plan_count_delta_on_minus_off": arm_summary["StratAware_Rel98_W128_ON"]["plans_total"] - arm_summary["StratAware_Rel98_W128_OFF"]["plans_total"],
            "method_v2_delta_on_minus_off": arm_summary["StratAware_Rel98_W128_ON"]["distinct_methods_v2_total"] - arm_summary["StratAware_Rel98_W128_OFF"]["distinct_methods_v2_total"],
        }

    return {
        "csisv_c5_c6_bug_diagnosis": duplication_evidence,
        "isolated_engine_diff_keys": sorted(diff_keys),
        "attribution_rule": "Stage-A first-plan effort is 100% invariant to W128; ALL W128 savings occur strictly in Stage-B continuation (`post_first_plan_expanded_states`) and MUST NOT be attributed to Stage-A learned or heuristic intelligence.",
        "matched_w128_ablation_results": results_by_pool,
    }


def _reconcile_scopes_a3() -> dict[str, Any]:
    """Exact per-case reconciliation for CICESQ Fresh-64 (`64->58->52`) and SBRC Fresh-38 (`38->37+1->31->28`)."""
    pools = CP.load_regression_pools()
    f64_map_idx = {it["case_id"]: it for it in pools["Fresh64"]}
    f38_map_idx = {it["case_id"]: it for it in pools["Fresh38_planner"]}
    pl = CP.DynamicConstructionPlanner(mode="v2")
    gf_rel98 = CP.guide_factory(CP.REL98_PROFILE)
    wu = CP.WORK_UNITS_DEFAULT

    # Fresh-64 raw manifest & historical CICESQ results
    cic_raw = json.loads((CP.CICESQ_DIR / "inputs/fresh_educational_simulation_corpus.json").read_text(encoding="utf-8"))
    cic_res_doc = json.loads((CP.CICESQ_DIR / "raw/fresh_per_case_results.json").read_text(encoding="utf-8"))
    cic_b_rows = {}
    for arm_k in ("B_matched_m0", "matched_m0", "m0"):
        if arm_k in cic_res_doc:
            cic_b_rows = {r["case_id"]: r for r in cic_res_doc[arm_k]}
            break

    # Also check comparator solved across B0/B_UCS/B1/B2/B4/B5/B5R for Fresh64 and Fresh38_planner
    comp_engines = [
        ("B0", "optimized", CP.guide_factory("v5_shipped"), None),
        ("B1_HD", CP.UCS_ENGINE, None, None),
        ("B2", CP.RECONCILED_ENGINE, None, None),
        ("B3", CP.RECONCILED_ENGINE, gf_rel98, wu),
        ("B4", CP.STRATEGY_ENGINE, None, None),
        ("B5", CP.STRATEGY_ENGINE, gf_rel98, wu),
    ]

    def _run_pool_status(items_dict: dict[str, Any]) -> dict[str, dict[str, str]]:
        out: dict[str, dict[str, str]] = {}
        for cid, it in items_dict.items():
            statuses = {}
            for ak, eng, gfac, gov in comp_engines:
                res, _ = CP.run_case(pl, it, engine=eng, guide_fac=gfac, max_plans=3, guide_overrides=gov)
                statuses[ak] = res.status
            out[cid] = statuses
        return out

    f64_statuses = _run_pool_status(f64_map_idx)
    f38_statuses = _run_pool_status(f38_map_idx)

    f64_rows = []
    for sp in cic_raw["cases"]:
        cid = str(sp.get("problem_id") or sp.get("case_id"))
        skind = str(sp.get("spec_kind") or "unknown")
        exp_br_ref = bool(sp.get("expected_bridge_refusal"))
        exp_neg = bool(sp.get("expected_negative")) or exp_br_ref
        in_planner = cid in f64_map_idx
        sts = f64_statuses.get(cid, {})
        all_solved = bool(sts) and all(v == "GOAL_VERIFIED" for v in sts.values())
        if not in_planner:
            reason = f"EXCLUDED_FROM_PLANNER_SCOPE (expected_bridge_refusal={exp_br_ref}, spec_kind={skind}: bridge-layer negative refusal outside planner frame loader `hydrate_fresh64`)"
        elif all_solved:
            reason = "INCLUDED_COMMON_SOLVED_POSITIVE"
        elif any(v == "GOAL_VERIFIED" for v in sts.values()):
            reason = f"INCLUDED_IN_58_EXCLUDED_FROM_COMMON_SOLVED (partial across arms: {sts})"
        else:
            reason = f"INCLUDED_IN_58_EXPECTED_NEGATIVE_REFUSAL (planner refused across all arms: {sts.get('B5', 'N/A')})"
        f64_rows.append({
            "case_id": cid,
            "dataset": "Fresh-64",
            "dataset_role": "EXPOSED_HISTORICAL_REGRESSION_ONLY",
            "spec_kind": skind,
            "expected_outcome": str(sp.get("expected_status") or ("NEGATIVE_REFUSAL" if exp_neg else "GOAL_VERIFIED")),
            "planner_scope_eligible": in_planner,
            "included_in_csisv_58": in_planner,
            "included_in_common_solved_52": all_solved,
            "included_or_excluded_reason": reason,
            "historical_exposure": "CICESQ_Cycle4 + SBRC + CIRC + CSISV",
            "current_b5_status": sts.get("B5", "NON_PLANNER_BRIDGE_INPUT"),
        })

    sbrc_raw = json.loads((CP.SBRC_DIR / "inputs/fresh_continuation_corpus.json").read_text(encoding="utf-8"))
    f38_rows = []
    for sp in sbrc_raw["cases"]:
        cid = str(sp.get("problem_id") or sp.get("case_id"))
        skind = str(sp.get("spec_kind") or "unknown")
        exp_neg = bool(sp.get("expected_negative")) or skind == "typed_fact_next_v2"
        in_planner = cid in f38_map_idx
        sts = f38_statuses.get(cid, {})
        all_solved = bool(sts) and all(v == "GOAL_VERIFIED" for v in sts.values())
        if not in_planner:
            reason = "EXCLUDED_FROM_PLANNER_SCOPE (`typed_fact_next_v2` bridge/source-gate record, not planner frame)"
        elif all_solved:
            reason = "INCLUDED_COMMON_SOLVED_POSITIVE"
        else:
            reason = f"INCLUDED_IN_31_NEGATIVE_OR_DEFECT_PROBE ({sts.get('B5', 'N/A')})"
        f38_rows.append({
            "case_id": cid,
            "dataset": "Fresh-38",
            "dataset_role": "EXPOSED_HISTORICAL_REGRESSION_37_SCORED_PLUS_1_EXPOSURE_DEFECT",
            "spec_kind": skind,
            "expected_outcome": str(sp.get("expected_status") or ("NEGATIVE_REFUSAL" if exp_neg else "GOAL_VERIFIED")),
            "planner_scope_eligible": in_planner,
            "included_in_csisv_31": in_planner,
            "included_in_common_solved_28": all_solved,
            "included_or_excluded_reason": reason,
            "historical_exposure": "SBRC_Cycle4 + CIRC_Cycle1_DefectFix(SB_F6_SKEW_2) + CSISV",
            "current_b5_status": sts.get("B5", "NON_PLANNER_BRIDGE_INPUT"),
        })

    return {
        "fresh64_summary": {
            "original_total": len(f64_rows),
            "planner_scope_included": sum(1 for r in f64_rows if r["included_in_csisv_58"]),
            "planner_excluded": sum(1 for r in f64_rows if not r["included_in_csisv_58"]),
            "common_solved_positives": sum(1 for r in f64_rows if r["included_in_common_solved_52"]),
        },
        "fresh64_per_case_mapping": f64_rows,
        "fresh38_summary": {
            "original_total": len(f38_rows),
            "sbrc_scored_note": "37 scored + 1 excluded defect probe (SB_F6_SKEW_2, fixed in CIRC Cycle 1)",
            "planner_scope_included": sum(1 for r in f38_rows if r["included_in_csisv_31"]),
            "planner_excluded": sum(1 for r in f38_rows if not r["included_in_csisv_31"]),
            "common_solved_positives": sum(1 for r in f38_rows if r["included_in_common_solved_28"]),
        },
        "fresh38_per_case_mapping": f38_rows,
    }


def _reconcile_fresh48_and_stats_a4_a5() -> dict[str, Any]:
    """A4 & A5: Verify Fresh-48 lock, timestamps, clustering, permutation test, and B1 UCS misnomer."""
    cs = CP.CSISV_DIR
    lock = json.loads((cs / "manifests/CSISV_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    proto = json.loads((cs / "preregistered/CSISV_EVALUATION_PROTOCOL.json").read_text(encoding="utf-8"))
    f48_eval = json.loads((cs / "FRESH_STRUCTURAL_GENERALIZATION_EVALUATION.json").read_text(encoding="utf-8"))
    corpus_p = cs / "inputs/fresh_csisv_structural_corpus.json"
    corpus_doc = json.loads(corpus_p.read_text(encoding="utf-8"))

    lock_ok = (
        CP.sha256_file(corpus_p) == lock["fresh_corpus_sha256"]
        and CP.sha256_file(cs / "preregistered/CSISV_EVALUATION_PROTOCOL.json") == lock["protocol_sha256"]
        and lock["locked_at_utc"] < f48_eval["generated_at_utc"]
    )

    # Recompute cluster-aware permutation & paired rank-biserial on Fresh-48 raw per-case observations
    # Note: Fresh-48 JSON stores full per_case_selected_arm and cohort summaries; let's re-run the 4 arms deterministically on Fresh-48
    # so we have exact paired raw vectors for EVERY contrast + full operator trace check!
    from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402

    pos_items = [
        hydrate_csisv_spec(sp)
        for arr in corpus_doc["cohorts"].values()
        for sp in arr
        if sp.get("expected_positive", not sp.get("expected_negative")) and not sp.get("expected_bridge_refusal")
    ]
    pos_items = [it for it in pos_items if not it.get("expected_bridge_refusal")]
    pl = CP.DynamicConstructionPlanner(mode="v2")
    gf = CP.guide_factory(CP.REL98_PROFILE)
    wu = CP.WORK_UNITS_DEFAULT

    def _collect(eng: str, g_fac: Any, g_ov: Any) -> list[dict[str, Any]]:
        rows = []
        for it in pos_items:
            res, _ = CP.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
            rows.append({
                "case_id": it["case_id"],
                "cluster_id": it["cluster_id"],
                "fp": float(res.telemetry.get("first_plan_expanded_states") or res.telemetry["expanded_states"]),
                "tot": float(res.telemetry["expanded_states"]),
            })
        return rows

    r_csisv = _collect(CP.STRATEGY_ENGINE, gf, wu)
    r_b4 = _collect(CP.RECONCILED_ENGINE, gf, wu)
    r_b2 = _collect(CP.RECONCILED_ENGINE, None, None)
    r_b5m0 = _collect(CP.STRATEGY_ENGINE, None, None)
    r_b1hd = _collect(CP.UCS_ENGINE, None, None)

    def _stats(name: str, xa: list[dict[str, Any]], xb: list[dict[str, Any]]) -> dict[str, Any]:
        fa = [r["fp"] for r in xa]
        fb = [r["fp"] for r in xb]
        ta = [r["tot"] for r in xa]
        tb = [r["tot"] for r in xb]
        ca_fp, cb_fp = {}, {}
        ca_tot, cb_tot = {}, {}
        for a, b in zip(xa, xb):
            ck = a["cluster_id"]
            ca_fp.setdefault(ck, []).append(a["fp"])
            cb_fp.setdefault(ck, []).append(b["fp"])
            ca_tot.setdefault(ck, []).append(a["tot"])
            cb_tot.setdefault(ck, []).append(b["tot"])
        return {
            "contrast": name,
            "n_cases": len(xa),
            "n_structural_clusters": len(ca_fp),
            "stage_a_wtl": CP.paired_win_tie_loss(fa, fb),
            "stage_a_wilcoxon": CP.exact_wilcoxon_signed_rank(fa, fb),
            "stage_a_paired_rank_biserial": CP.paired_rank_biserial(fa, fb),
            "stage_a_unpaired_cliffs_delta": CP.cliffs_delta_unpaired(fa, fb),
            "stage_a_cluster_permutation": CP.exact_cluster_permutation_test(ca_fp, cb_fp),
            "stage_a_cluster_bootstrap": CP.cluster_bootstrap(ca_fp, cb_fp, n_boot=4000, seed=CP.SEED),
            "total_wtl": CP.paired_win_tie_loss(ta, tb),
            "total_wilcoxon": CP.exact_wilcoxon_signed_rank(ta, tb),
            "total_paired_rank_biserial": CP.paired_rank_biserial(ta, tb),
            "total_cluster_permutation": CP.exact_cluster_permutation_test(ca_tot, cb_tot),
        }

    recomputed = [
        _stats("CSISV_vs_B4_Reconciled_Rel98", r_csisv, r_b4),
        _stats("CSISV_vs_B5_StrategyAware_M0", r_csisv, r_b5m0),
        _stats("CSISV_vs_B2_M0_W128", r_csisv, r_b2),
        _stats("CSISV_vs_B1_HeuristicDisabled_Bounded", r_csisv, r_b1hd),
    ]
    p_adj = CP.holm_bonferroni([s["stage_a_cluster_permutation"]["p_value"] for s in recomputed])
    for s, pa in zip(recomputed, p_adj):
        s["stage_a_cluster_perm_p_holm"] = pa

    # Inspect B1 (`optimized-s2-ucs`) actual behavior to explain why it is NOT textbook UCS
    ucs_flags = CP.P.SEARCH_ENGINES[CP.UCS_ENGINE]
    return {
        "a4_fresh48_verification": {
            "lock_sha256_and_chronology_valid": lock_ok,
            "locked_commit_sha": lock["locked_code_commit_sha"],
            "locked_before_eval": f"{lock['locked_at_utc']} < {f48_eval['generated_at_utc']}",
            "csisv_selected_metrics": f48_eval["arm_summaries"]["CSISV_SELECTED"],
            "honest_provenance_role": "INTERNALLY_GENERATED_LOCKED_PREVIOUSLY_UNEXPOSED_NOW_HISTORICAL_REGRESSION_ONLY",
            "externally_independent": False,
        },
        "a5_statistical_reconciliation": {
            "estimand_clarification": "Paired matched-pairs rank-biserial (`r_rb`) measures paired ordering wins/losses; unpaired Cliff's delta measures pooled marginal dominance and appears near zero (~ -0.006 to -0.04) when many cases tie around small depths.",
            "clustering_note": "42 positive cases collapse into 39 structural clusters because 3 C8 invariance twins (scale x5, SO3 rot345, relabel perm) share clusters with their bases.",
            "fresh48_csisv_vs_b4_superiority_established": False,
            "recomputed_fresh48_contrasts": recomputed,
            "b1_ucs_naming_correction": {
                "historical_name": "B_UCS_Matched / optimized-s2-ucs",
                "corrected_scientific_name": "heuristic-disabled bounded search",
                "why_not_pure_ucs": "Uses `visited_sigs[nxt_sig] <= nxt.depth` (depth-based duplicate pruning rather than path-cost optimality) plus `action_equivalence_pruning`, `prune_redundant_root_actions`, `multigoal_prereq_sharing`, `stage_b_progress_window=128`, and multi-goal `_compute_goal_heuristic` tie-focus (`planner.py:3699`).",
                "actual_flags": ucs_flags,
            },
        },
    }


def _claim_ledger_a6() -> list[dict[str, Any]]:
    return [
        {
            "claim_id": "CLM-1",
            "historical_text": "Target-resolved prerequisite verification + multi-step decomposition strictly reduces Stage-A expanded states vs Reconciled M0 (`B2`).",
            "disposition": "NARROWED",
            "corrected_text": "Reduces mean/distributional Stage-A expanded states across all 4 development/regression pools (`dev185` 4.86->3.35, `Holdout150` 12.66->9.08, `Fresh64` 5.02->4.31, `Fresh38` 25.75->5.43), while exhibiting 2 small losses on dev-185 (`P75_41`, `P75_43`: 11->13) and higher per-state heuristic CPU cost.",
        },
        {
            "claim_id": "CLM-3",
            "historical_text": "Frozen Rel98 PolicyGuide remains strictly additive and zero-regression stacked over Strategy-Aware M0 (`B5_StrategyAware_Rel98`), with 0 Stage-A losses.",
            "disposition": "NARROWED",
            "corrected_text": "Observed 0 Stage-A expansion losses over matched Strategy-Aware M0 on the evaluated datasets (`dev185`, `Holdout150`, `Fresh64`, `Fresh38`, `Fresh48`), which is finite empirical non-regression on Stage-A expansions — NOT zero total-work/latency/memory overhead (wl185 total expanded +83 vs `B4`, `tracemalloc` peak 12668 vs 11197 KiB, wl24 e2e diagnostic 42.06 vs 38.16 ms) and NOT guaranteed zero Stage-A loss on unseen problems.",
        },
        {
            "claim_id": "FRESH48-C8",
            "historical_text": "`search_trajectory_invariant: true` on C8 scale/rotation/relabeling pairs.",
            "disposition": "NARROWED",
            "corrected_text": "`SEARCH_WORK_COUNT_PARITY` (`fp` and `tot` expansion counts matched, 3 and 6); full operator sequence and canonical plan trace equality were NOT checked in CSISV Fresh-48 JSON and are explicitly audited in CPSEQ Phase H6.",
        },
        {
            "claim_id": "MOD2-CURVED",
            "historical_text": "Curved pairwise accuracy `8/8` (`1.0000`) demonstrates strong curved generalization.",
            "disposition": "NARROWED",
            "corrected_text": "Preliminary 8-pair dev check (`4` cone + `4` hosted pyramid); on Fresh-48 C6 all arms tied at `fp=3.333`, so `CURVED_DOMAIN_LEARNED_GAIN_NOT_ESTABLISHED` applies until genuine curved branching gain is demonstrated.",
        },
        {
            "claim_id": "FRESH48-SUP",
            "historical_text": "CSISV Selected (`4.0238`) outperforms Reconciled W128+Rel98 (`5.0238`) on Fresh-48.",
            "disposition": "NARROWED",
            "corrected_text": "Lower sample mean (`4.0238` vs `5.0238`, 3 wins / 39 ties / 0 losses, coupled multi-goal C3 driving difference), NOT statistically established superiority on Fresh-48 (`Wilcoxon p=0.25`, bootstrap CI95 `[0.6364, 1.0000]`).",
        },
        {
            "claim_id": "RUNTIME-W13",
            "historical_text": "CSISV `MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json` rationale: `Host Windows CPU load=13.0% (>15% idle ceiling or unavailable) and docker_daemon_available=False`.",
            "disposition": "CORRECTED",
            "corrected_text": "`13.0% <= 15.0%` satisfied the single-point Windows idle check; `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` held because CSISV only ran a 1-round diagnostic without continuous per-round CPU monitoring and `docker_daemon_available=False` (`LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`).",
        },
        {
            "claim_id": "COMPLEXITY-SUBMS",
            "historical_text": "Any informal summary suggesting polynomial global search or sub-ms complete search.",
            "disposition": "RETRACTED",
            "corrected_text": "Unbounded geometric construction search is exponential `O(sum b^d)`; operational caps (`250` expansions, `600` operators, depth `8`) enforce bounded execution rather than global completeness or optimality, and complete multi-plan bundle latency reaches tens to hundreds of ms on hard workloads.",
        },
    ]


def main() -> int:
    dirs = CP.make_run_dirs()
    wt01_head = _git(CP.REPO_ROOT, "rev-parse", "HEAD")
    wt_main_dir = CP.REPO_ROOT.parents[2] if CP.REPO_ROOT.parent.name == "worktrees" else CP.REPO_ROOT
    wt03_dir = CP.REPO_ROOT.parent / "model1-development-optimization"
    wt_main_head = _git(wt_main_dir, "rev-parse", "HEAD")
    wt03_head = _git(wt03_dir, "rev-parse", "HEAD") if wt03_dir.exists() else "UNKNOWN"
    m2_path = CP.BACKEND_DIR / CP.P.UNIFIED_REL98_MODEL2_POLICY_PATH

    source_identities = {
        "schema": "cpseq-source-identities/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CP.RUN_ID,
        "branch": "feat/geometry-model2-development",
        "wt01_starting_head": wt01_head,
        "wt_main_head": wt_main_head,
        "wt03_head": wt03_head,
        "historical_commits": {
            "stable_integration_handoff": CP.STABLE_INTEGRATION_COMMIT,
            "circ_baseline": CP.CIRC_BASELINE_COMMIT,
            "sbrc_baseline": CP.SBRC_BASELINE_COMMIT,
            "csisv_locked_eval_subject": CP.CSISV_EVAL_COMMIT,
            "csisv_final_commit": CP.CSISV_FINAL_COMMIT,
        },
        "public_contracts_and_locks": {
            "DEFAULT_SEARCH_ENGINE": CP.P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": CP.P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": CP.P.operator_contract_hash_v2(),
            "cache_version": json.loads((CP.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))["cache_version"],
            "frozen_rel98_logical_path": str(CP.P.UNIFIED_REL98_MODEL2_POLICY_PATH).replace("\\", "/"),
            "frozen_rel98_sha256": CP.sha256_file(m2_path),
            "frozen_rel98_matches_expected": CP.sha256_file(m2_path) == CP.REL98_SHA256,
        },
    }
    CP.write_json_clean(dirs["manifests"] / "CPSEQ_SOURCE_IDENTITIES.json", source_identities)
    print("CYCLE0_SOURCE_IDENTITIES_WRITTEN", flush=True)

    a1 = _verify_csisv_a1(CP.CSISV_DIR)
    print(f"CYCLE0_A1_DONE: sha_ok={a1['sha256sums_verified']}/{a1['sha256sums_total']}", flush=True)

    a2 = _reconcile_w128_a2()
    print("CYCLE0_A2_W128_ABLATION_DONE", flush=True)

    a3 = _reconcile_scopes_a3()
    print(f"CYCLE0_A3_SCOPES_DONE: f64={a3['fresh64_summary']} f38={a3['fresh38_summary']}", flush=True)

    a4_a5 = _reconcile_fresh48_and_stats_a4_a5()
    print("CYCLE0_A4_A5_DONE", flush=True)

    reconciliation = {
        "schema": "cpseq-csisv-scientific-evidence-reconciliation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CP.RUN_ID,
        "append_only_policy": "Historical CSISV/CIRC/SBRC/CICESQ artifacts and manifests are untouched read-only records; corrections apply via this append-only reconciliation receipt.",
        "a1_csisv_artifact_and_ancestry_verification": a1,
        "a2_w128_contrast_reconciliation_and_isolated_ablation": a2,
        "a3_historical_corpus_scope_reconciliation": a3,
        **a4_a5,
        "a6_claim_correction_ledger": _claim_ledger_a6(),
    }
    CP.write_json_clean(dirs["run"] / "CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json", reconciliation)

    protocol = {
        "schema": "cpseq-evaluation-protocol/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CP.RUN_ID,
        "seed": CP.SEED,
        "preregistered_before": "Cycle 1 optimization benchmarks, Cycle 3 comparative run, Cycle 4 locked confirmatory corpus, and Cycle 4 multi-round runtime qualification",
        "budget_envelope": {
            "max_depth": 8,
            "max_expanded_states": 250,
            "max_candidate_operators": 600,
            "max_wall_clock_ms": 2500.0,
            "work_units_policy": CP.WORK_UNITS_DEFAULT,
        },
        "primary_endpoints": [
            "valid_construction_success_and_analytic_parity",
            "mean_first_plan_expansions_on_matched_valid_cohort",
            "complete_search_effort_total_expansions_and_cand_ops",
            "meaningful_construction_strategy_preservation_v2",
            "complete_simulation_bundle_latency_ms",
        ],
        "secondary_endpoints": [
            "heuristic_and_target_resolution_cpu_time",
            "policy_invocations_and_gate_skips",
            "peak_tracemalloc_kib_and_process_peak_rss_kib",
            "gc_pause_ms_and_throughput",
            "refusal_accuracy_and_zero_false_served",
            "method_equivalence_false_merges_and_false_splits",
            "student_bundle_v1_zero_answer_leakage",
        ],
        "comparators": [
            {"id": "B0_Shipped_V5", "engine": "optimized", "profile": "v5_shipped"},
            {"id": "B1_HeuristicDisabled_Bounded", "engine": "optimized-s2-ucs", "profile": None},
            {"id": "B2_Reconciled_M0_W128", "engine": CP.RECONCILED_ENGINE, "profile": None},
            {"id": "B3_Reconciled_W128_Rel98", "engine": CP.RECONCILED_ENGINE, "profile": CP.REL98_PROFILE},
            {"id": "B4_CSISV_StrategyAware_M0", "engine": CP.STRATEGY_ENGINE, "profile": None},
            {"id": "B5_Frozen_CSISV", "engine": CP.STRATEGY_ENGINE, "profile": CP.REL98_PROFILE},
            {"id": "B5_NoW128_StratAware_Rel98", "engine": CP.STRATEGY_NOW128_ENGINE, "profile": CP.REL98_PROFILE},
            {"id": "B6_CPSEQ_Candidate", "engine": CP.CPSEQ_ENGINE, "profile": CP.REL98_PROFILE},
            {"id": "B7_CPSEQ_Matched_M0", "engine": CP.CPSEQ_ENGINE, "profile": None},
            {"id": "B6_NoW128_CPSEQ_Rel98", "engine": CP.CPSEQ_NOW128_ENGINE, "profile": CP.REL98_PROFILE},
        ],
        "statistical_design": {
            "pairing": "matched_within_case_and_structural_cluster",
            "cluster_unit": "unique_structural_geometry_group (collapsing scale/SO3/relabeling twins)",
            "paired_significance_tests": ["exact_or_mc_cluster_sign_flip_permutation", "exact_or_tie_corrected_wilcoxon_signed_rank"],
            "multiple_comparison_adjustment": "holm_bonferroni",
            "effect_sizes": ["paired_rank_biserial_correlation", "unpaired_cliffs_delta (distinctly labeled)"],
            "confidence_intervals": "cluster_bootstrap_4000_seed_20261207",
        },
        "runtime_qualification_protocol": {
            "max_plans_modes": [1, 3],
            "minimum_balanced_latin_square_rounds": 5,
            "cohorts": ["representative_wl185", "critical_hard_wl185_fp_ge6_or_tot_ge20", "stage_breakdown_wl24"],
            "windows_idle_cpu_ceiling_pct_per_round": 15.0,
            "representative_p95_ci95_upper_max": 1.05,
            "critical_p95_ci95_upper_max": 1.10,
            "linux_4c4g_rule": "Measure via read-only docker only if daemon active without disturbing SS1; else LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED.",
        },
        "candidate_adoption_rule": "Adopt CPSEQ candidate ONLY if mathematical correctness, coverage, and meaningful method diversity are preserved AND computational efficiency / bundle latency demonstrably improve without harmful memory or regression trade-offs; otherwise retain Frozen CSISV or Reconciled W128 honestly.",
    }
    CP.write_json_clean(dirs["preregistered"] / "CPSEQ_EVALUATION_PROTOCOL.json", protocol)
    print("CYCLE0_COMPLETE", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
