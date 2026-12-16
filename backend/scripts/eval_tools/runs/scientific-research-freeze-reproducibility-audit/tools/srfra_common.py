# -*- coding: utf-8 -*-
"""Shared harness helpers for Scientific Research Freeze & Reproducibility Audit (SRFRA)."""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "scientific-research-freeze-reproducibility-audit"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
CPSEQ_DIR = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification"
CPSEQ_TOOLS = _RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification" / "tools"
if str(CPSEQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(CPSEQ_TOOLS))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as CP  # noqa: E402

REPO_ROOT = CP.REPO_ROOT
BACKEND_DIR = CP.BACKEND_DIR
SCRIPTS_DIR = CP.SCRIPTS_DIR
CSISV_DIR = CP.CSISV_DIR
CICESQ_DIR = CP.CICESQ_DIR
P = CP.P
DynamicConstructionPlanner = CP.DynamicConstructionPlanner
SearchBudget = CP.SearchBudget

RUN_ID = "scientific-research-freeze-reproducibility-audit"
SEED = 20261207
BUDGET_COMMON = dict(CP.BUDGET_COMMON)
WORK_UNITS_DEFAULT = dict(CP.WORK_UNITS_DEFAULT)
CPSEQ_ENGINE = CP.CPSEQ_ENGINE
STRATEGY_ENGINE = CP.STRATEGY_ENGINE
RECONCILED_ENGINE = CP.RECONCILED_ENGINE
UCS_ENGINE = CP.UCS_ENGINE
REL98_PROFILE = CP.REL98_PROFILE
REL98_SHA256 = CP.REL98_SHA256
FORBIDDEN_PATH_TOKENS = CP.FORBIDDEN_PATH_TOKENS

SBRC_BASELINE_COMMIT = CP.SBRC_BASELINE_COMMIT
CIRC_BASELINE_COMMIT = CP.CIRC_BASELINE_COMMIT
ORIG_INTEGRATION_COMMIT = CP.STABLE_INTEGRATION_COMMIT
CSISV_BASELINE_COMMIT = CP.CSISV_FINAL_COMMIT
CPSEQ_EVAL_COMMIT = "28b0d933a92c3d0a899826cdff7d6ab0ae5faf54"
CPSEQ_FINAL_COMMIT = "4be8c6ce27c31cb1b8d8611b63bbc19702e2c00f"
REL98_TRAIN_COMMIT = "7df41876384e1d40b5c1103fa81f0e5375b46699"

# Complete 4x4 Williams balanced Latin square (each arm precedes & follows every other equally)
WILLIAMS_4X4 = (
    (0, 1, 3, 2),
    (1, 2, 0, 3),
    (2, 3, 1, 0),
    (3, 0, 2, 1),
)

sha256_file = CP.sha256_file
write_json_clean = CP.write_json_clean
write_text_clean = CP.write_text_clean
assert_zero_paths_str = CP.assert_zero_paths_str
load_cicesq_workloads = CP.load_cicesq_workloads
load_regression_pools = CP.load_regression_pools
guide_factory = CP.guide_factory
run_case = CP.run_case
verify_plans_uncached_l0_l4_and_student = CP.verify_plans_uncached_l0_l4_and_student
p95 = CP.p95
cluster_bootstrap = CP.cluster_bootstrap
exact_wilcoxon_signed_rank = CP.exact_wilcoxon_signed_rank
exact_cluster_permutation_test = CP.exact_cluster_permutation_test
paired_rank_biserial = CP.paired_rank_biserial
paired_win_tie_loss = CP.paired_win_tie_loss
cliffs_delta_unpaired = CP.cliffs_delta_unpaired
holm_bonferroni = CP.holm_bonferroni
sample_windows_cpu_load_pct = CP.sample_windows_cpu_load_pct


def make_run_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "inputs": RUN_DIR / "inputs",
        "manifests": RUN_DIR / "manifests",
        "preregistered": RUN_DIR / "preregistered",
        "raw": RUN_DIR / "raw",
        "artifacts": RUN_DIR / "artifacts",
        "traces": RUN_DIR / "traces",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def sanitize_local_paths(txt: str) -> str:
    root_win = str(REPO_ROOT)
    root_pos = root_win.replace("\\", "/")
    txt = txt.replace(root_win, "<REPO_ROOT>").replace(root_pos, "<REPO_ROOT>")
    if REPO_ROOT.parent.name == "worktrees":
        proj_root = str(REPO_ROOT.parents[2])
        txt = txt.replace(proj_root, "<PROJ_ROOT>").replace(proj_root.replace("\\", "/"), "<PROJ_ROOT>")
    for tok in FORBIDDEN_PATH_TOKENS:
        txt = txt.replace(tok, "<LOCAL_PATH>/")
    return txt


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def process_memory_stats() -> dict[str, Any]:
    """Fixed 64-bit Windows process RSS / WorkingSet / Pagefile via K32GetProcessMemoryInfo."""
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS), wintypes.DWORD]
        k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        ok = bool(k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb))
        if ok:
            return {
                "api": "kernel32.K32GetProcessMemoryInfo",
                "ok": True,
                "working_set_kib": round(pmc.WorkingSetSize / 1024.0, 2),
                "peak_working_set_kib": round(pmc.PeakWorkingSetSize / 1024.0, 2),
                "pagefile_kib": round(pmc.PagefileUsage / 1024.0, 2),
                "working_set_mib": round(pmc.WorkingSetSize / (1024.0 * 1024.0), 3),
                "peak_working_set_mib": round(pmc.PeakWorkingSetSize / (1024.0 * 1024.0), 3),
                "pagefile_mib": round(pmc.PagefileUsage / (1024.0 * 1024.0), 3),
            }
    except Exception as exc:
        return {"api": "kernel32.K32GetProcessMemoryInfo", "ok": False, "error": type(exc).__name__}
    return {"api": "kernel32.K32GetProcessMemoryInfo", "ok": False}


def run_git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
