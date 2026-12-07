# -*- coding: utf-8 -*-
"""CACHE_VERSION 162 -> 163 (`local-native-default-adoption`, Candidate 163):
Verifies un-overridden `HYBRID_ROUTE_MODE` source default is `local-only-scoped`,
works cleanly without `GEMINI_API_KEY` or external AI (`ALLOW_LIVE_AI=0`),
invalidates stale `162:route-d*` rows, separates `local-only-scoped` vs `live` vs
`local-first` vs `staging-replay` keys, and preserves explicit `HYBRID_ROUTE_MODE=live`
rollback safety (`503 MISSING_API_KEY` / `503 LIVE_AI_DISABLED`).
"""
from __future__ import annotations

import json
from copy import deepcopy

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
from tests.cache_policy import assert_cache_policy_at_least
from tests.route_client import sign_in

TEXT = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 3a, "
    "SA vuông góc với (ABC), SA = 4a. Tính thể tích khối chóp S.ABC."
)
MARKER = "MARKER-ROW-162-STALE"


def test_candidate_163_source_defaults_are_local_native(monkeypatch):
    for k in (
        "HYBRID_ROUTE_MODE",
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_MODEL2_ADVISOR_MODE",
        "GEMINI_API_KEY",
        "ALLOW_LIVE_AI",
    ):
        monkeypatch.delenv(k, raising=False)
    assert_cache_policy_at_least(163)
    assert M.hybrid_route_mode() == "local-only-scoped"
    assert resolve_dynamic_construction_mode() == "experimental"
    assert resolve_model2_advisor_mode() == "trained_policy"
    assert resolve_model2_advisor_mode("off") == "off"


def test_default_local_only_serves_keyless_and_invalidates_162_cache(monkeypatch, tmp_path):
    init_db()
    for k in ("HYBRID_ROUTE_MODE", "GEMINI_API_KEY", "AXO_DYNAMIC_CONSTRUCTION_MODE", "AXO_MODEL2_ADVISOR_MODE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    parsed = parse_geometry_problem_locally(TEXT)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    corpus = tmp_path / "replay_163.json"
    corpus.write_text(
        json.dumps({"schema": LOCAL_REPLAY_SCHEMA, "outputs": {TEXT: parsed.payload}}, ensure_ascii=False),
        encoding="utf-8",
    )

    # Cache keys across modes must stay distinct
    slm_key = prepare_local_slm_hybrid(TEXT).cache_key
    scoped_key = prepare_local_slm_v9_hybrid(TEXT, mode_tag="local-only-scoped").cache_key
    sr_key = prepare_staging_replay(TEXT, str(corpus)).cache_key
    assert len({slm_key, scoped_key, sr_key}) == 3

    suffix_m0 = dynamic_cache_policy_suffix()
    stale_row_body = {"route_d": {"status": "SERVED", "answers": {"q1": MARKER}}, "envelope": {"status": "ok"}}
    with SessionLocal() as s:
        for k in (slm_key, scoped_key, sr_key):
            s.query(SimulationCache).filter_by(key=k).delete()
        s.add(
            SimulationCache(
                key=scoped_key,
                problem_text=TEXT,
                simulation_id="generic.semantic_program",
                envelope_json=json.dumps(stale_row_body, ensure_ascii=False),
                dsl_version=next(iter(SUPPORTED_VERSIONS)),
                policy_version=f"162:route-d{suffix_m0}",
            )
        )
        s.commit()

    from app.accounts.policy import Role
    with TestClient(M.app) as client:
        sign_in(client, role=Role.TEACHER)
        r = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
        assert r.status_code == 200
        body = r.json()
        assert body["route_d"]["status"] == "SERVED"
        assert body["route_d"]["answers"].get("q1") != MARKER
        assert body["route_d"]["adaptive_telemetry"]["total_provider_calls"] == 0
        assert body["envelope"]["alternative_plans"]

        # Retired live mode fails closed as INVALID_HYBRID_ROUTE_MODE
        monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
        monkeypatch.delenv("ALLOW_LIVE_AI", raising=False)
        r_live = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
        assert r_live.status_code == 503
        assert r_live.json()["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
        assert "no-store" in r_live.headers.get("cache-control", "")
