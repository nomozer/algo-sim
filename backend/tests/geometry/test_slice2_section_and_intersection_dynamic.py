# -*- coding: utf-8 -*-
"""Slice 2 red-first tests: Dynamic cross-sections, plane_through_point_parallel_two_lines, and plane-intersection goals."""
from __future__ import annotations

import os
import sys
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
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2


def _solve_e2e_dynamic(problem: str, case_id: str):
    parsed = parse_geometry_problem_locally(problem)
    assert parsed.status == LOCAL_PARSE_COMPLETE, (problem, parsed.status, parsed.reason_code, parsed.source_coverage)
    assert parsed.payload is not None
    tf = bridge_v2(parsed.payload)
    hyb = run_fact_route(problem, tf)
    assert hyb.status == "SERVED", (problem, hyb.status, hyb.code, hyb.reason)
    br = bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=problem, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame and br.goal_specs, (problem, br.source_gate_code, br.source_gate_reason)
    dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=3))
    assert dyn.status == "GOAL_VERIFIED" and dyn.plans, (problem, dyn.status, dyn.failure_code, dyn.failure_detail)
    bp = dyn.best_plan
    assert bp is not None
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
    scene3d = compile_proof_graph_to_scene3d(br.frame, bp.proof_graph, bp.presentation_graph)
    l4_rep = verify_full_proof_and_scene(bp.proof_graph, br.frame.chart_metric, scene3d=scene3d, strict_node_replay=True)
    return hyb, br, dyn, bp, equiv, scene3d, l4_rep


def test_slice2_operator_and_goal_contracts():
    assert "op.plane_through_point_parallel_two_lines" in OPERATOR_SPECS
    assert "construct_section" in SUPPORTED_GOAL_KINDS
    assert "construct_intersection_line" in SUPPORTED_GOAL_KINDS
    comp = verify_operator_contract_compliance()
    assert comp["compliant"], comp


def test_slice2_plane_through_point_parallel_two_lines_exact_and_negative():
    p = E.Vec3(1, 0, 1)
    l1 = E.Line3.through(E.Vec3(0, 0, 0), E.Vec3(1, 0, 0))
    l2 = E.Line3.through(E.Vec3(0, 0, 0), E.Vec3(0, 1, 0))
    out = execute_operator(
        "op.plane_through_point_parallel_two_lines",
        {"point": p, "line1": l1, "line2": l2},
        {},
        chart_metric=None,
    )
    pl = out["outputs"]["plane"]
    assert pl.signed_eval(p) == 0
    assert pl.normal.dot(l1.direction) == 0
    assert pl.normal.dot(l2.direction) == 0

    l2_par = E.Line3.through(E.Vec3(0, 2, 0), E.Vec3(2, 2, 0))
    try:
        execute_operator(
            "op.plane_through_point_parallel_two_lines",
            {"point": p, "line1": l1, "line2": l2_par},
            {},
            chart_metric=None,
        )
    except VerificationError as exc:
        assert exc.code == "NON_UNIQUE_AUXILIARY"
    else:
        raise AssertionError("Expected NON_UNIQUE_AUXILIARY for parallel line directions")


def test_slice2_construct_intersection_line_trapezoid_pyramid_e2e():
    problem = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, CD = a, AD = a, "
        "SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAB) và (SCD)."
    )
    hyb, _, _, bp, equiv, scene3d, l4_rep = _solve_e2e_dynamic(problem, "s2_inter_sab_scd")
    assert hyb.status == "SERVED"
    assert l4_rep.passed, l4_rep.failure_detail
    assert equiv["verdict"] == EQUIVALENT, equiv
    assert any(o.get("type") == "line3" for o in scene3d["objects"])
    assert any(node.producing_operation_id == "op.intersect_planes" for node in bp.proof_graph.nodes)


def test_slice2_section_parallel_two_lines_and_perpendicular_e2e():
    problem1 = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với đáy và SA = 2a. "
        "Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. "
        "Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."
    )
    hyb1, _, _, bp1, equiv1, scene1, l4_1 = _solve_e2e_dynamic(problem1, "s2_sec_par2")
    assert hyb1.status == "SERVED"
    assert l4_1.passed, l4_1.failure_detail
    assert equiv1["verdict"] == EQUIVALENT, equiv1
    assert any(o.get("type") == "section" for o in scene1["objects"])
    assert any(n.producing_operation_id == "op.plane_through_point_parallel_two_lines" for n in bp1.proof_graph.nodes)

    problem2 = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với đáy và SA = 2a. "
        "Gọi M là trung điểm của AB. Dựng thiết diện của hình chóp cắt bởi mặt phẳng đi qua M và vuông góc với AB."
    )
    hyb2, _, _, bp2, equiv2, scene2, l4_2 = _solve_e2e_dynamic(problem2, "s2_sec_perp")
    assert hyb2.status == "SERVED"
    assert l4_2.passed, l4_2.failure_detail
    assert equiv2["verdict"] == EQUIVALENT, equiv2
    assert any(o.get("type") == "section" for o in scene2["objects"])
    assert any(n.producing_operation_id == "op.plane_through_point_perp_line" for n in bp2.proof_graph.nodes)


def test_slice2_negative_non_cutting_and_parallel_planes_fail_closed():
    problem_par = (
        "Cho hình lập phương ABCD.A'B'C'D' cạnh a. "
        "Tìm giao tuyến của (ABC) và (A'B'C')."
    )
    parsed = parse_geometry_problem_locally(problem_par)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
    br = bridge_verified_facts_to_construction_input(
        case_id="s2_neg_par",
        problem_text=problem_par,
        raw_facts_payload=parsed.payload,
    )
    if br.accepted and br.frame is not None:
        planner = DynamicConstructionPlanner(mode="v2")
        plan_res = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=1))
        assert plan_res.status != "GOAL_VERIFIED", "Parallel planes must never produce a solved intersection line"
