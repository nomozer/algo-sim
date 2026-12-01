"""Token dùng một lần (xác minh email, đặt lại mật khẩu, mã OTP 6 chữ số) và trạng thái xác minh email.

Token liên kết thô và mã OTP 6 chữ số chỉ tồn tại trong thư gửi đi; CSDL chỉ giữ SHA-256 (với token ngẫu nhiên dài)
hoặc HMAC-SHA256 khóa máy chủ gắn ngữ cảnh (với mã OTP 6 chữ số). Tiêu thụ là MỘT câu `UPDATE … WHERE
consumed_at IS NULL AND revoked_at IS NULL AND expires_at > now`: hai yêu cầu đồng thời dùng cùng mã/token thì
nhiều nhất một yêu cầu thấy `rowcount == 1`.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import delete, func, or_, select, update

from ..persistence.classroom_models import AuthToken, EmailVerification, User

PURPOSE_EMAIL_VERIFICATION = "email_verification"
PURPOSE_PASSWORD_RESET = "password_reset"
PURPOSE_ACCOUNT_ACTIVATION = "account_activation"
PURPOSE_PASSWORD_RESET_OTP = "password_reset_otp"
PURPOSE_PASSWORD_RESET_GRANT = "password_reset_grant"
PURPOSE_EMAIL_VERIFICATION_OTP = "email_verification_otp"
_PURPOSE_PASSWORD_RESET_OTP_FAIL = "password_reset_otp_fail"
_PURPOSE_EMAIL_VERIFY_OTP_FAIL = "email_verify_otp_fail"

_PURPOSES = frozenset({
    PURPOSE_EMAIL_VERIFICATION,
    PURPOSE_PASSWORD_RESET,
    PURPOSE_ACCOUNT_ACTIVATION,
    PURPOSE_PASSWORD_RESET_GRANT,
})
_OTP_PURPOSES = frozenset({
    PURPOSE_PASSWORD_RESET_OTP,
    PURPOSE_EMAIL_VERIFICATION_OTP,
})
_OTP_FAIL_PURPOSE = {
    PURPOSE_PASSWORD_RESET_OTP: _PURPOSE_PASSWORD_RESET_OTP_FAIL,
    PURPOSE_EMAIL_VERIFICATION_OTP: _PURPOSE_EMAIL_VERIFY_OTP_FAIL,
}

#: Giới hạn hợp lệ của TTL (phút) đọc từ môi trường; ngoài khoảng thì kẹp lại, sai cú pháp thì dùng mặc định.
_TTL_BOUNDS = {
    PURPOSE_EMAIL_VERIFICATION: ("EMAIL_VERIFICATION_TOKEN_TTL_MINUTES", 1440, 15, 10080),
    PURPOSE_PASSWORD_RESET: ("PASSWORD_RESET_TOKEN_TTL_MINUTES", 15, 5, 60),
    PURPOSE_ACCOUNT_ACTIVATION: ("ACCOUNT_ACTIVATION_TOKEN_TTL_MINUTES", 4320, 30, 10080),
    PURPOSE_PASSWORD_RESET_OTP: ("PASSWORD_RESET_OTP_TTL_MINUTES", 15, 5, 30),
    PURPOSE_PASSWORD_RESET_GRANT: ("PASSWORD_RESET_GRANT_TTL_MINUTES", 10, 5, 30),
    PURPOSE_EMAIL_VERIFICATION_OTP: ("EMAIL_VERIFICATION_OTP_TTL_MINUTES", 15, 5, 60),
}
#: Token đã dùng/thu hồi/hết hạn được dọn sau khoảng này (giữ ngắn hạn để điều tra sự cố).
_RETENTION = timedelta(days=7)
MAX_OTP_ATTEMPTS = 5
MAX_OTP_WINDOW_ATTEMPTS = 10
_OTP_ATTEMPT_WINDOW = timedelta(minutes=15)
_EPOCH = datetime(1970, 1, 1)
_PROCESS_OTP_SECRET = secrets.token_bytes(32)


def _otp_hmac_key() -> bytes:
    """Khóa HMAC-SHA256 phía máy chủ cho mã OTP 6 chữ số (không bao giờ dùng bare SHA-256 cho không gian 10^6)."""
    raw = os.getenv("ALGOSIM_OTP_SECRET", "").strip() or os.getenv("APP_SESSION_SECRET", "").strip()
    if raw:
        return hashlib.sha256(b"axo-otp-hmac-key-v1:" + raw.encode("utf-8")).digest()
    return _PROCESS_OTP_SECRET


def max_otp_attempts() -> int:
    raw = os.getenv("OTP_MAX_ATTEMPTS", "").strip()
    try:
        val = int(raw) if raw else MAX_OTP_ATTEMPTS
    except ValueError:
        val = MAX_OTP_ATTEMPTS
    return min(10, max(3, val))


def max_otp_window_attempts() -> int:
    """Ngưỡng thử sai cộng dồn qua các lần gửi lại trong cửa sổ 15 phút (tránh reset bộ đếm bằng resend)."""
    raw = os.getenv("OTP_MAX_WINDOW_ATTEMPTS", "").strip()
    per_code = max_otp_attempts()
    try:
        val = int(raw) if raw else MAX_OTP_WINDOW_ATTEMPTS
    except ValueError:
        val = MAX_OTP_WINDOW_ATTEMPTS
    return min(25, max(per_code, val))


def _count_window_otp_fails(session, *, user_id: int, fail_purpose: str, now: datetime) -> int:
    cutoff = now - _OTP_ATTEMPT_WINDOW
    return int(
        session.execute(
            select(func.count(AuthToken.id)).where(
                AuthToken.user_id == user_id,
                AuthToken.purpose == fail_purpose,
                AuthToken.created_at >= cutoff,
            )
        ).scalar_one()
        or 0
    )


def otp_digest(*, purpose: str, user_id: int, email: str, created_epoch: int, code: str) -> str:
    msg = f"axo-otp-v1|{purpose}|{int(user_id)}|{email.strip().lower()}|{int(created_epoch)}|{code}".encode("utf-8")
    return hmac.new(_otp_hmac_key(), msg, hashlib.sha256).hexdigest()


def dummy_otp_compare() -> None:
    """So khớp hằng-thời-gian giả để giữ cân bằng thời gian khi email không tồn tại/không đủ điều kiện."""
    dummy = hmac.new(_otp_hmac_key(), b"axo-otp-dummy-v1", hashlib.sha256).hexdigest()
    hmac.compare_digest(dummy, "0" * 64)


def utcnow() -> datetime:
    """UTC không kèm múi giờ — cùng một cách so sánh trên SQLite và PostgreSQL `timestamp without time zone`."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def token_ttl(purpose: str) -> timedelta:
    env_name, default, low, high = _TTL_BOUNDS[purpose]
    raw = os.getenv(env_name, "").strip()
    try:
        minutes = int(raw) if raw else default
    except ValueError:
        minutes = default
    return timedelta(minutes=min(high, max(low, minutes)))


def digest(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def _prune_expired_tokens(session, now: datetime) -> None:
    session.execute(
        delete(AuthToken).where(
            or_(
                AuthToken.expires_at <= now - _RETENTION,
                AuthToken.consumed_at <= now - _RETENTION,
                AuthToken.revoked_at <= now - _RETENTION,
            )
        )
    )


def issue_token(session, *, user: User, purpose: str) -> str:
    """Phát hành token mới (32 byte ngẫu nhiên) và thu hồi các token còn hiệu lực cùng mục đích của tài khoản."""
    if purpose not in _PURPOSES:
        raise ValueError("unknown token purpose")
    now = utcnow()
    revoke_user_tokens(session, user.id, purpose=purpose, now=now)
    _prune_expired_tokens(session, now)
    raw = secrets.token_urlsafe(32)
    session.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=digest(raw),
            email=user.email,
            created_at=now,
            expires_at=now + token_ttl(purpose),
        )
    )
    session.flush()
    return raw


def issue_otp_code(session, *, user: User, purpose: str) -> str:
    """Phát hành mã OTP CSPRNG 6 chữ số (giữ số 0 đầu), băm bằng HMAC-SHA256 khóa máy chủ và thu hồi mã cũ."""
    if purpose not in _OTP_PURPOSES:
        raise ValueError("unknown otp purpose")
    now = utcnow().replace(microsecond=0)
    latest_created = session.execute(
        select(func.max(AuthToken.created_at)).where(
            AuthToken.user_id == user.id,
            AuthToken.purpose == purpose,
        )
    ).scalar_one_or_none()
    if latest_created is not None:
        latest_naive = (latest_created.replace(tzinfo=None) if latest_created.tzinfo else latest_created).replace(
            microsecond=0
        )
        if latest_naive >= now:
            now = latest_naive + timedelta(seconds=1)
    revoke_user_tokens(session, user.id, purpose=purpose, now=now)
    _prune_expired_tokens(session, now)
    code = f"{secrets.randbelow(1_000_000):06d}"
    created_epoch = int((now - _EPOCH).total_seconds())
    session.add(
        AuthToken(
            user_id=user.id,
            purpose=purpose,
            token_hash=otp_digest(
                purpose=purpose,
                user_id=user.id,
                email=user.email,
                created_epoch=created_epoch,
                code=code,
            ),
            email=user.email,
            created_at=now,
            expires_at=now + token_ttl(purpose),
        )
    )
    session.flush()
    return code


def verify_and_consume_otp(session, *, user: User, code: str, purpose: str) -> tuple[AuthToken | None, str]:
    """Xác minh và tiêu thụ nguyên tử mã OTP 6 chữ số với giới hạn thử sai lưu bền trong CSDL."""
    if purpose not in _OTP_PURPOSES:
        return None, "invalid"
    clean = (code or "").strip()
    if len(clean) != 6 or not (clean.isascii() and clean.isdigit()):
        dummy_otp_compare()
        return None, "invalid_format"

    now = utcnow()
    rec = (
        session.execute(
            select(AuthToken)
            .where(
                AuthToken.user_id == user.id,
                AuthToken.purpose == purpose,
                AuthToken.consumed_at.is_(None),
                AuthToken.revoked_at.is_(None),
            )
            .order_by(AuthToken.id.desc())
            .limit(1)
        )
        .scalar_one_or_none()
    )
    fail_purpose = _OTP_FAIL_PURPOSE[purpose]
    limit = max_otp_attempts()
    window_limit = max_otp_window_attempts()
    window_fails = _count_window_otp_fails(session, user_id=user.id, fail_purpose=fail_purpose, now=now)

    if rec is None:
        latest = (
            session.execute(
                select(AuthToken)
                .where(AuthToken.user_id == user.id, AuthToken.purpose == purpose)
                .order_by(AuthToken.id.desc())
                .limit(1)
            )
            .scalar_one_or_none()
        )
        dummy_otp_compare()
        if window_fails >= window_limit:
            return None, "exhausted"
        if latest is not None and latest.consumed_at is None:
            if latest.revoked_at is not None:
                marker = f"{latest.id}:{latest.email}"[:254]
                fails = int(
                    session.execute(
                        select(func.count(AuthToken.id)).where(
                            AuthToken.user_id == user.id,
                            AuthToken.purpose == fail_purpose,
                            AuthToken.email == marker,
                        )
                    ).scalar_one()
                    or 0
                )
                if fails >= limit:
                    return None, "exhausted"
            if latest.expires_at <= now:
                return None, "expired"
        return None, "not_found"

    if rec.expires_at <= now:
        dummy_otp_compare()
        return None, "expired"

    if rec.email != user.email:
        dummy_otp_compare()
        return None, "invalid"

    fail_marker_email = f"{rec.id}:{rec.email}"[:254]
    fail_count = int(
        session.execute(
            select(func.count(AuthToken.id)).where(
                AuthToken.user_id == user.id,
                AuthToken.purpose == fail_purpose,
                AuthToken.email == fail_marker_email,
            )
        ).scalar_one()
        or 0
    )
    if fail_count >= limit or window_fails >= window_limit:
        session.execute(
            update(AuthToken)
            .where(AuthToken.id == rec.id, AuthToken.revoked_at.is_(None))
            .values(revoked_at=now)
            .execution_options(synchronize_session=False)
        )
        session.flush()
        dummy_otp_compare()
        return None, "exhausted"

    created_naive = (rec.created_at.replace(tzinfo=None) if rec.created_at.tzinfo else rec.created_at).replace(
        microsecond=0
    )
    created_epoch = int((created_naive - _EPOCH).total_seconds())
    expected_hash = otp_digest(
        purpose=purpose,
        user_id=user.id,
        email=rec.email,
        created_epoch=created_epoch,
        code=clean,
    )
    if not hmac.compare_digest(rec.token_hash, expected_hash):
        session.add(
            AuthToken(
                user_id=user.id,
                purpose=fail_purpose,
                token_hash=digest(secrets.token_urlsafe(32)),
                email=fail_marker_email,
                created_at=now,
                expires_at=rec.expires_at,
                consumed_at=now,
                revoked_at=now,
            )
        )
        session.flush()
        new_fail_count = int(
            session.execute(
                select(func.count(AuthToken.id)).where(
                    AuthToken.user_id == user.id,
                    AuthToken.purpose == fail_purpose,
                    AuthToken.email == fail_marker_email,
                )
            ).scalar_one()
            or 0
        )
        new_window_fails = _count_window_otp_fails(
            session, user_id=user.id, fail_purpose=fail_purpose, now=now
        )
        if new_fail_count >= limit or new_window_fails >= window_limit:
            session.execute(
                update(AuthToken)
                .where(AuthToken.id == rec.id, AuthToken.revoked_at.is_(None))
                .values(revoked_at=now)
                .execution_options(synchronize_session=False)
            )
            session.flush()
            return None, "exhausted"
        return None, "invalid"

    result = session.execute(
        update(AuthToken)
        .where(
            AuthToken.id == rec.id,
            AuthToken.token_hash == rec.token_hash,
            AuthToken.consumed_at.is_(None),
            AuthToken.revoked_at.is_(None),
            AuthToken.expires_at > now,
        )
        .values(consumed_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        return None, "invalid"
    consumed = session.execute(select(AuthToken).where(AuthToken.id == rec.id)).scalar_one()
    return consumed, "ok"


def peek_token_user_id(session, raw_token: str, *, purposes: tuple[str, ...]) -> int | None:
    """Tra cứu `user_id` từ token đang hiệu lực mà chưa tiêu thụ, dùng để khóa hàng tài khoản trước cập nhật."""
    raw = (raw_token or "").strip()
    if not raw or len(raw) > 256:
        return None
    token_hash = digest(raw)
    uid = session.execute(
        select(AuthToken.user_id)
        .where(
            AuthToken.token_hash == token_hash,
            AuthToken.purpose.in_(purposes),
            AuthToken.consumed_at.is_(None),
            AuthToken.revoked_at.is_(None),
        )
        .limit(1)
    ).scalar_one_or_none()
    return int(uid) if uid is not None else None


def consume_token(session, raw_token: str, *, purpose: str) -> AuthToken | None:
    """Tiêu thụ nguyên tử: trả bản ghi nếu yêu cầu này là yêu cầu DUY NHẤT tiêu thụ được token còn hiệu lực."""
    raw = (raw_token or "").strip()
    if not raw or len(raw) > 256 or purpose not in _PURPOSES:
        return None
    token_hash = digest(raw)
    now = utcnow()
    result = session.execute(
        update(AuthToken)
        .where(
            AuthToken.token_hash == token_hash,
            AuthToken.purpose == purpose,
            AuthToken.consumed_at.is_(None),
            AuthToken.revoked_at.is_(None),
            AuthToken.expires_at > now,
        )
        .values(consumed_at=now)
        .execution_options(synchronize_session=False)
    )
    if result.rowcount != 1:
        return None
    return session.execute(select(AuthToken).where(AuthToken.token_hash == token_hash)).scalar_one()


def revoke_user_tokens(session, user_id: int, *, purpose: str | None = None, now: datetime | None = None) -> int:
    stmt = update(AuthToken).where(
        AuthToken.user_id == user_id,
        AuthToken.consumed_at.is_(None),
        AuthToken.revoked_at.is_(None),
    )
    if purpose is not None:
        stmt = stmt.where(AuthToken.purpose == purpose)
    result = session.execute(stmt.values(revoked_at=now or utcnow()).execution_options(synchronize_session=False))
    return int(result.rowcount or 0)


def revoke_password_reset_artifacts(session, user_id: int, *, now: datetime | None = None) -> int:
    """Thu hồi toàn bộ token liên kết, mã OTP và reset grant đặt lại mật khẩu của tài khoản."""
    ts = now or utcnow()
    stmt = update(AuthToken).where(
        AuthToken.user_id == user_id,
        AuthToken.purpose.in_(
            (PURPOSE_PASSWORD_RESET, PURPOSE_PASSWORD_RESET_OTP, PURPOSE_PASSWORD_RESET_GRANT)
        ),
        AuthToken.consumed_at.is_(None),
        AuthToken.revoked_at.is_(None),
    )
    result = session.execute(stmt.values(revoked_at=ts).execution_options(synchronize_session=False))
    return int(result.rowcount or 0)


def revoke_email_verification_artifacts(session, user_id: int, *, now: datetime | None = None) -> int:
    """Thu hồi toàn bộ token liên kết và mã OTP xác minh email đang chờ của tài khoản."""
    ts = now or utcnow()
    stmt = update(AuthToken).where(
        AuthToken.user_id == user_id,
        AuthToken.purpose.in_((PURPOSE_EMAIL_VERIFICATION, PURPOSE_EMAIL_VERIFICATION_OTP)),
        AuthToken.consumed_at.is_(None),
        AuthToken.revoked_at.is_(None),
    )
    result = session.execute(stmt.values(revoked_at=ts).execution_options(synchronize_session=False))
    return int(result.rowcount or 0)


def delete_user_auth_records(session, user_id: int) -> None:
    """Gỡ token và bằng chứng xác minh trước khi xoá tài khoản (khoá ngoại tới `users`)."""
    session.execute(delete(AuthToken).where(AuthToken.user_id == user_id))
    session.execute(delete(EmailVerification).where(EmailVerification.user_id == user_id))


def is_email_verified(session, user: User) -> bool:
    row = session.execute(
        select(EmailVerification).where(EmailVerification.user_id == user.id)
    ).scalar_one_or_none()
    return bool(row is not None and row.email == user.email)


def mark_email_verified(session, user: User, *, method: str) -> None:
    row = session.execute(
        select(EmailVerification).where(EmailVerification.user_id == user.id)
    ).scalar_one_or_none()
    now = utcnow()
    if row is None:
        session.add(EmailVerification(user_id=user.id, email=user.email, method=method[:32], verified_at=now))
    else:
        row.email = user.email
        row.method = method[:32]
        row.verified_at = now
    session.flush()
