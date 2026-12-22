# -*- coding: utf-8 -*-
"""Cycle 0 / Phases B2-B4 & C1-C4: Historical Comparator Reproduction, Before/After Telemetry & Isolated Option B Evaluation.

Emits:
  RUN_DIR/DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json
  RUN_DIR/receipts/cycle0_comparator_repro_receipt.json
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import model2_experiment_dir, resolve_script_out_dir  # noqa: E402

import argparse
import collections
from datetime import datetime, timezone
import hashlib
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
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, _plan_footprint  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"adaptive-construction-policy-runtime-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_CL = model2_experiment_dir("closed-loop")
CL_SPLITS_PATH = TMP_CL / "splits/cl_fresh_splits.json"
MS_SPLITS_PATH = model2_experiment_dir("ms-intel") / "splits/ms_splits.json"

V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_V1_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
ARM6_93D_PATH = TMP_CL / "checkpoints/Arm6_DomainAware_SearchAware.json"
ARM6_ARCH_PATH = REPO_ROOT.parents[2] / ".superpowers/archives/session2-closed-loop-construction-policy-intelligence/data/checkpoints/Arm6_DomainAware_SearchAware.json"

V5_SHA = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
MS_V1_SHA = "e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294"
ARM6_SHA = "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f"


def _resolve_arm6_path() -> Path:
    if ARM6_93D_PATH.exists():
        return ARM6_93D_PATH
    if ARM6_ARCH_PATH.exists():
        return ARM6_ARCH_PATH
    raise FileNotFoundError("Arm6_DomainAware_SearchAware.json missing from both tmp and archive")


def _load_cohorts() -> dict[str, list[dict[str, Any]]]:
    cl_splits = json.loads(CL_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_splits = json.loads(MS_SPLITS_PATH.read_text(encoding="utf-8"))
    hist = EV._load_cohorts()
    out: dict[str, list[dict[str, Any]]] = {}

    for cname in ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout"):
        hydrated = []
        for sp in cl_splits[cname]:
            it = CT._hydrate_spec(sp)
            it["expected_positive"] = not bool(sp.get("expected_negative"))
            it["family"] = sp.get("family", it.get("family", cname))
            it["stratum"] = sp.get("stratum", cname)
            it["is_multigoal"] = len(it["goal_specs"]) >= 2
            hydrated.append(it)
        out[cname] = hydrated

    out["ms_dev"] = [{**it, "is_multigoal": len(it["goal_specs"]) >= 2} for it in EV._hydrate_ms(ms_splits["ms_dev"])]
    for cname in ("ms_final_eval", "Multi_goal_cohort", "Prospective_75"):
        out[cname] = [{**it, "is_multigoal": len(it["goal_specs"]) >= 2} for it in hist[cname]]
    return out


def _eval_case(
    planner: DynamicConstructionPlanner,
    it: dict[str, Any],
    pol: Any | None,
    guide_kw: dict[str, Any],
    budget_kw: dict[str, Any],
    max_plans: int,
    *,
    engine_flags: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ef = engine_flags if engine_flags is not None else P.OPTIMIZED_S2_SEARCH_FLAGS
    budget = SearchBudget(
        max_plans=max_plans,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **{**ef, **budget_kw},
    )
    fr, gs = it["frame"], it["goal_specs"]
    t0 = time.perf_counter()
    if pol is not None:
        guide = P.PolicyGuide(policy=pol, **guide_kw)
        res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
    else:
        guide = None
        res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
    wall_ms = (time.perf_counter() - t0) * 1000.0
    tel = res.telemetry or {}
    solved = res.status == "GOAL_VERIFIED"
    exp_pos = bool(it.get("expected_positive", True))
    footprints = [_plan_footprint(p.proof_graph) for p in (res.plans or ())]
    answers = [str(p.answer) for p in (res.plans or ())]
    return {
        "case_id": it["case_id"],
        "expected_positive": exp_pos,
        "is_multigoal": bool(len(gs) >= 2),
        "goal_count": len(gs),
        "status": res.status,
        "solved": solved,
        "wrong_served": (not exp_pos) and solved,
        "plans_count": len(res.plans or ()),
        "answers": answers,
        "footprints": footprints,
        "expanded_states": int(tel.get("expanded_states") or 0),
        "first_plan_expanded_states": int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else int(tel.get("expanded_states") or 0),
        "candidate_ops_evaluated": int(tel.get("candidate_operators_evaluated") or 0),
        "cand_ops_before_p1": int(tel.get("candidate_operators_evaluated_before_first_plan") or 0),
        "cand_ops_after_p1": int(tel.get("candidate_operators_evaluated_after_first_plan") or 0),
        "policy_calls": int((tel.get("policy_guidance") or {}).get("calls") or 0),
        "policy_calls_before_p1": int(tel.get("policy_calls_before_first_plan") or 0),
        "policy_calls_after_p1": int(tel.get("policy_calls_after_first_plan") or 0),
        "policy_skips": int((tel.get("policy_guidance") or {}).get("skipped_calls") or 0),
        "skip_reasons": dict((tel.get("policy_guidance") or {}).get("skip_reasons") or {}),
        "first_plan_elapsed_ms": tel.get("first_plan_elapsed_ms"),
        "post_first_plan_search_ms": float(tel.get("post_first_plan_search_ms") or 0.0),
        "first_plan_verification_ms": tel.get("first_plan_verification_ms"),
        "plan_milestones_ver_ms": [float(m.get("verification_ms") or 0.0) for m in (tel.get("plan_milestones") or ())],
        "wall_ms": wall_ms,
        "full_ms": float(tel.get("search_ms") or wall_ms),
    }


def _summarize_rows(rows: list[dict[str, Any]]) -> dict[str, Any]:
    solved_pos = [r for r in rows if r["expected_positive"] and r["solved"]]
    neg_rows = [r for r in rows if not r["expected_positive"]]
    return {
        "cases": len(rows),
        "positives": sum(1 for r in rows if r["expected_positive"]),
        "solved_positives": len(solved_pos),
        "negatives": len(neg_rows),
        "refused_negatives": sum(1 for r in neg_rows if not r["solved"]),
        "wrong_served": sum(1 for r in rows if r["wrong_served"]),
        "total_plans": sum(r["plans_count"] for r in rows),
        "expanded_states_sum": sum(r["expanded_states"] for r in rows),
        "first_plan_expanded_states_sum": sum(r["first_plan_expanded_states"] for r in rows),
        "candidate_ops_evaluated_sum": sum(r["candidate_ops_evaluated"] for r in rows),
        "cand_ops_before_p1_sum": sum(r["cand_ops_before_p1"] for r in rows),
        "cand_ops_after_p1_sum": sum(r["cand_ops_after_p1"] for r in rows),
        "policy_calls_sum": sum(r["policy_calls"] for r in rows),
        "policy_calls_before_p1_sum": sum(r["policy_calls_before_p1"] for r in rows),
        "policy_calls_after_p1_sum": sum(r["policy_calls_after_p1"] for r in rows),
        "policy_skips_sum": sum(r["policy_skips"] for r in rows),
        "post_first_plan_search_ms_sum": round(sum(r["post_first_plan_search_ms"] for r in rows), 2),
        "verification_ms_sum": round(sum(sum(r["plan_milestones_ver_ms"]) for r in rows), 2),
        "wall_ms_sum": round(sum(r["wall_ms"] for r in rows), 2),
    }


def _run_comparator_repro(
    planner: DynamicConstructionPlanner,
    cohorts: dict[str, list[dict[str, Any]]],
    policies: dict[str, Any],
) -> dict[str, Any]:
    comp_specs = [
        ("M0_legacy", None, {}, {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_C_Runtime_Adaptive_V5", policies["V5"], {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}, {"preserve_multigoal_focus_across_plans": False}),
        ("Selected_ClosedLoop_MS_V1_Integrated", policies["MS_V1"], {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, {"preserve_multigoal_focus_across_plans": True}),
        ("DomainAware_93d_Integrated", policies["93d"], {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, {"preserve_multigoal_focus_across_plans": True}),
    ]
    repro_cohorts = ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "Prospective_75")
    results: dict[str, Any] = {}
    for cname in repro_cohorts:
        results[cname] = {}
        items = cohorts[cname]
        for mp in (1, 3):
            results[cname][f"mp_{mp}"] = {}
            for arm_id, pol, gkw, bkw in comp_specs:
                rows = [_eval_case(planner, it, pol, gkw, bkw, mp) for it in items]
                results[cname][f"mp_{mp}"][arm_id] = _summarize_rows(rows)

    # Check exact historical targets from Phase B3
    checks = {
        "cl_fresh_final_eval_mp3_V5_968_178": (
            results["cl_fresh_final_eval"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]["expanded_states_sum"] == 968
            and results["cl_fresh_final_eval"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]["total_plans"] == 178
        ),
        "cl_fresh_final_eval_mp3_MSV1_771_178": (
            results["cl_fresh_final_eval"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]["expanded_states_sum"] == 771
            and results["cl_fresh_final_eval"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]["total_plans"] == 178
        ),
        "cl_fresh_final_eval_mp3_93d_776_178": (
            results["cl_fresh_final_eval"]["mp_3"]["DomainAware_93d_Integrated"]["expanded_states_sum"] == 776
            and results["cl_fresh_final_eval"]["mp_3"]["DomainAware_93d_Integrated"]["total_plans"] == 178
        ),
        "cl_fresh_hard_mp1_V5_365_MSV1_365_93d_303": (
            results["cl_fresh_hard_diagnostic"]["mp_1"]["Arm_C_Runtime_Adaptive_V5"]["expanded_states_sum"] == 365
            and results["cl_fresh_hard_diagnostic"]["mp_1"]["Selected_ClosedLoop_MS_V1_Integrated"]["expanded_states_sum"] == 365
            and results["cl_fresh_hard_diagnostic"]["mp_1"]["DomainAware_93d_Integrated"]["expanded_states_sum"] == 303
        ),
        "cl_fresh_hard_mp3_1021_624_653_99pl": (
            results["cl_fresh_hard_diagnostic"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]["expanded_states_sum"] == 1021
            and results["cl_fresh_hard_diagnostic"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]["expanded_states_sum"] == 624
            and results["cl_fresh_hard_diagnostic"]["mp_3"]["DomainAware_93d_Integrated"]["expanded_states_sum"] == 653
            and results["cl_fresh_hard_diagnostic"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]["total_plans"] == 99
            and results["cl_fresh_hard_diagnostic"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]["total_plans"] == 99
            and results["cl_fresh_hard_diagnostic"]["mp_3"]["DomainAware_93d_Integrated"]["total_plans"] == 99
        ),
        "prospective_75_mp3_V5_1732_144_MSV1_1826_142_93d_1809_144": (
            results["Prospective_75"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]["expanded_states_sum"] == 1732
            and results["Prospective_75"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]["total_plans"] == 144
            and results["Prospective_75"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]["expanded_states_sum"] == 1826
            and results["Prospective_75"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]["total_plans"] == 142
            and results["Prospective_75"]["mp_3"]["DomainAware_93d_Integrated"]["expanded_states_sum"] == 1809
            and results["Prospective_75"]["mp_3"]["DomainAware_93d_Integrated"]["total_plans"] == 144
        ),
    }

    # Verify actual product default `plan_for_advisor_mode` vs S2 search flags on Prospective_75
    prod_rows_mp3 = []
    for it in cohorts["Prospective_75"]:
        t0 = time.perf_counter()
        res = P.plan_for_advisor_mode(planner, "trained_policy", frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=3))
        wm = (time.perf_counter() - t0) * 1000.0
        tel = res.telemetry or {}
        prod_rows_mp3.append({
            "case_id": it["case_id"],
            "solved": res.status == "GOAL_VERIFIED",
            "plans_count": len(res.plans or ()),
            "expanded_states": int(tel.get("expanded_states") or 0),
            "policy_calls_before_p1": int(tel.get("policy_calls_before_first_plan") or 0),
            "policy_calls_after_p1": int(tel.get("policy_calls_after_first_plan") or 0),
            "wall_ms": wm,
        })
    product_default_p75 = {
        "search_engine_env_default": P.DEFAULT_SEARCH_ENGINE,
        "engine_flags": P.SEARCH_ENGINES[P.DEFAULT_SEARCH_ENGINE],
        "solved": sum(1 for r in prod_rows_mp3 if r["solved"]),
        "total_plans": sum(r["plans_count"] for r in prod_rows_mp3),
        "expanded_states_sum": sum(r["expanded_states"] for r in prod_rows_mp3),
        "policy_calls_before_p1_sum": sum(r["policy_calls_before_p1"] for r in prod_rows_mp3),
        "policy_calls_after_p1_sum": sum(r["policy_calls_after_p1"] for r in prod_rows_mp3),
        "wall_ms_sum": round(sum(r["wall_ms"] for r in prod_rows_mp3), 2),
    }
    return {
        "schema_version": "cycle0-comparator-repro/1",
        "results": results,
        "historical_checks": checks,
        "all_historical_checks_passed": all(checks.values()),
        "product_default_plan_for_advisor_mode_p75_mp3": product_default_p75,
    }


def _run_option_b_ablation(
    planner: DynamicConstructionPlanner,
    cohorts: dict[str, list[dict[str, Any]]],
    pol_v5: P.ConstructionPolicy,
) -> dict[str, Any]:
    option_cohorts = (
        "Prospective_75",
        "Multi_goal_cohort",
        "ms_dev",
        "ms_final_eval",
        "cl_fresh_final_eval",
        "cl_fresh_hard_diagnostic",
        "cl_fresh_structural_holdout",
    )
    arms = [
        ("M0_legacy_focus", None, {}, {"preserve_multigoal_focus_across_plans": False}),
        ("M0_preserved_focus", None, {}, {"preserve_multigoal_focus_across_plans": True}),
        ("V5_legacy_focus", pol_v5, {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}, {"preserve_multigoal_focus_across_plans": False}),
        ("V5_preserved_focus", pol_v5, {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}, {"preserve_multigoal_focus_across_plans": True}),
    ]
    v5_gkw = {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}

    by_cohort: dict[str, Any] = {}
    sg_invariance_checked = 0
    sg_invariance_violations: list[dict[str, Any]] = []
    plan_loss_cases_m0: list[dict[str, Any]] = []
    plan_loss_cases_v5: list[dict[str, Any]] = []
    plan_gain_cases_m0: list[dict[str, Any]] = []
    plan_gain_cases_v5: list[dict[str, Any]] = []
    p75_46_diag: dict[str, Any] = {}
    mg_case_deltas_m0: list[dict[str, Any]] = []
    mg_case_deltas_v5: list[dict[str, Any]] = []
    seen_mg_ids: set[str] = set()

    for cname in option_cohorts:
        by_cohort[cname] = {}
        items = cohorts[cname]
        for mp in (1, 3):
            raw_by_arm: dict[str, list[dict[str, Any]]] = {}
            summary_by_arm: dict[str, Any] = {}
            for arm_id, pol, gkw, bkw in arms:
                rows = [_eval_case(planner, it, pol, gkw, bkw, mp) for it in items]
                raw_by_arm[arm_id] = rows
                summary_by_arm[arm_id] = _summarize_rows(rows)

            # C1: Single-goal invariance across ALL cohorts and both mp=1 & mp=3
            for idx, it in enumerate(items):
                if not it["is_multigoal"]:
                    for base_a, opt_a in (("M0_legacy_focus", "M0_preserved_focus"), ("V5_legacy_focus", "V5_preserved_focus")):
                        sg_invariance_checked += 1
                        ra, rb = raw_by_arm[base_a][idx], raw_by_arm[opt_a][idx]
                        diff_fields = [
                            f for f in ("status", "plans_count", "expanded_states", "first_plan_expanded_states", "candidate_ops_evaluated", "answers", "footprints")
                            if ra[f] != rb[f]
                        ]
                        if diff_fields:
                            sg_invariance_violations.append({"cohort": cname, "mp": mp, "pair": f"{base_a}_vs_{opt_a}", "case_id": it["case_id"], "diffs": diff_fields})

            # C2: Multi-goal per-case comparison (mp=3)
            if mp == 3:
                for idx, it in enumerate(items):
                    for pair_name, base_a, opt_a, losses, gains, mgs in (
                        ("M0", "M0_legacy_focus", "M0_preserved_focus", plan_loss_cases_m0, plan_gain_cases_m0, mg_case_deltas_m0),
                        ("V5", "V5_legacy_focus", "V5_preserved_focus", plan_loss_cases_v5, plan_gain_cases_v5, mg_case_deltas_v5),
                    ):
                        ra, rb = raw_by_arm[base_a][idx], raw_by_arm[opt_a][idx]
                        if it["case_id"] == "P75_46_mg_cuboid" and cname == "Prospective_75":
                            p75_46_diag[pair_name] = {
                                "legacy": {k: ra[k] for k in ("status", "plans_count", "expanded_states", "first_plan_expanded_states", "cand_ops_before_p1", "cand_ops_after_p1", "policy_calls_before_p1", "policy_calls_after_p1", "answers")},
                                "preserved_focus": {k: rb[k] for k in ("status", "plans_count", "expanded_states", "first_plan_expanded_states", "cand_ops_before_p1", "cand_ops_after_p1", "policy_calls_before_p1", "policy_calls_after_p1", "answers")},
                                "exp_delta": rb["expanded_states"] - ra["expanded_states"],
                                "plan_delta": rb["plans_count"] - ra["plans_count"],
                            }
                        if rb["plans_count"] < ra["plans_count"] or (not rb["solved"] and ra["solved"]):
                            losses.append({"cohort": cname, "case_id": it["case_id"], "legacy_plans": ra["plans_count"], "opt_b_plans": rb["plans_count"], "legacy_exp": ra["expanded_states"], "opt_b_exp": rb["expanded_states"]})
                        elif rb["plans_count"] > ra["plans_count"] or (rb["solved"] and not ra["solved"]):
                            gains.append({"cohort": cname, "case_id": it["case_id"], "legacy_plans": ra["plans_count"], "opt_b_plans": rb["plans_count"], "legacy_exp": ra["expanded_states"], "opt_b_exp": rb["expanded_states"]})
                        if it["is_multigoal"] and f"{pair_name}:{it['case_id']}" not in seen_mg_ids:
                            seen_mg_ids.add(f"{pair_name}:{it['case_id']}")
                            mgs.append({
                                "cohort": cname,
                                "case_id": it["case_id"],
                                "exp_delta": rb["expanded_states"] - ra["expanded_states"],
                                "cand_ops_delta": rb["candidate_ops_evaluated"] - ra["candidate_ops_evaluated"],
                                "plan_delta": rb["plans_count"] - ra["plans_count"],
                                "legacy_exp": ra["expanded_states"],
                                "opt_b_exp": rb["expanded_states"],
                                "legacy_plans": ra["plans_count"],
                                "opt_b_plans": rb["plans_count"],
                            })

            # Paired aggregate deltas for quick comparison
            m0_leg, m0_opt = summary_by_arm["M0_legacy_focus"], summary_by_arm["M0_preserved_focus"]
            v5_leg, v5_opt = summary_by_arm["V5_legacy_focus"], summary_by_arm["V5_preserved_focus"]
            by_cohort[cname][f"mp_{mp}"] = {
                "arms": summary_by_arm,
                "m0_option_b_delta": {
                    "plans_delta": m0_opt["total_plans"] - m0_leg["total_plans"],
                    "exp_delta": m0_opt["expanded_states_sum"] - m0_leg["expanded_states_sum"],
                    "exp_pct": round(((m0_opt["expanded_states_sum"] - m0_leg["expanded_states_sum"]) / max(1, m0_leg["expanded_states_sum"])) * 100.0, 2),
                    "cand_ops_delta": m0_opt["candidate_ops_evaluated_sum"] - m0_leg["candidate_ops_evaluated_sum"],
                    "wall_ms_delta": round(m0_opt["wall_ms_sum"] - m0_leg["wall_ms_sum"], 2),
                },
                "v5_option_b_delta": {
                    "plans_delta": v5_opt["total_plans"] - v5_leg["total_plans"],
                    "exp_delta": v5_opt["expanded_states_sum"] - v5_leg["expanded_states_sum"],
                    "exp_pct": round(((v5_opt["expanded_states_sum"] - v5_leg["expanded_states_sum"]) / max(1, v5_leg["expanded_states_sum"])) * 100.0, 2),
                    "cand_ops_delta": v5_opt["candidate_ops_evaluated_sum"] - v5_leg["candidate_ops_evaluated_sum"],
                    "wall_ms_delta": round(v5_opt["wall_ms_sum"] - v5_leg["wall_ms_sum"], 2),
                },
            }

    # Also test Option B on actual product SEARCH_ENGINES["optimized"] (Prospective_75 + Multi_goal_cohort mp=3)
    prod_engine_ablation: dict[str, Any] = {}
    for cname in ("Prospective_75", "Multi_goal_cohort"):
        items = cohorts[cname]
        r_leg = [_eval_case(planner, it, pol_v5, v5_gkw, {"preserve_multigoal_focus_across_plans": False}, 3, engine_flags=P.SEARCH_ENGINES["optimized"]) for it in items]
        r_opt = [_eval_case(planner, it, pol_v5, v5_gkw, {"preserve_multigoal_focus_across_plans": True}, 3, engine_flags=P.SEARCH_ENGINES["optimized"]) for it in items]
        s_leg, s_opt = _summarize_rows(r_leg), _summarize_rows(r_opt)
        prod_engine_ablation[cname] = {
            "V5_product_engine_legacy_focus": s_leg,
            "V5_product_engine_preserved_focus": s_opt,
            "plans_delta": s_opt["total_plans"] - s_leg["total_plans"],
            "exp_delta": s_opt["expanded_states_sum"] - s_leg["expanded_states_sum"],
            "per_case_plan_losses": [
                {"case_id": rl["case_id"], "legacy_plans": rl["plans_count"], "opt_b_plans": ro["plans_count"]}
                for rl, ro in zip(r_leg, r_opt) if ro["plans_count"] < rl["plans_count"]
            ],
        }

    # Inspect exact deep diagnostic on P75_46_mg_cuboid
    p75_46_item = next(it for it in cohorts["Prospective_75"] if it["case_id"] == "P75_46_mg_cuboid")
    b_leg = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, preserve_multigoal_focus_across_plans=False, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    b_opt = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, preserve_multigoal_focus_across_plans=True, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    r46_m0_leg = planner.plan(frame=p75_46_item["frame"], goal_specs=p75_46_item["goal_specs"], budget=b_leg)
    r46_m0_opt = planner.plan(frame=p75_46_item["frame"], goal_specs=p75_46_item["goal_specs"], budget=b_opt)
    p75_46_diag["detailed_telemetry"] = {
        "m0_legacy": {"milestones": r46_m0_leg.telemetry.get("plan_milestones"), "rejections": r46_m0_leg.telemetry.get("rejection_reasons")[:5], "expanded": r46_m0_leg.telemetry.get("expanded_states"), "cand_ops": r46_m0_leg.telemetry.get("candidate_operators_evaluated")},
        "m0_preserved_focus": {"milestones": r46_m0_opt.telemetry.get("plan_milestones"), "rejections": r46_m0_opt.telemetry.get("rejection_reasons")[:5], "expanded": r46_m0_opt.telemetry.get("expanded_states"), "cand_ops": r46_m0_opt.telemetry.get("candidate_operators_evaluated")},
    }

    mg_regressions_v5 = sorted([x for x in mg_case_deltas_v5 if x["exp_delta"] > 0], key=lambda x: -x["exp_delta"])
    mg_wins_v5 = sorted([x for x in mg_case_deltas_v5 if x["exp_delta"] < 0], key=lambda x: x["exp_delta"])

    # Determine independent Option B verdict strictly per C4 criteria
    c4_checks = {
        "no_correctness_degradation": all(
            by_cohort[c][f"mp_{mp}"]["arms"][a]["wrong_served"] == 0
            and by_cohort[c][f"mp_{mp}"]["arms"][f"{p}_preserved_focus"]["solved_positives"] >= by_cohort[c][f"mp_{mp}"]["arms"][f"{p}_legacy_focus"]["solved_positives"]
            for c in option_cohorts for mp in (1, 3) for p in ("M0", "V5") for a in (f"{p}_legacy_focus", f"{p}_preserved_focus")
        ),
        "zero_accepted_plan_losses_across_all_cohorts": (len(plan_loss_cases_m0) == 0 and len(plan_loss_cases_v5) == 0),
        "single_goal_invariance_100pct": (len(sg_invariance_violations) == 0 and sg_invariance_checked > 0),
        "reproducible_multigoal_gain": (
            by_cohort["Multi_goal_cohort"]["mp_3"]["m0_option_b_delta"]["plans_delta"] >= 0
            and by_cohort["Multi_goal_cohort"]["mp_3"]["m0_option_b_delta"]["exp_delta"] < 0
            and by_cohort["Multi_goal_cohort"]["mp_3"]["v5_option_b_delta"]["plans_delta"] >= 0
            and by_cohort["Multi_goal_cohort"]["mp_3"]["v5_option_b_delta"]["exp_delta"] < 0
        ),
        "p75_46_mg_cuboid_regression_diagnosed_and_bounded": (
            p75_46_diag["M0"]["plan_delta"] >= 0 and p75_46_diag["V5"]["plan_delta"] >= 0
        ),
    }
    verdict = "DETERMINISTIC_PLANNER_UPGRADE_VERIFIED" if all(c4_checks.values()) else "DETERMINISTIC_PLANNER_UPGRADE_NOT_READY"

    return {
        "single_goal_invariance_c1": {
            "total_single_goal_pair_checks": sg_invariance_checked,
            "violations_count": len(sg_invariance_violations),
            "violations": sg_invariance_violations,
        },
        "multigoal_ablation_c2_c3": {
            "by_cohort": by_cohort,
            "product_engine_optimized_ablation": prod_engine_ablation,
            "plan_loss_cases_m0": plan_loss_cases_m0,
            "plan_loss_cases_v5": plan_loss_cases_v5,
            "plan_gain_cases_m0": plan_gain_cases_m0,
            "plan_gain_cases_v5": plan_gain_cases_v5,
            "unique_multigoal_cases_v5_summary": {
                "total": len(mg_case_deltas_v5),
                "exp_improved_cases": len([x for x in mg_case_deltas_v5 if x["exp_delta"] < 0]),
                "exp_tied_cases": len([x for x in mg_case_deltas_v5 if x["exp_delta"] == 0]),
                "exp_increased_cases": len([x for x in mg_case_deltas_v5 if x["exp_delta"] > 0]),
                "top_5_wins_v5": mg_wins_v5[:5],
                "top_5_exp_increases_v5": mg_regressions_v5[:5],
            },
            "p75_46_mg_cuboid_diagnostic": p75_46_diag,
        },
        "acceptance_c4": {
            "checks": c4_checks,
            "verdict": verdict,
            "independent_handoff_recommendation": (
                "Option B (`SearchBudget.preserve_multigoal_focus_across_plans=True`) is ready for independent integration into `integration.py` without changing production `integration.py` in this campaign."
                if verdict == "DETERMINISTIC_PLANNER_UPGRADE_VERIFIED"
                else "Keep `preserve_multigoal_focus_across_plans=False` due to remaining acceptance blocker."
            ),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reuse-repro", action="store_true")
    args = parser.parse_args()

    t0 = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "receipts").mkdir(parents=True, exist_ok=True)

    policies = {
        "V5": P.load_policy_artifact(V5_PATH, expected_sha256=V5_SHA),
        "V6": P.load_policy_artifact(V6_PATH, expected_sha256="28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0"),
        "MS_V1": P.load_policy_artifact(MS_V1_PATH, expected_sha256=MS_V1_SHA),
        "93d": P.load_policy_artifact(_resolve_arm6_path(), expected_sha256=ARM6_SHA),
    }
    cohorts = _load_cohorts()
    planner = DynamicConstructionPlanner(mode="v2")

    repro_path = RUN_DIR / "receipts/cycle0_comparator_repro_receipt.json"
    if args.reuse_repro and repro_path.is_file():
        repro = json.loads(repro_path.read_text(encoding="utf-8"))
    else:
        repro = _run_comparator_repro(planner, cohorts, policies)
        repro_path.write_text(json.dumps(repro, indent=2, ensure_ascii=False), encoding="utf-8")

    option_b = _run_option_b_ablation(planner, cohorts, policies["V5"])
    out_doc = {
        "schema_version": "deterministic-planner-upgrade-evaluation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "feature_under_test": "SearchBudget.preserve_multigoal_focus_across_plans=True",
        "attribution": "Pure symbolic/deterministic planner change; 0 Model 2 weight changes.",
        "comparator_reproduction_ref": "receipts/cycle0_comparator_repro_receipt.json",
        "all_historical_comparator_checks_passed": repro["all_historical_checks_passed"],
        **option_b,
    }
    out_path = RUN_DIR / "DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json"
    out_path.write_text(json.dumps(out_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "elapsed_s": out_doc["elapsed_s"],
        "historical_repro_all_passed": repro["all_historical_checks_passed"],
        "sg_invariance": option_b["single_goal_invariance_c1"],
        "plan_losses_m0": len(option_b["multigoal_ablation_c2_c3"]["plan_loss_cases_m0"]),
        "plan_losses_v5": len(option_b["multigoal_ablation_c2_c3"]["plan_loss_cases_v5"]),
        "plan_gains_m0": len(option_b["multigoal_ablation_c2_c3"]["plan_gain_cases_m0"]),
        "plan_gains_v5": len(option_b["multigoal_ablation_c2_c3"]["plan_gain_cases_v5"]),
        "p75_46_diag": option_b["multigoal_ablation_c2_c3"]["p75_46_mg_cuboid_diagnostic"],
        "verdict": option_b["acceptance_c4"]["verdict"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
