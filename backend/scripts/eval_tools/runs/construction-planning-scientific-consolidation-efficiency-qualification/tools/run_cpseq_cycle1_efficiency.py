# -*- coding: utf-8 -*-
"""CPSEQ Cycle 1: B1-B6 Profiling, Bit-Identical Heuristic Parity, Memory Accounting, and Controlled Efficiency Ablation.

Outputs:
- STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json
- raw/efficiency_profiling_receipt.json
"""
from __future__ import annotations

import cProfile
from dataclasses import replace
import gc
import pstats
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
from app.simulation.construction import prerequisites as PQ  # noqa: E402
from app.simulation.construction.presentation_adapter import canonical_method_signature_v2  # noqa: E402


PROFILE_COMPONENTS: tuple[tuple[str, str], ...] = (
    ("compute_strategy_aware_heuristic_fast", "compute_strategy_aware_heuristic_fast"),
    ("compute_strategy_aware_heuristic", "compute_strategy_aware_heuristic"),
    ("compute_dependency_aware_heuristic", "compute_dependency_aware_heuristic"),
    ("build_strategy_aware_prerequisite_plan", "build_strategy_aware_prerequisite_plan"),
    ("_build_prerequisite_plan_impl", "_build_prerequisite_plan_impl"),
    ("_is_goal_satisfied_fast", "_is_goal_satisfied_fast"),
    ("_resolve_line_obj_exact", "_resolve_line_obj_exact"),
    ("_resolve_plane_obj", "_resolve_plane_obj"),
    ("_resolve_point_obj_key", "_resolve_point_obj_key"),
    ("_resolve_object_by_ref", "_resolve_object_by_ref"),
    ("canonical_line_key", "canonical_line_key"),
    ("canonical_plane_key", "canonical_plane_key"),
    ("canonical_point_key", "canonical_point_key"),
    ("Line3.through", "through@line"),
    ("Plane3.through", "through@plane"),
    ("Plane3.signed_eval", "signed_eval"),
    ("Vec3.cross", "cross"),
    ("_generate_candidates", "_generate_candidates"),
    ("apply_operator", "apply_operator"),
)


def _select_hard_59(wl185: list[dict[str, Any]], wl24: list[dict[str, Any]]) -> list[dict[str, Any]]:
    wl24_ids = {it["case_id"] for it in wl24}
    out = [dict(it) for it in wl24]
    hard_kinds = {
        "circumscribed_sphere_radius",
        "circumscribed_sphere_surface_area",
        "circumscribed_sphere_volume",
        "inscribed_sphere_radius",
        "inscribed_sphere_surface_area",
        "inscribed_sphere_volume",
        "distance_skew_lines",
        "angle_line_plane",
        "angle_plane_plane",
        "sphere_plane_section_radius",
        "sphere_plane_section_area",
        "construct_sphere_plane_section",
    }
    extras = [
        it
        for it in wl185
        if it["case_id"] not in wl24_ids
        and (
            len(it["goal_specs"]) >= 2
            or any(gs.goal_kind in hard_kinds for gs in it["goal_specs"])
        )
    ]
    extras.sort(key=lambda x: str(x["case_id"]))
    out.extend(extras[: 59 - len(out)])
    assert len(out) == 59, f"Expected 59 hard subset cases, got {len(out)}"
    return out


def _extract_cprofile_components(prof: cProfile.Profile) -> dict[str, dict[str, Any]]:
    st = pstats.Stats(prof)
    by_label: dict[str, dict[str, Any]] = {
        name: {"calls": 0, "prim_calls": 0, "tottime_ms": 0.0, "cumtime_ms": 0.0}
        for name, _ in PROFILE_COMPONENTS
    }
    for (filename, _lineno, funcname), (cc, nc, tt, ct, _callers) in st.stats.items():
        fn_low = filename.replace("\\", "/").lower()
        for name, _ in PROFILE_COMPONENTS:
            if name == "Line3.through":
                matched = funcname == "through" and "exact.py" in fn_low and _lineno < 210
            elif name == "Plane3.through":
                matched = funcname == "through" and "exact.py" in fn_low and _lineno >= 210
            elif name == "Plane3.signed_eval":
                matched = funcname == "signed_eval" and "exact.py" in fn_low
            elif name == "Vec3.cross":
                matched = funcname == "cross" and "exact.py" in fn_low
            elif name == "apply_operator":
                matched = funcname == "apply_operator" and "operators.py" in fn_low
            else:
                matched = funcname == name and "construction" in fn_low
            if matched:
                rec = by_label[name]
                rec["calls"] += int(nc)
                rec["prim_calls"] += int(cc)
                rec["tottime_ms"] = round(rec["tottime_ms"] + tt * 1000.0, 3)
                rec["cumtime_ms"] = round(rec["cumtime_ms"] + ct * 1000.0, 3)
    return by_label


def _profile_arm(
    planner: Any,
    cases: list[dict[str, Any]],
    *,
    engine: str,
    guide_fac: Any = None,
) -> dict[str, Any]:
    prof = cProfile.Profile()
    results = []
    prof.enable()
    t0 = time.perf_counter()
    for it in cases:
        res, _ = C.run_case(
            planner,
            it,
            engine=engine,
            guide_fac=guide_fac,
            max_plans=3,
            guide_overrides=(C.WORK_UNITS_DEFAULT if guide_fac is not None else None),
        )
        results.append(res)
    wall_cprofile_ms = (time.perf_counter() - t0) * 1000.0
    prof.disable()
    return {
        "engine": engine,
        "cases": len(cases),
        "solved": sum(1 for r in results if r.plans),
        "fp_exp_sum": sum(int(r.telemetry.get("first_plan_expanded_states") or r.telemetry.get("expanded_states") or 0) for r in results),
        "tot_exp_sum": sum(int(r.telemetry.get("expanded_states") or 0) for r in results),
        "cprofile_wall_ms": round(wall_cprofile_ms, 2),
        "components": _extract_cprofile_components(prof),
    }


def _phase_and_memory_pass(
    planner: Any,
    cases: list[dict[str, Any]],
    *,
    engine: str,
    guide_fac: Any = None,
) -> dict[str, Any]:
    # Clean phase_profile pass (cProfile OFF)
    phase_totals: dict[str, float] = {}
    wall_ms = 0.0
    for it in cases:
        res, dt = C.run_case(
            planner,
            it,
            engine=engine,
            guide_fac=guide_fac,
            max_plans=3,
            guide_overrides=(C.WORK_UNITS_DEFAULT if guide_fac is not None else None),
            profiling=True,
        )
        wall_ms += dt
        pp = res.telemetry.get("phase_profile") or {}
        for k, v in pp.items():
            if k.endswith("_ms"):
                phase_totals[k] = round(phase_totals.get(k, 0.0) + float(v), 3)

    # Separate tracemalloc + PSAPI pass (cProfile OFF, GC normalized)
    gc.collect()
    rss_before = C.process_memory_kib()
    tracemalloc.start()
    try:
        for it in cases:
            C.run_case(
                planner,
                it,
                engine=engine,
                guide_fac=guide_fac,
                max_plans=3,
                guide_overrides=(C.WORK_UNITS_DEFAULT if guide_fac is not None else None),
                profiling=False,
            )
        curr_b, peak_b = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    rss_after = C.process_memory_kib()
    return {
        "engine": engine,
        "clean_wall_ms": round(wall_ms, 2),
        "phase_timings_ms": phase_totals,
        "tracemalloc_current_kib": round(curr_b / 1024.0, 2),
        "tracemalloc_peak_mib": round(peak_b / (1024.0 * 1024.0), 4),
        "process_rss_before": rss_before,
        "process_rss_after": rss_after,
    }


def _verify_exhaustive_heuristic_parity(
    planner: Any,
    pools: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    """Instrument compute_strategy_aware_heuristic_fast on every expanded + generated state across wl185 + Holdout150."""
    orig_fast = PQ.compute_strategy_aware_heuristic_fast
    total_calls = 0
    max_abs_diff = 0.0
    mismatches: list[dict[str, Any]] = []
    active_uid: str = ""

    def _checked_fast(state: Any, goal_specs: Any, ctx: Any) -> float:
        nonlocal total_calls, max_abs_diff
        val_fast = orig_fast(state, goal_specs, ctx)
        val_orig = PQ.compute_strategy_aware_heuristic(state, goal_specs)
        total_calls += 1
        diff = abs(float(val_fast) - float(val_orig))
        if diff > max_abs_diff:
            max_abs_diff = diff
        if diff != 0.0 and len(mismatches) < 10:
            mismatches.append(
                {
                    "uid": active_uid,
                    "val_fast": val_fast,
                    "val_orig": val_orig,
                    "goals": [g.goal_kind for g in goal_specs],
                }
            )
        return val_fast

    from app.simulation.construction import planner as PL

    PL.compute_strategy_aware_heuristic_fast = _checked_fast
    try:
        for pname in ("development_185", "Holdout150"):
            for it in pools[pname]:
                active_uid = str(it.get("uid") or it["case_id"])
                C.run_case(
                    planner,
                    it,
                    engine=C.CPSEQ_ENGINE,
                    guide_fac=None,
                    max_plans=3,
                )
    finally:
        PL.compute_strategy_aware_heuristic_fast = orig_fast

    return {
        "pools_checked": ["development_185", "Holdout150"],
        "state_goal_evaluations_checked": total_calls,
        "max_abs_diff": max_abs_diff,
        "bit_identical": max_abs_diff == 0.0 and len(mismatches) == 0,
        "mismatches": mismatches,
    }


def _run_ablation_pool(
    planner: Any,
    pool_name: str,
    cases: list[dict[str, Any]],
    arms: tuple[tuple[str, str, Any], ...],
    *,
    ref_label: str,
    repeats: int = 2,
) -> dict[str, Any]:
    """Balanced interleaved measurement across arms."""
    per_arm_rows: dict[str, list[dict[str, Any]]] = {label: [] for label, _, _ in arms}
    per_arm_walls: dict[str, dict[str, list[float]]] = {label: {} for label, _, _ in arms}

    # Warmup first few cases once
    for it in cases[:5]:
        for _label, eng, gf in arms:
            C.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=3, guide_overrides=(C.WORK_UNITS_DEFAULT if gf is not None else None))

    for r_idx in range(repeats):
        ordered_arms = arms if (r_idx % 2 == 0) else tuple(reversed(arms))
        for label, eng, gf in ordered_arms:
            if r_idx == 0:
                per_arm_rows[label] = []
            for it in cases:
                res, dt_ms = C.run_case(
                    planner,
                    it,
                    engine=eng,
                    guide_fac=gf,
                    max_plans=3,
                    guide_overrides=(C.WORK_UNITS_DEFAULT if gf is not None else None),
                )
                uid = str(it.get("uid") or it["case_id"])
                per_arm_walls[label].setdefault(uid, []).append(dt_ms)
                if r_idx == 0:
                    fp = res.telemetry.get("first_plan_expanded_states")
                    tot = int(res.telemetry.get("expanded_states") or 0)
                    methods = tuple(canonical_method_signature_v2(pl.proof_graph, it["goal_specs"]) for pl in res.plans)
                    ops_traces = tuple(tuple(pl.operator_lineage) for pl in res.plans)
                    per_arm_rows[label].append(
                        {
                            "uid": uid,
                            "solved": bool(res.plans),
                            "plans_len": len(res.plans),
                            "fp_exp": int(fp if fp is not None else tot),
                            "tot_exp": tot,
                            "methods_v2": methods,
                            "ops_traces": ops_traces,
                        }
                    )

    arm_stats: dict[str, Any] = {}
    ref_rows = per_arm_rows[ref_label]
    ref_walls = [statistics.mean(per_arm_walls[ref_label][r["uid"]]) for r in ref_rows]

    for label, eng, _ in arms:
        rows = per_arm_rows[label]
        case_mean_walls = [statistics.mean(per_arm_walls[label][r["uid"]]) for r in rows]
        solved_rows = [r for r in rows if r["solved"]]
        same_solved = sum(1 for a, b in zip(rows, ref_rows) if a["solved"] == b["solved"])
        same_plans = sum(1 for a, b in zip(rows, ref_rows) if a["plans_len"] == b["plans_len"])
        same_fp = sum(1 for a, b in zip(rows, ref_rows) if a["fp_exp"] == b["fp_exp"])
        same_tot = sum(1 for a, b in zip(rows, ref_rows) if a["tot_exp"] == b["tot_exp"])
        same_methods = sum(1 for a, b in zip(rows, ref_rows) if a["methods_v2"] == b["methods_v2"])
        same_ops = sum(1 for a, b in zip(rows, ref_rows) if a["ops_traces"] == b["ops_traces"])
        arm_stats[label] = {
            "engine": eng,
            "cases": len(rows),
            "solved": len(solved_rows),
            "plans_total": sum(r["plans_len"] for r in rows),
            "fp_exp_mean": round(statistics.mean(r["fp_exp"] for r in solved_rows), 4) if solved_rows else 0.0,
            "tot_exp_mean": round(statistics.mean(r["tot_exp"] for r in solved_rows), 4) if solved_rows else 0.0,
            "wall_sum_ms": round(sum(case_mean_walls), 2),
            "wall_mean_ms": round(statistics.mean(case_mean_walls), 4) if case_mean_walls else 0.0,
            "wall_p95_ms": round(C.p95(case_mean_walls), 4) if case_mean_walls else 0.0,
            "parity_vs_frozen_csisv": {
                "solved_match": same_solved == len(rows),
                "plans_len_match": same_plans == len(rows),
                "fp_exp_exact_match": same_fp == len(rows),
                "tot_exp_exact_match": same_tot == len(rows),
                "methods_v2_exact_match": same_methods == len(rows),
                "ops_traces_exact_match": same_ops == len(rows),
                "wall_speedup_vs_ref": round(sum(ref_walls) / max(1e-6, sum(case_mean_walls)), 4),
            },
        }
    return {"pool": pool_name, "arms": arm_stats}


def main() -> None:
    dirs = C.make_run_dirs()
    pools = C.load_regression_pools()
    wl185, wl24 = C.load_cicesq_workloads()
    hard59 = _select_hard_59(wl185, wl24)
    planner = C.DynamicConstructionPlanner(mode="v2")
    rel98_gf = C.guide_factory(C.REL98_PROFILE)

    # 1. Warmup + B1/B2 cProfile on 59 hard cases
    for it in hard59[:5]:
        C.run_case(planner, it, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)

    prof_b4 = _profile_arm(planner, hard59, engine=C.RECONCILED_ENGINE, guide_fac=None)
    prof_b5 = _profile_arm(planner, hard59, engine=C.STRATEGY_ENGINE, guide_fac=None)
    prof_cpseq = _profile_arm(planner, hard59, engine=C.CPSEQ_ENGINE, guide_fac=None)

    mem_b4 = _phase_and_memory_pass(planner, hard59, engine=C.RECONCILED_ENGINE, guide_fac=None)
    mem_b5 = _phase_and_memory_pass(planner, hard59, engine=C.STRATEGY_ENGINE, guide_fac=None)
    mem_cpseq = _phase_and_memory_pass(planner, hard59, engine=C.CPSEQ_ENGINE, guide_fac=None)

    # 2. B3-B5 Exhaustive state-by-state bit-identical heuristic parity
    exhaustive_parity = _verify_exhaustive_heuristic_parity(planner, pools)

    # 3. B6 Controlled Ablation Ladder (M0-only & Rel98) on wl185, wl24, Holdout150
    m0_arms = (
        ("B4_Reconciled_M0", C.RECONCILED_ENGINE, None),
        ("B5_Frozen_CSISV_M0", C.STRATEGY_ENGINE, None),
        ("O1_TargetRes_Only_M0", C.CPSEQ_OPTRES_ENGINE, None),
        ("O2_IncHeuristic_Only_M0", C.CPSEQ_INC_ENGINE, None),
        ("CPSEQ_O1_O2_M0", C.CPSEQ_ENGINE, None),
    )
    rel98_arms = (
        ("B4_Reconciled_Rel98", C.RECONCILED_ENGINE, rel98_gf),
        ("B5_Frozen_CSISV_Rel98", C.STRATEGY_ENGINE, rel98_gf),
        ("O1_TargetRes_Only_Rel98", C.CPSEQ_OPTRES_ENGINE, rel98_gf),
        ("O2_IncHeuristic_Only_Rel98", C.CPSEQ_INC_ENGINE, rel98_gf),
        ("CPSEQ_O1_O2_Rel98", C.CPSEQ_ENGINE, rel98_gf),
    )

    wl24_tagged = [{**it, "uid": f"wl24::{it['case_id']}"} for it in wl24]
    pos_pools = {
        "development_185": [it for it in pools["development_185"] if not it.get("expected_negative")],
        "wl24_e2e": wl24_tagged,
        "Holdout150": [it for it in pools["Holdout150"] if not it.get("expected_negative")],
    }
    ablation_m0 = {pname: _run_ablation_pool(planner, pname, pcases, m0_arms, ref_label="B5_Frozen_CSISV_M0", repeats=2) for pname, pcases in pos_pools.items()}
    ablation_rel98 = {pname: _run_ablation_pool(planner, pname, pcases, rel98_arms, ref_label="B5_Frozen_CSISV_Rel98", repeats=2) for pname, pcases in pos_pools.items()}

    all_parity_ok = exhaustive_parity["bit_identical"]
    for ablation_blk, lbls in (
        (ablation_m0, ("O1_TargetRes_Only_M0", "O2_IncHeuristic_Only_M0", "CPSEQ_O1_O2_M0")),
        (ablation_rel98, ("O1_TargetRes_Only_Rel98", "O2_IncHeuristic_Only_Rel98", "CPSEQ_O1_O2_Rel98")),
    ):
        for pname in pos_pools:
            for lbl in lbls:
                p = ablation_blk[pname]["arms"][lbl]["parity_vs_frozen_csisv"]
                if not (p["solved_match"] and p["plans_len_match"] and p["fp_exp_exact_match"] and p["tot_exp_exact_match"] and p["methods_v2_exact_match"] and p["ops_traces_exact_match"]):
                    all_parity_ok = False

    receipt = {
        "schema_version": "cpseq-efficiency-receipt/1",
        "hard59_case_count": len(hard59),
        "cprofile_hard59": {
            "reconciled_b4": prof_b4,
            "frozen_csisv_b5": prof_b5,
            "cpseq_o1_o2": prof_cpseq,
        },
        "clean_phase_and_memory_hard59": {
            "reconciled_b4": mem_b4,
            "frozen_csisv_b5": mem_b5,
            "cpseq_o1_o2": mem_cpseq,
        },
        "exhaustive_heuristic_parity": exhaustive_parity,
    }
    C.write_json_clean(dirs["raw"] / "efficiency_profiling_receipt.json", receipt)

    report = {
        "schema_version": "cpseq-strategy-aware-efficiency-report/1",
        "work_unit_cap": C.WORK_UNITS_DEFAULT["max_call_work_units"],
        "optimizations": {
            "O1_enable_fast_target_resolution": "Per-request ExactTargetKeyCache + O(1) key_to_ids target lookup in _resolve_object_by_ref, _resolve_line_obj_exact, _resolve_plane_obj (with collinear fallback & key_to_ids guard).",
            "O2_enable_fast_strategy_heuristic": "CompiledStrategyGoalContext per-request bounded state memo + shared state relation/object indexing + for_heuristic_only=True skipping unused cycle DFS, Kahn toposort, and irrelevant-pending BFS inside heuristic calls.",
        },
        "cprofile_hard59_comparison": {
            "cprofile_wall_ms": {
                "reconciled_b4": prof_b4["cprofile_wall_ms"],
                "frozen_csisv_b5": prof_b5["cprofile_wall_ms"],
                "cpseq_o1_o2": prof_cpseq["cprofile_wall_ms"],
            },
            "clean_wall_ms": {
                "reconciled_b4": mem_b4["clean_wall_ms"],
                "frozen_csisv_b5": mem_b5["clean_wall_ms"],
                "cpseq_o1_o2": mem_cpseq["clean_wall_ms"],
                "speedup_vs_frozen_csisv": round(mem_b5["clean_wall_ms"] / max(1e-6, mem_cpseq["clean_wall_ms"]), 4),
                "ratio_vs_reconciled_b4": round(mem_cpseq["clean_wall_ms"] / max(1e-6, mem_b4["clean_wall_ms"]), 4),
            },
            "components": {
                k: {
                    "b4_cum_ms": prof_b4["components"][k]["cumtime_ms"],
                    "b4_calls": prof_b4["components"][k]["calls"],
                    "b5_frozen_cum_ms": prof_b5["components"][k]["cumtime_ms"],
                    "b5_frozen_calls": prof_b5["components"][k]["calls"],
                    "cpseq_cum_ms": prof_cpseq["components"][k]["cumtime_ms"],
                    "cpseq_calls": prof_cpseq["components"][k]["calls"],
                }
                for k, _ in PROFILE_COMPONENTS
            },
        },
        "clean_memory_hard59": {
            "reconciled_b4_tracemalloc_peak_mib": mem_b4["tracemalloc_peak_mib"],
            "frozen_csisv_b5_tracemalloc_peak_mib": mem_b5["tracemalloc_peak_mib"],
            "cpseq_o1_o2_tracemalloc_peak_mib": mem_cpseq["tracemalloc_peak_mib"],
        },
        "exhaustive_heuristic_parity": exhaustive_parity,
        "ablation_m0": ablation_m0,
        "ablation_rel98": ablation_rel98,
        "exact_search_and_method_parity_verified": all_parity_ok,
    }
    C.write_json_clean(dirs["run"] / "STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json", report)
    print(
        "CYCLE1_EFFICIENCY_COMPLETE",
        f"parity_calls={exhaustive_parity['state_goal_evaluations_checked']}",
        f"max_diff={exhaustive_parity['max_abs_diff']}",
        f"b4_ms={mem_b4['clean_wall_ms']}",
        f"b5_ms={mem_b5['clean_wall_ms']}",
        f"cpseq_ms={mem_cpseq['clean_wall_ms']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
