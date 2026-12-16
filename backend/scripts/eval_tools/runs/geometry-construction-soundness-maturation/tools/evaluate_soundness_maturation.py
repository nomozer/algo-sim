# -*- coding: utf-8 -*-
"""Unified Session 2 Soundness Audit, Goal-Directed Evidence, 4-Arm Ablation & 96-Case Benchmark Harness (`ALLOW_LIVE_AI=0`)."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "geometry-construction-soundness-maturation"
REPO_ROOT = Path(__file__).resolve().parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.function_route import run_fact_route  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction.answer_equivalence import EQUIVALENT, NOT_EQUIVALENT, compare_answers  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.integration import verified_construction_for_served_result  # noqa: E402
from app.simulation.construction.model2_advisor import DeterministicStrategyAdvisor, PedagogicalFeatureRankerAdvisor  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.policy import (  # noqa: E402
    ExperienceLog,
    FEATURE_DIM,
    GOAL_KINDS,
    OPERATOR_IDS,
    SEARCH_ENGINES,
    WITNESS_RELATIONS,
)
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402

WAVE1_EVAL_PATH = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "geometry-capability-expansion" / "tools" / "evaluate_geometry_expansion.py"
spec = importlib.util.spec_from_file_location("wave1_eval", str(WAVE1_EVAL_PATH))
assert spec and spec.loader
wave1_eval = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wave1_eval)
WAVE1_CASES: list[dict[str, Any]] = list(wave1_eval.CASES)


def _solve_linear_3x3_fraction(A: list[list[Fraction]], b: list[Fraction]) -> tuple[Fraction, Fraction, Fraction]:
    """Exact Gaussian elimination over Q (Fraction) independent of the geometry kernel."""
    mat = [[A[i][j] for j in range(3)] + [b[i]] for i in range(3)]
    for col in range(3):
        piv = next((r for r in range(col, 3) if mat[r][col] != 0), None)
        assert piv is not None, "Singular 3x3 linear system"
        mat[col], mat[piv] = mat[piv], mat[col]
        div = mat[col][col]
        for j in range(col, 4):
            mat[col][j] /= div
        for r in range(3):
            if r != col and mat[r][col] != 0:
                fac = mat[r][col]
                for j in range(col, 4):
                    mat[r][j] -= fac * mat[col][j]
    return mat[0][3], mat[1][3], mat[2][3]


def independent_gram_circumsphere_for_frame(frame: Any, vertex_ids: list[str]) -> dict[str, Any]:
    """Solve circumsphere directly in metric G via 3x3 linear system centered at v0."""
    G = frame.chart_metric.g
    objs = frame.points
    pts = [[objs[v].x, objs[v].y, objs[v].z] for v in vertex_ids]
    v0 = pts[0]
    rel = [[pts[k][j] - v0[j] for j in range(3)] for k in range(1, 4)]

    def g_dot(u: list[Fraction], w: list[Fraction]) -> Fraction:
        return sum(u[i] * G[i][j] * w[j] for i in range(3) for j in range(3))

    A = [[Fraction(2) * sum(rel[r][i] * G[i][c] for i in range(3)) for c in range(3)] for r in range(3)]
    rhs = [g_dot(rel[r], rel[r]) for r in range(3)]
    dx, dy, dz = _solve_linear_3x3_fraction(A, rhs)
    center = [v0[0] + dx, v0[1] + dy, v0[2] + dz]
    radii_sq = [g_dot([p[j] - center[j] for j in range(3)], [p[j] - center[j] for j in range(3)]) for p in pts]
    equidistant = len(set(radii_sq)) == 1 and radii_sq[0] > 0
    return {
        "center": [str(x) for x in center],
        "radius_sq": str(radii_sq[0]),
        "all_vertices_equidistant": equidistant,
        "surface_coef_pi": str(Fraction(4) * radii_sq[0]),
    }


def _check_expected_answer(answer: str | None, case: dict[str, Any]) -> bool:
    if answer is None:
        return False
    if "expected" in case:
        return answer == case["expected"]
    if "expected_prefix" in case:
        return answer.startswith(case["expected_prefix"])
    return True


def _run_case_complete(
    case: dict[str, Any],
    *,
    planner: DynamicConstructionPlanner,
    budget: SearchBudget,
    advisor: Any | None = None,
    experience: ExperienceLog | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    cid = case["id"]
    text = case["text"]
    expect_refused = bool(case.get("expect_refused", False))

    parsed = parse_geometry_problem_locally(text)
    hyb_status = None
    hyb_answer = None
    hyb_calls: list[Any] = []
    hyb_exact: dict[str, Any] = {}
    prod_route_verified = False

    if parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None:
        tf = bridge_v2(parsed.payload)
        hyb = run_fact_route(text, tf)
        hyb_status = hyb.status
        hyb_calls = hyb.calls
        hyb_exact = dict(hyb.answer_exact or {})
        hyb_answer = hyb.answers.get("q1")
        if hyb.status == "SERVED":
            vc = verified_construction_for_served_result(
                raw_facts_payload=parsed.payload,
                problem_text=text,
                authority=hyb,
                case_id=cid,
                max_plans=int(case.get("max_plans", 2)),
                mode="experimental",
            )
            prod_route_verified = bool(
                vc.get("status") == "ATTACHED"
                and (vc.get("dynamic_construction") or {}).get("answer_agreement") == EQUIVALENT
            )

    if parsed.status != LOCAL_PARSE_COMPLETE or parsed.payload is None:
        return {
            "id": cid,
            "split": case.get("split", "historical"),
            "category": case.get("category") or case.get("slice", "unknown"),
            "expect_refused": expect_refused,
            "hybrid_served": False,
            "dynamic_goal_verified": False,
            "answer_equivalent": False,
            "dynamic_only_verified": False,
            "safe_refusal": True,
            "invalid_precondition": False,
            "search_budget_exhausted": False,
            "unsupported": parsed.status != LOCAL_PARSE_COMPLETE,
            "product_route_verified": False,
            "dynamic_status": "PARSE_FAILED",
            "parse_status": parsed.status,
            "failure_code": parsed.reason_code,
            "plan_count": 0,
            "expanded_states": 0,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "passed": expect_refused,
        }

    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
    if not br.accepted or br.frame is None:
        return {
            "id": cid,
            "split": case.get("split", "historical"),
            "category": case.get("category") or case.get("slice", "unknown"),
            "expect_refused": expect_refused,
            "hybrid_served": hyb_status == "SERVED",
            "hybrid_status": hyb_status,
            "dynamic_goal_verified": False,
            "answer_equivalent": False,
            "dynamic_only_verified": False,
            "safe_refusal": True,
            "invalid_precondition": True,
            "search_budget_exhausted": False,
            "unsupported": "UNSUPPORTED" in str(br.source_gate_code or ""),
            "product_route_verified": False,
            "dynamic_status": f"BRIDGE_REFUSED:{br.source_gate_code}",
            "failure_code": br.source_gate_code,
            "plan_count": 0,
            "expanded_states": 0,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "passed": expect_refused,
        }

    case_budget = SearchBudget(
        max_depth=budget.max_depth,
        max_expanded_states=budget.max_expanded_states,
        max_graph_nodes=budget.max_graph_nodes,
        max_candidate_operators=budget.max_candidate_operators,
        max_wall_clock_ms=budget.max_wall_clock_ms,
        max_memory_mb=budget.max_memory_mb,
        max_plans=int(case.get("max_plans", budget.max_plans)),
        resource_guard=budget.resource_guard,
        max_frontier_states=budget.max_frontier_states,
        max_state_objects=budget.max_state_objects,
        max_coordinate_bits=budget.max_coordinate_bits,
        reuse_operator_results=budget.reuse_operator_results,
        skip_duplicate_plan_verification=budget.skip_duplicate_plan_verification,
        prune_redundant_root_actions=budget.prune_redundant_root_actions,
        enable_phase_profiling=budget.enable_phase_profiling,
    )
    dyn = planner.plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=case_budget,
        advisor=advisor,
        experience=experience if not expect_refused else None,
    )
    tel = dyn.telemetry
    if dyn.status != "GOAL_VERIFIED" or dyn.best_plan is None:
        is_inv = dyn.status in ("CONTRADICTORY_CONSTRAINTS", "DEGENERATE_CONSTRUCTION", "MISSING_PRECONDITION", "VERIFICATION_FAILED")
        is_unsup = dyn.status == "UNSUPPORTED_OPERATOR"
        is_bud = dyn.status in ("NO_PLAN_FOUND_WITHIN_BUDGET", "SEARCH_RESOURCE_LIMIT", "SEARCH_TIMEOUT")
        return {
            "id": cid,
            "split": case.get("split", "historical"),
            "category": case.get("category") or case.get("slice", "unknown"),
            "expect_refused": expect_refused,
            "hybrid_served": hyb_status == "SERVED",
            "hybrid_status": hyb_status,
            "dynamic_goal_verified": False,
            "answer_equivalent": False,
            "dynamic_only_verified": False,
            "safe_refusal": True,
            "invalid_precondition": is_inv,
            "search_budget_exhausted": is_bud,
            "unsupported": is_unsup,
            "product_route_verified": False,
            "dynamic_status": dyn.status,
            "failure_code": dyn.failure_code,
            "failure_detail": dyn.failure_detail,
            "plan_count": 0,
            "expanded_states": tel.get("expanded_states", 0),
            "candidate_ops": tel.get("candidate_operators_evaluated", 0),
            "phase_profile": tel.get("phase_profile"),
            "search_ms": tel.get("search_ms", 0.0),
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "passed": expect_refused,
        }

    bp = dyn.best_plan
    rep = verify_full_proof_and_scene(bp.proof_graph, br.frame.chart_metric, strict_node_replay=True)
    bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
    scene_ok = bool(bundle["multiplan_validation"]["valid"])

    eq_verdict = None
    if hyb_status == "SERVED":
        pg_goals = [
            {"goal_kind": gs.goal_kind, "operands": gs.operands, "exact": bp.answers_exact[f"q{i + 1}"]}
            for i, gs in enumerate(br.goal_specs)
        ]
        eq = compare_answers(hybrid_calls=hyb_calls, hybrid_exact=hyb_exact, planner_goals=pg_goals)
        eq_verdict = eq["verdict"]

    ans_equiv = eq_verdict == EQUIVALENT
    dyn_only = bool(hyb_status != "SERVED" and rep.passed and scene_ok)
    exp_ok = _check_expected_answer(bp.answer, case)
    if expect_refused:
        passed = False  # negative case should NEVER reach GOAL_VERIFIED!
    else:
        eq_or_dyn = ans_equiv or (bool(case.get("hybrid_optional")) and dyn_only)
        passed = bool(rep.passed and scene_ok and exp_ok and eq_or_dyn)

    return {
        "id": cid,
        "split": case.get("split", "historical"),
        "category": case.get("category") or case.get("slice", "unknown"),
        "goal_kind": br.goal_specs[0].goal_kind if br.goal_specs else None,
        "expect_refused": expect_refused,
        "hybrid_served": hyb_status == "SERVED",
        "hybrid_status": hyb_status,
        "hybrid_answer": hyb_answer,
        "dynamic_goal_verified": True,
        "answer_equivalent": ans_equiv,
        "dynamic_only_verified": dyn_only,
        "safe_refusal": False,
        "invalid_precondition": False,
        "search_budget_exhausted": False,
        "unsupported": False,
        "product_route_verified": prod_route_verified,
        "dynamic_status": dyn.status,
        "dynamic_answer": bp.answer,
        "plan_count": len(dyn.plans),
        "plan_answers": [p.answer for p in dyn.plans],
        "plan_lineages": [list(p.operator_lineage) for p in dyn.plans],
        "operators_used": [n.producing_operation_id for n in bp.proof_graph.nodes if n.producing_operation_id],
        "l0_l4_passed": rep.passed,
        "scene3d_valid": scene_ok,
        "answer_equivalence_verdict": eq_verdict or ("DYNAMIC_ONLY" if dyn_only else "NOT_COMPARABLE"),
        "expanded_states": tel.get("expanded_states", 0),
        "candidate_ops": tel.get("candidate_operators_evaluated", 0),
        "phase_profile": tel.get("phase_profile"),
        "search_ms": tel.get("search_ms", 0.0),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "passed": passed,
    }


def _build_dev_and_eval_cases() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    dev_cases: list[dict[str, Any]] = [
        # Cat 1: Polyhedra & Distances (4)
        {"id": "DEV-01", "split": "dev_calibration_30", "category": "polyhedra_distances", "expected": "a√2/2", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ A đến mặt phẳng (SCD)."},
        {"id": "DEV-02", "split": "dev_calibration_30", "category": "polyhedra_distances", "expected": "2a√5/5", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ A đến mặt phẳng (SCD)."},
        {"id": "DEV-03", "split": "dev_calibration_30", "category": "polyhedra_distances", "expected": "4a/3", "max_plans": 2,
         "text": "Cho tứ diện vuông OABC có OA = 2a, OB = 2a, OC = 4a. Tính khoảng cách từ O đến mặt phẳng (ABC)."},
        {"id": "DEV-04", "split": "dev_calibration_30", "category": "polyhedra_distances", "expected": "2a√5/5", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = 2a. Gọi H là hình chiếu vuông góc của A lên SD. Tính độ dài AH."},

        # Cat 2: Triangle Centers & Special Lines (3)
        {"id": "DEV-05", "split": "dev_calibration_30", "category": "triangle_centers", "expected": "a√2/6", "max_plans": 2,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ trọng tâm của tam giác ABC đến mặt phẳng (SBC)."},
        {"id": "DEV-06", "split": "dev_calibration_30", "category": "triangle_centers", "expected": "a/3", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ trực tâm của tam giác SBD đến mặt phẳng (ABCD)."},
        {"id": "DEV-07", "split": "dev_calibration_30", "category": "triangle_centers", "expected": "a√2/4", "max_plans": 2,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ tâm đường tròn ngoại tiếp tam giác ABC đến mặt phẳng (SBC)."},

        # Cat 3: Solid Volume (3)
        {"id": "DEV-08", "split": "dev_calibration_30", "category": "solid_volume", "expected": "4a³/3", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = a. Tính thể tích khối chóp S.ABCD."},
        {"id": "DEV-09", "split": "dev_calibration_30", "category": "solid_volume", "expected": "a³/2", "max_plans": 1,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 3a, SA vuông góc với đáy và SA = a. Tính thể tích khối chóp S.ABC."},
        {"id": "DEV-10", "split": "dev_calibration_30", "category": "solid_volume", "expected": "18a³", "max_plans": 1,
         "text": "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a, AA' = 3a. Tính thể tích khối lăng trụ ABC.A'B'C'."},

        # Cat 4: Dynamic Cross Sections (3)
        {"id": "DEV-11", "split": "dev_calibration_30", "category": "dynamic_sections", "expected_prefix": "section:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SB. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SC. Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."},
        {"id": "DEV-12", "split": "dev_calibration_30", "category": "dynamic_sections", "expected_prefix": "section:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của BC. Dựng thiết diện của hình chóp cắt bởi mặt phẳng đi qua M và vuông góc với BC."},
        {"id": "DEV-13", "split": "dev_calibration_30", "category": "dynamic_sections", "expected": "9a²/4", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA, N là trung điểm của SB, P là trung điểm của SC. Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (MNP)."},

        # Cat 5: Plane Intersections (2)
        {"id": "DEV-14", "split": "dev_calibration_30", "category": "plane_intersections", "expected_prefix": "intersection_line:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và B, AB = a, BC = a, AD = 2a, SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAD) và (SBC)."},
        {"id": "DEV-15", "split": "dev_calibration_30", "category": "plane_intersections", "expected_prefix": "intersection_line:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAC) và (SBD)."},

        # Cat 6: Parallel-Plane & Skew Distances (4)
        {"id": "DEV-16", "split": "dev_calibration_30", "category": "parallel_skew_distances", "expected": "2a", "max_plans": 2,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (A'B'C')."},
        {"id": "DEV-17", "split": "dev_calibration_30", "category": "parallel_skew_distances", "expected": "a√3", "max_plans": 3,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 3a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C)."},
        {"id": "DEV-18", "split": "dev_calibration_30", "category": "parallel_skew_distances", "expected": "a√2", "max_plans": 3,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 4a. Tính khoảng cách giữa hai đường thẳng SA và BD."},
        {"id": "DEV-19", "split": "dev_calibration_30", "category": "parallel_skew_distances", "expected": "2a√5/5", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai đường thẳng AB và SD."},

        # Cat 7: Angles & Dihedral (3)
        {"id": "DEV-20", "split": "dev_calibration_30", "category": "angles_dihedral", "expected": "45°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a√2. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."},
        {"id": "DEV-21", "split": "dev_calibration_30", "category": "angles_dihedral", "expected": "30°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a√3, SA vuông góc với đáy và SA = a. Tính góc nhị diện [S, BC, A]."},
        {"id": "DEV-22", "split": "dev_calibration_30", "category": "angles_dihedral", "expected": "90°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính góc giữa hai đường thẳng SA và BC."},

        # Cat 8: Circumscribed Spheres (3)
        {"id": "DEV-23", "split": "dev_calibration_30", "category": "circumscribed_spheres", "expected": "a√11/2", "max_plans": 2, "hybrid_optional": True,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√2, SA vuông góc với đáy và SA = 2a√2. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."},
        {"id": "DEV-24", "split": "dev_calibration_30", "category": "circumscribed_spheres", "expected": "36πa²", "max_plans": 2, "hybrid_optional": True,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 2a, AD = 4a, SA vuông góc với đáy và SA = 4a. Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABCD."},

        # Cat 9: Precondition Refusals & Out-of-Scope (6 negatives)
        {"id": "DEV-25", "split": "dev_calibration_30", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai mặt phẳng (SAB) và (SCD)."},
        {"id": "DEV-26", "split": "dev_calibration_30", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (BCD)."},
        {"id": "DEV-27", "split": "dev_calibration_30", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tìm giao tuyến của (ABC) và (A'B'C')."},
        {"id": "DEV-28", "split": "dev_calibration_30", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 2a, góc BAD = 60°, SA vuông góc với đáy và SA = 2a. Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABCD."},
        {"id": "DEV-29", "split": "dev_calibration_30", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 0. Tính thể tích khối chóp S.ABCD."},
        {"id": "DEV-30", "split": "dev_calibration_30", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho khối nón xiên có đường sinh l = 5a và thiết diện qua đỉnh nghiêng 30 độ so với đáy. Tính diện tích xung quanh khối nón xiên."},
    ]

    eval_cases: list[dict[str, Any]] = [
        # Cat 1: Polyhedra & Distances (5)
        {"id": "EV-01", "split": "internal_evaluation_40", "category": "polyhedra_distances", "expected": "3a√2/2", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với đáy và SA = 3a. Tính khoảng cách từ A đến mặt phẳng (SCD)."},
        {"id": "EV-02", "split": "internal_evaluation_40", "category": "polyhedra_distances", "expected": "2a√3/3", "max_plans": 2,
         "text": "Cho tứ diện vuông OABC có OA = 2a, OB = 2a, OC = 2a. Tính khoảng cách từ O đến mặt phẳng (ABC)."},
        {"id": "EV-03", "split": "internal_evaluation_40", "category": "polyhedra_distances", "expected": "2a√6/3", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 2a, AD = 4a, SA vuông góc với đáy và SA = 4a. Tính khoảng cách từ A đến mặt phẳng (SBD)."},
        {"id": "EV-04", "split": "internal_evaluation_40", "category": "polyhedra_distances", "expected": "3a/2", "max_plans": 2,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = 3a. Tính khoảng cách từ A đến mặt phẳng (SBC)."},
        {"id": "EV-05", "split": "internal_evaluation_40", "category": "polyhedra_distances", "expected": "2a√5/5", "max_plans": 2,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với đáy và SA = 2a. Gọi H là hình chiếu vuông góc của A lên SB. Tính độ dài AH."},

        # Cat 2: Triangle Centers (4)
        {"id": "EV-06", "split": "internal_evaluation_40", "category": "triangle_centers", "expected": "4a/3", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với đáy và SA = 4a. Tính khoảng cách từ trọng tâm của tam giác SBD đến mặt phẳng (ABCD)."},
        {"id": "EV-07", "split": "internal_evaluation_40", "category": "triangle_centers", "expected": "2a/3", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ trọng tâm của tam giác SAC đến mặt phẳng (ABCD)."},
        {"id": "EV-08", "split": "internal_evaluation_40", "category": "triangle_centers", "expected": "a√5/5", "max_plans": 2,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 2a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ tâm đường tròn ngoại tiếp tam giác ABC đến mặt phẳng (SBC)."},
        {"id": "EV-09", "split": "internal_evaluation_40", "category": "triangle_centers", "expected": "2a√21/21", "max_plans": 2,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ tâm đường tròn ngoại tiếp tam giác ABC đến mặt phẳng (SBC)."},

        # Cat 3: Solid Volume (4)
        {"id": "EV-10", "split": "internal_evaluation_40", "category": "solid_volume", "expected": "9a³", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với đáy và SA = 3a. Tính thể tích khối chóp S.ABCD."},
        {"id": "EV-11", "split": "internal_evaluation_40", "category": "solid_volume", "expected": "4a³√3", "max_plans": 1,
         "text": "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a, AA' = 4a. Tính thể tích khối lăng trụ ABC.A'B'C'."},
        {"id": "EV-12", "split": "internal_evaluation_40", "category": "solid_volume", "expected": "8a³", "max_plans": 1,
         "text": "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = a, AD = 2a, AA' = 4a. Tính thể tích khối hộp chữ nhật ABCD.A'B'C'D'."},
        {"id": "EV-13", "split": "internal_evaluation_40", "category": "solid_volume", "expected": "4a³/3", "max_plans": 1,
         "text": "Cho tứ diện vuông OABC có OA = 2a, OB = 2a, OC = 2a. Tính thể tích khối tứ diện OABC."},

        # Cat 4: Dynamic Cross Sections (4)
        {"id": "EV-14", "split": "internal_evaluation_40", "category": "dynamic_sections", "expected_prefix": "section:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với đáy và SA = 4a. Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."},
        {"id": "EV-15", "split": "internal_evaluation_40", "category": "dynamic_sections", "expected_prefix": "section:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của CD. Dựng thiết diện của hình chóp cắt bởi mặt phẳng đi qua M và vuông góc với CD."},
        {"id": "EV-16", "split": "internal_evaluation_40", "category": "dynamic_sections", "expected": "4a²", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với đáy và SA = 4a. Gọi M là trung điểm của SA, N là trung điểm của SB, P là trung điểm của SC. Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (MNP)."},
        {"id": "EV-17", "split": "internal_evaluation_40", "category": "dynamic_sections", "expected": "4a²", "max_plans": 1,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Gọi M là trung điểm của AA', N là trung điểm của BB', P là trung điểm của CC'. Tính diện tích thiết diện của hình lập phương ABCD.A'B'C'D' cắt bởi (MNP)."},

        # Cat 5: Plane Intersections (3)
        {"id": "EV-18", "split": "internal_evaluation_40", "category": "plane_intersections", "expected_prefix": "intersection_line:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 3a, CD = a, AD = 2a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAB) và (SCD)."},
        {"id": "EV-19", "split": "internal_evaluation_40", "category": "plane_intersections", "expected_prefix": "intersection_line:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 2a, AD = 3a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAB) và (SCD)."},
        {"id": "EV-20", "split": "internal_evaluation_40", "category": "plane_intersections", "expected_prefix": "intersection_line:", "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình chữ nhật, AB = 2a, AD = 4a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAD) và (SBC)."},

        # Cat 6: Parallel-Plane & Skew Distances (4)
        {"id": "EV-21", "split": "internal_evaluation_40", "category": "parallel_skew_distances", "expected": "4a", "max_plans": 2,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 4a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (A'B'C')."},
        {"id": "EV-22", "split": "internal_evaluation_40", "category": "parallel_skew_distances", "expected": "4a√3/3", "max_plans": 3,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 4a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C)."},
        {"id": "EV-23", "split": "internal_evaluation_40", "category": "parallel_skew_distances", "expected": "3a√2/2", "max_plans": 3,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với đáy và SA = 3a. Tính khoảng cách giữa hai đường thẳng SA và BD."},
        {"id": "EV-24", "split": "internal_evaluation_40", "category": "parallel_skew_distances", "expected": "2a", "max_plans": 2,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 2a. Tính khoảng cách giữa hai đường thẳng AA' và BC."},

        # Cat 7: Angles & Dihedral (4)
        {"id": "EV-25", "split": "internal_evaluation_40", "category": "angles_dihedral", "expected": "60°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a√6. Tính góc giữa đường thẳng SC và mặt phẳng (ABCD)."},
        {"id": "EV-26", "split": "internal_evaluation_40", "category": "angles_dihedral", "expected": "60°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a√3. Tính góc nhị diện [S, BC, A]."},
        {"id": "EV-27", "split": "internal_evaluation_40", "category": "angles_dihedral", "expected": "45°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với đáy và SA = 3a. Tính góc giữa hai mặt phẳng (SCD) và (ABCD)."},
        {"id": "EV-28", "split": "internal_evaluation_40", "category": "angles_dihedral", "expected": "90°", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính góc giữa hai đường thẳng SA và CD."},

        # Cat 8: Circumscribed Spheres (4)
        {"id": "EV-29", "split": "internal_evaluation_40", "category": "circumscribed_spheres", "expected": "13a/2", "max_plans": 3,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3a, BC = 4a, SA vuông góc với đáy và SA = 12a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."},
        {"id": "EV-30", "split": "internal_evaluation_40", "category": "circumscribed_spheres", "expected": "32πa³√3", "max_plans": 2,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với đáy và SA = 4a. Tính thể tích khối cầu ngoại tiếp hình chóp S.ABCD."},
        {"id": "EV-31", "split": "internal_evaluation_40", "category": "circumscribed_spheres", "expected": "9πa²", "max_plans": 2, "hybrid_optional": True,
         "text": "Cho tứ diện vuông OABC có OA = 2a, OB = 2a, OC = a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC."},
        {"id": "EV-32", "split": "internal_evaluation_40", "category": "circumscribed_spheres", "expected": "a√21/3", "max_plans": 3, "hybrid_optional": True,
         "text": "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2a, AA' = 2a. Tính bán kính mặt cầu ngoại tiếp hình lăng trụ ABC.A'B'C'."},

        # Cat 9: Precondition Refusals, Degenerate, Contradictory & Out-of-Scope (8 negatives)
        {"id": "EV-33", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách giữa hai mặt phẳng (SAD) và (ABCD)."},
        {"id": "EV-34", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tìm giao tuyến của (SAC) và (SAC)."},
        {"id": "EV-35", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = 2a, BC = 5a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ A đến (SBC)."},
        {"id": "EV-36", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 3a, góc BAD = 60°, SA vuông góc với đáy và SA = 3a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."},
        {"id": "EV-37", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 0a, SA vuông góc với đáy và SA = a. Tính thể tích khối chóp S.ABCD."},
        {"id": "EV-38", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 3a, SA vuông góc với đáy. Tính thể tích khối chóp S.ABCD."},
        {"id": "EV-39", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh 3a. Tìm giao tuyến của (ABD) và (A'B'D')."},
        {"id": "EV-40", "split": "internal_evaluation_40", "category": "refusals_invalid", "expect_refused": True, "max_plans": 1,
         "text": "Cho khối elipxoit ba trục a, b, c. Tính thể tích khối elipxoit đó."},
    ]
    return dev_cases, eval_cases


def _run_soundness_checks(planner: DynamicConstructionPlanner) -> dict[str, Any]:
    """Phase B & C: Precondition refusals (§5.1), Independent Gram Oracle (§5.2), Derived-Plane Equivalence (§5.3), Primitive Reuse (§6)."""
    # §5.2 Independent rational Gram linear system checks
    gram_checks: list[dict[str, Any]] = []
    for cid in ("S4-06", "S4-07"):
        c = next(x for x in WAVE1_CASES if x["id"] == cid)
        p = parse_geometry_problem_locally(c["text"])
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=c["text"], raw_facts_payload=p.payload)
        assert br.frame is not None
        oracle = independent_gram_circumsphere_for_frame(br.frame, ["O", "A", "B", "C"])
        dyn = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=SearchBudget(max_plans=2, **SEARCH_ENGINES["optimized-s2"]))
        tf = bridge_v2(p.payload)
        hyb = run_fact_route(c["text"], tf)
        gram_checks.append({
            "case_id": cid,
            "chart_metric": [[str(x) for x in r] for r in br.frame.chart_metric.g],
            "independent_gram_oracle": oracle,
            "dynamic_status": dyn.status,
            "dynamic_answer": dyn.best_plan.answer if dyn.best_plan else None,
            "expected_answer": c["expected"],
            "hybrid_status": hyb.status,
            "blocked_on_product_route": hyb.status != "SERVED",
            "passed": bool(oracle["all_vertices_equidistant"] and oracle["radius_sq"] == "9/4" and dyn.best_plan and dyn.best_plan.answer == c["expected"] and hyb.status != "SERVED"),
        })

    # §5.3 Derived-plane equivalence & equal-area counterexample
    p_sec_text = next(x["text"] for x in WAVE1_CASES if x["id"] == "S2-02")
    parsed_sec = parse_geometry_problem_locally(p_sec_text)
    tf_sec = bridge_v2(parsed_sec.payload)
    hyb_sec = run_fact_route(p_sec_text, tf_sec)
    br_sec = bridge_verified_facts_to_construction_input(case_id="SEC-EQUIV", problem_text=p_sec_text, raw_facts_payload=parsed_sec.payload)
    dyn_sec = planner.plan(frame=br_sec.frame, goal_specs=br_sec.goal_specs, budget=SearchBudget(max_plans=1, **SEARCH_ENGINES["optimized-s2"]))
    eq_same = compare_answers(
        hybrid_calls=hyb_sec.calls,
        hybrid_exact=hyb_sec.answer_exact,
        planner_goals=[{"goal_kind": br_sec.goal_specs[0].goal_kind, "operands": br_sec.goal_specs[0].operands, "exact": dyn_sec.best_plan.answers_exact["q1"]}],
    )
    # Counterexample: alter derived plane point M -> B while keeping same goal_kind
    tampered_operands = {
        **br_sec.goal_specs[0].operands,
        "plane_provenance": {"kind": "parallel_two_lines", "point": "B", "directions": [["A", "B"], ["S", "D"]]},
    }
    eq_tampered = compare_answers(
        hybrid_calls=hyb_sec.calls,
        hybrid_exact=hyb_sec.answer_exact,
        planner_goals=[{"goal_kind": br_sec.goal_specs[0].goal_kind, "operands": tampered_operands, "exact": dyn_sec.best_plan.answers_exact["q1"]}],
    )

    # §6.3 Premise reuse check: right triangle S.ABC with explicit circumcenter O vs constructed O_base
    t_right = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."
    p_right = parse_geometry_problem_locally(t_right)
    br_right = bridge_verified_facts_to_construction_input(case_id="PRIM-REUSE-RIGHT", problem_text=t_right, raw_facts_payload=p_right.payload)
    dyn_right = planner.plan(frame=br_right.frame, goal_specs=br_right.goal_specs, budget=SearchBudget(max_plans=2, **SEARCH_ENGINES["optimized-s2"]))
    ops_right = [n.producing_operation_id for n in dyn_right.best_plan.proof_graph.nodes if n.producing_operation_id] if dyn_right.best_plan else []

    return {
        "schema_version": "session2-mathematical-soundness-audit/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "s5_2_independent_gram_circumsphere_checks": gram_checks,
        "s5_3_derived_plane_equivalence": {
            "matching_provenance_verdict": eq_same,
            "mismatched_provenance_counterexample_verdict": eq_tampered,
            "counterexample_rejected": eq_tampered.get("verdict") != EQUIVALENT,
        },
        "s6_2_primitive_circumsphere_example": {
            "case_id": "PRIM-REUSE-RIGHT",
            "dynamic_status": dyn_right.status,
            "plan_count": len(dyn_right.plans),
            "operators_in_best_plan": ops_right,
            "contains_primitive_chain": "op.triangle_circumcenter" in ops_right and "op.intersect_line_plane" in ops_right,
        },
    }


def main() -> None:
    os.makedirs(RUN_DIR, exist_ok=True)
    dev_cases, eval_cases = _build_dev_and_eval_cases()
    hist_cases = [{**c, "split": "historical_regression_26", "category": c["slice"]} for c in WAVE1_CASES]
    all_96 = [*hist_cases, *dev_cases, *eval_cases]
    assert len(hist_cases) == 26 and len(dev_cases) == 30 and len(eval_cases) == 40 and len(all_96) == 96

    planner = DynamicConstructionPlanner(mode="v2")

    # 1. Phase A & 96-case Benchmark on optimized-s2
    s2_budget = SearchBudget(**SEARCH_ENGINES["optimized-s2"], enable_phase_profiling=True)
    exp_log = ExperienceLog(max_expansions=10000)
    bench_results = [_run_case_complete(c, planner=planner, budget=s2_budget, experience=exp_log) for c in all_96]

    hist_results = [r for r in bench_results if r["split"] == "historical_regression_26"]
    dev_results = [r for r in bench_results if r["split"] == "dev_calibration_30"]
    eval_results = [r for r in bench_results if r["split"] == "internal_evaluation_40"]

    def _split_metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
        pos = [r for r in rows if not r["expect_refused"]]
        neg = [r for r in rows if r["expect_refused"]]
        return {
            "total": len(rows),
            "passed": sum(1 for r in rows if r["passed"]),
            "positive_total": len(pos),
            "positive_verified_and_correct": sum(1 for r in pos if r["passed"]),
            "false_refusal": sum(1 for r in pos if not r["dynamic_goal_verified"]),
            "negative_total": len(neg),
            "true_refusal": sum(1 for r in neg if r["safe_refusal"]),
            "false_accept": sum(1 for r in neg if r["dynamic_goal_verified"]),
            "status_dimensions": {
                "HYBRID_SERVED": sum(1 for r in rows if r.get("hybrid_served")),
                "DYNAMIC_GOAL_VERIFIED": sum(1 for r in rows if r.get("dynamic_goal_verified")),
                "ANSWER_EQUIVALENT": sum(1 for r in rows if r.get("answer_equivalent")),
                "DYNAMIC_ONLY_VERIFIED": sum(1 for r in rows if r.get("dynamic_only_verified")),
                "SAFE_REFUSAL": sum(1 for r in rows if r.get("safe_refusal")),
                "INVALID_PRECONDITION": sum(1 for r in rows if r.get("invalid_precondition")),
                "SEARCH_BUDGET_EXHAUSTED": sum(1 for r in rows if r.get("search_budget_exhausted")),
                "UNSUPPORTED": sum(1 for r in rows if r.get("unsupported")),
                "PRODUCT_ROUTE_VERIFIED": sum(1 for r in rows if r.get("product_route_verified")),
            },
        }

    contract_comp = verify_operator_contract_compliance()
    deferred_ops = [op_id for op_id, sp in sorted(OPERATOR_SPECS.items()) if sp.unification_decision == "DEFER_PROPOSE_REGISTRY_ADDITION"]
    acceptance_report = {
        "schema_version": "session2-expanded-geometry-acceptance/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "benchmark_provenance": "AUTHOR_CONSTRUCTED_INTERNAL_NON_BLIND",
        "independent_h1_validation": "NOT_MEASURED",
        "full_t3_status": "FULL_T3_BLOCKED_PENDING_COORDINATED_INTEGRATION",
        "operator_inventory": {
            "operators_count": len(OPERATOR_SPECS),
            "goal_kinds_count": len(GOAL_KINDS),
            "supported_goal_kinds_enum_count": len(SUPPORTED_GOAL_KINDS),
            "solved_goal_kinds_count": len(SUPPORTED_GOAL_KINDS - {"unsupported_goal"}),
            "excluded_meta_goal_kind": "unsupported_goal",
            "witness_relations_count": len(WITNESS_RELATIONS),
            "feature_dim": FEATURE_DIM,
            "deferred_propose_registry_addition_count": len(deferred_ops),
            "deferred_propose_registry_addition_operators": deferred_ops,
            "contract_compliance": contract_comp,
        },
        "summary": _split_metrics(bench_results),
        "splits": {
            "historical_regression_26": _split_metrics(hist_results),
            "dev_calibration_30": _split_metrics(dev_results),
            "internal_evaluation_40": _split_metrics(eval_results),
        },
        "cases": bench_results,
    }
    (RUN_DIR / "EXPANDED_GEOMETRY_ACCEPTANCE.json").write_text(json.dumps(acceptance_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 2. Soundness Audit & Goal-Directed Planning Evidence
    soundness = _run_soundness_checks(planner)
    soundness["s5_1_precondition_soundness_cases"] = [r for r in bench_results if r["expect_refused"]]
    (RUN_DIR / "MATHEMATICAL_SOUNDNESS_AUDIT.json").write_text(json.dumps(soundness, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    s304 = next((r for r in hist_results if r["id"] == "S3-04"), {})
    s305 = next((r for r in hist_results if r["id"] == "S3-05"), {})
    gd_evidence = {
        "schema_version": "session2-goal-directed-planning-evidence/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "primitive_circumsphere_cases": [
            {
                "id": r["id"],
                "dynamic_status": r["dynamic_status"],
                "plan_count": r.get("plan_count", 0),
                "expanded_states": r.get("expanded_states", 0),
                "operators_used": r.get("operators_used", []),
                "plan_lineages": r.get("plan_lineages", []),
            }
            for r in hist_results
            if r["id"].startswith("S4-") and not r["expect_refused"]
        ],
        "trace_reconciliation_73_vs_75": {
            "historical_gap": "S3-04 and S3-05 each emitted 1 depth-3 dihedral candidate whose witness_keys omitted src_pk, causing UNVERIFIED_CONSTRUCTION at L3 replay (73/75 verified in Wave 1).",
            "fix": "operators.py angle_plane_plane fallback now requires point_on_plane and appends src_pk to witness_keys.",
            "S3-04_plans_now": s304.get("plan_count", 0),
            "S3-05_plans_now": s305.get("plan_count", 0),
        },
    }
    (RUN_DIR / "GOAL_DIRECTED_PLANNING_EVIDENCE.json").write_text(json.dumps(gd_evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 3. Phase D: 4-Arm Ablation on the 26 Historical Cases
    arms = [
        ("arm_baseline_legacy", SearchBudget(enable_phase_profiling=True), None),
        ("arm_m0_optimized", SearchBudget(**SEARCH_ENGINES["optimized-o1"], enable_phase_profiling=True), DeterministicStrategyAdvisor()),
        ("arm_m5_feature_ranker", SearchBudget(**SEARCH_ENGINES["optimized-o1"], enable_phase_profiling=True), PedagogicalFeatureRankerAdvisor()),
        ("arm_optimized_s2", SearchBudget(**SEARCH_ENGINES["optimized-s2"], enable_phase_profiling=True), DeterministicStrategyAdvisor()),
    ]
    arm_runs: dict[str, list[dict[str, Any]]] = {}
    for arm_name, arm_b, arm_adv in arms:
        arm_runs[arm_name] = [_run_case_complete(c, planner=planner, budget=arm_b, advisor=arm_adv) for c in hist_cases]

    arm_summary: dict[str, Any] = {}
    for arm_name, rows in arm_runs.items():
        phase_keys = ("goal_match_ms", "graph_compile_ms", "exact_verify_ms", "candidate_gen_ms", "operator_exec_ms", "canonical_sig_ms", "duplicate_detect_ms")
        phase_totals = {k: round(sum((r.get("phase_profile") or {}).get(k, 0.0) for r in rows), 3) for k in phase_keys}
        arm_summary[arm_name] = {
            "cases": len(rows),
            "passed": sum(1 for r in rows if r["passed"]),
            "total_plans": sum(r.get("plan_count", 0) for r in rows),
            "total_expanded_states": sum(r.get("expanded_states", 0) for r in rows),
            "total_candidate_ops": sum(r.get("candidate_ops", 0) for r in rows),
            "total_search_ms": round(sum(r.get("search_ms", 0.0) for r in rows), 3),
            "phase_totals_ms": phase_totals,
        }

    # Check zero lost plans between arm_baseline_legacy and arm_optimized_s2
    lost_plans = []
    for base_r, s2_r in zip(arm_runs["arm_baseline_legacy"], arm_runs["arm_optimized_s2"]):
        if not base_r["expect_refused"] and (s2_r.get("plan_count", 0) < base_r.get("plan_count", 0) or s2_r.get("dynamic_answer") != base_r.get("dynamic_answer")):
            lost_plans.append({"id": base_r["id"], "baseline": base_r.get("plan_count"), "s2": s2_r.get("plan_count")})

    ablation_report = {
        "schema_version": "session2-deterministic-planner-ablation/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "arms": arm_summary,
        "zero_lost_valid_plans_vs_baseline": len(lost_plans) == 0,
        "lost_plans_diff": lost_plans,
    }
    (RUN_DIR / "DETERMINISTIC_PLANNER_ABLATION.json").write_text(json.dumps(ablation_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 4. Phase F: ExperienceLog 14-field export verification
    trajectories = exp_log.export_research_trajectories(
        case_id="session2_96_suite",
        problem_category="mixed_9_categories",
        goal_kind="multi_goal",
        advisor_mode="deterministic",
        search_engine="optimized-s2",
    )
    expected_14 = {
        "case_id", "problem_category", "goal_kind", "advisor_mode", "search_engine",
        "state_sig", "depth", "action_id", "operator_id", "candidate_goal_kind",
        "features", "outcome", "child_sig", "terminal_verified",
    }
    schema_14_ok = bool(trajectories) and all(set(t.keys()) == expected_14 and len(t["features"]) == FEATURE_DIM for t in trajectories)
    exp_report = {
        "schema_version": "session2-experience-trace-integrity/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "historical_trace_reconciliation": gd_evidence["trace_reconciliation_73_vs_75"],
        "expansions_logged": len(exp_log.expansions),
        "solutions_logged": len(exp_log.solutions),
        "exported_trajectory_rows": len(trajectories),
        "all_rows_have_exact_14_fields_and_dim_86": schema_14_ok,
        "sample_record_keys": sorted(trajectories[0].keys()) if trajectories else [],
    }
    (RUN_DIR / "EXPERIENCE_TRACE_INTEGRITY_REPORT.json").write_text(json.dumps(exp_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "hist_passed": f"{acceptance_report['splits']['historical_regression_26']['passed']}/26",
        "dev_passed": f"{acceptance_report['splits']['dev_calibration_30']['passed']}/30",
        "eval_passed": f"{acceptance_report['splits']['internal_evaluation_40']['passed']}/40",
        "total_96": f"{acceptance_report['summary']['passed']}/96",
        "zero_lost_plans": len(lost_plans) == 0,
        "exp_rows": len(trajectories),
        "schema_14_ok": schema_14_ok,
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()

