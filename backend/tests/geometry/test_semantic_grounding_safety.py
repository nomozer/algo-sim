# -*- coding: utf-8 -*-
"""Regression, safety, mutation, versioning, and metamorphic tests for Phase 3 semantic grounding."""
from __future__ import annotations

import copy
from typing import Any

import pytest

from app.ai.adaptive_input_router import (
    hybrid_offline_policy,
    route_text_input_local_slm,
)
from app.ai.hybrid_offline import ReplayExtractor, run_hybrid_offline
from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.ai.local_slm_extractor import (
    V9_CLOSURE_MODE,
    build_compact_clause_context,
    validate_and_lower_compact_clause,
)
from app.ai.slm_verified_normalizer import (
    SLM_VERIFIED_NORMALIZER_V3_VERSION,
    SLM_VERIFIED_NORMALIZER_VERSION,
    normalize_for_slm_grounding,
)
from app.simulation.geometry_functions.planner import lap_ke_hoach
from app.simulation.geometry_functions.registry import TuChoi, doc_ke_hoach, kiem_nguon
from app.simulation.geometry_functions.typed_fact_next import TypedFactNextPayloadV2
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2
from app.simulation.semantic_program.domain_profile import (
    DOMAIN_HINH_HOC,
    DOMAIN_NGOAI_PHAM_VI,
    detect_domain,
)


def _eval_v4_gate(text: str, raw_slm_json: dict[str, Any] | None = None) -> dict[str, Any]:
    """Normalize with v4 (once available) and evaluate deterministic parser, or compact validator + Source Gate."""
    norm = normalize_for_slm_grounding(text, normalizer_version="v4")
    canon = norm.canonical_text
    if raw_slm_json is None:
        out = route_text_input_local_slm(
            text,
            closure_mode=V9_CLOSURE_MODE,
            normalizer_version="v4",
            runtime=None,
            allow_download=False,
        )
        rd = (out.response or {}).get("route_d") or {}
        return {
            "status": out.status,
            "refusal_code": ((rd.get("refusal") or {}).get("code") or (rd.get("refusal") or {}).get("reason_code")),
            "canonical": canon,
            "norm_version": norm.normalizer_version,
            "solids": (out.local_parse_result.payload or {}).get("solids") if out.local_parse_result and out.local_parse_result.payload else [],
        }

    ctx = build_compact_clause_context(canon)
    lowered, env = validate_and_lower_compact_clause(
        ctx=ctx,
        raw_slm_json=copy.deepcopy(raw_slm_json),
        closure_mode=V9_CLOSURE_MODE,
    )
    if lowered is None:
        return {
            "status": "REFUSED",
            "refusal_code": env.get("reason_code"),
            "rejected_ops": env.get("rejected_ops"),
            "canonical": canon,
            "norm_version": norm.normalizer_version,
        }
    ho = run_hybrid_offline(
        canon,
        ReplayExtractor({canon: lowered}),
        policy=hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}),
    )
    rd = (ho.response or {}).get("route_d") or {}
    return {
        "status": rd.get("status"),
        "refusal_code": ((rd.get("refusal") or {}).get("code") or (rd.get("refusal") or {}).get("reason_code")),
        "canonical": canon,
        "norm_version": norm.normalizer_version,
    }


# ---------------------------------------------------------------------------
# 1. Versioning: v3 unchanged, v4 new default for v9 closure
# ---------------------------------------------------------------------------

def test_normalizer_v3_unchanged_and_v4_default_version():
    from app.ai import slm_verified_normalizer as svn

    assert hasattr(svn, "SLM_VERIFIED_NORMALIZER_V4_VERSION")
    assert svn.SLM_VERIFIED_NORMALIZER_V4_VERSION == "slm-verified-normalizer/4"

    sample = "giúp em với, hình lăng trụ đứng ABC.A'B'C' (đáy ABC là tam giác đều cạnh 4) có AA' = 2. Tính thể tích."
    r2 = normalize_for_slm_grounding(sample, normalizer_version="v2")
    r3 = normalize_for_slm_grounding(sample, normalizer_version="v3")
    r4 = normalize_for_slm_grounding(sample, normalizer_version="v4")

    assert r2.normalizer_version == SLM_VERIFIED_NORMALIZER_VERSION
    assert r3.normalizer_version == SLM_VERIFIED_NORMALIZER_V3_VERSION
    assert r4.normalizer_version == svn.SLM_VERIFIED_NORMALIZER_V4_VERSION
    # Explicit v3 must remain untouched by v4-only rewrites
    assert r3.canonical_text.startswith("giúp em với,")
    assert "(đáy ABC là tam giác đều cạnh 4)" in r3.canonical_text
    assert "giúp em với" not in r4.canonical_text.lower()
    assert "(đáy ABC là tam giác đều cạnh 4)" not in r4.canonical_text

    # Router v9 closure defaults to v4 without breaking explicit v3 callers
    out = route_text_input_local_slm(
        "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2, SA vuông góc với (ABCD) và SA = 3. Tính thể tích.",
        closure_mode=V9_CLOSURE_MODE,
        runtime=None,
    )
    rd = (out.response or {}).get("route_d") or {}
    # Either deterministic raw or v4 normalized succeeds; if normalizer_provenance present it uses v4
    if "normalizer_provenance" in rd:
        assert rd["normalizer_provenance"]["normalizer_version"] == svn.SLM_VERIFIED_NORMALIZER_V4_VERSION
    r_v4_only = route_text_input_local_slm(
        "Vẽ cho em hình lập phương ABCD.A'B'C'D' cạnh 5 với",
        closure_mode=V9_CLOSURE_MODE,
        runtime=None,
    )
    rd4 = (r_v4_only.response or {}).get("route_d") or {}
    assert r_v4_only.status == "SERVED"
    assert rd4["normalizer_provenance"]["normalizer_version"] == svn.SLM_VERIFIED_NORMALIZER_V4_VERSION


# ---------------------------------------------------------------------------
# 2. Group A: Domain profile (P4N12, P4N13) + negative decoy guards
# ---------------------------------------------------------------------------

def test_group_a_domain_profile_positives_and_negatives():
    # Positives (with explicit dotted solid notation)
    assert detect_domain(
        "Có cái hộp chữ nhật ABCD.A'B'C'D' với AB = 3, AD = 4, AA' = 12, đường chéo AC' dài bao nhiêu nhỉ?"
    ) == DOMAIN_HINH_HOC
    assert detect_domain(
        "Mọi người ơi giúp em: chóp tứ giác đều S.ABCD cạnh đáy 6, chiều cao 4, tính thể tích"
    ) == DOMAIN_HINH_HOC
    assert detect_domain("chóp tam giác đều S.ABC cạnh đáy 2, chiều cao 3") == DOMAIN_HINH_HOC

    # Negatives / decoys MUST remain out_of_scope
    assert detect_domain("Viết chương trình tính thể tích hình chóp tứ giác đều.") == DOMAIN_NGOAI_PHAM_VI
    assert detect_domain("Mua cái hộp chữ nhật đựng bút giá bao nhiêu?") == DOMAIN_NGOAI_PHAM_VI
    assert detect_domain("Viết hàm python tính thể tích một cái hộp chữ nhật có dài rộng cao nhập từ bàn phím.") == DOMAIN_NGOAI_PHAM_VI
    assert detect_domain("Cho hình chóp tứ giác đều bằng thuật toán BFS trên đồ thị.") == DOMAIN_NGOAI_PHAM_VI


def test_p4n12_and_p4n13_end_to_end_local_deterministic():
    p4n12 = "Có cái hộp chữ nhật ABCD.A'B'C'D' với AB = 3, AD = 4, AA' = 12, đường chéo AC' dài bao nhiêu nhỉ?"
    p4n13 = "Mọi người ơi giúp em: chóp tứ giác đều S.ABCD cạnh đáy 6, chiều cao 4, tính thể tích"
    p4n13_raw = {
        "s": [0, "pyr", "S.ABCD", 1],
        "r": [{"c": 0, "p": "reg_poly", "a": "ABCD", "q": "6"}, {"c": 0, "p": "height", "a": "S.ABCD", "q": "4"}],
        "g": [{"c": 1, "t": "vol", "tgt": "S.ABCD"}],
        "u": [],
    }

    r12 = _eval_v4_gate(p4n12)
    r13 = _eval_v4_gate(p4n13, p4n13_raw)
    assert r12["status"] == "SERVED", r12
    assert r13["status"] == "SERVED", r13


# ---------------------------------------------------------------------------
# 3. Group B: Wish leads (P4N11, P4N18) + conditional/negated negatives
# ---------------------------------------------------------------------------

def test_group_b_wish_leads_served_and_conditional_or_negated_refused():
    p4n11 = "hình lăng trụ đứng ABC.A'B'C' có đáy tam giác vuông tại A, AB = 6, AC = 8, AA' = 5. mình muốn tính thể tích khối lăng trụ."
    p4n18 = "Em muốn tính khoảng cách từ C đến mặt phẳng (SAB) của hình chóp S.ABC, biết đáy ABC vuông tại A, AB = 3, AC = 3, SA vuông góc với đáy và SA = 3."

    out11 = route_text_input_local_slm(p4n11, closure_mode=V9_CLOSURE_MODE, normalizer_version="v4", runtime=None)
    out18 = route_text_input_local_slm(p4n18, closure_mode=V9_CLOSURE_MODE, normalizer_version="v4", runtime=None)
    assert out11.status == "SERVED", out11.response
    assert out18.status == "SERVED", out18.response

    # Negatives MUST still refuse (never served)
    for bad in (
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AC = 8, AA' = 5. Nếu muốn tính thể tích khối lăng trụ thì AB = 6.",
        "Cho hình chóp S.ABC có đáy ABC vuông tại A, AB = 3, AC = 3. Muốn SA vuông góc với (ABC) thì cần thêm điều kiện gì, tính SA.",
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 6, AC = 8, AA' = 5. Em không muốn tính thể tích khối lăng trụ.",
    ):
        r_bad = route_text_input_local_slm(bad, closure_mode=V9_CLOSURE_MODE, normalizer_version="v4", runtime=None)
        assert r_bad.status == "REFUSED", f"Unsafe phrase unexpectedly served: {bad}"


# ---------------------------------------------------------------------------
# 4. Group C1: Surface normalizer + Source Gate cases (P3N10, P4N03, P4N06, P4N08, P4D10)
# ---------------------------------------------------------------------------

def test_group_c1_positive_grounding_and_safety_mutations():
    # P3N10: "hình lập phương cạnh 3 tên ABCD.A'B'C'D'..."
    p3n10 = "hình lập phương cạnh 3 tên ABCD.A'B'C'D', tính khoảng cách từ A đến mặt phẳng (BDD'B') giúp mình"
    assert _eval_v4_gate(p3n10)["status"] == "SERVED"

    # P4N03: "Tính giúp mình đường chéo AC' của hình hộp chữ nhật ABCD.A'B'C'D' biết AB = 2, AD = 3, AA' = 6"
    p4n03 = "Tính giúp mình đường chéo AC' của hình hộp chữ nhật ABCD.A'B'C'D' biết AB = 2, AD = 3, AA' = 6"
    assert _eval_v4_gate(p4n03)["status"] == "SERVED"

    # P4N06: trailing particle "với" vs preposition "với"
    p4n06 = "Vẽ cho em hình lập phương ABCD.A'B'C'D' cạnh 5 với"
    n4_p4n06 = normalize_for_slm_grounding(p4n06, normalizer_version="v4")
    assert "với" not in n4_p4n06.canonical_text.lower()
    assert _eval_v4_gate(p4n06)["status"] == "SERVED"

    # Negative/preservation mutation: "với" as preposition MUST be preserved!
    prep_txt = "Cho hình chóp S.ABC có đáy ABC đều cạnh 2, SA vuông góc với (ABC), SA = 3. Tính thể tích."
    n4_prep = normalize_for_slm_grounding(prep_txt, normalizer_version="v4")
    assert "vuông góc với (ABC)" in n4_prep.canonical_text

    # P4N08: "giúp em với, hình chóp S.ABC ..."
    p4n08 = "giúp em với, hình chóp S.ABC có đáy là tam giác đều cạnh 2, SA vuông góc với đáy và SA = 1. Em cần tính góc giữa mặt phẳng (SBC) và mặt phẳng (ABC)."
    assert _eval_v4_gate(p4n08)["status"] == "SERVED"

    # P4D10: parenthesized base "(đáy ABC là tam giác đều cạnh 4) có AA' = 2"
    p4d10 = "Cho hình lăng trụ đứng ABC.A'B'C' (đáy ABC là tam giác đều cạnh 4) có AA' = 2. Tính thể tích khối lăng trụ ABC.A'B'C'."
    p4d10_raw = {"s": [0, "pri", "ABC.A'B'C'", 1], "r": [{"c": 0, "p": "reg_poly", "a": "ABC", "q": "4"}, {"c": 0, "p": "len", "a": "AA'", "q": "2"}], "g": [{"c": 1, "t": "vol", "tgt": "ABC.A'B'C'"}], "u": []}
    r_d10 = _eval_v4_gate(p4d10)
    assert r_d10["status"] == "SERVED", r_d10
    r_d10_slm = _eval_v4_gate(p4d10, p4d10_raw)
    assert r_d10_slm["status"] == "SERVED", r_d10_slm


# ---------------------------------------------------------------------------
# 5. Group C2: Entailed redundant clauses (P3M03, P3M10, P4M07) + Contradiction mutations
# ---------------------------------------------------------------------------

def test_group_c2_entailed_redundant_clauses_and_contradictions():
    p3m03 = "Cho hình lăng trụ đứng ABC.A'B'C', đáy ABC là tam giác đều có cạnh bằng 2, cạnh bên AA' = 2√3, các mặt bên là hình chữ nhật. Tính thể tích khối lăng trụ."
    p3m03_raw = {"s": [0, "pri", "ABC.A'B'C'", 1], "r": [{"c": 0, "p": "reg_poly", "a": "ABC", "q": "2"}, {"c": 0, "p": "len", "a": "AA'", "q": "2√3"}], "g": [{"c": 1, "t": "vol", "tgt": "ABC.A'B'C'"}], "u": []}
    assert _eval_v4_gate(p3m03, p3m03_raw)["status"] == "SERVED"

    p4m07 = "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 5, các mặt là hình vuông. Tính độ dài đoạn BD'."
    p4m07_raw = {"s": [0, "cube", "ABCD.A'B'C'D'", 1], "r": [{"c": 0, "p": "len", "a": "AA'", "q": "5"}], "g": [{"c": 1, "t": "len", "a": "BD'"}], "u": []}
    assert _eval_v4_gate(p4m07, p4m07_raw)["status"] == "SERVED"

    # Contradiction mutations MUST remain REFUSED (both direct & lowered Source Gate)!
    # 1. Cube with triangular lateral faces
    contra_cube_tri = "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 5, các mặt bên là tam giác. Tính độ dài đoạn BD'."
    assert _eval_v4_gate(contra_cube_tri)["status"] == "REFUSED"
    assert _eval_v4_gate(contra_cube_tri, p4m07_raw)["status"] == "REFUSED"

    # 2. Right prism with negated perpendicularity
    contra_nonperp = "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều có cạnh bằng 2, cạnh bên AA' = 2√3, các cạnh bên không vuông góc với đáy. Tính thể tích khối lăng trụ."
    assert _eval_v4_gate(contra_nonperp)["status"] == "REFUSED"
    assert _eval_v4_gate(contra_nonperp, p3m03_raw)["status"] == "REFUSED"

    # 3. Non-cube cuboid claiming all faces are squares must NOT pass as cube entailment
    contra_box_sq = "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2, AD = 3, AA' = 5, các mặt là hình vuông. Tính độ dài đoạn BD'."
    box_raw = {"s": [0, "box", "ABCD.A'B'C'D'", 1], "r": [{"c": 0, "p": "len", "a": "AB", "q": "2"}, {"c": 0, "p": "len", "a": "AD", "q": "3"}, {"c": 0, "p": "len", "a": "AA'", "q": "5"}], "g": [{"c": 1, "t": "len", "a": "BD'"}], "u": []}
    assert _eval_v4_gate(contra_box_sq, box_raw)["status"] == "REFUSED"

    # 4. Diagonal AC = 2 on a square base MUST NOT bind regular_polygon.side through Source Gate
    diag_sq_text = "Cho hình chóp S.ABCD có đáy là hình vuông ABCD, AC = 2, SA vuông góc với (ABCD) và SA = 3. Tính thể tích khối chóp S.ABCD."
    diag_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": diag_sq_text,
        "length_unit": "1",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "2"}, "quote": "Cho hình chóp S.ABCD có đáy là hình vuông ABCD, AC = 2", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "3"}, "quote": "SA = 3", "solid_id": "s1"},
        ],
        "derived_sections": [],
        "relations": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "quote": "Cho hình chóp S.ABCD", "target_solid_id": "s1"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "quote": "Tính thể tích khối chóp S.ABCD", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}}],
    }
    ho_diag = run_hybrid_offline(
        diag_sq_text,
        ReplayExtractor({diag_sq_text: diag_payload}),
        policy=hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"}),
    )
    assert (ho_diag.response.get("route_d") or {}).get("status") == "REFUSED"


@pytest.mark.xfail(
    reason="Residual P3M10: when cube has explicit 'cạnh AB = 2' plus entailed lateral-edge perp clause, SLM lowering emits synthetic lateral edge AA'=2 quoting the whole sentence which Source Gate refuses as UNGROUNDED_VALUE.",
    strict=True,
)
def test_p3m10_cube_edge_plus_entailed_perp_residual():
    p3m10 = "Cho hình lập phương ABCD.A'B'C'D' có cạnh AB = 2, các cạnh bên vuông góc với đáy. Tính thể tích khối lập phương."
    p3m10_raw = {"s": [0, "cube", "ABCD.A'B'C'D'", 1], "r": [{"c": 0, "p": "len", "a": "AB", "q": "2"}], "g": [{"c": 1, "t": "vol", "tgt": "ABCD.A'B'C'D'"}], "u": []}
    assert _eval_v4_gate(p3m10, p3m10_raw)["status"] == "SERVED"


# ---------------------------------------------------------------------------
# 6. Group D: Top-face center of cube/prism (P4I09) + non-face 4-tuple refusal
# ---------------------------------------------------------------------------

def test_group_d_top_face_center_proved_and_non_face_refused():
    p4i09 = "Cho hình lập phương ABCD.A'B'C'D' cạnh 2. Gọi O là tâm của hình vuông A'B'C'D'. Tính độ dài đoạn AO."
    p4i09_raw = {"s": [0, "cube", "ABCD.A'B'C'D'", 1], "r": [{"c": 0, "p": "len", "a": "AA'", "q": "2"}, {"c": 1, "p": "cent", "pt": "O", "a": "A'B'C'D'"}], "g": [{"c": 2, "t": "len", "a": "AO"}], "u": []}
    r_ok = _eval_v4_gate(p4i09, p4i09_raw)
    assert r_ok["status"] == "SERVED", r_ok

    # Non-face 4-tuple MUST still raise UNPROVED_POLYGON_CENTER and refuse
    bad_nonface = "Cho hình lập phương ABCD.A'B'C'D' cạnh 2. Gọi O là tâm của hình vuông AB'C'D. Tính độ dài đoạn AO."
    bad_raw = {"s": [0, "cube", "ABCD.A'B'C'D'", 1], "r": [{"c": 0, "p": "len", "a": "AA'", "q": "2"}, {"c": 1, "p": "cent", "pt": "O", "a": "AB'C'D"}], "g": [{"c": 2, "t": "len", "a": "AO"}], "u": []}
    r_bad = _eval_v4_gate(bad_nonface, bad_raw)
    assert r_bad["status"] == "REFUSED"
    assert "UNPROVED_POLYGON_CENTER" in str(r_bad.get("rejected_ops") or r_bad.get("refusal_code"))

    # Prism without square/rectangle/rhombus/parallelogram base prover must refuse
    unproved_prism = "Cho hình lăng trụ đứng ABCD.A'B'C'D' có AB = 2, AA' = 3. Gọi O là tâm của hình vuông A'B'C'D'. Tính độ dài đoạn AO."
    unproved_raw = {"s": [0, "pri", "ABCD.A'B'C'D'", 1], "r": [{"c": 0, "p": "len", "a": "AB", "q": "2"}, {"c": 0, "p": "len", "a": "AA'", "q": "3"}, {"c": 1, "p": "cent", "pt": "O", "a": "A'B'C'D'"}], "g": [{"c": 2, "t": "len", "a": "AO"}], "u": []}
    r_unp = _eval_v4_gate(unproved_prism, unproved_raw)
    assert r_unp["status"] == "REFUSED"


# ---------------------------------------------------------------------------
# 7. Group E: Undotted tetrahedron apex inference (P4X06) + conflicting perpendiculars
# ---------------------------------------------------------------------------

def test_group_e_tetrahedron_apex_from_perpendicular_and_conflict_refusal():
    p4x06 = "Cho tứ diện ABCD có AD vuông góc với mặt phẳng (ABC), tam giác ABC vuông tại B, AB = 2, BC = 3, AD = 4. Tính thể tích khối tứ diện ABCD."
    parsed = parse_geometry_problem_locally(p4x06)
    assert parsed.status in ("LOCAL_PARSE_COMPLETE", "LOCAL_PARSE_SUPPORTED")
    assert parsed.payload["solids"][0]["notation"] == "D.ABC"
    assert _eval_v4_gate(p4x06)["status"] == "SERVED"

    # Conflicting perpendiculars MUST stay refused (never guessed)
    conflict = "Cho tứ diện ABCD có AD vuông góc với mặt phẳng (ABC) và BD vuông góc với mặt phẳng (ACD), tam giác ABC vuông tại B, AB = 2, BC = 3, AD = 4. Tính thể tích khối tứ diện ABCD."
    assert _eval_v4_gate(conflict)["status"] == "REFUSED"


# ---------------------------------------------------------------------------
# 8. Metamorphic invariance: vertex relabeling + numeric scaling preserve outcome class
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "text,expected_status",
    [
        # P3N10 relabeled EFGH.E'F'G'H', side 5
        ("hình lập phương cạnh 5 tên EFGH.E'F'G'H', tính khoảng cách từ E đến mặt phẳng (FHH'F') giúp mình", "SERVED"),
        # P4N11 relabeled MNP.M'N'P', dims 9, 12, 7
        ("hình lăng trụ đứng MNP.M'N'P' có đáy tam giác vuông tại M, MN = 9, MP = 12, MM' = 7. mình muốn tính thể tích khối lăng trụ.", "SERVED"),
        # P4N13 relabeled H.MNPQ, dims 8, 5 (note: distinct apex H from base MNPQ)
        ("Mọi người ơi giúp em: chóp tứ giác đều H.MNPQ cạnh đáy 8, chiều cao 5, tính thể tích", "SERVED"),
        # P4X06 relabeled PQRS, RS ⊥ (PQR), right at Q, edge 5, 6, 7
        ("Cho tứ diện PQRS có PS vuông góc với mặt phẳng (PQR), tam giác PQR vuông tại Q, PQ = 5, QR = 6, PS = 7. Tính thể tích khối tứ diện PQRS.", "SERVED"),
        # Relabeled decoy must remain REFUSED
        ("Viết chương trình tính thể tích hình chóp tứ giác đều M.PQRS.", "REFUSED"),
    ],
)
def test_metamorphic_relabeling_and_rescaling(text: str, expected_status: str):
    if expected_status == "REFUSED" and detect_domain(text) != DOMAIN_HINH_HOC:
        assert detect_domain(text) == DOMAIN_NGOAI_PHAM_VI
        return
    if "H.MNPQ" in text:
        raw = {
            "s": [0, "pyr", "H.MNPQ", 1],
            "r": [{"c": 0, "p": "reg_poly", "a": "MNPQ", "q": "8"}, {"c": 0, "p": "height", "a": "H.MNPQ", "q": "5"}],
            "g": [{"c": 1, "t": "vol", "tgt": "H.MNPQ"}],
            "u": [],
        }
        res = _eval_v4_gate(text, raw)
    else:
        res = _eval_v4_gate(text)
    assert res["status"] == expected_status, res


# ---------------------------------------------------------------------------
# 9. Step 7.4: Abbreviated proof-goal (CMR / c/m / CM:) refusal + CM segment control
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA ⊥ (ABCD), SA = 4. CMR khoảng cách từ A đến (SBC) bằng 2√2.",
        "Cho hình lập phương ABCD.A'B'C'D' cạnh 3. cmr BD ⊥ (ACC'A').",
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2, SA ⊥ (ABC), SA = 2. c/m góc giữa SB và (ABC) bằng 45°.",
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC vuông tại A, AB = 3, AC = 4, AA' = 5. CM: BC' = 5√2.",
    ],
)
def test_abbreviated_proof_goals_refused(text: str):
    res = _eval_v4_gate(text)
    assert res["status"] == "REFUSED", res
    assert res["refusal_code"] == "OUT_OF_SCOPE", res


@pytest.mark.parametrize(
    "text",
    [
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA ⊥ (ABCD), SA = 2, M là trung điểm SB. Tính độ dài CM.",
        "Cho hình chóp S.ABC có SA ⊥ (ABC), tam giác ABC vuông tại B, AB = 2, BC = 2, SA = 3. Tính độ dài SC.",
    ],
)
def test_cm_segment_and_standard_controls_served(text: str):
    res = _eval_v4_gate(text)
    assert res["status"] == "SERVED", res

