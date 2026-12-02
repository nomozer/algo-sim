"""FastAPI router for read-only simulation sharing (`/api/shares`)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app.accounts.policy import can_edit_construction_steps
from app.accounts.router import Caller, _consume_auth_rate_limit, _get_user_meta_row, get_caller

from .service import (
    create_or_get_active_share,
    get_owner_share_state,
    read_public_share,
    revoke_share,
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


@router.get("/state")
def api_get_share_state(
    source_key: str = Query(..., alias="sourceKey", min_length=1, max_length=128),
    caller: Caller = Depends(get_caller),
):
    """Return owner's current sharing state for a simulation without auto-creating a share link."""
    user = caller.require_user()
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
    caller: Caller = Depends(get_caller),
):
    """Create or idempotently return an active read-only snapshot share link owned by the caller."""
    user = caller.require_user()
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
    except SnapshotValidationError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})

    return _json_response(201 if created else 200, state)


@router.get("/{share_id}")
def api_read_public_share(share_id: str, request: Request, caller: Caller = Depends(get_caller)):
    """Public read-only snapshot endpoint. Never returns PII, session data, or runs analyze."""
    _consume_auth_rate_limit("share_read", request, "public")
    status_kind, payload = read_public_share(caller.db, share_id=share_id)
    if status_kind == "active":
        return _json_response(200, payload)
    if status_kind == "revoked":
        return _json_response(410, payload)
    if status_kind in ("unsupported_schema", "invalid_snapshot"):
        return _json_response(422, payload)
    return _json_response(404, payload)


@router.delete("/{share_id}")
def api_revoke_share(share_id: str, request: Request, caller: Caller = Depends(get_caller)):
    """Revoke an active share link (strictly limited to its authenticated owner)."""
    user = caller.require_user()
    _consume_auth_rate_limit("share_mutate", request, f"u:{user.id}")
    status_kind, payload = revoke_share(caller.db, owner_user_id=user.id, share_id=share_id)
    if status_kind == "ok":
        return _json_response(200, payload)
    if status_kind == "unauthorized":
        raise HTTPException(401, detail=payload["detail"])
    if status_kind == "forbidden":
        raise HTTPException(403, detail=payload["detail"])
    return _json_response(404, payload)
