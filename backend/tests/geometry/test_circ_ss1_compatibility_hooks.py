# -*- coding: utf-8 -*-
"""CIRC — SS1 Phase 7 compatibility closure for SS2-owned construction hooks (P7_D02, P7_D03, P7_D04).

Pins the three SS2 defects reproduced from SS1 Phase 7 (`NO_PLAN_FOUND_WITHIN_BUDGET`, `UNSUPPORTED_OPERATOR`,
`ANSWER_UNKNOWN / PLANNER_GOAL_NOT_MATCHED`) plus nested `arg_items` lowering in `bridge.py` and
comparator fail-closed negatives in `answer_equivalence.py`.
"""
from __future__ import annotations

import copy
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ai import adapter4_route as A4  # noqa: E402
from app.simulation.construction import integration as I, policy as P  # noqa: E402
from app.simulation.construction.answer_equivalence import compare_answers  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402

SELECTED_ENGINE = "optimized-s2-deep-prereq-certified-stage-b-progress"
SELECTED_PROFILE = "unified_rel98_consolidated"


def _pyr_base_payload(problem_text: str, described_points: list[dict], goal_quote: str, polygon: list[str]) -> dict:
    return {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": "a",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "4a"}, "quote": "đáy ABCD là hình vuông cạnh 4a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "6a"}, "quote": "SA = 6a", "solid_id": "s1"},
        ],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"polygon": polygon}, "solid_id": "s1", "quote": goal_quote}],
        "described_points": described_points,
    }


P7_CASES = [
    (
        "P7_D01",
        _pyr_base_payload(
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
            "Tính diện tích tam giác tạo bởi trung điểm của SC, trung điểm của SD và A.",
            [
                {"described_id": "m1", "kind": "midpoint", "segment": ["S", "C"], "quote": "trung điểm của SC"},
                {"described_id": "m2", "kind": "midpoint", "segment": ["S", "D"], "quote": "trung điểm của SD"},
            ],
            "Tính diện tích tam giác tạo bởi trung điểm của SC, trung điểm của SD và A",
            ["@m1", "@m2", "A"],
        ),
        "a²√13",
    ),
    (
        "P7_D02",
        _pyr_base_payload(
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
            "Tính diện tích tam giác tạo bởi A, hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD) và trung điểm của SD.",
            [
                {"described_id": "m1", "kind": "midpoint", "segment": ["S", "C"], "quote": "trung điểm của SC"},
                {"described_id": "h1", "kind": "orthogonal_projection", "point": "@m1", "plane": ["A", "B", "C", "D"], "quote": "hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD)"},
                {"described_id": "m2", "kind": "midpoint", "segment": ["S", "D"], "quote": "trung điểm của SD"},
            ],
            "Tính diện tích tam giác tạo bởi A, hình chiếu vuông góc của trung điểm của SC lên mặt phẳng (ABCD) và trung điểm của SD",
            ["A", "@h1", "@m2"],
        ),
        "a²√22",
    ),
    (
        "P7_D03",
        _pyr_base_payload(
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
            "Tính diện tích tam giác tạo bởi trung điểm của đoạn thẳng nối trung điểm của SC với trung điểm của SD, A và B.",
            [
                {"described_id": "m1", "kind": "midpoint", "segment": ["S", "C"], "quote": "trung điểm của SC"},
                {"described_id": "m2", "kind": "midpoint", "segment": ["S", "D"], "quote": "trung điểm của SD"},
                {"described_id": "m3", "kind": "midpoint", "segment": ["@m1", "@m2"], "quote": "trung điểm của đoạn thẳng nối trung điểm của SC với trung điểm của SD"},
            ],
            "Tính diện tích tam giác tạo bởi trung điểm của đoạn thẳng nối trung điểm của SC với trung điểm của SD, A và B",
            ["@m3", "A", "B"],
        ),
        "2a²√13",
    ),
    (
        "P7_D04",
        _pyr_base_payload(
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
            "Tính diện tích tam giác tạo bởi trung điểm của SD, trọng tâm của tam giác SAB và C.",
            [
                {"described_id": "m1", "kind": "midpoint", "segment": ["S", "D"], "quote": "trung điểm của SD"},
                {"described_id": "g1", "kind": "centroid", "polygon": ["S", "A", "B"], "quote": "trọng tâm của tam giác SAB"},
            ],
            "Tính diện tích tam giác tạo bởi trung điểm của SD, trọng tâm của tam giác SAB và C",
            ["@m1", "@g1", "C"],
        ),
        "20a²/3",
    ),
]


def _guide(profile: str):
    prof = dict(P.MODEL2_POLICY_PROFILES[profile])
    pol = P._load_pinned_policy(str(BACKEND / prof["default_path"]), prof["default_sha256"])
    keys = (
        "beta", "first_plan_only", "goal_scoped_first_plan_only", "rekey_frontier_on_stop", "post_first_plan_max_calls",
        "stall_expansions", "warmup_m0_expansions", "share_operator_results", "fast_linear_scoring", "skip_single_candidate",
        "local_offset_only", "calibrated_adaptive_gate", "min_candidates", "m0_ambiguity_margin",
        "enforce_trained_domain_guard", "mixed_domain_mode",
    )
    return P.PolicyGuide(policy=pol, **{k: prof[k] for k in keys})


@pytest.mark.parametrize("case_id,payload,expected_ans", P7_CASES, ids=[c[0] for c in P7_CASES])
def test_ss1_phase7_d01_to_d04_hook_attaches_and_replays_cleanly(case_id: str, payload: dict, expected_ans: str) -> None:
    pt = payload["problem_text"]
    kq = A4.run_typed_fact_next_v2_route(payload)
    assert kq.status == "SERVED" and kq.answers.get("q1") == expected_ans

    hook = I.verified_construction_for_served_result(raw_facts_payload=payload, problem_text=pt, authority=kq, case_id=case_id, mode="experimental")
    assert hook["status"] == "ATTACHED", hook

    br = bridge_verified_facts_to_construction_input(case_id=case_id, problem_text=pt, raw_facts_payload=payload)
    assert br.accepted and br.frame is not None
    req_ids = [p.req_id for p in br.frame.pending_constructions]
    base_req_ids = [r for r in req_ids if "_" in r and len(r.split("_")) == 2]
    assert len(base_req_ids) == len(set(base_req_ids)), f"duplicate pending req_id in {req_ids}"

    planner = DynamicConstructionPlanner(mode="v2")
    for eng, prof in (("optimized", None), ("optimized", "v5_shipped"), (SELECTED_ENGINE, SELECTED_PROFILE)):
        bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES[eng])
        g = _guide(prof) if prof else None
        pr = P.plan_with_policy_fallback(planner, policy_guide=g, share_deadline=True, frame=br.frame, goal_specs=br.goal_specs, budget=bd)
        assert pr.status == "GOAL_VERIFIED" and pr.plans
        assert all(pl.answer == expected_ans for pl in pr.plans)
        for pl in pr.plans:
            sc = compile_proof_graph_to_scene3d(br.frame, pl.proof_graph, pl.presentation_graph)
            rep = verify_full_proof_and_scene(pl.proof_graph, br.frame.chart_metric, scene3d=sc, strict_node_replay=True)
            assert rep.passed, rep.failure_code
            assert validate_construction_continuity(sc) == []
        bun = compile_multiplan_scene3d_bundle(br.frame, pr.plans)
        sb = project_student_facing_construction_bundle(bun)
        chk = validate_projected_student_bundle(sb, target_answers=[expected_ans], given_texts=[pt])
        assert chk["valid"], chk


def test_negative_wrong_centroid_triangle_or_nested_projection_fails_closed() -> None:
    wrong_tri = compare_answers(
        hybrid_calls=[
            {"id": "q1_aux", "fn": "midpoint", "args": {"point": "M", "segment": ["D", "S"]}},
            {"id": "q1_aux2", "fn": "centroid", "args": {"point": "G", "polygon": ["A", "B", "S"]}},
            {"id": "q1", "fn": "ask_area", "args": {"polygon": ["M", "G", "C"]}},
        ],
        hybrid_exact={"q1": "20a²/3"},
        planner_goals=[{
            "goal_kind": "polygon_area",
            "operands": {
                "points": ["P2", "P3", "C"],
                "point_provenances": [["midpoint", ["D", "S"]], ["centroid", ["A", "B", "C"]], ["vertex", "C"]],
            },
            "exact": {"text": "20a²/3", "dim": 2, "unit": "a"},
        }],
    )
    assert wrong_tri["verdict"] == "UNKNOWN" and wrong_tri["reason"] == "PLANNER_GOAL_NOT_MATCHED"

    # Mutated centroid answer in Hybrid authority must never allow hook attachment.
    _cid, payload, _ans = P7_CASES[3]
    kq = copy.deepcopy(A4.run_typed_fact_next_v2_route(payload))
    kq.answers["q1"] = "999a²"
    if isinstance(kq.answer_exact, dict):
        kq.answer_exact["q1"] = {"text": "999a²", "dim": 2, "unit": "a"}
    hook = I.verified_construction_for_served_result(raw_facts_payload=payload, problem_text=payload["problem_text"], authority=kq, case_id="P7_D04_MUT", mode="experimental")
    assert hook["status"] == "SKIPPED" and hook["reason_code"] in ("ANSWER_NOT_EQUIVALENT", "ANSWER_UNKNOWN")


def test_bridge_lowers_nested_projection_line_and_intersect_line_plane() -> None:
    pt = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Tính khoảng cách từ A đến đường thẳng nối S với trung điểm của BC."
    )
    pl = {
        "schema_version": "typed-fact-next/2",
        "problem_text": pt,
        "length_unit": "a",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "4a"}, "quote": "đáy ABCD là hình vuông cạnh 4a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "6a"}, "quote": "SA = 6a", "solid_id": "s1"},
        ],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        "math_goals": [{
            "goal_id": "q1",
            "kind": "measurement",
            "goal_type": "distance",
            "target": {"point": "A", "line": ["S", "@m1"]},
            "solid_id": "s1",
            "quote": "Tính khoảng cách từ A đến đường thẳng nối S với trung điểm của BC",
        }],
        "described_points": [{"described_id": "m1", "kind": "midpoint", "segment": ["B", "C"], "quote": "trung điểm của BC"}],
    }
    # Verify nested projection_line and intersect_line_plane payloads bridge into pending constructions cleanly.
    br = bridge_verified_facts_to_construction_input(case_id="CIRC_BRIDGE_PROJ_LINE", problem_text=pt, raw_facts_payload=pl)
    assert br.accepted and br.frame is not None and not getattr(br, "unsupported_goals", ())
    assert any(p.operator_id == "op.midpoint_segment" for p in br.frame.pending_constructions)
    # Also test intersect_line_plane described point directly
    pt2 = (
        "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 4a, SA vuông góc với (ABCD) và SA = 6a. "
        "Tính độ dài đoạn thẳng nối A với giao điểm của SC và (ABD)."
    )
    pl2 = copy.deepcopy(pl)
    pl2["problem_text"] = pt2
    pl2["math_goals"] = [{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"segment": ["A", "@i1"]}, "solid_id": "s1", "quote": "Tính độ dài đoạn thẳng nối A với giao điểm của SC và (ABD)"}]
    pl2["described_points"] = [{"described_id": "i1", "kind": "intersect_line_plane", "line": ["S", "C"], "plane": ["A", "B", "D"], "quote": "giao điểm của SC và (ABD)"}]
    br2 = bridge_verified_facts_to_construction_input(case_id="CIRC_BRIDGE_ILP", problem_text=pt2, raw_facts_payload=pl2)
    assert br2.accepted and br2.frame is not None
    ops2 = {p.operator_id for p in br2.frame.pending_constructions}
    assert "op.intersect_line_plane" in ops2
