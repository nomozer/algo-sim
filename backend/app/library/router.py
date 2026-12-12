"""FastAPI router for authenticated Personal Library (`/api/library`)."""

from __future__ import annotations

import json
import threading
import time
from collections import deque
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse

from app.accounts.router import (
    Caller,
    _client_ip,
    _consume_auth_rate_limit,
    enforce_not_in_maintenance,
    get_caller,
)

from .service import (
    MAX_ILLUSTRATION_BATCH_IDS,
    LibraryServiceError,
    delete_saved_simulation,
    delete_saved_simulation_by_source,
    get_saved_illustration_batch,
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

_BATCH_RATE_LOCK = threading.Lock()
_BATCH_RATE_BUCKETS: dict[tuple[str, int], deque[float]] = {}
_BATCH_RATE_LIMIT = 60
_BATCH_RATE_WINDOW_S = 60.0
_BATCH_MAX_BODY_BYTES = 4096


def _consume_illustration_batch_rate_limit(request: Request | None, user_id: int) -> None:
    ip = _client_ip(request)
    now = time.monotonic()
    cutoff = now - _BATCH_RATE_WINDOW_S
    key = (ip, user_id)
    with _BATCH_RATE_LOCK:
        if len(_BATCH_RATE_BUCKETS) > 1024:
            stale = [k for k, dq in _BATCH_RATE_BUCKETS.items() if not dq or dq[-1] <= cutoff]
            for k in stale:
                _BATCH_RATE_BUCKETS.pop(k, None)
        dq = _BATCH_RATE_BUCKETS.setdefault(key, deque())
        while dq and dq[0] <= cutoff:
            dq.popleft()
        if len(dq) >= _BATCH_RATE_LIMIT:
            raise HTTPException(
                status_code=429,
                detail="Bạn thao tác quá nhanh. Vui lòng thử lại sau ít giây.",
                headers={"Retry-After": "10", **_NO_CACHE_LIBRARY_HEADERS},
            )
        dq.append(now)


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
    enforce_not_in_maintenance(caller.db, user)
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
    from app.ai.response_projection import resolve_audience_for_user

    audience = resolve_audience_for_user(caller.db, user)
    try:
        payload = open_saved_simulation(caller.db, user_id=user.id, saved_id=saved_id, audience=audience)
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
    enforce_not_in_maintenance(caller.db, user)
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
    enforce_not_in_maintenance(caller.db, user)
    _consume_auth_rate_limit("library_mutate", request, f"u:{user.id}")
    try:
        payload = delete_saved_simulation(caller.db, user_id=user.id, saved_id=saved_id)
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)


@router.post("/saved/illustrations")
def api_get_saved_illustrations_batch(
    request: Request,
    raw_bytes: bytes = Depends(_read_save_body),
    caller: Caller = Depends(get_caller),
):
    """Fetch bounded Scene3D payloads for a batch of owned Personal Library cards."""
    user = caller.require_user()
    _consume_illustration_batch_rate_limit(request, user.id)

    if len(raw_bytes) > _BATCH_MAX_BODY_BYTES:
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
                    "detail": "Không được phép truy xuất thư viện dưới danh nghĩa tài khoản khác.",
                },
            )

    raw_ids = body.get("savedIds")
    if (
        not isinstance(raw_ids, list)
        or len(raw_ids) == 0
        or len(raw_ids) > MAX_ILLUSTRATION_BATCH_IDS
        or any(not isinstance(sid, int) or isinstance(sid, bool) or sid <= 0 for sid in raw_ids)
    ):
        return _json_response(
            422,
            {
                "errorCode": "INVALID_BATCH_REQUEST",
                "detail": f"Danh sách mã mô phỏng phải chứa từ 1 đến {MAX_ILLUSTRATION_BATCH_IDS} số nguyên dương.",
            },
        )

    from app.ai.response_projection import resolve_audience_for_user

    audience = resolve_audience_for_user(caller.db, user)
    try:
        payload = get_saved_illustration_batch(
            caller.db,
            user_id=user.id,
            saved_ids=raw_ids,
            audience=audience,
        )
    except LibraryServiceError as exc:
        return _json_response(exc.status_code, {"errorCode": exc.code, "detail": exc.message})
    return _json_response(200, payload)
