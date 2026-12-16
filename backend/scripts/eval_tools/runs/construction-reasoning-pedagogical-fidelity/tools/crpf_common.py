# -*- coding: utf-8 -*-
"""Shared harness helpers for Construction Reasoning & Pedagogical Fidelity (CRPF)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-reasoning-pedagogical-fidelity"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"

UCP_DIR = _FIXTURES_RUNS_DIR / "unified-construction-presentation-final-ss2-qualification"
UCP_TOOLS = _RUNS_DIR / "unified-construction-presentation-final-ss2-qualification" / "tools"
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

for _p in (
    str(UCP_TOOLS),
    str(ECQ_TOOLS),
    str(CPSEQ_TOOLS),
    str(SRFRA_TOOLS),
    str(CGVIS_TOOLS),
    str(SVAF_TOOLS),
    str(VACL_TOOLS),
    str(TOOLS_DIR),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import ecq_common as EC  # noqa: E402
import srfra_common as SR  # noqa: E402
import svaf_common as SV  # noqa: E402
import ucp_common as U  # noqa: E402
import vacl_common as V  # noqa: E402

RUN_ID = "construction-reasoning-pedagogical-fidelity"
REPO_ROOT = U.REPO_ROOT
BACKEND_DIR = U.BACKEND_DIR
FRONTEND_DIR = U.FRONTEND_DIR
FRONTEND_DIST_DIR = U.FRONTEND_DIST_DIR
MAIN_ROOT = U.MAIN_ROOT
WT3_ROOT = U.WT3_ROOT
STORAGE_ROOT = U.STORAGE_ROOT
SS1_P10_STORAGE = U.SS1_P10_STORAGE
AMOCL_DATASET_PATH = U.AMOCL_DATASET_PATH

CRPF_WORK_ROOT = Path(
    os.environ.get("AXO_CRPF_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "crpf-working")
)
UCP_WORK_ROOT = U.UCP_WORK_ROOT

REL98_PROFILE = U.REL98_PROFILE
REL98_SHA256 = U.REL98_SHA256
REL98_WEIGHTS_SHA256 = U.REL98_WEIGHTS_SHA256
CPSEQ_ENGINE = U.CPSEQ_ENGINE
WORK_UNITS_DEFAULT = dict(U.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(U.BUDGET_COMMON)

BASELINE_COMMIT = "9a7c73c5e11d100fd9c48d951cfd7ba3a0f86099"
PREV_ECQ_COMMIT = "30b44cea4c637efe7addb18224b94605b249b985"
CPSEQ_EVAL_COMMIT = U.CPSEQ_EVAL_COMMIT
FROZEN_CPSEQ_APP_TREE = U.FROZEN_CPSEQ_APP_TREE

P = U.P
DynamicConstructionPlanner = U.DynamicConstructionPlanner
SearchBudget = U.SearchBudget
guide_factory = U.guide_factory
run_case = U.run_case
sha256_file = U.sha256_file
sha256_bytes = U.sha256_bytes
run_git = U.run_git
load_regression_pools = U.load_regression_pools
holdout69_fingerprints = U.holdout69_fingerprints
free_disk_gib = U.free_disk_gib
dir_size_mib = U.dir_size_mib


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
    return U._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(CRPF_WORK_ROOT), "<CRPF_WORK>"),
        (str(CRPF_WORK_ROOT).replace("\\", "/"), "<CRPF_WORK>"),
    )
    out = txt
    for src, dst in replacements:
        out = out.replace(src, dst)
    out = U.sanitize_text(out)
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
