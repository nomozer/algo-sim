# -*- coding: utf-8 -*-
"""Shared harness helpers for Educational Construction Quality & Continual Learning Qualification (ECQCLQ)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry"
RUN_DIR = _FIXTURES_RUNS_DIR / "presentation" / "ecq"
_EVAL_TOOLS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools"

VACL_DIR = _FIXTURES_RUNS_DIR / "research" / "vacl"
VACL_TOOLS = _EVAL_TOOLS_DIR / "research" / "vacl" / "tools"
SVAF_DIR = _FIXTURES_RUNS_DIR / "rendering" / "standalone-visual-acceptance"
SVAF_TOOLS = _EVAL_TOOLS_DIR / "presentation" / "svaf" / "tools"
CGVIS_DIR = _FIXTURES_RUNS_DIR / "integration" / "cross-session-validation"
CGVIS_TOOLS = _EVAL_TOOLS_DIR / "integration" / "cgvis" / "tools"
CIRC_DIR = _FIXTURES_RUNS_DIR / "integration" / "coordinated-integration-reliability"
SRFRA_DIR = _FIXTURES_RUNS_DIR / "research" / "srfra"
SRFRA_TOOLS = _EVAL_TOOLS_DIR / "research" / "srfra" / "tools"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "planning" / "planning-efficiency-qualification"
CPSEQ_TOOLS = _EVAL_TOOLS_DIR / "planning" / "cpseq" / "tools"

for _p in (str(_EVAL_TOOLS_DIR), str(CPSEQ_TOOLS), str(SRFRA_TOOLS), str(CGVIS_TOOLS), str(SVAF_TOOLS), str(VACL_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common_io as CIO  # noqa: E402
import vacl_common as V  # noqa: E402
import svaf_common as SV  # noqa: E402
import srfra_common as SR  # noqa: E402

RUN_ID = "educational-construction-quality-continual-learning-qualification"
REPO_ROOT = V.REPO_ROOT
BACKEND_DIR = V.BACKEND_DIR
MAIN_ROOT = V.MAIN_ROOT
WT3_ROOT = V.WT3_ROOT
STORAGE_ROOT = V.STORAGE_ROOT
SS1_P10_STORAGE = V.SS1_P10_STORAGE
AMOCL_DATASET_PATH = V.AMOCL_DATASET_PATH

ECQ_WORK_ROOT = Path(os.environ.get("AXO_ECQ_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "ecq-working"))

REL98_PROFILE = V.REL98_PROFILE
REL98_SHA256 = V.REL98_SHA256
REL98_WEIGHTS_SHA256 = V.REL98_WEIGHTS_SHA256
CPSEQ_ENGINE = V.CPSEQ_ENGINE
WORK_UNITS_DEFAULT = dict(V.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(V.BUDGET_COMMON)

BASELINE_COMMIT = "696838f6c8334678339025c72ecf521fb2453ebc"
HISTORICAL_APP_TREE_28B0 = "38432de48f5cc07d807b57775e4b65928a67c39e"
HISTORICAL_APP_TREE_AE98 = "38432de48f5cc07d807b57775e4b65928a67c39e"

P = V.P
DynamicConstructionPlanner = V.DynamicConstructionPlanner
SearchBudget = V.SearchBudget
guide_factory = V.guide_factory
run_case = V.run_case
sha256_file = V.sha256_file
sha256_bytes = V.sha256_bytes
run_git = V.run_git
load_regression_pools = V.load_regression_pools
holdout69_fingerprints = V.holdout69_fingerprints
free_disk_gib = V.free_disk_gib
dir_size_mib = V.dir_size_mib


def make_run_dirs() -> dict[str, Path]:
    return CIO.ensure_run_dirs({
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "preregistered": RUN_DIR / "preregistered",
        "receipts": RUN_DIR / "receipts",
        "screenshots": RUN_DIR / "screenshots",
        "contact_sheets": RUN_DIR / "contact_sheets",
    })


def _forbidden_regex() -> re.Pattern[str]:
    return V._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(ECQ_WORK_ROOT), "<ECQ_WORK>"),
        (str(ECQ_WORK_ROOT).replace("\\", "/"), "<ECQ_WORK>"),
        (str(MAIN_ROOT / "frontend" / "dist"), "<MAIN_FRONTEND_DIST>"),
        (str(MAIN_ROOT / "frontend" / "dist").replace("\\", "/"), "<MAIN_FRONTEND_DIST>"),
    )
    return CIO.sanitize_with_replacements(
        txt, replacements, base_sanitizer=V.sanitize_text, forbidden_re=_forbidden_regex()
    )


def write_json_clean(path: Path, data: Any) -> None:
    CIO.write_json_clean(path, data, sanitize=sanitize_text, forbidden_re=_forbidden_regex())


def write_text_clean(path: Path, text: str) -> None:
    CIO.write_text_clean(path, text, sanitize=sanitize_text, forbidden_re=_forbidden_regex())


norm_text_key = CIO.norm_text_key
text_sha256 = CIO.text_sha256
tree_size_bytes = CIO.tree_size_bytes
