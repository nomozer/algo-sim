# -*- coding: utf-8 -*-
"""Shared SGCCI evaluation core: Win32/Linux memory & CPU instrumentation, 9-boundary timers, structural fingerprints, and executable Phase L9 gates."""
from __future__ import annotations

import collections
import ctypes
from ctypes import wintypes
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any, Callable

import amocl_eval_core as AC
import dcp_eval_core as DC
from app.simulation.construction import policy as P
from app.simulation.construction.graph import validate_construction_graph
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import (
    _method_theorem_family,
    classify_alternative_plan_pair,
    compile_multiplan_scene3d_bundle,
)
from app.simulation.construction.verifier import VerificationReplayCache, verify_full_proof_and_scene

_MIB = 1024.0 * 1024.0


class _PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


class _FILETIME(ctypes.Structure):
    _fields_ = [("dwLowDateTime", wintypes.DWORD), ("dwHighDateTime", wintypes.DWORD)]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_uint64),
        ("ullAvailPhys", ctypes.c_uint64),
        ("ullTotalPageFile", ctypes.c_uint64),
        ("ullAvailPageFile", ctypes.c_uint64),
        ("ullTotalVirtual", ctypes.c_uint64),
        ("ullAvailVirtual", ctypes.c_uint64),
        ("ullAvailExtendedVirtual", ctypes.c_uint64),
    ]


def _ft_to_int(ft: _FILETIME) -> int:
    return (int(ft.dwHighDateTime) << 32) | int(ft.dwLowDateTime)


def measure_process_memory() -> dict[str, Any]:
    """Measure process RSS/WorkingSet, Peak WS, and Private bytes safely (no 0.0 fabrication)."""
    if sys.platform == "win32":
        try:
            k32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_PROCESS_MEMORY_COUNTERS_EX),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            pmc = _PROCESS_MEMORY_COUNTERS_EX()
            pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS_EX)
            if psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
                return {
                    "status": "OK",
                    "working_set_mib": round(pmc.WorkingSetSize / _MIB, 3),
                    "peak_working_set_mib": round(pmc.PeakWorkingSetSize / _MIB, 3),
                    "private_mib": round(pmc.PrivateUsage / _MIB, 3),
                }
        except Exception as exc:
            return {"status": "NOT_MEASURED", "error": repr(exc), "working_set_mib": None, "peak_working_set_mib": None, "private_mib": None}
    proc_status = Path("/proc/self/status")
    if proc_status.is_file():
        vals: dict[str, float] = {}
        for ln in proc_status.read_text(encoding="utf-8").splitlines():
            for k, outk in (("VmRSS:", "working_set_mib"), ("VmHWM:", "peak_working_set_mib")):
                if ln.startswith(k):
                    kb = float(ln.split()[1])
                    vals[outk] = round(kb / 1024.0, 3)
        if "working_set_mib" in vals:
            return {"status": "OK", "private_mib": None, **vals}
    return {"status": "NOT_MEASURED", "working_set_mib": None, "peak_working_set_mib": None, "private_mib": None}


def verify_memory_instrumentation(alloc_mib: int = 16) -> dict[str, Any]:
    """Sanity-check harness by touching a known allocation and verifying positive memory increase."""
    before = measure_process_memory()
    buf = bytearray(alloc_mib * 1024 * 1024)
    for idx in range(0, len(buf), 4096):
        buf[idx] = 1
    after = measure_process_memory()
    del buf
    if before["status"] != "OK" or after["status"] != "OK":
        return {"passed": False, "before": before, "after": after, "delta_working_set_mib": None}
    delta = round(float(after["working_set_mib"]) - float(before["working_set_mib"]), 3)
    return {
        "passed": delta >= float(alloc_mib) * 0.5,
        "alloc_mib": alloc_mib,
        "delta_working_set_mib": delta,
        "before": before,
        "after": after,
    }


def read_host_counters() -> dict[str, Any]:
    """Read cumulative system CPU times and available RAM via Win32 API (zero subprocesses)."""
    if sys.platform != "win32":
        return {"status": "NOT_MEASURED"}
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        idle_t, kern_t, user_t = _FILETIME(), _FILETIME(), _FILETIME()
        k32.GetSystemTimes.argtypes = [ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME), ctypes.POINTER(_FILETIME)]
        k32.GetSystemTimes.restype = wintypes.BOOL
        ok_t = bool(k32.GetSystemTimes(ctypes.byref(idle_t), ctypes.byref(kern_t), ctypes.byref(user_t)))
        ms = _MEMORYSTATUSEX()
        ms.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
        k32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(_MEMORYSTATUSEX)]
        k32.GlobalMemoryStatusEx.restype = wintypes.BOOL
        ok_m = bool(k32.GlobalMemoryStatusEx(ctypes.byref(ms)))
        if not (ok_t and ok_m):
            return {"status": "NOT_MEASURED"}
        return {
            "status": "OK",
            "t": time.perf_counter(),
            "idle": _ft_to_int(idle_t),
            "kern": _ft_to_int(kern_t),
            "user": _ft_to_int(user_t),
            "total_ram_gb": round(ms.ullTotalPhys / (1024.0**3), 3),
            "avail_ram_gb": round(ms.ullAvailPhys / (1024.0**3), 3),
            "memory_load_pct": int(ms.dwMemoryLoad),
        }
    except Exception as exc:
        return {"status": "NOT_MEASURED", "error": repr(exc)}


def compute_host_window_stats(t_start: dict[str, Any], t_end: dict[str, Any], *, proc_cpu_s: float) -> dict[str, Any]:
    """Decompose total host CPU% vs benchmark process CPU% during one measurement window."""
    if t_start.get("status") != "OK" or t_end.get("status") != "OK":
        return {"status": "NOT_MEASURED", "total_cpu_pct": None, "estimated_background_cpu_pct": None}
    dt = max(1e-6, float(t_end["t"]) - float(t_start["t"]))
    d_idle = max(0, int(t_end["idle"]) - int(t_start["idle"]))
    d_kern = max(0, int(t_end["kern"]) - int(t_start["kern"]))
    d_user = max(0, int(t_end["user"]) - int(t_start["user"]))
    d_tot = max(1, d_kern + d_user)
    total_cpu_pct = max(0.0, min(100.0, 100.0 * (1.0 - (d_idle / float(d_tot)))))
    ncpu = max(1, int(os.cpu_count() or 1))
    bench_cpu_pct = max(0.0, min(100.0, 100.0 * (proc_cpu_s / (dt * float(ncpu)))))
    bg_cpu_pct = max(0.0, total_cpu_pct - bench_cpu_pct)
    return {
        "status": "OK",
        "window_wall_s": round(dt, 3),
        "total_cpu_pct": round(total_cpu_pct, 2),
        "benchmark_process_cpu_pct": round(bench_cpu_pct, 2),
        "estimated_background_cpu_pct": round(bg_cpu_pct, 2),
        "avail_ram_gb_before": t_start.get("avail_ram_gb"),
        "avail_ram_gb_after": t_end.get("avail_ram_gb"),
    }


def compute_structural_fingerprint(frame: Any, goal_specs: tuple[Any, ...], reference_ops: tuple[str, ...] | None = None) -> dict[str, Any]:
    """Compute pre-execution structural, dependency, and optional audit-only composition fingerprints."""
    from app.simulation.construction.prerequisites import compute_goal_relevant_pending_ids
    from app.simulation.construction.state import make_initial_search_state
    import build_fresh_adaptive_adoption_splits as BAF

    exact_sig, norm_sig = BAF._canonical_geom_sig(frame, tuple(goal_specs))
    init_st = make_initial_search_state(frame)
    kind_counts = collections.Counter(o.object_kind for o in init_st.objects.values())
    rel_counts = collections.Counter(r[0] for r in init_st.relations)
    is_iso = tuple(tuple(str(x) for x in row) for row in frame.chart_metric_strs) == (
        ("1", "0", "0"),
        ("0", "1", "0"),
        ("0", "0", "1"),
    )
    goal_kinds = sorted(str(g.goal_kind) for g in goal_specs)
    fam_payload = {
        "objects": sorted(kind_counts.items()),
        "relations": sorted(rel_counts.items()),
        "isotropic_metric": is_iso,
        "goals": goal_kinds,
    }
    fam_sig = hashlib.sha256(json.dumps(fam_payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    rel_ids, irrel_ids = compute_goal_relevant_pending_ids(init_st, tuple(goal_specs))
    rel_ops = sorted(p.operator_id for p in init_st.pending if p.req_id in rel_ids)
    irrel_ops = sorted(p.operator_id for p in init_st.pending if p.req_id in irrel_ids)
    dep_payload = {"rel_ops": rel_ops, "irrel_ops": irrel_ops, "goal_count": len(goal_specs)}
    dep_sig = hashlib.sha256(json.dumps(dep_payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]

    out = {
        "exact_sig": exact_sig,
        "norm_sig": norm_sig,
        "structural_family_sig": fam_sig,
        "dependency_sig": dep_sig,
        "goal_kinds": goal_kinds,
        "isotropic_metric": is_iso,
        "pending_total": len(init_st.pending),
        "relevant_pending_ops": rel_ops,
        "irrelevant_pending_ops": irrel_ops,
    }
    if reference_ops is not None:
        out["reference_composition_sig"] = hashlib.sha256(
            json.dumps({"ops": list(reference_ops), "goals": goal_kinds}, sort_keys=True).encode("utf-8")
        ).hexdigest()[:16]
    return out


def holm_bonferroni_adjust(p_values: dict[str, float]) -> dict[str, float]:
    """Step-down Holm-Bonferroni adjusted p-values for preregistered multiple comparisons."""
    items = sorted(p_values.items(), key=lambda kv: float(kv[1]))
    m = len(items)
    adjusted: dict[str, float] = {}
    running_max = 0.0
    for idx, (k, p) in enumerate(items):
        adj = min(1.0, float(p) * float(m - idx))
        running_max = max(running_max, adj)
        adjusted[k] = round(running_max, 6)
    return adjusted


def load_amocl_policy(entry: dict[str, Any]) -> P.ConstructionPolicy:
    pol = P.load_policy_artifact(Path(entry["path"]), expected_sha256=entry["file_sha256"])
    if "model_id" in entry and pol.model_id != entry["model_id"]:
        raise P.PolicyLoadError("MODEL_ID_MISMATCH", f"{pol.model_id} != {entry['model_id']}")
    if "weights_sha256" in entry and pol.artifact.get("weights_sha256") != entry["weights_sha256"]:
        raise P.PolicyLoadError("CHECKSUM_MISMATCH", "weights_sha256 mismatch vs manifest")
    return pol


def evaluate_case_sgcci(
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
    reuse_verified_proof_fragments: bool | None = None,
    measure_serialization: bool = True,
) -> dict[str, Any]:
    """Execute one problem cleanly with disaggregated 9-boundary timers and uncached independent replay."""
    eng = engine_selector(frame, goal_specs) if callable(engine_selector) else str(engine_selector)
    b_kw: dict[str, Any] = {
        "max_plans": max_plans,
        "max_depth": 8,
        "max_expanded_states": 250,
        "max_candidate_operators": 600,
        "max_wall_clock_ms": 2000.0,
        "enable_phase_profiling": True,
        **P.SEARCH_ENGINES[eng],
        **(budget_overrides or {}),
    }
    if reuse_verified_proof_fragments is not None:
        b_kw["reuse_verified_proof_fragments"] = bool(reuse_verified_proof_fragments)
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

    # Complete construction bundle = presentation + Scene3D + JSON serialization (distinct from search_wall_ms & replay!)
    bundle = None
    pres_scene_ms = 0.0
    ser_ms = 0.0
    bundle_wall_ms: float | None = None
    if check_scene3d and res.status == "GOAL_VERIFIED" and res.plans:
        tb0 = time.perf_counter()
        bundle = compile_multiplan_scene3d_bundle(frame, res.plans)
        pres_scene_ms = (time.perf_counter() - tb0) * 1000.0
        if measure_serialization:
            ts0 = time.perf_counter()
            _ = json.dumps(bundle, ensure_ascii=False, separators=(",", ":"))
            ser_ms = (time.perf_counter() - ts0) * 1000.0
        bundle_wall_ms = search_wall_ms + pres_scene_ms + ser_ms
    elif res.status == "GOAL_VERIFIED":
        bundle_wall_ms = search_wall_ms

    # Strictly uncached independent L0-L4 + Scene3D + oracle verification (timed outside bundle_wall_ms!)
    tr0 = time.perf_counter()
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
            v_rep = verify_full_proof_and_scene(pg, frame.chart_metric, scene3d=sc3d, strict_node_replay=True, replay_cache=None)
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
    independent_replay_ms = (time.perf_counter() - tr0) * 1000.0

    tel = res.telemetry or {}
    fb_meta = tel.get("policy_fallback") or {}
    used_fallback = bool(fb_meta)
    total_exp = int(tel.get("expanded_states") or 0) + int(fb_meta.get("guided_expanded_states") or 0)
    pg_tel = fb_meta.get("guide") or tel.get("policy_guidance") or {}
    pp = tel.get("phase_profile") or {}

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
        from app.simulation.construction.presentation_adapter import canonical_method_signature_v2, classify_method_equivalence
        sigs_v2 = {canonical_method_signature_v2(p.proof_graph, goal_specs) for p in res.plans}
        distinct_method_count_v2 = len(sigs_v2)
        v2_equiv_counts: dict[str, int] = {}
        for p in res.plans[1:]:
            v2_lbl, _ = classify_method_equivalence(res.plans[0], p, goal_specs=goal_specs)
            v2_equiv_counts[v2_lbl] = v2_equiv_counts.get(v2_lbl, 0) + 1
        if measure_diversity and bundle is not None:
            for pd in bundle.get("plans") or ():
                cls = str((pd.get("scene3d") or {}).get("diagnostics", {}).get("alternative_method_classification") or "unknown")
                alt_cls_map[cls] = alt_cls_map.get(cls, 0) + 1
        elif measure_diversity:
            alt_cls_map["primary_verified_method"] = 1
            for p in res.plans[1:]:
                cls = classify_alternative_plan_pair(res.plans[0], p)
                alt_cls_map[cls] = alt_cls_map.get(cls, 0) + 1
    else:
        distinct_method_count_v2 = 0
        v2_equiv_counts = {}

    stage_a_calls = int(pg_tel.get("stage_a_calls", tel.get("policy_calls_before_first_plan") or 0))
    stage_b_calls = int(pg_tel.get("stage_b_calls", tel.get("policy_calls_after_first_plan") or 0))
    pol_calls = int(pg_tel.get("calls") or (stage_a_calls + stage_b_calls))
    pol_skips = int(pg_tel.get("skipped_calls") or 0)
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
        "first_plan_discovered_ms": tel.get("first_plan_discovered_ms"),
        "first_plan_elapsed_ms": tel.get("first_plan_elapsed_ms"),
        "post_first_plan_search_ms": tel.get("post_first_plan_search_ms"),
        "wall_ms": round(search_wall_ms, 3),
        "exact_verify_ms": round(float(pp.get("exact_verify_ms") or 0.0), 3),
        "graph_compile_ms": round(float(pp.get("graph_compile_ms") or 0.0), 3),
        "presentation_and_scene3d_ms": round(pres_scene_ms, 3),
        "serialization_ms": round(ser_ms, 3),
        "complete_bundle_ms": round(bundle_wall_ms, 3) if bundle_wall_ms is not None else None,
        "independent_replay_ms": round(independent_replay_ms, 3),
        "plans_returned": rep["plans_returned"],
        "plans_replayed": rep["plans_replayed"],
        "plans_valid": rep["plans_valid"],
        "plans_failed": rep["plans_failed"],
        "plan1_steps": plan1_steps,
        "plan1_aux": plan1_aux,
        "mean_plan_steps": mean_plan_steps,
        "mean_plan_aux": mean_plan_aux,
        "distinct_method_count": distinct_method_count,
        "distinct_method_count_v2": distinct_method_count_v2,
        "v2_method_equivalence": v2_equiv_counts,
        "alternative_classifications": alt_cls_map,
        "stage_a_calls": stage_a_calls,
        "stage_b_calls": stage_b_calls,
        "policy_calls_total": pol_calls,
        "policy_skipped_calls_total": pol_skips,
        "used_fallback": used_fallback,
        "stage_switch_event": pg_tel.get("stage_switch_event"),
        "stage_switch_rekey_ms": float(pg_tel.get("stage_switch_rekey_ms") or 0.0),
        "policy_ms_total": float(pg_tel.get("policy_ms_total") or 0.0),
        "confidence_decisions": int(pg_tel.get("confidence_decisions") or 0),
        "confidence_accepted": int(pg_tel.get("confidence_accepted") or 0),
        "confidence_abstained": int(pg_tel.get("confidence_abstained") or 0),
        "ver_cache_hits": int(vc_stats.get("hits") or 0),
        "ver_cache_misses": int(vc_stats.get("misses") or 0),
    }


def compute_sgcci_metrics(
    per_case_rows: list[dict[str, Any]],
    baseline_rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compute separated metrics plus disaggregated timer & guidance-participation summaries."""
    base = AC.compute_amocl_metrics(per_case_rows, baseline_rows=baseline_rows)
    pos_rows = [r for r in per_case_rows if r.get("expected_positive", True)]
    pos_solved = [r for r in pos_rows if r.get("solved_valid")]

    disc_ms = [float(r["first_plan_discovered_ms"]) for r in pos_solved if r.get("first_plan_discovered_ms") is not None]
    ver_ms = [float(r.get("exact_verify_ms") or 0.0) for r in pos_solved]
    gc_ms = [float(r.get("graph_compile_ms") or 0.0) for r in pos_solved]
    ps_ms = [float(r.get("presentation_and_scene3d_ms") or 0.0) for r in pos_solved]
    ser_ms = [float(r.get("serialization_ms") or 0.0) for r in pos_solved]
    rep_ms = [float(r.get("independent_replay_ms") or 0.0) for r in pos_solved]

    pol_invoked_cases = sum(1 for r in pos_rows if int(r.get("policy_calls_total") or 0) > 0)
    fb_cases = sum(1 for r in pos_rows if r.get("used_fallback"))
    conf_dec = sum(int(r.get("confidence_decisions") or 0) for r in pos_rows)
    conf_acc = sum(int(r.get("confidence_accepted") or 0) for r in pos_rows)
    conf_abs = sum(int(r.get("confidence_abstained") or 0) for r in pos_rows)

    base["timer_breakdown_pos_solved_ms"] = {
        "first_plan_discovered_p95": AC._p95(disc_ms),
        "exact_verify_mean": round(statistics.mean(ver_ms), 3) if ver_ms else 0.0,
        "graph_compile_mean": round(statistics.mean(gc_ms), 3) if gc_ms else 0.0,
        "presentation_and_scene3d_mean": round(statistics.mean(ps_ms), 3) if ps_ms else 0.0,
        "serialization_mean": round(statistics.mean(ser_ms), 3) if ser_ms else 0.0,
        "independent_replay_mean": round(statistics.mean(rep_ms), 3) if rep_ms else 0.0,
    }
    base["guidance_participation"] = {
        "positive_cases": len(pos_rows),
        "cases_with_policy_invoked": pol_invoked_cases,
        "cases_invoking_m0_fallback": fb_cases,
        "confidence_decisions": conf_dec,
        "confidence_accepted": conf_acc,
        "confidence_abstained": conf_abs,
    }
    return base


def evaluate_sgcci_gates(
    *,
    candidate_id: str,
    candidate_metrics: dict[str, Any],
    baseline_m0: dict[str, Any],
    strongest_frozen: dict[str, Any],
    forgetting_controls: dict[str, dict[str, Any]],
    invariance_audit: dict[str, Any],
    protocol_spec: dict[str, Any],
    objective: str = "full_search",  # "first_plan" | "full_search" | "confidence_selective"
    artifact_locked: bool = True,
    dataset_locked: bool = True,
    candidate_locked_before_eval: bool = True,
    post_hoc_selected: bool = False,
    memory_measured: bool = True,
    host_cpu_qualified: bool = False,
    require_official_runtime: bool = False,
    min_meaningful_invocation_rate: float = 0.25,
) -> dict[str, Any]:
    """Executable Phase L9 gate enforcing EVERY mandatory structural/lock/safety/gain check."""
    min_gain = float(protocol_spec.get("min_objective_gain_vs_m0", 0.10))
    max_lat_ratio = float(protocol_spec.get("max_latency_p95_ratio", 1.10))

    # 1. Forgetting check (mathematical capability + optional learned-efficiency margin vs frozen)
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
        if "max_all_pos_expanded" in ctrl and float(ctrl.get("positive_attempt_mean_expanded", 1e9)) > float(ctrl["max_all_pos_expanded"]):
            forgetting_ok = False

    # 2. Objective gain + uncertainty
    if objective == "first_plan":
        cand_obj = float(candidate_metrics.get("c_first_all_pos_attempt_mean_expanded", 0.0))
        m0_obj = float(baseline_m0.get("c_first_all_pos_attempt_mean_expanded", 0.0))
        ci_hi = float((candidate_metrics.get("clustered_ci95_first_plan_ratio") or {}).get("ci95_high", 1.0))
    else:
        cand_obj = float(candidate_metrics.get("positive_attempt_mean_expanded", 0.0))
        m0_obj = float(baseline_m0.get("positive_attempt_mean_expanded", 0.0))
        ci_hi = float((candidate_metrics.get("clustered_ci95_total_ratio") or {}).get("ci95_high", 1.0))

    gain_ok = m0_obj > 0.0 and cand_obj <= (1.0 - min_gain) * m0_obj and ci_hi < 1.0
    if bool(protocol_spec.get("must_match_or_beat_strongest_frozen", False)):
        fr_obj = float(
            strongest_frozen.get("c_first_all_pos_attempt_mean_expanded" if objective == "first_plan" else "positive_attempt_mean_expanded", float("inf"))
        )
        if cand_obj > fr_obj + 1e-9:
            gain_ok = False

    gp = candidate_metrics.get("guidance_participation") or {}
    invoked_rate = float(gp.get("cases_with_policy_invoked", 0)) / max(1, int(gp.get("positive_cases", 1)))
    learning_cov_ok = invoked_rate >= min_meaningful_invocation_rate

    lat_cap = max_lat_ratio * max(
        float(baseline_m0.get("positive_attempt_wall_p95_ms", 0.0)),
        float(strongest_frozen.get("positive_attempt_wall_p95_ms", 0.0)),
    )
    diag_lat_ok = float(candidate_metrics.get("positive_attempt_wall_p95_ms", float("inf"))) <= lat_cap
    runtime_ok = diag_lat_ok and (host_cpu_qualified if require_official_runtime else True)

    checks = {
        "artifact_lock": bool(artifact_locked),
        "dataset_lock": bool(dataset_locked),
        "candidate_lock_before_eval": bool(candidate_locked_before_eval and not post_hoc_selected),
        "invariance": bool(invariance_audit.get("f5_all_invariances_passed") is True),
        "zero_leakage": int(invariance_audit.get("pre_execution_leak_count", 1)) == 0,
        "correctness_and_replay_100pct": (
            int(candidate_metrics.get("plans_returned_total", 0)) > 0
            and int(candidate_metrics.get("plans_replayed_total", 0)) == int(candidate_metrics.get("plans_returned_total", 0))
            and int(candidate_metrics.get("plans_valid_total", 0)) == int(candidate_metrics.get("plans_returned_total", 0))
            and int(candidate_metrics.get("plans_failed_total", 0)) == 0
        ),
        "coverage_non_inferior": (
            int(candidate_metrics.get("positive_solved", 0)) >= int(baseline_m0.get("positive_solved", 0))
            and int(candidate_metrics.get("positive_solved", 0)) >= int(strongest_frozen.get("positive_solved", 0))
        ),
        "negative_refusal_100pct": (
            int(candidate_metrics.get("negative_refused", 0)) == int(candidate_metrics.get("negative_total", 0))
            and len(candidate_metrics.get("false_served") or ()) == 0
        ),
        "per_case_plan_method_preservation": (
            len(candidate_metrics.get("plans_lost_cases") or ()) == 0
            and int((candidate_metrics.get("diversity") or {}).get("cases_with_multiple_distinct_methods", 0))
            >= int((baseline_m0.get("diversity") or {}).get("cases_with_multiple_distinct_methods", 0))
        ),
        "objective_specific_gain": bool(gain_ok),
        "meaningful_learning_coverage": bool(learning_cov_ok),
        "forgetting": bool(forgetting_ok),
        "resource_and_memory_measured": bool(memory_measured and diag_lat_ok),
        "runtime_qualification": bool(runtime_ok),
    }
    failed = [k for k, v in checks.items() if not v]
    return {
        "candidate_id": candidate_id,
        "objective": objective,
        "runtime_qualification_scope": "OFFICIAL_IDLE_HOST_M4_QUALIFICATION" if (require_official_runtime and host_cpu_qualified) else "DIAGNOSTIC_LATENCY_SCREEN_ONLY",
        "checks": checks,
        "failed_checks": failed,
        "passed": len(failed) == 0,
    }
