# -*- coding: utf-8 -*-
"""Cycle 0: Phase A Ownership, AMOCL Archive Recovery, Append-Only A3-A9 Reconciliation & Resource Instrumentation."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import hashlib
import inspect
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
MAIN_REPO = Path(r"D:\Documents\projects\algo-sim")
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import amocl_eval_core as AC  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import operators as OP  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.geometry_functions import registry as REG  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"structural-generalization-confidence-aware-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_SGCCI = Path(r"D:\tmp\axo-session2-sgcci")

AMOCL_RUN_DIR = REPO_ROOT / "docs/evaluation/geometry/runs/adaptive-multi-objective-construction-learning"
AMOCL_MANIFESTS = AMOCL_RUN_DIR / "manifests"
AMOCL_ARCHIVE_DIR = MAIN_REPO / ".superpowers/archives/session2-adaptive-multi-objective-construction-learning"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _git(cwd: Path, *args: str) -> tuple[int, str]:
    cp = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, check=False)
    return cp.returncode, (cp.stdout or "").strip()


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_SGCCI.mkdir(parents=True, exist_ok=True)

    # ── 1. Git, Ancestry & Neighbor Ownership Check ───────────────────────────
    _, ss2_head = _git(REPO_ROOT, "rev-parse", "HEAD")
    _, ss2_status = _git(REPO_ROOT, "status", "--short")
    _, wt_list_raw = _git(REPO_ROOT, "worktree", "list")
    _, main_head = _git(MAIN_REPO, "rev-parse", "HEAD")
    _, main_status = _git(MAIN_REPO, "status", "--short")

    ss1_states: dict[str, Any] = {}
    for line in wt_list_raw.splitlines():
        parts = line.split()
        if not parts:
            continue
        wp = Path(parts[0])
        if wp.resolve() in (MAIN_REPO.resolve(), REPO_ROOT.resolve()):
            continue
        _, wh = _git(wp, "rev-parse", "HEAD")
        _, ws = _git(wp, "status", "--short")
        ss1_states[wp.name] = {
            "path": str(wp),
            "head": wh,
            "dirty_count": len(ws.splitlines()) if ws else 0,
            "read_only_observed": True,
        }

    ancestry = {}
    for lbl, sha in (
        ("2864d1fb_cand166", "2864d1fb58693e8dac55649ab5af25cd405be6ff"),
        ("548b851cc_qual_handoff", "548b851cc8eafe4b4b4a98894fdf502faa326308"),
        ("461e1fd4c_agci_handoff", "461e1fd4c6d28f81fd63754694b5b602621a4450"),
        ("4d589ed55_dcp_handoff", "4d589ed55d184233fbf424e312d1e439b1a27cfe"),
        ("21d1b3547_amocl_holdout", "21d1b3547e897b8ed8c22fe98b3f47740fb7d766"),
        ("4cfda1aad_amocl_handoff", "4cfda1aad0024a55fccd887db88caf3fda908569"),
    ):
        rc, _ = _git(REPO_ROOT, "merge-base", "--is-ancestor", sha, "HEAD")
        ancestry[lbl] = rc == 0
        assert ancestry[lbl], f"Missing required ancestor commit: {lbl} ({sha})"

    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert str(CACHE_VERSION) == "166"

    src_eval = inspect.getsource(OP.evaluate_goal_if_witnessed)
    impl_goals = [gk for gk in OP.SUPPORTED_GOAL_KINDS if f'"{gk}"' in src_eval or f"'{gk}'" in src_eval]
    unimpl_goals = [gk for gk in OP.SUPPORTED_GOAL_KINDS if gk not in impl_goals]

    # ── 2. AMOCL Archive Identity, Bundle & 19-Checkpoint Load Check ──────────
    amocl_arch = json.loads((AMOCL_ARCHIVE_DIR / "ARCHIVE_MANIFEST.json").read_text(encoding="utf-8"))
    zip_p = Path(amocl_arch["zip_file"])
    bnd_p = Path(amocl_arch["bundle_file"])
    zip_sha = _sha256_file(zip_p)
    bnd_sha = _sha256_file(bnd_p)
    bnd_rc, _ = _git(REPO_ROOT, "bundle", "verify", str(bnd_p))
    assert zip_sha == "1206c4e089b4ce4e52e8917e12151f4085b547c6d2b50ba607391380e2715358"
    assert bnd_sha == "7e24b94fe3f9ab7c0375ed685450d970e3ec55774d1bb499beac4f242e952b89"
    assert bnd_rc == 0

    fresh_146_path = Path(r"D:\tmp\axo-session2-amocl\splits\amocl_fresh_eval.json")
    fresh_146_sha = _sha256_file(fresh_146_path)
    assert fresh_146_sha == "c5fcc50a6039a72f652071a31cba54c27b46bc1305d0b1354db650d46101eff6"

    amocl_locked_m = json.loads((AMOCL_MANIFESTS / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    amocl_ckpt_m = json.loads((AMOCL_MANIFESTS / "amocl_checkpoints_manifest.json").read_text(encoding="utf-8"))

    hist_loaded = {}
    for k, entry in amocl_locked_m["historical_checkpoints_10"].items():
        pol = DC.load_locked_policy(entry)
        hist_loaded[k] = {**entry, "verified_model_id": pol.model_id, "verified_file_sha256": pol.file_sha256}
    dcp_loaded = {}
    for k, entry in amocl_locked_m["dcp_checkpoints_4"].items():
        pol = DC.load_locked_policy(entry)
        dcp_loaded[k] = {**entry, "verified_model_id": pol.model_id, "verified_file_sha256": pol.file_sha256}
    amocl_loaded = {}
    for k, entry in amocl_ckpt_m["checkpoints"].items():
        pol = SC.load_amocl_policy(entry)
        amocl_loaded[k] = {**entry, "verified_model_id": pol.model_id, "verified_file_sha256": pol.file_sha256}

    assert hist_loaded["V5_shipped"]["verified_file_sha256"] == "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
    assert hist_loaded["V6_candidate"]["verified_file_sha256"] == "28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0"
    assert hist_loaded["MS_V1"]["verified_file_sha256"] == "e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294"
    assert hist_loaded["DomainAware_93d"]["verified_file_sha256"] == "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f"

    locked_ckpt_manifest = {
        "schema_version": "sgcci-locked-checkpoints/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "historical_checkpoints_10": hist_loaded,
        "dcp_checkpoints_4": dcp_loaded,
        "amocl_checkpoints_5": amocl_loaded,
    }
    (MANIFESTS_DIR / "locked_checkpoints_manifest.json").write_text(json.dumps(locked_ckpt_manifest, indent=2) + "\n", encoding="utf-8")

    # Verify AMOCL ZIP checksums directly from archive bytes
    with zipfile.ZipFile(zip_p, "r") as zf:
        sha_lines = zf.read("run_dir/SHA256SUMS.txt").decode("utf-8").strip().splitlines()
        zip_verified = 0
        for row in sha_lines:
            eh, rel = row.split("  ", 1)
            ah = hashlib.sha256(zf.read(f"run_dir/{rel}")).hexdigest()
            assert ah == eh, f"AMOCL archive mismatch: {rel}"
            zip_verified += 1

    # ── 3. Memory Instrumentation & Host Environment Probe (Phase A9) ─────────
    mem_sanity = SC.verify_memory_instrumentation(alloc_mib=16)
    assert mem_sanity["passed"], f"Memory instrumentation sanity check failed: {mem_sanity}"
    host_now = SC.read_host_counters()
    dk_cp = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True, check=False)

    receipt = {
        "schema_version": "sgcci-baseline-ownership-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": "structural-generalization-confidence-aware-construction-intelligence",
        "worktree": str(REPO_ROOT),
        "branch": "feat/geometry-model2-development",
        "head_commit": ss2_head,
        "ancestry_verified": ancestry,
        "main_repo": {
            "head": main_head,
            "expected": "753745ebfba4bd09d0d09c0a9ae6b91e45329b0c",
            "untouched": main_head == "753745ebfba4bd09d0d09c0a9ae6b91e45329b0c",
            "dirty_lines": len(main_status.splitlines()) if main_status else 0,
        },
        "ss1_worktrees_live_read_only": ss1_states,
        "runtime_invariants": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "CACHE_VERSION": str(CACHE_VERSION),
            "search_engines": list(P.SEARCH_ENGINES.keys()),
            "policy_profiles": list(P.MODEL2_POLICY_PROFILES.keys()),
        },
        "geometry_inventory_from_source": {
            "dynamic_construction_operators_count": len(OP.OPERATOR_SPECS),
            "goal_enum_count": len(OP.SUPPORTED_GOAL_KINDS),
            "implemented_goal_kinds_count": len(impl_goals),
            "unimplemented_goal_kinds": unimpl_goals,
            "shared_registry_entries_count": len(getattr(REG, "REGISTRY", {})),
            "shared_registry_version": getattr(REG, "REGISTRY_VERSION", None),
        },
        "amocl_archive_verification": {
            "archive_dir": str(AMOCL_ARCHIVE_DIR),
            "zip_sha256": zip_sha,
            "bundle_sha256": bnd_sha,
            "bundle_verify_exit_code": bnd_rc,
            "zip_sha256sums_verified": f"{zip_verified}/{len(sha_lines)}",
            "amocl_fresh_146_sha256": fresh_146_sha,
            "checkpoints_loaded": {"historical": len(hist_loaded), "dcp": len(dcp_loaded), "amocl": len(amocl_loaded)},
        },
        "memory_instrumentation_verification": mem_sanity,
        "environment": {
            "platform": platform.platform(),
            "logical_cpus": os.cpu_count(),
            "host_counters": host_now,
            "docker_cli": shutil.which("docker"),
            "docker_daemon_ready": dk_cp.returncode == 0,
            "linux_target_profile_status": "TARGET_LINUX_PROFILE_READY" if dk_cp.returncode == 0 else "TARGET_LINUX_PROFILE_NOT_MEASURED",
        },
    }
    (RUN_DIR / "BASELINE_AND_OWNERSHIP_RECEIPT.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")

    # ── 4. Append-Only AMOCL Evidence Reconciliation (Phase A3-A9) ────────────
    amocl_c2 = json.loads((AMOCL_RUN_DIR / "MODEL2_OBJECTIVE_CONDITIONED_LEARNING_RESULTS.json").read_text(encoding="utf-8"))
    amocl_fresh = json.loads((AMOCL_RUN_DIR / "FRESH_MULTI_OBJECTIVE_COMPOSITIONAL_EVALUATION.json").read_text(encoding="utf-8"))
    amocl_div = json.loads((AMOCL_RUN_DIR / "CONSTRUCTION_QUALITY_AND_METHOD_DIVERSITY_REPORT.json").read_text(encoding="utf-8"))
    amocl_rt = json.loads((AMOCL_RUN_DIR / "MATCHED_STAGE_AWARE_PERFORMANCE.json").read_text(encoding="utf-8"))
    amocl_exp = json.loads((AMOCL_RUN_DIR / "MODEL2_MULTI_OBJECTIVE_EXPERIENCE_REPORT.json").read_text(encoding="utf-8"))
    amocl_final = json.loads((AMOCL_RUN_DIR / "FINAL_ADOPTION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
    amocl_mat = json.loads((AMOCL_RUN_DIR / "SS2_LONG_TERM_RESEARCH_MATURITY_MATRIX.json").read_text(encoding="utf-8"))

    # A6 exact audit on AGCI_ALL_240 splits
    agci_doc = json.loads(Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json").read_text(encoding="utf-8"))
    agci_eval_keys = [k for k in agci_doc if k.startswith("agci_eval_")]
    missing_flag_cases = []
    for k in agci_eval_keys:
        for sp in agci_doc[k]:
            if "is_positive" not in sp and "expected_negative" not in sp:
                missing_flag_cases.append({"split": k, "problem_id": sp.get("problem_id")})

    reconciliation = {
        "schema_version": "sgcci-amocl-evidence-reconciliation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "append_only_correction_target": str(AMOCL_RUN_DIR),
        "historical_amocl_files_mutated": False,
        "a3_candidate_selection_integrity": {
            "verdict": "AMOCL_POST_HOC_SELECTION_IDENTIFIED",
            "cycle2_locked_selected_candidates": amocl_c2["selected_candidates"],
            "cycle4_fresh_selected_arms": amocl_fresh["gate_evaluations_fresh"]["selected_fresh_arms"],
            "discrepancies": [
                "First-plan arm switched from Cycle 2 StageAware_DCP_V4_then_93d_norekey to Unified_V5_rel98_linear_noguard after observing AMOCL Fresh-146 results (7.758 vs 7.983).",
                "Continuation arm switched from Cycle 2 Unified_V5_rel98_linear_noguard to Unified_V5_161d_linear after observing Fresh-146 (5.043 vs 5.486).",
                "Strongest frozen comparator shifted from Cycle 2 Frozen_DCP_V4_full151 to Frozen_93d on full_search / cont (13.342 / 5.914 vs 13.817 / 6.943) via min(...) in run_amocl_cycle4_fresh_eval_and_consolidate.py:395-400.",
            ],
            "reclassification": "AMOCL Fresh-146 PASS (MULTI_OBJECTIVE_LEARNING_GAIN_VERIFIED) is reclassified as EXPLORATORY only; AMOCL Fresh-146 is designated a historical regression/diagnostic corpus.",
        },
        "a4_runtime_gate_reconciliation": {
            "observed_fresh_gate_flag": amocl_fresh["gate_evaluations_fresh"]["full_search_gate_best_amocl"]["checks"]["runtime_non_inferiority"],
            "observed_host_runtime_flag": amocl_fresh["gate_evaluations_fresh"]["full_search_gate_best_amocl"]["host_runtime_flag"],
            "observed_cycle3_runtime_verdict": amocl_rt["host_m4_runtime_verdict"],
            "observed_bg_cpu_max_pct": amocl_rt["host_monitoring"]["max_background_cpu_pct"],
            "root_cause": "run_amocl_cycle4_fresh_eval_and_consolidate.py:404-406 called evaluate_amocl_gates without passing max_host_cpu_pct, so runtime_non_inferiority=True reflected only single-shot search-wall p95 screening (117.612ms vs 141.427ms), NOT idle-host M4 CI95 qualification.",
        },
        "a5_metric_timer_boundaries": {
            "amocl_fresh_146_mp3_corrected": {
                "Unified_V5_rel98_linear_noguard": {
                    "search_wall_p95_ms_wrongly_called_bundle_in_Q34": amocl_fresh["max_plans_3_arms"]["Unified_V5_rel98_linear_noguard"]["overall"]["positive_attempt_wall_p95_ms"],
                    "actual_search_plus_scene3d_bundle_p95_ms": amocl_fresh["max_plans_3_arms"]["Unified_V5_rel98_linear_noguard"]["overall"]["t_bundle_p95_ms"],
                },
                "M0_deep_prereq": {
                    "search_wall_p95_ms": amocl_fresh["max_plans_3_arms"]["M0_deep_prereq"]["overall"]["positive_attempt_wall_p95_ms"],
                    "actual_search_plus_scene3d_bundle_p95_ms": amocl_fresh["max_plans_3_arms"]["M0_deep_prereq"]["overall"]["t_bundle_p95_ms"],
                },
            },
            "correction": "SGCCI strictly disaggregates 9 timers: first_plan_discovered_ms, first_plan_verified_ms, search_wall_ms, exact_verify_ms, graph_compile_ms, presentation_and_scene3d_ms, serialization_ms, complete_bundle_ms, and independent_replay_ms.",
        },
        "a6_diversity_and_count_reconciliation": {
            "reported_in_construction_quality_json": {
                "positive_solved": amocl_div["agci_all_240_diversity_by_arm"]["M0_deep"]["positive_solved"],
                "multiplan_cases": amocl_div["agci_all_240_diversity_by_arm"]["M0_deep"]["four_counters"]["multiplan_cases"],
                "alternative_plans_total": amocl_div["agci_all_240_diversity_by_arm"]["M0_deep"]["four_counters"]["alternative_plans_total"],
                "plans_valid_total": amocl_div["agci_all_240_diversity_by_arm"]["M0_deep"]["plans_valid_total"],
            },
            "reported_in_master_report_c0": {"positive_solved": 206, "multiplan_cases": 106, "plans_valid_total": 410},
            "root_cause": "run_amocl_cycle3_quality_reuse_and_runtime.py:236 used `bool(sp.get('is_positive', not sp.get('expected_negative', True)))`. Across 240 agci_eval_* cases, 23 valid positive specs lacked both keys, so they were classified as expected_positive=False in pos_rows (yielding 206-23=183 solved, 106-2=104 multiplan) while plans_valid_total summed all 240 rows (=410).",
            "missing_flag_cases_count": len(missing_flag_cases),
            "sample_missing_flag_cases": missing_flag_cases[:5],
        },
        "a7_learning_evidence_reconciliation": {
            "stale_q_answers_vs_fresh_gate": "Q08/Q16/Q19 in FINAL_MASTER_REPORT.md still contained pre-run template wording ('tuong duong M0 / khong vuot gate') alongside Rel98=12.742 vs M0_deep=16.45 (-22.54%) and full_search=MULTI_OBJECTIVE_LEARNING_GAIN_VERIFIED (caused by static Vietnamese strings not updated dynamically for fresh PASS on Fresh-146 vs FAIL on DCP-140).",
            "forgetting_scope": "AMOCL forgetting checks verified mathematical capability (0 lost plans/solved cases), NOT absence of learned-efficiency forgetting vs frozen comparators on meaningful cohorts.",
            "stage_a_vs_stage_b_conflict": {
                "reported_problem_level_top_op_conflict_rate": amocl_exp["stage_a_vs_stage_b_conflict_analysis"]["problem_level_top_op_conflict_rate"],
                "methodological_nuance": "Problem-level disagreement between Stage A (Plan 1) and Stage B (Continuation) compares preferred operators across DIFFERENT search states/candidate sets (after Plan 1 solutions were already accepted), so 1.0 indicates stage-role complementarity across states, not direct same-state label contradiction.",
            },
        },
        "a8_maturity_terminology_correction": {
            "historical_overclaim": amocl_mat["dimensions"]["exact_arithmetic_and_bounds"]["level"],
            "corrected_taxonomy": {
                "exact_arithmetic_and_bounds": "MATHEMATICALLY_VERIFIED_WITH_DOMAIN_BOUND",
                "dynamic_planning_and_adaptive_m0": "OPT_IN_DEVELOPMENT_READY",
                "ephemeral_proof_reuse": "OPT_IN_DEVELOPMENT_READY",
                "model2_learned_policy": "RESEARCH_QUALIFIED_EXPLORATORY_V5_DEFAULT_PRESERVED",
                "standalone_runtime_qualification": "INCONCLUSIVE_PENDING_IDLE_AND_LINUX",
                "integrated_production_qualification": "NO",
            },
        },
        "a9_resource_accounting_correction": {
            "historical_defect": "AMOCL reported rss_after_mib=0.0 due to missing 64-bit argtypes/restype on ctypes.windll.kernel32.GetCurrentProcess/GetProcessMemoryInfo causing handle truncation on Windows 11 64-bit.",
            "fixed_harness_verified": mem_sanity,
        },
    }
    (RUN_DIR / "AMOCL_EVIDENCE_RECONCILIATION.json").write_text(json.dumps(reconciliation, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # ── 5. Preregistered Protocol & Data Three-Way Separation ─────────────────
    protocol = {
        "schema_version": "sgcci-preregistered-protocol/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "data_three_way_separation": {
            "training_and_dev": ["agci_train", "ms_dev", "agci_dev", "dcp_fresh_140 (calibration/dev only in SGCCI)"],
            "historical_diagnostic_regression": ["agci_eval_240", "amocl_fresh_146", "Prospective_75", "S2_48", "ad_fresh_rep", "ad_fresh_hard"],
            "phase_b_confirmatory_rel98_locked": "rel98_confirmatory_eval_120 (strictly isolated from all development/calibration)",
            "phase_j_final_structural_holdout": "sgcci_final_structural_eval (frozen prior to final eval; 0 overlap with all above)",
        },
        "hypotheses": {
            "H1_relational_vs_id": "ID-free relational representations achieve stronger structural transfer on disjoint/compositional cohorts than ID-biased representations.",
            "H2_graph_descriptors": "Pre-execution deterministic graph descriptors (G8) resolve representation distinctions missed by Rel98.",
            "H3_confidence_selective_guidance": "Pre-decision confidence-aware selective guidance reduces harmful search losses vs Rel98 no-guard while preserving in-domain gains and 0 plan loss.",
            "H4_verified_diversity": "Verified canonical_method_signature_v2 counterfactual supervision discovers more distinct mathematical methods than matched deterministic novelty M0.",
            "H5_objective_interactions": "Stage x candidate-feature interactions (G9) shift relative action rankings across stages without additive cancellation.",
            "H6_overhead_justified": "Feature/confidence/cache overhead remains justified by net wall-clock and resource savings.",
        },
        "gates": {
            "phase_b_rel98_confirmatory": {"min_objective_gain_vs_m0": 0.10, "max_latency_p95_ratio": 1.10, "must_match_or_beat_strongest_frozen": False},
            "phase_l_structural_generalization": {"min_objective_gain_vs_m0": 0.10, "max_latency_p95_ratio": 1.10, "must_match_or_beat_strongest_frozen": False},
            "phase_h_negative_case_target": {"min_negative_reduction_vs_m0_deep": 0.30, "zero_false_refusal_near_boundary": True},
        },
    }
    (MANIFESTS_DIR / "preregistered_sgcci_protocol.json").write_text(json.dumps(protocol, indent=2) + "\n", encoding="utf-8")

    print(
        f"CYCLE 0 SETUP COMPLETE | head={ss2_head[:9]} | amocl_zip_verified={zip_verified}/{len(sha_lines)} | mem_delta_16m={mem_sanity['delta_working_set_mib']}MiB",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
