# -*- coding: utf-8 -*-
"""Adversarial Source Provenance Alignment (`Phase K3`) and H1/H2/H3 mathematical boundary tests (`Phase I1-I4, K5`)."""
from __future__ import annotations

from fractions import Fraction
import pytest

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.objects import CurvedSectionWitness, CurvedSolidWitness, SphereWitness
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import OPTIMIZED_S2_SEARCH_FLAGS
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d
from app.simulation.construction.state import InitialGeometryFrame, build_initial_frame
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S


_BASE_RECT_PYR = (
    "Cho hình chóp M.PQRS có đáy PQRS là hình chữ nhật với PQ = 6a, PS = 8a. "
    "Hình chiếu vuông góc của M lên (PQRS) trùng với giao điểm O của hai đường chéo PR và QS và MO = 9a. "
    "Tính thể tích khối chóp M.PQRS."
)
_BASE_TRI_PYR = (
    "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại F, EF = 2a, FG = 2a√3. "
    "Hình chiếu vuông góc của K lên mặt phẳng (EFG) là trung điểm H của EG và KH = 2a√3. "
    "Tính góc giữa đường thẳng KF và mặt phẳng (EFG)."
)


@pytest.mark.parametrize(
    ("raw_text", "tampered_canonical"),
    [
        # 1. Edge numeric mutation
        (_BASE_RECT_PYR, _BASE_RECT_PYR.replace("MO = 9a", "MO = 10a")),
        # 2. Value swap between two named edges (PQ <-> PS)
        (_BASE_RECT_PYR, _BASE_RECT_PYR.replace("PQ = 6a, PS = 8a", "PQ = 8a, PS = 6a")),
        # 3. Unit mutation (a -> cm)
        (_BASE_RECT_PYR, _BASE_RECT_PYR.replace("PQ = 6a", "PQ = 6cm")),
        # 4. Radical numeric mutation (2a√3 -> 2a√2)
        (_BASE_TRI_PYR, _BASE_TRI_PYR.replace("FG = 2a√3", "FG = 2a√2")),
        # 5. Degree angle mutation
        (
            "Cho hình chóp S.ABC có đáy ABC đều cạnh 2a, SA vuông góc đáy, góc giữa SB và đáy bằng 60°. Tính thể tích S.ABC.",
            "Cho hình chóp S.ABC có đáy ABC đều cạnh 2a, SA vuông góc đáy, góc giữa SB và đáy bằng 30°. Tính thể tích S.ABC.",
        ),
        # 6. Negation deletion
        (
            "Cho hình chóp S.ABCD có SA không vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD.",
            "Cho hình chóp S.ABCD có SA vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD.",
        ),
        # 7. Negation injection
        (
            "Cho hình chóp S.ABCD có SA vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD.",
            "Cho hình chóp S.ABCD có SA không vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD.",
        ),
        # 8. Conditional deletion
        (
            "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a. Nếu SA vuông góc (ABCD) thì tính thể tích S.ABCD.",
            "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a. SA vuông góc (ABCD). Tính thể tích S.ABCD.",
        ),
        # 9. Conditional 'Giả sử' alteration
        (
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a. Giả sử SA = 3a và SA vuông góc đáy. Tính thể tích S.ABC.",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a. Biết SA = 3a và SA vuông góc đáy. Tính thể tích S.ABC.",
        ),
        # 10. Yes/No question coerced into assertion
        (
            "Cho hình chóp S.ABCD có đáy vuông cạnh 2a, SA = 2a. Có phải SA vuông góc với (ABCD) không?",
            "Cho hình chóp S.ABCD có đáy vuông cạnh 2a, SA = 2a, SA vuông góc với (ABCD). Tính thể tích S.ABCD.",
        ),
        # 11. Proof goal coerced into numeric computation
        (
            "Cho hình chóp S.ABCD có SA vuông góc (ABCD), đáy ABCD là hình vuông cạnh 2a. Chứng minh BD vuông góc (SAC).",
            "Cho hình chóp S.ABCD có SA vuông góc (ABCD), đáy ABCD là hình vuông cạnh 2a. Tính thể tích S.ABCD.",
        ),
        # 12. Solid vertex label mutation
        (_BASE_RECT_PYR, _BASE_RECT_PYR.replace("PQRS", "PQRT")),
        # 13. Extraneous undeclared derived point letter without justification
        (_BASE_RECT_PYR, _BASE_RECT_PYR.replace("M.PQRS", "M.PQRS") + " Điểm Z nằm ngoài mặt phẳng."),
        # 14. Goal edge operand swap (KF -> KE)
        (_BASE_TRI_PYR, _BASE_TRI_PYR.replace("góc giữa đường thẳng KF", "góc giữa đường thẳng KE")),
        # 15. Goal semantic family swap (khoảng cách -> thể tích, nội tiếp -> ngoại tiếp)
        (
            "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a. Hãy tìm bán kính mặt cầu nội tiếp hình chóp S.ABCD.",
            "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        ),
    ],
)
def test_adversarial_canonical_provenance_rejected(raw_text: str, tampered_canonical: str) -> None:
    dummy_payload = {
        "schema": "typed-facts/2",
        "facts": [{"kind": "solid", "role": "premise", "solid_type": "pyramid", "vertices": ["S", "A", "B", "C", "D"]}],
    }
    for prov_meta in ({"safety_verified": True, "normalizer_version": "v4"}, None):
        out = bridge_verified_facts_to_construction_input(
            case_id="adv_prov",
            problem_text=raw_text,
            raw_facts_payload=dummy_payload,
            verified_canonical_source=tampered_canonical,
            provenance_meta=prov_meta,
        )
        assert not out.accepted
        assert out.source_gate_status == "REFUSED"
        assert out.source_gate_code == "UNSAFE_CANONICAL_PROVENANCE"


def test_benign_v4_normalizations_still_accepted() -> None:
    for txt in (_BASE_RECT_PYR, _BASE_TRI_PYR):
        norm = normalize_for_slm_grounding(txt, normalizer_version="v4")
        pt = norm.canonical_text if norm.changed and not norm.typo_detected else txt
        pr = parse_geometry_problem_locally(pt)
        assert pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None
        out = bridge_verified_facts_to_construction_input(
            case_id="benign_norm",
            problem_text=txt,
            raw_facts_payload=pr.payload,
            verified_canonical_source=pt if pt != txt else None,
            provenance_meta={"safety_verified": True, "normalizer_version": "v4"},
        )
        assert out.accepted, f"{out.source_gate_code}: {out.source_gate_reason}"


def test_h2_irrational_chord_non_visual_carries_exact_radical_witness() -> None:
    pl = DynamicConstructionPlanner(mode="v2")
    b = SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS)
    cyl = CurvedSolidWitness("cone", E.Point3.of(0, 0, 0), E.Point3.of(0, 0, 4), Fraction(9))
    pts = {"P": E.Point3.of(1, 0, 0), "Q": E.Point3.of(1, 2, 0), "S": E.Point3.of(0, 0, 4)}
    g_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    fr = InitialGeometryFrame(
        case_id="H2_CONE_APEX_IRR_CHORD",
        problem_text="Thiết diện qua đỉnh hình nón cắt đáy theo dây cung không chính phương",
        length_unit="a",
        chart_metric=g_id,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={},
        segments={},
        planes={"pl_cut": E.Plane3.through(pts["S"], pts["P"], pts["Q"])},
        polyhedron=None,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
        curved_solids={"cs_0": cyl},
    )
    res = pl.plan(frame=fr, goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
    # Analytical check: plane passes through S=(0,0,4) and line x=1 in base z=0 -> d=1, r^2=9, h^2=16
    # chord_half = sqrt(9-1) = 2*sqrt(2) (irrational in Q), triangle altitude = sqrt(16+1) = sqrt(17), area = 2*sqrt(34)
    assert res.best_plan.answer == "2a²√34"
    sc = compile_proof_graph_to_scene3d(fr, res.best_plan.proof_graph, res.best_plan.presentation_graph)
    assert verify_full_proof_and_scene(res.best_plan.proof_graph, fr.chart_metric, scene3d=sc, strict_node_replay=True).passed
    csec_objs = [o for o in sc["objects"] if o.get("solid_kind") == "cone"]
    assert len(csec_objs) == 1
    assert csec_objs[0]["render"] == "non_visual"
    assert csec_objs[0]["vertices"] == []
    assert csec_objs[0]["exact_radical_witness"]["algebraic_field"].startswith("Q(sqrt(")


def test_h3_3V_over_S_insufficient_counterexamples_refused() -> None:
    pl = DynamicConstructionPlanner(mode="v2")
    b = SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS)
    g_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    g_strs = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    # 1. Rectangular box 2a x 2a x 4a has well-defined 3V/S > 0, yet NO insphere touches all 6 faces!
    pts_box = {
        "A": E.Point3.of(0, 0, 0), "B": E.Point3.of(2, 0, 0), "C": E.Point3.of(2, 2, 0), "D": E.Point3.of(0, 2, 0),
        "A'": E.Point3.of(0, 0, 4), "B'": E.Point3.of(2, 0, 4), "C'": E.Point3.of(2, 2, 4), "D'": E.Point3.of(0, 2, 4),
    }
    poly_box = S.Polyhedron(
        (pts_box["A"], pts_box["B"], pts_box["C"], pts_box["D"], pts_box["A'"], pts_box["B'"], pts_box["C'"], pts_box["D'"]),
        ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)),
    )
    fr_box = InitialGeometryFrame(
        case_id="H3_BOX_COUNTEREXAMPLE",
        problem_text="Cho hình hộp chữ nhật 2a x 2a x 4a",
        length_unit="a",
        chart_metric=g_id,
        chart_metric_strs=g_strs,
        points=pts_box,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_box,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    res_box = pl.plan(frame=fr_box, goal_specs=(GoalSpec("inscribed_sphere_radius", {"solid": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"]}, "a"),), budget=b)
    assert res_box.status == "CONTRADICTORY_CONSTRAINTS" and res_box.failure_code == "NO_INSCRIBED_SPHERE"

    # 2. Asymmetric non-regular pyramid S=(1,0,4) over [-2,2]^2 also has positive 3V/S yet unequal slant face distances => NO_INSCRIBED_SPHERE
    pts_asym = {
        "S": E.Point3.of(1, 0, 4),
        "A": E.Point3.of(-2, -2, 0),
        "B": E.Point3.of(2, -2, 0),
        "C": E.Point3.of(2, 2, 0),
        "D": E.Point3.of(-2, 2, 0),
    }
    poly_asym = S.Polyhedron(
        (pts_asym["S"], pts_asym["A"], pts_asym["B"], pts_asym["C"], pts_asym["D"]),
        ((1, 4, 3, 2), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)),
    )
    fr_asym = InitialGeometryFrame(
        case_id="H3_ASYM_PYR_COUNTEREXAMPLE",
        problem_text="Chóp lệch không có mặt cầu nội tiếp",
        length_unit="a",
        chart_metric=g_id,
        chart_metric_strs=g_strs,
        points=pts_asym,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_asym,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    res_asym = pl.plan(frame=fr_asym, goal_specs=(GoalSpec("inscribed_sphere_radius", {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "a"),), budget=b)
    assert res_asym.status != "GOAL_VERIFIED"
    assert res_asym.failure_code in ("NO_INSCRIBED_SPHERE", "EXACT_DOMAIN_EXCEEDED")
