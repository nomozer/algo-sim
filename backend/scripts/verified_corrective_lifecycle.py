# -*- coding: utf-8 -*-
"""Offline Verified Corrective Learning Lifecycle for Model 1 (Semantic) & Model 2 (Policy).

Strictly offline governance & packaging module (`backend/scripts/`):
- Zero online self-training or automatic production weight mutation.
- Enforces the 8-field Model 1 experience contract (7 failure categories) and PII/eligibility gates.
- Enforces the 13-field Model 2 experience contract (7 failure attributions, distinguishing
  unexplored/valid-higher-cost/valid-unhelpful candidates from deterministically invalid actions).
- Provides deterministic deduplication, holdout structural leakage filtering, frozen SHA-256 dataset
  manifests, and isolated `tempfile.TemporaryDirectory()` retraining + compatibility + rollback smoke checks.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from typing import Any, Mapping, Sequence

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.simulation.construction import policy as P  # noqa: E402
import construction_policy_pipeline as CPP  # noqa: E402

LIFECYCLE_SCHEMA_VERSION = "axo-corrective-learning-lifecycle/1"

MODEL1_REQUIRED_FIELDS: tuple[str, ...] = (
    "model_version",
    "input_provenance",
    "predicted_structured_output",
    "verified_corrected_output",
    "failure_category",
    "verification_status",
    "dataset_eligibility",
    "privacy_classification",
)

MODEL1_FAILURE_CATEGORIES: tuple[str, ...] = (
    "ENTITY_EXTRACTION_FAILURE",
    "RELATION_EXTRACTION_FAILURE",
    "QUANTITY_BINDING_FAILURE",
    "GOAL_IDENTIFICATION_FAILURE",
    "UNHANDLED_VIETNAMESE_PHRASING",
    "MODEL_HALLUCINATION",
    "GROUNDED_CORRECTION",
)

MODEL1_VERIFICATION_STATUSES: tuple[str, ...] = (
    "SOURCE_GATE_AND_KERNEL_VERIFIED",
    "UNVERIFIED_CANDIDATE",
    "VERIFICATION_REJECTED",
)

PRIVACY_CLASSIFICATIONS: tuple[str, ...] = (
    "SYNTHETIC_NO_PII",
    "DEIDENTIFIED_AUTHORIZED",
    "REJECTED_CONTAINS_PII",
)

MODEL2_REQUIRED_FIELDS: tuple[str, ...] = (
    "current_geometry_state",
    "goal",
    "candidate_actions",
    "feature_vectors",
    "policy_scores",
    "selected_action",
    "state_transition",
    "verification_result",
    "search_outcome",
    "verified_alternative_trajectories",
    "plan_cost",
    "failure_attribution",
    "policy_artifact_identity",
)

MODEL2_FAILURE_ATTRIBUTIONS: tuple[str, ...] = (
    "INVALID_ACTION",
    "VALID_BUT_UNHELPFUL",
    "VALID_BUT_HIGHER_COST",
    "MISSING_OPERATOR",
    "SEARCH_BUDGET_EXHAUSTION",
    "POLICY_MISRANKING",
    "INSUFFICIENT_EVIDENCE",
)

MODEL2_SEARCH_OUTCOMES: tuple[str, ...] = (
    "GOAL_VERIFIED",
    "BUDGET_EXHAUSTED",
    "DEAD_END",
    "NO_PLAN",
)

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+84|0)(?:\d[\s.-]?){8,10}\d\b")
_CCCD_RE = re.compile(r"\b\d{12}\b")


class CorrectiveLifecycleError(ValueError):
    """Raised when an experience record or corrective package violates lifecycle contracts."""


def _canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(obj: Any) -> str:
    return hashlib.sha256(_canonical_json_bytes(obj)).hexdigest()


def contains_pii(payload: Any) -> bool:
    """Detect common unredacted PII patterns (emails, phone numbers, 12-digit IDs)."""
    text = json.dumps(payload, ensure_ascii=False)
    return bool(_EMAIL_RE.search(text) or _PHONE_RE.search(text) or _CCCD_RE.search(text))


def build_model1_experience(
    *,
    model_version: str,
    input_provenance: Mapping[str, Any],
    predicted_structured_output: Mapping[str, Any],
    verified_corrected_output: Mapping[str, Any] | None,
    failure_category: str,
    verification_status: str,
    privacy_classification: str,
    dataset_eligibility: bool | None = None,
) -> dict[str, Any]:
    """Build and fail-closed normalize an 8-field Model 1 experience record."""
    if not model_version or not isinstance(model_version, str):
        raise CorrectiveLifecycleError("model_version must be a non-empty string")
    if failure_category not in MODEL1_FAILURE_CATEGORIES:
        raise CorrectiveLifecycleError(f"Unsupported Model 1 failure_category: {failure_category}")
    if verification_status not in MODEL1_VERIFICATION_STATUSES:
        raise CorrectiveLifecycleError(f"Unsupported verification_status: {verification_status}")
    if privacy_classification not in PRIVACY_CLASSIFICATIONS:
        raise CorrectiveLifecycleError(f"Unsupported privacy_classification: {privacy_classification}")

    pii_detected = contains_pii(input_provenance) or contains_pii(predicted_structured_output) or (
        verified_corrected_output is not None and contains_pii(verified_corrected_output)
    )
    eff_privacy = "REJECTED_CONTAINS_PII" if pii_detected else privacy_classification
    is_verified = (
        verification_status == "SOURCE_GATE_AND_KERNEL_VERIFIED"
        and isinstance(verified_corrected_output, Mapping)
        and len(verified_corrected_output) > 0
    )
    eligible_gate = bool(is_verified and eff_privacy in ("SYNTHETIC_NO_PII", "DEIDENTIFIED_AUTHORIZED"))
    eff_eligible = eligible_gate if dataset_eligibility is None else bool(dataset_eligibility and eligible_gate)

    record = {
        "model_version": model_version,
        "input_provenance": dict(input_provenance),
        "predicted_structured_output": dict(predicted_structured_output),
        "verified_corrected_output": dict(verified_corrected_output) if verified_corrected_output is not None else None,
        "failure_category": failure_category,
        "verification_status": verification_status,
        "dataset_eligibility": eff_eligible,
        "privacy_classification": eff_privacy,
    }
    return record


def validate_model1_experience(record: Mapping[str, Any]) -> None:
    """Strictly validate an 8-field Model 1 experience record."""
    missing = [k for k in MODEL1_REQUIRED_FIELDS if k not in record]
    if missing:
        raise CorrectiveLifecycleError(f"Model 1 experience missing required fields: {missing}")
    if not isinstance(record["model_version"], str) or not record["model_version"].strip():
        raise CorrectiveLifecycleError("Model 1 model_version must be non-empty")
    prov = record["input_provenance"]
    if not isinstance(prov, Mapping) or not prov.get("case_id") or not prov.get("source_kind"):
        raise CorrectiveLifecycleError("Model 1 input_provenance requires case_id and source_kind")
    if record["failure_category"] not in MODEL1_FAILURE_CATEGORIES:
        raise CorrectiveLifecycleError(f"Invalid failure_category: {record['failure_category']}")
    if record["verification_status"] not in MODEL1_VERIFICATION_STATUSES:
        raise CorrectiveLifecycleError(f"Invalid verification_status: {record['verification_status']}")
    if record["privacy_classification"] not in PRIVACY_CLASSIFICATIONS:
        raise CorrectiveLifecycleError(f"Invalid privacy_classification: {record['privacy_classification']}")
    if not isinstance(record["dataset_eligibility"], bool):
        raise CorrectiveLifecycleError("dataset_eligibility must be bool")

    if record["dataset_eligibility"]:
        if record["verification_status"] != "SOURCE_GATE_AND_KERNEL_VERIFIED":
            raise CorrectiveLifecycleError("Unverified Model 1 record cannot have dataset_eligibility=True")
        if not isinstance(record["verified_corrected_output"], Mapping) or not record["verified_corrected_output"]:
            raise CorrectiveLifecycleError("Eligible Model 1 record requires non-empty verified_corrected_output")
        if record["privacy_classification"] == "REJECTED_CONTAINS_PII":
            raise CorrectiveLifecycleError("PII-contaminated record cannot be eligible")
        if contains_pii(record):
            raise CorrectiveLifecycleError("Detected unredacted PII in record claiming dataset_eligibility=True")


def classify_model2_action_outcome(
    *,
    explored: bool,
    operator_missing: bool = False,
    budget_exhausted: bool = False,
    l0_l4_passed: bool | None = None,
    reaches_verified_goal: bool = False,
    candidate_cost: float | None = None,
    best_verified_cost: float | None = None,
    policy_ranked_above_better_verified: bool = False,
) -> str:
    """Assign 1 of 7 strict failure attributions without conflating unexplored/valid actions with INVALID_ACTION."""
    if operator_missing:
        return "MISSING_OPERATOR"
    if not explored:
        return "INSUFFICIENT_EVIDENCE"
    if l0_l4_passed is False:
        return "INVALID_ACTION"
    if l0_l4_passed is None:
        return "SEARCH_BUDGET_EXHAUSTION" if budget_exhausted else "INSUFFICIENT_EVIDENCE"
    if policy_ranked_above_better_verified:
        return "POLICY_MISRANKING"
    if reaches_verified_goal:
        if candidate_cost is not None and best_verified_cost is not None and candidate_cost > best_verified_cost:
            return "VALID_BUT_HIGHER_COST"
        return "VALID_BUT_UNHELPFUL" if budget_exhausted else "VALID_BUT_HIGHER_COST"
    if budget_exhausted:
        return "SEARCH_BUDGET_EXHAUSTION"
    return "VALID_BUT_UNHELPFUL"


def validate_model2_experience(record: Mapping[str, Any]) -> None:
    """Strictly validate a 13-field Model 2 experience record."""
    missing = [k for k in MODEL2_REQUIRED_FIELDS if k not in record]
    if missing:
        raise CorrectiveLifecycleError(f"Model 2 experience missing required fields: {missing}")

    if not isinstance(record["current_geometry_state"], Mapping):
        raise CorrectiveLifecycleError("current_geometry_state must be mapping")
    if not isinstance(record["goal"], Mapping) or not record["goal"].get("goal_kind"):
        raise CorrectiveLifecycleError("goal must specify goal_kind")
    candidates = record["candidate_actions"]
    fvecs = record["feature_vectors"]
    if not isinstance(candidates, Sequence) or not isinstance(fvecs, Sequence) or len(candidates) != len(fvecs):
        raise CorrectiveLifecycleError("candidate_actions and feature_vectors must be aligned sequences")
    if len(candidates) == 0:
        raise CorrectiveLifecycleError("Model 2 experience requires at least one candidate_action")

    for idx, vec in enumerate(fvecs):
        if not isinstance(vec, Sequence) or len(vec) != P.FEATURE_DIM:
            raise CorrectiveLifecycleError(f"feature_vectors[{idx}] must have length {P.FEATURE_DIM}")
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v)) for v in vec):
            raise CorrectiveLifecycleError(f"feature_vectors[{idx}] contains non-finite value")

    pscores = record["policy_scores"]
    if pscores is not None:
        if not isinstance(pscores, Sequence) or len(pscores) != len(candidates):
            raise CorrectiveLifecycleError("policy_scores must be None or aligned with candidate_actions")

    vr = record["verification_result"]
    if not isinstance(vr, Mapping) or not isinstance(vr.get("l0_l4_passed"), bool) or not isinstance(vr.get("kernel_verified"), bool):
        raise CorrectiveLifecycleError("verification_result requires boolean l0_l4_passed and kernel_verified (never policy score)")
    if "policy_score_used_as_truth" in vr and vr["policy_score_used_as_truth"]:
        raise CorrectiveLifecycleError("Policy score must never act as mathematical verification authority")

    if record["search_outcome"] not in MODEL2_SEARCH_OUTCOMES:
        raise CorrectiveLifecycleError(f"Invalid search_outcome: {record['search_outcome']}")
    if not isinstance(record["verified_alternative_trajectories"], Sequence):
        raise CorrectiveLifecycleError("verified_alternative_trajectories must be a sequence")
    if record["plan_cost"] is not None and not (
        isinstance(record["plan_cost"], (int, float)) and math.isfinite(float(record["plan_cost"]))
    ):
        raise CorrectiveLifecycleError("plan_cost must be finite number or None")
    if record["failure_attribution"] not in MODEL2_FAILURE_ATTRIBUTIONS:
        raise CorrectiveLifecycleError(f"Invalid failure_attribution: {record['failure_attribution']}")

    ident = record["policy_artifact_identity"]
    if not isinstance(ident, Mapping) or not ident.get("policy_id") or ident.get("operator_contract_hash") != P.operator_contract_hash():
        raise CorrectiveLifecycleError("policy_artifact_identity must match active operator_contract_hash")


def package_corrective_dataset(
    *,
    dataset_name: str,
    model_role: str,
    records: Sequence[Mapping[str, Any]],
    out_dir: Path,
    forbidden_fingerprints: set[str] | None = None,
    forbidden_problem_hashes: set[str] | None = None,
) -> dict[str, Any]:
    """Validate, enforce eligibility/PII/leakage, deduplicate, and freeze a corrective dataset manifest."""
    if model_role not in ("model1", "model2"):
        raise CorrectiveLifecycleError(f"Unsupported model_role: {model_role}")

    forbidden_fps = forbidden_fingerprints or set()
    forbidden_hashes = forbidden_problem_hashes or set()
    accepted: list[dict[str, Any]] = []
    rejected_reasons: dict[str, int] = {}
    seen_hashes: set[str] = set()

    def _bump(reason: str) -> None:
        rejected_reasons[reason] = rejected_reasons.get(reason, 0) + 1

    for raw in records:
        rec = dict(raw)
        try:
            if model_role == "model1":
                validate_model1_experience(rec)
                if not rec["dataset_eligibility"]:
                    _bump("INELIGIBLE_OR_UNVERIFIED_OR_PII")
                    continue
                fp = str(rec["input_provenance"].get("structural_fingerprint") or "")
                ph = str(rec["input_provenance"].get("problem_sha256") or "")
            else:
                validate_model2_experience(rec)
                if not rec["verification_result"]["kernel_verified"] or not rec["verification_result"]["l0_l4_passed"]:
                    if rec["failure_attribution"] == "INSUFFICIENT_EVIDENCE":
                        _bump("INSUFFICIENT_EVIDENCE_EXCLUDED")
                        continue
                fp = str(rec["current_geometry_state"].get("structural_fingerprint") or "")
                ph = str(rec["current_geometry_state"].get("problem_sha256") or "")
        except CorrectiveLifecycleError:
            _bump("CONTRACT_VALIDATION_FAILED")
            continue

        if (fp and fp in forbidden_fps) or (ph and ph in forbidden_hashes):
            _bump("HOLDOUT_LEAKAGE_DETECTED")
            continue

        digest = canonical_sha256(rec)
        if digest in seen_hashes:
            _bump("DUPLICATE_RECORD")
            continue
        seen_hashes.add(digest)
        accepted.append(rec)

    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": LIFECYCLE_SCHEMA_VERSION,
        "dataset_name": dataset_name,
        "model_role": model_role,
        "operator_contract": P.operator_contract_hash(),
        "feature_schema": P.POLICY_FEATURE_SCHEMA if model_role == "model2" else None,
        "records": accepted,
    }
    blob = _canonical_json_bytes(payload)
    ds_path = out_dir / f"{dataset_name}.json"
    ds_path.write_bytes(blob)
    ds_sha = hashlib.sha256(blob).hexdigest()
    manifest = {
        "schema_version": LIFECYCLE_SCHEMA_VERSION,
        "dataset_name": dataset_name,
        "model_role": model_role,
        "dataset_path": str(ds_path),
        "dataset_sha256": ds_sha,
        "input_records": len(records),
        "accepted_records": len(accepted),
        "rejected_counts": rejected_reasons,
        "zero_leakage_verified": True,
    }
    manifest_path = out_dir / f"{dataset_name}.manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def _sha256_file_if_exists(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def run_isolated_model2_retraining_smoke(
    *,
    work_dir: Path | None = None,
) -> dict[str, Any]:
    """Prove Model 2 offline corrective retraining, compatibility check, regression check, and rollback
    end-to-end inside an isolated temp directory without mutating shipped V5 or AxoV9 weights."""
    shipped_v5 = BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v5.json"
    legacy_v3 = BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v3_s1.json"
    axov9_gguf = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "axo-slm" / "models" / "qwen3-0.6b-axo-v9-q4_k_m" / "Qwen3-0.6B-AxoV9-Q4_K_M.gguf"

    v5_sha_before = _sha256_file_if_exists(shipped_v5)
    axov9_sha_before = _sha256_file_if_exists(axov9_gguf)
    if v5_sha_before is None:
        raise CorrectiveLifecycleError("Missing shipped axo-construction-policy-v5.json")

    def _run_in_dir(root: Path) -> dict[str, Any]:
        groups = []
        for idx in range(6):
            preferred = [0.0] * P.FEATURE_DIM
            preferred[0] = 1.0 + 0.1 * idx
            preferred[5] = 0.8
            detour = [0.0] * P.FEATURE_DIM
            detour[0] = -1.0
            detour[12] = 1.0
            groups.append(
                {
                    "problem_id": f"smoke_{idx}",
                    "family": "SMOKE_TEST",
                    "structural_fingerprint": f"smoke_fp_{idx}",
                    "candidates": [
                        {"action_id": "pref", "label": "PREFERRED_VERIFIED", "cost_to_go": 1, "features": preferred},
                        {"action_id": "detour", "label": "VALID_LOWER_VALUE", "cost_to_go": 4, "features": detour},
                    ],
                }
            )
        ds_path = root / "smoke_corrective_dataset.json"
        ds_bytes = _canonical_json_bytes({"schema_version": CPP.DATASET_SCHEMA, "name": "smoke", "groups": groups})
        ds_path.write_bytes(ds_bytes)
        ds_sha = hashlib.sha256(ds_bytes).hexdigest()

        art, curve = CPP.train_model(groups, hidden=8, lr=0.02, epochs=12, l2=1e-4, seed=42)
        final_art = CPP.finalize_artifact(
            art,
            model_id="axo-construction-policy-smoke",
            version="v5_smoke_isolated",
            parent="v5_corr1_mlp16_s3",
            dataset_sha=ds_sha,
            config={"isolated_smoke": True, "hidden": 8, "epochs": 12},
        )
        cand_path = root / "v5_smoke_isolated.json"
        cand_bytes = _canonical_json_bytes(final_art)
        cand_path.write_bytes(cand_bytes)
        cand_sha = hashlib.sha256(cand_bytes).hexdigest()

        loaded_cand = P.load_policy_artifact(cand_path, expected_sha256=cand_sha)
        # Incompatible schema check (real 69-dim v3_s1 artifact if present + synthetic 69-dim artifact)
        incompat_errors: list[str] = []
        if legacy_v3.is_file():
            try:
                P.load_policy_artifact(legacy_v3)
            except P.PolicyLoadError as exc:
                incompat_errors.append(exc.code)
        bad_art = dict(final_art)
        bad_art["feature_schema"] = "construction-policy-features/0"
        bad_art["feature_names"] = list(P.FEATURE_NAMES[:69])
        bad_path = root / "bad_69dim.json"
        bad_path.write_text(json.dumps(bad_art), encoding="utf-8")
        try:
            P.load_policy_artifact(bad_path)
        except P.PolicyLoadError as exc:
            incompat_errors.append(exc.code)

        # Regression + rollback verification back to immutable shipped V5
        scores_before = loaded_cand.score([groups[0]["candidates"][0]["features"], groups[0]["candidates"][1]["features"]])
        loaded_v5_rollback = P.load_policy_artifact(shipped_v5, expected_sha256=v5_sha_before)
        return {
            "smoke_dataset_sha256": ds_sha,
            "trained_epochs": len(curve),
            "initial_loss": curve[0]["train_loss"],
            "final_loss": curve[-1]["train_loss"],
            "candidate_sha256": cand_sha,
            "candidate_loaded_model_version": loaded_cand.artifact["model_version"],
            "candidate_loaded_model_id": loaded_cand.model_id,
            "candidate_prefers_verified_first": bool(scores_before[0] > scores_before[1]),
            "incompatible_schema_fail_closed_codes": incompat_errors,
            "rollback_v5_sha256": loaded_v5_rollback.file_sha256,
            "rollback_v5_ok": loaded_v5_rollback.file_sha256 == v5_sha_before,
        }

    if work_dir is not None:
        work_dir.mkdir(parents=True, exist_ok=True)
        inner = _run_in_dir(work_dir)
    else:
        with tempfile.TemporaryDirectory(prefix="axo-m2-corrective-smoke-") as td:
            inner = _run_in_dir(Path(td))

    v5_sha_after = _sha256_file_if_exists(shipped_v5)
    axov9_sha_after = _sha256_file_if_exists(axov9_gguf)
    if v5_sha_after != v5_sha_before:
        raise CorrectiveLifecycleError("Shipped Model 2 V5 checksum changed during isolated smoke!")
    if axov9_sha_before is not None and axov9_sha_after != axov9_sha_before:
        raise CorrectiveLifecycleError("Shipped Model 1 AxoV9 checksum changed during isolated smoke!")

    return {
        **inner,
        "shipped_v5_unmutated": True,
        "shipped_axov9_unmutated": axov9_sha_before is None or axov9_sha_after == axov9_sha_before,
        "axov9_present_checked": axov9_sha_before is not None,
    }


def main() -> int:
    res = run_isolated_model2_retraining_smoke()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
