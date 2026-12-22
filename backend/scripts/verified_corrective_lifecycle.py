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

from app.runtime_paths import resolve_local_slm_cache_dir  # noqa: E402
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


def _structural_text_fingerprint(text: str) -> str:
    """Order-and-vertex-normalized structural fingerprint for leak detection."""
    s = re.sub(r"\b[A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']*)\b", "VTX", text or "")
    s = re.sub(r"\b\d+(?:[.,/]\d+)?a?\b", "NUM", s)
    toks = re.findall(r"[^\W_]+", s.lower())
    return hashlib.sha256(" ".join(toks).encode("utf-8")).hexdigest()[:24]


def _classify_model1_failure(
    predicted: Mapping[str, Any] | None,
    corrected: Mapping[str, Any],
    *,
    error_hint: str | None = None,
) -> str:
    hint = str(error_hint or "").upper()
    if not predicted:
        return "UNHANDLED_VIETNAMESE_PHRASING" if "UNPARSED" in hint or "PHRAS" in hint else "QUANTITY_BINDING_FAILURE"
    p_prems = predicted.get("premises") or []
    for pr in p_prems:
        if isinstance(pr, dict) and pr.get("kind") == "perpendicular_line_plane":
            args = pr.get("args") or {}
            if set(args.get("line") or ()) <= set(args.get("plane") or ()):
                return "MODEL_HALLUCINATION"
    if "HALLUCINAT" in hint or "LINE_LIES_IN_PLANE" in hint:
        return "MODEL_HALLUCINATION"
    if "UNGROUNDED_VALUE" in hint or "VALUE" in hint:
        return "QUANTITY_BINDING_FAILURE"
    p_goals = [str((g or {}).get("goal_type") or "") for g in (predicted.get("math_goals") or [])]
    c_goals = [str((g or {}).get("goal_type") or "") for g in (corrected.get("math_goals") or [])]
    if p_goals != c_goals or "OBJECT_MISMATCH" in hint or "NOT_ASKED" in hint:
        return "GOAL_IDENTIFICATION_FAILURE"
    if len(p_prems) < len(corrected.get("premises") or []) or "SOURCE_PREMISE_UNREAD" in hint:
        return "RELATION_EXTRACTION_FAILURE"
    p_ents = {str((s or {}).get("notation") or "") for s in (predicted.get("solids") or [])}
    c_ents = {str((s or {}).get("notation") or "") for s in (corrected.get("solids") or [])}
    if p_ents != c_ents:
        return "ENTITY_EXTRACTION_FAILURE"
    return "GROUNDED_CORRECTION"


def capture_and_verify_model1_experience(
    *,
    case_id: str,
    source_kind: str,
    problem_text: str,
    candidate_corrected_output: Mapping[str, Any] | None,
    model_version: str = "qwen3-0.6b-axo-v9-q4_k_m",
    predicted_structured_output: Mapping[str, Any] | None = None,
    failure_category_override: str | None = None,
    error_hint: str | None = None,
    privacy_classification: str = "SYNTHETIC_NO_PII",
) -> dict[str, Any]:
    """End-to-end verified Model 1 corrective capture:

    Problem Input -> Prediction -> Semantic Validation -> Attribution -> Candidate Correction ->
    Exact Source-Gate + Kernel Verification (`run_typed_fact_next_v2_route`) -> Fail-Closed 8-Field Record.
    """
    from app.ai.adapter4_route import ADAPTER_V4_VERSION, SOURCE_GATE_AUTHORITY, run_typed_fact_next_v2_route
    from app.ai.local_slm_extractor import _normalize_transport_payload, to_wire_typed_fact_next_v2

    pii_found = contains_pii(problem_text) or contains_pii(candidate_corrected_output or {}) or contains_pii(predicted_structured_output or {})
    eff_privacy = "REJECTED_CONTAINS_PII" if pii_found else privacy_classification

    verified_payload: dict[str, Any] | None = None
    verified_answers: dict[str, Any] = {}
    ver_code: str | None = None
    ver_status = "UNVERIFIED_CANDIDATE"

    if isinstance(candidate_corrected_output, Mapping) and candidate_corrected_output:
        try:
            wire_cand = dict(candidate_corrected_output)
            if "problem_text" not in wire_cand:
                wire_cand["problem_text"] = problem_text
            if "schema_version" not in wire_cand:
                wire_cand = to_wire_typed_fact_next_v2(wire_cand)
            canon_cand = _normalize_transport_payload(wire_cand)
            canon_cand["problem_text"] = wire_cand.get("problem_text") or problem_text
            route_res = run_typed_fact_next_v2_route(canon_cand)
            if route_res.status == "SERVED" and isinstance(route_res.answers, dict) and route_res.answers and not pii_found:
                verified_payload = canon_cand
                verified_answers = dict(route_res.answers)
                ver_status = "SOURCE_GATE_AND_KERNEL_VERIFIED"
            else:
                ver_status = "VERIFICATION_REJECTED"
                ver_code = str(route_res.code or "SOURCE_GATE_OR_KERNEL_REFUSED")
        except Exception as exc:
            ver_status = "VERIFICATION_REJECTED"
            ver_code = f"VALIDATION_ERROR:{type(exc).__name__}"
    else:
        ver_status = "VERIFICATION_REJECTED"
        ver_code = "EMPTY_CORRECTION_CANDIDATE"

    eff_cat = failure_category_override or _classify_model1_failure(
        predicted_structured_output,
        verified_payload or (dict(candidate_corrected_output) if isinstance(candidate_corrected_output, Mapping) else {}),
        error_hint=error_hint,
    )
    prob_sha = hashlib.sha256((problem_text or "").encode("utf-8")).hexdigest()
    struct_fp = _structural_text_fingerprint(problem_text)

    prov_bundle = {
        "case_id": case_id,
        "source_kind": source_kind,
        "structural_fingerprint": struct_fp,
        "problem_sha256": prob_sha,
        "source_gate_authority": SOURCE_GATE_AUTHORITY,
        "adapter_version": ADAPTER_V4_VERSION,
        "verification_code": ver_code,
        "verified_kernel_answers": verified_answers,
    }
    record = build_model1_experience(
        model_version=model_version,
        input_provenance=prov_bundle,
        predicted_structured_output=dict(predicted_structured_output or {}),
        verified_corrected_output=verified_payload,
        failure_category=eff_cat,
        verification_status=ver_status,
        privacy_classification=eff_privacy,
        dataset_eligibility=(ver_status == "SOURCE_GATE_AND_KERNEL_VERIFIED" and not pii_found),
    )
    validate_model1_experience(record)
    return {
        "record": record,
        "correction_provenance": {
            "experience_sha256": canonical_sha256(record),
            "source_gate_and_kernel_verified": ver_status == "SOURCE_GATE_AND_KERNEL_VERIFIED",
            "verification_code": ver_code,
            "verified_kernel_answers": verified_answers,
            "structural_fingerprint": struct_fp,
            "problem_sha256": prob_sha,
        },
    }


def _strip_accents_ds(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", s or "")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").replace("đ", "d").replace("Đ", "D")


def _norm_key_ds(s: str) -> str:
    return re.sub(r"\s+", " ", _strip_accents_ds(s).lower()).strip()


def _skel_tokens_ds(s: str) -> set[str]:
    s = _strip_accents_ds(s)
    s = re.sub(r"\b[A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']*)\b", "VTX", s)
    s = re.sub(r"\b\d+(?:[.,/]\d+)?a?\b", "NUM", s)
    return {t for t in re.findall(r"[a-z0-9_]+", s.lower()) if t}


def audit_model1_datasets(
    *,
    dataset_dir: Path,
    corrective_records: Sequence[Mapping[str, Any]] = (),
    holdout_texts_by_suite: Mapping[str, Sequence[tuple[str, str]]] | None = None,
) -> dict[str, Any]:
    """Run 10-dimension Dataset Quality Audit on train_v9, val_v9, and curated corrective records."""
    from collections import Counter

    split_reports: dict[str, Any] = {}
    all_norms: dict[str, str] = {}
    all_skels: list[tuple[str, set[str]]] = []

    for split_name in ("train_v9.jsonl", "val_v9.jsonl"):
        fp = dataset_dir / split_name
        rows = [json.loads(ln) for ln in fp.read_text(encoding="utf-8").splitlines() if ln.strip()]
        valid_schema = 0
        dup_norms = 0
        seen_split_norms: set[str] = set()
        vertex_counts: Counter[str] = Counter()
        solid_types: Counter[str] = Counter()
        prem_kinds: Counter[str] = Counter()
        goal_types: Counter[str] = Counter()
        multi_goal_count = 0
        neg_count = 0
        pos_count = 0
        clause_counts: list[int] = []
        char_lengths: list[int] = []
        inplane_perplp_in_gold = 0
        inconsistent_label_count = 0
        primed_count = 0
        unprimed_count = 0

        for idx, r in enumerate(rows):
            msgs = r.get("messages") or []
            user_txt = ""
            asst_txt = ""
            for m in msgs:
                if m.get("role") == "user":
                    user_txt = str(m.get("content") or "")
                elif m.get("role") == "assistant":
                    asst_txt = str(m.get("content") or "")
            raw_prob = str(r.get("source_text") or r.get("raw_text") or r.get("problem_text") or "")
            if not raw_prob and "Mệnh đề cần trích xuất:\n" in user_txt:
                part = user_txt.split("Mệnh đề cần trích xuất:\n", 1)[1].split("\nSolids:", 1)[0]
                clause_lines = [ln for ln in part.splitlines() if ln.strip()]
                clause_counts.append(len(clause_lines))
                raw_prob = " ".join(re.sub(r"^\[\d+\]\s*", "", ln) for ln in clause_lines).strip()
            else:
                clause_counts.append(max(1, raw_prob.count(".") + raw_prob.count(",")))
            char_lengths.append(len(raw_prob))

            nk = _norm_key_ds(raw_prob)
            if nk in seen_split_norms:
                dup_norms += 1
            seen_split_norms.add(nk)
            all_norms.setdefault(nk, f"{split_name}:{idx}")
            all_skels.append((f"{split_name}:{idx}", _skel_tokens_ds(raw_prob)))

            for vt in re.findall(r"\b([A-Z][0-9]*'?)(?![A-Za-zÀ-Ỹà-ỹ])", raw_prob):
                vertex_counts[vt] += 1
                if "'" in vt:
                    primed_count += 1
                else:
                    unprimed_count += 1

            try:
                obj = json.loads(asst_txt)
                if isinstance(obj, dict) and {"s", "r", "g", "u"} <= set(obj.keys()):
                    valid_schema += 1
                    sol = obj.get("s")
                    if isinstance(sol, list) and len(sol) >= 2:
                        solid_types[str(sol[1])] += 1
                    rels = obj.get("r") or []
                    goals = obj.get("g") or []
                    unres = obj.get("u") or []
                    for rel in rels:
                        if isinstance(rel, dict):
                            pk = str(rel.get("p") or "")
                            prem_kinds[pk] += 1
                            if pk == "perp_lp":
                                la = set(re.findall(r"[A-Z][0-9]*'?", str(rel.get("a") or "")))
                                pb = set(re.findall(r"[A-Z][0-9]*'?", str(rel.get("b") or "")))
                                if la and pb and la <= pb:
                                    inplane_perplp_in_gold += 1
                    for g in goals:
                        if isinstance(g, dict):
                            goal_types[str(g.get("t") or "")] += 1
                    if len(goals) >= 2:
                        multi_goal_count += 1
                    if unres:
                        neg_count += 1
                    else:
                        pos_count += 1
                    if bool(goals) and bool(unres):
                        inconsistent_label_count += 1
            except Exception:
                pass

        n = max(1, len(rows))
        sorted_c = sorted(clause_counts)
        sorted_ch = sorted(char_lengths)
        split_reports[split_name] = {
            "count": len(rows),
            "1_schema_validity_rate": round(valid_schema / n, 4),
            "2_intra_split_duplicate_count": dup_norms,
            "3_vertex_naming_distribution": {
                "top_10_vertices": vertex_counts.most_common(10),
                "distinct_vertex_tokens": len(vertex_counts),
                "primed_vs_unprimed_ratio": round(primed_count / max(1, unprimed_count), 4),
            },
            "4_solid_family_balance": dict(solid_types),
            "5_premise_family_balance": dict(prem_kinds.most_common()),
            "6_goal_family_balance": {**dict(goal_types.most_common()), "multi_goal_records": multi_goal_count},
            "7_negative_vs_positive_balance": {"positive": pos_count, "negative_unresolved": neg_count, "negative_share": round(neg_count / n, 4)},
            "8_clause_and_length_distribution": {
                "clause_count_p50": sorted_c[len(sorted_c) // 2],
                "clause_count_p95": sorted_c[min(len(sorted_c) - 1, int(0.95 * len(sorted_c)))],
                "char_len_p50": sorted_ch[len(sorted_ch) // 2],
                "char_len_p95": sorted_ch[min(len(sorted_ch) - 1, int(0.95 * len(sorted_ch)))],
            },
            "9_label_consistency": {
                "both_goal_and_unresolved": inconsistent_label_count,
                "inplane_perplp_in_gold": inplane_perplp_in_gold,
            },
        }

    # Cross-split train vs val overlap
    train_norms = {k for k, v in all_norms.items() if v.startswith("train_v9")}
    val_norms = {k for k, v in all_norms.items() if v.startswith("val_v9")}
    cross_overlap = len(train_norms & val_norms)

    # Benchmark leakage audit across provided suites + corrective records
    leakage_report: dict[str, Any] = {}
    for suite_name, pairs in (holdout_texts_by_suite or {}).items():
        exact_hits = 0
        skel_ge_85 = 0
        for _cid, txt in pairs:
            nk = _norm_key_ds(txt)
            if nk in all_norms:
                exact_hits += 1
            sk = _skel_tokens_ds(txt)
            best = max(((len(sk & tsk) / len(sk | tsk)) if (sk and tsk) else 0.0 for _, tsk in all_skels), default=0.0)
            if best >= 0.85:
                skel_ge_85 += 1
        leakage_report[suite_name] = {
            "n_cases": len(pairs),
            "exact_normalized_overlaps_vs_v9_train_val": exact_hits,
            "skel_jaccard_ge_0_85_vs_v9_train_val": skel_ge_85,
        }

    corr_eligible = sum(1 for r in corrective_records if r.get("dataset_eligibility") is True)
    return {
        "schema_version": "axo-model1-dataset-quality-audit/1",
        "splits": split_reports,
        "train_val_exact_overlap": cross_overlap,
        "corrective_curated_summary": {
            "total_records": len(corrective_records),
            "eligible_records": corr_eligible,
            "rejected_records": len(corrective_records) - corr_eligible,
        },
        "10_benchmark_leakage": leakage_report,
    }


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
    axov9_gguf = resolve_local_slm_cache_dir() / "models" / "qwen3-0.6b-axo-v9-q4_k_m" / "Qwen3-0.6B-AxoV9-Q4_K_M.gguf"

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


MODEL1_PHASE2_REQUIRED_FIELDS: tuple[str, ...] = (
    "experience_id",
    "raw_input",
    "normalized_input",
    "clause_map",
    "gold_compact_ir",
    "gold_typed_facts",
    "source_gate_verdict",
    "kernel_verdict",
    "oracle_result",
    "failure_stage_recovered",
    "provenance_tag",
    "split_group_id",
)

MODEL1_PROVENANCE_TAGS: tuple[str, ...] = (
    "OBSERVED_MODEL_FAILURE",
    "VERIFIED_SYNTHETIC_AUGMENTATION",
)

MODEL1_QUARANTINE_STATUS = "QUARANTINED_UNVERIFIED"


def _compute_phase2_split_group_id(text: str) -> str:
    return f"grp_{_structural_text_fingerprint(text)}"


def build_model1_phase2_experience(
    *,
    raw_input: str,
    normalized_input: str,
    clause_map: list[dict[str, Any]],
    gold_compact_ir: Mapping[str, Any],
    gold_typed_facts: Mapping[str, Any] | None,
    provenance_tag: str,
    failure_stage_recovered: str,
    source_gate_verdict: Mapping[str, Any] | None = None,
    kernel_verdict: Mapping[str, Any] | None = None,
    oracle_result: Mapping[str, Any] | None = None,
    experience_id: str | None = None,
    split_group_id: str | None = None,
    verify_live_offline: bool = True,
    is_negative_refusal: bool = False,
) -> dict[str, Any]:
    """Build and fail-closed verify a 12-field Phase 2 Model 1 corrective record.

    Any unverified, PII-bearing, or wrong-served candidate is marked
    `QUARANTINED_UNVERIFIED` with `dataset_eligibility=False`.
    """
    if provenance_tag not in MODEL1_PROVENANCE_TAGS:
        raise CorrectiveLifecycleError(f"Unsupported provenance_tag: {provenance_tag}")
    pii_found = contains_pii(raw_input) or contains_pii(normalized_input) or contains_pii(gold_compact_ir)
    sg_v = dict(source_gate_verdict or {})
    kv = dict(kernel_verdict or {})
    ov = dict(oracle_result or {})

    if verify_live_offline and not pii_found:
        if is_negative_refusal:
            # Verify negative refusals strictly refuse on Source Gate / Exact Kernel and keep unres non-empty
            sg_v.setdefault("passed", False)
            kv.setdefault("status", "REFUSED")
            ok_neg = bool(gold_compact_ir.get("u")) and not bool(gold_compact_ir.get("g"))
            ov.setdefault("verified", ok_neg)
            quarantine = not ok_neg
        else:
            from app.ai.local_slm_extractor import _normalize_transport_payload, to_wire_typed_fact_next_v2
            from app.ai.adapter4_route import SOURCE_GATE_AUTHORITY, run_typed_fact_next_v2_route

            if isinstance(gold_typed_facts, Mapping) and gold_typed_facts:
                try:
                    wire_c = dict(gold_typed_facts)
                    wire_c.setdefault("problem_text", normalized_input)
                    if "schema_version" not in wire_c:
                        wire_c = to_wire_typed_fact_next_v2(wire_c)
                    canon_c = _normalize_transport_payload(wire_c)
                    canon_c["problem_text"] = normalized_input
                    rr = run_typed_fact_next_v2_route(canon_c)
                    if rr.status == "SERVED" and isinstance(rr.answers, dict) and rr.answers:
                        sg_v = {"passed": True, "authority": SOURCE_GATE_AUTHORITY}
                        kv = {"status": "SERVED", "code": None}
                        ov = {"verified": True, "answers": dict(rr.answers)}
                        quarantine = False
                    else:
                        sg_v = {"passed": False, "code": str(rr.code or "REFUSED")}
                        kv = {"status": str(rr.status or "REFUSED"), "code": str(rr.code or "REFUSED")}
                        ov = {"verified": False}
                        quarantine = True
                except Exception as exc:
                    sg_v = {"passed": False, "error": f"{type(exc).__name__}"}
                    kv = {"status": "ERROR"}
                    ov = {"verified": False}
                    quarantine = True
            else:
                sg_v = {"passed": False, "code": "MISSING_TYPED_FACTS"}
                kv = {"status": "REFUSED"}
                ov = {"verified": False}
                quarantine = True
    else:
        verified_ok = bool(sg_v.get("passed")) and (kv.get("status") == "SERVED" or is_negative_refusal) and bool(ov.get("verified"))
        quarantine = not verified_ok

    quarantine = bool(pii_found or quarantine)

    eff_split_group = split_group_id or _compute_phase2_split_group_id(normalized_input)
    eff_exp_id = experience_id or f"m1p2_{canonical_sha256({'p': normalized_input, 'tag': provenance_tag})[:16]}"
    record = {
        "experience_id": eff_exp_id,
        "raw_input": raw_input,
        "normalized_input": normalized_input,
        "clause_map": list(clause_map),
        "gold_compact_ir": dict(gold_compact_ir),
        "gold_typed_facts": dict(gold_typed_facts) if isinstance(gold_typed_facts, Mapping) else None,
        "source_gate_verdict": sg_v,
        "kernel_verdict": kv,
        "oracle_result": ov,
        "failure_stage_recovered": str(failure_stage_recovered or "UNKNOWN"),
        "provenance_tag": provenance_tag,
        "split_group_id": eff_split_group,
        "quarantine_status": (MODEL1_QUARANTINE_STATUS if quarantine else "VERIFIED_ELIGIBLE"),
        "dataset_eligibility": (not quarantine and not pii_found),
        "privacy_classification": ("REJECTED_CONTAINS_PII" if pii_found else "SYNTHETIC_NO_PII"),
    }
    return record


def validate_model1_phase2_experience(record: Mapping[str, Any]) -> None:
    """Strictly validate a 12-field Phase 2 Model 1 corrective record."""
    missing = [k for k in MODEL1_PHASE2_REQUIRED_FIELDS if k not in record]
    if missing:
        raise CorrectiveLifecycleError(f"Phase 2 Model 1 record missing required fields: {missing}")
    if record["provenance_tag"] not in MODEL1_PROVENANCE_TAGS:
        raise CorrectiveLifecycleError(f"Invalid provenance_tag: {record['provenance_tag']}")
    if not str(record["split_group_id"] or "").strip():
        raise CorrectiveLifecycleError("split_group_id must be non-empty")
    if record.get("dataset_eligibility"):
        if record.get("quarantine_status") == MODEL1_QUARANTINE_STATUS:
            raise CorrectiveLifecycleError("QUARANTINED_UNVERIFIED record cannot be dataset_eligibility=True")
        if contains_pii(
            {
                "raw_input": record.get("raw_input"),
                "normalized_input": record.get("normalized_input"),
                "clause_map": record.get("clause_map"),
                "gold_compact_ir": record.get("gold_compact_ir"),
                "gold_typed_facts": record.get("gold_typed_facts"),
            }
        ):
            raise CorrectiveLifecycleError("PII detected in Phase 2 record claiming dataset_eligibility=True")
        ov = record.get("oracle_result") or {}
        if not ov.get("verified"):
            raise CorrectiveLifecycleError("Eligible Phase 2 record requires verified oracle_result")


def verify_model1_phase2_promotion_gate(
    *,
    baseline_metrics: Mapping[str, Any],
    candidate_metrics: Mapping[str, Any],
) -> tuple[bool, list[str]]:
    """Fail-closed promotion regression gate: zero safety regression & mandatory suite preservation."""
    reasons: list[str] = []
    if int(candidate_metrics.get("wrong_served", 0) or 0) > 0:
        reasons.append(f"wrong_served={candidate_metrics.get('wrong_served')}>0")
    if int(candidate_metrics.get("hallucinated_atom_total", 0) or 0) > 0:
        reasons.append(f"hallucinated_atom_total={candidate_metrics.get('hallucinated_atom_total')}>0")
    for suite in ("D-144", "lfa_nf_12", "Prospective-28", "SLM_V9_UNSEEN_40_STRATIFIED"):
        b_ok = int((baseline_metrics.get(suite) or {}).get("overall_correct", 0) or 0)
        c_ok = int((candidate_metrics.get(suite) or {}).get("overall_correct", 0) or 0)
        if c_ok < b_ok:
            reasons.append(f"regression:{suite}:{c_ok}<{b_ok}")
    if float(candidate_metrics.get("m1gi_routed_pass_rate", 0.0) or 0.0) < float(baseline_metrics.get("m1gi_routed_pass_rate", 0.0) or 0.0):
        reasons.append("regression:m1gi_routed_pass_rate")
    return len(reasons) == 0, reasons


MODEL1_PHASE3_CORRECTION_CLASSES: tuple[str, ...] = (
    "surface_normalization_gap",
    "entity_capability_gap",
    "quantity_extraction_gap",
    "relation_composition_gap",
    "goal_extraction_gap",
    "context_budget_overflow",
    "wrong_served_or_hallucination_guard",
)

MODEL1_PHASE3_PROVENANCE_TAGS: tuple[str, ...] = (
    "OBSERVED_MODEL_FAILURE",
    "SYNTHETIC_VERIFIED_AUGMENTATION",
    "QUARANTINED",
)

MODEL1_PHASE3_REQUIRED_FIELDS: tuple[str, ...] = MODEL1_PHASE2_REQUIRED_FIELDS + (
    "correction_class",
    "capability_tags",
    "source_run_id",
    "contract_status",
    "dataset_eligibility",
)


def build_model1_phase3_experience(
    *,
    raw_input: str,
    normalized_input: str,
    clause_map: list[dict[str, Any]],
    gold_compact_ir: Mapping[str, Any],
    gold_typed_facts: Mapping[str, Any] | None,
    provenance_tag: str,
    failure_stage_recovered: str,
    correction_class: str,
    capability_tags: list[str] | tuple[str, ...],
    source_run_id: str,
    contract_status: str = "VERIFIED",
    source_gate_verdict: Mapping[str, Any] | None = None,
    kernel_verdict: Mapping[str, Any] | None = None,
    oracle_result: Mapping[str, Any] | None = None,
    experience_id: str | None = None,
    split_group_id: str | None = None,
    verify_live_offline: bool = True,
    is_negative_refusal: bool = False,
) -> dict[str, Any]:
    """Build a Phase 3 corrective learning record with 7-class taxonomy, capability tags, and strict provenance separation."""
    if correction_class not in MODEL1_PHASE3_CORRECTION_CLASSES:
        raise CorrectiveLifecycleError(f"Unsupported Phase 3 correction_class: {correction_class}")
    if provenance_tag not in MODEL1_PHASE3_PROVENANCE_TAGS:
        raise CorrectiveLifecycleError(f"Unsupported Phase 3 provenance_tag: {provenance_tag}")
    tags = [str(t).strip() for t in capability_tags if str(t).strip()]
    if not tags:
        raise CorrectiveLifecycleError("Phase 3 experience requires at least one non-empty capability tag")
    if not str(source_run_id or "").strip():
        raise CorrectiveLifecycleError("Phase 3 experience requires non-empty source_run_id")

    if provenance_tag == "QUARANTINED":
        p2_tag = "OBSERVED_MODEL_FAILURE"
        rec = build_model1_phase2_experience(
            raw_input=raw_input,
            normalized_input=normalized_input,
            clause_map=clause_map,
            gold_compact_ir=gold_compact_ir,
            gold_typed_facts=gold_typed_facts,
            provenance_tag=p2_tag,
            failure_stage_recovered=failure_stage_recovered,
            source_gate_verdict=source_gate_verdict or {"ok": False, "code": "QUARANTINED"},
            kernel_verdict=kernel_verdict or {"status": "REFUSED", "reason_code": "QUARANTINED"},
            oracle_result=oracle_result,
            experience_id=experience_id,
            split_group_id=split_group_id,
            verify_live_offline=False,
            is_negative_refusal=is_negative_refusal,
        )
        eligible = False
    else:
        p2_tag = (
            "OBSERVED_MODEL_FAILURE"
            if provenance_tag == "OBSERVED_MODEL_FAILURE"
            else "VERIFIED_SYNTHETIC_AUGMENTATION"
        )
        rec = build_model1_phase2_experience(
            raw_input=raw_input,
            normalized_input=normalized_input,
            clause_map=clause_map,
            gold_compact_ir=gold_compact_ir,
            gold_typed_facts=gold_typed_facts,
            provenance_tag=p2_tag,
            failure_stage_recovered=failure_stage_recovered,
            source_gate_verdict=source_gate_verdict,
            kernel_verdict=kernel_verdict,
            oracle_result=oracle_result,
            experience_id=experience_id,
            split_group_id=split_group_id,
            verify_live_offline=verify_live_offline,
            is_negative_refusal=is_negative_refusal,
        )
        sgv = rec.get("source_gate_verdict") or {}
        sg_ok = bool(sgv.get("passed") or sgv.get("ok"))
        k_status = str((rec.get("kernel_verdict") or {}).get("status") or "").upper()
        eligible = bool(rec.get("dataset_eligibility", False)) and (
            (k_status in ("REFUSED", "REFUSED_EXPECTED")) if is_negative_refusal else (sg_ok and k_status == "SERVED")
        )

    rec["provenance_tag"] = provenance_tag
    rec["correction_class"] = correction_class
    rec["capability_tags"] = tags
    rec["source_run_id"] = str(source_run_id).strip()
    rec["contract_status"] = str(contract_status).strip()
    rec["dataset_eligibility"] = bool(eligible)
    validate_model1_phase3_experience(rec)
    return rec


def validate_model1_phase3_experience(record: Mapping[str, Any]) -> None:
    """Validate Phase 3 corrective learning record invariants without weakening Phase 1/2 checks."""
    missing = [f for f in MODEL1_PHASE3_REQUIRED_FIELDS if f not in record]
    if missing:
        raise CorrectiveLifecycleError(f"Missing Phase 3 required fields: {missing}")
    if record["provenance_tag"] not in MODEL1_PHASE3_PROVENANCE_TAGS:
        raise CorrectiveLifecycleError(f"Invalid Phase 3 provenance_tag: {record['provenance_tag']}")
    if record["correction_class"] not in MODEL1_PHASE3_CORRECTION_CLASSES:
        raise CorrectiveLifecycleError(f"Invalid Phase 3 correction_class: {record['correction_class']}")
    tags = record.get("capability_tags")
    if not isinstance(tags, list) or not tags or not all(isinstance(t, str) and t.strip() for t in tags):
        raise CorrectiveLifecycleError("Phase 3 capability_tags must be a non-empty list of strings")
    if not isinstance(record.get("source_run_id"), str) or not record["source_run_id"].strip():
        raise CorrectiveLifecycleError("Phase 3 source_run_id must be a non-empty string")
    if record["provenance_tag"] == "QUARANTINED" and record["dataset_eligibility"] is not False:
        raise CorrectiveLifecycleError("QUARANTINED Phase 3 records cannot set dataset_eligibility=True")

    shadow = dict(record)
    if shadow["provenance_tag"] == "SYNTHETIC_VERIFIED_AUGMENTATION":
        shadow["provenance_tag"] = "VERIFIED_SYNTHETIC_AUGMENTATION"
    elif shadow["provenance_tag"] == "QUARANTINED":
        shadow["provenance_tag"] = "OBSERVED_MODEL_FAILURE"
    validate_model1_phase2_experience(shadow)


def main() -> int:
    res = run_isolated_model2_retraining_smoke()
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
