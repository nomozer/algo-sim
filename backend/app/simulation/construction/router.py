# -*- coding: utf-8 -*-
"""FastAPI router for verified Dynamic Construction Planner & Model 2 bounded step selection."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .bridge import bridge_verified_facts_to_construction_input
from .graph import PresentationStep, PresentationStepGraph
from .model2_advisor import (
    DeterministicModel2BaselineSelector,
    DeterministicPresentationState,
    Model2ActionCandidate,
    Model2Observation,
    build_model2_observation,
    create_model2_advisor,
    resolve_model2_advisor_mode,
    validate_model2_action,
)
from .planner import DynamicConstructionPlanner, SearchBudget
from .policy import plan_for_advisor_mode
from .presentation_adapter import compile_multiplan_scene3d_bundle, compile_proof_graph_to_scene3d
from .verifier import verify_full_proof_and_scene

router = APIRouter(prefix="/construction", tags=["simulation-construction"])


class DynamicConstructionPlanRequest(BaseModel):
    case_id: str = Field(default="api_request", min_length=1, max_length=128)
    problem_text: str = Field(min_length=1)
    raw_facts_payload: dict[str, Any]
    point_distance_semantics: bool = False
    max_plans: int = Field(default=3, ge=1, le=5)
    advisor_mode: str | None = None
    pedagogical_preference: str = Field(default="minimal_aux")


class ConstructionStepSelectRequest(BaseModel):
    observation: dict[str, Any]
    presentation_graph: dict[str, Any]
    proposed_action: dict[str, Any] | None = None
    completed_step_ids: list[str] = Field(default_factory=list)
    active_plan_index: int = 0
    available_plans_count: int = 1
    request_switch_plan: int | None = None
    request_replay_step_id: str | None = None
    advisor_mode: str | None = None
    pedagogical_preference: str = "minimal_aux"


def _no_store(payload: dict[str, Any], *, status_code: int = 200) -> JSONResponse:
    return JSONResponse(content=payload, status_code=status_code, headers={"Cache-Control": "no-store"})


@router.post("/plan")
def plan_verified_construction(req: DynamicConstructionPlanRequest) -> JSONResponse:
    """Run Source Gate -> Dynamic Construction Planner -> L0–L4 -> Multi-plan Scene3D bundle."""
    bridge_res = bridge_verified_facts_to_construction_input(
        case_id=req.case_id,
        problem_text=req.problem_text,
        raw_facts_payload=req.raw_facts_payload,
        point_distance_semantics=req.point_distance_semantics,
    )
    if not bridge_res.accepted or bridge_res.frame is None or not bridge_res.goal_specs:
        return _no_store(
            {
                "status": "REFUSED",
                "source_gate_status": bridge_res.source_gate_status,
                "failure_code": bridge_res.source_gate_code or "SOURCE_GATE_REFUSED",
                "failure_detail": bridge_res.source_gate_reason or "Rejected by Source Gate before planning.",
                "plans": [],
                "multiplan_bundle": None,
            },
            status_code=422,
        )

    adv_mode = resolve_model2_advisor_mode(req.advisor_mode)
    advisor = create_model2_advisor(adv_mode) if adv_mode not in ("off", "trained_policy") else None
    planner_inst = DynamicConstructionPlanner(mode="v2")
    res = plan_for_advisor_mode(
        planner_inst,
        adv_mode,
        frame=bridge_res.frame,
        goal_specs=bridge_res.goal_specs,
        budget=SearchBudget(max_plans=req.max_plans),
        advisor=advisor,
        advisory_context={"pedagogical_preference": req.pedagogical_preference},
    )
    if res.status != "GOAL_VERIFIED" or res.best_plan is None:
        return _no_store(
            {
                "status": "REFUSED",
                "planner_status": res.status,
                "failure_code": res.failure_code,
                "failure_detail": res.failure_detail,
                "plans": [],
                "multiplan_bundle": None,
                "telemetry": res.telemetry,
            },
            status_code=422,
        )

    best = res.best_plan
    scene3d = compile_proof_graph_to_scene3d(bridge_res.frame, best.proof_graph, best.presentation_graph)
    l0_l4 = verify_full_proof_and_scene(best.proof_graph, bridge_res.frame.chart_metric, scene3d=scene3d, strict_node_replay=True)
    if not l0_l4.passed:
        return _no_store(
            {
                "status": "REFUSED",
                "planner_status": "VERIFICATION_FAILED",
                "failure_code": l0_l4.failure_code,
                "failure_detail": l0_l4.failure_detail,
                "plans": [],
                "multiplan_bundle": None,
            },
            status_code=422,
        )

    bundle = compile_multiplan_scene3d_bundle(bridge_res.frame, res.plans)
    if not bundle["multiplan_validation"]["valid"]:
        return _no_store(
            {
                "status": "REFUSED",
                "planner_status": "SCENE3D_MULTIPLAN_INVALID",
                "failure_code": "SCENE3D_CONTINUITY_FAILED",
                "failure_detail": "; ".join(bundle["multiplan_validation"]["issues"]),
                "plans": [],
                "multiplan_bundle": None,
            },
            status_code=422,
        )

    obs = build_model2_observation(
        proof_graph=best.proof_graph,
        presentation_graph=best.presentation_graph,
        completed_step_ids=(),
        requested_goal=bridge_res.goal_specs[0].to_dict(),
    )
    return _no_store(
        {
            "status": "SERVED",
            "planner_status": res.status,
            "answer": best.answer,
            "answers": dict(best.answers),
            "answer_exact": best.answer_exact,
            "verification_report": l0_l4.to_dict(),
            "proof_graph": best.proof_graph.to_dict(),
            "presentation_graph": best.presentation_graph.to_dict(),
            "multiplan_bundle": bundle,
            "initial_observation": obs.to_dict(),
            "telemetry": res.telemetry,
        },
        status_code=200,
    )


def _deserialize_presentation_graph(raw: dict[str, Any]) -> PresentationStepGraph:
    steps = tuple(
        PresentationStep(
            step_id=str(s["step_id"]),
            step_index=int(s["step_index"]),
            construction_graph_refs=tuple(s.get("construction_graph_refs") or ()),
            object_ids=tuple(s.get("object_ids") or ()),
            action_type=s["action_type"],
            prerequisite_steps=tuple(s.get("prerequisite_steps") or ()),
            visual_emphasis=tuple(s.get("visual_emphasis") or ()),
            camera_target=s.get("camera_target"),
            explanation_evidence=dict(s.get("explanation_evidence") or {}),
            completion_condition=dict(s.get("completion_condition") or {}),
            learner_text=str(s.get("learner_text") or ""),
        )
        for s in (raw.get("steps") or ())
    )
    return PresentationStepGraph(
        graph_id=str(raw.get("graph_id") or "pres_client"),
        source_proof_graph_id=str(raw.get("source_proof_graph_id") or "pg_client"),
        steps=steps,
    )


def _deserialize_observation(raw: dict[str, Any]) -> Model2Observation:
    allowed = tuple(
        Model2ActionCandidate(
            action_id=str(a["action_id"]),
            step_id=str(a["step_id"]),
            action_type=str(a["action_type"]),
            target_object_ids=tuple(a.get("target_object_ids") or ()),
            prerequisite_steps=tuple(a.get("prerequisite_steps") or ()),
            proof_node_refs=tuple(a.get("proof_node_refs") or ()),
            description=str(a.get("description") or ""),
        )
        for a in (raw.get("allowed_actions") or ())
    )
    deps = {str(k): tuple(v or ()) for k, v in (raw.get("step_dependencies") or {}).items()}
    return Model2Observation(
        schema_version=str(raw.get("schema_version") or ""),
        proof_graph_id=str(raw.get("proof_graph_id") or ""),
        presentation_graph_id=str(raw.get("presentation_graph_id") or ""),
        requested_goal=dict(raw.get("requested_goal") or {}),
        completed_step_ids=tuple(raw.get("completed_step_ids") or ()),
        available_verified_steps=tuple(raw.get("available_verified_steps") or ()),
        allowed_actions=allowed,
        step_dependencies=deps,
        object_references=tuple(raw.get("object_references") or ()),
        valid_transition_constraints=tuple(raw.get("valid_transition_constraints") or ()),
    )


@router.post("/step/select")
def select_verified_construction_step(req: ConstructionStepSelectRequest) -> JSONResponse:
    """Validate an explicit Model 2 action proposal or run bounded advisor selection."""
    try:
        obs = _deserialize_observation(req.observation)
        pres = _deserialize_presentation_graph(req.presentation_graph)
    except (KeyError, TypeError, ValueError) as exc:
        return _no_store({"accepted": False, "reason_code": "INVALID_PAYLOAD", "detail": str(exc)}, status_code=422)

    if req.proposed_action is not None:
        decision = validate_model2_action(obs, pres, req.proposed_action)
        if not decision.accepted:
            return _no_store(decision.to_dict(), status_code=422)
        step = decision.selected_step
        return _no_store(
            {
                "accepted": True,
                "reason_code": decision.reason_code,
                "detail": decision.detail,
                "action": {
                    "kind": "reveal_step",
                    "action_id": f"reveal::{step.step_id}" if step else None,
                    "step_id": step.step_id if step else None,
                    "action_type": step.action_type if step else None,
                    "highlight_object_ids": list(step.object_ids if step else ()),
                    "explanation_text": step.learner_text if step else "",
                },
            },
            status_code=200,
        )

    st = DeterministicPresentationState(
        active_plan_index=req.active_plan_index,
        completed_step_ids=tuple(req.completed_step_ids),
        highlighted_object_ids=(),
        shown_explanations=(),
    )
    if req.request_switch_plan is not None or req.request_replay_step_id is not None:
        action = DeterministicModel2BaselineSelector.select_next_action(
            observation=obs,
            presentation_graph=pres,
            interaction_state=st,
            available_plans_count=req.available_plans_count,
            request_switch_plan=req.request_switch_plan,
            request_replay_step_id=req.request_replay_step_id,
        )
        return _no_store({"accepted": True, "reason_code": "ACCEPTED", "action": action}, status_code=200)

    advisor = create_model2_advisor(req.advisor_mode)
    action = advisor.propose_next_step(
        observation=obs,
        presentation_graph=pres,
        interaction_state=st,
        context={"pedagogical_preference": req.pedagogical_preference},
    )
    return _no_store({"accepted": True, "reason_code": "ACCEPTED", "action": action}, status_code=200)


from pydantic import ConfigDict as _DynamicConfigDict


class DynamicAnalyzeTextRequest(BaseModel):
    model_config = _DynamicConfigDict(extra="forbid")

    problem_text: str = Field(..., min_length=1, max_length=4000)
    case_id: str | None = Field(default=None, max_length=120)
    max_plans: int = Field(default=3, ge=1, le=6)
    advisor_mode: str = Field(default="off", max_length=32)
    pedagogical_preference: str = Field(default="synthetic_pedagogical", max_length=64)


@router.post("/analyze-text")
def analyze_text_construction(req: DynamicAnalyzeTextRequest) -> JSONResponse:
    """End-to-end Vietnamese problem -> Source Gate -> Dynamic Planner v2 -> Multi-plan Scene3D."""
    from app.simulation.construction.integration import analyze_text_with_dynamic_construction

    payload = analyze_text_with_dynamic_construction(
        problem_text=req.problem_text,
        case_id=req.case_id,
        max_plans=req.max_plans,
        advisor_mode=req.advisor_mode,
        pedagogical_preference=req.pedagogical_preference,
    )
    status_code = 200 if payload.get("status") == "SERVED" else 422
    return _no_store(payload, status_code=status_code)
