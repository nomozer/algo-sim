# -*- coding: utf-8 -*-
"""SBRC executable acceptance gates (prompt §8 Gates 1-11) and §13 verdict derivation.

Every gate is computed from evidence documents produced by the SBRC tools; there is no hard-coded PASS.
Missing evidence evaluates to FAIL (or PENDING where the protocol defines a pending verdict).
Stable-baseline readiness, standalone runtime qualification and integrated-system flags are kept separate:
integrated flags can never be set by this standalone evaluator.
"""
from __future__ import annotations

from typing import Any

FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
EXPECTED_PRODUCT_DEFAULTS = {
    "DEFAULT_SEARCH_ENGINE": "optimized",
    "DEFAULT_MODEL2_POLICY_PROFILE": "v5_shipped",
    "operator_contract_hash_v2": "be5d09cbf387319c",
    "CACHE_VERSION": "166",
}
WIN_BG_CPU_MAX = 15.0
CI_UPPER_ALL = 1.05
CI_UPPER_HARD = 1.10

ALLOWED_VERDICTS = (
    "CICESQ_EVIDENCE_RECONCILED", "STAGE_B_ROOT_CAUSE_VERIFIED", "ADAPTIVE_CONTINUATION_SEARCH_GAIN_VERIFIED",
    "STAGE_B_SEARCH_EFFICIENCY_IMPROVED", "STAGE_B_LATENCY_REGRESSION_CLOSED", "NO_REPRODUCIBLE_CONTINUATION_GAIN",
    "FIRST_PLAN_CAPABILITY_PRESERVED", "FROZEN_REL98_PRESERVED", "NO_ADDITIONAL_TRAINING_REQUIRED",
    "MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED", "SS2_STUDENT_PROJECTION_VERIFIED", "FULL_PLAN_REPLAY_VERIFIED",
    "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS", "HISTORICAL_FREEZE_SUBJECTS_VERIFIED", "WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED",
    "WINDOWS_IDLE_HOST_QUALIFICATION_PENDING", "LINUX_4C4G_QUALIFIED", "RUNTIME_NON_INFERIORITY_INCONCLUSIVE",
    "RUNTIME_LATENCY_REGRESSION_REMAINS", "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER", "SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED",
    "SS2_STABLE_DEVELOPMENT_BASELINE_READY", "SS2_STANDALONE_RUNTIME_QUALIFIED", "SS2_INTEGRATION_HANDOFF_READY",
    "SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION",
)


def _i(d: dict[str, Any], k: str, default: int = -1) -> int:
    v = d.get(k)
    return int(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else default


def _f(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _status(checks: dict[str, bool]) -> str:
    return "PASS" if checks and all(bool(v) for v in checks.values()) else "FAIL"


def evaluate_sbrc_gates(
    *,
    lock: dict[str, Any],
    provenance: dict[str, Any],
    fresh: dict[str, Any],
    preservation: dict[str, Any],
    stage_b: dict[str, Any],
    educational: dict[str, Any],
    model2: dict[str, Any],
    runtime: dict[str, Any],
    regression: dict[str, Any],
    reconciliation: dict[str, Any],
    root_cause: dict[str, Any],
    integration: dict[str, Any],
) -> dict[str, Any]:
    cand = fresh.get("candidate") or {}
    vs_rc = fresh.get("vs_frozen_rc") or {}

    # ── Lock / identity (feeds Gates 6 and 10) ────────────────────────────────
    locked_engine = (lock.get("selected_candidate") or {}).get("search_engine")
    lock_ok = bool(
        lock.get("locked_before_fresh_evaluation") is True
        and lock.get("source_commit_sha")
        and provenance.get("locked_commit_reachable") is True
        and provenance.get("locked_files_sha_match") is True
        and fresh.get("corpus_sha256") and fresh.get("corpus_sha256") == provenance.get("corpus_manifest_sha256")
        and fresh.get("candidate_engine") == locked_engine
        and fresh.get("lock_verified_before_first_planner_call") is True
    )

    # ── Gate 1 Mathematical correctness ───────────────────────────────────────
    pr, prep, pv, pf = (_i(cand, k) for k in ("plans_returned_total", "plans_replayed_total", "plans_valid_total", "plans_failed_total"))
    g1 = {
        "zero_wrong_served": _i(cand, "wrong_served_count") == 0,
        "zero_invalid_witness": _i(cand, "invalid_witness_count") == 0,
        "zero_unsupported_false_acceptance": _i(cand, "unsupported_false_acceptance_count") == 0 and _i(cand, "c1_c5_public_leak_acceptances") == 0,
        "zero_new_unexplained_false_refusal": _i(cand, "unexplained_false_refusal_count") == 0 and vs_rc.get("new_refusals_vs_rc") == [],
        "all_plan_independent_replay": pr > 0 and prep == pr and pv == pr and pf == 0,
        "development_and_historical_zero_wrong_served": _i(preservation, "wrong_served_total_candidate") == 0,
        "no_exact_kernel_bypass": provenance.get("exact_kernel_bypassed") is False,
        "no_source_gate_weakening": provenance.get("source_gate_weakened") is False,
    }

    # ── Gate 2 Stage A preservation ───────────────────────────────────────────
    g2 = {
        "fresh_first_plan_expanded_identical": _i(vs_rc, "stage_a_first_plan_expanded_mismatches") == 0,
        "fresh_first_plan_proof_identical": _i(vs_rc, "stage_a_first_plan_proof_mismatches") == 0,
        "development_historical_stage_a_identical": _i(preservation, "stage_a_mismatches_total") == 0 and _i(preservation, "cases_compared_total", 0) > 0,
        "existing_coverage_preserved": _i(cand, "positive_solved") == _i(cand, "positive_total") and _i(cand, "positive_total", 0) > 0
        and _i(cand, "negative_refused") == _i(cand, "negative_total"),
        "learned_first_plan_benefit_not_degraded": _i(model2, "candidate_vs_rc_first_plan_expanded_delta_total", 1) == 0,
    }

    # ── Gate 3 Stage B improvement ────────────────────────────────────────────
    hb_rc, hb_c = _i(stage_b, "hard_cohort_post_p1_expanded_rc", 0), _i(stage_b, "hard_cohort_post_p1_expanded_candidate", 1 << 30)
    g3 = {
        "measurable_post_p1_reduction_hard_cohort": hb_rc > 0 and hb_c < hb_rc,
        "reproducible_across_runtime_rounds": stage_b.get("reduction_reproduced_in_every_runtime_round") is True,
        "no_case_specific_hacks": stage_b.get("case_id_references_in_controller") == 0,
        "budget_accounting_correct": stage_b.get("budget_accounting_tests_passed") is True,
        "no_false_impossibility": _i(stage_b, "continuation_stop_reported_as_refusal", 1) == 0,
        "no_hidden_max_plans_reduction": stage_b.get("max_plans_unchanged") is True,
    }

    # ── Gate 4 Construction strategy preservation ────────────────────────────
    g4 = {
        "zero_unadjudicated_plan_loss": _i(preservation, "unadjudicated_plan_losses_total") == 0 and vs_rc.get("plans_lost_cases") == [],
        "zero_unadjudicated_method_loss": _i(preservation, "unadjudicated_method_losses_total") == 0 and vs_rc.get("method_lost_cases") == [],
        "no_equivalent_duplicates": _i(vs_rc, "duplicate_footprint_plans_candidate") == 0,
        "required_objects_preserved": _i(cand, "missing_required_dependency_count") == 0,
        "p75_70_meaningful_coverage": _i(preservation, "p75_70_plans_candidate", 0) >= 3 and _i(preservation, "p75_70_theorem_families_candidate", 0) >= 2,
    }

    # ── Gate 5 Educational output safety ─────────────────────────────────────
    g5 = {
        "zero_final_answer_disclosure": _i(educational, "student_facing_answer_leak_count") == 0,
        "zero_complete_solution_disclosure": _i(educational, "complete_solution_disclosure_count") == 0,
        "student_projection_checked_and_valid": _i(educational, "student_bundles_checked", 0) > 0 and _i(educational, "student_bundles_invalid") == 0,
        "zero_fake_auxiliaries": _i(educational, "scalar_only_fake_aux_count") == 0,
        "zero_continuity_violations": _i(educational, "step_continuity_violations") == 0,
        "valid_scene3d": _i(educational, "scene3d_invalid_count") == 0,
        "learner_text_checked": educational.get("learner_text_checked") is True and _i(educational, "learner_text_issues") == 0,
    }

    # ── Gate 6 Model 2 integrity ─────────────────────────────────────────────
    g6 = {
        "frozen_rel98_checksum": model2.get("observed_rel98_sha256") == FROZEN_REL98_SHA256 and (lock.get("selected_candidate") or {}).get("model2_artifact_sha256") == FROZEN_REL98_SHA256,
        "feature_contract_compatible": model2.get("feature_contract_compatible") is True,
        "safe_policy_fallback": model2.get("fault_fallback_tests_passed") is True,
        "no_silent_zero_padding": model2.get("silent_zero_padding") is False,
        "no_checkpoint_replacement": model2.get("checkpoint_replaced") is False and model2.get("new_training_performed") is False,
        "learned_vs_deterministic_separated": model2.get("matched_m0_controller_arm_reported") is True,
    }

    # ── Gate 7 Windows runtime ───────────────────────────────────────────────
    win = runtime.get("windows") or {}
    bg = _f(win.get("mean_background_cpu_pct"))
    w1, w3 = _f(win.get("mp1_all_p95_ci_upper_vs_v5")), _f(win.get("mp3_all_p95_ci_upper_vs_v5"))
    g7 = {
        "measured": bool(win.get("measured")),
        "idle_host": bg is not None and bg <= WIN_BG_CPU_MAX,
        "mp1_ci_upper": w1 is not None and w1 <= CI_UPPER_ALL,
        "mp3_ci_upper": w3 is not None and w3 <= CI_UPPER_ALL,
    }
    g7_status = "PASS" if all(g7.values()) else ("PENDING_IDLE_HOST" if (g7["measured"] and not g7["idle_host"]) else "FAIL")

    # ── Gate 8 Linux runtime ─────────────────────────────────────────────────
    lin = runtime.get("linux_4c4g") or {}
    l1, l3, lh = (_f(lin.get(k)) for k in ("mp1_all_p95_ci_upper_vs_v5", "mp3_all_p95_ci_upper_vs_v5", "hard_cohort_mp3_p95_ci_upper_vs_v5"))
    g8 = {
        "measured_in_linux_container": lin.get("platform") == "linux" and lin.get("cpus") == 4 and lin.get("memory_gib") == 4,
        "mp1_ci_upper": l1 is not None and l1 <= CI_UPPER_ALL,
        "mp3_ci_upper": l3 is not None and l3 <= CI_UPPER_ALL,
        "hard_cohort_ci_upper": lh is not None and lh <= CI_UPPER_HARD,
        "remaining_regressions_reported": isinstance(lin.get("remaining_regressions"), list),
    }

    # ── Gate 9 Resource safety ───────────────────────────────────────────────
    res = runtime.get("resources") or {}
    g9 = {
        "valid_cpu_measurements": res.get("cpu_measurements_valid") is True,
        "valid_memory_measurements": res.get("memory_measurements_valid") is True,
        "bounded_search_resources": res.get("all_requests_within_budget") is True,
        "cancellation_recovery": res.get("cancellation_recovered") is True,
        "worker_cleanup": res.get("worker_cleanup_verified") is True,
        "no_cross_request_contamination": _i(res, "cross_request_contamination_count") == 0,
    }

    # ── Gate 10 Regression and reproducibility ───────────────────────────────
    sweep = regression.get("full_sweep") or {}
    g10 = {
        "full_development_regression": _i(sweep, "failed") == 0 and _i(sweep, "errors") == 0 and _i(sweep, "passed", 0) > 0 and sweep.get("deselections_exactly_candidate166") is True,
        "historical_freeze": _i(regression, "historical_freeze_passed", 0) == _i(regression, "historical_freeze_total", -2) and _i(regression, "historical_freeze_total", 0) > 0,
        "cache_identity_lock_verified": regression.get("cache_identity_lock_verified") is True,
        "targeted_suites": regression.get("targeted_suites_passed") is True,
        "locked_candidate_identity": lock_ok,
        "raw_evidence_present": provenance.get("raw_evidence_present") is True,
        "reproduction_scripts_present": provenance.get("reproduction_scripts_present") is True,
        "archive_clean_room": provenance.get("archive_clean_room_verified") is True,
    }
    g10_pre_archive = {k: v for k, v in g10.items() if k != "archive_clean_room"}

    # ── Gate 11 Product and integration boundaries ───────────────────────────
    defaults = provenance.get("product_defaults") or {}
    g11 = {
        "integrated_system_not_claimed": integration.get("INTEGRATED_SYSTEM_QUALIFIED") is False,
        "integrated_http_not_claimed": integration.get("INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED") is False,
        "http_blocker_kept_open": integration.get("HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER") is True,
        "c1_c5_coordination_kept_open": integration.get("SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED") is True,
        "product_defaults_unchanged": all(str(defaults.get(k)) == v for k, v in EXPECTED_PRODUCT_DEFAULTS.items()),
        "main_and_ss1_untouched": provenance.get("main_and_ss1_untouched") is True,
        "no_candidate_167": provenance.get("candidate_167_created") is False,
    }

    gates = {
        "gate_1_mathematical_correctness": {"checks": g1, "status": _status(g1)},
        "gate_2_stage_a_preservation": {"checks": g2, "status": _status(g2)},
        "gate_3_stage_b_improvement": {"checks": g3, "status": _status(g3)},
        "gate_4_construction_strategy_preservation": {"checks": g4, "status": _status(g4)},
        "gate_5_educational_output_safety": {"checks": g5, "status": _status(g5)},
        "gate_6_model2_integrity": {"checks": g6, "status": _status(g6)},
        "gate_7_windows_runtime": {"checks": g7, "status": g7_status},
        "gate_8_linux_runtime": {"checks": g8, "status": _status(g8)},
        "gate_9_resource_safety": {"checks": g9, "status": _status(g9)},
        "gate_10_regression_reproducibility": {"checks": g10, "status": _status(g10), "status_excluding_archive": _status(g10_pre_archive)},
        "gate_11_product_integration_boundaries": {"checks": g11, "status": _status(g11)},
    }
    S = {k: v["status"] == "PASS" for k, v in gates.items()}

    # ── Verdicts (§13) ───────────────────────────────────────────────────────
    v: list[str] = []
    if reconciliation.get("reconciled") is True:
        v.append("CICESQ_EVIDENCE_RECONCILED")
    if root_cause.get("verified") is True:
        v.append("STAGE_B_ROOT_CAUSE_VERIFIED")
    gain = S["gate_3_stage_b_improvement"] and S["gate_4_construction_strategy_preservation"] and S["gate_2_stage_a_preservation"]
    if gain:
        v += ["ADAPTIVE_CONTINUATION_SEARCH_GAIN_VERIFIED", "STAGE_B_SEARCH_EFFICIENCY_IMPROVED"]
    else:
        v.append("NO_REPRODUCIBLE_CONTINUATION_GAIN")
    if S["gate_2_stage_a_preservation"]:
        v.append("FIRST_PLAN_CAPABILITY_PRESERVED")
    if g6["frozen_rel98_checksum"] and g6["no_checkpoint_replacement"]:
        v += ["FROZEN_REL98_PRESERVED", "NO_ADDITIONAL_TRAINING_REQUIRED"]
    if S["gate_4_construction_strategy_preservation"]:
        v.append("MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED")
    if S["gate_5_educational_output_safety"]:
        v.append("SS2_STUDENT_PROJECTION_VERIFIED")
    if g1["all_plan_independent_replay"]:
        v.append("FULL_PLAN_REPLAY_VERIFIED")
    if g10["full_development_regression"]:
        v.append("FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS")
    if g10["historical_freeze"]:
        v.append("HISTORICAL_FREEZE_SUBJECTS_VERIFIED")
    if g7_status == "PASS":
        v.append("WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED")
    elif g7_status == "PENDING_IDLE_HOST":
        v.append("WINDOWS_IDLE_HOST_QUALIFICATION_PENDING")
    if S["gate_8_linux_runtime"]:
        v.append("LINUX_4C4G_QUALIFIED")
    runtime_closed = S["gate_8_linux_runtime"] and g7_status == "PASS"
    if runtime_closed and gain:
        v.append("STAGE_B_LATENCY_REGRESSION_CLOSED")
    if not runtime_closed:
        v.append("RUNTIME_NON_INFERIORITY_INCONCLUSIVE")
    if not S["gate_8_linux_runtime"] and lin.get("platform") == "linux":
        v.append("RUNTIME_LATENCY_REGRESSION_REMAINS")
    if integration.get("HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER") is True:
        v.append("HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER")
    if integration.get("SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED") is True:
        v.append("SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED")

    stable_ready = all(S[k] for k in ("gate_1_mathematical_correctness", "gate_2_stage_a_preservation", "gate_4_construction_strategy_preservation",
                                      "gate_5_educational_output_safety", "gate_6_model2_integrity", "gate_10_regression_reproducibility",
                                      "gate_11_product_integration_boundaries"))
    standalone_runtime = runtime_closed and S["gate_9_resource_safety"]
    if stable_ready:
        v += ["SS2_STABLE_DEVELOPMENT_BASELINE_READY", "SS2_INTEGRATION_HANDOFF_READY"]
    if standalone_runtime:
        v.append("SS2_STANDALONE_RUNTIME_QUALIFIED")
    if stable_ready and standalone_runtime and gain:
        v.append("SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION")
    assert all(x in ALLOWED_VERDICTS for x in v)

    new_candidate_adopted = stable_ready and gain
    return {
        "gates": gates,
        "verdicts": v,
        "flags": {
            "stage_b_candidate_adopted_as_stable_baseline": new_candidate_adopted,
            "stable_baseline_if_not_adopted": None if new_candidate_adopted else "CICESQ RC (optimized-s2-deep-prereq-certified + unified_rel98_consolidated)",
            "SS2_STABLE_DEVELOPMENT_BASELINE_READY": stable_ready,
            "SS2_STANDALONE_RUNTIME_QUALIFIED": standalone_runtime,
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
        },
    }
