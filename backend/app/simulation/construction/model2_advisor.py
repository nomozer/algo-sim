# -*- coding: utf-8 -*-
"""Model 2 advisory interface, security validation gate, deterministic baseline, feature ranker & local LLM client.

Zero live external AI calls. Supports:
- `Model2Observation` / `validate_model2_action` (`model2-action-interface/1`)
- `Model2StrategyProposal` / `validate_strategy_proposal` (`model2-strategy-proposal/1`)
- `AXO_MODEL2_ADVISOR_MODE = "off" | "feature_ranker" | "local_llm"` (default `"off"`)
- `DeterministicStrategyAdvisor` (M0), `PedagogicalFeatureRankerAdvisor` (M5), `LocalLlamaModel2Advisor` (CPU loopback `llama-server.exe`)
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

AdvisorMode = Literal["off", "feature_ranker", "local_llm"]
VALID_ADVISOR_MODES = frozenset({"off", "feature_ranker", "local_llm"})

FORBIDDEN_MUTATION_KEYS = frozenset({
    "override_answer",
    "add_premise",
    "invented_objects",
    "bypass_preconditions",
    "mutate_coordinates",
    "invented_operators",
    "modify_chart_metric",
})


def resolve_model2_advisor_mode(explicit_mode: str | None = None) -> AdvisorMode:
    raw = (explicit_mode if explicit_mode is not None else os.environ.get("AXO_MODEL2_ADVISOR_MODE", "off")).strip().lower()
    if raw not in VALID_ADVISOR_MODES:
        return "off"
    return raw  # type: ignore[return-value]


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


def create_model2_advisor(explicit_mode: str | None = None, *, llama_base_url: str | None = None) -> Any:
    mode = resolve_model2_advisor_mode(explicit_mode)
    if mode == "feature_ranker":
        return PedagogicalFeatureRankerAdvisor()
    if mode == "local_llm":
        url = llama_base_url or os.environ.get("AXO_MODEL2_LLAMA_URL", "http://127.0.0.1:18089")
        return LocalLlamaModel2Advisor(base_url=url)
    return DeterministicStrategyAdvisor()
