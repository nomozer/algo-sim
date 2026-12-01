# -*- coding: utf-8 -*-
"""Search-engine benchmark for the Session 2 dynamic construction planner (offline, `ALLOW_LIVE_AI=0`).

    equivalence  legacy vs optimized search: identical status / plans / lineage / expansions on every problem
    timing       interleaved, order-randomised repeated wall-time measurement of search arms (warm-up excluded)
    arms         paired search metrics (first plan, tight budgets, full multi-plan, fallback, diversity) per arm
    stress       resource-guard stress + concurrency checks (legacy tracemalloc vs structural)

Problems come from construction_policy_pipeline.py (`problems/<split>.json` under --out) plus the exposed
/1, /2, prospective_s2 suites. Writes JSON receipts; never trains or modifies models.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import sys
import threading
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
BACKEND = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent
for _p in (BACKEND, SCRIPTS):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import construction_policy_pipeline as CP  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

OPT = {"resource_guard": "structural", "reuse_operator_results": True, "skip_duplicate_plan_verification": True}
NO_CLOCK = 1e9


def budget(kind: str, *, optimized: bool, **over: Any) -> SearchBudget:
    base = {"first": dict(max_plans=1, max_expanded_states=120), "full": {}}[kind]
    return SearchBudget(**{**base, **(OPT if optimized else {}), **over})


def exposed_rows() -> list[dict[str, Any]]:
    import evaluate_session2_construction as S2

    rows = []
    for c in S2.E1.build_benchmark_cases():
        rows.append({"problem_id": "v1/" + c["case_id"], "family": "exposed_v1", "problem_text": c["problem_text"], "solid_spec": c["solid_spec"], "chart_premises": c["chart_premises"], "pending_objs": S2._convert_pending(c["pending"]), "goal_objs": (S2._convert_goal(c["goal_spec"]),)})
    for c in S2.E2.build_independent_holdout_cases():
        rows.append({"problem_id": "v2/" + c["case_id"], "family": "exposed_v2", "problem_text": c["problem_text"], "solid_spec": c["solid_spec"], "chart_premises": c["chart_premises"], "pending_objs": S2._convert_pending(c["pending"]), "goal_objs": (S2._convert_goal(c["goal_spec"]),)})
    for r in S2.build_prospective_s2_cases():
        rows.append({"problem_id": "s2/" + r["case_id"], "family": "exposed_s2", "problem_text": r["problem_text"], "solid_spec": r["solid_spec"], "chart_premises": r["chart_premises"], "pending_objs": r["pending"], "goal_objs": r["goal_specs"]})
    return rows


def planner_input(p: dict[str, Any]) -> tuple[Any, tuple[Any, ...]]:
    if "goal_objs" in p:
        from app.simulation.construction.state import build_initial_frame

        fr = build_initial_frame(case_id=p["problem_id"], problem_text=p["problem_text"], solid_spec=p["solid_spec"], chart_premises=p["chart_premises"], pending_constructions=list(p["pending_objs"]), length_unit="a")
        return fr, tuple(p["goal_objs"])
    return CP.problem_to_planner_input(p)


def load(out: Path, splits: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for s in splits:
        rows += exposed_rows() if s == "exposed" else CP.load_problems(out, s)
    return rows


def fingerprint(res: Any) -> dict[str, Any]:
    return {
        "status": res.status,
        "failure_code": res.failure_code,
        "expanded": res.telemetry["expanded_states"],
        "plans": [[dict(p.answers), list(p.operator_lineage), list(map(str, p.score_tuple))] for p in res.plans],
        "l0_l4": [p.verification_report.passed for p in res.plans],
    }


def _equiv_one(p: dict[str, Any]) -> dict[str, Any]:
    fr, goals = planner_input(p)
    dp = DynamicConstructionPlanner(mode="v2")
    out = {"problem_id": p["problem_id"]}
    for kind in ("first", "full"):
        a = dp.plan(frame=fr, goal_specs=goals, budget=budget(kind, optimized=False, max_wall_clock_ms=NO_CLOCK))
        b = dp.plan(frame=fr, goal_specs=goals, budget=budget(kind, optimized=True, max_wall_clock_ms=NO_CLOCK))
        fa, fb = fingerprint(a), fingerprint(b)
        out[kind] = {"identical": fa == fb, "legacy": fa if fa != fb else None, "optimized": fb if fa != fb else None, "cache": b.telemetry.get("operator_cache"), "dup_verify_skipped": b.telemetry.get("duplicate_plan_verifications_skipped"), "structural": b.telemetry.get("structural_counters"), "legacy_peak_kib": a.telemetry.get("peak_memory_kib")}
    return out


def cmd_equivalence(args: argparse.Namespace) -> None:
    rows = load(Path(args.out), args.splits)
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        res = list(ex.map(_equiv_one, rows, chunksize=2))
    summary = {
        "problems": len(res),
        "first_plan_identical": sum(r["first"]["identical"] for r in res),
        "full_search_identical": sum(r["full"]["identical"] for r in res),
        "non_identical": [r for r in res if not (r["first"]["identical"] and r["full"]["identical"])],
        "operator_cache_hits_full": sum((r["full"]["cache"] or {}).get("hits", 0) for r in res),
        "operator_cache_misses_full": sum((r["full"]["cache"] or {}).get("misses", 0) for r in res),
        "duplicate_plan_verifications_skipped_full": sum(r["full"]["dup_verify_skipped"] or 0 for r in res),
        "structural_max_frontier_seen": max(r["full"]["structural"]["max_frontier_seen"] for r in res),
        "structural_max_objects_seen": max(r["full"]["structural"]["max_objects_seen"] for r in res),
        "structural_max_coordinate_bits_seen": max(r["full"]["structural"]["max_coordinate_bits_seen"] for r in res),
        "legacy_max_peak_traced_kib": max(r["full"]["legacy_peak_kib"] or 0 for r in res),
    }
    print(json.dumps({k: v for k, v in summary.items() if k != "non_identical"}, indent=1), "\nnon_identical:", [r["problem_id"] for r in summary["non_identical"]])
    if args.write:
        Path(args.write).write_text(json.dumps(summary, indent=1, ensure_ascii=False), encoding="utf-8")


TIGHT = (2, 3, 4, 6, 8, 12)


def make_guide(arm: dict[str, Any]) -> Any:
    if not arm.get("model"):
        return None
    return P.PolicyGuide(policy=P.load_policy_artifact(arm["model"]), beta=arm.get("beta", 0.5), max_call_ms=1e9, first_plan_only=arm.get("first_plan_only", False), stall_expansions=arm.get("stall"))


def run_arm(dp: Any, fr: Any, goals: Any, arm: dict[str, Any], b: SearchBudget) -> tuple[Any, int, bool]:
    """Returns (result, total expansions incl. any restart, restarted?)."""
    guide = make_guide(arm)
    if arm.get("restart", True):
        r = P.plan_with_policy_fallback(dp, policy_guide=guide, frame=fr, goal_specs=goals, budget=b)
        fb = r.telemetry.get("policy_fallback")
        return r, r.telemetry["expanded_states"] + (fb["guided_expanded_states"] if fb else 0), bool(fb)
    r = dp.plan(frame=fr, goal_specs=goals, budget=b, policy_guide=guide)
    return r, r.telemetry["expanded_states"], False


def _arm_one(job: tuple[dict[str, Any], dict[str, Any]]) -> dict[str, Any]:
    p, arm = job
    fr, goals = planner_input(p)
    dp = DynamicConstructionPlanner(mode="v2")
    row: dict[str, Any] = {"problem_id": p["problem_id"], "family": p["family"], "fingerprint": p.get("structural_fingerprint"), "multi_goal": len(goals) > 1}
    r, exp, rs = run_arm(dp, fr, goals, arm, budget("first", optimized=True, max_wall_clock_ms=NO_CLOCK))
    row["first"] = {"solved": r.status == "GOAL_VERIFIED", "expansions": exp, "restart": rs, "answers": dict(r.best_plan.answers) if r.best_plan else None}
    row["tight"] = {str(t): run_arm(dp, fr, goals, {**arm, "restart": False}, budget("first", optimized=True, max_expanded_states=t, max_wall_clock_ms=NO_CLOCK))[0].status == "GOAL_VERIFIED" for t in TIGHT}
    r, exp, rs = run_arm(dp, fr, goals, arm, budget("full", optimized=True, max_wall_clock_ms=NO_CLOCK))
    ops = {tuple(sorted(s.split("(")[0] for s in pl.operator_lineage)) for pl in r.plans}
    row["full"] = {
        "status": r.status, "solved": r.status == "GOAL_VERIFIED", "expansions": exp, "restart": rs, "plans": len(r.plans),
        "distinct_operator_multisets": len(ops), "answers": [dict(pl.answers) for pl in r.plans],
        "steps": [len(pl.presentation_graph.steps) for pl in r.plans], "aux": [pl.to_summary_dict()["auxiliary_count"] for pl in r.plans],
        "l0_l4": all(pl.verification_report.passed for pl in r.plans),
        "switch": (r.telemetry.get("policy_guidance") or {}).get("fallback_reason"),
    }
    return row


def _cluster_bootstrap(rows: list[dict[str, Any]], key: str, n: int = 2000) -> list[float] | None:
    """Mean paired delta, resampling structural fingerprints (problems sharing one are not independent)."""
    by: dict[str, list[float]] = {}
    for r in rows:
        if r.get(key) is not None:
            by.setdefault(r["fingerprint"] or r["problem_id"], []).append(r[key])
    groups = list(by.values())
    if not groups:
        return None
    rng = random.Random(11)
    ms = []
    for _ in range(n):
        s = [x for g in rng.choices(groups, k=len(groups)) for x in g]
        ms.append(statistics.fmean(s))
    ms.sort()
    return [round(ms[int(0.025 * n)], 3), round(ms[int(0.975 * n)], 3)]


def summarize_arm(rows: list[dict[str, Any]], base: list[dict[str, Any]] | None) -> dict[str, Any]:
    s: dict[str, Any] = {
        "problems": len(rows),
        "first_solved": sum(r["first"]["solved"] for r in rows),
        "first_expansions_total_all_problems": sum(r["first"]["expansions"] for r in rows),
        "first_restarts": sum(r["first"]["restart"] for r in rows),
        "tight_solved": {t: sum(r["tight"][t] for r in rows) for t in map(str, TIGHT)},
        "full_solved": sum(r["full"]["solved"] for r in rows),
        "full_expansions_total_all_problems": sum(r["full"]["expansions"] for r in rows),
        "full_restarts": sum(r["full"]["restart"] for r in rows),
        "full_plans_total": sum(r["full"]["plans"] for r in rows),
        "full_distinct_operator_multisets_total": sum(r["full"]["distinct_operator_multisets"] for r in rows),
        "l0_l4_all": all(r["full"]["l0_l4"] for r in rows),
    }
    if base is not None:
        b = {r["problem_id"]: r for r in base}
        from evaluate_independent_construction_v2 import same_value_v2

        def same(x: Any, y: Any) -> bool:
            return all(same_value_v2(str(x[q]), str(y.get(q))) for q in x)

        paired = []
        for r in rows:
            m = b[r["problem_id"]]
            paired.append({"problem_id": r["problem_id"], "fingerprint": r["fingerprint"], "family": r["family"],
                           "d_first": r["first"]["expansions"] - m["first"]["expansions"], "d_full": r["full"]["expansions"] - m["full"]["expansions"]})
        df = [x["d_first"] for x in paired]
        s["paired_vs_base"] = {
            "first_wins": sum(d < 0 for d in df), "first_ties": sum(d == 0 for d in df), "first_losses": sum(d > 0 for d in df),
            "first_mean_delta_all_problems": round(statistics.fmean(df), 3), "first_cluster_bootstrap95": _cluster_bootstrap(paired, "d_first"),
            "full_mean_delta_all_problems": round(statistics.fmean(x["d_full"] for x in paired), 3), "full_cluster_bootstrap95": _cluster_bootstrap(paired, "d_full"),
            "base_first_solved_arm_failed": sum(1 for r in rows if b[r["problem_id"]]["first"]["solved"] and not r["first"]["solved"]),
            "base_full_solved_arm_failed": sum(1 for r in rows if b[r["problem_id"]]["full"]["solved"] and not r["full"]["solved"]),
            "answer_mismatch": sum(1 for r in rows if r["first"]["answers"] and b[r["problem_id"]]["first"]["answers"] and not same(r["first"]["answers"], b[r["problem_id"]]["first"]["answers"]))
            + sum(1 for r in rows if r["full"]["answers"] and b[r["problem_id"]]["full"]["answers"] and not same(r["full"]["answers"][0], b[r["problem_id"]]["full"]["answers"][0])),
            "fewer_plans_than_base": sum(1 for r in rows if r["full"]["plans"] < b[r["problem_id"]]["full"]["plans"]),
            "per_family_first_delta": {f: sum(x["d_first"] for x in paired if x["family"] == f) for f in sorted({x["family"] for x in paired})},
        }
    return s


def cmd_arms(args: argparse.Namespace) -> None:
    out = Path(args.out)
    arms = json.loads(Path(args.arms).read_text(encoding="utf-8"))
    rows = load(out, args.splits)
    res: dict[str, Any] = {"splits": args.splits, "arms": arms, "results": {}}
    raw: dict[str, list[dict[str, Any]]] = {}
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        for name, arm in arms.items():
            raw[name] = list(ex.map(_arm_one, [(p, arm) for p in rows], chunksize=2))
    for name in arms:
        res["results"][name] = summarize_arm(raw[name], raw.get(args.base) if name != args.base else None)
        s = res["results"][name]
        pv = s.get("paired_vs_base") or {}
        print(f"{name:28s} first {s['first_solved']}/{s['problems']} exp {s['first_expansions_total_all_problems']} rs {s['first_restarts']} | tight {list(s['tight_solved'].values())} | full {s['full_solved']} exp {s['full_expansions_total_all_problems']} rs {s['full_restarts']} plans {s['full_plans_total']} | WTL {pv.get('first_wins')}/{pv.get('first_ties')}/{pv.get('first_losses')} {pv.get('first_cluster_bootstrap95')} full {pv.get('full_cluster_bootstrap95')} lostF {pv.get('base_first_solved_arm_failed')} lostFull {pv.get('base_full_solved_arm_failed')} mm {pv.get('answer_mismatch')} fewerPlans {pv.get('fewer_plans_than_base')}")
    if args.write:
        Path(args.write).write_text(json.dumps({**res, "rows": raw if args.keep_rows else None}, indent=1, ensure_ascii=False), encoding="utf-8")


def _timed_arms(out: Path, models: Path) -> dict[str, dict[str, Any]]:
    c = {"beta": 0.5, "first_plan_only": True, "stall": 20, "restart": False}
    return {
        "M0_legacy": {"optimized": False},
        "M0_optimized": {"optimized": True},
        "V2_Cstar_optimized": {"optimized": True, "model": str(models / "v2.json"), **c},
        "V3_Cstar_optimized": {"optimized": True, "model": str(models / "v3_s1.json"), **c},
    }


def cmd_timing(args: argparse.Namespace) -> None:
    """Interleaved, order-randomised repeated timing; product wall clock (2000 ms) kept; warm-up excluded."""
    out = Path(args.out)
    rows = load(out, args.splits)
    inputs = [(p["problem_id"], *planner_input(p)) for p in rows]
    arms = _timed_arms(out, out / "models")
    dp = DynamicConstructionPlanner(mode="v2")
    rng = random.Random(args.seed)
    samples: dict[str, dict[str, list[list[float]]]] = {a: {"first": [], "full": []} for a in arms}

    def once(arm: dict[str, Any], kind: str, fr: Any, goals: Any) -> float:
        b = budget(kind, optimized=arm["optimized"])
        t = time.perf_counter()
        run_arm(dp, fr, goals, arm, b)
        return (time.perf_counter() - t) * 1000.0

    for arm in arms.values():  # warm-up (imports, caches, artifact load), not recorded
        for _, fr, goals in inputs[:10]:
            once(arm, "first", fr, goals)
    order_log = []
    for rep in range(args.reps):
        for kind in ("first", "full"):
            names = list(arms)
            rng.shuffle(names)
            order_log.append({"rep": rep, "kind": kind, "order": names})
            for name in names:
                idx = list(range(len(inputs)))
                rng.shuffle(idx)
                samples[name][kind].append([once(arms[name], kind, inputs[i][1], inputs[i][2]) for i in idx])

    def pct(v: list[float], p: float) -> float:
        s = sorted(v)
        return s[min(len(s) - 1, int(round(p / 100 * (len(s) - 1))))]

    summ: dict[str, Any] = {}
    for name in arms:
        summ[name] = {}
        for kind in ("first", "full"):
            reps = samples[name][kind]
            per = [{"p50": pct(r, 50), "p95": pct(r, 95), "max": max(r), "total_s": sum(r) / 1000} for r in reps]
            summ[name][kind] = {m: {"median": round(statistics.median(x[m] for x in per), 3), "min": round(min(x[m] for x in per), 3), "max": round(max(x[m] for x in per), 3)} for m in ("p50", "p95", "max", "total_s")}
    base = summ["M0_optimized"]
    ratios = {name: {kind: {m: round(summ[name][kind][m]["median"] / base[kind][m]["median"], 3) for m in ("p50", "p95", "total_s")} for kind in ("first", "full")} for name in arms}
    rep = {"host": {"platform": sys.platform, "python": sys.version.split()[0], "cpu_count": os.cpu_count()}, "splits": args.splits, "problems": len(inputs), "reps": args.reps, "seed": args.seed, "warmup": "10 problems per arm, first-plan budget, excluded", "budgets": {"first": budget("first", optimized=False).to_dict(), "full": budget("full", optimized=False).to_dict(), "optimized_extras": OPT}, "order_log": order_log, "summary_ms": summ, "ratio_vs_M0_optimized_median": ratios}
    print(json.dumps({"summary_ms": summ, "ratio_vs_M0_optimized_median": ratios}, indent=1))
    if args.write:
        Path(args.write).write_text(json.dumps(rep, indent=1), encoding="utf-8")


def cmd_rss(args: argparse.Namespace) -> None:
    """One arm per process: peak RSS after a full-bundle pass over the split (run once per arm)."""
    out = Path(args.out)
    arm = _timed_arms(out, out / "models")[args.arm]
    rows = load(out, args.splits)
    dp = DynamicConstructionPlanner(mode="v2")
    before = CP._peak_rss_mb()
    for p in rows:
        fr, goals = planner_input(p)
        run_arm(dp, fr, goals, arm, budget("full", optimized=arm["optimized"]))
    print(json.dumps({"arm": args.arm, "peak_rss_mb_before": before, "peak_rss_mb_after": CP._peak_rss_mb()}))


def cmd_stress(args: argparse.Namespace) -> None:
    """Resource-guard stress, concurrency, timeout and recovery checks (legacy vs structural)."""
    out = Path(args.out)
    probs = CP.load_problems(out, "test2")
    heavy = sorted(probs, key=lambda p: (len(p["goal_specs"]), p["family"] != "F14_regular_hex_prism"), reverse=True)[:8]
    inputs = [planner_input(p) for p in heavy]
    dp = DynamicConstructionPlanner(mode="v2")
    rep: dict[str, Any] = {}
    fr, goals = inputs[0]
    # 1. each structural bound actually stops the search (fail closed), and the next request recovers
    for name, over in (("frontier", {"max_frontier_states": 3}), ("state_objects", {"max_state_objects": 20}), ("coordinate_bits", {"max_coordinate_bits": 1})):
        r = dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(**{**OPT, **over, "max_plans": 6, "max_wall_clock_ms": NO_CLOCK}))
        ok = dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(**OPT, max_wall_clock_ms=NO_CLOCK))
        rep[f"limit_{name}"] = {"status": r.status, "plans": len(r.plans), "detail": r.failure_detail, "violation": r.telemetry["structural_counters"]["violation"], "recovery_status": ok.status}
    # 2. explosion pressure: wide budgets on the heaviest problems; bounds hold, counters reported
    worst = {"max_frontier_seen": 0, "max_objects_seen": 0, "max_coordinate_bits_seen": 0}
    statuses = []
    for f, g in inputs:
        r = dp.plan(frame=f, goal_specs=g, budget=SearchBudget(**OPT, max_plans=50, max_expanded_states=2000, max_candidate_operators=5000, max_depth=12, max_wall_clock_ms=60000))
        statuses.append(r.status)
        for k in worst:
            worst[k] = max(worst[k], r.telemetry["structural_counters"][k])
    rep["explosion_pressure_8_heaviest_test2"] = {"statuses": statuses, "worst_counters": worst, "bounds": {"max_frontier_states": 600, "max_state_objects": 256, "max_coordinate_bits": 4096}}
    # 3. request deadline already passed ⇒ SEARCH_TIMEOUT, no fresh clock for the fallback
    r = P.plan_with_policy_fallback(dp, policy_guide=None, frame=fr, goal_specs=goals, budget=SearchBudget(**OPT), deadline=time.perf_counter() - 1.0)
    rep["expired_request_deadline"] = r.status
    # 4. concurrency: legacy tracemalloc vs structural, 4 threads, outputs vs sequential
    def conc(opt: bool) -> dict[str, Any]:
        b = SearchBudget(**(OPT if opt else {}), max_wall_clock_ms=NO_CLOCK)
        seq = [fingerprint(dp.plan(frame=f, goal_specs=g, budget=b)) for f, g in inputs[:4]]
        got: dict[int, Any] = {}
        tel: dict[int, Any] = {}

        def work(i: int) -> None:
            res = DynamicConstructionPlanner(mode="v2").plan(frame=inputs[i][0], goal_specs=inputs[i][1], budget=b)
            got[i], tel[i] = fingerprint(res), res.telemetry

        blind = 0
        mismatch = 0
        for _ in range(3):
            th = [threading.Thread(target=work, args=(i,)) for i in range(4)]
            [t.start() for t in th]
            [t.join() for t in th]
            mismatch += sum(got[i] != seq[i] for i in range(4))
            if not opt:
                blind += sum(1 for i in range(4) if (tel[i].get("peak_memory_kib") or 0) == 0)
        return {"rounds": 3, "threads": 4, "output_mismatch_vs_sequential": mismatch, **({"searches_with_blind_memory_guard": blind} if not opt else {"global_state": "none"})}

    rep["concurrency_legacy_tracemalloc"] = conc(False)
    rep["concurrency_structural"] = conc(True)
    tracemalloc.start()
    dp.plan(frame=fr, goal_specs=goals, budget=SearchBudget(**OPT, max_wall_clock_ms=NO_CLOCK))
    rep["structural_leaves_external_tracing_running"] = tracemalloc.is_tracing()
    tracemalloc.stop()
    # 5. repeated requests: RSS growth over 200 structural searches
    r0 = CP._peak_rss_mb()
    for i in range(200):
        f, g = inputs[i % len(inputs)]
        dp.plan(frame=f, goal_specs=g, budget=SearchBudget(**OPT, max_wall_clock_ms=NO_CLOCK))
    rep["repeated_200_requests_peak_rss_mb"] = {"before": r0, "after": CP._peak_rss_mb()}
    print(json.dumps(rep, indent=1, ensure_ascii=False))
    if args.write:
        Path(args.write).write_text(json.dumps(rep, indent=1, ensure_ascii=False), encoding="utf-8")


class _ArmPlanner:
    """Duck-typed planner for evaluate_session2_construction._eval_suite (oracle-scored exposed suites)."""

    def __init__(self, mode: str, arm: dict[str, Any]) -> None:
        self.inner, self.arm = DynamicConstructionPlanner(mode=mode), arm

    def plan(self, *, frame: Any, goal_specs: Any, budget: SearchBudget) -> Any:
        from dataclasses import replace

        b = replace(budget, **OPT) if self.arm.get("optimized") else budget
        return run_arm(self.inner, frame, goal_specs, self.arm, b)[0]


def cmd_exposed(args: argparse.Namespace) -> None:
    import evaluate_session2_construction as S2

    out = Path(args.out)
    arms = _timed_arms(out, out / "models")
    v1 = [{"case_id": c["case_id"], "category": c.get("category"), "problem_text": c["problem_text"], "full_problem_text": c["full_problem_text"], "solid_spec": c["solid_spec"], "chart_premises": c["chart_premises"], "pending": S2._convert_pending(c["pending"]), "goal_specs": (S2._convert_goal(c["goal_spec"]),), "expected_status": c["expected_status"], "oracle_answers": {"q1": c["independent_oracle"]} if c["independent_oracle"] is not None else None, "min_expected_plans": int(c.get("min_expected_plans") or 1)} for c in S2.E1.build_benchmark_cases()]
    v2 = [{"case_id": c["case_id"], "category": c["family"], "problem_text": c["problem_text"], "full_problem_text": c["full_problem_text"], "solid_spec": c["solid_spec"], "chart_premises": c["chart_premises"], "pending": S2._convert_pending(c["pending"]), "goal_specs": (S2._convert_goal(c["goal_spec"]),), "expected_status": c["expected_status"], "oracle_answers": {"q1": c["independent_oracle"]} if c["independent_oracle"] is not None else None, "min_expected_plans": c["min_expected_plans"]} for c in S2.E2.build_independent_holdout_cases()]
    s2 = S2.build_prospective_s2_cases()
    rep: dict[str, Any] = {}
    for name in args.arms:
        rep[name] = {}
        for suite, rows, mode in (("exposed_v1_benchmark_mode_v1", v1, "v1"), ("exposed_v1_benchmark_mode_v2", v1, "v2"), ("exposed_v2_holdout", v2, "v2"), ("prospective_s2_benchmark", s2, "v2")):
            summ, res = S2._eval_suite(suite, rows, _ArmPlanner(mode, arms[name]), SearchBudget())
            rep[name][suite] = {"passed": summ["passed"], "total": summ["total"], "failed": [r["case_id"] for r in res if not r["passed"]], "p50_ms": summ["latency_p50_ms"], "p95_ms": summ["latency_p95_ms"]}
            print(name, suite, summ["passed"], "/", summ["total"], "p50", summ["latency_p50_ms"], "p95", summ["latency_p95_ms"])
    if args.write:
        Path(args.write).write_text(json.dumps(rep, indent=1), encoding="utf-8")


def cmd_profile(args: argparse.Namespace) -> None:
    """cProfile cost breakdown of full multi-plan search (instrumented; NOT a latency benchmark)."""
    import cProfile
    import pstats

    import app.simulation.construction.planner as PL

    out = Path(args.out)
    inputs = [planner_input(p) for p in load(out, args.splits)]
    rep: dict[str, Any] = {"note": "cumulative seconds under cProfile; profiler overhead included; tracemalloc cost is invisible to cProfile (C-level hook) and is measured by timing instead"}
    for label, optimized in (("legacy_engine_tracemalloc_stubbed", False), ("optimized_engine", True)):
        real_tm, real_v = PL.tracemalloc, PL.verify_full_proof_and_scene
        calls = {"n": 0}

        def counted(*a: Any, **k: Any) -> Any:
            calls["n"] += 1
            return real_v(*a, **k)

        class _NoTrace:
            start = staticmethod(lambda: None)
            stop = staticmethod(lambda: None)
            get_traced_memory = staticmethod(lambda: (0, 0))

        PL.verify_full_proof_and_scene = counted
        if not optimized:
            PL.tracemalloc = _NoTrace  # type: ignore[assignment]
        pr = cProfile.Profile()
        plans = 0
        try:
            pr.enable()
            for fr, g in inputs:
                plans += len(DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=g, budget=budget("full", optimized=optimized, max_wall_clock_ms=NO_CLOCK)).plans)
            pr.disable()
        finally:
            PL.tracemalloc, PL.verify_full_proof_and_scene = real_tm, real_v
        want = {"plan", "_apply_candidate_step", "execute_operator", "verify_full_proof_and_scene", "materialize_proof_graph_from_state", "evaluate_goal_if_witnessed", "_generate_candidates", "canonical_state_signature", "_compute_heuristic", "project_to_presentation_graph", "heappush", "heappop", "_max_fraction_bits"}
        agg: dict[str, float] = {}
        for (fn, _, name), (_, _, _, ct, _) in pstats.Stats(pr).stats.items():
            if name in want and ("construction" in fn or name in ("heappush", "heappop")):
                agg[name] = agg.get(name, 0.0) + ct
        rep[label] = {"problems": len(inputs), "served_plans": plans, "solution_replays_L0_L4": calls["n"], "cumulative_s": {k: round(v, 3) for k, v in sorted(agg.items(), key=lambda kv: -kv[1])}}
    print(json.dumps(rep, indent=1))
    if args.write:
        Path(args.write).write_text(json.dumps(rep, indent=1), encoding="utf-8")


def cmd_report(args: argparse.Namespace) -> None:
    """Write run-directory evidence JSON from measured receipts under --out/eval (no hand-copied numbers)."""
    import hashlib

    out, run = Path(args.out), Path(args.run_dir)
    ev = out / "eval"

    def j(name: str) -> Any:
        return json.loads((ev / name).read_text(encoding="utf-8"))

    def w(name: str, obj: Any) -> None:
        txt = json.dumps(obj, indent=1, ensure_ascii=False)
        for raw in (str(out.resolve()), str(out), str(out).replace("\\", "/")):
            txt = txt.replace(json.dumps(raw)[1:-1], "%LOCALAPPDATA%/axo-slm/model2-policy").replace(raw, "%LOCALAPPDATA%/axo-slm/model2-policy")
        (run / name).write_text(txt + "\n", encoding="utf-8")

    common = {"measurement_class": "INTERNAL_PROSPECTIVE", "external_ai_calls": 0, "allow_live_ai": "0", "scripts": ["backend/scripts/construction_search_benchmark.py", "backend/scripts/construction_policy_pipeline.py"], "data_root": "%LOCALAPPDATA%/axo-slm/model2-policy (outside git)"}
    eq_all, eq_t2 = j("v3_equivalence.json"), j("v3_equivalence_test2.json")
    w("PLANNER_PERFORMANCE_ROOT_CAUSE_REPORT.json", {**common, "profile_full_multiplan_test_split": j("v3_profile.json"), "tracemalloc_cost": "see MODEL2_END_TO_END_PERFORMANCE_REPORT.json (M0_legacy vs M0_optimized) and ../trainable-construction-policy/perf_run*.json diagnostic", "legacy_peak_traced_kib_max_508_problems": eq_all["legacy_max_peak_traced_kib"]})
    w("SEARCH_ENGINE_OPTIMIZATION_REPORT.json", {**common, "candidates": OPT, "equivalence_508_train_dev_test_exposed": {k: v for k, v in eq_all.items() if k != "non_identical"}, "equivalence_test2": {k: v for k, v in eq_t2.items() if k != "non_identical"}, "non_identical_problems": eq_all["non_identical"] + eq_t2["non_identical"], "exposed_oracle_suites": j("v3_exposed.json")})
    dev2, old = j("v3_arms_dev2.json"), j("v3_arms_oldtest.json")
    w("SEARCH_CONTROLLER_FALLBACK_AND_MULTIPLAN_REPORT.json", {**common, "merges": ["FALLBACK_BUDGET_AND_REUSE_REPORT.json", "MULTIPLAN_SEARCH_EFFICIENCY_REPORT.json"], "selection_split": "dev2", "arms": dev2["arms"], "dev2_results": dev2["results"], "old_exposed_test_results": old["results"], "selected_controller": {"first_plan_only": True, "stall": 20, "restart": False, "beta": 0.5}, "notes": ["first_expansions_total_all_problems counts every problem incl. unsolved ones; restarts add the guided phase", "fallback F1 (shared request deadline) is implemented (plan_with_policy_fallback(share_deadline=True)); F2 safe continuation = controller stall switch (same search, frontier re-keyed to M0); F3 verified work reuse = per-search operator cache (applies to every arm)", "distinct_operator_multisets counts plans whose operator multisets differ; plan footprint dedup already removes same-strategy duplicates"]})
    fa = j("dev2__failure_analysis__v2.json")
    w("MODEL2_V3_FAILURE_ATTRIBUTION.json", {**common, **fa})
    cpath = out / "datasets" / "corrections_v2.json"
    cg = json.loads(cpath.read_text(encoding="utf-8"))["groups"]
    ctl = json.loads((out / "datasets" / "control_v3.json").read_text(encoding="utf-8"))["groups"]
    w("MODEL2_V3_CORRECTIVE_DATASET_MANIFEST.json", {**common, "corrections": {"name": "corrections_v2", "sha256": hashlib.sha256(cpath.read_bytes()).hexdigest(), "states": len(cg), "problems": len({g["problem_id"] for g in cg}), "families": dict(__import__("collections").Counter(g["family"] for g in cg)), "classes": fa["taxonomy"], "relabelled_longer_continuations": sum(1 for g in cg for c in g["candidates"] if c.get("relabel_reason")), "no_verified_correction": fa["problems_with_failure_signal_but_NO_VERIFIED_CORRECTION"], "source_model": fa["model"], "provenance": "verified_correction; labels from the union of M0 + V2 bounded search trees on dev2"}, "data_matched_control": {"name": "control_v3", "sha256": hashlib.sha256((out / "datasets" / "control_v3.json").read_bytes()).hexdigest(), "states": len(ctl), "families": dict(__import__("collections").Counter(g["family"] for g in ctl)), "overlap_with_corrections_state_sigs": len({g["state_sig"] for g in ctl} & {g["state_sig"] for g in cg}), "selection": "uniform seeded sample of rankable dev2 states, stratified to the corrections' family counts; not selected by V2 errors"}, "frozen_test2_used": False})
    reg = []
    for v in ("v1", "v2", "v2_ctg", "v2_datactl", "v2_negated", "v3_s1", "v3_s2", "v3_s3", "v3ctl_s1", "v3ctl_s2", "v3ctl_s3", "v3_ctg", "g_handcrafted"):
        mp = out / "models" / f"{v}.json"
        art = json.loads(mp.read_text(encoding="utf-8"))
        tr = out / "models" / f"{v}.training_report.json"
        trd = json.loads(tr.read_text(encoding="utf-8")) if tr.exists() else None
        reg.append({"model_id": art["model_id"], "model_version": art["model_version"], "parent_model": art.get("parent_model"), "architecture": art["architecture"], "parameter_count": art.get("parameter_count"), "weights_sha256": art["weights_sha256"], "file_sha256": hashlib.sha256(mp.read_bytes()).hexdigest(), "file_bytes": mp.stat().st_size, "path": f"models/{v}.json", "training_dataset_sha256": art["training_dataset_sha256"], "feature_schema": art["feature_schema"], "operator_contract": art["operator_contract"], "training_config": art["training_config"], "train_seconds": (trd or {}).get("grid", [{}])[0].get("train_seconds"), "train_metrics": (trd or {}).get("grid", [{}])[0].get("train_metrics"), "final_train_loss": ((trd or {}).get("grid", [{}])[0].get("curve") or [{}])[-1].get("train_loss")})
    status = {"v1": "SUPERSEDED", "v2": "RETAINED_REFERENCE", "v2_ctg": "ABLATION", "v2_datactl": "ABLATION", "v2_negated": "TEST_FIXTURE", "v3_s1": args.v3_status, "v3_s2": "SEED_STABILITY_ONLY", "v3_s3": "SEED_STABILITY_ONLY", "v3ctl_s1": "CONTROL", "v3ctl_s2": "CONTROL", "v3ctl_s3": "CONTROL", "v3_ctg": "SECONDARY_ABLATION_NOT_A_CANDIDATE", "g_handcrafted": "DETERMINISTIC_BASELINE_ARM_G"}
    w("MODEL2_VERSION_REGISTRY.json", {"schema_version": "model2-version-registry/2", "supersedes": "../trainable-construction-policy/MODEL2_VERSION_REGISTRY.json (unchanged)", "promotion_status": status, "rollback": "AXO_MODEL2_ADVISOR_MODE=off (default) or pin AXO_MODEL2_POLICY_PATH/SHA256 to v2; no artifact is ever overwritten", "reproduction": ["construction_policy_pipeline.py generate --seed 20261127 --per-family 40 --splits dev2 test2", "collect --split dev2 ; collect --split dev2 --arm models/v2.json --beta 0.5", "evaluate --split dev2 ; evaluate --split dev2 --arm models/v2.json --beta 0.5", "dataset --name dev2_labels --sources dev2__m0 dev2__v2", "corrections --split dev2 --model models/v2.json --eval-tag v2_b0.5 --sources dev2__m0 dev2__v2 --name corrections_v2", "sample --source dev2_labels --name control_v3 --match corrections_v2", "merge --name train_v3 --parts train_v2 corrections_v2 ; merge --name train_v3_control --parts train_v2 control_v3", "train --dataset train_v3 --version v3_s1 --parent v2 --hidden 0 --lr 0.003 --seed 1 (seeds 2,3; control likewise)"], "models": reg})
    t2 = j("v3_arms_test2.json")
    w("OPTIMIZED_PLANNER_PAIRED_BENCHMARK.json", {**common, "merges": ["MODEL2_V3_ERROR_DRIVEN_LEARNING_COMPARISON.json"], "split": "test2 (frozen prospective, opened once for these arms)", "arms": t2["arms"], "results": t2["results"], "isolated_policy_metrics": j("v3_isolated.json")})
    w("MODEL2_END_TO_END_PERFORMANCE_REPORT.json", {**common, "timing_preregistered_run": j("v3_timing_test2.json"), "timing_after_feature_fix_deviation": j("v3_timing_test2_after_feature_fix.json"), "peak_rss_mb_per_arm_separate_process": j("v3_rss.json"), "exposed_suites_latency_ms": j("v3_exposed.json")})
    w("RESOURCE_AND_CONCURRENCY_REGRESSION.json", {**common, **j("v3_stress.json")})
    print("wrote", run)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(CP.DEFAULT_OUT))
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("equivalence")
    e.add_argument("--splits", nargs="+", default=["train", "dev", "test", "exposed"])
    e.add_argument("--workers", type=int, default=6)
    e.add_argument("--write")
    a = sub.add_parser("arms")
    a.add_argument("--arms", required=True, help="JSON file {name: {model, beta, first_plan_only, stall, restart}}")
    a.add_argument("--splits", nargs="+", required=True)
    a.add_argument("--base", default="M0")
    a.add_argument("--workers", type=int, default=6)
    a.add_argument("--keep-rows", action="store_true")
    a.add_argument("--write")
    t = sub.add_parser("timing")
    t.add_argument("--splits", nargs="+", default=["test2"])
    t.add_argument("--reps", type=int, default=5)
    t.add_argument("--seed", type=int, default=7)
    t.add_argument("--write")
    r = sub.add_parser("rss")
    r.add_argument("--arm", required=True)
    r.add_argument("--splits", nargs="+", default=["test2"])
    s = sub.add_parser("stress")
    s.add_argument("--write")
    x = sub.add_parser("exposed")
    x.add_argument("--arms", nargs="+", default=["M0_legacy", "M0_optimized", "V3_Cstar_optimized"])
    x.add_argument("--write")
    pr = sub.add_parser("profile")
    pr.add_argument("--splits", nargs="+", default=["test"])
    pr.add_argument("--write")
    rp = sub.add_parser("report")
    rp.add_argument("--run-dir", required=True)
    rp.add_argument("--v3-status", required=True)
    args = ap.parse_args()
    {"report": cmd_report, "profile": cmd_profile, "exposed": cmd_exposed, "equivalence": cmd_equivalence, "arms": cmd_arms, "timing": cmd_timing, "rss": cmd_rss, "stress": cmd_stress}[args.cmd](args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
