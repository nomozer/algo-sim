# -*- coding: utf-8 -*-
"""Kiểm thử bảo mật OTP 6 chữ số & reset grant (HMAC-SHA256, chống dò tài khoản, brute-force, cô lập mục đích)."""

from __future__ import annotations

import hashlib
import re
import secrets
from datetime import timedelta

import pytest
from sqlalchemy import select

from app.accounts import email_templates, mailer, service, tokens
from app.accounts import router as accounts_router
from app.accounts.policy import Role
from app.persistence.classroom_models import AuthToken, User
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401

NEW_PASSWORD = "Moi-" + secrets.token_urlsafe(12)


class _Outbox:
    def __init__(self) -> None:
        self.messages: list[mailer.OutgoingEmail] = []

    def __call__(self, msg: mailer.OutgoingEmail) -> mailer.SendResult:
        self.messages.append(msg)
        return mailer.SendResult("accepted", provider_id=f"mock-{len(self.messages)}")

    def of(self, category: str) -> list[mailer.OutgoingEmail]:
        return [m for m in self.messages if m.category == category]


def _extract_otp(msg: mailer.OutgoingEmail) -> str:
    m = re.search(r"(?:Mã khôi phục 6 chữ số|Mã xác minh 6 chữ số):\s*([0-9]{6})", msg.text)
    assert m, f"Không tìm thấy mã OTP 6 chữ số trong nội dung thư:\n{msg.text}"
    return m.group(1)


def _age_tokens() -> None:
    with accounts_router.SessionLocal() as db:
        for row in db.execute(select(AuthToken)).scalars():
            row.created_at = row.created_at - timedelta(minutes=5)
        db.commit()


@pytest.fixture(autouse=True)
def _clean_rate_buckets(monkeypatch):
    monkeypatch.setenv("ALGOSIM_OTP_SECRET", "unit-test-otp-hmac-key-" + secrets.token_hex(8))
    accounts_router._AUTH_RATE_BUCKETS.clear()
    yield
    accounts_router._AUTH_RATE_BUCKETS.clear()


@pytest.fixture()
def outbox(monkeypatch):
    box = _Outbox()
    monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "http://app.example.test")
    mailer.set_email_transport(box)
    return box


class TestOtpSecurityAndTemplates:
    def test_otp_leading_zero_keyed_hmac_and_never_stored_plaintext(self, api, outbox, monkeypatch):
        monkeypatch.setattr(tokens.secrets, "randbelow", lambda n: 4219 if n == 1_000_000 else 0)
        c = new_client(api)
        register(c, email="zero@example.test", name="Zero")
        msg = outbox.of("verify_email")[0]
        otp = _extract_otp(msg)
        assert otp == "004219"

        with accounts_router.SessionLocal() as db:
            row = db.execute(
                select(AuthToken).where(AuthToken.purpose == tokens.PURPOSE_EMAIL_VERIFICATION_OTP)
            ).scalar_one()
            assert otp not in row.token_hash
            assert row.token_hash != hashlib.sha256(otp.encode("utf-8")).hexdigest()
            assert otp not in msg.to

        assert c.post("/api/auth/verify-email", json={"code": "004219", "email": "zero@example.test"}).json() == {
            "ok": True,
            "verified": True,
        }
        assert c.get("/api/auth/me").json()["user"]["emailVerified"] is True

    def test_email_templates_render_otp_and_link_and_activation_stays_link_only(self):
        reset = email_templates.password_reset_email(
            to="u@example.test",
            link="http://app.example.test/reset?reset_token=r1",
            ttl_minutes=15,
            otp_code="007312",
        )
        assert "007312" in reset.html and "007312" in reset.text
        assert "http://app.example.test/reset?reset_token=r1" in reset.text
        assert "Không chia sẻ mã" in reset.html

        verify = email_templates.verification_email(
            to="u@example.test",
            display_name="Minh",
            link="http://app.example.test/verify-email?token=v1",
            ttl_minutes=1440,
            otp_code="091234",
            otp_ttl_minutes=15,
        )
        assert "091234" in verify.html and "091234" in verify.text
        assert "http://app.example.test/verify-email?token=v1" in verify.text

        act = email_templates.account_activation_email(
            to="u@example.test",
            display_name="Lan",
            link="http://app.example.test/activate?token=a1",
            ttl_hours=72,
        )
        assert "Mã " not in act.html and "10^6" not in act.html

    def test_purpose_and_cross_account_isolation(self, api, outbox):
        ca = new_client(api)
        register(ca, email="alice@example.test", name="Alice")
        cb = new_client(api)
        register(cb, email="bob@example.test", name="Bob")

        verify_otp_alice = _extract_otp(outbox.of("verify_email")[0])
        assert new_client(api).post(
            "/api/auth/verify-recovery-code", json={"email": "alice@example.test", "code": verify_otp_alice}
        ).status_code == 400

        anon = new_client(api)
        assert anon.post("/api/auth/forgot-password", json={"email": "alice@example.test"}).status_code == 200
        reset_otp_alice = _extract_otp(outbox.of("password_reset")[0])

        # Recovery OTP không dùng được cho verify-email
        assert ca.post("/api/auth/verify-email", json={"code": reset_otp_alice, "email": "alice@example.test"}).status_code == 400
        # Recovery OTP của Alice không dùng được cho email của Bob
        assert anon.post(
            "/api/auth/verify-recovery-code", json={"email": "bob@example.test", "code": reset_otp_alice}
        ).status_code == 400
        # Recovery OTP không gọi thẳng được reset-password
        assert anon.post(
            "/api/auth/reset-password", json={"token": reset_otp_alice, "newPassword": NEW_PASSWORD}
        ).status_code == 400

        # Đổi OTP thành resetToken grant
        vr = anon.post("/api/auth/verify-recovery-code", json={"email": "alice@example.test", "code": reset_otp_alice})
        assert vr.status_code == 200
        grant = vr.json()["resetToken"]
        assert anon.get("/api/auth/me").json()["user"] is None  # grant không tạo phiên đăng nhập
        assert ca.post("/api/auth/verify-email", json={"token": grant}).status_code == 400
        assert anon.post("/api/auth/activate", json={"token": grant, "newPassword": NEW_PASSWORD}).status_code == 400
        # Grant của Alice bị từ chối nếu ghép với email của Bob
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant, "email": "bob@example.test", "newPassword": NEW_PASSWORD},
        ).status_code == 400
        # Mật khẩu yếu không đốt grant hợp lệ
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant, "email": "alice@example.test", "newPassword": "123"},
        ).status_code == 400
        # Mật khẩu hợp lệ thành công và đánh dấu chỉ dùng 1 lần
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant, "email": "alice@example.test", "newPassword": NEW_PASSWORD},
        ).status_code == 200
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant, "email": "alice@example.test", "newPassword": NEW_PASSWORD + "x"},
        ).status_code == 400

    def test_attempt_budget_persists_in_db_and_revokes_challenge(self, api, outbox):
        c = new_client(api)
        register(c, email="brute@example.test", name="Brute")
        verify_otp = _extract_otp(outbox.of("verify_email")[0])

        # 5 lần sai OTP xác minh email -> các marker thất bại phải được commit, lần 6 với mã thật bị chặn
        wrong_verify = "999999" if verify_otp != "999999" else "888888"
        for i in range(5):
            r = c.post("/api/auth/verify-email", json={"code": wrong_verify, "email": "brute@example.test"})
            assert r.status_code == 400, i
        assert c.post("/api/auth/verify-email", json={"code": verify_otp, "email": "brute@example.test"}).status_code == 400

        # Tương tự với Quên mật khẩu OTP
        anon = new_client(api)
        anon.post("/api/auth/forgot-password", json={"email": "brute@example.test"})
        reset_otp = _extract_otp(outbox.of("password_reset")[0])
        wrong_reset = "999999" if reset_otp != "999999" else "888888"
        for i in range(5):
            r = anon.post("/api/auth/verify-recovery-code", json={"email": "brute@example.test", "code": wrong_reset})
            assert r.status_code == 400, i
        blocked = anon.post("/api/auth/verify-recovery-code", json={"email": "brute@example.test", "code": reset_otp})
        assert blocked.status_code == 400

    def test_resend_revokes_previous_otp_and_grant_and_expiry_rejected(self, api, outbox):
        c = new_client(api)
        register(c, email="resendotp@example.test", name="Resend")
        anon = new_client(api)
        anon.post("/api/auth/forgot-password", json={"email": "resendotp@example.test"})
        otp1 = _extract_otp(outbox.of("password_reset")[0])
        vr1 = anon.post("/api/auth/verify-recovery-code", json={"email": "resendotp@example.test", "code": otp1})
        assert vr1.status_code == 200
        grant1 = vr1.json()["resetToken"]

        _age_tokens()
        anon.post("/api/auth/forgot-password", json={"email": "resendotp@example.test"})
        otp2 = _extract_otp(outbox.of("password_reset")[1])

        # Grant cũ bị vô hiệu hóa khi gửi lại
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant1, "email": "resendotp@example.test", "newPassword": NEW_PASSWORD},
        ).status_code == 400
        # Làm OTP 2 hết hạn
        with accounts_router.SessionLocal() as db:
            for row in db.execute(
                select(AuthToken).where(AuthToken.purpose == tokens.PURPOSE_PASSWORD_RESET_OTP)
            ).scalars():
                row.expires_at = tokens.utcnow() - timedelta(seconds=5)
            db.commit()
        exp = anon.post("/api/auth/verify-recovery-code", json={"email": "resendotp@example.test", "code": otp2})
        assert exp.status_code == 400 and "hết hạn" in exp.json()["detail"].lower()

    def test_anti_enumeration_parity_for_unknown_admin_and_suspended(self, api, outbox):
        with accounts_router.SessionLocal() as db:
            admin_user, _, _ = service.upsert_or_rotate_admin_credentials(
                db, password=TEST_PASSWORD, email="quantri@example.test", display_name="Admin", create_if_missing=True
            )
            suspended = service.create_user(
                db, email="suspended@example.test", display_name="Susp", password=TEST_PASSWORD, role=Role.STUDENT
            )
            db.commit()
            susp_id = suspended.id
            assert admin_user.id > 0

        adm_client = new_client(api)
        assert login(adm_client, email="quantri@example.test", password=TEST_PASSWORD).status_code == 200
        assert adm_client.patch(f"/api/admin/users/{susp_id}", json={"isSuspended": True}).status_code == 200

        register(new_client(api), email="active@example.test", name="Active")
        anon = new_client(api)
        fp_bodies = [
            anon.post("/api/auth/forgot-password", json={"email": e}).json()
            for e in ("unknown@example.test", "quantri@example.test", "suspended@example.test", "active@example.test")
        ]
        assert fp_bodies[0] == fp_bodies[1] == fp_bodies[2] == fp_bodies[3]

        otp_active = _extract_otp(outbox.of("password_reset")[0])
        wrong_otp = "000001" if otp_active != "000001" else "000002"
        vc_replies = [
            anon.post("/api/auth/verify-recovery-code", json={"email": e, "code": wrong_otp})
            for e in ("unknown@example.test", "quantri@example.test", "suspended@example.test", "active@example.test")
        ]
        assert all(r.status_code == 400 for r in vc_replies)
        assert len({r.json()["detail"] for r in vc_replies}) == 1

    def test_resend_cannot_bypass_cross_challenge_otp_attempt_budget(self, api, outbox):
        # 1) Cố tình thử sai nhiều lần qua nhiều lần gửi lại (>10 lần/15 phút) => vẫn bị khóa ngay cả khi gửi lại OTP mới
        register(new_client(api), email="windowcap@example.test", name="Window Cap")
        anon = new_client(api)
        anon.post("/api/auth/forgot-password", json={"email": "windowcap@example.test"})
        otp1 = _extract_otp(outbox.of("password_reset")[-1])
        w1 = "111111" if otp1 != "111111" else "444444"
        for _ in range(4):
            assert anon.post(
                "/api/auth/verify-recovery-code", json={"email": "windowcap@example.test", "code": w1}
            ).status_code == 400

        def _age_cooldown():
            with accounts_router.SessionLocal() as db:
                for row in db.execute(select(AuthToken)).scalars():
                    row.created_at = row.created_at - timedelta(seconds=65)
                db.commit()

        _age_cooldown()
        anon.post("/api/auth/forgot-password", json={"email": "windowcap@example.test"})
        otp2 = _extract_otp(outbox.of("password_reset")[-1])
        w2 = "222222" if otp2 != "222222" else "555555"
        for _ in range(4):
            assert anon.post(
                "/api/auth/verify-recovery-code", json={"email": "windowcap@example.test", "code": w2}
            ).status_code == 400

        _age_cooldown()
        anon.post("/api/auth/forgot-password", json={"email": "windowcap@example.test"})
        otp3 = _extract_otp(outbox.of("password_reset")[-1])
        w3 = "333333" if otp3 != "333333" else "666666"
        for _ in range(2):
            r = anon.post(
                "/api/auth/verify-recovery-code", json={"email": "windowcap@example.test", "code": w3}
            )
            assert r.status_code == 400

        _age_cooldown()
        anon.post("/api/auth/forgot-password", json={"email": "windowcap@example.test"})
        otp4 = _extract_otp(outbox.of("password_reset")[-1])
        blocked = anon.post("/api/auth/verify-recovery-code", json={"email": "windowcap@example.test", "code": otp4})
        assert blocked.status_code == 400
        assert blocked.json()["detail"] == accounts_router._INVALID_RECOVERY_OTP
        # Chống dò tài khoản ngay cả khi đã vượt quá số lần thử sai (exhausted vs unknown)
        unknown_blocked = anon.post(
            "/api/auth/verify-recovery-code", json={"email": "nonexistent-windowcap@example.test", "code": otp4}
        )
        assert unknown_blocked.status_code == 400
        assert unknown_blocked.json()["detail"] == blocked.json()["detail"]

        # 2) Người dùng hợp lệ nhập sai 5 lần trên OTP #1 (< 10 lần/cửa sổ) rồi gửi lại OTP #2 vẫn xác minh bình thường
        register(new_client(api), email="legitresend@example.test", name="Legit")
        anon2 = new_client(api)
        anon2.post("/api/auth/forgot-password", json={"email": "legitresend@example.test"})
        otp_a = _extract_otp(outbox.of("password_reset")[-1])
        wrong_a = "999999" if otp_a != "999999" else "888888"
        for _ in range(5):
            assert anon2.post(
                "/api/auth/verify-recovery-code", json={"email": "legitresend@example.test", "code": wrong_a}
            ).status_code == 400
        _age_cooldown()
        anon2.post("/api/auth/forgot-password", json={"email": "legitresend@example.test"})
        otp_b = _extract_otp(outbox.of("password_reset")[-1])
        ok = anon2.post("/api/auth/verify-recovery-code", json={"email": "legitresend@example.test", "code": otp_b})
        assert ok.status_code == 200 and ok.json()["verified"] is True

    def test_verifying_recovery_otp_immediately_revokes_sibling_fallback_reset_link(self, api, outbox):
        register(new_client(api), email="singleauth@example.test", name="Single Authority")
        anon = new_client(api)
        assert anon.post("/api/auth/forgot-password", json={"email": "singleauth@example.test"}).status_code == 200
        msg = outbox.of("password_reset")[-1]
        otp = _extract_otp(msg)
        m = re.search(r"/reset\?reset_token=([^\s]+)", msg.text)
        assert m, f"Không tìm thấy fallback reset_token trong email:\n{msg.text}"
        fallback_token = m.group(1)

        vr = anon.post("/api/auth/verify-recovery-code", json={"email": "singleauth@example.test", "code": otp})
        assert vr.status_code == 200
        grant = vr.json()["resetToken"]

        # Link dự phòng cùng email phải bị thu hồi ngay sau khi OTP được xác minh thành grant
        stale_link = anon.post(
            "/api/auth/reset-password",
            json={"token": fallback_token, "email": "singleauth@example.test", "newPassword": NEW_PASSWORD},
        )
        assert stale_link.status_code == 400

        # Chỉ duy nhất grant vừa cấp mới đổi được mật khẩu
        ok_reset = anon.post(
            "/api/auth/reset-password",
            json={"token": grant, "email": "singleauth@example.test", "newPassword": NEW_PASSWORD},
        )
        assert ok_reset.status_code == 200
        assert ok_reset.json()["updated"] is True

    def test_bidirectional_fallback_invalidation_for_reset_and_verify_email(self, api, outbox):
        # A) Password Reset Link dùng xong => OTP và grant cùng phiên phải vô hiệu tức thì
        register(new_client(api), email="bidirreset@example.test", name="Bidir Reset")
        anon = new_client(api)
        assert anon.post("/api/auth/forgot-password", json={"email": "bidirreset@example.test"}).status_code == 200
        msg = outbox.of("password_reset")[-1]
        otp = _extract_otp(msg)
        m = re.search(r"/reset\?reset_token=([^\s]+)", msg.text)
        assert m, msg.text
        fallback_token = m.group(1)

        ok_link = anon.post(
            "/api/auth/reset-password",
            json={"token": fallback_token, "email": "bidirreset@example.test", "newPassword": NEW_PASSWORD},
        )
        assert ok_link.status_code == 200 and ok_link.json()["updated"] is True
        # OTP cũ không đổi được thành grant nữa, và link cũ không dùng lại được
        assert anon.post(
            "/api/auth/verify-recovery-code", json={"email": "bidirreset@example.test", "code": otp}
        ).status_code == 400
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": fallback_token, "email": "bidirreset@example.test", "newPassword": NEW_PASSWORD + "2"},
        ).status_code == 400

        # B1) Verify Email via Link => OTP token cùng phiên bị thu hồi trong DB & từ chối ở phiên ẩn danh
        c1 = new_client(api)
        register(c1, email="bidirve1@example.test", name="VE1")
        vmsg1 = outbox.of("verify_email")[-1]
        votp1 = _extract_otp(vmsg1)
        vm1 = re.search(r"/verify-email\?token=([^\s]+)", vmsg1.text)
        assert vm1
        assert c1.post("/api/auth/verify-email", json={"token": vm1.group(1)}).status_code == 200
        with accounts_router.SessionLocal() as db:
            u1 = db.execute(select(User).where(User.email == "bidirve1@example.test")).scalar_one()
            row = db.execute(
                select(AuthToken).where(
                    AuthToken.user_id == u1.id,
                    AuthToken.purpose == tokens.PURPOSE_EMAIL_VERIFICATION_OTP,
                )
            ).scalar_one()
            assert row.revoked_at is not None
        assert anon.post(
            "/api/auth/verify-email", json={"code": votp1, "email": "bidirve1@example.test"}
        ).status_code == 400

        # B2) Verify Email via OTP => Link verification cùng phiên bị thu hồi trong DB & trả 400
        c2 = new_client(api)
        register(c2, email="bidirve2@example.test", name="VE2")
        vmsg2 = outbox.of("verify_email")[-1]
        votp2 = _extract_otp(vmsg2)
        vm2 = re.search(r"/verify-email\?token=([^\s]+)", vmsg2.text)
        assert vm2
        assert c2.post(
            "/api/auth/verify-email", json={"code": votp2, "email": "bidirve2@example.test"}
        ).status_code == 200
        assert anon.post("/api/auth/verify-email", json={"token": vm2.group(1)}).status_code == 400

    def test_existing_reset_grant_revoked_by_new_otp_verification_and_completed_reset(self, api, outbox):
        authed = new_client(api)
        register(authed, email="grantlife@example.test", name="Grant Life")
        assert authed.get("/api/auth/me").json()["user"] is not None

        anon = new_client(api)
        anon.post("/api/auth/forgot-password", json={"email": "grantlife@example.test"})
        otp1 = _extract_otp(outbox.of("password_reset")[-1])
        vr1 = anon.post("/api/auth/verify-recovery-code", json={"email": "grantlife@example.test", "code": otp1})
        assert vr1.status_code == 200
        grant1 = vr1.json()["resetToken"]

        # Tạo thủ công OTP2 trong khi grant1 còn hiệu lực -> xác minh OTP2 phải thu hồi grant1 và cấp grant2 duy nhất
        with accounts_router.SessionLocal() as db:
            u = db.execute(select(User).where(User.email == "grantlife@example.test")).scalar_one()
            otp2 = tokens.issue_otp_code(db, user=u, purpose=tokens.PURPOSE_PASSWORD_RESET_OTP)
            db.commit()

        vr2 = anon.post("/api/auth/verify-recovery-code", json={"email": "grantlife@example.test", "code": otp2})
        assert vr2.status_code == 200
        grant2 = vr2.json()["resetToken"]
        assert grant2 != grant1

        # Grant1 không còn hiệu lực
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant1, "email": "grantlife@example.test", "newPassword": NEW_PASSWORD},
        ).status_code == 400

        # Hoàn tất với grant2 -> phiên cũ bị thu hồi, grant2 không thể dùng lại
        ok = anon.post(
            "/api/auth/reset-password",
            json={"token": grant2, "email": "grantlife@example.test", "newPassword": NEW_PASSWORD},
        )
        assert ok.status_code == 200 and ok.json()["updated"] is True
        assert authed.get("/api/auth/me").json()["user"] is None
        assert anon.post(
            "/api/auth/reset-password",
            json={"token": grant2, "email": "grantlife@example.test", "newPassword": NEW_PASSWORD + "z"},
        ).status_code == 400

    def test_unauthenticated_otp_expired_and_exhausted_anti_enumeration_parity(self, api, outbox):
        c = new_client(api)
        register(c, email="otp.enum@example.test", name="Enum Guard")
        vmsg = outbox.of("verify_email")[-1]
        v_otp = _extract_otp(vmsg)

        # Force verify-email OTP expired
        with accounts_router.SessionLocal() as db:
            for row in db.execute(
                select(AuthToken).where(AuthToken.purpose == tokens.PURPOSE_EMAIL_VERIFICATION_OTP)
            ).scalars():
                row.expires_at = tokens.utcnow() - timedelta(seconds=5)
            db.commit()

        anon = new_client(api)
        unk_verify = anon.post("/api/auth/verify-email", json={"email": "nobody@example.test", "code": v_otp})
        exp_verify = anon.post("/api/auth/verify-email", json={"email": "otp.enum@example.test", "code": v_otp})
        assert unk_verify.status_code == 400 and exp_verify.status_code == 400
        assert exp_verify.json()["detail"] == unk_verify.json()["detail"]

        # Exhaust attempts on recovery OTP -> verify expired parity on verify-recovery-code too
        anon.post("/api/auth/forgot-password", json={"email": "otp.enum@example.test"})
        r_otp = _extract_otp(outbox.of("password_reset")[-1])
        with accounts_router.SessionLocal() as db:
            for row in db.execute(
                select(AuthToken).where(AuthToken.purpose == tokens.PURPOSE_PASSWORD_RESET_OTP)
            ).scalars():
                row.expires_at = tokens.utcnow() - timedelta(seconds=5)
            db.commit()
        unk_rec = anon.post("/api/auth/verify-recovery-code", json={"email": "nobody@example.test", "code": r_otp})
        exp_rec = anon.post("/api/auth/verify-recovery-code", json={"email": "otp.enum@example.test", "code": r_otp})
        assert unk_rec.status_code == 400 and exp_rec.status_code == 400
        assert exp_rec.json()["detail"] == unk_rec.json()["detail"]
