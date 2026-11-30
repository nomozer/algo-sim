# -*- coding: utf-8 -*-
"""Unit tests for opt-in low-overhead pipeline stage profiling (`app.observability.pipeline_profiler`)."""
from __future__ import annotations

import time

from app.observability.pipeline_profiler import (
    PROFILER_SCHEMA_VERSION,
    current_profile,
    format_server_timing,
    profile_scope,
    profiling_env_enabled,
    record_stage,
)


def test_profiler_disabled_by_default_zero_overhead(monkeypatch):
    monkeypatch.delenv("AXO_PIPELINE_PROFILE", raising=False)
    assert profiling_env_enabled() is False
    assert current_profile() is None

    t0 = time.perf_counter()
    with profile_scope() as prof:
        assert prof is None
        for _ in range(500):
            with record_stage("S05_cache_lookup"):
                pass
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert current_profile() is None
    # 500 no-op stage scopes must complete well under 15 ms (negligible overhead when off)
    assert elapsed_ms < 15.0, f"Unexpected disabled overhead: {elapsed_ms:.3f} ms"


def test_profiler_opt_in_records_monotonic_wall_and_cpu_without_pii(monkeypatch):
    monkeypatch.setenv("AXO_PIPELINE_PROFILE", "1")
    assert profiling_env_enabled() is True

    with profile_scope() as prof:
        assert prof is not None
        prof.set_meta("route_mode", "local-first")
        prof.set_meta("cache_state", "miss")
        # Non-allowlisted / PII-like keys must be silently dropped
        prof.set_meta("problem_text", "Cho hình chóp S.ABCD secret text")
        prof.set_meta("email", "student@example.com")
        prof.set_meta("cookie", "secret-token")

        with record_stage("S05_cache_lookup"):
            _ = sum(i * i for i in range(2000))
        with record_stage("S11_registry_and_exact_kernel"):
            _ = sum(i * i for i in range(4000))
        with record_stage("S05_cache_lookup"):
            _ = sum(i * i for i in range(1000))

        payload = prof.to_dict()
        timing_hdr = format_server_timing(prof)

    assert current_profile() is None
    assert payload["schema_version"] == PROFILER_SCHEMA_VERSION
    assert payload["total_wall_ms"] >= 0.0
    assert payload["total_cpu_ms"] >= 0.0
    assert payload["meta"] == {"route_mode": "local-first", "cache_state": "miss"}
    assert "problem_text" not in payload["meta"]
    assert "email" not in payload["meta"]
    assert "cookie" not in payload["meta"]
    assert payload["stages"]["S05_cache_lookup"]["calls"] == 2
    assert payload["stages"]["S05_cache_lookup"]["wall_ms"] >= 0.0
    assert payload["stages"]["S11_registry_and_exact_kernel"]["calls"] == 1
    assert "S05_cache_lookup;dur=" in timing_hdr
    assert "S11_registry_and_exact_kernel;dur=" in timing_hdr
    assert "total;dur=" in timing_hdr
    assert "secret" not in timing_hdr
    assert "example.com" not in timing_hdr
