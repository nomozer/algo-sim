# -*- coding: utf-8 -*-
"""Phase 5 deterministic unit matrix tests for local-native routing (`LocalSlmV9HybridRun`).

Covers (a)-(k) using monkeypatched `air.route_text_input_local_slm`, a spy on
`air.route_text_input`, and verifying retired `_live_provider_transport` / `prepare_local_first_hybrid` are absent.
"""
from __future__ import annotations

from types import SimpleNamespace

from app.ai import adaptive_input_router as air
from app.ai import hybrid_offline as ho
from app.ai import local_slm_extractor as lse
from app.ai import local_slm_runtime as lsr
from app.ai import slm_verified_normalizer as svn


_SAMPLE_TEXT = (
    "Trong không gian, cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, "
    "SA vuông góc với mặt đáy (ABCD) và độ dài SA bằng 3. Tính thể tích khối chóp S.ABCD."
)


def _fake_outcome(
    *,
    status: str,
    reason_code: str | None = None,
    failure_category: str | None = None,
    failure_kind: str | None = None,
    chosen_route: str = "LOCAL_SLM_FALLBACK",
    extraction_mode: str = "LOCAL_SLM_GROUNDED",
    answers: dict | None = None,
):
    rd: dict = {"status": status, "extraction_mode": extraction_mode}
    env: dict = {"status": "served" if status == "SERVED" else "unsupported"}
    rec: dict = {"schema": "adaptive-input-route-receipt/1", "status": status}
    if reason_code:
        rd["refusal"] = {"code": reason_code, "reason_code": reason_code}
        env["reason_code"] = reason_code
        rec["code"] = reason_code
    if failure_category:
        rd.setdefault("refusal", {})["failure_category"] = failure_category
        env["failure_category"] = failure_category
    if failure_kind:
        env["failure_kind"] = failure_kind
        rec["failure_kind"] = failure_kind
    if answers is not None:
        rd["answers"] = answers
    tel = SimpleNamespace(chosen_route=chosen_route)
    return SimpleNamespace(
        status=status,
        response={"schema_version": "hybrid-route-d-simulation/4", "route_d": rd, "envelope": env},
        receipt=rec,
        telemetry=tel,
    )


def _install_route_spy(monkeypatch):
    spy_calls: list[dict] = []
    assert not hasattr(ho, "_live_provider_transport")
    assert not hasattr(ho, "prepare_local_first_hybrid")

    def fake_route_text_input(problem_text: str, **kwargs):
        spy_calls.append({"problem_text": problem_text, **kwargs})
        return SimpleNamespace(
            response={"route_d": {"status": "SERVED", "answers": {"q1": "spy"}}},
            receipt={"schema": "adaptive-input-route-receipt/1"},
        )

    monkeypatch.setattr(air, "route_text_input", fake_route_text_input)
    return spy_calls


def _provider_calls(spy_calls: list[dict]) -> int:
    return sum(1 for c in spy_calls if c.get("fallback_extractor") is not None)


def test_local_first_matrix_a_served_short_circuits(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(status="SERVED", answers={"q1": "4"}),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.response["route_d"]["status"] == "SERVED"
    assert res.response["route_d"]["answers"] == {"q1": "4"}


def test_local_first_matrix_b_capability_gap_falls_back_once(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="UNSUPPORTED_CAPABILITY",
            failure_category="capability_gap",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.response["route_d"]["status"] == "REFUSED"
    assert res.response["route_d"]["refusal"]["reason_code"] == "UNSUPPORTED_CAPABILITY"


def test_local_first_matrix_c_missing_dimension_does_not_call_provider(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="MISSING_DIMENSION",
            failure_category="insufficient_specification",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert res.response["route_d"]["refusal"]["reason_code"] == "MISSING_DIMENSION"


def test_local_first_matrix_d_inconsistent_facts_does_not_call_provider(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="INCONSISTENT_FACTS",
            failure_category="geometry_generation_failed",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert res.response["route_d"]["refusal"]["reason_code"] == "INCONSISTENT_FACTS"


def test_local_first_matrix_e_out_of_scope_does_not_call_provider(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="unsupported",
            reason_code="GATE_OUT_OF_SCOPE",
            failure_category="out_of_scope",
            chosen_route="LOCAL_OUT_OF_SCOPE_GATE",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert res.response["route_d"]["refusal"]["reason_code"] == "GATE_OUT_OF_SCOPE"


def test_local_first_matrix_f_local_runtime_error_with_key_falls_back_once(monkeypatch):
    spy = _install_route_spy(monkeypatch)

    def raise_runtime(*a, **kw):
        raise lsr.LocalSlmRuntimeError("MODEL_RUNTIME_UNAVAILABLE", "simulated runtime down")

    monkeypatch.setattr(air, "route_text_input_local_slm", raise_runtime)
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.receipt["failure_kind"] == "TECHNICAL_FAILURE"
    assert res.receipt["code"] == "MODEL_RUNTIME_UNAVAILABLE"


def test_local_first_matrix_g_runtime_error_raised_live_disabled_uses_legacy_parser_only(monkeypatch):
    spy = _install_route_spy(monkeypatch)

    def raise_runtime(*a, **kw):
        raise lsr.LocalSlmRuntimeError("LOCAL_SLM_TIMEOUT", "simulated timeout", status_code=504)

    monkeypatch.setattr(air, "route_text_input_local_slm", raise_runtime)
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.receipt["failure_kind"] == "TECHNICAL_FAILURE"
    assert res.receipt["code"] == "LOCAL_SLM_TIMEOUT"


def test_local_first_matrix_g2_infra_error_outcome_live_disabled_uses_legacy_parser_only(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="LOCAL_SLM_TIMEOUT",
            failure_kind="TECHNICAL_FAILURE",
            extraction_mode="LOCAL_SLM_INFRA_ERROR",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.receipt["failure_kind"] == "TECHNICAL_FAILURE"
    assert res.receipt["code"] == "LOCAL_SLM_TIMEOUT"


def test_local_first_matrix_h_cache_key_tracks_normalizer_model_validator_identity(monkeypatch):
    k_base = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").cache_key

    monkeypatch.setattr(svn, "SLM_VERIFIED_NORMALIZER_V4_VERSION", "slm-verified-normalizer/4-mut")
    k_norm = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").cache_key
    assert k_norm != k_base
    monkeypatch.undo()

    monkeypatch.setattr(lse, "SLM_GROUNDING_VALIDATOR_V9_VERSION", "slm-grounding-validator/9-mut")
    k_val = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").cache_key
    assert k_val != k_base
    monkeypatch.undo()

    orig_spec = lsr.resolve_local_slm_model_spec()
    mut_spec = SimpleNamespace(**{**orig_spec.__dict__, "sha256": "f" * 64})
    monkeypatch.setattr(lsr, "resolve_local_slm_model_spec", lambda *a, **kw: mut_spec)
    k_mod = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").cache_key
    assert k_mod != k_base


def test_local_first_matrix_i_grounding_rejected_ambiguous_fact_falls_back(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="AMBIGUOUS_FACT",
            failure_category="insufficient_specification",
            extraction_mode="LOCAL_SLM_GROUNDING_REJECTED",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.response["route_d"]["status"] == "REFUSED"
    assert res.response["route_d"]["refusal"]["reason_code"] == "AMBIGUOUS_FACT"


def test_local_first_matrix_j_security_refused_never_calls_provider(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="UNGROUNDED_VALUE",
            extraction_mode="LOCAL_SLM_SECURITY_REFUSED",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.response["route_d"]["extraction_mode"] == "LOCAL_SLM_SECURITY_REFUSED"


def test_local_first_matrix_k_capability_gap_live_disabled_returns_local_refusal(monkeypatch):
    spy = _install_route_spy(monkeypatch)
    monkeypatch.setattr(
        air,
        "route_text_input_local_slm",
        lambda *a, **kw: _fake_outcome(
            status="REFUSED",
            reason_code="UNSUPPORTED_CAPABILITY",
            failure_category="capability_gap",
        ),
    )
    res = ho.prepare_local_slm_v9_hybrid(_SAMPLE_TEXT, mode_tag="local-only-scoped").run()
    assert len(spy) == 0
    assert _provider_calls(spy) == 0
    assert res.response["route_d"]["status"] == "REFUSED"
    assert res.response["route_d"]["refusal"]["reason_code"] == "UNSUPPORTED_CAPABILITY"
