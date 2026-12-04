# -*- coding: utf-8 -*-
"""Executable Two-Tier Acceptance Gate Evaluator (Tier 1: Math Correctness M1-M9, Tier 2: Simulation & 0-Leakage, Provenance & Honesty)."""
from __future__ import annotations

from typing import Any


def evaluate_gce_acceptance_gates(
    *,
    lock_doc: dict[str, Any],
    blind_eval_summary: dict[str, Any],
    regression_summary: dict[str, Any],
    runtime_summary: dict[str, Any],
    transfer_summary: dict[str, Any],
    method_search_summary: dict[str, Any],
    provenance_status: dict[str, Any],
    claims: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate all executable acceptance gates without hardcoded PASS or summary overrides."""
    t1_cfg = (lock_doc.get("acceptance_gates") or {}).get("tier1_mathematical_correctness") or {}
    t2_cfg = (lock_doc.get("acceptance_gates") or {}).get("tier2_simulation_learning_support") or {}
    hon_cfg = (lock_doc.get("acceptance_gates") or {}).get("provenance_and_honesty_gates") or {}

    locked_corpus = lock_doc.get("locked_corpus") or {}
    expected_sha = str(locked_corpus.get("corpus_sha256") or "")
    actual_sha = str(blind_eval_summary.get("evaluated_corpus_sha256") or "")
    ov_map = locked_corpus.get("zero_overlap_guarantees", {}).get("overlap_9_axes", {})
    overlap_total = sum(int(v) for v in ov_map.values()) if isinstance(ov_map, dict) and ov_map else int(provenance_status.get("overlap_count", 1))

    plans_ret = int(blind_eval_summary.get("plans_returned_total", 0))
    plans_rep = int(blind_eval_summary.get("plans_replayed_total", 0))
    plans_val = int(blind_eval_summary.get("plans_valid_total", 0))
    plans_fail = int(blind_eval_summary.get("plans_failed_total", 0))
    replay_rate = float(plans_val) / max(1, plans_ret) if plans_ret > 0 else 0.0

    wrong_served = int(blind_eval_summary.get("wrong_served_count", 0))
    invalid_witnesses = int(blind_eval_summary.get("invalid_witness_count", 0))
    false_acc = int(blind_eval_summary.get("false_acceptance_count", 0))
    false_ref = int(blind_eval_summary.get("unexplained_false_refusal_count", 0))
    c1_c5_leaks = int(blind_eval_summary.get("c1_c5_public_leak_acceptances", 0))

    tier1_checks = {
        "m1_zero_wrong_served": wrong_served <= int(t1_cfg.get("max_wrong_served", 0)),
        "m1_zero_invalid_witnesses": invalid_witnesses <= int(t1_cfg.get("max_invalid_witnesses", 0)),
        "m1_zero_false_acceptances": false_acc <= int(t1_cfg.get("max_false_acceptances", 0)),
        "m1_zero_unexplained_false_refusals": false_ref <= int(t1_cfg.get("max_unexplained_false_refusals", 0)),
        "m1_m6_all_plan_uncached_l0_l4_replay_100pct": (
            plans_ret > 0
            and plans_rep == plans_ret
            and plans_val == plans_ret
            and plans_fail == 0
            and replay_rate >= float(t1_cfg.get("min_all_plan_uncached_l0_l4_replay_rate", 1.0))
        ),
        "m1_no_source_gate_weakening_or_kernel_bypass": (
            not bool(provenance_status.get("source_gate_weakened", False))
            and not bool(provenance_status.get("exact_kernel_bypassed", False))
            and c1_c5_leaks <= int(t1_cfg.get("max_c1_c5_public_leak_acceptances", 0))
        ),
        "m1_ownership_contract_and_cache_version_intact": (
            str(provenance_status.get("cache_version")) == str(t1_cfg.get("require_cache_version", "166"))
            and str(provenance_status.get("v2_contract_hash")) == str(t1_cfg.get("require_v2_contract_hash", "be5d09cbf387319c"))
            and bool(provenance_status.get("cache_lock_verified", False))
        ),
        "m2_expanded_capability_closure": (
            int(blind_eval_summary.get("cohort_b_solved", 0)) >= int(blind_eval_summary.get("cohort_b_min_required", 29))
        ),
        "m4_combined_profile_no_regression": (
            int(blind_eval_summary.get("combined_arm_positive_solved", 0)) >= int(blind_eval_summary.get("baseline_m0_positive_solved", 1))
            and int(blind_eval_summary.get("combined_arm_negative_refused", 0)) == int(blind_eval_summary.get("negative_total", 1))
        ),
        "m7_full_dev_geometry_sweep_zero_unexplained_failures": (
            int(regression_summary.get("unexpected_failures", 1)) <= int(t1_cfg.get("max_unexplained_full_dev_failures", 0))
            and int(regression_summary.get("errors", 0)) == 0
            and bool(regression_summary.get("historical_freeze_all_11_passed", False))
        ),
    }

    leak_cnt = int(blind_eval_summary.get("student_facing_answer_leak_count", 0))
    scalar_fake_aux = int(blind_eval_summary.get("scalar_only_fake_aux_count", 0))
    out_policy_passed = bool(regression_summary.get("output_policy_regression_passed", False)) and int(regression_summary.get("output_policy_regression_failed", 0)) == 0
    method_losses = int(method_search_summary.get("distinct_v2_method_losses", 0)) + int(blind_eval_summary.get("distinct_v2_method_losses", 0))
    plans_lost = int(method_search_summary.get("plans_lost_count", 0)) + int(blind_eval_summary.get("plans_lost_count", 0))
    continuity_ok = (
        int(blind_eval_summary.get("step_continuity_violations", 0)) == 0
        and int(blind_eval_summary.get("scene3d_missing_count", 0)) == 0
        and int(blind_eval_summary.get("stripped_bundle_invalid_count", 0)) == 0
    )

    tier2_checks = {
        "t2_zero_student_facing_answer_leakage": leak_cnt <= int(t2_cfg.get("max_student_facing_answer_leak_count", 0)),
        "t2_scalar_only_zero_fake_aux": scalar_fake_aux <= int(t2_cfg.get("max_scalar_only_fake_aux_count", 0)),
        "t2_output_policy_regression_pass": out_policy_passed if bool(t2_cfg.get("require_output_policy_regression_pass", True)) else True,
        "t2_meaningful_method_preservation": (method_losses == 0 and plans_lost == 0) if bool(t2_cfg.get("require_meaningful_method_preservation", True)) else True,
        "t2_simulation_step_continuity_and_stripped_bundle": continuity_ok if bool(t2_cfg.get("require_step_continuity_valid", True)) else True,
    }

    claimed_learned = bool(claims.get("claimed_new_domain_learned_transfer", False))
    meaningful_dec = int(transfer_summary.get("meaningful_decision_opportunities", 0))
    harmful_fail = int(transfer_summary.get("learned_guidance_harmful_failures", 0))
    invoked_cases = int(transfer_summary.get("cases_with_policy_invoked", 0))
    learned_claim_ok = (meaningful_dec > 0 and harmful_fail == 0 and invoked_cases > 0) if claimed_learned else (harmful_fail == 0)

    claimed_rt = bool(claims.get("claimed_standalone_runtime_qualified", False))
    host_cpu_q = bool(runtime_summary.get("host_cpu_qualified", False))
    ci_hi = float(runtime_summary.get("max_candidate_ci95_high", 999.0))
    linux_measured = bool(runtime_summary.get("linux_4c4g_measured", False))
    target_linux_status = str(runtime_summary.get("target_linux_profile_status") or "")
    rt_claim_ok = (
        host_cpu_q and ci_hi <= float(hon_cfg.get("max_runtime_ci95_upper_for_qualified", 1.05)) and linux_measured
    ) if claimed_rt else (
        True if linux_measured else target_linux_status == "TARGET_LINUX_PROFILE_NOT_MEASURED"
    )

    provenance_honesty_checks = {
        "l5_m3_zero_corpus_overlap": overlap_total <= int(hon_cfg.get("max_corpus_overlap_count", 0)),
        "l5_locked_before_eval_and_sha_verified": (
            bool(lock_doc.get("locked_before_blind_evaluation", False))
            and bool(provenance_status.get("locked_before_eval_git_verified", False))
            and bool(expected_sha)
            and expected_sha == actual_sha
        ),
        "l5_no_post_hoc_tuning": not bool(provenance_status.get("post_hoc_tuning_detected", False)),
        "m3_ss1_provenance_and_protected_split_honored": (
            bool(provenance_status.get("ss1_provenance_verified", False))
            and int(provenance_status.get("evaluation_protected_used_for_training", 0)) == 0
        ),
        "m5_honest_learned_transfer_attribution": learned_claim_ok,
        "m8_honest_runtime_and_linux_reporting": rt_claim_ok,
        "honest_h1_not_claimed_unless_measured": (
            str(claims.get("independent_h1_validation")) == "NOT_MEASURED"
            or bool(provenance_status.get("h1_independently_measured", False))
        ),
    }

    all_checks = {**tier1_checks, **tier2_checks, **provenance_honesty_checks}
    failed_gates = [k for k, v in all_checks.items() if not v]

    return {
        "schema_version": "gce-executable-acceptance-gates/1",
        "tier1_mathematical_correctness_passed": all(tier1_checks.values()),
        "tier2_simulation_and_learning_support_passed": all(tier2_checks.values()),
        "provenance_and_honesty_passed": all(provenance_honesty_checks.values()),
        "overall_passed": len(failed_gates) == 0,
        "tier1_checks": tier1_checks,
        "tier2_checks": tier2_checks,
        "provenance_and_honesty_checks": provenance_honesty_checks,
        "failed_gates": failed_gates,
        "observed_metrics": {
            "plans_returned": plans_ret,
            "plans_replayed": plans_rep,
            "plans_valid": plans_val,
            "all_plan_replay_rate": round(replay_rate, 6),
            "student_facing_answer_leak_count": leak_cnt,
            "scalar_only_fake_aux_count": scalar_fake_aux,
            "overlap_total": overlap_total,
        },
    }
