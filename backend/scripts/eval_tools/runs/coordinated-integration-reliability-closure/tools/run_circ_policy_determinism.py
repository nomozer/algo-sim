# -*- coding: utf-8 -*-
"""CIRC Cycle 2 — Model 2 operational determinism: instrument every PolicyGuide call and measure POLICY_TIMEOUT.

The harness wraps `PolicyGuide.offsets_for_candidates` / `offsets` at class level (tool-side instrumentation only;
product code untouched) and records, per policy call: wall ms (perf_counter), CPU ms (process_time), candidate count,
feature/inference ms deltas, GC collections (gc.callbacks) overlapping the call and whether the call tripped
POLICY_TIMEOUT. Per case it records the search outcome (status, plans, first-plan expansions, footprints, method
signatures, disabled_reason).

Modes (guide timing):
  det        max_call_ms = 60000 (deterministic reference used by SBRC historical correctness)
  wall50     product PolicyGuide default (max_call_ms = 50 ms wall clock) — the frozen SBRC selected configuration
  work       opt-in deterministic work limit only   (requires PolicyGuide.timeout_mode support)
  wall_work  opt-in deterministic work limit + wall-clock ceiling
Output: cycle2/<label>__<mode>.json
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402

from app.simulation.construction.planner import _plan_footprint  # noqa: E402
from app.simulation.construction.presentation_adapter import canonical_method_signature_v2  # noqa: E402

AP = argparse.ArgumentParser()
AP.add_argument("--mode", required=True, choices=("det", "wall50", "work", "wall_work"))
AP.add_argument("--label", required=True)
AP.add_argument("--pools", default="dev", choices=("dev", "all"))
AP.add_argument("--work-limit", type=int, default=None)
AP.add_argument("--wall-ceiling-ms", type=float, default=None)
AP.add_argument("--profile", default=C.SELECTED_PROFILE)
AP.add_argument("--engine", default=C.SELECTED_ENGINE)
ARGS = AP.parse_args()

P = C.P
GC_EVENTS: list[tuple[float, float, int]] = []
_gc_t0: dict[int, float] = {}


def _gc_cb(phase: str, info: dict[str, Any]) -> None:
    g = int(info.get("generation", -1))
    if phase == "start":
        _gc_t0[g] = time.perf_counter()
    else:
        t1 = time.perf_counter()
        GC_EVENTS.append((_gc_t0.get(g, t1), t1, g))


gc.callbacks.append(_gc_cb)
CALLS: list[dict[str, Any]] = []


def _wrap(name: str, cand_pos: int) -> None:
    orig = getattr(P.PolicyGuide, name)

    def wrapped(self: Any, *a: Any, **kw: Any) -> Any:
        cands = a[cand_pos] if len(a) > cand_pos else (kw.get("cands") if name == "offsets_for_candidates" else kw.get("feats"))
        before = self.disabled_reason
        f0, i0 = self.feature_ms_total, self.inference_ms_total + self.fused_extract_and_score_ms_total
        ng0 = len(GC_EVENTS)
        w0, c0 = time.perf_counter(), time.process_time()
        out = orig(self, *a, **kw)
        w1, c1 = time.perf_counter(), time.process_time()
        gcs = [e for e in GC_EVENTS[ng0:] if e[0] >= w0 and e[1] <= w1]
        if before is None:
            CALLS.append({
                "fn": name, "n_cands": len(cands or ()), "n_objs": (len(getattr(a[0], "objects", {}) or {}) if (name == "offsets_for_candidates" and a) else None),
                "wall_ms": round((w1 - w0) * 1000.0, 4), "cpu_ms": round((c1 - c0) * 1000.0, 4),
                "feature_ms": round(self.feature_ms_total - f0, 4), "infer_ms": round(self.inference_ms_total + self.fused_extract_and_score_ms_total - i0, 4),
                "gc_n": len(gcs), "gc_ms": round(sum(e[1] - e[0] for e in gcs) * 1000.0, 4), "gc_max_gen": max((e[2] for e in gcs), default=-1),
                "timed_out": self.disabled_reason == "POLICY_TIMEOUT", "returned": out is not None,
            })
        return out

    setattr(P.PolicyGuide, name, wrapped)


_wrap("offsets_for_candidates", 4)
_wrap("offsets", 0)


def guide_overrides() -> dict[str, Any] | None:
    if ARGS.mode == "det":
        return {"max_call_ms": 60000.0}
    if ARGS.mode == "wall50":
        return {}
    ov: dict[str, Any] = {"timeout_mode": "work_units" if ARGS.mode == "work" else "wall_and_work_units"}
    if ARGS.work_limit is not None:
        ov["max_call_work_units"] = ARGS.work_limit
    if ARGS.mode == "wall_work" and ARGS.wall_ceiling_ms is not None:
        ov["max_call_ms"] = ARGS.wall_ceiling_ms
    if ARGS.mode == "work":
        ov["max_call_ms"] = 60000.0
    return ov


def main() -> int:
    pools = C.load_regression_pools()
    if ARGS.pools == "dev":
        pools = {"development_185": pools["development_185"]}
    fac = C.guide_factory(ARGS.profile)
    planner = C.DynamicConstructionPlanner(mode="v2")
    gov = guide_overrides() or {}
    out: dict[str, Any] = {}
    for pname, items in pools.items():
        rows = []
        for it in items:
            CALLS.clear()
            GC_EVENTS.clear()
            g = fac(it["frame"], it["goal_specs"], 3, **gov)
            bd = C.make_budget(ARGS.engine, 3)
            t0 = time.perf_counter()
            res = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
            ms = (time.perf_counter() - t0) * 1000.0
            tel = res.telemetry or {}
            rows.append({
                "uid": it["uid"], "status": res.status, "plans": len(res.plans), "wall_ms": round(ms, 3),
                "first_plan_expanded": tel.get("first_plan_expanded_states"),
                "footprints": [hashlib.sha256(_plan_footprint(p.proof_graph).encode()).hexdigest()[:16] for p in res.plans],
                "method_sigs": [canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in res.plans],
                "disabled_reason": g.disabled_reason,
                "m0_restart": "policy_fallback" in tel,
                "policy_calls": len(CALLS),
                "timeouts": sum(1 for c in CALLS if c["timed_out"]),
                "max_call_wall_ms": max((c["wall_ms"] for c in CALLS), default=0.0),
                "max_call_cpu_ms": max((c["cpu_ms"] for c in CALLS), default=0.0),
                "max_call_n_cands": max((c["n_cands"] for c in CALLS), default=0),
                "timeout_calls": [c for c in CALLS if c["timed_out"]],
                "calls_over_25ms": [c for c in CALLS if c["wall_ms"] > 25.0],
                "call_wall_ms": [c["wall_ms"] for c in CALLS],
                "call_n_cands": [c["n_cands"] for c in CALLS],
                "call_n_objs": [c["n_objs"] for c in CALLS],
                "call_cpu_ms": [c["cpu_ms"] for c in CALLS],
                "gc_events_total": len(GC_EVENTS),
            })
        out[pname] = rows
        print(f"[{ARGS.label}:{ARGS.mode}] {pname} n={len(rows)} timeouts={sum(r['timeouts'] for r in rows)} cases_with_timeout={sum(1 for r in rows if r['timeouts'])} max_call={max((r['max_call_wall_ms'] for r in rows), default=0):.1f}ms", flush=True)
    doc = {"schema": "circ-policy-determinism-pass/1", "label": ARGS.label, "mode": ARGS.mode, "engine": ARGS.engine, "profile": ARGS.profile,
           "guide_overrides": gov, "gc_config": {"thresholds": list(gc.get_threshold()), "enabled": gc.isenabled()}, "pools": out}
    C.write_json(C.RUN_DIR / "cycle2" / f"{ARGS.label}__{ARGS.mode}.json", doc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
