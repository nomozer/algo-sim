# -*- coding: utf-8 -*-
"""Cycle 3 Runtime Protocol Tests: Separated p95 vs Mean Paired Cluster Bootstrap,
Contention Honesty Guard, Cancellation & Recovery, Thread Safety, and Zero Path Leaks.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification"
TOOLS_DIR = (Path(__file__).resolve().parents[3] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools")
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import run_cicesq_cycle3_runtime_win32 as C3W  # noqa: E402
from app.simulation.construction import operators as OP, policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import InitialGeometryFrame  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as SEC  # noqa: E402

FORBIDDEN_PATH_TOKENS = ("D:\\Documents", "D:/Documents", "C:\\Users", "C:/Users", "D:\\tmp", "D:/tmp")


def test_separated_cluster_bootstrap_never_conflates_p95_with_mean() -> None:
    # Build 20 clusters: 18 clusters where candidate is 0.8x faster, and 2 heavy-tail clusters where candidate is 2.2x slower!
    # Therefore mean_ratio < 1.00 while p95_ratio >> 1.20 — separated estimands MUST expose that p95 regression.
    cand: dict[str, list[float]] = {}
    base: dict[str, list[float]] = {}
    for i in range(18):
        cand[f"c_{i:02d}"] = [8.0, 8.2, 7.9, 8.1, 8.0]
        base[f"c_{i:02d}"] = [10.0, 10.1, 9.9, 10.0, 10.0]
    for i in (18, 19):
        cand[f"c_{i:02d}"] = [22.0, 23.0, 22.5, 22.0, 22.5]
        base[f"c_{i:02d}"] = [10.0, 10.0, 10.2, 9.8, 10.0]

    res = C3W.compute_separated_cluster_bootstrap(cand, base, seed=20261205, n_boot=1000)
    assert res["clusters"] == 20
    assert res["samples_per_arm"] == 100
    assert res["mean_ratio"] < 1.0
    assert res["p95_ratio"] > 1.5
    assert res["p95_paired_ci_95"] != res["mean_paired_ci_95"]
    assert res["p95_paired_ci_95"][0] <= res["p95_ratio"] <= res["p95_paired_ci_95"][1]


def test_cancellation_timeout_recovery_and_concurrent_search_isolation() -> None:
    m_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    pts = {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(3)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(2), Fraction(2), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(2), Fraction(0))}
    poly = SEC.Polyhedron((pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]), ((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)))
    fr = InitialGeometryFrame(case_id="c3_conc", problem_text="Cho chóp S.ABCD.", length_unit="a", chart_metric=m_id, chart_metric_strs=m_s, points=pts, lines={}, segments={}, planes={}, polyhedron=poly, given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=())
    gs = (OP.GoalSpec("distance_point_plane", {"point": "C", "plane": ["S", "A", "B"]}, "a"),)

    planner = DynamicConstructionPlanner(mode="v2")
    bd_to = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=0.001, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    r_to = planner.plan(frame=fr, goal_specs=gs, budget=bd_to)
    assert r_to.status != "GOAL_VERIFIED"

    bd_ok = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    r_rec = planner.plan(frame=fr, goal_specs=gs, budget=bd_ok)
    assert r_rec.status == "GOAL_VERIFIED" and len(r_rec.plans) >= 1

    # 4-worker thread safety
    pol = P.load_policy_artifact(REPO_ROOT / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)

    def _job(_idx: int) -> tuple[str, str]:
        lp = DynamicConstructionPlanner(mode="v2")
        g = P.PolicyGuide(policy=pol, beta=0.75, first_plan_only=False, enforce_trained_domain_guard=False)
        r = P.plan_with_policy_fallback(lp, policy_guide=g, frame=fr, goal_specs=gs, budget=bd_ok)
        return r.status, str(r.plans[0].answer)

    with ThreadPoolExecutor(max_workers=4) as ex:
        outs = list(ex.map(_job, range(4)))
    assert all(st == "GOAL_VERIFIED" for st, _ in outs)
    assert len({ans for _, ans in outs}) == 1


def test_runtime_receipts_zero_path_leaks_and_honest_verdict_schema() -> None:
    prof_p = RUN_DIR / "runtime_receipts/cycle3_12milestone_profiling_and_replay_cache_audit.json"
    assert prof_p.is_file()
    txt = prof_p.read_text(encoding="utf-8")
    for tok in FORBIDDEN_PATH_TOKENS:
        assert tok not in txt
    prof = json.loads(txt)
    assert len(prof["milestones_12"]) == 12

    final_p = RUN_DIR / "FINAL_MATCHED_RUNTIME_QUALIFICATION.json"
    if final_p.is_file():
        ftxt = final_p.read_text(encoding="utf-8")
        for tok in FORBIDDEN_PATH_TOKENS:
            assert tok not in ftxt
        fdoc = json.loads(ftxt)
        assert fdoc["overall_runtime_qualification_verdict"] in (
            "RUNTIME_NON_INFERIORITY_QUALIFIED_WIN32_AND_DOCKER",
            "RUNTIME_NON_INFERIORITY_INCONCLUSIVE",
            "RUNTIME_LATENCY_REGRESSION",
        )
        m4_3 = fdoc["win32_qualification"]["historical_m4_workload"]["max_plans_3"]["unified_rel98_consolidated"]["vs_baseline_all_cases"]
        assert "p95_paired_ci_95" in m4_3 and "mean_paired_ci_95" in m4_3
