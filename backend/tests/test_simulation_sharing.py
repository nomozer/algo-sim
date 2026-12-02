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
        from app.persistence.classroom_models import User

        u = db.execute(select(User).where(User.email == email)).scalar_one()
        u.role = role
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
        if meta is None:
            meta = UserAccountMeta(user_id=u.id, status=status, email_verified=True)
            db.add(meta)
        else:
            meta.status = status
            meta.email_verified = True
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

        # Rate limiting check
        monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "2")
        accounts_router._AUTH_RATE_BUCKETS.clear()
        assert client.get(f"/api/shares/{sid}").status_code in (404, 422, 200)
        assert client.get(f"/api/shares/{sid}").status_code in (404, 422, 200)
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

        # Concurrent share creation on a new key must succeed without duplicate or error
        def _create_one(_idx: int) -> int:
            r = teacher.post(
                "/api/shares",
                json={"sourceKey": "concurrent:case1", "snapshot": _sample_snapshot()},
            )
            return r.status_code

        with ThreadPoolExecutor(max_workers=4) as pool:
            codes = list(pool.map(_create_one, range(4)))
        assert all(c in (200, 201) for c in codes)
        concurrent_id = teacher.get("/api/shares/state?sourceKey=concurrent:case1").json()["shareId"]
        assert concurrent_id is not None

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

        # Upgrade to new head e1b4c9d7a2f8 -> table created, existing user preserved, schema check clean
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
