# -*- coding: utf-8 -*-
"""Shared harness helpers for Construction Presentation Policy & Final Validation (CPPFV)."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry"
RUN_DIR = _FIXTURES_RUNS_DIR / "presentation" / "presentation-policy-validation"
_EVAL_TOOLS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools"

GCRPQ_DIR = _FIXTURES_RUNS_DIR / "presentation" / "pedagogical-qualification"
GCRPQ_TOOLS = _EVAL_TOOLS_DIR / "presentation" / "gcrpq" / "tools"
CRPF_DIR = _FIXTURES_RUNS_DIR / "presentation" / "crpf"
CRPF_TOOLS = _EVAL_TOOLS_DIR / "presentation" / "crpf" / "tools"
UCP_DIR = _FIXTURES_RUNS_DIR / "presentation" / "ucp"
UCP_TOOLS = _EVAL_TOOLS_DIR / "presentation" / "ucp" / "tools"

for _p in (str(_EVAL_TOOLS_DIR), str(CRPF_TOOLS), str(UCP_TOOLS), str(GCRPQ_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common_io as CIO  # noqa: E402
import gcrpq_common as G  # noqa: E402
import crpf_common as C  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
from app.simulation.construction import bridge as B, operators as OP, policy as P, state as ST  # noqa: E402

RUN_ID = "construction-presentation-policy-final-validation"
REPO_ROOT = G.REPO_ROOT
BACKEND_DIR = G.BACKEND_DIR
FRONTEND_DIR = G.FRONTEND_DIR
FRONTEND_DIST_DIR = G.FRONTEND_DIST_DIR
MAIN_ROOT = G.MAIN_ROOT
WT3_ROOT = G.WT3_ROOT
STORAGE_ROOT = G.STORAGE_ROOT

CPPFV_WORK_ROOT = Path(
    os.environ.get("AXO_CPPFV_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "cppfv-working")
)
GCRPQ_WORK_ROOT = G.GCRPQ_WORK_ROOT

BASELINE_COMMIT = "7ded6e49400a110c969a763781a678a557bc57a5"
CPSEQ_EVAL_COMMIT = G.CPSEQ_EVAL_COMMIT
FROZEN_CPSEQ_APP_TREE = G.FROZEN_CPSEQ_APP_TREE
OPERATOR_CONTRACT_HASH_V2 = "be5d09cbf387319c"
REL98_SHA256 = G.REL98_SHA256
REL98_WEIGHTS_SHA256 = G.REL98_WEIGHTS_SHA256
REL98_PROFILE = G.REL98_PROFILE
CPSEQ_ENGINE = G.CPSEQ_ENGINE
BUDGET_COMMON = dict(G.BUDGET_COMMON)

DynamicConstructionPlanner = G.DynamicConstructionPlanner
SearchBudget = G.SearchBudget
guide_factory = G.guide_factory
sha256_file = G.sha256_file
sha256_bytes = G.sha256_bytes
run_git = G.run_git
free_disk_gib = G.free_disk_gib
dir_size_mib = G.dir_size_mib
norm_text_key = G.norm_text_key
text_sha256 = G.text_sha256
materialize_case = G.materialize_blind_case


def make_run_dirs() -> dict[str, Path]:
    return CIO.ensure_run_dirs({
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "preregistered": RUN_DIR / "preregistered",
        "visual": RUN_DIR / "visual",
    })


def _forbidden_regex() -> re.Pattern[str]:
    return G._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(CPPFV_WORK_ROOT), "<CPPFV_WORK>"),
        (str(CPPFV_WORK_ROOT).replace("\\", "/"), "<CPPFV_WORK>"),
    )
    return CIO.sanitize_with_replacements(
        txt, replacements, base_sanitizer=G.sanitize_text, forbidden_re=_forbidden_regex()
    )


def write_json_clean(path: Path, data: Any) -> None:
    CIO.write_json_clean(path, data, sanitize=sanitize_text, forbidden_re=_forbidden_regex())


def write_text_clean(path: Path, text: str) -> None:
    CIO.write_text_clean(path, text, sanitize=sanitize_text, forbidden_re=_forbidden_regex())


def gcrpq_blind_fingerprints() -> dict[str, set[str]]:
    p = GCRPQ_DIR / "preregistered" / "independent_qualification_set.json"
    cids: set[str] = set()
    ts: set[str] = set()
    if p.is_file():
        d = json.loads(p.read_text(encoding="utf-8"))
        for c in d.get("cases") or ():
            if c.get("case_id"):
                cids.add(str(c["case_id"]))
            if c.get("problem_text"):
                ts.add(text_sha256(str(c["problem_text"])))
    return {"case_ids": cids, "text_sha256": ts}
