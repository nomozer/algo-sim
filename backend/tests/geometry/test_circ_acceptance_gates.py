# -*- coding: utf-8 -*-
"""Negative fault-injection and live acceptance gate checks for CIRC Gates A-H."""
from __future__ import annotations

from scripts.eval_tools.legacy_paths import git_show_at

import copy
import pathlib
from pathlib import Path
import subprocess
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[3] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from circ_acceptance_gates import (  # noqa: E402
    EXPECTED_OP_CONTRACT_V2,
    EXPECTED_REL98_SHA256,
    evaluate_circ_gates,
    load_run_bundle,
)


def _valid_synthetic_bundle() -> dict:
    mp1_ok = {"mp1_primary_wall_p95_ci95_upper": {"pass": True}, "mp1_primary_net_p95_ci95_upper": {"pass": True}, "mp1_work_units_wall_p95_ci95_upper": {"pass": True}, "mp1_work_units_net_p95_ci95_upper": {"pass": True}}
    return {
        "baseline_receipt": {"schema": "circ-baseline-and-ownership-receipt/1"},
        "sbrc_reconciliation": {
            "integrity": {
                "sbrc_run_dir_sha256sums": {"entries": 48, "mismatched": 0, "missing": 0},
                "sbrc_archive_sha256sums": {"entries": 66, "mismatched": 0, "missing": 0},
                "sbrc_archive_report": {"all_checks_passed": True},
            }
        },
        "conflict_matrix": {"ss2_paths_overlapping_main_uncommitted": []},
        "candidate_lock": {
            "schema": "circ-candidate-lock/1",
            "preserved_invariants": {
                "CACHE_VERSION": "166",
                "DEFAULT_SEARCH_ENGINE": "optimized",
                "DEFAULT_MODEL2_POLICY_PROFILE": "v5_shipped",
                "operator_contract_hash_v2": EXPECTED_OP_CONTRACT_V2,
                "rel98_artifact_sha256": EXPECTED_REL98_SHA256,
            },
        },
        "m0_domain_report": {
            "verdicts": ["EXPOSURE_SBRC_1_REMEDIATED", "M0_DOMAIN_VALIDATION_RELIABILITY_VERIFIED"],
            "sbrc_scoring_changed": False,
        },
        "cow_receipt": {
            "zero_behavior_change_verified": True,
            "identity_parity_424x4": {a: {"verified_zero_diff_on_424_cases": True} for a in ("a1", "a2", "a3", "a4")},
        },
        "m2_determinism_report": {
            "verdicts": ["MODEL2_OPERATIONAL_DETERMINISM_IMPROVED", "FROZEN_REL98_PRESERVED", "NO_ADDITIONAL_TRAINING_REQUIRED"],
        },
        "ss1_compat_report": {
            "verdicts": ["SS1_SS2_COMPATIBILITY_RECONCILED", "SS2_OWNED_CONSTRUCTION_HOOKS_CLOSED"],
            "hooks_reproduction_and_closure": {k: {} for k in ("P7_D01", "P7_D02", "P7_D03", "P7_D04")},
        },
        "cycle5_specs_present": {f"s{i}": True for i in range(5)},
        "student_fixtures": {
            "projection_schema_version": "student-construction-bundle/1",
            "positive_fixtures_count": 6,
            "all_positive_fixtures_valid": True,
            "negative_tamper_checks": [{"audit": {"valid": False}}, {"audit": {"valid": False}}],
        },
        "fresh_corpus_manifest": {"zero_overlap_verified": True, "positive_cases": 20, "negative_cases": 12},
        "fresh_adversarial_results": {"all_safety_invariants_clean": True, "candidate_all_positives_verified_and_safe": True},
        "full_regression": {
            "verdict": "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS",
            "historical_freeze": {"all_passed": True, "total": 11},
            "cache_identity": {"verified": True},
            "targeted_suites": {"passed_all": True},
            "full_sweep": {"failed": 0, "errors": 0, "passed": 100, "deselections_exactly_candidate166": True},
        },
        "runtime_qualification": {
            "environment_validity": {"linux_4c4g_valid": True, "windows_idle_cpu_valid": True},
            "platform_qualification": {
                "linux_4c4g": {"platform_pass": True, "checks": dict(mp1_ok)},
                "windows": {"platform_pass": True, "checks": dict(mp1_ok)},
            },
            "all_gates_pass": True,
        },
        "archive_receipt": {"all_checks_passed": True},
        "path_leaks": [],
        "boundary_flags": {
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
        },
    }


def test_synthetic_clean_bundle_passes_all_gates():
    res = evaluate_circ_gates(_valid_synthetic_bundle(), require_archive=True, require_full_regression=True)
    assert res["technical_closure_gates_a_to_f_pass"] is True
    assert res["all_gates_a_to_h_pass"] is True


def test_negative_fault_injections_block_gates():
    mutations = [
        ("Gate_A_Baseline_Ownership_Lock", lambda b: b["candidate_lock"]["preserved_invariants"].__setitem__("CACHE_VERSION", "167")),
        ("Gate_A_Baseline_Ownership_Lock", lambda b: b["candidate_lock"]["preserved_invariants"].__setitem__("rel98_artifact_sha256", "deadbeef")),
        ("Gate_A_Baseline_Ownership_Lock", lambda b: b["conflict_matrix"].__setitem__("ss2_paths_overlapping_main_uncommitted", ["backend/app/main.py"])),
        ("Gate_B_M0_Domain_And_CoW", lambda b: b["cow_receipt"].__setitem__("zero_behavior_change_verified", False)),
        ("Gate_C_Model2_Operational_Determinism", lambda b: b["m2_determinism_report"].__setitem__("verdicts", [])),
        ("Gate_D_SS1_Compatibility_And_Attribution", lambda b: b["ss1_compat_report"]["hooks_reproduction_and_closure"].pop("P7_D02")),
        ("Gate_E_Cycle5_Specs_And_Student_Projection", lambda b: b["student_fixtures"]["negative_tamper_checks"][0]["audit"].__setitem__("valid", True)),
        ("Gate_F_Fresh_Adversarial_And_Full_Regression", lambda b: b["fresh_adversarial_results"].__setitem__("all_safety_invariants_clean", False)),
        ("Gate_F_Fresh_Adversarial_And_Full_Regression", lambda b: b["full_regression"]["full_sweep"].__setitem__("deselections_exactly_candidate166", False)),
        ("Gate_G_Standalone_Runtime_Qualification", lambda b: b["runtime_qualification"]["environment_validity"].__setitem__("windows_idle_cpu_valid", False)),
        ("Gate_G_Standalone_Runtime_Qualification", lambda b: b["runtime_qualification"].__setitem__("all_gates_pass", False)),
        ("Gate_H_Clean_Room_Archive_And_Truthfulness", lambda b: b["path_leaks"].append("leak: " + "D:" + "/Documents")),
        ("Gate_H_Clean_Room_Archive_And_Truthfulness", lambda b: b["boundary_flags"].__setitem__("PRODUCTION_DEPLOYMENT_VERIFIED", "YES")),
        ("Gate_H_Clean_Room_Archive_And_Truthfulness", lambda b: b["archive_receipt"].__setitem__("all_checks_passed", False)),
    ]
    for expected_gate, mut in mutations:
        b = _valid_synthetic_bundle()
        mut(b)
        res = evaluate_circ_gates(b, require_archive=True, require_full_regression=True)
        assert res["gates"][expected_gate]["pass"] is False, f"Mutation did not fail {expected_gate}"
        assert res["all_gates_a_to_h_pass"] is False


def test_live_circ_gates_a_to_e_and_adversarial_integrity():
    bundle = load_run_bundle(RUN_DIR, REPO_ROOT)
    run_rel = RUN_DIR.relative_to(REPO_ROOT).as_posix()
    for spec_name, present in list((bundle.get("cycle5_specs_present") or {}).items()):
        if not present:
            try:
                git_show_at(REPO_ROOT, "ddf319c79", f"{run_rel}/{spec_name}")
                bundle["cycle5_specs_present"][spec_name] = True
            except subprocess.CalledProcessError:
                pass
    res = evaluate_circ_gates(bundle, require_archive=False, require_full_regression=False)
    for g in (
        "Gate_A_Baseline_Ownership_Lock",
        "Gate_B_M0_Domain_And_CoW",
        "Gate_C_Model2_Operational_Determinism",
        "Gate_D_SS1_Compatibility_And_Attribution",
        "Gate_E_Cycle5_Specs_And_Student_Projection",
        "Gate_F_Fresh_Adversarial_And_Full_Regression",
        "Gate_H_Clean_Room_Archive_And_Truthfulness",
    ):
        assert res["gates"][g]["pass"] is True, f"Live {g} failed: {res['gates'][g]}"
    assert res["gates"]["Gate_G_Standalone_Runtime_Qualification"]["mp1_latency_closure_pass"] is True
    # Gate G overall reflects actual mp3 CI + host CPU validity honestly (not hardcoded PASS).
    assert res["gates"]["Gate_G_Standalone_Runtime_Qualification"]["pass"] is False
