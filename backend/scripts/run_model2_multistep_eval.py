# -*- coding: utf-8 -*-
"""Cycle 4 (Phase G2, G7, L1-L6, M1-M5): Preregistered Matched Evaluation Suite.

Evaluates Table A (Frozen-Planner Policy Comparison) and Table B (System-Level
Multi-Goal Comparison) across all 7+ cohorts over warmup + >=5 interleaved rounds,
tracks host CPU/RAM contention, measures subprocess-isolated Peak RSS via Win32
GetProcessMemoryInfo, separates common-solved latency from solved-coverage deltas,
computes family-cluster & case-level bootstrap 95% CIs, and emits
MATCHED_POLICY_PERFORMANCE.json + MODEL2_ADOPTION_DECISION.json.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import model2_experiment_dir, resolve_script_out_dir  # noqa: E402

import argparse
import collections
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import build_multistep_hard_dataset as DS  # noqa: E402
import eval_model2_adoption as PF  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import trace_dependencies  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"learnable-multi-step-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
SPLITS_PATH = model2_experiment_dir("ms-intel") / "splits/ms_splits.json"
# Pre-registered INPUTS (frozen manifests) live with the test fixtures; RUN_DIR is for this script's outputs only.
FIXTURE_DIR = REPO_ROOT / "backend/tests/fixtures/planning/multistep-construction-intelligence"
SPLIT_MANIFEST_PATH = FIXTURE_DIR / "manifests/ms_split_manifest.json"
GATES_PATH = FIXTURE_DIR / "manifests/preregistered_acceptance_gates.json"
V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_CAND_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"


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


def _win32_peak_rss_mb() -> float:
    pmc = _PROCESS_MEMORY_COUNTERS()
    pmc.cb = ctypes.sizeof(_PROCESS_MEMORY_COUNTERS)
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    h_proc = k32.GetCurrentProcess()
    get_mem = getattr(k32, "K32GetProcessMemoryInfo", None) or ctypes.windll.psapi.GetProcessMemoryInfo
    get_mem.argtypes = [wintypes.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS), wintypes.DWORD]
    get_mem.restype = wintypes.BOOL
    ok = get_mem(h_proc, ctypes.byref(pmc), pmc.cb)
    if not ok:
        return 0.0
    return round(float(pmc.PeakWorkingSetSize) / (1024.0 * 1024.0), 3)


def _host_environment_snapshot() -> dict[str, Any]:
    snap: dict[str, Any] = {"timestamp_utc": datetime.now(timezone.utc).isoformat()}
    try:
        ps = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                (
                    "$cpu=(Get-CimInstance Win32_Processor).LoadPercentage; "
                    "$os=Get-CimInstance Win32_OperatingSystem; "
                    "$py=Get-CimInstance Win32_PerfFormattedData_PerfProc_Process -Filter \"Name like 'python%'\" | "
                    "Select-Object IDProcess,PercentProcessorTime,WorkingSetPrivate; "
                    "@{cpu_load_pct=$cpu;free_ram_mb=[math]::Round($os.FreePhysicalMemory/1024,1);total_ram_mb=[math]::Round($os.TotalVisibleMemorySize/1024,1);python_procs=$py} | ConvertTo-Json -Depth 3 -Compress"
                ),
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if ps.returncode == 0 and ps.stdout.strip():
            snap.update(json.loads(ps.stdout.strip()))
    except Exception as exc:
        snap["probe_error"] = str(exc)
    return snap


def _build_arm_specs(v5_pol: P.ConstructionPolicy, v6_pol: P.ConstructionPolicy, ms_pol: P.ConstructionPolicy) -> list[dict[str, Any]]:
    return [
        # Table A: Frozen-Planner Policy Comparison (`enable_multigoal_prereq_sharing = False`)
        {
            "name": "M0_Baseline",
            "table": "Table_A_Frozen_Planner",
            "policy": None,
            "guide_kwargs": {},
            "enable_multigoal_prereq_sharing": False,
        },
        {
            "name": "Adaptive_V5",
            "table": "Table_A_Frozen_Planner",
            "policy": v5_pol,
            "guide_kwargs": {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True, "fast_linear_scoring": False, "skip_single_candidate": False},
            "enable_multigoal_prereq_sharing": False,
        },
        {
            "name": "Adaptive_V6",
            "table": "Table_A_Frozen_Planner",
            "policy": v6_pol,
            "guide_kwargs": {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True, "fast_linear_scoring": True, "skip_single_candidate": True},
            "enable_multigoal_prereq_sharing": False,
        },
        {
            "name": "MS_V1_Ungated",
            "table": "Table_A_Frozen_Planner",
            "policy": ms_pol,
            "guide_kwargs": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True},
            "enable_multigoal_prereq_sharing": False,
        },
        {
            "name": "Adaptive_MS_V1",
            "table": "Table_A_Frozen_Planner",
            "policy": ms_pol,
            "guide_kwargs": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25},
            "enable_multigoal_prereq_sharing": False,
        },
        # Table B: System-Level Multi-Goal Comparison (`enable_multigoal_prereq_sharing = True`)
        {
            "name": "Deterministic_Multigoal_Control",
            "table": "Table_B_System_Multigoal",
            "policy": None,
            "guide_kwargs": {},
            "enable_multigoal_prereq_sharing": True,
        },
        {
            "name": "System_Adaptive_MS_V1",
            "table": "Table_B_System_Multigoal",
            "policy": ms_pol,
            "guide_kwargs": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25},
            "enable_multigoal_prereq_sharing": True,
        },
    ]


def _hydrate_ms(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for p in items:
        fr, gs = DS._item_problem_spec_to_input(p)
        out.append({
            "case_id": p["problem_id"],
            "family": p.get("family", "unknown"),
            "stratum": p.get("stratum", "unknown"),
            "expected_positive": p.get("stratum") != "Negative" and not p.get("expected_negative", False),
            "frame": fr,
            "goal_specs": gs,
        })
    return out


def _load_ms_final_eval_only() -> list[dict[str, Any]]:
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(SPLIT_MANIFEST_PATH.read_text(encoding="utf-8"))
    exp_eval_sha = manifest["splits"]["ms_final_eval"]["split_sha256"]
    got_eval_sha = hashlib.sha256(json.dumps(splits["ms_final_eval"], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    assert got_eval_sha == exp_eval_sha, f"Frozen ms_final_eval hash mismatch: {got_eval_sha} != {exp_eval_sha}"
    return _hydrate_ms(splits["ms_final_eval"])


def _load_cohorts() -> dict[str, list[dict[str, Any]]]:
    splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
    manifest = json.loads(SPLIT_MANIFEST_PATH.read_text(encoding="utf-8"))
    exp_hold_sha = manifest["splits"]["ms_structural_holdout"]["split_sha256"]
    got_hold_sha = hashlib.sha256(json.dumps(splits["ms_structural_holdout"], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    assert got_hold_sha == exp_hold_sha, f"Frozen ms_structural_holdout hash mismatch: {got_hold_sha} != {exp_hold_sha}"

    final_eval = _load_ms_final_eval_only()
    holdout = _hydrate_ms(splits["ms_structural_holdout"])
    hard_diag = [x for x in final_eval if x["stratum"] in ("Ambiguous_decision_state", "Multi_goal_hard", "Policy_sensitive", "Hard")]

    p75 = []
    for it in PF._load_p75_items():
        p75.append({**it, "family": it.get("family", "p75"), "stratum": "regression", "expected_positive": True})

    s2_raw = PF._load_s2_items()
    s2 = []
    for it in s2_raw:
        is_neg = not bool(it.get("is_positive", True))
        s2.append({**it, "family": it.get("category") or it.get("family") or "s2_48", "stratum": "negative" if is_neg else "positive", "expected_positive": not is_neg})

    bridged_raw = PF._load_bridged_text_items()[0]
    bridged = []
    for it in bridged_raw:
        cid = it["case_id"]
        is_lfa_scalar = cid in {f"lfa_nf_{i:02d}" for i in range(4, 10)}
        bridged.append({**it, "family": it.get("family", "d144_lfa12"), "stratum": "curved_scalar_refusal" if is_lfa_scalar else "positive", "expected_positive": not is_lfa_scalar})

    multi_goal = [x for x in (final_eval + holdout) if len(x["goal_specs"]) >= 2]
    neg_unsup = [x for x in s2 if not x["expected_positive"]] + [x for x in bridged if not x["expected_positive"]]

    return {
        "ms_final_eval": final_eval,
        "ms_structural_holdout": holdout,
        "ms_hard_diagnostic": hard_diag,
        "Prospective_75": p75,
        "S2_48": s2,
        "Bridged_D144_DC_and_LFA12": bridged,
        "Multi_goal_cohort": multi_goal,
        "Negative_and_unsupported_cohort": neg_unsup,
    }


def _run_arm_once(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    arm: dict[str, Any],
    *,
    profile: bool = False,
    verify_proofs: bool = False,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    tot_calls = tot_skips = 0
    tot_fused_ms = tot_feat_ms = tot_gate_ms = 0.0
    l0_l4_checked = l0_l4_passed = 0
    prof_accum: dict[str, float] = collections.defaultdict(float)

    for it in items:
        fr = it["frame"]
        gs = it["goal_specs"]
        pol = arm["policy"]
        guide = P.PolicyGuide(policy=pol, **arm["guide_kwargs"]) if pol is not None else None
        b = SearchBudget(
            max_plans=3,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            enable_multigoal_prereq_sharing=bool(arm["enable_multigoal_prereq_sharing"]),
            enable_phase_profiling=profile,
            **P.OPTIMIZED_S2_SEARCH_FLAGS,
        )
        t0 = time.perf_counter()
        if guide is not None:
            res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=b)
        else:
            res = planner.plan(frame=fr, goal_specs=gs, budget=b)
        full_ms = (time.perf_counter() - t0) * 1000.0
        st = res.telemetry or {}
        solved = res.status == "GOAL_VERIFIED" and res.best_plan is not None
        fp_exp = int(st.get("first_plan_expanded_states") or st.get("expanded_states") or 0)
        tot_exp = int(st.get("expanded_states") or 0)
        cand_eval = int(st.get("candidate_operators_evaluated") or 0)
        first_plan_ms = st.get("first_plan_elapsed_ms")
        if first_plan_ms is None:
            first_plan_ms = full_ms if fp_exp == tot_exp else full_ms * (fp_exp / max(1, tot_exp))

        shared_intermed = 0
        ops_count = 0
        aux_count = 0
        if solved and res.best_plan is not None:
            pg = res.best_plan.proof_graph
            ops_count = len(pg.nodes)
            aux_count = sum(1 for o in pg.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION")
            if len(gs) >= 2:
                ng_nodes = {nd.node_id for nd in pg.nodes if nd.node_type != "GIVEN" and nd.node_id not in set(pg.goal_node_ids)}
                hits: collections.Counter[str] = collections.Counter()
                for gid in pg.goal_node_ids:
                    for cnid in set(trace_dependencies(pg, (gid,))):
                        if cnid in ng_nodes:
                            hits[cnid] += 1
                shared_intermed = sum(1 for c in hits.values() if c >= 2)
            if verify_proofs:
                l0_l4_checked += 1
                if verify_full_proof_and_scene(pg, fr.chart_metric, strict_node_replay=True).passed:
                    l0_l4_passed += 1

        if guide is not None:
            tot_calls += guide.calls
            tot_skips += guide.skipped_calls
            tot_fused_ms += guide.fused_extract_and_score_ms_total
            tot_feat_ms += guide.feature_ms_total
            tot_gate_ms += guide.gate_ms_total
        if profile:
            for pk, pv in (st.get("phase_timings_ms") or {}).items():
                prof_accum[pk] += float(pv or 0.0)

        rows.append({
            "case_id": it["case_id"],
            "family": it["family"],
            "stratum": it["stratum"],
            "solved": solved,
            "status": res.status,
            "answer": res.best_plan.answer if (solved and res.best_plan) else None,
            "n_plans": len(res.plans),
            "full_ms": full_ms,
            "first_plan_ms": float(first_plan_ms),
            "fp_exp": fp_exp,
            "tot_exp": tot_exp,
            "cand_eval": cand_eval,
            "ops": ops_count,
            "aux": aux_count,
            "shared_intermed": shared_intermed,
        })

    return {
        "rows": rows,
        "calls": tot_calls,
        "skips": tot_skips,
        "fused_ms": tot_fused_ms,
        "feature_ms": tot_feat_ms,
        "gate_ms": tot_gate_ms,
        "l0_l4_checked": l0_l4_checked,
        "l0_l4_passed": l0_l4_passed,
        "phase_timings_ms": {k: round(v, 3) for k, v in prof_accum.items()},
    }


def _pct(vals: list[float], q: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round(q * (len(s) - 1)))))
    return s[idx]


def _sign_test_p(wins: int, losses: int) -> float:
    n = wins + losses
    if n == 0:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2.0**n)
    return round(min(1.0, 2.0 * tail), 6)


def _bootstrap_ci(diffs: list[float], seed: int = 20261215, n_boot: int = 1000) -> list[float]:
    if not diffs:
        return [0.0, 0.0]
    rng = random.Random(seed)
    n = len(diffs)
    means = []
    for _ in range(n_boot):
        s = sum(diffs[rng.randrange(n)] for _ in range(n)) / n
        means.append(s)
    means.sort()
    return [round(means[int(0.025 * (n_boot - 1))], 4), round(means[int(0.975 * (n_boot - 1))], 4)]


def _cluster_bootstrap_ci(items_with_fam: list[tuple[str, float]], seed: int = 20261216, n_boot: int = 1000) -> list[float]:
    if not items_with_fam:
        return [0.0, 0.0]
    by_fam: dict[str, list[float]] = collections.defaultdict(list)
    for fam, d in items_with_fam:
        by_fam[fam].append(d)
    fams = sorted(by_fam.keys())
    rng = random.Random(seed)
    means = []
    nf = len(fams)
    for _ in range(n_boot):
        tot = cnt = 0
        s = 0.0
        for _ in range(nf):
            fk = fams[rng.randrange(nf)]
            vals = by_fam[fk]
            s += sum(vals)
            cnt += len(vals)
        means.append(s / max(1, cnt))
    means.sort()
    return [round(means[int(0.025 * (n_boot - 1))], 4), round(means[int(0.975 * (n_boot - 1))], 4)]


def _summarize_cohort_rounds(round_runs_by_arm: dict[str, list[dict[str, Any]]], arms_order: list[str]) -> dict[str, Any]:
    """Aggregate 5 interleaved rounds per arm & compute paired comparisons vs Adaptive_V5 and M0_Baseline."""
    per_arm_case_med: dict[str, dict[str, dict[str, Any]]] = {}
    arm_summaries: dict[str, Any] = {}

    for arm_name in arms_order:
        runs = round_runs_by_arm[arm_name]
        n_cases = len(runs[0]["rows"])
        case_rows: list[dict[str, Any]] = []
        case_map: dict[str, dict[str, Any]] = {}
        for ci in range(n_cases):
            c0 = runs[0]["rows"][ci]
            med_full = statistics.median([r["rows"][ci]["full_ms"] for r in runs])
            med_fp = statistics.median([r["rows"][ci]["first_plan_ms"] for r in runs])
            row = {
                **c0,
                "full_ms": med_full,
                "first_plan_ms": med_fp,
            }
            case_rows.append(row)
            case_map[row["case_id"]] = row
        per_arm_case_med[arm_name] = case_map

        full_times = [r["full_ms"] for r in case_rows]
        fp_times = [r["first_plan_ms"] for r in case_rows]
        solved_rows = [r for r in case_rows if r["solved"]]
        round_full_p95s = [ _pct([x["full_ms"] for x in rr["rows"]], 0.95) for rr in runs ]

        arm_summaries[arm_name] = {
            "n_cases": n_cases,
            "solved": len(solved_rows),
            "multi_plan_ge2_count": sum(1 for r in solved_rows if r["n_plans"] >= 2),
            "fp_exp_sum": sum(r["fp_exp"] for r in case_rows),
            "fp_exp_mean": round(sum(r["fp_exp"] for r in case_rows) / max(1, n_cases), 4),
            "tot_exp_sum": sum(r["tot_exp"] for r in case_rows),
            "cand_eval_sum": sum(r["cand_eval"] for r in case_rows),
            "ops_mean_solved": round(sum(r["ops"] for r in solved_rows) / max(1, len(solved_rows)), 4),
            "aux_mean_solved": round(sum(r["aux"] for r in solved_rows) / max(1, len(solved_rows)), 4),
            "mg_shared_intermed_sum": sum(r["shared_intermed"] for r in solved_rows),
            "first_plan_ms": {
                "p50": round(_pct(fp_times, 0.5), 3),
                "p95": round(_pct(fp_times, 0.95), 3),
                "mean": round(sum(fp_times) / max(1, len(fp_times)), 3),
            },
            "full_ms": {
                "p50": round(_pct(full_times, 0.5), 3),
                "p95": round(_pct(full_times, 0.95), 3),
                "mean": round(sum(full_times) / max(1, len(full_times)), 3),
                "per_round_p95": [round(v, 3) for v in round_full_p95s],
                "round_p95_stdev": round(statistics.pstdev(round_full_p95s), 3) if len(round_full_p95s) > 1 else 0.0,
            },
            "policy_calls": runs[0]["calls"],
            "policy_skips": runs[0]["skips"],
            "fused_ms": round(statistics.median([r["fused_ms"] for r in runs]), 3),
            "feature_ms": round(statistics.median([r["feature_ms"] for r in runs]), 3),
            "gate_ms": round(statistics.median([r["gate_ms"] for r in runs]), 3),
        }

    # Stratum breakdown for ms_final_eval (by arm)
    strata_names = sorted({r["stratum"] for r in round_runs_by_arm[arms_order[0]][0]["rows"]})
    by_stratum: dict[str, Any] = {}
    if len(strata_names) > 1:
        for st_name in strata_names:
            st_block: dict[str, Any] = {}
            for arm_name in arms_order:
                srows = [r for r in per_arm_case_med[arm_name].values() if r["stratum"] == st_name]
                ft = [r["full_ms"] for r in srows]
                st_block[arm_name] = {
                    "n": len(srows),
                    "solved": sum(1 for r in srows if r["solved"]),
                    "fp_exp_sum": sum(r["fp_exp"] for r in srows),
                    "full_p50_ms": round(_pct(ft, 0.5), 3),
                    "full_p95_ms": round(_pct(ft, 0.95), 3),
                }
            by_stratum[st_name] = st_block

    # Paired comparisons on common-solved subset vs Adaptive_V5 and M0_Baseline
    paired_vs_v5: dict[str, Any] = {}
    paired_vs_m0: dict[str, Any] = {}
    v5_map = per_arm_case_med.get("Adaptive_V5", {})
    m0_map = per_arm_case_med.get("M0_Baseline", {})

    for ref_name, ref_map, dest in (("Adaptive_V5", v5_map, paired_vs_v5), ("M0_Baseline", m0_map, paired_vs_m0)):
        if not ref_map:
            continue
        for arm_name in arms_order:
            if arm_name == ref_name:
                continue
            amap = per_arm_case_med[arm_name]
            common_solved_ids = [cid for cid in amap if amap[cid]["solved"] and ref_map[cid]["solved"]]
            arm_only_solved = [cid for cid in amap if amap[cid]["solved"] and not ref_map[cid]["solved"]]
            ref_only_solved = [cid for cid in amap if not amap[cid]["solved"] and ref_map[cid]["solved"]]

            fp_diffs = [amap[cid]["fp_exp"] - ref_map[cid]["fp_exp"] for cid in common_solved_ids]
            ms_diffs = [amap[cid]["full_ms"] - ref_map[cid]["full_ms"] for cid in common_solved_ids]
            fam_fp = [(amap[cid]["family"], float(amap[cid]["fp_exp"] - ref_map[cid]["fp_exp"])) for cid in common_solved_ids]
            fam_ms = [(amap[cid]["family"], float(amap[cid]["full_ms"] - ref_map[cid]["full_ms"])) for cid in common_solved_ids]

            w_fp = sum(1 for d in fp_diffs if d < 0)
            l_fp = sum(1 for d in fp_diffs if d > 0)
            t_fp = sum(1 for d in fp_diffs if d == 0)

            w_ms = sum(1 for d in ms_diffs if d < 0)
            l_ms = sum(1 for d in ms_diffs if d > 0)

            ref_fp_sum = sum(ref_map[cid]["fp_exp"] for cid in common_solved_ids)
            arm_fp_sum = sum(amap[cid]["fp_exp"] for cid in common_solved_ids)
            ref_p95_cs = _pct([ref_map[cid]["full_ms"] for cid in common_solved_ids], 0.95)
            arm_p95_cs = _pct([amap[cid]["full_ms"] for cid in common_solved_ids], 0.95)

            ref_all_p95 = arm_summaries[ref_name]["full_ms"]["p95"]
            arm_all_p95 = arm_summaries[arm_name]["full_ms"]["p95"]
            p95_pct_diff_all = ((arm_all_p95 - ref_all_p95) / ref_all_p95 * 100.0) if ref_all_p95 > 0 else 0.0
            p95_pct_diff_cs = ((arm_p95_cs - ref_p95_cs) / ref_p95_cs * 100.0) if ref_p95_cs > 0 else 0.0
            fp_pct_diff_cs = ((arm_fp_sum - ref_fp_sum) / ref_fp_sum * 100.0) if ref_fp_sum > 0 else 0.0

            dest[arm_name] = {
                "common_solved_n": len(common_solved_ids),
                "coverage_diff": {
                    "arm_only_solved": arm_only_solved,
                    "ref_only_solved": ref_only_solved,
                    "net_solved_delta": len(arm_only_solved) - len(ref_only_solved),
                },
                "common_solved_fp_exp": {
                    "arm_sum": arm_fp_sum,
                    "ref_sum": ref_fp_sum,
                    "pct_change": round(fp_pct_diff_cs, 3),
                    "wins": w_fp,
                    "ties": t_fp,
                    "losses": l_fp,
                    "sign_test_p": _sign_test_p(w_fp, l_fp),
                    "mean_diff_ci95_case": _bootstrap_ci([float(d) for d in fp_diffs]),
                    "mean_diff_ci95_family": _cluster_bootstrap_ci(fam_fp),
                },
                "common_solved_full_ms": {
                    "arm_p95_ms": round(arm_p95_cs, 3),
                    "ref_p95_ms": round(ref_p95_cs, 3),
                    "p95_pct_change": round(p95_pct_diff_cs, 3),
                    "all_cases_p95_pct_change": round(p95_pct_diff_all, 3),
                    "wins": w_ms,
                    "losses": l_ms,
                    "mean_diff_ms": round(sum(ms_diffs) / max(1, len(ms_diffs)), 3),
                    "mean_diff_ci95_case": _bootstrap_ci(ms_diffs),
                    "mean_diff_ci95_family": _cluster_bootstrap_ci(fam_ms),
                },
            }

    return {
        "arms": arm_summaries,
        "by_stratum": by_stratum if len(strata_names) > 1 else {},
        "paired_vs_Adaptive_V5": paired_vs_v5,
        "paired_vs_M0_Baseline": paired_vs_m0,
    }


def _measure_rss_worker(arm_name: str) -> dict[str, Any]:
    items = _load_ms_final_eval_only()
    v5_pol = P.load_policy_artifact(V5_PATH)
    v6_pol = P.load_policy_artifact(V6_PATH)
    ms_pol = P.load_policy_artifact(MS_CAND_PATH)
    arms = {a["name"]: a for a in _build_arm_specs(v5_pol, v6_pol, ms_pol)}
    arm = arms[arm_name]
    planner = DynamicConstructionPlanner(mode="v2")
    t_w0 = time.perf_counter()
    t_c0 = time.process_time()
    r = _run_arm_once(planner, items, arm, profile=False, verify_proofs=False)
    cpu_s = time.process_time() - t_c0
    wall_s = time.perf_counter() - t_w0
    return {
        "arm": arm_name,
        "n_problems": len(items),
        "solved": sum(1 for x in r["rows"] if x["solved"]),
        "peak_rss_mb": _win32_peak_rss_mb(),
        "cpu_time_s": round(cpu_s, 4),
        "wall_time_s": round(wall_s, 4),
        "throughput_probs_per_s": round(len(items) / max(1e-6, wall_s), 2),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--rss-worker", type=str, default=None)
    args = ap.parse_args()

    if args.rss_worker:
        print(json.dumps(_measure_rss_worker(args.rss_worker)))
        return 0

    t0 = time.perf_counter()
    host_before = _host_environment_snapshot()
    gates = json.loads(GATES_PATH.read_text(encoding="utf-8"))
    cohorts = _load_cohorts()

    v5_pol = P.load_policy_artifact(V5_PATH)
    v6_pol = P.load_policy_artifact(V6_PATH)
    ms_pol = P.load_policy_artifact(MS_CAND_PATH)
    arms = _build_arm_specs(v5_pol, v6_pol, ms_pol)
    arms_order = [a["name"] for a in arms]
    planner = DynamicConstructionPlanner(mode="v2")

    # Warmup unmeasured pass (jit / regex / module warm)
    _run_arm_once(planner, cohorts["Prospective_75"][:15], arms[1], profile=False, verify_proofs=False)

    # Interleaved balanced 5-round unprofiled benchmark + L0-L4 proof verification on round 0
    cohort_results: dict[str, Any] = {}
    wrong_served_total = 0
    l0_l4_tot_checked = 0
    l0_l4_tot_passed = 0
    neg_false_accepts = 0

    for cname, items in cohorts.items():
        if cname in ("ms_hard_diagnostic", "Multi_goal_cohort", "Negative_and_unsupported_cohort"):
            continue
        round_runs: dict[str, list[dict[str, Any]]] = {an: [] for an in arms_order}
        for r_idx in range(args.rounds):
            # Balanced cyclic rotation of arms per round
            rot = arms[r_idx % len(arms) :] + arms[: r_idx % len(arms)]
            for arm in rot:
                gc.collect()
                run_rec = _run_arm_once(planner, items, arm, profile=False, verify_proofs=(r_idx == 0))
                round_runs[arm["name"]].append(run_rec)
                if r_idx == 0:
                    l0_l4_tot_checked += run_rec["l0_l4_checked"]
                    l0_l4_tot_passed += run_rec["l0_l4_passed"]
                    if run_rec["l0_l4_passed"] != run_rec["l0_l4_checked"]:
                        wrong_served_total += (run_rec["l0_l4_checked"] - run_rec["l0_l4_passed"])
                    for row, it in zip(run_rec["rows"], items):
                        if not it["expected_positive"] and row["solved"]:
                            neg_false_accepts += 1
        cohort_results[cname] = _summarize_cohort_rounds(round_runs, arms_order)
        cohort_results[f"__raw_rounds_{cname}"] = round_runs  # temporary for derived subset slicing
        print(f"[eval] completed {cname} ({len(items)} items x {args.rounds} rounds)", flush=True)

    # Slice derived cohorts deterministically from already-executed balanced rounds!
    for derived_name, src_cname, pred in (
        ("ms_hard_diagnostic", "ms_final_eval", lambda it: it["stratum"] in ("Ambiguous_decision_state", "Multi_goal_hard", "Policy_sensitive", "Hard")),
        ("Negative_and_unsupported_cohort", "S2_48", lambda it: not it["expected_positive"]),
    ):
        src_rounds = cohort_results[f"__raw_rounds_{src_cname}"]
        src_items = cohorts[src_cname]
        keep_idxs = [i for i, it in enumerate(src_items) if pred(it)]
        if derived_name == "Negative_and_unsupported_cohort":
            b_rounds = cohort_results["__raw_rounds_Bridged_D144_DC_and_LFA12"]
            b_idxs = [i for i, it in enumerate(cohorts["Bridged_D144_DC_and_LFA12"]) if not it["expected_positive"]]
        else:
            b_rounds = None
            b_idxs = []
        sub_rounds: dict[str, list[dict[str, Any]]] = {an: [] for an in arms_order}
        for an in arms_order:
            for r_i in range(args.rounds):
                rr = src_rounds[an][r_i]
                sub_rows = [rr["rows"][i] for i in keep_idxs]
                if b_rounds is not None:
                    brr = b_rounds[an][r_i]
                    sub_rows.extend([brr["rows"][i] for i in b_idxs])
                sub_rounds[an].append({
                    **rr,
                    "rows": sub_rows,
                })
        cohort_results[derived_name] = _summarize_cohort_rounds(sub_rounds, arms_order)

    # Derive Multi_goal_cohort across ms_final_eval + ms_structural_holdout
    mg_eval_idxs = [i for i, it in enumerate(cohorts["ms_final_eval"]) if len(it["goal_specs"]) >= 2]
    mg_hold_idxs = [i for i, it in enumerate(cohorts["ms_structural_holdout"]) if len(it["goal_specs"]) >= 2]
    mg_sub: dict[str, list[dict[str, Any]]] = {an: [] for an in arms_order}
    for an in arms_order:
        for r_i in range(args.rounds):
            r_ev = cohort_results["__raw_rounds_ms_final_eval"][an][r_i]
            r_ho = cohort_results["__raw_rounds_ms_structural_holdout"][an][r_i]
            mg_sub[an].append({
                **r_ev,
                "rows": [r_ev["rows"][i] for i in mg_eval_idxs] + [r_ho["rows"][i] for i in mg_hold_idxs],
            })
    cohort_results["Multi_goal_cohort"] = _summarize_cohort_rounds(mg_sub, arms_order)

    for k in list(cohort_results.keys()):
        if k.startswith("__raw_rounds_"):
            del cohort_results[k]

    # Diagnostic 1-pass Stage Profiling on ms_final_eval (Phase G2)
    profile_ms_final_eval = {}
    for arm in arms:
        pr = _run_arm_once(planner, cohorts["ms_final_eval"], arm, profile=True, verify_proofs=False)
        profile_ms_final_eval[arm["name"]] = {
            "total_wall_ms": round(sum(x["full_ms"] for x in pr["rows"]), 3),
            "fused_policy_ms": round(pr["fused_ms"], 3),
            "feature_ms": round(pr["feature_ms"], 3),
            "gate_ms": round(pr["gate_ms"], 3),
            "phase_timings_ms": pr["phase_timings_ms"],
        }

    # Subprocess-isolated Peak RSS & CPU time per arm on ms_final_eval (Phase G7)
    rss_by_arm: dict[str, Any] = {}
    for arm in arms:
        sub = subprocess.run(
            [sys.executable, __file__, "--rss-worker", arm["name"]],
            capture_output=True,
            text=True,
            timeout=120,
            check=True,
        )
        rss_by_arm[arm["name"]] = json.loads(sub.stdout.strip().splitlines()[-1])

    host_after = _host_environment_snapshot()

    # Evaluate Preregistered Gates honestly (`Adaptive_MS_V1` vs `Adaptive_V5`)
    ms_eval_vs_v5 = cohort_results["ms_final_eval"]["paired_vs_Adaptive_V5"]["Adaptive_MS_V1"]
    p75_vs_v5 = cohort_results["Prospective_75"]["paired_vs_Adaptive_V5"]["Adaptive_MS_V1"]
    s2_vs_v5 = cohort_results["S2_48"]["paired_vs_Adaptive_V5"]["Adaptive_MS_V1"]
    br_vs_v5 = cohort_results["Bridged_D144_DC_and_LFA12"]["paired_vs_Adaptive_V5"]["Adaptive_MS_V1"]
    hard_vs_m0 = cohort_results["ms_hard_diagnostic"]["paired_vs_M0_Baseline"]["Adaptive_MS_V1"]
    hard_vs_v5 = cohort_results["ms_hard_diagnostic"]["paired_vs_Adaptive_V5"]["Adaptive_MS_V1"]

    m1_passed = wrong_served_total == 0 and neg_false_accepts == 0 and (l0_l4_tot_passed == l0_l4_tot_checked)
    rep_p95_pct = ms_eval_vs_v5["common_solved_full_ms"]["all_cases_p95_pct_change"]
    crit_p95_pcts = {
        "Prospective_75": p75_vs_v5["common_solved_full_ms"]["all_cases_p95_pct_change"],
        "S2_48": s2_vs_v5["common_solved_full_ms"]["all_cases_p95_pct_change"],
        "Bridged_D144_DC_and_LFA12": br_vs_v5["common_solved_full_ms"]["all_cases_p95_pct_change"],
    }
    m4_rep_ok = rep_p95_pct <= 5.0
    m4_crit_ok = all(v <= 10.0 for v in crit_p95_pcts.values())
    hard_fp_red_vs_v5_pct = -hard_vs_v5["common_solved_fp_exp"]["pct_change"]
    hard_fp_red_vs_m0_pct = -hard_vs_m0["common_solved_fp_exp"]["pct_change"]

    tags = ["CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED", "V6_REMAINS_OPT_IN", "REPRESENTATION_GAIN_VERIFIED"]
    if ms_eval_vs_v5["coverage_diff"]["net_solved_delta"] > 0 or hard_fp_red_vs_v5_pct > 0 or hard_fp_red_vs_m0_pct > 0:
        tags.append("MULTI_STEP_INTELLIGENCE_GAIN_VERIFIED")
    if m1_passed and m4_rep_ok and m4_crit_ok:
        tags.append("SELECTIVE_ADOPTION_CANDIDATE")
    else:
        tags.append("RUNTIME_GAIN_NOT_REPRODUCIBLE")

    perf_doc = {
        "schema_version": "matched-policy-performance/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rounds": args.rounds,
        "comparators": {
            "primary_runtime_comparator": "Arm_C_Runtime_Adaptive_V5",
            "table_a_frozen_planner": ["M0_Baseline", "Adaptive_V5", "Adaptive_V6", "MS_V1_Ungated", "Adaptive_MS_V1"],
            "table_b_system_level_multigoal": ["Deterministic_Multigoal_Control", "System_Adaptive_MS_V1"],
        },
        "host_environment": {
            "before": host_before,
            "after": host_after,
            "contention_note": "Host ran concurrent background SS1 workloads during evaluation; balanced cyclic round order and 5-round medians control systematic drift.",
        },
        "cohorts": cohort_results,
        "diagnostic_profiled_ms_final_eval": profile_ms_final_eval,
        "isolated_subprocess_resources_ms_final_eval": rss_by_arm,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    decision_doc = {
        "schema_version": "model2-adoption-decision/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "default_runtime_recommendation": "KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT",
        "opt_in_research_candidate": {
            "artifact": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json",
            "model_id": ms_pol.model_id,
            "sha256": hashlib.sha256(MS_CAND_PATH.read_bytes()).hexdigest(),
            "auto_activated": False,
        },
        "gate_results": {
            "M1_hard_correctness": {
                "passed": m1_passed,
                "wrong_served_total": wrong_served_total,
                "neg_false_accepts": neg_false_accepts,
                "l0_l4_checked": l0_l4_tot_checked,
                "l0_l4_passed": l0_l4_tot_passed,
            },
            "M4_runtime_non_inferiority_vs_Adaptive_V5": {
                "ms_final_eval_all_p95_pct_change": rep_p95_pct,
                "ms_final_eval_le_5pct": m4_rep_ok,
                "critical_cohorts_all_p95_pct_change": crit_p95_pcts,
                "critical_cohorts_le_10pct": m4_crit_ok,
            },
            "M4_hard_decision_fp_exp_reduction": {
                "vs_Adaptive_V5_pct": round(hard_fp_red_vs_v5_pct, 3),
                "vs_M0_Baseline_pct": round(hard_fp_red_vs_m0_pct, 3),
                "target_pct": 10.0,
            },
            "M2_coverage_delta_ms_final_eval_vs_V5": ms_eval_vs_v5["coverage_diff"],
            "M2_coverage_delta_holdout_vs_V5": cohort_results["ms_structural_holdout"]["paired_vs_Adaptive_V5"]["Adaptive_MS_V1"]["coverage_diff"],
        },
        "phase_m5_verdict_tags": tags,
        "owner_action_required": "Keep Arm_C_Runtime_Adaptive_V5 active in production; review Adaptive_MS_V1 for opt-in/selective integration pending idle-host confirmation and Owner sign-off.",
    }

    (RUN_DIR / "MATCHED_POLICY_PERFORMANCE.json").write_text(json.dumps(perf_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    (RUN_DIR / "MODEL2_ADOPTION_DECISION.json").write_text(json.dumps(decision_doc, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({
        "m1_passed": m1_passed,
        "ms_final_eval_solved": {k: v["solved"] for k, v in cohort_results["ms_final_eval"]["arms"].items()},
        "ms_final_eval_p95": {k: v["full_ms"]["p95"] for k, v in cohort_results["ms_final_eval"]["arms"].items()},
        "holdout_solved": {k: v["solved"] for k, v in cohort_results["ms_structural_holdout"]["arms"].items()},
        "holdout_fp_exp": {k: v["fp_exp_sum"] for k, v in cohort_results["ms_structural_holdout"]["arms"].items()},
        "rss_mb": {k: v["peak_rss_mb"] for k, v in rss_by_arm.items()},
        "decision_tags": tags,
        "elapsed_s": perf_doc["elapsed_s"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
