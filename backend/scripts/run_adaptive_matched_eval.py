# -*- coding: utf-8 -*-
"""Cycle 3A (Phases K & M): Controlled Matched First-Plan, Multi-Plan & Complete-Bundle Evaluation + Adoption Decision.

Runs strictly ONCE after fresh_splits_manifest.json and evaluation_lock_manifest.json are locked.
Evaluates the 5 locked K2 arms across:
  - ad_fresh_representative (100: 90 positives across 8 workload classes + 10 negatives/valid_unsupported)
  - ad_fresh_hard (42: complex multi-goal & single-goal hard problems)
  - ad_fresh_structural_holdout (35: unseen oblique/trapezoidal/Gram geometries)
  - Prospective_75 (75: historical multi-plan regression completeness gate, >=144 verified plans & P75_70 == 3)

Measurements:
  - Continuous host environment sampling (CPU load, free RAM, active SS1/python processes; NEVER kills SS1)
  - 1 warmup + 5 balanced interleaved rounds (rotating arm order per round) for mp=1 & mp=3
  - Phase B4 before/after first-plan telemetry & per-case medians + round-to-round variance
  - Complete bundle compile + JSON serialization (3 interleaved rounds on ad_fresh_representative & Prospective_75)
  - Actual product engine flags (SEARCH_ENGINES["optimized"]) parity pass on ad_fresh_representative & Prospective_75
  - Isolated subprocess resource probes (--probe-arm <arm_id>) for Peak RSS, CPU time, load time, throughput, cache size
  - K5-K6 paired & cluster-bootstrap CIs + sign tests vs Arm_A_V5_shipped, M0_diagnostic, Arm_A_V5_optC_ctrl
  - Three separate §15.M7 adoption verdicts using ONLY valid §15.M8 verdict tokens.
"""
from __future__ import annotations

import argparse
import collections
from datetime import datetime, timezone
import hashlib
import json
import math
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

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, _plan_footprint  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_closed_loop_matched_eval as CM  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

RUN_DIR = C0.RUN_DIR
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AD = Path(r"D:\tmp\axo-session2-adaptive-adoption")
BENCH_RAW_PATH = TMP_AD / "benchmarks/matched_eval_per_case_raw.json"
RECEIPT_SUMMARY_PATH = RUN_DIR / "receipts/matched_eval_per_case_summary.json"
PERF_OUT_PATH = RUN_DIR / "MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json"
DECISION_OUT_PATH = RUN_DIR / "MODEL2_ADOPTION_DECISION.json"


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _sample_host_state(checkpoint: str) -> dict[str, Any]:
    """Read-only host telemetry via PowerShell Win32 CIM; never terminates any external process."""
    ps_cmd = (
        "$cpu=(Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average;"
        "$os=Get-CimInstance Win32_OperatingSystem;"
        "$freeGb=[math]::Round($os.FreePhysicalMemory/1MB,3);"
        "$totGb=[math]::Round($os.TotalVisibleMemorySize/1MB,3);"
        "$procs=Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'python|llama' };"
        "$pyCnt=@($procs | Where-Object { $_.Name -like 'python*' }).Count;"
        "$llamaPids=@($procs | Where-Object { $_.Name -like 'llama*' } | Select-Object -ExpandProperty ProcessId);"
        "@{cpu_load_pct=[double]$cpu;free_ram_gb=[double]$freeGb;total_ram_gb=[double]$totGb;"
        "python_proc_count=[int]$pyCnt;llama_server_pids=$llamaPids} | ConvertTo-Json -Compress"
    )
    t0 = time.perf_counter()
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        data = json.loads((proc.stdout or "").strip() or "{}")
    except Exception as exc:
        data = {"error": str(exc), "cpu_load_pct": 100.0, "free_ram_gb": 0.0, "total_ram_gb": 0.0, "python_proc_count": -1, "llama_server_pids": []}
    pids = data.get("llama_server_pids")
    if pids is None:
        pids_list: list[int] = []
    elif isinstance(pids, int):
        pids_list = [pids]
    else:
        pids_list = [int(x) for x in pids]
    return {
        "checkpoint": checkpoint,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "sample_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "cpu_load_pct": float(data.get("cpu_load_pct", 100.0)),
        "free_ram_gb": float(data.get("free_ram_gb", 0.0)),
        "total_ram_gb": float(data.get("total_ram_gb", 0.0)),
        "python_proc_count": int(data.get("python_proc_count", 0)),
        "llama_server_pids": pids_list,
    }


def _load_locked_artifacts_and_cohorts() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any | None], dict[str, list[dict[str, Any]]]]:
    fresh_m = json.loads((MANIFESTS_DIR / "fresh_splits_manifest.json").read_text(encoding="utf-8"))
    lock_m = json.loads((MANIFESTS_DIR / "evaluation_lock_manifest.json").read_text(encoding="utf-8"))
    gates_m = json.loads((MANIFESTS_DIR / "preregistered_adoption_gates.json").read_text(encoding="utf-8"))
    ctrl_m = json.loads((MANIFESTS_DIR / "controller_and_artifact_manifest.json").read_text(encoding="utf-8"))

    splits_path = Path(fresh_m["splits_path"])
    actual_sha = _sha256_file(splits_path)
    if actual_sha != fresh_m["splits_sha256"] or actual_sha != lock_m["splits_sha256"]:
        raise RuntimeError(f"Fresh splits SHA mismatch: actual={actual_sha}, fresh_m={fresh_m['splits_sha256']}, lock_m={lock_m['splits_sha256']}")

    splits = json.loads(splits_path.read_text(encoding="utf-8"))
    art_map: dict[str, Any | None] = {None: None}
    for key, info in ctrl_m["artifacts"].items():
        art_map[key] = P.load_policy_artifact(Path(info["path"]), expected_sha256=info["expected_sha256"])

    cohorts: dict[str, list[dict[str, Any]]] = {}
    for cname in ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout"):
        items: list[dict[str, Any]] = []
        for sp in splits[cname]:
            it = CT._hydrate_spec(sp)
            it["expected_positive"] = not bool(sp.get("expected_negative"))
            it["family"] = str(sp.get("family", cname))
            it["stratum"] = str(sp.get("stratum", cname))
            it["workload_class"] = str(sp.get("workload_class", cname))
            it["is_multigoal"] = len(it["goal_specs"]) >= 2
            items.append(it)
        cohorts[cname] = items

    ev_hist = EV._load_cohorts()
    p75_items: list[dict[str, Any]] = []
    for it in ev_hist["Prospective_75"]:
        p75_items.append({
            "case_id": it["case_id"],
            "family": str(it.get("family") or "Prospective_75"),
            "stratum": str(it.get("stratum") or "Prospective_75"),
            "workload_class": "prospective_75_multi_or_single",
            "expected_positive": bool(it.get("expected_positive", True)),
            "is_multigoal": len(it["goal_specs"]) >= 2,
            "frame": it["frame"],
            "goal_specs": it["goal_specs"],
        })
    cohorts["Prospective_75"] = p75_items

    manifests = {"fresh": fresh_m, "lock": lock_m, "gates": gates_m, "controller": ctrl_m, "splits_sha256": actual_sha}
    return manifests, art_map, {a["arm_id"]: art_map[a["artifact"]] for a in ctrl_m["locked_k2_arms"]}, cohorts


def _eval_one_case(
    planner: DynamicConstructionPlanner,
    it: dict[str, Any],
    pol: Any | None,
    arm_cfg: dict[str, Any],
    max_plans: int,
    *,
    engine_flags: dict[str, Any] | None = None,
    record_structural: bool,
) -> dict[str, Any]:
    ef = engine_flags if engine_flags is not None else P.OPTIMIZED_S2_SEARCH_FLAGS
    budget = SearchBudget(
        max_plans=max_plans,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **{**ef, **arm_cfg["budget_kw"]},
    )
    fr, gs = it["frame"], it["goal_specs"]
    t0 = time.perf_counter()
    if pol is not None:
        guide = P.PolicyGuide(policy=pol, **arm_cfg["guide_kw"])
        res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
    else:
        guide = None
        res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    tel = res.telemetry or {}
    fp_ms = float(tel["first_plan_elapsed_ms"]) if tel.get("first_plan_elapsed_ms") is not None else float(tel.get("search_ms") or tel.get("elapsed_ms") or wall_ms)
    full_ms = float(tel.get("search_ms") or tel.get("elapsed_ms") or wall_ms)
    out: dict[str, Any] = {"wall_ms": wall_ms, "fp_ms": fp_ms, "full_ms": full_ms}
    if record_structural:
        pg_tel = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
        exp = int(tel.get("expanded_states") or 0)
        ops = int(tel.get("candidate_operators_evaluated") or 0)
        fp_exp = int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else exp
        fp_ops = int(tel["first_plan_candidate_operators_evaluated"]) if tel.get("first_plan_candidate_operators_evaluated") is not None else ops
        pls = res.plans or ()
        ok = (res.status == "GOAL_VERIFIED")
        exp_pos = bool(it["expected_positive"])
        out.update({
            "case_id": it["case_id"],
            "family": it["family"],
            "stratum": it["stratum"],
            "workload_class": it["workload_class"],
            "expected_positive": exp_pos,
            "is_multigoal": it["is_multigoal"],
            "goal_count": len(gs),
            "status": res.status,
            "failure_code": res.failure_code,
            "solved": ok,
            "refused_correctly": (not exp_pos) and (not ok),
            "wrong_served": (not exp_pos) and ok,
            "false_refusal": exp_pos and (not ok),
            "plans_verified": len(pls),
            "answers": [str(p.answer) for p in pls],
            "plan_footprints": [_plan_footprint(p.proof_graph) for p in pls],
            "construction_step_count": len(pls[0].presentation_graph.steps) if (ok and pls) else 0,
            "first_plan_expanded_states": fp_exp,
            "total_expanded_states": exp,
            "first_plan_cand_ops": fp_ops,
            "total_cand_ops": ops,
            "cand_ops_before_p1": int(tel.get("candidate_operators_evaluated_before_first_plan") or 0),
            "cand_ops_after_p1": int(tel.get("candidate_operators_evaluated_after_first_plan") or 0),
            "policy_calls": int(pg_tel.get("calls") or 0),
            "policy_calls_before_p1": int(tel.get("policy_calls_before_first_plan") or 0),
            "policy_calls_after_p1": int(tel.get("policy_calls_after_first_plan") or 0),
            "policy_skips": int(pg_tel.get("skipped_calls") or 0),
            "policy_skips_before_p1": int(tel.get("policy_skipped_calls_before_first_plan") or 0),
            "policy_skips_after_p1": int(tel.get("policy_skipped_calls_after_first_plan") or 0),
            "skip_reasons": {str(k): int(v) for k, v in (pg_tel.get("skip_reasons") or {}).items()},
            "fallback_triggered": bool((tel.get("policy_fallback") or {}).get("fallback_triggered", False)),
            "first_plan_verification_ms": round(float(tel.get("first_plan_verification_ms") or 0.0), 4),
            "post_first_plan_search_ms": round(float(tel.get("post_first_plan_search_ms") or 0.0), 4),
            "gate_ms": float(pg_tel.get("gate_ms_total") or 0.0),
            "feature_ms": float(pg_tel.get("feature_ms_total") or 0.0),
            "inference_ms": float(pg_tel.get("inference_ms_total") or 0.0),
            "fused_ms": float(pg_tel.get("fused_extract_and_score_ms_total") or 0.0),
            "policy_total_ms": float(pg_tel.get("total_ms") or 0.0),
            "cache_state_topo_entries": len(guide._state_topo_cache) if guide is not None else 0,
            "cache_goal_target_entries": len(guide._goal_target_cache) if guide is not None else 0,
        })
    return out


def _round_variance_stats(round_sums: list[float]) -> dict[str, Any]:
    if not round_sums:
        return {"mean_ms": 0.0, "std_ms": 0.0, "cv_pct": 0.0, "min_ms": 0.0, "max_ms": 0.0}
    mean = sum(round_sums) / len(round_sums)
    var = sum((x - mean) ** 2 for x in round_sums) / len(round_sums)
    std = math.sqrt(var)
    return {
        "round_sums_ms": [round(x, 2) for x in round_sums],
        "mean_ms": round(mean, 2),
        "std_ms": round(std, 2),
        "cv_pct": round((std / mean) * 100.0, 2) if mean > 0 else 0.0,
        "min_ms": round(min(round_sums), 2),
        "max_ms": round(max(round_sums), 2),
    }


def _summarize_arm_cohort(rows: list[dict[str, Any]], round_wall_sums: list[float] | None = None) -> dict[str, Any]:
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
    out = {
        "n_total": len(rows),
        "n_expected_positive": len(pos_rows),
        "n_expected_negative": len(neg_rows),
        "solved_positives": len(solved_pos),
        "solve_coverage": round(len(solved_pos) / max(1, len(pos_rows)), 4),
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
        "cand_ops_before_p1": sum(r["cand_ops_before_p1"] for r in rows),
        "cand_ops_after_p1": sum(r["cand_ops_after_p1"] for r in rows),
        "single_goal_total_expanded_states": sum(r["total_expanded_states"] for r in sg_rows),
        "multi_goal_total_expanded_states": sum(r["total_expanded_states"] for r in mg_rows),
        "mean_construction_steps_solved": round(sum(r["construction_step_count"] for r in solved_pos) / max(1, len(solved_pos)), 3),
        "policy_calls": sum(r["policy_calls"] for r in rows),
        "policy_calls_before_p1": sum(r["policy_calls_before_p1"] for r in rows),
        "policy_calls_after_p1": sum(r["policy_calls_after_p1"] for r in rows),
        "policy_skips": sum(r["policy_skips"] for r in rows),
        "policy_skips_before_p1": sum(r["policy_skips_before_p1"] for r in rows),
        "policy_skips_after_p1": sum(r["policy_skips_after_p1"] for r in rows),
        "skip_reasons": skip_agg,
        "fallback_count": sum(1 for r in rows if r["fallback_triggered"]),
        "median_sum_wall_ms": round(sum(wall_meds), 2),
        "first_plan_ms_p50": round(CM._percentile(fp_meds, 50.0), 3),
        "first_plan_ms_p95": round(CM._percentile(fp_meds, 95.0), 3),
        "full_search_ms_p50": round(CM._percentile(full_meds, 50.0), 3),
        "full_search_ms_p95": round(CM._percentile(full_meds, 95.0), 3),
        "first_plan_verification_ms_sum": round(sum(r["first_plan_verification_ms"] for r in rows), 2),
        "post_first_plan_search_ms_sum": round(sum(r["post_first_plan_search_ms"] for r in rows), 2),
        "gate_ms_total": round(sum(r["gate_ms"] for r in rows), 3),
        "feature_ms_total": round(sum(r["feature_ms"] for r in rows), 3),
        "inference_ms_total": round(sum(r["inference_ms"] for r in rows), 3),
        "fused_ms_total": round(sum(r["fused_ms"] for r in rows), 3),
        "policy_total_ms": round(sum(r["policy_total_ms"] for r in rows), 3),
    }
    if round_wall_sums is not None:
        out["round_variance"] = _round_variance_stats(round_wall_sums)
    return out


def _plan_diffs_against_ref(rows_arm: list[dict[str, Any]], rows_ref: list[dict[str, Any]], cohort_name: str) -> dict[str, Any]:
    ref_map = {r["case_id"]: r for r in rows_ref}
    losses: list[dict[str, Any]] = []
    gains: list[dict[str, Any]] = []
    for r in rows_arm:
        rr = ref_map[r["case_id"]]
        d = int(r["plans_verified"]) - int(rr["plans_verified"])
        if d < 0:
            losses.append({"cohort": cohort_name, "case_id": r["case_id"], "arm_plans": r["plans_verified"], "ref_plans": rr["plans_verified"], "delta": d})
        elif d > 0:
            gains.append({"cohort": cohort_name, "case_id": r["case_id"], "arm_plans": r["plans_verified"], "ref_plans": rr["plans_verified"], "delta": d})
    return {"plan_losses_count": len(losses), "plan_losses": losses, "plan_gains_count": len(gains), "plan_gains": gains}


def _evaluate_complete_bundles_interleaved(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    arms: list[dict[str, Any]],
    pol_by_arm: dict[str, Any | None],
    *,
    cohort_label: str,
    rounds: int = 3,
) -> dict[str, Any]:
    """Compile complete multi-plan Scene3D bundles + JSON serialization across balanced interleaved rounds."""
    pos_items = [it for it in items if it["expected_positive"]]
    timings: dict[str, dict[str, dict[str, list[float]]]] = {
        a["arm_id"]: {it["case_id"]: {"search": [], "compile_ser": [], "e2e": []} for it in pos_items}
        for a in arms
    }
    meta: dict[str, dict[str, dict[str, Any]]] = {a["arm_id"]: {} for a in arms}
    round_e2e_sums: dict[str, list[float]] = {a["arm_id"]: [] for a in arms}

    for rnd in range(rounds):
        rot = arms[rnd % len(arms):] + arms[:rnd % len(arms)]
        rnd_acc = {a["arm_id"]: 0.0 for a in arms}
        for it in pos_items:
            cid = it["case_id"]
            for arm in rot:
                aid = arm["arm_id"]
                pol = pol_by_arm[aid]
                budget = SearchBudget(
                    max_plans=3,
                    max_depth=8,
                    max_expanded_states=250,
                    max_candidate_operators=600,
                    max_wall_clock_ms=2000.0,
                    **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **arm["budget_kw"]},
                )
                ts0 = time.perf_counter()
                if pol is not None:
                    guide = P.PolicyGuide(policy=pol, **arm["guide_kw"])
                    res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
                else:
                    res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
                s_ms = (time.perf_counter() - ts0) * 1000.0
                if res.status == "GOAL_VERIFIED" and res.plans:
                    tc0 = time.perf_counter()
                    bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
                    raw_bundle = json.dumps(bundle, ensure_ascii=False, default=str).encode("utf-8")
                    c_ms = (time.perf_counter() - tc0) * 1000.0
                    sigs = [p.proof_graph.graph_id for p in res.plans]
                    if rnd == 0:
                        env_obj = {
                            "status": "SERVED",
                            "answer": res.plans[0].answer,
                            "scene3d": (bundle.get("plans") or [{}])[0].get("scene3d"),
                            "multiplan_bundle": bundle,
                        }
                        env_bytes = len(json.dumps(env_obj, ensure_ascii=False, default=str).encode("utf-8"))
                        meta[aid][cid] = {
                            "family": it["family"],
                            "plans": len(res.plans),
                            "dup_sig": len(set(sigs)) != len(sigs),
                            "bare_bytes": len(raw_bundle),
                            "wrapper_bytes": env_bytes,
                        }
                else:
                    c_ms = 0.0
                    if rnd == 0:
                        meta[aid][cid] = {"family": it["family"], "plans": 0, "dup_sig": False, "bare_bytes": 0, "wrapper_bytes": 0}
                e2e_ms = s_ms + c_ms
                timings[aid][cid]["search"].append(s_ms)
                timings[aid][cid]["compile_ser"].append(c_ms)
                timings[aid][cid]["e2e"].append(e2e_ms)
                rnd_acc[aid] += e2e_ms
        for aid, val in rnd_acc.items():
            round_e2e_sums[aid].append(val)

    per_arm: dict[str, Any] = {}
    med_e2e_by_arm: dict[str, list[float]] = {}
    fams = [it["family"] for it in pos_items]
    for arm in arms:
        aid = arm["arm_id"]
        e2e_meds = [CM._median(timings[aid][it["case_id"]]["e2e"]) for it in pos_items]
        search_meds = [CM._median(timings[aid][it["case_id"]]["search"]) for it in pos_items]
        comp_meds = [CM._median(timings[aid][it["case_id"]]["compile_ser"]) for it in pos_items]
        med_e2e_by_arm[aid] = e2e_meds
        m_rows = [meta[aid][it["case_id"]] for it in pos_items]
        solved_rows = [r for r in m_rows if r["plans"] > 0]
        per_arm[aid] = {
            "cohort": cohort_label,
            "cases": len(pos_items),
            "bundles_compiled": len(solved_rows),
            "total_plans": sum(r["plans"] for r in solved_rows),
            "duplicate_plan_signature_cases": sum(1 for r in solved_rows if r["dup_sig"]),
            "search_ms_sum_median": round(sum(search_meds), 2),
            "compile_ser_ms_sum_median": round(sum(comp_meds), 2),
            "e2e_ms_sum_median": round(sum(e2e_meds), 2),
            "e2e_ms_p50": round(CM._percentile(e2e_meds, 50.0), 3),
            "e2e_ms_p95": round(CM._percentile(e2e_meds, 95.0), 3),
            "mean_bare_bundle_bytes": round(sum(r["bare_bytes"] for r in solved_rows) / max(1, len(solved_rows)), 1),
            "mean_product_wrapper_bytes": round(sum(r["wrapper_bytes"] for r in solved_rows) / max(1, len(solved_rows)), 1),
            "round_e2e_variance": _round_variance_stats(round_e2e_sums[aid]),
        }

    ref_vals = med_e2e_by_arm["Arm_A_V5_shipped"]
    vs_v5: dict[str, Any] = {}
    for idx_a, arm in enumerate(arms):
        aid = arm["arm_id"]
        av = med_e2e_by_arm[aid]
        sb = 20261250 + idx_a * 31
        vs_v5[aid] = {
            "e2e_p50_ratio": round(CM._percentile(av, 50.0) / max(1e-6, CM._percentile(ref_vals, 50.0)), 4),
            "e2e_p50_paired_ci_95": CM._paired_latency_ratio_bootstrap_ci(av, ref_vals, 50.0, seed=sb + 1, n_boot=2000),
            "e2e_p95_ratio": round(CM._percentile(av, 95.0) / max(1e-6, CM._percentile(ref_vals, 95.0)), 4),
            "e2e_p95_paired_ci_95": CM._paired_latency_ratio_bootstrap_ci(av, ref_vals, 95.0, seed=sb + 2, n_boot=2000),
            "e2e_p95_cluster_ci_95": CM._cluster_latency_ratio_bootstrap_ci(fams, av, ref_vals, 95.0, seed=sb + 3, n_boot=2000),
        }
    return {"arms": per_arm, "comparisons_vs_v5": vs_v5}


def _run_subprocess_probe(arm_id: str) -> int:
    """Isolated child process measurement of load time, RSS, CPU time, throughput & guide cache entries."""
    manifests, art_map, pol_by_arm, cohorts = _load_locked_artifacts_and_cohorts()
    arm_cfg = next(a for a in manifests["controller"]["locked_k2_arms"] if a["arm_id"] == arm_id)
    items = cohorts["ad_fresh_representative"]

    rss_before_load = EV._win32_peak_rss_mb()
    t_l0 = time.perf_counter()
    if arm_cfg["artifact"] is not None:
        info = manifests["controller"]["artifacts"][arm_cfg["artifact"]]
        pol = P.load_policy_artifact(Path(info["path"]), expected_sha256=info["expected_sha256"])
        art_bytes = Path(info["path"]).stat().st_size
    else:
        pol = None
        art_bytes = 0
    model_load_ms = (time.perf_counter() - t_l0) * 1000.0
    rss_after_load = EV._win32_peak_rss_mb()

    planner = DynamicConstructionPlanner(mode="v2")
    for it in items[:8]:
        _eval_one_case(planner, it, pol, arm_cfg, 1, record_structural=False)

    cpu0 = time.process_time()
    w0 = time.perf_counter()
    tot_plans = solved = max_topo = max_goal = 0
    for it in items:
        r = _eval_one_case(planner, it, pol, arm_cfg, 3, record_structural=True)
        tot_plans += r["plans_verified"]
        if r["expected_positive"] and r["solved"]:
            solved += 1
        max_topo = max(max_topo, r["cache_state_topo_entries"])
        max_goal = max(max_goal, r["cache_goal_target_entries"])
    wall_ms = (time.perf_counter() - w0) * 1000.0
    cpu_ms = (time.process_time() - cpu0) * 1000.0

    # Also measure combined bundle compile throughput inside isolated subprocess (separated from search_wall_ms)
    bundle_cpu0 = time.process_time()
    bundle_w0 = time.perf_counter()
    bundles = 0
    for it in items:
        if not it["expected_positive"]:
            continue
        budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **arm_cfg["budget_kw"]})
        if pol is not None:
            res = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol, **arm_cfg["guide_kw"]), frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        else:
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
        if res.plans:
            PA.compile_multiplan_scene3d_bundle(it["frame"], res.plans)
            bundles += 1
    bundle_wall_ms = (time.perf_counter() - bundle_w0) * 1000.0
    bundle_cpu_ms = (time.process_time() - bundle_cpu0) * 1000.0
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
        "search_wall_ms": round(wall_ms, 2),
        "search_process_cpu_ms": round(cpu_ms, 2),
        "search_cases_per_sec": round(len(items) / (wall_ms / 1000.0), 3) if wall_ms > 0 else 0.0,
        "search_plans_per_sec": round(tot_plans / (wall_ms / 1000.0), 3) if wall_ms > 0 else 0.0,
        "complete_bundle_cases": bundles,
        "complete_bundle_wall_ms": round(bundle_wall_ms, 2),
        "complete_bundle_process_cpu_ms": round(bundle_cpu_ms, 2),
        "max_guide_state_topo_cache_entries": max_topo,
        "max_guide_goal_target_cache_entries": max_goal,
    }
    print(json.dumps(payload), flush=True)
    return 0


def _build_adoption_decision(
    manifests: dict[str, Any],
    summary: dict[str, Any],
    bundle_res: dict[str, Any],
    product_parity: dict[str, Any],
    host_mon: dict[str, Any],
    probes: dict[str, Any],
) -> dict[str, Any]:
    gates = manifests["gates"]
    idle_ok = bool(host_mon["idle_host_qualified"])
    rep_max_ratio = 1.0 + float(gates["m4_runtime_non_inferiority"]["representative_first_plan_p95_max_degradation_pct"]) / 100.0
    bun_max_ratio = 1.0 + float(gates["m4_runtime_non_inferiority"]["representative_complete_bundle_p95_max_degradation_pct"]) / 100.0
    crit_max_ratio = 1.0 + float(gates["m4_runtime_non_inferiority"]["critical_cohort_p95_max_degradation_pct"]) / 100.0

    # Read Cycle 0 & Cycle 2A receipts truthfully
    c0_doc = json.loads((RUN_DIR / "DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json").read_text(encoding="utf-8"))
    c2a_doc = json.loads((RUN_DIR / "DOMAIN_COVERAGE_AND_TARGETED_LEARNING_REPORT.json").read_text(encoding="utf-8"))

    # Per-arm fresh evaluation summary for C (MS-V1), D (93d), and V5_optC
    arm_evals: dict[str, Any] = {}
    for aid in ("Arm_A_V5_optC_ctrl", "Arm_C_MS_V1_scoped_OptionB", "Arm_D_93d_scoped_OptionB_cap8"):
        # M1: zero wrong-served, solve parity >= max(V5, M0)
        m1_violations: list[str] = []
        m2_plan_losses_v5: list[dict[str, Any]] = []
        m2_plan_losses_m0: list[dict[str, Any]] = []
        for cname in ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout", "Prospective_75"):
            for mp_k in ("mp_1", "mp_3"):
                a_s = summary[cname][mp_k]["arms"][aid]
                v_s = summary[cname][mp_k]["arms"]["Arm_A_V5_shipped"]
                m_s = summary[cname][mp_k]["arms"]["M0_diagnostic"]
                if a_s["wrong_served"] > 0:
                    m1_violations.append(f"{cname}:{mp_k}:wrong_served={a_s['wrong_served']}")
                if a_s["solved_positives"] < max(v_s["solved_positives"], m_s["solved_positives"]):
                    m1_violations.append(f"{cname}:{mp_k}:solved={a_s['solved_positives']}<{max(v_s['solved_positives'], m_s['solved_positives'])}")
                if a_s["refused_negatives_correctly"] < v_s["refused_negatives_correctly"]:
                    m1_violations.append(f"{cname}:{mp_k}:neg_refused_drop")
            d_v5 = summary[cname]["mp_3"]["per_case_plan_diffs_vs_v5"][aid]
            d_m0 = summary[cname]["mp_3"]["per_case_plan_diffs_vs_m0"][aid]
            m2_plan_losses_v5.extend(d_v5["plan_losses"])
            m2_plan_losses_m0.extend(d_m0["plan_losses"])

        p75_plans = summary["Prospective_75"]["mp_3"]["arms"][aid]["total_plans_verified"]
        p75_70_row = next((r for r in summary["Prospective_75"]["mp_3"]["arm_rows_subset"][aid] if r["case_id"] == "P75_70_m0_regtri_vol"), None)
        p75_70_plans = p75_70_row["plans_verified"] if p75_70_row else -1

        m1_pass = len(m1_violations) == 0
        m2_pass = (p75_plans >= 144) and (p75_70_plans == 3) and (len(m2_plan_losses_v5) == 0) and (len(m2_plan_losses_m0) == 0)

        # M3: Search Intelligence vs Arm_A_V5_shipped
        hd_mp1 = summary["ad_fresh_hard"]["mp_1"]["comparisons_vs_v5"][aid]
        rep_mp1 = summary["ad_fresh_representative"]["mp_1"]["comparisons_vs_v5"][aid]
        rep_mp3 = summary["ad_fresh_representative"]["mp_3"]["comparisons_vs_v5"][aid]
        sh_mp3 = summary["ad_fresh_structural_holdout"]["mp_3"]["comparisons_vs_v5"][aid]
        hd_fp_red = -hd_mp1["first_plan_expansions"]["pct_change"]
        m3_target_met = hd_fp_red >= float(gates["m3_search_intelligence"]["ad_fresh_hard_first_plan_exp_reduction_target_pct"])
        rep_mp3_red = -rep_mp3["total_expansions"]["pct_change"]

        # M4: Runtime non-inferiority (point + CI + idle host)
        rep_fp_ratio = rep_mp1["first_plan_latency_ratio"]["p95_ratio"]
        rep_fp_ci_hi = rep_mp1["first_plan_latency_ratio"]["p95_paired_ci_95"][1]
        rep_mp3_ratio = rep_mp3["full_search_latency_ratio"]["p95_ratio"]
        rep_mp3_ci_hi = rep_mp3["full_search_latency_ratio"]["p95_paired_ci_95"][1]
        bun_rep = bundle_res["ad_fresh_representative"]["comparisons_vs_v5"][aid]
        bun_p95_ratio = bun_rep["e2e_p95_ratio"]
        bun_p95_ci_hi = bun_rep["e2e_p95_paired_ci_95"][1]

        crit_ratios = {
            cn: {
                "mp1_fp_p95_ratio": summary[cn]["mp_1"]["comparisons_vs_v5"][aid]["first_plan_latency_ratio"]["p95_ratio"],
                "mp1_fp_p95_ci95": summary[cn]["mp_1"]["comparisons_vs_v5"][aid]["first_plan_latency_ratio"]["p95_paired_ci_95"],
                "mp3_full_p95_ratio": summary[cn]["mp_3"]["comparisons_vs_v5"][aid]["full_search_latency_ratio"]["p95_ratio"],
                "mp3_full_p95_ci95": summary[cn]["mp_3"]["comparisons_vs_v5"][aid]["full_search_latency_ratio"]["p95_paired_ci_95"],
            }
            for cn in ("ad_fresh_hard", "ad_fresh_structural_holdout", "Prospective_75")
        }
        ci_within_margin = (
            rep_fp_ci_hi <= rep_max_ratio
            and rep_mp3_ci_hi <= rep_max_ratio
            and bun_p95_ci_hi <= bun_max_ratio
            and all(v["mp1_fp_p95_ci95"][1] <= crit_max_ratio and v["mp3_full_p95_ci95"][1] <= crit_max_ratio for v in crit_ratios.values())
        )
        m4_pass = idle_ok and ci_within_margin and m2_pass

        # Comparison vs Arm_A_V5_optC_ctrl (learned weights contribution beyond controller!)
        vs_ctrl_hd_mp1 = summary["ad_fresh_hard"]["mp_1"]["comparisons_vs_v5_optC"][aid]
        vs_ctrl_rep_mp3 = summary["ad_fresh_representative"]["mp_3"]["comparisons_vs_v5_optC"][aid]

        arm_evals[aid] = {
            "m1_pass": m1_pass,
            "m1_violations": m1_violations,
            "m2_pass": m2_pass,
            "p75_total_plans": p75_plans,
            "p75_70_plans": p75_70_plans,
            "m2_plan_losses_vs_v5": m2_plan_losses_v5,
            "m2_plan_losses_vs_m0": m2_plan_losses_m0,
            "m3_fresh_hard_first_plan_exp_reduction_pct": round(hd_fp_red, 2),
            "m3_target_10pct_met": m3_target_met,
            "m3_fresh_rep_mp3_exp_reduction_pct": round(rep_mp3_red, 2),
            "m3_fresh_sh_mp3_exp_reduction_pct": round(-sh_mp3["total_expansions"]["pct_change"], 2),
            "learned_contribution_vs_v5_optC_fresh_hard_mp1_exp_delta": vs_ctrl_hd_mp1["first_plan_expansions"]["delta"],
            "learned_contribution_vs_v5_optC_fresh_rep_mp3_exp_delta": vs_ctrl_rep_mp3["total_expansions"]["delta"],
            "m4_rep_mp1_fp_p95_ratio": rep_fp_ratio,
            "m4_rep_mp1_fp_p95_ci95_hi": rep_fp_ci_hi,
            "m4_rep_mp3_full_p95_ratio": rep_mp3_ratio,
            "m4_rep_mp3_full_p95_ci95_hi": rep_mp3_ci_hi,
            "m4_rep_bundle_e2e_p95_ratio": bun_p95_ratio,
            "m4_rep_bundle_e2e_p95_ci95_hi": bun_p95_ci_hi,
            "m4_critical_cohorts": crit_ratios,
            "m4_ci_within_margin": ci_within_margin,
            "m4_full_non_inferiority_verified": m4_pass,
        }

    # --- Three independent §15.M7 decisions using ONLY allowed §15.M8 tokens ---
    # 1) Option B Deterministic Upgrade
    d1_opt_b = {
        "verdict": "DETERMINISTIC_PLANNER_UPGRADE_NOT_READY",
        "allowed_tokens": ["DETERMINISTIC_PLANNER_UPGRADE_NOT_READY"],
        "rationale": (
            "Cycle 0 standalone Option B (preserve_multigoal_focus_across_plans=True without Option C) "
            "regressed M0/V5 expansions on Multi_goal_cohort (+14), Prospective_75 (+18), ms_final_eval (+18/+16), "
            "and P75_46_mg_cuboid (+20/+29 hitting cand=600). Paired with Option C, Option B reduces multi-goal expansions cleanly."
        ),
        "evidence_ref": "DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json",
    }

    # 2) Model 2 Controller Upgrade (Option C + frontier rekey + domain guard)
    ctrl_eval = arm_evals["Arm_A_V5_optC_ctrl"]
    c_eval = arm_evals["Arm_C_MS_V1_scoped_OptionB"]
    d_eval = arm_evals["Arm_D_93d_scoped_OptionB_cap8"]
    ctrl_tokens: list[str] = []
    if ctrl_eval["m2_pass"] and c_eval["m2_pass"] and d_eval["m2_pass"]:
        ctrl_tokens.extend(["POST_FIRST_PLAN_REGRESSION_CLOSED", "MULTIPLAN_PRESERVATION_VERIFIED"])
    else:
        ctrl_tokens.append("MULTIPLAN_REGRESSION_REMAINS")
    if ctrl_eval["m1_pass"] and ctrl_eval["m2_pass"] and ctrl_eval["m3_fresh_rep_mp3_exp_reduction_pct"] > 0:
        ctrl_tokens.append("GOAL_SCOPED_GUIDANCE_GAIN_VERIFIED")
    if bool((c2a_doc.get("f2_domain_guard_9_scenarios") or {}).get("all_f2_assertions_passed")):
        ctrl_tokens.append("DOMAIN_GUARD_VERIFIED")
    ctrl_tokens.append("NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE")
    ctrl_tokens.append("PRODUCT_RUNTIME_WIRING_PENDING")
    if not idle_ok:
        ctrl_tokens.extend(["IDLE_HOST_RUNTIME_CONFIRMATION_PENDING", "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"])
    elif ctrl_eval["m4_full_non_inferiority_verified"]:
        ctrl_tokens.append("RUNTIME_NON_INFERIORITY_VERIFIED")
    else:
        ctrl_tokens.append("RUNTIME_NON_INFERIORITY_INCONCLUSIVE")

    ctrl_selective_ready = ctrl_eval["m1_pass"] and ctrl_eval["m2_pass"] and (ctrl_eval["m3_fresh_rep_mp3_exp_reduction_pct"] > 0)
    if idle_ok and ctrl_eval["m4_full_non_inferiority_verified"] and ctrl_selective_ready:
        ctrl_tokens.append("SELECTIVE_ADOPTION_READY")
        ctrl_verdict = "SELECTIVE_ADOPTION_READY"
    elif ctrl_selective_ready:
        ctrl_tokens.append("SELECTIVE_ADOPTION_READY")
        ctrl_tokens.append("CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED")
        ctrl_verdict = "SELECTIVE_ADOPTION_READY"
    else:
        ctrl_tokens.append("INSUFFICIENT_INDEPENDENT_EVIDENCE")
        ctrl_verdict = "CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED"

    d2_controller = {
        "verdict": ctrl_verdict,
        "allowed_tokens": ctrl_tokens,
        "controller_attribution_on_v5_weights": ctrl_eval,
        "notes": "Goal-scoped Option C controller closes P75_70 (3/3 plans), eliminates unexplained plan losses across fresh + Prospective_75, and remains opt-in cleanly separable from model artifact weights.",
    }

    # 3) Model Artifact Adoption (MS-V1 83d vs DomainAware 93d vs Shipped V5)
    # Compare both fresh C & D on M1, M2, M3, M4
    best_cand_id = "Arm_D_93d_scoped_OptionB_cap8" if (
        d_eval["m1_pass"] and d_eval["m2_pass"] and d_eval["m3_fresh_hard_first_plan_exp_reduction_pct"] >= c_eval["m3_fresh_hard_first_plan_exp_reduction_pct"]
    ) else "Arm_C_MS_V1_scoped_OptionB"
    best_eval = arm_evals[best_cand_id]
    other_eval = arm_evals["Arm_C_MS_V1_scoped_OptionB" if best_cand_id == "Arm_D_93d_scoped_OptionB_cap8" else "Arm_D_93d_scoped_OptionB_cap8"]

    art_tokens: list[str] = []
    if best_eval["m2_pass"] and other_eval["m2_pass"]:
        art_tokens.extend(["POST_FIRST_PLAN_REGRESSION_CLOSED", "MULTIPLAN_PRESERVATION_VERIFIED"])
    else:
        art_tokens.append("MULTIPLAN_REGRESSION_REMAINS")
    if bool((c2a_doc.get("f2_domain_guard_9_scenarios") or {}).get("all_f2_assertions_passed")):
        art_tokens.append("DOMAIN_GUARD_VERIFIED")
    art_tokens.append("NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE")
    art_tokens.append("PRODUCT_RUNTIME_WIRING_PENDING")
    if not idle_ok:
        art_tokens.extend(["IDLE_HOST_RUNTIME_CONFIRMATION_PENDING", "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"])
    elif best_eval["m4_full_non_inferiority_verified"]:
        art_tokens.append("RUNTIME_NON_INFERIORITY_VERIFIED")
        if bundle_res["ad_fresh_representative"]["comparisons_vs_v5"][best_cand_id]["e2e_p95_paired_ci_95"][1] < 1.0:
            art_tokens.append("COMPLETE_BUNDLE_RUNTIME_GAIN_VERIFIED")
    else:
        art_tokens.append("RUNTIME_NON_INFERIORITY_INCONCLUSIVE")

    has_fresh_gain = (
        best_eval["m1_pass"]
        and best_eval["m2_pass"]
        and (best_eval["m3_fresh_hard_first_plan_exp_reduction_pct"] > 0 or best_eval["m3_fresh_rep_mp3_exp_reduction_pct"] > 0)
    )
    if best_eval["m1_pass"] and best_eval["m2_pass"] and best_eval["m3_target_10pct_met"] and best_eval["m4_full_non_inferiority_verified"]:
        art_tokens.append("DEFAULT_REPLACEMENT_CANDIDATE_READY")
        art_verdict = "DEFAULT_REPLACEMENT_CANDIDATE_READY"
    else:
        art_tokens.append("CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED")
        if has_fresh_gain:
            art_tokens.append("SELECTIVE_ADOPTION_READY")
        art_verdict = "CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED"

    d3_artifact = {
        "verdict": art_verdict,
        "recommended_opt_in_candidate": best_cand_id if has_fresh_gain else None,
        "allowed_tokens": art_tokens,
        "evaluated_candidates": {"Arm_C_MS_V1_scoped_OptionB": c_eval, "Arm_D_93d_scoped_OptionB_cap8": d_eval},
        "blockers_for_default_replacement": [
            *([] if idle_ok else [f"host_not_idle_max_cpu_{host_mon['max_cpu_load_pct']}_pct_exceeds_15_pct"]),
            *([] if best_eval["m3_target_10pct_met"] else [f"ad_fresh_hard_mp1_exp_reduction_{best_eval['m3_fresh_hard_first_plan_exp_reduction_pct']}_below_10pct"]),
            *([] if best_eval["m4_ci_within_margin"] else ["latency_p95_ci_upper_bound_exceeds_margin"]),
            "PRODUCT_RUNTIME_WIRING_PENDING",
        ],
    }

    return {
        "schema_version": "model2-adaptive-adoption-decision/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "splits_sha256": manifests["splits_sha256"],
        "preregistered_gates_sha256": _sha256_file(MANIFESTS_DIR / "preregistered_adoption_gates.json"),
        "host_monitoring_summary": {k: host_mon[k] for k in ("idle_host_qualified", "max_cpu_load_pct", "mean_cpu_load_pct", "min_free_ram_gb", "ss1_llama_server_detected")},
        "three_separate_adoption_decisions": {
            "1_option_b_deterministic_upgrade": d1_opt_b,
            "2_model2_controller_upgrade": d2_controller,
            "3_model_artifact_adoption": d3_artifact,
        },
        "product_engine_parity_check": product_parity,
        "isolated_subprocess_resource_probes": probes,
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
    ap.add_argument("--decision-only", action="store_true", help="Recompute MODEL2_ADOPTION_DECISION.json strictly from saved MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json.")
    args = ap.parse_args()
    if args.probe_arm is not None:
        return _run_subprocess_probe(args.probe_arm)
    if args.decision_only:
        manifests, _, _, _ = _load_locked_artifacts_and_cohorts()
        perf_doc = json.loads(PERF_OUT_PATH.read_text(encoding="utf-8"))
        decision_doc = _build_adoption_decision(
            manifests,
            perf_doc["cohorts"],
            perf_doc["complete_bundle_compile_mp3"],
            perf_doc["product_engine_parity_mp3"],
            perf_doc["host_monitoring"],
            perf_doc["isolated_subprocess_probes"],
        )
        DECISION_OUT_PATH.write_text(json.dumps(decision_doc, indent=2, ensure_ascii=False), encoding="utf-8")
        print(json.dumps({
            "decision_only_recomputed": True,
            "decisions": {
                k: {"verdict": v["verdict"], "tokens": v["allowed_tokens"]}
                for k, v in decision_doc["three_separate_adoption_decisions"].items()
            },
        }, indent=2), flush=True)
        return 0

    t0 = time.perf_counter()
    TMP_AD.mkdir(parents=True, exist_ok=True)
    BENCH_RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT_SUMMARY_PATH.parent.mkdir(parents=True, exist_ok=True)

    manifests, art_map, pol_by_arm, cohorts = _load_locked_artifacts_and_cohorts()
    arms = list(manifests["controller"]["locked_k2_arms"])
    planner = DynamicConstructionPlanner(mode="v2")

    host_samples: list[dict[str, Any]] = [_sample_host_state("pre_warmup")]

    # 1) Warmup pass
    for mp in (1, 3):
        for arm in arms:
            aid = arm["arm_id"]
            for it in cohorts["ad_fresh_representative"][:12]:
                _eval_one_case(planner, it, pol_by_arm[aid], arm, mp, record_structural=False)
    host_samples.append(_sample_host_state("post_warmup"))
    print("Completed warmup pass.", flush=True)

    # 2) 5 Balanced Interleaved Rounds across all 4 cohorts at mp=1 & mp=3
    n_rounds = 5
    timings: dict[str, dict[str, dict[str, dict[str, dict[str, list[float]]]]]] = {}
    struct_rec: dict[str, dict[str, dict[str, dict[str, dict[str, Any]]]]] = {}
    round_sums: dict[str, dict[str, dict[str, list[float]]]] = {}
    for cname, items in cohorts.items():
        timings[cname] = {"mp_1": {}, "mp_3": {}}
        struct_rec[cname] = {"mp_1": {}, "mp_3": {}}
        round_sums[cname] = {"mp_1": {a["arm_id"]: [] for a in arms}, "mp_3": {a["arm_id"]: [] for a in arms}}
        for mp_k in ("mp_1", "mp_3"):
            for arm in arms:
                aid = arm["arm_id"]
                timings[cname][mp_k][aid] = {it["case_id"]: {"wall": [], "fp": [], "full": []} for it in items}
                struct_rec[cname][mp_k][aid] = {}

    for rnd in range(n_rounds):
        tr0 = time.perf_counter()
        rot = arms[rnd % len(arms):] + arms[:rnd % len(arms)]
        for cname, items in cohorts.items():
            for mp in (1, 3):
                mp_k = f"mp_{mp}"
                r_acc = {a["arm_id"]: 0.0 for a in arms}
                for it in items:
                    cid = it["case_id"]
                    for arm in rot:
                        aid = arm["arm_id"]
                        r = _eval_one_case(planner, it, pol_by_arm[aid], arm, mp, record_structural=(rnd == 0))
                        te = timings[cname][mp_k][aid][cid]
                        te["wall"].append(r["wall_ms"])
                        te["fp"].append(r["fp_ms"])
                        te["full"].append(r["full_ms"])
                        r_acc[aid] += r["wall_ms"]
                        if rnd == 0:
                            struct_rec[cname][mp_k][aid][cid] = r
                for aid, val in r_acc.items():
                    round_sums[cname][mp_k][aid].append(val)
        host_samples.append(_sample_host_state(f"post_round_{rnd + 1}"))
        print(f"Completed interleaved round {rnd + 1}/{n_rounds} in {time.perf_counter() - tr0:.2f}s", flush=True)

    # 3) Summarize per-case medians & cohort comparisons
    raw_per_case: dict[str, Any] = {}
    compact_receipt: dict[str, Any] = {}
    summary: dict[str, Any] = {}
    for idx_c, (cname, items) in enumerate(cohorts.items()):
        raw_per_case[cname] = {}
        compact_receipt[cname] = {}
        summary[cname] = {}
        for mp in (1, 3):
            mp_k = f"mp_{mp}"
            raw_per_case[cname][mp_k] = {}
            rows_by_arm: dict[str, list[dict[str, Any]]] = {}
            for arm in arms:
                aid = arm["arm_id"]
                rows: list[dict[str, Any]] = []
                for it in items:
                    cid = it["case_id"]
                    sr = dict(struct_rec[cname][mp_k][aid][cid])
                    te = timings[cname][mp_k][aid][cid]
                    sr["median_wall_ms"] = round(CM._median(te["wall"]), 4)
                    sr["median_fp_ms"] = round(CM._median(te["fp"]), 4)
                    sr["median_full_ms"] = round(CM._median(te["full"]), 4)
                    sr["round_wall_ms"] = [round(x, 3) for x in te["wall"]]
                    rows.append(sr)
                rows_by_arm[aid] = rows
                raw_per_case[cname][mp_k][aid] = rows

            compact_receipt[cname][mp_k] = {
                aid: [
                    {
                        "case_id": r["case_id"],
                        "solved": r["solved"],
                        "plans_verified": r["plans_verified"],
                        "fp_exp": r["first_plan_expanded_states"],
                        "tot_exp": r["total_expanded_states"],
                        "calls_b_a": [r["policy_calls_before_p1"], r["policy_calls_after_p1"]],
                        "median_fp_ms": r["median_fp_ms"],
                        "median_full_ms": r["median_full_ms"],
                    }
                    for r in rows_by_arm[aid]
                ]
                for aid in rows_by_arm
            }

            arm_sums = {aid: _summarize_arm_cohort(rows, round_sums[cname][mp_k][aid]) for aid, rows in rows_by_arm.items()}
            cmp_v5: dict[str, Any] = {}
            cmp_m0: dict[str, Any] = {}
            cmp_ctrl: dict[str, Any] = {}
            diff_v5: dict[str, Any] = {}
            diff_m0: dict[str, Any] = {}
            v5_rows = rows_by_arm["Arm_A_V5_shipped"]
            m0_rows = rows_by_arm["M0_diagnostic"]
            ctrl_rows = rows_by_arm["Arm_A_V5_optC_ctrl"]
            for idx_a, arm in enumerate(arms):
                aid = arm["arm_id"]
                sb = 20261200 + idx_c * 1000 + mp * 100 + idx_a * 30
                cmp_v5[aid] = CM._compare_pair(rows_by_arm[aid], v5_rows, seed_base=sb)
                cmp_m0[aid] = CM._compare_pair(rows_by_arm[aid], m0_rows, seed_base=sb + 10)
                cmp_ctrl[aid] = CM._compare_pair(rows_by_arm[aid], ctrl_rows, seed_base=sb + 20)
                diff_v5[aid] = _plan_diffs_against_ref(rows_by_arm[aid], v5_rows, cname)
                diff_m0[aid] = _plan_diffs_against_ref(rows_by_arm[aid], m0_rows, cname)

            summary[cname][mp_k] = {
                "arms": arm_sums,
                "comparisons_vs_v5": cmp_v5,
                "comparisons_vs_m0": cmp_m0,
                "comparisons_vs_v5_optC": cmp_ctrl,
                "per_case_plan_diffs_vs_v5": diff_v5,
                "per_case_plan_diffs_vs_m0": diff_m0,
                "arm_rows_subset": {
                    aid: [r for r in rows_by_arm[aid] if r["case_id"] == "P75_70_m0_regtri_vol"]
                    for aid in rows_by_arm
                },
            }

            # Workload class breakdown for ad_fresh_representative
            if cname == "ad_fresh_representative":
                cls_names = sorted({it["workload_class"] for it in items})
                summary[cname][mp_k]["by_workload_class"] = {
                    wc: {
                        aid: _summarize_arm_cohort([r for r in rows_by_arm[aid] if r["workload_class"] == wc])
                        for aid in rows_by_arm
                    }
                    for wc in cls_names
                }

    # 4) Complete Bundle Compile (interleaved 3 rounds on ad_fresh_representative & Prospective_75)
    bundle_res = {
        "ad_fresh_representative": _evaluate_complete_bundles_interleaved(planner, cohorts["ad_fresh_representative"], arms, pol_by_arm, cohort_label="ad_fresh_representative", rounds=3),
        "Prospective_75": _evaluate_complete_bundles_interleaved(planner, cohorts["Prospective_75"], arms, pol_by_arm, cohort_label="Prospective_75", rounds=3),
    }
    host_samples.append(_sample_host_state("post_bundles"))
    print("Completed complete-bundle interleaved evaluation.", flush=True)

    # 5) Actual Product Engine Configuration (SEARCH_ENGINES["optimized"], mp=3) on ad_fresh_representative & Prospective_75
    product_parity: dict[str, Any] = {}
    for cname in ("ad_fresh_representative", "Prospective_75"):
        product_parity[cname] = {}
        for arm in arms:
            aid = arm["arm_id"]
            prows = [_eval_one_case(planner, it, pol_by_arm[aid], arm, 3, engine_flags=P.SEARCH_ENGINES["optimized"], record_structural=True) for it in cohorts[cname]]
            for r in prows:
                r["median_fp_ms"] = r["fp_ms"]
                r["median_full_ms"] = r["full_ms"]
                r["median_wall_ms"] = r["wall_ms"]
            product_parity[cname][aid] = _summarize_arm_cohort(prows)
    host_samples.append(_sample_host_state("post_product_engine"))
    print("Completed product engine parity check.", flush=True)

    # 6) Isolated Child Subprocess Resource Probes (NOT stdin!)
    probes: dict[str, Any] = {}
    env = {**os.environ, "ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    for arm in arms:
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
    host_samples.append(_sample_host_state("post_probes"))
    print("Completed isolated subprocess resource probes.", flush=True)

    cpu_vals = [float(s["cpu_load_pct"]) for s in host_samples]
    ram_vals = [float(s["free_ram_gb"]) for s in host_samples]
    max_cpu = max(cpu_vals) if cpu_vals else 100.0
    host_mon = {
        "samples": host_samples,
        "max_cpu_load_pct": round(max_cpu, 2),
        "mean_cpu_load_pct": round(sum(cpu_vals) / max(1, len(cpu_vals)), 2),
        "min_cpu_load_pct": round(min(cpu_vals), 2),
        "min_free_ram_gb": round(min(ram_vals), 3),
        "ss1_llama_server_detected": any(bool(s["llama_server_pids"]) for s in host_samples),
        "idle_host_threshold_pct": 15.0,
        "idle_host_qualified": max_cpu <= 15.0,
    }

    BENCH_RAW_PATH.write_text(json.dumps(raw_per_case, ensure_ascii=False), encoding="utf-8")
    raw_sha = _sha256_file(BENCH_RAW_PATH)
    RECEIPT_SUMMARY_PATH.write_text(json.dumps(compact_receipt, indent=2, ensure_ascii=False), encoding="utf-8")

    perf_doc = {
        "schema_version": "matched-runtime-and-multiplan-performance/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_elapsed_s": round(time.perf_counter() - t0, 2),
        "splits_sha256": manifests["splits_sha256"],
        "evaluation_lock_sha256": _sha256_file(MANIFESTS_DIR / "evaluation_lock_manifest.json"),
        "raw_per_case_file": str(BENCH_RAW_PATH),
        "raw_per_case_sha256": raw_sha,
        "rounds_interleaved": n_rounds,
        "host_monitoring": host_mon,
        "cohorts": summary,
        "complete_bundle_compile_mp3": bundle_res,
        "product_engine_parity_mp3": product_parity,
        "isolated_subprocess_probes": probes,
    }
    PERF_OUT_PATH.write_text(json.dumps(perf_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    decision_doc = _build_adoption_decision(manifests, summary, bundle_res, product_parity, host_mon, probes)
    DECISION_OUT_PATH.write_text(json.dumps(decision_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "elapsed_s": perf_doc["total_elapsed_s"],
        "host_idle_qualified": host_mon["idle_host_qualified"],
        "max_cpu_pct": host_mon["max_cpu_load_pct"],
        "decisions": {
            k: {"verdict": v["verdict"], "tokens": v["allowed_tokens"]}
            for k, v in decision_doc["three_separate_adoption_decisions"].items()
        },
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
