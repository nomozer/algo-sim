# -*- coding: utf-8 -*-
"""Shared AMOCL evaluation core: separated denominators, Stage-A/B tracking, 4-counter diversity, and M1-M8 gates."""
from __future__ import annotations

import collections
from dataclasses import replace
import math
import random
import statistics
import time
from typing import Any, Callable

import dcp_eval_core as DC
from app.simulation.construction import policy as P
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.geometry import exact as E  # noqa: F401
from app.simulation.construction.graph import validate_construction_graph
from app.simulation.construction.presentation_adapter import (
    _method_theorem_family,
    classify_alternative_plan_pair,
    compile_multiplan_scene3d_bundle,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene


def _p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil(0.95 * len(s))) - 1))
    return round(float(s[idx]), 3)


def _p50(vals: list[float]) -> float:
    if not vals:
        return 0.0
    return round(float(statistics.median(vals)), 3)


def _clustered_ratio_bootstrap(
    pairs: list[tuple[str, float, float]],
    *,
    n_boot: int = 800,
    seed: int = 20261204,
) -> dict[str, Any]:
    """Structural-group-clustered bootstrap CI95 for sum(cand) / sum(base)."""
    if not pairs:
        return {"ratio": 1.0, "ci95_low": 1.0, "ci95_high": 1.0, "n_clusters": 0}
    by_cluster: dict[str, list[tuple[float, float]]] = {}
    for gkey, cv, bv in pairs:
        by_cluster.setdefault(str(gkey or "default"), []).append((float(cv), float(bv)))
    clusters = list(by_cluster.values())
    n_c = len(clusters)
    tot_c = sum(cv for _, cv, _ in pairs)
    tot_b = sum(bv for _, _, bv in pairs)
    point = round(tot_c / max(1e-9, tot_b), 4)
    if n_c <= 1:
        return {"ratio": point, "ci95_low": point, "ci95_high": point, "n_clusters": n_c}

    rng = random.Random(seed)
    c_sums = [(sum(x[0] for x in cl), sum(x[1] for x in cl)) for cl in clusters]
    ratios: list[float] = []
    for _ in range(n_boot):
        sc = sb = 0.0
        for _ in range(n_c):
            cs, bs = c_sums[rng.randrange(n_c)]
            sc += cs
            sb += bs
        ratios.append(sc / max(1e-9, sb))
    ratios.sort()
    lo = ratios[max(0, int(0.025 * n_boot))]
    hi = ratios[min(n_boot - 1, int(0.975 * n_boot))]
    return {
        "ratio": point,
        "ci95_low": round(lo, 4),
        "ci95_high": round(hi, 4),
        "n_clusters": n_c,
    }


def _wtl(cand_vals: list[float], base_vals: list[float]) -> dict[str, int]:
    wins = ties = losses = 0
    for c, b in zip(cand_vals, base_vals):
        if c < b:
            wins += 1
        elif c > b:
            losses += 1
        else:
            ties += 1
    return {"wins": wins, "ties": ties, "losses": losses}


def compute_amocl_metrics(
    per_case_rows: list[dict[str, Any]],
    baseline_rows: list[dict[str, Any]] | None = None,
    *,
    par2_ms_cap: float = 2000.0,
) -> dict[str, Any]:
    """Compute strictly separated positive/all-input denominators, Stage-A/B efforts, quality & diversity."""
    pos_rows = [r for r in per_case_rows if r.get("expected_positive", True)]
    neg_rows = [r for r in per_case_rows if not r.get("expected_positive", True)]
    pos_solved = [r for r in pos_rows if r.get("solved_valid")]
    pos_failed = [r for r in pos_rows if not r.get("solved_valid")]
    neg_refused = [r for r in neg_rows if r.get("status") != "GOAL_VERIFIED"]
    false_served = [str(r["case_id"]) for r in neg_rows if r.get("status") == "GOAL_VERIFIED"]

    pos_exp = [float(r.get("expanded_states", 0)) for r in pos_rows]
    pos_cand = [float(r.get("candidate_ops", 0)) for r in pos_rows]
    pos_ms = [float(r.get("wall_ms", 0.0)) for r in pos_rows]
    censored_ms = [
        float(r.get("wall_ms", 0.0)) if r.get("solved_valid") else max(float(r.get("wall_ms", 0.0)), par2_ms_cap) * 2.0
        for r in pos_rows
    ]

    all_in_exp = [float(r.get("expanded_states", 0)) for r in per_case_rows]
    all_in_cand = [float(r.get("candidate_ops", 0)) for r in per_case_rows]
    all_in_ms = [float(r.get("wall_ms", 0.0)) for r in per_case_rows]
    solved_exp = [float(r.get("expanded_states", 0)) for r in pos_solved]

    failed_exp = [float(r.get("expanded_states", 0)) for r in pos_failed]
    failed_ms = [float(r.get("wall_ms", 0.0)) for r in pos_failed]
    neg_exp = [float(r.get("expanded_states", 0)) for r in neg_rows]
    neg_ms = [float(r.get("wall_ms", 0.0)) for r in neg_rows]

    # Stage-A (first plan) and Stage-B (continuation) efforts
    fp_solved_exp = [
        float(r["first_plan_expanded"]) for r in pos_solved if r.get("first_plan_expanded") is not None
    ]
    fp_all_pos_attempt_exp = [
        float(r["first_plan_expanded"])
        if (r.get("solved_valid") and r.get("first_plan_expanded") is not None)
        else float(r.get("expanded_states", 0))
        for r in pos_rows
    ]
    fp_ms = [float(r["first_plan_elapsed_ms"]) for r in pos_solved if r.get("first_plan_elapsed_ms") is not None]

    cont_rows = [
        r for r in pos_solved if int(r.get("plans_returned", 0)) >= 2 and r.get("first_plan_expanded") is not None
    ]
    cont_exp = [max(0.0, float(r.get("expanded_states", 0)) - float(r["first_plan_expanded"])) for r in cont_rows]
    cont_post_ms = [float(r.get("post_first_plan_search_ms", 0.0)) for r in cont_rows]
    bundle_ms = [float(r["complete_bundle_ms"]) for r in pos_solved if r.get("complete_bundle_ms") is not None]

    # Construction quality metrics
    p1_steps = [float(r["plan1_steps"]) for r in pos_solved if r.get("plan1_steps") is not None]
    p1_aux = [float(r["plan1_aux"]) for r in pos_solved if r.get("plan1_aux") is not None]
    allp_steps = [float(r["mean_plan_steps"]) for r in pos_solved if r.get("mean_plan_steps") is not None]
    allp_aux = [float(r["mean_plan_aux"]) for r in pos_solved if r.get("mean_plan_aux") is not None]

    # 4-counter meaningful method diversity
    alt_cls_counts: collections.Counter[str] = collections.Counter()
    multiplan_cases = 0
    alt_plans_tot = 0
    diff_method_plans = 0
    cases_multi_distinct = 0
    distinct_counts: list[int] = []
    for r in pos_solved:
        n_ret = int(r.get("plans_returned", 0))
        n_dist = int(r.get("distinct_method_count", 1 if n_ret >= 1 else 0))
        distinct_counts.append(n_dist)
        if n_ret >= 2:
            multiplan_cases += 1
            alt_plans_tot += n_ret - 1
        if n_dist >= 2:
            cases_multi_distinct += 1
        for k, v in (r.get("alternative_classifications") or {}).items():
            alt_cls_counts[k] += int(v)
            if k == "different_mathematical_method":
                diff_method_plans += int(v)

    failure_counts: dict[str, int] = {}
    unsolved_cases: list[dict[str, Any]] = []
    for r in pos_failed:
        code = str(r.get("failure_code") or r.get("status") or "UNKNOWN")
        failure_counts[code] = failure_counts.get(code, 0) + 1
        unsolved_cases.append({"case_id": r["case_id"], "status": r.get("status"), "code": code})

    plans_returned_total = sum(int(r.get("plans_returned", 0)) for r in per_case_rows)
    plans_replayed_total = sum(int(r.get("plans_replayed", 0)) for r in per_case_rows)
    plans_valid_total = sum(int(r.get("plans_valid", 0)) for r in per_case_rows)
    plans_failed_total = sum(int(r.get("plans_failed", 0)) for r in per_case_rows)

    out: dict[str, Any] = {
        "total_cases": len(per_case_rows),
        "positive_total": len(pos_rows),
        "positive_solved": len(pos_solved),
        "positive_solve_rate": round(len(pos_solved) / len(pos_rows), 4) if pos_rows else 0.0,
        "negative_total": len(neg_rows),
        "negative_refused": len(neg_refused),
        "false_served": false_served,
        "plans_returned_total": plans_returned_total,
        "plans_replayed_total": plans_replayed_total,
        "plans_valid_total": plans_valid_total,
        "plans_failed_total": plans_failed_total,
        # Strict separated denominators (Phase A4)
        "positive_attempt_mean_expanded": round(statistics.mean(pos_exp), 3) if pos_exp else 0.0,
        "positive_attempt_median_expanded": _p50(pos_exp),
        "positive_attempt_mean_candidate_ops": round(statistics.mean(pos_cand), 3) if pos_cand else 0.0,
        "positive_attempt_mean_wall_ms": round(statistics.mean(pos_ms), 3) if pos_ms else 0.0,
        "positive_attempt_wall_p95_ms": _p95(pos_ms),
        "censored_par2_wall_ms": round(statistics.mean(censored_ms), 3) if censored_ms else 0.0,
        "all_input_mean_expanded": round(statistics.mean(all_in_exp), 3) if all_in_exp else 0.0,
        "all_input_median_expanded": _p50(all_in_exp),
        "all_input_mean_candidate_ops": round(statistics.mean(all_in_cand), 3) if all_in_cand else 0.0,
        "all_input_mean_wall_ms": round(statistics.mean(all_in_ms), 3) if all_in_ms else 0.0,
        "all_input_wall_p95_ms": _p95(all_in_ms),
        "failed_positive_attempt_cost": {
            "count": len(pos_failed),
            "sum_expanded": round(sum(failed_exp), 1),
            "mean_expanded": round(statistics.mean(failed_exp), 3) if failed_exp else 0.0,
            "mean_wall_ms": round(statistics.mean(failed_ms), 3) if failed_ms else 0.0,
        },
        "negative_refusal_cost": {
            "count": len(neg_rows),
            "mean_expanded": round(statistics.mean(neg_exp), 3) if neg_exp else 0.0,
            "mean_wall_ms": round(statistics.mean(neg_ms), 3) if neg_ms else 0.0,
            "p95_wall_ms": _p95(neg_ms),
        },
        "solved_only_mean_expanded_legacy_biased": round(statistics.mean(solved_exp), 3) if solved_exp else 0.0,
        # Stage A & Stage B effort breakdown
        "c_first_mean_expanded": round(statistics.mean(fp_solved_exp), 3) if fp_solved_exp else 0.0,
        "c_first_all_pos_attempt_mean_expanded": round(statistics.mean(fp_all_pos_attempt_exp), 3) if fp_all_pos_attempt_exp else 0.0,
        "c_first_mean_ms": round(statistics.mean(fp_ms), 3) if fp_ms else 0.0,
        "c_first_p95_ms": _p95(fp_ms),
        "c_continue_multiplan_cases": len(cont_rows),
        "c_continue_mean_expanded": round(statistics.mean(cont_exp), 3) if cont_exp else 0.0,
        "c_continue_mean_wall_ms": round(statistics.mean(cont_post_ms), 3) if cont_post_ms else 0.0,
        "t_bundle_mean_ms": round(statistics.mean(bundle_ms), 3) if bundle_ms else 0.0,
        "t_bundle_p95_ms": _p95(bundle_ms),
        # Construction quality & 4-counter method diversity
        "c_construction_plan1_mean_steps": round(statistics.mean(p1_steps), 3) if p1_steps else 0.0,
        "c_aux_plan1_mean": round(statistics.mean(p1_aux), 3) if p1_aux else 0.0,
        "c_construction_all_plans_mean_steps": round(statistics.mean(allp_steps), 3) if allp_steps else 0.0,
        "c_aux_all_plans_mean": round(statistics.mean(allp_aux), 3) if allp_aux else 0.0,
        "diversity": {
            "multiplan_cases": multiplan_cases,
            "alternative_plans_total": alt_plans_tot,
            "different_method_plans": diff_method_plans,
            "cases_with_multiple_distinct_methods": cases_multi_distinct,
            "mean_distinct_methods_per_solved_case": round(statistics.mean(distinct_counts), 3) if distinct_counts else 0.0,
            "alternative_classifications": dict(sorted(alt_cls_counts.items())),
        },
        # Stage-separated policy / reuse telemetry totals
        "policy_telemetry_totals": {
            "stage_a_calls": sum(int(r.get("stage_a_calls", 0)) for r in per_case_rows),
            "stage_b_calls": sum(int(r.get("stage_b_calls", 0)) for r in per_case_rows),
            "policy_calls_total": sum(int(r.get("policy_calls_total", 0)) for r in per_case_rows),
            "policy_skipped_calls_total": sum(int(r.get("policy_skipped_calls_total", 0)) for r in per_case_rows),
            "stage_switch_events": sum(1 for r in per_case_rows if r.get("stage_switch_event")),
            "policy_ms_total": round(sum(float(r.get("policy_ms_total", 0.0)) for r in per_case_rows), 3),
            "stage_switch_rekey_ms_total": round(sum(float(r.get("stage_switch_rekey_ms", 0.0)) for r in per_case_rows), 3),
            "verification_cache_hits": sum(int(r.get("ver_cache_hits", 0)) for r in per_case_rows),
            "verification_cache_misses": sum(int(r.get("ver_cache_misses", 0)) for r in per_case_rows),
        },
        "failure_code_counts": dict(sorted(failure_counts.items())),
        "unsolved_positives": unsolved_cases,
        "plans_lost_cases": [],
        "plans_gained_cases": [],
        "solved_gained_cases": [],
        "solved_lost_cases": [],
    }

    if baseline_rows is not None:
        base_by_id = {str(r["case_id"]): r for r in baseline_rows}
        common_pairs = [
            (r, base_by_id[str(r["case_id"])])
            for r in pos_rows
            if r.get("solved_valid") and base_by_id.get(str(r["case_id"]), {}).get("solved_valid")
        ]
        if common_pairs:
            c_exp = [float(r.get("expanded_states", 0)) for r, _ in common_pairs]
            b_exp = [float(b.get("expanded_states", 0)) for _, b in common_pairs]
            c_ms = [float(r.get("wall_ms", 0.0)) for r, _ in common_pairs]
            b_ms = [float(b.get("wall_ms", 0.0)) for _, b in common_pairs]
            fp_pairs = [
                (r, b)
                for r, b in common_pairs
                if r.get("first_plan_expanded") is not None and b.get("first_plan_expanded") is not None
            ]
            c_fp = [float(r["first_plan_expanded"]) for r, _ in fp_pairs]
            b_fp = [float(b["first_plan_expanded"]) for _, b in fp_pairs]

            out["common_solved_count"] = len(common_pairs)
            out["common_solved_mean_expanded"] = round(statistics.mean(c_exp), 3)
            out["common_baseline_mean_expanded"] = round(statistics.mean(b_exp), 3)
            out["common_paired_ratio_expanded"] = round(sum(c_exp) / max(1e-9, sum(b_exp)), 4)
            out["common_solved_mean_wall_ms"] = round(statistics.mean(c_ms), 3)
            out["common_baseline_mean_wall_ms"] = round(statistics.mean(b_ms), 3)
            out["wins_ties_losses_total_expanded"] = _wtl(c_exp, b_exp)
            out["clustered_ci95_total_ratio"] = _clustered_ratio_bootstrap(
                [(str(r.get("group_key") or r.get("stratum") or r["case_id"]), float(r.get("expanded_states", 0)), float(b.get("expanded_states", 0))) for r, b in common_pairs]
            )
            if fp_pairs:
                out["common_first_plan_mean_expanded"] = round(statistics.mean(c_fp), 3)
                out["common_baseline_first_plan_mean_expanded"] = round(statistics.mean(b_fp), 3)
                out["common_first_plan_paired_ratio"] = round(sum(c_fp) / max(1e-9, sum(b_fp)), 4)
                out["wins_ties_losses_first_plan_expanded"] = _wtl(c_fp, b_fp)
                out["clustered_ci95_first_plan_ratio"] = _clustered_ratio_bootstrap(
                    [(str(r.get("group_key") or r.get("stratum") or r["case_id"]), float(r["first_plan_expanded"]), float(b["first_plan_expanded"])) for r, b in fp_pairs]
                )
        else:
            out["common_solved_count"] = 0
            out["common_paired_ratio_expanded"] = 1.0

        for r in pos_rows:
            cid = str(r["case_id"])
            b = base_by_id.get(cid)
            if not b:
                continue
            r_ok = bool(r.get("solved_valid"))
            b_ok = bool(b.get("solved_valid"))
            if r_ok and not b_ok:
                out["solved_gained_cases"].append(cid)
            elif b_ok and not r_ok:
                out["solved_lost_cases"].append(cid)
            r_pl = int(r.get("plans_valid", r.get("plans_returned", 0)))
            b_pl = int(b.get("plans_valid", b.get("plans_returned", 0)))
            if r_pl < b_pl:
                out["plans_lost_cases"].append({"case_id": cid, "baseline_plans": b_pl, "candidate_plans": r_pl})
            elif r_pl > b_pl:
                out["plans_gained_cases"].append({"case_id": cid, "baseline_plans": b_pl, "candidate_plans": r_pl})

    return out


def evaluate_single_case(
    planner: DynamicConstructionPlanner,
    *,
    case_id: str,
    stratum: str,
    group_key: str,
    frame: Any,
    goal_specs: tuple[Any, ...],
    expected_positive: bool,
    oracle_answers: dict[str, Any] | None = None,
    engine_selector: Any = "optimized-deep-prereq",
    max_plans: int = 3,
    budget_overrides: dict[str, Any] | None = None,
    policy_guide_factory: Callable[[Any, tuple[Any, ...], int], Any] | None = None,
    check_scene3d: bool = True,
    measure_diversity: bool = True,
    share_deadline: bool = True,
) -> dict[str, Any]:
    """Execute a single case cleanly, measure Stage-A/B telemetry & bundle time, and run uncached L0-L4 audit."""
    eng = engine_selector(frame, goal_specs) if callable(engine_selector) else str(engine_selector)
    b_kw: dict[str, Any] = {
        "max_plans": max_plans,
        "max_depth": 8,
        "max_expanded_states": 250,
        "max_candidate_operators": 600,
        "max_wall_clock_ms": 2000.0,
        **P.SEARCH_ENGINES[eng],
        **(budget_overrides or {}),
    }
    budget = SearchBudget(**b_kw)
    guide = policy_guide_factory(frame, goal_specs, max_plans) if policy_guide_factory is not None else None

    t0 = time.perf_counter()
    if guide is not None:
        res = P.plan_with_policy_fallback(
            planner,
            policy_guide=guide,
            share_deadline=share_deadline,
            frame=frame,
            goal_specs=goal_specs,
            budget=budget,
        )
    else:
        res = planner.plan(frame=frame, goal_specs=goal_specs, budget=budget)
    search_wall_ms = (time.perf_counter() - t0) * 1000.0

    # Measure complete bundle compilation ONCE and reuse Scene3D dicts for uncached L0-L4 verifier audit
    bundle = None
    bundle_wall_ms: float | None = None
    if check_scene3d and res.status == "GOAL_VERIFIED" and res.plans:
        tb0 = time.perf_counter()
        bundle = compile_multiplan_scene3d_bundle(frame, res.plans)
        bundle_wall_ms = search_wall_ms + (time.perf_counter() - tb0) * 1000.0
    elif res.status == "GOAL_VERIFIED":
        bundle_wall_ms = search_wall_ms

    # Always run independent UNCACHED verifier replay across every returned plan (without re-compiling Scene3D)
    if check_scene3d and bundle is not None:
        plans_t = tuple(getattr(res, "plans", ()) or ())
        bundle_plans = bundle.get("plans") or ()
        plans_returned = len(plans_t)
        plans_replayed = plans_valid = plans_failed = 0
        fail_det: list[dict[str, Any]] = []
        for idx_p, pl_obj in enumerate(plans_t):
            pg = getattr(pl_obj, "proof_graph", None)
            if pg is None:
                plans_failed += 1
                fail_det.append({"plan_index": idx_p, "stage": "missing_proof_graph"})
                continue
            plans_replayed += 1
            if not validate_construction_graph(pg).valid:
                plans_failed += 1
                fail_det.append({"plan_index": idx_p, "stage": "graph_dag"})
                continue
            sc3d = bundle_plans[idx_p].get("scene3d") if (idx_p < len(bundle_plans) and isinstance(bundle_plans[idx_p], dict)) else None
            if sc3d is None:
                plans_failed += 1
                fail_det.append({"plan_index": idx_p, "stage": "scene3d_missing"})
                continue
            v_rep = verify_full_proof_and_scene(pg, frame.chart_metric, scene3d=sc3d, strict_node_replay=True)
            if not v_rep.passed:
                plans_failed += 1
                fail_det.append({"plan_index": idx_p, "stage": "l0_l4_replay", "failure_code": v_rep.failure_code})
                continue
            if expected_positive and oracle_answers:
                p_ex_map = getattr(pl_obj, "answers_exact", None) or {}
                p0_ex = getattr(pl_obj, "answer_exact", None)
                ora_ok = True
                for gi, gs in enumerate(goal_specs):
                    ora = oracle_answers.get(str(gi)) or oracle_answers.get(gi)
                    if not ora:
                        continue
                    p_ex = p_ex_map.get(f"q{gi + 1}") or p_ex_map.get(str(gi)) or (p0_ex if gi == 0 else None)
                    if not DC.oracle_exact_match(gs.goal_kind, str(ora), p_ex, frame=frame, goal_spec=gs):
                        ora_ok = False
                        fail_det.append({"plan_index": idx_p, "stage": "oracle_mismatch", "goal_idx": gi})
                        break
                if not ora_ok:
                    plans_failed += 1
                    continue
            plans_valid += 1
        rep = {
            "plans_returned": plans_returned,
            "plans_replayed": plans_replayed,
            "plans_valid": plans_valid,
            "plans_failed": plans_failed,
            "all_valid": plans_returned == plans_valid and plans_failed == 0,
            "failure_details": fail_det,
        }
    else:
        rep = DC.verify_all_returned_plans(
            frame,
            goal_specs,
            res,
            oracle_answers=(oracle_answers if expected_positive else None),
            check_scene3d=False,
        )
    tel = res.telemetry or {}
    fb_meta = tel.get("policy_fallback") or {}
    total_exp = int(tel.get("expanded_states") or 0) + int(fb_meta.get("guided_expanded_states") or 0)
    pg_tel = fb_meta.get("guide") or tel.get("policy_guidance") or {}

    plan1_steps = plan1_aux = mean_plan_steps = mean_plan_aux = None
    alt_cls_map: dict[str, int] = {}
    distinct_method_count = 0
    if res.status == "GOAL_VERIFIED" and res.plans:
        p_steps = [len(p.presentation_graph.steps) for p in res.plans]
        p_aux = [len([o for o in p.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"]) for p in res.plans]
        plan1_steps = p_steps[0]
        plan1_aux = p_aux[0]
        mean_plan_steps = round(sum(p_steps) / len(p_steps), 3)
        mean_plan_aux = round(sum(p_aux) / len(p_aux), 3)
        fams = {_method_theorem_family(p.proof_graph) for p in res.plans}
        distinct_method_count = len(fams)
        if measure_diversity:
            if bundle is not None:
                for pd in bundle.get("plans") or ():
                    cls = str((pd.get("scene3d") or {}).get("diagnostics", {}).get("alternative_method_classification") or "unknown")
                    alt_cls_map[cls] = alt_cls_map.get(cls, 0) + 1
            else:
                alt_cls_map["primary_verified_method"] = 1
                base_p = res.plans[0]
                for p in res.plans[1:]:
                    cls = classify_alternative_plan_pair(base_p, p)
                    alt_cls_map[cls] = alt_cls_map.get(cls, 0) + 1

    stage_a_calls = int(pg_tel.get("stage_a_calls", tel.get("policy_calls_before_first_plan") or 0))
    stage_b_calls = int(pg_tel.get("stage_b_calls", tel.get("policy_calls_after_first_plan") or 0))
    vc_stats = tel.get("verification_cache") or {}

    return {
        "case_id": str(case_id),
        "stratum": str(stratum),
        "group_key": str(group_key),
        "expected_positive": bool(expected_positive),
        "engine_used": eng,
        "status": res.status,
        "failure_code": res.failure_code,
        "solved_valid": bool(res.status == "GOAL_VERIFIED" and rep["all_valid"] and rep["plans_valid"] >= 1),
        "expanded_states": total_exp,
        "candidate_ops": int(tel.get("candidate_operators_evaluated") or 0),
        "first_plan_expanded": tel.get("first_plan_expanded_states"),
        "first_plan_elapsed_ms": tel.get("first_plan_elapsed_ms"),
        "post_first_plan_search_ms": tel.get("post_first_plan_search_ms"),
        "wall_ms": round(search_wall_ms, 3),
        "complete_bundle_ms": round(bundle_wall_ms, 3) if bundle_wall_ms is not None else None,
        "plans_returned": rep["plans_returned"],
        "plans_replayed": rep["plans_replayed"],
        "plans_valid": rep["plans_valid"],
        "plans_failed": rep["plans_failed"],
        "plan1_steps": plan1_steps,
        "plan1_aux": plan1_aux,
        "mean_plan_steps": mean_plan_steps,
        "mean_plan_aux": mean_plan_aux,
        "distinct_method_count": distinct_method_count,
        "alternative_classifications": alt_cls_map,
        "stage_a_calls": stage_a_calls,
        "stage_b_calls": stage_b_calls,
        "policy_calls_total": int(pg_tel.get("calls") or (stage_a_calls + stage_b_calls)),
        "policy_skipped_calls_total": int(pg_tel.get("skipped_calls") or 0),
        "stage_switch_event": pg_tel.get("stage_switch_event"),
        "stage_switch_rekey_ms": float(pg_tel.get("stage_switch_rekey_ms") or 0.0),
        "policy_ms_total": float(pg_tel.get("policy_ms_total") or 0.0),
        "ver_cache_hits": int(vc_stats.get("hits") or 0),
        "ver_cache_misses": int(vc_stats.get("misses") or 0),
    }


def evaluate_amocl_gates(
    candidate_metrics: dict[str, Any],
    baseline_m0: dict[str, Any],
    strongest_frozen: dict[str, Any],
    forgetting_controls: dict[str, dict[str, Any]],
    invariance_audit: dict[str, Any],
    gate_spec: dict[str, Any],
    *,
    objective: str = "first_plan",  # "first_plan" | "continuation" | "full_search"
    artifact_identity_verified: bool = True,
    domain_safety_verified: bool = True,
    max_host_cpu_pct: float | None = None,
) -> dict[str, Any]:
    """Executable M1-M8 gate enforcing ALL mandatory checks (no single-metric bypass, no hardcoded PASS)."""
    min_gain = float(gate_spec.get("min_objective_gain_vs_m0", 0.10))
    max_lat_ratio = float(gate_spec.get("max_latency_p95_ratio", 1.10))
    max_full_search_reg = float(gate_spec.get("max_full_search_regression_ratio", 1.05))
    beat_frozen = bool(gate_spec.get("must_beat_or_match_strongest_frozen", True))

    forgetting_ok = bool(forgetting_controls)
    for _cname, ctrl in forgetting_controls.items():
        if len(ctrl.get("false_served") or ()) > 0 or int(ctrl.get("plans_failed_total", 0)) > 0:
            forgetting_ok = False
        if "min_positive_solved" in ctrl and int(ctrl.get("positive_solved", 0)) < int(ctrl["min_positive_solved"]):
            forgetting_ok = False
        if "min_negative_refused" in ctrl and int(ctrl.get("negative_refused", 0)) < int(ctrl["min_negative_refused"]):
            forgetting_ok = False
        if len(ctrl.get("plans_lost_cases") or ()) > 0:
            forgetting_ok = False

    if objective == "first_plan":
        cand_obj = float(candidate_metrics.get("c_first_all_pos_attempt_mean_expanded", 0.0))
        m0_obj = float(baseline_m0.get("c_first_all_pos_attempt_mean_expanded", 0.0))
        fr_obj = float(strongest_frozen.get("c_first_all_pos_attempt_mean_expanded", float("inf")))
        obj_gain_ok = m0_obj > 0.0 and cand_obj <= (1.0 - min_gain) * m0_obj
        # Full-search non-regression bound when qualifying a first-plan specialist
        m0_tot = float(baseline_m0.get("positive_attempt_mean_expanded", 0.0))
        cand_tot = float(candidate_metrics.get("positive_attempt_mean_expanded", 0.0))
        if m0_tot > 0.0 and cand_tot > max_full_search_reg * m0_tot:
            obj_gain_ok = False
        if beat_frozen and cand_obj > fr_obj + 1e-9:
            obj_gain_ok = False
    elif objective == "continuation":
        cand_obj = float(candidate_metrics.get("c_continue_mean_expanded", 0.0))
        m0_obj = float(baseline_m0.get("c_continue_mean_expanded", 0.0))
        fr_obj = float(strongest_frozen.get("c_continue_mean_expanded", float("inf")))
        cand_div = int((candidate_metrics.get("diversity") or {}).get("cases_with_multiple_distinct_methods", 0))
        m0_div = int((baseline_m0.get("diversity") or {}).get("cases_with_multiple_distinct_methods", 0))
        obj_gain_ok = m0_obj > 0.0 and ((cand_obj <= (1.0 - min_gain) * m0_obj and cand_div >= m0_div) or (cand_div > m0_div and cand_obj <= m0_obj))
        if beat_frozen and cand_obj > fr_obj + 1e-9 and cand_div <= int((strongest_frozen.get("diversity") or {}).get("cases_with_multiple_distinct_methods", 0)):
            obj_gain_ok = False
    else:
        cand_obj = float(candidate_metrics.get("positive_attempt_mean_expanded", 0.0))
        m0_obj = float(baseline_m0.get("positive_attempt_mean_expanded", 0.0))
        fr_obj = float(strongest_frozen.get("positive_attempt_mean_expanded", float("inf")))
        obj_gain_ok = m0_obj > 0.0 and cand_obj <= (1.0 - min_gain) * m0_obj
        if beat_frozen and cand_obj > fr_obj + 1e-9:
            obj_gain_ok = False

    lat_cap = max_lat_ratio * max(
        float(baseline_m0.get("positive_attempt_wall_p95_ms", 0.0)),
        float(strongest_frozen.get("positive_attempt_wall_p95_ms", 0.0)),
    )
    runtime_ok = float(candidate_metrics.get("positive_attempt_wall_p95_ms", float("inf"))) <= lat_cap

    checks = {
        "f5_invariance": bool(invariance_audit.get("f5_all_invariances_passed") is True),
        "zero_pre_execution_leakage": int(invariance_audit.get("pre_execution_leak_count", 1)) == 0,
        "artifact_identity_verified": bool(artifact_identity_verified),
        "positive_coverage_non_inferior": (
            int(candidate_metrics.get("positive_solved", 0)) >= int(baseline_m0.get("positive_solved", 0))
            and int(candidate_metrics.get("positive_solved", 0)) >= int(strongest_frozen.get("positive_solved", 0))
        ),
        "negative_refusal_100pct": (
            int(candidate_metrics.get("negative_refused", 0)) == int(candidate_metrics.get("negative_total", 0))
        ),
        "zero_wrong_served": len(candidate_metrics.get("false_served") or ()) == 0,
        "zero_unexplained_plan_loss": len(candidate_metrics.get("plans_lost_cases") or ()) == 0,
        "all_plan_replay_100pct": (
            int(candidate_metrics.get("plans_returned_total", 0)) > 0
            and int(candidate_metrics.get("plans_replayed_total", 0)) == int(candidate_metrics.get("plans_returned_total", 0))
            and int(candidate_metrics.get("plans_valid_total", 0)) == int(candidate_metrics.get("plans_returned_total", 0))
            and int(candidate_metrics.get("plans_failed_total", 0)) == 0
        ),
        "objective_specific_gain_met": bool(obj_gain_ok),
        "runtime_non_inferiority": bool(runtime_ok),
        "zero_forgetting": bool(forgetting_ok),
        "domain_safety_verified": bool(domain_safety_verified),
    }
    failed = [k for k, v in checks.items() if not v]
    passed = len(failed) == 0
    if not passed:
        verdict = "NO_REPRODUCIBLE_MULTI_OBJECTIVE_LEARNING_GAIN"
    elif objective == "first_plan":
        verdict = "FIRST_PLAN_SPECIALIZATION_VERIFIED"
    elif objective == "continuation":
        verdict = "CONTINUATION_SPECIALIZATION_VERIFIED"
    else:
        verdict = "MULTI_OBJECTIVE_LEARNING_GAIN_VERIFIED"
    return {
        "objective": objective,
        "checks": checks,
        "failed_checks": failed,
        "passed": passed,
        "verdict": verdict,
        "host_runtime_flag": "IDLE_HOST_RUNTIME_CONFIRMATION_PENDING" if (max_host_cpu_pct is not None and max_host_cpu_pct > 15.0) else None,
    }
