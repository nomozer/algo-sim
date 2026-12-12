"""Gửi thư giao dịch: xác minh email, đặt lại mật khẩu, thông báo đổi mật khẩu.

Nhà cung cấp chính thức là Resend (REST `POST https://api.resend.com/emails`, gọi bằng `httpx` có sẵn — không thêm
SDK). SMTP cũ (`ALGOSIM_SMTP_*`) vẫn được giữ cho cấu hình đã có. Không có cấu hình hợp lệ thì tính năng ở trạng
thái KHÔNG KHẢ DỤNG: không gửi, không giả vờ đã gửi, không chặn đăng nhập hay phân tích hình học.

Kết quả gửi chỉ có nghĩa "nhà cung cấp đã NHẬN yêu cầu" (`accepted`), không phải "người nhận đã nhận thư".
Nhật ký không bao giờ chứa khoá API, token, nội dung thư hay địa chỉ đầy đủ (chỉ tên miền người nhận).
"""

from __future__ import annotations

import ipaddress
import logging
import os
import re
import smtplib
import ssl
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import parseaddr
from urllib.parse import urlsplit

import httpx

from ..branding import brand_user_agent

_log = logging.getLogger("algosim.email")

RESEND_API_URL = "https://api.resend.com/emails"
_HTTP_TIMEOUT = httpx.Timeout(10.0, connect=5.0)
_DEFAULT_PUBLIC_APP_URL = "http://localhost:3000"


@dataclass(frozen=True)
class OutgoingEmail:
    to: str
    subject: str
    html: str
    text: str
    #: `verify_email` | `password_reset` | `account_activation` | `password_changed` | `smoke_test` — chỉ để ghi nhật ký/kiểm thử.
    category: str
    idempotency_key: str | None = None


@dataclass(frozen=True)
class SendResult:
    #: `accepted` | `failed` | `unavailable` | `throttled`
    status: str
    provider_id: str | None = None
    #: Mã máy cho nhật ký/kiểm thử — KHÔNG hiển thị cho người dùng.
    reason: str | None = None


Transport = Callable[[OutgoingEmail], SendResult]
_TEST_TRANSPORT: Transport | None = None


def set_email_transport(transport: Transport | None) -> None:
    """Gắn kênh gửi giả cho kiểm thử (không bao giờ gọi Resend thật trong pytest/CI)."""
    global _TEST_TRANSPORT
    _TEST_TRANSPORT = transport


def _env(name: str) -> str:
    val = os.getenv(name, "").strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        return val[1:-1].strip()
    return val


def _is_production_env() -> bool:
    return _env("ALGOSIM_ENV").lower() in ("production", "prod")


def _truthy(raw: str) -> bool:
    return raw.strip().lower() in ("1", "true", "yes", "on")


def email_provider() -> str:
    raw = _env("EMAIL_PROVIDER").lower()
    if raw:
        return raw
    # Tương thích ngược: cấu hình SMTP cũ không khai EMAIL_PROVIDER.
    return "smtp" if _env("ALGOSIM_SMTP_HOST") else "resend"


def _is_local_or_loopback_host(host: str) -> bool:
    norm = (host or "").strip().lower().strip("[]")
    if not norm:
        return True
    if _is_loopback_host(norm) or norm in ("0.0.0.0", "::"):
        return True
    if norm.endswith((".localhost", ".local", ".invalid")):
        return True
    return False


def normalize_public_origin(
    raw: str | None,
    *,
    require_https: bool = False,
    disallow_loopback: bool = False,
) -> str | None:
    """Chuẩn hóa origin public (`http`/`https` + host[:port]); trả None nếu không hợp lệ."""
    if raw is None:
        return None
    val = raw.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
        val = val[1:-1].strip()
    if not val or re.search(r"\s", val) or "\\" in val:
        return None
    try:
        parts = urlsplit(val)
        _ = parts.port
    except ValueError:
        return None
    scheme = parts.scheme.lower()
    host = parts.hostname
    if scheme not in ("http", "https") or not parts.netloc or not host:
        return None
    if require_https and scheme != "https":
        return None
    if parts.username is not None or parts.password is not None or "@" in parts.netloc:
        return None
    if ".." in host or host.startswith(".") or host.endswith("."):
        return None
    if disallow_loopback and _is_local_or_loopback_host(host):
        return None
    if parts.query or parts.fragment or parts.path not in ("", "/"):
        return None
    return f"{scheme}://{parts.netloc.lower()}"


def public_app_url() -> str | None:
    """Nguồn gốc frontend cố định do vận hành cấu hình — KHÔNG bao giờ lấy từ Host header của yêu cầu."""
    raw = _env("ALGOSIM_PUBLIC_APP_URL")
    is_prod = _is_production_env()
    if raw:
        return normalize_public_origin(
            raw,
            require_https=is_prod,
            disallow_loopback=is_prod,
        )
    if is_prod:
        return None
    return _DEFAULT_PUBLIC_APP_URL


def _sender() -> str:
    if email_provider() == "smtp":
        return _env("EMAIL_FROM") or _env("ALGOSIM_SMTP_FROM")
    return _env("EMAIL_FROM")


def _sender_valid(sender: str) -> bool:
    _, addr = parseaddr(sender)
    return bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", addr or ""))


def readiness() -> dict:
    """Trạng thái cấu hình — chỉ boolean và mã lỗi, không có giá trị bí mật."""
    provider = email_provider()
    sender = _sender()
    raw_app_url = _env("ALGOSIM_PUBLIC_APP_URL")
    app_url = public_app_url()
    otp_secret_configured = bool(_env("ALGOSIM_OTP_SECRET") or _env("APP_SESSION_SECRET"))
    warnings: list[str] = []
    if not raw_app_url and app_url is not None:
        warnings.append("PUBLIC_APP_URL_DEFAULT_LOCALHOST")
    if not otp_secret_configured:
        warnings.append("OTP_SECRET_EPHEMERAL_FALLBACK")
    issues: list[str] = []
    _, sender_addr = parseaddr(sender)
    sender_domain = sender_addr.split("@", 1)[1] if "@" in sender_addr else None
    if _TEST_TRANSPORT is not None:
        test_issues: list[str] = []
        if app_url is None:
            test_issues.append("PUBLIC_APP_URL_INVALID" if raw_app_url else "PUBLIC_APP_URL_MISSING")
        return {
            "provider": "test",
            "enabled": True,
            "available": not test_issues,
            "issues": test_issues,
            "warnings": warnings,
            "senderDomain": sender_domain,
            "publicAppUrl": app_url,
            "publicAppUrlConfigured": bool(raw_app_url),
            "otpSecretConfigured": otp_secret_configured,
        }
    if provider == "resend":
        enabled = _truthy(_env("EMAIL_ENABLED"))
        if not enabled:
            issues.append("EMAIL_DISABLED")
        if not _env("RESEND_API_KEY"):
            issues.append("RESEND_API_KEY_MISSING")
    elif provider == "smtp":
        enabled_raw = _env("EMAIL_ENABLED")
        enabled = _truthy(enabled_raw) if enabled_raw else True
        if not enabled:
            issues.append("EMAIL_DISABLED")
        if not _env("ALGOSIM_SMTP_HOST"):
            issues.append("SMTP_HOST_MISSING")
    else:
        enabled = False
        issues.append("EMAIL_PROVIDER_UNSUPPORTED")
    if not _sender_valid(sender):
        issues.append("EMAIL_FROM_INVALID")
    if app_url is None:
        issues.append("PUBLIC_APP_URL_INVALID" if raw_app_url else "PUBLIC_APP_URL_MISSING")
    return {
        "provider": provider,
        "enabled": enabled,
        "available": not issues,
        "issues": issues,
        "warnings": warnings,
        "senderDomain": sender_domain,
        "publicAppUrl": app_url,
        "publicAppUrlConfigured": bool(raw_app_url),
        "otpSecretConfigured": otp_secret_configured,
    }


def email_available() -> bool:
    return bool(readiness()["available"])


# ── Giới hạn khối lượng (chống dội thư và bảo vệ hạn mức nhà cung cấp) ─────────────────────────────────────────────
# Lưu trong bộ nhớ tiến trình (mỗi worker uvicorn một bộ đếm, đặt lại khi khởi động lại) — KHÔNG phải giới hạn phân
# tán. Đủ cho mô hình VPS một worker; nhiều worker cần lớp giới hạn dùng chung.
_VOLUME_LOCK = threading.Lock()
_SLOT_SEQ = 0
_SlotToken = tuple[float, int]
_RECIPIENT_SENDS: dict[tuple[str, str], deque[_SlotToken]] = {}
_GLOBAL_SENDS: deque[_SlotToken] = deque()
_GLOBAL_DAILY_SENDS: deque[_SlotToken] = deque()
_PUBLIC_SENDS: deque[_SlotToken] = deque()
_PUBLIC_DAILY_SENDS: deque[_SlotToken] = deque()
_PUBLIC_EMAIL_CATEGORIES = frozenset({"verify_email", "password_reset"})
_WINDOW_S = 3600.0
_DAY_WINDOW_S = 86400.0
# Các mã thất bại chắc chắn nhà cung cấp CHƯA tiếp nhận (an toàn hoàn slot/rollback token).
# Các lỗi mơ hồ (PROVIDER_TIMEOUT, PROVIDER_NETWORK_ERROR, TRANSPORT_EXCEPTION, 5xx) KHÔNG tự hoàn slot
# vì nhà cung cấp có thể đã nhận và gửi thư trên đường truyền.
_DEFINITE_NON_DELIVERY_REASONS = frozenset({
    "EMAIL_NOT_CONFIGURED",
    "EMAIL_VOLUME_LIMIT",
    "PROVIDER_RATE_LIMITED",
    "PROVIDER_HTTP_400",
    "PROVIDER_HTTP_401",
    "PROVIDER_HTTP_403",
    "PROVIDER_HTTP_404",
    "PROVIDER_HTTP_422",
    "SMTP_TLS_ERROR",
    "SMTP_TLS_REQUIRED",
    "SMTP_AUTH_ERROR",
})


def is_definite_non_delivery(result: SendResult) -> bool:
    """Chỉ True khi chắc chắn nhà cung cấp từ chối / chưa từng gửi thư (an toàn để hoàn slot & thu hồi token)."""
    if result.status in ("unavailable", "throttled"):
        return True
    if result.status != "failed":
        return False
    return (result.reason or "") in _DEFINITE_NON_DELIVERY_REASONS


def _int_env(name: str, default: int, low: int, high: int) -> int:
    try:
        return min(high, max(low, int(_env(name) or default)))
    except ValueError:
        return default


def _optional_int_env(name: str, low: int, high: int) -> int | None:
    raw = _env(name)
    if not raw:
        return None
    try:
        return min(high, max(low, int(raw)))
    except ValueError:
        return None


def reset_volume_limits() -> None:
    global _SLOT_SEQ
    with _VOLUME_LOCK:
        _SLOT_SEQ = 0
        _RECIPIENT_SENDS.clear()
        _GLOBAL_SENDS.clear()
        _GLOBAL_DAILY_SENDS.clear()
        _PUBLIC_SENDS.clear()
        _PUBLIC_DAILY_SENDS.clear()


def _prune_window(dq: deque[_SlotToken], cutoff: float) -> None:
    while dq and dq[0][0] <= cutoff:
        dq.popleft()


def _reserve_volume_slot(recipient: str, category: str = "general") -> _SlotToken | None:
    global _SLOT_SEQ
    per_recipient = _int_env("EMAIL_MAX_PER_RECIPIENT_PER_HOUR", 5, 1, 50)
    daily_cap = _int_env("EMAIL_MAX_PER_DAY", 100, 1, 100000)
    hourly_cap = _int_env("EMAIL_MAX_PER_HOUR", 100, 1, 10000)
    global_cap = min(hourly_cap, daily_cap)

    cat = (category or "general").strip().lower() or "general"
    is_public = cat in _PUBLIC_EMAIL_CATEGORIES

    pub_day_override = _optional_int_env("EMAIL_PUBLIC_MAX_PER_DAY", 1, daily_cap)
    if pub_day_override is not None:
        public_daily_cap = pub_day_override
    elif daily_cap >= 4:
        public_daily_cap = max(1, daily_cap // 2)
    else:
        public_daily_cap = daily_cap

    pub_hour_override = _optional_int_env("EMAIL_PUBLIC_MAX_PER_HOUR", 1, global_cap)
    if pub_hour_override is not None:
        public_hourly_cap = pub_hour_override
    elif global_cap >= 4:
        public_hourly_cap = max(1, global_cap // 2)
    else:
        public_hourly_cap = global_cap

    now = time.monotonic()
    cutoff = now - _WINDOW_S
    day_cutoff = now - _DAY_WINDOW_S
    key = (recipient.strip().lower(), cat)
    with _VOLUME_LOCK:
        _prune_window(_GLOBAL_SENDS, cutoff)
        _prune_window(_GLOBAL_DAILY_SENDS, day_cutoff)
        _prune_window(_PUBLIC_SENDS, cutoff)
        _prune_window(_PUBLIC_DAILY_SENDS, day_cutoff)
        dq = _RECIPIENT_SENDS.setdefault(key, deque())
        _prune_window(dq, cutoff)
        if (
            len(dq) >= per_recipient
            or len(_GLOBAL_SENDS) >= global_cap
            or len(_GLOBAL_DAILY_SENDS) >= daily_cap
        ):
            return None
        if is_public and (
            len(_PUBLIC_SENDS) >= public_hourly_cap
            or len(_PUBLIC_DAILY_SENDS) >= public_daily_cap
        ):
            return None
        _SLOT_SEQ += 1
        slot: _SlotToken = (now, _SLOT_SEQ)
        dq.append(slot)
        _GLOBAL_SENDS.append(slot)
        _GLOBAL_DAILY_SENDS.append(slot)
        if is_public:
            _PUBLIC_SENDS.append(slot)
            _PUBLIC_DAILY_SENDS.append(slot)
        if len(_RECIPIENT_SENDS) > 4096:
            for stale in [k for k, v in _RECIPIENT_SENDS.items() if not v or v[-1][0] <= cutoff]:
                _RECIPIENT_SENDS.pop(stale, None)
        return slot


def _reserve_volume(recipient: str, category: str = "general") -> bool:
    return _reserve_volume_slot(recipient, category) is not None


def _release_volume_slot(recipient: str, slot: _SlotToken | None, category: str = "general") -> None:
    if slot is None:
        return
    cat = (category or "general").strip().lower() or "general"
    key = (recipient.strip().lower(), cat)
    with _VOLUME_LOCK:
        dq = _RECIPIENT_SENDS.get(key)
        if dq:
            try:
                dq.remove(slot)
            except ValueError:
                pass
            if not dq:
                _RECIPIENT_SENDS.pop(key, None)
        for target in (_GLOBAL_SENDS, _GLOBAL_DAILY_SENDS, _PUBLIC_SENDS, _PUBLIC_DAILY_SENDS):
            try:
                target.remove(slot)
            except ValueError:
                pass


# ── Kênh gửi ────────────────────────────────────────────────────────────────────────────────────────────────────────

def _resend_transport(msg: OutgoingEmail) -> SendResult:
    headers = {
        "Authorization": f"Bearer {_env('RESEND_API_KEY')}",
        "Content-Type": "application/json",
        "User-Agent": brand_user_agent(),
    }
    if msg.idempotency_key:
        headers["Idempotency-Key"] = msg.idempotency_key[:256]
    payload = {"from": _sender(), "to": [msg.to], "subject": msg.subject, "html": msg.html, "text": msg.text}
    try:
        resp = httpx.post(RESEND_API_URL, json=payload, headers=headers, timeout=_HTTP_TIMEOUT)
    except httpx.TimeoutException:
        return SendResult("failed", reason="PROVIDER_TIMEOUT")
    except httpx.HTTPError:
        return SendResult("failed", reason="PROVIDER_NETWORK_ERROR")
    if resp.status_code == 429:
        return SendResult("failed", reason="PROVIDER_RATE_LIMITED")
    if 200 <= resp.status_code < 300:
        try:
            provider_id = str(resp.json().get("id") or "") or None
        except ValueError:
            provider_id = None
        return SendResult("accepted", provider_id=provider_id)
    return SendResult("failed", reason=f"PROVIDER_HTTP_{resp.status_code}")


def _is_loopback_host(host: str) -> bool:
    norm = (host or "").strip().lower().strip("[]")
    if norm == "localhost":
        return True
    try:
        return bool(ipaddress.ip_address(norm).is_loopback)
    except ValueError:
        return False


def _smtp_transport(msg: OutgoingEmail) -> SendResult:
    em = EmailMessage()
    em["Subject"] = msg.subject
    em["From"] = _sender()
    em["To"] = msg.to
    em.set_content(msg.text)
    em.add_alternative(msg.html, subtype="html")
    host = _env("ALGOSIM_SMTP_HOST")
    port = _int_env("ALGOSIM_SMTP_PORT", 587, 1, 65535)
    user, password = _env("ALGOSIM_SMTP_USER"), _env("ALGOSIM_SMTP_PASSWORD")
    use_implicit_ssl = _env("ALGOSIM_SMTP_SSL") == "1" or port == 465
    use_starttls = _env("ALGOSIM_SMTP_STARTTLS") != "0"
    if not use_implicit_ssl and not use_starttls and not _is_loopback_host(host):
        return SendResult("failed", reason="SMTP_TLS_REQUIRED")
    tls_context = ssl.create_default_context()
    try:
        if use_implicit_ssl:
            with smtplib.SMTP_SSL(host, port, timeout=10, context=tls_context) as client:
                if user and password:
                    client.login(user, password)
                client.send_message(em)
        else:
            with smtplib.SMTP(host, port, timeout=10) as client:
                if use_starttls:
                    client.starttls(context=tls_context)
                if user and password:
                    client.login(user, password)
                client.send_message(em)
    except (ssl.SSLError, smtplib.SMTPNotSupportedError):
        return SendResult("failed", reason="SMTP_TLS_ERROR")
    except smtplib.SMTPAuthenticationError:
        return SendResult("failed", reason="SMTP_AUTH_ERROR")
    except (OSError, smtplib.SMTPException):
        return SendResult("failed", reason="SMTP_ERROR")
    return SendResult("accepted")


def send_email(msg: OutgoingEmail) -> SendResult:
    """Một lần thử, có timeout, không thử lại vô hạn. Không bao giờ ném lỗi ra ngoài."""
    if not email_available():
        result = SendResult("unavailable", reason="EMAIL_NOT_CONFIGURED")
    else:
        slot = _reserve_volume_slot(msg.to, msg.category)
        if slot is None:
            result = SendResult("throttled", reason="EMAIL_VOLUME_LIMIT")
        else:
            transport = _TEST_TRANSPORT or (_smtp_transport if email_provider() == "smtp" else _resend_transport)
            try:
                result = transport(msg)
            except Exception:  # noqa: BLE001 — kênh gửi lỗi không được làm hỏng yêu cầu HTTP
                result = SendResult("failed", reason="TRANSPORT_EXCEPTION")
            if is_definite_non_delivery(result):
                _release_volume_slot(msg.to, slot, msg.category)
    domain = msg.to.rsplit("@", 1)[-1].lower() if "@" in msg.to else "?"
    log_fn = _log.info if result.status == "accepted" else _log.warning
    log_fn(
        "email category=%s status=%s reason=%s provider_id=%s recipient_domain=%s",
        msg.category, result.status, result.reason, result.provider_id, domain,
    )
    return result
