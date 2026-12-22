# -*- coding: utf-8 -*-
"""Tests for unified Model 1 + Model 2 artifact manifest schema and policy validation."""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

import pytest
from scripts import manage_model_artifacts as MMA  # noqa: E402
from app.simulation.construction.policy import PolicyLoadError, load_policy_artifact, operator_contract_hash  # noqa: E402

REQUIRED_22_FIELDS = {
    "model_id", "model_role", "model_version", "architecture", "base_model", "parent_version",
    "artifact_type", "artifact_format", "artifact_path", "artifact_size_bytes", "artifact_sha256",
    "training_run_id", "dataset_version", "dataset_sha256", "training_config", "source_commit",
    "runtime_requirements", "schema_compatibility", "operator_contract", "evaluation_status",
    "lifecycle_state", "created_at",
}


def test_shipped_model2_v3_s1_checksum_and_contract_match() -> None:
    expected_v5 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
    pol = load_policy_artifact(MMA.MODEL2_SHIPPED_POLICY, expected_sha256=expected_v5)
    assert pol.file_sha256 == expected_v5
    assert pol.artifact["operator_contract"] == operator_contract_hash()

    expected_v3 = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"
    assert MMA.sha256_file(MMA.MODEL2_LEGACY_V3_S1_POLICY) == expected_v3
    with pytest.raises(PolicyLoadError, match="INCOMPATIBLE_FEATURE_SCHEMA"):
        load_policy_artifact(MMA.MODEL2_LEGACY_V3_S1_POLICY, expected_sha256=expected_v3)


def test_unified_manifest_contains_all_22_fields() -> None:
    inv = MMA.collect_inventory(verify_hashes=False)
    man = MMA.build_unified_manifest(inv)
    assert man["schema"] == "axo-unified-model-manifest/1"
    assert man["models"]
    for entry in man["models"]:
        assert REQUIRED_22_FIELDS <= set(entry.keys())


def test_inventory_reads_training_material_from_the_storage_root(monkeypatch, tmp_path: Path) -> None:
    """Serving files live in `models/model1`, training files in `training/`; what is absent is reported MISSING."""
    monkeypatch.setenv("AXO_STORAGE_ROOT", str(tmp_path))
    monkeypatch.delenv("LOCAL_SLM_CACHE_DIR", raising=False)
    training, hf_dir = tmp_path / "training", tmp_path / "training" / "model1" / "base_hf" / "Qwen3-0.6B"
    inv_missing = MMA.collect_inventory(verify_hashes=False)
    assert inv_missing["model1"]["training_artifacts"]["base_hf_local_dir"] == {"path": str(hf_dir), "status": "MISSING"}
    assert inv_missing["model1"]["training_artifacts"]["v9_trainer_state"]["status"] == "MISSING"

    hf_dir.mkdir(parents=True)
    (hf_dir / "config.json").write_text('{"model_type": "qwen3"}\n', encoding="utf-8")
    (training / "model1" / "datasets_v9").mkdir()
    (training / "model1" / "datasets_v9" / "train_v9.jsonl").write_text("{}\n", encoding="utf-8")
    (training / "model2" / "models").mkdir(parents=True)
    (training / "model2" / "models" / "v1.json").write_text('{"model_version": "v1"}', encoding="utf-8")
    inv_present = MMA.collect_inventory(verify_hashes=False)
    assert inv_present["model1"]["cache_dir"] == str(tmp_path / "models" / "model1")
    assert inv_present["model1"]["training_artifacts"]["base_hf_local_dir"] == {"path": str(hf_dir), "status": "PRESENT"}
    assert inv_present["model1"]["training_artifacts"]["v9_train_jsonl"]["status"] == "PRESENT"
    assert inv_present["model1"]["training_artifacts"]["v9_trainer_state"]["status"] == "MISSING"
    assert set(inv_present["model2"]["models_v1_to_v4"]) == {"v1"}
