# -*- coding: utf-8 -*-
"""Session 1 regression & reliability tests for Model 1 NLU recovery, grounding soundness, Linux runtime & cache fingerprint."""
from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
import threading
import time

import pytest

from app.ai.adaptive_input_router import (
    build_local_first_cache_identity,
    route_text_input,
    route_text_input_local_slm,
)
from app.ai.compositional_clause_analysis import (
    ROLE_MEASUREMENT_REQUEST,
    analyze_compositional_geometry,
)
from app.ai.hybrid_offline import (
    hybrid_offline_policy,
    hybrid_route_identity,
    local_slm_ready_status,
    prepare_local_slm_hybrid,
    prepare_local_slm_v9_hybrid,
)
from app.ai.local_geometry_parser import split_into_Sentences
from app.ai.local_slm_extractor import (
    V9_CLOSURE_MODE,
    build_compact_clause_context,
    build_compact_grammar_for_context,
    index_source_clauses,
    validate_and_lower_compact_clause,
)
from app.ai.local_slm_runtime import (
    LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
    LLAMA_CPP_RUNTIME_SPEC,
    V9_LOCAL_SLM_MODEL_KEY,
    LlamaCppRuntimeSpec,
    LocalSlmModelSpec,
    LocalSlmRuntime,
    LocalSlmRuntimeError,
    _parse_proc_status_memory,
    _safe_extract_tar_gz,
    build_local_slm_cache_identity,
    compute_model1_semantic_fingerprint,
    ensure_local_slm_provisioned,
    model1_semantic_fingerprint_components,
    resolve_default_local_route_deadline_s,
    resolve_llama_cpp_runtime_spec,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding


class _NeverInvokeSlmRuntime:
    """Guard runtime: raises if deterministic + v3 normalizer fails to resolve an expected fast-path case."""

    def chat_completion_json(self, **_kwargs):
        raise LocalSlmRuntimeError("MODEL_RUNTIME_UNAVAILABLE", "SLM disabled in deterministic test")


def _run_v3_det(text: str):
    policy = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    return route_text_input_local_slm(
        text,
        model_key=V9_LOCAL_SLM_MODEL_KEY,
        runtime=_NeverInvokeSlmRuntime(),
        closure_mode=V9_CLOSURE_MODE,
        normalizer_version="v3",
        use_cache=False,
        policy=policy,
        timeout_seconds=15.0,
    )


# ---------------------------------------------------------------------------
# 1. Vietnamese NLU Recovery (fresh synthetic labels disjoint from Holdout-7)
# ---------------------------------------------------------------------------


def test_vn09_no_orphan_tinh_clause_on_capitalized_goal_noun():
    text = (
        "Cho hình chóp K.UVW có đáy UVW là tam giác đều cạnh 6, "
        "KU vuông góc với mặt phẳng đáy và KU = 4. "
        "Tính Thể tích khối chóp K.UVW và tính Khoảng cách từ U đến mặt phẳng (KVW)."
    )
    sents = split_into_Sentences(text)
    assert all(s_txt.strip().lower() != "tính" for *_, s_txt in sents), f"Orphan 'Tính' split detected: {sents}"

    norm = normalize_for_slm_grounding(
        "Cho hình chóp K.UVW có đáy UVW là tam giác đều cạnh 6, KU ⊥ (UVW), KU = 4. "
        "Khoảng cách từ U đến mặt phẳng (KVW) là bao nhiêu?",
        normalizer_version="v3",
    )
    assert ". Tính khoảng cách" in norm.canonical_text
    assert ". Tính Khoảng cách" not in norm.canonical_text


@pytest.mark.parametrize(
    "text,expected_answer",
    [
        (
            "Bạn ơi, có hình chóp P.DEFG có đáy DEFG là hình vuông cạnh 5, PD vuông góc với đáy và PD = 9. Tính thể tích của nó giúp mình nha.",
            "75",
        ),
        (
            "Em có bài: hình chóp K.MNQR có đáy chữ nhật MNQR với MN = 4, MR = 6, KM vuông góc với mặt phẳng đáy và KM = 5 thì thể tích khối chóp K.MNQR bằng bao nhiêu?",
            "40",
        ),
        (
            "Cho hinh chop H.UVW co day UVW vuong tai U, UV = 6, UW = 8, HU vuong goc voi mat phang day va HU = 5. Tinh the tich khoi chop H.UVW giup minh.",
            "40",
        ),
        (
            "Cho tứ diện OXYZ có OX, OY, OZ vuông góc đôi một. Cho biết OX = 3, OY = 6, OZ = 7. Tính thể tích khối tứ diện OXYZ.",
            "21",
        ),
        (
            "Mình cần tính thể tích khối chóp T.FGH, biết hình chóp T.FGH có đáy FGH là tam giác vuông cân tại F, FG = 6, TF vuông góc với đáy và TF = 4?",
            "24",
        ),
        (
            "Cho hình chóp P.MNQR có đáy MNQR là hình chữ nhật với MN = 3, MR = 4, PM vuông góc với mặt phẳng đáy và PM = 12. Tính khoảng cách giữa hai điểm P và Q.",
            "13",
        ),
        (
            "Cho mình hỏi: hình lập phương MNPQ.M'N'P'Q' có cạnh bằng 3. Tính thể tích nhé.",
            "27",
        ),
        (
            "Cho hình chóp K.EFG có đáy EFG vuông tại E, EF = 5, EG = 12, KE vuông góc với đáy và KE = 4. Tính thể tích khối chóp K.EFG giúp em với.",
            "40",
        ),
    ],
)
def test_nlu_recovered_general_classes_serve_exact_answers(text: str, expected_answer: str):
    out = _run_v3_det(text)
    rd = out.response["route_d"]
    assert rd["status"] == "SERVED", f"Expected SERVED, got {rd.get('status')} refusal={rd.get('refusal')}"
    answers = list((rd.get("answers") or {}).values())
    assert expected_answer in answers, f"Expected {expected_answer} in {answers}"


@pytest.mark.parametrize(
    "text",
    [
        "Vẽ giúp mình hình lập phương FGHK.F'G'H'K' cạnh 4.",
        "Thầy cho bài này: hình hộp chữ nhật DEFG.D'E'F'G' có DE = 3, DG = 4, DD' = 5. Cho em xem hình 3D của nó nhé.",
    ],
)
def test_nlu_embedded_and_anaphoric_simulation_requests_serve(text: str):
    out = _run_v3_det(text)
    rd = out.response["route_d"]
    assert rd["status"] == "SERVED", f"Expected SERVED, got {rd.get('status')} refusal={rd.get('refusal')}"
    assert out.response["envelope"].get("scene3d") is not None


@pytest.mark.parametrize(
    "neg_text,desc",
    [
        (
            "Cho hình chóp P.DEFG có đáy DEFG là hình vuông cạnh 4, PD ⊥ (DEFG) và PD = 6. Nếu tăng PD lên gấp đôi thì thể tích khối chóp P.DEFG bằng bao nhiêu?",
            "conditional_neu",
        ),
        (
            "Cho tứ diện OXYZ. Giả sử OX, OY, OZ vuông góc đôi một với OX = 3, OY = 4, OZ = 5 thì thể tích tứ diện OXYZ bằng bao nhiêu?",
            "conditional_gia_su",
        ),
        (
            "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại E, EF = 3, EG = 4, KE không vuông góc với mặt phẳng đáy và KE = 5. Tính thể tích khối chóp K.EFG.",
            "negated_perp",
        ),
        (
            "Cho hình chóp H.UVW có đáy UVW là tam giác đều cạnh 4, HU = 6. Hỏi HU có vuông góc với mặt phẳng (UVW) không?",
            "yes_no_question",
        ),
        (
            "Cho hình chóp P.MNRQ có đáy MNRQ là hình vuông cạnh 4, PM vuông góc với đáy và PM = 4. Chứng minh rằng MQ vuông góc với PN.",
            "proof_request",
        ),
        (
            "Cho hình chóp T.FGH có đáy FGH là tam giác vuôg tại F, FG = 3, FH = 4, TF vuông góc đáy và TF = 5. Tính thể tích khối chóp T.FGH.",
            "accented_typo_must_refuse",
        ),
        (
            "Cho hình chóp P.DEFG có đáy hình vuông cạnh 4, PD = 6, PD ⊥ (DEFG) và hình lập phương MNPQ.M'N'P'Q' cạnh 3. Tính thể tích của nó.",
            "multi_solid_anaphora_must_refuse",
        ),
        (
            "Cho hình chóp K.DEFG có đáy DEFG vuông tại D, DE = 4, DG = 6, KD vuông góc với đáy và KD = 5. Tính thể tích khối chóp K.DEFG.",
            "four_vertex_base_vuong_tai_must_refuse",
        ),
        (
            "Trong không gian Oxyz, cho điểm A(1;2;3) và mặt phẳng (P): x + 2y - z + 1 = 0. Tính khoảng cách từ A đến (P).",
            "oxyz_out_of_scope",
        ),
    ],
)
def test_nlu_paired_adversarial_negatives_strictly_refused(neg_text: str, desc: str):
    out = _run_v3_det(neg_text)
    rd = out.response["route_d"]
    assert rd["status"] != "SERVED", f"Adversarial negative {desc} was falsely SERVED!"


def test_normalizer_span_mapping_tracks_original_offsets():
    src = "Bạn ơi, hình chóp P.DEFG có đáy DEFG là hình vuông cạnh 5, PD vuông góc với đáy và PD = 9. Tính thể tích của nó giúp mình nha."
    norm = normalize_for_slm_grounding(src, normalizer_version="v3")
    assert norm.changed
    assert len(norm.char_orig_map) == len(norm.canonical_text) + 1
    idx = norm.canonical_text.find("P.DEFG")
    assert idx >= 0
    o0, o1 = norm.original_span_for_canonical(idx, idx + len("P.DEFG"))
    assert src[o0:o1] == "P.DEFG"


def test_compound_xac_dinh_va_tinh_not_split_into_two_goals():
    text = (
        "Cho hình chóp K.DEFG có đáy DEFG là hình vuông cạnh 4, KD vuông góc với mặt phẳng đáy và KD = 4. "
        "Hãy xác định và tính góc giữa đường thẳng KE và mặt phẳng (DEFG)."
    )
    comp = analyze_compositional_geometry(text)
    goal_clauses = [c for c in comp.clauses if c.role == ROLE_MEASUREMENT_REQUEST]
    assert len(goal_clauses) == 1
    clauses = index_source_clauses(text, extended_split=True)
    assert any("xác định và tính góc" in cl.text.lower() for cl in clauses)


# ---------------------------------------------------------------------------
# 2. SLM Grounding, Lowering & Soundness Guards
# ---------------------------------------------------------------------------


def test_cube_diagonal_never_fabricates_cube_side_in_lowering():
    text = "Cho hình lập phương FGHK.F'G'H'K' có đường chéo FH' = 3√3. Tính thể tích khối lập phương FGHK.F'G'H'K'."
    ctx = build_compact_clause_context(text, split_dense_clauses=True)
    raw = {
        "s": [0, "cube", "FGHK.F'G'H'K'", 1],
        "r": [{"c": 0, "p": "len", "a": "FH'", "q": "3√3"}],
        "g": [{"c": 1, "t": "vol", "tgt": "FGHK.F'G'H'K'"}],
        "u": [],
    }
    payload, diag = validate_and_lower_compact_clause(
        ctx=ctx,
        raw_slm_json=raw,
        closure_mode=V9_CLOSURE_MODE,
        allow_parser_reconcile=False,
    )
    assert payload is not None, diag
    # MUST NOT fabricate regular_polygon side="3√3" or height="3√3" from the diagonal!
    for prem in payload.get("premises") or ():
        kind = prem.get("kind")
        args = prem.get("args") or {}
        if kind in ("regular_polygon", "height"):
            assert args.get("side") != "3√3" and args.get("value") != "3√3", f"Fabricated cube side from diagonal: {prem}"
    # Must preserve the true diagonal length premise FH' = 3√3
    assert any(
        p.get("kind") == "segment_length" and (p.get("args") or {}).get("value") == "3√3"
        for p in (payload.get("premises") or ())
    )


def test_regular_pyramid_duong_cao_lowers_as_height_not_lateral_edge():
    text = "Cho hình chóp tứ giác đều H.UVWX có cạnh đáy bằng 4 và đường cao bằng 6. Tính thể tích khối chóp H.UVWX."
    ctx = build_compact_clause_context(text, split_dense_clauses=True)
    raw = {
        "s": [0, "pyr", "H.UVWX", 1],
        "r": [
            {"c": 0, "p": "reg_poly", "a": "UVWX", "q": "4"},
            {"c": 0, "p": "len", "a": "H.UVWX", "q": "6"},
        ],
        "g": [{"c": 1, "t": "vol", "tgt": "H.UVWX"}],
        "u": [],
    }
    payload, diag = validate_and_lower_compact_clause(
        ctx=ctx,
        raw_slm_json=raw,
        closure_mode=V9_CLOSURE_MODE,
        allow_parser_reconcile=False,
    )
    assert payload is not None, diag
    kinds = [p.get("kind") for p in (payload.get("premises") or ())]
    assert "height" in kinds, f"Expected 'height' premise, got {kinds}"
    assert not any(
        p.get("kind") == "segment_length" and (p.get("args") or {}).get("value") == "6"
        for p in (payload.get("premises") or ())
    )


def test_right_prism_canh_ben_synthesizes_lateral_edge_anchor():
    text = "Cho hình lăng trụ đứng EFG.E'F'G' có đáy EFG là tam giác vuông tại E, EF = 5, EG = 12, cạnh bên bằng 7. Tính thể tích khối lăng trụ EFG.E'F'G'."
    ctx = build_compact_clause_context(text, split_dense_clauses=True)
    seg_labels = {e.label for e in ctx.entities if e.kind == "seg"}
    assert "EE'" in seg_labels


def test_extended_dense_clause_splitting_and_v9_gbnf_root_separation():
    text = "Cho hình chóp P.DEF có đáy DEF là tam giác vuông tại D, DE = 6, DF = 6, PD ⊥ (DEF), PD = 3. Tính khoảng cách từ D đến (PEF)."
    clauses = index_source_clauses(text, extended_split=True)
    assert len(clauses) >= 3, f"Expected dense comma predicates to split cleanly: {[c.text for c in clauses]}"
    ctx = build_compact_clause_context(text, split_dense_clauses=True)
    gbnf = build_compact_grammar_for_context(ctx, closure_mode=V9_CLOSURE_MODE)
    root_line = gbnf.splitlines()[0]
    assert r'\"r\":[],\"g\":[],\"u\":[' in root_line


# ---------------------------------------------------------------------------
# 3. Runtime Reliability: Linux Spec, Safe tar.gz, /proc RSS, Checksum Backup, Deadlines & Semantic Fingerprint
# ---------------------------------------------------------------------------


def test_linux_llama_cpp_runtime_spec_pinned_and_resolvable():
    win_spec = resolve_llama_cpp_runtime_spec("win32")
    lin_spec = resolve_llama_cpp_runtime_spec("linux")
    assert win_spec == LLAMA_CPP_RUNTIME_SPEC
    assert lin_spec == LLAMA_CPP_LINUX_X64_RUNTIME_SPEC
    assert lin_spec.release_tag == "b12470"
    assert lin_spec.platform_key == "ubuntu-x64"
    assert lin_spec.server_binary_name == "llama-server"
    assert lin_spec.archive_format == "tar.gz"
    assert lin_spec.size_bytes == 23536192
    assert len(lin_spec.sha256) == 64
    with pytest.raises(LocalSlmRuntimeError) as exc_info:
        resolve_llama_cpp_runtime_spec("plan9")
    assert exc_info.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"


def test_safe_extract_tar_gz_extracts_valid_and_rejects_traversal(tmp_path: Path):
    spec = LlamaCppRuntimeSpec(
        release_tag="b12470",
        asset_name="test.tar.gz",
        url="",
        size_bytes=10,
        sha256="0" * 64,
        license="MIT",
        server_binary_name="llama-server",
        platform_key="ubuntu-x64",
        archive_format="tar.gz",
    )
    good_tar = tmp_path / "good.tar.gz"
    with tarfile.open(good_tar, "w:gz") as tf:
        data = b"#!/bin/sh\necho ok\n"
        info = tarfile.TarInfo(name="build/bin/llama-server")
        info.size = len(data)
        info.mode = 0o755
        tf.addfile(info, io.BytesIO(data))
    runtime_dir = tmp_path / "runtime"
    exe = _safe_extract_tar_gz(good_tar, runtime_dir, spec)
    assert exe.is_file()
    assert exe.name == "llama-server"

    bad_tar = tmp_path / "bad.tar.gz"
    with tarfile.open(bad_tar, "w:gz") as tf:
        info = tarfile.TarInfo(name="../escape.txt")
        info.size = 3
        tf.addfile(info, io.BytesIO(b"bad"))
    with pytest.raises(LocalSlmRuntimeError) as exc_info:
        _safe_extract_tar_gz(bad_tar, tmp_path / "runtime_bad", spec)
    assert exc_info.value.reason_code == "MODEL_RUNTIME_UNAVAILABLE"


def test_parse_linux_proc_status_memory():
    sample = (
        "Name:\tllama-server\n"
        "Pid:\t4321\n"
        "VmHWM:\t921600 kB\n"
        "VmRSS:\t819200 kB\n"
        "RssAnon:\t614400 kB\n"
    )
    info = _parse_proc_status_memory(sample, 4321)
    assert info is not None
    assert info["pid"] == 4321
    assert info["working_set_mib"] == 800.0
    assert info["peak_working_set_mib"] == 900.0
    assert info["private_mib"] == 600.0


def test_provision_checksum_enforced_for_model_override_and_backup_dir(tmp_path: Path, monkeypatch):
    # Create a tiny fake model spec patched into LOCAL_SLM_MODELS for isolated checksum testing
    fake_bytes = b"GGUF_FAKE_PAYLOAD_FOR_SESSION1_TEST"
    fake_sha = hashlib.sha256(fake_bytes).hexdigest()
    fake_spec = LocalSlmModelSpec(
        model_key="test-tiny-gguf",
        role="test",
        repo_id="local/test",
        revision="rev1",
        filename="tiny.gguf",
        url="",
        size_bytes=len(fake_bytes),
        sha256=fake_sha,
        license="Apache-2.0",
        family="test",
        param_count_b=0.1,
        quantization="Q4_K_M",
        supports_thinking=False,
    )
    import app.ai.local_slm_runtime as rt_mod

    monkeypatch.setitem(rt_mod.LOCAL_SLM_MODELS, "test-tiny-gguf", fake_spec)

    # Fake executable via LOCAL_SLM_SERVER_BIN
    fake_bin = tmp_path / "llama-server.exe"
    fake_bin.write_bytes(b"MZ")
    monkeypatch.setenv("LOCAL_SLM_SERVER_BIN", str(fake_bin))

    # 1. Corrupt LOCAL_SLM_MODEL_PATH must fail closed with MODEL_CHECKSUM_MISMATCH
    bad_model = tmp_path / "bad.gguf"
    bad_model.write_bytes(b"CORRUPTED_BYTES_SAME_LENGTH_1234567")
    monkeypatch.setenv("LOCAL_SLM_MODEL_PATH", str(bad_model))
    with pytest.raises(LocalSlmRuntimeError) as exc_bad:
        ensure_local_slm_provisioned(model_key="test-tiny-gguf", cache_dir=tmp_path / "cache", allow_download=False)
    assert exc_bad.value.reason_code == "MODEL_CHECKSUM_MISMATCH"
    monkeypatch.delenv("LOCAL_SLM_MODEL_PATH")

    # 2. Verified backup directory restores atomically into cache dir
    bak_dir = tmp_path / "backup"
    bak_dir.mkdir()
    (bak_dir / "tiny.gguf").write_bytes(fake_bytes)
    monkeypatch.setenv("LOCAL_SLM_MODEL_BACKUP_DIR", str(bak_dir))
    prov = ensure_local_slm_provisioned(model_key="test-tiny-gguf", cache_dir=tmp_path / "cache2", allow_download=False)
    assert prov.model_path.is_file()
    assert prov.model_path.read_bytes() == fake_bytes


def test_runtime_queue_wait_respects_deadline_monotonic():
    rt = LocalSlmRuntime(max_queue=4, request_timeout_s=5.0, parallel_slots=1)
    # Exhaust semaphore manually to simulate active inference holding the single slot
    assert rt._infer_semaphore.acquire(blocking=False)
    try:
        with pytest.raises(LocalSlmRuntimeError) as exc_info:
            rt.chat_completion_json(
                messages=[{"role": "user", "content": "hi"}],
                deadline_monotonic=time.perf_counter() + 0.15,
            )
        assert exc_info.value.reason_code == "LOCAL_SLM_TIMEOUT"
        assert exc_info.value.status_code == 504
        assert rt.status()["queue_depth"] == 0
    finally:
        rt._infer_semaphore.release()


def test_route_end_to_end_deadline_enforced_fail_closed(monkeypatch):
    class _SlowRuntime:
        def chat_completion_json(self, *, deadline_monotonic=None, **_kwargs):
            if deadline_monotonic is not None and deadline_monotonic - time.perf_counter() <= 0.3:
                raise LocalSlmRuntimeError("LOCAL_SLM_TIMEOUT", "deadline hit", status_code=504)
            time.sleep(0.5)
            raise LocalSlmRuntimeError("LOCAL_SLM_TIMEOUT", "deadline hit", status_code=504)

    monkeypatch.setenv("LOCAL_ROUTE_DEADLINE_S", "0.2")
    assert resolve_default_local_route_deadline_s() == pytest.approx(0.2)
    out = route_text_input_local_slm(
        "Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3√3. Tính thể tích khối lập phương ABCD.A'B'C'D'.",
        model_key=V9_LOCAL_SLM_MODEL_KEY,
        runtime=_SlowRuntime(),
        closure_mode=V9_CLOSURE_MODE,
        normalizer_version="v3",
        use_cache=False,
    )
    assert out.status == "REFUSED"
    assert out.response["envelope"]["reason_code"] == "LOCAL_SLM_TIMEOUT"
    assert out.response["envelope"]["failure_kind"] == "INFRASTRUCTURE_FAILURE"
    assert out.receipt.get("status_code") == 504


def test_model1_semantic_fingerprint_invalidates_local_caches_without_bumping_coarse_version():
    comps = model1_semantic_fingerprint_components(force_recompute=True)
    assert set(comps.keys()) == {
        "local_geometry_parser.py",
        "local_curved_sphere_lowering.py",
        "slm_verified_normalizer.py",
        "local_slm_extractor.py",
        "compositional_clause_analysis.py",
        "adaptive_input_router.py",
        "__effective_semantic_config__",
    }
    fp1 = compute_model1_semantic_fingerprint()
    assert len(fp1) == 64

    k1, m1 = build_local_first_cache_identity(
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 2. Tính thể tích.",
        extraction_route="LOCAL_DETERMINISTIC_PARSER",
        local_parse_status="LOCAL_PARSE_COMPLETE",
        model1_semantic_fingerprint="a" * 64,
    )
    k2, m2 = build_local_first_cache_identity(
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 2. Tính thể tích.",
        extraction_route="LOCAL_DETERMINISTIC_PARSER",
        local_parse_status="LOCAL_PARSE_COMPLETE",
        model1_semantic_fingerprint="b" * 64,
    )
    assert k1 != k2
    assert m1["parser_version"] == m2["parser_version"]

    sk1, _ = build_local_slm_cache_identity(
        exact_input_text="test",
        model_key="m",
        model_sha256="s",
        strategy="compact_clause",
        schema_version="v1",
        schema_sha256="h",
        grounding_policy_version="g1",
        parser_version="local-geometry-parser/3",
        capability_identity="cap",
        model1_semantic_fingerprint="a" * 64,
    )
    sk2, _ = build_local_slm_cache_identity(
        exact_input_text="test",
        model_key="m",
        model_sha256="s",
        strategy="compact_clause",
        schema_version="v1",
        schema_sha256="h",
        grounding_policy_version="g1",
        parser_version="local-geometry-parser/3",
        capability_identity="cap",
        model1_semantic_fingerprint="b" * 64,
    )
    assert sk1 != sk2

    # Diagnostic surfaces expose platform and semantic fingerprint
    stat = local_slm_ready_status({}, "local-only-scoped")
    assert "runtimePlatform" in stat
    assert stat["model1SemanticFingerprint"] == fp1
    ident = hybrid_route_identity("local-only-scoped", {})
    assert ident["model1_semantic_fingerprint"] == fp1
    assert prepare_local_slm_hybrid("Cho hình lập phương ABCD.A'B'C'D' cạnh 2.").cache_key
    assert prepare_local_slm_v9_hybrid("Cho hình lập phương ABCD.A'B'C'D' cạnh 2.").cache_key
