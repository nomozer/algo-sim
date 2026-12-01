# -*- coding: utf-8 -*-
"""`/api/simulation/construction/*`: gate → auth → bounded body → validation → admission, before any planner work."""
from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.main import app
from app.simulation.construction import admission as ADM
from app.simulation.construction import model2_advisor as M2
from app.simulation.construction import router as R

TEXT = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
ROUTES = ("/api/simulation/construction/plan", "/api/simulation/construction/analyze-text", "/api/simulation/construction/step/select")


@pytest.fixture
def gate(monkeypatch):
    g = ADM.AdmissionController(capacity=1)
    monkeypatch.setattr(ADM, "_CONTROLLER", g)
    return g


@pytest.fixture
def planner_calls(monkeypatch):
    # counts calls by patching the route implementations IN THIS PROCESS ⇒ inline execution (the process pool is
    # covered by test_construction_worker_pool.py)
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")
    calls = []
    real = R._plan_impl, R._analyze_text_impl

    monkeypatch.setattr(R, "_plan_impl", lambda req: (calls.append("plan"), real[0](req))[1])
    monkeypatch.setattr(R, "_analyze_text_impl", lambda req: (calls.append("analyze"), real[1](req))[1])
    return calls


def _plan_body():
    return {"problem_text": TEXT, "raw_facts_payload": parse_geometry_problem_locally(TEXT).payload, "max_plans": 2}


@pytest.mark.parametrize("value", [None, "off", "OFF ", "bogus"])
def test_routes_are_404_by_default_before_reading_the_body(monkeypatch, gate, planner_calls, value):
    if value is None:
        monkeypatch.delenv("AXO_CONSTRUCTION_ROUTES", raising=False)
    else:
        monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", value)
    c = TestClient(app)
    for path in ROUTES:
        r = c.post(path, content=b"{not json at all", headers={"content-type": "application/json"})
        assert r.status_code == 404, (path, r.status_code)  # 404 even for garbage: the body was never parsed
    assert planner_calls == [] and gate.snapshot()["accepted"] == 0


def test_authenticated_mode_refuses_guests_and_serves_accounts(monkeypatch, gate, planner_calls):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "authenticated")
    guest = TestClient(app)
    r = guest.post(ROUTES[1], json={"problem_text": TEXT})
    assert r.status_code == 401 and r.json()["reason_code"] == "AUTHENTICATION_REQUIRED" and planner_calls == []
    user = TestClient(app)
    reg = user.post("/api/auth/register", json={"email": f"routes.{uuid.uuid4().hex[:10]}@student.local", "displayName": "Route test", "password": "".join(["Mat", "Khau", "!2026x"])})
    assert reg.status_code == 200, reg.text
    ok = user.post(ROUTES[1], json={"problem_text": TEXT})
    assert ok.status_code == 200 and ok.json()["status"] == "SERVED" and planner_calls == ["analyze"]


@pytest.mark.parametrize("body, code", [
    (b"x" * (R.MAX_BODY_BYTES + 1), 413),
    (b"[1, 2, 3]", 422),
    (("{\"problem_text\": \"x\", \"pad\": " + "[" * 40 + "]" * 40 + "}").encode(), 422),
], ids=["oversized_body", "not_an_object", "too_deep"])
def test_input_limits_refuse_before_any_work(monkeypatch, gate, planner_calls, body, code):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")
    r = TestClient(app).post(ROUTES[0], content=body, headers={"content-type": "application/json"})
    assert r.status_code == code and planner_calls == [] and gate.snapshot()["accepted"] == 0


def test_fact_count_text_length_and_plan_count_are_bounded(monkeypatch, gate, planner_calls):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")
    c = TestClient(app)
    body = _plan_body()
    too_many = {**body, "raw_facts_payload": {**body["raw_facts_payload"], "facts": [{}] * (R.MAX_FACTS + 1)}}
    assert c.post(ROUTES[0], json=too_many).status_code == 422
    assert c.post(ROUTES[0], json={**body, "problem_text": "x" * 4001}).status_code == 422
    assert c.post(ROUTES[0], json={**body, "max_plans": 50}).status_code == 422  # the client cannot widen the search
    assert planner_calls == []


def test_client_cannot_escalate_the_model2_advisor(monkeypatch, gate):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")
    monkeypatch.delenv("AXO_MODEL2_ADVISOR_MODE", raising=False)
    assert M2.resolve_model2_advisor_mode(None) == "trained_policy"
    # Default server mode (trained_policy): client may pick off/feature_ranker/trained_policy, never needle3 or local_llm.
    assert M2.effective_advisor_mode("needle3") == "trained_policy"
    assert M2.effective_advisor_mode("local_llm") == "trained_policy"
    assert M2.effective_advisor_mode("off") == "off"
    assert M2.effective_advisor_mode("feature_ranker") == "feature_ranker"

    # Explicit server rollback (`off`): a client cannot escalate to needle3, local_llm, or trained_policy.
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
    made = []
    real = M2.create_model2_advisor
    monkeypatch.setattr(R, "create_model2_advisor", lambda mode=None, **k: (made.append(mode), real("off"))[1])
    for mode in ("needle3", "local_llm", "trained_policy"):
        assert M2.effective_advisor_mode(mode) == "off"
        r = TestClient(app).post(ROUTES[0], json={**_plan_body(), "advisor_mode": mode})
        assert r.status_code == 200, r.text
    assert all(m in ("off", "feature_ranker") for m in made), made  # Needle 3 / local LLM never started
    assert M2.effective_advisor_mode("feature_ranker") == "feature_ranker"  # deterministic: always allowed
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "needle3")
    assert M2.effective_advisor_mode("needle3") == "needle3" and M2.effective_advisor_mode("local_llm") == "needle3"


def test_full_capacity_is_503_without_running_the_planner_and_light_routes_still_answer(monkeypatch, gate, planner_calls):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")
    c = TestClient(app)
    held = gate.try_acquire()
    r = c.post(ROUTES[1], json={"problem_text": TEXT})
    assert r.status_code == 503 and r.headers["retry-after"] == "1" and r.headers["cache-control"] == "no-store"
    body = r.json()
    assert body["reason_code"] == "CONSTRUCTION_CAPACITY_EXHAUSTED" and body["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert planner_calls == []
    assert c.get("/api/health").status_code == 200  # the rest of the app is not starved
    held.release()
    ok = c.post(ROUTES[1], json={"problem_text": TEXT})
    assert ok.status_code == 200 and planner_calls == ["analyze"] and gate.snapshot()["active"] == 0


def test_a_failing_search_returns_its_slot(monkeypatch, gate):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")  # in-process fault injection

    def boom(req):
        raise RuntimeError("kernel exception")

    monkeypatch.setattr(R, "_analyze_text_impl", boom)
    with pytest.raises(RuntimeError):
        TestClient(app).post(ROUTES[1], json={"problem_text": TEXT})
    assert gate.snapshot()["active"] == 0  # no leak: the next request can run
