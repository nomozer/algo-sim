# -*- coding: utf-8 -*-
"""Shared admission boundary for construction search (per process, no queue, non-blocking)."""
from __future__ import annotations

import asyncio
import threading
import time

import pytest

from app.simulation.construction import admission as A


@pytest.fixture
def gate():
    return A.AdmissionController(capacity=2)


def test_try_acquire_never_blocks_and_never_exceeds_capacity(gate):
    s1, s2 = gate.try_acquire(), gate.try_acquire()
    t0 = time.perf_counter()
    assert gate.try_acquire() is None and (time.perf_counter() - t0) < 0.05  # full ⇒ immediate refusal, no queue
    assert gate.snapshot()["active"] == 2 and gate.snapshot()["rejected"] == 1
    s1.release()
    s1.release()  # idempotent: a double release can never raise capacity
    assert gate.snapshot()["active"] == 1
    s3 = gate.try_acquire()
    assert s3 is not None and gate.try_acquire() is None
    s2.release(), s3.release()
    assert gate.snapshot()["active"] == 0


def test_slot_released_on_success_and_on_every_exception(gate):
    def boom():
        raise RuntimeError("kernel fault")

    assert gate.run(lambda: 42) == 42
    for exc_fn in (boom, lambda: 1 / 0, lambda: (_ for _ in ()).throw(MemoryError())):
        with pytest.raises(BaseException):
            gate.run(exc_fn)
    assert gate.snapshot()["active"] == 0 and gate.snapshot()["accepted"] == 4


def test_run_refuses_when_full_without_running_the_work(gate):
    held = [gate.try_acquire(), gate.try_acquire()]
    ran = []
    with pytest.raises(A.CapacityExhausted):
        gate.run(lambda: ran.append(1))
    assert ran == []
    [s.release() for s in held]


def test_concurrent_threads_never_exceed_capacity(gate):
    peak, cur, lock = [0], [0], threading.Lock()

    def work():
        with lock:
            cur[0] += 1
            peak[0] = max(peak[0], cur[0])
        time.sleep(0.02)
        with lock:
            cur[0] -= 1

    outcomes = []

    def client():
        try:
            gate.run(work)
            outcomes.append("ok")
        except A.CapacityExhausted:
            outcomes.append("busy")

    th = [threading.Thread(target=client) for _ in range(16)]
    [t.start() for t in th]
    [t.join() for t in th]
    assert peak[0] <= 2 and "busy" in outcomes and "ok" in outcomes
    assert gate.snapshot()["active"] == 0


def test_async_slot_is_held_until_the_worker_thread_finishes_even_if_the_request_is_cancelled(gate):
    """Client disconnect cancels the coroutine; the CPU work keeps running, so the slot must stay taken until it ends."""
    started, finish = threading.Event(), threading.Event()

    def work():
        started.set()
        finish.wait(5)
        return "done"

    async def scenario():
        task = asyncio.create_task(gate.run_in_threadpool(work))
        while not started.is_set():
            await asyncio.sleep(0.005)
        task.cancel()
        await asyncio.sleep(0.05)
        busy_while_running = gate.snapshot()["active"]
        finish.set()
        try:
            await task
        except asyncio.CancelledError:
            pass
        for _ in range(100):
            if gate.snapshot()["active"] == 0:
                break
            await asyncio.sleep(0.01)
        return busy_while_running

    assert asyncio.run(scenario()) == 1
    assert gate.snapshot()["active"] == 0


def test_async_refusal_happens_before_any_thread_is_used(gate):
    held = [gate.try_acquire(), gate.try_acquire()]
    ran = []

    async def scenario():
        with pytest.raises(A.CapacityExhausted):
            await gate.run_in_threadpool(lambda: ran.append(1))

    asyncio.run(scenario())
    assert ran == []
    [s.release() for s in held]


def test_capacity_from_env(monkeypatch):
    monkeypatch.setenv("AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES", "3")
    assert A.configured_capacity() == 3
    for bad in ("0", "-1", "x", "10000"):
        monkeypatch.setenv("AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES", bad)
        assert A.configured_capacity() == A.DEFAULT_CAPACITY
