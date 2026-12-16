# -*- coding: utf-8 -*-
"""Shared helpers for the Stage-B Search Budget & Runtime Closure campaign (SBRC).

Reuses the CICESQ 185/24 workload builder verbatim (no rebuilt benchmark infrastructure) and defines
the arm/guide factories strictly from `policy.MODEL2_POLICY_PROFILES` + `policy.SEARCH_ENGINES`.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any, Callable

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "stage-b-search-budget-runtime-closure"
_IN_CONTAINER = Path("/work/backend/app").is_dir()
REPO_ROOT = Path("/work") if _IN_CONTAINER else Path(__file__).resolve().parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
CICESQ_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification"

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(BACKEND_DIR / "tests/geometry"), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

FORBIDDEN_PATH_TOKENS = tuple(f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp"))
SEED = 20261205
BUDGET_COMMON = {"max_depth": 8, "max_expanded_states": 250, "max_candidate_operators": 600, "max_wall_clock_ms": 2500.0}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False) if not isinstance(obj, str) else obj
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def write_json(path: Path, doc: Any) -> None:
    assert_zero_paths(doc, path.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def load_cicesq_workloads() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Import the CICESQ Docker harness builder unchanged (185 powered + 24 E2E workload)."""
    src = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/run_cicesq_cycle3_runtime_docker.py")
    spec = importlib.util.spec_from_file_location("cicesq_docker_harness", src)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod._build_self_contained_185_and_24_workloads()


def guide_factory(profile_name: str) -> Callable[[Any, Any, int], Any]:
    prof = dict(P.MODEL2_POLICY_PROFILES[profile_name])
    pol = P._load_pinned_policy(str(BACKEND_DIR / prof["default_path"]), prof["default_sha256"])

    def _fac(_f: Any = None, _g: Any = None, _m: int = 3, **overrides: Any) -> Any:
        kw = dict(
            policy=pol,
            beta=float(prof["beta"]),
            first_plan_only=bool(prof["first_plan_only"]),
            goal_scoped_first_plan_only=bool(prof["goal_scoped_first_plan_only"]),
            rekey_frontier_on_stop=bool(prof["rekey_frontier_on_stop"]),
            post_first_plan_max_calls=prof["post_first_plan_max_calls"],
            stall_expansions=prof["stall_expansions"],
            warmup_m0_expansions=int(prof["warmup_m0_expansions"]),
            share_operator_results=bool(prof["share_operator_results"]),
            fast_linear_scoring=bool(prof["fast_linear_scoring"]),
            skip_single_candidate=bool(prof["skip_single_candidate"]),
            local_offset_only=bool(prof["local_offset_only"]),
            calibrated_adaptive_gate=bool(prof["calibrated_adaptive_gate"]),
            min_candidates=int(prof["min_candidates"]),
            m0_ambiguity_margin=prof["m0_ambiguity_margin"],
            enforce_trained_domain_guard=bool(prof["enforce_trained_domain_guard"]),
            mixed_domain_mode=str(prof["mixed_domain_mode"]),
        )
        kw.update(overrides)
        return P.PolicyGuide(**kw)

    return _fac


def make_budget(engine: str, max_plans: int, **extra: Any) -> SearchBudget:
    return SearchBudget(**{"max_plans": max_plans, **BUDGET_COMMON, **P.SEARCH_ENGINES[engine], **extra})


def run_case(planner: Any, item: dict[str, Any], *, engine: str, guide_fac: Any, max_plans: int, budget_extra: dict[str, Any] | None = None, guide_overrides: dict[str, Any] | None = None, profiling: bool = False) -> tuple[Any, float]:
    extra = dict(budget_extra or {})
    if profiling:
        extra["enable_phase_profiling"] = True
    bd = make_budget(engine, max_plans, **extra)
    g = guide_fac(item["frame"], item["goal_specs"], max_plans, **(guide_overrides or {})) if guide_fac is not None else None
    t0 = time.perf_counter()
    res = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=item["frame"], goal_specs=item["goal_specs"], budget=bd)
    return res, (time.perf_counter() - t0) * 1000.0


def p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    return float(s[min(len(s) - 1, max(0, int(math.ceil(0.95 * len(s))) - 1))])


def cluster_bootstrap(cand: dict[str, list[float]], base: dict[str, list[float]], *, ids: list[str] | None = None, n_boot: int = 4000, seed: int = SEED) -> dict[str, Any]:
    """Identical estimands to CICESQ `_compute_separated_ci`: ratio of p95, ratio of means, mean of per-case ratios."""
    cids = sorted(ids if ids is not None else (set(cand) & set(base)))
    cids = [c for c in cids if cand.get(c) and base.get(c)]
    n = len(cids)
    if n == 0:
        return {"clusters": 0}
    cc = [cand[c] for c in cids]
    bb = [base[c] for c in cids]
    cf = [x for cl in cc for x in cl]
    bf = [x for cl in bb for x in cl]
    pr = [statistics.mean(cc[i]) / max(1e-6, statistics.mean(bb[i])) for i in range(n)]
    rng = random.Random(seed)
    b95, bm, bp = [], [], []
    for _ in range(n_boot):
        ix = [rng.randrange(n) for _ in range(n)]
        xc = [x for i in ix for x in cc[i]]
        xb = [x for i in ix for x in bb[i]]
        b95.append(p95(xc) / max(1e-6, p95(xb)))
        bm.append((sum(xc) / len(xc)) / max(1e-6, sum(xb) / len(xb)))
        bp.append(sum(pr[i] for i in ix) / n)
    for arr in (b95, bm, bp):
        arr.sort()
    lo, hi = max(0, int(0.025 * n_boot)), min(n_boot - 1, int(0.975 * n_boot))
    return {
        "clusters": n,
        "samples_per_arm": len(cf),
        "cand_p95_ms": round(p95(cf), 4),
        "base_p95_ms": round(p95(bf), 4),
        "p95_ratio": round(p95(cf) / max(1e-6, p95(bf)), 4),
        "p95_paired_ci_95": [round(b95[lo], 4), round(b95[hi], 4)],
        "cand_mean_ms": round(statistics.mean(cf), 4),
        "base_mean_ms": round(statistics.mean(bf), 4),
        "mean_ratio": round(statistics.mean(cf) / max(1e-6, statistics.mean(bf)), 4),
        "mean_paired_ci_95": [round(bm[lo], 4), round(bm[hi], 4)],
        "paired_per_case_ratio_mean": round(statistics.mean(pr), 4),
        "paired_per_case_ratio_ci_95": [round(bp[lo], 4), round(bp[hi], 4)],
    }


def stage_summary(res: Any) -> dict[str, Any]:
    tel = res.telemetry or {}
    fb = tel.get("policy_fallback") or {}
    pg = fb.get("guide") or tel.get("policy_guidance") or {}
    pp = tel.get("phase_profile") or {}
    fp = tel.get("first_plan_expanded_states")
    exp = int(tel.get("expanded_states") or 0)
    return {
        "status": res.status,
        "plans": len(res.plans),
        "expanded_total": exp,
        "guided_expanded_before_fallback": fb.get("guided_expanded_states"),
        "used_full_request_fallback": bool(fb),
        "first_plan_expanded": fp,
        "post_first_plan_expanded": (exp - int(fp)) if fp is not None else None,
        "cand_ops_before_p1": tel.get("candidate_operators_evaluated_before_first_plan"),
        "cand_ops_after_p1": tel.get("candidate_operators_evaluated_after_first_plan"),
        "policy_calls_before_p1": tel.get("policy_calls_before_first_plan"),
        "policy_calls_after_p1": tel.get("policy_calls_after_first_plan"),
        "policy_skips_after_p1": tel.get("policy_skipped_calls_after_first_plan"),
        "first_plan_verified_ms": tel.get("first_plan_elapsed_ms"),
        "post_first_plan_search_ms": tel.get("post_first_plan_search_ms"),
        "search_ms": tel.get("search_ms"),
        "plan_milestones": [{k: m.get(k) for k in ("plan_index", "expanded_states", "candidate_operators_evaluated", "verified_ms")} for m in tel.get("plan_milestones") or ()],
        "stop_reason": tel.get("stop_reason"),
        "stage_b": tel.get("stage_b"),
        "phase_profile": pp or None,
        "stage_switch_event": pg.get("stage_switch_event"),
        "skip_reasons": pg.get("skip_reasons"),
        "duplicate_plan_verifications_skipped": tel.get("duplicate_plan_verifications_skipped"),
        "action_equivalence_pruned": tel.get("action_equivalence_pruned"),
    }
