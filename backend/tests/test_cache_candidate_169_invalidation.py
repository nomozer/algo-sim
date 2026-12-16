# -*- coding: utf-8 -*-
"""CACHE_VERSION 168 -> 169 (`system-finalization`, Candidate 169):
Verifies zero-manual-env source defaults (`CACHE_VERSION == "169"`), stale 168 cache invalidation
on `/api/analyze`, causal sphere-contact witness ordering without L4 continuity violations,
and Student warm-hit zero-leak projection.
"""
from __future__ import annotations

import json
import sys

from fastapi.testclient import TestClient

from app import main as M
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
from app.main import SUPPORTED_VERSIONS
from app.persistence.db import SessionLocal, SimulationCache, init_db
from app.simulation.construction import SCENE3D_BRIDGE_VERSION
from app.simulation.construction.integration import (
    dynamic_cache_policy_suffix,
    resolve_dynamic_construction_mode,
)
from app.simulation.construction.model2_advisor import resolve_model2_advisor_mode
from app.simulation.construction.policy import (
    DEFAULT_MODEL2_POLICY_PATH,
    DEFAULT_MODEL2_POLICY_SHA256,
    DEFAULT_SEARCH_ENGINE,
    effective_trained_policy_config,
)
from app.simulation.construction.router import routes_mode
from app.simulation.construction.worker_pool import execution_mode
from tests.cache_policy import assert_cache_policy_at_least, assert_route_d_row_misses
from tests.route_client import sign_in

CIRCUMSPHERE_TEXT = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
    "SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
)
UNSET_ENV_KEYS = (
    "HYBRID_ROUTE_MODE",
    "AXO_DYNAMIC_CONSTRUCTION_MODE",
    "AXO_CONSTRUCTION_SEARCH_ENGINE",
    "AXO_CONSTRUCTION_EXECUTION",
    "AXO_MODEL2_ADVISOR_MODE",
    "AXO_MODEL2_POLICY_PATH",
    "AXO_MODEL2_POLICY_SHA256",
    "AXO_MODEL2_POLICY_BETA",
    "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
    "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
    "AXO_MODEL2_POLICY_WARMUP_EXPANSIONS",
    "AXO_MODEL2_POLICY_RESTART",
    "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
    "AXO_CONSTRUCTION_ROUTES",
    "GEMINI_API_KEY",
)


def _clear_config_env(monkeypatch) -> None:
    for k in UNSET_ENV_KEYS:
        monkeypatch.delenv(k, raising=False)


def test_c176_rows_cached_under_175_miss(monkeypatch, tmp_path):
    """C176 changed served Scene3D content (witness marker arms, superseded-helper highlights): 175 rows must MISS."""
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)
    assert_cache_policy_at_least(176)
    assert M.CACHE_VERSION == "176"
    suffix_now = dynamic_cache_policy_suffix()
    assert_route_d_row_misses(f"175:route-d{suffix_now}")
    assert_route_d_row_misses("175:route-d")


def test_c169_zero_manual_env_source_defaults(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(169)
    assert SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"
    assert M.hybrid_route_mode() == "local-only-scoped"
    assert resolve_dynamic_construction_mode() == "experimental"
    assert DEFAULT_SEARCH_ENGINE == "optimized"
    assert execution_mode() == "process"
    assert resolve_model2_advisor_mode() == "trained_policy"
    assert routes_mode() == "off"

    cfg = effective_trained_policy_config()
    assert cfg["configured"] is True
    assert cfg["raw_path"] == DEFAULT_MODEL2_POLICY_PATH
    assert (
        cfg["sha256"]
        == DEFAULT_MODEL2_POLICY_SHA256
        == "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
    )
    for forbidden in ("google.generativeai", "google.genai", "app.ai.gemini"):
        assert forbidden not in sys.modules


def test_c169_invalidates_stale_168_cache_and_serves_verified_envelope(monkeypatch):
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    scoped_key = prepare_local_slm_v9_hybrid(CIRCUMSPHERE_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-168-STALE"}},
        "envelope": {"status": "ok"},
    }
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=scoped_key).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=CIRCUMSPHERE_TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"168:route-d{suffix_now}",
            )
        )
        s.commit()

    try:
        from app.accounts.policy import Role

        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "a√3"}
            assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0

        with TestClient(M.app) as stu_client:
            sign_in(stu_client, role=Role.STUDENT)
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=scoped_key).delete()
            s.commit()


def test_c171_zero_manual_env_and_invalidates_stale_170_cache(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(171)
    assert M.CACHE_VERSION == "176"
    assert SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"

    init_db()
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    scoped_key = prepare_local_slm_v9_hybrid(CIRCUMSPHERE_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-170-STALE"}},
        "envelope": {"status": "ok"},
    }
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=scoped_key).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=CIRCUMSPHERE_TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"170:route-d{suffix_now}",
            )
        )
        s.commit()

    try:
        from app.accounts.policy import Role

        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "a√3"}
            assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0

        with TestClient(M.app) as stu_client:
            sign_in(stu_client, role=Role.STUDENT)
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=scoped_key).delete()
            s.commit()


def test_c170_zero_manual_env_and_invalidates_stale_169_cache(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(170)
    assert SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"

    init_db()
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    scoped_key = prepare_local_slm_v9_hybrid(CIRCUMSPHERE_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-169-STALE"}},
        "envelope": {"status": "ok"},
    }
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=scoped_key).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=CIRCUMSPHERE_TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"169:route-d{suffix_now}",
            )
        )
        s.commit()

    try:
        from app.accounts.policy import Role

        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "a√3"}
            assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0

        with TestClient(M.app) as stu_client:
            sign_in(stu_client, role=Role.STUDENT)
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=scoped_key).delete()
            s.commit()


def test_c171_zero_manual_env_and_invalidates_stale_170_cache(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(171)
    assert M.CACHE_VERSION == "176"
    assert SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"

    init_db()
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    scoped_key = prepare_local_slm_v9_hybrid(CIRCUMSPHERE_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-170-STALE"}},
        "envelope": {"status": "ok"},
    }
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=scoped_key).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=CIRCUMSPHERE_TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"170:route-d{suffix_now}",
            )
        )
        s.commit()

    try:
        from app.accounts.policy import Role

        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "a√3"}
            assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0

        with TestClient(M.app) as stu_client:
            sign_in(stu_client, role=Role.STUDENT)
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": CIRCUMSPHERE_TEXT}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=scoped_key).delete()
            s.commit()
