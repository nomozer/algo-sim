# -*- coding: utf-8 -*-
"""THE admission boundary for construction search (`construction-admission/1`).

Every entry point that starts a dynamic construction search takes ONE slot here: the `/api/simulation/construction/*`
routes, the `/api/analyze` hook (`integration.verified_construction_for_served_result`) and the experimental adapter. The
planner itself never takes a slot, so a search is admitted exactly once whichever path calls it.

- Per PROCESS: a `threading.BoundedSemaphore`. With N uvicorn workers the deployment-wide limit is N × capacity.
- No queue: `try_acquire` never blocks. Full ⇒ the caller refuses (route: 503) or skips (hook: Hybrid served as is).
- A slot reflects work that is really running: it is released when the work function returns or raises, inside the
  worker thread — not when the HTTP request is cancelled (the CPU keeps running; see `run_in_threadpool`).
"""
from __future__ import annotations

import os
import threading
from collections.abc import Callable
from typing import Any, TypeVar

ADMISSION_VERSION = "construction-admission/1"
DEFAULT_CAPACITY = 2  # run optimized-engine-final-runtime-closure: chosen from receipts/admission_capacity_benchmark.json
_MAX_CAPACITY = 64
T = TypeVar("T")


_STATE = threading.local()


def in_admitted_search() -> bool:
    """True inside work that already holds a slot (e.g. `analyze-text` borrowing the Adapter /4 envelope): a nested
    entry point must not take a second slot or start a second search for the same request."""
    return bool(getattr(_STATE, "depth", 0))


def _enter() -> None:
    _STATE.depth = getattr(_STATE, "depth", 0) + 1


def _leave() -> None:
    _STATE.depth = getattr(_STATE, "depth", 1) - 1


class CapacityExhausted(Exception):
    """No free construction-search slot in this process (infrastructure condition, never a mathematical refusal)."""

    code = "CONSTRUCTION_CAPACITY_EXHAUSTED"


def configured_capacity() -> int:
    raw = os.getenv("AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES", "")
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

    def try_acquire(self) -> Slot | None:
        if not self._sem.acquire(blocking=False):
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

    def run(self, fn: Callable[[], T]) -> T:
        """Run `fn` in THIS thread under a slot (used where we already are in a worker thread, e.g. the analyze hook)."""
        slot = self.try_acquire()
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


_CONTROLLER: AdmissionController | None = None
_CONTROLLER_LOCK = threading.Lock()


def controller() -> AdmissionController:
    """The process-wide controller (capacity read once, at first use)."""
    global _CONTROLLER
    with _CONTROLLER_LOCK:
        if _CONTROLLER is None:
            _CONTROLLER = AdmissionController(configured_capacity())
        return _CONTROLLER
