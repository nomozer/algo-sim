# -*- coding: utf-8 -*-
"""SBRC Cycle 3 — matched Windows + Linux 4c/4g runtime qualification of the locked Stage-B candidate.

Modes:
  --linux          host launcher: runs `--worker` inside `axo-backend-c166:base` (--cpus=4 --memory=4g --network=none, ro mount)
                   and stores raw/runtime_linux_4c4g.json
  --windows        Windows host measurement with idle-host pre-check / monitoring (<= 3 bounded windows) -> raw/runtime_windows.json
  --merge          builds MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json (+ historical CICESQ M4 reported unchanged)
  --worker         in-container measurement (prints one JSON line)
Protocol: preregistered/SBRC_RUNTIME_PROTOCOL.json (arms, budgets, rounds, thresholds, hard cohort). No adaptive round extension.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import ctypes
from datetime import datetime, timezone
import json
import multiprocessing as mp
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import threading
import time
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

P = C.P
PROTO_PATH = C.RUN_DIR / "preregistered/SBRC_RUNTIME_PROTOCOL.json"
LOCK_PATH = C.RUN_DIR / "manifests/SBRC_CANDIDATE_LOCK.json"
RAW = C.RUN_DIR / "raw"
OUT = C.RUN_DIR / "MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json"
ARM_IDS = ("v5_shipped", "frozen_cicesq_rc", "stage_b_candidate", "matched_m0_stage_b")
SMOKE = os.environ.get("SBRC_RUNTIME_SMOKE") == "1"


def _proto() -> dict[str, Any]:
    return json.loads(PROTO_PATH.read_text(encoding="utf-8"))


# ── resources ────────────────────────────────────────────────────────────────
def peak_mem_mib() -> dict[str, Any]:
    if sys.platform.startswith("linux"):
        out: dict[str, Any] = {}
        for ln in Path("/proc/self/status").read_text(encoding="utf-8", errors="ignore").splitlines():
            for k, ok in (("VmRSS:", "rss_mib"), ("VmHWM:", "peak_rss_mib")):
                if ln.startswith(k):
                    out[ok] = round(int(ln.split()[1]) / 1024.0, 3)
        for f, ok in (("/sys/fs/cgroup/memory.peak", "cgroup_memory_peak_mib"), ("/sys/fs/cgroup/memory.current", "cgroup_memory_current_mib")):
            p = Path(f)
            if p.is_file():
                try:
                    out[ok] = round(int(p.read_text().strip()) / 1048576.0, 3)
                except ValueError:
                    pass
        return out
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in (
            "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
            "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    ps = ctypes.WinDLL("psapi", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    ps.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    if not ps.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
        return {}
    return {"rss_mib": round(pmc.WorkingSetSize / 1048576.0, 3), "peak_rss_mib": round(pmc.PeakWorkingSetSize / 1048576.0, 3)}


def cgroup_limits() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for f, k in (("/sys/fs/cgroup/cpu.max", "cpu_max"), ("/sys/fs/cgroup/memory.max", "memory_max")):
        p = Path(f)
        if p.is_file():
            out[k] = p.read_text().strip()
    try:
        q, per = out.get("cpu_max", "").split()
        out["cpus"] = round(int(q) / int(per), 3)
    except ValueError:
        pass
    try:
        out["memory_gib"] = round(int(out.get("memory_max", "")) / 1073741824.0, 3)
    except ValueError:
        pass
    return out


class BgSampler:
    """0.5 s host CPU sampler (Windows); background = total host CPU - this process CPU. Never touches other processes."""

    def __init__(self) -> None:
        import sgcci_eval_core as SC
        self.SC = SC
        self.samples: list[dict[str, Any]] = []
        self._stop = threading.Event()
        self._t: threading.Thread | None = None

    def start(self) -> "BgSampler":
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        return self

    def _run(self) -> None:
        ph, pc = self.SC.read_host_counters(), time.process_time()
        while not self._stop.wait(0.5):
            ch, cc = self.SC.read_host_counters(), time.process_time()
            st = self.SC.compute_host_window_stats(ph, ch, proc_cpu_s=max(0.0, cc - pc))
            if st.get("estimated_background_cpu_pct") is not None:
                self.samples.append(st)
            ph, pc = ch, cc

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        if self._t:
            self._t.join(timeout=2)
        bg = [s["estimated_background_cpu_pct"] for s in self.samples]
        tot = [s["total_cpu_pct"] for s in self.samples]
        return {"samples": len(bg), "mean_background_cpu_pct": round(statistics.mean(bg), 3) if bg else None,
                "p95_background_cpu_pct": round(C.p95(bg), 3) if bg else None, "mean_total_cpu_pct": round(statistics.mean(tot), 3) if tot else None}


# ── single request ───────────────────────────────────────────────────────────
def make_arms() -> dict[str, tuple[str, Any]]:
    if SMOKE and not LOCK_PATH.is_file():
        cand = "optimized-s2-deep-prereq-certified-stage-b-progress"
    else:
        cand = json.loads(LOCK_PATH.read_text(encoding="utf-8"))["selected_candidate"]["search_engine"]
    return {
        "v5_shipped": ("optimized", C.guide_factory("v5_shipped")),
        "frozen_cicesq_rc": ("optimized-s2-deep-prereq-certified", C.guide_factory("unified_rel98_consolidated")),
        "stage_b_candidate": (cand, C.guide_factory("unified_rel98_consolidated")),
        "matched_m0_stage_b": (cand, None),
    }


def one(planner: Any, it: dict[str, Any], eng: str, fac: Any, mpl: int, *, deterministic: bool = False, deadline: float | None = None, bundle: bool = False) -> dict[str, Any]:
    from app.simulation.construction.planner import _plan_footprint
    extra = {"max_wall_clock_ms": float(deadline)} if deadline is not None else {}
    bd = C.make_budget(eng, mpl, **extra)
    g = (fac(it["frame"], it["goal_specs"], mpl, max_call_ms=60000.0) if deterministic else fac(it["frame"], it["goal_specs"], mpl)) if fac else None
    c0, t0 = time.process_time(), time.perf_counter()
    res = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
    if bundle and res.status == "GOAL_VERIFIED" and res.plans:
        from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle, project_student_facing_construction_bundle
        project_student_facing_construction_bundle(compile_multiplan_scene3d_bundle(it["frame"], res.plans))
    wall, cpu = (time.perf_counter() - t0) * 1000.0, (time.process_time() - c0) * 1000.0
    ss = C.stage_summary(res)
    tel = res.telemetry or {}
    return {
        "wall_ms": round(wall, 4), "cpu_ms": round(cpu, 4), "status": res.status, "plans": len(res.plans),
        "expanded": ss["expanded_total"], "post_p1": ss["post_first_plan_expanded"], "first_plan_ms": ss["first_plan_verified_ms"],
        "stop_reason": ss["stop_reason"], "cand_ops": tel.get("candidate_operators_evaluated"), "fallback": ss["used_full_request_fallback"],
        "disabled": getattr(g, "disabled_reason", None) if g is not None else None,
        "footprints": [C.hashlib.sha256(_plan_footprint(p.proof_graph).encode()).hexdigest()[:16] for p in res.plans],
    }


def interleaved(planner: Any, items: list[dict[str, Any]], arms: dict[str, tuple[str, Any]], mpl: int, *, seed: int, bundle: bool = False, rounds: int = 5) -> dict[str, dict[str, list[dict[str, Any]]]]:
    obs: dict[str, dict[str, list[dict[str, Any]]]] = {a: defaultdict(list) for a in arms}
    rng = random.Random(seed)
    for r in range(rounds):
        order = list(arms)
        rng.shuffle(order)
        for a in order:
            eng, fac = arms[a]
            for it in items:
                rec = one(planner, it, eng, fac, mpl, bundle=bundle)
                rec["round"], rec["arm_order"] = r, order.index(a)
                obs[a][it["uid"]].append(rec)
        print(f"  round {r + 1}/{rounds} mp{mpl}{' e2e' if bundle else ''} done", file=sys.stderr, flush=True)
    return {a: dict(v) for a, v in obs.items()}


def analyze(obs: dict[str, dict[str, list[dict[str, Any]]]], hard: list[str]) -> dict[str, Any]:
    walls = {a: {u: [r["wall_ms"] for r in rs] for u, rs in obs[a].items()} for a in obs}
    hard = [u for u in hard if u in walls["v5_shipped"]]
    arms: dict[str, Any] = {}
    for a in obs:
        flat = [r for rs in obs[a].values() for r in rs]
        fw = [r["wall_ms"] for r in flat]
        e: dict[str, Any] = {
            "samples": len(fw), "mean_ms": round(statistics.mean(fw), 3), "p95_ms": round(C.p95(fw), 3),
            "total_cpu_ms": round(sum(r["cpu_ms"] for r in flat), 1), "total_wall_ms": round(sum(fw), 1),
            "throughput_requests_per_s": round(len(fw) / max(1e-9, sum(fw) / 1000.0), 3),
            "plan_slots_median_sum": int(sum(statistics.median([r["plans"] for r in rs]) for rs in obs[a].values())),
            "policy_disabled_reasons": dict(Counter(str(r["disabled"]) for r in flat)),
            "stop_reasons": dict(Counter(str(r["stop_reason"]) for r in flat)),
            "max_expanded_per_request": max(int(r["expanded"] or 0) for r in flat),
            "max_candidate_ops_per_request": max(int(r["cand_ops"] or 0) for r in flat),
            "max_wall_ms_per_request": round(max(fw), 3),
            "hard_cohort_post_p1_expanded_per_round": [sum(int(obs[a][u][k]["post_p1"] or 0) for u in hard) for k in range(len(next(iter(obs[a].values()))))],
        }
        if a != "v5_shipped":
            e["vs_v5_all"] = C.cluster_bootstrap(walls[a], walls["v5_shipped"])
            e["vs_v5_hard_cohort"] = C.cluster_bootstrap(walls[a], walls["v5_shipped"], ids=hard)
        if a not in ("v5_shipped", "frozen_cicesq_rc"):
            e["vs_frozen_rc_all"] = C.cluster_bootstrap(walls[a], walls["frozen_cicesq_rc"])
            e["vs_frozen_rc_hard_cohort"] = C.cluster_bootstrap(walls[a], walls["frozen_cicesq_rc"], ids=hard)
            fp = {u: [r["first_plan_ms"] for r in rs if r["first_plan_ms"] is not None] for u, rs in obs[a].items()}
            fpb = {u: [r["first_plan_ms"] for r in rs if r["first_plan_ms"] is not None] for u, rs in obs["frozen_cicesq_rc"].items()}
            e["first_plan_latency_vs_frozen_rc"] = C.cluster_bootstrap(fp, fpb)
        arms[a] = e
    # excess reduction (P75_46 / P75_47) and per-case regressions vs v5
    exr: dict[str, Any] = {}
    for key in ("P75_46_mg_cuboid", "P75_47_mg_rtri"):
        u = next((x for x in walls["v5_shipped"] if x.endswith(key)), None)
        if u is None:
            continue
        m = {a: statistics.mean(walls[a][u]) for a in walls}
        ex_rc, ex_c = m["frozen_cicesq_rc"] - m["v5_shipped"], m["stage_b_candidate"] - m["v5_shipped"]
        exr[key] = {"mean_ms": {a: round(v, 3) for a, v in m.items()}, "excess_rc_ms": round(ex_rc, 3), "excess_candidate_ms": round(ex_c, 3),
                    "excess_reduction": round(1.0 - ex_c / ex_rc, 4) if ex_rc > 0 else None, "target": 0.5,
                    "post_p1_expanded_mean": {a: round(statistics.mean([int(r["post_p1"] or 0) for r in obs[a][u]]), 2) for a in obs}}
    regs = []
    for u in walls["v5_shipped"]:
        mc, mv = statistics.mean(walls["stage_b_candidate"][u]), statistics.mean(walls["v5_shipped"][u])
        if mc > 1.25 * mv and mc - mv > 20.0:
            regs.append({"uid": u, "candidate_mean_ms": round(mc, 2), "v5_mean_ms": round(mv, 2), "ratio": round(mc / max(1e-6, mv), 3),
                         "candidate_plans": statistics.median([r["plans"] for r in obs["stage_b_candidate"][u]]),
                         "v5_plans": statistics.median([r["plans"] for r in obs["v5_shipped"][u]]),
                         "candidate_post_p1_expanded": statistics.median([int(r["post_p1"] or 0) for r in obs["stage_b_candidate"][u]])})
    rc_h = arms["frozen_cicesq_rc"]["hard_cohort_post_p1_expanded_per_round"]
    c_h = arms["stage_b_candidate"]["hard_cohort_post_p1_expanded_per_round"]
    return {"arms": arms, "hard_cohort_uids": hard, "p75_46_47_excess_reduction": exr,
            "candidate_regressions_vs_v5_gt_1_25x_and_20ms": sorted(regs, key=lambda d: -d["candidate_mean_ms"] + d["v5_mean_ms"]),
            "hard_cohort_reduction_reproduced_every_round": bool(rc_h) and all(c < r for c, r in zip(c_h, rc_h))}


# ── concurrency (processes) ──────────────────────────────────────────────────
_W: dict[str, Any] = {}


def _pool_init() -> None:
    wl185, wl24 = C.load_cicesq_workloads()
    _W["by_uid"] = {it["uid"]: it for it in wl185}
    _W["arms"] = make_arms()
    _W["planner"] = C.DynamicConstructionPlanner(mode="v2")


def _pool_task(t: tuple[str, str, int, bool, float | None]) -> dict[str, Any]:
    uid, arm, mpl, det, dl = t
    eng, fac = _W["arms"][arm]
    r = one(_W["planner"], _W["by_uid"][uid], eng, fac, mpl, deterministic=det, deadline=dl)
    r.update({"uid": uid, "arm": arm, "mp": mpl, "deterministic": det, "deadline": dl, "pid": os.getpid(), "mem": peak_mem_mib()})
    return r


def concurrency(serial_ref: dict[str, dict[str, Any]], simple: list[str], hard: list[str]) -> dict[str, Any]:
    ctx = mp.get_context("spawn")
    workloads = {"simple": simple, "hard": hard, "mixed": simple + hard}
    if SMOKE:
        simple, hard = simple[:3], hard[:2]
        workloads = {"mixed": simple + hard}
    out: dict[str, Any] = {}
    contamination, cancel_ok, cleanup_ok, worker_peaks = 0, True, True, []
    for w in (1, 2, 4):
        t0 = time.perf_counter()
        pool = ctx.Pool(processes=w, initializer=_pool_init)
        pool.map(_pool_task, [(simple[0], "stage_b_candidate", 1, True, None)] * w)  # warm every worker
        startup = time.perf_counter() - t0
        res_w: dict[str, Any] = {"pool_startup_s": round(startup, 3)}
        for wn, uids in workloads.items():
            for arm in ("frozen_cicesq_rc", "stage_b_candidate"):
                for mpl in (1, 3):
                    tasks = [(u, arm, mpl, False, None) for u in uids]
                    ts = time.perf_counter()
                    rs = pool.map(_pool_task, tasks, chunksize=1)
                    el = time.perf_counter() - ts
                    lat = [r["wall_ms"] for r in rs]
                    res_w[f"{wn}/{arm}/mp{mpl}"] = {"requests": len(rs), "elapsed_s": round(el, 3), "throughput_requests_per_s": round(len(rs) / max(1e-9, el), 3),
                                                     "mean_latency_ms": round(statistics.mean(lat), 3), "p95_latency_ms": round(C.p95(lat), 3),
                                                     "statuses": dict(Counter(r["status"] for r in rs)), "policy_disabled": dict(Counter(str(r["disabled"]) for r in rs))}
        if w == 4:
            # contamination + cancellation inside the busiest pool (deterministic guide timing, tiny-deadline requests interleaved)
            tasks = []
            for u in simple + hard:
                tasks += [(u, "stage_b_candidate", 3, True, 0.001), (u, "stage_b_candidate", 3, True, None)]
            rs = pool.map(_pool_task, tasks, chunksize=1)
            for r in rs:
                if r["deadline"] is not None:
                    cancel_ok &= r["status"] != "GOAL_VERIFIED"
                else:
                    ref = serial_ref[r["uid"]]
                    if (r["status"], r["plans"], r["footprints"]) != (ref["status"], ref["plans"], ref["footprints"]):
                        contamination += 1
            res_w["contamination_and_cancellation_requests"] = len(rs)
        peaks = pool.map(_pool_task, [(simple[0], "stage_b_candidate", 1, True, None)] * (w * 2))
        worker_peaks += [{"workers": w, **r["mem"]} for r in peaks]
        pool.close()
        pool.join()
        alive = mp.active_children()
        cleanup_ok &= len(alive) == 0
        res_w["workers_alive_after_join"] = len(alive)
        out[f"workers_{w}"] = res_w
        print(f"  concurrency workers={w} done", file=sys.stderr, flush=True)
    return {"executor": "multiprocessing.Pool(spawn)", "by_workers": out, "cross_request_contamination_count": contamination,
            "tiny_deadline_requests_failed_closed": cancel_ok, "worker_cleanup_verified": cleanup_ok, "worker_peak_memory": worker_peaks}


# ── full measurement ─────────────────────────────────────────────────────────
def measure(*, with_concurrency: bool = True, sampler: BgSampler | None = None) -> dict[str, Any]:
    proto = _proto()
    t_imp = subprocess.run([sys.executable, "-c", f"import sys,time;sys.path.insert(0,{str(C.BACKEND_DIR)!r});t=time.perf_counter();from app.simulation.construction import planner,policy;print((time.perf_counter()-t)*1000)"], capture_output=True, text=True, check=True)
    mem0 = peak_mem_mib()
    P._VERIFIED_POLICIES.clear()
    t0 = time.perf_counter()
    arms = make_arms()
    load_ms = (time.perf_counter() - t0) * 1000.0
    wl185, wl24 = C.load_cicesq_workloads()
    planner = C.DynamicConstructionPlanner(mode="v2")
    hard = list(proto["hard_continuation_cohort_uids"])
    rounds = int(proto["rounds"])
    full185 = list(wl185)
    if SMOKE:
        wl185 = wl185[:6] + [it for it in wl185 if it["uid"] in hard[:2]]
        wl24, rounds = wl24[:5], 1
        hard = hard[:2]
    for a, (eng, fac) in arms.items():  # warm-up
        for it in wl24[:3]:
            one(planner, it, eng, fac, 3)
    if sampler:
        sampler.start()
    t_lat = time.perf_counter()
    primary = {}
    raw_obs = {}
    for mpl in (1, 3):
        o = interleaved(planner, wl185, arms, mpl, seed=C.SEED + mpl, rounds=rounds)
        primary[f"max_plans_{mpl}"] = analyze(o, hard)
        raw_obs[f"primary_mp{mpl}"] = o
    e2e = {}
    for mpl in (1, 3):
        o = interleaved(planner, wl24, arms, mpl, seed=C.SEED + mpl + 1000, bundle=True, rounds=rounds)
        a24 = analyze(o, hard)
        e2e[f"max_plans_{mpl}"] = {"arms": {a: {k: v for k, v in e.items() if k in ("mean_ms", "p95_ms", "vs_v5_all", "vs_frozen_rc_all", "plan_slots_median_sum", "policy_disabled_reasons")} for a, e in a24["arms"].items()}}
        raw_obs[f"e2e_mp{mpl}"] = o
    lat_s = time.perf_counter() - t_lat
    host = sampler.stop() if sampler else None
    # E2E verification pass (candidate): uncached L0-L4 all plans + student projection validity
    from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle, project_student_facing_construction_bundle, validate_projected_student_bundle
    from app.simulation.construction.verifier import verify_full_proof_and_scene
    eng, fac = arms["stage_b_candidate"]
    chk = {"bundles_checked": 0, "bundles_valid": 0, "plans_replayed": 0, "plans_valid": 0}
    for it in wl24:
        g = fac(it["frame"], it["goal_specs"], 3)
        res = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=C.make_budget(eng, 3))
        if res.status == "GOAL_VERIFIED" and res.plans:
            bun = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
            sb = project_student_facing_construction_bundle(bun)
            toks = [str(v) for p in res.plans for v in (p.answers or {}).values() if v is not None]
            ok = validate_projected_student_bundle(sb, target_answers=list(dict.fromkeys(toks)), given_texts=[it["problem_text"]])
            chk["bundles_checked"] += 1
            chk["bundles_valid"] += int(bool(ok["valid"]))
            for i, pd in enumerate(bun["plans"]):
                chk["plans_replayed"] += 1
                chk["plans_valid"] += int(verify_full_proof_and_scene(res.plans[i].proof_graph, it["frame"].chart_metric, scene3d=pd["scene3d"], strict_node_replay=True, replay_cache=None).passed)
    # serial deterministic reference + partial-result preservation + cancellation recovery
    by_uid = {it["uid"]: it for it in full185}
    simple = [it["uid"] for it in wl24 if it["expected_positive"] and it["uid"] not in hard]
    serial_ref = {u: one(planner, by_uid[u], eng, fac, 3, deterministic=True) for u in simple + hard}
    partial = []
    for u in hard:
        ref = serial_ref[u]
        if ref["first_plan_ms"] is None:
            continue
        dl = 2.0 * float(ref["first_plan_ms"]) + 10.0
        r = one(planner, by_uid[u], eng, fac, 3, deterministic=True, deadline=dl)
        partial.append({"uid": u, "deadline_ms": round(dl, 2), "status": r["status"], "plans": r["plans"], "stop_reason": r["stop_reason"],
                        "first_plan_preserved": r["status"] == "GOAL_VERIFIED" and r["plans"] >= 1 and r["footprints"][:1] == ref["footprints"][:1]})
    u0 = simple[0]
    r_to = one(planner, by_uid[u0], eng, fac, 3, deterministic=True, deadline=0.001)
    r_rec = one(planner, by_uid[u0], eng, fac, 3, deterministic=True)
    cancel = {"tiny_deadline_status": r_to["status"], "tiny_deadline_stop_reason": r_to["stop_reason"], "failed_closed": r_to["status"] != "GOAL_VERIFIED",
              "recovered_identical_to_reference": (r_rec["status"], r_rec["plans"], r_rec["footprints"]) == (serial_ref[u0]["status"], serial_ref[u0]["plans"], serial_ref[u0]["footprints"])}
    conc = concurrency(serial_ref, simple, hard) if with_concurrency else None
    flat_all = [r for o in raw_obs.values() for a in o.values() for rs in a.values() for r in rs]
    bounded = all(int(r["expanded"] or 0) <= 250 and r["wall_ms"] <= 2 * 2500.0 for r in flat_all)
    return {
        "platform": sys.platform, "python": sys.version.split()[0], "cpu_count_visible": os.cpu_count(),
        "cgroup_limits": cgroup_limits() if sys.platform.startswith("linux") else None,
        "cold_import_ms": round(float(t_imp.stdout.strip().splitlines()[-1]), 3), "artifact_and_guide_load_ms": round(load_ms, 3),
        "memory": {"before_load": mem0, "end_of_run": peak_mem_mib()},
        "latency_section_wall_s": round(lat_s, 2), "host_background_cpu": host,
        "primary_185": primary, "e2e_24_complete_bundle": e2e, "e2e_verification_candidate": chk,
        "partial_result_preservation": {"cases": partial, "all_preserved": all(p["first_plan_preserved"] for p in partial) if partial else None},
        "cancellation_recovery": cancel, "concurrency": conc,
        "budget_bounds": {"all_requests_within_budget": bounded, "requests": len(flat_all),
                          "max_expanded": max(int(r["expanded"] or 0) for r in flat_all), "max_wall_ms": round(max(r["wall_ms"] for r in flat_all), 3),
                          "max_candidate_ops": max(int(r["cand_ops"] or 0) for r in flat_all)},
        "cpu_measurements_valid": all(r["cpu_ms"] >= 0 for r in flat_all) and sum(r["cpu_ms"] for r in flat_all) > 0,
        "raw_observations": {k: {a: {u: [{kk: r[kk] for kk in ("wall_ms", "cpu_ms", "plans", "expanded", "post_p1", "first_plan_ms", "stop_reason", "disabled", "round")} for r in rs] for u, rs in o[a].items()} for a in o} for k, o in raw_obs.items()},
    }


def _write(path: Path, doc: Any) -> None:
    C.write_json(path, doc)


def run_linux() -> int:
    rel = "/work/" + Path(__file__).resolve().relative_to(C.REPO_ROOT).as_posix()
    cmd = ["docker", "run", "--rm", "--cpus=4", "--memory=4g", "--network=none", "-e", "ALLOW_LIVE_AI=0", "-e", "ALGOSIM_DISABLE_DOTENV=1",
           "-e", "GEMINI_API_KEY=", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONUTF8=1", "-v", f"{C.REPO_ROOT}:/work:ro",
           "axo-backend-c166:base", "python3", rel, "--worker"]
    t0 = time.perf_counter()
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (RAW / "runtime_linux_4c4g_stderr.log").write_text("\n".join(ln for ln in cp.stderr.splitlines() if not any(t in ln for t in C.FORBIDDEN_PATH_TOKENS)) + "\n", encoding="utf-8")
    if cp.returncode != 0:
        raise RuntimeError(f"docker worker failed rc={cp.returncode}: {cp.stderr[-3000:]}")
    doc = json.loads(cp.stdout.strip().splitlines()[-1])
    doc["launcher"] = {"image": "axo-backend-c166:base", "flags": ["--cpus=4", "--memory=4g", "--network=none", "ro mount"], "elapsed_s": round(time.perf_counter() - t0, 1),
                       "generated_at_utc": datetime.now(timezone.utc).isoformat()}
    _write(RAW / "runtime_linux_4c4g.json", doc)
    a3 = doc["primary_185"]["max_plans_3"]["arms"]["stage_b_candidate"]
    print(f"LINUX done | mp3 cand vs v5 p95 CI {a3['vs_v5_all']['p95_paired_ci_95']} hard {a3['vs_v5_hard_cohort']['p95_paired_ci_95']}", flush=True)
    return 0


def run_windows() -> int:
    proto = _proto()["thresholds"]["windows"]
    attempts, final = [], None
    for k in range(int(proto["max_windows"])):
        pre = BgSampler().start()
        time.sleep(float(proto["precheck_s"]))
        pre_s = pre.stop()
        att: dict[str, Any] = {"window": k + 1, "precheck": pre_s, "started_at_utc": datetime.now(timezone.utc).isoformat()}
        if pre_s["mean_background_cpu_pct"] is None or pre_s["mean_background_cpu_pct"] > proto["mean_background_cpu_pct_max"]:
            att["status"] = "SKIPPED_BUSY_HOST_AT_PRECHECK"
            attempts.append(att)
            print(f"  window {k + 1}: busy host at pre-check ({pre_s['mean_background_cpu_pct']}%)", flush=True)
            if k + 1 < int(proto["max_windows"]):
                time.sleep(float(proto["wait_between_windows_s"]))
            continue
        doc = measure(with_concurrency=False, sampler=BgSampler())
        bg = (doc["host_background_cpu"] or {}).get("mean_background_cpu_pct")
        att["status"] = "QUALIFYING" if bg is not None and bg <= proto["mean_background_cpu_pct_max"] else "INVALID_BUSY_DURING_MEASUREMENT"
        att["measured_background_cpu"] = doc["host_background_cpu"]
        attempts.append(att)
        final = doc
        print(f"  window {k + 1}: {att['status']} (bg={bg}%)", flush=True)
        if att["status"] == "QUALIFYING":
            break
        if k + 1 < int(proto["max_windows"]):
            time.sleep(float(proto["wait_between_windows_s"]))
    qualifying = bool(attempts) and attempts[-1]["status"] == "QUALIFYING"
    if final is None:  # never idle enough to start: one observational (non-qualifying) measurement
        final = measure(with_concurrency=False, sampler=BgSampler())
        attempts.append({"window": "observational", "status": "OBSERVATIONAL_NON_QUALIFYING", "measured_background_cpu": final["host_background_cpu"]})
    # Windows concurrency/resource section (not CPU-qualified: child CPU appears as host background)
    wl185, wl24 = C.load_cicesq_workloads()
    arms = make_arms()
    planner = C.DynamicConstructionPlanner(mode="v2")
    hard = list(_proto()["hard_continuation_cohort_uids"])
    by_uid = {it["uid"]: it for it in wl185}
    simple = [it["uid"] for it in wl24 if it["expected_positive"] and it["uid"] not in hard]
    eng, fac = arms["stage_b_candidate"]
    serial_ref = {u: one(planner, by_uid[u], eng, fac, 3, deterministic=True) for u in simple + hard}
    final["concurrency"] = concurrency(serial_ref, simple, hard)
    final["windows_windows"] = attempts
    final["windows_qualifying_window"] = qualifying
    final["generated_at_utc"] = datetime.now(timezone.utc).isoformat()
    _write(RAW / "runtime_windows.json", final)
    print(f"WINDOWS done | qualifying={qualifying}", flush=True)
    return 0


def _ci_hi(d: dict[str, Any] | None) -> float | None:
    return ((d or {}).get("p95_paired_ci_95") or [None, None])[1]


def merge() -> int:
    lin = json.loads((RAW / "runtime_linux_4c4g.json").read_text(encoding="utf-8"))
    win = json.loads((RAW / "runtime_windows.json").read_text(encoding="utf-8"))
    th = _proto()["thresholds"]

    def platform_view(doc: dict[str, Any]) -> dict[str, Any]:
        p = doc["primary_185"]
        c1, c3 = p["max_plans_1"]["arms"]["stage_b_candidate"], p["max_plans_3"]["arms"]["stage_b_candidate"]
        return {
            "mp1_all_p95_ci_upper_vs_v5": _ci_hi(c1["vs_v5_all"]), "mp3_all_p95_ci_upper_vs_v5": _ci_hi(c3["vs_v5_all"]),
            "hard_cohort_mp3_p95_ci_upper_vs_v5": _ci_hi(c3["vs_v5_hard_cohort"]),
            "frozen_rc_mp1_all_p95_ci_upper_vs_v5": _ci_hi(p["max_plans_1"]["arms"]["frozen_cicesq_rc"]["vs_v5_all"]),
            "frozen_rc_mp3_all_p95_ci_upper_vs_v5": _ci_hi(p["max_plans_3"]["arms"]["frozen_cicesq_rc"]["vs_v5_all"]),
            "candidate_vs_frozen_rc_mp3_all": c3.get("vs_frozen_rc_all"), "candidate_vs_frozen_rc_mp3_hard": c3.get("vs_frozen_rc_hard_cohort"),
            "first_plan_latency_vs_frozen_rc_mp3": c3.get("first_plan_latency_vs_frozen_rc"),
            "p75_46_47_excess_reduction_mp3": p["max_plans_3"]["p75_46_47_excess_reduction"],
            "remaining_regressions": p["max_plans_3"]["candidate_regressions_vs_v5_gt_1_25x_and_20ms"],
            "hard_cohort_reduction_reproduced_every_round": p["max_plans_3"]["hard_cohort_reduction_reproduced_every_round"],
            "complete_bundle_e2e24_mp3": doc["e2e_24_complete_bundle"]["max_plans_3"]["arms"],
        }

    lv, wv = platform_view(lin), platform_view(win)
    cg = lin.get("cgroup_limits") or {}
    lmem = (lin.get("memory") or {}).get("end_of_run") or {}
    peaks = [m.get("peak_rss_mib") for m in ((lin.get("concurrency") or {}).get("worker_peak_memory") or [])] + [lmem.get("peak_rss_mib")]
    mem_valid = all(isinstance(x, (int, float)) and 10.0 <= x <= 4096.0 for x in peaks if x is not None) and lmem.get("peak_rss_mib") is not None
    lc, wc = lin.get("concurrency") or {}, win.get("concurrency") or {}
    linux_view = {"platform": lin["platform"], "cpus": int(round(cg.get("cpus", 0))) if cg.get("cpus") else None,
                  "memory_gib": int(round(cg.get("memory_gib", 0))) if cg.get("memory_gib") else None, **lv}
    lin_pass = (linux_view["mp1_all_p95_ci_upper_vs_v5"] or 9) <= th["linux_4c4g"]["mp1_all_p95_ci_upper_vs_v5"] and (linux_view["mp3_all_p95_ci_upper_vs_v5"] or 9) <= th["linux_4c4g"]["mp3_all_p95_ci_upper_vs_v5"] \
        and (linux_view["hard_cohort_mp3_p95_ci_upper_vs_v5"] or 9) <= th["linux_4c4g"]["hard_cohort_mp3_p95_ci_upper_vs_v5"]
    bgw = ((win.get("host_background_cpu") or {}).get("mean_background_cpu_pct"))
    win_view = {"measured": True, "qualifying_idle_window": bool(win.get("windows_windows_qualifying") or win.get("windows_qualifying_window")),
                "mean_background_cpu_pct": bgw, "windows": win.get("windows_windows"), **wv}
    win_pass = win_view["qualifying_idle_window"] and (wv["mp1_all_p95_ci_upper_vs_v5"] or 9) <= th["windows"]["mp1_all_p95_ci_upper_vs_v5"] and (wv["mp3_all_p95_ci_upper_vs_v5"] or 9) <= th["windows"]["mp3_all_p95_ci_upper_vs_v5"]
    hist = json.loads((C.CICESQ_DIR / "FINAL_MATCHED_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
    hw = hist.get("win32_qualification") or {}
    doc = {
        "schema_version": "sbrc-matched-windows-linux-runtime-qualification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol_sha256": C.sha256_file(PROTO_PATH), "lock_sha256": C.sha256_file(LOCK_PATH),
        "measurement_boundary": "planner search wall (CICESQ Docker/M4 boundary) for the 185 workload; complete student bundle for E2E-24",
        "windows": {**win_view, "statistical_pass": win_pass,
                    "verdict": "WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED" if win_pass else ("WINDOWS_IDLE_HOST_QUALIFICATION_PENDING" if not win_view["qualifying_idle_window"] else "WINDOWS_RUNTIME_NON_INFERIORITY_NOT_MET")},
        "linux_4c4g": {**linux_view, "statistical_pass": lin_pass, "memory": lin.get("memory"),
                       "verdict": "LINUX_4C4G_QUALIFIED" if lin_pass else "LINUX_4C4G_NOT_QUALIFIED"},
        "resources": {
            "cpu_measurements_valid": bool(lin.get("cpu_measurements_valid")) and bool(win.get("cpu_measurements_valid")),
            "memory_measurements_valid": mem_valid,
            "all_requests_within_budget": bool((lin.get("budget_bounds") or {}).get("all_requests_within_budget")) and bool((win.get("budget_bounds") or {}).get("all_requests_within_budget")),
            "budget_bounds": {"linux": lin.get("budget_bounds"), "windows": win.get("budget_bounds")},
            "cancellation_recovered": all(bool((d.get("cancellation_recovery") or {}).get(k)) for d in (lin, win) for k in ("failed_closed", "recovered_identical_to_reference"))
            and bool(lc.get("tiny_deadline_requests_failed_closed")) and bool(wc.get("tiny_deadline_requests_failed_closed")),
            "worker_cleanup_verified": bool(lc.get("worker_cleanup_verified")) and bool(wc.get("worker_cleanup_verified")),
            "cross_request_contamination_count": int(lc.get("cross_request_contamination_count", 1)) + int(wc.get("cross_request_contamination_count", 1)),
            "partial_result_preservation": {"linux": lin.get("partial_result_preservation"), "windows": win.get("partial_result_preservation")},
            "linux_concurrency": lc, "windows_concurrency": wc,
            "cold_import_ms": {"linux": lin.get("cold_import_ms"), "windows": win.get("cold_import_ms")},
            "artifact_and_guide_load_ms": {"linux": lin.get("artifact_and_guide_load_ms"), "windows": win.get("artifact_and_guide_load_ms")},
            "e2e_verification_candidate": {"linux": lin.get("e2e_verification_candidate"), "windows": win.get("e2e_verification_candidate")},
        },
        "per_arm_summaries": {"linux": {k: {a: {kk: vv for kk, vv in e.items() if kk not in ("hard_cohort_post_p1_expanded_per_round",)} for a, e in v["arms"].items()} for k, v in lin["primary_185"].items()},
                              "windows": {k: {a: {kk: vv for kk, vv in e.items() if kk not in ("hard_cohort_post_p1_expanded_per_round",)} for a, e in v["arms"].items()} for k, v in win["primary_185"].items()}},
        "hard_cohort_post_p1_expanded_per_round": {pl: {mpk: {a: d["primary_185"][mpk]["arms"][a]["hard_cohort_post_p1_expanded_per_round"] for a in ARM_IDS} for mpk in d["primary_185"]} for pl, d in (("linux", lin), ("windows", win))},
        "historical_cicesq_m4_reported_unchanged": {"source": "construction-intelligence-consolidation-educational-simulation-qualification/FINAL_MATCHED_RUNTIME_QUALIFICATION.json",
                                                    "win32_qualification_verdict": hw.get("win32_qualification_verdict"),
                                                    "docker_qualification_verdict": (hist.get("docker_linux_4c4g_qualification") or {}).get("docker_qualification_verdict"),
                                                    "overall": hist.get("overall_runtime_qualification_verdict"), "never_re_marked_by_sbrc": True},
        "raw_files": ["raw/runtime_linux_4c4g.json", "raw/runtime_windows.json"],
    }
    _write(OUT, doc)
    print(f"MERGED | windows={doc['windows']['verdict']} linux={doc['linux_4c4g']['verdict']}", flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("--worker", "--linux", "--windows", "--merge"):
        g.add_argument(f, action="store_true")
    a = ap.parse_args()
    if a.worker:
        doc = measure(with_concurrency=True)
        C.assert_zero_paths(doc, "linux worker")
        print(json.dumps(doc, ensure_ascii=False))
        return 0
    if a.linux:
        return run_linux()
    if a.windows:
        return run_windows()
    return merge()


if __name__ == "__main__":
    raise SystemExit(main())
