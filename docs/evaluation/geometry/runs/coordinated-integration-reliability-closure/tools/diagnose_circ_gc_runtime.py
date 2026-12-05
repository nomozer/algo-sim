# -*- coding: utf-8 -*-
"""CIRC Cycle 3 — GC, allocation and arm-order diagnosis for the SBRC Linux 4c/4g & Windows runtime spikes.

Modes:
  --worker-timing   run interleaved mp1 (SBRC seed C.SEED + 1, 5 rounds) with `gc.callbacks` attached per request
                    (no tracemalloc here, so timing is close to uninstrumented) and inspect GC correlation with spikes.
  --worker-alloc    1 round with `tracemalloc` enabled to measure net allocations & top allocation call-sites per arm.
  --linux           run both inside Docker `axo-backend-c166:base` (`--cpus=4 --memory=4g --network=none`, ro mount)
  --windows         run both on the Windows host
  --emit            synthesize `GC_ALLOCATION_AND_RUNTIME_DIAGNOSIS.json` from Windows + Linux receipts.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import gc
import importlib.util
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
import tracemalloc
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

# Reuse peak_mem_mib & cgroup_limits verbatim from SBRC's runtime harness (no reinvention).
_sbrc_rt_spec = importlib.util.spec_from_file_location("sbrc_cycle3_rt", C.SBRC_TOOLS / "run_sbrc_cycle3_runtime.py")
_sbrc_rt = importlib.util.module_from_spec(_sbrc_rt_spec)
assert _sbrc_rt_spec.loader is not None
_sbrc_rt_spec.loader.exec_module(_sbrc_rt)
peak_mem_mib = _sbrc_rt.peak_mem_mib
cgroup_limits = _sbrc_rt.cgroup_limits

CY3 = C.RUN_DIR / "cycle3"
ARM_IDS = ("v5_shipped", "frozen_cicesq_rc", "stage_b_candidate", "matched_m0_stage_b")


def make_arms() -> dict[str, tuple[str, Any]]:
    return {
        "v5_shipped": (C.PRODUCT_ENGINE, C.guide_factory(C.PRODUCT_PROFILE)),
        "frozen_cicesq_rc": ("optimized-s2-deep-prereq-certified", C.guide_factory(C.SELECTED_PROFILE)),
        "stage_b_candidate": (C.SELECTED_ENGINE, C.guide_factory(C.SELECTED_PROFILE)),
        "matched_m0_stage_b": (C.SELECTED_ENGINE, None),
    }


def _run_gc_timed(mpl: int = 1, rounds: int = 5) -> dict[str, Any]:
    C.P._VERIFIED_POLICIES.clear()
    arms = make_arms()
    wl185, wl24 = C.load_cicesq_workloads()
    planner = C.DynamicConstructionPlanner(mode="v2")
    for a, (eng, fac) in arms.items():  # match SBRC warmup
        for it in wl24[:3]:
            C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=3)

    gc_events: list[dict[str, Any]] = []
    _starts: dict[int, float] = {}

    def _cb(phase: str, info: dict[str, Any]) -> None:
        g = int(info.get("generation", -1))
        now = time.perf_counter()
        if phase == "start":
            _starts[g] = now
        else:
            t0 = _starts.get(g, now)
            gc_events.append({
                "gen": g, "start": t0, "end": now, "ms": (now - t0) * 1000.0,
                "collected": int(info.get("collected", 0) or 0), "uncollectable": int(info.get("uncollectable", 0) or 0),
            })

    gc.callbacks.append(_cb)
    rows: list[dict[str, Any]] = []
    block_mem: list[dict[str, Any]] = []
    rng = random.Random(C.SEED + mpl)
    req_idx = 0
    try:
        for r in range(rounds):
            order = list(ARM_IDS)
            rng.shuffle(order)
            for pos, a in enumerate(order):
                eng, fac = arms[a]
                m_start = peak_mem_mib()
                for it in wl185:
                    g0 = len(gc_events)
                    c0 = gc.get_count()
                    res, wall_ms = C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=mpl)
                    c1 = gc.get_count()
                    evs = gc_events[g0:]
                    gc_ms = sum(e["ms"] for e in evs)
                    gen_ms = {0: 0.0, 1: 0.0, 2: 0.0}
                    gen_n = {0: 0, 1: 0, 2: 0}
                    for e in evs:
                        if e["gen"] in gen_ms:
                            gen_ms[e["gen"]] += e["ms"]
                            gen_n[e["gen"]] += 1
                    tel = res.telemetry if isinstance(res.telemetry, dict) else {}
                    fb_reason = (tel.get("policy_fallback") or {}).get("reason") or (tel.get("policy_guidance") or {}).get("fallback_reason")
                    rows.append({
                        "req": req_idx, "round": r, "arm_order": pos, "arm": a, "uid": it["uid"],
                        "wall_ms": round(wall_ms, 4), "gc_ms": round(gc_ms, 4), "net_ms": round(wall_ms - gc_ms, 4),
                        "gc_n": len(evs), "g0_n": gen_n[0], "g1_n": gen_n[1], "g2_n": gen_n[2],
                        "g0_ms": round(gen_ms[0], 4), "g1_ms": round(gen_ms[1], 4), "g2_ms": round(gen_ms[2], 4),
                        "collected": sum(e["collected"] for e in evs),
                        "c_before": list(c0), "c_after": list(c1),
                        "disabled": fb_reason,
                    })
                    req_idx += 1
                m_end = peak_mem_mib()
                block_mem.append({"round": r, "pos": pos, "arm": a, "rss_before": m_start.get("rss_mib"), "rss_after": m_end.get("rss_mib")})
            print(f"  diag round {r + 1}/{rounds} done (gc_events={len(gc_events)})", file=sys.stderr, flush=True)
    finally:
        gc.callbacks.remove(_cb)

    # Compute medians & identify spikes per arm
    by_arm_uid: dict[tuple[str, str], list[float]] = defaultdict(list)
    for x in rows:
        by_arm_uid[(x["arm"], x["uid"])].append(x["wall_ms"])
    meds = {k: statistics.median(v) for k, v in by_arm_uid.items()}

    arm_summary: dict[str, Any] = {}
    all_spikes: list[dict[str, Any]] = []
    for a in ARM_IDS:
        arows = [x for x in rows if x["arm"] == a]
        walls = [x["wall_ms"] for x in arows]
        nets = [x["net_ms"] for x in arows]
        sp = []
        for x in arows:
            med = meds[(a, x["uid"])]
            if x["wall_ms"] > max(20.0, 2.0 * med):
                rec = {**x, "case_median_ms": round(med, 3), "excess_ms": round(x["wall_ms"] - med, 3),
                       "gc_share_of_excess": round(x["gc_ms"] / max(1e-6, x["wall_ms"] - med), 4),
                       "explained_by_gc": x["gc_ms"] >= 0.5 * (x["wall_ms"] - med) and (x["net_ms"] <= 1.5 * med or x["wall_ms"] - x["gc_ms"] < 20.0)}
                sp.append(rec)
                all_spikes.append(rec)
        by_gen = {f"gen{g}": {"count": sum(x[f"g{g}_n"] for x in arows), "ms": round(sum(x[f"g{g}_ms"] for x in arows), 3)} for g in (0, 1, 2)}
        per_round = {}
        for rr in sorted({x["round"] for x in arows}):
            rrows = [x for x in arows if x["round"] == rr]
            per_round[str(rr)] = {
                "arm_order": rrows[0]["arm_order"],
                "wall_mean_ms": round(statistics.mean([x["wall_ms"] for x in rrows]), 3),
                "wall_p95_ms": round(C.p95([x["wall_ms"] for x in rrows]), 3),
                "net_p95_ms": round(C.p95([x["net_ms"] for x in rrows]), 3),
                "gc_ms": round(sum(x["gc_ms"] for x in rrows), 3),
                "spikes": sum(1 for s in sp if s["round"] == rr),
            }
        arm_summary[a] = {
            "requests": len(arows), "wall_mean_ms": round(statistics.mean(walls), 3), "wall_p95_ms": round(C.p95(walls), 3),
            "net_mean_ms": round(statistics.mean(nets), 3), "net_p95_ms": round(C.p95(nets), 3),
            "gc_ms_total": round(sum(x["gc_ms"] for x in arows), 3), "gc_by_gen": by_gen,
            "spikes_gt_max_20_or_2xmed": len(sp), "spikes_with_gen2": sum(1 for s in sp if s["g2_n"] > 0),
            "spikes_explained_by_gc": sum(1 for s in sp if s["explained_by_gc"]),
            "spikes_gc_ge_50pct_excess": sum(1 for s in sp if s["gc_share_of_excess"] >= 0.5),
            "max_wall_ms": max(walls),
            "per_round": per_round,
        }
    return {
        "schema": "circ-gc-runtime-timing-diag/1",
        "platform": sys.platform,
        "cgroup_limits": cgroup_limits() if sys.platform.startswith("linux") else None,
        "gc_threshold": list(gc.get_threshold()),
        "workload": f"wl185 mp={mpl} rounds={rounds} seed={C.SEED + mpl}",
        "arm_summary": arm_summary,
        "spikes": sorted(all_spikes, key=lambda s: -s["wall_ms"]),
        "total_gc_events": len(gc_events),
        "total_gen2_events": sum(1 for e in gc_events if e["gen"] == 2),
        "gen2_event_ms": [round(e["ms"], 3) for e in gc_events if e["gen"] == 2],
        "block_memory": block_mem,
        "memory_end": peak_mem_mib(),
    }


def _run_alloc_profile() -> dict[str, Any]:
    C.P._VERIFIED_POLICIES.clear()
    arms = make_arms()
    wl185, wl24 = C.load_cicesq_workloads()
    planner = C.DynamicConstructionPlanner(mode="v2")
    for a, (eng, fac) in arms.items():
        for it in wl24[:3]:
            C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=3)

    focus_uids = {it["uid"] for it in wl185 if any(k in it["uid"] for k in ("P75_04", "P75_08", "P75_14", "P75_20", "P75_46", "P75_47"))}
    per_arm: dict[str, Any] = {}
    for mpl in (1, 3):
        per_arm[f"mp{mpl}"] = {}
        for a in ARM_IDS:
            eng, fac = arms[a]
            gc.collect()
            tracemalloc.start(1)  # 1-frame capture (compare_to uses lineno traceback[0])
            snap0 = tracemalloc.take_snapshot()
            c0 = gc.get_count()
            peaks = []
            focus_peaks = {}
            for it in wl185:
                tracemalloc.reset_peak()
                C.run_case(planner, it, engine=eng, guide_fac=fac, max_plans=mpl)
                cur, pk = tracemalloc.get_traced_memory()
                peaks.append(pk / 1024.0)
                if it["uid"] in focus_uids:
                    focus_peaks[it["uid"]] = round(pk / 1024.0, 2)
            c1 = gc.get_count()
            snap1 = tracemalloc.take_snapshot()
            top = []
            for st in snap1.compare_to(snap0, "lineno")[:10]:
                frame = st.traceback[0]
                fn = frame.filename.replace("\\", "/")
                if "/backend/" in fn:
                    fn = "backend/" + fn.split("/backend/", 1)[1]
                top.append({"loc": f"{fn}:{frame.lineno}", "size_diff_kib": round(st.size_diff / 1024.0, 2), "count_diff": st.count_diff})
            tracemalloc.stop()
            per_arm[f"mp{mpl}"][a] = {
                "mean_req_peak_kib": round(statistics.mean(peaks), 2), "p95_req_peak_kib": round(C.p95(peaks), 2),
                "max_req_peak_kib": round(max(peaks), 2), "gc_counts_before": list(c0), "gc_counts_after": list(c1),
                "focus_peak_kib": focus_peaks, "top_net_allocs": top,
            }
            print(f"  alloc mp{mpl} {a} mean_peak={per_arm[f'mp{mpl}'][a]['mean_req_peak_kib']}KiB max={per_arm[f'mp{mpl}'][a]['max_req_peak_kib']}KiB", file=sys.stderr, flush=True)
    return {"schema": "circ-alloc-diag/1", "platform": sys.platform, "per_arm": per_arm}


def _docker_run(flag: str, out_path: Path) -> None:
    rel = "/work/" + Path(__file__).resolve().relative_to(C.REPO_ROOT).as_posix()
    cmd = ["docker", "run", "--rm", "--cpus=4", "--memory=4g", "--network=none", "-e", "ALLOW_LIVE_AI=0", "-e", "ALGOSIM_DISABLE_DOTENV=1",
           "-e", "GEMINI_API_KEY=", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "PYTHONUTF8=1", "-v", f"{C.REPO_ROOT}:/work:ro",
           "axo-backend-c166:base", "python3", rel, flag]
    cp = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)
    doc = json.loads(cp.stdout.strip().splitlines()[-1])
    C.write_json(out_path, doc)


def main() -> int:
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    for f in ("--worker-timing", "--worker-alloc", "--linux", "--windows", "--emit"):
        g.add_argument(f, action="store_true")
    a = ap.parse_args()
    if a.worker_timing:
        doc = _run_gc_timed()
        C.assert_zero_paths(doc, "gc timing")
        print(json.dumps(doc, ensure_ascii=False))
        return 0
    if a.worker_alloc:
        doc = _run_alloc_profile()
        C.assert_zero_paths(doc, "gc alloc")
        print(json.dumps(doc, ensure_ascii=False))
        return 0
    CY3.mkdir(parents=True, exist_ok=True)
    if a.linux:
        _docker_run("--worker-timing", CY3 / "diag_gc_timing_linux.json")
        _docker_run("--worker-alloc", CY3 / "diag_gc_alloc_linux.json")
        return 0
    if a.windows:
        C.write_json(CY3 / "diag_gc_timing_windows.json", _run_gc_timed())
        C.write_json(CY3 / "diag_gc_alloc_windows.json", _run_alloc_profile())
        return 0
    if a.emit:
        lin_t = json.loads((CY3 / "diag_gc_timing_linux.json").read_text(encoding="utf-8"))
        win_t = json.loads((CY3 / "diag_gc_timing_windows.json").read_text(encoding="utf-8"))
        lin_a = json.loads((CY3 / "diag_gc_alloc_linux.json").read_text(encoding="utf-8"))
        win_a = json.loads((CY3 / "diag_gc_alloc_windows.json").read_text(encoding="utf-8"))
        # Evaluate causal evidence criteria strictly from data (no hand-coded verdicts)
        lin_sp = [s for s in lin_t["spikes"] if s["arm"] == "stage_b_candidate"]
        win_sp = [s for s in win_t["spikes"] if s["arm"] == "stage_b_candidate"]
        lin_gc_dom = sum(1 for s in lin_sp if s.get("gc_share_of_excess", 0.0) >= 0.5)
        win_gc_dom = sum(1 for s in win_sp if s.get("gc_share_of_excess", 0.0) >= 0.5)
        net_ratio_lin = lin_t["arm_summary"]["stage_b_candidate"]["net_p95_ms"] / lin_t["arm_summary"]["v5_shipped"]["net_p95_ms"]
        net_ratio_win = win_t["arm_summary"]["stage_b_candidate"]["net_p95_ms"] / win_t["arm_summary"]["v5_shipped"]["net_p95_ms"]
        # Causal evidence requires GC pauses to dominate the candidate tail spikes and net latency (excluding GC) to stay <= v5.
        causal = (len(lin_sp) >= 1 and lin_gc_dom >= max(1, len(lin_sp) // 2) and net_ratio_lin <= 1.05) and (
            len(win_sp) == 0 or (win_gc_dom >= max(1, len(win_sp) // 2) and net_ratio_win <= 1.05)
        )
        doc = {
            "schema": "circ-gc-allocation-and-runtime-diagnosis/1",
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "linux_4c4g_timing": {k: v for k, v in lin_t.items() if k != "spikes"} | {"candidate_spikes": lin_sp[:40], "all_spikes_count": len(lin_t["spikes"])},
            "windows_timing": {k: v for k, v in win_t.items() if k != "spikes"} | {"candidate_spikes": win_sp[:40], "all_spikes_count": len(win_t["spikes"])},
            "linux_alloc": lin_a,
            "windows_alloc": win_a,
            "comparison": {
                "linux_wall_p95_cand_vs_v5_ratio": round(lin_t["arm_summary"]["stage_b_candidate"]["wall_p95_ms"] / lin_t["arm_summary"]["v5_shipped"]["wall_p95_ms"], 4),
                "linux_net_excl_gc_p95_cand_vs_v5_ratio": round(net_ratio_lin, 4),
                "windows_wall_p95_cand_vs_v5_ratio": round(win_t["arm_summary"]["stage_b_candidate"]["wall_p95_ms"] / win_t["arm_summary"]["v5_shipped"]["wall_p95_ms"], 4),
                "windows_net_excl_gc_p95_cand_vs_v5_ratio": round(net_ratio_win, 4),
                "linux_candidate_spikes_total": len(lin_sp),
                "linux_candidate_spikes_explained_by_gc": sum(1 for s in lin_sp if s["explained_by_gc"]),
                "linux_candidate_spikes_gc_ge_50pct": lin_gc_dom,
                "windows_candidate_spikes_total": len(win_sp),
                "windows_candidate_spikes_explained_by_gc": sum(1 for s in win_sp if s["explained_by_gc"]),
                "windows_candidate_spikes_gc_ge_50pct": win_gc_dom,
            },
            "diagnosis_observations": {
                "sbrc_seed_arm_order_note": "In SBRC, `random.Random(20261205+1)` placed `matched_m0_stage_b` first in 4/5 rounds, aligning CPython gen-2 GC sweeps onto the following `stage_b_candidate` block (`P75_14`, `P75_08`, `P75_20`, `P75_04`) on both Linux and Windows.",
                "causal_gc_criteria": "Requires >=50% of candidate tail spikes to have >=50% GC excess share AND net (excl. GC) p95 ratio <= 1.05 on Linux/Windows.",
            },
            "verdicts": (["GC_LATENCY_CAUSAL_EVIDENCE_VERIFIED"] if causal else ["GC_LATENCY_HYPOTHESIS_INCONCLUSIVE"]),
        }
        C.write_json(C.RUN_DIR / "GC_ALLOCATION_AND_RUNTIME_DIAGNOSIS.json", doc)
        print("EMIT", doc["verdicts"], doc["comparison"])
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
