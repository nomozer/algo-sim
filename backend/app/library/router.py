"""FastAPI router for authenticated Personal Library (`/api/library`)."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse

from app.accounts.router import Caller, _consume_auth_rate_limit, get_caller

from .service import (
    LibraryServiceError,
    delete_saved_simulation,
    delete_saved_simulation_by_source,
    get_saved_status,
    list_saved_simulations,
    open_saved_simulation,
    save_simulation,
)

router = APIRouter(prefix="/api/library", tags=["library"])

_NO_CACHE_LIBRARY_HEADERS = {
    "Cache-Control": "no-store, no-cache, must-revalidate",
    "Pragma": "no-cache",
    "X-Robots-Tag": "noindex, nofollow",
    "X-Content-Type-Options": "nosniff",
}

_SPOOFED_OWNER_KEYS: frozenset[str] = frozenset(
    {"ownerUserId", "owner_user_id", "ownerId", "owner_id", "userId", "user_id"}
)


def _json_response(status_code: int, content: dict[str, Any]) -> JSONResponse:
    return JSONResponse(status_code=status_code, content=content, headers=_NO_CACHE_LIBRARY_HEADERS)


@router.get("/saved")
def api_list_saved_simulations(
    limit: int = Query(default=100, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    q: str | None = Query(default=None, max_length=120),
    caller: Caller = Depends(get_caller),
):
    """List saved simulations belonging strictly to the authenticated caller."""
    user = caller.require_user()
    try:
        payload = list_saved_simulations(
            caller.db,
            user_id=user.id,
            limit=limit,
            offset=offset,
            query_text=q,
        )
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)


@router.get("/saved/status")
def api_get_saved_status(
    source_kind: str = Query(..., alias="sourceKind", min_length=1, max_length=24),
    source_ref: str = Query(..., alias="sourceRef", min_length=1, max_length=128),
    caller: Caller = Depends(get_caller),
):
    """Check whether the given simulation source is saved in caller's Personal Library."""
    user = caller.require_user()
    try:
        payload = get_saved_status(
            caller.db,
            user_id=user.id,
            source_kind=source_kind,
            source_ref=source_ref,
        )
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)


async def _read_save_body(request: Request) -> bytes:
    """Read raw request body on the event loop before entering sync worker threadpool."""
    return await request.body()


@router.post("/saved")
def api_save_simulation(
    request: Request,
    raw_bytes: bytes = Depends(_read_save_body),
    caller: Caller = Depends(get_caller),
):
    """Save a public sample, owned history simulation, or active shared simulation into Personal Library."""
    user = caller.require_user()
    _consume_auth_rate_limit("library_mutate", request, f"u:{user.id}")

    if len(raw_bytes) > 16_384:
        return _json_response(413, {"errorCode": "PAYLOAD_TOO_LARGE", "detail": "Yêu cầu quá lớn."})
    try:
        body = json.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return _json_response(400, {"errorCode": "INVALID_JSON", "detail": "Dữ liệu yêu cầu không hợp lệ."})
    if not isinstance(body, dict):
        return _json_response(422, {"errorCode": "INVALID_PAYLOAD", "detail": "Cấu trúc yêu cầu không hợp lệ."})

    for spoof_key in _SPOOFED_OWNER_KEYS:
        if spoof_key in body and body[spoof_key] is not None and str(body[spoof_key]).strip() != str(user.id):
            return _json_response(
                403,
                {
                    "errorCode": "OWNER_SPOOFING_REJECTED",
                    "detail": "Không được phép lưu mô phỏng dưới danh nghĩa tài khoản khác.",
                },
            )

    source_kind = body.get("sourceKind") if isinstance(body.get("sourceKind"), str) else ""
    source_ref = body.get("sourceRef") if isinstance(body.get("sourceRef"), str) else ""
    raw_step_count = body.get("stepCount")
    explicit_step_count = (
        raw_step_count
        if isinstance(raw_step_count, int)
        and not isinstance(raw_step_count, bool)
        and 1 <= raw_step_count <= 400
        else None
    )

    try:
        item, created = save_simulation(
            caller.db,
            user_id=user.id,
            source_kind=source_kind,
            source_ref=source_ref,
            step_count=explicit_step_count,
        )
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})

    return _json_response(
        201 if created else 200,
        {"item": item, "alreadySaved": not created},
    )


@router.get("/saved/{saved_id}/open")
def api_open_saved_simulation(saved_id: int, caller: Caller = Depends(get_caller)):
    """Open or resolve a saved simulation while re-verifying ownership & share revocation."""
    user = caller.require_user()
    try:
        payload = open_saved_simulation(caller.db, user_id=user.id, saved_id=saved_id)
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)


@router.delete("/saved/by-source")
def api_delete_saved_by_source(
    request: Request,
    source_kind: str = Query(..., alias="sourceKind", min_length=1, max_length=24),
    source_ref: str = Query(..., alias="sourceRef", min_length=1, max_length=128),
    caller: Caller = Depends(get_caller),
):
    """Unsave a simulation identified by `(sourceKind, sourceRef)`."""
    user = caller.require_user()
    _consume_auth_rate_limit("library_mutate", request, f"u:{user.id}")
    try:
        payload = delete_saved_simulation_by_source(
            caller.db,
            user_id=user.id,
            source_kind=source_kind,
            source_ref=source_ref,
        )
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)


@router.delete("/saved/{saved_id}")
def api_delete_saved_simulation(
    saved_id: int, request: Request, caller: Caller = Depends(get_caller)
):
    """Unsave a saved simulation by its ID."""
    user = caller.require_user()
    _consume_auth_rate_limit("library_mutate", request, f"u:{user.id}")
    try:
        payload = delete_saved_simulation(caller.db, user_id=user.id, saved_id=saved_id)
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)
