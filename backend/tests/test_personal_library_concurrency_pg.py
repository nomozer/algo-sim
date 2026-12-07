# -*- coding: utf-8 -*-
"""Controlled PostgreSQL 16 concurrency, lock-ordering, capacity (DP-4), and security tests for Personal Library (AC5)."""

from __future__ import annotations

import importlib
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.accounts import router as accounts_router
from app.library import service as library_service
from app.persistence.classroom_models import LearningHistoryEntry, User, UserAccountMeta
from app.persistence.db import _now
from app.persistence.library_models import SavedSimulation
from app.persistence.sharing_models import SharedSimulation
from app.sharing.snapshot import SHARE_SNAPSHOT_SCHEMA_VERSION
from tests.conftest_classroom import TEST_PASSWORD
from tests.test_postgres_integration import _alembic, pg_container  # noqa: F401

pytestmark = pytest.mark.postgres


def _scene(title: str = "Hình chóp S.ABC") -> dict:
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
            {"step": 0, "reveal": ["pt_A", "pt_B", "pt_C"], "explain": "Dựng đáy"},
            {"step": 1, "reveal": ["pt_S", "sol_SABC"], "explain": f"Dựng {title}"},
        ],
        "free_objects": [],
    }


def _history_body(key: str, title: str = "Hình chóp S.ABC", statement: str | None = None) -> dict:
    stmt = statement or f"Cho {title} đều cạnh bằng 4."
    sc = _scene(title)
    return {
        "id": key,
        "sampleId": None,
        "title": title,
        "simulationId": "generic.semantic_program",
        "domain": "geometry",
        "envelope": {
            "status": "ok",
            "simulation_id": "generic.semantic_program",
            "domain": "geometry",
            "title": title,
            "problem_statement": stmt,
            "scene3d": sc,
            "config": {"spec_version": "1.0", "title": title, "frames": [], "view_steps": []},
        },
        "originalInput": stmt,
        "lastCursor": 1,
        "stepCount": 2,
        "visualMode": "3d",
    }


def _share_body(source_key: str, title: str, hist_key: str | None = None) -> dict:
    return {
        "sourceKey": source_key,
        "sourceHistoryKey": hist_key,
        "snapshot": {
            "schemaVersion": SHARE_SNAPSHOT_SCHEMA_VERSION,
            "title": title,
            "problemStatement": f"Cho {title} có đáy đều.",
            "simulationId": "generic.semantic_program",
            "domain": "geometry",
            "scene3d": _scene(title),
        },
    }


def _register_and_verify(client: TestClient, SessionCls, *, email: str, name: str, role: str = "student") -> int:
    from app.accounts import tokens as account_tokens

    r = client.post(
        "/api/auth/register",
        json={"email": email, "displayName": name, "password": TEST_PASSWORD},
    )
    assert r.status_code in (200, 201), r.text
    with SessionCls() as db:
        u = db.execute(select(User).where(User.email == email)).scalar_one()
        u.role = role
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == u.id)).scalar_one_or_none()
        if meta is None:
            db.add(UserAccountMeta(user_id=u.id, status="active"))
        else:
            meta.status = "active"
        account_tokens.mark_email_verified(db, u, method="test")
        db.commit()
        return u.id


@pytest.fixture()
def pg_app(pg_container, monkeypatch):  # noqa: F811
    url = pg_container["url"]
    up = _alembic(["upgrade", "head"], url)
    assert up.returncode == 0, up.stderr
    engine = create_engine(url, pool_pre_ping=True, pool_size=12, max_overflow=16)
    with engine.begin() as conn:
        for tbl in (
            "saved_simulations",
            "shared_simulations",
            "learning_history_entries",
            "auth_tokens",
            "email_verifications",
            "auth_sessions",
            "user_account_meta",
            "admin_audit_logs",
            "admin_analysis_telemetry",
            "analysis_usage_ledger",
            "admin_notification_states",
            "users",
        ):
            conn.execute(text(f"DELETE FROM {tbl}"))
    PgSession = sessionmaker(bind=engine, autoflush=False)
    import app.main as main_mod

    monkeypatch.setattr(accounts_router, "SessionLocal", PgSession)
    monkeypatch.setattr(main_mod, "SessionLocal", PgSession)
    monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "200")
    monkeypatch.setenv("AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS", "1000")
    accounts_router._AUTH_RATE_BUCKETS.clear()
    try:
        yield main_mod.app, engine, PgSession
    finally:
        accounts_router._AUTH_RATE_BUCKETS.clear()
        engine.dispose()


def test_ac5_headers_solid_family_inference_and_cross_account_isolation(pg_app):
    app, _eng, PgSession = pg_app
    with TestClient(app) as teacher, TestClient(app) as student_a, TestClient(app) as student_b:
        _register_and_verify(teacher, PgSession, email="gv.iso@algosim.edu.vn", name="GV", role="teacher")
        stu_a_id = _register_and_verify(student_a, PgSession, email="hs.a@algosim.edu.vn", name="HS A")
        _register_and_verify(student_b, PgSession, email="hs.b@algosim.edu.vn", name="HS B")

        # Personal history without explicit scene3d.solid_family -> infers family from Vietnamese title
        assert teacher.post("/api/history", json=_history_body("h-pyr", "Hình chóp S.ABCD")).status_code == 200
        sv_t = teacher.post(
            "/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "h-pyr"}
        )
        assert sv_t.status_code == 201
        assert sv_t.headers.get("X-Robots-Tag") == "noindex, nofollow"
        assert "no-store" in (sv_t.headers.get("Cache-Control") or "")
        assert sv_t.json()["item"]["solidFamily"] == "pyramid"

        # GET headers also enforce noindex & no-store
        ls_res = teacher.get("/api/library/saved")
        assert ls_res.status_code == 200
        assert ls_res.headers.get("X-Robots-Tag") == "noindex, nofollow"
        assert "no-store" in (ls_res.headers.get("Cache-Control") or "")

        # Cross-account isolation: spoofing & IDOR rejected cleanly
        sv_a = student_a.post(
            "/api/library/saved",
            json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"},
        )
        assert sv_a.status_code == 201
        sv_a_id = sv_a.json()["item"]["id"]
        assert student_b.get(f"/api/library/saved/{sv_a_id}/open").status_code == 404
        assert student_b.delete(f"/api/library/saved/{sv_a_id}").status_code == 404
        spoof = student_b.post(
            "/api/library/saved",
            json={"sourceKind": "public_sample", "sourceRef": "cube-hexagonal-plane-section", "userId": stu_a_id},
        )
        assert spoof.status_code == 403
        assert spoof.json()["errorCode"] == "OWNER_SPOOFING_REJECTED"


def test_ac5_controlled_save_vs_revoke_race_and_admin_teacher_delete_at_rest_scrub(pg_app):
    app, engine, PgSession = pg_app
    with TestClient(app) as teacher, TestClient(app) as student, TestClient(app) as admin:
        teacher_id = _register_and_verify(teacher, PgSession, email="gv.race@algosim.edu.vn", name="GV Race", role="teacher")
        student_id = _register_and_verify(student, PgSession, email="hs.race@algosim.edu.vn", name="HS Race")
        _register_and_verify(admin, PgSession, email="ad.race@algosim.edu.vn", name="Admin", role="admin")

        # Part A: Controlled interleaving — pause inside save_simulation right after reading SharedSimulation
        # so Teacher runs DELETE /api/shares/{share_id} concurrently.
        secret_title = "Đề kiểm tra riêng tư GV 2026"
        sh = teacher.post("/api/shares", json=_share_body("personal:race-1", secret_title)).json()
        share_id = sh["shareId"]

        student_selected = threading.Event()
        results: dict[str, int] = {}
        orig_extract = library_service._extract_solid_family_and_steps

        def _hooked_extract(scene_obj, fallback_steps=0, title=""):
            if fallback_steps == 0 and not student_selected.is_set():
                student_selected.set()
                time.sleep(0.35)
            return orig_extract(scene_obj, fallback_steps, title)

        library_service._extract_solid_family_and_steps = _hooked_extract
        try:
            def _do_student_save():
                r = student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": share_id})
                results["save"] = r.status_code

            def _do_teacher_revoke():
                assert student_selected.wait(timeout=3.0), "Student did not reach SharedSimulation read in time"
                r = teacher.delete(f"/api/shares/{share_id}")
                results["revoke"] = r.status_code

            with ThreadPoolExecutor(max_workers=2) as pool:
                f1 = pool.submit(_do_student_save)
                f2 = pool.submit(_do_teacher_revoke)
                f1.result(timeout=8.0)
                f2.result(timeout=8.0)
        finally:
            library_service._extract_solid_family_and_steps = orig_extract

        assert results["revoke"] == 200
        assert results["save"] in (201, 410)
        with PgSession() as db:
            saved_rows = db.execute(
                select(SavedSimulation).where(
                    SavedSimulation.user_id == student_id,
                    SavedSimulation.source_kind == "shared_link",
                    SavedSimulation.source_ref == share_id,
                )
            ).scalars().all()
            if results["save"] == 201:
                assert len(saved_rows) == 1
                row = saved_rows[0]
                # Even AT REST in PG16 (without touching GET /open), private metadata MUST already be scrubbed!
                assert row.title_snapshot == ""
                assert row.simulation_id == ""
                assert row.solid_family is None
                assert row.step_count == 0
                assert student.get(f"/api/library/saved/{row.id}/open").status_code == 410
            else:
                assert len(saved_rows) == 0

        # Part B: Reverse interleaving — Teacher deletes teacher account after Student saved an active share;
        # Admin user deletion MUST scrub Student's saved_simulations metadata at rest too!
        secret_title_2 = "Đề mật khác của GV trước khi xóa tài khoản"
        sh2 = teacher.post("/api/shares", json=_share_body("personal:race-2", secret_title_2)).json()
        share_id_2 = sh2["shareId"]
        sv2 = student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": share_id_2})
        assert sv2.status_code == 201
        sv2_id = sv2.json()["item"]["id"]

        del_teacher = admin.delete(f"/api/admin/users/{teacher_id}")
        assert del_teacher.status_code == 200
        with PgSession() as db:
            row2 = db.execute(select(SavedSimulation).where(SavedSimulation.id == sv2_id)).scalar_one()
            assert row2.title_snapshot == ""
            assert row2.simulation_id == ""
            assert row2.solid_family is None
            assert row2.step_count == 0
            assert db.execute(select(SharedSimulation).where(SharedSimulation.owner_user_id == teacher_id)).scalars().all() == []


def test_ac5_save_unsave_vs_lru_delete_and_rename_reopen_races(pg_app):
    app, engine, PgSession = pg_app
    with TestClient(app) as client, TestClient(app) as fresh_client:
        uid = _register_and_verify(client, PgSession, email="lru.pg@algosim.edu.vn", name="LRU PG")

        # Seed 30 initial history entries cleanly
        with PgSession() as db:
            now = _now()
            for idx in range(30):
                key = f"pg-hist-{idx:02d}"
                db.add(
                    LearningHistoryEntry(
                        user_id=uid,
                        history_key=key,
                        sample_id=None,
                        title=f"Bài lịch sử {idx:02d}",
                        simulation_id="generic.semantic_program",
                        domain="geometry",
                        envelope_json=json.dumps(_history_body(key, f"Bài lịch sử {idx:02d}")["envelope"], ensure_ascii=False),
                        original_input=f"Đề {idx:02d}",
                        last_cursor=1,
                        step_count=2,
                        visual_mode="3d",
                        created_at=now,
                        updated_at=now,
                        last_viewed_at=now,
                    )
                )
            db.commit()

        # 1. Race Save (pg-hist-00) vs LRU eviction (pg-hist-30) + PATCH touch (pg-hist-29):
        # serialized by per-user PG row lock -> zero 5xx, zero deadlocks, either Save wins (201) or Evict wins first (404).
        barrier = threading.Barrier(3)
        race_res: dict[str, int] = {}

        def _save_00():
            barrier.wait(timeout=5.0)
            race_res["save"] = client.post(
                "/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "pg-hist-00"}
            ).status_code

        def _push_new_31():
            barrier.wait(timeout=5.0)
            race_res["upsert"] = client.post("/api/history", json=_history_body("pg-hist-30", "Bài mới 30")).status_code

        def _patch_29():
            barrier.wait(timeout=5.0)
            race_res["patch"] = client.patch("/api/history/pg-hist-29", json={"lastCursor": 0}).status_code

        with ThreadPoolExecutor(max_workers=3) as pool:
            futs = [pool.submit(_save_00), pool.submit(_push_new_31), pool.submit(_patch_29)]
            for f in futs:
                f.result(timeout=8.0)
        assert race_res["upsert"] == 200 and race_res["patch"] == 200
        assert race_res["save"] in (200, 201, 404)

        # Guarantee deterministic saved personal_history ref on pg-hist-01 before 2 more pushes
        sv_01 = client.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "pg-hist-01"})
        assert sv_01.status_code in (200, 201)
        saved_01_id = sv_01.json()["item"]["id"]

        # Push 2 more so pg-hist-01 drops out of top 30 yet remains in Saved Library & DB
        assert client.post("/api/history", json=_history_body("pg-hist-31", "Bài mới 31")).status_code == 200
        assert client.post("/api/history", json=_history_body("pg-hist-32", "Bài mới 32")).status_code == 200
        assert len(client.get("/api/history").json()["items"]) == 30
        saved_items = [x for x in client.get("/api/library/saved").json()["items"] if x["id"] == saved_01_id]
        assert len(saved_items) == 1

        # 2. Rename pg-hist-01 via POST /api/history & verify fresh client sees synced live title & consistent statement/scene3d
        assert (
            client.post(
                "/api/history",
                json=_history_body("pg-hist-01", "Tên đã đổi sau khi lưu", statement="Cho hình chóp S.ABC có SA ⊥ (ABC)."),
            ).status_code
            == 200
        )
        assert fresh_client.post("/api/auth/login", json={"email": "lru.pg@algosim.edu.vn", "password": TEST_PASSWORD}).status_code == 200
        fresh_list = [x for x in fresh_client.get("/api/library/saved").json()["items"] if x["id"] == saved_01_id]
        assert fresh_list[0]["title"] == "Tên đã đổi sau khi lưu"
        opened = fresh_client.get(f"/api/library/saved/{saved_01_id}/open").json()
        assert opened["item"]["title"] == "Tên đã đổi sau khi lưu"
        assert opened["item"]["originalInput"] == "Cho hình chóp S.ABC có SA ⊥ (ABC)."
        assert opened["item"]["envelope"]["problem_statement"] == "Cho hình chóp S.ABC có SA ⊥ (ABC)."

        # Push 33 again so pg-hist-01 drops back below 30 recents, then race Unsave vs new History upsert
        for j in range(33, 66):
            with PgSession() as db:
                db.add(
                    LearningHistoryEntry(
                        user_id=uid,
                        history_key=f"pg-fill-{j}",
                        sample_id=None,
                        title=f"Fill {j}",
                        simulation_id="generic.semantic_program",
                        domain="geometry",
                        envelope_json=json.dumps(_history_body(f"pg-fill-{j}")["envelope"], ensure_ascii=False),
                        original_input=f"Fill {j}",
                        last_cursor=1,
                        step_count=2,
                        visual_mode="3d",
                        created_at=_now(),
                        updated_at=_now(),
                        last_viewed_at=_now(),
                    )
                )
                db.commit()
        client.post("/api/history", json=_history_body("pg-prune-trigger", "Prune Trigger"))
        assert client.get(f"/api/library/saved/{saved_01_id}/open").status_code == 200

        # 3. Race Unsave vs new History upsert
        b2 = threading.Barrier(2)
        u_codes: list[int] = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            fu = pool.submit(lambda: (b2.wait(timeout=5.0), u_codes.append(client.delete(f"/api/library/saved/{saved_01_id}").status_code)))
            fh = pool.submit(lambda: (b2.wait(timeout=5.0), u_codes.append(client.post("/api/history", json=_history_body("pg-hist-unsave-race", "After Unsave")).status_code)))
            fu.result(timeout=8.0)
            fh.result(timeout=8.0)
        assert u_codes == [200, 200]
        with PgSession() as db:
            rem_rows = db.execute(select(LearningHistoryEntry).where(LearningHistoryEntry.user_id == uid)).scalars().all()
            expected_max = 31 if race_res["save"] in (200, 201) else 30
            assert len(rem_rows) == expected_max

        # 4. Race Save vs Delete original personal problem under new non-cascading DP-2 -> ZERO deadlocks, ZERO orphans!
        assert client.post("/api/history", json=_history_body("pg-del-race", "Xóa đồng thời")).status_code == 200
        b3 = threading.Barrier(2)
        r_save_del: dict[str, int] = {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            fs = pool.submit(lambda: r_save_del.__setitem__("save", (b3.wait(timeout=5.0), client.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "pg-del-race"}).status_code)[1]))
            fd = pool.submit(lambda: r_save_del.__setitem__("del", (b3.wait(timeout=5.0), client.delete("/api/history/pg-del-race").status_code)[1]))
            fs.result(timeout=8.0)
            fd.result(timeout=8.0)
        assert r_save_del["del"] == 200
        assert r_save_del["save"] in (201, 404)
        assert "pg-del-race" not in [x["id"] for x in client.get("/api/history").json()["items"]]
        with PgSession() as db:
            saved_rows_race = db.execute(
                select(SavedSimulation).where(
                    SavedSimulation.user_id == uid,
                    SavedSimulation.source_kind == "personal_history",
                    SavedSimulation.source_ref == "pg-del-race",
                )
            ).scalars().all()
            hist_rows_race = db.execute(
                select(LearningHistoryEntry).where(
                    LearningHistoryEntry.user_id == uid,
                    LearningHistoryEntry.history_key == "pg-del-race",
                )
            ).scalars().all()
            if r_save_del["save"] == 201:
                assert len(saved_rows_race) == 1
                assert len(hist_rows_race) == 1
                assert hist_rows_race[0].history_hidden_at is not None
                saved_race_id = saved_rows_race[0].id
            else:
                assert saved_rows_race == []
                assert hist_rows_race == []
                saved_race_id = None
        if saved_race_id is not None:
            assert client.get(f"/api/library/saved/{saved_race_id}/open").status_code == 200
            assert client.delete(f"/api/library/saved/{saved_race_id}").status_code == 200
            with PgSession() as db:
                assert (
                    db.execute(
                        select(LearningHistoryEntry).where(
                            LearningHistoryEntry.user_id == uid,
                            LearningHistoryEntry.history_key == "pg-del-race",
                        )
                    ).scalars().all()
                    == []
                )


def test_ac5_capacity_99_100_101_duplicate_retry_and_admin_delete_race(pg_app, monkeypatch):
    app, _eng, PgSession = pg_app
    monkeypatch.setenv("PERSONAL_LIBRARY_MAX_ITEMS", "100")

    with TestClient(app) as client_a, TestClient(app) as client_b, TestClient(app) as admin:
        uid_a = _register_and_verify(client_a, PgSession, email="cap100.a@algosim.edu.vn", name="Cap A")
        _register_and_verify(client_b, PgSession, email="cap100.b@algosim.edu.vn", name="Cap B")
        _register_and_verify(admin, PgSession, email="cap100.adm@algosim.edu.vn", name="Admin Cap", role="admin")

        # Seed 99 saved items (and sources) for User A directly in PG16 + 2 extra unsaved history items (cap-h-99, cap-h-100)
        with PgSession() as db:
            now = _now()
            for i in range(101):
                hkey = f"cap-h-{i:03d}"
                db.add(
                    LearningHistoryEntry(
                        user_id=uid_a,
                        history_key=hkey,
                        sample_id=None,
                        title=f"Cap Bài {i:03d}",
                        simulation_id="generic.semantic_program",
                        domain="geometry",
                        envelope_json=json.dumps(_history_body(hkey, f"Cap Bài {i:03d}")["envelope"], ensure_ascii=False),
                        original_input=f"Cap {i:03d}",
                        last_cursor=1,
                        step_count=2,
                        visual_mode="3d",
                        created_at=now,
                        updated_at=now,
                        last_viewed_at=now,
                    )
                )
            for i in range(99):
                db.add(
                    SavedSimulation(
                        user_id=uid_a,
                        source_kind="personal_history",
                        source_ref=f"cap-h-{i:03d}",
                        title_snapshot=f"Cap Bài {i:03d}",
                        simulation_id="generic.semantic_program",
                        solid_family="pyramid",
                        step_count=2,
                        created_at=now,
                        updated_at=now,
                    )
                )
            db.commit()

        assert client_a.get("/api/library/saved").json()["total"] == 99

        # Concurrent capacity race at 99/100: cap-h-099 vs cap-h-100 -> strictly one 201 and one 409!
        b_cap = threading.Barrier(2)
        cap_codes: list[int] = []
        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(lambda: (b_cap.wait(timeout=5.0), cap_codes.append(client_a.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "cap-h-099"}).status_code)))
            f2 = pool.submit(lambda: (b_cap.wait(timeout=5.0), cap_codes.append(client_a.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "cap-h-100"}).status_code)))
            f1.result(timeout=8.0)
            f2.result(timeout=8.0)
        assert sorted(cap_codes) == [201, 409]
        assert client_a.get("/api/library/saved").json()["total"] == 100

        # 101st distinct item -> 409 LIBRARY_LIMIT_REACHED; duplicate save when full -> 200 OK
        r101 = client_a.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"})
        assert r101.status_code == 409
        assert r101.json()["errorCode"] == "LIBRARY_LIMIT_REACHED"
        rdup = client_a.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "cap-h-000"})
        assert rdup.status_code == 200
        assert rdup.json()["alreadySaved"] is True

        # Unsave cap-h-000 (back to 99) -> re-save public sample succeeds (201, back to 100)
        assert client_a.delete("/api/library/saved/by-source", params={"sourceKind": "personal_history", "sourceRef": "cap-h-000"}).status_code == 200
        r_resave = client_a.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"})
        assert r_resave.status_code == 201
        assert client_a.get("/api/library/saved").json()["total"] == 100

        # DP-4 unavailable card capacity rule: swap slot 100 with a shared_link, revoke it, verify it still
        # consumes 1 of 100 slots (409) until user explicitly removes the unavailable card, then new save -> 201.
        assert client_a.delete("/api/library/saved/by-source", params={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"}).status_code == 200
        sh_cap = client_b.post("/api/shares", json=_share_body("cap-b-share", "Bài GV cho DP-4 capacity"))
        assert sh_cap.status_code == 201
        sid_cap = sh_cap.json()["shareId"]
        r_save_sh = client_a.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": sid_cap})
        assert r_save_sh.status_code == 201
        saved_rev_id = r_save_sh.json()["item"]["id"]
        assert client_b.delete(f"/api/shares/{sid_cap}").status_code == 200
        assert client_a.get("/api/library/saved").json()["total"] == 100
        assert client_a.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"}).status_code == 409
        assert client_a.delete(f"/api/library/saved/{saved_rev_id}").status_code == 200
        assert client_a.get("/api/library/saved").json()["total"] == 99
        assert client_a.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"}).status_code == 201
        assert client_a.get("/api/library/saved").json()["total"] == 100

        # Independent limit: User B is still 0/100 and can save cleanly
        assert client_b.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "pyramid-three-point-section"}).status_code == 201

        # Parallel duplicate save (4 threads, same item on User B) -> strictly 1 row
        b_dup4 = threading.Barrier(4)
        dup_codes: list[int] = []
        with ThreadPoolExecutor(max_workers=4) as pool:
            fs = [
                pool.submit(
                    lambda: (
                        b_dup4.wait(timeout=5.0),
                        dup_codes.append(
                            client_b.post(
                                "/api/library/saved",
                                json={"sourceKind": "public_sample", "sourceRef": "cube-hexagonal-plane-section"},
                            ).status_code
                        ),
                    )
                )
                for _ in range(4)
            ]
            for f in fs:
                f.result(timeout=8.0)
        assert all(c in (200, 201) for c in dup_codes)
        assert client_b.get("/api/library/saved").json()["total"] == 2

        # Transient error retry test: simulate first save failing pre-commit, retry succeeds with 1 row
        orig_save = library_service.save_simulation
        attempts = {"n": 0}

        def _flaky_once(*args, **kwargs):
            attempts["n"] += 1
            if attempts["n"] == 1:
                raise OperationalError("SELECT 1", {}, Exception("simulated transient drop"))
            return orig_save(*args, **kwargs)

        lib_router_mod = importlib.import_module("app.library.router")

        monkeypatch.setattr(lib_router_mod, "save_simulation", _flaky_once)
        with pytest.raises(OperationalError):
            client_b.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "point-to-inclined-plane-distance"})
        monkeypatch.setattr(lib_router_mod, "save_simulation", orig_save)
        assert client_b.post("/api/library/saved", json={"sourceKind": "public_sample", "sourceRef": "point-to-inclined-plane-distance"}).status_code == 201
        assert client_b.get("/api/library/saved").json()["total"] == 3

        # Race: Admin deletes User A while User A attempts mutations -> zero deadlocks, zero 5xx, zero orphan rows!
        b_adm = threading.Barrier(3)
        adm_res: dict[str, list[int]] = {"adm": [], "stu": []}

        def _adm_del():
            b_adm.wait(timeout=5.0)
            adm_res["adm"].append(admin.delete(f"/api/admin/users/{uid_a}").status_code)

        def _stu_mut_save():
            b_adm.wait(timeout=5.0)
            adm_res["stu"].append(client_a.delete("/api/library/saved/by-source", params={"sourceKind": "personal_history", "sourceRef": "cap-h-001"}).status_code)

        def _stu_mut_hist():
            b_adm.wait(timeout=5.0)
            adm_res["stu"].append(client_a.post("/api/history", json=_history_body("cap-race-last", "Race Last")).status_code)

        with ThreadPoolExecutor(max_workers=3) as pool:
            fa = pool.submit(_adm_del)
            fs1 = pool.submit(_stu_mut_save)
            fs2 = pool.submit(_stu_mut_hist)
            fa.result(timeout=8.0)
            fs1.result(timeout=8.0)
            fs2.result(timeout=8.0)

        assert adm_res["adm"] == [200]
        assert all(c in (200, 201, 401, 404) for c in adm_res["stu"]), adm_res
        with PgSession() as db:
            assert db.execute(select(User).where(User.id == uid_a)).scalar_one_or_none() is None
            assert db.execute(select(SavedSimulation).where(SavedSimulation.user_id == uid_a)).scalars().all() == []
            assert db.execute(select(LearningHistoryEntry).where(LearningHistoryEntry.user_id == uid_a)).scalars().all() == []


def test_af3_new_dp2_history_delete_concurrency_matrix(pg_app):
    """AF3.3 controlled PG16 concurrency matrix under non-cascading DP-2 semantics."""
    app, _eng, PgSession = pg_app
    with (
        TestClient(app) as teacher,
        TestClient(app) as student,
        TestClient(app) as admin,
        TestClient(app) as outsider,
    ):
        uid_t = _register_and_verify(teacher, PgSession, email="af3.t@algosim.edu.vn", name="AF3 Teacher", role="teacher")
        _register_and_verify(student, PgSession, email="af3.s@algosim.edu.vn", name="AF3 Student", role="student")
        _register_and_verify(admin, PgSession, email="af3.a@algosim.edu.vn", name="AF3 Admin", role="admin")
        _register_and_verify(outsider, PgSession, email="af3.o@algosim.edu.vn", name="AF3 Outsider", role="student")

        # 1. History delete + Unsave race (saved personal item deleted from history concurrently with Bookmark Unsave)
        assert teacher.post("/api/history", json=_history_body("af3-del-unsave", "Xóa + Bỏ lưu")).status_code == 200
        sv = teacher.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "af3-del-unsave"})
        assert sv.status_code == 201
        sv_id = sv.json()["item"]["id"]

        b1 = threading.Barrier(2)
        r1: dict[str, int] = {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_del = pool.submit(lambda: r1.__setitem__("del", (b1.wait(timeout=5.0), teacher.delete("/api/history/af3-del-unsave").status_code)[1]))
            f_uns = pool.submit(lambda: r1.__setitem__("unsave", (b1.wait(timeout=5.0), teacher.delete(f"/api/library/saved/{sv_id}").status_code)[1]))
            f_del.result(timeout=8.0)
            f_uns.result(timeout=8.0)
        assert r1 == {"del": 200, "unsave": 200}
        with PgSession() as db:
            assert db.execute(select(SavedSimulation).where(SavedSimulation.id == sv_id)).scalar_one_or_none() is None
            assert (
                db.execute(
                    select(LearningHistoryEntry).where(
                        LearningHistoryEntry.user_id == uid_t,
                        LearningHistoryEntry.history_key == "af3-del-unsave",
                    )
                ).scalar_one_or_none()
                is None
            )

        # 2. History delete + active share + explicit revoke concurrency
        assert teacher.post("/api/history", json=_history_body("af3-sh-keep", "Chia sẻ độc lập")).status_code == 200
        sh_keep = teacher.post("/api/shares", json=_share_body("personal:af3-sh-keep", "Link giữ sống", hist_key="af3-sh-keep")).json()["shareId"]
        sv_sh_keep = student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": sh_keep}).json()["item"]["id"]
        assert teacher.delete("/api/history/af3-sh-keep").status_code == 200
        assert student.get(f"/api/shares/{sh_keep}").status_code == 200
        assert student.get(f"/api/library/saved/{sv_sh_keep}/open").status_code == 200

        assert teacher.post("/api/history", json=_history_body("af3-sh-rev", "Xóa + Thu hồi")).status_code == 200
        sh_rev = teacher.post("/api/shares", json=_share_body("personal:af3-sh-rev", "Link thu hồi", hist_key="af3-sh-rev")).json()["shareId"]
        sv_t_keep = teacher.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "af3-sh-rev"}).json()["item"]["id"]
        b2 = threading.Barrier(3)
        r2: dict[str, int] = {}
        with ThreadPoolExecutor(max_workers=3) as pool:
            fh = pool.submit(lambda: r2.__setitem__("del_hist", (b2.wait(timeout=5.0), teacher.delete("/api/history/af3-sh-rev").status_code)[1]))
            fr = pool.submit(lambda: r2.__setitem__("revoke", (b2.wait(timeout=5.0), teacher.delete(f"/api/shares/{sh_rev}").status_code)[1]))
            fo = pool.submit(lambda: r2.__setitem__("outsider", (b2.wait(timeout=5.0), outsider.delete("/api/history/af3-sh-rev").status_code)[1]))
            fh.result(timeout=8.0)
            fr.result(timeout=8.0)
            fo.result(timeout=8.0)
        assert r2 == {"del_hist": 200, "revoke": 200, "outsider": 404}
        assert student.get(f"/api/shares/{sh_rev}").status_code == 410
        assert teacher.get(f"/api/library/saved/{sv_t_keep}/open").status_code == 200

        # 3. Revoked share + Student pending-auth Save + repeated Bookmark Unsave
        assert student.post("/api/library/saved", json={"sourceKind": "shared_link", "sourceRef": sh_rev}).status_code == 410
        b_uns = threading.Barrier(3)
        uns_codes: list[int] = []
        with ThreadPoolExecutor(max_workers=3) as pool:
            fs = [pool.submit(lambda: (b_uns.wait(timeout=5.0), uns_codes.append(student.delete(f"/api/library/saved/{sv_sh_keep}").status_code))) for _ in range(3)]
            for f in fs:
                f.result(timeout=8.0)
        assert sorted(uns_codes) == [200, 404, 404]

        # 4. History delete + History LRU eviction (30 visible max + hidden saved protected)
        assert teacher.post("/api/history", json=_history_body("af3-lru-saved-del", "Lưu rồi xóa lịch sử")).status_code == 200
        sv_lru = teacher.post("/api/library/saved", json={"sourceKind": "personal_history", "sourceRef": "af3-lru-saved-del"}).json()["item"]["id"]
        assert teacher.delete("/api/history/af3-lru-saved-del").status_code == 200
        for idx in range(32):
            assert teacher.post("/api/history", json=_history_body(f"af3-fill-{idx:02d}", f"Fill {idx}")).status_code == 200
        assert len(teacher.get("/api/history").json()["items"]) == 30
        assert teacher.get(f"/api/library/saved/{sv_lru}/open").status_code == 200

        # 5. Concurrent History delete + Admin delete Teacher account -> zero deadlocks & zero orphans
        assert teacher.post("/api/history", json=_history_body("af3-acc-del", "Xóa cùng tài khoản")).status_code == 200
        b_acc = threading.Barrier(2)
        acc_res: dict[str, int] = {}
        with ThreadPoolExecutor(max_workers=2) as pool:
            f_hd = pool.submit(lambda: acc_res.__setitem__("hist_del", (b_acc.wait(timeout=5.0), teacher.delete("/api/history/af3-acc-del").status_code)[1]))
            f_ad = pool.submit(lambda: acc_res.__setitem__("adm_del", (b_acc.wait(timeout=5.0), admin.delete(f"/api/admin/users/{uid_t}").status_code)[1]))
            f_hd.result(timeout=8.0)
            f_ad.result(timeout=8.0)
        assert acc_res["adm_del"] == 200
        assert acc_res["hist_del"] in (200, 401, 404)
        with PgSession() as db:
            assert db.execute(select(LearningHistoryEntry).where(LearningHistoryEntry.user_id == uid_t)).scalars().all() == []
            assert db.execute(select(SavedSimulation).where(SavedSimulation.user_id == uid_t)).scalars().all() == []
            assert db.execute(select(SharedSimulation).where(SharedSimulation.owner_user_id == uid_t)).scalars().all() == []
