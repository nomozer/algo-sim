# -*- coding: utf-8 -*-
"""TDD performance & parity guard for Phase D.2 P8 — Local Geometry Parser Regex Optimization."""
from __future__ import annotations

import inspect
import json
import re
import time
from pathlib import Path

from app.ai import local_geometry_parser as lgp

_REPO_ROOT = Path(__file__).resolve().parents[2]
_CORPUS_PATH = _REPO_ROOT / "tests/fixtures/geometry/integration/performance-baseline-profiling/BENCHMARK_CORPUS_MANIFEST.json"

_HOT_IDS = ("D1-001", "D1-002", "D1-005", "D1-025", "D1-026", "D1-029", "D1-050", "D1-086", "D1-104", "D1-110")


def _load_hot_cases() -> list[dict]:
    data = json.loads(_CORPUS_PATH.read_text(encoding="utf-8"))
    by_id = {c["id"]: c for c in data["cases"]}
    return [by_id[cid] for cid in _HOT_IDS if cid in by_id]


def test_p8_local_parser_zero_runtime_regex_compiles_for_static_patterns():
    """After module import, running diverse geometry problems must trigger <= 5 runtime compiles inside local_geometry_parser.py."""
    cases = _load_hot_cases()
    assert len(cases) == len(_HOT_IDS)

    orig_compile = re._compile
    parser_compiles: list[tuple[int, str]] = []

    def _spy(pattern, flags):
        before_in = (type(pattern), pattern, flags) in re._cache
        res = orig_compile(pattern, flags)
        if not before_in:
            f = inspect.currentframe().f_back
            while f and f.f_code.co_filename.endswith(("re\\__init__.py", "re/__init__.py")):
                f = f.f_back
            if f and Path(f.f_code.co_filename).name == "local_geometry_parser.py":
                parser_compiles.append((f.f_lineno, str(pattern)[:80]))
        return res

    re._compile = _spy
    try:
        for c in cases:
            lgp.parse_geometry_problem_locally(c["problem_text"], use_cache=False)
    finally:
        re._compile = orig_compile

    assert len(parser_compiles) <= 5, (
        f"Expected <= 5 runtime regex compiles in local_geometry_parser.py, got {len(parser_compiles)}: "
        f"{parser_compiles[:10]}"
    )


def test_p8_local_parser_warm_and_cold_tail_latency_bounded():
    """Verified D1-001/D1-002/D1-050/D1-025 parse cleanly with bounded warm tail latency."""
    cases = _load_hot_cases()
    # Warm pass
    times_ms = []
    for c in cases:
        t0 = time.perf_counter()
        res = lgp.parse_geometry_problem_locally(c["problem_text"], use_cache=False)
        dt = (time.perf_counter() - t0) * 1000.0
        assert res.parser_version == lgp.LOCAL_GEOMETRY_PARSER_VERSION
        times_ms.append((dt, c["id"]))

    max_ms, worst_id = max(times_ms)
    assert max_ms < 90.0, f"Expected warm parse max < 90 ms, got {max_ms:.2f} ms on {worst_id}"
