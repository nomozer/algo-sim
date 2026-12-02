# -*- coding: utf-8 -*-
"""Cycle 0 (Phase G1-G3): Matched Reproduction of M0 vs Adaptive V5 vs Adaptive V6.

Separates unprofiled production-like wall-clock measurement from diagnostic profiled
measurement and checks both `max_plans=3` and `max_plans=1` across Prospective-75,
S2_48, Bridged D144+LFA12, and Eval-94.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import gc
import json
import os
from pathlib import Path
import statistics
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

import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_model2_v6_campaign as V6  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402


def _run_suite_unprofiled(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    mk_guide: Any,
    max_plans: int,
) -> dict[str, Any]:
    times: list[float] = []
    per_case: dict[str, tuple[int, float]] = {}
    calls = skips = 0
    for it in items:
        g = mk_guide()
        t0 = time.perf_counter()
        res = P.plan_with_policy_fallback(
            planner,
            policy_guide=g,
            frame=it["frame"],
            goal_specs=it["goal_specs"],
            budget=SearchBudget(max_plans=max_plans, enable_phase_profiling=False, **P.OPTIMIZED_S2_SEARCH_FLAGS),
        )
        ms = (time.perf_counter() - t0) * 1000.0
        times.append(ms)
        per_case[it["case_id"]] = (int(res.telemetry.get("expanded_states") or 0), round(ms, 3))
        if g is not None:
            calls += g.calls
            skips += g.skipped_calls
    return {"times": times, "per_case": per_case, "calls": calls, "skips": skips}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument(
        "--out",
        type=Path,
        default=Path(r"D:\tmp\axo-session2-ms-intel\repro_v5_v6.json"),
    )
    args = ap.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)

    planner = DynamicConstructionPlanner(mode="v2")
    v5_pol = P.load_policy_artifact(PF.V5_ABS_PATH, expected_sha256=PF.V5_SHA256)
    v6_path = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
    v6_pol = P.load_policy_artifact(v6_path, expected_sha256="28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0")

    _, eval_items, _ = V6.build_disjoint_v6_splits(seed=20261202, per_family=8)
    suites = {
        "Prospective_75": PF._load_p75_items(),
        "S2_48": PF._load_s2_items(),
        "Bridged_D144_DC_and_LFA12": PF._load_bridged_text_items()[0],
        "Eval_94": eval_items,
    }
    arms = [
        ("M0", lambda: None),
        ("Adaptive_V5", lambda: P.PolicyGuide(policy=v5_pol, beta=0.5, first_plan_only=True, stall_expansions=24, share_operator_results=True, fast_linear_scoring=False, skip_single_candidate=False)),
        ("Adaptive_V6", lambda: P.PolicyGuide(policy=v6_pol, beta=0.5, first_plan_only=True, stall_expansions=24, share_operator_results=True, fast_linear_scoring=True, skip_single_candidate=True)),
    ]

    # Warmup
    _ = _run_suite_unprofiled(planner, suites["S2_48"][:12], arms[1][1], 3)

    round_p95: dict[str, dict[str, list[float]]] = {s: {a: [] for a, _ in arms} for s in suites}
    round_fp_p95: dict[str, dict[str, list[float]]] = {s: {a: [] for a, _ in arms} for s in suites}
    all_case_full_ms: dict[str, dict[str, dict[str, list[float]]]] = {s: {a: {} for a, _ in arms} for s in suites}
    last_case_info: dict[str, dict[str, Any]] = {s: {} for s in suites}

    for rnd in range(max(1, int(args.rounds))):
        t_r = time.perf_counter()
        order = [arms[(i + rnd) % len(arms)] for i in range(len(arms))]
        for aname, mk in order:
            for sname, items in suites.items():
                gc.collect()
                r_full = _run_suite_unprofiled(planner, items, mk, 3)
                r_fp = _run_suite_unprofiled(planner, items, mk, 1)
                round_p95[sname][aname].append(V6._pct(r_full["times"], 95.0))
                round_fp_p95[sname][aname].append(V6._pct(r_fp["times"], 95.0))
                for cid, (ex, ms) in r_full["per_case"].items():
                    all_case_full_ms[sname][aname].setdefault(cid, []).append(ms)
                last_case_info[sname][aname] = (r_full["per_case"], r_fp["per_case"], r_full["calls"], r_full["skips"])
        print(f"[repro] round {rnd + 1}/{args.rounds} finished in {time.perf_counter() - t_r:.1f}s", flush=True)

    unprofiled_out: dict[str, Any] = {}
    for sname in suites:
        s_dict: dict[str, Any] = {}
        for aname, _ in arms:
            pc_full, pc_fp, calls, skips = last_case_info[sname][aname]
            s_dict[aname] = {
                "full_p95_rounds_ms": round_p95[sname][aname],
                "full_p95_median_ms": round(statistics.median(round_p95[sname][aname]), 3),
                "fp_p95_rounds_ms": round_fp_p95[sname][aname],
                "fp_p95_median_ms": round(statistics.median(round_fp_p95[sname][aname]), 3),
                "fp_exp_mean": round(statistics.mean(v[0] for v in pc_fp.values()), 4),
                "full_exp_mean": round(statistics.mean(v[0] for v in pc_full.values()), 4),
                "full_calls": calls,
                "full_skips": skips,
            }
        v5_pc = all_case_full_ms[sname]["Adaptive_V5"]
        v6_pc = all_case_full_ms[sname]["Adaptive_V6"]
        v5_exp = last_case_info[sname]["Adaptive_V5"][0]
        v6_exp = last_case_info[sname]["Adaptive_V6"][0]
        diffs = sorted(
            [
                {
                    "case_id": cid,
                    "v6_minus_v5_median_ms": round(statistics.median(v6_pc[cid]) - statistics.median(v5_pc[cid]), 3),
                    "v5_median_ms": round(statistics.median(v5_pc[cid]), 3),
                    "v6_median_ms": round(statistics.median(v6_pc[cid]), 3),
                    "v5_full_exp": v5_exp[cid][0],
                    "v6_full_exp": v6_exp[cid][0],
                }
                for cid in v5_pc
            ],
            key=lambda x: -x["v6_minus_v5_median_ms"],
        )
        s_dict["top_v6_slower_than_v5"] = diffs[:8]
        unprofiled_out[sname] = s_dict

    profiled_out: dict[str, Any] = {}
    for sname, items in suites.items():
        profiled_out[sname] = {}
        for aname, mk in arms:
            sums: dict[str, float] = {}
            gt_sums = {"policy_ms": 0.0, "feature_ms": 0.0, "infer_ms": 0.0, "gate_ms": 0.0, "calls": 0, "skips": 0}
            for it in items:
                g = mk()
                res = P.plan_with_policy_fallback(
                    planner,
                    policy_guide=g,
                    frame=it["frame"],
                    goal_specs=it["goal_specs"],
                    budget=SearchBudget(max_plans=3, enable_phase_profiling=True, **P.OPTIMIZED_S2_SEARCH_FLAGS),
                )
                pp = res.telemetry.get("phase_profile") or {}
                for k, v in pp.items():
                    if isinstance(v, (int, float)):
                        sums[k] = sums.get(k, 0.0) + float(v)
                if g is not None:
                    gt = g.telemetry()
                    gt_sums["policy_ms"] += gt["policy_ms_total"]
                    gt_sums["feature_ms"] += gt["feature_ms_total"]
                    gt_sums["infer_ms"] += gt["inference_ms_total"]
                    gt_sums["gate_ms"] += gt["gate_ms_total"]
                    gt_sums["calls"] += gt["calls"]
                    gt_sums["skips"] += gt["skipped_calls"]
            n = max(1, len(items))
            profiled_out[sname][aname] = {
                "phase_mean_ms": {k: round(v / n, 4) for k, v in sorted(sums.items())},
                "guide_totals": {k: round(v, 3) if isinstance(v, float) else v for k, v in gt_sums.items()},
            }

    doc = {
        "schema_version": "v5-v6-latency-reproduction/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rounds_unprofiled": args.rounds,
        "unprofiled": unprofiled_out,
        "profiled_diagnostic": profiled_out,
    }
    args.out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote", args.out)
    for sname, sdict in unprofiled_out.items():
        print(
            sname,
            "M0:", sdict["M0"]["full_p95_median_ms"],
            "V5:", sdict["Adaptive_V5"]["full_p95_median_ms"],
            "V6:", sdict["Adaptive_V6"]["full_p95_median_ms"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
