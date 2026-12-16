# -*- coding: utf-8 -*-
"""CPSEQ Cycle 1 Unit Tests: Target Resolution & Fast Strategy-Aware M0 Efficiency with Bit-Identical Parity."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "backend/scripts"
CIRC_TOOLS = ROOT / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools"
for _p in (str(SCRIPTS_DIR), str(CIRC_TOOLS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import circ_common as S  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import ConstructionNode  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _resolve_object_by_ref,
)
from app.simulation.construction.prerequisites import (  # noqa: E402
    ExactTargetKeyCache,
    compile_strategy_goal_context,
    compute_strategy_aware_heuristic,
    compute_strategy_aware_heuristic_fast,
)
from app.simulation.construction.presentation_adapter import canonical_method_signature_v2  # noqa: E402
from app.simulation.construction.state import PlannerSearchState, make_initial_search_state  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry.metric import Metric  # noqa: E402


def _id_metric() -> Metric:
    return Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


def _sample_state(collinear_extra: bool = False, include_mid_node: bool = False) -> PlannerSearchState:
    from app.simulation.construction.state import InitialGeometryFrame

    pts = {
        "A": E.Point3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Point3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Point3(Fraction(0), Fraction(2), Fraction(0)),
        "S": E.Point3(Fraction(0), Fraction(0), Fraction(2)),
    }
    if collinear_extra:
        pts["D"] = E.Point3(Fraction(1), Fraction(0), Fraction(0))  # collinear on AB

    igf = InitialGeometryFrame(
        case_id="unit_test_frame",
        problem_text="",
        length_unit="a",
        chart_metric=_id_metric(),
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={"ln_A_B": E.Line3.through(pts["A"], pts["B"])},
        segments={"seg_A_B": E.Segment3.between(pts["A"], pts["B"])},
        planes={"day_ABC": E.Plane3.through(pts["A"], pts["B"], pts["C"])},
        polyhedron=None,
        given_relations=(),
        source_fact_refs={},
        pending_constructions=(),
    )
    st = make_initial_search_state(igf)
    if include_mid_node:
        out_id = "D" if "D" in pts else "A"
        st = replace(
            st,
            nodes=st.nodes
            + (
                ConstructionNode(
                    node_id="n_mid",
                    node_type="CONSTRUCTION",
                    geometric_object_type="point3",
                    object_refs=(out_id,),
                    geometry_context={},
                    source_fact_refs=(),
                    producing_operation_id="op.midpoint_segment",
                    input_object_ids=("A", "B"),
                    preconditions=(),
                    derived_constraints=(),
                    output_objects=(out_id,),
                    dependency_ids=(),
                    verification_status="VERIFIED",
                    verification_evidence={},
                ),
            ),
        )
    return st


def test_exact_target_key_cache_matches_collinear_and_aliases() -> None:
    st = _sample_state(collinear_extra=True)
    kc = ExactTargetKeyCache()

    # Collinear 3-point plane must match baseline None without raising
    assert _resolve_object_by_ref(st, ["A", "B", "D"], "plane3", key_cache=None) is None
    assert _resolve_object_by_ref(st, ["A", "B", "D"], "plane3", key_cache=kc) is None
    # Non-collinear base face ABC resolves identically
    base0 = _resolve_object_by_ref(st, ["A", "B", "C"], "plane3", key_cache=None)
    base1 = _resolve_object_by_ref(st, ["A", "B", "C"], "plane3", key_cache=kc)
    assert base0 is not None and base0 == base1
    # Cached hit preserves exact key even on swapped vertex order
    base2 = _resolve_object_by_ref(st, ["C", "B", "A"], "plane3", key_cache=kc)
    assert base2 == base0

    # Aliased point resolution
    st_alias = replace(st, label_aliases={**dict(st.label_aliases), "A_alias": "A"})
    for kind, ref in (
        ("line3", ["A_alias", "B"]),
        ("line3", "ln_A_alias_B"),
        ("segment3", ["A_alias", "B"]),
        ("plane3", ["A_alias", "B", "C"]),
    ):
        assert _resolve_object_by_ref(st_alias, ref, kind, key_cache=kc) == _resolve_object_by_ref(
            st_alias, ref, kind, key_cache=None
        )


def test_fast_strategy_heuristic_matches_empty_key_to_ids_and_node_flags() -> None:
    st_full = _sample_state(collinear_extra=True, include_mid_node=False)
    st_mid = _sample_state(collinear_extra=True, include_mid_node=True)
    # Synthetic state with empty key_to_ids must safely fall back cleanly
    st_no_idx = replace(st_full, key_to_ids={})

    goals = (
        GoalSpec(goal_kind="circumscribed_sphere_radius", operands={"base": ["A", "B", "C"]}),
        GoalSpec(goal_kind="distance_skew_lines", operands={"line1": ["S", "A"], "line2": ["B", "C"]}),
        GoalSpec(goal_kind="angle_line_plane", operands={"line": ["S", "B"], "plane": ["A", "B", "C"]}),
    )
    ctx_main = compile_strategy_goal_context(goals)
    for st, use_ctx in (
        (st_full, ctx_main),
        (st_mid, ctx_main),
        (st_no_idx, compile_strategy_goal_context(goals)),
    ):
        h_orig = compute_strategy_aware_heuristic(st, goals)
        h_fast = compute_strategy_aware_heuristic_fast(st, goals, use_ctx)
        assert h_fast == h_orig
        # Repeating checks memo hits match exact scalar
        assert compute_strategy_aware_heuristic_fast(st, goals, use_ctx) == h_orig
        for g in goals:
            assert compute_strategy_aware_heuristic_fast(st, (g,), use_ctx) == compute_strategy_aware_heuristic(st, (g,))


def test_cpseq_engines_preserve_exact_trajectory_and_methods_on_wl24() -> None:
    _, wl24 = S.load_cicesq_workloads()
    planner = DynamicConstructionPlanner(mode="v2")
    engines = (
        "optimized-s2-cpseq-opt-res-stage-b-progress",
        "optimized-s2-cpseq-inc-prereq-stage-b-progress",
        "optimized-s2-cpseq-stage-b-progress",
    )
    for item in wl24:
        ref_res = planner.plan(
            frame=item["frame"],
            goal_specs=item["goal_specs"],
            budget=SearchBudget(
                max_depth=8,
                max_expanded_states=250,
                max_candidate_operators=600,
                max_wall_clock_ms=2500.0,
                max_plans=3,
                **P.SEARCH_ENGINES["optimized-s2-strategy-aware-stage-b-progress"],
            ),
        )
        ref_methods = [canonical_method_signature_v2(pl.proof_graph, item["goal_specs"]) for pl in ref_res.plans]
        for eng in engines:
            res = planner.plan(
                frame=item["frame"],
                goal_specs=item["goal_specs"],
                budget=SearchBudget(
                    max_depth=8,
                    max_expanded_states=250,
                    max_candidate_operators=600,
                    max_wall_clock_ms=2500.0,
                    max_plans=3,
                    **P.SEARCH_ENGINES[eng],
                ),
            )
            assert res.status == ref_res.status
            assert len(res.plans) == len(ref_res.plans)
            assert res.telemetry["expanded_states"] == ref_res.telemetry["expanded_states"]
            assert res.telemetry["first_plan_expanded_states"] == ref_res.telemetry["first_plan_expanded_states"]
            assert [canonical_method_signature_v2(pl.proof_graph, item["goal_specs"]) for pl in res.plans] == ref_methods


def test_cpseq_zero_cross_request_cache_leak() -> None:
    """Running twice under identical/opposite states cannot leak per-request target cache entries."""
    st_a = _sample_state(collinear_extra=False)
    st_b = _sample_state(collinear_extra=True)
    assert P._ENGINE_RESET["enable_fast_target_resolution"] is False
    assert P._ENGINE_RESET["enable_fast_strategy_heuristic"] is False

    goals_a = (GoalSpec(goal_kind="angle_line_plane", operands={"line": ["S", "B"], "plane": ["A", "B", "C"]}),)
    ctx_a = compile_strategy_goal_context(goals_a)
    ctx_b = compile_strategy_goal_context(goals_a)
    assert ctx_a is not ctx_b
    assert compute_strategy_aware_heuristic_fast(st_a, goals_a, ctx_a) == compute_strategy_aware_heuristic(st_a, goals_a)
    assert compute_strategy_aware_heuristic_fast(st_b, goals_a, ctx_b) == compute_strategy_aware_heuristic(st_b, goals_a)
