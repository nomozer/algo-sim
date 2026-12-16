# -*- coding: utf-8 -*-
"""Workstreams C & E Verification: Symbolic M0 Improvement, Presentation Lifecycle Fix, and 3-Tier Quality Audit."""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402


def _run_pool_engine(items: list[dict[str, Any]], engine_name: str, *, audit_pres: bool = False) -> dict[str, Any]:
    pl = CC.DynamicConstructionPlanner(mode="v2")
    bd = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES[engine_name])
    solved = multi = dis_dup = 0
    pres_crit = pres_maj = leak_cases = 0
    exps: list[int] = []
    fp_exps: list[int] = []
    cands_list: list[int] = []
    wall_ms: list[float] = []
    pres_issue_details: list[dict[str, Any]] = []
    stop_counts: dict[str, int] = {}

    for c in items:
        fr = c["frame"]
        gs = c["goal_specs"]
        res = pl.plan(frame=fr, goal_specs=gs, budget=bd)
        sr = str(res.telemetry.get("stop_reason") or "NONE")
        stop_counts[sr] = stop_counts.get(sr, 0) + 1
        ok = res.status in ("GOAL_VERIFIED", "BEST_FOUND_UNDER_DEFINED_BUDGET") and bool(res.plans)
        if ok:
            solved += 1
            exps.append(int(res.telemetry.get("expanded_states") or 0))
            fp_exps.append(int(res.telemetry.get("first_plan_expanded_states") or 0))
            cands_list.append(int(res.telemetry.get("candidate_operators_evaluated") or 0))
            wall_ms.append(float(res.telemetry.get("search_ms") or 0.0))
            if len(res.plans) >= 2:
                multi += 1
            if audit_pres:
                sc0 = CC.PA.compile_proof_graph_to_scene3d(fr, res.best_plan.proof_graph, res.best_plan.presentation_graph)
                pv = CC.EP.validate_student_presentation_output(sc0, fr, res.best_plan.proof_graph)
                cc = cm = 0
                for iss in pv.get("issues") or ():
                    sev = str(CC.EP.classify_presentation_issue_severity(str(iss.get("code") or ""))).upper()
                    if sev == "CRITICAL":
                        cc += 1
                    elif sev == "MAJOR":
                        cm += 1
                pres_crit += cc
                pres_maj += cm
                if cc or cm:
                    pres_issue_details.append({"case_id": c["case_id"], "critical": cc, "major": cm, "issues": pv.get("issues", [])[:4]})
                ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in res.best_plan.proof_graph.nodes if gn.node_type == "GOAL" and gn.geometry_context.get("answer") is not None)
                leak = CC.PA.validate_student_facing_no_answer_leakage(res.best_plan.proof_graph, res.best_plan.presentation_graph, sc0, target_answers=ans_toks, given_texts=(fr.problem_text,))
                if int(leak.get("issue_count", 0)) > 0:
                    leak_cases += 1
                if len(res.plans) >= 2:
                    bun = CC.PA.compile_multiplan_scene3d_bundle(fr, res.plans)
                    mv = bun.get("multiplan_validation") or {}
                    if not mv.get("valid"):
                        dis_dup += 1

    s_exps = sorted(exps)
    p95 = s_exps[int(0.95 * (len(s_exps) - 1))] if s_exps else 0
    return {
        "engine": engine_name,
        "cases": len(items),
        "solved": solved,
        "multiplan_ge2": multi,
        "mean_first_plan_exp": round(statistics.mean(fp_exps), 3) if fp_exps else 0.0,
        "mean_total_exp": round(statistics.mean(exps), 3) if exps else 0.0,
        "median_total_exp": float(statistics.median(exps)) if exps else 0.0,
        "p95_total_exp": p95,
        "mean_cand_ops": round(statistics.mean(cands_list), 2) if cands_list else 0.0,
        "total_search_ms": round(sum(wall_ms), 2),
        "stop_reasons": stop_counts,
        **({
            "presentation_critical": pres_crit,
            "presentation_major": pres_maj,
            "multiplan_validation_failures": dis_dup,
            "leak_cases": leak_cases,
            "presentation_issue_details": pres_issue_details,
        } if audit_pres else {}),
    }


def main() -> None:
    dirs = CC.ensure_dirs()
    dev_pos = [c for c in CC.SRFRA.load_regression_pools()["development_185"] if c.get("expected_positive", True)]
    for c in dev_pos:
        c.setdefault("cohort", "development_185")

    engines = ("optimized", "optimized-s2-cpseq", "optimized-s2-cinsl-symbolic")
    dev_comp = {eng: _run_pool_engine(dev_pos, eng, audit_pres=(eng == "optimized-s2-cinsl-symbolic")) for eng in engines}

    # Audit E1-E5 35-operator coverage & template phrasing audit
    op_audit = []
    banned_re = CC.EP._VALIDATOR_BANNED_PHRASES_RE
    for oid, spec in sorted(CC.OP.ALL_OPERATOR_SPECS.items()):
        meta = spec.to_metadata_dict()
        vi_ok = not banned_re.search(json.dumps(meta, ensure_ascii=False))
        op_audit.append({"operator_id": oid, "category": spec.category, "registry_function_id": spec.registry_function_id, "clean_metadata": vi_ok})

    # ln_057..ln_063 comparison
    raw_ln = json.loads(CC.D144_MANIFEST_PATH.read_text(encoding="utf-8"))["cases"]
    ln_comp = []
    pl = CC.DynamicConstructionPlanner(mode="v2")
    for cid in [f"ln_0{i}" for i in range(57, 64)]:
        c = next(x for x in raw_ln if x["case_id"] == cid)
        br = CC.BR.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=c["problem_text"], raw_facts_payload=parse_geometry_problem_locally(c["problem_text"]).payload)
        row: dict[str, Any] = {"case_id": cid}
        for eng in ("optimized-s2-cpseq", "optimized-s2-cinsl-symbolic"):
            r = pl.plan(frame=br.frame, goal_specs=br.goal_specs, budget=CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES[eng]))
            row[eng] = {"solved": bool(r.plans), "exp": r.telemetry.get("expanded_states"), "fp_exp": r.telemetry.get("first_plan_expanded_states"), "plans": len(r.plans), "stop": r.telemetry.get("stop_reason")}
        ln_comp.append(row)

    report = {
        "schema_version": "cinsl-symbolic-presentation-improvements/1",
        "campaign_id": CC.RUN_ID,
        "invariant_hashes": {
            "operator_contract_hash": CC.POL.operator_contract_hash(),
            "operator_contract_hash_v2": CC.POL.operator_contract_hash_v2(),
            "DEFAULT_SEARCH_ENGINE": CC.POL.DEFAULT_SEARCH_ENGINE,
            "new_opt_in_engine": "optimized-s2-cinsl-symbolic",
        },
        "root_cause_fixes": [
            {
                "id": "C_DIRECT_WITNESS_STAGE_B_CUT",
                "file": "backend/app/simulation/construction/{planner,policy}.py",
                "mechanism": "enable_direct_witness_stage_b_cut=True + enable_method_novelty_continuation=True + stage_b_progress_window=128 in SEARCH_ENGINES['optimized-s2-cinsl-symbolic'] cleanly halts redundant Stage-B clutter expansion once Plan 1 verifies all direct readout goals with 0 auxiliary objects and 0 pending constructions.",
            },
            {
                "id": "E_CONTINUITY_DEPENDS_LIFECYCLE_SYNC",
                "file": "backend/app/simulation/construction/presentation_adapter.py",
                "mechanism": "Pre-index created_ids[*].depends and readout_ids[*].depends into obj_max_dep_consumer_step and obj_geom_steps before lifecycle hide_after computation so helpers required by later consumer steps (e.g. parallel plane distance witnesses mp_target_1) never retire prematurely.",
            },
        ],
        "development_185_comparison": dev_comp,
        "ln_057_to_063_comparison": ln_comp,
        "operator_35_template_audit": {
            "total_operators": len(op_audit),
            "all_clean_metadata": all(x["clean_metadata"] for x in op_audit),
        },
    }
    out_p = dirs["artifacts"] / "SYMBOLIC_AND_PRESENTATION_IMPROVEMENTS.json"
    CC.write_json_clean(out_p, report)
    print(json.dumps({
        "dev185": {k: {m: v[m] for m in ("solved", "multiplan_ge2", "mean_first_plan_exp", "mean_total_exp", "p95_total_exp", "total_search_ms", "presentation_critical", "presentation_major") if m in v} for k, v in dev_comp.items()},
        "op_audit": report["operator_35_template_audit"],
    }, indent=2))


if __name__ == "__main__":
    main()
