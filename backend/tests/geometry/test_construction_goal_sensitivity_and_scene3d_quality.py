# -*- coding: utf-8 -*-
"""Phase G regression suite: Goal Sensitivity Pairs, frame vertex symbol reservation, and 11 Scene3D invariants."""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("ALLOW_LIVE_AI", "0")
os.environ.setdefault("GEMINI_API_KEY", "")

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d  # noqa: E402
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
from app.simulation.geometry_functions import construction_continuity  # noqa: E402
import build_prospective_75_construction_benchmark as B75  # noqa: E402
import evaluate_phase_g_goal_sensitivity_and_scene3d as PG  # noqa: E402


def test_unused_frame_vertex_h_is_never_reused_for_derived_foot() -> None:
    """Regression guard: vertex `H` from `K.EFGH` is outside goal closure `(J, KEG)` but remains a Scene3D vertex.

    Derived foot `H_J` must NEVER be display-named `H` (`OBJECT_IDENTITY_MUTATION`).
    """
    sb = B75._pyr_sq("K", ("E", "F", "G", "H"), 6, 9)
    fr = build_initial_frame(
        case_id="reg_h_guard",
        problem_text=sb["problem_text"],
        solid_spec=sb["solid_spec"],
        chart_premises=sb["chart_premises"],
        pending_constructions=[PendingConstruction("p_j", "op.triangle_centroid", "J", {"a": "K", "b": "F", "c": "G"})],
        length_unit="a",
    )
    gs = (GoalSpec("distance_point_plane", {"point": "J", "plane": ["K", "E", "G"]}, "a"),)
    res = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=3))
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
    sc = compile_proof_graph_to_scene3d(fr, res.best_plan.proof_graph, res.best_plan.presentation_graph)
    assert construction_continuity.validate_construction_continuity(sc) == []
    h_objs = [o for o in sc["objects"] if o["type"] == "point3" and o.get("notation") == "H"]
    assert len(h_objs) == 1 and h_objs[0]["id"] == "H"
    foot_objs = [o for o in sc["objects"] if o["type"] == "point3" and o["id"] == "H_J"]
    assert len(foot_objs) == 1 and foot_objs[0]["notation"] != "H"
    audited = PG.audit_11_scene3d_invariants(fr, res, case_id="reg_h_guard")
    assert audited["all_11_passed"], audited


def test_goal_sensitivity_pairs_and_11_scene3d_invariants() -> None:
    gs = PG.run_goal_sensitivity_pairs()
    assert gs["pair_a_same_solid_different_goals"]["passed"]
    assert gs["pair_b_same_goal_different_solid_configs"]["passed"]
    assert gs["pair_c_vertex_renaming_invariance_and_H_guard"]["passed"]
    assert gs["pair_d_dimension_scaling_invariance"]["passed"]
    assert gs["pair_e_direct_vs_auxiliary_contrast"]["passed"]
    for sc in gs["audited_scenes"]:
        assert sc["all_11_passed"], sc
