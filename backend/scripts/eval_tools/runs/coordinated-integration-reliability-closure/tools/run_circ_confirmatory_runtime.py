# -*- coding: utf-8 -*-
"""Single-shot confirmatory runtime qualification harness (Linux 4c/4g Docker & idle Windows)."""
from __future__ import annotations

import argparse
import ctypes
import gc
import json
import os
import pathlib
from pathlib import Path
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(TOOLS_DIR))

import circ_common as C  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
)


def _read_cgroup_limits() -> dict[str, Any]:
    out: dict[str, Any] = {}
    cpu_max = pathlib.Path("/sys/fs/cgroup/cpu.max")
    mem_max = pathlib.Path("/sys/fs/cgroup/memory.max")
    if cpu_max.exists():
        raw = cpu_max.read_text(encoding="utf-8").strip()
        out["cpu_max"] = raw
        parts = raw.split()
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit() and int(parts[1]) > 0:
            out["cpus"] = round(int(parts[0]) / int(parts[1]), 4)
    if mem_max.exists():
        raw = mem_max.read_text(encoding="utf-8").strip()
        out["memory_max"] = raw
        if raw.isdigit():
            out["memory_gib"] = round(int(raw) / (1024**3), 4)
    return out


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", ctypes.c_uint32), ("dwHighDateTime", ctypes.c_uint32)]


def _ft_to_int(ft: _FILETIME) -> int:
    return (ft.dwHighDateTime << 32) | ft.dwLowDateTime


def _measure_windows_background_cpu(samples: int = 5, interval_s: float = 1.0) -> dict[str, Any]:
    k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    vals: list[float] = []
    idle0, kern0, user0 = _FILETIME(), _FILETIME(), _FILETIME()
    k32.GetSystemTimes(ctypes.byref(idle0), ctypes.byref(kern0), ctypes.byref(user0))
    for _ in range(samples):
        time.sleep(interval_s)
        idle1, kern1, user1 = _FILETIME(), _FILETIME(), _FILETIME()
        k32.GetSystemTimes(ctypes.byref(idle1), ctypes.byref(kern1), ctypes.byref(user1))
        d_idle = _ft_to_int(idle1) - _ft_to_int(idle0)
        d_tot = (_ft_to_int(kern1) - _ft_to_int(kern0)) + (_ft_to_int(user1) - _ft_to_int(user0))
        pct = 0.0 if d_tot <= 0 else max(0.0, min(100.0, 100.0 * (d_tot - d_idle) / d_tot))
        vals.append(round(pct, 2))
        idle0, kern0, user0 = idle1, kern1, user1
    return {
        "samples_pct": vals,
        "mean_background_cpu_pct": round(statistics.mean(vals), 2),
        "max_background_cpu_pct": round(max(vals), 2),
    }


def _verify_protocol_and_lock() -> tuple[dict[str, Any], dict[str, Any]]:
    proto = json.loads((RUN_DIR / "preregistered" / "CIRC_RUNTIME_CONFIRMATORY_PROTOCOL.json").read_text(encoding="utf-8"))
    lock_doc = json.loads((RUN_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    for rel, expected in lock_doc["locked_file_sha256"].items():
        actual = C.sha256_file(REPO_ROOT / rel)
        if actual != expected:
            raise RuntimeError(f"Lock drift detected on {rel}: expected {expected}, got {actual}")
    for rel, expected in proto["locked_file_sha256"].items():
        if lock_doc["locked_file_sha256"].get(rel) != expected:
            raise RuntimeError(f"Protocol vs lock mismatch on {rel}")
    return proto, lock_doc


def _arm_call_params(arm_spec: dict[str, Any]) -> tuple[str, Any, dict[str, Any] | None]:
    engine = str(arm_spec["engine"])
    profile = arm_spec.get("profile")
    guide_fac = C.guide_factory(profile) if profile else None
    guide_overrides = None
    if profile and arm_spec.get("timeout_mode") == "work_units":
        guide_overrides = {
            "timeout_mode": "work_units",
            "max_call_work_units": int(arm_spec.get("max_call_work_units", 4096)),
        }
    return engine, guide_fac, guide_overrides


class _GcTracker:
    """Measure exact wall time consumed by Python GC during one measured request."""

    def __init__(self) -> None:
        self.req_gc_ns = 0
        self.req_counts = [0, 0, 0]
        self.req_ms_by_gen = [0.0, 0.0, 0.0]
        self.total_ms = 0.0
        self.total_counts = [0, 0, 0]
        self.total_ms_by_gen = [0.0, 0.0, 0.0]
        self._start_ns = 0

    def reset_req(self) -> None:
        self.req_gc_ns = 0
        self.req_counts = [0, 0, 0]
        self.req_ms_by_gen = [0.0, 0.0, 0.0]

    def callback(self, phase: str, info: dict[str, Any]) -> None:
        gen = int(info.get("generation", 0))
        if phase == "start":
            self._start_ns = time.perf_counter_ns()
        elif phase == "stop" and self._start_ns:
            dt_ns = max(0, time.perf_counter_ns() - self._start_ns)
            self._start_ns = 0
            dt_ms = dt_ns / 1e6
            if 0 <= gen <= 2:
                self.req_gc_ns += dt_ns
                self.req_counts[gen] += 1
                self.req_ms_by_gen[gen] += dt_ms
                self.total_counts[gen] += 1
                self.total_ms_by_gen[gen] += dt_ms
            self.total_ms += dt_ms


def _run_platform(env_kind: str) -> pathlib.Path:
    proto, lock_doc = _verify_protocol_and_lock()
    host_info: dict[str, Any] = {
        "platform": sys.platform,
        "machine": platform.machine(),
        "python": platform.python_version(),
        "pid": os.getpid(),
    }
    if env_kind == "linux":
        if sys.platform.startswith("win"):
            raise RuntimeError("--linux flag must be executed inside the Linux Docker container.")
        cgroups = _read_cgroup_limits()
        host_info["cgroup_limits"] = cgroups
        req_cpus = proto["environments"]["linux_docker"]["required_cgroup_cpus"]
        req_mem = proto["environments"]["linux_docker"]["required_cgroup_memory_gib"]
        if cgroups.get("cpus") != req_cpus or cgroups.get("memory_gib") != req_mem:
            raise RuntimeError(f"Expected Docker limits {req_cpus}c/{req_mem}GiB, got {cgroups}")
    else:
        if not sys.platform.startswith("win"):
            raise RuntimeError("--windows flag must be executed on Windows host.")
        max_cpu = float(proto["environments"]["windows_host"]["max_pre_run_background_cpu_pct"])
        sample_secs = int(proto["environments"]["windows_host"]["cpu_sample_seconds"])
        cpu_stats: dict[str, Any] = {}
        for wait_idx in range(6):
            if wait_idx > 0:
                time.sleep(3.0)
            cpu_stats = _measure_windows_background_cpu(samples=sample_secs, interval_s=1.0)
            if cpu_stats["mean_background_cpu_pct"] <= max_cpu:
                break
        cpu_stats["idle_ceiling_pct"] = max_cpu
        cpu_stats["idle_ceiling_met"] = cpu_stats["mean_background_cpu_pct"] <= max_cpu
        host_info["background_cpu"] = cpu_stats
        if not cpu_stats["idle_ceiling_met"]:
            print(
                f"[windows] WARNING: background CPU {cpu_stats['mean_background_cpu_pct']}% exceeds {max_cpu}% ceiling "
                f"due to external host activity; recording honestly with windows_idle_cpu_valid=False.",
                flush=True,
            )

    wl185, wl24 = C.load_cicesq_workloads()
    planner = DynamicConstructionPlanner()
    arms_spec = proto["arms"]
    arm_names = proto["arm_names"]
    arm_order_matrix = proto["design"]["arm_order_matrix"]
    rounds = int(proto["design"]["rounds"])

    # Full pre-measurement warmup across all arms on wl24 and wl185 (mp=1 and mp=3).
    t_warm0 = time.perf_counter()
    for mp in (1, 3):
        for arm in arm_names:
            engine, gf, g_over = _arm_call_params(arms_spec[arm])
            for it in (*wl24, *wl185):
                C.run_case(planner, it, engine=engine, guide_fac=gf, max_plans=mp, guide_overrides=g_over)
    gc.collect()
    warmup_s = round(time.perf_counter() - t_warm0, 3)
    print(f"[{env_kind}] Warmup complete in {warmup_s}s; starting balanced {rounds}-round confirmatory run...", flush=True)

    results_by_mp: dict[str, Any] = {}
    for mp in proto["design"]["max_plans_modes"]:
        mp_key = f"mp{mp}"
        arm_cases_wall: dict[str, dict[str, list[float]]] = {a: {} for a in arm_names}
        arm_cases_net: dict[str, dict[str, list[float]]] = {a: {} for a in arm_names}
        arm_first_plan: dict[str, list[float]] = {a: [] for a in arm_names}
        arm_verified_cnt: dict[str, int] = {a: 0 for a in arm_names}
        arm_gc_ms: dict[str, float] = {a: 0.0 for a in arm_names}
        arm_gc_counts: dict[str, list[int]] = {a: [0, 0, 0] for a in arm_names}
        arm_gc_gen_ms: dict[str, list[float]] = {a: [0.0, 0.0, 0.0] for a in arm_names}
        arm_per_round: dict[str, dict[str, Any]] = {a: {} for a in arm_names}

        for r_idx in range(rounds):
            order = arm_order_matrix[r_idx]
            for pos, arm in enumerate(order):
                engine, gf, g_over = _arm_call_params(arms_spec[arm])
                gc.collect()
                tracker = _GcTracker()
                gc.callbacks.append(tracker.callback)
                r_walls: list[float] = []
                r_nets: list[float] = []
                try:
                    for it in wl185:
                        tracker.reset_req()
                        t0 = time.perf_counter_ns()
                        res, _ = C.run_case(planner, it, engine=engine, guide_fac=gf, max_plans=mp, guide_overrides=g_over)
                        wall_ms = (time.perf_counter_ns() - t0) / 1e6
                        gc_ms = tracker.req_gc_ns / 1e6
                        net_ms = max(0.0, wall_ms - gc_ms)
                        cid = it["case_id"]
                        arm_cases_wall[arm].setdefault(cid, []).append(wall_ms)
                        arm_cases_net[arm].setdefault(cid, []).append(net_ms)
                        r_walls.append(wall_ms)
                        r_nets.append(net_ms)
                        fp_ms = float((res.telemetry or {}).get("first_plan_elapsed_ms") or wall_ms)
                        arm_first_plan[arm].append(fp_ms)
                        if res.status == "GOAL_VERIFIED":
                            arm_verified_cnt[arm] += 1
                finally:
                    if tracker.callback in gc.callbacks:
                        gc.callbacks.remove(tracker.callback)

                arm_gc_ms[arm] += tracker.total_ms
                for g in range(3):
                    arm_gc_counts[arm][g] += tracker.total_counts[g]
                    arm_gc_gen_ms[arm][g] += tracker.total_ms_by_gen[g]
                med_r = statistics.median(r_walls)
                thresh_r = max(20.0, 2.0 * med_r)
                arm_per_round[arm][str(r_idx)] = {
                    "arm_order": pos,
                    "wall_mean_ms": round(statistics.mean(r_walls), 4),
                    "wall_p95_ms": round(C.p95(r_walls), 4),
                    "net_mean_ms": round(statistics.mean(r_nets), 4),
                    "net_p95_ms": round(C.p95(r_nets), 4),
                    "gc_ms": round(tracker.total_ms, 4),
                    "gen2_count": tracker.total_counts[2],
                    "spikes_gt_max_20_or_2xmed": sum(1 for x in r_walls if x > thresh_r),
                }

        arm_summary: dict[str, Any] = {}
        for arm in arm_names:
            flat_w = [v for cid in sorted(arm_cases_wall[arm]) for v in arm_cases_wall[arm][cid]]
            flat_n = [v for cid in sorted(arm_cases_net[arm]) for v in arm_cases_net[arm][cid]]
            med_w = statistics.median(flat_w)
            thresh_w = max(20.0, 2.0 * med_w)
            arm_summary[arm] = {
                "requests": len(flat_w),
                "verified_requests": arm_verified_cnt[arm],
                "wall_mean_ms": round(statistics.mean(flat_w), 4),
                "wall_p50_ms": round(statistics.median(flat_w), 4),
                "wall_p95_ms": round(C.p95(flat_w), 4),
                "max_wall_ms": round(max(flat_w), 4),
                "net_mean_ms": round(statistics.mean(flat_n), 4),
                "net_p50_ms": round(statistics.median(flat_n), 4),
                "net_p95_ms": round(C.p95(flat_n), 4),
                "first_plan_p50_ms": round(statistics.median(arm_first_plan[arm]), 4),
                "first_plan_p95_ms": round(C.p95(arm_first_plan[arm]), 4),
                "gc_ms_total": round(arm_gc_ms[arm], 4),
                "gc_by_gen": {
                    f"gen{g}": {"count": arm_gc_counts[arm][g], "ms": round(arm_gc_gen_ms[arm][g], 4)}
                    for g in range(3)
                },
                "spikes_gt_max_20_or_2xmed": sum(1 for x in flat_w if x > thresh_w),
                "per_round": arm_per_round[arm],
            }

        n_boot = int(proto["design"]["bootstrap_iterations"])
        seed = int(proto["design"]["seed"])
        comparisons = {
            "stage_b_candidate_vs_v5_shipped": {
                "wall": C.cluster_bootstrap(arm_cases_wall["stage_b_candidate"], arm_cases_wall["v5_shipped"], n_boot=n_boot, seed=seed),
                "net": C.cluster_bootstrap(arm_cases_net["stage_b_candidate"], arm_cases_net["v5_shipped"], n_boot=n_boot, seed=seed),
            },
            "stage_b_cand_work_units_vs_v5_shipped": {
                "wall": C.cluster_bootstrap(arm_cases_wall["stage_b_cand_work_units"], arm_cases_wall["v5_shipped"], n_boot=n_boot, seed=seed),
                "net": C.cluster_bootstrap(arm_cases_net["stage_b_cand_work_units"], arm_cases_net["v5_shipped"], n_boot=n_boot, seed=seed),
            },
            "stage_b_candidate_vs_frozen_cicesq_rc": {
                "wall": C.cluster_bootstrap(arm_cases_wall["stage_b_candidate"], arm_cases_wall["frozen_cicesq_rc"], n_boot=n_boot, seed=seed),
                "net": C.cluster_bootstrap(arm_cases_net["stage_b_candidate"], arm_cases_net["frozen_cicesq_rc"], n_boot=n_boot, seed=seed),
            },
            "stage_b_candidate_vs_matched_m0_stage_b": {
                "wall": C.cluster_bootstrap(arm_cases_wall["stage_b_candidate"], arm_cases_wall["matched_m0_stage_b"], n_boot=n_boot, seed=seed),
                "net": C.cluster_bootstrap(arm_cases_net["stage_b_candidate"], arm_cases_net["matched_m0_stage_b"], n_boot=n_boot, seed=seed),
            },
        }
        results_by_mp[mp_key] = {
            "arm_summary": arm_summary,
            "comparisons": comparisons,
            "case_wall_ms": arm_cases_wall,
            "case_net_ms": arm_cases_net,
        }
        print(f"[{env_kind}] Completed {mp_key}: cand_wall_p95={arm_summary['stage_b_candidate']['wall_p95_ms']}ms vs v5={arm_summary['v5_shipped']['wall_p95_ms']}ms", flush=True)

    # Separated stage timing breakdown on wl24 verified cases (mp=3) for selected candidate.
    engine, gf, g_over = _arm_call_params(arms_spec["stage_b_candidate"])
    stage_rows: list[dict[str, float | str]] = []
    for it in wl24:
        res, search_wall_ms = C.run_case(planner, it, engine=engine, guide_fac=gf, max_plans=3, guide_overrides=g_over, profiling=True)
        if res.status != "GOAL_VERIFIED" or not res.plans:
            continue
        tel = res.telemetry or {}
        pp = tel.get("phase_profile") or {}
        t0 = time.perf_counter_ns()
        bundle = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
        scene_ms = (time.perf_counter_ns() - t0) / 1e6
        t1 = time.perf_counter_ns()
        student_bundle = project_student_facing_construction_bundle(bundle)
        proj_ms = (time.perf_counter_ns() - t1) / 1e6
        t2 = time.perf_counter_ns()
        payload_bytes = len(json.dumps(student_bundle, ensure_ascii=False).encode("utf-8"))
        ser_ms = (time.perf_counter_ns() - t2) / 1e6
        stage_rows.append(
            {
                "case_id": it["case_id"],
                "search_first_plan_ms": round(float(tel.get("first_plan_elapsed_ms") or search_wall_ms), 4),
                "search_post_first_plan_ms": round(float(tel.get("post_first_plan_search_ms") or 0.0), 4),
                "search_total_ms": round(search_wall_ms, 4),
                "proof_graph_ms": round(float(pp.get("graph_compile_ms") or 0.0), 4),
                "scene3d_adapter_ms": round(scene_ms, 4),
                "student_projection_ms": round(proj_ms, 4),
                "json_serialization_ms": round(ser_ms, 4),
                "end_to_end_ms": round(search_wall_ms + scene_ms + proj_ms + ser_ms, 4),
                "payload_bytes": payload_bytes,
            }
        )

    stage_summary = {}
    if stage_rows:
        for key in (
            "search_first_plan_ms",
            "search_post_first_plan_ms",
            "search_total_ms",
            "proof_graph_ms",
            "scene3d_adapter_ms",
            "student_projection_ms",
            "json_serialization_ms",
            "end_to_end_ms",
        ):
            vals = [float(r[key]) for r in stage_rows]
            stage_summary[key] = {
                "mean_ms": round(statistics.mean(vals), 4),
                "p50_ms": round(statistics.median(vals), 4),
                "p95_ms": round(C.p95(vals), 4),
            }

    out_doc = {
        "schema": "circ-confirmatory-runtime-measurement/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "environment_kind": env_kind,
        "locked_source_commit": lock_doc["locked_source_commit"],
        "protocol_schema": proto["schema"],
        "host_info": host_info,
        "warmup_seconds": warmup_s,
        "results": {
            mp_key: {
                "arm_summary": mp_val["arm_summary"],
                "comparisons": mp_val["comparisons"],
            }
            for mp_key, mp_val in results_by_mp.items()
        },
        "separated_stage_breakdown_wl24_mp3": {
            "verified_cases": len(stage_rows),
            "summary": stage_summary,
        },
    }
    C.assert_zero_paths(out_doc, f"confirmatory_{env_kind}")
    fname = "confirmatory_linux_4c4g.json" if env_kind == "linux" else "confirmatory_windows.json"
    out_path = RUN_DIR / "cycle3" / fname
    C.write_json(out_path, out_doc)
    print(f"WROTE {out_path}", flush=True)
    return out_path


def _emit_final_qualification() -> pathlib.Path:
    proto, lock_doc = _verify_protocol_and_lock()
    lin = json.loads((RUN_DIR / "cycle3" / "confirmatory_linux_4c4g.json").read_text(encoding="utf-8"))
    win = json.loads((RUN_DIR / "cycle3" / "confirmatory_windows.json").read_text(encoding="utf-8"))
    crit = proto["acceptance_criteria"]["required_checks_per_platform"]

    platform_checks: dict[str, Any] = {}
    all_pass = True
    for label, doc in (("linux_4c4g", lin), ("windows", win)):
        checks: dict[str, Any] = {}
        for mp_key in ("mp1", "mp3"):
            comps = doc["results"][mp_key]["comparisons"]
            for arm_prefix, comp_key in (
                ("primary", "stage_b_candidate_vs_v5_shipped"),
                ("work_units", "stage_b_cand_work_units_vs_v5_shipped"),
            ):
                for metric in ("wall", "net"):
                    c = comps[comp_key][metric]
                    upper = float(c["p95_paired_ci_95"][1])
                    limit = float(crit[f"{mp_key}_{arm_prefix}_{metric}_p95_ci95_upper_max"])
                    ok = upper <= limit
                    checks[f"{mp_key}_{arm_prefix}_{metric}_p95_ci95_upper"] = {
                        "ratio": c["p95_ratio"],
                        "ci95": c["p95_paired_ci_95"],
                        "mean_ratio": c["mean_ratio"],
                        "limit": limit,
                        "pass": ok,
                    }
                    if not ok:
                        all_pass = False
        platform_pass = all(v["pass"] for v in checks.values())
        platform_checks[label] = {
            "platform_pass": platform_pass,
            "checks": checks,
            "separated_stage_summary": doc["separated_stage_breakdown_wl24_mp3"]["summary"],
        }

    # Verify same locked commit and clean host constraints.
    lin_ok = lin.get("host_info", {}).get("cgroup_limits", {}).get("cpus") == 4.0
    win_cpu = float(win.get("host_info", {}).get("background_cpu", {}).get("mean_background_cpu_pct", 999.0))
    win_ok = win_cpu <= 15.0
    if not (lin_ok and win_ok):
        all_pass = False

    report = {
        "schema": "circ-final-standalone-runtime-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "campaign": "coordinated-integration-reliability-closure",
        "locked_source_commit": lock_doc["locked_source_commit"],
        "protocol_ref": "preregistered/CIRC_RUNTIME_CONFIRMATORY_PROTOCOL.json",
        "candidate_lock_ref": "manifests/CIRC_CANDIDATE_LOCK.json",
        "inputs": {
            "linux_4c4g_ref": "cycle3/confirmatory_linux_4c4g.json",
            "linux_4c4g_sha256": C.sha256_file(RUN_DIR / "cycle3" / "confirmatory_linux_4c4g.json"),
            "windows_ref": "cycle3/confirmatory_windows.json",
            "windows_sha256": C.sha256_file(RUN_DIR / "cycle3" / "confirmatory_windows.json"),
        },
        "environment_validity": {
            "linux_4c4g_valid": lin_ok,
            "windows_idle_cpu_valid": win_ok,
            "windows_mean_background_cpu_pct": win_cpu,
        },
        "platform_qualification": platform_checks,
        "verdict": "STANDALONE_RUNTIME_QUALIFICATION_PASSED" if all_pass else "STANDALONE_RUNTIME_QUALIFICATION_FAILED",
        "all_gates_pass": all_pass,
        "sbrc_historical_gate8_note": "Prior SBRC Gate 8 FAIL under cold un-warmed Round-0 + biased SEED+1 arm ordering remains untouched and preserved in SBRC history.",
    }
    C.assert_zero_paths(report, "FINAL_STANDALONE_RUNTIME_QUALIFICATION")
    out_path = RUN_DIR / "FINAL_STANDALONE_RUNTIME_QUALIFICATION.json"
    C.write_json(out_path, report)
    print(f"VERDICT: {report['verdict']} -> {out_path}")
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--linux", action="store_true")
    ap.add_argument("--windows", action="store_true")
    ap.add_argument("--emit", action="store_true")
    args = ap.parse_args()
    if not (args.linux or args.windows or args.emit):
        ap.error("Specify one of --linux, --windows, --emit")
    if args.linux:
        _run_platform("linux")
    if args.windows:
        _run_platform("windows")
    if args.emit:
        _emit_final_qualification()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
