# -*- coding: utf-8 -*-
"""Shared harness helpers for Construction Strategy Intelligence & Scientific Validation (CSISV).

Reuses `circ_common` and `sbrc_common` directly so no historical benchmark loader or runtime
boilerplate is duplicated. Adds statistical helpers (Wilcoxon signed-rank, Cliff's delta,
Holm-Bonferroni) and uncached L0-L4 verification helpers using Python stdlib only.
"""
from __future__ import annotations

import itertools
import math
from pathlib import Path
import sys
from typing import Any, Sequence

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-strategy-intelligence-scientific-validation"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
CIRC_DIR = _FIXTURES_RUNS_DIR / "coordinated-integration-reliability-closure"
CIRC_TOOLS = _RUNS_DIR / "coordinated-integration-reliability-closure" / "tools"
if str(CIRC_TOOLS) not in sys.path:
    sys.path.insert(0, str(CIRC_TOOLS))
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import circ_common as C  # noqa: E402
import sbrc_common as S  # noqa: E402

REPO_ROOT = C.REPO_ROOT
BACKEND_DIR = C.BACKEND_DIR
SCRIPTS_DIR = C.SCRIPTS_DIR
CICESQ_DIR = C.CICESQ_DIR
SBRC_DIR = C.SBRC_DIR
P = C.P
DynamicConstructionPlanner = C.DynamicConstructionPlanner
SearchBudget = C.SearchBudget
SEED = 20261206
BUDGET_COMMON = C.BUDGET_COMMON
FORBIDDEN_PATH_TOKENS = C.FORBIDDEN_PATH_TOKENS
sha256_file = C.sha256_file
assert_zero_paths = C.assert_zero_paths
write_json = C.write_json
load_cicesq_workloads = C.load_cicesq_workloads
load_regression_pools = C.load_regression_pools
guide_factory = C.guide_factory
make_budget = C.make_budget
run_case = C.run_case
p95 = C.p95
cluster_bootstrap = C.cluster_bootstrap
stage_summary = C.stage_summary

RUN_ID = "construction-strategy-intelligence-scientific-validation"
INTEGRATION_HANDOFF_COMMIT = "864cbe26d239cb1a28383db89bc6359f90284b04"
CIRC_DEV_COMMIT = "fc9a4bf66211437ebc23011ffb1b673ae6703a6b"
CIRC_LOCKED_SOURCE_COMMIT = "3e84e1cdf55e6c88dcf262e9334fbe98d5ce46a6"
SBRC_BASELINE_COMMIT = "7c92106e84c98a58e3b75e0b01f0630712ea2620"

RECONCILED_ENGINE = "optimized-s2-deep-prereq-certified-stage-b-progress"
STRATEGY_ENGINE = "optimized-s2-strategy-aware-stage-b-progress"
STRATEGY_NOVELTY_ENGINE = "optimized-s2-strategy-aware-novelty-stage-b-progress"
UCS_ENGINE = "optimized-s2-ucs"
REL98_PROFILE = "unified_rel98_consolidated"
REL98_SHA256 = C.REL98_SHA256
WORK_UNITS_DEFAULT = {"timeout_mode": "work_units", "max_call_work_units": 4096}


def exact_wilcoxon_signed_rank(xs: Sequence[float], ys: Sequence[float]) -> dict[str, Any]:
    """Paired two-sided Wilcoxon signed-rank test on `d_i = xs[i] - ys[i]` (negative => `xs < ys`).

    Uses exact sign-flip enumeration when the number of non-zero paired differences `n <= 18`
    and a tie-corrected normal approximation otherwise. Zero external dependencies.
    """
    if len(xs) != len(ys):
        raise ValueError("Paired Wilcoxon requires equal-length sequences")
    wins = sum(1 for x, y in zip(xs, ys) if x < y)
    ties = sum(1 for x, y in zip(xs, ys) if x == y)
    losses = sum(1 for x, y in zip(xs, ys) if x > y)
    diffs = [(x - y) for x, y in zip(xs, ys) if x != y]
    n = len(diffs)
    if n == 0:
        return {
            "n_total": len(xs),
            "n_nonzero": 0,
            "wins_x_lt_y": wins,
            "ties": ties,
            "losses_x_gt_y": losses,
            "w_plus": 0.0,
            "w_minus": 0.0,
            "p_value": 1.0,
            "method": "degenerate_all_zero",
        }
    indexed = sorted((abs(d), 1 if d > 0 else -1) for d in diffs)
    ranks = [0.0] * n
    tie_sizes: list[int] = []
    i = 0
    while i < n:
        j = i + 1
        while j < n and indexed[j][0] == indexed[i][0]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        for k in range(i, j):
            ranks[k] = avg_rank
        tie_sizes.append(j - i)
        i = j
    w_plus = sum(r for (_, sgn), r in zip(indexed, ranks) if sgn > 0)
    w_minus = sum(r for (_, sgn), r in zip(indexed, ranks) if sgn < 0)
    w_stat = min(w_plus, w_minus)
    total_rank = n * (n + 1) / 2.0

    if n <= 18:
        # Exact enumeration over 2^n sign assignments (only <= 262,144 subsets; sub-50ms)
        r_vals = tuple(ranks)
        # Round ranks*2 to exact ints so comparison has no float noise
        r2 = tuple(int(round(2.0 * rv)) for rv in r_vals)
        obs2 = min(
            int(round(2.0 * w_plus)),
            int(round(2.0 * w_minus)),
        )
        extreme = 0
        # Prune recursively via DP frequency map on subset sums for instant speed even at n=18
        freq: dict[int, int] = {0: 1}
        for rv in r2:
            nxt: dict[int, int] = {}
            for s, c in freq.items():
                nxt[s] = nxt.get(s, 0) + c
                nxt[s + rv] = nxt.get(s + rv, 0) + c
            freq = nxt
        tot2 = sum(r2)
        denom = 1 << n
        for s2, cnt in freq.items():
            if min(s2, tot2 - s2) <= obs2:
                extreme += cnt
        pval = min(1.0, extreme / float(denom))
        method = "exact_dp"
    else:
        mean_w = total_rank / 2.0
        tie_corr = sum(t * (t * t - 1) for t in tie_sizes)
        var_w = (n * (n + 1) * (2 * n + 1) - 0.5 * tie_corr) / 24.0
        if var_w <= 0.0:
            pval = 1.0
        else:
            # Continuity correction toward mean
            z = (abs(w_stat - mean_w) - 0.5) / math.sqrt(var_w)
            z = max(0.0, z)
            pval = math.erfc(z / math.sqrt(2.0))
        method = "normal_approx_tie_corrected"
    return {
        "n_total": len(xs),
        "n_nonzero": n,
        "wins_x_lt_y": wins,
        "ties": ties,
        "losses_x_gt_y": losses,
        "w_plus": round(w_plus, 4),
        "w_minus": round(w_minus, 4),
        "p_value": float(f"{pval:.6g}"),
        "method": method,
    }


def cliffs_delta(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Standard non-parametric Cliff's delta in [-1, 1]: `P(x > y) - P(x < y)` (negative => `xs` lower cost than `ys`)."""
    if not xs or not ys:
        return 0.0
    gt = 0
    lt = 0
    for x in xs:
        for y in ys:
            if x > y:
                gt += 1
            elif x < y:
                lt += 1
    return round((gt - lt) / float(len(xs) * len(ys)), 4)


def holm_bonferroni(pvals: Sequence[float]) -> list[float]:
    """Return Holm-Bonferroni family-wise error adjusted p-values in original index order."""
    m = len(pvals)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda idx: float(pvals[idx]))
    adj = [0.0] * m
    running_max = 0.0
    for rank, idx in enumerate(order):
        cand = min(1.0, float(pvals[idx]) * float(m - rank))
        running_max = max(running_max, cand)
        adj[idx] = float(f"{running_max:.6g}")
    return adj


def make_run_dirs() -> dict[str, Path]:
    """Create standard CSISV subdirectories cleanly."""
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
