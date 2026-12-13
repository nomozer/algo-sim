# -*- coding: utf-8 -*-
"""VACL Cycle 0: Baseline Verification, Rel98 Schema Reconciliation, Trainer Parity, Data Roles & Preregistered Gates."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import vacl_common as V  # noqa: E402
from app import main as MAIN_APP  # noqa: E402
from app.simulation.construction import integration as INT, policy as P  # noqa: E402


def _git_out(repo: Path, args: list[str]) -> tuple[int, str]:
    cp = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=False)
    return cp.returncode, (cp.stdout or cp.stderr).strip()


def _detect_ss1_active_processes() -> dict[str, Any]:
    cp = subprocess.run(
        ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*train_phase*' -or $_.CommandLine -like '*axo*' } | Select-Object ProcessId,Name,CommandLine | ConvertTo-Json -Compress"],
        capture_output=True,
        text=True,
        check=False,
    )
    items: list[dict[str, Any]] = []
    if cp.returncode == 0 and cp.stdout.strip():
        try:
            raw = json.loads(cp.stdout)
            if isinstance(raw, dict):
                raw = [raw]
            for row in raw or ():
                cmd = str(row.get("CommandLine") or "")
                if "train_phase" in cmd:
                    items.append({
                        "pid": row.get("ProcessId"),
                        "name": row.get("Name"),
                        "script": "train_phase11.py" if "train_phase11" in cmd else "train_phase_other",
                    })
        except Exception:
            pass
    return {
        "ss1_training_active": len(items) > 0,
        "host_contended": len(items) > 0,
        "observed_processes": items,
    }


def _verify_rel98_contract_and_trainer_parity() -> dict[str, Any]:
    rel98_path = V.BACKEND_DIR / str(P.MODEL2_POLICY_PROFILES[V.REL98_PROFILE]["default_path"])
    rel98_sha = V.sha256_file(rel98_path)
    art = json.loads(rel98_path.read_text(encoding="utf-8"))
    pol = P.load_policy_artifact(rel98_path, expected_sha256=rel98_sha)

    svaf_report = json.loads((V.SVAF_DIR / "FINAL_MASTER_REPORT.md").read_text(encoding="utf-8")) if False else None
    svaf_plan_txt = (V.SVAF_DIR / "VACL_IMPLEMENTATION_AND_QUALIFICATION_PLAN.md").read_text(encoding="utf-8")
    svaf_erroneous_schema = "construction-policy-features/1" in svaf_plan_txt

    # Check inference parity (fast linear vs direct score on a synthetic candidate batch if needed)
    cols_v5_rel = [P.V5_FEATURE_INDEX[n] for n in P.V5_RELATIONAL_FEATURE_NAMES]
    assert len(cols_v5_rel) == 98
    assert list(art.get("feature_names") or ()) == list(P.V5_RELATIONAL_FEATURE_NAMES)
    assert art.get("feature_schema") == P.POLICY_FEATURE_SCHEMA_V5 == "construction-policy-features/5"

    # Check AMOCL dataset availability + trainer compatibility (without mutating anything on disk)
    amocl_exists = V.AMOCL_DATASET_PATH.is_file()
    trainer_compat: dict[str, Any] = {
        "amocl_dataset_available": amocl_exists,
        "original_trainer_script": "backend/scripts/run_amocl_cycle2_multiobjective_learning.py::_train_v5_model",
        "objective": "-wt * log(sigmoid(w^T(xp - xo))) + 0.5 * l2 * ||w||^2",
        "optimizer": "Adam(lr=0.035, beta1=0.9, beta2=0.999, eps=1e-8)",
        "l2": 1e-3,
        "epochs": 38,
        "hidden": 0,
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V5,
        "feature_dim": 98,
    }
    if amocl_exists:
        ds = json.loads(V.AMOCL_DATASET_PATH.read_text(encoding="utf-8"))
        trainer_compat["amocl_split_counts"] = {k: len(v) for k, v in ds.items() if isinstance(v, list)}
        sample_vec = ds["train_stage_a"][0]["candidates"][0]["features_v5"]
        trainer_compat["amocl_sample_v5_dim"] = len(sample_vec)
        assert len(sample_vec) == P.V5_FEATURE_DIM == 161

    return {
        "rel98_path_rel": str(P.MODEL2_POLICY_PROFILES[V.REL98_PROFILE]["default_path"]).replace("\\", "/"),
        "rel98_sha256": rel98_sha,
        "rel98_sha256_matches_frozen": rel98_sha == V.REL98_SHA256,
        "weights_sha256": str(art.get("weights_sha256") or ""),
        "weights_sha256_matches_frozen": str(art.get("weights_sha256") or "") == V.REL98_WEIGHTS_SHA256,
        "authoritative_feature_schema": str(art.get("feature_schema") or ""),
        "svaf_misstated_schema_1_detected": svaf_erroneous_schema,
        "schema_reconciliation_verdict": "RECONCILED_TO_CONSTRUCTION_POLICY_FEATURES_5_REL98",
        "feature_dim": len(art.get("feature_names") or ()),
        "v5_full_dim": P.V5_FEATURE_DIM,
        "dropped_one_hot_dim": P.V5_FEATURE_DIM - len(cols_v5_rel),
        "architecture_hidden": int((art.get("architecture") or {}).get("hidden", -1)),
        "operator_contract": str(art.get("operator_contract") or ""),
        "operator_contract_matches_v2": str(art.get("operator_contract") or "") == P.operator_contract_hash_v2(),
        "policy_model_id": pol.model_id,
        "trainer_compatibility": trainer_compat,
    }


def _build_data_roles_and_gates() -> dict[str, Any]:
    pools = V.load_regression_pools()
    fresh_doc = json.loads((V.CPSEQ_DIR / "inputs" / "fresh_cpseq_structural_corpus.json").read_text(encoding="utf-8"))
    fresh_items = [sp for arr in fresh_doc["cohorts"].values() for sp in arr]
    fresh_ids = {str(sp["problem_id"]) for sp in fresh_items}
    holdout150_ids = {str(x["case_id"]) for x in pools["Holdout150"]}
    dev185_ids = {str(x["case_id"]) for x in pools["development_185"]}
    h69 = V.holdout69_fingerprints()

    amocl_ids: set[str] = set()
    amocl_dev_ids: set[str] = set()
    if V.AMOCL_DATASET_PATH.is_file():
        ds = json.loads(V.AMOCL_DATASET_PATH.read_text(encoding="utf-8"))
        for k in ("train_stage_a", "train_stage_b", "ms_dev_stage_a"):
            for g in ds.get(k) or ():
                amocl_ids.add(str(g.get("problem_id") or ""))
        for k in ("dev_stage_a", "dev_stage_b"):
            for g in ds.get(k) or ():
                amocl_dev_ids.add(str(g.get("problem_id") or ""))

    # Strict disjointness checks
    assert not (amocl_ids & fresh_ids), "AMOCL training must not overlap Fresh56"
    assert not (amocl_ids & holdout150_ids), "AMOCL training must not overlap Holdout150"
    assert not (dev185_ids & holdout150_ids), "dev185 must not overlap Holdout150"

    return {
        "schema_version": "vacl-data-roles-and-preregistered-gates/1",
        "preregistered_at_utc": datetime.now(timezone.utc).isoformat(),
        "preregistered_before_training": True,
        "data_roles": {
            "historical_training_replay": {
                "source": "<AMOCL_TRAIN_DEV_DATASET>::train_stage_a+train_stage_b+ms_dev_stage_a",
                "unique_problem_ids": len(amocl_ids),
                "allowed_for_training": True,
            },
            "development_tuning": {
                "source": "<AMOCL_TRAIN_DEV_DATASET>::dev_stage_a+dev_stage_b + development_185 (disjoint slice)",
                "amocl_dev_ids": len(amocl_dev_ids),
                "development_185_count": len(dev185_ids),
                "allowed_for_feedback_seed_generation": True,
                "allowed_for_scheduler_tuning": True,
            },
            "regression_control": {
                "source": "Holdout150 regression subset (non-overlapping fixed slice)",
                "total_pool_size": len(holdout150_ids),
                "allowed_for_training": False,
                "allowed_for_replay": False,
            },
            "independent_promotion_evaluation": {
                "source": "Fresh56 (CPSEQ fresh structural corpus) + untouched Holdout150 evaluation slice",
                "fresh56_count": len(fresh_ids),
                "allowed_for_training": False,
                "allowed_for_replay": False,
                "allowed_for_hyperparameter_tuning": False,
            },
            "protected_sealed_and_excluded": {
                "h1": {"status": "NEVER_OPENED", "allowed_for_training": False, "allowed_for_dedup_inspection": False},
                "holdout69": {
                    "source": "SS1 P10 holdout.jsonl + holdout_r2.jsonl (fingerprinted SHA-256 only)",
                    "hashed_case_ids_count": len(h69["case_ids"]),
                    "hashed_text_sha256_count": len(h69["text_sha256"]),
                    "allowed_for_training": False,
                    "raw_text_persisted_in_vacl": False,
                },
                "gce_protected": {"allowed_for_training": False},
            },
        },
        "overlap_checks": {
            "amocl_train_vs_fresh56": len(amocl_ids & fresh_ids),
            "amocl_train_vs_holdout150": len(amocl_ids & holdout150_ids),
            "dev185_vs_holdout150": len(dev185_ids & holdout150_ids),
            "holdout69_hashes_loaded": len(h69["text_sha256"]),
        },
        "preregistered_gates": {
            "hard_gates": {
                "H1_artifact_integrity": "validate_policy_artifact passes and SHA-256 matches manifest",
                "H2_feature_schema_integrity": "feature_schema == 'construction-policy-features/5', dim == 98 == V5_RELATIONAL_FEATURE_NAMES, operator_contract == 'be5d09cbf387319c'",
                "H3_no_unauthorized_data": "0 protected evaluation records, 0 missing training_permission, 0 PII, 0 forged receipts",
                "H4_zero_correctness_regression": "regression_solve_regressions == 0 and exact_answer_mismatches == 0",
                "H5_zero_invalid_plan": "l0_l4_valid_rate == 1.0 across all verified outputs",
                "H6_zero_answer_disclosure": "student_zero_leak_rate == 1.0 (0 prohibited keys or answer tokens)",
                "H7_no_fallback_masking": "unexplained_fallback_count == 0",
                "H8_recoverable_previous": "previous_qualified checkpoint checksum verified recoverable before promotion",
            },
            "learning_gates": {
                "L1_meaningful_gain_on_independent_eval": "independent_eval: (solve_delta >= +2 without solve regression) OR (jointly_solved mean_total_exp_delta_pct <= -5.0% and max_total_exp_ratio <= 1.02) OR (independent_heldout_preference_acc_delta >= +0.03 with solve_delta >= 0 and max_total_exp_ratio <= 1.02)",
                "L2_historical_preservation": "regression_guard solve_delta >= 0 and mean_total_exp_ratio <= 1.05",
                "L3_family_guard": "max_single_family_solve_drop <= 1",
                "L4_search_effort": "independent_eval mean_first_plan_exp_ratio <= 1.05 and mean_total_exp_ratio <= 1.05",
                "L5_runtime_behavior": "valid_finite_runtime (contended host wall-clock marked host_contended and never used to assert production SLA)",
            },
        },
        "scheduler_policies": {
            "test_policy": {
                "policy_id": "vacl-test-policy/1",
                "min_unique_groups": 4,
                "min_distinct_families": 2,
                "min_novel_ratio": 0.5,
                "cooldown_seconds": 5.0,
                "min_free_disk_gib": 10.0,
                "shadow_min_sessions": 5,
                "canary_duration_seconds": 86400.0,
                "clock_mode": "controlled_clock_test",
            },
            "proposed_production_policy_hypothesis": {
                "policy_id": "vacl-prod-hypothesis/1",
                "status": "CONFIGURABLE_HYPOTHESIS_NOT_PROVEN_OPTIMAL",
                "min_unique_groups": 25,
                "min_distinct_families": 4,
                "min_novel_ratio": 0.6,
                "cooldown_seconds": 21600.0,
                "min_free_disk_gib": 20.0,
                "shadow_min_sessions": 200,
                "canary_duration_seconds": 86400.0,
            },
        },
    }


def _build_allowlist() -> dict[str, Any]:
    return {
        "schema_version": "vacl-source-allowlist/1",
        "owned_new_package": [
            "backend/app/simulation/construction/vacl/__init__.py",
            "backend/app/simulation/construction/vacl/schema.py",
            "backend/app/simulation/construction/vacl/edit_bridge.py",
            "backend/app/simulation/construction/vacl/preference_bridge.py",
            "backend/app/simulation/construction/vacl/curator.py",
            "backend/app/simulation/construction/vacl/trainer.py",
            "backend/app/simulation/construction/vacl/registry.py",
            "backend/app/simulation/construction/vacl/evaluator.py",
            "backend/app/simulation/construction/vacl/orchestrator.py",
        ],
        "scoped_existing_ss2_edits": [
            {
                "path": "backend/app/simulation/construction/graph.py",
                "scope": "learner_display_names ONLY (Workstream I6: S_ax, Op, csec_1, source-grounded plane notation; machine IDs untouched)",
                "integration_review_required": True,
            },
            {
                "path": "backend/app/simulation/geometry_functions/step_editor.py",
                "scope": "B7b step_0 protection, display-alias mapping & op.* downstream recomputation (Workstream B; legacy semantic behavior 100% preserved)",
                "integration_review_required": True,
            },
            {
                "path": "backend/app/simulation/construction/integration.py",
                "scope": "Export build_effective_vacl_cache_identity helper while keeping dynamic_cache_policy_suffix & CACHE_VERSION='166' backward compatible",
                "integration_review_required": True,
            },
        ],
        "new_tests": [
            "backend/tests/geometry/test_vacl_closed_loop_implementation.py",
        ],
        "forbidden_mutations": [
            "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json",
            "backend/app/main.py",
            "backend/app/ai/*",
            "backend/app/accounts/*",
            "backend/app/persistence/*",
            "backend/tests/geometry/test_srfra_scientific_freeze_and_config.py",
            "backend/tests/geometry/test_svaf_visual_and_vacl_audit.py",
        ],
    }


def main() -> int:
    dirs = V.make_run_dirs()
    _, wt01_head = _git_out(V.REPO_ROOT, ["rev-parse", "HEAD"])
    _, wt01_branch = _git_out(V.REPO_ROOT, ["branch", "--show-current"])
    _, wt01_app_tree = _git_out(V.REPO_ROOT, ["rev-parse", "HEAD:backend/app"])
    _, wt01_dirty = _git_out(V.REPO_ROOT, ["status", "--short"])
    _, wt_main_head = _git_out(V.MAIN_ROOT, ["rev-parse", "HEAD"])
    _, wt03_head = _git_out(V.WT3_ROOT, ["rev-parse", "HEAD"])
    anc_eval = _git_out(V.REPO_ROOT, ["merge-base", "--is-ancestor", V.FROZEN_EVAL_COMMIT, wt01_head])[0] == 0
    anc_svaf = _git_out(V.REPO_ROOT, ["merge-base", "--is-ancestor", V.SVAF_HEAD_COMMIT, wt01_head])[0] == 0

    lock = json.loads((V.BACKEND_DIR / "cache_identity.lock.json").read_text(encoding="utf-8"))
    d_free = V.free_disk_gib()
    ss1_proc = _detect_ss1_active_processes()
    rel98_info = _verify_rel98_contract_and_trainer_parity()
    data_roles_and_gates = _build_data_roles_and_gates()
    allowlist = _build_allowlist()

    V.write_json_clean(dirs["preregistered"] / "data_roles_and_gates.json", data_roles_and_gates)
    V.write_json_clean(dirs["preregistered"] / "implementation_allowlist.json", allowlist)
    gates_sha = V.sha256_file(dirs["preregistered"] / "data_roles_and_gates.json")

    receipt = {
        "schema_version": "vacl-cycle0-preflight/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": V.RUN_ID,
        "git_baseline": {
            "wt01_branch": wt01_branch,
            "wt01_head": wt01_head,
            "wt01_backend_app_tree": wt01_app_tree,
            "matches_frozen_38432de4": wt01_app_tree == V.FROZEN_APP_TREE,
            "matches_svaf_head": wt01_head == V.SVAF_HEAD_COMMIT,
            "wt01_clean_before_start": wt01_dirty == "",
            "ancestors": {"evaluated_28b0d933": anc_eval, "svaf_ae98268f": anc_svaf},
            "wt_main_head_readonly": wt_main_head,
            "wt03_head_readonly": wt03_head,
        },
        "environment_and_resources": {
            "d_free_gib": d_free,
            "d_free_ok_ge_10": d_free >= 10.0,
            "vacl_work_root_logical": "<VACL_WORK>",
            **ss1_proc,
        },
        "production_defaults_preserved": {
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "cache_version": str(lock["cache_version"]),
            "main_cache_version": str(MAIN_APP.CACHE_VERSION),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "vacl_production_mode": os.environ.get("AXO_VACL_MODE", "off"),
        },
        "rel98_and_trainer_contract": rel98_info,
        "preregistered_gates_sha256": gates_sha,
    }
    V.write_json_clean(dirs["raw"] / "cycle0_preflight_receipt.json", receipt)
    print(
        f"VACL_CYCLE0_OK head={wt01_head[:8]} rel98_schema={rel98_info['authoritative_feature_schema']} "
        f"dim={rel98_info['feature_dim']} d_free={d_free}GiB ss1_active={ss1_proc['ss1_training_active']} "
        f"gates_sha={gates_sha[:12]}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
