# -*- coding: utf-8 -*-
"""Low-overhead, opt-in monotonic stage profiler for the AlgoSim analysis pipeline.

Design invariants:
- Strictly off by default (`AXO_PIPELINE_PROFILE != "1"` and no active `profile_scope()`):
  zero heap allocations, zero logging, zero response mutations on normal requests.
- Uses `time.perf_counter()` (wall-clock) and `time.process_time()` (CPU) monotonically.
- Never records PII, raw problem statements, tokens, cookies, emails, or IP addresses —
  only canonical stage identifiers, numeric durations, and static categorical metadata.
"""
from __future__ import annotations

import contextvars
import os
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator

PROFILER_SCHEMA_VERSION = "pipeline-stage-profile/1"

# Canonical S01–S15 stage catalogue for POST /api/analyze and offline geometry runs
CANONICAL_STAGES: tuple[str, ...] = (
    "S01_http_validation_auth_idempotency",
    "S02_usage_ledger_reserve",
    "S03_input_ingestion_normalization",
    "S04_route_plan_cache_key",
    "S05_cache_lookup",
    "S06_domain_scope_gate",
    "S07_model1_local_parser",
    "S08_model1_local_slm_or_extractor",
    "S09_source_gate_and_bridge",
    "S10_fact_graph_and_planner",
    "S11_registry_and_exact_kernel",
    "S12_scene3d_and_adapter4",
    "S13_cache_store",
    "S14_usage_ledger_finalize",
    "S15_response_serialization",
)


@dataclass
class StageSample:
    stage: str
    calls: int = 0
    wall_ms: float = 0.0
    cpu_ms: float = 0.0


@dataclass
class RequestProfile:
    request_started_wall: float = field(default_factory=time.perf_counter)
    request_started_cpu: float = field(default_factory=time.process_time)
    stages: dict[str, StageSample] = field(default_factory=dict)
    meta: dict[str, str | int | float | bool | None] = field(default_factory=dict)

    def add_duration(self, stage: str, wall_s: float, cpu_s: float) -> None:
        sample = self.stages.get(stage)
        if sample is None:
            sample = StageSample(stage=stage)
            self.stages[stage] = sample
        sample.calls += 1
        sample.wall_ms += max(0.0, wall_s * 1000.0)
        sample.cpu_ms += max(0.0, cpu_s * 1000.0)

    def set_meta(self, key: str, value: str | int | float | bool | None) -> None:
        # Strict allowlist: never store free-text user input or credentials.
        if key in {
            "route_mode",
            "cache_state",
            "route_status",
            "reason_code",
            "local_parse_status",
            "used_local_slm",
            "http_status",
        }:
            self.meta[key] = value

    def to_dict(self) -> dict[str, Any]:
        total_wall_ms = max(0.0, (time.perf_counter() - self.request_started_wall) * 1000.0)
        total_cpu_ms = max(0.0, (time.process_time() - self.request_started_cpu) * 1000.0)
        return {
            "schema_version": PROFILER_SCHEMA_VERSION,
            "total_wall_ms": round(total_wall_ms, 4),
            "total_cpu_ms": round(total_cpu_ms, 4),
            "meta": dict(self.meta),
            "stages": {
                k: {
                    "calls": v.calls,
                    "wall_ms": round(v.wall_ms, 4),
                    "cpu_ms": round(v.cpu_ms, 4),
                }
                for k, v in self.stages.items()
            },
        }


_active_profile: contextvars.ContextVar[RequestProfile | None] = contextvars.ContextVar(
    "axo_pipeline_profile", default=None
)


def profiling_env_enabled() -> bool:
    return os.getenv("AXO_PIPELINE_PROFILE", "0") == "1"


def current_profile() -> RequestProfile | None:
    return _active_profile.get()


@contextmanager
def profile_scope(*, force: bool = False) -> Iterator[RequestProfile | None]:
    """Open a scoped stage-timing context if forced or `AXO_PIPELINE_PROFILE=1`."""
    if not force and not profiling_env_enabled():
        yield None
        return
    prof = RequestProfile()
    token = _active_profile.set(prof)
    try:
        yield prof
    finally:
        _active_profile.reset(token)


@contextmanager
def record_stage(stage: str) -> Iterator[None]:
    """Record monotonic wall and CPU time for `stage` when profiling is active; no-op when off."""
    prof = _active_profile.get()
    if prof is None:
        yield
        return
    w0 = time.perf_counter()
    c0 = time.process_time()
    try:
        yield
    finally:
        prof.add_duration(stage, time.perf_counter() - w0, time.process_time() - c0)


def format_server_timing(prof: RequestProfile) -> str:
    """Format RFC 6797 / W3C Server-Timing header with non-PII stage durations only."""
    parts: list[str] = []
    for stage, sample in prof.stages.items():
        safe = "".join(ch if (ch.isalnum() or ch in "_-") else "_" for ch in stage)
        parts.append(f"{safe};dur={sample.wall_ms:.2f}")
    total_ms = max(0.0, (time.perf_counter() - prof.request_started_wall) * 1000.0)
    parts.append(f"total;dur={total_ms:.2f}")
    return ", ".join(parts)
