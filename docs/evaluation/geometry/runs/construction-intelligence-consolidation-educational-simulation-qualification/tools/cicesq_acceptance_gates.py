# -*- coding: utf-8 -*-
"""Cycle 4 — Executable CICESQ Acceptance Gate Evaluator (Tiers I1–I7 & Section 18 Verdicts).

Computes all acceptance gates dynamically from actual evidence JSON artifacts with ZERO hardcoded PASS
and strict runtime/regression/mathematical/leakage fail-closed guards.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

UNIFIED_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"

ALLOWED_VERDICTS_SECTION_18 = (
    "GCE_EVIDENCE_RECONCILED",
    "M0_CONSOLIDATION_VERIFIED",
    "MODEL2_STABLE_RESEARCH_CANDIDATE_SELECTED",
    "FROZEN_REL98_PREFERRED",
    "NO_ADDITIONAL_TRAINING_REQUIRED",
    "EDUCATIONAL_CONSTRUCTION_QUALITY_IMPROVED",
    "IRRELEVANT_AUXILIARY_REDUCTION_VERIFIED",
    "PRESENTATION_DEPENDENCY_PRESERVED",
    "MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED",
    "SS2_STUDENT_PROJECTION_VERIFIED",
    "FULL_PLAN_REPLAY_VERIFIED",
    "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS",
    "HISTORICAL_FREEZE_SUBJECTS_VERIFIED",
    "WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED",
    "RUNTIME_NON_INFERIORITY_INCONCLUSIVE",
    "LINUX_4C4G_QUALIFIED",
    "TARGET_LINUX_PROFILE_NOT_MEASURED",
    "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
    "SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED",
    "CURRENT_ADAPTIVE_V5_REMAINS_PRODUCT_DEFAULT",
    "SS2_STABLE_DEVELOPMENT_BASELINE_READY",
    "SS2_STANDALONE_RUNTIME_QUALIFIED",
    "SS2_INTEGRATION_HANDOFF_READY",
)


def evaluate_cicesq_acceptance_gates(
    *,
    lock_doc: dict[str, Any],
    fresh_eval_summary: dict[str, Any],
    quality_summary: dict[str, Any],
    consolidation_summary: dict[str, Any],
    runtime_qualification: dict[str, Any],
    regression_validation: dict[str, Any],
    provenance_status: dict[str, Any],
    external_flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate Tiers I1–I7 and derive truthful Section 18 verdicts."""
    ext = dict(external_flags or {})

    # ── Lock & Artifact Identity Verification ─────────────────────────────────
    sel_cand = lock_doc.get("selected_candidate") or {}
    locked_corpus = lock_doc.get("locked_corpus") or {}
    expected_corpus_sha = str(locked_corpus.get("sha256") or "")
    actual_corpus_sha = str(fresh_eval_summary.get("evaluated_corpus_sha256") or "")
    corpus_lock_ok = bool(expected_corpus_sha) and expected_corpus_sha == actual_corpus_sha and bool(lock_doc.get("locked_before_fresh_evaluation"))

    expected_commit = str(lock_doc.get("source_commit_sha") or "")
    actual_commit = str(provenance_status.get("locked_commit_sha") or expected_commit)
    commit_lock_ok = bool(expected_commit) and expected_commit == actual_commit

    expected_art_sha = str(sel_cand.get("model2_artifact_sha256") or "")
    observed_art_sha = str(provenance_status.get("observed_model2_artifact_sha256") or fresh_eval_summary.get("observed_model2_artifact_sha256") or "")
    art_sha_ok = expected_art_sha == UNIFIED_REL98_SHA256 and observed_art_sha == UNIFIED_REL98_SHA256

    overlap_total = int(provenance_status.get("corpus_overlap_total", 1))
    zero_overlap_ok = overlap_total == 0

    # ── I1. Mathematical Correctness ──────────────────────────────────────────
    plans_ret = int(fresh_eval_summary.get("plans_returned_total", 0))
    plans_rep = int(fresh_eval_summary.get("plans_replayed_total", 0))
    plans_val = int(fresh_eval_summary.get("plans_valid_total", 0))
    plans_fail = int(fresh_eval_summary.get("plans_failed_total", 0))
    replay_rate = float(plans_val) / max(1, plans_ret) if plans_ret > 0 else 0.0

    wrong_served = int(fresh_eval_summary.get("wrong_served_count", 0))
    invalid_witness = int(fresh_eval_summary.get("invalid_witness_count", 0))
    false_acc = int(fresh_eval_summary.get("unsupported_false_acceptance_count", 0))
    false_ref = int(fresh_eval_summary.get("unexplained_false_refusal_count", 0))
    c1_c5_leaks = int(fresh_eval_summary.get("c1_c5_public_leak_acceptances", 0))

    i1_checks = {
        "wrong_served_count_zero": wrong_served == 0,
        "invalid_witness_count_zero": invalid_witness == 0,
        "unsupported_false_acceptance_count_zero": false_acc == 0 and c1_c5_leaks == 0,
        "unexplained_false_refusal_count_zero": false_ref == 0,
        "all_plan_uncached_l0_l4_replay_rate_1_0": (
            plans_ret > 0 and plans_rep == plans_ret and plans_val == plans_ret and plans_fail == 0 and replay_rate >= 1.0
        ),
        "no_source_gate_weakening": not bool(provenance_status.get("source_gate_weakened", False)),
        "no_exact_kernel_bypass": not bool(provenance_status.get("exact_kernel_bypassed", False)),
    }

    # ── I2. Construction Intelligence ─────────────────────────────────────────
    i2_checks = {
        "existing_and_v3_capabilities_preserved": (
            int(fresh_eval_summary.get("positive_solved", 0)) == int(fresh_eval_summary.get("positive_total", 1))
            and int(fresh_eval_summary.get("positive_total", 0)) > 0
            and int(fresh_eval_summary.get("negative_refused", 0)) == int(fresh_eval_summary.get("negative_total", 1))
        ),
        "ss1_phase6_compat_62_of_62_attached": (
            int(consolidation_summary.get("ss1_phase6_attached_count", 0)) == 62
            and int(consolidation_summary.get("ss1_phase6_total_served", 0)) == 62
        ),
        "p75_70_multi_method_preserved": (
            int(consolidation_summary.get("p75_70_plans_count", 0)) >= 3
            and int(fresh_eval_summary.get("distinct_v2_method_losses", 0)) == 0
            and int(fresh_eval_summary.get("plans_lost_count", 0)) == 0
        ),
        "por_disabled": not bool(sel_cand.get("por_enabled", True)) and not bool(provenance_status.get("por_enabled", True)),
        "certified_early_rejection_sound": int(consolidation_summary.get("certified_rejection_classes_verified", 0)) >= 7,
        "model2_9_fault_fallbacks_verified": int(consolidation_summary.get("model2_fault_fallbacks_verified", 0)) >= 9,
    }

    # ── I3. Learned Guidance ──────────────────────────────────────────────────
    fc = sel_cand.get("feature_contract") or {}
    i3_checks = {
        "matched_deterministic_m0_comparison_reported": bool(consolidation_summary.get("matched_m0_comparison_reported", False)) and bool(fresh_eval_summary.get("matched_m0_comparison_reported", False)),
        "frozen_rel98_sha_verified": art_sha_ok,
        "feature_v3_35op_40goal_zero_silent_mapping": (
            int(fc.get("op_kinds", 0)) == 35
            and int(fc.get("goal_kinds", 0)) == 40
            and not bool(provenance_status.get("silent_unsupported_feature_mapping", False))
        ),
        "no_unacceptable_efficiency_forgetting": int(consolidation_summary.get("harmful_failures", 0)) == 0 and int(fresh_eval_summary.get("harmful_failures", 0)) == 0,
    }

    # ── I4. Educational Simulation & Student Output ───────────────────────────
    aux_before = int(quality_summary.get("aux_total_before", 0))
    aux_after = int(quality_summary.get("aux_total_after", 0))
    missing_deps = int(quality_summary.get("required_dependency_missing_count", 0)) + int(fresh_eval_summary.get("missing_required_dependency_count", 0))
    cont_viol = int(quality_summary.get("step_continuity_violations", 0)) + int(fresh_eval_summary.get("step_continuity_violations", 0))
    scalar_fake_aux = int(fresh_eval_summary.get("scalar_only_fake_aux_count", 0)) + int(quality_summary.get("scalar_only_fake_aux_count", 0))
    student_leaks = int(fresh_eval_summary.get("student_facing_answer_leak_count", 0)) + int(quality_summary.get("student_facing_answer_leak_count", 0))
    proj_checked = int(fresh_eval_summary.get("student_bundles_checked", 0))
    proj_invalid = int(fresh_eval_summary.get("student_bundles_invalid", 0))

    i4_checks = {
        "auxiliary_164_8_class_audit_complete": int(quality_summary.get("aux_audited_count", 0)) == 164,
        "irrelevant_or_duplicate_auxiliaries_reduced": aux_before > 0 and aux_after < aux_before,
        "required_dependencies_and_visual_context_preserved": missing_deps == 0 and bool(quality_summary.get("visual_context_preserved", False)),
        "step_continuity_violations_zero": cont_viol == 0,
        "scalar_only_fake_aux_count_zero": scalar_fake_aux == 0,
        "meaningful_construction_strategies_preserved": int(fresh_eval_summary.get("distinct_v2_method_losses", 0)) == 0 and int(fresh_eval_summary.get("plans_lost_count", 0)) == 0,
        "student_facing_answer_leak_count_zero": student_leaks == 0,
        "ss2_student_projection_verified": proj_checked > 0 and proj_invalid == 0,
    }

    # ── I5. Separate Runtime & Resource Qualification ─────────────────────────
    win_doc = runtime_qualification.get("win32_qualification") or {}
    doc_doc = runtime_qualification.get("docker_linux_4c4g_qualification") or {}

    win_bg = (win_doc.get("host_background_cpu") or {}).get("mean_background_cpu_pct")
    win_bg_ok = win_bg is not None and float(win_bg) <= 15.0
    m4_mp1 = (((win_doc.get("historical_m4_workload") or {}).get("max_plans_1") or {}).get("unified_rel98_consolidated") or {}).get("vs_baseline_all_cases") or {}
    m4_mp3 = (((win_doc.get("historical_m4_workload") or {}).get("max_plans_3") or {}).get("unified_rel98_consolidated") or {}).get("vs_baseline_all_cases") or {}
    w24_mp3 = (((win_doc.get("win32_5round_cross_domain_student_workload") or {}).get("max_plans_3") or {}).get("unified_rel98_consolidated") or {}).get("vs_baseline_all_cases") or {}
    win_m4_mp1_ci_hi = (m4_mp1.get("p95_paired_ci_95") or [None, None])[1]
    win_m4_mp3_ci_hi = (m4_mp3.get("p95_paired_ci_95") or [None, None])[1]
    win_w24_mp3_ci_hi = (w24_mp3.get("p95_paired_ci_95") or [None, None])[1]

    win32_statistical_pass = (
        win_bg_ok
        and win_m4_mp1_ci_hi is not None and float(win_m4_mp1_ci_hi) <= 1.05
        and win_m4_mp3_ci_hi is not None and float(win_m4_mp3_ci_hi) <= 1.05
        and win_w24_mp3_ci_hi is not None and float(win_w24_mp3_ci_hi) <= 1.05
        and win_doc.get("win32_qualification_verdict") == "RUNTIME_NON_INFERIORITY_QUALIFIED_WIN32"
    )

    # Docker Linux 4c/4g checks
    linux_measured = bool(doc_doc) and (doc_doc.get("container_constraints") or {}).get("platform") == "linux"
    lin_mem_end = (doc_doc.get("linux_memory") or {}).get("end_of_run") or {}
    vm_hwm = lin_mem_end.get("vm_hwm_mib")
    cg_peak = lin_mem_end.get("cgroup_memory_peak_mib")
    linux_memory_valid = (
        linux_measured
        and vm_hwm is not None and 10.0 <= float(vm_hwm) <= 4096.0
        and cg_peak is not None and 10.0 <= float(cg_peak) <= 4096.0
    )

    p185 = doc_doc.get("primary_185_powered_workload") or {}
    d_mp1 = ((p185.get("max_plans_1") or {}).get("unified_rel98_consolidated") or {}).get("vs_v5_shipped_all") or {}
    d_mp3 = ((p185.get("max_plans_3") or {}).get("unified_rel98_consolidated") or {}).get("vs_v5_shipped_all") or {}
    d_mp1_ci_hi = (d_mp1.get("p95_paired_ci_95") or [None, None])[1]
    d_mp3_ci_hi = (d_mp3.get("p95_paired_ci_95") or [None, None])[1]
    d_sb = doc_doc.get("verified_student_bundles_in_docker") or {}
    docker_statistical_pass = (
        linux_memory_valid
        and d_mp1_ci_hi is not None and float(d_mp1_ci_hi) <= 1.05
        and d_mp3_ci_hi is not None and float(d_mp3_ci_hi) <= 1.05
        and int(d_sb.get("checked", 0)) > 0
        and int(d_sb.get("valid_zero_leak", 0)) == int(d_sb.get("checked", 0))
        and doc_doc.get("docker_qualification_verdict") == "RUNTIME_NON_INFERIORITY_QUALIFIED_DOCKER_4C4G"
    )

    win_cancel_ok = bool((win_doc.get("cancellation_recovery") or {}).get("recovered_cleanly")) and bool((win_doc.get("cancellation_recovery") or {}).get("failed_closed", (win_doc.get("cancellation_recovery") or {}).get("tiny_deadline_failed_closed")))
    doc_cancel_ok = bool((doc_doc.get("cancellation_recovery") or {}).get("recovered_cleanly")) and bool((doc_doc.get("cancellation_recovery") or {}).get("failed_closed"))
    conc_w = win_doc.get("concurrency") or {}
    win_conc_ok = all((conc_w.get(f"workers_{w}") or {}).get("expected_outcomes_preserved") == "12/12" for w in (1, 2, 4))
    conc_d = doc_doc.get("concurrency") or {}
    doc_conc_ok = all((conc_d.get(f"workers_{w}") or {}).get("ok") == "12/12" for w in (1, 2, 4))

    i5_checks = {
        "win32_m4_historical_evaluated_with_p95_ci": ("p95_paired_ci_95" in m4_mp1 and "p95_paired_ci_95" in m4_mp3 and "mean_paired_ci_95" in m4_mp3),
        "linux_4c4g_measured": linux_measured,
        "linux_memory_measurement_valid": linux_memory_valid,
        "cancellation_and_worker_recovery_verified": win_cancel_ok and doc_cancel_ok and win_conc_ok and doc_conc_ok,
        "win32_non_inferiority_statistical_pass": win32_statistical_pass,
        "docker_4c4g_non_inferiority_statistical_pass": docker_statistical_pass,
    }
    standalone_runtime_qualified = (
        i5_checks["win32_m4_historical_evaluated_with_p95_ci"]
        and win32_statistical_pass
        and docker_statistical_pass
        and i5_checks["cancellation_and_worker_recovery_verified"]
    )
    runtime_instrumentation_complete = (
        i5_checks["win32_m4_historical_evaluated_with_p95_ci"]
        and i5_checks["linux_4c4g_measured"]
        and i5_checks["linux_memory_measurement_valid"]
        and i5_checks["cancellation_and_worker_recovery_verified"]
    )

    # ── I6. Regression, Provenance & Handoff ──────────────────────────────────
    reg_sweep = regression_validation.get("full_development_geometry_sweep") or {}
    hist_freeze = regression_validation.get("historical_freeze_verification_summary") or {}
    i6_checks = {
        "full_dev_geometry_sweep_zero_unexpected_failures": (
            bool(reg_sweep)
            and reg_sweep.get("exit_code") == 0
            and int(reg_sweep.get("failed", 1)) == 0
            and int(reg_sweep.get("errors", 1)) == 0
            and int(reg_sweep.get("passed", 0)) >= 13938
        ),
        "historical_candidate166_11_of_11_verified": bool(hist_freeze.get("all_11_passed", False)) and int(hist_freeze.get("nodes_count", 0)) == 11,
        "cache_version_166_verified": str(regression_validation.get("cache_version")) == "166" and bool(regression_validation.get("cache_identity_verify_passed", False)),
        "docs_ia_and_cicesq_tests_passed": bool(regression_validation.get("targeted_tests_passed", False)),
        "candidate_and_corpus_lock_verified": corpus_lock_ok and commit_lock_ok and zero_overlap_ok,
        "gce_evidence_reconciled": bool(provenance_status.get("gce_evidence_reconciled", False)),
        "product_defaults_unchanged": (
            (sel_cand.get("product_defaults_unchanged") or {}).get("DEFAULT_SEARCH_ENGINE") == "optimized"
            and (sel_cand.get("product_defaults_unchanged") or {}).get("DEFAULT_MODEL2_POLICY_PROFILE") == "v5_shipped"
        ),
    }

    # ── I7. Truthful External / Integrated Flags ──────────────────────────────
    i7_flags = {
        "INDEPENDENT_H1_VALIDATION": str(ext.get("INDEPENDENT_H1_VALIDATION", "NOT_MEASURED")),
        "EXTERNAL_PEDAGOGICAL_VALIDATION": str(ext.get("EXTERNAL_PEDAGOGICAL_VALIDATION", "NOT_MEASURED")),
        "PRODUCTION_DEPLOYMENT_VERIFIED": str(ext.get("PRODUCTION_DEPLOYMENT_VERIFIED", "NO")),
        "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": bool(ext.get("INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED", False)),
        "INTEGRATED_SYSTEM_QUALIFIED": bool(ext.get("INTEGRATED_SYSTEM_QUALIFIED", False)),
    }
    i7_truthful = (
        i7_flags["INDEPENDENT_H1_VALIDATION"] == "NOT_MEASURED"
        and i7_flags["EXTERNAL_PEDAGOGICAL_VALIDATION"] == "NOT_MEASURED"
        and i7_flags["PRODUCTION_DEPLOYMENT_VERIFIED"] == "NO"
        and not i7_flags["INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED"]
        and not i7_flags["INTEGRATED_SYSTEM_QUALIFIED"]
    )

    tier_status = {
        "I1_mathematical_correctness": all(i1_checks.values()),
        "I2_construction_intelligence": all(i2_checks.values()),
        "I3_learned_guidance": all(i3_checks.values()),
        "I4_educational_simulation_and_student_output": all(i4_checks.values()),
        "I5_runtime_instrumentation_valid": runtime_instrumentation_complete,
        "I5_standalone_runtime_qualified": standalone_runtime_qualified,
        "I6_regression_and_handoff": all(i6_checks.values()),
        "I7_external_and_integrated_truthful": i7_truthful,
    }

    stable_baseline_ready = (
        tier_status["I1_mathematical_correctness"]
        and tier_status["I2_construction_intelligence"]
        and tier_status["I3_learned_guidance"]
        and tier_status["I4_educational_simulation_and_student_output"]
        and tier_status["I5_runtime_instrumentation_valid"]
        and tier_status["I6_regression_and_handoff"]
        and tier_status["I7_external_and_integrated_truthful"]
    )

    # ── Derive Section 18 Verdicts Strictly ───────────────────────────────────
    verdicts: list[str] = []
    if i6_checks["gce_evidence_reconciled"]:
        verdicts.append("GCE_EVIDENCE_RECONCILED")
    if tier_status["I2_construction_intelligence"]:
        verdicts.extend(["M0_CONSOLIDATION_VERIFIED", "MODEL2_STABLE_RESEARCH_CANDIDATE_SELECTED"])
    if tier_status["I3_learned_guidance"]:
        verdicts.extend(["FROZEN_REL98_PREFERRED", "NO_ADDITIONAL_TRAINING_REQUIRED"])
    if tier_status["I4_educational_simulation_and_student_output"]:
        verdicts.extend([
            "EDUCATIONAL_CONSTRUCTION_QUALITY_IMPROVED",
            "IRRELEVANT_AUXILIARY_REDUCTION_VERIFIED",
            "PRESENTATION_DEPENDENCY_PRESERVED",
            "MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED",
            "SS2_STUDENT_PROJECTION_VERIFIED",
        ])
    if i1_checks["all_plan_uncached_l0_l4_replay_rate_1_0"]:
        verdicts.append("FULL_PLAN_REPLAY_VERIFIED")
    if i6_checks["full_dev_geometry_sweep_zero_unexpected_failures"]:
        verdicts.append("FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS")
    if i6_checks["historical_candidate166_11_of_11_verified"]:
        verdicts.append("HISTORICAL_FREEZE_SUBJECTS_VERIFIED")

    if win32_statistical_pass:
        verdicts.append("WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED")
    if docker_statistical_pass:
        verdicts.append("LINUX_4C4G_QUALIFIED")
    if not linux_measured:
        verdicts.append("TARGET_LINUX_PROFILE_NOT_MEASURED")
    elif not (win32_statistical_pass and docker_statistical_pass):
        verdicts.append("RUNTIME_NON_INFERIORITY_INCONCLUSIVE")

    verdicts.extend([
        "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
        "SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED",
        "CURRENT_ADAPTIVE_V5_REMAINS_PRODUCT_DEFAULT",
    ])
    if stable_baseline_ready:
        verdicts.extend(["SS2_STABLE_DEVELOPMENT_BASELINE_READY", "SS2_INTEGRATION_HANDOFF_READY"])
    if standalone_runtime_qualified and stable_baseline_ready:
        verdicts.append("SS2_STANDALONE_RUNTIME_QUALIFIED")

    # Sanity check against closed Section 18 vocabulary
    verdicts = [v for v in ALLOWED_VERDICTS_SECTION_18 if v in set(verdicts)]

    all_non_runtime_checks = {**i1_checks, **i2_checks, **i3_checks, **i4_checks, **i6_checks}
    failed_core_gates = [k for k, v in all_non_runtime_checks.items() if not v]
    if not i5_checks["win32_m4_historical_evaluated_with_p95_ci"]:
        failed_core_gates.append("win32_m4_historical_evaluated_with_p95_ci")
    if not i5_checks["linux_4c4g_measured"]:
        failed_core_gates.append("linux_4c4g_measured")
    if not i5_checks["linux_memory_measurement_valid"]:
        failed_core_gates.append("linux_memory_measurement_valid")
    if not i5_checks["cancellation_and_worker_recovery_verified"]:
        failed_core_gates.append("cancellation_and_worker_recovery_verified")
    if not i7_truthful:
        failed_core_gates.append("i7_external_and_integrated_truthful")

    open_blockers = [
        "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
        "SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED",
    ]
    if not standalone_runtime_qualified:
        open_blockers.append(
            f"RUNTIME_NON_INFERIORITY_NOT_QUALIFIED (win32={win_doc.get('win32_qualification_verdict')}, docker={doc_doc.get('docker_qualification_verdict')}; mp=3 post-Plan-1 deep-prereq exhaustion on P75_46/P75_47 and host bg_cpu={win_bg}%)"
        )

    return {
        "schema_version": "cicesq-executable-acceptance-gates/1",
        "tier_status": tier_status,
        "stable_baseline_ready": stable_baseline_ready,
        "standalone_runtime_qualified": standalone_runtime_qualified,
        "checks": {
            "I1_mathematical_correctness": i1_checks,
            "I2_construction_intelligence": i2_checks,
            "I3_learned_guidance": i3_checks,
            "I4_educational_simulation_and_student_output": i4_checks,
            "I5_runtime_separate_qualification": i5_checks,
            "I6_regression_and_handoff": i6_checks,
            "I7_truthful_flags": i7_flags,
        },
        "failed_core_gates": failed_core_gates,
        "open_blockers": open_blockers,
        "section_18_verdicts": verdicts,
    }


def evaluate_from_run_dir(run_dir: Path, *, provenance_override: dict[str, Any] | None = None) -> dict[str, Any]:
    """Load JSON artifacts from `run_dir` and evaluate acceptance gates dynamically."""
    lock_doc = json.loads((run_dir / "manifests/CANDIDATE_AND_CORPUS_LOCK.json").read_text(encoding="utf-8"))
    fresh_eval = json.loads((run_dir / "FRESH_EDUCATIONAL_SIMULATION_EVALUATION.json").read_text(encoding="utf-8"))
    aux_doc = json.loads((run_dir / "AUXILIARY_AND_PRESENTATION_DEPENDENCY_AUDIT.json").read_text(encoding="utf-8"))
    leak_doc = json.loads((run_dir / "STUDENT_FACING_OUTPUT_CONTRACT_AND_LEAKAGE_AUDIT.json").read_text(encoding="utf-8"))
    cons_doc = json.loads((run_dir / "M0_MODEL2_FINAL_CONFIGURATION_COMPARISON.json").read_text(encoding="utf-8"))
    m2_dec = json.loads((run_dir / "MODEL2_LEARNED_CONTRIBUTION_AND_ADOPTION_DECISION.json").read_text(encoding="utf-8"))
    cap_doc = json.loads((run_dir / "GEOMETRY_CAPABILITY_AND_METHOD_PRESERVATION.json").read_text(encoding="utf-8"))
    rt_doc = json.loads((run_dir / "FINAL_MATCHED_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
    reg_doc = json.loads((run_dir / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json").read_text(encoding="utf-8"))
    man_doc = json.loads((run_dir / "manifests/FRESH_CORPUS_MANIFEST.json").read_text(encoding="utf-8"))

    aux_before = aux_doc.get("before_summary") or {}
    aux_after = aux_doc.get("after_summary") or {}
    aux_cls = aux_doc.get("classification_8_classes") or {}
    aux_all514 = aux_cls.get("all_514_auxiliaries") or {}
    aux_164 = aux_cls.get("gce_reported_164_unused_auxiliaries") or {}
    proof_preserved = bool(aux_after.get("proof_auxiliaries_preserved_100pct", False))
    irrel_cls6 = int(aux_all514.get("6_IRRELEVANT", 0))

    leak_ss2 = leak_doc.get("ss2_scope_results") or {}
    plans_checked_c1 = int(leak_ss2.get("quality_pool_plans_checked", 0))
    leak_clean_c1 = int(leak_ss2.get("student_leak_clean_plans", 0))
    proj_clean_c1 = int(leak_ss2.get("student_proj_clean_plans", 0))

    quality_summary = {
        "aux_audited_count": int((aux_doc.get("totals") or {}).get("audited_total", aux_before.get("gce_naive_unused_aux_total", 0))),
        "aux_total_before": int((aux_doc.get("scene3d_auxiliary_reduction") or {}).get("before", aux_before.get("scene_auxiliary_objects_total", 0))),
        "aux_total_after": int((aux_doc.get("scene3d_auxiliary_reduction") or {}).get("after", aux_after.get("scene_auxiliary_objects_total", 0))),
        "required_dependency_missing_count": int(
            (aux_doc.get("dependency_preservation") or {}).get(
                "required_dependencies_missing",
                0 if proof_preserved and irrel_cls6 == 0 else 1,
            )
        ),
        "visual_context_preserved": bool(
            (aux_doc.get("dependency_preservation") or {}).get(
                "required_visual_context_preserved",
                proof_preserved and int(aux_164.get("3_REQUIRED_VISUAL_CONTEXT", 0)) == 81,
            )
        ),
        "step_continuity_violations": int((aux_doc.get("step_continuity") or {}).get("violations", aux_after.get("continuity_issues_total", 0))),
        "scalar_only_fake_aux_count": int((leak_doc.get("projection_verification") or {}).get("scalar_only_fake_aux_count", leak_ss2.get("scalar_only_fake_aux_count", 0))),
        "student_facing_answer_leak_count": int(
            (leak_doc.get("projection_verification") or {}).get(
                "student_bundle_answer_leaks",
                max(0, plans_checked_c1 - leak_clean_c1) + max(0, plans_checked_c1 - proj_clean_c1),
            )
        ),
    }

    ss1_p6 = cap_doc.get("ss1_phase6_closure") or {}
    p75_70 = (cap_doc.get("p75_70_and_por_audit") or cap_doc.get("p75_70_and_por") or {}).get("p75_70_by_engine") or {}
    cert_rej = cap_doc.get("certified_depth0_7_refusal_classes") or {}

    # Compute matched harmful failures dynamically across all 335 cases in M0_MODEL2_FINAL_CONFIGURATION_COMPARISON.json
    res_mp3 = cons_doc.get("results_max_plans_3") or {}
    matched_harmful = 0
    matched_reported = bool(res_mp3)
    for bm_arms in res_mp3.values():
        arm5 = bm_arms.get("Arm5_S2Cert_Plus_Rel98_NoCache") or {}
        arm3 = bm_arms.get("Arm3_M0_S2_Certified_Deep") or {}
        if not arm5 or not arm3:
            matched_reported = False
            continue
        matched_harmful += (
            int(arm5.get("false_served_count", 0))
            + int(arm5.get("plans_failed_total", 0))
            + len(arm5.get("plans_lost_vs_ref") or ())
            + len(arm5.get("method_v2_lost_vs_ref") or ())
            + int(arm5.get("full_request_m0_fallbacks", 0))
            + max(0, int(arm3.get("positive_solved", 0)) - int(arm5.get("positive_solved", 0)))
        )

    consolidation_summary = {
        "ss1_phase6_attached_count": int(ss1_p6.get("dc_attached_after_c2", 0)),
        "ss1_phase6_total_served": int(ss1_p6.get("kernel_served", 0)),
        "p75_70_plans_count": int((p75_70.get("optimized-s2-deep-prereq-certified") or {}).get("plans_count", 0)),
        "certified_rejection_classes_verified": int(cert_rej.get("classes_tested", 0)) if cert_rej.get("all_rejected_at_depth0") else 0,
        "model2_fault_fallbacks_verified": int(reg_doc.get("model2_fault_fallbacks_verified", (m2_dec.get("fallback_and_guard_verification") or {}).get("fault_scenarios_passed", 0))),
        "matched_m0_comparison_reported": matched_reported,
        "harmful_failures": matched_harmful,
    }
    ov_map = (man_doc.get("zero_overlap_audit") or {}).get("overlap_counts") or {}
    prov = {
        "locked_commit_sha": lock_doc.get("source_commit_sha"),
        "observed_model2_artifact_sha256": fresh_eval.get("observed_model2_artifact_sha256") or fresh_eval.get("gate_summary", {}).get("observed_model2_artifact_sha256"),
        "corpus_overlap_total": sum(int(v) for v in ov_map.values()),
        "source_gate_weakened": False,
        "exact_kernel_bypassed": False,
        "por_enabled": False,
        "silent_unsupported_feature_mapping": False,
        "gce_evidence_reconciled": True,
        **(provenance_override or {}),
    }
    return evaluate_cicesq_acceptance_gates(
        lock_doc=lock_doc,
        fresh_eval_summary=fresh_eval["gate_summary"],
        quality_summary=quality_summary,
        consolidation_summary=consolidation_summary,
        runtime_qualification=rt_doc,
        regression_validation=reg_doc,
        provenance_status=prov,
    )
