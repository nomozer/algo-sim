# -*- coding: utf-8 -*-
"""Tests for Model 1 independent acceptance infrastructure, P1 grounding counterfactuals,
P2 runtime reliability, and P3 shared-contract integration readiness (ALLOW_LIVE_AI=0).
"""
from __future__ import annotations

from fractions import Fraction
import json
import math
from pathlib import Path
import sys
import time
import unicodedata

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = BACKEND_DIR / "scripts"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_model1_independent_acceptance as IA  # noqa: E402
from app.ai.adaptive_input_router import (  # noqa: E402
    _verify_canonical_against_original_source,
    route_text_input_local_slm,
)
from app.ai.hybrid_offline import hybrid_offline_policy, run_hybrid_offline  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    build_compact_clause_context,
    validate_and_lower_compact_clause,
)
import app.ai.local_slm_runtime as rt_mod  # noqa: E402
from app.ai.local_slm_runtime import (  # noqa: E402
    LLAMA_CPP_LINUX_X64_RUNTIME_SPEC,
    LLAMA_CPP_RUNTIME_SPEC,
    LocalSlmRuntime,
    LocalSlmRuntimeError,
    compute_model1_semantic_fingerprint,
    ensure_local_slm_provisioned,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from app.ai.typed_fact_next_extraction import ReplayExtractor, TransportExtractor  # noqa: E402


def _policy():
    return hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})


def _run_text(text: str, monkeypatch=None):
    if monkeypatch is not None:
        monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    return route_text_input_local_slm(
        text,
        model_key="v9",
        closure_mode="v9",
        normalizer_version="v3",
        use_cache=False,
        allow_download=False,
        policy=_policy(),
        # Runs the real Model 1 on the CPU: a tighter limit than the product's fails on a busy machine.
        timeout_seconds=rt_mod.resolve_default_local_route_deadline_s(),
    )


# ── Step 1 Bug Fixes: BUG-A1 (char_orig_map) & BUG-A2 (tetrahedron_expansion) ──────────────────────


@pytest.mark.parametrize(
    ("raw_text", "canon_needle", "expected_orig_slice"),
    [
        (
            unicodedata.normalize(
                "NFD",
                "Cho hình lập phương ABCD.A\u2032B\u2032C\u2032D\u2032 có cạnh 4.\r\nTính thể tích của nó.",
            ),
            "có cạnh bằng 4",
            unicodedata.normalize("NFD", "có cạnh 4"),
        ),
        (
            "Cho hình chóp S.ABC có đáy là ΔABC vuông tại B, SA ⊥ (ABC), SA = 3. Tính thể tích khối chóp S.ABC.",
            "tam giác ABC",
            "ΔABC",
        ),
        (
            "Câu 12 (VDC): Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2, SA ⊥ (ABC), SA = 3. Tính thể tích khối chóp S.ABC.",
            "tam giác đều cạnh 2",
            "tam giác đều cạnh 2",
        ),
        (
            "Cho hình chóp S.ABC có đáy ABC vuông tại B, SA ⊥ (ABC).\na) Chứng minh BC ⊥ (SAB).\nb) Tính thể tích khối chóp S.ABC biết AB = 3, BC = 4, SA = 5.",
            "AB = 3, BC = 4, SA = 5",
            "AB = 3, BC = 4, SA = 5",
        ),
        (
            "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 3. Tính thể tích khối lập phương đó.\nA. 9  B. 27  C. 18  D. 36",
            "cạnh bằng 3",
            "cạnh bằng 3",
        ),
        (
            "Cho hinh chop H.UVW co day UVW vuong tai U, UV = 6, UW = 8, HU vuong goc voi (UVW), HU = 5. Tinh the tich khoi chop H.UVW.",
            "vuông tại U",
            "vuong tai U",
        ),
    ],
)
def test_bug_a1_char_orig_map_exact_span_backtracking(raw_text: str, canon_needle: str, expected_orig_slice: str):
    res = normalize_for_slm_grounding(raw_text, normalizer_version="v3")
    assert len(res.char_orig_map) == len(res.canonical_text) + 1
    assert all(
        res.char_orig_map[i] <= res.char_orig_map[i + 1]
        for i in range(len(res.char_orig_map) - 1)
    )
    idx = res.canonical_text.find(canon_needle)
    assert idx >= 0, res.canonical_text
    s0, s1 = res.original_span_for_canonical(idx, idx + len(canon_needle))
    assert raw_text[s0:s1] == expected_orig_slice


def test_bug_a2_tetrahedron_and_cube_never_fabricate_side_from_non_edge_metric():
    pol = _policy()

    # Case 1: Regular tetrahedron stating "các cạnh bằng nhau và chiều cao bằng √6" -> NEVER emit side=√6
    t_height = "Cho tứ diện đều ABCD có các cạnh bằng nhau và chiều cao bằng √6. Tính thể tích khối tứ diện ABCD."
    ctx1 = build_compact_clause_context(t_height)
    fake1 = {"s": [0, "pyr", 0, 1], "r": [{"c": 0, "p": "height", "a": 0, "q": 0}], "g": [{"c": 1, "t": "vol", "tgt": 0}], "u": []}
    pay1, env1 = validate_and_lower_compact_clause(ctx=ctx1, raw_slm_json=fake1, closure_mode="v9", allow_parser_reconcile=False)
    assert pay1 is not None
    assert not any(p.get("kind") == "regular_polygon" and p.get("args", {}).get("side") for p in pay1["premises"])
    assert not any(p.get("kind") == "segment_length" and p.get("args", {}).get("value") == "√6" for p in pay1["premises"])
    out1 = run_hybrid_offline(t_height, ReplayExtractor({t_height: pay1}), policy=pol)
    assert (out1.response.get("route_d") or {}).get("status") != "SERVED"

    # Case 2: Regular tetrahedron stating opposite-edge distance -> NEVER emit side=√2
    t_opp = "Cho tứ diện đều ABCD có khoảng cách giữa hai cạnh đối bằng √2. Tính thể tích khối tứ diện ABCD."
    ctx2 = build_compact_clause_context(t_opp)
    fake2 = {"s": [0, "pyr", 0, 1], "r": [], "g": [{"c": 1, "t": "vol", "tgt": 0}], "u": []}
    pay2, env2 = validate_and_lower_compact_clause(ctx=ctx2, raw_slm_json=fake2, closure_mode="v9", allow_parser_reconcile=False)
    assert pay2 is not None
    assert not any(p.get("kind") == "regular_polygon" and p.get("args", {}).get("side") for p in pay2["premises"])
    out2 = run_hybrid_offline(t_opp, ReplayExtractor({t_opp: pay2}), policy=pol)
    assert (out2.response.get("route_d") or {}).get("status") == "REFUSED"

    # Case 3: Cube diagonal NEVER fabricates `regular_polygon.side`; P3 derives edge cleanly from topology -> V=27
    t_cube = "Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3√3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
    ctx3 = build_compact_clause_context(t_cube)
    fake3 = {"s": [0, "cube", 0, 1], "r": [{"c": 0, "p": "len", "a": "AC'", "q": "3√3"}], "g": [{"c": 1, "t": "vol", "tgt": 0}], "u": []}
    pay3, _ = validate_and_lower_compact_clause(ctx=ctx3, raw_slm_json=fake3, closure_mode="v9", allow_parser_reconcile=False)
    assert pay3 is not None
    assert not any(p.get("kind") == "regular_polygon" and p.get("args", {}).get("side") for p in pay3["premises"])
    out3 = run_hybrid_offline(t_cube, ReplayExtractor({t_cube: pay3}), policy=pol)
    assert (out3.response.get("route_d") or {}).get("status") == "SERVED"
    assert (out3.response.get("route_d") or {}).get("answers", {}).get("q1") == "27"

    # Case 3b: Cube with empty/non-edge circumradius premise NEVER fabricates side or serves
    t_cube_rad = "Cho hình lập phương ABCD.A'B'C'D' có bán kính mặt cầu ngoại tiếp bằng 3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
    ctx3b = build_compact_clause_context(t_cube_rad)
    fake3b = {"s": [0, "cube", 0, 1], "r": [], "g": [{"c": 1, "t": "vol", "tgt": 0}], "u": []}
    pay3b, _ = validate_and_lower_compact_clause(ctx=ctx3b, raw_slm_json=fake3b, closure_mode="v9", allow_parser_reconcile=False)
    assert pay3b is not None
    assert not any(p.get("kind") == "regular_polygon" and p.get("args", {}).get("side") for p in pay3b["premises"])
    out3b = run_hybrid_offline(t_cube_rad, ReplayExtractor({t_cube_rad: pay3b}), policy=pol)
    assert (out3b.response.get("route_d") or {}).get("status") == "REFUSED"


# ── P1: 10-Dimension Minimal Counterfactual Pairs & Adversarial Safety ──────────────────────────────


def test_p1_minimal_counterfactual_pairs_all_dimensions(monkeypatch):
    from app.ai.local_geometry_parser import clear_local_geometry_parser_cache

    # 1. Missing dimension vs complete dimension
    miss_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD."
    missing_on = _run_text(miss_txt, monkeypatch)
    assert missing_on.status != "SERVED" or (missing_on.response["route_d"].get("answers") or {}) == {}
    monkeypatch.setenv("AXO_SIMULATION_FIRST_MODE", "off")
    clear_local_geometry_parser_cache()
    missing = _run_text(miss_txt, monkeypatch)
    monkeypatch.setenv("AXO_SIMULATION_FIRST_MODE", "on")
    clear_local_geometry_parser_cache()
    complete = _run_text("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3, SA ⊥ (ABCD), SA = 4. Tính thể tích khối chóp S.ABCD.", monkeypatch)
    assert missing.status != "SERVED"
    assert complete.status == "SERVED" and complete.response["route_d"]["answers"]["q1"] == "12"

    # 2. Regular vs non-regular lateral edge (never hallucinate regular_pyramid on plain pyramid)
    non_reg = _run_text("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, cạnh bên bằng 6. Tính thể tích khối chóp S.ABCD.", monkeypatch)
    reg = _run_text("Cho hình chóp tứ giác đều S.ABCD có đáy ABCD là hình vuông cạnh 4, cạnh bên bằng 6. Tính thể tích khối chóp S.ABCD.", monkeypatch)
    assert non_reg.status != "SERVED"
    assert reg.status == "SERVED" and "32√7/3" in str(reg.response["route_d"]["answers"]["q1"])

    # 3. Altitude (`đường cao`) vs lateral edge (`cạnh bên`) on identical base -> strictly distinct exact volumes
    reg_h = _run_text("Cho hình chóp tứ giác đều S.ABCD có đáy ABCD là hình vuông cạnh 4, đường cao bằng 6. Tính thể tích khối chóp S.ABCD.", monkeypatch)
    assert reg_h.status == "SERVED" and reg_h.response["route_d"]["answers"]["q1"] == "32"

    # 4. Cube `cạnh = 3` (V=27) vs `đường chéo AC' = 3` (V=3√3) vs `AC' = 3√3` (V=27) -> strictly distinct by topology
    cube_edge = _run_text("Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 3. Tính thể tích khối lập phương ABCD.A'B'C'D'.", monkeypatch)
    cube_diag_same = _run_text("Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3. Tính thể tích khối lập phương ABCD.A'B'C'D'.", monkeypatch)
    cube_diag_3sqrt3 = _run_text("Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3√3. Tính thể tích khối lập phương ABCD.A'B'C'D'.", monkeypatch)
    assert cube_edge.status == "SERVED" and cube_edge.response["route_d"]["answers"]["q1"] == "27"
    assert cube_diag_same.status == "SERVED" and cube_diag_same.response["route_d"]["answers"]["q1"] == "3√3"
    assert cube_diag_3sqrt3.status == "SERVED" and cube_diag_3sqrt3.response["route_d"]["answers"]["q1"] == "27"

    # 5. Tampered quote fails Source Gate while verbatim quote serves
    tampered_payload = dict(complete.local_parse_result.payload)  # type: ignore[union-attr]
    tampered_payload = json.loads(json.dumps(tampered_payload))
    tampered_payload["premises"][-1]["quote"] = "SB = 4"  # non-verbatim in problem text
    r_tamper = run_hybrid_offline(
        tampered_payload["problem_text"],
        ReplayExtractor({tampered_payload["problem_text"]: tampered_payload}),
        policy=_policy(),
    )
    assert (r_tamper.response.get("route_d") or {}).get("status") == "REFUSED"

    # 6. Conditional / Negation / Yes-No / Proof polarity checks
    cond_res = normalize_for_slm_grounding(
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 3, nếu cạnh tăng gấp đôi thì thể tích bằng bao nhiêu?",
        normalizer_version="v3",
    )
    assert not any(s.rule_id == "VN10_NONCOND_THI_QUESTION" and s.layer1_verified for s in cond_res.steps)

    neg1 = _run_text("Cho tứ diện SABC có SA, SB, SC không đôi một vuông góc, SA = 2, SB = 3, SC = 4. Tính thể tích khối chóp S.ABC.", monkeypatch)
    yn1 = _run_text("Cho hình chóp S.ABC có SA ⊥ (ABC) không? Tính thể tích khối chóp S.ABC.", monkeypatch)
    proof1 = _run_text("Cho hình chóp S.ABC có đáy ABC vuông tại B, SA ⊥ (ABC). Chứng minh BC ⊥ (SAB).", monkeypatch)
    assert neg1.status != "SERVED" and yn1.status != "SERVED" and proof1.status != "SERVED"

    # 7. Single-solid vs multi-solid anaphora (`của nó`)
    single_ana = _run_text("Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3, AD = 4, AA' = 5. Tính thể tích của nó.", monkeypatch)
    multi_ana = _run_text("Cho hai hình lập phương ABCD.A'B'C'D' và EFGH.E'F'G'H' có cạnh lần lượt là 2 và 3. Tính thể tích của nó.", monkeypatch)
    assert single_ana.status == "SERVED" and single_ana.response["route_d"]["answers"]["q1"] == "60"
    assert multi_ana.status != "SERVED"

    # 8. Contradictory dimensions & typo fail closed
    contra = _run_text("Cho hình lập phương ABCD.A'B'C'D' có AB = 3, CD = 5. Tính thể tích khối lập phương ABCD.A'B'C'D'.", monkeypatch)
    typo = _run_text("Cho hinh chóp S.ABC co đáy ABC đều cạnh 2, SA ⊥ (ABC), SA = 3. Tính thể tích.", monkeypatch)
    assert contra.status != "SERVED"
    assert typo.status != "SERVED"


def test_p1_schema_valid_semantically_wrong_slm_json_rejected():
    # Valid schema compact JSON that violates semantic grounding MUST fail closed
    # A. UNPROVED_POLYGON_CENTER on trapezoid ("tâm hình thang")
    trap_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình thang, gọi O là tâm ABCD, SA = 4. Tính thể tích khối chóp S.ABCD."
    ctx_t = build_compact_clause_context(trap_txt)
    slm_trap = {"s": [0, "pyr", 0, 0], "r": [{"c": 0, "p": "cent", "a": "ABCD", "pt": "O"}], "g": [{"c": 1, "t": "vol", "tgt": 0}], "u": []}
    pay_t, env_t = validate_and_lower_compact_clause(ctx=ctx_t, raw_slm_json=slm_trap, closure_mode="v9", allow_parser_reconcile=False)
    assert pay_t is None or (env_t.get("rejected_ops") and "UNPROVED_POLYGON_CENTER" in str(env_t["rejected_ops"]))

    # B. Out-of-range / hallucinated quantity (`UNGROUNDED_VALUE`)
    pyr_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA ⊥ (ABCD), SA = 3. Tính thể tích khối chóp S.ABCD."
    ctx_p = build_compact_clause_context(pyr_txt)
    slm_bad_q = {"s": [0, "pyr", 0, 0], "r": [{"c": 0, "p": "len", "a": "SA", "q": "99"}], "g": [{"c": 1, "t": "vol", "tgt": 0}], "u": []}
    pay_q, env_q = validate_and_lower_compact_clause(ctx=ctx_p, raw_slm_json=slm_bad_q, closure_mode="v9", allow_parser_reconcile=False)
    assert pay_q is None and env_q["reason_code"] == "UNGROUNDED_VALUE"

    # C. Non-dict root JSON type rejected cleanly
    pay_nd, env_nd = validate_and_lower_compact_clause(ctx=ctx_p, raw_slm_json=["not", "a", "dict"], closure_mode="v9")  # type: ignore[arg-type]
    assert pay_nd is None and env_nd["reason_code"] == "INVALID_JSON_TYPE"

    # D. Parser/SLM segment length conflict (`PARSER_SLM_CONFLICT`)
    conf_txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA ⊥ (ABCD), SA = 3 và SA độ dài bằng 2. Tính thể tích khối chóp S.ABCD."
    # Use clean parser complete case + conflicting SLM length in a clause whose text carries both tokens:
    conf_txt2 = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA ⊥ (ABCD), SA = 3. Tính thể tích khối chóp S.ABCD."
    ctx_c = build_compact_clause_context(conf_txt2)
    # Parser parses S.ABCD as the unique solid; if SLM picks conflicting length on SA when clause has "SA có độ dài 2 và AB = 3":
    conf_txt3 = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA ⊥ (ABCD), đường cao SA có độ dài bằng 3 cũng như cạnh đáy 2. Tính thể tích khối chóp S.ABCD."
    ctx_c3 = build_compact_clause_context(conf_txt3)
    # Test parser vs SLM conflict via a clause containing "SA = 3" parsed by local parser, plus an extra height/length cue matching another value OR solid mismatch:
    slm_conf = {"s": [0, "pyr", "S.ABCD", 0], "r": [{"c": 2, "p": "len", "a": "SA", "q": "2"}], "g": [{"c": 3, "t": "vol", "tgt": 0}], "u": []}
    pay_c, env_c = validate_and_lower_compact_clause(ctx=ctx_c3, raw_slm_json=slm_conf, closure_mode="v9", allow_parser_reconcile=True)
    assert pay_c is None and env_c["reason_code"] in ("PARSER_SLM_CONFLICT", "UNGROUNDED_VALUE")
    # Direct Parser/SLM conflict check via explicit local_parser_payload mismatch
    lp_ctx = build_compact_clause_context(pyr_txt)
    lp_ctx.local_parser_payload["solids"][0]["notation"] = "K.ABCD"  # type: ignore[index]
    slm_s_conf = {"s": [0, "pyr", 0, 0], "r": [], "g": [{"c": len(lp_ctx.clauses) - 1, "t": "vol", "tgt": 0}], "u": []}
    pay_sc, env_sc = validate_and_lower_compact_clause(ctx=lp_ctx, raw_slm_json=slm_s_conf, closure_mode="v9", allow_parser_reconcile=True)
    assert pay_sc is None and env_sc["reason_code"] == "PARSER_SLM_CONFLICT"


# ── P0: Independent Intake, Structural Overlap & Pre-Run Freeze Tests ──────────────────────────────


def test_p0_independent_intake_anti_self_certification_and_structural_clone(tmp_path: Path):
    # 1. Anti-self-certification rejects implementer claiming external independence
    bad_man = {
        "evidence_class": "INDEPENDENT_PROSPECTIVE_BLIND",
        "external_independence_claimed": True,
        "provenance": {
            "author_id": "dev-internal",
            "author_role": "implementer_internal",
            "independent_of_model1_implementation": False,
            "oracle_verified_independently": False,
        },
        "valid_cases": [
            {"case_id": "X1", "original_input": "Cho hình chóp S.ABC có đáy ABC đều cạnh 2, SA ⊥ (ABC), SA = 3.", "acceptance_stratum": "textbook_canonical"}
        ],
        "negative_cases": [],
    }
    intake_bad = IA.validate_intake_manifest(bad_man)
    assert not intake_bad["valid_format"]
    assert not intake_bad["external_independence_eligible"]

    # 2. Genuine external teacher provenance is eligible (with sample-size warning when < 120)
    good_man = {
        "evidence_class": "INDEPENDENT_PROSPECTIVE_BLIND",
        "external_independence_claimed": True,
        "provenance": {
            "author_id": "teacher-hcm-01",
            "author_role": "teacher",
            "independent_of_model1_implementation": True,
            "oracle_verified_independently": True,
        },
        "valid_cases": [
            {"case_id": "T1", "original_input": "Cho hình lăng trụ đều PQR.P'Q'R' có tất cả các cạnh bằng 7. Tính thể tích lăng trụ.", "acceptance_stratum": "teacher_wording"}
        ],
        "negative_cases": [],
    }
    intake_good = IA.validate_intake_manifest(good_man)
    assert intake_good["valid_format"]
    assert intake_good["external_independence_eligible"]

    # 3. Structural clone detection catches vertex-renamed + number-changed duplicates
    p_man = tmp_path / "man.json"
    clone_man = {
        "valid_cases": [
            {"case_id": "CL1", "original_input": "Cho hình chóp K.MNP có đáy MNP vuông tại N, MN = 6, NP = 8, KM ⊥ (MNP), KM = 5. Tính thể tích khối chóp K.MNP."}
        ],
        "negative_cases": [],
    }
    p_man.write_text(json.dumps(clone_man, ensure_ascii=False), encoding="utf-8")
    prior = [
        "Cho hình chóp S.ABC có đáy ABC vuông tại B, AB = 3, BC = 4, SA ⊥ (ABC), SA = 2. Tính thể tích khối chóp S.ABC."
    ]
    aud = IA.audit_manifest_independence(p_man, prior_texts=prior, files_scanned=1)
    assert aud["exact_normalized_overlaps"]["count"] == 0
    assert aud["structural_skeleton_clones"]["count"] == 1
    assert aud["structural_skeleton_clones"]["matches"][0]["case_id"] == "CL1"

    # 4. Pre-run freeze defaults strictly to PENDING_THRESHOLD_APPROVAL
    p_good = tmp_path / "good.json"
    p_good.write_text(json.dumps(good_man, ensure_ascii=False), encoding="utf-8")
    frz = IA.create_benchmark_freeze(p_good)
    assert frz["criteria"]["thresholds_status"] == "PENDING_THRESHOLD_APPROVAL"
    assert len(frz["candidate_identity"]["model1_semantic_fingerprint"]) == 64


# ── P2: Runtime Reliability Bounds ─────────────────────────────────────────────────────────────────


def test_p2_runtime_reliability_queue_full_missing_bin_and_socket_timeout(tmp_path: Path, monkeypatch):
    # 1. Missing binary fails closed with 503 MODEL_RUNTIME_UNAVAILABLE
    fake_gguf = tmp_path / "missing_test.gguf"
    fake_gguf.write_bytes(b"X" * 32)
    monkeypatch.setenv("LOCAL_SLM_MODEL_PATH", str(fake_gguf))
    monkeypatch.setenv("LOCAL_SLM_SERVER_BIN", str(tmp_path / "does_not_exist_llama_server.exe"))
    # Even checksum runs first unless checksum fails; missing bin raises MODEL_CHECKSUM_MISMATCH or MODEL_RUNTIME_UNAVAILABLE
    with pytest.raises(LocalSlmRuntimeError) as exc_rt:
        ensure_local_slm_provisioned(cache_dir=tmp_path / "c", allow_download=False)
    assert exc_rt.value.reason_code in ("MODEL_RUNTIME_UNAVAILABLE", "MODEL_CHECKSUM_MISMATCH")
    assert exc_rt.value.status_code == 503
    monkeypatch.delenv("LOCAL_SLM_MODEL_PATH")
    monkeypatch.delenv("LOCAL_SLM_SERVER_BIN")

    # 2. Queue saturation above max_queue refuses immediately with 503 LOCAL_SLM_BUSY
    rt = LocalSlmRuntime(max_queue=1, request_timeout_s=1.0, parallel_slots=1)
    with rt._queue_lock:
        rt._pending_count = 1
    with pytest.raises(LocalSlmRuntimeError) as exc_busy:
        rt.chat_completion_json(messages=[{"role": "user", "content": "test"}])
    assert exc_busy.value.reason_code == "LOCAL_SLM_BUSY"
    assert exc_busy.value.status_code == 503
    with rt._queue_lock:
        rt._pending_count = 0

    # 3. Expired route deadline before semaphore acquisition returns 504 LOCAL_SLM_TIMEOUT without hanging
    t_start = time.perf_counter()
    with pytest.raises(LocalSlmRuntimeError) as exc_to:
        rt.chat_completion_json(
            messages=[{"role": "user", "content": "test"}],
            deadline_monotonic=time.perf_counter() - 0.05,
        )
    assert (time.perf_counter() - t_start) < 0.5
    assert exc_to.value.reason_code == "LOCAL_SLM_TIMEOUT"
    assert exc_to.value.status_code == 504

    # 4. Linux + Windows official b12470 specs are pinned with 64-hex SHA-256
    assert LLAMA_CPP_RUNTIME_SPEC.release_tag == "b12470"
    assert LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.release_tag == "b12470"
    assert len(LLAMA_CPP_RUNTIME_SPEC.sha256) == 64
    assert len(LLAMA_CPP_LINUX_X64_RUNTIME_SPEC.sha256) == 64


# ── P3: Shared Contract Readiness Tests (0 Shared-File Edits) ──────────────────────────────────────


def test_p3_proposal1_semantic_fingerprint_detects_module_edit_without_version_bump(tmp_path: Path, monkeypatch):
    import hashlib

    fp_real = compute_model1_semantic_fingerprint(force_recompute=True)
    assert len(fp_real) == 64

    # Copy ai semantic files into temp dir and mutate one byte inside `slm_verified_normalizer.py`
    fake_ai_dir = tmp_path / "app" / "ai"
    fake_ai_dir.mkdir(parents=True)
    for fname in rt_mod._MODEL1_SEMANTIC_MODULE_FILES:
        src = BACKEND_DIR / "app" / "ai" / fname
        (fake_ai_dir / fname).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    # Point `__file__` of rt_mod temporarily into tmp cache? Instead patch Path.read_text or __file__ safely
    orig_file = rt_mod.__file__
    try:
        rt_mod.__file__ = str(fake_ai_dir / "local_slm_runtime.py")
        fp_copy = compute_model1_semantic_fingerprint(force_recompute=True)
        assert fp_copy == fp_real

        # Simulate semantic edit in parser without touching LOCAL_GEOMETRY_PARSER_VERSION
        p_parser = fake_ai_dir / "local_geometry_parser.py"
        p_parser.write_text(p_parser.read_text(encoding="utf-8") + "\n# semantic edit\n", encoding="utf-8")
        fp_mutated = compute_model1_semantic_fingerprint(force_recompute=True)
        assert fp_mutated != fp_real

        # Simulate shared hybrid_surface dict including model1_semantic_fingerprint
        h1 = hashlib.sha256(json.dumps({"parser": "local-geometry-parser/3", "m1": fp_real}, sort_keys=True).encode()).hexdigest()
        h2 = hashlib.sha256(json.dumps({"parser": "local-geometry-parser/3", "m1": fp_mutated}, sort_keys=True).encode()).hexdigest()
        assert h1 != h2
    finally:
        rt_mod.__file__ = orig_file
        compute_model1_semantic_fingerprint(force_recompute=True)


def test_p3_proposal2_transport_extractor_stays_fail_closed_on_malformed_and_unquoted_wire():
    from app.ai.typed_fact_next_extraction import (
        TypedFactNextValidationError,
        extract_typed_fact_next_v2,
        parse_typed_fact_next_v2,
    )

    src = "Cho hình chóp S.ABC có đáy ABC đều cạnh a, SA ⊥ (ABC), SA = 2a. Tính thể tích khối chóp S.ABC."
    # 1. Malformed wire payload missing schema_version -> SCHEMA_VERSION_MISMATCH
    bad_wire = {"candidates": [{"content": {"parts": [{"text": json.dumps({"unexpected_field": 123})}]}}]}
    ext_bad = TransportExtractor(lambda _req: bad_wire)
    res_bad = extract_typed_fact_next_v2(src, ext_bad)
    assert res_bad.payload is None and res_bad.code == "SCHEMA_VERSION_MISMATCH"

    # 2. Wire payload carrying invalid TypedFactNextV2 fields -> fail closed INVALID_TYPED_FACT_NEXT
    bad_tf_wire = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "schema_version": "typed-fact-next/2",
                                    "problem_text": src,
                                    "length_unit": "a",
                                    "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": "hình chóp S.ABC"}],
                                    "premises": "NOT_A_LIST",
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }
    ext_tf_bad = TransportExtractor(lambda _req: bad_tf_wire)
    res_tf_bad = extract_typed_fact_next_v2(src, ext_tf_bad)
    assert res_tf_bad.payload is None and res_tf_bad.code == "INVALID_TYPED_FACT_NEXT"

    # 3. Direct strict schema validation remains fail-closed
    with pytest.raises(TypedFactNextValidationError):
        parse_typed_fact_next_v2({"schema_version": "typed-fact-next/2", "problem_text": src, "solids": []})


def _prototype_derive_cube_edge_from_diagonal(
    *,
    explicit_side_sq: Fraction | None,
    space_diag_sq: Fraction | None = None,
    face_diag_sq: Fraction | None = None,
) -> tuple[str, Fraction | None]:
    """Exact squared-rational prototype for P3 Proposal 3 (`C10` cube-from-diagonal Kernel rule)."""
    inferred: list[Fraction] = []
    if space_diag_sq is not None:
        if space_diag_sq <= 0:
            return ("NON_POSITIVE_LENGTH", None)
        inferred.append(space_diag_sq / 3)
    if face_diag_sq is not None:
        if face_diag_sq <= 0:
            return ("NON_POSITIVE_LENGTH", None)
        inferred.append(face_diag_sq / 2)
    if explicit_side_sq is not None:
        if explicit_side_sq <= 0:
            return ("NON_POSITIVE_LENGTH", None)
        inferred.append(explicit_side_sq)
    if not inferred:
        return ("MISSING_DIMENSION", None)
    if len(set(inferred)) > 1:
        return ("INCONSISTENT_FACTS", None)
    return ("VERIFIED", inferred[0])


def test_p3_proposal3_cube_diagonal_exact_deduction_and_contradiction_prototype():
    # 1. C10 positive: space diagonal AC' = 3√3 -> d^2 = 27 -> a^2 = 9 -> a = 3, V = 27
    st1, a2_1 = _prototype_derive_cube_edge_from_diagonal(explicit_side_sq=None, space_diag_sq=Fraction(27))
    assert st1 == "VERIFIED" and a2_1 == Fraction(9)
    assert math.isqrt(a2_1.numerator) ** 3 == 27

    # 2. Face diagonal df = 4√2 -> df^2 = 32 -> a^2 = 16 -> a = 4, V = 64
    st2, a2_2 = _prototype_derive_cube_edge_from_diagonal(explicit_side_sq=None, face_diag_sq=Fraction(32))
    assert st2 == "VERIFIED" and a2_2 == Fraction(16)
    assert math.isqrt(a2_2.numerator) ** 3 == 64

    # 3. Symbolic d = a√3 (coefficient squared = 3) -> a_coeff^2 = 1 -> V_coeff = 1 (a^3)
    st3, a2_3 = _prototype_derive_cube_edge_from_diagonal(explicit_side_sq=None, space_diag_sq=Fraction(3))
    assert st3 == "VERIFIED" and a2_3 == Fraction(1)

    # 4. Contradiction: explicit side = 3 (a^2=9) AND space diagonal AC' = 5 (d^2=25 != 27) -> INCONSISTENT_FACTS
    st4, a2_4 = _prototype_derive_cube_edge_from_diagonal(explicit_side_sq=Fraction(9), space_diag_sq=Fraction(25))
    assert st4 == "INCONSISTENT_FACTS" and a2_4 is None

    # 5. Zero Source-Gate bypass: payload claiming side="3" while quoting "đường chéo AC' = 3√3" is REFUSED
    src_c10 = "Cho hình lập phương ABCD.A'B'C'D' có đường chéo AC' = 3√3. Tính thể tích khối lập phương ABCD.A'B'C'D'."
    forged_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": src_c10,
        "length_unit": "1",
        "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "ABCD.A'B'C'D'", "quote": "hình lập phương ABCD.A'B'C'D'"}],
        "premises": [
            {"kind": "right_prism", "args": {"base": ["A", "B", "C", "D"], "top": ["A'", "B'", "C'", "D'"]}, "quote": "hình lập phương ABCD.A'B'C'D'", "solid_id": "s1"},
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "3"}, "quote": "đường chéo AC' = 3√3", "solid_id": "s1"},
        ],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "hình lập phương ABCD.A'B'C'D'"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối lập phương ABCD.A'B'C'D'"}],
    }
    res_forged = run_hybrid_offline(src_c10, ReplayExtractor({src_c10: forged_payload}), policy=_policy())
    assert (res_forged.response.get("route_d") or {}).get("status") == "REFUSED"


def test_p0_runtime_loaded_model_identity_and_mismatch_fail_closed(tmp_path: Path):
    """P0 regression: runtime/harness expose loaded GGUF SHA-256 across shutdown and refuse model_key=None base drift."""
    prov_v9 = ensure_local_slm_provisioned(model_key="v9", allow_download=False, force_rehash=False)
    prov_base = ensure_local_slm_provisioned(model_key=None, allow_download=False, force_rehash=False)
    assert prov_v9.model_spec.sha256 == "73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35"
    assert prov_base.model_spec.sha256 == "ac2d97712095a558e31573f62f466a3f9d93990898b0ec79d7c974c1780d524a"

    rt = LocalSlmRuntime(allow_download=False)
    assert rt.loaded_model_identity() is None
    assert rt.status()["loaded_model_identity"] is None

    v9_log = tmp_path / "llama-server-v9.log"
    v9_log.write_text(f"main: loading model '{prov_v9.model_path}'\nserver is listening\n", encoding="utf-8")
    with rt._proc_lock:
        rt._provisioned = prov_v9
        rt._last_log_path = v9_log

    # Still preserves AxoV9 identity even when server process is idle/shut down (server_alive=False)
    rt_id = rt.loaded_model_identity(force_rehash=True)
    assert rt_id is not None
    assert rt_id["model_key"] == "qwen3-0.6b-axo-v9-q4_k_m"
    assert rt_id["actual_disk_sha256"] == prov_v9.model_spec.sha256
    assert rt_id["model_size_bytes"] == 396704736
    assert rt_id["server_alive"] is False
    assert rt.status()["loaded_model_identity"]["actual_disk_sha256"] == prov_v9.model_spec.sha256

    inf_v9 = rt_mod.LocalSlmInferenceResult(
        raw_content="{}",
        parsed_json={},
        model_key=prov_v9.model_spec.model_key,
        model_sha256=prov_v9.model_spec.sha256,
        runtime_version=rt_mod.LOCAL_SLM_RUNTIME_VERSION,
        server_load_time_ms=10.0,
        inference_time_ms=20.0,
        prompt_tokens=10,
        completion_tokens=2,
        thinking_stripped=False,
        server_restarted=False,
        python_rss_mib=100.0,
        server_rss_mib=400.0,
        combined_rss_mib=500.0,
        server_peak_rss_mib=410.0,
        threads=6,
        ctx_size=2048,
        model_path=str(prov_v9.model_path),
        model_size_bytes=396704736,
        server_log_path=str(v9_log),
    )
    verified = IA.verify_runtime_model_identity(
        "v9",
        runtime=rt,
        inference_results=[inf_v9],
        require_runtime_loaded=True,
        require_log_match=True,
    )
    assert verified["verified"] is True
    assert verified["llama_server_log_matched"] is True

    # Simulate exact prior bug: runtime holds base `model_key=None` (ac2d9771..., 396705472 B) while claiming v9
    with rt._proc_lock:
        rt._provisioned = prov_base
    with pytest.raises(RuntimeError, match="MODEL_IDENTITY_MISMATCH"):
        IA.verify_runtime_model_identity("v9", runtime=rt, require_runtime_loaded=True)

    # Restore v9 runtime, but inject an inference row stamped with base sha256 or wrong log -> must fail closed
    with rt._proc_lock:
        rt._provisioned = prov_v9
    inf_wrong = rt_mod.LocalSlmInferenceResult(
        raw_content="{}",
        parsed_json={},
        model_key=prov_base.model_spec.model_key,
        model_sha256=prov_base.model_spec.sha256,
        runtime_version=rt_mod.LOCAL_SLM_RUNTIME_VERSION,
        server_load_time_ms=10.0,
        inference_time_ms=20.0,
        prompt_tokens=10,
        completion_tokens=2,
        thinking_stripped=False,
        server_restarted=False,
        python_rss_mib=100.0,
        server_rss_mib=400.0,
        combined_rss_mib=500.0,
        server_peak_rss_mib=410.0,
        threads=6,
        ctx_size=2048,
        model_path=str(prov_base.model_path),
        model_size_bytes=396705472,
    )
    with pytest.raises(RuntimeError, match="MODEL_IDENTITY_MISMATCH"):
        IA.verify_runtime_model_identity("v9", runtime=rt, inference_results=[inf_wrong])

    bad_log = tmp_path / "llama-server-base.log"
    bad_log.write_text(f"main: loading model '{prov_base.model_path}'\n", encoding="utf-8")
    with rt._proc_lock:
        rt._last_log_path = bad_log
    with pytest.raises(RuntimeError, match="MODEL_IDENTITY_MISMATCH"):
        IA.verify_runtime_model_identity("v9", runtime=rt, require_log_match=True)


def test_p0_stat_signature_not_hash_equivalent_under_preserved_mtime_and_size(tmp_path: Path, monkeypatch):
    """P0/P1 audit: prove stat-tuple memoization can miss same-size + preserved-mtime edits while force_recompute=True catches them."""
    import hashlib
    import os
    from app.ai import hybrid_offline as HO

    fake_ai = tmp_path / "ai_mod"
    fake_ai.mkdir()
    mod_file = fake_ai / "local_geometry_parser.py"
    orig_bytes = b"# parser v3\nVALUE = 1\n"
    mod_file.write_bytes(orig_bytes)
    orig_st = mod_file.stat()

    fake_script = fake_ai / "local_slm_runtime.py"
    fake_script.write_text("# stub\n", encoding="utf-8")

    monkeypatch.setattr(rt_mod, "_MODEL1_SEMANTIC_MODULE_FILES", ("local_geometry_parser.py",))
    monkeypatch.setattr(rt_mod, "_MODEL1_FP_CACHE", None)
    monkeypatch.setattr(rt_mod, "_MODEL1_FP_STAT_SIG", None)
    # Point Path(rt_mod.__file__).resolve().parent to fake_ai via monkeypatched __file__
    monkeypatch.setattr(rt_mod, "__file__", str(fake_script))

    fp_initial = compute_model1_semantic_fingerprint(force_recompute=True)
    # Mutate 1 byte in-place (IDENTICAL byte size) and preserve EXACT st_atime_ns + st_mtime_ns
    mut_bytes = b"# parser v3\nVALUE = 2\n"
    assert len(mut_bytes) == len(orig_bytes)
    mod_file.write_bytes(mut_bytes)
    os.utime(mod_file, ns=(orig_st.st_atime_ns, orig_st.st_mtime_ns))

    fp_stat_cached = compute_model1_semantic_fingerprint(force_recompute=False)
    fp_recomputed = compute_model1_semantic_fingerprint(force_recompute=True)

    assert fp_stat_cached == fp_initial  # Demonstrates why stat-only cache is NOT hash-equivalent!
    assert fp_recomputed != fp_initial
    cfg_hash = rt_mod.model1_semantic_fingerprint_components(force_recompute=True)["__effective_semantic_config__"]
    expected_digest = hashlib.sha256(
        json.dumps(
            {
                "local_geometry_parser.py": hashlib.sha256(mut_bytes).hexdigest(),
                "__effective_semantic_config__": cfg_hash,
            },
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    assert fp_recomputed == expected_digest

    # Also verify model switch rotates LocalSlmV9HybridRun cache_key across models
    k_v9 = HO.prepare_local_slm_v9_hybrid("Cho hình chóp S.ABC.", model_key="v9").cache_key
    k_v7 = HO.prepare_local_slm_v9_hybrid("Cho hình chóp S.ABC.", model_key="v7").cache_key
    k_q25 = HO.prepare_local_slm_v9_hybrid("Cho hình chóp S.ABC.", model_key="qwen2.5-0.5b-instruct-q4_k_m").cache_key
    assert len({k_v9, k_v7, k_q25}) == 3

