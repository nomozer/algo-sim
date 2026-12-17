# -*- coding: utf-8 -*-
"""Model 1 Phase 1 Optimization regression & unit test suite (B1 closure, B2 runtime profile & cache, Phase C learning)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.ai import local_geometry_parser as LGP
from app.ai import local_slm_extractor as LSE
from app.ai import local_slm_runtime as LSR
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding, sentence_has_unsafe_polarity_or_role
from scripts.verified_corrective_lifecycle import audit_model1_datasets, capture_and_verify_model1_experience


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.delenv("LOCAL_SLM_RUNTIME_PROFILE", raising=False)
    monkeypatch.delenv("LOCAL_SLM_B1_CLOSURE", raising=False)
    monkeypatch.delenv("LOCAL_SLM_THREADS", raising=False)
    monkeypatch.delenv("LOCAL_SLM_CTX_SIZE", raising=False)
    monkeypatch.delenv("LOCAL_SLM_MAX_QUEUE", raising=False)
    monkeypatch.delenv("LOCAL_ROUTE_DEADLINE_S", raising=False)
    LSE.clear_grammar_cache()
    yield
    LSE.clear_grammar_cache()


# ---------------------------------------------------------------------------
# Pillar 1 (B1): Semantic & GBNF Grammar Guards (zero live SLM needed)
# ---------------------------------------------------------------------------


def test_b1_perp_lp_excludes_inplane_segments_and_rejects_expansion() -> None:
    text = (
        "Cho hình lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh 2a, "
        "AA' vuông góc với (ABCD) và AA' = 3a. Tính thể tích khối lăng trụ ABCD.A'B'C'D'."
    )
    ctx = LSE.build_compact_clause_context(text)
    gram_b1 = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE)
    # In-plane segment AB is subset of plane ABCD and must never be admissible in perplp alternatives
    assert '"\\"AB\\",\\"b\\":\\"ABCD\\""' not in gram_b1
    assert '"\\"AA\'\\",\\"b\\":\\"ABCD\\""' in gram_b1

    # Even if raw SLM output tried to emit in-plane perp_lp(AB, ABCD), lowering must fail closed / reject
    forged_raw = {
        "s": [0, "pri", "ABCD.A'B'C'D'", 1],
        "r": [
            {"c": 0, "p": "reg_poly", "a": "ABCD", "q": "2a"},
            {"c": 0, "p": "perp_lp", "a": "AB", "b": "ABCD"},
            {"c": 0, "p": "len", "a": "AA'", "q": "3a"},
        ],
        "g": [{"c": 1, "t": "vol", "tgt": "ABCD.A'B'C'D'"}],
        "u": [],
    }
    payload, diag = LSE.validate_and_lower_compact_clause(
        ctx=ctx,
        raw_slm_json=forged_raw,
        closure_mode=LSE.V9_CLOSURE_MODE,
        allow_parser_reconcile=False,
    )
    assert payload is None or not any(
        p.get("kind") == "perpendicular_line_plane"
        and set(p.get("args", {}).get("line", ())).issubset({"A", "B", "C", "D"})
        for p in (payload.get("premises") or ())
    )
    assert diag is not None


def test_b1_dist_line_line_grammar_disambiguation() -> None:
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với (ABCD), SA = 2a. "
        "Tính khoảng cách giữa hai đường thẳng AB và SC."
    )
    ctx = LSE.build_compact_clause_context(text)
    gram = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE)
    assert '"\\"dist_line_line\\""' in gram
    assert '"\\"dist_pt_line\\""' not in gram
    assert '"\\"dist_pt_plane\\""' not in gram


def test_b1_proof_and_yesno_goal_suppression() -> None:
    proof_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA = a vuông góc với (ABCD). "
        "Chứng minh rằng BC vuông góc với (SAB)."
    )
    ctx_p = LSE.build_compact_clause_context(proof_text)
    gram_p = LSE.build_compact_grammar_for_context(ctx_p, closure_mode=LSE.V9_CLOSURE_MODE)
    # Marked goal clause is excluded so proof goals cannot be hallucinated into metric goals
    assert '"\\"c\\":1,\\"t\\":' not in gram_p

    # Explicit _convert_compact_goal on proof/yes-no clause returns no metric goal under B1
    yn_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA = a vuông góc với (ABCD). "
        "BC có vuông góc với (SAB) không?"
    )
    ctx_yn = LSE.build_compact_clause_context(yn_text)
    gram_yn = LSE.build_compact_grammar_for_context(ctx_yn, closure_mode=LSE.V9_CLOSURE_MODE)
    assert '"\\"c\\":1,\\"t\\":' not in gram_yn


def test_b1_vn14_surface_closure_and_negative_polarity_guards(monkeypatch: pytest.MonkeyPatch) -> None:
    pos = (
        "Cho hình chóp S.ABCD nhận ABCD làm đáy là hình vuông cạnh a, "
        "SA nằm theo phương vuông góc với đáy (ABCD), SA = 2a. "
        "Tính khoảng cách từ A đến (SBC) là bao nhiêu?"
    )
    n_on = normalize_for_slm_grounding(pos, normalizer_version="v4")
    assert n_on.changed is True
    assert any(st.rule_id.startswith("VN14_") for st in n_on.steps)
    assert "là bao nhiêu" not in n_on.canonical_text.lower()

    # Negative / conditional safety checks
    assert sentence_has_unsafe_polarity_or_role("Biết SA không vuông góc với (ABCD).")[0] is True
    assert sentence_has_unsafe_polarity_or_role("Nếu SA vuông góc với (ABCD) thì tính thể tích.")[0] is True
    neg_prompt = (
        "Cho hình chóp S.ABCD nhận ABCD làm đáy là hình vuông cạnh a, "
        "SA không vuông góc với (ABCD). Tính thể tích khối chóp S.ABCD."
    )
    n_neg = normalize_for_slm_grounding(neg_prompt, normalizer_version="v4")
    assert "không vuông góc" in n_neg.canonical_text.lower()

    # B0 rollback toggle disables VN14 rules cleanly
    monkeypatch.setenv("LOCAL_SLM_B1_CLOSURE", "0")
    n_off = normalize_for_slm_grounding(pos, normalizer_version="v4")
    assert not any(st.rule_id.startswith("VN14_") for st in n_off.steps)


# ---------------------------------------------------------------------------
# Pillar 3 & 4 (B2): Runtime Profile, Cgroup Cap, Queue/Ctx, GBNF LRU, SHA-256 & RSS
# ---------------------------------------------------------------------------


def test_b2_runtime_profile_defaults_and_b0_rollback(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert LSR.resolve_runtime_profile() == "b2"
    assert LSR.resolve_default_ctx_size() == 1536
    assert LSE.resolve_compact_slm_ctx_size() == 1536
    assert LSR.resolve_default_max_queue() == 16
    assert LSR.resolve_default_local_route_deadline_s() == pytest.approx(45.0)
    assert LSR.resolve_default_threads() == max(1, min(6, LSR._detect_effective_cpu_limit()))

    # B0 rollback restores legacy runtime profile defaults cleanly
    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "b0")
    assert LSR.resolve_runtime_profile() == "b0"
    assert LSR.resolve_default_ctx_size() == 2048
    assert LSE.resolve_compact_slm_ctx_size() == 2048
    assert LSR.resolve_default_max_queue() == 4
    assert LSR.resolve_default_local_route_deadline_s() == pytest.approx(30.0)

    # Cgroup 2-vCPU auto-cap respected identically under B2
    monkeypatch.delenv("LOCAL_SLM_RUNTIME_PROFILE", raising=False)
    monkeypatch.setattr(LSR, "_detect_effective_cpu_limit", lambda: 2)
    assert LSR.resolve_default_threads() == 2
    monkeypatch.setenv("LOCAL_SLM_THREADS", "4")
    assert LSR.resolve_default_threads() == 4


def test_b2_gbnf_lru_cache_hit_miss_parity_and_b0_bypass(monkeypatch: pytest.MonkeyPatch) -> None:
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 3a. Tính thể tích khối chóp S.ABC."
    )
    ctx = LSE.build_compact_clause_context(text)
    LSE.clear_grammar_cache()
    assert LSE.get_grammar_cache_stats() == {"size": 0, "hits": 0, "misses": 0}

    g1 = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE)
    assert LSE.get_grammar_cache_stats() == {"size": 1, "hits": 0, "misses": 1}

    g2 = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE)
    assert g2 == g1
    assert LSE.get_grammar_cache_stats() == {"size": 1, "hits": 1, "misses": 1}

    # Switching LOCAL_SLM_B1_CLOSURE changes key cleanly (no stale cross-mode collision)
    monkeypatch.setenv("LOCAL_SLM_B1_CLOSURE", "0")
    g_b0_mode = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE)
    assert LSE.get_grammar_cache_stats()["size"] == 2
    assert isinstance(g_b0_mode, str) and len(g_b0_mode) > 0

    # Under LOCAL_SLM_RUNTIME_PROFILE=b0, LRU cache is bypassed cleanly
    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "b0")
    LSE.clear_grammar_cache()
    g_uncached = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE)
    assert g_uncached == g_b0_mode
    assert LSE.get_grammar_cache_stats() == {"size": 0, "hits": 0, "misses": 0}


def test_b2_sha256_stat_cache_and_process_memory_info(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    sample = tmp_path / "model_stub.bin"
    sample.write_bytes(b"axo-model1-sha256-test-payload")
    first_digest = LSR._compute_sha256(sample, force_rehash=True)
    assert len(first_digest) == 64

    # Subsequent call with same (size, mtime_ns) hits _SHA256_STAT_CACHE without calling hashlib.sha256 again
    def _boom(*_args, **_kwargs):
        raise AssertionError("hashlib.sha256 should not be called on stat cache hit")

    monkeypatch.setattr(LSR.hashlib, "sha256", _boom)
    assert LSR._compute_sha256(sample, force_rehash=False) == first_digest

    mem = LSR.get_process_memory_info(None)
    assert mem is not None
    assert float(mem["working_set_mib"]) > 0.0
    assert float(mem["peak_working_set_mib"]) >= float(mem["working_set_mib"])


# ---------------------------------------------------------------------------
# Pillar 2 (Phase C): Corrective Learning Capture & 10-Dim Dataset Quality Audit
# ---------------------------------------------------------------------------


def test_phase_c_capture_and_10_dim_dataset_audit(tmp_path: Path) -> None:
    valid_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 2a. Tính thể tích khối chóp S.ABC."
    )
    parsed = LGP.parse_geometry_problem_locally(valid_text)
    assert parsed.status == LGP.LOCAL_PARSE_COMPLETE and isinstance(parsed.payload, dict)

    ok_cap = capture_and_verify_model1_experience(
        case_id="phase1_unit_ok",
        source_kind="unit_test",
        problem_text=valid_text,
        predicted_structured_output={},
        candidate_corrected_output=parsed.payload,
    )
    assert ok_cap["record"]["verification_status"] == "SOURCE_GATE_AND_KERNEL_VERIFIED"
    assert ok_cap["record"]["dataset_eligibility"] is True

    pii_cap = capture_and_verify_model1_experience(
        case_id="phase1_unit_pii",
        source_kind="unit_test",
        problem_text=f"Email: student@school.edu.vn. {valid_text}",
        predicted_structured_output={},
        candidate_corrected_output=parsed.payload,
    )
    assert pii_cap["record"]["privacy_classification"] == "REJECTED_CONTAINS_PII"
    assert pii_cap["record"]["dataset_eligibility"] is False

    bad_cap = capture_and_verify_model1_experience(
        case_id="phase1_unit_empty",
        source_kind="unit_test",
        problem_text=valid_text,
        predicted_structured_output={},
        candidate_corrected_output=None,
    )
    assert bad_cap["record"]["verification_status"] == "VERIFICATION_REJECTED"
    assert bad_cap["record"]["dataset_eligibility"] is False

    # 10-dimension audit on minimal valid JSONL splits
    def _row(prob: str, s_type: str, prem_p: str, goal_t: str) -> str:
        asst = json.dumps({
            "s": [0, s_type, "S.ABC", 0],
            "r": [{"c": 0, "p": prem_p, "a": "ABC"}],
            "g": [{"c": 1, "t": goal_t, "tgt": "S.ABC"}],
            "u": [],
        }, ensure_ascii=False)
        user_msg = f"Mệnh đề cần trích xuất:\n[0] {prob}\nSolids: none\nEntities: none\nQuantities: none"
        return json.dumps({
            "messages": [
                {"role": "user", "content": user_msg},
                {"role": "assistant", "content": asst},
            ]
        }, ensure_ascii=False)

    (tmp_path / "train_v9.jsonl").write_text(_row(valid_text, "pyr", "right_tri", "volume") + "\n", encoding="utf-8")
    (tmp_path / "val_v9.jsonl").write_text(
        _row("Cho lăng trụ đứng ABC.A'B'C' có đáy ABC đều cạnh a, AA' = a. Tính thể tích.", "pri", "reg_poly", "volume") + "\n",
        encoding="utf-8",
    )
    audit = audit_model1_datasets(
        dataset_dir=tmp_path,
        corrective_records=[ok_cap["record"], pii_cap["record"]],
        holdout_texts_by_suite={"Holdout-Unit": [("H1", "Cho tứ diện đều cạnh 5a. Tính thể tích.")]},
    )
    assert audit["schema_version"] == "axo-model1-dataset-quality-audit/1"
    assert audit["train_val_exact_overlap"] == 0
    assert audit["splits"]["train_v9.jsonl"]["1_schema_validity_rate"] == pytest.approx(1.0)
    assert audit["corrective_curated_summary"]["eligible_records"] == 1
    assert audit["10_benchmark_leakage"]["Holdout-Unit"]["exact_normalized_overlaps_vs_v9_train_val"] == 0
