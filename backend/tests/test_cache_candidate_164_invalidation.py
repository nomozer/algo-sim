# -*- coding: utf-8 -*-
"""CACHE_VERSION 163 -> 164 (`coordinated-geometry-integration-learnable-policy`, Candidate 164):
Verifies un-overridden `HYBRID_ROUTE_MODE` source default stays `local-only-scoped`,
works cleanly without `GEMINI_API_KEY` or external AI (`ALLOW_LIVE_AI=0`),
invalidates stale `163:route-d*` cache rows, distinguishes `dynamic_cache_policy_suffix()`
between default `off` (`M0`) and opt-in `trained_policy` pinned to `axo-construction-policy-v5.json`,
and preserves explicit `HYBRID_ROUTE_MODE=live` rollback safety.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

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
MARKER = "MARKER-ROW-163-STALE"
V5_ARTIFACT = (
    Path(__file__).resolve().parents[1]
    / "app"
    / "simulation"
    / "construction"
    / "policy_artifacts"
    / "axo-construction-policy-v5.json"
)


def test_candidate_164_source_defaults_and_opt_in_v5_suffix(monkeypatch):
    for k in (
        "HYBRID_ROUTE_MODE",
        "AXO_DYNAMIC_CONSTRUCTION_MODE",
        "AXO_MODEL2_ADVISOR_MODE",
        "AXO_MODEL2_POLICY_PATH",
        "AXO_MODEL2_POLICY_SHA256",
        "GEMINI_API_KEY",
        "ALLOW_LIVE_AI",
    ):
        monkeypatch.delenv(k, raising=False)
    assert_cache_policy_at_least(164)
    assert M.hybrid_route_mode() == "local-only-scoped"
    assert resolve_dynamic_construction_mode() == "experimental"
    assert resolve_model2_advisor_mode() == "trained_policy"

    suffix_default = dynamic_cache_policy_suffix()
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
    suffix_off = dynamic_cache_policy_suffix()
    v5_sha = hashlib.sha256(V5_ARTIFACT.read_bytes()).hexdigest()
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "trained_policy")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json")
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", v5_sha)
    suffix_v5 = dynamic_cache_policy_suffix()
    assert suffix_off != suffix_v5
    assert suffix_default == suffix_v5  # Step 21 Option 1 default matches explicit Adaptive V5 pin
    assert suffix_off.startswith(":dyn:") and suffix_v5.startswith(":dyn:")


def test_default_local_only_serves_keyless_and_invalidates_163_cache(monkeypatch, tmp_path):
    init_db()
    for k in ("HYBRID_ROUTE_MODE", "GEMINI_API_KEY", "AXO_DYNAMIC_CONSTRUCTION_MODE", "AXO_MODEL2_ADVISOR_MODE"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    parsed = parse_geometry_problem_locally(TEXT)
    assert parsed.status == "LOCAL_PARSE_COMPLETE"
    corpus = tmp_path / "replay_164.json"
    corpus.write_text(
        json.dumps({"schema": LOCAL_REPLAY_SCHEMA, "outputs": {TEXT: parsed.payload}}, ensure_ascii=False),
        encoding="utf-8",
    )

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
                policy_version=f"163:route-d{suffix_m0}",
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

        monkeypatch.setenv("HYBRID_ROUTE_MODE", "live")
        monkeypatch.delenv("ALLOW_LIVE_AI", raising=False)
        r_live = client.post("/api/analyze", json={"input": {"type": "text", "content": TEXT}})
        assert r_live.status_code == 503
        assert r_live.json()["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
        assert "no-store" in r_live.headers.get("cache-control", "")
