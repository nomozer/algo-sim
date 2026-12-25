"""FastAPI router for read-only simulation sharing (`/api/shares`)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app.accounts.policy import can_edit_construction_steps
from app.accounts.router import (
    Caller,
    _consume_auth_rate_limit,
    _get_user_meta_row,
    enforce_not_in_maintenance,
    depends_caller,
)

from .service import (
    create_or_get_active_share,
    get_owner_share_state,
    has_shared_simulations_table,
    list_owner_shares,
    read_public_share,
    revoke_share,
    sqlite_owner_share_lock,
)
from .snapshot import MAX_SHARE_SNAPSHOT_BYTES, SnapshotValidationError

router = APIRouter(prefix="/api/shares", tags=["sharing"])

_NO_CACHE_SHARE_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Pragma": "no-cache",
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
}

_SPOOFED_OWNER_KEYS: frozenset[str] = frozenset(
    {"ownerUserId", "owner_user_id", "ownerId", "owner_id", "userId", "user_id"}
)


def _json_response(status_code: int, content: dict[str, Any]) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=content, headers=_NO_CACHE_SHARE_HEADERS)


def _require_share_user(caller: Caller):
    try:
        return caller.require_user()
    except HTTPException as exc:
        merged_headers = {**(exc.headers or {}), **_NO_CACHE_SHARE_HEADERS}
        raise HTTPException(
            status_code=exc.status_code,
            detail=exc.detail,
            headers=merged_headers,
        ) from exc


@router.get("")
def api_list_owner_shares(
    request: Request,
    status: str = Query("all"),
    q: str | None = Query(None, max_length=120),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    caller: Caller = depends_caller(),
):
    """List authenticated owner's share links (active & revoked) for Personal Library management."""
    user = _require_share_user(caller)
    for spoof_key in _SPOOFED_OWNER_KEYS:
        if spoof_key in request.query_params:
            return _json_response(
                403,
                {
                    "errorCode": "OWNER_SPOOFING_REJECTED",
                    "detail": "Không được phép truy vấn danh sách chia sẻ của tài khoản khác.",
                },
            )
    if not has_shared_simulations_table(caller.db):
        return _json_response(
            503,
            {
                "errorCode": "SHARE_UNAVAILABLE",
                "detail": "Dịch vụ chia sẻ liên kết hiện chưa sẵn sàng trên cơ sở dữ liệu này.",
            },
        )
    try:
        payload = list_owner_shares(
            caller.db,
            owner_user_id=user.id,
            status=status,
            q=q,
            limit=limit,
            offset=offset,
        )
    except SnapshotValidationError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)


@router.get("/state")
def api_get_share_state(
    source_key: str = Query(..., alias="sourceKey", min_length=1, max_length=128),
    caller: Caller = depends_caller(),
):
    """Return owner's current sharing state for a simulation without auto-creating a share link."""
    user = _require_share_user(caller)
    try:
        state = get_owner_share_state(caller.db, owner_user_id=user.id, source_key=source_key)
    except SnapshotValidationError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, state)


async def _read_share_body(request: Request) -> bytes:
    """Read raw request body on the event loop before entering sync worker threadpool."""
    return await request.body()


@router.post("")
def api_create_share(
    request: Request,
    raw_bytes: bytes = Depends(_read_share_body),
    caller: Caller = depends_caller(),
):
    """Create or idempotently return an active read-only snapshot share link owned by the caller."""
    user = _require_share_user(caller)
    enforce_not_in_maintenance(caller.db, user)
    _consume_auth_rate_limit("share_mutate", request, f"u:{user.id}")
    if len(raw_bytes) > MAX_SHARE_SNAPSHOT_BYTES + 32_768:
        return _json_response(
            413,
            {
                "errorCode": "SNAPSHOT_TOO_LARGE",
                "detail": "Kích thước mô phỏng gửi lên vượt quá giới hạn chia sẻ.",
            },
        )
    try:
        body = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _json_response(
            400,
            {"errorCode": "INVALID_JSON", "detail": "Dữ liệu yêu cầu chia sẻ không hợp lệ."},
        )
    if not isinstance(body, dict):
        return _json_response(
            422,
            {"errorCode": "INVALID_PAYLOAD", "detail": "Cấu trúc yêu cầu chia sẻ không hợp lệ."},
        )

    for spoof_key in _SPOOFED_OWNER_KEYS:
        if spoof_key in body and body[spoof_key] is not None and str(body[spoof_key]).strip() != str(user.id):
            return _json_response(
                403,
                {
                    "errorCode": "OWNER_SPOOFING_REJECTED",
                    "detail": "Không được phép tạo liên kết chia sẻ dưới danh nghĩa tài khoản khác.",
                },
            )

    meta_row = _get_user_meta_row(caller.db, user.id)
    account_status = meta_row.status if meta_row is not None else "active"
    can_edit = can_edit_construction_steps(user.role, account_status=account_status)

    source_key = body.get("sourceKey") if isinstance(body.get("sourceKey"), str) else None
    source_history_key = (
        body.get("sourceHistoryKey") if isinstance(body.get("sourceHistoryKey"), str) else None
    )
    source_sample_id = (
        body.get("sourceSampleId") if isinstance(body.get("sourceSampleId"), str) else None
    )
    edit_session_id = (
        body.get("editSessionId") if isinstance(body.get("editSessionId"), str) else None
    )
    snapshot = body.get("snapshot") if isinstance(body.get("snapshot"), dict) else None

    try:
        with sqlite_owner_share_lock(caller.db, user.id):
            state, created = create_or_get_active_share(
                caller.db,
                owner_user_id=user.id,
                can_edit_steps=can_edit,
                source_key=source_key,
                source_history_key=source_history_key,
                source_sample_id=source_sample_id,
                edit_session_id=edit_session_id,
                snapshot=snapshot,
            )
            # Commit inside sqlite_owner_share_lock so concurrent SQLite owners observe the new row
            # before acquiring the Python lock (also commits cleanly before lock release on PG16).
            caller.db.commit()
    except SnapshotValidationError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})

    return _json_response(201 if created else 200, state)


@router.get("/{share_id}")
def api_read_public_share(share_id: str, request: Request, caller: Caller = depends_caller()):
    """Public read-only snapshot endpoint. Never returns PII, session data, or runs analyze."""
    # Readers are anonymous, so a whole class behind one school address may open the same link: per-address limit only.
    _consume_auth_rate_limit("share_read", request, None)
    status_kind, payload = read_public_share(caller.db, share_id=share_id)
    if status_kind == "active":
        return _json_response(200, payload)
    if status_kind == "revoked":
        return _json_response(410, payload)
    if status_kind in ("unsupported_schema", "invalid_snapshot"):
        return _json_response(422, payload)
    return _json_response(404, payload)


@router.delete("/{share_id}")
def api_revoke_share(share_id: str, request: Request, caller: Caller = depends_caller()):
    """Revoke an active share link (strictly limited to its authenticated owner)."""
    user = _require_share_user(caller)
    enforce_not_in_maintenance(caller.db, user)
    _consume_auth_rate_limit("share_mutate", request, f"u:{user.id}")
    status_kind, payload = revoke_share(caller.db, owner_user_id=user.id, share_id=share_id)
    if status_kind == "ok":
        return _json_response(200, payload)
    if status_kind == "unauthorized":
        return _json_response(401, {"errorCode": "SESSION_INVALID", "detail": payload["detail"]})
    if status_kind == "forbidden":
        return _json_response(403, {"errorCode": "SHARE_FORBIDDEN", "detail": payload["detail"]})
    return _json_response(404, {"errorCode": "SHARE_NOT_FOUND", **payload})
