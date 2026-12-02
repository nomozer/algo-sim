# -*- coding: utf-8 -*-
"""TDD mandatory test suite for Phase D.2 P7 — Single-Flight Cache Stampede Protection."""
from __future__ import annotations

import asyncio
import copy
import time
from typing import Any

import pytest

from app.observability.single_flight import SingleFlightGroup


@pytest.mark.parametrize("concurrency", [2, 4, 8, 16, 32])
def test_p7_single_flight_same_key_coalesces_exact_one_compute(concurrency: int):
    """c=2, 4, 8, 16, 32 identical cache keys must run leader compute exactly ONCE and isolate returned copies."""
    sf = SingleFlightGroup()
    compute_calls = 0

    async def _run():
        nonlocal compute_calls

        async def compute() -> dict[str, Any]:
            nonlocal compute_calls
            compute_calls += 1
            await asyncio.sleep(0.03)
            return {"route_d": {"status": "SERVED"}, "envelope": {"scene3d": {"objects": [{"id": "A"}]}}}

        results = await asyncio.gather(*(sf.do(("key1", "158:route-d"), compute) for _ in range(concurrency)))
        return results

    results = asyncio.run(_run())
    assert compute_calls == 1
    assert len(results) == concurrency
    leaders = [r for r in results if r.role == "leader"]
    followers = [r for r in results if r.role == "follower"]
    assert len(leaders) == 1
    assert len(followers) == concurrency - 1
    # Verify deep isolation: mutating one caller's value MUST NOT mutate another's
    results[0].value["envelope"]["scene3d"]["objects"].append({"id": "MUTATED"})
    assert len(results[1].value["envelope"]["scene3d"]["objects"]) == 1
    assert sf.in_flight_count() == 0


def test_p7_different_keys_and_policies_execute_in_parallel():
    """Distinct cache keys or distinct policies must NOT serialize behind a global lock."""
    sf = SingleFlightGroup()
    calls: list[tuple[str, str]] = []

    async def _run():
        t0 = time.perf_counter()

        async def work(k):
            calls.append(k)
            await asyncio.sleep(0.05)
            return {"k": k}

        await asyncio.gather(
            sf.do(("kA", "158:route-d"), lambda: work(("kA", "158:route-d"))),
            sf.do(("kB", "158:route-d"), lambda: work(("kB", "158:route-d"))),
            sf.do(("kA", "159:route-d"), lambda: work(("kA", "159:route-d"))),
        )
        return (time.perf_counter() - t0) * 1000.0

    elapsed = asyncio.run(_run())
    assert len(calls) == 3
    # Parallel execution of 3 x 50ms tasks should finish well under 130ms (serial would be >=150ms)
    assert elapsed < 130.0
    assert sf.in_flight_count() == 0


def test_p7_leader_exception_refusal_and_cleanup():
    """Leader exception propagates cleanly to waiters and cleans up registry (zero orphan futures)."""
    sf = SingleFlightGroup()

    async def _run_err():
        async def boom():
            await asyncio.sleep(0.02)
            raise RuntimeError("solver boom")

        tasks = [asyncio.create_task(sf.do(("err_k", "p"), boom)) for _ in range(4)]
        outcomes = await asyncio.gather(*tasks, return_exceptions=True)
        return outcomes

    outcomes = asyncio.run(_run_err())
    assert all(isinstance(o, RuntimeError) and "solver boom" in str(o) for o in outcomes)
    assert sf.in_flight_count() == 0


def test_p7_follower_cancellation_does_not_abort_leader_or_other_followers():
    """Cancelling one follower MUST NOT cancel the leader or break remaining waiters."""
    sf = SingleFlightGroup()
    compute_calls = 0

    async def _run():
        nonlocal compute_calls

        async def slow_ok():
            nonlocal compute_calls
            compute_calls += 1
            await asyncio.sleep(0.06)
            return {"ok": True}

        t_leader = asyncio.create_task(sf.do(("cancel_f", "p"), slow_ok))
        await asyncio.sleep(0.005)
        t_follower_cancel = asyncio.create_task(sf.do(("cancel_f", "p"), slow_ok))
        t_follower_stay = asyncio.create_task(sf.do(("cancel_f", "p"), slow_ok))
        await asyncio.sleep(0.005)
        t_follower_cancel.cancel()
        with pytest.raises(asyncio.CancelledError):
            await t_follower_cancel
        r_leader = await t_leader
        r_stay = await t_follower_stay
        return r_leader, r_stay

    r_leader, r_stay = asyncio.run(_run())
    assert compute_calls == 1
    assert r_leader.value == {"ok": True} and r_leader.role == "leader"
    assert r_stay.value == {"ok": True} and r_stay.role == "follower"
    assert sf.in_flight_count() == 0


def test_p7_leader_cancellation_does_not_deadlock_or_leak_registry():
    """Cancelling the leader wakes followers cleanly and leaves registry empty."""
    sf = SingleFlightGroup()

    async def _run():
        async def slow():
            await asyncio.sleep(0.1)
            return {"ok": True}

        t_leader = asyncio.create_task(sf.do(("cancel_l", "p"), slow))
        await asyncio.sleep(0.005)
        t_follower = asyncio.create_task(sf.do(("cancel_l", "p"), slow))
        await asyncio.sleep(0.005)
        t_leader.cancel()
        res_l, res_f = await asyncio.gather(t_leader, t_follower, return_exceptions=True)
        return res_l, res_f

    res_l, res_f = asyncio.run(_run())
    assert isinstance(res_l, asyncio.CancelledError)
    # Follower either succeeds (if leader compute decoupled via shield) or receives CancelledError — never hangs!
    assert isinstance(res_f, (asyncio.CancelledError,)) or getattr(res_f, "value", None) == {"ok": True}
    assert sf.in_flight_count() == 0


def test_p7_follower_timeout_cleans_up_without_breaking_leader():
    """A follower with short timeout raises TimeoutError while leader still succeeds and cleans up."""
    sf = SingleFlightGroup()

    async def _run():
        async def slow():
            await asyncio.sleep(0.06)
            return {"done": 1}

        t_leader = asyncio.create_task(sf.do(("to_k", "p"), slow))
        await asyncio.sleep(0.005)
        with pytest.raises(asyncio.TimeoutError):
            await sf.do(("to_k", "p"), slow, timeout_s=0.01)
        r_leader = await t_leader
        return r_leader

    r_leader = asyncio.run(_run())
    assert r_leader.value == {"done": 1}
    assert sf.in_flight_count() == 0


def test_p7_bounded_registry_fails_open_when_saturated():
    """When max_entries is reached, new distinct keys fail open instead of growing unbounded or deadlocking."""
    sf = SingleFlightGroup(max_entries=2)

    async def _run():
        gate = asyncio.Event()

        async def slow(k: str):
            await gate.wait()
            return {"k": k}

        t1 = asyncio.create_task(sf.do(("k1", "p"), lambda: slow("k1")))
        t2 = asyncio.create_task(sf.do(("k2", "p"), lambda: slow("k2")))
        await asyncio.sleep(0.01)
        assert sf.in_flight_count() == 2

        # 3rd distinct key fails open immediately without increasing in_flight_count past max_entries
        async def fast():
            assert sf.in_flight_count() == 2
            return {"k": "k3"}

        r3 = await sf.do(("k3", "p"), fast)
        gate.set()
        r1, r2 = await asyncio.gather(t1, t2)
        return r1, r2, r3

    r1, r2, r3 = asyncio.run(_run())
    assert (r1.value["k"], r2.value["k"], r3.value["k"]) == ("k1", "k2", "k3")
    assert sf.in_flight_count() == 0


_TEST_FIXTURE_PW = "D2TestFixture!" + "9876"


def _create_user_and_token(email: str, role: str = "teacher", custom_limit: int | None = None) -> tuple[str, int]:
    from sqlalchemy import select
    from app.accounts import policy, router as accounts_router, service as accounts_service
    from app.persistence.classroom_models import User, UserAccountMeta
    from app.persistence.db import SessionLocal

    signup_role = policy.Role.TEACHER if role in ("admin", "teacher") else policy.Role.STUDENT
    with SessionLocal() as db:
        user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
        if user is None:
            user = accounts_service.create_user(
                db, email=email, display_name=f"SF {email}", password=_TEST_FIXTURE_PW, role=signup_role
            )
        user.role = role
        meta = accounts_router._ensure_user_meta_row(db, user.id)
        meta.status = "active"
        meta.used_today = 0
        meta.custom_daily_limit = custom_limit
        auth = accounts_service.new_session(db, user_id=user.id)
        tok, uid = auth.token, user.id
        db.commit()
    return tok, uid


def test_p7_http_stampede_multi_user_isolation_and_single_compute(monkeypatch):
    """HTTP /api/analyze c=8 stampede across 2 distinct users: exactly 1 compute, independent quotas & telemetry."""
    import httpx
    from sqlalchemy import select
    import app.ai.hybrid_offline as hybrid_offline
    from app.main import _analyze_single_flight, app as fastapi_app
    from app.persistence.classroom_models import AdminAnalysisTelemetry, UserAccountMeta
    from app.persistence.db import SessionLocal, SimulationCache

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    problem = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng đáy và SA = 6. "
        "Tính thể tích khối chóp S.ABCD."
    )
    with SessionLocal() as db:
        for row in db.execute(select(SimulationCache).where(SimulationCache.problem_text == problem)).scalars().all():
            db.delete(row)
        db.commit()

    tok_a, uid_a = _create_user_and_token("sf_user_a@test.local", "teacher", custom_limit=50)
    tok_b, uid_b = _create_user_and_token("sf_user_b@test.local", "student", custom_limit=50)

    real_prepare = hybrid_offline.prepare_local_slm_v9_hybrid
    run_calls = 0

    def _tracked_prepare(text, *, mode_tag="local-only-scoped", model_key=None, strategy=None):
        plan = real_prepare(text, mode_tag=mode_tag, model_key=model_key, strategy=strategy)
        orig_run = plan.run

        class _WrappedPlan:
            cache_key = plan.cache_key
            policy = plan.policy

            def run(self, *args, **kwargs):
                nonlocal run_calls
                run_calls += 1
                time.sleep(0.12)
                return orig_run(*args, **kwargs)

        return _WrappedPlan()

    monkeypatch.setattr(hybrid_offline, "prepare_local_slm_v9_hybrid", _tracked_prepare)

    async def _fire():
        transport = httpx.ASGITransport(app=fastapi_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            reqs = []
            for i in range(8):
                tok = tok_a if i % 2 == 0 else tok_b
                reqs.append(
                    client.post(
                        "/api/analyze",
                        json={"input": {"type": "text", "content": problem}},
                        headers={"Origin": "http://localhost:3000"},
                        cookies={"algosim_session": tok},
                    )
                )
            return await asyncio.gather(*reqs)

    responses = asyncio.run(_fire())
    assert run_calls == 1, f"Expected exactly 1 leader compute under c=8 stampede, got {run_calls}"
    assert all(r.status_code == 200 and r.json()["route_d"]["status"] == "SERVED" for r in responses)
    cache_headers = [r.headers.get("x-algosim-cache") for r in responses]
    assert cache_headers.count("miss") == 1
    assert sum(1 for h in cache_headers if h in ("coalesced", "hit")) == 7
    assert _analyze_single_flight.in_flight_count() == 0

    with SessionLocal() as db:
        meta_a = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid_a)).scalar_one()
        meta_b = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid_b)).scalar_one()
        assert meta_a.used_today == 4
        assert meta_b.used_today == 4
        tel_a = db.execute(select(AdminAnalysisTelemetry).where(AdminAnalysisTelemetry.user_id == uid_a)).scalars().all()
        tel_b = db.execute(select(AdminAnalysisTelemetry).where(AdminAnalysisTelemetry.user_id == uid_b)).scalars().all()
        assert len(tel_a) >= 4 and len(tel_b) >= 4


def test_p7_http_revoked_and_quota_exhausted_followers_blocked_before_single_flight(monkeypatch):
    """Followers with revoked session or exhausted quota MUST be refused before coalescing with leader."""
    import httpx
    from sqlalchemy import select
    import app.ai.hybrid_offline as hybrid_offline
    from app.accounts import service as accounts_service
    from app.main import _analyze_single_flight, app as fastapi_app
    from app.persistence.classroom_models import UserAccountMeta
    from app.persistence.db import SessionLocal, SimulationCache

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    problem = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 5, SA vuông góc với mặt phẳng đáy và SA = 7. "
        "Tính thể tích khối chóp S.ABCD."
    )
    with SessionLocal() as db:
        for row in db.execute(select(SimulationCache).where(SimulationCache.problem_text == problem)).scalars().all():
            db.delete(row)
        db.commit()

    tok_ok, _ = _create_user_and_token("sf_ok_leader@test.local", "teacher", custom_limit=20)
    tok_revoked, _ = _create_user_and_token("sf_revoked_f@test.local", "student", custom_limit=20)
    tok_exhausted, uid_ex = _create_user_and_token("sf_exhausted_f@test.local", "student", custom_limit=1)

    with SessionLocal() as db:
        accounts_service.end_session(db, tok_revoked)
        meta_ex = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid_ex)).scalar_one()
        meta_ex.used_today = 1
        meta_ex.usage_date = time.strftime("%Y-%m-%d", time.gmtime())
        db.commit()

    real_prepare = hybrid_offline.prepare_local_slm_v9_hybrid

    def _slow_prepare(text, *, mode_tag="local-only-scoped", model_key=None, strategy=None):
        plan = real_prepare(text, mode_tag=mode_tag, model_key=model_key, strategy=strategy)
        orig_run = plan.run

        class _WrappedPlan:
            cache_key = plan.cache_key
            policy = plan.policy

            def run(self, *args, **kwargs):
                time.sleep(0.12)
                return orig_run(*args, **kwargs)

        return _WrappedPlan()

    monkeypatch.setattr(hybrid_offline, "prepare_local_slm_v9_hybrid", _slow_prepare)

    async def _fire():
        transport = httpx.ASGITransport(app=fastapi_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            t_leader = asyncio.create_task(
                client.post(
                    "/api/analyze",
                    json={"input": {"type": "text", "content": problem}},
                    headers={"Origin": "http://localhost:3000"},
                    cookies={"algosim_session": tok_ok},
                )
            )
            await asyncio.sleep(0.02)
            r_rev = await client.post(
                "/api/analyze",
                json={"input": {"type": "text", "content": problem}},
                headers={"Origin": "http://localhost:3000"},
                cookies={"algosim_session": tok_revoked},
            )
            r_ex = await client.post(
                "/api/analyze",
                json={"input": {"type": "text", "content": problem}},
                headers={"Origin": "http://localhost:3000"},
                cookies={"algosim_session": tok_exhausted},
            )
            r_ok = await t_leader
            return r_ok, r_rev, r_ex

    r_ok, r_rev, r_ex = asyncio.run(_fire())
    assert r_ok.status_code == 200 and r_ok.json()["route_d"]["status"] == "SERVED"
    assert r_rev.status_code in (401, 403)
    assert r_ex.status_code == 429 and r_ex.json().get("reason_code") == "daily_quota_exceeded"
    assert _analyze_single_flight.in_flight_count() == 0


def test_p7_http_refusal_never_cached_and_refunds_every_caller(monkeypatch):
    """Concurrent refused requests coalesce compute without writing SimulationCache and refund every caller's quota."""
    import httpx
    from sqlalchemy import select
    import app.ai.hybrid_offline as hybrid_offline
    from app.main import _analyze_single_flight, app as fastapi_app
    from app.persistence.classroom_models import UserAccountMeta
    from app.persistence.db import SessionLocal, SimulationCache

    monkeypatch.setenv("HYBRID_ROUTE_MODE", "local-only-scoped")
    monkeypatch.setenv("ALLOW_LIVE_AI", "0")

    # Missing height -> deterministic REFUSED (not cached!)
    refused_problem = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4, SA vuông góc với mặt phẳng đáy. "
        "Tính thể tích khối chóp S.ABCD."
    )
    tok_1, uid_1 = _create_user_and_token("sf_refuse_1@test.local", "student", custom_limit=10)
    tok_2, uid_2 = _create_user_and_token("sf_refuse_2@test.local", "student", custom_limit=10)

    real_prepare = hybrid_offline.prepare_local_slm_v9_hybrid
    run_calls = 0

    def _tracked_prepare(text, *, mode_tag="local-only-scoped", model_key=None, strategy=None):
        plan = real_prepare(text, mode_tag=mode_tag, model_key=model_key, strategy=strategy)
        orig_run = plan.run

        class _WrappedPlan:
            cache_key = plan.cache_key
            policy = plan.policy

            def run(self, *args, **kwargs):
                nonlocal run_calls
                run_calls += 1
                time.sleep(0.08)
                return orig_run(*args, **kwargs)

        return _WrappedPlan()

    monkeypatch.setattr(hybrid_offline, "prepare_local_slm_v9_hybrid", _tracked_prepare)

    async def _fire():
        transport = httpx.ASGITransport(app=fastapi_app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            return await asyncio.gather(
                client.post(
                    "/api/analyze",
                    json={"input": {"type": "text", "content": refused_problem}},
                    headers={"Origin": "http://localhost:3000"},
                    cookies={"algosim_session": tok_1},
                ),
                client.post(
                    "/api/analyze",
                    json={"input": {"type": "text", "content": refused_problem}},
                    headers={"Origin": "http://localhost:3000"},
                    cookies={"algosim_session": tok_2},
                ),
            )

    r1, r2 = asyncio.run(_fire())
    assert run_calls == 1
    assert r1.status_code == 200 and r1.json()["route_d"]["status"] == "REFUSED"
    assert r2.status_code == 200 and r2.json()["route_d"]["status"] == "REFUSED"
    assert r1.headers.get("x-algosim-cache") == "none"
    assert r2.headers.get("x-algosim-cache") == "none"
    assert _analyze_single_flight.in_flight_count() == 0

    with SessionLocal() as db:
        cached = db.execute(select(SimulationCache).where(SimulationCache.problem_text == refused_problem)).scalars().all()
        assert len(cached) == 0
        m1 = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid_1)).scalar_one()
        m2 = db.execute(select(UserAccountMeta).where(UserAccountMeta.user_id == uid_2)).scalar_one()
        assert m1.used_today == 0
        assert m2.used_today == 0
