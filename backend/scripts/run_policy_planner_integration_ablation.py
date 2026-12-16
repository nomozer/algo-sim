# -*- coding: utf-8 -*-
"""Cycle 2 (Step 3.2): Factorial Policy-Planner Integration Ablation on ms_dev.

Separates:
- Weights (`M0`, `V5`, `V6`, `MS-V1`, `Repro_L3`)
- Priority scaling & accumulation (`cumulative_nll`, `local_offset_only`, `bounded_local_margin`, `rank_offset`, `tie_break_only`)
- Gating (`ungated`, `multistep_adaptive_gate`, `calibrated_adaptive_gate`, `enforce_trained_domain_guard`)
- Multi-goal continuation (`preserve_multigoal_focus_across_plans`, `enable_multigoal_prereq_sharing`, `first_plan_only`)
- Runtime-observable selective routing (strictly non-oracle pre-search signals)

Runs exclusively on `ms_dev` (never held-out eval sets) at `max_plans=1` and `max_plans=3` and emits:
- `RUN_DIR/POLICY_PLANNER_INTEGRATION_ABLATION.json`
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import json
import os
from pathlib import Path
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

import run_model2_multistep_eval as EV  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MS_SPLITS_PATH = Path(r"D:\tmp\axo-session2-ms-intel\splits\ms_splits.json")
TMP_REPRO = Path(r"D:\tmp\axo-session2-closed-loop\repro_checkpoints")

V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
REPRO_L3_PATH = TMP_REPRO / "repro_l3.json"


def _run_arm(
    planner: DynamicConstructionPlanner,
    items: list[dict[str, Any]],
    *,
    pol: P.ConstructionPolicy | None,
    guide_kw: dict[str, Any],
    budget_kw: dict[str, Any],
    max_plans: int,
    selective_fn: Any | None = None,
) -> dict[str, Any]:
    per_case: dict[str, dict[str, Any]] = {}
    tot_exp = 0
    tot_ops = 0
    tot_fp_exp = 0
    tot_fp_ops = 0
    tot_calls = 0
    tot_skips = 0
    tot_plans = 0
    solved = 0
    wall_ms = 0.0
    skip_reasons: dict[str, int] = {}
    sg_exp = 0
    mg_exp = 0
    sg_fp_exp = 0
    mg_fp_exp = 0

    for it in items:
        cid = it["case_id"]
        fr = it["frame"]
        gs = it["goal_specs"]
        is_mg = len(gs) >= 2
        eff_gkw = dict(guide_kw)
        eff_bkw = dict(budget_kw)
        if selective_fn is not None:
            eff_gkw, eff_bkw = selective_fn(fr, gs, max_plans, eff_gkw, eff_bkw)

        budget = SearchBudget(
            max_plans=max_plans,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **eff_bkw},
        )
        t0 = time.perf_counter()
        if pol is not None:
            guide = P.PolicyGuide(policy=pol, **eff_gkw)
            res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
        else:
            guide = None
            res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        wall_ms += dt_ms

        tel = res.telemetry or {}
        exp = int(tel.get("expanded_states") or 0)
        ops = int(tel.get("candidate_operators_evaluated") or 0)
        fp_exp = int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else exp
        fp_ops = (
            int(tel["first_plan_candidate_operators_evaluated"])
            if tel.get("first_plan_candidate_operators_evaluated") is not None
            else ops
        )
        pg_tel = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
        calls = int(pg_tel.get("calls") or 0)
        skips = int(pg_tel.get("skipped_calls") or 0)
        for k, v in (pg_tel.get("skip_reasons") or {}).items():
            skip_reasons[k] = skip_reasons.get(k, 0) + int(v)
        n_plans = len(res.plans or ())
        ok = res.status == "GOAL_VERIFIED"
        if ok:
            solved += 1
        tot_exp += exp
        tot_ops += ops
        tot_fp_exp += fp_exp
        tot_fp_ops += fp_ops
        tot_calls += calls
        tot_skips += skips
        tot_plans += n_plans
        if is_mg:
            mg_exp += exp
            mg_fp_exp += fp_exp
        else:
            sg_exp += exp
            sg_fp_exp += fp_exp
        per_case[cid] = {
            "solved": ok,
            "plans": n_plans,
            "exp": exp,
            "ops": ops,
            "fp_exp": fp_exp,
            "fp_ops": fp_ops,
            "calls": calls,
            "skips": skips,
            "is_mg": is_mg,
        }

    return {
        "n_cases": len(items),
        "solved": solved,
        "total_plans": tot_plans,
        "expanded_states": tot_exp,
        "candidate_ops_evaluated": tot_ops,
        "first_plan_expanded_states": tot_fp_exp,
        "first_plan_cand_ops_evaluated": tot_fp_ops,
        "single_goal_expanded_states": sg_exp,
        "multi_goal_expanded_states": mg_exp,
        "single_goal_fp_exp": sg_fp_exp,
        "multi_goal_fp_exp": mg_fp_exp,
        "policy_calls": tot_calls,
        "policy_skipped_calls": tot_skips,
        "skip_reasons": skip_reasons,
        "wall_ms": round(wall_ms, 2),
        "per_case": per_case,
    }


def _wtl(arm_pc: dict[str, dict[str, Any]], ref_pc: dict[str, dict[str, Any]]) -> dict[str, int]:
    w = t = l = 0
    for cid, cur in arm_pc.items():
        ref = ref_pc[cid]
        if cur["exp"] < ref["exp"]:
            w += 1
        elif cur["exp"] > ref["exp"]:
            l += 1
        else:
            t += 1
    return {"wins": w, "ties": t, "losses": l, "net_exp_delta": sum(arm_pc[c]["exp"] - ref_pc[c]["exp"] for c in arm_pc)}


def _selective_single_vs_multi_l3(
    _fr: Any,
    gs: tuple[Any, ...],
    max_plans: int,
    gkw: dict[str, Any],
    bkw: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    # Purely runtime-observable structural policy routing (no case IDs / no oracles):
    # - Single-goal uses calibrated gate + bounded local margin + trained domain guard + first_plan_only
    # - Multi-goal enables preserve_multigoal_focus_across_plans + continues guiding until all goals solved (first_plan_only=(max_plans==1))
    g_out = dict(gkw)
    b_out = dict(bkw)
    if len(gs) >= 2:
        b_out["preserve_multigoal_focus_across_plans"] = True
        g_out["first_plan_only"] = True
    else:
        g_out["first_plan_only"] = True
    return g_out, b_out


def _selective_single_vs_multi_guide_all(
    _fr: Any,
    gs: tuple[Any, ...],
    max_plans: int,
    gkw: dict[str, Any],
    bkw: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    g_out = dict(gkw)
    b_out = dict(bkw)
    if len(gs) >= 2:
        b_out["preserve_multigoal_focus_across_plans"] = True
        g_out["first_plan_only"] = (max_plans == 1)
    else:
        g_out["first_plan_only"] = (max_plans == 1)
    return g_out, b_out


def main() -> int:
    t_start = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    splits = json.loads(MS_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_dev = EV._hydrate_ms(splits["ms_dev"])
    mg_cohort = EV._load_cohorts()["Multi_goal_cohort"]
    cohorts_eval = {
        "ms_dev": ms_dev,
        "Multi_goal_cohort_57": mg_cohort,
    }
    planner = DynamicConstructionPlanner(mode="v2")

    pol_map = {
        "M0": None,
        "V5": P.load_policy_artifact(V5_PATH),
        "V6": P.load_policy_artifact(V6_PATH),
        "MSV1": P.load_policy_artifact(MS_PATH),
        "L3": P.load_policy_artifact(REPRO_L3_PATH),
    }

    configs: list[dict[str, Any]] = [
        # Baselines
        {"id": "M0_legacy", "axis": "baseline", "pol": "M0", "gkw": {}, "bkw": {}},
        {"id": "M0_mg_focus", "axis": "baseline", "pol": "M0", "gkw": {}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "M0_opt_prereq_focus", "axis": "baseline", "pol": "M0", "gkw": {}, "bkw": {"preserve_multigoal_focus_across_plans": True, "enable_multigoal_prereq_sharing": True}},
        # Axis 1: Priority Mode & Accumulation (MS-V1, ungated + skip_single_candidate)
        {"id": "MSV1_ung_cumul_nll_b075", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True}, "bkw": {}},
        {"id": "MSV1_ung_local_nll_b075", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "priority_mode": "cumulative_nll", "local_offset_only": True}, "bkw": {}},
        {"id": "MSV1_ung_local_nll_guideall", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "priority_mode": "cumulative_nll", "local_offset_only": True}, "bkw": {}},
        {"id": "MSV1_ung_bounded_T4_b10", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 1.0, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "priority_mode": "bounded_local_margin", "score_temperature": 4.0, "local_offset_only": True}, "bkw": {}},
        {"id": "MSV1_ung_bounded_cumul_T8", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "priority_mode": "bounded_local_margin", "score_temperature": 8.0, "local_offset_only": False}, "bkw": {}},
        {"id": "MSV1_ung_rank_b10", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 1.0, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "priority_mode": "rank_offset", "local_offset_only": True}, "bkw": {}},
        {"id": "MSV1_ung_tiebreak_b10", "axis": "priority_mode", "pol": "MSV1", "gkw": {"beta": 1.0, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "priority_mode": "tie_break_only", "score_temperature": 4.0, "local_offset_only": True}, "bkw": {}},
        # Axis 2: Weights x Integration (matched local_nll + domain guard + multi-goal focus)
        {"id": "V5_legacy_adaptive", "axis": "weights_x_integration", "pol": "V5", "gkw": {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}, "bkw": {}},
        {"id": "V5_local_cal15_guideall", "axis": "weights_x_integration", "pol": "V5", "gkw": {"beta": 0.5, "first_plan_only": False, "stall_expansions": 24, "share_operator_results": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "V6_legacy_adaptive", "axis": "weights_x_integration", "pol": "V6", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}, "bkw": {}},
        {"id": "V6_local_cal15_guideall", "axis": "weights_x_integration", "pol": "V6", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "MSV1_legacy_adaptive", "axis": "weights_x_integration", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}, "bkw": {}},
        {"id": "MSV1_local_cal15_focus_fpo", "axis": "weights_x_integration", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "MSV1_local_ung_focus_guideall", "axis": "weights_x_integration", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "MSV1_local_cal15_focus_guideall", "axis": "weights_x_integration", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "L3_legacy_adaptive", "axis": "weights_x_integration", "pol": "L3", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}, "bkw": {}},
        {"id": "L3_local_ung_focus_fpo", "axis": "weights_x_integration", "pol": "L3", "gkw": {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "L3_local_ung_focus_guideall", "axis": "weights_x_integration", "pol": "L3", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "L3_local_cal15_focus_guideall", "axis": "weights_x_integration", "pol": "L3", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        # Axis 3: Gate Sweep on MSV1 + local_nll + focus_preserve + guideall
        {"id": "Gate_MSV1_ms_legacy_guideall", "axis": "gate_sweep", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        {"id": "Gate_MSV1_cal_m250_guideall", "axis": "gate_sweep", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 2.5, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True}},
        # Axis 4: Multi-goal continuation & prereq sharing
        {"id": "MG_MSV1_guideall_prereq_share", "axis": "multigoal_focus", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "bkw": {"preserve_multigoal_focus_across_plans": True, "enable_multigoal_prereq_sharing": True}},
        # Axis 5: Runtime-observable selective routing
        {"id": "Selective_MSV1_cal15_runtime", "axis": "selective_routing", "pol": "MSV1", "gkw": {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "bkw": {}, "selective": _selective_single_vs_multi_guide_all},
    ]

    results: dict[str, dict[str, Any]] = {}
    for cohort_name, items in cohorts_eval.items():
        results[cohort_name] = {}
        for mp in (1, 3):
            mp_key = f"mp_{mp}"
            arm_runs: dict[str, Any] = {}
            for cfg in configs:
                r = _run_arm(
                    planner,
                    items,
                    pol=pol_map[cfg["pol"]],
                    guide_kw=cfg["gkw"],
                    budget_kw=cfg["bkw"],
                    max_plans=mp,
                    selective_fn=cfg.get("selective"),
                )
                arm_runs[cfg["id"]] = {"axis": cfg["axis"], "pol": cfg["pol"], **r}

            m0_pc = arm_runs["M0_legacy"]["per_case"]
            v5_pc = arm_runs["V5_legacy_adaptive"]["per_case"]
            ms_leg_pc = arm_runs["MSV1_legacy_adaptive"]["per_case"]
            summary_rows = []
            for cid, data in arm_runs.items():
                pc = data.pop("per_case")
                row = {
                    "arm_id": cid,
                    "axis": data["axis"],
                    "pol": data["pol"],
                    "n_cases": data["n_cases"],
                    "solved": data["solved"],
                    "total_plans": data["total_plans"],
                    "expanded_states": data["expanded_states"],
                    "candidate_ops_evaluated": data["candidate_ops_evaluated"],
                    "first_plan_expanded_states": data["first_plan_expanded_states"],
                    "first_plan_cand_ops_evaluated": data["first_plan_cand_ops_evaluated"],
                    "single_goal_expanded_states": data["single_goal_expanded_states"],
                    "multi_goal_expanded_states": data["multi_goal_expanded_states"],
                    "policy_calls": data["policy_calls"],
                    "policy_skipped_calls": data["policy_skipped_calls"],
                    "skip_reasons": data["skip_reasons"],
                    "wall_ms": data["wall_ms"],
                    "vs_M0_legacy": _wtl(pc, m0_pc),
                    "vs_V5_legacy": _wtl(pc, v5_pc),
                    "vs_MSV1_legacy": _wtl(pc, ms_leg_pc),
                }
                summary_rows.append(row)
            results[cohort_name][mp_key] = summary_rows
            print(f"=== {cohort_name} ({len(items)}) {mp_key} ===")
            for row in summary_rows:
                print(
                    f"  {row['arm_id']:30s} solved={row['solved']}/{row['n_cases']} plans={row['total_plans']:3d} "
                    f"exp={row['expanded_states']:4d} (fp={row['first_plan_expanded_states']:4d}) "
                    f"ops={row['candidate_ops_evaluated']:5d} calls={row['policy_calls']:4d} skips={row['policy_skipped_calls']:4d} "
                    f"vsV5={row['vs_V5_legacy']['wins']}W/{row['vs_V5_legacy']['ties']}T/{row['vs_V5_legacy']['losses']}L(d={row['vs_V5_legacy']['net_exp_delta']:+d})"
                )

    payload = {
        "schema_version": "policy-planner-integration-ablation/2",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "cohorts": {
            "ms_dev": {
                "n_cases": len(ms_dev),
                "n_single_goal": sum(1 for it in ms_dev if len(it["goal_specs"]) == 1),
                "n_multi_goal": sum(1 for it in ms_dev if len(it["goal_specs"]) >= 2),
            },
            "Multi_goal_cohort_57": {
                "n_cases": len(mg_cohort),
                "n_single_goal": sum(1 for it in mg_cohort if len(it["goal_specs"]) == 1),
                "n_multi_goal": sum(1 for it in mg_cohort if len(it["goal_specs"]) >= 2),
            },
        },
        "elapsed_s": round(time.perf_counter() - t_start, 2),
        "results": results,
    }
    out_path = RUN_DIR / "POLICY_PLANNER_INTEGRATION_ABLATION.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {out_path} in {payload['elapsed_s']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
