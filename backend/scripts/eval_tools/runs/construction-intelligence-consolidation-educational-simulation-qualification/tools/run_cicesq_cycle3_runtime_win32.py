# -*- coding: utf-8 -*-
"""Cycle 3.2 — Windows Runtime & Resource Qualification (Historical M4 + 5-Round Interleaved + Concurrency/Cancel) (CICESQ)."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import threading
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(SCRIPT_PATH.parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import run_cicesq_cycle3_profiling as C3P  # noqa: E402
import run_model2_qualification_cycle0_1 as C01  # noqa: E402
import sgcci_eval_core as SC  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
)

FORBIDDEN_PATH_TOKENS = tuple(f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp"))
RECEIPTS_DIR = RUN_DIR / "runtime_receipts"


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _p95(vals: list[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil(0.95 * len(s))) - 1))
    return round(float(s[idx]), 4)


def compute_separated_cluster_bootstrap(
    cand_by_case: dict[str, list[float]],
    base_by_case: dict[str, list[float]],
    *,
    case_ids: list[str] | None = None,
    seed: int = 20261205,
    n_boot: int = 4000,
) -> dict[str, Any]:
    """Paired cluster-aware bootstrap separating `p95_ratio`, `mean_ratio`, and `paired_per_case_ratio` strictly."""
    cids = sorted(case_ids if case_ids is not None else (set(cand_by_case) & set(base_by_case)))
    c_clusters: list[list[float]] = []
    b_clusters: list[list[float]] = []
    per_case_ratios: list[float] = []
    for cid in cids:
        cv = cand_by_case.get(cid) or []
        bv = base_by_case.get(cid) or []
        if not cv or not bv:
            continue
        c_clusters.append(cv)
        b_clusters.append(bv)
        per_case_ratios.append(statistics.mean(cv) / max(1e-6, statistics.mean(bv)))

    n_cl = len(c_clusters)
    if n_cl == 0:
        return {"clusters": 0, "p95_ratio": 1.0, "p95_paired_ci_95": [1.0, 1.0], "mean_ratio": 1.0, "mean_paired_ci_95": [1.0, 1.0]}

    c_flat = [x for cl in c_clusters for x in cl]
    b_flat = [x for cl in b_clusters for x in cl]
    pt_cand_p95 = _p95(c_flat)
    pt_base_p95 = _p95(b_flat)
    pt_p95_ratio = round(pt_cand_p95 / max(1e-6, pt_base_p95), 4)
    pt_cand_mean = round(statistics.mean(c_flat), 4)
    pt_base_mean = round(statistics.mean(b_flat), 4)
    pt_mean_ratio = round(pt_cand_mean / max(1e-6, pt_base_mean), 4)
    pt_pair_ratio = round(statistics.mean(per_case_ratios), 4)

    rng = random.Random(seed)
    boot_p95: list[float] = []
    boot_mean: list[float] = []
    boot_pair: list[float] = []
    for _ in range(n_boot):
        idxs = [rng.randrange(n_cl) for _ in range(n_cl)]
        bc_vals = [x for i in idxs for x in c_clusters[i]]
        bb_vals = [x for i in idxs for x in b_clusters[i]]
        boot_p95.append(_p95(bc_vals) / max(1e-6, _p95(bb_vals)))
        boot_mean.append((sum(bc_vals) / max(1, len(bc_vals))) / max(1e-6, (sum(bb_vals) / max(1, len(bb_vals)))))
        boot_pair.append(sum(per_case_ratios[i] for i in idxs) / n_cl)

    boot_p95.sort()
    boot_mean.sort()
    boot_pair.sort()
    lo_i = max(0, int(0.025 * n_boot))
    hi_i = min(n_boot - 1, int(0.975 * n_boot))
    return {
        "clusters": n_cl,
        "samples_per_arm": len(c_flat),
        "cand_p95_ms": pt_cand_p95,
        "base_p95_ms": pt_base_p95,
        "p95_ratio": pt_p95_ratio,
        "p95_paired_ci_95": [round(boot_p95[lo_i], 4), round(boot_p95[hi_i], 4)],
        "cand_mean_ms": pt_cand_mean,
        "base_mean_ms": pt_base_mean,
        "mean_ratio": pt_mean_ratio,
        "mean_paired_ci_95": [round(boot_mean[lo_i], 4), round(boot_mean[hi_i], 4)],
        "paired_per_case_ratio_mean": pt_pair_ratio,
        "paired_per_case_ratio_ci_95": [round(boot_pair[lo_i], 4), round(boot_pair[hi_i], 4)],
    }


def _v5_fac(pol: P.ConstructionPolicy):
    return lambda _f, _g, _m: P.PolicyGuide(
        policy=pol, beta=0.5, first_plan_only=True, goal_scoped_first_plan_only=False,
        rekey_frontier_on_stop=True, stall_expansions=24, warmup_m0_expansions=0, share_operator_results=True,
    )


def _rel98_fac(pol: P.ConstructionPolicy):
    return lambda _f, _g, _m: P.PolicyGuide(
        policy=pol, beta=0.75, first_plan_only=False, goal_scoped_first_plan_only=True,
        rekey_frontier_on_stop=True, stall_expansions=36, warmup_m0_expansions=0, share_operator_results=True,
        fast_linear_scoring=True, skip_single_candidate=True, local_offset_only=True,
        calibrated_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=1.5,
        enforce_trained_domain_guard=False, mixed_domain_mode="selective_normalized",
    )


class _HostCpuSampler:
    """Continuous 0.5s background host CPU monitor (never alters external processes)."""

    def __init__(self, interval_s: float = 0.5) -> None:
        self.interval_s = interval_s
        self.samples: list[dict[str, Any]] = []
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        prev_h = SC.read_host_counters()
        prev_c = time.process_time()
        while not self._stop.wait(self.interval_s):
            cur_h = SC.read_host_counters()
            cur_c = time.process_time()
            st = SC.compute_host_window_stats(prev_h, cur_h, proc_cpu_s=max(0.0, cur_c - prev_c))
            if st.get("estimated_background_cpu_pct") is not None:
                self.samples.append(st)
            prev_h, prev_c = cur_h, cur_c

    def stop(self) -> dict[str, Any]:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)
        bg = [float(s["estimated_background_cpu_pct"]) for s in self.samples if s.get("estimated_background_cpu_pct") is not None]
        tot = [float(s["total_host_cpu_pct"]) for s in self.samples if s.get("total_host_cpu_pct") is not None]
        return {
            "sample_count": len(bg),
            "sampling_interval_s": self.interval_s,
            "mean_background_cpu_pct": round(statistics.mean(bg), 2) if bg else None,
            "max_background_cpu_pct": round(max(bg), 2) if bg else None,
            "mean_total_host_cpu_pct": round(statistics.mean(tot), 2) if tot else None,
            "threshold_pct": 15.0,
            "qualified_le_15_pct": (bg is not None and bool(bg) and statistics.mean(bg) <= 15.0),
        }


def _run_interleaved_suite(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    arms: list[tuple[str, str, Any, bool]],
    *,
    rounds: int,
    max_plans: int,
    include_student_projection: bool,
) -> dict[str, Any]:
    wall_by_arm: dict[str, dict[str, list[float]]] = {a[0]: {it["case_id"]: [] for it in items} for a in arms}
    plans_by_arm: dict[str, dict[str, list[int]]] = {a[0]: {it["case_id"]: [] for it in items} for a in arms}
    solved_by_arm: dict[str, dict[str, int]] = {a[0]: {it["case_id"]: 0 for it in items} for a in arms}
    exp_by_arm: dict[str, list[int]] = {a[0]: [] for a in arms}

    # Warmup (3 items x each arm)
    for _aname, eng, fac, reuse_c in arms:
        bd_w = SearchBudget(max_plans=max_plans, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, reuse_verified_proof_fragments=reuse_c, **P.SEARCH_ENGINES[eng])
        for it in items[:3]:
            g = fac(it["frame"], it["goal_specs"], max_plans) if fac is not None else None
            _ = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=bd_w)

    rng = random.Random(20261205 + max_plans)
    for _r in range(rounds):
        order = list(arms)
        rng.shuffle(order)
        for aname, eng, fac, reuse_c in order:
            bd = SearchBudget(
                max_plans=max_plans, max_depth=8, max_expanded_states=250, max_candidate_operators=600,
                max_wall_clock_ms=2500.0, reuse_verified_proof_fragments=reuse_c, **P.SEARCH_ENGINES[eng],
            )
            for it in items:
                g = fac(it["frame"], it["goal_specs"], max_plans) if fac is not None else None
                t0 = time.perf_counter()
                res = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
                if include_student_projection and res.status == "GOAL_VERIFIED" and res.plans:
                    bun = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
                    _sb = project_student_facing_construction_bundle(bun)
                dt_ms = (time.perf_counter() - t0) * 1000.0
                cid = it["case_id"]
                wall_by_arm[aname][cid].append(dt_ms)
                plans_by_arm[aname][cid].append(len(res.plans))
                if res.status == "GOAL_VERIFIED":
                    solved_by_arm[aname][cid] += 1
                exp_by_arm[aname].append(int((res.telemetry or {}).get("expanded_states") or 0))

    base_name = arms[0][0]
    summaries: dict[str, Any] = {}
    for aname, _eng, _fac, _rc in arms:
        all_w = [x for arr in wall_by_arm[aname].values() for x in arr]
        all_cmp = compute_separated_cluster_bootstrap(wall_by_arm[aname], wall_by_arm[base_name]) if aname != base_name else None
        matched_ids = [
            it["case_id"]
            for it in items
            if statistics.median(plans_by_arm[aname][it["case_id"]]) == statistics.median(plans_by_arm[base_name][it["case_id"]])
        ]
        diff_ids = [it["case_id"] for it in items if it["case_id"] not in set(matched_ids)]
        matched_cmp = (
            compute_separated_cluster_bootstrap(wall_by_arm[aname], wall_by_arm[base_name], case_ids=matched_ids)
            if (aname != base_name and matched_ids)
            else None
        )
        summaries[aname] = {
            "cases": len(items),
            "rounds": rounds,
            "total_verified_plan_slots": sum(sum(v) for v in plans_by_arm[aname].values()),
            "mean_expanded_states": round(statistics.mean(exp_by_arm[aname]), 3),
            "mean_ms": round(statistics.mean(all_w), 3),
            "p95_ms": _p95(all_w),
            "vs_baseline_all_cases": all_cmp,
            "plan_count_matched_cases_count": len(matched_ids),
            "plan_count_differing_case_ids": diff_ids,
            "vs_baseline_plan_count_matched": matched_cmp,
        }
    return summaries


def _run_concurrency_and_cancel(planner: DynamicConstructionPlanner, items: list[dict[str, Any]], pol_rel98: P.ConstructionPolicy) -> dict[str, Any]:
    concurrency: dict[str, Any] = {}
    sample = items[:12]
    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])

    def _one(it: dict[str, Any]) -> tuple[str, str, int]:
        lp = DynamicConstructionPlanner(mode="v2")
        r = P.plan_with_policy_fallback(lp, policy_guide=_rel98_fac(pol_rel98)(it["frame"], it["goal_specs"], 3), frame=it["frame"], goal_specs=it["goal_specs"], budget=bd)
        return it["case_id"], r.status, len(r.plans)

    for w in (1, 2, 4):
        t0 = time.perf_counter()
        if w == 1:
            outs = [_one(it) for it in sample]
        else:
            with ThreadPoolExecutor(max_workers=w) as ex:
                outs = list(ex.map(_one, sample))
        wall_s = max(1e-6, time.perf_counter() - t0)
        solved_ok = sum(1 for it, (_c, st, pls) in zip(sample, outs) if (not it["expected_positive"]) or (st == "GOAL_VERIFIED" and pls >= 1))
        concurrency[f"workers_{w}"] = {
            "cases": len(sample),
            "elapsed_s": round(wall_s, 4),
            "throughput_cases_per_s": round(len(sample) / wall_s, 2),
            "expected_outcomes_preserved": f"{solved_ok}/{len(sample)}",
        }

    # Cancellation / timeout -> immediate recovery
    pos_it = next(it for it in sample if it["expected_positive"])
    bd_to = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=0.001, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    r_to = planner.plan(frame=pos_it["frame"], goal_specs=pos_it["goal_specs"], budget=bd_to)
    r_rec = planner.plan(frame=pos_it["frame"], goal_specs=pos_it["goal_specs"], budget=bd)
    return {
        "concurrency": concurrency,
        "cancellation_recovery": {
            "tiny_deadline_status": r_to.status,
            "tiny_deadline_failed_closed": r_to.status != "GOAL_VERIFIED",
            "immediate_recovery_status": r_rec.status,
            "recovered_cleanly": r_rec.status == "GOAL_VERIFIED" and len(r_rec.plans) >= 1,
        },
    }


def main() -> int:
    RECEIPTS_DIR.mkdir(parents=True, exist_ok=True)
    pol_v5 = P.load_policy_artifact(BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH, expected_sha256=P.DEFAULT_MODEL2_POLICY_SHA256)
    pol_rel98 = P.load_policy_artifact(BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)
    planner = DynamicConstructionPlanner(mode="v2")

    # 1. Historical M4 Exact Workload (`ad_fresh_representative` + `Prospective_75`)
    cohorts = C01._load_all_eval_cohorts()
    m4_items = [
        {
            "case_id": it["case_id"],
            "cohort": cname,
            "expected_positive": bool(it.get("expected_positive", True)),
            "frame": it["frame"],
            "goal_specs": tuple(it["goal_specs"]),
        }
        for cname in ("ad_fresh_representative", "Prospective_75")
        for it in cohorts[cname]
    ]
    m4_arms = [
        ("v5_shipped_optimized", "optimized", _v5_fac(pol_v5), False),
        ("m0_s2_certified_deep", "optimized-s2-deep-prereq-certified", None, False),
        ("certified_rel98_m4", "optimized-deep-prereq-certified", _rel98_fac(pol_rel98), False),
        ("unified_rel98_consolidated", "optimized-s2-deep-prereq-certified", _rel98_fac(pol_rel98), False),
    ]

    # 2. Win32 Final 5-Round Interleaved 24-case Cross-Domain + Student Bundle Workload
    wl24 = C3P.build_24_workload()
    win32_arms = [
        ("v5_shipped_optimized", "optimized", _v5_fac(pol_v5), False),
        ("Arm6_Certified_Rel98", "optimized-deep-prereq-certified", _rel98_fac(pol_rel98), False),
        ("Arm7_S2Cert_Rel98_ReplayCache", "optimized-s2-deep-prereq-certified", _rel98_fac(pol_rel98), True),
        ("unified_rel98_consolidated", "optimized-s2-deep-prereq-certified", _rel98_fac(pol_rel98), False),
    ]

    sampler = _HostCpuSampler(interval_s=0.5)
    sampler.start()
    try:
        print(f"[Cycle3 Win32] Running Historical M4 exact workload (n={len(m4_items)}, rounds=5)...", flush=True)
        m4_mp1 = _run_interleaved_suite(planner, m4_items, m4_arms, rounds=5, max_plans=1, include_student_projection=False)
        m4_mp3 = _run_interleaved_suite(planner, m4_items, m4_arms, rounds=5, max_plans=3, include_student_projection=False)

        print(f"[Cycle3 Win32] Running Final 5-Round 24-case Cross-Domain + Student Bundle (rounds=5)...", flush=True)
        w24_mp1 = _run_interleaved_suite(planner, wl24, win32_arms, rounds=5, max_plans=1, include_student_projection=True)
        w24_mp3 = _run_interleaved_suite(planner, wl24, win32_arms, rounds=5, max_plans=3, include_student_projection=True)

        conc_cancel = _run_concurrency_and_cancel(planner, wl24, pol_rel98)
    finally:
        host_stats = sampler.stop()

    host_ok = bool(host_stats.get("qualified_le_15_pct"))

    # Statistical honesty gate on Win32
    m4_mp1_ci = m4_mp1["unified_rel98_consolidated"]["vs_baseline_all_cases"]
    m4_mp3_ci = m4_mp3["unified_rel98_consolidated"]["vs_baseline_all_cases"]
    w24_mp1_ci = w24_mp1["unified_rel98_consolidated"]["vs_baseline_all_cases"]
    w24_mp3_ci = w24_mp3["unified_rel98_consolidated"]["vs_baseline_all_cases"]

    if not host_ok:
        win32_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
    elif (
        m4_mp1_ci["p95_paired_ci_95"][1] <= 1.05
        and m4_mp3_ci["p95_paired_ci_95"][1] <= 1.05
        and w24_mp1_ci["p95_paired_ci_95"][1] <= 1.05
        and w24_mp3_ci["p95_paired_ci_95"][1] <= 1.05
    ):
        win32_verdict = "RUNTIME_NON_INFERIORITY_QUALIFIED_WIN32"
    elif (
        m4_mp1_ci["p95_paired_ci_95"][1] <= 1.05
        and w24_mp1_ci["p95_paired_ci_95"][1] <= 1.05
        and w24_mp3_ci["p95_paired_ci_95"][1] > 1.05
    ):
        win32_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE"
    else:
        win32_verdict = "RUNTIME_NON_INFERIORITY_INCONCLUSIVE" if m4_mp3_ci["mean_ratio"] <= 1.05 else "RUNTIME_LATENCY_REGRESSION"

    receipt = {
        "schema_version": "cicesq-cycle3-win32-runtime/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "host_background_cpu": host_stats,
        "historical_m4_workload": {
            "cases": len(m4_items),
            "max_plans_1": m4_mp1,
            "max_plans_3": m4_mp3,
        },
        "win32_5round_cross_domain_student_workload": {
            "cases": len(wl24),
            "max_plans_1": w24_mp1,
            "max_plans_3": w24_mp3,
        },
        **conc_cancel,
        "win32_qualification_verdict": win32_verdict,
    }
    _assert_zero_paths(receipt, "cycle3_win32_runtime_receipt.json")
    out_p = RECEIPTS_DIR / "cycle3_win32_runtime_receipt.json"
    out_p.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Win32 RT DONE | verdict={win32_verdict} | bg_cpu={host_stats['mean_background_cpu_pct']}% | "
        f"M4_mp1 p95_ratio={m4_mp1_ci['p95_ratio']} {m4_mp1_ci['p95_paired_ci_95']} | "
        f"M4_mp3 p95_ratio={m4_mp3_ci['p95_ratio']} {m4_mp3_ci['p95_paired_ci_95']} | "
        f"W24_mp3 p95_ratio={w24_mp3_ci['p95_ratio']} {w24_mp3_ci['p95_paired_ci_95']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
