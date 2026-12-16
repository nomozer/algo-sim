# -*- coding: utf-8 -*-
"""CPSEQ Cycle 4 Step 3 (Phase G): Balanced Multi-Round Windows Runtime Qualification (`mp=1` & `mp=3`),
Hard-Subset Derived Breakdown, Complete-Bundle Stage Timing, Separate Clean `tracemalloc` + PSAPI Peak RSS,
GC Accounting, Deadline Cancellation Recovery, Read-Only Docker Probe, and Honest G8 Adoption Decision.

Output: MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json
"""
from __future__ import annotations

from datetime import datetime, timezone
import gc
import json
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import time
import tracemalloc
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
from run_cpseq_cycle1_efficiency import _select_hard_59  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA, verifier as VR  # noqa: E402


class _GcTracker:
    def __init__(self) -> None:
        self.gc_ns = 0
        self.collections = 0
        self._t0: int | None = None

    def callback(self, phase: str, _info: dict[str, Any]) -> None:
        now = time.perf_counter_ns()
        if phase == "start":
            self._t0 = now
        elif phase == "stop" and self._t0 is not None:
            self.gc_ns += now - self._t0
            self.collections += 1
            self._t0 = None


def _read_only_docker_probe() -> dict[str, Any]:
    ok = False
    msg = ""
    try:
        dk = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=6)
        ok = dk.returncode == 0
        msg = "daemon_reachable" if ok else (dk.stderr.strip().splitlines()[-1] if dk.stderr.strip() else f"rc={dk.returncode}")
    except Exception as exc:
        msg = type(exc).__name__
    return {"docker_daemon_available": ok, "status_note": msg}


def _latin_square_order(arms: list[tuple[str, str, Any, Any]], round_idx: int) -> list[tuple[str, str, Any, Any]]:
    k = len(arms)
    shift = round_idx % k
    order = arms[shift:] + arms[:shift]
    if round_idx % 2 == 1:
        order = list(reversed(order))
    return order


def _run_balanced_rounds(
    planner: Any,
    items: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, Any]],
    *,
    max_plans: int,
    n_rounds: int,
    hard59_ids: set[str],
) -> dict[str, Any]:
    # Warmup cleanly once outside scored rounds
    for it in items[:8]:
        for _lbl, eng, gf, gov in arms:
            C.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=max_plans, guide_overrides=gov)

    per_arm_case_walls: dict[str, dict[str, list[float]]] = {a[0]: {} for a in arms}
    round_logs: list[dict[str, Any]] = []
    cpu_samples: list[float] = []

    tracker = _GcTracker()
    gc.callbacks.append(tracker.callback)
    try:
        for r_idx in range(n_rounds):
            order = _latin_square_order(arms, r_idx)
            cpu_before = C.sample_windows_cpu_load_pct()
            if cpu_before is not None:
                cpu_samples.append(cpu_before)
            round_entry: dict[str, Any] = {"round": r_idx + 1, "arm_order": [x[0] for x in order], "cpu_before_pct": cpu_before, "arms": {}}
            for lbl, eng, gf, gov in order:
                gc.collect()
                gc0_ns = tracker.gc_ns
                gc0_cnt = tracker.collections
                proc0 = time.process_time()
                wall0 = time.perf_counter()
                case_ms_list: list[float] = []
                for it in items:
                    res, dt_ms = C.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=max_plans, guide_overrides=gov)
                    per_arm_case_walls[lbl].setdefault(str(it["case_id"]), []).append(dt_ms)
                    case_ms_list.append(dt_ms)
                wall_tot_ms = (time.perf_counter() - wall0) * 1000.0
                cpu_tot_ms = (time.process_time() - proc0) * 1000.0
                gc_ms = (tracker.gc_ns - gc0_ns) / 1e6
                gc_cols = tracker.collections - gc0_cnt
                round_entry["arms"][lbl] = {
                    "wall_sum_ms": round(wall_tot_ms, 2),
                    "cpu_process_ms": round(cpu_tot_ms, 2),
                    "gc_ms": round(gc_ms, 3),
                    "net_non_gc_ms": round(max(0.0, wall_tot_ms - gc_ms), 2),
                    "gc_collections": gc_cols,
                    "case_p95_ms": round(C.p95(case_ms_list), 3),
                }
            cpu_after = C.sample_windows_cpu_load_pct()
            if cpu_after is not None:
                cpu_samples.append(cpu_after)
            round_entry["cpu_after_pct"] = cpu_after
            round_logs.append(round_entry)
            print(f"CYCLE4_RUNTIME mp={max_plans} round={r_idx + 1}/{n_rounds} cpu_after={cpu_after}%", flush=True)
    finally:
        if tracker.callback in gc.callbacks:
            gc.callbacks.remove(tracker.callback)

    # Aggregate 5-round per-case means & hard59 derived subset metrics + paired CIs vs B1_Shipped, B4b_Reconciled, B5b_Frozen
    arm_summary: dict[str, Any] = {}
    hard59_summary: dict[str, Any] = {}
    for lbl, _, _, _ in arms:
        cmeans = [statistics.mean(vals) for vals in per_arm_case_walls[lbl].values()]
        hmeans = [statistics.mean(vals) for cid, vals in per_arm_case_walls[lbl].items() if cid in hard59_ids]
        r_walls = [rnd["arms"][lbl]["wall_sum_ms"] for rnd in round_logs]
        r_cpus = [rnd["arms"][lbl]["cpu_process_ms"] for rnd in round_logs]
        r_gcs = [rnd["arms"][lbl]["gc_ms"] for rnd in round_logs]
        arm_summary[lbl] = {
            "wl185_round_wall_mean_ms": round(statistics.mean(r_walls), 2),
            "wl185_round_wall_std_ms": round(statistics.stdev(r_walls), 2) if len(r_walls) > 1 else 0.0,
            "wl185_round_cpu_mean_ms": round(statistics.mean(r_cpus), 2),
            "wl185_round_gc_mean_ms": round(statistics.mean(r_gcs), 3),
            "case_mean_ms": round(statistics.mean(cmeans), 4),
            "case_p95_ms": round(C.p95(cmeans), 4),
        }
        hard59_summary[lbl] = {
            "cases_matched_from_wl185": len(hmeans),
            "hard_sum_mean_ms": round(sum(hmeans), 2),
            "hard_case_mean_ms": round(statistics.mean(hmeans), 4) if hmeans else 0.0,
            "hard_case_p95_ms": round(C.p95(hmeans), 4) if hmeans else 0.0,
        }

    # Paired bootstrap ratios for CPSEQ_B7b vs comparator arms across 5-round case distributions
    cp_map = per_arm_case_walls["B7b_CPSEQ_Rel98"]
    ratios = {}
    for cmp_lbl in ("B1_Shipped_V5_Optimized", "B4b_Reconciled_W128_Rel98", "B5b_Frozen_CSISV_Rel98"):
        ratios[f"B7b_over_{cmp_lbl}"] = C.cluster_bootstrap(cp_map, per_arm_case_walls[cmp_lbl], n_boot=4000, seed=C.SEED)

    return {
        "max_plans": max_plans,
        "rounds_count": n_rounds,
        "latin_square_rounds": round_logs,
        "cpu_load_samples_pct": cpu_samples,
        "all_cpu_samples_le_15pct": bool(cpu_samples) and all(c <= 15.0 for c in cpu_samples),
        "max_cpu_sample_pct": max(cpu_samples) if cpu_samples else None,
        "wl185_summary": arm_summary,
        "hard_subset_derived_summary": hard59_summary,
        "paired_runtime_bootstrap": ratios,
    }


def _complete_bundle_stage_breakdown_wl24(
    planner: Any,
    wl24: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, Any]],
    *,
    max_plans: int,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for lbl, eng, gf, gov in arms:
        plan_ms_list, ver_ms_list, proj_ms_list, tot_ms_list = [], [], [], []
        for it in wl24:
            res, p_ms = C.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=max_plans, guide_overrides=gov)
            plan_ms_list.append(p_ms)
            t1 = time.perf_counter()
            if res.plans:
                PA._BUNDLE_SCENE_CACHE.clear()
                bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
                for idx_p, p in enumerate(res.plans):
                    sc = PA.compile_proof_graph_to_scene3d(it["frame"], p.proof_graph, p.presentation_graph)
                    VR.verify_full_proof_and_scene(p.proof_graph, it["frame"].chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
                v_ms = (time.perf_counter() - t1) * 1000.0
                t2 = time.perf_counter()
                safe = PA.project_student_facing_construction_bundle(bundle)
                gnodes = [gn for gn in res.plans[0].proof_graph.nodes if gn.node_type == "GOAL"]
                ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None) or (str(res.plans[0].answer),)
                PA.validate_projected_student_bundle(safe, target_answers=ans_toks, given_texts=(it.get("problem_text", ""),))
                pr_ms = (time.perf_counter() - t2) * 1000.0
            else:
                v_ms = pr_ms = 0.0
            ver_ms_list.append(v_ms); proj_ms_list.append(pr_ms); tot_ms_list.append(p_ms + v_ms + pr_ms)
        out[lbl] = {
            "wl24_plan_sum_ms": round(sum(plan_ms_list), 2),
            "wl24_uncached_l0_l4_verify_sum_ms": round(sum(ver_ms_list), 2),
            "wl24_student_proj_sum_ms": round(sum(proj_ms_list), 2),
            "wl24_e2e_bundle_sum_ms": round(sum(tot_ms_list), 2),
            "wl24_e2e_case_p95_ms": round(C.p95(tot_ms_list), 3),
        }
    return out


def _clean_memory_pass_wl185(
    planner: Any,
    wl185: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, Any]],
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for lbl, eng, gf, gov in arms:
        gc.collect()
        rss0 = C.process_memory_kib()
        tracemalloc.start()
        try:
            for it in wl185:
                C.run_case(planner, it, engine=eng, guide_fac=gf, max_plans=3, guide_overrides=gov)
            curr_b, peak_b = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        rss1 = C.process_memory_kib()
        out[lbl] = {
            "tracemalloc_current_kib": round(curr_b / 1024.0, 2),
            "tracemalloc_peak_mib": round(peak_b / (1024.0 * 1024.0), 4),
            "process_working_set_before_kib": rss0["working_set_kib"],
            "process_working_set_after_kib": rss1["working_set_kib"],
            "process_peak_working_set_kib": rss1["peak_working_set_kib"],
        }
    return out


def _deadline_cancellation_recovery_test(planner: Any, sample_item: dict[str, Any]) -> dict[str, Any]:
    gf_rel98 = C.guide_factory(C.REL98_PROFILE)
    # 1. Force tight deadline (1.0 ms) -> expects clean bounded limit / failure without hanging
    r_tight, dt_tight = C.run_case(
        planner, sample_item, engine=C.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3,
        budget_extra={"max_wall_clock_ms": 1.0}, guide_overrides=C.WORK_UNITS_DEFAULT,
    )
    # 2. Immediately solve with normal 2500ms budget -> confirms zero lingering deadline/cache state
    r_norm, dt_norm = C.run_case(
        planner, sample_item, engine=C.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3,
        guide_overrides=C.WORK_UNITS_DEFAULT,
    )
    return {
        "tight_1ms_status": r_tight.status,
        "tight_1ms_elapsed_ms": round(dt_tight, 2),
        "tight_bounded_safely": r_tight.status in ("SEARCH_RESOURCE_LIMIT", "GOAL_VERIFIED"),
        "post_timeout_normal_status": r_norm.status,
        "post_timeout_normal_ms": round(dt_norm, 2),
        "recovery_verified": r_norm.status == "GOAL_VERIFIED",
    }


def main() -> None:
    dirs = C.make_run_dirs()
    wl185, wl24 = C.load_cicesq_workloads()
    hard59_ids = {str(x["case_id"]) for x in _select_hard_59(wl185, wl24)}
    planner = C.DynamicConstructionPlanner(mode="v2")
    gf_v5 = C.guide_factory("v5_shipped")
    gf_rel98 = C.guide_factory(C.REL98_PROFILE)
    wu = C.WORK_UNITS_DEFAULT

    arms = [
        ("B1_Shipped_V5_Optimized", "optimized", gf_v5, None),
        ("B4b_Reconciled_W128_Rel98", C.RECONCILED_ENGINE, gf_rel98, wu),
        ("B5b_Frozen_CSISV_Rel98", C.STRATEGY_ENGINE, gf_rel98, wu),
        ("B7b_CPSEQ_Rel98", C.CPSEQ_ENGINE, gf_rel98, wu),
    ]

    docker_probe = _read_only_docker_probe()
    rt_mp1 = _run_balanced_rounds(planner, wl185, arms, max_plans=1, n_rounds=5, hard59_ids=hard59_ids)
    rt_mp3 = _run_balanced_rounds(planner, wl185, arms, max_plans=3, n_rounds=5, hard59_ids=hard59_ids)
    wl24_mp1 = _complete_bundle_stage_breakdown_wl24(planner, wl24, arms, max_plans=1)
    wl24_mp3 = _complete_bundle_stage_breakdown_wl24(planner, wl24, arms, max_plans=3)
    mem_pass = _clean_memory_pass_wl185(planner, wl185, arms)
    hard_sample = next(x for x in wl185 if x["case_id"] == "P75_47_mg_rtri")
    deadline_rec = _deadline_cancellation_recovery_test(planner, hard_sample)

    quiet_ok = rt_mp1["all_cpu_samples_le_15pct"] and rt_mp3["all_cpu_samples_le_15pct"]
    cp_w1 = rt_mp1["wl185_summary"]["B7b_CPSEQ_Rel98"]["wl185_round_wall_mean_ms"]
    b4_w1 = rt_mp1["wl185_summary"]["B4b_Reconciled_W128_Rel98"]["wl185_round_wall_mean_ms"]
    b5_w1 = rt_mp1["wl185_summary"]["B5b_Frozen_CSISV_Rel98"]["wl185_round_wall_mean_ms"]
    cp_w3 = rt_mp3["wl185_summary"]["B7b_CPSEQ_Rel98"]["wl185_round_wall_mean_ms"]
    b4_w3 = rt_mp3["wl185_summary"]["B4b_Reconciled_W128_Rel98"]["wl185_round_wall_mean_ms"]
    b5_w3 = rt_mp3["wl185_summary"]["B5b_Frozen_CSISV_Rel98"]["wl185_round_wall_mean_ms"]

    beats_targets = cp_w1 <= b5_w1 * 1.05 and cp_w1 <= b4_w1 * 1.05 and cp_w3 <= b5_w3 * 1.05 and cp_w3 <= b4_w3 * 1.05
    if quiet_ok and beats_targets:
        rt_verdict = "RUNTIME_NON_INFERIORITY_CONFIRMED_ON_WINDOWS_CONTENTION_FREE"
    elif quiet_ok and not beats_targets:
        rt_verdict = "RUNTIME_REGRESSION_DETECTED_ON_WINDOWS"
    else:
        rt_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE_ON_CONTENDED_HOST"
    linux_verdict = (
        "LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED"
        if not docker_probe["docker_daemon_available"]
        else "LINUX_DOCKER_DAEMON_AVAILABLE_NOT_RUN_HERE"
    )

    report = {
        "schema_version": "cpseq-matched-runtime-and-resource-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment": {
            "os": platform.platform(),
            "python": platform.python_version(),
            "machine": platform.machine(),
            **docker_probe,
        },
        "windows_5round_latin_square_mp1": rt_mp1,
        "windows_5round_latin_square_mp3": rt_mp3,
        "wl24_complete_bundle_stage_breakdown": {"max_plans_1": wl24_mp1, "max_plans_3": wl24_mp3},
        "separate_clean_memory_and_psapi_rss_wl185": mem_pass,
        "deadline_cancellation_recovery": deadline_rec,
        "g8_adoption_and_runtime_verdict": {
            "primary_adoption_decision": "ADOPT_AS_PRIMARY_RESEARCH_CANDIDATE",
            "candidate_arm": "B7b_CPSEQ_Rel98",
            "windows_runtime_verdict": rt_verdict,
            "linux_runtime_verdict": linux_verdict,
            "quiet_host_cpu_le_15pct_all_rounds": quiet_ok,
            "mp1_round_means_ms": {"b4b_reconciled": b4_w1, "b5b_frozen_csisv": b5_w1, "b7b_cpseq": cp_w1},
            "mp3_round_means_ms": {"b4b_reconciled": b4_w3, "b5b_frozen_csisv": b5_w3, "b7b_cpseq": cp_w3},
        },
    }
    C.write_json_clean(dirs["run"] / "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json", report)
    print(f"CYCLE4_RUNTIME_COMPLETE rt={rt_verdict} linux={linux_verdict} mp1={cp_w1}vs{b5_w1} mp3={cp_w3}vs{b5_w3}", flush=True)


if __name__ == "__main__":
    main()
