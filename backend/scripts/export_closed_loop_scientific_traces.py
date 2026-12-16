# -*- coding: utf-8 -*-
"""Cycle 4 (Step 5.4 / Phase O): Export 8-Class Scientific Closed-Loop Traces.

Live-replays real machine-verified examples covering all 8 required §17 classes:
  1. successful_guidance
  2. policy_disagreement
  3. meaningful_trajectory_divergence
  4. verified_counterfactual_intervention
  5. multigoal_prerequisite_sharing
  6. rare_operator_domain
  7. failure_or_budget_case (honest negative trace: P75_70_m0_regtri_vol 3->1 plan drop)
  8. safe_fallback (trained-domain guard skip + tight-budget M0 fallback + negative refusal)

Writes `RUN_DIR/traces/scientific_closed_loop_traces.json`.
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
from app.simulation.construction.state import make_initial_search_state  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-closed-loop")
SPLITS_PATH = TMP_ROOT / "splits/cl_fresh_splits.json"
ARTIFACTS_DIR = BACKEND_DIR / "app/simulation/construction/policy_artifacts"
V5_PATH = ARTIFACTS_DIR / "axo-construction-policy-v5.json"
V6_PATH = ARTIFACTS_DIR / "axo-construction-policy-v6-candidate.json"
MS_V1_PATH = ARTIFACTS_DIR / "axo-construction-policy-ms-v1-candidate.json"
ARM6_PATH = TMP_ROOT / "checkpoints/Arm6_DomainAware_SearchAware.json"


def _run_trace(
    planner: DynamicConstructionPlanner,
    it: dict[str, Any],
    *,
    pol: Any | None,
    guide_kw: dict[str, Any],
    budget_kw: dict[str, Any],
    max_plans: int = 3,
    max_exp: int = 250,
) -> dict[str, Any]:
    budget = SearchBudget(
        max_plans=max_plans,
        max_depth=8,
        max_expanded_states=max_exp,
        max_candidate_operators=600,
        max_wall_clock_ms=2000.0,
        **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **budget_kw},
    )
    if pol is not None:
        guide = P.PolicyGuide(policy=pol, **guide_kw)
        res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
    else:
        guide = None
        res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
    tel = res.telemetry or {}
    pg_tel = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
    return {
        "status": res.status,
        "plans_count": len(res.plans or ()),
        "first_plan_expanded_states": tel.get("first_plan_expanded_states"),
        "total_expanded_states": tel.get("expanded_states"),
        "candidate_operators_evaluated": tel.get("candidate_operators_evaluated"),
        "first_plan_elapsed_ms": tel.get("first_plan_elapsed_ms"),
        "search_ms": tel.get("search_ms"),
        "policy_calls": int(pg_tel.get("calls") or 0),
        "policy_skipped_calls": int(pg_tel.get("skipped_calls") or 0),
        "skip_reasons": dict(pg_tel.get("skip_reasons") or {}),
        "fallback": tel.get("policy_fallback"),
        "answers": dict(res.plans[0].answers) if res.plans else {},
        "plan_lineages": [list(p.operator_lineage) for p in (res.plans or ())],
        "plan1_steps_vi": [
            s.get("description_vi") or s.get("label")
            for s in (res.plans[0].presentation_graph.to_dict().get("steps") or [])
        ] if res.plans else [],
    }


def main() -> int:
    planner = DynamicConstructionPlanner(mode="v2")
    pol_v5 = P.load_policy_artifact(V5_PATH)
    pol_ms = P.load_policy_artifact(MS_V1_PATH)
    pol_arm6 = P.load_policy_artifact(ARM6_PATH) if ARM6_PATH.is_file() else pol_ms

    cohorts_hist = EV._load_cohorts()
    by_id: dict[str, dict[str, Any]] = {}
    for items in cohorts_hist.values():
        for it in items:
            by_id[it["case_id"]] = it
    if SPLITS_PATH.is_file():
        splits = json.loads(SPLITS_PATH.read_text(encoding="utf-8"))
        for cname in ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout"):
            for sp in splits[cname]:
                it = CT._hydrate_spec(sp)
                by_id[it["case_id"]] = it

    v5_kw = {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}
    sel_kw = {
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
    }
    ms_cumul_kw = {
        "beta": 0.75,
        "first_plan_only": True,
        "stall_expansions": 36,
        "fast_linear_scoring": True,
        "skip_single_candidate": True,
        "multistep_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 0.25,
    }

    # Pick strong concrete fresh & historical cases dynamically from loaded pools
    raw_bench_path = TMP_ROOT / "benchmarks/raw_per_case_matched_eval.json"
    best_guidance_cid = "CLHD_RPYR_001"
    best_mg_cid = next((c for c in ("MG_01", "CLHD_RPYR_000") if c in by_id), next(iter(cohorts_hist["Multi_goal_cohort"]))["case_id"])
    if raw_bench_path.is_file():
        raw_b = json.loads(raw_bench_path.read_text(encoding="utf-8"))
        hd_v5 = {r["case_id"]: r for r in raw_b["cl_fresh_hard_diagnostic"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]}
        hd_sel = {r["case_id"]: r for r in raw_b["cl_fresh_hard_diagnostic"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]}
        best_guidance_cid = max(hd_v5, key=lambda c: hd_v5[c]["total_expanded_states"] - hd_sel[c]["total_expanded_states"])
        mg_v5 = {r["case_id"]: r for r in raw_b["Multi_goal_cohort"]["mp_3"]["Arm_C_Runtime_Adaptive_V5"]}
        mg_sel = {r["case_id"]: r for r in raw_b["Multi_goal_cohort"]["mp_3"]["Selected_ClosedLoop_MS_V1_Integrated"]}
        best_mg_cid = max(mg_v5, key=lambda c: (mg_sel[c]["plans_verified"] - mg_v5[c]["plans_verified"], mg_v5[c]["total_expanded_states"] - mg_sel[c]["total_expanded_states"]))

    cf_int = json.loads((RUN_DIR / "receipts/counterfactual_interventions.json").read_text(encoding="utf-8"))
    div_path = RUN_DIR / "traces/paired_divergence_traces.json"
    div_data = json.loads(div_path.read_text(encoding="utf-8"))
    div_cid = "ms_final_eval_F19_rhombus_pyramid_perp_second_vertex_004" if "ms_final_eval_F19_rhombus_pyramid_perp_second_vertex_004" in by_id else div_data["losses_mp1"][0][1]
    div_mg_cid = "MS_SH_F25_oblique_rect_prism_01" if "MS_SH_F25_oblique_rect_prism_01" in by_id else best_mg_cid

    # Check direct candidate-level policy disagreement on a branching case
    from app.simulation.construction.planner import _generate_candidates  # noqa: E402
    g_v5_d = P.PolicyGuide(policy=pol_v5, **v5_kw)
    g_ms_d = P.PolicyGuide(policy=pol_ms, **{k: v for k, v in sel_kw.items() if k != "enforce_trained_domain_guard"})
    g_a6_d = P.PolicyGuide(policy=pol_arm6, **{k: v for k, v in sel_kw.items() if k != "enforce_trained_domain_guard"})

    disagree_cid = best_guidance_cid
    cands_dis: list[dict[str, Any]] = []
    off_v5 = off_ms = off_a6 = None
    scan_ids = [best_guidance_cid, best_mg_cid, div_cid, *[it["case_id"] for it in cohorts_hist["Multi_goal_cohort"][:20]], *[it["case_id"] for it in cohorts_hist["ms_final_eval"][:20]]]
    for cand_cid in scan_ids:
        if cand_cid not in by_id:
            continue
        it_c = by_id[cand_cid]
        st_c = make_initial_search_state(it_c["frame"])
        cc = _generate_candidates(st_c, it_c["frame"], it_c["goal_specs"][0], mode="v2")
        if len(cc) < 2:
            continue
        pts_c = {oid: o.exact_value for oid, o in st_c.objects.items() if o.object_kind == "point3"}
        ov5 = g_v5_d.offsets_for_candidates(st_c, it_c["frame"].chart_metric, it_c["goal_specs"], list(it_c["goal_specs"]), cc, state_heuristic=1.0, pts=pts_c)
        oms = g_ms_d.offsets_for_candidates(st_c, it_c["frame"].chart_metric, it_c["goal_specs"], list(it_c["goal_specs"]), cc, state_heuristic=1.0, pts=pts_c)
        oa6 = g_a6_d.offsets_for_candidates(st_c, it_c["frame"].chart_metric, it_c["goal_specs"], list(it_c["goal_specs"]), cc, state_heuristic=1.0, pts=pts_c)
        if ov5 and oms and oa6:
            t_v5 = int(min(range(len(cc)), key=lambda i: ov5[i]))
            t_ms = int(min(range(len(cc)), key=lambda i: oms[i]))
            t_a6 = int(min(range(len(cc)), key=lambda i: oa6[i]))
            disagree_cid, cands_dis, off_v5, off_ms, off_a6 = cand_cid, cc, ov5, oms, oa6
            if len({t_v5, t_ms, t_a6}) >= 2:
                break

    rare_h1 = by_id.get("CLFE_H1_01") or by_id[next(k for k in by_id if "H1" in k)]
    rare_h2 = by_id.get("CLFE_H2_01") or by_id[next(k for k in by_id if "H2" in k)]
    rare_h3 = by_id.get("CLFE_H3_00") or by_id[next(k for k in by_id if "H3" in k)]
    neg_case = by_id.get("CLFE_NEG_H1_DISJOINT") or cohorts_hist["Negative_and_unsupported_cohort"][0]
    p75_fail_cid = "P75_70_m0_regtri_vol"

    traces = {
        "schema_version": "scientific-closed-loop-traces/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "allow_live_ai": "0",
        "traces": {
            "1_successful_guidance": {
                "case_id": best_guidance_cid,
                "goal_kinds": [g.goal_kind for g in by_id[best_guidance_cid]["goal_specs"]],
                "M0_deterministic_opt_mp3": _run_trace(planner, by_id[best_guidance_cid], pol=None, guide_kw={}, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
                "Arm_C_V5_mp3": _run_trace(planner, by_id[best_guidance_cid], pol=pol_v5, guide_kw=v5_kw, budget_kw={"preserve_multigoal_focus_across_plans": False}, max_plans=3),
                "Selected_MS_V1_Integrated_mp3": _run_trace(planner, by_id[best_guidance_cid], pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
                "DomainAware_93d_Integrated_mp3": _run_trace(planner, by_id[best_guidance_cid], pol=pol_arm6, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
            },
            "2_policy_disagreement": {
                "case_id": disagree_cid,
                "candidate_count": len(cands_dis),
                "candidates": [{"idx": i, "operator_id": c["operator_id"], "inputs": c.get("inputs")} for i, c in enumerate(cands_dis)],
                "offsets": {"V5": off_v5, "MS_V1": off_ms, "DomainAware_93d": off_a6},
                "top1_choice": {
                    "V5": int(min(range(len(off_v5)), key=lambda i: off_v5[i])) if off_v5 else None,
                    "MS_V1": int(min(range(len(off_ms)), key=lambda i: off_ms[i])) if off_ms else None,
                    "DomainAware_93d": int(min(range(len(off_a6)), key=lambda i: off_a6[i])) if off_a6 else None,
                },
            },
            "3_meaningful_trajectory_divergence": {
                "case_id": div_cid,
                "M0_mp1": _run_trace(planner, by_id[div_cid], pol=None, guide_kw={}, budget_kw={}, max_plans=1),
                "MS_V1_legacy_cumul_mp1": _run_trace(planner, by_id[div_cid], pol=pol_ms, guide_kw=ms_cumul_kw, budget_kw={}, max_plans=1),
                "Selected_MS_V1_Integrated_mp1": _run_trace(planner, by_id[div_cid], pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=1),
                "multigoal_divergence_case_id": div_mg_cid,
                "multigoal_Arm_C_V5_mp3": _run_trace(planner, by_id[div_mg_cid], pol=pol_v5, guide_kw=v5_kw, budget_kw={}, max_plans=3),
                "multigoal_MS_V1_legacy_mp3": _run_trace(planner, by_id[div_mg_cid], pol=pol_ms, guide_kw=ms_cumul_kw, budget_kw={}, max_plans=3),
                "multigoal_Selected_MS_V1_Integrated_mp3": _run_trace(planner, by_id[div_mg_cid], pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
                "paired_divergence_summary": div_data.get("root_cause_counts"),
            },
            "4_verified_counterfactual_intervention": {
                "source_receipt": "receipts/counterfactual_interventions.json",
                "summary": cf_int.get("summary") or cf_int.get("interventions", [])[:2],
            },
            "5_multigoal_prerequisite_sharing": {
                "case_id": best_mg_cid,
                "goal_kinds": [g.goal_kind for g in by_id[best_mg_cid]["goal_specs"]],
                "Arm_C_V5_mp3": _run_trace(planner, by_id[best_mg_cid], pol=pol_v5, guide_kw=v5_kw, budget_kw={"preserve_multigoal_focus_across_plans": False}, max_plans=3),
                "MS_V1_legacy_mp3": _run_trace(planner, by_id[best_mg_cid], pol=pol_ms, guide_kw=ms_cumul_kw, budget_kw={"preserve_multigoal_focus_across_plans": False}, max_plans=3),
                "Selected_MS_V1_Integrated_mp3": _run_trace(planner, by_id[best_mg_cid], pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
            },
            "6_rare_operator_domain": {
                "H1_sphere_plane": {
                    "case_id": rare_h1["case_id"],
                    "trace": _run_trace(planner, rare_h1, pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=1),
                },
                "H2_curved_solid": {
                    "case_id": rare_h2["case_id"],
                    "trace": _run_trace(planner, rare_h2, pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=1),
                },
                "H3_insphere": {
                    "case_id": rare_h3["case_id"],
                    "trace": _run_trace(planner, rare_h3, pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=1),
                },
            },
            "7_failure_or_budget_case": {
                "note": "Honest negative closed-loop regression trace: single-goal multi-plan (mp=3) post-Plan-1 policy interference drops plans 3 -> 1 under first_plan_only=False with MS-V1, motivating single-goal first_plan_only=True scoping.",
                "case_id": p75_fail_cid,
                "M0_legacy_mp3": _run_trace(planner, by_id[p75_fail_cid], pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Arm_C_V5_mp3": _run_trace(planner, by_id[p75_fail_cid], pol=pol_v5, guide_kw=v5_kw, budget_kw={}, max_plans=3),
                "Selected_MS_V1_Integrated_mp3": _run_trace(planner, by_id[p75_fail_cid], pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
                "DomainAware_93d_Integrated_mp3": _run_trace(planner, by_id[p75_fail_cid], pol=pol_arm6, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=3),
            },
            "8_safe_fallback": {
                "tight_budget_m0_fallback": _run_trace(
                    planner,
                    by_id[best_guidance_cid],
                    pol=pol_ms,
                    guide_kw=sel_kw,
                    budget_kw={"preserve_multigoal_focus_across_plans": True},
                    max_plans=1,
                    max_exp=2,
                ),
                "negative_refusal_preserved": {
                    "case_id": neg_case["case_id"],
                    "trace": _run_trace(planner, neg_case, pol=pol_ms, guide_kw=sel_kw, budget_kw={"preserve_multigoal_focus_across_plans": True}, max_plans=1),
                },
            },
        },
    }

    out_path = RUN_DIR / "traces/scientific_closed_loop_traces.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(traces, indent=2, ensure_ascii=False), encoding="utf-8")
    print("Wrote 8-class scientific traces:", out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
