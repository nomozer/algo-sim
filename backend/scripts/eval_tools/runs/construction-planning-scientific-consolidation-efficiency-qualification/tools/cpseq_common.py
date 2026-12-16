# -*- coding: utf-8 -*-
"""Shared harness helpers for Construction Planning Scientific Consolidation & Efficiency Qualification (CPSEQ).

Reuses `csisv_common`, `circ_common`, and `sbrc_common` directly without duplicating historical loaders.
Adds matched paired vs unpaired effect sizes, cluster permutation tests, Windows process peak RSS
measurement via ctypes (`GetProcessMemoryInfo`), continuous Windows CPU sampling, and path-leak guards.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
import math
from pathlib import Path
import random
import subprocess
import sys
from typing import Any, Sequence

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-planning-scientific-consolidation-efficiency-qualification"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
CSISV_DIR = _FIXTURES_RUNS_DIR / "construction-strategy-intelligence-scientific-validation"
CSISV_TOOLS = _RUNS_DIR / "construction-strategy-intelligence-scientific-validation" / "tools"
if str(CSISV_TOOLS) not in sys.path:
    sys.path.insert(0, str(CSISV_TOOLS))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import csisv_common as CS  # noqa: E402

REPO_ROOT = CS.REPO_ROOT
BACKEND_DIR = CS.BACKEND_DIR
SCRIPTS_DIR = CS.SCRIPTS_DIR
CICESQ_DIR = CS.CICESQ_DIR
SBRC_DIR = CS.SBRC_DIR
CIRC_DIR = CS.CIRC_DIR
P = CS.P
DynamicConstructionPlanner = CS.DynamicConstructionPlanner
SearchBudget = CS.SearchBudget
SEED = 20261207
BUDGET_COMMON = CS.BUDGET_COMMON
FORBIDDEN_PATH_TOKENS = (
    "C:\\" + "Users\\",
    "C:/" + "Users/",
    "D:\\" + "Documents\\",
    "D:/" + "Documents/",
    "D:\\" + "tmp\\",
    "D:/" + "tmp/",
)
sha256_file = CS.sha256_file
write_json = CS.write_json
load_cicesq_workloads = CS.load_cicesq_workloads
load_regression_pools = CS.load_regression_pools
guide_factory = CS.guide_factory
make_budget = CS.make_budget
run_case = CS.run_case
p95 = CS.p95
cluster_bootstrap = CS.cluster_bootstrap
stage_summary = CS.stage_summary
exact_wilcoxon_signed_rank = CS.exact_wilcoxon_signed_rank
cliffs_delta_unpaired = CS.cliffs_delta
holm_bonferroni = CS.holm_bonferroni

RUN_ID = "construction-planning-scientific-consolidation-efficiency-qualification"
STABLE_INTEGRATION_COMMIT = "864cbe26d239cb1a28383db89bc6359f90284b04"
CIRC_BASELINE_COMMIT = "fc9a4bf66211437ebc23011ffb1b673ae6703a6b"
SBRC_BASELINE_COMMIT = "7c92106e84c98a58e3b75e0b01f0630712ea2620"
CSISV_EVAL_COMMIT = "df1626d4a2c6ce60f3c061626b629d6000d057c8"
CSISV_FINAL_COMMIT = "3c1a28633aa6f3895b7c707a665289d012996e15"

RECONCILED_ENGINE = CS.RECONCILED_ENGINE
STRATEGY_ENGINE = CS.STRATEGY_ENGINE
STRATEGY_NOW128_ENGINE = "optimized-s2-strategy-aware"
UCS_ENGINE = CS.UCS_ENGINE
CPSEQ_OPTRES_ENGINE = "optimized-s2-cpseq-opt-res-stage-b-progress"
CPSEQ_INC_ENGINE = "optimized-s2-cpseq-inc-prereq-stage-b-progress"
CPSEQ_ENGINE = "optimized-s2-cpseq-stage-b-progress"
CPSEQ_NOW128_ENGINE = "optimized-s2-cpseq"
REL98_PROFILE = CS.REL98_PROFILE
REL98_SHA256 = CS.REL98_SHA256
WORK_UNITS_DEFAULT = dict(CS.WORK_UNITS_DEFAULT)


def assert_zero_paths_str(text: str, label: str = "output") -> None:
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in text:
            raise AssertionError(f"Forbidden local path token {tok!r} found in {label}")


def write_text_clean(path: Path, text: str) -> None:
    assert_zero_paths_str(text, label=path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json_clean(path: Path, payload: Any) -> None:
    write_json(path, payload)
    assert_zero_paths_str(path.read_text(encoding="utf-8"), label=path.name)


def paired_rank_biserial(xs: Sequence[float], ys: Sequence[float]) -> float | None:
    """Matched-pairs rank-biserial correlation `r_rb = (W_plus - W_minus) / (W_plus + W_minus)`.

    Negative values indicate `xs < ys` (lower search cost for candidate `xs`). Returns `None` if all diffs are 0.
    """
    w = exact_wilcoxon_signed_rank(xs, ys)
    tot_w = float(w["w_plus"]) + float(w["w_minus"])
    if tot_w <= 0.0:
        return None
    return round((float(w["w_plus"]) - float(w["w_minus"])) / tot_w, 4)


def paired_win_tie_loss(xs: Sequence[float], ys: Sequence[float]) -> dict[str, int]:
    return {
        "wins_x_lt_y": sum(1 for x, y in zip(xs, ys) if x < y),
        "ties": sum(1 for x, y in zip(xs, ys) if x == y),
        "losses_x_gt_y": sum(1 for x, y in zip(xs, ys) if x > y),
    }


def exact_cluster_permutation_test(
    cand_by_cluster: dict[str, list[float]],
    base_by_cluster: dict[str, list[float]],
    *,
    n_mc: int = 10000,
    seed: int = SEED,
) -> dict[str, Any]:
    """Two-sided cluster-level paired sign-flip permutation test on mean paired cluster difference."""
    common_clusters = sorted(set(cand_by_cluster.keys()) & set(base_by_cluster.keys()))
    diffs: list[float] = []
    for ck in common_clusters:
        ca, cb = cand_by_cluster[ck], base_by_cluster[ck]
        if ca and cb:
            # Cluster-averaged paired difference (collapses symmetric/relabeling/scale twins into 1 cluster unit)
            diffs.append((sum(ca) / len(ca)) - (sum(cb) / len(cb)))
    nz = [d for d in diffs if abs(d) > 1e-12]
    k_total = len(diffs)
    k_nz = len(nz)
    obs = sum(diffs) / k_total if k_total else 0.0
    if k_nz == 0:
        return {"clusters_total": k_total, "clusters_nonzero": 0, "mean_cluster_diff": 0.0, "p_value": 1.0, "method": "degenerate_all_zero"}
    obs_abs = abs(sum(nz))
    if k_nz <= 18:
        total = 1 << k_nz
        extreme = 0
        # Compute subset sign-flip distribution via exact recursion
        sums = [0.0]
        for d in nz:
            sums = [s + d for s in sums] + [s - d for s in sums]
        extreme = sum(1 for s in sums if abs(s) >= obs_abs - 1e-12)
        return {
            "clusters_total": k_total,
            "clusters_nonzero": k_nz,
            "mean_cluster_diff": round(obs, 4),
            "p_value": float(f"{min(1.0, extreme / float(total)):.6g}"),
            "method": "exact_cluster_sign_flip",
        }
    rng = random.Random(seed)
    extreme = 0
    for _ in range(n_mc):
        s = sum(d if rng.random() < 0.5 else -d for d in nz)
        if abs(s) >= obs_abs - 1e-12:
            extreme += 1
    return {
        "clusters_total": k_total,
        "clusters_nonzero": k_nz,
        "mean_cluster_diff": round(obs, 4),
        "p_value": float(f"{min(1.0, (extreme + 1) / float(n_mc + 1)):.6g}"),
        "method": f"mc_cluster_sign_flip_{n_mc}",
    }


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


def process_memory_kib() -> dict[str, float | None]:
    """Return current process working set & peak RSS in KiB via Windows PSAPI (stdlib ctypes)."""
    try:
        pmc = _PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
        hproc = ctypes.windll.kernel32.GetCurrentProcess()
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(hproc, ctypes.byref(pmc), pmc.cb)
        if ok:
            return {
                "working_set_kib": round(pmc.WorkingSetSize / 1024.0, 2),
                "peak_working_set_kib": round(pmc.PeakWorkingSetSize / 1024.0, 2),
                "pagefile_kib": round(pmc.PagefileUsage / 1024.0, 2),
            }
    except Exception:
        pass
    return {"working_set_kib": None, "peak_working_set_kib": None, "pagefile_kib": None}


def sample_windows_cpu_load_pct() -> float | None:
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average"],
            capture_output=True, text=True, timeout=8,
        )
        if out.returncode == 0 and out.stdout.strip():
            return round(float(out.stdout.strip().splitlines()[-1]), 2)
    except Exception:
        return None
    return None


def verify_plans_uncached_l0_l4_and_student(
    frame: Any,
    plans: tuple[Any, ...],
    *,
    problem_text: str = "",
) -> dict[str, Any]:
    """Uncached L0-L4 verification (replay_cache=None) and strict student-projection zero-leak audit."""
    from app.simulation.construction import presentation_adapter as PA, verifier as VR

    if not plans:
        return {
            "plans_checked": 0,
            "all_l0_l4_passed": False,
            "student_leak_clean": False,
            "student_proj_valid": False,
            "multiplan_parity_verified": False,
        }

    PA._BUNDLE_SCENE_CACHE.clear()
    bundle = PA.compile_multiplan_scene3d_bundle(frame, plans)
    safe = PA.project_student_facing_construction_bundle(bundle)
    mv = bundle.get("multiplan_validation") or {}
    parity_ok = bool(mv.get("valid") and mv.get("answer_parity_verified"))

    l0_l4_ok_n = 0
    leak_ok_n = 0
    proj_ok_n = 0
    for idx_p, plan in enumerate(plans):
        pg = plan.proof_graph
        pres = plan.presentation_graph
        sc = PA.compile_proof_graph_to_scene3d(frame, pg, pres)
        rep = VR.verify_full_proof_and_scene(
            pg, frame.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None
        )
        if rep.passed:
            l0_l4_ok_n += 1

        gnodes = [n for n in pg.nodes if n.node_type == "GOAL"]
        ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
        if not ans_toks:
            ans_toks = tuple(str(v) for v in (getattr(plan, "answers", None) or {}).values()) or (str(plan.answer),)
        leak = PA.validate_student_facing_no_answer_leakage(
            pg,
            pres,
            sc,
            target_answers=ans_toks,
            method_label=bundle["plans"][idx_p].get("method_label"),
            given_texts=(problem_text,),
        )
        if leak.get("valid") and int(leak.get("issue_count", 0)) == 0:
            leak_ok_n += 1

        proj_pl = safe["plans"][idx_p]
        sub_proj = {
            "student_projection_version": safe.get("student_projection_version"),
            "audience": safe.get("audience"),
            "multiplan_validation": safe.get("multiplan_validation"),
            "plans": [proj_pl],
        }
        vproj = PA.validate_projected_student_bundle(sub_proj, target_answers=ans_toks, given_texts=(problem_text,))
        if (
            "answer" not in proj_pl
            and "answers" not in proj_pl
            and "unique_answer" not in (safe.get("multiplan_validation") or {})
            and bool(vproj.get("valid"))
        ):
            proj_ok_n += 1

    n = len(plans)
    return {
        "plans_checked": n,
        "plans_l0_l4_passed": l0_l4_ok_n,
        "all_l0_l4_passed": l0_l4_ok_n == n,
        "leak_clean_plans": leak_ok_n,
        "student_leak_clean": leak_ok_n == n,
        "proj_valid_plans": proj_ok_n,
        "student_proj_valid": proj_ok_n == n,
        "multiplan_parity_verified": parity_ok,
    }
