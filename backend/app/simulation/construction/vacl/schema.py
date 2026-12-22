# -*- coding: utf-8 -*-
"""Canonical VACL immutable records, taxonomy, provenance hashing & privacy guards (`vacl-core/1`)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import json
import os
import re
import secrets
import unicodedata
from typing import Any

VACL_RECORD_SCHEMA = "axo-vacl-record/1"
PROPOSAL_CONTRACT_VERSION = "student-proposal-envelope/1"

#: Hard Teacher/Admin-only VACL training RBAC (runtime student training/proposals strictly disabled).
AUTHORIZED_TRAINING_ROLES: frozenset[str] = frozenset({"teacher", "admin"})
STUDENT_TRAINING_ALLOWED: bool = False

#: Canonical §7 C3 structured feedback classifications.
FEEDBACK_CLASSIFICATIONS: tuple[str, ...] = (
    "VERIFIED_CORRECTION",
    "VERIFIED_EQUIVALENT_ALTERNATIVE",
    "VERIFIED_VALID_NON_PREFERRED",
    "GEOMETRY_MUTATED",
    "VERIFIED_INVALID",
    "VERIFICATION_INCONCLUSIVE",
    "UNSUPPORTED_CONTRACT",
    "RESOURCE_LIMITED",
    "DUPLICATE_FEEDBACK",
    "CONFLICT_QUARANTINED",
    "MODEL1_SEMANTIC_ERROR",
    "TECHNICAL_DEFECT",
    "NOT_TRAINING_ELIGIBLE",
)

#: Canonical §7 C5 structured failure attributions.
FAILURE_ATTRIBUTIONS: tuple[str, ...] = (
    "MODEL1",
    "MODEL2",
    "M0",
    "REGISTRY_CONTRACT",
    "KERNEL_VERIFIER",
    "PRESENTATION",
)

#: Canonical preference evidence tiers (§8 D4).
PREFERENCE_SEMANTICS: tuple[str, ...] = (
    "STRICT_PREFERENCE",
    "EQUIVALENT_ALTERNATIVE",
    "VALID_NON_PREFERRED",
    "INVALID_ACTION",
    "UNKNOWN_OUTCOME",
)

#: Forged client-asserted fields rejected at the server trust boundary (§7 C4, §9 E3).
FORBIDDEN_CLIENT_ASSERTION_FIELDS: tuple[str, ...] = (
    "verified",
    "training_eligible",
    "preference_label",
    "feature_vector",
    "features_v5",
    "model_promotion_status",
    "verification_receipt",
    "server_signature",
)

#: Personal identity / credential fields excluded from learning storage (§9 E4).
DISALLOWED_PII_FIELDS: frozenset[str] = frozenset({
    "full_name",
    "name",
    "ho_ten",
    "email",
    "phone",
    "phone_number",
    "classroom_id",
    "class_name",
    "lop_hoc",
    "password",
    "credentials",
    "token",
    "access_token",
    "refresh_token",
    "session_secret",
    "api_key",
    "authorization",
    "cccd",
})

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(r"(?:\+84|0)(?:\d[\s.-]?){8,10}\d\b")
_CCCD_RE = re.compile(r"\b\d{12}\b")
_JWT_OR_KEY_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|\bsk-[A-Za-z0-9]{16,}\b")

#: Per-process ephemeral CSPRNG fallback for local dev/test receipt signing when ALGOSIM_VACL_SECRET / ALGOSIM_OTP_SECRET is unset.
_EPHEMERAL_DEV_RECEIPT_SECRET = secrets.token_bytes(32)
_VACL_HMAC_DOMAIN = b"axo-vacl-receipt-hmac-v1:"
_VACL_ACTOR_DOMAIN = b"axo-vacl-actor-digest-v1:"


def _resolve_server_receipt_secret(explicit_secret: bytes | None = None) -> bytes:
    if explicit_secret is not None:
        return explicit_secret
    env_secret = (os.environ.get("ALGOSIM_VACL_SECRET") or os.environ.get("ALGOSIM_OTP_SECRET") or "").strip()
    if env_secret:
        return hashlib.sha256(_VACL_HMAC_DOMAIN + env_secret.encode("utf-8")).digest()
    env_name = (os.environ.get("ALGOSIM_ENV") or "").strip().lower()
    if env_name in ("production", "prod"):
        raise RuntimeError(
            "ALGOSIM_VACL_SECRET (or ALGOSIM_OTP_SECRET) is required when ALGOSIM_ENV=production."
        )
    return _EPHEMERAL_DEV_RECEIPT_SECRET


def canonical_json_bytes(obj: Any) -> bytes:
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def canonical_sha256(obj: Any) -> str:
    return hashlib.sha256(canonical_json_bytes(obj)).hexdigest()


def normalize_vi_text_key(text: str) -> str:
    s = unicodedata.normalize("NFC", text or "").strip()
    s = re.sub(r"\s+", " ", s)
    return s.rstrip(". ").lower()


def sign_server_receipt(payload: dict[str, Any], *, secret: bytes | None = None) -> str:
    """Sign a canonical server verification / eligibility payload so client forgeries fail verification."""
    key = _resolve_server_receipt_secret(secret)
    return hmac.new(key, canonical_json_bytes(payload), hashlib.sha256).hexdigest()


def verify_server_receipt(payload: dict[str, Any], signature: str, *, secret: bytes | None = None) -> bool:
    expected = sign_server_receipt(payload, secret=secret)
    return hmac.compare_digest(expected, str(signature or ""))


_UNORDERED_POINT_OPS = frozenset({
    "midpoint", "centroid", "perpendicular_bisector_plane", "plane_through_three_points", "construct_segment", "construct_line",
})


def construction_method_key(intent: dict[str, Any] | None) -> str:
    """Identity of the construction a parsed step describes, or `""` when the step was not parsed.

    The name given to a new object and the order of a segment's ends do not change the method.
    """
    new_names: dict[str, str] = {}
    steps: list[list[Any]] = []
    for clause in (intent or {}).get("clauses") or ():
        op = str(clause.get("op") or "")
        refs = [
            [new_names.get(str(ref), str(ref)) for ref in clause.get(field) or ()]
            for field in ("point_inputs", "plane_inputs", "line_inputs")
        ]
        if op in _UNORDERED_POINT_OPS:
            refs[0].sort()
        steps.append([op, *refs, clause.get("solid_input"), clause.get("params") or {}])
        if clause.get("output_symbol"):
            new_names[str(clause["output_symbol"])] = f"#{len(steps)}"
    return canonical_sha256(steps)[:24] if steps else ""


def contains_pii(payload: Any) -> tuple[bool, tuple[str, ...]]:
    """Detect unredacted PII keys or values (emails, phones, 12-digit IDs, tokens/secrets, personal metadata)."""
    reasons: list[str] = []

    def _walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                lk = str(k).strip().lower()
                if lk in DISALLOWED_PII_FIELDS and v not in (None, "", []):
                    reasons.append(f"disallowed_field:{path}.{k}")
                _walk(v, f"{path}.{k}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, f"{path}[{idx}]")
        elif isinstance(node, str):
            if _EMAIL_RE.search(node):
                reasons.append(f"email_pattern:{path}")
            if _PHONE_RE.search(node):
                reasons.append(f"phone_pattern:{path}")
            if _CCCD_RE.search(node):
                reasons.append(f"cccd_pattern:{path}")
            if _JWT_OR_KEY_RE.search(node):
                reasons.append(f"secret_pattern:{path}")

    _walk(payload, "root")
    return len(reasons) > 0, tuple(sorted(set(reasons)))


def strip_disallowed_pii_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Return de-identified copy containing only non-personal structural/provenance fields."""
    if not isinstance(metadata, dict):
        return {}
    out: dict[str, Any] = {}
    for k, v in metadata.items():
        if str(k).strip().lower() in DISALLOWED_PII_FIELDS:
            continue
        if isinstance(v, dict):
            out[k] = strip_disallowed_pii_metadata(v)
        else:
            out[k] = v
    return out


def source_actor_digest(actor_role: str, actor_id: str) -> str:
    """Server-keyed domain-separated pseudonymized actor token preventing raw identity persistence or ID enumeration."""
    raw = f"{actor_role.strip().lower()}::{actor_id.strip()}".encode("utf-8")
    key = _resolve_server_receipt_secret()
    return "src_" + hmac.new(key, _VACL_ACTOR_DOMAIN + raw, hashlib.sha256).hexdigest()[:20]


@dataclass(frozen=True)
class TrustedActorContext:
    """Server-issued signed Teacher/Admin identity context preventing role spoofing."""

    actor_role: str
    actor_id: str
    issued_at_utc: str
    expires_at_utc: str
    context_sig: str

    def signing_payload(self) -> dict[str, Any]:
        return {
            "actor_role": self.actor_role.strip().lower(),
            "actor_id": self.actor_id.strip(),
            "issued_at_utc": self.issued_at_utc,
            "expires_at_utc": self.expires_at_utc,
        }

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def issue_trusted_actor_context(
    actor_role: str,
    actor_id: str,
    *,
    ttl_seconds: int = 3600,
    issued_at_utc: str | None = None,
    expires_at_utc: str | None = None,
) -> TrustedActorContext:
    """Mint a signed server-trusted actor role credential."""
    now_dt = datetime.now(timezone.utc)
    iss = issued_at_utc or now_dt.isoformat()
    exp = expires_at_utc or (now_dt + timedelta(seconds=ttl_seconds)).isoformat()
    role_norm = str(actor_role or "").strip().lower()
    id_norm = str(actor_id or "").strip()
    sig = sign_server_receipt({
        "actor_role": role_norm,
        "actor_id": id_norm,
        "issued_at_utc": iss,
        "expires_at_utc": exp,
    })
    return TrustedActorContext(
        actor_role=role_norm,
        actor_id=id_norm,
        issued_at_utc=iss,
        expires_at_utc=exp,
        context_sig=sig,
    )


def verify_trusted_actor_context(
    ctx: TrustedActorContext | dict[str, Any] | None,
    *,
    expected_role: str,
    expected_actor_id: str,
    now_utc: str | None = None,
) -> tuple[bool, str]:
    """Verify server-signed actor credentials against claimed role/id and expiration."""
    if ctx is None:
        return False, "MISSING_AUTH_CONTEXT"
    if isinstance(ctx, dict):
        role_claim = str(ctx.get("actor_role") or "").strip().lower()
        id_claim = str(ctx.get("actor_id") or "").strip()
        iss = str(ctx.get("issued_at_utc") or "")
        exp = str(ctx.get("expires_at_utc") or "")
        sig = str(ctx.get("context_sig") or "")
    elif isinstance(ctx, TrustedActorContext):
        role_claim = ctx.actor_role.strip().lower()
        id_claim = ctx.actor_id.strip()
        iss = ctx.issued_at_utc
        exp = ctx.expires_at_utc
        sig = ctx.context_sig
    else:
        return False, "FORGED_ROLE_CLAIM"

    payload = {
        "actor_role": role_claim,
        "actor_id": id_claim,
        "issued_at_utc": iss,
        "expires_at_utc": exp,
    }
    if not sig or not verify_server_receipt(payload, sig):
        return False, "FORGED_ROLE_CLAIM"
    if role_claim != str(expected_role or "").strip().lower() or id_claim != str(expected_actor_id or "").strip():
        return False, "ACCOUNT_MISMATCH"
    try:
        exp_dt = datetime.fromisoformat(exp.replace("Z", "+00:00"))
        now_dt = datetime.fromisoformat(now_utc.replace("Z", "+00:00")) if now_utc else datetime.now(timezone.utc)
        if exp_dt <= now_dt:
            return False, "EXPIRED_CREDENTIALS"
    except ValueError:
        return False, "FORGED_ROLE_CLAIM"
    if role_claim not in AUTHORIZED_TRAINING_ROLES:
        return False, ("STUDENT_TRAINING_DISABLED" if role_claim == "student" else "UNAUTHORIZED_ROLE")
    return True, "OK"


@dataclass(frozen=True)
class StudentProposalEnvelope:
    """Isolated student suggestion envelope (§3.2, §19): NEVER mutates committed lessons or production RBAC."""

    schema_version: str
    proposal_id: str
    problem_id: str
    revision_id: str
    step_id: str
    proposed_instruction: str
    training_permission: bool
    actor_role: str
    actor_digest: str
    submitted_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RawFeedbackEvent:
    """Immutable raw submission event before server verification and curation."""

    feedback_id: str
    problem_id: str
    revision_id: str
    problem_group_key: str
    actor_role: str
    actor_digest: str
    source_kind: str
    step_id: str
    previous_instruction: str
    proposed_instruction: str
    training_permission: bool
    normalized_submission_sha256: str
    client_assertions_rejected: tuple[str, ...]
    created_at_utc: str
    schema_version: str = VACL_RECORD_SCHEMA

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class VerifiedCorrectionRecord:
    """Immutable server-verified geometric edit classification & 8-gate audit receipt."""

    verification_id: str
    feedback_id: str
    problem_id: str
    problem_group_key: str
    revision_id: str
    classification: str
    failure_attribution: str
    source_premises_preserved: bool
    original_goal_preserved: bool
    operator_applicable: bool
    l0_l4_passed: bool
    dependencies_valid: bool
    downstream_verified: bool
    method_equivalent: bool
    student_safe: bool
    proof_graph_sha256: str
    scene3d_sha256: str
    pre_action_state_sig: str | None
    original_action: dict[str, Any] | None
    proposed_action: dict[str, Any] | None
    diagnostic_code: str | None
    diagnostic_detail: str
    active_model_id: str
    active_weights_sha256: str
    server_receipt_sig: str
    verified_at_utc: str

    def signing_payload(self) -> dict[str, Any]:
        return {
            "verification_id": self.verification_id,
            "feedback_id": self.feedback_id,
            "problem_id": self.problem_id,
            "problem_group_key": self.problem_group_key,
            "revision_id": self.revision_id,
            "classification": self.classification,
            "failure_attribution": self.failure_attribution,
            "source_premises_preserved": self.source_premises_preserved,
            "original_goal_preserved": self.original_goal_preserved,
            "l0_l4_passed": self.l0_l4_passed,
            "downstream_verified": self.downstream_verified,
            "proof_graph_sha256": self.proof_graph_sha256,
            "pre_action_state_sig": self.pre_action_state_sig,
            "active_weights_sha256": self.active_weights_sha256,
        }

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class LearningEligibilityReceipt:
    """Automatic server-computed training eligibility receipt (zero mandatory manual admin approval)."""

    receipt_id: str
    feedback_id: str
    verification_id: str
    classification: str
    eligible: bool
    eligibility_status: str  # "ELIGIBLE" | "INELIGIBLE" | "CONFLICT_QUARANTINED" | "EXCLUDED_PROTECTED"
    eligibility_reasons: tuple[str, ...]
    exclusion_reason: str | None
    duplicate_of_feedback_id: str | None
    quarantine_reason: str | None
    manual_admin_approval_required: bool
    decided_by: str
    server_receipt_sig: str
    decided_at_utc: str
    diagnostic_storage_eligible: bool = True
    negative_validation_eligible: bool = False
    preference_training_eligible: bool = False

    def signing_payload(self) -> dict[str, Any]:
        return {
            "receipt_id": self.receipt_id,
            "feedback_id": self.feedback_id,
            "verification_id": self.verification_id,
            "classification": self.classification,
            "eligible": self.eligible,
            "eligibility_status": self.eligibility_status,
            "diagnostic_storage_eligible": self.diagnostic_storage_eligible,
            "negative_validation_eligible": self.negative_validation_eligible,
            "preference_training_eligible": self.preference_training_eligible,
            "manual_admin_approval_required": self.manual_admin_approval_required,
            "decided_by": self.decided_by,
        }

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PreferenceSampleRecord:
    """Verified 98D pairwise preference / negative sample compatible with Rel98 (`construction-policy-features/5`)."""

    sample_id: str
    feedback_id: str
    verification_id: str
    eligibility_receipt_id: str
    problem_id: str
    problem_group_key: str
    structural_family: str
    verified_context_digest: str
    state_sig: str
    preferred_action_id: str
    comparison_action_id: str
    preference_semantic: str  # PREFERENCE_SEMANTICS
    pair_evidence_kind: str
    margin_obj: float
    feature_schema: str
    feature_names: tuple[str, ...]
    preferred_features_98: tuple[float, ...]
    comparison_features_98: tuple[float, ...]
    preferred_features_v5_161: tuple[float, ...]
    comparison_features_v5_161: tuple[float, ...]
    preference_rationale: dict[str, Any]
    verification_receipts: dict[str, Any]
    provenance: dict[str, Any]
    lifecycle_13_fields: dict[str, Any]
    training_permission: bool
    source_model_id: str
    source_weights_sha256: str
    source_actor_digest: str
    revision_id: str
    created_at_utc: str
    train_pair_weight: float = 1.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class TrainingSnapshotManifest:
    """Immutable snapshot boundary locked prior to autonomous trainer execution (§9 E6)."""

    snapshot_id: str
    dataset_sha256: str
    eligible_sample_ids: tuple[str, ...]
    eligible_feedback_ids: tuple[str, ...]
    unique_problem_groups: tuple[str, ...]
    unique_families: tuple[str, ...]
    historical_replay_source_ref: str
    historical_replay_sha256: str
    historical_replay_group_count: int
    excluded_record_reasons: dict[str, str]
    feature_schema: str
    normalization_sha256: str
    parent_model_id: str
    parent_weights_sha256: str
    training_config: dict[str, Any]
    data_use_provenance: dict[str, Any]
    created_at_utc: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EffectiveVACLCacheIdentity:
    """Complete execution/cache identity covering Model 1, Model 2, M0 budgets, W128 & student projection (§12 H4)."""

    model1_identity: str
    model2_model_id: str
    model2_artifact_sha256: str
    model2_weights_sha256: str
    feature_schema: str
    normalization_sha256: str
    search_engine: str
    timeout_mode: str
    work_units: int
    search_budgets: dict[str, Any]
    stage_b_progress_window: int
    operator_contract: str
    student_projection_version: str
    runtime_flags: dict[str, Any]

    def canonical_dict(self) -> dict[str, Any]:
        return asdict(self)

    def digest(self) -> str:
        return canonical_sha256(self.canonical_dict())
