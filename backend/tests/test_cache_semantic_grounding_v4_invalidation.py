# -*- coding: utf-8 -*-
"""CACHE_VERSION 160 → 161 (run `semantic-grounding-adaptive-construction`, owner decision Phase 12): verified normalizer
v4 + Source Gate generalization, the parser's abbreviated-proof-goal (CMR) refusal, the scope gate, the local-first full
local chain before any provider fallback, dynamic construction coverage, and Model 2 `trained_policy` reaching the
`/api/analyze` hook. What is served for the same text can change ⇒ every row written under `160:route-d` must MISS; the
control proves the key is the one the route computes, so the miss is the policy, not a different key.

The adversarial row is a served envelope stored under the old policy with a marker answer that no computation yields.
"""
from __future__ import annotations

import json
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app import main as M
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
from app.main import SUPPORTED_VERSIONS
from app.persistence.db import SessionLocal, SimulationCache, init_db

TEXT = "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
MARKER = "MARKER-ROW-NOT-COMPUTED"


def test_version_pair():
    from tests.cache_policy import assert_cache_policy_at_least
    assert_cache_policy_at_least(161)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    from app.accounts.policy import Role
    from tests.route_client import sign_in
    with TestClient(M.app) as c:
        sign_in(c, role=Role.TEACHER)
        yield c


def _answers(c):
    r = c.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
    return r.status_code, (r.json().get("route_d") or {}).get("answers")


def _put(key, body, policy):
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(key=key, problem_text=TEXT, simulation_id="generic.semantic_program",
                              envelope_json=json.dumps(body, ensure_ascii=False),
                              dsl_version=next(iter(SUPPORTED_VERSIONS)), policy_version=policy))
        s.commit()


def test_a_row_written_under_160_is_not_replayed(client):
    status, answers = _answers(client)
    assert status == 200 and answers == {"q1": "27"}
    served = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}}).json()
    marked = deepcopy(served)
    marked["route_d"]["answers"] = {"q1": MARKER}
    key = prepare_local_slm_v9_hybrid(TEXT, mode_tag="local-only-scoped").cache_key
    init_db()
    try:
        _put(key, marked, "160:route-d")
        assert _answers(client) == (200, {"q1": "27"})                         # the old row is a MISS
        _put(key, marked, M.ROUTE_D_CACHE_POLICY)                              # control: same key, current policy
        assert _answers(client) == (200, {"q1": MARKER})

        # Student receives projected output without numeric answers even on a cached entry.
        from app.accounts.policy import Role
        from tests.route_client import route_client
        with route_client(M.app, role=Role.STUDENT) as stu_client:
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=key).delete()
            s.commit()
