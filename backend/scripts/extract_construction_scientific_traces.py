# -*- coding: utf-8 -*-
"""Extract machine-verified Dynamic Construction & Model 2 scientific execution traces (`0` live AI calls).

Strictly read-only consumer of `app.simulation.construction.*`, `app.ai.local_geometry_parser`,
and `app.ai.function_route`. Writes structured traces for 7 supported representative classes
and 6 goal-sensitivity / ablation pairs, plus runtime Policy feature schema metadata.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.integration import plans_agree_with_authority  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.policy import (  # noqa: E402
    FEATURE_DIM,
    FEATURE_NAMES,
    GOAL_KINDS,
    OP_CATEGORIES,
    OPERATOR_IDS,
    POLICY_GUIDE_VERSION,
    WITNESS_RELATIONS,
    ExperienceLog,
    load_policy_artifact,
    operator_contract_hash,
    plan_for_advisor_mode,
)
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402

MODEL2_SHIPPED_POLICY = (
    BACKEND_DIR / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-v3_s1.json"
)
MODEL2_V3_SHA256 = "e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa"


def _run_trace(
    case_id: str,
    category: str,
    problem_text: str,
    *,
    advisor_mode: str = "off",
    max_plans: int = 3,
    budget: SearchBudget | None = None,
) -> dict[str, Any]:
    os.environ["ALLOW_LIVE_AI"] = "0"
    os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "experimental"
    os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized"

    parsed = parse_geometry_problem_locally(problem_text)
    if parsed.status != "LOCAL_PARSE_COMPLETE" and parsed.payload is None:
        raise RuntimeError(f"Local parse failed for {case_id}: status={parsed.status} reason={parsed.reason_code}")

    raw_payload = parsed.parsed_contract or parsed.payload
    if raw_payload is None:
        raise RuntimeError(f"Local parse returned None payload for {case_id}: status={parsed.status} reason={parsed.reason_code}")
    kq = run_typed_fact_next_v2_route(parsed.payload if parsed.payload is not None else raw_payload)
    if kq.status != "SERVED":
        raise RuntimeError(f"Hybrid authority failed for {case_id}: {kq.status} {kq.code}")

    bridge_res = bridge_verified_facts_to_construction_input(
        case_id=case_id,
        problem_text=problem_text,
        raw_facts_payload=raw_payload,
    )
    if not bridge_res.accepted or bridge_res.frame is None or not bridge_res.goal_specs:
        raise RuntimeError(f"Construction bridge refused {case_id}: {bridge_res.source_gate_code}")

    planner = DynamicConstructionPlanner(mode="v2")
    exp_log = ExperienceLog(max_expansions=2000)
    eff_budget = budget or SearchBudget(max_plans=max_plans)

    old_mode = os.environ.get("AXO_MODEL2_ADVISOR_MODE")
    old_path = os.environ.get("AXO_MODEL2_POLICY_PATH")
    old_sha = os.environ.get("AXO_MODEL2_POLICY_SHA256")
    try:
        if advisor_mode == "trained_policy":
            os.environ["AXO_MODEL2_ADVISOR_MODE"] = "trained_policy"
            os.environ["AXO_MODEL2_POLICY_PATH"] = str(MODEL2_SHIPPED_POLICY)
            os.environ["AXO_MODEL2_POLICY_SHA256"] = MODEL2_V3_SHA256
        else:
            os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"

        t0 = time.perf_counter()
        res = plan_for_advisor_mode(
            planner,
            advisor_mode,
            frame=bridge_res.frame,
            goal_specs=bridge_res.goal_specs,
            budget=eff_budget,
            experience=exp_log,
        )
        plan_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    finally:
        for k, v in (
            ("AXO_MODEL2_ADVISOR_MODE", old_mode),
            ("AXO_MODEL2_POLICY_PATH", old_path),
            ("AXO_MODEL2_POLICY_SHA256", old_sha),
        ):
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    if res.status != "GOAL_VERIFIED" or res.best_plan is None:
        raise RuntimeError(f"Planner did not verify {case_id}: {res.status} {res.failure_code}")

    best = res.best_plan
    scene3d = compile_proof_graph_to_scene3d(bridge_res.frame, best.proof_graph, best.presentation_graph)
    verif = verify_full_proof_and_scene(
        best.proof_graph,
        bridge_res.frame.chart_metric,
        scene3d=scene3d,
        strict_node_replay=True,
    )
    bundle = compile_multiplan_scene3d_bundle(bridge_res.frame, res.plans)
    agreement = plans_agree_with_authority(kq, bridge_res.goal_specs, res.plans)

    # Summarize experience log: accepted vs rejected/pruned candidates
    total_candidates = 0
    accepted_candidates = 0
    rejected_candidates: list[dict[str, Any]] = []
    for exp in exp_log.expansions:
        for c in exp.get("candidates", []):
            total_candidates += 1
            if c.get("accepted") or c.get("ok") or c.get("status") == "OK":
                accepted_candidates += 1
            else:
                if len(rejected_candidates) < 8:
                    rejected_candidates.append(
                        {
                            "depth": exp.get("depth"),
                            "action_id": c.get("action_id"),
                            "operator_id": c.get("operator_id"),
                            "outcome": {k: v for k, v in c.items() if k != "features"},
                        }
                    )

    aux_ids = sorted(
        oid for oid, obj in best.proof_graph.objects.items() if obj.origin == "AUXILIARY_CONSTRUCTION"
    )
    proof_nodes = [
        {
            "node_id": n.node_id,
            "node_type": n.node_type,
            "producing_operation_id": n.producing_operation_id,
            "registry_function_id": n.registry_function_id,
            "input_object_ids": list(n.input_object_ids),
            "output_objects": list(n.output_objects),
            "dependency_ids": list(n.dependency_ids),
            "derived_constraints": list(n.derived_constraints),
            "verification_status": n.verification_status,
            "exact_computation_ref": n.exact_computation_ref,
        }
        for n in best.proof_graph.nodes
    ]
    pres_steps = [
        {
            "step_id": s.step_id,
            "step_index": s.step_index,
            "action_type": s.action_type,
            "object_ids": list(s.object_ids),
            "prerequisite_steps": list(s.prerequisite_steps),
            "learner_text": s.learner_text,
        }
        for s in best.presentation_graph.steps
    ]

    return {
        "case_id": case_id,
        "category": category,
        "advisor_mode": advisor_mode,
        "problem_text": problem_text,
        "hybrid_answer": kq.answers,
        "source_gate_status": bridge_res.source_gate_status,
        "goal_specs": [{"goal_kind": g.goal_kind, "operands": dict(g.operands)} for g in bridge_res.goal_specs],
        "planner_status": res.status,
        "planner_version": res.planner_version,
        "plan_ms": plan_ms,
        "telemetry": {k: v for k, v in res.telemetry.items() if k != "model2_policy"} | (
            {"model2_policy": res.telemetry["model2_policy"]} if "model2_policy" in res.telemetry else {}
        ),
        "plans_count": bundle["plans_count"],
        "best_plan": {
            "answer": best.answer,
            "answers": dict(best.answers),
            "operator_lineage": list(best.operator_lineage),
            "auxiliary_object_ids": aux_ids,
            "auxiliary_count": len(aux_ids),
            "proof_node_count": len(best.proof_graph.nodes),
            "presentation_step_count": len(best.presentation_graph.steps),
            "scene3d_object_count": len(scene3d.get("objects", [])),
            "scene3d_formation_step_count": len((scene3d.get("formation") or {}).get("steps", [])),
            "l0_l4_passed": verif.passed,
            "l0_l4_levels": {k: {"passed": v.passed, "detail": v.detail} for k, v in sorted(verif.levels.items())},
            "multiplan_validation_valid": bundle["multiplan_validation"]["valid"],
            "hybrid_authority_agreement": agreement["verdict"],
            "proof_nodes": proof_nodes,
            "presentation_steps": pres_steps,
        },
        "all_plan_lineages": [
            {
                "rank": p.rank,
                "answer": p.answer,
                "operator_lineage": list(p.operator_lineage),
                "auxiliary_count": len([o for o in p.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"]),
                "presentation_step_count": len(p.presentation_graph.steps),
            }
            for p in res.plans
        ],
        "experience_summary": {
            "expansions_logged": len(exp_log.expansions),
            "solutions_logged": len(exp_log.solutions),
            "verified_solutions": sum(1 for s in exp_log.solutions if s.get("kernel_verified")),
            "total_candidates_evaluated": total_candidates,
            "rejected_candidate_samples": rejected_candidates[:5],
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    os.environ["ALLOW_LIVE_AI"] = "0"
    m2_art = load_policy_artifact(MODEL2_SHIPPED_POLICY, expected_sha256=MODEL2_V3_SHA256)

    representative_classes = [
        (
            "rep_01_point_plane_distance",
            "point_plane_distance",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 3a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
            {"max_plans": 3},
        ),
        (
            "rep_02_line_plane_angle",
            "line_plane_angle",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với mặt phẳng (ABC) và SA = a. Tính tan góc giữa đường thẳng SC và mặt phẳng (ABC).",
            {"max_plans": 3},
        ),
        (
            "rep_03_dihedral_angle",
            "dihedral_angle",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng (ABCD) và SA = a. Tính cos góc giữa hai mặt phẳng (SBC) và (ABCD).",
            {"max_plans": 3},
        ),
        (
            "rep_04_skew_line_distance",
            "skew_line_distance",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng (ABCD) và SA = a. Tính khoảng cách giữa hai đường thẳng SA và BC.",
            {"max_plans": 3},
        ),
        (
            "rep_05_auxiliary_transfer",
            "auxiliary_construction",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Gọi M là trung điểm của cạnh SC. Tính khoảng cách từ điểm M đến mặt phẳng (ABCD).",
            {"max_plans": 3},
        ),
        (
            "rep_06_multi_goal",
            "multi_goal",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính thể tích khối chóp S.ABCD và tính khoảng cách từ A đến mặt phẳng (SBC).",
            {"max_plans": 3},
        ),
        (
            "rep_07_multi_plan",
            "multi_plan",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng (ABCD) và SA = a. Tính khoảng cách từ điểm D đến mặt phẳng (SBC).",
            {"max_plans": 3},
        ),
    ]

    rep_traces = [
        _run_trace(cid, cat, prob, advisor_mode="off", **kw)
        for cid, cat, prob, kw in representative_classes
    ]

    # 6 goal-sensitivity / ablation pairs
    p1_a = _run_trace(
        "P1_goal_distance",
        "pair_same_solid_diff_goal",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
    )
    p1_b = _run_trace(
        "P1_goal_dihedral",
        "pair_same_solid_diff_goal",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính cos góc giữa hai mặt phẳng (SBC) và (ABCD).",
    )

    p2_a = _run_trace(
        "P2_solid_square_pyramid",
        "pair_same_goal_diff_solid",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
    )
    p2_b = _run_trace(
        "P2_solid_right_triangle_pyramid",
        "pair_same_goal_diff_solid",
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 2a, SA vuông góc với mặt phẳng (ABC) và SA = 2a. Tính khoảng cách từ A đến mặt phẳng (SBC).",
    )

    p3_a = _run_trace(
        "P3_vertices_SABCD",
        "pair_renamed_vertices",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 3a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
    )
    p3_b = _run_trace(
        "P3_vertices_SMNPQ",
        "pair_renamed_vertices",
        "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 2a, SM vuông góc với mặt phẳng (MNPQ) và SM = 3a. Tính khoảng cách từ điểm M đến mặt phẳng (SNP).",
    )

    p4_a = _run_trace(
        "P4_scale_1a",
        "pair_scaled_dimensions",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng (ABCD) và SA = a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
    )
    p4_b = _run_trace(
        "P4_scale_2a",
        "pair_scaled_dimensions",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
    )

    p5_a = _run_trace(
        "P5_direct_foot_A",
        "pair_direct_vs_auxiliary",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm A đến mặt phẳng (SBC).",
    )
    p5_b = _run_trace(
        "P5_aux_transfer_D",
        "pair_direct_vs_auxiliary",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm D đến mặt phẳng (SBC).",
    )

    p6_a = _run_trace(
        "P6_M0_off",
        "pair_m0_vs_model2",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm D đến mặt phẳng (SBC).",
        advisor_mode="off",
    )
    p6_b = _run_trace(
        "P6_Model2_v3_s1",
        "pair_m0_vs_model2",
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với mặt phẳng (ABCD) và SA = 2a. Tính khoảng cách từ điểm D đến mặt phẳng (SBC).",
        advisor_mode="trained_policy",
    )

    payload = {
        "schema": "axo-construction-execution-traces/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "policy_schema_introspection": {
            "feature_dim": FEATURE_DIM,
            "feature_names": list(FEATURE_NAMES),
            "operator_count": len(OPERATOR_IDS),
            "operator_ids": list(OPERATOR_IDS),
            "op_categories": list(OP_CATEGORIES),
            "goal_kinds": list(GOAL_KINDS),
            "witness_relations": list(WITNESS_RELATIONS),
            "operator_contract_hash": operator_contract_hash(),
            "policy_guide_version": POLICY_GUIDE_VERSION,
            "shipped_model2_v3_s1": {
                "model_id": m2_art.model_id,
                "architecture": m2_art.artifact.get("architecture"),
                "sha256": m2_art.file_sha256,
                "operator_contract": m2_art.artifact.get("operator_contract"),
                "feature_dim": len(m2_art.artifact.get("feature_names") or ()),
            },
        },
        "representative_classes": rep_traces,
        "goal_sensitivity_pairs": {
            "P1_same_solid_diff_goal": {"A": p1_a, "B": p1_b, "lineages_differ": p1_a["best_plan"]["operator_lineage"] != p1_b["best_plan"]["operator_lineage"]},
            "P2_same_goal_diff_solid": {"A": p2_a, "B": p2_b, "lineages_differ": p2_a["best_plan"]["operator_lineage"] != p2_b["best_plan"]["operator_lineage"] or p2_a["best_plan"]["presentation_steps"] != p2_b["best_plan"]["presentation_steps"]},
            "P3_renamed_vertices": {"A": p3_a, "B": p3_b, "identical_answer": p3_a["best_plan"]["answer"] == p3_b["best_plan"]["answer"]},
            "P4_scaled_dimensions": {"A": p4_a, "B": p4_b, "answers": [p4_a["best_plan"]["answer"], p4_b["best_plan"]["answer"]]},
            "P5_direct_vs_auxiliary": {"A": p5_a, "B": p5_b, "lineages_differ": p5_a["best_plan"]["operator_lineage"] != p5_b["best_plan"]["operator_lineage"]},
            "P6_m0_vs_model2_ranking": {
                "M0": p6_a,
                "Model2_v3_s1": p6_b,
                "identical_verified_answer": p6_a["best_plan"]["answer"] == p6_b["best_plan"]["answer"],
                "m0_expanded": p6_a["telemetry"].get("expanded_states"),
                "m2_expanded": p6_b["telemetry"].get("expanded_states"),
                "m2_telemetry": p6_b["telemetry"].get("model2_policy"),
            },
        },
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"TRACES_OK classes={len(rep_traces)} pairs=6 feature_dim={FEATURE_DIM} out={out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
