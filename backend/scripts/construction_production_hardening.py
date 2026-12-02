# -*- coding: utf-8 -*-
"""Production-hardening measurements for the Session 2 construction search engine (offline, `ALLOW_LIVE_AI=0`).

    census        O1 risk: legacy replays of goal states whose plan footprint duplicates an already verified plan, and
                  how many of those replays FAIL (the only point where `skip_duplicate_plan_verification` diverges)
    ablation      interleaved timing of R0 / R1 / R1+O2 / R1+O1 / R1+O1+O2, fixed-expansion vs product clock,
                  first-plan vs full bundle, plus per-problem output identity vs R0
    concurrency   one (arm, threads[, admission]) cell in THIS process: latency, statuses vs sequential, blind R0
                  guards, aggregate traced allocation (R1 arms), peak working set
    concurrency-all  runs every cell in a fresh child process (peak RSS is per process) and writes one receipt
    deadline      cooperative-deadline overshoot on the heaviest problems + post-search route work outside the clock

Uses the frozen splits under --out (construction_policy_pipeline.py) and the exposed suites. Never trains a model,
never writes under --out, never calls a provider.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from fractions import Fraction
import random
import statistics
import subprocess
import sys
import threading
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path
from typing import Any

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import construction_search_benchmark as CSB  # noqa: E402  (sets ALLOW_LIVE_AI=0, puts backend on sys.path)

CP = CSB.CP
from app.simulation.construction import planner as PL  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

ARMS: dict[str, dict[str, Any]] = {
    "R0_legacy": {},
    "R1": {"resource_guard": "structural"},
    "R1_O2": {"resource_guard": "structural", "reuse_operator_results": True},
    "R1_O1": {"resource_guard": "structural", "skip_duplicate_plan_verification": True},
    "R1_O1_O2": {"resource_guard": "structural", "reuse_operator_results": True, "skip_duplicate_plan_verification": True},
}
KIND = {"first": dict(max_plans=1, max_expanded_states=120), "full": {}}
NO_CLOCK = CSB.NO_CLOCK


def _budget(arm: str, kind: str, clock: str) -> SearchBudget:
    return SearchBudget(**{**KIND[kind], **ARMS[arm], **({"max_wall_clock_ms": NO_CLOCK} if clock == "fixed" else {})})


def _pct(v: list[float], p: float) -> float:
    s = sorted(v)
    return s[min(len(s) - 1, int(round(p / 100 * (len(s) - 1))))]


def _write(path: str | None, obj: Any) -> None:
    txt = json.dumps(obj, indent=1, ensure_ascii=False)
    print(txt if len(txt) < 6000 else txt[:6000] + "\n…")
    if path:
        Path(path).write_text(txt + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------------------------------------------- census
def _census_one(p: dict[str, Any]) -> dict[str, Any]:
    fr, goals = CSB.planner_input(p)
    real = PL.verify_full_proof_and_scene
    out: dict[str, Any] = {"problem_id": p["problem_id"], "family": p.get("family")}
    for kind in ("first", "full"):
        passed_fps: set[str] = set()
        c = {"replays": 0, "failed": 0, "dup_footprint_passed": 0, "dup_footprint_failed": 0, "failed_codes": {}}

        def counted(pg: Any, *a: Any, **k: Any) -> Any:
            rep = real(pg, *a, **k)
            fp = PL._plan_footprint(pg)
            c["replays"] += 1
            if fp in passed_fps:
                c["dup_footprint_passed" if rep.passed else "dup_footprint_failed"] += 1
            if rep.passed:
                passed_fps.add(fp)
            else:
                c["failed"] += 1
                c["failed_codes"][rep.failure_code] = c["failed_codes"].get(rep.failure_code, 0) + 1
            return rep

        PL.verify_full_proof_and_scene = counted
        try:  # O1 off ⇒ the legacy trajectory (R1+O2 is output-identical to R0 and much faster)
            b = SearchBudget(**{**KIND[kind], **ARMS["R1_O2"], "max_wall_clock_ms": NO_CLOCK})
            r = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=goals, budget=b)
        finally:
            PL.verify_full_proof_and_scene = real
        init_bits = max([PL._max_fraction_bits(fr.chart_metric), *(PL._max_fraction_bits(o.exact_value) for o in PL.make_initial_search_state(fr).objects.values())]) if fr.error_code is None else None
        out[kind] = {**c, "status": r.status, "plans": len(r.plans), "initial_input_bits": init_bits, "max_bits_seen": (r.telemetry.get("structural_counters") or {}).get("max_coordinate_bits_seen")}
    return out


def cmd_census(args: argparse.Namespace) -> None:
    rows = CSB.load(Path(args.out), args.splits)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        res = list(ex.map(_census_one, rows, chunksize=2))
    summ: dict[str, Any] = {"problems": len(res), "splits": args.splits}
    for kind in ("first", "full"):
        agg = {k: sum(r[kind][k] for r in res) for k in ("replays", "failed", "dup_footprint_passed", "dup_footprint_failed")}
        codes: dict[str, int] = {}
        for r in res:
            for k, v in r[kind]["failed_codes"].items():
                codes[str(k)] = codes.get(str(k), 0) + v
        grew = [r["problem_id"] for r in res if r[kind]["initial_input_bits"] is not None and (r[kind]["max_bits_seen"] or 0) > r[kind]["initial_input_bits"]]
        summ[kind] = {**agg, "failed_codes": codes, "problems_with_divergence_point": [r["problem_id"] for r in res if r[kind]["dup_footprint_failed"]], "problems_where_derived_bits_exceed_input_bits": len(grew), "max_input_bits": max((r[kind]["initial_input_bits"] or 0) for r in res), "max_bits_seen": max((r[kind]["max_bits_seen"] or 0) for r in res)}
    _write(args.write, {"summary": summ, "rows": res if args.keep_rows else None})


# -------------------------------------------------------------------------------------------------------------- ablation
def cmd_ablation(args: argparse.Namespace) -> None:
    rows = CSB.load(Path(args.out), args.splits)
    inputs = [(p["problem_id"], *CSB.planner_input(p)) for p in rows]
    dp = DynamicConstructionPlanner(mode="v2")
    rng = random.Random(args.seed)
    # identity vs R0 (fixed expansion budget, deterministic)
    identity: dict[str, dict[str, int]] = {a: {"first": 0, "full": 0} for a in ARMS}
    for _, fr, g in inputs:
        for kind in ("first", "full"):
            base = CSB.fingerprint(dp.plan(frame=fr, goal_specs=g, budget=_budget("R0_legacy", kind, "fixed")))
            for a in ARMS:
                identity[a][kind] += CSB.fingerprint(dp.plan(frame=fr, goal_specs=g, budget=_budget(a, kind, "fixed"))) == base
    for a in ARMS:  # warm-up, not recorded
        for _, fr, g in inputs[:10]:
            dp.plan(frame=fr, goal_specs=g, budget=_budget(a, "first", "product"))
    samples: dict[str, list[list[float]]] = {}
    statuses: dict[str, dict[str, int]] = {}
    order_log = []
    for rep in range(args.reps):
        for clock in ("fixed", "product"):
            for kind in ("first", "full"):
                names = list(ARMS)
                rng.shuffle(names)
                order_log.append({"rep": rep, "clock": clock, "kind": kind, "order": names})
                for a in names:
                    idx = list(range(len(inputs)))
                    rng.shuffle(idx)
                    ms, cell = [], f"{a}|{clock}|{kind}"
                    for i in idx:
                        t = time.perf_counter()
                        r = dp.plan(frame=inputs[i][1], goal_specs=inputs[i][2], budget=_budget(a, kind, clock))
                        ms.append((time.perf_counter() - t) * 1000.0)
                        if rep == 0:
                            statuses.setdefault(cell, {})
                            statuses[cell][r.status] = statuses[cell].get(r.status, 0) + 1
                    samples.setdefault(cell, []).append(ms)
    summ: dict[str, Any] = {}
    for cell, reps in samples.items():
        per = [{"p50": _pct(r, 50), "p95": _pct(r, 95), "max": max(r), "total_s": sum(r) / 1000} for r in reps]
        summ[cell] = {m: {"median": round(statistics.median(x[m] for x in per), 3), "min": round(min(x[m] for x in per), 3), "max": round(max(x[m] for x in per), 3)} for m in ("p50", "p95", "max", "total_s")}
    ratio = {cell: round(v["total_s"]["median"] / summ[cell.replace(cell.split("|")[0], "R0_legacy", 1)]["total_s"]["median"], 3) for cell, v in summ.items()}
    _write(args.write, {"host": {"platform": sys.platform, "python": sys.version.split()[0], "cpu_count": os.cpu_count()}, "splits": args.splits, "problems": len(inputs), "reps": args.reps, "seed": args.seed, "arms": ARMS, "budgets": {k: {c: _budget("R0_legacy", k, c).to_dict() for c in ("fixed", "product")} for k in KIND}, "warmup": "10 problems per arm, first-plan product budget, excluded", "output_identical_to_R0_fixed_budget": identity, "statuses_rep0": statuses, "summary_ms": summ, "total_time_ratio_vs_R0_median": ratio, "order_log": order_log})


# ----------------------------------------------------------------------------------------------------------- concurrency
class _Admission:
    """Harness model of a bounded admission gate (semaphore K, wait ≤ timeout): what a route gate would do."""

    def __init__(self, k: int, wait_s: float) -> None:
        self.sem, self.wait_s = threading.BoundedSemaphore(k), wait_s

    def __enter__(self) -> bool:
        self.ok = self.sem.acquire(timeout=self.wait_s)
        return self.ok

    def __exit__(self, *exc: Any) -> None:
        if self.ok:
            self.sem.release()


def cmd_concurrency(args: argparse.Namespace) -> None:
    rows = CSB.load(Path(args.out), args.splits)
    inputs = [CSB.planner_input(p) for p in rows]
    jobs = (inputs * args.repeat)[: args.requests] if args.requests else inputs * args.repeat
    dp = DynamicConstructionPlanner(mode="v2")
    b = _budget(args.arm, "full", "product")
    seq = {i: dp.plan(frame=fr, goal_specs=g, budget=b).status for i, (fr, g) in enumerate(inputs)}
    gate = _Admission(args.admission, args.admission_wait_ms / 1000.0) if args.admission else None
    structural = ARMS[args.arm].get("resource_guard") == "structural"
    traced = structural and args.trace
    if traced:  # aggregate Python allocation of ALL concurrent searches; tracing costs 4–6× ⇒ memory-only cell
        tracemalloc.start()
    rss0 = CP._peak_rss_mb()
    lock = threading.Lock()
    res: list[dict[str, Any]] = []

    def one(j: int) -> None:
        fr, g = jobs[j]
        t0 = time.perf_counter()
        if gate is not None:
            with gate as ok:
                if not ok:
                    rec = {"status": "ADMISSION_REJECTED", "ms": (time.perf_counter() - t0) * 1000.0}
                else:
                    r = dp.plan(frame=fr, goal_specs=g, budget=b)
                    rec = {"status": r.status, "ms": (time.perf_counter() - t0) * 1000.0, "peak_kib": r.telemetry.get("peak_memory_kib")}
        else:
            r = dp.plan(frame=fr, goal_specs=g, budget=b)
            rec = {"status": r.status, "ms": (time.perf_counter() - t0) * 1000.0, "peak_kib": r.telemetry.get("peak_memory_kib")}
        rec["seq_status"] = seq[j % len(inputs)]
        with lock:
            res.append(rec)

    t_all = time.perf_counter()
    with ThreadPoolExecutor(max_workers=args.threads) as ex:
        list(ex.map(one, range(len(jobs))))
    wall = time.perf_counter() - t_all
    agg_peak = None
    if traced:
        agg_peak = round(tracemalloc.get_traced_memory()[1] / 1024.0, 1)
        tracemalloc.stop()
    ms = [r["ms"] for r in res]
    st: dict[str, int] = {}
    for r in res:
        st[r["status"]] = st.get(r["status"], 0) + 1
    lost = sum(1 for r in res if r["seq_status"] == "GOAL_VERIFIED" and r["status"] != "GOAL_VERIFIED")
    out = {"arm": args.arm, "threads": args.threads, "instrumented_tracemalloc": traced, "admission": {"k": args.admission, "wait_ms": args.admission_wait_ms} if args.admission else None, "requests": len(jobs), "wall_s": round(wall, 3), "throughput_rps": round(len(jobs) / wall, 2), "latency_ms": {"p50": round(_pct(ms, 50), 1), "p95": round(_pct(ms, 95), 1), "max": round(max(ms), 1)}, "statuses": st, "served_sequentially_but_not_under_load": lost, "peak_working_set_mb": {"before": rss0, "after": CP._peak_rss_mb()}, "aggregate_peak_traced_kib": agg_peak}
    if not structural:
        out["searches_with_blind_memory_guard"] = sum(1 for r in res if r.get("peak_kib") in (0, 0.0))
    print(json.dumps(out))


def cmd_concurrency_all(args: argparse.Namespace) -> None:
    # latency/status cells are never traced; the traced cells report memory only (tracing distorts time 4–6×)
    cells = [(a, n, False) for a in ("R0_legacy", "R1_O2") for n in (1, 2, 4, 8)] + [("R1_O2", n, True) for n in (1, 8)]
    out = []
    for arm, n, trace in cells:
        cmd = [sys.executable, str(Path(__file__).resolve()), "--out", args.out, "concurrency", "--arm", arm, "--threads", str(n), "--splits", *args.splits, "--repeat", str(args.repeat)]
        if trace:
            cmd.append("--trace")
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if p.returncode != 0:
            out.append({"arm": arm, "threads": n, "trace": trace, "error": p.stderr[-1500:]})
            continue
        out.append(json.loads(p.stdout.strip().splitlines()[-1]))
        print(json.dumps(out[-1]))
    _write(args.write, {"host": {"platform": sys.platform, "python": sys.version.split()[0], "cpu_count": os.cpu_count()}, "splits": args.splits, "repeat": args.repeat, "budget": "full bundle, product clock (SearchBudget defaults)", "note": "each cell runs in a fresh child process; peak working set is per process; aggregate_peak_traced_kib = Python allocations of all concurrent searches (R1 cells only; R0 toggles tracing itself)", "cells": out})


# ---------------------------------------------------------------------------------------------------------------- memory
def cmd_memory(args: argparse.Namespace) -> None:
    """Per-search peak Python allocation (tracemalloc around ONE search; instrumented, not a latency benchmark)."""
    rows = CSB.load(Path(args.out), args.splits)
    inputs = [(p["problem_id"], *CSB.planner_input(p)) for p in rows]
    dp = DynamicConstructionPlanner(mode="v2")
    rep: dict[str, Any] = {"splits": args.splits, "budget": "full bundle, fixed expansion budget (no clock)", "arms": {}}
    for arm in args.arms:
        peaks = []
        for pid, fr, g in inputs:
            r0 = ARMS[arm].get("resource_guard") != "structural"  # R0 traces itself (and stops tracing): use its own peak
            if not r0:
                tracemalloc.start()
            r = dp.plan(frame=fr, goal_specs=g, budget=_budget(arm, "full", "fixed"))
            peak = r.telemetry["peak_memory_kib"] if r0 else tracemalloc.get_traced_memory()[1] / 1024.0
            if not r0:
                tracemalloc.stop()
            peaks.append((peak, pid, r.status, (r.telemetry.get("operator_cache") or {}).get("misses")))
        peaks.sort()
        v = [x[0] for x in peaks]
        rep["arms"][arm] = {"p50_kib": round(_pct(v, 50), 1), "p95_kib": round(_pct(v, 95), 1), "max_kib": round(v[-1], 1), "max_problem": peaks[-1][1], "max_problem_status": peaks[-1][2], "max_problem_cache_entries": peaks[-1][3]}
    _write(args.write, rep)


# ----------------------------------------------------------------------------------------------------------- prospective
_GOAL_TEXT = {  # Tier C-offline: one Vietnamese question per goal kind (no pending constructions, single goal)
    "distance_point_plane": lambda o: f"Tính khoảng cách từ {o['point']} đến mặt phẳng ({''.join(o['plane'])}).",
    "distance_skew_lines": lambda o: f"Tính khoảng cách giữa hai đường thẳng {''.join(o['line1'])} và {''.join(o['line2'])}.",
    "distance_point_line": lambda o: f"Tính khoảng cách từ {o['point']} đến đường thẳng {''.join(o['line'])}.",
    "angle_line_plane": lambda o: f"Tính góc giữa đường thẳng {''.join(o['line'])} và mặt phẳng ({''.join(o['plane'])}).",
    "angle_plane_plane": lambda o: f"Tính góc giữa hai mặt phẳng ({''.join(o['plane1'])}) và ({''.join(o['plane2'])}).",
    "segment_length": lambda o: f"Tính độ dài đoạn {''.join(o['segment'])}." if "segment" in o else None,
}


def _mutate(p: dict[str, Any], kind: str) -> dict[str, Any] | None:
    prems = list(p["chart_premises"])
    idx = next((i for i, c in enumerate(prems) if c.get("kind") == "length" and c.get("value")), None)
    if idx is None:
        return None
    first = prems[idx]
    seg = "".join(first["points"])
    if kind == "contradiction":
        other = "7a" if first["value"] != "7a" else "9a"
        prems.append({**first, "id": "p_contra", "value": other, "quotes": [f"{seg} = {other}"]})
        text = p["problem_text"].rstrip(".") + f", {seg} = {other}."
    elif kind == "missing":
        prems.pop(idx)
        text = p["problem_text"].replace(first["quotes"][0], "").replace(", ,", ",")
    else:  # degenerate
        prems[idx] = {**first, "value": "0a", "quotes": [f"{seg} = 0a"]}
        text = p["problem_text"].replace(first["quotes"][0], f"{seg} = 0a")
    return {**p, "problem_id": f"{p['problem_id']}~{kind}", "chart_premises": prems, "problem_text": text}


def cmd_prospective(args: argparse.Namespace) -> None:
    from app.ai import adapter4_route
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.construction import integration as I
    from app.simulation.construction import policy as P

    os.environ.pop("AXO_CONSTRUCTION_SEARCH_ENGINE", None)  # product default engine
    rows = CP.load_problems(Path(args.out), args.split)
    dp = DynamicConstructionPlanner(mode="v2")
    prod = lambda fr, g, b: P.plan_for_advisor_mode(dp, "off", frame=fr, goal_specs=g, budget=b)  # noqa: E731
    tier_a, negs, tier_c = [], [], []
    for p in rows:
        fr, g = CSB.planner_input(p)
        r0_fixed = dp.plan(frame=fr, goal_specs=g, budget=_budget("R0_legacy", "full", "fixed"))
        pr_fixed = prod(fr, g, SearchBudget(max_wall_clock_ms=NO_CLOCK))
        r0_prod = dp.plan(frame=fr, goal_specs=g, budget=SearchBudget())
        pr = prod(fr, g, SearchBudget())
        tier_a.append({"problem_id": p["problem_id"], "family": p["family"], "goal_kinds": [x["goal_kind"] for x in p["goal_specs"]], "status": pr.status, "failure_code": pr.failure_code, "plans": len(pr.plans), "l0_l4_all": all(x.verification_report.passed for x in pr.plans), "answers": dict(pr.best_plan.answers) if pr.best_plan else None, "identical_to_R0_fixed": CSB.fingerprint(r0_fixed) == CSB.fingerprint(pr_fixed), "r0_product_status": r0_prod.status, "engine": pr.telemetry.get("search_engine")})
        for kind in ("contradiction", "missing", "degenerate"):
            m = _mutate(p, kind)
            if m is None:
                continue
            mfr, mg = CSB.planner_input(m)
            mr = prod(mfr, mg, SearchBudget())
            negs.append({"problem_id": m["problem_id"], "mutation": kind, "status": mr.status, "failure_code": mr.failure_code, "served": mr.status == "GOAL_VERIFIED"})
        gs = p["goal_specs"]
        q = _GOAL_TEXT.get(gs[0]["goal_kind"]) if len(gs) == 1 and not p.get("pending") else None
        q_text = q(gs[0]["operands"]) if q else None
        if q_text is None:
            tier_c.append({"problem_id": p["problem_id"], "eligible": False})
            continue
        text = f"{p['problem_text']} {q_text}"
        parsed = parse_geometry_problem_locally(text)
        rec: dict[str, Any] = {"problem_id": p["problem_id"], "eligible": True, "parse_status": parsed.status}
        if parsed.status == "LOCAL_PARSE_COMPLETE" and isinstance(parsed.payload, dict):
            os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
            try:
                kq = adapter4_route.run_typed_fact_next_v2_route(parsed.payload)
                resp = adapter4_route.build_adapter4_response(kq, text) if kq.status == "SERVED" else None
            finally:
                os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
            env = (resp or {}).get("envelope") or {}
            dc = env.get("dynamic_construction")
            attached = dc is not None and dc.get("status") != "DEFERRED"
            # exact agreement is decided by the hook's comparator (only EQUIVALENT attaches); cross-solver values are
            # measured separately by `comparator-acceptance` (exact + numeric cross-check), not by text here
            rec.update({"hybrid_status": kq.status, "hybrid_code": kq.code, "hybrid_answers": dict(kq.answers), "attached": attached, "deferred": dc is not None and dc.get("status") == "DEFERRED", "attached_answers_match_route": ((dc or {}).get("answer_agreement") == "EQUIVALENT") if attached else None})
        tier_c.append(rec)

    def count(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
        out: dict[str, int] = {}
        for r in rows:
            out[str(r.get(key))] = out.get(str(r.get(key)), 0) + 1
        return out

    served_neg = [n for n in negs if n["served"]]
    bad_attach = [c for c in tier_c if c.get("attached_answers_match_route") is False]
    summ = {
        "tier_a": {"problems": len(tier_a), "status": count(tier_a, "status"), "l0_l4_all_served": all(r["l0_l4_all"] for r in tier_a if r["status"] == "GOAL_VERIFIED"), "identical_to_R0_fixed": sum(r["identical_to_R0_fixed"] for r in tier_a), "r0_served_lost_by_product": [r["problem_id"] for r in tier_a if r["r0_product_status"] == "GOAL_VERIFIED" and r["status"] != "GOAL_VERIFIED"], "engine": count(tier_a, "engine")},
        "negatives": {"total": len(negs), "by_mutation_status": {k: count([n for n in negs if n["mutation"] == k], "status") for k in ("contradiction", "missing", "degenerate")}, "served": [n["problem_id"] for n in served_neg]},
        "tier_c_offline": {"eligible": sum(1 for c in tier_c if c["eligible"]), "parse_status": count([c for c in tier_c if c["eligible"]], "parse_status"), "hybrid_status": count([c for c in tier_c if "hybrid_status" in c], "hybrid_status"), "attached": sum(1 for c in tier_c if c.get("attached")), "attach_answer_mismatch": [c["problem_id"] for c in bad_attach], "deferred": sum(1 for c in tier_c if c.get("deferred"))},
    }
    # A skip (UNKNOWN / NOT_EQUIVALENT / transient) is NOT a wrong serve: Hybrid's answer is served without plans.
    summ["WRONG_SERVED"] = len(served_neg) + len(bad_attach)
    _write(args.write, {"split": args.split, "measurement_class": "INTERNAL_PROSPECTIVE", "external_independence": "NOT_MEASURED", "summary": summ, "tier_a": tier_a, "negatives": negs, "tier_c_offline": tier_c})


# ----------------------------------------------------------------------------------------------------------- api-latency
def cmd_api_latency(args: argparse.Namespace) -> None:
    """C: POST /api/simulation/construction/analyze-text through the real app (in-process ASGI, local parser, product
    engine). D: the /api/analyze adapter path (run_typed_fact_next_v2_route + build_adapter4_response) with the dynamic
    hook off vs experimental — provider time excluded (offline). Interleaved, warm-up excluded."""
    from fastapi.testclient import TestClient

    from app.ai import adapter4_route
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.main import app

    os.environ.pop("AXO_CONSTRUCTION_SEARCH_ENGINE", None)
    texts = []
    for p in CP.load_problems(Path(args.out), args.split):
        gs = p["goal_specs"]
        q = _GOAL_TEXT.get(gs[0]["goal_kind"]) if len(gs) == 1 and not p.get("pending") else None
        q_text = q(gs[0]["operands"]) if q else None
        if q_text:
            t = f"{p['problem_text']} {q_text}"
            parsed = parse_geometry_problem_locally(t)
            if parsed.status == "LOCAL_PARSE_COMPLETE":
                texts.append((t, parsed.payload))
    client = TestClient(app)

    def api(t: str) -> tuple[float, int]:
        t0 = time.perf_counter()
        r = client.post("/api/simulation/construction/analyze-text", json={"problem_text": t})
        return (time.perf_counter() - t0) * 1000.0, r.status_code

    def adapter(payload: dict[str, Any], t: str, mode: str) -> float:
        if mode == "off":
            os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
        else:
            os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
        t0 = time.perf_counter()
        kq = adapter4_route.run_typed_fact_next_v2_route(payload)
        if kq.status == "SERVED":
            adapter4_route.build_adapter4_response(kq, t)
        ms = (time.perf_counter() - t0) * 1000.0
        os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
        return ms

    for t, pl in texts[:5]:  # warm-up
        api(t), adapter(pl, t, "off"), adapter(pl, t, "experimental")
    rng = random.Random(args.seed)
    cells: dict[str, list[list[float]]] = {"C_construction_analyze_text_api": [], "D_adapter_off": [], "D_adapter_experimental": []}
    codes: dict[str, int] = {}
    for _ in range(args.reps):
        order = list(cells)
        rng.shuffle(order)
        for c in order:
            ms = []
            for t, pl in texts:
                if c.startswith("C_"):
                    v, code = api(t)
                    codes[str(code)] = codes.get(str(code), 0) + 1
                    ms.append(v)
                else:
                    ms.append(adapter(pl, t, "off" if c.endswith("off") else "experimental"))
            cells[c].append(ms)
    summ = {c: {m: round(statistics.median(f(r) for r in reps), 2) for m, f in (("p50", lambda r: _pct(r, 50)), ("p95", lambda r: _pct(r, 95)), ("max", max))} for c, reps in cells.items()}
    _write(args.write, {"split": args.split, "texts": len(texts), "reps": args.reps, "host": {"platform": sys.platform, "cpu_count": os.cpu_count()}, "scope": {"C": "backend construction API, in-process ASGI (no network, no browser)", "D": "/api/analyze adapter path only; provider/extraction time excluded (offline)"}, "http_status_counts_C": codes, "summary_ms_median_of_reps": summ, "hook_overhead_ms_p50": round(summ["D_adapter_experimental"]["p50"] - summ["D_adapter_off"]["p50"], 2)})


# -------------------------------------------------------------------------------------------------- comparator-accept
def _float_of(text: Any) -> float | None:
    """Independent numeric cross-check (NOT the proof): float value of an exact display string."""
    from app.simulation.construction import answer_equivalence as AE

    v = AE._exact(text) if isinstance(text, str) else None
    if v is None:
        return None
    sign, sq, syms = v
    return None if syms else sign * float(sq) ** 0.5


def cmd_comparator_acceptance(args: argparse.Namespace) -> None:
    from app.ai import adapter4_route
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.construction import answer_equivalence as AE
    from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input

    os.environ.pop("AXO_CONSTRUCTION_SEARCH_ENGINE", None)
    rows, probes = [], {"total": 0, "false_equivalence": 0, "by_kind": {}}
    dp = DynamicConstructionPlanner(mode="v2")
    t_cmp: list[float] = []
    for p in CP.load_problems(Path(args.out), args.split):
        gs = p["goal_specs"]
        q = _GOAL_TEXT.get(gs[0]["goal_kind"]) if len(gs) == 1 and not p.get("pending") else None
        qt = q(gs[0]["operands"]) if q else None
        if not qt:
            continue
        text = f"{p['problem_text']} {qt}"
        parsed = parse_geometry_problem_locally(text)
        if parsed.status != "LOCAL_PARSE_COMPLETE":
            continue
        kq = adapter4_route.run_typed_fact_next_v2_route(parsed.payload)
        if kq.status != "SERVED":
            continue
        b = bridge_verified_facts_to_construction_input(case_id=p["problem_id"], problem_text=text, raw_facts_payload=parsed.payload)
        r = dp.plan(frame=b.frame, goal_specs=b.goal_specs, budget=SearchBudget(**ARMS["R1_O2"]))
        if r.status != "GOAL_VERIFIED":
            rows.append({"problem_id": p["problem_id"], "planner": r.status})
            continue
        calls = [c for c in kq.calls if isinstance(c, dict)]
        for i, plan in enumerate(r.plans):
            goals = [{"goal_kind": g.goal_kind, "operands": dict(g.operands), "exact": plan.answers_exact.get(f"q{j + 1}")} for j, g in enumerate(b.goal_specs)]
            t0 = time.perf_counter()
            res = AE.compare_answers(hybrid_calls=calls, hybrid_exact=dict(kq.answer_exact), planner_goals=goals)
            t_cmp.append((time.perf_counter() - t0) * 1000.0)
            # independent numeric cross-check of the verdict (floats cross-check, they never decide)
            fam = res["per_goal"][0]["family"] if res["per_goal"] else None
            h = dict(kq.answer_exact).get(res["per_goal"][0]["hybrid_goal"]) if res["per_goal"] else None
            pe = goals[0]["exact"] or {}
            if fam in AE.ANGLE_0_90_FAMILIES:
                hf, pf = _float_of((h or {}).get("coef")), (float(AE._planner_cos2(pe)) if AE._planner_cos2(pe) is not None else None)
            else:
                hf, pf = _float_of((h or {}).get("coef")), _float_of(pe.get("coef"))
            numeric_agrees = None if hf is None or pf is None else abs(hf - pf) < 1e-9
            rows.append({"problem_id": p["problem_id"], "plan": i + 1, "family": fam, "verdict": res["verdict"], "reason": res["reason"], "hybrid": dict(kq.answers), "planner": dict(plan.answers), "numeric_cross_check_agrees": numeric_agrees})
            if res["verdict"] != AE.EQUIVALENT:
                continue
            # false-equivalence probes: value-changing mutations of an equivalent pair must not stay EQUIVALENT
            muts = []
            if fam in AE.ANGLE_0_90_FAMILIES:
                c2 = AE._planner_cos2(pe)
                muts.append(("cos2_shift", {**pe, "cos_sq": str((c2 + Fraction(1, 7)) % 1)}))
                m = re.fullmatch(r"\s*(\d+)°\s*", str(pe.get("text") or ""))
                if m and int(m.group(1)) not in (0, 90):
                    muts.append(("supplementary_angle", {"text": f"{180 - int(m.group(1))}°", "dim": 0, "unit": ""}))
            else:
                ex = AE._exact(pe.get("coef"))
                if ex is not None and not ex[2]:  # exactly twice the value, in the grammar the comparator parses
                    n, d = ex[1].numerator, ex[1].denominator
                    muts.append(("value_x2", {**pe, "coef": f"√{4 * n * d}/{d}"}))
                muts.append(("dimension_change", {**pe, "dim": (pe.get("dim") or 0) + 1}))
            for kind, mut in muts:
                g2 = [dict(goals[0], exact=mut), *goals[1:]]
                v = AE.compare_answers(hybrid_calls=calls, hybrid_exact=dict(kq.answer_exact), planner_goals=g2)["verdict"]
                probes["total"] += 1
                probes["by_kind"].setdefault(kind, {"n": 0, "equivalent": 0})
                probes["by_kind"][kind]["n"] += 1
                if v == AE.EQUIVALENT:
                    probes["false_equivalence"] += 1
                    probes["by_kind"][kind]["equivalent"] += 1
    verdicts: dict[str, int] = {}
    for r_ in rows:
        if "verdict" in r_:
            verdicts[r_["verdict"]] = verdicts.get(r_["verdict"], 0) + 1
    contradictions = [r_ for r_ in rows if (r_.get("verdict") == "EQUIVALENT" and r_.get("numeric_cross_check_agrees") is False) or (r_.get("verdict") == "NOT_EQUIVALENT" and r_.get("numeric_cross_check_agrees") is True)]
    _write(args.write, {"split": args.split, "comparator": AE.COMPARATOR_VERSION, "pairs": sum(verdicts.values()), "verdicts": verdicts,
                        "verdict_vs_numeric_cross_check_contradictions": contradictions, "false_equivalence_probes": probes,
                        "comparator_latency_ms": {"p50": round(_pct(t_cmp, 50), 3), "p95": round(_pct(t_cmp, 95), 3), "max": round(max(t_cmp), 3)} if t_cmp else None,
                        "rows": rows})


# ------------------------------------------------------------------------------------------------------ admission-bench
def _peak_ws_mb_of(pid: int) -> float | None:
    if os.name != "nt":
        try:
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    return round(int(line.split()[1]) / 1024.0, 1)
        except OSError:
            return None
        return None
    import ctypes
    from ctypes import wintypes

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]

    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = wintypes.HANDLE
    h = k32.OpenProcess(0x0400 | 0x0010, False, pid)
    if not h:
        return None
    try:
        c = PMC()
        c.cb = ctypes.sizeof(PMC)
        k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
        return round(c.PeakWorkingSetSize / 2**20, 1) if k32.K32GetProcessMemoryInfo(h, ctypes.byref(c), c.cb) else None
    finally:
        k32.CloseHandle(h)


def cmd_admission_bench(args: argparse.Namespace) -> None:
    """Real uvicorn per capacity K; N concurrent clients POST /analyze-text (accept3 texts) while two light routes are
    polled (/api/health async; /api/auth/me sync + DB = shares the threadpool). Measures what admission buys."""
    import socket

    import httpx

    texts = []
    for p in CP.load_problems(Path(args.out), "accept3"):
        gs = p["goal_specs"]
        q = _GOAL_TEXT.get(gs[0]["goal_kind"]) if len(gs) == 1 and not p.get("pending") else None
        if q and (qt := q(gs[0]["operands"])):
            texts.append(f"{p['problem_text']} {qt}")
    cells = []
    for k in args.capacities:
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        env = {**os.environ, "AXO_CONSTRUCTION_ROUTES": "open", "AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES": str(k), "ALLOW_LIVE_AI": "0", "GEMINI_API_KEY": "", "PYTHONIOENCODING": "utf-8"}
        t_boot = time.perf_counter()
        srv = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"], cwd=str(CSB.BACKEND), env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{port}"
        try:
            for _ in range(240):
                try:
                    if httpx.get(f"{base}/api/health", timeout=1).status_code == 200:
                        break
                except httpx.HTTPError:
                    time.sleep(0.25)
            boot_s = round(time.perf_counter() - t_boot, 2)
            httpx.post(f"{base}/api/simulation/construction/analyze-text", json={"problem_text": texts[0]}, timeout=30)  # warm-up
            idle: dict[str, list[float]] = {"health": [], "me": []}
            with httpx.Client(timeout=30) as c:  # light-route baseline with NO construction load
                for _ in range(60):
                    for key, path in (("health", "/api/health"), ("me", "/api/auth/me")):
                        t0 = time.perf_counter()
                        c.get(f"{base}{path}")
                        idle[key].append((time.perf_counter() - t0) * 1000.0)
            cells.append({"capacity": k, "clients": 0, "idle_light_route_ms": {key: {"p50": round(_pct(v, 50), 1), "p95": round(_pct(v, 95), 1), "max": round(max(v), 1)} for key, v in idle.items()}})
            print(json.dumps(cells[-1]))
            for n in args.clients:
                res, light, lock, stop = [], {"health": [], "me": []}, threading.Lock(), threading.Event()

                def client(i: int) -> None:
                    with httpx.Client(timeout=30) as c:
                        for j in range(args.per_client):
                            t = texts[(i * args.per_client + j) % len(texts)]
                            t0 = time.perf_counter()
                            r = c.post(f"{base}/api/simulation/construction/analyze-text", json={"problem_text": t})
                            with lock:
                                res.append({"status": r.status_code, "ms": (time.perf_counter() - t0) * 1000.0, "reason": (r.json() or {}).get("reason_code") if r.status_code == 503 else None})

                def poller() -> None:
                    with httpx.Client(timeout=30) as c:
                        while not stop.is_set():
                            for key, path in (("health", "/api/health"), ("me", "/api/auth/me")):
                                t0 = time.perf_counter()
                                c.get(f"{base}{path}")
                                light[key].append((time.perf_counter() - t0) * 1000.0)
                            time.sleep(0.02)

                pt = threading.Thread(target=poller)
                pt.start()
                t_all = time.perf_counter()
                th = [threading.Thread(target=client, args=(i,)) for i in range(n)]
                [t.start() for t in th]
                [t.join() for t in th]
                wall = time.perf_counter() - t_all
                stop.set()
                pt.join()
                t_rec = time.perf_counter()
                rec = httpx.post(f"{base}/api/simulation/construction/analyze-text", json={"problem_text": texts[0]}, timeout=30)
                ok = [r["ms"] for r in res if r["status"] in (200, 422)]
                rej = [r for r in res if r["status"] == 503]
                cells.append({
                    "capacity": k, "clients": n, "requests": len(res), "wall_s": round(wall, 3),
                    "served_or_refused_200_422": len(ok), "rejected_503": len(rej),
                    "other_status": sorted({r["status"] for r in res if r["status"] not in (200, 422, 503)}),
                    "rejected_reason_codes": sorted({r["reason"] for r in rej}),
                    "accepted_throughput_rps": round(len(ok) / wall, 2),
                    "accepted_latency_ms": {"p50": round(_pct(ok, 50), 1), "p95": round(_pct(ok, 95), 1), "max": round(max(ok), 1)} if ok else None,
                    "rejection_latency_ms_p95": round(_pct([r["ms"] for r in rej], 95), 1) if rej else None,
                    "light_route_ms": {key: {"p50": round(_pct(v, 50), 1), "p95": round(_pct(v, 95), 1), "max": round(max(v), 1), "n": len(v)} for key, v in light.items() if v},
                    "recovery_first_request": {"status": rec.status_code, "ms": round((time.perf_counter() - t_rec) * 1000.0, 1)},
                })
                print(json.dumps(cells[-1]))
            cells_peak = _peak_ws_mb_of(srv.pid)
            for c in cells:
                if c["capacity"] == k:
                    c["server_peak_working_set_mb_after_all_cells_of_this_k"] = cells_peak
                    c["server_boot_s"] = boot_s
        finally:
            srv.terminate()
            try:
                srv.wait(timeout=10)
            except subprocess.TimeoutExpired:
                srv.kill()
    _write(args.write, {"host": {"platform": sys.platform, "python": sys.version.split()[0], "cpu_count": os.cpu_count()}, "server": "1 uvicorn process, default AnyIO threadpool (40)", "route": "POST /api/simulation/construction/analyze-text (local parser + product engine R1+O2)", "texts": len(texts), "per_client": args.per_client, "cells": cells})


# ------------------------------------------------------------------------------------------------- tier-c replay corpus
TIER_C_TEXTS = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).",
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD), SA = 4a. Tính khoảng cách giữa SA và BD.",
)
TIER_C_ACCEPT3 = ("accept3_F2_square_prism_006", "accept3_F4_square_pyramid_perp_edge_003", "accept3_F6_right_tri_pyramid_perp_edge_002")


def cmd_tier_c_corpus(args: argparse.Namespace) -> None:
    """Staging-replay corpus for the browser Tier C-offline run: local-parser payloads (no provider) of fixed texts,
    incl. the 3 accept3 angle problems whose plans the old text comparator refused. Records what Hybrid + hook give."""
    from app.ai import adapter4_route, hybrid_offline as HO
    from app.ai.local_geometry_parser import parse_geometry_problem_locally

    probs = {p["problem_id"]: p for p in CP.load_problems(Path(args.out), "accept3")}
    texts = list(TIER_C_TEXTS)
    for pid in TIER_C_ACCEPT3:
        p = probs[pid]
        gs = p["goal_specs"][0]
        texts.append(f"{p['problem_text']} {_GOAL_TEXT[gs['goal_kind']](gs['operands'])}")
    outputs, rows = {}, []
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
    for t in texts:
        parsed = parse_geometry_problem_locally(t)
        if parsed.status != "LOCAL_PARSE_COMPLETE":
            rows.append({"text": t, "parse": parsed.status})
            continue
        kq = adapter4_route.run_typed_fact_next_v2_route(parsed.payload)
        env = adapter4_route.build_adapter4_response(kq, t)["envelope"] if kq.status == "SERVED" else {}
        outputs[t] = parsed.payload
        rows.append({"text": t, "hybrid": kq.status, "answers": dict(kq.answers), "plans_attached": len(env.get("alternative_plans") or []), "agreement": (env.get("dynamic_construction") or {}).get("answer_agreement")})
    os.environ.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
    Path(args.corpus).write_text(json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": outputs}, ensure_ascii=False), encoding="utf-8")
    _write(args.write, {"corpus": "tier-c replay corpus (local parser payloads; no provider)", "rows": rows})


# -------------------------------------------------------------------------------------------------------------- deadline
def cmd_deadline(args: argparse.Namespace) -> None:
    from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle, compile_proof_graph_to_scene3d
    from app.simulation.construction.verifier import verify_full_proof_and_scene

    rows = CSB.load(Path(args.out), args.splits)
    inputs = [CSB.planner_input(p) for p in rows]
    dp = DynamicConstructionPlanner(mode="v2")
    full = [(fr, g, dp.plan(frame=fr, goal_specs=g, budget=_budget("R1_O1_O2", "full", "fixed"))) for fr, g in inputs]
    heavy = sorted(full, key=lambda t: -t[2].telemetry["search_ms"])[: args.heavy]
    over: dict[str, Any] = {}
    for wall in (10.0, 25.0, 50.0, 100.0, 200.0):
        d = []
        for fr, g, _ in heavy:
            t = time.perf_counter()
            r = dp.plan(frame=fr, goal_specs=g, budget=SearchBudget(**ARMS["R1_O1_O2"], max_wall_clock_ms=wall))
            d.append({"elapsed_ms": (time.perf_counter() - t) * 1000.0, "status": r.status})
        overshoot = [x["elapsed_ms"] - wall for x in d]
        over[str(wall)] = {"overshoot_ms_p50": round(_pct(overshoot, 50), 2), "overshoot_ms_max": round(max(overshoot), 2), "statuses": {s: sum(1 for x in d if x["status"] == s) for s in {x["status"] for x in d}}}
    post = []
    for fr, g, r in full:
        if r.status != "GOAL_VERIFIED":
            continue
        best = r.best_plan
        t = time.perf_counter()
        sc = compile_proof_graph_to_scene3d(fr, best.proof_graph, best.presentation_graph)
        verify_full_proof_and_scene(best.proof_graph, fr.chart_metric, scene3d=sc, strict_node_replay=True)
        compile_multiplan_scene3d_bundle(fr, r.plans)
        post.append((time.perf_counter() - t) * 1000.0)
    _write(args.write, {"splits": args.splits, "heaviest_problems": len(heavy), "engine": "R1_O1_O2", "semantics": "COOPERATIVE: the clock is checked once per state expansion; one expansion (candidate generation + operator execution + a goal-state L0–L4 replay) is never interrupted", "overshoot_by_wall_clock_ms": over, "post_search_route_work_ms_outside_planner_clock": {"served": len(post), "p50": round(_pct(post, 50), 2), "p95": round(_pct(post, 95), 2), "max": round(max(post), 2)}})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(CP.DEFAULT_OUT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--splits", nargs="+", default=["train", "dev", "test", "dev2", "test2", "exposed"])
    c.add_argument("--workers", type=int, default=6)
    c.add_argument("--keep-rows", action="store_true")
    c.add_argument("--write")
    a = sub.add_parser("ablation")
    a.add_argument("--splits", nargs="+", default=["test2"])
    a.add_argument("--reps", type=int, default=5)
    a.add_argument("--seed", type=int, default=11)
    a.add_argument("--write")
    k = sub.add_parser("concurrency")
    k.add_argument("--arm", required=True, choices=list(ARMS))
    k.add_argument("--threads", type=int, required=True)
    k.add_argument("--splits", nargs="+", default=["test2"])
    k.add_argument("--repeat", type=int, default=1)
    k.add_argument("--requests", type=int, default=0)
    k.add_argument("--admission", type=int, default=0)
    k.add_argument("--admission-wait-ms", type=float, default=2000.0)
    k.add_argument("--trace", action="store_true", help="R1 arms: measure aggregate traced allocation (memory-only cell)")
    ka = sub.add_parser("concurrency-all")
    ka.add_argument("--splits", nargs="+", default=["test2"])
    ka.add_argument("--repeat", type=int, default=1)
    ka.add_argument("--write")
    mm = sub.add_parser("memory")
    mm.add_argument("--splits", nargs="+", default=["test2"])
    mm.add_argument("--arms", nargs="+", default=["R0_legacy", "R1", "R1_O2", "R1_O1_O2"])
    mm.add_argument("--write")
    ps = sub.add_parser("prospective")
    ps.add_argument("--split", default="accept3")
    ps.add_argument("--write")
    al = sub.add_parser("api-latency")
    al.add_argument("--split", default="accept3")
    al.add_argument("--reps", type=int, default=5)
    al.add_argument("--seed", type=int, default=13)
    al.add_argument("--write")
    ca = sub.add_parser("comparator-acceptance")
    ca.add_argument("--split", default="accept3")
    ca.add_argument("--write")
    ab = sub.add_parser("admission-bench")
    ab.add_argument("--capacities", nargs="+", type=int, default=[1, 2, 4])
    ab.add_argument("--clients", nargs="+", type=int, default=[1, 2, 4, 8, 16])
    ab.add_argument("--per-client", type=int, default=8)
    ab.add_argument("--write")
    tc = sub.add_parser("tier-c-corpus")
    tc.add_argument("--corpus", required=True)
    tc.add_argument("--write")
    d = sub.add_parser("deadline")
    d.add_argument("--splits", nargs="+", default=["test2"])
    d.add_argument("--heavy", type=int, default=20)
    d.add_argument("--write")
    args = ap.parse_args()
    {"census": cmd_census, "ablation": cmd_ablation, "concurrency": cmd_concurrency, "concurrency-all": cmd_concurrency_all, "memory": cmd_memory, "prospective": cmd_prospective, "api-latency": cmd_api_latency, "admission-bench": cmd_admission_bench, "comparator-acceptance": cmd_comparator_acceptance, "tier-c-corpus": cmd_tier_c_corpus, "deadline": cmd_deadline}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
