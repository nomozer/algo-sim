# -*- coding: utf-8 -*-
"""Cycle 0 tests: separated 5-metric denominators, 4-counter diversity, and non-bypassable M1-M8 promotion gates."""
from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ROOT / "backend/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import amocl_eval_core as AC


def test_separated_denominators_positive_vs_all_input() -> None:
    rows = [
        {"case_id": "p1", "stratum": "s", "group_key": "g1", "expected_positive": True, "status": "GOAL_VERIFIED", "solved_valid": True, "expanded_states": 10, "candidate_ops": 15, "first_plan_expanded": 4, "first_plan_elapsed_ms": 5.0, "post_first_plan_search_ms": 5.0, "wall_ms": 10.0, "complete_bundle_ms": 12.0, "plans_returned": 2, "plans_replayed": 2, "plans_valid": 2, "plans_failed": 0, "plan1_steps": 3, "plan1_aux": 1, "mean_plan_steps": 3.5, "mean_plan_aux": 1.5, "distinct_method_count": 2, "alternative_classifications": {"primary_verified_method": 1, "different_mathematical_method": 1}},
        {"case_id": "p2", "stratum": "s", "group_key": "g2", "expected_positive": True, "status": "NO_PLAN_FOUND_WITHIN_BUDGET", "solved_valid": False, "expanded_states": 50, "candidate_ops": 120, "first_plan_expanded": None, "wall_ms": 100.0, "plans_returned": 0, "plans_replayed": 0, "plans_valid": 0, "plans_failed": 0, "failure_code": "NO_PLAN_FOUND_WITHIN_BUDGET"},
        {"case_id": "n1", "stratum": "neg", "group_key": "g3", "expected_positive": False, "status": "DEGENERATE_CONSTRUCTION", "solved_valid": False, "expanded_states": 0, "candidate_ops": 0, "wall_ms": 1.0, "plans_returned": 0, "plans_replayed": 0, "plans_valid": 0, "plans_failed": 0},
    ]
    m = AC.compute_amocl_metrics(rows)
    assert m["positive_attempt_mean_expanded"] == 30.0
    assert abs(m["all_input_mean_expanded"] - 20.0) < 1e-9
    assert m["solved_only_mean_expanded_legacy_biased"] == 10.0
    assert m["failed_positive_attempt_cost"]["count"] == 1
    assert m["failed_positive_attempt_cost"]["mean_expanded"] == 50.0
    assert m["negative_refusal_cost"]["count"] == 1
    assert m["c_first_mean_expanded"] == 4.0
    assert m["c_first_all_pos_attempt_mean_expanded"] == 27.0
    assert m["c_continue_multiplan_cases"] == 1
    assert m["c_continue_mean_expanded"] == 6.0
    assert m["diversity"]["multiplan_cases"] == 1
    assert m["diversity"]["different_method_plans"] == 1
    assert m["diversity"]["cases_with_multiple_distinct_methods"] == 1


def test_every_mandatory_gate_check_blocks_promotion() -> None:
    good_m = {
        "positive_total": 40,
        "positive_solved": 40,
        "negative_total": 10,
        "negative_refused": 10,
        "false_served": [],
        "plans_returned_total": 60,
        "plans_replayed_total": 60,
        "plans_valid_total": 60,
        "plans_failed_total": 0,
        "plans_lost_cases": [],
        "positive_attempt_mean_expanded": 10.0,
        "c_first_all_pos_attempt_mean_expanded": 6.0,
        "positive_attempt_wall_p95_ms": 40.0,
    }
    base_m0 = {**good_m, "positive_attempt_mean_expanded": 15.0, "c_first_all_pos_attempt_mean_expanded": 10.0, "positive_attempt_wall_p95_ms": 50.0}
    frozen_m = {**good_m, "positive_attempt_mean_expanded": 12.0, "c_first_all_pos_attempt_mean_expanded": 8.0, "positive_attempt_wall_p95_ms": 45.0}
    forg = {"P75": {**good_m, "min_positive_solved": 40, "min_negative_refused": 0}}
    inv = {"f5_all_invariances_passed": True, "pre_execution_leak_count": 0}
    spec = {"min_objective_gain_vs_m0": 0.10, "max_full_search_regression_ratio": 1.05, "max_latency_p95_ratio": 1.10, "must_beat_or_match_strongest_frozen": True}

    ok = AC.evaluate_amocl_gates(good_m, base_m0, frozen_m, forg, inv, spec, objective="first_plan")
    assert ok["passed"] and ok["verdict"] == "FIRST_PLAN_SPECIALIZATION_VERIFIED"

    bad_cases = [
        ("f5_invariance", good_m, forg, {"f5_all_invariances_passed": False, "pre_execution_leak_count": 0}, True, True),
        ("zero_pre_execution_leakage", good_m, forg, {"f5_all_invariances_passed": True, "pre_execution_leak_count": 1}, True, True),
        ("artifact_identity_verified", good_m, forg, inv, False, True),
        ("domain_safety_verified", good_m, forg, inv, True, False),
        ("zero_wrong_served", {**good_m, "false_served": ["bad"]}, forg, inv, True, True),
        ("negative_refusal_100pct", {**good_m, "negative_refused": 9}, forg, inv, True, True),
        ("positive_coverage_non_inferior", {**good_m, "positive_solved": 39}, forg, inv, True, True),
        ("zero_unexplained_plan_loss", {**good_m, "plans_lost_cases": [{"case_id": "x"}]}, forg, inv, True, True),
        ("all_plan_replay_100pct", {**good_m, "plans_failed_total": 1, "plans_valid_total": 59}, forg, inv, True, True),
        ("objective_specific_gain_met", {**good_m, "c_first_all_pos_attempt_mean_expanded": 9.5}, forg, inv, True, True),
        ("runtime_non_inferiority", {**good_m, "positive_attempt_wall_p95_ms": 100.0}, forg, inv, True, True),
        ("zero_forgetting", good_m, {"P75": {**good_m, "positive_solved": 38, "min_positive_solved": 40}}, inv, True, True),
    ]
    for check_name, cm, fg, iv, aid, dsafe in bad_cases:
        res = AC.evaluate_amocl_gates(cm, base_m0, frozen_m, fg, iv, spec, objective="first_plan", artifact_identity_verified=aid, domain_safety_verified=dsafe)
        assert not res["passed"], f"Expected {check_name} to fail!"
        assert check_name in res["failed_checks"], (check_name, res["failed_checks"])
