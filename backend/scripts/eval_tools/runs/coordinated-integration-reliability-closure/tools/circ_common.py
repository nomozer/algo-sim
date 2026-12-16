# -*- coding: utf-8 -*-
"""Shared helpers for the Coordinated Integration & Reliability Closure campaign (CIRC).

Reuses the SBRC helpers verbatim (`sbrc_common`: CICESQ 185/24 workload builder, guide/budget factories,
cluster bootstrap) so no benchmark infrastructure is rebuilt. Adds the CIRC run paths and the frozen
SBRC selected-candidate identity that every CIRC experiment compares against.
"""
from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "coordinated-integration-reliability-closure"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
SBRC_DIR = _FIXTURES_RUNS_DIR / "stage-b-search-budget-runtime-closure"
SBRC_TOOLS = _RUNS_DIR / "stage-b-search-budget-runtime-closure" / "tools"
for _p in (str(SBRC_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import sbrc_common as S  # noqa: E402  (sets ALLOW_LIVE_AI=0, disables dotenv, extends sys.path)

REPO_ROOT = S.REPO_ROOT
BACKEND_DIR = S.BACKEND_DIR
SCRIPTS_DIR = S.SCRIPTS_DIR
CICESQ_DIR = S.CICESQ_DIR
P = S.P
DynamicConstructionPlanner = S.DynamicConstructionPlanner
SearchBudget = S.SearchBudget
SEED = S.SEED
BUDGET_COMMON = S.BUDGET_COMMON
FORBIDDEN_PATH_TOKENS = S.FORBIDDEN_PATH_TOKENS
sha256_file = S.sha256_file
assert_zero_paths = S.assert_zero_paths
write_json = S.write_json
load_cicesq_workloads = S.load_cicesq_workloads
guide_factory = S.guide_factory
make_budget = S.make_budget
run_case = S.run_case
p95 = S.p95
cluster_bootstrap = S.cluster_bootstrap
stage_summary = S.stage_summary

RUN_ID = "coordinated-integration-reliability-closure"
PREV_RUN_ID = "stage-b-search-budget-runtime-closure"
SELECTED_ENGINE = "optimized-s2-deep-prereq-certified-stage-b-progress"
SELECTED_PROFILE = "unified_rel98_consolidated"
REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
PRODUCT_ENGINE = "optimized"
PRODUCT_PROFILE = "v5_shipped"
SS2_BASE_COMMIT = "7c92106e84c98a58e3b75e0b01f0630712ea2620"
MAIN_HEAD = "9d8dfa04ad608b0ad521978d36d22eaeb785be88"
SS1_RECORD_HEAD = "a4bacf65fdb796bd93fd3f159d543453e464d0e0"
SS1_DEV_BASELINE = "cfd1b19bd41dce3f21cef7b534b0f5889118a2c4"
SS1_SEMANTIC_CANDIDATE = "7b5e1d3131ebea9d508459bf8a1d7f8f9fb8c53c"
MERGE_BASE = "2864d1fb58693e8dac55649ab5af25cd405be6ff"


def load_regression_pools() -> dict[str, list[dict[str, Any]]]:
    """The four SBRC planner-level pools: CICESQ dev-185, SGCCI Holdout-150, CICESQ Fresh-64 (planner records) and the
    SBRC Fresh-38 planner records (incl. the excluded SB_F6_SKEW_2 exposure probe; TypedFactNext bridge records are
    out of planner scope). Loaders are the SBRC/CICESQ ones, unchanged."""
    import json

    import run_sbrc_cycle12_ablation as A12
    import build_agci_benchmark_corpus as BG
    from build_sbrc_fresh_continuation_corpus import hydrate_p75

    wl185, _ = load_cicesq_workloads()
    pools: dict[str, list[dict[str, Any]]] = {"development_185": [{**it, "uid": f"dev185::{it['case_id']}"} for it in wl185]}
    pools.update(A12.load_regression())
    corpus = json.loads((SBRC_DIR / "inputs/fresh_continuation_corpus.json").read_text(encoding="utf-8"))
    f38 = []
    for sp in corpus["cases"]:
        if sp.get("spec_kind") == "typed_fact_next_v2":
            continue
        it = dict(zip(("frame", "goal_specs"), hydrate_p75(sp))) if sp.get("spec_kind") == "p75_style" else BG.hydrate_agci_spec(sp)
        f38.append({**it, "case_id": sp["problem_id"], "uid": f"Fresh38::{sp['problem_id']}", "spec_kind": sp.get("spec_kind"), "expected_negative": bool(sp.get("expected_negative"))})
    pools["Fresh38_planner"] = f38
    return pools
