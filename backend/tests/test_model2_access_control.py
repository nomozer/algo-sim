# -*- coding: utf-8 -*-
"""Phase C.1 (P0–P5) — Model 2 / Construction Step Editor RBAC & Security TDD Suite.

Verifies the complete authorization matrix across all 5 `/api/simulation/*` step-edit &
feedback endpoints, server-derived entitlement (`canEditConstructionSteps`), IDOR/mass-assignment/
stale-session/role-revocation protection, Model 2 training data governance boundary,
and zero DB/quota side effects on rejected requests.
"""
from __future__ import annotations

import copy
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.accounts import policy as accounts_policy
from app.accounts import router as accounts_router
from app.accounts import service as accounts_service
from app.accounts.policy import Role
from app.persistence.classroom_models import (
    AnalysisUsageLedger,
    AuthSession,
    User,
    UserAccountMeta,
)
from app.persistence.step_edit_models import (
    StepEditRevisionRecord,
    StepEditSessionRecord,
    VerifiedStepFeedbackRecord,
    ensure_step_edit_tables,
)
from app.simulation import step_edit_router
from app.simulation.geometry_functions.feedback_dataset import (
    MODEL_STATUS,
    export_step_feedback_dataset,
)
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401
from tests.frozen_circumsphere_sample import with_frozen_circumsphere  # C178: bài 11 ba mặt phẳng, đóng băng

REPO_ROOT = Path(__file__).resolve().parents[2]
ADV_SAMPLES = REPO_ROOT / "frontend" / "src" / "data" / "advanced-geometry-samples.json"
STRONG_PW = "PhaseC1-" + secrets.token_urlsafe(10)


@pytest.fixture(scope="module")
def sample_scene_s11() -> dict:
    raw = json.loads(ADV_SAMPLES.read_text(encoding="utf-8"))
    items = raw.get("samples", raw) if isinstance(raw, dict) else raw
    for item in with_frozen_circumsphere(items):
        if isinstance(item, dict) and item.get("id") == "chop-mat-cau-ngoai-tiep":
            return item["envelope"]["scene3d"]
    raise AssertionError("Missing chop-mat-cau-ngoai-tiep sample")


@pytest.fixture(autouse=True)
def _bind_step_edit_session_factory(api, monkeypatch):
    """Ensure step_edit_router shares the isolated test DB engine & clear in-memory locks."""
    monkeypatch.setattr(step_edit_router, "SessionLocal", accounts_router.SessionLocal)
    ensure_step_edit_tables(accounts_router.SessionLocal.kw["bind"])
    with step_edit_router._SESSION_LOCKS_GUARD:
        step_edit_router._SESSION_LOCKS.clear()
        step_edit_router._CANCELLED_REQUESTS.clear()
        step_edit_router._LATEST_CLIENT_SEQ.clear()
        step_edit_router._LAST_COMMIT_SNAPSHOT.clear()
    accounts_router._AUTH_RATE_BUCKETS.clear()
    yield
    accounts_router._AUTH_RATE_BUCKETS.clear()


def _make_admin(email: str = "admin-m2@example.test") -> int:
    with accounts_router.SessionLocal() as db:
        u, _, _ = accounts_service.upsert_or_rotate_admin_credentials(
            db,
            password=TEST_PASSWORD,
            email=email,
            display_name="Quản trị viên",
            create_if_missing=True,
        )
        db.commit()
        return u.id


def _edit_payload(scene: dict, session_id: str, *, extra: dict | None = None) -> dict:
    payload = {
        "session_id": session_id,
        "problem_key": "chop-mat-cau-ngoai-tiep",
        "step_id": "mp_tt_AB",
        "step_index": 7,
        "previous_instruction": "Dựng mặt phẳng trung trực (α) của cạnh AB",
        "edited_instruction": "Xác định trung điểm H của AB, dựng mặt phẳng (α) đi qua H và vuông góc với AB.",
        "target_ids": ["mp_tt_AB"],
        "absorbed_ids": ["M_AB"],
        "scene3d": copy.deepcopy(scene),
    }
    if extra:
        payload.update(extra)
    return payload


def _db_counts() -> dict[str, int]:
    with accounts_router.SessionLocal() as db:
        return {
            "sessions": db.execute(select(func.count()).select_from(StepEditSessionRecord)).scalar_one(),
            "revisions": db.execute(select(func.count()).select_from(StepEditRevisionRecord)).scalar_one(),
            "feedback": db.execute(select(func.count()).select_from(VerifiedStepFeedbackRecord)).scalar_one(),
            "ledger": db.execute(select(func.count()).select_from(AnalysisUsageLedger)).scalar_one(),
        }


class TestModel2AccessControlMatrix:
    """Complete §6 / §8 / §10 RBAC matrix on all 5 step-edit & feedback endpoints."""

    def test_guest_and_expired_session_rejected_401_with_zero_db_writes(self, api, sample_scene_s11):
        sid = f"guest-sid-{uuid.uuid4().hex[:8]}"
        before = _db_counts()

        # 1. Guest without cookie (even with spoofed X-Axo-Client-Session) -> 401 across all 5 endpoints
        with new_client(api) as guest:
            me = guest.get("/api/auth/me").json()
            assert me["entitlement"].get("canEditConstructionSteps") is False

            hdr = {"X-Axo-Client-Session": "spoofed-guest-client"}
            assert guest.post("/api/simulation/steps/edit", headers=hdr, json=_edit_payload(sample_scene_s11, sid)).status_code == 401
            assert guest.post("/api/simulation/steps/cancel", headers=hdr, json={"session_id": sid, "client_request_id": "req-1"}).status_code == 401
            assert guest.get(f"/api/simulation/sessions/{sid}/state", headers=hdr).status_code == 401
            assert guest.post("/api/simulation/feedback/fb-fake/approve", headers=hdr, json={"approved": True}).status_code == 401
            assert guest.get("/api/simulation/feedback/status", headers=hdr).status_code == 401

        # 2. Expired teacher session cookie -> 401 across all 5 endpoints
        with new_client(api) as expired_teacher:
            r_reg = register(
                expired_teacher,
                email="exp.teacher@example.test",
                name="GV Expired",
                role="teacher",
                teacher_code="MA-GIAO-VIEN-TEST",
            )
            assert r_reg.status_code == 200
            with accounts_router.SessionLocal() as db:
                for row in db.execute(select(AuthSession)).scalars():
                    row.expires_at = datetime.now(timezone.utc) - timedelta(hours=2)
                db.commit()

            assert expired_teacher.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid)).status_code == 401
            assert expired_teacher.post("/api/simulation/steps/cancel", json={"session_id": sid, "client_request_id": "req-1"}).status_code == 401
            assert expired_teacher.get(f"/api/simulation/sessions/{sid}/state").status_code == 401
            assert expired_teacher.post("/api/simulation/feedback/fb-fake/approve", json={"approved": True}).status_code == 401
            assert expired_teacher.get("/api/simulation/feedback/status").status_code == 401

        assert _db_counts() == before

    def test_student_pending_teacher_and_spoofed_role_payload_rejected_403(self, api, sample_scene_s11):
        _make_admin()
        sid = f"stu-sid-{uuid.uuid4().hex[:8]}"
        before = _db_counts()

        # 1. Normal student + spoofed role/owner_scope in JSON body -> 403
        with new_client(api) as student:
            r_stu = register(student, email="hs.m2@example.test", name="Học sinh M2", role="student")
            assert r_stu.status_code == 200
            assert r_stu.json()["entitlement"].get("canEditConstructionSteps") is False

            spoofed = _edit_payload(
                sample_scene_s11,
                sid,
                extra={"role": "admin", "owner_scope": "user:1"},
            )
            assert student.post("/api/simulation/steps/edit", json=spoofed).status_code == 403
            assert student.post("/api/simulation/steps/cancel", json={"session_id": sid, "client_request_id": "r1"}).status_code == 403
            assert student.get(f"/api/simulation/sessions/{sid}/state").status_code == 403
            assert student.post("/api/simulation/feedback/fb-fake/approve", json={"approved": True}).status_code == 403
            assert student.get("/api/simulation/feedback/status").status_code == 403

            # Student can still use normal learning endpoints (history) unaffected
            assert student.get("/api/history").status_code == 200

        # 2. Student with pending_teacher status -> 403
        with new_client(api) as admin_c:
            assert login(admin_c, email="admin-m2@example.test").status_code == 200
            pt = admin_c.post(
                "/api/admin/users",
                json={
                    "displayName": "Pending GV",
                    "email": "pending.gv@example.test",
                    "role": "student",
                    "password": STRONG_PW,
                    "status": "pending_teacher",
                },
            ).json()["user"]
            assert pt["status"] == "pending_teacher"

        with new_client(api) as pending_c:
            r_log = login(pending_c, email="pending.gv@example.test", password=STRONG_PW)
            assert r_log.status_code == 200
            assert r_log.json()["entitlement"].get("canEditConstructionSteps") is False
            assert pending_c.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid)).status_code == 403
            assert pending_c.get(f"/api/simulation/sessions/{sid}/state").status_code == 403

        assert _db_counts() == before

    def test_locked_pending_activation_and_unknown_role_teachers_denied(self, api, sample_scene_s11):
        _make_admin()
        sid = f"inelig-sid-{uuid.uuid4().hex[:8]}"
        before = _db_counts()

        with new_client(api) as t_locked, new_client(api) as t_pa, new_client(api) as t_unk, new_client(api) as admin_c:
            assert login(admin_c, email="admin-m2@example.test").status_code == 200

            # 1. Eligible teacher gets locked while holding cookie -> denied (401/403)
            reg_l = register(t_locked, email="gv.lock@example.test", name="GV Lock", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
            assert reg_l.status_code == 200
            uid_l = reg_l.json()["user"]["id"]
            assert admin_c.patch(f"/api/admin/users/{uid_l}", json={"isSuspended": True}).status_code == 200
            assert t_locked.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid)).status_code in (401, 403)

            # 2. Teacher with pending_activation status (even if a session existed in DB) -> denied 403
            reg_pa = register(t_pa, email="gv.pa@example.test", name="GV PA", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
            assert reg_pa.status_code == 200
            uid_pa = reg_pa.json()["user"]["id"]
            with accounts_router.SessionLocal() as db:
                meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid_pa)).scalar_one()
                meta.status = "pending_activation"
                meta.activation_invite_status = "not_sent"
                db.commit()
            assert t_pa.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid)).status_code == 403

            # 3. Unknown / corrupted role string in DB -> fail-closed 403 & entitlement False
            reg_u = register(t_unk, email="unk.role@example.test", name="Unknown Role", role="student")
            assert reg_u.status_code == 200
            uid_u = reg_u.json()["user"]["id"]
            with accounts_router.SessionLocal() as db:
                u_row = db.get(User, uid_u)
                assert u_row is not None
                u_row.role = "moderator_unknown"
                db.commit()
            me_u = t_unk.get("/api/auth/me").json()
            assert me_u["entitlement"].get("canEditConstructionSteps") is False
            assert t_unk.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid)).status_code == 403

        assert _db_counts() == before

    def test_teacher_and_admin_authorized_with_idor_and_training_governance_isolation(self, api, sample_scene_s11):
        _make_admin()
        sid_t1 = f"t1-sid-{uuid.uuid4().hex[:8]}"
        sid_adm = f"adm-sid-{uuid.uuid4().hex[:8]}"

        with new_client(api) as t1, new_client(api) as t2, new_client(api) as admin_c:
            r_t1 = register(t1, email="gv1.m2@example.test", name="Cô Lan", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
            r_t2 = register(t2, email="gv2.m2@example.test", name="Thầy Minh", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
            assert r_t1.status_code == 200 and r_t2.status_code == 200
            assert r_t1.json()["entitlement"].get("canEditConstructionSteps") is True
            t1_uid = r_t1.json()["user"]["id"]

            r_adm = login(admin_c, email="admin-m2@example.test")
            assert r_adm.status_code == 200
            assert r_adm.json()["entitlement"].get("canEditConstructionSteps") is True

            # 1. Teacher 1 edits step -> 200 committed, owner_scope bound strictly to server user ID, NOT training-eligible yet!
            r_edit = t1.post(
                "/api/simulation/steps/edit",
                headers={"X-Axo-Client-Session": "ignored-client-header"},
                json=_edit_payload(sample_scene_s11, sid_t1),
            )
            assert r_edit.status_code == 200, r_edit.text
            eb = r_edit.json()
            assert eb["status"] == "committed"
            assert eb["owner_scope"] == f"user:{t1_uid}"
            assert eb["feedback_status"] == "GEOMETRY_VERIFIED"
            assert eb["dataset_eligibility"] == "INELIGIBLE"
            assert eb["llm_calls"] == 0 and eb["quota_charged"] is False
            fb_id = eb["feedback_id"]

            # 2. Teacher 1 reads own state & feedback status -> 200; model stays MODEL_NOT_TRAINED
            st1 = t1.get(f"/api/simulation/sessions/{sid_t1}/state")
            assert st1.status_code == 200 and st1.json()["found"] is True
            fs1 = t1.get("/api/simulation/feedback/status")
            assert fs1.status_code == 200
            assert fs1.json()["model_status"] == MODEL_STATUS == "MODEL_NOT_TRAINED"
            assert fs1.json()["model_trained"] is False

            # 3. IDOR protection: Teacher 2 cannot read Teacher 1's session or approve Teacher 1's feedback
            st2 = t2.get(f"/api/simulation/sessions/{sid_t1}/state")
            assert st2.status_code == 200 and st2.json()["found"] is False
            assert t2.post(f"/api/simulation/feedback/{fb_id}/approve", json={"approved": True, "promote_to_training": False}).status_code == 404

            # 4. Model 2 Governance Boundary: Teacher 1 CANNOT promote directly into official training dataset!
            r_t1_promote = t1.post(
                f"/api/simulation/feedback/{fb_id}/approve",
                json={"approved": True, "promote_to_training": True},
            )
            assert r_t1_promote.status_code == 403

            # Teacher 1 CAN confirm own sample (USER_APPROVED, still INELIGIBLE for official training until Admin review)
            r_t1_confirm = t1.post(
                f"/api/simulation/feedback/{fb_id}/approve",
                json={"approved": True, "promote_to_training": False, "reviewer_note": "Đã kiểm tra bước dựng"},
            )
            assert r_t1_confirm.status_code == 200
            assert r_t1_confirm.json()["user_acceptance_status"] == "USER_APPROVED"
            assert r_t1_confirm.json()["dataset_eligibility"] == "INELIGIBLE"

            # 5. Admin CAN curate & promote verified teacher feedback to TRAINING_ELIGIBLE + can edit own step
            r_adm_promote = admin_c.post(
                f"/api/simulation/feedback/{fb_id}/approve",
                json={"approved": True, "promote_to_training": True, "reviewer_note": "Admin curated"},
            )
            assert r_adm_promote.status_code == 200
            assert r_adm_promote.json()["user_acceptance_status"] == "TRAINING_ELIGIBLE"
            assert r_adm_promote.json()["dataset_eligibility"] == "ELIGIBLE"

            r_adm_edit = admin_c.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid_adm))
            assert r_adm_edit.status_code == 200 and r_adm_edit.json()["status"] == "committed"

            # 6. Exported dataset contains ZERO PII (no email, no display_name)
            with accounts_router.SessionLocal() as db:
                exported = export_step_feedback_dataset(db)
            blob = json.dumps(exported, ensure_ascii=False)
            assert "gv1.m2@example.test" not in blob
            assert "Cô Lan" not in blob
            assert exported["model_status"] == "MODEL_NOT_TRAINED"

    def test_role_revocation_immediately_blocks_existing_teacher_session(self, api, sample_scene_s11):
        """When Admin demotes Teacher -> Student while Teacher session is active, next edit MUST return 403."""
        _make_admin()
        sid = f"revoke-sid-{uuid.uuid4().hex[:8]}"

        with new_client(api) as teacher_c, new_client(api) as admin_c:
            assert login(admin_c, email="admin-m2@example.test").status_code == 200
            r_reg = register(teacher_c, email="gv.demote@example.test", name="GV Demote", role="teacher", teacher_code="MA-GIAO-VIEN-TEST")
            assert r_reg.status_code == 200
            uid = r_reg.json()["user"]["id"]

            # Edit 1 succeeds while Teacher
            r1 = teacher_c.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid))
            assert r1.status_code == 200
            counts_after_first = _db_counts()

            # Admin demotes Teacher -> Student (session cookie still held by teacher_c!)
            r_demote = admin_c.patch(f"/api/admin/users/{uid}", json={"role": "student", "status": "active"})
            assert r_demote.status_code == 200

            # /api/auth/me immediately reflects revoked entitlement
            me_after = teacher_c.get("/api/auth/me").json()
            assert me_after["user"]["role"] == "student"
            assert me_after["entitlement"].get("canEditConstructionSteps") is False

            # Edit 2 & cancel & state read with existing session cookie MUST fail 403 with zero DB changes!
            assert teacher_c.post("/api/simulation/steps/edit", json=_edit_payload(sample_scene_s11, sid)).status_code == 403
            assert teacher_c.post("/api/simulation/steps/cancel", json={"session_id": sid, "client_request_id": "r-rev"}).status_code == 403
            assert teacher_c.get(f"/api/simulation/sessions/{sid}/state").status_code == 403
            assert _db_counts() == counts_after_first

    def test_pure_policy_function_and_dynamic_construction_flag_default_off(self, monkeypatch):
        from app.simulation.construction.integration import resolve_dynamic_construction_mode
        from app.simulation.construction.router import routes_mode

        monkeypatch.delenv("AXO_DYNAMIC_CONSTRUCTION_MODE", raising=False)
        monkeypatch.delenv("AXO_CONSTRUCTION_ROUTES", raising=False)
        assert resolve_dynamic_construction_mode() == "experimental"
        assert routes_mode() == "off"

        assert accounts_policy.can_edit_construction_steps("admin", account_status="active") is True
        assert accounts_policy.can_edit_construction_steps("teacher", account_status="verified") is True
        assert accounts_policy.can_edit_construction_steps("teacher", account_status="active") is True
        assert accounts_policy.can_edit_construction_steps("teacher", account_status="suspended") is False
        assert accounts_policy.can_edit_construction_steps("teacher", account_status="pending_activation") is False
        assert accounts_policy.can_edit_construction_steps("student", account_status="active") is False
        assert accounts_policy.can_edit_construction_steps("student", account_status="pending_teacher") is False
        assert accounts_policy.can_edit_construction_steps(None, account_status=None) is False
        assert accounts_policy.can_edit_construction_steps("unknown_role", account_status="active") is False
