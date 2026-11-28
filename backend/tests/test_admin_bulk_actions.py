# -*- coding: utf-8 -*-
"""Kiểm thử bảo mật, RBAC, tính nguyên tử và nhật ký quản trị cho thao tác hàng loạt Admin."""

from __future__ import annotations

import pytest

from app.accounts import router as accounts_router
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401


@pytest.fixture(autouse=True)
def _reset_bulk_state():
    accounts_router._ADMIN_AUDIT_LOGS.clear()
    accounts_router._USER_EXTRA_META.clear()
    yield
    accounts_router._ADMIN_AUDIT_LOGS.clear()
    accounts_router._USER_EXTRA_META.clear()


def _setup_admin(api_root):
    from app.accounts import service as accounts_service

    with accounts_router.SessionLocal() as db:
        admin_u, _, _ = accounts_service.upsert_or_rotate_admin_credentials(
            db,
            password=TEST_PASSWORD,
            email="admin-bulk@example.test",
            display_name="Quản trị Bulk",
            create_if_missing=True,
        )
        admin_id = admin_u.id
        db.commit()
    c_admin = new_client(api_root)
    r = login(c_admin, email="admin-bulk@example.test", password=TEST_PASSWORD)
    assert r.status_code == 200
    return c_admin, admin_id


def _create_member(c_admin, *, email: str, name: str, role: str = "student", status: str = "active") -> int:
    r = c_admin.post(
        "/api/admin/users",
        json={"email": email, "displayName": name, "role": role, "status": status, "password": TEST_PASSWORD},
    )
    assert r.status_code == 200, r.text
    return int(r.json()["user"]["id"])


class TestAdminBulkSecurityAndRBAC:
    def test_guest_student_and_teacher_are_rejected(self, api):
        c_admin, _ = _setup_admin(api)
        u1 = _create_member(c_admin, email="s1@example.test", name="HS 1")
        _create_member(c_admin, email="t1@example.test", name="GV 1", role="teacher", status="verified")

        c_guest = new_client(api)
        assert c_guest.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [u1]}).status_code == 401
        assert c_guest.get(f"/api/admin/export/users?ids={u1}").status_code == 401

        c_student = new_client(api)
        assert login(c_student, email="s1@example.test", password=TEST_PASSWORD).status_code == 200
        assert c_student.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [u1]}).status_code == 403
        assert c_student.get(f"/api/admin/export/users?ids={u1}").status_code == 403

        c_teacher = new_client(api)
        assert login(c_teacher, email="t1@example.test", password=TEST_PASSWORD).status_code == 200
        assert c_teacher.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [u1]}).status_code == 403
        assert c_teacher.get(f"/api/admin/export/users?ids={u1}").status_code == 403

    def test_validation_guards_empty_invalid_missing_over_batch_and_unsupported(self, api):
        c_admin, admin_id = _setup_admin(api)
        u1 = _create_member(c_admin, email="v1@example.test", name="HS V1")

        # Empty target list
        assert c_admin.post("/api/admin/users/bulk", json={"action": "lock", "userIds": []}).status_code == 400
        # Negative / zero IDs
        assert c_admin.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [0]}).status_code == 400
        assert c_admin.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [-5]}).status_code == 400
        # Unsupported action
        assert c_admin.post("/api/admin/users/bulk", json={"action": "promote_admin", "userIds": [u1]}).status_code == 422
        # Over batch limit (> 50 unique IDs)
        too_many = list(range(1, 55))
        assert c_admin.post("/api/admin/users/bulk", json={"action": "lock", "userIds": too_many}).status_code == 400
        # Missing dailyLimit for set_quota
        assert c_admin.post("/api/admin/users/bulk", json={"action": "set_quota", "userIds": [u1]}).status_code == 400
        # Out-of-bounds dailyLimit
        assert c_admin.post("/api/admin/users/bulk", json={"action": "set_quota", "userIds": [u1], "dailyLimit": 0}).status_code == 422
        # Nonexistent ID aborts whole batch atomically (u1 remains untouched)
        r_missing = c_admin.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [u1, 999999]})
        assert r_missing.status_code == 404
        # Protected Admin ID in batch aborts whole batch atomically (u1 remains untouched!)
        r_prot = c_admin.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [u1, admin_id]})
        assert r_prot.status_code == 400

        users_now = {u["id"]: u for u in c_admin.get("/api/admin/overview").json()["users"]}
        assert u1 in users_now
        assert admin_id in users_now


class TestAdminBulkOperationsAndAudit:
    def test_mixed_eligibility_lock_unlock_dedup_and_session_revocation(self, api):
        c_admin, _ = _setup_admin(api)
        u_act1 = _create_member(c_admin, email="a1@example.test", name="Active 1", status="active")
        u_act2 = _create_member(c_admin, email="a2@example.test", name="Active 2", status="active")
        u_lck1 = _create_member(c_admin, email="l1@example.test", name="Locked 1", status="suspended")

        # Active user logs in before bulk lock
        c_u1 = new_client(api)
        assert login(c_u1, email="a1@example.test", password=TEST_PASSWORD).status_code == 200
        assert c_u1.get("/api/auth/me").json()["user"]["email"] == "a1@example.test"

        # Mixed selection + duplicate IDs: 2 active + 1 already locked
        r_lock = c_admin.post(
            "/api/admin/users/bulk",
            json={"action": "lock", "userIds": [u_act1, u_act1, u_act2, u_lck1]},
        )
        assert r_lock.status_code == 200, r_lock.text
        body = r_lock.json()
        assert body["requestedCount"] == 3
        assert body["processedCount"] == 2
        assert body["skippedCount"] == 1
        assert set(body["processedIds"]) == {u_act1, u_act2}
        assert body["skippedIds"] == [u_lck1]

        # Session of locked user revoked immediately
        assert c_u1.get("/api/auth/me").json()["user"] is None

        # Locking all-already-locked fails cleanly with 400
        assert c_admin.post("/api/admin/users/bulk", json={"action": "lock", "userIds": [u_act1, u_lck1]}).status_code == 400

        # Unlock mixed: 2 locked + 1 unlocked (after unlocking u_act1 individually or in batch)
        r_unlock1 = c_admin.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [u_act1]})
        assert r_unlock1.status_code == 200
        r_unlock_mix = c_admin.post("/api/admin/users/bulk", json={"action": "unlock", "userIds": [u_act1, u_act2, u_lck1]})
        assert r_unlock_mix.status_code == 200
        ub = r_unlock_mix.json()
        assert ub["processedCount"] == 2
        assert ub["skippedCount"] == 1
        assert ub["skippedIds"] == [u_act1]

    def test_bulk_set_quota_delete_selected_csv_and_audit_logs(self, api):
        c_admin, _ = _setup_admin(api)
        u1 = _create_member(c_admin, email="q1@example.test", name="Quota 1")
        u2 = _create_member(c_admin, email="q2@example.test", name="Quota 2", role="teacher", status="verified")
        u3 = _create_member(c_admin, email="q3@example.test", name="Keep 3")

        # Bulk set_quota
        r_q = c_admin.post(
            "/api/admin/users/bulk",
            json={"action": "set_quota", "userIds": [u1, u2], "dailyLimit": 42},
        )
        assert r_q.status_code == 200, r_q.text
        assert r_q.json()["processedCount"] == 2

        ov = c_admin.get("/api/admin/overview").json()
        u_map = {u["id"]: u for u in ov["users"]}
        assert u_map[u1]["dailyLimit"] == 42
        assert u_map[u1]["customDailyLimit"] == 42
        assert u_map[u2]["dailyLimit"] == 42
        assert u_map[u3]["customDailyLimit"] is None
        assert ov["stats"]["quotaEnforcement"]["dailyRequestsEnforced"] is True
        assert ov["stats"]["quotaEnforcement"]["monthlyBudgetEnforced"] is False

        # Export selected CSV
        r_csv = c_admin.get(f"/api/admin/export/users?ids={u1},{u2}")
        assert r_csv.status_code == 200
        assert "text/csv" in r_csv.headers.get("content-type", "")
        csv_text = r_csv.text
        assert "q1@example.test" in csv_text
        assert "q2@example.test" in csv_text
        assert "q3@example.test" not in csv_text
        # Invalid CSV ids rejected
        assert c_admin.get("/api/admin/export/users?ids=abc").status_code == 400

        # Bulk delete u1, u2 (u3 stays)
        r_del = c_admin.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [u1, u2]})
        assert r_del.status_code == 200, r_del.text
        assert r_del.json()["processedCount"] == 2

        ov_after = c_admin.get("/api/admin/overview").json()
        ids_after = {u["id"] for u in ov_after["users"]}
        assert u1 not in ids_after
        assert u2 not in ids_after
        assert u3 in ids_after

        actions = [log["action"] for log in ov_after["auditLogs"]]
        assert "Điều chỉnh hạn mức hàng loạt" in actions
        assert "Xuất danh sách tài khoản đã chọn" in actions
        assert "Xóa hàng loạt" in actions


class TestAdminStabilizationQuotaSettingsAndRollback:
    def test_custom_quota_override_semantics_and_reset_to_default(self, api):
        c_admin, _ = _setup_admin(api)
        u_default = _create_member(c_admin, email="qdef@example.test", name="Default Student")
        u_override = _create_member(c_admin, email="qovr@example.test", name="Override Student")

        # Explicitly set u_override to 15 (same numeric value as default!)
        r_set = c_admin.patch(f"/api/admin/users/{u_override}", json={"dailyLimit": 15})
        assert r_set.status_code == 200, r_set.text
        assert r_set.json()["user"]["customDailyLimit"] == 15
        assert r_set.json()["user"]["hasCustomDailyLimit"] is True

        # Change student role default from 15 -> 25 using minimal payload
        r_cfg = c_admin.put("/api/admin/settings", json={"studentDailyLimit": 25, "teacherDailyLimit": 90})
        assert r_cfg.status_code == 200, r_cfg.text

        u_map = {u["id"]: u for u in c_admin.get("/api/admin/overview").json()["users"]}
        # Default user inherits 25; explicit override user stays at 15!
        assert u_map[u_default]["dailyLimit"] == 25
        assert u_map[u_default]["customDailyLimit"] is None
        assert u_map[u_default]["hasCustomDailyLimit"] is False
        assert u_map[u_override]["dailyLimit"] == 15
        assert u_map[u_override]["customDailyLimit"] == 15
        assert u_map[u_override]["hasCustomDailyLimit"] is True

        # Single reset-to-default clears customDailyLimit and restores role default (25)
        r_reset = c_admin.patch(
            f"/api/admin/users/{u_override}",
            json={"customDailyLimit": None, "resetCustomDailyLimit": True},
        )
        assert r_reset.status_code == 200, r_reset.text
        assert r_reset.json()["user"]["customDailyLimit"] is None
        assert r_reset.json()["user"]["hasCustomDailyLimit"] is False
        assert r_reset.json()["user"]["dailyLimit"] == 25

        # Bulk set then bulk reset-to-default
        assert (
            c_admin.post(
                "/api/admin/users/bulk",
                json={"action": "set_quota", "userIds": [u_default, u_override], "dailyLimit": 33},
            ).status_code
            == 200
        )
        r_bulk_reset = c_admin.post(
            "/api/admin/users/bulk",
            json={"action": "set_quota", "userIds": [u_default, u_override], "resetToDefault": True},
        )
        assert r_bulk_reset.status_code == 200, r_bulk_reset.text
        u_map_after = {u["id"]: u for u in c_admin.get("/api/admin/overview").json()["users"]}
        assert u_map_after[u_default]["customDailyLimit"] is None
        assert u_map_after[u_default]["dailyLimit"] == 25
        assert u_map_after[u_override]["customDailyLimit"] is None
        assert u_map_after[u_override]["dailyLimit"] == 25

    def test_partial_settings_save_preserves_hidden_fields_and_runtime_diagnostics(self, api):
        c_admin, _ = _setup_admin(api)
        # Seed legacy/hidden fields first
        r_seed = c_admin.put(
            "/api/admin/settings",
            json={
                "studentDailyLimit": 15,
                "teacherDailyLimit": 80,
                "studentTokenLimit": 55000,
                "teacherTokenLimit": 310000,
                "studentRpmLimit": 6,
                "teacherRpmLimit": 14,
                "monthlyBudgetVnd": 750000,
                "budgetCapMode": "warn_only",
                "vndBudgetRaw": "750.000",
                "autoCutoffEnabled": False,
            },
        )
        assert r_seed.status_code == 200, r_seed.text

        # Simplified UI only saves studentDailyLimit + teacherDailyLimit
        r_min = c_admin.put(
            "/api/admin/settings",
            json={"studentDailyLimit": 20, "teacherDailyLimit": 100},
        )
        assert r_min.status_code == 200, r_min.text
        s = r_min.json()["settings"]
        assert s["studentDailyLimit"] == 20
        assert s["teacherDailyLimit"] == 100
        assert s["studentTokenLimit"] == 55000
        assert s["teacherTokenLimit"] == 310000
        assert s["studentRpmLimit"] == 6
        assert s["teacherRpmLimit"] == 14
        assert s["monthlyBudgetVnd"] == 750000
        assert s["budgetCapMode"] == "warn_only"
        assert s["vndBudgetRaw"] == "750.000"
        assert s["autoCutoffEnabled"] is False

        # Verify read-only runtimeDiagnostics exposed cleanly without secrets
        ov = c_admin.get("/api/admin/overview").json()
        diag = ov["stats"]["runtimeDiagnostics"]
        assert isinstance(diag, dict)
        assert "hybridRouteMode" in diag
        assert "localParserAvailable" in diag
        assert "localSlmProvisioned" in diag
        assert "localSlmLoaded" in diag
        assert "engineVersion" in diag
        serialized = str(diag).lower()
        assert "re_" not in serialized
        assert "aiza" not in serialized

    def test_forced_mid_transaction_rollback_leaves_zero_partial_delete_or_fake_audit(self, api, monkeypatch):
        from sqlalchemy.exc import IntegrityError

        c_admin, _ = _setup_admin(api)
        u1 = _create_member(c_admin, email="rb1@example.test", name="Rollback 1")
        u2 = _create_member(c_admin, email="rb2@example.test", name="Rollback 2")
        audits_before = len(c_admin.get("/api/admin/overview").json()["auditLogs"])

        orig_delete_records = accounts_router._delete_user_records
        deleted_so_far: list[int] = []

        def _delete_then_fail_on_second(db, u):
            res = orig_delete_records(db, u)
            deleted_so_far.append(u.id)
            if len(deleted_so_far) == 2:
                # Flush first deletion, then simulate DB IntegrityError before commit
                db.flush()
                raise IntegrityError("DELETE FROM users", {}, Exception("simulated_fk_violation"))
            return res

        monkeypatch.setattr(accounts_router, "_delete_user_records", _delete_then_fail_on_second)
        r_fail = c_admin.post("/api/admin/users/bulk", json={"action": "delete", "userIds": [u1, u2]})
        assert r_fail.status_code == 409, r_fail.text

        ov_after = c_admin.get("/api/admin/overview").json()
        ids_after = {u["id"] for u in ov_after["users"]}
        assert u1 in ids_after
        assert u2 in ids_after
        assert len(ov_after["auditLogs"]) == audits_before
        assert not any(log["action"] == "Xóa hàng loạt" for log in ov_after["auditLogs"])
