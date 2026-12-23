# -*- coding: utf-8 -*-
"""Safe lazy-refresh eligibility, canonical public-sample reconciliation, teacher-edit protection,
and in-place upgrade for outdated history entries.

Design invariants:
- Single source of truth for staleness vs current `CACHE_VERSION`, `_effective_route_d_cache_policy()`,
  and canonical verified public-sample revisions (`advanced-geometry-samples.json`).
- Public library samples stored in history (even with legacy `h...` hashes or NULL `sample_id`) are
  reconciled directly against the verified canonical sample catalog — NEVER regenerated via the live
  AI pipeline, and NEVER frozen forever on outdated serialized copies (e.g., 6-step copy after a
  verified 5-step catalog update).
- NEVER auto-overwrites teacher-edited / teacher-verified step sessions (`step_edit_sessions`,
  `step_edit_revisions`, `step_edit_feedback`), non-geometry domains, or immutable `shared_simulations`.
- Batch-queries step-edit protection in O(1) SQL statements (zero N+1 on `GET /api/history`).
- Validates any refreshed live Scene3D via `validate_construction_continuity` before touching the DB row;
  preserves legacy row verbatim on refusal, infrastructure error, or validation failure.
- Preserves row identity (`id`, `history_key`, `created_at`, `original_input`, `history_hidden_at`,
  `title`, `visual_mode`) and updates in place without creating duplicate history rows.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
from typing import Any, Iterable

from sqlalchemy import or_, select
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import Session

from app.library.catalog import PUBLIC_SAMPLE_CATALOG, resolve_public_sample
from app.persistence.classroom_models import LearningHistoryEntry
from app.persistence.db import SimulationCache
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
_WS_RE = re.compile(r"\s+")
_PUBLIC_BY_HISTORY_ID: dict[str, str] = {item.history_id: item.id for item in PUBLIC_SAMPLE_CATALOG}


def _norm_statement(raw: str | None) -> str:
    if not raw:
        return ""
    return _WS_RE.sub(" ", unicodedata.normalize("NFC", str(raw))).strip()


def _strip_runtime_scene_keys(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: _strip_runtime_scene_keys(v) for k, v in obj.items() if not str(k).startswith("_")}
    if isinstance(obj, list):
        return [_strip_runtime_scene_keys(v) for v in obj]
    return obj


def _active_scene3d_from_envelope(envelope: dict[str, Any] | None) -> dict[str, Any] | None:
    """Return the active geometry `scene3d` (`alternative_plans[0].scene3d` when present, else `envelope.scene3d`)."""
    if not isinstance(envelope, dict):
        return None
    alt_plans = envelope.get("alternative_plans")
    if isinstance(alt_plans, list) and alt_plans:
        first_plan = alt_plans[0]
        if isinstance(first_plan, dict):
            alt_sc = first_plan.get("scene3d")
            if isinstance(alt_sc, dict) and isinstance(alt_sc.get("objects"), list) and alt_sc["objects"]:
                return alt_sc
    sc = envelope.get("scene3d")
    return sc if isinstance(sc, dict) else None


def scene3d_content_digest(envelope: dict[str, Any] | None) -> str | None:
    """Deterministic 12-hex SHA-256 digest of the active `scene3d` (ignoring transient `_` renderer keys)."""
    sc = _active_scene3d_from_envelope(envelope)
    if not isinstance(sc, dict):
        return None
    cleaned = _strip_runtime_scene_keys(sc)
    blob = json.dumps(cleaned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return sha256(blob).hexdigest()[:12]


@lru_cache(maxsize=1)
def _load_canonical_public_samples_index() -> dict[str, Any]:
    """Load verified canonical public samples once from `frontend/src/data/advanced-geometry-samples.json`."""
    repo_root = Path(__file__).resolve().parents[3]
    sample_path = repo_root / "frontend" / "src" / "data" / "advanced-geometry-samples.json"
    by_id: dict[str, dict[str, Any]] = {}
    by_norm_statement: dict[str, str] = {}
    by_norm_title: dict[str, str] = {}
    if not sample_path.is_file():
        return {"by_id": by_id, "by_norm_statement": by_norm_statement, "by_norm_title": by_norm_title}
    try:
        raw = json.loads(sample_path.read_text(encoding="utf-8"))
    except Exception:
        return {"by_id": by_id, "by_norm_statement": by_norm_statement, "by_norm_title": by_norm_title}
    entries = raw.get("samples") if isinstance(raw, dict) else raw
    if not isinstance(entries, list):
        return {"by_id": by_id, "by_norm_statement": by_norm_statement, "by_norm_title": by_norm_title}
    catalog_by_id = {m.id: m for m in PUBLIC_SAMPLE_CATALOG}
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        sid = str(entry.get("id") or "").strip()
        meta = catalog_by_id.get(sid)
        if meta is None:
            continue
        env = entry.get("envelope")
        if not isinstance(env, dict):
            continue
        env_copy = deepcopy(env)
        prob_text = str(entry.get("problemText") or env_copy.get("problem_statement") or env_copy.get("description") or "").strip()
        if prob_text and not env_copy.get("problem_statement"):
            env_copy["problem_statement"] = prob_text
        digest = scene3d_content_digest(env_copy) or "none"
        revision = f"sample:{sid}:{digest}"
        title = str(env_copy.get("title") or "").strip()
        by_id[sid] = {
            "id": sid,
            "problemText": prob_text,
            "title": title,
            "envelope": env_copy,
            "digest": digest,
            "revision": revision,
            "step_count": meta.step_count if meta.step_count > 0 else count_scene_steps(env_copy),
        }
        norm_stmt = _norm_statement(prob_text)
        if norm_stmt and norm_stmt not in by_norm_statement:
            by_norm_statement[norm_stmt] = sid
        norm_title = _norm_statement(title)
        if norm_title and norm_title not in by_norm_title:
            by_norm_title[norm_title] = sid
    return {"by_id": by_id, "by_norm_statement": by_norm_statement, "by_norm_title": by_norm_title}


def load_canonical_public_sample(sample_id: str | None) -> dict[str, Any] | None:
    """Return a defensive copy of the canonical verified public sample entry, or None."""
    meta = resolve_public_sample(sample_id)
    if meta is None:
        return None
    rec = _load_canonical_public_samples_index()["by_id"].get(meta.id)
    if rec is None:
        return None
    return {
        "id": rec["id"],
        "problemText": rec["problemText"],
        "title": rec["title"],
        "envelope": deepcopy(rec["envelope"]),
        "digest": rec["digest"],
        "revision": rec["revision"],
        "step_count": rec["step_count"],
    }


def _parse_row_envelope(row: LearningHistoryEntry, envelope: dict[str, Any] | None = None) -> dict[str, Any]:
    if isinstance(envelope, dict):
        return envelope
    try:
        parsed = json.loads(row.envelope_json)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def resolve_history_public_sample_id(
    row: LearningHistoryEntry,
    envelope: dict[str, Any] | None = None,
) -> str | None:
    """Identify the canonical public sample ID for a history row (including legacy `h...` sample copies).

    Never misclassifies live learner submissions (`a...`/`s...`, explicit `original_input`, or envelopes
    carrying `route_d_simulation`/`dynamic_construction`).
    """
    if row.sample_id is not None:
        resolved = resolve_public_sample(row.sample_id)
        if resolved is not None:
            return resolved.id
    by_key = resolve_public_sample(row.history_key)
    if by_key is not None:
        return by_key.id
    if row.history_key in _PUBLIC_BY_HISTORY_ID and not (row.original_input or "").strip():
        return _PUBLIC_BY_HISTORY_ID[row.history_key]
    if (row.original_input or "").strip():
        return None
    if row.history_key.startswith(("a", "s")):
        return None
    env = _parse_row_envelope(row, envelope)
    if env.get("route_d_simulation") or env.get("dynamic_construction"):
        return None
    idx = _load_canonical_public_samples_index()
    for raw_stmt in (env.get("problem_statement"), env.get("description")):
        norm_stmt = _norm_statement(raw_stmt if isinstance(raw_stmt, str) else None)
        if norm_stmt and norm_stmt in idx["by_norm_statement"]:
            return idx["by_norm_statement"][norm_stmt]
    norm_title = _norm_statement(row.title or (env.get("title") if isinstance(env.get("title"), str) else None))
    if norm_title and norm_title in idx["by_norm_title"]:
        return idx["by_norm_title"][norm_title]
    return None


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
    """Compute refresh metadata (`cacheVersion`, `policyVersion`, `isOutdated`, `refreshEligible`, `protectedReason`, `sampleId`, `refreshKind`)."""
    row_cv = (row.cache_version or "").strip() or None
    row_pv = (row.policy_version or "").strip() or None
    parsed_env = _parse_row_envelope(row, envelope)
    resolved_sample_id = resolve_history_public_sample_id(row, parsed_env)

    if (row.domain or "geometry") != "geometry":
        is_outdated = (row_cv != current_cache_version) or (row_pv != current_policy_version)
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "sampleId": resolved_sample_id,
            "refreshKind": None,
            "isOutdated": is_outdated,
            "refreshEligible": False,
            "protectedReason": "NON_GEOMETRY",
        }
    if row.history_key in teacher_protected_keys:
        is_outdated = (row_cv != current_cache_version) or (row_pv != current_policy_version)
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "sampleId": resolved_sample_id,
            "refreshKind": None,
            "isOutdated": is_outdated,
            "refreshEligible": False,
            "protectedReason": "TEACHER_STEP_EDITS",
        }
    if resolved_sample_id is not None:
        canonical = load_canonical_public_sample(resolved_sample_id)
        if canonical is None:
            return {
                "cacheVersion": row_cv,
                "policyVersion": row_pv,
                "sampleId": resolved_sample_id,
                "refreshKind": None,
                "isOutdated": False,
                "refreshEligible": False,
                "protectedReason": "PUBLIC_SAMPLE",
            }
        stored_digest = scene3d_content_digest(parsed_env)
        sample_outdated = (stored_digest != canonical["digest"]) or (row_pv != canonical["revision"])
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "sampleId": resolved_sample_id,
            "refreshKind": "canonical_sample" if sample_outdated else None,
            "isOutdated": sample_outdated,
            "refreshEligible": sample_outdated,
            "protectedReason": None,
        }
    is_outdated = (row_cv != current_cache_version) or (row_pv != current_policy_version)
    prompt = _recoverable_prompt_for_row(row, parsed_env)
    if len(prompt) < _MIN_REFRESH_PROMPT_LEN:
        return {
            "cacheVersion": row_cv,
            "policyVersion": row_pv,
            "sampleId": None,
            "refreshKind": None,
            "isOutdated": is_outdated,
            "refreshEligible": False,
            "protectedReason": "MISSING_ORIGINAL_INPUT",
        }
    return {
        "cacheVersion": row_cv,
        "policyVersion": row_pv,
        "sampleId": None,
        "refreshKind": "live_pipeline" if is_outdated else None,
        "isOutdated": is_outdated,
        "refreshEligible": is_outdated,
        "protectedReason": None,
    }


def extract_prompt_for_refresh(row: LearningHistoryEntry) -> str:
    """Return the validated problem text to feed into the current pipeline on lazy refresh."""
    return _recoverable_prompt_for_row(row)


def solved_here_before(db: Session, prompt: str) -> bool:
    """Whether this server has itself solved exactly this problem, in this release or an older one.

    A refresh is free, and the history record and its versions come from the client, so they prove nothing: without
    this check a new problem sent as an "old record" would be analysed without counting a trial or the daily quota.
    `SimulationCache` keeps the rows of older releases, and only `/api/analyze` adds a problem to it.
    """
    # ponytail: unindexed text match; add a source-hash column if the cache grows past some 100k rows.
    return db.scalar(select(SimulationCache.id).where(SimulationCache.problem_text == prompt).limit(1)) is not None


def count_scene_steps(envelope: dict[str, Any]) -> int:
    """Count construction steps in a geometry envelope's active scene (`formation.steps` or `events`)."""
    sc = _active_scene3d_from_envelope(envelope)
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
    sc = _active_scene3d_from_envelope(env)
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
