# -*- coding: utf-8 -*-
"""Coordinated Integration Shared Contract Tests (P1, P2, P4) — 100% offline (`ALLOW_LIVE_AI=0`)."""
from __future__ import annotations

import os
from pathlib import Path

from app.ai.hybrid_offline import (
    ReplayExtractor,
    hybrid_offline_policy,
    prepare_local_slm_hybrid,
    prepare_local_slm_v9_hybrid,
    prepare_staging_replay,
    run_hybrid_offline,
)
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.ai.local_slm_runtime import compute_model1_semantic_fingerprint
from app.ai.typed_fact_next_extraction import TransportExtractor, extract_typed_fact_next_v2
from app.runtime_identity import semantic_environment_fingerprint, semantic_environment_hash
from app.simulation.construction.answer_equivalence import _compare_values


def test_p1_runtime_identity_binds_force_recompute_fp_and_dynamic_surface(monkeypatch):
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "off")
    fp_default = semantic_environment_fingerprint()
    h_default = semantic_environment_hash()
    assert fp_default["model1_semantic_fingerprint"] == compute_model1_semantic_fingerprint(force_recompute=True)

    sample = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA vuông góc với (ABC), SA = 5. Tính khoảng cách từ A đến (SBC)."
    k_slm_v5_off = prepare_local_slm_hybrid(sample).cache_key
    k_slm_off = prepare_local_slm_v9_hybrid(sample).cache_key

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "feature_ranker")
    fp_dyn = semantic_environment_fingerprint()
    assert semantic_environment_hash() != h_default
    assert fp_dyn["dynamic_construction_surface"] != fp_default["dynamic_construction_surface"]
    assert prepare_local_slm_hybrid(sample).cache_key != k_slm_v5_off
    assert prepare_local_slm_v9_hybrid(sample).cache_key != k_slm_off
    assert prepare_local_slm_v9_hybrid(sample, model_key="v7").cache_key != k_slm_off

    monkeypatch.setenv("AXO_MODEL2_ADVISOR_MODE", "needle3")
    assert semantic_environment_fingerprint()["dynamic_construction_surface"] != fp_dyn["dynamic_construction_surface"]


def test_p1_staging_replay_rotates_under_dynamic_mode_and_stat_cache_isolated(monkeypatch, tmp_path):
    sample = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2, SA = 3, SA ⊥ (ABC). Tính thể tích khối chóp S.ABC."
    corpus = tmp_path / "corpus.json"
    lp = parse_geometry_problem_locally(sample)
    assert lp.status == "LOCAL_PARSE_COMPLETE" and lp.payload is not None
    import json

    corpus.write_text(
        json.dumps({"schema": "hybrid-v2-local-replay-corpus/1", "outputs": {sample: lp.payload}}),
        encoding="utf-8",
    )
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
    k_off = prepare_staging_replay(sample, str(corpus)).cache_key
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    k_on = prepare_staging_replay(sample, str(corpus)).cache_key
    assert k_off != k_on


def test_p2_wire_diagnostics_hook_captures_secret_free_shape_offline(monkeypatch):
    text = "Cho hình chóp S.ABC có đáy là tam giác vuông tại B, AB = 3, BC = 4, SA = 5, SA ⊥ (ABC). Tính thể tích."
    raw_wire = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": (
                                '{"schema_version": "typed-fact-next/2", "solids": [{"solid_id": "s1"}], '
                                '"api_key": "AIzaSySecretInnerShouldBeRedacted", '
                                '"premises": [{"kind": "segment_length", "args": ["A", "B", "3"]}], '
                                '"relations": [{"kind": "mystery_rel", "args": []}], "math_goals": []}'
                            )
                        }
                    ]
                }
            }
        ],
        "api_key": "AIzaSySecretTokenShouldBeRedacted",
    }
    monkeypatch.setenv("AXO_CAPTURE_WIRE_DIAGNOSTICS", "1")
    ext = extract_typed_fact_next_v2(text, TransportExtractor(lambda _req: raw_wire))
    assert ext.payload is None and ext.code == "INVALID_TYPED_FACT_NEXT"
    diag = ext.diagnostics.get("wire_diagnostic")
    assert isinstance(diag, dict) and diag["diagnostic_schema"] == "typed-fact-next-wire-diagnostic/1"
    shape_text = str(diag.get("shape") or "")
    assert "'len': 3" in shape_text and "mystery_rel" in shape_text
    assert "AIza" not in str(diag) and "<REDACTED>" in str(diag)
    assert "Tam giác vuông" not in str(diag) and text[:20] not in str(diag)


def test_p4_hybrid_offline_typed_fact_next_v2_attaches_plans_and_radical_agreement(monkeypatch):
    # `answers_agree` was superseded by the exact comparator at the Session 2 delta merge; same radical contract.
    hy = {"coef": "15√34/34", "dim": 1, "unit": None}
    assert _compare_values("length", hy, {"coef": "15*sqrt(34)/34", "dim": 1, "unit": None})[0] == "EQUIVALENT"
    assert _compare_values("length", hy, {"coef": "14*sqrt(34)/34", "dim": 1, "unit": None})[0] == "NOT_EQUIVALENT"

    text = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA vuông góc với mặt phẳng (ABC) và SA = 5. Tính khoảng cách từ A đến mặt phẳng (SBC)."
    lp = parse_geometry_problem_locally(text)
    assert lp.status == "LOCAL_PARSE_COMPLETE" and lp.payload is not None

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
    off_res = run_hybrid_offline(
        lp.payload["problem_text"],
        ReplayExtractor({lp.payload["problem_text"]: lp.payload}),
        policy=hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}),
    )
    assert off_res.response["route_d"]["status"] == "SERVED"
    assert "alternative_plans" not in off_res.response["envelope"]

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    on_res = run_hybrid_offline(
        lp.payload["problem_text"],
        ReplayExtractor({lp.payload["problem_text"]: lp.payload}),
        policy=hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}),
    )
    assert on_res.response["route_d"]["status"] == "SERVED"
    assert on_res.response["route_d"]["answers"] == off_res.response["route_d"]["answers"]
    assert len(on_res.response["envelope"].get("alternative_plans") or []) >= 2
    assert on_res.response["envelope"]["dynamic_construction"]["answers"] == on_res.response["route_d"]["answers"]
