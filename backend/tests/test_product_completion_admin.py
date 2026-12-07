# -*- coding: utf-8 -*-
"""Workstream C & D tests: grounded Admin CSDL/OCR/emailReadiness overview, settings & profile edits."""

from __future__ import annotations

from app.accounts import mailer, service
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401
from app.accounts import router as accounts_router


def _make_admin(email: str = "admin-c@example.test") -> None:
    with accounts_router.SessionLocal() as db:
        service.upsert_or_rotate_admin_credentials(
            db, password=TEST_PASSWORD, email=email, display_name="Admin C", create_if_missing=True
        )
        db.commit()


def test_admin_overview_reports_grounded_db_probe_ocr_and_email_diagnostics(api, monkeypatch):
    _make_admin()
    mailer.set_email_transport(None)
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("EMAIL_ENABLED", "false")
    monkeypatch.delenv("LOCAL_OCR_PYTHON", raising=False)

    adm = new_client(api)
    assert login(adm, email="admin-c@example.test", password=TEST_PASSWORD).status_code == 200
    ov = adm.get("/api/admin/overview")
    assert ov.status_code == 200
    stats = ov.json()["stats"]
    assert stats["dbConnected"] is True
    assert isinstance(stats["dbLatencyMs"], (int, float))
    assert stats["dbLatencyMs"] >= 0
    assert stats["databaseDialect"] == "sqlite"
    assert stats["dbPoolSupported"] is False
    assert stats["dbPool"] is None
    assert "alembicHead" in stats
    assert "alembicUpToDate" in stats
    assert stats["localOcrAvailable"] is False
    assert stats["localOcrStatus"] == "not_configured"
    assert "totalSavedSimulations" in stats and isinstance(stats["totalSavedSimulations"], int)
    assert "totalSharedSimulations" in stats and isinstance(stats["totalSharedSimulations"], int)
    assert "totalActiveSessions" in stats and stats["totalActiveSessions"] >= 1
    assert "warnings" in stats["emailDiagnostics"]
    assert "EMAIL_DISABLED" in stats["emailReadiness"]["issues"]
    import re
    raw_text = ov.text
    assert ":///" not in raw_text and "RESEND_API_KEY=" not in raw_text and not re.search(r"\bre_[A-Za-z0-9_]{16,}", raw_text) and TEST_PASSWORD not in raw_text


def test_admin_settings_and_user_profile_and_bonus_quota_round_trip(api):
    _make_admin("admin-cfg@example.test")
    stu = new_client(api)
    assert register(stu, email="stu-c@example.test", name="Student C").status_code == 200
    stu_id = stu.get("/api/auth/me").json()["user"]["id"]

    adm = new_client(api)
    assert login(adm, email="admin-cfg@example.test", password=TEST_PASSWORD).status_code == 200

    # Save extended settings: guestTrialLimit, allowNewRegistrations, maintenanceMode
    put_res = adm.put(
        "/api/admin/settings",
        json={
            "studentDailyLimit": 22,
            "teacherDailyLimit": 95,
            "guestTrialLimit": 7,
            "allowNewRegistrations": False,
            "maintenanceMode": True,
        },
    )
    assert put_res.status_code == 200
    saved = put_res.json()["settings"]
    assert saved["guestTrialLimit"] == 7
    assert saved["allowNewRegistrations"] is False
    assert saved["maintenanceMode"] is True

    # Edit displayName, school, adminNote & bonusQuotaToday
    patch_res = adm.patch(
        f"/api/admin/users/{stu_id}",
        json={
            "displayName": "Student C Updated",
            "school": "THPT Chuyên KHTN",
            "adminNote": "Ghi chú từ Admin",
            "dailyLimit": 30,
            "bonusQuotaToday": 5,
        },
    )
    assert patch_res.status_code == 200
    u_pub = patch_res.json()["user"]
    assert u_pub["displayName"] == "Student C Updated"
    assert u_pub["school"] == "THPT Chuyên KHTN"
    assert u_pub["adminNote"] == "Ghi chú từ Admin"
    assert u_pub["dailyLimit"] == 30
    assert u_pub["bonusQuotaToday"] == 5

    # Turn off maintenanceMode so test cleanup/other flows aren't affected
    assert (
        adm.put(
            "/api/admin/settings",
            json={"allowNewRegistrations": True, "maintenanceMode": False},
        ).status_code
        == 200
    )


def test_admin_overview_returns_null_counts_when_db_probe_fails(api, monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError

    _make_admin("admin-probe-err@example.test")
    adm = new_client(api)
    assert login(adm, email="admin-probe-err@example.test", password=TEST_PASSWORD).status_code == 200

    orig_execute = accounts_router.SessionLocal

    def _boom_overview():
        caller_db = orig_execute()
        real_exec = caller_db.execute

        def _exec(stmt, *a, **kw):
            if "SELECT 1" in str(stmt):
                raise SQLAlchemyError("simulated probe outage")
            return real_exec(stmt, *a, **kw)

        monkeypatch.setattr(caller_db, "execute", _exec)
        return caller_db

    # Patch text("SELECT 1") detection cleanly via Session.execute wrapper
    from sqlalchemy.orm import Session
    orig_session_exec = Session.execute

    def _wrapped_exec(self, statement, *a, **kw):
        if getattr(statement, "text", None) == "SELECT 1":
            raise SQLAlchemyError("simulated probe outage")
        return orig_session_exec(self, statement, *a, **kw)

    monkeypatch.setattr(Session, "execute", _wrapped_exec)
    ov = adm.get("/api/admin/overview")
    assert ov.status_code == 200
    stats = ov.json()["stats"]
    assert stats["dbConnected"] is False
    assert stats["dbLatencyMs"] is None
    assert stats["cachedProblems"] is None
    assert stats["totalSavedSimulations"] is None
    assert stats["totalSharedSimulations"] is None
    assert stats["totalActiveSessions"] is None
    assert stats["totalHistoryEntries"] is None


def test_admin_maintenance_and_registration_enforcement_end_to_end(api):
    from concurrent.futures import ThreadPoolExecutor

    _make_admin("admin-enf@example.test")
    stu = new_client(api)
    assert register(stu, email="stu-enf@example.test", name="Student Enforce").status_code == 200

    adm = new_client(api)
    assert login(adm, email="admin-enf@example.test", password=TEST_PASSWORD).status_code == 200

    # Unauthorized non-admin cannot read or mutate admin settings
    assert stu.put("/api/admin/settings", json={"maintenanceMode": True}).status_code == 403
    assert stu.get("/api/admin/overview").status_code == 403

    # 1. Disable registrations only -> public & concurrent registration return 403, Admin create user still 200
    assert adm.put("/api/admin/settings", json={"allowNewRegistrations": False, "maintenanceMode": False}).status_code == 200
    assert adm.get("/api/health").json()["allowNewRegistrations"] is False

    def _try_reg(idx: int) -> int:
        c = new_client(api)
        return register(c, email=f"blocked-{idx}@example.test", name=f"Blocked {idx}").status_code

    with ThreadPoolExecutor(max_workers=4) as ex:
        assert list(ex.map(_try_reg, range(4))) == [403, 403, 403, 403]

    created_by_admin = adm.post(
        "/api/admin/users",
        json={"email": "admin-created-reg-off@example.test", "displayName": "Admin Created", "role": "student"},
    )
    assert created_by_admin.status_code == 200

    # 2. Enable maintenanceMode -> health & /auth/me report maintenanceMode=True, non-admin login/register/analyze blocked 503
    assert adm.put("/api/admin/settings", json={"maintenanceMode": True}).status_code == 200
    assert adm.get("/api/health").json()["maintenanceMode"] is True
    assert stu.get("/api/auth/me").json()["maintenanceMode"] is True
    assert stu.post("/api/analyze", json={"input": {"type": "text", "content": "Cho hình chóp S.ABCD"}}).status_code == 503
    stu_fresh = new_client(api)
    assert login(stu_fresh, email="stu-enf@example.test", password=TEST_PASSWORD).status_code == 503
    # Admin itself stays unblocked and can recover the system
    adm_fresh = new_client(api)
    assert login(adm_fresh, email="admin-enf@example.test", password=TEST_PASSWORD).status_code == 200
    assert adm_fresh.get("/api/admin/overview").status_code == 200
    assert adm_fresh.put("/api/admin/settings", json={"allowNewRegistrations": True, "maintenanceMode": False}).status_code == 200
    assert stu.get("/api/auth/me").json()["maintenanceMode"] is False
    assert login(stu_fresh, email="stu-enf@example.test", password=TEST_PASSWORD).status_code == 200
    assert register(new_client(api), email="reopened-reg@example.test", name="Reopened").status_code == 200


def test_admin_bonus_quota_validation_utc_rollover_and_limit_enforcement(api, monkeypatch):
    _make_admin("admin-quota@example.test")
    stu = new_client(api)
    assert register(stu, email="stu-quota@example.test", name="Quota Student").status_code == 200
    stu_id = stu.get("/api/auth/me").json()["user"]["id"]
    sess_cookie = stu.cookies.get("algosim_session") or ""

    adm = new_client(api)
    assert login(adm, email="admin-quota@example.test", password=TEST_PASSWORD).status_code == 200

    # Invalid values rejected 422
    assert adm.patch(f"/api/admin/users/{stu_id}", json={"bonusQuotaToday": -1}).status_code == 422
    assert adm.patch(f"/api/admin/users/{stu_id}", json={"bonusQuotaToday": 999}).status_code == 422
    assert adm.patch(f"/api/admin/users/{stu_id}", json={"bonusQuotaToday": True}).status_code == 422
    assert adm.patch(f"/api/admin/users/{stu_id}", json={"dailyLimit": 0}).status_code == 422
    assert stu.patch(f"/api/admin/users/{stu_id}", json={"bonusQuotaToday": 5}).status_code == 403

    # Set dailyLimit = 2, bonusQuotaToday = 1 -> effective quota = 3
    monkeypatch.setattr(accounts_router, "_utc_today_str", lambda now_dt=None: "2026-12-06")
    assert adm.patch(f"/api/admin/users/{stu_id}", json={"dailyLimit": 2, "bonusQuotaToday": 1}).status_code == 200

    for idx in range(3):
        res = accounts_router.reserve_analysis_usage(sess_cookie, f"k-{idx}")
        assert not isinstance(res, tuple)
    over = accounts_router.reserve_analysis_usage(sess_cookie, "k-over")
    assert isinstance(over, tuple) and over[0] == 429

    # Rollover UTC date -> resets used_today and bonus_quota_today so limit returns to 2
    monkeypatch.setattr(accounts_router, "_utc_today_str", lambda now_dt=None: "2026-12-07")
    for idx in range(2):
        res = accounts_router.reserve_analysis_usage(sess_cookie, f"next-{idx}")
        assert not isinstance(res, tuple)
    over_next = accounts_router.reserve_analysis_usage(sess_cookie, "next-over")
    assert isinstance(over_next, tuple) and over_next[0] == 429
