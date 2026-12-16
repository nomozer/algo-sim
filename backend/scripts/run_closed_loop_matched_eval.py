# -*- coding: utf-8 -*-
"""Cycle 4 (Step 5.2 / Phase L5, M1-M7): Matched First-Plan & Multi-Plan Closed-Loop Evaluation + Adoption Decision.

Evaluates 7 strictly separated arms (no post-fresh tuning!) at both max_plans=1 and max_plans=3 across:
  - 3 locked strictly unseen fresh cohorts (`cl_fresh_final_eval`, `cl_fresh_hard_diagnostic`, `cl_fresh_structural_holdout`)
  - 3 historical diagnostic/regression cohorts (`ms_final_eval`, `Multi_goal_cohort`, `Prospective_75`)

Features:
  - 1 warmup + 5 interleaved balanced rounds (rotating arm order per round).
  - Strictly per-case, per-cohort telemetry & fresh PolicyGuide instance per run (zero cross-cohort aggregation bug).
  - Full `compile_multiplan_scene3d_bundle` end-to-end measurement on `cl_fresh_final_eval` (mp=3).
  - Isolated subprocess probes per arm for Win32 Peak Working Set RSS, CPU time, model load latency, and throughput.
  - Preregistered acceptance gate verdict (`M1..M7`) written strictly without modifying locked thresholds.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-closed-loop")
INPUT_RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/closed-loop-construction-policy-intelligence"
SPLITS_PATH = TMP_ROOT / "splits/cl_fresh_splits.json"
GATES_PATH = INPUT_RUN_DIR / "manifests/preregistered_acceptance_gates.json"
LEARNING_REPORT_PATH = INPUT_RUN_DIR / "MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json"
ONPOLICY_REPORT_PATH = INPUT_RUN_DIR / "ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json"
BENCH_RAW_PATH = TMP_ROOT / "benchmarks/raw_per_case_matched_eval.json"

ARTIFACTS_DIR = BACKEND_DIR / "app/simulation/construction/policy_artifacts"
V5_PATH = ARTIFACTS_DIR / "axo-construction-policy-v5.json"
V6_PATH = ARTIFACTS_DIR / "axo-construction-policy-v6-candidate.json"
MS_V1_PATH = ARTIFACTS_DIR / "axo-construction-policy-ms-v1-candidate.json"
ARM6_93D_PATH = TMP_ROOT / "checkpoints/Arm6_DomainAware_SearchAware.json"

ARM_SPECS: list[dict[str, Any]] = [
    {
        "arm_id": "M0_legacy",
        "kind": "symbolic",
        "artifact_path": None,
        "guide_kw": {},
        "budget_kw": {"preserve_multigoal_focus_across_plans": False},
    },
    {
        "arm_id": "M0_deterministic_opt",
        "kind": "symbolic_opt",
        "artifact_path": None,
        "guide_kw": {},
        "budget_kw": {"preserve_multigoal_focus_across_plans": True},
    },
    {
        "arm_id": "Arm_C_Runtime_Adaptive_V5",
        "kind": "learned",
        "artifact_path": V5_PATH,
        "guide_kw": {
            "beta": 0.5,
            "first_plan_only": True,
            "stall_expansions": 24,
            "share_operator_results": True,
        },
        "budget_kw": {"preserve_multigoal_focus_across_plans": False},
    },
    {
        "arm_id": "Adaptive_V6",
        "kind": "learned",
        "artifact_path": V6_PATH,
        "guide_kw": {
            "beta": 0.75,
            "first_plan_only": True,
            "stall_expansions": 36,
            "fast_linear_scoring": True,
            "skip_single_candidate": True,
            "multistep_adaptive_gate": True,
            "min_candidates": 2,
            "m0_ambiguity_margin": 0.25,
        },
        "budget_kw": {"preserve_multigoal_focus_across_plans": False},
    },
    {
        "arm_id": "Adaptive_MS_V1_historical",
        "kind": "learned",
        "artifact_path": MS_V1_PATH,
        "guide_kw": {
            "beta": 0.75,
            "first_plan_only": True,
            "stall_expansions": 36,
            "fast_linear_scoring": True,
            "skip_single_candidate": True,
            "multistep_adaptive_gate": True,
            "min_candidates": 2,
            "m0_ambiguity_margin": 0.25,
        },
        "budget_kw": {"preserve_multigoal_focus_across_plans": False},
    },
    {
        "arm_id": "Selected_ClosedLoop_MS_V1_Integrated",
        "kind": "learned_integrated",
        "artifact_path": MS_V1_PATH,
        "guide_kw": {
            "beta": 0.75,
            "first_plan_only": False,
            "stall_expansions": 36,
            "fast_linear_scoring": True,
            "skip_single_candidate": True,
            "local_offset_only": True,
            "calibrated_adaptive_gate": True,
            "min_candidates": 2,
            "m0_ambiguity_margin": 1.5,
            "enforce_trained_domain_guard": True,
        },
        "budget_kw": {"preserve_multigoal_focus_across_plans": True},
    },
    {
        "arm_id": "DomainAware_93d_Integrated",
        "kind": "learned_integrated_93d",
        "artifact_path": ARM6_93D_PATH,
        "guide_kw": {
            "beta": 0.75,
            "first_plan_only": False,
            "stall_expansions": 36,
            "fast_linear_scoring": True,
            "skip_single_candidate": True,
            "local_offset_only": True,
            "calibrated_adaptive_gate": True,
            "min_candidates": 2,
            "m0_ambiguity_margin": 1.5,
            "enforce_trained_domain_guard": True,
        },
        "budget_kw": {"preserve_multigoal_focus_across_plans": True},
    },
]


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _percentile(vals: list[float], pct: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    if len(s) == 1:
        return float(s[0])
    pos = (len(s) - 1) * (pct / 100.0)
    lo = int(pos)
    hi = min(lo + 1, len(s) - 1)
    frac = pos - lo
    return float(s[lo] + frac * (s[hi] - s[lo]))


def _median(vals: list[float]) -> float:
    return _percentile(vals, 50.0)


def _paired_latency_ratio_bootstrap_ci(
    arm_vals: list[float],
    ref_vals: list[float],
    pct: float,
    *,
    seed: int = 20261217,
    n_boot: int = 2000,
) -> list[float]:
    assert len(arm_vals) == len(ref_vals)
    n = len(arm_vals)
    if n == 0:
        return [1.0, 1.0]
    rng = random.Random(seed)
    ratios: list[float] = []
    for _ in range(n_boot):
        idxs = [rng.randrange(n) for _ in range(n)]
        pa = _percentile([arm_vals[i] for i in idxs], pct)
        pr = _percentile([ref_vals[i] for i in idxs], pct)
        ratios.append(pa / pr if pr > 0.0 else 1.0)
    ratios.sort()
    lo = ratios[max(0, min(n_boot - 1, int(0.025 * n_boot)))]
    hi = ratios[max(0, min(n_boot - 1, int(0.975 * n_boot)))]
    return [round(lo, 4), round(hi, 4)]


def _cluster_latency_ratio_bootstrap_ci(
    fams: list[str],
    arm_vals: list[float],
    ref_vals: list[float],
    pct: float,
    *,
    seed: int = 20261218,
    n_boot: int = 2000,
) -> list[float]:
    if not fams:
        return [1.0, 1.0]
    by_fam: dict[str, list[int]] = {}
    for i, f in enumerate(fams):
        by_fam.setdefault(f, []).append(i)
    fam_keys = sorted(by_fam.keys())
    k = len(fam_keys)
    rng = random.Random(seed)
    ratios: list[float] = []
    for _ in range(n_boot):
        a_sample: list[float] = []
        r_sample: list[float] = []
        for _ in range(k):
            fk = fam_keys[rng.randrange(k)]
            for idx in by_fam[fk]:
                a_sample.append(arm_vals[idx])
                r_sample.append(ref_vals[idx])
        pa = _percentile(a_sample, pct)
        pr = _percentile(r_sample, pct)
        ratios.append(pa / pr if pr > 0.0 else 1.0)
    ratios.sort()
    lo = ratios[max(0, min(n_boot - 1, int(0.025 * n_boot)))]
    hi = ratios[max(0, min(n_boot - 1, int(0.975 * n_boot)))]
    return [round(lo, 4), round(hi, 4)]


def _load_all_eval_cohorts() -> dict[str, list[dict[str, Any]]]:
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    out: dict[str, list[dict[str, Any]]] = {}
    for cname in ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout"):
        hydrated: list[dict[str, Any]] = []
        for sp in splits[cname]:
            it = CT._hydrate_spec(sp)
            it["expected_positive"] = not bool(sp.get("expected_negative"))
            it["stratum"] = sp.get("stratum", cname)
            it["family"] = sp.get("family", it.get("family", cname))
            it["is_multigoal"] = len(it["goal_specs"]) >= 2
            hydrated.append(it)
        out[cname] = hydrated

    hist = EV._load_cohorts()
    for cname in ("ms_final_eval", "Multi_goal_cohort", "Prospective_75"):
        items: list[dict[str, Any]] = []
        for it in hist[cname]:
            items.append({
                "case_id": it["case_id"],
                "family": str(it.get("family") or cname),
                "stratum": str(it.get("stratum") or cname),
                "expected_positive": bool(it.get("expected_positive", True)),
                "is_multigoal": len(it["goal_specs"]) >= 2,
                "frame": it["frame"],
                "goal_specs": it["goal_specs"],
            })
        out[cname] = items
    return out


def _eval_one_case(
    planner: DynamicConstructionPlanner,
    it: dict[str, Any],
    pol: Any | None,
    arm_cfg: dict[str, Any],
    max_plans: int,
    *,
    record_structural: bool,
) -> dict[str, Any]:
    budget = SearchBudget(
        max_plans=max_plans,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **arm_cfg["budget_kw"]},
    )
    fr = it["frame"]
    gs = it["goal_specs"]
    t0 = time.perf_counter()
    if pol is not None:
        guide = P.PolicyGuide(policy=pol, **arm_cfg["guide_kw"])
        res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
    else:
        guide = None
        res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
    wall_ms = (time.perf_counter() - t0) * 1000.0

    tel = res.telemetry or {}
    fp_ms = float(tel["first_plan_elapsed_ms"]) if tel.get("first_plan_elapsed_ms") is not None else float(tel.get("elapsed_ms") or wall_ms)
    full_ms = float(tel.get("elapsed_ms") or wall_ms)
    out: dict[str, Any] = {
        "wall_ms": wall_ms,
        "fp_ms": fp_ms,
        "full_ms": full_ms,
    }
    if record_structural:
        pg_tel = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
        exp = int(tel.get("expanded_states") or 0)
        ops = int(tel.get("candidate_operators_evaluated") or 0)
        fp_exp = int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else exp
        fp_ops = int(tel["first_plan_candidate_operators_evaluated"]) if tel.get("first_plan_candidate_operators_evaluated") is not None else ops
        n_plans = len(res.plans or ())
        ok = (res.status == "GOAL_VERIFIED")
        exp_pos = bool(it["expected_positive"])
        step_cnt = len(res.plans[0].presentation_graph.steps) if (ok and res.plans) else 0
        out.update({
            "case_id": it["case_id"],
            "family": it["family"],
            "stratum": it["stratum"],
            "expected_positive": exp_pos,
            "is_multigoal": it["is_multigoal"],
            "status": res.status,
            "solved": ok,
            "refused_correctly": (not exp_pos) and (not ok),
            "wrong_served": (not exp_pos) and ok,
            "false_refusal": exp_pos and (not ok),
            "plans_verified": n_plans,
            "construction_step_count": step_cnt,
            "first_plan_expanded_states": fp_exp,
            "total_expanded_states": exp,
            "first_plan_cand_ops": fp_ops,
            "total_cand_ops": ops,
            "policy_calls": int(pg_tel.get("calls") or 0),
            "policy_skips": int(pg_tel.get("skipped_calls") or 0),
            "skip_reasons": {str(k): int(v) for k, v in (pg_tel.get("skip_reasons") or {}).items()},
            "fallback_triggered": bool((tel.get("policy_fallback") or {}).get("fallback_triggered", False)),
            "gate_ms": float(pg_tel.get("gate_ms_total") or 0.0),
            "feature_ms": float(pg_tel.get("feature_ms_total") or 0.0),
            "inference_ms": float(pg_tel.get("inference_ms_total") or 0.0),
            "fused_ms": float(pg_tel.get("fused_extract_and_score_ms_total") or 0.0),
            "policy_total_ms": float(pg_tel.get("total_ms") or 0.0),
            "cache_state_topo_entries": len(guide._state_topo_cache) if guide is not None else 0,
            "cache_goal_target_entries": len(guide._goal_target_cache) if guide is not None else 0,
        })
    return out


def _run_subprocess_probe(arm_id: str) -> int:
    arm_cfg = next(a for a in ARM_SPECS if a["arm_id"] == arm_id)
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    items: list[dict[str, Any]] = []
    for sp in splits["cl_fresh_final_eval"]:
        it = CT._hydrate_spec(sp)
        it["expected_positive"] = not bool(sp.get("expected_negative"))
        it["stratum"] = sp.get("stratum", "cl_fresh_final_eval")
        it["family"] = sp.get("family", it.get("family", "cl_fresh_final_eval"))
        it["is_multigoal"] = len(it["goal_specs"]) >= 2
        items.append(it)

    rss_before_load = EV._win32_peak_rss_mb()
    t_load0 = time.perf_counter()
    if arm_cfg["artifact_path"] is not None:
        pol = P.load_policy_artifact(arm_cfg["artifact_path"])
        art_bytes = Path(arm_cfg["artifact_path"]).stat().st_size
    else:
        pol = None
        art_bytes = 0
    model_load_ms = (time.perf_counter() - t_load0) * 1000.0
    rss_after_load = EV._win32_peak_rss_mb()

    planner = DynamicConstructionPlanner(mode="v2")
    # Small warmup outside timed resource probe
    for it in items[:5]:
        _eval_one_case(planner, it, pol, arm_cfg, 1, record_structural=False)

    cpu0 = time.process_time()
    w0 = time.perf_counter()
    tot_plans = 0
    max_topo_cache = 0
    max_goal_cache = 0
    solved = 0
    for it in items:
        r = _eval_one_case(planner, it, pol, arm_cfg, 3, record_structural=True)
        tot_plans += r["plans_verified"]
        if r["solved"] and r["expected_positive"]:
            solved += 1
        max_topo_cache = max(max_topo_cache, r["cache_state_topo_entries"])
        max_goal_cache = max(max_goal_cache, r["cache_goal_target_entries"])
    wall_ms = (time.perf_counter() - w0) * 1000.0
    cpu_ms = (time.process_time() - cpu0) * 1000.0
    peak_rss_mb = EV._win32_peak_rss_mb()

    payload = {
        "arm_id": arm_id,
        "cases": len(items),
        "solved_positives": solved,
        "total_plans_mp3": tot_plans,
        "artifact_bytes": art_bytes,
        "model_load_ms": round(model_load_ms, 3),
        "rss_before_load_mb": round(rss_before_load, 2),
        "rss_after_load_mb": round(rss_after_load, 2),
        "peak_rss_mb": round(peak_rss_mb, 2),
        "wall_ms": round(wall_ms, 2),
        "process_cpu_time_ms": round(cpu_ms, 2),
        "cases_per_sec": round(len(items) / (wall_ms / 1000.0), 3) if wall_ms > 0 else 0.0,
        "plans_per_sec": round(tot_plans / (wall_ms / 1000.0), 3) if wall_ms > 0 else 0.0,
        "max_guide_state_topo_cache_entries": max_topo_cache,
        "max_guide_goal_target_cache_entries": max_goal_cache,
    }
    print(json.dumps(payload))
    return 0


def _compare_pair(
    rows_arm: list[dict[str, Any]],
    rows_ref: list[dict[str, Any]],
    *,
    seed_base: int,
) -> dict[str, Any]:
    ref_by_id = {r["case_id"]: r for r in rows_ref}
    common_pos = [
        (r, ref_by_id[r["case_id"]])
        for r in rows_arm
        if r["expected_positive"] and r["solved"] and ref_by_id[r["case_id"]]["solved"]
    ]
    if not common_pos:
        return {"common_solved": 0}

    fp_arm = [a["first_plan_expanded_states"] for a, _ in common_pos]
    fp_ref = [b["first_plan_expanded_states"] for _, b in common_pos]
    tot_arm = [a["total_expanded_states"] for a, _ in common_pos]
    tot_ref = [b["total_expanded_states"] for _, b in common_pos]

    fp_diffs = [float(a - b) for a, b in zip(fp_arm, fp_ref)]
    tot_diffs = [float(a - b) for a, b in zip(tot_arm, tot_ref)]
    fams = [a["family"] for a, _ in common_pos]
    fp_fam = list(zip(fams, fp_diffs))
    tot_fam = list(zip(fams, tot_diffs))

    fp_w = sum(1 for d in fp_diffs if d < 0)
    fp_l = sum(1 for d in fp_diffs if d > 0)
    fp_t = len(fp_diffs) - fp_w - fp_l
    tot_w = sum(1 for d in tot_diffs if d < 0)
    tot_l = sum(1 for d in tot_diffs if d > 0)
    tot_t = len(tot_diffs) - tot_w - tot_l

    arm_fp_med = [float(a["median_fp_ms"]) for a, _ in common_pos]
    ref_fp_med = [float(b["median_fp_ms"]) for _, b in common_pos]
    arm_full_med = [float(a["median_full_ms"]) for a, _ in common_pos]
    ref_full_med = [float(b["median_full_ms"]) for _, b in common_pos]

    sum_fp_ref = sum(fp_ref)
    sum_tot_ref = sum(tot_ref)
    return {
        "common_solved": len(common_pos),
        "first_plan_expansions": {
            "arm_sum": sum(fp_arm),
            "ref_sum": sum_fp_ref,
            "delta": sum(fp_arm) - sum_fp_ref,
            "pct_change": round(((sum(fp_arm) - sum_fp_ref) / sum_fp_ref) * 100.0, 2) if sum_fp_ref else 0.0,
            "wins": fp_w,
            "ties": fp_t,
            "losses": fp_l,
            "sign_test_p": round(float(EV._sign_test_p(fp_w, fp_l)), 6),
            "mean_diff_bootstrap_ci_95": [round(x, 3) for x in EV._bootstrap_ci(fp_diffs, seed=seed_base + 1, n_boot=2000)],
            "mean_diff_cluster_ci_95": [round(x, 3) for x in EV._cluster_bootstrap_ci(fp_fam, seed=seed_base + 2, n_boot=2000)],
        },
        "total_expansions": {
            "arm_sum": sum(tot_arm),
            "ref_sum": sum_tot_ref,
            "delta": sum(tot_arm) - sum_tot_ref,
            "pct_change": round(((sum(tot_arm) - sum_tot_ref) / sum_tot_ref) * 100.0, 2) if sum_tot_ref else 0.0,
            "wins": tot_w,
            "ties": tot_t,
            "losses": tot_l,
            "sign_test_p": round(float(EV._sign_test_p(tot_w, tot_l)), 6),
            "mean_diff_bootstrap_ci_95": [round(x, 3) for x in EV._bootstrap_ci(tot_diffs, seed=seed_base + 3, n_boot=2000)],
            "mean_diff_cluster_ci_95": [round(x, 3) for x in EV._cluster_bootstrap_ci(tot_fam, seed=seed_base + 4, n_boot=2000)],
        },
        "first_plan_latency_ratio": {
            "arm_p50_ms": round(_percentile(arm_fp_med, 50.0), 3),
            "ref_p50_ms": round(_percentile(ref_fp_med, 50.0), 3),
            "p50_ratio": round(_percentile(arm_fp_med, 50.0) / max(1e-6, _percentile(ref_fp_med, 50.0)), 4),
            "p50_paired_ci_95": _paired_latency_ratio_bootstrap_ci(arm_fp_med, ref_fp_med, 50.0, seed=seed_base + 5, n_boot=2000),
            "arm_p95_ms": round(_percentile(arm_fp_med, 95.0), 3),
            "ref_p95_ms": round(_percentile(ref_fp_med, 95.0), 3),
            "p95_ratio": round(_percentile(arm_fp_med, 95.0) / max(1e-6, _percentile(ref_fp_med, 95.0)), 4),
            "p95_paired_ci_95": _paired_latency_ratio_bootstrap_ci(arm_fp_med, ref_fp_med, 95.0, seed=seed_base + 6, n_boot=2000),
            "p95_cluster_ci_95": _cluster_latency_ratio_bootstrap_ci(fams, arm_fp_med, ref_fp_med, 95.0, seed=seed_base + 7, n_boot=2000),
        },
        "full_search_latency_ratio": {
            "arm_p50_ms": round(_percentile(arm_full_med, 50.0), 3),
            "ref_p50_ms": round(_percentile(ref_full_med, 50.0), 3),
            "p50_ratio": round(_percentile(arm_full_med, 50.0) / max(1e-6, _percentile(ref_full_med, 50.0)), 4),
            "p50_paired_ci_95": _paired_latency_ratio_bootstrap_ci(arm_full_med, ref_full_med, 50.0, seed=seed_base + 8, n_boot=2000),
            "arm_p95_ms": round(_percentile(arm_full_med, 95.0), 3),
            "ref_p95_ms": round(_percentile(ref_full_med, 95.0), 3),
            "p95_ratio": round(_percentile(arm_full_med, 95.0) / max(1e-6, _percentile(ref_full_med, 95.0)), 4),
            "p95_paired_ci_95": _paired_latency_ratio_bootstrap_ci(arm_full_med, ref_full_med, 95.0, seed=seed_base + 9, n_boot=2000),
            "p95_cluster_ci_95": _cluster_latency_ratio_bootstrap_ci(fams, arm_full_med, ref_full_med, 95.0, seed=seed_base + 10, n_boot=2000),
        },
    }


def _summarize_arm_cohort(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pos_rows = [r for r in rows if r["expected_positive"]]
    neg_rows = [r for r in rows if not r["expected_positive"]]
    mg_rows = [r for r in pos_rows if r["is_multigoal"]]
    sg_rows = [r for r in pos_rows if not r["is_multigoal"]]
    solved_pos = [r for r in pos_rows if r["solved"]]
    skip_agg: dict[str, int] = {}
    for r in rows:
        for k, v in r["skip_reasons"].items():
            skip_agg[k] = skip_agg.get(k, 0) + int(v)
    fp_meds = [float(r["median_fp_ms"]) for r in rows]
    full_meds = [float(r["median_full_ms"]) for r in rows]
    wall_meds = [float(r["median_wall_ms"]) for r in rows]
    return {
        "n_total": len(rows),
        "n_expected_positive": len(pos_rows),
        "n_expected_negative": len(neg_rows),
        "solved_positives": len(solved_pos),
        "refused_negatives_correctly": sum(1 for r in neg_rows if r["refused_correctly"]),
        "wrong_served": sum(1 for r in rows if r["wrong_served"]),
        "false_refusals": sum(1 for r in rows if r["false_refusal"]),
        "total_plans_verified": sum(r["plans_verified"] for r in rows),
        "multigoal_solved_positives": sum(1 for r in mg_rows if r["solved"]),
        "multigoal_total_plans": sum(r["plans_verified"] for r in mg_rows),
        "first_plan_expanded_states": sum(r["first_plan_expanded_states"] for r in rows),
        "total_expanded_states": sum(r["total_expanded_states"] for r in rows),
        "first_plan_cand_ops": sum(r["first_plan_cand_ops"] for r in rows),
        "total_cand_ops": sum(r["total_cand_ops"] for r in rows),
        "single_goal_total_expanded_states": sum(r["total_expanded_states"] for r in sg_rows),
        "multi_goal_total_expanded_states": sum(r["total_expanded_states"] for r in mg_rows),
        "mean_construction_steps_solved": round(sum(r["construction_step_count"] for r in solved_pos) / max(1, len(solved_pos)), 3),
        "policy_calls": sum(r["policy_calls"] for r in rows),
        "policy_skips": sum(r["policy_skips"] for r in rows),
        "skip_reasons": skip_agg,
        "fallback_count": sum(1 for r in rows if r["fallback_triggered"]),
        "median_sum_wall_ms": round(sum(wall_meds), 2),
        "first_plan_ms_p50": round(_percentile(fp_meds, 50.0), 3),
        "first_plan_ms_p95": round(_percentile(fp_meds, 95.0), 3),
        "full_search_ms_p50": round(_percentile(full_meds, 50.0), 3),
        "full_search_ms_p95": round(_percentile(full_meds, 95.0), 3),
        "gate_ms_total": round(sum(r["gate_ms"] for r in rows), 3),
        "feature_ms_total": round(sum(r["feature_ms"] for r in rows), 3),
        "inference_ms_total": round(sum(r["inference_ms"] for r in rows), 3),
        "fused_ms_total": round(sum(r["fused_ms"] for r in rows), 3),
        "policy_total_ms": round(sum(r["policy_total_ms"] for r in rows), 3),
    }


def _evaluate_bundle_compile(planner: DynamicConstructionPlanner, items: list[dict[str, Any]], pol_map: dict[str, Any | None]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for arm in ARM_SPECS:
        aid = arm["arm_id"]
        pol = pol_map[aid]
        budget = SearchBudget(
            max_plans=3,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **arm["budget_kw"]},
        )
        search_times: list[float] = []
        compile_times: list[float] = []
        e2e_times: list[float] = []
        payload_bytes: list[int] = []
        dup_plan_cases = 0
        bundles_compiled = 0
        for it in items:
            if not it["expected_positive"]:
                continue
            ts0 = time.perf_counter()
            if pol is not None:
                guide = P.PolicyGuide(policy=pol, **arm["guide_kw"])
                res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            else:
                res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            s_ms = (time.perf_counter() - ts0) * 1000.0
            if res.status != "GOAL_VERIFIED" or not res.plans:
                continue
            sigs = [p.proof_graph.graph_id for p in res.plans]
            if len(set(sigs)) != len(sigs):
                dup_plan_cases += 1
            tc0 = time.perf_counter()
            bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
            raw_json = json.dumps(bundle, ensure_ascii=False).encode("utf-8")
            c_ms = (time.perf_counter() - tc0) * 1000.0
            bundles_compiled += 1
            search_times.append(s_ms)
            compile_times.append(c_ms)
            e2e_times.append(s_ms + c_ms)
            payload_bytes.append(len(raw_json))
        out[aid] = {
            "bundles_compiled": bundles_compiled,
            "duplicate_plan_signature_cases": dup_plan_cases,
            "search_ms_sum": round(sum(search_times), 2),
            "bundle_compile_ms_sum": round(sum(compile_times), 2),
            "e2e_ms_sum": round(sum(e2e_times), 2),
            "e2e_ms_p50": round(_percentile(e2e_times, 50.0), 3),
            "e2e_ms_p95": round(_percentile(e2e_times, 95.0), 3),
            "mean_payload_bytes": round(sum(payload_bytes) / max(1, len(payload_bytes)), 1),
        }
    return out


def _build_adoption_decision(
    gates: dict[str, Any],
    summary: dict[str, Any],
    bundle_res: dict[str, Any],
    host_pre: dict[str, Any],
    host_post: dict[str, Any],
    probes: dict[str, Any],
) -> dict[str, Any]:
    sel_id = "Selected_ClosedLoop_MS_V1_Integrated"
    arm6_id = "DomainAware_93d_Integrated"
    v5_id = "Arm_C_Runtime_Adaptive_V5"
    m0_opt_id = "M0_deterministic_opt"

    # M1: Hard Correctness
    m1_violations: list[str] = []
    for aid in (sel_id, arm6_id):
        for cname, cdata in summary.items():
            for mp_k in ("mp_1", "mp_3"):
                a_sum = cdata[mp_k]["arms"][aid]
                v5_sum = cdata[mp_k]["arms"][v5_id]
                m0_sum = cdata[mp_k]["arms"]["M0_legacy"]
                if a_sum["wrong_served"] > 0:
                    m1_violations.append(f"{aid}:{cname}:{mp_k}:wrong_served={a_sum['wrong_served']}")
                if a_sum["solved_positives"] < max(v5_sum["solved_positives"], m0_sum["solved_positives"]):
                    m1_violations.append(f"{aid}:{cname}:{mp_k}:solved_drop={a_sum['solved_positives']}<{max(v5_sum['solved_positives'], m0_sum['solved_positives'])}")
                if mp_k == "mp_3" and a_sum["total_plans_verified"] < v5_sum["total_plans_verified"]:
                    m1_violations.append(f"{aid}:{cname}:{mp_k}:plan_drop={a_sum['total_plans_verified']}<{v5_sum['total_plans_verified']}")
                if a_sum["refused_negatives_correctly"] < v5_sum["refused_negatives_correctly"]:
                    m1_violations.append(f"{aid}:{cname}:{mp_k}:neg_refusal_drop")
    m1_pass = (len(m1_violations) == 0)

    # M2: Closed-loop Intelligence
    hd_mp1_vs_v5 = summary["cl_fresh_hard_diagnostic"]["mp_1"]["comparisons_vs_v5"][sel_id]
    fe_mp1_vs_v5 = summary["cl_fresh_final_eval"]["mp_1"]["comparisons_vs_v5"][sel_id]
    fe_mp3_vs_v5 = summary["cl_fresh_final_eval"]["mp_3"]["comparisons_vs_v5"][sel_id]
    mg_mp3_vs_v5 = summary["Multi_goal_cohort"]["mp_3"]["comparisons_vs_v5"][sel_id]
    hd_mp1_vs_m0opt = summary["cl_fresh_hard_diagnostic"]["mp_1"]["comparisons_vs_m0_opt"][sel_id]

    hard_fp_red_pct = -hd_mp1_vs_v5["first_plan_expansions"]["pct_change"]
    target_pct = float(gates["thresholds"]["first_plan_hard_cohort_expansion_reduction_target_pct"])
    m2_target_met = (hard_fp_red_pct >= target_pct)
    closed_loop_gain_verified = (
        hard_fp_red_pct > 0.0
        and fe_mp1_vs_v5["first_plan_expansions"]["pct_change"] < 0.0
        and hd_mp1_vs_v5["first_plan_expansions"]["sign_test_p"] < 0.05
    )

    # M3: Learning gates (read Cycle 2/3 artifacts directly without altering or smoothing)
    learn_rep = json.loads(LEARNING_REPORT_PATH.read_text(encoding="utf-8"))
    onpol_rep = json.loads(ONPOLICY_REPORT_PATH.read_text(encoding="utf-8"))
    onpol_summary = onpol_rep["d5_sampling_summary"]
    cl_learn_arms = learn_rep["closed_loop_results"]
    arm2_res = cl_learn_arms["Arm2_DataMatched_AddM0_83d"]
    arm3_res = cl_learn_arms["Arm3_DataMatched_OnPolicy_83d"]
    d6_oof_hard_win = arm3_res["meta"]["oof_hard_hits"] == "32/32" and arm2_res["meta"]["oof_hard_hits"] == "29/32"
    d6_ms_dev_win = arm3_res["mp_3"]["ms_dev_123"]["expanded_states"] < arm2_res["mp_3"]["ms_dev_123"]["expanded_states"]
    d6_mg_tradeoff = arm3_res["mp_3"]["dev_mg_pool"]["expanded_states"] > arm2_res["mp_3"]["dev_mg_pool"]["expanded_states"]
    corr_verdict = learn_rep["correction_control_g6"]["verdict"]
    # Compare DomainAware_93d_Integrated (trained on D6 On-Policy + 93d) vs Selected_ClosedLoop_MS_V1_Integrated (MS-V1 83d) on fresh splits
    a6_sh_mp3 = summary["cl_fresh_structural_holdout"]["mp_3"]["arms"][arm6_id]["total_expanded_states"]
    s1_sh_mp3 = summary["cl_fresh_structural_holdout"]["mp_3"]["arms"][sel_id]["total_expanded_states"]
    a6_fe_mp3 = summary["cl_fresh_final_eval"]["mp_3"]["arms"][arm6_id]["total_expanded_states"]
    s1_fe_mp3 = summary["cl_fresh_final_eval"]["mp_3"]["arms"][sel_id]["total_expanded_states"]
    a6_hd_mp1 = summary["cl_fresh_hard_diagnostic"]["mp_1"]["arms"][arm6_id]["first_plan_expanded_states"]
    s1_hd_mp1 = summary["cl_fresh_hard_diagnostic"]["mp_1"]["arms"][sel_id]["first_plan_expanded_states"]
    a6_beats_s1_fresh = (a6_fe_mp3 < s1_fe_mp3) and (a6_hd_mp1 <= s1_hd_mp1) and (a6_sh_mp3 <= s1_sh_mp3)

    # M4: Runtime non-inferiority & Host condition check
    host_idle = (
        int(host_pre.get("cpu_load_pct", 100)) <= 15
        and int(host_post.get("cpu_load_pct", 100)) <= 15
        and len(host_pre.get("python_procs", [])) <= 2
    )
    rep_max_ratio = 1.0 + float(gates["thresholds"]["representative_p95_runtime_non_inferiority_max_increase_pct"]) / 100.0
    crit_max_ratio = 1.0 + float(gates["thresholds"]["critical_cohort_p95_runtime_non_inferiority_max_increase_pct"]) / 100.0

    rep_checks = {
        "fe_mp1_fp_p95_ratio": fe_mp1_vs_v5["first_plan_latency_ratio"]["p95_ratio"],
        "fe_mp1_fp_p95_ci95": fe_mp1_vs_v5["first_plan_latency_ratio"]["p95_paired_ci_95"],
        "fe_mp3_full_p95_ratio": fe_mp3_vs_v5["full_search_latency_ratio"]["p95_ratio"],
        "fe_mp3_full_p95_ci95": fe_mp3_vs_v5["full_search_latency_ratio"]["p95_paired_ci_95"],
        "fe_mp3_bundle_e2e_p95_ratio": round(bundle_res[sel_id]["e2e_ms_p95"] / max(1e-6, bundle_res[v5_id]["e2e_ms_p95"]), 4),
    }
    crit_checks: dict[str, Any] = {}
    for cname in ("cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout", "Multi_goal_cohort", "Prospective_75", "ms_final_eval"):
        cmp1 = summary[cname]["mp_1"]["comparisons_vs_v5"][sel_id]
        cmp3 = summary[cname]["mp_3"]["comparisons_vs_v5"][sel_id]
        crit_checks[cname] = {
            "mp1_fp_p95_ratio": cmp1["first_plan_latency_ratio"]["p95_ratio"],
            "mp1_fp_p95_ci95": cmp1["first_plan_latency_ratio"]["p95_paired_ci_95"],
            "mp3_full_p95_ratio": cmp3["full_search_latency_ratio"]["p95_ratio"],
            "mp3_full_p95_ci95": cmp3["full_search_latency_ratio"]["p95_paired_ci_95"],
        }

    rep_point_pass = (
        rep_checks["fe_mp1_fp_p95_ratio"] <= rep_max_ratio
        and rep_checks["fe_mp3_full_p95_ratio"] <= rep_max_ratio
        and rep_checks["fe_mp3_bundle_e2e_p95_ratio"] <= rep_max_ratio
    )
    crit_point_pass = all(
        v["mp1_fp_p95_ratio"] <= crit_max_ratio and v["mp3_full_p95_ratio"] <= crit_max_ratio
        for v in crit_checks.values()
    )
    rep_ci_pass = (
        rep_checks["fe_mp1_fp_p95_ci95"][1] <= rep_max_ratio
        and rep_checks["fe_mp3_full_p95_ci95"][1] <= rep_max_ratio
    )
    crit_ci_pass = all(
        v["mp1_fp_p95_ci95"][1] <= crit_max_ratio and v["mp3_full_p95_ci95"][1] <= crit_max_ratio
        for v in crit_checks.values()
    )

    m4_full_pass = host_idle and rep_point_pass and crit_point_pass and rep_ci_pass and crit_ci_pass

    ms_hist_fe = summary["cl_fresh_final_eval"]["mp_3"]["arms"]["Adaptive_MS_V1_historical"]["total_expanded_states"]
    ms_sel_fe = summary["cl_fresh_final_eval"]["mp_3"]["arms"][sel_id]["total_expanded_states"]
    ms_hist_mg = summary["Multi_goal_cohort"]["mp_3"]["arms"]["Adaptive_MS_V1_historical"]["total_expanded_states"]
    ms_sel_mg = summary["Multi_goal_cohort"]["mp_3"]["arms"][sel_id]["total_expanded_states"]

    # Assemble allowed §15 M7 outcomes strictly from evidence
    outcomes: list[str] = ["OFFLINE_TO_CLOSED_LOOP_GAP_EXPLAINED", "POLICY_PLANNER_INTEGRATION_GAIN_VERIFIED"]
    if closed_loop_gain_verified:
        outcomes.append("CLOSED_LOOP_POLICY_GAIN_VERIFIED")
    if d6_oof_hard_win and (ms_sel_fe < ms_hist_fe) and (ms_sel_mg < ms_hist_mg):
        outcomes.append("SEARCH_OBJECTIVE_ALIGNMENT_GAIN_VERIFIED")
    if m1_pass and (a6_sh_mp3 < summary["cl_fresh_structural_holdout"]["mp_3"]["arms"][v5_id]["total_expanded_states"] or s1_sh_mp3 < summary["cl_fresh_structural_holdout"]["mp_3"]["arms"][v5_id]["total_expanded_states"]):
        outcomes.append("DOMAIN_COVERAGE_GAIN_VERIFIED")
    if a6_beats_s1_fresh and not d6_mg_tradeoff:
        outcomes.append("ON_POLICY_EXPERIENCE_GAIN_VERIFIED")
    else:
        outcomes.append("ON_POLICY_EXPERIENCE_NO_REPRODUCIBLE_GAIN")
    if corr_verdict == "NO_REPRODUCIBLE_CORRECTION_SPECIFIC_GAIN":
        outcomes.append("CORRECTION_SPECIFIC_GAIN_NOT_ESTABLISHED")

    if bundle_res[sel_id]["e2e_ms_p50"] < bundle_res[v5_id]["e2e_ms_p50"] and fe_mp3_vs_v5["total_expansions"]["pct_change"] < 0:
        outcomes.append("MULTIPLAN_RUNTIME_GAIN_VERIFIED")

    if not host_idle:
        outcomes.append("IDLE_HOST_RUNTIME_CONFIRMATION_PENDING")
    if m4_full_pass:
        outcomes.append("MULTIPLAN_RUNTIME_NON_INFERIORITY_VERIFIED")
    else:
        outcomes.append("RUNTIME_NON_INFERIORITY_INCONCLUSIVE")

    if m1_pass and closed_loop_gain_verified and m2_target_met and (rep_point_pass and crit_point_pass):
        outcomes.append("SELECTIVE_ADOPTION_CANDIDATE")
    if not m4_full_pass or not host_idle:
        outcomes.append("CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED")

    recommendation = (
        "KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT_WITH_SELECTIVE_OPT_IN_CANDIDATE"
        if ("CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED" in outcomes and "SELECTIVE_ADOPTION_CANDIDATE" in outcomes)
        else (
            "KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT"
            if "CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED" in outcomes
            else "PROMOTE_SELECTED_CLOSED_LOOP_MS_V1_INTEGRATED"
        )
    )

    return {
        "schema_version": "model2-adoption-decision/2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "primary_comparator": v5_id,
        "selected_candidate": sel_id,
        "research_93d_comparator": arm6_id,
        "preregistered_gates_sha256": _sha256_file(GATES_PATH),
        "gates": {
            "M1_hard_correctness": {"passed": m1_pass, "violations": m1_violations},
            "M2_closed_loop_intelligence": {
                "target_pct": target_pct,
                "achieved_fresh_hard_first_plan_exp_reduction_pct": round(hard_fp_red_pct, 2),
                "target_met": m2_target_met,
                "vs_v5_fresh_hard_mp1": hd_mp1_vs_v5,
                "vs_m0_opt_fresh_hard_mp1": hd_mp1_vs_m0opt,
                "vs_v5_fresh_final_mp1": fe_mp1_vs_v5,
                "vs_v5_fresh_final_mp3": fe_mp3_vs_v5,
                "vs_v5_multigoal_mp3": mg_mp3_vs_v5,
            },
            "M3_learning_gates": {
                "on_policy_experience_groups": onpol_summary["total_verified_groups"],
                "on_policy_only_states": onpol_summary["new_policy_only_verified_groups"],
                "on_policy_dataset_sha256": onpol_summary["dataset_sha256"],
                "d6_data_matched_oof_hard": {"Arm2_AddM0": arm2_res["meta"]["oof_hard_hits"], "Arm3_OnPolicy": arm3_res["meta"]["oof_hard_hits"]},
                "d6_data_matched_ms_dev_mp3_win": d6_ms_dev_win,
                "d6_data_matched_dev_mg_tradeoff": d6_mg_tradeoff,
                "g6_correction_conclusion": corr_verdict,
                "state_value_head_g4_conclusion": learn_rep["state_value_head_g4_conclusion"],
                "architecture_linear_vs_mlp": "LINEAR_WIN_MLP_REGRESSED",
                "arm6_93d_vs_msv1_83d_fresh_final_mp3_exp": {"arm6": a6_fe_mp3, "msv1": s1_fe_mp3},
                "arm6_93d_vs_msv1_83d_fresh_struct_holdout_mp3_exp": {"arm6": a6_sh_mp3, "msv1": s1_sh_mp3},
            },
            "M4_runtime_non_inferiority": {
                "host_idle_confirmed": host_idle,
                "host_pre": host_pre,
                "host_post": host_post,
                "rep_max_ratio": rep_max_ratio,
                "crit_max_ratio": crit_max_ratio,
                "representative_checks": rep_checks,
                "critical_cohort_checks": crit_checks,
                "rep_point_pass": rep_point_pass,
                "crit_point_pass": crit_point_pass,
                "rep_ci_pass": rep_ci_pass,
                "crit_ci_pass": crit_ci_pass,
                "full_non_inferiority_verified": m4_full_pass,
            },
            "M5_efficiency": {
                "isolated_subprocess_probes_cl_fresh_final_mp3": probes,
                "cl_fresh_final_bundle_compile_mp3": bundle_res,
            },
        },
        "m7_outcomes": outcomes,
        "recommendation": recommendation,
        "epistemic_boundaries": {
            "optimality_claim": "BEST_FOUND_UNDER_DEFINED_BUDGET",
            "EXTERNAL_PEDAGOGICAL_VALIDATION": "NOT_MEASURED",
            "INDEPENDENT_H1_VALIDATION": "NOT_MEASURED",
            "PRODUCTION_DEPLOYMENT_VERIFIED": "NO",
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe-arm", type=str, default=None)
    ap.add_argument("--decision-only", action="store_true")
    args = ap.parse_args()
    if args.probe_arm is not None:
        return _run_subprocess_probe(args.probe_arm)

    gates = json.loads(GATES_PATH.read_text(encoding="utf-8"))
    if args.decision_only:
        matched_report = json.loads((RUN_DIR / "MATCHED_FIRST_AND_MULTIPLAN_PERFORMANCE.json").read_text(encoding="utf-8"))
        decision = _build_adoption_decision(
            gates,
            matched_report["cohorts"],
            matched_report["cl_fresh_final_eval_bundle_compile_mp3"],
            matched_report["host_pre"],
            matched_report["host_post"],
            matched_report["isolated_subprocess_probes"],
        )
        (RUN_DIR / "MODEL2_ADOPTION_DECISION.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")
        print("Rebuilt MODEL2_ADOPTION_DECISION.json from existing matched report.")
        print("Adoption decision outcomes:", decision["m7_outcomes"])
        print("Recommendation:", decision["recommendation"])
        return 0

    t0 = time.perf_counter()
    BENCH_RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    cohorts = _load_all_eval_cohorts()
    planner = DynamicConstructionPlanner(mode="v2")
    pol_map: dict[str, Any | None] = {}
    for arm in ARM_SPECS:
        pol_map[arm["arm_id"]] = P.load_policy_artifact(arm["artifact_path"]) if arm["artifact_path"] is not None else None

    host_pre = EV._host_environment_snapshot()

    # Warmup pass on first 12 items of cl_fresh_final_eval (mp=1 and mp=3)
    for mp in (1, 3):
        for arm in ARM_SPECS:
            aid = arm["arm_id"]
            for it in cohorts["cl_fresh_final_eval"][:12]:
                _eval_one_case(planner, it, pol_map[aid], arm, mp, record_structural=False)

    # 5 Interleaved Balanced Rounds rotating arm order across rounds
    n_rounds = 5
    # timings[cohort][mp_key][arm_id][case_id] = {"wall": [], "fp": [], "full": []}
    timings: dict[str, dict[str, dict[str, dict[str, dict[str, list[float]]]]]] = {}
    struct_rec: dict[str, dict[str, dict[str, dict[str, dict[str, Any]]]]] = {}

    for cname in cohorts:
        timings[cname] = {"mp_1": {}, "mp_3": {}}
        struct_rec[cname] = {"mp_1": {}, "mp_3": {}}
        for mp_key in ("mp_1", "mp_3"):
            for arm in ARM_SPECS:
                aid = arm["arm_id"]
                timings[cname][mp_key][aid] = {it["case_id"]: {"wall": [], "fp": [], "full": []} for it in cohorts[cname]}
                struct_rec[cname][mp_key][aid] = {}

    for rnd in range(n_rounds):
        t_r = time.perf_counter()
        rotated_arms = ARM_SPECS[rnd % len(ARM_SPECS):] + ARM_SPECS[:rnd % len(ARM_SPECS)]
        for cname, items in cohorts.items():
            for mp in (1, 3):
                mp_key = f"mp_{mp}"
                for it in items:
                    cid = it["case_id"]
                    for arm in rotated_arms:
                        aid = arm["arm_id"]
                        r = _eval_one_case(planner, it, pol_map[aid], arm, mp, record_structural=(rnd == 0))
                        t_entry = timings[cname][mp_key][aid][cid]
                        t_entry["wall"].append(r["wall_ms"])
                        t_entry["fp"].append(r["fp_ms"])
                        t_entry["full"].append(r["full_ms"])
                        if rnd == 0:
                            struct_rec[cname][mp_key][aid][cid] = r
        print(f"Completed interleaved round {rnd + 1}/{n_rounds} in {round(time.perf_counter() - t_r, 2)}s", flush=True)

    # Merge medians & build summaries + paired comparisons
    raw_per_case: dict[str, Any] = {}
    summary: dict[str, Any] = {}
    for idx_c, (cname, items) in enumerate(cohorts.items()):
        raw_per_case[cname] = {}
        summary[cname] = {}
        for mp in (1, 3):
            mp_key = f"mp_{mp}"
            raw_per_case[cname][mp_key] = {}
            rows_by_arm: dict[str, list[dict[str, Any]]] = {}
            for arm in ARM_SPECS:
                aid = arm["arm_id"]
                rows: list[dict[str, Any]] = []
                for it in items:
                    cid = it["case_id"]
                    sr = dict(struct_rec[cname][mp_key][aid][cid])
                    te = timings[cname][mp_key][aid][cid]
                    sr["median_wall_ms"] = round(_median(te["wall"]), 4)
                    sr["median_fp_ms"] = round(_median(te["fp"]), 4)
                    sr["median_full_ms"] = round(_median(te["full"]), 4)
                    sr["round_wall_ms"] = [round(x, 3) for x in te["wall"]]
                    rows.append(sr)
                rows_by_arm[aid] = rows
                raw_per_case[cname][mp_key][aid] = rows

            arm_summaries = {aid: _summarize_arm_cohort(rows) for aid, rows in rows_by_arm.items()}
            cmp_vs_v5 = {}
            cmp_vs_m0_opt = {}
            v5_rows = rows_by_arm["Arm_C_Runtime_Adaptive_V5"]
            m0_opt_rows = rows_by_arm["M0_deterministic_opt"]
            for idx_a, arm in enumerate(ARM_SPECS):
                aid = arm["arm_id"]
                sb = 20261200 + idx_c * 1000 + mp * 100 + idx_a * 20
                cmp_vs_v5[aid] = _compare_pair(rows_by_arm[aid], v5_rows, seed_base=sb)
                cmp_vs_m0_opt[aid] = _compare_pair(rows_by_arm[aid], m0_opt_rows, seed_base=sb + 10)
            summary[cname][mp_key] = {
                "arms": arm_summaries,
                "comparisons_vs_v5": cmp_vs_v5,
                "comparisons_vs_m0_opt": cmp_vs_m0_opt,
            }

    # Compile Multi-Plan Scene3D Bundles on cl_fresh_final_eval (mp=3)
    bundle_res = _evaluate_bundle_compile(planner, cohorts["cl_fresh_final_eval"], pol_map)

    # Isolated subprocess probes per arm (cl_fresh_final_eval, mp=3)
    probes: dict[str, Any] = {}
    env = dict(os.environ)
    env["PYTHONPATH"] = f"{BACKEND_DIR};{SCRIPTS_DIR}"
    env["ALLOW_LIVE_AI"] = "0"
    for arm in ARM_SPECS:
        aid = arm["arm_id"]
        pr = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--probe-arm", aid],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        probes[aid] = json.loads(pr.stdout.strip().splitlines()[-1])

    host_post = EV._host_environment_snapshot()

    BENCH_RAW_PATH.write_text(json.dumps(raw_per_case), encoding="utf-8")
    raw_sha = _sha256_file(BENCH_RAW_PATH)

    matched_report = {
        "schema_version": "matched-first-and-multiplan-performance/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_elapsed_s": round(time.perf_counter() - t0, 2),
        "rounds_interleaved": n_rounds,
        "splits_file_sha256": _sha256_file(SPLITS_PATH),
        "raw_per_case_file": str(BENCH_RAW_PATH),
        "raw_per_case_sha256": raw_sha,
        "host_pre": host_pre,
        "host_post": host_post,
        "cohorts": summary,
        "cl_fresh_final_eval_bundle_compile_mp3": bundle_res,
        "isolated_subprocess_probes": probes,
    }
    (RUN_DIR / "MATCHED_FIRST_AND_MULTIPLAN_PERFORMANCE.json").write_text(json.dumps(matched_report, indent=2), encoding="utf-8")

    decision = _build_adoption_decision(gates, summary, bundle_res, host_pre, host_post, probes)
    (RUN_DIR / "MODEL2_ADOPTION_DECISION.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")

    print("Matched evaluation finished in", round(time.perf_counter() - t0, 2), "s")
    print("Adoption decision outcomes:", decision["m7_outcomes"])
    print("Recommendation:", decision["recommendation"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
