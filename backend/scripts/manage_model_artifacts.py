# -*- coding: utf-8 -*-
"""Unified Model Artifact Management (Model 1 + Model 2) — inventory, unified manifest & backup/restore verification.

Reuses `app.ai.local_slm_runtime`, `scripts/provision_local_slm.py`, and `app.simulation.construction.policy`
without mutating any existing weights/GGUF/policy JSON bytes and without adding database tables.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.local_slm_runtime import (  # noqa: E402
    DEFAULT_LOCAL_SLM_MODEL_KEY,
    FINETUNED_LOCAL_SLM_MODEL_KEY,
    LLAMA_CPP_RUNTIME_SPECS_BY_PLATFORM,
    LOCAL_SLM_MODELS,
    V9_LOCAL_SLM_MODEL_KEY,
    compute_model1_semantic_fingerprint,
    read_active_local_slm_model_key,
    resolve_local_slm_cache_dir,
)
from app.simulation.construction.policy import (  # noqa: E402
    POLICY_ARTIFACT_SCHEMA,
    POLICY_FEATURE_SCHEMA,
    PolicyLoadError,
    load_policy_artifact,
    operator_contract_hash,
)

MODEL2_SHIPPED_POLICY = (
    BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v5.json"
)
MODEL2_LEGACY_V3_S1_POLICY = (
    BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v3_s1.json"
)
MODEL2_V5_REG_PATH = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "coordinated-geometry-integration-learnable-policy"
    / "MODEL2_ADOPTION_DECISION.json"
)
MODEL2_VERSION_REG_PATH = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "search-engine-optimization-model2-v3"
    / "MODEL2_VERSION_REGISTRY.json"
)
MODEL2_V4_REG_PATH = (
    REPO_ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "semantic-grounding-adaptive-construction"
    / "MODEL2_TRAINING_AND_ARTIFACT_REGISTRY.json"
)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _file_record(path: Path, *, base_dir: Path | None = None, compute_hash: bool = True) -> dict[str, Any]:
    exists = path.is_file()
    rel = str(path.relative_to(base_dir)) if (base_dir is not None and path.is_relative_to(base_dir)) else str(path)
    if not exists:
        return {"path": rel, "status": "MISSING", "size_bytes": None, "sha256": None}
    return {
        "path": rel,
        "status": "PRESENT",
        "size_bytes": int(path.stat().st_size),
        "sha256": sha256_file(path) if compute_hash else None,
    }


def _head_sha() -> str:
    return subprocess.run(
        ["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    ).stdout.strip() or "unknown"


def _resolve_base_hf_local_dir(cache: Path) -> dict[str, Any]:
    """Resolve base Hugging Face checkpoint directory cleanly across modern (`base_hf/Qwen3-0.6B`) and legacy layouts."""
    qwen_subdir = cache / "base_hf" / "Qwen3-0.6B"
    flat_dir = cache / "base_hf"
    legacy_dir = cache / "adapters" / "base_hf"

    for cand in (qwen_subdir, flat_dir):
        if cand.is_dir() and ((cand / "config.json").is_file() or (cand / "model.safetensors").is_file()):
            return {"path": str(cand), "status": "PRESENT"}
    if legacy_dir.exists():
        return {"path": str(legacy_dir), "status": "PRESENT"}
    return {"path": str(qwen_subdir), "status": "MISSING"}


def collect_inventory(*, cache_dir: str | Path | None = None, verify_hashes: bool = True) -> dict[str, Any]:
    cache = resolve_local_slm_cache_dir(cache_dir)
    active_m1 = read_active_local_slm_model_key(cache) or V9_LOCAL_SLM_MODEL_KEY

    # Model 1 runtime GGUFs
    m1_models: dict[str, Any] = {}
    for key, spec in LOCAL_SLM_MODELS.items():
        fpath = cache / "models" / spec.model_key / spec.filename
        rec = _file_record(fpath, compute_hash=verify_hashes)
        rec["expected_sha256"] = spec.sha256
        rec["sha256_match"] = (rec["sha256"] == spec.sha256) if rec["sha256"] else False
        rec["role"] = spec.role
        rec["is_active"] = key == active_m1
        m1_models[key] = rec

    # Model 1 runtime archives & executables
    m1_archives = {
        k: {
            **_file_record(cache / "archives" / spec.asset_name, compute_hash=verify_hashes),
            "expected_sha256": spec.sha256,
        }
        for k, spec in LLAMA_CPP_RUNTIME_SPECS_BY_PLATFORM.items()
    }
    win_exe = cache / "runtime" / "llama.cpp-b12470-win-cpu-x64" / "llama-server.exe"
    m1_runtime_bin = _file_record(win_exe, compute_hash=verify_hashes)

    # Model 1 training artifacts (LoRA adapters, checkpoints, datasets, base HF)
    m1_training = {
        "base_hf_local_dir": _resolve_base_hf_local_dir(cache),
        "v7_lora_best": _file_record(cache / "adapters" / "qwen3-0.6b-axo-v7-lora" / "best" / "adapter_model.safetensors", compute_hash=verify_hashes),
        "v7_trainer_state": _file_record(cache / "adapters" / "qwen3-0.6b-axo-v7-lora" / "trainer_state.pt", compute_hash=verify_hashes),
        "v7_f16_gguf": _file_record(cache / "gguf_build" / "Qwen3-0.6B-AxoV7-F16.gguf", compute_hash=verify_hashes),
        "v9_lora_best": _file_record(cache / "adapters" / "qwen3-0.6b-axo-v9-lora" / "best" / "adapter_model.safetensors", compute_hash=verify_hashes),
        "v9_trainer_state": _file_record(cache / "adapters" / "qwen3-0.6b-axo-v9-lora" / "trainer_state.pt", compute_hash=verify_hashes),
        "v9_f16_gguf": _file_record(cache / "gguf_build" / "Qwen3-0.6B-AxoV9-F16.gguf", compute_hash=verify_hashes),
        "v7_train_jsonl": _file_record(cache / "training" / "datasets" / "train.jsonl", compute_hash=verify_hashes),
        "v7_val_jsonl": _file_record(cache / "training" / "datasets" / "val.jsonl", compute_hash=verify_hashes),
        "v9_train_jsonl": _file_record(cache / "training" / "datasets_v9" / "train_v9.jsonl", compute_hash=verify_hashes),
        "v9_val_jsonl": _file_record(cache / "training" / "datasets_v9" / "val_v9.jsonl", compute_hash=verify_hashes),
        "convert_script": _file_record(cache / "training" / "tools" / "convert_hf_to_gguf_b12470.py", compute_hash=verify_hashes),
    }

    # Model 2 shipped policy (V5) + preserved legacy V3_S1 + research artifacts V1-V4 + V5 store + datasets
    m2_root = cache / "model2-policy"
    m2_shipped = _file_record(MODEL2_SHIPPED_POLICY, base_dir=REPO_ROOT, compute_hash=verify_hashes)
    m2_legacy_v3_s1 = _file_record(MODEL2_LEGACY_V3_S1_POLICY, base_dir=REPO_ROOT, compute_hash=verify_hashes)
    m2_models: dict[str, Any] = {}
    if (m2_root / "models").is_dir():
        for p in sorted((m2_root / "models").glob("*.json")):
            if p.name.endswith(".training_report.json"):
                continue
            rec = _file_record(p, compute_hash=verify_hashes)
            try:
                art = json.loads(p.read_text(encoding="utf-8"))
                rec["model_version"] = art.get("model_version")
                rec["operator_contract"] = art.get("operator_contract")
                rec["weights_sha256"] = art.get("weights_sha256")
            except Exception:
                rec["model_version"] = p.stem
            m2_models[p.stem] = rec

    m2_v5_models: dict[str, Any] = {}
    v5_models_dir = m2_root / "v5_integrated" / "models"
    if v5_models_dir.is_dir():
        for p in sorted(v5_models_dir.glob("*.json")):
            if p.name.endswith(".training_report.json"):
                continue
            rec = _file_record(p, compute_hash=verify_hashes)
            try:
                art = json.loads(p.read_text(encoding="utf-8"))
                rec["model_version"] = art.get("model_version")
                rec["operator_contract"] = art.get("operator_contract")
                rec["weights_sha256"] = art.get("weights_sha256")
            except Exception:
                rec["model_version"] = p.stem
            m2_v5_models[p.stem] = rec

    m2_datasets: dict[str, Any] = {}
    if (m2_root / "datasets").is_dir():
        for p in sorted((m2_root / "datasets").glob("*.json")):
            m2_datasets[p.stem] = _file_record(p, compute_hash=False)
            m2_datasets[p.stem]["sha256"] = sha256_file(p)

    # Needle 3 comparator
    needle3_cact = cache / "models" / "needle3" / "needle3.cact"
    needle3_rec = _file_record(needle3_cact, compute_hash=verify_hashes)
    needle3_rec["venv_present"] = (cache / "needle3-venv").is_dir()

    return {
        "schema": "axo-model-artifact-inventory/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_commit": _head_sha(),
        "database_model_registry_status": "NOT_USED_FILE_STORAGE_PLUS_MANIFEST_AUTHORITY",
        "external_backup_status": "EXTERNAL_BACKUP_NOT_CONFIGURED",
        "model1": {
            "cache_dir": str(cache),
            "active_model_key": active_m1,
            "semantic_fingerprint": compute_model1_semantic_fingerprint(force_recompute=True),
            "runtime_ggufs": m1_models,
            "runtime_archives": m1_archives,
            "runtime_windows_binary": m1_runtime_bin,
            "training_artifacts": m1_training,
        },
        "model2": {
            "shipped_policy_artifact": m2_shipped,
            "legacy_v3_s1_policy_artifact": m2_legacy_v3_s1,
            "active_advisor_default": "trained_policy",
            "opt_in_mode": "trained_policy",
            "local_research_dir": str(m2_root),
            "models_v1_to_v4": m2_models,
            "models_v5_integrated": m2_v5_models,
            "v5_integrated_dir_present": (m2_root / "v5_integrated").is_dir(),
            "datasets": m2_datasets,
            "problems_dir_present": (m2_root / "problems").is_dir(),
            "experience_logs_present": (m2_root / "experience").is_dir(),
        },
        "needle3_comparator": needle3_rec,
    }


def build_unified_manifest(inv: dict[str, Any]) -> dict[str, Any]:
    """Build the 22-field unified metadata manifest spanning Model 1 (GGUF) and Model 2 V1-V4 (JSON policies)."""
    head = inv["source_commit"]
    now = inv["generated_at_utc"]
    entries: list[dict[str, Any]] = []

    m1_dir = Path(inv["model1"]["cache_dir"])
    v9_train_sha = inv["model1"]["training_artifacts"]["v9_train_jsonl"]["sha256"]
    v7_train_sha = inv["model1"]["training_artifacts"]["v7_train_jsonl"]["sha256"]
    for key, spec in LOCAL_SLM_MODELS.items():
        if key == "qwen2.5-0.5b-instruct-q4_k_m" and not inv["model1"]["runtime_ggufs"][key]["sha256"]:
            continue
        rec = inv["model1"]["runtime_ggufs"][key]
        is_v9 = key == V9_LOCAL_SLM_MODEL_KEY
        is_v7 = key == FINETUNED_LOCAL_SLM_MODEL_KEY
        entries.append({
            "model_id": "axo-model1-text-extractor",
            "model_role": "local_vietnamese_geometry_slm_extractor",
            "model_version": key,
            "architecture": f"{spec.family}-{spec.param_count_b}B",
            "base_model": "unsloth/Qwen3-0.6B-GGUF" if key == DEFAULT_LOCAL_SLM_MODEL_KEY else "Qwen/Qwen3-0.6B",
            "parent_version": FINETUNED_LOCAL_SLM_MODEL_KEY if is_v9 else (DEFAULT_LOCAL_SLM_MODEL_KEY if is_v7 else None),
            "artifact_type": "runtime_gguf",
            "artifact_format": "gguf",
            "artifact_path": rec["path"],
            "artifact_size_bytes": rec["size_bytes"],
            "artifact_sha256": rec["sha256"],
            "training_run_id": "axov9-lora-b12470" if is_v9 else ("axov7-lora-b12470" if is_v7 else None),
            "dataset_version": "datasets_v9" if is_v9 else ("datasets_v7" if is_v7 else None),
            "dataset_sha256": v9_train_sha if is_v9 else (v7_train_sha if is_v7 else None),
            "training_config": {"quantization": spec.quantization, "lora_merged": is_v9 or is_v7} if (is_v9 or is_v7) else None,
            "source_commit": head,
            "runtime_requirements": {"runtime": "llama.cpp", "release_tag": "b12470", "platforms": ["win-cpu-x64", "ubuntu-x64"]},
            "schema_compatibility": "typed-fact-next/2",
            "operator_contract": None,
            "evaluation_status": "PROVEN_LOCAL_SLM_DEFAULT_IN_LOCAL_FIRST" if is_v9 else "RETAINED_ROLLBACK_REFERENCE",
            "lifecycle_state": "SELECTED_AND_ACTIVE" if key == inv["model1"]["active_model_key"] else "PRESENT_VERIFIED",
            "created_at": now,
        })

    # Model 2 shipped policy + local research policies
    m2_v3_reg = json.loads(MODEL2_VERSION_REG_PATH.read_text(encoding="utf-8"))
    m2_v4_reg = json.loads(MODEL2_V4_REG_PATH.read_text(encoding="utf-8"))
    meta_by_ver: dict[str, dict[str, Any]] = {}
    for item in m2_v3_reg.get("models", []):
        meta_by_ver[item["model_version"]] = item
    for ver, item in (m2_v4_reg.get("models") or {}).items():
        meta_by_ver[ver] = item

    # Add shipped V5 opt-in artifact + preserved legacy V3_S1 first
    m2_v5_reg = json.loads(MODEL2_V5_REG_PATH.read_text(encoding="utf-8")) if MODEL2_V5_REG_PATH.is_file() else {}
    shipped = inv["model2"]["shipped_policy_artifact"]
    shipped_art = json.loads(MODEL2_SHIPPED_POLICY.read_text(encoding="utf-8"))
    entries.append({
        "model_id": "axo-construction-policy",
        "model_role": "dynamic_construction_action_ranking_policy",
        "model_version": shipped_art.get("model_version") or "v5_corr1_mlp16_s3",
        "architecture": shipped_art.get("architecture"),
        "base_model": None,
        "parent_version": "v5_r1_mlp16_lr0005_ctg05_s1",
        "artifact_type": "runtime_policy_weights",
        "artifact_format": shipped_art.get("schema_version") or POLICY_ARTIFACT_SCHEMA,
        "artifact_path": shipped["path"],
        "artifact_size_bytes": shipped["size_bytes"],
        "artifact_sha256": shipped["sha256"],
        "training_run_id": "model2-v5-corrective-s1",
        "dataset_version": "v5_integrated",
        "dataset_sha256": shipped_art.get("training_dataset_sha256"),
        "training_config": shipped_art.get("training_config") or m2_v5_reg.get("selected_candidate"),
        "source_commit": head,
        "runtime_requirements": {"engine": "DynamicConstructionPlanner", "env_flag": "AXO_MODEL2_ADVISOR_MODE=trained_policy"},
        "schema_compatibility": shipped_art.get("feature_schema") or POLICY_FEATURE_SCHEMA,
        "operator_contract": shipped_art.get("operator_contract"),
        "evaluation_status": m2_v5_reg.get("decision") or "PIN_V5_OPT_IN_KEEP_M0_OPTIMIZED_DEFAULT_OFF",
        "lifecycle_state": "SELECTED_OPT_IN_NOT_DEFAULT",
        "created_at": now,
    })

    v3_leg = inv["model2"]["legacy_v3_s1_policy_artifact"]
    v3_leg_art = json.loads(MODEL2_LEGACY_V3_S1_POLICY.read_text(encoding="utf-8"))
    v3_meta = meta_by_ver.get("v3_s1", {})
    entries.append({
        "model_id": "axo-construction-policy",
        "model_role": "dynamic_construction_action_ranking_policy",
        "model_version": "v3_s1",
        "architecture": v3_leg_art.get("architecture"),
        "base_model": None,
        "parent_version": v3_meta.get("parent_model", "v2"),
        "artifact_type": "historical_policy_weights",
        "artifact_format": POLICY_ARTIFACT_SCHEMA,
        "artifact_path": v3_leg["path"],
        "artifact_size_bytes": v3_leg["size_bytes"],
        "artifact_sha256": v3_leg["sha256"],
        "training_run_id": "model2-v3-corrective-s1",
        "dataset_version": "train_v3",
        "dataset_sha256": v3_meta.get("training_dataset_sha256"),
        "training_config": v3_meta.get("training_config"),
        "source_commit": head,
        "runtime_requirements": {"engine": "DynamicConstructionPlanner", "active_runtime": "FAIL_CLOSED_69_VS_86_DIM"},
        "schema_compatibility": v3_leg_art.get("feature_schema") or "legacy-69-dim",
        "operator_contract": v3_leg_art.get("operator_contract"),
        "evaluation_status": "RETAINED_HISTORICAL_69DIM_FAIL_CLOSED",
        "lifecycle_state": "PRESERVED_LEGACY_FAIL_CLOSED",
        "created_at": now,
    })

    for stem, rec in sorted(inv["model2"]["models_v1_to_v4"].items()):
        m = meta_by_ver.get(stem, {})
        try:
            art = json.loads(Path(rec["path"]).read_text(encoding="utf-8"))
        except Exception:
            art = {}
        entries.append({
            "model_id": "axo-construction-policy",
            "model_role": "dynamic_construction_action_ranking_policy",
            "model_version": f"{stem}-research-store",
            "architecture": art.get("architecture") or m.get("architecture"),
            "base_model": None,
            "parent_version": m.get("parent_model"),
            "artifact_type": "research_policy_weights",
            "artifact_format": art.get("schema_version") or POLICY_ARTIFACT_SCHEMA,
            "artifact_path": rec["path"],
            "artifact_size_bytes": rec["size_bytes"],
            "artifact_sha256": rec["sha256"],
            "training_run_id": f"model2-{stem}",
            "dataset_version": None,
            "dataset_sha256": m.get("training_dataset_sha256"),
            "training_config": m.get("training_config"),
            "source_commit": head,
            "runtime_requirements": {"engine": "DynamicConstructionPlanner", "default": "off"},
            "schema_compatibility": art.get("feature_schema") or POLICY_FEATURE_SCHEMA,
            "operator_contract": art.get("operator_contract") or operator_contract_hash(),
            "evaluation_status": m2_v3_reg.get("promotion_status", {}).get(stem, "RESEARCH_PRESERVED"),
            "lifecycle_state": "PRESERVED_RESEARCH_ARCHIVE",
            "created_at": now,
        })

    return {
        "schema": "axo-unified-model-manifest/1",
        "generated_at_utc": now,
        "storage_architecture": "file_storage_weights + sidecar_manifests + env_selection (no_db_migration)",
        "active_model_authority": {
            "model1": f"env LOCAL_SLM_MODEL or {m1_dir / 'active_model.json'} (strictly non-auto-activating)",
            "model2": "env AXO_MODEL2_ADVISOR_MODE (default='off'; opt-in='trained_policy' with pinned AXO_MODEL2_POLICY_PATH + AXO_MODEL2_POLICY_SHA256)",
        },
        "models": entries,
    }


def verify_backup_restore(*, cache_dir: str | Path | None = None) -> dict[str, Any]:
    """Non-destructive export -> restore -> SHA-256 -> loader -> inference -> rollback verification in temp dir."""
    cache = resolve_local_slm_cache_dir(cache_dir)
    v9_src = cache / "models" / V9_LOCAL_SLM_MODEL_KEY / LOCAL_SLM_MODELS[V9_LOCAL_SLM_MODEL_KEY].filename
    v7_src = cache / "models" / FINETUNED_LOCAL_SLM_MODEL_KEY / LOCAL_SLM_MODELS[FINETUNED_LOCAL_SLM_MODEL_KEY].filename
    v5_src = MODEL2_SHIPPED_POLICY
    v3_src = MODEL2_LEGACY_V3_S1_POLICY

    expected = {
        "model1_v9": sha256_file(v9_src),
        "model1_v7": sha256_file(v7_src),
        "model2_v5": sha256_file(v5_src),
        "model2_v3_s1": sha256_file(v3_src),
    }

    with tempfile.TemporaryDirectory(prefix="axo_model_backup_test_") as tmp_str:
        tmp = Path(tmp_str)
        backup_dir = tmp / "backup"
        restore_dir = tmp / "restored"
        m1_backup = backup_dir / "models" / "model1"
        m2_backup_v5 = backup_dir / "models" / "model2" / "v5"
        m2_backup_v3 = backup_dir / "models" / "model2" / "v3_s1"
        m1_backup.mkdir(parents=True, exist_ok=True)
        m2_backup_v5.mkdir(parents=True, exist_ok=True)
        m2_backup_v3.mkdir(parents=True, exist_ok=True)

        # 1-4. Copy into backup bundle with manifests
        (m1_backup / "v9").mkdir()
        (m1_backup / "v7").mkdir()
        shutil.copy2(v9_src, m1_backup / "v9" / v9_src.name)
        shutil.copy2(v7_src, m1_backup / "v7" / v7_src.name)
        shutil.copy2(v5_src, m2_backup_v5 / v5_src.name)
        shutil.copy2(v3_src, m2_backup_v3 / v3_src.name)

        bundle_manifest = {
            "schema": "axo-backup-bundle/2",
            "artifacts": {
                "model1_v9": {"relpath": f"models/model1/v9/{v9_src.name}", "sha256": expected["model1_v9"]},
                "model1_v7": {"relpath": f"models/model1/v7/{v7_src.name}", "sha256": expected["model1_v7"]},
                "model2_v5": {"relpath": f"models/model2/v5/{v5_src.name}", "sha256": expected["model2_v5"]},
                "model2_v3_s1": {"relpath": f"models/model2/v3_s1/{v3_src.name}", "sha256": expected["model2_v3_s1"]},
            },
        }
        (backup_dir / "backup_manifest.json").write_text(json.dumps(bundle_manifest, indent=2), encoding="utf-8")

        # 5-6. Restore into isolated clean directory & verify SHA-256
        restored_cache = restore_dir / "axo-slm"
        (restored_cache / "models" / V9_LOCAL_SLM_MODEL_KEY).mkdir(parents=True)
        (restored_cache / "models" / FINETUNED_LOCAL_SLM_MODEL_KEY).mkdir(parents=True)
        # Reuse existing runtime dir on Windows read-only if needed for loader smoke
        win_rt_src = cache / "runtime"
        if win_rt_src.exists():
            shutil.copytree(win_rt_src, restored_cache / "runtime")
        shutil.copy2(m1_backup / "v9" / v9_src.name, restored_cache / "models" / V9_LOCAL_SLM_MODEL_KEY / v9_src.name)
        shutil.copy2(m1_backup / "v7" / v7_src.name, restored_cache / "models" / FINETUNED_LOCAL_SLM_MODEL_KEY / v7_src.name)
        restored_m2_v5_path = restore_dir / "policy" / v5_src.name
        restored_m2_v3_path = restore_dir / "policy" / v3_src.name
        restored_m2_v5_path.parent.mkdir(parents=True)
        shutil.copy2(m2_backup_v5 / v5_src.name, restored_m2_v5_path)
        shutil.copy2(m2_backup_v3 / v3_src.name, restored_m2_v3_path)

        restored_hashes = {
            "model1_v9": sha256_file(restored_cache / "models" / V9_LOCAL_SLM_MODEL_KEY / v9_src.name),
            "model1_v7": sha256_file(restored_cache / "models" / FINETUNED_LOCAL_SLM_MODEL_KEY / v7_src.name),
            "model2_v5": sha256_file(restored_m2_v5_path),
            "model2_v3_s1": sha256_file(restored_m2_v3_path),
        }
        assert restored_hashes == expected

        # 7. Loader & inference check for V5 (86-dim) + fail-closed check for legacy V3_S1 (69-dim)
        pol = load_policy_artifact(restored_m2_v5_path, expected_sha256=expected["model2_v5"])
        zeros = [[0.0] * 86, [1.0] + [0.0] * 85]
        scores = pol.score(zeros)
        assert len(scores) == 2 and all(isinstance(s, float) for s in scores)

        v3_fail_closed_error: str | None = None
        try:
            load_policy_artifact(restored_m2_v3_path, expected_sha256=expected["model2_v3_s1"])
        except PolicyLoadError as err:
            v3_fail_closed_error = str(err)
        assert v3_fail_closed_error is not None and "INCOMPATIBLE_FEATURE_SCHEMA" in v3_fail_closed_error, (
            f"Expected INCOMPATIBLE_FEATURE_SCHEMA for legacy v3_s1, got {v3_fail_closed_error!r}"
        )

        # Model 1 CLI verify + smoke inference from restored cache dir + rollback check
        prov_script = BACKEND_DIR / "scripts" / "provision_local_slm.py"
        smoke = subprocess.run(
            [sys.executable, str(prov_script), "--cache-dir", str(restored_cache), "--model", "v9", "--no-download", "--smoke-test", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90,
        )
        assert smoke.returncode == 0, smoke.stdout + smoke.stderr
        smoke_json = json.loads(smoke.stdout)
        rb = subprocess.run(
            [sys.executable, str(prov_script), "--cache-dir", str(restored_cache), "--rollback", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        assert rb.returncode == 0, rb.stdout + rb.stderr
        rb_json = json.loads(rb.stdout)
        act = subprocess.run(
            [sys.executable, str(prov_script), "--cache-dir", str(restored_cache), "--activate", "v9", "--json"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
        )
        assert act.returncode == 0, act.stdout + act.stderr
        act_json = json.loads(act.stdout)

    return {
        "schema": "axo-model-backup-restore-report/1",
        "tested_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "external_backup_status": "EXTERNAL_BACKUP_NOT_CONFIGURED",
        "local_backup_restore_drill": "PASS",
        "originals_modified": False,
        "temp_dir_cleaned": True,
        "restored_sha256_verified": restored_hashes,
        "model1_restored_smoke": {
            "ok": smoke_json.get("ok"),
            "results": smoke_json.get("results"),
        },
        "model1_rollback_drill": {
            "rolled_back_to": rb_json.get("active_model_key"),
            "reactivated": act_json.get("active_model_key"),
        },
        "model2_restored_loader_and_score": {
            "model_id": pol.model_id,
            "file_sha256": pol.file_sha256,
            "feature_dim": len(zeros[0]),
            "sample_scores": [round(s, 6) for s in scores],
        },
        "model2_legacy_v3_s1_fail_closed": {
            "status": "FAILED_CLOSED_AS_EXPECTED",
            "error": v3_fail_closed_error,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", default=None)
    parser.add_argument("--out-dir", required=True, help="Directory for output inventory/manifest/backup reports")
    parser.add_argument("--verify-backup-restore", action="store_true")
    args = parser.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    inv = collect_inventory(cache_dir=args.cache_dir, verify_hashes=True)
    (out_dir / "MODEL_ARTIFACT_INVENTORY.json").write_text(
        json.dumps(inv, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    manifest = build_unified_manifest(inv)
    (out_dir / "UNIFIED_MODEL_ARTIFACT_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    if args.verify_backup_restore:
        rep = verify_backup_restore(cache_dir=args.cache_dir)
        (out_dir / "MODEL_BACKUP_RESTORE_REPORT.json").write_text(
            json.dumps(rep, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    print("OK", out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
