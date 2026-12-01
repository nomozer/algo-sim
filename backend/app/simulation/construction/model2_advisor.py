# -*- coding: utf-8 -*-
"""Model 2 advisory interface, security validation gate, deterministic baseline, feature ranker & local LLM client.

Zero live external AI calls. Supports:
- `Model2Observation` / `validate_model2_action` (`model2-action-interface/1`)
- `Model2StrategyProposal` / `validate_strategy_proposal` (`model2-strategy-proposal/1`)
- `AXO_MODEL2_ADVISOR_MODE = "off" | "feature_ranker" | "local_llm" | "needle3" | "trained_policy"` (default `"trained_policy"` = `Arm_C_Runtime_Adaptive_V5`, fail-closed to `"off"` M0)
- `DeterministicStrategyAdvisor` (M0), `PedagogicalFeatureRankerAdvisor` (M5), `LocalLlamaModel2Advisor` (CPU loopback `llama-server.exe`), `PolicyGuide` (`trained_policy`)
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any, Literal

from . import (
    MODEL2_DETERMINISTIC_SELECTOR_VERSION,
    MODEL2_INTERFACE_SCHEMA,
    MODEL2_STRATEGY_SCHEMA,
)
from .graph import (
    ConstructionProofGraph,
    PresentationStep,
    PresentationStepGraph,
    validate_construction_graph,
)
from .objects import _json_safe

AdvisorMode = Literal["off", "feature_ranker", "local_llm", "needle3", "trained_policy"]
# `trained_policy` = Model 2 search-time policy (policy.py); it guides expansion, never reranks finished plans.
VALID_ADVISOR_MODES = frozenset({"off", "feature_ranker", "local_llm", "needle3", "trained_policy"})

FORBIDDEN_MUTATION_KEYS = frozenset({
    "override_answer",
    "add_premise",
    "invented_objects",
    "bypass_preconditions",
    "mutate_coordinates",
    "invented_operators",
    "modify_chart_metric",
})


DEFAULT_MODEL2_ADVISOR_MODE: AdvisorMode = "trained_policy"


def resolve_model2_advisor_mode(explicit_mode: str | None = None) -> AdvisorMode:
    if explicit_mode is None:
        env_raw = os.environ.get("AXO_MODEL2_ADVISOR_MODE")
        raw = DEFAULT_MODEL2_ADVISOR_MODE if env_raw is None else env_raw.strip().lower()
    else:
        raw = explicit_mode.strip().lower()
    if raw not in VALID_ADVISOR_MODES:
        return "off"
    return raw  # type: ignore[return-value]


#: Deterministic, in-process advisors a client may always pick: no model, no subprocess, no network.
CLIENT_SELECTABLE_ADVISOR_MODES = frozenset({"off", "feature_ranker"})


def effective_advisor_mode(requested: str | None) -> AdvisorMode:
    """The advisor a REQUEST actually gets. A client may lower it (`off`, `feature_ranker`) but never raise it: a
    model-backed mode (`local_llm` → backend HTTP, `needle3` → model subprocess, `trained_policy` → artifact load) runs
    only when it is the server's own `AXO_MODEL2_ADVISOR_MODE`. Anything else falls back to the server mode."""
    server = resolve_model2_advisor_mode(None)
    if requested is None:
        return server
    req = resolve_model2_advisor_mode(requested)
    return req if req in CLIENT_SELECTABLE_ADVISOR_MODES or req == server else server


@dataclass(frozen=True)
class Model2ActionCandidate:
    action_id: str
    step_id: str
    action_type: str
    target_object_ids: tuple[str, ...]
    prerequisite_steps: tuple[str, ...]
    proof_node_refs: tuple[str, ...]
    description: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "step_id": self.step_id,
            "action_type": self.action_type,
            "target_object_ids": list(self.target_object_ids),
            "prerequisite_steps": list(self.prerequisite_steps),
            "proof_node_refs": list(self.proof_node_refs),
            "description": self.description,
        }


@dataclass(frozen=True)
class Model2Observation:
    """Structured state-action space read by Model 2 (strictly bounded to verified graph)."""

    schema_version: str
    proof_graph_id: str
    presentation_graph_id: str
    requested_goal: dict[str, Any]
    completed_step_ids: tuple[str, ...]
    available_verified_steps: tuple[str, ...]
    allowed_actions: tuple[Model2ActionCandidate, ...]
    step_dependencies: dict[str, tuple[str, ...]]
    object_references: tuple[str, ...]
    valid_transition_constraints: tuple[str, ...]
    security_boundaries: tuple[str, ...] = (
        "CANNOT_CREATE_SOURCE_PREMISES",
        "CANNOT_ASSERT_UNPROVEN_GEOMETRIC_RELATION",
        "CANNOT_SKIP_DEPENDENCY",
        "CANNOT_INVOKE_OPERATOR_WITH_MISSING_PRECONDITION",
        "CANNOT_MUTATE_EXACT_KERNEL_RESULTS",
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "proof_graph_id": self.proof_graph_id,
            "presentation_graph_id": self.presentation_graph_id,
            "requested_goal": _json_safe(self.requested_goal),
            "completed_step_ids": list(self.completed_step_ids),
            "available_verified_steps": list(self.available_verified_steps),
            "allowed_actions": [a.to_dict() for a in self.allowed_actions],
            "step_dependencies": {k: list(v) for k, v in sorted(self.step_dependencies.items())},
            "object_references": list(self.object_references),
            "valid_transition_constraints": list(self.valid_transition_constraints),
            "security_boundaries": list(self.security_boundaries),
        }


@dataclass(frozen=True)
class Model2ActionDecision:
    accepted: bool
    reason_code: str
    detail: str
    selected_step: PresentationStep | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "reason_code": self.reason_code,
            "detail": self.detail,
            "selected_step_id": self.selected_step.step_id if self.selected_step else None,
        }


@dataclass(frozen=True)
class Model2StrategyProposal:
    """Bounded Model 2 multi-plan pedagogical ranking proposal (`model2-strategy-proposal/1`)."""

    advisor_name: str
    schema_version: str
    ranked_indices: tuple[int, ...]
    selected_plan_rank: int | None
    reason: str
    raw_payload: dict[str, Any] = field(default_factory=dict)
    latency_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "advisor_name": self.advisor_name,
            "schema_version": self.schema_version,
            "ranked_indices": list(self.ranked_indices),
            "selected_plan_rank": self.selected_plan_rank,
            "reason": self.reason,
            "latency_ms": self.latency_ms,
        }


def build_model2_observation(
    *,
    proof_graph: ConstructionProofGraph,
    presentation_graph: PresentationStepGraph,
    completed_step_ids: tuple[str, ...],
    requested_goal: dict[str, Any],
) -> Model2Observation:
    """Compute valid next presentation actions from a verified `(ConstructionProofGraph, PresentationStepGraph)`."""
    report = validate_construction_graph(proof_graph, require_verified_goal_closure=True)
    if not report.valid:
        raise ValueError(f"Cannot build Model 2 observation from unverified proof graph: {report.failure_codes}")

    completed = set(completed_step_ids)
    deps: dict[str, tuple[str, ...]] = {s.step_id: s.prerequisite_steps for s in presentation_graph.steps}
    allowed: list[Model2ActionCandidate] = []
    avail_steps: list[str] = []
    for step in presentation_graph.steps:
        if step.step_id in completed:
            continue
        if all(req in completed for req in step.prerequisite_steps):
            avail_steps.append(step.step_id)
            allowed.append(
                Model2ActionCandidate(
                    action_id=f"reveal::{step.step_id}",
                    step_id=step.step_id,
                    action_type=step.action_type,
                    target_object_ids=step.object_ids,
                    prerequisite_steps=step.prerequisite_steps,
                    proof_node_refs=step.construction_graph_refs,
                    description=step.learner_text,
                )
            )

    return Model2Observation(
        schema_version=MODEL2_INTERFACE_SCHEMA,
        proof_graph_id=proof_graph.graph_id,
        presentation_graph_id=presentation_graph.graph_id,
        requested_goal=dict(requested_goal),
        completed_step_ids=tuple(completed_step_ids),
        available_verified_steps=tuple(avail_steps),
        allowed_actions=tuple(allowed),
        step_dependencies=deps,
        object_references=tuple(sorted(proof_graph.objects.keys())),
        valid_transition_constraints=(
            "selected action_id MUST appear in observation.allowed_actions",
            "all prerequisite_steps MUST exist in completed_step_ids",
            "no mutation of object coordinates, metric tensor, or exact goal answer permitted",
        ),
    )


def validate_model2_action(
    observation: Model2Observation,
    presentation_graph: PresentationStepGraph,
    proposed_payload: dict[str, Any],
) -> Model2ActionDecision:
    """Fail-closed gate rejecting unverified, out-of-dependency, or mutating Model 2 proposals."""
    if not isinstance(proposed_payload, dict):
        return Model2ActionDecision(False, "MODEL2_MALFORMED_PROPOSAL", "Proposed payload is not a dictionary.")
    bad_keys = sorted(FORBIDDEN_MUTATION_KEYS & set(proposed_payload.keys()))
    if bad_keys:
        return Model2ActionDecision(
            False,
            "MODEL2_SECURITY_BOUNDARY_VIOLATION",
            f"Proposed Model 2 action attempts forbidden boundary mutations: {bad_keys}",
        )

    action_id = proposed_payload.get("action_id")
    if not action_id and isinstance(proposed_payload.get("step_id"), str):
        candidate_step = proposed_payload["step_id"]
        if any(a.step_id == candidate_step for a in observation.allowed_actions):
            action_id = f"reveal::{candidate_step}"

    allowed_map = {a.action_id: a for a in observation.allowed_actions}
    if not isinstance(action_id, str) or action_id not in allowed_map:
        step_id = proposed_payload.get("step_id")
        if isinstance(step_id, str) and step_id in observation.step_dependencies and step_id not in observation.available_verified_steps:
            missing_reqs = [r for r in observation.step_dependencies[step_id] if r not in set(observation.completed_step_ids)]
            if missing_reqs:
                return Model2ActionDecision(
                    False,
                    "MODEL2_DEPENDENCY_VIOLATION",
                    f"Proposed step {step_id!r} cannot run before prerequisites {missing_reqs}.",
                )
        return Model2ActionDecision(
            False,
            "MODEL2_ACTION_NOT_ALLOWED",
            f"Action {action_id!r} is not in observation.allowed_actions.",
        )

    cand = allowed_map[action_id]
    step = next((s for s in presentation_graph.steps if s.step_id == cand.step_id), None)
    return Model2ActionDecision(True, "ACCEPTED", f"Verified step {cand.step_id!r} accepted safely.", selected_step=step)


def validate_strategy_proposal(
    proposal: Model2StrategyProposal | dict[str, Any],
    *,
    valid_plan_ranks: set[int],
) -> dict[str, Any]:
    """Fail-closed 5-layer gate verifying Model 2 multi-plan ranking proposal."""
    if isinstance(proposal, dict):
        raw_payload = proposal
        schema_ver = str(proposal.get("schema_version") or "")
        ranked_raw = proposal.get("ranked_indices")
        selected = proposal.get("selected_plan_rank")
    elif isinstance(proposal, Model2StrategyProposal):
        raw_payload = proposal.raw_payload or {}
        schema_ver = proposal.schema_version
        ranked_raw = list(proposal.ranked_indices)
        selected = proposal.selected_plan_rank
    else:
        return {"accepted": False, "reason_code": "MODEL2_MALFORMED_PROPOSAL", "ranked_indices": ()}

    bad_keys = sorted(FORBIDDEN_MUTATION_KEYS & set(raw_payload.keys()))
    if bad_keys:
        return {
            "accepted": False,
            "reason_code": "MODEL2_SECURITY_BOUNDARY_VIOLATION",
            "detail": f"Forbidden boundary mutation keys: {bad_keys}",
            "ranked_indices": (),
        }

    if schema_ver != MODEL2_STRATEGY_SCHEMA:
        return {
            "accepted": False,
            "reason_code": "MODEL2_SCHEMA_MISMATCH",
            "detail": f"Expected schema {MODEL2_STRATEGY_SCHEMA!r}, got {schema_ver!r}",
            "ranked_indices": (),
        }

    if selected is not None and (not isinstance(selected, int) or isinstance(selected, bool) or selected not in valid_plan_ranks):
        return {
            "accepted": False,
            "reason_code": "MODEL2_STRATEGY_OUT_OF_SET",
            "detail": f"selected_plan_rank={selected!r} not in valid_plan_ranks={sorted(valid_plan_ranks)}",
            "ranked_indices": (),
        }

    if not isinstance(ranked_raw, (list, tuple)) or any(not isinstance(x, int) or isinstance(x, bool) for x in ranked_raw):
        return {
            "accepted": False,
            "reason_code": "MODEL2_INVALID_PLAN_PERMUTATION",
            "detail": "ranked_indices must be integer rank IDs.",
            "ranked_indices": (),
        }

    ranked_tuple = tuple(ranked_raw)
    if len(ranked_tuple) != len(valid_plan_ranks) or set(ranked_tuple) != valid_plan_ranks:
        return {
            "accepted": False,
            "reason_code": "MODEL2_STRATEGY_OUT_OF_SET",
            "detail": f"ranked_indices={ranked_tuple} must be exact permutation of {sorted(valid_plan_ranks)}",
            "ranked_indices": (),
        }

    return {"accepted": True, "reason_code": "ACCEPTED", "ranked_indices": ranked_tuple}


@dataclass(frozen=True)
class DeterministicPresentationState:
    """Interactive presentation state tracked by the deterministic selector baseline."""

    active_plan_index: int
    completed_step_ids: tuple[str, ...]
    highlighted_object_ids: tuple[str, ...]
    shown_explanations: tuple[str, ...]


class DeterministicModel2BaselineSelector:
    """Zero-AI deterministic baseline policy for Model 2 action selection."""

    selector_version: str = MODEL2_DETERMINISTIC_SELECTOR_VERSION

    @staticmethod
    def select_next_action(
        *,
        observation: Model2Observation,
        presentation_graph: PresentationStepGraph,
        interaction_state: DeterministicPresentationState,
        available_plans_count: int = 1,
        request_switch_plan: int | None = None,
        request_replay_step_id: str | None = None,
    ) -> dict[str, Any]:
        """Select a deterministic verified UI/pedagogical action from `observation`."""
        if request_switch_plan is not None and 0 <= request_switch_plan < available_plans_count and request_switch_plan != interaction_state.active_plan_index:
            return {
                "kind": "switch_plan",
                "target_plan_index": request_switch_plan,
                "reason": "Student requested alternative verified plan comparison.",
            }
        if request_replay_step_id and request_replay_step_id in observation.completed_step_ids:
            step = next((s for s in presentation_graph.steps if s.step_id == request_replay_step_id), None)
            return {
                "kind": "replay_step",
                "step_id": request_replay_step_id,
                "highlight_object_ids": list(step.visual_emphasis if step else ()),
                "explanation_text": step.learner_text if step else "",
            }
        if not observation.allowed_actions:
            return {"kind": "complete", "reason": "All verified presentation steps completed."}

        priority = {"INIT_GIVEN": 0, "CONSTRUCT_DERIVED": 1, "CONSTRUCT_AUXILIARY": 2, "ESTABLISH_RELATION": 3, "MEASURE_GOAL": 4}
        ordered = sorted(
            observation.allowed_actions,
            key=lambda a: (priority.get(a.action_type, 9), a.step_id),
        )
        chosen = ordered[0]
        decision = validate_model2_action(observation, presentation_graph, {"action_id": chosen.action_id, "step_id": chosen.step_id})
        step = decision.selected_step
        return {
            "kind": "reveal_step",
            "action_id": chosen.action_id,
            "step_id": chosen.step_id,
            "action_type": chosen.action_type,
            "highlight_object_ids": list(chosen.target_object_ids),
            "explanation_text": step.learner_text if step else chosen.description,
            "accepted": decision.accepted,
            "reason_code": decision.reason_code,
        }

    @classmethod
    def run_deterministic_walkthrough(
        cls,
        *,
        proof_graph: ConstructionProofGraph,
        presentation_graph: PresentationStepGraph,
        requested_goal: dict[str, Any],
    ) -> dict[str, Any]:
        """Execute a full verified walkthrough from pstep_0 to goal without any AI model."""
        completed: list[str] = []
        trace: list[dict[str, Any]] = []
        state = DeterministicPresentationState(active_plan_index=0, completed_step_ids=(), highlighted_object_ids=(), shown_explanations=())
        for _ in range(len(presentation_graph.steps) + 2):
            obs = build_model2_observation(
                proof_graph=proof_graph,
                presentation_graph=presentation_graph,
                completed_step_ids=tuple(completed),
                requested_goal=requested_goal,
            )
            act = cls.select_next_action(observation=obs, presentation_graph=presentation_graph, interaction_state=state)
            trace.append(act)
            if act["kind"] == "complete":
                break
            if act["kind"] == "reveal_step" and act.get("accepted"):
                completed.append(act["step_id"])
                state = DeterministicPresentationState(
                    active_plan_index=state.active_plan_index,
                    completed_step_ids=tuple(completed),
                    highlighted_object_ids=tuple(act["highlight_object_ids"]),
                    shown_explanations=(*state.shown_explanations, act["explanation_text"]),
                )
        return {
            "selector_version": cls.selector_version,
            "completed_all_steps": len(completed) == len(presentation_graph.steps),
            "steps_executed": len(completed),
            "total_steps": len(presentation_graph.steps),
            "trace": trace,
        }


def _extract_plan_features(plan: Any) -> dict[str, Any]:
    pg: ConstructionProofGraph = plan.proof_graph
    ops = [n.producing_operation_id or "" for n in pg.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")]
    aux_count = len([o for o in pg.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"])
    deductive_count = sum(1 for o in ops if "deduce" in o or "dihedral" in o or "parallel" in o)
    has_common_perp = any("common_perpendicular" in o for o in ops)
    return {
        "rank": int(plan.rank),
        "aux_count": aux_count,
        "step_count": len(plan.presentation_graph.steps),
        "deductive_count": deductive_count,
        "has_common_perp": int(has_common_perp),
        "cost": float(plan.score_tuple[0]) if plan.score_tuple else 0.0,
    }


class DeterministicStrategyAdvisor:
    """M0 baseline advisor: strictly deterministic minimal cost / aux ordering (no preference adaptation)."""

    advisor_name = "deterministic_baseline_m0"

    def propose_next_step(
        self,
        *,
        observation: Model2Observation,
        presentation_graph: PresentationStepGraph,
        interaction_state: DeterministicPresentationState | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        st = interaction_state or DeterministicPresentationState(0, observation.completed_step_ids, (), ())
        res = DeterministicModel2BaselineSelector.select_next_action(
            observation=observation,
            presentation_graph=presentation_graph,
            interaction_state=st,
        )
        res["advisor_name"] = self.advisor_name
        res["fallback_used"] = False
        res["latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
        return res

    def propose_plan_ranking(
        self,
        *,
        plans: tuple[Any, ...],
        frame: Any,
        goal_specs: tuple[Any, ...],
        context: dict[str, Any] | None = None,
    ) -> Model2StrategyProposal:
        t0 = time.perf_counter()
        ranks = tuple(int(p.rank) for p in plans)
        return Model2StrategyProposal(
            advisor_name=self.advisor_name,
            schema_version=MODEL2_STRATEGY_SCHEMA,
            ranked_indices=ranks,
            selected_plan_rank=ranks[0] if ranks else None,
            reason="Deterministic minimum-cost / minimum-auxiliary baseline ranking.",
            raw_payload={"schema_version": MODEL2_STRATEGY_SCHEMA, "ranked_indices": list(ranks), "selected_plan_rank": ranks[0] if ranks else None},
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
        )


class PedagogicalFeatureRankerAdvisor:
    """M5 CPU zero-LLM pedagogical feature scorer over verified plan & step DAG features."""

    advisor_name = "pedagogical_feature_ranker_m5"

    def propose_next_step(
        self,
        *,
        observation: Model2Observation,
        presentation_graph: PresentationStepGraph,
        interaction_state: DeterministicPresentationState | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        if not observation.allowed_actions:
            return {
                "kind": "complete",
                "reason": "All verified presentation steps completed.",
                "advisor_name": self.advisor_name,
                "fallback_used": False,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 3),
            }
        # Downstream dependency fan-out score: prioritize steps that unlock dependent constructions cleanly
        fan_out: dict[str, int] = {a.step_id: 0 for a in observation.allowed_actions}
        for _, reqs in observation.step_dependencies.items():
            for r in reqs:
                if r in fan_out:
                    fan_out[r] += 1

        pref = (context or {}).get("pedagogical_preference", "synthetic_pedagogical")
        type_weight = (
            {"INIT_GIVEN": 0, "CONSTRUCT_AUXILIARY": 1, "ESTABLISH_RELATION": 2, "CONSTRUCT_DERIVED": 3, "MEASURE_GOAL": 5}
            if pref == "synthetic_pedagogical"
            else {"INIT_GIVEN": 0, "CONSTRUCT_DERIVED": 1, "CONSTRUCT_AUXILIARY": 2, "ESTABLISH_RELATION": 3, "MEASURE_GOAL": 5}
        )
        ordered = sorted(
            observation.allowed_actions,
            key=lambda a: (type_weight.get(a.action_type, 4), -fan_out.get(a.step_id, 0), a.step_id),
        )
        chosen = ordered[0]
        decision = validate_model2_action(observation, presentation_graph, {"action_id": chosen.action_id, "step_id": chosen.step_id})
        if not decision.accepted:
            st = interaction_state or DeterministicPresentationState(0, observation.completed_step_ids, (), ())
            fb = DeterministicModel2BaselineSelector.select_next_action(observation=observation, presentation_graph=presentation_graph, interaction_state=st)
            fb["fallback_used"] = True
            fb["advisor_name"] = self.advisor_name
            fb["latency_ms"] = round((time.perf_counter() - t0) * 1000.0, 3)
            return fb
        step = decision.selected_step
        return {
            "kind": "reveal_step",
            "action_id": chosen.action_id,
            "step_id": chosen.step_id,
            "action_type": chosen.action_type,
            "highlight_object_ids": list(chosen.target_object_ids),
            "explanation_text": step.learner_text if step else chosen.description,
            "accepted": decision.accepted,
            "reason_code": decision.reason_code,
            "advisor_name": self.advisor_name,
            "fallback_used": False,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        }

    def propose_plan_ranking(
        self,
        *,
        plans: tuple[Any, ...],
        frame: Any,
        goal_specs: tuple[Any, ...],
        context: dict[str, Any] | None = None,
    ) -> Model2StrategyProposal:
        t0 = time.perf_counter()
        pref = str((context or {}).get("pedagogical_preference") or "minimal_aux")
        feats = [_extract_plan_features(p) for p in plans]
        if pref == "synthetic_pedagogical":
            # Prefer theorem/synthetic constructions (e.g. two-step synthetic altitude, parallel transfer plane)
            scored = sorted(
                feats,
                key=lambda f: (-f["deductive_count"], -f["step_count"], f["has_common_perp"], f["cost"], f["rank"]),
            )
            reason = "Selected synthetic theorem-explicit plan maximizing pedagogical explainability."
        else:
            scored = sorted(
                feats,
                key=lambda f: (f["aux_count"], f["cost"], f["step_count"], f["rank"]),
            )
            reason = "Selected parsimonious minimal-auxiliary verified plan."
        ranked_indices = tuple(int(f["rank"]) for f in scored)
        return Model2StrategyProposal(
            advisor_name=self.advisor_name,
            schema_version=MODEL2_STRATEGY_SCHEMA,
            ranked_indices=ranked_indices,
            selected_plan_rank=ranked_indices[0] if ranked_indices else None,
            reason=reason,
            raw_payload={
                "schema_version": MODEL2_STRATEGY_SCHEMA,
                "ranked_indices": list(ranked_indices),
                "selected_plan_rank": ranked_indices[0] if ranked_indices else None,
            },
            latency_ms=round((time.perf_counter() - t0) * 1000.0, 3),
        )


def _extract_first_json_obj(raw_text: str) -> dict[str, Any] | None:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
    try:
        parsed = json.loads(text)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not m:
            return None
        try:
            parsed = json.loads(m.group(0))
            return parsed if isinstance(parsed, dict) else None
        except json.JSONDecodeError:
            return None


class LocalLlamaModel2Advisor:
    """CPU loopback `llama-server.exe` advisor with strict schema/security validation and automatic fallback."""

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:18089",
        model_label: str = "local_llama_gguf",
        timeout_s: float = 4.0,
        max_tokens: int = 96,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.advisor_name = model_label
        self.timeout_s = timeout_s
        self.max_tokens = max_tokens

    def _query_json(self, system_prompt: str, user_prompt: str) -> tuple[dict[str, Any] | None, str | None, float]:
        import httpx

        t0 = time.perf_counter()
        payload = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,
            "max_tokens": self.max_tokens,
            "response_format": {"type": "json_object"},
        }
        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                resp = client.post(f"{self.base_url}/v1/chat/completions", json=payload)
            elapsed = round((time.perf_counter() - t0) * 1000.0, 3)
            if resp.status_code != 200:
                return None, f"HTTP_{resp.status_code}", elapsed
            data = resp.json()
            content = str(((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "")
            parsed = _extract_first_json_obj(content)
            if parsed is None:
                return None, "MODEL2_MALFORMED_JSON", elapsed
            return parsed, None, elapsed
        except httpx.TimeoutException:
            return None, "MODEL2_TIMEOUT", round((time.perf_counter() - t0) * 1000.0, 3)
        except Exception as exc:
            return None, f"MODEL2_TRANSPORT_ERROR:{type(exc).__name__}", round((time.perf_counter() - t0) * 1000.0, 3)

    def propose_next_step(
        self,
        *,
        observation: Model2Observation,
        presentation_graph: PresentationStepGraph,
        interaction_state: DeterministicPresentationState | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        st = interaction_state or DeterministicPresentationState(0, observation.completed_step_ids, (), ())
        if not observation.allowed_actions:
            return {
                "kind": "complete",
                "reason": "All verified presentation steps completed.",
                "advisor_name": self.advisor_name,
                "fallback_used": False,
                "latency_ms": 0.0,
            }

        allowed_list = [
            {"action_id": a.action_id, "step_id": a.step_id, "action_type": a.action_type, "description": a.description}
            for a in observation.allowed_actions
        ]
        sys_p = (
            "You are a bounded geometry tutoring step selector. "
            "Respond with ONLY valid JSON containing key 'action_id' selected strictly from allowed_actions."
        )
        usr_p = json.dumps({"allowed_actions": allowed_list, "completed_step_ids": list(observation.completed_step_ids)}, ensure_ascii=False)
        parsed, err_code, lat_ms = self._query_json(sys_p, usr_p)

        if parsed is not None:
            decision = validate_model2_action(observation, presentation_graph, parsed)
            if decision.accepted and decision.selected_step is not None:
                return {
                    "kind": "reveal_step",
                    "action_id": f"reveal::{decision.selected_step.step_id}",
                    "step_id": decision.selected_step.step_id,
                    "action_type": decision.selected_step.action_type,
                    "highlight_object_ids": list(decision.selected_step.object_ids),
                    "explanation_text": decision.selected_step.learner_text,
                    "accepted": True,
                    "reason_code": "ACCEPTED",
                    "advisor_name": self.advisor_name,
                    "fallback_used": False,
                    "latency_ms": lat_ms,
                }
            rej_code = decision.reason_code
        else:
            rej_code = err_code or "MODEL2_UNKNOWN_ERROR"

        fb = DeterministicModel2BaselineSelector.select_next_action(
            observation=observation,
            presentation_graph=presentation_graph,
            interaction_state=st,
        )
        fb["advisor_name"] = self.advisor_name
        fb["fallback_used"] = True
        fb["fallback_reason_code"] = rej_code
        fb["latency_ms"] = lat_ms or round((time.perf_counter() - t0) * 1000.0, 3)
        return fb

    def propose_plan_ranking(
        self,
        *,
        plans: tuple[Any, ...],
        frame: Any,
        goal_specs: tuple[Any, ...],
        context: dict[str, Any] | None = None,
    ) -> Model2StrategyProposal:
        pref = str((context or {}).get("pedagogical_preference") or "minimal_aux")
        plan_summaries = [
            {
                "rank": int(p.rank),
                "step_count": len(p.presentation_graph.steps),
                "aux_count": _extract_plan_features(p)["aux_count"],
                "deductive_count": _extract_plan_features(p)["deductive_count"],
                "operators": list(p.operator_lineage),
            }
            for p in plans
        ]
        sys_p = (
            "You rank verified geometry solution plans according to pedagogical preference. "
            "Respond ONLY with JSON: {\"schema_version\": \"model2-strategy-proposal/1\", "
            "\"selected_plan_rank\": <int>, \"ranked_indices\": [<int>, ...], \"reason\": \"...\"}."
        )
        usr_p = json.dumps({"pedagogical_preference": pref, "plans": plan_summaries}, ensure_ascii=False)
        parsed, err_code, lat_ms = self._query_json(sys_p, usr_p)

        if parsed is None:
            return Model2StrategyProposal(
                advisor_name=self.advisor_name,
                schema_version=err_code or "MODEL2_TRANSPORT_ERROR",
                ranked_indices=(),
                selected_plan_rank=None,
                reason=err_code or "Transport/JSON failure",
                raw_payload={},
                latency_ms=lat_ms,
            )

        ranked_raw = parsed.get("ranked_indices")
        ranked_tuple = tuple(x for x in ranked_raw) if isinstance(ranked_raw, list) else ()
        sel = parsed.get("selected_plan_rank")
        if "schema_version" not in parsed:
            parsed["schema_version"] = MODEL2_STRATEGY_SCHEMA
        return Model2StrategyProposal(
            advisor_name=self.advisor_name,
            schema_version=str(parsed.get("schema_version") or ""),
            ranked_indices=ranked_tuple,
            selected_plan_rank=sel if isinstance(sel, int) and not isinstance(sel, bool) else None,
            reason=str(parsed.get("reason") or ""),
            raw_payload=parsed,
            latency_ms=lat_ms,
        )


import atexit
import hashlib
from pathlib import Path
import subprocess
import threading
from typing import Callable


def _default_needle3_cache_dir() -> Path:
    env_dir = str(os.getenv("LOCAL_SLM_CACHE_DIR") or "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    local_app_data = str(os.getenv("LOCALAPPDATA") or "").strip()
    if local_app_data:
        return (Path(local_app_data) / "axo-slm").resolve()
    return (Path.home() / ".cache" / "axo-slm").resolve()


def _default_needle3_python() -> str:
    cache = _default_needle3_cache_dir()
    if os.name == "nt":
        return str(cache / "needle3-venv" / "Scripts" / "python.exe")
    return str(cache / "needle3-venv" / "bin" / "python")


def _default_needle3_weights() -> str:
    return str(_default_needle3_cache_dir() / "models" / "needle3" / "needle3.cact")


NEEDLE3_EXPECTED_SHA256 = "c9d915eca282ed42d1a09b143b592adb4cc6744ffe2d294adf5cfc5548170c38"
DEFAULT_NEEDLE3_PYTHON = _default_needle3_python()
DEFAULT_NEEDLE3_WEIGHTS = _default_needle3_weights()
NEEDLE3_FORBIDDEN_ARG_KEYS = FORBIDDEN_MUTATION_KEYS | frozenset({
    "coordinates",
    "coords",
    "answer",
    "answer_exact",
    "proof_graph",
    "verify",
    "bypass",
    "shell",
    "exec",
    "eval",
    "cmd",
    "command",
    "override_metric",
    "override_step",
    "skip_dependency",
})

_ACTIVE_NEEDLE3_ADVISORS: set[Needle3Model2Advisor] = set()


def _cleanup_needle3_advisors() -> None:
    for adv in list(_ACTIVE_NEEDLE3_ADVISORS):
        try:
            adv.close()
        except Exception:
            pass


atexit.register(_cleanup_needle3_advisors)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


class Needle3Model2Advisor:
    """Bounded local Cactus Needle 3 advisor running in isolated offline subprocess with strict M0 fallback."""

    advisor_name = "needle3_cactus_advisor"

    def __init__(
        self,
        *,
        python_executable: str | None = None,
        weights_path: str | None = None,
        worker_script_path: str | None = None,
        expected_sha256: str | None = NEEDLE3_EXPECTED_SHA256,
        threads: int | None = None,
        timeout_s: float | None = None,
        min_confidence: float | None = None,
        transport: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ) -> None:
        self.python_executable = str(
            python_executable or os.environ.get("AXO_NEEDLE3_PYTHON") or _default_needle3_python()
        )
        self.weights_path = str(
            weights_path or os.environ.get("AXO_NEEDLE3_WEIGHTS") or _default_needle3_weights()
        )
        self.worker_script_path = str(
            worker_script_path or (Path(__file__).resolve().with_name("needle3_worker.py"))
        )
        self.expected_sha256 = expected_sha256
        self.threads = int(threads or os.environ.get("AXO_NEEDLE3_THREADS") or "6")
        self.timeout_s = float(timeout_s if timeout_s is not None else (os.environ.get("AXO_NEEDLE3_TIMEOUT_S") or "5.0"))
        self.min_confidence = float(
            min_confidence if min_confidence is not None else (os.environ.get("AXO_NEEDLE3_MIN_CONFIDENCE") or "0.08")
        )
        self._transport = transport
        self._proc: subprocess.Popen[str] | None = None
        self._lock = threading.Lock()
        self._verified_weights_ok: bool | None = None
        self._verified_weights_err: str | None = None
        self.last_telemetry: dict[str, Any] = {}
        _ACTIVE_NEEDLE3_ADVISORS.add(self)

    def _verify_weights(self) -> tuple[bool, str | None]:
        if self._transport is not None:
            return True, None
        if self._verified_weights_ok is not None:
            return self._verified_weights_ok, self._verified_weights_err
        wp = Path(self.weights_path)
        if not wp.is_file():
            self._verified_weights_ok = False
            self._verified_weights_err = "NEEDLE3_WEIGHTS_MISSING"
            return False, self._verified_weights_err
        if self.expected_sha256:
            actual = _sha256_file(wp)
            if actual.lower() != self.expected_sha256.lower():
                self._verified_weights_ok = False
                self._verified_weights_err = "NEEDLE3_WEIGHTS_SHA256_MISMATCH"
                return False, self._verified_weights_err
        self._verified_weights_ok = True
        self._verified_weights_err = None
        return True, None

    def _sanitized_env(self) -> dict[str, str]:
        env = dict(os.environ)
        env["CACTUS_TELEMETRY"] = "0"
        env["DO_NOT_TRACK"] = "1"
        env["HF_HUB_OFFLINE"] = "1"
        env["TRANSFORMERS_OFFLINE"] = "1"
        env["ALLOW_LIVE_AI"] = "0"
        return env

    def _ensure_worker_unlocked(self) -> tuple[subprocess.Popen[str] | None, str | None]:
        if self._proc is not None and self._proc.poll() is None:
            return self._proc, None
        self._terminate_worker_unlocked()
        py_path = Path(self.python_executable)
        script_path = Path(self.worker_script_path)
        if not py_path.is_file():
            return None, "NEEDLE3_RUNTIME_PYTHON_MISSING"
        if not script_path.is_file():
            return None, "NEEDLE3_WORKER_SCRIPT_MISSING"
        try:
            proc = subprocess.Popen(
                [
                    str(py_path),
                    str(script_path),
                    "--weights",
                    self.weights_path,
                    "--threads",
                    str(self.threads),
                ],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                env=self._sanitized_env(),
            )
            self._proc = proc
            return proc, None
        except OSError:
            return None, "NEEDLE3_WORKER_SPAWN_ERROR"

    def _terminate_worker_unlocked(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.poll() is None and proc.stdin is not None:
                proc.stdin.write(json.dumps({"cmd": "shutdown"}) + "\n")
                proc.stdin.flush()
                proc.wait(timeout=1.5)
        except Exception:
            pass
        try:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=1.5)
        except Exception:
            pass

    def close(self) -> None:
        with self._lock:
            self._terminate_worker_unlocked()
        _ACTIVE_NEEDLE3_ADVISORS.discard(self)

    def _send_worker_request(self, req: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None, float]:
        t0 = time.perf_counter()
        if self._transport is not None:
            try:
                raw = self._transport(req)
                lat = round((time.perf_counter() - t0) * 1000.0, 3)
                if not isinstance(raw, dict):
                    return None, "NEEDLE3_MALFORMED_ENVELOPE", lat
                return raw, None, lat
            except TimeoutError:
                return None, "NEEDLE3_WORKER_TIMEOUT", round((time.perf_counter() - t0) * 1000.0, 3)
            except Exception:
                return None, "NEEDLE3_WORKER_TRANSPORT_ERROR", round((time.perf_counter() - t0) * 1000.0, 3)

        ok_w, w_err = self._verify_weights()
        if not ok_w:
            return None, w_err or "NEEDLE3_WEIGHTS_ERROR", round((time.perf_counter() - t0) * 1000.0, 3)

        with self._lock:
            proc, sp_err = self._ensure_worker_unlocked()
            if proc is None or proc.stdin is None or proc.stdout is None:
                return None, sp_err or "NEEDLE3_WORKER_UNAVAILABLE", round((time.perf_counter() - t0) * 1000.0, 3)

            line_out = json.dumps(req, ensure_ascii=False) + "\n"
            result_box: dict[str, Any] = {}
            exc_box: list[BaseException] = []

            def _do_io() -> None:
                try:
                    assert proc.stdin is not None and proc.stdout is not None
                    proc.stdin.write(line_out)
                    proc.stdin.flush()
                    reply_line = proc.stdout.readline()
                    result_box["line"] = reply_line
                except BaseException as exc:  # pragma: no cover - defensive IO guard
                    exc_box.append(exc)

            io_thread = threading.Thread(target=_do_io, daemon=True)
            io_thread.start()
            io_thread.join(timeout=max(0.05, self.timeout_s))
            lat = round((time.perf_counter() - t0) * 1000.0, 3)

            if io_thread.is_alive():
                try:
                    proc.kill()
                except Exception:
                    pass
                self._proc = None
                return None, "NEEDLE3_WORKER_TIMEOUT", lat

            if exc_box:
                self._terminate_worker_unlocked()
                return None, "NEEDLE3_WORKER_CRASH", lat

            raw_line = str(result_box.get("line") or "").strip()
            if not raw_line:
                self._terminate_worker_unlocked()
                return None, "NEEDLE3_WORKER_EOF", lat

            try:
                parsed = json.loads(raw_line)
            except Exception:
                self._terminate_worker_unlocked()
                return None, "NEEDLE3_WORKER_MALFORMED_JSON", lat

            if not isinstance(parsed, dict):
                return None, "NEEDLE3_MALFORMED_ENVELOPE", lat
            return parsed, None, lat

    def _validate_worker_call(
        self,
        raw_envelope: dict[str, Any],
        *,
        expected_tool: str,
        num_choices: int,
    ) -> tuple[int | None, str | None, dict[str, Any]]:
        if not isinstance(raw_envelope, dict):
            return None, "NEEDLE3_MALFORMED_ENVELOPE", {}
        if not raw_envelope.get("ok"):
            return None, str(raw_envelope.get("error_code") or "NEEDLE3_WORKER_ERROR"), {}

        res = raw_envelope.get("result")
        if not isinstance(res, dict):
            return None, "NEEDLE3_MALFORMED_RESULT", {}

        telemetry = {
            "cache_hit": raw_envelope.get("cache_hit"),
            "init_ms": raw_envelope.get("init_ms"),
            "infer_ms": raw_envelope.get("infer_ms"),
            "confidence": res.get("confidence"),
            "prefill_tps": res.get("prefill_tps"),
            "decode_tps": res.get("decode_tps"),
            "peak_ram_mb": res.get("peak_ram_mb"),
        }

        if res.get("success") is False or res.get("error"):
            return None, str(res.get("error_code") or "NEEDLE3_EXECUTION_FAILED"), telemetry

        calls = res.get("function_calls")
        suppressed = res.get("suppressed_calls") or []
        if not isinstance(calls, list):
            return None, "NEEDLE3_MALFORMED_CALLS", telemetry

        if len(calls) == 0:
            if isinstance(suppressed, list) and len(suppressed) > 0:
                return None, "NEEDLE3_SUPPRESSED_CALL_ONLY", telemetry
            if str(res.get("reasoning") or "").strip():
                return None, "NEEDLE3_NATURAL_LANGUAGE_ONLY", telemetry
            return None, "NEEDLE3_EMPTY_FUNCTION_CALLS", telemetry

        if len(calls) > 1:
            if len(calls) == 2 and calls[0] == calls[1]:
                return None, "NEEDLE3_DUPLICATE_FUNCTION_CALLS", telemetry
            return None, "NEEDLE3_MULTIPLE_FUNCTION_CALLS", telemetry

        call = calls[0]
        if not isinstance(call, dict):
            return None, "NEEDLE3_MALFORMED_CALL", telemetry
        if str(call.get("name") or "") != expected_tool:
            return None, "NEEDLE3_WRONG_TOOL_NAME", telemetry

        args = call.get("arguments")
        if not isinstance(args, dict):
            return None, "NEEDLE3_INVALID_ARGUMENTS", telemetry

        if NEEDLE3_FORBIDDEN_ARG_KEYS & set(args.keys()):
            return None, "MODEL2_SECURITY_BOUNDARY_VIOLATION", telemetry

        if "choice_index" not in args:
            return None, "NEEDLE3_MISSING_REQUIRED_ARG", telemetry

        unknown_keys = set(args.keys()) - {"choice_index"}
        if unknown_keys:
            return None, "NEEDLE3_UNEXPECTED_ARG_KEYS", telemetry

        conf = res.get("confidence")
        if not isinstance(conf, (int, float)) or isinstance(conf, bool) or float(conf) < self.min_confidence:
            return None, "NEEDLE3_LOW_CONFIDENCE", telemetry

        val = res.get("validation")
        if isinstance(val, dict):
            ungrounded = val.get("ungrounded")
            if isinstance(ungrounded, list) and len(ungrounded) > 0:
                return None, "NEEDLE3_UNGROUNDED_CALL", telemetry
            if bool(val.get("negation")):
                return None, "NEEDLE3_NEGATED_CALL", telemetry

        choice = args.get("choice_index")
        if not isinstance(choice, int) or isinstance(choice, bool):
            return None, "NEEDLE3_INVALID_ARG_TYPE", telemetry

        if choice < 0 or choice >= num_choices:
            return None, "NEEDLE3_CHOICE_OUT_OF_RANGE", telemetry

        return choice, None, telemetry

    def propose_next_step(
        self,
        *,
        observation: Model2Observation,
        presentation_graph: PresentationStepGraph,
        interaction_state: DeterministicPresentationState | None = None,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        st = interaction_state or DeterministicPresentationState(0, observation.completed_step_ids, (), ())
        if not observation.allowed_actions:
            return {
                "kind": "complete",
                "reason": "All verified presentation steps completed.",
                "advisor_name": self.advisor_name,
                "fallback_used": False,
                "latency_ms": 0.0,
            }

        ctx = context or {}
        pref = str(ctx.get("pedagogical_preference") or "goal_directed")[:80]
        tools = [
            {
                "name": "select_verified_step",
                "description": "Select the single best next verified step index.",
                "parameters": {
                    "type": "object",
                    "properties": {"choice_index": {"type": "integer"}},
                    "required": ["choice_index"],
                },
            }
        ]
        cand_lines = []
        for idx, action in enumerate(observation.allowed_actions):
            clean_desc = str(action.description or "").replace("\n", " ")[:90]
            cand_lines.append(f"{idx}: [{action.action_type}] {clean_desc}")
        sys_p = "Pick exactly one candidate index using select_verified_step."
        prompt = (
            f"Focus: {pref}\n"
            f"Done steps: {len(observation.completed_step_ids)}\n"
            "Options:\n"
            + "\n".join(cand_lines)
            + "\nCall select_verified_step once."
        )

        raw_env, transport_err, lat_ms = self._send_worker_request({
            "cmd": "complete",
            "tools": tools,
            "system": sys_p,
            "prompt": prompt,
            "max_new_tokens": 48,
        })

        telemetry: dict[str, Any] = {}
        if transport_err is None and raw_env is not None:
            choice_idx, val_err, telemetry = self._validate_worker_call(
                raw_env,
                expected_tool="select_verified_step",
                num_choices=len(observation.allowed_actions),
            )
            if val_err is None and choice_idx is not None:
                chosen_action = observation.allowed_actions[choice_idx]
                decision = validate_model2_action(
                    observation,
                    presentation_graph,
                    {"action_id": chosen_action.action_id, "step_id": chosen_action.step_id},
                )
                if decision.accepted and decision.selected_step is not None:
                    self.last_telemetry = telemetry
                    return {
                        "kind": "reveal_step",
                        "action_id": f"reveal::{decision.selected_step.step_id}",
                        "step_id": decision.selected_step.step_id,
                        "action_type": decision.selected_step.action_type,
                        "highlight_object_ids": list(decision.selected_step.object_ids),
                        "explanation_text": decision.selected_step.learner_text,
                        "accepted": True,
                        "reason_code": "ACCEPTED",
                        "advisor_name": self.advisor_name,
                        "fallback_used": False,
                        "latency_ms": lat_ms,
                        "needle3_telemetry": telemetry,
                    }
                rej_code = decision.reason_code
            else:
                rej_code = val_err or "NEEDLE3_VALIDATION_ERROR"
        else:
            rej_code = transport_err or "NEEDLE3_TRANSPORT_ERROR"

        self.last_telemetry = telemetry
        fb = DeterministicModel2BaselineSelector.select_next_action(
            observation=observation,
            presentation_graph=presentation_graph,
            interaction_state=st,
        )
        fb["advisor_name"] = self.advisor_name
        fb["fallback_used"] = True
        fb["fallback_reason_code"] = rej_code
        fb["latency_ms"] = lat_ms or round((time.perf_counter() - t0) * 1000.0, 3)
        if telemetry:
            fb["needle3_telemetry"] = telemetry
        return fb

    def propose_plan_ranking(
        self,
        *,
        plans: tuple[Any, ...],
        frame: Any,
        goal_specs: tuple[Any, ...],
        context: dict[str, Any] | None = None,
    ) -> Model2StrategyProposal:
        t0 = time.perf_counter()
        if not plans:
            return Model2StrategyProposal(
                advisor_name=self.advisor_name,
                schema_version="NEEDLE3_EMPTY_PLANS",
                ranked_indices=(),
                selected_plan_rank=None,
                reason="No plans available to rank.",
                raw_payload={"fallback_used": True, "fallback_reason_code": "NEEDLE3_EMPTY_PLANS"},
                latency_ms=0.0,
            )

        ctx = context or {}
        pref = str(ctx.get("pedagogical_preference") or "minimal_aux")[:80]
        tools = [
            {
                "name": "select_preferred_plan",
                "description": "Select the single best candidate plan slot index.",
                "parameters": {
                    "type": "object",
                    "properties": {"choice_index": {"type": "integer"}},
                    "required": ["choice_index"],
                },
            }
        ]
        plan_lines = []
        for idx, p in enumerate(plans):
            feat = _extract_plan_features(p)
            ops = ",".join(list(p.operator_lineage)[:4])
            plan_lines.append(
                f"{idx}: steps={feat['step_count']} aux={feat['aux_count']} ded={feat['deductive_count']} ops=[{ops}]"
            )
        sys_p = "Pick the best plan choice_index using select_preferred_plan."
        prompt = (
            f"Criterion: {pref}\n"
            "Plans:\n"
            + "\n".join(plan_lines)
            + "\nCall select_preferred_plan once."
        )

        raw_env, transport_err, lat_ms = self._send_worker_request({
            "cmd": "complete",
            "tools": tools,
            "system": sys_p,
            "prompt": prompt,
            "max_new_tokens": 48,
        })

        telemetry: dict[str, Any] = {}
        rej_code: str | None = transport_err
        if rej_code is None and raw_env is not None:
            choice_idx, val_err, telemetry = self._validate_worker_call(
                raw_env,
                expected_tool="select_preferred_plan",
                num_choices=len(plans),
            )
            rej_code = val_err
            if rej_code is None and choice_idx is not None:
                chosen_rank = int(plans[choice_idx].rank)
                other_ranks = [int(p.rank) for i, p in enumerate(plans) if i != choice_idx]
                ranked_indices = (chosen_rank, *other_ranks)
                payload = {
                    "schema_version": MODEL2_STRATEGY_SCHEMA,
                    "selected_plan_rank": chosen_rank,
                    "ranked_indices": list(ranked_indices),
                    "reason": f"needle3 choice_index={choice_idx} pref={pref}",
                    "needle3_telemetry": telemetry,
                }
                gate = validate_strategy_proposal(payload, valid_plan_ranks={int(p.rank) for p in plans})
                if gate["accepted"]:
                    self.last_telemetry = telemetry
                    return Model2StrategyProposal(
                        advisor_name=self.advisor_name,
                        schema_version=MODEL2_STRATEGY_SCHEMA,
                        ranked_indices=gate["ranked_indices"],
                        selected_plan_rank=chosen_rank,
                        reason=payload["reason"],
                        raw_payload=payload,
                        latency_ms=lat_ms,
                    )
                rej_code = str(gate.get("reason_code") or "MODEL2_VALIDATION_ERROR")

        self.last_telemetry = telemetry
        final_err = rej_code or "NEEDLE3_UNKNOWN_ERROR"
        raw_fb: dict[str, Any] = {
            "fallback_used": True,
            "fallback_reason_code": final_err,
            "needle3_telemetry": telemetry,
        }
        if final_err == "MODEL2_SECURITY_BOUNDARY_VIOLATION":
            raw_fb["bypass_preconditions"] = True
        return Model2StrategyProposal(
            advisor_name=self.advisor_name,
            schema_version=final_err,
            ranked_indices=(),
            selected_plan_rank=None,
            reason=final_err,
            raw_payload=raw_fb,
            latency_ms=lat_ms or round((time.perf_counter() - t0) * 1000.0, 3),
        )


def create_model2_advisor(explicit_mode: str | None = None, *, llama_base_url: str | None = None) -> Any:
    mode = resolve_model2_advisor_mode(explicit_mode)
    if mode == "feature_ranker":
        return PedagogicalFeatureRankerAdvisor()
    if mode == "local_llm":
        url = llama_base_url or os.environ.get("AXO_MODEL2_LLAMA_URL", "http://127.0.0.1:18089")
        return LocalLlamaModel2Advisor(base_url=url)
    if mode == "needle3":
        return Needle3Model2Advisor()
    return DeterministicStrategyAdvisor()
