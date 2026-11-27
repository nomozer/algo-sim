# -*- coding: utf-8 -*-
"""`/api/analyze` dynamic-construction hook (Session 2 side): Hybrid stays the answer authority."""
from __future__ import annotations

import json
from copy import copy

import pytest

from app.ai import adapter4_route
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.construction import admission as ADM
from app.simulation.construction import integration as I

TEXT = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."


@pytest.fixture(scope="module")
def served():
    parsed = parse_geometry_problem_locally(TEXT)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    kq = adapter4_route.run_typed_fact_next_v2_route(parsed.payload)
    assert kq.status == "SERVED"
    return parsed.payload, kq


@pytest.fixture
def fresh_gate(monkeypatch):
    gate = ADM.AdmissionController(capacity=1)
    monkeypatch.setattr(ADM, "_CONTROLLER", gate)
    return gate


def hook(raw, kq, mode="experimental"):
    return I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority=kq, mode=mode)


def test_hook_is_inert_unless_experimental_and_takes_no_slot(served, monkeypatch, fresh_gate):
    raw, kq = served
    monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
    assert I.verified_construction_for_served_result(raw_facts_payload=raw, problem_text=TEXT, authority=kq) == {"status": "SKIPPED", "reason_code": "DYNAMIC_CONSTRUCTION_OFF", "transient": False}
    for m in ("off", "shadow", "bogus"):
        assert hook(raw, kq, m)["status"] == "SKIPPED"
    assert fresh_gate.snapshot()["accepted"] == 0 and fresh_gate.snapshot()["rejected"] == 0  # off ⇒ no capacity used


def test_hook_attaches_plans_exactly_equivalent_to_the_authority(served, fresh_gate):
    raw, kq = served
    out = hook(raw, kq)
    assert out["status"] == "ATTACHED", out
    assert out["dynamic_construction"]["answer_agreement"] == "EQUIVALENT"
    assert out["dynamic_construction"]["answers"]["q1"] == kq.answers["q1"]
    assert fresh_gate.snapshot() == {**fresh_gate.snapshot(), "active": 0, "accepted": 1}


def test_hook_refuses_to_attach_when_exact_answers_differ(served, fresh_gate):
    raw, kq = served
    fake = copy(kq)
    fake.answer_exact = {**kq.answer_exact, "q1": {**kq.answer_exact["q1"], "coef": "7"}}
    out = hook(raw, fake)
    assert out["status"] == "SKIPPED" and out["reason_code"] == "ANSWER_NOT_EQUIVALENT" and out["transient"] is False


def test_hook_with_undecidable_answers_is_unknown_not_attached(served, fresh_gate):
    raw, kq = served
    fake = copy(kq)
    fake.answer_exact = {**kq.answer_exact, "q1": {**kq.answer_exact["q1"], "coef": "1+√2"}}
    out = hook(raw, fake)
    assert out["reason_code"] == "ANSWER_UNKNOWN" and out["transient"] is False


def test_hook_never_raises_and_a_fault_is_transient(served, monkeypatch, fresh_gate):
    raw, kq = served

    def boom(*a, **k):
        raise RuntimeError("planner fault")

    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")  # in-process fault injection (worker faults: test_construction_worker_pool.py)
    monkeypatch.setattr(I, "compile_multiplan_scene3d_bundle", boom)
    out = hook(raw, kq)
    assert out == {"status": "SKIPPED", "reason_code": "DYNAMIC_CONSTRUCTION_FAULT", "transient": True, "detail": "RuntimeError"}
    assert fresh_gate.snapshot()["active"] == 0  # the slot came back despite the exception


def test_hook_skips_without_waiting_when_capacity_is_exhausted_then_recovers(served, fresh_gate):
    raw, kq = served
    held = fresh_gate.try_acquire()
    out = hook(raw, kq)
    assert out == {"status": "SKIPPED", "reason_code": "CONSTRUCTION_CAPACITY_EXHAUSTED", "transient": True}
    held.release()
    assert hook(raw, kq)["status"] == "ATTACHED"


def test_nested_call_inside_an_admitted_search_does_not_search_again(served, fresh_gate):
    raw, kq = served
    out = fresh_gate.run(lambda: hook(raw, kq))
    assert out["reason_code"] == "NESTED_CONSTRUCTION_CALL" and fresh_gate.snapshot()["accepted"] == 1


def _route(payload):
    kq = adapter4_route.run_typed_fact_next_v2_route(payload)
    return kq, adapter4_route.build_adapter4_response(kq, TEXT)


def test_analyze_route_is_unchanged_when_off_and_enriched_when_experimental(served, monkeypatch, fresh_gate):
    raw, _ = served
    monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
    kq_off, off = _route(raw)
    monkeypatch.setattr(I, "verified_construction_for_served_result", lambda **k: {"status": "SKIPPED", "reason_code": "PATCH_ABSENT", "transient": False})
    _, baseline = _route(raw)  # the hook can never attach: what the route served before the patch
    monkeypatch.undo()
    monkeypatch.setattr(ADM, "_CONTROLLER", fresh_gate)
    assert off == baseline and "alternative_plans" not in off["envelope"] and "dynamic_construction" not in off["envelope"]

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    _, on = _route(raw)
    env = on["envelope"]
    assert env["alternative_plans"] and env["dynamic_construction"]["answers"]["q1"] == on["route_d"]["answers"]["q1"]
    assert {k: v for k, v in env.items() if k not in ("alternative_plans", "dynamic_construction")} == off["envelope"]
    assert on["route_d"] == off["route_d"]  # answers, certificates, refusal: the authority's output is untouched

    held = fresh_gate.try_acquire()  # overload: Hybrid still served, plans deferred (not a refusal, not a 503)
    _, busy = _route(raw)
    held.release()
    assert busy["route_d"] == off["route_d"] and busy["envelope"]["dynamic_construction"] == {"status": "DEFERRED"}
    assert "alternative_plans" not in busy["envelope"]


def test_cache_policy_isolates_rows_with_dynamic_plans(monkeypatch):
    from app import main as M
    from app.simulation.construction import answer_equivalence as AE

    monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
    assert M.ROUTE_D_CACHE_POLICY == f"{M.CACHE_VERSION}:route-d" and I.dynamic_cache_policy_suffix() == ""
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    s_opt = I.dynamic_cache_policy_suffix()
    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", "legacy-r1")
    s_r1 = I.dynamic_cache_policy_suffix()
    monkeypatch.delenv("AXO_CONSTRUCTION_SEARCH_ENGINE")
    monkeypatch.setattr(AE, "COMPARATOR_VERSION", "exact-answer-equivalence/999")
    s_cmp = I.dynamic_cache_policy_suffix()
    monkeypatch.undo()
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    import app.simulation.construction as C

    monkeypatch.setattr(C, "SCENE3D_BRIDGE_VERSION", "construction-scene3d-bridge/999")
    s_scene = I.dynamic_cache_policy_suffix()  # a Scene3D output change must not reuse rows (stale broken scenes)
    assert s_opt.startswith(":dyn:") and len({s_opt, s_r1, s_cmp, s_scene}) == 4  # engine / comparator / scene ⇒ new namespace
    from tests.cache_policy import assert_route_d_row_misses

    monkeypatch.setattr(M, "ROUTE_D_CACHE_POLICY", f"{M.CACHE_VERSION}:route-d{s_opt}")
    assert_route_d_row_misses(f"{M.CACHE_VERSION}:route-d")


def test_overloaded_analyze_is_not_cached_and_the_next_request_gets_plans(served, monkeypatch, tmp_path, fresh_gate):
    """Overload → Hybrid-only answer, NOT cached → recovery → plans attached and THAT response cached (then a hit)."""
    from fastapi.testclient import TestClient

    from app import main as M
    from app.ai import hybrid_offline as HO
    from app.persistence.db import SessionLocal, SimulationCache, init_db

    raw, _ = served
    init_db()
    corpus = tmp_path / "replay.json"
    corpus.write_text(json.dumps({"schema": HO.LOCAL_REPLAY_SCHEMA, "outputs": {TEXT: raw}}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus))
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    key = HO.prepare_staging_replay(TEXT, str(corpus)).cache_key
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.commit()
    import uuid

    client = TestClient(M.app)
    reg = client.post("/api/auth/register", json={"email": f"hook.{uuid.uuid4().hex[:10]}@student.local", "displayName": "Hook test", "password": "".join(["Mat", "Khau", "!2026x"])})
    assert reg.status_code == 200, reg.text  # a student account: the guest trial allows only one served analysis
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.commit()

    def post():
        r = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
        assert r.status_code == 200, r.text
        return r

    def rows():
        with SessionLocal() as s:
            return s.query(SimulationCache).filter_by(key=key).count()

    try:
        held = fresh_gate.try_acquire()
        busy = post()
        held.release()
        assert busy.json()["envelope"]["dynamic_construction"] == {"status": "DEFERRED"} and busy.json()["route_d"]["status"] == "SERVED"
        assert rows() == 0  # the transient "no plans" answer was not cached

        again = post()
        assert again.json()["envelope"]["alternative_plans"] and rows() == 1
        hit = post()
        assert hit.headers.get("X-Algosim-Cache") == "hit" and hit.json()["envelope"]["alternative_plans"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=key).delete()
            s.commit()
