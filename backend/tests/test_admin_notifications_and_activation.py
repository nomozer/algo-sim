# -*- coding: utf-8 -*-
"""Regression & security tests for Step 5/6/8:
- Admin Notification persistent read/unread/dismiss lifecycle + zero-N+1 overview
- Imported Account Activation (single/bulk invite, POST /api/auth/activate, purpose isolation, atomic consumption)
- Complete 7-state Backend Authorization Matrix (§8.3)
"""
from __future__ import annotations

import logging
import re
import secrets
import threading
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import event, select

from app.accounts import email_templates, mailer, router as accounts_router, service, tokens
from app.accounts.policy import Role
from app.persistence.classroom_models import (
    AdminNotificationState,
    AuthSession,
    AuthToken,
    EmailVerification,
    User,
    UserAccountMeta,
)
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401


STRONG_PW = "KichHoat-" + secrets.token_urlsafe(10)
ALT_PW = "MatKhauMoi-" + secrets.token_urlsafe(10)


class Outbox:
    def __init__(self, mode: str = "accepted") -> None:
        self.messages: list[mailer.OutgoingEmail] = []
        self.mode = mode

    def __call__(self, msg: mailer.OutgoingEmail) -> mailer.SendResult:
        self.messages.append(msg)
        if self.mode == "failed":
            return mailer.SendResult("failed", reason="SIMULATED_PROVIDER_ERROR")
        return mailer.SendResult("accepted", provider_id=f"fake-{len(self.messages)}")

    def of(self, category: str) -> list[mailer.OutgoingEmail]:
        return [m for m in self.messages if m.category == category]


def _link_of(msg: mailer.OutgoingEmail) -> str:
    urls = re.findall(r"https?://\S+", msg.text)
    assert urls, "email must include action link"
    return urls[0]


def _param(msg: mailer.OutgoingEmail, name: str) -> str:
    return parse_qs(urlsplit(_link_of(msg)).query)[name][0]


def _make_admin(email: str = "admin-closure@example.test") -> int:
    with accounts_router.SessionLocal() as db:
        u, _, _ = service.upsert_or_rotate_admin_credentials(
            db, password=TEST_PASSWORD, email=email, display_name="Quản trị viên", create_if_missing=True
        )
        db.commit()
        return u.id


def _age_tokens() -> None:
    with accounts_router.SessionLocal() as db:
        for row in db.execute(select(AuthToken)).scalars():
            row.created_at = row.created_at - timedelta(minutes=5)
        db.commit()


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


class TestAdminNotificationsLifecycle:
    def test_auth_required_and_role_restricted(self, api):
        assert api.patch("/api/admin/notifications/teacher_req:1:1", json={"action": "mark_read"}).status_code == 401
        assert api.post("/api/admin/notifications/mark-all-read").status_code == 401

        with new_client(api) as student_client, new_client(api) as teacher_client:
            register(student_client, email="hs-notif@example.test", name="HS", role="student")
            register(
                teacher_client,
                email="gv-notif@example.test",
                name="GV",
                role="teacher",
                teacher_code="MA-GIAO-VIEN-TEST",
            )
            assert (
                student_client.patch(
                    "/api/admin/notifications/teacher_req:1:1", json={"action": "mark_read"}
                ).status_code
                == 403
            )
            assert student_client.post("/api/admin/notifications/mark-all-read").status_code == 403
            assert (
                teacher_client.patch(
                    "/api/admin/notifications/teacher_req:1:1", json={"action": "dismiss"}
                ).status_code
                == 403
            )

    def test_persistent_read_unread_dismiss_mark_all_and_rerequest_isolation(self, api):
        _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200

        # Create 2 pending teacher requests
        r1 = api.post(
            "/api/admin/users",
            json={"displayName": "Cô Mai", "email": "mai.req@example.test", "role": "student", "status": "pending_teacher"},
        )
        r2 = api.post(
            "/api/admin/users",
            json={"displayName": "Thầy Hùng", "email": "hung.req@example.test", "role": "student", "status": "pending_teacher"},
        )
        assert r1.status_code == 200 and r2.status_code == 200
        u1_id = r1.json()["user"]["id"]
        u2_id = r2.json()["user"]["id"]

        ov1 = api.get("/api/admin/overview").json()
        assert ov1["stats"]["pendingTeacherCount"] == 2
        n1 = ov1["notifications"]
        assert n1["unreadCount"] == 2
        assert n1["visibleCount"] == 2
        assert n1["totalPendingCount"] == 2
        key1 = next(item["eventKey"] for item in n1["items"] if item["userId"] == u1_id)
        key2 = next(item["eventKey"] for item in n1["items"] if item["userId"] == u2_id)

        # Fake/malformed event key rejected with 404
        assert api.patch("/api/admin/notifications/teacher_req:999999:1", json={"action": "mark_read"}).status_code == 404
        assert api.patch("/api/admin/notifications/forged-key", json={"action": "mark_read"}).status_code == 404

        # Mark 1 as read -> unreadCount becomes 1, Overview pendingTeacherCount MUST remain 2!
        p_read = api.patch(f"/api/admin/notifications/{key1}", json={"action": "mark_read"})
        assert p_read.status_code == 200
        assert p_read.json()["isRead"] is True
        assert p_read.json()["notifications"]["unreadCount"] == 1
        assert p_read.json()["notifications"]["visibleCount"] == 2
        # Idempotent repeat mark_read
        assert api.patch(f"/api/admin/notifications/{key1}", json={"action": "mark_read"}).status_code == 200

        # Editing user quota/note while pending_teacher MUST preserve stability of event_key & read state!
        assert api.patch(f"/api/admin/users/{u1_id}", json={"dailyLimit": 40, "adminNote": "Ghi chú mới"}).status_code == 200
        ov_after_edit = api.get("/api/admin/overview").json()
        item1_after_edit = next(i for i in ov_after_edit["notifications"]["items"] if i["userId"] == u1_id)
        assert item1_after_edit["eventKey"] == key1
        assert item1_after_edit["isRead"] is True

        # Separate client session / relogin sees identical persisted server state
        with new_client(api) as second_session:
            assert login(second_session, email="admin-closure@example.test").status_code == 200
            ov_second = second_session.get("/api/admin/overview").json()
            assert ov_second["notifications"]["unreadCount"] == 1
            assert ov_second["stats"]["pendingTeacherCount"] == 2

        # Mark unread toggles back cleanly
        p_unread = api.patch(f"/api/admin/notifications/{key1}", json={"action": "mark_unread"})
        assert p_unread.status_code == 200
        assert p_unread.json()["notifications"]["unreadCount"] == 2

        # Dismiss 1 notification -> hidden from dropdown list, badge=1, user & Overview KPI STILL intact!
        p_dismiss = api.patch(f"/api/admin/notifications/{key1}", json={"action": "dismiss"})
        assert p_dismiss.status_code == 200
        assert p_dismiss.json()["isDismissed"] is True
        assert p_dismiss.json()["notifications"]["unreadCount"] == 1
        assert p_dismiss.json()["notifications"]["visibleCount"] == 1
        assert p_dismiss.json()["notifications"]["totalPendingCount"] == 2

        ov_after_dismiss = api.get("/api/admin/overview").json()
        assert ov_after_dismiss["stats"]["pendingTeacherCount"] == 2
        assert any(u["id"] == u1_id and u["status"] == "pending_teacher" for u in ov_after_dismiss["users"])

        # Mark all read affects only currently active non-dismissed keys (key2)
        mr_all = api.post("/api/admin/notifications/mark-all-read")
        assert mr_all.status_code == 200
        assert mr_all.json()["notifications"]["unreadCount"] == 0
        assert mr_all.json()["notifications"]["visibleCount"] == 1

        # Request lifecycle resolution & NEW request from same user u1 produces a FRESH unread event_key!
        assert api.patch(f"/api/admin/users/{u1_id}", json={"role": "teacher", "status": "verified"}).status_code == 200
        assert api.patch(f"/api/admin/users/{u1_id}", json={"role": "student", "status": "pending_teacher"}).status_code == 200
        ov_re_req = api.get("/api/admin/overview").json()
        re_item = next(i for i in ov_re_req["notifications"]["items"] if i["userId"] == u1_id)
        assert re_item["eventKey"] != key1
        assert re_item["isRead"] is False
        assert ov_re_req["notifications"]["unreadCount"] == 1
        # Dismissing or marking all earlier did not mark the new event as read!
        key2_after = next(i for i in ov_re_req["notifications"]["items"] if i["userId"] == u2_id)
        assert key2_after["eventKey"] == key2
        assert key2_after["isRead"] is True

    def test_overview_uses_constant_sql_queries_without_n_plus_1(self, api):
        _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200

        for idx in range(12):
            res = api.post(
                "/api/admin/users",
                json={
                    "displayName": f"Teacher Req {idx}",
                    "email": f"treq-{idx}@example.test",
                    "role": "student",
                    "status": "pending_teacher",
                },
            )
            assert res.status_code == 200

        query_count = 0

        def _count_sql(conn, cursor, statement, parameters, context, executemany):
            nonlocal query_count
            if statement.lstrip().upper().startswith("SELECT"):
                query_count += 1

        engine = accounts_router.SessionLocal.kw["bind"]
        event.listen(engine, "before_cursor_execute", _count_sql)
        try:
            ov = api.get("/api/admin/overview")
            assert ov.status_code == 200
            assert ov.json()["notifications"]["totalPendingCount"] == 12
        finally:
            event.remove(engine, "before_cursor_execute", _count_sql)

        # Should remain bounded O(1) queries (<= 15 selects across get_caller + overview), never 12*N!
        assert query_count <= 15, f"Expected O(1) batched queries on overview, saw {query_count} SELECTs"

    def test_legacy_zero_epoch_dismissed_does_not_collide_on_new_request(self, api):
        """§6: Legacy pre-migration pending_teacher row (epoch=0) marked read & dismissed,
        resolved, then submits a new request -> MUST produce a fresh non-colliding unread event."""
        _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200

        r = api.post(
            "/api/admin/users",
            json={
                "displayName": "Cô Legacy",
                "email": "legacy.req@example.test",
                "role": "student",
                "status": "pending_teacher",
            },
        )
        assert r.status_code == 200
        uid = r.json()["user"]["id"]

        # Simulate pre-migration row where teacher_request_epoch defaulted to 0
        with accounts_router.SessionLocal() as db:
            meta = db.get(UserAccountMeta, uid)
            assert meta is not None
            meta.teacher_request_epoch = 0
            db.commit()

        ov0 = api.get("/api/admin/overview").json()
        item0 = next(i for i in ov0["notifications"]["items"] if i["userId"] == uid)
        old_key = item0["eventKey"]
        assert old_key == f"teacher_req:{uid}:1"

        # 2. Admin marks read, 3. Admin dismisses
        assert api.patch(f"/api/admin/notifications/{old_key}", json={"action": "mark_read"}).status_code == 200
        assert api.patch(f"/api/admin/notifications/{old_key}", json={"action": "dismiss"}).status_code == 200

        # 4. Old request finishes (approved -> verified, or rejected -> active)
        assert api.patch(f"/api/admin/users/{uid}", json={"role": "student", "status": "active"}).status_code == 200

        # 5. Account submits a new teacher request
        assert api.patch(f"/api/admin/users/{uid}", json={"role": "student", "status": "pending_teacher"}).status_code == 200

        # 6-7. New event identity MUST NOT collide with old_key and MUST appear as unread
        ov_new = api.get("/api/admin/overview").json()
        new_items = [i for i in ov_new["notifications"]["items"] if i["userId"] == uid]
        assert len(new_items) == 1
        assert new_items[0]["eventKey"] != old_key
        assert new_items[0]["eventKey"] == f"teacher_req:{uid}:2"
        assert new_items[0]["isRead"] is False
        assert ov_new["notifications"]["unreadCount"] == 1


class TestImportedAccountActivation:
    def test_single_and_bulk_invite_plus_full_activation_security(self, api, outbox, caplog):
        caplog.set_level(logging.INFO)
        admin_id = _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200

        # 1. Create pending_activation + active + locked accounts
        c_pa1 = api.post(
            "/api/admin/users",
            json={"displayName": "Học sinh Nhập 1", "email": "imp1@example.test", "school": "THPT A"},
        ).json()["user"]
        c_pa2 = api.post(
            "/api/admin/users",
            json={"displayName": "Học sinh Nhập 2", "email": "imp2@example.test", "school": "THPT B"},
        ).json()["user"]
        c_act = api.post(
            "/api/admin/users",
            json={
                "displayName": "Đã Hoạt Động",
                "email": "active.u@example.test",
                "password": STRONG_PW,
                "status": "active",
            },
        ).json()["user"]
        c_lck = api.post(
            "/api/admin/users",
            json={"displayName": "Bị Khóa", "email": "locked.pa@example.test", "status": "suspended"},
        ).json()["user"]

        assert c_pa1["status"] == "pending_activation"
        assert c_pa1["activationInviteStatus"] == "not_sent"
        assert c_pa1["emailVerified"] is False

        # Ineligible accounts must be refused on single invite; admin refused 403
        assert api.post(f"/api/admin/users/{c_act['id']}/send-activation").status_code == 409
        assert api.post(f"/api/admin/users/{c_lck['id']}/send-activation").status_code == 409
        assert api.post(f"/api/admin/users/{admin_id}/send-activation").status_code == 403

        # Bulk with admin ID must reject 403 without sending any email
        assert (
            api.post("/api/admin/users/bulk-activation", json={"userIds": [c_pa1["id"], admin_id]}).status_code
            == 403
        )
        assert len(outbox.of("account_activation")) == 0

        # Bulk send with mixed eligible + ineligible -> skips ineligible, sends only to pending_activation!
        bulk_res = api.post(
            "/api/admin/users/bulk-activation",
            json={"userIds": [c_pa1["id"], c_pa2["id"], c_act["id"], c_lck["id"]]},
        )
        assert bulk_res.status_code == 200
        bj = bulk_res.json()
        assert bj["eligibleCount"] == 2
        assert bj["acceptedCount"] == 2
        assert bj["skippedCount"] == 2
        assert len(outbox.of("account_activation")) == 2

        msg1 = outbox.of("account_activation")[0]
        assert "/activate?token=" in _link_of(msg1)
        tok1 = _param(msg1, "token")
        # Email NEVER includes raw random password
        assert "mật khẩu tạm" not in msg1.text.lower() or "không chứa mật khẩu" in msg1.text.lower()

        # Cooldown enforced (429) on immediate repeat single invite
        assert api.post(f"/api/admin/users/{c_pa1['id']}/send-activation").status_code == 429

        # Resend after cooldown revokes tok1
        _age_tokens()
        r_resend = api.post(f"/api/admin/users/{c_pa1['id']}/send-activation")
        assert r_resend.status_code == 200
        tok1_new = _param(outbox.of("account_activation")[-1], "token")
        assert tok1_new != tok1

        # GET /api/auth/activate must NEVER activate (405)
        assert api.get(f"/api/auth/activate?token={tok1_new}").status_code == 405

        # Old revoked token cannot activate
        assert api.post("/api/auth/activate", json={"token": tok1, "newPassword": STRONG_PW}).status_code == 400

        # Weak password rejected BEFORE burning tok1_new!
        assert api.post("/api/auth/activate", json={"token": tok1_new, "newPassword": "123"}).status_code == 400

        # Purpose isolation: activation token CANNOT reset password or verify-email directly!
        assert api.post("/api/auth/reset-password", json={"token": tok1_new, "newPassword": STRONG_PW}).status_code == 400
        assert api.post("/api/auth/verify-email", json={"token": tok1_new}).status_code == 400

        # Lock check: pending_activation cannot login or bypass via forgot-password
        assert api.post("/api/auth/login", json={"email": c_pa1["email"], "password": STRONG_PW}).status_code == 401
        api.post("/api/auth/forgot-password", json={"email": c_pa1["email"]})
        assert len(outbox.of("password_reset")) == 0

        # Valid activation with tok1_new succeeds atomically!
        act_ok = api.post("/api/auth/activate", json={"token": tok1_new, "newPassword": STRONG_PW})
        assert act_ok.status_code == 200
        assert act_ok.json() == {"ok": True, "activated": True, "emailVerified": True}

        # Reuse rejected (single-use)
        assert api.post("/api/auth/activate", json={"token": tok1_new, "newPassword": ALT_PW}).status_code == 400

        # User can now login normally with new password and is emailVerified + active + mustChangePassword=False!
        with new_client(api) as user_cli:
            log_res = login(user_cli, email=c_pa1["email"], password=STRONG_PW)
            assert log_res.status_code == 200
            me = log_res.json()["user"]
            assert me["status"] == "active"
            assert me["mustChangePassword"] is False
            assert me["emailVerified"] is True
            assert me["activationInviteStatus"] == "activated"

        # Application logs NEVER contain raw tokens or password
        app_logs = "\n".join(
            r.getMessage() for r in caplog.records if r.name.startswith("algosim")
        )
        assert tok1_new not in app_logs
        assert STRONG_PW not in app_logs

    def test_provider_failure_revokes_token_and_marks_failed(self, api, monkeypatch):
        _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Fail User", "email": "fail.act@example.test"},
        ).json()["user"]

        # Unavailable when email disabled -> 503 and ZERO tokens stored
        mailer.set_email_transport(None)
        monkeypatch.setenv("EMAIL_ENABLED", "false")
        res_unavail = api.post(f"/api/admin/users/{pa['id']}/send-activation")
        assert res_unavail.status_code == 503
        with accounts_router.SessionLocal() as db:
            cnt = db.execute(select(AuthToken).where(AuthToken.user_id == pa["id"])).scalars().all()
            assert cnt == []

        # Provider fails -> 502, invite status becomes 'failed', issued token revoked immediately!
        fail_box = Outbox(mode="failed")
        monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "http://app.example.test")
        mailer.set_email_transport(fail_box)
        res_fail = api.post(f"/api/admin/users/{pa['id']}/send-activation")
        assert res_fail.status_code == 502
        ov = api.get("/api/admin/overview").json()
        u_after = next(u for u in ov["users"] if u["id"] == pa["id"])
        assert u_after["activationInviteStatus"] == "failed"
        with accounts_router.SessionLocal() as db:
            toks = db.execute(select(AuthToken).where(AuthToken.user_id == pa["id"])).scalars().all()
            assert len(toks) == 1 and toks[0].revoked_at is not None

    def test_expired_and_email_changed_activation_tokens_rejected(self, api, outbox):
        _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Expire Act", "email": "exp.act@example.test"},
        ).json()["user"]
        api.post(f"/api/admin/users/{pa['id']}/send-activation")
        tok = _param(outbox.of("account_activation")[0], "token")

        # Email change invalidates token
        with accounts_router.SessionLocal() as db:
            u = db.get(User, pa["id"])
            u.email = "changed.act@example.test"
            db.commit()
        assert api.post("/api/auth/activate", json={"token": tok, "newPassword": STRONG_PW}).status_code == 400

        # Reset email + issue fresh expired token
        with accounts_router.SessionLocal() as db:
            u = db.get(User, pa["id"])
            u.email = "exp.act@example.test"
            for r in db.execute(select(AuthToken).where(AuthToken.user_id == pa["id"])).scalars():
                r.expires_at = r.created_at - timedelta(minutes=1)
            db.commit()
        assert api.post("/api/auth/activate", json={"token": tok, "newPassword": STRONG_PW}).status_code == 400


class TestAuthorizationMatrixAllSevenStates:
    """Automated enforcement verification of §8.3 across all 7 principal states."""

    def test_7_principal_states_endpoint_matrix(self, api, outbox):
        _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200

        # Provision synthetic accounts covering all remaining states
        with new_client(api) as unverified_c, new_client(api) as student_c, new_client(api) as teacher_c:
            register(unverified_c, email="m.unverified@example.test", name="Unverified", role="student")
            register(student_c, email="m.student@example.test", name="Student", role="student")
            with accounts_router.SessionLocal() as db:
                st_u = db.execute(select(User).where(User.email == "m.student@example.test")).scalar_one()
                tokens.mark_email_verified(db, st_u, method="test")
                db.commit()

            register(
                teacher_c,
                email="m.teacher@example.test",
                name="Teacher",
                role="teacher",
                teacher_code="MA-GIAO-VIEN-TEST",
            )
            with accounts_router.SessionLocal() as db:
                t_u = db.execute(select(User).where(User.email == "m.teacher@example.test")).scalar_one()
                tokens.mark_email_verified(db, t_u, method="test")
                db.commit()

            pa_user = api.post(
                "/api/admin/users",
                json={"displayName": "Pending Act", "email": "m.pending@example.test"},
            ).json()["user"]
            locked_user = api.post(
                "/api/admin/users",
                json={
                    "displayName": "Locked",
                    "email": "m.locked@example.test",
                    "password": STRONG_PW,
                    "status": "suspended",
                },
            ).json()["user"]

            # Guest client
            with new_client(api) as guest_c, new_client(api) as locked_c:
                assert guest_c.get("/api/auth/me").status_code == 200
                assert guest_c.get("/api/auth/me").json()["user"] is None
                assert guest_c.get("/api/history").status_code == 401
                assert guest_c.get("/api/admin/overview").status_code == 401
                assert guest_c.patch("/api/admin/notifications/teacher_req:1:1", json={"action": "mark_read"}).status_code == 401
                assert guest_c.post("/api/admin/users/1/send-activation").status_code == 401

                # Unverified student: allowed learning history & profile, cannot reach admin
                assert unverified_c.get("/api/history").status_code == 200
                assert unverified_c.patch("/api/auth/profile", json={"displayName": "Unv 2"}).status_code == 200
                assert unverified_c.post("/api/auth/verify-email/resend").status_code in (200, 429)
                assert unverified_c.get("/api/admin/overview").status_code == 403

                # Verified student & verified teacher: cannot reach admin
                assert student_c.get("/api/history").status_code == 200
                assert student_c.get("/api/admin/overview").status_code == 403
                assert teacher_c.get("/api/history").status_code == 200
                assert teacher_c.get("/api/admin/overview").status_code == 403

                # Admin: allowed admin endpoints
                assert api.get("/api/admin/overview").status_code == 200
                assert api.post("/api/admin/notifications/mark-all-read").status_code == 200

                # Locked account: blocked from login & quota check
                r_locked_login = locked_c.post(
                    "/api/auth/login",
                    json={"email": locked_user["email"], "password": STRONG_PW},
                )
                assert r_locked_login.status_code == 403

                # Pending activation: blocked from login & forgot-password & analyze gate
                assert (
                    locked_c.post(
                        "/api/auth/login",
                        json={"email": pa_user["email"], "password": "wrong"},
                    ).status_code
                    == 401
                )
                assert (
                    locked_c.post(
                        "/api/auth/forgot-password",
                        json={"email": pa_user["email"]},
                    ).status_code
                    == 200
                )
                assert len(outbox.of("password_reset")) == 0
                with accounts_router.SessionLocal() as db:
                    s_pa = service.new_session(db, user_id=pa_user["id"]).token
                    s_lk = service.new_session(db, user_id=locked_user["id"]).token
                    db.commit()
                    gate_pa = accounts_router.check_analyze_quota_and_maintenance(db, s_pa)
                    gate_lk = accounts_router.check_analyze_quota_and_maintenance(db, s_lk)
                assert gate_pa is not None and gate_pa[0] == 403
                assert gate_pa[1]["reason_code"] == "account_pending_activation"
                assert gate_lk is not None and gate_lk[0] == 403
                assert gate_lk[1]["reason_code"] == "account_suspended"

    def test_sole_admin_status_protection_and_unlock_preserves_pending_activation(self, api):
        admin_id = _make_admin()
        assert login(api, email="admin-closure@example.test").status_code == 200

        # Sole Admin cannot be moved to suspended, pending_activation, or pending_teacher
        for blocked_status in ("suspended", "pending_activation", "pending_teacher"):
            r = api.patch(f"/api/admin/users/{admin_id}", json={"status": blocked_status})
            assert r.status_code == 400
        # Admin session stays intact
        assert api.get("/api/admin/overview").status_code == 200

        # Imported account locked then unlocked (single or bulk) MUST stay pending_activation
        pa = api.post(
            "/api/admin/users",
            json={"displayName": "Chờ Kích Hoạt Lock", "email": "pa.lock.cycle@example.test"},
        ).json()["user"]
        assert pa["status"] == "pending_activation"
        assert pa["mustChangePassword"] is True

        assert api.patch(f"/api/admin/users/{pa['id']}", json={"isSuspended": True}).status_code == 200
        unlocked_single = api.patch(
            f"/api/admin/users/{pa['id']}", json={"isSuspended": False}
        )
        assert unlocked_single.status_code == 200
        assert unlocked_single.json()["user"]["status"] == "pending_activation"

        assert (
            api.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [pa["id"]]}).status_code
            == 200
        )
        assert (
            api.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [pa["id"]]}).status_code
            == 200
        )
        ov = api.get("/api/admin/overview").json()
        u_after = next(u for u in ov["users"] if u["id"] == pa["id"])
        assert u_after["status"] == "pending_activation"
