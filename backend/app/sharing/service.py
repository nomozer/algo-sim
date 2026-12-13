"""Business service for creating, reading, and revoking immutable simulation shares."""

from __future__ import annotations

import contextlib
import json
import re
import secrets
import threading
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import and_, case, func, inspect as sa_inspect, or_, select
from sqlalchemy.orm import Session

from app.persistence.classroom_models import LearningHistoryEntry
from app.persistence.db import _now
from app.persistence.sharing_models import SharedSimulation

from .snapshot import (
    SHARE_SNAPSHOT_SCHEMA_VERSION,
    SUPPORTED_SHARE_SCHEMA_VERSIONS,
    SnapshotValidationError,
    build_and_validate_snapshot_for_user,
    normalize_source_key,
)

_SHARE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,80}$")
_VALID_OWNER_SHARE_STATUSES: frozenset[str] = frozenset({"all", "active", "revoked"})
_SQLITE_SHARE_LOCKS_GUARD = threading.Lock()
_SQLITE_SHARE_LOCKS: dict[int, threading.RLock] = {}


@contextlib.contextmanager
def sqlite_owner_share_lock(db: Session, owner_user_id: int):
    """Serialize per-owner share writes on SQLite where SELECT ... FOR UPDATE is absent."""
    bind = db.get_bind()
    if bind is None or bind.dialect.name != "sqlite":
        yield
        return
    with _SQLITE_SHARE_LOCKS_GUARD:
        lock = _SQLITE_SHARE_LOCKS.get(owner_user_id)
        if lock is None:
            lock = threading.RLock()
            _SQLITE_SHARE_LOCKS[owner_user_id] = lock
    with lock:
        yield


def has_shared_simulations_table(db: Session) -> bool:
    """Return True when `shared_simulations` table exists on the active bind (SQLite & PG16 safe)."""
    bind = db.get_bind()
    return bool(sa_inspect(bind).has_table("shared_simulations"))


def _iso_utc(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def generate_share_id() -> str:
    """Return a URL-safe CSPRNG token with 192 bits of entropy (no sequential IDs or dots)."""
    return secrets.token_urlsafe(24)


def _owner_state_dict(row: SharedSimulation | None, *, source_key: str) -> dict[str, Any]:
    if row is None or row.access_state != "public_link" or row.revoked_at is not None:
        return {
            "accessState": "private",
            "shareId": None,
            "shareUrlPath": None,
            "schemaVersion": SHARE_SNAPSHOT_SCHEMA_VERSION,
            "sourceKey": source_key,
            "createdAt": None,
            "revokedAt": None,
        }
    return {
        "accessState": "public_link",
        "shareId": row.share_id,
        "shareUrlPath": f"/s/{row.share_id}",
        "schemaVersion": row.schema_version,
        "sourceKey": row.source_key,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "revokedAt": None,
    }


def get_owner_share_state(db: Session, *, owner_user_id: int, source_key: str) -> dict[str, Any]:
    clean_key = normalize_source_key(source_key)
    row = db.execute(
        select(SharedSimulation)
        .where(
            SharedSimulation.owner_user_id == owner_user_id,
            SharedSimulation.source_key == clean_key,
            SharedSimulation.access_state == "public_link",
            SharedSimulation.revoked_at.is_(None),
        )
        .order_by(SharedSimulation.id.desc())
    ).scalars().first()
    return _owner_state_dict(row, source_key=clean_key)


def create_or_get_active_share(
    db: Session,
    *,
    owner_user_id: int,
    can_edit_steps: bool,
    source_key: str | None,
    source_history_key: str | None,
    source_sample_id: str | None,
    edit_session_id: str | None,
    snapshot: dict[str, Any] | None,
) -> tuple[dict[str, Any], bool]:
    from app.library.service import lock_user_for_library_mutation

    clean_key = normalize_source_key(
        source_key,
        fallback_history_key=source_history_key,
        fallback_sample_id=source_sample_id,
    )
    clean_hist = source_history_key.strip()[:80] if source_history_key and source_history_key.strip() else None
    clean_sample = source_sample_id.strip()[:80] if source_sample_id and source_sample_id.strip() else None

    with sqlite_owner_share_lock(db, owner_user_id):
        if not lock_user_for_library_mutation(db, owner_user_id):
            raise SnapshotValidationError(
                "SESSION_INVALID",
                "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.",
                status_code=401,
            )

        title, _canonical, snapshot_json, snapshot_sha256 = build_and_validate_snapshot_for_user(
            db,
            user_id=owner_user_id,
            can_edit_steps=can_edit_steps,
            source_history_key=clean_hist,
            source_sample_id=clean_sample,
            edit_session_id=edit_session_id,
            client_snapshot=snapshot,
        )

        # Reuse active share link only when sourceKey AND immutable snapshot content hash both match;
        # edited content (Revision 2) creates a distinct share_id while preserving Revision 1.
        existing = db.execute(
            select(SharedSimulation)
            .where(
                SharedSimulation.owner_user_id == owner_user_id,
                SharedSimulation.source_key == clean_key,
                SharedSimulation.snapshot_sha256 == snapshot_sha256,
                SharedSimulation.access_state == "public_link",
                SharedSimulation.revoked_at.is_(None),
            )
            .order_by(SharedSimulation.id.desc())
        ).scalars().first()
        if existing is not None:
            return _owner_state_dict(existing, source_key=clean_key), False

        row = SharedSimulation(
            share_id=generate_share_id(),
            owner_user_id=owner_user_id,
            source_key=clean_key,
            source_history_key=clean_hist,
            source_sample_id=clean_sample,
            schema_version=SHARE_SNAPSHOT_SCHEMA_VERSION,
            title=title,
            snapshot_json=snapshot_json,
            snapshot_sha256=snapshot_sha256,
            access_state="public_link",
            created_at=_now(),
            revoked_at=None,
        )
        db.add(row)
        db.flush()
        return _owner_state_dict(row, source_key=clean_key), True


def revoke_share(db: Session, *, owner_user_id: int, share_id: str) -> tuple[str, dict[str, Any]]:
    clean_id = (share_id or "").strip()
    if not _SHARE_ID_RE.fullmatch(clean_id):
        return "not_found", {"detail": "Không tìm thấy liên kết chia sẻ."}

    from app.library.service import lock_user_for_library_mutation, scrub_saved_references_for_revoked_shares

    if not lock_user_for_library_mutation(db, owner_user_id):
        return "unauthorized", {"detail": "Tài khoản hoặc phiên đăng nhập không còn hợp lệ."}
    stmt = select(SharedSimulation).where(SharedSimulation.share_id == clean_id)
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    row = db.execute(stmt).scalar_one_or_none()
    if row is None:
        return "not_found", {"detail": "Không tìm thấy liên kết chia sẻ."}
    if row.owner_user_id != owner_user_id:
        return "forbidden", {"detail": "Chỉ chủ sở hữu mô phỏng mới có quyền thu hồi liên kết này."}

    if row.access_state == "public_link" and row.revoked_at is None:
        row.access_state = "revoked"
        row.revoked_at = _now()
        row.snapshot_json = "{}"
        db.flush()
        scrub_saved_references_for_revoked_shares(db, [row.share_id])

    return "ok", {
        "ok": True,
        "accessState": "private",
        "shareId": None,
        "revokedShareId": row.share_id,
        "revokedAt": row.revoked_at.isoformat() if row.revoked_at else None,
        "sourceKey": row.source_key,
    }


def list_owner_shares(
    db: Session,
    *,
    owner_user_id: int,
    status: str = "all",
    q: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """List paginated sharing metadata strictly owned by `owner_user_id` without exposing raw snapshot blobs."""
    clean_status = (status or "all").strip().lower()
    if clean_status not in _VALID_OWNER_SHARE_STATUSES:
        raise SnapshotValidationError(
            "INVALID_SHARE_STATUS",
            "Trạng thái lọc liên kết chia sẻ không hợp lệ.",
            status_code=422,
        )
    clean_limit = max(1, min(200, int(limit)))
    clean_offset = max(0, int(offset))
    clean_q = (q or "").strip()[:120]

    active_expr = and_(
        SharedSimulation.access_state == "public_link",
        SharedSimulation.revoked_at.is_(None),
    )
    revoked_expr = or_(
        SharedSimulation.access_state != "public_link",
        SharedSimulation.revoked_at.is_not(None),
    )

    total_all, raw_active = db.execute(
        select(
            func.count(SharedSimulation.id),
            func.coalesce(func.sum(case((active_expr, 1), else_=0)), 0),
        ).where(SharedSimulation.owner_user_id == owner_user_id)
    ).one()
    total_all_i = int(total_all or 0)
    active_count = int(raw_active or 0)
    revoked_count = max(0, total_all_i - active_count)

    filtered = select(SharedSimulation).where(SharedSimulation.owner_user_id == owner_user_id)
    if clean_status == "active":
        filtered = filtered.where(active_expr)
    elif clean_status == "revoked":
        filtered = filtered.where(revoked_expr)
    if clean_q:
        filtered = filtered.where(SharedSimulation.title.ilike(f"%{clean_q}%"))

    total = int(
        db.execute(select(func.count()).select_from(filtered.subquery())).scalar_one() or 0
    )
    rows = (
        db.execute(
            filtered.order_by(
                case((active_expr, 0), else_=1),
                SharedSimulation.created_at.desc(),
                SharedSimulation.id.desc(),
            )
            .offset(clean_offset)
            .limit(clean_limit)
        )
        .scalars()
        .all()
    )

    from app.library.service import (
        _fallback_construction_step_count,
        _infer_solid_family,
        _valid_positive_steps,
    )

    def _effective_history_key(r: SharedSimulation) -> str | None:
        if r.source_history_key and r.source_history_key.strip():
            return r.source_history_key.strip()
        if isinstance(r.source_key, str) and r.source_key.startswith("history:"):
            rest = r.source_key[len("history:") :].strip()
            return rest or None
        return None

    hist_keys = {k for r in rows if (k := _effective_history_key(r)) is not None}
    hist_by_key: dict[str, LearningHistoryEntry] = {}
    if hist_keys and sa_inspect(db.get_bind()).has_table("learning_history_entries"):
        hist_rows = (
            db.execute(
                select(LearningHistoryEntry).where(
                    LearningHistoryEntry.user_id == owner_user_id,
                    LearningHistoryEntry.history_key.in_(sorted(hist_keys)),
                )
            )
            .scalars()
            .all()
        )
        hist_by_key = {h.history_key: h for h in hist_rows}

    items: list[dict[str, Any]] = []
    for r in rows:
        is_revoked = bool(r.revoked_at is not None or r.access_state != "public_link")
        eff_hist_key = _effective_history_key(r)
        if eff_hist_key is None:
            source_history_status = "not_applicable"
            source_history_exists = False
        else:
            h_row = hist_by_key.get(eff_hist_key)
            source_history_exists = h_row is not None and h_row.history_hidden_at is None
            source_history_status = "visible" if source_history_exists else "deleted"

        solid_family = _infer_solid_family(None, r.title)
        step_count = 0
        simulation_id = ""
        snippet: str | None = None

        if not is_revoked and r.snapshot_json:
            try:
                parsed = json.loads(r.snapshot_json)
            except (TypeError, ValueError):
                parsed = {}
            if isinstance(parsed, dict):
                scene_obj = parsed.get("scene3d") if isinstance(parsed.get("scene3d"), dict) else None
                inferred = _infer_solid_family(scene_obj, r.title)
                if inferred:
                    solid_family = inferred
                parsed_steps = _valid_positive_steps(parsed.get("stepCount"))
                step_count = parsed_steps if parsed_steps is not None else _fallback_construction_step_count(scene_obj)
                raw_sim_id = parsed.get("simulationId")
                if isinstance(raw_sim_id, str) and raw_sim_id.strip():
                    simulation_id = raw_sim_id.strip()[:80]
                raw_prob = parsed.get("problemStatement")
                if isinstance(raw_prob, str) and raw_prob.strip():
                    compact = " ".join(raw_prob.strip().split())
                    snippet = compact[:180] + ("…" if len(compact) > 180 else "")

        items.append(
            {
                "shareId": r.share_id,
                "shareUrlPath": None if is_revoked else f"/s/{r.share_id}",
                "schemaVersion": r.schema_version,
                "title": r.title,
                "problemStatementSnippet": snippet,
                "simulationId": simulation_id,
                "solidFamily": solid_family,
                "stepCount": step_count,
                "accessState": "revoked" if is_revoked else "public_link",
                "isRevoked": is_revoked,
                "sourceKey": r.source_key,
                "sourceHistoryKey": r.source_history_key,
                "sourceSampleId": r.source_sample_id,
                "sourceHistoryExists": source_history_exists,
                "sourceHistoryStatus": source_history_status,
                "createdAt": _iso_utc(r.created_at),
                "revokedAt": _iso_utc(r.revoked_at),
            }
        )

    return {
        "items": items,
        "total": total,
        "activeCount": active_count,
        "revokedCount": revoked_count,
        "limit": clean_limit,
        "offset": clean_offset,
        "hasMore": (clean_offset + len(items)) < total,
    }


def read_public_share(db: Session, *, share_id: str) -> tuple[str, dict[str, Any]]:
    clean_id = (share_id or "").strip()
    if not _SHARE_ID_RE.fullmatch(clean_id):
        return "not_found", {"errorCode": "SHARE_NOT_FOUND", "detail": "Liên kết chia sẻ không tồn tại."}

    stmt = select(SharedSimulation).where(SharedSimulation.share_id == clean_id)
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update(read=True)
    row = db.execute(stmt).scalar_one_or_none()
    if row is None:
        return "not_found", {"errorCode": "SHARE_NOT_FOUND", "detail": "Liên kết chia sẻ không tồn tại."}

    if row.access_state != "public_link" or row.revoked_at is not None:
        return "revoked", {
            "errorCode": "SHARE_REVOKED",
            "detail": "Liên kết chia sẻ này đã bị chủ sở hữu thu hồi.",
        }

    if row.schema_version not in SUPPORTED_SHARE_SCHEMA_VERSIONS:
        return "unsupported_schema", {
            "errorCode": "UNSUPPORTED_SNAPSHOT_SCHEMA",
            "schemaVersion": row.schema_version,
            "detail": "Phiên bản snapshot mô phỏng này chưa tương thích với trình xem hiện tại.",
        }

    try:
        parsed_snapshot = json.loads(row.snapshot_json)
    except (ValueError, TypeError):
        return "invalid_snapshot", {
            "errorCode": "INVALID_SHARE_SNAPSHOT",
            "detail": "Dữ liệu snapshot đã lưu không hợp lệ.",
        }

    if not isinstance(parsed_snapshot, dict) or not isinstance(parsed_snapshot.get("scene3d"), dict):
        return "invalid_snapshot", {
            "errorCode": "INVALID_SHARE_SNAPSHOT",
            "detail": "Dữ liệu snapshot đã lưu thiếu thông tin hình học 3D.",
        }

    from app.ai.response_projection import project_share_snapshot_for_student

    parsed_snapshot = project_share_snapshot_for_student(parsed_snapshot)

    # Public viewer payload: zero owner_user_id, email, history keys, or debug traces
    return "active", {
        "shareId": row.share_id,
        "schemaVersion": row.schema_version,
        "readOnly": True,
        "title": row.title,
        "createdAt": row.created_at.isoformat() if row.created_at else None,
        "snapshot": parsed_snapshot,
    }


def revoke_shares_for_source(db: Session, owner_user_id: int, source_history_key: str) -> int:
    clean_hist = (source_history_key or "").strip()
    if not clean_hist:
        return 0
    stmt = (
        select(SharedSimulation)
        .where(
            SharedSimulation.owner_user_id == owner_user_id,
            or_(
                SharedSimulation.source_history_key == clean_hist,
                SharedSimulation.source_key == f"history:{clean_hist}",
            ),
            SharedSimulation.access_state == "public_link",
        )
        .order_by(SharedSimulation.id.asc())
    )
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    rows = db.execute(stmt).scalars().all()
    if not rows:
        return 0
    from app.library.service import scrub_saved_references_for_revoked_shares

    now = _now()
    for r in rows:
        r.access_state = "revoked"
        r.revoked_at = now
        r.snapshot_json = "{}"
    db.flush()
    scrub_saved_references_for_revoked_shares(db, [r.share_id for r in rows])
    return len(rows)


def revoke_history_shares_for_user(db: Session, owner_user_id: int) -> int:
    stmt = (
        select(SharedSimulation)
        .where(
            SharedSimulation.owner_user_id == owner_user_id,
            SharedSimulation.source_history_key.is_not(None),
            SharedSimulation.access_state == "public_link",
        )
        .order_by(SharedSimulation.id.asc())
    )
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    rows = db.execute(stmt).scalars().all()
    if not rows:
        return 0
    from app.library.service import scrub_saved_references_for_revoked_shares

    now = _now()
    for r in rows:
        r.access_state = "revoked"
        r.revoked_at = now
        r.snapshot_json = "{}"
    db.flush()
    scrub_saved_references_for_revoked_shares(db, [r.share_id for r in rows])
    return len(rows)


def delete_shares_for_user(db: Session, owner_user_id: int) -> int:
    stmt = (
        select(SharedSimulation)
        .where(SharedSimulation.owner_user_id == owner_user_id)
        .order_by(SharedSimulation.id.asc())
    )
    if db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    rows = db.execute(stmt).scalars().all()
    if not rows:
        return 0
    from app.library.service import scrub_saved_references_for_revoked_shares

    # Scrub other users' saved snapshots pointing to this user's shares before deleting (DP-1 at rest).
    scrub_saved_references_for_revoked_shares(db, [r.share_id for r in rows])
    for r in rows:
        db.delete(r)
    db.flush()
    return len(rows)
