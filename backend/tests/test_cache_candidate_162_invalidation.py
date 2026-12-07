# -*- coding: utf-8 -*-
"""CACHE_VERSION 161 -> 162 (`production-runtime-default-cutover`, Candidate 162):
Verifies un-overridden source defaults, stale 161 invalidation, `live` vs `local-first` key separation,
and dynamic construction (`experimental` M0) vs `off` vs `trained_policy` cache isolation.
"""
from __future__ import annotations

import json
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app import main as M
from app.ai.hybrid_offline import (
    LOCAL_REPLAY_SCHEMA,
    prepare_local_slm_hybrid,
    prepare_local_slm_v9_hybrid,
    prepare_staging_replay,
)
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.main import SUPPORTED_VERSIONS
from app.persistence.db import SessionLocal, SimulationCache, init_db
from app.simulation.construction.integration import (
    dynamic_cache_policy_suffix,
    resolve_dynamic_construction_mode,
)
from app.simulation.construction.model2_advisor import resolve_model2_advisor_mode
from app.simulation.construction.router import routes_mode

TEXT = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
MARKER = "MARKER-ROW-161-STALE"


def test_version_pair_and_source_defaults(monkeypatch):
    from tests.cache_policy import assert_cache_policy_at_least

    for k in (
        "HYBRID_ROUTE_MODE",
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_MODEL2_ADVISOR_MODE",
        "AXO_CONSTRUCTION_ROUTES",
    ):
        monkeypatch.delenv(k, raising=False)
    assert_cache_policy_at_least(162)
    assert M.hybrid_route_mode() == "local-only-scoped"
    assert resolve_dynamic_construction_mode() == "experimental"
    assert resolve_model2_advisor_mode() == "trained_policy"
    assert resolve_model2_advisor_mode("off") == "off"
    assert routes_mode() == "off"


def test_local_slm_and_scoped_v9_keys_are_distinct():
    slm_key = prepare_local_slm_hybrid(TEXT).cache_key
    scoped_key = prepare_local_slm_v9_hybrid(TEXT, mode_tag="local-only-scoped").cache_key
    assert slm_key != scoped_key


def _put(key: str, body: dict, policy: str) -> None:
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=key).delete()
        s.add(
            SimulationCache(
                key=key,
                problem_text=TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=policy,
            )
        )
        s.commit()


def test_161_rows_miss_and_dynamic_modes_are_isolated(monkeypatch, tmp_path):
    parsed = parse_geometry_problem_locally(TEXT)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    corpus = tmp_path / "replay_162.json"
    corpus.write_text(
        json.dumps({"schema": LOCAL_REPLAY_SCHEMA, "outputs": {TEXT: parsed.payload}}, ensure_ascii=False),
        encoding="utf-8",
    )
    key = prepare_staging_replay(TEXT, str(corpus)).cache_key
    init_db()

    for k in (
        "HYBRID_ROUTE_MODE",
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_MODEL2_ADVISOR_MODE",
        "AXO_CONSTRUCTION_ROUTES",
    ):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus))

    with TestClient(M.app) as client:
        from app.accounts.policy import Role
        from tests.route_client import sign_in

        sign_in(client, role=Role.TEACHER)
        assert client.post("/api/simulation/construction/plan", json={}).status_code == 404

        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=key).delete()
            s.commit()

        try:
            r_exp = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
            assert r_exp.status_code == 200
            body_exp = r_exp.json()
            assert body_exp["route_d"]["status"] == "SERVED"
            assert body_exp["envelope"]["alternative_plans"]

            monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
            suffix_m0 = dynamic_cache_policy_suffix()
            monkeypatch.delenv("AXO_MODEL2_ADVISOR_MODE", raising=False)
            suffix_default = dynamic_cache_policy_suffix()
            assert suffix_m0.startswith(":dyn:") and suffix_default.startswith(":dyn:")
            assert suffix_m0 != suffix_default
            assert M._effective_route_d_cache_policy() == f"{M.CACHE_VERSION}:route-d{suffix_default}"

            marked = deepcopy(body_exp)
            marked["route_d"]["answers"] = {"q1": MARKER}
            for stale_policy in ("161:route-d", f"161:route-d{suffix_m0}", "162:route-d", f"162:route-d{suffix_default}", f"{M.CACHE_VERSION}:route-d"):
                _put(key, marked, stale_policy)
                hit_check = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
                assert hit_check.status_code == 200
                assert hit_check.json()["route_d"]["answers"] == body_exp["route_d"]["answers"]

            # Switching AXO_DYNAMIC_CONSTRUCTION_MODE=off reads/writes `{CACHE_VERSION}:route-d` without plans
            monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
            assert M._effective_route_d_cache_policy() == f"{M.CACHE_VERSION}:route-d"
            r_off = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
            assert r_off.status_code == 200
            assert "alternative_plans" not in r_off.json()["envelope"]

            # Switching Model 2 to trained_policy uses a distinct :dyn: namespace from M0 (`off`)
            monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
            monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
            suffix_m2 = dynamic_cache_policy_suffix()
            assert suffix_m2.startswith(":dyn:") and suffix_m2 != suffix_m0
            assert M._effective_route_d_cache_policy() == f"{M.CACHE_VERSION}:route-d{suffix_m2}"
        finally:
            with SessionLocal() as s:
                s.query(SimulationCache).filter_by(key=key).delete()
                s.commit()
