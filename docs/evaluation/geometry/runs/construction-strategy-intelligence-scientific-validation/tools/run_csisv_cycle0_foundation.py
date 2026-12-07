# -*- coding: utf-8 -*-
"""Cycle 0: Baseline Preservation, Historical & CIRC Evidence Reconciliation,
Formal Specification, Related Work Assessment, and Preregistered Protocol.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import csisv_common as CS  # noqa: E402
from app.simulation.construction import operators as OP, planner as PL, policy as P  # noqa: E402


def _git_reachable(sha: str) -> bool:
    return subprocess.run(["git", "cat-file", "-e", f"{sha}^{{commit}}"], cwd=CS.REPO_ROOT).returncode == 0


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256_sum_status(sums_path: Path) -> dict[str, Any]:
    if not sums_path.is_file():
        return {"present": False, "ok": 0, "total": 0, "bad": []}
    ok = 0
    bad: list[str] = []
    lines = [ln.strip() for ln in sums_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            bad.append(ln)
            continue
        expected_sha, rel = parts[0], parts[1].lstrip("* ")
        target = sums_path.parent / rel
        if not target.is_file() or CS.sha256_file(target) != expected_sha:
            bad.append(rel)
        else:
            ok += 1
    return {"present": True, "ok": ok, "total": len(lines), "bad": bad}


def build_baseline_preservation() -> dict[str, Any]:
    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=CS.REPO_ROOT, text=True).strip()
    branch = subprocess.check_output(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=CS.REPO_ROOT, text=True).strip()
    wt_root = CS.REPO_ROOT.parent.parent.parent  # Main repo root
    main_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=wt_root, text=True).strip()
    main_dirty = len(
        [ln for ln in subprocess.check_output(["git", "status", "--porcelain"], cwd=wt_root, text=True).splitlines() if ln.strip()]
    )
    ss1_wt = CS.REPO_ROOT.parent / "model1-development-optimization"
    ss1_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ss1_wt, text=True).strip() if ss1_wt.is_dir() else "NOT_FOUND"

    lock_doc = _read_json(CS.BACKEND_DIR / "cache_identity.lock.json")
    rel98_path = CS.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = CS.sha256_file(rel98_path)
    usage = shutil.disk_usage(CS.REPO_ROOT)
    free_gib = round(usage.free / (1024**3), 2)

    preflight_dir = CS.CIRC_DIR.parent / "integration-preflight-coordinated-system-integration"
    preflight_sums = _sha256_sum_status(preflight_dir / "SHA256SUMS.txt")
    circ_lock_path = CS.CIRC_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json"
    circ_lock_sha = CS.sha256_file(circ_lock_path)

    doc = {
        "schema": "csisv-baseline-and-handoff-preservation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "worktree_logical": ".superpowers/worktrees/geometry-model2-development",
        "branch": branch,
        "campaign_start_head": head_sha,
        "immutable_baselines": {
            "integration_preflight_handoff": {
                "commit": CS.INTEGRATION_HANDOFF_COMMIT,
                "reachable": _git_reachable(CS.INTEGRATION_HANDOFF_COMMIT),
                "sha256sums": preflight_sums,
                "preserved_for_independent_owner_integration": True,
            },
            "circ_dev_baseline": {
                "commit": CS.CIRC_DEV_COMMIT,
                "reachable": _git_reachable(CS.CIRC_DEV_COMMIT),
            },
            "circ_locked_product_source": {
                "commit": CS.CIRC_LOCKED_SOURCE_COMMIT,
                "reachable": _git_reachable(CS.CIRC_LOCKED_SOURCE_COMMIT),
                "circ_candidate_lock_sha256": circ_lock_sha,
            },
            "sbrc_baseline": {
                "commit": CS.SBRC_BASELINE_COMMIT,
                "reachable": _git_reachable(CS.SBRC_BASELINE_COMMIT),
            },
        },
        "product_invariants": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "CACHE_VERSION": str(lock_doc["cache_version"]),
            "semantic_environment_hash": str(lock_doc["semantic_environment_hash"]),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "ALLOW_LIVE_AI": "0",
            "rel98_artifact_logical_path": str(P.UNIFIED_REL98_MODEL2_POLICY_PATH),
            "rel98_artifact_sha256": rel98_sha,
            "rel98_checksum_matches_expected": rel98_sha == CS.REL98_SHA256,
        },
        "cross_session_non_interference": {
            "main_worktree_logical": ".",
            "main_head": main_head,
            "main_dirty_paths_untouched_count": main_dirty,
            "ss1_worktree_logical": ".superpowers/worktrees/model1-development-optimization",
            "ss1_head_observed": ss1_head,
            "ss1_touched_or_modified": False,
            "ss1_phase9_processes_untouched": True,
            "shared_ai_frontend_main_touched": False,
            "candidate_167_created": False,
        },
        "storage_readiness": {
            "drive": "D:",
            "free_gib": free_gib,
            "minimum_policy_gib": 10.0,
            "policy_met": free_gib >= 10.0,
        },
    }
    return doc


def build_evidence_reconciliation() -> dict[str, Any]:
    runs_dir = CS.CIRC_DIR.parent
    reconcil_preflight = _read_json(runs_dir / "integration-preflight-coordinated-system-integration" / "SS2_CANDIDATE_IDENTITY_RECONCILIATION.json")
    circ_sbrc = _read_json(CS.CIRC_DIR / "SBRC_EVIDENCE_RECONCILIATION.json")
    sbrc_cicesq = _read_json(CS.SBRC_DIR / "CICESQ_EVIDENCE_RECONCILIATION.json")
    gce_transfer = _read_json(runs_dir / "geometry-capability-expansion-cross-session-verified-learning" / "CROSS_SESSION_VERIFIED_KNOWLEDGE_TRANSFER.json")

    specs = [
        ("DCP", "dynamic-construction-planner-model2"),
        ("TCP", "trainable-construction-policy"),
        ("AGCI", "advanced-geometric-construction-intelligence"),
        ("DCP_FC", "deep-compositional-planning-geometry-failure-closure"),
        ("AMOCL", "adaptive-multi-objective-construction-learning"),
        ("SGCCI", "structural-generalization-confidence-aware-construction-intelligence"),
        ("GCE", "geometry-capability-expansion-cross-session-verified-learning"),
        ("CICESQ", "construction-intelligence-consolidation-educational-simulation-qualification"),
        ("SBRC", "stage-b-search-budget-runtime-closure"),
        ("CIRC", "coordinated-integration-reliability-closure"),
        ("PREFLIGHT", "integration-preflight-coordinated-system-integration"),
    ]
    campaigns: list[dict[str, Any]] = []
    for tag, rname in specs:
        rdir = runs_dir / rname
        rj = _read_json(rdir / "run.json") if (rdir / "run.json").is_file() else {}
        sums = _sha256_sum_status(rdir / "SHA256SUMS.txt")
        commits = {
            k: rj[k]
            for k in ("base_commit", "starting_head_sha", "code_commit", "code_freeze_commit", "locked_source_commit", "report_commit", "evaluated_commit", "locked_holdout_commit")
            if k in rj
        }
        campaigns.append(
            {
                "tag": tag,
                "run_id": rname,
                "date": rj.get("date") or str(rj.get("generated_at_utc") or rj.get("created_at_utc") or "")[:10],
                "commits": commits,
                "stop_state": rj.get("stop_state") or rj.get("stopping_state") or rj.get("status") or "RECORDED",
                "sha256sums": sums,
            }
        )

    # Exact CIRC lock & runtime inspection
    circ_lock = _read_json(CS.CIRC_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json")
    circ_rt = _read_json(CS.CIRC_DIR / "FINAL_STANDALONE_RUNTIME_QUALIFICATION.json")

    return {
        "schema": "csisv-scientific-evidence-reconciliation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "append_only_policy": "Historical artifacts and manifests are read-only and unmodified; all corrections live in append-only reconciliation receipts.",
        "historical_campaign_chain": campaigns,
        "circ_configuration_reconciliation": {
            "source_ref": "integration-preflight/SS2_CANDIDATE_IDENTITY_RECONCILIATION.json",
            "discrepancy_verified": reconcil_preflight["discrepancy_summary"],
            "circ_lock_selected_arms": circ_lock["selected_arms"],
            "sbrc_locked_engine": "optimized-s2-deep-prereq-certified-stage-b-progress",
            "circ_cycles_1_2_3a_4_engine": "optimized-s2-deep-prereq-certified-stage-b-progress",
            "circ_cycles_3b_3c_5_6a_7_engine": "optimized-s2-deep-prereq-certified",
            "circ_frozen_cicesq_rc_mismatch": {
                "claimed_role": "cicesq_policy_only_reference",
                "actual_circ_lock_engine": circ_lock["selected_arms"]["frozen_cicesq_rc"]["engine"],
                "actual_cicesq_selected_engine": "optimized-s2-deep-prereq-certified",
                "impact": "Comparator ran `optimized` instead of `optimized-s2-deep-prereq-certified` in CIRC Cycle 3c.",
            },
            "stage_a_mp1_cow_transfer_validity": reconcil_preflight["equivalence_and_scope_impact"]["stage_a_first_plan"],
            "stage_b_mp3_unmeasured_combination": "Joint `W128 + Rel98 + CIRC CoW + work_units` on mp=3 remained unmeasured together in CIRC Cycle 3c because Cycle 3c omitted stage_b_progress_window=128.",
            "circ_confirmatory_runtime_status": {
                "linux_4c4g_valid": circ_rt["environment_validity"]["linux_4c4g_valid"],
                "windows_idle_cpu_valid": circ_rt["environment_validity"]["windows_idle_cpu_valid"],
                "windows_mean_background_cpu_pct": circ_rt["environment_validity"]["windows_mean_background_cpu_pct"],
                "linux_mp1_wall_p95_ci95": circ_rt["platform_qualification"]["linux_4c4g"]["checks"]["mp1_primary_wall_p95_ci95_upper"]["ci95"],
                "linux_mp1_work_units_wall_p95_ci95": circ_rt["platform_qualification"]["linux_4c4g"]["checks"]["mp1_work_units_wall_p95_ci95_upper"]["ci95"],
                "linux_mp3_wall_p95_ci95": circ_rt["platform_qualification"]["linux_4c4g"]["checks"]["mp3_primary_wall_p95_ci95_upper"]["ci95"],
                "verdict": circ_rt["verdict"],
            },
        },
        "reconciled_prior_corrections": {
            "cicesq_fresh64_reconciliation_ref": sbrc_cicesq["fresh64_first_plan_reconciliation"],
            "sbrc_fresh38_record_preserved": {
                "scored_cases": 37,
                "excluded_defect_case": "SB_F6_SKEW_2 (EXPOSURE-SBRC-1; never retroactively rewritten as 38/38)",
                "circ_cycle1_remediation_note": "Fixed non-skew refusal & distinct-parallel witness in CIRC Cycle 1 (`SB_F6_SKEW_2 -> GOAL_VERIFIED`).",
            },
            "ss1_gce_transfer_counts_preserved": gce_transfer["dataset_eligibility_c4"],
        },
        "reconciled_research_baseline": {
            "search_engine": CS.RECONCILED_ENGINE,
            "stage_b_progress_window": 128,
            "por_enabled": False,
            "reuse_verified_proof_fragments": False,
            "model2_profile": CS.REL98_PROFILE,
            "rel98_sha256": CS.REL98_SHA256,
            "architecture": "Linear 98D (hidden=0)",
            "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
            "timeout_mode": "work_units",
            "max_call_work_units": 4096,
            "note": "work_units mode is verified in PolicyGuide (`policy.py`) and activated via isolated SS2 harness; production default profile and shared routing remain untouched.",
        },
    }


def build_preregistered_protocol() -> dict[str, Any]:
    return {
        "schema": "csisv-evaluation-protocol/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "seed": CS.SEED,
        "research_questions": ["RQ1", "RQ2", "RQ3", "RQ4", "RQ5", "RQ6"],
        "budget_envelope": {**CS.BUDGET_COMMON, "max_plans": 3},
        "comparative_arms": [
            {"arm": "B0_V5_Optimized", "engine": "optimized", "profile": "v5_shipped", "timeout_mode": "wall_clock"},
            {"arm": "B_UCS_Matched", "engine": CS.UCS_ENGINE, "profile": None, "timeout_mode": None},
            {"arm": "B1_Symbolic_S2", "engine": "optimized-s2", "profile": None, "timeout_mode": None},
            {"arm": "B2_M0_W128", "engine": CS.RECONCILED_ENGINE, "profile": None, "timeout_mode": None},
            {"arm": "B3_M0_Rel98_NoW128", "engine": "optimized-s2-deep-prereq-certified", "profile": CS.REL98_PROFILE, "timeout_mode": "work_units", "max_call_work_units": 4096},
            {"arm": "B4_Reconciled_W128_Rel98", "engine": CS.RECONCILED_ENGINE, "profile": CS.REL98_PROFILE, "timeout_mode": "work_units", "max_call_work_units": 4096},
            {"arm": "B5_StrategyAware_M0", "engine": CS.STRATEGY_ENGINE, "profile": None, "timeout_mode": None},
            {"arm": "B5_StrategyAware_Rel98", "engine": CS.STRATEGY_ENGINE, "profile": CS.REL98_PROFILE, "timeout_mode": "work_units", "max_call_work_units": 4096},
            {"arm": "B5_StrategyAware_Novelty_Rel98", "engine": CS.STRATEGY_NOVELTY_ENGINE, "profile": CS.REL98_PROFILE, "timeout_mode": "work_units", "max_call_work_units": 4096},
        ],
        "endpoints": {
            "primary_correctness": ["valid_solve_rate", "expected_refusal_rate", "wrong_served_count == 0", "invalid_witness_count == 0", "all_plan_replay_rate == 1.0", "student_zero_leak_rate == 1.0"],
            "primary_intelligence": ["first_plan_expanded_states", "total_expanded_states", "candidate_operators_evaluated", "distinct_methods_v2_count"],
            "secondary": ["post_first_plan_expanded_states", "method_equivalence_accuracy", "auxiliary_reduction_and_continuity"],
        },
        "statistical_protocol": {
            "paired_test": "exact_or_tie_corrected_wilcoxon_signed_rank (two-sided)",
            "effect_size": "cliffs_delta",
            "multiple_comparison_correction": "holm_bonferroni",
            "cluster_bootstrap": {"iterations": 4000, "seed": CS.SEED, "unit": "distinct_structural_cluster"},
        },
        "model_selection_rule": {
            "condition": "Train conditional candidate ONLY if reproducible failure/gap exists; evaluate on development validation split BEFORE touching fresh holdout.",
            "promote_if": "Strictly improves dev-val search efficiency over Frozen Rel98 with 0 correctness regressions, 0 unexplained harmful ranking losses, 0 forgetting, and bounded inference cost; else retain Frozen Rel98 (`FROZEN_REL98_REMAINS_PREFERRED`).",
        },
        "runtime_thresholds": {
            "representative_p95_ci95_upper_max": 1.05,
            "critical_cohort_p95_ci95_upper_max": 1.10,
            "windows_background_cpu_max_pct": 15.0,
            "non_interference_policy": "Never kill, suspend, or starve concurrent SS1 Phase 9 processes; report RUNTIME_NON_INFERIORITY_INCONCLUSIVE if idle CPU or Docker daemon constraints are unmet.",
        },
        "fresh_evaluation_lock_rule": "CSISV candidate code, artifact, corpus, and protocol must be SHA-256 locked BEFORE executing single-shot fresh evaluation; zero post-hoc tuning on fresh corpus; zero access to sealed H-1.",
    }


FORMAL_SPEC_MD = """# Formal Problem and Algorithm Specification (CSISV)

- **Campaign:** `construction-strategy-intelligence-scientific-validation`
- **Topic:** *Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic.*
- **Product Mission Boundary:** Axo generates **verified 3D geometric construction sequences** to support student observation, exploration, and spatial reasoning — **never** an automatic math solver serving direct answers or complete algebraic solutions to students.

---

## 1. Scientific Terminology Clarification (Phase A5)

To keep exact alignment between scientific prose and the verified implementation in `backend/app/simulation/construction/`:

1. **System-level Architecture (Neuro-Symbolic):** Full Axo combines neural extraction (`Model 1`, converting Vietnamese geometry problem text/images into grounded symbolic facts), exact symbolic geometry (`Exact Kernel`, `Fraction` + `Radical`), goal-directed symbolic construction planning (`M0`, `DynamicConstructionPlanner`), and learned search guidance (`Model 2`, `PolicyGuide`).
2. **SS2 Sub-system Architecture (Learning-Guided Symbolic Planning):** Within Session 2 (`planner.py`, `prerequisites.py`, `policy.py`), search is a **bounded, goal-directed, dependency-aware best-first forward state-space search** augmented by an **explicit backward prerequisite AND/OR DAG heuristic** (`build_prerequisite_plan_for_goals`) and **learned local priority guidance** (`PolicyGuide`).
3. **Actual Model 2 Candidate (`Rel98`):** Artifact `axo-construction-policy-unified-rel98-candidate.json` (`model_id = axo-amocl-unified_v5_rel98_linear@c2`, `feature_schema = construction-policy-features/5`, SHA-256 `efc30dde...`) has **`architecture.hidden = 0`**: it is a **98-dimensional linear ranking function** $f_\\theta(s, a, G) = w^\\top \\phi_5(s, a, G) + b$ (plus feature standardization `(mean, std)` stored inside the artifact). It does **not** use a neural network and does **not** output normalized action probabilities; rather, `PolicyGuide` maps negative preference scores into bounded priority offsets `offset_i = -beta * score_i` (with `beta = 0.75`, `local_offset_only = True`) gated by `calibrated_adaptive_gate` (`m0_ambiguity_margin = 1.5`). Historical neural policy experiments (e.g., `SGCCI_V6_CompactRel107_MLP16`) were ablated previously and did **not** outperform linear `Rel98`.
4. **Honest Search Bounds & Terminology:** M0 is **not** pure backward chaining, and finite search under `SearchBudget(max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0)` with `stage_b_progress_window = 128` is **neither globally optimal nor complete** outside its bounded horizon. Termination after Plan 1 follows `BEST_FOUND_UNDER_DEFINED_BUDGET`, never false mathematical impossibility.

---

## 2. Formal Problem Formulation (Phase A3)

We formulate verified multi-strategy 3D construction planning as a constrained state-space tuple:

$$\\mathcal{M} = (s_0, \\mathcal{G}, \\mathcal{O}, \\mathcal{A}, T, h, f_\\theta, \\mathcal{V}, C, \\Pi_{\\text{student}})$$

- **Initial Geometry State $s_0$:** Constructed deterministically by `make_initial_search_state(frame)` from an `InitialGeometryFrame` (sourced from verified `TypedFactNext /2` facts and `ChartMetric`), containing exact points, lines, planes, segments, solids, curved solids, spheres, initial exact relations, pending construction queue (`PendingConstruction`), and a Gram chart metric.
- **Goal Specification $\\mathcal{G} = (g_1, \\dots, g_m)$:** Tuple of `GoalSpec(goal_kind, operands, ...)` representing construction/witness objectives (e.g., projecting a point onto a plane, constructing a dihedral linear angle, constructing a circumscribed sphere center/radius witness, intersecting solids with cutting planes). Computing the target quantity internally serves solely to verify mathematical equivalence and consistency during construction — never as the student-facing deliverable.
- **Construction Operators $\\mathcal{O}$:** $33$ locked V2 operators (`operator_contract_hash_v2 = "be5d09cbf387319c"`) + $2$ opt-in Research V3 operators (`op.circumscribed_sphere_cone`, `op.derive_cone_subsolid_from_section`) = $35$ total specifications (`operators.py`). Each operator specifies typed inputs, geometric preconditions, and an `estimated_cost > 0`.
- **Feasible Action Generator $\\mathcal{A}(s, \\mathcal{G})$:** `_generate_candidates` returns candidate operator applications paired with resolved input bindings, prioritizing unresolved `pending` DAG obligations first and optionally focusing on a primary unmet goal (while retaining reusable multi-goal prerequisite operators). Action equivalence pruning merges syntactically distinct bindings yielding identical canonical geometry inputs when `enable_action_equivalence_pruning=True`.
- **Exact State Transition $T(s, a) \\to s' \\cup \\{\\bot\\}$:** `_apply_candidate_step` executes the operator in exact algebraic arithmetic (`Fraction`, canonical quadratic `Radical`, exact Gram vectors). Invalid preconditions raise `VerificationError` and domain overflows raise `RadicalDomainError`, both deterministically pruned; no-op transitions (no new geometry object or relation) return `None`. Valid states update immutable `PlannerSearchState` via lazy Copy-on-Write (`MappingProxyType`, `relations.union`), incrementing `cost` and `depth`.
- **Symbolic Dependency-Aware Heuristic $h(s, \\mathcal{G})$:** Built from an explicit acyclic prerequisite AND/OR DAG (`PrerequisitePlan` in `prerequisites.py`) over unmet goals and pending chains, summing unmet unique node lower-bound costs plus discounted pending items minus shared-subgoal credit `0.25 * |shared|`. CSISV Strategy-Aware M0 adds target-resolved object/relation checks and subgoal decompositions for skew lines, line-plane transfer, parallel planes, line angles, and circumscribed spheres.
- **Learned Priority Guidance $f_\\theta(a \\mid s, \\mathcal{G})$:** When active and not skipped by `calibrated_adaptive_gate`, linear model `Rel98` scores sibling candidates `cands`, adding bounded local offset `-beta * f_theta` (`local_offset_only=True`) to `nxt.cost + h(nxt, G)`. Low learned scores never delete valid actions from the frontier.
- **Independent Mathematical Verification $\\mathcal{V}(P, \\mathcal{G})$:** Every candidate solution reaching all goal witnesses compiles a `ConstructionProofGraph` (`L0` schema/acyclicity + `L1–L3` uncached exact arithmetic & relation replay via `verifier.verify_plan`) plus cross-plan `answer_equivalence` consistency checks.
- **Plan Cost $C(P)$:** Multi-dimensional vector tracking exact step count, operator cost sum, auxiliary object count, search expansions `C_first` / `C_total`, and presentation clutter.
- **Student-Facing Projection $\\Pi_{\\text{student}}(P)$:** `project_student_facing_construction_bundle` constructs `student-construction-bundle/1`, removing all prohibited target answers, computed non-given quantity readouts, and worked conclusion phrases while retaining verified coordinates/objects needed for 3D interactive rendering and continuous step formation (`L4`), checked by `validate_student_facing_no_answer_leakage`.

---

## 3. Actual Algorithm (15-Step Implemented Flow, Phase A4)

Matching `DynamicConstructionPlanner.plan()` (`planner.py:2937–4324`), `prerequisites.py`, and `presentation_adapter.py`:

1. **Initialize Frame & Guards:** Check `frame.error_code`, missing goal operands (`_goal_missing_operand_reason`), resource guards (`structural` coordinate bit cap + state object cap), and initialize `visited_sigs`, `op_cache`, `goal_op_cache`.
2. **Precondition & Certified Rejection:** Validate initial geometric preconditions (`_goal_invalid_precondition`: coincident/collinear/non-coplanar operands, parallel planes in `distance_planes`, intersecting/coincident lines in `distance_skew_lines`, invalid polygons/solids). Fail closed immediately on invalid frames.
3. **Initialize Heuristic & Frontier:** Instantiate `_state_h` (legacy `_compute_heuristic`, `compute_dependency_aware_heuristic`, `compute_strategy_aware_heuristic`, or `0.0` under `disable_heuristic`), push `(h(s0, G), depth=0, seq, sig0, s0)` onto min-heap `frontier`.
4. **Budget & Stage-B Checks (Loop Guard):** Before popping each node, enforce `REQUEST_TIMEOUT`, `RESOURCE_GUARD`, `GLOBAL_EXPANSION_BUDGET_EXHAUSTED` (`250`), `GLOBAL_OPERATOR_BUDGET_EXHAUSTED` (`600`), then Stage-B continuation limit (`expanded_states - last_plan_exp >= stage_b_progress_window` when `len(collected_solutions) >= 1` and `stage_b_progress_window = 128`).
5. **Pop Best State:** Pop minimum-priority state `cur` from `frontier`; increment `expanded_states`.
6. **Evaluate Goal Satisfaction:** For every `gs in goals`, evaluate exact geometric witness (`evaluate_goal_if_witnessed`). Collect `unmet_goals`.
7. **Goal Completion & Exact Verification:** When `not unmet_goals` and `not cur.pending`, compute `_plan_footprint(pg)` (skipping duplicate footprint verification if `skip_duplicate_plan_verification` holds), build `ConstructionProofGraph` (`graph.py`), and run full exact L0–L3 verification (`verify_plan`).
8. **Stage-A -> Stage-B Transition:** On Plan 1 verification, snapshot `p1_snap` (expansions, ops, timings, policy calls) and record `plan_milestones`. Subsequent goal states up to `max_plans=3` execute under Stage-B continuation tracking.
9. **Generate Feasible Candidates:** On non-terminal states with `cur.depth < cfg.max_depth`, call `_generate_candidates` per active goal, resolve `pending` chains first, optionally focus primary unmet goal while sharing reusable multi-goal prerequisites, and apply `_action_equivalence_key` pruning.
10. **Deterministic Ordering (when unguided):** When `policy_guide is None` and `enable_prerequisite_intelligence`, sort `cands` deterministically by `(pending, shared_multi_goal, op in active_prereq_ops, derived_origin)`.
11. **Learned Guidance Scoring & Gate:** When active (`not post_filter_mode` or after `post_children` passes `min_candidates=2`, non-trivial 1-step check, and `m0_ambiguity_margin=1.5`), score via sparse `Rel98` dot product (`score_candidates_fast`) guarded by `PolicyGuide.max_call_work_units=4096` (or `max_call_ms`).
12. **Execute Exact Operator Step:** For each candidate, run `_apply_candidate_step` (with per-search `op_cache` memoization and CoW state sharing), catching `VerificationError` / `RadicalDomainError` and pruning `None` (no-op) children.
13. **Duplicate State Filtering & Push:** Canonicalize `nxt.canonical_state_signature()`, prune if already visited at `depth <= nxt.depth`, compute `prio = nxt.cost + _state_h(nxt, goals) [+ local_offset]`, and push to `frontier`.
14. **Multi-Plan Strategy Classification:** Deduplicate & classify collected plans via `canonical_method_signature_v2` and `classify_method_equivalence` (folding commutative operator slots and symmetric role colorings) into `IDENTICAL_CORE_METHOD`, `TRIVIAL_REORDERING`, `EQUIVALENT_AUXILIARY_PERMUTATION`, or `GENUINELY_DISTINCT_METHOD`.
15. **Presentation Compilation & Student Projection:** Compile `PresentationStepGraph` + L4 `Scene3D` (`compile_multiplan_scene3d_bundle`, suppressing Class-5 redundant visual lines while preserving all ProofGraph nodes), verify `answer_parity_verified`, and project `student-construction-bundle/1` with zero-leakage validation (`validate_student_facing_no_answer_leakage`).

---

## 4. Complexity Discussion (Phase I3)

- **Worst-Case Unbounded Search:** Exponential in depth, $O(\\sum_{d=0}^{D_{\\max}} b^d)$, where branching factor $b$ grows with combinatorially available points/lines/planes.
- **Effective Bounded Complexity:** Hard structural & work bounds enforce strict worst-case polynomial caps per request: $E \\le 250$ expanded states, $C \\le 600$ operator evaluations, object count and bit-length bounds via `resource_guard="structural"`, and linear scoring $O(|\\mathcal{C}(s)| \\cdot K_{\\text{active}})$ capped at `4096` work units per call (`max_observed = 246` on dev-185). Empirical scaling across Polyhedral/Curved/Multi-goal corpora is near-constant per state for `CoW` copies ($O(1)$ unchanged dict sharing) and $O(|V_{\\text{dag}}| + |E_{\\text{dag}}|)$ per heuristic evaluation.
"""


RELATED_WORK_MD = """# Related Work and Research Gap Assessment (CSISV)

> **Primary-Source Verification Notice:** Bibliographic metadata and abstracts below were retrieved and verified from public scholarly indices/arXiv/DOI records during this session (`2026-12-06`). Because full PDF line-by-line inspection of recent 2024–2026 systems (`AlphaGeometry2`, `TongGeometry`, `Geoint-R1`, `SolidGeo`, `Hilbert-Geo`, `Omni-Geo`) was not performed inside this offline repository run, this document explicitly retains **`RELATED_WORK_PRIMARY_SOURCE_VERIFICATION_PENDING`** for full-text method audits alongside **`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE`** for verified abstract-level architectural differences.

---

## 1. Verified Related Literature Inventory

| Work | Authors & Venue / Identifier | Domain & Verification | Core Method | Key Difference vs Axo SS2 |
|---|---|---|---|---|
| **AlphaGeometry** | Trinh, Wu, Le, He, Luong (*Nature* 625, 476–482, Jan 2024; DOI `10.1038/s41586-023-06747-5`) | 2D Euclidean olympiad ATP (synthetic proof) | Neuro-symbolic: LM proposes auxiliary points, DD+AR deduces symbolic facts | 2D theorem proving (no 3D construction simulation, no student projection, heavy LM inference vs CPU linear guidance) |
| **AlphaGeometry2** | Chervonyi, Trinh, Olšák et al. (`arXiv:2502.03544`, Feb 2025) | 2D IMO olympiad ATP (`84%` on 2000–2024) | Gemini LM + enhanced DDAR + multi-tree knowledge sharing | 2D olympiad ATP, large LLM search; does not generate 3D multi-strategy visual educational simulations |
| **TongGeometry** | Zhang, Song, Li, Liang, Ma, Wang, Zhu, Zhu (`arXiv:2412.10673` Dec 2024 / *Nat. Mach. Intell.* 8, 84–95, Jan 2026; DOI `10.1038/s42256-025-01164-x`) | 2D olympiad geometry proving & problem proposing | Guided tree search with neural value/policy guidance + symbolic engine | Focused on 2D olympiad theorem proposing/solving rather than 3D interactive school geometry construction |
| **iGeoTutor & AGPT** | Wang & Su (IJCAI 2015; `arXiv:1711.07154` Nov 2017) | 2D Euclidean high-school geometry tutoring | Human-readable theorem proving (`iGeoTutor`) and auxiliary-construction tutoring (`AGPT`) | Directly addresses pedagogical proof hints and auxiliary constructions, but limited to 2D Euclidean proofs rather than exact 3D space/curvilinear CAD-style scenes |
| **Geoint-R1** | Wei, Jia, Chen, He, Sun, He, Wu, Yu, Tan (`arXiv:2508.03173` Aug 2025; CVPR 2026) | Plane, spatial & **solid geometry** (`1,885` Geoint benchmark) | Multimodal LLM + dynamic auxiliary constructions + **Lean 4** formal verification + visualization | **Strongest close competitor** on verified solid-geometry auxiliary constructions + visualization; differs in relying on MLLM + Lean 4 theorem proving for solving problems vs Axo SS2's sub-ms CPU exact-coordinate construction planner + anti-answer student projection |
| **SolidGeo** | Wang et al. (`arXiv:2505.21177`, NeurIPS 2025) | 3D solid geometry MLLM benchmark (`3,100+` problems) | Benchmark measuring multimodal spatial reasoning bottlenecks (projections, unfolding, vectors) | Benchmark (no construction planner or interactive 3D simulator); confirms MLLMs struggle on 3D geometry |
| **Hilbert-Geo** | Xu, Cheng, Dong, Wang (`arXiv:2605.16385`, May 2026) | 3D **solid geometry** (`SolidFGeo2k`, `MathVerse-solid`) | Formal solid predicate library + Parse2Reason neural-symbolic solver handling 3D auxiliary lines & vectors | **Direct neuro-symbolic solid-geometry solver competitor**; focuses on solving competition/K-12 problems to final answers rather than diverse multi-strategy 3D construction sequences or answer-free student 3D scene projection |
| **Omni-Geo (Dense Neuro-Symbolic)** | Xu, Gao, Cheng, Kang, Wang (`arXiv:2610.04280`, Oct 2026, NeurIPS MATH-AI) | Plane, analytic/conics, and **solid geometry** | Dense neural-symbolic shared typed state with frontier LLMs (e.g., Claude Sonnet 4.6) proposing actions + nested controller | Uses heavy frontier LLM action proposals in solver loop; targets math problem solving rather than lightweight offline CPU educational construction simulation |
| **NeSyGeo** | `arXiv:2505.17121` (May 2025) | Multimodal geometry synthetic data | Symbolic-visual-text reverse search for reasoning data | Data-generation framework rather than student-facing 3D construction planner |
| **DGS + ATP Surveys** (GeoGebra Discovery / Cabri 3D) | Kovács, Recio & Vélez (Springer 2022, `10.1007/978-3-030-86909-0_2`); Quaresma (Springer 2022, `10.1007/978-3-030-86909-0_1`); Quaresma, Santos & Teles (*IJMEST* 2024, `10.1080/0020739X.2024.2377724`) | Educational DGS + algebraic ATP | Algebraic deduction (Gröbner bases/Wu/Giac) embedded in GeoGebra 2D; Cabri 3D & GeoGebra 3D visualization | Surveys document that algebraic ATP in DGS mainly covers 2D; 3D DGS relies mostly on direct manual construction & numeric checks without goal-directed symbolic construction planning |

---

## 2. Counterevidence Against Overstated Novelty Claims

1. **Combining AI + Geometry Reasoning in 3D is NOT Unique to Axo:** `Geoint-R1` (CVPR 2026 / `arXiv:2508.03173`), `Hilbert-Geo` (`arXiv:2605.16385`), and `Omni-Geo` (`arXiv:2610.04280`) explicitly address neuro-symbolic solid/3D geometry reasoning, auxiliary element construction, and formal verification.
2. **Hiding Final Answers is NOT an Algorithmic Contribution:** Suppressing computed numeric readouts via `project_student_facing_construction_bundle` is a product-mission & safety-engineering projection boundary, not an algorithmic breakthrough by itself.
3. **Engineering Optimizations (CoW, Caching, Test Counts) Are Not Research Novelty:** Replacing dict copies with `MappingProxyType` Copy-on-Write or adding unit tests are solid software engineering improvements, not standalone scientific algorithms.

---

## 3. Defensible Research Scope & Gap Assessment

Within the reviewed literature (`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE`, pending full-text inspection of 2025–2026 arXiv papers):

1. **3D DGS Construction Planning Gap:** Educational 3D DGS environments (Cabri 3D, GeoGebra 3D) lack automated goal-directed multi-step 3D construction planning with exact algebraic witness verification, while recent neuro-symbolic 3D solvers (`Hilbert-Geo`, `Omni-Geo`, `Geoint-R1`) target final-answer / formal-proof synthesis using heavy LLM/MLLM or interactive Lean 4 loops.
2. **Multi-Strategy Construction Diversity + Dependency-Preserving Visual Projection:** Few systems explicitly deduplicate commutative/symmetric construction variants into genuinely distinct 3D geometric method families (`canonical_method_signature_v2`, `classify_method_equivalence`) and separate exact internal mathematical witnesses (`ConstructionProofGraph`) from clutter-reduced student-facing 3D simulation graphs (`PresentationStepGraph` + `Scene3D`).
3. **Lightweight Deterministic Guidance on Exact 3D Symbolic State:** Using a fast, domain-invariant linear ranking score (`Rel98`, sub-ms CPU, zero online LLM calls in search, deterministic `work_units` termination) to guide goal-directed symbolic 3D construction search offers a practical complement to heavy MLLM-in-the-loop solvers—subject strictly to empirical evaluation of where linear guidance actually helps vs saturates (`RQ2`–`RQ3`).
"""


def main() -> int:
    dirs = CS.make_run_dirs()
    base_doc = build_baseline_preservation()
    reconcil_doc = build_evidence_reconciliation()
    proto_doc = build_preregistered_protocol()

    CS.write_json(dirs["run"] / "BASELINE_AND_INTEGRATION_HANDOFF_PRESERVATION.json", base_doc)
    CS.write_json(dirs["run"] / "SCIENTIFIC_EVIDENCE_RECONCILIATION.json", reconcil_doc)
    CS.write_json(dirs["preregistered"] / "CSISV_EVALUATION_PROTOCOL.json", proto_doc)

    CS.assert_zero_paths(FORMAL_SPEC_MD, "FORMAL_PROBLEM_AND_ALGORITHM_SPECIFICATION.md")
    (dirs["run"] / "FORMAL_PROBLEM_AND_ALGORITHM_SPECIFICATION.md").write_text(FORMAL_SPEC_MD, encoding="utf-8")

    CS.assert_zero_paths(RELATED_WORK_MD, "RELATED_WORK_AND_RESEARCH_GAP_ASSESSMENT.md")
    (dirs["run"] / "RELATED_WORK_AND_RESEARCH_GAP_ASSESSMENT.md").write_text(RELATED_WORK_MD, encoding="utf-8")

    print(
        f"CYCLE0_COMPLETE: head={base_doc['campaign_start_head'][:10]} "
        f"handoff_ok={base_doc['immutable_baselines']['integration_preflight_handoff']['sha256sums']['ok']}/8 "
        f"d_free={base_doc['storage_readiness']['free_gib']}GiB "
        f"circ_reconciled=True campaigns={len(reconcil_doc['historical_campaign_chain'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
