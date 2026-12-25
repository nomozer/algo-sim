"""HTTP cho tài khoản / lớp học / bài thực hành.

Router MỎNG có chủ đích: nó dịch HTTP ↔ miền và không chứa luật. Mọi phán quyết
quyền nằm ở `policy.py` (hàm thuần, test được không cần FastAPI); mọi truy vấn
nằm ở `service.py`.

Ba luật xuyên suốt file này:

1. **Vai trò do server sở hữu.** Không handler nào đọc `role` từ body để quyết
   quyền — nó đọc từ `User.role` tra bằng token phiên.
2. **Từ chối là 403/404 có chữ tiếng Việt**, không phải im lặng trả rỗng.
3. **Không rò dữ liệu ngoài lớp.** Giáo viên chỉ thấy lớp mình sở hữu; học sinh
   chỉ thấy lớp mình đã vào (`§23`).
"""

from __future__ import annotations

import contextlib
import csv
import hashlib
import io
import ipaddress
import json
import os
import re
import secrets
import threading
import time
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator
import logging
import uuid
from dataclasses import dataclass

from sqlalchemy import case, delete, func, inspect as sa_inspect, literal, select, text, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from ..branding import brand_export_filename
from ..persistence.classroom_models import (
    AdminAnalysisTelemetry,
    AdminAuditLogEntry,
    AdminNotificationState,
    AnalysisUsageLedger,
    AdminSystemSetting,
    AuthSession,
    AuthToken,
    EmailVerification,
    LearningHistoryEntry,
    User,
    UserAccountMeta,
)
from ..persistence.db import Base, SessionLocal, SimulationCache, _now, db_dialect, sqlite_owns_schema
from .passwords import MAX_PASSWORD_LENGTH, WeakPasswordError, check_password_policy, verify_password
from .. import idempotency
from . import email_templates, mailer, policy, tokens
from .policy import (
    Role,
    RoleEscalationError,
    entitlement_for,
    resolve_signup_role,
)
from . import service

router = APIRouter(prefix="/api", tags=["accounts"])

#: Cookie phiên. `httponly` để JavaScript của trang không đọc được (giảm hậu quả
#: khi có XSS); `samesite=lax` chặn CSRF cho mọi request đổi trạng thái đến từ
#: site khác mà vẫn cho điều hướng thường hoạt động.
_COOKIE_KW = {"httponly": True, "samesite": "lax", "path": "/"}

_AUTH_RATE_LOCK = threading.Lock()
_AUTH_RATE_BUCKETS: dict[tuple[str, str, str], deque[float]] = {}
_AUTH_RATE_MAX_BUCKETS = 4096


def _trust_proxy_headers() -> bool:
    return os.getenv("TRUST_PROXY_HEADERS", "").strip().lower() in ("1", "true", "yes")


def _trusted_proxy_networks() -> tuple[list[ipaddress.IPv4Network | ipaddress.IPv6Network], bool]:
    raw = os.getenv("UVICORN_FORWARDED_ALLOW_IPS", "127.0.0.1").strip()
    if not raw:
        return [ipaddress.ip_network("127.0.0.1/32")], False
    tokens = [part.strip() for part in raw.split(",") if part.strip()]
    if "*" in tokens:
        return [], True
    nets: list[ipaddress.IPv4Network | ipaddress.IPv6Network] = []
    for tok in tokens:
        candidate = tok.strip("[]")
        try:
            nets.append(ipaddress.ip_network(candidate, strict=False))
        except ValueError:
            continue
    return (nets or [ipaddress.ip_network("127.0.0.1/32")]), False


def _ip_in_trusted_proxies(ip_str: str) -> bool:
    nets, allow_all = _trusted_proxy_networks()
    if allow_all:
        return True
    try:
        addr = ipaddress.ip_address(ip_str.strip().strip("[]"))
    except ValueError:
        return False
    return any(addr in net for net in nets)


def _peer_is_trusted_proxy(request: Request | None) -> bool:
    if not _trust_proxy_headers() or request is None:
        return False
    if request.client is None or not request.client.host:
        return False
    return _ip_in_trusted_proxies(str(request.client.host))


def _client_ip(request: Request | None) -> str:
    if request is None:
        return "unknown"
    if _peer_is_trusted_proxy(request):
        xff = request.headers.get("x-forwarded-for", "").strip()
        if xff:
            nets, allow_all = _trusted_proxy_networks()
            valid_hops: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
            for raw_hop in xff.split(","):
                hop = raw_hop.strip().strip("[]")
                if not hop:
                    continue
                try:
                    valid_hops.append(ipaddress.ip_address(hop))
                except ValueError:
                    continue
            if valid_hops:
                if not allow_all:
                    for addr in reversed(valid_hops):
                        if not any(addr in net for net in nets):
                            return str(addr)[:64]
                return str(valid_hops[0])[:64]
    if request.client is not None and request.client.host:
        return str(request.client.host)[:64]
    return "unknown"


def _cookie_settings(request: Request | None = None, *, secure: bool | None = None) -> dict[str, Any]:
    raw_samesite = os.getenv("COOKIE_SAMESITE", "lax").strip().lower()
    samesite = raw_samesite if raw_samesite in ("lax", "strict", "none") else "lax"
    if secure is not None:
        is_secure = bool(secure)
    else:
        raw_secure = os.getenv("COOKIE_SECURE", "").strip().lower()
        if raw_secure in ("1", "true", "yes"):
            is_secure = True
        elif raw_secure in ("0", "false", "no"):
            is_secure = False
        else:
            pub = mailer.public_app_url() or ""
            proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip().lower() if _peer_is_trusted_proxy(request) else ""
            req_https = request is not None and (
                request.url.scheme == "https"
                or str(request.scope.get("scheme") or "").lower() == "https"
            )
            is_secure = pub.startswith("https://") or proto == "https" or req_https
    if samesite == "none":
        is_secure = True
    return {"httponly": True, "samesite": samesite, "secure": is_secure, "path": "/"}


#: Giới hạn tốc độ xác thực lưu trong bộ nhớ tiến trình (per-worker; đặt lại khi restart).
#: Phù hợp mô hình VPS 1 worker uvicorn; nếu mở rộng nhiều worker cần lớp limit ở Nginx/store dùng chung.
def _auth_rate_config() -> tuple[int, float]:
    raw_max = os.getenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "15").strip()
    raw_win = os.getenv("AUTH_RATE_LIMIT_WINDOW_SECONDS", "60").strip()
    try:
        max_attempts = max(0, int(raw_max))
    except ValueError:
        max_attempts = 15
    try:
        window_s = max(1.0, float(raw_win))
    except ValueError:
        window_s = 60.0
    return max_attempts, window_s


def _auth_ip_max_attempts(max_attempts: int) -> int:
    raw_ip_max = os.getenv("AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS", "240").strip()
    try:
        ip_max = max(1, int(raw_ip_max))
    except ValueError:
        ip_max = 240
    return max(max_attempts * 4, ip_max)


def _scoped_ip_max_attempts(env_name: str, default: int, max_attempts: int, base_ip_max: int) -> int:
    raw = os.getenv(env_name, "").strip()
    try:
        cap = max(1, int(raw)) if raw else default
    except ValueError:
        cap = default
    return min(base_ip_max, max(max_attempts, cap))


def _consume_auth_rate_limit(action: str, request: Request | None, identifier: str | None = "") -> None:
    """``identifier=None``: nobody to single out, only the per-address limit applies."""
    max_attempts, window_s = _auth_rate_config()
    if max_attempts <= 0:
        return
    ip = _client_ip(request)
    ident_hash = hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()[:16] if identifier else "_"
    now = time.monotonic()
    cutoff = now - window_s
    base_ip_max = _auth_ip_max_attempts(max_attempts)
    if action == "register":
        ip_limit = _scoped_ip_max_attempts("AUTH_REGISTER_IP_MAX_ATTEMPTS", 40, max_attempts, base_ip_max)
    elif action == "forgot_password":
        ip_limit = _scoped_ip_max_attempts("AUTH_RECOVERY_IP_MAX_ATTEMPTS", 20, max_attempts, base_ip_max)
    else:
        ip_limit = base_ip_max
    keys_and_limits = [((f"{action}:ip", ip, "*"), ip_limit)]
    if identifier is not None:
        keys_and_limits.insert(0, ((action, ip, ident_hash), max_attempts))
    with _AUTH_RATE_LOCK:
        if len(_AUTH_RATE_BUCKETS) >= _AUTH_RATE_MAX_BUCKETS:
            stale = [k for k, dq in _AUTH_RATE_BUCKETS.items() if not dq or dq[-1] <= cutoff]
            for k in stale:
                _AUTH_RATE_BUCKETS.pop(k, None)
            if len(_AUTH_RATE_BUCKETS) >= _AUTH_RATE_MAX_BUCKETS:
                excess = len(_AUTH_RATE_BUCKETS) - _AUTH_RATE_MAX_BUCKETS + len(keys_and_limits)
                oldest = sorted(
                    _AUTH_RATE_BUCKETS.items(),
                    key=lambda item: item[1][-1] if item[1] else 0.0,
                )[:max(0, excess)]
                for k, _ in oldest:
                    _AUTH_RATE_BUCKETS.pop(k, None)
        for bucket_key, limit in keys_and_limits:
            dq = _AUTH_RATE_BUCKETS.setdefault(bucket_key, deque())
            while dq and dq[0] <= cutoff:
                dq.popleft()
            if len(dq) >= limit:
                retry_after = max(1, int(window_s - (now - dq[0])) + 1)
                raise HTTPException(
                    status_code=429,
                    detail="Bạn thao tác quá nhanh. Vui lòng chờ một lát rồi thử lại.",
                    headers={"Retry-After": str(retry_after)},
                )
        for bucket_key, _ in keys_and_limits:
            _AUTH_RATE_BUCKETS[bucket_key].append(now)


def _clear_auth_rate_limit(action: str, request: Request | None, identifier: str = "") -> None:
    ip = _client_ip(request)
    ident_hash = hashlib.sha256(identifier.strip().lower().encode("utf-8")).hexdigest()[:16] if identifier else "_"
    with _AUTH_RATE_LOCK:
        _AUTH_RATE_BUCKETS.pop((action, ip, ident_hash), None)
        # Đăng nhập thành công không tiêu tốn ngân sách thất bại chung IP (tránh khóa nhầm cả lớp dùng chung NAT trường học).
        ip_dq = _AUTH_RATE_BUCKETS.get((f"{action}:ip", ip, "*"))
        if ip_dq:
            ip_dq.pop()

#: Giá trị cấu hình hệ thống mặc định (nguồn chân lý thực tế nằm tại bảng `admin_system_settings`).
_DEFAULT_SYSTEM_SETTINGS: dict[str, Any] = {
    "studentDailyLimit": 15,
    "teacherDailyLimit": 80,
    "studentTokenLimit": 45000,
    "teacherTokenLimit": 240000,
    "studentRpmLimit": 4,
    "teacherRpmLimit": 10,
    "monthlyBudgetVnd": 3000000,
    "vndBudgetRaw": "3.000.000",
    "autoCutoffEnabled": True,
    "budgetCapMode": "chặn yêu cầu mới & thông báo Quản trị viên",
    "guestTrialLimit": policy.GUEST_TRIAL_LIMIT,
    "teacherVerifyMode": "cần Quản trị viên duyệt trước khi kích hoạt",
    "maintenanceMode": False,
    "allowNewRegistrations": True,
    "updatedAt": None,
}
_ALLOWED_TEACHER_VERIFY_MODES: frozenset[str] = frozenset(
    {"cần Quản trị viên duyệt trước khi kích hoạt"}
)


def effective_guest_trial_limit(db) -> int:
    """Trả giới hạn lượt thử của khách đang áp dụng: ưu tiên cấu hình Admin đã lưu, mặc định policy.GUEST_TRIAL_LIMIT."""
    default_limit = max(0, int(policy.GUEST_TRIAL_LIMIT))
    if db is None:
        return default_limit
    _ensure_admin_tables(db)
    row = db.get(AdminSystemSetting, "global")
    if row is not None and row.value_json:
        try:
            stored = json.loads(row.value_json)
        except Exception:
            stored = None
        if isinstance(stored, dict) and "guestTrialLimit" in stored:
            raw = stored["guestTrialLimit"]
            if isinstance(raw, int) and not isinstance(raw, bool) and 0 <= raw <= 20:
                return int(raw)
    return default_limit
#: Giữ biến mức module để tương thích ngược với fixture kiểm thử cũ; trạng thái thật nằm trong SQLite.
_USER_EXTRA_META: dict[int, dict[str, Any]] = {}
_SYSTEM_SETTINGS: dict[str, Any] = dict(_DEFAULT_SYSTEM_SETTINGS)
_ADMIN_AUDIT_LOGS: list[dict[str, Any]] = []
_ENSURED_ENGINE_IDS: set[int] = set()


def _utc_today_str(now_dt: datetime | None = None) -> str:
    dt = now_dt or datetime.now(timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d")


def _ensure_admin_tables(db) -> None:
    """Đảm bảo 4 bảng quản trị bền vững tồn tại trên cả SQLite có sẵn mà không cần migration phá hủy."""
    if db is None:
        return
    bind = db.get_bind()
    if bind is None:
        return
    bind_key = id(bind)
    if bind_key in _ENSURED_ENGINE_IDS:
        return
    # Trên PostgreSQL schema thuộc về Alembic migrations; CHỈ SQLite mới tự tạo bảng cục bộ.
    if sqlite_owns_schema(bind):
        Base.metadata.create_all(
            bind=bind,
            tables=[
                UserAccountMeta.__table__,
                AdminSystemSetting.__table__,
                AdminAuditLogEntry.__table__,
                AdminNotificationState.__table__,
                AdminAnalysisTelemetry.__table__,
                AnalysisUsageLedger.__table__,
                AuthToken.__table__,
                EmailVerification.__table__,
            ],
            checkfirst=True,
        )
    _ENSURED_ENGINE_IDS.add(bind_key)


def _load_system_settings(db) -> dict[str, Any]:
    out = dict(_DEFAULT_SYSTEM_SETTINGS)
    if db is None:
        return out
    _ensure_admin_tables(db)
    row = db.get(AdminSystemSetting, "global")
    if row is not None and row.value_json:
        try:
            stored = json.loads(row.value_json)
            if isinstance(stored, dict):
                out.update(stored)
        except Exception:
            pass
    return out


def enforce_not_in_maintenance(
    db,
    user: User | None = None,
    *,
    settings: dict[str, Any] | None = None,
) -> None:
    """Fail-closed khi hệ thống đang trong chế độ bảo trì (Admin được miễn trừ — F-09)."""
    eff = settings if settings is not None else _load_system_settings(db)
    if bool(eff.get("maintenanceMode")) and (user is None or getattr(user, "role", None) != "admin"):
        raise HTTPException(
            503,
            "Hệ thống đang trong chế độ bảo trì. Vui lòng thử lại sau.",
            headers={"Cache-Control": "no-store", "Retry-After": "60", "X-Axo-Error-Code": "MAINTENANCE_MODE"},
        )


def _save_system_settings(db, payload: dict[str, Any]) -> dict[str, Any]:
    _ensure_admin_tables(db)
    merged = dict(_DEFAULT_SYSTEM_SETTINGS)
    merged.update(payload)
    now_dt = datetime.now(timezone.utc)
    raw_json = json.dumps(merged, ensure_ascii=False)
    row = db.get(AdminSystemSetting, "global")
    if row is None:
        row = AdminSystemSetting(key="global", value_json=raw_json, updated_at=now_dt)
        db.add(row)
    else:
        row.value_json = raw_json
        row.updated_at = now_dt
    db.flush()
    _SYSTEM_SETTINGS.clear()
    _SYSTEM_SETTINGS.update(merged)
    return dict(merged)


def _audit_row_to_dict(row: AdminAuditLogEntry) -> dict[str, Any]:
    return {
        "id": row.audit_key,
        "timestamp": row.timestamp_display,
        "timeTs": int(row.time_ts),
        "actor": row.actor,
        "action": row.action,
        "target": row.target,
        "detail": row.detail,
        "severity": row.severity,
    }


def _record_audit_log(
    db,
    *,
    actor: str,
    action: str,
    target: str,
    detail: str,
    severity: str = "info",
) -> dict[str, Any]:
    _ensure_admin_tables(db)
    now_dt = datetime.now(timezone.utc)
    now_str = now_dt.strftime("%d/%m/%Y · %H:%M")
    existing_count = int(
        db.execute(select(func.count(AdminAuditLogEntry.id))).scalar_one() or 0
    )
    seq = existing_count + 1
    audit_key = f"audit-{seq}-{int(now_dt.timestamp())}"
    time_ts = int(now_dt.timestamp())
    entry = AdminAuditLogEntry(
        audit_key=audit_key,
        timestamp_display=now_str,
        time_ts=time_ts,
        actor=actor[:200],
        action=action[:160],
        target=target[:200],
        detail=detail,
        severity=severity[:32],
        created_at=now_dt,
    )
    db.add(entry)
    db.flush()
    payload = _audit_row_to_dict(entry)
    _ADMIN_AUDIT_LOGS.insert(0, payload)
    if len(_ADMIN_AUDIT_LOGS) > 200:
        del _ADMIN_AUDIT_LOGS[200:]
    return payload


def _list_audit_logs(db) -> list[dict[str, Any]]:
    _ensure_admin_tables(db)
    rows = (
        db.execute(
            select(AdminAuditLogEntry).order_by(
                AdminAuditLogEntry.time_ts.desc(), AdminAuditLogEntry.id.desc()
            )
        )
        .scalars()
        .all()
    )
    return [_audit_row_to_dict(r) for r in rows]


# ── PHỤ THUỘC ────────────────────────────────────────────────────────────────

class Caller:
    """Ai đang gọi. `user is None` ⇒ khách."""

    def __init__(self, db, auth: AuthSession, user: User | None):
        self.db = db
        self.auth = auth
        self.user = user

    @property
    def role(self) -> Role | None:
        if not self.user:
            return None
        try:
            return Role(self.user.role)
        except ValueError:
            return None

    @property
    def user_id(self) -> int | None:
        return self.user.id if self.user else None

    def require_user(self, *, allow_must_change_password: bool = False) -> User:
        if self.user is None:
            raise HTTPException(401, "Em cần đăng nhập để dùng chức năng này.")
        if not allow_must_change_password and bool(getattr(self.user, "must_change_password", False)):
            raise HTTPException(
                403,
                "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
                headers={"X-Axo-Error-Code": "PASSWORD_CHANGE_REQUIRED"},
            )
        return self.user

    def require_role(self, role: Role) -> User:
        user = self.require_user()
        if self.role is not role:
            # Câu chữ nói ĐÚNG việc bị chặn, không nói "bạn là ai" — không rò vai trò.
            raise HTTPException(403, "Tài khoản của bạn không có quyền thực hiện việc này.")
        return user

    def require_admin(self) -> User:
        user = self.require_user()
        if user.role != "admin":
            raise HTTPException(403, "Tài khoản của bạn không có quyền quản trị hệ thống.")
        return user


def get_caller(algosim_session: str | None = Cookie(default=None)):
    """Mở transaction + giải danh tính. Dùng làm dependency cho mọi endpoint.

    Phiên KHÔNG tự sinh ở đây: tạo phiên là việc của endpoint có `Response` để
    đặt cookie. Không có phiên ⇒ khách với 0 lượt đã dùng.
    """
    db = SessionLocal()
    try:
        _ensure_admin_tables(db)
        auth = service.load_session(db, algosim_session)
        user = db.get(User, auth.user_id) if (auth and auth.user_id) else None
        if user is not None:
            meta_row = _get_user_meta_row(db, user.id)
            if meta_row is not None and meta_row.status in ("suspended", "pending_activation"):
                user = None
        yield Caller(db, auth, user)
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def depends_caller() -> Any:
    """Canonical FastAPI dependency for `get_caller` with `scope="function"`.

    FastAPI >= 0.121 defaults `yield` dependencies to `scope="request"`, which executes
    post-`yield` `db.commit()` AFTER Uvicorn has already transmitted the HTTP response.
    Enforcing `scope="function"` ensures `get_caller()` commits (or rolls back and returns
    an error) strictly BEFORE response headers/body are sent to the client.
    """
    return Depends(get_caller, scope="function")


def _revoke_user_sessions(db, user_id: int) -> None:
    """Thu hồi ngay mọi phiên đăng nhập đang mở của tài khoản (kèm cache idempotency)."""
    db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))
    db.flush()
    idempotency.invalidate_user(user_id)


def _ensure_session(
    db, auth: AuthSession | None, response: Response, *, request: Request | None = None
) -> AuthSession:
    """Có phiên thì dùng lại, chưa có thì mở và đặt cookie."""
    if auth is not None:
        return auth
    fresh = service.new_session(db)
    set_session_cookie(response, fresh.token, request=request)
    return fresh


def set_session_cookie(
    response,
    token: str,
    *,
    request: Request | None = None,
    secure: bool | None = None,
) -> None:
    """The one place a session cookie is written (httponly, samesite=lax, server-issued opaque token)."""
    response.set_cookie(
        service.SESSION_COOKIE,
        token,
        max_age=int(service.SESSION_TTL.total_seconds()),
        **_cookie_settings(request, secure=secure),
    )


#: No valid session ⇒ provider work is refused; the caller issues a fresh guest session so the client's retry counts.
SESSION_REQUIRED: tuple[int, dict[str, Any]] = (401, {
    "error": "Phiên làm việc chưa sẵn sàng. Hệ thống vừa mở phiên mới — hãy gửi lại.",
    "reason_code": "session_required",
})


def issue_guest_session(db) -> str:
    """Open a guest session server-side (never from a client-supplied identity) and return its token."""
    return service.new_session(db).token


def _get_user_meta_row(db, user_id: int) -> UserAccountMeta | None:
    if db is None:
        return None
    _ensure_admin_tables(db)
    return db.execute(
        select(UserAccountMeta).where(UserAccountMeta.user_id == user_id)
    ).scalar_one_or_none()


def _ensure_user_meta_row(db, user_id: int) -> UserAccountMeta:
    _ensure_admin_tables(db)
    row = _get_user_meta_row(db, user_id)
    if row is None:
        row = UserAccountMeta(
            user_id=user_id,
            subject="Toán Hình học không gian",
            usage_date=_utc_today_str(),
        )
        db.add(row)
        db.flush()
    return row


_UNSET: Any = object()

#: Tập giá trị `activation_invite_status` cho biết tài khoản là tài khoản nhập/chờ kích hoạt
#: chưa hoàn tất kích hoạt lần đầu (tách biệt hoàn toàn với tài khoản hoạt động có `must_change_password=True`).
_PENDING_ACTIVATION_INVITE_STATES = frozenset({"not_sent", "accepted", "failed"})


def _unlock_restored_status(user: User, meta_row: UserAccountMeta | None) -> str:
    """Khôi phục đúng trạng thái vòng đời khi mở khóa: chỉ trả về `pending_activation` cho tài khoản
    chưa kích hoạt lần đầu, không bao giờ suy ra từ `must_change_password`."""
    if (
        meta_row is not None
        and meta_row.activation_invite_status in _PENDING_ACTIVATION_INVITE_STATES
    ):
        return "pending_activation"
    return "verified" if user.role == "teacher" else "active"


def _preserve_pending_activation_before_lock(meta_row: UserAccountMeta, prev_status: str | None) -> None:
    """Bảo toàn dấu hiệu `pending_activation` cho cả bản ghi cũ có `activation_invite_status=NULL` trước khi khóa."""
    if (
        prev_status == "pending_activation"
        and meta_row.activation_invite_status not in _PENDING_ACTIVATION_INVITE_STATES
    ):
        meta_row.activation_invite_status = "not_sent"


def _user_daily_limit(
    user: User,
    db=None,
    settings: dict[str, Any] | None = None,
    meta_row: Any = _UNSET,
) -> int:
    resolved_meta = (
        meta_row
        if meta_row is not _UNSET
        else (_get_user_meta_row(db, user.id) if db is not None else None)
    )
    if (
        resolved_meta is not None
        and isinstance(resolved_meta.custom_daily_limit, int)
        and resolved_meta.custom_daily_limit > 0
    ):
        return resolved_meta.custom_daily_limit
    if user.role == "admin":
        return 500
    eff_settings = settings if settings is not None else _load_system_settings(db)
    if user.role == "teacher":
        return int(eff_settings.get("teacherDailyLimit", 80))
    return int(eff_settings.get("studentDailyLimit", 15))


def _user_public(
    user: User,
    db=None,
    *,
    settings: dict[str, Any] | None = None,
    meta_row: Any = _UNSET,
    email_verified: Any = _UNSET,
    include_admin_fields: bool = False,
) -> dict:
    """Hình chiếu CÔNG KHAI của tài khoản.

    Mặc định fail-closed (`include_admin_fields=False`) không phát hành ghi chú nội bộ và
    tham số điều hành riêng của Admin cho endpoint tự phục vụ (F-04).
    """
    resolved_settings = settings if settings is not None else _load_system_settings(db)
    resolved_meta = (
        meta_row
        if meta_row is not _UNSET
        else (_get_user_meta_row(db, user.id) if db is not None else None)
    )
    today_str = _utc_today_str()
    is_same_day = bool(resolved_meta is not None and resolved_meta.usage_date == today_str)
    used_today = int(resolved_meta.used_today) if (resolved_meta is not None and is_same_day) else 0
    bonus_today = (
        int(resolved_meta.bonus_quota_today)
        if (resolved_meta is not None and is_same_day)
        else 0
    )
    daily_limit = _user_daily_limit(user, db, resolved_settings, meta_row=resolved_meta)
    default_status = _unlock_restored_status(user, resolved_meta)
    resolved_status = (
        resolved_meta.status
        if (resolved_meta is not None and resolved_meta.status)
        else default_status
    )
    is_verified = (
        bool(email_verified)
        if email_verified is not _UNSET
        else (tokens.is_email_verified(db, user) if db is not None else False)
    )
    raw_invite_status = (
        resolved_meta.activation_invite_status if resolved_meta is not None else None
    )
    if raw_invite_status == "activated":
        invite_status = "activated"
    elif resolved_status == "pending_activation":
        invite_status = raw_invite_status or "not_sent"
    else:
        invite_status = raw_invite_status
    data: dict[str, Any] = {
        "id": user.id,
        "email": user.email,
        "username": service.configured_admin_username() if user.role == "admin" else None,
        "displayName": user.display_name,
        "role": user.role,
        "mustChangePassword": bool(user.must_change_password),
        "school": resolved_meta.school if resolved_meta is not None else "",
        "grade": resolved_meta.grade if resolved_meta is not None else "",
        "className": resolved_meta.class_name if resolved_meta is not None else "",
        "workplace": resolved_meta.workplace if resolved_meta is not None else "",
        "subject": (
            resolved_meta.subject
            if (resolved_meta is not None and resolved_meta.subject)
            else "Toán Hình học không gian"
        ),
        "status": resolved_status,
        "usedToday": used_today,
        "dailyLimit": daily_limit,
        "bonusQuotaToday": bonus_today,
        "activationInviteStatus": invite_status,
        "emailVerified": is_verified,
        "createdAt": user.created_at.isoformat() if user.created_at else None,
    }
    if include_admin_fields:
        invite_sent_at = (
            resolved_meta.activation_invite_sent_at.isoformat()
            if (resolved_meta is not None and resolved_meta.activation_invite_sent_at is not None)
            else None
        )
        data.update(
            {
                "adminNote": resolved_meta.admin_note if resolved_meta is not None else "",
                "customDailyLimit": resolved_meta.custom_daily_limit if resolved_meta is not None else None,
                "hasCustomDailyLimit": bool(
                    resolved_meta is not None
                    and isinstance(resolved_meta.custom_daily_limit, int)
                    and resolved_meta.custom_daily_limit > 0
                ),
                "tokenCap": resolved_meta.token_cap if resolved_meta is not None else None,
                "passwordResetRequestedAt": (
                    resolved_meta.password_reset_requested_at if resolved_meta is not None else None
                ),
                "activationInviteSentAt": invite_sent_at,
            }
        )
    return data


def check_analyze_quota_and_maintenance(
    db, algosim_session: str | None, *, enforce_quota: bool = True
) -> tuple[int, dict[str, Any]] | None:
    """Kiểm tra chế độ bảo trì và hạn mức dựng hình theo ngày lưu bền vững trên SQLite.

    Trả `(status_code, payload)` nếu yêu cầu bị chặn trước khi chạy pipeline; `None` nếu được phép.
    """
    _ensure_admin_tables(db)
    settings = _load_system_settings(db)
    auth = service.load_session(db, algosim_session)
    user = db.get(User, auth.user_id) if (auth is not None and auth.user_id is not None) else None
    if user is not None:
        meta_row = _get_user_meta_row(db, user.id)
        if meta_row is not None and meta_row.status == "suspended":
            return (
                403,
                {
                    "error": "Tài khoản này đang bị tạm khóa bởi Quản trị viên.",
                    "reason_code": "account_suspended",
                },
            )
        if meta_row is not None and meta_row.status == "pending_activation":
            return (
                403,
                {
                    "error": "Tài khoản đang chờ kích hoạt. Vui lòng hoàn tất kích hoạt qua liên kết trong email.",
                    "reason_code": "account_pending_activation",
                },
            )
    if settings.get("maintenanceMode") and (user is None or user.role != "admin"):
        return (
            503,
            {
                "error": "Hệ thống đang trong chế độ bảo trì. Vui lòng thử lại sau.",
                "reason_code": "maintenance_mode",
            },
        )
    # `/api/analyze` enforces the quota atomically in `reserve_analysis_usage`; this read-only check stays for gates
    # that only look (image extraction).
    if enforce_quota and user is not None and user.role != "admin":
        today_str = _utc_today_str()
        meta_row = _get_user_meta_row(db, user.id)
        used_today = (
            int(meta_row.used_today)
            if (meta_row is not None and meta_row.usage_date == today_str)
            else 0
        )
        bonus_today = (
            int(meta_row.bonus_quota_today)
            if (meta_row is not None and meta_row.usage_date == today_str)
            else 0
        )
        effective_limit = _user_daily_limit(user, db, settings) + bonus_today
        if used_today >= effective_limit:
            return (
                429,
                {
                    "error": (
                        f"Bạn đã sử dụng hết hạn mức {effective_limit} lượt dựng hình hôm nay. "
                        "Bạn vẫn có thể mở bài mẫu trong Thư viện hoặc Lịch sử."
                    ),
                    "reason_code": "daily_quota_exceeded",
                },
            )
    return None


_log = logging.getLogger("algosim.usage")


@dataclass(frozen=True)
class UsageReservation:
    """A counted attempt (its ledger row, the counter it holds, and immutable caller scalars for telemetry)."""

    ledger_id: int | None
    subject: str = ""                 # "user" | "guest"
    subject_id: int = 0
    usage_date: str = ""
    user_id: int | None = None
    role: str = "guest"
    audience: str = "student"


@dataclass(frozen=True)
class AnalyzeSessionIdentity:
    """Danh tính phiên đã xác thực trước cổng idempotency (F-12, không trừ quota)."""

    session_id: int
    session_token: str
    user_id: int | None
    role: str

    @property
    def scope_key(self) -> str:
        return f"s:{self.session_id}:t:{self.session_token}:u:{self.user_id or 0}:r:{self.role}"


@dataclass(frozen=True)
class AnalyzeSessionRefusal:
    status_code: int
    payload: dict[str, Any]
    guest_token: str | None = None
    headers: tuple[tuple[str, str], ...] = ()


def verify_analyze_session_access(
    algosim_session: str | None,
) -> AnalyzeSessionIdentity | AnalyzeSessionRefusal:
    """Xác thực hiệu lực phiên, khóa tài khoản, đổi mật khẩu bắt buộc và bảo trì TRƯỚC idempotency cache (F-12).

    KHÔNG kiểm tra hạn mức lượt dùng/lượt thử để các retry hợp lệ với cùng `Idempotency-Key`
    vẫn nhận kết quả đã lưu ngay cả khi lượt cuối vừa được dùng ở lần gửi gốc.
    """
    with SessionLocal() as db:
        _ensure_admin_tables(db)
        settings = _load_system_settings(db)
        auth = None
        user = None
        meta_row = None
        if algosim_session:
            joined = db.execute(
                select(AuthSession, User, UserAccountMeta)
                .outerjoin(User, User.id == AuthSession.user_id)
                .outerjoin(UserAccountMeta, UserAccountMeta.user_id == User.id)
                .where(AuthSession.token == algosim_session)
            ).first()
            if joined is not None:
                auth = service.validate_and_touch_session(db, joined[0], touch=False)
                if auth is not None:
                    user = joined[1]
                    meta_row = joined[2]
        if auth is None:
            if settings.get("maintenanceMode"):
                db.commit()
                return AnalyzeSessionRefusal(
                    503,
                    {
                        "error": "Hệ thống đang trong chế độ bảo trì. Vui lòng thử lại sau.",
                        "reason_code": "maintenance_mode",
                    },
                    headers=(("Cache-Control", "no-store"), ("Retry-After", "60")),
                )
            token = issue_guest_session(db)
            db.commit()
            return AnalyzeSessionRefusal(SESSION_REQUIRED[0], dict(SESSION_REQUIRED[1]), guest_token=token)
        if user is not None and meta_row is not None:
            if meta_row.status == "suspended":
                db.commit()
                return AnalyzeSessionRefusal(
                    403,
                    {
                        "error": "Tài khoản này đang bị tạm khóa bởi Quản trị viên.",
                        "reason_code": "account_suspended",
                    },
                )
            if meta_row.status == "pending_activation":
                db.commit()
                return AnalyzeSessionRefusal(
                    403,
                    {
                        "error": "Tài khoản đang chờ kích hoạt. Vui lòng hoàn tất kích hoạt qua liên kết trong email.",
                        "reason_code": "account_pending_activation",
                    },
                )
        if user is not None and bool(getattr(user, "must_change_password", False)):
            db.commit()
            return AnalyzeSessionRefusal(
                403,
                {
                    "error": "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
                    "detail": "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
                    "reason_code": "PASSWORD_CHANGE_REQUIRED",
                    "errorCode": "PASSWORD_CHANGE_REQUIRED",
                },
                headers=(("X-Axo-Error-Code", "PASSWORD_CHANGE_REQUIRED"),),
            )
        if settings.get("maintenanceMode") and (user is None or user.role != "admin"):
            db.commit()
            return AnalyzeSessionRefusal(
                503,
                {
                    "error": "Hệ thống đang trong chế độ bảo trì. Vui lòng thử lại sau.",
                    "reason_code": "maintenance_mode",
                },
                headers=(("Cache-Control", "no-store"), ("Retry-After", "60")),
            )
        ident = AnalyzeSessionIdentity(
            session_id=int(auth.id),
            session_token=str(auth.token),
            user_id=int(user.id) if user is not None else None,
            role=str(user.role) if user is not None else "guest",
        )
        db.commit()
        return ident


def _upd(db, stmt):
    """Execute a bulk UPDATE as one SQL statement (no ORM evaluation of CASE expressions in the session)."""
    return db.execute(stmt.execution_options(synchronize_session=False))


def _reserve_counter(db, subject: str, subject_id: int, limit: int | None, today: str, now: datetime) -> bool:
    """Atomic conditional +1 in ONE statement (no read-modify-write): False when the limit is already reached."""
    if subject == "guest":
        res = _upd(db, update(AuthSession).where(AuthSession.id == subject_id,
                                                 AuthSession.guest_trials_used < int(limit or 0))
                   .values(guest_trials_used=AuthSession.guest_trials_used + 1))
        return res.rowcount == 1
    same_day = UserAccountMeta.usage_date == today
    used = case((same_day, UserAccountMeta.used_today), else_=literal(0))
    bonus = case((same_day, UserAccountMeta.bonus_quota_today), else_=literal(0))
    stmt = update(UserAccountMeta).where(UserAccountMeta.user_id == subject_id)
    if limit is not None:
        stmt = stmt.where(used < literal(limit) + bonus)
    res = _upd(db, stmt.values(used_today=used + 1, bonus_quota_today=bonus, usage_date=today, updated_at=now))
    return res.rowcount == 1


def _refund_counter(db, r: UsageReservation) -> None:
    if r.subject == "guest":
        _upd(db, update(AuthSession).where(AuthSession.id == r.subject_id, AuthSession.guest_trials_used > 0)
             .values(guest_trials_used=AuthSession.guest_trials_used - 1))
    else:                             # a refund never crosses into another day's counter
        _upd(db, update(UserAccountMeta).where(UserAccountMeta.user_id == r.subject_id,
                                               UserAccountMeta.usage_date == r.usage_date,
                                               UserAccountMeta.used_today > 0)
             .values(used_today=UserAccountMeta.used_today - 1))


def _analysis_access_denial(
    auth: AuthSession | None, user: User | None, meta: UserAccountMeta | None, settings: dict[str, Any],
) -> tuple[int, dict[str, Any]] | None:
    if user is not None and meta is not None and meta.status == "suspended":
        return (403, {
            "error": "Tài khoản này đang bị tạm khóa bởi Quản trị viên.",
            "reason_code": "account_suspended",
        })
    if user is not None and meta is not None and meta.status == "pending_activation":
        return (403, {
            "error": "Tài khoản đang chờ kích hoạt. Vui lòng hoàn tất kích hoạt qua liên kết trong email.",
            "reason_code": "account_pending_activation",
        })
    if user is not None and user.must_change_password:
        return (403, {
            "error": "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
            "detail": "Bạn cần đổi mật khẩu tạm thời trước khi tiếp tục sử dụng hệ thống.",
            "reason_code": "PASSWORD_CHANGE_REQUIRED",
            "errorCode": "PASSWORD_CHANGE_REQUIRED",
        })
    if settings.get("maintenanceMode") and (user is None or user.role != "admin"):
        return (503, {
            "error": "Hệ thống đang trong chế độ bảo trì. Vui lòng thử lại sau.",
            "reason_code": "maintenance_mode",
        })
    return SESSION_REQUIRED if auth is None else None


AnalysisAccessDenial = tuple[int, dict[str, Any]] | tuple[int, dict[str, Any], str]


def resolve_analysis_replay_access(
    algosim_session: str | None,
) -> Literal["student", "internal"] | AnalysisAccessDenial:
    """Check access for a completed attempt without reserving any usage."""
    from app.ai.response_projection import resolve_audience_for_role

    with SessionLocal() as db:
        settings = _load_system_settings(db)
        auth, user, meta = service.load_session_identity(db, algosim_session)
        denial = _analysis_access_denial(auth, user, meta, settings)
        if denial is SESSION_REQUIRED:
            token = issue_guest_session(db)
            db.commit()
            return (*denial, token)
        if denial is not None:
            return denial
        return resolve_audience_for_role(
            user.role if user is not None else None,
            account_status=meta.status if meta is not None else "active",
            must_change_password=bool(user.must_change_password) if user is not None else False,
        )


def reserve_analysis_usage(
    algosim_session: str | None, attempt_key: str | None
) -> UsageReservation | AnalysisAccessDenial:
    """Gate + reservation of one analysis attempt, BEFORE any provider work, in one transaction.

    Suspension/maintenance answer as before. Then the attempt's ledger row (unique `(scope, attempt_key)`) and the
    counter (guest trial or daily quota) are taken atomically: a conditional UPDATE, so concurrent tabs, accounts or
    workers can neither lose an increment nor overrun the limit. A retry of an attempt that already holds a
    `reserved`/`charged` row is not counted again (also after a restart). A database failure raises — the caller
    answers 503 and runs nothing, so an analysis is never served uncounted.
    """
    today, now = _utc_today_str(), datetime.now(timezone.utc)
    with SessionLocal() as db:
        _ensure_admin_tables(db)
        settings = _load_system_settings(db)
        auth, user, meta_row = service.load_session_identity(db, algosim_session, touch=True)
        denial = _analysis_access_denial(auth, user, meta_row, settings)
        if denial is SESSION_REQUIRED:
            token = issue_guest_session(db)
            db.commit()
            return (*denial, token)
        if denial is not None:
            db.commit()
            return denial

        resolved_uid = user.id if user is not None else None
        resolved_role = user.role if user is not None else "guest"
        if user is not None:
            subject, subject_id = "user", user.id
            if meta_row is None:
                try:
                    meta_row = _ensure_user_meta_row(db, user.id)
                    db.flush()
                except IntegrityError:
                    db.rollback()
                    meta_row = _get_user_meta_row(db, user.id)
            if user.role == "admin":
                limit = None
            else:
                limit = _user_daily_limit(user, db, settings, meta_row=meta_row)
            refused = (429, {"error": "Bạn đã sử dụng hết hạn mức lượt dựng hình hôm nay. Bạn vẫn có thể mở bài mẫu "
                                      "trong Thư viện hoặc Lịch sử.", "reason_code": "daily_quota_exceeded"})
        else:
            subject, subject_id, limit = "guest", auth.id, effective_guest_trial_limit(db)
            refused = (402, {"error": "Em đã dùng hết lượt mô phỏng thử. Đăng nhập để tiếp tục thực hành.",
                             "reason_code": "guest_trial_exhausted"})

        from app.ai.response_projection import resolve_audience_for_role

        resolved_audience = resolve_audience_for_role(
            resolved_role,
            account_status=(getattr(meta_row, "status", None) if meta_row is not None else "active"),
            must_change_password=bool(getattr(user, "must_change_password", False)) if user is not None else False,
        )
        scope = f"{subject}:{subject_id}"
        has_client_key = bool(attempt_key)
        key = attempt_key or f"unkeyed-{uuid.uuid4().hex}"

        for _ in range(2):            # the second pass only after losing an insert race on the same attempt
            row = (
                db.execute(select(AnalysisUsageLedger).where(AnalysisUsageLedger.scope == scope,
                                                             AnalysisUsageLedger.attempt_key == key)).scalar_one_or_none()
                if has_client_key
                else None
            )
            if row is not None and row.state in ("reserved", "charged"):
                row_id = int(row.id)
                row_date = str(row.usage_date)
                db.commit()
                return UsageReservation(row_id, subject, subject_id, row_date, resolved_uid, resolved_role, resolved_audience)
            if not _reserve_counter(db, subject, subject_id, limit, today, now):
                db.rollback()
                return refused
            try:
                if row is None:
                    row = AnalysisUsageLedger(scope=scope, attempt_key=key, state="reserved", usage_date=today,
                                              created_at=now, updated_at=now)
                    db.add(row)
                    db.flush()
                elif _upd(db, update(AnalysisUsageLedger).where(AnalysisUsageLedger.id == row.id,
                                                                AnalysisUsageLedger.state == "released")
                          .values(state="reserved", usage_date=today, updated_at=now)).rowcount != 1:
                    db.rollback()
                    has_client_key = True
                    continue
                row_id = int(row.id)
                db.commit()
                return UsageReservation(row_id, subject, subject_id, today, resolved_uid, resolved_role, resolved_audience)
            except IntegrityError:
                db.rollback()         # a concurrent request of the SAME attempt won: reuse its reservation
                has_client_key = True
        raise RuntimeError("usage reservation did not converge")


def finalize_analysis_usage(r: UsageReservation, served: bool) -> None:
    """`reserved` → `charged` when served, else → `released` with the counter refunded, atomically.

    Failure is logged, never silent. It leaves the row `reserved`: a served attempt stays counted (correct); an
    unserved one stays counted too (fail closed — the learner loses at most that one unit, visible in the ledger)."""
    if r.ledger_id is None:
        return
    now = datetime.now(timezone.utc)
    try:
        with SessionLocal() as db:
            moved = _upd(db, update(AnalysisUsageLedger).where(AnalysisUsageLedger.id == r.ledger_id,
                                                               AnalysisUsageLedger.state == "reserved")
                         .values(state="charged" if served else "released", updated_at=now)).rowcount
            if moved == 1 and not served:
                _refund_counter(db, r)
            db.commit()
    except SQLAlchemyError:
        _log.exception("usage ledger finalisation failed (ledger id %s, served=%s); the attempt stays counted",
                       r.ledger_id, served)


def _configured_local_model_id() -> str:
    try:
        from ..ai.local_slm_runtime import resolve_local_slm_model_spec

        spec = resolve_local_slm_model_spec(os.getenv("LOCAL_SLM_MODEL") or "v9-active")
        return str(getattr(spec, "model_id", None) or getattr(spec, "model_key", "qwen3-0.6b-axo-v9-q4_k_m"))
    except Exception:
        return "qwen3-0.6b-axo-v9-q4_k_m"


def _sum_usage_snapshot(snapshot: dict[str, dict[str, int]] | None) -> dict[str, int]:
    totals = {
        "calls": 0,
        "prompt_tokens": 0,
        "candidates_tokens": 0,
        "thoughts_tokens": 0,
        "total_tokens": 0,
    }
    if not snapshot:
        return totals
    for vals in snapshot.values():
        if not isinstance(vals, dict):
            continue
        for k in totals:
            totals[k] += int(vals.get(k, 0) or 0)
    return totals


def record_analyze_telemetry(
    *,
    algosim_session: str | None,
    status_code: int,
    body_bytes: bytes,
    latency_ms: int,
    usage_before: dict[str, dict[str, int]] | None,
    usage_after: dict[str, dict[str, int]] | None,
    resolved_user_id: int | None = None,
    resolved_role: str | None = None,
    cache_hit_key: str | None = None,
) -> None:
    """Lưu số liệu vận hành thực tế của `/api/analyze` mà không chạm pipeline nghiên cứu hay lưu prompt."""
    payload: dict[str, Any] = {}
    if body_bytes:
        try:
            parsed = json.loads(body_bytes.decode("utf-8"))
            if isinstance(parsed, dict):
                payload = parsed
        except Exception:
            payload = {}

    reason_code = str(payload.get("reason_code") or "")
    # Không tính các lượt bị chặn ngay tại cổng phiên/hạn mức/bảo trì làm lượt chạy mô hình
    if status_code in (402, 429) or reason_code in (
        "guest_trial_exhausted",
        "daily_quota_exceeded",
        "maintenance_mode",
        "account_suspended",
    ):
        return

    route_d = payload.get("route_d") if isinstance(payload.get("route_d"), dict) else None
    if status_code == 200 and (
        payload.get("status") == "ok"
        or (route_d is not None and route_d.get("status") == "SERVED")
    ):
        outcome = "succeeded"
    elif status_code == 200 and (
        payload.get("status") == "unsupported"
        or (route_d is not None and route_d.get("status") == "REFUSED")
    ):
        outcome = "refused"
    else:
        outcome = "failed"

    cached = bool(payload.get("cached")) or bool(cache_hit_key)
    before_sum = _sum_usage_snapshot(usage_before)
    after_sum = _sum_usage_snapshot(usage_after)
    calls_delta = max(0, after_sum["calls"] - before_sum["calls"])
    input_tok = max(0, after_sum["prompt_tokens"] - before_sum["prompt_tokens"])
    output_tok = max(0, after_sum["candidates_tokens"] - before_sum["candidates_tokens"])
    thoughts_tok = max(0, after_sum["thoughts_tokens"] - before_sum["thoughts_tokens"])
    total_tok = max(0, after_sum["total_tokens"] - before_sum["total_tokens"])
    tokens_measured = calls_delta > 0

    with SessionLocal() as db:
        _ensure_admin_tables(db)
        if resolved_role is not None:
            uid_out = resolved_user_id
            role_str = resolved_role
        else:
            auth = service.load_session(db, algosim_session, touch=False)
            user = db.get(User, auth.user_id) if (auth is not None and auth.user_id is not None) else None
            uid_out = user.id if user is not None else None
            role_str = user.role if user is not None else "guest"
        now_dt = datetime.now(timezone.utc)

        if cache_hit_key:
            from ..persistence.db import SimulationCache, bump_metrics

            db.execute(
                update(SimulationCache)
                .where(SimulationCache.key == cache_hit_key)
                .values(hit_count=SimulationCache.hit_count + 1, last_used_at=now_dt)
                .execution_options(synchronize_session=False)
            )
            bump_metrics(db, {"exact_cache_hits": 1, "estimated_llm_calls_saved": 1})

        db.add(
            AdminAnalysisTelemetry(
                user_id=uid_out,
                role=role_str,
                outcome=outcome,
                cached=cached,
                model_id=_configured_local_model_id(),
                latency_ms=max(0, int(latency_ms)),
                tokens_measured=tokens_measured,
                input_tokens=input_tok if tokens_measured else 0,
                output_tokens=output_tok if tokens_measured else 0,
                thoughts_tokens=thoughts_tok if tokens_measured else 0,
                total_tokens=total_tok if tokens_measured else 0,
                created_at=now_dt,
            )
        )
        # The daily quota is NOT counted here: it limits access, so `reserve_analysis_usage` /
        # `finalize_analysis_usage` own it (usage ledger). This row is observational only.
        db.commit()


def _me_payload(caller: Caller, auth: AuthSession) -> dict:
    meta_row = _get_user_meta_row(caller.db, caller.user.id) if caller.user is not None else None
    raw_role = caller.user.role if caller.user is not None else None
    account_status = meta_row.status if meta_row is not None else None
    guest_limit = effective_guest_trial_limit(caller.db) if caller.user is None else None
    ent = entitlement_for(
        raw_role,
        guest_trials_used=auth.guest_trials_used,
        account_status=account_status,
        guest_trial_limit=guest_limit,
    )
    settings = _load_system_settings(caller.db)
    return {
        "user": _user_public(caller.user, caller.db, meta_row=meta_row) if caller.user else None,
        "entitlement": {
            "canRunSimulation": ent.can_run_simulation,
            "canPersistHistory": ent.can_persist_history,
            "canEditConstructionSteps": ent.can_edit_construction_steps,
            "trialsLeft": ent.trials_left,
        },
        "maintenanceMode": bool(settings.get("maintenanceMode", False)),
    }


# ── DANH TÍNH ────────────────────────────────────────────────────────────────

class RegisterBody(BaseModel):
    email: str
    displayName: str
    password: str
    #: Client GỬI ĐƯỢC, nhưng server KHÔNG TIN — xem `resolve_signup_role`.
    role: str | None = None
    teacherCode: str | None = None
    school: str | None = None
    grade: str | None = None
    className: str | None = None
    workplace: str | None = None
    subject: str | None = None


class LoginBody(BaseModel):
    email: str | None = None
    identifier: str | None = None
    username: str | None = None
    password: str


class PasswordBody(BaseModel):
    currentPassword: str
    newPassword: str


@router.get("/auth/me")
def me(request: Request, response: Response, caller: Caller = depends_caller()):
    """Danh tính + quyền hiện tại. Luôn 200 — khách cũng là một câu trả lời hợp lệ.

    Đây cũng là nơi phiên KHÁCH ra đời, nên đếm lượt dùng thử có chỗ bám ngay từ
    lần đầu mở trang.

    Mã phiên lạ (hết hạn, hoặc vừa bị đăng nhập ở yêu cầu khác đổi mất) ⇒ trả lời như khách nhưng KHÔNG đặt cookie:
    câu trả lời tới muộn sẽ đè cookie đăng nhập. Phiên khách mới sinh ở lần gọi `/api/analyze` kế tiếp.
    """
    if caller.auth is None and service.SESSION_COOKIE in request.cookies:
        return _me_payload(caller, AuthSession(guest_trials_used=0))
    auth = _ensure_session(caller.db, caller.auth, response, request=request)
    return _me_payload(caller, auth)


@router.post("/auth/register")
def register(
    body: RegisterBody,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    caller: Caller = depends_caller(),
):
    _consume_auth_rate_limit("register", request, body.email)
    settings = _load_system_settings(caller.db)
    if not settings.get("allowNewRegistrations", True):
        raise HTTPException(
            403,
            "Hệ thống hiện đang tạm đóng đăng ký tài khoản mới.",
        )
    if settings.get("maintenanceMode"):
        raise HTTPException(
            503,
            "Hệ thống đang tạm bảo trì. Vui lòng quay lại sau.",
        )
    # Bảo mật: API đăng ký công khai KHÔNG BAO GIỜ cấp quyền Admin (kể cả khi đặt biến môi trường cũ).
    # Tài khoản Quản trị viên chỉ được quản lý qua công cụ vận hành có kiểm soát (`scripts/manage_admin.py`).
    try:
        role = resolve_signup_role(
            body.role,
            teacher_code=body.teacherCode,
            expected_teacher_code=service.teacher_signup_code(),
        )
    except RoleEscalationError as exc:
        raise HTTPException(403, str(exc)) from exc
    try:
        user = service.create_user(
            caller.db, email=body.email, display_name=body.displayName,
            password=body.password, role=role,
        )
    except WeakPasswordError as exc:
        raise HTTPException(400, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc

    meta_row = _ensure_user_meta_row(caller.db, user.id)
    meta_row.status = "verified" if user.role == "teacher" else "active"
    if body.school is not None:
        meta_row.school = body.school.strip()[:160]
    if body.grade is not None:
        meta_row.grade = body.grade.strip()[:40]
    if body.className is not None:
        meta_row.class_name = body.className.strip()[:60]
    if body.workplace is not None:
        meta_row.workplace = body.workplace.strip()[:160]
    if body.subject is not None:
        meta_row.subject = body.subject.strip()[:120]
    caller.db.flush()

    verification_status = _queue_verification_email(caller.db, user, background_tasks)
    auth = _ensure_session(caller.db, caller.auth, response, request=request)
    service.attach_user(caller.db, auth, user)
    set_session_cookie(response, auth.token, request=request)
    caller.user = user
    payload = _me_payload(caller, auth)
    payload["verification"] = {"status": verification_status}
    caller.db.commit()
    return payload


@router.post("/auth/login")
def login(
    body: LoginBody,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    caller: Caller = depends_caller(),
):
    login_identifier = (body.identifier or body.email or body.username or "").strip()
    _consume_auth_rate_limit("login", request, login_identifier)
    user = service.authenticate(
        caller.db,
        identifier=login_identifier,
        password=body.password,
    )
    if user is None:
        # MỘT câu cho mọi ca (email lạ / tên đăng nhập lạ / sai mật khẩu) — không cho dò tài khoản.
        raise HTTPException(401, "Email, tên đăng nhập hoặc mật khẩu không đúng.")
    meta_row = _get_user_meta_row(caller.db, user.id)
    if meta_row is not None and meta_row.status == "suspended":
        raise HTTPException(403, "Tài khoản này đang bị tạm khóa bởi Quản trị viên.")
    if meta_row is not None and meta_row.status == "pending_activation":
        raise HTTPException(
            403,
            "Tài khoản đang chờ kích hoạt. Vui lòng mở liên kết kích hoạt trong email hoặc liên hệ Quản trị viên.",
        )
    settings = _load_system_settings(caller.db)
    if settings.get("maintenanceMode") and user.role != "admin":
        raise HTTPException(
            503,
            "Hệ thống đang trong chế độ bảo trì. Vui lòng quay lại sau.",
        )
    _clear_auth_rate_limit("login", request, login_identifier)
    email_available = mailer.email_available()
    if user.role == "admin":
        is_verified = True
        ver_status = "not_applicable"
    else:
        _ensure_admin_tables(caller.db)
        uid = int(user.id)
        with _user_recovery_lock(caller.db, uid):
            locked_user = caller.db.get(User, uid) or user
            user = locked_user
            is_verified = tokens.is_email_verified(caller.db, locked_user)
            if is_verified:
                ver_status = "verified"
            elif not email_available:
                ver_status = "unavailable"
            else:
                now = tokens.utcnow()
                has_active_verify_link = (
                    caller.db.execute(
                        select(AuthToken.id)
                        .where(
                            AuthToken.user_id == locked_user.id,
                            AuthToken.purpose == tokens.PURPOSE_EMAIL_VERIFICATION,
                            AuthToken.consumed_at.is_(None),
                            AuthToken.revoked_at.is_(None),
                            AuthToken.expires_at > now,
                        )
                        .limit(1)
                    ).scalar_one_or_none()
                    is not None
                )
                has_active_verify_otp = (
                    caller.db.execute(
                        select(AuthToken.id)
                        .where(
                            AuthToken.user_id == locked_user.id,
                            AuthToken.purpose == tokens.PURPOSE_EMAIL_VERIFICATION_OTP,
                            AuthToken.consumed_at.is_(None),
                            AuthToken.revoked_at.is_(None),
                            AuthToken.expires_at > now,
                        )
                        .limit(1)
                    ).scalar_one_or_none()
                    is not None
                )
                if (
                    (has_active_verify_link and has_active_verify_otp)
                    or _email_cooldown_remaining(
                        caller.db, locked_user.id, tokens.PURPOSE_EMAIL_VERIFICATION
                    )
                    > 0
                ):
                    ver_status = "pending"
                else:
                    ver_status = _queue_verification_email(caller.db, locked_user, background_tasks)
    auth = _ensure_session(caller.db, caller.auth, response, request=request)
    service.attach_user(caller.db, auth, user)
    set_session_cookie(response, auth.token, request=request)
    caller.user = user
    payload = _me_payload(caller, auth)
    payload["verification"] = {
        "status": ver_status,
        "emailVerified": is_verified,
        "emailAvailable": email_available,
    }
    caller.db.commit()
    return payload


@router.post("/auth/logout")
def logout(request: Request, response: Response, caller: Caller = depends_caller()):
    tok = caller.auth.token if caller.auth else None
    uid = caller.user.id if caller.user else None
    service.end_session(caller.db, tok)
    if uid is not None:
        idempotency.invalidate_user(uid)
    if tok:
        idempotency.invalidate_scope(tok)
    kw = _cookie_settings(request)
    response.delete_cookie(
        service.SESSION_COOKIE,
        path=kw["path"],
        httponly=kw["httponly"],
        samesite=kw["samesite"],
        secure=kw["secure"],
    )
    return {"ok": True}


@router.post("/auth/password")
def change_password(
    body: PasswordBody,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    caller: Caller = depends_caller(),
):
    user = caller.require_user(allow_must_change_password=True)
    enforce_not_in_maintenance(caller.db, user)
    _consume_auth_rate_limit("change_password", request, user.email)
    if service.authenticate(caller.db, email=user.email, password=body.currentPassword) is None:
        raise HTTPException(400, "Mật khẩu hiện tại không đúng.")
    _clear_auth_rate_limit("change_password", request, user.email)
    try:
        check_password_policy(body.newPassword)
    except WeakPasswordError as exc:
        raise HTTPException(400, str(exc)) from exc
    if verify_password(body.newPassword, user.password_hash):
        raise HTTPException(400, "Mật khẩu mới phải khác mật khẩu hiện tại.")
    service.set_password(caller.db, user, body.newPassword)
    # Xoay vòng phiên hiện tại, đăng xuất mọi phiên khác và vô hiệu liên kết đặt lại mật khẩu đang chờ (F-14).
    keep_id = caller.auth.id if caller.auth is not None else None
    stmt = delete(AuthSession).where(AuthSession.user_id == user.id)
    if keep_id is not None:
        stmt = stmt.where(AuthSession.id != keep_id)
    caller.db.execute(stmt)
    if caller.auth is not None:
        new_token = service.rotate_session_token(caller.db, caller.auth)
        set_session_cookie(response, new_token, request=request)
    idempotency.invalidate_user(user.id)
    _ensure_admin_tables(caller.db)
    tokens.revoke_password_reset_artifacts(caller.db, user.id)
    meta_row = _get_user_meta_row(caller.db, user.id)
    if meta_row is not None:
        meta_row.password_reset_requested_at = None
    caller.db.flush()
    _security_log.info("password_changed user_id=%s", user.id)
    _queue_password_changed_email(user, background_tasks)
    return {"ok": True}


# ── LỊCH SỬ TỰ HỌC (USER-SCOPED LEARNING HISTORY) ───────────────────────────

_MAX_HISTORY_PER_USER = 30
_MAX_HISTORY_ENVELOPE_BYTES = 1_500_000
_MAX_HISTORY_JSON_DEPTH = 24


def _json_depth_ok(value: Any, max_depth: int, depth: int = 0) -> bool:
    if depth > max_depth:
        return False
    if isinstance(value, dict):
        return all(_json_depth_ok(v, max_depth, depth + 1) for v in value.values())
    if isinstance(value, list):
        return all(_json_depth_ok(v, max_depth, depth + 1) for v in value)
    return True


class UpsertHistoryBody(BaseModel):
    id: str = Field(min_length=1, max_length=80)
    sampleId: str | None = Field(default=None, max_length=80)
    title: str = Field(min_length=1, max_length=240)
    simulationId: str = Field(min_length=1, max_length=80)
    domain: str = Field(default="geometry", max_length=40)
    envelope: dict
    originalInput: str | None = Field(default=None, max_length=20000)
    lastCursor: int = Field(default=0, ge=0)
    stepCount: int = Field(default=0, ge=0)
    visualMode: str = Field(default="3d", max_length=8)
    hidden: bool = False
    cacheVersion: str | None = Field(default=None, max_length=16)
    policyVersion: str | None = Field(default=None, max_length=64)

    @field_validator("envelope")
    @classmethod
    def _validate_envelope_bounds(cls, v: dict) -> dict:
        if not _json_depth_ok(v, _MAX_HISTORY_JSON_DEPTH):
            raise ValueError("Dữ liệu envelope vượt quá độ sâu cho phép.")
        try:
            encoded = json.dumps(v, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ValueError("Dữ liệu envelope không thể tuần tự hóa JSON.") from exc
        if len(encoded.encode("utf-8")) > _MAX_HISTORY_ENVELOPE_BYTES:
            raise ValueError("Dữ liệu envelope vượt quá giới hạn kích thước cho phép.")
        return v


class TouchHistoryBody(BaseModel):
    lastCursor: int | None = Field(default=None, ge=0)
    stepCount: int | None = Field(default=None, ge=0)
    visualMode: str | None = Field(default=None, max_length=8)


class RefreshLocalHistoryBody(BaseModel):
    historyKey: str = Field(min_length=1, max_length=80)
    originalInput: str = Field(min_length=10, max_length=20000)
    legacySimulationId: str = Field(default="generic.semantic_program", max_length=80)
    legacyCacheVersion: str | None = Field(default=None, max_length=16)
    legacyPolicyVersion: str | None = Field(default=None, max_length=64)


def _iso_utc(dt: datetime) -> str:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def _history_public(
    row: LearningHistoryEntry,
    *,
    audience: str = "student",
    refresh_meta: dict | None = None,
) -> dict:
    try:
        envelope = json.loads(row.envelope_json)
    except Exception:
        envelope = {}
    if isinstance(envelope, dict):
        from app.ai.response_projection import project_envelope_for_role

        envelope = project_envelope_for_role(envelope, audience=audience)
    meta = refresh_meta or {
        "cacheVersion": (row.cache_version or "").strip() or None,
        "policyVersion": (row.policy_version or "").strip() or None,
        "refreshEligible": False,
        "protectedReason": None,
    }
    return {
        "id": row.history_key,
        "schemaVersion": 1,
        "sampleId": meta.get("sampleId") if meta.get("sampleId") is not None else row.sample_id,
        "title": row.title,
        "simulationId": row.simulation_id,
        "domain": row.domain,
        "envelope": envelope,
        "originalInput": row.original_input,
        "lastCursor": row.last_cursor,
        "stepCount": row.step_count,
        "visualMode": "3d" if row.visual_mode == "3d" else "2d",
        "cacheVersion": meta.get("cacheVersion"),
        "policyVersion": meta.get("policyVersion"),
        "refreshEligible": bool(meta.get("refreshEligible", False)),
        "protectedReason": meta.get("protectedReason"),
        "createdAt": _iso_utc(row.created_at),
        "updatedAt": _iso_utc(row.updated_at),
        "lastViewedAt": _iso_utc(row.last_viewed_at),
    }


def _view_time(db, user_id) -> datetime:
    """`now`, strictly after the user's latest `last_viewed_at`: the wall clock can return one value for several writes
    (≈15.6 ms ticks on Windows), and listing/pruning order by that column — a tie would list (or prune) the wrong row."""
    now = datetime.now(timezone.utc)
    latest = db.execute(select(func.max(LearningHistoryEntry.last_viewed_at))
                        .where(LearningHistoryEntry.user_id == user_id)).scalar_one_or_none()
    if latest is not None:
        latest = latest if latest.tzinfo else latest.replace(tzinfo=timezone.utc)
        now = max(now, latest + timedelta(microseconds=1))
    return now


@router.get("/history")
def list_learning_history(caller: Caller = depends_caller()):
    """Danh sách lịch sử tự học của chính người dùng đang đăng nhập."""
    user = caller.require_user()
    rows = (
        caller.db.execute(
            select(LearningHistoryEntry)
            .where(
                LearningHistoryEntry.user_id == user.id,
                LearningHistoryEntry.history_hidden_at.is_(None),
            )
            .order_by(
                LearningHistoryEntry.last_viewed_at.desc(),
                LearningHistoryEntry.id.desc(),
            )
            .limit(_MAX_HISTORY_PER_USER)
        )
        .scalars()
        .all()
    )
    from app.accounts.history_refresh import (
        batch_protected_teacher_history_keys,
        current_history_versions,
        evaluate_history_refresh_eligibility,
    )
    from app.ai.response_projection import resolve_audience_for_user

    audience = resolve_audience_for_user(caller.db, user)
    cur_cv, cur_pv = current_history_versions()
    protected_keys = batch_protected_teacher_history_keys(
        caller.db, user.id, [r.history_key for r in rows]
    )
    # Up to 30 whole problems (several MB of plain JSON): FastAPI's own conversion would copy all of it on the event loop.
    return JSONResponse({
        "items": [
            _history_public(
                r,
                audience=audience,
                refresh_meta=evaluate_history_refresh_eligibility(
                    r,
                    current_cache_version=cur_cv,
                    current_policy_version=cur_pv,
                    teacher_protected_keys=protected_keys,
                ),
            )
            for r in rows
        ]
    })


@router.post("/history")
def upsert_learning_history(
    body: UpsertHistoryBody, caller: Caller = depends_caller()
):
    """Ghi hoặc cập nhật một mục lịch sử tự học gắn với tài khoản hiện tại."""
    from app.library.service import lock_user_for_library_mutation, prune_unreferenced_history_lru

    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    if not lock_user_for_library_mutation(caller.db, user.id):
        raise HTTPException(401, "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    now = _view_time(caller.db, user.id)
    visual_mode = "2d" if body.visualMode == "2d" else "3d"
    env_json = json.dumps(body.envelope, ensure_ascii=False)

    existing = caller.db.execute(
        select(LearningHistoryEntry).where(
            LearningHistoryEntry.user_id == user.id,
            LearningHistoryEntry.history_key == body.id,
        )
    ).scalar_one_or_none()

    from app.accounts.history_refresh import (
        batch_protected_teacher_history_keys,
        current_history_versions,
        evaluate_history_refresh_eligibility,
        load_canonical_public_sample,
        scene3d_content_digest,
    )
    from app.ai.response_projection import resolve_audience_for_user

    audience = resolve_audience_for_user(caller.db, user)
    cur_cv, cur_pv = current_history_versions()
    protected_keys = batch_protected_teacher_history_keys(caller.db, user.id, [body.id])
    req_cv = (body.cacheVersion or "").strip() or None
    req_pv = (body.policyVersion or "").strip() or None
    if req_pv is None and body.sampleId:
        canonical_sample = load_canonical_public_sample(body.sampleId)
        if canonical_sample is not None and scene3d_content_digest(body.envelope) == canonical_sample["digest"]:
            req_cv = req_cv or cur_cv
            req_pv = canonical_sample["revision"]
    if existing is not None:
        was_hidden = existing.history_hidden_at is not None
        keep_hidden = bool(body.hidden and was_hidden)
        existing.title = body.title.strip() or existing.title
        if body.sampleId is not None:
            existing.sample_id = body.sampleId
        existing.simulation_id = body.simulationId
        existing.domain = body.domain
        existing.envelope_json = env_json
        if body.originalInput is not None:
            existing.original_input = body.originalInput
        existing.last_cursor = max(0, body.lastCursor)
        if body.stepCount > 0:
            existing.step_count = body.stepCount
        existing.visual_mode = visual_mode
        if req_cv is not None:
            existing.cache_version = req_cv
        if req_pv is not None:
            existing.policy_version = req_pv
        existing.updated_at = now
        existing.last_viewed_at = now
        if not keep_hidden:
            existing.history_hidden_at = None
        caller.db.flush()
        if was_hidden and not keep_hidden:
            prune_unreferenced_history_lru(
                caller.db,
                user.id,
                _MAX_HISTORY_PER_USER,
                preserve_hidden_keys={body.id} if body.hidden else None,
            )
        meta = evaluate_history_refresh_eligibility(
            existing,
            current_cache_version=cur_cv,
            current_policy_version=cur_pv,
            teacher_protected_keys=protected_keys,
        )
        return {"item": _history_public(existing, audience=audience, refresh_meta=meta)}

    row = LearningHistoryEntry(
        user_id=user.id,
        history_key=body.id,
        sample_id=body.sampleId,
        title=body.title.strip(),
        simulation_id=body.simulationId,
        domain=body.domain,
        envelope_json=env_json,
        original_input=body.originalInput,
        last_cursor=max(0, body.lastCursor),
        step_count=max(0, body.stepCount),
        visual_mode=visual_mode,
        cache_version=req_cv,
        policy_version=req_pv,
        created_at=now,
        updated_at=now,
        last_viewed_at=now,
        history_hidden_at=_now() if body.hidden else None,
    )
    caller.db.add(row)
    caller.db.flush()

    prune_unreferenced_history_lru(
        caller.db,
        user.id,
        _MAX_HISTORY_PER_USER,
        preserve_hidden_keys={body.id} if body.hidden else None,
    )

    meta = evaluate_history_refresh_eligibility(
        row,
        current_cache_version=cur_cv,
        current_policy_version=cur_pv,
        teacher_protected_keys=protected_keys,
    )
    return {"item": _history_public(row, audience=audience, refresh_meta=meta)}


@router.post("/history/refresh-local")
async def refresh_local_guest_history(
    body: RefreshLocalHistoryBody,
    request: Request,
    caller: Caller = depends_caller(),
):
    """Làm mới lười an toàn cho bản ghi lịch sử cục bộ của khách (0 trừ lượt thử khách).

    - Giới hạn tốc độ chặt theo IP (`history_refresh_local`); chỉ chấp nhận bản ghi hình học cũ
      có `legacyPolicyVersion` khác chính sách hiện hành (hoặc thiếu).
    - Chỉ dựng lại đề mà chính máy chủ đã từng giải (`solved_here_before`); đề mới phải qua `/api/analyze` để tính lượt.
    - Tái sử dụng `SimulationCache` hợp lệ, kiểm chứng liên tục trước khi trả về, và luôn chiếu
      theo quyền `student` (Mode A zero-leak); trả `preserved_legacy` nếu làm mới thất bại.
    """
    from app.accounts.history_refresh import (
        current_history_versions,
        is_valid_history_key,
        solved_here_before,
        validate_refreshed_geometry_envelope,
    )
    from app.ai.response_projection import project_api_response_for_role
    from app.main import _analyze_hybrid_route, hybrid_route_mode

    enforce_not_in_maintenance(caller.db, caller.user)
    _consume_auth_rate_limit("history_refresh_local", request, body.historyKey)
    if not is_valid_history_key(body.historyKey):
        raise HTTPException(400, "Mã bản ghi lịch sử không hợp lệ.")
    if body.legacySimulationId != "generic.semantic_program":
        return {"status": "skipped", "reason": "NON_GEOMETRY"}

    cur_cv, cur_pv = current_history_versions()
    leg_cv = (body.legacyCacheVersion or "").strip() or None
    leg_pv = (body.legacyPolicyVersion or "").strip() or None
    if leg_cv == cur_cv and leg_pv == cur_pv:
        return {
            "status": "up_to_date",
            "reason": None,
            "cacheVersion": cur_cv,
            "policyVersion": cur_pv,
        }

    prompt = body.originalInput.strip()
    if len(prompt) < 10:
        return {"status": "skipped", "reason": "MISSING_ORIGINAL_INPUT"}
    if not solved_here_before(caller.db, prompt):
        return {
            "status": "preserved_legacy",
            "reason": "NOT_SOLVED_BEFORE",
            "cacheVersion": cur_cv,
            "policyVersion": cur_pv,
        }
    caller.db.rollback()          # no read snapshot may stay open while the analysis writes the cache

    try:
        resp = await _analyze_hybrid_route(
            text=prompt,
            mode=hybrid_route_mode(),
            api_key=None,
            algosim_session=None,
        )
    except Exception:
        return {
            "status": "preserved_legacy",
            "reason": "REFRESH_EXECUTION_ERROR",
            "cacheVersion": cur_cv,
            "policyVersion": cur_pv,
        }

    if getattr(resp, "status_code", 500) != 200:
        return {
            "status": "preserved_legacy",
            "reason": f"HTTP_{getattr(resp, 'status_code', 500)}",
            "cacheVersion": cur_cv,
            "policyVersion": cur_pv,
        }

    try:
        raw_payload = json.loads(resp.body.decode("utf-8"))
    except Exception:
        return {
            "status": "preserved_legacy",
            "reason": "INVALID_JSON",
            "cacheVersion": cur_cv,
            "policyVersion": cur_pv,
        }

    ok_valid, valid_reason = validate_refreshed_geometry_envelope(raw_payload)
    if not ok_valid:
        return {
            "status": "preserved_legacy",
            "reason": valid_reason,
            "cacheVersion": cur_cv,
            "policyVersion": cur_pv,
        }

    projected_payload = project_api_response_for_role(raw_payload, audience="student")
    cache_state = resp.headers.get("X-Algosim-Cache", "none") if hasattr(resp, "headers") else "none"
    return {
        "status": "refreshed",
        "reason": None,
        "cacheState": cache_state,
        "cacheVersion": cur_cv,
        "policyVersion": cur_pv,
        "envelope": projected_payload.get("envelope"),
        "rawAnalyzePayload": projected_payload,
    }


@router.post("/history/{history_key}/refresh")
async def refresh_learning_history_entry(
    history_key: str,
    caller: Caller = depends_caller(),
):
    """Làm mới lười an toàn một mô phỏng lịch sử đã lỗi thời theo phiên bản dựng hình hiện hành.

    - Đối với bài mẫu thư viện (`canonical_sample`) chưa bị giáo viên chỉnh sửa: đối chiếu và cập nhật
      trực tiếp từ danh mục bài mẫu đã kiểm chứng (0 gọi pipeline live, 0 trừ hạn mức).
    - Đối với bài toán sinh tự động (`live_pipeline`): không trừ hạn mức ngày, ưu tiên tái sử dụng
      `SimulationCache`, kiểm chứng liên tục trước khi ghi đè tại chỗ, bảo toàn dữ liệu cũ nếu thất bại.
    - Tuyệt đối không ghi đè bài đã được giáo viên chỉnh sửa/duyệt (`TEACHER_STEP_EDITS`), miền ngoài
      hình học hoặc `shared_simulations`.
    - Giữ nguyên `history_key`, `created_at`, `original_input`, `title`, `visual_mode`, `history_hidden_at`.
    """
    from app.accounts.history_refresh import (
        batch_protected_teacher_history_keys,
        count_scene_steps,
        current_history_versions,
        evaluate_history_refresh_eligibility,
        extract_prompt_for_refresh,
        is_valid_history_key,
        load_canonical_public_sample,
        solved_here_before,
        validate_refreshed_geometry_envelope,
    )
    from app.ai.response_projection import project_api_response_for_role, resolve_audience_for_user
    from app.library.service import lock_user_for_library_mutation
    from app.main import _analyze_hybrid_route, hybrid_route_mode
    from app.persistence.library_models import SavedSimulation

    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    if not is_valid_history_key(history_key):
        raise HTTPException(400, "Mã bản ghi lịch sử không hợp lệ.")

    row = caller.db.execute(
        select(LearningHistoryEntry).where(
            LearningHistoryEntry.user_id == user.id,
            LearningHistoryEntry.history_key == history_key,
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Không tìm thấy mục lịch sử.")

    audience = resolve_audience_for_user(caller.db, user)
    cur_cv, cur_pv = current_history_versions()
    protected_keys = batch_protected_teacher_history_keys(caller.db, user.id, [row.history_key])
    meta = evaluate_history_refresh_eligibility(
        row,
        current_cache_version=cur_cv,
        current_policy_version=cur_pv,
        teacher_protected_keys=protected_keys,
    )
    if meta["protectedReason"] is not None:
        return {
            "status": "skipped",
            "reason": meta["protectedReason"],
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }
    if not meta["isOutdated"]:
        return {
            "status": "up_to_date",
            "reason": None,
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    # Nhánh 1 (§5.1): Bản sao lịch sử của bài mẫu thư viện đã lỗi thời → cập nhật từ danh mục chuẩn,
    # KHÔNG chạy lại pipeline live và vẫn giữ nguyên danh tính bản ghi lịch sử.
    if meta.get("refreshKind") == "canonical_sample" and meta.get("sampleId"):
        canonical = load_canonical_public_sample(meta["sampleId"])
        if canonical is None:
            return {
                "status": "preserved_legacy",
                "reason": "CANONICAL_SAMPLE_UNAVAILABLE",
                "item": _history_public(row, audience=audience, refresh_meta=meta),
            }
        if not lock_user_for_library_mutation(caller.db, user.id):
            raise HTTPException(401, "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
        fresh_row = caller.db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == user.id,
                LearningHistoryEntry.history_key == history_key,
            )
        ).scalar_one_or_none()
        if fresh_row is None:
            raise HTTPException(404, "Không tìm thấy mục lịch sử.")
        protected_recheck = batch_protected_teacher_history_keys(caller.db, user.id, [fresh_row.history_key])
        if fresh_row.history_key in protected_recheck:
            meta_re = evaluate_history_refresh_eligibility(
                fresh_row,
                current_cache_version=cur_cv,
                current_policy_version=cur_pv,
                teacher_protected_keys=protected_recheck,
            )
            return {
                "status": "skipped",
                "reason": meta_re["protectedReason"] or "TEACHER_STEP_EDITS",
                "item": _history_public(fresh_row, audience=audience, refresh_meta=meta_re),
            }
        refreshed_env = dict(canonical["envelope"])
        if fresh_row.title and fresh_row.title.strip():
            refreshed_env["title"] = fresh_row.title.strip()
        new_step_count = int(canonical["step_count"] or count_scene_steps(refreshed_env))
        clamped_cursor = min(max(0, fresh_row.last_cursor), max(0, new_step_count - 1)) if new_step_count > 0 else 0
        now = _view_time(caller.db, user.id)
        fresh_row.sample_id = canonical["id"]
        fresh_row.envelope_json = json.dumps(refreshed_env, ensure_ascii=False)
        fresh_row.simulation_id = str(refreshed_env.get("simulation_id") or fresh_row.simulation_id)
        fresh_row.step_count = new_step_count if new_step_count > 0 else fresh_row.step_count
        fresh_row.last_cursor = clamped_cursor
        fresh_row.cache_version = cur_cv
        fresh_row.policy_version = canonical["revision"]
        fresh_row.updated_at = now
        if new_step_count > 0:
            saved_links = (
                caller.db.execute(
                    select(SavedSimulation).where(
                        SavedSimulation.user_id == user.id,
                        SavedSimulation.source_kind == "personal_history",
                        SavedSimulation.source_ref == fresh_row.history_key,
                    )
                )
                .scalars()
                .all()
            )
            for sl in saved_links:
                sl.step_count = new_step_count
                sl.updated_at = now
        caller.db.flush()
        updated_meta = evaluate_history_refresh_eligibility(
            fresh_row,
            current_cache_version=cur_cv,
            current_policy_version=cur_pv,
            teacher_protected_keys=protected_recheck,
        )
        return {
            "status": "refreshed",
            "reason": None,
            "cacheState": "canonical_sample",
            "item": _history_public(fresh_row, audience=audience, refresh_meta=updated_meta),
        }

    prompt = extract_prompt_for_refresh(row)
    if not prompt:
        return {
            "status": "skipped",
            "reason": "MISSING_ORIGINAL_INPUT",
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    if not solved_here_before(caller.db, prompt):
        return {
            "status": "preserved_legacy",
            "reason": "NOT_SOLVED_BEFORE",
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    # Release any SQLite read snapshot before `_analyze_hybrid_route` touches `SimulationCache`.
    caller.db.rollback()

    try:
        resp = await _analyze_hybrid_route(
            text=prompt,
            mode=hybrid_route_mode(),
            api_key=None,
            algosim_session=None,
        )
    except Exception:
        return {
            "status": "preserved_legacy",
            "reason": "REFRESH_EXECUTION_ERROR",
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    if getattr(resp, "status_code", 500) != 200:
        return {
            "status": "preserved_legacy",
            "reason": f"HTTP_{getattr(resp, 'status_code', 500)}",
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    try:
        raw_payload = json.loads(resp.body.decode("utf-8"))
    except Exception:
        return {
            "status": "preserved_legacy",
            "reason": "INVALID_JSON",
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    ok_valid, valid_reason = validate_refreshed_geometry_envelope(raw_payload)
    if not ok_valid:
        return {
            "status": "preserved_legacy",
            "reason": valid_reason,
            "item": _history_public(row, audience=audience, refresh_meta=meta),
        }

    # Re-verify user lock & protection immediately before mutating DB row in place
    if not lock_user_for_library_mutation(caller.db, user.id):
        raise HTTPException(401, "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    fresh_row = caller.db.execute(
        select(LearningHistoryEntry).where(
            LearningHistoryEntry.user_id == user.id,
            LearningHistoryEntry.history_key == history_key,
        )
    ).scalar_one_or_none()
    if fresh_row is None:
        raise HTTPException(404, "Không tìm thấy mục lịch sử.")
    protected_recheck = batch_protected_teacher_history_keys(caller.db, user.id, [fresh_row.history_key])
    if fresh_row.history_key in protected_recheck:
        meta_re = evaluate_history_refresh_eligibility(
            fresh_row,
            current_cache_version=cur_cv,
            current_policy_version=cur_pv,
            teacher_protected_keys=protected_recheck,
        )
        return {
            "status": "skipped",
            "reason": meta_re["protectedReason"] or "TEACHER_STEP_EDITS",
            "item": _history_public(fresh_row, audience=audience, refresh_meta=meta_re),
        }

    refreshed_env = dict(raw_payload["envelope"])
    if fresh_row.original_input and not refreshed_env.get("problem_statement"):
        refreshed_env["problem_statement"] = fresh_row.original_input
    if fresh_row.title and fresh_row.title.strip():
        refreshed_env["title"] = fresh_row.title.strip()

    new_step_count = count_scene_steps(refreshed_env)
    clamped_cursor = min(max(0, fresh_row.last_cursor), max(0, new_step_count - 1)) if new_step_count > 0 else 0
    now = _view_time(caller.db, user.id)

    fresh_row.envelope_json = json.dumps(refreshed_env, ensure_ascii=False)
    fresh_row.simulation_id = str(refreshed_env.get("simulation_id") or fresh_row.simulation_id)
    fresh_row.step_count = new_step_count if new_step_count > 0 else fresh_row.step_count
    fresh_row.last_cursor = clamped_cursor
    fresh_row.cache_version = cur_cv
    fresh_row.policy_version = cur_pv
    fresh_row.updated_at = now
    # Preserve `id`, `history_key`, `created_at`, `original_input`, `title`, `visual_mode`, `history_hidden_at`.
    if new_step_count > 0:
        saved_links = (
            caller.db.execute(
                select(SavedSimulation).where(
                    SavedSimulation.user_id == user.id,
                    SavedSimulation.source_kind == "personal_history",
                    SavedSimulation.source_ref == fresh_row.history_key,
                )
            )
            .scalars()
            .all()
        )
        for sl in saved_links:
            sl.step_count = new_step_count
            sl.updated_at = now

    caller.db.flush()

    projected_payload = project_api_response_for_role(raw_payload, audience=audience)
    updated_meta = evaluate_history_refresh_eligibility(
        fresh_row,
        current_cache_version=cur_cv,
        current_policy_version=cur_pv,
        teacher_protected_keys=protected_recheck,
    )
    cache_state = resp.headers.get("X-Algosim-Cache", "none") if hasattr(resp, "headers") else "none"
    return {
        "status": "refreshed",
        "reason": None,
        "cacheState": cache_state,
        "item": _history_public(fresh_row, audience=audience, refresh_meta=updated_meta),
        "rawAnalyzePayload": projected_payload,
    }


@router.patch("/history/{history_key}")
def touch_learning_history(
    history_key: str,
    body: TouchHistoryBody,
    caller: Caller = depends_caller(),
):
    """Cập nhật bước dựng / chế độ xem của một mục lịch sử thuộc người dùng hiện tại."""
    from app.library.service import lock_user_for_library_mutation

    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    if not lock_user_for_library_mutation(caller.db, user.id):
        raise HTTPException(401, "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    row = caller.db.execute(
        select(LearningHistoryEntry).where(
            LearningHistoryEntry.user_id == user.id,
            LearningHistoryEntry.history_key == history_key,
            LearningHistoryEntry.history_hidden_at.is_(None),
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Không tìm thấy mục lịch sử.")

    now = _view_time(caller.db, user.id)
    if body.lastCursor is not None:
        row.last_cursor = max(0, body.lastCursor)
    if body.stepCount is not None and body.stepCount > 0:
        row.step_count = body.stepCount
    if body.visualMode is not None:
        row.visual_mode = "3d" if body.visualMode == "3d" else "2d"
    row.updated_at = now
    row.last_viewed_at = now
    caller.db.flush()
    from app.ai.response_projection import resolve_audience_for_user

    audience = resolve_audience_for_user(caller.db, user)
    return {"item": _history_public(row, audience=audience)}


@router.delete("/history/{history_key}")
def delete_learning_history_item(
    history_key: str, caller: Caller = depends_caller()
):
    """Xóa một mục khỏi lịch sử tự học cá nhân (DP-2: không xóa Personal Library hay thu hồi share)."""
    from app.library.service import (
        has_saved_simulations_table,
        lock_user_for_library_mutation,
    )
    from app.persistence.library_models import SavedSimulation

    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    if not lock_user_for_library_mutation(caller.db, user.id):
        raise HTTPException(401, "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    row = caller.db.execute(
        select(LearningHistoryEntry).where(
            LearningHistoryEntry.user_id == user.id,
            LearningHistoryEntry.history_key == history_key,
            LearningHistoryEntry.history_hidden_at.is_(None),
        )
    ).scalar_one_or_none()
    if row is None:
        raise HTTPException(404, "Không tìm thấy mục lịch sử.")

    is_saved = False
    if has_saved_simulations_table(caller.db):
        is_saved = (
            caller.db.execute(
                select(SavedSimulation.id).where(
                    SavedSimulation.user_id == user.id,
                    SavedSimulation.source_kind == "personal_history",
                    SavedSimulation.source_ref == history_key,
                )
            ).first()
            is not None
        )
    if is_saved:
        row.history_hidden_at = _now()
    else:
        caller.db.delete(row)
    caller.db.flush()
    return {"ok": True}


@router.delete("/history")
def clear_learning_history(caller: Caller = depends_caller()):
    """Xóa toàn bộ mục hiển thị khỏi lịch sử tự học cá nhân (bảo toàn Personal Library & active shares)."""
    from app.library.service import (
        has_saved_simulations_table,
        lock_user_for_library_mutation,
    )
    from app.persistence.library_models import SavedSimulation

    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    if not lock_user_for_library_mutation(caller.db, user.id):
        raise HTTPException(401, "Tài khoản hoặc phiên đăng nhập không còn hợp lệ.")
    rows = (
        caller.db.execute(
            select(LearningHistoryEntry).where(
                LearningHistoryEntry.user_id == user.id,
                LearningHistoryEntry.history_hidden_at.is_(None),
            )
        )
        .scalars()
        .all()
    )
    saved_keys: set[str] = set()
    if has_saved_simulations_table(caller.db):
        saved_keys = set(
            caller.db.execute(
                select(SavedSimulation.source_ref).where(
                    SavedSimulation.user_id == user.id,
                    SavedSimulation.source_kind == "personal_history",
                )
            )
            .scalars()
            .all()
        )
    count = len(rows)
    now = _now()
    for r in rows:
        if r.history_key in saved_keys:
            r.history_hidden_at = now
        else:
            caller.db.delete(r)
    caller.db.flush()
    return {"ok": True, "deleted": count}


# ── HỒ SƠ CÁ NHÂN, KHÔI PHỤC MẬT KHẨU & QUẢN TRỊ HỆ THỐNG (AXO V2.7 PHASE D.1) ──

class UpdateProfileBody(BaseModel):
    displayName: str = Field(min_length=1, max_length=120)
    school: str | None = None
    grade: str | None = None
    className: str | None = None
    workplace: str | None = None
    subject: str | None = None


class ForgotPasswordBody(BaseModel):
    email: str


class VerifyRecoveryCodeBody(BaseModel):
    email: str
    code: str = Field(max_length=16)


class ResetPasswordBody(BaseModel):
    token: str | None = None
    email: str | None = None
    newPassword: str


class AdminCreateUserBody(BaseModel):
    email: str
    displayName: str
    password: str | None = None
    role: str = "student"
    school: str | None = None
    grade: str | None = None
    className: str | None = None
    workplace: str | None = None
    subject: str | None = None
    adminNote: str | None = None
    status: str | None = None
    customDailyLimit: int | None = None
    dailyLimit: int | None = None
    tokenCap: int | None = None


class AdminUpdateUserBody(BaseModel):
    displayName: str | None = None
    role: str | None = None
    status: str | None = None
    isSuspended: bool | None = None
    mustChangePassword: bool | None = None
    school: str | None = None
    grade: str | None = None
    className: str | None = None
    workplace: str | None = None
    subject: str | None = None
    adminNote: str | None = None
    customDailyLimit: int | None = Field(default=None, ge=1, le=1000)
    dailyLimit: int | None = Field(default=None, ge=1, le=1000)
    resetCustomDailyLimit: bool = False
    tokenCap: int | None = Field(default=None, ge=1000, le=10000000)
    bonusQuotaToday: int | None = Field(default=None, ge=0, le=500)

    @field_validator("customDailyLimit", "dailyLimit", "tokenCap", "bonusQuotaToday", mode="before")
    @classmethod
    def _reject_bool_or_non_int(cls, v: Any) -> Any:
        if v is None:
            return v
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("Giá trị số nguyên không hợp lệ.")
        return v


MAX_ADMIN_BULK_BATCH = 50


class AdminBulkUsersBody(BaseModel):
    action: Literal["lock", "unlock", "delete", "set_quota"]
    userIds: list[int] = Field(max_length=500)
    dailyLimit: int | None = Field(default=None, ge=1, le=500)
    resetToDefault: bool = False


class AdminSystemSettingsBody(BaseModel):
    studentDailyLimit: int | None = Field(default=None, ge=1, le=500)
    teacherDailyLimit: int | None = Field(default=None, ge=1, le=1000)
    studentTokenLimit: int | None = Field(default=None, ge=1000)
    teacherTokenLimit: int | None = Field(default=None, ge=1000)
    studentRpmLimit: int | None = Field(default=None, ge=1, le=120)
    teacherRpmLimit: int | None = Field(default=None, ge=1, le=120)
    monthlyBudgetVnd: int | None = Field(default=None, ge=0)
    budgetCapMode: str | None = None
    guestTrialLimit: int | None = Field(default=None, ge=0, le=20)
    teacherVerifyMode: str | None = None
    maintenanceMode: bool | None = None
    allowNewRegistrations: bool | None = None
    # Các khóa tương thích trực tiếp với giao diện Quản trị V2.7/V2.8
    studentDailyRequests: int | None = Field(default=None, ge=1, le=500)
    teacherDailyRequests: int | None = Field(default=None, ge=1, le=1000)
    studentDailyTokens: int | None = Field(default=None, ge=1000)
    teacherDailyTokens: int | None = Field(default=None, ge=1000)
    studentRatePerMin: int | None = Field(default=None, ge=1, le=120)
    teacherRatePerMin: int | None = Field(default=None, ge=1, le=120)
    vndBudgetRaw: str | None = None
    autoCutoffEnabled: bool | None = None
    settings: dict[str, Any] | None = None

    @field_validator(
        "studentDailyLimit",
        "teacherDailyLimit",
        "studentTokenLimit",
        "teacherTokenLimit",
        "studentRpmLimit",
        "teacherRpmLimit",
        "monthlyBudgetVnd",
        "guestTrialLimit",
        "studentDailyRequests",
        "teacherDailyRequests",
        "studentDailyTokens",
        "teacherDailyTokens",
        "studentRatePerMin",
        "teacherRatePerMin",
        mode="before",
    )
    @classmethod
    def _reject_bool_or_non_int(cls, v: Any) -> Any:
        if v is None:
            return v
        if isinstance(v, bool) or not isinstance(v, int):
            raise ValueError("Giá trị số nguyên không hợp lệ.")
        return v

    @field_validator("autoCutoffEnabled", "maintenanceMode", "allowNewRegistrations", mode="before")
    @classmethod
    def _reject_non_bool(cls, v: Any) -> Any:
        if v is None:
            return v
        if not isinstance(v, bool):
            raise ValueError("Giá trị boolean không hợp lệ.")
        return v


_security_log = logging.getLogger("algosim.security")

#: Câu trả lời trung tính duy nhất của "Quên mật khẩu" — không tiết lộ email có tồn tại hay đủ điều kiện hay không.
RECOVERY_NEUTRAL_MESSAGE = (
    "Nếu địa chỉ email đủ điều kiện khôi phục tài khoản, bạn sẽ nhận được hướng dẫn đặt lại mật khẩu."
)
_RECOVERY_UNAVAILABLE_MESSAGE = (
    "Tính năng gửi hướng dẫn khôi phục qua email hiện chưa được bật trên hệ thống này. "
    "Vui lòng liên hệ giáo viên hoặc quản trị viên để được hỗ trợ đặt lại mật khẩu."
)
_INVALID_RESET_TOKEN = "Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn. Vui lòng yêu cầu liên kết mới."
_INVALID_VERIFY_TOKEN = "Liên kết xác minh email không hợp lệ, đã được dùng hoặc đã hết hạn."
_INVALID_RECOVERY_OTP = "Mã khôi phục không đúng hoặc đã hết hạn. Vui lòng kiểm tra lại hoặc yêu cầu gửi lại mã mới."
_OTP_EXPIRED_MESSAGE = "Mã khôi phục đã hết hạn. Vui lòng yêu cầu gửi lại mã mới."
_OTP_EXHAUSTED_MESSAGE = "Mã đã hết hiệu lực do nhập sai quá số lần cho phép. Vui lòng yêu cầu gửi lại mã mới."
_INVALID_VERIFY_OTP = "Mã xác minh không đúng hoặc đã hết hạn. Vui lòng kiểm tra lại."
_VERIFY_OTP_EXPIRED_MESSAGE = "Mã xác minh đã hết hạn. Vui lòng yêu cầu gửi lại mã xác minh mới."
#: Khoảng tối thiểu giữa hai thư cùng mục đích cho một tài khoản (lưu bền trong CSDL nên đúng cả khi nhiều worker).
_EMAIL_COOLDOWN = timedelta(seconds=60)


def _app_link(path: str, **query: str) -> str | None:
    """Liên kết tuyệt đối dựng từ `ALGOSIM_PUBLIC_APP_URL` cố định — không bao giờ từ Host header."""
    base = mailer.public_app_url()
    if base is None:
        return None
    return f"{base}{path}" + (f"?{urlencode(query)}" if query else "")


def _email_cooldown_remaining(db, user_id: int, purpose: str) -> int:
    stmt = select(func.max(AuthToken.created_at)).where(
        AuthToken.user_id == user_id,
        AuthToken.purpose == purpose,
    )
    if purpose == tokens.PURPOSE_ACCOUNT_ACTIVATION:
        stmt = stmt.where(AuthToken.revoked_at.is_(None))
    latest = db.execute(stmt).scalar_one_or_none()
    if latest is None:
        return 0
    remaining = (latest + _EMAIL_COOLDOWN) - tokens.utcnow()
    return max(0, int(remaining.total_seconds()) + 1) if remaining.total_seconds() > 0 else 0


_SQLITE_RECOVERY_LOCKS_GUARD = threading.Lock()
_SQLITE_RECOVERY_LOCKS: dict[int, threading.RLock] = {}


def _lock_user_for_recovery(db, user_id: int) -> None:
    """Tuần tự hóa các giao dịch phát hành/xác minh/tiêu thụ khôi phục mật khẩu trên PostgreSQL theo tài khoản."""
    bind = db.get_bind() if hasattr(db, "get_bind") else None
    if bind is not None and bind.dialect.name == "postgresql":
        db.execute(select(User.id).where(User.id == user_id).with_for_update()).scalar_one_or_none()


@contextlib.contextmanager
def _user_recovery_lock(db, user_id: int):
    """Tuần tự hóa các thao tác khôi phục/xác minh theo tài khoản trên cả PostgreSQL (FOR UPDATE) và SQLite (per-user RLock)."""
    bind = db.get_bind() if hasattr(db, "get_bind") else None
    if bind is not None and bind.dialect.name == "postgresql":
        _lock_user_for_recovery(db, user_id)
        yield
        return
    if bind is not None and bind.dialect.name == "sqlite":
        with _SQLITE_RECOVERY_LOCKS_GUARD:
            lock = _SQLITE_RECOVERY_LOCKS.get(user_id)
            if lock is None:
                lock = threading.RLock()
                _SQLITE_RECOVERY_LOCKS[user_id] = lock
        with lock:
            # Kết thúc snapshot đọc trước lock để giao dịch thấy đầy đủ thay đổi đã commit từ luồng trước.
            db.rollback()
            yield
        return
    yield


def _active_unconsumed_token_ids(db, user_id: int, purposes: tuple[str, ...]) -> tuple[int, ...]:
    rows = (
        db.execute(
            select(AuthToken.id).where(
                AuthToken.user_id == user_id,
                AuthToken.purpose.in_(purposes),
                AuthToken.revoked_at.is_(None),
                AuthToken.consumed_at.is_(None),
            )
        )
        .scalars()
        .all()
    )
    return tuple(int(r) for r in rows)


def _send_email_with_token_rollback(
    msg: mailer.OutgoingEmail,
    *,
    user_id: int,
    revoke_purposes: tuple[str, ...],
    token_ids: tuple[int, ...] | None = None,
) -> None:
    """Gửi thư trong tác vụ nền; nếu nhà cung cấp không chấp nhận (`status != 'accepted'`), dọn đúng token vừa phát
    hành để người dùng không bị kẹt 60 giây cooldown và không xóa nhầm token mới hơn từ một request song song."""
    res = mailer.send_email(msg)
    if (
        isinstance(res, mailer.SendResult)
        and mailer.is_definite_non_delivery(res)
        and revoke_purposes
    ):
        with SessionLocal() as db:
            stmt = delete(AuthToken).where(
                AuthToken.user_id == user_id,
                AuthToken.purpose.in_(revoke_purposes),
                AuthToken.revoked_at.is_(None),
                AuthToken.consumed_at.is_(None),
            )
            if token_ids:
                stmt = stmt.where(AuthToken.id.in_(token_ids))
            db.execute(stmt)
            db.commit()
        _security_log.warning(
            "email_delivery_failed_token_rollback user_id=%s status=%s reason=%s",
            user_id,
            res.status,
            res.reason,
        )


def _queue_verification_email(db, user: User, background_tasks: BackgroundTasks) -> str:
    """Phát hành token liên kết + mã OTP 6 chữ số xác minh và xếp 1 thư vào hàng gửi. Trả trạng thái máy."""
    if user.role == "admin":
        return "not_applicable"
    if not mailer.email_available():
        return "unavailable"
    base_url = mailer.public_app_url()
    if base_url is None:
        return "unavailable"
    raw = tokens.issue_token(db, user=user, purpose=tokens.PURPOSE_EMAIL_VERIFICATION)
    otp_code = tokens.issue_otp_code(db, user=user, purpose=tokens.PURPOSE_EMAIL_VERIFICATION_OTP)
    purposes = (
        tokens.PURPOSE_EMAIL_VERIFICATION,
        tokens.PURPOSE_EMAIL_VERIFICATION_OTP,
    )
    link = _app_link("/verify-email", token=raw)
    if link is None:
        return "unavailable"
    issued_ids = _active_unconsumed_token_ids(db, user.id, purposes)
    ttl = int(tokens.token_ttl(tokens.PURPOSE_EMAIL_VERIFICATION).total_seconds() // 60)
    otp_ttl = int(tokens.token_ttl(tokens.PURPOSE_EMAIL_VERIFICATION_OTP).total_seconds() // 60)
    background_tasks.add_task(
        _send_email_with_token_rollback,
        email_templates.verification_email(
            to=user.email,
            display_name=user.display_name,
            link=link,
            ttl_minutes=ttl,
            otp_code=otp_code,
            otp_ttl_minutes=otp_ttl,
        ),
        user_id=user.id,
        revoke_purposes=purposes,
        token_ids=issued_ids,
    )
    return "queued"


def _queue_password_changed_email(user: User, background_tasks: BackgroundTasks) -> None:
    login_url = _app_link("/login")
    if login_url is None or not mailer.email_available():
        return
    background_tasks.add_task(mailer.send_email, email_templates.password_changed_email(to=user.email, login_url=login_url))


_CSV_FORMULA_RE = re.compile(r"^(?:[\s]*[=+\-@]|[\t\r\n])")


def _csv_safe_cell(value: Any) -> str:
    text = "" if value is None else str(value)
    if text and _CSV_FORMULA_RE.match(text):
        return "'" + text
    return text


@router.patch("/auth/profile")
def update_profile(
    body: UpdateProfileBody,
    request: Request,
    response: Response,
    caller: Caller = depends_caller(),
):
    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    clean_name = body.displayName.strip()
    if not clean_name:
        raise HTTPException(400, "Tên hiển thị không được để trống.")
    user.display_name = clean_name[:120]
    meta_row = _ensure_user_meta_row(caller.db, user.id)
    if body.school is not None:
        meta_row.school = body.school.strip()[:160]
    if body.grade is not None:
        meta_row.grade = body.grade.strip()[:40]
    if body.className is not None:
        meta_row.class_name = body.className.strip()[:60]
    if body.workplace is not None:
        meta_row.workplace = body.workplace.strip()[:160]
    if body.subject is not None:
        meta_row.subject = body.subject.strip()[:120]
    meta_row.updated_at = datetime.now(timezone.utc)
    caller.db.flush()
    auth = _ensure_session(caller.db, caller.auth, response, request=request)
    return _me_payload(caller, auth)


@router.get("/auth/recovery-status")
def recovery_status():
    """Trạng thái khả dụng của kênh gửi email khôi phục mật khẩu (không lộ cấu hình nội bộ)."""
    return {
        "emailRecoveryAvailable": mailer.email_available(),
    }


@router.post("/auth/forgot-password")
def forgot_password(
    body: ForgotPasswordBody,
    request: Request,
    background_tasks: BackgroundTasks,
    caller: Caller = depends_caller(),
):
    enforce_not_in_maintenance(caller.db, caller.user)
    clean_email = service.normalize_email(body.email)
    _consume_auth_rate_limit("forgot_password", request, clean_email)
    if not clean_email or "@" not in clean_email or len(clean_email) > 254:
        raise HTTPException(400, "Vui lòng nhập địa chỉ email hợp lệ.")

    if not mailer.email_available():
        return {
            "ok": True,
            "smtpConfigured": False,
            "deliveryStatus": "BLOCKED_EXTERNAL_CONFIGURATION",
            "message": _RECOVERY_UNAVAILABLE_MESSAGE,
        }

    _ensure_admin_tables(caller.db)
    peek_user = caller.db.execute(select(User).where(User.email == clean_email)).scalar_one_or_none()
    target_uid = int(peek_user.id) if (peek_user is not None and peek_user.role != "admin") else None
    if target_uid is not None:
        with _user_recovery_lock(caller.db, target_uid):
            user = caller.db.get(User, target_uid)
            meta_row = _get_user_meta_row(caller.db, user.id) if user is not None else None
            eligible = (
                user is not None
                # Admin không khôi phục qua kênh công khai — chỉ qua `scripts/manage_admin.py` trên máy chủ.
                and user.role != "admin"
                and not (meta_row is not None and meta_row.status in ("suspended", "pending_activation"))
                and _email_cooldown_remaining(caller.db, user.id, tokens.PURPOSE_PASSWORD_RESET) == 0
            )
            link = None
            otp_code = None
            if eligible and mailer.public_app_url() is not None:
                tokens.revoke_password_reset_artifacts(caller.db, user.id)
                raw = tokens.issue_token(caller.db, user=user, purpose=tokens.PURPOSE_PASSWORD_RESET)
                otp_code = tokens.issue_otp_code(caller.db, user=user, purpose=tokens.PURPOSE_PASSWORD_RESET_OTP)
                link = _app_link("/reset", reset_token=raw)
            if eligible and link is not None and otp_code is not None:
                reset_purposes = (
                    tokens.PURPOSE_PASSWORD_RESET,
                    tokens.PURPOSE_PASSWORD_RESET_OTP,
                )
                issued_ids = _active_unconsumed_token_ids(caller.db, user.id, reset_purposes)
                ttl = int(tokens.token_ttl(tokens.PURPOSE_PASSWORD_RESET).total_seconds() // 60)
                otp_ttl = int(tokens.token_ttl(tokens.PURPOSE_PASSWORD_RESET_OTP).total_seconds() // 60)
                meta = _ensure_user_meta_row(caller.db, user.id)
                meta.password_reset_requested_at = datetime.now(timezone.utc).strftime("%d/%m/%Y · %H:%M")
                caller.db.flush()
                background_tasks.add_task(
                    _send_email_with_token_rollback,
                    email_templates.password_reset_email(
                        to=user.email,
                        link=link,
                        ttl_minutes=ttl,
                        otp_code=otp_code,
                        otp_ttl_minutes=otp_ttl,
                    ),
                    user_id=user.id,
                    revoke_purposes=reset_purposes,
                    token_ids=issued_ids,
                )
                _security_log.info("password_reset_requested user_id=%s", user.id)
            caller.db.commit()
    else:
        caller.db.commit()
    return {
        "ok": True,
        "smtpConfigured": True,
        "deliveryStatus": "REQUEST_ACCEPTED",
        "message": RECOVERY_NEUTRAL_MESSAGE,
    }


@router.post("/auth/verify-recovery-code")
def verify_recovery_code(
    body: VerifyRecoveryCodeBody,
    request: Request,
    caller: Caller = depends_caller(),
):
    """Xác minh mã khôi phục 6 chữ số theo email và cấp `resetToken` ngắn hạn (KHÔNG tạo phiên đăng nhập)."""
    enforce_not_in_maintenance(caller.db, caller.user)
    clean_email = service.normalize_email(body.email)
    _consume_auth_rate_limit("verify_recovery_code", request, clean_email)
    clean_code = (body.code or "").strip()
    if (
        not clean_email
        or "@" not in clean_email
        or len(clean_email) > 254
        or len(clean_code) != 6
        or not (clean_code.isascii() and clean_code.isdigit())
    ):
        tokens.dummy_otp_compare()
        raise HTTPException(400, _INVALID_RECOVERY_OTP)

    _ensure_admin_tables(caller.db)
    peek_user = caller.db.execute(select(User).where(User.email == clean_email)).scalar_one_or_none()
    if peek_user is None or peek_user.role == "admin":
        tokens.dummy_otp_compare()
        raise HTTPException(400, _INVALID_RECOVERY_OTP)

    target_uid = int(peek_user.id)
    with _user_recovery_lock(caller.db, target_uid):
        user = caller.db.get(User, target_uid)
        meta_row = _get_user_meta_row(caller.db, user.id) if user is not None else None
        if (
            user is None
            or user.role == "admin"
            or (meta_row is not None and meta_row.status in ("suspended", "pending_activation"))
        ):
            tokens.dummy_otp_compare()
            raise HTTPException(400, _INVALID_RECOVERY_OTP)

        rec, otp_status = tokens.verify_and_consume_otp(
            caller.db,
            user=user,
            code=clean_code,
            purpose=tokens.PURPOSE_PASSWORD_RESET_OTP,
        )
        if rec is None:
            # Bắt buộc commit bộ đếm thử sai / thu hồi challenge trước khi ném HTTPException để tránh rollback.
            # Trả CÙNG một câu trung tính cho sai/hết hạn/quá số lần để chống dò tài khoản.
            caller.db.commit()
            raise HTTPException(400, _INVALID_RECOVERY_OTP)

        _clear_auth_rate_limit("verify_recovery_code", request, clean_email)
        tokens.revoke_user_tokens(caller.db, user.id, purpose=tokens.PURPOSE_PASSWORD_RESET)
        grant = tokens.issue_token(caller.db, user=user, purpose=tokens.PURPOSE_PASSWORD_RESET_GRANT)
        expires_in = int(tokens.token_ttl(tokens.PURPOSE_PASSWORD_RESET_GRANT).total_seconds())
        caller.db.flush()
        _security_log.info("password_reset_otp_verified user_id=%s", user.id)
        caller.db.commit()
        return {
            "ok": True,
            "verified": True,
            "resetToken": grant,
            "expiresInSeconds": expires_in,
        }


@router.post("/auth/reset-password")
def reset_password(
    body: ResetPasswordBody,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    caller: Caller = depends_caller(),
):
    enforce_not_in_maintenance(caller.db, caller.user)
    _consume_auth_rate_limit("reset_password", request)
    raw_token = (body.token or "").strip()

    if raw_token:
        # Kiểm chính sách mật khẩu TRƯỚC khi tiêu thụ token: mật khẩu yếu không được làm mất liên kết/grant hợp lệ.
        try:
            check_password_policy(body.newPassword)
        except WeakPasswordError as exc:
            raise HTTPException(400, str(exc)) from exc
        _ensure_admin_tables(caller.db)
        peek_uid = tokens.peek_token_user_id(
            caller.db,
            raw_token,
            purposes=(tokens.PURPOSE_PASSWORD_RESET_GRANT, tokens.PURPOSE_PASSWORD_RESET),
        )
        if peek_uid is None:
            tokens.dummy_otp_compare()
            raise HTTPException(400, _INVALID_RESET_TOKEN)
        with _user_recovery_lock(caller.db, peek_uid):
            rec = tokens.consume_token(caller.db, raw_token, purpose=tokens.PURPOSE_PASSWORD_RESET_GRANT)
            if rec is None:
                rec = tokens.consume_token(caller.db, raw_token, purpose=tokens.PURPOSE_PASSWORD_RESET)
            target_user = caller.db.get(User, int(rec.user_id)) if rec is not None else None
            meta_row = _get_user_meta_row(caller.db, target_user.id) if target_user is not None else None
            expected_email = service.normalize_email(body.email) if body.email else ""
            if (
                rec is None
                or target_user is None
                or target_user.role == "admin"
                or rec.email != target_user.email
                or (expected_email and rec.email != expected_email)
                or (meta_row is not None and meta_row.status in ("suspended", "pending_activation"))
            ):
                caller.db.rollback()
                raise HTTPException(400, _INVALID_RESET_TOKEN)

            service.set_password(caller.db, target_user, body.newPassword)
            target_user.must_change_password = False
            tokens.revoke_password_reset_artifacts(caller.db, target_user.id)
            _revoke_user_sessions(caller.db, target_user.id)
            # Nhận được thư đặt lại = sở hữu hộp thư: đánh dấu email đã xác minh.
            tokens.mark_email_verified(caller.db, target_user, method="password_reset")
            if meta_row is not None:
                meta_row.password_reset_requested_at = None
            caller.db.flush()
            _security_log.info("password_reset_completed user_id=%s", target_user.id)
            _queue_password_changed_email(target_user, background_tasks)
            caller.db.commit()
            return {"ok": True, "updated": True}

    if caller.user is not None and caller.user.must_change_password:
        try:
            check_password_policy(body.newPassword)
        except WeakPasswordError as exc:
            raise HTTPException(400, str(exc)) from exc
        if verify_password(body.newPassword, caller.user.password_hash):
            raise HTTPException(400, "Mật khẩu mới phải khác mật khẩu hiện tại.")
        service.set_password(caller.db, caller.user, body.newPassword)
        caller.user.must_change_password = False
        keep_id = caller.auth.id if caller.auth is not None else None
        stmt = delete(AuthSession).where(AuthSession.user_id == caller.user.id)
        if keep_id is not None:
            stmt = stmt.where(AuthSession.id != keep_id)
        caller.db.execute(stmt)
        if caller.auth is not None:
            new_token = service.rotate_session_token(caller.db, caller.auth)
            set_session_cookie(response, new_token, request=request)
        idempotency.invalidate_user(caller.user.id)
        _ensure_admin_tables(caller.db)
        tokens.revoke_password_reset_artifacts(caller.db, caller.user.id)
        meta_row = _get_user_meta_row(caller.db, caller.user.id)
        if meta_row is not None:
            meta_row.password_reset_requested_at = None
        caller.db.flush()
        _security_log.info("password_changed user_id=%s forced=true", caller.user.id)
        _queue_password_changed_email(caller.user, background_tasks)
        return {"ok": True, "updated": True}

    raise HTTPException(
        400,
        "Vui lòng xác nhận mã khôi phục hoặc mở liên kết đặt lại mật khẩu hợp lệ trong email.",
    )


class VerifyEmailBody(BaseModel):
    token: str | None = Field(default=None, max_length=256)
    code: str | None = Field(default=None, max_length=16)
    email: str | None = Field(default=None, max_length=254)


class ActivateAccountBody(BaseModel):
    token: str = Field(min_length=1, max_length=256)
    newPassword: str


_INVALID_ACTIVATION_TOKEN = (
    "Liên kết kích hoạt tài khoản không hợp lệ, đã được sử dụng hoặc đã hết hạn."
)


@router.post("/auth/activate")
def activate_account(
    body: ActivateAccountBody, request: Request, caller: Caller = depends_caller()
):
    """Kích hoạt tài khoản chờ kích hoạt (tạo từ Admin/Import) bằng token trong thư + đặt mật khẩu lần đầu.

    Chỉ nhận POST để trình quét liên kết (GET) không thể vô tình tiêu thụ token.
    Kiểm chính sách mật khẩu TRƯỚC khi tiêu thụ token để mật khẩu yếu không làm cháy liên kết hợp lệ.
    """
    enforce_not_in_maintenance(caller.db, caller.user)
    _consume_auth_rate_limit(
        "activate_account",
        request,
        f"tok:{tokens.digest(body.token)[:16]}",
    )
    try:
        check_password_policy(body.newPassword)
    except WeakPasswordError as exc:
        raise HTTPException(400, str(exc)) from exc

    _ensure_admin_tables(caller.db)
    peek_uid = tokens.peek_token_user_id(
        caller.db,
        body.token,
        purposes=(tokens.PURPOSE_ACCOUNT_ACTIVATION,),
    )
    if peek_uid is None:
        tokens.dummy_otp_compare()
        raise HTTPException(400, _INVALID_ACTIVATION_TOKEN)
    with _user_recovery_lock(caller.db, peek_uid):
        rec = tokens.consume_token(caller.db, body.token, purpose=tokens.PURPOSE_ACCOUNT_ACTIVATION)
        target_user = caller.db.get(User, int(rec.user_id)) if rec is not None else None
        meta_row = _get_user_meta_row(caller.db, target_user.id) if target_user is not None else None
        if (
            rec is None
            or target_user is None
            or target_user.role == "admin"
            or rec.email != target_user.email
            or meta_row is None
            or meta_row.status != "pending_activation"
        ):
            caller.db.rollback()
            raise HTTPException(400, _INVALID_ACTIVATION_TOKEN)

        service.set_password(caller.db, target_user, body.newPassword)
        target_user.must_change_password = False
        meta_row.status = "verified" if target_user.role == "teacher" else "active"
        meta_row.activation_invite_status = "activated"
        meta_row.updated_at = datetime.now(timezone.utc)
        tokens.mark_email_verified(caller.db, target_user, method="activation_token")
        tokens.revoke_user_tokens(caller.db, target_user.id, purpose=tokens.PURPOSE_ACCOUNT_ACTIVATION)
        tokens.revoke_password_reset_artifacts(caller.db, target_user.id)
        tokens.revoke_email_verification_artifacts(caller.db, target_user.id)
        _revoke_user_sessions(caller.db, target_user.id)
        caller.db.flush()
        _security_log.info("account_activated user_id=%s", target_user.id)
        caller.db.commit()
        return {"ok": True, "activated": True, "emailVerified": True}


class AdminNotificationActionBody(BaseModel):
    action: Literal["mark_read", "mark_unread", "dismiss"]


class AdminNotificationMarkAllBody(BaseModel):
    eventKeys: list[str] | None = Field(default=None, max_length=500)


class AdminBulkActivationBody(BaseModel):
    userIds: list[int] = Field(max_length=500)


def _teacher_request_event_key(user_id: int, meta_row: UserAccountMeta | None) -> str:
    epoch = max(1, int(getattr(meta_row, "teacher_request_epoch", 0) or 0))
    return f"teacher_req:{int(user_id)}:{epoch}"


def _next_teacher_request_epoch(db, user_id: int, meta_row: UserAccountMeta | None) -> int:
    """Sinh epoch mới lớn hơn cả epoch lưu trên UserAccountMeta lẫn mọi event_key lịch sử
    trong admin_notification_states (chống đụng khóa với dữ liệu pending_teacher trước migration có epoch=0)."""
    cur = max(0, int(getattr(meta_row, "teacher_request_epoch", 0) or 0))
    prefix = f"teacher_req:{int(user_id)}:"
    seen_keys = (
        db.execute(
            select(AdminNotificationState.event_key).where(
                AdminNotificationState.event_key.like(f"{prefix}%")
            )
        )
        .scalars()
        .all()
    )
    max_seen = 0
    for ek in seen_keys:
        tail = str(ek)[len(prefix):]
        if tail.isdigit():
            max_seen = max(max_seen, int(tail))
    return max(cur, max_seen) + 1


def _active_pending_teacher_events(
    db,
    *,
    users: list[User] | None = None,
    meta_by_uid: dict[int, UserAccountMeta] | None = None,
) -> list[tuple[User, UserAccountMeta, str]]:
    all_users = (
        users
        if users is not None
        else db.execute(select(User).order_by(User.created_at.desc())).scalars().all()
    )
    resolved_meta = (
        meta_by_uid
        if meta_by_uid is not None
        else {
            m.user_id: m
            for m in db.execute(select(UserAccountMeta)).scalars().all()
        }
    )
    events: list[tuple[User, UserAccountMeta, str]] = []
    for u in all_users:
        meta = resolved_meta.get(u.id)
        if meta is not None and meta.status == "pending_teacher":
            events.append((u, meta, _teacher_request_event_key(u.id, meta)))
    return events


def _build_admin_notifications(
    db,
    admin_user_id: int,
    *,
    users: list[User] | None = None,
    meta_by_uid: dict[int, UserAccountMeta] | None = None,
) -> dict[str, Any]:
    _ensure_admin_tables(db)
    active_events = _active_pending_teacher_events(db, users=users, meta_by_uid=meta_by_uid)
    active_keys = [ek for _, _, ek in active_events]
    states_by_key: dict[str, AdminNotificationState] = {}
    if active_keys:
        rows = (
            db.execute(
                select(AdminNotificationState).where(
                    AdminNotificationState.admin_user_id == admin_user_id,
                    AdminNotificationState.event_key.in_(active_keys),
                )
            )
            .scalars()
            .all()
        )
        states_by_key = {r.event_key: r for r in rows}

    items: list[dict[str, Any]] = []
    unread_count = 0
    for u, meta, event_key in active_events:
        st = states_by_key.get(event_key)
        if st is not None and st.dismissed_at is not None:
            continue
        is_read = bool(st is not None and st.read_at is not None)
        if not is_read:
            unread_count += 1
        school_val = (meta.school or meta.workplace or "").strip()
        items.append(
            {
                "eventKey": event_key,
                "type": "teacher_request",
                "userId": u.id,
                "userName": u.display_name,
                "userEmail": u.email,
                "school": school_val,
                "createdAt": u.created_at.isoformat() if u.created_at else None,
                "isRead": is_read,
                "readAt": st.read_at.isoformat() if (st is not None and st.read_at is not None) else None,
            }
        )
    return {
        "items": items,
        "unreadCount": unread_count,
        "visibleCount": len(items),
        "totalPendingCount": len(active_events),
    }


def _upsert_admin_notification_state(
    db, admin_user_id: int, event_key: str, action: Literal["mark_read", "mark_unread", "dismiss"]
) -> AdminNotificationState:
    now = tokens.utcnow()
    row = db.execute(
        select(AdminNotificationState).where(
            AdminNotificationState.admin_user_id == admin_user_id,
            AdminNotificationState.event_key == event_key,
        )
    ).scalar_one_or_none()
    if row is None:
        try:
            with db.begin_nested():
                candidate = AdminNotificationState(
                    admin_user_id=admin_user_id,
                    event_key=event_key,
                    read_at=now if action in ("mark_read", "dismiss") else None,
                    dismissed_at=now if action == "dismiss" else None,
                    updated_at=now,
                )
                db.add(candidate)
                db.flush()
                return candidate
        except IntegrityError:
            row = db.execute(
                select(AdminNotificationState).where(
                    AdminNotificationState.admin_user_id == admin_user_id,
                    AdminNotificationState.event_key == event_key,
                )
            ).scalar_one()
    if action == "mark_read":
        if row.read_at is None:
            row.read_at = now
    elif action == "mark_unread":
        row.read_at = None
    elif action == "dismiss":
        if row.dismissed_at is None:
            row.dismissed_at = now
        if row.read_at is None:
            row.read_at = now
    row.updated_at = now
    db.flush()
    return row


def _send_activation_invite_for_user(db, target: User, meta_row: UserAccountMeta) -> dict[str, Any]:
    uid = int(target.id)
    with _user_recovery_lock(db, uid):
        locked_target = db.get(User, uid) or target
        locked_meta = _ensure_user_meta_row(db, uid)
        wait_s = _email_cooldown_remaining(db, uid, tokens.PURPOSE_ACCOUNT_ACTIVATION)
        if wait_s > 0:
            return {"status": "throttled", "retryAfterSeconds": wait_s, "reason": "COOLDOWN_ACTIVE"}
        link_probe = _app_link("/activate", token="probe")
        if not mailer.email_available() or link_probe is None:
            return {"status": "unavailable", "reason": "EMAIL_UNAVAILABLE"}
        raw = tokens.issue_token(db, user=locked_target, purpose=tokens.PURPOSE_ACCOUNT_ACTIVATION)
        link = _app_link("/activate", token=raw)
        if link is None:
            tokens.revoke_user_tokens(db, uid, purpose=tokens.PURPOSE_ACCOUNT_ACTIVATION)
            db.flush()
            return {"status": "unavailable", "reason": "PUBLIC_APP_URL_INVALID"}
        ttl_hours = max(1, int(tokens.token_ttl(tokens.PURPOSE_ACCOUNT_ACTIVATION).total_seconds() // 3600))
        res = mailer.send_email(
            email_templates.account_activation_email(
                to=locked_target.email,
                display_name=locked_target.display_name,
                link=link,
                ttl_hours=ttl_hours,
            )
        )
        if res.status == "accepted":
            locked_meta.activation_invite_status = "accepted"
            locked_meta.activation_invite_sent_at = tokens.utcnow()
            db.flush()
            return {"status": "accepted", "providerId": res.provider_id, "reason": None}
        if mailer.is_definite_non_delivery(res):
            tokens.revoke_user_tokens(db, uid, purpose=tokens.PURPOSE_ACCOUNT_ACTIVATION)
        if res.status == "failed":
            locked_meta.activation_invite_status = "failed"
        db.flush()
        return {"status": res.status, "providerId": None, "reason": res.reason}


@router.post("/auth/verify-email")
def verify_email(body: VerifyEmailBody, request: Request, caller: Caller = depends_caller()):
    """Xác minh email bằng token liên kết hoặc mã OTP 6 chữ số trong thư. Chỉ nhận POST."""
    enforce_not_in_maintenance(caller.db, caller.user)
    _ensure_admin_tables(caller.db)
    raw_token = (body.token or "").strip()
    if raw_token:
        _consume_auth_rate_limit(
            "verify_email",
            request,
            f"tok:{tokens.digest(raw_token)[:16]}",
        )
        peek_uid = tokens.peek_token_user_id(
            caller.db,
            raw_token,
            purposes=(tokens.PURPOSE_EMAIL_VERIFICATION,),
        )
        if peek_uid is None:
            tokens.dummy_otp_compare()
            raise HTTPException(400, _INVALID_VERIFY_TOKEN)
        with _user_recovery_lock(caller.db, peek_uid):
            rec = tokens.consume_token(caller.db, raw_token, purpose=tokens.PURPOSE_EMAIL_VERIFICATION)
            user = caller.db.get(User, int(rec.user_id)) if rec is not None else None
            meta_row = _get_user_meta_row(caller.db, user.id) if user is not None else None
            if (
                rec is None
                or user is None
                or rec.email != user.email
                or (meta_row is not None and meta_row.status in ("suspended", "pending_activation"))
            ):
                caller.db.rollback()
                raise HTTPException(400, _INVALID_VERIFY_TOKEN)
            tokens.mark_email_verified(caller.db, user, method="email_link")
            tokens.revoke_email_verification_artifacts(caller.db, user.id)
            _security_log.info("email_verified user_id=%s", user.id)
            caller.db.commit()
            return {"ok": True, "verified": True}

    raw_code = (body.code or "").strip()
    if raw_code:
        req_email = service.normalize_email(body.email) if body.email else ""
        if req_email and (len(req_email) > 254 or "@" not in req_email):
            tokens.dummy_otp_compare()
            raise HTTPException(400, _INVALID_VERIFY_OTP)
        rate_key = req_email or (caller.user.email if caller.user is not None else "")
        _consume_auth_rate_limit("verify_email_otp", request, rate_key)

        if caller.user is not None:
            if req_email and req_email != caller.user.email:
                tokens.dummy_otp_compare()
                raise HTTPException(400, _INVALID_VERIFY_OTP)
            target_user: User | None = caller.user
        elif req_email:
            target_user = caller.db.execute(select(User).where(User.email == req_email)).scalar_one_or_none()
        else:
            tokens.dummy_otp_compare()
            raise HTTPException(400, _INVALID_VERIFY_OTP)

        if (
            target_user is not None
            and caller.user is not None
            and caller.user.id == target_user.id
            and tokens.is_email_verified(caller.db, target_user)
        ):
            return {"ok": True, "verified": True, "alreadyVerified": True}

        if len(raw_code) != 6 or not (raw_code.isascii() and raw_code.isdigit()):
            tokens.dummy_otp_compare()
            raise HTTPException(
                400,
                "Mã xác minh phải gồm đúng 6 chữ số." if caller.user is not None else _INVALID_VERIFY_OTP,
            )

        if target_user is None or target_user.role == "admin":
            tokens.dummy_otp_compare()
            raise HTTPException(400, _INVALID_VERIFY_OTP)

        target_uid = int(target_user.id)
        has_caller_user = caller.user is not None
        caller_uid = int(caller.user.id) if caller.user is not None else None
        with _user_recovery_lock(caller.db, target_uid):
            locked_user = caller.db.get(User, target_uid)
            if (
                locked_user is not None
                and caller_uid is not None
                and caller_uid == locked_user.id
                and tokens.is_email_verified(caller.db, locked_user)
            ):
                return {"ok": True, "verified": True, "alreadyVerified": True}
            target_meta = _get_user_meta_row(caller.db, locked_user.id) if locked_user is not None else None
            if (
                locked_user is None
                or locked_user.role == "admin"
                or (target_meta is not None and target_meta.status in ("suspended", "pending_activation"))
            ):
                tokens.dummy_otp_compare()
                raise HTTPException(400, _INVALID_VERIFY_OTP)

            rec, otp_status = tokens.verify_and_consume_otp(
                caller.db,
                user=locked_user,
                code=raw_code,
                purpose=tokens.PURPOSE_EMAIL_VERIFICATION_OTP,
            )
            if rec is None:
                caller.db.commit()
                if not has_caller_user:
                    raise HTTPException(400, _INVALID_VERIFY_OTP)
                if otp_status == "exhausted":
                    raise HTTPException(400, _OTP_EXHAUSTED_MESSAGE)
                if otp_status == "expired":
                    raise HTTPException(400, _VERIFY_OTP_EXPIRED_MESSAGE)
                raise HTTPException(400, _INVALID_VERIFY_OTP)

            tokens.mark_email_verified(caller.db, locked_user, method="email_otp")
            tokens.revoke_email_verification_artifacts(caller.db, locked_user.id)
            _clear_auth_rate_limit("verify_email_otp", request, locked_user.email)
            _security_log.info("email_verified user_id=%s method=email_otp", locked_user.id)
            caller.db.commit()
            return {"ok": True, "verified": True}

    raise HTTPException(
        400,
        "Vui lòng nhập mã xác minh gồm 6 chữ số hoặc mở liên kết xác minh trong email.",
    )


@router.post("/auth/verify-email/resend")
def resend_verification_email(
    request: Request, background_tasks: BackgroundTasks, caller: Caller = depends_caller()
):
    user = caller.require_user()
    enforce_not_in_maintenance(caller.db, user)
    _consume_auth_rate_limit("verify_email_resend", request, user.email)
    _ensure_admin_tables(caller.db)
    if user.role == "admin":
        return {"ok": True, "status": "not_applicable"}
    uid = int(user.id)
    with _user_recovery_lock(caller.db, uid):
        locked_user = caller.db.get(User, uid)
        if locked_user is None or locked_user.role == "admin":
            return {"ok": True, "status": "not_applicable"}
        if tokens.is_email_verified(caller.db, locked_user):
            return {"ok": True, "status": "already_verified"}
        if not mailer.email_available():
            return {"ok": False, "status": "unavailable"}
        wait_s = _email_cooldown_remaining(caller.db, locked_user.id, tokens.PURPOSE_EMAIL_VERIFICATION)
        if wait_s > 0:
            raise HTTPException(
                429,
                "Bạn vừa yêu cầu gửi thư xác minh. Vui lòng đợi một chút rồi thử lại.",
                headers={"Retry-After": str(wait_s)},
            )
        status = _queue_verification_email(caller.db, locked_user, background_tasks)
        caller.db.commit()
        return {"ok": status == "queued", "status": status}


_ALEMBIC_HEAD_UNSET = object()
_ALEMBIC_SCRIPT_HEAD_CACHE: str | None | object = _ALEMBIC_HEAD_UNSET


def _resolve_alembic_script_head() -> str | None:
    """Đọc revision head thực tế từ `backend/alembic` một lần, không hardcode chuỗi revision."""
    global _ALEMBIC_SCRIPT_HEAD_CACHE
    if _ALEMBIC_SCRIPT_HEAD_CACHE is not _ALEMBIC_HEAD_UNSET:
        return _ALEMBIC_SCRIPT_HEAD_CACHE  # type: ignore[return-value]
    try:
        from pathlib import Path
        from alembic.config import Config
        from alembic.script import ScriptDirectory

        backend_root = Path(__file__).resolve().parents[2]
        alembic_dir = backend_root / "alembic"
        if not alembic_dir.is_dir():
            _ALEMBIC_SCRIPT_HEAD_CACHE = None
            return None
        cfg = Config()
        cfg.set_main_option("script_location", str(alembic_dir))
        heads = list(ScriptDirectory.from_config(cfg).get_heads())
        resolved = str(heads[0]).strip()[:64] if len(heads) == 1 else None
        _ALEMBIC_SCRIPT_HEAD_CACHE = resolved
        return resolved
    except Exception:
        _ALEMBIC_SCRIPT_HEAD_CACHE = None
        return None


@router.get("/admin/overview")
def admin_overview(caller: Caller = depends_caller()):
    admin_user = caller.require_admin()
    _ensure_admin_tables(caller.db)
    bind = caller.db.get_bind()
    dialect_name = getattr(getattr(bind, "dialect", None), "name", None) or db_dialect()
    db_connected = False
    db_latency_ms: float | None = None
    alembic_revision: str | None = None
    alembic_head: str | None = _resolve_alembic_script_head()
    db_pool: dict[str, int] | None = None

    from ..persistence.library_models import SavedSimulation
    from ..persistence.sharing_models import SharedSimulation

    now_sess = datetime.now(timezone.utc)
    total_history_entries: int | None = None
    cached_problems_count: int | None = None
    total_saved_simulations: int | None = None
    total_shared_simulations: int | None = None
    total_active_sessions: int | None = None
    try:
        t0 = time.perf_counter()
        caller.db.execute(text("SELECT 1")).scalar_one()
        db_latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        db_connected = True
    except SQLAlchemyError:
        db_connected = False
        db_latency_ms = None

    if db_connected:
        try:
            with caller.db.begin_nested():
                counts_row = caller.db.execute(
                    select(
                        select(func.count(LearningHistoryEntry.id))
                        .where(LearningHistoryEntry.history_hidden_at.is_(None))
                        .scalar_subquery(),
                        select(func.count(SimulationCache.id)).scalar_subquery(),
                        select(func.count(SavedSimulation.id)).scalar_subquery(),
                        select(func.count(SharedSimulation.id)).scalar_subquery(),
                        select(func.count(AuthSession.id))
                        .where(AuthSession.expires_at > now_sess)
                        .scalar_subquery(),
                    )
                ).one()
                total_history_entries = int(counts_row[0] or 0)
                cached_problems_count = int(counts_row[1] or 0)
                total_saved_simulations = int(counts_row[2] or 0)
                total_shared_simulations = int(counts_row[3] or 0)
                total_active_sessions = int(counts_row[4] or 0)
        except SQLAlchemyError:
            total_history_entries = None
            cached_problems_count = None
            total_saved_simulations = None
            total_shared_simulations = None
            total_active_sessions = None

    if db_connected and bind is not None:
        try:
            with caller.db.begin_nested():
                rev = caller.db.execute(
                    text("SELECT version_num FROM alembic_version LIMIT 1")
                ).scalar_one_or_none()
                if isinstance(rev, str) and rev.strip():
                    alembic_revision = rev.strip()[:64]
        except SQLAlchemyError:
            alembic_revision = None
        if dialect_name == "postgresql":
            pool = getattr(bind, "pool", None)
            if pool is not None:
                try:
                    db_pool = {
                        "size": int(pool.size()) if callable(getattr(pool, "size", None)) else 0,
                        "checkedOut": int(pool.checkedout()) if callable(getattr(pool, "checkedout", None)) else 0,
                        "overflow": int(pool.overflow()) if callable(getattr(pool, "overflow", None)) else 0,
                    }
                except Exception:
                    db_pool = None

    settings = _load_system_settings(caller.db)
    users = caller.db.execute(select(User).order_by(User.created_at.desc())).scalars().all()
    meta_by_uid = {
        m.user_id: m for m in caller.db.execute(select(UserAccountMeta)).scalars().all()
    }
    verified_by_uid = {
        ev.user_id: ev.email
        for ev in caller.db.execute(select(EmailVerification)).scalars().all()
    }
    telemetry_rows = (
        caller.db.execute(
            select(AdminAnalysisTelemetry).order_by(AdminAnalysisTelemetry.created_at.desc())
        )
        .scalars()
        .all()
    )

    user_list = [
        _user_public(
            u,
            caller.db,
            settings=settings,
            meta_row=meta_by_uid.get(u.id),
            email_verified=(verified_by_uid.get(u.id) == u.email),
            include_admin_fields=True,
        )
        for u in users
    ]
    notifications_payload = _build_admin_notifications(
        caller.db, admin_user.id, users=users, meta_by_uid=meta_by_uid
    )
    active_count = sum(1 for u in user_list if u.get("status") in ("active", "verified"))
    suspended_count = sum(1 for u in user_list if u.get("status") == "suspended")
    pending_teacher_count = sum(1 for u in user_list if u.get("status") == "pending_teacher")
    pending_activation_count = sum(1 for u in user_list if u.get("status") == "pending_activation")
    verified_email_users = sum(1 for u in user_list if u.get("emailVerified"))
    student_users = [u for u in user_list if u.get("role") == "student"]
    teacher_users = [u for u in user_list if u.get("role") == "teacher"]
    admin_users = [u for u in user_list if u.get("role") == "admin"]
    student_count = len(student_users)
    teacher_count = len(teacher_users)
    admin_count = len(admin_users)
    allow_live_ai = False
    route_mode_env = "local-only-scoped"
    configured_model_id = _configured_local_model_id()
    ai_configured = False
    local_slm_ready: bool | None = None
    runtime_diagnostics: dict[str, Any] = {
        "hybridRouteMode": route_mode_env,
        "extractionMode": None,
        "extractionBackend": None,
        "localOnlyMode": True,
        "localParserVersion": None,
        "localParserAvailable": False,
        "localSlmModel": configured_model_id,
        "localSlmProvisioned": False,
        "localSlmLoaded": False,
        "engineVersion": None,
        "plannerVersion": None,
        "registryVersion": None,
        "externalAiProvider": None,
        "externalAiModel": None,
        "externalAiConfigured": False,
        "allowLiveAi": False,
    }
    try:
        from ..ai.hybrid_offline import hybrid_route_identity, local_slm_ready_status
        from ..ai import local_slm_runtime as _slm_rt
        from ..main import hybrid_route_mode

        route_mode_env = hybrid_route_mode()
        local_stat = local_slm_ready_status(os.environ, route_mode_env)
        hybrid_id = hybrid_route_identity(route_mode_env, os.environ)
        existing_rt = getattr(_slm_rt, "_GLOBAL_RUNTIME", None)
        local_slm_loaded = bool(
            existing_rt is not None and existing_rt.status().get("server_alive")
        )
        local_only_mode = bool(hybrid_id.get("local_only"))
        local_slm_ready = bool(local_stat.get("localSlmReady"))
        ai_configured = local_slm_ready or route_mode_env == "staging-replay"
        configured_model_id = str(local_stat.get("localSlmModel") or _configured_local_model_id())
        runtime_diagnostics = {
            "hybridRouteMode": str(hybrid_id.get("mode") or route_mode_env),
            "extractionMode": hybrid_id.get("extraction_mode"),
            "extractionBackend": local_stat.get("extractionBackend"),
            "localOnlyMode": local_only_mode,
            "localParserVersion": hybrid_id.get("local_parser_version"),
            "localParserAvailable": bool(hybrid_id.get("local_parser_version")),
            "localSlmModel": hybrid_id.get("local_slm_model_key"),
            "localSlmProvisioned": bool(hybrid_id.get("local_slm_provisioned")),
            "localSlmLoaded": local_slm_loaded,
            "engineVersion": hybrid_id.get("engine_version"),
            "plannerVersion": hybrid_id.get("planner_version"),
            "registryVersion": hybrid_id.get("registry_version"),
            "externalAiProvider": None,
            "externalAiModel": None,
            "externalAiConfigured": False,
            "allowLiveAi": False,
        }
    except Exception:
        local_slm_ready = None
    raw_email_readiness = mailer.readiness()
    email_readiness = {
        "provider": raw_email_readiness.get("provider"),
        "enabled": bool(raw_email_readiness.get("enabled")),
        "available": bool(raw_email_readiness.get("available")),
        "senderDomain": raw_email_readiness.get("senderDomain"),
        "issues": list(raw_email_readiness.get("issues") or []),
    }
    email_diagnostics = {
        "publicAppUrl": raw_email_readiness.get("publicAppUrl"),
        "publicAppUrlConfigured": bool(raw_email_readiness.get("publicAppUrlConfigured")),
        "otpSecretConfigured": bool(raw_email_readiness.get("otpSecretConfigured")),
        "warnings": list(raw_email_readiness.get("warnings") or []),
    }
    local_ocr_available = False
    local_ocr_status = "not_configured"
    try:
        from ..ingestion.local_ocr import local_ocr_config

        ocr_cfg = local_ocr_config()
        if ocr_cfg is not None:
            local_ocr_available = bool(ocr_cfg.get("available"))
            local_ocr_status = "ready" if local_ocr_available else "misconfigured"
    except Exception:
        local_ocr_available = False
        local_ocr_status = "not_configured"

    now_utc = datetime.now(timezone.utc)
    today_date = now_utc.date()
    day_keys = [(today_date - timedelta(days=offset)) for offset in range(6, -1, -1)]
    day_iso_set = {d.isoformat() for d in day_keys}

    def _row_date_iso(row: AdminAnalysisTelemetry) -> str:
        dt = row.created_at
        if dt is None:
            return ""
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        else:
            dt = dt.astimezone(timezone.utc)
        return dt.date().isoformat()

    today_iso = today_date.isoformat()
    today_rows = [r for r in telemetry_rows if _row_date_iso(r) == today_iso]
    rows_7d = [r for r in telemetry_rows if _row_date_iso(r) in day_iso_set]
    measured_all = [r for r in telemetry_rows if bool(r.tokens_measured)]
    measured_today = [r for r in today_rows if bool(r.tokens_measured)]
    measured_7d = [r for r in rows_7d if bool(r.tokens_measured)]

    succeeded_total = sum(1 for r in telemetry_rows if r.outcome == "succeeded")
    refused_total = sum(1 for r in telemetry_rows if r.outcome == "refused")
    failed_total = sum(1 for r in telemetry_rows if r.outcome == "failed")
    succeeded_7d = sum(1 for r in rows_7d if r.outcome == "succeeded")
    refused_7d = sum(1 for r in rows_7d if r.outcome == "refused")
    failed_7d = sum(1 for r in rows_7d if r.outcome == "failed")
    cached_today = sum(1 for r in today_rows if bool(r.cached))
    cached_7d = sum(1 for r in rows_7d if bool(r.cached))
    cached_total = sum(1 for r in telemetry_rows if bool(r.cached))

    avg_latency_ms = (
        round(sum(max(0, int(r.latency_ms or 0)) for r in telemetry_rows) / len(telemetry_rows))
        if telemetry_rows
        else None
    )
    avg_latency_7d_ms = (
        round(sum(max(0, int(r.latency_ms or 0)) for r in rows_7d) / len(rows_7d))
        if rows_7d
        else None
    )

    daily_breakdown: list[dict[str, Any]] = []
    for d in reversed(day_keys):
        d_iso = d.isoformat()
        d_rows = [r for r in rows_7d if _row_date_iso(r) == d_iso]
        d_meas = [r for r in d_rows if bool(r.tokens_measured)]
        daily_breakdown.append(
            {
                "dateIso": d_iso,
                "dateLabel": d.strftime("%d/%m/%Y"),
                "totalRequests": len(d_rows),
                "succeededRequests": sum(1 for r in d_rows if r.outcome == "succeeded"),
                "refusedRequests": sum(1 for r in d_rows if r.outcome == "refused"),
                "failedRequests": sum(1 for r in d_rows if r.outcome == "failed"),
                "cachedRequests": sum(1 for r in d_rows if bool(r.cached)),
                "avgLatencyMs": (
                    round(sum(max(0, int(r.latency_ms or 0)) for r in d_rows) / len(d_rows))
                    if d_rows
                    else None
                ),
                "tokensMeasured": bool(d_meas),
                "inputTokens": sum(int(r.input_tokens or 0) for r in d_meas) if d_meas else None,
                "outputTokens": sum(int(r.output_tokens or 0) for r in d_meas) if d_meas else None,
                "thoughtsTokens": sum(int(r.thoughts_tokens or 0) for r in d_meas) if d_meas else None,
                "totalTokens": sum(int(r.total_tokens or 0) for r in d_meas) if d_meas else None,
            }
        )

    return {
        "users": user_list,
        "stats": {
            "totalUsers": len(users),
            "activeUsers": active_count,
            "suspendedUsers": suspended_count,
            "pendingTeacherCount": pending_teacher_count,
            "pendingActivationCount": pending_activation_count,
            "verifiedEmailUsers": verified_email_users,
            "studentCount": student_count,
            "teacherCount": teacher_count,
            "adminCount": admin_count,
            "totalHistoryEntries": total_history_entries,
            "configuredModelId": configured_model_id,
            "totalAnalyses": len(telemetry_rows),
            "analysesToday": len(today_rows),
            "analyses7d": len(rows_7d),
            "aiRequestsToday": len(today_rows),
            "succeededRequests": succeeded_total,
            "refusedRequests": refused_total,
            "failedRequests": failed_total,
            "succeeded7d": succeeded_7d,
            "refused7d": refused_7d,
            "failed7d": failed_7d,
            "cachedToday": cached_today,
            "cached7d": cached_7d,
            "cachedTotal": cached_total,
            "avgLatencyMs": avg_latency_ms,
            "avgLatency7dMs": avg_latency_7d_ms,
            "tokensMeasured": bool(measured_all),
            "tokensToday": (
                sum(int(r.total_tokens or 0) for r in measured_today)
                if measured_today
                else None
            ),
            "inputTokens7d": (
                sum(int(r.input_tokens or 0) for r in measured_7d)
                if measured_7d
                else None
            ),
            "outputTokens7d": (
                sum(int(r.output_tokens or 0) for r in measured_7d)
                if measured_7d
                else None
            ),
            "thoughtsTokens7d": (
                sum(int(r.thoughts_tokens or 0) for r in measured_7d)
                if measured_7d
                else None
            ),
            "totalTokens7d": (
                sum(int(r.total_tokens or 0) for r in measured_7d)
                if measured_7d
                else None
            ),
            "estimatedCostVnd": None,
            "aiServiceConfigured": ai_configured,
            "allowLiveAi": allow_live_ai,
            "localSlmReady": local_slm_ready,
            "runtimeDiagnostics": runtime_diagnostics,
            "dbConnected": db_connected,
            "dbLatencyMs": db_latency_ms,
            "alembicRevision": alembic_revision,
            "alembicHead": alembic_head,
            "alembicUpToDate": (
                alembic_revision == alembic_head
                if (alembic_revision and alembic_head)
                else None
            ),
            "dbPoolSupported": dialect_name == "postgresql",
            "dbPool": db_pool,
            "databaseDialect": dialect_name,
            "localOcrAvailable": local_ocr_available,
            "localOcrStatus": local_ocr_status,
            "emailReadiness": email_readiness,
            "emailDiagnostics": email_diagnostics,
            "totalSavedSimulations": total_saved_simulations,
            "totalSharedSimulations": total_shared_simulations,
            "totalActiveSessions": total_active_sessions,
            "quotaEnforcement": {
                "dailyRequestsEnforced": True,
                "dailyTokensEnforced": False,
                "rpmLimitEnforced": False,
                "monthlyBudgetEnforced": False,
                "autoCutoffEnforced": False,
            },
            "cachedProblems": cached_problems_count,
            "dailyBreakdown": daily_breakdown,
            "roleQuotaSummary": {
                "student": {
                    "count": student_count,
                    "usedToday": sum(int(u.get("usedToday", 0)) for u in student_users),
                    "dailyLimitDefault": int(settings.get("studentDailyLimit", 15)),
                },
                "teacher": {
                    "count": teacher_count,
                    "usedToday": sum(int(u.get("usedToday", 0)) for u in teacher_users),
                    "dailyLimitDefault": int(settings.get("teacherDailyLimit", 80)),
                },
                "admin": {
                    "count": admin_count,
                    "usedToday": sum(int(u.get("usedToday", 0)) for u in admin_users),
                    "dailyLimitDefault": 500,
                },
            },
        },
        "settings": settings,
        "auditLogs": _list_audit_logs(caller.db),
        "notifications": notifications_payload,
    }


@router.patch("/admin/notifications/{event_key}")
def admin_update_notification_state(
    event_key: str,
    body: AdminNotificationActionBody,
    caller: Caller = depends_caller(),
):
    admin_user = caller.require_admin()
    _ensure_admin_tables(caller.db)
    clean_key = (event_key or "").strip()
    active_events = _active_pending_teacher_events(caller.db)
    active_keys = {ek for _, _, ek in active_events}
    if not clean_key or clean_key not in active_keys:
        raise HTTPException(
            404,
            "Thông báo không tồn tại hoặc yêu cầu liên quan đã được xử lý.",
        )
    row = _upsert_admin_notification_state(caller.db, admin_user.id, clean_key, body.action)
    return {
        "ok": True,
        "eventKey": clean_key,
        "isRead": row.read_at is not None,
        "isDismissed": row.dismissed_at is not None,
        "notifications": _build_admin_notifications(caller.db, admin_user.id),
    }


@router.post("/admin/notifications/mark-all-read")
def admin_mark_all_notifications_read(
    caller: Caller = depends_caller(),
    body: AdminNotificationMarkAllBody | None = None,
):
    admin_user = caller.require_admin()
    _ensure_admin_tables(caller.db)
    active_events = _active_pending_teacher_events(caller.db)
    active_keys = [ek for _, _, ek in active_events]
    if body is not None and body.eventKeys is not None:
        requested = {str(k).strip() for k in body.eventKeys if str(k).strip()}
        target_keys = [ek for ek in active_keys if ek in requested]
    else:
        target_keys = active_keys
    marked_count = 0
    if target_keys:
        existing_rows = {
            r.event_key: r
            for r in caller.db.execute(
                select(AdminNotificationState).where(
                    AdminNotificationState.admin_user_id == admin_user.id,
                    AdminNotificationState.event_key.in_(target_keys),
                )
            )
            .scalars()
            .all()
        }
        for ek in target_keys:
            cur = existing_rows.get(ek)
            if cur is not None and cur.dismissed_at is not None:
                continue
            if cur is None or cur.read_at is None:
                marked_count += 1
            _upsert_admin_notification_state(caller.db, admin_user.id, ek, "mark_read")
    return {
        "ok": True,
        "markedCount": marked_count,
        "notifications": _build_admin_notifications(caller.db, admin_user.id),
    }


@router.post("/admin/users")
def admin_create_user(body: AdminCreateUserBody, caller: Caller = depends_caller()):
    admin_user = caller.require_admin()
    if body.role == "admin":
        raise HTTPException(
            403,
            "Hệ thống chỉ cho phép một Quản trị viên duy nhất (cấu hình qua backend/scripts/manage_admin.py và .env).",
        )
    target_role = Role.TEACHER if body.role == "teacher" else Role.STUDENT
    has_explicit_password = bool(body.password and body.password.strip())
    effective_password = (
        body.password.strip() if has_explicit_password else secrets.token_urlsafe(24)
    )
    try:
        u = service.create_user(
            caller.db,
            email=body.email,
            display_name=body.displayName,
            password=effective_password,
            role=target_role,
        )
        if not has_explicit_password:
            u.must_change_password = True
        caller.db.flush()
    except (WeakPasswordError, ValueError) as exc:
        raise HTTPException(400, str(exc)) from exc

    meta_row = _ensure_user_meta_row(caller.db, u.id)
    if body.school is not None:
        meta_row.school = body.school.strip()[:160]
    if body.grade is not None:
        meta_row.grade = body.grade.strip()[:40]
    if body.className is not None:
        meta_row.class_name = body.className.strip()[:60]
    if body.workplace is not None:
        meta_row.workplace = body.workplace.strip()[:160]
    if body.subject is not None:
        meta_row.subject = body.subject.strip()[:120]
    if body.adminNote is not None:
        meta_row.admin_note = body.adminNote.strip()[:240]
    if body.status in ("active", "suspended", "pending_activation", "pending_teacher", "verified"):
        meta_row.status = body.status
    elif not has_explicit_password:
        meta_row.status = "pending_activation"
    elif u.role == "teacher":
        meta_row.status = "verified"
    else:
        meta_row.status = "active"
    if meta_row.status == "pending_activation" and not meta_row.activation_invite_status:
        meta_row.activation_invite_status = "not_sent"
    if meta_row.status == "pending_teacher":
        meta_row.teacher_request_epoch = max(1, int(getattr(meta_row, "teacher_request_epoch", 0) or 0))
    eff_limit = body.customDailyLimit if body.customDailyLimit is not None else body.dailyLimit
    if eff_limit is not None and eff_limit > 0:
        meta_row.custom_daily_limit = eff_limit
    if body.tokenCap is not None and body.tokenCap >= 1000:
        meta_row.token_cap = body.tokenCap
    meta_row.updated_at = datetime.now(timezone.utc)
    caller.db.flush()

    _record_audit_log(
        caller.db,
        actor=admin_user.email,
        action="Tạo tài khoản mới",
        target=u.email,
        detail=f"Khởi tạo tài khoản vai trò {u.role} ({u.display_name}).",
        severity="info",
    )
    return {"user": _user_public(u, caller.db, include_admin_fields=True)}


@router.patch("/admin/users/{user_id}")
def admin_update_user(
    user_id: int, body: AdminUpdateUserBody, caller: Caller = depends_caller()
):
    admin_user = caller.require_admin()
    u = caller.db.get(User, user_id)
    if u is None:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    changes: list[str] = []
    if body.displayName is not None and body.displayName.strip():
        u.display_name = body.displayName.strip()[:120]
        changes.append(f"tên → {u.display_name}")
    role_changed = False
    if body.role == "admin" and u.role != "admin":
        raise HTTPException(
            403,
            "Không thể nâng cấp tài khoản khác lên vai trò Quản trị viên; hệ thống chỉ cho phép một Quản trị viên duy nhất.",
        )
    if u.role == "admin" and body.role in ("student", "teacher"):
        raise HTTPException(
            400,
            "Không thể hạ cấp hoặc thay đổi vai trò của Quản trị viên duy nhất.",
        )
    if body.role in ("student", "teacher") and body.role != u.role:
        old_role = u.role
        u.role = body.role
        role_changed = True
        changes.append(f"vai trò {old_role} → {body.role}")
        idempotency.invalidate_user(u.id)
    meta_row = _ensure_user_meta_row(caller.db, u.id)

    resolved_status = body.status
    if resolved_status is None and body.isSuspended is not None:
        resolved_status = (
            "suspended" if body.isSuspended else _unlock_restored_status(u, meta_row)
        )
    if resolved_status is None and role_changed:
        current_status = meta_row.status
        if u.role == "teacher" and current_status in (None, "active", "pending_teacher"):
            resolved_status = "verified"
        elif u.role == "student" and current_status in ("verified", "pending_teacher"):
            resolved_status = "active"
    if resolved_status == "locked":
        resolved_status = "suspended"

    if resolved_status in ("active", "suspended", "pending_activation", "pending_teacher", "verified"):
        if resolved_status in ("suspended", "pending_activation", "pending_teacher") and (
            u.id == admin_user.id or u.role == "admin"
        ):
            raise HTTPException(
                400,
                "Không thể khóa hoặc chuyển sang trạng thái chờ trên tài khoản Quản trị viên.",
            )
        prev_status = meta_row.status
        is_unactivated_import = prev_status == "pending_activation" or (
            prev_status == "suspended"
            and meta_row.activation_invite_status in _PENDING_ACTIVATION_INVITE_STATES
        )
        if is_unactivated_import and resolved_status in ("active", "verified"):
            raise HTTPException(
                409,
                "Tài khoản đang chờ kích hoạt qua email; không thể chuyển trực tiếp sang trạng thái hoạt động trước khi người dùng hoàn tất kích hoạt.",
            )
        if resolved_status == "suspended":
            _preserve_pending_activation_before_lock(meta_row, prev_status)
        elif resolved_status == "pending_activation" and not meta_row.activation_invite_status:
            meta_row.activation_invite_status = "not_sent"
        meta_row.status = resolved_status
        if prev_status == "pending_teacher" and resolved_status != "pending_teacher":
            meta_row.teacher_request_epoch = max(
                1, int(getattr(meta_row, "teacher_request_epoch", 0) or 0)
            )
        elif resolved_status == "pending_teacher" and prev_status != "pending_teacher":
            meta_row.teacher_request_epoch = _next_teacher_request_epoch(caller.db, u.id, meta_row)
        changes.append(f"trạng thái → {resolved_status}")
        if resolved_status in ("suspended", "pending_activation"):
            _revoke_user_sessions(caller.db, u.id)

    if body.mustChangePassword is not None:
        if bool(body.mustChangePassword) and u.role == "admin":
            raise HTTPException(
                400,
                "Không thể đặt trạng thái bắt buộc đổi mật khẩu cho tài khoản Quản trị viên.",
            )
        u.must_change_password = bool(body.mustChangePassword)
        if body.mustChangePassword:
            meta_row.password_reset_requested_at = datetime.now(timezone.utc).strftime("%d/%m/%Y · %H:%M")
            _revoke_user_sessions(caller.db, u.id)
            changes.append("yêu cầu đổi mật khẩu")

    if body.school is not None:
        meta_row.school = body.school.strip()[:160]
    if body.grade is not None:
        meta_row.grade = body.grade.strip()[:40]
    if body.className is not None:
        meta_row.class_name = body.className.strip()[:60]
    if body.workplace is not None:
        meta_row.workplace = body.workplace.strip()[:160]
    if body.subject is not None:
        meta_row.subject = body.subject.strip()[:120]
    if body.adminNote is not None:
        meta_row.admin_note = body.adminNote.strip()[:240]

    explicit_reset_limit = bool(body.resetCustomDailyLimit) or (
        "customDailyLimit" in body.model_fields_set and body.customDailyLimit is None
    )
    eff_limit = body.customDailyLimit if body.customDailyLimit is not None else body.dailyLimit
    if explicit_reset_limit:
        meta_row.custom_daily_limit = None
        changes.append("hạn mức ngày → mặc định vai trò")
    elif eff_limit is not None and eff_limit > 0:
        meta_row.custom_daily_limit = eff_limit
        changes.append(f"hạn mức ngày → {eff_limit} lượt")
    if body.tokenCap is not None and body.tokenCap >= 1000:
        meta_row.token_cap = body.tokenCap
        changes.append(f"trần token → {body.tokenCap}")
    if body.bonusQuotaToday is not None and body.bonusQuotaToday >= 0:
        today_str = _utc_today_str()
        if meta_row.usage_date != today_str:
            meta_row.usage_date = today_str
            meta_row.used_today = 0
        meta_row.bonus_quota_today = body.bonusQuotaToday
        changes.append(f"lượt bổ sung hôm nay → +{body.bonusQuotaToday}")
    meta_row.updated_at = datetime.now(timezone.utc)
    caller.db.flush()

    if changes:
        _record_audit_log(
            caller.db,
            actor=admin_user.email,
            action="Cập nhật tài khoản",
            target=u.email,
            detail="Cập nhật: " + ", ".join(changes) + ".",
            severity="warning" if resolved_status == "suspended" else "info",
        )
    return {"user": _user_public(u, caller.db, include_admin_fields=True)}


def _delete_retired_classroom_records(
    db, uid: int, existing_tables: set[str]
) -> None:
    """Atomically remove retired Classroom rows referencing `uid` (leaf→root FK order).

    Alembic revision `f8a2c41d9e05` intentionally retains the five retired Classroom tables
    (`practice_sessions`, `classroom_sessions`, `assignments`, `class_memberships`,
    `classrooms`) with `ON DELETE NO ACTION` constraints. Cleaning them inside the same
    account-deletion transaction prevents HTTP 409 dead-ends on PostgreSQL / FK-ON SQLite
    and silent FK orphans on FK-OFF SQLite, without touching other users' active v1.0.0 data
    or other teachers' classrooms.
    """
    has_practices = "practice_sessions" in existing_tables
    has_sessions = "classroom_sessions" in existing_tables
    has_assignments = "assignments" in existing_tables
    has_memberships = "class_memberships" in existing_tables
    has_classrooms = "classrooms" in existing_tables
    if not (has_practices or has_sessions or has_assignments or has_memberships or has_classrooms):
        return

    params = {"uid": uid}

    if has_practices:
        if has_assignments and has_classrooms:
            db.execute(
                text(
                    "DELETE FROM practice_sessions "
                    "WHERE student_id = :uid "
                    "OR assignment_id IN ("
                    "  SELECT id FROM assignments "
                    "  WHERE created_by = :uid "
                    "     OR classroom_id IN (SELECT id FROM classrooms WHERE teacher_id = :uid)"
                    ")"
                ),
                params,
            )
        elif has_assignments:
            db.execute(
                text(
                    "DELETE FROM practice_sessions "
                    "WHERE student_id = :uid "
                    "OR assignment_id IN (SELECT id FROM assignments WHERE created_by = :uid)"
                ),
                params,
            )
        else:
            db.execute(
                text("DELETE FROM practice_sessions WHERE student_id = :uid"),
                params,
            )

    if has_sessions:
        clauses = ["teacher_id = :uid"]
        if has_classrooms:
            clauses.append(
                "classroom_id IN (SELECT id FROM classrooms WHERE teacher_id = :uid)"
            )
        if has_assignments and has_classrooms:
            clauses.append(
                "assignment_id IN ("
                "  SELECT id FROM assignments "
                "  WHERE created_by = :uid "
                "     OR classroom_id IN (SELECT id FROM classrooms WHERE teacher_id = :uid)"
                ")"
            )
        elif has_assignments:
            clauses.append(
                "assignment_id IN (SELECT id FROM assignments WHERE created_by = :uid)"
            )
        db.execute(
            text(f"DELETE FROM classroom_sessions WHERE {' OR '.join(clauses)}"),
            params,
        )

    if has_assignments:
        if has_classrooms:
            db.execute(
                text(
                    "DELETE FROM assignments "
                    "WHERE created_by = :uid "
                    "OR classroom_id IN (SELECT id FROM classrooms WHERE teacher_id = :uid)"
                ),
                params,
            )
        else:
            db.execute(
                text("DELETE FROM assignments WHERE created_by = :uid"),
                params,
            )

    if has_memberships:
        if has_classrooms:
            db.execute(
                text(
                    "DELETE FROM class_memberships "
                    "WHERE student_id = :uid "
                    "OR classroom_id IN (SELECT id FROM classrooms WHERE teacher_id = :uid)"
                ),
                params,
            )
        else:
            db.execute(
                text("DELETE FROM class_memberships WHERE student_id = :uid"),
                params,
            )

    if has_classrooms:
        db.execute(
            text("DELETE FROM classrooms WHERE teacher_id = :uid"),
            params,
        )


def _delete_user_records(db, u: User) -> tuple[str, str]:
    """Xóa sạch dữ liệu gắn với một tài khoản (cùng chính sách cho xóa đơn và xóa hàng loạt)."""
    from app.library.service import delete_saved_simulations_for_user
    from app.persistence.step_edit_models import (
        StepEditRevisionRecord,
        StepEditSessionRecord,
        VerifiedStepFeedbackRecord,
    )
    from app.sharing.service import delete_shares_for_user

    target_email = u.email
    target_name = u.display_name
    uid = u.id
    user_scope = f"user:{uid}"
    _ensure_admin_tables(db)
    _revoke_user_sessions(db, uid)
    tokens.delete_user_auth_records(db, uid)
    # Lock/scrub/delete shares before caller's saved_simulations (matches users -> shares -> saved lock order).
    delete_shares_for_user(db, uid)
    delete_saved_simulations_for_user(db, uid)

    existing_tables = set(sa_inspect(db.get_bind()).get_table_names())
    if VerifiedStepFeedbackRecord.__tablename__ in existing_tables:
        db.execute(
            delete(VerifiedStepFeedbackRecord).where(
                VerifiedStepFeedbackRecord.owner_scope == user_scope
            )
        )
    if StepEditRevisionRecord.__tablename__ in existing_tables:
        db.execute(
            delete(StepEditRevisionRecord).where(
                StepEditRevisionRecord.owner_scope == user_scope
            )
        )
    if StepEditSessionRecord.__tablename__ in existing_tables:
        db.execute(
            delete(StepEditSessionRecord).where(
                StepEditSessionRecord.owner_scope == user_scope
            )
        )
    if AnalysisUsageLedger.__tablename__ in existing_tables:
        db.execute(
            delete(AnalysisUsageLedger).where(AnalysisUsageLedger.scope == user_scope)
        )
    if AdminAnalysisTelemetry.__tablename__ in existing_tables:
        db.execute(
            update(AdminAnalysisTelemetry)
            .where(AdminAnalysisTelemetry.user_id == uid)
            .values(user_id=None)
        )
    db.execute(
        delete(AdminNotificationState).where(
            (AdminNotificationState.admin_user_id == uid)
            | AdminNotificationState.event_key.like(f"teacher_req:{uid}:%")
        )
    )
    db.execute(delete(UserAccountMeta).where(UserAccountMeta.user_id == uid))
    db.execute(delete(LearningHistoryEntry).where(LearningHistoryEntry.user_id == uid))
    _delete_retired_classroom_records(db, uid, existing_tables)
    db.delete(u)
    return target_email, target_name


def _forget_in_vacl(user_ids: list[int]) -> None:
    """VACL has its own store, so this runs only after the main database accepted the deletion."""
    from app.simulation import step_edit_router

    step_edit_router.forget_actors_in_vacl([str(uid) for uid in user_ids])


def _purge_deleted_users_in_memory(user_ids: list[int]) -> None:
    """Purge per-owner RAM caches and VACL state strictly AFTER the DB commit succeeds."""
    from app.simulation import step_edit_router

    for uid in user_ids:
        step_edit_router.purge_owner_in_memory_state(f"user:{uid}")
        _USER_EXTRA_META.pop(uid, None)
    _forget_in_vacl(user_ids)


@router.delete("/admin/users/{user_id}")
def admin_delete_user(user_id: int, caller: Caller = depends_caller()):
    admin_user = caller.require_admin()
    stmt = select(User).where(User.id == user_id)
    if caller.db.get_bind().dialect.name != "sqlite":
        stmt = stmt.with_for_update()
    u = caller.db.execute(stmt).scalar_one_or_none()
    if u is None:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    if u.id == admin_user.id or u.role == "admin":
        raise HTTPException(400, "Không thể xóa tài khoản Quản trị viên.")
    try:
        target_email, target_name = _delete_user_records(caller.db, u)
        caller.db.flush()
        _record_audit_log(
            caller.db,
            actor=admin_user.email,
            action="Xóa tài khoản",
            target=target_email,
            detail=f"Đã xóa tài khoản {target_name} ({target_email}).",
            severity="danger",
        )
        caller.db.commit()
    except IntegrityError as exc:
        caller.db.rollback()
        raise HTTPException(
            409,
            "Không thể xóa tài khoản vì vẫn còn dữ liệu học tập hoặc bản ghi liên kết trong cơ sở dữ liệu.",
        ) from exc
    _purge_deleted_users_in_memory([user_id])
    return {"ok": True}


@router.post("/admin/users/bulk")
def admin_bulk_users(body: AdminBulkUsersBody, caller: Caller = depends_caller()):
    """Thực thi thao tác hàng loạt có kiểm tra trước toàn bộ đối tượng trong cùng một transaction."""
    admin_user = caller.require_admin()
    _ensure_admin_tables(caller.db)

    if not body.userIds:
        raise HTTPException(400, "Vui lòng chọn ít nhất một tài khoản để thực hiện thao tác.")

    unique_ids: list[int] = []
    seen: set[int] = set()
    for raw_id in body.userIds:
        if not isinstance(raw_id, int) or isinstance(raw_id, bool) or raw_id <= 0:
            raise HTTPException(400, "Danh sách mã tài khoản chứa giá trị không hợp lệ.")
        if raw_id not in seen:
            seen.add(raw_id)
            unique_ids.append(raw_id)

    if len(unique_ids) > MAX_ADMIN_BULK_BATCH:
        raise HTTPException(
            400,
            f"Mỗi lần thao tác hàng loạt tối đa {MAX_ADMIN_BULK_BATCH} tài khoản (đã gửi {len(unique_ids)}).",
        )

    if body.action == "set_quota" and not body.resetToDefault and body.dailyLimit is None:
        raise HTTPException(400, "Vui lòng cung cấp hạn mức ngày hợp lệ (1–500 lượt/ngày) hoặc chọn đặt về mặc định.")

    user_stmt = select(User).where(User.id.in_(unique_ids)).order_by(User.id)
    if caller.db.bind is not None and caller.db.bind.dialect.name != "sqlite":
        user_stmt = user_stmt.with_for_update()
    rows = caller.db.execute(user_stmt).scalars().all()
    user_map = {u.id: u for u in rows}

    missing_ids = [uid for uid in unique_ids if uid not in user_map]
    if missing_ids:
        raise HTTPException(
            404,
            "Một hoặc nhiều tài khoản đã chọn không còn tồn tại. Vui lòng tải lại danh sách trước khi thao tác.",
        )

    protected_ids = [
        uid
        for uid in unique_ids
        if user_map[uid].id == admin_user.id or user_map[uid].role == "admin"
    ]
    if protected_ids:
        raise HTTPException(
            400,
            "Không thể áp dụng thao tác hàng loạt lên tài khoản Quản trị viên duy nhất.",
        )

    ordered_users = [user_map[uid] for uid in unique_ids]
    eligible: list[User] = []
    skipped_ids: list[int] = []

    if body.action in ("lock", "unlock"):
        for u in ordered_users:
            meta_row = _get_user_meta_row(caller.db, u.id)
            is_suspended = bool(meta_row is not None and meta_row.status == "suspended")
            if body.action == "lock":
                if is_suspended:
                    skipped_ids.append(u.id)
                else:
                    eligible.append(u)
            else:
                if not is_suspended:
                    skipped_ids.append(u.id)
                else:
                    eligible.append(u)
        if not eligible:
            raise HTTPException(
                400,
                "Tất cả tài khoản đã chọn đều đã ở trạng thái khóa."
                if body.action == "lock"
                else "Không có tài khoản nào đang bị khóa trong danh sách đã chọn.",
            )
    else:
        eligible = ordered_users

    now_dt = datetime.now(timezone.utc)
    processed_ids: list[int] = []
    processed_emails: list[str] = []

    try:
        for u in eligible:
            processed_ids.append(u.id)
            processed_emails.append(u.email)
            if body.action == "lock":
                meta_row = _ensure_user_meta_row(caller.db, u.id)
                _preserve_pending_activation_before_lock(meta_row, meta_row.status)
                meta_row.status = "suspended"
                meta_row.updated_at = now_dt
                _revoke_user_sessions(caller.db, u.id)
            elif body.action == "unlock":
                meta_row = _ensure_user_meta_row(caller.db, u.id)
                meta_row.status = _unlock_restored_status(u, meta_row)
                meta_row.updated_at = now_dt
            elif body.action == "set_quota":
                meta_row = _ensure_user_meta_row(caller.db, u.id)
                meta_row.custom_daily_limit = None if body.resetToDefault else int(body.dailyLimit)
                meta_row.updated_at = now_dt
            elif body.action == "delete":
                _delete_user_records(caller.db, u)
        caller.db.flush()
    except IntegrityError as exc:
        caller.db.rollback()
        raise HTTPException(
            409,
            "Không thể hoàn tất thao tác hàng loạt vì có tài khoản còn dữ liệu liên kết trong cơ sở dữ liệu. Không tài khoản nào bị thay đổi.",
        ) from exc

    preview_emails = ", ".join(processed_emails[:5])
    if len(processed_emails) > 5:
        preview_emails += f" và {len(processed_emails) - 5} tài khoản khác"
    skip_note = f" (bỏ qua {len(skipped_ids)} tài khoản không đổi trạng thái)" if skipped_ids else ""

    if body.action == "lock":
        audit_action = "Khóa hàng loạt"
        audit_sev = "warning"
        audit_detail = f"Đã khóa tạm thời {len(processed_ids)} tài khoản: {preview_emails}{skip_note}."
        msg = f"Đã khóa tạm thời {len(processed_ids)} tài khoản{skip_note}."
    elif body.action == "unlock":
        audit_action = "Mở khóa hàng loạt"
        audit_sev = "info"
        audit_detail = f"Đã mở khóa {len(processed_ids)} tài khoản: {preview_emails}{skip_note}."
        msg = f"Đã mở khóa {len(processed_ids)} tài khoản{skip_note}."
    elif body.action == "set_quota":
        audit_action = "Điều chỉnh hạn mức hàng loạt"
        audit_sev = "info"
        if body.resetToDefault:
            audit_detail = f"Đặt lại hạn mức mặc định theo vai trò cho {len(processed_ids)} tài khoản: {preview_emails}."
            msg = f"Đã đặt lại hạn mức mặc định theo vai trò cho {len(processed_ids)} tài khoản."
        else:
            audit_detail = f"Đặt hạn mức {body.dailyLimit} lượt/ngày cho {len(processed_ids)} tài khoản: {preview_emails}."
            msg = f"Đã cập nhật hạn mức {body.dailyLimit} lượt/ngày cho {len(processed_ids)} tài khoản."
    else:
        audit_action = "Xóa hàng loạt"
        audit_sev = "danger"
        audit_detail = f"Đã xóa vĩnh viễn {len(processed_ids)} tài khoản: {preview_emails}."
        msg = f"Đã xóa {len(processed_ids)} tài khoản."

    try:
        _record_audit_log(
            caller.db,
            actor=admin_user.email,
            action=audit_action,
            target=f"{len(processed_ids)} tài khoản",
            detail=audit_detail,
            severity=audit_sev,
        )
        caller.db.commit()
    except IntegrityError as exc:
        caller.db.rollback()
        raise HTTPException(
            409,
            "Không thể hoàn tất thao tác hàng loạt vì có tài khoản còn dữ liệu liên kết trong cơ sở dữ liệu. Không tài khoản nào bị thay đổi.",
        ) from exc

    if body.action == "delete":
        _purge_deleted_users_in_memory(processed_ids)
    return {
        "ok": True,
        "action": body.action,
        "requestedCount": len(unique_ids),
        "processedCount": len(processed_ids),
        "skippedCount": len(skipped_ids),
        "processedIds": processed_ids,
        "skippedIds": skipped_ids,
        "message": msg,
    }


@router.post("/admin/users/bulk-activation")
def admin_bulk_send_activation(
    body: AdminBulkActivationBody, caller: Caller = depends_caller()
):
    """Gửi lời mời kích hoạt cho danh sách tài khoản chờ kích hoạt được chọn (tối đa 50)."""
    admin_user = caller.require_admin()
    _ensure_admin_tables(caller.db)
    if not body.userIds:
        raise HTTPException(400, "Vui lòng chọn ít nhất một tài khoản để gửi lời mời kích hoạt.")

    unique_ids: list[int] = []
    seen: set[int] = set()
    for raw_id in body.userIds:
        if not isinstance(raw_id, int) or isinstance(raw_id, bool) or raw_id <= 0:
            raise HTTPException(400, "Danh sách mã tài khoản chứa giá trị không hợp lệ.")
        if raw_id not in seen:
            seen.add(raw_id)
            unique_ids.append(raw_id)

    if len(unique_ids) > MAX_ADMIN_BULK_BATCH:
        raise HTTPException(
            400,
            f"Mỗi lần gửi lời mời kích hoạt tối đa {MAX_ADMIN_BULK_BATCH} tài khoản (đã gửi {len(unique_ids)}).",
        )

    rows = (
        caller.db.execute(select(User).where(User.id.in_(unique_ids)).order_by(User.id))
        .scalars()
        .all()
    )
    user_map = {u.id: u for u in rows}
    missing_ids = [uid for uid in unique_ids if uid not in user_map]
    if missing_ids:
        raise HTTPException(
            404,
            "Một hoặc nhiều tài khoản đã chọn không còn tồn tại. Vui lòng tải lại danh sách trước khi thao tác.",
        )

    if any(user_map[uid].id == admin_user.id or user_map[uid].role == "admin" for uid in unique_ids):
        raise HTTPException(
            403,
            "Không thể đưa tài khoản Quản trị viên duy nhất vào thao tác gửi lời mời kích hoạt.",
        )

    if not mailer.email_available():
        raise HTTPException(
            503,
            "Kênh gửi email hiện chưa được bật hoặc chưa cấu hình hợp lệ trên máy chủ.",
        )

    meta_by_uid = {
        m.user_id: m
        for m in caller.db.execute(
            select(UserAccountMeta).where(UserAccountMeta.user_id.in_(unique_ids))
        )
        .scalars()
        .all()
    }
    eligible: list[tuple[User, UserAccountMeta]] = []
    skipped_ids: list[int] = []
    for uid in unique_ids:
        u = user_map[uid]
        m = meta_by_uid.get(uid)
        if m is not None and m.status == "pending_activation":
            eligible.append((u, m))
        else:
            skipped_ids.append(uid)

    if not eligible:
        raise HTTPException(
            409,
            "Không có tài khoản nào ở trạng thái chờ kích hoạt trong lựa chọn.",
        )

    accepted_count = 0
    failed_count = 0
    cooldown_count = 0
    volume_limited_count = 0
    unavailable_count = 0
    results: list[dict[str, Any]] = []
    # Commit snapshot trước vòng lặp để khóa từng tài khoản không rollback thay đổi chưa lưu.
    caller.db.commit()
    for u, m in eligible:
        out = _send_activation_invite_for_user(caller.db, u, m)
        caller.db.commit()
        st = out["status"]
        reason = out.get("reason")
        if st == "accepted":
            accepted_count += 1
        elif st == "throttled":
            if reason == "EMAIL_VOLUME_LIMIT":
                volume_limited_count += 1
            else:
                cooldown_count += 1
        elif st == "unavailable":
            unavailable_count += 1
        else:
            failed_count += 1
        results.append(
            {
                "userId": u.id,
                "email": u.email,
                "status": st,
                "reason": reason,
            }
        )

    throttled_count = cooldown_count + volume_limited_count
    parts = [f"nhà cung cấp email đã chấp nhận gửi {accepted_count}/{len(eligible)}"]
    if failed_count > 0:
        parts.append(f"gửi thất bại {failed_count}")
    if cooldown_count > 0:
        parts.append(f"đang chờ cooldown {cooldown_count}")
    if volume_limited_count > 0:
        parts.append(f"chạm giới hạn lưu lượng email {volume_limited_count}")
    if unavailable_count > 0:
        parts.append(f"kênh email không khả dụng {unavailable_count}")
    if skipped_ids:
        parts.append(f"bỏ qua {len(skipped_ids)} tài khoản không chờ kích hoạt")
    summary_msg = "Kết quả gửi lời mời kích hoạt: " + ", ".join(parts) + "."
    _record_audit_log(
        caller.db,
        actor=admin_user.email,
        action="Gửi lời mời kích hoạt hàng loạt",
        target=f"{len(eligible)} tài khoản",
        detail=summary_msg,
        severity="warning" if (failed_count > 0 or unavailable_count > 0 or volume_limited_count > 0) else "info",
    )
    return {
        "ok": accepted_count > 0 and failed_count == 0 and unavailable_count == 0 and volume_limited_count == 0,
        "requestedCount": len(unique_ids),
        "eligibleCount": len(eligible),
        "acceptedCount": accepted_count,
        "failedCount": failed_count,
        "throttledCount": throttled_count,
        "volumeLimitedCount": volume_limited_count,
        "unavailableCount": unavailable_count,
        "skippedCount": len(skipped_ids),
        "skippedIds": skipped_ids,
        "results": results,
        "message": summary_msg,
    }


@router.post("/admin/users/{user_id}/send-activation")
def admin_send_user_activation(user_id: int, caller: Caller = depends_caller()):
    """Gửi (hoặc gửi lại) lời mời kích hoạt cho một tài khoản `pending_activation`."""
    admin_user = caller.require_admin()
    _ensure_admin_tables(caller.db)
    target = caller.db.get(User, user_id)
    if target is None:
        raise HTTPException(404, "Không tìm thấy người dùng.")
    if target.id == admin_user.id or target.role == "admin":
        raise HTTPException(403, "Không thể gửi lời mời kích hoạt cho tài khoản Quản trị viên.")
    meta_row = _ensure_user_meta_row(caller.db, target.id)
    if meta_row.status == "suspended":
        raise HTTPException(409, "Tài khoản đang bị khóa, không thể gửi lời mời kích hoạt.")
    if meta_row.status != "pending_activation":
        raise HTTPException(409, "Tài khoản đã được kích hoạt hoặc không ở trạng thái chờ kích hoạt.")
    if not mailer.email_available():
        raise HTTPException(
            503,
            "Kênh gửi email hiện chưa được bật hoặc chưa cấu hình hợp lệ trên máy chủ.",
        )

    caller.db.commit()
    out = _send_activation_invite_for_user(caller.db, target, meta_row)
    st = out["status"]
    if st == "accepted":
        _record_audit_log(
            caller.db,
            actor=admin_user.email,
            action="Gửi lời mời kích hoạt",
            target=target.email,
            detail="Nhà cung cấp email đã chấp nhận yêu cầu gửi liên kết kích hoạt tài khoản.",
            severity="info",
        )
        return {
            "ok": True,
            "status": "accepted",
            "userId": target.id,
            "user": _user_public(target, caller.db, include_admin_fields=True),
            "message": f"Nhà cung cấp email đã chấp nhận gửi lời mời kích hoạt tới {target.email}.",
        }
    if st == "throttled":
        if out.get("reason") == "EMAIL_VOLUME_LIMIT":
            raise HTTPException(
                429,
                "Hệ thống tạm chạm giới hạn lưu lượng gửi email. Vui lòng thử lại sau.",
                headers={"Retry-After": "300"},
            )
        wait_s = int(out.get("retryAfterSeconds") or 60)
        raise HTTPException(
            429,
            "Vừa gửi lời mời kích hoạt cho tài khoản này. Vui lòng đợi một lát rồi thử lại.",
            headers={"Retry-After": str(wait_s)},
        )
    if st == "unavailable":
        raise HTTPException(
            503,
            "Kênh gửi email hiện không khả dụng trên máy chủ.",
        )
    _record_audit_log(
        caller.db,
        actor=admin_user.email,
        action="Gửi lời mời kích hoạt thất bại",
        target=target.email,
        detail=f"Nhà cung cấp email từ chối hoặc lỗi vận chuyển ({out.get('reason') or 'FAILED'}).",
        severity="warning",
    )
    caller.db.commit()
    raise HTTPException(
        502,
        "Nhà cung cấp email không chấp nhận yêu cầu gửi lời mời kích hoạt lúc này.",
    )


def _parse_budget_vnd(raw_str: str | None, fallback: int) -> int:
    if raw_str is None:
        return fallback
    digits = "".join(ch for ch in str(raw_str) if ch.isdigit())
    return int(digits) if digits else 0


@router.put("/admin/settings")
def admin_update_settings(
    body: AdminSystemSettingsBody, caller: Caller = depends_caller()
):
    admin_user = caller.require_admin()
    current_settings = _load_system_settings(caller.db)
    nested = body.settings if isinstance(body.settings, dict) else {}

    def _pick_int(keys: tuple[str, ...], current_key: str, lo: int, hi: int | None = None) -> int:
        for k in keys:
            val = getattr(body, k, None)
            if val is None and k in nested:
                val = nested[k]
            if val is not None:
                if isinstance(val, bool) or not isinstance(val, int):
                    raise HTTPException(422, f"Giá trị cấu hình {k} phải là số nguyên hợp lệ.")
                iv = int(val)
                if iv < lo or (hi is not None and iv > hi):
                    raise HTTPException(422, f"Giá trị cấu hình {k} nằm ngoài phạm vi cho phép.")
                return iv
        return int(current_settings.get(current_key, lo))

    def _pick_bool(key: str, default: bool) -> bool:
        val = getattr(body, key, None)
        if val is None and key in nested:
            val = nested[key]
        if val is None:
            return bool(current_settings.get(key, default))
        if not isinstance(val, bool):
            raise HTTPException(422, f"Giá trị cấu hình {key} phải là boolean hợp lệ.")
        return val

    student_daily = _pick_int(("studentDailyLimit", "studentDailyRequests"), "studentDailyLimit", 1, 500)
    teacher_daily = _pick_int(("teacherDailyLimit", "teacherDailyRequests"), "teacherDailyLimit", 1, 1000)
    student_tokens = _pick_int(("studentTokenLimit", "studentDailyTokens"), "studentTokenLimit", 1000)
    teacher_tokens = _pick_int(("teacherTokenLimit", "teacherDailyTokens"), "teacherTokenLimit", 1000)
    student_rpm = _pick_int(("studentRpmLimit", "studentRatePerMin"), "studentRpmLimit", 1, 120)
    teacher_rpm = _pick_int(("teacherRpmLimit", "teacherRatePerMin"), "teacherRpmLimit", 1, 120)
    guest_trial = _pick_int(("guestTrialLimit",), "guestTrialLimit", 0, 20)

    raw_budget_str = body.vndBudgetRaw
    if raw_budget_str is None and "vndBudgetRaw" in nested:
        raw_budget_str = str(nested["vndBudgetRaw"] or "")

    if body.monthlyBudgetVnd is not None:
        monthly_budget = int(body.monthlyBudgetVnd)
    elif "monthlyBudgetVnd" in nested and nested["monthlyBudgetVnd"] is not None:
        monthly_budget = int(nested["monthlyBudgetVnd"])
    elif raw_budget_str is not None:
        monthly_budget = _parse_budget_vnd(raw_budget_str, int(current_settings.get("monthlyBudgetVnd", 0)))
    else:
        monthly_budget = int(current_settings.get("monthlyBudgetVnd", 3000000))

    auto_cutoff_provided = (
        body.autoCutoffEnabled is not None or "autoCutoffEnabled" in nested
    )
    auto_cutoff = _pick_bool("autoCutoffEnabled", True)
    budget_cap_mode = (
        body.budgetCapMode
        or nested.get("budgetCapMode")
        or (
            (
                "chặn yêu cầu mới & thông báo Quản trị viên"
                if auto_cutoff
                else "chỉ cảnh báo Quản trị viên"
            )
            if auto_cutoff_provided
            else str(
                current_settings.get(
                    "budgetCapMode",
                    "chặn yêu cầu mới & thông báo Quản trị viên",
                )
            )
        )
    )
    raw_teacher_verify = (
        body.teacherVerifyMode
        if body.teacherVerifyMode is not None
        else nested.get("teacherVerifyMode")
        if "teacherVerifyMode" in nested
        else None
    )
    if raw_teacher_verify is not None:
        if not isinstance(raw_teacher_verify, str) or raw_teacher_verify.strip() not in _ALLOWED_TEACHER_VERIFY_MODES:
            raise HTTPException(422, "Chế độ xác minh giáo viên không hợp lệ hoặc chưa được hỗ trợ.")
        teacher_verify_mode = raw_teacher_verify.strip()
    else:
        teacher_verify_mode = str(
            current_settings.get("teacherVerifyMode", "cần Quản trị viên duyệt trước khi kích hoạt")
        )
    maintenance_mode = _pick_bool("maintenanceMode", False)
    allow_registrations = _pick_bool("allowNewRegistrations", True)
    vnd_budget_display = (
        raw_budget_str.strip()
        if isinstance(raw_budget_str, str)
        else (
            str(current_settings.get("vndBudgetRaw", ""))
            if body.monthlyBudgetVnd is None and "monthlyBudgetVnd" not in nested
            else (f"{monthly_budget:,}".replace(",", ".") if monthly_budget > 0 else "")
        )
    )

    now_iso = datetime.now(timezone.utc).isoformat()
    saved_settings = _save_system_settings(
        caller.db,
        {
            "studentDailyLimit": student_daily,
            "teacherDailyLimit": teacher_daily,
            "studentTokenLimit": student_tokens,
            "teacherTokenLimit": teacher_tokens,
            "studentRpmLimit": student_rpm,
            "teacherRpmLimit": teacher_rpm,
            "monthlyBudgetVnd": monthly_budget,
            "vndBudgetRaw": vnd_budget_display,
            "autoCutoffEnabled": auto_cutoff,
            "budgetCapMode": budget_cap_mode,
            "guestTrialLimit": guest_trial,
            "teacherVerifyMode": teacher_verify_mode,
            "maintenanceMode": maintenance_mode,
            "allowNewRegistrations": allow_registrations,
            "updatedAt": now_iso,
        },
    )
    budget_touched = (
        body.monthlyBudgetVnd is not None
        or "monthlyBudgetVnd" in nested
        or raw_budget_str is not None
    )
    audit_detail = (
        f"Hạn mức mặc định: Học sinh {student_daily} lượt/ngày, Giáo viên {teacher_daily} lượt/ngày, "
        f"Lượt thử khách={guest_trial}, Xác minh GV={teacher_verify_mode}, "
        f"Bảo trì={'bật' if maintenance_mode else 'tắt'}, Đăng ký mới={'mở' if allow_registrations else 'đóng'}"
        + (f", Ngân sách dự kiến tháng={monthly_budget:,} VND." if budget_touched else ".")
    )
    _record_audit_log(
        caller.db,
        actor=admin_user.email,
        action="Cập nhật cài đặt hệ thống",
        target="Cấu hình toàn hệ thống",
        detail=audit_detail,
        severity="info",
    )
    return {"ok": True, "settings": saved_settings}


@router.get("/admin/export/users")
def admin_export_users_csv(
    ids: str | None = Query(default=None),
    caller: Caller = depends_caller(),
):
    admin_user = caller.require_admin()
    selected_ids: list[int] | None = None
    if ids is not None and ids.strip():
        parts = [p.strip() for p in ids.split(",") if p.strip()]
        parsed: list[int] = []
        seen_ids: set[int] = set()
        for part in parts:
            if not part.isdigit() or int(part) <= 0:
                raise HTTPException(400, "Tham số danh sách mã tài khoản xuất CSV không hợp lệ.")
            val = int(part)
            if val not in seen_ids:
                seen_ids.add(val)
                parsed.append(val)
        if not parsed:
            raise HTTPException(400, "Danh sách mã tài khoản xuất CSV đang trống.")
        if len(parsed) > MAX_ADMIN_BULK_BATCH * 2:
            raise HTTPException(400, f"Tối đa xuất chọn lọc {MAX_ADMIN_BULK_BATCH * 2} tài khoản mỗi lần.")
        selected_ids = parsed

    if selected_ids is not None:
        users = (
            caller.db.execute(
                select(User).where(User.id.in_(selected_ids)).order_by(User.created_at.desc())
            )
            .scalars()
            .all()
        )
    else:
        users = caller.db.execute(select(User).order_by(User.created_at.desc())).scalars().all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Họ và tên",
            "Email",
            "Vai trò",
            "Trạng thái",
            "Trường / Đơn vị",
            "Hạn mức ngày",
            "Đã dùng hôm nay",
            "Bắt buộc đổi mật khẩu",
            "Ngày tạo",
            "Xác minh email",
        ]
    )
    for u in users:
        pub = _user_public(u, caller.db, include_admin_fields=True)
        org = (pub.get("school") or pub.get("workplace") or "").strip()
        writer.writerow(
            [
                _csv_safe_cell(pub["id"]),
                _csv_safe_cell(pub["displayName"]),
                _csv_safe_cell(pub["email"]),
                _csv_safe_cell(pub["role"]),
                _csv_safe_cell(pub["status"]),
                _csv_safe_cell(org),
                _csv_safe_cell(pub["dailyLimit"]),
                _csv_safe_cell(pub["usedToday"]),
                "Có" if pub["mustChangePassword"] else "Không",
                _csv_safe_cell(pub["createdAt"] or ""),
                "Đã xác minh" if pub.get("emailVerified") else "Chưa xác minh",
            ]
        )

    _record_audit_log(
        caller.db,
        actor=admin_user.email,
        action="Xuất danh sách tài khoản đã chọn" if selected_ids is not None else "Xuất danh sách tài khoản",
        target=f"{len(users)} tài khoản",
        detail=(
            "Xuất tệp CSV danh sách tài khoản đã chọn (đã ẩn trường nhạy cảm)."
            if selected_ids is not None
            else "Xuất tệp CSV danh sách tài khoản người dùng (đã ẩn trường nhạy cảm)."
        ),
        severity="info",
    )
    date_tag = datetime.now(timezone.utc).strftime("%Y%m%d")
    csv_bytes = buf.getvalue().encode("utf-8-sig")
    file_prefix = brand_export_filename(
        "tai-khoan-da-chon" if selected_ids is not None else "danh-sach-tai-khoan"
    )
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{file_prefix}-{date_tag}.csv"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/admin/export/audit-logs")
def admin_export_audit_logs_csv(caller: Caller = depends_caller()):
    admin_user = caller.require_admin()
    existing_logs = _list_audit_logs(caller.db)
    _record_audit_log(
        caller.db,
        actor=admin_user.email,
        action="Xuất nhật ký quản trị",
        target=f"{len(existing_logs)} bản ghi",
        detail="Xuất tệp CSV nhật ký thao tác quản trị hệ thống.",
        severity="info",
    )
    logs_for_export = _list_audit_logs(caller.db)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "ID",
            "Thời gian",
            "Quản trị viên",
            "Thao tác",
            "Đối tượng",
            "Mức độ",
            "Chi tiết",
        ]
    )
    for item in logs_for_export:
        writer.writerow(
            [
                _csv_safe_cell(item.get("id", "")),
                _csv_safe_cell(item.get("timestamp") or item.get("time") or ""),
                _csv_safe_cell(item.get("actor", "")),
                _csv_safe_cell(item.get("action", "")),
                _csv_safe_cell(item.get("target", "")),
                _csv_safe_cell(item.get("severity", "info")),
                _csv_safe_cell(item.get("detail", "")),
            ]
        )

    date_tag = datetime.now(timezone.utc).strftime("%Y%m%d")
    csv_bytes = buf.getvalue().encode("utf-8-sig")
    audit_csv_name = brand_export_filename(f"nhat-ky-quan-tri-{date_tag}.csv")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{audit_csv_name}"',
            "Cache-Control": "no-store",
        },
    )
