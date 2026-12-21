"""Source-bound measurements of a sphere hosted by a polyhedron."""
from copy import deepcopy
import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from app.ai.adaptive_input_router import route_text_input


_HOLDOUT = (
    Path(__file__).resolve().parents[3]
    / "backend/tests/fixtures/parsing/model1-capability-closure"
    / "inputs/model1_phase4_internal_holdout.json"
)
_STEM = (
    "Cho hình chóp tứ giác đều P.ABCD có cạnh đáy bằng 6a. "
    "Gọi J là giao điểm của BD và AC, chiều cao PJ = 3a√2. "
)


@pytest.mark.parametrize(
    ("problem", "answers"),
    [
        (
            _STEM + "Tìm diện tích mặt cầu ngoại tiếp hình chóp P.ABCD và bán kính mặt cầu đó.",
            {"q1": "72πa²", "q2": "3a√2"},
        ),
        (
            _STEM + "Gọi (T) là mặt cầu ngoại tiếp hình chóp P.ABCD. "
            "Tính bán kính mặt cầu (T) và diện tích mặt cầu (T).",
            {"q1": "3a√2", "q2": "72πa²"},
        ),
    ],
)
def test_compound_sphere_measurements_preserve_source_and_solid_binding(monkeypatch, problem, answers):
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    outcome = route_text_input(problem)
    assert outcome.status == "SERVED"
    assert outcome.response["route_d"]["answers"] == answers
    payload = outcome.local_parse_result.payload
    host, sphere = payload["solids"]
    assert sphere["circumscribes"] == host["solid_id"]
    assert {goal["solid_id"] for goal in payload["math_goals"]} == {sphere["solid_id"]}
    assert all(goal["quote"] in problem for goal in payload["math_goals"])
    assert any("chiều cao PJ" in premise["quote"] for premise in payload["premises"])


def test_historical_hosted_sphere_holdout_now_executes(monkeypatch):
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    cases = json.loads(_HOLDOUT.read_text(encoding="utf-8"))["cases"]
    case = next(row for row in cases if row["case_id"] == "PH4_27")
    outcome = route_text_input(case["problem_text"])
    assert outcome.status == "SERVED"
    assert outcome.response["route_d"]["answers"] == case["oracle_answers"]


@pytest.mark.parametrize(
    "problem",
    [
        _STEM + "Tính bán kính mặt cầu ngoại tiếp hình chóp P.ABCD và diện tích mặt cầu (T).",
        _STEM + "Tính bán kính mặt cầu ngoại tiếp hình chóp P.ABCD và thể tích hình chóp khác.",
        _STEM.replace("PJ = 3a√2", "PA = 10a")
        + "Tính bán kính mặt cầu ngoại tiếp hình chóp P.ABCD và diện tích mặt cầu đó.",
        _STEM.replace("BD và AC", "AB và BC")
        + "Tính bán kính mặt cầu ngoại tiếp hình chóp P.ABCD và diện tích mặt cầu đó.",
        _STEM.replace("chiều cao PJ = 3a√2", "nếu chiều cao PJ = 3a√2")
        + "Tính bán kính mặt cầu ngoại tiếp hình chóp P.ABCD và diện tích mặt cầu đó.",
    ],
)
def test_compound_sphere_measurements_preserve_fail_closed_boundaries(monkeypatch, problem):
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    assert route_text_input(problem).status == "REFUSED"


@pytest.mark.parametrize(
    "case_id",
    ["P75_21_int_sq_pyr", "P75_24_int_regtri", "P75_25_int_rect_pyr", "P75_29_sec_cube_construct"],
)
def test_prospective_construction_goals_require_the_exact_witness(monkeypatch, case_id):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "scripts"))
    monkeypatch.setenv("LOCAL_SLM_P3_EXPANSION", "1")
    with patch.dict(os.environ):
        from scripts.eval_tools.benchmark_workloads import (
            PROSPECTIVE_75_PATH as PROSP75_PATH,
            construction_goal_verified,
        )

    cases = json.loads(PROSP75_PATH.read_text(encoding="utf-8"))["cases"]
    case = next(row for row in cases if row["case_id"] == case_id)
    goal = case["goal_specs"][0]
    translation = str.maketrans("KMEFNGPHQ", "RSTUVWXYZ")
    for renamed in (False, True):
        spec = deepcopy(goal)
        problem = case["full_problem_text"]
        if renamed:
            problem = problem.translate(translation)
            spec["operands"] = {
                key: [point.translate(translation) for point in plane]
                for key, plane in goal["operands"].items()
            }
        outcome = route_text_input(problem)
        assert outcome.status == "SERVED"
        assert outcome.response["route_d"]["answers"] == {}
        assert construction_goal_verified(spec, outcome.response)

        broken = deepcopy(outcome.response)
        if spec["goal_kind"] == "construct_section":
            broken["route_d"]["sections"][0]["closure_certificate"]["verified"] = False
        else:
            scene = broken["envelope"]["scene3d"]
            line = next(obj for obj in scene["objects"] if obj.get("producer") == "intersect_plane_plane")
            line["direction"] = ["0", "0", "0"]
        assert not construction_goal_verified(spec, broken)
