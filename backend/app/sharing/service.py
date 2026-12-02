"""Business service for creating, reading, and revoking immutable simulation shares."""

from __future__ import annotations

import json
import re
import secrets
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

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

    if not lock_user_for_library_mutation(db, owner_user_id):
        raise SnapshotValidationError(
            "SESSION_INVALID",
            "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.",
            status_code=401,
        )
    clean_key = normalize_source_key(
        source_key,
        fallback_history_key=source_history_key,
        fallback_sample_id=source_sample_id,
    )
    clean_hist = source_history_key.strip()[:80] if source_history_key and source_history_key.strip() else None
    clean_sample = source_sample_id.strip()[:80] if source_sample_id and source_sample_id.strip() else None

    existing = db.execute(
        select(SharedSimulation)
        .where(
            SharedSimulation.owner_user_id == owner_user_id,
            SharedSimulation.source_key == clean_key,
            SharedSimulation.access_state == "public_link",
            SharedSimulation.revoked_at.is_(None),
        )
        .order_by(SharedSimulation.id.desc())
    ).scalars().first()
    if existing is not None:
        return _owner_state_dict(existing, source_key=clean_key), False

    title, _canonical, snapshot_json, snapshot_sha256 = build_and_validate_snapshot_for_user(
        db,
        user_id=owner_user_id,
        can_edit_steps=can_edit_steps,
        source_history_key=clean_hist,
        source_sample_id=clean_sample,
        edit_session_id=edit_session_id,
        client_snapshot=snapshot,
    )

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
