# -*- coding: utf-8 -*-
"""CIRC Cycle 1 — EXPOSURE-SBRC-1 remediation: exact line-relation domain validation for `distance_skew_lines`.

`distance_skew_lines` is the planner lowering of the general TypedFactNext "distance between two lines" ask.
Before CIRC, goal evaluation called `measure.distance_sq_skew_lines` unconditionally and an uncaught
`GeometryError(MEASURE_UNDEFINED)` escaped the planner for any non-skew pair (SBRC Fresh-38 SB_F6_SKEW_2).
These tests pin the remediated contract on both M0 and the frozen Rel98 guide:

* true skew            -> unchanged common-perpendicular / parallel-plane methods;
* distinct parallel    -> verified plan via a perpendicular dropped from a point of one line onto the other;
* intersecting         -> fail-closed `DEGENERATE_NON_SKEW_LINES` (no plan, no exception);
* coincident           -> fail-closed `DEGENERATE_CONTAINED_INFINITE_INTERSECTION`;
* zero-length operand  -> fail-closed `DEGENERATE_COINCIDENT_POINTS`;
* missing operand      -> `MISSING_PRECONDITION`;
* goal evaluation never raises for any line pair.
"""
from __future__ import annotations

from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
SCRIPTS = BACKEND / "scripts"
for _p in (str(BACKEND), str(SCRIPTS)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
from app.simulation.construction import operators as OP, policy as P  # noqa: E402
from app.simulation.construction.objects import canonical_line_key, canonical_point_key  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

SELECTED_ENGINE = "optimized-s2-deep-prereq-certified-stage-b-progress"
SELECTED_PROFILE = "unified_rel98_consolidated"


def _goal(l1: list[str], l2: list[str]) -> dict:
    return {"goal_kind": "distance_skew_lines", "operands": {"line1": l1, "line2": l2}, "length_unit": "a"}


def _hydrate(pid: str, lx: int, ly: int, h: int, goals: list[dict], *, sx: int = 0, sy: int = 0, pending: list | None = None) -> dict:
    kw = {"pending": pending} if pending else {}
    return BG.hydrate_agci_spec(BG._rect_prism(pid, "circ", lx, ly, h, sx, sy, goals, "circ", **kw))


def _guide(profile: str):
    prof = dict(P.MODEL2_POLICY_PROFILES[profile])
    pol = P._load_pinned_policy(str(BACKEND / prof["default_path"]), prof["default_sha256"])
    keys = (
        "beta", "first_plan_only", "goal_scoped_first_plan_only", "rekey_frontier_on_stop", "post_first_plan_max_calls",
        "stall_expansions", "warmup_m0_expansions", "share_operator_results", "fast_linear_scoring", "skip_single_candidate",
        "local_offset_only", "calibrated_adaptive_gate", "min_candidates", "m0_ambiguity_margin",
        "enforce_trained_domain_guard", "mixed_domain_mode",
    )
    return P.PolicyGuide(policy=pol, **{k: prof[k] for k in keys})


def _plan(item: dict, *, engine: str, profile: str | None):
    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES[engine])
    g = _guide(profile) if profile else None
    return P.plan_with_policy_fallback(DynamicConstructionPlanner(mode="v2"), policy_guide=g, share_deadline=True, frame=item["frame"], goal_specs=item["goal_specs"], budget=bd)


ARMS = [
    pytest.param("optimized", None, id="product-m0"),
    pytest.param("optimized", "v5_shipped", id="product-v5-shipped"),
    pytest.param(SELECTED_ENGINE, None, id="selected-m0"),
    pytest.param(SELECTED_ENGINE, SELECTED_PROFILE, id="selected-rel98"),
]


@pytest.mark.parametrize("engine,profile", ARMS)
def test_original_sb_f6_skew_2_parallel_pair_is_verified_without_exception(engine: str, profile: str | None) -> None:
    item = _hydrate("CIRC_T_SB_F6_SKEW_2_SHAPE", 33, 33, 47, [_goal(["P", "Q'"], ["S", "R'"])])
    res = _plan(item, engine=engine, profile=profile)
    assert res.status == "GOAL_VERIFIED" and res.plans
    assert {pl.answer for pl in res.plans} == {"33a"}
    for pl in res.plans:
        goal = next(n for n in pl.proof_graph.nodes if n.node_type == "GOAL")
        assert goal.verification_evidence.get("line_relation") == "parallel_distinct"
        ops_used = {n.producing_operation_id for n in pl.proof_graph.nodes if n.node_type == "CONSTRUCTION"}
        assert "op.project_point_to_line" in ops_used
        assert "op.common_perpendicular_skew_lines" not in ops_used
        assert "op.plane_through_line_parallel_line" not in ops_used
        sc = compile_proof_graph_to_scene3d(item["frame"], pl.proof_graph, pl.presentation_graph)
        rep = verify_full_proof_and_scene(pl.proof_graph, item["frame"].chart_metric, scene3d=sc, strict_node_replay=True)
        assert rep.passed, rep.failure_code
        assert validate_construction_continuity(sc) == []
        aux = [o for o in pl.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"]
        assert aux, "parallel transfer must show the dropped perpendicular as an auxiliary construction"
    bun = compile_multiplan_scene3d_bundle(item["frame"], res.plans)
    sb = project_student_facing_construction_bundle(bun)
    chk = validate_projected_student_bundle(sb, target_answers=["33a", "33"], given_texts=[])
    assert chk["valid"], chk


@pytest.mark.parametrize("engine,profile", ARMS)
def test_true_skew_pair_keeps_skew_methods(engine: str, profile: str | None) -> None:
    item = _hydrate("CIRC_T_SKEW", 33, 33, 47, [_goal(["P", "Q"], ["S", "S'"])])
    res = _plan(item, engine=engine, profile=profile)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2
    assert {pl.answer for pl in res.plans} == {"33a"}
    for pl in res.plans:
        goal = next(n for n in pl.proof_graph.nodes if n.node_type == "GOAL")
        assert "line_relation" not in goal.verification_evidence


@pytest.mark.parametrize(
    "pid,l1,l2,sx,sy,dims,expected",
    [
        ("CIRC_T_PAR_EDGES", ["P", "Q"], ["S'", "R'"], 0, 0, (12, 5, 9), "a√106"),
        ("CIRC_T_PAR_OBLIQUE_LATERAL", ["P", "P'"], ["R", "R'"], 2, 1, (6, 4, 5), "2a√2445/15"),
    ],
)
def test_distinct_parallel_pairs_exact_distance(pid: str, l1: list[str], l2: list[str], sx: int, sy: int, dims: tuple[int, int, int], expected: str) -> None:
    item = _hydrate(pid, *dims, [_goal(l1, l2)], sx=sx, sy=sy)
    for engine, profile in ((SELECTED_ENGINE, None), (SELECTED_ENGINE, SELECTED_PROFILE)):
        res = _plan(item, engine=engine, profile=profile)
        assert res.status == "GOAL_VERIFIED" and res.plans
        assert {pl.answer for pl in res.plans} == {expected}


@pytest.mark.parametrize("engine,profile", ARMS)
@pytest.mark.parametrize(
    "pid,l1,l2,code",
    [
        ("CIRC_T_INTERSECT_VERTEX", ["P", "Q"], ["P", "R"], "DEGENERATE_NON_SKEW_LINES"),
        ("CIRC_T_INTERSECT_DIAGONALS", ["P", "R"], ["Q", "S"], "DEGENERATE_NON_SKEW_LINES"),
        ("CIRC_T_COINCIDENT", ["P", "Q"], ["Q", "P"], "DEGENERATE_CONTAINED_INFINITE_INTERSECTION"),
        ("CIRC_T_ZERO_OPERAND", ["P", "P"], ["Q", "R"], "DEGENERATE_COINCIDENT_POINTS"),
    ],
)
def test_non_distance_line_pairs_fail_closed(engine: str, profile: str | None, pid: str, l1: list[str], l2: list[str], code: str) -> None:
    item = _hydrate(pid, 6, 4, 5, [_goal(l1, l2)])
    res = _plan(item, engine=engine, profile=profile)
    assert res.status == "DEGENERATE_CONSTRUCTION"
    assert res.failure_code == code
    assert not res.plans


def test_missing_operand_and_multigoal_with_one_invalid_goal() -> None:
    miss = _hydrate("CIRC_T_MISSING", 6, 4, 5, [_goal(["P", "X"], ["Q", "R"])])
    res = _plan(miss, engine=SELECTED_ENGINE, profile=SELECTED_PROFILE)
    assert res.status == "MISSING_PRECONDITION" and not res.plans
    multi = _hydrate(
        "CIRC_T_MULTI_INVALID", 6, 4, 5,
        [{"goal_kind": "segment_length", "operands": {"a": "P", "b": "R'"}, "length_unit": "a"}, _goal(["P", "Q"], ["P", "R"])],
    )
    res2 = _plan(multi, engine=SELECTED_ENGINE, profile=SELECTED_PROFILE)
    assert res2.failure_code == "DEGENERATE_NON_SKEW_LINES" and not res2.plans


def test_pending_derived_lines_parallel_and_intersecting() -> None:
    pend = [
        BG._pend("p_m", "op.midpoint_segment", "M", {"a": "P", "b": "Q"}),
        BG._pend("p_n", "op.midpoint_segment", "N", {"a": "S", "b": "R"}),
    ]
    par = _hydrate("CIRC_T_PEND_PAR", 8, 6, 5, [_goal(["M", "N"], ["P", "S"])], pending=pend)
    r1 = _plan(par, engine=SELECTED_ENGINE, profile=SELECTED_PROFILE)
    assert r1.status == "GOAL_VERIFIED" and {pl.answer for pl in r1.plans} == {"4a"}
    inter = _hydrate("CIRC_T_PEND_INTER", 8, 6, 5, [_goal(["M", "N"], ["Q", "S"])], pending=pend)
    r2 = _plan(inter, engine=SELECTED_ENGINE, profile=SELECTED_PROFILE)
    assert r2.failure_code == "DEGENERATE_NON_SKEW_LINES" and not r2.plans


def test_goal_evaluation_never_raises_for_any_line_relation() -> None:
    pts = {
        "A": E.Point3.of(0, 0, 0), "B": E.Point3.of(1, 0, 0), "C": E.Point3.of(0, 1, 0),
        "D": E.Point3.of(1, 1, 0), "F": E.Point3.of(0, 0, 1), "G": E.Point3.of(2, 0, 0),
    }
    cases = {
        "intersecting": (["A", "B"], ["A", "C"]),
        "coincident": (["A", "B"], ["A", "G"]),
        "parallel_no_witness": (["A", "B"], ["C", "D"]),
        "skew_no_witness": (["A", "B"], ["C", "F"]),
    }
    for label, (l1, l2) in cases.items():
        gs = OP.GoalSpec("distance_skew_lines", {"line1": l1, "line2": l2}, "a")
        ev = OP.evaluate_goal_if_witnessed(
            gs, points_by_id=pts, lines_by_id={}, planes_by_id={}, segments_by_id={}, sections_by_id={}, solids_by_id={},
            relations=frozenset(), key_to_ids={}, chart_metric=None,
        )
        assert ev is None, label
    # Parallel pair WITH a valid perpendicular witness is verified; a forged witness of the wrong length is rejected.
    l_ab = E.Line3.through(pts["A"], pts["B"])
    l_cd = E.Line3.through(pts["C"], pts["D"])
    k_ab, k_cd = canonical_line_key(l_ab), canonical_line_key(l_cd)
    good = frozenset({("perp_point_line_witness", (canonical_point_key(pts["A"]), k_cd, canonical_point_key(pts["C"])))})
    key_to_ids = {canonical_point_key(v): (k,) for k, v in pts.items()}
    gs = OP.GoalSpec("distance_skew_lines", {"line1": ["A", "B"], "line2": ["C", "D"]}, "a")
    common = dict(lines_by_id={}, planes_by_id={}, segments_by_id={}, sections_by_id={}, solids_by_id={}, key_to_ids=key_to_ids, chart_metric=None)
    ev = OP.evaluate_goal_if_witnessed(gs, points_by_id=pts, relations=good, **common)
    assert ev is not None and ev["answer"] == "a" and ev["line_relation"] == "parallel_distinct"
    forged = frozenset({("perp_point_line_witness", (canonical_point_key(pts["A"]), k_cd, canonical_point_key(pts["D"])))})
    assert OP.evaluate_goal_if_witnessed(gs, points_by_id=pts, relations=forged, **common) is None
    assert k_ab != k_cd
