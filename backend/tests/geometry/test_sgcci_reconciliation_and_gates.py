# -*- coding: utf-8 -*-
"""SGCCI Cycle 0 Unit & Negative Gate Tests: Resource Instrumentation, Reconciliation & Phase L9 Gates."""
from __future__ import annotations

import json
from pathlib import Path
import sys

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import sgcci_eval_core as SC  # noqa: E402


def _base_gate_inputs():
    cand = {
        "positive_solved": 96,
        "plans_returned_total": 200,
        "plans_replayed_total": 200,
        "plans_valid_total": 200,
        "plans_failed_total": 0,
        "negative_refused": 24,
        "negative_total": 24,
        "false_served": [],
        "plans_lost_cases": [],
        "c_first_all_pos_attempt_mean_expanded": 7.5,
        "positive_attempt_mean_expanded": 12.0,
        "positive_attempt_wall_p95_ms": 120.0,
        "clustered_ci95_first_plan_ratio": {"ratio": 0.65, "ci95_low": 0.58, "ci95_high": 0.72, "n_clusters": 8},
        "clustered_ci95_total_ratio": {"ratio": 0.75, "ci95_low": 0.69, "ci95_high": 0.82, "n_clusters": 8},
        "diversity": {"cases_with_multiple_distinct_methods": 40},
        "guidance_participation": {"positive_cases": 96, "cases_with_policy_invoked": 60, "cases_invoking_m0_fallback": 0},
    }
    m0 = {
        **cand,
        "c_first_all_pos_attempt_mean_expanded": 12.0,
        "positive_attempt_mean_expanded": 16.0,
        "positive_attempt_wall_p95_ms": 140.0,
    }
    frozen = {**m0, "positive_attempt_mean_expanded": 13.5, "c_first_all_pos_attempt_mean_expanded": 8.0}
    fg = {"ctrl_1": {"positive_solved": 75, "min_positive_solved": 75, "negative_refused": 14, "min_negative_refused": 14, "false_served": [], "plans_failed_total": 0, "plans_lost_cases": []}}
    inv = {"f5_all_invariances_passed": True, "pre_execution_leak_count": 0}
    proto = {"min_objective_gain_vs_m0": 0.10, "max_latency_p95_ratio": 1.10}
    return cand, m0, frozen, fg, inv, proto


def test_memory_instrumentation_detects_real_allocation():
    chk = SC.verify_memory_instrumentation(alloc_mib=16)
    assert chk["passed"] is True
    assert chk["before"]["status"] == "OK"
    assert float(chk["before"]["working_set_mib"]) > 10.0
    assert float(chk["delta_working_set_mib"]) >= 8.0


def test_gate_rejects_post_hoc_and_forgetting_and_low_invocation_negative():
    cand, m0, frozen, fg, inv, proto = _base_gate_inputs()
    ok = SC.evaluate_sgcci_gates(
        candidate_id="test_ok",
        candidate_metrics=cand,
        baseline_m0=m0,
        strongest_frozen=frozen,
        forgetting_controls=fg,
        invariance_audit=inv,
        protocol_spec=proto,
        memory_measured=True,
    )
    assert ok["passed"] is True and ok["failed_checks"] == []

    # Post-hoc selection rejection
    bad_post = SC.evaluate_sgcci_gates(
        candidate_id="bad_post_hoc",
        candidate_metrics=cand,
        baseline_m0=m0,
        strongest_frozen=frozen,
        forgetting_controls=fg,
        invariance_audit=inv,
        protocol_spec=proto,
        post_hoc_selected=True,
    )
    assert bad_post["passed"] is False and "candidate_lock_before_eval" in bad_post["failed_checks"]

    # Missing memory measurement rejection
    bad_mem = SC.evaluate_sgcci_gates(
        candidate_id="bad_mem",
        candidate_metrics=cand,
        baseline_m0=m0,
        strongest_frozen=frozen,
        forgetting_controls=fg,
        invariance_audit=inv,
        protocol_spec=proto,
        memory_measured=False,
    )
    assert bad_mem["passed"] is False and "resource_and_memory_measured" in bad_mem["failed_checks"]

    # Idle-host runtime requirement when host is noisy
    bad_rt = SC.evaluate_sgcci_gates(
        candidate_id="bad_rt",
        candidate_metrics=cand,
        baseline_m0=m0,
        strongest_frozen=frozen,
        forgetting_controls=fg,
        invariance_audit=inv,
        protocol_spec=proto,
        host_cpu_qualified=False,
        require_official_runtime=True,
    )
    assert bad_rt["passed"] is False and "runtime_qualification" in bad_rt["failed_checks"]

    # Low meaningful invocation coverage (cannot pass by becoming M0 fallback everywhere)
    low_inv_cand = {**cand, "guidance_participation": {"positive_cases": 96, "cases_with_policy_invoked": 2}}
    bad_cov = SC.evaluate_sgcci_gates(
        candidate_id="bad_cov",
        candidate_metrics=low_inv_cand,
        baseline_m0=m0,
        strongest_frozen=frozen,
        forgetting_controls=fg,
        invariance_audit=inv,
        protocol_spec=proto,
    )
    assert bad_cov["passed"] is False and "meaningful_learning_coverage" in bad_cov["failed_checks"]


def test_holm_bonferroni_monotonic():
    adj = SC.holm_bonferroni_adjust({"a": 0.005, "b": 0.02, "c": 0.04})
    assert adj["a"] == 0.015
    assert adj["b"] == 0.04
    assert adj["c"] == 0.04


def test_amocl_reconciliation_and_receipt_present():
    run_dir = Path(__file__).resolve().parents[3] / "docs/evaluation/geometry/runs/structural-generalization-confidence-aware-construction-intelligence"
    rec = json.loads((run_dir / "AMOCL_EVIDENCE_RECONCILIATION.json").read_text(encoding="utf-8"))
    assert rec["a3_candidate_selection_integrity"]["verdict"] == "AMOCL_POST_HOC_SELECTION_IDENTIFIED"
    assert rec["historical_amocl_files_mutated"] is False
    assert rec["a6_diversity_and_count_reconciliation"]["missing_flag_cases_count"] == 23
