# -*- coding: utf-8 -*-
"""Model 1 Phase 2 Optimization tests (Cache Isolation, P2-S/R Closure, Runtime p2, 12-field Corrective, compact_tuple_v10)."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path
import threading
import time
from typing import Any

import pytest

from app.ai import hybrid_offline as HO
from app.ai import local_slm_extractor as LSE
from app.ai import local_slm_runtime as LSR
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from scripts.evaluate_model1_semantic_scoring import check_raw_source_gate, score_semantic_payload
from scripts.freeze_evaluation_candidate import (
    OUT as HISTORICAL_C166_PATH,
    build as build_candidate_snapshot,
    verify_historical_candidate,
)
from scripts.verified_corrective_lifecycle import (
    MODEL1_PHASE2_REQUIRED_FIELDS,
    MODEL1_QUARANTINE_STATUS,
    build_model1_phase2_experience,
    validate_model1_phase2_experience,
    verify_model1_phase2_promotion_gate,
)


def _make_inf_res(*, model_key: str, raw_obj: Any, ctx_size: int = 2048) -> LSR.LocalSlmInferenceResult:
    return LSR.LocalSlmInferenceResult(
        raw_content=json.dumps(raw_obj, ensure_ascii=False),
        parsed_json=raw_obj,
        model_key=model_key,
        model_sha256="0" * 64,
        runtime_version="local-slm-runtime/4",
        server_load_time_ms=0.0,
        inference_time_ms=5.0,
        prompt_tokens=100,
        completion_tokens=40,
        thinking_stripped=True,
        server_restarted=False,
        python_rss_mib=50.0,
        server_rss_mib=400.0,
        combined_rss_mib=450.0,
        server_peak_rss_mib=400.0,
        threads=4,
        ctx_size=ctx_size,
        queue_wait_ms=0.0,
        prompt_eval_ms=2.0,
        token_gen_ms=3.0,
        tokens_per_sec=100.0,
        cached_prompt_tokens=0,
        json_decode_ms=0.01,
        cache_prompt_enabled=True,
        model_path="stub",
        model_size_bytes=100,
        server_pid=1234,
        server_log_path=None,
    )


@pytest.fixture(autouse=True)
def _clean_phase2_env(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv("ALGOSIM_DISABLE_DOTENV", "1")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "off")
    for k in (
        "LOCAL_SLM_RUNTIME_PROFILE",
        "LOCAL_SLM_P2_CLOSURE",
        "LOCAL_SLM_B1_CLOSURE",
        "LOCAL_SLM_WIRE_FORMAT",
        "LOCAL_SLM_MODEL",
        "LOCAL_SLM_CTX_SIZE",
        "LOCAL_SLM_MAX_QUEUE",
        "LOCAL_ROUTE_DEADLINE_S",
    ):
        monkeypatch.delenv(k, raising=False)
    LSE.clear_grammar_cache()
    LSE.get_shared_local_slm_extraction_cache().clear()
    yield
    LSE.clear_grammar_cache()
    LSE.get_shared_local_slm_extraction_cache().clear()


def test_phase2_cache_semantic_isolation(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Changing P2 closure, wire_format, or model key isolates both ExtractionCache and SimulationCache keys."""
    prompt = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc (ABC) và SA = 3a. Tính thể tích S.ABC."

    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "0")
    monkeypatch.setenv("LOCAL_SLM_WIRE_FORMAT", "v9_dict")
    fp_b3 = LSR.compute_model1_semantic_fingerprint(force_recompute=True)
    sim_key_b3 = HO.prepare_local_slm_v9_hybrid(prompt).cache_key

    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    fp_p2c = LSR.compute_model1_semantic_fingerprint(force_recompute=True)
    sim_key_p2c = HO.prepare_local_slm_v9_hybrid(prompt).cache_key

    monkeypatch.setenv("LOCAL_SLM_WIRE_FORMAT", "compact_tuple_v10")
    fp_p2t = LSR.compute_model1_semantic_fingerprint(force_recompute=True)
    sim_key_p2t = HO.prepare_local_slm_v9_hybrid(prompt).cache_key

    assert len({fp_b3, fp_p2c, fp_p2t}) == 3
    assert len({sim_key_b3, sim_key_p2c, sim_key_p2t}) == 3

    # Verify LocalSlmExtractionCache isolates P2_CLOSURE=0 vs P2_CLOSURE=1 with zero cross-contamination
    stub_v9 = {
        "s": [0, "pyr", "S.ABC", 0],
        "r": [
            {"c": 0, "p": "reg_poly", "a": "ABC", "q": "2a"},
            {"c": 0, "p": "perp_lp", "a": "SA", "b": "ABC"},
            {"c": 0, "p": "len", "a": "SA", "q": "3a"},
        ],
        "g": [{"c": 1, "t": "vol", "tgt": "S.ABC"}],
        "u": [],
    }
    calls: list[str] = []

    class _StubRuntime:
        def chat_completion_json(self, **kwargs: Any) -> LSR.LocalSlmInferenceResult:
            calls.append(kwargs.get("grammar") or "")
            raw_obj = LSE.dict_v9_to_compact_tuple_v10(stub_v9) if LSE.resolve_local_slm_wire_format() == "compact_tuple_v10" else stub_v9
            return _make_inf_res(model_key=LSR.DEFAULT_LOCAL_SLM_MODEL_KEY, raw_obj=raw_obj)

    rt = _StubRuntime()
    monkeypatch.setattr(LSE, "get_shared_local_slm_runtime", lambda **kw: rt)
    monkeypatch.setattr(LSR, "get_shared_local_slm_runtime", lambda **kw: rt)
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "0")
    monkeypatch.setenv("LOCAL_SLM_WIRE_FORMAT", "v9_dict")
    r1 = LSE.run_local_slm_extraction(prompt, use_cache=True)
    r2 = LSE.run_local_slm_extraction(prompt, use_cache=True)
    assert r1.ok and not r1.cache_hit
    assert r2.ok and r2.cache_hit
    assert len(calls) == 1  # second call hits B3 cache

    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    r3 = LSE.run_local_slm_extraction(prompt, use_cache=True)
    assert r3.ok and not r3.cache_hit
    assert len(calls) == 2  # P2-C MUST NOT hit B3 cached entry


def test_phase2_simulated_freeze_dry_run_in_tmp_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Simulated freeze writes to tmp_path without mutating preserved EVALUATION_CANDIDATE.json."""
    before_bytes = HISTORICAL_C166_PATH.read_bytes()
    hist = verify_historical_candidate(HISTORICAL_C166_PATH)
    assert hist["verdict"] == "PASS"

    monkeypatch.setenv("LOCAL_SLM_CACHE_DIR", str(tmp_path))
    v10r_dir = tmp_path / "models" / LSR.V10R_EXPERIMENTAL_MODEL_KEY
    v10r_dir.mkdir(parents=True, exist_ok=True)
    (v10r_dir / "model_spec.json").write_text(
        json.dumps(
            {
                "model_key": LSR.V10R_EXPERIMENTAL_MODEL_KEY,
                "role": "experimental",
                "repo_id": f"local/{LSR.V10R_EXPERIMENTAL_MODEL_KEY}",
                "revision": "test-temp",
                "filename": "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
                "size_bytes": 396704704,
                "sha256": "3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844",
                "license": "Apache-2.0",
                "family": "qwen3",
                "param_count_b": 0.6,
                "quantization": "Q4_K_M",
                "supports_thinking": True,
            }
        ),
        encoding="utf-8",
    )

    dry_snap = build_candidate_snapshot()
    (tmp_path / "EVALUATION_CANDIDATE_DRYRUN.json").write_text(
        json.dumps(dry_snap, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    assert dry_snap["cache_version"] == __import__("app.main", fromlist=["CACHE_VERSION"]).CACHE_VERSION
    assert HISTORICAL_C166_PATH.read_bytes() == before_bytes


def test_phase2_4tier_cube_entailment_and_hallucination_non_waiver() -> None:
    """Cube implicit equal-edge entailment earns 1.0 entailed F1, while fabricated facts are never waived."""
    ip3_41_path = Path(__file__).resolve().parents[3] / "backend/tests/fixtures/integration/production-runtime-cutover/inputs/ip3_gold_typed_facts_41.json"
    gold_41 = json.loads(ip3_41_path.read_text(encoding="utf-8"))["cases"]
    cube = next(c for c in gold_41 if c["case_id"] == "IP3E09")
    src = cube["original_input"]

    # Equivalent entailed right-prism/cube representation (differs strictly from cube gold)
    pred_entailed = {
        "schema_version": "typed-fact-next/2",
        "problem_text": src,
        "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": cube["notation"]}],
        "premises": [
            {"kind": "right_prism", "args": {"base": ["D", "E", "F", "G"], "top": ["D'", "E'", "F'", "G'"]}},
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F", "G"], "side": "4"}},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "4"}, "quote": src},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "4"}, "quote": src},
            {"kind": "segment_length", "args": {"segment": ["D", "D'"], "value": "4"}, "quote": src},
            {"kind": "perpendicular_line_plane", "args": {"line": ["D", "D'"], "plane": ["D", "E", "F", "G"]}, "quote": src},
        ],
        "math_goals": [{"goal_id": "q1", "goal_type": "volume", "target": {"solid": cube["notation"]}}],
    }
    res_ent = score_semantic_payload(cube, pred_entailed)
    assert res_ent["strict_f1"] < 1.0
    assert res_ent["entailed_f1"] == 1.0
    assert res_ent["hallucinated_count"] == 0

    # Fabricated non-entailed fact length 99a MUST fail Source Gate and trigger hallucination > 0
    pred_hal = {
        "schema_version": "typed-fact-next/2",
        "problem_text": src,
        "solids": [{"solid_id": "s0", "solid_type": "cube", "notation": cube["notation"]}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F", "G"], "side": "4"}},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "4"}, "quote": src},
            {"kind": "segment_length", "args": {"segment": ["D", "F"], "value": "99a"}, "quote": "DF = 99a"},
        ],
        "math_goals": [{"goal_id": "q1", "goal_type": "volume", "target": {"solid": cube["notation"]}}],
    }
    res_hal = score_semantic_payload(cube, pred_hal)
    assert res_hal["hallucinated_count"] >= 1
    assert res_hal["entailed_f1"] < 1.0


def test_phase2_p2s_surface_closure_and_b3_rollback(monkeypatch: pytest.MonkeyPatch) -> None:
    """P2-S rules rewrite safe generalization phrasing under P2=1 and roll back cleanly under P2=0."""
    txt_p2 = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a, SA = a. "
        "Biết hình chiếu vuông góc của S lên mặt phẳng (ABC) là điểm A. "
        "Lấy M là trung điểm của SC. "
        "Tính thể tích khối chóp S.ABC bằng bao nhiêu?"
    )
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "1")
    norm_p2 = normalize_for_slm_grounding(txt_p2, normalizer_version="v4")
    assert norm_p2.changed
    assert any(s.rule_id.startswith("P2_") for s in norm_p2.steps)

    # Question-word safety guard (VN05): "vuông" followed by "không?" must never rewrite into positive constraint
    q_txt = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a. Hỏi góc SAB có vuông không?"
    q_norm = normalize_for_slm_grounding(q_txt, normalizer_version="v4")
    assert "không?" in q_norm.canonical_text.lower()

    # Rollback toggle disables P2 rules cleanly while preserving V4 base
    monkeypatch.setenv("LOCAL_SLM_P2_CLOSURE", "0")
    norm_b3 = normalize_for_slm_grounding(txt_p2, normalizer_version="v4")
    assert not any(s.rule_id.startswith("P2_") for s in norm_b3.steps)


def test_phase2_runtime_sticky_ctx_warmup_and_deadline_busy(monkeypatch: pytest.MonkeyPatch) -> None:
    """p2 profile maintains sticky high-water ctx >= 2048, warmup(), >=7-clause scaling, and 503 LOCAL_SLM_BUSY."""
    monkeypatch.setenv("LOCAL_SLM_RUNTIME_PROFILE", "p2")
    monkeypatch.setenv("LOCAL_SLM_MAX_QUEUE", "2")
    assert LSR.resolve_runtime_profile() == "p2"
    assert LSR.resolve_default_max_queue() == 2

    # >= 7 clauses builds clean clause context supporting sticky ctx=2048 & max_tokens=384 escalation
    long_prompt = " ".join([f"Biết đoạn A{i}B{i} = {i+1}a." for i in range(6)]) + " Cho hình chóp S.ABCD có đáy ABCD vuông tại B. Tính thể tích S.ABCD."
    ctx_long = LSE.build_compact_clause_context(long_prompt)
    assert len(ctx_long.clauses) >= 7

    rt = LSR.LocalSlmRuntime()
    started_ctxs: list[int] = []
    prov_stub = LSR.ensure_local_slm_provisioned(model_key=LSR.DEFAULT_LOCAL_SLM_MODEL_KEY, allow_download=False)

    class _FakeProc:
        pid = 99999
        def poll(self) -> None:
            return None

    def fake_ensure_server(self: LSR.LocalSlmRuntime, *, model_key: str, ctx_size: int, threads: int, allow_download: bool) -> Any:
        started_ctxs.append(ctx_size)
        self._proc = _FakeProc()  # type: ignore[assignment]
        self._active_model_key = model_key
        self._active_ctx_size = max(self._active_ctx_size or 0, ctx_size)
        return prov_stub, 18080, 1.0, False

    monkeypatch.setattr(LSR.LocalSlmRuntime, "_ensure_server_running_locked", fake_ensure_server)
    monkeypatch.setattr(
        LSR.LocalSlmRuntime,
        "_run_single_inference",
        lambda self, **kw: _make_inf_res(
            model_key=prov_stub.model_spec.model_key,
            raw_obj={"s": None, "r": [], "g": [], "u": []},
            ctx_size=int(self._active_ctx_size or 2048),
        ),
    )

    warm = rt.warmup(ctx_size=2048, allow_download=False, run_dummy_inference=True)
    assert warm["completed"] is True
    assert rt.status()["active_ctx_size"] == 2048

    # Tight already-expired deadline must fail closed with LOCAL_SLM_BUSY / LOCAL_SLM_TIMEOUT without proceeding
    expired_dl = time.monotonic() - 1.0
    with pytest.raises(LSR.LocalSlmRuntimeError) as ei:
        rt.chat_completion_json(
            messages=[{"role": "user", "content": "hi"}],
            grammar=None,
            deadline_monotonic=expired_dl,
            allow_download=False,
        )
    assert ei.value.reason_code in ("LOCAL_SLM_BUSY", "LOCAL_SLM_TIMEOUT")


def test_default_profile_refuses_work_it_cannot_finish_before_the_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    """A request that cannot finish in time is told so at once and never reaches llama-server.

    Starting it anyway ends in a client timeout, and a timeout stops the server for everybody behind it.
    """
    monkeypatch.delenv("LOCAL_SLM_RUNTIME_PROFILE", raising=False)
    monkeypatch.delenv("LOCAL_SLM_DEADLINE_ADMISSION", raising=False)
    started: list[int] = []
    monkeypatch.setattr(
        LSR.LocalSlmRuntime,
        "_run_single_inference",
        lambda self, **kw: started.append(1) or _make_inf_res(model_key="stub", raw_obj={}),
    )

    def ask(rt: LSR.LocalSlmRuntime, seconds_left: float) -> Any:
        return rt.chat_completion_json(
            messages=[{"role": "user", "content": "x"}],
            deadline_monotonic=time.perf_counter() + seconds_left,
            allow_download=False,
        )

    # Seven requests ahead at 6 s each: this one would end after 48 s, so 45 s is not enough and 60 s is.
    rt = LSR.LocalSlmRuntime()
    rt._ema_infer_ms = 6000.0
    rt._pending_count = 7
    with pytest.raises(LSR.LocalSlmRuntimeError) as busy:
        ask(rt, 45.0)
    assert (busy.value.reason_code, busy.value.status_code) == ("LOCAL_SLM_BUSY", 503)
    assert (started, rt._pending_count) == ([], 7)
    assert ask(rt, 60.0) is not None
    assert (len(started), rt._pending_count) == (1, 7)

    # Nothing was measured yet when it joined the queue; by the time it got the slot too little time was left.
    late = LSR.LocalSlmRuntime()
    late._pending_count = 1
    assert late._infer_semaphore.acquire(blocking=False)

    def first_request_ends() -> None:
        late._ema_infer_ms = 6000.0
        late._infer_semaphore.release()

    timer = threading.Timer(0.2, first_request_ends)
    timer.start()
    with pytest.raises(LSR.LocalSlmRuntimeError) as late_err:
        ask(late, 3.0)
    timer.join()
    assert late_err.value.reason_code == "LOCAL_SLM_BUSY"
    assert (len(started), late._pending_count) == (1, 1)
    assert late._infer_semaphore.acquire(blocking=False), "the slot is given back"

    # An idle server always tries: one slow answer in the past must not lock everybody out for good.
    idle = LSR.LocalSlmRuntime()
    idle._ema_infer_ms = 44_000.0
    assert ask(idle, 40.0) is not None
    assert idle._ema_infer_ms < 44_000.0


def test_phase2_12field_corrective_quarantine_and_promotion_gate() -> None:
    """12-field Phase 2 corrective pipeline promotes only SG+Kernel verified rows and quarantines broken ones."""
    text = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a. SA vuông góc (ABC) và SA = 2a. Tính thể tích khối chóp S.ABC."
    norm = normalize_for_slm_grounding(text, normalizer_version="v4").canonical_text
    ctx = LSE.build_compact_clause_context(norm)
    cmap = [dataclasses.asdict(c) for c in ctx.clauses]
    gold_ir = {
        "s": [0, "pyr", "S.ABC", 0],
        "r": [
            {"c": 0, "p": "reg_poly", "a": "ABC", "q": "a"},
            {"c": 1, "p": "perp_lp", "a": "SA", "b": "ABC"},
            {"c": 1, "p": "len", "a": "SA", "q": "2a"},
        ],
        "g": [{"c": 2, "t": "vol", "tgt": "S.ABC"}],
        "u": [],
    }
    low_ok, _ = LSE.validate_and_lower_compact_clause(ctx=ctx, raw_slm_json=gold_ir, closure_mode=LSE.V9_CLOSURE_MODE)
    assert low_ok is not None

    exp_ok = build_model1_phase2_experience(
        raw_input=text,
        normalized_input=norm,
        clause_map=cmap,
        gold_compact_ir=gold_ir,
        gold_typed_facts=low_ok,
        provenance_tag="OBSERVED_MODEL_FAILURE",
        failure_stage_recovered="RELATION_EXTRACTION_FAILURE",
        verify_live_offline=True,
    )
    assert all(k in exp_ok for k in MODEL1_PHASE2_REQUIRED_FIELDS)
    assert exp_ok["quarantine_status"] == "VERIFIED_ELIGIBLE"
    assert exp_ok["dataset_eligibility"] is True
    validate_model1_phase2_experience(exp_ok)

    # Unverified or fabricated record must fail into QUARANTINED_UNVERIFIED
    exp_unv = build_model1_phase2_experience(
        raw_input=text,
        normalized_input=norm,
        clause_map=cmap,
        gold_compact_ir=gold_ir,
        gold_typed_facts=None,
        provenance_tag="VERIFIED_SYNTHETIC_AUGMENTATION",
        failure_stage_recovered="MODEL_HALLUCINATION",
        verify_live_offline=True,
    )
    assert exp_unv["quarantine_status"] == MODEL1_QUARANTINE_STATUS
    assert exp_unv["dataset_eligibility"] is False
    validate_model1_phase2_experience(exp_unv)

    # Gate blocks wrong_served > 0 or regression on D-144
    base_m = {
        "wrong_served": 0, "hallucinated_atom_total": 0,
        "D-144": {"overall_correct": 144}, "lfa_nf_12": {"overall_correct": 12},
        "Prospective-28": {"overall_correct": 28}, "SLM_V9_UNSEEN_40_STRATIFIED": {"overall_correct": 40},
    }
    bad_m = {**base_m, "D-144": {"overall_correct": 143}}
    ok_gate, reasons = verify_model1_phase2_promotion_gate(baseline_metrics=base_m, candidate_metrics=bad_m)
    assert not ok_gate
    assert any("regression:D-144" in r for r in reasons)


def test_phase2_compact_tuple_v10_bijection_gbnf_and_lowering() -> None:
    """compact_tuple_v10 provides exact bijection <-> v9_dict, valid GBNF, and lossless lowering."""
    v9_samples = [
        {
            "s": [0, "cube", "EFGH.E'F'G'H'", 1],
            "r": [{"c": 0, "p": "len", "a": "EE'", "q": "2a"}],
            "g": [{"c": 1, "t": "len", "a": "EG'"}, {"c": 2, "t": "vol", "tgt": "EFGH.E'F'G'H'"}],
            "u": [],
        },
        {
            "s": [0, "pyr", "S.ABC", 0],
            "r": [
                {"c": 0, "p": "right_iso_tri", "a": "ABC", "pt": "A"},
                {"c": 0, "p": "len", "a": "AB", "q": "a√2"},
                {"c": 1, "p": "face_perp", "a": "SAB", "b": "ABC"},
                {"c": 2, "p": "div", "pt": "M", "a": "SC", "q": "1/3"},
            ],
            "g": [{"c": 3, "t": "dist_pt_plane", "a": "M", "b": "SAB"}],
            "u": [],
        },
        {
            "s": None,
            "r": [],
            "g": [],
            "u": [{"c": 0, "k": "unsup"}],
        },
    ]
    for obj in v9_samples:
        t10 = LSE.dict_v9_to_compact_tuple_v10(obj)
        assert isinstance(t10.get("r"), list)
        rt = LSE.expand_compact_tuple_v10_to_v9_dict(t10)
        assert rt == obj

    cube_txt = "Cho hình lập phương EFGH.E'F'G'H' có cạnh bằng 2a. Tính độ dài đoạn EG'. Tính thể tích khối lập phương EFGH.E'F'G'H'."
    ctx = LSE.build_compact_clause_context(cube_txt)
    gbnf = LSE.build_compact_grammar_for_context(ctx, closure_mode=LSE.V9_CLOSURE_MODE, wire_format="compact_tuple_v10")
    assert "rellist" in gbnf and "goallist" in gbnf and '\\"pyr\\"' not in gbnf or "solid0" in gbnf
    low_payload, _ = LSE.validate_and_lower_compact_clause(
        ctx=ctx,
        raw_slm_json=LSE.expand_compact_tuple_v10_to_v9_dict(LSE.dict_v9_to_compact_tuple_v10(v9_samples[0])),
        closure_mode=LSE.V9_CLOSURE_MODE,
    )
    assert low_payload is not None
    sg_ok, reasons = check_raw_source_gate(cube_txt, low_payload)
    assert sg_ok, f"Unexpected SG fail: {reasons}"
