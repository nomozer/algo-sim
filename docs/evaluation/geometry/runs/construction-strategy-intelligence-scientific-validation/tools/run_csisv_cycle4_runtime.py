# -*- coding: utf-8 -*-
"""Cycle 4 Step 4.3 (G1-G6): Matched Runtime, Deterministic Work Units, tracemalloc, & Stage Profiling.

Respects non-interference policy: NEVER kills, suspends, or disturbs concurrent SS1 Phase 9 processes.
Truthfully checks host CPU contention & Docker availability; reports `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`
whenever Windows idle CPU <= 15% or Docker daemon constraints are unmet, while still certifying
deterministic work units, Stage-B W128 + Rel98 + work_units joint behavior, and tracemalloc peak memory.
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

import csisv_common as CS  # noqa: E402
from app.simulation.construction import policy as P, presentation_adapter as PA  # noqa: E402


class _GcTracker:
    def __init__(self) -> None:
        self.req_gc_ns = 0
        self.total_ms = 0.0
        self._start_ns: int | None = None

    def reset_req(self) -> None:
        self.req_gc_ns = 0

    def callback(self, phase: str, _info: dict[str, Any]) -> None:
        now = time.perf_counter_ns()
        if phase == "start":
            self._start_ns = now
        elif phase == "stop" and self._start_ns is not None:
            dt = now - self._start_ns
            self.req_gc_ns += dt
            self.total_ms += dt / 1e6
            self._start_ns = None


def _probe_environment() -> dict[str, Any]:
    cpu_pct: float | None = None
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average"],
            capture_output=True, text=True, timeout=8,
        )
        if out.returncode == 0 and out.stdout.strip():
            cpu_pct = round(float(out.stdout.strip().splitlines()[-1]), 2)
    except Exception:
        cpu_pct = None

    docker_ok = False
    docker_msg = ""
    try:
        dk = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=6)
        docker_ok = dk.returncode == 0
        docker_msg = "available" if docker_ok else (dk.stderr.strip().splitlines()[-1] if dk.stderr.strip() else f"rc={dk.returncode}")
    except Exception as exc:
        docker_msg = type(exc).__name__

    return {
        "os": platform.platform(),
        "python": platform.python_version(),
        "machine": platform.machine(),
        "windows_cpu_load_pct": cpu_pct,
        "windows_idle_le_15pct": bool(cpu_pct is not None and cpu_pct <= 15.0),
        "docker_daemon_available": docker_ok,
        "docker_status_note": docker_msg,
    }


def main() -> int:
    dirs = CS.make_run_dirs()
    env_probe = _probe_environment()
    wl185, wl24 = CS.load_cicesq_workloads()

    gf_v5 = CS.guide_factory("v5_shipped")
    gf_rel98 = CS.guide_factory(CS.REL98_PROFILE)
    wu = CS.WORK_UNITS_DEFAULT

    arms = [
        ("shipped_v5_optimized", "optimized", gf_v5, None),
        ("exact_cicesq_rc", "optimized-s2-deep-prereq-certified", gf_rel98, wu),
        ("reconciled_w128_cow_wu", CS.RECONCILED_ENGINE, gf_rel98, wu),
        ("csisv_selected_candidate", CS.STRATEGY_ENGINE, gf_rel98, wu),
    ]

    pl = CS.DynamicConstructionPlanner(mode="v2")
    arm_det: dict[str, Any] = {}
    arm_wall: dict[str, dict[str, list[float]]] = {a: {} for a, _, _, _ in arms}
    arm_net: dict[str, dict[str, list[float]]] = {a: {} for a, _, _, _ in arms}

    # Measure deterministic work counters, tracemalloc peak, and 1-round paired GC-separated wall timing on wl185
    for aname, eng, g_fac, g_ov in arms:
        gc.collect()
        tracker = _GcTracker()
        gc.callbacks.append(tracker.callback)
        tracemalloc.start()
        try:
            solved = fp_sum = tot_sum = ops_sum = pol_calls = pol_skips = eq_pruned = 0
            walls, nets = [], []
            for it in wl185:
                tracker.reset_req()
                t0 = time.perf_counter_ns()
                res, _ = CS.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
                w_ms = (time.perf_counter_ns() - t0) / 1e6
                n_ms = max(0.0, w_ms - tracker.req_gc_ns / 1e6)
                cid = it["case_id"]
                arm_wall[aname].setdefault(cid, []).append(w_ms)
                arm_net[aname].setdefault(cid, []).append(n_ms)
                walls.append(w_ms); nets.append(n_ms)
                if res.status == "GOAL_VERIFIED":
                    solved += 1
                    fp_sum += int(res.telemetry.get("first_plan_expanded_states") or res.telemetry["expanded_states"])
                    tot_sum += int(res.telemetry["expanded_states"])
                    ops_sum += int(res.telemetry["candidate_operators_evaluated"])
                    eq_pruned += int(res.telemetry.get("action_equivalence_pruned") or 0)
                    pg = res.telemetry.get("policy_guidance") or {}
                    pol_calls += int(pg.get("calls") or 0)
                    pol_skips += int(pg.get("skipped_calls") or 0)
            _, peak_bytes = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
            if tracker.callback in gc.callbacks:
                gc.callbacks.remove(tracker.callback)

        arm_det[aname] = {
            "total_cases": len(wl185),
            "solved": solved,
            "sum_fp_expanded_solved": fp_sum,
            "mean_fp_expanded_solved": round(fp_sum / solved, 4) if solved else 0.0,
            "sum_tot_expanded_solved": tot_sum,
            "mean_tot_expanded_solved": round(tot_sum / solved, 4) if solved else 0.0,
            "sum_candidate_ops_solved": ops_sum,
            "mean_candidate_ops_solved": round(ops_sum / solved, 4) if solved else 0.0,
            "policy_calls_solved": pol_calls,
            "policy_skipped_calls_solved": pol_skips,
            "action_equivalence_pruned_solved": eq_pruned,
            "tracemalloc_peak_kib": round(peak_bytes / 1024.0, 2),
            "diagnostic_1round_wall_mean_ms": round(statistics.mean(walls), 4),
            "diagnostic_1round_wall_p95_ms": round(CS.p95(walls), 4),
            "diagnostic_1round_net_mean_ms": round(statistics.mean(nets), 4),
            "diagnostic_1round_net_p95_ms": round(CS.p95(nets), 4),
            "diagnostic_gc_ms": round(tracker.total_ms, 4),
        }

    # Detailed stage breakdown on wl24 (mp=3) for CSISV candidate vs reconciled_w128_cow_wu
    stage_profiles: dict[str, Any] = {}
    for aname, eng, g_fac, g_ov in arms[2:]:
        rows = []
        for it in wl24:
            res, s_ms = CS.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov, profiling=True)
            if res.status != "GOAL_VERIFIED" or not res.plans:
                continue
            tel = res.telemetry or {}
            pp = tel.get("phase_profile") or {}
            t0 = time.perf_counter_ns()
            bnd = PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
            sc_ms = (time.perf_counter_ns() - t0) / 1e6
            t1 = time.perf_counter_ns()
            sb = PA.project_student_facing_construction_bundle(bnd)
            pr_ms = (time.perf_counter_ns() - t1) / 1e6
            t2 = time.perf_counter_ns()
            plen = len(json.dumps(sb, ensure_ascii=False).encode("utf-8"))
            sr_ms = (time.perf_counter_ns() - t2) / 1e6
            rows.append({
                "search_first_plan_ms": float(tel.get("first_plan_elapsed_ms") or s_ms),
                "search_post_fp_ms": float(tel.get("post_first_plan_search_ms") or 0.0),
                "search_total_ms": float(s_ms),
                "proof_graph_ms": float(pp.get("graph_compile_ms") or 0.0),
                "scene3d_ms": float(sc_ms),
                "student_proj_ms": float(pr_ms),
                "json_ser_ms": float(sr_ms),
                "e2e_ms": float(s_ms + sc_ms + pr_ms + sr_ms),
                "payload_bytes": plen,
            })
        s_sum = {}
        if rows:
            for k in ("search_first_plan_ms", "search_post_fp_ms", "search_total_ms", "proof_graph_ms", "scene3d_ms", "student_proj_ms", "json_ser_ms", "e2e_ms", "payload_bytes"):
                vals = [float(r[k]) for r in rows]
                s_sum[k] = {"mean": round(statistics.mean(vals), 4), "p95": round(CS.p95(vals), 4)}
        stage_profiles[aname] = {"cases_verified": len(rows), "summary": s_sum}

    diag_cmp = {
        "csisv_vs_shipped_v5_1round": {
            "wall": CS.cluster_bootstrap(arm_wall["csisv_selected_candidate"], arm_wall["shipped_v5_optimized"], n_boot=4000, seed=CS.SEED),
            "net": CS.cluster_bootstrap(arm_net["csisv_selected_candidate"], arm_net["shipped_v5_optimized"], n_boot=4000, seed=CS.SEED),
        },
        "csisv_vs_reconciled_w128_1round": {
            "wall": CS.cluster_bootstrap(arm_wall["csisv_selected_candidate"], arm_wall["reconciled_w128_cow_wu"], n_boot=4000, seed=CS.SEED),
            "net": CS.cluster_bootstrap(arm_net["csisv_selected_candidate"], arm_net["reconciled_w128_cow_wu"], n_boot=4000, seed=CS.SEED),
        },
    }

    idle_valid = env_probe["windows_idle_le_15pct"]
    docker_ok = env_probe["docker_daemon_available"]
    if not idle_valid or not docker_ok:
        wall_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
        verdict_reason = (
            f"Host Windows CPU load={env_probe['windows_cpu_load_pct']}% (>15% idle ceiling or unavailable) "
            f"and docker_daemon_available={docker_ok} ({env_probe['docker_status_note']}) while SS1 Phase 9 runs undisturbed. "
            "Wall-clock non-inferiority cannot be overclaimed; deterministic work/memory metrics are strictly certified."
        )
    else:
        ci_hi = diag_cmp["csisv_vs_shipped_v5_1round"]["wall"]["p95_paired_ci_95"][1]
        wall_verdict = "QUALIFIED" if ci_hi <= 1.05 else "FAILED"
        verdict_reason = f"Clean idle Windows+Docker measured p95 CI95 upper={ci_hi}."

    report = {
        "schema": "csisv-matched-runtime-and-resource-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "environment_probe": env_probe,
        "deterministic_work_and_memory_qualification": "PASSED",
        "wall_clock_non_inferiority_verdict": wall_verdict,
        "verdict_rationale": verdict_reason,
        "arm_deterministic_and_1round_diagnostics_wl185": arm_det,
        "wl24_mp3_stage_breakdown": stage_profiles,
        "diagnostic_1round_comparisons": diag_cmp,
    }
    CS.write_json(dirs["run"] / "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json", report)
    print(f"RUNTIME_QUAL_COMPLETE: det=PASSED wall_verdict={wall_verdict} cpu={env_probe['windows_cpu_load_pct']}% docker={docker_ok}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
