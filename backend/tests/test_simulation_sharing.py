# -*- coding: utf-8 -*-
"""Comprehensive tests for simulation sharing persistence, security, RBAC, lifecycle & migrations."""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import sessionmaker

from app.accounts import router as accounts_router
from app.accounts import service as accounts_service
from app.persistence.classroom_models import UserAccountMeta
from app.persistence.db import _now
from app.persistence.sharing_models import SharedSimulation
from app.persistence.step_edit_models import StepEditSessionRecord
from app.sharing.snapshot import MAX_SHARE_SNAPSHOT_BYTES, SHARE_SNAPSHOT_SCHEMA_VERSION
from tests.conftest_classroom import TEST_PASSWORD, api, login, new_client, register  # noqa: F401


@pytest.fixture(autouse=True)
def _clear_rate_buckets():
    accounts_router._AUTH_RATE_BUCKETS.clear()
    yield
    accounts_router._AUTH_RATE_BUCKETS.clear()


def _sample_scene() -> dict:
    return {
        "objects": [
            {"id": "pt_S", "type": "point3", "label": "S", "coords": [0, 0, 3]},
            {"id": "pt_A", "type": "point3", "label": "A", "coords": [-1, -1, 0]},
            {"id": "pt_B", "type": "point3", "label": "B", "coords": [1, -1, 0]},
            {"id": "pt_C", "type": "point3", "label": "C", "coords": [0, 1, 0]},
            {
                "id": "sol_SABC",
                "type": "solid",
                "label": "S.ABC",
                "vertex_ids": ["pt_S", "pt_A", "pt_B", "pt_C"],
                "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 2, 3]],
            },
        ],
        "events": [
            {"step": 0, "reveal": ["pt_A", "pt_B", "pt_C"], "explain": "Dựng đáy ABC"},
            {"step": 1, "reveal": ["pt_S", "sol_SABC"], "explain": "Dựng chóp S.ABC"},
        ],
        "free_objects": [],
    }


def _sample_snapshot(**overrides) -> dict:
    snap = {
        "schemaVersion": SHARE_SNAPSHOT_SCHEMA_VERSION,
        "title": "Hình chóp S.ABC chia sẻ kiểm thử",
        "problemStatement": "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a.",
        "simulationId": "geometry-3d",
        "domain": "geometry",
        "scene3d": _sample_scene(),
    }
    snap.update(overrides)
    return snap


def _verify_user(email: str, *, role: str = "student", status: str = "active") -> int:
    with accounts_router.SessionLocal() as db:
        from app.accounts import tokens as account_tokens
        from app.persistence.classroom_models import User

        u = db.execute(select(User).where(User.email == email)).scalar_one()
        u.role = role
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
        if meta is None:
            meta = UserAccountMeta(user_id=u.id, status=status)
            db.add(meta)
        else:
            meta.status = status
        account_tokens.mark_email_verified(db, u, method="test")
        db.commit()
        return u.id


class TestSimulationSharingContract:
    def test_private_by_default_guest_denied_create_copy_public_view_revoke_reshare(self, api):
        owner = api
        guest = new_client(api)
        other = new_client(api)
        admin_client = new_client(api)

        assert register(owner, email="owner.share@example.test", name="Học sinh A").status_code in (200, 201)
        _verify_user("owner.share@example.test")
        assert login(owner, email="owner.share@example.test").status_code == 200

        assert register(other, email="other.share@example.test", name="Học sinh B").status_code in (200, 201)
        _verify_user("other.share@example.test")
        assert login(other, email="other.share@example.test").status_code == 200

        # Admin account setup
        with accounts_router.SessionLocal() as db:
            accounts_service.upsert_or_rotate_admin_credentials(
                db,
                password=TEST_PASSWORD,
                email="admin.share@example.test",
                display_name="Quản trị viên",
                create_if_missing=True,
            )
            db.commit()
        assert login(admin_client, email="admin.share@example.test").status_code == 200

        # Guest cannot inspect share state, create share, or revoke
        assert guest.get("/api/shares/state?sourceKey=history:hist_1").status_code == 401
        assert (
            guest.post(
                "/api/shares",
                json={"sourceKey": "history:hist_1", "snapshot": _sample_snapshot()},
            ).status_code
            == 401
        )

        # Default share state is Private without creating DB records
        state_res = owner.get("/api/shares/state?sourceKey=history:hist_1")
        assert state_res.status_code == 200
        assert state_res.json()["accessState"] == "private"
        assert state_res.json()["shareId"] is None
        assert "no-store" in state_res.headers.get("cache-control", "")

        with accounts_router.SessionLocal() as db:
            assert db.execute(select(SharedSimulation)).scalars().all() == []

        # Create real share link (contains stripped private keys in input to prove scrubbing)
        dirty_snap = _sample_snapshot(
            analysis={"secret": "strip-me"},
            rawPrompt="internal prompt text",
            ownerEmail="leak@example.test",
        )
        create_res = owner.post(
            "/api/shares",
            json={
                "sourceKey": "history:hist_1",
                "sourceHistoryKey": "hist_1",
                "snapshot": dirty_snap,
            },
        )
        assert create_res.status_code == 201
        body = create_res.json()
        share_id = body["shareId"]
        assert body["accessState"] == "public_link"
        assert body["shareUrlPath"] == f"/s/{share_id}"
        assert re.fullmatch(r"[A-Za-z0-9_-]{24,64}", share_id)
        assert "no-store" in create_res.headers.get("cache-control", "")
        assert "noindex" in create_res.headers.get("x-robots-tag", "")

        # Idempotent repeat creation returns exact same active link without creating duplicate row
        repeat_res = owner.post(
            "/api/shares",
            json={"sourceKey": "history:hist_1", "snapshot": _sample_snapshot()},
        )
        assert repeat_res.status_code == 200
        assert repeat_res.json()["shareId"] == share_id
        with accounts_router.SessionLocal() as db:
            rows = db.execute(select(SharedSimulation)).scalars().all()
            assert len(rows) == 1

        # Public read by Guest, Student B, and Admin: read-only, zero PII/email/debug traces
        for reader in (guest, other, admin_client):
            pub_res = reader.get(f"/api/shares/{share_id}")
            assert pub_res.status_code == 200
            assert "no-store" in pub_res.headers.get("cache-control", "")
            assert "noindex" in pub_res.headers.get("x-robots-tag", "")
            pub_json = pub_res.json()
            assert pub_json["readOnly"] is True
            assert pub_json["shareId"] == share_id
            assert pub_json["schemaVersion"] == SHARE_SNAPSHOT_SCHEMA_VERSION
            raw_text = json.dumps(pub_json)
            assert "owner.share@example.test" not in raw_text
            assert "leak@example.test" not in raw_text
            assert "rawPrompt" not in raw_text
            assert "strip-me" not in raw_text
            assert "ownerUserId" not in pub_json

        # IDOR protection: neither Other user nor Admin can revoke Owner's share!
        assert other.delete(f"/api/shares/{share_id}").status_code == 403
        assert admin_client.delete(f"/api/shares/{share_id}").status_code == 403
        assert guest.get(f"/api/shares/{share_id}").status_code == 200

        # Owner revokes link -> old link immediately returns 410 SHARE_REVOKED
        revoke_res = owner.delete(f"/api/shares/{share_id}")
        assert revoke_res.status_code == 200
        assert revoke_res.json()["accessState"] == "private"
        assert "no-store" in revoke_res.headers.get("cache-control", "")

        revoked_read = guest.get(f"/api/shares/{share_id}")
        assert revoked_read.status_code == 410
        assert revoked_read.json()["errorCode"] == "SHARE_REVOKED"

        # State check reflects private
        assert owner.get("/api/shares/state?sourceKey=history:hist_1").json()["accessState"] == "private"

        # Re-sharing generates a BRAND NEW identifier and keeps old one revoked
        reshare_res = owner.post(
            "/api/shares",
            json={"sourceKey": "history:hist_1", "snapshot": _sample_snapshot()},
        )
        assert reshare_res.status_code == 201
        new_share_id = reshare_res.json()["shareId"]
        assert new_share_id != share_id
        assert guest.get(f"/api/shares/{share_id}").status_code == 410
        assert guest.get(f"/api/shares/{new_share_id}").status_code == 200

    def test_owner_spoofing_validation_errors_size_limit_unsupported_schema_and_rate_limit(self, api, monkeypatch):
        client = api
        assert register(client, email="sec.share@example.test", name="Sec Owner").status_code in (200, 201)
        _verify_user("sec.share@example.test")
        assert login(client, email="sec.share@example.test").status_code == 200

        # Owner spoofing rejected with 403
        spoof_res = client.post(
            "/api/shares",
            json={
                "sourceKey": "history:spoof1",
                "ownerUserId": 999999,
                "snapshot": _sample_snapshot(),
            },
        )
        assert spoof_res.status_code == 403
        assert spoof_res.json()["errorCode"] == "OWNER_SPOOFING_REJECTED"

        # Invalid/missing share ID -> 404
        assert client.get("/api/shares/nonexistent_share_token_123").status_code == 404
        assert client.get("/api/shares/bad!char").status_code == 404

        # Non-finite / NaN string / empty scene rejected (422)
        empty_scene_res = client.post(
            "/api/shares",
            json={
                "sourceKey": "history:bad1",
                "snapshot": _sample_snapshot(scene3d={"objects": [], "events": [], "free_objects": []}),
            },
        )
        assert empty_scene_res.status_code == 422

        # Unsupported client schemaVersion rejected (422)
        bad_ver_res = client.post(
            "/api/shares",
            json={
                "sourceKey": "history:bad2",
                "snapshot": _sample_snapshot(schemaVersion="simulation-share-snapshot/999"),
            },
        )
        assert bad_ver_res.status_code == 422
        assert bad_ver_res.json()["errorCode"] == "UNSUPPORTED_SNAPSHOT_SCHEMA"

        # Oversized payload rejected with 413
        huge_padding = "x" * (MAX_SHARE_SNAPSHOT_BYTES + 40_000)
        huge_res = client.post(
            "/api/shares",
            data=json.dumps({"sourceKey": "history:huge", "snapshot": _sample_snapshot(problemStatement=huge_padding)}),
            headers={"Content-Type": "application/json"},
        )
        assert huge_res.status_code == 413

        # Stored row with future/unsupported schema_version fails cleanly with 422 on read
        ok_res = client.post(
            "/api/shares",
            json={"sourceKey": "history:legacy_ver", "snapshot": _sample_snapshot()},
        )
        assert ok_res.status_code == 201
        sid = ok_res.json()["shareId"]
        with accounts_router.SessionLocal() as db:
            row = db.execute(select(SharedSimulation).where(SharedSimulation.share_id == sid)).scalar_one()
            row.schema_version = "simulation-share-snapshot/99"
            db.commit()
        ver_read = client.get(f"/api/shares/{sid}")
        assert ver_read.status_code == 422
        assert ver_read.json()["errorCode"] == "UNSUPPORTED_SNAPSHOT_SCHEMA"

        # Rate limiting check: a class behind one school address opens the same link, so only the per-address limit counts
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "2")
        monkeypatch.setenv("AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS", "40")
        accounts_router._AUTH_RATE_BUCKETS.clear()
        assert [client.get(f"/api/shares/{sid}").status_code for _ in range(40)] == [422] * 40
        rl_res = client.get(f"/api/shares/{sid}")
        assert rl_res.status_code == 429
        assert "Retry-After" in rl_res.headers

    def test_server_provenance_history_delete_account_delete_cascade_and_concurrency(self, api):
        teacher = api
        admin_client = new_client(api)
        guest = new_client(api)

        assert register(teacher, email="teacher.share@example.test", name="Giáo viên").status_code in (200, 201)
        teacher_id = _verify_user("teacher.share@example.test", role="teacher", status="active")
        assert login(teacher, email="teacher.share@example.test").status_code == 200

        with accounts_router.SessionLocal() as db:
            accounts_service.upsert_or_rotate_admin_credentials(
                db,
                password=TEST_PASSWORD,
                email="admin.del@example.test",
                display_name="Quản trị",
                create_if_missing=True,
            )
            db.commit()
        assert login(admin_client, email="admin.del@example.test").status_code == 200

        # Persist server history entry + verified Model 2 step edit session owned by teacher
        hist_key = "h_server_verified"
        edit_sid = f"edit_teacher_{teacher_id}"
        assert (
            teacher.post(
                "/api/history",
                json={
                    "id": hist_key,
                    "title": "Hình chóp từ máy chủ",
                    "simulationId": "geometry-3d",
                    "domain": "geometry",
                    "originalInput": "Đề chuẩn đã xác thực từ lịch sử máy chủ.",
                    "lastCursor": 1,
                    "stepCount": 2,
                    "visualMode": "3d",
                    "envelope": {
                        "status": "ok",
                        "simulation_id": "geometry-3d",
                        "domain": "geometry",
                        "visual_mode": "3d",
                        "title": "Hình chóp từ máy chủ",
                        "problem_statement": "Đề chuẩn đã xác thực từ lịch sử máy chủ.",
                        "config": {},
                        "scene3d": _sample_scene(),
                    },
                },
            ).status_code
            == 200
        )
        edited_scene = _sample_scene()
        edited_scene["events"][1]["explain"] = "Bước dựng đã được giáo viên tinh chỉnh"
        with accounts_router.SessionLocal() as db:
            db.add(
                StepEditSessionRecord(
                    owner_scope=f"user:{teacher_id}",
                    session_id=edit_sid,
                    problem_key=hist_key,
                    base_scene_sha256="abc",
                    committed_scene_json=json.dumps(edited_scene, ensure_ascii=False),
                    step_overrides_json=json.dumps({"sol_SABC": "Dựng hình chóp đều S.ABC"}),
                    dependency_graph_json="{}",
                    revision_count=1,
                    created_at=_now(),
                    updated_at=_now(),
                )
            )
            db.commit()

        # Even if client passes tampered/placeholder statement, server provenance wins
        create_res = teacher.post(
            "/api/shares",
            json={
                "sourceKey": f"history:{hist_key}",
                "sourceHistoryKey": hist_key,
                "editSessionId": edit_sid,
                "snapshot": _sample_snapshot(problemStatement="Tampered prompt that should be ignored"),
            },
        )
        assert create_res.status_code == 201
        share_id = create_res.json()["shareId"]
        pub_snap = guest.get(f"/api/shares/{share_id}").json()["snapshot"]
        assert pub_snap["problemStatement"] == "Đề chuẩn đã xác thực từ lịch sử máy chủ."
        assert pub_snap["stepOverrides"]["sol_SABC"] == "Dựng hình chóp đều S.ABC"
        assert pub_snap["scene3d"]["events"][1]["explain"] == "Bước dựng đã được giáo viên tinh chỉnh"

        # Concurrent share creation on a new key must serialize cleanly without duplicate DB rows
        def _create_one(_idx: int) -> tuple[int, str | None]:
            r = teacher.post(
                "/api/shares",
                json={"sourceKey": "concurrent:case1", "snapshot": _sample_snapshot()},
            )
            return r.status_code, (r.json().get("shareId") if r.status_code in (200, 201) else None)

        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(_create_one, range(4)))
        assert all(c in (200, 201) for c, _ in results)
        assert [c for c, _ in results].count(201) == 1
        returned_ids = {sid for _, sid in results}
        assert len(returned_ids) == 1
        concurrent_id = teacher.get("/api/shares/state?sourceKey=concurrent:case1").json()["shareId"]
        assert concurrent_id == next(iter(returned_ids))
        with accounts_router.SessionLocal() as db:
            concurrent_rows = db.execute(
                select(SharedSimulation).where(SharedSimulation.source_key == "concurrent:case1")
            ).scalars().all()
            assert len(concurrent_rows) == 1

        # Deleting source history item removes it from history WITHOUT revoking active share links (DP-2 AE1)
        assert teacher.delete(f"/api/history/{hist_key}").status_code == 200
        assert guest.get(f"/api/shares/{share_id}").status_code == 200
        assert guest.get(f"/api/shares/{concurrent_id}").status_code == 200

        # Explicit share revocation returns 410 SHARE_REVOKED for guests
        assert teacher.delete(f"/api/shares/{share_id}").status_code == 200
        assert guest.get(f"/api/shares/{share_id}").status_code == 410

        # Deleting owning user via Admin cleans up remaining shares cleanly (zero HTTP 409 IntegrityError!)
        del_user_res = admin_client.delete(f"/api/admin/users/{teacher_id}")
        assert del_user_res.status_code == 200
        assert guest.get(f"/api/shares/{concurrent_id}").status_code == 404

    def test_alembic_upgrade_downgrade_from_c7e3a1f9d2b4_preserves_data(self, tmp_path):
        import os
        import subprocess
        import sys
        from pathlib import Path

        backend_dir = Path(__file__).resolve().parent.parent
        db_file = tmp_path / "share_migration_rehearsal.db"
        db_url = f"sqlite:///{db_file.as_posix()}"
        sub_env = {**os.environ, "DATABASE_URL": db_url, "ALGOSIM_DISABLE_DOTENV": "1"}

        def _alembic(*args: str):
            res = subprocess.run(
                [sys.executable, "-m", "alembic", *args],
                cwd=backend_dir,
                env=sub_env,
                capture_output=True,
                text=True,
            )
            assert res.returncode == 0, f"alembic {args} failed:\n{res.stdout}\n{res.stderr}"
            return res

        # Start at prior production revision c7e3a1f9d2b4 and seed a user row
        _alembic("upgrade", "c7e3a1f9d2b4")
        rehearsal_engine = create_engine(db_url, connect_args={"check_same_thread": False})
        with rehearsal_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (email, display_name, password_hash, role, must_change_password, created_at) "
                    "VALUES ('mig.user@example.test', 'Mig User', 'hash', 'student', 0, '2026-12-01 00:00:00')"
                )
            )
        rehearsal_engine.dispose()

        # Upgrade to new head (a4d7e2b9c5f1) -> table created, existing user preserved, schema check clean
        _alembic("upgrade", "head")
        _alembic("check")
        rehearsal_engine = create_engine(db_url, connect_args={"check_same_thread": False})
        assert "shared_simulations" in inspect(rehearsal_engine).get_table_names()
        with rehearsal_engine.connect() as conn:
            emails = [r[0] for r in conn.execute(text("SELECT email FROM users")).fetchall()]
            assert emails == ["mig.user@example.test"]
        rehearsal_engine.dispose()

        # Downgrade to c7e3a1f9d2b4 -> drops shared_simulations only, preserves users
        _alembic("downgrade", "c7e3a1f9d2b4")
        rehearsal_engine = create_engine(db_url, connect_args={"check_same_thread": False})
        assert "shared_simulations" not in inspect(rehearsal_engine).get_table_names()
        with rehearsal_engine.connect() as conn:
            emails2 = [r[0] for r in conn.execute(text("SELECT email FROM users")).fetchall()]
            assert emails2 == ["mig.user@example.test"]
        rehearsal_engine.dispose()

        # Re-upgrade cleanly
        _alembic("upgrade", "head")
        _alembic("check")
        rehearsal_engine = create_engine(db_url, connect_args={"check_same_thread": False})
        assert "shared_simulations" in inspect(rehearsal_engine).get_table_names()
        rehearsal_engine.dispose()

    def test_snapshot_preserves_validated_step_count(self, api):
        owner = api
        guest = new_client(api)
        assert register(owner, email="steps.share@example.test", name="GV StepCount").status_code in (200, 201)
        _verify_user("steps.share@example.test", role="teacher")
        assert login(owner, email="steps.share@example.test").status_code == 200

        # Explicit positive client stepCount is persisted and returned in snapshot
        snap = _sample_snapshot(stepCount=11)
        res = owner.post("/api/shares", json={"sourceKey": "history:hist_step_11", "snapshot": snap})
        assert res.status_code == 201
        sid = res.json()["shareId"]
        pub_snap = guest.get(f"/api/shares/{sid}").json()["snapshot"]
        assert pub_snap["stepCount"] == 11

        # Boolean or out-of-range stepCount is ignored gracefully without breaking share creation
        bad_snap = _sample_snapshot(stepCount=True)
        res2 = owner.post("/api/shares", json={"sourceKey": "history:hist_step_bool", "snapshot": bad_snap})
        assert res2.status_code == 201
        pub_snap2 = guest.get(f"/api/shares/{res2.json()['shareId']}").json()["snapshot"]
        assert "stepCount" not in pub_snap2

    def test_create_share_invalid_session_returns_401_not_500(self, api, monkeypatch):
        from app.library import service as library_service

        assert register(api, email="invalid.sess@example.test", name="GV Invalid").status_code in (200, 201)
        _verify_user("invalid.sess@example.test", role="teacher")
        assert login(api, email="invalid.sess@example.test").status_code == 200

        monkeypatch.setattr(library_service, "lock_user_for_library_mutation", lambda db, uid: False)
        res = api.post(
            "/api/shares",
            json={"sourceKey": "history:hist_invalid_sess", "snapshot": _sample_snapshot()},
        )
        assert res.status_code == 401
        assert res.json()["errorCode"] == "SESSION_INVALID"

    def test_multi_plan_history_preserves_selected_verified_alternative_plan(self, api):
        owner = api
        guest = new_client(api)
        assert register(owner, email="altplan.share@example.test", name="GV AltPlan").status_code in (200, 201)
        _verify_user("altplan.share@example.test", role="teacher")
        assert login(owner, email="altplan.share@example.test").status_code == 200

        base_scene = _sample_scene()
        alt_scene = _sample_scene()
        alt_scene["events"][1]["explain"] = "Cách dựng 2 trên máy chủ"

        hist_key = "h_alt_plans_verified"
        assert (
            owner.post(
                "/api/history",
                json={
                    "id": hist_key,
                    "title": "Bài toán đa cách dựng",
                    "simulationId": "geometry-3d",
                    "domain": "geometry",
                    "originalInput": "Cho hình chóp S.ABC hai cách dựng.",
                    "lastCursor": 0,
                    "stepCount": 2,
                    "visualMode": "3d",
                    "envelope": {
                        "status": "ok",
                        "simulation_id": "geometry-3d",
                        "domain": "geometry",
                        "visual_mode": "3d",
                        "title": "Bài toán đa cách dựng",
                        "problem_statement": "Cho hình chóp S.ABC hai cách dựng.",
                        "config": {},
                        "scene3d": base_scene,
                        "alternative_plans": [
                            {"plan_id": "plan-1", "scene3d": base_scene},
                            {"plan_id": "plan-2", "scene3d": alt_scene},
                        ],
                    },
                },
            ).status_code
            == 200
        )

        # Selecting verified plan-2 preserves alt_scene in snapshot
        res_alt = owner.post(
            "/api/shares",
            json={
                "sourceKey": f"history:{hist_key}:alt2",
                "sourceHistoryKey": hist_key,
                "snapshot": _sample_snapshot(scene3d=alt_scene),
            },
        )
        assert res_alt.status_code == 201
        snap_alt = guest.get(f"/api/shares/{res_alt.json()['shareId']}").json()["snapshot"]
        assert snap_alt["scene3d"]["events"][1]["explain"] == "Cách dựng 2 trên máy chủ"

        # Untrusted/tampered client scene NOT in alternative_plans still falls back to server base_scene
        tampered_scene = _sample_scene()
        tampered_scene["events"][1]["explain"] = "Tampered client explanation"
        res_tamp = owner.post(
            "/api/shares",
            json={
                "sourceKey": f"history:{hist_key}:tampered",
                "sourceHistoryKey": hist_key,
                "snapshot": _sample_snapshot(scene3d=tampered_scene),
            },
        )
        assert res_tamp.status_code == 201
        snap_tamp = guest.get(f"/api/shares/{res_tamp.json()['shareId']}").json()["snapshot"]
        assert snap_tamp["scene3d"]["events"][1]["explain"] == "Dựng chóp S.ABC"

    def test_owner_shares_list_case3_lifecycle_and_security(self, api):
        """Case 3 + GET /api/shares: auth, IDOR/spoofing, Case 3 post-history-delete listing & revoke, pagination/filter."""
        owner = api
        other = new_client(api)
        guest = new_client(api)

        assert register(owner, email="case3.owner@example.test", name="Chủ sở hữu A").status_code in (200, 201)
        owner_id = _verify_user("case3.owner@example.test")
        assert login(owner, email="case3.owner@example.test").status_code == 200

        assert register(other, email="case3.other@example.test", name="Người khác B").status_code in (200, 201)
        _verify_user("case3.other@example.test")
        assert login(other, email="case3.other@example.test").status_code == 200

        # 1. Guest & spoofed query param rejected
        g_res = guest.get("/api/shares")
        assert g_res.status_code == 401
        assert "no-store" in g_res.headers.get("cache-control", "")

        spoof_res = other.get(f"/api/shares?ownerUserId={owner_id}")
        assert spoof_res.status_code == 403
        assert spoof_res.json()["errorCode"] == "OWNER_SPOOFING_REJECTED"

        # 2. Suspended & must_change_password accounts rejected
        with accounts_router.SessionLocal() as db:
            from app.persistence.classroom_models import User

            u_other = db.get(User, _verify_user("case3.other@example.test"))
            assert u_other is not None
            u_other.must_change_password = True
            db.commit()
        assert other.get("/api/shares").status_code == 403
        with accounts_router.SessionLocal() as db:
            from app.persistence.classroom_models import User

            u_other = db.get(User, _verify_user("case3.other@example.test"))
            assert u_other is not None
            u_other.must_change_password = False
            db.commit()

        # 3. Case 3: Owner creates history -> creates share (NO save to Personal Library) -> deletes history
        hist_key = "h_case3_only_shared"
        assert (
            owner.post(
                "/api/history",
                json={
                    "id": hist_key,
                    "title": "Hình chóp Case 3 cần quản lý",
                    "simulationId": "geometry-3d",
                    "domain": "geometry",
                    "originalInput": "Cho hình chóp S.ABC Case 3.",
                    "lastCursor": 1,
                    "stepCount": 2,
                    "visualMode": "3d",
                    "envelope": {
                        "status": "ok",
                        "simulation_id": "geometry-3d",
                        "domain": "geometry",
                        "visual_mode": "3d",
                        "title": "Hình chóp Case 3 cần quản lý",
                        "problem_statement": "Cho hình chóp S.ABC Case 3.",
                        "config": {},
                        "scene3d": _sample_scene(),
                    },
                },
            ).status_code
            == 200
        )

        sh1_res = owner.post(
            "/api/shares",
            json={
                "sourceKey": f"history:{hist_key}",
                "sourceHistoryKey": hist_key,
                "snapshot": _sample_snapshot(title="Hình chóp Case 3 cần quản lý"),
            },
        )
        assert sh1_res.status_code == 201
        sh1_id = sh1_res.json()["shareId"]

        # Also create a second share that we revoke right away to test active + revoked sorting/filter
        sh2_res = owner.post(
            "/api/shares",
            json={
                "sourceKey": "inline:second_share_case3",
                "snapshot": _sample_snapshot(title="Lăng trụ thứ hai"),
            },
        )
        assert sh2_res.status_code == 201
        sh2_id = sh2_res.json()["shareId"]
        assert owner.delete(f"/api/shares/{sh2_id}").status_code == 200

        # Delete history entry WITHOUT touching shares (DP-2)
        del_hist = owner.delete(f"/api/history/{hist_key}")
        assert del_hist.status_code == 200

        # Owner list STILL exposes sh1 with sourceHistoryExists=False & sourceHistoryStatus='deleted'
        list_res = owner.get("/api/shares")
        assert list_res.status_code == 200
        assert "no-store" in list_res.headers.get("cache-control", "")
        body = list_res.json()
        assert body["total"] == 2
        assert body["activeCount"] == 1
        assert body["revokedCount"] == 1
        assert [it["shareId"] for it in body["items"]] == [sh1_id, sh2_id]
        assert body["items"][0]["sourceHistoryExists"] is False
        assert body["items"][0]["sourceHistoryStatus"] == "deleted"
        assert body["items"][0]["isRevoked"] is False
        assert body["items"][0]["shareUrlPath"] == f"/s/{sh1_id}"
        assert "snapshot" not in body["items"][0]
        assert body["items"][1]["isRevoked"] is True
        assert body["items"][1]["shareUrlPath"] is None

        # Pagination + status filter + search
        assert len(owner.get("/api/shares?status=active").json()["items"]) == 1
        assert len(owner.get("/api/shares?status=revoked").json()["items"]) == 1
        assert len(owner.get("/api/shares?q=Case%203").json()["items"]) == 1
        p1 = owner.get("/api/shares?limit=1&offset=0").json()
        assert len(p1["items"]) == 1 and p1["hasMore"] is True

        # Account B cannot see or revoke Account A's shares
        other_list = other.get("/api/shares").json()
        assert other_list["total"] == 0 and other_list["items"] == []
        rev_by_b = other.delete(f"/api/shares/{sh1_id}")
        assert rev_by_b.status_code == 403
        assert rev_by_b.json()["errorCode"] == "SHARE_FORBIDDEN"

        # Case 3 completion: Owner revokes sh1 -> public link returns 410, list updates counts
        assert owner.delete(f"/api/shares/{sh1_id}").status_code == 200
        assert guest.get(f"/api/shares/{sh1_id}").status_code == 410
        after_rev = owner.get("/api/shares").json()
        assert after_rev["activeCount"] == 0
        assert after_rev["revokedCount"] == 2

    def test_same_content_reuses_link_and_changed_content_creates_new_revision_preserving_previous(self, api):
        owner = api
        guest = new_client(api)

        assert register(owner, email="rev.owner@example.test", name="GV Revision").status_code in (200, 201)
        _verify_user("rev.owner@example.test", role="teacher")
        assert login(owner, email="rev.owner@example.test").status_code == 200

        rev1_snap = _sample_snapshot(
            title="Chóp S.ABC (Bản 1)",
            stepOverrides={"sol_SABC": "Bước dựng bản 1"},
            presentation={
                "stepIndex": 0,
                "cameraPose": {"position": [5.0, 5.0, 5.0], "target": [0.0, 0.0, 0.0]},
            },
        )
        res1 = owner.post("/api/shares", json={"sourceKey": "inline:rev_case", "snapshot": rev1_snap})
        assert res1.status_code == 201
        share_id_1 = res1.json()["shareId"]

        # Same content (including sub-millimeter camera pose jitter) reuses exact active link (200)
        rev1_jitter = _sample_snapshot(
            title="Chóp S.ABC (Bản 1)",
            stepOverrides={"sol_SABC": "Bước dựng bản 1"},
            presentation={
                "stepIndex": 0,
                "cameraPose": {"position": [5.0002, 4.9998, 5.0001], "target": [-0.0001, 0.0001, 0.0]},
            },
        )
        res1_repeat = owner.post("/api/shares", json={"sourceKey": "inline:rev_case", "snapshot": rev1_jitter})
        assert res1_repeat.status_code == 200
        assert res1_repeat.json()["shareId"] == share_id_1

        # Editing shared content (Revision 2 under same sourceKey) creates NEW share_id_2 while keeping Revision 1 live
        rev2_scene = _sample_scene()
        rev2_scene["events"][1]["explain"] = "Bước dựng chóp bản 2 đã cập nhật"
        rev2_snap = _sample_snapshot(
            title="Chóp S.ABC (Bản 2)",
            scene3d=rev2_scene,
            stepOverrides={"sol_SABC": "Bước dựng bản 2"},
            presentation={
                "stepIndex": 1,
                "cameraPose": {"position": [6.5, 4.0, 5.5], "target": [0.0, 0.0, 0.5]},
            },
        )
        res2 = owner.post("/api/shares", json={"sourceKey": "inline:rev_case", "snapshot": rev2_snap})
        assert res2.status_code == 201
        share_id_2 = res2.json()["shareId"]
        assert share_id_2 != share_id_1

        # Repeating Revision 2 reuses share_id_2 without creating a third row
        res2_repeat = owner.post("/api/shares", json={"sourceKey": "inline:rev_case", "snapshot": rev2_snap})
        assert res2_repeat.status_code == 200
        assert res2_repeat.json()["shareId"] == share_id_2

        with accounts_router.SessionLocal() as db:
            rev_rows = db.execute(
                select(SharedSimulation).where(SharedSimulation.source_key == "inline:rev_case")
            ).scalars().all()
            assert len(rev_rows) == 2

        # Both Revision 1 and Revision 2 public URLs remain readable with their own immutable snapshots
        read1 = guest.get(f"/api/shares/{share_id_1}")
        assert read1.status_code == 200
        assert read1.json()["title"] == "Chóp S.ABC (Bản 1)"
        assert read1.json()["snapshot"]["stepOverrides"]["sol_SABC"] == "Bước dựng bản 1"
        assert read1.json()["snapshot"]["presentation"]["stepIndex"] == 0

        read2 = guest.get(f"/api/shares/{share_id_2}")
        assert read2.status_code == 200
        assert read2.json()["title"] == "Chóp S.ABC (Bản 2)"
        assert read2.json()["snapshot"]["stepOverrides"]["sol_SABC"] == "Bước dựng bản 2"
        assert read2.json()["snapshot"]["scene3d"]["events"][1]["explain"] == "Bước dựng chóp bản 2 đã cập nhật"
        assert read2.json()["snapshot"]["presentation"]["stepIndex"] == 1

    def test_share_and_library_preserve_dynamic_construction_plan_and_default_3d_mode(self, api):
        """Sharing/saving a multi-plan Dynamic Construction history row must NOT downgrade to legacy Route D scene3d
        when client_scene was student-projected, must preserve alternativePlans, and must default visualMode to '3d'."""
        from app.ai.response_projection import project_scene3d_for_student
        from app.accounts.history_refresh import count_scene_steps, scene3d_content_digest
        from app.library.service import _extract_valid_geometry_scene3d

        owner = api
        guest = new_client(api)
        assert register(owner, email="parity.share@example.test", name="Học sinh Parity").status_code in (200, 201)
        _verify_user("parity.share@example.test")
        assert login(owner, email="parity.share@example.test").status_code == 200

        legacy_scene = _sample_scene()
        legacy_scene["events"][0]["explain"] = "LEGACY_ROUTE_D_SCENE"

        plan0_scene = _sample_scene()
        plan0_scene["objects"].append(
            {
                "id": "q_secret",
                "type": "quantity",
                "label": "Đáp số ẩn",
                "origin": "derived",
                "producer": "measure.volume",
                "value": "42",
                "exact": "42",
                "depends": ["sol_SABC"],
                "measured_quantity": {"producer": "measure.volume", "subject_ids": ["sol_SABC"]},
            }
        )
        plan0_scene["events"].append({"step": 2, "reveal": ["pt_S"], "explain": "DYNAMIC_PLAN_0_STEP"})
        plan1_scene = _sample_scene()
        plan1_scene["events"].append({"step": 2, "reveal": ["pt_A"], "explain": "DYNAMIC_PLAN_1_STEP"})

        envelope = {
            "simulation_id": "geometry-3d",
            "domain": "geometry",
            "title": "Chóp đa phương án",
            "scene3d": legacy_scene,
            "alternative_plans": [
                {"plan_id": "p0", "method_label": "Phương án 1", "scene3d": plan0_scene},
                {"plan_id": "p1", "method_label": "Phương án 2", "scene3d": plan1_scene},
            ],
        }
        # Save history WITHOUT specifying visualMode="2d" (should default to "3d")
        hist_resp = owner.post(
            "/api/history",
            json={
                "id": "hist_multiplan_parity",
                "title": "Chóp đa phương án",
                "simulationId": "geometry-3d",
                "domain": "geometry",
                "envelope": envelope,
                "originalInput": "Cho hình chóp S.ABC có đáy ABC đều cạnh a.",
            },
        )
        assert hist_resp.status_code in (200, 201), hist_resp.text
        hist_list = owner.get("/api/history").json()["items"]
        saved_hist = next(x for x in hist_list if x["id"] == "hist_multiplan_parity")
        assert saved_hist["visualMode"] == "3d", saved_hist

        # Library & history_refresh helpers must read active alternative_plans[0].scene3d (3 steps), NOT stale legacy_scene (2 steps)
        extracted = _extract_valid_geometry_scene3d(envelope, "geometry")
        assert extracted is not None
        assert len(extracted["events"]) == 3
        assert count_scene_steps(envelope) == 3
        assert scene3d_content_digest(envelope) == scene3d_content_digest({"scene3d": plan0_scene})

        # Client shares the student-projected plan1_scene from history: backend must match plan1_scene (NOT downgrade to legacy_scene)
        projected_plan1 = project_scene3d_for_student(plan1_scene)
        share_res = owner.post(
            "/api/shares",
            json={
                "sourceKey": "history:hist_multiplan_parity",
                "sourceHistoryKey": "hist_multiplan_parity",
                "snapshot": _sample_snapshot(
                    title="Chóp đa phương án",
                    scene3d=projected_plan1,
                ),
            },
        )
        assert share_res.status_code in (200, 201), share_res.text
        share_id = share_res.json()["shareId"]
        public_snap = guest.get(f"/api/shares/{share_id}").json()["snapshot"]
        assert any(
            ev.get("explain") == "DYNAMIC_PLAN_1_STEP"
            for ev in (public_snap["scene3d"].get("events") or ())
        ), public_snap["scene3d"]["events"]
        assert isinstance(public_snap.get("alternativePlans"), list) and len(public_snap["alternativePlans"]) == 2


def test_all_get_caller_dependencies_enforce_function_scope_ast_and_runtime():
    """Every `get_caller` dependency across `backend/app/` must use `scope="function"` so post-yield
    `db.commit()` completes strictly BEFORE Uvicorn sends HTTP response headers."""
    import ast
    from pathlib import Path
    from fastapi.routing import APIRoute
    import app.main as main_mod

    app_root = Path(__file__).resolve().parent.parent / "app"
    bare_sites: list[str] = []
    for py_file in sorted(app_root.rglob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            fn_name = (
                node.func.id
                if isinstance(node.func, ast.Name)
                else (node.func.attr if isinstance(node.func, ast.Attribute) else "")
            )
            if fn_name != "Depends" or not node.args:
                continue
            arg0 = node.args[0]
            dep_name = (
                arg0.id
                if isinstance(arg0, ast.Name)
                else (arg0.attr if isinstance(arg0, ast.Attribute) else "")
            )
            if dep_name != "get_caller":
                continue
            scope_kw = next((kw for kw in node.keywords if kw.arg == "scope"), None)
            is_function_scope = (
                scope_kw is not None
                and isinstance(scope_kw.value, ast.Constant)
                and scope_kw.value.value == "function"
            )
            if not is_function_scope:
                bare_sites.append(f"{py_file.relative_to(app_root)}:{node.lineno}")
    assert bare_sites == [], f"Found bare Depends(get_caller) without scope='function': {bare_sites}"

    # Runtime verification on compiled FastAPI route dependants
    checked_routes: list[str] = []
    bad_routes: list[tuple[str, object]] = []

    def _walk_deps(route_label: str, dependant) -> None:
        for dep in getattr(dependant, "dependencies", ()) or ():
            if dep.call is accounts_router.get_caller:
                checked_routes.append(route_label)
                if getattr(dep, "scope", None) != "function":
                    bad_routes.append((route_label, getattr(dep, "scope", None)))
            _walk_deps(route_label, dep)

    def _walk_routes(routes) -> None:
        for route in routes:
            if isinstance(route, APIRoute):
                _walk_deps(f"{sorted(route.methods)} {route.path}", route.dependant)
            sub_router = getattr(route, "original_router", None)
            if sub_router is not None and hasattr(sub_router, "routes"):
                _walk_routes(sub_router.routes)
            elif hasattr(route, "routes") and route.routes:
                _walk_routes(route.routes)

    _walk_routes(main_mod.app.routes)

    assert len(checked_routes) >= 44, f"Expected >=44 get_caller routes, found {len(checked_routes)}"
    assert bad_routes == [], f"Routes with non-function get_caller scope: {bad_routes}"


class _LoopbackHttpClient:
    """Minimal real-TCP HTTP/1.1 keep-alive client over `http.client` (avoids TestClient & offline httpx hook)."""

    def __init__(self, port: int, cookies: dict[str, str] | None = None, timeout: float = 10.0) -> None:
        self._port = port
        self._cookies = dict(cookies or {})
        self._timeout = timeout
        self._conn = None

    def __enter__(self):
        import http.client

        self._conn = http.client.HTTPConnection("127.0.0.1", self._port, timeout=self._timeout)
        return self

    def __exit__(self, *args):
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def request(self, method: str, path: str, json_body: dict | None = None) -> tuple[int, str]:
        headers: dict[str, str] = {"Connection": "keep-alive"}
        if self._cookies:
            headers["Cookie"] = "; ".join(f"{k}={v}" for k, v in self._cookies.items())
        body_bytes = None
        if json_body is not None:
            body_bytes = json.dumps(json_body).encode("utf-8")
            headers["Content-Type"] = "application/json"
            headers["Content-Length"] = str(len(body_bytes))
        assert self._conn is not None
        self._conn.request(method, path, body=body_bytes, headers=headers)
        resp = self._conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        status = resp.status
        if resp.will_close or status >= 500:
            self._conn.close()
            import http.client

            self._conn = http.client.HTTPConnection("127.0.0.1", self._port, timeout=self._timeout)
        return status, raw


def _run_ephemeral_uvicorn(asgi_app):
    """Context manager running real Uvicorn on an ephemeral 127.0.0.1 TCP port (not TestClient)."""
    import contextlib
    import socket
    import threading
    import time
    import uvicorn

    @contextlib.contextmanager
    def _cm():
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.listen(64)

        config = uvicorn.Config(asgi_app, host="127.0.0.1", port=port, log_level="warning")
        server = uvicorn.Server(config)
        server.install_signal_handlers = lambda: None
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10.0
            while not server.started:
                if time.monotonic() > deadline:
                    raise RuntimeError("Ephemeral uvicorn failed to start within 10s")
                time.sleep(0.02)
            yield port
        finally:
            server.should_exit = True
            thread.join(timeout=10.0)
            try:
                sock.close()
            except OSError:
                pass

    return _cm()


def test_real_uvicorn_tcp_read_your_own_writes_commit_before_response_and_commit_failure_returns_500(
    api, monkeypatch
):
    """Real Uvicorn over TCP (not TestClient): proves get_caller() commits strictly BEFORE HTTP headers
    are transmitted, immediate read-your-own-writes succeed, and a teardown commit failure returns 500
    (never 200/201) with clean rollback."""
    import time
    import app.main as main_mod

    # Register & login a verified user via existing api fixture
    with new_client(api) as c_owner:
        r_reg = register(c_owner, email="uv.owner@example.test", name="UV Owner")
        assert r_reg.status_code == 200, r_reg.text
        uid = int(r_reg.json()["user"]["id"])
        with accounts_router.SessionLocal() as db:
            from app.accounts import tokens as account_tokens
            from app.persistence.classroom_models import User

            u = db.get(User, uid)
            assert u is not None
            account_tokens.mark_email_verified(db, u, method="test")
            db.commit()
        assert login(c_owner, email="uv.owner@example.test").status_code == 200
        owner_cookies = dict(c_owner.cookies)

    orig_session_factory = accounts_router.SessionLocal
    events: list[str] = []
    slow_commit = {"enabled": False}
    fail_next_commit = {"enabled": False, "rolled_back": False}

    class _TrackedSession:
        def __init__(self, inner):
            self._inner = inner

        def commit(self):
            if fail_next_commit["enabled"]:
                fail_next_commit["enabled"] = False
                raise RuntimeError("simulated_teardown_commit_failure")
            if slow_commit["enabled"]:
                time.sleep(0.12)
            res = self._inner.commit()
            if slow_commit["enabled"]:
                events.append("commit_finished")
            return res

        def rollback(self):
            fail_next_commit["rolled_back"] = True
            return self._inner.rollback()

        def __getattr__(self, item):
            return getattr(self._inner, item)

        def __enter__(self):
            self._inner.__enter__()
            return self

        def __exit__(self, *args):
            return self._inner.__exit__(*args)

    def _wrapped_session_local():
        return _TrackedSession(orig_session_factory())

    monkeypatch.setattr(accounts_router, "SessionLocal", _wrapped_session_local)

    with _run_ephemeral_uvicorn(main_mod.app) as port:
        with _LoopbackHttpClient(port, owner_cookies) as owner, _LoopbackHttpClient(port) as guest:
            # 1. POST /api/shares -> immediate GET /api/shares/{id} returns 200
            st, raw = owner.request(
                "POST",
                "/api/shares",
                {"sourceKey": "sample:uv-tcp-1", "snapshot": _sample_snapshot(title="Uvicorn TCP Share")},
            )
            assert st == 201, raw
            share_id = json.loads(raw)["shareId"]
            st_g, raw_g = guest.request("GET", f"/api/shares/{share_id}")
            assert st_g == 200, raw_g

            # 2. POST /api/library/saved -> immediate GET /api/library/saved includes canonical saved item
            st_s, raw_s = owner.request(
                "POST",
                "/api/library/saved",
                {"sourceKind": "public_sample", "sourceRef": "chop-thiet-dien-ba-diem"},
            )
            assert st_s == 201, raw_s
            saved_item = json.loads(raw_s)["item"]
            saved_id = int(saved_item["id"])
            saved_ref = saved_item["sourceRef"]
            st_l, raw_l = owner.request("GET", "/api/library/saved")
            assert st_l == 200, raw_l
            assert any(i["sourceRef"] == saved_ref for i in json.loads(raw_l)["items"]), raw_l

            # 3. Slow teardown commit on DELETE /api/shares/{id}: commit MUST finish BEFORE HTTP response arrives
            events.clear()
            slow_commit["enabled"] = True
            st_d, raw_d = owner.request("DELETE", f"/api/shares/{share_id}")
            events.append("response_received")
            slow_commit["enabled"] = False
            assert st_d == 200, raw_d
            assert events == ["commit_finished", "response_received"], (
                f"Expected teardown commit BEFORE response transmission, got {events}"
            )
            st_gone, _ = guest.request("GET", f"/api/shares/{share_id}")
            assert st_gone == 410

            # 4. Teardown commit failure on DELETE /api/library/saved/{id} MUST return 500 (never 200) and roll back cleanly
            fail_next_commit["enabled"] = True
            fail_next_commit["rolled_back"] = False
            st_err, raw_err = owner.request("DELETE", f"/api/library/saved/{saved_id}")
            assert st_err == 500, f"Expected 500 on commit failure, got {st_err}: {raw_err}"
            assert fail_next_commit["rolled_back"] is True
            st_l2, raw_l2 = owner.request("GET", "/api/library/saved")
            assert st_l2 == 200, raw_l2
            assert any(i["sourceRef"] == saved_ref for i in json.loads(raw_l2)["items"]), raw_l2
