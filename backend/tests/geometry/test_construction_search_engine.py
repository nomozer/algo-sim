# -*- coding: utf-8 -*-
"""Session 2 search-engine candidates: structural guard, operator reuse, duplicate-plan skip, deadline, controller."""
from __future__ import annotations

import json
import sys
import threading
import time
import tracemalloc
from fractions import Fraction
from pathlib import Path

import pytest

from app.simulation.construction import policy as P
from app.simulation.construction import planner as PL
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, _max_fraction_bits
from app.simulation.geometry import exact as E

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_construction_policy import GOALS, _artifact, _frame, _Scored, _write  # noqa: E402

OPT = dict(P.OPTIMIZED_SEARCH_FLAGS)


def _fp(res):
    return (res.status, res.failure_code, res.telemetry["expanded_states"], [(dict(p.answers), p.operator_lineage, p.score_tuple) for p in res.plans])


def test_legacy_budget_dict_is_unchanged_and_optimized_extras_are_additive():
    # Depth 8 → 9: the plan that locates its foot needs nine moves when no edge of the plane lies in the base.
    assert SearchBudget().to_dict() == {"max_depth": 9, "max_expanded_states": 250, "max_graph_nodes": 96, "max_candidate_operators": 600, "max_wall_clock_ms": 2000.0, "max_memory_mb": 128.0, "max_plans": 3}
    assert set(SearchBudget(**OPT).to_dict()) - set(SearchBudget().to_dict()) == set(OPT)


@pytest.mark.parametrize("goal", GOALS, ids=[g.goal_kind for g in GOALS])
@pytest.mark.parametrize("max_plans", [1, 3, 6])
def test_optimized_engine_is_output_identical_to_legacy(goal, max_plans):
    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    a = dp.plan(frame=fr, goal_specs=(goal,), budget=SearchBudget(max_plans=max_plans, max_wall_clock_ms=1e9))
    b = dp.plan(frame=fr, goal_specs=(goal,), budget=SearchBudget(max_plans=max_plans, max_wall_clock_ms=1e9, **OPT))
    assert _fp(a) == _fp(b)
    assert b.telemetry["resource_guard"] == "structural" and b.telemetry["peak_memory_kib"] is None
    assert all(p.verification_report.passed for p in b.plans)


def test_operator_cache_is_per_search_and_replays_kernel_errors(monkeypatch):
    calls = []
    real = PL.execute_operator

    def spy(op, inputs, params, metric):
        calls.append(op)
        if op == "op.connect_segment":
            raise PL.VerificationError("DEGENERATE_COINCIDENT_POINTS", "L1", "injected")
        return real(op, inputs, params, metric)

    monkeypatch.setattr(PL, "execute_operator", spy)
    fr = _frame()
    cache: dict = {}
    st = PL.make_initial_search_state(fr)
    pts = [oid for oid, o in st.objects.items() if o.object_kind == "point3"][:2]
    for _ in range(3):
        with pytest.raises(PL.VerificationError):
            PL._apply_candidate_step(st, fr, operator_id="op.connect_segment", input_id_map={"a": pts[0], "b": pts[1]}, output_label_overrides=None, params={}, pending_resolved_id=None, origin="AUXILIARY_CONSTRUCTION", learner_hint="x", step_seq=0, op_cache=cache)
    assert calls.count("op.connect_segment") == 1 and cache["__hits__"] == 2
    # a fresh search gets a fresh cache: nothing leaks across requests
    DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9, **OPT))
    assert cache["__hits__"] == 2


@pytest.mark.parametrize("over, frag", [({"max_frontier_states": 1}, "frontier"), ({"max_state_objects": 5}, "state objects"), ({"max_coordinate_bits": 1}, "initial exact input")])
def test_structural_bounds_fail_closed_and_next_request_recovers(over, frag):
    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    r = dp.plan(frame=fr, goal_specs=(GOALS[1],), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9, **{**OPT, **over}))
    assert r.status == "SEARCH_RESOURCE_LIMIT" and frag in r.failure_detail and not r.plans
    ok = dp.plan(frame=fr, goal_specs=(GOALS[1],), budget=SearchBudget(max_wall_clock_ms=1e9, **OPT))
    assert ok.status == "GOAL_VERIFIED"


@pytest.mark.parametrize("over, frag", [({"max_state_objects": 3}, "initial state objects"), ({"max_coordinate_bits": 1}, "initial exact input")])
def test_structural_guard_checks_the_initial_state_before_any_operator(over, frag):
    """Client-supplied facts build the initial state; R1 must bound it before the first operator runs."""
    r = DynamicConstructionPlanner(mode="v2").plan(frame=_frame(), goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9, **{**OPT, **over}))
    assert r.status == "SEARCH_RESOURCE_LIMIT" and frag in r.failure_detail and not r.plans
    assert r.telemetry["candidate_operators_evaluated"] == 0 and r.telemetry["expanded_states"] == 0


def test_structural_guard_refuses_an_oversized_exact_input():
    from test_construction_policy import PREMS, SOLID, TEXT

    from app.simulation.construction.state import build_initial_frame

    big = "1" + "0" * 1300  # a ~4320-bit length; the Gram metric stores its square (~8637 bits) > 4096
    prems = [dict(p, value=f"{big}a", quotes=[f"SA = {big}a"]) if p["id"] == "p4" else p for p in PREMS]
    fr = build_initial_frame(case_id="big", problem_text=TEXT.replace("SA = 4a", f"SA = {big}a"), solid_spec=SOLID, chart_premises=prems, pending_constructions=[], length_unit="a")
    assert fr.error_code is None, fr.error_detail
    r = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9, **OPT))
    assert r.status == "SEARCH_RESOURCE_LIMIT" and "initial exact input" in r.failure_detail
    assert r.telemetry["candidate_operators_evaluated"] == 0


def _frame_sa(value: str):
    from test_construction_policy import PREMS, SOLID, TEXT

    from app.simulation.construction.state import build_initial_frame

    prems = [dict(p, value=value, quotes=[f"SA = {value}"]) if p["id"] == "p4" else p for p in PREMS]
    return build_initial_frame(case_id=f"sa_{value}", problem_text=TEXT.replace("SA = 4a", f"SA = {value}"), solid_spec=SOLID, chart_premises=prems, pending_constructions=[], length_unit="a")


def _walk(v, depth=0):
    yield v
    if depth > 8:
        return
    if isinstance(v, dict):
        for x in v.values():
            yield from _walk(x, depth + 1)
    elif isinstance(v, (list, tuple, frozenset, set)):
        for x in v:
            yield from _walk(x, depth + 1)
    elif getattr(v, "__dataclass_fields__", None):
        for f in v.__dataclass_fields__:
            yield from _walk(getattr(v, f, None), depth + 1)


@pytest.mark.parametrize("goal", GOALS, ids=[g.goal_kind for g in GOALS])
def test_operator_cache_entries_are_never_mutated_and_keys_hold_no_floats(monkeypatch, goal):
    """O2 audit: a hit returns the object stored at the miss; it must still equal a fresh execution after the search,
    and keys must be exact (Fraction(1,2) == 0.5 hashes equal, so one float would conflate two inputs)."""
    import copy

    real, snaps, caches = PL.execute_operator, [], []
    real_apply = PL._apply_candidate_step

    def spy(op, inputs, params, metric):
        res = real(op, inputs, params, metric)
        snaps.append((op, dict(inputs), params, metric, res, copy.deepcopy(res)))
        return res

    def apply_spy(*a, **k):
        if k.get("op_cache") is not None and not any(c is k["op_cache"] for c in caches):
            caches.append(k["op_cache"])
        return real_apply(*a, **k)

    monkeypatch.setattr(PL, "execute_operator", spy)
    monkeypatch.setattr(PL, "_apply_candidate_step", apply_spy)
    r = DynamicConstructionPlanner(mode="v2").plan(frame=_frame(), goal_specs=(goal,), budget=SearchBudget(max_plans=6, max_wall_clock_ms=1e9, **OPT))
    assert r.status == "GOAL_VERIFIED" and len(caches) == 1 and snaps
    for op, inputs, params, metric, live, frozen in snaps:
        assert live == frozen == real(op, inputs, params, metric), op
    for key in (k for k in caches[0] if isinstance(k, tuple)):
        assert not any(isinstance(x, float) for x in _walk(key)), key


def test_operator_cache_is_isolated_across_concurrent_searches_with_different_metrics():
    """The key omits the Gram metric (fixed per search). Two metrics on the same affine chart share exact inputs, so a
    cross-search cache would serve wrong lengths: per-search caches must give each search its own legacy answer."""
    frames = [_frame_sa(v) for v in ("4a", "3a", "a", "5a")]
    legacy = [_fp(DynamicConstructionPlanner(mode="v2").plan(frame=f, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9))) for f in frames]
    assert len({str(x[3]) for x in legacy}) == len(frames)  # different metrics really give different answers
    got = {}

    def work(i):
        got[i] = _fp(DynamicConstructionPlanner(mode="v2").plan(frame=frames[i], goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9, **OPT)))

    for _ in range(3):
        th = [threading.Thread(target=work, args=(i,)) for i in range(len(frames))]
        [t.start() for t in th]
        [t.join() for t in th]
        assert [got[i] for i in range(len(frames))] == legacy


def _fail_duplicate_replays(monkeypatch):
    """Inject the condition the census found naturally (dev2_F12_cube_026): a goal state whose plan footprint equals an
    already verified plan, but whose OWN replay fails (its lineage differs; e.g. DUPLICATE_GEOMETRIC_CONSTRUCTION)."""
    from dataclasses import replace

    real, seen = PL.verify_full_proof_and_scene, set()

    def fake(pg, *a, **k):
        rep, fp = real(pg, *a, **k), PL._plan_footprint(pg)
        if rep.passed and fp in seen:
            return replace(rep, passed=False, failure_code="DUPLICATE_GEOMETRIC_CONSTRUCTION", failure_detail="injected")
        seen.add(fp) if rep.passed else None
        return rep

    monkeypatch.setattr(PL, "verify_full_proof_and_scene", fake)
    return seen


def test_duplicate_plan_skip_diverges_from_legacy_when_a_duplicate_replay_fails(monkeypatch):
    """O1 counterexample: legacy EXPANDS a duplicate-footprint goal state whose replay fails; O1 drops it unreplayed.
    The trajectories differ, so O1 is not equivalent to legacy by construction — only by (measured) luck."""
    fr, b = _frame(), dict(max_plans=6, max_wall_clock_ms=1e9)
    legacy_like = {"resource_guard": "structural", "reuse_operator_results": True}
    diverged = False
    for g in GOALS:
        seen = _fail_duplicate_replays(monkeypatch)
        a = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(g,), budget=SearchBudget(**b, **legacy_like))
        seen.clear()
        o1 = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(g,), budget=SearchBudget(**b, **legacy_like, skip_duplicate_plan_verification=True))
        seen.clear()
        diverged |= _fp(a) != _fp(o1)
        assert all(p.verification_report.passed for p in (*a.plans, *o1.plans))  # both still serve only verified plans
    assert diverged


def test_max_fraction_bits():
    p = E.Vec3(Fraction(3, 1024), Fraction(-7), Fraction(0))
    assert _max_fraction_bits(p) == 11
    assert _max_fraction_bits({"a": [p, (Fraction(2**40, 3),)]}) == 41
    assert _max_fraction_bits("not exact") == 0


def test_structural_guard_has_no_global_state_and_is_concurrency_safe():
    fr = _frame()
    b = SearchBudget(max_wall_clock_ms=1e9, **OPT)
    seq = [_fp(DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(g,), budget=b)) for g in GOALS]
    tracemalloc.start()
    try:
        got = {}

        def work(i):
            got[i] = _fp(DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(GOALS[i],), budget=b))

        th = [threading.Thread(target=work, args=(i,)) for i in range(len(GOALS))]
        [t.start() for t in th]
        [t.join() for t in th]
        assert [got[i] for i in range(len(GOALS))] == seq
        assert tracemalloc.is_tracing()  # a structural search never stops someone else's tracing
    finally:
        tracemalloc.stop()


def test_legacy_guard_concurrency_defect_is_documented():
    """R0 (legacy, still the default) uses process-global tracemalloc: one search's stop() blinds another."""
    fr = _frame()
    tracemalloc.start()
    DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9))
    assert not tracemalloc.is_tracing()


def test_request_deadline_is_shared_and_never_reset_by_fallback():
    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    r = dp.plan(frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(**OPT), deadline=time.perf_counter() - 1)
    assert r.status == "SEARCH_TIMEOUT"
    seen = []

    class _Rec:
        def plan(self, **kw):
            seen.append(kw.get("deadline"))
            return dp.plan(**kw)

    guide = P.PolicyGuide(policy=_Scored(lambda i, f: 0.0))
    P.plan_with_policy_fallback(_Rec(), policy_guide=guide, share_deadline=True, frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_expanded_states=1, **OPT))
    assert len(seen) == 2 and seen[0] is not None and seen[0] == seen[1]


@pytest.mark.parametrize("goal", GOALS, ids=[g.goal_kind for g in GOALS])
def test_controller_switches_to_m0_and_keeps_answers(goal):
    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    b = SearchBudget(max_wall_clock_ms=1e9, **OPT)
    base = dp.plan(frame=fr, goal_specs=(goal,), budget=b)
    anti = _Scored(lambda i, f: -50.0 * f[P.FEATURE_NAMES.index("inputs_goal_operand")])
    for fpo, stall in ((True, None), (False, 1), (True, 2)):
        g = P.PolicyGuide(policy=anti, beta=5.0, max_call_ms=1e9, first_plan_only=fpo, stall_expansions=stall)
        r = dp.plan(frame=fr, goal_specs=(goal,), budget=b, policy_guide=g)
        assert r.status == base.status and dict(r.best_plan.answers) == dict(base.best_plan.answers)
        assert all(p.verification_report.passed for p in r.plans)
        reason = r.telemetry["policy_guidance"]["fallback_reason"]
        if stall == 1:
            assert reason == "SWITCH_TO_M0_ON_STALL"  # switched before any plan existed
        assert reason is None or reason.startswith("SWITCH_TO_M0")


def test_product_env_engine_and_controller(monkeypatch, tmp_path):
    import hashlib

    fr = _frame()
    dp = DynamicConstructionPlanner(mode="v2")
    monkeypatch.setenv("CONSTRUCTION_SEARCH_ENGINE", "legacy")
    r = P.plan_for_advisor_mode(dp, "off", frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9))
    assert r.telemetry["search_engine"] == "legacy" and r.telemetry["peak_memory_kib"] is not None
    monkeypatch.delenv("CONSTRUCTION_SEARCH_ENGINE", raising=False)  # product default (owner 2026-11-27): R1 + O2
    r2 = P.plan_for_advisor_mode(dp, "off", frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9))
    assert r2.telemetry["search_engine"] == "optimized" and r2.telemetry["resource_guard"] == "structural"
    assert "operator_cache" in r2.telemetry and "duplicate_plan_verifications_skipped" not in r2.telemetry  # O1 off
    assert _fp(r2) == _fp(r)
    # rollback engines: same output; an unknown value falls back to the default, never to the blind R0 guard
    for name, guard in (("legacy-r1", "structural"), ("optimized-o1", "structural"), ("bogus", "structural")):
        monkeypatch.setenv("CONSTRUCTION_SEARCH_ENGINE", name)
        rx = P.plan_for_advisor_mode(dp, "off", frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9, skip_duplicate_plan_verification=True))
        assert rx.telemetry["resource_guard"] == guard and _fp(rx) == _fp(r), name
        assert ("duplicate_plan_verifications_skipped" in rx.telemetry) == (name == "optimized-o1")  # engine flags never leak from the budget
    monkeypatch.delenv("CONSTRUCTION_SEARCH_ENGINE", raising=False)
    p = _write(tmp_path, _artifact([0.2] * P.FEATURE_DIM))
    monkeypatch.setenv("MODEL2_POLICY_PATH", str(p))
    monkeypatch.setenv("MODEL2_POLICY_SHA256", hashlib.sha256(p.read_bytes()).hexdigest())
    monkeypatch.setenv("MODEL2_POLICY_FIRST_PLAN_ONLY", "1")
    monkeypatch.setenv("MODEL2_POLICY_STALL_EXPANSIONS", "20")
    monkeypatch.setenv("MODEL2_POLICY_RESTART", "0")
    r3 = P.plan_for_advisor_mode(dp, "trained_policy", frame=fr, goal_specs=(GOALS[0],), budget=SearchBudget(max_wall_clock_ms=1e9))
    tel = r3.telemetry["policy_guidance"]
    assert r3.telemetry["model2_policy"]["loaded"] and tel["first_plan_only"] and tel["stall_expansions"] == 20
    assert dict(r3.best_plan.answers) == dict(r.best_plan.answers) and "policy_fallback" not in r3.telemetry
