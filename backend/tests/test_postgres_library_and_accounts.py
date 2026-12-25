# -*- coding: utf-8 -*-
"""PostgreSQL 16.6 verification for Product Functional Completion (Workstreams B, C, D, F)."""

from __future__ import annotations

import re
import secrets
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.accounts import mailer, router as accounts_router, service, tokens as account_tokens
from app.persistence.classroom_models import User, UserAccountMeta
from tests.test_library_illustrations import _history_payload, _valid_scene
from tests.test_simulation_sharing import _sample_snapshot
from tests.test_simulation_sharing_postgres import (
    _register_and_login_cookies,
    pg_sharing_app,  # noqa: F401
)
from tests.test_postgres_integration import _alembic, pg_container  # noqa: F401

pytestmark = pytest.mark.postgres


def _register_user_with_pw(app, TestSession, *, email: str, name: str, role: str = "student") -> tuple[int, str, dict[str, str]]:
    pw = "PgPfc-" + secrets.token_hex(8)
    with TestClient(app) as client:
        reg = client.post("/api/auth/register", json={"email": email, "displayName": name, "password": pw})
        assert reg.status_code in (200, 201), reg.text
        with TestSession() as db:
            user = db.execute(select(User).where(User.email == email)).scalar_one()
            user.role = role
            meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == user.id)).scalar_one_or_none()
            if meta is None:
                db.add(UserAccountMeta(user_id=user.id, status="active"))
            else:
                meta.status = "active"
            account_tokens.mark_email_verified(db, user, method="test")
            db.commit()
            uid = int(user.id)
        login_res = client.post("/api/auth/login", json={"email": email, "password": pw})
        assert login_res.status_code == 200, login_res.text
        return uid, pw, {k: v for k, v in client.cookies.items()}


def test_pg16_library_illustrations_batch_and_idor(pg_sharing_app):
    app, TestSession, _engine = pg_sharing_app
    _owner_id, _pw1, owner_cookies = _register_user_with_pw(
        app, TestSession, email="pg.illus.owner@example.test", name="PG Illus Owner"
    )
    _other_id, _pw2, other_cookies = _register_user_with_pw(
        app, TestSession, email="pg.illus.other@example.test", name="PG Illus Other"
    )

    with TestClient(app) as owner:
        for k, v in owner_cookies.items():
            owner.cookies.set(k, v)
        assert owner.post(
            "/api/history",
            json=_history_payload("pg-hist-1", "Hình chóp PG16", scene3d=_valid_scene(apex_z="4")),
        ).status_code == 200
        saved_res = owner.post(
            "/api/library/saved",
            json={"sourceKind": "personal_history", "sourceRef": "pg-hist-1"},
        )
        assert saved_res.status_code == 201, saved_res.text
        saved_id = int(saved_res.json()["item"]["id"])

        batch = owner.post("/api/library/saved/illustrations", json={"savedIds": [saved_id]})
        assert batch.status_code == 200, batch.text
        items = batch.json()["items"]
        assert len(items) == 1
        assert items[0]["savedId"] == saved_id
        assert items[0]["scene3d"]["objects"]

    with TestClient(app) as other:
        for k, v in other_cookies.items():
            other.cookies.set(k, v)
        idor = other.post("/api/library/saved/illustrations", json={"savedIds": [saved_id]})
        assert idor.status_code == 200
        assert idor.json()["items"] == []


def test_pg16_account_recovery_for_update_concurrency_and_parity(pg_sharing_app, monkeypatch):
    app, TestSession, _engine = pg_sharing_app
    monkeypatch.setenv("EMAIL_PROVIDER", "resend")
    monkeypatch.setenv("EMAIL_ENABLED", "true")
    monkeypatch.setenv("RESEND_API_KEY", "re_dummy_pg")
    monkeypatch.setenv("EMAIL_FROM", "Axo <noreply@mail.hoclieu.tech>")
    monkeypatch.setenv("ALGOSIM_PUBLIC_APP_URL", "https://app.example.test")

    sent: list[mailer.OutgoingEmail] = []

    def _capture(msg: mailer.OutgoingEmail) -> mailer.SendResult:
        sent.append(msg)
        return mailer.SendResult("accepted", provider_id=f"pg-msg-{len(sent)}")

    mailer.set_email_transport(_capture)
    mailer.reset_volume_limits()
    try:
        email = "pg.recovery@example.test"
        _uid, old_pw, _cookies = _register_user_with_pw(app, TestSession, email=email, name="PG Recovery")

        with TestClient(app) as c:
            r_forgot = c.post("/api/auth/forgot-password", json={"email": email})
            assert r_forgot.status_code == 200, r_forgot.text
        reset_msgs = [m for m in sent if m.category == "password_reset"]
        assert len(reset_msgs) == 1
        m = re.search(r"\b(\d{6})\b", reset_msgs[0].text or reset_msgs[0].html)
        assert m is not None, f"OTP not found in email: {reset_msgs[0].text}"
        otp_code = m.group(1)

        def _verify_once():
            with TestClient(app) as c:
                r = c.post("/api/auth/verify-recovery-code", json={"email": email, "code": otp_code})
                return r.status_code, r.json()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: _verify_once(), range(2)))

        statuses = sorted(s for s, _ in results)
        assert statuses == [200, 400], f"Unexpected concurrent verify outcomes: {results}"
        ok_body = next(body for s, body in results if s == 200)
        fail_body = next(body for s, body in results if s == 400)
        grant = ok_body["resetToken"]
        assert grant

        # Parity check: unknown account vs exhausted wrong guesses must return identical 400 detail
        with TestClient(app) as c:
            r_unknown = c.post("/api/auth/verify-recovery-code", json={"email": "nobody@example.test", "code": "000000"})
            assert r_unknown.status_code == 400
            assert fail_body["detail"] == r_unknown.json()["detail"]

            # First consume the valid grant issued by the concurrent OTP winner before re-issuing forgot-password
            new_pw = "PgNewPass-" + secrets.token_hex(6) + "!"
            r_reset = c.post("/api/auth/reset-password", json={"token": grant, "newPassword": new_pw})
            assert r_reset.status_code == 200, r_reset.text

            r_old_login = c.post("/api/auth/login", json={"email": email, "password": old_pw})
            assert r_old_login.status_code == 401
            r_new_login = c.post("/api/auth/login", json={"email": email, "password": new_pw})
            assert r_new_login.status_code == 200

            # Clear cooldown window by backdating prior token created_at on PG16
            from datetime import timedelta
            from app.persistence.classroom_models import AuthToken
            with TestSession() as db:
                for row in db.execute(select(AuthToken)).scalars():
                    row.created_at = row.created_at - timedelta(minutes=5)
                db.commit()

            r_forgot2 = c.post("/api/auth/forgot-password", json={"email": email})
            assert r_forgot2.status_code == 200
            for _ in range(7):
                r_bad = c.post("/api/auth/verify-recovery-code", json={"email": email, "code": "999999"})
                assert r_bad.status_code == 400
                assert r_bad.json()["detail"] == r_unknown.json()["detail"]
    finally:
        mailer.set_email_transport(None)
        mailer.reset_volume_limits()


def test_pg16_admin_overview_db_probe_settings_and_user_quota(pg_sharing_app, monkeypatch):
    app, TestSession, _engine = pg_sharing_app
    admin_pw = "PgAdmin-" + secrets.token_hex(8) + "!"
    with TestSession() as db:
        service.upsert_or_rotate_admin_credentials(
            db, password=admin_pw, email="pg.admin@example.test", display_name="PG Admin", create_if_missing=True
        )
        db.commit()

    stu_id, _stu_pw, stu_cookies = _register_user_with_pw(
        app, TestSession, email="pg.stu.admin@example.test", name="PG Student"
    )
    # Seed 1 saved + 1 shared simulation for real DB count verification
    with TestClient(app) as stu:
        for k, v in stu_cookies.items():
            stu.cookies.set(k, v)
        assert stu.post("/api/history", json=_history_payload("pg-adm-h1", "Đề kiểm tra PG16")).status_code == 200
        assert stu.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "pg-adm-h1"}).status_code == 201
        assert stu.post(
            "/api/shares",
            json={
                "sourceKey": "hist:pg-adm-h1",
                "sourceHistoryKey": "pg-adm-h1",
                "snapshot": _sample_snapshot(
                    title="PG Share",
                    problemStatement="Cho hình chóp S.ABC",
                    simulationId="generic.semantic_program",
                    scene3d=_valid_scene(),
                ),
            },
        ).status_code in (200, 201)

    with TestClient(app) as adm:
        r_login = adm.post("/api/auth/login", json={"email": "pg.admin@example.test", "password": admin_pw})
        assert r_login.status_code == 200, r_login.text

        ov = adm.get("/api/admin/overview")
        assert ov.status_code == 200, ov.text
        stats = ov.json()["stats"]
        assert stats["dbConnected"] is True
        assert isinstance(stats["dbLatencyMs"], (int, float)) and stats["dbLatencyMs"] >= 0
        assert stats["alembicRevision"] == "d3f8b2a1c6e4"
        assert stats["alembicHead"] == "d3f8b2a1c6e4"
        assert stats["alembicUpToDate"] is True
        assert stats["databaseDialect"] == "postgresql"
        assert stats["dbPoolSupported"] is True
        assert isinstance(stats["dbPool"], dict)
        assert {"size", "checkedOut", "overflow"} <= set(stats["dbPool"].keys())
        from app.persistence.library_models import SavedSimulation
        from app.persistence.sharing_models import SharedSimulation
        with TestSession() as db:
            expected_saved = db.query(SavedSimulation).count()
            expected_shared = db.query(SharedSimulation).count()
        assert stats["totalSavedSimulations"] == expected_saved and expected_saved >= 1
        assert stats["totalSharedSimulations"] == expected_shared and expected_shared >= 1
        assert stats["totalActiveSessions"] >= 2
        assert set(stats["emailReadiness"].keys()) == {
            "enabled",
            "senderDomain",
            "available",
            "issues",
            "provider",
        }
        assert "warnings" in stats["emailDiagnostics"]

        # Persist settings cleanly
        put_res = adm.put(
            "/api/admin/settings",
            json={
                "studentDailyLimit": 18,
                "teacherDailyLimit": 88,
                "guestTrialLimit": 6,
                "allowNewRegistrations": False,
                "maintenanceMode": True,
            },
        )
        assert put_res.status_code == 200, put_res.text
        saved = put_res.json()["settings"]
        assert saved["guestTrialLimit"] == 6
        assert saved["allowNewRegistrations"] is False
        assert saved["maintenanceMode"] is True
        assert adm.get("/api/health").json()["maintenanceMode"] is True

        # Reject invalid bonusQuotaToday / dailyLimit cleanly (422)
        assert adm.patch(f"/api/admin/users/{stu_id}", json={"bonusQuotaToday": -2}).status_code == 422

        # Inline user profile & bonusQuotaToday update
        patch_res = adm.patch(
            f"/api/admin/users/{stu_id}",
            json={
                "displayName": "PG Student Edited",
                "school": "THPT PG16",
                "adminNote": "Verified on PostgreSQL 16",
                "dailyLimit": 25,
                "bonusQuotaToday": 4,
            },
        )
        assert patch_res.status_code == 200, patch_res.text
        user_pub = patch_res.json()["user"]
        assert user_pub["displayName"] == "PG Student Edited"
        assert user_pub["school"] == "THPT PG16"
        assert user_pub["adminNote"] == "Verified on PostgreSQL 16"
        assert user_pub["bonusQuotaToday"] == 4

        # Enforce allowNewRegistrations=False & maintenanceMode=True on public/student traffic while Admin remains accessible
        with TestClient(app) as anon:
            r_closed = anon.post(
                "/api/auth/register",
                json={"email": "blocked.pg@example.test", "displayName": "Blocked", "password": "PgBlocked123!"},
            )
            assert r_closed.status_code == 403
            r_stu_maint = anon.post("/api/auth/login", json={"email": "pg.stu.admin@example.test", "password": _stu_pw})
            assert r_stu_maint.status_code == 503

        assert (
            adm.put(
                "/api/admin/settings",
                json={"allowNewRegistrations": True, "maintenanceMode": False},
            ).status_code
            == 200
        )


def test_pg16_account_deletion_retired_classroom_fks_and_rollback_safety(pg_sharing_app, monkeypatch):
    """Real PostgreSQL 16.6 (alembic upgrade head): deleting student/teacher/bulk with rows in the
    5 retained retired Classroom tables (ON DELETE NO ACTION) must succeed atomically without touching
    other users' active v1.0.0 data or classrooms, and rollback must preserve DB + in-memory step-edit state."""
    import threading
    from sqlalchemy import text
    from sqlalchemy.exc import IntegrityError
    from app.persistence.classroom_models import AnalysisUsageLedger, LearningHistoryEntry
    from app.persistence.library_models import SavedSimulation
    from app.persistence.sharing_models import SharedSimulation
    from app.persistence.step_edit_models import StepEditSessionRecord
    from app.simulation import step_edit_router

    app, TestSession, _engine = pg_sharing_app
    admin_pw = "PgDelAdmin-" + secrets.token_hex(8) + "!"
    with TestSession() as db:
        service.upsert_or_rotate_admin_credentials(
            db, password=admin_pw, email="pg.del.admin@example.test", display_name="PG Del Admin", create_if_missing=True
        )
        db.commit()

    ta_id, _, _ = _register_user_with_pw(app, TestSession, email="pg.del.ta@example.test", name="PG TA", role="teacher")
    tb_id, _, _ = _register_user_with_pw(app, TestSession, email="pg.del.tb@example.test", name="PG TB", role="teacher")
    s1_id, _, _ = _register_user_with_pw(app, TestSession, email="pg.del.s1@example.test", name="PG S1", role="student")
    s2_id, _, _ = _register_user_with_pw(app, TestSession, email="pg.del.s2@example.test", name="PG S2", role="student")
    b1_id, _, _ = _register_user_with_pw(app, TestSession, email="pg.del.b1@example.test", name="PG B1", role="teacher")
    b2_id, _, _ = _register_user_with_pw(app, TestSession, email="pg.del.b2@example.test", name="PG B2", role="student")

    with TestSession() as db:
        c_ta = db.execute(
            text(
                "INSERT INTO classrooms (teacher_id, name, join_code, code_active, archived, created_at) "
                "VALUES (:t, 'PG 12A', 'PG12AA', true, false, NOW()) RETURNING id"
            ),
            {"t": ta_id},
        ).scalar_one()
        c_tb = db.execute(
            text(
                "INSERT INTO classrooms (teacher_id, name, join_code, code_active, archived, created_at) "
                "VALUES (:t, 'PG 12B', 'PG12BB', true, false, NOW()) RETURNING id"
            ),
            {"t": tb_id},
        ).scalar_one()
        c_b1 = db.execute(
            text(
                "INSERT INTO classrooms (teacher_id, name, join_code, code_active, archived, created_at) "
                "VALUES (:t, 'PG 11C', 'PG11CC', true, false, NOW()) RETURNING id"
            ),
            {"t": b1_id},
        ).scalar_one()

        db.execute(
            text(
                "INSERT INTO class_memberships (classroom_id, student_id, joined_at) VALUES "
                "(:ca, :s1, NOW()), (:ca, :s2, NOW()), (:cb, :s2, NOW()), (:cc, :b2, NOW())"
            ),
            {"ca": c_ta, "cb": c_tb, "cc": c_b1, "s1": s1_id, "s2": s2_id, "b2": b2_id},
        )
        a_ta = db.execute(
            text(
                "INSERT INTO assignments (classroom_id, created_by, title, instruction, simulation_id, envelope_json, closed, created_at) "
                "VALUES (:c, :u, 'PG A', 'Lam', 'geo', '{}', false, NOW()) RETURNING id"
            ),
            {"c": c_ta, "u": ta_id},
        ).scalar_one()
        a_tb = db.execute(
            text(
                "INSERT INTO assignments (classroom_id, created_by, title, instruction, simulation_id, envelope_json, closed, created_at) "
                "VALUES (:c, :u, 'PG B', 'Lam', 'geo', '{}', false, NOW()) RETURNING id"
            ),
            {"c": c_tb, "u": tb_id},
        ).scalar_one()
        a_cross = db.execute(
            text(
                "INSERT INTO assignments (classroom_id, created_by, title, instruction, simulation_id, envelope_json, closed, created_at) "
                "VALUES (:c, :u, 'PG Cross', 'Lam', 'geo', '{}', false, NOW()) RETURNING id"
            ),
            {"c": c_tb, "u": ta_id},
        ).scalar_one()
        a_b1 = db.execute(
            text(
                "INSERT INTO assignments (classroom_id, created_by, title, instruction, simulation_id, envelope_json, closed, created_at) "
                "VALUES (:c, :u, 'PG B1', 'Lam', 'geo', '{}', false, NOW()) RETURNING id"
            ),
            {"c": c_b1, "u": b1_id},
        ).scalar_one()

        db.execute(
            text(
                "INSERT INTO practice_sessions (assignment_id, student_id, simulation_id, cursor, step_count, explore_open, "
                "challenge_open, action_count, commitment_count, completed, started_at, updated_at, help_requested) VALUES "
                "(:aa, :s1, 'geo', 0, 1, false, false, 0, 0, false, NOW(), NOW(), false), "
                "(:aa, :s2, 'geo', 0, 1, false, false, 0, 0, false, NOW(), NOW(), false), "
                "(:ab, :s2, 'geo', 0, 1, false, false, 0, 0, false, NOW(), NOW(), false), "
                "(:ac, :s2, 'geo', 0, 1, false, false, 0, 0, false, NOW(), NOW(), false), "
                "(:ad, :b2, 'geo', 0, 1, false, false, 0, 0, false, NOW(), NOW(), false)"
            ),
            {"aa": a_ta, "ab": a_tb, "ac": a_cross, "ad": a_b1, "s1": s1_id, "s2": s2_id, "b2": b2_id},
        )
        db.execute(
            text(
                "INSERT INTO classroom_sessions (classroom_id, teacher_id, round_id, cmd_id, mode, assignment_id, "
                "simulation_id, current_step, isolated_ids, exploded_groups, sync_cmd_id, active, started_at, updated_at) VALUES "
                "(:ca, :ta, 'r1', 1, 'live', :aa, 'geo', 0, '[]', '[]', 1, false, NOW(), NOW()), "
                "(:cb, :tb, 'r2', 1, 'live', :ac, 'geo', 0, '[]', '[]', 1, false, NOW(), NOW()), "
                "(:cc, :b1, 'r3', 1, 'live', :ad, 'geo', 0, '[]', '[]', 1, false, NOW(), NOW())"
            ),
            {"ca": c_ta, "cb": c_tb, "cc": c_b1, "ta": ta_id, "tb": tb_id, "b1": b1_id, "aa": a_ta, "ac": a_cross, "ad": a_b1},
        )
        for keep_uid, tag in ((s2_id, "s2"), (tb_id, "tb")):
            db.add(LearningHistoryEntry(user_id=keep_uid, history_key=f"pg-del-{tag}", title=f"Keep {tag}", simulation_id="geo", envelope_json="{}"))
            db.add(SavedSimulation(user_id=keep_uid, source_kind="public_sample", source_ref="chop-thiet-dien-ba-diem", title_snapshot=f"Saved {tag}", simulation_id="geo"))
            db.add(SharedSimulation(share_id=f"pg-sh-{tag}-{secrets.token_hex(4)}", owner_user_id=keep_uid, source_key=f"sample:pg-{tag}", title=f"Share {tag}", snapshot_json="{}", snapshot_sha256="0" * 64))
            db.add(StepEditSessionRecord(owner_scope=f"user:{keep_uid}", session_id=f"pg-ses-{tag}", problem_key="pk"))
            db.add(AnalysisUsageLedger(scope=f"user:{keep_uid}", attempt_key=f"pg-att-{tag}", state="charged", usage_date="2026-12-25"))
        db.commit()

    ta_scope = f"user:{ta_id}"
    try:
        with TestClient(app) as adm:
            assert adm.post("/api/auth/login", json={"email": "pg.del.admin@example.test", "password": admin_pw}).status_code == 200

            # 1. Rollback safety on PG16: simulated IntegrityError rolls back all 5 classroom tables + preserves RAM step-edit state
            with step_edit_router._SESSION_LOCKS_GUARD:
                step_edit_router._SESSION_LOCKS[(ta_scope, "pg-s1")] = threading.RLock()
                step_edit_router._LATEST_CLIENT_SEQ[(ta_scope, "pg-s1")] = 9
            orig_del = accounts_router._delete_user_records

            def _del_then_fail(db, u):
                res = orig_del(db, u)
                raise IntegrityError("DELETE FROM users", {}, Exception("pg_simulated_fail"))

            monkeypatch.setattr(accounts_router, "_delete_user_records", _del_then_fail)
            assert adm.delete(f"/api/admin/users/{ta_id}").status_code == 409
            assert (ta_scope, "pg-s1") in step_edit_router._SESSION_LOCKS
            with TestSession() as db:
                assert db.get(User, ta_id) is not None
                assert db.execute(text("SELECT COUNT(*) FROM classrooms WHERE id = :c"), {"c": c_ta}).scalar_one() == 1
                assert db.execute(text("SELECT COUNT(*) FROM assignments WHERE id = :a"), {"a": a_cross}).scalar_one() == 1

            monkeypatch.setattr(accounts_router, "_delete_user_records", orig_del)

            # 2. Student delete on PG16
            r_s1 = adm.delete(f"/api/admin/users/{s1_id}")
            assert r_s1.status_code == 200, r_s1.text
            with TestSession() as db:
                assert db.get(User, s1_id) is None
                assert db.execute(text("SELECT COUNT(*) FROM class_memberships WHERE student_id = :u"), {"u": s1_id}).scalar_one() == 0
                assert db.execute(text("SELECT COUNT(*) FROM practice_sessions WHERE student_id = :u"), {"u": s1_id}).scalar_one() == 0

            # 3. Teacher A delete on PG16 (including cross-teacher assignment edge) + post-commit RAM purge
            r_ta = adm.delete(f"/api/admin/users/{ta_id}")
            assert r_ta.status_code == 200, r_ta.text
            assert (ta_scope, "pg-s1") not in step_edit_router._SESSION_LOCKS
            assert (ta_scope, "pg-s1") not in step_edit_router._LATEST_CLIENT_SEQ
            with TestSession() as db:
                assert db.get(User, ta_id) is None
                assert db.execute(text("SELECT COUNT(*) FROM classrooms WHERE id = :c"), {"c": c_ta}).scalar_one() == 0
                assert db.execute(text("SELECT COUNT(*) FROM assignments WHERE id IN (:a1, :a2)"), {"a1": a_ta, "a2": a_cross}).scalar_one() == 0
                # Teacher B's classroom, own assignment, and s2/tb active v1.0.0 data MUST survive 100%!
                assert db.execute(text("SELECT COUNT(*) FROM classrooms WHERE id = :c"), {"c": c_tb}).scalar_one() == 1
                assert db.execute(text("SELECT COUNT(*) FROM assignments WHERE id = :a"), {"a": a_tb}).scalar_one() == 1
                assert db.execute(text("SELECT COUNT(*) FROM practice_sessions WHERE assignment_id = :a AND student_id = :s"), {"a": a_tb, "s": s2_id}).scalar_one() == 1
                for keep_uid in (s2_id, tb_id):
                    assert db.get(User, keep_uid) is not None
                    assert db.execute(select(LearningHistoryEntry).where(LearningHistoryEntry.user_id == keep_uid)).scalars().all()
                    assert db.execute(select(SavedSimulation).where(SavedSimulation.user_id == keep_uid)).scalars().all()
                    assert db.execute(select(SharedSimulation).where(SharedSimulation.owner_user_id == keep_uid)).scalars().all()
                    assert db.execute(select(StepEditSessionRecord).where(StepEditSessionRecord.owner_scope == f"user:{keep_uid}")).scalars().all()
                    assert db.execute(select(AnalysisUsageLedger).where(AnalysisUsageLedger.scope == f"user:{keep_uid}")).scalars().all()

            # 4. Bulk delete on PG16 with retired classroom rows
            r_bulk = adm.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [b1_id, b2_id]})
            assert r_bulk.status_code == 200, r_bulk.text
            with TestSession() as db:
                assert db.get(User, b1_id) is None and db.get(User, b2_id) is None
                assert db.execute(text("SELECT COUNT(*) FROM classrooms WHERE id = :c"), {"c": c_b1}).scalar_one() == 0
    finally:
        step_edit_router.purge_owner_in_memory_state(ta_scope)
