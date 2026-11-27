# -*- coding: utf-8 -*-
"""`/api/analyze` dynamic-construction hook (Session 2 side): Hybrid stays the answer authority."""
from __future__ import annotations

import pytest

from app.ai import adapter4_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.construction import integration as I

TEXT = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."


@pytest.fixture(scope="module")
def served():
    parsed = parse_geometry_problem_locally(TEXT)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    kq = adapter4_route.run_typed_fact_next_v2_route(parsed.payload)
    assert kq.status == "SERVED"
    return parsed.payload, dict(kq.answers)


def test_answers_agree_is_exact_and_fails_closed():
    assert I.answers_agree({"q1": "2a√5/5"}, {"q1": "2a √5/5"})
    assert not I.answers_agree({"q1": "2a√5/5"}, {"q1": "a√5/5"})
    assert not I.answers_agree({"q1": "2a√5/5"}, {"q2": "2a√5/5"})  # a goal the authority did not answer
    assert not I.answers_agree({}, {"q1": "x"}) and not I.answers_agree({"q1": "x"}, {})


def test_hook_is_inert_unless_experimental(served, monkeypatch):
    raw, ans = served
    monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
    assert I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority_answers=ans) == {"status": "SKIPPED", "reason_code": "DYNAMIC_CONSTRUCTION_OFF"}
    for m in ("off", "shadow", "bogus"):
        assert I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority_answers=ans, mode=m)["status"] == "SKIPPED"


def test_hook_attaches_verified_plans_that_match_the_authority(served):
    raw, ans = served
    out = I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority_answers=ans, mode="experimental")
    assert out["status"] == "ATTACHED", out
    assert out["dynamic_construction"]["answers"]["q1"] == ans["q1"]
    assert out["alternative_plans"] and out["dynamic_construction"]["plans_count"] == len(out["alternative_plans"])


def test_hook_refuses_to_attach_when_solvers_disagree(served):
    raw, ans = served
    out = I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority_answers={"q1": "7a"}, mode="experimental")
    assert out == {"status": "SKIPPED", "reason_code": "SOLVER_ANSWER_DISAGREEMENT"}


def _route(payload):
    kq = adapter4_route.run_typed_fact_next_v2_route(payload)
    return kq, adapter4_route.build_adapter4_response(kq, TEXT)


def test_analyze_route_is_unchanged_when_off_and_enriched_when_experimental(served, monkeypatch):
    """The shared path `/api/analyze` uses (adapter4_route): off ⇒ the exact envelope it served before this patch;
    experimental ⇒ the same envelope + verified alternative plans whose answers are the route's own answers."""
    raw, _ = served
    monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
    kq_off, off = _route(raw)
    monkeypatch.setattr(I, "verified_construction_for_served_result", lambda **k: {"status": "SKIPPED", "reason_code": "PATCH_ABSENT"})
    _, baseline = _route(raw)  # the hook can never attach: what the route served before the patch
    monkeypatch.undo()
    assert off == baseline and "alternative_plans" not in off["envelope"] and "dynamic_construction" not in (kq_off.details or {})

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    kq_on, on = _route(raw)
    env = on["envelope"]
    assert env["alternative_plans"] and env["dynamic_construction"]["answers"]["q1"] == on["route_d"]["answers"]["q1"]
    assert {k: v for k, v in env.items() if k not in ("alternative_plans", "dynamic_construction")} == off["envelope"]
    assert on["route_d"] == off["route_d"]  # answers, certificates, refusal: the authority's output is untouched


def test_cache_policy_isolates_rows_with_dynamic_plans(monkeypatch):
    from app import main as M

    monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
    assert M.ROUTE_D_CACHE_POLICY == f"{M.CACHE_VERSION}:route-d" and I.dynamic_cache_policy_suffix() == ""
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    s_opt = I.dynamic_cache_policy_suffix()
    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", "legacy-r1")
    s_r1 = I.dynamic_cache_policy_suffix()
    assert s_opt.startswith(":dyn:") and s_opt != s_r1  # another engine ⇒ another namespace
    from tests.cache_policy import assert_route_d_row_misses

    # A process with dynamic plans on must MISS plain Route D rows (and they must miss its rows: different string).
    monkeypatch.setattr(M, "ROUTE_D_CACHE_POLICY", f"{M.CACHE_VERSION}:route-d{s_opt}")
    assert_route_d_row_misses(f"{M.CACHE_VERSION}:route-d")


def test_hook_never_raises_into_the_served_response(served, monkeypatch):
    raw, ans = served

    def boom(*a, **k):
        raise RuntimeError("planner fault")

    monkeypatch.setattr(I, "compile_multiplan_scene3d_bundle", boom)
    out = I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority_answers=ans, mode="experimental")
    assert out == {"status": "SKIPPED", "reason_code": "DYNAMIC_CONSTRUCTION_FAULT", "detail": "RuntimeError"}
