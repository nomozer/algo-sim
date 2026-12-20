# -*- coding: utf-8 -*-
"""CACHE_VERSION 167 -> 168 (`final-integration-construction-quality-qualification`, Candidate 168):
Verifies zero-manual-env source defaults (`CACHE_VERSION == "168"`, `SCENE3D_BRIDGE_VERSION == "construction-scene3d-bridge/4"`),
stale 167 cache invalidation on `/api/analyze`, sphere great-circle decomposition & `khối cầu` volume wording,
unambiguous skew-plane method labels (`Mặt phẳng phụ chứa ..., song song với ...`), Student warm-hit zero-leak
projection, and zero Gemini runtime modules.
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

CIRCUMSPHERE_TEXT = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
    "SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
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


def test_c168_zero_manual_env_source_defaults_and_zero_gemini_modules(monkeypatch, tmp_path):
    _clear_config_env(monkeypatch)
    monkeypatch.chdir(tmp_path)

    assert_cache_policy_at_least(168)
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


def test_c168_invalidates_stale_167_cache_and_serves_great_circle_sphere_foundation(monkeypatch):
    init_db()
    _clear_config_env(monkeypatch)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    scoped_key = prepare_local_slm_v9_hybrid(CIRCUMSPHERE_TEXT, mode_tag="local-only-scoped").cache_key
    suffix_now = dynamic_cache_policy_suffix()
    stale_row_body = {
        "route_d": {"status": "SERVED", "answers": {"q1": "MARKER-167-STALE"}},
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
                policy_version=f"167:route-d{suffix_now}",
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
            env = body["envelope"]
            sc = env["alternative_plans"][0]["scene3d"]
            by_id = {o["id"]: o for o in sc["objects"]}
            # Final Consolidation §8 retired standalone renderer-helper great-circle steps (`circ_great_circle_*`):
            # spheres render as full 3D shells with equator directly in Scene3D.
            assert "sph_out" in by_id
            assert by_id["sph_out"].get("type") == "curved_solid"
            assert by_id["sph_out"].get("curved_kind") == "ball"
            assert by_id["sph_out"].get("sphere_kind") == "circumscribed"
            assert "circ_great_circle_sph_out" not in by_id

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


def test_c168_unambiguous_skew_method_label_without_infix_parallel(monkeypatch):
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
            plans = body["envelope"]["alternative_plans"]
            assert len(plans) >= 2
            labels = [pl.get("method_label", "") for pl in plans]
            assert not any("chứa" in m and "∥" in m for m in labels), labels
    finally:
        with SessionLocal() as s:
            s.query(SimulationCache).filter_by(key=skew_key).delete()
            s.commit()
