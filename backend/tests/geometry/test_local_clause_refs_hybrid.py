"""Tests for opt-in compact_clause_refs_v2 (r2) production Hybrid integration via route_text_input_local_slm."""
from __future__ import annotations

import hashlib
import json

import pytest

from app.ai import local_clause_refs_wire as w2
from app.ai.adaptive_input_router import route_text_input_local_slm
from app.ai.hybrid_offline import hybrid_offline_policy
from app.ai.local_slm_extractor import run_local_slm_extraction
from app.ai.local_slm_runtime import (
    DEFAULT_LOCAL_SLM_WIRE_FORMAT,
    LOCAL_SLM_MODELS,
    LocalSlmInferenceResult,
    get_shared_local_slm_extraction_cache,
    resolve_local_slm_model_spec,
    resolve_local_slm_wire_format,
)


class _FailIfCalledRuntime:
    def chat_completion_json(self, **kwargs):
        raise AssertionError("Deterministic parser-handled problem should not invoke SLM.")


class _StubR2Runtime:
    def __init__(self, raw_json: str, *, model_key: str = "qwen3-0.6b-axo-v9-q4_k_m") -> None:
        self.raw_json = raw_json
        self.model_key = model_key
        self.calls: list[dict] = []

    def chat_completion_json(self, **kwargs):
        self.calls.append(kwargs)
        return LocalSlmInferenceResult(
            raw_content=self.raw_json,
            parsed_json=json.loads(self.raw_json),
            model_key=str(kwargs.get("model_key") or self.model_key),
            model_sha256="0" * 64,
            runtime_version="local-slm-runtime/4",
            server_load_time_ms=0.0,
            inference_time_ms=12.5,
            prompt_tokens=180,
            completion_tokens=48,
            thinking_stripped=True,
            server_restarted=False,
            python_rss_mib=100.0,
            server_rss_mib=200.0,
            combined_rss_mib=300.0,
            server_peak_rss_mib=300.0,
            threads=4,
            ctx_size=1536,
        )


@pytest.fixture(autouse=True)
def _clean_env_and_cache(monkeypatch):
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
    monkeypatch.setenv("AXO_CONSTRUCTION_EXECUTION", "inline")
    get_shared_local_slm_extraction_cache().clear()
    yield
    get_shared_local_slm_extraction_cache().clear()


def test_default_wire_format_and_experimental_spec_resolution_non_intrusive(tmp_path, monkeypatch):
    assert resolve_local_slm_wire_format() == DEFAULT_LOCAL_SLM_WIRE_FORMAT
    assert resolve_local_slm_wire_format(model_key="v9") == "v9_dict"
    assert resolve_local_slm_wire_format(model_key="v10r") == "compact_tuple_v10"
    assert resolve_local_slm_wire_format("r2") == "compact_clause_refs_v2"
    assert resolve_local_slm_wire_format("compact_clause_refs_v2") == "compact_clause_refs_v2"

    dummy_gguf = tmp_path / "DummyR2.gguf"
    dummy_gguf.write_bytes(b"GGUF-DUMMY")
    spec_path = tmp_path / "model_spec.json"
    spec_path.write_text(
        json.dumps({
            "model_key": "qwen3-0.6b-axo-p11-test-r2",
            "role": "experimental",
            "filename": "DummyR2.gguf",
            "size_bytes": dummy_gguf.stat().st_size,
            "sha256": hashlib.sha256(dummy_gguf.read_bytes()).hexdigest(),
        }),
        encoding="utf-8",
    )
    monkeypatch.setenv("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", str(spec_path))
    spec = resolve_local_slm_model_spec("qwen3-0.6b-axo-p11-test-r2")
    assert spec.model_key == "qwen3-0.6b-axo-p11-test-r2"
    assert "qwen3-0.6b-axo-p11-test-r2" not in LOCAL_SLM_MODELS


def test_hybrid_r2_preserves_parser_solved_curved_without_calling_slm():
    text = "Cho hình nón (N) có bán kính đáy bằng 3a, chiều cao bằng 4a. Tính thể tích khối nón (N)."
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    out = route_text_input_local_slm(
        text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=_FailIfCalledRuntime(),
        closure_mode="v9",
        normalizer_version="v4",
        allow_download=False,
        use_cache=False,
        policy=policy,
    )
    assert out.status == "SERVED"
    assert out.telemetry.chosen_route == "LOCAL_DETERMINISTIC_HYBRID"


def test_hybrid_r2_escalates_intersection_line_preserving_nested_target_planes(monkeypatch):
    from dataclasses import replace

    from app.ai import adaptive_input_router as air
    from app.ai.local_geometry_parser import LOCAL_PARSE_PARTIAL

    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a. Biết SA vuông góc với (ABCD) và SA = 6a. "
        "Dựng giao tuyến của hai mặt phẳng (SAD) và (SBC)."
    )
    wire_out = {
        "v": "r2",
        "s": [[0, "pyramid", "s1", "S.ABCD"]],
        "p": [
            [0, "s1", "base_is_square", "ABCD", "4a"],
            [1, "s1", "perpendicular_line_plane", "SA", "ABCD"],
            [1, "s1", "segment_length", "SA", "6a"],
        ],
        "g": [
            [2, "construct_intersection_line", "sg2", "SAD", "SBC", "s1"],
        ],
    }
    raw = json.dumps(wire_out, ensure_ascii=False, separators=(",", ":"))
    rt = _StubR2Runtime(raw)
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    real_route_text = air.route_text_input

    def _force_partial_det(problem_text, **kwargs):
        out_det = real_route_text(problem_text, **kwargs)
        partial_lp = replace(
            out_det.local_parse_result,
            status=LOCAL_PARSE_PARTIAL,
            payload=None,
            reason_code="FORCED_SLM_ESCALATION_TEST",
            fallback_reason="FORCED_SLM_ESCALATION_TEST",
        )
        new_tel = replace(
            out_det.telemetry,
            chosen_route="FAIL_CLOSED_LIVE_AI_DISABLED",
            local_parse_status=LOCAL_PARSE_PARTIAL,
        )
        return replace(
            out_det,
            telemetry=new_tel,
            status="REFUSED",
            response={"route_d": {"status": "REFUSED", "refusal": {"code": "LIVE_AI_DISABLED"}}},
            local_parse_result=partial_lp,
        )

    monkeypatch.setattr(air, "route_text_input", _force_partial_det)
    out = route_text_input_local_slm(
        text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=rt,
        closure_mode="v9",
        normalizer_version="v4",
        allow_download=False,
        use_cache=False,
        policy=policy,
    )
    assert out.status == "SERVED"
    assert len(rt.calls) == 1
    assert rt.calls[0]["grammar"] == w2.build_grammar()
    assert out.response["route_d"]["slm_grounding_envelope"]["wire_format"] == "compact_clause_refs_v2"


def test_hybrid_r2_fails_closed_on_wire_error_and_forwards_unresolved():
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Dựng giao tuyến của hai mặt phẳng không đồng phẳng (SAD) và mặt phẳng (T)."
    )
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    bad_rt = _StubR2Runtime(json.dumps({"v": "r2", "s": [[99, "pyramid", "s1", "S.ABCD"]]}))
    out_bad = route_text_input_local_slm(
        text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=bad_rt,
        closure_mode="v9",
        normalizer_version="v4",
        allow_download=False,
        use_cache=False,
        policy=policy,
    )
    assert out_bad.status == "REFUSED"
    assert out_bad.response["route_d"]["refusal"]["code"] == "WIRE_V2_REJECTED"

    unres_wire = {
        "v": "r2",
        "u": [[1, "missing_operand", "u1", "T", ["target_line_or_plane"]]],
    }
    unres_rt = _StubR2Runtime(json.dumps(unres_wire, ensure_ascii=False, separators=(",", ":")))
    out_unres = route_text_input_local_slm(
        text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=unres_rt,
        closure_mode="v9",
        normalizer_version="v4",
        allow_download=False,
        use_cache=False,
        policy=policy,
    )
    assert out_unres.status == "REFUSED"
    assert out_unres.response["route_d"]["refusal"]["code"] == "AMBIGUOUS_FACT"
    assert not ((out_unres.response.get("envelope") or {}).get("scene3d") or {}).get("objects")


def test_hybrid_r2_cache_key_isolated_from_v9_and_v10():
    text = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính thể tích khối chóp S.ABCD."
    raw_r2 = json.dumps(
        {
            "v": "r2",
            "s": [[0, "pyramid", "s1", "S.ABCD"]],
            "p": [
                [0, "s1", "base_is_square", "ABCD", "4a"],
                [0, "s1", "perpendicular_line_plane", "SA", "ABCD"],
                [0, "s1", "segment_length", "SA", "6a"],
            ],
            "m": [[1, "s1", "volume", "q1", "s1"]],
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    res_r2 = run_local_slm_extraction(
        text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=_StubR2Runtime(raw_r2),
        closure_mode="v9",
        normalizer_version="v4",
        use_cache=True,
        allow_download=False,
    )
    assert res_r2.ok and not res_r2.cache_hit
    res_r2_hit = run_local_slm_extraction(
        text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=_FailIfCalledRuntime(),
        closure_mode="v9",
        normalizer_version="v4",
        use_cache=True,
        allow_download=False,
    )
    assert res_r2_hit.ok and res_r2_hit.cache_hit and res_r2_hit.cache_key == res_r2.cache_key

    # Switching wire_format back to v9_dict MUST NOT hit the r2 cache entry
    with pytest.raises(AssertionError):
        run_local_slm_extraction(
            text,
            model_key="v9",
            wire_format="v9_dict",
            runtime=_FailIfCalledRuntime(),
            closure_mode="v9",
            normalizer_version="v4",
            use_cache=True,
            allow_download=False,
        )


def test_hybrid_r2_keeps_v4_parser_recovery_and_escalates_raw_source_to_slm():
    from app.ai.slm_verified_normalizer import normalize_for_slm_grounding

    # Parser-solved sentence needing v4 cleanup stays handled deterministically (0 SLM calls).
    v4_parser_text = (
        "Cho một hình chóp S.KLMN. đường thẳng SK vuông góc với mặt phẳng (KLMN). "
        "độ dài cạnh SK bằng 13. có mặt đáy KLMN là hình vuông cạnh 9. Hãy tính thể tích khối chóp S.KLMN."
    )
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    out_det = route_text_input_local_slm(
        v4_parser_text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=_FailIfCalledRuntime(),
        closure_mode="v9",
        normalizer_version="v4",
        recovery_mode="off",
        allow_download=False,
        use_cache=False,
        policy=policy,
    )
    assert out_det.status == "SERVED"
    assert (out_det.response.get("route_d") or {}).get("extraction_mode") == "LOCAL_PARSER_AFTER_V3_NORMALIZER"

    # When deterministic parser + v4 recovery still escalate, r2 must receive raw cleaned input & skip v4.
    esc_text = (
        "Cho một hình chóp tam giác S.ABC. độ dài cạnh AB bằng 9. độ dài cạnh AC bằng 10. "
        "đường thẳng SA vuông góc với mặt phẳng (ABC). độ dài cạnh SA bằng 17. "
        "đáy ABC vuông tại đỉnh A. Hãy tính góc giữa đường thẳng SC và mặt phẳng (ABC)."
    )
    v4_norm = normalize_for_slm_grounding(esc_text, normalizer_version="v4")
    assert v4_norm.changed and "Độ dài AB=9" in v4_norm.canonical_text
    wire_out = {
        "v": "r2",
        "s": [[0, "pyramid", "s1", "S.ABC"]],
        "p": [
            [5, "s1", "right_angle", "A", "BC"],
            [1, "s1", "segment_length", "AB", "9"],
            [2, "s1", "segment_length", "AC", "10"],
            [3, "s1", "perpendicular_line_plane", "SA", "ABC"],
            [4, "s1", "segment_length", "SA", "17"],
        ],
        "m": [[6, "s1", "ang_lp", "q1", "SC", "ABC"]],
    }
    rt = _StubR2Runtime(json.dumps(wire_out, ensure_ascii=False, separators=(",", ":")))
    out_esc = route_text_input_local_slm(
        esc_text,
        model_key="v9",
        wire_format="compact_clause_refs_v2",
        runtime=rt,
        closure_mode="v9",
        normalizer_version="v4",
        recovery_mode="off",
        allow_download=False,
        use_cache=False,
        policy=policy,
    )
    assert out_esc.status == "SERVED"
    assert len(rt.calls) == 1
    env = (out_esc.response.get("route_d") or {}).get("slm_grounding_envelope") or {}
    assert env.get("normalizer_version") == "none"
    user_prompt = str(rt.calls[0]["messages"][-1]["content"])
    assert "Cho một hình chóp tam giác S.ABC" in user_prompt
    assert "độ dài cạnh AB bằng 9" in user_prompt
    assert "Độ dài AB=9" not in user_prompt


def test_experimental_spec_for_r2_does_not_hijack_v10r(tmp_path, monkeypatch):
    from app.ai.local_slm_runtime import LocalSlmModelSpec, LocalSlmRuntimeError, V10R_EXPERIMENTAL_MODEL_KEY

    dummy_gguf = tmp_path / "DummyR2.gguf"
    dummy_gguf.write_bytes(b"GGUF-DUMMY")
    spec_path = tmp_path / "model_spec.json"
    spec_path.write_text(
        json.dumps({
            "model_key": "qwen3-0.6b-axo-p11-test-r2",
            "role": "experimental",
            "filename": "DummyR2.gguf",
            "size_bytes": dummy_gguf.stat().st_size,
            "sha256": hashlib.sha256(dummy_gguf.read_bytes()).hexdigest(),
        }),
        encoding="utf-8",
    )
    monkeypatch.setenv("LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC", str(spec_path))
    assert resolve_local_slm_model_spec("qwen3-0.6b-axo-p11-test-r2").model_key == "qwen3-0.6b-axo-p11-test-r2"

    # Without v10r registered, resolving v10r must fail cleanly rather than returning DummyR2.gguf.
    if V10R_EXPERIMENTAL_MODEL_KEY not in LOCAL_SLM_MODELS:
        with pytest.raises(LocalSlmRuntimeError) as exc:
            resolve_local_slm_model_spec("v10r")
        assert exc.value.reason_code == "INVALID_LOCAL_SLM_MODEL"

    # With v10r registered in LOCAL_SLM_MODELS, resolving v10r must return v10r rather than DummyR2.gguf.
    v10r_dummy = LocalSlmModelSpec(
        model_key=V10R_EXPERIMENTAL_MODEL_KEY,
        role="experimental",
        repo_id="local/Qwen3-0.6B-AxoV10R",
        revision="axo-v10r",
        filename="Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
        url="",
        size_bytes=1234,
        sha256="a" * 64,
        license="Apache-2.0",
        family="qwen3",
        param_count_b=0.6,
        quantization="Q4_K_M",
        supports_thinking=True,
    )
    monkeypatch.setitem(LOCAL_SLM_MODELS, V10R_EXPERIMENTAL_MODEL_KEY, v10r_dummy)
    v10r_spec = resolve_local_slm_model_spec("v10r")
    assert v10r_spec.model_key == V10R_EXPERIMENTAL_MODEL_KEY
    assert v10r_spec.filename == "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"


def test_r2_does_not_retry_n_predict_ladder_on_output_truncated(monkeypatch):
    from app.ai.local_slm_runtime import LocalSlmRuntimeError

    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "p4")

    class _TruncatedRuntime:
        def __init__(self) -> None:
            self.calls: list[dict] = []

        def chat_completion_json(self, **kwargs):
            self.calls.append(kwargs)
            raise LocalSlmRuntimeError(
                "LOCAL_SLM_RESPONSE_INVALID",
                "Simulated truncated output",
                output_truncated=True,
                finish_reason="length",
            )

    rt = _TruncatedRuntime()
    with pytest.raises(LocalSlmRuntimeError) as exc:
        run_local_slm_extraction(
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a. Tính thể tích khối chóp S.ABCD.",
            model_key="v9",
            wire_format="compact_clause_refs_v2",
            runtime=rt,
            closure_mode="v9",
            normalizer_version="v4",
            recovery_mode="off",
            allow_download=False,
            use_cache=False,
        )
    assert exc.value.reason_code == "LOCAL_SLM_RESPONSE_INVALID"
    assert len(rt.calls) == 1
