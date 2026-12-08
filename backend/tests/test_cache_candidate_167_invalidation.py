# -*- coding: utf-8 -*-
"""CACHE_VERSION 166 -> 167 (`release-gate-closure-candidate-167`, Candidate 167):
Verifies zero-manual-env source defaults (`CACHE_VERSION == "167"`, `SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"`),
stale 166 cache invalidation on `/api/analyze`, isomorphic method deduplication on Teacher response, Student warm-hit zero-leak
projection, distinct multi-method preservation on skew lines, and zero Gemini runtime modules.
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
from tests.cache_policy import assert_cache_policy_at_least
from tests.route_client import sign_in

MULTIPLAN_TEXT = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
    "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
)
SKEW_MULTIPLAN_TEXT = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, "
    "SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai đường thẳng SA và BC."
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


def test_c167_zero_manual_env_source_defaults_and_zero_gemini_modules(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(167)
    assert M.CACHE_VERSION == "167"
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
    assert cfg["first_plan_only"] is True
    assert cfg["stall_expansions"] == 24
    assert cfg["share_operator_results"] is True

    for forbidden in ("google.generativeai", "google.genai", "app.ai.gemini"):
        assert forbidden not in sys.modules


def test_c167_invalidates_stale_166_cache_and_serves_deduplicated_multiplan(monkeypatch):
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    scoped_key = prepare_local_slm_v9_hybrid(MULTIPLAN_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-166-STALE"}},
        "envelope": {"status": "ok"},
    }
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=scoped_key).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=MULTIPLAN_TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"166:route-d{suffix_now}",
            )
        )
        s.commit()

    try:
        from app.accounts.policy import Role

        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": MULTIPLAN_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "2a√5/5"}
            assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0
            env = body["envelope"]
            dc = env["dynamic_construction"]
            assert dc["answer_agreement"] == "EQUIVALENT"
            assert dc["plans_count"] == 1 and len(env["alternative_plans"]) == 1
            assert dc.get("deduplicated_isomorphic_count", 0) >= 1 and dc.get("raw_plans_count", 0) >= 2
            m2 = dc["model2_policy"]
            assert m2["mode"] == "trained_policy"
            assert m2["loaded"] is True
            assert m2["load_failure"] is None
            assert m2["artifact_sha256"] == DEFAULT_MODEL2_POLICY_SHA256

        # Student warm hit on the same cached problem receives student projection without answers
        with TestClient(M.app) as stu_client:
            sign_in(stu_client, role=Role.STUDENT)
            rs = stu_client.post("/api/analyze", json={"input": {"type": "text", "content": MULTIPLAN_TEXT}})
            assert rs.status_code == 200
            sb = rs.json()
            assert sb["audience"] == "student" and sb["route_d"]["status"] == "SERVED"
            assert "answers" not in sb["route_d"]
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=scoped_key).delete()
            s.commit()


def test_c167_preserves_distinct_canonical_methods_on_skew_dist(monkeypatch):
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    skew_key = prepare_local_slm_v9_hybrid(SKEW_MULTIPLAN_TEXT, mode_tag="local-only-scoped").cache_key
    with SessionLocal() as s:
        s.query(SimulationCache).filter_by(key=skew_key).delete()
        s.commit()

    try:
        from app.accounts.policy import Role

        with TestClient(M.app) as client:
            sign_in(client, role=Role.TEACHER)
            r = client.post("/api/analyze", json={"input": {"type": "text", "content": SKEW_MULTIPLAN_TEXT}})
            assert r.status_code == 200
            body = r.json()
            assert body["route_d"]["status"] == "SERVED"
            assert body["route_d"]["answers"] == {"q1": "a"}
            env = body["envelope"]
            dc = env["dynamic_construction"]
            assert dc["plans_count"] >= 2
            assert len(env["alternative_plans"]) >= 2
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=skew_key).delete()
            s.commit()
