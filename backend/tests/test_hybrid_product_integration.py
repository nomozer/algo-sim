# -*- coding: utf-8 -*-
"""Real Product Integration — selectable Hybrid `/4` runtime (`HYBRID_ROUTE_MODE`), cache invalidation,
infrastructure-failure vs mathematical-refusal separation, secret redaction, diagnostics and rollback.

Covers Master Task §IV, §VII, §VIII, §X:
- `HYBRID_ROUTE_MODE=off` (default): `LLM_ONLY` unchanged, zero Route D imports (`D-01`).
- `HYBRID_ROUTE_MODE=staging-replay`: works across local and Docker bridge IPs, marks `REPLAY_STAGING_SIMULATED`,
  separates missing/corrupt staging corpus (`503 INFRASTRUCTURE_FAILURE`) from math/clarification refusals (`200`).
- `HYBRID_ROUTE_MODE=live`: requires `ALLOW_LIVE_AI=1` + `GEMINI_API_KEY`, runs `TransportExtractor` -> `/4`,
  binds cache to `{route, model, extraction_surface, route_d_surface, exact_source}`, maps provider/technical faults
  to sanitized `502`/`503`/`504` (`INFRASTRUCTURE_FAILURE`) without leaking keys/tracebacks or falling back to `LLM_ONLY`.
"""
from __future__ import annotations

from copy import deepcopy
import json

import pytest
from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import main as main_module
from app.ai import hybrid_offline as H
from app.ai import typed_fact_next_extraction as E
from app.main import _cache_key, app
from app.persistence import db as db_module
from app.persistence.db import Base, SimulationCache
from app.runtime_identity import runtime_identity
from tests.geometry.test_route_d_unresolved_clarification import GOC_CHIEU, _only as _clarify_payload
from tests.geometry.test_typed_fact_next_v2_distance_bridge import _prism

DOCKER_BRIDGE_CLIENT = ("172.18.0.5", 44120)
SECRET_KEY = "AQ." + "Ab8RN6L_TEST_DO_NOT_LEAK_SECRET_KEY_VALUE_1234567890"


@pytest.fixture(autouse=True)
def isolated_sqlite_db(tmp_path, monkeypatch):
    test_db = tmp_path / "hybrid_product_integration_test.db"
    test_engine = create_engine(f"sqlite:///{test_db}", connect_args={"check_same_thread": False})
    TestSession = sessionmaker(bind=test_engine, autoflush=False)
    Base.metadata.create_all(test_engine)
    monkeypatch.setattr(db_module, "engine", test_engine)
    monkeypatch.setattr(db_module, "SessionLocal", TestSession)
    monkeypatch.setattr(main_module, "SessionLocal", TestSession)
    import app.accounts.router as router_module      # sessions and the usage ledger live behind the accounts router
    monkeypatch.setattr(router_module, "SessionLocal", TestSession)
    yield TestSession
    test_engine.dispose()


def _post(text: str, client=DOCKER_BRIDGE_CLIENT, *, role=None):
    from app.accounts.policy import Role
    from tests.route_client import route_client
    return route_client(app, role=(role if role is not None else Role.TEACHER), client=client).post(
        "/api/analyze", json={"input": {"type": "text", "content": text}}
    )


def _gemini_ok_body(payload: dict) -> dict:
    return {
        "candidates": [{
            "finishReason": "STOP",
            "content": {"parts": [{"text": json.dumps(payload, ensure_ascii=False)}]},
        }],
        "usageMetadata": {"promptTokenCount": 120, "candidatesTokenCount": 80, "totalTokenCount": 200},
    }


@pytest.fixture
def staging_env(tmp_path, monkeypatch):
    prism = _prism()
    clarify = _clarify_payload()
    contradict = deepcopy(prism)
    contradict["problem_text"] = prism["problem_text"].replace("AA' = 12.", "AA' = 12. BC = 11.")
    contradict["premises"].append(
        {"kind": "segment_length", "args": {"segment": ["B", "C"], "value": "11"}, "quote": "BC = 11."}
    )
    corpus_path = tmp_path / "staging-corpus.json"
    corpus_path.write_text(
        json.dumps(
            {
                "schema": H.LOCAL_REPLAY_SCHEMA,
                "outputs": {
                    prism["problem_text"]: prism,
                    GOC_CHIEU: clarify,
                    contradict["problem_text"]: contradict,
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("ALLOW_LIVE_AI", raising=False)
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus_path))
    assert not hasattr(main_module, "run_pipeline")
    yield prism, contradict, corpus_path


def test_default_hybrid_route_mode_is_local_only_scoped_and_off_or_unknown_is_invalid(monkeypatch):
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    assert main_module.hybrid_route_mode() == "local-only-scoped"
    for invalid_mode in ("off", "unexpected-mode"):
        monkeypatch.setenv("HYBRID_ROUTE_MODE", invalid_mode)
        assert main_module.hybrid_route_mode() == "invalid"
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    ident = runtime_identity()
    assert ident["hybrid_route"]["mode"] == "local-only-scoped"
    assert ident["hybrid_route"]["enabled"] is True
    assert ident["hybrid_route"]["adapter_version"] == "hybrid-simulation-adapter/4" 


def test_staging_replay_serves_docker_bridge_client_with_explicit_simulated_marker_and_cache(staging_env, monkeypatch):
    prism, _, _ = staging_env
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    first = _post(prism["problem_text"], client=DOCKER_BRIDGE_CLIENT)
    assert first.status_code == 200
    assert "no-store" in first.headers["cache-control"]
    assert first.headers["x-algosim-cache"] == "miss"
    body = first.json()
    assert body["schema_version"] == "hybrid-route-d-simulation/4"
    assert body["route_d"]["status"] == "SERVED"
    assert body["route_d"]["extraction_mode"] == "REPLAY_STAGING_SIMULATED"
    assert body["route_d"]["answer_exact"]["q"]["coef"] == "12"
    assert body["envelope"]["status"] == "ok"

    second = _post(prism["problem_text"], client=DOCKER_BRIDGE_CLIENT)
    assert second.status_code == 200 and second.headers["x-algosim-cache"] == "hit"
    assert second.json() == body


def test_staging_replay_preserves_clarification_and_contradiction_without_fallback(staging_env, monkeypatch):
    _, contradict, _ = staging_env
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")

    clar_res = _post(GOC_CHIEU, client=DOCKER_BRIDGE_CLIENT)
    assert clar_res.status_code == 200 and clar_res.headers["x-algosim-cache"] == "none"
    clar_body = clar_res.json()
    assert clar_body["route_d"]["status"] == "REFUSED"
    assert clar_body["envelope"]["reason_code"] == "AMBIGUOUS_FACT"
    assert clar_body["route_d"]["refusal"]["clarification"]["schema_version"] == "route-d-clarification/1"
    assert "hình chiếu" in clar_body["route_d"]["refusal"]["clarification"]["question"]

    con_res = _post(contradict["problem_text"], client=DOCKER_BRIDGE_CLIENT)
    assert con_res.status_code == 200 and con_res.headers["x-algosim-cache"] == "none"
    con_body = con_res.json()
    assert con_body["route_d"]["status"] == "REFUSED"
    assert con_body["envelope"]["reason_code"] == "INCONSISTENT_FACTS"
    assert "scene3d" not in con_body["envelope"]


def test_staging_replay_missing_or_corrupt_corpus_is_503_infrastructure_failure(staging_env, monkeypatch, tmp_path):
    prism, _, _ = staging_env
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(tmp_path / "missing-corpus.json"))
    res = _post(prism["problem_text"])
    assert res.status_code == 503
    assert res.headers["cache-control"] == "no-store"
    body = res.json()
    assert body["reason_code"] == "STAGING_CORPUS_UNAVAILABLE"
    assert body["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert "route_d" not in body


def test_staging_replay_refuses_direct_image_before_vision_ingestion(staging_env, monkeypatch):
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("GEMINI_API_KEY", SECRET_KEY)

    async def vision_must_not_run(*_a, **_k):
        raise AssertionError("Vision ingestion ran in staging-replay")

    monkeypatch.setattr(main_module, "ingest_to_text", vision_must_not_run)
    from tests.route_client import route_client
    res = route_client(app, client=DOCKER_BRIDGE_CLIENT).post(
        "/api/analyze",
        json={"input": {"type": "image", "content": "not-base64", "mime_type": "image/png"}},
    )
    assert res.status_code == 400
    assert res.json()["reason_code"] == "IMAGE_DIRECT_UNSUPPORTED"


@pytest.mark.parametrize("retired_mode", ["live", "local-first", "local-shadow"])
def test_retired_cloud_modes_fail_closed_without_secret_leak(staging_env, monkeypatch, retired_mode):
    prism, _, _ = staging_env
    monkeypatch.setenv("HYBRID_ROUTE_MODE", retired_mode)
    monkeypatch.setenv("GEMINI_API_KEY", SECRET_KEY)
    monkeypatch.setenv("ALLOW_LIVE_AI", "1")
    res = _post(prism["problem_text"])
    assert res.status_code == 503
    assert res.headers["cache-control"] == "no-store"
    body = res.json()
    assert body["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
    assert body["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert "route_d" not in body
    assert SECRET_KEY not in res.text


def test_local_only_scoped_domain_gate_runs_before_extraction_and_caches(staging_env, monkeypatch):
    prism, _, _ = staging_env
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", SECRET_KEY)

    oos = _post("Viết chương trình sắp xếp mảng tăng dần bằng thuật toán QuickSort.")
    assert oos.status_code == 200
    assert oos.json()["failure_category"] == "out_of_scope"

    r_miss = _post(prism["problem_text"])
    assert r_miss.status_code == 200 and r_miss.headers["x-algosim-cache"] == "miss"
    body = r_miss.json()
    assert body["schema_version"] == "hybrid-route-d-simulation/4"
    assert body["route_d"]["status"] == "SERVED"
    assert body["route_d"]["answer_exact"]["q1"]["coef"] == "12"
    assert SECRET_KEY not in r_miss.text

    r_hit = _post(prism["problem_text"])
    assert r_hit.status_code == 200 and r_hit.headers["x-algosim-cache"] == "hit"


@pytest.mark.parametrize(
    "code,expected_status",
    [
        ("PROVIDER_ERROR", 502),
        ("NO_CANDIDATE", 502),
        ("PROVIDER_BLOCKED", 502),
        ("RESPONSE_TRUNCATED", 502),
        ("JSON_INVALID", 502),
        ("HYBRID_DEADLINE_EXCEEDED", 504),
    ],
)
def test_infrastructure_fault_codes_map_to_sanitized_http_errors(code, expected_status):
    resp = main_module._hybrid_infra_error(code, local_only=True)
    assert resp.status_code == expected_status
    assert resp.headers["cache-control"] == "no-store"
    body = json.loads(resp.body.decode("utf-8"))
    assert body["reason_code"] == code
    assert body["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert "route_d" not in body
    assert "Traceback" not in resp.body.decode("utf-8")


def test_rollback_to_off_and_runtime_identity_without_gemini_fields(staging_env, monkeypatch):
    prism, _, _ = staging_env
    monkeypatch.delenv("HYBRID_ROUTE_MODE", raising=False)
    ident = runtime_identity()
    assert "local_slm_model" in ident
    assert "gemini_model" not in ident
    assert SECRET_KEY not in json.dumps(ident, ensure_ascii=False)

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "off")
    res_off = _post(prism["problem_text"])
    assert res_off.status_code == 503
    assert res_off.json()["reason_code"] == "INVALID_HYBRID_ROUTE_MODE"
    assert res_off.json()["failure_kind"] == "INFRASTRUCTURE_FAILURE"


def test_staging_replay_serves_and_refuses_all_16_scope_classes():
    # The committed corpus (INPUT_RUN_DIR); RUN_DIR is where a re-export writes (C176: never into the repo).
    from scripts.export_hybrid_product_integration_corpus import INPUT_RUN_DIR as RUN_DIR, verify_16_classes

    corpus_path = RUN_DIR / "product-integration-staging-corpus.json"
    assert corpus_path.is_file(), f"Missing staging corpus {corpus_path}"
    receipt, fe_fixtures = verify_16_classes(corpus_path)
    assert receipt["categories_total"] == 16
    assert receipt["categories_passed"] == 16
    assert receipt["cases_total"] >= 40
    assert len({f["category"] for f in fe_fixtures}) == 16


# Removed test_live_mode_non_finite_timeout_env and test_live_transport_upstream_httpx_timeout
# as cloud live transport was decommissioned in local-native architecture.


def test_staging_replay_corpus_is_memoized_and_copies_single_entry(staging_env, monkeypatch):
    prism, _, corpus_path = staging_env
    H._REPLAY_CORPUS_CACHE.clear()
    read_calls = [0]
    real_loads = json.loads

    def counting_loads(s, *a, **kw):
        if isinstance(s, str) and H.LOCAL_REPLAY_SCHEMA in s:
            read_calls[0] += 1
        return real_loads(s, *a, **kw)

    monkeypatch.setattr(H.json, "loads", counting_loads)
    p1 = H.prepare_staging_replay(prism["problem_text"], str(corpus_path))
    p2 = H.prepare_staging_replay("Đề không có trong kho.", str(corpus_path))
    assert p1 is not None and p1.recorded is not None
    assert p2 is not None and p2.recorded is None
    assert read_calls[0] == 1


def test_stated_line_perpendicular_to_base_is_drawn_with_exact_witness_and_edges_are_not_duplicated(
        staging_env, monkeypatch):
    """«hình chiếu vuông góc của A′ lên (ABC) là H» is a GIVEN ⊥ relation: the scene draws A′H (no solid edge) and the
    exact right-angle witness sits on it; «SA ⊥ (ABCD)» keeps its witness on the lateral edge SA, no second segment."""
    from scripts.export_hybrid_product_integration_corpus import INPUT_RUN_DIR as RUN_DIR

    corpus = RUN_DIR / "product-integration-staging-corpus.json"
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "staging-replay")
    monkeypatch.setenv("HYBRID_REPLAY_CORPUS", str(corpus))
    texts = {c["case_id"]: c for cat in json.loads(
        (RUN_DIR / "product-integration-16-classes-verification.json").read_text(encoding="utf-8"))["categories"]
        for c in cat["cases"]}

    oblique = _post(texts["S2-B-A03_control_with_dimensions"]["problem_text"]).json()
    assert oblique["route_d"]["status"] == "SERVED" and oblique["route_d"]["answers"] == {"mg1": "√3"}
    segs = [o for o in oblique["envelope"]["scene3d"]["objects"] if o["type"] == "segment3"]
    height = [o for o in segs if set(o.get("endpoint_ids") or ()) == {"A_prime", "H"}]
    assert len(height) == 1, [o["id"] for o in segs]
    assert height[0]["notation"] == "A′H"
    w = height[0]["perpendicular_witness"]
    assert w and w["from"] == "A_prime" and w["foot_id"] == "H"

    pyramid = _post(texts["S2-B-I07_ve_va_tinh"]["problem_text"]).json()
    assert pyramid["route_d"]["answers"] == {"mg1": "8/3"}
    sa = [o for o in pyramid["envelope"]["scene3d"]["objects"]
          if o["type"] == "segment3" and set(o.get("endpoint_ids") or ()) == {"S", "A"}]
    assert [o["id"] for o in sa] == ["canh_ben_S_A"] and sa[0].get("perpendicular_witness")


@pytest.mark.parametrize("phrasing", ["perpendicular", "altitude"])
def test_stated_perpendicular_to_a_non_vertex_foot_is_drawn_once_in_learner_order(phrasing):
    """«SH ⊥ (ABCD)» and «SH là đường cao», H the midpoint of AB: both normalize through `_rang_buoc_vuong()` and both
    place S, so both draw SH once with an exact witness; V = 4 unchanged; construction order O1–O4 clean."""
    from app.ai.function_route import run_fact_route
    from tests.geometry import hybrid_compiler_benchmark as HB
    from tests.geometry.construction_sequencing import check

    q = ["Cho hình chóp S.ABCD.", "Đáy ABCD là hình vuông cạnh 2.", "Gọi H là trung điểm AB."]
    facts = [HB._f("f1", "solid", q[0], solid="S.ABCD", solid_type="pyramid"),
             HB._f("f2", "polygon_shape", q[1], points=list("ABCD"), shape="square", value="2"),
             HB._f("f3", "point_def", q[2], point="H", point_kind="midpoint", points=["A", "B"])]
    rel = (HB._f("f4", "perpendicular", "SH vuông góc với (ABCD).", points_a=["S", "H"], points_b=list("ABCD"))
           if phrasing == "perpendicular" else
           HB._f("f4", "altitude", "SH là đường cao của hình chóp S.ABCD.", points=["S", "H"], solid="S.ABCD"))
    q, facts = HB._with((q, facts), rel, HB._f("f5", "length", "SH = 3.", points=["S", "H"], measure="segment", value="3"),
                        HB._ask("q", "Tính thể tích khối chóp S.ABCD.", "volume", solid="S.ABCD"))
    r = run_fact_route(" ".join(q), {"facts": facts})
    assert r.status == "SERVED" and r.answers == {"q": "4"}, (r.code, r.reason)
    sh = [o for o in r.scene3d["objects"] if o["type"] == "segment3" and set(o.get("endpoint_ids") or ()) == {"S", "H"}]
    assert len(sh) == 1 and sh[0]["perpendicular_witness"]["foot_id"] == "H"
    assert check(r.scene3d) == {"O1": [], "O2": [], "O3": [], "O4": []}
