# -*- coding: utf-8 -*-
"""Shared harness helpers for Construction Intelligence & Neuro-Symbolic Learning (CINSL / SS2)."""
from __future__ import annotations

from copy import deepcopy
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-neuro-symbolic-learning"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
REPO_ROOT_WT = Path(__file__).resolve().parents[6]
BACKEND_DIR = REPO_ROOT_WT / "backend"
FRONTEND_DIR = REPO_ROOT_WT / "frontend"

MAIN_REPO_ROOT = Path(os.environ.get("AXO_MAIN_REPO_ROOT") or str(REPO_ROOT_WT.parents[2]))
MAIN_BACKEND_VENV_PYTHON = MAIN_REPO_ROOT / "backend" / ".venv" / "Scripts" / "python.exe"
STORAGE_ROOT = Path(os.environ.get("AXO_STORAGE_ROOT") or str(MAIN_REPO_ROOT.parents[1] / "axo-storage"))
CINSL_WORK_ROOT = Path(os.environ.get("AXO_CINSL_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "cinsl-working"))
LOCAL_SLM_CACHE = Path(os.environ.get("AXO_SLM_CACHE_DIR") or os.path.join(os.environ.get("SystemDrive", os.sep), os.sep, "tmp", "axo-slm"))
TORCH_TRAIN_PYTHON = LOCAL_SLM_CACHE / "training" / ".venv" / "Scripts" / "python.exe"

SRFRA_TOOLS = _RUNS_DIR / "scientific-research-freeze-reproducibility-audit" / "tools"
CPSEQ_TOOLS = _RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "tools"
CSISV_TOOLS = _RUNS_DIR / "construction-strategy-intelligence-scientific-validation" / "tools"
CPPFV_TOOLS = _RUNS_DIR / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = _RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification" / "tools"
CRPF_TOOLS = _RUNS_DIR / "construction-reasoning-pedagogical-fidelity" / "tools"

for _p in (
    str(BACKEND_DIR),
    str(CPPFV_TOOLS),
    str(GCRPQ_TOOLS),
    str(CRPF_TOOLS),
    str(CPSEQ_TOOLS),
    str(CSISV_TOOLS),
    str(SRFRA_TOOLS),
    str(TOOLS_DIR),
):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as CPPFV  # noqa: E402
import cpseq_common as CPSEQ  # noqa: E402
import srfra_common as SRFRA  # noqa: E402
from build_csisv_fresh_corpus import hydrate_csisv_spec  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as BR,
    educational_presentation as EP,
    integration as INTG,
    operators as OP,
    policy as POL,
    prerequisites as PRE,
    presentation_adapter as PA,
    state as ST,
    verifier as VR,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, GoalSpec, SearchBudget  # noqa: E402

RUN_ID = "construction-intelligence-neuro-symbolic-learning"
WT_SFI = MAIN_REPO_ROOT / ".superpowers" / "worktrees" / "simulation-first-integration"
WT_SS1 = MAIN_REPO_ROOT / ".superpowers" / "worktrees" / "model1-development-optimization"
WT_MAIN = MAIN_REPO_ROOT / ".superpowers" / "worktrees" / "product-security-hardening"

PROSPECTIVE_75_PATH = _FIXTURES_RUNS_DIR / "local-native-finalization-learned-policy-adoption" / "PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
FRESH56_CORPUS_PATH = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "inputs" / "fresh_cpseq_structural_corpus.json"
FRESH64_CORPUS_PATH = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification" / "inputs" / "fresh_educational_simulation_corpus.json"
CPPFV_IH_PATH = _FIXTURES_RUNS_DIR / "construction-presentation-policy-final-validation" / "preregistered" / "internal_holdout_set.json"
SPCSC_IQ_PATH = _FIXTURES_RUNS_DIR / "semantic-presentation-contract-and-ss2-closure" / "preregistered" / "spcsc_internal_qualification_set.json"
GACLQ_EVAL_PATH = _FIXTURES_RUNS_DIR / "generalization-assurance-and-continual-learning-qualification" / "preregistered" / "gaclq_locked_evaluation_set.json"
D144_MANIFEST_PATH = _FIXTURES_RUNS_DIR / "local-native-default-adoption" / "LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"
AMOCL_DATASET_PATH = Path(
    os.environ.get("AXO_AMOCL_DATASET")
    or str(Path(MAIN_REPO_ROOT.anchor) / "tmp" / "axo-session2-amocl" / "datasets" / "amocl_train_dev_v5_multiobjective.json")
)


def ensure_dirs() -> dict[str, Path]:
    dirs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "artifacts": RUN_DIR / "artifacts",
        "manifests": RUN_DIR / "manifests",
        "receipts": RUN_DIR / "receipts",
        "visual": RUN_DIR / "visual",
        "work": CINSL_WORK_ROOT,
        "datasets": CINSL_WORK_ROOT / "datasets",
        "checkpoints": CINSL_WORK_ROOT / "checkpoints",
        "eval": CINSL_WORK_ROOT / "eval",
        "logs": CINSL_WORK_ROOT / "logs",
        "closed_loop": CINSL_WORK_ROOT / "closed_loop",
    }
    for d in dirs.values():
        d.mkdir(parents=True, exist_ok=True)
    return dirs


def sanitize_text(text: str) -> str:
    pairs = (
        (str(REPO_ROOT_WT), "<worktree_ss2>"),
        (str(WT_SFI), "<worktree_sfi>"),
        (str(WT_SS1), "<worktree_ss1>"),
        (str(WT_MAIN), "<worktree_main>"),
        (str(STORAGE_ROOT), "<storage_root>"),
        (str(LOCAL_SLM_CACHE), "<local_slm_cache>"),
        (str(MAIN_REPO_ROOT), "<repo_root>"),
    )
    out = str(text)
    for src, dst in pairs:
        out = out.replace(src, dst)
        out = out.replace(src.replace("\\", "/"), dst)
        out = out.replace(src.replace("\\", "\\\\"), dst)
    # Strip any leftover raw drive paths cleanly
    out = re.sub(r"[A-Za-z]:[/\\]+[^\"'\s,\]\}]+", lambda m: "<host_path>/" + Path(m.group(0)).name, out)
    return out


def write_json_clean(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    clean = sanitize_text(raw)
    if re.search(r"[A-Za-z]:[/\\]{1,2}(Users|Documents|tmp)", clean):
        raise ValueError(f"Forbidden host path leaked while writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def write_text_clean(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = sanitize_text(text)
    if re.search(r"[A-Za-z]:[/\\]{1,2}(Users|Documents|tmp)", clean):
        raise ValueError(f"Forbidden host path leaked while writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha256_json_canonical(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def load_prospective_75() -> list[dict[str, Any]]:
    raw = json.loads(PROSPECTIVE_75_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for c in raw["cases"]:
        pend = [
            ST.PendingConstruction(
                req_id=str(p["req_id"]),
                operator_id=str(p["operator_id"]),
                output_label=str(p["output_label"]),
                input_refs=dict(p.get("input_refs") or {}),
                params=dict(p.get("params") or {}),
            )
            for p in (c.get("pending") or ())
        ]
        fr = BR.build_initial_frame(
            case_id=str(c["case_id"]),
            problem_text=str(c["problem_text"]),
            solid_spec=dict(c["solid_spec"]),
            chart_premises=list(c.get("chart_premises") or ()),
            pending_constructions=pend,
            length_unit=str((c.get("goal_specs") or [{}])[0].get("length_unit") or "a"),
        )
        gs = tuple(GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or "a")) for g in c["goal_specs"])
        out.append(
            {
                "case_id": str(c["case_id"]),
                "cohort": "Prospective_75",
                "family": str(c.get("family") or ""),
                "category": str(c.get("category") or ""),
                "structural_fingerprint": str(c.get("structural_fingerprint") or ""),
                "frame": fr,
                "goal_specs": gs,
                "expected_positive": True,
                "min_expected_plans": int(c.get("min_expected_plans") or 1),
                "problem_text": str(c["problem_text"]),
            }
        )
    return out


def load_fresh56() -> list[dict[str, Any]]:
    raw = json.loads(FRESH56_CORPUS_PATH.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for arr in raw["cohorts"].values():
        for sp in arr:
            out.append(hydrate_csisv_spec(sp))
    return out


def load_blind_cohort(path: Path, cohort_name: str) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: list[dict[str, Any]] = []
    for sp in raw["cases"]:
        cid, fr, gs, meta = CPPFV.materialize_case(sp)
        exp_out = sp.get("expected_outcome")
        is_pos = (exp_out == "GOAL_VERIFIED") if exp_out is not None else bool(sp.get("expected_positive", True))
        out.append(
            {
                "case_id": cid,
                "cohort": cohort_name,
                "family": str(sp.get("family") or sp.get("category") or ""),
                "frame": fr,
                "goal_specs": gs,
                "expected_positive": is_pos,
                "expected_outcome": exp_out,
                "expected_bridge_refusal": bool(sp.get("expected_bridge_refusal", False)),
                "bridge_meta": meta,
                "problem_text": str(sp.get("problem_text") or ""),
                "raw_spec": sp,
            }
        )
    return out
