# -*- coding: utf-8 -*-
"""Bounded in-process asyncio single-flight coalescer for shareable cache-miss compute.

Designed strictly for single-process uvicorn deployments (Phase D.2 P7).
Coalesces concurrent cache-miss executions sharing the same immutable cache identity so only
one leader performs the deterministic/AI solve and cache write while followers wait for a
deep-isolated copy of the result.

Invariants:
- Never coalesces user authentication, authorization, quota/trial reservation, or per-request
  provenance/telemetry — callers must run all user-scoped gates BEFORE entering `do()`.
- Bounded in-flight registry (`max_entries`, default 512): fails open (direct execution) if
  capacity is saturated so memory stays strictly bounded and unrelated keys never serialize.
- Deep-copy isolation: every caller receives an independent `copy.deepcopy` of the value so
  mutating one response never leaks into another request or cached object.
- Cancellation & timeout safety: cancelling or timing out a single follower does NOT cancel
  the leader or other active waiters; cancelling all waiters cancels the underlying task and
  cleans up the registry entry immediately (zero orphan tasks / zero memory leaks).
"""
from __future__ import annotations

import asyncio
import copy
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Generic, Hashable, Literal, TypeVar

T = TypeVar("T")


@dataclass(frozen=True)
class SingleFlightResult(Generic[T]):
    value: T
    role: Literal["leader", "follower"]


class _InFlightEntry:
    __slots__ = ("task", "waiters")

    def __init__(self, task: asyncio.Task[Any]) -> None:
        self.task = task
        self.waiters = 0


class SingleFlightGroup:
    """Per-event-loop bounded single-flight group keyed by any hashable identity."""

    def __init__(self, *, max_entries: int = 512) -> None:
        if max_entries < 1:
            raise ValueError("max_entries must be >= 1")
        self._max_entries = int(max_entries)
        self._inflight: dict[tuple[int, Hashable], _InFlightEntry] = {}

    def in_flight_count(self) -> int:
        return len(self._inflight)

    async def do(
        self,
        key: Hashable,
        fn: Callable[[], Awaitable[T]],
        *,
        timeout_s: float | None = None,
    ) -> SingleFlightResult[T]:
        loop = asyncio.get_running_loop()
        map_key = (id(loop), key)
        entry = self._inflight.get(map_key)
        role: Literal["leader", "follower"]

        if entry is not None:
            role = "follower"
        else:
            if len(self._inflight) >= self._max_entries:
                # Fail-open under registry saturation so memory stays bounded.
                val = await (asyncio.wait_for(fn(), timeout=timeout_s) if timeout_s is not None else fn())
                return SingleFlightResult(value=copy.deepcopy(val), role="leader")

            role = "leader"
            task: asyncio.Task[Any] = loop.create_task(fn())
            entry = _InFlightEntry(task)
            self._inflight[map_key] = entry

            def _on_done(done_task: asyncio.Task[Any], _mk=map_key, _ent=entry) -> None:
                if self._inflight.get(_mk) is _ent:
                    self._inflight.pop(_mk, None)
                if not done_task.cancelled():
                    # Retrieve any exception so asyncio never logs "Task exception was never retrieved".
                    done_task.exception()

            task.add_done_callback(_on_done)

        entry.waiters += 1
        try:
            shielded = asyncio.shield(entry.task)
            if timeout_s is not None:
                raw = await asyncio.wait_for(shielded, timeout=timeout_s)
            else:
                raw = await shielded
            return SingleFlightResult(value=copy.deepcopy(raw), role=role)
        finally:
            entry.waiters -= 1
            if entry.waiters <= 0 and not entry.task.done():
                if self._inflight.get(map_key) is entry:
                    self._inflight.pop(map_key, None)
                entry.task.cancel()
