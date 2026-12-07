"""Regression and audit tests for Phase B (Registry /33 23-operator contracts)
and Phase C (HN11 dual-path contradiction, D02-D04 v1/v2 refinement, §13 planner bounds).
"""

from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import sys
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    execute_operator,
)
from app.simulation.construction.state import (  # noqa: E402
    ConstructionNode,
    GoalSpec,
    PendingConstruction,
    build_initial_frame,
    prune_to_goal_closure,
)
from app.simulation.construction.verifier import VerificationError  # noqa: E402
from scripts import evaluate_axo_construction_v1 as eval_v1  # noqa: E402
from scripts import evaluate_independent_construction_v2 as eval_v2  # noqa: E402
from scripts import evaluate_session2_construction as eval_s2  # noqa: E402


def test_23_operator_contract_compliance_and_decisions() -> None:
    report = verify_operator_contract_compliance()
    assert report["compliant"] is True
    assert report["operator_count"] == 33
    assert report["registry_33_count"] == 64
    assert report["mapped_direct_count"] == 14
    assert report["missing_registry_ids"] == []
    assert report["invalid_contracts"] == []
    assert report["counts_by_decision"] == {
        "MAPPED_DIRECT": 14,
        "WRAP_COMPATIBLE_PRIMITIVE": 3,
        "WRAP_DEDUCTIVE_THEOREM_CONTRACT": 3,
        "DEFER_PROPOSE_REGISTRY_ADDITION": 13,
    }
    assert set(OPERATOR_SPECS.keys()) and all(
        bool(spec.exact_kernel_backing) and bool(spec.verification_authority_kind)
        for spec in OPERATOR_SPECS.values()
    )


def test_hn11_dual_path_contradiction_without_relaxing_source_gate() -> None:
    hn11 = next(c for c in eval_v2.build_independent_holdout_cases() if c["case_id"].startswith("HN11"))
    dp_v2 = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget()

    # Path 1: exact HN11 text missing base triangle name before "tam giác" -> Source Gate refuses fail-closed
    raw_payload = {
        "schema": "typed-facts/2",
        "facts": [
            {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
            *list(hn11["chart_premises"]),
            {"id": "q1", "kind": "question", "role": "question", "quantity": "volume", "solid": "S.ABC", "quotes": ["Tính thể tích khối chóp S.ABC."]},
        ],
    }
    bridge_raw = bridge_verified_facts_to_construction_input(
        case_id="test_hn11_raw",
        problem_text=f"{hn11['problem_text']} Tính thể tích khối chóp S.ABC.",
        raw_facts_payload=raw_payload,
    )
    assert bridge_raw.accepted is False
    assert bridge_raw.source_gate_code == "SOURCE_PREMISE_UNREAD"

    # Path 2a: direct holdout v2 frame catches conflicting AB=a vs BC=3a on isosceles right triangle at B
    frame_direct = build_initial_frame(
        case_id=hn11["case_id"],
        problem_text=hn11["problem_text"],
        solid_spec=hn11["solid_spec"],
        chart_premises=hn11["chart_premises"],
        pending_constructions=list(hn11["pending"]),
    )
    res_direct = dp_v2.plan(frame=frame_direct, goal_spec=hn11["goal_spec"], budget=budget)
    assert res_direct.status == "CONTRADICTORY_CONSTRAINTS"

    # Path 2b: grounded Source-Gate wording flows through bridge into planner v2 -> CONTRADICTORY_CONSTRAINTS
    grounded_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, "
        "AB = a, BC = 3a, SA vuông góc (ABC), SA = a. Tính thể tích khối chóp S.ABC."
    )
    grounded_payload = {
        "schema": "typed-facts/2",
        "facts": [
            {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
            {"id": "f1", "kind": "right_angle", "role": "premise", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông cân tại B"]},
            {"id": "f2", "kind": "equal_lengths", "role": "premise", "points_a": ["B", "A"], "points_b": ["B", "C"], "quotes": ["tam giác vuông cân tại B"]},
            {"id": "f3", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
            {"id": "f4", "kind": "length", "role": "premise", "measure": "segment", "points": ["B", "C"], "value": "3a", "quotes": ["BC = 3a"]},
            {"id": "f5", "kind": "perpendicular", "role": "premise", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc (ABC)"]},
            {"id": "f6", "kind": "length", "role": "premise", "measure": "segment", "points": ["S", "A"], "value": "a", "quotes": ["SA = a"]},
            {"id": "q1", "kind": "question", "role": "question", "quantity": "volume", "solid": "S.ABC", "quotes": ["Tính thể tích khối chóp S.ABC."]},
        ],
    }
    bridge_grounded = bridge_verified_facts_to_construction_input(
        case_id="test_hn11_grounded",
        problem_text=grounded_text,
        raw_facts_payload=grounded_payload,
    )
    assert bridge_grounded.accepted is True
    assert bridge_grounded.frame is not None and bridge_grounded.goal_spec is not None
    res_grounded = dp_v2.plan(frame=bridge_grounded.frame, goal_spec=bridge_grounded.goal_spec, budget=budget)
    assert res_grounded.status == "CONTRADICTORY_CONSTRAINTS"

    # Path 2c: square polygon shape conflicting edge lengths AB=a, BC=2a -> CONTRADICTORY_CONSTRAINTS
    sq_frame = build_initial_frame(
        case_id="test_hn11_square_conflict",
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông, AB = a, BC = 2a, SA vuông góc (ABCD), SA = a.",
        solid_spec={"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"], "quote": "Cho hình chóp S.ABCD"},
        chart_premises=[
            {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": ["A", "B", "C", "D"], "quotes": ["đáy ABCD là hình vuông"]},
            {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
            {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
            {"id": "p4", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C", "D"], "quotes": ["SA vuông góc (ABCD)"]},
            {"id": "p5", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "a", "quotes": ["SA = a"]},
        ],
    )
    res_sq = dp_v2.plan(frame=sq_frame, goal_spec=GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"), budget=budget)
    assert res_sq.status == "CONTRADICTORY_CONSTRAINTS"


def test_v1_vs_v2_d02_d03_d04_negative_refinement() -> None:
    cases = {c["case_id"]: c for c in eval_v1.build_benchmark_cases() if c["case_id"].startswith(("D02_", "D03_", "D04_"))}
    assert len(cases) == 3
    dp_v1 = DynamicConstructionPlanner(mode="v1")
    dp_v2 = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget()

    for cid, case in cases.items():
        frame = build_initial_frame(
            case_id=cid,
            problem_text=case["problem_text"],
            solid_spec=case["solid_spec"],
            chart_premises=case["chart_premises"],
            pending_constructions=list(case.get("pending") or []),
        )
        r1 = dp_v1.plan(frame=frame, goal_spec=case["goal_spec"], budget=budget)
        r2 = dp_v2.plan(frame=frame, goal_spec=case["goal_spec"], budget=budget)
        assert r1.status == "CONTRADICTORY_CONSTRAINTS"
        assert r2.status == "DEGENERATE_CONSTRUCTION"


@pytest.mark.parametrize("depth,expected_coef", [(2, "1/2"), (8, "1/128"), (20, "1/524288")])
def test_section13_depth_sweep_exact_rationals(depth: int, expected_coef: str) -> None:
    txt, sol, prems = eval_v2._cuboid_122()
    pending: list[PendingConstruction] = []
    prev = "A'"
    for idx in range(1, depth + 1):
        lbl = f"M{idx}"
        pending.append(PendingConstruction(f"req_{idx}", "op.midpoint_segment", lbl, {"a": "A", "b": prev}))
        prev = lbl
    frame = build_initial_frame(case_id=f"test_depth_{depth}", problem_text=txt, solid_spec=sol, chart_premises=prems, pending_constructions=pending)
    dp_v2 = DynamicConstructionPlanner(mode="v2")
    res = dp_v2.plan(
        frame=frame,
        goal_spec=GoalSpec("segment_length", {"a": "A", "b": prev}, "a"),
        budget=SearchBudget(max_depth=max(depth + 4, 12), max_expanded_states=300, max_graph_nodes=128, max_wall_clock_ms=5000.0),
    )
    assert res.status == "GOAL_VERIFIED"
    plan0 = res.plans[0]
    assert plan0.verification_report.passed is True
    assert Fraction(str(plan0.answer_exact["coef"])) == Fraction(expected_coef)


def test_section13_closure_pruning_degeneracy_multiplan_and_budget() -> None:
    txt, sol, prems = eval_v2._cuboid_122()
    dp_v2 = DynamicConstructionPlanner(mode="v2")

    # Multi-goal + unused pending construction omitted from goal closure
    frame_multi = build_initial_frame(
        case_id="test_multi_goal",
        problem_text=txt,
        solid_spec=sol,
        chart_premises=prems,
        pending_constructions=[
            PendingConstruction("pm", "op.midpoint_segment", "M", {"a": "A", "b": "B"}),
            PendingConstruction("pn", "op.midpoint_segment", "N", {"a": "C", "b": "D"}),
            PendingConstruction("pz", "op.midpoint_segment", "Z_AUX", {"a": "B'", "b": "C'"}),
        ],
    )
    res_multi = dp_v2.plan(
        frame=frame_multi,
        goal_specs=(
            GoalSpec("segment_length", {"a": "A", "b": "M"}, "a"),
            GoalSpec("segment_length", {"a": "M", "b": "N"}, "a"),
        ),
        budget=SearchBudget(),
    )
    assert res_multi.status == "GOAL_VERIFIED"
    assert res_multi.plans[0].answers == {"q1": "a/2", "q2": "2a"}

    # Explicitly inject an unreferenced auxiliary node and verify prune_to_goal_closure strips it
    pg = res_multi.plans[0].proof_graph
    template_node = pg.nodes[0]
    orphan_node = replace(
        template_node,
        node_id="n_orphan_aux",
        node_type="CONSTRUCTION",
        geometric_object_type="point",
        producing_operation_id="op.midpoint_segment",
        output_objects=("pt_Z_ORPHAN",),
        dependency_ids=(),
    )
    bloated = replace(pg, nodes=(*pg.nodes, orphan_node))
    pruned = prune_to_goal_closure(bloated)
    assert "n_orphan_aux" not in {n.node_id for n in pruned.nodes}

    # Degenerate intersections raise VerificationError fail-closed
    frame_cub = build_initial_frame(case_id="test_degen", problem_text=txt, solid_spec=sol, chart_premises=prems)
    with pytest.raises(VerificationError, match="DEGENERATE_PARALLEL_NO_INTERSECTION"):
        execute_operator("op.intersect_coplanar_lines", {"line1": frame_cub.lines["ln_A_B"], "line2": frame_cub.lines["ln_C_D"]}, None, frame_cub.chart_metric)
    with pytest.raises(VerificationError, match="DEGENERATE_PARALLEL_NO_INTERSECTION"):
        execute_operator("op.intersect_line_plane", {"line": frame_cub.lines["ln_A'_B'"], "plane": frame_cub.planes["day_ABCD"]}, None, frame_cub.chart_metric)
    with pytest.raises(VerificationError, match="DEGENERATE_PARALLEL_NO_INTERSECTION"):
        execute_operator("op.intersect_planes", {"plane1": frame_cub.planes["day_ABCD"], "plane2": frame_cub.planes["day_A'B'C'D'"]}, None, frame_cub.chart_metric)

    # Multi-plan dedup + invariance & budget exhaustion
    rs_txt, rs_sol, rs_prems = eval_s2._right_sq_24()
    frame_mp = build_initial_frame(case_id="test_mp", problem_text=rs_txt, solid_spec=rs_sol, chart_premises=rs_prems)
    res_mp = dp_v2.plan(frame=frame_mp, goal_spec=GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"), budget=SearchBudget(max_plans=3))
    assert res_mp.status == "GOAL_VERIFIED"
    assert len(res_mp.plans) >= 2
    assert len({p.answer for p in res_mp.plans}) == 1
    assert len({tuple(p.operator_lineage) for p in res_mp.plans}) == len(res_mp.plans)

    res_budget = dp_v2.plan(
        frame=frame_mp,
        goal_spec=GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"),
        budget=SearchBudget(max_expanded_states=1, max_candidate_operators=1, max_depth=1),
    )
    assert res_budget.status == "SEARCH_RESOURCE_LIMIT"
