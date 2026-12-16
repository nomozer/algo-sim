# -*- coding: utf-8 -*-
"""Shared harness helpers for Cross-Session Geometry Validation & Integration Support (CGVIS)."""
from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "cross-session-geometry-validation-integration-support"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
SRFRA_DIR = _FIXTURES_RUNS_DIR / "scientific-research-freeze-reproducibility-audit"
SRFRA_TOOLS = _RUNS_DIR / "scientific-research-freeze-reproducibility-audit" / "tools"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification"
CPSEQ_TOOLS = _RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "tools"
CIRC_DIR = _FIXTURES_RUNS_DIR / "coordinated-integration-reliability-closure"
GCE_DIR = _FIXTURES_RUNS_DIR / "geometry-capability-expansion-cross-session-verified-learning"

for _p in (str(CPSEQ_TOOLS), str(SRFRA_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import srfra_common as S  # noqa: E402

REPO_ROOT = S.REPO_ROOT
BACKEND_DIR = S.BACKEND_DIR
MAIN_ROOT = REPO_ROOT.parents[2]
WT3_ROOT = REPO_ROOT.parent / "model1-development-optimization"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT") or str(REPO_ROOT.parents[4] / "axo-storage"))
SS1_P10_RUN_REL = "tests/fixtures/geometry/runs/model1-semantic-learning-generalization"
SS1_P10_STORAGE = STORAGE_ROOT / "research" / "SS1" / "semantic-learning-generalization-20261206"

RUN_ID = "cross-session-geometry-validation-integration-support"
SRFRA_HEAD_COMMIT = "6c7def2ca77c745ed79a44b8d0413fbe5803c25d"
FROZEN_EVAL_COMMIT = S.CPSEQ_EVAL_COMMIT
FROZEN_APP_TREE = "38432de48f5cc07d807b57775e4b65928a67c39e"
ORIG_INTEGRATION_COMMIT = S.ORIG_INTEGRATION_COMMIT
SS1_PHASE9_COMMIT = S.CIRC_BASELINE_COMMIT
SS1_PHASE10_COMMIT = "1d2fed64134657784fe10b980df32b023d7f654a"
MAIN_COMMIT = "9d8dfa04ad608b0ad521978d36d22eaeb785be88"

CPSEQ_ENGINE = S.CPSEQ_ENGINE
REL98_PROFILE = S.REL98_PROFILE
REL98_SHA256 = S.REL98_SHA256
REL98_WEIGHTS_SHA256 = "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"
WORK_UNITS_DEFAULT = dict(S.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(S.BUDGET_COMMON)

DynamicConstructionPlanner = S.DynamicConstructionPlanner
SearchBudget = S.SearchBudget
guide_factory = S.guide_factory
run_case = S.run_case
verify_plans_uncached_l0_l4_and_student = S.verify_plans_uncached_l0_l4_and_student
sha256_file = S.sha256_file
run_git = S.run_git
P = S.P


def make_run_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "fixtures": RUN_DIR / "fixtures",
        "raw": RUN_DIR / "raw",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _forbidden_regex() -> re.Pattern[str]:
    roots = ["".join(parts) for parts in (
        ("C:", "\\\\", "Users", "\\\\"),
        ("C:", "/", "Users", "/"),
        ("D:", "\\\\", "Documents", "\\\\"),
        ("D:", "/", "Documents", "/"),
        ("D:", "\\\\", "tmp", "\\\\"),
        ("D:", "/", "tmp", "/"),
        ("C:", "\\\\", "tmp", "\\\\"),
        ("C:", "/", "tmp", "/"),
    )]
    return re.compile("|".join(re.escape(r) for r in roots), re.IGNORECASE)


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(REPO_ROOT), "<WT01_ROOT>"),
        (str(REPO_ROOT).replace("\\", "/"), "<WT01_ROOT>"),
        (str(WT3_ROOT), "<WT03_ROOT>"),
        (str(WT3_ROOT).replace("\\", "/"), "<WT03_ROOT>"),
        (str(MAIN_ROOT), "<MAIN_ROOT>"),
        (str(MAIN_ROOT).replace("\\", "/"), "<MAIN_ROOT>"),
        (str(STORAGE_ROOT), "<AXO_STORAGE>"),
        (str(STORAGE_ROOT).replace("\\", "/"), "<AXO_STORAGE>"),
    )
    out = S.sanitize_local_paths(txt)
    for src, dst in replacements:
        out = out.replace(src, dst)
    # Catch any remaining root tokens generically
    pat = _forbidden_regex()
    if pat.search(out):
        out = pat.sub("<LOCAL_PATH>/", out)
    return out


def write_json_clean(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    clean = sanitize_text(raw)
    if _forbidden_regex().search(clean):
        raise ValueError(f"Path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def write_text_clean(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = sanitize_text(text)
    if _forbidden_regex().search(clean):
        raise ValueError(f"Path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def load_ss1_wire_v2_readonly() -> Any:
    """Import WT-03 local_clause_refs_wire.py cleanly with sys.dont_write_bytecode=True."""
    wire_path = WT3_ROOT / "backend" / "app" / "ai" / "local_clause_refs_wire.py"
    if not wire_path.is_file():
        raise FileNotFoundError(f"Missing SS1 wire module: {wire_path}")
    prev_bc = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("cgvis_ss1_wire_v2_ro", str(wire_path))
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = prev_bc


def norm_text(s: str) -> str:
    return " ".join(str(s or "").strip().lower().replace("′", "'").split())
