# -*- coding: utf-8 -*-
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for p in (BACKEND_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from app.ai import local_slm_runtime as LSR
from app.ai.adaptive_input_router import route_text_input
from app.ai.hybrid_offline import hybrid_offline_policy
from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally
from app.ai.local_geometry_parser import (
    LOCAL_PARSE_COMPLETE,
    clear_local_geometry_parser_cache,
    parse_geometry_problem_locally,
)
from app.ai.local_slm_extractor import (
    V9_CLOSURE_MODE,
    build_compact_clause_context,
    run_local_slm_extraction,
    validate_and_lower_compact_clause,
)
from app.ai.slm_verified_normalizer import (
    normalize_for_slm_grounding,
    sentence_has_unsafe_polarity_or_role,
)
from evaluate_model1_semantic_scoring import check_raw_source_gate
import verified_corrective_lifecycle as VCL


def test_p3_runtime_profile_and_cache_isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("LOCAL_SLM_B1_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "p3")
    monkeypatch.delenv("LOCAL_SLM_CTX_SIZE", raising=False)
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")

    assert LSR.resolve_runtime_profile() == "p3"
    assert LSR.resolve_default_ctx_size() == 1536
    assert LSR.P3_ADAPTIVE_CTX_LADDER == (1536, 2048, 3072)
    assert LSR.P3_ADAPTIVE_N_PREDICT_LADDER == (192, 256, 384, 512)
    assert LSR.resolve_p3_expansion_enabled() is True

    cfg_on = LSR.effective_model1_semantic_config(force_rehash=True)
    comp_on = LSR.model1_semantic_fingerprint_components(force_recompute=True)

    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "0")
    cfg_off = LSR.effective_model1_semantic_config(force_rehash=True)
    comp_off = LSR.model1_semantic_fingerprint_components(force_recompute=True)

    assert cfg_on["p3_expansion"] is True
    assert cfg_off["p3_expansion"] is False
    assert comp_on["__effective_semantic_config__"] != comp_off["__effective_semantic_config__"]


def _write_temp_v10_v10r_specs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Create temporary experimental model_spec.json stubs inside pytest tmp_path without touching host cache."""
    monkeypatch.setenv("LOCAL_SLM_CACHE_DIR", str(tmp_path))
    for mkey, fname, sha in (
        (LSR.V10_EXPERIMENTAL_MODEL_KEY, "Qwen3-0.6B-AxoV10-Q4_K_M.gguf", "4a5544812a01d6317fc585acf2a8e4f1c60cebe9477ec6bc0e5ccaa987e9fb23"),
        (LSR.V10R_EXPERIMENTAL_MODEL_KEY, "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf", "3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844"),
    ):
        mdir = tmp_path / "models" / mkey
        mdir.mkdir(parents=True, exist_ok=True)
        (mdir / "model_spec.json").write_text(
            json.dumps({
                "model_key": mkey,
                "role": "experimental",
                "repo_id": f"local/{mkey}",
                "revision": "test-temp",
                "filename": fname,
                "size_bytes": 400000000,
                "sha256": sha,
                "license": "Apache-2.0",
                "family": "qwen3",
                "param_count_b": 0.6,
                "quantization": "Q4_K_M",
                "supports_thinking": True,
            }),
            encoding="utf-8",
        )


def test_v10r_experimental_opt_in_preserves_axov9_default_and_axov10(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    _write_temp_v10_v10r_specs(monkeypatch, tmp_path)
    monkeypatch.delenv("LOCAL_SLM_MODEL", raising=False)
    # Default/v9-active keeps AxoV9 as active primary and preserves AxoV10 opt-in
    default_spec = LSR.resolve_local_slm_model_spec(None)
    assert default_spec.model_key == LSR.DEFAULT_LOCAL_SLM_MODEL_KEY
    active_spec = LSR.resolve_local_slm_model_spec("v9-active")
    assert active_spec.model_key == LSR.V9_LOCAL_SLM_MODEL_KEY
    assert LSR.resolve_local_slm_wire_format(model_key="v9-active") == "v9_dict"

    v10_spec = LSR.resolve_local_slm_model_spec("v10")
    assert v10_spec.model_key == LSR.V10_EXPERIMENTAL_MODEL_KEY
    assert LSR.resolve_local_slm_wire_format(model_key="v10") == "compact_tuple_v10"

    assert LSR.resolve_local_slm_wire_format(model_key="v10r") == "compact_tuple_v10"
    assert LSR.resolve_local_slm_wire_format(model_key=LSR.V10R_EXPERIMENTAL_MODEL_KEY) == "compact_tuple_v10"
    v10r_spec = LSR.resolve_local_slm_model_spec("v10r")
    assert v10r_spec.model_key == LSR.V10R_EXPERIMENTAL_MODEL_KEY


def test_http400_context_overflow_detection_and_adaptive_ctx_escalation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "p3")
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    monkeypatch.delenv("LOCAL_SLM_CTX_SIZE", raising=False)

    rt = LSR.LocalSlmRuntime()

    class _FakeSpec:
        model_spec = LSR.LOCAL_SLM_MODELS[LSR.V9_LOCAL_SLM_MODEL_KEY]
        model_path = Path(__file__)

    monkeypatch.setattr(LSR, "ensure_local_slm_provisioned", lambda **kw: _FakeSpec())
    monkeypatch.setattr(rt, "_ensure_server_running_locked", lambda **kw: (_FakeSpec(), 19999, 0.0, False))
    monkeypatch.setattr(
        rt,
        "_post_completion_keepalive",
        lambda port, raw_payload, timeout_s: (
            400,
            b'{"error":{"message":"the request exceeds the available context size (exceed_context_size)"}}',
        ),
    )

    with pytest.raises(LSR.LocalSlmRuntimeError) as exc_info:
        rt.chat_completion_json(
            messages=[{"role": "user", "content": "hi"}],
            model_key=LSR.V9_LOCAL_SLM_MODEL_KEY,
            ctx_size=1536,
        )
    assert exc_info.value.reason_code == "LOCAL_SLM_CONTEXT_OVERFLOW"
    assert exc_info.value.status_code == 422

    # Verify adaptive ctx ladder escalation in run_local_slm_extraction: 1536 -> 2048
    calls: list[int] = []
    prompt = "Cho hình chóp S.ABC có đáy ABC đều cạnh a, SA vuông góc với (ABC) và SA = a. Tính thể tích khối chóp S.ABC."
    norm = normalize_for_slm_grounding(prompt, normalizer_version="v4")

    class _EscalatingRuntime:
        def status(self) -> dict[str, Any]:
            return {"active_ctx_size": calls[-1] if calls else 1536}

        def chat_completion_json(self, **kwargs: Any) -> LSR.LocalSlmInferenceResult:
            ctx = int(kwargs.get("ctx_size") or 1536)
            calls.append(ctx)
            if ctx < 2048:
                raise LSR.LocalSlmRuntimeError("LOCAL_SLM_CONTEXT_OVERFLOW", "exceed_context_size", status_code=422)
            payload = {
                "s": [0, "pyr", "S.ABC", 0],
                "r": [
                    {"c": 0, "p": "reg_poly", "a": "ABC", "q": "a"},
                    {"c": 0, "p": "perp_lp", "a": "SA", "b": "ABC"},
                    {"c": 0, "p": "len", "a": "SA", "q": "a"},
                ],
                "g": [{"c": 1, "t": "vol", "tgt": "S.ABC"}],
                "u": [],
            }
            txt = json.dumps(payload, ensure_ascii=False)
            return LSR.LocalSlmInferenceResult(
                raw_content=txt,
                parsed_json=payload,
                model_key=LSR.V9_LOCAL_SLM_MODEL_KEY,
                model_sha256="test",
                runtime_version="test",
                server_load_time_ms=0.0,
                inference_time_ms=10.0,
                prompt_tokens=100,
                completion_tokens=40,
                thinking_stripped=False,
                server_restarted=False,
                python_rss_mib=None,
                server_rss_mib=None,
                combined_rss_mib=None,
                server_peak_rss_mib=None,
                threads=6,
                ctx_size=ctx,
            )

    ext = run_local_slm_extraction(
        prompt,
        model_key=LSR.V9_LOCAL_SLM_MODEL_KEY,
        runtime=_EscalatingRuntime(),  # type: ignore[arg-type]
        allow_download=False,
        use_cache=False,
        allow_parser_reconcile=False,
        closure_mode=V9_CLOSURE_MODE,
        wire_format="v9_dict",
        precomputed_norm=norm,
    )
    assert calls == [1536, 2048]
    assert ext.ok is True


def test_phase3_normalizer_split_edge_prefix_and_polarity_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    txt = "Cho hình chóp S.ABC có đáy ABC đều cạnh a. cạnh SA = 2a. SA vuông góc với (ABC). Tính thể tích S.ABC."
    norm = normalize_for_slm_grounding(txt, normalizer_version="v4")
    assert ". Cạnh SA = 2a." in norm.canonical_text

    # Conditional and negated sentences must remain guarded by polarity/role safety checks
    assert sentence_has_unsafe_polarity_or_role("Không phải SA vuông góc với mặt phẳng (ABC).")[0] is True
    assert sentence_has_unsafe_polarity_or_role("Nếu SA vuông góc với (ABC) thì góc bằng 60°.")[0] is True


def test_phase3_curved_hosted_positive_and_fail_closed_negative(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "p3")
    clear_local_geometry_parser_cache()
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    # 1. Positive named cylinder + lateral area
    cyl = "Cho hình trụ (H) có tâm của hai đáy là M và N, bán kính đáy bằng 4a và chiều cao bằng 5a. Tính thể tích khối trụ (H) và diện tích xung quanh hình trụ (H)."
    p_cyl = parse_geometry_problem_locally(cyl)
    low_cyl = try_lower_curved_or_hosted_sphere_locally(cyl, p_cyl)
    assert low_cyl is not None
    assert low_cyl.status == LOCAL_PARSE_COMPLETE
    out_cyl = route_text_input(cyl, allow_live_ai=False, policy=pol)
    assert str(out_cyl.status) == "SERVED"
    ans_cyl = set(((out_cyl.response or {}).get("route_d") or {}).get("answers", {}).values())
    assert "80πa³" in ans_cyl
    assert "40πa²" in ans_cyl

    # 1b. Right trapezoid without explicit base_a/base_b tail must NOT fail Source Gate under p3_expansion=1
    trap_std = "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 4, AD = DC = 2, SA ⊥ (ABCD), SA = 3. Tính thể tích khối chóp S.ABCD."
    out_trap = route_text_input(trap_std, allow_live_ai=False, policy=pol)
    assert str(out_trap.status) == "SERVED"
    ans_trap = set(((out_trap.response or {}).get("route_d") or {}).get("answers", {}).values())
    assert "6" in ans_trap

    # 2. Fail-closed negative: missing height on cylinder must NOT invent dimensions
    neg_miss = "Cho hình trụ (H) có bán kính đáy bằng 3a. Tính thể tích khối trụ (H)."
    p_miss = parse_geometry_problem_locally(neg_miss)
    low_miss = try_lower_curved_or_hosted_sphere_locally(neg_miss, p_miss)
    assert low_miss is None or low_miss.status != LOCAL_PARSE_COMPLETE
    out_miss = route_text_input(neg_miss, allow_live_ai=False, policy=pol)
    assert str(out_miss.status) != "SERVED"

    # 3. Fail-closed negative: contradictory right triangle / impossible dimensions
    neg_contra = "Cho hình chóp S.ABC có đáy ABC vuông tại B và đều cạnh a, SA vuông góc (ABC), SA = -2a. Tính thể tích S.ABC."
    out_contra = route_text_input(neg_contra, allow_live_ai=False, policy=pol)
    assert str(out_contra.status) != "SERVED"


def test_convert_goal_distance_quote_preservation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    txt = (
        "Cho hình lập phương IJKL.I'J'K'L' có cạnh bằng 2a. "
        "Tính khoảng cách từ đường thẳng IJ' đến mặt phẳng (I'J'K'L') và tính khoảng cách giữa hai mặt phẳng (IJKL) và (I'J'K'L')."
    )
    norm = normalize_for_slm_grounding(txt, normalizer_version="v4").canonical_text
    ctx = build_compact_clause_context(norm)
    raw_ir = {
        "s": [0, "cube", "IJKL.I'J'K'L'", 1],
        "r": [{"c": 0, "p": "len", "a": "II'", "q": "2a"}],
        "g": [
            {"c": 1, "t": "dist_line_plane", "a": "IJ'", "b": "I'J'K'L'"},
            {"c": 1, "t": "dist_planes", "a": "IJKL", "b": "I'J'K'L'"},
        ],
        "u": [],
    }
    tf, verdict = validate_and_lower_compact_clause(ctx=ctx, raw_slm_json=raw_ir, closure_mode=V9_CLOSURE_MODE)
    assert tf is not None and verdict.get("grounding_status") == "GROUNDED_AND_LOWERED" and verdict.get("reason_code") is None
    sg_ok, sg_err = check_raw_source_gate(norm, tf)
    assert sg_ok, f"Source gate failed after _convert_goal fix: {sg_err} -> goals={tf.get('math_goals')}"


def test_phase3_corrective_lifecycle_seven_classes_and_quarantine() -> None:
    assert len(VCL.MODEL1_PHASE3_CORRECTION_CLASSES) == 7
    sample_prompt = "Cho hình chóp S.ABC có đáy ABC đều cạnh a, SA vuông góc (ABC) và SA = a. Tính thể tích S.ABC."
    norm = normalize_for_slm_grounding(sample_prompt, normalizer_version="v4").canonical_text
    ctx = build_compact_clause_context(norm)
    gold_ir = {
        "s": [0, "pyr", "S.ABC", 0],
        "r": [
            {"c": 0, "p": "reg_poly", "a": "ABC", "q": "a"},
            {"c": 0, "p": "perp_lp", "a": "SA", "b": "ABC"},
            {"c": 0, "p": "len", "a": "SA", "q": "a"},
        ],
        "g": [{"c": 1, "t": "vol", "tgt": "S.ABC"}],
        "u": [],
    }
    gold_tf, verdict = validate_and_lower_compact_clause(ctx=ctx, raw_slm_json=gold_ir, closure_mode=V9_CLOSURE_MODE)
    assert gold_tf is not None and verdict.get("grounding_status") == "GROUNDED_AND_LOWERED" and verdict.get("reason_code") is None
    cmap = [{"clause_id": c.clause_id, "raw": c.text} for c in ctx.clauses]

    obs = VCL.build_model1_phase3_experience(
        raw_input=sample_prompt,
        normalized_input=norm,
        clause_map=cmap,
        gold_compact_ir=gold_ir,
        gold_typed_facts=gold_tf,
        provenance_tag="OBSERVED_MODEL_FAILURE",
        failure_stage_recovered="extraction_miss",
        correction_class="quantity_extraction_gap",
        capability_tags=["solid:pyr", "goal:vol"],
        source_run_id="test-phase3",
    )
    assert obs["dataset_eligibility"] is True
    VCL.validate_model1_phase3_experience(obs)

    q = VCL.build_model1_phase3_experience(
        raw_input=sample_prompt,
        normalized_input=norm,
        clause_map=cmap,
        gold_compact_ir=gold_ir,
        gold_typed_facts=gold_tf,
        provenance_tag="QUARANTINED",
        failure_stage_recovered="unverified_failure",
        correction_class="wrong_served_or_hallucination_guard",
        capability_tags=["quarantine:test"],
        source_run_id="test-phase3",
    )
    assert q["dataset_eligibility"] is False
    q_tampered = dict(q)
    q_tampered["dataset_eligibility"] = True
    with pytest.raises(VCL.CorrectiveLifecycleError):
        VCL.validate_model1_phase3_experience(q_tampered)
