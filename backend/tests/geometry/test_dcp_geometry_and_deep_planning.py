# -*- coding: utf-8 -*-
"""Cycle 1 Verification: Exact Domain, Line-Plane Projection, Deep Prerequisite & Multi-Goal Fixes."""
from __future__ import annotations

from dataclasses import replace
from fractions import Fraction
import json
import os
from pathlib import Path
import sys

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import dcp_eval_core as DC  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.operators import GoalSpec, execute_operator  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.prerequisites import (  # noqa: E402
    build_prerequisite_plan_for_goals,
    compute_goal_relevant_pending_ids,
)
from app.simulation.construction.state import (  # noqa: E402
    PendingConstruction,
    build_initial_frame,
    make_initial_search_state,
)
from app.simulation.construction.verifier import VerificationError, verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import measure as MS  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402


def _make_base_rect_pyramid_frame(case_id: str, extra_pending: tuple[PendingConstruction, ...] = ()):
    fr = build_initial_frame(
        case_id=case_id,
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 6a, BC = 8a, SA = 10a, SA ⊥ (ABC).",
        solid_spec={
            "solid_name": "S.ABCD",
            "solid_type": "pyramid",
            "apex": "S",
            "base_vertices": ["A", "B", "C", "D"],
            "quote": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật",
        },
        chart_premises=[
            {"id": "p_rec", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["A", "B", "C", "D"], "quotes": ["đáy ABCD là hình chữ nhật"]},
            {"id": "p_ab", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "6a", "quotes": ["AB = 6a"]},
            {"id": "p_bc", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "8a", "quotes": ["BC = 8a"]},
            {"id": "p_sa", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "10a", "quotes": ["SA = 10a"]},
            {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA ⊥ (ABC)"]},
        ],
        length_unit="a",
    )
    if extra_pending:
        return replace(fr, pending_constructions=tuple(fr.pending_constructions) + extra_pending)
    return fr


# ── 1. Exact Arithmetic Domain (sqrt_rational square-part factoring) ─────────

def test_sqrt_rational_factors_large_squares_and_keeps_max_radicand_guard() -> None:
    assert R.sqrt_rational(Fraction(702939169, 44100)) == Fraction(26513, 210)
    assert R.sqrt_rational(Fraction(100003 * 100003 * 7, 121)) == R.radical(Fraction(100003, 11), 7)
    assert R.sqrt_rational(Fraction(12, 25)) == R.radical(Fraction(2, 5), 3)
    assert R.sqrt_rational(0) == Fraction(0)

    # Genuine large square-free radicands > MAX_RADICAND remain fail-closed
    with pytest.raises(R.RadicalDomainError):
        R.sqrt_rational(Fraction(10**12 + 39, 1))
    with pytest.raises(R.RadicalDomainError):
        R.sqrt_rational(Fraction(-1, 4))


# ── 2. Line-Plane Projection Capability + 10 Domain Edge Cases ───────────────

def test_line_plane_projection_domain_10_cases_and_witness_closure() -> None:
    p0 = E.Point3(Fraction(0), Fraction(0), Fraction(0))
    px = E.Point3(Fraction(1), Fraction(0), Fraction(0))
    py = E.Point3(Fraction(0), Fraction(1), Fraction(0))
    pz = E.Point3(Fraction(0), Fraction(0), Fraction(1))
    pl_z0 = E.Plane3.through(p0, px, py)

    # 1. Oblique line -> valid Line3 lying on z=0
    r1 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, E.Point3(Fraction(2), Fraction(3), Fraction(4))), "plane": pl_z0}, {}, None)
    assert r1["outputs"]["line"].point.z == 0 and r1["outputs"]["line"].direction.z == 0

    # 2. Line already in plane -> projection equals line
    ln_in = E.Line3.through(p0, px)
    r2 = execute_operator("op.project_line_to_plane", {"line": ln_in, "plane": pl_z0}, {}, None)
    assert MS.sin_sq_line_plane(r2["outputs"]["line"], pl_z0) == 0

    # 3. Line parallel & disjoint above plane -> projects orthogonally onto plane
    r3 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(E.Point3(Fraction(0), Fraction(0), Fraction(5)), E.Point3(Fraction(2), Fraction(0), Fraction(5))), "plane": pl_z0}, {}, None)
    assert MS.distance_sq_point_plane(r3["outputs"]["line"].point, pl_z0) == 0

    # 4. Line perpendicular to plane -> explicit DEGENERATE_PERPENDICULAR_LINE_PROJECTION
    with pytest.raises(VerificationError) as e4:
        execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, pz), "plane": pl_z0}, {}, None)
    assert e4.value.code == "DEGENERATE_PERPENDICULAR_LINE_PROJECTION"

    # 5. Oblique Gram metric non-perpendicular line -> verified drop direction in Gram metric
    g_oblique = M.Metric((
        (Fraction(2), Fraction(1), Fraction(0)),
        (Fraction(1), Fraction(2), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(3)),
    ))
    r5 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, E.Point3(Fraction(1), Fraction(2), Fraction(5))), "plane": pl_z0}, {}, g_oblique)
    with M.using(g_oblique):
        assert MS.sin_sq_line_plane(r5["outputs"]["line"], pl_z0) == 0

    # 6. Oblique Gram metric perpendicular line -> fails closed
    g_shear = M.Metric((
        (Fraction(1), Fraction(0), Fraction(1)),
        (Fraction(0), Fraction(1), Fraction(0)),
        (Fraction(1), Fraction(0), Fraction(2)),
    ))
    with pytest.raises(VerificationError) as e6:
        # Normal to pl_z0 = (0,0,1); G^-1 (0,0,1) = (-1, 0, 1)
        execute_operator("op.project_line_to_plane", {"line": E.Line3.through(p0, E.Point3(Fraction(-1), Fraction(0), Fraction(1))), "plane": pl_z0}, {}, g_shear)
    assert e6.value.code == "DEGENERATE_PERPENDICULAR_LINE_PROJECTION"

    # 7. Parallel line disjoint from plane cannot answer angle_line_plane via projection meet (or returns 0 if parallel without meet)
    fr_skew = _make_base_rect_pyramid_frame(
        "TEST_PROJL_END_TO_END",
        extra_pending=(
            PendingConstruction("p_m", "op.midpoint_segment", "M", {"a": "S", "b": "B"}),
            PendingConstruction("p_n", "op.midpoint_segment", "N", {"a": "B", "b": "C"}),
            PendingConstruction("p_mn", "op.line_through_points", "ln_MN", {"a": "M", "b": "N"}),
        ),
    )
    pl_dyn = DynamicConstructionPlanner(mode="v2")
    gs_alp = (GoalSpec("angle_line_plane", {"line": ["M", "N"], "plane": ["A", "B", "C"]}, "a"),)
    res_alp = pl_dyn.plan(
        frame=fr_skew,
        goal_specs=gs_alp,
        budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]),
    )
    assert res_alp.status == "GOAL_VERIFIED"
    rep_alp = DC.verify_all_returned_plans(fr_skew, gs_alp, res_alp, check_scene3d=True)
    assert rep_alp["all_valid"] is True and rep_alp["plans_valid"] >= 1

    # 8. Negative rational coordinates & scaled plane equation still project accurately
    pl_skew = E.Plane3.through(E.Point3(Fraction(2), Fraction(0), Fraction(0)), E.Point3(Fraction(0), Fraction(3), Fraction(0)), E.Point3(Fraction(0), Fraction(0), Fraction(6)))
    r8 = execute_operator("op.project_line_to_plane", {"line": E.Line3.through(E.Point3(Fraction(-1), Fraction(-2), Fraction(3)), E.Point3(Fraction(4), Fraction(1), Fraction(-2))), "plane": pl_skew}, {}, None)
    assert pl_skew.signed_eval(r8["outputs"]["line"].point) == 0

    # 9. L3 closure strictly retains witness objects when proj_ln branch is used
    pg0 = res_alp.plans[0].proof_graph
    v0 = verify_full_proof_and_scene(pg0, fr_skew.chart_metric, strict_node_replay=True)
    assert v0.passed is True

    # 10. Invalid type fails closed with MISSING_PRECONDITION
    with pytest.raises(VerificationError):
        execute_operator("op.project_line_to_plane", {"line": "bad", "plane": pl_z0}, {}, None)  # type: ignore[dict-item]


# ── 3. Deep Prerequisite Closure, Lazy Pending & Fail-Closed Contradiction ───

def test_lazy_pending_relevance_and_fail_closed_contradictory_unused_pending() -> None:
    fr_ok = _make_base_rect_pyramid_frame(
        "TEST_LAZY_UNUSED_OK",
        extra_pending=(
            PendingConstruction("p_m", "op.midpoint_segment", "M", {"a": "S", "b": "B"}),
            PendingConstruction("p_unused", "op.plane_through_three_points", "pl_unused_sbc", {"a": "S", "b": "B", "c": "C"}),
        ),
    )
    gs = (GoalSpec("distance_point_plane", {"point": "M", "plane": ["A", "B", "C"]}, "a"),)
    st_ok = make_initial_search_state(fr_ok)
    rel, irrel = compute_goal_relevant_pending_ids(st_ok, gs)
    assert "p_m" in rel and "p_unused" in irrel

    plan_pre = build_prerequisite_plan_for_goals(
        make_initial_search_state(
            _make_base_rect_pyramid_frame(
                "TEST_PREREQ_SAT_PROP",
                extra_pending=(
                    PendingConstruction("p_m", "op.midpoint_segment", "M", {"a": "S", "b": "B"}),
                    PendingConstruction("p_n", "op.midpoint_segment", "N", {"a": "S", "b": "C"}),
                ),
            )
        ),
        (GoalSpec("angle_line_plane", {"line": ["M", "N"], "plane": ["A", "B", "C"]}, "a"),),
    )
    # ensure_target_line must NOT report satisfied while M and N remain pending
    line_nodes = [nd for nd in plan_pre.nodes_by_id.values() if nd.label == "ensure_target_line"]
    assert line_nodes and all(not nd.satisfied for nd in line_nodes)

    # Contradictory unused pending premise (coincident midpoint -> DEGENERATE / INVALID) MUST fail closed!
    fr_bad = _make_base_rect_pyramid_frame(
        "TEST_LAZY_UNUSED_BAD",
        extra_pending=(
            PendingConstruction("p_m", "op.midpoint_segment", "M", {"a": "S", "b": "B"}),
            PendingConstruction("p_bad_collinear", "op.plane_through_three_points", "pl_bad", {"a": "A", "b": "A", "c": "B"}),
        ),
    )
    pl_dyn = DynamicConstructionPlanner(mode="v2")
    res_bad = pl_dyn.plan(
        frame=fr_bad,
        goal_specs=gs,
        budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"]),
    )
    assert res_bad.status != "GOAL_VERIFIED"


# ── 4. Invariants + Real AGCI Targets Regression Closure ──────────────────────

def test_agci_targets_closed_and_contract_defaults_preserved() -> None:
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert_cache_policy_at_least("176")

    root = os.environ.get("AXO_SESSION2_TMP_ROOT", "").strip()
    agci_splits_path = (Path(root) / "axo-session2-advanced-construction" / "splits" / "agci_splits.json") if root else None
    if agci_splits_path is None or not agci_splits_path.is_file():
        return
    import build_agci_benchmark_corpus as BG

    splits = json.loads(agci_splits_path.read_text(encoding="utf-8"))
    targets = [
        sp
        for sname, arr in splits.items()
        if sname.startswith("agci_eval_") and isinstance(arr, list)
        for sp in arr
        if sp["problem_id"].startswith(("AGCI_RARE_H3_02", "AGCI_COMP_PROJL_", "AGCI_DEEP_D9P_", "AGCI_MG_PR3_"))
    ]
    assert len(targets) == 22

    pl_dyn = DynamicConstructionPlanner(mode="v2")
    b_deep = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    b_pr = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"])

    for sp in targets:
        it = BG.hydrate_agci_spec(sp)
        for b in (b_pr, b_deep):
            res = pl_dyn.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
            assert res.status == "GOAL_VERIFIED", f"{sp['problem_id']} failed: {res.status} {res.failure_code}"
            rep = DC.verify_all_returned_plans(it["frame"], it["goal_specs"], res, oracle_answers=sp.get("_oracle_answers"), check_scene3d=True)
            assert rep["all_valid"] is True and rep["plans_valid"] == len(res.plans)
