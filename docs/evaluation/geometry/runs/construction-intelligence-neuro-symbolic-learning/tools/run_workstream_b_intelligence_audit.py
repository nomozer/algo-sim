# -*- coding: utf-8 -*-
"""Workstream B: P0 End-to-End Construction Intelligence Audit."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cinsl_common as CC  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.simulation.geometry_functions import registry as REG  # noqa: E402


def _build_capability_inventory() -> dict[str, Any]:
    op_inv = CC.OP.export_operator_inventory()
    comp = CC.OP.verify_operator_contract_compliance()
    tier_map: dict[str, str] = {
        "op.midpoint_segment": "Tier_1_Points_Vectors",
        "op.divide_segment_ratio": "Tier_1_Points_Vectors",
        "op.triangle_centroid": "Tier_1_Points_Vectors",
        "op.triangle_circumcenter": "Tier_1_Points_Vectors",
        "op.triangle_orthocenter": "Tier_1_Points_Vectors",
        "op.point_reflection": "Tier_1_Points_Vectors",
        "op.translate_point_by_vector": "Tier_1_Points_Vectors",
        "op.connect_segment": "Tier_2_Lines_Segments_Planes",
        "op.line_through_points": "Tier_2_Lines_Segments_Planes",
        "op.line_parallel_to_line_through_point": "Tier_2_Lines_Segments_Planes",
        "op.line_perpendicular_to_plane_through_point": "Tier_2_Lines_Segments_Planes",
        "op.plane_through_three_points": "Tier_2_Lines_Segments_Planes",
        "op.plane_parallel_to_plane_through_point": "Tier_2_Lines_Segments_Planes",
        "op.plane_perpendicular_to_line_through_point": "Tier_2_Lines_Segments_Planes",
        "op.plane_from_line_and_point": "Tier_2_Lines_Segments_Planes",
        "op.intersect_lines": "Tier_3_Incidence_Projections",
        "op.intersect_line_plane": "Tier_3_Incidence_Projections",
        "op.intersect_planes": "Tier_3_Incidence_Projections",
        "op.project_point_onto_line": "Tier_3_Incidence_Projections",
        "op.project_point_onto_plane": "Tier_3_Incidence_Projections",
        "op.common_perpendicular_skew_lines": "Tier_3_Incidence_Projections",
        "op.parallel_plane_bridge_for_skew_lines": "Tier_4_Metric_Witnesses",
        "op.parallel_line_projection_for_skew_lines": "Tier_4_Metric_Witnesses",
        "op.plane_angle_dihedral_witness": "Tier_4_Metric_Witnesses",
        "op.line_plane_angle_projection_witness": "Tier_4_Metric_Witnesses",
        "op.parallel_plane_distance_transfer": "Tier_4_Metric_Witnesses",
        "op.polygon_plane_section": "Tier_5_Sections_Curved_Subsolids",
        "op.curved_solid_plane_section": "Tier_5_Sections_Curved_Subsolids",
        "op.derive_cone_subsolid_from_section": "Tier_5_Sections_Curved_Subsolids",
        "op.circumscribed_sphere_polyhedron": "Tier_6_Spheres",
        "op.inscribed_sphere_polyhedron": "Tier_6_Spheres",
        "op.circumscribed_sphere_cone": "Tier_6_Spheres",
        "op.sphere_plane_intersection_circle": "Tier_6_Spheres",
        "op.sphere_tangent_point": "Tier_6_Spheres",
        "op.verify_deductive_relation": "Tier_7_Deductive_Theorems",
    }
    by_tier: dict[str, list[str]] = {}
    all_ops = sorted(CC.OP.ALL_OPERATOR_SPECS.keys())
    for oid in all_ops:
        t = tier_map.get(oid, "Tier_Other")
        by_tier.setdefault(t, []).append(oid)

    goal_inv = []
    for gk in sorted(CC.OP.ALL_GOAL_KINDS):
        in_v2 = gk in CC.OP.SUPPORTED_GOAL_KINDS
        in_v3 = gk in CC.OP.RESEARCH_V3_GOAL_KINDS
        goal_inv.append(
            {
                "goal_kind": gk,
                "bucket": "RESEARCH_V3" if in_v3 else "SUPPORTED_V2",
                "witness_only_aware": gk != "unsupported_goal",
            }
        )

    return {
        "operator_count_v2": len(CC.OP.OPERATOR_SPECS),
        "operator_count_all": len(CC.OP.ALL_OPERATOR_SPECS),
        "registry_33_count": len(REG.REGISTRY),
        "compliance": comp,
        "goal_kind_count_all": len(CC.OP.ALL_GOAL_KINDS),
        "goal_kind_count_v2": len(CC.OP.SUPPORTED_GOAL_KINDS),
        "goal_kind_count_v3": len(CC.OP.RESEARCH_V3_GOAL_KINDS),
        "operators_by_tier": by_tier,
        "operator_ids_all": all_ops,
        "goal_inventory": goal_inv,
    }


def _evaluate_and_diagnose(
    cases: list[dict[str, Any]],
    *,
    engine_name: str = "optimized-s2-cpseq",
    profile: str | None = CC.CPPFV.REL98_PROFILE,
    max_cases: int | None = None,
) -> dict[str, Any]:
    planner = CC.DynamicConstructionPlanner(mode="v2")
    gf = CC.CPPFV.guide_factory(profile) if profile else (lambda: None)
    budget = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES[engine_name])

    records: list[dict[str, Any]] = []
    misses: list[dict[str, Any]] = []
    presentation_issues: list[dict[str, Any]] = []

    for c in cases[:max_cases] if max_cases else cases:
        fr = c["frame"]
        gs = c["goal_specs"]
        is_pos = bool(c.get("expected_positive", True))
        cid = str(c["case_id"])
        if fr is None:
            rec = {
                "case_id": cid,
                "cohort": c["cohort"],
                "expected_positive": is_pos,
                "bridge_ok": False,
                "solved": False,
                "failure_layer": "L1_L2_BRIDGE_OR_PENDING" if is_pos else "EXPECTED_REFUSAL",
                "status": "BRIDGE_REFUSED",
                "plans_count": 0,
            }
            records.append(rec)
            if is_pos:
                misses.append(rec)
            continue

        guide = gf()
        res = CC.POL.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
        solved = res.status in ("GOAL_VERIFIED", "BEST_FOUND_UNDER_DEFINED_BUDGET") and bool(res.plans)
        plans_n = len(res.plans)
        l0_l4_ok = False
        pres_crit = pres_maj = 0
        leak_issues = 0
        failure_layer = "NONE" if solved else f"L4_PLANNER_{res.status}"

        if solved and res.best_plan is not None:
            pg = res.best_plan.proof_graph
            pres = res.best_plan.presentation_graph
            sc = CC.PA.compile_proof_graph_to_scene3d(fr, pg, pres)
            vrep = CC.VR.verify_full_proof_and_scene(pg, fr.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
            l0_l4_ok = bool(vrep.passed)
            if not l0_l4_ok:
                failure_layer = "L6_VERIFIER_REJECT"
            pv = CC.EP.validate_student_presentation_output(sc, fr, pg)
            for iss in pv.get("issues") or ():
                sev = str(CC.EP.classify_presentation_issue_severity(str(iss.get("code") or ""))).upper()
                if sev == "CRITICAL":
                    pres_crit += 1
                elif sev == "MAJOR":
                    pres_maj += 1
            if pres_crit or pres_maj:
                presentation_issues.append(
                    {"case_id": cid, "cohort": c["cohort"], "critical": pres_crit, "major": pres_maj, "issues": pv.get("issues", [])[:5]}
                )
            ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in pg.nodes if gn.node_type == "GOAL" and gn.geometry_context.get("answer") is not None)
            leak = CC.PA.validate_student_facing_no_answer_leakage(pg, pres, sc, target_answers=ans_toks, given_texts=(fr.problem_text,))
            leak_issues = int(leak.get("issue_count", 0))

        # Check prerequisite plan diagnostics on misses or depth-0 rejects
        prereq_diag = None
        if is_pos and not solved:
            st0 = CC.ST.make_initial_search_state(fr)
            pp = CC.PRE.build_strategy_aware_prerequisite_plan(st0, gs)
            prereq_diag = {
                "pending_count": len(fr.pending_constructions),
                "rejection_reasons": res.telemetry.get("rejection_reasons"),
                "stop_reason": res.telemetry.get("stop_reason"),
                "expanded_states": res.telemetry.get("expanded_states"),
                "generated_candidates": res.telemetry.get("generated_candidates"),
                "prereq_active_ops": sorted(pp.active_prereq_ops),
                "prereq_est_steps": pp.estimated_min_steps,
                "goal_kinds": [g.goal_kind for g in gs],
            }

        rec = {
            "case_id": cid,
            "cohort": c["cohort"],
            "expected_positive": is_pos,
            "solved": solved,
            "status": res.status,
            "plans_count": plans_n,
            "expanded_states": res.telemetry.get("expanded_states"),
            "first_plan_expansions": res.telemetry.get("first_plan_expanded_states"),
            "search_ms": round(float(res.telemetry.get("search_ms") or 0.0), 2),
            "l0_l4_ok": l0_l4_ok,
            "pres_crit": pres_crit,
            "pres_maj": pres_maj,
            "leak_issues": leak_issues,
            "best_answer": res.best_plan.answer if res.best_plan else None,
            "best_ops": list(res.best_plan.operator_lineage) if res.best_plan else [],
            "failure_layer": failure_layer,
            **({"prereq_diag": prereq_diag} if prereq_diag else {}),
        }
        records.append(rec)
        if is_pos and not solved:
            misses.append(rec)

    pos_n = sum(1 for r in records if r["expected_positive"])
    pos_solved = sum(1 for r in records if r["expected_positive"] and r["solved"])
    multiplan_ge2 = sum(1 for r in records if r["expected_positive"] and r["plans_count"] >= 2)
    return {
        "positive_total": pos_n,
        "positive_solved": pos_solved,
        "multiplan_ge2": multiplan_ge2,
        "miss_count": len(misses),
        "misses": misses,
        "presentation_issue_cases": presentation_issues,
        "records": records,
    }


def _audit_ln057_to_064() -> list[dict[str, Any]]:
    raw = json.loads(CC.D144_MANIFEST_PATH.read_text(encoding="utf-8"))
    target_ids = [f"ln_0{i}" for i in range(57, 65)]
    planner = CC.DynamicConstructionPlanner(mode="v2")
    gf = CC.CPPFV.guide_factory(CC.CPPFV.REL98_PROFILE)
    budget = CC.SearchBudget(**CC.CPPFV.BUDGET_COMMON, **CC.POL.SEARCH_ENGINES["optimized-s2-cpseq"])
    rows: list[dict[str, Any]] = []

    by_id = {c["case_id"]: c for c in raw["cases"]}
    for cid in target_ids:
        c = by_id.get(cid)
        if c is None:
            continue
        pt = c["problem_text"]
        parsed = parse_geometry_problem_locally(pt)
        if parsed.status != "LOCAL_PARSE_COMPLETE":
            rows.append({"case_id": cid, "layer": "L0_LOCAL_PARSER", "status": parsed.status, "reason": getattr(parsed, "reason_code", None)})
            continue
        br = CC.BR.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=parsed.payload)
        if not br.accepted or br.frame is None:
            rows.append({"case_id": cid, "layer": "L1_L2_BRIDGE", "accepted": False, "code": br.source_gate_code, "notes": br.notes})
            continue
        res = CC.POL.plan_with_policy_fallback(planner, policy_guide=gf(), frame=br.frame, goal_specs=br.goal_specs, budget=budget)
        solved = res.status in ("GOAL_VERIFIED", "BEST_FOUND_UNDER_DEFINED_BUDGET") and bool(res.plans)
        rows.append(
            {
                "case_id": cid,
                "layer": "NONE" if solved else f"L4_PLANNER_{res.status}",
                "bridge_code": br.source_gate_code,
                "pending_count": len(br.frame.pending_constructions),
                "goal_kinds": [g.goal_kind for g in br.goal_specs],
                "solved": solved,
                "status": res.status,
                "plans_count": len(res.plans),
                "expanded_states": res.telemetry.get("expanded_states"),
                "best_answer": res.best_plan.answer if res.best_plan else None,
                "best_ops": list(res.best_plan.operator_lineage) if res.best_plan else [],
                "oracle_exact": c.get("oracle_exact_answer"),
            }
        )
    return rows


def main() -> None:
    dirs = CC.ensure_dirs()
    pools = CC.SRFRA.load_regression_pools()
    dev185 = list(pools["development_185"])
    for r in dev185:
        r.setdefault("expected_positive", True)
        r.setdefault("cohort", "development_185")

    p75 = CC.load_prospective_75()
    f56 = CC.load_fresh56()
    cppfv = CC.load_blind_cohort(CC.CPPFV_IH_PATH, "CPPFV_20")
    spcsc = CC.load_blind_cohort(CC.SPCSC_IQ_PATH, "SPCSC_16")
    gaclq = CC.load_blind_cohort(CC.GACLQ_EVAL_PATH, "GACLQ_18")

    cap_inv = _build_capability_inventory()
    dev_diag = _evaluate_and_diagnose(dev185)
    p75_diag = _evaluate_and_diagnose(p75)
    f56_diag = _evaluate_and_diagnose(f56)
    cppfv_diag = _evaluate_and_diagnose(cppfv)
    spcsc_diag = _evaluate_and_diagnose(spcsc)
    gaclq_diag = _evaluate_and_diagnose(gaclq)
    ln_diag = _audit_ln057_to_064()

    # Summarize 10-layer failure attribution across all missed/suboptimal traces
    all_misses = dev_diag["misses"] + p75_diag["misses"] + f56_diag["misses"] + cppfv_diag["misses"]
    layer_counts: dict[str, int] = {}
    for m in all_misses:
        layer_counts[m["failure_layer"]] = layer_counts.get(m["failure_layer"], 0) + 1

    # Inspect notable P75 cases specifically
    p75_spotlights = {
        r["case_id"]: r
        for r in p75_diag["records"]
        if r["case_id"] in {"P75_23_int_mid_sq", "P75_34_proj_cuboid_foot", "P75_47_mg_rtri", "P75_05_dist_par_oblique"}
        or r["case_id"].startswith("P75_05")
    }

    report = {
        "schema_version": "cinsl-construction-intelligence-audit/1",
        "campaign_id": CC.RUN_ID,
        "engine_audited": "optimized-s2-cpseq + Rel98 (pre-Workstream-C baseline on synced WT-01)",
        "b2_capability_inventory": cap_inv,
        "cohort_diagnostics": {
            "development_185": {k: v for k, v in dev_diag.items() if k != "records"},
            "Prospective_75": {k: v for k, v in p75_diag.items() if k != "records"},
            "Fresh56": {k: v for k, v in f56_diag.items() if k != "records"},
            "CPPFV_20": {k: v for k, v in cppfv_diag.items() if k != "records"},
            "SPCSC_16": {k: v for k, v in spcsc_diag.items() if k != "records"},
            "GACLQ_18": {k: v for k, v in gaclq_diag.items() if k != "records"},
            "ln_057_to_064": ln_diag,
            "p75_spotlights": p75_spotlights,
        },
        "b3_failure_attribution_10_layers": {
            "layers": [
                "L0_LOCAL_PARSER",
                "L1_L2_BRIDGE_OR_PENDING",
                "L3_STATE_OR_CHART_PREMISE",
                "L4_PLANNER_NO_PLAN_EXHAUSTED",
                "L5_PREREQ_OR_CANDIDATE_GAP",
                "L6_VERIFIER_REJECT",
                "L7_PRESENTATION_VALIDATION",
                "L8_SCENE3D_PROJECTION",
                "L9_STUDENT_PROJECTION_LEAK",
                "L10_INFRA_RUNTIME",
            ],
            "observed_miss_layer_counts": layer_counts,
        },
        "b1_architecture_findings_q1_q10": {
            "Q1_state_representation": "PlannerSearchState stores immutable dicts of Exact objects, canonical geometric keys, relations tuple, ConstructionProofGraph, deferred PendingConstruction items, and label_aliases.",
            "Q2_goal_representation": "GoalSpec captures typed goal_kind (30 V2 + 10 Research V3), symbolic point/line/plane/solid/section operands, and length_unit without any scalar oracle.",
            "Q3_operator_library": f"{cap_inv['operator_count_all']} exact operators across 7 geometric tiers backed by Registry /33 + Exact Kernel + VerificationError degeneracy checks.",
            "Q4_prerequisite_dag": "prerequisites.py constructs target-resolved AND/OR prerequisite graphs with shared subgoal tracking and admissible-style structural heuristic.",
            "Q5_search_and_pruning": "Best-first prioritized search (M0 + Rel98/PolicyGuide) with partial-order reduction, action equivalence hashing, lazy pending closure, and Stage-B progress cutoff.",
            "Q6_multi_step_composition": "Gaps audited empirically in misses & single-plan traces across dev_185, Prospective_75, Fresh56, and ln_057..064.",
            "Q7_multigoal_sharing": "GoalSpec lists evaluate conjointly via prerequisite shared_goal_indices and preserve_multigoal_focus_across_plans.",
            "Q8_multiplan_diversity": "Method-family tagging & distinct action footprints rank alternative plans.",
            "Q9_pedagogical_translation": "presentation_adapter + educational_presentation project proof DAG + presentation DAG -> 3-level Vietnamese steps + progressive Scene3D formations.",
            "Q10_model2_interaction": "Rel98 scores pre-execution 98D state-action features to adjust frontier priority; zero effect on candidate legality, exactness, or completeness (protected by L0-L4 verifier & M0 stall fallback).",
        },
    }
    out_path = dirs["artifacts"] / "CONSTRUCTION_INTELLIGENCE_AUDIT.json"
    CC.write_json_clean(out_path, report)
    print(json.dumps({
        "wrote": str(out_path),
        "dev185": f"{dev_diag['positive_solved']}/{dev_diag['positive_total']} misses={dev_diag['miss_count']} pres_issues={len(dev_diag['presentation_issue_cases'])}",
        "p75": f"{p75_diag['positive_solved']}/{p75_diag['positive_total']} misses={p75_diag['miss_count']} multiplan={p75_diag['multiplan_ge2']} pres_issues={len(p75_diag['presentation_issue_cases'])}",
        "f56": f"{f56_diag['positive_solved']}/{f56_diag['positive_total']} misses={f56_diag['miss_count']}",
        "cppfv": f"{cppfv_diag['positive_solved']}/{cppfv_diag['positive_total']} misses={cppfv_diag['miss_count']}",
        "spcsc": f"{spcsc_diag['positive_solved']}/{spcsc_diag['positive_total']} misses={spcsc_diag['miss_count']}",
        "gaclq": f"{gaclq_diag['positive_solved']}/{gaclq_diag['positive_total']} misses={gaclq_diag['miss_count']}",
        "ln_solved": f"{sum(1 for r in ln_diag if r.get('solved'))}/{len(ln_diag)}",
    }, indent=2))


if __name__ == "__main__":
    main()
