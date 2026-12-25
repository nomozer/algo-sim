# -*- coding: utf-8 -*-
"""Isolated PostgreSQL 16 verification for simulation sharing concurrency, cameraPose normalization & HTTP status contract."""

from __future__ import annotations

import secrets
import threading
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.accounts import router as accounts_router
from app.persistence import db as db_mod
from app.persistence.classroom_models import User, UserAccountMeta
from app.persistence.sharing_models import SharedSimulation
from tests.test_postgres_integration import _alembic, pg_container  # noqa: F401
from tests.test_simulation_sharing import _sample_scene, _sample_snapshot

pytestmark = pytest.mark.postgres


@pytest.fixture()
def pg_sharing_app(pg_container, monkeypatch):
    """Run FastAPI app backed by an isolated throwaway PostgreSQL 16 instance migrated to Alembic head."""
    import app.main as main_mod

    up = _alembic(["upgrade", "head"], pg_container["url"])
    assert up.returncode == 0, up.stdout + up.stderr

    monkeypatch.setenv("EMAIL_ENABLED", "0")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("AUTH_RATE_LIMIT_MAX_ATTEMPTS", "200")
    accounts_router._AUTH_RATE_BUCKETS.clear()
    accounts_router._ENSURED_ENGINE_IDS.clear()

    engine = create_engine(pg_container["url"], pool_size=8, max_overflow=8, future=True)
    TestSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    monkeypatch.setattr(accounts_router, "SessionLocal", TestSession)
    monkeypatch.setattr(main_mod, "SessionLocal", TestSession)
    monkeypatch.setattr(db_mod, "SessionLocal", TestSession)

    yield main_mod.app, TestSession, engine

    accounts_router._AUTH_RATE_BUCKETS.clear()
    engine.dispose()


def _register_and_login_cookies(app, TestSession, *, email: str, name: str) -> dict[str, str]:
    pw = "PgShare-" + secrets.token_hex(8)
    with TestClient(app) as client:
        reg = client.post("/api/auth/register", json={"email": email, "displayName": name, "password": pw})
        assert reg.status_code in (200, 201), reg.text
        with TestSession() as db:
            from app.accounts import tokens as account_tokens

            user = db.execute(select(User).where(User.email == email)).scalar_one()
            meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == user.id)).scalar_one_or_none()
            if meta is None:
                db.add(UserAccountMeta(user_id=user.id, status="active"))
            else:
                meta.status = "active"
            account_tokens.mark_email_verified(db, user, method="test")
            db.commit()
        login_res = client.post("/api/auth/login", json={"email": email, "password": pw})
        assert login_res.status_code == 200, login_res.text
        return {k: v for k, v in client.cookies.items()}


def test_pg16_concurrent_share_create_deduplicates_single_active_row(pg_sharing_app):
    """Two simultaneous POST /api/shares requests for the same owner & snapshot serialize cleanly on PG16 -> {201, 200} & 1 DB row."""
    app, TestSession, _engine = pg_sharing_app
    cookies = _register_and_login_cookies(
        app,
        TestSession,
        email="pg.concurrent@example.test",
        name="PG Concurrent Owner",
    )
    source_key = "inline:pg_concurrent_dedup"
    payload = {
        "sourceKey": source_key,
        "snapshot": _sample_snapshot(
            title="Hình chóp S.ABC đồng thời PG16",
            viewState={
                "step": 1,
                "cameraPose": {"position": [5.0, 5.0, 5.0], "target": [0.0, 0.0, 0.0]},
            },
        ),
    }

    barrier = threading.Barrier(2)

    def _post_worker() -> tuple[int, dict]:
        with TestClient(app, cookies=cookies) as thread_client:
            barrier.wait(timeout=10)
            res = thread_client.post("/api/shares", json=payload)
            return res.status_code, res.json()

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_a = pool.submit(_post_worker)
        fut_b = pool.submit(_post_worker)
        status_a, body_a = fut_a.result(timeout=20)
        status_b, body_b = fut_b.result(timeout=20)

    assert sorted([status_a, status_b]) == [200, 201], (
        f"Expected one 201 create and one 200 idempotent reuse under PG16 concurrency, "
        f"got ({status_a}, {status_b}): {body_a} / {body_b}"
    )
    assert body_a["shareId"] == body_b["shareId"]

    with TestSession() as db:
        row_count = db.execute(
            select(func.count()).select_from(SharedSimulation).where(SharedSimulation.source_key == source_key)
        ).scalar_one()
    assert row_count == 1


def test_pg16_camera_pose_3dp_normalization_and_intentional_revision_fork(pg_sharing_app):
    """3-decimal cameraPose jitter <=0.0004 reuses the active shareId (200); intentional edit/shift forks a new revision (201) while keeping the old 200."""
    app, TestSession, _engine = pg_sharing_app
    cookies = _register_and_login_cookies(
        app,
        TestSession,
        email="pg.revision@example.test",
        name="PG Revision Owner",
    )
    source_key = "inline:pg_camera_rev"

    with TestClient(app, cookies=cookies) as owner, TestClient(app) as guest:
        rev1 = _sample_snapshot(
            viewState={
                "step": 1,
                "cameraPose": {"position": [5.0, 5.0, 5.0], "target": [0.0, 0.0, 0.0]},
            }
        )
        r1 = owner.post("/api/shares", json={"sourceKey": source_key, "snapshot": rev1})
        assert r1.status_code == 201, r1.text
        share_id_1 = r1.json()["shareId"]

        # Micro float jitter within 3-decimal rounding (<= 0.0004) must hit the exact same link (200)
        rev1_jitter = _sample_snapshot(
            viewState={
                "step": 1,
                "cameraPose": {"position": [5.0002, 4.9998, 5.0001], "target": [-0.0001, 0.0001, 0.0]},
            }
        )
        r1_repeat = owner.post("/api/shares", json={"sourceKey": source_key, "snapshot": rev1_jitter})
        assert r1_repeat.status_code == 200, r1_repeat.text
        assert r1_repeat.json()["shareId"] == share_id_1

        # Intentional camera move (+0.25) + edited explanation creates a new shareId revision while keeping old link live
        rev2_scene = _sample_scene()
        rev2_scene["events"][1]["explain"] = "Bước dựng chóp PG16 bản 2"
        rev2 = _sample_snapshot(
            scene3d=rev2_scene,
            viewState={
                "step": 1,
                "cameraPose": {"position": [5.25, 5.0, 5.0], "target": [0.0, 0.0, 0.25]},
            },
        )
        r2 = owner.post("/api/shares", json={"sourceKey": source_key, "snapshot": rev2})
        assert r2.status_code == 201, r2.text
        share_id_2 = r2.json()["shareId"]
        assert share_id_2 != share_id_1

        assert guest.get(f"/api/shares/{share_id_1}").status_code == 200
        assert guest.get(f"/api/shares/{share_id_2}").status_code == 200


def test_pg16_account_isolation_and_status_codes_200_404_410(pg_sharing_app):
    """Different owners get independent shareIds for identical snapshots; GET returns 200 (active), 404 (missing), 410 (revoked)."""
    app, TestSession, _engine = pg_sharing_app
    cookies_a = _register_and_login_cookies(app, TestSession, email="pg.usera@example.test", name="PG User A")
    cookies_b = _register_and_login_cookies(app, TestSession, email="pg.userb@example.test", name="PG User B")
    snap = _sample_snapshot(title="Hình chóp cách ly tài khoản PG16")

    with TestClient(app, cookies=cookies_a) as client_a, TestClient(app, cookies=cookies_b) as client_b, TestClient(app) as guest:
        res_a = client_a.post("/api/shares", json={"sourceKey": "inline:shared_doc", "snapshot": snap})
        res_b = client_b.post("/api/shares", json={"sourceKey": "inline:shared_doc", "snapshot": snap})
        assert res_a.status_code == 201, res_a.text
        assert res_b.status_code == 201, res_b.text
        share_id_a = res_a.json()["shareId"]
        share_id_b = res_b.json()["shareId"]
        assert share_id_a != share_id_b

        assert guest.get(f"/api/shares/{share_id_a}").status_code == 200
        assert guest.get("/api/shares/does_not_exist_pg16").status_code == 404

        rev = client_a.delete(f"/api/shares/{share_id_a}")
        assert rev.status_code == 200, rev.text
        assert guest.get(f"/api/shares/{share_id_a}").status_code == 410
        assert guest.get(f"/api/shares/{share_id_b}").status_code == 200


def test_pg16_real_uvicorn_tcp_read_your_own_writes_share_and_library(pg_sharing_app, monkeypatch):
    """Real Uvicorn over TCP + real PostgreSQL 16.6: reproduces and locks the Docker Gate E Check 11
    defect (`POST /api/shares` -> immediate `GET /api/shares/{id}` + library save/list + revoke -> 410 +
    slow-commit ordering before HTTP response transmission)."""
    import json
    import time
    from tests.test_simulation_sharing import _LoopbackHttpClient, _run_ephemeral_uvicorn

    app, TestSession, _engine = pg_sharing_app
    cookies = _register_and_login_cookies(
        app,
        TestSession,
        email="pg.uvicorn.ryw@example.test",
        name="PG Uvicorn RYW",
    )

    events: list[str] = []
    slow_commit = {"enabled": False}

    class _SlowCommitSession:
        def __init__(self, inner):
            self._inner = inner

        def commit(self):
            if slow_commit["enabled"]:
                time.sleep(0.12)
            res = self._inner.commit()
            if slow_commit["enabled"]:
                events.append("commit_finished")
            return res

        def __getattr__(self, item):
            return getattr(self._inner, item)

        def __enter__(self):
            self._inner.__enter__()
            return self

        def __exit__(self, *args):
            return self._inner.__exit__(*args)

    monkeypatch.setattr(accounts_router, "SessionLocal", lambda: _SlowCommitSession(TestSession()))

    with _run_ephemeral_uvicorn(app) as port:
        with _LoopbackHttpClient(port, cookies) as owner, _LoopbackHttpClient(port) as guest:
            # 1. Exact Gate E Check 11 path: POST /api/shares -> immediate GET /api/shares/{id} on PG16 + Uvicorn
            st_c, raw_c = owner.request(
                "POST",
                "/api/shares",
                {"sourceKey": "sample:pg-uv-1", "snapshot": _sample_snapshot(title="PG16 Uvicorn Share")},
            )
            assert st_c == 201, raw_c
            share_id = json.loads(raw_c)["shareId"]
            st_r, raw_r = guest.request("GET", f"/api/shares/{share_id}")
            assert st_r == 200, raw_r

            # 2. Delayed PG16 commit on POST /api/library/saved -> commit MUST complete before response arrives
            events.clear()
            slow_commit["enabled"] = True
            st_s, raw_s = owner.request(
                "POST",
                "/api/library/saved",
                {"sourceKind": "public_sample", "sourceRef": "chop-thiet-dien-ba-diem"},
            )
            events.append("response_received")
            slow_commit["enabled"] = False
            assert st_s == 201, raw_s
            assert events == ["commit_finished", "response_received"], (
                f"PG16 commit must finish BEFORE HTTP response arrives, got {events}"
            )
            saved_ref = json.loads(raw_s)["item"]["sourceRef"]
            st_l, raw_l = owner.request("GET", "/api/library/saved")
            assert st_l == 200, raw_l
            assert any(i["sourceRef"] == saved_ref for i in json.loads(raw_l)["items"]), raw_l

            # 3. Revoke share with delayed PG16 commit -> immediate GET MUST see 410 (never stale 200)
            events.clear()
            slow_commit["enabled"] = True
            st_rev, raw_rev = owner.request("DELETE", f"/api/shares/{share_id}")
            events.append("response_received")
            slow_commit["enabled"] = False
            assert st_rev == 200, raw_rev
            assert events == ["commit_finished", "response_received"]
            st_gone, _ = guest.request("GET", f"/api/shares/{share_id}")
            assert st_gone == 410
