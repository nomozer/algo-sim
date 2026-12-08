# -*- coding: utf-8 -*-
"""CACHE_VERSION 165 -> 166 (`candidate-166-freeze-final-release-gate`, Candidate 166):
Verifies integrated release candidate defaults without manual AXO env vars, cache isolation and stale 165
invalidation, M0 fallback distinct namespace + SHA-256 fail-closed guard, and zero Gemini runtime modules.
"""
from __future__ import annotations

import json
import sys

from fastapi.testclient import TestClient

from app import main as M
from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
from app.main import SUPPORTED_VERSIONS
from app.persistence.db import SessionLocal, SimulationCache, init_db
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
    policy_guide_from_env,
)
from app.simulation.construction.router import routes_mode
from app.simulation.construction.worker_pool import execution_mode
from tests.cache_policy import assert_cache_policy_at_least
from tests.route_client import sign_in

MULTIPLAN_TEXT = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
    "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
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


def test_c166_zero_manual_env_source_defaults_and_zero_gemini_modules(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(166)
    assert M.CACHE_VERSION == "166"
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


def test_c166_invalidates_stale_165_cache_and_serves_verified_adaptive_v5(monkeypatch):
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    scoped_key = prepare_local_slm_v9_hybrid(MULTIPLAN_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-165-STALE"}},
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
                policy_version=f"165:route-d{suffix_now}",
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
            assert m2["policy_calls"] > 0
            assert m2["switch_or_fallback"] == "SWITCH_TO_M0_AFTER_FIRST_PLAN"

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


def test_c166_m0_distinct_namespace_and_checksum_mismatch_fail_closed(monkeypatch):
    _clear_config_env(monkeypatch)
    s_default = dynamic_cache_policy_suffix()

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
    s_m0 = dynamic_cache_policy_suffix()
    assert s_default != s_m0
    assert s_default.startswith(":dyn:") and s_m0.startswith(":dyn:")

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "0" * 64)
    guide, reason = policy_guide_from_env()
    assert guide is None
    assert reason == "CHECKSUM_MISMATCH"
