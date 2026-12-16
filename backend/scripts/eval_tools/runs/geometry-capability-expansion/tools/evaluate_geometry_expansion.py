# -*- coding: utf-8 -*-
"""Offline E2E evaluation & coverage benchmark for Session 2 Geometry Capability Expansion (`ALLOW_LIVE_AI=0`)."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"

_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "geometry-capability-expansion"
REPO_ROOT = Path(__file__).resolve().parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai.function_route import run_fact_route
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.simulation.construction.answer_equivalence import EQUIVALENT, compare_answers
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.operators import (
    OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import ExperienceLog, FEATURE_DIM, GOAL_KINDS, OPERATOR_IDS, WITNESS_RELATIONS
from app.simulation.construction.presentation_adapter import compile_multiplan_scene3d_bundle
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

CASES: list[dict[str, Any]] = [
    # Slice 1: Polyhedral premise closure & triangle centers
    {"id": "S1-01", "slice": "slice1", "kind": "positive", "expected": "a√6/3", "max_plans": 2,
     "text": "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính khoảng cách từ O đến mặt phẳng (ABC)."},
    {"id": "S1-02", "slice": "slice1", "kind": "metamorphic", "expected": "a√6", "max_plans": 2,
     "text": "Cho khối tứ diện vuông MNPQ có MN = 3a, MP = 6a, MQ = 6a. Tính khoảng cách từ M đến (NPQ)."},
    {"id": "S1-03", "slice": "slice1", "kind": "positive", "expected": "a√21/7", "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, mặt bên SAB là tam giác đều và nằm trong mặt phẳng vuông góc với mặt phẳng đáy. Tính khoảng cách từ A đến mặt phẳng (SCD)."},
    {"id": "S1-04", "slice": "slice1", "kind": "positive", "expected": "2a√5/5", "max_plans": 2,
     "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = a√3, SA ⊥ (ABC), SA = 2a. Gọi H là hình chiếu vuông góc của A lên SB. Tính độ dài AH."},
    {"id": "S1-05", "slice": "slice1", "kind": "positive", "expected": "2a/3", "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính khoảng cách từ trực tâm của tam giác SBD đến mặt phẳng (ABCD)."},
    {"id": "S1-06", "slice": "slice1", "kind": "positive", "expected": "a√2/4", "max_plans": 2,
     "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, SA vuông góc với đáy và SA = a. Tính khoảng cách từ tâm đường tròn ngoại tiếp tam giác ABC đến mặt phẳng (SBC)."},
    # Slice 2: Dynamic cross-sections & plane intersections
    {"id": "S2-01", "slice": "slice2", "kind": "positive", "expected_prefix": "intersection_line:", "max_plans": 1,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, CD = a, AD = a, SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAB) và (SCD)."},
    {"id": "S2-02", "slice": "slice2", "kind": "positive", "expected_prefix": "section:", "max_plans": 1,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. Dựng thiết diện của hình chóp S.ABCD cắt bởi (P)."},
    {"id": "S2-03", "slice": "slice2", "kind": "positive", "expected_prefix": "section:", "max_plans": 1,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của AB. Dựng thiết diện của hình chóp cắt bởi mặt phẳng đi qua M và vuông góc với AB."},
    {"id": "S2-04", "slice": "slice2", "kind": "positive", "expected": "a²", "max_plans": 1,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA, N là trung điểm của SB, P là trung điểm của SC. Tính diện tích thiết diện của hình chóp S.ABCD cắt bởi (MNP)."},
    {"id": "S2-05", "slice": "slice2", "kind": "negative", "expect_refused": True, "max_plans": 1,
     "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tìm giao tuyến của (ABC) và (A'B'C')."},
    # Slice 3: Parallel-plane distance & dihedral goals
    {"id": "S3-01", "slice": "slice3", "kind": "positive", "expected": "a", "max_plans": 3,
     "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (ABC) và (A'B'C')."},
    {"id": "S3-02", "slice": "slice3", "kind": "positive", "expected": "a√3/3", "max_plans": 3,
     "text": "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C)."},
    {"id": "S3-03", "slice": "slice3", "kind": "metamorphic", "expected": "2a√3/3", "max_plans": 3,
     "text": "Cho hình lập phương MNPQ.M'N'P'Q' cạnh 2a. Tính khoảng cách giữa hai mặt phẳng (NQM') và (N'Q'P)."},
    {"id": "S3-04", "slice": "slice3", "kind": "positive", "expected": "45°", "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính góc nhị diện [S, BC, A]."},
    {"id": "S3-05", "slice": "slice3", "kind": "positive", "expected": "60°", "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a√3. Tính góc nhị diện [S, BC, A]."},
    {"id": "S3-06", "slice": "slice3", "kind": "negative", "expect_refused": True, "max_plans": 1,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai mặt phẳng (SAB) và (ABC)."},
    # Slice 4: Circumscribed spheres (direct Vietnamese NLU, Euclidean + oblique chart, multi-plan, negative)
    {"id": "S4-01", "slice": "slice4", "kind": "positive", "expected": "a√3", "max_plans": 3,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."},
    {"id": "S4-02", "slice": "slice4", "kind": "positive", "expected": "12πa²", "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABCD."},
    {"id": "S4-03", "slice": "slice4", "kind": "positive", "expected": "4πa³√3", "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính thể tích khối cầu ngoại tiếp hình chóp S.ABCD."},
    {"id": "S4-04", "slice": "slice4", "kind": "positive", "expected": "a√3", "max_plans": 2,
     "text": "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 2a, AC = 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC."},
    {"id": "S4-05", "slice": "slice4", "kind": "positive", "expected": "13a/2", "max_plans": 3,
     "text": "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3a, AC = 4a, AA' = 12a. Tính bán kính mặt cầu ngoại tiếp hình lăng trụ ABC.A'B'C'."},
    {"id": "S4-06", "slice": "slice4", "kind": "positive", "expected": "9πa²", "max_plans": 2, "hybrid_optional": True,
     "text": "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC."},
    {"id": "S4-07", "slice": "slice4", "kind": "positive", "expected": "9πa³/2", "max_plans": 2, "hybrid_optional": True,
     "text": "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính thể tích khối cầu ngoại tiếp tứ diện vuông OABC."},
    {"id": "S4-08", "slice": "slice4", "kind": "metamorphic", "expected": "2a√3", "max_plans": 2,
     "text": "Cho hình chóp M.NPQR có đáy NPQR là hình vuông cạnh 4a, MN vuông góc với đáy và MN = 4a. Tính bán kính mặt cầu ngoại tiếp hình chóp M.NPQR."},
    {"id": "S4-09", "slice": "slice4", "kind": "negative", "expect_refused": True, "max_plans": 2,
     "text": "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh a, góc BAD = 60°, SA vuông góc với đáy và SA = a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."},
]


def main() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    exp_log = ExperienceLog(max_expansions=5000)
    results: list[dict[str, Any]] = []

    for case in CASES:
        t0 = time.perf_counter()
        cid = case["id"]
        text = case["text"]
        rec: dict[str, Any] = {
            "id": cid,
            "slice": case["slice"],
            "kind": case["kind"],
            "expect_refused": bool(case.get("expect_refused", False)),
        }
        parsed = parse_geometry_problem_locally(text)
        rec["parse_status"] = parsed.status
        rec["parse_reason"] = parsed.reason_code

        hyb_status = None
        hyb_answer = None
        hyb_calls: list[Any] = []
        hyb_exact: dict[str, Any] = {}
        if parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None:
            tf = bridge_v2(parsed.payload)
            hyb = run_fact_route(text, tf)
            hyb_status = hyb.status
            hyb_calls = hyb.calls
            hyb_exact = dict(hyb.answer_exact or {})
            hyb_answer = hyb.answers.get("q1")
        rec["hybrid_status"] = hyb_status
        rec["hybrid_answer"] = hyb_answer

        if parsed.status != LOCAL_PARSE_COMPLETE or parsed.payload is None:
            rec["dynamic_status"] = "PARSE_FAILED"
            rec["passed"] = bool(rec["expect_refused"])
            rec["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            results.append(rec)
            continue

        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
        rec["bridge_accepted"] = br.accepted
        if not br.accepted or br.frame is None:
            rec["dynamic_status"] = f"BRIDGE_REFUSED:{br.source_gate_code}"
            rec["passed"] = bool(rec["expect_refused"])
            rec["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            results.append(rec)
            continue

        dyn = planner.plan(
            frame=br.frame,
            goal_specs=br.goal_specs,
            budget=SearchBudget(max_plans=int(case.get("max_plans", 2))),
            experience=exp_log if not rec["expect_refused"] else None,
        )
        rec["dynamic_status"] = dyn.status
        rec["plan_count"] = len(dyn.plans)
        if rec["expect_refused"]:
            rec["passed"] = dyn.status != "GOAL_VERIFIED"
            rec["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            results.append(rec)
            continue

        bp = dyn.best_plan
        if dyn.status != "GOAL_VERIFIED" or bp is None:
            rec["passed"] = False
            rec["failure_detail"] = dyn.failure_detail
            rec["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
            results.append(rec)
            continue

        rec["dynamic_answer"] = bp.answer
        rec["operators_used"] = [n.producing_operation_id for n in bp.proof_graph.nodes if n.producing_operation_id]
        rep = verify_full_proof_and_scene(bp.proof_graph, br.frame.chart_metric, strict_node_replay=True)
        rec["l0_l4_passed"] = rep.passed
        bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
        rec["scene3d_valid"] = bool(bundle["multiplan_validation"]["valid"])
        rec["scene3d_object_types"] = sorted({o.get("type") for o in bundle["plans"][0]["scene3d"]["objects"]})

        if hyb_status == "SERVED":
            pg_goals = [
                {"goal_kind": gs.goal_kind, "operands": gs.operands, "exact": bp.answers_exact[f"q{i + 1}"]}
                for i, gs in enumerate(br.goal_specs)
            ]
            eq = compare_answers(hybrid_calls=hyb_calls, hybrid_exact=hyb_exact, planner_goals=pg_goals)
            rec["answer_equivalence"] = eq["verdict"]
        else:
            rec["answer_equivalence"] = "DYNAMIC_ONLY_METRIC" if case.get("hybrid_optional") else "HYBRID_NOT_SERVED"

        exp_ok = True
        if "expected" in case:
            exp_ok = bp.answer == case["expected"]
        elif "expected_prefix" in case:
            exp_ok = bp.answer.startswith(case["expected_prefix"])
        eq_ok = rec["answer_equivalence"] == EQUIVALENT or (case.get("hybrid_optional") and rec["answer_equivalence"] == "DYNAMIC_ONLY_METRIC")
        rec["passed"] = bool(rep.passed and rec["scene3d_valid"] and exp_ok and eq_ok)
        rec["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
        results.append(rec)

    pos_cases = [r for r in results if not r["expect_refused"]]
    neg_cases = [r for r in results if r["expect_refused"]]
    all_passed = sum(1 for r in results if r["passed"])

    contract_comp = verify_operator_contract_compliance()
    coverage = {
        "schema_version": "session2-dynamic-construction-coverage/1",
        "operator_count": len(OPERATOR_SPECS),
        "operator_ids": list(OPERATOR_IDS),
        "goal_kind_count": len(GOAL_KINDS),
        "goal_kinds": list(GOAL_KINDS),
        "witness_relations": list(WITNESS_RELATIONS),
        "policy_feature_dim": FEATURE_DIM,
        "operator_contract_compliance": contract_comp,
        "operators_exercised_in_suite": sorted({op for r in pos_cases for op in r.get("operators_used", [])}),
        "total_cases": len(results),
        "positive_cases": len(pos_cases),
        "positive_passed": sum(1 for r in pos_cases if r["passed"]),
        "negative_cases": len(neg_cases),
        "negative_refused_correctly": sum(1 for r in neg_cases if r["passed"]),
        "multiplan_cases_ge_2": [r["id"] for r in pos_cases if (r.get("plan_count") or 0) >= 2],
        "experience_traces_collected": {
            "expansions": len(exp_log.expansions),
            "solutions": len(exp_log.solutions),
        },
    }
    acceptance = {
        "schema_version": "session2-geometry-acceptance-results/1",
        "allow_live_ai": os.environ["ALLOW_LIVE_AI"],
        "summary": {
            "total": len(results),
            "passed": all_passed,
            "failed": len(results) - all_passed,
            "pass_rate": round(all_passed / len(results), 4),
        },
        "cases": results,
    }

    verified_traces = [row for row in exp_log.solutions if row.get("kernel_verified")]
    (RUN_DIR / "DYNAMIC_CONSTRUCTION_COVERAGE.json").write_text(json.dumps(coverage, ensure_ascii=False, indent=2), encoding="utf-8")
    (RUN_DIR / "GEOMETRY_ACCEPTANCE_RESULTS.json").write_text(json.dumps(acceptance, ensure_ascii=False, indent=2), encoding="utf-8")
    with (RUN_DIR / "verified_planning_traces.jsonl").open("w", encoding="utf-8") as fh:
        for row in verified_traces:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"EVAL_SUMMARY: total={len(results)} passed={all_passed} failed={len(results) - all_passed} traces={len(verified_traces)}")
    if all_passed != len(results):
        for r in results:
            if not r["passed"]:
                print("FAIL:", r)
        sys.exit(1)


if __name__ == "__main__":
    main()
