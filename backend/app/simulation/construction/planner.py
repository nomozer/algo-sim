# -*- coding: utf-8 -*-
"""Dependency-aware bounded best-first dynamic construction planner (`dynamic-construction-planner/2`)."""
from __future__ import annotations

import heapq
import itertools
import time
import tracemalloc
from dataclasses import dataclass, replace
from fractions import Fraction
from types import MappingProxyType
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import radical as R

from . import DYNAMIC_PLANNER_V2_VERSION, DYNAMIC_PLANNER_VERSION
from .graph import (
    ConstructionNode,
    ConstructionProofGraph,
    PresentationStepGraph,
    project_to_presentation_graph,
)
from .objects import (
    Circle3Witness,
    ConstructionObject,
    CurvedSectionWitness,
    CurvedSolidWitness,
    _json_safe,
    canonical_curved_section_key,
    canonical_curved_solid_key,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
    canonical_segment_key,
    canonical_sphere_key,
)
from .operators import (
    ALL_GOAL_KINDS,
    ALL_OPERATOR_SPECS,
    OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    GoalSpec,
    evaluate_goal_if_witnessed,
    execute_operator,
)
from .state import (
    InitialGeometryFrame,
    PlannerSearchState,
    make_initial_search_state,
    materialize_proof_graph_from_state,
)
from .prerequisites import (
    CompiledStrategyGoalContext,
    ExactTargetKeyCache,
    build_prerequisite_plan_for_goals,
    build_strategy_aware_prerequisite_plan,
    compile_strategy_goal_context,
    compute_dependency_aware_heuristic,
    compute_goal_relevant_pending_ids,
    compute_strategy_aware_heuristic,
    compute_strategy_aware_heuristic_fast,
)
from .verifier import (
    VerificationError,
    VerificationReplayCache,
    VerificationReport,
    verify_full_proof_and_scene,
)


@dataclass(frozen=True)
class SearchBudget:
    """Hard resource bounds enforced at every expansion step."""

    max_depth: int = 9  # a plan that locates its foot takes up to nine moves when no edge of the plane lies in the base
    max_expanded_states: int = 250
    max_graph_nodes: int = 96
    max_candidate_operators: int = 600
    max_wall_clock_ms: float = 2000.0
    max_memory_mb: float = 128.0
    max_plans: int = 3
    # --- opt-in search-engine candidates (defaults = legacy behaviour; see trainable-construction-policy-v3 run) ---
    # "tracemalloc" (legacy, process-global Python allocation tracing) | "structural" (per-search counters, no global state)
    resource_guard: str = "tracemalloc"
    max_frontier_states: int = 600
    max_state_objects: int = 256
    max_coordinate_bits: int = 4096
    # Reuse exact operator results inside ONE search (key = operator id + exact inputs + params; pure functions).
    reuse_operator_results: bool = False
    # Opt-in ephemeral per-search L2 node algebraic operator replay cache (never global, never skips L0/L1/L3/L4).
    reuse_verified_proof_fragments: bool = False
    # Do not re-verify a goal state whose plan footprint duplicates an already verified, collected plan (never served).
    skip_duplicate_plan_verification: bool = False
    # Prune redundant root-level projections emitted after an auxiliary construction step.
    prune_redundant_root_actions: bool = False
    # Retain reusable structural prerequisite candidates across unmet goals in multi-goal planning.
    enable_multigoal_prereq_sharing: bool = False
    # Keep focusing one unmet goal at a time even after Plan 1 is found (prevents Cartesian fan-out for multi-plan multi-goal search).
    preserve_multigoal_focus_across_plans: bool = False
    # Collect detailed per-phase millisecond counters and branching stats into telemetry.
    enable_phase_profiling: bool = False
    # Cycle 1 opt-in symbolic prerequisite decomposition, unemitted operators & compositional chains.
    enable_prerequisite_intelligence: bool = False
    enable_advanced_compositions: bool = False
    enable_dependency_aware_heuristic: bool = False
    enable_lazy_pending_closure: bool = False
    enable_method_novelty_continuation: bool = False
    enable_certified_early_rejection: bool = False
    enable_action_equivalence_pruning: bool = False
    enable_partial_order_reduction: bool = False
    # --- Stage-B (post verified Plan 1) continuation controls (SBRC; default None = legacy: continue to global caps) ---
    # Deterministic work-unit bounds evaluated INSIDE the shared global envelope (never grant extra budget):
    #   stage_b_max_expansions: hard cap on expansions after verified Plan 1 (fixed continuation budget).
    #   stage_b_progress_window: stop when this many expansions pass without a NEW verified plan (progress-aware).
    # Exhausting either keeps every verified plan already collected (BEST_FOUND_UNDER_DEFINED_BUDGET); it is never
    # evidence that no further construction exists.
    stage_b_max_expansions: int | None = None
    stage_b_progress_window: int | None = None
    # Research opt-in CSISV / CPSEQ controls (defaults preserve all historical baselines identically).
    enable_strategy_aware_prereq_heuristic: bool = False
    enable_fast_target_resolution: bool = False
    enable_fast_strategy_heuristic: bool = False
    enable_direct_witness_stage_b_cut: bool = False
    disable_heuristic: bool = False

    def to_dict(self) -> dict[str, Any]:
        out = {
            "max_depth": self.max_depth,
            "max_expanded_states": self.max_expanded_states,
            "max_graph_nodes": self.max_graph_nodes,
            "max_candidate_operators": self.max_candidate_operators,
            "max_wall_clock_ms": self.max_wall_clock_ms,
            "max_memory_mb": self.max_memory_mb,
            "max_plans": self.max_plans,
        }
        legacy = SearchBudget()
        for k in (
            "resource_guard",
            "max_frontier_states",
            "max_state_objects",
            "max_coordinate_bits",
            "reuse_operator_results",
            "reuse_verified_proof_fragments",
            "skip_duplicate_plan_verification",
            "prune_redundant_root_actions",
            "enable_multigoal_prereq_sharing",
            "preserve_multigoal_focus_across_plans",
            "enable_phase_profiling",
            "enable_prerequisite_intelligence",
            "enable_advanced_compositions",
            "enable_dependency_aware_heuristic",
            "enable_lazy_pending_closure",
            "enable_method_novelty_continuation",
            "enable_certified_early_rejection",
            "enable_action_equivalence_pruning",
            "enable_partial_order_reduction",
            "stage_b_max_expansions",
            "stage_b_progress_window",
            "enable_strategy_aware_prereq_heuristic",
            "enable_fast_target_resolution",
            "enable_fast_strategy_heuristic",
            "enable_direct_witness_stage_b_cut",
            "disable_heuristic",
        ):
            if getattr(self, k) != getattr(legacy, k):
                out[k] = getattr(self, k)
        return out


_DIRECT_WITNESS_STAGE_B_CUT_GOALS = frozenset({
    "solid_volume",
    "polygon_area",
    "segment_length",
    "point_distance",
    "curved_solid_volume",
    "curved_solid_lateral_area",
    "curved_solid_surface_area",
})


def _max_fraction_bits(value: Any, depth: int = 0) -> int:
    """Largest numerator/denominator bit length inside an exact value (structural numeric-payload bound)."""
    if isinstance(value, Fraction):
        return max(value.numerator.bit_length(), value.denominator.bit_length())
    if depth > 6:
        return 0
    if isinstance(value, (list, tuple)):
        return max((_max_fraction_bits(v, depth + 1) for v in value), default=0)
    if isinstance(value, dict):
        return max((_max_fraction_bits(v, depth + 1) for v in value.values()), default=0)
    fields = getattr(value, "__dataclass_fields__", None)
    if fields:
        return max((_max_fraction_bits(getattr(value, f, None), depth + 1) for f in fields), default=0)
    return 0


@dataclass(frozen=True)
class RankedPlan:
    rank: int
    score_tuple: tuple[Any, ...]
    proof_graph: ConstructionProofGraph
    presentation_graph: PresentationStepGraph
    verification_report: VerificationReport
    answer: str
    answer_exact: dict[str, Any]
    operator_lineage: tuple[str, ...]
    answers: dict[str, str] = None  # type: ignore[assignment]
    #: Exact answer of EVERY goal (`answer_exact` is the first goal only), keyed like `answers` — read by the comparator.
    answers_exact: dict[str, dict[str, Any]] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.answers is None:
            object.__setattr__(self, "answers", {"q1": self.answer})
        if self.answers_exact is None:
            object.__setattr__(self, "answers_exact", {"q1": dict(self.answer_exact)})

    def to_summary_dict(self) -> dict[str, Any]:
        aux_ids = [oid for oid, o in self.proof_graph.objects.items() if o.origin == "AUXILIARY_CONSTRUCTION"]
        return {
            "rank": self.rank,
            "answer": self.answer,
            "answers": dict(self.answers),
            "answer_exact": _json_safe(self.answer_exact),
            "operator_lineage": list(self.operator_lineage),
            "node_count": len(self.proof_graph.nodes),
            "presentation_step_count": len(self.presentation_graph.steps),
            "auxiliary_object_ids": sorted(aux_ids),
            "auxiliary_count": len(aux_ids),
            "score_tuple": list(self.score_tuple),
            "l0_l4_passed": self.verification_report.passed,
        }


@dataclass(frozen=True)
class ContinuationCheckpoint:
    """Frozen post-Plan-1 search frontier snapshot for counterfactual Stage-B evaluation (Phase D6)."""

    frame: InitialGeometryFrame
    goals: tuple[GoalSpec, ...]
    init_state: PlannerSearchState
    deferred_pending: tuple[Any, ...]
    frontier: tuple[tuple[float, int, int, str, PlannerSearchState], ...]
    visited_sigs: dict[str, int]
    seen_solution_sigs: frozenset[str]
    root_projection_keys: frozenset[tuple[str, str, tuple[tuple[str, str], ...]]]
    path_nll: dict[str, float]
    goal_op_cache: dict[Any, bool]
    op_cache: dict[Any, Any] | None
    collected_solutions: tuple[Any, ...]
    next_seq: int
    base_expanded_states: int
    base_candidate_operators_evaluated: int
    base_wall_ms: float


@dataclass(frozen=True)
class DynamicPlannerResult:
    planner_version: str
    status: str  # GOAL_VERIFIED | NO_PLAN_FOUND_WITHIN_BUDGET | UNSUPPORTED_OPERATOR | MISSING_PRECONDITION | CONTRADICTORY_CONSTRAINTS | DEGENERATE_CONSTRUCTION | SEARCH_TIMEOUT | SEARCH_RESOURCE_LIMIT | VERIFICATION_FAILED
    case_id: str
    plans: tuple[RankedPlan, ...]
    failure_code: str | None
    failure_detail: str | None
    telemetry: dict[str, Any]
    continuation_checkpoint: ContinuationCheckpoint | None = None

    @property
    def best_plan(self) -> RankedPlan | None:
        return self.plans[0] if self.plans else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "planner_version": self.planner_version,
            "status": self.status,
            "case_id": self.case_id,
            "failure_code": self.failure_code,
            "failure_detail": self.failure_detail,
            "plans": [p.to_summary_dict() for p in self.plans],
            "telemetry": _json_safe(self.telemetry),
        }


def _collect_typed_views(
    state: PlannerSearchState,
) -> tuple[dict[str, E.Point3], dict[str, E.Line3], dict[str, E.Plane3], dict[str, E.Segment3], dict[str, Any], dict[str, Any]]:
    pts = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    lns = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "line3"}
    pls = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "plane3"}
    segs = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "segment3"}
    secs = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "section"}
    sols = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "solid"}
    return pts, lns, pls, segs, secs, sols


def _resolve_object_by_ref(
    state: PlannerSearchState,
    ref: Any,
    kind: str,
    *,
    pts: dict[str, E.Point3] | None = None,
    key_cache: ExactTargetKeyCache | None = None,
) -> str | None:
    if isinstance(ref, str):
        resolved = state.resolve_alias(ref)
        if resolved in state.objects and state.objects[resolved].object_kind == kind:
            return resolved
    if pts is None:
        pts = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    if kind == "line3" and isinstance(ref, str) and ref.startswith("ln_") and "_" in ref[3:]:
        parts = ref[3:].split("_", 1)
        r0, r1 = state.resolve_alias(parts[0]), state.resolve_alias(parts[1])
        if r0 in pts and r1 in pts and pts[r0] != pts[r1]:
            lk = key_cache.get_line_key(pts[r0], pts[r1]) if key_cache is not None else canonical_line_key(E.Line3.through(pts[r0], pts[r1]))
            ids = state.key_to_ids.get(lk, ())
            return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "line3"), None)
    if kind == "line3" and isinstance(ref, (list, tuple)) and len(ref) == 2:
        r0 = state.resolve_alias(str(ref[0])) if isinstance(ref[0], str) else ref[0]
        r1 = state.resolve_alias(str(ref[1])) if isinstance(ref[1], str) else ref[1]
        if r0 in pts and r1 in pts and pts[r0] != pts[r1]:
            lk = key_cache.get_line_key(pts[r0], pts[r1]) if key_cache is not None else canonical_line_key(E.Line3.through(pts[r0], pts[r1]))
            ids = state.key_to_ids.get(lk, ())
            return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "line3"), None)
    if kind == "plane3" and isinstance(ref, (list, tuple)) and len(ref) >= 3:
        rs = [state.resolve_alias(str(x)) if isinstance(x, str) else x for x in ref[:3]]
        if all(x in pts for x in rs):
            try:
                if key_cache is not None:
                    plk = key_cache.get_plane_key(pts[rs[0]], pts[rs[1]], pts[rs[2]])
                    if plk == "__COLLINEAR__":
                        return None
                else:
                    plk = canonical_plane_key(E.Plane3.through(pts[rs[0]], pts[rs[1]], pts[rs[2]]))
                ids = state.key_to_ids.get(plk, ())
                return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "plane3"), None)
            except E.GeometryError:
                return None
    if kind == "segment3" and isinstance(ref, (list, tuple)) and len(ref) == 2:
        r0 = state.resolve_alias(str(ref[0])) if isinstance(ref[0], str) else ref[0]
        r1 = state.resolve_alias(str(ref[1])) if isinstance(ref[1], str) else ref[1]
        if r0 in pts and r1 in pts and pts[r0] != pts[r1]:
            sk = key_cache.get_segment_key(pts[r0], pts[r1]) if key_cache is not None else canonical_segment_key(E.Segment3.between(pts[r0], pts[r1]))
            ids = state.key_to_ids.get(sk, ())
            return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "segment3"), None)
    return None


def _apply_candidate_step(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    *,
    operator_id: str,
    input_id_map: dict[str, str],
    output_label_overrides: dict[str, str] | None,
    params: dict[str, Any] | None,
    pending_resolved_id: str | None,
    origin: str,
    learner_hint: str,
    step_seq: int,
    extra_dep_nids: tuple[str, ...] = (),
    op_cache: dict[Any, Any] | None = None,
) -> PlannerSearchState | None:
    """Execute one atomic operator, verify L0-L2, update state, aliases, & proof graph DAG.

    `op_cache` (one dict per search) memoises `execute_operator`, a pure function of
    (operator id, exact inputs, params, chart metric); the metric is fixed for one search.
    Unhashable inputs are simply executed."""
    spec = ALL_OPERATOR_SPECS[operator_id]
    resolved_input_map = {k: state.resolve_alias(oid) for k, oid in input_id_map.items()}
    inputs_exact = {k: state.objects[oid].exact_value for k, oid in resolved_input_map.items()}
    key = None
    if op_cache is not None:
        try:
            key = (operator_id, tuple(sorted(inputs_exact.items())), repr(sorted((params or {}).items())))
            hash(key)
        except TypeError:
            key = None
    if key is not None and key in op_cache:
        op_cache["__hits__"] = op_cache.get("__hits__", 0) + 1
        cached = op_cache[key]
        if isinstance(cached, VerificationError):
            raise cached
        res = cached
    else:
        try:
            res = execute_operator(operator_id, inputs_exact, params, frame.chart_metric)
        except VerificationError as exc:
            if key is not None:
                op_cache[key] = exc
            raise
        if key is not None:
            op_cache[key] = res
            op_cache["__misses__"] = op_cache.get("__misses__", 0) + 1

    new_objects: dict[str, ConstructionObject] | None = None
    objects_view = state.objects
    new_key_to_ids: dict[str, tuple[str, ...]] | None = None
    key_to_ids_view = state.key_to_ids
    new_last_node: dict[str, str] | None = None
    new_rels_added: list[tuple[str, tuple[str, ...]]] = []
    new_rel_nodes: dict[tuple[str, tuple[str, ...]], str] | None = None
    new_aliases: dict[str, str] | None = None

    nid = f"n_step_{state.depth + 1}_{step_seq}_{operator_id.replace('op.', '')}"
    dep_nids = list(
        dict.fromkeys(
            [
                *(
                    state.last_node_by_object[oid]
                    for oid in resolved_input_map.values()
                    if oid in state.last_node_by_object
                ),
                *extra_dep_nids,
            ]
        )
    )

    created_out_ids: list[str] = []
    reused_outputs: dict[str, str] = {}
    slot_objects: dict[str, str] = {}
    out_canonical_keys = res.get("canonical_keys", {})
    out_exact = res.get("outputs", {})

    new_aux_count = state.aux_count
    overrides = output_label_overrides or {}

    kind_map = {
        "point": "point3",
        "center": "point3",
        "foot": "point3",
        "foot1": "point3",
        "foot2": "point3",
        "segment": "segment3",
        "line": "line3",
        "ray1": "line3",
        "ray2": "line3",
        "plane": "plane3",
        "perp_plane": "plane3",
        "bisector_plane": "plane3",
        "section": "section",
        "sphere": "sphere3",
        "circle": "circle3",
        "sub_solid": "curved_solid3",
        "curved_section": "curved_section3",
    }

    for slot, val in out_exact.items():
        ckey = out_canonical_keys[slot]
        existing_ids = key_to_ids_view.get(ckey, ())
        if isinstance(val, CurvedSectionWitness):
            okind = "curved_section3"
        elif isinstance(val, Circle3Witness):
            okind = "circle3"
        elif isinstance(val, CurvedSolidWitness):
            okind = "curved_solid3"
        else:
            okind = kind_map.get(slot, "point3")
        reusable = next((eid for eid in existing_ids if eid in objects_view and objects_view[eid].object_kind == okind), None)
        base_lbl = overrides.get(slot)
        if reusable is not None:
            if base_lbl and base_lbl != reusable and base_lbl not in objects_view:
                if new_aliases is None:
                    new_aliases = dict(state.label_aliases)
                new_aliases[base_lbl] = reusable
            reused_outputs[slot] = reusable
            slot_objects[slot] = reusable
            creator_nid = state.last_node_by_object.get(reusable)
            if creator_nid and creator_nid not in dep_nids:
                dep_nids.append(creator_nid)
            continue

        if not base_lbl:
            prefix = {"point3": "AuxP", "segment3": "aux_seg", "line3": "aux_ln", "plane3": "aux_pl", "section": "sec", "sphere3": "sph", "circle3": "circ", "curved_solid3": "csolid", "curved_section3": "csec"}.get(okind, "aux")
            idx_num = 1
            while f"{prefix}_{idx_num}" in objects_view:
                idx_num += 1
            base_lbl = f"{prefix}_{idx_num}"
        oid = base_lbl
        if oid in objects_view:
            suffix = 2
            while f"{base_lbl}_{suffix}" in objects_view:
                suffix += 1
            oid = f"{base_lbl}_{suffix}"
        obj_origin = "DERIVED_OBJECT" if origin == "DERIVED_OBJECT" else "AUXILIARY_CONSTRUCTION"
        if obj_origin == "AUXILIARY_CONSTRUCTION":
            new_aux_count += 1

        if new_objects is None:
            new_objects = dict(state.objects)
            objects_view = new_objects
        new_objects[oid] = ConstructionObject(
            object_id=oid,
            object_kind=okind,  # type: ignore[arg-type]
            origin=obj_origin,  # type: ignore[arg-type]
            canonical_geom_key=ckey,
            label=oid,
            exact_value=val,
            source_fact_refs=(),
            supporting_node_id=nid,
            metadata={"operator_id": operator_id, "registry_function_id": spec.registry_function_id},
        )
        if new_key_to_ids is None:
            new_key_to_ids = dict(state.key_to_ids)
            key_to_ids_view = new_key_to_ids
        new_key_to_ids[ckey] = (*new_key_to_ids.get(ckey, ()), oid)
        if new_last_node is None:
            new_last_node = dict(state.last_node_by_object)
        new_last_node[oid] = nid
        created_out_ids.append(oid)
        slot_objects[slot] = oid

    rel_nodes_view = state.relation_node_ids
    for rel_kind, rel_ops, sym in res.get("relations", []):
        r = (rel_kind, tuple(sorted(rel_ops)) if sym else tuple(rel_ops))
        if r not in state.relations:
            new_rels_added.append(r)
        if r not in rel_nodes_view:
            if new_rel_nodes is None:
                new_rel_nodes = dict(state.relation_node_ids)
                rel_nodes_view = new_rel_nodes
            new_rel_nodes[r] = nid

    if not created_out_ids:
        if not new_rels_added and pending_resolved_id is None:
            return None
        node_type = "DERIVED_RELATION"
    else:
        node_type = "DERIVED_RELATION" if spec.category == "relation" else "CONSTRUCTION"

    all_slot_obj_ids = tuple(dict.fromkeys([*created_out_ids, *reused_outputs.values()]))
    primary_out_type = (
        objects_view[all_slot_obj_ids[0]].object_kind if all_slot_obj_ids and all_slot_obj_ids[0] in objects_view else "relation"
    )
    geom_ctx: dict[str, Any] = {
        "inputs": dict(resolved_input_map),
        "params": _json_safe(params or {}),
        "canonical_outputs": _json_safe(out_canonical_keys),
        "slot_objects": dict(slot_objects),
    }
    if reused_outputs:
        geom_ctx["reused_outputs"] = dict(reused_outputs)
    node = ConstructionNode(
        node_id=nid,
        node_type=node_type,  # type: ignore[arg-type]
        geometric_object_type=primary_out_type,
        object_refs=tuple(dict.fromkeys([*created_out_ids, *reused_outputs.values(), *resolved_input_map.values()])),
        geometry_context=geom_ctx,
        source_fact_refs=(),
        producing_operation_id=operator_id,
        registry_function_id=spec.registry_function_id,
        input_object_ids=tuple(resolved_input_map.values()),
        preconditions=spec.preconditions,
        derived_constraints=tuple(res.get("derived_constraints") or ()),
        output_objects=tuple(created_out_ids),
        dependency_ids=tuple(dep_nids),
        verification_status="VERIFIED",
        verification_evidence=dict(res.get("verification_evidence") or {}),
        exact_computation_ref=res.get("exact_computation_ref"),
        scene3d_render_hints={**spec.visualization_semantics, "learner_text": learner_hint},
    )

    new_pending = tuple(p for p in state.pending if p.req_id != pending_resolved_id) if pending_resolved_id else state.pending
    return PlannerSearchState(
        objects=state.objects if new_objects is None else MappingProxyType(new_objects),
        nodes=(*state.nodes, node),
        relations=state.relations if not new_rels_added else state.relations.union(new_rels_added),
        key_to_ids=state.key_to_ids if new_key_to_ids is None else MappingProxyType(new_key_to_ids),
        pending=new_pending,
        cost=state.cost + spec.estimated_cost,
        depth=state.depth + 1,
        aux_count=new_aux_count,
        lineage=(*state.lineage, f"{operator_id}({','.join(f'{k}={v}' for k, v in sorted(resolved_input_map.items()))})"),
        last_node_by_object=state.last_node_by_object if new_last_node is None else MappingProxyType(new_last_node),
        relation_node_ids=state.relation_node_ids if new_rel_nodes is None else MappingProxyType(new_rel_nodes),
        label_aliases=state.label_aliases if new_aliases is None else MappingProxyType(new_aliases),
    )


def _append_circumscribed_sphere_candidates(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    pts: dict[str, E.Point3],
    lns: dict[str, E.Line3],
    pls: dict[str, E.Plane3],
    base_all: list[Any],
    target_pl_id: str,
    candidates: list[dict[str, Any]],
    *,
    reject_notes: list[tuple[str, str]] | None = None,
    key_cache: ExactTargetKeyCache | None = None,
) -> None:
    """Emit step-by-step circumscribed sphere construction candidates shared by circumsphere & sphere-plane goals."""
    if any(r[0] == "circumscribed_sphere_witness" for r in state.relations):
        return
    base_tri = base_all[:3]
    if len(base_tri) != 3 or not all(isinstance(x, str) and x in pts for x in base_tri):
        return
    tri_keys = tuple(sorted(canonical_point_key(pts[x]) for x in base_tri))
    circum_ids = [
        (state.key_to_ids.get(r[1][0]) or [None])[0]
        for r in state.relations
        if r[0] == "triangle_circumcenter_witness" and tuple(sorted(r[1][1:])) == tri_keys
    ]
    o_id = next((oid for oid in circum_ids if oid and oid in pts), None)
    if o_id is None:
        with M.using(frame.chart_metric):
            b_pl_check = pls[target_pl_id]
            for pid, pv in sorted(pts.items()):
                if b_pl_check.signed_eval(pv) != 0:
                    continue
                d0 = MS.distance_sq(pv, pts[base_tri[0]])
                if d0 > 0 and d0 == MS.distance_sq(pv, pts[base_tri[1]]) == MS.distance_sq(pv, pts[base_tri[2]]):
                    o_id = pid
                    break
    if o_id is None:
        base_str = "".join(str(x) for x in base_all) if base_all else "".join(base_tri)
        base_noun = "tam giác đáy" if len(base_all) <= 3 else "đáy"
        candidates.append(
            {
                "operator_id": "op.triangle_circumcenter",
                "inputs": {"a": base_tri[0], "b": base_tri[1], "c": base_tri[2]},
                "params": {},
                "overrides": {"point": "O_base" if "O_base" not in pts else None},
                "pending_id": None,
                "origin": "AUXILIARY_CONSTRUCTION",
                "hint": f"Xác định tâm đường tròn ngoại tiếp {base_noun} {base_str} để làm chân trục ngoại tiếp.",
            }
        )
        return
    cyclic_ok = True
    if len(base_all) > 3:
        with M.using(frame.chart_metric):
            r_base_sq = MS.distance_sq(pts[o_id], pts[base_tri[0]])
            for extra_b in base_all[3:]:
                if isinstance(extra_b, str) and extra_b in pts:
                    if pls[target_pl_id].signed_eval(pts[extra_b]) != 0 or MS.distance_sq(pts[o_id], pts[extra_b]) != r_base_sq:
                        cyclic_ok = False
                        break
    if not cyclic_ok:
        if reject_notes is not None:
            reject_notes.append((
                "NO_CIRCUMSCRIBED_SPHERE",
                "Đáy của khối đa diện không nội tiếp đường tròn (các đỉnh đáy không cách đều tâm ngoại tiếp).",
            ))
        return
    ok = canonical_point_key(pts[o_id])
    tpl_k = state.objects[target_pl_id].canonical_geom_key
    ax_id = next(
        (
            lid for lid, lval in sorted(lns.items())
            if ("point_on_line", (ok, state.objects[lid].canonical_geom_key)) in state.relations
            and ("perp_line_plane", (state.objects[lid].canonical_geom_key, tpl_k)) in state.relations
        ),
        None,
    )
    if ax_id is None:
        candidates.append(
            {
                "operator_id": "op.line_perp_plane_through_point",
                "inputs": {"point": o_id, "plane": target_pl_id},
                "params": {},
                "overrides": {"line": "ax_circ" if "ax_circ" not in lns else None},
                "pending_id": None,
                "origin": "AUXILIARY_CONSTRUCTION",
                "hint": f"Dựng trục ngoại tiếp đáy qua tâm {o_id} và vuông góc với mặt đáy (mọi điểm trên trục cách đều các đỉnh đáy).",
            }
        )
        return
    ax_ln = lns[ax_id]
    b_pl = pls[target_pl_id]
    top_ids = [pid for pid, pv in sorted(pts.items()) if pid in frame.points and b_pl.signed_eval(pv) != 0]
    with M.using(frame.chart_metric):
        # Exclude axis-lying base centers (e.g. O) from bot_ids so they never steal a lateral-edge candidate slot.
        bot_ids = [
            pid for pid, pv in sorted(pts.items())
            if pid in frame.points and b_pl.signed_eval(pv) == 0 and MS.distance_sq_point_line(pv, ax_ln) != 0
        ]
        if not bot_ids:
            bot_ids = [pid for pid, pv in sorted(pts.items()) if pid in frame.points and b_pl.signed_eval(pv) == 0]
    edge_pairs: list[tuple[str, str]] = []
    with M.using(frame.chart_metric):
        if len(top_ids) == 1:
            tid = top_ids[0]
            for bid in bot_ids:
                if M.dot(pts[tid] - pts[bid], ax_ln.direction) != 0:
                    edge_pairs.append((tid, bid))
        else:
            for tid in top_ids:
                for bid in bot_ids:
                    if _resolve_object_by_ref(state, [tid, bid], "line3", pts=pts, key_cache=key_cache) is not None and M.dot(pts[tid] - pts[bid], ax_ln.direction) != 0:
                        edge_pairs.append((tid, bid))
                        break
            if not edge_pairs:
                for tid in top_ids:
                    for bid in bot_ids:
                        if M.dot(pts[tid] - pts[bid], ax_ln.direction) != 0:
                            edge_pairs.append((tid, bid))
                            break
            # A segment whose midpoint is on the axis (a box's space diagonal) has that midpoint as the centre.
            for tid in top_ids:
                for bid in bot_ids:
                    if (tid, bid) not in edge_pairs and M.dot(pts[tid] - pts[bid], ax_ln.direction) != 0 and MS.distance_sq_point_line(
                        (pts[tid] + pts[bid]).scale(Fraction(1, 2)), ax_ln
                    ) == 0 and MS.distance_sq_point_line(pts[bid], ax_ln) != 0:
                        edge_pairs.append((tid, bid))
                        break

    def _edge_stage(tid: str, bid: str, given_mid_exists: bool = False) -> tuple[str | None, str | None, str | None, str | None, int, int, int, int]:
        eln_id = _resolve_object_by_ref(state, [tid, bid], "line3", pts=pts, key_cache=key_cache)
        mid_pt = (pts[tid] + pts[bid]).scale(Fraction(1, 2))
        mid_k = canonical_point_key(mid_pt)
        mid_id = next((pid for pid in state.key_to_ids.get(mid_k, ()) if pid in pts), None)
        bis_id = None
        ctr_id = None
        with M.using(frame.chart_metric):
            # Geometric: the midpoint is on the axis whether or not it is constructed yet (box space diagonal). A
            # segment lying ALONG the axis (apex S to base centre O) has that trivially and gives no centre.
            mid_on_axis = 1 if (
                MS.distance_sq_point_line(mid_pt, ax_ln) == 0 and MS.distance_sq_point_line(pts[bid], ax_ln) != 0
            ) else 0
            if mid_id is None and given_mid_exists:
                mid_on_axis = 0  # a midpoint the problem gives keeps priority over an unbuilt on-axis one
            if eln_id and mid_id:
                eln_k = state.objects[eln_id].canonical_geom_key
                bis_id = next(
                    (
                        plid for plid, plv in sorted(pls.items())
                        if plv.signed_eval(pts[mid_id]) == 0
                        and ("perp_line_plane", (eln_k, state.objects[plid].canonical_geom_key)) in state.relations
                    ),
                    None,
                )
            if bis_id:
                bis_pl = pls[bis_id]
                for pid, pv in sorted(pts.items()):
                    if bis_pl.signed_eval(pv) == 0 and MS.distance_sq_point_line(pv, ax_ln) == 0:
                        ctr_id = pid
                        break
        is_aux_mid = bool(
            mid_id and state.objects[mid_id].origin == "AUXILIARY_CONSTRUCTION" and any(
                n.producing_operation_id == "op.midpoint_segment"
                and mid_id in (n.output_objects or ())
                and set(n.input_object_ids) == {tid, bid}
                for n in state.nodes
            )
        )
        has_pref_mid = 1 if (mid_id is not None and not is_aux_mid) else 0
        has_existing_line = 1 if eln_id is not None else 0
        aux_progress = int(is_aux_mid) + int(bis_id is not None) + int(
            ctr_id is not None and any(
                n.producing_operation_id == "op.intersect_line_plane"
                and ctr_id in ((n.geometry_context.get("slot_objects") or {}).values() if isinstance(n.geometry_context.get("slot_objects"), dict) else n.output_objects)
                and bis_id in n.input_object_ids
                for n in state.nodes
            )
        )
        return eln_id, mid_id, bis_id, ctr_id, aux_progress, has_pref_mid, mid_on_axis, has_existing_line

    def _is_vertical_edge(tid: str, bid: str) -> int:
        # Lateral edge parallel to base circumaxis (e.g. SA ⊥ (ABCD) or SB ⊥ (ABCD)): horizontal bisector plane at h/2!
        return 1 if (pts[tid] - pts[bid]).cross(ax_ln.direction).is_zero() else 0

    all_edge_stages = [((tid, bid), *_edge_stage(tid, bid), _is_vertical_edge(tid, bid)) for tid, bid in edge_pairs]
    if any(st[6] for st in all_edge_stages):
        all_edge_stages = [((tid, bid), *_edge_stage(tid, bid, True), _is_vertical_edge(tid, bid)) for tid, bid in edge_pairs]
    all_edge_stages.sort(key=lambda st: (-st[5], -st[6], -st[7], -st[9], -int(st[2] is not None), -st[8], st[0]))
    # One on-axis segment (its midpoint IS the centre) plus the bisector-plane method on other segments, so the
    # alternatives differ in method, not only in which symmetric segment they use.
    on_axis = [st for st in all_edge_stages if st[7]]
    edge_stages = [st for st in all_edge_stages if not st[7] or st is on_axis[0]]
    edge_stages = (edge_stages + on_axis[1:])[:3]
    max_prog = max((st[5] for st in edge_stages), default=0)
    if max_prog > 0:
        edge_stages = [st for st in edge_stages if st[5] == max_prog][:1]

    for (tid, bid), eln_id, mid_id, bis_id, ctr_id, _prog, _pm, _moa, _el, _is_vert in edge_stages:
        if _moa and bis_id is None:
            # The segment's midpoint lies on the axis, so it IS the centre: no carrier line, no bisector plane.
            if mid_id is None:
                m_lbl = f"M_{tid}_{bid}"
                candidates.append(
                    {
                        "operator_id": "op.midpoint_segment",
                        "inputs": {"a": tid, "b": bid},
                        "params": {},
                        "overrides": {"point": m_lbl if m_lbl not in pts else None},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Lấy trung điểm của {tid}{bid}; trung điểm này nằm trên trục ngoại tiếp đáy",
                    }
                )
            else:
                candidates.append(
                    {
                        "operator_id": "op.circumscribed_sphere_polyhedron",
                        "inputs": {
                            "solid": "solid_main",
                            "axis": ax_id,
                            "edge_a": tid,
                            "edge_b": bid,
                            "midpoint": mid_id,
                            "center": mid_id,
                        },
                        "params": {"primitive_chain": True},
                        "overrides": {"sphere": "sph_out" if "sph_out" not in state.objects else None},
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT",
                        "hint": f"Trung điểm {mid_id} của {tid}{bid} nằm trên trục nên cách đều mọi đỉnh; dựng mặt cầu ngoại tiếp",
                    }
                )
            continue
        if eln_id is None:
            candidates.append(
                {
                    "operator_id": "op.line_through_points",
                    "inputs": {"a": tid, "b": bid},
                    "params": {},
                    "overrides": {"line": f"ln_{tid}_{bid}" if f"ln_{tid}_{bid}" not in lns else None},
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": f"Xác định đường thẳng cạnh bên {tid}{bid} để dựng mặt phẳng trung trực",
                }
            )
        elif mid_id is None:
            m_lbl = f"M_{tid}_{bid}"
            candidates.append(
                {
                    "operator_id": "op.midpoint_segment",
                    "inputs": {"a": tid, "b": bid},
                    "params": {},
                    "overrides": {"point": m_lbl if m_lbl not in pts else None},
                    "pending_id": None,
                    "origin": "AUXILIARY_CONSTRUCTION",
                    "hint": f"Lấy trung điểm cạnh bên {tid}{bid} để làm điểm đi qua của mặt phẳng trung trực",
                }
            )
        elif bis_id is None:
            b_lbl = f"bis_{tid}_{bid}"
            candidates.append(
                {
                    "operator_id": "op.plane_through_point_perp_line",
                    "inputs": {"point": mid_id, "line": eln_id},
                    "params": {},
                    "overrides": {"plane": b_lbl if b_lbl not in pls else None},
                    "pending_id": None,
                    "origin": "AUXILIARY_CONSTRUCTION",
                    "hint": f"Dựng mặt phẳng trung trực của cạnh bên {tid}{bid} đi qua trung điểm {mid_id} và vuông góc với {tid}{bid}",
                }
            )
        elif ctr_id is None:
            c_lbl = f"I_{tid}_{bid}" if "I_sph" in pts else "I_sph"
            candidates.append(
                {
                    "operator_id": "op.intersect_line_plane",
                    "inputs": {"line": ax_id, "plane": bis_id},
                    "params": {},
                    "overrides": {"point": c_lbl if c_lbl not in pts else None},
                    "pending_id": None,
                    "origin": "AUXILIARY_CONSTRUCTION",
                    "hint": f"Xác định giao điểm giữa trục ngoại tiếp đáy và mặt phẳng trung trực cạnh {tid}{bid} làm tâm mặt cầu ngoại tiếp",
                }
            )
        else:
            candidates.append(
                {
                    "operator_id": "op.circumscribed_sphere_polyhedron",
                    "inputs": {
                        "solid": "solid_main",
                        "axis": ax_id,
                        "edge_a": tid,
                        "edge_b": bid,
                        "midpoint": mid_id,
                        "bisector_plane": bis_id,
                        "center": ctr_id,
                    },
                    "params": {"primitive_chain": True},
                    "overrides": {"sphere": "sph_out" if "sph_out" not in state.objects else None},
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": f"Kiểm chứng tâm {ctr_id} cách đều mọi đỉnh của khối đa diện và hoàn thiện mặt cầu ngoại tiếp",
                }
            )


def _generate_pending_candidates(
    state: PlannerSearchState,
    pts: dict[str, E.Point3],
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> list[dict[str, Any]]:
    """Expand explicitly declared pending derived constructions whose inputs are now available."""
    def _al(ref: Any) -> Any:
        return state.resolve_alias(ref) if isinstance(ref, str) else ref

    pending_prereqs: list[dict[str, Any]] = []
    seen_prereq_keys: set[str] = set()
    for pend in state.pending:
        resolved_map: dict[str, str] = {}
        ok = True
        for slot, ref in pend.input_refs.items():
            if slot == "solid":
                if "solid_main" in state.objects:
                    resolved_map[slot] = "solid_main"
                else:
                    ok = False
                    break
            else:
                expected_kind = "point3"
                if "plane" in slot:
                    expected_kind = "plane3"
                elif "line" in slot or slot == "axis":
                    expected_kind = "line3"
                oid = _resolve_object_by_ref(state, ref, expected_kind, pts=pts, key_cache=key_cache)
                if oid is None:
                    if expected_kind == "plane3" and isinstance(ref, (list, tuple)) and len(ref) >= 3:
                        r_pts = [_al(x) for x in ref[:3]]
                        if all(isinstance(x, str) and x in pts for x in r_pts):
                            pk_cand = f"pl_pend:{','.join(sorted(r_pts))}"
                            if pk_cand not in seen_prereq_keys:
                                seen_prereq_keys.add(pk_cand)
                                hint_lbl = f"pl_{''.join(r_pts)}"
                                pending_prereqs.append(
                                    {
                                        "operator_id": "op.plane_through_three_points",
                                        "inputs": {"a": r_pts[0], "b": r_pts[1], "c": r_pts[2]},
                                        "params": {},
                                        "overrides": {"plane": hint_lbl if hint_lbl not in state.objects else None},
                                        "pending_id": None,
                                        "origin": "DERIVED_OBJECT",
                                        "hint": f"Xác định mặt phẳng ({''.join(r_pts)}) để thực hiện dựng hình theo giả thiết",
                                    }
                                )
                    elif expected_kind == "line3" and isinstance(ref, (list, tuple)) and len(ref) == 2:
                        r_pts = [_al(x) for x in ref]
                        if all(isinstance(x, str) and x in pts for x in r_pts):
                            lk_cand = f"ln_pend:{','.join(sorted(r_pts))}"
                            if lk_cand not in seen_prereq_keys:
                                seen_prereq_keys.add(lk_cand)
                                hint_lbl = f"ln_{r_pts[0]}_{r_pts[1]}"
                                pending_prereqs.append(
                                    {
                                        "operator_id": "op.line_through_points",
                                        "inputs": {"a": r_pts[0], "b": r_pts[1]},
                                        "params": {},
                                        "overrides": {"line": hint_lbl if hint_lbl not in state.objects else None},
                                        "pending_id": None,
                                        "origin": "DERIVED_OBJECT",
                                        "hint": f"Dựng đường thẳng {r_pts[0]}{r_pts[1]} để thực hiện dựng hình theo giả thiết",
                                    }
                                )
                    ok = False
                    break
                resolved_map[slot] = oid
        if ok:
            cat = ALL_OPERATOR_SPECS[pend.operator_id].category
            if pend.operator_id in ("op.project_point_to_line", "op.project_point_to_plane"):
                out_slot = "foot"
            else:
                out_slot = {"section": "section", "plane": "plane", "line": "line", "segment": "segment", "sphere": "sphere"}.get(cat, "point")
            return [
                {
                    "operator_id": pend.operator_id,
                    "inputs": resolved_map,
                    "params": pend.params,
                    "overrides": {out_slot: pend.output_label} if pend.output_label else None,
                    "pending_id": pend.req_id,
                    "origin": "DERIVED_OBJECT",
                    "hint": pend.description or f"Dựng {pend.output_label} từ giả thiết",
                }
            ]
    return pending_prereqs


def _verify_deferred_pending_consistency(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    deferred_pending: tuple[Any, ...],
    *,
    op_cache: dict[Any, Any] | None = None,
) -> tuple[bool, str | None, str | None]:
    """Fail-closed scratch verification that deferred unused pending premises execute without contradiction."""
    if not deferred_pending:
        return True, None, None
    scratch = replace(state, pending=tuple(deferred_pending))
    last_code: str | None = None
    last_detail: str | None = None
    for step_idx in range(len(deferred_pending) * 4 + 4):
        if not scratch.pending:
            return True, None, None
        pts, _, _, _, _, _ = _collect_typed_views(scratch)
        p_cands = _generate_pending_candidates(scratch, pts)
        if not p_cands:
            return False, last_code or "MISSING_PRECONDITION", last_detail or "Deferred pending constructions could not be resolved."
        progressed = False
        for cand in p_cands:
            try:
                nxt = _apply_candidate_step(
                    scratch,
                    frame,
                    operator_id=cand["operator_id"],
                    input_id_map=cand["inputs"],
                    output_label_overrides=cand.get("overrides"),
                    params=cand.get("params"),
                    pending_resolved_id=cand.get("pending_id"),
                    origin=cand.get("origin", "DERIVED_OBJECT"),
                    learner_hint=str(cand.get("hint") or ""),
                    step_seq=9000 + step_idx,
                    op_cache=op_cache,
                )
            except (VerificationError, E.GeometryError, R.RadicalDomainError) as exc:
                last_code = getattr(exc, "code", None) or ("EXACT_DOMAIN_EXCEEDED" if isinstance(exc, R.RadicalDomainError) else "DEGENERATE_CONSTRUCTION")
                last_detail = str(exc)
                continue
            if nxt is not None:
                scratch = nxt
                progressed = True
                break
        if not progressed:
            return False, last_code or "DEGENERATE_CONSTRUCTION", last_detail or "Deferred pending construction failed verification."
    if scratch.pending:
        return False, last_code or "MISSING_PRECONDITION", last_detail or "Deferred pending constructions did not converge."
    return True, None, None


def _partition_given_only_deferred_pending(
    init_state: PlannerSearchState,
    deferred_pending: tuple[Any, ...],
) -> tuple[tuple[Any, ...], tuple[Any, ...]]:
    """Partition deferred pending constructions into `(given_only, search_dependent)` by transitive reachability."""
    if not deferred_pending:
        return (), ()
    available: set[str] = set(init_state.objects.keys()) | set(getattr(init_state, "label_aliases", {}).keys())
    given_ids: set[str] = set()
    changed = True
    while changed:
        changed = False
        for dp in deferred_pending:
            rid = getattr(dp, "req_id", None)
            if rid in given_ids:
                continue
            in_refs = getattr(dp, "input_refs", {}) or {}
            tokens: list[str] = []
            for rv in in_refs.values():
                if isinstance(rv, str):
                    tokens.append(rv)
                elif isinstance(rv, (list, tuple)):
                    tokens.extend(x for x in rv if isinstance(x, str))
            if all((tok in available or init_state.resolve_alias(tok) in available) for tok in tokens):
                given_ids.add(rid)
                out_lbl = str(getattr(dp, "output_label", "") or "").strip()
                if out_lbl:
                    available.add(out_lbl)
                changed = True
    given_only = tuple(dp for dp in deferred_pending if getattr(dp, "req_id", None) in given_ids)
    search_dep = tuple(dp for dp in deferred_pending if getattr(dp, "req_id", None) not in given_ids)
    return given_only, search_dep


_COMMUTATIVE_SLOT_GROUPS: dict[str, tuple[tuple[str, ...], ...]] = {
    "op.connect_segment": (("a", "b"),),
    "op.line_through_points": (("a", "b"),),
    "op.midpoint_segment": (("a", "b"),),
    "op.intersect_coplanar_lines": (("line1", "line2"),),
    "op.intersect_planes": (("plane1", "plane2"),),
    "op.common_perpendicular_skew_lines": (("line1", "line2"),),
    "op.plane_through_three_points": (("a", "b", "c"),),
    "op.plane_through_point_parallel_two_lines": (("line1", "line2"),),
    "op.deduce_line_perp_plane_two_lines": (("planar_line1", "planar_line2"),),
    "op.triangle_centroid": (("a", "b", "c"),),
    "op.triangle_circumcenter": (("a", "b", "c"),),
    "op.triangle_orthocenter": (("a", "b", "c"),),
}
_POR_INDEPENDENT_OPS: frozenset[str] = frozenset({
    "op.connect_segment",
    "op.line_through_points",
    "op.midpoint_segment",
    "op.triangle_centroid",
})


def _action_equivalence_key(state: PlannerSearchState, cand: dict[str, Any]) -> tuple[Any, ...]:
    """Sound canonical key collapsing strictly commutative/aliased sibling actions with identical provenance."""
    op_id = str(cand["operator_id"])
    raw_in = cand.get("inputs") or {}
    resolved: dict[str, str] = {}
    for k, v in raw_in.items():
        if isinstance(v, str):
            oid = state.resolve_alias(v)
            obj = state.objects.get(oid)
            resolved[str(k)] = obj.canonical_geom_key if obj is not None else oid
        else:
            resolved[str(k)] = repr(v)

    grouped_slots: set[str] = set()
    norm_items: list[tuple[Any, Any]] = []
    for grp in _COMMUTATIVE_SLOT_GROUPS.get(op_id, ()):
        if all(s in resolved for s in grp):
            grouped_slots.update(grp)
            norm_items.append((("GROUP", grp), tuple(sorted(resolved[s] for s in grp))))
    for k, val in sorted(resolved.items()):
        if k not in grouped_slots:
            norm_items.append((k, val))
    params = tuple(sorted((str(k), repr(v)) for k, v in (cand.get("params") or {}).items()))
    return (op_id, cand.get("pending_id"), cand.get("origin"), tuple(norm_items), params)


def _should_prune_by_partial_order(state: PlannerSearchState, cand: dict[str, Any]) -> bool:
    """Enforce canonical lexicographical ordering on strictly disjoint commutative construction steps."""
    if state.pending or cand.get("pending_id") is not None or not state.nodes:
        return False
    last_nd = state.nodes[-1]
    if last_nd.node_type != "CONSTRUCTION" or last_nd.producing_operation_id not in _POR_INDEPENDENT_OPS:
        return False
    cand_op = str(cand.get("operator_id") or "")
    if cand_op not in _POR_INDEPENDENT_OPS:
        return False
    last_in_cks = tuple(
        sorted(
            state.objects[state.resolve_alias(oid)].canonical_geom_key
            for oid in last_nd.input_object_ids
            if state.resolve_alias(oid) in state.objects
        )
    )
    last_out_cks = {
        state.objects[oid].canonical_geom_key
        for oid in last_nd.output_objects
        if oid in state.objects
    }
    cand_in_cks = tuple(
        sorted(
            state.objects[state.resolve_alias(v)].canonical_geom_key
            if isinstance(v, str) and state.resolve_alias(v) in state.objects
            else str(v)
            for v in (cand.get("inputs") or {}).values()
        )
    )
    if not last_in_cks or not cand_in_cks:
        return False
    cand_set = set(cand_in_cks)
    if not cand_set.isdisjoint(set(last_in_cks) | last_out_cks):
        return False
    return (cand_op, cand_in_cks) < (str(last_nd.producing_operation_id), last_in_cks)


def _certify_depth0_algebraic_impossibility(
    init_state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goals: tuple[GoalSpec, ...],
    deferred_pending: tuple[Any, ...],
    *,
    op_cache: dict[Any, Any] | None = None,
) -> tuple[bool, str | None, str | None]:
    """Fail-closed depth-0 algebraic impossibility check with strictly zero heuristic guessing."""
    given_only_def, _ = _partition_given_only_deferred_pending(init_state, deferred_pending)
    if given_only_def:
        def_ok, def_code, def_detail = _verify_deferred_pending_consistency(
            init_state,
            frame,
            given_only_def,
            op_cache=op_cache,
        )
        if not def_ok and def_code and def_code != "MISSING_PRECONDITION":
            return False, def_code, def_detail or "Given-only deferred pending premise is algebraically contradictory."

    poly_objs = [o for o in init_state.objects.values() if o.object_kind == "solid"]
    if (
        frame.polyhedron is not None
        and not frame.pending_constructions
        and not frame.spheres
        and poly_objs
    ):
        from app.simulation.geometry import curved as CG

        circum_goals = [
            g for g in goals
            if str(g.goal_kind) in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume")
            or (
                str(g.goal_kind) in ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference", "construct_sphere_plane_circle", "sphere_plane_tangent_point")
                and str((g.operands or {}).get("sphere_kind") or "") == "circumscribed"
            )
        ]
        for g in circum_goals:
            gops = g.operands or {}
            verts_val: tuple[E.Point3, ...] | None = None
            raw_solid_ref = gops.get("solid")
            if isinstance(raw_solid_ref, str):
                r_oid = init_state.resolve_alias(raw_solid_ref)
                sobj = init_state.objects.get(r_oid) or init_state.objects.get(f"solid_{raw_solid_ref}")
                if sobj is not None and sobj.object_kind == "solid":
                    verts_val = tuple(sobj.exact_value.vertices)
            if verts_val is None and isinstance(gops.get("vertices"), (list, tuple)):
                vlist = []
                for vr in gops["vertices"]:
                    v_oid = init_state.resolve_alias(str(vr))
                    if v_oid in init_state.objects and init_state.objects[v_oid].object_kind == "point3":
                        vlist.append(init_state.objects[v_oid].exact_value)
                if len(vlist) >= 4:
                    verts_val = tuple(vlist)
            if verts_val is None and len(poly_objs) == 1 and "solid_main" in init_state.objects:
                verts_val = tuple(init_state.objects["solid_main"].exact_value.vertices)
            if verts_val is not None and len(verts_val) >= 4:
                try:
                    with M.using(frame.chart_metric):
                        CG.circumscribed_sphere(verts_val)
                except (E.GeometryError, VerificationError) as exc:
                    ecode = getattr(exc, "code", None)
                    if ecode in ("NO_CIRCUMSCRIBED_SPHERE", "DEGENERATE_SOLID", "NON_POSITIVE_DIMENSION"):
                        return False, str(ecode), str(exc)
                except Exception:
                    pass

        inscr_goals = [
            g for g in goals
            if str(g.goal_kind) in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume")
            or (
                str(g.goal_kind) in ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference", "construct_sphere_plane_circle", "sphere_plane_tangent_point")
                and str((g.operands or {}).get("sphere_kind") or "") == "inscribed"
            )
        ]
        for g in inscr_goals:
            gops = g.operands or {}
            sobj = None
            raw_solid_ref = gops.get("solid")
            if isinstance(raw_solid_ref, str):
                r_oid = init_state.resolve_alias(raw_solid_ref)
                cand_obj = init_state.objects.get(r_oid) or init_state.objects.get(f"solid_{raw_solid_ref}")
                if cand_obj is not None and cand_obj.object_kind == "solid":
                    sobj = cand_obj
            if sobj is None and len(poly_objs) == 1 and "solid_main" in init_state.objects:
                sobj = init_state.objects["solid_main"]
            if sobj is not None:
                try:
                    with M.using(frame.chart_metric):
                        execute_operator(
                            "op.inscribed_sphere_polyhedron",
                            {"solid": sobj.exact_value},
                            {},
                            frame.chart_metric,
                        )
                except (VerificationError, E.GeometryError) as exc:
                    ecode = getattr(exc, "code", None)
                    if ecode in ("NO_INSCRIBED_SPHERE", "DEGENERATE_SOLID", "NON_POSITIVE_DIMENSION", "EXACT_DOMAIN_EXCEEDED"):
                        return False, str(ecode), str(exc)
                except Exception:
                    pass

    curved_objs = {oid: o for oid, o in init_state.objects.items() if o.object_kind == "curved_solid3"}
    if curved_objs and not frame.pending_constructions:
        for g in goals:
            if str(g.goal_kind) in (
                "curved_circumscribed_sphere_radius",
                "curved_circumscribed_sphere_surface_area",
                "curved_circumscribed_sphere_volume",
                "curved_inscribed_sphere_radius",
                "curved_inscribed_sphere_surface_area",
                "curved_inscribed_sphere_volume",
            ):
                gops = g.operands or {}
                cs_obj = None
                for key in ("curved_solid", "solid"):
                    raw_ref = gops.get(key)
                    if isinstance(raw_ref, str):
                        r_oid = init_state.resolve_alias(raw_ref)
                        if r_oid in curved_objs:
                            cs_obj = curved_objs[r_oid]
                            break
                if cs_obj is None and len(curved_objs) == 1:
                    cs_obj = next(iter(curved_objs.values()))
                if cs_obj is not None:
                    from ..geometry import curved as CV

                    is_in_g = str(g.goal_kind).startswith("curved_inscribed_sphere_")
                    cs_spec = CV.KHOI_CONG.get(CV.LOAI_TU_NGUON.get(getattr(cs_obj.exact_value, "kind", ""), ""), None)
                    if cs_spec is None or not cs_spec.co_truc:
                        return (
                            False,
                            "NO_INSCRIBED_SPHERE" if is_in_g else "NO_CIRCUMSCRIBED_SPHERE",
                            "Khối cầu không có phép dựng cầu nội/ngoại tiếp theo trục.",
                        )
                    has_apex_cs = cs_spec.vai_dinh == "đỉnh"
                    op_check = (
                        ("op.inscribed_sphere_cone" if has_apex_cs else "op.inscribed_sphere_cylinder")
                        if is_in_g
                        else ("op.circumscribed_sphere_cone" if has_apex_cs else "op.circumscribed_sphere_cylinder")
                    )
                    try:
                        with M.using(frame.chart_metric):
                            execute_operator(
                                op_check,
                                {"curved_solid": cs_obj.exact_value},
                                {},
                                frame.chart_metric,
                            )
                    except (VerificationError, E.GeometryError) as exc:
                        ecode = getattr(exc, "code", None)
                        if ecode in ("NO_CIRCUMSCRIBED_SPHERE", "NO_INSCRIBED_SPHERE", "NON_POSITIVE_DIMENSION", "DEGENERATE_SOLID", "MISSING_PRECONDITION", "EXACT_DOMAIN_EXCEEDED"):
                            return False, str(ecode), str(exc)
                    except Exception:
                        pass

    return True, None, None


def _generate_candidates(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goal_spec: GoalSpec,
    *,
    mode: str = "v2",
    typed_views: tuple[Any, ...] | None = None,
    reject_notes: list[tuple[str, str]] | None = None,
    enable_advanced_compositions: bool = False,
    key_cache: ExactTargetKeyCache | None = None,
) -> list[dict[str, Any]]:
    """Structurally enumerate valid next atomic operators from `state` and `goal_spec` (NO oracle input)."""
    pts, lns, pls, _, _, _ = typed_views if typed_views is not None else _collect_typed_views(state)
    candidates: list[dict[str, Any]] = []

    def _al(ref: Any) -> Any:
        return state.resolve_alias(ref) if isinstance(ref, str) else ref

    pending_cands = _generate_pending_candidates(state, pts, key_cache=key_cache)
    if pending_cands:
        candidates.extend(pending_cands)
        return candidates

    # 2. Ensure target structural entities in GoalSpec exist in `state.objects` before geometric search
    ops = goal_spec.operands
    gk = goal_spec.goal_kind
    seg_goal_origin = "DERIVED_OBJECT" if mode == "v2" else "AUXILIARY_CONSTRUCTION"

    def _ensure_point_list_plane(ref: Any, hint_lbl: str = "mp_goal") -> str | None:
        r = _al(ref)
        if isinstance(r, str) and r in pls:
            return r
        if isinstance(r, (list, tuple)) and len(r) >= 3:
            oid = _resolve_object_by_ref(state, r, "plane3", pts=pts, key_cache=key_cache)
            if oid:
                return oid
            r_pts = [_al(x) for x in r[:3]]
            if all(isinstance(x, str) and x in pts for x in r_pts):
                candidates.append(
                    {
                        "operator_id": "op.plane_through_three_points",
                        "inputs": {"a": r_pts[0], "b": r_pts[1], "c": r_pts[2]},
                        "params": {},
                        "overrides": {"plane": hint_lbl if hint_lbl not in state.objects else None},
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT",
                        "hint": f"Xác định mặt phẳng ({''.join(r_pts)}) từ ba điểm đã biết để làm cơ sở xét quan hệ hình học",
                    }
                )
        return None

    def _ensure_point_pair_line(ref: Any, hint_lbl: str = "dt_goal") -> str | None:
        r = _al(ref)
        if isinstance(r, str) and r in lns:
            return r
        if isinstance(r, (list, tuple)) and len(r) == 2:
            oid = _resolve_object_by_ref(state, r, "line3", pts=pts, key_cache=key_cache)
            if oid:
                return oid
            r_pts = [_al(x) for x in r]
            if all(isinstance(x, str) and x in pts for x in r_pts):
                candidates.append(
                    {
                        "operator_id": "op.line_through_points",
                        "inputs": {"a": r_pts[0], "b": r_pts[1]},
                        "params": {},
                        "overrides": {"line": hint_lbl if hint_lbl not in state.objects else None},
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT",
                        "hint": f"Dựng đường thẳng {r_pts[0]}{r_pts[1]} qua hai điểm phân biệt để xác định phương đường thẳng",
                    }
                )
        return None

    target_pl_id = _ensure_point_list_plane(ops.get("plane"), "mp_target") if "plane" in ops else None
    target_pl1_id = _ensure_point_list_plane(ops.get("plane1"), "mp_target_1") if "plane1" in ops else None
    target_pl2_id = _ensure_point_list_plane(ops.get("plane2"), "mp_target_2") if "plane2" in ops else None
    target_ln_id = _ensure_point_pair_line(ops.get("line"), "dt_target") if "line" in ops else None
    target_ln1_id = _ensure_point_pair_line(ops.get("line1"), "dt_target_1") if "line1" in ops else None
    target_ln2_id = _ensure_point_pair_line(ops.get("line2"), "dt_target_2") if "line2" in ops else None

    if gk in ("solid_volume", "circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume") and "base" in ops:
        target_pl_id = _ensure_point_list_plane(ops["base"], "mp_base")

    if gk in ("segment_length", "point_distance"):
        a, b = _al(ops.get("a")), _al(ops.get("b"))
        if a in pts and b in pts:
            if gk == "segment_length" or pts[a] != pts[b]:
                if pts[a] == pts[b] or _resolve_object_by_ref(state, [a, b], "segment3", pts=pts, key_cache=key_cache) is None:
                    candidates.append(
                        {
                            "operator_id": "op.connect_segment",
                            "inputs": {"a": a, "b": b},
                            "params": {},
                            "overrides": {"segment": f"seg_{a}_{b}" if f"seg_{a}_{b}" not in state.objects else None},
                            "pending_id": None,
                            "origin": seg_goal_origin,
                            "hint": f"Nối đoạn thẳng {a}{b} để xác định độ dài theo hệ mét đã cho",
                        }
                    )

    if gk == "polygon_area":
        verts = [_al(v) for v in (ops.get("points") or [])]
        if len(verts) >= 3 and all(v in pts for v in verts):
            for i in range(len(verts)):
                u, v = verts[i], verts[(i + 1) % len(verts)]
                if _resolve_object_by_ref(state, [u, v], "segment3", pts=pts, key_cache=key_cache) is None:
                    candidates.append(
                        {
                            "operator_id": "op.connect_segment",
                            "inputs": {"a": u, "b": v},
                            "params": {},
                            "overrides": {"segment": f"seg_{u}_{v}" if f"seg_{u}_{v}" not in state.objects else None},
                            "pending_id": None,
                            "origin": seg_goal_origin,
                            "hint": f"Nối cạnh đa giác {u}{v} để khép kín chu vi và tính diện tích đa giác",
                        }
                    )

    if gk in ("section_area", "construct_section") and target_pl_id and "solid_main" in state.objects and not state.pending:
        pl_k = state.objects[target_pl_id].canonical_geom_key
        if not any(r[0] == "section_of_solid_plane" and r[1][0] == pl_k for r in state.relations):
            candidates.append(
                {
                    "operator_id": "op.polyhedron_plane_section",
                    "inputs": {"solid": "solid_main", "plane": target_pl_id},
                    "params": {},
                    "overrides": {"section": "sec_goal"},
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": f"Tìm các đoạn giao tuyến của {target_pl_id} với từng mặt bên để khép kín thiết diện",
                }
            )

    if gk == "construct_intersection_line" and target_pl1_id and target_pl2_id and not state.pending:
        pk1 = state.objects[target_pl1_id].canonical_geom_key
        pk2 = state.objects[target_pl2_id].canonical_geom_key
        pair_k = tuple(sorted((pk1, pk2)))
        if pk1 != pk2 and not any(r[0] == "planes_intersection_line" and tuple(sorted((r[1][0], r[1][1]))) == pair_k for r in state.relations):
            candidates.append(
                {
                    "operator_id": "op.intersect_planes",
                    "inputs": {"plane1": target_pl1_id, "plane2": target_pl2_id},
                    "params": {},
                    "overrides": {"line": "ln_inter_goal" if "ln_inter_goal" not in state.objects else None},
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": f"Xác định giao tuyến chung của {target_pl1_id} và {target_pl2_id} qua hai điểm chung hoặc phương song song",
                }
            )

    # 3a. Point-to-plane foot & classical synthetic two-step path
    pt_target_id: str | None = None
    pl_target_id: str | None = None
    if gk == "distance_point_plane":
        pt_target_id = _al(ops.get("point"))
        pl_target_id = target_pl_id
    elif gk == "solid_volume":
        if ops.get("apex"):
            pt_target_id = _al(ops.get("apex"))
        elif ops.get("top_vertices"):
            pt_target_id = _al((ops.get("top_vertices") or [None])[0])
        pl_target_id = target_pl_id
    elif gk == "distance_line_plane" and target_ln_id and target_pl_id:
        lnk = state.objects[target_ln_id].canonical_geom_key
        plk = state.objects[target_pl_id].canonical_geom_key
        transfers = [r[1][2] for r in state.relations if r[0] == "distance_transfer_line_to_point" and r[1][0] == lnk and r[1][1] == plk]
        if not transfers:
            for pid, pval in sorted(pts.items()):
                if ("point_on_line", (canonical_point_key(pval), lnk)) in state.relations:
                    candidates.append(
                        {
                            "operator_id": "op.deduce_parallel_line_plane_transfer",
                            "inputs": {"line": target_ln_id, "plane": target_pl_id, "sample_point": pid},
                            "params": {},
                            "overrides": None,
                            "pending_id": None,
                            "origin": "DERIVED_OBJECT",
                            "hint": f"Chứng minh {target_ln_id} // {target_pl_id} để quy khoảng cách từ đường song song về khoảng cách từ điểm {pid}",
                        }
                    )
        else:
            pt_target_id = (state.key_to_ids.get(transfers[0]) or [None])[0]
            pl_target_id = target_pl_id
    elif gk == "distance_planes" and target_pl1_id and target_pl2_id:
        p1, p2 = pls[target_pl1_id], pls[target_pl2_id]
        pk1 = state.objects[target_pl1_id].canonical_geom_key
        pk2 = state.objects[target_pl2_id].canonical_geom_key
        with M.using(frame.chart_metric):
            is_par = pk1 != pk2 and MS.parallel_planes(p1, p2)
        if is_par:
            p1_pts = [pid for pid, pval in sorted(pts.items()) if p1.signed_eval(pval) == 0][:3]
            p2_pts = [pid for pid, pval in sorted(pts.items()) if p2.signed_eval(pval) == 0][:2]
            for pid in p1_pts:
                candidates.append(
                    {
                        "operator_id": "op.project_point_to_plane",
                        "inputs": {"point": pid, "plane": target_pl2_id},
                        "params": {},
                        "overrides": {"foot": f"H_{pid}", "segment": f"seg_{pid}_H", "line": f"ln_{pid}_H"},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Vì hai mặt phẳng song song, chọn {pid} ∈ {target_pl1_id} rồi hạ đường vuông góc xuống {target_pl2_id} để quy khoảng cách giữa hai mặt về khoảng cách từ điểm",
                    }
                )
            for pid in p2_pts:
                candidates.append(
                    {
                        "operator_id": "op.project_point_to_plane",
                        "inputs": {"point": pid, "plane": target_pl1_id},
                        "params": {},
                        "overrides": {"foot": f"H_{pid}", "segment": f"seg_{pid}_H", "line": f"ln_{pid}_H"},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Vì hai mặt phẳng song song, chọn {pid} ∈ {target_pl2_id} rồi hạ đường vuông góc xuống {target_pl1_id} để quy khoảng cách giữa hai mặt về khoảng cách từ điểm",
                    }
                )
            if enable_advanced_compositions and p1_pts and not pls[target_pl1_id].normal.cross(pls[target_pl2_id].normal).is_zero():
                candidates.append(
                    {
                        "operator_id": "op.plane_through_point_parallel_plane",
                        "inputs": {"point": p1_pts[0], "plane": target_pl2_id},
                        "params": {},
                        "overrides": {"plane": f"pl_par_{p1_pts[0]}" if f"pl_par_{p1_pts[0]}" not in pls else None},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Dựng mặt phẳng qua {p1_pts[0]} song song với {target_pl2_id}",
                    }
                )
    elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume") and target_pl_id and "solid_main" in state.objects and not state.pending:
        base_all = [_al(x) for x in (ops.get("base") or ())]
        _append_circumscribed_sphere_candidates(
            state, frame, pts, lns, pls, base_all, target_pl_id, candidates, reject_notes=reject_notes, key_cache=key_cache
        )
    elif gk == "angle_line_plane" and target_ln_id and target_pl_id:
        lnk = state.objects[target_ln_id].canonical_geom_key
        plk = state.objects[target_pl_id].canonical_geom_key
        with M.using(frame.chart_metric):
            is_par_rel = MS.parallel_line_plane(lns[target_ln_id], pls[target_pl_id])
            is_perp_rel = M.plane_covector(lns[target_ln_id].direction).cross(pls[target_pl_id].normal).is_zero()
        if is_par_rel:
            p_on_ln = next((pid for pid, pval in sorted(pts.items()) if ("point_on_line", (canonical_point_key(pval), lnk)) in state.relations), None)
            if p_on_ln:
                candidates.append(
                    {
                        "operator_id": "op.deduce_parallel_line_plane_transfer",
                        "inputs": {"line": target_ln_id, "plane": target_pl_id, "sample_point": p_on_ln},
                        "params": {},
                        "overrides": None,
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT",
                        "hint": f"Chứng minh {target_ln_id} // {target_pl_id}",
                    }
                )
        elif is_perp_rel:
            planar_lns = [lid for lid in sorted(lns) if ("line_in_plane", (state.objects[lid].canonical_geom_key, plk)) in state.relations]
            if len(planar_lns) >= 2:
                candidates.append(
                    {
                        "operator_id": "op.deduce_line_perp_plane_two_lines",
                        "inputs": {"line": target_ln_id, "planar_line1": planar_lns[0], "planar_line2": planar_lns[1], "plane": target_pl_id},
                        "params": {},
                        "overrides": None,
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT",
                        "hint": f"Chứng minh {target_ln_id} ⟂ {target_pl_id}",
                    }
                )
        else:
            meets = [r[1][2] for r in state.relations if r[0] == "line_plane_intersection_witness" and r[1][0] == lnk and r[1][1] == plk]
            if not meets:
                with M.using(frame.chart_metric):
                    meets = [
                        canonical_point_key(pval)
                        for _pid, pval in sorted(pts.items())
                        if pls[target_pl_id].signed_eval(pval) == 0
                        and ("point_on_line", (canonical_point_key(pval), lnk)) in state.relations
                        and MS.distance_sq_point_line(pval, lns[target_ln_id]) == 0
                    ]
            if not meets:
                candidates.append(
                    {
                        "operator_id": "op.intersect_line_plane",
                        "inputs": {"line": target_ln_id, "plane": target_pl_id},
                        "params": {},
                        "overrides": {"point": "I_meet" if "I_meet" not in pts else None},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Tìm giao điểm {target_ln_id} ∩ {target_pl_id}",
                    }
                )
            else:
                meet_k = meets[0]
                meet_id = (state.key_to_ids.get(meet_k) or [None])[0]
                if enable_advanced_compositions and not any(
                    r[0] == "line_plane_projection_witness" and r[1][0] == lnk and r[1][1] == plk for r in state.relations
                ):
                    candidates.append(
                        {
                            "operator_id": "op.project_line_to_plane",
                            "inputs": {"line": target_ln_id, "plane": target_pl_id},
                            "params": {},
                            "overrides": {"line": f"ln_proj_{target_ln_id}" if f"ln_proj_{target_ln_id}" not in lns else None},
                            "pending_id": None,
                            "origin": "AUXILIARY_CONSTRUCTION",
                            "hint": f"Chiếu vuông góc đường thẳng {target_ln_id} lên mặt phẳng {target_pl_id}",
                        }
                    )
                for pid, pval in sorted(pts.items()):
                    pk = canonical_point_key(pval)
                    if pk != meet_k and ("point_on_line", (pk, lnk)) in state.relations:
                        feet = [r[1][2] for r in state.relations if r[0] == "perp_point_plane_witness" and r[1][0] == pk and r[1][1] == plk]
                        if not feet:
                            pt_target_id = pid
                            pl_target_id = target_pl_id
                            break
                        foot_id = (state.key_to_ids.get(feet[0]) or [None])[0]
                        if meet_id and foot_id and _resolve_object_by_ref(state, [meet_id, foot_id], "segment3", pts=pts, key_cache=key_cache) is None:
                            candidates.append(
                                {
                                    "operator_id": "op.connect_segment",
                                    "inputs": {"a": meet_id, "b": foot_id},
                                    "params": {},
                                    "overrides": {"segment": f"seg_{meet_id}_{foot_id}" if f"seg_{meet_id}_{foot_id}" not in state.objects else None},
                                    "pending_id": None,
                                    "origin": "AUXILIARY_CONSTRUCTION",
                                    "hint": f"Dựng hình chiếu {meet_id}{foot_id} xác định góc giữa đường và mặt",
                                }
                            )

    par_distinct_lines = False
    if gk == "distance_skew_lines" and target_ln1_id and target_ln2_id:
        with M.using(frame.chart_metric):
            l1_v, l2_v = lns[target_ln1_id], lns[target_ln2_id]
            par_distinct_lines = (
                not MS.skew_lines(l1_v, l2_v)
                and MS.parallel_lines(l1_v, l2_v)
                and MS.distance_sq_parallel_lines(l1_v, l2_v) != 0
            )
    if par_distinct_lines:
        # Distinct parallel lines: the line-line distance is transferred to a point-line distance — drop the
        # perpendicular from a point of one line onto the other (no common-perpendicular / skew-only auxiliaries).
        pk1 = state.objects[target_ln1_id].canonical_geom_key
        pk2 = state.objects[target_ln2_id].canonical_geom_key
        for src_lk, tgt_lid, tgt_lk in ((pk1, target_ln2_id, pk2), (pk2, target_ln1_id, pk1)):
            if any(
                r[0] == "perp_point_line_witness" and r[1][1] == tgt_lk and ("point_on_line", (r[1][0], src_lk)) in state.relations
                for r in state.relations
            ):
                continue
            src_p = next(
                (pid for pid, pv in sorted(pts.items()) if ("point_on_line", (canonical_point_key(pv), src_lk)) in state.relations),
                None,
            )
            if src_p:
                candidates.append(
                    {
                        "operator_id": "op.project_point_to_line",
                        "inputs": {"point": src_p, "line": tgt_lid},
                        "params": {},
                        "overrides": {"foot": f"K_{src_p}", "segment": f"seg_{src_p}_K", "line": f"ln_{src_p}_K"},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Vì hai đường thẳng song song, chọn {src_p} trên một đường rồi hạ đường vuông góc xuống {tgt_lid}",
                    }
                )
    elif gk == "distance_skew_lines" and target_ln1_id and target_ln2_id:
        candidates.append(
            {
                "operator_id": "op.common_perpendicular_skew_lines",
                "inputs": {"line1": target_ln1_id, "line2": target_ln2_id},
                "params": {},
                "overrides": {"foot1": "P1_perp", "foot2": "P2_perp", "segment": "seg_common_perp", "line": "ln_common_perp"},
                "pending_id": None,
                "origin": "AUXILIARY_CONSTRUCTION",
                "hint": f"Dựng đoạn vuông góc chung của hai đường chéo nhau {target_ln1_id} và {target_ln2_id}",
            }
        )
        k1 = state.objects[target_ln1_id].canonical_geom_key
        k2 = state.objects[target_ln2_id].canonical_geom_key
        for host_lid, host_k, par_lid, par_k, pname in (
            (target_ln2_id, k2, target_ln1_id, k1, "pl_par_skew_1"),
            (target_ln1_id, k1, target_ln2_id, k2, "pl_par_skew_2"),
        ):
            existing_r = [
                sid
                for sid, sobj in sorted(state.objects.items())
                if sobj.object_kind == "plane3"
                and ("parallel_line_plane", (par_k, sobj.canonical_geom_key)) in state.relations
                and ("line_in_plane", (host_k, sobj.canonical_geom_key)) in state.relations
            ]
            if not existing_r:
                candidates.append(
                    {
                        "operator_id": "op.plane_through_line_parallel_line",
                        "inputs": {"host_line": host_lid, "parallel_to_line": par_lid},
                        "params": {},
                        "overrides": {"plane": pname if pname not in state.objects else None},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Dựng mặt phẳng phụ chứa {host_lid} và song song {par_lid}",
                    }
                )
            else:
                r_id = existing_r[0]
                par_pts = [
                    pid for pid, pval in sorted(pts.items())
                    if ("point_on_line", (canonical_point_key(pval), par_k)) in state.relations
                ]
                # Emit up to 2 distinct anchor points on par_k so a point with a perpendicular-face altitude witness
                # (e.g. foot of altitude on the base) is never shadowed by the 1st alphabetical endpoint.
                for pid in par_pts[:2]:
                    candidates.append(
                        {
                            "operator_id": "op.project_point_to_plane",
                            "inputs": {"point": pid, "plane": r_id},
                            "params": {},
                            "overrides": {"foot": f"H_{pid}", "segment": f"seg_{pid}_H", "line": f"ln_{pid}_H"},
                            "pending_id": None,
                            "origin": "AUXILIARY_CONSTRUCTION",
                            "hint": f"Hạ đường vuông góc từ {pid} xuống mặt phẳng phụ {r_id}",
                        }
                    )
        def _has_line_rel_to_plane(lk: str, plk: str) -> bool:
            return ("parallel_line_plane", (lk, plk)) in state.relations or ("line_in_plane", (lk, plk)) in state.relations

        if enable_advanced_compositions and not any(
            sobj.object_kind == "plane3" and _has_line_rel_to_plane(k1, sobj.canonical_geom_key) and _has_line_rel_to_plane(k2, sobj.canonical_geom_key)
            for sobj in state.objects.values()
        ):
            anchor_p = next(
                (pid for pid, pv in sorted(pts.items()) if ("point_on_line", (canonical_point_key(pv), k2)) in state.relations),
                None,
            )
            if anchor_p:
                candidates.append(
                    {
                        "operator_id": "op.plane_through_point_parallel_two_lines",
                        "inputs": {"point": anchor_p, "line1": target_ln1_id, "line2": target_ln2_id},
                        "params": {},
                        "overrides": {"plane": f"pl_p2l_{anchor_p}" if f"pl_p2l_{anchor_p}" not in pls else None},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Dựng mặt phẳng qua {anchor_p} song song với cả {target_ln1_id} và {target_ln2_id}",
                    }
                )

    if pt_target_id in pts and pl_target_id in pls:
        pk = canonical_point_key(pts[pt_target_id])
        plk = canonical_plane_key(pls[pl_target_id])
        already_witnessed = any(r[0] == "perp_point_plane_witness" and r[1][0] == pk and r[1][1] == plk for r in state.relations)
        if not already_witnessed:
            has_aux_foot_in_pl = any(
                n.node_type == "CONSTRUCTION"
                and n.producing_operation_id == "op.project_point_to_line"
                and (n.geometry_context.get("inputs") or {}).get("point") == pt_target_id
                and any(
                    oid in pts and oid in state.objects
                    and state.objects[oid].origin == "AUXILIARY_CONSTRUCTION"
                    and pls[pl_target_id].signed_eval(pts[oid]) == 0
                    for oid in n.output_objects
                )
                for n in state.nodes
            )
            existing_pl_foot: str | None = None
            if not has_aux_foot_in_pl:
                with M.using(frame.chart_metric):
                    pt_v = pts[pt_target_id]
                    pl_v = pls[pl_target_id]
                    for fid, fv in sorted(pts.items()):
                        if fid != pt_target_id and pl_v.signed_eval(fv) == 0:
                            diff_v = pt_v - fv
                            if not diff_v.is_zero() and M.plane_covector(diff_v).cross(pl_v.normal).is_zero():
                                existing_pl_foot = fid
                                break
                foot_lbl = existing_pl_foot or f"H_{pt_target_id}"
                seg_lbl = f"seg_{pt_target_id}_{existing_pl_foot}" if existing_pl_foot else f"seg_{pt_target_id}_H"
                ln_lbl = f"ln_{pt_target_id}_{existing_pl_foot}" if existing_pl_foot else f"ln_{pt_target_id}_H"
                proj_hint = (
                    f"Xác nhận {pt_target_id}{existing_pl_foot} là đường vuông góc từ {pt_target_id} xuống {pl_target_id}"
                    if existing_pl_foot
                    else f"Hạ đường vuông góc từ {pt_target_id} xuống {pl_target_id} để xác định chân đường cao và đoạn khoảng cách"
                )
                candidates.append(
                    {
                        "operator_id": "op.project_point_to_plane",
                        "inputs": {"point": pt_target_id, "plane": pl_target_id},
                        "params": {},
                        "overrides": {
                            "foot": foot_lbl,
                            "segment": seg_lbl if seg_lbl not in state.objects else None,
                            "line": ln_lbl if ln_lbl not in state.objects else None,
                        },
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT" if existing_pl_foot else "AUXILIARY_CONSTRUCTION",
                        "hint": proj_hint,
                    }
                )
            with M.using(frame.chart_metric):
                # Level lines first: a foot in the base is the one the learner can compute with. A foot that is already a
                # point of the figure needs no edge: whatever is built on one would rest on the perpendicular to be proven.
                edges_in_pl = [] if existing_pl_foot else [
                    lid
                    for lid, lval in sorted(lns.items(), key=lambda kv: (kv[1].direction.z != 0, kv[0]))
                    if ("line_in_plane", (state.objects[lid].canonical_geom_key, plk)) in state.relations
                    and MS.distance_sq_point_line(pts[pt_target_id], lval) > 0
                ]
            usable_edge = usable_level_edge = False
            plane_is_level = pls[pl_target_id].normal.x == 0 == pls[pl_target_id].normal.y
            for edge_id in edges_in_pl[:6]:
                edge_k = state.objects[edge_id].canonical_geom_key
                edge_ln = lns[edge_id]
                with M.using(frame.chart_metric):
                    third_pts = [
                        pid
                        for pid, pval in sorted(pts.items())
                        if pid != pt_target_id
                        and pls[pl_target_id].signed_eval(pval) == 0
                        and ("point_on_line", (canonical_point_key(pval), edge_k)) not in state.relations
                        and M.dot(pval - pts[pt_target_id], edge_ln.direction) == 0
                    ]
                for third_id in third_pts[:2]:
                    usable_edge = True
                    usable_level_edge = usable_level_edge or edge_ln.direction.z == 0
                    feet_on_edge = [
                        r[1][2]
                        for r in state.relations
                        if r[0] == "perp_point_line_witness" and r[1][0] == pk and r[1][1] == edge_k
                    ]
                    if not feet_on_edge:
                        if has_aux_foot_in_pl and usable_level_edge and not plane_is_level:
                            continue  # the method needs one foot, and the base offers it; a second only multiplies the search
                        candidates.append(
                            {
                                "operator_id": "op.project_point_to_line",
                                "inputs": {"point": pt_target_id, "line": edge_id},
                                "params": {},
                                "overrides": {"foot": f"M_{pt_target_id}", "segment": f"seg_{pt_target_id}_M", "line": f"ln_{pt_target_id}_M"},
                                "pending_id": None,
                                "origin": "AUXILIARY_CONSTRUCTION",
                                "hint": f"Kẻ hình chiếu vuông góc từ {pt_target_id} xuống {edge_id}",
                            }
                        )
                    else:
                        m_id = (state.key_to_ids.get(feet_on_edge[0]) or [None])[0]
                        if not m_id:
                            continue
                        aux_pl_id = _resolve_object_by_ref(state, [third_id, pt_target_id, m_id], "plane3", pts=pts, key_cache=key_cache)
                        slant_id = _resolve_object_by_ref(state, [third_id, m_id], "line3", pts=pts, key_cache=key_cache)
                        # BC ⊥ SA is known because SA ⊥ (ABCD) ⊃ BC; BC ⊥ SM would only follow from the claim being proven.
                        aux_n = (pts[third_id] - pts[m_id]).cross(pts[pt_target_id] - pts[m_id])
                        vert_id = next(
                            (
                                lid for lid, lval in sorted(lns.items())
                                if (lval.point - pts[m_id]).dot(aux_n) == 0 and lval.direction.dot(aux_n) == 0
                                and not (pts[pt_target_id] - pts[m_id]).cross(lval.direction).is_zero()
                                and any(
                                    rk == "perp_line_plane" and rops[0] == state.objects[lid].canonical_geom_key
                                    and ("line_in_plane", (edge_k, rops[1])) in state.relations
                                    for rk, rops in state.relations
                                )
                            ),
                            None,
                        ) or _resolve_object_by_ref(state, [third_id, pt_target_id], "line3", pts=pts, key_cache=key_cache)
                        am_id = _resolve_object_by_ref(state, [pt_target_id, m_id], "line3", pts=pts, key_cache=key_cache)
                        if aux_pl_id is None:
                            candidates.append(
                                {
                                    "operator_id": "op.plane_through_three_points",
                                    "inputs": {"a": third_id, "b": pt_target_id, "c": m_id},
                                    "params": {},
                                    "overrides": {"plane": f"pl_{third_id}{pt_target_id}{m_id}"},
                                    "pending_id": None,
                                    "origin": "AUXILIARY_CONSTRUCTION",
                                    "hint": f"Xét mặt phẳng phụ ({third_id}{pt_target_id}{m_id})",
                                }
                            )
                        if slant_id is None:
                            candidates.append(
                                {
                                    "operator_id": "op.line_through_points",
                                    "inputs": {"a": third_id, "b": m_id},
                                    "params": {},
                                    "overrides": {"line": f"ln_{third_id}_{m_id}"},
                                    "pending_id": None,
                                    "origin": "AUXILIARY_CONSTRUCTION",
                                    "hint": f"Nối {third_id}{m_id} trong mặt phẳng ({third_id}{pt_target_id}{m_id})",
                                }
                            )
                        if vert_id is None:
                            candidates.append(
                                {
                                    "operator_id": "op.line_through_points",
                                    "inputs": {"a": third_id, "b": pt_target_id},
                                    "params": {},
                                    "overrides": {"line": f"ln_{third_id}_{pt_target_id}"},
                                    "pending_id": None,
                                    "origin": "DERIVED_OBJECT",
                                    "hint": f"Xét đường thẳng {third_id}{pt_target_id}",
                                }
                            )
                        if aux_pl_id and slant_id and vert_id and am_id:
                            aux_plk = state.objects[aux_pl_id].canonical_geom_key
                            if ("perp_line_plane", (edge_k, aux_plk)) not in state.relations:
                                candidates.append(
                                    {
                                        "operator_id": "op.deduce_line_perp_plane_two_lines",
                                        "inputs": {"line": edge_id, "planar_line1": am_id, "planar_line2": vert_id, "plane": aux_pl_id},
                                        "params": {},
                                        "overrides": None,
                                        "pending_id": None,
                                        "origin": "DERIVED_OBJECT",
                                        "hint": f"Chứng minh {edge_id} ⟂ {aux_pl_id} vì vuông góc với hai đường cắt nhau",
                                    }
                                )
                            else:
                                slant_k = state.objects[slant_id].canonical_geom_key
                                feet_on_slant = [
                                    r[1][2]
                                    for r in state.relations
                                    if r[0] == "perp_point_line_witness" and r[1][0] == pk and r[1][1] == slant_k
                                ]
                                if not feet_on_slant:
                                    perp_rel_key = ("perp_line_plane", (edge_k, aux_plk))
                                    req_rel_nid = state.relation_node_ids.get(perp_rel_key)
                                    candidates.append(
                                        {
                                            "operator_id": "op.project_point_to_line",
                                            "inputs": {"point": pt_target_id, "line": slant_id},
                                            "params": {},
                                            "overrides": {"foot": f"K_alt_{pt_target_id}", "segment": f"seg_{pt_target_id}_K", "line": f"ln_{pt_target_id}_K"},
                                            "pending_id": None,
                                            "origin": "AUXILIARY_CONSTRUCTION",
                                            "hint": f"Kẻ đường vuông góc từ {pt_target_id} xuống {slant_id}",
                                            "extra_dep_nids": (req_rel_nid,) if req_rel_nid else (),
                                        }
                                    )
                                else:
                                    k_id = (state.key_to_ids.get(feet_on_slant[0]) or [None])[0]
                                    ak_ln_id = _resolve_object_by_ref(state, [pt_target_id, k_id], "line3", pts=pts, key_cache=key_cache) if k_id else None
                                    if k_id and ak_ln_id:
                                        perp_rel_key = ("perp_line_plane", (edge_k, aux_plk))
                                        req_rel_nid = state.relation_node_ids.get(perp_rel_key)
                                        candidates.append(
                                            {
                                                "operator_id": "op.deduce_line_perp_plane_two_lines",
                                                "inputs": {
                                                    "line": ak_ln_id,
                                                    "planar_line1": edge_id,
                                                    "planar_line2": slant_id,
                                                    "plane": pl_target_id,
                                                    "anchor_on_plane": k_id,
                                                },
                                                "params": {},
                                                "overrides": None,
                                                "pending_id": None,
                                                "origin": "DERIVED_OBJECT",
                                                "hint": f"Chứng minh {ak_ln_id} ⟂ {pl_target_id} do vuông góc với {slant_id} và {edge_id}",
                                                "extra_dep_nids": (req_rel_nid,) if req_rel_nid else (),
                                            }
                                        )

            if not usable_edge and not has_aux_foot_in_pl and existing_pl_foot is None:
                # No drawn line serves, so join two points of the plane instead (the diagonal BD of the base).
                src = pts[pt_target_id]
                in_pl = [p for p, v in sorted(pts.items()) if v != src and pls[pl_target_id].signed_eval(v) == 0]
                with M.using(frame.chart_metric):
                    joins = [
                        (a, b)
                        for a, b in itertools.combinations(in_pl, 2)
                        if _resolve_object_by_ref(state, [a, b], "line3", pts=pts, key_cache=key_cache) is None
                        and any(
                            M.dot(pts[t] - src, pts[b] - pts[a]) == 0
                            and not (pts[t] - pts[a]).cross(pts[b] - pts[a]).is_zero()
                            for t in in_pl
                        )
                    ]
                if joins:
                    a, b = min(joins, key=lambda ab: pts[ab[0]].z + pts[ab[1]].z)
                    candidates.append(
                        {
                            "operator_id": "op.line_through_points",
                            "inputs": {"a": a, "b": b},
                            "params": {},
                            "overrides": {"line": f"ln_{a}_{b}"},
                            "pending_id": None,
                            "origin": "AUXILIARY_CONSTRUCTION",
                            "hint": f"Nối {a}{b} trong {pl_target_id}",
                        }
                    )

    # 3b. Point-to-line projection + Three-Perpendiculars 2-step alternative
    if gk == "distance_point_line":
        pt_dpl = _al(ops.get("point"))
        if pt_dpl in pts and target_ln_id in lns:
            pk_dpl = canonical_point_key(pts[pt_dpl])
            lnk_dpl = state.objects[target_ln_id].canonical_geom_key
            already_dpl = any(r[0] == "perp_point_line_witness" and r[1][0] == pk_dpl and r[1][1] == lnk_dpl for r in state.relations)
            if not already_dpl:
                with M.using(frame.chart_metric):
                    existing_foot = next(
                        (
                            pid
                            for pid, pval in sorted(pts.items())
                            if pval != pts[pt_dpl]
                            and MS.distance_sq_point_line(pval, lns[target_ln_id]) == 0
                            and M.dot(pts[pt_dpl] - pval, lns[target_ln_id].direction) == 0
                        ),
                        None,
                    )
                if existing_foot is not None:
                    dpl_hint = f"Nối {pt_dpl}{existing_foot} và kiểm chứng {pt_dpl}{existing_foot} vuông góc với {target_ln_id} tại {existing_foot} đã có"
                else:
                    dpl_hint = f"Hạ chân đường vuông góc từ {pt_dpl} xuống {target_ln_id}"
                candidates.append(
                    {
                        "operator_id": "op.project_point_to_line",
                        "inputs": {"point": pt_dpl, "line": target_ln_id},
                        "params": {},
                        "overrides": {
                            "foot": existing_foot or f"H_{pt_dpl}",
                            "segment": f"seg_{pt_dpl}_H" if f"seg_{pt_dpl}_H" not in state.objects else None,
                            "line": f"ln_{pt_dpl}_H" if f"ln_{pt_dpl}_H" not in state.objects else None,
                        },
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT" if existing_foot else "AUXILIARY_CONSTRUCTION",
                        "hint": dpl_hint,
                    }
                )
                if mode == "v2":
                    host_pls = [
                        plid
                        for plid, plval in sorted(pls.items())
                        if ("line_in_plane", (lnk_dpl, state.objects[plid].canonical_geom_key)) in state.relations
                        and plval.signed_eval(pts[pt_dpl]) != 0
                    ]
                    for hpl_id in host_pls[:2]:
                        hpl_k = state.objects[hpl_id].canonical_geom_key
                        feet_pl = [r[1][2] for r in state.relations if r[0] == "perp_point_plane_witness" and r[1][0] == pk_dpl and r[1][1] == hpl_k]
                        if not feet_pl:
                            candidates.append(
                                {
                                    "operator_id": "op.project_point_to_plane",
                                    "inputs": {"point": pt_dpl, "plane": hpl_id},
                                    "params": {},
                                    "overrides": {"foot": f"O_{pt_dpl}_{hpl_id}", "segment": f"seg_{pt_dpl}_O", "line": f"ln_{pt_dpl}_O"},
                                    "pending_id": None,
                                    "origin": "AUXILIARY_CONSTRUCTION",
                                    "hint": f"Từ {pt_dpl} hạ đường vuông góc xuống {hpl_id}",
                                }
                            )
                        else:
                            foot_pl_id = (state.key_to_ids.get(feet_pl[0]) or [None])[0]
                            if foot_pl_id and foot_pl_id != pt_dpl:
                                with M.using(frame.chart_metric):
                                    foot_on_ln = MS.distance_sq_point_line(pts[foot_pl_id], lns[target_ln_id]) == 0
                                if not foot_on_ln:
                                    fk2 = [r[1][2] for r in state.relations if r[0] == "perp_point_line_witness" and r[1][0] == canonical_point_key(pts[foot_pl_id]) and r[1][1] == lnk_dpl]
                                    if not fk2:
                                        candidates.append(
                                            {
                                                "operator_id": "op.project_point_to_line",
                                                "inputs": {"point": foot_pl_id, "line": target_ln_id},
                                                "params": {},
                                                "overrides": {"foot": f"K_{pt_dpl}_ln", "segment": f"seg_{foot_pl_id}_K", "line": f"ln_{foot_pl_id}_K"},
                                                "pending_id": None,
                                                "origin": "AUXILIARY_CONSTRUCTION",
                                                "hint": f"Từ hình chiếu {foot_pl_id} kẻ vuông góc tới {target_ln_id}",
                                            }
                                        )
                                    else:
                                        k_ln_id = (state.key_to_ids.get(fk2[0]) or [None])[0]
                                        aux_pl_k_id = _resolve_object_by_ref(state, [pt_dpl, foot_pl_id, k_ln_id], "plane3", pts=pts, key_cache=key_cache) if k_ln_id else None
                                        if k_ln_id and aux_pl_k_id is None:
                                            candidates.append(
                                                {
                                                    "operator_id": "op.plane_through_three_points",
                                                    "inputs": {"a": pt_dpl, "b": foot_pl_id, "c": k_ln_id},
                                                    "params": {},
                                                    "overrides": {"plane": f"pl_{pt_dpl}{foot_pl_id}{k_ln_id}"},
                                                    "pending_id": None,
                                                    "origin": "AUXILIARY_CONSTRUCTION",
                                                    "hint": f"Xác định mặt phẳng ba đường vuông góc qua {pt_dpl}, {foot_pl_id}, {k_ln_id}",
                                                }
                                            )
                                        elif k_ln_id and aux_pl_k_id:
                                            perp_pl_ln = _resolve_object_by_ref(state, [pt_dpl, foot_pl_id], "line3", pts=pts, key_cache=key_cache)
                                            base_ln_k = _resolve_object_by_ref(state, [foot_pl_id, k_ln_id], "line3", pts=pts, key_cache=key_cache)
                                            pk_ln = _resolve_object_by_ref(state, [pt_dpl, k_ln_id], "line3", pts=pts, key_cache=key_cache)
                                            if pk_ln is None:
                                                candidates.append(
                                                    {
                                                        "operator_id": "op.line_through_points",
                                                        "inputs": {"a": pt_dpl, "b": k_ln_id},
                                                        "params": {},
                                                        "overrides": {"line": f"ln_{pt_dpl}_{k_ln_id}"},
                                                        "pending_id": None,
                                                        "origin": "AUXILIARY_CONSTRUCTION",
                                                        "hint": f"Nối {pt_dpl} và {k_ln_id}",
                                                    }
                                                )
                                            elif perp_pl_ln and base_ln_k:
                                                aux_plk = state.objects[aux_pl_k_id].canonical_geom_key
                                                if ("perp_line_plane", (lnk_dpl, aux_plk)) not in state.relations:
                                                    candidates.append(
                                                        {
                                                            "operator_id": "op.deduce_line_perp_plane_two_lines",
                                                            "inputs": {"line": target_ln_id, "planar_line1": perp_pl_ln, "planar_line2": base_ln_k, "plane": aux_pl_k_id},
                                                            "params": {},
                                                            "overrides": None,
                                                            "pending_id": None,
                                                            "origin": "DERIVED_OBJECT",
                                                            "hint": f"Chứng minh {target_ln_id} vuông góc mặt phẳng {aux_pl_k_id}",
                                                        }
                                                    )
                                                else:
                                                    candidates.append(
                                                        {
                                                            "operator_id": "op.deduce_planar_perp_from_perp_plane",
                                                            "inputs": {"perp_line": target_ln_id, "line_in_plane": pk_ln, "host_plane": aux_pl_k_id},
                                                            "params": {},
                                                            "overrides": None,
                                                            "pending_id": None,
                                                            "origin": "DERIVED_OBJECT",
                                                            "hint": f"Suy ra {pk_ln} vuông góc với {target_ln_id} (định lý ba đường vuông góc)",
                                                        }
                                                    )
                if enable_advanced_compositions:
                    perp_pls_dpl = [
                        plid for plid in sorted(pls)
                        if ("perp_line_plane", (lnk_dpl, state.objects[plid].canonical_geom_key)) in state.relations
                        and ("point_on_plane", (pk_dpl, state.objects[plid].canonical_geom_key)) in state.relations
                    ]
                    if not perp_pls_dpl:
                        candidates.append(
                            {
                                "operator_id": "op.plane_through_point_perp_line",
                                "inputs": {"point": pt_dpl, "line": target_ln_id},
                                "params": {},
                                "overrides": {"plane": f"pl_dpl_{pt_dpl}" if f"pl_dpl_{pt_dpl}" not in pls else None},
                                "pending_id": None,
                                "origin": "AUXILIARY_CONSTRUCTION",
                                "hint": f"Dựng mặt phẳng qua {pt_dpl} vuông góc với {target_ln_id}",
                            }
                        )
                    else:
                        pl_dpl_id = perp_pls_dpl[0]
                        candidates.append(
                            {
                                "operator_id": "op.intersect_line_plane",
                                "inputs": {"line": target_ln_id, "plane": pl_dpl_id},
                                "params": {},
                                "overrides": {"point": f"H_{pt_dpl}_pl" if f"H_{pt_dpl}_pl" not in pts else None},
                                "pending_id": None,
                                "origin": "AUXILIARY_CONSTRUCTION",
                                "hint": f"Tìm giao điểm của {target_ln_id} và mặt phẳng vuông góc {pl_dpl_id}",
                            }
                        )

    if enable_advanced_compositions and gk in ("distance_point_plane", "polygon_area", "construct_point") and len(pts) <= 6 and not state.pending:
        if not any(r[0] == "triangle_orthocenter_witness" for r in state.relations):
            base_tri_cands = [pid for pid in sorted(frame.points) if pid != ops.get("point")]
            if len(base_tri_cands) >= 3:
                a_o, b_o, c_o = base_tri_cands[:3]
                if not (pts[b_o] - pts[a_o]).cross(pts[c_o] - pts[a_o]).is_zero():
                    candidates.append(
                        {
                            "operator_id": "op.triangle_orthocenter",
                            "inputs": {"a": a_o, "b": b_o, "c": c_o},
                            "params": {},
                            "overrides": {"point": f"H_orth_{a_o}{b_o}{c_o}" if f"H_orth_{a_o}{b_o}{c_o}" not in pts else None},
                            "pending_id": None,
                            "origin": "AUXILIARY_CONSTRUCTION",
                            "hint": f"Dựng trực tâm tam giác {a_o}{b_o}{c_o}",
                        }
                    )

    # 3c. Skew/intersecting angle between lines
    if gk == "angle_lines" and target_ln1_id and target_ln2_id:
        la, lb = lns[target_ln1_id], lns[target_ln2_id]
        if not la.direction.cross(lb.direction).is_zero():
            if (lb.point - la.point).dot(la.direction.cross(lb.direction)) == 0:
                candidates.append(
                    {
                        "operator_id": "op.intersect_coplanar_lines",
                        "inputs": {"line1": target_ln1_id, "line2": target_ln2_id},
                        "params": {},
                        "overrides": {"point": "I_lines" if "I_lines" not in pts else None},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Xác định giao điểm của {target_ln1_id} và {target_ln2_id}",
                    }
                )
            else:
                k1, k2 = state.objects[target_ln1_id].canonical_geom_key, state.objects[target_ln2_id].canonical_geom_key

                def _anchor_rank(pid: str, other: E.Line3) -> tuple[int, int, int, int, int, str]:
                    obj = state.objects.get(pid)
                    ck = obj.canonical_geom_key if obj else ""
                    perp_c = sum(1 for rk, rops in state.relations if ck in rops and rk.startswith("perp_"))
                    tot_c = sum(1 for _, rops in state.relations if ck in rops)
                    not_given = 0 if (obj and obj.origin == "GIVEN_OBJECT") else 1
                    # The parallel through this point already joins two known points (AB ∥ CD): nothing new to draw.
                    new_line = 0 if any(
                        q != pid and (qv - pts[pid]).cross(other.direction).is_zero() for q, qv in pts.items()
                    ) else 1
                    # Next best: the parallel stays in a plane of the figure (through C, parallel to BD, inside the base).
                    off_plane = 0 if any(
                        pl.signed_eval(pts[pid]) == 0 and pl.signed_eval(other.point) == 0
                        and pl.signed_eval(other.point + other.direction) == 0 for pl in pls.values()
                    ) else 1
                    return (new_line, off_plane, not_given, -perp_c, -tot_c, pid)

                anchored: list[tuple[tuple[int, int], str, str, str]] = []
                for on_id, on_key, par_id in ((target_ln1_id, k1, target_ln2_id), (target_ln2_id, k2, target_ln1_id)):
                    ranks = [
                        _anchor_rank(pid, lns[par_id]) for pid, pval in pts.items()
                        if ("point_on_line", (canonical_point_key(pval), on_key)) in state.relations
                    ]
                    if ranks:
                        best = min(ranks)
                        anchored.append((best[:2], best[-1], on_id, par_id))
                # When an existing edge is already the parallel, drawing a new one is only a longer way round.
                anchored = [x for x in anchored if x[0][0] == min(y[0][0] for y in anchored)]
                for _, pid, on_id, par_id in sorted(anchored, key=lambda x: x[0]):
                    candidates.append(
                        {
                            "operator_id": "op.line_parallel_through_point",
                            "inputs": {"point": pid, "line": par_id},
                            "params": {},
                            "overrides": {"line": f"par_{par_id}_{pid}"},
                            "pending_id": None,
                            "origin": "AUXILIARY_CONSTRUCTION",
                            "hint": f"Qua {pid} ∈ {on_id} dựng đường thẳng song song với {par_id}",
                        }
                    )

    # 3d. Dihedral / plane-plane angle
    if gk == "angle_plane_plane" and target_pl1_id and target_pl2_id:
        pk1 = state.objects[target_pl1_id].canonical_geom_key
        pk2 = state.objects[target_pl2_id].canonical_geom_key
        pair_k = tuple(sorted((pk1, pk2)))
        edges = [r[1][2] for r in state.relations if r[0] == "planes_intersection_line" and tuple(sorted((r[1][0], r[1][1]))) == pair_k]
        if not edges:
            candidates.append(
                {
                    "operator_id": "op.intersect_planes",
                    "inputs": {"plane1": target_pl1_id, "plane2": target_pl2_id},
                    "params": {},
                    "overrides": {"line": "delta_inter" if "delta_inter" not in lns else None},
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": f"Tìm giao tuyến của hai mặt phẳng {target_pl1_id} và {target_pl2_id}",
                }
            )
        else:
            edge_k = edges[0]
            edge_id = (state.key_to_ids.get(edge_k) or [None])[0]
            if edge_id:
                edge_ln = lns[edge_id]
                pl1_obj, pl2_obj = pls[target_pl1_id], pls[target_pl2_id]
                anchor_candidates: list[tuple[int, int, str]] = []
                with M.using(frame.chart_metric):
                    for vid, vval in sorted(pts.items()):
                        if MS.distance_sq_point_line(vval, edge_ln) != 0:
                            continue
                        has_perp_r1 = any(
                            pl1_obj.signed_eval(qval) == 0
                            and MS.distance_sq_point_line(qval, edge_ln) > 0
                            and M.dot(qval - vval, edge_ln.direction) == 0
                            for qid, qval in pts.items()
                        )
                        has_perp_r2 = any(
                            pl2_obj.signed_eval(qval) == 0
                            and MS.distance_sq_point_line(qval, edge_ln) > 0
                            and M.dot(qval - vval, edge_ln.direction) == 0
                            for qid, qval in pts.items()
                        )
                        if has_perp_r1 and has_perp_r2:
                            is_derived_or_mid = 0 if (vid not in frame.points or any(
                                n.producing_operation_id in ("op.midpoint_segment", "op.project_point_to_line")
                                and vid in n.output_objects
                                for n in state.nodes
                            )) else 1
                            anchor_candidates.append((is_derived_or_mid, 0 if vid in state.objects and state.objects[vid].origin != "GIVEN_OBJECT" else 1, vid))
                anchor_candidates.sort()
                dihedral_inputs: dict[str, str] = {"plane1": target_pl1_id, "plane2": target_pl2_id, "edge": edge_id}
                if anchor_candidates:
                    chosen_anchor = anchor_candidates[0][2]
                    dihedral_inputs["vertex"] = chosen_anchor
                    dihedral_hint = f"Dựng góc phẳng nhị diện tại {chosen_anchor} trên giao tuyến {edge_id} qua hai tia nằm trong {target_pl1_id}, {target_pl2_id} và cùng vuông góc với {edge_id}"
                else:
                    dihedral_hint = f"Dựng góc phẳng nhị diện của hai mặt phẳng qua hai tia vuông góc giao tuyến {edge_id}"
                candidates.append(
                    {
                        "operator_id": "op.construct_dihedral_linear_angle",
                        "inputs": dihedral_inputs,
                        "params": {},
                        "overrides": {
                            "ray1": "ray_p1" if "ray_p1" not in lns else None,
                            "ray2": "ray_p2" if "ray_p2" not in lns else None,
                            "perp_plane": "pl_dihedral" if "pl_dihedral" not in pls else None,
                        },
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": dihedral_hint,
                    }
                )
                with M.using(frame.chart_metric):
                    for pid, pval in sorted(pts.items()):
                        if pls[target_pl1_id].signed_eval(pval) == 0 and MS.distance_sq_point_line(pval, lns[edge_id]) > 0:
                            feet = [r[1][2] for r in state.relations if r[0] == "perp_point_line_witness" and r[1][0] == canonical_point_key(pval) and r[1][1] == edge_k]
                            if not feet:
                                candidates.append(
                                    {
                                        "operator_id": "op.project_point_to_line",
                                        "inputs": {"point": pid, "line": edge_id},
                                        "params": {},
                                        "overrides": {"foot": f"M_{pid}_edge", "segment": f"seg_{pid}_M_edge", "line": f"ln_{pid}_M_edge"},
                                        "pending_id": None,
                                        "origin": "AUXILIARY_CONSTRUCTION",
                                        "hint": f"Từ {pid} kẻ đường vuông góc tới {edge_id} để tìm mặt phẳng vuông góc giao tuyến",
                                    }
                                )
                            else:
                                m_id = (state.key_to_ids.get(feet[0]) or [None])[0]
                                if m_id:
                                    for other_id, oval in sorted(pts.items()):
                                        if other_id != pid and pls[target_pl2_id].signed_eval(oval) == 0 and M.dot(oval - pval, lns[edge_id].direction) == 0:
                                            if len({other_id, pid, m_id}) == 3:
                                                aux_pl_id = _resolve_object_by_ref(state, [other_id, pid, m_id], "plane3", pts=pts, key_cache=key_cache)
                                                l_a = _resolve_object_by_ref(state, [pid, m_id], "line3", pts=pts, key_cache=key_cache)
                                                l_b = _resolve_object_by_ref(state, [other_id, pid], "line3", pts=pts, key_cache=key_cache)
                                                if aux_pl_id is None:
                                                    candidates.append(
                                                        {
                                                            "operator_id": "op.plane_through_three_points",
                                                            "inputs": {"a": other_id, "b": pid, "c": m_id},
                                                            "params": {},
                                                            "overrides": {"plane": f"pl_orth_{other_id}{pid}{m_id}"},
                                                            "pending_id": None,
                                                            "origin": "AUXILIARY_CONSTRUCTION",
                                                            "hint": f"Tạo mặt phẳng vuông góc với giao tuyến qua {other_id}, {pid}, {m_id}",
                                                        }
                                                    )
                                                if l_b is None:
                                                    candidates.append(
                                                        {
                                                            "operator_id": "op.line_through_points",
                                                            "inputs": {"a": other_id, "b": pid},
                                                            "params": {},
                                                            "overrides": {"line": f"ln_{other_id}_{pid}"},
                                                            "pending_id": None,
                                                            "origin": "DERIVED_OBJECT",
                                                            "hint": f"Dựng đường vuông góc phụ qua {other_id} và {pid}",
                                                        }
                                                    )
                                                if aux_pl_id and l_a and l_b:
                                                    candidates.append(
                                                        {
                                                            "operator_id": "op.deduce_line_perp_plane_two_lines",
                                                            "inputs": {"line": edge_id, "planar_line1": l_a, "planar_line2": l_b, "plane": aux_pl_id},
                                                            "params": {},
                                                            "overrides": None,
                                                            "pending_id": None,
                                                            "origin": "DERIVED_OBJECT",
                                                            "hint": f"Chứng minh {edge_id} ⟂ {aux_pl_id}",
                                                        }
                                                    )
                            if not enable_advanced_compositions:
                                break
                if enable_advanced_compositions:
                    perp_edge_pls = [plid for plid in sorted(pls) if ("perp_line_plane", (edge_k, state.objects[plid].canonical_geom_key)) in state.relations]
                    if not perp_edge_pls:
                        cut_pt = next(
                            (pid for pid, pval in sorted(pts.items()) if pls[target_pl1_id].signed_eval(pval) == 0 and MS.distance_sq_point_line(pval, lns[edge_id]) > 0),
                            None,
                        )
                        if cut_pt:
                            candidates.append(
                                {
                                    "operator_id": "op.plane_through_point_perp_line",
                                    "inputs": {"point": cut_pt, "line": edge_id},
                                    "params": {},
                                    "overrides": {"plane": f"pl_cut_{cut_pt}" if f"pl_cut_{cut_pt}" not in pls else None},
                                    "pending_id": None,
                                    "origin": "AUXILIARY_CONSTRUCTION",
                                    "hint": f"Dựng mặt phẳng qua {cut_pt} vuông góc giao tuyến {edge_id}",
                                }
                            )
                    else:
                        plp_id = perp_edge_pls[0]
                        plp_k = state.objects[plp_id].canonical_geom_key
                        for target_face_id, ray_lbl in ((target_pl1_id, f"ray_c1_{plp_id}"), (target_pl2_id, f"ray_c2_{plp_id}")):
                            tf_k = state.objects[target_face_id].canonical_geom_key
                            tpair = tuple(sorted((tf_k, plp_k)))
                            if not any(r[0] == "planes_intersection_line" and tuple(sorted((r[1][0], r[1][1]))) == tpair for r in state.relations):
                                candidates.append(
                                    {
                                        "operator_id": "op.intersect_planes",
                                        "inputs": {"plane1": target_face_id, "plane2": plp_id},
                                        "params": {},
                                        "overrides": {"line": ray_lbl if ray_lbl not in lns else None},
                                        "pending_id": None,
                                        "origin": "AUXILIARY_CONSTRUCTION",
                                        "hint": f"Tìm giao tuyến của {target_face_id} với mặt phẳng vuông góc {plp_id}",
                                    }
                                )

    if gk in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
        if "solid_main" in state.objects and not any(r[0] == "inscribed_sphere_witness" for r in state.relations):
            req_ins_ctr = str(ops.get("center_label") or "").strip()
            ins_ctr_override = (
                req_ins_ctr
                if (req_ins_ctr and req_ins_ctr not in pts)
                else ("I_in" if "I_in" not in pts else None)
            )
            candidates.append(
                {
                    "operator_id": "op.inscribed_sphere_polyhedron",
                    "inputs": {"solid": "solid_main"},
                    "params": {},
                    "overrides": {
                        "center": ins_ctr_override,
                        "sphere": "sph_in" if "sph_in" not in state.objects else None,
                    },
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": f"Tìm tâm {ins_ctr_override or 'I'} cách đều mọi mặt của khối đa diện và xác định mặt cầu nội tiếp",
                }
            )

    if gk in (
        "sphere_plane_section_radius",
        "sphere_plane_section_area",
        "sphere_plane_section_circumference",
        "construct_sphere_plane_circle",
        "sphere_plane_tangent_point",
    ):
        spheres_map = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "sphere3"}
        sph_id: str | None = None
        if isinstance(ops.get("sphere"), str):
            r_sp = _al(ops["sphere"])
            if r_sp in spheres_map:
                sph_id = r_sp
        req_skind = str(ops.get("sphere_kind") or "")
        if sph_id is None and spheres_map:
            if req_skind in ("circumscribed", "inscribed"):
                sph_id = next((sid for sid, sw in sorted(spheres_map.items()) if getattr(sw, "sphere_kind", "") == req_skind), None)
            else:
                sph_id = next(iter(sorted(spheres_map)))
        if sph_id is None and ops.get("sphere_kind") == "inscribed" and "solid_main" in state.objects:
            candidates.append(
                {
                    "operator_id": "op.inscribed_sphere_polyhedron",
                    "inputs": {"solid": "solid_main"},
                    "params": {},
                    "overrides": {"center": "I_in" if "I_in" not in pts else None, "sphere": "sph_in" if "sph_in" not in state.objects else None},
                    "pending_id": None,
                    "origin": "DERIVED_OBJECT",
                    "hint": "Dựng mặt cầu nội tiếp trước khi xét giao hoặc tiếp xúc với mặt phẳng",
                }
            )
        elif (
            sph_id is None
            and "solid_main" in state.objects
            and (req_skind == "circumscribed" or (enable_advanced_compositions and req_skind != "inscribed" and not frame.spheres))
        ):
            base_all_c: list[Any] = [_al(x) for x in (ops.get("base") or ())]
            base_pl_c = _ensure_point_list_plane(base_all_c, "mp_base_csph") if len(base_all_c) >= 3 else None
            if base_pl_c is None:
                base_pl_c = next((pid for pid in sorted(pls) if pid.startswith("day_")), None) or target_pl_id
                if base_pl_c is not None and not base_all_c:
                    bpl_val = pls[base_pl_c]
                    base_all_c = [pid for pid, pv in sorted(pts.items()) if pid in frame.points and bpl_val.signed_eval(pv) == 0]
            if base_pl_c is not None and len(base_all_c) >= 3:
                _append_circumscribed_sphere_candidates(
                    state, frame, pts, lns, pls, base_all_c, base_pl_c, candidates, reject_notes=reject_notes, key_cache=key_cache
                )
        if sph_id is not None and target_pl_id is not None:
            sph_w = spheres_map[sph_id]
            pl_w = pls[target_pl_id]
            with M.using(frame.chart_metric):
                d_sq = MS.distance_sq_point_plane(sph_w.center, pl_w)
                foot_pt = None
                if d_sq <= sph_w.radius_sq:
                    from app.simulation.geometry import kernel as K_mod
                    foot_pt = K_mod.project_point_onto_plane(sph_w.center, pl_w)
            existing_foot = next((pid for pid in state.key_to_ids.get(canonical_point_key(foot_pt), ()) if pid in pts), None) if foot_pt is not None else None
            if d_sq > sph_w.radius_sq:
                if reject_notes is not None:
                    reject_notes.append(("DEGENERATE_DISJOINT_NO_INTERSECTION", "Mặt phẳng không cắt và không tiếp xúc mặt cầu (d > R)."))
            elif gk == "sphere_plane_tangent_point":
                if d_sq != sph_w.radius_sq:
                    if reject_notes is not None:
                        reject_notes.append(("IMPOSSIBLE_TANGENCY", "Khoảng cách từ tâm mặt cầu tới mặt phẳng không bằng bán kính (d != R)."))
                else:
                    foot_lbl = existing_foot or ("T_tan" if "T_tan" not in pts else None)
                    candidates.append(
                        {
                            "operator_id": "op.sphere_plane_tangency",
                            "inputs": {"sphere": sph_id, "plane": target_pl_id},
                            "params": {},
                            "overrides": {
                                "foot": foot_lbl,
                                "segment": f"seg_{sph_id}_tan" if f"seg_{sph_id}_tan" not in state.objects else None,
                                "line": f"ln_{sph_id}_tan" if f"ln_{sph_id}_tan" not in state.objects else None,
                            },
                            "pending_id": None,
                            "origin": "DERIVED_OBJECT",
                            "hint": f"Kiểm chứng d(tâm, {target_pl_id}) = R và xác định tiếp điểm trên {target_pl_id}",
                        }
                    )
            else:
                if d_sq == sph_w.radius_sq:
                    if reject_notes is not None:
                        reject_notes.append(("DEGENERATE_TANGENCY_NOT_CIRCLE", "Mặt phẳng tiếp xúc mặt cầu tại một điểm, không tạo đường tròn giao tuyến."))
                else:
                    foot_lbl = existing_foot or ("H_sph" if "H_sph" not in pts else None)
                    candidates.append(
                        {
                            "operator_id": "op.sphere_plane_intersection",
                            "inputs": {"sphere": sph_id, "plane": target_pl_id},
                            "params": {},
                            "overrides": {
                                "foot": foot_lbl,
                                "circle": "circ_sec" if "circ_sec" not in state.objects else None,
                            },
                            "pending_id": None,
                            "origin": "DERIVED_OBJECT",
                            "hint": f"Hạ hình chiếu từ tâm mặt cầu xuống {target_pl_id} và dựng đường tròn giao tuyến",
                        }
                    )

    if gk in ("curved_section_area", "construct_curved_section", "curved_section_radius", "curved_volume_ratio", "curved_residual_volume"):
        c_solids = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "curved_solid3"}
        cs_id = _al(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else (next(iter(sorted(c_solids)), None))
        if cs_id in c_solids and target_pl_id is not None:
            cs_val = c_solids[cs_id]
            csk = canonical_curved_solid_key(cs_val.kind, cs_val.anchor, cs_val.apex_or_top, cs_val.radius_sq, height_sq=cs_val.height_sq)
            plk = state.objects[target_pl_id].canonical_geom_key
            existing_sec = [r[1][2] for r in state.relations if r[0] == "curved_section_witness" and r[1][0] == csk and r[1][1] == plk]
            if not existing_sec:
                candidates.append(
                    {
                        "operator_id": "op.curved_solid_plane_section",
                        "inputs": {"curved_solid": cs_id, "plane": target_pl_id},
                        "params": {},
                        "overrides": {"section": "csec_1" if "csec_1" not in state.objects else None},
                        "pending_id": None,
                        "origin": "DERIVED_OBJECT",
                        "hint": f"Cắt mặt {cs_id} bởi mặt phẳng {target_pl_id} trong miền hữu hạn chính xác",
                    }
                )
            elif gk in ("curved_volume_ratio", "curved_residual_volume") and not any(
                r[0] == "derived_cone_subsolid_witness" and r[1][0] == csk and r[1][1] in existing_sec for r in state.relations
            ):
                sec_id = next(
                    (
                        oid for oid, o in sorted(state.objects.items())
                        if o.object_kind == "curved_section3" and canonical_curved_section_key(o.exact_value) in existing_sec
                    ),
                    None,
                )
                if sec_id is not None:
                    der_lbl = ops.get("derived_id") if isinstance(ops.get("derived_id"), str) and ops.get("derived_id") not in state.objects else ("csolid_sub" if "csolid_sub" not in state.objects else None)
                    candidates.append(
                        {
                            "operator_id": "op.derive_cone_subsolid_from_section",
                            "inputs": {"curved_solid": cs_id, "section": sec_id},
                            "params": {},
                            "overrides": {"sub_solid": der_lbl},
                            "pending_id": None,
                            "origin": "DERIVED_OBJECT",
                            "hint": f"Từ đỉnh và đường tròn thiết diện {sec_id}, dẫn xuất khối nón nhỏ đồng dạng",
                        }
                    )

    if gk in (
        "curved_circumscribed_sphere_radius",
        "curved_circumscribed_sphere_surface_area",
        "curved_circumscribed_sphere_volume",
        "curved_inscribed_sphere_radius",
        "curved_inscribed_sphere_surface_area",
        "curved_inscribed_sphere_volume",
    ):
        is_in_c = gk.startswith("curved_inscribed_sphere_")
        c_solids = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "curved_solid3"}
        cs_id = _al(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else (next(iter(sorted(c_solids)), None))
        if cs_id in c_solids:
            cs_val = c_solids[cs_id]
            from ..geometry import curved as CV

            cs_spec_c = CV.KHOI_CONG.get(CV.LOAI_TU_NGUON.get(getattr(cs_val, "kind", ""), ""), None)
            if cs_spec_c is not None and cs_spec_c.co_truc:
                has_apex_c = cs_spec_c.vai_dinh == "đỉnh"
                csk = canonical_curved_solid_key(cs_val.kind, cs_val.anchor, cs_val.apex_or_top, cs_val.radius_sq, height_sq=cs_val.height_sq)
                if is_in_c:
                    if has_apex_c:
                        rel_w, op_w, sph_id_pref, hint_w = (
                            "inscribed_sphere_cone_witness",
                            "op.inscribed_sphere_cone",
                            "sph_in",
                            "Xác định tâm trên trục hình nón từ thiết diện qua trục và dựng mặt cầu nội tiếp",
                        )
                    else:
                        rel_w, op_w, sph_id_pref, hint_w = (
                            "inscribed_sphere_cylinder_witness",
                            "op.inscribed_sphere_cylinder",
                            "sph_in",
                            "Xác định trung điểm trục hình trụ và dựng mặt cầu nội tiếp",
                        )
                else:
                    if has_apex_c:
                        rel_w, op_w, sph_id_pref, hint_w = (
                            "circumscribed_sphere_cone_witness",
                            "op.circumscribed_sphere_cone",
                            "sph_circum",
                            "Xác định tâm trên trục và mặt cầu ngoại tiếp hình nón",
                        )
                    else:
                        rel_w, op_w, sph_id_pref, hint_w = (
                            "circumscribed_sphere_cylinder_witness",
                            "op.circumscribed_sphere_cylinder",
                            "sph_circum",
                            "Xác định trung điểm trục hình trụ và dựng mặt cầu ngoại tiếp",
                        )
                if not any(r[0] == rel_w and r[1][0] == csk for r in state.relations):
                    pref_ctr = ops.get("center_label") if isinstance(ops.get("center_label"), str) and ops.get("center_label") not in pts else ("I_in" if is_in_c and "I_in" not in pts else ("I_sph" if "I_sph" not in pts else None))
                    candidates.append(
                        {
                            "operator_id": op_w,
                            "inputs": {"curved_solid": cs_id},
                            "params": {},
                            "overrides": {"center": pref_ctr, "sphere": sph_id_pref if sph_id_pref not in state.objects else None},
                            "pending_id": None,
                            "origin": "DERIVED_OBJECT",
                            "hint": hint_w,
                        }
                    )

    return candidates


#: Operations that place a NEW point off every drawn plane by fiat (the foot of a perpendicular to a plane, the two
#: feet of a common perpendicular). A ruler-and-square learner cannot locate such a point without a certificate.
_SPATIAL_FOOT_OPS = frozenset({
    "op.project_point_to_plane",
    "op.common_perpendicular_skew_lines",
    "op.project_line_to_plane",
})
#: Operations that certify a perpendicular to a plane; a later foot on that plane is located by them.
_PLANE_PERP_CERTIFICATE_OPS = frozenset({
    "op.deduce_line_perp_plane_two_lines",
    "op.plane_through_point_perp_line",
    "op.line_perp_plane_through_point",
})


def unlocated_spatial_feet(pg: ConstructionProofGraph, frame: InitialGeometryFrame | None = None) -> int:
    """Number of spatial feet a plan asserts without locating them — the complete-plan ranking key.

    A foot is located when it is an existing point (an edge as common perpendicular, a projection onto a given
    centre), when an earlier node certifies a perpendicular to the plane it lies on (the auxiliary-plane method), or
    when the presentation decomposes the projection into the three-perpendiculars steps ("Xét mặt (KEF). Trong (KEF),
    kẻ EI ⊥ KF" / "Trong đáy, kẻ AI ⊥ BC, nối SI …") — the same detector the presentation uses, so the ranking and
    the learner's steps never disagree. Planar feet (point onto a line) are always constructible and never count."""
    from .educational_presentation import detect_perp_face_altitude_witness

    certified: set[str] = set()
    has_point_plane_proj = False
    n = 0
    for node in pg.nodes:
        op = node.producing_operation_id or ""
        if op in _PLANE_PERP_CERTIFICATE_OPS:
            certified.update(i for i in node.input_object_ids if getattr(pg.objects.get(i), "object_kind", "") == "plane3")
            certified.update(o for o in node.output_objects if getattr(pg.objects.get(o), "object_kind", "") == "plane3")
            continue
        if node.node_type != "CONSTRUCTION" or op not in _SPATIAL_FOOT_OPS:
            continue
        if op == "op.project_line_to_plane":
            if not has_point_plane_proj and not (set(node.input_object_ids) & certified):
                n += 1
            continue
        if op == "op.project_point_to_plane":
            has_point_plane_proj = True
        new_feet = [
            o for o in node.output_objects
            if getattr(pg.objects.get(o), "object_kind", "") == "point3" and pg.objects[o].origin != "GIVEN_OBJECT"
        ]
        if not new_feet or set(node.input_object_ids) & certified:
            continue
        # One foot of the common perpendicular already exists (AA′ vs BD: the foot on AA′ is A): the other is the
        # foot from that point to a line — a planar drop in the plane (A, BD), located like any point-to-line foot.
        if op == "op.common_perpendicular_skew_lines":
            if len(new_feet) < 2:
                continue
            # Two unlocated spatial feet placed by fiat strictly trail a 1-foot parallel-plane projection.
            n += 2
            continue
        if (
            frame is not None
            and op == "op.project_point_to_plane"
            and len(node.input_object_ids) >= 2
            and detect_perp_face_altitude_witness(frame, pg, node.input_object_ids[0], node.input_object_ids[1], new_feet[0], {}) is not None
        ):
            continue
        n += 1
    return n


def _feet_off_the_base(pg: ConstructionProofGraph) -> int:
    """Feet dropped on slanted lines; between plans that cost the same, the one that works in the base comes first."""
    lines = (
        pg.objects[i].exact_value
        for node in pg.nodes if node.producing_operation_id == "op.project_point_to_line"
        for i in node.input_object_ids if i in pg.objects and pg.objects[i].object_kind == "line3"
    )
    return sum(line.direction.z != 0 for line in lines)


def _plan_footprint(pg: ConstructionProofGraph) -> str:
    """Substantive plan identity used to deduplicate collected plans: operator multiset + derived geometry keys."""
    ops_used = tuple(sorted(n.producing_operation_id or "" for n in pg.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")))
    geom_footprint = tuple(
        sorted(o.canonical_geom_key for o in pg.objects.values() if o.origin in ("AUXILIARY_CONSTRUCTION", "DERIVED_OBJECT") and o.object_kind != "quantity")
    )
    return f"{ops_used}::{geom_footprint}"


def _resolve_goal_plane_key(state: PlannerSearchState, ref: Any) -> tuple[str | None, E.Plane3 | None]:
    r = state.resolve_alias(ref) if isinstance(ref, str) else ref
    if isinstance(r, str) and r in state.objects and state.objects[r].object_kind == "plane3":
        obj = state.objects[r]
        return obj.canonical_geom_key, obj.exact_value
    if isinstance(r, (list, tuple)) and len(r) >= 3:
        pts_map = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
        rs = [state.resolve_alias(str(x)) if isinstance(x, str) else x for x in r[:3]]
        if all(isinstance(x, str) and x in pts_map for x in rs):
            try:
                pl = E.Plane3.through(pts_map[rs[0]], pts_map[rs[1]], pts_map[rs[2]])
                return canonical_plane_key(pl), pl
            except E.GeometryError:
                return None, None
    return None, None


def _compute_goal_heuristic(state: PlannerSearchState, goal_spec: GoalSpec) -> float:
    """Per-goal target-specific structural heuristic (ZERO numerical oracles)."""
    gk = goal_spec.goal_kind
    ops = goal_spec.operands
    if gk == "distance_point_plane":
        pt_id = state.resolve_alias(str(ops.get("point"))) if isinstance(ops.get("point"), str) else None
        pl_k, pl_v = _resolve_goal_plane_key(state, ops.get("plane"))
        if pt_id and pt_id in state.objects and state.objects[pt_id].object_kind == "point3" and pl_k and pl_v is not None:
            if pl_v.signed_eval(state.objects[pt_id].exact_value) == 0:
                return 0.0
            pk = state.objects[pt_id].canonical_geom_key
            if any(r[0] == "perp_point_plane_witness" and r[1][0] == pk and r[1][1] == pl_k for r in state.relations):
                return 0.0
            if any(r[0] == "perp_point_line_witness" and r[1][0] == pk for r in state.relations):
                return 0.9
            return 1.5
        return 1.5
    if gk in ("distance_line_plane", "distance_planes", "solid_volume"):
        pl_ref = ops.get("plane") or ops.get("plane1") or ops.get("base")
        pl_k, _ = _resolve_goal_plane_key(state, pl_ref)
        if pl_k:
            if gk == "solid_volume" and isinstance(ops.get("apex"), str):
                ap_id = state.resolve_alias(ops["apex"])
                if ap_id in state.objects and state.objects[ap_id].object_kind == "point3":
                    ak = state.objects[ap_id].canonical_geom_key
                    if any(r[0] == "perp_point_plane_witness" and r[1][0] == ak and r[1][1] == pl_k for r in state.relations):
                        return 0.0
            elif any(r[0] == "perp_point_plane_witness" and r[1][1] == pl_k for r in state.relations):
                return 0.0
        elif any(r[0] == "perp_point_plane_witness" for r in state.relations):
            return 0.0
        return 1.5 if not any(r[0] == "perp_point_line_witness" for r in state.relations) else 0.9
    if gk == "distance_skew_lines":
        if any(r[0] == "common_perpendicular_witness" for r in state.relations):
            return 0.0
        return 0.8 if any(r[0] == "parallel_line_plane" for r in state.relations) else 1.5
    if gk == "angle_plane_plane":
        pk1, _ = _resolve_goal_plane_key(state, ops.get("plane1"))
        pk2, _ = _resolve_goal_plane_key(state, ops.get("plane2"))
        if pk1 and pk2:
            pair_k = tuple(sorted((pk1, pk2)))
            if any(r[0] == "dihedral_linear_angle_witness" and tuple(sorted((r[1][0], r[1][1]))) == pair_k for r in state.relations):
                return 0.0
            if any(r[0] == "planes_intersection_line" and tuple(sorted((r[1][0], r[1][1]))) == pair_k for r in state.relations):
                return 0.7
            return 1.5
        return 1.5 if not any(r[0] == "planes_intersection_line" for r in state.relations) else 0.7
    if gk in ("curved_section_area", "construct_curved_section", "curved_section_radius"):
        return 0.0 if any(r[0] == "curved_section_witness" for r in state.relations) else 1.0
    if gk in ("curved_volume_ratio", "curved_residual_volume"):
        if any(r[0] == "derived_cone_subsolid_witness" for r in state.relations):
            return 0.0
        return 0.5 if any(r[0] == "curved_section_witness" for r in state.relations) else 1.5
    if gk in ("curved_circumscribed_sphere_radius", "curved_circumscribed_sphere_surface_area", "curved_circumscribed_sphere_volume"):
        return 0.0 if any(r[0] in ("circumscribed_sphere_cone_witness", "circumscribed_sphere_cylinder_witness") for r in state.relations) else 1.0
    if gk in ("curved_inscribed_sphere_radius", "curved_inscribed_sphere_surface_area", "curved_inscribed_sphere_volume"):
        return 0.0 if any(r[0] in ("inscribed_sphere_cone_witness", "inscribed_sphere_cylinder_witness") for r in state.relations) else 1.0
    if gk in ("curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area", "length_ratio"):
        return 0.0
    if gk in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
        return 0.0 if any(r[0] == "inscribed_sphere_witness" for r in state.relations) else 1.0
    if gk in ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference", "construct_sphere_plane_circle"):
        return 0.0 if any(r[0] == "sphere_plane_circle_witness" for r in state.relations) else 1.0
    if gk == "sphere_plane_tangent_point":
        return 0.0 if any(r[0] == "sphere_plane_tangent_witness" for r in state.relations) else 1.0
    if gk in ("section_area", "construct_section"):
        pl_k, _ = _resolve_goal_plane_key(state, ops.get("plane"))
        if pl_k and any(r[0] == "section_of_solid_plane" and len(r[1]) >= 1 and pl_k in r[1] for r in state.relations):
            return 0.0
        if pl_k is None and any(r[0] == "section_of_solid_plane" for r in state.relations):
            return 0.0
        return 1.0
    if gk == "construct_intersection_line":
        pk1, _ = _resolve_goal_plane_key(state, ops.get("plane1"))
        pk2, _ = _resolve_goal_plane_key(state, ops.get("plane2"))
        if pk1 and pk2:
            pair_k = tuple(sorted((pk1, pk2)))
            if any(r[0] == "planes_intersection_line" and tuple(sorted((r[1][0], r[1][1]))) == pair_k for r in state.relations):
                return 0.0
        elif any(r[0] == "planes_intersection_line" for r in state.relations):
            return 0.0
        return 1.0
    if gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
        if any(r[0] == "circumscribed_sphere_witness" for r in state.relations):
            return 0.0
        base_refs = {state.resolve_alias(x) for x in (ops.get("base") or ()) if isinstance(x, str)}
        pts_map = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
        base_vals = [pts_map[b] for b in base_refs if b in pts_map]
        base_pl_k = None
        if len(base_vals) >= 3:
            try:
                base_pl_k = canonical_plane_key(E.Plane3.through(base_vals[0], base_vals[1], base_vals[2]))
            except E.GeometryError:
                base_pl_k = None
        circum_keys = {r[1][0] for r in state.relations if r[0] == "triangle_circumcenter_witness" and r[1]}
        has_circumcenter = bool(circum_keys) or any(r[0] == "triangle_circumcenter_witness" for r in state.relations)
        pts_by_k = {canonical_point_key(v): v for v in pts_map.values()}
        for ck in circum_keys:
            if ck not in pts_by_k and ck.startswith("pt(") and ck.endswith(")"):
                try:
                    c_parts = [Fraction(x) for x in ck[3:-1].split(",")]
                    if len(c_parts) == 3:
                        pts_by_k[ck] = E.Vec3(c_parts[0], c_parts[1], c_parts[2])
                except (ValueError, ZeroDivisionError):
                    pass
        ax_lines = [
            o.exact_value
            for o in state.objects.values()
            if o.object_kind == "line3"
            and base_pl_k is not None
            and ("perp_line_plane", (o.canonical_geom_key, base_pl_k)) in state.relations
            and (
                not circum_keys
                or any(
                    ("point_on_line", (ck, o.canonical_geom_key)) in state.relations
                    or (ck in pts_by_k and (pts_by_k[ck] - o.exact_value.point).cross(o.exact_value.direction).is_zero())
                    for ck in circum_keys
                )
            )
        ]
        # Require circumcenter to exist or avoid counting an arbitrary lateral edge before circumcenter exists
        has_axis = bool(has_circumcenter and ax_lines)

        non_base_mid_keys: list[tuple[E.Point3, str, str]] = []
        top_pts = [pv for pid, pv in pts_map.items() if pid not in base_refs and state.objects[pid].origin == "GIVEN_OBJECT"]
        bot_pts = [pv for pid, pv in pts_map.items() if pid in base_refs]
        for tv in top_pts:
            for bv in bot_pts:
                if tv != bv:
                    mv = (tv + bv).scale(Fraction(1, 2))
                    mk = canonical_point_key(mv)
                    if mk in state.key_to_ids:
                        lnk = canonical_line_key(E.Line3.through(tv, bv))
                        non_base_mid_keys.append((mv, mk, lnk))

        has_mid = bool(non_base_mid_keys) or any(
            n.producing_operation_id == "op.midpoint_segment" for n in state.nodes
        )
        bis_planes = [
            o.exact_value
            for o in state.objects.values()
            if o.object_kind == "plane3"
            and any(
                o.exact_value.signed_eval(mv) == 0 and ("perp_line_plane", (lnk, o.canonical_geom_key)) in state.relations
                for mv, _mk, lnk in non_base_mid_keys
            )
        ]
        has_bis_plane = bool(bis_planes)
        has_center = False
        if has_bis_plane and ax_lines:
            for bpl in bis_planes:
                for axl in ax_lines:
                    for pv in pts_map.values():
                        if bpl.signed_eval(pv) == 0 and (pv - axl.point).cross(axl.direction).is_zero():
                            has_center = True
                            break
                    if has_center:
                        break
                if has_center:
                    break

        if not has_circumcenter and not has_axis:
            return 3.6
        if not has_axis:
            return 2.8
        if not has_mid:
            return 2.1
        if not has_bis_plane:
            return 1.4
        if not has_center:
            return 0.6
        return 0.2
    return 0.0


def _compute_heuristic(state: PlannerSearchState, goal_specs: tuple[GoalSpec, ...]) -> float:
    """Structural admissible-style goal distance estimate (ZERO numerical oracles)."""
    h = float(len(state.pending))
    for goal_spec in goal_specs:
        h += _compute_goal_heuristic(state, goal_spec)
    return h


def _goal_missing_operand_reason(frame: InitialGeometryFrame, goal_specs: tuple[GoalSpec, ...]) -> str | None:
    """Detect explicitly missing/undeclared point or plane references in GoalSpec."""
    known_pts = set(frame.points.keys()) | {p.output_label for p in frame.pending_constructions if p.output_label}
    known_other = set(frame.lines.keys()) | set(frame.planes.keys()) | set(frame.segments.keys())
    pending_planes = {p.output_label for p in frame.pending_constructions if p.output_label and p.operator_id.startswith("op.plane_")}
    known_all = known_pts | known_other | pending_planes

    def _check_pt(ref: Any, label: str) -> str | None:
        if isinstance(ref, str) and ref not in known_pts:
            return f"Goal operand {label!r}={ref!r} is missing from known points and pending constructions."
        return None

    for gs in goal_specs:
        ops = gs.operands
        gk = gs.goal_kind
        if gk in ("segment_length", "point_distance"):
            for k in ("a", "b"):
                err = _check_pt(ops.get(k), k)
                if err:
                    return err
        elif gk == "construct_point":
            tgt = ops.get("target_object_id")
            if isinstance(tgt, str) and tgt not in known_pts:
                return f"Target point {tgt!r} is missing."
        elif gk in ("section_area", "construct_section"):
            ref = ops.get("plane")
            if isinstance(ref, list):
                for x in ref:
                    if isinstance(x, str) and x not in known_pts:
                        return f"Operand {x!r} in 'plane' is missing."
            elif isinstance(ref, str) and ref not in known_all:
                return f"Operand 'plane'={ref!r} is missing."
        elif gk in ("construct_intersection_line", "distance_planes"):
            for pk in ("plane1", "plane2"):
                ref = ops.get(pk)
                if isinstance(ref, list):
                    for x in ref:
                        if isinstance(x, str) and x not in known_pts:
                            return f"Operand {x!r} in {pk!r} is missing."
                elif isinstance(ref, str) and ref not in known_all:
                    return f"Operand {pk!r}={ref!r} is missing."
        elif gk in ("distance_point_plane", "distance_point_line", "angle_line_plane", "distance_line_plane"):
            if gk in ("distance_point_plane", "distance_point_line"):
                err = _check_pt(ops.get("point"), "point")
                if err:
                    return err
                other_k = "plane" if gk == "distance_point_plane" else "line"
            else:
                lref = ops.get("line")
                if isinstance(lref, list):
                    for x in lref:
                        if isinstance(x, str) and x not in known_pts:
                            return f"Operand {x!r} in 'line' is missing."
                elif isinstance(lref, str) and lref not in known_all:
                    return f"Operand 'line'={lref!r} is missing."
                other_k = "plane"
            ref = ops.get(other_k)
            if isinstance(ref, list):
                for x in ref:
                    if isinstance(x, str) and x not in known_pts:
                        return f"Operand {x!r} in {other_k!r} is missing."
            elif isinstance(ref, str) and ref not in known_all:
                return f"Operand {other_k!r}={ref!r} is missing."
        elif gk in ("angle_lines", "distance_skew_lines"):
            for lk in ("line1", "line2"):
                ref = ops.get(lk)
                if isinstance(ref, list):
                    for x in ref:
                        if isinstance(x, str) and x not in known_pts:
                            return f"Operand {x!r} in {lk!r} is missing."
                elif isinstance(ref, str) and ref not in known_all:
                    return f"Operand {lk!r}={ref!r} is missing."
        elif gk == "angle_plane_plane":
            for pk in ("plane1", "plane2"):
                ref = ops.get(pk)
                if isinstance(ref, list):
                    for x in ref:
                        if isinstance(x, str) and x not in known_pts:
                            return f"Operand {x!r} in {pk!r} is missing."
                elif isinstance(ref, str) and ref not in known_all:
                    return f"Operand {pk!r}={ref!r} is missing."
        elif gk == "polygon_area":
            pts_ref = ops.get("points") or ()
            if len(pts_ref) < 3:
                return "polygon_area goal requires at least 3 vertices."
            for x in pts_ref:
                err = _check_pt(x, "points")
                if err:
                    return err
        elif gk == "solid_volume":
            base = ops.get("base") or ()
            if len(base) < 3:
                return "solid_volume goal requires at least 3 base vertices."
            for x in base:
                err = _check_pt(x, "base")
                if err:
                    return err
            if ops.get("apex"):
                err = _check_pt(ops.get("apex"), "apex")
                if err:
                    return err
            elif ops.get("top_vertices"):
                for x in ops.get("top_vertices"):
                    err = _check_pt(x, "top_vertices")
                    if err:
                        return err
            else:
                return "solid_volume goal requires either apex or top_vertices."
        elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume", "inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
            base = ops.get("base") or ()
            if len(base) < 3:
                return f"{gk} goal requires at least 3 base vertices."
            for x in base:
                err = _check_pt(x, "base")
                if err:
                    return err
        elif gk in ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference", "construct_sphere_plane_circle", "sphere_plane_tangent_point"):
            ref_pl = ops.get("plane")
            if isinstance(ref_pl, list):
                for x in ref_pl:
                    if isinstance(x, str) and x not in known_pts:
                        return f"Operand {x!r} in 'plane' is missing."
            elif isinstance(ref_pl, str) and ref_pl not in known_all:
                return f"Operand 'plane'={ref_pl!r} is missing."
        elif gk in ("curved_section_area", "construct_curved_section", "curved_section_radius", "curved_volume_ratio", "curved_residual_volume"):
            ref_pl = ops.get("plane")
            if isinstance(ref_pl, list):
                for x in ref_pl:
                    if isinstance(x, str) and x not in known_pts:
                        return f"Operand {x!r} in 'plane' is missing."
            elif isinstance(ref_pl, str) and ref_pl not in known_all:
                return f"Operand 'plane'={ref_pl!r} is missing."
        elif gk == "length_ratio":
            for sk in ("segment1", "segment2"):
                seg_r = ops.get(sk) or ()
                if len(seg_r) != 2:
                    return f"length_ratio operand {sk!r} requires 2 points."
                for x in seg_r:
                    err = _check_pt(x, sk)
                    if err:
                        return err
    return None


def _goal_invalid_precondition(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goals: tuple[GoalSpec, ...],
    *,
    mode: str,
) -> tuple[str, str, str, dict[str, Any]] | None:
    """Detect mathematically invalid/degenerate goal preconditions before search frontier expansion."""
    pts = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    pls = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "plane3"}
    deg_status = "DEGENERATE_CONSTRUCTION" if mode == "v2" else "CONTRADICTORY_CONSTRAINTS"

    def _resolve_plane_checked(ref: Any, label: str) -> tuple[E.Plane3 | None, tuple[str, str, str, dict[str, Any]] | None]:
        r = state.resolve_alias(ref) if isinstance(ref, str) else ref
        if isinstance(r, str):
            if r in pls:
                return pls[r], None
            return None, None
        if isinstance(r, (list, tuple)):
            if len(r) < 3:
                return None, (
                    deg_status,
                    "DEGENERATE_UNDEFINED_PLANE",
                    f"Plane operand {label!r} requires at least 3 distinct non-collinear points.",
                    {"classification": "DEGENERATE_UNDEFINED_PLANE", "operand": label},
                )
            resolved_ids = [state.resolve_alias(str(x)) if isinstance(x, str) else x for x in r]
            if not all(isinstance(x, str) and x in pts for x in resolved_ids):
                return None, None
            try:
                pl = E.Plane3.through(pts[resolved_ids[0]], pts[resolved_ids[1]], pts[resolved_ids[2]])
            except E.GeometryError:
                return None, (
                    deg_status,
                    "DEGENERATE_COLLINEAR_POINTS",
                    f"Plane operand {label!r} points {list(r[:3])} are collinear or coincident.",
                    {"classification": "COLLINEAR_PLANE_POINTS", "operand": label},
                )
            for extra_id in resolved_ids[3:]:
                if pl.signed_eval(pts[extra_id]) != 0:
                    return None, (
                        "CONTRADICTORY_CONSTRAINTS",
                        "NON_COPLANAR_POINTS",
                        f"Plane operand {label!r} points are not coplanar.",
                        {"classification": "NON_COPLANAR_PLANE_POINTS", "operand": label},
                    )
            return pl, None
        return None, None

    def _resolve_line_checked(ref: Any, label: str) -> tuple[E.Line3 | None, tuple[str, str, str, dict[str, Any]] | None]:
        r = state.resolve_alias(ref) if isinstance(ref, str) else ref
        if isinstance(r, str):
            obj = state.objects.get(r)
            if obj is not None and obj.object_kind == "line3":
                return obj.exact_value, None
            return None, None
        if isinstance(r, (list, tuple)) and len(r) == 2:
            resolved_ids = [state.resolve_alias(str(x)) if isinstance(x, str) else x for x in r]
            if not all(isinstance(x, str) and x in pts for x in resolved_ids):
                return None, None
            if pts[resolved_ids[0]] == pts[resolved_ids[1]]:
                return None, (
                    deg_status,
                    "DEGENERATE_COINCIDENT_POINTS",
                    f"Line operand {label!r} points {list(r)} coincide; the line is undefined.",
                    {"classification": "DEGENERATE_UNDEFINED_LINE", "operand": label},
                )
            return E.Line3.through(pts[resolved_ids[0]], pts[resolved_ids[1]]), None
        return None, None

    for gs in goals:
        gk = gs.goal_kind
        ops = gs.operands
        if gk == "distance_skew_lines":
            l1, err1 = _resolve_line_checked(ops.get("line1"), "line1")
            if err1 is not None:
                return err1
            l2, err2 = _resolve_line_checked(ops.get("line2"), "line2")
            if err2 is not None:
                return err2
            if l1 is not None and l2 is not None:
                with M.using(frame.chart_metric):
                    is_skew = MS.skew_lines(l1, l2)
                    is_par = (not is_skew) and MS.parallel_lines(l1, l2)
                    is_coincident = is_par and MS.distance_sq_parallel_lines(l1, l2) == 0
                if is_coincident:
                    return (
                        deg_status,
                        "DEGENERATE_CONTAINED_INFINITE_INTERSECTION",
                        f"PRECONDITION_COINCIDENT_LINES: Target lines for {gk} coincide.",
                        {"classification": "COINCIDENT_LINES", "goal_kind": gk, "mathematical_set_distance": "0"},
                    )
                if not is_skew and not is_par:
                    return (
                        deg_status,
                        "DEGENERATE_NON_SKEW_LINES",
                        "PRECONDITION_INTERSECTING_LINES: Target lines are coplanar and intersect; a line-line distance witness (common perpendicular or parallel transfer) does not exist.",
                        {"classification": "INTERSECTING_LINES", "goal_kind": gk, "mathematical_inf_distance": "0"},
                    )
        elif gk in ("distance_planes", "construct_intersection_line"):
            p1, err1 = _resolve_plane_checked(ops.get("plane1"), "plane1")
            if err1 is not None:
                return err1
            p2, err2 = _resolve_plane_checked(ops.get("plane2"), "plane2")
            if err2 is not None:
                return err2
            if p1 is not None and p2 is not None:
                pk1, pk2 = canonical_plane_key(p1), canonical_plane_key(p2)
                if pk1 == pk2:
                    return (
                        deg_status,
                        "DEGENERATE_CONTAINED_INFINITE_INTERSECTION",
                        f"PRECONDITION_COINCIDENT_PLANES: Target planes for {gk} coincide.",
                        {"classification": "COINCIDENT_PLANES", "goal_kind": gk, "mathematical_set_distance": "0"},
                    )
                with M.using(frame.chart_metric):
                    is_par = MS.parallel_planes(p1, p2)
                if gk == "distance_planes" and not is_par:
                    return (
                        deg_status,
                        "IMPOSSIBLE_PERPENDICULARITY",
                        "PRECONDITION_INTERSECTING_PLANES: Target planes intersect and are not parallel; AXO distance_planes contract requires distinct parallel planes.",
                        {"classification": "INTERSECTING_PLANES_NOT_PARALLEL", "goal_kind": gk, "mathematical_inf_distance": "0"},
                    )
                if gk == "construct_intersection_line" and is_par:
                    return (
                        deg_status,
                        "DEGENERATE_PARALLEL_NO_INTERSECTION",
                        "PRECONDITION_PARALLEL_PLANES: Target planes are strictly parallel and have empty intersection.",
                        {"classification": "PARALLEL_PLANES_NO_INTERSECTION", "goal_kind": gk},
                    )
        elif gk in ("section_area", "construct_section"):
            _, err_pl = _resolve_plane_checked(ops.get("plane"), "plane")
            if err_pl is not None:
                return err_pl
        elif gk == "polygon_area":
            raw_pts = ops.get("points") or ()
            resolved_ids = [state.resolve_alias(str(x)) if isinstance(x, str) else x for x in raw_pts]
            if len(resolved_ids) >= 3 and all(isinstance(x, str) and x in pts for x in resolved_ids):
                with M.using(frame.chart_metric):
                    try:
                        area_val = MS.area_polygon([pts[pid] for pid in resolved_ids])
                    except E.GeometryError:
                        area_val = Fraction(0)
                if not R.is_exact_number(area_val):
                    return (
                        "UNSUPPORTED_CAPABILITY",
                        "EXACT_SIGN_INDETERMINATE",
                        f"Polygon area value of type {type(area_val).__name__} is outside the exact sign domain.",
                        {"classification": "INDETERMINATE_AREA_SIGN", "goal_kind": gk},
                    )
                if R.sign(area_val) <= 0:
                    return (
                        deg_status,
                        "DEGENERATE_COLLINEAR_POINTS",
                        "Polygon vertices are collinear or degenerate (zero area).",
                        {"classification": "DEGENERATE_POLYGON", "goal_kind": gk},
                    )
    return None


class DynamicConstructionPlanner:
    """Bounded dependency-aware best-first construction planner (`dynamic-construction-planner/2`)."""

    def __init__(self, *, mode: str = "v2") -> None:
        self.mode = mode if mode in ("v1", "v2") else "v2"
        self.planner_version = DYNAMIC_PLANNER_V2_VERSION if self.mode == "v2" else DYNAMIC_PLANNER_VERSION

    def plan(
        self,
        *,
        frame: InitialGeometryFrame,
        goal_spec: GoalSpec | None = None,
        goal_specs: tuple[GoalSpec, ...] | None = None,
        budget: SearchBudget | None = None,
        advisor: Any | None = None,
        advisory_context: dict[str, Any] | None = None,
        policy_guide: Any | None = None,
        experience: Any | None = None,
        deadline: float | None = None,
        shared_op_cache: dict[Any, Any] | None = None,
        stop_after_first_plan: bool = False,
        resume_checkpoint: ContinuationCheckpoint | None = None,
        rekey_on_resume: bool = True,
        compute_scalar_answer: bool = True,
    ) -> DynamicPlannerResult:
        """Search and verify one or more construction plans. Takes NO oracle argument.

        `policy_guide` (Model 2, `policy.PolicyGuide`) only offsets child priorities; it cannot add,
        drop or mutate states. `experience` (`policy.ExperienceLog`) records decisions for offline training.
        `deadline` (absolute `time.perf_counter()` seconds) is a request-level clock shared by the caller
        (e.g. guided search + deterministic fallback); the per-search wall clock still applies.
        `shared_op_cache` (only with `reuse_operator_results`): the operator memo of an earlier search on the SAME frame
        (its key is operator + exact inputs + params, the chart metric is the frame's), so a re-run follows exactly its
        own trajectory and only skips recomputing operators already executed.
        """
        cfg = budget or SearchBudget()
        goals: tuple[GoalSpec, ...] = goal_specs if goal_specs is not None else ((goal_spec,) if goal_spec is not None else ())
        t_start = time.perf_counter()
        structural_guard = cfg.resource_guard == "structural"
        if not structural_guard:
            tracemalloc.start()
        guard_stats: dict[str, Any] = {"max_frontier_seen": 0, "max_objects_seen": 0, "max_coordinate_bits_seen": 0, "violation": None}
        op_cache: dict[Any, Any] | None = None
        if cfg.reuse_operator_results:
            op_cache = shared_op_cache if shared_op_cache is not None else {}
        ver_cache: VerificationReplayCache | None = VerificationReplayCache() if cfg.reuse_verified_proof_fragments else None
        dup_verify_skipped = 0
        action_equiv_pruned_count = 0
        partial_order_pruned_count = 0
        guidance_rekeyed = False
        active_guide = policy_guide
        stage_switched_to_b = False
        captured_ckpt: ContinuationCheckpoint | None = None
        expanded_states = 0
        generated_states = 0
        pruned_states = 0
        duplicate_states_pruned = 0
        candidate_ops_evaluated = 0
        branching_sum = 0
        max_queue_size = 1
        max_depth_reached = 0
        first_plan_expanded_states: int | None = None
        first_plan_candidate_operators_evaluated: int | None = None
        first_plan_elapsed_ms: float | None = None
        first_plan_discovered_ms: float | None = None
        first_plan_policy_calls: int | None = None
        first_plan_policy_skipped_calls: int | None = None
        first_plan_verification_ms: float | None = None
        plan_milestones: list[dict[str, Any]] = []
        phase_timings_ms: dict[str, float] = {
            "goal_match_ms": 0.0,
            "graph_compile_ms": 0.0,
            "exact_verify_ms": 0.0,
            "candidate_gen_ms": 0.0,
            "policy_gate_ms": 0.0,
            "policy_feature_ms": 0.0,
            "policy_score_ms": 0.0,
            "operator_exec_ms": 0.0,
            "canonical_sig_ms": 0.0,
            "duplicate_detect_ms": 0.0,
        }
        rejection_reasons: list[str] = []
        goal_domain_exceeded_detail: str | None = None
        step_domain_exceeded_detail: str | None = None
        certified_early_rejection = False
        visited_sigs: dict[str, int] = {}
        advisory_telemetry: dict[str, Any] = {"advisor_used": False, "fallback_used": False}
        # Stage-A/Stage-B observability (telemetry only; never alters search order or admissibility).
        stop_reason: str | None = None
        p1_snap: dict[str, Any] | None = None
        max_frontier_b = 0
        goal_reached_n = 0
        goal_dupfoot_n = 0
        goal_verify_fail_n = 0
        stage_b_budget_cap: int | None = None

        def _stage_b_block() -> dict[str, Any] | None:
            if p1_snap is None:
                return None
            last_exp = plan_milestones[-1]["expanded_states"] if plan_milestones else p1_snap["expanded"]
            return {
                "plan1_expanded": p1_snap["expanded"],
                "expanded": expanded_states - p1_snap["expanded"],
                "candidate_ops": candidate_ops_evaluated - p1_snap["cand_ops"],
                "generated": generated_states - p1_snap["generated"],
                "duplicate_states_pruned": duplicate_states_pruned - p1_snap["dups"],
                "pruned_states": pruned_states - p1_snap["pruned"],
                "goal_states_reached": goal_reached_n - p1_snap["goal_reached"],
                "goal_states_duplicate_footprint": goal_dupfoot_n - p1_snap["goal_dupfoot"],
                "goal_states_verification_failed": goal_verify_fail_n - p1_snap["goal_vfail"],
                "duplicate_plan_verifications_skipped": dup_verify_skipped - p1_snap["dupv"],
                "action_equivalence_pruned": action_equiv_pruned_count - p1_snap["aeq"],
                "frontier_at_plan1": p1_snap["frontier"],
                "max_frontier": max_frontier_b,
                "plans_found": max(0, len(plan_milestones) - 1),
                "expanded_since_last_plan": expanded_states - last_exp,
                "continuation_budget_cap": stage_b_budget_cap,
                "elapsed_ms": round((time.perf_counter() - p1_snap["t"]) * 1000.0, 3),
                "phase_ms": (
                    {k: round(phase_timings_ms[k] - p1_snap["phase"][k], 3) for k in phase_timings_ms}
                    if cfg.enable_phase_profiling
                    else None
                ),
            }

        def _stop_mem() -> float | None:
            if structural_guard:
                return None
            try:
                _, peak = tracemalloc.get_traced_memory()
                tracemalloc.stop()
                return round(peak / 1024.0, 2)
            except Exception:
                return 0.0

        def _base_telemetry(timeout_hit: bool = False) -> dict[str, Any]:
            elapsed_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
            peak_kib = _stop_mem()
            total_pol_calls = policy_guide.calls if policy_guide is not None else 0
            total_pol_skips = policy_guide.skipped_calls if policy_guide is not None else 0
            fp_pol_calls = first_plan_policy_calls if first_plan_policy_calls is not None else total_pol_calls
            fp_pol_skips = first_plan_policy_skipped_calls if first_plan_policy_skipped_calls is not None else total_pol_skips
            fp_cand_ops = (
                first_plan_candidate_operators_evaluated
                if first_plan_candidate_operators_evaluated is not None
                else candidate_ops_evaluated
            )
            return {
                "algorithm": "bounded_best_first_dependency_aware_search",
                "mode": self.mode,
                "goal_count": len(goals),
                "budget": cfg.to_dict(),
                "search_ms": elapsed_ms,
                "expanded_states": expanded_states,
                "generated_candidates": generated_states,
                "pruned_states": pruned_states,
                "candidate_operators_evaluated": candidate_ops_evaluated,
                "peak_memory_kib": peak_kib,
                "timeout_hit": timeout_hit,
                "rejection_reasons": rejection_reasons[:20],
                "advisory_telemetry": dict(advisory_telemetry),
                "first_plan_expanded_states": first_plan_expanded_states,
                "first_plan_candidate_operators_evaluated": first_plan_candidate_operators_evaluated,
                "first_plan_elapsed_ms": first_plan_elapsed_ms,
                "first_plan_discovered_ms": first_plan_discovered_ms,
                "first_plan_verification_ms": first_plan_verification_ms,
                "policy_calls_before_first_plan": fp_pol_calls,
                "policy_calls_after_first_plan": (max(0, total_pol_calls - first_plan_policy_calls) if first_plan_policy_calls is not None else 0),
                "policy_skipped_calls_before_first_plan": fp_pol_skips,
                "policy_skipped_calls_after_first_plan": (max(0, total_pol_skips - first_plan_policy_skipped_calls) if first_plan_policy_skipped_calls is not None else 0),
                "candidate_operators_evaluated_before_first_plan": fp_cand_ops,
                "candidate_operators_evaluated_after_first_plan": (max(0, candidate_ops_evaluated - first_plan_candidate_operators_evaluated) if first_plan_candidate_operators_evaluated is not None else 0),
                "post_first_plan_search_ms": (round(max(0.0, elapsed_ms - first_plan_elapsed_ms), 3) if first_plan_elapsed_ms is not None else 0.0),
                "plan_milestones": list(plan_milestones),
                "stop_reason": stop_reason,
                "stage_b": _stage_b_block(),
                **({"policy_guidance": policy_guide.telemetry()} if policy_guide is not None else {}),
                **({"resource_guard": "structural", "structural_counters": dict(guard_stats)} if structural_guard else {}),
                **({"operator_cache": {"hits": op_cache.get("__hits__", 0), "misses": op_cache.get("__misses__", 0)}} if op_cache is not None else {}),
                **({"verification_cache": {"hits": ver_cache.hits, "misses": ver_cache.misses, "evictions": ver_cache.evictions, "entries": len(ver_cache.entries), "max_entries": ver_cache.max_entries}} if ver_cache is not None else {}),
                **({"duplicate_plan_verifications_skipped": dup_verify_skipped} if cfg.skip_duplicate_plan_verification else {}),
                **({"action_equivalence_pruned": action_equiv_pruned_count} if cfg.enable_action_equivalence_pruning else {}),
                **({"partial_order_pruned": partial_order_pruned_count} if cfg.enable_partial_order_reduction else {}),
                **({"certified_early_rejection": True} if certified_early_rejection else {}),
                **(
                    {
                        "phase_profile": {
                            **{k: round(v, 3) for k, v in phase_timings_ms.items()},
                            "max_queue_size": max_queue_size,
                            "max_depth_reached": max_depth_reached,
                            "mean_branching_factor": round(branching_sum / expanded_states, 3) if expanded_states else 0.0,
                            "duplicate_states_pruned": duplicate_states_pruned,
                        }
                    }
                    if cfg.enable_phase_profiling
                    else {}
                ),
            }

        if frame.error_code is not None:
            status = (
                "CONTRADICTORY_CONSTRAINTS"
                if frame.error_code in ("CONTRADICTORY_CONSTRAINTS", "NON_POSITIVE_DIMENSION", "DEGENERATE_COINCIDENT_POINTS", "DEGENERATE_COLLINEAR_POINTS")
                else "UNSUPPORTED_OPERATOR"
                if "UNSUPPORTED" in frame.error_code
                else "MISSING_PRECONDITION"
            )
            return DynamicPlannerResult(
                planner_version=self.planner_version,
                status=status,
                case_id=frame.case_id,
                plans=(),
                failure_code=frame.error_code,
                failure_detail=frame.error_detail,
                telemetry=_base_telemetry(),
            )

        if not goals:
            return DynamicPlannerResult(
                planner_version=self.planner_version,
                status="MISSING_PRECONDITION",
                case_id=frame.case_id,
                plans=(),
                failure_code="MISSING_PRECONDITION",
                failure_detail="No GoalSpec supplied to planner.",
                telemetry=_base_telemetry(),
            )

        # Pre-BFS validation for unsupported goal kinds
        for gs in goals:
            if gs.goal_kind == "unsupported_goal" or gs.goal_kind not in ALL_GOAL_KINDS:
                reason = gs.operands.get("reason") or f"Goal kind {gs.goal_kind!r} requires primitive outside operator inventory."
                return DynamicPlannerResult(
                    planner_version=self.planner_version,
                    status="UNSUPPORTED_OPERATOR",
                    case_id=frame.case_id,
                    plans=(),
                    failure_code="UNSUPPORTED_OPERATOR",
                    failure_detail=str(reason),
                    telemetry=_base_telemetry(),
                )

        missing_pre = _goal_missing_operand_reason(frame, goals)
        if missing_pre is not None:
            return DynamicPlannerResult(
                planner_version=self.planner_version,
                status="MISSING_PRECONDITION",
                case_id=frame.case_id,
                plans=(),
                failure_code="MISSING_PRECONDITION",
                failure_detail=missing_pre,
                telemetry=_base_telemetry(),
            )

        target_key_cache: ExactTargetKeyCache | None = (
            ExactTargetKeyCache() if (cfg.enable_fast_target_resolution or cfg.enable_fast_strategy_heuristic) else None
        )
        res_key_cache: ExactTargetKeyCache | None = target_key_cache if cfg.enable_fast_target_resolution else None
        strategy_ctx: CompiledStrategyGoalContext | None = (
            compile_strategy_goal_context(goals, key_cache=target_key_cache)
            if (cfg.enable_strategy_aware_prereq_heuristic and cfg.enable_fast_strategy_heuristic)
            else None
        )
        if cfg.disable_heuristic:
            _state_h = lambda _st, _gs: 0.0  # noqa: E731
        elif cfg.enable_strategy_aware_prereq_heuristic:
            if strategy_ctx is not None:
                _state_h = lambda _st, _gs: compute_strategy_aware_heuristic_fast(_st, _gs, strategy_ctx)  # noqa: E731
            elif res_key_cache is not None:
                _state_h = lambda _st, _gs: compute_strategy_aware_heuristic(_st, _gs, key_cache=res_key_cache)  # noqa: E731
            else:
                _state_h = compute_strategy_aware_heuristic
        elif cfg.enable_dependency_aware_heuristic:
            _state_h = compute_dependency_aware_heuristic
        else:
            _state_h = _compute_heuristic
        if resume_checkpoint is not None:
            init_state = resume_checkpoint.init_state
            deferred_pending = resume_checkpoint.deferred_pending
            visited_sigs.update(resume_checkpoint.visited_sigs)
            seq_counter = itertools.count(resume_checkpoint.next_seq)
            seen_solution_sigs = set(resume_checkpoint.seen_solution_sigs)
            root_projection_keys = set(resume_checkpoint.root_projection_keys)
            goal_op_cache = dict(resume_checkpoint.goal_op_cache)
            collected_solutions = list(resume_checkpoint.collected_solutions)
            if op_cache is not None and resume_checkpoint.op_cache:
                op_cache.update(resume_checkpoint.op_cache)
            first_plan_expanded_states = resume_checkpoint.base_expanded_states
            first_plan_candidate_operators_evaluated = resume_checkpoint.base_candidate_operators_evaluated
            first_plan_elapsed_ms = 0.0
            first_plan_policy_calls = 0
            first_plan_policy_skipped_calls = 0
            if rekey_on_resume:
                frontier = [
                    (st.cost + _state_h(st, goals), d, s, sg, st)
                    for _, d, s, sg, st in resume_checkpoint.frontier
                ]
                heapq.heapify(frontier)
                path_nll = {}
            else:
                frontier = list(resume_checkpoint.frontier)
                heapq.heapify(frontier)
                path_nll = dict(resume_checkpoint.path_nll)
            p1_snap = {
                "expanded": 0, "cand_ops": 0, "generated": 0, "dups": 0, "pruned": 0, "goal_reached": 0,
                "goal_dupfoot": 0, "goal_vfail": 0, "dupv": 0, "aeq": 0, "frontier": len(frontier),
                "phase": dict(phase_timings_ms), "t": time.perf_counter(),
            }
        else:
            init_state = make_initial_search_state(frame)
            pre_err = _goal_invalid_precondition(init_state, frame, goals, mode=self.mode)
            if pre_err is not None:
                pre_status, pre_code, pre_detail, pre_meta = pre_err
                tele = _base_telemetry()
                tele["precondition_check"] = pre_meta
                return DynamicPlannerResult(
                    planner_version=self.planner_version,
                    status=pre_status,
                    case_id=frame.case_id,
                    plans=(),
                    failure_code=pre_code,
                    failure_detail=pre_detail,
                    telemetry=tele,
                )

            if structural_guard:  # client facts build the initial state AND the Gram metric: bound both before any operator runs
                bits0 = max([_max_fraction_bits(frame.chart_metric), *(_max_fraction_bits(o.exact_value) for o in init_state.objects.values())])
                guard_stats["max_objects_seen"], guard_stats["max_coordinate_bits_seen"] = len(init_state.objects), bits0
                if len(init_state.objects) > cfg.max_state_objects:
                    guard_stats["violation"] = f"initial state objects {len(init_state.objects)} > {cfg.max_state_objects}"
                elif bits0 > cfg.max_coordinate_bits:
                    guard_stats["violation"] = f"initial exact input {bits0} bits > {cfg.max_coordinate_bits}"
            deferred_pending = ()
            if cfg.enable_lazy_pending_closure and init_state.pending:
                rel_pend_ids, _ = compute_goal_relevant_pending_ids(init_state, goals)
                if rel_pend_ids and len(rel_pend_ids) < len(init_state.pending):
                    deferred_pending = tuple(p for p in init_state.pending if p.req_id not in rel_pend_ids)
                    init_state = replace(
                        init_state,
                        pending=tuple(p for p in init_state.pending if p.req_id in rel_pend_ids),
                    )
            visited_sigs[init_state.canonical_state_signature()] = 0
            seq_counter = itertools.count(1)
            frontier = []
            heapq.heappush(frontier, (_state_h(init_state, goals), 0, next(seq_counter), init_state.canonical_state_signature(), init_state))

            collected_solutions = []
            seen_solution_sigs = set()
            root_projection_keys = set()
            path_nll = {init_state.canonical_state_signature(): 0.0}
            goal_op_cache = {}
        last_reject_code: str | None = None
        last_reject_detail: str | None = None

        if cfg.enable_certified_early_rejection and resume_checkpoint is None:
            cert_ok, cert_code, cert_detail = _certify_depth0_algebraic_impossibility(
                init_state,
                frame,
                goals,
                deferred_pending,
                op_cache=op_cache,
            )
            if not cert_ok and cert_code is not None:
                certified_early_rejection = True
                last_reject_code = cert_code
                last_reject_detail = cert_detail
                frontier.clear()

        while frontier:
            now = time.perf_counter()
            elapsed_ms = (now - t_start) * 1000.0
            if elapsed_ms >= cfg.max_wall_clock_ms or (deadline is not None and now >= deadline):
                stop_reason = "REQUEST_TIMEOUT"
                if collected_solutions:
                    break
                return DynamicPlannerResult(
                    planner_version=self.planner_version,
                    status="SEARCH_TIMEOUT",
                    case_id=frame.case_id,
                    plans=(),
                    failure_code="SEARCH_TIMEOUT",
                    failure_detail=f"Exceeded wall-clock limit {cfg.max_wall_clock_ms} ms after {expanded_states} expanded states.",
                    telemetry=_base_telemetry(timeout_hit=True),
                )
            if structural_guard:
                guard_stats["max_frontier_seen"] = max(guard_stats["max_frontier_seen"], len(frontier))
                if guard_stats["violation"] is None and len(frontier) > cfg.max_frontier_states:
                    guard_stats["violation"] = f"frontier {len(frontier)} > {cfg.max_frontier_states}"
                over = guard_stats["violation"] is not None
            else:
                _, cur_peak = tracemalloc.get_traced_memory()
                over = cur_peak / (1024.0 * 1024.0) > cfg.max_memory_mb
            if over:
                stop_reason = "RESOURCE_GUARD"
                if collected_solutions:
                    break
                return DynamicPlannerResult(
                    planner_version=self.planner_version,
                    status="SEARCH_RESOURCE_LIMIT",
                    case_id=frame.case_id,
                    plans=(),
                    failure_code="SEARCH_RESOURCE_LIMIT",
                    failure_detail=(f"Exceeded structural resource bound: {guard_stats['violation']}." if structural_guard else f"Exceeded memory limit {cfg.max_memory_mb} MiB."),
                    telemetry=_base_telemetry(),
                )
            if expanded_states >= cfg.max_expanded_states or candidate_ops_evaluated >= cfg.max_candidate_operators:
                stop_reason = (
                    "GLOBAL_EXPANSION_BUDGET_EXHAUSTED"
                    if expanded_states >= cfg.max_expanded_states
                    else "GLOBAL_OPERATOR_BUDGET_EXHAUSTED"
                )
                if collected_solutions:
                    break
                return DynamicPlannerResult(
                    planner_version=self.planner_version,
                    status="SEARCH_RESOURCE_LIMIT",
                    case_id=frame.case_id,
                    plans=(),
                    failure_code="SEARCH_RESOURCE_LIMIT",
                    failure_detail=f"Exceeded expansion/operator budget (expanded={expanded_states}, ops={candidate_ops_evaluated}).",
                    telemetry=_base_telemetry(),
                )

            if policy_guide is not None and len(collected_solutions) >= 1 and not stage_switched_to_b and getattr(policy_guide, "stage_b_mode", None) == "switch_policy":
                stage_switched_to_b = True
                sb = getattr(policy_guide, "stage_b_guide", None)
                if bool(getattr(policy_guide, "stage_b_rekey_frontier", True)):
                    t_rk = time.perf_counter()
                    frontier = [(st.cost + _state_h(st, goals), d, s, sg, st) for _, d, s, sg, st in frontier]
                    heapq.heapify(frontier)
                    path_nll.clear()
                    if hasattr(policy_guide, "stage_switch_rekey_ms"):
                        policy_guide.stage_switch_rekey_ms += (time.perf_counter() - t_rk) * 1000.0
                if sb is not None:
                    active_guide = sb
                    guidance_rekeyed = False
                    if hasattr(policy_guide, "stage_switch_event"):
                        policy_guide.stage_switch_event = "SWITCH_STAGE_A_TO_STAGE_B_POLICY"
                    if hasattr(policy_guide, "stage_b_policy_id"):
                        policy_guide.stage_b_policy_id = getattr(getattr(sb, "policy", None), "model_id", None)
                else:
                    if policy_guide.disabled_reason is None:
                        policy_guide.disabled_reason = "SWITCH_TO_M0_AFTER_FIRST_PLAN"
                    guidance_rekeyed = True
                    if hasattr(policy_guide, "stage_switch_event"):
                        policy_guide.stage_switch_event = "SWITCH_STAGE_A_TO_M0_NO_STAGE_B_GUIDE"

            if active_guide is not None and not guidance_rekeyed:
                switch = getattr(active_guide, "switch_reason", None)
                post_p1_calls = (
                    max(0, policy_guide.stage_b_calls)
                    if (policy_guide is not None and len(collected_solutions) >= 1)
                    else (
                        max(0, active_guide.calls - first_plan_policy_calls)
                        if first_plan_policy_calls is not None
                        else 0
                    )
                )
                if switch is not None:
                    try:
                        why = switch(
                            expanded_states,
                            len(collected_solutions),
                            goal_count=len(goals),
                            post_first_plan_calls=post_p1_calls,
                        )
                    except TypeError:
                        why = switch(expanded_states, len(collected_solutions))
                else:
                    why = None
                if why is not None and active_guide.disabled_reason is None:
                    active_guide.disabled_reason = why
                if active_guide.disabled_reason is not None:
                    if bool(getattr(active_guide, "rekey_frontier_on_stop", True)):
                        # Guidance is off from here on: re-key the frontier to plain M0 priorities (`_state_h`).
                        frontier = [(st.cost + _state_h(st, goals), d, s, sg, st) for _, d, s, sg, st in frontier]
                        heapq.heapify(frontier)
                        path_nll.clear()
                    if policy_guide is not None and len(collected_solutions) >= 1 and getattr(policy_guide, "stage_switch_event", None) is None:
                        policy_guide.stage_switch_event = str(active_guide.disabled_reason)
                    guidance_rekeyed = True

            if collected_solutions and p1_snap is not None:
                if cfg.stage_b_max_expansions is not None:
                    stage_b_budget_cap = int(cfg.stage_b_max_expansions)
                    if expanded_states - p1_snap["expanded"] >= cfg.stage_b_max_expansions:
                        stop_reason = "CONTINUATION_BUDGET_EXHAUSTED"
                        break
                if cfg.stage_b_progress_window is not None:
                    last_plan_exp = plan_milestones[-1]["expanded_states"] if plan_milestones else p1_snap["expanded"]
                    if expanded_states - last_plan_exp >= cfg.stage_b_progress_window:
                        stop_reason = "CONTINUATION_PROGRESS_LIMIT"
                        break
            if collected_solutions and len(frontier) > max_frontier_b:
                max_frontier_b = len(frontier)
            if cfg.enable_phase_profiling:
                max_queue_size = max(max_queue_size, len(frontier))
            _, _, _, sig, cur = heapq.heappop(frontier)
            expanded_states += 1
            if cfg.enable_phase_profiling:
                max_depth_reached = max(max_depth_reached, cur.depth)

            if not cur.pending and cur.depth > 0 and init_state.pending:
                post_pre_err = _goal_invalid_precondition(cur, frame, goals, mode=self.mode)
                if post_pre_err is not None:
                    pre_status, pre_code, pre_detail, pre_meta = post_pre_err
                    tele = _base_telemetry()
                    tele["precondition_check"] = pre_meta
                    return DynamicPlannerResult(
                        planner_version=self.planner_version,
                        status=pre_status,
                        case_id=frame.case_id,
                        plans=(),
                        failure_code=pre_code,
                        failure_detail=pre_detail,
                        telemetry=tele,
                    )

            t_gm = time.perf_counter() if cfg.enable_phase_profiling else 0.0
            typed_views = _collect_typed_views(cur)
            pts, lns, pls, segs, secs, sols = typed_views
            goal_evals: list[dict[str, Any] | None] = []
            unmet_goals: list[GoalSpec] = []
            spheres_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "sphere3"}
            circles_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "circle3"}
            curved_solids_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_solid3"}
            curved_secs_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_section3"}
            for gs in goals:
                try:
                    ev = evaluate_goal_if_witnessed(
                        gs,
                        points_by_id=pts,
                        lines_by_id=lns,
                        planes_by_id=pls,
                        segments_by_id=segs,
                        sections_by_id=secs,
                        solids_by_id=sols,
                        spheres_by_id=spheres_,
                        circles_by_id=circles_,
                        curved_solids_by_id=curved_solids_,
                        curved_sections_by_id=curved_secs_,
                        relations=cur.relations,
                        key_to_ids=cur.key_to_ids,
                        chart_metric=frame.chart_metric,
                        label_aliases=cur.label_aliases,
                        compute_scalar_answer=compute_scalar_answer,
                    )
                except R.RadicalDomainError as exc:
                    ev = None
                    err_msg = str(exc)
                    last_reject_code = "EXACT_DOMAIN_EXCEEDED"
                    last_reject_detail = err_msg
                    if goal_domain_exceeded_detail is None:
                        goal_domain_exceeded_detail = err_msg
                    if not any(r.startswith("EXACT_DOMAIN_EXCEEDED:") for r in rejection_reasons):
                        rejection_reasons.append(f"EXACT_DOMAIN_EXCEEDED: {err_msg[:120]}")
                goal_evals.append(ev)
                if ev is None:
                    unmet_goals.append(gs)
            if cfg.enable_phase_profiling:
                phase_timings_ms["goal_match_ms"] += (time.perf_counter() - t_gm) * 1000.0

            if not cur.pending and all(ev is not None for ev in goal_evals):
                if deferred_pending:
                    def_ok, def_code, def_detail = _verify_deferred_pending_consistency(
                        cur, frame, deferred_pending, op_cache=op_cache
                    )
                    if not def_ok:
                        last_reject_code = def_code or "DEGENERATE_CONSTRUCTION"
                        last_reject_detail = def_detail or "Deferred pending construction failed consistency check."
                        continue
                goal_reached_n += 1
                discovered_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
                eval_tuple = tuple(ev for ev in goal_evals if ev is not None)
                p_idx = len(collected_solutions) + 1
                t_gc = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                pg = materialize_proof_graph_from_state(
                    frame,
                    cur,
                    goal_specs=goals,
                    goal_evals=eval_tuple,
                    plan_index=p_idx,
                )
                if cfg.enable_phase_profiling:
                    phase_timings_ms["graph_compile_ms"] += (time.perf_counter() - t_gc) * 1000.0
                if cfg.skip_duplicate_plan_verification and experience is None and _plan_footprint(pg) in seen_solution_sigs:
                    dup_verify_skipped += 1  # same footprint as a verified, collected plan: never served, never re-verified
                    continue
                t_ver = time.perf_counter()
                report = verify_full_proof_and_scene(
                    pg,
                    frame.chart_metric,
                    strict_node_replay=(self.mode == "v2"),
                    replay_cache=ver_cache,
                )
                ver_ms_raw = (time.perf_counter() - t_ver) * 1000.0
                if cfg.enable_phase_profiling:
                    phase_timings_ms["exact_verify_ms"] += ver_ms_raw
                verify_ms_round = round(ver_ms_raw, 3)
                if experience is not None:
                    from .graph import graph_sha256

                    experience.record_solution(
                        sig,
                        verified=report.passed,
                        failure_code=report.failure_code,
                        graph_sha256=graph_sha256(pg) if report.passed else None,
                        answers={f"q{gi + 1}": str(ge["answer"]) for gi, ge in enumerate(eval_tuple)} if report.passed else None,
                        depth=cur.depth,
                        aux=cur.aux_count,
                    )
                if report.passed:
                    pres = project_to_presentation_graph(
                        pg,
                        reserved_points=tuple(frame.points),
                        problem_text=str(getattr(frame, "problem_text", "") or ""),
                    )
                    substantive_sig = _plan_footprint(pg)
                    if substantive_sig not in seen_solution_sigs:
                        seen_solution_sigs.add(substantive_sig)
                        verified_ms = round((time.perf_counter() - t_start) * 1000.0, 3)
                        aux_count = len([o for o in pg.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"])
                        plan_num = len(collected_solutions) + 1
                        pol_calls_now = policy_guide.calls if policy_guide is not None else 0
                        pol_skips_now = policy_guide.skipped_calls if policy_guide is not None else 0
                        if plan_num == 1:
                            p1_snap = {
                                "expanded": expanded_states,
                                "cand_ops": candidate_ops_evaluated,
                                "generated": generated_states,
                                "dups": duplicate_states_pruned,
                                "pruned": pruned_states,
                                "goal_reached": goal_reached_n,
                                "goal_dupfoot": goal_dupfoot_n,
                                "goal_vfail": goal_verify_fail_n,
                                "dupv": dup_verify_skipped,
                                "aeq": action_equiv_pruned_count,
                                "frontier": len(frontier),
                                "phase": dict(phase_timings_ms),
                                "t": time.perf_counter(),
                            }
                            first_plan_expanded_states = expanded_states
                            first_plan_candidate_operators_evaluated = candidate_ops_evaluated
                            first_plan_elapsed_ms = verified_ms
                            first_plan_discovered_ms = discovered_ms
                            first_plan_policy_calls = pol_calls_now
                            first_plan_policy_skipped_calls = pol_skips_now
                            first_plan_verification_ms = verify_ms_round
                        plan_milestones.append(
                            {
                                "plan_index": plan_num,
                                "expanded_states": expanded_states,
                                "candidate_operators_evaluated": candidate_ops_evaluated,
                                "generated_candidates": generated_states,
                                "discovered_ms": discovered_ms,
                                "verified_ms": verified_ms,
                                "verification_ms": verify_ms_round,
                                "cost": round(cur.cost, 4),
                                "depth": cur.depth,
                                "aux_count": aux_count,
                                "policy_calls": pol_calls_now,
                                "policy_skipped_calls": pol_skips_now,
                            }
                        )
                        score_tuple = (
                            round(cur.cost, 4),
                            aux_count,
                            cur.depth,
                            len(pres.steps),
                            substantive_sig,
                        )
                        collected_solutions.append((score_tuple, pg, pres, report, eval_tuple, cur.lineage))
                        if stop_after_first_plan and len(collected_solutions) == 1:
                            captured_ckpt = ContinuationCheckpoint(
                                frame=frame,
                                goals=goals,
                                init_state=init_state,
                                deferred_pending=deferred_pending,
                                frontier=tuple(frontier),
                                visited_sigs=dict(visited_sigs),
                                seen_solution_sigs=frozenset(seen_solution_sigs),
                                root_projection_keys=frozenset(root_projection_keys),
                                path_nll=dict(path_nll),
                                goal_op_cache=dict(goal_op_cache),
                                op_cache=(dict(op_cache) if op_cache is not None else None),
                                collected_solutions=tuple(collected_solutions),
                                next_seq=next(seq_counter),
                                base_expanded_states=expanded_states,
                                base_candidate_operators_evaluated=candidate_ops_evaluated,
                                base_wall_ms=verified_ms,
                            )
                            stop_reason = "STOP_AFTER_FIRST_PLAN"
                            break
                        if len(collected_solutions) >= cfg.max_plans:
                            stop_reason = "MAX_PLANS_REACHED"
                            break
                        if (
                            cfg.enable_direct_witness_stage_b_cut
                            and len(collected_solutions) == 1
                            and aux_count == 0
                            and not init_state.pending
                            and not cur.pending
                            and all(g.goal_kind in _DIRECT_WITNESS_STAGE_B_CUT_GOALS for g in goals)
                            and (
                                all(g.goal_kind != "solid_volume" for g in goals)
                                or any(rk in ("perp_point_plane_witness", "perp_line_plane") for rk, _ in init_state.relations)
                            )
                        ):
                            stop_reason = "DIRECT_WITNESS_SUFFICIENT"
                            break
                    else:
                        goal_dupfoot_n += 1
                    continue
                goal_verify_fail_n += 1
                last_reject_code = report.failure_code
                last_reject_detail = report.failure_detail

            effective_max_depth = cfg.max_depth + len(frame.pending_constructions)
            if cur.depth >= effective_max_depth or len(cur.nodes) >= cfg.max_graph_nodes:
                pruned_states += 1
                continue

            # Expand pending constructions first, or candidates across unmet goals
            active_goals = unmet_goals if unmet_goals else list(goals[:1])
            cands: list[dict[str, Any]] = []
            seen_cand_keys: set[str] = set()
            reject_notes: list[tuple[str, str]] = []
            t_cg = time.perf_counter() if cfg.enable_phase_profiling else 0.0
            prune_root_after_aux = (
                cfg.prune_redundant_root_actions
                and len(goals) == 1
                and cur.depth >= 1
                and not cur.pending
                and not init_state.pending
                and bool(cur.nodes)
                and cur.nodes[-1].node_type == "CONSTRUCTION"
                and bool(cur.nodes[-1].output_objects)
                and all(
                    oid in cur.objects and cur.objects[oid].origin == "AUXILIARY_CONSTRUCTION"
                    for oid in cur.nodes[-1].output_objects
                )
            )
            per_goal_cands: list[tuple[GoalSpec, list[dict[str, Any]]]] = []
            cand_goal_hits: dict[str, int] = {}
            operand_freq: dict[str, int] = {}
            if len(active_goals) >= 2 and not cur.pending:
                for ug in active_goals:
                    ug_toks: set[str] = set()
                    for val in ug.operands.values():
                        if isinstance(val, str):
                            ug_toks.add(cur.resolve_alias(val))
                        elif isinstance(val, (list, tuple)):
                            for item in val:
                                if isinstance(item, str):
                                    ug_toks.add(cur.resolve_alias(item))
                    for tok in ug_toks:
                        operand_freq[tok] = operand_freq.get(tok, 0) + 1

            for ag in active_goals:
                ag_list: list[dict[str, Any]] = []
                for cand in _generate_candidates(
                    cur,
                    frame,
                    ag,
                    mode=self.mode,
                    typed_views=typed_views,
                    reject_notes=reject_notes,
                    enable_advanced_compositions=cfg.enable_advanced_compositions,
                    key_cache=res_key_cache,
                ):
                    if cand.get("pending_id") is None and cand["operator_id"] in ("op.project_point_to_plane", "op.project_point_to_line"):
                        proj_key = (
                            ag.goal_kind,
                            cand["operator_id"],
                            tuple(sorted((str(k), str(v)) for k, v in cand["inputs"].items())),
                        )
                        if cur.depth == 0:
                            root_projection_keys.add(proj_key)
                        elif prune_root_after_aux and proj_key in root_projection_keys:
                            continue
                    ck = f"{cand['operator_id']}:{sorted(cand['inputs'].items())}:{cand.get('pending_id')}"
                    cand["_ck"] = ck
                    cand_goal_hits[ck] = cand_goal_hits.get(ck, 0) + 1
                    ag_list.append(cand)
                per_goal_cands.append((ag, ag_list))
                if cur.pending and ag_list:
                    break

            focus_single_unmet = (
                len(active_goals) >= 2
                and not cur.pending
                and (cfg.preserve_multigoal_focus_across_plans or not collected_solutions)
            )
            primary_goal_idx: int | None = None
            if focus_single_unmet:
                use_prereq_h = cfg.enable_strategy_aware_prereq_heuristic or cfg.enable_dependency_aware_heuristic
                non_empty = [
                    (idx, _state_h(cur, (ag,)) if use_prereq_h else _compute_goal_heuristic(cur, ag))
                    for idx, (ag, ag_list) in enumerate(per_goal_cands)
                    if ag_list
                ]
                if non_empty:
                    non_empty.sort(key=lambda item: (item[1], item[0]))
                    primary_goal_idx = non_empty[0][0]

            _mg_reusable_ops = frozenset({
                "op.project_point_to_plane",
                "op.intersect_planes",
                "op.triangle_circumcenter",
                "op.line_perp_plane_through_point",
                "op.midpoint_segment",
            })
            mg_extra_kept = 0
            other_unmet_tokens_by_idx: dict[int, set[str]] = {}
            if cfg.enable_multigoal_prereq_sharing and focus_single_unmet:
                for u_idx, ug in enumerate(active_goals):
                    toks_u: set[str] = set()
                    for val in ug.operands.values():
                        if isinstance(val, str):
                            toks_u.add(cur.resolve_alias(val))
                        elif isinstance(val, (list, tuple)):
                            for item in val:
                                if isinstance(item, str):
                                    toks_u.add(cur.resolve_alias(item))
                    other_unmet_tokens_by_idx[u_idx] = toks_u

            for g_i, (ag, ag_list) in enumerate(per_goal_cands):
                for cand in ag_list:
                    ck = cand.pop("_ck")
                    in_vals = {cur.resolve_alias(str(v)) for v in cand["inputs"].values()}
                    is_shared = cand_goal_hits.get(ck, 0) >= 2
                    if not is_shared and cfg.enable_multigoal_prereq_sharing and focus_single_unmet and g_i != primary_goal_idx and mg_extra_kept < 3:
                        if cand["operator_id"] in _mg_reusable_ops and any(
                            in_vals & toks_o
                            for o_idx, toks_o in other_unmet_tokens_by_idx.items()
                            if o_idx != g_i
                        ):
                            is_shared = True
                            mg_extra_kept += 1
                    if is_shared:
                        cand["shared_multi_goal"] = True
                    if focus_single_unmet and primary_goal_idx is not None and g_i != primary_goal_idx and not is_shared:
                        continue
                    eff_ck = ck
                    if cfg.enable_action_equivalence_pruning:
                        eff_ck = _action_equivalence_key(cur, cand)
                    if cfg.enable_partial_order_reduction and _should_prune_by_partial_order(cur, cand):
                        partial_order_pruned_count += 1
                        continue
                    if eff_ck not in seen_cand_keys:
                        seen_cand_keys.add(eff_ck)
                        cand["goal_kind"] = ag.goal_kind
                        cands.append(cand)
                    elif cfg.enable_action_equivalence_pruning and eff_ck != ck:
                        action_equiv_pruned_count += 1
            if cfg.enable_prerequisite_intelligence and policy_guide is None and len(cands) > 1:
                pplan = (
                    build_strategy_aware_prerequisite_plan(cur, active_goals, key_cache=target_key_cache)
                    if cfg.enable_strategy_aware_prereq_heuristic
                    else build_prerequisite_plan_for_goals(cur, active_goals)
                )
                if pplan.is_acyclic:
                    active_p_ops = pplan.active_prereq_ops
                    cands.sort(
                        key=lambda cd: (
                            0 if cd.get("pending_id") is not None else 1,
                            0 if cd.get("shared_multi_goal") else 1,
                            0 if cd["operator_id"] in active_p_ops else 1,
                            0 if cd.get("origin") == "DERIVED_OBJECT" else 1,
                        )
                    )
            if cfg.enable_phase_profiling:
                phase_timings_ms["candidate_gen_ms"] += (time.perf_counter() - t_cg) * 1000.0
            if reject_notes and last_reject_code is None:
                last_reject_code, last_reject_detail = reject_notes[0]

            feats: list[list[float]] = []
            offsets: list[float] | None = None
            h_cur: float | None = None
            warmup_k = int(getattr(active_guide, "warmup_m0_expansions", 0) or 0) if active_guide is not None else 0
            parent_nll = path_nll.get(sig, 0.0)
            guiding = (
                active_guide is not None
                and active_guide.disabled_reason is None
                and expanded_states > warmup_k
            )
            ag_calls0 = active_guide.calls if active_guide is not None else 0
            ag_skips0 = active_guide.skipped_calls if active_guide is not None else 0
            ag_ms0 = active_guide.total_ms if active_guide is not None else 0.0
            if guiding and cands and hasattr(active_guide, "check_v1_domain_compatible") and not active_guide.check_v1_domain_compatible(cands, goals):
                guiding = False
                parent_nll = 0.0
                if not guidance_rekeyed:
                    frontier = [(st.cost + _state_h(st, goals), d, s, sg, st) for _, d, s, sg, st in frontier]
                    heapq.heapify(frontier)
                    path_nll.clear()
                    guidance_rekeyed = True
            post_filter_mode = guiding and experience is None and bool(
                getattr(active_guide, "adaptive_post_filter", False)
                or getattr(active_guide, "multistep_adaptive_gate", False)
                or getattr(active_guide, "calibrated_adaptive_gate", False)
            )
            v5_stage_ctx: dict[str, Any] | None = None
            novelty_acc_ops: dict[str, int] = {}
            novelty_acc_aux_cks: frozenset[str] = frozenset()
            novelty_acc_sigs_v2: frozenset[str] = frozenset()
            need_stage_ctx = guiding and cands and (
                getattr(active_guide, "is_v5_schema", lambda: False)()
                or getattr(active_guide, "is_v6_schema", lambda: False)()
                or getattr(active_guide, "confidence_mode", None) is not None
            )
            if (need_stage_ctx or (cfg.enable_method_novelty_continuation and collected_solutions)) and cands:
                acc_ops: dict[str, int] = {}
                acc_fams: frozenset[str] = frozenset()
                acc_aux_cks: frozenset[str] = frozenset()
                acc_sigs_v2: frozenset[str] = frozenset()
                if collected_solutions:
                    from .presentation_adapter import _method_theorem_family, canonical_method_signature_v2

                    for it_sol in collected_solutions:
                        for raw_op in it_sol[5]:
                            op_id_s = str(raw_op).split("(", 1)[0]
                            acc_ops[op_id_s] = acc_ops.get(op_id_s, 0) + 1
                    acc_fams = frozenset(_method_theorem_family(it_sol[1]) for it_sol in collected_solutions)
                    acc_aux_cks = frozenset(
                        o.canonical_geom_key
                        for it_sol in collected_solutions
                        for o in it_sol[1].objects.values()
                        if o.origin == "AUXILIARY_CONSTRUCTION"
                    )
                    if cfg.enable_method_novelty_continuation:
                        acc_sigs_v2 = frozenset(canonical_method_signature_v2(it_sol[1], goals) for it_sol in collected_solutions)
                novelty_acc_ops = acc_ops
                novelty_acc_aux_cks = acc_aux_cks
                novelty_acc_sigs_v2 = acc_sigs_v2
                if need_stage_ctx:
                    v5_stage_ctx = {
                        "solutions_found": len(collected_solutions),
                        "max_plans": int(cfg.max_plans),
                        "expanded_states": expanded_states,
                        "max_expanded_states": int(cfg.max_expanded_states),
                        "accepted_op_counts": acc_ops,
                        "accepted_method_families": acc_fams,
                        "accepted_aux_keys": acc_aux_cks,
                        "accepted_method_signatures_v2": acc_sigs_v2,
                    }
            if (guiding or experience is not None) and cands and not post_filter_mode:  # no feature work once guidance is off
                if experience is not None:
                    from .policy import candidate_features_batch, candidate_features_v2_batch, candidate_features_v3_batch

                    t_pf = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                    h_cur = _compute_heuristic(cur, goals)
                    use_v3_exp = bool(getattr(experience, "use_v3_features", False))
                    use_v2_exp = bool(getattr(experience, "use_v2_features", False))
                    if use_v3_exp:
                        feats = candidate_features_v3_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                        )
                    elif use_v2_exp:
                        feats = candidate_features_v2_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                        )
                    else:
                        feats = candidate_features_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                        )
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["policy_feature_ms"] += (time.perf_counter() - t_pf) * 1000.0
                    if guiding:
                        t_ps = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                        offsets = active_guide.offsets(feats)
                        if cfg.enable_phase_profiling:
                            phase_timings_ms["policy_score_ms"] += (time.perf_counter() - t_ps) * 1000.0
                elif getattr(active_guide, "skip_single_candidate", False) and len(cands) < 2:
                    t_pg = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                    active_guide.record_skip("single_candidate", 0.0)
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["policy_gate_ms"] += (time.perf_counter() - t_pg) * 1000.0
                elif getattr(active_guide, "fast_linear_scoring", False):
                    t_ps = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                    h_cur = _compute_heuristic(cur, goals)
                    try:
                        offsets = active_guide.offsets_for_candidates(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                            state_sig=sig,
                            pts=pts,
                            stage_ctx=v5_stage_ctx,
                        )
                    except TypeError:
                        offsets = active_guide.offsets_for_candidates(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                        )
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["policy_score_ms"] += (time.perf_counter() - t_ps) * 1000.0
                else:
                    from .policy import (
                        candidate_features_batch,
                        candidate_features_v2_batch,
                        candidate_features_v3_batch,
                        candidate_features_v4_batch,
                        candidate_features_v5_batch,
                        candidate_features_v6_batch,
                    )

                    t_pf = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                    h_cur = _compute_heuristic(cur, goals)
                    if getattr(active_guide, "is_v6_schema", lambda: False)():
                        cols = getattr(active_guide.policy, "_v2_cols", None) or None
                        feats = candidate_features_v6_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                            active_cols=cols,
                            stage_ctx=v5_stage_ctx,
                        )
                    elif getattr(active_guide, "is_v5_schema", lambda: False)():
                        cols = getattr(active_guide.policy, "_v2_cols", None) or None
                        feats = candidate_features_v5_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                            active_cols=cols,
                            stage_ctx=v5_stage_ctx,
                        )
                    elif getattr(active_guide, "is_v4_schema", lambda: False)():
                        cols = getattr(active_guide.policy, "_v2_cols", None) or None
                        feats = candidate_features_v4_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                            active_cols=cols,
                        )
                    elif getattr(active_guide, "is_v3_schema", lambda: False)():
                        cols = getattr(active_guide.policy, "_v2_cols", None) or None
                        feats = candidate_features_v3_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                            active_cols=cols,
                        )
                    elif getattr(active_guide, "is_v2_schema", lambda: False)():
                        cols = getattr(active_guide.policy, "_v2_cols", None) or None
                        feats = candidate_features_v2_batch(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            cands,
                            state_heuristic=h_cur,
                            goal_op_cache=goal_op_cache,
                            active_cols=cols,
                        )
                    else:
                        feats = candidate_features_batch(cur, frame.chart_metric, goals, unmet_goals, cands, state_heuristic=h_cur)
                    t_ps = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["policy_feature_ms"] += (t_ps - t_pf) * 1000.0
                    offsets = active_guide.offsets(feats)
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["policy_score_ms"] += (time.perf_counter() - t_ps) * 1000.0
            outcomes: list[dict[str, Any]] = [{"outcome": "NOT_EVALUATED"} for _ in cands]
            post_children: list[tuple[dict[str, Any], PlannerSearchState, str, float]] = []

            for cand_idx, cand in enumerate(cands):
                if candidate_ops_evaluated >= cfg.max_candidate_operators:
                    break
                candidate_ops_evaluated += 1
                t_op = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                try:
                    nxt = _apply_candidate_step(
                        cur,
                        frame,
                        operator_id=cand["operator_id"],
                        input_id_map=cand["inputs"],
                        output_label_overrides=cand.get("overrides"),
                        params=cand.get("params"),
                        pending_resolved_id=cand.get("pending_id"),
                        origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint=cand.get("hint", cand["operator_id"]),
                        step_seq=cand_idx,
                        extra_dep_nids=tuple(cand.get("extra_dep_nids") or ()),
                        op_cache=op_cache,
                    )
                except VerificationError as exc:
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["operator_exec_ms"] += (time.perf_counter() - t_op) * 1000.0
                    pruned_states += 1
                    last_reject_code = exc.code
                    last_reject_detail = exc.detail
                    if exc.code not in rejection_reasons:
                        rejection_reasons.append(f"{exc.code}: {exc.detail[:120]}")
                    outcomes[cand_idx] = {"outcome": "INVALID", "code": exc.code}
                    continue
                except R.RadicalDomainError as exc:
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["operator_exec_ms"] += (time.perf_counter() - t_op) * 1000.0
                    pruned_states += 1
                    err_msg = str(exc)
                    last_reject_code = "EXACT_DOMAIN_EXCEEDED"
                    last_reject_detail = err_msg
                    if step_domain_exceeded_detail is None:
                        step_domain_exceeded_detail = err_msg
                    if not any(r.startswith("EXACT_DOMAIN_EXCEEDED:") for r in rejection_reasons):
                        rejection_reasons.append(f"EXACT_DOMAIN_EXCEEDED: {err_msg[:120]}")
                    outcomes[cand_idx] = {"outcome": "INVALID", "code": "EXACT_DOMAIN_EXCEEDED"}
                    continue
                if cfg.enable_phase_profiling:
                    phase_timings_ms["operator_exec_ms"] += (time.perf_counter() - t_op) * 1000.0
                if nxt is None:
                    pruned_states += 1
                    outcomes[cand_idx] = {"outcome": "DUPLICATE", "code": "NO_NEW_GEOMETRY_OR_RELATION"}
                    continue

                generated_states += 1
                if structural_guard:
                    new_vals = [o.exact_value for oid, o in nxt.objects.items() if oid not in cur.objects]
                    bits = max((_max_fraction_bits(v) for v in new_vals), default=0)
                    guard_stats["max_coordinate_bits_seen"] = max(guard_stats["max_coordinate_bits_seen"], bits)
                    guard_stats["max_objects_seen"] = max(guard_stats["max_objects_seen"], len(nxt.objects))
                    if guard_stats["violation"] is None and bits > cfg.max_coordinate_bits:
                        guard_stats["violation"] = f"exact coordinate {bits} bits > {cfg.max_coordinate_bits}"
                    if guard_stats["violation"] is None and len(nxt.objects) > cfg.max_state_objects:
                        guard_stats["violation"] = f"state objects {len(nxt.objects)} > {cfg.max_state_objects}"
                t_sig = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                nxt_sig = nxt.canonical_state_signature()
                if cfg.enable_phase_profiling:
                    phase_timings_ms["canonical_sig_ms"] += (time.perf_counter() - t_sig) * 1000.0
                t_dup = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                is_dup = nxt_sig in visited_sigs and visited_sigs[nxt_sig] <= nxt.depth
                if cfg.enable_phase_profiling:
                    phase_timings_ms["duplicate_detect_ms"] += (time.perf_counter() - t_dup) * 1000.0
                if is_dup:
                    pruned_states += 1
                    duplicate_states_pruned += 1
                    outcomes[cand_idx] = {"outcome": "DUPLICATE", "child_sig": nxt_sig}
                    continue
                visited_sigs[nxt_sig] = nxt.depth
                branching_sum += 1
                outcomes[cand_idx] = {"outcome": "CHILD", "child_sig": nxt_sig}
                prio = nxt.cost + _state_h(nxt, goals)
                if cfg.enable_method_novelty_continuation and collected_solutions:
                    nov_d = 0.0
                    if str(cand.get("operator_id") or "") not in novelty_acc_ops:
                        nov_d -= 0.45
                    nxt_aux_cks = {
                        o.canonical_geom_key for o in nxt.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"
                    }
                    if nxt_aux_cks - novelty_acc_aux_cks:
                        nov_d -= 0.25
                    prio += max(-0.65, nov_d)
                if post_filter_mode:
                    post_children.append((cand, nxt, nxt_sig, prio))
                else:
                    if offsets is not None:
                        if bool(getattr(active_guide, "local_offset_only", False)):
                            prio += offsets[cand_idx]
                        else:
                            path_nll[nxt_sig] = parent_nll + offsets[cand_idx]
                            prio += path_nll[nxt_sig]
                    elif guiding and parent_nll and not bool(getattr(active_guide, "local_offset_only", False)):
                        path_nll[nxt_sig] = parent_nll
                        prio += parent_nll
                    heapq.heappush(frontier, (prio, nxt.depth, next(seq_counter), nxt_sig, nxt))

            if post_filter_mode and post_children:
                t_gate0 = time.perf_counter()
                min_cands = max(2, int(getattr(active_guide, "min_candidates", 1) or 1))
                prog_min = int(getattr(active_guide, "progress_min_expansions", 0) or 0)
                aux_gate = bool(getattr(active_guide, "aux_only_gate", False))
                ms_gate = bool(getattr(active_guide, "multistep_adaptive_gate", False))
                cal_gate = bool(getattr(active_guide, "calibrated_adaptive_gate", False))
                margin = getattr(active_guide, "m0_ambiguity_margin", None)
                domain_ok = True
                if bool(getattr(active_guide, "enforce_trained_domain_guard", False)):
                    domain_fn = getattr(active_guide, "is_in_trained_domain", None)
                    if domain_fn is not None:
                        domain_ok = bool(domain_fn([item[0] for item in post_children], goals))
                skip_reason: str | None = None
                if not domain_ok:
                    skip_reason = "out_of_trained_domain"
                elif len(post_children) < min_cands:
                    skip_reason = "below_min_valid_children"
                elif cal_gate:
                    # Calibrated adaptive gate: skip 1-step goal completion, else only skip clear large-margin M0 winners
                    if len(active_goals) == 1 and not cur.pending and any((item[3] - item[1].cost) <= 1e-9 for item in post_children):
                        skip_reason = "immediate_1step_goal_solved"
                    elif len(active_goals) < 2:
                        sorted_p = sorted(item[3] for item in post_children)
                        eff_margin = float(margin) if margin is not None else 1.5
                        if (sorted_p[1] - sorted_p[0]) > eff_margin:
                            skip_reason = "m0_clear_winner"
                elif ms_gate:
                    # Multi-step adaptive gate: skip 1-step goal completion, otherwise engage on multi-goal, close ties, or multi-binding ambiguity
                    if len(active_goals) == 1 and not cur.pending and any((item[3] - item[1].cost) <= 1e-9 for item in post_children):
                        skip_reason = "immediate_1step_goal_solved"
                    elif len(active_goals) < 2:
                        sorted_p = sorted(item[3] for item in post_children)
                        has_multi_bind_tie = len({item[0]["operator_id"] for item in post_children}) < len(post_children) and (sorted_p[1] - sorted_p[0]) <= 0.5
                        eff_margin = float(margin) if margin is not None else 0.35
                        if not has_multi_bind_tie and (sorted_p[1] - sorted_p[0]) > eff_margin:
                            skip_reason = "m0_clear_winner"
                elif expanded_states < prog_min:
                    skip_reason = "progress_min_expansions"
                elif aux_gate and not any(item[0].get("origin") == "AUXILIARY_CONSTRUCTION" for item in post_children):
                    skip_reason = "no_aux_candidates"
                elif margin is not None:
                    sorted_p = sorted(item[3] for item in post_children)
                    if (sorted_p[1] - sorted_p[0]) > float(margin):
                        skip_reason = "m0_clear_winner"
                gate_ms = (time.perf_counter() - t_gate0) * 1000.0
                post_offsets: list[float] | None = None
                if cfg.enable_phase_profiling:
                    phase_timings_ms["policy_gate_ms"] += gate_ms
                if skip_reason is not None:
                    active_guide.record_skip(skip_reason, gate_ms)
                else:
                    active_guide.gate_ms_total += gate_ms
                    t_ps2 = time.perf_counter() if cfg.enable_phase_profiling else 0.0
                    eff_h_cur = h_cur if h_cur is not None else _compute_heuristic(cur, goals)
                    try:
                        post_offsets = active_guide.offsets_for_candidates(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            [item[0] for item in post_children],
                            state_heuristic=eff_h_cur,
                            goal_op_cache=goal_op_cache,
                            n_siblings=len(post_children),
                            state_sig=sig,
                            pts=pts,
                            stage_ctx=v5_stage_ctx,
                        )
                    except TypeError:
                        post_offsets = active_guide.offsets_for_candidates(
                            cur,
                            frame.chart_metric,
                            goals,
                            unmet_goals,
                            [item[0] for item in post_children],
                            state_heuristic=eff_h_cur,
                            goal_op_cache=goal_op_cache,
                            n_siblings=len(post_children),
                        )
                    if cfg.enable_phase_profiling:
                        phase_timings_ms["policy_score_ms"] += (time.perf_counter() - t_ps2) * 1000.0
                use_local_only = bool(getattr(active_guide, "local_offset_only", False))
                for p_i, (_, nxt_p, nsig_p, base_p) in enumerate(post_children):
                    prio_p = base_p
                    if post_offsets is not None:
                        if use_local_only:
                            prio_p += post_offsets[p_i]
                        else:
                            path_nll[nsig_p] = parent_nll + post_offsets[p_i]
                            prio_p += path_nll[nsig_p]
                    elif parent_nll and not use_local_only:
                        path_nll[nsig_p] = parent_nll
                        prio_p += parent_nll
                    heapq.heappush(frontier, (prio_p, nxt_p.depth, next(seq_counter), nsig_p, nxt_p))

            if policy_guide is not None and active_guide is not None:
                d_calls = max(0, int(active_guide.calls) - int(ag_calls0))
                d_skips = max(0, int(active_guide.skipped_calls) - int(ag_skips0))
                d_ms = max(0.0, float(active_guide.total_ms) - float(ag_ms0))
                in_b = len(collected_solutions) >= 1
                if in_b:
                    if hasattr(policy_guide, "stage_b_calls"):
                        policy_guide.stage_b_calls += d_calls
                    if hasattr(policy_guide, "stage_b_skipped_calls"):
                        policy_guide.stage_b_skipped_calls += d_skips
                else:
                    if hasattr(policy_guide, "stage_a_calls"):
                        policy_guide.stage_a_calls += d_calls
                    if hasattr(policy_guide, "stage_a_skipped_calls"):
                        policy_guide.stage_a_skipped_calls += d_skips
                if active_guide is not policy_guide:
                    policy_guide.calls += d_calls
                    policy_guide.skipped_calls += d_skips
                    policy_guide.total_ms += d_ms

            if experience is not None and cands:
                experience.record_expansion(sig, cur.depth, cands, feats, outcomes)

        if stop_reason is None:
            stop_reason = "CERTIFIED_EARLY_REJECTION" if certified_early_rejection else "FRONTIER_EXHAUSTED"
        if collected_solutions:
            # Every collected plan already passed L0–L4 (correctness is a filter, not a score). Among them a plan that
            # leaves a spatial foot unlocated ranks after one that locates it; the cost tuple orders the rest.
            unlocated = {id(item[1]): unlocated_spatial_feet(item[1], frame) for item in collected_solutions}
            collected_solutions.sort(
                key=lambda item: (unlocated[id(item[1])], item[0][:-1], _feet_off_the_base(item[1]), item[0][-1])
            )
            ranked_list = [
                RankedPlan(
                    rank=idx + 1,
                    score_tuple=item[0],
                    proof_graph=item[1],
                    presentation_graph=item[2],
                    verification_report=item[3],
                    answer=str(item[4][0]["answer"]),
                    answers={f"q{gi + 1}": str(ge["answer"]) for gi, ge in enumerate(item[4])},
                    answer_exact=dict(item[4][0]["answer_exact"]),
                    answers_exact={f"q{gi + 1}": dict(ge["answer_exact"]) for gi, ge in enumerate(item[4])},
                    operator_lineage=item[5],
                )
                for idx, item in enumerate(collected_solutions)
            ]

            if advisor is not None and len(ranked_list) >= 2:
                try:
                    from .model2_advisor import validate_strategy_proposal

                    proposal = advisor.propose_plan_ranking(
                        plans=tuple(ranked_list),
                        frame=frame,
                        goal_specs=goals,
                        context=advisory_context or {},
                    )
                    decision = validate_strategy_proposal(proposal, valid_plan_ranks={p.rank for p in ranked_list})
                    advisory_telemetry = {
                        "advisor_used": True,
                        "advisor_name": getattr(advisor, "advisor_name", type(advisor).__name__),
                        "accepted": decision["accepted"],
                        "reason_code": decision["reason_code"],
                        "fallback_used": not decision["accepted"],
                        "latency_ms": getattr(proposal, "latency_ms", None),
                    }
                    if decision["accepted"] and decision["ranked_indices"]:
                        by_rank = {p.rank: p for p in ranked_list}
                        reordered = [
                            replace(by_rank[r], rank=new_idx + 1)
                            for new_idx, r in enumerate(decision["ranked_indices"])
                            if r in by_rank
                        ]
                        if len(reordered) == len(ranked_list):
                            # An advisor expresses a preference among plans of the same locatedness class; it
                            # never lifts a plan with an unlocated foot over one that locates it (stable sort).
                            reordered.sort(key=lambda p: unlocated[id(p.proof_graph)])
                            ranked_list = [replace(p, rank=i + 1) for i, p in enumerate(reordered)]
                except Exception as exc:
                    advisory_telemetry = {
                        "advisor_used": True,
                        "advisor_name": getattr(advisor, "advisor_name", type(advisor).__name__),
                        "accepted": False,
                        "reason_code": "ADVISOR_RUNTIME_FALLBACK",
                        "fallback_used": True,
                        "detail": str(exc)[:120],
                    }

            return DynamicPlannerResult(
                planner_version=self.planner_version,
                status="GOAL_VERIFIED",
                case_id=frame.case_id,
                plans=tuple(ranked_list),
                failure_code=None,
                failure_detail=None,
                telemetry=_base_telemetry(),
                continuation_checkpoint=captured_ckpt,
            )

        if goal_domain_exceeded_detail is not None:
            term_status = "UNSUPPORTED_OPERATOR"
            fail_code = "EXACT_DOMAIN_EXCEEDED"
            fail_detail = goal_domain_exceeded_detail
        elif last_reject_code and last_reject_code.startswith("DEGENERATE_"):
            term_status = "DEGENERATE_CONSTRUCTION" if self.mode == "v2" else "CONTRADICTORY_CONSTRAINTS"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        elif last_reject_code in ("IMPOSSIBLE_PERPENDICULARITY", "IMPOSSIBLE_TANGENCY"):
            term_status = "VERIFICATION_FAILED"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        elif last_reject_code in ("CONTRADICTORY_CONSTRAINTS", "NON_POSITIVE_DIMENSION", "NO_CIRCUMSCRIBED_SPHERE", "NO_INSCRIBED_SPHERE"):
            term_status = "CONTRADICTORY_CONSTRAINTS"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        elif last_reject_code in ("UNSUPPORTED_OPERATOR", "EXACT_DOMAIN_EXCEEDED", "UNSUPPORTED_CLIPPED_OR_OPEN_CONIC"):
            term_status = "UNSUPPORTED_OPERATOR"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        else:
            missing_reason = _goal_missing_operand_reason(frame, goals)
            if missing_reason is not None:
                term_status = "MISSING_PRECONDITION"
                fail_code = "MISSING_PRECONDITION"
                fail_detail = missing_reason
            elif step_domain_exceeded_detail is not None:
                term_status = "UNSUPPORTED_OPERATOR"
                fail_code = "EXACT_DOMAIN_EXCEEDED"
                fail_detail = step_domain_exceeded_detail
            else:
                term_status = "NO_PLAN_FOUND_WITHIN_BUDGET"
                fail_code = last_reject_code or "NO_PLAN_FOUND_WITHIN_BUDGET"
                fail_detail = last_reject_detail or "Exhausted search frontier without finding a verified witness plan."

        return DynamicPlannerResult(
            planner_version=self.planner_version,
            status=term_status,
            case_id=frame.case_id,
            plans=(),
            failure_code=fail_code,
            failure_detail=fail_detail,
            telemetry=_base_telemetry(),
        )
