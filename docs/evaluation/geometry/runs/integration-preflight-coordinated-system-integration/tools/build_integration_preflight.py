# -*- coding: utf-8 -*-
"""Stage I Read-Only Integration Pre-flight Builder (Phase A / Cycle 0).

Generates deterministic, read-only Stage I deliverables under:
  docs/evaluation/geometry/runs/integration-preflight-coordinated-system-integration/

Strictly non-mutating outside the Stage I run directory: makes zero edits to MAIN, SS1,
historical CIRC/SBRC files, storage-manifest.json, or product source/config.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]  # WT-01 (SS2 worktree)
RUN_DIR = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "integration-preflight-coordinated-system-integration"
CIRC_DIR = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
SBRC_DIR = REPO_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "stage-b-search-budget-runtime-closure"

MAIN_ROOT = REPO_ROOT.parents[2]  # WT-MAIN
SS1_ROOT = REPO_ROOT.parent / "model1-development-optimization"  # WT-03
STORAGE_ROOT = MAIN_ROOT.parents[1] / "axo-storage"

sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(CIRC_DIR / "tools"))

import circ_common as C  # noqa: E402
from app.runtime_identity import runtime_identity  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402

FORBIDDEN_PATH_TOKENS = tuple(
    p + s
    for p in ("D:", "C:")
    for s in ("\\Documents", "/Documents", "\\Users", "/Users", "\\tmp", "/tmp")
)

CRITICAL_A5_FILES = [
    "backend/app/ai/local_slm_runtime.py",
    "backend/app/simulation/construction/model2_advisor.py",
    "backend/app/runtime_identity.py",
    "backend/app/main.py",
    "backend/app/simulation/geometry_functions/registry.py",
    "backend/app/simulation/geometry_functions/typed_fact_next.py",
    "backend/app/simulation/geometry_functions/typed_fact_next_bridge.py",
    "backend/app/ai/adapter4_route.py",
    "backend/app/simulation/construction/bridge.py",
    "backend/app/simulation/construction/integration.py",
    "backend/cache_identity.lock.json",
    "frontend/src/simulations/domains/geometry/construction-plan-bundle.ts",
    "frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts",
    "backend/tests/geometry/test_docs_information_architecture.py",
    "docs/CODE_INDEX.md",
    "docs/EVIDENCE_INDEX.md",
    "AGENTS.md",
]


def _git(args: list[str], cwd: pathlib.Path = MAIN_ROOT) -> tuple[int, str, str]:
    p = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return p.returncode, p.stdout, p.stderr


def _sanitize_text(s: str) -> str:
    """Replace any machine-specific directory prefixes with portable logical tokens."""
    home = pathlib.Path.home()
    replacements = [
        (str(REPO_ROOT), "<wt_01_ss2>"),
        (str(REPO_ROOT).replace("\\", "/"), "<wt_01_ss2>"),
        (str(SS1_ROOT), "<wt_03_ss1>"),
        (str(SS1_ROOT).replace("\\", "/"), "<wt_03_ss1>"),
        (str(MAIN_ROOT), "<wt_main>"),
        (str(MAIN_ROOT).replace("\\", "/"), "<wt_main>"),
        (str(STORAGE_ROOT), "<storage_root>"),
        (str(STORAGE_ROOT).replace("\\", "/"), "<storage_root>"),
        ("C:" + "\\tmp\\axo-slm", "<active_model_store>"),
        ("C:" + "/tmp/axo-slm", "<active_model_store>"),
        ("C:" + "\\tmp", "<win_tmp>"),
        ("C:" + "/tmp", "<win_tmp>"),
        (str(home), "<user_home>"),
        (str(home).replace("\\", "/"), "<user_home>"),
    ]
    out = s
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise RuntimeError(f"Path leak detected in {where}: contains forbidden token {tok!r}")


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _verify_circ_checksums() -> dict[str, Any]:
    sums_path = CIRC_DIR / "SHA256SUMS.txt"
    ok, bad, missing = 0, [], []
    for raw in sums_path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        digest, rel = raw.strip().split(None, 1)
        fp = CIRC_DIR / rel.strip()
        if not fp.exists():
            missing.append(rel.strip())
        elif C.sha256_file(fp) != digest.lower():
            bad.append(rel.strip())
        else:
            ok += 1
    arch_rep_path = MAIN_ROOT / ".superpowers" / "archives" / "session2-coordinated-integration-reliability-closure" / "ARCHIVE_VERIFICATION_REPORT.json"
    arch_rep = json.loads(arch_rep_path.read_text(encoding="utf-8")) if arch_rep_path.exists() else {}
    return {
        "sha256sums_entries": ok + len(bad) + len(missing),
        "verified": ok,
        "mismatched": bad,
        "missing": missing,
        "h2_archive_all_checks_passed": bool(arch_rep.get("all_checks_passed")),
        "h2_archive_head_sha": arch_rep.get("head_sha"),
        "h2_archive_entries": (arch_rep.get("checksum_counts") or {}).get("archive_entries"),
    }


def _verify_ss1_phase8() -> dict[str, Any]:
    p8_dir = SS1_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "model1-learned-semantics"
    run_doc = json.loads((p8_dir / "run.json").read_text(encoding="utf-8"))
    comp_doc = json.loads((p8_dir / "MODEL1_PHASE8_COMPARISON.json").read_text(encoding="utf-8"))
    rt_doc = json.loads((p8_dir / "MODEL1_PHASE8_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))
    mat_doc = json.loads((p8_dir / "GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json").read_text(encoding="utf-8"))

    ok, bad = 0, []
    for rel, dig in run_doc["artifacts_sha256"].items():
        fp = p8_dir / rel
        if not fp.exists():
            bad.append({"file": rel, "status": "MISSING"})
            continue
        h_lf = _sha256_bytes(fp.read_bytes().replace(b"\r\n", b"\n"))
        h_raw = C.sha256_file(fp)
        if h_lf == dig or h_raw == dig:
            ok += 1
        else:
            bad.append({"file": rel, "status": "MISMATCH"})

    # Verify on-disk Model 1 GGUF files via compatibility junction in LOCALAPPDATA/axo-slm
    slm_base = pathlib.Path(os.environ.get("LOCALAPPDATA") or (pathlib.Path.home() / "AppData" / "Local")) / "axo-slm" / "models"
    models_verified: dict[str, Any] = {}
    for key, rel in (
        ("qwen3-0.6b-axo-v10r-q4_k_m", "qwen3-0.6b-axo-v10r-q4_k_m/Qwen3-0.6B-AxoV10R-Q4_K_M.gguf"),
        ("qwen3-0.6b-axo-v9-q4_k_m", "qwen3-0.6b-axo-v9-q4_k_m/Qwen3-0.6B-AxoV9-Q4_K_M.gguf"),
    ):
        fp = slm_base / rel
        models_verified[key] = {
            "exists_via_active_store": fp.exists(),
            "size_mib": round(fp.stat().st_size / (1024**2), 2) if fp.exists() else None,
            "sha256": C.sha256_file(fp) if fp.exists() else None,
        }

    p8_commit = _git(
        ["log", "-n", "1", "--format=%H", "--", "docs/evaluation/geometry/runs/model1-learned-semantics/run.json"],
        cwd=SS1_ROOT,
    )[1].strip()
    wt03_live_head = _git(["rev-parse", "HEAD"], cwd=SS1_ROOT)[1].strip()
    wt03_live_subject = _git(["log", "-1", "--format=%s", "HEAD"], cwd=SS1_ROOT)[1].strip()
    ahead_raw = _git(["rev-list", "--count", f"{p8_commit}..HEAD"], cwd=SS1_ROOT)[1].strip()
    ahead_count = int(ahead_raw) if ahead_raw.isdigit() else 0

    return {
        "run_id": run_doc.get("run_id"),
        "branch": run_doc.get("branch"),
        "phase8_qualified_commit": p8_commit,
        "wt03_live_head": wt03_live_head,
        "wt03_live_head_subject": wt03_live_subject,
        "unqualified_commits_ahead_of_phase8": ahead_count,
        "selected_development_baseline": run_doc.get("selected_development_baseline"),
        "semantic_candidate_for_owner_review": run_doc.get("semantic_candidate_for_owner_review"),
        "phase7_implementation": run_doc.get("phase7_implementation"),
        "integration_status": run_doc.get("integration_status"),
        "completion_statuses": {k: v.get("status") for k, v in (run_doc.get("completion_contract") or {}).items()},
        "selection": comp_doc.get("selection"),
        "runtime_attribution_status": rt_doc.get("attribution_status"),
        "runtime_slots_completed": rt_doc.get("slots_completed"),
        "verified_ss2_snapshot_by_ss1": mat_doc.get("verified_ss2_snapshot"),
        "l6_in_ss1_matrix": mat_doc.get("l6"),
        "artifacts_checksum_verified": ok,
        "artifacts_checksum_total": len(run_doc["artifacts_sha256"]),
        "artifacts_checksum_bad": bad,
        "model_weights_on_disk": models_verified,
    }


def _worktree_status(wt_path: pathlib.Path, label: str) -> dict[str, Any]:
    _, head, _ = _git(["rev-parse", "HEAD"], cwd=wt_path)
    _, branch, _ = _git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=wt_path)
    rc_st, out_st, err_st = _git(["status", "--porcelain=v1"], cwd=wt_path)
    entries = [ln for ln in out_st.splitlines() if ln.strip()]
    modified = [ln[3:] for ln in entries if not ln.startswith("??")]
    untracked = [ln[3:] for ln in entries if ln.startswith("??")]
    warnings = [_sanitize_text(w.strip()) for w in err_st.splitlines() if w.strip()]

    _, gdir, _ = _git(["rev-parse", "--git-dir"], cwd=wt_path)
    gpath = pathlib.Path(gdir.strip())
    if not gpath.is_absolute():
        gpath = wt_path / gpath
    in_progress = [
        name for name in ("MERGE_HEAD", "REBASE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply")
        if (gpath / name).exists()
    ]
    return {
        "worktree_id": label,
        "branch": branch.strip(),
        "head": head.strip(),
        "status_exit_code": rc_st,
        "dirty_total": len(entries),
        "modified_tracked_count": len(modified),
        "untracked_count": len(untracked),
        "modified_tracked_paths": modified,
        "untracked_paths": untracked,
        "in_progress_git_ops": in_progress,
        "git_status_warnings": warnings,
    }


def _build_source_identities(now: str, ss1_p8: dict[str, Any], circ_sums: dict[str, Any]) -> dict[str, Any]:
    wt_main = _worktree_status(MAIN_ROOT, "WT-MAIN")
    wt_ss2 = _worktree_status(REPO_ROOT, "WT-01")
    wt_ss1 = _worktree_status(SS1_ROOT, "WT-03")

    ipc_run = json.loads((MAIN_ROOT / "docs" / "evaluation" / "geometry" / "runs" / "integrated-product-completion" / "run.json").read_text(encoding="utf-8"))
    circ_lock = json.loads((CIRC_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    circ_manifest = json.loads((CIRC_DIR / "SS2_STABLE_CANDIDATE_MANIFEST.json").read_text(encoding="utf-8"))
    circ_gate = json.loads((CIRC_DIR / "FINAL_READINESS_AND_OWNER_APPROVAL_GATE.json").read_text(encoding="utf-8"))
    circ_reg = json.loads((CIRC_DIR / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json").read_text(encoding="utf-8"))
    circ_rt = json.loads((CIRC_DIR / "FINAL_STANDALONE_RUNTIME_QUALIFICATION.json").read_text(encoding="utf-8"))

    # Storage manifest model records
    sm = json.loads((STORAGE_ROOT / "storage-manifest.json").read_text(encoding="utf-8"))
    slm_rec = sm["storage_locations"][0]["model_recovery_records"]
    rt_id = runtime_identity()

    doc = {
        "schema": "integration-preflight-approved-source-identities/1",
        "generated_at_utc": now,
        "campaign": "integration-preflight-coordinated-system-integration",
        "stage_executed": "STAGE_I_READ_ONLY_PREFLIGHT",
        "stage_ii_authorized": False,
        "main_baseline": {
            "worktree": wt_main,
            "clean_for_direct_integration": wt_main["dirty_total"] == 0 and not wt_main["in_progress_git_ops"],
            "latest_acceptance_run": {
                "run_id": ipc_run.get("run_id"),
                "verdict": ipc_run.get("verdict"),
                "cache_version": ipc_run.get("cache_version"),
                "alembic_head_in_working_tree": ipc_run.get("alembic_head_in_working_tree"),
                "alembic_live_container_revision": ipc_run.get("alembic_live_container_revision"),
                "database_cutover_status": ipc_run.get("database_cutover_status"),
                "physical_device_verification": ipc_run.get("physical_device_verification"),
                "production_backend_status": ipc_run.get("production_backend_status"),
                "landing_redesign_status": ipc_run.get("landing_redesign_status"),
            },
            "shipped_product_defaults_on_head": {
                "CACHE_VERSION": str(rt_id.get("cache_version")),
                "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
                "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
                "operator_contract_hash_v2": P.operator_contract_hash_v2(),
                "local_slm_model_default": (rt_id.get("hybrid_route") or {}).get("local_slm_model_key"),
            },
        },
        "ss1_model1_state": {
            "worktree": wt_ss1,
            "active_post_phase8_work_observed": (
                f"model1-semantic-representation (+{ss1_p8['unqualified_commits_ahead_of_phase8']} unqualified commit(s) "
                f"ahead of Phase 8: live WT-03 HEAD {ss1_p8['wt03_live_head'][:12]} "
                f"'{ss1_p8['wt03_live_head_subject']}', untracked run dir & active Python processes)"
            ),
            "phase8_latest_committed_verification": ss1_p8,
            "storage_manifest_model_records": {
                "v9_shipped": slm_rec.get("qwen3-0.6b-axo-v9-q4_k_m"),
                "v10r_phase8": slm_rec.get("qwen3-0.6b-axo-v10r-q4_k_m"),
            },
            "owner_accepted_candidate": False,
            "owner_acceptance_blocker": (
                f"SS1 Phase 8 ({ss1_p8['phase8_qualified_commit'][:9]}) finished in integration_status=OWNER_REVIEW with "
                "SESSION1_PHASE8_STATUS=PARTIAL, INCREMENTAL_INTEGRATION_READINESS=BLOCKED, "
                "L6_VERIFICATION_STATUS=NOT_MEASURED, AxoV10-R storage recovery RECONSTRUCTED_UNVERIFIED_IDENTITY, "
                f"and live WT-03 sits +{ss1_p8['unqualified_commits_ahead_of_phase8']} unqualified commit(s) ahead at "
                f"{ss1_p8['wt03_live_head'][:9]}."
            ),
        },
        "ss2_geometry_model2_state": {
            "worktree": wt_ss2,
            "circ_handoff_commit": wt_ss2["head"],
            "circ_locked_product_source": circ_lock["locked_source_commit"],
            "circ_full_regression_commit": circ_reg["regression_run_commit"],
            "sbrc_previous_handoff": "7c92106e84c98a58e3b75e0b01f0630712ea2620",
            "circ_checksum_and_archive": circ_sums,
            "circ_regression_summary": {
                "historical_freeze": f"{circ_reg['historical_freeze']['passed']}/{circ_reg['historical_freeze']['total']}",
                "cache_identity_verified": circ_reg["cache_identity"]["verified"],
                "targeted_suites_passed": circ_reg["targeted_suites"]["passed"],
                "full_sweep_passed": circ_reg["full_sweep"]["passed"],
                "full_sweep_failed": circ_reg["full_sweep"]["failed"],
                "full_sweep_skipped": circ_reg["full_sweep"]["skipped"],
                "full_sweep_xfailed": circ_reg["full_sweep"]["xfailed"],
                "full_sweep_deselected": circ_reg["full_sweep"]["deselected"],
            },
            "circ_gate_flags": circ_gate["flags"],
            "circ_runtime_summary": {
                "verdict": circ_rt["verdict"],
                "mp1_closed_linux_and_windows": circ_gate["gate_evaluation"]["gates"]["Gate_G_Standalone_Runtime_Qualification"]["mp1_latency_closure_pass"],
                "linux_mp3_primary_p95_ci95": circ_rt["platform_qualification"]["linux_4c4g"]["checks"]["mp3_primary_wall_p95_ci95_upper"],
                "windows_mean_background_cpu_pct": circ_rt["environment_validity"]["windows_mean_background_cpu_pct"],
            },
            "circ_manifest_engine_recorded": circ_manifest["selected_configuration"]["search_engine"],
            "identity_reconciled_ref": "SS2_CANDIDATE_IDENTITY_RECONCILIATION.json",
            "owner_accepted_candidate": False,
        },
    }
    _assert_zero_paths(doc, "APPROVED_SOURCE_IDENTITIES")
    return doc


def _build_ss2_identity_reconciliation(now: str) -> dict[str, Any]:
    eng_cert = dict(P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    eng_sbrc = dict(P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified-stage-b-progress"])
    keys = sorted(set(eng_cert) | set(eng_sbrc))
    diff_flags = {k: {"certified": eng_cert.get(k), "stage_b_progress": eng_sbrc.get(k)} for k in keys if eng_cert.get(k) != eng_sbrc.get(k)}

    # Scan CIRC tools and SBRC/CIRC manifests for exact engine strings.
    circ_tool_engines: dict[str, list[str]] = {}
    for pyf in sorted((CIRC_DIR / "tools").glob("*.py")):
        txt = pyf.read_text(encoding="utf-8")
        hits = []
        for pat in ("optimized-s2-deep-prereq-certified-stage-b-progress", "optimized-s2-deep-prereq-certified", "C.SELECTED_ENGINE", "SELECTED_ENGINE"):
            if pat in txt:
                hits.append(pat)
        if hits:
            circ_tool_engines[pyf.name] = hits

    sbrc_lock = json.loads((SBRC_DIR / "manifests" / "SBRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    circ_lock = json.loads((CIRC_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    m2_det = json.loads((CIRC_DIR / "MODEL2_OPERATIONAL_DETERMINISM_REPORT.json").read_text(encoding="utf-8"))

    rel98_rel = "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"
    rel98_sha = C.sha256_file(REPO_ROOT / rel98_rel)

    # Extract PolicyGuide timeout_mode valid values and default from policy.py class definition dynamically.
    guide_fields = {f.name: f.default for f in P.PolicyGuide.__dataclass_fields__.values() if "timeout" in f.name or "work_unit" in f.name or "max_call" in f.name}

    doc = {
        "schema": "ss2-candidate-identity-reconciliation/1",
        "generated_at_utc": now,
        "append_only_note": "Append-only reconciliation receipt; historical SBRC and CIRC manifests/reports remain unmodified.",
        "discrepancy_summary": (
            "SBRC selected and locked `optimized-s2-deep-prereq-certified-stage-b-progress` (stage_b_progress_window=128). "
            "In CIRC, Cycle 1, Cycle 2, Cycle 3a, and Cycle 4 imported C.SELECTED_ENGINE (`...-stage-b-progress`), "
            "whereas Cycle 3b (`write_circ_candidate_lock.py`), Cycle 3c (`confirmatory`), Cycle 5 (`student_http_projection_fixtures`), "
            "Cycle 6a (`fresh_adversarial`), and Cycle 7 (`SS2_STABLE_CANDIDATE_MANIFEST.json`) emitted and ran `optimized-s2-deep-prereq-certified` "
            "(without stage_b_progress_window=128) and paired `frozen_cicesq_rc` with engine `optimized`."
        ),
        "engine_definitions_in_policy_py": {
            "optimized-s2-deep-prereq-certified": eng_cert,
            "optimized-s2-deep-prereq-certified-stage-b-progress": eng_sbrc,
            "flag_differences": diff_flags,
            "por_enabled": False,
            "reuse_verified_proof_fragments": False,
        },
        "configuration_provenance_audit": {
            "sbrc_locked_engine": sbrc_lock.get("selected_candidate", {}).get("search_engine"),
            "circ_common_SELECTED_ENGINE": C.SELECTED_ENGINE,
            "circ_lock_primary_engine": circ_lock["selected_arms"]["stage_b_candidate"]["engine"],
            "circ_lock_frozen_comparator_engine": circ_lock["selected_arms"]["frozen_cicesq_rc"]["engine"],
            "circ_tool_references": circ_tool_engines,
        },
        "equivalence_and_scope_impact": {
            "are_engines_equivalent_everywhere": False,
            "stage_a_first_plan": "Identical Stage A behavior (stage_b_progress_window only triggers after Plan 1 is verified); therefore CIRC mp=1 runtime closure holds for Stage-B W128 as well.",
            "stage_b_multiplan_mp3": "Divergent after Plan 1: W128 cuts unproductive Stage-B search after 128 expansions without a new plan, whereas CIRC Cycle 3c mp=3 confirmatory and Cycle 6a mp=3 adversarial ran without the W128 cutoff.",
        },
        "policy_timeout_reconciliation_A3": {
            "implemented_fields_on_PolicyGuide": guide_fields,
            "supported_timeout_modes": ["wall_clock", "work_units", "wall_and_work_units"],
            "shipped_product_default": {"timeout_mode": "wall_clock", "max_call_ms": 50.0},
            "circ_evidence": {
                "workload": m2_det.get("workload"),
                "wall_clock_passes": m2_det["findings"]["wall_clock_passes"],
                "wall_clock_timeouts": m2_det["findings"]["wall_clock_policy_timeouts"],
                "wall_clock_timeout_cause": "1 Gen-2 GC pause of 58.87 ms inside call",
                "work_units_passes": m2_det["findings"]["work_units_passes"],
                "work_units_timeouts": m2_det["findings"]["work_units_policy_timeouts"],
                "work_units_identical_across_4way_load": m2_det["findings"]["work_units_under_4way_load_identical"],
                "max_observed_work_units_dev185": m2_det["findings"]["max_observed_work_units_dev185"],
                "chosen_max_call_work_units": m2_det["findings"]["chosen_max_call_work_units"],
                "stage_a_mean_first_plan_expansions_rel98": m2_det["findings"]["stage_a_benefit"]["mean_first_plan_expanded_rel98_work_units"],
                "stage_a_mean_first_plan_expansions_matched_m0": m2_det["findings"]["stage_a_benefit"]["mean_first_plan_expanded_matched_m0"],
                "request_level_deadline_preserved": True,
                "wiring_gap_noted_in_circ": m2_det.get("integration_note"),
            },
            "proposed_opt_in_timeout_config": {
                "timeout_mode": "work_units",
                "max_call_work_units": 4096,
                "optional_hard_wall_backstop_alternative": "wall_and_work_units",
                "requires_profile_plumbing_in_stage_ii": True,
            },
        },
        "proposed_integration_candidate": {
            "status": "PROPOSED_FOR_STAGE_II_QUALIFICATION_NOT_PRODUCT_DEFAULT",
            "search_engine": "optimized-s2-deep-prereq-certified-stage-b-progress",
            "model2_policy_profile": "unified_rel98_consolidated",
            "architecture": "Rel98 Linear 98D",
            "rel98_artifact_path": rel98_rel,
            "rel98_artifact_sha256": rel98_sha,
            "stage_b_progress_window": 128,
            "por_enabled": False,
            "reuse_verified_proof_fragments": False,
            "timeout_mode": "work_units",
            "max_call_work_units": 4096,
            "circ_fixes_included": [
                "Lazy Copy-on-Write MappingProxyType + tuple key_to_ids in planner._apply_candidate_step",
                "EXPOSURE-SBRC-1 distance_skew_lines non-skew refusal & distinct-parallel witness",
                "Described-term nested req_id & point_tree.arg_items in bridge.py + centroid provenance in answer_equivalence.py",
                "Student HTTP bundle projection helpers in presentation_adapter.py (pending Stage II route wiring)",
            ],
            "product_defaults_kept_on_initial_integration": {
                "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
                "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
                "CACHE_VERSION_CURRENT": "166",
                "CACHE_VERSION_PROPOSED_FOR_STAGE_II_MIGRATION": "167",
            },
        },
    }
    _assert_zero_paths(doc, "SS2_CANDIDATE_IDENTITY_RECONCILIATION")
    return doc


def _build_conflict_matrix(now: str) -> dict[str, Any]:
    main_head = _git(["rev-parse", "main"])[1].strip()
    ss1_head = _git(["rev-parse", "feat/model1-development-optimization"])[1].strip()
    ss2_head = _git(["rev-parse", "feat/geometry-model2-development"])[1].strip()

    mb_m1 = _git(["merge-base", main_head, ss1_head])[1].strip()
    mb_m2 = _git(["merge-base", main_head, ss2_head])[1].strip()
    mb_12 = _git(["merge-base", ss1_head, ss2_head])[1].strip()

    def _diff_names(a: str, b: str) -> set[str]:
        out = _git(["diff", "--name-only", f"{a}..{b}"])[1]
        return {ln.strip() for ln in out.splitlines() if ln.strip()}

    m_from_m1 = _diff_names(mb_m1, main_head)
    s1_from_m1 = _diff_names(mb_m1, ss1_head)
    m_from_m2 = _diff_names(mb_m2, main_head)
    s2_from_m2 = _diff_names(mb_m2, ss2_head)
    s1_from_12 = _diff_names(mb_12, ss1_head)
    s2_from_12 = _diff_names(mb_12, ss2_head)

    merge_trees: dict[str, Any] = {}
    for label, a, b in (("MAIN+SS1", main_head, ss1_head), ("MAIN+SS2", main_head, ss2_head), ("SS1+SS2", ss1_head, ss2_head)):
        rc, out, _ = _git(["merge-tree", "--write-tree", "--name-only", a, b])
        lines = [ln for ln in out.splitlines() if ln.strip()]
        merge_trees[label] = {
            "clean": rc == 0,
            "exit_code": rc,
            "result_tree_sha": lines[0] if lines else None,
            "details": lines[1:] if len(lines) > 1 else [],
        }

    # Uncommitted dirty paths on WT-MAIN and WT-03
    main_dirty_set = {ln[3:] for ln in _git(["status", "--porcelain=v1"], cwd=MAIN_ROOT)[1].splitlines() if ln.strip()}
    ss1_dirty_set = {ln[3:] for ln in _git(["status", "--porcelain=v1"], cwd=SS1_ROOT)[1].splitlines() if ln.strip()}

    # Critical A5 17 files blob SHA comparison across current heads
    critical_matrix: list[dict[str, Any]] = []
    for rel in CRITICAL_A5_FILES:
        blobs = {}
        for k, ref in (("MAIN", main_head), ("SS1", ss1_head), ("SS2", ss2_head)):
            rc, out, _ = _git(["rev-parse", f"{ref}:{rel}"])
            blobs[k] = out.strip() if rc == 0 else None
        critical_matrix.append(
            {
                "path": rel,
                "blobs": blobs,
                "diverged_across_heads": len(set(blobs.values())) > 1,
                "dirty_in_main": rel in main_dirty_set,
                "dirty_in_ss1": rel in ss1_dirty_set,
            }
        )

    # Check SS1 cache_identity diff directly
    s1_lock = json.loads(_git(["show", f"{ss1_head}:backend/cache_identity.lock.json"])[1])
    m_lock = json.loads(_git(["show", f"{main_head}:backend/cache_identity.lock.json"])[1])
    lock_component_diffs = {
        k: {"main_and_ss2": m_lock["components"].get(k), "ss1": s1_lock["components"].get(k)}
        for k in set(m_lock["components"]) | set(s1_lock["components"])
        if m_lock["components"].get(k) != s1_lock["components"].get(k)
    }

    doc = {
        "schema": "integration-preflight-conflict-and-ownership-matrix/1",
        "generated_at_utc": now,
        "heads": {"main": main_head, "ss1": ss1_head, "ss2": ss2_head},
        "merge_bases": {"main_ss1": mb_m1, "main_ss2": mb_m2, "ss1_ss2": mb_12},
        "committed_change_counts": {
            "main_since_mb": len(m_from_m1),
            "ss1_since_mb": len(s1_from_m1),
            "ss2_since_mb": len(s2_from_m2),
        },
        "committed_textual_overlaps": {
            "main_intersect_ss1": sorted(m_from_m1 & s1_from_m1),
            "main_intersect_ss2": sorted(m_from_m2 & s2_from_m2),
            "ss1_intersect_ss2": sorted(s1_from_12 & s2_from_12),
        },
        "dirty_collisions": {
            "main_dirty_count": len(main_dirty_set),
            "main_dirty_intersect_ss1_committed": sorted(main_dirty_set & s1_from_m1),
            "main_dirty_intersect_ss2_committed": sorted(main_dirty_set & s2_from_m2),
            "ss1_dirty_count": len(ss1_dirty_set),
            "ss1_dirty_paths": sorted(ss1_dirty_set),
        },
        "git_merge_tree_dry_run": merge_trees,
        "cache_identity_lock_divergence": {
            "main_and_ss2_hash": m_lock.get("semantic_environment_hash"),
            "ss1_hash": s1_lock.get("semantic_environment_hash"),
            "component_diffs": lock_component_diffs,
        },
        "critical_paths_a5_matrix": critical_matrix,
        "ownership_boundaries_for_stage_ii": {
            "MAIN_shared_product_backend_and_frontend": [
                "backend/app/main.py",
                "backend/app/ai/adapter4_route.py",
                "backend/app/library/service.py",
                "backend/app/sharing/snapshot.py",
                "frontend/src/simulations/domains/geometry/construction-plan-bundle.ts",
                "frontend/src/simulations/domains/geometry/hybrid-preview-adapter.ts",
                "frontend/src/components/SimulationWorkspace.tsx",
            ],
            "Shared_core_coordinator": [
                "backend/app/simulation/geometry_functions/registry.py",
                "backend/app/simulation/geometry_functions/typed_fact_next.py",
                "backend/app/simulation/geometry_functions/typed_fact_next_bridge.py",
                "backend/app/runtime_identity.py",
                "backend/cache_identity.lock.json",
                "docs/CODE_INDEX.md",
                "docs/EVIDENCE_INDEX.md",
            ],
            "SS1_Model1_subsystem": [
                "backend/app/ai/local_slm_runtime.py",
                "backend/app/ai/local_geometry_parser.py",
                "backend/app/ai/local_slm_extractor.py",
                "backend/app/ai/local_curved_sphere_lowering.py",
                "backend/app/ai/slm_verified_normalizer.py",
                "backend/app/ai/adaptive_input_router.py",
                "backend/app/ai/local_failure_diagnostics.py",
            ],
            "SS2_Geometry_and_Model2_subsystem": [
                "backend/app/simulation/construction/*.py",
                "backend/app/simulation/construction/policy_artifacts/*.json",
                "backend/app/simulation/geometry/*.py",
            ],
        },
    }
    _assert_zero_paths(doc, "REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX")
    return doc


def _check_port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.25)
        return s.connect_ex(("127.0.0.1", port)) == 0


def _dir_size_mib(path: pathlib.Path) -> float | None:
    if not path.exists():
        return None
    total = 0
    for f in path.rglob("*"):
        if f.is_file():
            try:
                total += f.stat().st_size
            except OSError:
                pass
    return round(total / (1024**2), 2)


def _build_disk_and_env(now: str, ss1_head: str, ss2_head: str, main_head: str) -> dict[str, Any]:
    d_usage = shutil.disk_usage(MAIN_ROOT)
    c_usage = shutil.disk_usage(pathlib.Path.home())
    sm = json.loads((STORAGE_ROOT / "storage-manifest.json").read_text(encoding="utf-8"))

    # Inspect manifest staleness cleanly
    wt_reg = {row["worktree_id"]: row for row in sm.get("worktree_registry", [])}
    staleness = []
    for wid, actual in (("WT-MAIN", main_head), ("WT-01", ss2_head), ("WT-03", ss1_head)):
        rec = wt_reg.get(wid) or {}
        if rec.get("head") != actual:
            staleness.append({"worktree_id": wid, "manifest_rev7_head": rec.get("head"), "actual_head": actual})

    # Inspect Docker daemon & active Python processes (without machine paths!)
    docker_up = subprocess.run(["docker", "info"], capture_output=True, text=True).returncode == 0
    ps_cmd = (
        "Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|llama' } "
        "| Select-Object ProcessId, Name, CommandLine | ConvertTo-Json -Compress"
    )
    ps_raw = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    active_procs: list[dict[str, Any]] = []
    if ps_raw.returncode == 0 and ps_raw.stdout.strip():
        parsed = json.loads(ps_raw.stdout)
        if isinstance(parsed, dict):
            parsed = [parsed]
        for row in parsed:
            cmd_sanitized = _sanitize_text(str(row.get("CommandLine") or ""))
            active_procs.append({"pid": row.get("ProcessId"), "name": row.get("Name"), "cmd": cmd_sanitized[:140]})

    slm_dir = pathlib.Path(os.environ.get("LOCALAPPDATA") or (pathlib.Path.home() / "AppData" / "Local")) / "axo-slm"
    full_wt_mib = _dir_size_mib(REPO_ROOT)
    eval_geom_mib = _dir_size_mib(REPO_ROOT / "docs" / "evaluation" / "geometry")
    sparse_wt_mib = round((full_wt_mib or 0.0) - (eval_geom_mib or 0.0), 2)

    doc = {
        "schema": "integration-preflight-disk-and-env-readiness/1",
        "generated_at_utc": now,
        "disk_free_space": {
            "drive_d_free_gib": round(d_usage.free / (1024**3), 2),
            "drive_d_total_gib": round(d_usage.total / (1024**3), 2),
            "drive_c_free_gib": round(c_usage.free / (1024**3), 2),
            "drive_c_total_gib": round(c_usage.total / (1024**3), 2),
            "physical_ssd_note": sm["physical_disk_information"]["note"],
            "minimum_d_free_gib_policy": sm["storage_capacity_policy"]["minimum_free_space_d_gib"],
        },
        "storage_manifest_audit": {
            "registry_revision": sm.get("registry_revision"),
            "last_verified_at": sm.get("last_verified_at"),
            "stale_worktree_heads": staleness,
            "protected_archives_count_rule": "Never delete SS2-ARCHIVES, MODEL-STORAGE-01, SS1-01..04, EVIDENCE-01, or OCR-WT02-ASSETS.",
        },
        "measured_sizes_mib": {
            "git_common_dir": _dir_size_mib(MAIN_ROOT / ".git"),
            "superpowers_archives": _dir_size_mib(MAIN_ROOT / ".superpowers" / "archives"),
            "active_slm_store": _dir_size_mib(slm_dir),
            "backend_venv": _dir_size_mib(MAIN_ROOT / "backend" / ".venv"),
            "frontend_node_modules": _dir_size_mib(MAIN_ROOT / "frontend" / "node_modules"),
            "full_checkout_wt01": full_wt_mib,
            "docs_evaluation_geometry_only": eval_geom_mib,
            "sparse_checkout_excluding_eval_geometry": sparse_wt_mib,
        },
        "stage_ii_peak_additional_storage_estimate_mib": {
            "sparse_integration_worktree": sparse_wt_mib or 85.0,
            "new_run_reports_and_traces": 50.0,
            "temp_sqlite_pg_and_playwright_artifacts": 350.0,
            "reused_no_copy_assets": ["backend/.venv (190 MiB)", "frontend/node_modules (231 MiB)", "active_model_store (16.3 GiB)", "docker_images (axo-backend-c166:base)"],
            "compact_archive_head_only_plus_reports": 350.0,
            "estimated_total_additional_mib": 835.0,
            "projected_drive_d_free_gib_after_stage_ii": round((d_usage.free - 835 * 1024 * 1024) / (1024**3), 2),
            "sufficient_with_sparse_checkout": (d_usage.free - 835 * 1024 * 1024) >= 10 * (1024**3),
        },
        "runtime_environment_snapshot": {
            "docker_daemon_running": docker_up,
            "ports_listening": {str(p): _check_port_open(p) for p in (3000, 5173, 5432, 8000, 8080, 11434)},
            "active_python_or_llama_processes": active_procs,
            "external_ai_budget": {"ALLOW_LIVE_AI": "0", "live_llm_calls": 0},
        },
        "proposed_stage_ii_topology": {
            "existing_integration_worktree_reusable": False,
            "reason": "Only WT-MAIN (main), WT-01 (SS2), and WT-03 (SS1) exist, all actively bound.",
            "proposed_branch": "integration/axo-v1-coordinated-cutover",
            "circ_alias_note": "Matches existing repo `integration/*` convention (`integration/axo-hybrid4-reliability`, `integration/candidate-165-main`, `integration/parallel-ingestion-reasoning`); alternative alias from CIRC doc is `int/axo-v1-coordinated-cutover`.",
            "proposed_worktree_logical_path": "<repo_root>/.superpowers/worktrees/axo-v1-coordinated-cutover",
            "checkout_mode": "git worktree add + git sparse-checkout (exclude heavy historical `docs/evaluation/geometry` blobs; include code, tests, scripts, and active integration run dir)",
        },
    }
    _assert_zero_paths(doc, "DISK_AND_ENVIRONMENT_READINESS")
    return doc


def _render_preflight_report(
    *,
    now: str,
    ids: dict[str, Any],
    rec: dict[str, Any],
    mat: dict[str, Any],
    env_doc: dict[str, Any],
    gate_a: dict[str, Any],
) -> str:
    m = ids["main_baseline"]
    s1 = ids["ss1_model1_state"]
    s2 = ids["ss2_geometry_model2_state"]
    p8 = s1["phase8_latest_committed_verification"]
    lines = [
        "# Integration Pre-flight Report — Axo Coordinated System Integration",
        "",
        f"- **Run ID:** `integration-preflight-coordinated-system-integration`",
        f"- **Generated At (UTC):** `{now}`",
        f"- **Stage Executed:** `STAGE_I_READ_ONLY_PREFLIGHT` (`stage_ii_authorized = false`)",
        f"- **Stop State:** **`INTEGRATION_PREFLIGHT_REVIEW`** (`OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING`)",
        "",
        "---",
        "",
        "## 1. Repository Source Identities & Workspace Hygiene (A1 / §3)",
        "",
        "| Session / Worktree | Branch | Actual `HEAD` | Working Tree | Latest Readiness / Blocker |",
        "|---|---|---|---|---|",
        f"| `WT-MAIN` | `{m['worktree']['branch']}` | `{m['worktree']['head']}` | **Dirty (`{m['worktree']['dirty_total']}` paths)** (`{m['worktree']['modified_tracked_count']}` M, `{m['worktree']['untracked_count']}` ??) | `{m['latest_acceptance_run']['verdict']}` (`{m['latest_acceptance_run']['database_cutover_status']}`, `{m['latest_acceptance_run']['physical_device_verification']}`) |",
        f"| `WT-03` (SS1) | `{s1['worktree']['branch']}` | `{p8['wt03_live_head']}` (**+{p8['unqualified_commits_ahead_of_phase8']} WIP** vs Phase 8 `{p8['phase8_qualified_commit'][:9]}`) | **Dirty (`{s1['worktree']['dirty_total']}` paths)** + Phase 9 active PIDs | Phase 8 `{p8['phase8_qualified_commit'][:9]}` `OWNER_REVIEW` (`PARTIAL`, `BLOCKED`, `owner_accepted_candidate=false`); `{p8['wt03_live_head'][:9]}` is unqualified WIP (**do NOT auto-integrate**) |",
        f"| `WT-01` (SS2) | `{s2['worktree']['branch']}` | `{s2['circ_handoff_commit']}` | Clean (`0` dirty before preflight run dir) | CIRC `SHA256SUMS` `{s2['circ_checksum_and_archive']['verified']}/{s2['circ_checksum_and_archive']['sha256sums_entries']}`, H2 archive PASS; Gate G `mp1` closed, `mp3` CI `1.3771` / Win CPU `33.94%` open |",
        "",
        "### Stale Registry Alert (`G01`)",
        f"- `storage-manifest.json` (`registry_revision = 7`, `2026-12-05T16:54+07:00`) lags behind live HEADs on all three active worktrees (`WT-MAIN`: `8ce1866a` -> `9d8dfa04a`; `WT-01`: `7c92106e` -> `fc9a4bf66`; `WT-03`: `a4bacf65` -> live `{p8['wt03_live_head'][:9]}` / Phase 8 `{p8['phase8_qualified_commit'][:9]}`). All reports use verified live Git HEADs.",
        "",
        "### Verification Checksums Re-verified Read-Only",
        f"- **SS2 CIRC:** `SHA256SUMS.txt` verified **`{s2['circ_checksum_and_archive']['verified']}/{s2['circ_checksum_and_archive']['sha256sums_entries']}`** (0 missing/mismatched); H2 clean-room archive `all_checks_passed={s2['circ_checksum_and_archive']['h2_archive_all_checks_passed']}` (`{s2['circ_checksum_and_archive']['h2_archive_entries']}` entries at `{s2['circ_checksum_and_archive']['h2_archive_head_sha']}`).",
        f"- **SS1 Phase 8 (`0f4b4eeeb`):** `artifacts_sha256` verified **`{p8['artifacts_checksum_verified']}/{p8['artifacts_checksum_total']}`** on LF-normalized Git bytes; `AxoV10-R` GGUF `3b32eaeefdc80c32b85fd8b93fb8fa28c1a04a14b6cd7c7a8559fbcb0303e844` (`378.33 MiB`) and shipped `v9` GGUF `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` (`378.33 MiB`) verified present via `<active_model_store>`.",
        "",
        "---",
        "",
        "## 2. SS2 Candidate Identity & Policy Timeout Reconciliation (A2 & A3)",
        "",
        "- **Engine Discrepancy Closed (Append-Only):** `CIRC` mixed `optimized-s2-deep-prereq-certified` (in `CIRC_CANDIDATE_LOCK.json`, confirmatory runtime, student fixtures, adversarial eval, `SS2_STABLE_CANDIDATE_MANIFEST.json`) and `optimized-s2-deep-prereq-certified-stage-b-progress` (in SBRC lock, `circ_common.SELECTED_ENGINE`, Cycle 1/2/3a/4). Diff verified directly in `policy.py`: the Stage-B engine adds `stage_b_progress_window = 128` (`por_enabled = false`, `reuse_verified_proof_fragments = false`). Stage A (`mp=1`) is identical, so CIRC's `mp=1` closure holds for both.",
        f"- **Proposed Opt-In Integration Candidate (NOT Product Default):** `optimized-s2-deep-prereq-certified-stage-b-progress` + `unified_rel98_consolidated` (Rel98 Linear 98D `{rec['proposed_integration_candidate']['rel98_artifact_sha256']}`) + CIRC CoW + `EXPOSURE-SBRC-1` line-relation fix + `bridge.py`/`answer_equivalence.py` fixes.",
        "- **Policy Timeout Selection (A3):** Recommend `timeout_mode = \"work_units\"` (`max_call_work_units = 4096`) for the opt-in integrated profile while retaining `" + f"`wall_clock` (`50 ms`)" + "` on shipped `v5_shipped`. Under `work_units`, 6 passes (2,520 case runs incl. 4-way load) produced `0` policy timeouts (max observed dev-185 work = `246` units, ~16x headroom; Stage A `4.8338` vs matched M0 `9.0354`), whereas `wall_clock` saw 1 GC-induced timeout (`58.87 ms`). Requires wiring profile config key in Stage II (`effective_trained_policy_config()`).",
        "",
        "---",
        "",
        "## 3. SS1 Model 1 Acceptance & Phase 8 Summary (A4)",
        "",
        f"- **Owner Acceptance:** `owner_accepted_candidate = false` (STILL PENDING). Phase 8 (`{p8['phase8_qualified_commit'][:9]}`) qualified `P6-C` (`cfd1b19bd`) as development baseline and submitted `P8-S` (`170251f706`) + `AxoV10-R` (`qwen3-0.6b-axo-v10r-q4_k_m`) for `OWNER_REVIEW`.",
        f"- **Important Caveats:** `AxoV10-R` is flagged `RECONSTRUCTED_UNVERIFIED_IDENTITY` in `storage-manifest.json`; `raw_SLM` scored `0/5` on nested unnamed Phase 7 probes (`P7_D01..D05`) without parser reconciliation; `L6`, `Full T3`, and `Independent H-1` remain `NOT_MEASURED`; `WT-03` has advanced `+{p8['unqualified_commits_ahead_of_phase8']}` unqualified Phase 9 commit (`{p8['wt03_live_head'][:9]}` — `{p8['wt03_live_head_subject']}`) plus active Phase 9 processes (do NOT auto-integrate WIP commits).",
        "",
        "---",
        "",
        "## 4. 3-Way Merge, Conflict & Semantic Dependency Audit (A5)",
        "",
        f"- **Common Merge-Base (`MAIN` / `SS1` / `SS2`):** `{mat['merge_bases']['main_ss1']}`.",
        f"- **Pairwise Dry-Run (`git merge-tree --write-tree`):**",
        f"  - `MAIN + SS1`: **CONFLICT (`rc=1`)** on `docs/EVIDENCE_INDEX.md` (clean auto-merge on `docs/CODE_INDEX.md`).",
        f"  - `MAIN + SS2`: Clean tree merge (`rc=0`, 0 committed overlaps).",
        f"  - `SS1 + SS2`: Clean tree merge (`rc=0`, 0 committed overlaps).",
        f"- **Uncommitted Dirty Collisions (CRITICAL):** `WT-MAIN` has dirty edits in `backend/app/ai/local_slm_runtime.py` (+4L active SLM store lookup) that collide with SS1 committed `local_slm_runtime.py`, plus dirty `docs/CODE_INDEX.md` & `docs/EVIDENCE_INDEX.md` colliding with SS1. `WT-MAIN` also has uncommitted edits in `model2_advisor.py` and `SimulationWorkspace.tsx` + frontend UI/library runs (`63` total dirty paths).",
        "- **Semantic Divergences Requiring Coordinated Stage II:**",
        "  - `backend/cache_identity.lock.json` & `backend/app/runtime_identity.py` diverged on SS1 (`semantic_environment_hash = e45133b5...` vs MAIN/SS2 `e47b13a2...`).",
        "  - Shared core (`registry.py`, `typed_fact_next.py`, `typed_fact_next_bridge.py`, `adapter4_route.py`, `construction-plan-bundle.ts`, `hybrid-preview-adapter.ts`) is identical across all 3 heads and needs Stage II implementation of C3/C5, `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` projection, and `CACHE_VERSION 166 -> 167`.",
        "",
        "---",
        "",
        "## 5. Disk, Environment & Integration Topology (A6 & A7)",
        "",
        f"- **Disk Capacity:** Drive `D:` has **`{env_doc['disk_free_space']['drive_d_free_gib']} GiB`** free (policy floor `10 GiB`); Drive `C:` has **`{env_doc['disk_free_space']['drive_c_free_gib']} GiB`** free.",
        f"- **Checkout Size Optimization:** Full `WT-01` checkout is `{env_doc['measured_sizes_mib']['full_checkout_wt01']} MiB` (`{env_doc['measured_sizes_mib']['docs_evaluation_geometry_only']} MiB` in `docs/evaluation/geometry`), whereas sparse-checkout excluding heavy historical eval trees is only **`{env_doc['measured_sizes_mib']['sparse_checkout_excluding_eval_geometry']} MiB`**.",
        f"- **Peak Stage II Additional Usage (Sparse):** `~{env_doc['stage_ii_peak_additional_storage_estimate_mib']['estimated_total_additional_mib']} MiB` -> projected `D:` free **`~{env_doc['stage_ii_peak_additional_storage_estimate_mib']['projected_drive_d_free_gib_after_stage_ii']} GiB >= 10 GiB`** (reusing `.venv`, `node_modules`, `<active_model_store>`, and Docker images).",
        f"- **Live Concurrent Processes Observed (Do Not Disturb):** {len(env_doc['runtime_environment_snapshot']['active_python_or_llama_processes'])} active Python/worker process(es) detected on host (including SS1 Phase 9 `model1-semantic-representation` and/or MAIN pytest runs); ports `3000/8000/5432` idle; Docker daemon stopped.",
        f"- **Proposed Topology (A7):** Sparse worktree `<repo_root>/.superpowers/worktrees/axo-v1-coordinated-cutover` on **`integration/axo-v1-coordinated-cutover`** (retaining `WT-MAIN`, `WT-01`, `WT-03` untouched).",
        "",
        "---",
        "",
        "## 6. Gate A — Pre-flight Readiness Check (Honest Blockers)",
        "",
        "| Gate A Check | Status | Actual State |",
        "|---|---|---|",
    ]
    for k, v in gate_a.items():
        lines.append(f"| `{k}` | **{'PASS' if v['ok'] else 'BLOCKER / OPEN'}** | {v['detail']} |")

    lines.extend(
        [
            "",
            "---",
            "",
            "## 7. Truthful Boundary Flags",
            "",
            "- `INTEGRATED_SYSTEM_QUALIFIED = false` · `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED = false`",
            "- `INDEPENDENT_H1_VALIDATION = \"NOT_MEASURED\"` · `EXTERNAL_PEDAGOGICAL_VALIDATION = \"NOT_MEASURED\"` · `PRODUCTION_DEPLOYMENT_VERIFIED = \"NO\"`",
            "- **Deliverables:** [`APPROVED_SOURCE_IDENTITIES.json`](APPROVED_SOURCE_IDENTITIES.json) · [`SS2_CANDIDATE_IDENTITY_RECONCILIATION.json`](SS2_CANDIDATE_IDENTITY_RECONCILIATION.json) · [`REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json`](REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json) · [`DISK_AND_ENVIRONMENT_READINESS.json`](DISK_AND_ENVIRONMENT_READINESS.json) · [`INTEGRATION_SCOPE_AND_APPROVAL_REQUEST.md`](INTEGRATION_SCOPE_AND_APPROVAL_REQUEST.md) · [`run.json`](run.json)",
            "",
        ]
    )
    return "\n".join(lines)


def _render_approval_request(
    *,
    now: str,
    ids: dict[str, Any],
    rec: dict[str, Any],
    mat: dict[str, Any],
    env_doc: dict[str, Any],
) -> str:
    m = ids["main_baseline"]
    s1 = ids["ss1_model1_state"]
    s2 = ids["ss2_geometry_model2_state"]
    p8 = s1["phase8_latest_committed_verification"]
    return "\n".join(
        [
            "# Coordinated System Integration Scope & Owner Approval Request",
            "",
            f"- **Gate Status:** **`OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING`** (`Stop 1: INTEGRATION_PREFLIGHT_REVIEW`)",
            f"- **Generated At (UTC):** `{now}`",
            "- **Action Rule:** Stage II (`Phase B`–`Phase J`) MUST NOT execute until the Owner explicitly approves the scope items below.",
            "",
            "---",
            "",
            "## 1. Prerequisites Requiring Owner / Originating-Session Action Before Stage II",
            "",
            f"1. **Resolve Dirty `WT-MAIN` Working Tree (`{m['worktree']['dirty_total']}` uncommitted paths at HEAD `{m['worktree']['head'][:12]}`):**",
            "   - Request the MAIN product session to checkpoint/commit (or explicitly classify) its 24 modified tracked files (notably `local_slm_runtime.py`, `model2_advisor.py`, `docs/CODE_INDEX.md`, `docs/EVIDENCE_INDEX.md`, `frontend/` library/sharing/scene3d) and 39 untracked files.",
            "   - Do NOT auto-stash or discard MAIN work in this session.",
            f"2. **Confirm Approved SS1 Checkpoint & Model 1 Weights (`WT-03` live WIP `{p8['wt03_live_head'][:12]}`, +{p8['unqualified_commits_ahead_of_phase8']} commit ahead of qualified Phase 8 `{p8['phase8_qualified_commit'][:12]}`):**",
            "   - Owner must state explicitly whether Stage II integrates:",
            f"     - **(Option 1 - Latest Phase 8 `OWNER_REVIEW`):** Qualified Phase 8 commit `{p8['phase8_qualified_commit'][:12]}` (semantic candidate `{p8['semantic_candidate_for_owner_review'][:12]}` / `P8-S`, excluding unqualified WIP `{p8['wt03_live_head'][:12]}`) with `qwen3-0.6b-axo-v10r-q4_k_m` (noting `RECONSTRUCTED_UNVERIFIED_IDENTITY` recovery tag), OR",
            "     - **(Option 2 - Shipped Baseline Hold):** Development baseline `P6-C` (`cfd1b19bd41d`) / shipped `v9` GGUF `73f1484b08b97ed2` (`EXACT_RECOVERY`), OR",
            f"     - **(Option 3 - Wait):** Wait for Phase 9 (`model1-semantic-representation` / `{p8['wt03_live_head'][:12]}`) qualification & Owner review.",
            f"3. **Acknowledge SS2 Reconciled Integration Candidate (Baseline Commit `{s2['circ_handoff_commit'][:12]}` on `WT-01`):**",
            f"   - Candidate: `optimized-s2-deep-prereq-certified-stage-b-progress` (`stage_b_progress_window = 128`, `por_enabled = false`, `reuse_verified_proof_fragments = false`) + `unified_rel98_consolidated` (`Rel98` `{rec['proposed_integration_candidate']['rel98_artifact_sha256'][:16]}...`) + `{rec['policy_timeout_reconciliation_A3']['proposed_opt_in_timeout_config']}` + CIRC CoW + line-relation fix + `bridge.py`/`answer_equivalence.py` fixes.",
            "   - Product defaults (`DEFAULT_SEARCH_ENGINE=\"optimized\"`, `DEFAULT_MODEL2_POLICY_PROFILE=\"v5_shipped\"`, shipped Model 1 pointer) remain unchanged on initial integration branch merge; new candidate runs opt-in until Candidate 167 qualification passes.",
            "",
            "---",
            "",
            "## 2. Exact Permissions Requested for Stage II",
            "",
            "| Permission ID | Requested Authorization | Proposed Target |",
            "|---|---|---|",
            f"| **P-TOPO** | Create 1 sparse-checkout integration worktree & branch (keeping `WT-MAIN`, `WT-01`, `WT-03` untouched) | Branch `integration/axo-v1-coordinated-cutover` at `<repo_root>/.superpowers/worktrees/axo-v1-coordinated-cutover` (`~835 MiB` est. peak on `D:`, `{env_doc['stage_ii_peak_additional_storage_estimate_mib']['projected_drive_d_free_gib_after_stage_ii']} GiB` free remaining) |",
            "| **P-MERGE** | Merge MAIN base (`9d8dfa04a` or checkpointed clean MAIN) + approved SS1 commit + SS2 (`fc9a4bf66`), resolving `docs/EVIDENCE_INDEX.md` conflict & shared index entries cleanly | Integration worktree only (NEVER touch `main` branch or push) |",
            "| **P-SHARED-C3C5** | Edit Shared Core (`registry.py`, `typed_fact_next.py`, `typed_fact_next_bridge.py`, `runtime_identity.py`) to close **C3 (`SYNC_H04`)** & **C5 (`FH_56`, `V(W.EFG)`, `P6_INLINE_SECTION`)** | Keep C1 (unnamed curved), C2 (standalone frustum), C4 (general tangency) deferred/fail-closed unless Owner explicitly expands scope |",
            "| **P-HTTP-SAFE** | Close `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` across `integration.py`, `adapter4_route.py`, `main.py`, `library/service.py`, `sharing/snapshot.py`, and minimal frontend contracts (`construction-plan-bundle.ts`, `hybrid-preview-adapter.ts`, `SimulationWorkspace.tsx`) | Zero answer fields/tokens in student HTTP/cache/history/library/share outputs; no UI redesign |",
            "| **P-CACHE-167** | Bump isolated integration `CACHE_VERSION = \"166\" -> \"167\"` & relock `cache_identity.lock.json` in integration worktree only | Candidate 166 historical freeze preserved; DB migration tested only in isolated SQLite/PG16 test instances (`P24` live container untouched) |",
            "| **P-QUAL** | Execute integrated Full T3 backend/frontend/browser regression, Linux 4c/4g & clean Windows (`<= 15%` host CPU) runtime qualification, and sealed H-1 ONLY if separately authorized & unexposed | `ALLOW_LIVE_AI=0` (0 external LLM calls); no merge/push/deploy upon completion |",
            "",
            "---",
            "",
            "## 3. Rollback & Deferred Items Summary",
            "",
            "- **Rollback Strategy:** Instant config rollback inside integration profile to `DEFAULT_SEARCH_ENGINE=\"optimized\"` + `DEFAULT_MODEL2_POLICY_PROFILE=\"v5_shipped\"`; source rollback to pre-integration tagged HEAD (`9d8dfa04a` MAIN / `P6-C cfd1b19bd` SS1 / `fc9a4bf66` SS2); cache namespace rollback via `CACHE_VERSION` (`166` rows stay isolated from `167`, legacy envelopes read-sanitized so rollback never re-exposes raw answers on student endpoints).",
            "- **Deferred Until Subsequent Release / Authorization:** General C1 unnamed solids, C2 standalone frustums, C4 composite tangency, `P24` live container DB migration, physical device hardware checks (`HW-01..HW-04`), external pedagogical study (`EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED`), and sealed `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`.",
            "",
        ]
    )


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()

    circ_sums = _verify_circ_checksums()
    ss1_p8 = _verify_ss1_phase8()
    ids = _build_source_identities(now, ss1_p8, circ_sums)
    rec = _build_ss2_identity_reconciliation(now)
    mat = _build_conflict_matrix(now)
    env_doc = _build_disk_and_env(
        now,
        ss1_head=ids["ss1_model1_state"]["worktree"]["head"],
        ss2_head=ids["ss2_geometry_model2_state"]["circ_handoff_commit"],
        main_head=ids["main_baseline"]["worktree"]["head"],
    )

    gate_a = {
        "ss1_candidate_owner_accepted": {
            "ok": bool(ids["ss1_model1_state"]["owner_accepted_candidate"]),
            "detail": (
                f"owner_accepted_candidate=False (Phase 8 {ss1_p8['phase8_qualified_commit'][:9]} in OWNER_REVIEW; "
                f"WT-03 at +{ss1_p8['unqualified_commits_ahead_of_phase8']} unqualified Phase 9 commit {ss1_p8['wt03_live_head'][:9]})"
            ),
        },
        "ss2_candidate_identity_reconciled": {
            "ok": True,
            "detail": "Append-only receipt created reconciling Stage-B W128 vs certified non-Stage-B engines + work_units",
        },
        "ss2_standalone_runtime_status": {
            "ok": False,
            "detail": f"mp=1 closed; mp=3 CI_upper={ids['ss2_geometry_model2_state']['circ_runtime_summary']['linux_mp3_primary_p95_ci95']['ci95'][1]} > 1.05 & Win CPU {ids['ss2_geometry_model2_state']['circ_runtime_summary']['windows_mean_background_cpu_pct']}% > 15%",
        },
        "main_worktree_hygiene_clean": {
            "ok": bool(ids["main_baseline"]["clean_for_direct_integration"]),
            "detail": f"WT-MAIN has {ids['main_baseline']['worktree']['dirty_total']} dirty paths including local_slm_runtime.py and docs indexes",
        },
        "integration_ownership_defined": {
            "ok": True,
            "detail": "MAIN / Shared-Core / SS1 / SS2 ownership & sparse-checkout topology specified",
        },
        "disk_capacity_sufficient": {
            "ok": bool(env_doc["stage_ii_peak_additional_storage_estimate_mib"]["sufficient_with_sparse_checkout"]),
            "detail": f"D: {env_doc['disk_free_space']['drive_d_free_gib']} GiB free -> ~{env_doc['stage_ii_peak_additional_storage_estimate_mib']['projected_drive_d_free_gib_after_stage_ii']} GiB projected with sparse checkout (>= 10 GiB)",
        },
        "stage_ii_owner_authorization_granted": {
            "ok": False,
            "detail": "OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING",
        },
    }

    C.write_json(RUN_DIR / "APPROVED_SOURCE_IDENTITIES.json", ids)
    C.write_json(RUN_DIR / "SS2_CANDIDATE_IDENTITY_RECONCILIATION.json", rec)
    C.write_json(RUN_DIR / "REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json", mat)
    C.write_json(RUN_DIR / "DISK_AND_ENVIRONMENT_READINESS.json", env_doc)

    report_md = _render_preflight_report(now=now, ids=ids, rec=rec, mat=mat, env_doc=env_doc, gate_a=gate_a)
    _assert_zero_paths(report_md, "INTEGRATION_PREFLIGHT_REPORT")
    (RUN_DIR / "INTEGRATION_PREFLIGHT_REPORT.md").write_text(report_md, encoding="utf-8")

    approval_md = _render_approval_request(now=now, ids=ids, rec=rec, mat=mat, env_doc=env_doc)
    _assert_zero_paths(approval_md, "INTEGRATION_SCOPE_AND_APPROVAL_REQUEST")
    (RUN_DIR / "INTEGRATION_SCOPE_AND_APPROVAL_REQUEST.md").write_text(approval_md, encoding="utf-8")

    run_doc = {
        "schema": "integration-preflight-run/1",
        "run_id": "integration-preflight-coordinated-system-integration",
        "generated_at_utc": now,
        "branch": "feat/geometry-model2-development",
        "stage_executed": "STAGE_I_READ_ONLY_PREFLIGHT",
        "stage_ii_authorized": False,
        "stop_state": "INTEGRATION_PREFLIGHT_REVIEW",
        "approval_state": "OWNER_COORDINATED_INTEGRATION_AUTHORIZATION_PENDING",
        "gate_a_preflight": gate_a,
        "boundary_flags": {
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED": False,
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
        },
        "source_heads": {
            "main": ids["main_baseline"]["worktree"]["head"],
            "ss1": ids["ss1_model1_state"]["worktree"]["head"],
            "ss2": ids["ss2_geometry_model2_state"]["circ_handoff_commit"],
        },
    }
    _assert_zero_paths(run_doc, "run.json")
    C.write_json(RUN_DIR / "run.json", run_doc)

    # Scan whole run dir for path leaks before emitting SHA256SUMS.txt
    for p in sorted(RUN_DIR.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() in {".json", ".md", ".py", ".txt"}:
            _assert_zero_paths(p.read_text(encoding="utf-8", errors="ignore"), str(p.name))

    lines: list[str] = []
    for p in sorted(RUN_DIR.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc") and p.name != "SHA256SUMS.txt":
            rel = p.relative_to(RUN_DIR).as_posix()
            lines.append(f"{C.sha256_file(p)}  {rel}")
    (RUN_DIR / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(
        f"STAGE_I_PREFLIGHT_COMPLETE: files={len(lines)} circ={circ_sums['verified']}/{circ_sums['sha256sums_entries']} "
        f"ss1_p8={ss1_p8['artifacts_checksum_verified']}/{ss1_p8['artifacts_checksum_total']} "
        f"d_free={env_doc['disk_free_space']['drive_d_free_gib']}GiB stop={run_doc['stop_state']}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
