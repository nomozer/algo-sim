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
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry"
RUN_DIR = _FIXTURES_RUNS_DIR / "rendering" / "standalone-visual-acceptance"
_EVAL_TOOLS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools"
CGVIS_DIR = _FIXTURES_RUNS_DIR / "integration" / "cross-session-validation"
CGVIS_TOOLS = _EVAL_TOOLS_DIR / "integration" / "cgvis" / "tools"
SRFRA_DIR = _FIXTURES_RUNS_DIR / "research" / "srfra"
SRFRA_TOOLS = _EVAL_TOOLS_DIR / "research" / "srfra" / "tools"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "planning" / "planning-efficiency-qualification"
CPSEQ_TOOLS = _EVAL_TOOLS_DIR / "planning" / "cpseq" / "tools"
CIRC_DIR = _FIXTURES_RUNS_DIR / "integration" / "coordinated-integration-reliability"
GCE_DIR = _FIXTURES_RUNS_DIR / "planning" / "cross-session-verified-learning"

for _p in (str(_EVAL_TOOLS_DIR), str(CPSEQ_TOOLS), str(SRFRA_TOOLS), str(CGVIS_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common_io as CIO  # noqa: E402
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
    return CIO.ensure_run_dirs({
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "raw": RUN_DIR / "raw",
        "fixtures": RUN_DIR / "fixtures",
        "screenshots": RUN_DIR / "screenshots",
    })


def _forbidden_regex() -> re.Pattern[str]:
    return C._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(MAIN_ROOT / "frontend"), "<MAIN_FRONTEND>"),
        (str(MAIN_ROOT / "frontend").replace("\\", "/"), "<MAIN_FRONTEND>"),
    )
    return CIO.sanitize_with_replacements(
        txt, replacements, base_sanitizer=C.sanitize_text, forbidden_re=_forbidden_regex()
    )


def write_json_clean(path: Path, data: Any) -> None:
    CIO.write_json_clean(path, data, sanitize=sanitize_text, forbidden_re=_forbidden_regex())


def write_text_clean(path: Path, text: str) -> None:
    CIO.write_text_clean(path, text, sanitize=sanitize_text, forbidden_re=_forbidden_regex())


dir_size_mib = CIO.dir_size_mib
