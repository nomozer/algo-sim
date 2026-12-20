"""Bounded concurrency admission gate for CPU/memory-heavy ingestion helpers (§9.3, §3.2)."""

from __future__ import annotations

import asyncio
from collections import deque
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import os
import threading
from typing import Any, Callable, TypeVar

_T = TypeVar("_T")


class IngestionBusyError(Exception):
    """Raised when the bounded ingestion pool cannot admit a heavy file/image operation in time."""

    code = "INGESTION_BUSY"


class IngestionTimeoutError(IngestionBusyError):
    """Raised when an admitted ingestion task exceeds its execution deadline while worker unwinds."""

    code = "INGESTION_TIMEOUT"


@dataclass
class _Waiter:
    loop: asyncio.AbstractEventLoop
    fut: asyncio.Future[None]
    granted: bool = False
    cancelled: bool = False


_STATE_LOCK = threading.Lock()
_ACTIVE_WORKERS = 0
_WAITERS: deque[_Waiter] = deque()
_EXECUTOR: ThreadPoolExecutor | None = None
_MAX_EXECUTOR_WORKERS = 16


def max_ingestion_concurrency() -> int:
    default_cap = max(2, min(4, os.cpu_count() or 2))
    raw = (os.getenv("ALGOSIM_INGESTION_MAX_CONCURRENCY") or "").strip()
    if not raw:
        return default_cap
    try:
        return max(1, min(_MAX_EXECUTOR_WORKERS, int(raw)))
    except ValueError:
        return default_cap


def ingestion_admission_timeout_s() -> float:
    raw = (os.getenv("INGESTION_ADMISSION_TIMEOUT_S") or "").strip()
    if not raw:
        return 10.0
    try:
        return max(0.01, min(60.0, float(raw)))
    except ValueError:
        return 10.0


def ingestion_execution_timeout_s() -> float:
    raw = (os.getenv("INGESTION_EXECUTION_TIMEOUT_S") or "").strip()
    if not raw:
        return 60.0
    try:
        return max(0.02, min(300.0, float(raw)))
    except ValueError:
        return 60.0


def get_ingestion_admission_stats() -> dict[str, int]:
    """Return live thread-owned worker occupancy and queue length without blocking."""
    with _STATE_LOCK:
        queued = sum(1 for w in _WAITERS if not w.cancelled)
        return {
            "active_workers": _ACTIVE_WORKERS,
            "queued_waiters": queued,
            "capacity": max_ingestion_concurrency(),
        }


def _get_executor() -> ThreadPoolExecutor:
    global _EXECUTOR
    with _STATE_LOCK:
        if _EXECUTOR is None:
            _EXECUTOR = ThreadPoolExecutor(
                max_workers=_MAX_EXECUTOR_WORKERS,
                thread_name_prefix="input-ingestion",
            )
        return _EXECUTOR


def shutdown_ingestion_executor(*, wait: bool = False) -> None:
    """Shutdown the dedicated ingestion worker pool on app teardown or test reset."""
    global _EXECUTOR
    with _STATE_LOCK:
        ex = _EXECUTOR
        _EXECUTOR = None
    if ex is not None:
        ex.shutdown(wait=wait, cancel_futures=True)


def _resolve_waiter_ok(waiter: _Waiter) -> None:
    if not waiter.fut.done():
        waiter.fut.set_result(None)


def _on_waiter_timeout(waiter: _Waiter) -> None:
    with _STATE_LOCK:
        if waiter.granted:
            return
        waiter.cancelled = True
        try:
            _WAITERS.remove(waiter)
        except ValueError:
            pass
    if not waiter.fut.done():
        waiter.fut.set_exception(
            IngestionBusyError("Hệ thống đang xử lý nhiều tệp cùng lúc. Vui lòng thử lại sau.")
        )


def _release_slot_locked() -> None:
    """Must be called with _STATE_LOCK held. Transfers slot to next live waiter or decrements count."""
    global _ACTIVE_WORKERS
    cap = max_ingestion_concurrency()
    while _WAITERS and _ACTIVE_WORKERS <= cap:
        waiter = _WAITERS.popleft()
        if waiter.cancelled or waiter.loop.is_closed():
            waiter.cancelled = True
            continue
        waiter.granted = True
        try:
            waiter.loop.call_soon_threadsafe(_resolve_waiter_ok, waiter)
            return
        except RuntimeError:
            waiter.granted = False
            waiter.cancelled = True
            continue
    _ACTIVE_WORKERS = max(0, _ACTIVE_WORKERS - 1)


def _release_slot() -> None:
    with _STATE_LOCK:
        _release_slot_locked()


async def _acquire_slot(loop: asyncio.AbstractEventLoop, timeout_s: float) -> None:
    global _ACTIVE_WORKERS
    waiter: _Waiter | None = None
    with _STATE_LOCK:
        cap = max_ingestion_concurrency()
        if _ACTIVE_WORKERS < cap and not _WAITERS:
            _ACTIVE_WORKERS += 1
            return
        waiter = _Waiter(loop=loop, fut=loop.create_future())
        _WAITERS.append(waiter)

    timer = loop.call_later(timeout_s, _on_waiter_timeout, waiter)
    try:
        await waiter.fut
    except BaseException:
        with _STATE_LOCK:
            waiter.cancelled = True
            try:
                _WAITERS.remove(waiter)
            except ValueError:
                pass
            # If the finishing worker already handed its slot to this waiter before timeout/cancel,
            # return that slot immediately so concurrency never leaks.
            if waiter.granted:
                _release_slot_locked()
        raise
    finally:
        timer.cancel()


async def run_bounded_ingestion(fn: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
    """Acquire a worker-owned ingestion slot; keep slot held across caller timeout/cancel until fn exits."""
    loop = asyncio.get_running_loop()
    await _acquire_slot(loop, ingestion_admission_timeout_s())

    slot_lock = threading.Lock()
    slot_released = False

    def _release_once() -> None:
        nonlocal slot_released
        with slot_lock:
            if slot_released:
                return
            slot_released = True
        _release_slot()

    def _worker() -> _T:
        try:
            return fn(*args, **kwargs)
        finally:
            _release_once()

    try:
        cfut: Future[_T] = _get_executor().submit(_worker)
    except BaseException:
        _release_once()
        raise

    exec_timeout_s = ingestion_execution_timeout_s()
    done_fut: asyncio.Future[None] = loop.create_future()

    def _deliver_cfut_done() -> None:
        if not done_fut.done():
            done_fut.set_result(None)

    def _on_cfut_done(fut: Future[_T]) -> None:
        if fut.cancelled():
            _release_once()
        try:
            if not loop.is_closed():
                loop.call_soon_threadsafe(_deliver_cfut_done)
        except RuntimeError:
            pass

    cfut.add_done_callback(_on_cfut_done)

    def _on_exec_timeout() -> None:
        if not done_fut.done():
            done_fut.set_exception(
                IngestionTimeoutError("Quá thời gian xử lý tệp. Vui lòng thử lại sau.")
            )

    exec_timer = loop.call_later(exec_timeout_s, _on_exec_timeout)
    try:
        await done_fut
        return cfut.result()
    except BaseException:
        # Cancel only if still queued in executor; running worker keeps slot held until _worker finally runs.
        cfut.cancel()
        raise
    finally:
        exec_timer.cancel()