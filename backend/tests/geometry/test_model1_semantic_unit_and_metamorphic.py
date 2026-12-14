# -*- coding: utf-8 -*-
"""Unit and metamorphic tests for Model 1 Phase 13 generalizable semantic robustness & neuro-symbolic wiring."""
from __future__ import annotations

import json

import pytest

from app.ai import adaptive_input_router as AIR
from app.ai import compositional_clause_analysis as CCA
from app.ai import hybrid_offline as HO
from app.ai import local_clause_refs_wire as W2
from app.ai import local_slm_extractor as LSE
from app.ai import local_slm_runtime as LSR
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding


def _serve_local(text: str) -> str:
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    norm = normalize_for_slm_grounding(text, normalizer_version="v4").canonical_text
    out = AIR.route_text_input(norm, allow_live_ai=False, policy=pol)
    return out.status


def test_b3_midpoint_equivalence_and_non_equivalence_guard():
    equiv_a = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. "
        "Gọi M là trung điểm của đoạn thẳng SC. Tính thể tích khối chóp S.ABCD."
    )
    equiv_b = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. "
        "Trên đoạn SC lấy điểm M nằm giữa S và C sao cho MS = MC. Tính thể tích khối chóp S.ABCD."
    )
    n_b = normalize_for_slm_grounding(equiv_b, normalizer_version="v4")
    assert "VN20_MIDPOINT_BETWEEN_EQUIDISTANT" in [s.rule_id for s in n_b.steps]
    assert "trung điểm của đoạn thẳng SC" in n_b.canonical_text
    assert _serve_local(equiv_a) == "SERVED"
    assert _serve_local(equiv_b) == "SERVED"

    # Guard: bare "SM = MA" WITHOUT on-segment / collinearity condition MUST NOT entail midpoint!
    bare_eq = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với (ABC), SA = 2a. "
        "Biết điểm M thỏa mãn SM = MA. Tính khoảng cách từ M đến (SBC)."
    )
    n_guard = normalize_for_slm_grounding(bare_eq, normalizer_version="v4")
    assert "VN20_MIDPOINT_BETWEEN_EQUIDISTANT" not in [s.rule_id for s in n_guard.steps]
    assert "trung điểm" not in n_guard.canonical_text.lower()
    assert AIR.route_text_input(n_guard.canonical_text, allow_live_ai=False).status != "SERVED"


def test_existential_opener_vs_genuine_conditional_guard():
    # Textbook existential opener should safely rewrite and serve
    rec01 = (
        "Giả sử ta có khối chóp T.KLMN với đáy KLMN là hình vuông có cạnh 5a; "
        "đường thẳng TK vuông góc với mặt phẳng đáy (KLMN) và TK = 12a. "
        "Khi đó xác định khoảng cách từ K đến mặt phẳng (TLM)."
    )
    res_rec = normalize_for_slm_grounding(rec01, normalizer_version="v4")
    rules = [s.rule_id for s in res_rec.steps]
    assert "VN20_EXISTENTIAL_OPENER" in rules
    assert "VN20_KHI_DO_ASK" in rules
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    out_rec = AIR.route_text_input_local_slm(rec01, model_key="v9", closure_mode="v9", normalizer_version="v4", policy=pol, allow_download=False)
    assert out_rec.status == "SERVED"
    assert out_rec.response["route_d"]["answers"] == {"q1": "60a/13"}

    # Genuine conditional hypothesis MUST STILL BE REFUSED fail-closed
    gen_cond = (
        "Cho hình chóp T.KLMN có đáy KLMN là hình vuông cạnh 5a, TK vuông góc với (KLMN). "
        "Giả sử TK = 12a thì hãy xác định khoảng cách từ K đến (TLM)."
    )
    res_cond = normalize_for_slm_grounding(gen_cond, normalizer_version="v4")
    assert "VN20_EXISTENTIAL_OPENER" not in [s.rule_id for s in res_cond.steps]
    out_cond = AIR.route_text_input_local_slm(gen_cond, model_key="v9", closure_mode="v9", normalizer_version="v4", policy=pol, allow_download=False)
    assert out_cond.status == "REFUSED"
    assert (out_cond.response["route_d"].get("refusal") or {}).get("code") == "CONDITIONAL_CLAUSE"


def test_benign_no_numeric_length_meta_handling():
    p_cube = (
        "Cho hình lập phương DEFG.D'E'F'G'. Không cần cho độ dài cạnh, "
        "hãy xác định góc giữa hai đường thẳng DF' và D'E'."
    )
    comp = CCA.analyze_compositional_geometry(p_cube)
    assert not comp.has_negated_command
    res_n = normalize_for_slm_grounding(p_cube, normalizer_version="v4")
    assert "VN20_META_NO_NUMERIC_LENGTH" in [s.rule_id for s in res_n.steps]
    assert "Không cần" not in res_n.canonical_text


def test_dynamic_r2_grammar_excludes_spurious_curved_solids_and_distinguishes_prism():
    poly_prompt = (
        "Cho hình lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác đều cạnh 2a và UU' = 3a. "
        "Tính thể tích khối lăng trụ."
    )
    g_poly = W2.build_grammar_for_source(poly_prompt)
    # "lăng trụ" must NEVER enable curved cylinder/cone/sphere/cone_frustum!
    for forbidden in ('"\\"sphere\\""', '"\\"cone\\""', '"\\"cylinder\\""', '"\\"cone_frustum\\""', "s-curved-tail"):
        assert forbidden not in g_poly
    assert '"0"' in g_poly and '"1"' in g_poly and '"2"' not in g_poly

    cone_prompt = "Xét hình nón có đỉnh I, chiều cao h = 8a và bán kính đáy r = 6a. Tính thể tích khối nón."
    g_cone = W2.build_grammar_for_source(cone_prompt)
    assert '"\\"cone\\""' in g_cone
    assert '"\\"sphere\\""' not in g_cone
    assert '"\\"cylinder\\""' not in g_cone


def test_oblique_prism_never_becomes_right_prism_across_v10_and_r2():
    obl_txt = (
        "Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. "
        "Hình chiếu vuông góc của A' lên mặt phẳng (ABC) là trung điểm H của cạnh AB, biết A'H = 6a. "
        "Tính thể tích khối lăng trụ ABC.A'B'C'."
    )
    ctx = LSE.build_compact_clause_context(obl_txt)
    g_v10 = LSE.build_compact_grammar_for_context(ctx, wire_format="compact_tuple_v10")
    assert '"\\"pri\\"" "," "\\"ABC.A\'B\'C\'\\"" "," "0"' in g_v10
    v10_raw = {
        "s": [0, "pri", "ABC.A'B'C'", 1],
        "r": [[0, "reg_poly", "ABC", "4a"], [1, "proj", "A'", "ABC", "H"], [1, "mid", "AB", "H"], [1, "len", "A'H", "6a"]],
        "g": [[2, "vol", "ABC.A'B'C'"]],
    }
    lowered_v10, _ = LSE.validate_and_lower_compact_clause(ctx=ctx, raw_slm_json=LSE.expand_compact_tuple_v10_to_v9_dict(v10_raw), closure_mode="v9")
    assert lowered_v10 is not None
    assert not any(p["kind"] == "right_prism" for p in lowered_v10.get("premises", []))

    r2_raw = json.dumps({
        "v": "r2",
        "s": [[0, "prism", "s1", "ABC.A'B'C'"]],
        "p": [[0, "s1", "right_prism", "ABC", "A'B'C'"], [0, "s1", "regular_polygon", "ABC", "4a"], [1, "s1", "segment_length", "A'H", "6a"]],
        "m": [[2, "s1", "volume", "q1", "s1"]],
    }, ensure_ascii=False)
    lowered_r2 = W2.lower(obl_txt, r2_raw)
    assert not any(p["kind"] == "right_prism" for p in lowered_r2.get("premises", []))


def test_wire_v2_angle_and_cube_lowering_and_metamorphic_invariance():
    # Cube unitless + vertex_angle degree strip + prime normalization
    cube_txt = "Cho hình lập phương PQRS.P′Q′R′S′. Tính góc giữa đường thẳng PR′ và mặt phẳng (PQRS)."
    lowered = W2.lower(
        cube_txt,
        json.dumps({"v": "r2", "s": [[0, "prism", "s1", "PQRS.P′Q′R′S′"]], "m": [[1, "s1", "ang_lp", "q1", "PR′", "PQRS"]]}, ensure_ascii=False),
    )
    kinds = [p["kind"] for p in lowered.get("premises", [])]
    assert "right_prism" in kinds and "regular_polygon" in kinds and "equal_length" in kinds
    assert lowered["solids"][0]["notation"] == "PQRS.P'Q'R'S'"

    # Metamorphic: vertex rename + clause reorder keep identical canonical serving answers
    base = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính khoảng cách từ A đến (SBD)."
    renamed = "Cho hình chóp P.KLMN có đáy KLMN là hình vuông cạnh 4a, PK vuông góc với (KLMN) và PK = 6a. Tính khoảng cách từ K đến (PLN)."
    reordered = "Cho hình chóp S.ABCD. Biết SA = 6a và SA vuông góc với (ABCD). Đáy ABCD là hình vuông cạnh 4a. Tính khoảng cách từ A đến (SBD)."
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    answers = [AIR.route_text_input(p, allow_live_ai=False, policy=pol).response["route_d"]["answers"] for p in (base, renamed, reordered)]
    assert answers == [{"q1": "6a√22/11"}] * 3


def test_f2_capability_dual_wire_routing_uses_surface_cues_only():
    assert AIR.select_capability_aware_wire_format("Cho hình chóp S.ABC có đáy ABC đều cạnh a, SA ⊥ (ABC), SA = 2a. Tính d(A,(SBC)).") == "compact_tuple_v10"
    assert AIR.select_capability_aware_wire_format("Cho hình lăng trụ đứng UVW.U'V'W' cạnh UU'=4a. Tính diện tích thiết diện cắt bởi (U'VW).") == "compact_clause_refs_v2"
    assert AIR.select_capability_aware_wire_format("Xét hình nón đỉnh I, chiều cao 8a, bán kính 6a. Tính thể tích khối nón.") == "compact_clause_refs_v2"
    assert AIR.select_capability_aware_wire_format("Cho hình chóp S.ABCD và mặt cầu (O) ngoại tiếp S.ABCD. Tính bán kính mặt cầu.") == "compact_clause_refs_v2"


def test_stabilization_openers_and_classroom_guards():
    # Spatial framing without comma + teacher/student request closers preserve math & strip Oxyz only never
    spatial = "Trong không gian cho khối lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác đều cạnh 2a và cạnh bên UU' = 3a. Gọi R là trung điểm của V'W'. Tính khoảng cách giữa hai đường thẳng UU' và VR và tính góc giữa UR với mặt phẳng (UVW)."
    cls_req = "Thầy giao bài: tứ diện K.LMN có ba cạnh KL, KM, KN đôi một vuông góc với nhau, KL = 4, KM = 6, KN = 9. Tính thể tích khối tứ diện K.LMN giúp thầy nhé."
    assert _serve_local(spatial) == "SERVED"
    assert _serve_local(cls_req) == "SERVED"

    # Negative guards: Oxyz and genuine conditionals remain untouched
    oxyz = "Trong không gian tọa độ Oxyz cho hình chóp S.ABCD có S(0,0,1). Tính thể tích."
    n_ox = normalize_for_slm_grounding(oxyz, normalizer_version="v4")
    assert "Oxyz" in n_ox.canonical_text
    assert _serve_local(oxyz) != "SERVED"


def test_stabilization_base_center_isosceles_apex_and_distance_xuong():
    # Center-after-side minimal pair vs trapezoid negative guard
    sq_center = "Cho hình chóp P.UVWX có đáy UVWX là hình vuông cạnh 4a, tâm O và PO vuông góc với (UVWX), biết PO = 2a√7. Tính thể tích khối chóp P.UVWX."
    n_sq = normalize_for_slm_grounding(sq_center, normalizer_version="v4")
    assert "VN21_BASE_SIDE_BEFORE_CENTER" in [s.rule_id for s in n_sq.steps]
    assert _serve_local(sq_center) == "SERVED"

    trap_center = "Cho hình chóp S.ABCD có đáy ABCD là hình thang cạnh 4a, tâm O và SO vuông góc (ABCD), SO = 5a. Tính thể tích."
    n_tr = normalize_for_slm_grounding(trap_center, normalizer_version="v4")
    assert "VN21_BASE_SIDE_BEFORE_CENTER" not in [s.rule_id for s in n_tr.steps]

    # Isosceles apex angle vs mismatched vertex guard & conditional guard
    iso_ok = "Cho hình lăng trụ đứng GHI.G'H'I' có tam giác GHI cân tại G với GH = GI = 5a, góc ở đỉnh tại G bằng 120° và GG' = 6a. Tính thể tích khối lăng trụ GHI.G'H'I'."
    n_iso = normalize_for_slm_grounding(iso_ok, normalizer_version="v4")
    assert "VN21_ISOSCELES_APEX_ANGLE" in [s.rule_id for s in n_iso.steps]
    assert _serve_local(iso_ok) == "SERVED"

    iso_mismatch = "Cho lăng trụ đứng UVW.U'V'W' có tam giác UVW cân tại U với UV = UW = 5a, góc ở đỉnh tại V bằng 120°, UU' = 4a. Tính thể tích."
    n_mm = normalize_for_slm_grounding(iso_mismatch, normalizer_version="v4")
    assert "VN21_ISOSCELES_APEX_ANGLE" not in [s.rule_id for s in n_mm.steps]

    # Distance "xuống mặt phẳng" minimal pair
    dist_xuong = "Cho tứ diện V.BCD có đáy BCD là tam giác vuông ở B, BC = 6a, BD = 8a, VB vuông góc với (BCD) và VB = 6a. Gọi F là hình chiếu vuông góc của B lên VC. Hãy xác định khoảng cách từ điểm F xuống mặt phẳng (BCD)."
    n_dx = normalize_for_slm_grounding(dist_xuong, normalizer_version="v4")
    assert "VN21_DIST_XUONG_TO_DEN" in [s.rule_id for s in n_dx.steps]
    assert _serve_local(dist_xuong) == "SERVED"

    # Second syntactic form of point-on-segment equidistant midpoint
    mid_pt = "Xét khối chóp Q.KLMN với đáy KLMN là hình vuông cạnh 4a, đường thẳng QK vuông góc với (KLMN) và độ dài QK = 4a. Gọi I là điểm nằm trên đoạn thẳng QN sao cho IQ = IN. Tính khoảng cách từ điểm I tới mặt phẳng (QLM)."
    assert _serve_local(mid_pt) == "SERVED"


def test_stabilization_section_area_and_no_numeric_meta():
    sec_prism = "Cho khối lăng trụ đứng UVW.U'V'W' có tam giác UVW cân tại U với UV = UW = 5a, góc ở đỉnh tại U bằng 120°, và cạnh bên UU' = 4a. Tính thể tích khối lăng trụ và diện tích thiết diện khi cắt khối bởi mặt phẳng (U'VW)."
    sec_con = "Xét khối chóp I.EFGH có đáy EFGH là hình vuông cạnh 6a, IE vuông góc với (EFGH) và IE = 8a. Gọi M là trung điểm của cạnh IG. Dựng thiết diện của khối chóp khi cắt bởi mặt phẳng đi qua E, F và M."
    meta_cung_cap = "Xét khối lập phương HIKL.H'I'K'L'. Không cần cung cấp kích thước cạnh, hãy tính góc giữa hai đường thẳng HK' và IL'."
    meta_only_no_goal = "Cho khối lập phương ABCD.A'B'C'D'. Không cần cung cấp kích thước cạnh."

    assert _serve_local(sec_prism) == "SERVED"
    assert _serve_local(sec_con) == "SERVED"
    assert _serve_local(meta_cung_cap) == "SERVED"
    assert _serve_local(meta_only_no_goal) != "SERVED"
    assert CCA.META_NO_CALC_RE.fullmatch("Không cần cung cấp kích thước cạnh.")


def test_stabilization_c1_grammar_and_duplicate_id_guards():
    # Distinct solids or distinct sections must NEVER reuse s1 / sec1 silently
    with pytest.raises(W2.WireV2Error):
        W2.lower(
            "Cho hình chóp S.ABC và hình lập phương ABCD.A'B'C'D'. Tính thể tích.",
            '{"v":"r2","s":[[0,"pyramid","s1","S.ABC"],[0,"prism","s1","ABCD.A\'B\'C\'D\'"]]}',
        )
    with pytest.raises(W2.WireV2Error):
        W2.lower(
            "Cho hình chóp S.ABCD có thiết diện cắt bởi (P) và thiết diện cắt bởi (Q).",
            '{"v":"r2","s":[[0,"pyramid","s1","S.ABCD"]],"x":[[0,"s1","constrained","sec1","P",[["contains_points",["A","B","C"]]]],[0,"s1","constrained","sec1","Q",[["contains_points",["A","C","D"]]]]]}',
        )

    # Multi-section cue activates sec1 | sec2 even without literal "hai thiết diện"
    g_ms = W2.build_grammar_for_source("Cho hình chóp S.ABCD. Dựng thiết diện cắt bởi (MNP) và thiết diện thứ nhất hay thiết diện bởi (EGF).")
    assert '"\\"sec1\\"" | "\\"sec2\\""' in g_ms

    # Polyhedron with section cue disallows bare sid in m-area and lowers unique section area
    g_poly = W2.build_grammar_for_source("Cho lăng trụ UVW.U'V'W' có UV=4a, UU'=6a. Tính diện tích thiết diện cắt bởi (U'VW).")
    assert "m-area ::= \"\\\"area\\\"\" comma id-tok comma (sec-tgt | poly-ref)" in g_poly
    low_area = W2.lower(
        "Cho lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác đều cạnh 4a và UU' = 6a. Tính diện tích thiết diện khi cắt bởi mặt phẳng (U'VW).",
        '{"v":"r2","s":[[0,"prism","s1","UVW.U\'V\'W\'"]],"p":[[0,"s1","right_prism","UVW","U\'V\'W\'"],[0,"s1","regular_polygon","UVW","4a"],[0,"s1","segment_length","UU\'","6a"]],"x":[[1,"s1","constrained","sec1","",[["contains_points",["U\'","V","W"]]]]],"m":[[1,"s1","area","q1","s1"]]}',
    )
    assert low_area["math_goals"][0]["target"] == {"section_id": "sec1"}


def test_stabilization_d1_bounded_fallback_telemetry_and_missing_dim_no_retry(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    calls: list[str] = []

    def _stub_missing_dim_extract(text: str, **kwargs):
        wf = str(kwargs.get("wire_format") or "unknown")
        calls.append(wf)
        return LSE.LocalSlmExtractionResult(
            ok=False,
            strategy="compact_clause",
            model_key=LSR.DEFAULT_LOCAL_SLM_MODEL_KEY,
            model_sha256="stub-sha",
            norm_text=text,
            wire_payload=None,
            canonical_payload=None,
            reason_code="MISSING_DIMENSION",
            reason_detail="stub missing dimension",
            failure_taxonomy="missing_dimension",
            grounding_envelope={"unresolved": [{"kind": "missing_operand", "excerpt": "chưa rõ độ dài cạnh", "reason": "dimension"}]},
            inference=LSR.LocalSlmInferenceResult(
                raw_content="{}",
                parsed_json={},
                model_key=LSR.DEFAULT_LOCAL_SLM_MODEL_KEY,
                model_sha256="stub-sha",
                runtime_version="test",
                server_load_time_ms=0.0,
                inference_time_ms=10.0,
                prompt_tokens=60,
                completion_tokens=40,
                thinking_stripped=False,
                server_restarted=False,
                python_rss_mib=None,
                server_rss_mib=None,
                combined_rss_mib=None,
                server_peak_rss_mib=None,
                threads=4,
                ctx_size=1536,
            ),
        )

    class _StubStatusRuntime:
        def status(self) -> dict[str, object]:
            return {"active_ctx_size": 1536}

    # 1. MISSING_DIMENSION must NOT trigger bounded wire fallback (single SLM inference only)
    missing_prompt = (
        "Xét khối chóp S.ABCD nhận mặt đáy ABCD làm hình vuông đều chưa rõ độ dài cạnh, "
        "SA vuông góc với (ABCD) cùng mặt cầu ngoại tiếp. Tính thể tích?"
    )
    calls.clear()
    with monkeypatch.context() as mp:
        mp.setattr(LSE, "run_local_slm_extraction", _stub_missing_dim_extract)
        out_md = AIR.route_text_input_local_slm(
            missing_prompt,
            wire_format="bounded_fallback_r2_v10",
            runtime=_StubStatusRuntime(),
            use_cache=False,
            policy=pol,
        )
    assert out_md.status == "REFUSED"
    assert len(calls) == 1
    assert out_md.response["route_d"]["refusal"]["reason_code"] == "MISSING_DIMENSION"
    assert out_md.response["route_d"]["slm_inference_calls"] == 1
    assert "wire_fallback_attempted" not in out_md.response["route_d"]

    # 2. Failed bounded fallback still records transparent telemetry (recovered=False, slm_inference_calls=2)
    class _AlwaysMismatchRuntime:
        def status(self) -> dict[str, object]:
            return {"active_ctx_size": 1536}

        def chat_completion_json(self, **kwargs):
            wf = kwargs.get("grammar") or ""
            calls.append("r2" if wf else "v10")
            bad_raw = "{not valid json" if wf else '{"s":[0,"pyr","S.ABCD",0],"r":[],"g":[]}'
            return LSR.LocalSlmInferenceResult(
                raw_content=bad_raw,
                parsed_json=None if wf else json.loads(bad_raw),
                model_key=LSR.DEFAULT_LOCAL_SLM_MODEL_KEY,
                model_sha256="stub-sha",
                runtime_version="test",
                server_load_time_ms=0.0,
                inference_time_ms=8.0,
                prompt_tokens=60,
                completion_tokens=12,
                thinking_stripped=False,
                server_restarted=False,
                python_rss_mib=None,
                server_rss_mib=None,
                combined_rss_mib=None,
                server_peak_rss_mib=None,
                threads=4,
                ctx_size=1536,
            )

    calls.clear()
    out_fb = AIR.route_text_input_local_slm(
        "Xét chóp lạ M.NPQR và mặt cầu ngoại tiếp có tỷ lệ góc đặc biệt chưa mẫu nào khớp. Hãy tìm bán kính?",
        wire_format="bounded_fallback_r2_v10",
        runtime=_AlwaysMismatchRuntime(),
        use_cache=False,
        policy=pol,
    )
    rd_fb = out_fb.response["route_d"]
    assert rd_fb["wire_fallback_attempted"] == "compact_clause_refs_v2->compact_tuple_v10"
    assert rd_fb["wire_fallback_recovered"] is False
    assert rd_fb["slm_inference_calls"] == 2
    assert isinstance(rd_fb.get("wire_fallback_ms"), float)


def test_stabilization_c2_qty_tokens_tightened_against_spurious_constants():
    # "vuông góc" / "đều" / "lập phương" must NOT dump arbitrary "60", "1", "2", "30" into GBNF qty rule
    g_pyr = W2.build_grammar_for_source(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. Tính thể tích?"
    )
    qty_line = next(ln for ln in g_pyr.splitlines() if ln.startswith("qty ::= "))
    assert '"\\"4a\\""' in qty_line
    assert '"\\"6a\\""' in qty_line
    for spurious in ('"\\"60\\""', '"\\"30\\""', '"\\"45\\""', '"\\"90\\""', '"\\"1\\""', '"\\"2\\""'):
        assert spurious not in qty_line

    # Explicit degree / ratio literals MUST still remain available when mentioned in source
    g_ang = W2.build_grammar_for_source(
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, góc giữa SB và (ABC) bằng 60°, tỉ số k = 1/2."
    )
    qty_ang = next(ln for ln in g_ang.splitlines() if ln.startswith("qty ::= "))
    assert '"\\"60\\""' in qty_ang
    assert '"\\"1/2\\""' in qty_ang


def test_la16_natural_right_prism_legs_and_missing_right_angle_guard():
    ok = (
        "Trong không gian có lăng trụ đứng ABC.A'B'C' với đáy ABC vuông tại đỉnh A, "
        "hai cạnh góc vuông lần lượt dài AB = a và AC = a√3, chiều cao AA' = 2a. "
        "Hãy tìm khoảng cách từ A tới mặt phẳng (A'BC)."
    )
    assert _serve_local(ok) == "SERVED"

    # Negative guard: without an explicit right-angle witness at the shared vertex A,
    # "hai cạnh góc vuông" MUST NOT be stripped by VN14_LEGS_ASSIGNED_IN_ORDER.
    bad = (
        "Trong không gian có lăng trụ đứng ABC.A'B'C', "
        "hai cạnh góc vuông lần lượt dài AB = a và AC = a√3, chiều cao AA' = 2a. "
        "Hãy tìm khoảng cách từ A tới mặt phẳng (A'BC)."
    )
    norm_bad = normalize_for_slm_grounding(bad, normalizer_version="v4")
    assert "VN14_LEGS_ASSIGNED_IN_ORDER" not in [s.rule_id for s in norm_bad.steps]
    assert "góc vuông" in norm_bad.canonical_text
