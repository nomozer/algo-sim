# -*- coding: utf-8 -*-
"""Cycle 1 / Phases D & E: Goal-Scoped Guidance (Option C), Per-Case Completeness & Fair Model Selection.

Runs strictly on development & historical diagnostic cohorts (NEVER creates or evaluates ad_fresh_*):
  - Development selection corpus: Prospective_75, Multi_goal_cohort, ms_dev, ms_final_eval
  - Historical diagnostic/regression only (E4): cl_fresh_final_eval, cl_fresh_hard_diagnostic, cl_fresh_structural_holdout

Emits:
  RUN_DIR/MULTIPLAN_REGRESSION_CLOSURE.json
  RUN_DIR/MODEL2_CANDIDATE_SELECTION.json
  RUN_DIR/GOAL_SCOPED_AND_STAGE_AWARE_GUIDANCE_REPORT.md
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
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
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402

RUN_DIR = C0.RUN_DIR
DEV_COHORTS = ("Prospective_75", "Multi_goal_cohort", "ms_dev", "ms_final_eval")
HIST_DIAG_COHORTS = ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout")
ALL_COHORTS = DEV_COHORTS + HIST_DIAG_COHORTS


def _integrated_guide_kw(*, first_plan_only: bool = False, goal_scoped_first_plan_only: bool = False, rekey_frontier_on_stop: bool = True, post_first_plan_max_calls: int | None = None) -> dict[str, Any]:
    return {
        "beta": 0.75,
        "first_plan_only": first_plan_only,
        "goal_scoped_first_plan_only": goal_scoped_first_plan_only,
        "rekey_frontier_on_stop": rekey_frontier_on_stop,
        "post_first_plan_max_calls": post_first_plan_max_calls,
        "stall_expansions": 36,
        "fast_linear_scoring": True,
        "skip_single_candidate": True,
        "local_offset_only": True,
        "calibrated_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 1.5,
        "enforce_trained_domain_guard": True,
    }


def _v5_shipped_guide_kw() -> dict[str, Any]:
    return {
        "beta": 0.5,
        "first_plan_only": True,
        "stall_expansions": 24,
        "share_operator_results": True,
    }


def _trace_p75_70(
    planner: DynamicConstructionPlanner,
    p75_70: dict[str, Any],
    policies: dict[str, Any],
) -> dict[str, Any]:
    """D1 deep diagnostic trace of P75_70_m0_regtri_vol across baseline and Option C configs."""
    configs: list[tuple[str, Any | None, dict[str, Any], dict[str, Any]]] = [
        ("M0", None, {}, {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_A_V5_shipped", policies["V5"], _v5_shipped_guide_kw(), {"preserve_multigoal_focus_across_plans": False}),
        ("Ctrl_MS_V1_guideall", policies["MS_V1"], _integrated_guide_kw(first_plan_only=False), {"preserve_multigoal_focus_across_plans": True}),
        ("Ctrl_93d_guideall", policies["93d"], _integrated_guide_kw(first_plan_only=False), {"preserve_multigoal_focus_across_plans": True}),
        ("Arm_C_MS_V1_scoped", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True), {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_D_93d_scoped", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True), {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_C_MS_V1_scoped_norekey", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=False), {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_D_93d_scoped_norekey", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=False), {"preserve_multigoal_focus_across_plans": False}),
    ]
    traces: dict[str, Any] = {}
    fr, gs = p75_70["frame"], p75_70["goal_specs"]
    for name, pol, gkw, bkw in configs:
        budget = SearchBudget(
            max_plans=3,
            max_depth=8,
            max_expanded_states=250,
            max_candidate_operators=600,
            max_wall_clock_ms=2000.0,
            enable_phase_profiling=True,
            **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **bkw},
        )
        t0 = time.perf_counter()
        if pol is not None:
            guide = P.PolicyGuide(policy=pol, **gkw)
            res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
        else:
            res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
        wall_ms = (time.perf_counter() - t0) * 1000.0
        tel = res.telemetry or {}
        pg_tel = tel.get("policy_guidance") or {}
        plans_info = []
        for idx, pl in enumerate(res.plans or (), start=1):
            nm = pl.proof_graph.node_map()
            plans_info.append({
                "plan_index": idx,
                "answer": str(pl.answer),
                "footprint": _plan_footprint(pl.proof_graph),
                "step_ops": [nm[nid].producing_operation_id for nid in nm],
                "aux_count": len([o for o in pl.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"]),
            })
        traces[name] = {
            "status": res.status,
            "failure_code": res.failure_code,
            "failure_detail": res.failure_detail,
            "plans_count": len(res.plans or ()),
            "expanded_states": int(tel.get("expanded_states") or 0),
            "candidate_operators_evaluated": int(tel.get("candidate_operators_evaluated") or 0),
            "generated_candidates": int(tel.get("generated_candidates") or 0),
            "pruned_states": int(tel.get("pruned_states") or 0),
            "dup_verify_skipped": int(tel.get("duplicate_plan_verifications_skipped") or 0),
            "first_plan_expanded_states": tel.get("first_plan_expanded_states"),
            "first_plan_candidate_operators_evaluated": tel.get("first_plan_candidate_operators_evaluated"),
            "policy_calls_before_p1": tel.get("policy_calls_before_first_plan"),
            "policy_calls_after_p1": tel.get("policy_calls_after_first_plan"),
            "policy_skipped_before_p1": tel.get("policy_skipped_calls_before_first_plan"),
            "policy_skipped_after_p1": tel.get("policy_skipped_calls_after_first_plan"),
            "cand_ops_before_p1": tel.get("candidate_operators_evaluated_before_first_plan"),
            "cand_ops_after_p1": tel.get("candidate_operators_evaluated_after_first_plan"),
            "post_first_plan_search_ms": tel.get("post_first_plan_search_ms"),
            "fallback_reason": pg_tel.get("fallback_reason"),
            "skip_reasons": dict(pg_tel.get("skip_reasons") or {}),
            "plan_milestones": list(tel.get("plan_milestones") or ()),
            "phase_profile": dict(tel.get("phase_profile") or {}),
            "plans": plans_info,
            "wall_ms": round(wall_ms, 2),
        }
    return {
        "case_id": p75_70["case_id"],
        "goal_count": len(gs),
        "goal_kinds": [g.goal_kind for g in gs],
        "traces": traces,
    }


def _pair_case_diffs(rows_arm: list[dict[str, Any]], rows_ref: list[dict[str, Any]], cohort: str) -> dict[str, Any]:
    ref_map = {r["case_id"]: r for r in rows_ref}
    losses = []
    gains = []
    solve_losses = []
    solve_gains = []
    exp_improved = 0
    exp_tied = 0
    exp_worsened = 0
    for r in rows_arm:
        rr = ref_map[r["case_id"]]
        if bool(r["solved"]) and not bool(rr["solved"]):
            solve_gains.append({"cohort": cohort, "case_id": r["case_id"], "arm_plans": r["plans_count"], "ref_plans": rr["plans_count"]})
        elif not bool(r["solved"]) and bool(rr["solved"]):
            solve_losses.append({"cohort": cohort, "case_id": r["case_id"], "arm_plans": r["plans_count"], "ref_plans": rr["plans_count"]})
        if r["plans_count"] < rr["plans_count"]:
            losses.append({
                "cohort": cohort,
                "case_id": r["case_id"],
                "is_multigoal": r["is_multigoal"],
                "arm_plans": r["plans_count"],
                "ref_plans": rr["plans_count"],
                "arm_exp": r["expanded_states"],
                "ref_exp": rr["expanded_states"],
                "arm_cand": r["candidate_ops_evaluated"],
                "ref_cand": rr["candidate_ops_evaluated"],
            })
        elif r["plans_count"] > rr["plans_count"]:
            gains.append({
                "cohort": cohort,
                "case_id": r["case_id"],
                "is_multigoal": r["is_multigoal"],
                "arm_plans": r["plans_count"],
                "ref_plans": rr["plans_count"],
                "arm_exp": r["expanded_states"],
                "ref_exp": rr["expanded_states"],
            })
        if r["expanded_states"] < rr["expanded_states"]:
            exp_improved += 1
        elif r["expanded_states"] > rr["expanded_states"]:
            exp_worsened += 1
        else:
            exp_tied += 1
    return {
        "solve_losses": solve_losses,
        "solve_gains": solve_gains,
        "plan_losses": losses,
        "plan_gains": gains,
        "exp_improved_cases": exp_improved,
        "exp_tied_cases": exp_tied,
        "exp_worsened_cases": exp_worsened,
    }


def _check_93d_promotion_readiness(policies: dict[str, Any], *, cohorts: dict[str, list[dict[str, Any]]] | None = None) -> dict[str, Any]:
    """E5 checks: loader compatibility, trained-domain metadata, fail-closed checks, publication safety."""
    arm6_path = C0._resolve_arm6_path()
    raw = json.loads(arm6_path.read_text(encoding="utf-8"))
    expected_sha = hashlib.sha256(arm6_path.read_bytes()).hexdigest()

    fail_closed_checks: dict[str, bool] = {}
    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)
        # 1) Wrong SHA must reject
        bad_sha_ok = False
        try:
            P.load_policy_artifact(arm6_path, expected_sha256="0" * 64)
        except Exception:
            bad_sha_ok = True
        fail_closed_checks["rejects_mismatched_sha256"] = bad_sha_ok

        # 2) Missing/corrupted weights length mismatch must reject
        bad_w_path = tdir / "bad_weights.json"
        corrupt = dict(raw)
        weights_raw = raw.get("weights") or {}
        corrupt["weights"] = {"w": list(weights_raw.get("w") or [])[:5], "b": weights_raw.get("b", 0.0)}
        bad_w_path.write_text(json.dumps(corrupt), encoding="utf-8")
        bad_w_ok = False
        try:
            P.load_policy_artifact(bad_w_path)
        except Exception:
            bad_w_ok = True
        fail_closed_checks["rejects_truncated_weights"] = bad_w_ok

        # 3) Corrupted trained_ops non-list metadata falls back safely without crash
        bad_meta = dict(raw)
        bad_meta["trained_ops"] = "not-a-list"
        guide = P.PolicyGuide(
            policy=P.ConstructionPolicy(artifact=bad_meta, file_sha256=expected_sha),
            enforce_trained_domain_guard=True,
        )
        resolved_bad = guide._resolve_trained_domain()
        fail_closed_checks["handles_nonlist_trained_ops_without_crash"] = resolved_bad is None or isinstance(resolved_bad, tuple)

    # Fallback check when guide disabled -> M0 still solves P75_70
    planner = DynamicConstructionPlanner(mode="v2")
    cohorts_map = cohorts if cohorts is not None else C0._load_cohorts()
    p75_0 = cohorts_map["Prospective_75"][0]
    guide_fail = P.PolicyGuide(policy=policies["93d"], **_integrated_guide_kw(goal_scoped_first_plan_only=True))
    guide_fail.disabled_reason = "SIMULATED_POLICY_FAULT"
    res_fb = P.plan_with_policy_fallback(planner, policy_guide=guide_fail, frame=p75_0["frame"], goal_specs=p75_0["goal_specs"], budget=SearchBudget(max_plans=1))
    fail_closed_checks["m0_fallback_succeeds_when_guide_disabled"] = res_fb.status == "GOAL_VERIFIED"

    trained_ops = raw.get("trained_ops") or []
    trained_goals = raw.get("trained_goals") or []
    weights_raw = raw.get("weights") or {}
    weights_vec = list(weights_raw.get("w") or []) if isinstance(weights_raw, dict) else list(weights_raw)
    feature_names = list(raw.get("feature_names") or [])
    return {
        "artifact_path_resolved": str(arm6_path),
        "artifact_sha256": expected_sha,
        "matches_expected_lock_sha": expected_sha == C0.ARM6_SHA,
        "model_id": raw.get("model_id"),
        "feature_schema": raw.get("feature_schema"),
        "feature_dim": len(feature_names),
        "weights_len": len(weights_vec),
        "feature_dim_matches_weights": len(weights_vec) == len(feature_names) == 93 and all(n in P.V3_FEATURE_INDEX for n in feature_names),
        "trained_ops_count": len(trained_ops),
        "trained_goals_count": len(trained_goals),
        "trained_ops": list(trained_ops),
        "trained_goals": list(trained_goals),
        "loader_fail_closed_checks": fail_closed_checks,
        "all_fail_closed_passed": all(fail_closed_checks.values()),
        "publication_safety": {
            "weights_are_pure_float_vectors_no_secrets": all(isinstance(x, (int, float)) for x in weights_vec),
            "contains_repo_research_copy_already": False,
            "note": "Research artifact stored under TMP_CL/archives; production default axo-construction-policy-v5.json NOT modified (Owner approval required before promotion, never renamed V7).",
        },
        "packaging_proposal": {
            "proposed_repo_target_on_owner_approval": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-93d-candidate.json",
            "expected_sha256": expected_sha,
            "runtime_wiring_unchanged_until_approval": True,
        },
    }


def _evaluate_arms(
    planner: DynamicConstructionPlanner,
    cohorts: dict[str, list[dict[str, Any]]],
    policies: dict[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run all Cycle 1 D2/D4/D5/D6 and E1/E2 arms cleanly with per-cohort progress logging."""
    full_arms_mp3: list[tuple[str, Any | None, dict[str, Any], dict[str, Any], str]] = [
        ("M0_opt_s2", None, {}, {"preserve_multigoal_focus_across_plans": False}, "Deterministic M0"),
        ("M0_OptionB", None, {}, {"preserve_multigoal_focus_across_plans": True}, "Deterministic M0 + Option B"),
        ("Arm_A_V5_shipped", policies["V5"], _v5_shipped_guide_kw(), {"preserve_multigoal_focus_across_plans": False}, "Shipped V5 (first_plan_only=True)"),
        ("Arm_A_V5_optC_ctrl", policies["V5"], _integrated_guide_kw(goal_scoped_first_plan_only=True), {"preserve_multigoal_focus_across_plans": False}, "Controller-only attribution (V5 weights + Option C controller)"),
        ("Arm_B_V5_OptionB", policies["V5"], _v5_shipped_guide_kw(), {"preserve_multigoal_focus_across_plans": True}, "V5 + Option B"),
        ("Ctrl_MS_V1_guideall", policies["MS_V1"], _integrated_guide_kw(first_plan_only=False), {"preserve_multigoal_focus_across_plans": True}, "Diagnostic control: MS-V1 guide-all + Option B"),
        ("Ctrl_93d_guideall", policies["93d"], _integrated_guide_kw(first_plan_only=False), {"preserve_multigoal_focus_across_plans": True}, "Diagnostic control: 93d guide-all + Option B"),
        ("Arm_C_MS_V1_scoped", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True), {"preserve_multigoal_focus_across_plans": False}, "Arm C: MS-V1 + Option C (Option B OFF)"),
        ("Arm_C_MS_V1_scoped_OptionB", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True), {"preserve_multigoal_focus_across_plans": True}, "Arm C + Option B: MS-V1 + Option C + Option B"),
        ("Arm_C_MS_V1_scoped_norekey", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=False), {"preserve_multigoal_focus_across_plans": False}, "D5 ablation: MS-V1 + Option C, rekey_frontier_on_stop=False"),
        ("Arm_D_93d_scoped", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True), {"preserve_multigoal_focus_across_plans": False}, "Arm D: DomainAware 93d + Option C (Option B OFF)"),
        ("Arm_D_93d_scoped_OptionB", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True), {"preserve_multigoal_focus_across_plans": True}, "Arm D + Option B: DomainAware 93d + Option C + Option B"),
        ("Arm_D_93d_scoped_norekey", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, rekey_frontier_on_stop=False), {"preserve_multigoal_focus_across_plans": False}, "D5 ablation: DomainAware 93d + Option C, rekey_frontier_on_stop=False"),
    ]

    raw_rows_mp3: dict[str, dict[str, list[dict[str, Any]]]] = {c: {} for c in ALL_COHORTS}
    summaries_mp3: dict[str, dict[str, Any]] = {c: {} for c in ALL_COHORTS}

    for cname in ALL_COHORTS:
        items = cohorts[cname]
        for arm_id, pol, gkw, bkw, _desc in full_arms_mp3:
            rows = [C0._eval_case(planner, it, pol, gkw, bkw, 3) for it in items]
            raw_rows_mp3[cname][arm_id] = rows
            summaries_mp3[cname][arm_id] = C0._summarize_rows(rows)
        s_v5 = summaries_mp3[cname]["Arm_A_V5_shipped"]
        s_c = summaries_mp3[cname]["Arm_C_MS_V1_scoped"]
        s_d = summaries_mp3[cname]["Arm_D_93d_scoped"]
        print(
            f"[mp=3 {cname}] V5={s_v5['solved_positives']}/{s_v5['positives']} {s_v5['total_plans']}pl {s_v5['expanded_states_sum']}exp | "
            f"C_sc={s_c['total_plans']}pl {s_c['expanded_states_sum']}exp (after={s_c['policy_calls_after_p1_sum']}) | "
            f"D_sc={s_d['total_plans']}pl {s_d['expanded_states_sum']}exp (after={s_d['policy_calls_after_p1_sum']})",
            flush=True,
        )

    # D4 post-Plan-1 policy budget ablations (cap=8, cap=16) on multi-goal cases; single-goal rows copied identically from scoped parent
    d4_specs: list[tuple[str, Any, dict[str, Any], dict[str, Any], str]] = [
        ("Arm_C_scoped_cap8", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=8), {"preserve_multigoal_focus_across_plans": False}, "Arm_C_MS_V1_scoped"),
        ("Arm_C_scoped_cap16", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=16), {"preserve_multigoal_focus_across_plans": False}, "Arm_C_MS_V1_scoped"),
        ("Arm_C_scoped_OptionB_cap8", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=8), {"preserve_multigoal_focus_across_plans": True}, "Arm_C_MS_V1_scoped_OptionB"),
        ("Arm_C_scoped_OptionB_cap16", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=16), {"preserve_multigoal_focus_across_plans": True}, "Arm_C_MS_V1_scoped_OptionB"),
        ("Arm_D_scoped_cap8", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=8), {"preserve_multigoal_focus_across_plans": False}, "Arm_D_93d_scoped"),
        ("Arm_D_scoped_cap16", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=16), {"preserve_multigoal_focus_across_plans": False}, "Arm_D_93d_scoped"),
        ("Arm_D_scoped_OptionB_cap8", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=8), {"preserve_multigoal_focus_across_plans": True}, "Arm_D_93d_scoped_OptionB"),
        ("Arm_D_scoped_OptionB_cap16", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True, post_first_plan_max_calls=16), {"preserve_multigoal_focus_across_plans": True}, "Arm_D_93d_scoped_OptionB"),
    ]
    for cname in ALL_COHORTS:
        items = cohorts[cname]
        for arm_id, pol, gkw, bkw, parent_id in d4_specs:
            parent_rows = {r["case_id"]: r for r in raw_rows_mp3[cname][parent_id]}
            rows = []
            for it in items:
                if it["is_multigoal"]:
                    rows.append(C0._eval_case(planner, it, pol, gkw, bkw, 3))
                else:
                    rows.append(parent_rows[it["case_id"]])
            raw_rows_mp3[cname][arm_id] = rows
            summaries_mp3[cname][arm_id] = C0._summarize_rows(rows)
    print("[D4] Completed post-Plan-1 budget ablations (cap=8, cap=16).", flush=True)

    # mp=1 sweep on key comparison arms
    arms_mp1: list[tuple[str, Any | None, dict[str, Any], dict[str, Any]]] = [
        ("M0_opt_s2", None, {}, {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_A_V5_shipped", policies["V5"], _v5_shipped_guide_kw(), {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_A_V5_optC_ctrl", policies["V5"], _integrated_guide_kw(goal_scoped_first_plan_only=True), {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_C_MS_V1_scoped", policies["MS_V1"], _integrated_guide_kw(goal_scoped_first_plan_only=True), {"preserve_multigoal_focus_across_plans": False}),
        ("Arm_D_93d_scoped", policies["93d"], _integrated_guide_kw(goal_scoped_first_plan_only=True), {"preserve_multigoal_focus_across_plans": False}),
    ]
    raw_rows_mp1: dict[str, dict[str, list[dict[str, Any]]]] = {c: {} for c in ALL_COHORTS}
    summaries_mp1: dict[str, dict[str, Any]] = {c: {} for c in ALL_COHORTS}
    for cname in ALL_COHORTS:
        items = cohorts[cname]
        for arm_id, pol, gkw, bkw in arms_mp1:
            rows = [C0._eval_case(planner, it, pol, gkw, bkw, 1) for it in items]
            raw_rows_mp1[cname][arm_id] = rows
            summaries_mp1[cname][arm_id] = C0._summarize_rows(rows)
        s0 = summaries_mp1[cname]["M0_opt_s2"]
        sc = summaries_mp1[cname]["Arm_C_MS_V1_scoped"]
        sd = summaries_mp1[cname]["Arm_D_93d_scoped"]
        print(
            f"[mp=1 {cname}] M0={s0['solved_positives']}/{s0['positives']} {s0['expanded_states_sum']}exp | "
            f"C={sc['solved_positives']}/{sc['positives']} {sc['expanded_states_sum']}exp | "
            f"D={sd['solved_positives']}/{sd['positives']} {sd['expanded_states_sum']}exp",
            flush=True,
        )

    return (
        {"summaries_mp3": summaries_mp3, "raw_rows_mp3": raw_rows_mp3, "summaries_mp1": summaries_mp1, "raw_rows_mp1": raw_rows_mp1},
        {"full_arms_mp3": [(a, d) for a, _, _, _, d in full_arms_mp3], "d4_arms": [a for a, *_ in d4_specs]},
    )


def _aggregate_corpus_metrics(
    cohort_names: tuple[str, ...],
    summaries_mp3: dict[str, dict[str, Any]],
    summaries_mp1: dict[str, dict[str, Any]],
    raw_rows_mp3: dict[str, dict[str, list[dict[str, Any]]]],
    arm_id: str,
) -> dict[str, Any]:
    sum_keys = (
        "cases", "positives", "solved_positives", "negatives", "refused_negatives", "wrong_served",
        "total_plans", "expanded_states_sum", "first_plan_expanded_states_sum",
        "candidate_ops_evaluated_sum", "cand_ops_before_p1_sum", "cand_ops_after_p1_sum",
        "policy_calls_sum", "policy_calls_before_p1_sum", "policy_calls_after_p1_sum",
        "policy_skips_sum", "post_first_plan_search_ms_sum", "verification_ms_sum", "wall_ms_sum",
    )
    agg_mp3 = {k: sum(summaries_mp3[c][arm_id][k] for c in cohort_names) for k in sum_keys}
    agg_mp1 = (
        {k: sum(summaries_mp1[c][arm_id][k] for c in cohort_names) for k in sum_keys}
        if arm_id in summaries_mp1[cohort_names[0]]
        else None
    )
    losses_vs_v5: list[dict[str, Any]] = []
    gains_vs_v5: list[dict[str, Any]] = []
    losses_vs_m0: list[dict[str, Any]] = []
    gains_vs_m0: list[dict[str, Any]] = []
    solve_losses_vs_m0: list[dict[str, Any]] = []
    solve_gains_vs_m0: list[dict[str, Any]] = []
    for c in cohort_names:
        dv5 = _pair_case_diffs(raw_rows_mp3[c][arm_id], raw_rows_mp3[c]["Arm_A_V5_shipped"], c)
        dm0 = _pair_case_diffs(raw_rows_mp3[c][arm_id], raw_rows_mp3[c]["M0_opt_s2"], c)
        losses_vs_v5.extend(dv5["plan_losses"])
        gains_vs_v5.extend(dv5["plan_gains"])
        losses_vs_m0.extend(dm0["plan_losses"])
        gains_vs_m0.extend(dm0["plan_gains"])
        solve_losses_vs_m0.extend(dm0["solve_losses"])
        solve_gains_vs_m0.extend(dm0["solve_gains"])
    return {
        "mp_3": agg_mp3,
        "mp_1": agg_mp1,
        "per_case_plan_losses_vs_v5": losses_vs_v5,
        "per_case_plan_losses_vs_v5_count": len(losses_vs_v5),
        "per_case_plan_gains_vs_v5_count": len(gains_vs_v5),
        "per_case_plan_losses_vs_m0": losses_vs_m0,
        "per_case_plan_losses_vs_m0_count": len(losses_vs_m0),
        "per_case_plan_gains_vs_m0_count": len(gains_vs_m0),
        "solve_losses_vs_m0": solve_losses_vs_m0,
        "solve_gains_vs_m0": solve_gains_vs_m0,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true", help="Run D1 P75_70 trace and E5 readiness smoke check only.")
    args = parser.parse_args()

    t0 = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    policies = {
        "V5": P.load_policy_artifact(C0.V5_PATH, expected_sha256=C0.V5_SHA),
        "MS_V1": P.load_policy_artifact(C0.MS_V1_PATH, expected_sha256=C0.MS_V1_SHA),
        "93d": P.load_policy_artifact(C0._resolve_arm6_path(), expected_sha256=C0.ARM6_SHA),
    }
    cohorts = C0._load_cohorts()
    planner = DynamicConstructionPlanner(mode="v2")

    # 1) D1 P75_70 trace
    p75_70 = next(it for it in cohorts["Prospective_75"] if it["case_id"] == "P75_70_m0_regtri_vol")
    d1_trace = _trace_p75_70(planner, p75_70, policies)
    print(f"[D1 P75_70] M0={d1_trace['traces']['M0']['plans_count']}pl, MS_guideall={d1_trace['traces']['Ctrl_MS_V1_guideall']['plans_count']}pl, 93d_guideall={d1_trace['traces']['Ctrl_93d_guideall']['plans_count']}pl, C_scoped={d1_trace['traces']['Arm_C_MS_V1_scoped']['plans_count']}pl, D_scoped={d1_trace['traces']['Arm_D_93d_scoped']['plans_count']}pl", flush=True)
    if args.smoke:
        e5_smoke = _check_93d_promotion_readiness(policies, cohorts=cohorts)
        print(json.dumps({"smoke_d1_plans": {k: v["plans_count"] for k, v in d1_trace["traces"].items()}, "e5_all_passed": e5_smoke["all_fail_closed_passed"], "e5_dim_ok": e5_smoke["feature_dim_matches_weights"]}, indent=2), flush=True)
        return 0 if (e5_smoke["all_fail_closed_passed"] and e5_smoke["feature_dim_matches_weights"] and d1_trace["traces"]["Arm_C_MS_V1_scoped"]["plans_count"] == 3 and d1_trace["traces"]["Arm_D_93d_scoped"]["plans_count"] == 3) else 1

    # 2) Full Cycle 1 evaluations
    eval_data, arm_meta = _evaluate_arms(planner, cohorts, policies)
    summaries_mp3 = eval_data["summaries_mp3"]
    summaries_mp1 = eval_data["summaries_mp1"]
    raw_rows_mp3 = eval_data["raw_rows_mp3"]

    # 3) Per-arm completeness & development selection metrics
    all_arm_ids = [a for a, _ in arm_meta["full_arms_mp3"]] + arm_meta["d4_arms"]
    per_arm_dev: dict[str, Any] = {}
    per_arm_hist: dict[str, Any] = {}
    per_arm_all: dict[str, Any] = {}
    for arm_id in all_arm_ids:
        per_arm_dev[arm_id] = _aggregate_corpus_metrics(DEV_COHORTS, summaries_mp3, summaries_mp1, raw_rows_mp3, arm_id)
        per_arm_hist[arm_id] = _aggregate_corpus_metrics(HIST_DIAG_COHORTS, summaries_mp3, summaries_mp1, raw_rows_mp3, arm_id)
        per_arm_all[arm_id] = _aggregate_corpus_metrics(ALL_COHORTS, summaries_mp3, summaries_mp1, raw_rows_mp3, arm_id)

    # 4) Select best candidate by E3 hierarchy strictly on DEV_COHORTS
    pool_candidates = [
        "Arm_A_V5_shipped",
        "Arm_B_V5_OptionB",
        "Arm_A_V5_optC_ctrl",
        "Arm_C_MS_V1_scoped",
        "Arm_C_MS_V1_scoped_OptionB",
        "Arm_C_scoped_cap8",
        "Arm_C_scoped_cap16",
        "Arm_C_scoped_OptionB_cap8",
        "Arm_C_scoped_OptionB_cap16",
        "Arm_D_93d_scoped",
        "Arm_D_93d_scoped_OptionB",
        "Arm_D_scoped_cap8",
        "Arm_D_scoped_cap16",
        "Arm_D_scoped_OptionB_cap8",
        "Arm_D_scoped_OptionB_cap16",
    ]
    def _rank_key(aid: str) -> tuple[Any, ...]:
        m = per_arm_dev[aid]
        s = m["mp_3"]
        return (
            s["wrong_served"],
            -s["solved_positives"],
            m["per_case_plan_losses_vs_v5_count"],
            m["per_case_plan_losses_vs_m0_count"],
            -s["total_plans"],
            s["expanded_states_sum"],
            s["candidate_ops_evaluated_sum"],
            s["policy_calls_after_p1_sum"],
            s["wall_ms_sum"],
        )

    ranked_pool = sorted(pool_candidates, key=_rank_key)
    selected_arm = ranked_pool[0]
    selected_is_93d = ("93d" in selected_arm) or ("_D_" in selected_arm)
    selected_is_ms_v1 = ("MS_V1" in selected_arm) or ("_C_" in selected_arm)
    e5_readiness = _check_93d_promotion_readiness(policies, cohorts=cohorts) if selected_is_93d else None

    # Check if MS-V1 vs 93d paired Option C closure succeeded cleanly
    d6_zero_loss_arms = [a for a in pool_candidates if per_arm_all[a]["per_case_plan_losses_vs_v5_count"] == 0 and per_arm_all[a]["per_case_plan_losses_vs_m0_count"] == 0]

    # Separate Option C + Option B + Rekey + Cap8/16 attribution summaries on multi-goal cases
    mg_only_summary: dict[str, Any] = {}
    for arm_id in ("M0_opt_s2", "Arm_A_V5_shipped", "Arm_A_V5_optC_ctrl", "Arm_C_MS_V1_scoped", "Arm_C_MS_V1_scoped_OptionB", "Arm_C_scoped_cap8", "Arm_C_scoped_cap16", "Arm_D_93d_scoped", "Arm_D_93d_scoped_OptionB", "Arm_D_scoped_cap8", "Arm_D_scoped_cap16"):
        mg_rows = [r for c in ALL_COHORTS for r in raw_rows_mp3[c][arm_id] if r["is_multigoal"]]
        mg_only_summary[arm_id] = C0._summarize_rows(mg_rows)

    closure_doc = {
        "schema_version": "multiplan-regression-closure/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "d1_p75_70_trace": d1_trace,
        "hidden_cancellation_discovery": {
            "93d_guideall_prospective_75_total_plans": summaries_mp3["Prospective_75"]["Ctrl_93d_guideall"]["total_plans"],
            "93d_guideall_p75_70_plans": d1_trace["traces"]["Ctrl_93d_guideall"]["plans_count"],
            "93d_guideall_plan_losses_vs_v5_p75": _pair_case_diffs(raw_rows_mp3["Prospective_75"]["Ctrl_93d_guideall"], raw_rows_mp3["Prospective_75"]["Arm_A_V5_shipped"], "Prospective_75")["plan_losses"],
            "93d_guideall_plan_gains_vs_v5_p75": _pair_case_diffs(raw_rows_mp3["Prospective_75"]["Ctrl_93d_guideall"], raw_rows_mp3["Prospective_75"]["Arm_A_V5_shipped"], "Prospective_75")["plan_gains"],
            "ms_v1_guideall_plan_losses_vs_v5_p75": _pair_case_diffs(raw_rows_mp3["Prospective_75"]["Ctrl_MS_V1_guideall"], raw_rows_mp3["Prospective_75"]["Arm_A_V5_shipped"], "Prospective_75")["plan_losses"],
            "ms_v1_guideall_plan_gains_vs_v5_p75": _pair_case_diffs(raw_rows_mp3["Prospective_75"]["Ctrl_MS_V1_guideall"], raw_rows_mp3["Prospective_75"]["Arm_A_V5_shipped"], "Prospective_75")["plan_gains"],
        },
        "d5_rekey_frontier_ablation_all_cohorts": {
            k: per_arm_all[k] for k in ("Arm_C_MS_V1_scoped", "Arm_C_MS_V1_scoped_norekey", "Arm_D_93d_scoped", "Arm_D_93d_scoped_norekey")
        },
        "d4_post_first_plan_budget_multigoal_only": mg_only_summary,
        "d6_per_case_completeness_all_7_cohorts": {
            aid: {
                "mp3_total_plans": per_arm_all[aid]["mp_3"]["total_plans"],
                "mp3_solved_positives": per_arm_all[aid]["mp_3"]["solved_positives"],
                "mp3_wrong_served": per_arm_all[aid]["mp_3"]["wrong_served"],
                "mp3_expanded_states": per_arm_all[aid]["mp_3"]["expanded_states_sum"],
                "mp3_policy_calls_after_p1": per_arm_all[aid]["mp_3"]["policy_calls_after_p1_sum"],
                "plan_losses_vs_v5_count": per_arm_all[aid]["per_case_plan_losses_vs_v5_count"],
                "plan_losses_vs_v5": per_arm_all[aid]["per_case_plan_losses_vs_v5"],
                "plan_losses_vs_m0_count": per_arm_all[aid]["per_case_plan_losses_vs_m0_count"],
                "plan_losses_vs_m0": per_arm_all[aid]["per_case_plan_losses_vs_m0"],
                "plan_gains_vs_v5_count": per_arm_all[aid]["per_case_plan_gains_vs_v5_count"],
                "plan_gains_vs_m0_count": per_arm_all[aid]["per_case_plan_gains_vs_m0_count"],
            }
            for aid in all_arm_ids
        },
        "d6_zero_loss_arms_across_all_7_cohorts": d6_zero_loss_arms,
        "stage_aware_d3_needed": selected_arm not in d6_zero_loss_arms,
    }
    (RUN_DIR / "MULTIPLAN_REGRESSION_CLOSURE.json").write_text(json.dumps(closure_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    # E2 attribution comparison & E4 selection freeze
    sel_doc = {
        "schema_version": "model2-candidate-selection/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "e4_selection_discipline": {
            "selection_corpora": list(DEV_COHORTS),
            "historical_diagnostic_only_corpora": list(HIST_DIAG_COHORTS),
            "ad_fresh_eval_touched": False,
        },
        "e1_e3_ranked_pool_on_dev": [
            {"rank": i + 1, "arm_id": aid, **per_arm_dev[aid]}
            for i, aid in enumerate(ranked_pool)
        ],
        "selected_candidate": {
            "arm_id": selected_arm,
            "model_family": ("DomainAware_93d" if selected_is_93d else ("MS_V1" if selected_is_ms_v1 else "V5")),
            "artifact_sha256": (C0.ARM6_SHA if selected_is_93d else (C0.MS_V1_SHA if selected_is_ms_v1 else C0.V5_SHA)),
            "feature_schema": (P.POLICY_FEATURE_SCHEMA_V3 if (selected_is_93d or selected_is_ms_v1) else P.POLICY_FEATURE_SCHEMA),
            "controller_config": (
                _v5_shipped_guide_kw()
                if selected_arm in ("Arm_A_V5_shipped", "Arm_B_V5_OptionB")
                else _integrated_guide_kw(
                    goal_scoped_first_plan_only=True,
                    rekey_frontier_on_stop=True,
                    post_first_plan_max_calls=(8 if "cap8" in selected_arm else (16 if "cap16" in selected_arm else None)),
                )
            ),
            "preserve_multigoal_focus_across_plans": ("OptionB" in selected_arm),
            "dev_metrics": per_arm_dev[selected_arm],
            "historical_diagnostic_metrics": per_arm_hist[selected_arm],
        },
        "e2_fair_comparison_and_attribution": {
            "by_cohort_mp3": summaries_mp3,
            "by_cohort_mp1": summaries_mp1,
            "dev_corpus_summaries": {aid: per_arm_dev[aid] for aid in all_arm_ids},
            "hist_diagnostic_summaries": {aid: per_arm_hist[aid] for aid in all_arm_ids},
            "attribution_note": {
                "deterministic_m0_exp_dev_mp3": per_arm_dev["M0_opt_s2"]["mp_3"]["expanded_states_sum"],
                "v5_shipped_exp_dev_mp3": per_arm_dev["Arm_A_V5_shipped"]["mp_3"]["expanded_states_sum"],
                "v5_weights_with_option_c_ctrl_exp_dev_mp3": per_arm_dev["Arm_A_V5_optC_ctrl"]["mp_3"]["expanded_states_sum"],
                "ms_v1_option_c_exp_dev_mp3": per_arm_dev["Arm_C_MS_V1_scoped"]["mp_3"]["expanded_states_sum"],
                "93d_option_c_exp_dev_mp3": per_arm_dev["Arm_D_93d_scoped"]["mp_3"]["expanded_states_sum"],
            },
        },
        "e5_promotion_readiness": e5_readiness,
    }
    (RUN_DIR / "MODEL2_CANDIDATE_SELECTION.json").write_text(json.dumps(sel_doc, indent=2, ensure_ascii=False), encoding="utf-8")

    # Markdown report (GOAL_SCOPED_AND_STAGE_AWARE_GUIDANCE_REPORT.md)
    t_m0 = d1_trace["traces"]["M0"]
    t_ms_g = d1_trace["traces"]["Ctrl_MS_V1_guideall"]
    t_93_g = d1_trace["traces"]["Ctrl_93d_guideall"]
    t_ms_s = d1_trace["traces"]["Arm_C_MS_V1_scoped"]
    t_93_s = d1_trace["traces"]["Arm_D_93d_scoped"]
    md_lines = [
        "# Goal-Scoped & Stage-Aware Adaptive Guidance Report (Cycle 1 / Phases D & E)",
        "",
        f"- Generated UTC: `{sel_doc['generated_at_utc']}`",
        f"- Selected Candidate on Dev Corpus: **`{selected_arm}`** (`stage_aware_d3_needed = {closure_doc['stage_aware_d3_needed']}`)",
        "",
        "## 1. D1 Diagnosis: `P75_70_m0_regtri_vol`",
        "",
        "| Arm | Plans | Exp | CandOps | Calls B/A | Fallback/Stop | Failure |",
        "|---|---:|---:|---:|---:|---|---|",
        f"| M0 | {t_m0['plans_count']} | {t_m0['expanded_states']} | {t_m0['candidate_operators_evaluated']} | 0/0 | - | {t_m0['failure_code']} |",
        f"| MS-V1 guide-all | {t_ms_g['plans_count']} | {t_ms_g['expanded_states']} | {t_ms_g['candidate_operators_evaluated']} | {t_ms_g['policy_calls_before_p1']}/{t_ms_g['policy_calls_after_p1']} | {t_ms_g['fallback_reason']} | {t_ms_g['failure_code']} |",
        f"| 93d guide-all | {t_93_g['plans_count']} | {t_93_g['expanded_states']} | {t_93_g['candidate_operators_evaluated']} | {t_93_g['policy_calls_before_p1']}/{t_93_g['policy_calls_after_p1']} | {t_93_g['fallback_reason']} | {t_93_g['failure_code']} |",
        f"| MS-V1 Option C (`goal_scoped`) | {t_ms_s['plans_count']} | {t_ms_s['expanded_states']} | {t_ms_s['candidate_operators_evaluated']} | {t_ms_s['policy_calls_before_p1']}/{t_ms_s['policy_calls_after_p1']} | {t_ms_s['fallback_reason']} | {t_ms_s['failure_code']} |",
        f"| 93d Option C (`goal_scoped`) | {t_93_s['plans_count']} | {t_93_s['expanded_states']} | {t_93_s['candidate_operators_evaluated']} | {t_93_s['policy_calls_before_p1']}/{t_93_s['policy_calls_after_p1']} | {t_93_s['fallback_reason']} | {t_93_s['failure_code']} |",
        "",
        f"- **93d vs MS-V1 guide-all on `P75_70_m0_regtri_vol`:** `Ctrl_MS_V1_guideall` got {t_ms_g['plans_count']} plan(s) (`cand={t_ms_g['candidate_operators_evaluated']}`, `{t_ms_g['policy_calls_after_p1']}` after-P1 calls), whereas `Ctrl_93d_guideall` got {t_93_g['plans_count']} plan(s) (`cand={t_93_g['candidate_operators_evaluated']}`, `{t_93_g['policy_calls_after_p1']}` after-P1 calls); per-case `Prospective_75` losses/gains vs V5 for 93d guide-all: {len(closure_doc['hidden_cancellation_discovery']['93d_guideall_plan_losses_vs_v5_p75'])} losses / {len(closure_doc['hidden_cancellation_discovery']['93d_guideall_plan_gains_vs_v5_p75'])} gains.",
        "",
        "## 2. E1-E4 Development Corpus Ranking (`mp=3`: `Prospective_75 + Multi_goal_cohort + ms_dev + ms_final_eval`)",
        "",
        "| Rank | Arm | Wrong | Solved | Plans | Losses vs V5 | Losses vs M0 | Exp | CandOps | After-P1 Calls | Wall ms |",
        "|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for entry in sel_doc["e1_e3_ranked_pool_on_dev"]:
        s = entry["mp_3"]
        md_lines.append(
            f"| {entry['rank']} | `{entry['arm_id']}` | {s['wrong_served']} | {s['solved_positives']}/{s['positives']} | {s['total_plans']} | "
            f"{entry['per_case_plan_losses_vs_v5_count']} | {entry['per_case_plan_losses_vs_m0_count']} | "
            f"{s['expanded_states_sum']} | {s['candidate_ops_evaluated_sum']} | {s['policy_calls_after_p1_sum']} | {s['wall_ms_sum']} |"
        )
    (RUN_DIR / "GOAL_SCOPED_AND_STAGE_AWARE_GUIDANCE_REPORT.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "elapsed_s": closure_doc["elapsed_s"],
        "selected_arm": selected_arm,
        "d6_zero_loss_arms_count": len(d6_zero_loss_arms),
        "stage_aware_d3_needed": closure_doc["stage_aware_d3_needed"],
        "dev_summary_top3": [
            {
                "arm": r["arm_id"],
                "solved": r["mp_3"]["solved_positives"],
                "plans": r["mp_3"]["total_plans"],
                "losses_v5": r["per_case_plan_losses_vs_v5_count"],
                "losses_m0": r["per_case_plan_losses_vs_m0_count"],
                "exp": r["mp_3"]["expanded_states_sum"],
                "after_calls": r["mp_3"]["policy_calls_after_p1_sum"],
            }
            for r in sel_doc["e1_e3_ranked_pool_on_dev"][:5]
        ],
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
