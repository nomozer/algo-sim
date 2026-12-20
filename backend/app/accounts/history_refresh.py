# -*- coding: utf-8 -*-
"""Safe lazy-refresh eligibility, teacher-edit protection, and in-place upgrade for outdated history entries.

Design invariants:
- Single source of truth for staleness vs current `CACHE_VERSION` & `_effective_route_d_cache_policy()`.
- NEVER auto-overwrites curated public library samples (`sample_id` / `PUBLIC_SAMPLE_CATALOG`),
  teacher-edited / teacher-verified step sessions (`step_edit_sessions`, `step_edit_revisions`,
  `step_edit_feedback`), non-geometry domains, or immutable `shared_simulations` snapshots.
- Batch-queries step-edit protection in O(1) SQL statements (zero N+1 on `GET /api/history`).
- Validates any refreshed Scene3D via `validate_construction_continuity` before touching the DB row;
  preserves legacy row verbatim on refusal, infrastructure error, or validation failure.
- Preserves row identity (`id`, `history_key`, `created_at`, `original_input`, `history_hidden_at`,
  `title`, `visual_mode`) and updates in place without creating duplicate history rows.
"""
from __future__ import annotations

import json
import re
from typing import Any, Iterable

from sqlalchemy import or_, select
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.library.catalog import resolve_public_sample
from app.persistence.classroom_models import LearningHistoryEntry
from app.persistence.step_edit_models import (
    StepEditRevisionRecord,
    StepEditSessionRecord,
    VerifiedStepFeedbackRecord,
)

_VERIFIED_FEEDBACK_STATUSES = frozenset({
    "GEOMETRY_VERIFIED",
    "USER_APPROVED",
    "TRAINING_ELIGIBLE",
})

_MIN_REFRESH_PROMPT_LEN = 10


def current_history_versions() -> tuple[str, str]:
    """Return `(CACHE_VERSION, _effective_route_d_cache_policy())` from the live runtime."""
    from app.main import CACHE_VERSION, _effective_route_d_cache_policy

    return str(CACHE_VERSION), str(_effective_route_d_cache_policy())


def _extract_history_key_from_identifier(raw: str | None, candidate_keys: set[str]) -> str | None:
    if not raw:
        return None
    clean = str(raw).strip()
    if clean in candidate_keys:
        return clean
    if clean.startswith("history:"):
        stripped = clean[len("history:") :]
        if stripped in candidate_keys:
            return stripped
    return None


def batch_protected_teacher_history_keys(
    db: Session,
    user_id: int,
    history_keys: Iterable[str],
) -> set[str]:
    """Return the subset of `history_keys` owned by `user_id` that carry committed/verified teacher edits."""
    key_set = {str(k).strip() for k in history_keys if k and str(k).strip()}
    if not key_set:
        return set()
    owner_scope = f"user:{user_id}"
    lookup_tokens = sorted(key_set | {f"history:{k}" for k in key_set})
    protected: set[str] = set()

    try:
        sess_rows = db.execute(
            select(
                StepEditSessionRecord.session_id,
                StepEditSessionRecord.problem_key,
                StepEditSessionRecord.revision_count,
                StepEditSessionRecord.committed_scene_json,
                StepEditSessionRecord.step_overrides_json,
            ).where(
                StepEditSessionRecord.owner_scope == owner_scope,
                or_(
                    StepEditSessionRecord.session_id.in_(lookup_tokens),
                    StepEditSessionRecord.problem_key.in_(lookup_tokens),
                ),
            )
        ).all()
        for sid, pkey, rev_cnt, comm_json, ovr_json in sess_rows:
            has_edits = (
                (isinstance(rev_cnt, int) and rev_cnt > 0)
                or (isinstance(comm_json, str) and comm_json.strip() not in ("", "{}"))
                or (isinstance(ovr_json, str) and ovr_json.strip() not in ("", "{}"))
            )
            if not has_edits:
                continue
            matched = _extract_history_key_from_identifier(sid, key_set) or _extract_history_key_from_identifier(
                pkey, key_set
            )
            if matched:
                protected.add(matched)
    except (OperationalError, ProgrammingError):
        pass

    try:
        rev_rows = db.execute(
            select(StepEditRevisionRecord.session_id).where(
                StepEditRevisionRecord.owner_scope == owner_scope,
                StepEditRevisionRecord.execution_status == "COMMITTED",
                StepEditRevisionRecord.session_id.in_(lookup_tokens),
            )
        ).scalars().all()
        for sid in rev_rows:
            matched = _extract_history_key_from_identifier(sid, key_set)
            if matched:
                protected.add(matched)
    except (OperationalError, ProgrammingError):
        pass

    try:
        fb_rows = db.execute(
            select(VerifiedStepFeedbackRecord.session_id).where(
                VerifiedStepFeedbackRecord.owner_scope == owner_scope,
                VerifiedStepFeedbackRecord.user_acceptance_status.in_(sorted(_VERIFIED_FEEDBACK_STATUSES)),
                VerifiedStepFeedbackRecord.session_id.in_(lookup_tokens),
            )
        ).scalars().all()
        for sid in fb_rows:
            matched = _extract_history_key_from_identifier(sid, key_set)
            if matched:
                protected.add(matched)
    except (OperationalError, ProgrammingError):
        pass

    return protected


def _recoverable_prompt_for_row(row: LearningHistoryEntry, envelope: dict[str, Any] | None = None) -> str:
    raw = (row.original_input or "").strip()
    if len(raw) >= _MIN_REFRESH_PROMPT_LEN:
        return raw
    if row.sample_id is None:
        env = envelope
        if env is None:
            try:
                parsed = json.loads(row.envelope_json)
                env = parsed if isinstance(parsed, dict) else {}
            except Exception:
                env = {}
        stmt = str(env.get("problem_statement") or "").strip()
        if len(stmt) >= _MIN_REFRESH_PROMPT_LEN:
            return stmt
    return ""


def evaluate_history_refresh_eligibility(
    row: LearningHistoryEntry,
    *,
    current_cache_version: str,
    current_policy_version: str,
    teacher_protected_keys: set[str],
    envelope: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute refresh metadata (`cacheVersion`, `policyVersion`, `isOutdated`, `refreshEligible`, `protectedReason`)."""
    row_cv = (row.cache_version or "").strip() or None
    row_pv = (row.policy_version or "").strip() or None
    is_outdated = (row_cv != current_cache_version) or (row_pv != current_policy_version)

    if (row.domain or "geometry") != "geometry":
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "isOutdated": is_outdated,
            "refreshEligible": False,
            "protectedReason": "NON_GEOMETRY",
        }
    if row.sample_id is not None or resolve_public_sample(row.history_key) is not None:
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "isOutdated": False,
            "refreshEligible": False,
            "protectedReason": "PUBLIC_SAMPLE",
        }
    if row.history_key in teacher_protected_keys:
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "isOutdated": is_outdated,
            "refreshEligible": False,
            "protectedReason": "TEACHER_STEP_EDITS",
        }
    prompt = _recoverable_prompt_for_row(row, envelope)
    if len(prompt) < _MIN_REFRESH_PROMPT_LEN:
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "isOutdated": is_outdated,
            "refreshEligible": False,
            "protectedReason": "MISSING_ORIGINAL_INPUT",
        }
    return {
        "cacheVersion": row_cv,
        "policyVersion": row_pv,
        "isOutdated": is_outdated,
        "refreshEligible": is_outdated,
        "protectedReason": None,
    }


def extract_prompt_for_refresh(row: LearningHistoryEntry) -> str:
    """Return the validated problem text to feed into the current pipeline on lazy refresh."""
    return _recoverable_prompt_for_row(row)


def count_scene_steps(envelope: dict[str, Any]) -> int:
    """Count construction steps in a geometry envelope (`formation.steps` or `events`)."""
    sc = envelope.get("scene3d") if isinstance(envelope, dict) else None
    if isinstance(sc, dict):
        formation = sc.get("formation")
        if isinstance(formation, dict) and isinstance(formation.get("steps"), list) and formation["steps"]:
            return len(formation["steps"])
        if isinstance(sc.get("events"), list) and sc["events"]:
            return len(sc["events"])
    return 0


def validate_refreshed_geometry_envelope(payload: dict[str, Any]) -> tuple[bool, str]:
    """Verify a refreshed Hybrid `/4` response before overwriting a legacy history row."""
    if not isinstance(payload, dict):
        return False, "INVALID_PAYLOAD"
    route_d = payload.get("route_d")
    if not isinstance(route_d, dict) or route_d.get("status") != "SERVED":
        reason = str(route_d.get("code") or route_d.get("failure_code") or "REFRESH_REFUSED") if isinstance(route_d, dict) else "REFRESH_REFUSED"
        return False, reason
    env = payload.get("envelope")
    if not isinstance(env, dict):
        return False, "MISSING_ENVELOPE"
    sc = env.get("scene3d")
    if not isinstance(sc, dict) or not isinstance(sc.get("objects"), list) or not sc["objects"]:
        return False, "MISSING_SCENE3D"
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    issues = validate_construction_continuity(sc)
    if issues:
        return False, "CONTINUITY_CHECK_FAILED"
    return True, "OK"


_HISTORY_KEY_SAFE_RE = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")


def is_valid_history_key(key: str) -> bool:
    return bool(key and _HISTORY_KEY_SAFE_RE.fullmatch(key))
