# -*- coding: utf-8 -*-
"""Phase C P1 (§6) — Comprehensive 9-Case Account Lifecycle Regression Matrix.

Explicitly separates two distinct domain concepts:
  A. Imported account awaiting first-time email activation (`pending_activation`), tracked by
     `activation_invite_status` in ("not_sent", "accepted", "failed").
  B. Already-active account forced to change password (`mustChangePassword=True` without
     pending activation invite).

Covers all 9 required scenarios across single PATCH `/api/admin/users/{id}`,
bulk POST `/api/admin/users/bulk`, DB state, session revocation, and auth login gates.
"""
from __future__ import annotations

import re
import secrets
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import select

from app.accounts import mailer, router as accounts_router, service
from app.persistence.classroom_models import AuthSession, User, UserAccountMeta
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401

STRONG_PW = "PhaseC-" + secrets.token_urlsafe(10)
ALT_PW = "PhaseCAlt-" + secrets.token_urlsafe(10)


class Outbox:
    def __init__(self, mode: str = "accepted") -> None:
        self.messages: list[mailer.OutgoingEmail] = []
        self.mode = mode

    def __call__(self, msg: mailer.OutgoingEmail) -> mailer.SendResult:
        self.messages.append(msg)
        if self.mode == "failed":
            return mailer.SendResult("failed", reason="PROVIDER_HTTP_422")
        return mailer.SendResult("accepted", provider_id=f"msg-{len(self.messages)}")

    def of(self, category: str) -> list[mailer.OutgoingEmail]:
        return [m for m in self.messages if m.category == category]


def _token_from_msg(msg: mailer.OutgoingEmail, param: str = "token") -> str:
    urls = re.findall(r"https?://\S+", msg.text)
    assert urls
    return parse_qs(urlsplit(urls[0]).query)[param][0]


def _make_admin(email: str = "admin-lifecycle@example.test") -> int:
    with accounts_router.SessionLocal() as db:
        u, _, _ = service.upsert_or_rotate_admin_credentials(
            db, password=TEST_PASSWORD, email=email, display_name="Quản trị viên", create_if_missing=True
        )
        db.commit()
        return u.id


def _db_state(user_id: int) -> tuple[User, UserAccountMeta | None, int]:
    with accounts_router.SessionLocal() as db:
        u = db.get(User, user_id)
        assert u is not None
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == user_id)).scalar_one_or_none()
        sess_cnt = len(db.execute(select(AuthSession).where(AuthSession.user_id == user_id)).scalars().all())
        db.expunge(u)
        if meta is not None:
            db.expunge(meta)
        return u, meta, sess_cnt


@pytest.fixture(autouse=True)
def _reset_buckets():
    accounts_router._AUTH_RATE_BUCKETS.clear()
    yield
    accounts_router._AUTH_RATE_BUCKETS.clear()


@pytest.fixture()
def outbox(monkeypatch):
    box = Outbox()
    monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "http://app.example.test")
    mailer.set_email_transport(box)
    return box


class TestAccountLifecycleMatrix:
    """All 9 required lock/unlock lifecycle matrix cases (single + bulk)."""

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case1_active_account_lock_unlock(self, api, via_bulk):
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        with new_client(api) as uc:
            reg = register(uc, email="c1.active@example.test", name="Case 1", role="student")
            assert reg.status_code == 200
            uid = reg.json()["user"]["id"]
            assert _db_state(uid)[2] >= 1

            # Lock revokes session & blocks login
            if via_bulk:
                assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
            else:
                assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
            _, meta_locked, sess_locked = _db_state(uid)
            assert meta_locked is not None and meta_locked.status == "suspended"
            assert sess_locked == 0
            assert login(uc, email="c1.active@example.test").status_code == 403

            # Unlock restores active & allows login
            if via_bulk:
                assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
            else:
                assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200
            u_after, meta_after, _ = _db_state(uid)
            assert meta_after is not None and meta_after.status == "active"
            assert u_after.must_change_password is False
            assert login(uc, email="c1.active@example.test").status_code == 200

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case2_active_account_with_must_change_password_lock_unlock(self, api, via_bulk):
        """CRITICAL P1 BUG CHECK: Active account forced to change password MUST NOT become pending_activation!"""
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        with new_client(api) as uc:
            reg = register(uc, email="c2.active.mcp@example.test", name="Case 2", role="student")
            assert reg.status_code == 200
            uid = reg.json()["user"]["id"]

            # Admin forces mustChangePassword on active user
            r_mcp = api.patch(f"/api/admin/users/{uid}", json={"mustChangePassword": True})
            assert r_mcp.status_code == 200
            assert r_mcp.json()["user"]["status"] == "active"
            assert r_mcp.json()["user"]["mustChangePassword"] is True

            # Lock -> Unlock
            if via_bulk:
                assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
                assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
            else:
                assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
                r_un = api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False})
                assert r_un.status_code == 200
                assert r_un.json()["user"]["status"] == "active"
                assert r_un.json()["user"]["mustChangePassword"] is True

            u_after, meta_after, _ = _db_state(uid)
            assert meta_after is not None
            assert meta_after.status == "active", f"Active+mustChangePassword misclassified as {meta_after.status}!"
            assert u_after.must_change_password is True, "mustChangePassword requirement was lost!"

            # User MUST still be able to log in (with mustChangePassword=True), NOT blocked as pending_activation
            log_res = login(uc, email="c2.active.mcp@example.test")
            assert log_res.status_code == 200
            assert log_res.json()["user"]["status"] == "active"
            assert log_res.json()["user"]["mustChangePassword"] is True

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case3_imported_pending_activation_not_sent_lock_unlock(self, api, via_bulk):
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Case 3 Imported", "email": "c3.imported@example.test"},
        ).json()["user"]
        uid = pa["id"]
        assert pa["status"] == "pending_activation"
        assert pa["activationInviteStatus"] == "not_sent"

        # Simulate legacy row where activation_invite_status was NULL before lock
        with accounts_router.SessionLocal() as db:
            meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid)).scalar_one()
            meta.activation_invite_status = None
            db.commit()

        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
            assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
            r_un = api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False})
            assert r_un.status_code == 200
            assert r_un.json()["user"]["status"] == "pending_activation"

        u_after, meta_after, _ = _db_state(uid)
        assert meta_after is not None and meta_after.status == "pending_activation"
        assert u_after.must_change_password is True
        assert meta_after.activation_invite_status == "not_sent"

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case4_imported_pending_activation_invited_lock_unlock(self, api, outbox, via_bulk):
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Case 4 Invited", "email": "c4.invited@example.test"},
        ).json()["user"]
        uid = pa["id"]
        assert api.post(f"/api/admin/users/{uid}/send-activation").status_code == 200
        tok = _token_from_msg(outbox.of("account_activation")[0])

        # Lock -> cannot activate while locked (status == suspended != pending_activation)
        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
        # Attempting activation while locked MUST fail (cannot bypass lock via old token)
        assert api.post("/api/auth/activate", json={"token": tok, "newPassword": STRONG_PW}).status_code == 400

        # Unlock restores pending_activation with invite status preserved
        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200
        u_after, meta_after, _ = _db_state(uid)
        assert meta_after is not None and meta_after.status == "pending_activation"
        assert meta_after.activation_invite_status == "accepted"
        assert u_after.must_change_password is True

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case5_imported_activated_and_later_must_change_pw_lock_unlock(self, api, outbox, via_bulk):
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Case 5 Activated", "email": "c5.activated@example.test"},
        ).json()["user"]
        uid = pa["id"]
        assert api.post(f"/api/admin/users/{uid}/send-activation").status_code == 200
        tok = _token_from_msg(outbox.of("account_activation")[0])
        assert api.post("/api/auth/activate", json={"token": tok, "newPassword": STRONG_PW}).status_code == 200

        # Case 5a: Activated -> lock -> unlock => active
        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
            assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200
        u1, m1, _ = _db_state(uid)
        assert m1 is not None and m1.status == "active" and m1.activation_invite_status == "activated"
        assert u1.must_change_password is False

        # Case 5b: Activated -> Admin forces mustChangePassword -> lock -> unlock => STILL active + mustChangePassword=True!
        assert api.patch(f"/api/admin/users/{uid}", json={"mustChangePassword": True}).status_code == 200
        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
            assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200
        u2, m2, _ = _db_state(uid)
        assert m2 is not None and m2.status == "active" and m2.activation_invite_status == "activated"
        assert u2.must_change_password is True

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case6_pending_teacher_lock_unlock_never_auto_promotes(self, api, via_bulk):
        """Pending teacher request locked then unlocked MUST NEVER auto-promote to teacher role."""
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        pt = api.post(
            "/api/admin/users",
            json={
                "displayName": "Case 6 Pending GV",
                "email": "c6.pendinggv@example.test",
                "role": "student",
                "password": STRONG_PW,
                "status": "pending_teacher",
            },
        ).json()["user"]
        uid = pt["id"]
        assert pt["role"] == "student" and pt["status"] == "pending_teacher"

        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
            assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200

        u_after, meta_after, _ = _db_state(uid)
        assert u_after.role == "student", "Lock/unlock MUST NEVER promote student to teacher!"
        assert meta_after is not None and meta_after.status in ("active", "pending_teacher")

    @pytest.mark.parametrize("via_bulk", [False, True], ids=["single", "bulk"])
    def test_case7_verified_teacher_lock_unlock(self, api, via_bulk):
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        gv = api.post(
            "/api/admin/users",
            json={
                "displayName": "Case 7 Verified GV",
                "email": "c7.teacher@example.test",
                "role": "teacher",
                "password": STRONG_PW,
            },
        ).json()["user"]
        uid = gv["id"]
        assert gv["role"] == "teacher" and gv["status"] == "verified"

        if via_bulk:
            assert api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [uid]}).status_code == 200
            assert api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [uid]}).status_code == 200
        else:
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
            assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200

        u_after, meta_after, _ = _db_state(uid)
        assert u_after.role == "teacher"
        assert meta_after is not None and meta_after.status == "verified"

    def test_case8_sole_admin_protected_against_all_invalid_transitions(self, api):
        admin_id = _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200

        assert api.patch(f"/api/admin/users/{admin_id}", json={"isSuspended": True}).status_code == 400
        for st in ("suspended", "locked", "pending_activation", "pending_teacher"):
            assert api.patch(f"/api/admin/users/{admin_id}", json={"status": st}).status_code == 400
        assert api.patch(f"/api/admin/users/{admin_id}", json={"mustChangePassword": True}).status_code == 400
        assert api.patch(f"/api/admin/users/{admin_id}", json={"role": "student"}).status_code == 400
        assert api.delete(f"/api/admin/users/{admin_id}").status_code == 400
        assert api.post(f"/api/admin/users/{admin_id}/send-activation").status_code == 403
        for bulk_action in ("lock", "unlock", "delete"):
            assert api.post("/api/admin/users/bulk", json={"action": bulk_action, "userIds": [admin_id]}).status_code == 400
        assert api.post("/api/admin/users/bulk-activation", json={"userIds": [admin_id]}).status_code == 403
        # Admin remains fully functional
        assert api.get("/api/admin/overview").status_code == 200

    def test_case9_direct_patch_cannot_bypass_activation_gate(self, api):
        """Direct PATCH /api/admin/users/{id} with status=active/verified MUST NOT bypass pending_activation."""
        _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Case 9 Gate", "email": "c9.gate@example.test"},
        ).json()["user"]
        uid = pa["id"]
        assert pa["status"] == "pending_activation"

        # Direct PATCH to active or verified while pending_activation -> 409
        assert api.patch(f"/api/admin/users/{uid}", json={"status": "active"}).status_code == 409
        assert api.patch(f"/api/admin/users/{uid}", json={"status": "verified"}).status_code == 409
        _, m1, _ = _db_state(uid)
        assert m1 is not None and m1.status == "pending_activation"

        # Lock -> direct PATCH to active/verified while locked unactivated import -> ALSO 409!
        assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": True}).status_code == 200
        assert api.patch(f"/api/admin/users/{uid}", json={"status": "active"}).status_code == 409
        assert api.patch(f"/api/admin/users/{uid}", json={"status": "verified"}).status_code == 409
        _, m2, _ = _db_state(uid)
        assert m2 is not None and m2.status == "suspended"

        # Unlock restores pending_activation cleanly
        assert api.patch(f"/api/admin/users/{uid}", json={"isSuspended": False}).status_code == 200
        _, m3, _ = _db_state(uid)
        assert m3 is not None and m3.status == "pending_activation"


class TestPhaseCAuthAndAccountSettingsAcceptance:
    """Phase C P3 (§8) — End-to-end Auth (10-case login matrix, manual/expired/wrong reset,
    account activation, email verification) and Account Settings (profile + password + RBAC)."""

    def test_login_10_case_matrix(self, api, outbox, monkeypatch):
        monkeypatch.setenv("ADMIN_USERNAME", "admin")
        _make_admin(email="admin.matrix@example.test")

        # Seed accounts: student (unverified -> verified), teacher, locked, pending_activation, active+mustChangePw
        with new_client(api) as c_stu:
            r_stu = register(c_stu, email="m.student@example.test", name="Student Matrix", role="student")
            assert r_stu.status_code == 200
            verify_tok = _token_from_msg(outbox.of("verify_email")[-1], "token")
        with new_client(api) as c_gv:
            r_gv = register(
                c_gv,
                email="m.teacher@example.test",
                name="Teacher Matrix",
                role="teacher",
                teacher_code="MA-GIAO-VIEN-TEST",
            )
            assert r_gv.status_code == 200

        with new_client(api) as c_adm:
            assert login(c_adm, email="admin.matrix@example.test").status_code == 200
            locked_u = c_adm.post(
                "/api/admin/users",
                json={"displayName": "Locked M", "email": "m.locked@example.test", "password": STRONG_PW, "status": "suspended"},
            ).json()["user"]
            assert locked_u["status"] == "suspended"
            pa_u = c_adm.post(
                "/api/admin/users",
                json={"displayName": "Pending Act M", "email": "m.pa@example.test"},
            ).json()["user"]
            assert pa_u["status"] == "pending_activation"
            mcp_u = c_adm.post(
                "/api/admin/users",
                json={"displayName": "Active MCP M", "email": "m.mcp@example.test", "password": STRONG_PW, "status": "active"},
            ).json()["user"]
            assert c_adm.patch(f"/api/admin/users/{mcp_u['id']}", json={"mustChangePassword": True}).status_code == 200

        # 1. Login by email (unverified student) -> 200 with emailVerified=False
        r1 = login(new_client(api), email="m.student@example.test", password=TEST_PASSWORD)
        assert r1.status_code == 200 and r1.json()["user"]["role"] == "student"
        assert r1.json()["verification"]["emailVerified"] is False

        # Verify email then re-login -> 200 with emailVerified=True & status="verified"
        assert new_client(api).post("/api/auth/verify-email", json={"token": verify_tok}).status_code == 200
        r1_ver = login(new_client(api), email="m.student@example.test", password=TEST_PASSWORD)
        assert r1_ver.status_code == 200 and r1_ver.json()["verification"]["status"] == "verified"

        # 2. Login by username (Admin)
        r2 = new_client(api).post("/api/auth/login", json={"identifier": "admin", "password": TEST_PASSWORD})
        assert r2.status_code == 200 and r2.json()["user"]["role"] == "admin"

        # 3. Wrong password -> 401
        r3 = login(new_client(api), email="m.student@example.test", password=TEST_PASSWORD + "-wrong")
        assert r3.status_code == 401

        # 4. Unverified email login (teacher just registered, unverified) -> 200 + pending
        r4 = login(new_client(api), email="m.teacher@example.test", password=TEST_PASSWORD)
        assert r4.status_code == 200 and r4.json()["user"]["role"] == "teacher"
        assert r4.json()["verification"]["emailVerified"] is False

        # 5. Locked account -> 403
        r5 = login(new_client(api), email="m.locked@example.test", password=STRONG_PW)
        assert r5.status_code == 403

        # 6. Pending activation account -> 403 (even if password were known)
        with accounts_router.SessionLocal() as db:
            pa_row = db.get(User, pa_u["id"])
            assert pa_row is not None
            service.set_password(db, pa_row, STRONG_PW)
            db.commit()
        r6 = login(new_client(api), email="m.pa@example.test", password=STRONG_PW)
        assert r6.status_code == 403

        # 7. Active account with mustChangePassword=True -> 200 with mustChangePassword=True
        r7 = login(new_client(api), email="m.mcp@example.test", password=STRONG_PW)
        assert r7.status_code == 200
        assert r7.json()["user"]["status"] == "active"
        assert r7.json()["user"]["mustChangePassword"] is True

        # 8. Admin login by email -> 200 + verification not_applicable
        r8 = login(new_client(api), email="admin.matrix@example.test", password=TEST_PASSWORD)
        assert r8.status_code == 200 and r8.json()["user"]["role"] == "admin"
        assert r8.json()["verification"]["status"] == "not_applicable"

        # 9-10. Student & Teacher RBAC separation
        with new_client(api) as cs, new_client(api) as ct:
            assert login(cs, email="m.student@example.test", password=TEST_PASSWORD).status_code == 200
            assert login(ct, email="m.teacher@example.test", password=TEST_PASSWORD).status_code == 200
            assert cs.get("/api/admin/overview").status_code == 403
            assert ct.get("/api/admin/overview").status_code == 403

    def test_forgot_reset_expired_wrong_and_manual_token_flow(self, api, outbox):
        from datetime import timedelta
        from app.persistence.classroom_models import AuthToken

        with new_client(api) as c_user:
            assert register(c_user, email="reset.e2e@example.test", name="Reset User").status_code == 200
            assert c_user.get("/api/auth/me").json()["user"] is not None

            # Wrong token rejected 400
            assert new_client(api).post(
                "/api/auth/reset-password", json={"token": "invalid-manual-token-xyz", "newPassword": STRONG_PW}
            ).status_code == 400

            # Request reset -> expire token -> rejected 400
            r_fp1 = new_client(api).post("/api/auth/forgot-password", json={"email": "reset.e2e@example.test"})
            assert r_fp1.status_code == 200 and r_fp1.json()["message"] == accounts_router.RECOVERY_NEUTRAL_MESSAGE
            tok_exp = _token_from_msg(outbox.of("password_reset")[-1], "reset_token")
            with accounts_router.SessionLocal() as db:
                for row in db.execute(select(AuthToken)).scalars():
                    row.created_at = row.created_at - timedelta(hours=2)
                    row.expires_at = row.expires_at - timedelta(hours=2)
                db.commit()
            assert new_client(api).post(
                "/api/auth/reset-password", json={"token": tok_exp, "newPassword": STRONG_PW}
            ).status_code == 400

            # Issue fresh token -> manual token submit with weak pw does NOT consume token -> valid pw succeeds
            assert new_client(api).post("/api/auth/forgot-password", json={"email": "reset.e2e@example.test"}).status_code == 200
            tok_ok = _token_from_msg(outbox.of("password_reset")[-1], "reset_token")
            assert new_client(api).post("/api/auth/reset-password", json={"token": tok_ok, "newPassword": "123"}).status_code == 400
            assert new_client(api).post("/api/auth/reset-password", json={"token": tok_ok, "newPassword": STRONG_PW}).status_code == 200
            # Used token rejected on replay
            assert new_client(api).post("/api/auth/reset-password", json={"token": tok_ok, "newPassword": ALT_PW}).status_code == 400
            # Old session revoked; old pw fails; new pw succeeds
            assert c_user.get("/api/auth/me").json()["user"] is None
            assert login(new_client(api), email="reset.e2e@example.test", password=TEST_PASSWORD).status_code == 401
            assert login(new_client(api), email="reset.e2e@example.test", password=STRONG_PW).status_code == 200

    def test_account_settings_profile_and_password_persistence_and_rbac(self, api, outbox):
        # Unauthenticated cannot update profile or password
        assert new_client(api).patch("/api/auth/profile", json={"displayName": "Anon"}).status_code == 401
        assert new_client(api).post(
            "/api/auth/password", json={"currentPassword": TEST_PASSWORD, "newPassword": STRONG_PW}
        ).status_code == 401

        with new_client(api) as c1, new_client(api) as c2:
            assert register(c1, email="settings.u@example.test", name="Tên Ban Đầu").status_code == 200
            assert login(c2, email="settings.u@example.test", password=TEST_PASSWORD).status_code == 200

            # Empty displayName rejected 400
            assert c1.patch("/api/auth/profile", json={"displayName": "   "}).status_code == 400

            # Valid displayName + school update persists across reload & separate session
            r_prof = c1.patch(
                "/api/auth/profile",
                json={"displayName": "Nguyễn Minh Anh", "school": "THPT Chuyên KHTN", "grade": "11"},
            )
            assert r_prof.status_code == 200
            assert r_prof.json()["user"]["displayName"] == "Nguyễn Minh Anh"
            assert r_prof.json()["user"]["school"] == "THPT Chuyên KHTN"
            assert c2.get("/api/auth/me").json()["user"]["displayName"] == "Nguyễn Minh Anh"

            # Change password: wrong current rejected, valid succeeds, keeps c1, revokes c2
            assert c1.post("/api/auth/password", json={"currentPassword": TEST_PASSWORD + "-wrong", "newPassword": STRONG_PW}).status_code == 400
            assert c1.post("/api/auth/password", json={"currentPassword": TEST_PASSWORD, "newPassword": "123"}).status_code == 400
            assert c1.post("/api/auth/password", json={"currentPassword": TEST_PASSWORD, "newPassword": STRONG_PW}).status_code == 200
            assert c1.get("/api/auth/me").json()["user"]["displayName"] == "Nguyễn Minh Anh"
            assert c2.get("/api/auth/me").json()["user"] is None
            assert login(new_client(api), email="settings.u@example.test", password=TEST_PASSWORD).status_code == 401
            r_re = login(new_client(api), email="settings.u@example.test", password=STRONG_PW)
            assert r_re.status_code == 200 and r_re.json()["user"]["displayName"] == "Nguyễn Minh Anh"

    def test_must_change_password_blocks_protected_endpoints_until_resolved(self, api, outbox):
        with new_client(api) as c_user:
            assert register(c_user, email="mcp.stu@example.test", name="MCP Stu", role="student").status_code == 200
            with accounts_router.SessionLocal() as db:
                u = db.execute(select(User).where(User.email == "mcp.stu@example.test")).scalar_one()
                u.must_change_password = True
                db.commit()

            me = c_user.get("/api/auth/me")
            assert me.status_code == 200 and me.json()["user"]["mustChangePassword"] is True

            # Protected routes fail closed with 403 PASSWORD_CHANGE_REQUIRED
            r_prof = c_user.patch("/api/auth/profile", json={"displayName": "Blocked"})
            assert r_prof.status_code == 403
            assert r_prof.headers.get("x-axo-error-code") == "PASSWORD_CHANGE_REQUIRED"
            assert c_user.get("/api/history").status_code == 403
            assert c_user.get("/api/library/saved").status_code == 403
            assert c_user.get("/api/shares/state?sourceKey=sample:x").status_code == 403
            assert c_user.post("/api/analyze", json={"input": {"type": "text", "content": "Cho hinh chop S.ABC"}}).status_code == 403

            # Allowed route: /api/auth/password succeeds and lifts gate immediately
            r_pw = c_user.post("/api/auth/password", json={"currentPassword": TEST_PASSWORD, "newPassword": STRONG_PW})
            assert r_pw.status_code == 200
            assert c_user.get("/api/history").status_code == 200
            assert c_user.get("/api/library/saved").status_code == 200

    def test_background_email_failure_rolls_back_token_and_cooldown(self, api, monkeypatch):
        from app.accounts import tokens
        from app.persistence.classroom_models import AuthToken

        failing_box = Outbox(mode="failed")
        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "http://app.example.test")
        mailer.set_email_transport(failing_box)

        with new_client(api) as c_user:
            assert register(c_user, email="mailfail@example.test", name="Mail Fail", role="student").status_code == 200
            assert len(failing_box.of("verify_email")) == 1
            with accounts_router.SessionLocal() as db:
                u = db.execute(select(User).where(User.email == "mailfail@example.test")).scalar_one()
                rem_verify_tokens = db.execute(
                    select(AuthToken).where(
                        AuthToken.user_id == u.id,
                        AuthToken.purpose.in_([tokens.PURPOSE_EMAIL_VERIFICATION, tokens.PURPOSE_EMAIL_VERIFICATION_OTP]),
                        AuthToken.revoked_at.is_(None),
                    )
                ).scalars().all()
                assert rem_verify_tokens == []

            # Immediate resend is NOT trapped by 60s cooldown because failed delivery rolled back tokens
            assert c_user.post("/api/auth/verify-email/resend").status_code == 200

        # Password recovery failure also rolls back undelivered reset tokens/OTP
        assert new_client(api).post("/api/auth/forgot-password", json={"email": "mailfail@example.test"}).status_code == 200
        with accounts_router.SessionLocal() as db:
            u = db.execute(select(User).where(User.email == "mailfail@example.test")).scalar_one()
            rem_reset_tokens = db.execute(
                select(AuthToken).where(
                    AuthToken.user_id == u.id,
                    AuthToken.purpose.in_([tokens.PURPOSE_PASSWORD_RESET, tokens.PURPOSE_PASSWORD_RESET_OTP]),
                    AuthToken.revoked_at.is_(None),
                )
            ).scalars().all()
            assert rem_reset_tokens == []

    def test_delete_user_cleans_step_edit_usage_and_notification_orphans(self, api):
        from app.persistence.classroom_models import AdminNotificationState, AnalysisUsageLedger
        from app.persistence.step_edit_models import (
            StepEditRevisionRecord,
            StepEditSessionRecord,
            VerifiedStepFeedbackRecord,
            ensure_step_edit_tables,
        )

        admin_id = _make_admin()
        assert login(api, email="admin-lifecycle@example.test").status_code == 200
        with new_client(api) as c_stu:
            reg = register(c_stu, email="orphan.del@example.test", name="Orphan Target", role="student")
            assert reg.status_code == 200
            uid = reg.json()["user"]["id"]
            scope = f"user:{uid}"
            with accounts_router.SessionLocal() as db:
                ensure_step_edit_tables(db.get_bind())
                db.add(StepEditSessionRecord(owner_scope=scope, session_id="se-orphan-1", problem_key="k1"))
                db.add(
                    StepEditRevisionRecord(
                        revision_id="rev-orphan-1",
                        owner_scope=scope,
                        session_id="se-orphan-1",
                        version_number=1,
                        step_id="pt_S",
                        step_index=0,
                        previous_instruction="A",
                        edited_instruction="B",
                        validation_status="passed",
                        execution_status="committed",
                    )
                )
                db.add(
                    VerifiedStepFeedbackRecord(
                        feedback_id="fb-orphan-1",
                        revision_id="rev-orphan-1",
                        owner_scope=scope,
                        session_id="se-orphan-1",
                        problem_group_key="pg1",
                        original_step="A",
                        corrected_step="B",
                    )
                )
                db.add(AnalysisUsageLedger(scope=scope, attempt_key="att-orphan-1", state="charged", usage_date="2026-12-03"))
                db.add(AdminNotificationState(admin_user_id=admin_id, event_key=f"teacher_req:{uid}:1"))
                db.commit()

            assert api.delete(f"/api/admin/users/{uid}").status_code == 200
            with accounts_router.SessionLocal() as db:
                assert db.execute(select(StepEditSessionRecord).where(StepEditSessionRecord.owner_scope == scope)).scalars().all() == []
                assert db.execute(select(StepEditRevisionRecord).where(StepEditRevisionRecord.owner_scope == scope)).scalars().all() == []
                assert db.execute(select(VerifiedStepFeedbackRecord).where(VerifiedStepFeedbackRecord.owner_scope == scope)).scalars().all() == []
                assert db.execute(select(AnalysisUsageLedger).where(AnalysisUsageLedger.scope == scope)).scalars().all() == []
                assert db.execute(select(AdminNotificationState).where(AdminNotificationState.event_key.like(f"teacher_req:{uid}:%"))).scalars().all() == []
