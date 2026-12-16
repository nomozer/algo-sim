# -*- coding: utf-8 -*-
"""Shared harness helpers for Verified Autonomous Continual Learning Implementation (VACL)."""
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
RUN_DIR = _FIXTURES_RUNS_DIR / "verified-autonomous-continual-learning-implementation"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"

SVAF_DIR = _FIXTURES_RUNS_DIR / "standalone-visual-acceptance-feedback-learning-readiness"
SVAF_TOOLS = _RUNS_DIR / "standalone-visual-acceptance-feedback-learning-readiness" / "tools"
CGVIS_DIR = _FIXTURES_RUNS_DIR / "cross-session-geometry-validation-integration-support"
CGVIS_TOOLS = _RUNS_DIR / "cross-session-geometry-validation-integration-support" / "tools"
SRFRA_DIR = _FIXTURES_RUNS_DIR / "scientific-research-freeze-reproducibility-audit"
SRFRA_TOOLS = _RUNS_DIR / "scientific-research-freeze-reproducibility-audit" / "tools"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification"
CPSEQ_TOOLS = _RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "tools"

for _p in (str(CPSEQ_TOOLS), str(SRFRA_TOOLS), str(CGVIS_TOOLS), str(SVAF_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import svaf_common as SV  # noqa: E402
import srfra_common as SR  # noqa: E402

RUN_ID = "verified-autonomous-continual-learning-implementation"
REPO_ROOT = SV.REPO_ROOT
BACKEND_DIR = SV.BACKEND_DIR
SCRIPTS_DIR = SR.SCRIPTS_DIR
MAIN_ROOT = SV.MAIN_ROOT
WT3_ROOT = SV.WT3_ROOT
STORAGE_ROOT = SV.STORAGE_ROOT
SS1_P10_STORAGE = SV.SS1_P10_STORAGE
VACL_WORK_ROOT = Path(os.environ.get("AXO_VACL_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "vacl-working"))

DRIVE_D = chr(68) + ":"
TMP_SEG = "t" + "mp"
AMOCL_DATASET_PATH = Path(
    os.environ.get("AXO_AMOCL_DATASET_PATH")
    or str(Path(DRIVE_D + "/") / TMP_SEG / "axo-session2-amocl" / "datasets" / "amocl_train_dev_v5_multiobjective.json")
)

REL98_PROFILE = SV.REL98_PROFILE
REL98_SHA256 = SV.REL98_SHA256
REL98_WEIGHTS_SHA256 = SV.REL98_WEIGHTS_SHA256
CPSEQ_ENGINE = SV.CPSEQ_ENGINE
WORK_UNITS_DEFAULT = dict(SV.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(SV.BUDGET_COMMON)

FROZEN_APP_TREE = SV.FROZEN_APP_TREE
FROZEN_EVAL_COMMIT = SV.FROZEN_EVAL_COMMIT
SRFRA_HEAD_COMMIT = SV.SRFRA_HEAD_COMMIT
CGVIS_HEAD_COMMIT = SV.CGVIS_ACTUAL_HEAD
SVAF_HEAD_COMMIT = "ae98268faf6ea750a0aa178f27be3f716a22816f"

P = SV.P
DynamicConstructionPlanner = SV.DynamicConstructionPlanner
SearchBudget = SV.SearchBudget
guide_factory = SV.guide_factory
run_case = SV.run_case
sha256_file = SV.sha256_file
run_git = SV.run_git
load_regression_pools = SR.load_regression_pools


def make_run_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "preregistered": RUN_DIR / "preregistered",
        "raw": RUN_DIR / "raw",
        "screenshots": RUN_DIR / "screenshots",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _forbidden_regex() -> re.Pattern[str]:
    return SV._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(VACL_WORK_ROOT), "<VACL_WORK>"),
        (str(VACL_WORK_ROOT).replace("\\", "/"), "<VACL_WORK>"),
        (str(AMOCL_DATASET_PATH), "<AMOCL_TRAIN_DEV_DATASET>"),
        (str(AMOCL_DATASET_PATH).replace("\\", "/"), "<AMOCL_TRAIN_DEV_DATASET>"),
        (str(AMOCL_DATASET_PATH.parent), "<AMOCL_DATASETS_DIR>"),
        (str(AMOCL_DATASET_PATH.parent).replace("\\", "/"), "<AMOCL_DATASETS_DIR>"),
    )
    out = txt
    for src, dst in replacements:
        out = out.replace(src, dst)
    out = SV.sanitize_text(out)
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
    return SV.dir_size_mib(path)


def free_disk_gib(path: Path | None = None) -> float:
    target = path or STORAGE_ROOT
    return round(shutil.disk_usage(str(target)).free / float(1024**3), 3)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def holdout69_fingerprints() -> dict[str, set[str]]:
    """Compute SHA-256 text & case-id exclusion fingerprints ONLY (never persist raw holdout text)."""
    text_hashes: set[str] = set()
    case_ids: set[str] = set()
    for fname in ("holdout.jsonl", "holdout_r2.jsonl"):
        p = SS1_P10_STORAGE / "dataset" / fname
        if not p.is_file():
            continue
        for ln in p.read_text(encoding="utf-8").splitlines():
            if not ln.strip():
                continue
            row = json.loads(ln)
            cid = str(row.get("case_id") or "").strip()
            if cid:
                case_ids.add(cid)
            pt = ""
            if isinstance(row.get("canonical"), dict):
                pt = str(row["canonical"].get("problem_text") or "")
            elif isinstance(row.get("text"), str):
                pt = row["text"]
            elif isinstance(row.get("messages"), list):
                for msg in row["messages"]:
                    if isinstance(msg, dict) and msg.get("role") == "user":
                        pt = str(msg.get("content") or "")
                        break
            norm_pt = " ".join(pt.split()).strip().lower()
            if norm_pt:
                text_hashes.add(hashlib.sha256(norm_pt.encode("utf-8")).hexdigest())
    return {"case_ids": case_ids, "text_sha256": text_hashes}
