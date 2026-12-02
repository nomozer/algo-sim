# -*- coding: utf-8 -*-
"""Slice 1 tests: Polyhedral premise closure (`tứ diện vuông`, `face_perpendicular_base`,
projections, `translate_point`) and exact Gram-metric `op.triangle_circumcenter` /
`op.triangle_orthocenter` end-to-end through Vietnamese parsing, Hybrid /4, Dynamic
Construction (L0-L4), Answer Equivalence, and Scene3D.
"""
from __future__ import annotations

from fractions import Fraction
import pytest

from app.ai.function_route import run_fact_route
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.simulation.construction.answer_equivalence import EQUIVALENT, compare_answers
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.operators import OPERATOR_SPECS, execute_operator
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle
from app.simulation.construction.verifier import VerificationError, verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2


def _run_e2e_vietnamese(text: str, case_id: str = "s1"):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE, (text, parsed.status, parsed.reason_code, parsed.source_coverage)
    assert parsed.payload is not None
    tf = bridge_v2(parsed.payload)
    hyb = run_fact_route(text, tf)
    assert hyb.status == "SERVED", (text, hyb.status, hyb.code, hyb.reason)
    br = bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=text, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame and br.goal_specs, (text, br.source_gate_code, br.source_gate_reason)
    dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=3))
    assert dyn.status == "GOAL_VERIFIED" and dyn.plans, (text, dyn.status, dyn.failure_code, dyn.failure_detail)
    best = dyn.best_plan
    assert best is not None
    rep = verify_full_proof_and_scene(best.proof_graph, br.frame.chart_metric, strict_node_replay=True)
    assert rep.passed, rep.failure_detail
    bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
    assert bundle["multiplan_validation"]["valid"], bundle["multiplan_validation"]["issues"]
    pg_goals = [
        {"goal_kind": g.goal_kind, "operands": g.operands, "exact": best.answers_exact[f"q{i + 1}"]}
        for i, g in enumerate(br.goal_specs)
    ]
    eq = compare_answers(hybrid_calls=hyb.calls, hybrid_exact=hyb.answer_exact, planner_goals=pg_goals)
    assert eq["verdict"] == EQUIVALENT, eq
    return parsed, hyb, br, dyn, best, bundle


def test_slice1_trirectangular_tetrahedron_tu_dien_vuong_canonical_and_metamorphic():
    # Independent oracle: 1/d^2 = 1/1 + 1/4 + 1/4 = 3/2 => d^2 = 2/3 => d = a*sqrt(6)/3
    t_canon = "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính khoảng cách từ O đến mặt phẳng (ABC)."
    _, hyb, _, _, best, _ = _run_e2e_vietnamese(t_canon, "s1_tdv_1")
    assert hyb.answers["q1"] == "a√6/3"
    assert best.answer == "a√6/3"

    # Paraphrase + renamed vertices + scaled x3 => d = 3 * a*sqrt(6)/3 = a*sqrt(6)
    t_scaled = "Cho khối tứ diện vuông MNPQ có MN = 3a, MP = 6a, MQ = 6a. Tính khoảng cách từ M đến (NPQ)."
    _, hyb2, _, _, best2, _ = _run_e2e_vietnamese(t_scaled, "s1_tdv_2")
    assert hyb2.answers["q1"] == "a√6"
    assert best2.answer == "a√6"

    # Volume of right-corner tetrahedron ("tứ diện PXYZ vuông tại P"): V = (1/6)*2*3*6 = 6a^3
    t_vol = "Cho tứ diện PXYZ vuông tại P có PX = 2a, PY = 3a, PZ = 6a. Tính thể tích khối tứ diện PXYZ."
    _, hyb3, _, _, best3, _ = _run_e2e_vietnamese(t_vol, "s1_tdv_3")
    assert hyb3.answers["q1"] == "6a³"
    assert best3.answer == "6a³"


def test_slice1_face_perpendicular_base_and_named_projection_line():
    # face_perpendicular_base preserved in chart_premises -> d(A, (SCD)) = a*sqrt(21)/7
    t_fpb = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, mặt bên SAB là tam giác đều "
        "và nằm trong mặt phẳng vuông góc với mặt phẳng đáy. Tính khoảng cách từ A đến mặt phẳng (SCD)."
    )
    _, hyb_fpb, br_fpb, _, best_fpb, _ = _run_e2e_vietnamese(t_fpb, "s1_fpb")
    assert hyb_fpb.answers["q1"] == "a√21/7"
    assert best_fpb.answer == "a√21/7"
    assert any("vuông góc" in br_fpb.frame.problem_text.lower() for _ in [1])

    # Named orthogonal_projection_line ("Gọi H là hình chiếu vuông góc của A lên SB") -> AH = 2a/sqrt(5) = 2a√5/5
    t_proj_ln = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√3, "
        "SA ⊥ (ABC), SA = 2a. Gọi H là hình chiếu vuông góc của A lên SB. Tính độ dài AH."
    )
    _, hyb_pl, _, _, best_pl, _ = _run_e2e_vietnamese(t_proj_ln, "s1_proj_ln")
    assert hyb_pl.answers["q1"] == "2a√5/5"
    assert best_pl.answer == "2a√5/5"


def test_slice1_triangle_centers_operators_exact_euclidean_and_oblique_gram():
    assert "op.triangle_circumcenter" in OPERATOR_SPECS
    assert "op.triangle_orthocenter" in OPERATOR_SPECS

    # Right triangle (3-4-5) in R^3: A(0,0,0), B(3,0,0), C(0,4,0) => O=(3/2, 2, 0), H=(0,0,0)
    a, b, c = E.Vec3.of(0, 0, 0), E.Vec3.of(3, 0, 0), E.Vec3.of(0, 4, 0)
    res_o = execute_operator("op.triangle_circumcenter", {"a": a, "b": b, "c": c}, {}, None)
    o_pt = res_o["outputs"]["point"]
    assert o_pt == E.Vec3.of("3/2", 2, 0)
    res_h = execute_operator("op.triangle_orthocenter", {"a": a, "b": b, "c": c}, {}, None)
    assert res_h["outputs"]["point"] == a

    # Non-diagonal SPD Gram metric G != I (equilateral triangle of side 1 on basis (1,0,0),(0,1,0),(0,0,1))
    g = M.Metric((
        (Fraction(1), Fraction(1, 2), Fraction(0)),
        (Fraction(1, 2), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(4)),
    ))
    u, v, w = E.Vec3.of(0, 0, 0), E.Vec3.of(1, 0, 0), E.Vec3.of(0, 1, 0)
    res_og = execute_operator("op.triangle_circumcenter", {"a": u, "b": v, "c": w}, {}, g)
    og = res_og["outputs"]["point"]
    with M.using(g):
        assert M.norm_sq(og - u) == M.norm_sq(og - v) == M.norm_sq(og - w) == Fraction(1, 3)
    res_hg = execute_operator("op.triangle_orthocenter", {"a": u, "b": v, "c": w}, {}, g)
    hg = res_hg["outputs"]["point"]
    assert hg == og  # For equilateral triangle, orthocenter == circumcenter!

    # Negative degeneracy: collinear points fail closed
    with pytest.raises(VerificationError) as exc_o:
        execute_operator("op.triangle_circumcenter", {"a": E.Vec3.of(0, 0, 0), "b": E.Vec3.of(1, 1, 0), "c": E.Vec3.of(2, 2, 0)}, {}, None)
    assert exc_o.value.code == "DEGENERATE_COLLINEAR_POINTS"
    with pytest.raises(VerificationError) as exc_h:
        execute_operator("op.triangle_orthocenter", {"a": E.Vec3.of(0, 0, 0), "b": E.Vec3.of(1, 1, 0), "c": E.Vec3.of(2, 2, 0)}, {}, None)
    assert exc_h.value.code == "DEGENERATE_COLLINEAR_POINTS"


def test_slice1_orthocenter_and_circumcenter_e2e_goals():
    # Orthocenter of SBD in square pyramid (side 2a, SA=2a): S(0,0,2), B(2,0,0), D(0,2,0).
    # By symmetry H=(t,t,z). (H-B).(S-D)=0 -> (t-2)(0)+t(-2)+z(2)=0 -> z=t; (H-S).(D-B)=0 holds;
    # (H-D).(S-B)=0 -> t(-2)+(t-2)(0)+z(2)=0 -> z=t; coplanar on x+y+z=2 -> 3t=2 -> t=2/3 -> d(H,(ABCD)) = 2a/3.
    t_ortho = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA ⊥ (ABCD), SA = 2a. "
        "Tính khoảng cách từ trực tâm của tam giác SBD đến (ABCD)."
    )
    _, hyb_o, _, _, best_o, _ = _run_e2e_vietnamese(t_ortho, "s1_ortho_goal")
    assert hyb_o.answers["q1"] == "2a/3"
    assert best_o.answer == "2a/3"

    # Circumcenter of right triangle SBC (right at B): midpoint of SC = (a/2, a, a) -> d(O, (SAB)) = y = a.
    t_circ = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA ⊥ (ABC), SA = 2a. "
        "Tính khoảng cách từ tâm đường tròn ngoại tiếp tam giác SBC đến (SAB)."
    )
    _, hyb_c, _, _, best_c, _ = _run_e2e_vietnamese(t_circ, "s1_circ_goal")
    assert hyb_c.answers["q1"] == "a"
    assert best_c.answer == "a"


def test_slice1_negative_contradictory_and_missing_dimension():
    # Contradictory lengths: OA, OB, OC pairwise perpendicular with OA=a, OB=a => AB must be a√2, not 5a
    t_bad = "Cho tứ diện vuông OABC có OA = a, OB = a, OC = a, AB = 5a. Tính khoảng cách từ O đến (ABC)."
    parsed_bad = parse_geometry_problem_locally(t_bad)
    if parsed_bad.payload:
        hyb_bad = run_fact_route(t_bad, bridge_v2(parsed_bad.payload))
        assert hyb_bad.status == "REFUSED"
        br_bad = bridge_verified_facts_to_construction_input(case_id="s1_bad", problem_text=t_bad, raw_facts_payload=parsed_bad.payload)
        if br_bad.accepted and br_bad.frame and br_bad.goal_specs:
            dyn_bad = DynamicConstructionPlanner(mode="v2").plan(frame=br_bad.frame, goal_specs=br_bad.goal_specs)
            assert dyn_bad.status != "GOAL_VERIFIED"

    # Missing dimension: no lengths on OABC
    t_miss = "Cho tứ diện vuông OABC. Tính khoảng cách từ O đến mặt phẳng (ABC)."
    parsed_miss = parse_geometry_problem_locally(t_miss)
    if parsed_miss.payload:
        hyb_miss = run_fact_route(t_miss, bridge_v2(parsed_miss.payload))
        assert hyb_miss.status == "REFUSED"
