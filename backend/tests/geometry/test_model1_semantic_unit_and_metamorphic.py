# -*- coding: utf-8 -*-
"""Unit and metamorphic tests for Model 1 Phase 13 generalizable semantic robustness & neuro-symbolic wiring."""
from __future__ import annotations

import json

from app.ai import adaptive_input_router as AIR
from app.ai import compositional_clause_analysis as CCA
from app.ai import hybrid_offline as HO
from app.ai import local_clause_refs_wire as W2
from app.ai import local_slm_extractor as LSE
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
