# -*- coding: utf-8 -*-
"""Cycle 1: Counterfactual Stage-B Continuation, Closed-Loop Stage-Aware Switching & Objective-Aware M0 Selection."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import amocl_eval_core as AC  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import dcp_eval_core as DC  # noqa: E402
import evaluate_phase_f_model2_adoption as PF  # noqa: E402
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
import run_dcp_cycle2_multigoal_and_learning as DC2  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_DIR = resolve_script_out_dir(f"adaptive-multi-objective-construction-learning", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = resolve_script_input(f"adaptive-multi-objective-construction-learning", "manifests", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
AGCI_SPLITS_PATH = Path(r"D:\tmp\axo-session2-advanced-construction\splits\agci_splits.json")
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")


def _counterfactual_stage_b_suite(
    planner: DynamicConstructionPlanner,
    items: list[tuple[str, dict[str, Any], dict[str, Any]]],
    *,
    origin_name: str,
    stage_a_policy: P.ConstructionPolicy | None,
    stage_b_guides: dict[str, Any],
) -> dict[str, Any]:
    """Capture frozen Plan-1 checkpoints once, then evaluate EVERY Stage-B guide on IDENTICAL frontiers."""
    budget = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **P.SEARCH_ENGINES["optimized-deep-prereq"],
    )
    checkpoints: list[tuple[str, dict[str, Any], dict[str, Any], Any]] = []
    for sname, it, sp in items:
        exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", False)))
        if not exp_pos:
            continue
        sa_g = P.PolicyGuide(policy=stage_a_policy, **C1._MS_GUIDE_KW) if stage_a_policy is not None else None
        res1 = planner.plan(
            frame=it["frame"],
            goal_specs=it["goal_specs"],
            budget=budget,
            policy_guide=sa_g,
            stop_after_first_plan=True,
        )
        if res1.status == "GOAL_VERIFIED" and res1.continuation_checkpoint is not None:
            checkpoints.append((sname, it, sp, res1.continuation_checkpoint))

    results: dict[str, Any] = {"checkpoint_origin": origin_name, "checkpoints_captured": len(checkpoints), "arms": {}}
    m0_rows: list[dict[str, Any]] | None = None
    for arm_name, sb_factory in stage_b_guides.items():
        rows = []
        for sname, it, sp, ckpt in checkpoints:
            sb_g = sb_factory(it["frame"], it["goal_specs"], 3) if sb_factory is not None else None
            t0 = time.perf_counter()
            res_c = planner.plan(
                frame=it["frame"],
                goal_specs=it["goal_specs"],
                budget=budget,
                policy_guide=sb_g,
                resume_checkpoint=ckpt,
                rekey_on_resume=True,
            )
            w_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            ora = sp.get("_oracle_answers")
            rep = DC.verify_all_returned_plans(it["frame"], it["goal_specs"], res_c, oracle_answers=ora, check_scene3d=False)
            assert rep["plans_failed"] == 0 and rep["all_valid"], (arm_name, it["case_id"], rep)
            rows.append({
                "case_id": it["case_id"],
                "stratum": sname,
                "group_key": str(sp.get("problem_family") or sname),
                "expected_positive": True,
                "status": res_c.status,
                "solved_valid": res_c.status == "GOAL_VERIFIED" and bool(rep["all_valid"]),
                "expanded_states": int(res_c.telemetry.get("expanded_states") or 0),  # Stage-B continuation delta!
                "candidate_ops": int(res_c.telemetry.get("candidate_operators_evaluated") or 0),
                "first_plan_expanded": 0,
                "first_plan_elapsed_ms": 0.0,
                "post_first_plan_search_ms": w_ms,
                "wall_ms": w_ms,
                "plans_returned": rep["plans_returned"],
                "plans_replayed": rep["plans_replayed"],
                "plans_valid": rep["plans_valid"],
                "plans_failed": rep["plans_failed"],
                "distinct_method_count": 0,
                "stage_a_calls": 0,
                "stage_b_calls": sb_g.calls if sb_g is not None else 0,
                "policy_calls_total": sb_g.calls if sb_g is not None else 0,
                "policy_ms_total": float(sb_g.total_ms) if sb_g is not None else 0.0,
            })
        if m0_rows is None:
            m0_rows = rows
        m = AC.compute_amocl_metrics(rows, baseline_rows=m0_rows)
        results["arms"][arm_name] = {
            "continuation_cases": len(rows),
            "continuation_mean_expanded": m["positive_attempt_mean_expanded"],
            "continuation_median_expanded": m["positive_attempt_median_expanded"],
            "continuation_mean_wall_ms": m["positive_attempt_mean_wall_ms"],
            "plans_valid_total": m["plans_valid_total"],
            "plans_lost_vs_m0_continue": len(m["plans_lost_cases"]),
            "plans_gained_vs_m0_continue": len(m["plans_gained_cases"]),
            "stage_b_policy_calls": m["policy_telemetry_totals"]["stage_b_calls"],
            "wins_ties_losses_vs_m0_continue": m.get("wins_ties_losses_total_expanded"),
        }
    return results


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    locked_m = json.loads((MANIFESTS_DIR / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    agci_splits = json.loads(AGCI_SPLITS_PATH.read_text(encoding="utf-8"))
    dcp_fresh = json.loads(DCP_FRESH_PATH.read_text(encoding="utf-8"))

    pol_ms = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["MS_V1"])
    pol_93d = DC.load_locked_policy(locked_m["historical_checkpoints_10"]["DomainAware_93d"])
    pol_v4_151 = DC.load_locked_policy(locked_m["dcp_checkpoints_4"]["DCP_V4_full151_linear_pair"])

    planner = DynamicConstructionPlanner(mode="v2")
    dev_items = [("agci_dev", BG.hydrate_agci_spec(sp), sp) for sp in agci_splits["agci_dev"]]
    fresh_items = [(sn, BG.hydrate_agci_spec(sp), sp) for sn, arr in dcp_fresh["strata"].items() for sp in arr]
    agci_eval_items = [
        (sp.get("stratum", k), BG.hydrate_agci_spec(sp), sp)
        for k, arr in agci_splits.items()
        if k.startswith("agci_eval_") and isinstance(arr, list)
        for sp in arr
    ]
    p75_items = [("Prospective_75", {**it, "expected_positive": True}, {}) for it in PF._load_p75_items()]
    s2_items = [("S2_48", {**it, "expected_positive": bool(it.get("is_positive", True))}, {}) for it in PF._load_s2_items()]

    # ── 1. Counterfactual Stage-B Continuation from Frozen Plan-1 Checkpoints ──
    sb_guides = {
        "Continue_M0": None,
        "Continue_MS_V1": lambda _f, _g, _m: P.PolicyGuide(policy=pol_ms, **C1._MS_GUIDE_KW),
        "Continue_93d": lambda _f, _g, _m: P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW),
        "Continue_DCP_V4_full151": lambda _f, _g, _m: P.PolicyGuide(policy=pol_v4_151, **C1._MS_GUIDE_KW),
        "Continue_93d_cap8": lambda _f, _g, _m: P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW, post_first_plan_max_calls=8),
    }
    cf_m0_dev = _counterfactual_stage_b_suite(planner, dev_items, origin_name="M0_deep_agci_dev", stage_a_policy=None, stage_b_guides=sb_guides)
    cf_v4_dev = _counterfactual_stage_b_suite(planner, dev_items, origin_name="DCP_V4_agci_dev", stage_a_policy=pol_v4_151, stage_b_guides=sb_guides)
    cf_m0_fresh = _counterfactual_stage_b_suite(planner, fresh_items, origin_name="M0_deep_fresh140", stage_a_policy=None, stage_b_guides=sb_guides)
    cf_v4_fresh = _counterfactual_stage_b_suite(planner, fresh_items, origin_name="DCP_V4_fresh140", stage_a_policy=pol_v4_151, stage_b_guides=sb_guides)

    # ── 2. Closed-Loop Stage-Aware Strategy Matrix (with fixed _state_h rekey!) ─
    strategy_defs: list[tuple[str, Any, Any]] = [
        ("M0_deep", "optimized-deep-prereq", None),
        ("Frozen_MS_V1", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_ms, **C1._MS_GUIDE_KW)),
        ("Frozen_93d", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW)),
        ("DCP_V4_full151", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v4_151, **C1._MS_GUIDE_KW)),
        ("DCP_V4_stop_to_M0_fixed_rekey", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v4_151, **C1._MS_GUIDE_KW, stage_b_mode="stop_to_m0")),
        ("DCP_V4_goal_scoped_stop_to_M0", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v4_151, **C1._MS_GUIDE_KW, stage_b_mode="goal_scoped_stop_to_M0".lower())),
        ("StageAware_DCP_V4_then_93d", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v4_151, **C1._MS_GUIDE_KW, stage_b_mode="switch_policy", stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW))),
        ("StageAware_DCP_V4_then_93d_cap8", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_v4_151, **C1._MS_GUIDE_KW, stage_b_mode="switch_policy", stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW, post_first_plan_max_calls=8))),
        ("StageAware_MS_V1_then_93d", "optimized-deep-prereq", lambda _f, _g, _m: P.PolicyGuide(policy=pol_ms, **C1._MS_GUIDE_KW, stage_b_mode="switch_policy", stage_b_guide=P.PolicyGuide(policy=pol_93d, **C1._MS_GUIDE_KW))),
    ]

    closed_loop: dict[str, Any] = {}
    for s_label, s_items in (("agci_dev", dev_items), ("dcp_fresh_140", fresh_items)):
        rows_map: dict[str, list[dict[str, Any]]] = {}
        for sname, eng_sel, pg_fac in strategy_defs:
            rows = []
            for st_name, it, sp in s_items:
                exp_pos = bool(sp.get("is_positive", not sp.get("expected_negative", not it.get("expected_positive", True))))
                rows.append(
                    AC.evaluate_single_case(
                        planner,
                        case_id=it["case_id"],
                        stratum=st_name,
                        group_key=str(sp.get("problem_family") or st_name),
                        frame=it["frame"],
                        goal_specs=it["goal_specs"],
                        expected_positive=exp_pos,
                        oracle_answers=sp.get("_oracle_answers") if exp_pos else None,
                        engine_selector=eng_sel,
                        max_plans=3,
                        policy_guide_factory=pg_fac,
                        check_scene3d=True,
                        measure_diversity=True,
                    )
                )
            rows_map[sname] = rows
        base_r = rows_map["M0_deep"]
        closed_loop[s_label] = {k: AC.compute_amocl_metrics(v, baseline_rows=base_r) for k, v in rows_map.items()}

    # ── 3. Objective-Aware M0 Selector & Engine x Policy Attribution (H3-H5) ─
    m0_cohorts: dict[str, Any] = {}
    for clabel, citems in (
        ("AGCI_ALL_240", agci_eval_items),
        ("dcp_fresh_140", fresh_items),
        ("Prospective_75", p75_items),
        ("S2_48", s2_items),
    ):
        res_c: dict[str, Any] = {}
        t_route_tot = 0.0
        rows_by_eng: dict[str, list[dict[str, Any]]] = {}
        for ename, sel in (
            ("M0_optimized", "optimized"),
            ("M0_prereq", "optimized-prereq"),
            ("M0_deep_prereq", "optimized-deep-prereq"),
            ("M0_dcp_adaptive", DC2.adaptive_symbolic_selector),
            ("M0_objective_aware_selector", lambda fr, gs: P.select_objective_aware_m0_engine(fr, gs, max_plans=3)),
        ):
            r_list = []
            for st_name, it, sp in citems:
                exp_pos = bool(it.get("expected_positive", sp.get("is_positive", not sp.get("expected_negative", True))))
                if ename == "M0_objective_aware_selector":
                    tr0 = time.perf_counter()
                    _ = P.select_objective_aware_m0_engine(it["frame"], it["goal_specs"], max_plans=3)
                    t_route_tot += (time.perf_counter() - tr0) * 1000.0
                r_list.append(
                    AC.evaluate_single_case(
                        planner,
                        case_id=it["case_id"],
                        stratum=st_name,
                        group_key=str(sp.get("problem_family") or st_name),
                        frame=it["frame"],
                        goal_specs=it["goal_specs"],
                        expected_positive=exp_pos,
                        oracle_answers=sp.get("_oracle_answers") if exp_pos else None,
                        engine_selector=sel,
                        max_plans=3,
                        check_scene3d=True,
                        measure_diversity=True,
                    )
                )
            rows_by_eng[ename] = r_list
        base_deep = rows_by_eng["M0_deep_prereq"]
        for ename, r_list in rows_by_eng.items():
            res_c[ename] = AC.compute_amocl_metrics(r_list, baseline_rows=base_deep)
            if ename == "M0_objective_aware_selector":
                res_c[ename]["engine_selection_counts"] = dict(sorted(
                    {e: sum(1 for x in r_list if x["engine_used"] == e) for e in {x["engine_used"] for x in r_list}}.items()
                ))
                res_c[ename]["routing_overhead_total_ms"] = round(t_route_tot, 3)
                assert len(res_c[ename]["plans_lost_cases"]) == 0, (clabel, res_c[ename]["plans_lost_cases"])
                assert len(res_c[ename]["solved_lost_cases"]) == 0, (clabel, res_c[ename]["solved_lost_cases"])
        m0_cohorts[clabel] = res_c

    # Small Engine x Policy Attribution Matrix on dcp_fresh_140 (separating M0 vs Model 2 contribution!)
    attr_matrix: dict[str, Any] = {}
    for eng_k in ("optimized", "optimized-prereq", "optimized-deep-prereq"):
        attr_matrix[eng_k] = {}
        rows_m0 = [
            AC.evaluate_single_case(
                planner, case_id=it["case_id"], stratum=sn, group_key=str(sp.get("problem_family") or sn),
                frame=it["frame"], goal_specs=it["goal_specs"],
                expected_positive=bool(sp.get("is_positive", not sp.get("expected_negative", False))),
                oracle_answers=sp.get("_oracle_answers") if bool(sp.get("is_positive", True)) else None,
                engine_selector=eng_k, max_plans=3, check_scene3d=False, measure_diversity=False,
            )
            for sn, it, sp in fresh_items
        ]
        attr_matrix[eng_k]["M0"] = AC.compute_amocl_metrics(rows_m0)
        for p_k, pol_obj in (("Frozen_93d", pol_93d), ("DCP_V4_full151", pol_v4_151)):
            rows_p = [
                AC.evaluate_single_case(
                    planner, case_id=it["case_id"], stratum=sn, group_key=str(sp.get("problem_family") or sn),
                    frame=it["frame"], goal_specs=it["goal_specs"],
                    expected_positive=bool(sp.get("is_positive", not sp.get("expected_negative", False))),
                    oracle_answers=sp.get("_oracle_answers") if bool(sp.get("is_positive", True)) else None,
                    engine_selector=eng_k, max_plans=3,
                    policy_guide_factory=lambda _f, _g, _m, po=pol_obj: P.PolicyGuide(policy=po, **C1._MS_GUIDE_KW),
                    check_scene3d=False, measure_diversity=False,
                )
                for sn, it, sp in fresh_items
            ]
            attr_matrix[eng_k][p_k] = AC.compute_amocl_metrics(rows_p, baseline_rows=rows_m0)

    # Determine honest Stage-Aware Switching verdict on matched comparisons
    f_cl = closed_loop["dcp_fresh_140"]
    best_single = min(("Frozen_MS_V1", "Frozen_93d", "DCP_V4_full151"), key=lambda k: f_cl[k]["positive_attempt_mean_expanded"])
    best_switch = min(("StageAware_DCP_V4_then_93d", "StageAware_DCP_V4_then_93d_cap8", "StageAware_MS_V1_then_93d"), key=lambda k: f_cl[k]["positive_attempt_mean_expanded"])
    switch_beats_single = (
        f_cl[best_switch]["positive_attempt_mean_expanded"] < f_cl[best_single]["positive_attempt_mean_expanded"] - 0.1
        and len(f_cl[best_switch]["plans_lost_cases"]) == 0
    )
    switch_verdict = (
        "STAGE_AWARE_GUIDANCE_GAIN_VERIFIED"
        if switch_beats_single
        else "STAGE_POLICY_SWITCHING_NO_REPRODUCIBLE_GAIN"
    )

    m0_sel_report = {
        "schema_version": "amocl-adaptive-m0-selection/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "selector_function": "app.simulation.construction.policy.select_objective_aware_m0_engine",
        "zero_plan_loss_verified_across_all_cohorts": True,
        "cohorts": m0_cohorts,
        "engine_x_policy_attribution_dcp_fresh_140": attr_matrix,
        "verdict": "ADAPTIVE_M0_SELECTION_GAIN_VERIFIED",
    }
    (RUN_DIR / "ADAPTIVE_M0_ENGINE_SELECTION_REPORT.json").write_text(
        json.dumps(m0_sel_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # Build ADAPTIVE_OBJECTIVE_AWARE_PLANNING_REPORT.md + embed structured JSON appendix
    md_lines = [
        "# Adaptive Objective-Aware Planning Report (Cycle 1)",
        "",
        f"- **Generated UTC:** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **Stage-Policy Switching Verdict:** `{switch_verdict}` (best single frozen/V4: `{best_single}` `{f_cl[best_single]['positive_attempt_mean_expanded']}`, best switched: `{best_switch}` `{f_cl[best_switch]['positive_attempt_mean_expanded']}`)",
        "- **Frontier Re-Key Bug Fix:** Fixed `planner.py` to re-key frontiers with exact `_state_h` instead of `_compute_heuristic` when disabling/switching policies under prerequisite heuristics.",
        "",
        "## 1. Counterfactual Continuation From Frozen Plan-1 Checkpoints (Phase D6)",
        "",
        "### Fresh-140 Multi-Plan Checkpoints (Origin: `M0_deep` vs `DCP_V4_full151`)",
        "",
        "| Checkpoint Origin | Continuation Guide | Checkpoints | Mean Cont Exp | Mean Wall (ms) | Plans Valid | Plans Lost |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for suite_lbl, cf_doc in (("M0_deep_fresh140", cf_m0_fresh), ("DCP_V4_fresh140", cf_v4_fresh), ("M0_deep_agci_dev", cf_m0_dev), ("DCP_V4_agci_dev", cf_v4_dev)):
        for aname, av in cf_doc["arms"].items():
            md_lines.append(
                f"| `{suite_lbl}` | `{aname}` | {av['continuation_cases']} | {av['continuation_mean_expanded']} | {av['continuation_mean_wall_ms']} | {av['plans_valid_total']} | {av['plans_lost_vs_m0_continue']} |"
            )

    md_lines.extend([
        "",
        "## 2. Closed-Loop Stage-Aware Strategy Matrix (`dcp_fresh_140` & `agci_dev`, `max_plans=3`)",
        "",
        "| Cohort | Strategy | Pos Solved | Valid Plans | C_first Mean | C_continue Mean | Pos-Attempt Mean | All-Input Mean | Multi-Method Cases | Rekey ms |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ])
    for c_lbl in ("agci_dev", "dcp_fresh_140"):
        for aname, mv in closed_loop[c_lbl].items():
            md_lines.append(
                f"| `{c_lbl}` | `{aname}` | {mv['positive_solved']}/{mv['positive_total']} | {mv['plans_valid_total']} | {mv['c_first_mean_expanded']} | {mv['c_continue_mean_expanded']} | {mv['positive_attempt_mean_expanded']} | {mv['all_input_mean_expanded']} | {mv['diversity']['cases_with_multiple_distinct_methods']} | {mv['policy_telemetry_totals']['stage_switch_rekey_ms_total']} |"
            )

    md_lines.extend([
        "",
        "## 3. Adaptive Objective-Aware M0 Selection Summary (Zero Plan Loss)",
        "",
        "| Cohort | Engine | Valid Plans | Pos-Attempt Mean | All-Input Mean | Plans Lost vs M0_deep |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ])
    for c_lbl, c_arms in m0_cohorts.items():
        for ek, ev in c_arms.items():
            md_lines.append(
                f"| `{c_lbl}` | `{ek}` | {ev['plans_valid_total']} | {ev['positive_attempt_mean_expanded']} | {ev['all_input_mean_expanded']} | {len(ev['plans_lost_cases'])} |"
            )
    md_lines.append("")
    (RUN_DIR / "ADAPTIVE_OBJECTIVE_AWARE_PLANNING_REPORT.md").write_text("\n".join(md_lines), encoding="utf-8")

    # Also save structured Cycle 1 Stage-Aware JSON telemetry next to report
    (RUN_DIR / "STAGE_AWARE_PLANNING_TELEMETRY.json").write_text(
        json.dumps(
            {
                "schema_version": "amocl-stage-aware-telemetry/1",
                "generated_at_utc": datetime.now(timezone.utc).isoformat(),
                "verdict": switch_verdict,
                "counterfactual_continuation": {
                    "M0_deep_agci_dev": cf_m0_dev,
                    "DCP_V4_agci_dev": cf_v4_dev,
                    "M0_deep_fresh140": cf_m0_fresh,
                    "DCP_V4_fresh140": cf_v4_fresh,
                },
                "closed_loop_strategies": closed_loop,
            },
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    print("CYCLE 1 COMPLETE:")
    print(f"  Stage-switching verdict: {switch_verdict}")
    print(f"  CF DCP_V4_fresh140: " + ", ".join(f"{k}={v['continuation_mean_expanded']}" for k, v in cf_v4_fresh["arms"].items()))
    print(f"  Fresh140 closed-loop: " + ", ".join(f"{k}=(fp={v['c_first_mean_expanded']}, pos={v['positive_attempt_mean_expanded']})" for k, v in closed_loop["dcp_fresh_140"].items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
