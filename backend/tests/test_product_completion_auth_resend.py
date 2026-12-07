# -*- coding: utf-8 -*-
"""Tests for Workstream B hardening: Resend configuration, volume quota refund, token rollback & account lifecycle."""

from __future__ import annotations

from datetime import timedelta

import httpx
import pytest
from sqlalchemy import select

from app.accounts import email_templates, mailer, router as accounts_router, service, tokens
from app.accounts.policy import Role
from app.persistence.classroom_models import AuthToken
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401
import scripts.email_smoke_test as smoke_test


def _make_admin(email: str = "quantri-pfc@example.test") -> int:
    with accounts_router.SessionLocal() as db:
        u, _, _ = service.upsert_or_rotate_admin_credentials(
            db, password=TEST_PASSWORD, email=email, display_name="Admin PFC", create_if_missing=True
        )
        db.commit()
        return int(u.id)


def test_mailer_env_strips_matching_quotes_and_surfaces_warnings(monkeypatch):
    mailer.set_email_transport(None)
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("EMAIL_ENABLED", '"true"')
    monkeypatch.setenv("RESEND_API_KEY", "'re_dummy_quoted_value'")
    monkeypatch.setenv("EMAIL_FROM", '"Axo <noreply@mail.example.test>"')
    monkeypatch.delenv("ALGOSIM_PUBLIC_APP_URL", raising=False)
    monkeypatch.delenv("ALGOSIM_OTP_SECRET", raising=False)
    monkeypatch.delenv("APP_SESSION_SECRET", raising=False)

    assert mailer._env("RESEND_API_KEY") == "re_dummy_quoted_value"
    assert mailer._env("EMAIL_FROM") == "Axo <noreply@mail.example.test>"
    state = mailer.readiness()
    assert state["available"] is True
    assert state["publicAppUrlConfigured"] is False
    assert state["otpSecretConfigured"] is False
    assert "PUBLIC_APP_URL_DEFAULT_LOCALHOST" in state["warnings"]
    assert "OTP_SECRET_EPHEMERAL_FALLBACK" in state["warnings"]


def test_mailer_definite_rejection_refunds_volume_quota_while_uncertain_retains_slot(monkeypatch):
    mailer.reset_volume_limits()
    monkeypatch.setenv("EMAIL_MAX_PER_RECIPIENT_PER_HOUR", "2")
    monkeypatch.setenv("EMAIL_MAX_PER_HOUR", "5")
    monkeypatch.setenv("EMAIL_MAX_PER_DAY", "10")
    mode = "definite_422"

    def _transport(msg: mailer.OutgoingEmail) -> mailer.SendResult:
        if mode == "definite_422":
            return mailer.SendResult("failed", reason="PROVIDER_HTTP_422")
        if mode == "rate_429":
            return mailer.SendResult("failed", reason="PROVIDER_RATE_LIMITED")
        if mode == "timeout":
            return mailer.SendResult("failed", reason="PROVIDER_TIMEOUT")
        return mailer.SendResult("accepted", provider_id="ok-1")

    mailer.set_email_transport(_transport)
    try:
        msg = email_templates.password_reset_email(
            to="quota@example.test",
            link="http://app.example.test/reset?reset_token=abc",
            ttl_minutes=15,
            otp_code="123456",
            otp_ttl_minutes=15,
        )
        # Definite non-delivery (422 / 429) must refund quota slot so subsequent valid sends still work.
        assert mailer.send_email(msg).status == "failed"
        mode = "rate_429"
        assert mailer.send_email(msg).status == "failed"

        # Uncertain delivery (PROVIDER_TIMEOUT) must consume 1 slot and not refund blindly.
        mode = "timeout"
        assert mailer.send_email(msg).status == "failed"

        mode = "ok"
        assert mailer.send_email(msg).status == "accepted"
        assert mailer.send_email(msg).status == "throttled"
    finally:
        mailer.set_email_transport(None)
        mailer.reset_volume_limits()


def test_mailer_daily_cap_and_concurrent_volume_safety(monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    mailer.reset_volume_limits()
    monkeypatch.setenv("EMAIL_MAX_PER_RECIPIENT_PER_HOUR", "50")
    monkeypatch.setenv("EMAIL_MAX_PER_HOUR", "100")
    monkeypatch.setenv("EMAIL_MAX_PER_DAY", "3")
    accepted_count = 0
    import threading
    lock = threading.Lock()

    def _transport(msg: mailer.OutgoingEmail) -> mailer.SendResult:
        nonlocal accepted_count
        with lock:
            accepted_count += 1
        return mailer.SendResult("accepted", provider_id="ok-daily")

    mailer.set_email_transport(_transport)
    try:
        def _send_idx(i: int) -> str:
            m = email_templates.password_reset_email(
                to=f"u{i}@example.test",
                link=f"http://app.example.test/reset?reset_token={i}",
                ttl_minutes=15,
                otp_code="123456",
                otp_ttl_minutes=15,
            )
            return mailer.send_email(m).status

        with ThreadPoolExecutor(max_workers=6) as ex:
            statuses = list(ex.map(_send_idx, range(10)))
        assert statuses.count("accepted") == 3
        assert statuses.count("throttled") == 7
        assert accepted_count == 3
    finally:
        mailer.set_email_transport(None)
        mailer.reset_volume_limits()


def test_email_smoke_status_handles_non_json_200(monkeypatch):
    monkeypatch.setenv("RESEND_API_KEY", "re_dummy")

    class _BadResp:
        status_code = 200

        def json(self):
            raise ValueError("not json")

    monkeypatch.setattr(httpx, "get", lambda *a, **kw: _BadResp())
    out = smoke_test._status("msg_123")
    assert out == {"status": "failed", "reason": "PROVIDER_INVALID_JSON"}


def test_register_rejects_overlong_email_and_password_cleanly(api):
    c = new_client(api)
    long_email = ("a" * 245) + "@example.test"
    r1 = c.post(
        "/api/auth/register",
        json={"email": long_email, "displayName": "Long Email", "password": TEST_PASSWORD},
    )
    assert r1.status_code == 400

    r2 = c.post(
        "/api/auth/register",
        json={"email": "oklen@example.test", "displayName": "Long PW", "password": "P" * 200},
    )
    assert r2.status_code == 400


def test_activation_invite_failure_does_not_lock_admin_in_cooldown(api, monkeypatch):
    _make_admin()
    monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "http://app.example.test")
    adm = new_client(api)
    assert login(adm, email="quantri-pfc@example.test", password=TEST_PASSWORD).status_code == 200

    created = adm.post(
        "/api/admin/users",
        json={"email": "pending-retry@example.test", "displayName": "Retry User", "role": "student"},
    )
    assert created.status_code == 200
    uid = created.json()["user"]["id"]

    sent: list[mailer.OutgoingEmail] = []
    mode = "definite_422"

    def _flaky(msg: mailer.OutgoingEmail) -> mailer.SendResult:
        if mode == "definite_422":
            return mailer.SendResult("failed", reason="PROVIDER_HTTP_422")
        if mode == "timeout":
            return mailer.SendResult("failed", reason="PROVIDER_TIMEOUT")
        sent.append(msg)
        return mailer.SendResult("accepted", provider_id="ok-act-1")

    mailer.set_email_transport(_flaky)
    try:
        r_fail = adm.post(f"/api/admin/users/{uid}/send-activation")
        assert r_fail.status_code == 502

        mode = "ok"
        r_retry = adm.post(f"/api/admin/users/{uid}/send-activation")
        assert r_retry.status_code == 200
        assert r_retry.json()["status"] == "accepted"
        assert len(sent) == 1

        # Uncertain timeout on a second user must NOT revoke the newly issued token
        created2 = adm.post(
            "/api/admin/users",
            json={"email": "pending-timeout@example.test", "displayName": "Timeout User", "role": "student"},
        )
        uid2 = created2.json()["user"]["id"]
        mode = "timeout"
        r_timeout = adm.post(f"/api/admin/users/{uid2}/send-activation")
        assert r_timeout.status_code == 502
        from app.persistence.classroom_models import AuthToken
        from sqlalchemy import select
        with accounts_router.SessionLocal() as db:
            tok = db.execute(
                select(AuthToken).where(AuthToken.user_id == uid2, AuthToken.revoked_at.is_(None))
            ).scalar_one_or_none()
            assert tok is not None
    finally:
        mailer.set_email_transport(None)


def test_login_requeues_verification_when_15m_otp_expired_despite_valid_24h_link(api, monkeypatch):
    monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "http://app.example.test")
    sent: list[mailer.OutgoingEmail] = []

    def _box(msg: mailer.OutgoingEmail) -> mailer.SendResult:
        sent.append(msg)
        return mailer.SendResult("accepted", provider_id=f"m-{len(sent)}")

    mailer.set_email_transport(_box)
    try:
        c = new_client(api)
        r_reg = register(c, email="otpexp-login@example.test", name="OtpExp")
        assert r_reg.status_code == 200
        assert len(sent) == 1

        with accounts_router.SessionLocal() as db:
            for row in db.execute(select(AuthToken)).scalars():
                row.created_at = row.created_at - timedelta(minutes=20)
                if row.purpose == tokens.PURPOSE_EMAIL_VERIFICATION_OTP:
                    row.expires_at = tokens.utcnow() - timedelta(minutes=5)
            db.commit()

        c2 = new_client(api)
        r_login = login(c2, email="otpexp-login@example.test", password=TEST_PASSWORD)
        assert r_login.status_code == 200
        assert r_login.json()["verification"]["status"] == "queued"
        assert len(sent) == 2
    finally:
        mailer.set_email_transport(None)
