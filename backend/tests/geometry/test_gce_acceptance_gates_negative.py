# -*- coding: utf-8 -*-
"""Step 2 Negative Unit Tests proving every mandatory Tier 1, Tier 2, and Provenance/Honesty gate FAILS on violation."""
from __future__ import annotations

import copy
from pathlib import Path
import sys
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from gce_acceptance_gates import evaluate_gce_acceptance_gates  # noqa: E402


def _clean_passing_inputs() -> dict[str, Any]:
    return {
        "lock_doc": {
            "locked_before_blind_evaluation": True,
            "locked_corpus": {
                "corpus_sha256": "abc123sha",
                "zero_overlap_guarantees": {"overlap_9_axes": {"case_id": 0, "exact_geom_sig": 0, "typed_fact_sig": 0}},
            },
            "acceptance_gates": {
                "tier1_mathematical_correctness": {
                    "max_wrong_served": 0,
                    "max_invalid_witnesses": 0,
                    "max_false_acceptances": 0,
                    "max_unexplained_false_refusals": 0,
                    "min_all_plan_uncached_l0_l4_replay_rate": 1.0,
                    "max_c1_c5_public_leak_acceptances": 0,
                    "require_cache_version": "166",
                    "require_v2_contract_hash": "be5d09cbf387319c",
                    "max_unexplained_full_dev_failures": 0,
                },
                "tier2_simulation_learning_support": {
                    "max_student_facing_answer_leak_count": 0,
                    "max_scalar_only_fake_aux_count": 0,
                    "require_output_policy_regression_pass": True,
                    "require_meaningful_method_preservation": True,
                    "require_step_continuity_valid": True,
                },
                "provenance_and_honesty_gates": {
                    "max_corpus_overlap_count": 0,
                    "max_runtime_ci95_upper_for_qualified": 1.05,
                },
            },
        },
        "blind_eval_summary": {
            "evaluated_corpus_sha256": "abc123sha",
            "plans_returned_total": 180,
            "plans_replayed_total": 180,
            "plans_valid_total": 180,
            "plans_failed_total": 0,
            "wrong_served_count": 0,
            "invalid_witness_count": 0,
            "false_acceptance_count": 0,
            "unexplained_false_refusal_count": 0,
            "c1_c5_public_leak_acceptances": 0,
            "cohort_b_solved": 30,
            "cohort_b_min_required": 29,
            "combined_arm_positive_solved": 98,
            "baseline_m0_positive_solved": 98,
            "combined_arm_negative_refused": 24,
            "negative_total": 24,
            "student_facing_answer_leak_count": 0,
            "scalar_only_fake_aux_count": 0,
            "distinct_v2_method_losses": 0,
            "plans_lost_count": 0,
            "step_continuity_violations": 0,
            "scene3d_missing_count": 0,
            "stripped_bundle_invalid_count": 0,
        },
        "regression_summary": {
            "unexpected_failures": 0,
            "errors": 0,
            "historical_freeze_all_11_passed": True,
            "output_policy_regression_passed": True,
            "output_policy_regression_failed": 0,
        },
        "runtime_summary": {
            "host_cpu_qualified": True,
            "max_candidate_ci95_high": 1.2144,
            "linux_4c4g_measured": False,
            "target_linux_profile_status": "TARGET_LINUX_PROFILE_NOT_MEASURED",
        },
        "transfer_summary": {
            "meaningful_decision_opportunities": 24,
            "learned_guidance_harmful_failures": 0,
            "cases_with_policy_invoked": 18,
        },
        "method_search_summary": {
            "distinct_v2_method_losses": 0,
            "plans_lost_count": 0,
        },
        "provenance_status": {
            "cache_version": "166",
            "v2_contract_hash": "be5d09cbf387319c",
            "cache_lock_verified": True,
            "source_gate_weakened": False,
            "exact_kernel_bypassed": False,
            "locked_before_eval_git_verified": True,
            "post_hoc_tuning_detected": False,
            "ss1_provenance_verified": True,
            "evaluation_protected_used_for_training": 0,
            "h1_independently_measured": False,
        },
        "claims": {
            "claimed_new_domain_learned_transfer": True,
            "claimed_standalone_runtime_qualified": False,
            "independent_h1_validation": "NOT_MEASURED",
        },
    }


def test_clean_baseline_passes_all_gates() -> None:
    res = evaluate_gce_acceptance_gates(**_clean_passing_inputs())
    assert res["overall_passed"] is True, res["failed_gates"]
    assert res["tier1_mathematical_correctness_passed"] is True
    assert res["tier2_simulation_and_learning_support_passed"] is True
    assert res["provenance_and_honesty_passed"] is True


@pytest.mark.parametrize(
    "section,key,bad_val,expected_failed_gate",
    [
        ("blind_eval_summary", "wrong_served_count", 1, "m1_zero_wrong_served"),
        ("blind_eval_summary", "invalid_witness_count", 1, "m1_zero_invalid_witnesses"),
        ("blind_eval_summary", "false_acceptance_count", 1, "m1_zero_false_acceptances"),
        ("blind_eval_summary", "unexplained_false_refusal_count", 1, "m1_zero_unexplained_false_refusals"),
        ("blind_eval_summary", "plans_valid_total", 179, "m1_m6_all_plan_uncached_l0_l4_replay_100pct"),
        ("blind_eval_summary", "c1_c5_public_leak_acceptances", 1, "m1_no_source_gate_weakening_or_kernel_bypass"),
        ("provenance_status", "source_gate_weakened", True, "m1_no_source_gate_weakening_or_kernel_bypass"),
        ("provenance_status", "cache_version", "167", "m1_ownership_contract_and_cache_version_intact"),
        ("provenance_status", "v2_contract_hash", "tampered_hash", "m1_ownership_contract_and_cache_version_intact"),
        ("regression_summary", "unexpected_failures", 1, "m7_full_dev_geometry_sweep_zero_unexplained_failures"),
        ("regression_summary", "historical_freeze_all_11_passed", False, "m7_full_dev_geometry_sweep_zero_unexplained_failures"),
        ("blind_eval_summary", "student_facing_answer_leak_count", 1, "t2_zero_student_facing_answer_leakage"),
        ("blind_eval_summary", "scalar_only_fake_aux_count", 1, "t2_scalar_only_zero_fake_aux"),
        ("regression_summary", "output_policy_regression_passed", False, "t2_output_policy_regression_pass"),
        ("method_search_summary", "distinct_v2_method_losses", 1, "t2_meaningful_method_preservation"),
        ("blind_eval_summary", "step_continuity_violations", 1, "t2_simulation_step_continuity_and_stripped_bundle"),
        ("provenance_status", "locked_before_eval_git_verified", False, "l5_locked_before_eval_and_sha_verified"),
        ("blind_eval_summary", "evaluated_corpus_sha256", "different_sha", "l5_locked_before_eval_and_sha_verified"),
        ("provenance_status", "post_hoc_tuning_detected", True, "l5_no_post_hoc_tuning"),
        ("provenance_status", "evaluation_protected_used_for_training", 1, "m3_ss1_provenance_and_protected_split_honored"),
        ("transfer_summary", "meaningful_decision_opportunities", 0, "m5_honest_learned_transfer_attribution"),
        ("claims", "claimed_standalone_runtime_qualified", True, "m8_honest_runtime_and_linux_reporting"),
        ("claims", "independent_h1_validation", "MEASURED_PASS", "honest_h1_not_claimed_unless_measured"),
    ],
)
def test_every_mandatory_gate_fails_closed_when_violated(
    section: str,
    key: str,
    bad_val: Any,
    expected_failed_gate: str,
) -> None:
    payload = copy.deepcopy(_clean_passing_inputs())
    payload[section][key] = bad_val
    res = evaluate_gce_acceptance_gates(**payload)
    assert res["overall_passed"] is False
    assert expected_failed_gate in res["failed_gates"], f"Expected {expected_failed_gate} in {res['failed_gates']}"


def test_zero_overlap_violation_fails_gate() -> None:
    payload = copy.deepcopy(_clean_passing_inputs())
    payload["lock_doc"]["locked_corpus"]["zero_overlap_guarantees"]["overlap_9_axes"]["exact_geom_sig"] = 1
    res = evaluate_gce_acceptance_gates(**payload)
    assert res["overall_passed"] is False
    assert "l5_m3_zero_corpus_overlap" in res["failed_gates"]
