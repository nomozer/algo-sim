# -*- coding: utf-8 -*-
"""Regression suite for Session 2 Geometry Construction Soundness & Dynamic Planning Maturation (`ALLOW_LIVE_AI=0`)."""
from __future__ import annotations

import os
import re
from fractions import Fraction

import pytest

os.environ["ALLOW_LIVE_AI"] = "0"

from app.ai.function_route import run_fact_route  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction.answer_equivalence import EQUIVALENT, NOT_EQUIVALENT, compare_answers  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.integration import analyze_text_with_dynamic_construction  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.policy import ExperienceLog, FEATURE_DIM, OPTIMIZED_S2_SEARCH_FLAGS  # noqa: E402
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402

MACHINE_ID_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b")


def _plan_vietnamese(text: str, *, case_id: str = "t_case", max_plans: int = 2, budget: SearchBudget | None = None, experience: ExperienceLog | None = None):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (case_id, parsed.status, parsed.reason_code)
    br = bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=text, raw_facts_payload=parsed.payload)
    planner = DynamicConstructionPlanner(mode="v2")
    res = planner.plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=budget or SearchBudget(max_plans=max_plans, **OPTIMIZED_S2_SEARCH_FLAGS),
        experience=experience,
    ) if br.accepted and br.frame else None
    return parsed, br, res


# ---------------------------------------------------------------------------
# §5.1 Precondition Soundness (7 cases)
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    ("cid", "text"),
    [
        ("P1_intersecting_dist_planes", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai mặt phẳng (SAB) và (ABC)."),
        ("P2_coincident_dist_planes", "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (BCD)."),
        ("P3_parallel_intersection", "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tìm giao tuyến của (ABC) và (A'B'C')."),
        ("P4_coincident_intersection", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAC) và (SAC)."),
        ("P5_non_cyclic_rhombus", "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh a, góc BAD = 60°, SA vuông góc với đáy và SA = a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."),
        ("P6_zero_length_degenerate", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 0. Tính thể tích khối chóp S.ABCD."),
        ("P7_contradictory_right_isosceles", "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, BC = 3a, SA vuông góc với (ABC), SA = a. Tính thể tích khối chóp S.ABC."),
    ],
)
def test_s5_1_precondition_and_contradictory_refusals(cid: str, text: str) -> None:
    parsed = parse_geometry_problem_locally(text)
    if parsed.status != LOCAL_PARSE_COMPLETE or parsed.payload is None:
        assert cid in ("P4_coincident_intersection", "P6_zero_length_degenerate", "P7_contradictory_right_isosceles")
        return
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
    if not br.accepted or br.frame is None:
        return
    res = DynamicConstructionPlanner(mode="v2").plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=1))
    assert res.status != "GOAL_VERIFIED", f"{cid} unexpectedly reached GOAL_VERIFIED!"
    if cid in ("P1_intersecting_dist_planes", "P2_coincident_dist_planes", "P3_parallel_intersection", "P4_coincident_intersection"):
        assert res.telemetry["expanded_states"] == 0, f"{cid} wasted BFS states instead of pre-BFS rejection!"
    if cid == "P5_non_cyclic_rhombus":
        assert res.failure_code == "NO_CIRCUMSCRIBED_SPHERE"


# ---------------------------------------------------------------------------
# §5.2 Independent Rational Gram Circumsphere Oracle + Product Route Block
# ---------------------------------------------------------------------------
def _solve_3x3(A: list[list[Fraction]], b: list[Fraction]) -> list[Fraction]:
    M_ = [[A[i][j] for j in range(3)] + [b[i]] for i in range(3)]
    for col in range(3):
        piv = next(r for r in range(col, 3) if M_[r][col] != 0)
        M_[col], M_[piv] = M_[piv], M_[col]
        div = M_[col][col]
        for j in range(col, 4):
            M_[col][j] /= div
        for r in range(3):
            if r != col and M_[r][col] != 0:
                fac = M_[r][col]
                for j in range(col, 4):
                    M_[r][j] -= fac * M_[col][j]
    return [M_[0][3], M_[1][3], M_[2][3]]


@pytest.mark.parametrize(
    ("cid", "text", "expected"),
    [
        ("S4-06", "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.", "9πa²"),
        ("S4-07", "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính thể tích khối cầu ngoại tiếp tứ diện vuông OABC.", "9πa³/2"),
    ],
)
def test_s5_2_independent_gram_circumsphere_and_product_block(cid: str, text: str, expected: str) -> None:
    parsed, br, res = _plan_vietnamese(text, case_id=cid, max_plans=2)
    assert br.frame is not None and res is not None and res.status == "GOAL_VERIFIED"
    assert res.best_plan is not None and res.best_plan.answer == expected

    # Independent 3x3 rational Gram oracle centered at O
    G = br.frame.chart_metric.g
    pts = [[br.frame.points[k].x, br.frame.points[k].y, br.frame.points[k].z] for k in ("O", "A", "B", "C")]
    v0 = pts[0]
    rel = [[pts[k][j] - v0[j] for j in range(3)] for k in range(1, 4)]
    gdot = lambda u, w: sum(u[i] * G[i][j] * w[j] for i in range(3) for j in range(3))  # noqa: E731
    A = [[Fraction(2) * sum(rel[r][i] * G[i][c] for i in range(3)) for c in range(3)] for r in range(3)]
    rhs = [gdot(rel[r], rel[r]) for r in range(3)]
    d = _solve_3x3(A, rhs)
    center = [v0[j] + d[j] for j in range(3)]
    r_sqs = [gdot([p[j] - center[j] for j in range(3)], [p[j] - center[j] for j in range(3)]) for p in pts]
    assert len(set(r_sqs)) == 1 and r_sqs[0] == Fraction(9, 4)

    # Verify closed Hybrid parity on independent Gram circumsphere
    tf = bridge_v2(parsed.payload)
    hyb = run_fact_route(text, tf)
    assert hyb.status == "SERVED", (cid, hyb.code, hyb.reason)
    assert hyb.answers["q1"] == expected, (cid, hyb.answers, expected)


# ---------------------------------------------------------------------------
# §5.3 Derived-Plane Provenance Equivalence & Equal-Area Counterexamples
# ---------------------------------------------------------------------------
def test_s5_3_derived_plane_provenance_and_counterexample() -> None:
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. "
        "Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. "
        "Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."
    )
    parsed, br, res = _plan_vietnamese(text, case_id="SEC_PROV", max_plans=1)
    assert res is not None and res.best_plan is not None
    hyb = run_fact_route(text, bridge_v2(parsed.payload))
    assert hyb.status == "SERVED"

    g0 = br.goal_specs[0]
    eq_ok = compare_answers(
        hybrid_calls=hyb.calls,
        hybrid_exact=hyb.answer_exact,
        planner_goals=[{"goal_kind": g0.goal_kind, "operands": g0.operands, "exact": res.best_plan.answers_exact["q1"]}],
    )
    assert eq_ok["verdict"] == EQUIVALENT

    # Tamper plane provenance point (M -> B): must NOT evaluate EQUIVALENT!
    bad_ops = {**g0.operands, "plane_provenance": {"kind": "parallel_two_lines", "point": "B", "directions": [["A", "B"], ["S", "D"]]}}
    eq_bad = compare_answers(
        hybrid_calls=hyb.calls,
        hybrid_exact=hyb.answer_exact,
        planner_goals=[{"goal_kind": g0.goal_kind, "operands": bad_ops, "exact": res.best_plan.answers_exact["q1"]}],
    )
    assert eq_bad["verdict"] != EQUIVALENT and eq_bad["verdict"] in (NOT_EQUIVALENT, "UNKNOWN")


# ---------------------------------------------------------------------------
# §6.2–6.4 Primitive Circumsphere Chain, Premise Reuse & Dihedral Traces
# ---------------------------------------------------------------------------
def test_s6_primitive_circumsphere_and_dihedral_traces() -> None:
    # When SA = 2a, AB = 2a, midpoint of diagonal SC lies directly on ax_circ -> skips op.intersect_line_plane!
    t_sph = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    _, _, res_sph = _plan_vietnamese(t_sph, case_id="PRIM_SPH", max_plans=3)
    assert res_sph is not None and res_sph.status == "GOAL_VERIFIED"
    assert len(res_sph.plans) >= 2
    ops_best = {n.producing_operation_id for n in res_sph.best_plan.proof_graph.nodes if n.producing_operation_id}
    assert {"op.triangle_circumcenter", "op.line_perp_plane_through_point", "op.midpoint_segment", "op.circumscribed_sphere_polyhedron"}.issubset(ops_best)
    # The on-axis midpoint is already equidistant from S and C: no mediator plane is built for it.
    assert "op.plane_through_point_perp_line" not in ops_best
    sph_nd = next(n for n in res_sph.best_plan.proof_graph.nodes if n.producing_operation_id == "op.circumscribed_sphere_polyhedron")
    sph_in = sph_nd.geometry_context["inputs"]
    assert "bisector_plane" not in sph_in and sph_in["center"] == sph_in["midpoint"]
    # Alternative branch or general SA != AB uses op.intersect_line_plane explicitly:
    t_sph4 = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 4a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    _, _, res_sph4 = _plan_vietnamese(t_sph4, case_id="PRIM_SPH4", max_plans=2)
    assert res_sph4 is not None and res_sph4.status == "GOAL_VERIFIED"
    all_ops4 = {n.producing_operation_id for p in res_sph4.plans for n in p.proof_graph.nodes if n.producing_operation_id}
    assert {"op.triangle_circumcenter", "op.line_perp_plane_through_point", "op.intersect_line_plane", "op.circumscribed_sphere_polyhedron"}.issubset(all_ops4)

    for cid, h, exp in (("S3-04", "a", "45°"), ("S3-05", "a√3", "60°")):
        t_dih = f"Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = {h}. Tính góc nhị diện [S, BC, A]."
        _, _, res_dih = _plan_vietnamese(t_dih, case_id=cid, max_plans=2)
        assert res_dih is not None and res_dih.status == "GOAL_VERIFIED"
        assert len(res_dih.plans) >= 2
        assert all(p.answer == exp for p in res_dih.plans)


# ---------------------------------------------------------------------------
# §7 optimized-s2 Phase Profiling & Plan Preservation
# ---------------------------------------------------------------------------
def test_s7_optimized_s2_profiling_and_plan_preservation() -> None:
    t = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ A đến mặt phẳng (SCD)."
    _, br, _ = _plan_vietnamese(t, case_id="PROF")
    assert br.frame is not None
    planner = DynamicConstructionPlanner(mode="v2")
    base = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=3))
    s2 = planner.plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=3, **OPTIMIZED_S2_SEARCH_FLAGS, enable_phase_profiling=True),
    )
    assert base.status == s2.status == "GOAL_VERIFIED"
    assert len(s2.plans) >= len(base.plans)
    assert s2.best_plan.answer == base.best_plan.answer
    assert s2.telemetry["expanded_states"] <= base.telemetry["expanded_states"]
    prof = s2.telemetry.get("phase_profile")
    assert isinstance(prof, dict) and {"goal_match_ms", "candidate_gen_ms", "operator_exec_ms", "max_queue_size", "max_depth_reached"}.issubset(prof.keys())


# ---------------------------------------------------------------------------
# §8 Learner Label Fixes & integration.py Dynamic-Only Envelope Config
# ---------------------------------------------------------------------------
def test_s8_labels_and_dynamic_only_integration_config() -> None:
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, "
        "cạnh bên SA vuông góc với đáy và góc giữa SC và mặt đáy bằng 60 độ. "
        "Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABC."
    )
    _, br, res = _plan_vietnamese(text, case_id="LBL_GRAM", max_plans=2)
    assert br.frame is not None and res is not None and res.best_plan is not None
    scene = compile_proof_graph_to_scene3d(br.frame, res.best_plan.proof_graph, res.best_plan.presentation_graph)
    by_id = {o["id"]: o for o in scene["objects"]}
    assert by_id["day_ABC"]["label"] == "(ABC)"
    assert by_id["sph_out"]["label"] == "(S)"
    for o in scene["objects"]:
        for fld in ("label", "display_label", "notation", "role"):
            assert not MACHINE_ID_RE.search(str(o.get(fld) or "")), (o["id"], fld, o.get(fld))

    env_resp = analyze_text_with_dynamic_construction(problem_text=text, case_id="lbl_gram_int", max_plans=2, advisor_mode="off")
    assert env_resp["status"] == "SERVED"
    env = env_resp["envelope"]
    # After Cycle 1 provenance alignment (`bridge_problem_text` passed to Adapter /4), EQUIVALENT cases pair with Adapter /4 ("1.0"),
    # while dynamic-only cases without an equivalent Adapter /4 envelope fall back to "semantic-program/1".
    assert env["config"]["spec_version"] in ("1.0", "semantic-program/1")
    assert len(env["config"]["frames"]) == len(env["config"]["view_steps"]) >= 1
    assert not MACHINE_ID_RE.search(env["title"])


# ---------------------------------------------------------------------------
# §10 ExperienceLog 14-Field Export
# ---------------------------------------------------------------------------
def test_s10_experience_log_14_fields() -> None:
    exp = ExperienceLog(max_expansions=500)
    _, _, res = _plan_vietnamese(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ A đến mặt phẳng (SCD).",
        case_id="EXP_14",
        max_plans=2,
        experience=exp,
    )
    assert res is not None and res.status == "GOAL_VERIFIED"
    rows = exp.export_research_trajectories(
        case_id="EXP_14",
        problem_category="polyhedra_distances",
        goal_kind="distance_point_plane",
        advisor_mode="deterministic",
        search_engine="optimized-s2",
    )
    assert len(rows) >= 1
    expected_keys = {
        "case_id", "problem_category", "goal_kind", "advisor_mode", "search_engine",
        "state_sig", "depth", "action_id", "operator_id", "candidate_goal_kind",
        "features", "outcome", "child_sig", "terminal_verified",
    }
    for r in rows:
        assert set(r.keys()) == expected_keys
        assert len(r["features"]) == FEATURE_DIM
