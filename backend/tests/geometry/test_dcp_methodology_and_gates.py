# -*- coding: utf-8 -*-
"""Cycle 0 Methodology, Replay, Locked Checkpoint, and Promotion Gate Enforcement Tests."""
from __future__ import annotations

import copy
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
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import ConstructionProofGraph  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import build_initial_frame  # noqa: E402


def _make_base_gate_inputs() -> tuple[dict, dict, dict, dict, dict, dict, dict]:
    cand = {
        "positive_total": 40,
        "positive_solved": 40,
        "negative_total": 10,
        "negative_refused": 10,
        "false_served": [],
        "plans_returned_total": 80,
        "plans_replayed_total": 80,
        "plans_valid_total": 80,
        "plans_failed_total": 0,
        "all_attempt_mean_expanded": 10.0,
        "all_attempt_wall_p95_ms": 40.0,
        "common_paired_ratio_expanded": 0.78,
        "plans_lost_cases": [],
    }
    base = {
        "positive_total": 40,
        "positive_solved": 40,
        "all_attempt_mean_expanded": 14.0,
        "all_attempt_wall_p95_ms": 45.0,
    }
    ms = {
        "positive_total": 40,
        "positive_solved": 40,
        "all_attempt_mean_expanded": 12.5,
        "all_attempt_wall_p95_ms": 44.0,
    }
    f93 = {
        "positive_total": 40,
        "positive_solved": 40,
        "all_attempt_mean_expanded": 11.8,
        "all_attempt_wall_p95_ms": 42.0,
    }
    forgetting = {
        "P75": {"positive_solved": 75, "min_positive_solved": 75, "negative_refused": 0, "false_served": [], "plans_failed_total": 0, "plans_lost_cases": []},
        "S2_48": {"positive_solved": 34, "min_positive_solved": 34, "negative_refused": 14, "min_negative_refused": 14, "false_served": [], "plans_failed_total": 0, "plans_lost_cases": []},
    }
    inv = {"f5_all_invariances_passed": True, "pre_execution_leak_count": 0}
    spec = {"min_expansion_reduction_vs_m0": 0.05, "max_latency_p95_ratio": 1.15}
    return cand, base, ms, f93, forgetting, inv, spec


def test_promotion_gate_enforces_every_mandatory_check() -> None:
    cand, base, ms, f93, forg, inv, spec = _make_base_gate_inputs()
    ok = DC.evaluate_promotion_gate(cand, base, ms, f93, forg, inv, spec)
    assert ok["promote"] is True and ok["failed_checks"] == []

    mutations = {
        "f5_invariance": lambda c, b, m, f, fg, iv, sp: iv.__setitem__("f5_all_invariances_passed", False),
        "zero_pre_execution_leakage": lambda c, b, m, f, fg, iv, sp: iv.__setitem__("pre_execution_leak_count", 1),
        "zero_wrong_served": lambda c, b, m, f, fg, iv, sp: c.__setitem__("false_served", ["NEG_01"]),
        "positive_coverage_non_inferior": lambda c, b, m, f, fg, iv, sp: c.__setitem__("positive_solved", 39),
        "negative_refusal_100pct": lambda c, b, m, f, fg, iv, sp: c.__setitem__("negative_refused", 9),
        "zero_per_case_plan_loss": lambda c, b, m, f, fg, iv, sp: c.__setitem__("plans_lost_cases", [{"case_id": "C01", "baseline_plans": 3, "candidate_plans": 2}]),
        "all_plan_replay_100pct": lambda c, b, m, f, fg, iv, sp: c.__setitem__("plans_failed_total", 1),
        "search_effort_reduction_met": lambda c, b, m, f, fg, iv, sp: c.__setitem__("all_attempt_mean_expanded", 12.0),
        "runtime_non_inferiority": lambda c, b, m, f, fg, iv, sp: c.__setitem__("all_attempt_wall_p95_ms", 60.0),
        "zero_forgetting": lambda c, b, m, f, fg, iv, sp: fg["S2_48"].__setitem__("positive_solved", 33),
    }
    for check_name, mutator in mutations.items():
        c2, b2, m2, f2, fg2, iv2, sp2 = copy.deepcopy((cand, base, ms, f93, forg, inv, spec))
        mutator(c2, b2, m2, f2, fg2, iv2, sp2)
        res = DC.evaluate_promotion_gate(c2, b2, m2, f2, fg2, iv2, sp2)
        assert res["promote"] is False
        assert check_name in res["failed_checks"]


def test_unbiased_metrics_catch_solved_only_selection_bias() -> None:
    base_rows = [{"case_id": f"C{i}", "expected_positive": True, "solved_valid": True, "expanded_states": 14 if i < 8 else 44, "candidate_ops": 30, "wall_ms": 10.0, "plans_returned": 2, "plans_replayed": 2, "plans_valid": 2, "plans_failed": 0} for i in range(10)]
    cand_rows = [
        {"case_id": f"C{i}", "expected_positive": True, "solved_valid": (i < 8), "expanded_states": 12 if i < 8 else 250, "candidate_ops": 28 if i < 8 else 600, "wall_ms": 9.0 if i < 8 else 200.0, "plans_returned": 2 if i < 8 else 0, "plans_replayed": 2 if i < 8 else 0, "plans_valid": 2 if i < 8 else 0, "plans_failed": 0, "failure_code": None if i < 8 else "SEARCH_RESOURCE_LIMIT"}
        for i in range(10)
    ]
    bm = DC.compute_unbiased_arm_metrics(base_rows)
    cm = DC.compute_unbiased_arm_metrics(cand_rows, baseline_rows=base_rows)
    assert cm["solved_only_mean_expanded_legacy_biased"] == 12.0 < bm["all_attempt_mean_expanded"]
    assert cm["all_attempt_mean_expanded"] == 59.6 > bm["all_attempt_mean_expanded"]
    assert cm["solved_lost_cases"] == ["C8", "C9"]
    assert len(cm["plans_lost_cases"]) == 2


def test_load_locked_policy_rejects_mismatched_manifest(tmp_path: Path) -> None:
    v5_path = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
    real_sha = DC.sha256_file(v5_path)
    art = json.loads(v5_path.read_text(encoding="utf-8"))
    entry = {
        "path": str(v5_path),
        "file_sha256": real_sha,
        "weights_sha256": art["weights_sha256"],
        "model_id": art["model_id"],
        "feature_schema": art["feature_schema"],
    }
    pol = DC.load_locked_policy(entry)
    assert pol.file_sha256 == real_sha

    bad_file = {**entry, "file_sha256": "0" * 64}
    with pytest.raises(P.PolicyLoadError):
        DC.load_locked_policy(bad_file)

    bad_weights = {**entry, "weights_sha256": "1" * 64}
    with pytest.raises(P.PolicyLoadError):
        DC.load_locked_policy(bad_weights)


def test_verify_all_returned_plans_catches_corrupt_plan2() -> None:
    fr = build_initial_frame(
        case_id="TEST_MULTIPLAN_REPLAY",
        problem_text="Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH, EF = 6a, FG = 8a, KE = 10a, KE ⊥ (EFG).",
        solid_spec={"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"], "quote": "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH"},
        chart_premises=[
            {"id": "p_sq", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["E", "F", "G", "H"], "quotes": ["đáy là hình chữ nhật EFGH"]},
            {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "F"], "value": "6a", "quotes": ["EF = 6a"]},
            {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["F", "G"], "value": "8a", "quotes": ["FG = 8a"]},
            {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["K", "E"], "value": "10a", "quotes": ["KE = 10a"]},
            {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["K", "E"], "points_b": ["E", "F", "G"], "quotes": ["KE ⊥ (EFG)"]},
        ],
        length_unit="a",
    )
    gs = (GoalSpec("distance_point_plane", {"point": "E", "plane": ["K", "F", "G"]}, "a"),)
    res = DynamicConstructionPlanner(mode="v2").plan(
        frame=fr,
        goal_specs=gs,
        budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=150, max_candidate_operators=400, max_wall_clock_ms=1000.0, **P.SEARCH_ENGINES["optimized"]),
    )
    assert len(res.plans) >= 2
    full_ok = DC.verify_all_returned_plans(fr, gs, res, check_scene3d=False)
    assert full_ok["all_valid"] is True and full_ok["plans_valid"] == len(res.plans)

    # Corrupt Plan 2 while leaving Plan 1 completely intact
    class _CorruptPlan:
        def __init__(self, pg):
            self.proof_graph = pg
            self.presentation_graph = None
            self.answers_exact = {}
            self.answer_exact = None

    class _FakeRes:
        def __init__(self, plans):
            self.plans = plans

    bad_pg2 = ConstructionProofGraph(
        graph_id="corrupt_p2",
        nodes=(),
        objects={},
        goal_node_ids=("missing_goal",),
        chart_metric=res.plans[1].proof_graph.chart_metric,
        length_unit="a",
    )
    bad_rep = DC.verify_all_returned_plans(fr, gs, _FakeRes((res.plans[0], _CorruptPlan(bad_pg2))), check_scene3d=False)
    assert bad_rep["all_valid"] is False
    assert bad_rep["plans_valid"] == 1 and bad_rep["plans_failed"] == 1


def test_oracle_exact_match_curved_and_tangent_formats() -> None:
    from fractions import Fraction
    from types import SimpleNamespace
    from app.simulation.geometry import metric as M

    assert DC.oracle_exact_match(
        "sphere_plane_tangent_point",
        "pt(26,37,125)",
        {"text": "pl_cut_p0", "xyz": ["26", "37", "125"], "dim": 0, "unit": ""},
    )
    assert not DC.oracle_exact_match(
        "sphere_plane_tangent_point",
        "pt(26,37,125)",
        {"text": "pl_cut_p0", "xyz": ["26", "37", "124"], "dim": 0, "unit": ""},
    )
    assert DC.oracle_exact_match(
        "construct_curved_section",
        "circle_r^2=13089924/10201",
        {
            "text": "curved_section:CIRCLE_PERP_AXIS",
            "kind": "curved_section3",
            "area": {"text": "13089924πa²/10201", "coef": "13089924π/10201", "dim": 2, "unit": "a"},
        },
    )

    class _CW:
        def __init__(self, kind, az, radius_sq):
            self.kind = kind
            self.anchor = M.Vec3(Fraction(0), Fraction(0), Fraction(0))
            self.apex_or_top = M.Vec3(Fraction(0), Fraction(0), Fraction(az))
            self.radius_sq = Fraction(radius_sq)

    fr_cyl = SimpleNamespace(curved_solids={"cs_0": _CW("cylinder", 71, 2809)}, chart_metric=None)
    gs_cyl = GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a")
    assert DC.oracle_exact_match(
        "curved_section_area",
        "cyl_rect_chord_sq=2025",
        {"text": "6390a²", "coef": "6390", "dim": 2, "unit": "a"},
        frame=fr_cyl,
        goal_spec=gs_cyl,
    )
    assert not DC.oracle_exact_match(
        "curved_section_area",
        "cyl_rect_chord_sq=2025",
        {"text": "6391a²", "coef": "6391", "dim": 2, "unit": "a"},
        frame=fr_cyl,
        goal_spec=gs_cyl,
    )

    fr_cone = SimpleNamespace(curved_solids={"cs_0": _CW("cone", 83, 2809)}, chart_metric=None)
    assert DC.oracle_exact_match(
        "curved_section_area",
        "cone_tri_chord_sq=2809",
        {"text": "4399a²", "coef": "4399", "dim": 2, "unit": "a"},
        frame=fr_cone,
        goal_spec=gs_cyl,
    )
