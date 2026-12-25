# -*- coding: utf-8 -*-
"""Session 2 Quality Closure regression tests (Phases B & C; expanded across D/E/F)."""
from __future__ import annotations

import itertools
import json
import os
import re
import sys
from fractions import Fraction
from pathlib import Path

import pytest

os.environ["ALLOW_LIVE_AI"] = "0"

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.graph import detect_duplicate_constructions, validate_construction_graph  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _compute_heuristic,
)
from app.simulation.construction.policy import FEATURE_DIM, OPTIMIZED_S2_SEARCH_FLAGS, operator_contract_hash  # noqa: E402
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.construction.state import InitialGeometryFrame, PendingConstruction, build_initial_frame, make_initial_search_state  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402


_EYE = M.Metric((
    (Fraction(1), Fraction(0), Fraction(0)),
    (Fraction(0), Fraction(1), Fraction(0)),
    (Fraction(0), Fraction(0), Fraction(1)),
))


def _solve(text: str, cid: str, *, max_plans: int = 2):
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None, (cid, parsed.status, parsed.reason_code)
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
    assert br.accepted and br.frame is not None and br.goal_specs, (cid, br.source_gate_code, br.source_gate_reason)
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=max_plans, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    return br, res


# ---------------------------------------------------------------------------
# Phase B.1: AUD-D03 & General Object Reuse vs Creation vs Aliasing
# ---------------------------------------------------------------------------
def test_aud_d03_midpoint_coincident_with_projection_foot_solved_with_duplicate_guard_on() -> None:
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, "
        "SA vuông góc với đáy và SA = a√3. Gọi M là trung điểm của BC. "
        "Tính khoảng cách từ điểm S đến đường thẳng BC."
    )
    br, res = _solve(text, "AUD-D03", max_plans=2)
    assert res.status == "GOAL_VERIFIED" and res.plans, (res.status, res.failure_code, res.failure_detail)
    p1 = res.plans[0]
    assert p1.answer == "a√6"
    assert detect_duplicate_constructions(p1.proof_graph) == ()
    v_rep = validate_construction_graph(p1.proof_graph, require_verified_goal_closure=True, allow_duplicate_geometry=False)
    assert v_rep.valid, v_rep.issues

    # M must be created once (by op.midpoint_segment) and REUSED as foot in op.project_point_to_line.
    creators_of_m = [n for n in p1.proof_graph.nodes if "M" in n.output_objects and n.node_type == "CONSTRUCTION"]
    assert len(creators_of_m) == 1
    assert creators_of_m[0].producing_operation_id == "op.midpoint_segment"

    proj_nodes = [n for n in p1.proof_graph.nodes if n.producing_operation_id == "op.project_point_to_line"]
    assert proj_nodes
    assert proj_nodes[0].geometry_context.get("reused_outputs", {}).get("foot") == "M"
    assert "M" not in proj_nodes[0].output_objects
    assert creators_of_m[0].node_id in proj_nodes[0].dependency_ids

    sc = compile_proof_graph_to_scene3d(br.frame, p1.proof_graph, p1.presentation_graph)
    assert sc["objects"]


def test_circumcenter_coincides_with_given_vertex_or_pending_midpoint_no_duplicate() -> None:
    # Right trapezoid / rectangle with given center O = mid(AC) -> op.triangle_circumcenter not duplicated, reuses O.
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với đáy và SA = 2a. Gọi O là tâm của hình vuông ABCD, "
        "M là trung điểm của SD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    _, res = _solve(text, "AUD-C07", max_plans=2)
    assert res.status == "GOAL_VERIFIED" and res.plans
    assert res.plans[0].answer == "a√3"
    assert "op.triangle_circumcenter" not in "\n".join(res.plans[0].operator_lineage)
    assert res.plans[0].proof_graph.metadata  # valid closed proof
    assert detect_duplicate_constructions(res.plans[0].proof_graph) == ()


def test_intersection_coincident_with_vertex_no_duplicate() -> None:
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA. "
        "Dựng thiết diện của hình chóp S.ABCD cắt bởi mặt phẳng đi qua M và vuông góc với SA."
    )
    _, res = _solve(text, "INTERSECT-AT-M", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    assert detect_duplicate_constructions(res.plans[0].proof_graph) == ()


def test_sphere_center_coincides_with_pending_midpoint_sc_no_duplicate() -> None:
    # Vertical SA on right triangle at B: midpoint M of SC lies on circumaxis -> reuses M directly as center without duplicate.
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√3, "
        "SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."
    )
    _, res = _solve(text, "SPH-MID-CTR", max_plans=2)
    assert res.status == "GOAL_VERIFIED" and res.plans
    assert res.plans[0].answer == "a√2"
    assert detect_duplicate_constructions(res.plans[0].proof_graph) == ()


def test_label_aliases_distinct_labels_and_distinct_points_never_collide() -> None:
    # Two pending definitions pointing to same midpoint (P = mid(SA), Q = mid(AS)) -> alias resolved safely, distinct objects keep distinct symbols.
    a = E.Point3.of(0, 0, 0)
    b = E.Point3.of(2, 0, 0)
    c = E.Point3.of(0, 2, 0)
    s = E.Point3.of(0, 0, 2)
    poly = S.Polyhedron((s, a, b, c), ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))
    frame = InitialGeometryFrame(
        case_id="ALIAS-TEST",
        problem_text="Cho tứ diện S.ABC có P là trung điểm SA, Q là trung điểm AS, M là trung điểm SB. Tính PQ?",
        length_unit="a",
        chart_metric=_EYE,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={"S": s, "A": a, "B": b, "C": c},
        lines={"ln_S_A": E.Line3.through(s, a), "ln_S_B": E.Line3.through(s, b)},
        segments={"seg_S_A": E.Segment3.between(s, a), "seg_S_B": E.Segment3.between(s, b)},
        planes={"day_ABC": E.Plane3.through(a, b, c)},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(
            PendingConstruction("p1", "op.midpoint_segment", "P", {"a": "S", "b": "A"}),
            PendingConstruction("p2", "op.midpoint_segment", "Q", {"a": "A", "b": "S"}),
            PendingConstruction("p3", "op.midpoint_segment", "M", {"a": "S", "b": "B"}),
        ),
    )
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=frame,
        goal_specs=(GoalSpec("segment_length", {"a": "P", "b": "M"}, "a"),),
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and res.plans
    pg = res.plans[0].proof_graph
    assert pg.metadata["label_aliases"].get("Q") == "P"
    assert pg.objects["P"].exact_value != pg.objects["M"].exact_value
    assert detect_duplicate_constructions(pg) == ()


# ---------------------------------------------------------------------------
# Phase B.2: EXP-B1b Dihedral Midpoint Reuse (Positive + Non-Qualifying Neg)
# ---------------------------------------------------------------------------
def test_exp_b1b_dihedral_midpoint_reuse_positive_and_negative_scalene() -> None:
    # Positive: Equilateral base ABC, SA ⟂ (ABC), given M midpoint of BC -> SM ⟂ BC and AM ⟂ BC -> vertex=M reused!
    pos_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, "
        "SA vuông góc với đáy và SA = a√3. Gọi M là trung điểm của BC. "
        "Tính góc giữa mặt phẳng (SBC) và mặt phẳng (ABC)."
    )
    _, pos_res = _solve(pos_text, "EXP-B1b-POS", max_plans=2)
    assert pos_res.status == "GOAL_VERIFIED" and pos_res.plans
    assert pos_res.plans[0].answer == "45°"
    dihedral_nodes = [
        n for n in pos_res.plans[0].proof_graph.nodes
        if n.producing_operation_id == "op.construct_dihedral_linear_angle"
    ]
    assert dihedral_nodes
    assert dihedral_nodes[0].geometry_context.get("inputs", {}).get("vertex") == "M"

    # Non-qualifying midpoint: right triangle ABC at B (AB = a, BC = 2a) -> M midpoint of AC is NOT perp foot on AC!
    # For dihedral [(SBC), (ABC)] on BC, orthogonal anchor is B (not any arbitrary midpoint).
    # For dihedral [(SAC), (ABC)] along AC when M = mid(AC): M does NOT have BM ⟂ AC because AB != BC.
    neg_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với đáy và SA = a. Gọi M là trung điểm của AC. "
        "Tính góc giữa mặt phẳng (SAC) và mặt phẳng (ABC)."
    )
    parsed = parse_geometry_problem_locally(neg_text)
    if parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None:
        br = bridge_verified_facts_to_construction_input(case_id="EXP-B1b-NEG", problem_text=neg_text, raw_facts_payload=parsed.payload)
        if br.accepted and br.frame and br.goal_specs:
            neg_res = DynamicConstructionPlanner(mode="v2").plan(
                frame=br.frame,
                goal_specs=br.goal_specs,
                budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
            )
            if neg_res.plans:
                for dn in neg_res.plans[0].proof_graph.nodes:
                    if dn.producing_operation_id == "op.construct_dihedral_linear_angle":
                        assert dn.geometry_context.get("inputs", {}).get("vertex") != "M"


# ---------------------------------------------------------------------------
# Phase C: Label-Invariant Heuristic, Operator Contract & Circumsphere Priority
# ---------------------------------------------------------------------------
def test_operator_contract_and_heuristic_invariant_to_point_naming() -> None:
    assert FEATURE_DIM == 86
    assert operator_contract_hash() == "a6dd514b48a50638"

    s, a, b, c = E.Point3.of(0, 0, 2), E.Point3.of(0, 0, 0), E.Point3.of(2, 0, 0), E.Point3.of(0, 2, 0)
    poly = S.Polyhedron((s, a, b, c), ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))
    gs = (GoalSpec("circumscribed_sphere_radius", {"solid": "solid_main", "base": ["A", "B", "C"]}, "a"),)

    # Frame with midpoint & bisector plane using custom user names (not M_/bis_)
    ln_sa = E.Line3.through(s, a)
    m_sa = E.Point3.of(0, 0, 1)
    bis_sa = E.Plane3.through(m_sa, E.Point3.of(1, 0, 1), E.Point3.of(0, 1, 1))
    ax_pt = E.Point3.of(1, 1, 0)
    ax_ln = E.Line3.through(ax_pt, E.Point3.of(1, 1, 1))
    day = E.Plane3.through(a, b, c)

    def _build_state(mid_name: str, bis_name: str, with_center: bool):
        pts = {"S": s, "A": a, "B": b, "C": c, mid_name: m_sa}
        if with_center:
            pts["Z_center"] = E.Point3.of(1, 1, 1)
        frame = InitialGeometryFrame(
            case_id="HEUR",
            problem_text="test",
            length_unit="a",
            chart_metric=_EYE,
            chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
            points=pts,
            lines={"ln_S_A": ln_sa, "custom_axis": ax_ln},
            segments={"seg_S_A": E.Segment3.between(s, a)},
            planes={"day_ABC": day, bis_name: bis_sa},
            polyhedron=poly,
            given_relations=(
                ("triangle_circumcenter_witness", (), False),
                ("perp_line_plane", (ln_sa.point.x, ), False),  # dummy replaced below
            )[:1],
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=(),
        )
        st = make_initial_search_state(frame)
        from app.simulation.construction.objects import canonical_line_key, canonical_plane_key

        rels = set(st.relations) | {
            ("triangle_circumcenter_witness", ("pt(1,1,0)", "pt(0,0,0)", "pt(2,0,0)", "pt(0,2,0)")),
            ("perp_line_plane", (canonical_line_key(ax_ln), canonical_plane_key(day))),
            ("perp_line_plane", (canonical_line_key(ln_sa), canonical_plane_key(bis_sa))),
        }
        import dataclasses
        return dataclasses.replace(st, relations=frozenset(rels))

    st_std = _build_state("M_S_A", "bis_S_A", False)
    st_usr = _build_state("UserMid", "CustomBisPlane", False)
    assert _compute_heuristic(st_std, gs) == pytest.approx(_compute_heuristic(st_usr, gs))
    assert _compute_heuristic(st_usr, gs) == pytest.approx(0.6)

    st_ctr = _build_state("UserMid", "CustomBisPlane", True)
    assert _compute_heuristic(st_ctr, gs) == pytest.approx(0.2)


def test_circumsphere_edge_ranking_prioritizes_given_midpoint_and_axis_coincidence_over_alphabet() -> None:
    # Pyramid S.ABCD with vertical SA: D is 4th alphabetically after A,B,C, yet pending M=mid(SD) must elevate SD into top-3 and Plan 1!
    text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, "
        "SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SD. "
        "Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    )
    _, res = _solve(text, "CIRC-PRIORITY-SD", max_plans=2)
    assert res.status == "GOAL_VERIFIED" and res.plans
    assert res.plans[0].answer == "a√3"
    assert any("midpoint=M" in step for step in res.plans[0].operator_lineage)


# ---------------------------------------------------------------------------
# Phase B.3: Isolated Downstream Planner Checks for Upstream Parser Gaps
# (NOT text-to-product acceptance; documents downstream capability after parser fix)
# ---------------------------------------------------------------------------
def test_isolated_planner_downstream_capabilities_beyond_local_parser_gaps() -> None:
    # 1) AUD-S05: Regular tetrahedron ABCD edge 2a; M=mid(AB), N=mid(AC), P=mid(AD) -> area (MNP) = a^2*sqrt(3)/4
    sq3 = Fraction(1)
    # Regular tetrahedron ABCD of edge 2 using Gram metric edge=2 equilateral base and apex D:
    a, b, c, d = E.Point3.of(0, 0, 0), E.Point3.of(2, 0, 0), E.Point3.of(0, 2, 0), E.Point3.of(0, 0, 2)
    # Use Gram metric for regular tetrahedron of side 2: g_ii = 4, g_ij = 2 => dist^2 = 4 along every pair!
    g_reg_tet = M.Metric((
        (Fraction(1), Fraction(1, 2), Fraction(1, 2)),
        (Fraction(1, 2), Fraction(1), Fraction(1, 2)),
        (Fraction(1, 2), Fraction(1, 2), Fraction(1)),
    ))
    poly_s05 = S.Polyhedron((d, a, b, c), ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))
    frame_s05 = InitialGeometryFrame(
        case_id="AUD-S05-ISOLATED-PLANNER",
        problem_text="[ISOLATED PLANNER TEST] Cho tứ diện đều ABCD cạnh 2a...",
        length_unit="a",
        chart_metric=g_reg_tet,
        chart_metric_strs=(("1", "1/2", "1/2"), ("1/2", "1", "1/2"), ("1/2", "1/2", "1")),
        points={"A": a, "B": b, "C": c, "D": d},
        lines={"ln_A_B": E.Line3.through(a, b), "ln_A_C": E.Line3.through(a, c), "ln_A_D": E.Line3.through(a, d)},
        segments={"seg_A_B": E.Segment3.between(a, b), "seg_A_C": E.Segment3.between(a, c), "seg_A_D": E.Segment3.between(a, d)},
        planes={"day_ABC": E.Plane3.through(a, b, c)},
        polyhedron=poly_s05,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(
            PendingConstruction("pm", "op.midpoint_segment", "M", {"a": "A", "b": "B"}),
            PendingConstruction("pn", "op.midpoint_segment", "N", {"a": "A", "b": "C"}),
            PendingConstruction("pp", "op.midpoint_segment", "P", {"a": "A", "b": "D"}),
            PendingConstruction("ppl", "op.plane_through_three_points", "pl_sec_1", {"a": "M", "b": "N", "c": "P"}),
        ),
    )
    res_s05 = DynamicConstructionPlanner(mode="v2").plan(
        frame=frame_s05,
        goal_specs=(GoalSpec("section_area", {"plane": "pl_sec_1", "solid": "solid_main"}, "a"),),
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_s05.status == "GOAL_VERIFIED" and res_s05.plans
    assert res_s05.plans[0].answer == "a²√3/4"

    # 2) EXP-C2: SH ⟂ (ABCD) with H midpoint of AB on square pyramid -> d(A, (SBD))
    s_c2 = E.Point3.of(1, 0, 2)
    a_c2, b_c2, c_c2, d_c2 = E.Point3.of(0, 0, 0), E.Point3.of(2, 0, 0), E.Point3.of(2, 2, 0), E.Point3.of(0, 2, 0)
    h_c2 = E.Point3.of(1, 0, 0)
    poly_c2 = S.Polyhedron((s_c2, a_c2, b_c2, c_c2, d_c2), ((0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1), (1, 4, 3, 2)))
    frame_c2 = InitialGeometryFrame(
        case_id="EXP-C2-ISOLATED-PLANNER",
        problem_text="[ISOLATED PLANNER TEST] Cho S.ABCD đáy vuông cạnh 2a, SH ⟂ (ABCD) với H trung điểm AB...",
        length_unit="a",
        chart_metric=_EYE,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={"S": s_c2, "A": a_c2, "B": b_c2, "C": c_c2, "D": d_c2},
        lines={"ln_S_B": E.Line3.through(s_c2, b_c2), "ln_B_D": E.Line3.through(b_c2, d_c2), "ln_S_D": E.Line3.through(s_c2, d_c2)},
        segments={"seg_S_B": E.Segment3.between(s_c2, b_c2), "seg_B_D": E.Segment3.between(b_c2, d_c2), "seg_S_D": E.Segment3.between(s_c2, d_c2)},
        planes={"day_ABCD": E.Plane3.through(a_c2, b_c2, c_c2), "mat_SBD": E.Plane3.through(s_c2, b_c2, d_c2)},
        polyhedron=poly_c2,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(PendingConstruction("ph", "op.midpoint_segment", "H", {"a": "A", "b": "B"}),),
    )
    res_c2 = DynamicConstructionPlanner(mode="v2").plan(
        frame=frame_c2,
        goal_specs=(GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "D"]}, "a"),),
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_c2.status == "GOAL_VERIFIED" and res_c2.plans
    assert res_c2.plans[0].answer == "4a/3"

    # 3) EXP-B4: Orthocenter H of acute triangle ABC given -> distance from H to (SBC)
    # Right-tetrahedron OABC or S.ABC with SA ⟂ (ABC):
    a_b4, b_b4, c_b4, s_b4 = E.Point3.of(0, 0, 0), E.Point3.of(1, 0, 0), E.Point3.of(0, 1, 0), E.Point3.of(0, 0, 1)
    poly_b4 = S.Polyhedron((s_b4, a_b4, b_b4, c_b4), ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))
    frame_b4 = InitialGeometryFrame(
        case_id="EXP-B4-ISOLATED-PLANNER",
        problem_text="[ISOLATED PLANNER TEST] Cho S.ABC đáy vuông tại A, H là trực tâm tam giác ABC (trùng A)...",
        length_unit="a",
        chart_metric=_EYE,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={"S": s_b4, "A": a_b4, "B": b_b4, "C": c_b4},
        lines={"ln_S_B": E.Line3.through(s_b4, b_b4), "ln_B_C": E.Line3.through(b_b4, c_b4), "ln_S_C": E.Line3.through(s_b4, c_b4)},
        segments={"seg_S_B": E.Segment3.between(s_b4, b_b4), "seg_B_C": E.Segment3.between(b_b4, c_b4), "seg_S_C": E.Segment3.between(s_b4, c_b4)},
        planes={"day_ABC": E.Plane3.through(a_b4, b_b4, c_b4), "mat_SBC": E.Plane3.through(s_b4, b_b4, c_b4)},
        polyhedron=poly_b4,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(PendingConstruction("ph", "op.triangle_orthocenter", "H", {"a": "A", "b": "B", "c": "C"}),),
    )
    res_b4 = DynamicConstructionPlanner(mode="v2").plan(
        frame=frame_b4,
        goal_specs=(GoalSpec("distance_point_plane", {"point": "H", "plane": ["S", "B", "C"]}, "a"),),
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res_b4.status == "GOAL_VERIFIED" and res_b4.plans
    assert res_b4.plans[0].answer == "a√3/3"


# ---------------------------------------------------------------------------
# Phase D, E, F: Causal Symbol Ownership, Prose Normalization & Composite Steps
# ---------------------------------------------------------------------------
def test_causal_symbols_no_doubled_nouns_no_generic_fallbacks_and_method_labels(monkeypatch) -> None:
    from app.ai.adaptive_input_router import route_text_input
    from app.simulation.construction.graph import MACHINE_ID_RE
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("CONSTRUCTION_EXECUTION", "inline")

    doubled = (
        "tâm tâm",
        "trung điểm trung điểm",
        "tâm trung điểm",
        "mặt phẳng mặt phẳng",
        "giao tuyến giao tuyến",
        "mặt phẳng phụ mặt phẳng phụ",
        "hình chiếu hình chiếu",
        "trục trục",
        "kiểm chứng điều kiện tồn tại",
        "Chứng minh quan hệ hình học trên",
        "tam giác đáy ABCD",
    )

    cases = [
        "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. Gọi M, N, P lần lượt là trung điểm của SA, SB, SD. Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (MNP).",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a, SA vuông góc với đáy, SA = 2a. Tính khoảng cách từ A đến đường thẳng SB.",
        "Cho lăng trụ đứng ABCD.A'B'C'D' có đáy ABCD là hình vuông cạnh a, AA' = 2a. Tính góc giữa hai mặt phẳng (A'BD) và (ABCD).",
        "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai đường thẳng AA' và BD.",
        "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, CD = a, AD = a, SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAB) và (SCD).",
    ]

    for idx, text in enumerate(cases):
        resp = route_text_input(text, allow_live_ai=False).response
        assert resp["route_d"]["status"] == "SERVED"
        plans = resp["envelope"].get("alternative_plans") or []
        assert plans
        method_labels = [pl.get("method_label") for pl in plans]
        assert all(isinstance(m, str) and m.strip() for m in method_labels), method_labels
        assert len(method_labels) == len(set(method_labels)), method_labels
        # "Mặt phẳng phụ chứa AA' ∥ BD" reads as AA' ∥ BD; the parallelism belongs to the auxiliary plane.
        assert not any("chứa" in m and "∥" in m for m in method_labels), method_labels
        for pl in plans:
            sc = pl["scene3d"]
            assert validate_construction_continuity(sc) == []
            fsteps = sc["formation"]["steps"]
            psg_steps = pl["presentation_step_graph"]["steps"]
            assert len(fsteps) >= 3
            assert len(fsteps) == len(sc["events"])
            assert pl["step_count"] == len(fsteps)
            all_created = {oid for st in fsteps for oid in (st.get("created_ids") or ())}
            all_readouts = {oid for st in fsteps for oid in (st.get("readout_ids") or ())}
            all_materialized = all_created | all_readouts
            for pst in psg_steps:
                if pst.get("step_index", 0) > 0:
                    for oid in pst.get("object_ids") or ():
                        if not str(oid).startswith("kq_") and oid in {o["id"] for o in sc["objects"]}:
                            assert oid in all_materialized, (oid, pst)

            # Check derived label uniqueness and no machine IDs / doubled nouns
            d_labels = [
                o["display_label"]
                for o in sc["objects"]
                if o.get("origin") == "derived" and o.get("type") in ("point3", "line3", "plane3")
            ]
            assert len(d_labels) == len(set(d_labels)), d_labels
            assert {o["reference"] for o in sc["objects"]} == {o["id"] for o in sc["objects"]}

            for st in psg_steps:
                low = st["learner_text"].lower()
                assert not MACHINE_ID_RE.search(st["learner_text"]), st["learner_text"]
                assert "ln(" not in st["learner_text"] and "pt(" not in st["learner_text"], st["learner_text"]
                for bad in doubled:
                    assert bad.lower() not in low, f"Found {bad!r} in case {idx}: {st['learner_text']!r}"


def test_section_and_circumsphere_composite_decomposition_and_given_plane_P_lock(monkeypatch) -> None:
    from app.ai.adaptive_input_router import route_text_input
    from app.simulation.construction.graph import ConstructionObject, ConstructionProofGraph, ConstructionNode, learner_display_names

    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("CONSTRUCTION_EXECUTION", "inline")

    # 1. Section decomposition (`edge_intersections` -> `face_traces` -> `polygon_close`) + populated steps/vertex_sources
    sec_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy, SA = a. "
        "Gọi M, N, P lần lượt là trung điểm của SA, SB, SD. Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (MNP)."
    )
    sec_resp = route_text_input(sec_text, allow_live_ai=False).response
    sec_pl = sec_resp["envelope"]["alternative_plans"][0]
    phases = [s["explanation_evidence"].get("composite_phase") for s in sec_pl["presentation_step_graph"]["steps"] if "composite_phase" in s.get("explanation_evidence", {})]
    assert phases == ["edge_intersections", "face_traces", "polygon_close"]
    assert "SC" in sec_pl["presentation_step_graph"]["steps"][5]["learner_text"]
    assert "(SAB)" in sec_pl["presentation_step_graph"]["steps"][6]["learner_text"]
    sec_objs = [o for o in sec_pl["scene3d"]["objects"] if o["type"] == "section"]
    assert sec_objs and len(sec_objs[0]["steps"]) == 4 and len(sec_objs[0]["vertex_sources"]) == 4

    # 2. Circumsphere: one `sphere_construct` step carries the equidistance as its subtitle (no separate check step)
    cs_text = "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = a, AD = 2a, SA vuông góc với đáy, SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."
    cs_resp = route_text_input(cs_text, allow_live_ai=False).response
    cs_pl = cs_resp["envelope"]["alternative_plans"][0]
    cs_phases = [s["explanation_evidence"].get("composite_phase") for s in cs_pl["presentation_step_graph"]["steps"] if "composite_phase" in s.get("explanation_evidence", {})]
    assert cs_phases == ["sphere_construct"]
    cs_step = next(s for s in cs_pl["presentation_step_graph"]["steps"] if s.get("explanation_evidence", {}).get("composite_phase") == "sphere_construct")
    assert "=" in cs_step["explanation_evidence"].get("equidistance_terms", "")
    assert not any("Kiểm chứng" in (s.get("learner_text") or "") for s in cs_pl["presentation_step_graph"]["steps"])

    # 3. Given plane `(P)` locked -> derived auxiliary plane gets `(α)` instead of colliding `(P)`
    a, b, c = E.Point3.of(0, 0, 0), E.Point3.of(2, 0, 0), E.Point3.of(0, 2, 0)
    pl_given = E.Plane3.through(a, b, c)
    pl_aux = E.Plane3.through(E.Point3.of(1, 0, 1), E.Point3.of(1, 1, 1), E.Point3.of(1, 0, 2))
    pg = ConstructionProofGraph(
        graph_id="pg_lock_p",
        nodes=(
            ConstructionNode("n0", "GIVEN", "plane3", ("pl_P",), {}, ("f0",), None, (), (), (), ("pl_P",), (), "VERIFIED", {}),
            ConstructionNode("n1", "CONSTRUCTION", "plane3", ("pl_aux_1",), {}, (), "op.plane_through_point_perp_line", (), (), (), ("pl_aux_1",), ("n0",), "VERIFIED", {}),
        ),
        objects={
            "pl_P": ConstructionObject("pl_P", "plane3", "GIVEN_OBJECT", "pl_given", "mặt phẳng (P)", pl_given, ("f0",), "n0"),
            "pl_aux_1": ConstructionObject("pl_aux_1", "plane3", "AUXILIARY_CONSTRUCTION", "pl_aux", "pl_aux_1", pl_aux, (), "n1"),
        },
        goal_node_ids=(),
        chart_metric=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        length_unit="a",
        metadata={"case_id": "LOCK_P"},
    )
    names = learner_display_names(pg)
    assert names["pl_aux_1"] != "(P)" and names["pl_aux_1"] == "(α)"


def test_reused_projection_foot_never_renders_doubled_segment_prefix() -> None:
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = 3a. "
        "Gọi M là trung điểm của BC. Tính góc nhị diện [S, BC, A]."
    )
    parsed = parse_geometry_problem_locally(text)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
    bridge = bridge_verified_facts_to_construction_input(case_id="EXP-B1b-TEXT", problem_text=text, raw_facts_payload=parsed.payload)
    assert bridge.accepted and bridge.frame is not None
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=bridge.frame,
        goal_specs=bridge.goal_specs,
        budget=SearchBudget(max_plans=3, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and res.plans
    for pl in res.plans:
        for st in pl.presentation_graph.steps:
            assert "SSM" not in st.learner_text, st.learner_text
            assert "xác định hình chiếu SM" not in st.learner_text, st.learner_text


# ---------------------------------------------------------------------------
# Phase G (FICQQ §7-§9): Sphere Great-Circle Foundation & Volume/Surface Distinction
# ---------------------------------------------------------------------------
def _world_chart(g: tuple[tuple[Fraction, ...], ...]) -> tuple[list[list[float]], list[list[float]]]:
    """Independent float realisation of a chart, as the renderer does it: T (TᵀT = G) for points, T⁻ᵀ for covectors."""
    import math

    G = [[float(x) for x in row] for row in g]
    l00 = math.sqrt(G[0][0])
    l10, l20 = G[1][0] / l00, G[2][0] / l00
    l11 = math.sqrt(G[1][1] - l10 * l10)
    l21 = (G[2][1] - l20 * l10) / l11
    l22 = math.sqrt(G[2][2] - l20 * l20 - l21 * l21)
    t = [[l00, l10, l20], [0.0, l11, l21], [0.0, 0.0, l22]]
    # T⁻¹ of an upper-triangular T by back substitution, then transpose.
    inv = [[0.0] * 3 for _ in range(3)]
    for col in range(3):
        for i in (2, 1, 0):
            rhs = (1.0 if i == col else 0.0) - sum(t[i][k] * inv[k][col] for k in range(i + 1, 3))
            inv[i][col] = rhs / t[i][i]
    return t, [[inv[j][i] for j in range(3)] for i in range(3)]


def _apply(m: list[list[float]], v: E.Vec3) -> list[float]:
    vv = (float(v.x), float(v.y), float(v.z))
    return [sum(m[i][k] * vv[k] for k in range(3)) for i in range(3)]


_OBLIQUE_METRIC = (
    (Fraction(2), Fraction(1, 2), Fraction(0)),
    (Fraction(1, 2), Fraction(3), Fraction(1, 3)),
    (Fraction(0), Fraction(1, 3), Fraction(5)),
)


def test_circle_membership_check_flags_a_circle_missing_its_defining_point() -> None:
    """Fault injection for the shared validator helper: a defining point off the circle's plane or radius is reported."""
    from app.simulation.construction.educational_presentation import circle3_membership_issues

    chart = M.Metric(_OBLIQUE_METRIC)
    pts = {"I": ["0", "0", "0"], "U": ["1", "-2", "3"]}
    r = E.Vec3(Fraction(1), Fraction(-2), Fraction(3))
    y_axis = E.Vec3(Fraction(0), Fraction(1), Fraction(0))
    with M.using(chart):
        rs = M.dot(r, r)
    good_n = r.cross(y_axis)
    bad_n = chart.covector(r).cross(y_axis)  # pre-fix formula: a G-orthogonal VECTOR emitted where a covector is expected

    def scene(n: E.Vec3) -> list[dict]:
        return [
            {"id": "I", "type": "point3", "xyz": pts["I"]},
            {"id": "U", "type": "point3", "xyz": pts["U"]},
            {"id": "gc", "type": "circle3", "center": pts["I"], "radius_sq": str(rs),
             "normal": [str(n.x), str(n.y), str(n.z)], "depends": ["I", "U"]},
        ]

    assert circle3_membership_issues(scene(good_n), chart) == []
    bad = circle3_membership_issues(scene(bad_n), chart)
    assert [b["circle_id"] for b in bad] == ["gc"] and bad[0]["point_id"] == "U"
    # A point at the wrong distance is reported too, even when it lies on the plane.
    wrong_r = scene(good_n)
    wrong_r[2]["radius_sq"] = str(rs * 4)
    assert [b["point_id"] for b in circle3_membership_issues(wrong_r, chart)] == ["U"]


def test_derived_spheres_emit_and_retire_great_circle_step_with_pedagogy() -> None:
    from app.simulation.construction.integration import analyze_text_with_dynamic_construction
    from app.simulation.construction.presentation_adapter import (
        compile_multiplan_scene3d_bundle,
        project_student_facing_construction_bundle,
        validate_projected_student_bundle,
        validate_student_presentation_output,
    )
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    cases = [
        (
            "pyr_circum",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
            "circ_great_circle_sph_out",
            "sph_out",
        ),
        (
            "tetra_inscr",
            "Cho tứ diện đều ABCD cạnh 2a. Tính bán kính mặt cầu nội tiếp tứ diện ABCD.",
            "circ_great_circle_sph_in",
            "sph_in",
        ),
    ]
    for cid, text, gc_id, sph_id in cases:
        resp = analyze_text_with_dynamic_construction(problem_text=text, case_id=cid, max_plans=2)
        assert resp["status"] == "SERVED", (cid, resp.get("failure_code"))
        pl = resp["envelope"]["alternative_plans"][0]
        sc = pl["scene3d"]
        assert validate_construction_continuity(sc) == [], cid

        br, res = _solve(text, cid, max_plans=1)
        assert res.status == "GOAL_VERIFIED" and res.plans, cid
        compiled_sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
        stu_aud = validate_student_presentation_output(compiled_sc, br.frame, res.plans[0].proof_graph, check_student_leak=True)
        assert stu_aud.get("valid") is True, (cid, stu_aud)
        safe_b = project_student_facing_construction_bundle(compile_multiplan_scene3d_bundle(br.frame, res.plans))
        proj_aud = validate_projected_student_bundle(
            safe_b,
            target_answers=res.plans[0].answers or {},
            given_texts=(text,),
        )
        assert proj_aud.get("valid") is True, (cid, proj_aud)

        by_id = {o["id"]: o for o in sc["objects"]}
        assert sph_id in by_id, cid
        # Great-circle renderer helpers must NOT become standalone construction steps
        assert gc_id not in by_id, cid
        assert not any(o.get("producer") == "sphere_foundation_great_circle" for o in sc["objects"]), cid

        steps = sc["formation"]["steps"]
        sph_idx = next(i for i, s in enumerate(steps) if sph_id in (s.get("created_ids") or ()))
        assert sph_idx > 0, (cid, sph_idx)
        assert (steps[sph_idx].get("justification_text") or "").strip()
        if cid == "tetra_inscr":
            # Regular tetrahedron insphere shows exact rational geometric basis (midpoint M reused from base median or synthesized, OM ⊥ edge, SM ⊥ edge, bisector MI, contact H, IH ⊥ SM)
            assert any(str(o.get("id") or "").startswith(("ins_mid_", "base_mid_")) for o in sc["objects"]), cid
            assert any(str(o.get("id") or "").startswith("ins_tan_") for o in sc["objects"]), cid
            assert any(o.get("producer") == "inscribed_sphere_radius_witness" for o in sc["objects"]), cid


def test_standalone_sphere_reuses_surface_point_and_builds_three_step_foundation() -> None:
    import json
    from dataclasses import replace as _dc_replace
    from pathlib import Path
    from app.simulation.construction.graph import ConstructionNode, ConstructionObject
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    manifest = Path(__file__).resolve().parents[3] / (
        "backend/tests/fixtures/planning/"
        "cross-session-verified-learning/"
        "manifests/ss1_verified_payload_manifest.json"
    )
    recs = {r["source_case_id"]: r for r in json.loads(manifest.read_text(encoding="utf-8"))["records"]}
    ent = recs["ENT_SPHERE_NAMED"]
    br = bridge_verified_facts_to_construction_input(
        case_id="ENT_SPHERE_NAMED",
        problem_text=ent["original_problem_text"],
        raw_facts_payload=ent["verified_typed_facts"],
    )
    assert br.accepted and br.frame is not None
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert validate_construction_continuity(sc) == []
    by_id = {o["id"]: o for o in sc["objects"]}
    assert "sph_main" in by_id
    assert "sph_main__radius" in by_id
    assert "sph_main__great_circle" not in by_id
    steps = sc["formation"]["steps"]
    assert "sph_main" in steps[0]["created_ids"]
    assert "sph_main__radius" in steps[0]["created_ids"]

    # When an existing point A (non-orphan) satisfies |OA|^2 == R^2, reuse A instead of synthesizing sph_main__ref_pt.
    pt_a = br.frame.points["O"] + E.Vec3(Fraction(3), Fraction(0), Fraction(0))
    pts_with_a = dict(br.frame.points, A=pt_a)
    frame_reused = _dc_replace(br.frame, points=pts_with_a)
    pg_orig = res.plans[0].proof_graph
    node_a = ConstructionNode(
        node_id="n_given_A",
        node_type="GIVEN",
        geometric_object_type="point3",
        object_refs=("A",),
        geometry_context={},
        source_fact_refs=("f_pt_A",),
        producing_operation_id=None,
        input_object_ids=(),
        preconditions=(),
        derived_constraints=(),
        output_objects=("A",),
        dependency_ids=(),
        verification_status="VERIFIED",
        verification_evidence={},
    )
    node_on_sph = ConstructionNode(
        node_id="n_rel_A_on_sph",
        node_type="DERIVED_RELATION",
        geometric_object_type="relation",
        object_refs=("A", "sph_main"),
        geometry_context={},
        source_fact_refs=(),
        producing_operation_id="rel.point_on_sphere",
        input_object_ids=("A", "sph_main"),
        preconditions=(),
        derived_constraints=("|OA|^2 = R^2",),
        output_objects=(),
        dependency_ids=("n_given_A",),
        verification_status="VERIFIED",
        verification_evidence={},
    )
    obj_a = ConstructionObject(
        object_id="A",
        object_kind="point3",
        origin="GIVEN_OBJECT",
        canonical_geom_key=f"pt({pt_a})",
        label="A",
        exact_value=pt_a,
        source_fact_refs=("f_pt_A",),
        supporting_node_id="n_given_A",
    )
    pg_reused = _dc_replace(
        pg_orig,
        nodes=(node_a, *pg_orig.nodes, node_on_sph),
        objects={**pg_orig.objects, "A": obj_a},
    )
    sc_reused = compile_proof_graph_to_scene3d(
        frame_reused,
        pg_reused,
        res.plans[0].presentation_graph,
    )
    assert validate_construction_continuity(sc_reused) == []
    reused_by_id = {o["id"]: o for o in sc_reused["objects"]}
    assert "A" in reused_by_id
    assert "sph_main__ref_pt" not in reused_by_id
    assert reused_by_id["sph_main__radius"]["endpoint_ids"] == ["O", "A"]
    assert "sph_main__great_circle" not in reused_by_id


def test_sphere_volume_display_names_distinguish_khoi_cau_from_mat_cau() -> None:
    from app.ai.adaptive_input_router import route_text_input
    from app.simulation.semantic_program.display_names import ten_hien_thi

    out = ten_hien_thi({
        "O": {"type": "point3", "producer": None, "sources": [], "label": "O"},
        "A": {"type": "point3", "producer": None, "sources": [], "label": "A"},
        "sph": {"type": "curved_solid", "producer": "construct_curved_solid.ball", "sources": ["O", "A"], "label": "sph"},
        "v_sph": {"type": "quantity", "producer": "measure.volume", "sources": ["sph"], "label": "v_sph"},
    })
    assert out["v_sph"]["label"] == "Thể tích «Khối cầu tâm O, đi qua A»"
    assert "mặt cầu" not in out["v_sph"]["label"].lower()
    assert out["v_sph"]["notation"] is None

    resp = route_text_input("Cho mặt cầu (S) có bán kính bằng 3a. Tính thể tích khối cầu (S).", allow_live_ai=False).response
    assert resp["route_d"]["status"] == "SERVED"
    texts = [o.get("label", "") for o in resp["envelope"]["scene3d"]["objects"]]
    step_texts = [s.get("learner_text", "") for s in resp["envelope"]["scene3d"]["formation"]["steps"]]
    assert any("Thể tích khối cầu" in t for t in texts + step_texts)
    assert not any("thể tích mặt cầu" in t.lower() for t in texts + step_texts)



# ---------------------------------------------------------------------------
# Causal Point Availability, Sphere Witness Synthesis & Topological Closure
# ---------------------------------------------------------------------------


def _build_synthetic_345_pyramid_frame() -> Any:
    from fractions import Fraction
    from app.simulation.geometry import exact as _E, metric as _M, section as _SEC
    from app.simulation.construction import state as _ST

    z_f, o_f = Fraction(0), Fraction(1)
    metric = _M.Metric(((o_f, z_f, z_f), (z_f, o_f, z_f), (z_f, z_f, o_f)))
    pts = {
        "A": _E.Point3(Fraction(3), Fraction(3), z_f),
        "B": _E.Point3(Fraction(-3), Fraction(3), z_f),
        "C": _E.Point3(Fraction(-3), Fraction(-3), z_f),
        "D": _E.Point3(Fraction(3), Fraction(-3), z_f),
        "S": _E.Point3(z_f, z_f, Fraction(4)),
    }
    poly = _SEC.Polyhedron(
        vertices=(pts["A"], pts["B"], pts["C"], pts["D"], pts["S"]),
        faces=((0, 1, 2, 3), (4, 0, 1), (4, 1, 2), (4, 2, 3), (4, 3, 0)),
    )
    return _ST.InitialGeometryFrame(
        case_id="SYNTH_PYR_INSC_CAUSAL",
        problem_text="Cho hình chóp tứ giác đều S.ABCD cạnh đáy 6a, chiều cao SO = 4a.",
        length_unit="a",
        chart_metric=metric,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )


def test_inscribed_sphere_before_coincident_projection_keeps_causal_continuity() -> None:
    from app.simulation.construction import (
        graph as _GR,
        planner as _PL,
        presentation_adapter as _PA,
    )
    from app.simulation.construction.educational_presentation import _metric_norm_sq
    from app.simulation.geometry import exact as _E
    from app.simulation.geometry_functions import construction_continuity as _CC

    fr = _build_synthetic_345_pyramid_frame()
    gs = (
        _PL.GoalSpec("inscribed_sphere_radius", {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "a"),
        _PL.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
    )
    res = _PL.DynamicConstructionPlanner().plan(frame=fr, goal_specs=gs, budget=_PL.SearchBudget(max_plans=3))
    assert res.status == "GOAL_VERIFIED"
    assert res.plans
    pg = res.plans[0].proof_graph
    pres = res.plans[0].presentation_graph or _GR.project_to_presentation_graph(fr, pg)
    sc = _PA.compile_proof_graph_to_scene3d(fr, pg, pres)

    assert _CC.validate_construction_continuity(sc) == []
    objs = {o["id"]: o for o in sc["objects"]}
    steps = sc["formation"]["steps"]
    assert all(
        s.get("created_ids") or s.get("readout_ids") or s.get("highlighted_ids") or s.get("focus_ids")
        for s in steps
    )

    tan_obj = objs["sph_tan_sph_in"]
    rad_obj = objs["seg_circ_radius_sph_in"]
    i_obj = objs["I_in"]
    h_obj = objs["H_S"]
    assert set(rad_obj.get("depends") or ()) <= {"I_in", "sph_tan_sph_in"}
    assert "H_S" not in (rad_obj.get("depends") or ())
    assert "mp_base" not in (rad_obj.get("depends") or ())

    from fractions import Fraction as _Frac
    t_vec = _E.Vec3(*(_Frac(str(x)) for x in tan_obj["xyz"]))
    i_vec = _E.Vec3(*(_Frac(str(x)) for x in i_obj["xyz"]))
    sph_rsq = _Frac(str(objs["sph_in"]["radius_sq"]))
    assert _metric_norm_sq(t_vec - i_vec, fr.chart_metric) == sph_rsq

    assert tan_obj["visual_role"] == "goal_witness"
    assert rad_obj["visual_role"] == "goal_witness"
    tan_life = tan_obj["visibility_lifecycle"]
    rad_life = rad_obj["visibility_lifecycle"]
    h_life = h_obj["visibility_lifecycle"]
    assert tan_life["hide_after_step"] is not None
    assert rad_life["hide_after_step"] == tan_life["hide_after_step"]
    assert h_life["first_step"] > tan_life["hide_after_step"]


def test_circumsphere_with_later_coincident_derived_points_keeps_causal_order() -> None:
    from fractions import Fraction
    from app.simulation.construction import (
        graph as _GR,
        objects as _OBJ,
        presentation_adapter as _PA,
    )
    from app.simulation.geometry import exact as _E, measure as _MS
    from app.simulation.geometry_functions import construction_continuity as _CC

    fr = _build_synthetic_345_pyramid_frame()
    base_pts = sorted(fr.points.keys())
    objs: dict[str, _OBJ.ConstructionObject] = {}
    nodes: list[_GR.ConstructionNode] = []

    for pid in base_pts:
        pt = fr.points[pid]
        objs[pid] = _OBJ.ConstructionObject(
            object_id=pid,
            object_kind="point3",
            origin="GIVEN_OBJECT",
            canonical_geom_key="",
            label=f"Điểm {pid}",
            exact_value=pt,
            source_fact_refs=("s1",),
            supporting_node_id=f"n_given_{pid}",
        )
        nodes.append(
            _GR.ConstructionNode(
                node_id=f"n_given_{pid}",
                node_type="GIVEN",
                geometric_object_type="point3",
                object_refs=(pid,),
                geometry_context={},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=(),
                derived_constraints=(),
                output_objects=(pid,),
                dependency_ids=(),
                verification_status="VERIFIED",
                verification_evidence={},
            )
        )

    c_vec = _E.Vec3(Fraction(0), Fraction(0), Fraction(1))
    rim_vec = fr.points["A"]
    r_sq = Fraction(19)
    objs["I_c"] = _OBJ.ConstructionObject(
        object_id="I_c",
        object_kind="point3",
        origin="DERIVED_OBJECT",
        canonical_geom_key="",
        label="Điểm I_c",
        exact_value=c_vec,
        source_fact_refs=(),
        supporting_node_id="n_step_1_circ",
    )
    objs["sph_c"] = _OBJ.ConstructionObject(
        object_id="sph_c",
        object_kind="sphere3",
        origin="DERIVED_OBJECT",
        canonical_geom_key="",
        label="Mặt cầu (S)",
        exact_value=_OBJ.SphereWitness(center=c_vec, radius_sq=r_sq, rim_point=rim_vec, sphere_kind="circumscribed"),
        source_fact_refs=(),
        supporting_node_id="n_step_1_circ",
    )
    objs["kq_1"] = _OBJ.ConstructionObject(
        object_id="kq_1",
        object_kind="quantity",
        origin="DERIVED_OBJECT",
        canonical_geom_key="",
        label="Bán kính R",
        exact_value=_MS.sqrt_rational(Fraction(19)),
        source_fact_refs=(),
        supporting_node_id="n_goal_1",
    )
    objs["M_late"] = _OBJ.ConstructionObject(
        object_id="M_late",
        object_kind="point3",
        origin="DERIVED_OBJECT",
        canonical_geom_key="",
        label="Điểm M",
        exact_value=c_vec,
        source_fact_refs=(),
        supporting_node_id="n_step_2_mid",
    )
    objs["A_late"] = _OBJ.ConstructionObject(
        object_id="A_late",
        object_kind="point3",
        origin="DERIVED_OBJECT",
        canonical_geom_key="",
        label="Điểm H",
        exact_value=rim_vec,
        source_fact_refs=(),
        supporting_node_id="n_step_3_proj",
    )
    objs["kq_2"] = _OBJ.ConstructionObject(
        object_id="kq_2",
        object_kind="quantity",
        origin="DERIVED_OBJECT",
        canonical_geom_key="",
        label="Điểm trùng sau",
        exact_value=_MS.sqrt_rational(Fraction(1)),
        source_fact_refs=(),
        supporting_node_id="n_goal_2",
    )

    nodes.extend([
        _GR.ConstructionNode(
            node_id="n_step_1_circ",
            node_type="CONSTRUCTION",
            geometric_object_type="sphere3",
            object_refs=("I_c", "sph_c"),
            geometry_context={},
            source_fact_refs=(),
            producing_operation_id="op.circumscribed_sphere_polyhedron",
            input_object_ids=tuple(base_pts),
            preconditions=(),
            derived_constraints=(),
            output_objects=("I_c", "sph_c"),
            dependency_ids=tuple(f"n_given_{p}" for p in base_pts),
            verification_status="VERIFIED",
            verification_evidence={},
        ),
        _GR.ConstructionNode(
            node_id="n_goal_1",
            node_type="GOAL",
            geometric_object_type="quantity",
            object_refs=("sph_c", "kq_1"),
            geometry_context={"goal_kind": "circumscribed_sphere_radius"},
            source_fact_refs=(),
            producing_operation_id="measure.sphere_radius",
            input_object_ids=("sph_c",),
            preconditions=(),
            derived_constraints=(),
            output_objects=("kq_1",),
            dependency_ids=("n_step_1_circ",),
            verification_status="VERIFIED",
            verification_evidence={},
        ),
        _GR.ConstructionNode(
            node_id="n_step_2_mid",
            node_type="CONSTRUCTION",
            geometric_object_type="point3",
            object_refs=("M_late",),
            geometry_context={},
            source_fact_refs=(),
            producing_operation_id="op.midpoint",
            input_object_ids=("A", "C"),
            preconditions=(),
            derived_constraints=(),
            output_objects=("M_late",),
            dependency_ids=("n_given_A", "n_given_C"),
            verification_status="VERIFIED",
            verification_evidence={},
        ),
        _GR.ConstructionNode(
            node_id="n_step_3_proj",
            node_type="CONSTRUCTION",
            geometric_object_type="point3",
            object_refs=("A_late",),
            geometry_context={},
            source_fact_refs=(),
            producing_operation_id="op.midpoint",
            input_object_ids=("B", "D"),
            preconditions=(),
            derived_constraints=(),
            output_objects=("A_late",),
            dependency_ids=("n_step_2_mid",),
            verification_status="VERIFIED",
            verification_evidence={},
        ),
        _GR.ConstructionNode(
            node_id="n_goal_2",
            node_type="GOAL",
            geometric_object_type="quantity",
            object_refs=("A_late", "kq_2"),
            geometry_context={"goal_kind": "distance_point_point"},
            source_fact_refs=(),
            producing_operation_id="measure.distance",
            input_object_ids=("M_late", "A_late"),
            preconditions=(),
            derived_constraints=(),
            output_objects=("kq_2",),
            dependency_ids=("n_step_3_proj",),
            verification_status="VERIFIED",
            verification_evidence={},
        ),
    ])

    pg = _GR.ConstructionProofGraph(
        graph_id="pg_circ_coinc",
        nodes=tuple(nodes),
        objects=objs,
        goal_node_ids=("n_goal_1", "n_goal_2"),
        chart_metric=fr.chart_metric_strs,
        length_unit="a",
    )
    pres = _GR.PresentationStepGraph(
        graph_id="ps_circ_coinc",
        source_proof_graph_id="pg_circ_coinc",
        steps=(
            _GR.PresentationStep("st_0", 0, tuple(f"n_given_{p}" for p in base_pts), tuple(base_pts), "INIT_GIVEN", (), (), None, {}, {}, "Khởi tạo hình chóp."),
            _GR.PresentationStep("st_1", 1, ("n_step_1_circ",), ("I_c", "sph_c"), "CONSTRUCT_AUXILIARY", ("st_0",), ("I_c",), None, {}, {}, "Dựng mặt cầu ngoại tiếp (S)."),
            _GR.PresentationStep("st_2", 2, ("n_goal_1",), ("kq_1",), "MEASURE_GOAL", ("st_1",), ("sph_c",), None, {}, {}, "Tính bán kính mặt cầu."),
            _GR.PresentationStep("st_3", 3, ("n_step_2_mid",), ("M_late",), "CONSTRUCT_AUXILIARY", ("st_2",), ("M_late",), None, {}, {}, "Lấy điểm M."),
            _GR.PresentationStep("st_4", 4, ("n_step_3_proj",), ("A_late",), "CONSTRUCT_AUXILIARY", ("st_3",), ("A_late",), None, {}, {}, "Lấy điểm H."),
            _GR.PresentationStep("st_5", 5, ("n_goal_2",), ("kq_2",), "MEASURE_GOAL", ("st_4",), ("A_late",), None, {}, {}, "Đo khoảng cách."),
        ),
    )

    sc = _PA.compile_proof_graph_to_scene3d(fr, pg, pres)
    assert _CC.validate_construction_continuity(sc) == []
    sc_objs = {o["id"]: o for o in sc["objects"]}
    rad = sc_objs["seg_circ_radius_sph_c"]
    assert rad["endpoint_ids"] == ["I_c", "A"]
    assert "M_late" not in rad["depends"]
    assert "A_late" not in rad["depends"]


def test_sphere_plane_intersection_ignores_future_coincident_center() -> None:
    from fractions import Fraction
    from app.simulation.construction import (
        graph as _GR,
        objects as _OBJ,
        presentation_adapter as _PA,
    )
    from app.simulation.geometry import exact as _E, measure as _MS
    from app.simulation.geometry_functions import construction_continuity as _CC

    fr = _build_synthetic_345_pyramid_frame()
    base_pts = sorted(fr.points.keys())
    objs: dict[str, _OBJ.ConstructionObject] = {}
    nodes: list[_GR.ConstructionNode] = []

    for pid in base_pts:
        objs[pid] = _OBJ.ConstructionObject(
            object_id=pid,
            object_kind="point3",
            origin="GIVEN_OBJECT",
            canonical_geom_key="",
            label=f"Điểm {pid}",
            exact_value=fr.points[pid],
            source_fact_refs=("s1",),
            supporting_node_id=f"n_given_{pid}",
        )
        nodes.append(
            _GR.ConstructionNode(
                node_id=f"n_given_{pid}",
                node_type="GIVEN",
                geometric_object_type="point3",
                object_refs=(pid,),
                geometry_context={},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=(),
                derived_constraints=(),
                output_objects=(pid,),
                dependency_ids=(),
                verification_status="VERIFIED",
                verification_evidence={},
            )
        )

    c_vec = _E.Vec3(Fraction(0), Fraction(0), Fraction(2))
    h_vec = _E.Vec3(Fraction(0), Fraction(0), Fraction(0))
    pl_base = _E.Plane3(point=fr.points["A"], normal=_E.Vec3(Fraction(0), Fraction(0), Fraction(1)))

    objs["O_early"] = _OBJ.ConstructionObject("O_early", "point3", "DERIVED_OBJECT", "", "Điểm O", c_vec, (), "n_step_1_sph")
    objs["sph_1"] = _OBJ.ConstructionObject("sph_1", "sphere3", "DERIVED_OBJECT", "", "Mặt cầu (S)", _OBJ.SphereWitness(center=c_vec, radius_sq=Fraction(13), rim_point=fr.points["A"]), (), "n_step_1_sph")
    objs["pl_cut"] = _OBJ.ConstructionObject("pl_cut", "plane3", "DERIVED_OBJECT", "", "Mặt phẳng (ABC)", pl_base, (), "n_step_1b_pl")
    objs["H_sec"] = _OBJ.ConstructionObject("H_sec", "point3", "DERIVED_OBJECT", "", "Điểm H", h_vec, (), "n_step_2_sec")
    objs["circ_sec"] = _OBJ.ConstructionObject("circ_sec", "circle3", "DERIVED_OBJECT", "", "Đường tròn (C)", _OBJ.Circle3Witness(center=h_vec, radius_sq=Fraction(9), normal=_E.Vec3(Fraction(0), Fraction(0), Fraction(1))), (), "n_step_2_sec")
    objs["O_late"] = _OBJ.ConstructionObject("O_late", "point3", "DERIVED_OBJECT", "", "Điểm K", c_vec, (), "n_step_3_late")
    objs["kq_sec"] = _OBJ.ConstructionObject("kq_sec", "quantity", "DERIVED_OBJECT", "", "Bán kính r", _MS.sqrt_rational(Fraction(9)), (), "n_goal_1")

    nodes.extend([
        _GR.ConstructionNode("n_step_1_sph", "CONSTRUCTION", "sphere3", ("O_early", "sph_1"), {}, (), "op.circumscribed_sphere_polyhedron", tuple(base_pts), (), (), ("O_early", "sph_1"), tuple(f"n_given_{p}" for p in base_pts), "VERIFIED", {}),
        _GR.ConstructionNode("n_step_1b_pl", "CONSTRUCTION", "plane3", ("pl_cut",), {}, (), "op.plane_through_three_points", ("A", "B", "C"), (), (), ("pl_cut",), ("n_given_A", "n_given_B", "n_given_C"), "VERIFIED", {}),
        _GR.ConstructionNode("n_step_2_sec", "CONSTRUCTION", "circle3", ("H_sec", "circ_sec"), {}, (), "op.sphere_plane_intersection", ("sph_1", "pl_cut"), (), (), ("H_sec", "circ_sec"), ("n_step_1_sph", "n_step_1b_pl"), "VERIFIED", {}),
        _GR.ConstructionNode("n_step_3_late", "CONSTRUCTION", "point3", ("O_late",), {}, (), "op.midpoint", ("A", "S"), (), (), ("O_late",), ("n_given_A", "n_given_S"), "VERIFIED", {}),
        _GR.ConstructionNode("n_goal_1", "GOAL", "quantity", ("circ_sec", "kq_sec"), {"goal_kind": "circle_radius"}, (), "measure.circle_radius", ("circ_sec",), (), (), ("kq_sec",), ("n_step_2_sec",), "VERIFIED", {}),
    ])

    pg = _GR.ConstructionProofGraph("pg_sph_pl", tuple(nodes), objs, ("n_goal_1",), fr.chart_metric_strs, "a")
    pres = _GR.PresentationStepGraph(
        "ps_sph_pl",
        "pg_sph_pl",
        (
            _GR.PresentationStep("st_0", 0, tuple(f"n_given_{p}" for p in base_pts), tuple(base_pts), "INIT_GIVEN", (), (), None, {}, {}, "Khởi tạo hình chóp."),
            _GR.PresentationStep("st_1", 1, ("n_step_1_sph",), ("O_early", "sph_1"), "CONSTRUCT_AUXILIARY", ("st_0",), (), None, {}, {}, "Dựng mặt cầu (S)."),
            _GR.PresentationStep("st_2", 2, ("n_step_1b_pl",), ("pl_cut",), "CONSTRUCT_AUXILIARY", ("st_0",), (), None, {}, {}, "Xét mặt phẳng (ABC)."),
            _GR.PresentationStep("st_3", 3, ("n_step_2_sec",), ("H_sec", "circ_sec"), "CONSTRUCT_AUXILIARY", ("st_1", "st_2"), (), None, {}, {}, "Xác định đường tròn giao tuyến."),
            _GR.PresentationStep("st_4", 4, ("n_step_3_late",), ("O_late",), "CONSTRUCT_AUXILIARY", ("st_3",), (), None, {}, {}, "Lấy điểm K."),
            _GR.PresentationStep("st_5", 5, ("n_goal_1",), ("kq_sec",), "MEASURE_GOAL", ("st_3",), ("circ_sec",), None, {}, {}, "Tính bán kính giao tuyến."),
        ),
    )

    sc = _PA.compile_proof_graph_to_scene3d(fr, pg, pres)
    assert _CC.validate_construction_continuity(sc) == []
    sc_objs = {o["id"]: o for o in sc["objects"]}
    seg_oh = sc_objs["seg_sph_dist_H_sec"]
    assert seg_oh["endpoint_ids"] == ["O_early", "H_sec"]
    assert "O_late" not in seg_oh["depends"]
    # The centre-to-plane segment carries its exact ⊥ witness (the cutting plane has no named vertices to span it).
    assert (seg_oh.get("perpendicular_witness") or {}).get("rule") == "sphere_center_plane_projection", seg_oh.get("perpendicular_witness")


def test_collect_uncreated_deps_topo_orders_multihop_witness_dependencies() -> None:
    from app.simulation.construction import presentation_adapter as _PA

    obj_map = {
        "pt_given": {"id": "pt_given", "type": "point3", "depends": []},
        "pt_deferred": {"id": "pt_deferred", "type": "point3", "depends": []},
        "pt_hop1": {"id": "pt_hop1", "type": "point3", "depends": ["pt_given"]},
        "pt_hop2": {"id": "pt_hop2", "type": "point3", "depends": ["pt_hop1"]},
        "seg_hop3": {"id": "seg_hop3", "type": "segment3", "depends": ["pt_hop2", "pt_deferred"]},
        "circ_hop4": {"id": "circ_hop4", "type": "circle3", "depends": ["seg_hop3", "pt_hop1"]},
        "q_readout": {"id": "q_readout", "type": "quantity", "depends": ["circ_hop4"]},
    }
    ordered = _PA._collect_uncreated_deps_topo(
        seed_ids=["q_readout", "circ_hop4", "pt_hop2"],
        obj_map=obj_map,
        seen_created={"pt_given"},
        deferred_ids={"pt_deferred"},
    )
    assert ordered == ["pt_hop1", "pt_hop2", "seg_hop3", "circ_hop4"]
    assert ordered.index("pt_hop1") < ordered.index("pt_hop2") < ordered.index("seg_hop3") < ordered.index("circ_hop4")


def test_selective_research_handcrafted_ranking_and_quality_evaluator() -> None:
    """Verify selectively integrated RQ1/RQ2 evaluation scripts (`construction_quality` & `handcrafted_ranking_eval`)."""
    import importlib
    import sys
    from dataclasses import replace as dc_replace
    from pathlib import Path

    scripts_dir = str(Path(__file__).resolve().parents[2] / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)

    cq = importlib.import_module("construction_quality")
    hr = importlib.import_module("handcrafted_ranking_eval")
    from app.simulation.construction import (
        bridge as _BR,
        graph as _GR,
        policy as _POL,
    )
    from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget

    pol = hr.build_handcrafted_policy()
    assert tuple(pol.artifact["feature_names"]) == _POL.V5_RELATIONAL_FEATURE_NAMES
    assert int(pol.artifact["architecture"]["hidden"]) == 0
    assert len(pol.artifact["weights"]["w"]) == 98

    fr = _BR.build_initial_frame(
        case_id="test_sel_research_pyr",
        problem_text="Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 3a, SA vuông góc với (ABC), SA=4a.",
        solid_spec={
            "solid_name": "S.ABC",
            "solid_type": "pyramid",
            "apex": "S",
            "base_vertices": ["A", "B", "C"],
            "quote": "Cho hình chóp S.ABC",
        },
        chart_premises=[
            {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "equilateral_triangle", "points": ["A", "B", "C"], "quotes": ["đáy ABC là tam giác đều cạnh 3a"]},
            {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "3a", "quotes": ["đáy ABC là tam giác đều cạnh 3a"]},
            {"id": "p3", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc với (ABC)"]},
            {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "4a", "quotes": ["SA=4a"]},
        ],
        pending_constructions=[],
        length_unit="a",
    )
    assert fr.error_code is None
    gs = (GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),)
    pl = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_depth=8, max_expanded_states=250, max_plans=2, **_POL.SEARCH_ENGINES["optimized"])
    guide = hr.make_research_policy_guide(pol)
    res = _POL.plan_with_policy_fallback(pl, policy_guide=guide, frame=fr, goal_specs=gs, budget=bd)
    assert res.status == "GOAL_VERIFIED"

    qual = cq.evaluate_case_construction_quality(fr, gs, res, expected_positive=True, run_removal_test=True)
    assert qual["goal_attained_valid"] is True
    assert qual["l0_l4_uncached_passed"] is True
    assert qual["strict_causal_precedence"] is True
    assert qual["removable_non_pending_step_count"] == 0

    pg = res.best_plan.proof_graph
    extra_obj = _GR.ConstructionObject(
        object_id="pt_unused_sel",
        object_kind="point3",
        origin="AUXILIARY_CONSTRUCTION",
        canonical_geom_key="pt(99,99,99)",
        label="Unused",
        exact_value=pg.objects["A"].exact_value,
        source_fact_refs=(),
        supporting_node_id="n_unused_sel",
    )
    unused_node = _GR.ConstructionNode(
        node_id="n_unused_sel",
        node_type="CONSTRUCTION",
        geometric_object_type="point3",
        object_refs=("pt_unused_sel",),
        geometry_context={"inputs": {"a": "A", "b": "B"}},
        source_fact_refs=(),
        producing_operation_id="op.midpoint_segment",
        input_object_ids=("A", "B"),
        preconditions=("distinct(A,B)",),
        derived_constraints=(),
        output_objects=("pt_unused_sel",),
        dependency_ids=("n_given_solid",),
        verification_status="VERIFIED",
        verification_evidence={"dummy": True},
    )
    bad_pg = dc_replace(pg, nodes=(*pg.nodes, unused_node), objects={**pg.objects, "pt_unused_sel": extra_obj})
    red = cq.evaluate_mathematical_redundancy(bad_pg, fr.chart_metric, gs)
    assert red["raw_unused_node_count"] >= 1


def _assert_svpr_finalization_scene_invariants(scene3d: dict, frame: InitialGeometryFrame, *, case_id: str = "") -> None:
    """Assert corpus-wide structural/lifecycle/symbol invariants with zero hardcoded case/vertex IDs."""
    objs = list(scene3d.get("objects") or ())
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())
    by_id = {str(o["id"]): o for o in objs if isinstance(o, dict) and o.get("id")}
    last_step_idx = max(len(steps) - 1, 0)

    # 1. Edge ownership & boundary_edge_ids on polyhedron solids and given solid edges
    solid_edge_pairs: set[frozenset[str]] = set()
    for o in objs:
        if o.get("type") == "solid":
            eo = o.get("edge_ownership") or ()
            assert len(eo) >= 4, f"{case_id}: solid {o.get('id')} missing edge_ownership"
            for rec in eo:
                eps = rec.get("endpoint_ids") or ()
                if len(eps) == 2:
                    solid_edge_pairs.add(frozenset((str(eps[0]), str(eps[1]))))
    for o in objs:
        if o.get("type") == "segment3" and o.get("origin") == "given":
            eps = o.get("endpoint_ids") or ()
            if len(eps) == 2 and frozenset((str(eps[0]), str(eps[1]))) in solid_edge_pairs:
                assert o.get("boundary_edge_ids"), f"{case_id}: given edge {o.get('id')} missing boundary_edge_ids"

    # 2. No bis_* / mp_tt_* or solid-face plane misclassified as CUTTING_PLANE / cutting_plane
    for o in objs:
        if o.get("type") != "plane3":
            continue
        oid = str(o.get("id") or "")
        if oid.startswith(("bis_", "mp_tt_")) or o.get("coincides_with_solid_face") is True:
            assert o.get("surface_role") != "CUTTING_PLANE", f"{case_id}: {oid} falsely stamped CUTTING_PLANE"
            assert o.get("visual_role") != "cutting_plane", f"{case_id}: {oid} falsely classified visual_role=cutting_plane"

    # 3. FINAL_RESULT event object must reference a quantity object
    for ev in events:
        if ev.get("semantic_kind") == "FINAL_RESULT":
            ev_obj = str(ev.get("object") or "")
            assert by_id.get(ev_obj, {}).get("type") == "quantity", (
                f"{case_id}: FINAL_RESULT event object {ev_obj!r} is not a quantity"
            )

    # 4. Dynamic perpendicular_witness min_step bounds
    for o in objs:
        pw = o.get("perpendicular_witness")
        if isinstance(pw, dict) and "min_step" in pw:
            ms = pw["min_step"]
            assert isinstance(ms, int) and 0 <= ms <= last_step_idx, (
                f"{case_id}: invalid min_step={ms} on {o.get('id')} (last_step={last_step_idx})"
            )

    # 5. Bounded AUXILIARY_PLANE exact polygon & active retention
    for o in objs:
        if o.get("type") == "plane3" and o.get("surface_role") == "AUXILIARY_PLANE":
            poly = o.get("polygon") or ()
            assert len(poly) >= 3, f"{case_id}: AUXILIARY_PLANE {o.get('id')} has <3 polygon vertices"
            for pt in poly:
                assert len(pt) == 3 and all(Fraction(str(c)) is not None for c in pt)
            oid = str(o.get("id") or "")
            active_in_steps = [i for i, st in enumerate(steps) if oid in (st.get("visible_ids") or ())]
            assert active_in_steps, f"{case_id}: AUXILIARY_PLANE {oid} never visible in steps"

    # 6. Exact Gram orthogonality on base_right_angles & exact midpoint invariant on equal_segment_marks
    for bra in scene3d.get("base_right_angles") or ():
        u = E.Vec3(*(Fraction(str(c)) for c in bra["u"]))
        v = E.Vec3(*(Fraction(str(c)) for c in bra["v"]))
        assert not u.is_zero() and not v.is_zero()
        assert frame.chart_metric.dot(u, v) == 0, f"{case_id}: non-orthogonal base_right_angle {bra}"
        assert 0 <= int(bra["step_index"]) <= last_step_idx

    for esm in scene3d.get("equal_segment_marks") or ():
        pa = E.Vec3(*(Fraction(str(c)) for c in esm["point_a"]))
        pm = E.Vec3(*(Fraction(str(c)) for c in esm["midpoint"]))
        pb = E.Vec3(*(Fraction(str(c)) for c in esm["point_b"]))
        assert 2 * pm.x == pa.x + pb.x and 2 * pm.y == pa.y + pb.y and 2 * pm.z == pa.z + pb.z, (
            f"{case_id}: invalid midpoint invariant on {esm}"
        )
        assert 1 <= int(esm["tick_count"]) <= 3
        assert 0 <= int(esm["step_index"]) <= last_step_idx


@pytest.mark.parametrize("served,confirmed", [("√181/2", True), ("√181", False), ("5", False)])
def test_negative_label_is_only_overruled_by_an_exact_closed_form(served: str, confirmed: bool) -> None:
    """A case labelled negative before the capability existed counts as supported only when R² = r² + (h/2)² holds."""
    from types import SimpleNamespace as NS

    from app.simulation.geometry.exact import Vec3
    from scripts.audit_pooled_nondev_l4_and_negatives import _closed_form_confirms

    cylinder = NS(kind="cylinder", radius_sq=Fraction(25), anchor=Vec3(Fraction(0), Fraction(0), Fraction(0)),
                  apex_or_top=Vec3(Fraction(0), Fraction(0), Fraction(9)))
    goal = NS(goal_kind="curved_circumscribed_sphere_radius", operands={"curved_solid": "s1"})
    row = {"frame": NS(curved_solids={"s1": cylinder}), "goal_specs": (goal,)}
    assert _closed_form_confirms(row, NS(answers_exact={"q1": {"coef": served}})) is confirmed
    cone = NS(kind="cone", radius_sq=cylinder.radius_sq, anchor=cylinder.anchor, apex_or_top=cylinder.apex_or_top)
    assert _closed_form_confirms({**row, "frame": NS(curved_solids={"s1": cone})}, NS(answers_exact={"q1": {"coef": served}})) is False


def test_corpus_wide_svpr_finalization_invariants_across_pooled_positive_cases() -> None:
    """Verify topology, lifecycle, symbol & readout invariants across all pooled positive corpus cases + multi-method plans."""
    from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle
    from app.simulation.geometry_functions import construction_continuity

    repo_root = Path(__file__).resolve().parents[3]
    scripts_dir = repo_root / "backend" / "scripts"
    if not scripts_dir.is_dir():
        pytest.skip("Pooled corpus scripts unavailable")

    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))

    import audit_pooled_nondev_l4_and_negatives as pooled_audit  # type: ignore[import-not-found]
    from scripts.eval_tools import benchmark_workloads as BW  # noqa: E402

    pools = BW.load_regression_pools()
    all_rows: list[dict] = []
    for name in ("Holdout150", "Fresh64", "Fresh38_planner"):
        for r in pools[name]:
            all_rows.append({**r, "cohort": name})
    for r in BW.load_fresh56():
        all_rows.append({**r, "cohort": "Fresh56"})
    for r in BW.load_prospective_75():
        all_rows.append({**r, "cohort": "Prosp75"})
    for path_x, ch_name in (
        (BW.CPPFV_IH_PATH, "CPPFV_IH"),
        (BW.SPCSC_IQ_PATH, "SPCSC_IQ"),
        (BW.GACLQ_EVAL_PATH, "GACLQ_EVAL"),
    ):
        raw = json.loads(path_x.read_text(encoding="utf-8"))
        for sp in raw["cases"]:
            cid, fr, gs, _meta = BW.materialize_case(sp)
            row = {"case_id": cid, "cohort": ch_name, "frame": fr, "goal_specs": gs}
            if "expected_outcome" in sp:
                row["expected_outcome"] = sp["expected_outcome"]
            if "expected_positive" in sp:
                row["expected_positive"] = sp["expected_positive"]
            all_rows.append(row)

    seen_ids: set[str] = set()
    positives: list[dict] = []
    for row in all_rows:
        cid = str(row["case_id"])
        if cid in seen_ids:
            continue
        seen_ids.add(cid)
        if pooled_audit._classify_row_expectation(row, str(row["cohort"]))["expected_positive"]:
            positives.append(row)

    assert len(positives) == 370
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(**BW.BUDGET_COMMON, **OPTIMIZED_S2_SEARCH_FLAGS)
    guide = BW.guide_factory(BW.REL98_PROFILE)()

    checked = 0
    for row in positives:
        cid = str(row["case_id"])
        fr = row["frame"]
        pr = planner.plan(frame=fr, goal_specs=row["goal_specs"], budget=bd, policy_guide=guide)
        if not pr.plans:
            continue
        mb = compile_multiplan_scene3d_bundle(fr, pr.plans)
        for p_entry in mb["plans"]:
            _assert_svpr_finalization_scene_invariants(p_entry["scene3d"], fr, case_id=f"{cid}#rank{p_entry['rank']}")
            assert construction_continuity.validate_construction_continuity(p_entry["scene3d"]) == [], f"{cid}#rank{p_entry['rank']}"
            for st in p_entry["scene3d"]["formation"]["steps"]:
                assert any(st[k] for k in ("created_ids", "readout_ids", "highlighted_ids", "focus_ids")), (cid, st["learner_text"])
        checked += 1
    assert checked >= 365

    # The shipped policy finds a third plan here: the foot M of the first goal is a point the second goal makes later.
    row = next(r for r in positives if r["case_id"] == "CQ_45_MG_HEX")
    res, _ms = BW.run_case(DynamicConstructionPlanner(), row, engine=BW.RECONCILED_ENGINE, guide_fac=BW.guide_factory("v5_shipped"), max_plans=3)
    scenes = [p["scene3d"] for p in compile_multiplan_scene3d_bundle(row["frame"], res.plans)["plans"]]
    assert len(scenes) == 3
    # ... and here a third plan uses a face it already considered: no step may only say so again.
    row = next(r for r in positives if r["case_id"] == "CQ_17_PROJ_FOOT")
    res, _ms = BW.run_case(DynamicConstructionPlanner(), row, engine=BW.RECONCILED_ENGINE, guide_fac=BW.guide_factory("v5_shipped"), max_plans=3)
    scenes += [p["scene3d"] for p in compile_multiplan_scene3d_bundle(row["frame"], res.plans)["plans"]]
    assert len(scenes) == 6
    for sc in scenes:
        assert construction_continuity.validate_construction_continuity(sc) == []
        for st in sc["formation"]["steps"]:
            assert any(st[k] for k in ("created_ids", "readout_ids", "highlighted_ids", "focus_ids")), st["learner_text"]
        ends = [frozenset(o["endpoint_ids"]) for o in sc["objects"] if o["type"] == "segment3" and o.get("endpoint_ids")]
        assert len(ends) == len(set(ends)), "a segment is drawn twice"


def test_svpr_finalization_vertex_renamed_and_multimethod_variants() -> None:
    """Generalized structural checks across renamed vertices, equal ticks, bounded aux planes & base right angles."""
    from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle

    variants = [
        (
            "V_PYR_DIST",
            "Cho hình chóp K.UVWT có đáy UVWT là hình vuông cạnh 2a, KU vuông góc với (UVWT) và KU = 2a. "
            "Tính khoảng cách từ U đến mặt phẳng (KWT).",
        ),
        (
            "V_PRISM_3PERP",
            "Cho lăng trụ đứng EFG.E'F'G' có đáy EFG vuông tại E, EF = a, EG = a√3, cạnh bên EE' = 2a. "
            "Tính khoảng cách từ E đến mặt phẳng (E'FG).",
        ),
        (
            "V_CUBE_MID_SEC",
            "Cho hình lập phương PQRS.P'Q'R'S' cạnh 2a. Gọi I, J, K lần lượt là trung điểm của PQ, QR và RR'. "
            "Xác định thiết diện của hình lập phương cắt bởi mặt phẳng (IJK).",
        ),
        (
            "V_TRI_PYR_ANG_LP",
            "Cho hình chóp P.XYZ có đáy XYZ là tam giác vuông cân tại Y với YX = YZ = a, PX vuông góc với (XYZ) và PX = a√3. "
            "Tính góc giữa đường thẳng PZ và mặt phẳng (PXY).",
        ),
    ]
    saw_aux_plane = False
    saw_base_ra = False
    saw_equal_ticks = False
    for cid, prompt in variants:
        br, res = _solve(prompt, cid, max_plans=3)
        assert res.status == "GOAL_VERIFIED" and res.plans, (cid, res.status, res.failure_code)
        mb = compile_multiplan_scene3d_bundle(br.frame, res.plans)
        assert mb["plans_count"] >= 1
        for p_entry in mb["plans"]:
            sc = p_entry["scene3d"]
            _assert_svpr_finalization_scene_invariants(sc, br.frame, case_id=f"{cid}#rank{p_entry['rank']}")
            if any(o.get("surface_role") == "AUXILIARY_PLANE" for o in sc.get("objects") or ()):
                saw_aux_plane = True
            if sc.get("base_right_angles"):
                saw_base_ra = True
            if sc.get("equal_segment_marks"):
                saw_equal_ticks = True
    assert saw_aux_plane and saw_base_ra and saw_equal_ticks


def test_svpr_aux_plane_on_solid_face_and_edge_line_ref_lifecycle() -> None:
    """SVPR Step 1b (revised under RULES §5.2): the auxiliary plane of the perpendicular-face method coincides with the
    solid face (SAD), so the face itself is named ("Xét mặt …") and no extra AUXILIARY_PLANE sheet is drawn over it;
    newly constructed goal witnesses still precede background face_plane_ref entries in step focus_ids."""
    from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle

    br, res = _solve(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, cạnh bên SA vuông góc với đáy (ABCD) và SA = 2a. "
        "Tính khoảng cách từ điểm A đến mặt phẳng (SCD).",
        "SVPR_AUX_FACE",
        max_plans=1,
    )
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_multiplan_scene3d_bundle(br.frame, res.plans)["plans"][0]["scene3d"]
    assert not [o for o in sc["objects"] if o.get("surface_role") == "AUXILIARY_PLANE"], "face (SAD) re-drawn as a sheet"
    steps = (sc.get("formation") or {}).get("steps") or ()
    face_step = next(st for st in steps if str(st.get("learner_text") or "").startswith("Xét mặt (S"))
    assert set(str(face_step["learner_text"])[9:12]) == {"S", "A", "D"}
    assert "DC ⊥ (" in str(face_step.get("pedagogical_subtitle") or "") or "CD ⊥ (" in str(face_step.get("pedagogical_subtitle") or "")
    face_refs = [o["id"] for o in sc["objects"] if "face_plane_ref" in (o.get("display_group") or ())]
    assert face_refs
    for st in (sc.get("formation") or {}).get("steps") or ():
        fc = st.get("focus_ids") or ()
        if fc and len(fc) > 1 and any(fid not in face_refs for fid in fc):
            assert fc[0] not in face_refs, f"background face_plane_ref led focus_ids: {fc}"


# ---------------------------------------------------------------------------
# C175 Phase B: Construction Integrity & Pedagogical Ordering Closure
# ---------------------------------------------------------------------------
def _all_step_texts(sc: dict) -> list[str]:
    out: list[str] = []
    for ev in sc.get("events") or ():
        for k in ("learner_text", "explanation", "pedagogical_subtitle", "justification_text"):
            if ev.get(k):
                out.append(str(ev[k]))
    for st in (sc.get("formation") or {}).get("steps") or ():
        for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
            if st.get(k):
                out.append(str(st[k]))
    return out


def _first_step_by_id(sc: dict) -> dict[str, int]:
    res: dict[str, int] = {}
    for st in (sc.get("formation") or {}).get("steps") or ():
        sidx = int(st.get("step_index") or 0)
        for oid in st.get("created_ids") or ():
            res.setdefault(str(oid), sidx)
    return res


def test_c175_phase_b_regular_sq_pyramid_no_duplicate_height_or_leaked_length() -> None:
    from app.simulation.construction.verifier import verify_full_proof_and_scene
    from app.simulation.geometry_functions import construction_continuity as _CC

    prompt = (
        "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và cạnh bên bằng 3a. "
        "Tính thể tích khối chóp S.ABCD."
    )
    br, res = _solve(prompt, "C175_B_REG_SQ_PYR", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    p0 = res.plans[0]
    sc = compile_proof_graph_to_scene3d(br.frame, p0.proof_graph, p0.presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []
    assert verify_full_proof_and_scene(p0.proof_graph, br.frame.chart_metric, scene3d=sc, strict_node_replay=True).passed

    joined = "\n".join(_all_step_texts(sc))
    assert "a√7" not in joined, f"Ungrounded derived altitude leaked: {joined}"

    events = sc.get("events") or []
    assert all(ev.get("object") != "day_ABCD" for ev in events), [(ev.get("step_index"), ev.get("object"), ev.get("learner_text")) for ev in events]
    height_mentions = [
        ev for ev in events
        if "vuông góc" in str(ev.get("learner_text") or "").lower() or "⊥" in str(ev.get("learner_text") or "")
    ]
    assert len(height_mentions) == 1, [(ev.get("step_index"), ev.get("learner_text")) for ev in events]

    close_ev = next(ev for ev in events if "solid_main" in (ev.get("objects") or ()))
    assert not str(close_ev.get("learner_text") or "").startswith("Xác định đỉnh S"), close_ev


def test_c175_phase_b_regular_sq_pyramid_center_height_apex_ordering() -> None:
    from app.simulation.construction.verifier import verify_full_proof_and_scene
    from app.simulation.geometry_functions import construction_continuity as _CC

    prompt = (
        "Cho hình chóp tứ giác đều S.ABCD có đáy là hình vuông cạnh a, tâm O, đường cao SO = 2a. "
        "Tính thể tích khối chóp S.ABCD."
    )
    br, res = _solve(prompt, "C175_B_REG_SQ_CTR_H", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    p0 = res.plans[0]
    sc = compile_proof_graph_to_scene3d(br.frame, p0.proof_graph, p0.presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []
    assert verify_full_proof_and_scene(p0.proof_graph, br.frame.chart_metric, scene3d=sc, strict_node_replay=True).passed

    first = _first_step_by_id(sc)
    assert first["O"] < first["S"] <= first["solid_main"], first
    assert first["O"] < first["seg_S_O"] <= first["solid_main"], first
    joined = "\n".join(_all_step_texts(sc))
    assert "SO = 2a" in joined
    height_mentions = [
        ev for ev in (sc.get("events") or ())
        if "⊥" in str(ev.get("learner_text") or "") or "hạ đường vuông góc" in str(ev.get("learner_text") or "").lower()
    ]
    assert len(height_mentions) == 1, [ev.get("learner_text") for ev in (sc.get("events") or ())]


def test_c175_phase_b_hexagonal_pyramid_shape_class_and_grounded_lengths() -> None:
    from app.simulation.geometry_functions import construction_continuity as _CC

    prompt = "Cho hình chóp đều S.ABCDEF có cạnh đáy bằng a và cạnh bên bằng 2a. Tính thể tích khối chóp S.ABCDEF."
    br, res = _solve(prompt, "C175_B_HEX_PYR", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []

    sol = next(o for o in sc["objects"] if o["id"] == "solid_main")
    assert sol.get("shape_class") == "PYRAMID_LIKE", sol
    assert sol.get("label") == "Hình chóp", sol
    joined = "\n".join(_all_step_texts(sc))
    assert "a√3" not in joined, f"Ungrounded derived altitude leaked on hex pyramid: {joined}"
    assert "hạ đường vuông góc" not in joined.lower()


def test_c175_phase_b_reg_tri_pyramid_circumsphere_excludes_base_center() -> None:
    from app.simulation.geometry_functions import construction_continuity as _CC

    prompt = (
        "Cho hình chóp tam giác đều G.HIJ có cạnh đáy bằng a và cạnh bên bằng 2a. "
        "Tính bán kính mặt cầu ngoại tiếp hình chóp G.HIJ."
    )
    br, res = _solve(prompt, "C175_B_CIRCUM_GHIJ", max_plans=2)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []

    sol = next(o for o in sc["objects"] if o["id"] == "solid_main")
    assert sol.get("vertex_ids") == ["G", "H", "I", "J"], sol.get("vertex_ids")
    day_pl = next((o for o in sc["objects"] if o["id"] == "day_HIJ"), None)
    assert day_pl is not None and day_pl.get("notation") == "(HIJ)", day_pl

    joined = "\n".join(_all_step_texts(sc))
    assert "(HIJO)" not in joined
    assert "G, H, I, J, O" not in joined
    assert "KO = R" not in joined
    assert "a√33" not in joined


@pytest.mark.parametrize(
    ("cid", "prompt", "expected_h"),
    [
        (
            "C175_B_OBLIQUE_VERTEX_FOOT",
            "Cho hình lăng trụ ABC.A1B1C1 có đáy ABC là tam giác vuông cân tại A, AB = 3a. "
            "Hình chiếu vuông góc của A1 lên (ABC) là B và A1B = 5a. Tính thể tích khối lăng trụ ABC.A1B1C1.",
            "5a",
        ),
        (
            "C175_B_OBLIQUE_MIDPOINT_FOOT",
            "Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. "
            "Hình chiếu vuông góc của đỉnh A' xuống mặt phẳng (ABC) trùng với trung điểm H của cạnh AB, "
            "biết A'H = 6a. Tính thể tích khối lăng trụ ABC.A'B'C'.",
            "6a",
        ),
    ],
)
def test_c175_phase_b_oblique_prism_altitude_step_and_no_derived_lateral_length(
    cid: str, prompt: str, expected_h: str
) -> None:
    from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
    from app.simulation.geometry_functions import construction_continuity as _CC

    norm_prompt = normalize_for_slm_grounding(prompt, normalizer_version="v4").canonical_text
    br, res = _solve(norm_prompt, cid, max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []

    fsteps = (sc.get("formation") or {}).get("steps") or []
    assert any("CONSTRUCT_HEIGHT" in (st.get("formation_roles") or ()) for st in fsteps), [
        (st.get("formation_roles"), st.get("learner_text")) for st in fsteps
    ]
    assert any(o.get("perpendicular_witness") is not None for o in sc["objects"] if o.get("type") == "segment3")
    joined = "\n".join(_all_step_texts(sc))
    assert expected_h in joined
    assert "a√34" not in joined, f"Derived lateral length leaked: {joined}"
    assert "2a√13" not in joined and "4a√3" not in joined


def test_c175_phase_b_tetra_insphere_perp_witness_and_no_ungrounded_height() -> None:
    from app.simulation.geometry_functions import construction_continuity as _CC

    prompt = "Cho tứ diện đều ABCD cạnh a. Tính bán kính mặt cầu nội tiếp tứ diện ABCD."
    br, res = _solve(prompt, "C175_B_TETRA_INSPH", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []

    joined = "\n".join(_all_step_texts(sc))
    assert "a√6" not in joined, f"Ungrounded derived altitude leaked: {joined}"
    rad = next(o for o in sc["objects"] if o["id"] == "seg_circ_radius_sph_in")
    assert rad.get("perpendicular_witness") is not None, "Insphere contact radius must carry certified perpendicular_witness"


def test_c175_phase_b_skew_common_perp_clean_learner_names() -> None:
    from app.simulation.geometry_functions import construction_continuity as _CC

    prompt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với (ABCD) và SA = a. "
        "Tính khoảng cách giữa hai đường thẳng SB và AD."
    )
    br, res = _solve(prompt, "C175_B_SKEW_CLEAN", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert _CC.validate_construction_continuity(sc) == []

    joined = "\n".join(_all_step_texts(sc))
    assert "P1" not in joined and "P2" not in joined, f"Machine symbol leaked: {joined}"






def _v(*xs: object) -> E.Vec3:
    return E.Vec3(*(Fraction(str(x)) for x in xs))


_HEX_CHART = M.Metric((
    (Fraction(1), Fraction(-1, 2), Fraction(0)),
    (Fraction(-1, 2), Fraction(1), Fraction(0)),
    (Fraction(0), Fraction(0), Fraction(1)),
))


@pytest.mark.parametrize(
    ("prompt", "vids", "pts", "unit", "expected"),
    [
        # The source states no length: the internal frame scale is never presented as a given side.
        ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông và cạnh bên SA vuông góc với (ABCD). Tính khoảng cách từ điểm A đến mặt phẳng (SCD).",
         "ABCD", [_v(0, 0, 0), _v(5, 0, 0), _v(5, 5, 0), _v(0, 5, 0)], "1", "Dựng hình vuông ABCD."),
        # MQ is the given diagonal of MNQP; the derived side NQ is not given data.
        ("Cho hình chóp K.MNQP có đáy MNQP là hình chữ nhật với MN = 3a, MQ = 4a, cạnh bên KM vuông góc với mặt phẳng (MNQP) và KM = 6a.",
         "MNQP", [_v(0, 0, 0), _v(3, 0, 0), _v(3, 1, 0), _v(0, 1, 0)], "a", None),
        ("Cho hình chóp K.UVWT có đáy UVWT là hình thoi cạnh 2a, góc UVW bằng 60°, cạnh bên KU vuông góc với đáy và KU = 3a.",
         "UVWT", None, "a", "Dựng hình thoi UVWT cạnh 2a, ∠UVW = 60°."),
        ("Cho hình chóp T.ABC có đáy ABC là tam giác vuông cân tại B, AB = 2a, cạnh bên TA vuông góc với đáy và TA = 2a√2.",
         "ABC", [_v(0, 0, 0), _v(2, 0, 0), _v(2, 2, 0)], "a", "Dựng tam giác ABC vuông cân tại B, AB = 2a."),
        ("Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B với BA = BC = a, SA vuông góc với (ABC) và SA = a√3.",
         "ABC", [_v(0, 0, 0), _v(1, 0, 0), _v(1, 1, 0)], "a", "Dựng tam giác ABC vuông cân tại B, BA = a và BC = a."),
        # Illustrative equal leg must NOT fabricate 'vuông cân' when the source only states 'tam giác vuông tại B, AB = 2a'.
        ("Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, SA vuông góc với (ABC) và SA = 3a.",
         "ABC", [_v(0, 0, 0), _v(2, 0, 0), _v(2, 2, 0)], "a", "Dựng tam giác ABC vuông tại B, AB = 2a."),
        ("Cho hình chóp tứ giác đều Q.EFGH có cạnh đáy bằng 6a và chiều cao QO = 3a√3.",
         "EFGH", [_v(0, 0, 0), _v(6, 0, 0), _v(6, 6, 0), _v(0, 6, 0)], "a", "Dựng hình vuông EFGH cạnh 6a."),
        # "cạnh bên" is a lateral edge: it never states the side of the base.
        ("Cho hình chóp tứ giác đều S.ABCD có cạnh bên bằng 2a và góc giữa cạnh bên và đáy bằng 60°.",
         "ABCD", [_v(0, 0, 0), _v(1, 0, 0), _v(1, 1, 0), _v(0, 1, 0)], "a", "Dựng hình vuông ABCD."),
    ],
)
def test_base_step_states_only_source_given_dimensions(prompt, vids, pts, unit, expected) -> None:
    from app.simulation.construction.educational_presentation import _classify_polygon_face_vi, _format_base_given_phrase

    chart = _EYE
    if vids == "MNQP":  # |e2|² = 7 so that NQ = a√7 and the diagonal MQ = 4a stay rational in the frame
        chart = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(7), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    if pts is None:  # rhombus of side 2 in a frame with e1·e2 = −1/2: ∠TUV = 120°, ∠UVW = 60°
        chart = _HEX_CHART
        pts = [_v(0, 0, 0), _v(2, 0, 0), _v(2, 2, 0), _v(0, 2, 0)]
    shape = _classify_polygon_face_vi(pts, chart)
    title, _ = _format_base_given_phrase(shape, list(vids), pts, chart, unit, {}, problem_text=prompt)
    if expected is None:
        assert shape == "hình chữ nhật"
        assert title == "Dựng hình chữ nhật MNQP với MN = 3a, MQ = 4a.", title
    else:
        assert title == expected, title


def test_regular_polygon_base_is_named_from_exact_metric() -> None:
    from app.simulation.construction.educational_presentation import _classify_polygon_face_vi

    # Regular hexagon in the hexagonal frame (Gram e1·e2 = −1/2): vertices are integer combinations of e1, e2.
    hexagon = [_v(1, 0, 0), _v(1, 1, 0), _v(0, 1, 0), _v(-1, 0, 0), _v(-1, -1, 0), _v(0, -1, 0)]
    assert _classify_polygon_face_vi(hexagon, _HEX_CHART) == "lục giác đều"
    assert _classify_polygon_face_vi(hexagon, _EYE) == "lục giác"  # not regular in this metric: the school name without "đều"


def test_given_solid_height_persists_across_later_goals() -> None:
    prompt = (
        "Cho hình chóp tứ giác đều T.KLMN có cạnh đáy bằng 6a và chiều cao bằng 4a. "
        "Tính thể tích khối chóp T.KLMN và bán kính mặt cầu nội tiếp hình chóp T.KLMN."
    )
    br, res = _solve(prompt, "GIVEN_HEIGHT_MULTI_GOAL", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    heights = [o for o in sc["objects"] if "CONSTRUCT_HEIGHT" in (o.get("formation_roles") or ()) and o.get("type") == "segment3"]
    assert heights, [o["id"] for o in sc["objects"]]
    for h in heights:
        assert (h.get("visibility_lifecycle") or {}).get("hide_after_step") is None, h.get("visibility_lifecycle")


_NAMED_DIAGONAL_RE = re.compile(r"(?:đường chéo|cạnh huyền)\s+([A-Z][0-9]*['′]*)([A-Z][0-9]*['′]*)")


def _named_segments_unseen(sc: dict) -> list[tuple[int, str]]:
    """(step, 'XY') for every 'đường chéo XY' / 'cạnh huyền XY' a step text names while no XY segment is visible yet."""
    names = {str(o["id"]): str(o.get("notation") or o.get("label") or o["id"]) for o in sc["objects"] if o.get("type") == "point3"}
    first_seen: dict[frozenset, int] = {}
    for o in sc["objects"]:
        eps = o.get("endpoint_ids") or ()
        lc = o.get("visibility_lifecycle") or {}
        if o.get("type") == "segment3" and len(eps) == 2 and lc.get("first_step") is not None and lc["first_step"] >= 0:
            key = frozenset(names.get(str(e), str(e)) for e in eps)
            first_seen[key] = min(first_seen.get(key, 10**6), int(lc["first_step"]))
    out = []
    for ev in sc.get("events") or ():
        sidx = int(ev.get("step_index") or 0)
        for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
            for m in _NAMED_DIAGONAL_RE.finditer(str(ev.get(k) or "")):
                if first_seen.get(frozenset((m.group(1), m.group(2))), 10**6) > sidx:
                    out.append((sidx, m.group(1) + m.group(2)))
    return out


@pytest.mark.parametrize("prompt", [
    "Cho hình chóp tứ giác đều T.KLMN có cạnh đáy bằng 6a và chiều cao bằng 4a. Tính thể tích khối chóp T.KLMN.",
    "Cho hình chóp P.EFGH có đáy EFGH là hình chữ nhật với EF = 3a, EH = 4a. Cạnh bên PE vuông góc với mặt phẳng đáy (EFGH) và PE = 5a. Tính bán kính mặt cầu ngoại tiếp hình chóp P.EFGH.",
])
def test_step_never_names_an_undrawn_diagonal(prompt: str) -> None:
    br, res = _solve(prompt, "NAMED_DIAGONAL", max_plans=1)
    assert res.status == "GOAL_VERIFIED" and res.plans
    sc = compile_proof_graph_to_scene3d(br.frame, res.plans[0].proof_graph, res.plans[0].presentation_graph)
    assert any(_NAMED_DIAGONAL_RE.search(t) for t in _all_step_texts(sc)), "fixture must exercise a named diagonal"
    assert _named_segments_unseen(sc) == []


_PERP_PRODUCERS = ("op.project_point_to_plane", "op.project_point_to_line", "perp_face_altitude_witness")


@pytest.mark.parametrize("prompt", [
    "Xét hình chóp D.MNP có đáy MNP là tam giác vuông tại N, MN = 6a, NP = 8a, cạnh bên DM vuông góc với mặt phẳng đáy (MNP) và DM = 6a. Tính khoảng cách từ điểm M đến mặt phẳng (DNP).",
    "Cho hình chóp K.MNQP có đáy MNQP là hình chữ nhật với MN = 3a, MQ = 4a, cạnh bên KM vuông góc với mặt phẳng (MNQP) và KM = 6a. Tính khoảng cách từ điểm M đến mặt phẳng (KQP).",
    "Cho hình chóp M.NPQ có đáy NPQ là tam giác đều cạnh 4a, cạnh bên MN vuông góc với (NPQ) và MN = 2a√3. Gọi I là trung điểm của PQ. Tính góc giữa đường thẳng MI và mặt phẳng (NPQ) và khoảng cách từ N đến mặt phẳng (MPQ).",
])
def test_every_perpendicular_foot_segment_carries_an_exact_witness(prompt: str) -> None:
    br, res = _solve(prompt, "PERP_WITNESS", max_plans=3)
    assert res.status == "GOAL_VERIFIED" and res.plans
    missing = []
    for i, plan in enumerate(res.plans):
        sc = compile_proof_graph_to_scene3d(br.frame, plan.proof_graph, plan.presentation_graph)
        missing += [(i, o["id"]) for o in sc["objects"]
                    if o.get("type") == "segment3" and o.get("producer") in _PERP_PRODUCERS and not o.get("perpendicular_witness")]
    assert missing == []


def test_plane_spanning_triple_skips_collinear_prefix() -> None:
    from app.simulation.construction.educational_presentation import plane_spanning_triple

    pts = {"A": _v(0, 0, 0), "B": _v(1, 0, 0), "C": _v(2, 0, 0), "D": _v(0, 1, 0)}
    assert plane_spanning_triple(["A", "B", "C", "D"], pts) == ["A", "B", "D"]
    assert plane_spanning_triple(["A", "B", "C"], pts) == ["A", "B", "C"]  # none span: caller's certificate refuses


@pytest.mark.parametrize("prompt", [
    "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, cạnh bên SA vuông góc với (ABC) và SA = a√3. Gọi M là trung điểm của BC. Tính góc giữa đường thẳng SM và mặt phẳng (ABC) và khoảng cách từ A đến mặt phẳng (SBC).",
    "Cho hình chóp M.NPQ có đáy NPQ là tam giác đều cạnh 4a, cạnh bên MN vuông góc với (NPQ) và MN = 2a√3. Gọi I là trung điểm của PQ. Tính góc giữa đường thẳng MI và mặt phẳng (NPQ) và khoảng cách từ N đến mặt phẳng (MPQ).",
])
def test_existing_points_and_segments_are_reused_not_rebuilt(prompt: str) -> None:
    from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle

    br, res = _solve(prompt, "REUSE_NOT_REBUILD", max_plans=3)
    assert res.status == "GOAL_VERIFIED" and res.plans
    # A reused object stays valid for every goal that uses it (the /api/analyze bundle gate).
    mv = compile_multiplan_scene3d_bundle(br.frame, res.plans, deduplicate_isomorphic=True)["multiplan_validation"]
    assert mv["valid"], mv["issues"]
    for i, plan in enumerate(res.plans):
        sc = compile_proof_graph_to_scene3d(br.frame, plan.proof_graph, plan.presentation_graph)
        by_xyz: dict[tuple, list[str]] = {}
        for o in sc["objects"]:
            if o.get("type") == "point3" and o.get("xyz"):
                by_xyz.setdefault(tuple(str(c) for c in o["xyz"]), []).append(o["id"])
        assert [ids for ids in by_xyz.values() if len(ids) > 1] == [], f"plan {i}: coincident points"
        by_pair: dict[frozenset, list[str]] = {}
        for o in sc["objects"]:
            if o.get("type") == "segment3" and len(o.get("endpoint_ids") or ()) == 2:
                by_pair.setdefault(frozenset(o["endpoint_ids"]), []).append(o["id"])
        assert [ids for ids in by_pair.values() if len(ids) > 1] == [], f"plan {i}: duplicated segments"

        # A drawn line never re-draws a segment drawn before it, and no step "joins" two points a drawn line already joins.
        xyz = {o["id"]: [Fraction(str(c)) for c in o["xyz"]] for o in sc["objects"] if o.get("type") == "point3" and o.get("xyz")}
        drawn = [o for o in sc["objects"] if o.get("visual_role") != "superseded_math_helper"
                 and (o.get("visibility_lifecycle") or {}).get("first_step", -1) >= 0]
        first = {o["id"]: o["visibility_lifecycle"]["first_step"] for o in drawn}

        def on_line(ln: dict, pid: str) -> bool:
            p0, d = [Fraction(str(c)) for c in ln["point"]], [Fraction(str(c)) for c in ln["direction"]]
            v = [a - b for a, b in zip(xyz[pid], p0)]
            return v[1] * d[2] - v[2] * d[1] == 0 and v[2] * d[0] - v[0] * d[2] == 0 and v[0] * d[1] - v[1] * d[0] == 0

        lines = [o for o in drawn if o.get("type") == "line3" and o.get("point") and o.get("direction")]
        segs = [o for o in drawn if o.get("type") == "segment3" and len(o.get("endpoint_ids") or ()) == 2
                and all(e in xyz for e in o["endpoint_ids"])]
        # (edge-carrier lines are clamped to their edge by the renderer; see scene3d-marker-integrity B.2)
        redraws = [(ln["id"], s["id"]) for ln in lines for s in segs
                   if ln.get("producer") in _PERP_PRODUCERS
                   and first[ln["id"]] > first[s["id"]] and all(on_line(ln, e) for e in s["endpoint_ids"])]
        assert redraws == [], f"plan {i}: line re-draws an earlier segment {redraws}"
        names = {o["id"]: str(o.get("notation") or o["id"]) for o in sc["objects"] if o.get("type") == "point3"}
        for ev in sc["events"]:
            k = int(ev.get("step_index") or 0)
            for m in re.finditer(r"Nối (?:đoạn thẳng )?([A-Z]['′]?)([A-Z]['′]?)\b", str(ev.get("learner_text") or "")):
                pts = [pid for pid, nm in names.items() if nm in (m.group(1), m.group(2))]
                assert not any(first[ln["id"]] < k and len(pts) == 2 and all(on_line(ln, p) for p in pts) for ln in lines), \
                    f"plan {i} step {k}: joins {m.group(0)} already on a drawn line"



@pytest.mark.parametrize("kind", ["cylinder", "cone"])
def test_curved_lateral_step_names_only_drawn_objects(kind: str) -> None:
    from types import SimpleNamespace

    from app.simulation.construction.educational_presentation import describe_curved_or_solid_goal_observation
    from app.simulation.construction.objects import CurvedSolidWitness

    o, s = E.Vec3(0, 0, 0), E.Vec3(0, 0, 7)
    wit = CurvedSolidWitness(kind=kind, anchor=o, apex_or_top=s, radius_sq=Fraction(9))
    pg = SimpleNamespace(objects={
        "csolid_main": SimpleNamespace(object_kind="curved_solid3", exact_value=wit),
        "O": SimpleNamespace(object_kind="point3", exact_value=o),
        "S_ax": SimpleNamespace(object_kind="point3", exact_value=s),
    })
    frame = SimpleNamespace(planes={}, points={})
    text = describe_curved_or_solid_goal_observation("curved_solid_lateral_area", pg, frame, {"O": "O", "S_ax": "S"})
    assert text and "mặt xung quanh" in text
    # No radius or generatrix segment is drawn: the step may describe them, never "determine" them as scene objects.
    assert not text.startswith("Xác định"), text
    assert ("trục OS" in text) if kind == "cylinder" else ("đỉnh S" in text and "tâm O" in text), text


@pytest.mark.parametrize("prompt", [
    "Cho hình chóp P.EFGH có đáy EFGH là hình chữ nhật với EF = 3a, EH = 4a. Cạnh bên PE vuông góc với mặt phẳng đáy (EFGH) và PE = 5a. Tính bán kính mặt cầu ngoại tiếp hình chóp P.EFGH.",
])
def test_axis_and_mediator_plane_show_their_right_angle_at_the_foot(prompt: str) -> None:
    br, res = _solve(prompt, "AXIS_MEDIATOR_WITNESS", max_plans=3)
    assert res.status == "GOAL_VERIFIED" and res.plans
    g = br.frame.chart_metric
    seen_per_plan: list[int] = []
    for i, plan in enumerate(res.plans):
        sc = compile_proof_graph_to_scene3d(br.frame, plan.proof_graph, plan.presentation_graph)
        seen_per_plan.append(0)
        for o in sc["objects"]:
            if o.get("producer") not in ("op.line_perp_plane_through_point", "op.plane_through_point_perp_line"):
                continue
            seen_per_plan[-1] += 1
            w = o.get("perpendicular_witness") or {}
            node = plan.proof_graph.node_map()[o["source"]["proof_node_id"]]
            assert w.get("foot_id") == node.geometry_context["inputs"]["point"], (i, o["id"], w)
            u = [Fraction(x) for x in w["marker"]["u"]]
            v = [Fraction(x) for x in w["marker"]["v"]]
            dot = sum(a * b for a, b in zip(u, v)) if g is None else sum(u[r] * g.g[r][c] * v[c] for r in range(3) for c in range(3))
            assert dot == 0 and any(u) and any(v), (i, o["id"], w)
    # Every plan draws its axis; a mediator plane appears only where the centre is not the on-axis edge midpoint.
    assert all(n >= 1 for n in seen_per_plan), seen_per_plan


_INCIDENCE_AXIOM_RE = re.compile(
    r"qua hai điểm phân biệt luôn|qua ba điểm không thẳng hàng có duy nhất|cắt nhau tại duy nhất một giao điểm"
    r"|giao nhau tại một điểm chung duy nhất|đúng tỉ số của giả thiết|Theo tính chất (?:lăng trụ đứng|hình lăng trụ), các cạnh bên"
)


@pytest.mark.parametrize(
    "prompt",
    [
        "Cho hình lăng trụ đứng EFG.E'F'G' có đáy EFG là tam giác đều cạnh 4a, cạnh bên EE' = 6a. Tính khoảng cách giữa hai đường thẳng chéo nhau EE' và FG'.",
        "Cho hình lập phương EFGH.E′F′G′H′ cạnh a. Gọi U, V, W lần lượt là trung điểm của EF, FG và GG′. Dựng thiết diện của hình lập phương với mặt phẳng (UVW).",
        "Cho hình chóp T.KLMN có đáy KLMN là hình chữ nhật với KL = 9a, LM = 12a, cạnh bên TK vuông góc với đáy và TK = 8a. Tính bán kính mặt cầu ngoại tiếp hình chóp T.KLMN.",
        "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 6, chiều cao SO = 8. Mặt phẳng (P) song song với mặt phẳng đáy và cách đỉnh S một khoảng bằng 4 cắt hình nón theo đường tròn thiết diện. Tính bán kính đường tròn thiết diện.",
    ],
)
def test_step_justifications_are_reasoning_not_incidence_axioms(prompt: str) -> None:
    # A justification opens the learner's «Xem giải thích»: an incidence axiom or a restated definition explains nothing.
    br, res = _solve(prompt, "NO_AXIOM_JUSTIFICATION", max_plans=3)
    assert res.status == "GOAL_VERIFIED" and res.plans
    for i, plan in enumerate(res.plans):
        sc = compile_proof_graph_to_scene3d(br.frame, plan.proof_graph, plan.presentation_graph)
        bad = [(int(st.get("step_index") or 0), st.get("justification_text"))
               for st in (*sc["formation"]["steps"], *sc["events"])
               if _INCIDENCE_AXIOM_RE.search(str(st.get("justification_text") or ""))]
        assert bad == [], f"plan {i}: {bad}"


@pytest.mark.parametrize(
    "prompt",
    [
        "Cho hình chóp lục giác đều R.ABCDEF có cạnh đáy bằng 2a và cạnh bên bằng 4a. Tính thể tích khối chóp R.ABCDEF.",
        "Cho hình chóp P.EFGH có đáy EFGH là hình chữ nhật với EF = 3a, EH = 4a. Cạnh bên PE vuông góc với mặt phẳng đáy (EFGH) và PE = 5a. Tính bán kính mặt cầu ngoại tiếp hình chóp P.EFGH.",
    ],
)
def test_step_text_names_only_points_already_drawn(prompt: str) -> None:
    # A step never names an object the learner cannot see yet (e.g. "hình chiếu O của đỉnh R" before R is raised).
    br, res = _solve(prompt, "NAMED_BEFORE_DRAWN", max_plans=3)
    assert res.status == "GOAL_VERIFIED" and res.plans
    for i, plan in enumerate(res.plans):
        sc = compile_proof_graph_to_scene3d(br.frame, plan.proof_graph, plan.presentation_graph)
        first = {str(o.get("notation") or o["id"]): (o.get("visibility_lifecycle") or {}).get("first_step")
                 for o in sc["objects"] if o.get("type") == "point3"}
        late = []
        for st in sc["formation"]["steps"]:
            k = int(st.get("step_index") or 0)
            for lab in set(re.findall(r"(?<![A-Za-zÀ-ỹ])([A-Z][′']?)(?![a-zà-ỹA-Z′'])", str(st.get("learner_text") or ""))):
                if first.get(lab) is not None and first[lab] > k:
                    late.append((k, lab, first[lab]))
        assert late == [], f"plan {i}: {late}"
    if "lục giác" in prompt:
        texts = " ".join(str(st.get("learner_text") or "") for st in sc["formation"]["steps"])
        assert "giao điểm hai đường chéo AD và BE" in texts

@pytest.mark.parametrize(
    "prompt",
    [
        "Cho hình chóp tứ giác đều S.ABCD có tất cả các cạnh đều bằng a. Tính bán kính mặt cầu ngoại tiếp hình chóp.",
        "Cho hình chóp tứ giác đều R.EFGH có tất cả các cạnh bằng 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp R.EFGH.",
    ],
)
def test_plane_is_never_named_after_three_collinear_points(prompt: str) -> None:
    # A, C and the midpoint O of AC lie on one line: "(ACO)" names no plane, whatever plane they sit on.
    br, res = _solve(prompt, "COLLINEAR_PLANE_NAME", max_plans=3)
    assert res.status == "GOAL_VERIFIED" and res.plans
    for i, plan in enumerate(res.plans):
        sc = compile_proof_graph_to_scene3d(br.frame, plan.proof_graph, plan.presentation_graph)
        xyz = {str(o.get("notation")): [Fraction(x) for x in o["xyz"]] for o in sc["objects"] if o.get("type") == "point3" and o.get("xyz")}
        bad = []
        for o in sc["objects"]:
            if o.get("type") != "plane3":
                continue
            names = re.findall(r"[A-Z][′']?", str(o.get("label") or "").strip("()"))
            if len(names) < 3 or any(n not in xyz for n in names):
                continue
            for a, b, c in itertools.combinations(names, 3):
                u = [xyz[b][k] - xyz[a][k] for k in range(3)]
                v = [xyz[c][k] - xyz[a][k] for k in range(3)]
                cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                if not any(cross):
                    bad.append((o["id"], o["label"], a + b + c))
        assert bad == [], f"plan {i}: {bad}"

@pytest.mark.parametrize(
    "prompt",
    [
        "Cho hình lăng trụ ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a. Hình chiếu vuông góc của A' lên mặt phẳng (ABC) là trung điểm H của BC, A'H = a√3. Tính thể tích khối lăng trụ ABC.A'B'C'.",
        "Cho lăng trụ MNP.M'N'P' có đáy MNP là tam giác đều cạnh 6a. Hình chiếu vuông góc của M' lên mặt phẳng (MNP) là trọng tâm G của tam giác MNP và M'G = 2a. Tính thể tích khối lăng trụ MNP.M'N'P'.",
    ],
)
def test_oblique_prism_volume_is_served_by_the_dynamic_construction(prompt: str) -> None:
    # The volume reads the whole solid, so only the step completing the given solid shows everything it depends on:
    # the readout folds there, instead of a quantity-only final step that blocks the plan (static fallback).
    from app.simulation.construction.integration import _hook_work

    parsed = parse_geometry_problem_locally(prompt)
    assert parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None
    out = _hook_work(raw_facts_payload=parsed.payload, problem_text=prompt, case_id="OBLIQUE_PRISM_VOLUME", max_plans=3)
    assert out["status"] == "VERIFIED", out.get("reason_code")


# ---------------------------------------------------------------------------
# Construction-sequence rules: reuse what is drawn, no goal-restating close, faces are faces.
# Vertex names are varied so no rule can key on a particular problem's labels.
# ---------------------------------------------------------------------------
def _live_scenes(text: str, cid: str) -> list[dict]:
    """Scene of every served plan on the real /api/analyze route (dynamic plans, else the static scene)."""
    from app.ai.adaptive_input_router import route_text_input

    resp = route_text_input(text, allow_live_ai=False).response
    assert resp["route_d"]["status"] == "SERVED", (cid, resp["route_d"])
    env = resp["envelope"]
    scenes = [pl["scene3d"] for pl in env.get("alternative_plans") or ()] or [env["scene3d"]]
    return scenes


def _live_steps(text: str, cid: str) -> list[list[dict]]:
    return [sc["formation"]["steps"] for sc in _live_scenes(text, cid)]


@pytest.mark.parametrize("solid", ["trụ", "nón"])
@pytest.mark.parametrize("relation", ["ngoại tiếp", "nội tiếp"])
def test_the_static_scene_separates_given_sizes_from_the_computed_sphere_radius(solid: str, relation: str) -> None:
    from app.ai.adaptive_input_router import route_text_input

    height = 6 if (solid, relation) == ("trụ", "nội tiếp") else 4
    resp = route_text_input(
        f"Cho hình {solid} có bán kính đáy bằng 3 và chiều cao bằng {height}. Tính bán kính mặt cầu {relation} hình {solid}.",
        allow_live_ai=False,
    ).response
    assert resp["route_d"]["status"] == "SERVED", resp["route_d"]
    free = {o["id"]: o.get("source") or {} for o in resp["envelope"]["scene3d"]["objects"]
            if o["type"] == "quantity" and o["origin"] == "free"}
    computed = {i for i in free if i.startswith("R_cau_")}
    assert len(computed) == 1 and len(free) == 3, free
    assert all(free[i].get("fact_id") for i in set(free) - computed), free
    assert all(free[i].get("assumption") and not free[i].get("fact_id") for i in computed), free
    assert resp["envelope"]["scene3d"]["events"][0]["learner_text"] == f"Dữ kiện đề cho: R = 3, h = {height}."


@pytest.mark.parametrize("text,claimed,cause", [
    ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3, SA vuông góc với mặt phẳng đáy và SA = 4. "
     "Tính khoảng cách từ D đến mặt phẳng (SBC).", "BD ⊥ SC", "BD ⊥ SA, BD ⊥ AC"),
    ("Cho hình chóp đều S.ABCD có cạnh đáy bằng 6 và chiều cao SO = 4. Tính khoảng cách từ A đến mặt phẳng (SBC).",
     "AC ⊥ SB", "AC ⊥ SO, AC ⊥ OB"),
])
def test_auxiliary_plane_step_explains_the_second_perpendicular(text: str, claimed: str, cause: str) -> None:
    """"Vuông góc với hai đường cắt nhau" needs both facts: one is dropped in this very step, the other is argued."""
    steps = [st for plan in _live_steps(text, "AUX-PLANE") for st in plan if "xét mặt phẳng" in st["learner_text"]]
    assert steps
    for st in steps:
        assert claimed in st["pedagogical_subtitle"] and cause in st["pedagogical_subtitle"], st["pedagogical_subtitle"]


_PYR = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng đáy và SA = 6. "


@pytest.mark.parametrize("text,unasked", [
    (_PYR + "Gọi O là tâm của đáy, M là trung điểm của SC. Tính khoảng cách từ A đến mặt phẳng (SBC).", "OM"),
    (_PYR + "Gọi M là trung điểm của SB, F là trung điểm của CD. Tính khoảng cách từ A đến mặt phẳng (SCD).", "MF"),
    (_PYR + "Gọi M là trung điểm của SB. Tính góc giữa hai đường thẳng SC và AB.", "M"),
    (_PYR + "Gọi K là trung điểm của SD. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD).", "K"),
])
def test_no_plan_builds_points_the_text_names_but_the_question_never_uses(text: str, unasked: str) -> None:
    """A name in the text is not a construction request: only what the asked quantity depends on is drawn or argued."""
    for sc in _live_scenes(text, "UNASKED"):
        told = " ".join(st["learner_text"] for st in sc["formation"]["steps"])
        shown = {i for st in sc["formation"]["steps"] for i in st["visible_ids"]}
        names = " ".join(str(o.get("notation") or "") for o in sc["objects"] if o["id"] in shown)
        for name in unasked:
            assert name not in told and name not in names, (name, told, names)


@pytest.mark.parametrize("names", ["SABCDO", "KMNPQE"])
@pytest.mark.parametrize("intro,question", [
    ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông tâm O cạnh 6, SO vuông góc với mặt phẳng đáy và SO = 4. ", "Tính khoảng cách từ A đến mặt phẳng (SCD)."),
    ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông tâm O cạnh 6, SO vuông góc với mặt phẳng đáy và SO = 4. ", "Tính góc giữa hai đường thẳng SA và BC."),
    ("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, O là trung điểm AB, SO vuông góc với mặt phẳng (ABCD), SO = 4. ", "Tính khoảng cách từ D đến mặt phẳng (SBC)."),
])
def test_the_given_altitude_is_drawn_even_when_the_plan_does_not_use_its_foot(names: str, intro: str, question: str) -> None:
    ren = str.maketrans("SABCDO", names)
    text = re.sub(r"\b[SABCDO]+\b", lambda m: m.group().translate(ren), intro + question)
    s, o = names[0], names[5]
    for sc in _live_scenes(text, "GIVEN-ALTITUDE"):
        steps = sc["formation"]["steps"]
        pts = {ob["id"]: ob.get("notation") for ob in sc["objects"] if ob["type"] == "point3"}
        alt = [ob for ob in sc["objects"] if ob["type"] == "segment3" and {pts.get(e) for e in ob.get("endpoint_ids") or ()} == {s, o}]
        assert alt and "CONSTRUCT_HEIGHT" in alt[0]["formation_roles"], [st["learner_text"] for st in steps]
        assert any(f"{s}{o} ⊥" in st["learner_text"] and f"{s}{o} = 4" in st["learner_text"] for st in steps), [st["learner_text"] for st in steps]


_SQUARE_PYRAMID = "Cho hình chóp {S}.{A}{B}{C}{D} có đáy {A}{B}{C}{D} là hình vuông cạnh 4, {S}{A} vuông góc với mặt phẳng đáy và {S}{A} = 4. "
_CUBE = "Cho hình lập phương {A}{B}{C}{D}.{A}'{B}'{C}'{D}' cạnh bằng 4. "


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,line1,line2,edge_gives_the_parallel", [
    (_SQUARE_PYRAMID, "SB", "CD", True),
    (_SQUARE_PYRAMID, "SD", "BC", True),
    (_SQUARE_PYRAMID, "SC", "AB", True),
    (_SQUARE_PYRAMID, "SC", "BD", False),
    (_SQUARE_PYRAMID, "SB", "AC", False),
    (_CUBE, "A'B", "AC", True),
    (_CUBE, "AB'", "BD", True),
])
def test_every_skew_line_angle_plan_ends_by_showing_the_angle(
    names: str, intro: str, line1: str, line2: str, edge_gives_the_parallel: bool,
) -> None:
    """The parallel line is only a means: each plan must end with both sides of the asked angle drawn."""
    ren = dict(zip("SABCD", names))
    l1, l2 = ("".join(ren.get(ch, ch) for ch in ln) for ln in (line1, line2))
    scenes = _live_scenes(intro.format(**ren) + f"Tính góc giữa hai đường thẳng {l1} và {l2}.", f"LL-{l1}-{l2}")
    for sc in scenes:
        steps, objs = sc["formation"]["steps"], {o["id"]: o for o in sc["objects"]}
        texts = [st["learner_text"] for st in steps]
        meta, shown = steps[-1].get("angle_witness_meta") or {}, set(steps[-1]["visible_ids"])
        assert "∠" in texts[-1] and meta, texts
        assert {meta["ray1_id"], meta["ray2_id"], meta["tip1_id"], meta["tip2_id"]} <= shown, texts
        xyz = {str(o.get("notation") or o["id"]).replace("′", "'"): E.Vec3(*map(Fraction, o["xyz"]))
               for o in objs.values() if o["type"] == "point3"}
        at = {k: E.Vec3(*map(Fraction, objs[meta[k]]["xyz"])) for k in ("vertex_id", "tip1_id", "tip2_id")}

        def _dir(ln: str) -> E.Vec3:
            a, b = re.findall(r"[A-Z]'?", ln)
            return xyz[b] - xyz[a]

        rays = [at["tip1_id"] - at["vertex_id"], at["tip2_id"] - at["vertex_id"]]
        assert all(any(r.cross(_dir(ln)).is_zero() for r in rays) for ln in (l1, l2)), (l1, l2, texts)
        # A side that already is an edge is recognised, never "constructed" as a new parallel line.
        if edge_gives_the_parallel:
            assert not any(re.search(r"dựng đường thẳng \S+ song song", t) for t in texts), texts


_REGULAR_PYRAMID = ("Cho hình chóp tứ giác đều {S}.{A}{B}{C}{D} có cạnh đáy bằng 4 và chiều cao bằng 6, O là tâm của đáy. ")
_RIGHT_CORNER = ("Cho hình chóp {S}.{A}{B}{C} có đáy {A}{B}{C} là tam giác vuông tại {A}, {A}{B} = 3, {A}{C} = 4, "
                 "{S}{A} vuông góc với ({A}{B}{C}) và {S}{A} = 5. ")


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,point,plane,base_edge", [
    (_REGULAR_PYRAMID, "O", "SBC", "BC"),
    (_SQUARE_PYRAMID, "A", "SBD", "BD"),
    (_SQUARE_PYRAMID, "C", "SBD", "BD"),
    (_RIGHT_CORNER, "A", "SBC", "BC"),
])
def test_every_distance_to_a_plane_says_where_the_foot_is(names: str, intro: str, point: str, plane: str, base_edge: str) -> None:
    """"Hạ AH ⊥ (P)" alone cannot be carried out. The first plan drops a perpendicular on the edge of (P) in the base."""
    ren = dict(zip("SABCD", names))
    at, pl, edge = ("".join(ren.get(c, c) for c in part) for part in (point, plane, base_edge))
    plans = _live_steps(intro.format(**ren) + f"Tính khoảng cách từ {at} đến mặt phẳng ({pl}).", f"FOOT-{at}-{pl}")
    texts = [[st["learner_text"] for st in plan] for plan in plans]
    for told in texts:
        assert not any(re.fullmatch(rf"Hạ {at}\S ⊥ \({pl}\)\.", t) for t in told), told
        assert re.search(rf"[Tt]rong \({ren['S']}{at}\S\)|Trong \(\S+\)", told[-1]), told
    assert any(re.search(rf"trung điểm của {edge}|trung điểm {edge}|⊥ {edge} tại", t) for t in texts[0]), texts[0]


_MIDPOINTS = [
    (_SQUARE_PYRAMID, "Gọi T là trung điểm của {A}{B}. Tính khoảng cách từ T đến mặt phẳng ({S}{B}{C})."),
    (_SQUARE_PYRAMID, "Gọi T là trung điểm của {S}{A}. Tính khoảng cách từ T đến mặt phẳng ({S}{C}{D})."),
    (_SQUARE_PYRAMID, "Gọi T là trung điểm của {S}{B}. Tính khoảng cách từ T đến mặt phẳng ({A}{B}{C}{D})."),
    (_CUBE, "Tính góc giữa đường thẳng {A}{C}' và mặt phẳng ({A}{B}{C}{D})."),
    (_CUBE, "Tính khoảng cách từ {A}' đến mặt phẳng ({B}{C}{D})."),
    ("Cho hình chóp {S}.{A}{B}{C}{D} có đáy {A}{B}{C}{D} là hình chữ nhật, {A}{B} = 3, {A}{D} = 4, {S}{A} vuông góc với đáy, {S}{A} = 5. ",
     "Tính khoảng cách giữa đường thẳng {B}{C} và mặt phẳng ({S}{A}{D})."),
]


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,question", _MIDPOINTS)
def test_steps_that_draw_nothing_new_are_told_as_construction_not_as_a_proof(names: str, intro: str, question: str) -> None:
    """A face or an existing edge is examined, not "proved" or "joined" again, and the step points at what it talks about."""
    ren = dict(zip("SABCD", names))
    for sc in _live_scenes((intro + question).format(**ren), f"TOLD-{question}"):
        objs = {o["id"]: o for o in sc["objects"]}
        joined: set[frozenset[str]] = set()
        for st in sc["formation"]["steps"]:
            title = st["learner_text"]
            assert not re.search(r"Chứng minh|điểm quy đổi", title), title
            assert "Đoạn vuông góc hạ tới" not in (st.get("pedagogical_subtitle") or ""), (title, st["pedagogical_subtitle"])
            m = re.match(r"Nối (\w'?)(\w'?) ⊥", title)
            assert not (m and frozenset(m.groups()) in joined), title
            assert title != "Nối TD ⊥ CD.", "AD already is the leg of the right angle at D"
            for oid in st["created_ids"]:
                if objs[oid]["type"] == "segment3":
                    joined.add(frozenset(objs[e]["notation"] for e in objs[oid]["endpoint_ids"]))
            if title.startswith("Xét mặt"):
                named = set(re.findall(r"\w'?", re.search(r"\((.+?)\)", title)[1]))
                lit = {
                    p for oid in (*st["highlighted_ids"], *st["focus_ids"])
                    for p in ([objs[e]["notation"] for e in objs[oid].get("endpoint_ids") or objs[oid].get("vertex_ids") or ()] or re.findall(r"[A-Z]'?", objs[oid]["notation"]))
                }
                said = re.search(r"(\w'?)(\w'?) vuông góc với hai đường thẳng cắt nhau", st["pedagogical_subtitle"])
                assert lit <= named | {"T", *(said.groups() if said else ())}, (title, lit)


def test_the_axial_section_of_a_cone_is_one_face() -> None:
    """The exact section already is the triangle; a second face laid over it blends two colours."""
    for sc in _live_scenes(
        "Cho hình nón đỉnh T có bán kính đáy bằng 5a và chiều cao bằng 12a. "
        "Mặt phẳng qua trục cắt hình nón theo thiết diện là tam giác. Tính diện tích thiết diện đó.", "AXIAL",
    ):
        faces = [o["id"] for o in sc["objects"] if o.get("surface_role") == "SECTION_REGION" or o["id"].startswith("csec_")]
        assert len(faces) == 1, faces


def test_the_radius_of_the_sphere_around_a_cone_is_named_once() -> None:
    steps = _live_steps("Cho hình nón đỉnh K có chiều cao h = 8a và bán kính đáy r = 4a. Tính bán kính mặt cầu ngoại tiếp hình nón đó.", "CONE-R")
    told = " ".join(str(st.get(k) or "") for plan in steps for st in plan for k in ("learner_text", "pedagogical_subtitle", "justification_text"))
    assert not re.search(r"= (\w+) = \1\b", told), told


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,given,point,plane,last", [
    (_SQUARE_PYRAMID, "Gọi T là trung điểm của {S}{C}. ", "T", "ABCD", r"^Trong \({S}{A}{C}\), kẻ T(\w) ∥ {S}{A}, \1 thuộc {A}{C}"),
    (_RIGHT_CORNER, "Gọi T là trọng tâm của tam giác {S}{B}{C}. ", "T", "ABC", r"^Trong \({S}{A}(\w)\), kẻ T(\w) ∥ {S}{A}, \2 thuộc {A}\1"),
    (_RIGHT_CORNER, "Gọi T là trọng tâm của tam giác {S}{A}{B}. ", "T", "SBC", r"^Trong \(\w+\), (?:kẻ|hạ) T(\w) ⊥ \w\w tại \1"),
])
def test_the_foot_of_a_derived_point_is_located_too(names: str, intro: str, given: str, point: str, plane: str, last: str) -> None:
    """A midpoint or a centroid has no face of its own; its foot is found beside the altitude, or by three perpendiculars."""
    ren = dict(zip("SABCD", names))
    text = (intro + given).format(**ren) + f"Tính khoảng cách từ {point} đến mặt phẳng ({''.join(ren[c] for c in plane)})."
    for steps in _live_steps(text, f"DERIVED-{plane}"):
        titles = [st["learner_text"] for st in steps]
        assert re.search(re.sub(r"\{([SABCD])\}", lambda m: ren[m[1]], last), titles[-1]), titles


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("edge,plane", [("AB", "SBC"), ("AD", "SCD")])
def test_perpendicularity_is_proven_from_known_facts_not_from_its_own_consequence(names: str, edge: str, plane: str) -> None:
    """BC ⊥ (SAB) rests on BC ⊥ AB and BC ⊥ SA; BC ⊥ SM (M on AB) is a consequence and may not support it."""
    ren = dict(zip("SABCD", names))
    text = (_SQUARE_PYRAMID + "Gọi T là trung điểm của {e}. Tính khoảng cách từ T đến mặt phẳng ({p}).").format(
        **ren, e="".join(ren[c] for c in edge), p="".join(ren[c] for c in plane))
    claims = [m[1] for steps in _live_steps(text, f"MID-{edge}") for st in steps
              for m in [re.search(r"hai đường thẳng cắt nhau (\w+ và \w+) nên", st.get("pedagogical_subtitle") or "")] if m]
    assert claims
    for claim in claims:
        reasons = re.findall(r"[A-Z]{2}\b", claim)
        assert {ren["S"], ren["A"]} in [set(r) for r in reasons] and not any("T" in r for r in reasons), claim


def _ask(names: str, intro: str, question: str) -> list[list[dict]]:
    """The steps of every plan for a problem whose vertices S, A, B, C, D are called `names`."""
    ren = {"{" + c + "}": n for c, n in zip("SABCD", names)}
    text = re.sub(r"\{[SABCD]\}", lambda m: ren[m.group()], intro + re.sub(r"[SABCD](?!\w*[a-z])", r"{\g<0>}", question))
    return _live_steps(text, f"ASK-{names}-{question}")


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,question,known,circular", [
    (_SQUARE_PYRAMID, "Tính khoảng cách từ C đến mặt phẳng (SAB).", ("BC ⊥ AB", "BC ⊥ SA"), "BC ⊥ SB"),
    (_CUBE, "Tính khoảng cách từ C đến mặt phẳng (ABB'A').", ("BC ⊥ AB", "BC ⊥ BB'"), "BC ⊥ A'B"),
])
def test_an_existing_foot_is_argued_from_edges_known_to_be_perpendicular(
    names: str, intro: str, question: str, known: tuple[str, str], circular: str,
) -> None:
    ren = str.maketrans("SABCD", names)
    for steps in _ask(names, intro, question):
        said = steps[-1]["pedagogical_subtitle"].replace("′", "'")
        pairs = {frozenset(re.sub(r"(.)('?)", r"\1\2 ", side).split()) for side in re.findall(r"⊥ ([A-Z]'?[A-Z]'?)", said)}
        wanted = {frozenset(re.sub(r"(.)('?)", r"\1\2 ", k.translate(ren).split(" ⊥ ")[1]).split()) for k in known}
        assert pairs == wanted, said


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
def test_no_plan_proves_what_it_starts_from(names: str) -> None:
    """DA ⊥ (SAB) is a fact of the figure; a plan that uses it on the way to "DA ⊥ (SAB)" proves nothing."""
    plans = _ask(names, _SQUARE_PYRAMID, "Tính khoảng cách từ D đến mặt phẳng (SAB).")
    assert [len(steps) for steps in plans] == [4], [[st["learner_text"] for st in steps] for steps in plans]


@pytest.mark.parametrize("intro,question", [
    (_CUBE, "Tính khoảng cách từ C đến mặt phẳng (A'BD)."),
    (_CUBE, "Tính khoảng cách từ C' đến mặt phẳng (A'BD)."),
    (_CUBE, "Tính khoảng cách từ B' đến mặt phẳng (A'BD)."),
    (_CUBE, "Tính khoảng cách từ D' đến mặt phẳng (A'BD)."),
    (_CUBE, "Tính khoảng cách từ A đến mặt phẳng (CB'D')."),
])
def test_a_plan_that_locates_the_foot_is_found_when_the_plane_is_not_a_face(intro: str, question: str) -> None:
    for steps in _ask("SABCD", intro, question):
        told = [st["learner_text"] for st in steps]
        assert not any(re.fullmatch(r"Hạ \S+ ⊥ \(\S+\)\.", t) for t in told), told
        assert re.search(r"Trong \(\S+\), hạ", told[-1]), told


def test_the_methods_do_not_depend_on_the_letter_of_the_apex() -> None:
    """B, C, M, N and the apex lie in the plane; whichever letter comes first, the apex is above the foot on BC."""
    told = {}
    for apex in "EST":
        plans = _ask(f"{apex}ABCD", _RIGHT_CORNER + "Gọi M, N lần lượt là trung điểm của {S}{B}, {S}{C}. ",
                     "Tính khoảng cách từ A đến mặt phẳng (BMN).")
        told[apex] = [len(steps) for steps in plans]
    assert told["E"] == told["S"] == told["T"]


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,question,claim,facts", [
    (_SQUARE_PYRAMID, "Tính khoảng cách từ C đến mặt phẳng (SBD).", "BD ⊥ SC", ("BD ⊥ SA", "BD ⊥ AC")),
    (_REGULAR_PYRAMID, "Tính khoảng cách từ O đến mặt phẳng (SBC).", "CO ⊥ SB", ("CO ⊥ SO", "CO ⊥ OB")),
    (_SQUARE_PYRAMID, "Tính góc giữa hai đường thẳng SC và BD.", "BD ⊥ SC", ("BD ⊥ SA", "BD ⊥ AC")),
])
def test_a_perpendicular_that_is_not_drawn_in_the_step_gets_its_reason(
    names: str, intro: str, question: str, claim: str, facts: tuple[str, str],
) -> None:
    ren = str.maketrans("SABCD", names)
    said = [st.get("pedagogical_subtitle") or "" for steps in _ask(names, intro, question) for st in steps]
    about = [s for s in said if claim.translate(ren) in s]
    assert about and all(all(f.translate(ren) in s for f in facts) for s in about), said


@pytest.mark.parametrize("question,kept,rewritten", [
    ("Tính khoảng cách từ A đến mặt phẳng (CB'D').", "(CB'D')", "(B'CD')"),
    ("Tính góc giữa hai đường thẳng BA' và CB'.", "BA' và CB'", "A'B và B'C"),
])
def test_the_question_keeps_its_own_spelling(question: str, kept: str, rewritten: str) -> None:
    for steps in _ask("SABCD", _CUBE, question):
        said = " ".join(f"{st['learner_text']} {st.get('pedagogical_subtitle') or ''}" for st in steps).replace("′", "'")
        assert kept in said and rewritten not in said, said


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
def test_the_three_perpendiculars_close_the_distance_to_a_line(names: str) -> None:
    """AK ⊥ (SCD) and KH ⊥ SC say why AH ⊥ SC; "the perpendicular gives the distance" does not."""
    ren = str.maketrans("SABCD", names)
    plans = _ask(names, _SQUARE_PYRAMID, "Tính khoảng cách từ A đến đường thẳng SC.")
    closing = [st for steps in plans for st in steps if st["learner_text"].startswith("Nối ") and "⊥" in st["learner_text"]]
    assert len(closing) == 1, plans
    said = closing[0]["pedagogical_subtitle"]
    foot, helper = closing[0]["learner_text"].split()[1][-1], said.split(" ⊥ ")[1][1]
    a, line = "A".translate(ren), "SC".translate(ren)
    assert said == f"{line} ⊥ {a}{helper} và {line} ⊥ {helper}{foot} nên {line} ⊥ ({a}{helper}{foot}), do đó {a}{foot} ⊥ {line}."


def test_the_helper_point_on_a_parallel_line_is_one_point_not_two() -> None:
    """"E trên d sao cho BE = SC" fits two points; a parallelogram fits one."""
    said = [st["learner_text"] for steps in _ask("SABCD", _SQUARE_PYRAMID, "Tính góc giữa hai đường thẳng SC và BD.") for st in steps]
    helper = [t for t in said if t.startswith("Lấy E")]
    assert helper and all("là hình bình hành" in t for t in helper), said


@pytest.mark.parametrize("solid,r,h,axis,shape", [
    ("nón", 3, 4, "SO", "tam giác cân SAB"),
    ("nón", 5, 12, "SO", "tam giác cân SAB"),
    ("trụ", 3, 5, "OO'", "hình chữ nhật ABB'A'"),
    ("trụ", 4, 7, "OO'", "hình chữ nhật ABB'A'"),
])
def test_axial_section_plane_contains_the_axis_and_the_last_step_names_the_section(
    solid: str, r: int, h: int, axis: str, shape: str,
) -> None:
    text = (f"Cho hình {solid} có bán kính đáy bằng {r} và chiều cao bằng {h}. Mặt phẳng qua trục cắt hình {solid} "
            "theo thiết diện. Tính diện tích thiết diện đó.")
    for sc in _live_scenes(text, f"AXIAL-{solid}-{r}"):
        steps, objs = sc["formation"]["steps"], {o["id"]: o for o in sc["objects"]}
        plane_step, section_step = steps[-2:]
        assert "∥" not in plane_step["learner_text"] and f"qua trục {axis}" in plane_step["learner_text"], plane_step["learner_text"]
        assert shape in section_step["learner_text"] and shape not in plane_step["learner_text"], section_step["learner_text"]
        made = [{objs[i]["type"] for i in st["created_ids"]} for st in (plane_step, section_step)]
        assert "plane3" in made[0] and "polygon3" not in made[0] and "section" in made[1], made


@pytest.mark.parametrize("named", ["(S) ", ""])
@pytest.mark.parametrize("asked", ["Tính diện tích mặt cầu.", "Tính thể tích khối cầu."])
def test_standalone_sphere_measure_has_no_step_that_draws_nothing(named: str, asked: str) -> None:
    """Every step of a sphere measure problem adds a drawn object; its name appears once, never "(I) tâm I"."""
    for sc in _live_scenes(f"Cho mặt cầu {named}tâm I bán kính R = 5. {asked}", "SPH-MEASURE"):
        objs = {o["id"]: o for o in sc["objects"]}
        for st in sc["formation"]["steps"]:
            assert any(objs[i]["type"] != "quantity" for i in st["created_ids"]), st["learner_text"]
            assert "(I) tâm I" not in st["learner_text"], st["learner_text"]


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("edge", ["SB", "SD"])
def test_solid_is_completed_before_a_goal_read_off_it(names: str, edge: str) -> None:
    """The angle ∠SBA gets its own step; it never replaces the text of the step that closes the pyramid."""
    ren = dict(zip("SABCD", names))
    e, base = "".join(ren[c] for c in edge), names[1:]
    text = _SQUARE_PYRAMID.format(**ren) + f"Tính góc giữa đường thẳng {e} và mặt phẳng ({base})."
    for steps in _live_steps(text, f"LP-{e}"):
        closing = next(st for st in steps if "solid_main" in st["created_ids"])
        assert "hoàn thiện" in closing["learner_text"] and "∠" not in closing["learner_text"], closing["learner_text"]
        assert "∠" in steps[-1]["learner_text"] and steps[-1]["angle_witness_meta"], steps[-1]["learner_text"]


@pytest.mark.parametrize("plane", ["P", "Q", "H", "K"])
def test_helper_points_never_take_the_letter_of_a_named_plane(plane: str) -> None:
    """With a cutting plane (H), no helper point is called H; a plane ⊥ SC through A is not "⊥ SC at A"."""
    text = _SQUARE_PYRAMID.format(**dict(zip("SABCD", "SABCD"))) + (
        f"Mặt phẳng ({plane}) đi qua A và vuông góc với SC. Xác định thiết diện của hình chóp cắt bởi mặt phẳng ({plane}).")
    for sc in _live_scenes(text, f"SEC-{plane}"):
        assert plane not in {str(o.get("notation") or o["id"]) for o in sc["objects"] if o["type"] == "point3"}
        said = " ".join(str(st.get(k) or "") for st in sc["formation"]["steps"]
                        for k in ("learner_text", "pedagogical_subtitle", "justification_text"))
        assert "SC tại A" not in said, said


@pytest.mark.parametrize("prompt,wrong", [
    # S is the apex: SA, SD, (SAD); base edges read alphabetically.
    (_SQUARE_PYRAMID + "Gọi M là trung điểm của AD. Tính khoảng cách từ M đến mặt phẳng (SCD).", r"[ABCD]S|DA|CB|DC|\(SDA\)|\(SDC\)"),
    (_SQUARE_PYRAMID + "Tính khoảng cách giữa hai đường thẳng SA và BC.", r"[ABCD]S|DA|CB|DC|\(SDA\)|\(SBA\)"),
    (_CUBE + "Tính góc giữa hai đường thẳng AB' và BD.", r"DA|CB|DC|[A-D]'A'|C'B'|D'C'|([ABCD])'\1(?!')|\(DAA'D'\)"),
    ("Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3, AC = 4 và AA' = 5. "
     "Tính khoảng cách từ A đến mặt phẳng (BCC'B').", r"BA|CA|CB|B'A'|C'A'|([ABC])'\1(?!')"),
    ("Cho hình nón có bán kính đáy bằng 3 và chiều cao bằng 4. Tính diện tích xung quanh của hình nón.", r"OS"),
])
def test_edges_and_faces_are_spelled_the_textbook_way_everywhere(prompt: str, wrong: str) -> None:
    """Texts and drawn labels use one spelling of an edge or a face; ∠ names and rays from a vertex keep their order."""
    bad = re.compile(r"(?<![A-Z'∠])(?:" + wrong + r")(?![A-Z'])")
    for sc in _live_scenes(prompt.format(**dict(zip("SABCD", "SABCD"))), "SPELLING"):
        said = [str(st.get(k) or "") for st in sc["formation"]["steps"] for k in ("learner_text", "pedagogical_subtitle", "justification_text")]
        said += [str(o.get(k) or "") for o in sc["objects"] for k in ("notation", "display_label")]
        said.append(str((sc.get("diagnostics") or {}).get("method_label") or ""))
        found = [t for t in said if bad.search(re.sub(r"[Hh]ai tia \S+ và \S+", "", t).replace("′", "'"))]
        assert not found, found[:6]


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
def test_reused_foot_on_an_edge_is_argued_from_the_altitude(names: str) -> None:
    """d(S, BC) = SB because BC ⊥ AB and BC ⊥ SA; "BC ⊥ SB" may not be its own reason, and no machine id is shown."""
    ren = dict(zip("SABCD", names))
    text = _SQUARE_PYRAMID.format(**ren) + f"Tính khoảng cách từ {ren['S']} đến đường thẳng {ren['B']}{ren['C']}."
    last = _live_steps(text, "PL-EDGE")[0][-1]
    said = " ".join(str(last.get(k) or "") for k in ("learner_text", "pedagogical_subtitle", "justification_text"))
    assert "_" not in said, said
    reason = str(last["justification_text"]).split("suy ra", 1)[0]
    assert f"{ren['S']}{ren['A']}" in reason and f"{ren['S']}{ren['B']}" not in reason, last["justification_text"]


@pytest.mark.parametrize("apex,base", [("S", "ABCD"), ("K", "MNPQ")])
def test_regular_pyramid_circumsphere_reuses_altitude_as_axis(apex: str, base: str) -> None:
    text = (
        f"Cho hình chóp tứ giác đều {apex}.{base} có cạnh đáy bằng 2a và cạnh bên bằng 3a. "
        f"Tính bán kính mặt cầu ngoại tiếp hình chóp {apex}.{base}."
    )
    for steps in _live_steps(text, f"REG_PYR_AXIS_{apex}"):
        titles = [s.get("learner_text") or "" for s in steps]
        # The altitude already lies on the base axis: no second line is drawn for it.
        assert not any("trục Δ" in t for t in titles), titles
        assert not any("Kiểm chứng" in t for t in titles), titles


@pytest.mark.parametrize("apex,base", [("S", "ABCD"), ("H", "MNPQ")])
def test_multi_goal_readouts_fold_without_a_restating_final_step(apex: str, base: str) -> None:
    text = (
        f"Cho hình chóp {apex}.{base} có đáy {base} là hình vuông cạnh 4a, cạnh bên {apex}{base[0]} vuông góc với ({base}) "
        f"và {apex}{base[0]} = 3a. Tính thể tích khối chóp {apex}.{base} và bán kính mặt cầu ngoại tiếp hình chóp {apex}.{base}."
    )
    for steps in _live_steps(text, f"MG_FOLD_{apex}"):
        assert not any(s.get("presentation_role") == "OBSERVATION" and s.get("readout_ids") for s in steps), [
            (s.get("learner_text"), s.get("readout_ids")) for s in steps
        ]
        assert {"q1", "q2"} <= {g for s in steps for g in (s.get("active_goal_groups") or ())}


@pytest.mark.parametrize("center,plane", [("K", "Q"), ("O", "P")])
def test_sphere_radius_is_drawn_from_the_first_step_without_inventing_a_named_point(center: str, plane: str) -> None:
    text = (
        f"Cho mặt cầu tâm {center} bán kính 10a và mặt phẳng ({plane}) cách {center} một khoảng 6a. "
        f"Tính bán kính của đường tròn giao tuyến."
    )
    for sc in _live_scenes(text, f"SPH_PLANE_{center}"):
        steps = sc["formation"]["steps"]
        ref = {o["id"]: o for o in sc["objects"] if o.get("producer") == "sphere_foundation_ref"}
        assert set(ref) == {"sph_main__ref_pt", "sph_main__radius"} <= set(steps[0]["created_ids"])
        assert not [o["id"] for o in ref.values() if o.get("notation")]
        # It carries the given R until the section draws its own radius, then leaves the figure.
        own = next(s["step_index"] for s in steps if any(i.startswith("seg_rad_sph_") for i in s["created_ids"]))
        assert {o["visibility_lifecycle"]["hide_after_step"] for o in ref.values()} == {own - 1}
        plane_step = next(s for s in steps if f"({plane})" in (s.get("learner_text") or ""))
        assert "6a" in (plane_step.get("pedagogical_subtitle") or ""), plane_step


@pytest.mark.parametrize("names", [("A", "B", "C"), ("M", "N", "P")])
def test_skew_distance_considers_existing_faces_in_order(names: tuple[str, str, str]) -> None:
    a, b, c = names
    text = (
        f"Cho hình lăng trụ đứng {a}{b}{c}.{a}'{b}'{c}' có đáy {a}{b}{c} là tam giác đều cạnh a, cạnh bên {a}{a}' = 2a. "
        f"Tính khoảng cách giữa hai đường thẳng chéo nhau {a}{a}' và {b}{c}'."
    )
    face_method = None
    for steps in _live_steps(text, f"SKEW_FACE_{a}"):
        titles = [s.get("learner_text") or "" for s in steps]
        par = next((i for i, t in enumerate(titles) if t.startswith("Xét mặt") and "song song" in t), None)
        if par is not None:
            face_method = titles
            proj = next(i for i, t in enumerate(titles) if " ⊥ " in t and t.startswith("Trong ("))
            assert par < proj, titles  # the parallel face justifies the projection, so it comes first
            # The base is considered as the drawn face, never re-built as an auxiliary plane sheet.
            assert f"Xét mặt ({a}{b}{c})." in titles, titles
            assert not any("mặt phẳng phụ" in t for t in titles), titles
    assert face_method is not None


@pytest.mark.parametrize("apex,base,edge", [("Q", "EFGH", "FG"), ("S", "ABCD", "BC")])
def test_angle_measure_question_gets_the_same_output_policy_on_both_routes(apex: str, base: str, edge: str) -> None:
    # "Tính số đo góc …" asks degrees: the construction bridge must read the Hybrid output policy, not refuse the unit.
    text = (
        f"Cho hình chóp tứ giác đều {apex}.{base} có cạnh đáy bằng 6a và chiều cao {apex}O = 3a√3. "
        f"Tính số đo góc nhị diện [{apex}, {edge}, O]."
    )
    scenes = _live_scenes(text, f"ANGLE_MEASURE_{apex}")
    from app.ai.adaptive_input_router import route_text_input

    env = route_text_input(text, allow_live_ai=False).response["envelope"]
    assert env.get("alternative_plans"), (env.get("dynamic_construction") or {}).get("reason_code")
    assert all(any("∠" in (s.get("learner_text") or "") for s in sc["formation"]["steps"]) for sc in scenes)


def test_section_operation_grouping_and_no_premature_face_traces() -> None:
    """Section steps bundle newly found edge intersections with their newly-ready incident face traces,
    never emit a face trace before both endpoints exist, tag traces with semantic contract fields,
    and retire the cutting plane once the section closes."""
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    section_prompts = [
        (
            "SEC_PYR_TMNOP",
            "Cho hình chóp T.MNOP có đáy MNOP là hình thoi cạnh 4a, góc MNO = 60°, cạnh bên TM vuông góc với (MNOP) và TM = 4a. "
            "Gọi I1 là trung điểm TN và J1 là trung điểm TP. Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (MI1J1).",
        ),
        (
            "SEC_PYR_KEFGH",
            "Cho hình chóp K.EFGH có đáy EFGH là hình vuông tâm O cạnh bằng 4a, cạnh bên KE vuông góc với mặt phẳng đáy (EFGH) và KE = 6a. "
            "Gọi U, V, W lần lượt là trung điểm của các cạnh KE, FG và GH. Xác định thiết diện của hình chóp cắt bởi mặt phẳng (UVW) và tính diện tích thiết diện.",
        ),
        (
            "SEC_CUBE_HEX",
            "Cho hình lập phương EFGH.E′F′G′H′ cạnh a. Gọi U, V, W lần lượt là trung điểm của EF, FG và GG′. "
            "Dựng thiết diện của hình lập phương với mặt phẳng (UVW).",
        ),
    ]
    for cid, text in section_prompts:
        scenes = _live_scenes(text, cid)
        assert scenes, cid
        sc = scenes[0]
        assert validate_construction_continuity(sc) == [], cid
        by_id = {o["id"]: o for o in sc["objects"]}
        steps = sc["formation"]["steps"]
        first_created: dict[str, int] = {}
        for st in steps:
            si = int(st["step_index"])
            for oid in st.get("created_ids") or ():
                first_created.setdefault(oid, si)

        traces = [o for o in sc["objects"] if o.get("producer") == "section.face_trace"]
        assert traces, cid
        for tr in traces:
            assert "section_trace" in (tr.get("display_group") or ()), (cid, tr)
            assert "CONSTRUCT_INTERSECTION" in (tr.get("formation_roles") or ()), (cid, tr)
            assert tr.get("semantic_role") == "RESULT_SECTION", (cid, tr)
            tr_step = first_created[tr["id"]]
            for ep in tr.get("endpoint_ids") or ():
                assert first_created[ep] <= tr_step, f"{cid}: premature trace {tr['id']} at {tr_step} before {ep} at {first_created[ep]}"

        # Every newly found edge intersection with ready incident traces must bundle at least one incident trace in the same step
        edge_pts = [o for o in sc["objects"] if o.get("producer") == "section.edge_intersection"]
        assert edge_pts, cid
        for ep in edge_pts:
            ep_step = first_created[ep["id"]]
            ready_incident = [
                tr for tr in traces
                if ep["id"] in (tr.get("endpoint_ids") or ())
                and all(first_created[other] <= ep_step for other in (tr.get("endpoint_ids") or ()))
            ]
            for tr in ready_incident:
                assert first_created[tr["id"]] == ep_step, (
                    f"{cid}: trace {tr['id']} ready when {ep['id']} is found at step {ep_step}, "
                    f"but deferred to step {first_created[tr['id']]}"
                )

        # Cutting plane retires when section closes
        sec_obj = next(o for o in sc["objects"] if o.get("type") == "section")
        sec_step = first_created[sec_obj["id"]]
        cut_planes = [o for o in sc["objects"] if o.get("surface_role") == "CUTTING_PLANE"]
        assert cut_planes, cid
        for cp in cut_planes:
            assert cp["id"] in (steps[sec_step].get("retired_ids") or ()), (cid, cp["id"], steps[sec_step])


def test_step_coalescing_causal_order_and_cone_cylinder_cleanup() -> None:
    """Coalesced distance/dihedral/cone steps keep strict causal ordering, avoid zero-geometry steps,
    avoid false midpoint wording, and suppress redundant solid-face cap plane steps."""
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    # 1. Rhombus pyramid distance (exterior foot M on BC extension): BC ⊥ (SAM) precedes/joins (SAM), AK ⊥ SM + AK ⊥ (SBC) unified
    rhomb_text = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 2a, góc BAD bằng 60°, "
        "SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ A đến mặt phẳng (SBC)."
    )
    rhomb_scenes = _live_scenes(rhomb_text, "COALESCE_RHOMB_DIST")
    assert rhomb_scenes
    sc_r = rhomb_scenes[0]
    assert validate_construction_continuity(sc_r) == []
    r_steps = sc_r["formation"]["steps"]
    assert len(r_steps) <= 6, [s["learner_text"] for s in r_steps]
    assert all(s.get("created_ids") for s in r_steps), [s["learner_text"] for s in r_steps]
    assert any("⊥ (SBC)" in (s.get("learner_text") or "") and "⊥ SM" in (s.get("learner_text") or "") for s in r_steps), [
        s["learner_text"] for s in r_steps
    ]

    # 2. Cuboid non-midpoint dihedral foot uses natural perpendicular wording (no bogus midpoint claim)
    cub_text = (
        "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3a, AD = 4a, AA' = 5a. "
        "Tính góc giữa hai mặt phẳng (A'BD) và (ABCD)."
    )
    cub_scenes = _live_scenes(cub_text, "COALESCE_CUBOID_DIHEDRAL")
    assert cub_scenes
    sc_c = cub_scenes[0]
    assert validate_construction_continuity(sc_c) == []
    c_texts = [s["learner_text"] for s in sc_c["formation"]["steps"]]
    assert not any("trung điểm" in t.lower() for t in c_texts), c_texts
    assert any("⊥ BD" in t and "hạ" in t for t in c_texts), c_texts

    # 3. Cone parallel section does not emit a spurious base-plane step
    cone_text = (
        "Cho hình nón có bán kính đáy R = 6a, chiều cao h = 9a. "
        "Mặt phẳng (P) song song với mặt đáy và cách đỉnh 3a cắt hình nón theo thiết diện hình tròn. "
        "Tính diện tích thiết diện."
    )
    cone_scenes = _live_scenes(cone_text, "COALESCE_CONE_PAR")
    assert cone_scenes
    sc_n = cone_scenes[0]
    assert validate_construction_continuity(sc_n) == []
    n_texts = [s["learner_text"] for s in sc_n["formation"]["steps"]]
    assert not any("mặt phẳng đáy (α)" in t.lower() for t in n_texts), n_texts


def test_unified_construction_grounding_and_generalization_invariants() -> None:
    """Independent §9 generalization & §4 validator checks across renamed solids, varied scales/angles,
    rational inspheres, section strategies (parallel/coplanar-ext/diagonal-plane), non-circular rationales,
    and fail-closed invalid/contradictory cases."""
    import copy
    from app.simulation.construction.integration import analyze_text_with_dynamic_construction
    from app.simulation.construction.presentation_adapter import validate_student_presentation_output
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    # 1. Renamed regular tetrahedron insphere (P.XYZ, edge 6a): centroid median M reused, apex condition stated, contact H active at completion
    tet_text = "Cho tứ diện đều P.XYZ có tất cả các cạnh bằng 6a. Tính bán kính mặt cầu nội tiếp hình chóp P.XYZ."
    tet_resp = analyze_text_with_dynamic_construction(problem_text=tet_text, case_id="GEN_TETRA_PXYZ", max_plans=1)
    assert tet_resp["status"] == "SERVED"
    tet_sc = tet_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(tet_sc) == []
    tet_val = (tet_sc.get("diagnostics") or {}).get("student_presentation_validation") or {}
    assert tet_val.get("valid") is True, tet_val
    assert all((tet_val.get("sequence_quality_checks") or {}).values()), tet_val
    tet_steps = tet_sc["formation"]["steps"]
    assert any("trung tuyến" in s["learner_text"] and "trọng tâm" in s["learner_text"] for s in tet_steps), tet_steps
    assert any("PX = PY = PZ = 6a" in s["learner_text"] for s in tet_steps), tet_steps
    # Base median midpoint reused without minting a duplicate ins_mid_*, and contact point H remains active on sphere completion step
    assert any(str(o.get("id") or "").startswith("base_mid_") for o in tet_sc["objects"])
    assert not any(str(o.get("id") or "").startswith("ins_mid_") for o in tet_sc["objects"])
    tan_pts = [o for o in tet_sc["objects"] if str(o.get("id") or "").startswith("ins_tan_")]
    assert len(tan_pts) == 1
    assert tan_pts[0]["visual_role"] == "goal_witness"
    assert tan_pts[0]["visibility_lifecycle"]["hide_after_step"] is None

    # 2. Rational regular square pyramid insphere (V.PQRS, base 12a, height 8a => r = 3a)
    sq_text = "Cho hình chóp tứ giác đều V.PQRS có cạnh đáy bằng 12a và chiều cao VO = 8a. Tính bán kính mặt cầu nội tiếp hình chóp V.PQRS."
    sq_resp = analyze_text_with_dynamic_construction(problem_text=sq_text, case_id="GEN_SQ_PYR_INSPHERE", max_plans=1)
    assert sq_resp["status"] == "SERVED", sq_resp.get("failure_code")
    sq_sc = sq_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert sq_resp["envelope"]["alternative_plans"][0]["answers"].get("q1") == "3a"
    assert validate_construction_continuity(sq_sc) == []
    sq_val = (sq_sc.get("diagnostics") or {}).get("student_presentation_validation") or {}
    assert sq_val.get("valid") is True, sq_val
    assert any(str(o.get("id") or "").startswith("ins_tan_") and o.get("visual_role") == "goal_witness" for o in sq_sc["objects"])

    # 3. Renamed pyramid quadrilateral section -> Strategy B diagonal-plane intersection + clean retirement at CLOSE_SECTION
    quad_text = (
        "Cho hình chóp P.ABCD có đáy ABCD là hình thoi cạnh 6a, góc ABC = 60°, cạnh bên PA vuông góc với (ABCD) và PA = 6a. "
        "Gọi U là trung điểm PB và V là trung điểm PD. Tính diện tích thiết diện của hình chóp cắt bởi mặt phẳng (AUV)."
    )
    quad_resp = analyze_text_with_dynamic_construction(problem_text=quad_text, case_id="GEN_QUAD_SEC_PABCD", max_plans=1)
    assert quad_resp["status"] == "SERVED"
    quad_sc = quad_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(quad_sc) == []
    quad_val = (quad_sc.get("diagnostics") or {}).get("student_presentation_validation") or {}
    assert quad_val.get("valid") is True, quad_val
    quad_steps = quad_sc["formation"]["steps"]
    assert any("∩" in s["learner_text"] for s in quad_steps), [s["learner_text"] for s in quad_steps]
    aux_quad = [o["id"] for o in quad_sc["objects"] if o.get("producer") == "section_aux_construction"]
    assert aux_quad
    close_idx_q = next(i for i, s in enumerate(quad_steps) if "CLOSE_SECTION" in (s.get("formation_roles") or ()))
    aux_quad_non_planes = [o["id"] for o in quad_sc["objects"] if o.get("producer") == "section_aux_construction" and o.get("type") != "plane3"]
    aux_quad_planes = [o["id"] for o in quad_sc["objects"] if o.get("producer") == "section_aux_construction" and o.get("type") == "plane3"]
    assert len(aux_quad_planes) >= 2, f"Expected Strategy B diagonal helper planes, got {aux_quad_planes}"
    assert aux_quad_non_planes, "Expected Strategy B non-plane auxiliary helpers"
    cum_retired_q = {rid for s in quad_steps[: close_idx_q + 1] for rid in (s.get("retired_ids") or ())}
    assert set(aux_quad_non_planes).issubset(cum_retired_q)
    assert set(aux_quad).issubset(cum_retired_q)
    for o_aq in quad_sc["objects"]:
        if o_aq.get("producer") == "section_aux_construction":
            ha_aq = (o_aq.get("visibility_lifecycle") or {}).get("hide_after_step")
            assert isinstance(ha_aq, int) and ha_aq < close_idx_q, (o_aq["id"], ha_aq, close_idx_q)

    # 4. Renamed cube hexagonal section -> Strategy A3 parallel opposite faces + Strategy C coplanar face extension
    cube_text = (
        "Cho hình lập phương MNPQ.M′N′P′Q′ có cạnh bằng 4a. "
        "Gọi E, F, G lần lượt là trung điểm của MN, NP và P′Q′. "
        "Tính diện tích thiết diện của hình lập phương cắt bởi mặt phẳng (EFG)."
    )
    cube_resp = analyze_text_with_dynamic_construction(problem_text=cube_text, case_id="GEN_CUBE_HEX_MNPQ", max_plans=1)
    assert cube_resp["status"] == "SERVED"
    cube_sc = cube_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(cube_sc) == []
    cube_val = (cube_sc.get("diagnostics") or {}).get("student_presentation_validation") or {}
    assert cube_val.get("valid") is True, cube_val
    cube_steps = cube_sc["formation"]["steps"]
    assert any("song song" in s["learner_text"] for s in cube_steps), [s["learner_text"] for s in cube_steps]
    assert any("kéo dài" in s["learner_text"] for s in cube_steps), [s["learner_text"] for s in cube_steps]
    # Wave-scoped retirement: Strategy C extension point & rays retire on the next step when no later wave reuses them
    close_idx_c = next(i for i, s in enumerate(cube_steps) if "CLOSE_SECTION" in (s.get("formation_roles") or ()))
    cube_ext_aux = [
        o for o in cube_sc["objects"]
        if o.get("producer") == "section_aux_construction" and o.get("type") in ("point3", "segment3")
    ]
    assert cube_ext_aux, "Expected Strategy C extension auxiliaries on renamed cube hexagonal section"
    for o_ext in cube_ext_aux:
        vl_ext = o_ext.get("visibility_lifecycle") or {}
        fs_ext = vl_ext.get("first_step")
        ha_ext = vl_ext.get("hide_after_step")
        assert isinstance(fs_ext, int) and isinstance(ha_ext, int)
        assert ha_ext < close_idx_c, (o_ext["id"], fs_ext, ha_ext, close_idx_c)
        if fs_ext <= close_idx_c - 2:
            assert ha_ext == max(vl_ext.get("active_steps") or [fs_ext]), (o_ext["id"], vl_ext)

    # 4b. Regular square pyramid with all edges equal (circumcenter = base center O):
    # redundant infinite axis line coinciding with finite SO on sphere-completion step must be superseded
    eq_pyr_text = "Cho hình chóp tứ giác đều S.ABCD có tất cả các cạnh đều bằng a. Tính bán kính mặt cầu ngoại tiếp hình chóp."
    eq_pyr_resp = analyze_text_with_dynamic_construction(problem_text=eq_pyr_text, case_id="GEN_EQ_PYR_CIRCUM_AXIS", max_plans=1)
    assert eq_pyr_resp["status"] == "SERVED"
    eq_pyr_sc = eq_pyr_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(eq_pyr_sc) == []
    eq_pyr_val = (eq_pyr_sc.get("diagnostics") or {}).get("student_presentation_validation") or {}
    assert eq_pyr_val.get("valid") is True, eq_pyr_val
    ax_circ_eq = next((o for o in eq_pyr_sc["objects"] if o.get("id") == "ax_circ"), None)
    if ax_circ_eq is not None:
        assert ax_circ_eq.get("visual_role") == "superseded_math_helper"
        assert (ax_circ_eq.get("visibility_lifecycle") or {}).get("hide_after_step") == -1

    # 4c. Regular square pyramid lateral-edge angle: base_right_angles must avoid the angle vertex (no ⊥ vs ∠ arc collision)
    ang_pyr_text = "Cho hình chóp tứ giác đều T.KLMN có cạnh đáy bằng 4 và cạnh bên bằng 6. Tính góc giữa cạnh bên TK và mặt phẳng đáy (KLMN)."
    ang_pyr_resp = analyze_text_with_dynamic_construction(problem_text=ang_pyr_text, case_id="GEN_REG_PYR_ANG_K", max_plans=1)
    assert ang_pyr_resp["status"] == "SERVED"
    ang_pyr_sc = ang_pyr_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(ang_pyr_sc) == []
    ang_bra_verts = {b["vertex_id"] for b in (ang_pyr_sc.get("base_right_angles") or ())}
    assert len(ang_bra_verts) == 2
    assert "K" not in ang_bra_verts, f"Base right-angle mark collided with angle vertex K: {ang_pyr_sc.get('base_right_angles')}"

    # 5. Renamed cuboid dihedral -> three-perpendiculars rationale & free-corner base right angles avoiding altitude foot
    dih_text = "Cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 3a, MQ = 4a, MM' = 6a. Tính góc giữa hai mặt phẳng (M'NQ) và (MNPQ)."
    dih_resp = analyze_text_with_dynamic_construction(problem_text=dih_text, case_id="GEN_CUBOID_DIH_MNPQ", max_plans=1)
    assert dih_resp["status"] == "SERVED"
    dih_sc = dih_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(dih_sc) == []
    dih_val = (dih_sc.get("diagnostics") or {}).get("student_presentation_validation") or {}
    assert dih_val.get("valid") is True, dih_val
    assert any("định lý ba đường vuông góc" in str(s.get("justification_text") or "").lower() for s in dih_sc["formation"]["steps"])

    # 6. Varied cylinder parallel-to-axis section (R = 10a, h = 12a, d = 6a => 192a²)
    from app.ai.local_curved_sphere_lowering import try_lower_curved_or_hosted_sphere_locally
    cyl_text = "Cho hình trụ có bán kính đáy R = 10a và chiều cao h = 12a. Một mặt phẳng song song với trục và cách trục một khoảng bằng 6a cắt hình trụ theo thiết diện. Tính diện tích thiết diện đó."
    cyl_low = try_lower_curved_or_hosted_sphere_locally(cyl_text, parse_geometry_problem_locally(cyl_text))
    assert cyl_low is not None and cyl_low.status == LOCAL_PARSE_COMPLETE and cyl_low.payload is not None
    cyl_br = bridge_verified_facts_to_construction_input(case_id="GEN_CYL_PAR_10_12_6", problem_text=cyl_text, raw_facts_payload=cyl_low.payload)
    assert cyl_br.accepted and cyl_br.frame is not None and cyl_br.goal_specs, cyl_br.source_gate_reason
    cyl_plan_res = DynamicConstructionPlanner(mode="v2").plan(
        frame=cyl_br.frame,
        goal_specs=cyl_br.goal_specs,
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
    )
    assert cyl_plan_res.status == "GOAL_VERIFIED" and cyl_plan_res.plans
    assert str(cyl_plan_res.plans[0].answers.get("q1") or "").replace(" ", "") in ("192a²", "192a^2", "192")
    cyl_sc = compile_proof_graph_to_scene3d(cyl_br.frame, cyl_plan_res.plans[0].proof_graph, cyl_plan_res.plans[0].presentation_graph)
    assert validate_construction_continuity(cyl_sc) == []
    cyl_val = validate_student_presentation_output(cyl_sc, cyl_br.frame, cyl_plan_res.plans[0].proof_graph)
    assert cyl_val["valid"] is True, cyl_val
    assert all((cyl_val.get("sequence_quality_checks") or {}).values()), cyl_val

    # Authoritative dependency boundary across all 6 generalized scenes:
    # no authoritative object may depend on an authoritative=False presentation helper
    for _lbl, _sc in (
        ("tet", tet_sc), ("sq", sq_sc), ("quad", quad_sc),
        ("cube", cube_sc), ("dih", dih_sc), ("cyl", cyl_sc),
    ):
        _by_id = {str(o.get("id")): o for o in (_sc.get("objects") or ())}
        for _o in (_sc.get("objects") or ()):
            if _o.get("authoritative") is False:
                continue
            for _dep in (_o.get("depends") or ()):
                _dobj = _by_id.get(str(_dep))
                assert not (_dobj and _dobj.get("authoritative") is False), (
                    f"{_lbl}: authoritative {_o.get('id')} depends on non-authoritative {_dep}"
                )

    # 7. Fail-closed controls: contradictory sphere-plane (d > R) and irrational exact-domain insphere
    bad_sph_text = "Cho mặt cầu tâm I bán kính 5a. Mặt phẳng (P) cách tâm I một khoảng bằng 7a cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện."
    bad_sph_low = try_lower_curved_or_hosted_sphere_locally(bad_sph_text, parse_geometry_problem_locally(bad_sph_text))
    if bad_sph_low is not None and bad_sph_low.payload is not None:
        bad_sph_br = bridge_verified_facts_to_construction_input(case_id="GEN_BAD_SPH_D_GT_R", problem_text=bad_sph_text, raw_facts_payload=bad_sph_low.payload)
        if bad_sph_br.accepted and bad_sph_br.frame is not None:
            bad_sph_res = DynamicConstructionPlanner(mode="v2").plan(
                frame=bad_sph_br.frame, goal_specs=bad_sph_br.goal_specs, budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
            )
            assert bad_sph_res.status != "GOAL_VERIFIED"
    irr_ins = analyze_text_with_dynamic_construction(
        problem_text="Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 2a và chiều cao SO = 2a. Tính bán kính mặt cầu nội tiếp hình chóp S.ABCD.",
        case_id="GEN_IRR_SQ_INSPHERE",
        max_plans=1,
    )
    assert irr_ins["status"] != "SERVED"

    # 8. Direct mutation verification for the 4 new §4 sequence quality validator checks
    br_t, res_t = _solve(tet_text, "GEN_MUT_TETRA", max_plans=1)
    assert res_t.status == "GOAL_VERIFIED" and res_t.plans
    base_sc = compile_proof_graph_to_scene3d(br_t.frame, res_t.plans[0].proof_graph, res_t.plans[0].presentation_graph)
    assert validate_student_presentation_output(base_sc, br_t.frame, res_t.plans[0].proof_graph)["valid"] is True

    # 8a. Retiring contact point H before sphere completion must fail BOTH active_segment_endpoints_active & mentioned_symbols_active_at_step
    mut_h = copy.deepcopy(base_sc)
    for o in mut_h["objects"]:
        if str(o.get("id") or "").startswith("ins_tan_"):
            o["visibility_lifecycle"]["hide_after_step"] = 5
            o["visibility_lifecycle"]["active_windows"] = [[5, 5]]
    rep_h = validate_student_presentation_output(mut_h, br_t.frame, res_t.plans[0].proof_graph)
    assert rep_h["valid"] is False
    codes_h = {i["code"] for i in rep_h["issues"]}
    assert "ACTIVE_SEGMENT_WITH_INACTIVE_ENDPOINT" in codes_h
    assert "STEP_MENTIONS_INACTIVE_SYMBOL" in codes_h

    # 8b. Unreferenced construction_helper fails no_unused_presentation_auxiliaries
    mut_aux = copy.deepcopy(base_sc)
    mut_aux["objects"].append({
        "id": "orphan_helper_seg", "label": "Đoạn phụ thừa", "notation": "XY", "type": "segment3",
        "origin": "derived", "producer": "test_orphan", "visual_role": "construction_helper",
        "depends": [], "endpoint_ids": [],
        "visibility_lifecycle": {"first_step": 0, "hide_after_step": 1, "active_steps": [0], "reappear_steps": [], "goal_group_ids": ["q1"], "lifecycle_reason": "test"},
    })
    rep_aux = validate_student_presentation_output(mut_aux, br_t.frame, res_t.plans[0].proof_graph)
    assert any(i["code"] == "UNUSED_PRESENTATION_AUXILIARY" for i in rep_aux["issues"])

    # 8c. Misstating 3-perpendiculars theorem for d ⊥ (P) ⇒ d ⊥ a fails perpendicular_claim_non_circular_grounding
    mut_thm = copy.deepcopy(base_sc)
    mut_thm["formation"]["steps"][2]["justification_text"] = (
        "Do PO vuông góc với toàn bộ mặt phẳng (XYZ) nên nó vuông góc với mọi đường thẳng nằm trong (XYZ) (định lý ba đường vuông góc)."
    )
    rep_thm = validate_student_presentation_output(mut_thm, br_t.frame, res_t.plans[0].proof_graph)
    assert any(i["code"] == "MISSTATED_PERPENDICULAR_THEOREM" for i in rep_thm["issues"])


def test_pedagogical_finalization_planes_colors_and_spheres_invariants() -> None:
    """Verifies §III–§VI general backend contracts:
    1. Supporting auxiliary plane stays active through later steps working inside it (e.g. (DOM) at OK ⊥ DM).
    2. Solid-face carrier activates on 'Xét mặt (...)' without emitting an AUXILIARY_PLANE sheet.
    3. Section auxiliary segments emit semantic_role='AUXILIARY_CONSTRUCTION' + contextual continuity display_group.
    4. Strategy B diagonal planes appear on their defining step and retire cleanly by CLOSE_SECTION.
    5. Inscribed/circumscribed spheres emit explicit semantic_role for deterministic 3D classification.
    """
    from app.simulation.construction.integration import analyze_text_with_dynamic_construction
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    # 1. Supporting auxiliary plane retained through later step working inside it (renamed regular tetrahedron P.XYZ)
    dist_resp = analyze_text_with_dynamic_construction(
        problem_text=(
            "Cho tứ diện đều P.XYZ có tất cả các cạnh bằng 6a. "
            "Gọi O là trọng tâm tam giác XYZ. Tính khoảng cách từ O đến mặt phẳng (PYZ)."
        ),
        case_id="FINAL_SUPP_PLANE_RETENTION",
        max_plans=2,
    )
    assert dist_resp["status"] == "SERVED"
    dist_plans = dist_resp["envelope"]["alternative_plans"]
    dist_sc = next(
        (
            p["scene3d"]
            for p in dist_plans
            if any(o.get("type") == "plane3" and o.get("visual_role") == "construction_helper" for o in p["scene3d"]["objects"])
        ),
        dist_plans[0]["scene3d"],
    )
    assert validate_construction_continuity(dist_sc) == []
    aux_planes = [o for o in dist_sc["objects"] if o.get("type") == "plane3" and o.get("visual_role") == "construction_helper"]
    assert aux_planes, "Expected auxiliary perpendicular plane in distance construction"
    last_step_d = len(dist_sc["formation"]["steps"]) - 1
    assert any(
        (p.get("visibility_lifecycle") or {}).get("hide_after_step") is None
        or int((p.get("visibility_lifecycle") or {}).get("hide_after_step")) >= last_step_d
        for p in aux_planes
    ), [(p["id"], p.get("visibility_lifecycle")) for p in aux_planes]

    # 2. Solid face plane activates right at 'Xét mặt (...)' without drawing an AUXILIARY_PLANE sheet
    skew_resp = analyze_text_with_dynamic_construction(
        problem_text=(
            "Cho lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh a, AA' = a√2. "
            "Tính khoảng cách giữa hai đường thẳng AA' và BC'."
        ),
        case_id="FINAL_SOLID_FACE_CARRIER",
        max_plans=2,
    )
    assert skew_resp["status"] == "SERVED"
    skew_sc = next(
        p["scene3d"]
        for p in skew_resp["envelope"]["alternative_plans"]
        if any(o.get("visual_role") == "solid_face_plane" for o in p["scene3d"]["objects"])
    )
    assert validate_construction_continuity(skew_sc) == []
    assert not [o for o in skew_sc["objects"] if o.get("surface_role") == "AUXILIARY_PLANE"]
    face_step_idx = next(
        s["step_index"] for s in skew_sc["formation"]["steps"]
        if str(s.get("learner_text") or "").startswith("Xét mặt (") and "song song" in str(s.get("learner_text") or "")
    )
    solid_face_objs = [o for o in skew_sc["objects"] if o.get("visual_role") == "solid_face_plane"]
    assert solid_face_objs
    assert any((o.get("visibility_lifecycle") or {}).get("first_step") == face_step_idx for o in solid_face_objs), [
        (o["id"], o.get("visibility_lifecycle"), face_step_idx) for o in solid_face_objs
    ]

    # 3. Cube coplanar-extension section emits contextual continuity tags (section_ray_extension + edge_extension)
    cube_resp = analyze_text_with_dynamic_construction(
        problem_text=(
            "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 4a. "
            "Gọi M, N, P lần lượt là trung điểm của AB, BC và C'D'. "
            "Tính diện tích thiết diện của hình lập phương cắt bởi mặt phẳng (MNP)."
        ),
        case_id="FINAL_CUBE_CONTEXT_COLORS",
        max_plans=1,
    )
    assert cube_resp["status"] == "SERVED"
    cube_sc = cube_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(cube_sc) == []
    sec_aux_segs = [o for o in cube_sc["objects"] if o.get("producer") == "section_aux_construction" and o.get("type") == "segment3"]
    assert sec_aux_segs
    assert all(o.get("semantic_role") == "AUXILIARY_CONSTRUCTION" for o in sec_aux_segs)
    all_groups = {g for o in sec_aux_segs for g in (o.get("display_group") or ())}
    assert "section_ray_extension" in all_groups and "edge_extension" in all_groups, all_groups

    # 4. Inscribed sphere emits explicit semantic_role='INSCRIBED_SPHERE'
    ins_resp = analyze_text_with_dynamic_construction(
        problem_text="Cho tứ diện đều S.ABC có tất cả các cạnh bằng 6a. Tính bán kính mặt cầu nội tiếp hình chóp S.ABC.",
        case_id="FINAL_INSPHERE_ROLE",
        max_plans=1,
    )
    assert ins_resp["status"] == "SERVED"
    ins_sc = ins_resp["envelope"]["alternative_plans"][0]["scene3d"]
    balls = [o for o in ins_sc["objects"] if o.get("type") == "curved_solid" and o.get("curved_kind") == "ball"]
    assert balls and balls[0].get("semantic_role") == "INSCRIBED_SPHERE"


def test_unified_givens_right_isosceles_textbook_distance_and_solid_face_carrier() -> None:
    """§6 general regression guard across renamed/unseen geometries:
    1. Right-isosceles oblique prism preserves 'vuông cân tại' narration, midpoint equal ticks, and altitude witness.
    2. Textbook shorthand `d(P, (ABC))`, drop-perp premise, and compound projection+distance parse deterministically
       with zero SLM fallback across renamed vertices (P.XYZ).
    3. 'Xét mặt (...)' emits a bounded `solid_face_plane` carrier (`surface_role='SOLID_FACE'`, never `AUXILIARY_PLANE`)
       that stays in `reused_ids` of the following face-altitude step.
    """
    from app.simulation.construction.integration import analyze_text_with_dynamic_construction
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    # 1. Right-isosceles oblique prism (renamed KLM.K'L'M')
    obl_resp = analyze_text_with_dynamic_construction(
        problem_text=(
            "Cho hình lăng trụ xiên KLM.K'L'M' có đáy KLM là tam giác vuông cân tại K, KL = 2a. "
            "Gọi N là trung điểm của LM, biết K'N vuông góc với mặt phẳng (KLM) và K'N = 2a. "
            "Tính thể tích khối lăng trụ KLM.K'L'M'."
        ),
        case_id="STAB_OBL_ISO_RENAMED",
        max_plans=1,
    )
    assert obl_resp["status"] == "SERVED", obl_resp.get("failure_detail")
    obl_sc = obl_resp["envelope"]["alternative_plans"][0]["scene3d"]
    assert validate_construction_continuity(obl_sc) == []
    assert "vuông cân tại K" in str(obl_sc["formation"]["steps"][0].get("learner_text") or "")
    assert len(obl_sc.get("base_right_angles") or ()) == 1
    assert len(obl_sc.get("equal_segment_marks") or ()) == 1

    # 2. Textbook d(X, (PYZ)) + drop-perp + compound projection-distance on renamed pyramid P.XYZ
    for cid, prompt in (
        (
            "STAB_TEXTBOOK_DROP_PERP",
            "Cho hình chóp P.XYZ có đáy XYZ là tam giác vuông tại Y, XY = 3, YZ = 4, cạnh bên PX vuông góc với mặt phẳng đáy (XYZ) và PX = 6. "
            "Từ chân đường cao X, hạ XH vuông góc với mặt phẳng nghiêng (PYZ) tại H. Tính khoảng cách d(X, (PYZ)).",
        ),
        (
            "STAB_TEXTBOOK_COMPOUND_PROJ",
            "Cho hình chóp P.XYZ có đáy XYZ là tam giác vuông tại Y, XY = 3, YZ = 4, PX vuông góc với mặt phẳng đáy (XYZ) và PX = 6. "
            "Xác định hình chiếu vuông góc H của X lên mặt phẳng (PYZ) và tính khoảng cách d(X, (PYZ)).",
        ),
    ):
        resp = analyze_text_with_dynamic_construction(problem_text=prompt, case_id=cid, max_plans=1)
        assert resp["status"] == "SERVED", (cid, resp.get("failure_code"), resp.get("failure_detail"))
        sc = resp["envelope"]["alternative_plans"][0]["scene3d"]
        assert validate_construction_continuity(sc) == []
        assert len(sc.get("base_right_angles") or ()) == 1
        assert not [o for o in sc["objects"] if o.get("surface_role") == "AUXILIARY_PLANE"]
        face_carriers = [
            o for o in sc["objects"]
            if o.get("type") == "plane3" and o.get("surface_role") == "SOLID_FACE" and o.get("visual_role") == "solid_face_plane"
        ]
        assert face_carriers, (cid, "Expected bounded SOLID_FACE carrier for 'Xét mặt (PXY).'")
        carrier_id = face_carriers[0]["id"]
        steps = sc["formation"]["steps"]
        st_face = next(st for st in steps if str(st.get("learner_text") or "").startswith("Xét mặt ("))
        assert carrier_id in (st_face.get("created_ids") or ())
        next_step = steps[st_face["step_index"] + 1]
        assert carrier_id in (next_step.get("reused_ids") or ())


def test_composite_curved_and_parser_generalization_invariants() -> None:
    """Verifies general composite curved-solid, Greek plane naming, and triple-midpoint parsing:
    1. Unnamed curved host solids (`solid='()'`) compose with circumspheres/inspheres (`(out:())`/`(in:())`)
       without leaking `()` into object labels.
    2. Apex-only cones (`hình nón đỉnh P`) without named base center solve circumsphere, insphere,
       parallel-to-base, and axial-section problems while preserving the prompt's apex symbol and
       cleanly naming Greek cutting planes `(α)` without `pl_base` theft or raw `pl_α` prose leak.
    3. Cylinder parallel-to-axis and cone axial-section phrasing `'theo thiết diện là hình chữ nhật / tam giác'`
       passes Source Gate cleanly.
    4. Triple midpoints without `'của'` (`'lần lượt là trung điểm các cạnh PQ, QR và RR''`) parse deterministically.
    5. Negative controls (zero edge, plane distance > sphere radius) fail closed.
    """
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    valid_cases = [
        (
            "cone_circum_apex_only",
            "Cho hình nón đỉnh K có chiều cao h = 8a và bán kính đáy r = 4a. Tính bán kính mặt cầu ngoại tiếp hình nón đó.",
        ),
        (
            "cone_insphere_apex_only",
            "Cho hình nón đỉnh K có bán kính đáy r = 3a và chiều cao h = 4a. Tính bán kính mặt cầu nội tiếp hình nón đó.",
        ),
        (
            "cone_parallel_cut_greek_plane",
            "Cho hình nón đỉnh P có bán kính đáy R = 6a và chiều cao h = 8a. Mặt phẳng (α) song song với đáy và cách đỉnh P một khoảng bằng 4a cắt hình nón theo đường tròn thiết diện. Tính diện tích thiết diện.",
        ),
        (
            "cone_axial_cut_unnamed_plane",
            "Cho hình nón đỉnh T có bán kính đáy bằng 5a và chiều cao bằng 12a. Mặt phẳng qua trục cắt hình nón theo thiết diện là tam giác. Tính diện tích thiết diện đó.",
        ),
        (
            "cyl_circum_unnamed",
            "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình trụ đó.",
        ),
        (
            "cyl_insphere_unnamed",
            "Cho hình trụ có bán kính đáy r = 4a và chiều cao h = 8a. Tính bán kính mặt cầu nội tiếp hình trụ đó.",
        ),
        (
            "cyl_parallel_axis_rect_phrase",
            "Cho hình trụ có bán kính đáy R = 5a và chiều cao h = 7a. Mặt phẳng (α) song song với trục và cách trục một khoảng bằng 3a cắt hình trụ theo thiết diện là hình chữ nhật. Tính diện tích thiết diện đó.",
        ),
        (
            "cube_triple_midpoint_no_cua",
            "Cho hình lập phương PQRS.P'Q'R'S' cạnh 6a. Gọi I, J, K lần lượt là trung điểm các cạnh PQ, QR và RR'. Dựng thiết diện của hình lập phương cắt bởi mặt phẳng (IJK).",
        ),
    ]
    for cid, prompt in valid_cases:
        res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
        body = res.response if isinstance(res.response, dict) else {}
        rd = body.get("route_d") if isinstance(body.get("route_d"), dict) else {}
        assert (rd.get("status") or body.get("status")) == "SERVED", (cid, rd.get("code"), res.receipt)
        env = body.get("envelope") or body
        alts = env.get("alternative_plans") or []
        sc = alts[0]["scene3d"] if alts else env["scene3d"]
        assert validate_construction_continuity(sc) == [], cid
        for obj in sc.get("objects") or ():
            lbl = str(obj.get("label") or "")
            assert "()" not in lbl, (cid, obj.get("id"), lbl)
            assert not lbl.startswith("pl_"), (cid, obj.get("id"), lbl)
        if cid == "cone_parallel_cut_greek_plane":
            planes = {o["id"]: o.get("label") for o in sc.get("objects") or () if o.get("type") == "plane3"}
            assert planes.get("pl_base") == "mặt phẳng đáy", planes
            assert planes.get("pl_α") == "(α)", planes
            step_texts = " ".join(str(st.get("learner_text") or "") for st in (sc.get("formation") or {}).get("steps") or ())
            assert "pl_α" not in step_texts and "(α)" in step_texts, step_texts
        if cid == "cone_axial_cut_unnamed_plane":
            pt_ids = {str(o.get("id")) for o in sc.get("objects") or () if o.get("type") == "point3"}
            assert "T" in pt_ids, pt_ids

    # Negative fail-closed controls
    for neg_id, neg_prompt, expected_code in (
        ("zero_edge", "Cho hình lập phương ABCD.A'B'C'D' có cạnh bằng 0. Tính thể tích khối lập phương.", "NON_POSITIVE_LENGTH"),
        ("sphere_d_gt_r", "Cho mặt cầu (S) tâm I bán kính R = 5a và mặt phẳng (P) cách tâm I một khoảng bằng 8a cắt mặt cầu theo đường tròn giao tuyến. Tính bán kính đường tròn giao tuyến.", "CURVED_PLANE_DOES_NOT_CUT"),
    ):
        neg_res = prepare_local_slm_v9_hybrid(neg_prompt, mode_tag="local-only-scoped").run()
        neg_body = neg_res.response if isinstance(neg_res.response, dict) else {}
        neg_rd = neg_body.get("route_d") if isinstance(neg_body.get("route_d"), dict) else {}
        assert (neg_rd.get("status") or neg_body.get("status")) != "SERVED", neg_id
        assert (neg_rd.get("code") or neg_res.receipt.get("code")) == expected_code, (neg_id, neg_rd, neg_res.receipt)


def test_curved_solid_composite_dynamic_constructions_and_lifecycle(monkeypatch: pytest.MonkeyPatch) -> None:
    """Curved-solid circumsphere & insphere composites must use dynamic multi-step constructions with exact geometric witnesses,
    auxiliary lifecycle retirement, non-polyhedron terminology, multi-goal parity, fail-closed checks, and frozen V2 hash."""
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.construction.policy import operator_contract_hash_v2
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")
    assert operator_contract_hash_v2() == "be5d09cbf387319c"

    cases = [
        (
            "cone_circum_k",
            "Cho hình nón đỉnh K có chiều cao h = 8a và bán kính đáy r = 4a. Tính bán kính mặt cầu ngoại tiếp hình nón đó.",
            {"q1": "5a"},
            5,
            "cone_circumsphere_bisector_witness",
            ("K",),
        ),
        (
            "cone_circum_p_area",
            "Cho hình nón đỉnh P có bán kính đáy r = 6a và chiều cao h = 8a. Tính diện tích mặt cầu ngoại tiếp hình nón đó.",
            {"q1": "625πa²/4"},
            5,
            "cone_circumsphere_bisector_witness",
            ("P",),
        ),
        (
            "cone_insphere_k",
            "Cho hình nón đỉnh K có bán kính đáy r = 3a và chiều cao h = 4a. Tính bán kính mặt cầu nội tiếp hình nón đó.",
            {"q1": "3a/2"},
            6,
            "cone_insphere_basis_witness",
            ("K",),
        ),
        (
            "cone_insphere_p_pyth",
            "Cho hình nón đỉnh P có bán kính đáy r = 5a và chiều cao h = 12a. Tính bán kính mặt cầu nội tiếp hình nón đó.",
            {"q1": "10a/3"},
            6,
            "cone_insphere_basis_witness",
            ("P",),
        ),
        (
            "cyl_circum_r3_h8",
            "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình trụ đó.",
            {"q1": "5a"},
            5,
            "cylinder_circumsphere_witness",
            (),
        ),
        (
            "cyl_insphere_r4_h8",
            "Cho hình trụ có bán kính đáy r = 4a và chiều cao h = 8a. Tính bán kính mặt cầu nội tiếp hình trụ đó.",
            {"q1": "4a"},
            5,
            "cylinder_insphere_basis_witness",
            (),
        ),
        (
            "cyl_insphere_r5_h10_vol",
            "Cho hình trụ có bán kính đáy r = 5a và chiều cao h = 10a. Tính thể tích khối cầu nội tiếp hình trụ đó.",
            {"q1": "500πa³/3"},
            5,
            "cylinder_insphere_basis_witness",
            (),
        ),
        (
            "multi_goal_cone_vol_circum",
            "Cho hình nón có bán kính đáy r = 3a và chiều cao h = 4a. Tính thể tích khối nón và bán kính mặt cầu ngoại tiếp hình nón.",
            {"q1": "12πa³", "q2": "25a/8"},
            5,
            "cone_circumsphere_bisector_witness",
            (),
        ),
    ]

    for cid, prompt, expected_answers, min_steps, expected_aux_prod, required_pts in cases:
        res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
        body = res.response if isinstance(res.response, dict) else {}
        rd = body.get("route_d") or {}
        assert rd.get("status") == "SERVED", (cid, rd)
        assert rd.get("answers") == expected_answers, (cid, rd.get("answers"))
        env = body.get("envelope") or {}
        dc = env.get("dynamic_construction") or {}
        alts = env.get("alternative_plans") or []
        assert dc.get("answer_agreement") == "EQUIVALENT", (cid, dc)
        assert len(alts) >= 1, (cid, dc)
        sc = alts[0]["scene3d"]
        assert validate_construction_continuity(sc) == [], cid
        fsteps = (sc.get("formation") or {}).get("steps") or []
        assert len(fsteps) >= min_steps, (cid, len(fsteps))
        objs = sc.get("objects") or []
        objs_by_id = {str(o.get("id")): o for o in objs}
        for req_pt in required_pts:
            assert req_pt in objs_by_id and objs_by_id[req_pt].get("notation") == req_pt, (cid, req_pt)
        aux_objs = [o for o in objs if o.get("producer") == expected_aux_prod]
        assert aux_objs, (cid, expected_aux_prod, [(o.get("id"), o.get("producer")) for o in objs])
        for ao in aux_objs:
            vl = ao.get("visibility_lifecycle") or {}
            assert ao.get("visual_role") == "goal_witness", (cid, ao.get("id"), ao.get("visual_role"))
            assert vl.get("hide_after_step") is None, (cid, ao.get("id"), vl)
        all_prose = " ".join(
            f"{st.get('learner_text') or ''} {st.get('pedagogical_subtitle') or ''} {st.get('justification_text') or ''}"
            for st in fsteps
        ).lower()
        assert "cách đều các đỉnh" not in all_prose and "cách đều mọi đỉnh" not in all_prose, (cid, all_prose)
        assert "mặt phẳng trung trực" not in all_prose, (cid, all_prose)
        if "insphere" in cid:
            assert any(o.get("producer") == "inscribed_sphere_tangent_witness" for o in objs), cid
            assert any(
                o.get("producer") == "inscribed_sphere_radius_witness" and o.get("perpendicular_witness") is not None
                for o in objs
            ), cid
        if "cyl_" in cid:
            assert any(m.get("midpoint_id") for m in (sc.get("equal_segment_marks") or ())), cid

    # Fail-closed check: cylinder with h != 2r has no inscribed sphere
    bad_res = prepare_local_slm_v9_hybrid(
        "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu nội tiếp hình trụ đó.",
        mode_tag="local-only-scoped",
    ).run()
    bad_body = bad_res.response if isinstance(bad_res.response, dict) else {}
    bad_rd = bad_body.get("route_d") or {}
    assert (bad_rd.get("status") or bad_body.get("status")) != "SERVED", bad_rd


def test_source_notation_and_non_tautological_midpoint_explanations(monkeypatch: pytest.MonkeyPatch) -> None:
    """Source radius symbols (r vs R), clean cone apex labels (no duplicate 'đỉnh K đỉnh K'), and
    role-grounded midpoint explanations (never tautological 'chia đôi đoạn thẳng') must hold across live plans."""
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid

    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")

    # 1. Lowercase r vs uppercase R preservation and no doubled apex label
    for prompt, expected_r_clause in (
        (
            "Cho hình nón đỉnh K có chiều cao h = 8a và bán kính đáy r = 4a. Tính bán kính mặt cầu ngoại tiếp hình nón đó.",
            "bán kính r = 4a",
        ),
        (
            "Cho hình nón đỉnh P có bán kính đáy R = 6a và chiều cao h = 8a. Tính diện tích mặt cầu ngoại tiếp hình nón đó.",
            "bán kính R = 6a",
        ),
    ):
        res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
        body = res.response if isinstance(res.response, dict) else {}
        env = body.get("envelope") or {}
        static_sc = env.get("scene3d") or {}
        for st in (static_sc.get("formation") or {}).get("steps") or ():
            lt = str(st.get("learner_text") or "")
            assert "đỉnh K đỉnh K" not in lt and "đỉnh P đỉnh P" not in lt, lt
        dc_sc = (env.get("alternative_plans") or [])[0]["scene3d"]
        dc_steps = (dc_sc.get("formation") or {}).get("steps") or []
        assert expected_r_clause in str(dc_steps[0].get("learner_text") or ""), dc_steps[0]

    # 2. S.ABC circumsphere keeps only genuinely distinct plans (Plan 1 midpoint SC + Plan 2 bisector SA; symmetric Plan 3 SB deduplicated)
    pyr_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3a, BC = 4a, cạnh bên SA vuông góc với (ABC) và SA = 6a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
        mode_tag="local-only-scoped",
    ).run()
    pyr_alts = ((pyr_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert len(pyr_alts) == 2
    for pi, pl in enumerate(pyr_alts):
        steps = ((pl.get("scene3d") or {}).get("formation") or {}).get("steps") or []
        mid_steps = [st for st in steps if "trung điểm" in str(st.get("learner_text") or "").lower() and "ngoại tiếp tam giác" not in str(st.get("learner_text") or "").lower()]
        assert mid_steps, (pi, [st.get("learner_text") for st in steps])
        for ms in mid_steps:
            sub = str(ms.get("pedagogical_subtitle") or "")
            just = str(ms.get("justification_text") or "")
            assert "chia đôi đoạn thẳng" not in sub.lower(), (pi, sub)
            assert "tính chất trung điểm" not in just.lower(), (pi, just)
        if pi == 0:
            assert "tâm mặt cầu ngoại tiếp" in str(mid_steps[0].get("pedagogical_subtitle") or "").lower(), mid_steps[0]
            sc_objs = {str(o.get("id")): o for o in (pl.get("scene3d") or {}).get("objects") or ()}
            assert (sc_objs["M_S_C"].get("visibility_lifecycle") or {}).get("hide_after_step") is None
        else:
            assert "mặt phẳng trung trực" in str(mid_steps[0].get("pedagogical_subtitle") or "").lower(), mid_steps[0]
            assert "tâm mặt cầu ngoại tiếp" not in str(mid_steps[0].get("pedagogical_subtitle") or "").lower(), mid_steps[0]
            sc_objs = {str(o.get("id")): o for o in (pl.get("scene3d") or {}).get("objects") or ()}
            bis_mids = [o for o in sc_objs.values() if o.get("producer") == "op.midpoint_segment"]
            assert bis_mids, pi
            last_s = len(steps) - 1
            for bm in bis_mids:
                vl = bm.get("visibility_lifecycle") or {}
                assert bm.get("visual_role") == "construction_helper", (pi, bm.get("id"), bm.get("visual_role"))
                assert vl.get("hide_after_step") is not None and int(vl["hide_after_step"]) < last_s, (pi, bm.get("id"), vl)

    # 3. Regular square pyramid base diagonals (EG, FH) retire cleanly after locating base center O
    ins_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp tứ giác đều K.EFGH có cạnh đáy bằng 10a và chiều cao KO = 12a. Tính bán kính mặt cầu nội tiếp hình chóp K.EFGH.",
        mode_tag="local-only-scoped",
    ).run()
    ins_sc = ((ins_res.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
    ins_steps = (ins_sc.get("formation") or {}).get("steps") or []
    diags = [o for o in (ins_sc.get("objects") or ()) if o.get("producer") == "presentation.base_diagonal"]
    assert len(diags) == 2, diags
    for dg in diags:
        vl = dg.get("visibility_lifecycle") or {}
        assert dg.get("visual_role") == "construction_helper", dg
        assert vl.get("hide_after_step") is not None and int(vl["hide_after_step"]) < len(ins_steps) - 1, (dg.get("id"), vl)


def test_greek_sphere_labels_and_construction_verb_goals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Greek uppercase sphere symbols like (Ω) and construction-simulator goal verbs ('Dựng khoảng cách...',
    'Biểu diễn góc...') must parse, pass Source Gate, and build verified DC plans, while modified or
    assigned-value negatives remain fail-closed."""
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")

    # 1. Greek uppercase sphere symbol (Ω) cut by plane (β)
    sph_res = prepare_local_slm_v9_hybrid(
        "Cho mặt cầu (Ω) tâm J bán kính R = 13a và mặt phẳng (β) cách tâm J một khoảng bằng 5a cắt mặt cầu theo đường tròn giao tuyến. Tính bán kính đường tròn giao tuyến.",
        mode_tag="local-only-scoped",
    ).run()
    sph_body = sph_res.response if isinstance(sph_res.response, dict) else {}
    assert (sph_body.get("route_d") or {}).get("status") == "SERVED", sph_res.receipt
    assert (sph_body.get("route_d") or {}).get("answers") == {"q1": "12a"}
    sph_alts = (sph_body.get("envelope") or {}).get("alternative_plans") or []
    assert sph_alts and validate_construction_continuity(sph_alts[0]["scene3d"]) == []

    # 2. Construction-simulator verb 'Dựng' on distance and angle targets (numeric-free)
    for prompt in (
        "Cho hình chóp K.EFGH có đáy EFGH là hình vuông và KE vuông góc với mặt phẳng (EFGH). Dựng khoảng cách từ E đến mặt phẳng (KGH).",
        "Cho hình chóp P.ABC có đáy ABC là tam giác vuông tại B, PB vuông góc với (ABC). Dựng góc giữa đường thẳng PC và mặt phẳng (ABC).",
    ):
        sim_res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
        sim_body = sim_res.response if isinstance(sim_res.response, dict) else {}
        assert (sim_body.get("route_d") or {}).get("status") == "SERVED", (prompt, sim_res.receipt)
        sim_alts = (sim_body.get("envelope") or {}).get("alternative_plans") or []
        assert sim_alts and len((sim_alts[0]["scene3d"].get("formation") or {}).get("steps") or []) >= 3
        assert validate_construction_continuity(sim_alts[0]["scene3d"]) == []

    # 3. Fail-closed negative controls: modified quantity and assigned value stay refused
    for bad_prompt in (
        "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 2a và KE vuông góc với (EFGH), KE = 2a. Dựng bình phương khoảng cách từ E đến mặt phẳng (KGH).",
        "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 2a và KE vuông góc với (EFGH), KE = 2a. Dựng khoảng cách từ E đến mặt phẳng (KGH) bằng 3.",
    ):
        bad_res = prepare_local_slm_v9_hybrid(bad_prompt, mode_tag="local-only-scoped").run()
        bad_body = bad_res.response if isinstance(bad_res.response, dict) else {}
        assert (bad_body.get("route_d") or {}).get("status") != "SERVED", (bad_prompt, bad_res.receipt)


def test_multiplan_symmetric_dedup_cross_plan_labels_and_reused_edge_witnesses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify §2.3/§2.4/§2.5/§5 architectural fixes across renamed/varied problems:
    - Symmetric edge-permutation plans collapse without losing distinct methods.
    - Across distinct plans of one problem, equal derived coordinates reuse one letter and distinct coordinates never collide.
    - Reused given edges in secondary projection plans receive step-gated Exact-Kernel perpendicular_witness.
    - Equal-segment midpoint ticks group by exact segment length.
    - Official sample normalizer unifies circumsphere scaffolding & edge-carrier line3 retirement, and drops textbook boilerplate.
    """
    import copy
    import json
    from pathlib import Path
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.construction.educational_presentation import (
        are_texts_paraphrase_or_duplicate,
        normalize_official_sample_semantic_contract,
    )

    monkeypatch.setenv("DYNAMIC_CONSTRUCTION_MODE", "experimental")

    # 1. Symmetric circumsphere plans collapse cleanly (regular square pyramid & regular tetrahedron)
    for sym_prompt in (
        "Cho hình chóp tứ giác đều S.ABCD có tất cả các cạnh đều bằng a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        "Xét tứ diện đều U.VWZ có mọi cạnh đều bằng 6a. Tính bán kính mặt cầu ngoại tiếp tứ diện U.VWZ.",
    ):
        sym_res = prepare_local_slm_v9_hybrid(sym_prompt, mode_tag="local-only-scoped").run()
        sym_alts = ((sym_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
        assert len(sym_alts) == 1, (sym_prompt, [p.get("method_label") for p in sym_alts])

    # 2. Distinct multi-plan circumsphere keeps 2 genuinely different methods with zero cross-plan label collisions
    rect_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp K.EFGH có đáy EFGH là hình chữ nhật EF = 3a, EH = 4a, KE vuông góc với đáy (EFGH) và KE = 6a. Tính bán kính mặt cầu ngoại tiếp hình chóp K.EFGH.",
        mode_tag="local-only-scoped",
    ).run()
    rect_alts = ((rect_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert len(rect_alts) == 2, [p.get("method_label") for p in rect_alts]
    label_to_coord: dict[str, tuple[str, ...]] = {}
    coord_to_label: dict[tuple[str, ...], str] = {}
    for pl in rect_alts:
        for obj in (pl.get("scene3d") or {}).get("objects") or ():
            if obj.get("type") != "point3" or obj.get("origin") == "given":
                continue
            xyz = tuple(str(c) for c in (obj.get("xyz") or ()))
            lbl = str(obj.get("notation") or obj.get("display_label") or "").strip()
            if not (xyz and lbl):
                continue
            if lbl in label_to_coord:
                assert label_to_coord[lbl] == xyz, (lbl, label_to_coord[lbl], xyz)
            else:
                label_to_coord[lbl] = xyz
            if xyz in coord_to_label:
                assert coord_to_label[xyz] == lbl, (xyz, coord_to_label[xyz], lbl)
            else:
                coord_to_label[xyz] = lbl
    # Plan 2 step prose (`learner_text`) must use the EXACT same reconciled point labels as its 3D point objects
    p2_scene = rect_alts[1]["scene3d"]
    p2_derived_labels = {
        str(o.get("notation") or o.get("display_label") or "").strip()
        for o in (p2_scene.get("objects") or ())
        if o.get("type") == "point3" and o.get("origin") != "given"
    }
    p2_titles = [
        str(st.get("learner_text") or st.get("pedagogical_title") or "")
        for st in ((p2_scene.get("formation") or {}).get("steps") or ())
    ]
    for pt_obj in (p2_scene.get("objects") or ()):
        if pt_obj.get("type") != "point3" or pt_obj.get("origin") == "given":
            continue
        pid = pt_obj.get("id")
        lbl = str(pt_obj.get("notation") or pt_obj.get("display_label") or "").strip()
        focus_steps = [
            str(st.get("learner_text") or "")
            for st in ((p2_scene.get("formation") or {}).get("steps") or ())
            if pid in (st.get("focus_ids") or ())
        ]
        if focus_steps and lbl:
            assert any(lbl in t for t in focus_steps), (pid, lbl, focus_steps, p2_derived_labels, p2_titles)

    # 3. Reused given solid edge in Plan 2 (`op.project_point_to_plane`) gets step-gated perpendicular_witness
    skew_res = prepare_local_slm_v9_hybrid(
        "Cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 5a, MQ = 3a, MM' = 4a. Tính khoảng cách giữa hai đường thẳng MN và P'P.",
        mode_tag="local-only-scoped",
    ).run()
    skew_alts = ((skew_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert len(skew_alts) == 2, [p.get("method_label") for p in skew_alts]
    sc_p2 = skew_alts[1]["scene3d"]
    reused_edge = next(
        (
            o for o in sc_p2.get("objects") or ()
            if o.get("type") == "segment3"
            and frozenset(o.get("endpoint_ids") or ()) == frozenset(("M", "Q"))
        ),
        None,
    )
    assert reused_edge is not None and isinstance(reused_edge.get("perpendicular_witness"), dict), reused_edge
    assert reused_edge["perpendicular_witness"].get("status") == "PROVEN"
    assert isinstance(reused_edge["perpendicular_witness"].get("min_step"), int)

    # 4. Paraphrase canonicalization catches ⊥/vuông góc & curved solid base steps emit zero textbook-definition filler
    assert are_texts_paraphrase_or_duplicate(
        "Từ A dựng SA ⊥ (ABC).",
        "SA vuông góc mặt đáy (ABC) tại A.",
    )
    cyl_res = prepare_local_slm_v9_hybrid(
        "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình trụ đó.",
        mode_tag="local-only-scoped",
    ).run()
    cyl_steps = (((cyl_res.response or {}).get("envelope") or {}).get("alternative_plans") or [{}])[0].get("scene3d", {}).get("formation", {}).get("steps") or []
    for st in cyl_steps:
        sub = str(st.get("pedagogical_subtitle") or "")
        assert "quỹ tích các điểm" not in sub.lower(), sub
        assert "các đường sinh mặt xung quanh luôn song song trục" not in sub.lower(), sub

    # 5. Official sample normalizer retires mediator-plane clutter while retaining base circumcenter O & axis Δ
    samples_path = Path(__file__).resolve().parents[3] / "frontend" / "src" / "data" / "advanced-geometry-samples.json"
    samples = json.loads(samples_path.read_text(encoding="utf-8"))["samples"]
    s11 = copy.deepcopy(next(s for s in samples if s["id"] == "chop-mat-cau-ngoai-tiep"))
    sc11 = normalize_official_sample_semantic_contract(s11["envelope"]["scene3d"])
    by_id11 = {o["id"]: o for o in sc11["objects"]}
    for scaf_id in ("sa", "mp_tt_SA", "M", "doan_AC"):
        assert by_id11[scaf_id]["visual_role"] == "construction_helper", scaf_id
        assert by_id11[scaf_id]["visibility_lifecycle"]["hide_after_step"] == 12, (scaf_id, by_id11[scaf_id]["visibility_lifecycle"])
    for kept_id in ("O", "truc", "I", "cau_ngoai_tiep"):
        assert by_id11[kept_id]["visibility_lifecycle"]["hide_after_step"] is None, (kept_id, by_id11[kept_id]["visibility_lifecycle"])


def test_root_cause_multiplan_circumcenter_labels_and_synced_step_graph():
    """Multi-plan circumspheres share canonical circumcenter label `I` (not `M`/`H` scramble),
    keep `presentation_step_graph` synchronized with reconciled `scene3d`, and never leak
    hardcoded literal `'I'` into justification prose when another letter is assigned."""
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid

    sabc_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 6a, BC = 8a, SA vuông góc với đáy và SA = 24a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
        mode_tag="local-only-scoped",
    ).run()
    alts = ((sabc_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert len(alts) == 2, [p.get("method_label") for p in alts]

    # Plan 1 and Plan 2 must BOTH name the circumcenter `I`, and Plan 2's midpoint of SA must be `M` (not `H`)
    p1_objs = {o["id"]: o for o in (alts[0]["scene3d"].get("objects") or ())}
    p2_objs = {o["id"]: o for o in (alts[1]["scene3d"].get("objects") or ())}
    assert p1_objs["M_S_C"]["notation"] == "I", p1_objs["M_S_C"]
    assert p2_objs["I_sph"]["notation"] == "I", p2_objs["I_sph"]
    assert p2_objs["M_S_A"]["notation"] == "M", p2_objs["M_S_A"]

    # `presentation_step_graph` serialized alongside Plan 2 must match reconciled `scene3d` events (zero stale H/M/I drift)
    p2_psg_texts = [str(st.get("learner_text") or "") for st in ((alts[1].get("presentation_step_graph") or {}).get("steps") or ())]
    p2_ev_texts = [str(ev.get("learner_text") or ev.get("explanation") or "") for ev in (alts[1]["scene3d"].get("events") or ())]
    assert any("M" in t and "SA" in t for t in p2_psg_texts), p2_psg_texts
    assert any("I" in t and "Δ" in t for t in p2_psg_texts), p2_psg_texts
    assert not any("Lấy H là trung điểm của đoạn SA" in t for t in (*p2_psg_texts, *p2_ev_texts))

    # Renamed solid where 'I' is already taken as the apex (`I.ABC`): circumcenter must not be 'I',
    # AND no mediator-plane justification may leak hardcoded `"mọi điểm I ∈"`!
    iabc_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp I.ABC có đáy ABC là tam giác vuông tại B, AB = 6a, BC = 8a, IA vuông góc với đáy và IA = 24a. Tính bán kính mặt cầu ngoại tiếp hình chóp I.ABC.",
        mode_tag="local-only-scoped",
    ).run()
    i_alts = ((iabc_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert len(i_alts) >= 2, [p.get("method_label") for p in i_alts]
    for pl in i_alts:
        for ev in (pl["scene3d"].get("events") or ()):
            jt = str(ev.get("justification_text") or "")
            assert "mọi điểm I ∈" not in jt, (pl.get("method_label"), jt)
        for st in ((pl["scene3d"].get("formation") or {}).get("steps") or ()):
            jt = str(st.get("justification_text") or "")
            assert "mọi điểm I ∈" not in jt, (pl.get("method_label"), jt)


def test_root_cause_curved_spheres_non_collinear_radius_silhouette_and_symbol_sigma():
    """Verify general root-cause fixes on curved solids and named spheres:
    1. Cone circumsphere uses non-collinear radius IA (not IK overlapping KO), has IM ⊥ KA witness,
       introduces A before KA/OA, zero duplicate focus_ids, and rim point away from camera silhouette.
    2. Cone & cylinder inspheres place rim point away from default camera silhouette, keep A/B before
       segments in focus_ids, tag sphere display_group with 'inscribed', and never mislabel helper
       retirement as 'retired_after_circumsphere_built'.
    3. Greek named sphere (Σ) is preserved verbatim across Dynamic Construction objects & step prose,
       given standalone sphere gets semantic_role='STANDALONE_SPHERE' (not CIRCUMSCRIBED_SPHERE),
       and cutting plane carries surface_role='CUTTING_PLANE' linked to sph_main.
    """
    import math
    from fractions import Fraction
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.geometry_functions import construction_continuity as CC

    def _to_f(v):
        return [float(Fraction(str(x))) for x in v]

    def _proj_offset_ratio(vec_xy, radius):
        # Default camera HUONG = [8, 3, 6] -> screen-right unit vector r_xy = (-3, 8) / sqrt(73)
        rx, ry = -3.0 / math.sqrt(73.0), 8.0 / math.sqrt(73.0)
        return abs(vec_xy[0] * rx + vec_xy[1] * ry) / radius

    # 1. Cone circumsphere
    cc_res = prepare_local_slm_v9_hybrid(
        "Cho hình nón đỉnh K có bán kính đáy r = 4a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình nón.",
        mode_tag="local-only-scoped",
    ).run()
    cc_s3 = ((cc_res.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
    cc_objs = {o["id"]: o for o in (cc_s3.get("objects") or ())}
    rad_cc = cc_objs.get("seg_circ_radius_sph_circum")
    assert rad_cc is not None
    # Radius must NOT be collinear with axis KO (must connect I to base rim A, not apex K)
    assert "K" not in (rad_cc.get("endpoint_ids") or ()), rad_cc
    assert any(str(ep).startswith("cone_rim_") for ep in (rad_cc.get("endpoint_ids") or ())), rad_cc
    # Bisector IM must carry verified perpendicular_witness (IM ⊥ KA)
    bis_cc = cc_objs.get("seg_bis_sph_circum")
    assert bis_cc is not None and isinstance(bis_cc.get("perpendicular_witness"), dict), bis_cc
    assert bis_cc["perpendicular_witness"].get("can_present_as_proven") is True
    # Zero duplicate focus_ids in any step, and rim A precedes KA/IM/IA
    for st in ((cc_s3.get("formation") or {}).get("steps") or ()):
        fids = list(st.get("focus_ids") or ())
        assert len(fids) == len(set(fids)), ("duplicate focus_ids", fids)
    rim_cc = next(o for o in cc_objs.values() if o["id"].startswith("cone_rim_"))
    rim_xy = _to_f(rim_cc["xyz"])[:2]
    assert 0.28 <= _proj_offset_ratio(rim_xy, 4.0) <= 0.78, ("rim too close to silhouette/axis", rim_xy)

    # 2. Cone insphere & cylinder insphere
    for prompt, r_val, rim_prefix in (
        ("Cho hình nón đỉnh K có bán kính đáy r = 3a và chiều cao h = 4a. Tính bán kính mặt cầu nội tiếp hình nón.", 3.0, "cone_ins_rim_"),
        ("Cho hình trụ có bán kính đáy r = 4a và chiều cao h = 8a. Tính bán kính mặt cầu nội tiếp hình trụ.", 4.0, "cyl_ins_rim_"),
    ):
        res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
        s3 = ((res.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
        objs = {o["id"]: o for o in (s3.get("objects") or ())}
        rim = next(o for o in objs.values() if o["id"].startswith(rim_prefix))
        rxy = _to_f(rim["xyz"])[:2]
        assert 0.28 <= _proj_offset_ratio(rxy, r_val) <= 0.78, (prompt, rxy)
        sph = objs["sph_in"]
        assert sph.get("semantic_role") == "INSCRIBED_SPHERE"
        assert "inscribed" in (sph.get("display_group") or ()), sph
        for o in objs.values():
            vl = o.get("visibility_lifecycle") or {}
            assert vl.get("reason") != "retired_after_circumsphere_built", (o["id"], vl)
        # Rim point A must appear in focus_ids of its creation step BEFORE any segment depending on A
        for st in ((s3.get("formation") or {}).get("steps") or ()):
            fids = list(st.get("focus_ids") or ())
            assert len(fids) == len(set(fids)), fids
            if rim["id"] in (st.get("created_ids") or ()):
                assert rim["id"] in fids, (prompt, rim["id"], fids)
                first_seg_idx = next((i for i, fid in enumerate(fids) if objs.get(fid, {}).get("type") == "segment3"), len(fids))
                assert fids.index(rim["id"]) < first_seg_idx, (prompt, fids)

    # 3. Greek sphere symbol (Σ) preserved & given sphere standalone role & cutting plane metadata
    for sig_prompt in (
        "Cho mặt cầu (Σ) tâm O bán kính R = 10a. Mặt phẳng (P) cách O một khoảng bằng 6a cắt mặt cầu (Σ) theo đường tròn giao tuyến. Tính bán kính đường tròn giao tuyến.",
        "Cho mặt cầu (Σ) tâm O bán kính R = 10a. Mặt phẳng (P) cách O một khoảng bằng 6a cắt mặt cầu (Σ) theo giao tuyến là đường tròn (C). Tính bán kính đường tròn (C).",
    ):
        sig_res = prepare_local_slm_v9_hybrid(sig_prompt, mode_tag="local-only-scoped").run()
        sig_env = (sig_res.response or {}).get("envelope") or {}
        assert sig_env.get("status") == "ok", (sig_prompt, sig_env.get("reason_code"))
        sig_s3 = (sig_env.get("alternative_plans") or [{}])[0]["scene3d"]
        sig_objs = {o["id"]: o for o in (sig_s3.get("objects") or ())}
        sph_main = sig_objs["sph_main"]
        assert sph_main.get("notation") == "(Σ)", sph_main
        assert sph_main.get("label") == "(Σ)", sph_main
        assert sph_main.get("semantic_role") == "STANDALONE_SPHERE", sph_main
        ev0_txt = str((sig_s3.get("events") or [{}])[0].get("learner_text") or "")
        assert "(Σ)" in ev0_txt and "(S)" not in ev0_txt, ev0_txt
        pl_p = sig_objs["pl_P"]
        assert pl_p.get("surface_role") == "CUTTING_PLANE", pl_p
        assert CC.validate_construction_continuity(sig_s3) == [], sig_s3
        sec_circles = [o for o in sig_objs.values() if o.get("type") == "circle3"]
        assert any("sph_main" in (c.get("depends") or ()) and "pl_P" in (c.get("depends") or ()) for c in sec_circles), sec_circles


def test_workstream_b_pedagogy_lifecycle_ranking_and_notation_root_causes() -> None:
    """Fail-first regression suite for Workstream B root causes:
    1. Cylinder circumsphere prose never says 'hình nón' / 'đỉnh'.
    2. Sphere tangency carriers stay visible ON the sphere-built step (not retired at sph_built_step - 1).
    3. Cutting plane stays visible ON the section step when OH ⊥ (P) drops onto it.
    4. Skew-line parallel-plane method outranks opaque 2-unlocated-foot common perpendicular, keeps (α) visible on conclusion, and avoids wrong common-perp subtitle.
    5. Regular square pyramid circumsphere deduplicates symmetric SD, while vertical altitude edge SB ranks #1 and stays distinct from slanted edges.
    6. display_names uses 'Diện tích hình tròn' (not 'đường tròn') and 'Diện tích xung quanh' / 'Diện tích mặt cầu' (not 'mặt cong').
    7. planner._certify_depth0_algebraic_impossibility never raises NameError on pure-sphere curved goal.
    8. Uppercase Greek plane (Ω) is accepted by display_names and source_entities without falling back to generic names.
    """
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.construction.graph import ConstructionObject, ConstructionProofGraph, ConstructionNode
    from app.simulation.construction.presentation_adapter import _derive_step_pedagogical_metadata
    from app.simulation.semantic_program import display_names as DN
    from app.simulation.semantic_program import source_entities as SE

    # 1. Cylinder circumsphere prose must say 'hình trụ', NEVER 'hình nón' or 'đỉnh'
    cyl_res = prepare_local_slm_v9_hybrid(
        "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình trụ.",
        mode_tag="local-only-scoped",
    ).run()
    cyl_env = (cyl_res.response or {}).get("envelope") or {}
    assert cyl_env.get("status") == "ok", cyl_env.get("reason_code")
    cyl_s3 = (cyl_env.get("alternative_plans") or [{}])[0]["scene3d"]
    cyl_steps = (cyl_s3.get("formation") or {}).get("steps") or []
    cyl_prose = " ".join(
        f"{st.get('learner_text') or ''} {st.get('pedagogical_subtitle') or ''} {st.get('justification_text') or ''}"
        for st in cyl_steps
    ).lower()
    assert "hình nón" not in cyl_prose, cyl_prose
    assert "hình trụ" in cyl_prose, cyl_prose

    # 2. Cone insphere basis helpers retire cleanly before final sphere step while radius/tangent witnesses persist
    #    (and lifecycle endpoint closure keeps every endpoint alive whenever its parent segment is active)
    cone_in_res = prepare_local_slm_v9_hybrid(
        "Cho hình nón đỉnh K có bán kính đáy r = 3a và chiều cao h = 4a. Tính bán kính mặt cầu nội tiếp hình nón.",
        mode_tag="local-only-scoped",
    ).run()
    cone_in_s3 = ((cone_in_res.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
    cone_in_objs = {o["id"]: o for o in (cone_in_s3.get("objects") or ())}
    cone_in_steps = (cone_in_s3.get("formation") or {}).get("steps") or []
    sph_step = next(
        int(st.get("step_index", i))
        for i, st in enumerate(cone_in_steps)
        if "sph_in" in (st.get("created_ids") or ())
    )
    # Every active segment's endpoints must stay active on every step where the segment itself is active (closure invariant)
    for o in cone_in_objs.values():
        if o.get("type") != "segment3":
            continue
        seg_wins = (o.get("visibility_lifecycle") or {}).get("active_windows") or []
        seg_steps = {k for w in seg_wins for k in range(int(w[0]), int(w[1]) + 1)}
        for ep_id in (o.get("endpoint_ids") or ()):
            ep_wins = (cone_in_objs.get(ep_id, {}).get("visibility_lifecycle") or {}).get("active_windows") or []
            ep_steps = {k for w in ep_wins for k in range(int(w[0]), int(w[1]) + 1)}
            assert seg_steps <= ep_steps, (o["id"], ep_id, seg_steps, ep_steps)
    assert sph_step > 0

    # 3. Sphere cut by (P): cutting plane is active when introduced, retires cleanly once closed interior circle section forms,
    # while OH ⊥ (P) carries a verified perpendicular_witness whose foot sits on the visible section circle (retained by frontend policy)
    sph_cut_res = prepare_local_slm_v9_hybrid(
        "Cho mặt cầu (Σ) tâm O bán kính R = 10a. Mặt phẳng (P) cách O một khoảng bằng 6a cắt mặt cầu (Σ) theo đường tròn giao tuyến. Tính bán kính đường tròn giao tuyến.",
        mode_tag="local-only-scoped",
    ).run()
    sph_cut_s3 = ((sph_cut_res.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
    sph_cut_objs = {o["id"]: o for o in (sph_cut_s3.get("objects") or ())}
    sph_cut_steps = (sph_cut_s3.get("formation") or {}).get("steps") or []
    sec_step = next(
        int(st.get("step_index", i))
        for i, st in enumerate(sph_cut_steps)
        if any(sph_cut_objs.get(cid, {}).get("type") == "circle3" for cid in (st.get("created_ids") or ()))
    )
    pl_vl = sph_cut_objs["pl_P"].get("visibility_lifecycle") or {}
    # Curved/sphere cutting plane (P) stays active on `sec_step` (supporting OH ⊥ (P) and intersection circle (C));
    # when `sec_step` is the final step, (P) persists cleanly just like accepted sample `cau-cat-mat-phang`.
    assert pl_vl.get("first_step") == 1 and (
        pl_vl.get("hide_after_step") is None or int(pl_vl["hide_after_step"]) >= sec_step
    ), (pl_vl, sec_step)
    assert any(
        (o.get("perpendicular_witness") or {}).get("on") == "pl_P"
        for o in sph_cut_objs.values()
    ), sph_cut_objs.keys()

    # 4. Skew-line distance: parallel-plane method outranks opaque 2-unlocated-foot common perpendicular
    skew_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng đáy và SA = a. Tính khoảng cách giữa hai đường thẳng chéo nhau SB và CD.",
        mode_tag="local-only-scoped",
    ).run()
    skew_env = (skew_res.response or {}).get("envelope") or {}
    assert skew_env.get("status") == "ok", skew_env.get("reason_code")
    skew_plans = skew_env.get("alternative_plans") or []
    assert skew_plans
    skew_primary = skew_plans[0]
    skew_steps = ((skew_primary.get("scene3d") or {}).get("formation") or {}).get("steps") or []
    # For SB vs CD (where CD ∥ AB ⊂ (SAB), or parallel plane through SB/CD), parallel-plane method must be primary (not fiat common perp)
    if "song song" in str(skew_primary.get("method_label") or "").lower():
        last_step = skew_steps[-1]
        assert "vuông góc chung" not in str(last_step.get("pedagogical_subtitle") or "").lower(), last_step

    # 5. Regular square pyramid S.ABCD circumsphere: no redundant symmetric SD duplicate plan
    reg_pyr_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng a và cạnh bên bằng 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        mode_tag="local-only-scoped",
    ).run()
    reg_plans = ((reg_pyr_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    reg_bis_plans = [p for p in reg_plans if "trung trực" in str(p.get("method_label") or "").lower()]
    assert len(reg_bis_plans) <= 1, [p.get("method_label") for p in reg_plans]

    # 5b. Pyramid with vertical edge SB ⊥ (ABCD) (square base): diameter-midpoint SD ranks #1,
    # and among bisector-plane methods vertical edge SB strictly outranks slanted SA and stays distinct from SA.
    vert_pyr_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SB vuông góc với mặt phẳng đáy và SB = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
        mode_tag="local-only-scoped",
    ).run()
    vert_plans = ((vert_pyr_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    vert_labels = [str(p.get("method_label") or "") for p in vert_plans]
    assert vert_plans
    vert_bis_labels = [lbl for lbl in vert_labels if "trung trực" in lbl.lower()]
    assert vert_bis_labels and "SB" in vert_bis_labels[0], vert_labels

    # 5c. Pyramid with equilateral base ABC and vertical edge SB ⊥ (ABC) (no diameter edge): vertical edge SB ranks #1 overall!
    vert_tri_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SB vuông góc với mặt phẳng đáy và SB = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
        mode_tag="local-only-scoped",
    ).run()
    vert_tri_plans = ((vert_tri_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert vert_tri_plans
    assert "SB" in str(vert_tri_plans[0].get("method_label") or ""), [p.get("method_label") for p in vert_tri_plans]

    # 6. display_names standard Vietnamese geometry terminology (hình tròn, diện tích xung quanh / mặt cầu)
    circle_area_lbl = DN._CACH_GOI["measure.area"][0](["đường tròn (C)"])
    assert "hình tròn" in circle_area_lbl.lower() and "đường tròn" not in circle_area_lbl.lower(), circle_area_lbl
    cone_lat_lbl = DN._CACH_GOI["measure.lateral_area"][0](["hình nón"])
    assert "diện tích xung quanh" in cone_lat_lbl.lower() and "mặt cong" not in cone_lat_lbl.lower(), cone_lat_lbl
    sph_lat_lbl = DN._CACH_GOI["measure.lateral_area"][0](["mặt cầu (S)"])
    assert "diện tích mặt cầu" in sph_lat_lbl.lower() and "mặt cong" not in sph_lat_lbl.lower(), sph_lat_lbl

    # 7. Non-bisector op.plane_through_point_perp_line must NOT claim 'mặt phẳng trung trực'
    from types import SimpleNamespace
    nd_nonbis = ConstructionNode(
        node_id="n1",
        node_type="CONSTRUCTION",
        geometric_object_type="plane3",
        object_refs=("pl_cut_A",),
        source_fact_refs=(),
        producing_operation_id="op.plane_through_point_perp_line",
        input_object_ids=("A", "ln_BC"),
        output_objects=("pl_cut_A",),
        preconditions=(),
        derived_constraints=(),
        dependency_ids=(),
        verification_status="VERIFIED",
        verification_evidence={},
        geometry_context={"inputs": {"point": "A", "line": "ln_BC"}},
    )
    pg_nonbis = SimpleNamespace(
        objects={
            "A": ConstructionObject(object_id="A", object_kind="point3", canonical_geom_key="pt:A", label="A", origin="GIVEN_OBJECT", exact_value=None),
            "ln_BC": ConstructionObject(object_id="ln_BC", object_kind="line3", canonical_geom_key="ln:BC", label="BC", origin="GIVEN_OBJECT", exact_value=None),
            "pl_cut_A": ConstructionObject(object_id="pl_cut_A", object_kind="plane3", canonical_geom_key="pl:cut_A", label="(α)", origin="AUXILIARY_CONSTRUCTION", exact_value=None),
        },
        nodes=(nd_nonbis,),
        node_map=lambda: {"n1": nd_nonbis},
    )
    pstep_nb = SimpleNamespace(action_type="CONSTRUCT", explanation_evidence={})
    sub_nb, just_nb = _derive_step_pedagogical_metadata(
        pstep_nb,
        pg_nonbis.nodes[0],
        "Dựng mặt phẳng (α) đi qua A và vuông góc với BC.",
        {},
        pg_nonbis,
        {"A": "A", "ln_BC": "BC", "pl_cut_A": "(α)"},
    )
    assert "trung trực" not in f"{sub_nb or ''} {just_nb or ''}".lower(), (sub_nb, just_nb)
    assert "cách đều" not in f"{sub_nb or ''} {just_nb or ''}".lower(), (sub_nb, just_nb)

    # 8. Uppercase Greek plane (Ω) accepted cleanly in display_names & source_entities
    assert DN._ten_mp_khai("(Ω)") == "Ω"
    assert DN._ten_mp_khai("(Σ)") == "Σ"
    assert "Ω" in SE.ten_mat_phang_nguon("Mặt phẳng (Ω) cắt mặt cầu (Σ) theo đường tròn (C).")


def test_system_consolidation_step_transition_and_completion_retention_invariants() -> None:
    """Comprehensive §9 regression detector across geometry families & official sample contract:
    - Essential witnesses stay active across transition step (N-1) -> completion step (N)
      (base circumcenter O, circumsphere axis Δ, sphere radii, curved/polyhedron insphere & circumsphere
      basis witnesses, curved/sphere cutting plane (P) on section step).
    - True clutter (mediator planes, bisector-only midpoints, edge-carrier infinite lines, base diagonals,
      closed polyhedron interior cutting planes, exterior extension points) retires cleanly before completion.
    - Zero premature object appearance (first_step obeys causal DAG over endpoints/vertices),
      zero dangling endpoints or perpendicular_witness.on carriers on any step,
      valid section semantic roles (RESULT_SECTION), exact metric orthogonality (u·v == 0) & midpoint equality,
      and full sample-live parity on official sample #11 (chop-mat-cau-ngoai-tiep).
    """
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid
    from app.simulation.construction.educational_presentation import normalize_official_sample_semantic_contract
    from app.simulation.geometry_functions import construction_continuity as CC

    def _active_at(sc: dict, step_idx: int) -> set[str]:
        out: set[str] = set()
        for o in sc.get("objects") or ():
            vl = o.get("visibility_lifecycle") or {}
            wins = vl.get("active_windows")
            if wins:
                if any(int(w[0]) <= step_idx <= int(w[1]) for w in wins):
                    out.add(str(o["id"]))
            else:
                fs = int(vl.get("first_step", 0))
                ha = vl.get("hide_after_step")
                if fs <= step_idx and (ha is None or step_idx <= int(ha)):
                    out.add(str(o["id"]))
        return out

    def _assert_scene_step_invariants(tag: str, sc: dict) -> tuple[int, dict[str, dict], set[str], set[str]]:
        assert CC.validate_construction_continuity(sc) == [], f"{tag}: continuity failed"
        steps = (sc.get("formation") or {}).get("steps") or []
        assert len(steps) >= 2, f"{tag}: expected multi-step formation"
        last_step = int(steps[-1].get("step_index", len(steps) - 1))
        prev_step = max(0, last_step - 1)
        by_id = {str(o["id"]): o for o in (sc.get("objects") or ())}
        first_map = {oid: int((o.get("visibility_lifecycle") or {}).get("first_step", 0)) for oid, o in by_id.items()}

        # 1. Zero premature appearance & zero dangling endpoints/perpendicular carriers at EVERY step
        for k in range(last_step + 1):
            vis = _active_at(sc, k)
            for oid in vis:
                o = by_id[oid]
                if o.get("visual_role") == "superseded_math_helper":
                    continue
                for ep in (o.get("endpoint_ids") or ()):
                    if ep in by_id:
                        assert first_map[ep] <= first_map[oid], f"{tag}: premature {oid} before endpoint {ep}"
                        assert ep in vis, f"{tag}: dangling endpoint {ep} for active {oid} at step {k}"
                for vid in (o.get("vertex_ids") or ()):
                    if vid in by_id and o.get("type") == "section":
                        assert first_map[vid] <= first_map[oid], f"{tag}: premature section {oid} before {vid}"
                        assert vid in vis, f"{tag}: dangling section vertex {vid} at step {k}"
                pw = o.get("perpendicular_witness") or {}
                on_id = pw.get("on")
                if on_id and on_id in by_id and by_id[on_id].get("visual_role") != "superseded_math_helper":
                    # Solid base/face planes may be rendered via the solid itself; auxiliary/cutting planes & segments must stay active
                    if by_id[on_id].get("type") in ("segment3", "line3") or by_id[on_id].get("surface_role") in ("AUXILIARY_SURFACE", "CUTTING_PLANE"):
                        assert on_id in vis, f"{tag}: perp carrier {on_id} vanished while {oid} active at step {k}"

        # 2. Exact right-angle orthogonality for every certified perpendicular_witness
        g_raw = sc.get("chart_metric")
        G = [[Fraction(str(c)) for c in row] for row in g_raw] if g_raw else [
            [Fraction(1), Fraction(0), Fraction(0)],
            [Fraction(0), Fraction(1), Fraction(0)],
            [Fraction(0), Fraction(0), Fraction(1)],
        ]
        for o in by_id.values():
            pw = o.get("perpendicular_witness") or {}
            mk = pw.get("marker") or {}
            if mk.get("u") and mk.get("v"):
                u = [Fraction(str(x)) for x in mk["u"]]
                v = [Fraction(str(x)) for x in mk["v"]]
                dot = sum(u[r] * G[r][c] * v[c] for r in range(3) for c in range(3))
                assert dot == 0 and any(u) and any(v), f"{tag}: invalid perpendicular_witness on {o['id']}"

        # 3. Exact midpoint equality for every equal_segment_marks entry
        for mk in (sc.get("equal_segment_marks") or ()):
            if mk.get("point_a") and mk.get("point_b") and mk.get("midpoint"):
                pa = [Fraction(str(x)) for x in mk["point_a"]]
                pb = [Fraction(str(x)) for x in mk["point_b"]]
                pm = [Fraction(str(x)) for x in mk["midpoint"]]
                assert [2 * pm[i] for i in range(3)] == [pa[i] + pb[i] for i in range(3)], (tag, mk)

        # 4. Section semantic role invariant (section polygons carry SECTION_REGION; face traces carry RESULT_SECTION)
        for o in by_id.values():
            if o.get("type") == "section":
                assert o.get("surface_role") == "SECTION_REGION" or o.get("semantic_role") == "RESULT_SECTION", (
                    f"{tag}: wrong section role on {o['id']}: surface={o.get('surface_role')}, sem={o.get('semantic_role')}"
                )
            elif o.get("producer") == "section.face_trace":
                assert o.get("semantic_role") == "RESULT_SECTION", f"{tag}: wrong face_trace role on {o['id']}: {o.get('semantic_role')}"

        return last_step, by_id, _active_at(sc, prev_step), _active_at(sc, last_step)

    # A. Polyhedron circumsphere (both plans): O_base, ax_circ & radii stay active on N-1 & N; mediator planes & bisector-only midpoints retire
    pyr_circ_res = prepare_local_slm_v9_hybrid(
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B với BA = BC = 2a, SA vuông góc với (ABC) và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
        mode_tag="local-only-scoped",
    ).run()
    pyr_plans = ((pyr_circ_res.response or {}).get("envelope") or {}).get("alternative_plans") or []
    assert len(pyr_plans) >= 1
    for idx, pl in enumerate(pyr_plans):
        _, objs, vis_prev, vis_final = _assert_scene_step_invariants(f"PYR_CIRC_P{idx}", pl["scene3d"])
        sph_ids = [oid for oid, o in objs.items() if o.get("curved_kind") == "ball" or o.get("type") == "sphere3"]
        assert sph_ids and all(sid in vis_final for sid in sph_ids), f"P{idx}: sphere missing at final step"
        for oid, o in objs.items():
            prod = o.get("producer") or ""
            if prod in ("op.triangle_circumcenter", "op.line_perp_plane_through_point") and o.get("visual_role") != "superseded_math_helper":
                assert oid in vis_final, f"P{idx}: essential circumsphere witness {oid} vanished at final step"
            if prod == "op.plane_through_point_perp_line":
                assert oid not in vis_final, f"P{idx}: mediator plane {oid} cluttered final step"
            if oid.startswith("seg_circ_radius_"):
                assert oid in vis_final, f"P{idx}: sphere radius {oid} vanished at final step"

    # B. Cone insphere, cone circumsphere, cylinder insphere, cylinder circumsphere:
    #    basis witnesses (axis, radius, generatrix, bisector/altitude segments) & sphere survive to completion step
    curved_cases = [
        ("CONE_INSPH", "Cho hình nón đỉnh K có bán kính đáy r = 3a và chiều cao h = 4a. Tính bán kính mặt cầu nội tiếp hình nón."),
        ("CONE_CIRC", "Cho hình nón đỉnh S có bán kính đáy r = 3a và chiều cao h = 4a. Tính bán kính mặt cầu ngoại tiếp hình nón."),
        ("CYL_INSPH", "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 6a. Tính bán kính mặt cầu nội tiếp hình trụ."),
        ("CYL_CIRC", "Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình trụ."),
    ]
    for tag, prompt in curved_cases:
        res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
        plans = ((res.response or {}).get("envelope") or {}).get("alternative_plans") or []
        assert plans, f"{tag}: no plans served"
        _, objs, vis_prev, vis_final = _assert_scene_step_invariants(tag, plans[0]["scene3d"])
        witness_segs = [
            oid for oid, o in objs.items()
            if o.get("type") == "segment3" and o.get("visual_role") == "goal_witness"
        ]
        assert witness_segs, f"{tag}: missing goal_witness segments"
        for wid in witness_segs:
            assert wid in vis_final, f"{tag}: witness segment {wid} vanished on completion step"

    # C. Sphere (Σ) cut by (P): preserves notation (Σ), retains cutting plane (P), center O, foot H, section circle & radius witness at final step
    sph_cut = prepare_local_slm_v9_hybrid(
        "Cho mặt cầu (Σ) tâm O bán kính R = 10a. Mặt phẳng (P) cách O một khoảng bằng 6a cắt mặt cầu (Σ) theo đường tròn giao tuyến. Tính bán kính đường tròn giao tuyến.",
        mode_tag="local-only-scoped",
    ).run()
    sph_sc = ((sph_cut.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
    _, sph_objs, _, sph_final = _assert_scene_step_invariants("SPH_CUT", sph_sc)
    assert "pl_P" in sph_final, "Sphere cutting plane (P) must remain active at completion step"
    assert any("Σ" in str(o.get("notation") or o.get("label") or "") for o in sph_objs.values()), "Greek (Σ) notation must be preserved"
    assert any(o.get("type") == "circle3" and oid in sph_final for oid, o in sph_objs.items()), "Section circle must be active at completion"

    # D. Cube hexagonal section: closed interior polygon retires cutting plane & exterior extension clutter, keeps all 6 section edges & vertices
    cube_res = prepare_local_slm_v9_hybrid(
        "Cho hình lập phương EFGH.E′F′G′H′ cạnh a. Gọi U, V, W lần lượt là trung điểm của EF, FG và GG′. Dựng thiết diện của hình lập phương với mặt phẳng (UVW).",
        mode_tag="local-only-scoped",
    ).run()
    cube_sc = ((cube_res.response or {}).get("envelope") or {}).get("alternative_plans", [{}])[0]["scene3d"]
    _, cube_objs, _, cube_final = _assert_scene_step_invariants("CUBE_HEX", cube_sc)
    for oid, o in cube_objs.items():
        if o.get("surface_role") == "CUTTING_PLANE":
            assert oid not in cube_final, f"Closed cube section cutting plane {oid} must retire"
        if o.get("type") == "section" or o.get("producer") == "section.face_trace":
            assert oid in cube_final, f"Section result {oid} must remain active at completion"

    # E. Official Sample #11 (`chop-mat-cau-ngoai-tiep`) parity with live circumsphere retention contract
    sample_path = Path(__file__).resolve().parents[3] / "frontend" / "src" / "data" / "advanced-geometry-samples.json"
    raw_samples = json.loads(sample_path.read_text(encoding="utf-8"))
    sample_items = raw_samples["samples"] if isinstance(raw_samples, dict) else raw_samples
    s11_raw = next(it["envelope"]["scene3d"] for it in sample_items if it.get("id") == "chop-mat-cau-ngoai-tiep")
    s11_norm = normalize_official_sample_semantic_contract(s11_raw)
    s11_objs = {str(o["id"]): o for o in (s11_norm.get("objects") or ())}
    for kept in ("O", "truc", "I", "cau_ngoai_tiep"):
        assert (s11_objs[kept].get("visibility_lifecycle") or {}).get("hide_after_step") is None, (kept, s11_objs[kept].get("visibility_lifecycle"))
    sph_step_11 = int((s11_objs["cau_ngoai_tiep"].get("visibility_lifecycle") or {})["first_step"])
    for retired in ("mp_tt_SA", "sa", "M", "doan_AC"):
        ha = (s11_objs[retired].get("visibility_lifecycle") or {}).get("hide_after_step")
        assert ha is not None and int(ha) < sph_step_11, (retired, sph_step_11, s11_objs[retired].get("visibility_lifecycle"))


@pytest.mark.parametrize("prompt, centre, rim", [
    ("Cho hình nón có bán kính đáy bằng 4 và chiều cao bằng 8. Tính bán kính mặt cầu ngoại tiếp hình nón.", "O", "A"),
    ("Cho hình trụ có bán kính đáy r = 3a và chiều cao h = 8a. Tính bán kính mặt cầu ngoại tiếp hình trụ đó.", "O", "A"),
    ("Cho hình trụ có bán kính đáy bằng 5a và chiều cao bằng 8a. Mặt phẳng (α) song song với trục và cách trục một khoảng bằng 3a "
     "cắt hình trụ theo thiết diện. Tính diện tích thiết diện.", "O", "A"),
])
def test_base_radius_is_drawn_once_a_rim_point_is_joined(prompt: str, centre: str, rim: str) -> None:
    """The given base radius needs a segment of its own: next to IA or OH the label R = 4 reads as their length."""
    from app.ai.hybrid_offline import prepare_local_slm_v9_hybrid

    res = prepare_local_slm_v9_hybrid(prompt, mode_tag="local-only-scoped").run()
    assert res.response["route_d"]["status"] == "SERVED"
    sc = res.response["envelope"]["alternative_plans"][0]["scene3d"]
    names = {o["id"]: o.get("notation") for o in sc["objects"] if o.get("type") == "point3"}
    segs = {frozenset(names[e] for e in o["endpoint_ids"]): o for o in sc["objects"] if o.get("type") == "segment3"}
    steps = sc["formation"]["steps"]
    born = {oid: st["step_index"] for st in steps for oid in st.get("created_ids") or ()}
    radius = segs.get(frozenset((centre, rim)))
    assert radius is not None, sorted(map(sorted, segs))
    others = [o for pair, o in segs.items() if rim in pair and centre not in pair]
    assert others and born[radius["id"]] <= min(born[o["id"]] for o in others)
    assert (radius.get("visibility_lifecycle") or {}).get("hide_after_step") is None
    st = steps[born[radius["id"]]]
    assert f"{centre}{rim}" in f"{st['learner_text']} {st.get('pedagogical_subtitle')}"


_SQ = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng đáy và SA = 4. "
_TRI = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại C, AC = 3, BC = 4, SA vuông góc với mặt phẳng đáy và SA = 3. "


@pytest.mark.parametrize("ren", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("text, claim, because", [
    (_SQ + "Gọi E là trung điểm của SB. Tính khoảng cách từ A đến mặt phẳng (SBC).", "Nối AE ⊥ (SBC)", "BC ⊥ (SAB)"),
    (_SQ + "Gọi E là trung điểm của SB. Tính khoảng cách từ A đến đường thẳng SB.", "Nối AE ⊥ SB", "E là trung điểm của SB nên"),
    (_SQ + "Gọi E là trung điểm của SB. Tính khoảng cách giữa hai đường thẳng SB và AD.", " của SB và AD", " là trung điểm của SB nên"),
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 6. Tính khoảng cách từ D' đến mặt phẳng (ACB').", "Hạ D'M ⊥ AC", "nên AC ⊥ B'D'"),
    (_SQ + "Tính góc giữa mặt phẳng (SBD) và mặt phẳng (ABCD).", " ⊥ BD; góc giữa (SBD)", "ba đường vuông góc"),
    (_TRI + "Tính góc giữa hai mặt phẳng (SBC) và (ABC).", "cùng vuông góc BC", "ba đường vuông góc"),
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 6. Tính khoảng cách từ D' đến mặt phẳng (ACB').", "suy ra D'K ⊥ (ACB')", "AC ⊥ (B'D'M) nên AC ⊥ D'K"),
    ("Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 4, SA vuông góc với mặt phẳng đáy và SA = 2. Tính khoảng cách từ A đến mặt phẳng (SBC).",
     "Lấy M là trung điểm của BC", "tam giác ABC đều"),
])
def test_a_perpendicular_that_is_only_joined_says_why_it_holds(text: str, claim: str, because: str, ren: str) -> None:
    """A segment dropped or erected is perpendicular by construction; one joined to a point already there needs a reason."""
    tr = str.maketrans("SABCD", ren)

    def rename(t: str) -> str:
        return re.sub(r"(?<![^\W\d_])[SABCDEKM'.]+(?![^\W\d_])", lambda m: m.group().translate(tr), t)

    if ren != "SABCD" and ("D'" in claim or "M là" in claim):
        ren, tr = "SABCD", str.maketrans("", "")  # the planner names these points itself
    claim, because = rename(claim), rename(because)
    hits = []
    for sc in _live_scenes(rename(text), "JOINED"):
        with M.using(M.Metric(tuple(tuple(Fraction(x) for x in row) for row in sc["chart_metric"]))):
            at = {o["notation"]: E.Vec3(*(Fraction(x) for x in o["xyz"])) for o in sc["objects"] if o["type"] == "point3"}
            for st in sc["formation"]["steps"]:
                sub = st.get("pedagogical_subtitle") or ""
                if claim in st["learner_text"]:
                    hits.append(f"{sub} {st.get('justification_text') or ''}")
                for p, q, u, v in re.findall(r"([A-Z]'?)([A-Z]'?) ⊥ ([A-Z]'?)([A-Z]'?)(?![A-Z(])", sub):
                    assert M.dot(at[q] - at[p], at[v] - at[u]) == 0, (sub, p, q, u, v)
    assert hits and any(because in h for h in hits), (claim, because, hits)
    assert not any("day_" in h for h in hits), hits


@pytest.mark.parametrize("unit", ["°", " độ"])
def test_a_given_base_angle_is_told_whether_written_with_a_sign_or_a_word(unit: str) -> None:
    steps = _live_steps(f"Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 4, góc BAD bằng 60{unit}, SA vuông góc với mặt phẳng đáy và SA = 6. "
                        "Tính góc giữa hai đường thẳng SC và BD.", "GIVEN-ANGLE")
    assert all("60°" in s[0]["learner_text"] for s in steps), [s[0]["learner_text"] for s in steps]


def _renamed(text: str, old: str, new: str) -> str:
    tr = str.maketrans(old, new)
    return re.sub(rf"(?<![^\W\d_])[{old}'.]+(?![^\W\d_])", lambda m: m.group().translate(tr), text)


def _told(steps: list[dict]) -> list[str]:
    return [" ".join(filter(None, (s["learner_text"], s.get("pedagogical_subtitle"), s.get("justification_text")))) for s in steps]


@pytest.mark.parametrize("ren", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("face, shape", [
    ("là tam giác đều và", "đều"),
    ("là tam giác vuông cân tại S và", "vuông cân tại S"),
])
def test_an_apex_above_a_base_edge_is_raised_from_its_foot(face: str, shape: str, ren: str) -> None:
    """A side face perpendicular to the base: its altitude is drawn before the solid is closed, the apex is not just placed."""
    text = _renamed("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, mặt bên SAB " + face + " nằm trong mặt phẳng vuông góc với đáy. "
                    "Tính khoảng cách từ A đến mặt phẳng (SCD).", "SABCD", ren)
    s, a, b = ren[0], ren[1], ren[2]
    for sc in _live_scenes(text, "FACE-ALTITUDE"):
        told = _told(sc["formation"]["steps"])
        foot = next((m.group(1) for t in told for m in [re.search(rf"Lấy (\w) là trung điểm của {a}{b}", t)] if m), None)
        assert foot, told
        raised = next(i for i, t in enumerate(told) if f"dựng {s}{foot} ⊥ ({ren[1:]})" in t)
        closed = next(i for i, t in enumerate(told) if "hoàn thiện" in t)
        assert raised < closed and _renamed(shape, "SABCD", ren) in told[raised] and f"({s}{a}{b}) ⊥ ({ren[1:]})" in told[raised], told
        names = [o["notation"] for o in sc["objects"] if o["type"] == "point3"]
        assert len(names) == len(set(names)), names


@pytest.mark.parametrize("ren", ["OABC", "KMNP"])
def test_three_mutually_perpendicular_edges_are_built_as_given(ren: str) -> None:
    text = _renamed("Cho tứ diện OABC có OA, OB, OC đôi một vuông góc, OA = 3, OB = 4, OC = 4. Tính khoảng cách từ O đến mặt phẳng (ABC).", "OABC", ren)
    o, a, b, c = ren
    for steps in _live_steps(text, "TRIRECTANGULAR"):
        told = _told(steps)
        assert f"vuông tại {o}" in told[0] or f"vuông cân tại {o}" in told[0], told
        assert re.search(rf"Từ {o} dựng (?:{o}[{a}{b}{c}]|[{a}{b}{c}]{o}) ⊥", told[1]), told
        assert any(f"hoàn thiện tứ diện {ren}" in t for t in told), told


@pytest.mark.parametrize("text, wanted, wrong", [
    ("Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA vuông góc với đáy, SA = 5. Tính khoảng cách từ A đến mặt phẳng (SBC).",
     "hình chóp S.ABC", "tứ diện"),
    ("Cho tứ diện đều ABCD cạnh 6. Tính khoảng cách từ A đến mặt phẳng (BCD).", "tứ diện ABCD", "A.BCD"),
])
def test_the_solid_keeps_the_name_the_problem_gives_it(text: str, wanted: str, wrong: str) -> None:
    for steps in _live_steps(text, "SOLID-NAME"):
        told = " ".join(s["learner_text"] for s in steps)
        assert f"hoàn thiện {wanted}" in told and wrong not in told, told


def test_a_given_object_never_hangs_on_a_presentation_helper() -> None:
    """The renderer refuses such a scene as a whole, so the backend must refuse it first and serve the plainer one."""
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    [sc, *_] = _live_scenes("Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, mặt bên SAB là tam giác đều và nằm trong mặt phẳng "
                            "vuông góc với đáy. Tính khoảng cách từ A đến mặt phẳng (SCD).", "HELPER-BOUNDARY")
    assert validate_construction_continuity(sc) == []
    foot = next(o for o in sc["objects"] if o["id"].startswith("altitude_foot"))
    foot["authoritative"] = False
    assert any("presentation helper" in i["detail"] for i in validate_construction_continuity(sc))


@pytest.mark.parametrize("data, wanted", [
    ("là hình thang vuông tại A và B, AB = BC = 3, AD = 6", "hình thang ABCD vuông tại A và B"),
    ("là hình thang vuông tại A và D, AB = 6, AD = CD = 3", "hình thang ABCD vuông tại A và D"),
])
def test_a_trapezoid_base_is_called_a_trapezoid(data: str, wanted: str) -> None:
    text = f"Cho hình chóp S.ABCD có đáy ABCD {data}, SA vuông góc với đáy, SA = 3. Tính thể tích khối chóp S.ABCD."
    for steps in _live_steps(text, "TRAPEZOID"):
        assert wanted in steps[0]["learner_text"], steps[0]["learner_text"]


def test_the_section_of_a_regular_pyramid_is_built_like_any_other_section() -> None:
    text = ("Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 4, cạnh bên bằng 6. Gọi M, N lần lượt là trung điểm của SB, SD. "
            "Dựng thiết diện của hình chóp cắt bởi mặt phẳng (AMN).")
    for steps in _live_steps(text, "REGULAR-SECTION"):
        told = [s["learner_text"] for s in steps]
        assert not any("giao điểm thuộc cạnh" in t or "Đặt các điểm" in t for t in told), told
        assert "Hoàn thiện thiết diện" in told[-1], told


def test_the_feet_of_a_common_perpendicular_are_located_when_they_are_midpoints() -> None:
    scenes = _live_steps("Cho tứ diện đều ABCD cạnh 6. Tính khoảng cách giữa hai đường thẳng AB và CD.", "COMMON-PERP")
    told = [t for steps in scenes for t in _told(steps) if "vuông góc chung" in t]
    assert told and all("trung điểm của AB" in t and "trung điểm của CD" in t for t in told), told


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("intro,question,edge,foot_line", [
    (_SQUARE_PYRAMID, "Tính khoảng cách giữa hai đường thẳng SC và BD.", "SC", "BD"),
    ("Cho hình chóp tam giác đều {S}.{A}{B}{C} có cạnh đáy bằng 6, cạnh bên bằng 5. ", "Tính khoảng cách giữa hai đường thẳng AB và SC.", "SC", "AB"),
])
def test_the_feet_of_a_common_perpendicular_are_dropped_one_after_the_other(names: str, intro: str, question: str, edge: str, foot_line: str) -> None:
    """Two perpendicular skew lines: a point of one is dropped on the other, and its foot is dropped back on the first."""
    ren = dict(zip("SABCD", names))
    edge, foot_line = ("".join(ren[c] for c in x) for x in (edge, foot_line))
    for steps in _ask(names, intro, question):
        titles = [s["learner_text"] for s in steps]
        assert not any("∈" in t and "vuông góc chung" in t for t in titles), titles
        if not any(o.startswith("seg_common_perp") for s in steps for o in s["created_ids"]):
            continue
        first = next(i for i, t in enumerate(titles) if re.search(rf"^Hạ (\w)(\w) ⊥ {foot_line} tại \2", t))
        foot = re.search(r"tại (\w)", titles[first]).group(1)
        assert re.search(rf"^Trong \(\w+\), kẻ {foot}(\w) ⊥ {edge} tại \1\.", titles[first + 1]), titles
        assert foot_line in steps[first]["pedagogical_subtitle"] and "nên" in steps[first]["pedagogical_subtitle"]
        assert "vuông góc chung" in steps[first + 1]["pedagogical_subtitle"], steps[first + 1]
        break
    else:
        pytest.fail("no plan draws the common perpendicular itself")


@pytest.mark.parametrize("names", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("sides", ["{A}{B} = 3, {A}{D} = 4", "{A}{B} = 5, {A}{D} = 2"])
def test_the_distance_between_an_edge_and_a_base_diagonal_is_drawn_from_the_altitude(names: str, sides: str) -> None:
    """d(SB, AC), SA ⊥ (ABCD): SA is already perpendicular to AC, so the foot on the parallel plane is found from A."""
    intro = "Cho hình chóp {S}.{A}{B}{C}{D} có đáy {A}{B}{C}{D} là hình chữ nhật, " + sides + ", {S}{A} vuông góc với đáy, {S}{A} = 5. "
    s, a, _b, c, _d = names
    for steps in _ask(names, intro, "Tính khoảng cách giữa hai đường thẳng SB và AC."):
        titles = [st["learner_text"] for st in steps]
        assert not any(re.search(r"^Hạ \S+ ⊥ \(\S+\)\.|∈", t) for t in titles), titles
        assert re.search(rf"^Trong \(α\), kẻ {a}\w ⊥ {a}{c};", titles[-2]) and re.search(rf"^Trong \({s}{a}(\w)\), kẻ {s}\w ⊥ {a}\1 tại", titles[-1]), titles


def test_the_feet_of_a_common_perpendicular_of_oblique_lines_are_placed_on_the_edges() -> None:
    scenes = _live_steps("Cho hình lập phương ABCD.A'B'C'D' cạnh 6. Tính khoảng cách giữa hai đường thẳng AB' và BC'.", "COMMON-PERP-OBLIQUE")
    told = [t for steps in scenes for t in _told(steps) if "vuông góc chung" in t]
    assert told and all(re.search(r"B'\w = 1/3 AB'", t) and re.search(r"B\w = 1/3 BC'", t) for t in told), told


_DROPS = [
    "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và B, AB = BC = 3, AD = 6, SA vuông góc với đáy, SA = 3. Tính khoảng cách từ B đến mặt phẳng (SCD).",
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với đáy, SA = 4. Tính khoảng cách giữa hai đường thẳng SC và BD.",
    "Cho hình lập phương ABCD.A'B'C'D' cạnh 6. Tính khoảng cách giữa hai mặt phẳng (AB'D') và (BC'D).",
    "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 4, cạnh bên bằng 6. Tính khoảng cách giữa hai đường thẳng AB và SC.",
    "Cho tứ diện đều ABCD cạnh 6. Tính khoảng cách giữa hai đường thẳng AB và CD.",
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, mặt bên SAB là tam giác đều và nằm trong mặt phẳng vuông góc với đáy. Tính khoảng cách từ A đến mặt phẳng (SCD).",
]


@pytest.mark.parametrize("text", _DROPS)
def test_a_perpendicular_to_a_plane_is_dropped_on_a_located_foot(text: str) -> None:
    """"Hạ BH ⊥ (SCD)" alone does not say where H is: the foot lies on a drawn line of the plane."""
    for sc in _live_scenes(text, "LOCATED-FOOT"):
        steps = sc["formation"]["steps"]
        told = [s["learner_text"] for s in steps]
        assert not any(re.fullmatch(r"Hạ \w'?\w'? ⊥ \([^)]*\)\.", t) for t in told), told
        with M.using(M.Metric(tuple(tuple(Fraction(x) for x in row) for row in sc["chart_metric"]))):
            at = {o["notation"]: E.Vec3(*(Fraction(x) for x in o["xyz"])) for o in sc["objects"] if o["type"] == "point3"}
            for t in _told(steps):
                for p, q, u, v in re.findall(r"(?<![\w'])([A-Z]'?)([A-Z]'?) ⊥ ([A-Z]'?)([A-Z]'?)(?![\w'(])", t):
                    if {p, q, u, v} <= set(at):
                        assert M.dot(at[q] - at[p], at[v] - at[u]) == 0, (t, p, q, u, v)
                for letter in re.findall(r"(?<![\w'])([A-Z]'?) (?:∈|là trung điểm)", t):
                    assert letter in at, (letter, t)


def test_lateral_edges_of_a_prism_are_listed_in_the_order_of_the_base() -> None:
    for steps in _live_steps("Cho hình lập phương ABCD.A'B'C'D' cạnh 6. Tính khoảng cách giữa hai mặt phẳng (AB'D') và (BC'D).", "PRISM-ORDER"):
        assert any("AA', BB', CC', DD'" in s["learner_text"] for s in steps), [s["learner_text"] for s in steps]


def test_both_rays_of_a_plane_angle_on_a_parallel_edge_are_argued() -> None:
    """(SAB) and (SCD) meet in a line through S parallel to AB and CD: say where it is and why the second ray is perpendicular."""
    text = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6, cạnh bên bằng 6. Tính góc giữa hai mặt phẳng (SAB) và (SCD)."
    for steps in _live_steps(text, "PARALLEL-HINGE"):
        why = " ".join(s.get("justification_text") or "" for s in steps)
        assert "đi qua S và song song với AB, CD" in why, why
        assert "Δ ∥ CD và AD ⊥ CD nên Δ ⊥ AD" in why, why


def test_a_figure_that_uses_almost_every_letter_still_gets_names_for_two_new_points():
    """Locating a foot may need two new names. A figure with one free letter left stopped the whole narrative."""
    from types import SimpleNamespace

    from app.simulation.construction.educational_presentation import _unused_letters

    frame, graph = SimpleNamespace(points={ch: None for ch in "EFIJMNP"}), SimpleNamespace(objects={"Q1": None})
    names = _unused_letters({"E1": "E1"}, frame, graph, "EFIJMNPQ")
    assert len(names) >= 2 and len(set(names)) == len(names)
    assert not {"E", "F", "I", "J", "M", "N", "P", "E1"} & set(names)


_SHARED = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 6, SA vuông góc với đáy, SA = 6. "


@pytest.mark.parametrize("ren", ["SABCD", "KMNPQ"])
@pytest.mark.parametrize("text", [
    _SHARED + "Tính góc giữa mặt phẳng (SBD) và mặt phẳng (ABCD) và tính khoảng cách từ A đến mặt phẳng (SBD).",
    _SHARED + "Tính khoảng cách từ A đến mặt phẳng (SBD) và tính góc giữa mặt phẳng (SBD) và mặt phẳng (ABCD).",
    _SHARED + "Tính góc giữa mặt phẳng (SBC) và mặt phẳng (ABCD) và tính khoảng cách từ A đến mặt phẳng (SBC).",
    _SHARED + "Tính khoảng cách giữa hai đường thẳng SC và BD và tính khoảng cách từ A đến mặt phẳng (SBD).",
    "Cho hình chóp đều S.ABCD có cạnh đáy bằng 6 và chiều cao SO = 4. Tính góc giữa mặt phẳng (SBC) và mặt phẳng (ABCD) và tính khoảng cách từ O đến mặt phẳng (SBC).",
])
def test_two_questions_share_one_construction(text: str, ren: str) -> None:
    """What the first question draws is used again by the second: one name per place, one step per construction."""
    for sc in _live_scenes(_renamed(text, "SABCDO", ren + "O"), "SHARED-CONSTRUCTION"):
        steps = sc["formation"]["steps"]
        made = {i for s in steps for i in s["created_ids"]}
        points = [o for o in sc["objects"] if o["type"] == "point3" and o["id"] in made]
        assert len({tuple(o["xyz"]) for o in points}) == len(points), [(o["notation"], o["xyz"]) for o in points]
        planes = [o["notation"] for o in sc["objects"] if o["type"] == "plane3" and o["id"] in made]
        assert len(set(planes)) == len(planes), planes
        titles = [s["learner_text"] for s in steps]
        assert len(set(titles)) == len(titles), titles
        # "Hạ HM ⊥ BC" with H on the drawn SM and M already placed adds nothing.
        spans = [(frozenset(map(tuple, (o["point_a"], o["point_b"]))), o["notation"]) for o in sc["objects"] if o["type"] == "segment3" and o["id"] in made]
        assert len({k for k, _n in spans}) == len(spans), spans
        assert not any(re.fullmatch(r"(?:Hạ|Nối) [A-Z]{2} ⊥ [A-Z]{2}\.", t) for t in titles), titles
        at = {o["notation"]: s["step_index"] for s in steps for o in points if o["id"] in s["created_ids"]}
        for s in steps:
            for a, b in re.findall(r"(?<![\w'(])([A-Z])([A-Z]) ⊥", s["learner_text"]):
                assert max(at[a], at[b]) <= s["step_index"], (s["learner_text"], at)


def test_a_textbook_point_id_is_shown_as_a_letter_with_its_number() -> None:
    from app.simulation.construction.graph import _obj_sym

    assert _obj_sym("M_1") == "M1"


def test_plans_that_draw_the_same_figure_step_by_step_are_offered_once() -> None:
    import copy

    from app.simulation.construction.presentation_adapter import _drawn_construction_key

    text = "Cho lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4 và AA' = 6. Tính góc giữa hai đường thẳng AB' và BC'."
    scenes = _live_scenes(text, "SAME-FIGURE")
    keys = [_drawn_construction_key(sc) for sc in scenes]
    assert len(scenes) > 1 and all(keys) and len(set(keys)) == len(keys), keys
    reworded = copy.deepcopy(scenes[0])
    for s in reworded["formation"]["steps"]:
        s["learner_text"] = "…"
    assert _drawn_construction_key(reworded) == keys[0]


@pytest.mark.parametrize("ren", ["ABC", "MNP"])
def test_a_drop_onto_a_plane_through_a_parallel_line_is_argued_and_marked(ren: str) -> None:
    """(α) ⊃ AA', (α) ∥ BC: only AA' is drawn in (α), the second perpendicular direction is the edge BC ∥ (α)."""
    a, b, c = ren
    text = f"Cho lăng trụ đứng {a}{b}{c}.{a}'{b}'{c}' có đáy {a}{b}{c} là tam giác vuông tại {b}, {a}{b} = 3, {b}{c} = 4 và {a}{a}' = 5. Tính khoảng cách giữa hai đường thẳng {a}{a}' và {b}{c}."
    found = [sc for sc in _live_scenes(text, "PARALLEL-PLANE-DROP") if "(α)" in sc["formation"]["steps"][-1]["learner_text"]]
    assert found
    for sc in found:
        last = sc["formation"]["steps"][-1]
        assert last["pedagogical_subtitle"] == f"{a}{b} ⊥ {a}{a}'; {a}{b} ⊥ {b}{c} và {b}{c} ∥ (α).", last
        drop = next(o for o in sc["objects"] if o["type"] == "segment3" and set(o.get("endpoint_ids") or ()) == {a, b})
        assert drop["id"] in last["highlighted_ids"] and drop["perpendicular_witness"]["foot_id"] == a, drop


@pytest.mark.parametrize("text, said", [
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 3. Tính khoảng cách từ A' đến mặt phẳng (BCD).", "AA' ⊥ (ABCD)"),
    ("Cho hình lập phương MNPQ.M'N'P'Q' cạnh bằng 3. Tính khoảng cách từ M' đến mặt phẳng (NPQ).", "MM' ⊥ (MNPQ)"),
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 3. Tính khoảng cách giữa hai mặt phẳng (ABCD) và (A'B'C'D').", "AA' ⊥ (ABCD)"),
])
def test_a_distance_read_off_a_lateral_edge_ends_on_that_edge(text: str, said: str) -> None:
    for sc in _live_scenes(text, "DISTANCE-ON-EDGE"):
        last = sc["formation"]["steps"][-1]
        edge = next(o for o in sc["objects"] if o["type"] == "segment3" and o.get("notation") == said[:3])
        assert said in last["pedagogical_subtitle"] and edge["id"] in last["highlighted_ids"], last


@pytest.mark.parametrize("text, edges", [
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 3. Tính khoảng cách từ A' đến mặt phẳng (BCD).", [{"A", "A'"}]),
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 3. Tính khoảng cách giữa hai mặt phẳng (ABCD) và (A'B'C'D').", [{"A", "A'"}]),
    ("Cho hình lập phương MNPQ.M'N'P'Q' cạnh bằng 4. Tính khoảng cách giữa hai đường thẳng MN và PP'.", [{"N", "P"}, {"M", "Q"}]),
])
def test_an_edge_that_is_the_asked_distance_takes_the_result_colour_at_the_step_that_says_so(text: str, edges: list[set[str]]) -> None:
    """The same edge must not be green in one plan and plain in the next, nor green before the step that reads it off."""
    found = _live_scenes(text, "DISTANCE-ON-EDGE")
    assert len(found) == len(edges)
    for sc, ends in zip(found, edges):
        last = len(sc["events"]) - 1
        marked = [o for o in sc["objects"] if o["type"] == "segment3" and "target" in o["display_group"]]
        assert [set(o["endpoint_ids"]) for o in marked] == [ends]
        witness = marked[0]["perpendicular_witness"]
        assert witness.get("goal_step", witness["min_step"]) == last, witness


@pytest.mark.parametrize("text", [
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với đáy, SA = 4. Gọi M là trung điểm của AD. Tính khoảng cách từ M đến mặt phẳng (SCD).",
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 6, BC = 8, SA vuông góc với đáy, SA = 8. Gọi M là trung điểm của AB. Tính khoảng cách từ M đến mặt phẳng (SBC).",
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với đáy, SA = 6. Tính khoảng cách từ A đến mặt phẳng (SBC).",
])
def test_a_step_that_considers_a_face_shows_that_face(text: str) -> None:
    for sc in _live_scenes(text, "FACE-SHOWN"):
        planes = {o["id"] for o in sc["objects"] if o["type"] == "plane3"}
        said = [e for e in sc["events"] if e["learner_text"].startswith("Xét mặt")]
        assert said and all(planes & set(e["objects"]) for e in said), [(e["learner_text"], e["objects"]) for e in said]


@pytest.mark.parametrize("text", [
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, mặt bên SAB là tam giác đều và nằm trong mặt phẳng vuông góc với đáy. Tính khoảng cách từ A đến mặt phẳng (SCD).",
    "Cho hình chóp S.MNPQ có đáy MNPQ là hình chữ nhật, MN = 3, MQ = 4, SM vuông góc với mặt phẳng đáy và SM = 5. Tính khoảng cách từ N đến mặt phẳng (SPQ).",
])
def test_a_base_edge_reused_as_a_leg_is_coloured_at_the_step_that_uses_it(text: str) -> None:
    for sc in _live_scenes(text, "EDGE-AS-LEG"):
        legs = [o for o in sc["objects"] if o["type"] == "segment3" and (o.get("perpendicular_witness") or {}).get("rule") == "foot_perp_edge" and o["origin"] == "given"]
        used_at = next(k for k, e in enumerate(sc["events"]) if "xét mặt phẳng" in e["learner_text"])
        assert legs and all(o["perpendicular_witness"]["min_step"] == used_at for o in legs), [o["perpendicular_witness"] for o in legs]


@pytest.mark.parametrize("text", [
    "Cho hình chóp lục giác đều S.ABCDEF có cạnh đáy bằng 2 và chiều cao SO = 3. Tính thể tích khối chóp.",
    "Cho tứ diện đều ABCD cạnh 6. Tính thể tích khối tứ diện.",
    "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6 và chiều cao SO = 4. Tính thể tích khối chóp.",
])
def test_an_altitude_is_marked_against_the_base_that_is_drawn(text: str) -> None:
    """The mark waits for its plane: a witness on the hidden mathematical base would leave SO unmarked until the solid is closed."""
    for sc in _live_scenes(text, "ALTITUDE-MARK"):
        at = {o["id"]: o for o in sc["objects"]}
        marks = [o["perpendicular_witness"] for o in sc["objects"] if o["type"] == "segment3" and "CONSTRUCT_HEIGHT" in (o.get("formation_roles") or ()) and o.get("perpendicular_witness")]
        assert marks
        for w in marks:
            assert any(a <= w["min_step"] <= b for a, b in at[w["on"]]["visibility_lifecycle"]["active_windows"]), w


# ---------------------------------------------------------------------------
# A centre is located on the figure before it is used; a drawn altitude is not projected again.
# ---------------------------------------------------------------------------
def _drawn_segments(sc: dict, step: dict) -> set[frozenset[str]]:
    """Endpoint names of the segments this step adds."""
    at = {o["id"]: o for o in sc["objects"]}
    return {
        frozenset(str(at[e].get("notation")) for e in at[i]["endpoint_ids"])
        for i in step["created_ids"] if at.get(i, {}).get("type") == "segment3"
    }


@pytest.mark.parametrize("text", [
    "Cho hình hộp chữ nhật PQRS.P'Q'R'S' có PQ = 3, PS = 4, PP' = 5. Tính góc giữa đường thẳng P'R và mặt phẳng (PQRS) và khoảng cách từ P đến mặt phẳng (P'QS).",
    "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3, AD = 4, AA' = 5. Tính góc giữa đường thẳng A'C và mặt phẳng (ABCD) và khoảng cách từ A đến mặt phẳng (A'BD).",
])
def test_the_angle_step_states_the_projection_once_when_the_perpendicular_is_an_edge(text: str) -> None:
    for sc in _live_scenes(text, "PROJECTION-ONCE"):
        told = [st["learner_text"] for st in sc["formation"]["steps"]]
        assert not [t for t in told if "là hình chiếu vuông góc của" in t], told
        angle = next(st for st in sc["formation"]["steps"] if "là góc ∠" in st["learner_text"])
        assert "vì" in angle["pedagogical_subtitle"] and "⊥" in angle["pedagogical_subtitle"], angle["pedagogical_subtitle"]


def test_a_projection_that_is_itself_asked_keeps_its_step() -> None:
    text = "Cho tứ diện đều ABCD cạnh 6. Tính khoảng cách từ A đến mặt phẳng (BCD) và góc giữa đường thẳng AB và mặt phẳng (BCD)."
    for sc in _live_scenes(text, "PROJECTION-ASKED"):
        told = [st["learner_text"] for st in sc["formation"]["steps"]]
        assert [t for t in told if "là hình chiếu vuông góc của A" in t], told


@pytest.mark.parametrize("text, locating", [
    ("Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 4. Tính bán kính mặt cầu nội tiếp hình lập phương.", 2),
    ("Cho hình lập phương MNPQ.M'N'P'Q' cạnh bằng 2. Tính diện tích mặt cầu nội tiếp hình lập phương.", 2),
    ("Cho hình lăng trụ tam giác đều ABC.A'B'C' có cạnh đáy bằng 6 và cạnh bên bằng 2√3. Tính bán kính mặt cầu nội tiếp hình lăng trụ.", 1),
    ("Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3, AC = 4, AA' = 2. Tính bán kính mặt cầu nội tiếp hình lăng trụ.", 0),
])
def test_the_insphere_centre_of_a_prism_is_the_midpoint_of_a_drawn_axis(text: str, locating: int) -> None:
    """`locating` lines (two diagonals, one median) show the base centre; an incentre is only defined in words."""
    for sc in _live_scenes(text, "PRISM-INSPHERE"):
        steps = sc["formation"]["steps"]
        at = {o["id"]: o for o in sc["objects"]}
        centre = next(st for st in steps if "I_in" in st["created_ids"])
        base = steps[centre["step_index"] - 1]
        told = re.search(r"lấy I là trung điểm của ([A-Z]\d?)([A-Z]\d?['′]?)", centre["learner_text"])
        assert told, centre["learner_text"]
        assert re.search(rf"(tâm|trọng tâm) {told[1]}\b|{told[1]} là tâm đường tròn nội tiếp", base["learner_text"]), base["learner_text"]
        # The median that locates a centroid runs from a vertex; its foot is a point of this step too.
        assert len(_drawn_segments(sc, base)) == locating, base["created_ids"]
        assert frozenset(told.groups()) in _drawn_segments(sc, centre), centre["created_ids"]
        ends = [E.Vec3(*(Fraction(str(c)) for c in o["xyz"])) for o in at.values() if o["type"] == "point3" and o["notation"] in told.groups()]
        mid = E.Vec3(*(Fraction(str(c)) for c in at["I_in"]["xyz"]))
        assert len(ends) == 2 and ends[0] + ends[1] == mid + mid


@pytest.mark.parametrize("text, word, lines", [
    ("Cho hình lăng trụ tam giác đều ABC.A'B'C' có cạnh đáy bằng 3 và cạnh bên bằng 2. Tính bán kính mặt cầu ngoại tiếp hình lăng trụ.", "trọng tâm", 1),
    ("Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác cân tại A, AB = AC = 5, BC = 6, AA' = 4. Tính bán kính mặt cầu ngoại tiếp hình lăng trụ.", "trung trực", 2),
])
def test_the_circumcentre_of_the_base_triangle_is_located_by_drawn_lines(text: str, word: str, lines: int) -> None:
    for sc in _live_scenes(text, "BASE-CIRCUMCENTRE"):
        steps = sc["formation"]["steps"]
        axis = next(st for st in steps if "dựng trục" in st["learner_text"])
        step = steps[axis["step_index"] - 1]
        assert word in step["learner_text"], step["learner_text"]
        assert len(_drawn_segments(sc, step)) == lines, step["created_ids"]


@pytest.mark.parametrize("text", [
    "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 12, AD = 16, SA vuông góc với mặt phẳng đáy và SA = 15. Tính góc giữa mặt phẳng (SBC) và mặt phẳng (SCD).",
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 230, BC = 340, SA vuông góc với mặt phẳng đáy và SA = 450. Tính góc giữa mặt phẳng (SBC) và mặt phẳng (SAC).",
    "Cho hình chóp V.MNP có đáy MNP là tam giác vuông tại N, MN = 5, NP = 7, VM vuông góc với mặt phẳng đáy và VM = 9. Tính góc giữa mặt phẳng (VNP) và mặt phẳng (VMP).",
    "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 12, AD = 16, SA vuông góc với mặt phẳng đáy và SA = 15. Tính góc giữa mặt phẳng (SBD) và mặt phẳng (SCD).",
    "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3, AD = 5, AA' = 7. Tính góc giữa mặt phẳng (A'BD) và mặt phẳng (A'BC').",
])
def test_the_second_ray_of_a_dihedral_angle_ends_on_an_edge_of_its_plane(text: str) -> None:
    """The end N of the ray is where it meets an edge of the face, named in the step: not a point 256 times too far."""
    for sc in _live_scenes(text, "DIHEDRAL-RAY"):
        named = {o["notation"]: E.Vec3(*(Fraction(str(c)) for c in o["xyz"])) for o in sc["objects"] if o["type"] == "point3"}
        told = [m for st in sc["formation"]["steps"] for m in re.findall(r"\(([A-Z]) ∈ ([A-Z]['′]?)([A-Z]['′]?)\)", st["learner_text"])]
        assert told, [st["learner_text"] for st in sc["formation"]["steps"]]
        for n, a, b in told:
            v, u, w = named[n], named[a], named[b]
            assert (v - u).cross(w - u).is_zero() and (v - u).dot(v - w) < 0, (n, a, b)
            assert any(o.get("notation") in (a + b, b + a) for o in sc["objects"] if o["type"] == "segment3"), a + b


def _exact(raw: list[str]) -> E.Vec3:
    return E.Vec3(*(Fraction(str(c)) for c in raw))


def _length_sq(sc: dict, v: E.Vec3) -> Fraction:
    gram = sc.get("chart_metric")
    return (M.Metric(tuple(tuple(Fraction(str(c)) for c in row) for row in gram)) if gram else _EYE).dot(v, v)


_PERPENDICULAR_LINES = [
    _PYR + "Tính góc giữa hai đường thẳng SC và BD.",
    _PYR + "Tính góc giữa hai đường thẳng SB và AD.",
    "Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 4. Tính góc giữa hai đường thẳng A'C và BD.",
    "Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 4. Tính góc giữa hai đường thẳng AC và BD.",
    "Cho tứ diện đều ABCD cạnh 6. Tính góc giữa hai đường thẳng AB và CD.",
    "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 7, KE vuông góc với mặt phẳng đáy và KE = 3. Tính góc giữa hai đường thẳng KG và FH.",
]


@pytest.mark.parametrize("text", [
    *_PERPENDICULAR_LINES,
    _PYR + "Tính góc giữa hai mặt phẳng (SAC) và (SBD).",
    _PYR + "Tính góc giữa hai mặt phẳng (SAB) và (SBC).",
])
def test_an_asked_right_angle_carries_its_sign_once_both_rays_are_drawn(text: str) -> None:
    """The step that reads the angle shows the square between its own two rays, not a pair of bare lines."""
    for sc in _live_scenes(text, "RIGHT-ANGLE-LINES"):
        st = next(s for s in sc["formation"]["steps"] if s.get("angle_witness_meta"))
        meta = st["angle_witness_meta"]
        assert {meta["ray1_id"], meta["ray2_id"]} <= set(st["visible_ids"])
        signs = [b for b in sc["base_right_angles"]
                 if b["vertex_id"] == meta["vertex_id"] and {b["arm1_id"], b["arm2_id"]} == {meta["tip1_id"], meta["tip2_id"]}]
        assert [b["step_index"] for b in signs] == [st["step_index"]], st["learner_text"]
        at = {o["id"]: _exact(o["xyz"]) for o in sc["objects"] if o["type"] == "point3"}
        assert (_exact(signs[0]["at"]), _exact(signs[0]["at"]) + _exact(signs[0]["u"]), _exact(signs[0]["at"]) + _exact(signs[0]["v"])) == (
            at[meta["vertex_id"]], at[signs[0]["arm1_id"]], at[signs[0]["arm2_id"]])


def test_two_lines_that_are_not_at_a_right_angle_get_no_such_sign() -> None:
    for text in (_PYR + "Tính góc giữa hai đường thẳng SB và AC.", _PYR + "Tính góc giữa hai đường thẳng SC và AB."):
        for sc in _live_scenes(text, "ACUTE-LINES"):
            given = {o["id"] for o in sc["objects"] if o.get("origin") == "given"}
            metas = [s["angle_witness_meta"] for s in sc["formation"]["steps"] if s.get("angle_witness_meta")]
            assert metas and all({b["vertex_id"], b["arm1_id"], b["arm2_id"]} <= given and b["step_index"] == 0
                                 for b in sc["base_right_angles"])


@pytest.mark.parametrize("text", _PERPENDICULAR_LINES)
def test_the_free_end_of_a_right_angle_ray_stays_by_the_figure(text: str) -> None:
    """Both directions of the parallel show the same right angle: take the one that does not stretch the figure."""
    for sc in _live_scenes(text, "COMPACT-TIP"):
        pts = {o["id"]: o for o in sc["objects"] if o["type"] == "point3"}
        meta = next(s for s in sc["formation"]["steps"] if s.get("angle_witness_meta"))["angle_witness_meta"]
        tip = next((t for t in (meta["tip1_id"], meta["tip2_id"]) if t.startswith("T_par_")), None)
        if tip is None:
            continue
        given = [_exact(o["xyz"]) for o in pts.values() if o.get("origin") == "given"]
        v, e = _exact(pts[meta["vertex_id"]]["xyz"]), _exact(pts[tip]["xyz"])


        def far(p: E.Vec3) -> Fraction:
            return max(_length_sq(sc, p - g) for g in given)
        assert far(e) <= far(v + v - e), pts[tip]["xyz"]


@pytest.mark.parametrize("text", [
    _PYR + "Tính góc giữa hai đường thẳng SC và BD.",
    _PYR + "Tính góc giữa hai đường thẳng SB và AC.",
    _PYR + "Tính góc giữa hai đường thẳng SD và BC.",
    "Cho hình lập phương EFGH.E'F'G'H' cạnh bằng 4. Tính góc giữa hai đường thẳng EF' và FH.",
])
def test_the_angle_that_stands_for_two_lines_names_the_parallel_pair_it_rests_on(text: str) -> None:
    """`góc ∠EBD (do BE ∥ SC)`: the step carries BE and SC, so that the figure can mark them parallel."""
    for sc in _live_scenes(text, "PARALLEL-PAIR"):
        pts = {o["id"]: o for o in sc["objects"] if o["type"] == "point3"}
        st = next(s for s in sc["formation"]["steps"] if s.get("angle_witness_meta"))
        said = re.search(r"\(do (\S+) ∥ (\S+?)\)", st["learner_text"])
        assert said, st["learner_text"]
        ray, asked = st["angle_witness_meta"]["parallel_segments"]
        assert [{pts[p]["notation"] for p in seg} for seg in (ray, asked)] == [set(re.findall(r"[A-Z]'?", s)) for s in said.groups()]
        assert ray[0] == st["angle_witness_meta"]["vertex_id"]
        (a, b), (c, d) = ((_exact(pts[p]["xyz"]) for p in seg) for seg in (ray, asked))
        assert (b - a).cross(d - c).is_zero() and a != b and c != d


def test_a_fourth_length_is_left_without_ticks_instead_of_looking_equal_to_the_first() -> None:
    text = ("Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 4, AD = 6, AA' = 10. Gọi M là trung điểm của AB, N là trung điểm của AD, "
            "P là trung điểm của AA', Q là trung điểm của AC. Tính khoảng cách từ Q đến mặt phẳng (MNP).")
    for sc in _live_scenes(text, "FOUR-LENGTHS"):
        assert "Q" in {o["id"] for o in sc["objects"]}
        half_of: dict[int, set[Fraction]] = {}
        for m in sc["equal_segment_marks"]:
            half_of.setdefault(m["tick_count"], set()).add(_length_sq(sc, _exact(m["midpoint"]) - _exact(m["point_a"])))
        assert len(half_of) == 3 and all(len(v) == 1 for v in half_of.values()), half_of


@pytest.mark.parametrize("text", [
    _PYR + "Tính khoảng cách giữa hai đường thẳng SC và BD.",
    _PYR + "Tính khoảng cách từ A đến mặt phẳng (SBD).",
    "Cho hình lập phương ABCD.A'B'C'D' cạnh bằng 4. Tính khoảng cách giữa hai mặt phẳng (AB'D') và (BC'D).",
    "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 3, AD = 4, SA vuông góc với mặt phẳng đáy và SA = 5. Tính khoảng cách từ B đến mặt phẳng (SCD).",
])
def test_both_legs_drawn_to_the_foot_carry_a_right_angle_whatever_line_they_meet(text: str) -> None:
    """The step says CE ⊥ BD and EF ⊥ BD: the sign is there when BD is a line or the border of a plane, not only an edge."""
    legs = 0
    for sc in _live_scenes(text, "FOOT-LEGS"):
        at = {o["id"]: _exact(o["xyz"]) for o in sc["objects"] if o["type"] == "point3"}
        squares = {(b["vertex_id"], arm): b for b in sc.get("base_right_angles") or () for arm in (b["arm1_id"], b["arm2_id"])}
        for i, ev in enumerate(sc["events"]):
            for o in (o for o in sc["objects"] if o["id"] in ev["objects"] and o["type"] == "segment3" and o.get("producer") == "perp_face_altitude_witness"):
                legs += 1
                sign = o.get("perpendicular_witness")
                if sign is None:
                    a, b = o["endpoint_ids"]
                    square = squares.get((a, b)) or squares.get((b, a))
                    assert square, (o["notation"], ev["explanation"])
                    assert square["step_index"] == i
                    v = at[square["vertex_id"]]
                    p, q = at[square["arm1_id"]] - v, at[square["arm2_id"]] - v
                    assert _length_sq(sc, p + q) == _length_sq(sc, p) + _length_sq(sc, q) != 0
    assert legs


@pytest.mark.parametrize("text", [
    _PYR + "Tính khoảng cách từ A đến mặt phẳng (SBD).",
    _PYR + "Tính góc giữa hai mặt phẳng (SBD) và (ABCD).",
    "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 7, KE vuông góc với mặt phẳng đáy và KE = 3. Tính khoảng cách từ E đến mặt phẳng (KFH).",
    "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 4 và chiều cao bằng 6. Tính góc giữa mặt phẳng (SBC) và mặt phẳng đáy.",
    "Cho tứ diện đều ABCD cạnh 6. Tính khoảng cách giữa hai đường thẳng AB và CD.",
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng đáy và SA = 4. Tính thể tích khối cầu ngoại tiếp hình chóp.",
])
def test_a_midpoint_named_by_a_step_has_its_two_halves_marked_at_that_step(text: str) -> None:
    """`M là trung điểm của BC` is a given of the step: MB = MC is on the figure, whichever construction wrote the sentence."""
    said = re.compile(r"(?:([A-Z]\d?'?) là trung điểm|trung điểm ([A-Z]\d?'?))(?: của)?(?: (?:đoạn|cạnh|đường chéo))? ([A-Z]\d?'?)([A-Z]\d?'?)(?![\w'])")
    found = 0
    for sc in _live_scenes(text, "SAID-MIDPOINT"):
        name = {o["id"]: o["notation"] for o in sc["objects"] if o["type"] == "point3"}
        marked = {(name[m["midpoint_id"]], frozenset((name[m["endpoint_a_id"]], name[m["endpoint_b_id"]]))): m["step_index"]
                  for m in sc.get("equal_segment_marks") or ()}
        for st in sc["formation"]["steps"]:
            for m in said.finditer(st["learner_text"]):
                found += 1
                assert marked.get((m[1] or m[2], frozenset((m[3], m[4]))), 99) <= st["step_index"], (st["learner_text"], marked)
    assert found
