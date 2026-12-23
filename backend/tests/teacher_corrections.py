# -*- coding: utf-8 -*-
"""Real corrections a teacher makes on plans the product serves, for tests of what VACL learns from them."""
from __future__ import annotations

from dataclasses import replace
from typing import Any

from app.ai.local_geometry_parser import parse_geometry_problem_locally
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.vacl.edit_bridge import apply_verified_b7b_step_edit, build_edit_context_from_plan_result

LIVE_PROBLEM = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 6, SA vuông góc với (ABCD) và SA = 8. "
    "Gọi (S) là mặt cầu ngoại tiếp hình chóp S.ABCD. Tính thể tích khối cầu (S)."
)
SHARED_FOOT_PROBLEM = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2, SA vuông góc với (ABC) và SA = 3. "
    "Tính khoảng cách từ A đến mặt phẳng (SBC)."
)
PRISM_FOOT_PROBLEM = (
    "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác đều cạnh 2 và AA' = 3. "
    "Tính khoảng cách từ A đến mặt phẳng (A'BC)."
)
RIGHT_FOOT_PROBLEM = (
    "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại A, AB = 3, AC = 4, SA vuông góc với (ABC) và SA = 5. "
    "Tính khoảng cách từ A đến mặt phẳng (SBC)."
)
RIGHT_PRISM_FOOT_PROBLEM = (
    "Cho hình lăng trụ đứng ABC.A'B'C' có đáy ABC là tam giác vuông tại A, AB = 3, AC = 4 và AA' = 5. "
    "Tính khoảng cách từ A đến mặt phẳng (A'BC)."
)
RHOMBUS_FOOT_PROBLEM = (
    "Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 2, góc ABC bằng 60 độ, SA vuông góc với (ABCD) và SA = 3. "
    "Tính khoảng cách từ A đến mặt phẳng (SBC)."
)
# (problem, plan served, object of the step, the teacher's sentence): each of them teaches Model 2 one preference
CORRECTIONS = (
    (LIVE_PROBLEM, 1, "M_S_A", "Lấy M là trung điểm của đoạn SB"),
    (SHARED_FOOT_PROBLEM, 0, "H_A", "Hạ AK vuông góc với BC tại K; hạ AH vuông góc với (SBC) tại H"),
    (PRISM_FOOT_PROBLEM, 0, "H_A", "Hạ AK vuông góc với BC tại K; hạ AH vuông góc với (A'BC) tại H"),
    (RIGHT_FOOT_PROBLEM, 0, "H_A", "Hạ AK vuông góc với BC tại K; hạ AH vuông góc với (SBC) tại H"),
    (RIGHT_PRISM_FOOT_PROBLEM, 0, "H_A", "Hạ AK vuông góc với BC tại K; hạ AH vuông góc với (A'BC) tại H"),
    (RHOMBUS_FOOT_PROBLEM, 0, "H_A", "Hạ AK vuông góc với BC tại K; hạ AH vuông góc với (SBC) tại H"),
)


def served_plan_context(problem_text: str, plan_index: int = 0) -> Any:
    """The edit context of one plan the product serves for a problem."""
    bridged = bridge_verified_facts_to_construction_input(
        case_id="served", problem_text=problem_text, raw_facts_payload=parse_geometry_problem_locally(problem_text).payload)
    planned = DynamicConstructionPlanner(mode="v2").plan(
        frame=bridged.frame, goal_specs=bridged.goal_specs, budget=SearchBudget(max_plans=3))
    return build_edit_context_from_plan_result(
        problem_id="served", problem_text=problem_text, structural_family="pyramid",
        frame=bridged.frame, goal_specs=bridged.goal_specs, plan_result=replace(planned, plans=(planned.plans[plan_index],)))


def teacher_edits(ctx: Any, target_id: str, edited: str, *, actor_id: str = "t1", actor_role: str = "teacher", **options: Any) -> Any:
    """The verified outcome of one teacher sentence for the step that builds `target_id`."""
    step = next(s for s in ctx.scene3d["formation"]["steps"] if target_id in s["created_ids"])
    return apply_verified_b7b_step_edit(
        ctx, step_id=step["step_id"], edited_instruction=edited, actor_role=actor_role, actor_id=actor_id,
        revision_id="rev-1", training_permission=True, **options)


def correction(index: int, **options: Any) -> tuple[Any, Any]:
    """`(edit context, verified outcome)` of one of `CORRECTIONS`."""
    problem, plan, target_id, edited = CORRECTIONS[index]
    ctx = served_plan_context(problem, plan)
    return ctx, teacher_edits(ctx, target_id, edited, **options)
