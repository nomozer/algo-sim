# -*- coding: utf-8 -*-
"""Slice 3 red-first tests: Parallel-plane distance (multi-plan), op.project_line_to_plane, and bracketed dihedral goal."""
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


def test_slice3_operator_and_goal_contracts():
    assert "op.project_line_to_plane" in OPERATOR_SPECS
    assert "distance_planes" in SUPPORTED_GOAL_KINDS
    comp = verify_operator_contract_compliance()
    assert comp["compliant"], comp


def test_slice3_project_line_to_plane_orthogonal_oblique_and_negative():
    pl = E.Plane3(E.Vec3(0, 0, 0), E.Vec3(0, 0, 1))
    ln = E.Line3.through(E.Vec3(1, 2, 3), E.Vec3(4, 2, 6))
    out = execute_operator("op.project_line_to_plane", {"line": ln, "plane": pl}, {}, chart_metric=None)
    proj = out["outputs"]["line"]
    assert pl.signed_eval(proj.point) == 0
    assert pl.signed_eval(proj.point + proj.direction) == 0
    assert MS.distance_sq_point_line(E.Vec3(1, 2, 0), proj) == 0
    assert MS.distance_sq_point_line(E.Vec3(4, 2, 0), proj) == 0

    # Oblique Gram metric test
    oblique = M.Metric((
        (Fraction(1), Fraction(1, 2), Fraction(0)),
        (Fraction(1, 2), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(2)),
    ))
    out_ob = execute_operator("op.project_line_to_plane", {"line": ln, "plane": pl}, {}, chart_metric=oblique)
    proj_ob = out_ob["outputs"]["line"]
    assert pl.signed_eval(proj_ob.point) == 0
    assert pl.signed_eval(proj_ob.point + proj_ob.direction) == 0

    # Perpendicular line to plane collapses to a point -> must raise DEGENERATE_PERPENDICULAR_LINE_PROJECTION
    perp_ln = E.Line3.through(E.Vec3(1, 1, 0), E.Vec3(1, 1, 3))
    try:
        execute_operator("op.project_line_to_plane", {"line": perp_ln, "plane": pl}, {}, chart_metric=None)
    except VerificationError as exc:
        assert exc.code == "DEGENERATE_PERPENDICULAR_LINE_PROJECTION"
    else:
        raise AssertionError("Expected DEGENERATE_PERPENDICULAR_LINE_PROJECTION")


def test_slice3_distance_parallel_planes_cube_and_diagonal_multiplan():
    # (1) Opposite faces of unit cube -> d = a
    p_faces = "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (A'B'C')."
    hyb1, _, dyn1, bp1, eq1, _ = _solve_e2e_dynamic(p_faces, "s3_dp_faces", max_plans=3)
    assert hyb1.answers["q1"] == "a"
    assert bp1.answer == "a"
    assert eq1["verdict"] == EQUIVALENT, eq1
    assert len(dyn1.plans) >= 1

    # (2) Diagonal parallel planes in cube: d((BDA'), (B'D'C)) = a√3/3
    p_diag = "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C)."
    hyb2, _, dyn2, bp2, eq2, _ = _solve_e2e_dynamic(p_diag, "s3_dp_diag", max_plans=3)
    assert hyb2.answers["q1"] == "a√3/3"
    assert bp2.answer == "a√3/3"
    assert eq2["verdict"] == EQUIVALENT, eq2
    assert len(dyn2.plans) >= 2


def test_slice3_bracketed_dihedral_goal_e2e():
    # SA = a, square ABCD side a => tan(SBA) = 1 => 45°
    p45 = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, "
        "SA vuông góc với đáy và SA = a. Tính góc nhị diện [S, BC, A]."
    )
    hyb1, _, _, bp1, eq1, _ = _solve_e2e_dynamic(p45, "s3_dh_45", max_plans=2)
    assert eq1["verdict"] == EQUIVALENT, eq1
    assert bp1.answer == "45°"

    # SA = a√3, square ABCD side a => tan(SBA) = √3 => 60°
    p60 = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, "
        "SA vuông góc với đáy và SA = a√3. Tính góc nhị diện [S, BC, A]."
    )
    hyb2, _, _, bp2, eq2, _ = _solve_e2e_dynamic(p60, "s3_dh_60", max_plans=2)
    assert eq2["verdict"] == EQUIVALENT, eq2
    assert bp2.answer == "60°"


def test_slice3_negative_intersecting_planes_fail_closed():
    p_neg = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. "
        "Tính khoảng cách giữa hai mặt phẳng (SAB) và (ABC)."
    )
    parsed = parse_geometry_problem_locally(p_neg)
    if parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None:
        br = bridge_verified_facts_to_construction_input(case_id="s3_dp_neg", problem_text=p_neg, raw_facts_payload=parsed.payload)
        if br.accepted and br.frame is not None:
            dyn = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=1))
            assert dyn.status != "GOAL_VERIFIED"
