# -*- coding: utf-8 -*-
"""CACHE_VERSION 159 → 160 (run `local-first-cutover-acceptance`): the verified normalizer v3 and the scope gate read
elliptical classroom forms (the Model 1 semantic fingerprint changes), and construction learner names now replace ids
that end in a prime (`construction-scene3d-bridge/3`). Every row written under `159:route-d` must MISS; the control
proves the key is the one the route computes, so the miss is the policy, not a different key.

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
    assert_cache_policy_at_least(160)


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
    body = r.json()
    return r.status_code, (body.get("route_d") or {}).get("answers")


def _put(key, body, policy):
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(SimulationCache(key=key, problem_text=TEXT, simulation_id="generic.semantic_program",
                              envelope_json=json.dumps(body, ensure_ascii=False),
                              dsl_version=next(iter(SUPPORTED_VERSIONS)), policy_version=policy))
        s.commit()


def test_a_row_written_under_159_is_not_replayed(client):
    status, answers = _answers(client)
    assert status == 200 and answers == {"q1": "27"}
    served = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}}).json()
    marked = deepcopy(served)
    marked["route_d"]["answers"] = {"q1": MARKER}
    key = prepare_local_slm_v9_hybrid(TEXT, mode_tag="local-only-scoped").cache_key
    init_db()
    try:
        _put(key, marked, "159:route-d")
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
