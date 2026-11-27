# -*- coding: utf-8 -*-
"""Bounded construction worker pool (`construction-worker-pool/1`).

Dynamic construction search is CPU-bound Python. Run inside the API process it competes with every other request for
the GIL (run optimized-engine-final-runtime-closure: `/api/health` p95 1.5–2.3 s under construction load). This module
moves exactly that work — bridge → planner → L0–L4 → Scene3D bundle — into a small persistent pool of spawned processes.
Hybrid, the Exact Answer Comparator and every attach / cache decision stay in the API process.

- Execution mode `AXO_CONSTRUCTION_EXECUTION`: `process` (default) | `inline` (rollback: the old in-process threads).
- Size = the admission capacity (`AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES`): a job is submitted only after a slot is taken,
  so the executor never holds more than one job per worker — no hidden queue.
- Lazy: no process starts until the first job (or `warm`, called at app start only when a construction path is on).
- A job carries the API process's `AXO_*` / `HYBRID_*` environment, applied in the worker before it runs, so a worker
  started earlier behaves exactly like an inline call made now.
- Workers drop secrets from their environment (provider keys, database URL); construction never calls a provider.
- Crash: a dead worker breaks the executor (`BrokenProcessPool` on its futures); the broken executor is discarded and
  the next job starts a fresh one. A running job cannot be stopped (`Future.cancel` only cancels jobs not yet started):
  the deadline is the planner's cooperative wall clock plus the caller's wait timeout, NOT a hard kill.
- IPC is pickle between this backend and its own children only; inputs are backend-validated objects, never client
  bytes.
"""
from __future__ import annotations

import multiprocessing
import os
import re
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
from typing import Any

WORKER_POOL_VERSION = "construction-worker-pool/1"
EXECUTION_MODES = ("process", "inline")
DEFAULT_EXECUTION = "process"
_ENV_PREFIXES = ("AXO_", "HYBRID_")
_SECRET = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|CREDENTIAL|DATABASE_URL|DSN", re.IGNORECASE)

#: True only inside a pool worker process (set by the initializer).
IN_WORKER = False


def execution_mode() -> str:
    m = (os.getenv("AXO_CONSTRUCTION_EXECUTION") or DEFAULT_EXECUTION).strip().lower()
    return m if m in EXECUTION_MODES else DEFAULT_EXECUTION


def _init_worker() -> None:
    global IN_WORKER
    IN_WORKER = True
    for k in [k for k in os.environ if _SECRET.search(k)]:
        del os.environ[k]
    os.environ["ALLOW_LIVE_AI"] = "0"
    _exit_with_parent()
    # Import what a job needs NOW, so a pre-spawned worker's first job does not pay ~2–3 s of imports (lifecycle run).
    import importlib

    for m in _PRELOAD:
        importlib.import_module(m)


#: The job modules: the hook's search (integration) and the routes' implementations (router → bridge, planner, Scene3D),
#: plus the Hybrid route and local parser that `analyze-text` calls. Never `app.main`, the database or a model runtime.
_PRELOAD = ("app.simulation.construction.router", "app.ai.adapter4_route", "app.ai.local_geometry_parser", "app.ai.slm_verified_normalizer")


def _exit_with_parent() -> None:
    """A worker exits when the API process dies without shutting the pool down (crash, OOM kill): otherwise it stays an
    orphan — measured on Windows, workers alive 15 s after the API interpreter was killed (lifecycle run)."""
    import multiprocessing.connection

    parent = multiprocessing.parent_process()
    if parent is None:
        return

    def watch() -> None:
        multiprocessing.connection.wait([parent.sentinel])
        os._exit(0)

    threading.Thread(target=watch, name="exit-with-parent", daemon=True).start()


def _env_snapshot() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k.startswith(_ENV_PREFIXES)}


def _run_job(env: dict[str, str], fn: Callable[..., Any], args: tuple[Any, ...]) -> Any:
    """Worker side: mirror the caller's construction environment, then run. One job per worker at a time."""
    for k in [k for k in os.environ if k.startswith(_ENV_PREFIXES) and k not in env]:
        del os.environ[k]
    os.environ.update(env)
    return fn(*args)


def _ping(delay_s: float = 0.0) -> dict[str, Any]:
    if delay_s:
        time.sleep(delay_s)
    return {"pid": os.getpid(), "in_worker": IN_WORKER}


class WorkerPool:
    def __init__(self, workers: int) -> None:
        self.workers = workers
        self._lock = threading.Lock()
        self._ex: ProcessPoolExecutor | None = None
        self.generation = 0  # executors created so far
        self.restarts = 0    # broken executors discarded

    def _executor(self) -> ProcessPoolExecutor:
        with self._lock:
            if self._ex is None:
                self._ex = ProcessPoolExecutor(
                    max_workers=self.workers, mp_context=multiprocessing.get_context("spawn"), initializer=_init_worker
                )
                self.generation += 1
            return self._ex

    def _discard(self, ex: ProcessPoolExecutor) -> None:
        with self._lock:
            if self._ex is not ex:
                return
            self._ex = None
            self.restarts += 1
        # Not inline: this runs as a future callback on the broken executor's own manager thread, where `shutdown`
        # contends for the lock that thread holds while it fails the futures (the slot callbacks would never run).
        threading.Thread(target=ex.shutdown, kwargs={"wait": False, "cancel_futures": True}, daemon=True).start()

    def submit(self, fn: Callable[..., Any], *args: Any) -> Future:
        env = _env_snapshot()
        ex = self._executor()
        try:
            fut = ex.submit(_run_job, env, fn, args)
        except BrokenProcessPool:  # a worker died since the last job: replace the executor once
            self._discard(ex)
            ex = self._executor()
            fut = ex.submit(_run_job, env, fn, args)
        fut.add_done_callback(
            lambda f, ex=ex: self._discard(ex) if not f.cancelled() and isinstance(f.exception(), BrokenProcessPool) else None
        )
        return fut

    def started(self) -> bool:
        with self._lock:
            return self._ex is not None

    def pids(self) -> list[int]:
        """Live worker PIDs (telemetry / measurement only: reads the executor's process table)."""
        with self._lock:
            procs = getattr(self._ex, "_processes", None) or {}
            return sorted(p.pid for p in procs.values() if p.is_alive())

    def warm(self) -> None:
        """Start every worker now (each job sleeps briefly so the executor must spawn a process per job)."""
        for f in [self.submit(_ping, 0.2) for _ in range(self.workers)]:
            f.result()

    def shutdown(self) -> None:
        with self._lock:
            ex, self._ex = self._ex, None
        if ex is not None:
            ex.shutdown(wait=True, cancel_futures=True)


_POOL: WorkerPool | None = None
_POOL_LOCK = threading.Lock()


def pool() -> WorkerPool:
    """The process-wide pool, sized to the admission capacity (read once, at first use)."""
    global _POOL
    with _POOL_LOCK:
        if _POOL is None:
            from .admission import controller

            _POOL = WorkerPool(controller().capacity)
        return _POOL


def construction_enabled() -> bool:
    from .integration import resolve_dynamic_construction_mode
    from .router import routes_mode

    return routes_mode() != "off" or resolve_dynamic_construction_mode() == "experimental"


def warm_if_enabled() -> bool:
    """App start: pre-spawn the workers only when a construction path is on and execution is `process`."""
    if execution_mode() != "process" or not construction_enabled():
        return False
    pool().warm()
    return True


def shutdown() -> None:
    """App stop: wait for running jobs, cancel queued ones, reap every worker. Idempotent."""
    with _POOL_LOCK:
        p = _POOL
    if p is not None:
        p.shutdown()
