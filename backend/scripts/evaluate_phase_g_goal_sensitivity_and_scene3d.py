# -*- coding: utf-8 -*-
"""Phase G — Goal Sensitivity Pairs & 11 Scene3D Presentation Quality Invariants.

Verifies without `APPROVED_BY_USER` or external AI calls:
1. Goal Sensitivity & Structural Invariance pairs (§XXVII):
   - Same solid, different goals
   - Same goal, different solid configurations
   - Vertex renaming invariance (including regression test for unused frame vertex `'H'` vs derived foot `'H_J'`)
   - Dimension scaling invariance
   - Auxiliary-required vs direct given-witness construction
2. All 11 Scene3D / PresentationStepGraph invariants (§XXVIII) across all Goal Sensitivity cases + all solved
   `Prospective-75` + `S2_48` scenes (`strict_node_replay=True` L0–L4 verification).

Writes `docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/CONSTRUCTION_STEP_QUALITY_REPORT.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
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

from app.simulation.construction.invariance import relabel_frame_and_goal  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _INTERNAL_LEAK_TOKENS,
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    validate_multiplan_switching,
    validate_presentation_step_graph,
)
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions import construction_continuity  # noqa: E402
import build_prospective_75_construction_benchmark as B75  # noqa: E402
import evaluate_session2_construction as S2  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
PROSP75_PATH = REPO_ROOT / "tests/fixtures/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
OUT_PATH = RUN_DIR / "CONSTRUCTION_STEP_QUALITY_REPORT.json"


def audit_11_scene3d_invariants(frame: Any, res: Any, *, case_id: str) -> dict[str, Any]:
    """Check all 11 Scene3D & PresentationStepGraph invariants on one `GOAL_VERIFIED` result."""
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None, (case_id, res.status, res.failure_code)
    checks: dict[str, bool] = {f"inv_{i:02d}": True for i in range(1, 12)}
    issues: list[str] = []

    bp = res.best_plan
    sc_best = compile_proof_graph_to_scene3d(frame, bp.proof_graph, bp.presentation_graph)
    rep_best = verify_full_proof_and_scene(bp.proof_graph, frame.chart_metric, scene3d=sc_best, strict_node_replay=True)
    pres_best = validate_presentation_step_graph(bp.proof_graph, bp.presentation_graph)

    # 1. Causal ordering (ProofGraph topo + PresentationStep prereqs + strictly non-future creation)
    fsteps = (sc_best.get("formation") or {}).get("steps") or []
    seen_vis: set[str] = set()
    for idx, st in enumerate(fsteps):
        if st.get("step_index") != idx:
            checks["inv_01"] = False
            issues.append(f"inv_01: non-sequential formation step index at {idx}")
        for dep in st.get("depends_on") or ():
            if dep not in seen_vis:
                checks["inv_01"] = False
                issues.append(f"inv_01: step {idx} depends on uncreated {dep!r}")
        seen_vis.update(st.get("visible_ids") or ())
    if not pres_best["valid"]:
        checks["inv_01"] = False
        issues.extend(f"inv_01: {x}" for x in pres_best["issues"])

    # 2. Symbol ownership (unique notation per non-quantity object kind, zero internal leak tokens)
    cont_issues = construction_continuity.validate_construction_continuity(sc_best)
    if cont_issues:
        checks["inv_02"] = False
        issues.extend(f"inv_02: {ci.get('code')}: {ci.get('detail')}" for ci in cont_issues)
    for st in bp.presentation_graph.steps:
        if any(tok in st.learner_text for tok in _INTERNAL_LEAK_TOKENS):
            checks["inv_02"] = False
            issues.append(f"inv_02: learner_text leaked token in {st.step_id}")

    # 3. Consistent point labels across frame & scene objects
    obj_by_id = {o["id"]: o for o in sc_best.get("objects", [])}
    for pid in frame.points:
        o = obj_by_id.get(pid)
        if o is None or o.get("notation") != pid:
            checks["inv_03"] = False
            issues.append(f"inv_03: given frame point {pid!r} missing or renamed to {o.get('notation') if o else None!r}")

    # 4. Construction step visibility vs internal VERIFICATION nodes
    if not fsteps or any(n.node_type == "VERIFICATION" and n.node_id in st_refs for st_refs in (s.construction_graph_refs for s in bp.presentation_graph.steps) for n in bp.proof_graph.nodes):
        checks["inv_04"] = False
        issues.append("inv_04: internal VERIFICATION node leaked as primary step ref")

    # 5. Object persistence (monotonic cumulative visibility when retired_ids is empty)
    prev_vis: set[str] = set()
    for idx, st in enumerate(fsteps):
        cur_vis = set(st.get("visible_ids") or ())
        if not st.get("retired_ids") and not (prev_vis <= cur_vis):
            checks["inv_05"] = False
            issues.append(f"inv_05: object disappeared at step {idx}: {sorted(prev_vis - cur_vis)}")
        prev_vis = cur_vis

    # 6. Multi-plan switching validity + Scene3D bundle consistency
    if len(res.plans) >= 2:
        sw = validate_multiplan_switching(frame, res.plans)
        if not sw["valid"]:
            checks["inv_06"] = False
            issues.extend(f"inv_06: {x}" for x in sw["issues"])
    bundle = compile_multiplan_scene3d_bundle(frame, res.plans)
    if len(bundle.get("plans") or []) != len(res.plans):
        checks["inv_06"] = False
        issues.append("inv_06: multiplan bundle count mismatch")

    # 7. Multi-goal presentation (every GoalSpec represented by MEASURE_GOAL / readout)
    mg_steps = [s for s in bp.presentation_graph.steps if s.action_type == "MEASURE_GOAL"]
    if len(mg_steps) != len(bp.proof_graph.goal_node_ids):
        checks["inv_07"] = False
        issues.append(f"inv_07: {len(mg_steps)} MEASURE_GOAL steps != {len(bp.proof_graph.goal_node_ids)} goal nodes")

    # 8. Forward/backward step navigation ladder invertibility
    for i in range(len(fsteps) - 1):
        v_cur = set(fsteps[i].get("visible_ids") or ())
        v_nxt = set(fsteps[i + 1].get("visible_ids") or ())
        created_nxt = set(fsteps[i + 1].get("created_ids") or ())
        if v_nxt - v_cur - created_nxt:
            checks["inv_08"] = False
            issues.append(f"inv_08: hidden object jump at step {i + 1}: {sorted(v_nxt - v_cur - created_nxt)}")

    # 9. Scene3D exact rational geometry & SPD chart_metric
    try:
        cm = [[Fraction(x) for x in row] for row in sc_best["chart_metric"]]
        d1 = cm[0][0]
        d2 = cm[0][0] * cm[1][1] - cm[0][1] * cm[1][0]
        d3 = (
            cm[0][0] * (cm[1][1] * cm[2][2] - cm[1][2] * cm[2][1])
            - cm[0][1] * (cm[1][0] * cm[2][2] - cm[1][2] * cm[2][0])
            + cm[0][2] * (cm[1][0] * cm[2][1] - cm[1][1] * cm[2][0])
        )
        if not (d1 > 0 and d2 > 0 and d3 > 0):
            checks["inv_09"] = False
            issues.append("inv_09: chart_metric not positive-definite")
    except Exception as exc:
        checks["inv_09"] = False
        issues.append(f"inv_09: chart_metric parse failed: {exc}")

    # 10. Relationship annotations backed by verified proof nodes & events
    events = sc_best.get("events") or []
    if len(events) != len(fsteps):
        checks["inv_10"] = False
        issues.append(f"inv_10: events ({len(events)}) != formation steps ({len(fsteps)})")

    # 11. Result–simulation L0–L4 replay consistency + readout exact value agreement
    if not rep_best.passed:
        checks["inv_11"] = False
        issues.append(f"inv_11: L0-L4 failed: {rep_best.failure_code}: {rep_best.failure_detail}")
    qty_texts = {o.get("value") for o in sc_best.get("objects", []) if o.get("type") == "quantity"}
    for ans_v in bp.answers.values():
        if str(ans_v) not in qty_texts:
            checks["inv_11"] = False
            issues.append(f"inv_11: answer {ans_v!r} absent from Scene3D quantity readouts {sorted(qty_texts)}")

    return {
        "case_id": case_id,
        "all_11_passed": all(checks.values()),
        "checks": checks,
        "issues": issues,
        "plans_count": len(res.plans),
        "steps_count": len(fsteps),
    }


def _plan_sig(fr: Any, res: Any) -> dict[str, Any]:
    bp = res.best_plan
    return {
        "status": res.status,
        "answer": bp.answer if bp else None,
        "answers": dict(bp.answers) if bp else None,
        "operators": [op.split("(", 1)[0] for op in bp.operator_lineage] if bp else [],
        "auxiliary_ids": sorted(o.object_id for o in bp.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION") if bp else [],
        "goal_witness_ops": sorted(n.producing_operation_id for n in bp.proof_graph.nodes if n.node_type == "GOAL") if bp else [],
        "step_action_types": [s.action_type for s in bp.presentation_graph.steps] if bp else [],
        "step_count": len(bp.presentation_graph.steps) if bp else 0,
    }


def run_goal_sensitivity_pairs() -> dict[str, Any]:
    dp = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, resource_guard="structural", reuse_operator_results=True)
    audited_scenes: list[dict[str, Any]] = []

    # Pair A: Same initial solid (Cuboid EFGH.E'F'G'H'), 4 distinct goals
    sb_cub = B75._prism_cuboid(("E", "F", "G", "H"), 3, 4, 12)
    fr_cub = build_initial_frame(case_id="gs_cub", problem_text=sb_cub["problem_text"], solid_spec=sb_cub["solid_spec"], chart_premises=sb_cub["chart_premises"], pending_constructions=[], length_unit="a")
    g_a1 = (GoalSpec("solid_volume", {"base": ["E", "F", "G", "H"], "top_vertices": ["E'", "F'", "G'", "H'"]}, "a"),)
    g_a2 = (GoalSpec("distance_point_plane", {"point": "E", "plane": ["E'", "F", "H"]}, "a"),)
    g_a3 = (GoalSpec("distance_skew_lines", {"line1": ["E'", "F"], "line2": ["F'", "G"]}, "a"),)
    g_a4 = (GoalSpec("circumscribed_sphere_radius", {"solid": "EFGH.E'F'G'H'", "base": ["E", "F", "G", "H"]}, "a"),)
    sigs_a = {}
    for gid, gs in (("vol", g_a1), ("dpp", g_a2), ("skew", g_a3), ("sphere", g_a4)):
        r = dp.plan(frame=fr_cub, goal_specs=gs, budget=budget)
        audited_scenes.append(audit_11_scene3d_invariants(fr_cub, r, case_id=f"pairA_{gid}"))
        sigs_a[gid] = _plan_sig(fr_cub, r)
    distinct_ops_a = len({tuple(v["operators"]) for v in sigs_a.values()}) == 4
    distinct_aux_a = len({len(v["auxiliary_ids"]) > 0 for v in (sigs_a["vol"], sigs_a["sphere"])}) == 2

    # Pair B: Same goal (angle_plane_plane on side face vs base), different solid configurations (right sq pyramid vs reg tri prism vs right_trap)
    sb_b1 = B75._pyr_sq("K", ("E", "F", "G", "H"), 4, 4)
    fr_b1 = build_initial_frame(case_id="gs_b1", problem_text=sb_b1["problem_text"], solid_spec=sb_b1["solid_spec"], chart_premises=sb_b1["chart_premises"], pending_constructions=[], length_unit="a")
    r_b1 = dp.plan(frame=fr_b1, goal_specs=(GoalSpec("angle_plane_plane", {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G", "H"]}, "a"),), budget=budget)
    sb_b2 = B75._reg_sq("K", ("E", "F", "G", "H"), 4, 4)
    fr_b2 = build_initial_frame(case_id="gs_b2", problem_text=sb_b2["problem_text"], solid_spec=sb_b2["solid_spec"], chart_premises=sb_b2["chart_premises"], pending_constructions=[], length_unit="a")
    r_b2 = dp.plan(frame=fr_b2, goal_specs=(GoalSpec("angle_plane_plane", {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G", "H"]}, "a"),), budget=budget)
    audited_scenes.append(audit_11_scene3d_invariants(fr_b1, r_b1, case_id="pairB_right_sq"))
    audited_scenes.append(audit_11_scene3d_invariants(fr_b2, r_b2, case_id="pairB_reg_sq"))
    sig_b1, sig_b2 = _plan_sig(fr_b1, r_b1), _plan_sig(fr_b2, r_b2)
    pair_b_adapted = (sig_b1["answer"] != sig_b2["answer"]) and (
        sig_b1["auxiliary_ids"] != sig_b2["auxiliary_ids"]
        or sig_b1["step_action_types"] != sig_b2["step_action_types"]
        or sig_b1["operators"] != sig_b2["operators"]
    )

    # Pair C: Vertex renaming invariance + 'H' collision regression (`K.EFGH` with centroid J on KFG -> d(J, KEG))
    sb_c = B75._pyr_sq("K", ("E", "F", "G", "H"), 6, 9)
    fr_c1 = build_initial_frame(case_id="gs_c1", problem_text=sb_c["problem_text"], solid_spec=sb_c["solid_spec"], chart_premises=sb_c["chart_premises"], pending_constructions=[PendingConstruction("p_j", "op.triangle_centroid", "J", {"a": "K", "b": "F", "c": "G"})], length_unit="a")
    g_c1 = GoalSpec("distance_point_plane", {"point": "J", "plane": ["K", "E", "G"]}, "a")
    fr_c2, g_c2 = relabel_frame_and_goal(fr_c1, g_c1, {"K": "W", "E": "P", "F": "Q", "G": "R", "H": "U"})
    r_c1 = dp.plan(frame=fr_c1, goal_specs=(g_c1,), budget=budget)
    r_c2 = dp.plan(frame=fr_c2, goal_specs=(g_c2,), budget=budget)
    audited_scenes.append(audit_11_scene3d_invariants(fr_c1, r_c1, case_id="pairC_H_collision_guard"))
    audited_scenes.append(audit_11_scene3d_invariants(fr_c2, r_c2, case_id="pairC_renamed_W_PQRU"))
    sig_c1, sig_c2 = _plan_sig(fr_c1, r_c1), _plan_sig(fr_c2, r_c2)
    pair_c_invariant = (
        sig_c1["answers"] == sig_c2["answers"]
        and sig_c1["operators"] == sig_c2["operators"]
        and sig_c1["step_count"] == sig_c2["step_count"]
    )

    # Pair D: Dimension scaling invariance (scale lengths x 3)
    sb_d1 = B75._pyr_rtri("T", ("M", "N", "P"), 1, 3, 4, 12)
    sb_d2 = B75._pyr_rtri("T", ("M", "N", "P"), 1, 9, 12, 36)
    g_d = (GoalSpec("distance_point_plane", {"point": "M", "plane": ["T", "N", "P"]}, "a"),)
    fr_d1 = build_initial_frame(case_id="gs_d1", problem_text=sb_d1["problem_text"], solid_spec=sb_d1["solid_spec"], chart_premises=sb_d1["chart_premises"], pending_constructions=[], length_unit="a")
    fr_d2 = build_initial_frame(case_id="gs_d2", problem_text=sb_d2["problem_text"], solid_spec=sb_d2["solid_spec"], chart_premises=sb_d2["chart_premises"], pending_constructions=[], length_unit="a")
    r_d1 = dp.plan(frame=fr_d1, goal_specs=g_d, budget=budget)
    r_d2 = dp.plan(frame=fr_d2, goal_specs=g_d, budget=budget)
    audited_scenes.append(audit_11_scene3d_invariants(fr_d1, r_d1, case_id="pairD_scale_1x"))
    audited_scenes.append(audit_11_scene3d_invariants(fr_d2, r_d2, case_id="pairD_scale_3x"))
    sig_d1, sig_d2 = _plan_sig(fr_d1, r_d1), _plan_sig(fr_d2, r_d2)
    pair_d_scaled = (sig_d1["operators"] == sig_d2["operators"]) and (sig_d1["step_count"] == sig_d2["step_count"]) and (sig_d1["answer"] != sig_d2["answer"])

    # Pair E: Direct given-witness (`solid_volume` = 0 aux) vs auxiliary-required (`distance_skew_lines` >= 1 aux)
    pair_e_ok = len(sigs_a["vol"]["auxiliary_ids"]) == 0 and len(sigs_a["skew"]["auxiliary_ids"]) >= 1

    return {
        "pair_a_same_solid_different_goals": {"passed": distinct_ops_a and distinct_aux_a, "details": sigs_a},
        "pair_b_same_goal_different_solid_configs": {"passed": pair_b_adapted, "right_sq": sig_b1, "reg_sq": sig_b2},
        "pair_c_vertex_renaming_invariance_and_H_guard": {"passed": pair_c_invariant, "orig": sig_c1, "renamed": sig_c2},
        "pair_d_dimension_scaling_invariance": {"passed": pair_d_scaled, "s1x": sig_d1, "s3x": sig_d2},
        "pair_e_direct_vs_auxiliary_contrast": {"passed": pair_e_ok, "vol_aux": sigs_a["vol"]["auxiliary_ids"], "skew_aux": sigs_a["skew"]["auxiliary_ids"]},
        "audited_scenes": audited_scenes,
    }


def main() -> int:
    gs = run_goal_sensitivity_pairs()
    all_audited = list(gs["audited_scenes"])

    dp = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, resource_guard="structural", reuse_operator_results=True)

    # Audit all solved Prospective-75 & S2_48 scenes across all 11 invariants
    p75 = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))["cases"]
    for c in p75:
        pend = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in c["pending"]]
        fr = build_initial_frame(case_id=c["case_id"], problem_text=c["problem_text"], solid_spec=c["solid_spec"], chart_premises=c["chart_premises"], pending_constructions=pend, length_unit="a")
        goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), "a") for g in c["goal_specs"])
        r = dp.plan(frame=fr, goal_specs=goals, budget=budget)
        if r.status == "GOAL_VERIFIED":
            all_audited.append(audit_11_scene3d_invariants(fr, r, case_id=c["case_id"]))

    for c in S2.build_prospective_s2_cases():
        if c["expected_status"] != "GOAL_VERIFIED":
            continue
        fr = build_initial_frame(case_id=c["case_id"], problem_text=c["problem_text"], solid_spec=c["solid_spec"], chart_premises=c["chart_premises"], pending_constructions=c["pending"], length_unit="a")
        r = dp.plan(frame=fr, goal_specs=c["goal_specs"], budget=budget)
        if r.status == "GOAL_VERIFIED":
            all_audited.append(audit_11_scene3d_invariants(fr, r, case_id=c["case_id"]))

    inv_summary = {f"inv_{i:02d}": sum(1 for x in all_audited if x["checks"][f"inv_{i:02d}"]) for i in range(1, 12)}
    all_passed = all(x["all_11_passed"] for x in all_audited)
    gs_passed = all(gs[k]["passed"] for k in (
        "pair_a_same_solid_different_goals",
        "pair_b_same_goal_different_solid_configs",
        "pair_c_vertex_renaming_invariance_and_H_guard",
        "pair_d_dimension_scaling_invariance",
        "pair_e_direct_vs_auxiliary_contrast",
    ))
    report = {
        "schema_version": "axo-construction-step-quality-report/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "external_ai_calls": 0,
        "goal_sensitivity_pairs": {k: v for k, v in gs.items() if k != "audited_scenes"},
        "goal_sensitivity_all_passed": gs_passed,
        "scene3d_11_invariants_summary": {
            "total_scenes_audited": len(all_audited),
            "all_scenes_passed_all_11": sum(1 for x in all_audited if x["all_11_passed"]),
            "per_invariant_pass_counts": inv_summary,
            "failed_scenes": [x for x in all_audited if not x["all_11_passed"]],
        },
        "phase_g_passed": gs_passed and all_passed,
    }
    OUT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: report[k] for k in ("goal_sensitivity_all_passed", "scene3d_11_invariants_summary", "phase_g_passed")}, ensure_ascii=False, indent=2))
    return 0 if report["phase_g_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
