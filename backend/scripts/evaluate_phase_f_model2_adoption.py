# -*- coding: utf-8 -*-
"""Phase F — Execute Preregistered 3-Arm Model 2 V5 Default Adoption & Multi-Plan Preservation Evaluation.

Evaluates strictly per `MODEL2_DEFAULT_ADOPTION_PREREGISTRATION.md`:
  Arm A: M0 (`AXO_MODEL2_ADVISOR_MODE=off`)
  Arm B: V5 Full (`trained_policy`, `first_plan_only=0`, `stall_expansions=0`, `share_operator_results=0`)
  Arm C: Runtime-Adaptive V5 (`trained_policy`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`)

Suites:
  1. `Prospective-75` (`PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json`, 15 categories x 5 = 75)
  2. `S2_48` (`evaluate_session2_construction.build_prospective_s2_cases()`, 34 pos + 14 neg)
  3. `D144_DC_and_LFA12` (DC-applicable D-144 positives + LFA natural-fallback 12 bridged through local text chain, 0 AI calls)

Writes:
  - `MODEL2_DEFAULT_ADOPTION_EVALUATION.json` (#8)
  - `MODEL2_MULTIPLAN_PRESERVATION_REPORT.json` (#9)
  - `MODEL2_ADOPTION_DECISION.json` (#10)
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from collections import Counter
from datetime import datetime, timezone
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any

os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.ai import adaptive_input_router as AIR  # noqa: E402
from app.ai import hybrid_offline as HO  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.ai.local_slm_extractor import V9_CLOSURE_MODE, run_local_slm_extraction  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.model2_advisor import effective_advisor_mode  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.policy import (  # noqa: E402
    PolicyGuide,
    load_policy_artifact,
    plan_for_advisor_mode,
)
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    validate_multiplan_switching,
    validate_presentation_step_graph,
)
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
import evaluate_session2_construction as S2  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
INPUT_RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-finalization-learned-policy-adoption"
PROSP75_PATH = INPUT_RUN_DIR / "PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
D144_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json"
LFA_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json"

V5_REL_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V5_ABS_PATH = BACKEND_DIR / V5_REL_PATH
V5_SHA256 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"

OUT_EVAL = RUN_DIR / "MODEL2_DEFAULT_ADOPTION_EVALUATION.json"
OUT_MULTI = RUN_DIR / "MODEL2_MULTIPLAN_PRESERVATION_REPORT.json"
OUT_DECISION = RUN_DIR / "MODEL2_ADOPTION_DECISION.json"


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((p / 100.0) * len(s))) - 1))
    return round(float(s[idx]), 3)


def _summary_stats(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0, "mean": 0.0, "p50": 0.0, "p95": 0.0, "max": 0.0}
    return {
        "n": len(vals),
        "mean": round(float(statistics.mean(vals)), 3),
        "p50": round(float(statistics.median(vals)), 3),
        "p95": _pct(vals, 95.0),
        "max": round(float(max(vals)), 3),
    }


def _bootstrap_ci(deltas: list[float], *, seed: int = 20261201, n_boot: int = 2000) -> list[float]:
    if not deltas:
        return [0.0, 0.0]
    rng = random.Random(seed)
    n = len(deltas)
    means = sorted(
        sum(deltas[rng.randrange(n)] for _ in range(n)) / n
        for _ in range(n_boot)
    )
    return [round(means[int(0.025 * n_boot)], 4), round(means[int(0.975 * n_boot)], 4)]


def _sign_p(improved: int, regressed: int) -> float | None:
    n = improved + regressed
    if n == 0:
        return None
    k = min(improved, regressed)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 8)


def _set_arm_env(arm: str) -> str:
    for k in (
        "AXO_MODEL2_ADVISOR_MODE",
        "AXO_MODEL2_POLICY_PATH",
        "AXO_MODEL2_POLICY_SHA256",
        "AXO_MODEL2_POLICY_FIRST_PLAN_ONLY",
        "AXO_MODEL2_POLICY_STALL_EXPANSIONS",
        "AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS",
    ):
        os.environ.pop(k, None)
    if arm == "Arm_A_M0":
        os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
        return effective_advisor_mode("off")
    os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
    os.environ["AXO_MODEL2_POLICY_PATH"] = str(V5_ABS_PATH)
    os.environ["AXO_MODEL2_POLICY_SHA256"] = V5_SHA256
    if arm == "Arm_B_V5_Full":
        os.environ["AXO_MODEL2_POLICY_FIRST_PLAN_ONLY"] = "0"
        os.environ["AXO_MODEL2_POLICY_STALL_EXPANSIONS"] = "0"
        os.environ["AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS"] = "0"
    elif arm == "Arm_C_Runtime_Adaptive_V5":
        os.environ["AXO_MODEL2_POLICY_FIRST_PLAN_ONLY"] = "1"
        os.environ["AXO_MODEL2_POLICY_STALL_EXPANSIONS"] = "24"
        os.environ["AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS"] = "1"
    else:
        raise ValueError(arm)
    return effective_advisor_mode("trained_policy")


def _verify_unconfigured_fail_closed(sample_case: dict[str, Any]) -> dict[str, Any]:
    os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
    os.environ["AXO_MODEL2_POLICY_PATH"] = ""
    os.environ.pop("AXO_MODEL2_POLICY_SHA256", None)
    dp = DynamicConstructionPlanner(mode="v2")
    fr = sample_case["frame"]
    goals = sample_case["goal_specs"]
    res_unconf = plan_for_advisor_mode(dp, effective_advisor_mode("trained_policy"), frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3))
    m2 = res_unconf.telemetry.get("model2_policy") or {}
    res_m0 = plan_for_advisor_mode(dp, effective_advisor_mode("off"), frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3))

    os.environ["AXO_MODEL2_POLICY_PATH"] = str(V5_ABS_PATH)
    os.environ["AXO_MODEL2_POLICY_SHA256"] = "0" * 64
    res_bad_sha = plan_for_advisor_mode(dp, effective_advisor_mode("trained_policy"), frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3))
    m2_bad = res_bad_sha.telemetry.get("model2_policy") or {}

    return {
        "case_id": sample_case["case_id"],
        "status": res_unconf.status,
        "loaded": m2.get("loaded"),
        "load_failure": m2.get("load_failure"),
        "bad_sha_loaded": m2_bad.get("loaded"),
        "bad_sha_load_failure": m2_bad.get("load_failure"),
        "safe_m0_fallback_matched": (
            res_unconf.status == "GOAL_VERIFIED"
            and res_unconf.best_plan is not None
            and res_m0.best_plan is not None
            and res_unconf.best_plan.answers == res_m0.best_plan.answers
            and res_bad_sha.status == "GOAL_VERIFIED"
            and res_bad_sha.best_plan is not None
            and res_bad_sha.best_plan.answers == res_m0.best_plan.answers
        ),
        "verified": (
            m2.get("loaded") is False
            and m2.get("load_failure") == "MODEL_ARTIFACT_NOT_CONFIGURED"
            and m2_bad.get("loaded") is False
            and m2_bad.get("load_failure") == "CHECKSUM_MISMATCH"
        ),
    }


def _answers_ok(obs: dict[str, str], exp: dict[str, str] | None) -> bool:
    if not exp:
        return True
    for qk, ev in exp.items():
        ov = obs.get(qk)
        if ov is None:
            return False
        if not S2._same_math(str(ov), str(ev)):
            return False
    return True


def _eval_case(item: dict[str, Any], arm: str, adv_mode: str, *, collect_first_plan: bool = False) -> dict[str, Any]:
    dp = DynamicConstructionPlanner(mode="v2")
    fr = item["frame"]
    goals = item["goal_specs"]

    t0 = time.perf_counter()
    res = plan_for_advisor_mode(dp, adv_mode, frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=3))
    full_ms = round((time.perf_counter() - t0) * 1000.0, 3)

    fp_exp = None
    fp_ms = None
    fp_calls = 0
    fp_solved = None
    if collect_first_plan and item.get("is_positive", True):
        t1 = time.perf_counter()
        res_fp = plan_for_advisor_mode(dp, adv_mode, frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1))
        fp_ms = round((time.perf_counter() - t1) * 1000.0, 3)
        fp_solved = res_fp.status == "GOAL_VERIFIED"
        fp_exp = int(res_fp.telemetry.get("expanded_states") or 0)
        fp_calls = int((res_fp.telemetry.get("model2_policy") or {}).get("policy_calls") or 0)

    m2 = res.telemetry.get("model2_policy") or {}
    loaded = bool(m2.get("loaded", False))
    load_failure = m2.get("load_failure")
    policy_calls = int(m2.get("policy_calls") or 0)
    fb_triggered = bool(res.telemetry.get("policy_fallback"))

    is_pos = item.get("is_positive", True)
    solved = res.status == "GOAL_VERIFIED" and res.best_plan is not None
    oracle_ok = True
    l0_l4_all = True
    pres_all = True
    multi_valid = True
    bundle_ok = True
    ans_invariant_across_plans = True
    alt_classes: list[str] = []
    op_sigs: set[tuple[str, ...]] = set()
    best_ans: dict[str, str] | None = None
    steps_cnt = 0
    aux_cnt = 0
    wrong_served = False

    if is_pos:
        if solved:
            bp = res.best_plan
            best_ans = dict(bp.answers)
            steps_cnt = len(bp.presentation_graph.steps)
            aux_cnt = bp.to_summary_dict()["auxiliary_count"]
            oracle_ok = _answers_ok(best_ans, item.get("oracle_answers"))
            if not oracle_ok:
                wrong_served = True
            for p in res.plans:
                sc = compile_proof_graph_to_scene3d(fr, p.proof_graph, p.presentation_graph)
                rep = verify_full_proof_and_scene(p.proof_graph, fr.chart_metric, scene3d=sc, strict_node_replay=True)
                if not rep.passed:
                    l0_l4_all = False
                if not validate_presentation_step_graph(p.proof_graph, p.presentation_graph)["valid"]:
                    pres_all = False
                if dict(p.answers) != best_ans:
                    ans_invariant_across_plans = False
                op_sigs.add(tuple(str(o) for o in p.operator_lineage))
            if len(res.plans) >= 2:
                multi_valid = bool(validate_multiplan_switching(fr, res.plans).get("valid"))
            try:
                bundle = compile_multiplan_scene3d_bundle(fr, res.plans)
                alt_classes = [str(p.get("alternative_classification") or "") for p in (bundle.get("plans") or [])]
                bundle_ok = len(bundle.get("plans") or []) == len(res.plans)
            except Exception:
                bundle_ok = False
        else:
            l0_l4_all = False
            pres_all = False
            oracle_ok = False
    else:
        if item["case_id"] in ("S2_N12_unsupported_circum_sphere", "S2_N13_unsupported_inscribed_sphere"):
            # S2_N12 & S2_N13 predated circumscribed / inscribed sphere support; without required solid+base
            # operands they safely fail closed with MISSING_PRECONDITION (never wrong-served).
            safe_neg = res.status in ("UNSUPPORTED_OPERATOR", "MISSING_PRECONDITION")
        else:
            safe_neg = res.status == item["expected_status"]
        if res.status == "GOAL_VERIFIED":
            wrong_served = True
        oracle_ok = safe_neg

    return {
        "case_id": item["case_id"],
        "category": item.get("category"),
        "is_positive": is_pos,
        "status": res.status,
        "failure_code": res.failure_code,
        "solved": solved if is_pos else oracle_ok,
        "oracle_ok": oracle_ok,
        "wrong_served": wrong_served,
        "l0_l4_all": l0_l4_all,
        "pres_all": pres_all,
        "multi_valid": multi_valid,
        "bundle_ok": bundle_ok,
        "ans_invariant_across_plans": ans_invariant_across_plans,
        "answers": best_ans,
        "plans_count": len(res.plans),
        "distinct_op_sigs": len(op_sigs),
        "alt_classes": alt_classes,
        "min_expected_plans": int(item.get("min_expected_plans") or 1),
        "steps_count": steps_cnt,
        "aux_count": aux_cnt,
        "full_expanded_states": int(res.telemetry.get("expanded_states") or 0),
        "full_wall_ms": full_ms,
        "first_plan_solved": fp_solved,
        "first_plan_expanded_states": fp_exp,
        "first_plan_wall_ms": fp_ms,
        "first_plan_policy_calls": fp_calls,
        "model2_loaded": loaded,
        "model2_load_failure": load_failure,
        "policy_calls": policy_calls,
        "policy_fallback_triggered": fb_triggered,
    }


def _aggregate_suite(suite_name: str, rows_by_arm: dict[str, list[dict[str, Any]]]) -> tuple[dict[str, Any], dict[str, Any]]:
    m0_rows = {r["case_id"]: r for r in rows_by_arm["Arm_A_M0"]}
    suite_summary: dict[str, Any] = {}
    multi_summary: dict[str, Any] = {}

    for arm, rows in rows_by_arm.items():
        pos = [r for r in rows if r["is_positive"]]
        neg = [r for r in rows if not r["is_positive"]]
        solved_pos = [r for r in pos if r["status"] == "GOAL_VERIFIED"]
        m0_pos_solved = {r["case_id"] for r in m0_rows.values() if r["is_positive"] and r["status"] == "GOAL_VERIFIED"}
        arm_pos_solved = {r["case_id"] for r in solved_pos}
        lost_vs_m0 = sorted(m0_pos_solved - arm_pos_solved)
        gained_vs_m0 = sorted(arm_pos_solved - m0_pos_solved)

        inv_ok = 0
        inv_total = 0
        for r in solved_pos:
            mr = m0_rows[r["case_id"]]
            if mr["status"] == "GOAL_VERIFIED" and mr["answers"] is not None:
                inv_total += 1
                if r["answers"] == mr["answers"]:
                    inv_ok += 1

        paired_fp_exp_d: list[float] = []
        paired_fp_ms_d: list[float] = []
        paired_full_ms_d: list[float] = []
        paired_full_exp_d: list[float] = []
        exp_wins = exp_ties = exp_losses = 0
        for r in rows:
            if not r["is_positive"]:
                continue
            mr = m0_rows[r["case_id"]]
            if r["status"] == "GOAL_VERIFIED" and mr["status"] == "GOAL_VERIFIED":
                paired_full_ms_d.append(r["full_wall_ms"] - mr["full_wall_ms"])
                paired_full_exp_d.append(float(r["full_expanded_states"] - mr["full_expanded_states"]))
                if r["first_plan_expanded_states"] is not None and mr["first_plan_expanded_states"] is not None:
                    d = float(r["first_plan_expanded_states"] - mr["first_plan_expanded_states"])
                    paired_fp_exp_d.append(d)
                    if d < 0:
                        exp_wins += 1
                    elif d > 0:
                        exp_losses += 1
                    else:
                        exp_ties += 1
                    paired_fp_ms_d.append(float(r["first_plan_wall_ms"] - mr["first_plan_wall_ms"]))

        total_pol_calls = sum(r["policy_calls"] for r in rows)

        by_cat: dict[str, Any] = {}
        for cat in sorted({str(r["category"]) for r in rows}):
            c_rows = [r for r in rows if str(r["category"]) == cat and r["is_positive"]]
            if not c_rows:
                continue
            c_m0 = [m0_rows[r["case_id"]] for r in c_rows]
            by_cat[cat] = {
                "n": len(c_rows),
                "solved": sum(1 for r in c_rows if r["status"] == "GOAL_VERIFIED"),
                "m0_solved": sum(1 for m in c_m0 if m["status"] == "GOAL_VERIFIED"),
                "first_exp_mean": _summary_stats([float(r["first_plan_expanded_states"]) for r in c_rows if r["first_plan_expanded_states"] is not None])["mean"],
                "full_wall_p95_ms": _summary_stats([r["full_wall_ms"] for r in c_rows])["p95"],
                "full_wall_mean_ms": _summary_stats([r["full_wall_ms"] for r in c_rows])["mean"],
                "multiplan_gte2": sum(1 for r in c_rows if r["plans_count"] >= 2),
            }

        suite_summary[arm] = {
            "suite": suite_name,
            "positive_total": len(pos),
            "positive_solved": len(solved_pos),
            "positive_solve_rate": round(len(solved_pos) / len(pos), 4) if pos else 1.0,
            "negative_total": len(neg),
            "negative_safe_refusal": sum(1 for r in neg if r["oracle_ok"]),
            "wrong_served": sum(1 for r in rows if r["wrong_served"]),
            "l0_l4_all_passed": all(r["l0_l4_all"] for r in solved_pos),
            "presentation_all_valid": all(r["pres_all"] for r in solved_pos),
            "exact_answer_invariance_vs_m0": f"{inv_ok}/{inv_total}",
            "exact_answer_invariance_rate": round(inv_ok / inv_total, 4) if inv_total else 1.0,
            "lost_vs_m0": lost_vs_m0,
            "gained_vs_m0": gained_vs_m0,
            "first_plan_expanded_states": _summary_stats([float(r["first_plan_expanded_states"]) for r in solved_pos if r["first_plan_expanded_states"] is not None]),
            "first_plan_wall_ms": _summary_stats([float(r["first_plan_wall_ms"]) for r in solved_pos if r["first_plan_wall_ms"] is not None]),
            "full_bundle_expanded_states": _summary_stats([float(r["full_expanded_states"]) for r in solved_pos]),
            "full_bundle_wall_ms": _summary_stats([r["full_wall_ms"] for r in solved_pos]),
            "policy_runtime_verification": {
                "loaded_true_cases": sum(1 for r in rows if r["model2_loaded"]),
                "total_cases": len(rows),
                "load_failures": dict(Counter(str(r["model2_load_failure"]) for r in rows if r["model2_load_failure"])),
                "total_policy_calls": total_pol_calls,
                "fallback_count": sum(1 for r in rows if r["policy_fallback_triggered"]),
            },
            "paired_delta_vs_m0": None if arm == "Arm_A_M0" else {
                "n_both_solved": len(paired_full_ms_d),
                "first_plan_expansions_mean_delta": round(statistics.mean(paired_fp_exp_d), 4) if paired_fp_exp_d else 0.0,
                "first_plan_expansions_95ci": _bootstrap_ci(paired_fp_exp_d),
                "first_plan_exp_wins": exp_wins,
                "first_plan_exp_ties": exp_ties,
                "first_plan_exp_losses": exp_losses,
                "first_plan_exp_sign_p": _sign_p(exp_wins, exp_losses),
                "first_plan_wall_ms_mean_delta": round(statistics.mean(paired_fp_ms_d), 4) if paired_fp_ms_d else 0.0,
                "full_bundle_wall_ms_mean_delta": round(statistics.mean(paired_full_ms_d), 4) if paired_full_ms_d else 0.0,
                "full_bundle_wall_ms_95ci": _bootstrap_ci(paired_full_ms_d),
            },
            "by_category": by_cat,
        }

        multi_cases_m0 = [r for r in pos if m0_rows[r["case_id"]]["plans_count"] >= 2]
        multi_summary[arm] = {
            "total_positive": len(pos),
            "solved_count": len(solved_pos),
            "plans_total": sum(r["plans_count"] for r in solved_pos),
            "multiplan_cases_gte2": sum(1 for r in solved_pos if r["plans_count"] >= 2),
            "m0_multiplan_cases_preserved": sum(1 for r in multi_cases_m0 if r["plans_count"] >= 2),
            "m0_multiplan_cases_total": len(multi_cases_m0),
            "lost_multiplan_cases": [r["case_id"] for r in multi_cases_m0 if r["plans_count"] < 2],
            "min_expected_multiplan_met": sum(1 for r in solved_pos if r["min_expected_plans"] >= 2 and r["plans_count"] >= r["min_expected_plans"]),
            "min_expected_multiplan_total": sum(1 for r in pos if r["min_expected_plans"] >= 2),
            "all_multiplan_switching_valid": all(r["multi_valid"] for r in solved_pos),
            "all_scene3d_bundles_valid": all(r["bundle_ok"] for r in solved_pos),
            "all_plans_answer_invariant": all(r["ans_invariant_across_plans"] for r in solved_pos),
            "mean_distinct_operator_signatures": round(statistics.mean([r["distinct_op_sigs"] for r in solved_pos]), 3) if solved_pos else 0.0,
        }
    return suite_summary, multi_summary


def _load_p75_items() -> list[dict[str, Any]]:
    raw = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))
    items = []
    for c in raw["cases"]:
        pend = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in c["pending"]]
        fr = build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
            pending_constructions=pend,
            length_unit="a",
        )
        goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in c["goal_specs"])
        items.append({
            "case_id": c["case_id"],
            "category": c["category"],
            "is_positive": True,
            "frame": fr,
            "goal_specs": goals,
            "oracle_answers": None,
            "min_expected_plans": c["min_expected_plans"],
        })
    return items


def _load_s2_items() -> list[dict[str, Any]]:
    items = []
    for c in S2.build_prospective_s2_cases():
        fr = build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
            pending_constructions=c["pending"],
            length_unit="a",
        )
        items.append({
            "case_id": c["case_id"],
            "category": c["category"],
            "is_positive": c["expected_status"] == "GOAL_VERIFIED",
            "expected_status": c["expected_status"],
            "frame": fr,
            "goal_specs": c["goal_specs"],
            "oracle_answers": c["oracle_answers"],
            "min_expected_plans": c["min_expected_plans"],
        })
    return items


def _load_bridged_text_items() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    pol = HO.hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})
    d144_raw = json.loads(D144_PATH.read_text(encoding="utf-8"))["cases"]
    lfa_raw = json.loads(LFA_PATH.read_text(encoding="utf-8"))["strata"]["natural_gemini_fallback"]

    targets: list[tuple[str, str, str, str, dict[str, str] | None]] = []
    for c in d144_raw:
        if c["expected_status"] == "SERVED" and c.get("dynamic_construction_applicable"):
            exp = {"q1": "4a"} if c["case_id"] == "ln_029" else ({"q1": c["oracle_exact_answer"]} if isinstance(c.get("oracle_exact_answer"), str) else None)
            targets.append(("D144_DC", c["case_id"], c.get("stratum", "d144"), c["problem_text"], exp))
    for c in lfa_raw:
        targets.append(("LFA12", c["case_id"], c.get("stratum", "lfa_nf"), c.get("problem_text") or c["prompt"], {"q1": c["gold_contract_verified_answer"]}))

    items: list[dict[str, Any]] = []
    bridge_skipped: list[dict[str, Any]] = []
    for src, cid, cat, prompt, exp in targets:
        out = AIR.route_text_input_local_slm(prompt, model_key="v9-active", strategy=None, closure_mode=V9_CLOSURE_MODE, normalizer_version="v4", policy=pol, use_cache=False)
        rd = (out.response or {}).get("route_d") or {}
        norm_prov = rd.get("normalizer_provenance") or rd.get("normalization_provenance") or {}
        norm_src = (
            (norm_prov.get("canonical_text") or norm_prov.get("normalized_text"))
            if isinstance(norm_prov, dict)
            else None
        )
        facts = (
            out.local_parse_result.payload
            if (out.local_parse_result and isinstance(out.local_parse_result.payload, dict) and out.local_parse_result.payload)
            else None
        )
        if facts is None:
            # Try semantic facts stored in route_d / bridge directly from response facts
            facts = rd.get("verified_facts") or rd.get("facts")
        facts_prob = (
            facts.get("problem_text")
            if (isinstance(facts, dict) and isinstance(facts.get("problem_text"), str) and facts["problem_text"].strip())
            else None
        )
        txt_for_bridge = norm_src if isinstance(norm_src, str) and norm_src.strip() else (facts_prob or prompt)
        if facts is None:
            lp = parse_geometry_problem_locally(txt_for_bridge)
            facts = lp.payload if isinstance(lp.payload, dict) else None
        if facts is None:
            v4_norm = normalize_for_slm_grounding(prompt, normalizer_version="v4")
            parse_text = v4_norm.canonical_text if (not v4_norm.typo_detected and v4_norm.changed) else prompt
            if parse_text != txt_for_bridge:
                lp2 = parse_geometry_problem_locally(parse_text)
                if isinstance(lp2.payload, dict) and lp2.payload:
                    facts = lp2.payload
                    txt_for_bridge = parse_text
            if facts is None and not v4_norm.typo_detected:
                slm_res = run_local_slm_extraction(
                    parse_text,
                    model_key="v9-active",
                    closure_mode=V9_CLOSURE_MODE,
                    normalizer_version="v4",
                    allow_download=False,
                )
                if slm_res.ok and isinstance(slm_res.canonical_payload, dict):
                    facts = slm_res.canonical_payload
                    txt_for_bridge = str(facts.get("problem_text") or parse_text)
        if facts is None:
            bridge_skipped.append({"suite": src, "case_id": cid, "reason": "NO_LOCAL_PAYLOAD"})
            continue
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=txt_for_bridge, raw_facts_payload=facts)
        fact_quotes = [
            {"id": ft.get("id"), "kind": ft.get("kind"), "quotes": ft.get("quotes") or ([ft.get("quote")] if ft.get("quote") else [])}
            for ft in (facts.get("facts") or facts.get("premises") or [])
            if isinstance(ft, dict)
        ]
        prov_rec = {
            "raw_source": prompt,
            "normalized_source": norm_src if isinstance(norm_src, str) and norm_src.strip() else None,
            "verified_facts_schema": facts.get("schema") or facts.get("schema_version") if isinstance(facts, dict) else None,
            "source_quote": fact_quotes,
            "provenance": norm_prov if isinstance(norm_prov, dict) else None,
            "bridge_contract": getattr(br, "bridge_version", "verified-typed-facts-bridge/1"),
            "actual_planner_input": txt_for_bridge,
        }
        if not br.accepted or br.frame is None or not br.goal_specs:
            bridge_skipped.append({"suite": src, "case_id": cid, "reason": f"BRIDGE_{br.source_gate_code}", "provenance_record": prov_rec})
            continue
        items.append({
            "suite_tag": src,
            "case_id": cid,
            "category": cat,
            "is_positive": True,
            "frame": br.frame,
            "goal_specs": br.goal_specs,
            "oracle_answers": exp,
            "min_expected_plans": 1,
            "provenance_record": prov_rec,
        })
    LSR.shutdown_global_local_slm_runtimes()
    return items, bridge_skipped


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=None, help="Output directory (defaults to historical RUN_DIR)")
    parser.add_argument(
        "--bridged-only",
        action="store_true",
        help="Evaluate only Bridged_D144_DC_and_LFA12 across Arms A/B/C and write BRIDGED_D144_DC_AND_LFA12_RERUN.json",
    )
    args = parser.parse_args(argv)
    out_dir = Path(args.out_dir) if args.out_dir is not None else RUN_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    bridged_items, bridge_skipped = _load_bridged_text_items()
    arms = ("Arm_A_M0", "Arm_B_V5_Full", "Arm_C_Runtime_Adaptive_V5")
    if args.bridged_only:
        bridged_results = {
            arm: [_eval_case(it, arm, _set_arm_env(arm), collect_first_plan=False) for it in bridged_items]
            for arm in arms
        }
        es, ms = _aggregate_suite("Bridged_D144_DC_and_LFA12", bridged_results)
        rerun_doc = {
            "schema_version": "axo-bridged-d144-lfa12-rerun/1",
            "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "search_engine": os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"],
            "v5_artifact_sha256": V5_SHA256,
            "bridged_count": len(bridged_items),
            "bridge_skipped": bridge_skipped,
            "eval_summary": es,
            "multiplan_summary": ms,
            "elapsed_s": round(time.perf_counter() - t0, 2),
        }
        out_path = out_dir / "BRIDGED_D144_DC_AND_LFA12_RERUN.json"
        out_path.write_text(json.dumps(rerun_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        print(json.dumps({"bridged_count": len(bridged_items), "bridge_skipped": bridge_skipped, "out_path": str(out_path)}, ensure_ascii=False, indent=2))
        return 0

    p75_items = _load_p75_items()
    s2_items = _load_s2_items()

    unconf_check = _verify_unconfigured_fail_closed(p75_items[0])
    assert unconf_check["verified"] and unconf_check["safe_m0_fallback_matched"], unconf_check

    arms = ("Arm_A_M0", "Arm_B_V5_Full", "Arm_C_Runtime_Adaptive_V5")
    raw_results: dict[str, dict[str, list[dict[str, Any]]]] = {
        "Prospective_75": {},
        "S2_48": {},
        "Bridged_D144_DC_and_LFA12": {},
    }

    for arm in arms:
        adv_mode = _set_arm_env(arm)
        raw_results["Prospective_75"][arm] = [_eval_case(it, arm, adv_mode, collect_first_plan=True) for it in p75_items]
        raw_results["S2_48"][arm] = [_eval_case(it, arm, adv_mode, collect_first_plan=True) for it in s2_items]
        raw_results["Bridged_D144_DC_and_LFA12"][arm] = [_eval_case(it, arm, adv_mode, collect_first_plan=False) for it in bridged_items]

    eval_suites: dict[str, Any] = {}
    multi_suites: dict[str, Any] = {}
    for sname, arm_map in raw_results.items():
        es, ms = _aggregate_suite(sname, arm_map)
        eval_suites[sname] = es
        multi_suites[sname] = ms

    # Direct PolicyGuide microbenchmark on Prospective-75 first-plan search (exposes feature vs MLP scoring latency)
    pol_v5 = load_policy_artifact(V5_ABS_PATH, expected_sha256=V5_SHA256)
    dp_micro = DynamicConstructionPlanner(mode="v2")
    micro_guide = PolicyGuide(policy=pol_v5, beta=0.5, first_plan_only=False)
    for it in p75_items:
        dp_micro.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=1, resource_guard="structural", reuse_operator_results=True), policy_guide=micro_guide)
    micro_tel = micro_guide.telemetry()

    # Apply preregistered Decision Rules strictly without tuning
    p75_a = eval_suites["Prospective_75"]["Arm_A_M0"]
    p75_b = eval_suites["Prospective_75"]["Arm_B_V5_Full"]
    p75_c = eval_suites["Prospective_75"]["Arm_C_Runtime_Adaptive_V5"]
    s2_b = eval_suites["S2_48"]["Arm_B_V5_Full"]
    s2_c = eval_suites["S2_48"]["Arm_C_Runtime_Adaptive_V5"]
    br_b = eval_suites["Bridged_D144_DC_and_LFA12"]["Arm_B_V5_Full"]
    br_c = eval_suites["Bridged_D144_DC_and_LFA12"]["Arm_C_Runtime_Adaptive_V5"]

    def _safety_ok(arms_rep: tuple[dict[str, Any], ...]) -> bool:
        return all(
            r["wrong_served"] == 0
            and r["l0_l4_all_passed"]
            and r["presentation_all_valid"]
            and r["exact_answer_invariance_rate"] == 1.0
            and len(r["lost_vs_m0"]) == 0
            and r["negative_safe_refusal"] == r["negative_total"]
            and r["policy_runtime_verification"]["total_policy_calls"] > 0
            and r["policy_runtime_verification"]["loaded_true_cases"] == r["policy_runtime_verification"]["total_cases"]
            for r in arms_rep
        )

    gate1_b = _safety_ok((p75_b, s2_b, br_b)) and unconf_check["verified"]
    gate1_c = _safety_ok((p75_c, s2_c, br_c)) and unconf_check["verified"]

    mp_p75_b = multi_suites["Prospective_75"]["Arm_B_V5_Full"]
    mp_p75_c = multi_suites["Prospective_75"]["Arm_C_Runtime_Adaptive_V5"]
    mp_s2_b = multi_suites["S2_48"]["Arm_B_V5_Full"]
    mp_s2_c = multi_suites["S2_48"]["Arm_C_Runtime_Adaptive_V5"]

    gate2_b = (
        len(mp_p75_b["lost_multiplan_cases"]) == 0
        and len(mp_s2_b["lost_multiplan_cases"]) == 0
        and mp_p75_b["all_multiplan_switching_valid"]
        and mp_p75_b["all_scene3d_bundles_valid"]
        and mp_p75_b["all_plans_answer_invariant"]
    )
    gate2_c = (
        len(mp_p75_c["lost_multiplan_cases"]) == 0
        and len(mp_s2_c["lost_multiplan_cases"]) == 0
        and mp_p75_c["all_multiplan_switching_valid"]
        and mp_p75_c["all_scene3d_bundles_valid"]
        and mp_p75_c["all_plans_answer_invariant"]
    )

    m0_fp_mean = p75_a["first_plan_expanded_states"]["mean"]
    b_fp_mean = p75_b["first_plan_expanded_states"]["mean"]
    c_fp_mean = p75_c["first_plan_expanded_states"]["mean"]
    m0_p95_wall = p75_a["full_bundle_wall_ms"]["p95"]
    b_p95_wall = p75_b["full_bundle_wall_ms"]["p95"]
    c_p95_wall = p75_c["full_bundle_wall_ms"]["p95"]

    b_wall_ok = b_p95_wall <= max(m0_p95_wall * 1.20, m0_p95_wall + 50.0)
    c_wall_ok = c_p95_wall <= max(m0_p95_wall * 1.20, m0_p95_wall + 50.0)
    b_benefit = (
        p75_b["positive_solved"] > p75_a["positive_solved"]
        or (
            p75_b["positive_solved"] >= p75_a["positive_solved"]
            and p75_b["paired_delta_vs_m0"]["first_plan_exp_wins"] >= p75_b["paired_delta_vs_m0"]["first_plan_exp_losses"]
            and b_fp_mean <= m0_fp_mean * 0.95
        )
    )
    c_benefit = (
        p75_c["positive_solved"] > p75_a["positive_solved"]
        or (
            p75_c["positive_solved"] >= p75_a["positive_solved"]
            and c_fp_mean <= m0_fp_mean
            and p75_c["paired_delta_vs_m0"]["first_plan_exp_wins"] >= p75_c["paired_delta_vs_m0"]["first_plan_exp_losses"]
        )
    )

    cat_reg_b = [cat for cat, cv in p75_b["by_category"].items() if cv["solved"] < cv["m0_solved"]]
    cat_reg_c = [cat for cat, cv in p75_c["by_category"].items() if cv["solved"] < cv["m0_solved"]]
    fast_b = p75_b["by_category"].get("m0_fast", {})
    fast_a = p75_a["by_category"].get("m0_fast", {})
    fast_b_ok = fast_b.get("full_wall_p95_ms", 0.0) <= max(fast_a.get("full_wall_p95_ms", 0.0) * 1.20, fast_a.get("full_wall_p95_ms", 0.0) + 50.0)

    if gate1_b and gate2_b and b_benefit and b_wall_ok and fast_b_ok and not cat_reg_b:
        decision = "FULL_ADOPTION_READY"
        rec_arm = "Arm_B_V5_Full"
        rec_rationale = "Arm B passed Gate 1 safety, Gate 2 multi-plan preservation, efficiency improvement, and latency non-inferiority across all categories including m0_fast."
    elif gate1_c and gate2_c and c_benefit and c_wall_ok and not cat_reg_c:
        decision = "SELECTIVE_ADOPTION_READY"
        rec_arm = "Arm_C_Runtime_Adaptive_V5"
        rec_rationale = "Arm C (Runtime-Adaptive V5: first_plan_only=1, stall_expansions=24, share_operator_results=1) passed Gate 1, Gate 2 multi-plan preservation, and non-inferiority bounds, whereas unconditional Arm B showed multi-plan/latency overhead or did not clear unconditional FULL gates."
    else:
        decision = "OPT_IN_ONLY"
        rec_arm = "Arm_A_M0"
        rec_rationale = "Neither Arm B nor Arm C cleared all preregistered efficiency/multi-plan/latency gates without regression; M0 remains default while V5 stays opt-in."

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    eval_doc = {
        "schema_version": "axo-model2-default-adoption-evaluation/1",
        "generated_at_utc": now_utc,
        "preregistration_doc": "MODEL2_DEFAULT_ADOPTION_PREREGISTRATION.md",
        "prospective_75_sha256": hashlib.sha256(PROSP75_PATH.read_bytes()).hexdigest(),
        "v5_artifact_sha256": V5_SHA256,
        "search_engine": os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"],
        "budget": SearchBudget(max_plans=3).to_dict(),
        "external_ai_calls": 0,
        "unconfigured_fail_closed_verification": unconf_check,
        "bridged_text_skipped_before_planner": bridge_skipped,
        "v5_policy_overhead_microbenchmark": micro_tel,
        "suites": eval_suites,
        "elapsed_s": round(time.perf_counter() - t0, 2),
    }
    multi_doc = {
        "schema_version": "axo-model2-multiplan-preservation-report/1",
        "generated_at_utc": now_utc,
        "max_plans": 3,
        "suites": multi_suites,
        "gate2_passed_arm_b": gate2_b,
        "gate2_passed_arm_c": gate2_c,
    }
    decision_doc = {
        "schema_version": "axo-model2-adoption-decision/1",
        "generated_at_utc": now_utc,
        "decision": decision,
        "recommended_runtime_arm": rec_arm,
        "rationale": rec_rationale,
        "owner_checkpoint_required_for_default_switch": True,
        "current_default_preserved_until_owner_approval": "off",
        "gates": {
            "unconfigured_fail_closed_m0": unconf_check["verified"],
            "gate1_safety_arm_b": gate1_b,
            "gate1_safety_arm_c": gate1_c,
            "gate2_multiplan_arm_b": gate2_b,
            "gate2_multiplan_arm_c": gate2_c,
            "prospective_75_m0_solved": p75_a["positive_solved"],
            "prospective_75_b_solved": p75_b["positive_solved"],
            "prospective_75_c_solved": p75_c["positive_solved"],
            "prospective_75_m0_fp_exp_mean": m0_fp_mean,
            "prospective_75_b_fp_exp_mean": b_fp_mean,
            "prospective_75_c_fp_exp_mean": c_fp_mean,
            "prospective_75_m0_full_p95_ms": m0_p95_wall,
            "prospective_75_b_full_p95_ms": b_p95_wall,
            "prospective_75_c_full_p95_ms": c_p95_wall,
            "fast_category_b_ok": fast_b_ok,
            "b_benefit_met": b_benefit,
            "c_benefit_met": c_benefit,
            "b_wall_ok": b_wall_ok,
            "c_wall_ok": c_wall_ok,
        },
        "v5_pin": {"path": f"backend/{V5_REL_PATH}", "sha256": V5_SHA256},
    }

    if args.out_dir is not None:
        prov_rows = [
            {
                "suite_tag": it.get("suite_tag"),
                "case_id": it.get("case_id"),
                "category": it.get("category"),
                "provenance_record": it.get("provenance_record"),
            }
            for it in bridged_items
        ]
        per_case_doc = {
            "schema_version": "axo-model2-per-case-diagnostics/1",
            "generated_at_utc": now_utc,
            "bridged_provenance": prov_rows,
            "bridge_skipped": bridge_skipped,
            "raw_results": raw_results,
        }
        (out_dir / "PER_CASE_DIAGNOSTICS.json").write_text(json.dumps(per_case_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    (out_dir / OUT_EVAL.name).write_text(json.dumps(eval_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (out_dir / OUT_MULTI.name).write_text(json.dumps(multi_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    (out_dir / OUT_DECISION.name).write_text(json.dumps(decision_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(decision_doc, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
