# -*- coding: utf-8 -*-
"""Executable FAIL-CLOSED acceptance gates A-H for CIRC."""
from __future__ import annotations

import json
import pathlib
from typing import Any

FORBIDDEN_PATH_TOKENS = tuple(
    prefix + suffix
    for prefix in ("D:", "C:")
    for suffix in ("\\Documents", "/Documents", "\\Users", "/Users", "\\tmp", "/tmp")
)

EXPECTED_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
EXPECTED_OP_CONTRACT_V2 = "be5d09cbf387319c"


def scan_path_leaks(run_dir: pathlib.Path, extra_files: list[pathlib.Path] | None = None) -> list[str]:
    """Scan all text/json/md/py files under run_dir and listed files for machine-specific path tokens."""
    leaks: list[str] = []
    targets: list[pathlib.Path] = []
    for p in sorted(run_dir.rglob("*")):
        if not p.is_file() or "__pycache__" in p.parts:
            continue
        if p.suffix.lower() in {".json", ".md", ".py", ".txt", ".yaml", ".yml"}:
            targets.append(p)
    if extra_files:
        targets.extend(extra_files)
    for p in targets:
        try:
            txt = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for tok in FORBIDDEN_PATH_TOKENS:
            if tok in txt:
                rel = p.name
                try:
                    rel = str(p.relative_to(run_dir.parents[4]))
                except Exception:
                    pass
                leaks.append(f"{rel} contains forbidden path token {tok!r}")
                break
    return leaks


def _read_opt(p: pathlib.Path) -> dict[str, Any] | None:
    if not p.exists():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def load_run_bundle(run_dir: pathlib.Path, repo_root: pathlib.Path) -> dict[str, Any]:
    """Load all CIRC receipts from disk for gate evaluation."""
    cycle5_specs = [
        "SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md",
        "CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md",
        "STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md",
        "COORDINATED_INTEGRATION_EXECUTION_PLAN.md",
        "INTEGRATED_QUALIFICATION_PROTOCOL.json",
    ]
    circ_tests = [
        repo_root / "backend" / "tests" / "geometry" / fn
        for fn in (
            "test_circ_line_relation_domain.py",
            "test_circ_policy_call_budget.py",
            "test_circ_ss1_compatibility_hooks.py",
            "test_circ_cow_state_invariance.py",
            "test_circ_acceptance_gates.py",
        )
        if (repo_root / "backend" / "tests" / "geometry" / fn).exists()
    ]
    leaks = scan_path_leaks(run_dir, extra_files=circ_tests)
    return {
        "baseline_receipt": _read_opt(run_dir / "BASELINE_AND_OWNERSHIP_RECEIPT.json"),
        "sbrc_reconciliation": _read_opt(run_dir / "SBRC_EVIDENCE_RECONCILIATION.json"),
        "conflict_matrix": _read_opt(run_dir / "REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json"),
        "candidate_lock": _read_opt(run_dir / "manifests" / "CIRC_CANDIDATE_LOCK.json"),
        "m0_domain_report": _read_opt(run_dir / "M0_DOMAIN_VALIDATION_AND_RELIABILITY_REPORT.json"),
        "cow_receipt": _read_opt(run_dir / "cycle3" / "cow_identity_and_alloc_receipt.json"),
        "m2_determinism_report": _read_opt(run_dir / "MODEL2_OPERATIONAL_DETERMINISM_REPORT.json"),
        "ss1_compat_report": _read_opt(run_dir / "SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json"),
        "cycle5_specs_present": {name: (run_dir / name).exists() for name in cycle5_specs},
        "student_fixtures": _read_opt(run_dir / "cycle5" / "fixtures" / "student_http_projection_fixtures.json"),
        "fresh_corpus_manifest": _read_opt(run_dir / "manifests" / "FRESH_ADVERSARIAL_CORPUS_MANIFEST.json"),
        "fresh_adversarial_results": _read_opt(run_dir / "cycle6" / "FRESH_ADVERSARIAL_RELIABILITY_RESULTS.json"),
        "full_regression": _read_opt(run_dir / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json"),
        "runtime_qualification": _read_opt(run_dir / "FINAL_STANDALONE_RUNTIME_QUALIFICATION.json"),
        "archive_receipt": _read_opt(run_dir / "ARCHIVE_CLEAN_ROOM_RECEIPT.json"),
        "path_leaks": leaks,
        "boundary_flags": {
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
        },
    }


def evaluate_circ_gates(bundle: dict[str, Any], *, require_archive: bool = True, require_full_regression: bool = True) -> dict[str, Any]:
    """Evaluate CIRC Gates A-H purely from bundle facts without hardcoded PASS."""
    # Gate A: Baseline, SBRC Reconciliation, Ownership & Candidate Lock
    base = bundle.get("baseline_receipt") or {}
    reconc = bundle.get("sbrc_reconciliation") or {}
    mat = bundle.get("conflict_matrix") or {}
    lock = bundle.get("candidate_lock") or {}
    inv = lock.get("preserved_invariants") or {}
    integ = reconc.get("integrity") or {}
    rd_sums = integ.get("sbrc_run_dir_sha256sums") or {}
    ar_sums = integ.get("sbrc_archive_sha256sums") or {}
    gate_a_checks = {
        "baseline_receipt_valid": base.get("schema") == "circ-baseline-and-ownership-receipt/1",
        "sbrc_run_dir_checksums_clean": rd_sums.get("entries", 0) > 0 and rd_sums.get("mismatched") == 0 and rd_sums.get("missing") == 0,
        "sbrc_archive_checksums_clean": ar_sums.get("entries", 0) > 0 and ar_sums.get("mismatched") == 0 and ar_sums.get("missing") == 0,
        "sbrc_archive_checks_passed": (integ.get("sbrc_archive_report") or {}).get("all_checks_passed") is True,
        "no_main_dirty_overlap": mat.get("ss2_paths_overlapping_main_uncommitted") == [],
        "candidate_lock_present": lock.get("schema") == "circ-candidate-lock/1",
        "cache_version_166": str(inv.get("CACHE_VERSION", "")) == "166",
        "default_search_engine_optimized": inv.get("DEFAULT_SEARCH_ENGINE") == "optimized",
        "default_policy_v5_shipped": inv.get("DEFAULT_MODEL2_POLICY_PROFILE") == "v5_shipped",
        "operator_contract_hash_preserved": inv.get("operator_contract_hash_v2") == EXPECTED_OP_CONTRACT_V2,
        "rel98_sha256_preserved": inv.get("rel98_artifact_sha256") == EXPECTED_REL98_SHA256,
    }
    gate_a_pass = all(gate_a_checks.values())

    # Gate B: M0 Domain Validation (EXPOSURE-SBRC-1) & CoW Zero-Behavior-Change Invariance
    m0 = bundle.get("m0_domain_report") or {}
    cow = bundle.get("cow_receipt") or {}
    m0_verdicts = set(m0.get("verdicts") or [])
    parity_424 = cow.get("identity_parity_424x4") or {}
    gate_b_checks = {
        "exposure_sbrc_1_remediated": "EXPOSURE_SBRC_1_REMEDIATED" in m0_verdicts,
        "m0_domain_verified": "M0_DOMAIN_VALIDATION_RELIABILITY_VERIFIED" in m0_verdicts,
        "sbrc_scoring_unchanged": m0.get("sbrc_scoring_changed") is False,
        "cow_zero_behavior_change": cow.get("zero_behavior_change_verified") is True,
        "cow_all_4_arms_checked": len(parity_424) == 4 and all(
            v.get("verified_zero_diff_on_424_cases") is True for v in parity_424.values()
        ),
    }
    gate_b_pass = all(gate_b_checks.values())

    # Gate C: Model 2 Operational Determinism
    m2 = bundle.get("m2_determinism_report") or {}
    m2_verdicts = set(m2.get("verdicts") or [])
    gate_c_checks = {
        "m2_determinism_improved": "MODEL2_OPERATIONAL_DETERMINISM_IMPROVED" in m2_verdicts,
        "frozen_rel98_preserved": "FROZEN_REL98_PRESERVED" in m2_verdicts,
        "no_additional_training": "NO_ADDITIONAL_TRAINING_REQUIRED" in m2_verdicts,
    }
    gate_c_pass = all(gate_c_checks.values())

    # Gate D: SS1 Compatibility Hooks & Refusal Attribution
    ss1 = bundle.get("ss1_compat_report") or {}
    ss1_verdicts = set(ss1.get("verdicts") or [])
    hooks = ss1.get("hooks_reproduction_and_closure") or {}
    gate_d_checks = {
        "ss1_reconciled": "SS1_SS2_COMPATIBILITY_RECONCILED" in ss1_verdicts,
        "ss2_hooks_closed": "SS2_OWNED_CONSTRUCTION_HOOKS_CLOSED" in ss1_verdicts,
        "p7_d01_to_d04_present": all(k in hooks for k in ("P7_D01", "P7_D02", "P7_D03", "P7_D04")),
    }
    gate_d_pass = all(gate_d_checks.values())

    # Gate E: Cycle 5 Integration Specifications & Student HTTP Output Projection Fixtures
    specs_map = bundle.get("cycle5_specs_present") or {}
    sfx = bundle.get("student_fixtures") or {}
    neg_tamper = sfx.get("negative_tamper_checks") or []
    gate_e_checks = {
        "all_5_cycle5_specs_present": len(specs_map) == 5 and all(bool(v) for v in specs_map.values()),
        "student_projection_schema_v1": sfx.get("projection_schema_version") == "student-construction-bundle/1",
        "positive_fixtures_ge_6": int(sfx.get("positive_fixtures_count") or 0) >= 6,
        "all_positive_fixtures_valid": sfx.get("all_positive_fixtures_valid") is True,
        "negative_tamper_checks_ge_2": len(neg_tamper) >= 2,
        "all_negative_tamper_caught": bool(neg_tamper) and all(
            (item.get("audit") or {}).get("valid") is False for item in neg_tamper
        ),
    }
    gate_e_pass = all(gate_e_checks.values())

    # Gate F: Cycle 6 Fresh Adversarial Corpus & Full Regression Stability
    fman = bundle.get("fresh_corpus_manifest") or {}
    fadv = bundle.get("fresh_adversarial_results") or {}
    freg = bundle.get("full_regression") or {}
    gate_f_checks = {
        "fresh_corpus_zero_overlap": fman.get("zero_overlap_verified") is True,
        "fresh_corpus_sizes": int(fman.get("positive_cases") or 0) >= 20 and int(fman.get("negative_cases") or 0) >= 10,
        "adversarial_safety_clean": fadv.get("all_safety_invariants_clean") is True,
        "adversarial_candidate_verified": fadv.get("candidate_all_positives_verified_and_safe") is True,
    }
    if require_full_regression:
        sweep = freg.get("full_sweep") or {}
        hf = freg.get("historical_freeze") or {}
        ci = freg.get("cache_identity") or {}
        ts = freg.get("targeted_suites") or {}
        gate_f_checks.update(
            {
                "full_regression_verdict_pass": freg.get("verdict") == "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS",
                "historical_freeze_11_of_11": hf.get("all_passed") is True and int(hf.get("total") or 0) == 11,
                "cache_identity_verified": ci.get("verified") is True,
                "targeted_suites_passed": ts.get("passed_all") is True,
                "full_sweep_zero_failures": sweep.get("failed") == 0 and sweep.get("errors") == 0 and int(sweep.get("passed") or 0) > 0,
                "deselections_exactly_candidate166": sweep.get("deselections_exactly_candidate166") is True,
            }
        )
    gate_f_pass = all(gate_f_checks.values())

    # Gate G: Standalone Cross-Platform Confirmatory Runtime Qualification (Evaluated Honestly)
    rt = bundle.get("runtime_qualification") or {}
    env_val = rt.get("environment_validity") or {}
    pqual = rt.get("platform_qualification") or {}
    lin_checks = (pqual.get("linux_4c4g") or {}).get("checks") or {}
    win_checks = (pqual.get("windows") or {}).get("checks") or {}
    mp1_keys = (
        "mp1_primary_wall_p95_ci95_upper",
        "mp1_primary_net_p95_ci95_upper",
        "mp1_work_units_wall_p95_ci95_upper",
        "mp1_work_units_net_p95_ci95_upper",
    )
    gate_g1_mp1_closure = bool(lin_checks and win_checks) and all(
        (lin_checks.get(k) or {}).get("pass") is True and (win_checks.get(k) or {}).get("pass") is True
        for k in mp1_keys
    )
    gate_g_checks = {
        "mp1_first_plan_latency_closed_both_platforms": gate_g1_mp1_closure,
        "linux_4c4g_env_valid": env_val.get("linux_4c4g_valid") is True,
        "windows_idle_cpu_valid": env_val.get("windows_idle_cpu_valid") is True,
        "linux_all_checks_pass": (pqual.get("linux_4c4g") or {}).get("platform_pass") is True,
        "windows_all_checks_pass": (pqual.get("windows") or {}).get("platform_pass") is True,
        "standalone_runtime_verdict_pass": rt.get("all_gates_pass") is True,
    }
    gate_g_pass = all(gate_g_checks.values())

    # Gate H: Clean-Room Archive, Zero Path Leaks & Boundary Truthfulness Flags
    flags = bundle.get("boundary_flags") or {}
    arch = bundle.get("archive_receipt") or {}
    leaks = bundle.get("path_leaks") or []
    gate_h_checks = {
        "zero_machine_path_leaks": len(leaks) == 0,
        "flag_h1_not_measured": flags.get("INDEPENDENT_H1_VALIDATION") == "NOT_MEASURED",
        "flag_pedagogical_not_measured": flags.get("EXTERNAL_PEDAGOGICAL_VALIDATION") == "NOT_MEASURED",
        "flag_prod_verified_no": flags.get("PRODUCTION_DEPLOYMENT_VERIFIED") == "NO",
        "flag_integrated_qualified_false": flags.get("INTEGRATED_SYSTEM_QUALIFIED") is False,
        "flag_student_http_false": flags.get("INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED") is False,
    }
    if require_archive:
        gate_h_checks["archive_clean_room_verified"] = arch.get("all_checks_passed") is True
    gate_h_pass = all(gate_h_checks.values())

    gates = {
        "Gate_A_Baseline_Ownership_Lock": {"pass": gate_a_pass, "checks": gate_a_checks},
        "Gate_B_M0_Domain_And_CoW": {"pass": gate_b_pass, "checks": gate_b_checks},
        "Gate_C_Model2_Operational_Determinism": {"pass": gate_c_pass, "checks": gate_c_checks},
        "Gate_D_SS1_Compatibility_And_Attribution": {"pass": gate_d_pass, "checks": gate_d_checks},
        "Gate_E_Cycle5_Specs_And_Student_Projection": {"pass": gate_e_pass, "checks": gate_e_checks},
        "Gate_F_Fresh_Adversarial_And_Full_Regression": {"pass": gate_f_pass, "checks": gate_f_checks},
        "Gate_G_Standalone_Runtime_Qualification": {
            "pass": gate_g_pass,
            "mp1_latency_closure_pass": gate_g1_mp1_closure,
            "checks": gate_g_checks,
        },
        "Gate_H_Clean_Room_Archive_And_Truthfulness": {"pass": gate_h_pass, "checks": gate_h_checks},
    }
    return {
        "schema": "circ-acceptance-gates-evaluation/1",
        "gates": gates,
        "technical_closure_gates_a_to_f_pass": all(
            gates[k]["pass"]
            for k in (
                "Gate_A_Baseline_Ownership_Lock",
                "Gate_B_M0_Domain_And_CoW",
                "Gate_C_Model2_Operational_Determinism",
                "Gate_D_SS1_Compatibility_And_Attribution",
                "Gate_E_Cycle5_Specs_And_Student_Projection",
                "Gate_F_Fresh_Adversarial_And_Full_Regression",
            )
        ),
        "all_gates_a_to_h_pass": all(v["pass"] for v in gates.values()),
    }
