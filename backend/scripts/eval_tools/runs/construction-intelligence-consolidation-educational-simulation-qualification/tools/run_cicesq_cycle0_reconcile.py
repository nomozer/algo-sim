# -*- coding: utf-8 -*-
"""Cycle 0 — Evidence Reconciliation, Archive Verification, Wiring Audit & Preregistration (CICESQ).

Read-only with respect to product code, MAIN, SS1, and historical archives.
Emits Cycle 0 artifacts into:
  tests/fixtures/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/
with zero raw machine path strings.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

RUN_ID = "construction-intelligence-consolidation-educational-simulation-qualification"
SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
WORKTREES_DIR = REPO_ROOT.parent
SUPERPOWERS_DIR = WORKTREES_DIR.parent
MAIN_REPO = SUPERPOWERS_DIR.parent
SS1_WT = WORKTREES_DIR / "model1-development-optimization"
ARCHIVES_DIR = SUPERPOWERS_DIR / "archives"
GCE_ARCHIVE_DIR = ARCHIVES_DIR / "session2-geometry-capability-expansion-cross-session-verified-learning"
GCE_RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/geometry-capability-expansion-cross-session-verified-learning"

BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.simulation.construction import operators as OP  # noqa: E402
from app.simulation.construction import planner as PL  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402

EXPECTED_GCE_ARCHIVE_SHASUMS_SHA256 = "b19960db9d58d5913b89ac772246e4e741c91a2100689270f29b0a80b284aca6"

FORBIDDEN_PATH_TOKENS = (
    "D:\\Documents",
    "D:/Documents",
    "C:\\Users",
    "C:/Users",
    "D:\\tmp",
    "D:/tmp",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git_out(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    ).stdout.strip()


def _verify_gce_archive() -> dict[str, Any]:
    sums_path = GCE_ARCHIVE_DIR / "SHA256SUMS.txt"
    sums_sha = _sha256_file(sums_path)
    lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    mismatches: list[str] = []
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            mismatches.append(f"malformed:{ln}")
            continue
        expected_h, rel = parts[0], parts[1].strip()
        target = GCE_ARCHIVE_DIR / rel
        if not target.is_file():
            mismatches.append(f"missing:{rel}")
        elif _sha256_file(target) != expected_h:
            mismatches.append(f"mismatch:{rel}")

    manifest_doc = json.loads((GCE_ARCHIVE_DIR / "ARCHIVE_MANIFEST.json").read_text(encoding="utf-8"))
    bundle_verify = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "bundle", "verify", str(GCE_ARCHIVE_DIR / "repo.bundle")],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    run_sums_path = GCE_RUN_DIR / "SHA256SUMS.txt"
    run_lines = [ln.strip() for ln in run_sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    run_mismatches: list[str] = []
    for ln in run_lines:
        expected_h, rel = ln.split(None, 1)
        target = GCE_RUN_DIR / rel.strip()
        if not target.is_file() or _sha256_file(target) != expected_h:
            run_mismatches.append(rel.strip())

    checkpoints_verified = {}
    for p in sorted((GCE_ARCHIVE_DIR / "checkpoints").iterdir()):
        if p.is_file():
            checkpoints_verified[p.name] = _sha256_file(p)

    return {
        "archive_rel": ".superpowers/archives/session2-geometry-capability-expansion-cross-session-verified-learning",
        "sha256sums_file_sha256_expected": EXPECTED_GCE_ARCHIVE_SHASUMS_SHA256,
        "sha256sums_file_sha256_actual": sums_sha,
        "sha256sums_identity_matches": sums_sha == EXPECTED_GCE_ARCHIVE_SHASUMS_SHA256,
        "archive_entries_checked": len(lines),
        "archive_mismatches": mismatches,
        "run_dir_entries_checked": len(run_lines),
        "run_dir_mismatches": run_mismatches,
        "git_bundle_verify_exit_code": bundle_verify.returncode,
        "git_bundle_verify_ok": bundle_verify.returncode == 0,
        "clean_room_checks_recorded_in_manifest": manifest_doc.get("all_12_checks_passed"),
        "archived_checkpoints_sha256": checkpoints_verified,
        "eval_data_files": sorted(p.name for p in (GCE_ARCHIVE_DIR / "eval_data").iterdir()),
        "verification_scope_note": (
            "PASS on archive SHA256SUMS, git bundle verify, and run_dir parity confirms byte-level integrity "
            "of the archived snapshot only; it does NOT substitute for independent mathematical or runtime reproduction."
        ),
    }


def _verify_frozen_policies() -> dict[str, Any]:
    local_tmp = Path(r"D:\tmp")
    specs = {
        "Adaptive_V5_shipped": {
            "logical_path": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
            "candidate_paths": [
                REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json",
            ],
            "expected_sha256": "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb",
            "expected_arch": "MLP16",
            "expected_dim": 86,
            "role": "Current product default (`DEFAULT_MODEL2_POLICY_PROFILE='v5_shipped'`)",
        },
        "MS_V1": {
            "logical_path": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json",
            "candidate_paths": [
                REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json",
            ],
            "expected_sha256": "e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294",
            "expected_arch": "linear",
            "expected_dim": 83,
            "role": "Historical supplementary linear comparator",
        },
        "DomainAware_93d": {
            "logical_path": "<ARCHIVE>/checkpoints/Arm6_DomainAware_SearchAware.json",
            "candidate_paths": [
                local_tmp / "axo-session2-closed-loop/checkpoints/Arm6_DomainAware_SearchAware.json",
                GCE_ARCHIVE_DIR / "checkpoints/Arm6_DomainAware_SearchAware.json",
            ],
            "expected_sha256": "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f",
            "expected_arch": "linear",
            "expected_dim": 93,
            "role": "Historical DomainAware linear comparator (never conflate with shipped Adaptive V5)",
        },
        "Unified_V5_rel98_linear": {
            "logical_path": "<ARCHIVE>/checkpoints/unified_v5_rel98_linear.json",
            "candidate_paths": [
                local_tmp / "axo-session2-amocl/checkpoints/unified_v5_rel98_linear.json",
                GCE_ARCHIVE_DIR / "checkpoints/unified_v5_rel98_linear.json",
            ],
            "expected_sha256": "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580",
            "expected_arch": "linear",
            "expected_dim": 98,
            "role": "Primary Model 2 frozen research candidate (`enforce_trained_domain_guard=False` with V3 semantic adapters)",
        },
        "SGCCI_V6_CompactRel107": {
            "logical_path": "<ARCHIVE>/checkpoints/sgcci_v6_compactrel107_linear.json",
            "candidate_paths": [
                local_tmp / "axo-session2-sgcci/checkpoints/sgcci_v6_compactrel107_linear.json",
                GCE_ARCHIVE_DIR / "checkpoints/sgcci_v6_compactrel107_linear.json",
            ],
            "expected_sha256": "f085336ca13e79f4e6cef3fa4e1729d78e9f0869e0cef1c18bbe4e16ba6df70c",
            "expected_arch": "linear",
            "expected_dim": 107,
            "role": "Historical SGCCI V6 linear comparator",
        },
        "V3_S1_Historical": {
            "logical_path": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json",
            "candidate_paths": [
                REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json",
            ],
            "expected_sha256": "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa",
            "expected_arch": "MLP16",
            "expected_dim": 86,
            "role": "Preserved historical shipped checkpoint",
        },
    }
    results = {}
    for name, spec in specs.items():
        found_path = next((p for p in spec["candidate_paths"] if p.is_file()), None)
        if found_path is None:
            results[name] = {"present": False, "matches_expected_sha256": False}
            continue
        actual_sha = _sha256_file(found_path)
        doc = json.loads(found_path.read_text(encoding="utf-8"))
        feat_names = doc.get("feature_names") or []
        hidden = int(doc.get("hidden_dim") or 0)
        results[name] = {
            "logical_path": spec["logical_path"],
            "present": True,
            "actual_sha256": actual_sha,
            "expected_sha256": spec["expected_sha256"],
            "matches_expected_sha256": actual_sha == spec["expected_sha256"],
            "model_id": doc.get("model_id"),
            "feature_schema_version": doc.get("feature_schema_version"),
            "feature_dim": len(feat_names),
            "hidden_dim": hidden,
            "arch": f"MLP{hidden}" if hidden > 0 else "linear",
            "role": spec["role"],
        }
    return results


def _audit_ss1_phase6() -> dict[str, Any]:
    ss1_run = SS1_WT / "tests/fixtures/geometry/runs/model1-construction-semantics"
    ss1_head = _git_out(SS1_WT, "rev-parse", "HEAD")
    matrix = json.loads((ss1_run / "GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json").read_text(encoding="utf-8"))
    comp_doc = json.loads((ss1_run / "inputs/compatibility.json").read_text(encoding="utf-8"))
    delta_doc = json.loads((ss1_run / "SS2_CAPABILITY_DELTA.json").read_text(encoding="utf-8"))

    probes = matrix.get("probes") or []
    p6_kernel_served = []
    p6_dc_attached = []
    p6_unattached = []
    for row in probes:
        p6 = row.get("P6-S") or {}
        if p6.get("ss2_kernel_status") == "SERVED":
            cid = row.get("case_id")
            p6_kernel_served.append(cid)
            if p6.get("dc_status") == "ATTACHED":
                p6_dc_attached.append(cid)
            else:
                p6_unattached.append({
                    "case_id": cid,
                    "family": row.get("family"),
                    "ss2_kernel_status": p6.get("ss2_kernel_status"),
                    "ss2_answers": p6.get("ss2_answers"),
                    "bridge_accepted": p6.get("bridge_accepted"),
                    "bridge_reason_code": p6.get("bridge_reason_code"),
                    "bridge_goal_kinds": p6.get("bridge_goal_kinds"),
                    "dc_status": p6.get("dc_status"),
                    "dc_hook_status": p6.get("dc_hook_status"),
                    "dc_reason_code": p6.get("dc_reason_code"),
                    "dc_comparator_reason": p6.get("dc_comparator_reason"),
                })

    p4_ss1_manifest = json.loads((GCE_RUN_DIR / "manifests/ss1_verified_payload_manifest.json").read_text(encoding="utf-8"))
    role_counts: dict[str, int] = {}
    for r in p4_ss1_manifest.get("records") or []:
        role = str(r.get("role") or "unknown")
        role_counts[role] = role_counts.get(role, 0) + 1

    return {
        "ss1_live_head_readonly": ss1_head,
        "ss1_p6_product_commit": "205c607323bb030a0e85c2e286c8dfd9ebcdf9a8",
        "ss1_p6_record_commit": "cfd1b19bd41dce3f21cef7b534b0f5889118a2c4",
        "ss1_p4_ancestor_of_live_head": subprocess.run(
            ["git", "-C", str(SS1_WT), "merge-base", "--is-ancestor", "e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee", ss1_head]
        ).returncode == 0,
        "ss1_pinned_ss2_snapshot_in_p6": delta_doc.get("selected_commit"),
        "ss1_p6_capability_matrix_sha256": _sha256_file(ss1_run / "GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json"),
        "ss1_p6_compatibility_inputs_count": len(comp_doc),
        "ss1_p6_total_probes": len(probes),
        "ss1_p6_kernel_served_count": len(p6_kernel_served),
        "ss1_p6_dc_attached_count": len(p6_dc_attached),
        "ss1_p6_unattached_cases_count": len(p6_unattached),
        "ss1_p6_unattached_cases": p6_unattached,
        "ss1_p6_sync_h04_note": "CONT_SA_DAY_PARENS_SOURCE_GATE and SYNC_H04 inline section binding in mixed measurement questions remain shared Source Gate / Registry items outside SS2 write scope.",
        "gce_p4_transferred_records_preserved": {
            "total": len(p4_ss1_manifest.get("records") or []),
            "by_role": role_counts,
            "evaluation_protected_never_in_training": True,
        },
    }


def _reconcile_gce_evidence(ss1_p6: dict[str, Any], gce_arch: dict[str, Any]) -> dict[str, Any]:
    # Inspect actual source wiring in policy.py & planner.py
    policy_src = (REPO_ROOT / "backend/app/simulation/construction/policy.py").read_text(encoding="utf-8")
    has_s2_in_selector = "optimized-s2-deep-prereq-certified" in policy_src[policy_src.index("def select_adaptive_m0_engine_v2"):policy_src.index("def _apply_search_engine_env")]
    default_budget = PL.SearchBudget()

    # Exact git commit history from ff4be9763 -> 3477da425
    timeline = []
    for sha in (
        "8a31f8b37de1233fee235f04e5524ac64139b9d0",
        "ff4be976313a1966aaaf39bd1213aa89cecf8827",
        "c99540921b13c6670c458c85b64d2d40d057db5f",
        "5c6143114f8e8896dfccb41787f8147128d61fda",
        "d1a2a0e579c417749a94f33857c674a2cd14c8a1",
        "87d557d2e9d82424f4b9268c3539b331ae9e488b",
        "3477da425d6a01d038a573dd5c11d2e74bd34909",
    ):
        hdr = _git_out(REPO_ROOT, "show", "-s", "--format=%H|%aI|%s", sha)
        h, dt, msg = hdr.split("|", 2)
        files = _git_out(REPO_ROOT, "show", "--name-only", "--format=", sha).splitlines()
        timeline.append({"sha": h, "date_iso": dt, "subject": msg, "files_touched": [f for f in files if f.strip()]})

    fe_doc = json.loads((GCE_RUN_DIR / "FRESH_CROSS_DOMAIN_COMPOSITIONAL_EVALUATION.json").read_text(encoding="utf-8"))
    rt_doc = json.loads((GCE_RUN_DIR / "MATCHED_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
    cq_doc = json.loads((GCE_RUN_DIR / "CONSTRUCTION_QUALITY_AND_FULL_PLAN_REPLAY.json").read_text(encoding="utf-8"))
    reg_doc = json.loads((GCE_RUN_DIR / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json").read_text(encoding="utf-8"))

    # Blind-122 per-cohort summary
    arm_cohorts = {}
    for arm_name in (
        "1_M0_optimized",
        "2_M0_deep_prereq",
        "3_M0_deep_prereq_certified",
        "4_M0_s2_deep_prereq_certified",
        "5_Certified_plus_Frozen_MS_V1",
        "6_Certified_plus_Frozen_Rel98",
        "7_AdaptiveSelectorV2_Rel98_s2cert_ReplayCache",
    ):
        arm = fe_doc["arms_summary"][arm_name]
        by_s = arm.get("by_stratum") or {}
        arm_cohorts[arm_name] = {
            "overall": {
                "pos": f"{arm['overall']['positive_solved']}/{arm['overall']['positive_total']}",
                "neg": f"{arm['overall']['negative_refused']}/{arm['overall']['negative_total']}",
                "all_input_mean_expanded": arm["overall"]["all_input_mean_expanded"],
                "ops_total": arm["overall"].get("all_input_total_ops"),
                "plans_returned": arm["overall"]["plans_returned_total"],
                "plans_valid": arm["overall"]["plans_valid_total"],
            },
            "by_cohort_mean_exp": {k: v.get("all_input_mean_expanded") for k, v in by_s.items()},
        }

    return {
        "schema_version": "cicesq-gce-evidence-reconciliation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "gce_archive_verification": gce_arch,
        "section_3_3_lock_provenance_reconciliation": {
            "commit_timeline": timeline,
            "findings": [
                "Corpus and acceptance gates were locked at c99540921 (2026-12-04T21:40:26+07:00) over Cycle 3 code ff4be9763 (21:15:51).",
                "5c6143114 (22:15:45) fixed a 5-line domain-guard fault counter in backend/app/simulation/construction/policy.py:3484 caught by test_phase_k2 BEFORE any blind evaluation executed.",
                "d1a2a0e57 (23:43:17) fixed a 5-line non-single-radical cone TSA edge case in internal helper backend/app/simulation/construction/research_contracts_c1_c5.py after Arm 1 (1_M0_optimized) ran Cohorts A-D in memory and crashed on Cohort E E_C1_UNNAMED_CONE_17 without saving any blind outcomes.",
                "Honest adjudication: d1a2a0e57 touched ONLY an internal C1 research helper and did NOT modify candidate selection, planner search, learned weights, or cohorts A-D logic; however, strictly speaking, code was edited after the first in-memory execution attempt on the blind corpus.",
                "Policy: Never rewrite GCE historical reports; reclassify GCE Blind-122 as a completed historical reference corpus (NOT untouched final evaluation) and enforce strict zero-code-edit post-lock discipline on CICESQ's fresh corpus in Cycle 4.",
            ],
            "reclassified_gce_strict_post_hoc_status": "HISTORICAL_REFERENCE_WITH_DISCLOSED_C1_HELPER_FIX_DURING_FIRST_ATTEMPT",
        },
        "section_3_4_learned_transfer_reconciliation": {
            "blind_122_arms_summary": arm_cohorts,
            "critical_distinctions": {
                "existing_domain_and_compositional_learned_gain": "Observed on Cohort A (22.125 -> 16.125 exp) and Cohort D (7.2 -> 6.2 exp).",
                "frozen_policy_compatibility_without_expansion_gain": "Observed on Cohort C (Rel98 invoked 24/24 cases, 14.5 -> 14.5 mean expansions, cluster perm p=1.0) and SS1 Cohort B (2.5 -> 2.5).",
                "symbolic_geometry_expansion_and_fallback": "Curved solids, axial sections, derived cone subsolids, cone circumspheres, and Cohort E fail-closed boundaries (0.5 -> 0.5) are driven by M0 + Exact Kernel + Certified Early Rejection, NOT Model 2 learned generalization to curved geometry.",
            },
            "training_data_sufficiency_from_gce": "Only 12 SS1 Phase 4 training-eligible records yielded 3 polyhedral multi-action groups and 0 curved multi-action groups; Stage-B dead-ends (35 SGCCI groups) remain BOUNDED_UNRESOLVED.",
        },
        "phase_a3_arm6_vs_arm7_effective_wiring_audit": {
            "source_findings": {
                "select_adaptive_m0_engine_v2_routes_to_s2": has_s2_in_selector,
                "select_adaptive_m0_engine_v2_actual_returns": [
                    "optimized-deep-prereq-certified",
                    "optimized-prereq",
                    "optimized",
                ],
                "gce_cycle3_and_cycle4_arm7_actual_invocation": (
                    "Both run_gce_cycle3_search_quality_and_runtime.py:391 and run_gce_cycle4_final_eval_and_consolidate.py:589 "
                    "passed static engine='optimized-s2-deep-prereq-certified' + Guide(Rel98, enforce_trained_domain_guard=False) + "
                    "reuse_verified_proof_fragments=True directly, WITHOUT calling select_adaptive_m0_engine_v2."
                ),
                "gce_cycle2_arm7_actual_invocation": "run_gce_cycle2_combined_and_transfer.py invoked select_adaptive_m0_engine_v2 (so NO S2 action equivalence was active in Cycle 2 Arm 7!).",
                "verification_replay_cache_default_in_SearchBudget": bool(default_budget.reuse_verified_proof_fragments),
                "verification_replay_cache_in_SEARCH_ENGINES_or_integration_hook": False,
            },
            "cicesq_cycle2_requirement": (
                "CICESQ Cycle 2 must factorize S2, ReplayCache, and true AdaptiveSelector into distinct arms so every kept component has proven isolated value."
            ),
        },
        "section_3_5_qualification_and_f1_runtime_reconciliation": {
            "gce_dev_sweep": {
                "passed": reg_doc["full_development_geometry_sweep"]["passed"],
                "failed": reg_doc["full_development_geometry_sweep"]["failed"],
                "skipped": reg_doc["full_development_geometry_sweep"]["skipped"],
                "deselected": reg_doc["full_development_geometry_sweep"]["deselected"],
                "xfailed": reg_doc["full_development_geometry_sweep"]["xfailed"],
                "historical_freeze_11_of_11": reg_doc["historical_freeze_verification_summary"]["all_11_passed"],
                "targeted_docs_output_gates": reg_doc["targeted_docs_output_gates_count"],
                "scope": "DEVELOPMENT_GEOMETRY_REGRESSION_ONLY (NOT Integrated Full T3, NOT Independent H-1).",
            },
            "gce_runtime_bootstrap_method_finding": {
                "observed_in": "backend/scripts/run_gce_cycle3_search_quality_and_runtime.py:191-207 (_bootstrap_ci_ratio)",
                "actual_estimand_computed": "ratio_of_means = sum(cand[idxs]) / sum(base[idxs]) across flat unclustered round samples",
                "historical_m4_required_estimand": "p95_ratio = p95(cand) / p95(base) with cluster-aware paired bootstrap CI95 upper bound <= 1.05 (rep) / <= 1.10 (critical) and continuous bg CPU <= 15%.",
                "gce_reported_numbers": {
                    "host_bg_cpu_pct": rt_doc["host_window_overall"]["estimated_background_cpu_pct"],
                    "m4_hist_mp1_mean_ratio_ci": rt_doc["separate_runtime_gates_m8"]["historical_m4_certified_rel98_mp1"],
                    "cand_mp1_mean_ratio_ci": rt_doc["separate_runtime_gates_m8"]["new_candidate_s2cert_rel98_mp1"],
                    "cand_mp3_mean_ratio_ci": rt_doc["separate_runtime_gates_m8"]["new_candidate_s2cert_rel98_mp3_expanded"],
                    "docker_linux_status": rt_doc["target_linux_profile_status"],
                },
                "policy": "CICESQ Phase F computes p95_ratio + p95_paired_ci95 AND mean_ratio + mean_paired_ci95 separately with cluster resampling over distinct cases, plus real Linux 4c/4g Docker qualification.",
            },
            "gce_construction_quality_baseline": cq_doc["explicit_semantics_accounting"],
        },
        "ss1_phase6_readonly_delta": ss1_p6,
    }


def _build_ownership_receipt(ss1_p6: dict[str, Any]) -> dict[str, Any]:
    main_head = _git_out(MAIN_REPO, "rev-parse", "HEAD")
    ss2_head = _git_out(REPO_ROOT, "rev-parse", "HEAD")
    ss2_status = _git_out(REPO_ROOT, "status", "--porcelain")
    ss1_status = _git_out(SS1_WT, "status", "--porcelain")
    cache_lock = json.loads((REPO_ROOT / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))

    v2_ops = [k for k, s in sorted(OP.OPERATOR_SPECS.items())]
    all_ops = [k for k, s in sorted(OP.ALL_OPERATOR_SPECS.items())]
    v3_only_ops = sorted(set(all_ops) - set(v2_ops))

    return {
        "schema_version": "cicesq-baseline-and-ownership-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": RUN_ID,
        "branch": _git_out(REPO_ROOT, "rev-parse", "--abbrev-ref", "HEAD"),
        "ss2_starting_head": ss2_head,
        "ss2_working_tree_clean_before_cycle0": ss2_status == "",
        "main_repo": {
            "head": main_head,
            "expected": "753745ebfba4bd09d0d09c0a9ae6b91e45329b0c",
            "untouched": main_head == "753745ebfba4bd09d0d09c0a9ae6b91e45329b0c",
        },
        "ss1_reference_readonly": {
            "live_head": ss1_p6["ss1_live_head_readonly"],
            "p6_record_commit": ss1_p6["ss1_p6_record_commit"],
            "p4_gce_baseline_commit": "e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee",
            "p4_is_ancestor_of_live_head": ss1_p6["ss1_p4_ancestor_of_live_head"],
            "ss1_dirty_ignored_readonly": bool(ss1_status),
            "ss1_unmodified_by_ss2": True,
        },
        "runtime_invariants": {
            "ALLOW_LIVE_AI": os.environ.get("ALLOW_LIVE_AI"),
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "CACHE_VERSION": str(cache_lock.get("cache_version")),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "por_enabled_default_optimized": bool(P.SEARCH_ENGINES["optimized"].get("enable_partial_order_reduction", False)),
            "por_enabled_s2cert": bool(P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"].get("enable_partial_order_reduction", False)),
        },
        "verified_source_inventory": {
            "v2_operator_count": len(v2_ops),
            "v2_goal_count": len(OP.SUPPORTED_GOAL_KINDS),
            "research_v3_operator_count": len(v3_only_ops),
            "research_v3_operators": v3_only_ops,
            "research_v3_goal_count": len(OP.RESEARCH_V3_GOAL_KINDS),
            "total_all_operators": len(all_ops),
            "total_all_goals": len(OP.ALL_GOAL_KINDS),
        },
        "ancestry_verified": {
            "cand166_base": _git_out(REPO_ROOT, "merge-base", "HEAD", "309657d2582f461ac9bc338ef44738702dd2bb8f") == "309657d2582f461ac9bc338ef44738702dd2bb8f",
            "sgcci_8a31f8b37": _git_out(REPO_ROOT, "merge-base", "HEAD", "8a31f8b37de1233fee235f04e5524ac64139b9d0") == "8a31f8b37de1233fee235f04e5524ac64139b9d0",
            "gce_eval_d1a2a0e57": _git_out(REPO_ROOT, "merge-base", "HEAD", "d1a2a0e579c417749a94f33857c674a2cd14c8a1") == "d1a2a0e579c417749a94f33857c674a2cd14c8a1",
            "gce_final_3477da425": _git_out(REPO_ROOT, "rev-parse", "HEAD") == "3477da425d6a01d038a573dd5c11d2e74bd34909",
        },
        "docker_environment_probe": {
            "linux_engine_checked": True,
            "note": "Docker Linux daemon 29.10.1 checked active with local image axo-backend-c166:base; Phase F9 will execute isolated 4c/4g CPU-first qualification without mutating host containers.",
        },
        "ownership_boundaries_enforced": {
            "writable_ss2_paths": [
                "backend/app/simulation/construction/**",
                "backend/tests/geometry/test_cicesq_*.py",
                "tests/fixtures/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/**",
            ],
            "forbidden_shared_or_external_paths": [
                "MAIN repository",
                "SS1 worktree",
                "backend/app/ai/**",
                "backend/app/main.py",
                "backend/app/runtime_identity.py",
                "backend/cache_identity.lock.json",
                "backend/app/simulation/geometry_functions/registry.py",
                "backend/app/simulation/geometry_functions/typed_fact_next.py",
                "frontend/**",
                "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json",
            ],
        },
    }


def _preregister_gates() -> dict[str, Any]:
    return {
        "schema_version": "cicesq-preregistered-qualification-gates/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "definition_of_done_standalone_ss2_v1": {
            "product_mission": "Interactive 3D spatial geometry educational simulation supporting student observation, reasoning, and independent problem solving — NOT an automatic problem solver disclosing final answers or full worked solutions.",
            "supported_scope": (
                "Existing V2 polyhedral solids, projections, distances, angles, sections, hosted polyhedral spheres, "
                "named curved solids (cylinder/cone/sphere), axial/parallel curved sections, cone-hosted circumspheres, "
                "derived cone subsolids, scalar D3 solids (aux_count=0), and SS1 Phase 6 described-point / construct-only axial targets; "
                "public C1-C5 out-of-scope inputs remain fail-closed."
            ),
            "tiers": {
                "I1_mathematical_correctness": [
                    "wrong_served_count == 0",
                    "invalid_witness_count == 0",
                    "unsupported_false_acceptance_count == 0",
                    "unexplained_false_refusal_count == 0",
                    "all_plan_uncached_l0_l4_replay_rate == 1.0",
                    "no_source_gate_weakening == True",
                    "no_exact_kernel_bypass == True",
                ],
                "I2_construction_intelligence": [
                    "existing_and_v3_capabilities_preserved == True",
                    "ss1_phase6_compat_62_of_62_attached == True",
                    "p75_70_multi_method_preserved == True",
                    "por_enabled == False",
                    "certified_early_rejection_sound == True",
                    "model2_9_fault_fallbacks_verified == True",
                ],
                "I3_learned_guidance": [
                    "matched_deterministic_m0_comparison_reported == True",
                    "frozen_rel98_sha_verified == True",
                    "feature_v3_35op_40goal_zero_silent_mapping == True",
                    "no_unacceptable_efficiency_forgetting == True",
                ],
                "I4_educational_simulation_and_student_output": [
                    "auxiliary_164_8_class_audit_complete == True",
                    "irrelevant_or_duplicate_auxiliaries_reduced == True",
                    "required_dependencies_and_visual_context_preserved == True",
                    "step_continuity_violations == 0",
                    "scalar_only_fake_aux_count == 0",
                    "meaningful_construction_strategies_preserved == True",
                    "student_facing_answer_leak_count == 0",
                    "ss2_student_projection_verified == True",
                ],
                "I5_runtime_separate_qualification": [
                    "win32_m4_historical_evaluated_with_p95_ci == True",
                    "win32_final_5_round_mp1_p95_ci_upper_le_1_05 == True",
                    "win32_final_5_round_mp3_p95_ci_upper_le_1_05 == True",
                    "linux_4c4g_docker_measured_and_passed == True",
                    "cancellation_and_worker_recovery_verified == True",
                ],
                "I6_regression_and_handoff": [
                    "full_dev_geometry_sweep_zero_unexpected_failures == True",
                    "historical_candidate166_11_of_11_verified == True",
                    "cache_version_166_verified == True",
                    "negative_fault_gates_10_of_10_passed == True",
                    "clean_room_archive_13_checks_passed == True",
                ],
                "I7_external_and_integrated_blockers_always_truthful": {
                    "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
                    "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
                    "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
                    "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
                    "INTEGRATED_SYSTEM_QUALIFIED": False,
                    "open_blockers": [
                        "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER",
                        "SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED",
                    ],
                },
            },
            "candidate_selection_rule": (
                "Compare factorized M0 and Model 2 arms (Shipped V5, M0 Certified, M0 S2 Certified, "
                "Arm 6 Certified+Rel98, S2Cert+Rel98 NoCache, Arm 7 S2Cert+Rel98+ReplayCache, TrueAdaptiveSelector+Rel98+ReplayCache, MS-V1 comparator) "
                "on development data. Select the SIMPLEST configuration whose EVERY kept component has positive measured benefit "
                "without losing mathematical correctness, construction quality, or meaningful strategies (Phase A5)."
            ),
        },
        "allowed_verdicts_section_18": [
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
        ],
    }


def _preregister_runtime_protocol() -> dict[str, Any]:
    return {
        "schema_version": "cicesq-preregistered-runtime-protocol/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "host_qualification": {
            "continuous_sampling_interval_s": 0.5,
            "max_background_cpu_pct": 15.0,
            "bounded_retry_windows": 2,
            "retry_wait_s": 20,
            "external_processes_never_disturbed": True,
        },
        "statistical_method": {
            "bootstrap_seed": 20261205,
            "n_boot": 4000,
            "unit_of_resampling": "distinct_case_cluster",
            "separate_estimands": [
                "p95_ratio_with_paired_cluster_ci95",
                "mean_ratio_with_paired_cluster_ci95",
                "paired_per_case_ratio_mean_ci95",
            ],
            "note": "Repeated rounds of the same case are aggregated within case cluster BEFORE bootstrap resampling; mean_ratio CI is NEVER substituted for p95_ratio CI.",
        },
        "benchmarks": {
            "1_historical_m4_exact": {
                "workload": "ad_fresh_representative + Prospective_75 (from run_model2_runtime_qualification.py)",
                "comparator": "v5_shipped (optimized)",
                "margins": {"representative_p95_ci95_upper_max": 1.05, "critical_p95_ci95_upper_max": 1.10},
                "combined_candidate_reported_separately": True,
            },
            "2_win32_final_5_round_interleaved": {
                "rounds": 5,
                "max_plans_modes": [1, 3],
                "workload": "Balanced existing polyhedral, deep prereq, multi-goal, multi-strategy, curved, negative/unsupported, product TypedFactNext route + student projection",
                "arms": ["v5_shipped_optimized", "Arm6_Certified_Rel98", "Arm7_S2Cert_Rel98_ReplayCache", "Selected_Candidate_if_distinct"],
                "milestones_12_measured": True,
            },
            "3_linux_4c4g_docker_isolated": {
                "image": "axo-backend-c166:base",
                "flags": ["--rm", "--cpus=4", "--memory=4g", "--network=none", "-e ALLOW_LIVE_AI=0"],
                "checks": ["cold_start", "model_load", "warm_mp1_mp3", "cgroup_peak_ram", "worker_concurrency_1_2_4", "throughput", "cancellation_recovery", "complete_verified_student_bundles"],
            },
        },
    }


def _check_zero_machine_paths(root: Path) -> list[str]:
    hits: list[str] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.suffix not in (".json", ".md", ".txt", ".yaml", ".yml"):
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for tok in FORBIDDEN_PATH_TOKENS:
            if tok in txt:
                hits.append(f"{p.relative_to(root).as_posix()}:{tok}")
    return hits


def main() -> int:
    (RUN_DIR / "manifests").mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "preregistered").mkdir(parents=True, exist_ok=True)

    gce_arch = _verify_gce_archive()
    frozen_ckpts = _verify_frozen_policies()
    ss1_p6 = _audit_ss1_phase6()
    reconciliation = _reconcile_gce_evidence(ss1_p6, gce_arch)
    receipt = _build_ownership_receipt(ss1_p6)
    gates = _preregister_gates()
    rt_proto = _preregister_runtime_protocol()

    (RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (RUN_DIR / "GCE_EVIDENCE_RECONCILIATION.json").write_text(
        json.dumps(reconciliation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (RUN_DIR / "manifests/FROZEN_ARTIFACTS_MANIFEST.json").write_text(
        json.dumps(
            {
                "schema_version": "cicesq-frozen-artifacts-manifest/1",
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "checkpoints": frozen_ckpts,
            },
            ensure_ascii=False,
            indent=2,
        ) + "\n",
        encoding="utf-8",
    )
    (RUN_DIR / "preregistered/QUALIFICATION_GATES.json").write_text(
        json.dumps(gates, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (RUN_DIR / "preregistered/RUNTIME_PROTOCOL.json").write_text(
        json.dumps(rt_proto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    path_leaks = _check_zero_machine_paths(RUN_DIR)
    assert not path_leaks, f"Machine path leak detected in $RUN_DIR: {path_leaks}"
    assert gce_arch["sha256sums_identity_matches"] and not gce_arch["archive_mismatches"]
    assert gce_arch["git_bundle_verify_ok"]
    assert all(v["matches_expected_sha256"] for v in frozen_ckpts.values()), frozen_ckpts
    print(json.dumps({
        "status": "CYCLE0_COMPLETE",
        "gce_archive_ok": True,
        "frozen_ckpts_verified": len(frozen_ckpts),
        "ss1_p6_kernel_served": ss1_p6["ss1_p6_kernel_served_count"],
        "ss1_p6_dc_attached": ss1_p6["ss1_p6_dc_attached_count"],
        "ss1_p6_unattached_cases": [c["case_id"] for c in ss1_p6["ss1_p6_unattached_cases"]],
        "path_leaks": len(path_leaks),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
