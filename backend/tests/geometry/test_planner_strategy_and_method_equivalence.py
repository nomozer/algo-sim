# -*- coding: utf-8 -*-
"""CSISV Cycle 1 Unit Tests: Target-Resolved Strategy-Aware M0 Heuristic & Commutative Method Equivalence."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_agci_benchmark_corpus as BG  # noqa: E402
from scripts.eval_tools import benchmark_workloads as S  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import ConstructionNode, ConstructionProofGraph  # noqa: E402
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.prerequisites import (  # noqa: E402
    build_strategy_aware_prerequisite_plan,
    compute_dependency_aware_heuristic,
    compute_strategy_aware_heuristic,
)
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _method_theorem_family,
    canonical_method_signature_v2,
    classify_method_equivalence,
)
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
from app.simulation.geometry.metric import Metric  # noqa: E402


def _id_metric() -> Metric:
    return Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


def _node(nid: str, op: str | None, inputs: dict[str, str], out: tuple[str, ...], ntype: str = "CONSTRUCTION", extra_ctx: dict | None = None) -> ConstructionNode:
    ctx: dict = {"inputs": dict(inputs), "params": {}}
    if extra_ctx:
        ctx.update(extra_ctx)
    return ConstructionNode(
        node_id=nid,
        node_type=ntype,  # type: ignore[arg-type]
        geometric_object_type="point3",
        object_refs=tuple(inputs.values()) + out,
        geometry_context=ctx,
        source_fact_refs=(),
        producing_operation_id=op,
        input_object_ids=tuple(inputs.values()),
        preconditions=(),
        derived_constraints=(),
        output_objects=out,
        dependency_ids=(),
        verification_status="VERIFIED",
        verification_evidence={},
    )


def _obj(oid: str, origin: str, kind: str, key: str) -> ConstructionObject:
    return ConstructionObject(
        object_id=oid,
        origin=origin,  # type: ignore[arg-type]
        object_kind=kind,  # type: ignore[arg-type]
        canonical_geom_key=key,
        label=oid,
        exact_value=None,
    )


def test_commutative_slots_v2_covers_all_planner_operators_without_false_splits():
    objs = {
        "S": _obj("S", "GIVEN_OBJECT", "point3", "pt(0,0,5)"),
        "A": _obj("A", "GIVEN_OBJECT", "point3", "pt(0,0,0)"),
        "B": _obj("B", "GIVEN_OBJECT", "point3", "pt(4,0,0)"),
        "C": _obj("C", "GIVEN_OBJECT", "point3", "pt(0,4,0)"),
        "l1": _obj("l1", "GIVEN_OBJECT", "line3", "ln(l1)"),
        "l2": _obj("l2", "GIVEN_OBJECT", "line3", "ln(l2)"),
        "p1": _obj("p1", "GIVEN_OBJECT", "plane3", "pl(p1)"),
        "p2": _obj("p2", "GIVEN_OBJECT", "plane3", "pl(p2)"),
        "edge": _obj("edge", "GIVEN_OBJECT", "line3", "ln(edge)"),
        "ln_ab": _obj("ln_ab", "AUXILIARY_CONSTRUCTION", "line3", "ln(AB)"),
        "x_pt": _obj("x_pt", "AUXILIARY_CONSTRUCTION", "point3", "pt(X)"),
        "seg": _obj("seg", "AUXILIARY_CONSTRUCTION", "segment3", "sg(SA)"),
    }
    given = [_node(f"g_{k}", None, {}, (k,), ntype="GIVEN") for k in ("S", "A", "B", "C", "l1", "l2", "p1", "p2", "edge")]
    goal_nd = _node("goal", "goal.distance_point_plane", {"point": "S", "plane": "p1"}, ("kq",), ntype="GOAL", extra_ctx={"goal_kind": "distance_point_plane", "operands": {"point": "S", "plane": "p1"}})

    def _mk(steps: list[ConstructionNode]) -> ConstructionProofGraph:
        return ConstructionProofGraph(
            graph_id="COMM_CHECK",
            nodes=tuple(given + steps + [goal_nd]),
            objects=objs,
            goal_node_ids=("goal",),
            chart_metric=_id_metric(),
            length_unit="a",
        )

    # Use role-distinct operands (e.g., S=goal point vs A/l1 vs B/l2 in goal) so sequence differs without commutative folding
    pairs = [
        ("op.line_through_points", {"a": "S", "b": "A"}, {"a": "A", "b": "S"}, ("ln_ab",)),
        ("op.connect_segment", {"a": "S", "b": "A"}, {"a": "A", "b": "S"}, ("seg",)),
        ("op.intersect_coplanar_lines", {"line1": "edge", "line2": "l2"}, {"line1": "l2", "line2": "edge"}, ("x_pt",)),
        ("op.deduce_line_perp_plane_two_lines", {"line": "edge", "planar_line1": "l1", "planar_line2": "l2", "plane": "p1"}, {"line": "edge", "planar_line1": "l2", "planar_line2": "l1", "plane": "p1"}, ()),
        ("op.triangle_circumcenter", {"a": "S", "b": "B", "c": "C"}, {"a": "C", "b": "S", "c": "B"}, ("x_pt",)),
        ("op.construct_dihedral_linear_angle", {"plane1": "p1", "plane2": "p2", "edge": "edge"}, {"plane1": "p2", "plane2": "p1", "edge": "edge"}, ()),
    ]
    # Add an extra distinguishing step on l1 and edge so l1 != l2 in role color
    anchor = _node("s0", "op.project_point_to_line", {"point": "S", "line": "l1"}, ("x_pt",))
    for op_id, in_a, in_b, outs in pairs:
        pg_a = _mk([anchor, _node("s1", op_id, in_a, outs)])
        pg_b = _mk([anchor, _node("s1", op_id, in_b, outs)])
        assert canonical_method_signature_v2(pg_a) == canonical_method_signature_v2(pg_b), f"Split signature on {op_id}"
        lbl, _ = classify_method_equivalence(pg_a, pg_b)
        assert lbl in ("TRIVIAL_REORDERING", "IDENTICAL_CORE_METHOD"), f"Expected equivalent for {op_id}, got {lbl}"
        if "p1" in in_a.values() or "S" in in_a.values() or "l1" in in_a.values():
            assert lbl == "TRIVIAL_REORDERING", f"Expected TRIVIAL_REORDERING for role-distinct {op_id}, got {lbl}"


def test_strategy_aware_prereq_target_resolution_and_historical_preservation():
    wl185, _ = S.load_cicesq_workloads()
    by_id = {x["case_id"]: x for x in wl185}
    pl = DynamicConstructionPlanner(mode="v2")

    # 1. Target-resolved prerequisite plan does NOT falsely mark P75_47 distance_point_plane as already projected at s0
    p47 = by_id["P75_47_mg_rtri"]
    st0_47 = make_initial_search_state(p47["frame"])
    old_plan = compute_dependency_aware_heuristic(st0_47, (p47["goal_specs"][0],))
    new_dag_47 = build_strategy_aware_prerequisite_plan(st0_47, p47["goal_specs"])
    assert old_plan == 1.0  # legacy bug: marked n_proj satisfied prematurely
    assert any(not nd.satisfied for nd in new_dag_47.nodes_by_id.values() if nd.label == "project_point_to_plane_or_transfer")
    assert compute_strategy_aware_heuristic(st0_47, p47["goal_specs"]) > old_plan

    # 2. P75_47 solves in much fewer Stage-A expansions without Rel98; historical engine stays bit-identical
    b_hist = SearchBudget(max_plans=3, **S.BUDGET_COMMON, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified-stage-b-progress"])
    b_strat = SearchBudget(max_plans=3, **S.BUDGET_COMMON, **P.SEARCH_ENGINES["optimized-s2-strategy-aware-stage-b-progress"])
    b_ucs = SearchBudget(max_plans=3, **S.BUDGET_COMMON, **P.SEARCH_ENGINES["optimized-s2-ucs"])

    r_hist = pl.plan(frame=p47["frame"], goal_specs=p47["goal_specs"], budget=b_hist)
    r_strat = pl.plan(frame=p47["frame"], goal_specs=p47["goal_specs"], budget=b_strat)
    r_ucs = pl.plan(frame=p47["frame"], goal_specs=p47["goal_specs"], budget=b_ucs)
    assert r_hist.status == "GOAL_VERIFIED" and r_strat.status == "GOAL_VERIFIED" and r_ucs.status == "GOAL_VERIFIED"
    # 206 → 204 (System Final Completion): the circumsphere candidate generator ranks a lateral edge whose midpoint
    # lies on the base axis first (SC here); same answer, same strategy-aware count.
    # 204 → 102 (integrated development): an on-axis midpoint is the centre with no mediator plane, so the historical
    # engine's first plan is one operator shallower; same answer below.
    # 102 → 99: one foot of the perpendicular per plan when the base offers it; the states with a second one are gone.
    assert r_hist.telemetry["first_plan_expanded_states"] == 99
    assert r_strat.telemetry["first_plan_expanded_states"] < 40
    assert r_strat.plans[0].answer == r_hist.plans[0].answer

    # 3. Three verified plans spanning 2 distinct theorem families under Strategy-Aware M0 + Rel98. (Was P75_70: its
    # height is given, and the two further plans only proved that same height again.)
    p07 = by_id["P75_07_skew_sq_pyr"]
    gf = S.guide_factory("unified_rel98_consolidated")
    r07_m0, _ = S.run_case(pl, p07, engine="optimized-s2-strategy-aware-stage-b-progress", guide_fac=None, max_plans=3)
    r07_rel, _ = S.run_case(
        pl,
        p07,
        engine="optimized-s2-strategy-aware-stage-b-progress",
        guide_fac=gf,
        max_plans=3,
        guide_overrides={"timeout_mode": "work_units", "max_call_work_units": 4096},
    )
    for rr in (r07_m0, r07_rel):
        assert rr.status == "GOAL_VERIFIED" and len(rr.plans) == 3
        fams = {_method_theorem_family(p.proof_graph) for p in rr.plans}
        assert len(fams) >= 2
