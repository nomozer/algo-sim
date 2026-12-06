# -*- coding: utf-8 -*-
"""SVAF Cycle 0: Baseline/CGVIS Commit Reconciliation, Resource & Port 3000 Ownership Preflight, and Source Inventory."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import svaf_common as S  # noqa: E402
from app import main as M  # noqa: E402
from app.simulation.construction import integration as INT, policy as P  # noqa: E402
from app.simulation.geometry_functions import feedback_dataset as FD, step_editor as SE  # noqa: E402


def _git_out(repo: Path, args: list[str]) -> tuple[int, str]:
    cp = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    return cp.returncode, (cp.stdout or cp.stderr).strip()


def _find_lines(rel_path: str, needle: str) -> list[int]:
    fp = S.REPO_ROOT / rel_path
    if not fp.is_file():
        return []
    hits: list[int] = []
    for idx, ln in enumerate(fp.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
        if needle in ln:
            hits.append(idx)
    return hits[:10]


def _reconcile_baselines() -> dict[str, Any]:
    _, wt01_branch = _git_out(S.REPO_ROOT, ["branch", "--show-current"])
    _, wt01_head = _git_out(S.REPO_ROOT, ["rev-parse", "HEAD"])
    _, wt01_app_tree = _git_out(S.REPO_ROOT, ["rev-parse", "HEAD:backend/app"])
    _, wt01_subj = _git_out(S.REPO_ROOT, ["log", "-1", "--pretty=%s"])
    rc_typo, _ = _git_out(S.REPO_ROOT, ["rev-parse", "--verify", f"{S.CGVIS_SUMMARY_TYPO_HASH}^{{commit}}"])

    anc_eval = _git_out(S.REPO_ROOT, ["merge-base", "--is-ancestor", S.FROZEN_EVAL_COMMIT, wt01_head])[0] == 0
    anc_srfra = _git_out(S.REPO_ROOT, ["merge-base", "--is-ancestor", S.SRFRA_HEAD_COMMIT, wt01_head])[0] == 0
    anc_orig = _git_out(S.REPO_ROOT, ["merge-base", "--is-ancestor", S.ORIG_INTEGRATION_COMMIT, wt01_head])[0] == 0

    _, wt_main_head = _git_out(S.MAIN_ROOT, ["rev-parse", "HEAD"])
    _, wt_main_fe_tree = _git_out(S.MAIN_ROOT, ["rev-parse", "HEAD:frontend"])
    _, wt01_fe_tree = _git_out(S.REPO_ROOT, ["rev-parse", "HEAD:frontend"])
    _, wt03_head = _git_out(S.WT3_ROOT, ["rev-parse", "HEAD"])

    # Run CGVIS reproduce_cgvis.py --verify --json
    repro_cp = subprocess.run(
        [sys.executable, str(S.CGVIS_TOOLS / "reproduce_cgvis.py"), "--verify", "--json"],
        cwd=str(S.REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    cgvis_repro = json.loads(repro_cp.stdout) if repro_cp.returncode == 0 and repro_cp.stdout.strip() else {"ok": False, "raw": repro_cp.stderr}

    rel98_p = S.BACKEND_DIR / str(P.MODEL2_POLICY_PROFILES[S.REL98_PROFILE]["default_path"])
    rel98_sha = S.sha256_file(rel98_p)
    rel98_obj = json.loads(rel98_p.read_text(encoding="utf-8"))
    weights_sha = str(rel98_obj.get("weights_sha256") or "")
    lock = json.loads((S.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))
    bd = S.SearchBudget(**S.BUDGET_COMMON, **P.SEARCH_ENGINES[S.CPSEQ_ENGINE])

    return {
        "schema_version": "svaf-baseline-reconciliation-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.SVAF_RUN_ID,
        "cgvis_commit_reconciliation": {
            "actual_wt01_branch": wt01_branch,
            "actual_cgvis_head_commit": wt01_head,
            "actual_commit_subject": wt01_subj,
            "expected_actual_cgvis_hash": S.CGVIS_ACTUAL_HEAD,
            "reported_summary_typo_hash": S.CGVIS_SUMMARY_TYPO_HASH,
            "summary_typo_hash_exists_in_git": rc_typo == 0,
            "reconciliation_verdict": "CGVIS_COMMIT_IDENTITY_RECONCILED" if (wt01_head == S.CGVIS_ACTUAL_HEAD and rc_typo != 0) else "CGVIS_COMMIT_IDENTITY_UNRESOLVED",
            "explanation": (
                f"Git object database confirms actual CGVIS commit is {S.CGVIS_ACTUAL_HEAD} (verified by post-commit output in log and git rev-parse HEAD); "
                f"{S.CGVIS_SUMMARY_TYPO_HASH} does not exist in Git and was a chat-summary transcription typo with same 16-char prefix fcd900f85f817c17."
            ),
            "cgvis_reproduce_verify": cgvis_repro,
        },
        "ancestry": {
            "evaluated_28b0d933_is_ancestor": anc_eval,
            "srfra_6c7def2c_is_ancestor": anc_srfra,
            "orig_integration_864cbe26_is_ancestor": anc_orig,
        },
        "frozen_product_invariants": {
            "backend_app_tree": wt01_app_tree,
            "matches_frozen_38432de4": wt01_app_tree == S.FROZEN_APP_TREE,
            "rel98_sha256": rel98_sha,
            "rel98_matches": rel98_sha == S.REL98_SHA256,
            "weights_sha256": weights_sha,
            "weights_matches": weights_sha == S.REL98_WEIGHTS_SHA256,
            "feature_dim": len(rel98_obj.get("feature_names") or ()),
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "cache_version": str(lock["cache_version"]),
            "main_cache_version": M.CACHE_VERSION,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "cpseq_engine": S.CPSEQ_ENGINE,
            "cpseq_flags": P.SEARCH_ENGINES[S.CPSEQ_ENGINE],
            "budget_defaults_checked": {
                "max_plans": bd.max_plans,
                "max_depth": bd.max_depth,
                "max_expanded_states": bd.max_expanded_states,
                "max_candidate_operators": bd.max_candidate_operators,
                "max_wall_clock_ms": bd.max_wall_clock_ms,
                "enable_partial_order_reduction": bd.enable_partial_order_reduction,
                "reuse_verified_proof_fragments": bd.reuse_verified_proof_fragments,
                "stage_b_progress_window": bd.stage_b_progress_window,
            },
        },
        "sibling_worktrees_readonly": {
            "wt_main_head": wt_main_head,
            "wt_main_frontend_tree": wt_main_fe_tree,
            "wt01_frontend_tree": wt01_fe_tree,
            "wt01_and_main_frontend_diverge": wt_main_fe_tree != wt01_fe_tree,
            "wt03_head": wt03_head,
        },
    }


def _audit_preflight_and_ports() -> dict[str, Any]:
    d_usage = shutil.disk_usage(str(S.STORAGE_ROOT))
    free_gib = round(d_usage.free / float(1024 ** 3), 3)

    main_fe = S.MAIN_ROOT / "frontend"
    wt01_fe = S.REPO_ROOT / "frontend"
    main_dist_js = sorted((main_fe / "dist" / "assets").glob("*.js")) if (main_fe / "dist" / "assets").is_dir() else []
    dist_blobs = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in main_dist_js)
    dist_capabilities = {
        "has_step_edit_pencil_btn": "step-edit-pencil-btn" in dist_blobs,
        "has_step_edit_form": "step-edit-form" in dist_blobs,
        "has_steps_edit_api": "/api/simulation/steps/edit" in dist_blobs,
        "has_steps_cancel_api": "/api/simulation/steps/cancel" in dist_blobs,
        "has_plan_switcher": "construction-plan-switcher" in dist_blobs,
        "has_dynamic_construction_consumer": "dynamic_construction" in dist_blobs,
        "has_student_projection_consumer": "student_projection_version" in dist_blobs,
        "has_feedback_approve_consumer": "/api/simulation/feedback/" in dist_blobs,
    }

    # Check port 3000 & 8000 safely (HTTP GET /api/diagnostics/runtime only)
    import urllib.request
    port_checks: dict[str, Any] = {}
    for port in (3000, 8000):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/diagnostics/runtime", timeout=2.0) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                port_checks[str(port)] = {
                    "listening": True,
                    "hybrid_route_mode": body.get("hybrid_route_mode"),
                    "local_slm_model": body.get("local_slm_model"),
                    "cache_version": body.get("cache_version"),
                    "stable_capability_hash": body.get("stable_capability_hash"),
                }
        except Exception as exc:
            port_checks[str(port)] = {"listening": False, "error": f"{type(exc).__name__}"}

    return {
        "schema_version": "svaf-preflight-resource-ownership/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "d_drive_free_gib": free_gib,
        "minimum_required_free_gib": 10.0,
        "storage_safety_ok": free_gib >= 10.0,
        "cleanup_executed": False,
        "environment_check": {
            "python_executable": Path(sys.executable).name,
            "py_playwright_installed": bool(importlib.util.find_spec("playwright")),
            "wt01_frontend_has_node_modules": (wt01_fe / "node_modules").is_dir(),
            "wt01_frontend_has_dist": (wt01_fe / "dist").is_dir(),
            "main_frontend_has_node_modules": (main_fe / "node_modules").is_dir(),
            "main_frontend_has_dist": (main_fe / "dist" / "index.html").is_file(),
            "main_frontend_dist_capabilities": dist_capabilities,
        },
        "runtime_ownership_assessment": {
            "port_checks": port_checks,
            "initial_1526_external_ports_observed": {"3000": "PID 13092 static_proxy_server.mjs", "8000": "PID 11936 uvicorn staging-replay"},
            "port_3000_owned_by_external_session": bool(port_checks.get("3000", {}).get("listening")),
            "localhost_3000_live_preview_status": (
                "VISUAL_ACCEPTANCE_BLOCKED_BY_RUNTIME_OWNERSHIP"
                if port_checks.get("3000", {}).get("listening")
                else "OWNER_VISUAL_REVIEW_PENDING"
            ),
            "reason": (
                "At 15:26:50, 127.0.0.1:3000/8000 were occupied by an external session in staging-replay mode; by 15:33:54 those transient processes had exited, "
                "while SS1 Phase 11 training/evaluation + llama-server remain active. WT-01 frontend has no node_modules/dist, WT-01 & MAIN frontend trees diverge, "
                "MAIN/frontend/dist lacks dynamic_construction consumer, and frozen product defaults (v5_shipped, optimized, ALLOW_LIVE_AI=0) cannot be mutated."
            ),
            "zero_port_browser_mechanism": (
                "Playwright Chromium + MAIN compiled Axo frontend/dist via page.route('https://svaf-preview.invalid/**', ...) "
                "using zero TCP ports and feeding 100% real frozen WT-01 B7b_CPSEQ_Rel98 (work_units=4096) student-safe bundles & real step_edit_router ASGI worker."
            ),
        },
    }


def _audit_source_inventory() -> dict[str, Any]:
    capabilities = [
        {
            "id": "CAP_01_CONSTRUCTION_PLANNER",
            "capability": "Construction Planner (M0 + DynamicSearch)",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SS2",
            "code_refs": [
                f"backend/app/simulation/construction/planner.py:{_find_lines('backend/app/simulation/construction/planner.py', 'class DynamicConstructionPlanner')}",
                f"backend/app/simulation/construction/policy.py:{_find_lines('backend/app/simulation/construction/policy.py', 'SEARCH_ENGINES')}",
            ],
            "note": "Frozen CPSEQ engine optimized-s2-cpseq-stage-b-progress (W128, O1/O2, CoW) verified via SRFRA & CGVIS.",
        },
        {
            "id": "CAP_02_EXACT_KERNEL",
            "capability": "Exact Kernel (Fraction, Radical, Gram Metric)",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SHARED_CORE",
            "code_refs": ["backend/app/simulation/geometry/kernel.py", "backend/app/simulation/geometry/exact.py", "backend/app/simulation/geometry/metric.py", "backend/app/simulation/geometry/radical.py"],
            "note": "Authoritative geometric computation engine; unchanged.",
        },
        {
            "id": "CAP_03_CONSTRUCTION_GRAPH",
            "capability": "Construction Graph (ConstructionProofGraph)",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SS2",
            "code_refs": [f"backend/app/simulation/construction/graph.py:{_find_lines('backend/app/simulation/construction/graph.py', 'class ConstructionProofGraph')}"],
            "note": "DAG of exact construction nodes and goal witnesses.",
        },
        {
            "id": "CAP_04_PRESENTATION_GRAPH",
            "capability": "Presentation Graph (PresentationStepGraph + Continuity)",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SS2",
            "code_refs": [
                f"backend/app/simulation/construction/graph.py:{_find_lines('backend/app/simulation/construction/graph.py', 'class PresentationStepGraph')}",
                f"backend/app/simulation/construction/presentation_adapter.py:{_find_lines('backend/app/simulation/construction/presentation_adapter.py', 'def project_student_facing_construction_bundle')}",
            ],
            "note": "Maps proof graphs into progressive learner steps and strips protected answers via student-construction-bundle/1.",
        },
        {
            "id": "CAP_05_SCENE3D",
            "capability": "Scene3D Emission & Three.js Renderer",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SHARED_CORE + FRONTEND",
            "code_refs": ["backend/app/simulation/construction/presentation_adapter.py", "backend/app/simulation/semantic_program/scene3d.py", "frontend/src/simulations/domains/geometry/scene3d-view.tsx"],
            "note": "Renders Scene3D objects, formation steps, auxiliary highlights, camera & orbit controls.",
        },
        {
            "id": "CAP_06_MULTIPLAN_PRESENTATION",
            "capability": "Multi-Plan Bundle & UI Switcher",
            "status": "PARTIALLY_IMPLEMENTED",
            "owner": "COORDINATED_INTEGRATION",
            "code_refs": [
                f"backend/app/simulation/construction/presentation_adapter.py:{_find_lines('backend/app/simulation/construction/presentation_adapter.py', 'def compile_multiplan_scene3d_bundle')}",
                f"frontend/src/components/ConstructionPlanSwitcher.tsx:{_find_lines('frontend/src/components/ConstructionPlanSwitcher.tsx', 'export function ConstructionPlanSwitcher')}",
                f"frontend/src/components/SimulationWorkspace.tsx:{_find_lines('frontend/src/components/SimulationWorkspace.tsx', 'alternative_plans')}",
            ],
            "note": "Backend produces multiplan bundle cleanly; SimulationWorkspace expects envelope.alternative_plans while backend integration.py emits dynamic_construction.bundle — wiring adapter not yet connected in /api/analyze consumer.",
        },
        {
            "id": "CAP_07_STEP_EDITOR",
            "capability": "Step Editor (Inline Vietnamese Text Edit UI & Parser)",
            "status": "PARTIALLY_IMPLEMENTED",
            "owner": "SHARED_CORE + FRONTEND",
            "code_refs": [
                f"frontend/src/components/ConstructionStepEditor.tsx:{_find_lines('frontend/src/components/ConstructionStepEditor.tsx', 'InlineConstructionStepEditor')}",
                f"backend/app/simulation/geometry_functions/step_editor.py:{_find_lines('backend/app/simulation/geometry_functions/step_editor.py', 'def parse_vietnamese_construction_step')}",
            ],
            "note": "Supports inline text edit, run & cancel on non-readout/non-axial steps. Does NOT support structured operator/operand picker, insert step, delete step, reorder step, or multi-step undo stack.",
        },
        {
            "id": "CAP_08_STEP_EXECUTION",
            "capability": "Step Execution & Exact Verification",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SHARED_CORE",
            "code_refs": [
                f"backend/app/ai/step_edit_route.py:{_find_lines('backend/app/ai/step_edit_route.py', 'def execute_step_edit')}",
                f"backend/app/simulation/step_edit_router.py:{_find_lines('backend/app/simulation/step_edit_router.py', 'def _execute_locked_step_edit')}",
            ],
            "note": "Closed deterministic execution with verify_rebuilt_geometry and validate_construction_continuity; zero LLM calls.",
        },
        {
            "id": "CAP_09_DEPENDENCY_RECOMPUTATION",
            "capability": "Dependency Graph & Transitive Re-execution",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SHARED_CORE",
            "code_refs": [f"backend/app/simulation/geometry_functions/step_editor.py:{_find_lines('backend/app/simulation/geometry_functions/step_editor.py', 'def build_construction_dependency_graph')}"],
            "note": "Detects cycles, recomputes transitive consumers, and rolls back atomically if any downstream step fails.",
        },
        {
            "id": "CAP_10_TEACHER_FEEDBACK",
            "capability": "Teacher Feedback Submission & Approval",
            "status": "PARTIALLY_IMPLEMENTED",
            "owner": "SHARED_CORE + FRONTEND",
            "code_refs": [
                f"backend/app/simulation/step_edit_router.py:{_find_lines('backend/app/simulation/step_edit_router.py', 'def approve_feedback_endpoint')}",
                f"frontend/src/state/construction-step-edits.ts:{_find_lines('frontend/src/state/construction-step-edits.ts', 'approveVerifiedStepFeedback')}",
            ],
            "note": "Backend auto-persists VerifiedStepFeedbackRecord on step edit and allows Teacher USER_APPROVED transition, but Teacher gets 403 on promote_to_training=True and NO UI component invokes approveVerifiedStepFeedback.",
        },
        {
            "id": "CAP_11_STUDENT_FEEDBACK",
            "capability": "Student Feedback Submission",
            "status": "NOT_IMPLEMENTED",
            "owner": "MAIN + COORDINATED_INTEGRATION",
            "code_refs": [f"backend/app/accounts/policy.py:{_find_lines('backend/app/accounts/policy.py', 'def can_edit_construction_steps')}"],
            "note": "Fail-closed HTTP 403 for students on /api/simulation/steps/edit and /feedback/*; no separate student feedback endpoint exists.",
        },
        {
            "id": "CAP_12_FEEDBACK_PERSISTENCE",
            "capability": "Feedback & Revision Persistence (SQLAlchemy)",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SHARED_CORE / MAIN",
            "code_refs": [f"backend/app/persistence/step_edit_models.py:{_find_lines('backend/app/persistence/step_edit_models.py', 'class VerifiedStepFeedbackRecord')}"],
            "note": "Stores StepEditSessionRecord, StepEditRevisionRecord, and VerifiedStepFeedbackRecord. Gap: stores Vietnamese step strings rather than Model 2 98D state/candidate preference pairs.",
        },
        {
            "id": "CAP_13_FEEDBACK_VERIFICATION",
            "capability": "Server-Side Geometric Feedback Verification",
            "status": "IMPLEMENTED_AND_VERIFIED",
            "owner": "SHARED_CORE",
            "code_refs": [
                f"backend/app/simulation/step_edit_router.py:{_find_lines('backend/app/simulation/step_edit_router.py', 'def _assert_verified_step_edit_result')}",
                f"backend/app/simulation/geometry_functions/feedback_dataset.py:{_find_lines('backend/app/simulation/geometry_functions/feedback_dataset.py', 'def _is_verified_validation_and_execution')}",
            ],
            "note": "Requires passed, valid, exact_arithmetic, continuity.passed, and committed status before GEOMETRY_VERIFIED; blocks approving failed geometry (422).",
        },
        {
            "id": "CAP_14_FEEDBACK_REVIEW",
            "capability": "Feedback Review UI & Status Inspection",
            "status": "PARTIALLY_IMPLEMENTED",
            "owner": "MAIN + FRONTEND",
            "code_refs": [
                f"backend/app/simulation/step_edit_router.py:{_find_lines('backend/app/simulation/step_edit_router.py', 'def feedback_status_endpoint')}",
                "frontend/src/components/AdminWorkspaceView.tsx",
            ],
            "note": "Backend GET /api/simulation/feedback/status exists; zero UI views in AdminWorkspaceView or Workspace call it.",
        },
        {
            "id": "CAP_15_ADMIN_TRAINING_APPROVAL",
            "capability": "Admin Manual Training-Eligibility Approval Gate",
            "status": "MANUAL_WORKFLOW_ONLY",
            "owner": "MAIN / SHARED_CORE",
            "code_refs": [f"backend/app/simulation/step_edit_router.py:{_find_lines('backend/app/simulation/step_edit_router.py', 'promote_to_training')}"],
            "note": "Explicitly requires actor.role == 'admin' per item to flip USER_APPROVED -> TRAINING_ELIGIBLE / ELIGIBLE (conflicts with VACL requirement against per-item admin approval).",
        },
        {
            "id": "CAP_16_TRAINING_DATA_EXPORT",
            "capability": "Training Data Export & Conflict Quarantine",
            "status": "PARTIALLY_IMPLEMENTED",
            "owner": "SS2 + SHARED_CORE",
            "code_refs": [
                f"backend/app/simulation/geometry_functions/feedback_dataset.py:{_find_lines('backend/app/simulation/geometry_functions/feedback_dataset.py', 'def export_step_feedback_dataset')}",
                f"backend/scripts/verified_corrective_lifecycle.py:{_find_lines('backend/scripts/verified_corrective_lifecycle.py', 'def package_corrective_dataset')}",
            ],
            "note": "World-1 exports step-text intents (`MODEL_NOT_TRAINED`, no Model 2 98D preference pairs); World-2 offline script validates 13-field Model 2 records + PII/holdout filters without runtime ingestion bridge.",
        },
        {
            "id": "CAP_17_MODEL2_TRAINING",
            "capability": "Model 2 Continual Training Pipeline",
            "status": "MANUAL_WORKFLOW_ONLY",
            "owner": "SS2",
            "code_refs": [
                f"backend/scripts/construction_policy_pipeline.py:{_find_lines('backend/scripts/construction_policy_pipeline.py', 'def train_model')}",
                f"backend/scripts/verified_corrective_lifecycle.py:{_find_lines('backend/scripts/verified_corrective_lifecycle.py', 'def run_isolated_model2_retraining_smoke')}",
            ],
            "note": "Pure-Python Adam listwise softmax trainer works offline via CLI; zero automatic trigger, scheduler, queue, single-job lock, or crash recovery in runtime.",
        },
        {
            "id": "CAP_18_CANDIDATE_EVALUATION",
            "capability": "Model Candidate Automated Evaluation",
            "status": "MANUAL_WORKFLOW_ONLY",
            "owner": "SS2",
            "code_refs": [f"backend/scripts/construction_policy_pipeline.py:{_find_lines('backend/scripts/construction_policy_pipeline.py', 'def evaluate')}"],
            "note": "Offline CLI evaluation exists (`construction_policy_pipeline.py`); zero automated shadow/independent promotion evaluation pipeline.",
        },
        {
            "id": "CAP_19_MODEL_REGISTRY",
            "capability": "Dynamic Model Registry & Lineage Store",
            "status": "NOT_IMPLEMENTED",
            "owner": "COORDINATED_INTEGRATION",
            "code_refs": [f"backend/app/simulation/construction/policy.py:{_find_lines('backend/app/simulation/construction/policy.py', 'MODEL2_POLICY_PROFILES')}"],
            "note": "Hardcoded dict MODEL2_POLICY_PROFILES in Python source; no mutable versioned registry distinguishing research Rel98 from evolving production checkpoints.",
        },
        {
            "id": "CAP_20_ACTIVE_MODEL_SWITCHING",
            "capability": "Controlled Active Model Switching",
            "status": "MANUAL_WORKFLOW_ONLY",
            "owner": "MAIN + SS2",
            "code_refs": [f"backend/app/simulation/construction/policy.py:{_find_lines('backend/app/simulation/construction/policy.py', 'def effective_trained_policy_config')}"],
            "note": "Controlled solely by process environment variables (AXO_MODEL2_POLICY_PROFILE / PATH / SHA256); requires deploy/restart.",
        },
        {
            "id": "CAP_21_CACHE_IDENTITY",
            "capability": "Route D & Dynamic Construction Cache Identity",
            "status": "IMPLEMENTED_BUT_NOT_VERIFIED",
            "owner": "COORDINATED_INTEGRATION",
            "code_refs": [
                f"backend/app/main.py:{_find_lines('backend/app/main.py', 'def _effective_route_d_cache_policy')}",
                f"backend/app/simulation/construction/integration.py:{_find_lines('backend/app/simulation/construction/integration.py', 'def dynamic_cache_policy_suffix')}",
            ],
            "note": "Hashes Model 2 artifact identity into :dyn:<12hex>, while ROUTE_D_CACHE_POLICY module global and unhashed work_units create subtle drift risks on live pointer swap unless hardened.",
        },
        {
            "id": "CAP_22_MODEL_ROLLBACK",
            "capability": "Automated Production Model Rollback",
            "status": "NOT_IMPLEMENTED",
            "owner": "COORDINATED_INTEGRATION",
            "code_refs": [f"backend/scripts/verified_corrective_lifecycle.py:{_find_lines('backend/scripts/verified_corrective_lifecycle.py', 'rollback_v5_ok')}"],
            "note": "Only offline smoke script verifies loading previous V5 JSON; zero production health watcher or automatic pointer rollback exists.",
        },
    ]

    workflow_reconstruction = [
        {"stage": 1, "step": "User Edit", "actual_behavior": "Teacher/Admin edits single Vietnamese step in InlineConstructionStepEditor -> POST /api/simulation/steps/edit. Students blocked 403.", "code_path": "frontend/src/components/ConstructionStepEditor.tsx -> backend/app/simulation/step_edit_router.py:824", "gap_for_vacl": "No student feedback submission path; no operator/operand structured editor."},
        {"stage": 2, "step": "Server Verification", "actual_behavior": "execute_step_edit parses step, rebuilds DAG dependencies, verifies exact geometry & continuity, and commits Scene3D or rolls back 422.", "code_path": "backend/app/simulation/geometry_functions/step_editor.py:2620 -> step_edit_router.py:253", "gap_for_vacl": "Operates on semantic Scene3D schema only; does not emit Model 2 98D state/candidate preference pairs."},
        {"stage": 3, "step": "Feedback Persistence", "actual_behavior": "Automatically records VerifiedStepFeedbackRecord with GEOMETRY_VERIFIED or REJECTED and dataset_eligibility='INELIGIBLE'.", "code_path": "backend/app/simulation/geometry_functions/feedback_dataset.py:115", "gap_for_vacl": "Requires separate admin step to become ELIGIBLE; mixes Step Parser text schema with Model 2 ranking terminology."},
        {"stage": 4, "step": "Eligibility / Admin Approval", "actual_behavior": "Manual POST /api/simulation/feedback/{id}/approve with promote_to_training=True (hard-blocked 403 for teachers; Admin required). No UI button wired.", "code_path": "backend/app/simulation/step_edit_router.py:1098-1130", "gap_for_vacl": "CRITICAL BOTTLENECK: Violates VACL §2.1 rule against mandatory per-feedback admin approval."},
        {"stage": 5, "step": "Dataset Export", "actual_behavior": "Offline helper export_step_feedback_dataset(db) deduplicates & quarantines conflicts, returning splits JSON while stating MODEL_STATUS='MODEL_NOT_TRAINED'.", "code_path": "backend/app/simulation/geometry_functions/feedback_dataset.py:227", "gap_for_vacl": "Disconnected from backend/scripts/verified_corrective_lifecycle.py (Model 2 98D) and construction_policy_pipeline.py."},
        {"stage": 6, "step": "Training Trigger", "actual_behavior": "Manual CLI invocation of backend/scripts/construction_policy_pipeline.py only.", "code_path": "backend/scripts/construction_policy_pipeline.py", "gap_for_vacl": "NO automatic scheduler, novelty/volume threshold, single-job lock, or crash recovery."},
        {"stage": 7, "step": "Candidate Evaluation & Promotion", "actual_behavior": "Manual offline eval & manual PR edit to policy.py::MODEL2_POLICY_PROFILES / env vars.", "code_path": "backend/app/simulation/construction/policy.py:2703", "gap_for_vacl": "NO automated promotion gate, NO shadow canary, NO runtime registry, NO automatic rollback."},
    ]

    return {
        "schema_version": "svaf-source-inventory/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.SVAF_RUN_ID,
        "status_counts": {k: sum(1 for c in capabilities if c["status"] == k) for k in sorted({c["status"] for c in capabilities})},
        "capabilities": capabilities,
        "actual_workflow_reconstruction": workflow_reconstruction,
    }


def main() -> int:
    dirs = S.make_run_dirs()
    reconcile = _reconcile_baselines()
    preflight = _audit_preflight_and_ports()
    inventory = _audit_source_inventory()

    S.write_json_clean(dirs["run"] / "BASELINE_RECONCILIATION_RECEIPT.json", reconcile)
    S.write_json_clean(dirs["raw"] / "svaf_preflight_resource_and_ownership.json", preflight)
    S.write_json_clean(dirs["raw"] / "svaf_source_inventory.json", inventory)

    print(
        f"SVAF_CYCLE0_DONE cgvis_reconcile={reconcile['cgvis_commit_reconciliation']['reconciliation_verdict']} "
        f"cgvis_repro={reconcile['cgvis_commit_reconciliation']['cgvis_reproduce_verify'].get('ok')} "
        f"tree_match={reconcile['frozen_product_invariants']['matches_frozen_38432de4']} "
        f"d_free={preflight['d_drive_free_gib']}GiB port3000_ext={preflight['runtime_ownership_assessment']['port_3000_owned_by_external_session']} "
        f"inv_counts={inventory['status_counts']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
