# -*- coding: utf-8 -*-
"""THE admission boundary for construction search (`construction-admission/1`).

Every entry point that starts a dynamic construction search takes ONE slot here: the `/api/simulation/construction/*`
routes, the `/api/analyze` hook (`integration.verified_construction_for_served_result`) and the experimental adapter. The
planner itself never takes a slot, so a search is admitted exactly once whichever path calls it.

- Per PROCESS: a `threading.BoundedSemaphore`. With N uvicorn workers the deployment-wide limit is N × capacity.
- No queue for the routes: full ⇒ 503 at once. The `/api/analyze` hook (`execute`) already runs in its own thread, so it
  waits up to `SYNC_WAIT_S` for a slot before it skips and Hybrid is served as is: a search takes a fraction of a second,
  and without the wait a third learner in the same moment got the plainer steps.
- A slot reflects work that is really running: it is released when the work function returns or raises, inside the
  worker thread — not when the HTTP request is cancelled (the CPU keeps running; see `run_in_threadpool`).
- `execute` / `execute_async` (run construction-worker-isolation): the same slot, but the work runs in the bounded
  process pool (`worker_pool`, default) or inline (`CONSTRUCTION_EXECUTION=inline`). In a worker the slot is
  released by the job's completion callback: when the worker really finished, never because the caller stopped
  waiting (`DeadlineExceeded`) or the request was cancelled.
"""
from __future__ import annotations

import asyncio
import os
import threading
from collections.abc import Callable
from typing import Any, TypeVar

ADMISSION_VERSION = "construction-admission/1"
DEFAULT_CAPACITY = 2  # run optimized-engine-final-runtime-closure: chosen from receipts/admission_capacity_benchmark.json
_MAX_CAPACITY = 64
#: How long a caller waits for a worker job (scheduling + IPC + search + L0–L4 + bundle + return). Run
#: construction-worker-isolation, PREREGISTRATION §6.
DEFAULT_DEADLINE_MS = 10000.0
#: How long a sync caller waits for a free slot before `CapacityExhausted`.
SYNC_WAIT_S = 3.0
T = TypeVar("T")


_STATE = threading.local()


def in_admitted_search() -> bool:
    """True inside work that already holds a slot (e.g. `analyze-text` borrowing the Adapter /4 envelope): a nested
    entry point must not take a second slot or start a second search for the same request."""
    from .worker_pool import IN_WORKER

    return IN_WORKER or bool(getattr(_STATE, "depth", 0))


def _enter() -> None:
    _STATE.depth = getattr(_STATE, "depth", 0) + 1


def _leave() -> None:
    _STATE.depth = getattr(_STATE, "depth", 1) - 1


class CapacityExhausted(Exception):
    """No free construction-search slot in this process (infrastructure condition, never a mathematical refusal)."""

    code = "CONSTRUCTION_CAPACITY_EXHAUSTED"


class DeadlineExceeded(Exception):
    """The caller's wait ran out. The job may still run in its worker; its slot stays taken until it really ends."""

    code = "SEARCH_TIMEOUT"


def configured_deadline_s() -> float:
    try:
        ms = float(os.getenv("CONSTRUCTION_DEADLINE_MS", ""))
    except ValueError:
        ms = DEFAULT_DEADLINE_MS
    return (ms if 50 <= ms <= 300_000 else DEFAULT_DEADLINE_MS) / 1000.0


def configured_capacity() -> int:
    raw = os.getenv("CONSTRUCTION_MAX_ACTIVE_SEARCHES", "")
    try:
        n = int(raw)
    except ValueError:
        return DEFAULT_CAPACITY
    return n if 1 <= n <= _MAX_CAPACITY else DEFAULT_CAPACITY


class Slot:
    """One admitted search. `release` is idempotent, so no path can hand back more capacity than it took."""

    def __init__(self, owner: "AdmissionController") -> None:
        self._owner, self._released, self._lock = owner, False, threading.Lock()

    def release(self) -> None:
        with self._lock:
            if self._released:
                return
            self._released = True
        self._owner._release()


class AdmissionController:
    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self._sem = threading.BoundedSemaphore(capacity)
        self._lock = threading.Lock()
        self._active = self._accepted = self._rejected = 0

    def try_acquire(self, wait_s: float = 0.0) -> Slot | None:
        if not self._sem.acquire(timeout=wait_s):
            with self._lock:
                self._rejected += 1
            return None
        with self._lock:
            self._active += 1
            self._accepted += 1
        return Slot(self)

    def _release(self) -> None:
        with self._lock:
            self._active -= 1
        self._sem.release()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {"version": ADMISSION_VERSION, "capacity": self.capacity, "active": self._active, "accepted": self._accepted, "rejected": self._rejected}

    def run(self, fn: Callable[[], T], wait_s: float = 0.0) -> T:
        """Run `fn` in THIS thread under a slot (used where we already are in a worker thread, e.g. the analyze hook)."""
        slot = self.try_acquire(wait_s)
        if slot is None:
            raise CapacityExhausted()
        _enter()
        try:
            return fn()
        finally:
            _leave()
            slot.release()

    async def run_in_threadpool(self, fn: Callable[[], T]) -> T:
        """Async routes: refuse in the event loop BEFORE a threadpool token is used; release when `fn` ends in its thread.

        anyio does not abandon a started thread on cancellation, so a cancelled request still waits for `fn`'s own
        `finally`. If the request is cancelled before `fn` starts, the slot is released here instead."""
        from starlette.concurrency import run_in_threadpool

        slot = self.try_acquire()
        if slot is None:
            raise CapacityExhausted()
        started = threading.Event()

        def wrapped() -> T:
            started.set()
            _enter()
            try:
                return fn()
            finally:
                _leave()
                slot.release()

        try:
            return await run_in_threadpool(wrapped)
        finally:
            if not started.is_set():
                slot.release()


    def _submit(self, fn: Callable[..., T], args: tuple[Any, ...], wait_s: float = 0.0) -> Any:
        from . import worker_pool

        slot = self.try_acquire(wait_s)
        if slot is None:
            raise CapacityExhausted()
        try:
            fut = worker_pool.pool().submit(fn, *args)
        except BaseException:
            slot.release()
            raise
        fut.add_done_callback(lambda _f: slot.release())  # finished in the worker, or cancelled before it started
        return fut

    def execute(self, fn: Callable[..., T], *args: Any) -> T:
        """Sync callers (the `/api/analyze` hook): `fn(*args)` under one slot, in a worker process (default) or in this
        thread (`inline`). Process: waits at most the deadline, then raises `DeadlineExceeded`."""
        from .worker_pool import execution_mode

        if execution_mode() == "inline":
            return self.run(lambda: fn(*args), SYNC_WAIT_S)
        fut = self._submit(fn, args, SYNC_WAIT_S)
        try:
            return fut.result(timeout=configured_deadline_s())
        except TimeoutError:
            raise DeadlineExceeded() from None

    async def execute_async(self, fn: Callable[..., T], *args: Any) -> T:
        """Async routes: refuse in the event loop when full; await the worker without holding a thread."""
        from .worker_pool import execution_mode

        if execution_mode() == "inline":
            return await self.run_in_threadpool(lambda: fn(*args))
        fut = self._submit(fn, args)
        try:
            return await asyncio.wait_for(asyncio.wrap_future(fut), configured_deadline_s())
        except TimeoutError:
            raise DeadlineExceeded() from None


_CONTROLLER: AdmissionController | None = None
_CONTROLLER_LOCK = threading.Lock()


def controller() -> AdmissionController:
    """The process-wide controller (capacity read once, at first use)."""
    global _CONTROLLER
    with _CONTROLLER_LOCK:
        if _CONTROLLER is None:
            _CONTROLLER = AdmissionController(configured_capacity())
        return _CONTROLLER
