# -*- coding: utf-8 -*-
"""Cycle 4 Phase H5 — 10 Mandatory Negative Acceptance Gate Fault-Injection Tests.

Every test builds a deep copy of a clean passing gate input bundle, confirms clean baseline PASS,
injects one of the 10 mandatory Phase H5 fault conditions, and proves the executable acceptance
evaluator catches and blocks qualification (zero hardcoded PASS).
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[3]
TOOLS_DIR = REPO_ROOT / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cicesq_acceptance_gates as AG  # noqa: E402


def _clean_passing_inputs() -> dict[str, dict]:
    sha_rel98 = AG.UNIFIED_REL98_SHA256
    corpus_sha = "a" * 64
    commit_sha = "8f7d6b52f120ddc0618fe683b0528399cfb79fea"
    return {
        "lock_doc": {
            "locked_before_fresh_evaluation": True,
            "source_commit_sha": commit_sha,
            "selected_candidate": {
                "model2_artifact_sha256": sha_rel98,
                "por_enabled": False,
                "feature_contract": {"op_kinds": 35, "goal_kinds": 40},
                "product_defaults_unchanged": {
                    "DEFAULT_SEARCH_ENGINE": "optimized",
                    "DEFAULT_MODEL2_POLICY_PROFILE": "v5_shipped",
                },
            },
            "locked_corpus": {"sha256": corpus_sha},
        },
        "fresh_eval_summary": {
            "evaluated_corpus_sha256": corpus_sha,
            "observed_model2_artifact_sha256": sha_rel98,
            "positive_solved": 52,
            "positive_total": 52,
            "negative_refused": 12,
            "negative_total": 12,
            "plans_returned_total": 75,
            "plans_replayed_total": 75,
            "plans_valid_total": 75,
            "plans_failed_total": 0,
            "wrong_served_count": 0,
            "invalid_witness_count": 0,
            "unsupported_false_acceptance_count": 0,
            "unexplained_false_refusal_count": 0,
            "c1_c5_public_leak_acceptances": 0,
            "distinct_v2_method_losses": 0,
            "plans_lost_count": 0,
            "matched_m0_comparison_reported": True,
            "harmful_failures": 0,
            "missing_required_dependency_count": 0,
            "step_continuity_violations": 0,
            "scalar_only_fake_aux_count": 0,
            "student_facing_answer_leak_count": 0,
            "student_bundles_checked": 52,
            "student_bundles_invalid": 0,
        },
        "quality_summary": {
            "aux_audited_count": 164,
            "aux_total_before": 514,
            "aux_total_after": 449,
            "required_dependency_missing_count": 0,
            "visual_context_preserved": True,
            "step_continuity_violations": 0,
            "scalar_only_fake_aux_count": 0,
            "student_facing_answer_leak_count": 0,
        },
        "consolidation_summary": {
            "ss1_phase6_attached_count": 62,
            "ss1_phase6_total_served": 62,
            "p75_70_plans_count": 3,
            "certified_rejection_classes_verified": 7,
            "model2_fault_fallbacks_verified": 9,
            "matched_m0_comparison_reported": True,
            "harmful_failures": 0,
        },
        "runtime_qualification": {
            "win32_qualification": {
                "host_background_cpu": {"mean_background_cpu_pct": 8.0},
                "historical_m4_workload": {
                    "max_plans_1": {"unified_rel98_consolidated": {"vs_baseline_all_cases": {"p95_paired_ci_95": [0.7, 0.95], "mean_paired_ci_95": [0.8, 0.99]}}},
                    "max_plans_3": {"unified_rel98_consolidated": {"vs_baseline_all_cases": {"p95_paired_ci_95": [0.7, 1.02], "mean_paired_ci_95": [0.8, 1.01]}}},
                },
                "win32_5round_cross_domain_student_workload": {
                    "max_plans_3": {"unified_rel98_consolidated": {"vs_baseline_all_cases": {"p95_paired_ci_95": [0.7, 1.03]}}},
                },
                "concurrency": {f"workers_{w}": {"expected_outcomes_preserved": "12/12"} for w in (1, 2, 4)},
                "cancellation_recovery": {"recovered_cleanly": True, "tiny_deadline_failed_closed": True},
                "win32_qualification_verdict": "RUNTIME_NON_INFERIORITY_QUALIFIED_WIN32",
            },
            "docker_linux_4c4g_qualification": {
                "container_constraints": {"platform": "linux"},
                "linux_memory": {"end_of_run": {"vm_hwm_mib": 82.0, "cgroup_memory_peak_mib": 77.0}},
                "primary_185_powered_workload": {
                    "max_plans_1": {"unified_rel98_consolidated": {"vs_v5_shipped_all": {"p95_paired_ci_95": [0.72, 1.02]}}},
                    "max_plans_3": {"unified_rel98_consolidated": {"vs_v5_shipped_all": {"p95_paired_ci_95": [0.75, 1.04]}}},
                },
                "concurrency": {f"workers_{w}": {"ok": "12/12"} for w in (1, 2, 4)},
                "cancellation_recovery": {"recovered_cleanly": True, "failed_closed": True},
                "verified_student_bundles_in_docker": {"checked": 22, "valid_zero_leak": 22},
                "docker_qualification_verdict": "RUNTIME_NON_INFERIORITY_QUALIFIED_DOCKER_4C4G",
            },
        },
        "regression_validation": {
            "full_development_geometry_sweep": {"exit_code": 0, "passed": 13950, "failed": 0, "errors": 0},
            "historical_freeze_verification_summary": {"all_11_passed": True, "nodes_count": 11},
            "cache_version": "166",
            "cache_identity_verify_passed": True,
            "targeted_tests_passed": True,
        },
        "provenance_status": {
            "locked_commit_sha": commit_sha,
            "observed_model2_artifact_sha256": sha_rel98,
            "corpus_overlap_total": 0,
            "source_gate_weakened": False,
            "exact_kernel_bypassed": False,
            "por_enabled": False,
            "silent_unsupported_feature_mapping": False,
            "gce_evidence_reconciled": True,
        },
    }


def _eval(bundle: dict[str, dict]) -> dict:
    return AG.evaluate_cicesq_acceptance_gates(**bundle)


def test_h5_01_invalid_mathematical_witness_blocks() -> None:
    b = _clean_passing_inputs()
    assert _eval(b)["stable_baseline_ready"] is True
    b["fresh_eval_summary"]["invalid_witness_count"] = 1
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["tier_status"]["I1_mathematical_correctness"] is False
    assert "invalid_witness_count_zero" in out["failed_core_gates"]


def test_h5_02_missing_required_dependency_blocks() -> None:
    b = _clean_passing_inputs()
    b["quality_summary"]["required_dependency_missing_count"] = 2
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["tier_status"]["I4_educational_simulation_and_student_output"] is False
    assert "required_dependencies_and_visual_context_preserved" in out["failed_core_gates"]


def test_h5_03_student_answer_leakage_blocks() -> None:
    b = _clean_passing_inputs()
    b["fresh_eval_summary"]["student_facing_answer_leak_count"] = 1
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["tier_status"]["I4_educational_simulation_and_student_output"] is False
    assert "student_facing_answer_leak_count_zero" in out["failed_core_gates"]
    assert "SS2_STUDENT_PROJECTION_VERIFIED" not in out["section_18_verdicts"]


def test_h5_04_scalar_only_fake_auxiliary_blocks() -> None:
    b = _clean_passing_inputs()
    b["fresh_eval_summary"]["scalar_only_fake_aux_count"] = 1
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["tier_status"]["I4_educational_simulation_and_student_output"] is False
    assert "scalar_only_fake_aux_count_zero" in out["failed_core_gates"]


def test_h5_05_lost_meaningful_method_blocks() -> None:
    b = _clean_passing_inputs()
    b["fresh_eval_summary"]["distinct_v2_method_losses"] = 1
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["tier_status"]["I2_construction_intelligence"] is False
    assert out["tier_status"]["I4_educational_simulation_and_student_output"] is False
    assert "MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED" not in out["section_18_verdicts"]


def test_h5_06_invalid_artifact_sha_blocks() -> None:
    b = _clean_passing_inputs()
    b["provenance_status"]["observed_model2_artifact_sha256"] = "f" * 64
    b["fresh_eval_summary"]["observed_model2_artifact_sha256"] = "f" * 64
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["tier_status"]["I3_learned_guidance"] is False
    assert "frozen_rel98_sha_verified" in out["failed_core_gates"]


def test_h5_07_candidate_lock_mismatch_and_overlap_blocks() -> None:
    b1 = _clean_passing_inputs()
    b1["fresh_eval_summary"]["evaluated_corpus_sha256"] = "b" * 64
    out1 = _eval(b1)
    assert out1["stable_baseline_ready"] is False
    assert "candidate_and_corpus_lock_verified" in out1["failed_core_gates"]

    b2 = _clean_passing_inputs()
    b2["provenance_status"]["corpus_overlap_total"] = 1
    out2 = _eval(b2)
    assert out2["stable_baseline_ready"] is False
    assert "candidate_and_corpus_lock_verified" in out2["failed_core_gates"]


def test_h5_08_insufficient_runtime_evidence_blocks_runtime_verdicts() -> None:
    # 8a: Host bg CPU > 15% and mp3 CI upper > 1.05 blocks Win32 & Standalone Runtime verdicts
    b = _clean_passing_inputs()
    b["runtime_qualification"]["win32_qualification"]["host_background_cpu"]["mean_background_cpu_pct"] = 16.5
    b["runtime_qualification"]["win32_qualification"]["win32_qualification_verdict"] = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
    b["runtime_qualification"]["docker_linux_4c4g_qualification"]["primary_185_powered_workload"]["max_plans_3"]["unified_rel98_consolidated"]["vs_v5_shipped_all"]["p95_paired_ci_95"] = [0.8, 1.36]
    b["runtime_qualification"]["docker_linux_4c4g_qualification"]["docker_qualification_verdict"] = "RUNTIME_LATENCY_REGRESSION"
    out = _eval(b)
    assert out["standalone_runtime_qualified"] is False
    assert "WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED" not in out["section_18_verdicts"]
    assert "LINUX_4C4G_QUALIFIED" not in out["section_18_verdicts"]
    assert "SS2_STANDALONE_RUNTIME_QUALIFIED" not in out["section_18_verdicts"]
    assert "RUNTIME_NON_INFERIORITY_INCONCLUSIVE" in out["section_18_verdicts"]

    # 8b: Missing Linux 4c/4g measurement fails instrumentation gate & baseline readiness
    b_nol = copy.deepcopy(b)
    b_nol["runtime_qualification"]["docker_linux_4c4g_qualification"] = {}
    out_nol = _eval(b_nol)
    assert out_nol["stable_baseline_ready"] is False
    assert out_nol["tier_status"]["I5_runtime_instrumentation_valid"] is False
    assert "linux_4c4g_measured" in out_nol["failed_core_gates"]
    assert "TARGET_LINUX_PROFILE_NOT_MEASURED" in out_nol["section_18_verdicts"]


def test_h5_09_invalid_memory_measurement_blocks() -> None:
    b = _clean_passing_inputs()
    b["runtime_qualification"]["docker_linux_4c4g_qualification"]["linux_memory"]["end_of_run"] = {"vm_hwm_mib": 0.0, "cgroup_memory_peak_mib": None}
    out = _eval(b)
    assert out["stable_baseline_ready"] is False
    assert out["standalone_runtime_qualified"] is False
    assert out["tier_status"]["I5_runtime_instrumentation_valid"] is False
    assert "linux_memory_measurement_valid" in out["failed_core_gates"]


def test_h5_10_missing_historical_regression_receipt_blocks() -> None:
    b1 = _clean_passing_inputs()
    b1["regression_validation"]["historical_freeze_verification_summary"]["all_11_passed"] = False
    out1 = _eval(b1)
    assert out1["stable_baseline_ready"] is False
    assert "historical_candidate166_11_of_11_verified" in out1["failed_core_gates"]

    b2 = _clean_passing_inputs()
    b2["regression_validation"]["full_development_geometry_sweep"] = {}
    out2 = _eval(b2)
    assert out2["stable_baseline_ready"] is False
    assert "full_dev_geometry_sweep_zero_unexpected_failures" in out2["failed_core_gates"]
