# -*- coding: utf-8 -*-
"""Slice 4 red-first tests: End-to-end circumscribed sphere dynamic construction, direct Vietnamese NLU & Scene3D."""
from __future__ import annotations

import os
import sys
from fractions import Fraction
from pathlib import Path

os.environ.setdefault("ALLOW_LIVE_AI", "0")

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.function_route import run_fact_route
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.simulation.construction.answer_equivalence import EQUIVALENT, compare_answers
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.operators import (
    OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    VerificationError,
    execute_operator,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2


def _solve_e2e_dynamic(problem: str, case_id: str, max_plans: int = 3):
    parsed = parse_geometry_problem_locally(problem)
    assert parsed.status == LOCAL_PARSE_COMPLETE, (problem, parsed.status, parsed.reason_code, parsed.source_coverage)
    assert parsed.payload is not None
    tf = bridge_v2(parsed.payload)
    hyb = run_fact_route(problem, tf)
    assert hyb.status == "SERVED", (problem, hyb.status, hyb.code, hyb.reason)
    br = bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=problem, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame and br.goal_specs, (problem, br.source_gate_code, br.source_gate_reason)
    dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=max_plans))
    assert dyn.status == "GOAL_VERIFIED" and dyn.plans, (problem, dyn.status, dyn.failure_code, dyn.failure_detail)
    bp = dyn.best_plan
    assert bp is not None
    rep = verify_full_proof_and_scene(bp.proof_graph, br.frame.chart_metric, strict_node_replay=True)
    assert rep.passed, rep.failure_detail
    bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
    assert bundle["multiplan_validation"]["valid"], bundle["multiplan_validation"]["issues"]
    pg_goals = [
        {
            "goal_kind": gs.goal_kind,
            "operands": gs.operands,
            "exact": bp.answers_exact[f"q{idx + 1}"],
        }
        for idx, gs in enumerate(br.goal_specs)
    ]
    equiv = compare_answers(
        hybrid_calls=hyb.calls,
        hybrid_exact=dict(hyb.answer_exact or {}),
        planner_goals=pg_goals,
    )
    return hyb, br, dyn, bp, equiv, bundle


def test_slice4_operator_and_goal_contracts():
    assert "op.line_perp_plane_through_point" in OPERATOR_SPECS
    assert "op.circumscribed_sphere_polyhedron" in OPERATOR_SPECS
    for gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
        assert gk in SUPPORTED_GOAL_KINDS
    comp = verify_operator_contract_compliance()
    assert comp["compliant"], comp


def test_slice4_circumscribed_sphere_operators_exact_oblique_scaling_and_negative():
    # Trirectangular tetrahedron O(0,0,0), A(2,0,0), B(0,4,0), C(0,0,4) -> center (1,2,2), R=3
    o, a, b, c = E.Vec3(0, 0, 0), E.Vec3(2, 0, 0), E.Vec3(0, 4, 0), E.Vec3(0, 0, 4)
    poly = S.Polyhedron((o, a, b, c), ((0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)))
    base_pl = E.Plane3.through(o, a, b)
    ctr_res = execute_operator("op.triangle_circumcenter", {"a": o, "b": a, "c": b}, {}, chart_metric=None)
    ctr_base = ctr_res["outputs"]["point"]
    axis_res = execute_operator("op.line_perp_plane_through_point", {"point": ctr_base, "plane": base_pl}, {}, chart_metric=None)
    sph_res = execute_operator(
        "op.circumscribed_sphere_polyhedron",
        {"solid": poly, "axis": axis_res["outputs"]["line"], "edge_a": o, "edge_b": c},
        {},
        chart_metric=None,
    )
    sw = sph_res["outputs"]["sphere"]
    assert sw.center == E.Vec3(1, 2, 2)
    assert sw.radius_sq == Fraction(9)

    # Metamorphic scale x2 -> R_sq x4
    poly2 = S.Polyhedron((o.scale(2), a.scale(2), b.scale(2), c.scale(2)), poly.faces)
    ctr2 = execute_operator("op.triangle_circumcenter", {"a": o.scale(2), "b": a.scale(2), "c": b.scale(2)}, {}, chart_metric=None)["outputs"]["point"]
    axis2 = execute_operator("op.line_perp_plane_through_point", {"point": ctr2, "plane": base_pl}, {}, chart_metric=None)["outputs"]["line"]
    sw2 = execute_operator("op.circumscribed_sphere_polyhedron", {"solid": poly2, "axis": axis2, "edge_a": o.scale(2), "edge_b": c.scale(2)}, {}, chart_metric=None)["outputs"]["sphere"]
    assert sw2.radius_sq == Fraction(36)

    # Oblique SPD Gram metric G != I
    g_obl = M.Metric((
        (Fraction(1), Fraction(1, 2), Fraction(0)),
        (Fraction(1, 2), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(2)),
    ))
    ctr_ob = execute_operator("op.triangle_circumcenter", {"a": o, "b": a, "c": b}, {}, chart_metric=g_obl)["outputs"]["point"]
    ax_ob = execute_operator("op.line_perp_plane_through_point", {"point": ctr_ob, "plane": base_pl}, {}, chart_metric=g_obl)["outputs"]["line"]
    sw_ob = execute_operator("op.circumscribed_sphere_polyhedron", {"solid": poly, "axis": ax_ob, "edge_a": o, "edge_b": c}, {}, chart_metric=g_obl)["outputs"]["sphere"]
    with M.using(g_obl):
        for v in poly.vertices:
            assert MS.distance_sq(sw_ob.center, v) == sw_ob.radius_sq

    # Negative: non-cyclic rhombus base (A(0,0,0), B(2,0,0), C(3,2,0), D(1,2,0)) cannot be circumscribed
    ra, rb, rc, rd = E.Vec3(0, 0, 0), E.Vec3(2, 0, 0), E.Vec3(3, 2, 0), E.Vec3(1, 2, 0)
    rs = E.Vec3(0, 0, 2)
    non_cyclic_poly = S.Polyhedron((ra, rb, rc, rd, rs), ((0, 1, 2, 3), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)))
    r_ctr = execute_operator("op.triangle_circumcenter", {"a": ra, "b": rb, "c": rc}, {}, chart_metric=None)["outputs"]["point"]
    r_ax = execute_operator("op.line_perp_plane_through_point", {"point": r_ctr, "plane": E.Plane3.through(ra, rb, rc)}, {}, chart_metric=None)["outputs"]["line"]
    try:
        execute_operator("op.circumscribed_sphere_polyhedron", {"solid": non_cyclic_poly, "axis": r_ax, "edge_a": ra, "edge_b": rs}, {}, chart_metric=None)
    except VerificationError as exc:
        assert exc.code == "NO_CIRCUMSCRIBED_SPHERE"
    else:
        raise AssertionError("Expected NO_CIRCUMSCRIBED_SPHERE for non-cyclic base pyramid")


def test_slice4_direct_vietnamese_circumscribed_sphere_pyramids_e2e():
    # Square pyramid S.ABCD: AB = 2a, SA ⊥ đáy, SA = 2a -> R = a√3, S = 12πa², V = 4πa³√3
    p_sq = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. "
        "Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    hyb1, _, _, bp1, eq1, bundle1 = _solve_e2e_dynamic(p_sq, "s4_sq_r", max_plans=3)
    assert hyb1.answers["q1"] == "a√3"
    assert bp1.answer == "a√3"
    assert eq1["verdict"] == EQUIVALENT, eq1
    sc1 = bundle1["plans"][0]["scene3d"]
    assert any(o.get("type") == "curved_solid" and o.get("curved_kind") == "ball" for o in sc1["objects"])

    # Right triangle pyramid S.ABC: AB = 2a, AC = 2a, right at A, SA ⊥ đáy, SA = 2a -> R = a√3
    p_rt = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 2a, AC = 2a, "
        "SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."
    )
    hyb2, _, _, bp2, eq2, bundle2 = _solve_e2e_dynamic(p_rt, "s4_rt_r", max_plans=3)
    assert hyb2.answers["q1"] == "a√3"
    assert bp2.answer == "a√3"
    assert eq2["verdict"] == EQUIVALENT, eq2
    assert any(o.get("type") == "curved_solid" and o.get("curved_kind") == "ball" for o in bundle2["plans"][0]["scene3d"]["objects"])


def test_slice4_trirectangular_area_volume_and_prism_multiplan_e2e():
    # (1) Euclidean-chart E2E Hybrid + Dynamic Construction surface area & volume on square pyramid: S=12πa², V=4πa³√3
    p_area_eu = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. "
        "Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    hyb_a, _, _, bp_a, eq_a, _ = _solve_e2e_dynamic(p_area_eu, "s4_sq_s", max_plans=2)
    assert hyb_a.answers["q1"] == "12πa²"
    assert bp_a.answer == "12πa²"
    assert eq_a["verdict"] == EQUIVALENT, eq_a

    p_vol_eu = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. "
        "Tính thể tích khối cầu ngoại tiếp hình chóp S.ABCD."
    )
    hyb_v, _, _, bp_v, eq_v, _ = _solve_e2e_dynamic(p_vol_eu, "s4_sq_v", max_plans=2)
    assert hyb_v.answers["q1"] == "4πa³√3"
    assert bp_v.answer == "4πa³√3"
    assert eq_v["verdict"] == EQUIVALENT, eq_v

    # (2) Right triangular prism ABC.A'B'C': AB=3a, AC=4a, right at A, AA'=12a -> R = 13a/2, multi-plan >= 2
    p_prism = (
        "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, "
        "AB = 3a, AC = 4a, AA' = 12a. Tính bán kính mặt cầu ngoại tiếp hình lăng trụ ABC.A'B'C'."
    )
    hyb_p, _, dyn_p, bp_p, eq_p, _ = _solve_e2e_dynamic(p_prism, "s4_prism_r", max_plans=3)
    assert hyb_p.answers["q1"] == "13a/2"
    assert bp_p.answer == "13a/2"
    assert eq_p["verdict"] == EQUIVALENT, eq_p
    assert len(dyn_p.plans) >= 2

    # (3) Non-Euclidean Gram metric E2E via Dynamic Construction on trirectangular tetrahedron OABC (OA=a, OB=2a, OC=2a -> R=3a/2, S=9πa², V=9πa³/2)
    for text, cid, expected in (
        ("Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.", "s4_tdv_s", "9πa²"),
        ("Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính thể tích khối cầu ngoại tiếp tứ diện vuông OABC.", "s4_tdv_v", "9πa³/2"),
    ):
        parsed = parse_geometry_problem_locally(text)
        assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
        assert br.accepted and br.frame and br.goal_specs
        dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=2))
        assert dyn.status == "GOAL_VERIFIED" and dyn.best_plan is not None
        assert dyn.best_plan.answer == expected
        rep = verify_full_proof_and_scene(dyn.best_plan.proof_graph, br.frame.chart_metric, strict_node_replay=True)
        assert rep.passed, rep.failure_detail
        bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
        assert bundle["multiplan_validation"]["valid"], bundle["multiplan_validation"]["issues"]


def test_slice4_negative_non_cyclic_rhombus_base_fails_closed():
    p_neg = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh a, góc BAD = 60°, "
        "SA vuông góc với đáy và SA = a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    parsed = parse_geometry_problem_locally(p_neg)
    if parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None:
        br = bridge_verified_facts_to_construction_input(case_id="s4_neg_rhombus", problem_text=p_neg, raw_facts_payload=parsed.payload)
        if br.accepted and br.frame is not None:
            dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=2))
            assert dyn.status != "GOAL_VERIFIED", "Non-cyclic rhombus base pyramid must fail closed"
