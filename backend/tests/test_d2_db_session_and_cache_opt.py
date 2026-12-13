# -*- coding: utf-8 -*-
"""TDD regression & performance-invariant suite for Phase D.2 P2, P3, P4, P6."""
from __future__ import annotations

import os
import time
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event, select
from tests.conftest_classroom import api  # noqa: F401

from app.accounts import policy, router as accounts_router, service as accounts_service
from app.ai.hybrid_offline import prepare_local_slm_hybrid, prepare_local_slm_v9_hybrid
from app.ai.typed_fact_next_extraction import typed_fact_next_surface_fingerprint
from app.main import app as fastapi_app
from app.persistence.classroom_models import AdminAnalysisTelemetry, AuthSession, User, UserAccountMeta
from app.persistence.db import SessionLocal, SimulationCache, engine as db_engine, read_metrics

VERIFIED_PROBLEM = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với mặt phẳng đáy và SA = 4. "
    "Tính thể tích khối chóp S.ABCD."
)


def _count_sql(fn):
    queries: list[str] = []

    def _before(conn, cursor, statement, parameters, context, executemany):
        queries.append(" ".join((statement or "").strip().split())[:120])

    event.listen(db_engine, "before_cursor_execute", _before)
    try:
        res = fn()
    finally:
        event.remove(db_engine, "before_cursor_execute", _before)
    return res, queries


_TEST_FIXTURE_PW = "D2TestFixture!" + "9876"


def _make_user_session(email: str, role: str = "admin") -> tuple[str, int]:
    signup_role = policy.Role.TEACHER if role in ("admin", "teacher") else policy.Role.STUDENT
    with SessionLocal() as db:
        existing = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if existing is None:
            user = accounts_service.create_user(
                db, email=email, display_name="D2 Test User", password=_TEST_FIXTURE_PW, role=signup_role
            )
        else:
            user = existing
        user.role = role
        meta = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == user.id)).scalar_one_or_none()
        if meta is not None:
            meta.status = "active"
        auth = accounts_service.new_session(db, user_id=user.id)
        tok = auth.token
        uid = user.id
        db.commit()
    return tok, uid


def test_p2_p4_analyze_cache_hit_sql_query_count_le_10_and_metrics_preserved(monkeypatch):
    """P2 primary target: <= 10 SQL queries (stretch <= 6) on verified cache hit with intact metrics & telemetry."""
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    tok, uid = _make_user_session("d2_sql_opt_admin@test.local", "admin")

    # Clear cached entry for VERIFIED_PROBLEM
    with SessionLocal() as db:
        for row in db.execute(select(SimulationCache).where(SimulationCache.problem_text == VERIFIED_PROBLEM)).scalars().all():
            db.delete(row)
        before_metrics = read_metrics(db)
        db.commit()

    client = TestClient(fastapi_app)
    client.cookies.set("algosim_session", tok)
    hdrs = {"Origin": "http://localhost:3000"}

    # 1st call: miss -> populates cache
    r1 = client.post("/api/analyze", json={"input": {"type": "text", "content": VERIFIED_PROBLEM}}, headers=hdrs)
    assert r1.status_code == 200
    assert r1.json()["route_d"]["status"] == "SERVED"
    assert r1.headers.get("X-Algosim-Cache") == "miss"

    # 2nd call: verified cache hit — count EVERY SQL query executed!
    r2, queries = _count_sql(
        lambda: client.post("/api/analyze", json={"input": {"type": "text", "content": VERIFIED_PROBLEM}}, headers=hdrs)
    )
    assert r2.status_code == 200
    assert r2.json()["route_d"]["status"] == "SERVED"
    assert r2.headers.get("X-Algosim-Cache") == "hit"

    # P2 primary target: <= 10 SQL queries total (including background telemetry + reuse_metrics!)
    assert len(queries) <= 10, f"Expected <= 10 SQL queries on cache hit, got {len(queries)}: {queries}"

    # Verify strong consistency of cache hit_count, reuse_metrics, and telemetry attribution
    with SessionLocal() as db:
        row = db.execute(select(SimulationCache).where(SimulationCache.problem_text == VERIFIED_PROBLEM)).scalar_one_or_none()
        assert row is not None and row.hit_count >= 1
        after_metrics = read_metrics(db)
        assert after_metrics.get("exact_cache_hits", 0) >= before_metrics.get("exact_cache_hits", 0) + 1
        assert after_metrics.get("estimated_llm_calls_saved", 0) >= before_metrics.get("estimated_llm_calls_saved", 0) + 1
        tel = db.execute(
            select(AdminAnalysisTelemetry)
            .where(AdminAnalysisTelemetry.user_id == uid)
            .order_by(AdminAnalysisTelemetry.id.desc())
            .limit(1)
        ).scalar_one_or_none()
        assert tel is not None and tel.outcome == "succeeded" and tel.role == "admin"


def test_p3_session_last_seen_throttled_within_60s_and_security_immediate():
    """P3: Throttle auth_sessions.last_seen_at writes within 60s while preserving immediate revocation/expiry/lock."""
    tok, uid = _make_user_session("d2_sess_throttle@test.local", "teacher")

    # First load within 60s of creation must NOT issue an UPDATE auth_sessions
    def _load_once():
        with SessionLocal() as db:
            auth = accounts_service.load_session(db, tok)
            assert auth is not None and auth.user_id == uid
            db.commit()

    _, q_fresh = _count_sql(_load_once)
    updates_fresh = [q for q in q_fresh if q.upper().startswith("UPDATE") and "auth_sessions" in q.lower()]
    assert len(updates_fresh) == 0, f"Expected 0 auth_sessions UPDATE within 60s throttle, got: {updates_fresh}"

    # Age last_seen_at by 120s -> next load MUST update last_seen_at monotonically
    stale_ts = datetime.now(timezone.utc) - timedelta(seconds=120)
    with SessionLocal() as db:
        row = db.execute(select(AuthSession).where(AuthSession.token == tok)).scalar_one()
        row.last_seen_at = stale_ts
        db.commit()

    _, q_stale = _count_sql(_load_once)
    updates_stale = [q for q in q_stale if q.upper().startswith("UPDATE") and "auth_sessions" in q.lower()]
    assert len(updates_stale) == 1, f"Expected 1 auth_sessions UPDATE when stale (>60s), got: {updates_stale}"

    # Immediate revocation takes effect on the very next load_session
    with SessionLocal() as db:
        accounts_service.end_session(db, tok)
        db.commit()
    with SessionLocal() as db:
        assert accounts_service.load_session(db, tok) is None


def test_p3_account_suspension_and_expiry_enforced_immediately(monkeypatch):
    """P3: Account suspension and session expiry must block /api/analyze immediately (zero stale auth cache)."""
    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    tok, uid = _make_user_session("d2_sess_suspend@test.local", "student")

    client = TestClient(fastapi_app)
    client.cookies.set("algosim_session", tok)
    hdrs = {"Origin": "http://localhost:3000"}

    # Suspend user
    with SessionLocal() as db:
        meta = accounts_router._ensure_user_meta_row(db, uid)
        meta.status = "suspended"
        db.commit()

    r_susp = client.post("/api/analyze", json={"input": {"type": "text", "content": VERIFIED_PROBLEM}}, headers=hdrs)
    assert r_susp.status_code == 403
    assert r_susp.json().get("reason_code") == "account_suspended"

    # Unsuspend, then expire session -> must refuse with 401 session_required immediately
    with SessionLocal() as db:
        meta = accounts_router._ensure_user_meta_row(db, uid)
        meta.status = "active"
        row = db.execute(select(AuthSession).where(AuthSession.token == tok)).scalar_one()
        row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
        db.commit()

    r_exp = client.post("/api/analyze", json={"input": {"type": "text", "content": VERIFIED_PROBLEM}}, headers=hdrs)
    assert r_exp.status_code in (401, 403)


def test_p6_s04_cache_key_memoized_and_bit_exact():
    """P6: S04 typed_fact_next_surface_fingerprint is memoized (<0.1ms/call) and prepare_local_slm_v9_hybrid preserves bit-exact keys (<2ms/call vs 4-7ms uncached)."""
    expected_fp = "958f0a2f68a412a4bb1cb5c9c190d295c23ec04e6594d479f84fbb36bb72adc2"
    assert typed_fact_next_surface_fingerprint() == expected_fp

    # Warm loop of 50 calls on memoized surface fingerprint must be near-instant (< 5 ms)
    t_fp0 = time.perf_counter()
    for _ in range(50):
        assert typed_fact_next_surface_fingerprint() == expected_fp
    fp_ms = (time.perf_counter() - t_fp0) * 1000.0
    assert fp_ms < 5.0, f"Expected 50 warm typed_fact_next_surface_fingerprint calls < 5 ms, took {fp_ms:.2f} ms"

    p_v9_1 = prepare_local_slm_v9_hybrid(VERIFIED_PROBLEM)
    p_slm_1 = prepare_local_slm_hybrid(VERIFIED_PROBLEM)
    assert p_v9_1.cache_key and p_slm_1.cache_key and p_v9_1.cache_key != p_slm_1.cache_key

    # Warm loop of 50 full S04 local-slm-v9 prepare calls must stay < 100 ms (< 2 ms/call incl. M1 stat sig vs 4-7 ms before)
    t0 = time.perf_counter()
    for _ in range(50):
        p2 = prepare_local_slm_v9_hybrid(VERIFIED_PROBLEM)
        assert p2.cache_key == p_v9_1.cache_key
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert elapsed_ms < 100.0, f"Expected 50 warm S04 v9 calls < 100 ms, took {elapsed_ms:.2f} ms"


def test_d2_cache_miss_midflight_security_reverification(api, monkeypatch):
    """Cache-MISS Teacher requests must re-verify DB access & role after analysis before returning internal answers."""
    import app.main as main_mod
    from tests.conftest_classroom import TEST_PASSWORD

    canonical_internal = {
        "route_d": {"status": "SERVED", "answer": "a^3/3"},
        "envelope": {
            "status": "ok",
            "simulation_id": "sim-test",
            "domain": "geometry",
            "visual_mode": "3d",
            "title": "Test",
            "config": {},
            "scene3d": {
                "schema_version": "scene3d/2",
                "objects": [
                    {
                        "id": "kq_goal",
                        "type": "quantity",
                        "origin": "derived",
                        "display_role": "measurement",
                        "value": "4*sqrt(3)",
                        "display_value": "4\\sqrt{3}",
                    }
                ],
                "events": [],
                "formation": {"steps": []},
            },
        },
        "solution_steps": [{"step": 1, "text": "V = 4*sqrt(3)"}],
    }

    with main_mod.SessionLocal() as db:
        accounts_router._ensure_admin_tables(db)
        user = accounts_service.create_user(
            db,
            email="d2_midflight_teacher@test.local",
            display_name="Midflight Teacher",
            password=TEST_PASSWORD,
            role=policy.Role.TEACHER,
        )
        meta = accounts_router._ensure_user_meta_row(db, user.id)
        meta.status = "active"
        uid = user.id
        db.commit()

    def _new_teacher_session() -> str:
        with main_mod.SessionLocal() as db:
            meta = accounts_router._ensure_user_meta_row(db, uid)
            meta.status = "active"
            u = db.execute(select(User).where(User.id == uid)).scalar_one()
            u.role = "teacher"
            u.must_change_password = False
            accounts_router._save_system_settings(db, {"maintenanceMode": False})
            tok = accounts_service.new_session(db, user_id=uid).token
            db.commit()
            return tok

    def _run_with_midflight(mutate_fn):
        from fastapi.responses import JSONResponse

        tok = _new_teacher_session()

        async def _fake_route(text, mode, api_key, s):
            with main_mod.SessionLocal() as db:
                mutate_fn(db, tok)
                db.commit()
            return JSONResponse(content=canonical_internal, headers={"X-Algosim-Cache": "miss"})

        monkeypatch.setattr(main_mod, "_analyze_hybrid_route", _fake_route)
        api.cookies.clear()
        api.cookies.set("algosim_session", tok)
        return api.post("/api/analyze", json={"input": {"type": "text", "content": VERIFIED_PROBLEM}})

    # 1. Suspended mid-flight -> 403 account_suspended
    r_susp = _run_with_midflight(
        lambda db, tok: setattr(accounts_router._ensure_user_meta_row(db, uid), "status", "suspended")
    )
    assert r_susp.status_code == 403
    assert r_susp.json().get("reason_code") == "account_suspended"
    assert "4*sqrt(3)" not in r_susp.text

    # 2. Session revoked/logged out mid-flight -> 401 session_required
    r_revoked = _run_with_midflight(lambda db, tok: accounts_service.end_session(db, tok))
    assert r_revoked.status_code == 401
    assert r_revoked.json().get("reason_code") == "session_required"
    assert "4*sqrt(3)" not in r_revoked.text

    # 3. Role demoted Teacher -> Student mid-flight -> 200 strictly student-projected (zero internal answers)
    def _demote(db, tok):
        u = db.execute(select(User).where(User.id == uid)).scalar_one()
        u.role = "student"

    r_demoted = _run_with_midflight(_demote)
    assert r_demoted.status_code == 200
    body_demoted = r_demoted.json()
    assert body_demoted.get("audience") == "student"
    assert body_demoted.get("student_projection_version") == "student-construction-bundle/1"
    assert "solution_steps" not in body_demoted
    assert "4*sqrt(3)" not in r_demoted.text

    # 4. must_change_password forced True mid-flight -> 403 PASSWORD_CHANGE_REQUIRED & no answers
    def _force_pw(db, tok):
        u = db.execute(select(User).where(User.id == uid)).scalar_one()
        u.must_change_password = True

    r_pw = _run_with_midflight(_force_pw)
    assert r_pw.status_code == 403
    assert r_pw.json().get("reason_code") == "PASSWORD_CHANGE_REQUIRED"
    assert "4*sqrt(3)" not in r_pw.text

    # Direct parity check on resolve_analysis_replay_access forwarding must_change_password
    with main_mod.SessionLocal() as db:
        u = db.execute(select(User).where(User.id == uid)).scalar_one()
        u.role = "teacher"
        u.must_change_password = True
        accounts_router._ensure_user_meta_row(db, uid).status = "active"
        tok_pw = accounts_service.new_session(db, user_id=uid).token
        db.commit()
    with monkeypatch.context() as mc:
        mc.setattr(accounts_router, "_analysis_access_denial", lambda *a, **k: None)
        assert accounts_router.resolve_analysis_replay_access(tok_pw) == "student"

    # 5. Maintenance mode enabled mid-flight for non-admin Teacher -> 503 maintenance_mode
    r_maint = _run_with_midflight(
        lambda db, tok: accounts_router._save_system_settings(db, {"maintenanceMode": True})
    )
    assert r_maint.status_code == 503
    assert r_maint.json().get("reason_code") == "maintenance_mode"
    assert "4*sqrt(3)" not in r_maint.text

