# -*- coding: utf-8 -*-
"""Shared harness helpers for Standalone Visual Acceptance & Feedback Learning Readiness (SVAF)."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "standalone-visual-acceptance-feedback-learning-readiness"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
CGVIS_DIR = _FIXTURES_RUNS_DIR / "cross-session-geometry-validation-integration-support"
CGVIS_TOOLS = _RUNS_DIR / "cross-session-geometry-validation-integration-support" / "tools"
SRFRA_DIR = _FIXTURES_RUNS_DIR / "scientific-research-freeze-reproducibility-audit"
SRFRA_TOOLS = _RUNS_DIR / "scientific-research-freeze-reproducibility-audit" / "tools"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification"
CPSEQ_TOOLS = _RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "tools"
CIRC_DIR = _FIXTURES_RUNS_DIR / "coordinated-integration-reliability-closure"
GCE_DIR = _FIXTURES_RUNS_DIR / "geometry-capability-expansion-cross-session-verified-learning"

for _p in (str(CPSEQ_TOOLS), str(SRFRA_TOOLS), str(CGVIS_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cgvis_common as C  # noqa: E402

SVAF_RUN_ID = "standalone-visual-acceptance-feedback-learning-readiness"
CGVIS_ACTUAL_HEAD = "fcd900f85f817c17b99a629d345577b142f0bced"
CGVIS_SUMMARY_TYPO_HASH = "fcd900f85f817c17b99a629d345577b5ac2c4fbd"

REPO_ROOT = C.REPO_ROOT
BACKEND_DIR = C.BACKEND_DIR
MAIN_ROOT = C.MAIN_ROOT
WT3_ROOT = C.WT3_ROOT
STORAGE_ROOT = C.STORAGE_ROOT
SS1_P10_STORAGE = C.SS1_P10_STORAGE

FROZEN_EVAL_COMMIT = C.FROZEN_EVAL_COMMIT
FROZEN_APP_TREE = C.FROZEN_APP_TREE
SRFRA_HEAD_COMMIT = C.SRFRA_HEAD_COMMIT
ORIG_INTEGRATION_COMMIT = C.ORIG_INTEGRATION_COMMIT
SS1_PHASE10_COMMIT = C.SS1_PHASE10_COMMIT
MAIN_COMMIT = C.MAIN_COMMIT

CPSEQ_ENGINE = C.CPSEQ_ENGINE
REL98_PROFILE = C.REL98_PROFILE
REL98_SHA256 = C.REL98_SHA256
REL98_WEIGHTS_SHA256 = C.REL98_WEIGHTS_SHA256
WORK_UNITS_DEFAULT = dict(C.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(C.BUDGET_COMMON)

DynamicConstructionPlanner = C.DynamicConstructionPlanner
SearchBudget = C.SearchBudget
guide_factory = C.guide_factory
run_case = C.run_case
verify_plans_uncached_l0_l4_and_student = C.verify_plans_uncached_l0_l4_and_student
sha256_file = C.sha256_file
run_git = C.run_git
P = C.P


def make_run_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "raw": RUN_DIR / "raw",
        "fixtures": RUN_DIR / "fixtures",
        "screenshots": RUN_DIR / "screenshots",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _forbidden_regex() -> re.Pattern[str]:
    return C._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(MAIN_ROOT / "frontend"), "<MAIN_FRONTEND>"),
        (str(MAIN_ROOT / "frontend").replace("\\", "/"), "<MAIN_FRONTEND>"),
    )
    out = txt
    for src, dst in replacements:
        out = out.replace(src, dst)
    out = C.sanitize_text(out)
    pat = _forbidden_regex()
    if pat.search(out):
        out = pat.sub("<LOCAL_PATH>/", out)
    return out


def write_json_clean(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    clean = sanitize_text(raw)
    if _forbidden_regex().search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def write_text_clean(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = sanitize_text(text)
    if _forbidden_regex().search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def dir_size_mib(path: Path) -> float:
    if not path.exists():
        return 0.0
    total = sum(f.stat().st_size for f in path.rglob("*") if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc")
    return round(total / (1024.0 * 1024.0), 3)
