# -*- coding: utf-8 -*-
"""Tests for Offline Verified Corrective Learning Lifecycle (Phase H)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.simulation.construction import policy as P  # noqa: E402
import verified_corrective_lifecycle as VCL  # noqa: E402


def _dummy_m1_record(**overrides):
    base = dict(
        model_version="Qwen3-0.6B-AxoV9-Q4_K_M",
        input_provenance={
            "case_id": "corr_m1_01",
            "source_kind": "synthetic_prospective",
            "structural_fingerprint": "fp_m1_train_01",
            "problem_sha256": hashlib.sha256(b"m1_01").hexdigest(),
        },
        predicted_structured_output={"goals": []},
        verified_corrected_output={"goals": [{"kind": "distance", "target": "d(A,(SBC))"}]},
        failure_category="GOAL_IDENTIFICATION_FAILURE",
        verification_status="SOURCE_GATE_AND_KERNEL_VERIFIED",
        privacy_classification="SYNTHETIC_NO_PII",
    )
    base.update(overrides)
    return VCL.build_model1_experience(**base)


def _dummy_m2_record(**overrides):
    vec0 = [0.0] * P.FEATURE_DIM
    vec0[0] = 1.0
    vec1 = [0.0] * P.FEATURE_DIM
    vec1[1] = -0.5
    base = {
        "current_geometry_state": {
            "state_sig": "state_001",
            "structural_fingerprint": "fp_m2_train_01",
            "problem_sha256": hashlib.sha256(b"m2_01").hexdigest(),
        },
        "goal": {"goal_kind": "distance_point_plane", "operands": ["A", "SBC"]},
        "candidate_actions": [
            {"action_id": "op_drop_perp", "op": "drop_perpendicular_to_plane"},
            {"action_id": "op_aux_mid", "op": "add_midpoint"},
        ],
        "feature_vectors": [vec0, vec1],
        "policy_scores": [-0.3, 0.9],
        "selected_action": "op_aux_mid",
        "state_transition": {"before": "state_001", "after": "state_002"},
        "verification_result": {"l0_l4_passed": True, "kernel_verified": True, "failure_code": None},
        "search_outcome": "GOAL_VERIFIED",
        "verified_alternative_trajectories": [{"actions": ["op_drop_perp"], "cost": 1.0}],
        "plan_cost": 3.0,
        "failure_attribution": "POLICY_MISRANKING",
        "policy_artifact_identity": {
            "policy_id": "axo-construction-policy",
            "model_version": "v5_corr1_mlp16_s3",
            "schema_version": P.POLICY_ARTIFACT_SCHEMA,
            "sha256": "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb",
            "operator_contract_hash": P.operator_contract_hash(),
        },
    }
    base.update(overrides)
    return base


def test_model1_schema_categories_and_pii_eligibility_gates():
    assert len(VCL.MODEL1_REQUIRED_FIELDS) == 8
    assert len(VCL.MODEL1_FAILURE_CATEGORIES) == 7

    for cat in VCL.MODEL1_FAILURE_CATEGORIES:
        rec = _dummy_m1_record(failure_category=cat)
        VCL.validate_model1_experience(rec)
        assert set(rec.keys()) == set(VCL.MODEL1_REQUIRED_FIELDS)
        assert rec["dataset_eligibility"] is True

    # Unverified record cannot become eligible
    unverified = _dummy_m1_record(
        verification_status="UNVERIFIED_CANDIDATE",
        dataset_eligibility=True,
    )
    assert unverified["dataset_eligibility"] is False
    VCL.validate_model1_experience(unverified)

    # Attempting to force eligibility on unverified record fails validation
    bad_claim = dict(unverified)
    bad_claim["dataset_eligibility"] = True
    with pytest.raises(VCL.CorrectiveLifecycleError):
        VCL.validate_model1_experience(bad_claim)

    # PII contamination forces rejection
    pii_rec = _dummy_m1_record(
        input_provenance={
            "case_id": "pii_01",
            "source_kind": "user_report",
            "problem_text": "Lien he student.real@school.edu.vn de giai bai",
        },
        dataset_eligibility=True,
    )
    assert pii_rec["privacy_classification"] == "REJECTED_CONTAINS_PII"
    assert pii_rec["dataset_eligibility"] is False


def test_model2_schema_13_fields_and_7_attributions():
    assert len(VCL.MODEL2_REQUIRED_FIELDS) == 13
    assert len(VCL.MODEL2_FAILURE_ATTRIBUTIONS) == 7

    # Crucial domain rule: unexplored candidates NEVER map to INVALID_ACTION
    assert VCL.classify_model2_action_outcome(explored=False, l0_l4_passed=None) == "INSUFFICIENT_EVIDENCE"
    assert (
        VCL.classify_model2_action_outcome(explored=True, l0_l4_passed=True, reaches_verified_goal=False)
        == "VALID_BUT_UNHELPFUL"
    )
    assert (
        VCL.classify_model2_action_outcome(
            explored=True, l0_l4_passed=True, reaches_verified_goal=True, candidate_cost=4.0, best_verified_cost=1.0
        )
        == "VALID_BUT_HIGHER_COST"
    )
    assert VCL.classify_model2_action_outcome(explored=True, operator_missing=True) == "MISSING_OPERATOR"
    assert VCL.classify_model2_action_outcome(explored=True, l0_l4_passed=False) == "INVALID_ACTION"
    assert (
        VCL.classify_model2_action_outcome(explored=True, l0_l4_passed=None, budget_exhausted=True)
        == "SEARCH_BUDGET_EXHAUSTION"
    )
    assert (
        VCL.classify_model2_action_outcome(
            explored=True, l0_l4_passed=True, policy_ranked_above_better_verified=True
        )
        == "POLICY_MISRANKING"
    )

    rec = _dummy_m2_record()
    VCL.validate_model2_experience(rec)
    assert set(rec.keys()) == set(VCL.MODEL2_REQUIRED_FIELDS)

    # Wrong feature dim or non-finite feature rejected
    bad_dim = _dummy_m2_record(feature_vectors=[[0.0] * 69, [0.0] * 69])
    with pytest.raises(VCL.CorrectiveLifecycleError):
        VCL.validate_model2_experience(bad_dim)


def test_packaging_dedup_leakage_and_isolated_retraining_smoke(tmp_path: Path):
    r1 = _dummy_m1_record()
    r1_dup = _dummy_m1_record()
    r_leak = _dummy_m1_record(
        input_provenance={
            "case_id": "holdout_leak",
            "source_kind": "holdout",
            "structural_fingerprint": "HOLDOUT_FP_999",
            "problem_sha256": hashlib.sha256(b"holdout").hexdigest(),
        }
    )
    r_pii = _dummy_m1_record(
        input_provenance={"case_id": "pii_drop", "source_kind": "s", "contact": "0912345678"}
    )

    manifest = VCL.package_corrective_dataset(
        dataset_name="m1_corrective_test",
        model_role="model1",
        records=[r1, r1_dup, r_leak, r_pii],
        out_dir=tmp_path / "pkg",
        forbidden_fingerprints={"HOLDOUT_FP_999"},
    )
    assert manifest["accepted_records"] == 1
    assert manifest["rejected_counts"]["DUPLICATE_RECORD"] == 1
    assert manifest["rejected_counts"]["HOLDOUT_LEAKAGE_DETECTED"] == 1
    assert manifest["rejected_counts"]["INELIGIBLE_OR_UNVERIFIED_OR_PII"] == 1
    assert Path(manifest["dataset_path"]).is_file()

    # Isolated offline retraining + incompatible schema fail-closed + rollback without touching V5 or AxoV9
    smoke = VCL.run_isolated_model2_retraining_smoke(work_dir=tmp_path / "smoke")
    assert smoke["shipped_v5_unmutated"] is True
    assert smoke["shipped_axov9_unmutated"] is True
    assert smoke["candidate_prefers_verified_first"] is True
    assert "INCOMPATIBLE_FEATURE_SCHEMA" in smoke["incompatible_schema_fail_closed_codes"]
    assert smoke["rollback_v5_ok"] is True
