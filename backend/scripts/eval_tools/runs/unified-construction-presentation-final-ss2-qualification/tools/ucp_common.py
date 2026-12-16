# -*- coding: utf-8 -*-
"""Shared harness helpers for Unified Construction Presentation & Final SS2 Qualification (UCPFSQ)."""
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
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "unified-construction-presentation-final-ss2-qualification"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"

ECQ_DIR = _FIXTURES_RUNS_DIR / "educational-construction-quality-continual-learning-qualification"
ECQ_TOOLS = _RUNS_DIR / "educational-construction-quality-continual-learning-qualification" / "tools"
VACL_DIR = _FIXTURES_RUNS_DIR / "verified-autonomous-continual-learning-implementation"
VACL_TOOLS = _RUNS_DIR / "verified-autonomous-continual-learning-implementation" / "tools"
SVAF_DIR = _FIXTURES_RUNS_DIR / "standalone-visual-acceptance-feedback-learning-readiness"
SVAF_TOOLS = _RUNS_DIR / "standalone-visual-acceptance-feedback-learning-readiness" / "tools"
CGVIS_DIR = _FIXTURES_RUNS_DIR / "cross-session-geometry-validation-integration-support"
CGVIS_TOOLS = _RUNS_DIR / "cross-session-geometry-validation-integration-support" / "tools"
CIRC_DIR = _FIXTURES_RUNS_DIR / "coordinated-integration-reliability-closure"
SRFRA_DIR = _FIXTURES_RUNS_DIR / "scientific-research-freeze-reproducibility-audit"
SRFRA_TOOLS = _RUNS_DIR / "scientific-research-freeze-reproducibility-audit" / "tools"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification"
CPSEQ_TOOLS = _RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "tools"

for _p in (str(ECQ_TOOLS), str(CPSEQ_TOOLS), str(SRFRA_TOOLS), str(CGVIS_TOOLS), str(SVAF_TOOLS), str(VACL_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecq_common as EC  # noqa: E402
import vacl_common as V  # noqa: E402
import svaf_common as SV  # noqa: E402
import srfra_common as SR  # noqa: E402

RUN_ID = "unified-construction-presentation-final-ss2-qualification"
REPO_ROOT = V.REPO_ROOT
BACKEND_DIR = V.BACKEND_DIR
FRONTEND_DIR = REPO_ROOT / "frontend"
FRONTEND_DIST_DIR = FRONTEND_DIR / "dist"
MAIN_ROOT = V.MAIN_ROOT
WT3_ROOT = V.WT3_ROOT
STORAGE_ROOT = V.STORAGE_ROOT
SS1_P10_STORAGE = V.SS1_P10_STORAGE
AMOCL_DATASET_PATH = V.AMOCL_DATASET_PATH

UCP_WORK_ROOT = Path(os.environ.get("AXO_UCP_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "ucp-working"))

REL98_PROFILE = V.REL98_PROFILE
REL98_SHA256 = V.REL98_SHA256
REL98_WEIGHTS_SHA256 = V.REL98_WEIGHTS_SHA256
CPSEQ_ENGINE = V.CPSEQ_ENGINE
WORK_UNITS_DEFAULT = dict(V.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(V.BUDGET_COMMON)

BASELINE_COMMIT = "c1183d7f1702e94335301cfefe5799164103ae9c"
CPSEQ_EVAL_COMMIT = "28b0d933a92c3d0a899826cdff7d6ab0ae5faf54"
FROZEN_CPSEQ_APP_TREE = "38432de48f5cc07d807b57775e4b65928a67c39e"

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
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "receipts": RUN_DIR / "receipts",
        "screenshots": RUN_DIR / "screenshots",
        "contact_sheets": RUN_DIR / "contact_sheets",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _forbidden_regex() -> re.Pattern[str]:
    return EC._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(UCP_WORK_ROOT), "<UCP_WORK>"),
        (str(UCP_WORK_ROOT).replace("\\", "/"), "<UCP_WORK>"),
        (str(FRONTEND_DIST_DIR), "<WT01_FRONTEND_DIST>"),
        (str(FRONTEND_DIST_DIR).replace("\\", "/"), "<WT01_FRONTEND_DIST>"),
    )
    out = txt
    for src, dst in replacements:
        out = out.replace(src, dst)
    out = EC.sanitize_text(out)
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


def norm_text_key(text: str) -> str:
    return " ".join((text or "").split()).strip().lower()


def text_sha256(text: str) -> str:
    return hashlib.sha256(norm_text_key(text).encode("utf-8")).hexdigest()
