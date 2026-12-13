# -*- coding: utf-8 -*-
"""CIRC Cycle 2 — opt-in deterministic Model 2 per-call budget (`PolicyGuide.timeout_mode`).

The shipped default (`wall_clock`, max_call_ms=50) is unchanged. CIRC observed that the only POLICY_TIMEOUT in seven
instrumented passes over the regression pools was a 59 ms generation-2 GC pause inside a ~1 ms policy call, so the
opt-in `work_units` mode bounds each call by a deterministic work count instead of wall time.
"""
from __future__ import annotations

import copy
from fractions import Fraction
import math
import time

import pytest

from app.simulation.construction import operators as OP, policy as P
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.state import InitialGeometryFrame
from app.simulation.geometry import exact as E, metric as M, section as SEC
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _square_pyramid() -> tuple[InitialGeometryFrame, tuple[OP.GoalSpec, ...]]:
    m_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(3)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(2), Fraction(2), Fraction(0)),
        "D": E.Vec3(Fraction(0), Fraction(2), Fraction(0)),
    }
    poly = SEC.Polyhedron((pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]), ((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)))
    fr = InitialGeometryFrame(case_id="circ_budget", problem_text="Cho chóp S.ABCD.", length_unit="a", chart_metric=m_id, chart_metric_strs=m_s,
                              points=pts, lines={}, segments={}, planes={}, polyhedron=poly, given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=())
    return fr, (OP.GoalSpec("distance_point_plane", {"point": "C", "plane": ["S", "A", "B"]}, "a"),)


@pytest.fixture(scope="module")
def rel98():
    return P.load_policy_artifact(BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)


class _SlowPolicy:
    """Delegates to a real policy but sleeps inside `score` (stands in for a GC pause / scheduler stall)."""

    def __init__(self, inner, delay_s: float) -> None:
        self._inner = inner
        self._delay = delay_s

    def __getattr__(self, name):
        return getattr(self._inner, name)

    def score(self, feats):
        time.sleep(self._delay)
        return self._inner.score(feats)


def _footprints(res) -> list[str]:
    from app.simulation.construction.planner import _plan_footprint

    return [_plan_footprint(p.proof_graph) for p in res.plans]


def test_default_mode_is_unchanged_wall_clock(rel98) -> None:
    g = P.PolicyGuide(policy=rel98, beta=0.75)
    assert g.timeout_mode == "wall_clock" and g.max_call_ms == 50.0
    fr, gs = _square_pyramid()
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=g)
    assert res.status == "GOAL_VERIFIED"
    tel = g.telemetry()
    assert "timeout_mode" not in tel and "max_call_work_units" not in tel  # shipped telemetry shape unchanged
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped" and P.DEFAULT_SEARCH_ENGINE == "optimized"


def test_wall_clock_mode_times_out_on_a_stall_but_work_units_mode_does_not(rel98) -> None:
    fr, gs = _square_pyramid()
    planner = DynamicConstructionPlanner(mode="v2")
    ref_g = P.PolicyGuide(policy=rel98, beta=0.75, max_call_ms=60000.0)
    ref = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=ref_g)
    assert ref_g.disabled_reason is None and ref_g.calls >= 1

    wall = P.PolicyGuide(policy=_SlowPolicy(rel98, 0.06), beta=0.75)
    r_wall = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=wall)
    assert wall.disabled_reason == "POLICY_TIMEOUT"  # the shipped rule: one slow call disables guidance
    assert r_wall.status == "GOAL_VERIFIED"  # fail-closed to M0 order, still solved

    work = P.PolicyGuide(policy=_SlowPolicy(rel98, 0.06), beta=0.75, timeout_mode="work_units")
    r_work = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3, max_wall_clock_ms=60000.0), policy_guide=work)
    assert work.disabled_reason is None and work.timeout_basis is None
    assert _footprints(r_work) == _footprints(ref)  # stall-invariant: identical to the deterministic reference
    tel = work.telemetry()
    assert tel["timeout_mode"] == "work_units" and 0 < tel["max_call_work_units_seen"] <= tel["max_call_work_units"]


def test_work_unit_budget_exceeded_fails_closed_to_m0(rel98) -> None:
    fr, gs = _square_pyramid()
    planner = DynamicConstructionPlanner(mode="v2")
    m0 = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=None)
    g = P.PolicyGuide(policy=rel98, beta=0.75, timeout_mode="work_units", max_call_work_units=0)
    res = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=g)
    assert g.disabled_reason == "POLICY_TIMEOUT" and g.timeout_basis == "work_units"
    assert res.status == "GOAL_VERIFIED" and m0.status == "GOAL_VERIFIED"


def test_wall_and_work_mode_keeps_a_wall_ceiling(rel98) -> None:
    fr, gs = _square_pyramid()
    g = P.PolicyGuide(policy=_SlowPolicy(rel98, 0.03), beta=0.75, timeout_mode="wall_and_work_units", max_call_ms=10.0)
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=g)
    assert g.disabled_reason == "POLICY_TIMEOUT" and g.timeout_basis == "wall_clock" and res.status == "GOAL_VERIFIED"


def test_invalid_timeout_mode_fails_closed(rel98) -> None:
    fr, gs = _square_pyramid()
    g = P.PolicyGuide(policy=rel98, beta=0.75, timeout_mode="bogus")
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=g)
    assert g.disabled_reason == "POLICY_TIMEOUT" and g.timeout_basis == "INVALID_TIMEOUT_MODE" and res.status == "GOAL_VERIFIED"


def test_runtime_faults_still_fall_back_under_work_units_mode(rel98) -> None:
    """Faults 7-9 of the CICESQ nine-fault suite (the guide-level ones) re-run with timeout_mode='work_units'."""
    fr, gs = _square_pyramid()
    planner = DynamicConstructionPlanner(mode="v2")
    nan_art = copy.deepcopy(rel98.artifact)
    nan_art["weights"]["b"] = math.nan
    g_nan = P.PolicyGuide(policy=P.ConstructionPolicy(artifact=nan_art, file_sha256="nan_test"), beta=0.75, max_failures=1, skip_single_candidate=False, timeout_mode="work_units")
    r7 = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=g_nan)
    assert r7.status == "GOAL_VERIFIED" and g_nan.disabled_reason == "NON_FINITE_SCORES"

    g_skip = P.PolicyGuide(policy=rel98, beta=0.75, skip_single_candidate=True, confidence_min_margin=999.0, calibrated_adaptive_gate=True, timeout_mode="work_units")
    r8 = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3), policy_guide=g_skip)
    assert r8.status == "GOAL_VERIFIED" and g_skip.skipped_calls > 0 and "policy_fallback" not in r8.telemetry

    class _ExhaustPlanner:
        def plan(self, **kw):
            from app.simulation.construction.planner import DynamicPlannerResult

            if kw.get("policy_guide") is not None:
                return DynamicPlannerResult(planner_version="v2", status="NO_PLAN_FOUND_WITHIN_BUDGET", case_id="c", plans=(), failure_code="NO_PLAN_FOUND_WITHIN_BUDGET", failure_detail="exhausted", telemetry={"expanded_states": 5})
            return DynamicConstructionPlanner(mode="v2").plan(frame=kw["frame"], goal_specs=kw["goal_specs"], budget=kw["budget"])

    g_ok = P.PolicyGuide(policy=rel98, beta=0.75, timeout_mode="work_units")
    r9 = P.plan_with_policy_fallback(_ExhaustPlanner(), policy_guide=g_ok, frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1))
    assert r9.status == "GOAL_VERIFIED" and r9.telemetry["policy_fallback"]["reason"] == "GUIDED_SEARCH_EXHAUSTED_BUDGET"
