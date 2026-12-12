# -*- coding: utf-8 -*-
"""FastAPI router for verified Dynamic Construction Planner & Model 2 bounded step selection.

Access (owner decision, run `optimized-engine-final-runtime-closure`): these routes are experimental/test surfaces — the
product UI does not call them. `AXO_CONSTRUCTION_ROUTES`:
  `off` (default, also any unknown value) ⇒ 404 before the body is read · `authenticated` ⇒ a logged-in account
  (`accounts.router.get_caller`; guests 401) · `open` ⇒ anyone (tests / E2E only).
Every route reads its body under `MAX_BODY_BYTES`, validates it, and starts a search only under ONE slot of the shared
`admission` controller (full ⇒ 503 `CONSTRUCTION_CAPACITY_EXHAUSTED`, nothing runs); the search then runs in a construction
worker process (`worker_pool`; `AXO_CONSTRUCTION_EXECUTION=inline` keeps it in the threadpool). A client may lower but never raise
the Model 2 advisor (`model2_advisor.effective_advisor_mode`). `AXO_DYNAMIC_CONSTRUCTION_MODE` is a DIFFERENT flag: it
only controls the `/api/analyze` attachment.
"""
from __future__ import annotations

import json
import os
from typing import Any

from fastapi import APIRouter, Cookie, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, ValidationError

from . import admission
from .bridge import bridge_verified_facts_to_construction_input
from .graph import PresentationStep, PresentationStepGraph
from .model2_advisor import (
    CLIENT_SELECTABLE_ADVISOR_MODES,
    DeterministicModel2BaselineSelector,
    DeterministicPresentationState,
    Model2ActionCandidate,
    Model2Observation,
    build_model2_observation,
    create_model2_advisor,
    effective_advisor_mode,
    validate_model2_action,
)
from .planner import DynamicConstructionPlanner, SearchBudget
from .policy import plan_for_advisor_mode
from .presentation_adapter import compile_multiplan_scene3d_bundle, compile_proof_graph_to_scene3d
from .verifier import verify_full_proof_and_scene

router = APIRouter(prefix="/construction", tags=["simulation-construction"])


ROUTES_MODES = frozenset({"off", "authenticated", "open"})
MAX_BODY_BYTES = 64 * 1024
MAX_JSON_DEPTH = 24
MAX_FACTS = 64


def routes_mode() -> str:
    raw = (os.getenv("AXO_CONSTRUCTION_ROUTES") or "off").strip().lower()
    return raw if raw in ROUTES_MODES else "off"


class DynamicConstructionPlanRequest(BaseModel):
    case_id: str = Field(default="api_request", min_length=1, max_length=128)
    problem_text: str = Field(min_length=1, max_length=4000)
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


def _plan_impl(req: DynamicConstructionPlanRequest) -> JSONResponse:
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

    adv_mode = effective_advisor_mode(req.advisor_mode)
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

    bundle = compile_multiplan_scene3d_bundle(bridge_res.frame, res.plans, deduplicate_isomorphic=True)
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


def _select_impl(req: ConstructionStepSelectRequest) -> JSONResponse:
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

    advisor = create_model2_advisor(effective_advisor_mode(req.advisor_mode))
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


def _analyze_text_impl(req: DynamicAnalyzeTextRequest) -> JSONResponse:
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


# ---------------------------------------------------------------------------------------------------------------------
# Public endpoints: gate → (auth) → bounded body → validation → admission slot → work in the threadpool.
# ---------------------------------------------------------------------------------------------------------------------
_CAPACITY_MSG = "Hệ thống dựng hình đang bận xử lý các bài khác. Em hãy thử lại sau ít giây."


_TIMEOUT_MSG = "Dựng hình cho bài này mất quá nhiều thời gian. Em hãy thử gửi lại sau ít giây."
_WORKER_MSG = "Bộ dựng hình tạm thời gặp sự cố và đang khởi động lại. Em hãy thử lại sau ít giây."


def _capacity_exhausted() -> JSONResponse:
    return _infra_error(503, admission.CapacityExhausted.code, _CAPACITY_MSG)


def _infra_error(status: int, reason_code: str, msg: str) -> JSONResponse:
    """Same shape as `main._hybrid_infra_error`: an infrastructure condition, never a mathematical refusal."""
    return JSONResponse(
        status_code=status,
        headers={"Cache-Control": "no-store", "Retry-After": "1"},
        content={
            "error": msg,
            "reason_code": reason_code,
            "failure_kind": "INFRASTRUCTURE_FAILURE",
            "failure_dimension": "INFRASTRUCTURE_AVAILABILITY",
            "taxonomy_class": "INFRASTRUCTURE_UNAVAILABLE",
        },
    )


def _check_authenticated_caller(algosim_session: str | None) -> JSONResponse | None:
    """Xác thực bắt buộc theo `accounts.router.get_caller` + `require_user()` + bảo trì (F-09, F-10)."""
    from app.accounts.router import enforce_not_in_maintenance, get_caller

    gen = get_caller(algosim_session)
    try:
        caller = next(gen)
        try:
            user = caller.require_user()
            enforce_not_in_maintenance(caller.db, user)
            return None
        except HTTPException as exc:
            headers = dict(exc.headers or {})
            headers["Cache-Control"] = "no-store"
            if exc.status_code == 401:
                return JSONResponse(
                    status_code=401,
                    content={"error": str(exc.detail), "reason_code": "AUTHENTICATION_REQUIRED"},
                    headers=headers,
                )
            if exc.status_code == 403 and headers.get("X-Axo-Error-Code") == "PASSWORD_CHANGE_REQUIRED":
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": str(exc.detail),
                        "detail": str(exc.detail),
                        "errorCode": "PASSWORD_CHANGE_REQUIRED",
                        "reason_code": "PASSWORD_CHANGE_REQUIRED",
                    },
                    headers=headers,
                )
            if exc.status_code == 503:
                return JSONResponse(
                    status_code=503,
                    content={
                        "error": str(exc.detail),
                        "detail": str(exc.detail),
                        "reason_code": "maintenance_mode",
                    },
                    headers=headers,
                )
            return JSONResponse(
                status_code=exc.status_code,
                content={"error": str(exc.detail), "reason_code": "AUTHORIZATION_FAILED"},
                headers=headers,
            )
    finally:
        gen.close()


def _depth(v: Any, d: int = 0) -> int:
    if d > MAX_JSON_DEPTH:
        return d
    if isinstance(v, dict):
        return max((_depth(x, d + 1) for x in v.values()), default=d + 1)
    if isinstance(v, list):
        return max((_depth(x, d + 1) for x in v), default=d + 1)
    return d


async def _admit_request(request: Request, algosim_session: str | None, model: type[BaseModel]) -> BaseModel | JSONResponse:
    """Everything that must happen BEFORE any expensive work, cheapest first."""
    from starlette.concurrency import run_in_threadpool

    mode = routes_mode()
    if mode == "off":
        return JSONResponse(status_code=404, content={"detail": "Not Found"}, headers={"Cache-Control": "no-store"})
    if mode == "authenticated":
        auth_refusal = await run_in_threadpool(_check_authenticated_caller, algosim_session)
        if auth_refusal is not None:
            return auth_refusal
    declared = request.headers.get("content-length")
    if declared is not None and (not declared.isdigit() or int(declared) > MAX_BODY_BYTES):
        return _no_store({"error": "Yêu cầu quá lớn.", "reason_code": "REQUEST_TOO_LARGE"}, status_code=413)
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BODY_BYTES:
            return _no_store({"error": "Yêu cầu quá lớn.", "reason_code": "REQUEST_TOO_LARGE"}, status_code=413)
    try:
        data = json.loads(bytes(body) or b"null")
    except (ValueError, UnicodeDecodeError):
        return _no_store({"accepted": False, "reason_code": "INVALID_PAYLOAD", "detail": "body is not JSON"}, status_code=422)
    if not isinstance(data, dict) or _depth(data) > MAX_JSON_DEPTH:
        return _no_store({"accepted": False, "reason_code": "INVALID_PAYLOAD", "detail": "body must be a JSON object of bounded depth"}, status_code=422)
    facts = (data.get("raw_facts_payload") or {}).get("facts") if isinstance(data.get("raw_facts_payload"), dict) else None
    if isinstance(facts, list) and len(facts) > MAX_FACTS:
        return _no_store({"accepted": False, "reason_code": "INVALID_PAYLOAD", "detail": f"at most {MAX_FACTS} facts"}, status_code=422)
    try:
        return model.model_validate(data)
    except ValidationError as exc:
        return _no_store({"accepted": False, "reason_code": "INVALID_PAYLOAD", "detail": exc.errors(include_url=False, include_input=False)}, status_code=422)


_ROUTE_IMPLS = {"plan": "_plan_impl", "analyze-text": "_analyze_text_impl", "select": "_select_impl"}


def _route_work(kind: str, req: BaseModel) -> tuple[bytes, int]:
    """One route's unchanged implementation, in a construction worker (or inline): its JSON body + status code."""
    resp = globals()[_ROUTE_IMPLS[kind]](req)
    return bytes(resp.body), resp.status_code


async def _run_admitted(kind: str, req: BaseModel) -> Response:
    from concurrent.futures.process import BrokenProcessPool

    try:
        body, status = await admission.controller().execute_async(_route_work, kind, req)
    except admission.CapacityExhausted:
        return _capacity_exhausted()
    except admission.DeadlineExceeded:
        return _infra_error(504, admission.DeadlineExceeded.code, _TIMEOUT_MSG)
    except BrokenProcessPool:  # a worker died; the next job gets a fresh executor
        return _infra_error(503, "CONSTRUCTION_WORKER_FAILURE", _WORKER_MSG)
    return Response(content=body, status_code=status, media_type="application/json", headers={"Cache-Control": "no-store"})


@router.post("/plan")
async def plan_verified_construction(request: Request, algosim_session: str | None = Cookie(default=None)) -> JSONResponse:
    """Run Source Gate -> Dynamic Construction Planner -> L0–L4 -> Multi-plan Scene3D bundle (one admission slot)."""
    req = await _admit_request(request, algosim_session, DynamicConstructionPlanRequest)
    return req if isinstance(req, JSONResponse) else await _run_admitted("plan", req)


@router.post("/analyze-text")
async def analyze_text_construction(request: Request, algosim_session: str | None = Cookie(default=None)) -> JSONResponse:
    """End-to-end Vietnamese problem -> Source Gate -> Dynamic Planner v2 -> Multi-plan Scene3D (one admission slot)."""
    req = await _admit_request(request, algosim_session, DynamicAnalyzeTextRequest)
    return req if isinstance(req, JSONResponse) else await _run_admitted("analyze-text", req)


@router.post("/step/select")
async def select_verified_construction_step(request: Request, algosim_session: str | None = Cookie(default=None)) -> JSONResponse:
    """Validate an explicit Model 2 action proposal or run bounded advisor selection. No planner search: a slot is
    taken only when the effective advisor is model-backed (`needle3` / `local_llm`, server-enabled only)."""
    from starlette.concurrency import run_in_threadpool

    req = await _admit_request(request, algosim_session, ConstructionStepSelectRequest)
    if isinstance(req, JSONResponse):
        return req
    if req.proposed_action is None and effective_advisor_mode(req.advisor_mode) not in CLIENT_SELECTABLE_ADVISOR_MODES:
        return await _run_admitted("select", req)
    return await run_in_threadpool(_select_impl, req)
