# -*- coding: utf-8 -*-
"""SBRC — negative fault-injection tests for the executable acceptance gates (no hard-coded PASS).

A clean, fully passing evidence bundle is built first and must yield every positive verdict. Each test then injects
exactly one fault and proves the evaluator blocks the relevant gate / verdict.
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO_ROOT / "backend/scripts/eval_tools/runs/stage-b-search-budget-runtime-closure/tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import sbrc_acceptance_gates as AG  # noqa: E402

ENGINE = "optimized-s2-deep-prereq-certified-stage-b-progress"


def _clean() -> dict[str, dict]:
    corpus = "c" * 64
    cand = {
        "plans_returned_total": 50, "plans_replayed_total": 50, "plans_valid_total": 50, "plans_failed_total": 0,
        "wrong_served_count": 0, "invalid_witness_count": 0, "unsupported_false_acceptance_count": 0,
        "unexplained_false_refusal_count": 0, "c1_c5_public_leak_acceptances": 0,
        "positive_solved": 32, "positive_total": 32, "negative_refused": 6, "negative_total": 6,
        "missing_required_dependency_count": 0,
    }
    return {
        "lock": {"locked_before_fresh_evaluation": True, "source_commit_sha": "f" * 40,
                 "selected_candidate": {"search_engine": ENGINE, "model2_artifact_sha256": AG.FROZEN_REL98_SHA256}},
        "provenance": {
            "locked_commit_reachable": True, "locked_files_sha_match": True, "corpus_manifest_sha256": corpus,
            "exact_kernel_bypassed": False, "source_gate_weakened": False, "raw_evidence_present": True,
            "reproduction_scripts_present": True, "archive_clean_room_verified": True,
            "product_defaults": dict(AG.EXPECTED_PRODUCT_DEFAULTS), "main_and_ss1_untouched": True, "candidate_167_created": False,
        },
        "fresh": {"corpus_sha256": corpus, "candidate_engine": ENGINE, "lock_verified_before_first_planner_call": True, "candidate": cand,
                  "vs_frozen_rc": {"stage_a_first_plan_expanded_mismatches": 0, "stage_a_first_plan_proof_mismatches": 0,
                                   "plans_lost_cases": [], "method_lost_cases": [], "new_refusals_vs_rc": [], "duplicate_footprint_plans_candidate": 0}},
        "preservation": {"wrong_served_total_candidate": 0, "stage_a_mismatches_total": 0, "cases_compared_total": 397,
                         "unadjudicated_plan_losses_total": 0, "unadjudicated_method_losses_total": 0,
                         "p75_70_plans_candidate": 3, "p75_70_theorem_families_candidate": 2},
        "stage_b": {"hard_cohort_post_p1_expanded_rc": 2842, "hard_cohort_post_p1_expanded_candidate": 1763,
                    "reduction_reproduced_in_every_runtime_round": True, "case_id_references_in_controller": 0,
                    "budget_accounting_tests_passed": True, "continuation_stop_reported_as_refusal": 0, "max_plans_unchanged": True},
        "educational": {"student_facing_answer_leak_count": 0, "complete_solution_disclosure_count": 0, "student_bundles_checked": 30,
                        "student_bundles_invalid": 0, "scalar_only_fake_aux_count": 0, "step_continuity_violations": 0,
                        "scene3d_invalid_count": 0, "learner_text_checked": True, "learner_text_issues": 0},
        "model2": {"observed_rel98_sha256": AG.FROZEN_REL98_SHA256, "feature_contract_compatible": True, "fault_fallback_tests_passed": True,
                   "silent_zero_padding": False, "checkpoint_replaced": False, "new_training_performed": False,
                   "matched_m0_controller_arm_reported": True, "candidate_vs_rc_first_plan_expanded_delta_total": 0},
        "runtime": {
            "windows": {"measured": True, "mean_background_cpu_pct": 4.0, "mp1_all_p95_ci_upper_vs_v5": 1.01, "mp3_all_p95_ci_upper_vs_v5": 1.02},
            "linux_4c4g": {"platform": "linux", "cpus": 4, "memory_gib": 4, "mp1_all_p95_ci_upper_vs_v5": 1.0, "mp3_all_p95_ci_upper_vs_v5": 1.03,
                           "hard_cohort_mp3_p95_ci_upper_vs_v5": 1.08, "remaining_regressions": []},
            "resources": {"cpu_measurements_valid": True, "memory_measurements_valid": True, "all_requests_within_budget": True,
                          "cancellation_recovered": True, "worker_cleanup_verified": True, "cross_request_contamination_count": 0},
        },
        "regression": {"full_sweep": {"passed": 13970, "failed": 0, "errors": 0, "deselections_exactly_candidate166": True},
                       "historical_freeze_passed": 11, "historical_freeze_total": 11, "cache_identity_lock_verified": True, "targeted_suites_passed": True},
        "reconciliation": {"reconciled": True},
        "root_cause": {"verified": True},
        "integration": {"INTEGRATED_SYSTEM_QUALIFIED": False, "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
                        "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER": True, "SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED": True},
    }


def _eval(b: dict) -> dict:
    return AG.evaluate_sbrc_gates(**b)


def test_clean_bundle_passes_every_gate() -> None:
    out = _eval(_clean())
    assert all(g["status"] == "PASS" for g in out["gates"].values()), {k: g["checks"] for k, g in out["gates"].items() if g["status"] != "PASS"}
    for v in ("SS2_STABLE_DEVELOPMENT_BASELINE_READY", "SS2_STANDALONE_RUNTIME_QUALIFIED", "STAGE_B_LATENCY_REGRESSION_CLOSED",
              "SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION", "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER"):
        assert v in out["verdicts"]
    assert out["flags"]["INTEGRATED_SYSTEM_QUALIFIED"] is False


def _assert_blocked(b: dict, gate: str, verdict_absent: str) -> dict:
    out = _eval(b)
    assert out["gates"][gate]["status"] != "PASS"
    assert verdict_absent not in out["verdicts"]
    return out


def test_wrong_served_blocks() -> None:
    b = _clean(); b["fresh"]["candidate"]["wrong_served_count"] = 1
    _assert_blocked(b, "gate_1_mathematical_correctness", "SS2_STABLE_DEVELOPMENT_BASELINE_READY")


def test_plan_loss_blocks() -> None:
    b = _clean(); b["fresh"]["vs_frozen_rc"]["plans_lost_cases"] = ["SB_F1_REGTRI_VOL_1"]
    out = _assert_blocked(b, "gate_4_construction_strategy_preservation", "MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED")
    assert "NO_REPRODUCIBLE_CONTINUATION_GAIN" in out["verdicts"]


def test_method_loss_on_development_blocks() -> None:
    b = _clean(); b["preservation"]["unadjudicated_method_losses_total"] = 1
    _assert_blocked(b, "gate_4_construction_strategy_preservation", "ADAPTIVE_CONTINUATION_SEARCH_GAIN_VERIFIED")


def test_p75_70_family_loss_blocks() -> None:
    b = _clean(); b["preservation"]["p75_70_theorem_families_candidate"] = 1
    _assert_blocked(b, "gate_4_construction_strategy_preservation", "SS2_STABLE_DEVELOPMENT_BASELINE_READY")


def test_stage_a_difference_blocks() -> None:
    b = _clean(); b["fresh"]["vs_frozen_rc"]["stage_a_first_plan_expanded_mismatches"] = 1
    _assert_blocked(b, "gate_2_stage_a_preservation", "FIRST_PLAN_CAPABILITY_PRESERVED")


def test_student_leak_blocks() -> None:
    b = _clean(); b["educational"]["student_facing_answer_leak_count"] = 1
    _assert_blocked(b, "gate_5_educational_output_safety", "SS2_STUDENT_PROJECTION_VERIFIED")


def test_rel98_sha_mismatch_blocks() -> None:
    b = _clean(); b["model2"]["observed_rel98_sha256"] = "0" * 64
    _assert_blocked(b, "gate_6_model2_integrity", "FROZEN_REL98_PRESERVED")


def test_windows_busy_host_is_pending_not_pass() -> None:
    b = _clean(); b["runtime"]["windows"]["mean_background_cpu_pct"] = 22.0
    out = _assert_blocked(b, "gate_7_windows_runtime", "WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED")
    assert out["gates"]["gate_7_windows_runtime"]["status"] == "PENDING_IDLE_HOST"
    assert "WINDOWS_IDLE_HOST_QUALIFICATION_PENDING" in out["verdicts"]
    assert "SS2_STANDALONE_RUNTIME_QUALIFIED" not in out["verdicts"]


def test_linux_ci_above_threshold_blocks() -> None:
    b = _clean(); b["runtime"]["linux_4c4g"]["mp3_all_p95_ci_upper_vs_v5"] = 1.0501
    out = _assert_blocked(b, "gate_8_linux_runtime", "LINUX_4C4G_QUALIFIED")
    assert "RUNTIME_LATENCY_REGRESSION_REMAINS" in out["verdicts"] and "STAGE_B_LATENCY_REGRESSION_CLOSED" not in out["verdicts"]


def test_point_estimate_cannot_replace_ci() -> None:
    b = _clean(); b["runtime"]["windows"]["mp1_all_p95_ci_upper_vs_v5"] = None
    b["runtime"]["windows"]["mp1_point_ratio"] = 0.8
    _assert_blocked(b, "gate_7_windows_runtime", "WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED")


def test_missing_regression_blocks() -> None:
    b = _clean(); b["regression"] = {}
    _assert_blocked(b, "gate_10_regression_reproducibility", "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS")


def test_lock_mismatch_blocks() -> None:
    b = _clean(); b["fresh"]["corpus_sha256"] = "d" * 64
    _assert_blocked(b, "gate_10_regression_reproducibility", "SS2_STABLE_DEVELOPMENT_BASELINE_READY")


def test_integrated_flag_true_blocks() -> None:
    b = _clean(); b["integration"]["INTEGRATED_SYSTEM_QUALIFIED"] = True
    _assert_blocked(b, "gate_11_product_integration_boundaries", "SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION")


def test_product_default_change_blocks() -> None:
    b = _clean(); b["provenance"]["product_defaults"]["DEFAULT_SEARCH_ENGINE"] = ENGINE
    _assert_blocked(b, "gate_11_product_integration_boundaries", "SS2_STABLE_DEVELOPMENT_BASELINE_READY")


def test_resource_contamination_blocks_runtime_qualification() -> None:
    b = _clean(); b["runtime"]["resources"]["cross_request_contamination_count"] = 1
    _assert_blocked(b, "gate_9_resource_safety", "SS2_STANDALONE_RUNTIME_QUALIFIED")


@pytest.mark.parametrize("section", ["fresh", "preservation", "stage_b", "educational", "model2"])
def test_empty_evidence_never_passes(section: str) -> None:
    b = _clean(); b[section] = {}
    out = _eval(b)
    assert "SS2_STABLE_DEVELOPMENT_BASELINE_READY" not in out["verdicts"] or section == "stage_b"
    assert "ADAPTIVE_CONTINUATION_SEARCH_GAIN_VERIFIED" not in out["verdicts"] or section in ("educational", "model2")


def test_flags_never_claim_integration() -> None:
    out = _eval(_clean())
    assert out["flags"]["INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED"] is False
    assert out["flags"]["PRODUCTION_DEPLOYMENT_VERIFIED"] == "NO"
    assert out["flags"]["INDEPENDENT_H1_VALIDATION"] == "NOT_MEASURED"
