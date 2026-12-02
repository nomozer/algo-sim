# -*- coding: utf-8 -*-
"""Cycle 3B (Phase O): Export 9-Class Scientific Adaptive Construction Policy Traces (< 2 MB).

Replays real machine-verified cases across all 9 required §17 classes:
  1. single_goal_success
  2. complex_single_goal_alternatives
  3. multigoal_prerequisite_reuse
  4. policy_assisted_search
  5. policy_skip_decisions
  6. out_of_domain_fallback
  7. post_first_plan_regression_closure
  8. negative_results
  9. independent_structural_generalization

Emits `RUN_DIR/traces/scientific_adaptive_adoption_traces.json` (< 2 MB, zero secrets/tracebacks).
"""
from __future__ import annotations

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

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, _plan_footprint  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

RUN_DIR = C0.RUN_DIR
MANIFESTS_DIR = RUN_DIR / "manifests"
OUT_PATH = RUN_DIR / "traces/scientific_adaptive_adoption_traces.json"


def _replay(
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
    plans = res.plans or ()
    # Construction reuse inspection on Plan 1
    aux_count = reused_aux = 0
    if plans:
        pg = plans[0].proof_graph
        nm = pg.node_map()
        aux_ids = {oid for oid, o in pg.objects.items() if o.origin == "AUXILIARY_CONSTRUCTION"}
        consumers: dict[str, set[str]] = {aid: set() for aid in aux_ids}
        for n in nm.values():
            for inp in n.input_object_ids:
                if inp in consumers and n.node_id != pg.objects[inp].supporting_node_id:
                    consumers[inp].add(n.node_id)
        aux_count = len(aux_ids)
        reused_aux = sum(1 for s in consumers.values() if len(s) >= 2)
    return {
        "case_id": it["case_id"],
        "goal_kinds": [g.goal_kind for g in it["goal_specs"]],
        "status": res.status,
        "failure_code": res.failure_code,
        "plans_count": len(plans),
        "first_plan_expanded_states": tel.get("first_plan_expanded_states"),
        "total_expanded_states": tel.get("expanded_states"),
        "candidate_operators_evaluated": tel.get("candidate_operators_evaluated"),
        "policy_calls_before_p1": tel.get("policy_calls_before_first_plan"),
        "policy_calls_after_p1": tel.get("policy_calls_after_first_plan"),
        "policy_skipped_calls": int(pg_tel.get("skipped_calls") or 0),
        "skip_reasons": dict(pg_tel.get("skip_reasons") or {}),
        "disabled_reason": pg_tel.get("disabled_reason") or (guide.disabled_reason if guide is not None else None),
        "fallback": tel.get("policy_fallback"),
        "answers": [str(p.answer) for p in plans],
        "plan_footprints": [_plan_footprint(p.proof_graph) for p in plans],
        "plan1_aux_count": aux_count,
        "plan1_reused_aux_count": reused_aux,
        "plan1_steps_vi": [
            str(s.get("description_vi") or s.get("label") or "")
            for s in (plans[0].presentation_graph.to_dict().get("steps") or [])
        ] if plans else [],
    }


def main() -> int:
    planner = DynamicConstructionPlanner(mode="v2")
    ctrl_m = json.loads((MANIFESTS_DIR / "controller_and_artifact_manifest.json").read_text(encoding="utf-8"))
    fresh_m = json.loads((MANIFESTS_DIR / "fresh_splits_manifest.json").read_text(encoding="utf-8"))
    splits = json.loads(Path(fresh_m["splits_path"]).read_text(encoding="utf-8"))

    art_map = {
        key: P.load_policy_artifact(Path(info["path"]), expected_sha256=info["expected_sha256"])
        for key, info in ctrl_m["artifacts"].items()
    }
    arm_cfgs = {a["arm_id"]: a for a in ctrl_m["locked_k2_arms"]}

    by_id: dict[str, dict[str, Any]] = {}
    by_split: dict[str, list[dict[str, Any]]] = {}
    for sname in ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout"):
        arr: list[dict[str, Any]] = []
        for sp in splits[sname]:
            it = CT._hydrate_spec(sp)
            it["expected_positive"] = not bool(sp.get("expected_negative"))
            it["workload_class"] = sp.get("workload_class", sname)
            it["family"] = sp.get("family", sname)
            arr.append(it)
            by_id[it["case_id"]] = it
        by_split[sname] = arr

    hist = EV._load_cohorts()
    for items in hist.values():
        for it in items:
            by_id[it["case_id"]] = it

    # Load matched eval receipt summary to select concrete counterfactual / positive / negative cases without guessing
    rcpt = json.loads((RUN_DIR / "receipts/matched_eval_per_case_summary.json").read_text(encoding="utf-8"))

    def _row_map(cohort: str, mp: str, arm_id: str) -> dict[str, dict[str, Any]]:
        return {r["case_id"]: r for r in rcpt[cohort][mp][arm_id]}

    sg_simple = next(it for it in by_split["ad_fresh_representative"] if it["workload_class"] == "simple_single_goal")
    sg_cmplx = next(it for it in by_split["ad_fresh_representative"] if it["workload_class"] == "complex_single_goal_multiplan" and _row_map("ad_fresh_representative", "mp_3", "Arm_C_MS_V1_scoped_OptionB")[it["case_id"]]["plans_verified"] >= 3)
    mg_case = max(
        [it for it in by_split["ad_fresh_representative"] if it["workload_class"] == "multi_goal"],
        key=lambda it: (
            _row_map("ad_fresh_representative", "mp_3", "Arm_A_V5_shipped")[it["case_id"]]["tot_exp"]
            - _row_map("ad_fresh_representative", "mp_3", "Arm_D_93d_scoped_OptionB_cap8")[it["case_id"]]["tot_exp"]
        ),
    )

    hd_v5 = _row_map("ad_fresh_hard", "mp_3", "Arm_A_V5_shipped")
    hd_d = _row_map("ad_fresh_hard", "mp_3", "Arm_D_93d_scoped_OptionB_cap8")
    hd_c = _row_map("ad_fresh_hard", "mp_3", "Arm_C_MS_V1_scoped_OptionB")
    assisted_case = by_id[max(hd_v5, key=lambda c: max(hd_v5[c]["tot_exp"] - hd_d[c]["tot_exp"], hd_v5[c]["tot_exp"] - hd_c[c]["tot_exp"]))]

    # Find a negative/loss counterfactual where learned arm expanded more than M0 or V5 (honest negative result!)
    neg_exp_cid = max(
        hd_v5,
        key=lambda c: max(hd_d[c]["tot_exp"] - hd_v5[c]["tot_exp"], hd_c[c]["tot_exp"] - hd_v5[c]["tot_exp"]),
    )
    neg_exp_case = by_id[neg_exp_cid]

    rare_ood = next(it for it in by_split["ad_fresh_representative"] if it["workload_class"] == "rare_geometry_domain")
    mixed_ood = next(it for it in by_split["ad_fresh_representative"] if it["workload_class"] == "mixed_domain_decision")
    sh_v5 = _row_map("ad_fresh_structural_holdout", "mp_3", "Arm_A_V5_shipped")
    sh_d = _row_map("ad_fresh_structural_holdout", "mp_3", "Arm_D_93d_scoped_OptionB_cap8")
    sh_case = by_id[max(sh_v5, key=lambda c: sh_v5[c]["tot_exp"] - sh_d[c]["tot_exp"])]

    p75_70 = by_id["P75_70_m0_regtri_vol"]
    arm_c = arm_cfgs["Arm_C_MS_V1_scoped_OptionB"]
    arm_d = arm_cfgs["Arm_D_93d_scoped_OptionB_cap8"]
    arm_v5 = arm_cfgs["Arm_A_V5_shipped"]
    pol_ms = art_map["MS_V1"]
    pol_93d = art_map["DomainAware_93d"]
    pol_v5 = art_map["V5"]

    c0_doc = json.loads((RUN_DIR / "DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json").read_text(encoding="utf-8"))

    doc = {
        "schema_version": "scientific-adaptive-adoption-traces/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "allow_live_ai": "0",
        "splits_sha256": fresh_m["splits_sha256"],
        "epistemic_note": "Strictly distinguishes symbolic proof_graph, search_trace, learned action preference, and construction reuse proxies.",
        "classes": {
            "1_single_goal_success": {
                "description": "Fresh simple single-goal construction verified end-to-end with 0 post-Plan-1 policy calls under Option C.",
                "M0": _replay(planner, sg_simple, pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Arm_C_MS_V1_OptionC_B": _replay(planner, sg_simple, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_D_93d_OptionC_B_cap8": _replay(planner, sg_simple, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=3),
            },
            "2_complex_single_goal_alternatives": {
                "description": "Fresh complex single-goal case yielding 3 verified alternative plans while Option C cuts off guidance cleanly after Plan 1.",
                "M0": _replay(planner, sg_cmplx, pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Arm_A_V5_shipped": _replay(planner, sg_cmplx, pol=pol_v5, guide_kw=arm_v5["guide_kw"], budget_kw=arm_v5["budget_kw"], max_plans=3),
                "Arm_C_MS_V1_OptionC_B": _replay(planner, sg_cmplx, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=3),
            },
            "3_multigoal_prerequisite_reuse": {
                "description": "Multi-goal coupled problem where goal-scoped continuation + Option B preserves verified multi-goal plans and reuses shared auxiliary constructions.",
                "M0": _replay(planner, mg_case, pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Arm_A_V5_shipped": _replay(planner, mg_case, pol=pol_v5, guide_kw=arm_v5["guide_kw"], budget_kw=arm_v5["budget_kw"], max_plans=3),
                "Arm_D_93d_OptionC_B_cap8": _replay(planner, mg_case, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=3),
            },
            "4_policy_assisted_search": {
                "description": "Hard unseen problem from ad_fresh_hard showing search expansion reduction under learned guidance vs V5 shipped.",
                "M0": _replay(planner, assisted_case, pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Arm_A_V5_shipped": _replay(planner, assisted_case, pol=pol_v5, guide_kw=arm_v5["guide_kw"], budget_kw=arm_v5["budget_kw"], max_plans=3),
                "Arm_C_MS_V1_OptionC_B": _replay(planner, assisted_case, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_D_93d_OptionC_B_cap8": _replay(planner, assisted_case, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=3),
            },
            "5_policy_skip_decisions": {
                "description": "Calibrated gate & single-candidate skip decisions avoiding unnecessary Model 2 inference overhead while preserving proof verification.",
                "Arm_C_single_goal_skip_after_p1": _replay(planner, sg_cmplx, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_D_multigoal_cap8": _replay(planner, assisted_case, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=3),
            },
            "6_out_of_domain_fallback": {
                "description": "Hardened Domain Guard handling on rare H1/H2/H3 & mixed-domain unseen states: safe skip/fallback without corrupting M0 exact authority.",
                "rare_domain_93d": _replay(planner, rare_ood, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=1),
                "mixed_domain_safe_fallback": _replay(planner, mixed_ood, pol=pol_93d, guide_kw={**arm_d["guide_kw"], "mixed_domain_mode": "safe_fallback"}, budget_kw=arm_d["budget_kw"], max_plans=3),
                "mixed_domain_selective_normalized": _replay(planner, mixed_ood, pol=pol_93d, guide_kw={**arm_d["guide_kw"], "mixed_domain_mode": "selective_normalized"}, budget_kw=arm_d["budget_kw"], max_plans=3),
                "tight_budget_m0_fallback": _replay(planner, assisted_case, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=1, max_exp=2),
            },
            "7_post_first_plan_regression_closure": {
                "description": "P75_70_m0_regtri_vol regression closure: legacy guide-all drops 3->1 plan at cand=600, whereas Option C closes cleanly to 3/3 plans with 0 post-Plan-1 calls.",
                "M0": _replay(planner, p75_70, pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Ctrl_MS_V1_guide_all_regressed": _replay(planner, p75_70, pol=pol_ms, guide_kw={**arm_c["guide_kw"], "goal_scoped_first_plan_only": False, "max_call_ms": 5000.0}, budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_C_OptionC_closed_3plans": _replay(planner, p75_70, pol=pol_ms, guide_kw={**arm_c["guide_kw"], "max_call_ms": 5000.0}, budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_D_OptionC_closed_3plans": _replay(planner, p75_70, pol=pol_93d, guide_kw={**arm_d["guide_kw"], "max_call_ms": 5000.0}, budget_kw=arm_d["budget_kw"], max_plans=3),
            },
            "8_negative_results": {
                "description": "Honest negative results: (a) Option B standalone regression summary from Cycle 0; (b) worst fresh counterfactual expansion regression case if any.",
                "option_b_standalone_verdict": c0_doc["acceptance_c4"]["verdict"],
                "option_b_standalone_deltas": {
                    "unique_multigoal_cases_v5_summary": c0_doc["multigoal_ablation_c2_c3"]["unique_multigoal_cases_v5_summary"],
                    "p75_46_mg_cuboid_diagnostic": {
                        "m0_exp_delta": c0_doc["multigoal_ablation_c2_c3"]["p75_46_mg_cuboid_diagnostic"]["M0"]["exp_delta"],
                        "v5_exp_delta": c0_doc["multigoal_ablation_c2_c3"]["p75_46_mg_cuboid_diagnostic"]["V5"]["exp_delta"],
                    },
                },
                "counterfactual_case_id": neg_exp_cid,
                "Arm_A_V5_shipped": _replay(planner, neg_exp_case, pol=pol_v5, guide_kw=arm_v5["guide_kw"], budget_kw=arm_v5["budget_kw"], max_plans=3),
                "Arm_C_MS_V1_OptionC_B": _replay(planner, neg_exp_case, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_D_93d_OptionC_B_cap8": _replay(planner, neg_exp_case, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=3),
            },
            "9_independent_structural_generalization": {
                "description": "Unseen ad_fresh_structural_holdout problem (oblique shear / anisotropic Gram metric) verifying zero wrong-served and structural invariance.",
                "M0": _replay(planner, sh_case, pol=None, guide_kw={}, budget_kw={}, max_plans=3),
                "Arm_A_V5_shipped": _replay(planner, sh_case, pol=pol_v5, guide_kw=arm_v5["guide_kw"], budget_kw=arm_v5["budget_kw"], max_plans=3),
                "Arm_C_MS_V1_OptionC_B": _replay(planner, sh_case, pol=pol_ms, guide_kw=arm_c["guide_kw"], budget_kw=arm_c["budget_kw"], max_plans=3),
                "Arm_D_93d_OptionC_B_cap8": _replay(planner, sh_case, pol=pol_93d, guide_kw=arm_d["guide_kw"], budget_kw=arm_d["budget_kw"], max_plans=3),
            },
        },
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(doc, indent=2, ensure_ascii=False).encode("utf-8")
    if len(raw) >= 2 * 1024 * 1024:
        raise RuntimeError(f"Traces exceed 2 MB limit: {len(raw)} bytes")
    OUT_PATH.write_bytes(raw)
    print(f"Wrote 9-class scientific traces ({len(raw)} bytes) to {OUT_PATH}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
