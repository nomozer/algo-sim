# -*- coding: utf-8 -*-
"""Dependency-aware bounded best-first dynamic construction planner (`dynamic-construction-planner/2`)."""
from __future__ import annotations

import heapq
import itertools
import time
import tracemalloc
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M

from . import DYNAMIC_PLANNER_V2_VERSION, DYNAMIC_PLANNER_VERSION
from .graph import (
    ConstructionNode,
    ConstructionProofGraph,
    PresentationStepGraph,
    project_to_presentation_graph,
)
from .objects import (
    ConstructionObject,
    _json_safe,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
    canonical_segment_key,
)
from .operators import (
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
from .verifier import (
    VerificationError,
    VerificationReport,
    verify_full_proof_and_scene,
)


@dataclass(frozen=True)
class SearchBudget:
    """Hard resource bounds enforced at every expansion step."""

    max_depth: int = 8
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
    # Do not re-verify a goal state whose plan footprint duplicates an already verified, collected plan (never served).
    skip_duplicate_plan_verification: bool = False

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
        for k in ("resource_guard", "max_frontier_states", "max_state_objects", "max_coordinate_bits", "reuse_operator_results", "skip_duplicate_plan_verification"):
            if getattr(self, k) != getattr(legacy, k):
                out[k] = getattr(self, k)
        return out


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
class DynamicPlannerResult:
    planner_version: str
    status: str  # GOAL_VERIFIED | NO_PLAN_FOUND_WITHIN_BUDGET | UNSUPPORTED_OPERATOR | MISSING_PRECONDITION | CONTRADICTORY_CONSTRAINTS | DEGENERATE_CONSTRUCTION | SEARCH_TIMEOUT | SEARCH_RESOURCE_LIMIT | VERIFICATION_FAILED
    case_id: str
    plans: tuple[RankedPlan, ...]
    failure_code: str | None
    failure_detail: str | None
    telemetry: dict[str, Any]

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


def _resolve_object_by_ref(state: PlannerSearchState, ref: Any, kind: str) -> str | None:
    if isinstance(ref, str):
        resolved = state.resolve_alias(ref)
        if resolved in state.objects and state.objects[resolved].object_kind == kind:
            return resolved
    pts = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    if kind == "line3" and isinstance(ref, str) and ref.startswith("ln_") and "_" in ref[3:]:
        parts = ref[3:].split("_", 1)
        r0, r1 = state.resolve_alias(parts[0]), state.resolve_alias(parts[1])
        if r0 in pts and r1 in pts and pts[r0] != pts[r1]:
            lk = canonical_line_key(E.Line3.through(pts[r0], pts[r1]))
            ids = state.key_to_ids.get(lk, ())
            return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "line3"), None)
    if kind == "line3" and isinstance(ref, (list, tuple)) and len(ref) == 2:
        r0 = state.resolve_alias(str(ref[0])) if isinstance(ref[0], str) else ref[0]
        r1 = state.resolve_alias(str(ref[1])) if isinstance(ref[1], str) else ref[1]
        if r0 in pts and r1 in pts and pts[r0] != pts[r1]:
            lk = canonical_line_key(E.Line3.through(pts[r0], pts[r1]))
            ids = state.key_to_ids.get(lk, ())
            return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "line3"), None)
    if kind == "plane3" and isinstance(ref, (list, tuple)) and len(ref) >= 3:
        rs = [state.resolve_alias(str(x)) if isinstance(x, str) else x for x in ref[:3]]
        if all(x in pts for x in rs):
            try:
                plk = canonical_plane_key(E.Plane3.through(pts[rs[0]], pts[rs[1]], pts[rs[2]]))
                ids = state.key_to_ids.get(plk, ())
                return next((oid for oid in ids if oid in state.objects and state.objects[oid].object_kind == "plane3"), None)
            except E.GeometryError:
                return None
    if kind == "segment3" and isinstance(ref, (list, tuple)) and len(ref) == 2:
        r0 = state.resolve_alias(str(ref[0])) if isinstance(ref[0], str) else ref[0]
        r1 = state.resolve_alias(str(ref[1])) if isinstance(ref[1], str) else ref[1]
        if r0 in pts and r1 in pts and pts[r0] != pts[r1]:
            sk = canonical_segment_key(E.Segment3.between(pts[r0], pts[r1]))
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
) -> PlannerSearchState:
    """Execute one atomic operator, verify L0-L2, update state, aliases, & proof graph DAG.

    `op_cache` (one dict per search) memoises `execute_operator`, a pure function of
    (operator id, exact inputs, params, chart metric); the metric is fixed for one search.
    Unhashable inputs are simply executed."""
    spec = OPERATOR_SPECS[operator_id]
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

    new_objects = dict(state.objects)
    new_key_to_ids: dict[str, list[str]] = {k: list(v) for k, v in state.key_to_ids.items()}
    new_last_node = dict(state.last_node_by_object)
    new_rels = set(state.relations)
    new_rel_nodes = dict(state.relation_node_ids)
    new_aliases = dict(state.label_aliases)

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

    out_ids: list[str] = []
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
    }

    for slot, val in out_exact.items():
        ckey = out_canonical_keys[slot]
        existing_ids = new_key_to_ids.get(ckey, [])
        okind = kind_map.get(slot, "point3")
        reusable = next((eid for eid in existing_ids if eid in new_objects and new_objects[eid].object_kind == okind), None)
        base_lbl = overrides.get(slot)
        if reusable is not None:
            if base_lbl and base_lbl != reusable and base_lbl not in new_objects:
                new_aliases[base_lbl] = reusable
            out_ids.append(reusable)
            continue

        if not base_lbl:
            prefix = {"point3": "AuxP", "segment3": "aux_seg", "line3": "aux_ln", "plane3": "aux_pl", "section": "sec", "sphere3": "sph"}.get(okind, "aux")
            idx_num = 1
            while f"{prefix}_{idx_num}" in new_objects:
                idx_num += 1
            base_lbl = f"{prefix}_{idx_num}"
        oid = base_lbl
        obj_origin = "DERIVED_OBJECT" if origin == "DERIVED_OBJECT" else "AUXILIARY_CONSTRUCTION"
        if obj_origin == "AUXILIARY_CONSTRUCTION":
            new_aux_count += 1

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
        new_key_to_ids.setdefault(ckey, []).append(oid)
        new_last_node[oid] = nid
        out_ids.append(oid)

    for rel_kind, rel_ops, sym in res.get("relations", []):
        r = (rel_kind, tuple(sorted(rel_ops)) if sym else tuple(rel_ops))
        new_rels.add(r)
        if r not in new_rel_nodes:
            new_rel_nodes[r] = nid

    node_type = "DERIVED_RELATION" if spec.category == "relation" else "CONSTRUCTION"
    primary_out_type = (
        new_objects[out_ids[0]].object_kind if out_ids and out_ids[0] in new_objects else "relation"
    )
    node = ConstructionNode(
        node_id=nid,
        node_type=node_type,  # type: ignore[arg-type]
        geometric_object_type=primary_out_type,
        object_refs=tuple(dict.fromkeys([*out_ids, *resolved_input_map.values()])),
        geometry_context={
            "inputs": dict(resolved_input_map),
            "params": _json_safe(params or {}),
            "canonical_outputs": _json_safe(out_canonical_keys),
        },
        source_fact_refs=(),
        producing_operation_id=operator_id,
        registry_function_id=spec.registry_function_id,
        input_object_ids=tuple(resolved_input_map.values()),
        preconditions=spec.preconditions,
        derived_constraints=tuple(res.get("derived_constraints") or ()),
        output_objects=tuple(out_ids),
        dependency_ids=tuple(dep_nids),
        verification_status="VERIFIED",
        verification_evidence=dict(res.get("verification_evidence") or {}),
        exact_computation_ref=res.get("exact_computation_ref"),
        scene3d_render_hints={**spec.visualization_semantics, "learner_text": learner_hint},
    )

    new_pending = tuple(p for p in state.pending if p.req_id != pending_resolved_id) if pending_resolved_id else state.pending
    return PlannerSearchState(
        objects=new_objects,
        nodes=(*state.nodes, node),
        relations=frozenset(new_rels),
        key_to_ids={k: tuple(v) for k, v in new_key_to_ids.items()},
        pending=new_pending,
        cost=state.cost + spec.estimated_cost,
        depth=state.depth + 1,
        aux_count=new_aux_count,
        lineage=(*state.lineage, f"{operator_id}({','.join(f'{k}={v}' for k, v in sorted(resolved_input_map.items()))})"),
        last_node_by_object=new_last_node,
        relation_node_ids=new_rel_nodes,
        label_aliases=new_aliases,
    )


def _generate_candidates(
    state: PlannerSearchState,
    frame: InitialGeometryFrame,
    goal_spec: GoalSpec,
    *,
    mode: str = "v2",
) -> list[dict[str, Any]]:
    """Structurally enumerate valid next atomic operators from `state` and `goal_spec` (NO oracle input)."""
    pts, lns, pls, _, _, _ = _collect_typed_views(state)
    candidates: list[dict[str, Any]] = []

    def _al(ref: Any) -> Any:
        return state.resolve_alias(ref) if isinstance(ref, str) else ref

    # 1. Expand explicitly declared pending derived constructions whose inputs are now available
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
                elif "line" in slot:
                    expected_kind = "line3"
                oid = _resolve_object_by_ref(state, ref, expected_kind)
                if oid is None:
                    ok = False
                    break
                resolved_map[slot] = oid
        if ok:
            cat = OPERATOR_SPECS[pend.operator_id].category
            if pend.operator_id in ("op.project_point_to_line", "op.project_point_to_plane"):
                out_slot = "foot"
            else:
                out_slot = {"section": "section", "plane": "plane", "line": "line", "segment": "segment", "sphere": "sphere"}.get(cat, "point")
            candidates.append(
                {
                    "operator_id": pend.operator_id,
                    "inputs": resolved_map,
                    "params": pend.params,
                    "overrides": {out_slot: pend.output_label} if pend.output_label else None,
                    "pending_id": pend.req_id,
                    "origin": "DERIVED_OBJECT",
                    "hint": pend.description or f"Dựng {pend.output_label} từ giả thiết",
                }
            )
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
            oid = _resolve_object_by_ref(state, r, "plane3")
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
                        "hint": f"Xác định mặt phẳng ({''.join(r_pts)})",
                    }
                )
        return None

    def _ensure_point_pair_line(ref: Any, hint_lbl: str = "dt_goal") -> str | None:
        r = _al(ref)
        if isinstance(r, str) and r in lns:
            return r
        if isinstance(r, (list, tuple)) and len(r) == 2:
            oid = _resolve_object_by_ref(state, r, "line3")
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
                        "hint": f"Dựng đường thẳng {r_pts[0]}{r_pts[1]}",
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
                if pts[a] == pts[b] or _resolve_object_by_ref(state, [a, b], "segment3") is None:
                    candidates.append(
                        {
                            "operator_id": "op.connect_segment",
                            "inputs": {"a": a, "b": b},
                            "params": {},
                            "overrides": {"segment": f"seg_{a}_{b}" if f"seg_{a}_{b}" not in state.objects else None},
                            "pending_id": None,
                            "origin": seg_goal_origin,
                            "hint": f"Nối đoạn thẳng {a}{b}",
                        }
                    )

    if gk == "polygon_area":
        verts = [_al(v) for v in (ops.get("points") or [])]
        if len(verts) >= 3 and all(v in pts for v in verts):
            for i in range(len(verts)):
                u, v = verts[i], verts[(i + 1) % len(verts)]
                if _resolve_object_by_ref(state, [u, v], "segment3") is None:
                    candidates.append(
                        {
                            "operator_id": "op.connect_segment",
                            "inputs": {"a": u, "b": v},
                            "params": {},
                            "overrides": {"segment": f"seg_{u}_{v}" if f"seg_{u}_{v}" not in state.objects else None},
                            "pending_id": None,
                            "origin": seg_goal_origin,
                            "hint": f"Nối cạnh đa giác {u}{v}",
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
                    "hint": f"Xác định thiết diện của khối bởi {target_pl_id}",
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
                    "hint": f"Xác định giao tuyến của {target_pl1_id} và {target_pl2_id}",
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
                            "hint": f"Chứng minh {target_ln_id} // {target_pl_id} và quy về khoảng cách từ {pid}",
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
                        "hint": f"Chọn {pid} ∈ {target_pl1_id}, hạ {pid}H ⟂ {target_pl2_id}",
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
                        "hint": f"Chọn {pid} ∈ {target_pl2_id}, hạ {pid}H ⟂ {target_pl1_id}",
                    }
                )
    elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume") and target_pl_id and "solid_main" in state.objects and not state.pending:
        if not any(r[0] == "circumscribed_sphere_witness" for r in state.relations):
            base_tri = [_al(x) for x in (ops.get("base") or ())[:3]]
            if len(base_tri) == 3 and all(isinstance(x, str) and x in pts for x in base_tri):
                tri_keys = tuple(sorted(canonical_point_key(pts[x]) for x in base_tri))
                circum_ids = [
                    (state.key_to_ids.get(r[1][0]) or [None])[0]
                    for r in state.relations
                    if r[0] == "triangle_circumcenter_witness" and tuple(sorted(r[1][1:])) == tri_keys
                ]
                o_id = next((oid for oid in circum_ids if oid and oid in pts), None)
                if o_id is None:
                    candidates.append(
                        {
                            "operator_id": "op.triangle_circumcenter",
                            "inputs": {"a": base_tri[0], "b": base_tri[1], "c": base_tri[2]},
                            "params": {},
                            "overrides": {"point": "O_base" if "O_base" not in pts else None},
                            "pending_id": None,
                            "origin": "AUXILIARY_CONSTRUCTION",
                            "hint": f"Xác định tâm đường tròn ngoại tiếp tam giác đáy {''.join(base_tri)}",
                        }
                    )
                else:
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
                                "hint": f"Dựng trục Δ của đáy qua tâm ngoại tiếp {o_id} vuông góc với mặt đáy",
                            }
                        )
                    else:
                        ax_ln = lns[ax_id]
                        b_pl = pls[target_pl_id]
                        top_ids = [pid for pid, pv in sorted(pts.items()) if pid in frame.points and b_pl.signed_eval(pv) != 0]
                        bot_ids = [pid for pid, pv in sorted(pts.items()) if pid in frame.points and b_pl.signed_eval(pv) == 0]
                        edge_pairs: list[tuple[str, str]] = []
                        with M.using(frame.chart_metric):
                            for tid in top_ids:
                                for bid in bot_ids:
                                    if M.dot(pts[tid] - pts[bid], ax_ln.direction) != 0:
                                        edge_pairs.append((tid, bid))
                                        break
                        for tid, bid in edge_pairs[:3]:
                            candidates.append(
                                {
                                    "operator_id": "op.circumscribed_sphere_polyhedron",
                                    "inputs": {"solid": "solid_main", "axis": ax_id, "edge_a": tid, "edge_b": bid},
                                    "params": {},
                                    "overrides": {
                                        "center": "I_sph" if "I_sph" not in pts else None,
                                        "bisector_plane": f"bis_{tid}_{bid}",
                                        "sphere": "sph_out",
                                    },
                                    "pending_id": None,
                                    "origin": "DERIVED_OBJECT",
                                    "hint": f"Giao trục Δ với mặt trung trực cạnh {tid}{bid} để xác định tâm cầu ngoại tiếp",
                                }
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
                for pid, pval in sorted(pts.items()):
                    pk = canonical_point_key(pval)
                    if pk != meet_k and ("point_on_line", (pk, lnk)) in state.relations:
                        feet = [r[1][2] for r in state.relations if r[0] == "perp_point_plane_witness" and r[1][0] == pk and r[1][1] == plk]
                        if not feet:
                            pt_target_id = pid
                            pl_target_id = target_pl_id
                            break
                        foot_id = (state.key_to_ids.get(feet[0]) or [None])[0]
                        if meet_id and foot_id and _resolve_object_by_ref(state, [meet_id, foot_id], "segment3") is None:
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

    if gk == "distance_skew_lines" and target_ln1_id and target_ln2_id:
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
                for pid, pval in sorted(pts.items()):
                    if ("point_on_line", (canonical_point_key(pval), par_k)) in state.relations:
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
                        break

    if pt_target_id in pts and pl_target_id in pls:
        pk = canonical_point_key(pts[pt_target_id])
        plk = canonical_plane_key(pls[pl_target_id])
        already_witnessed = any(r[0] == "perp_point_plane_witness" and r[1][0] == pk and r[1][1] == plk for r in state.relations)
        if not already_witnessed:
            candidates.append(
                {
                    "operator_id": "op.project_point_to_plane",
                    "inputs": {"point": pt_target_id, "plane": pl_target_id},
                    "params": {},
                    "overrides": {"foot": f"H_{pt_target_id}", "segment": f"seg_{pt_target_id}_H", "line": f"ln_{pt_target_id}_H"},
                    "pending_id": None,
                    "origin": "AUXILIARY_CONSTRUCTION",
                    "hint": f"Hạ {pt_target_id}H vuông góc với mặt phẳng {pl_target_id}",
                }
            )
            edges_in_pl = [
                lid
                for lid, lval in sorted(lns.items())
                if ("line_in_plane", (state.objects[lid].canonical_geom_key, plk)) in state.relations
                and MS.distance_sq_point_line(pts[pt_target_id], lval) > 0
            ]
            for edge_id in edges_in_pl[:6]:
                edge_k = state.objects[edge_id].canonical_geom_key
                edge_ln = lns[edge_id]
                third_pts = [
                    pid
                    for pid, pval in sorted(pts.items())
                    if pid != pt_target_id
                    and pls[pl_target_id].signed_eval(pval) == 0
                    and ("point_on_line", (canonical_point_key(pval), edge_k)) not in state.relations
                ]
                for third_id in third_pts[:2]:
                    with M.using(frame.chart_metric):
                        alt_vec = pts[third_id] - pts[pt_target_id]
                        if alt_vec.is_zero() or M.dot(alt_vec, edge_ln.direction) != 0:
                            continue
                    feet_on_edge = [
                        r[1][2]
                        for r in state.relations
                        if r[0] == "perp_point_line_witness" and r[1][0] == pk and r[1][1] == edge_k
                    ]
                    if not feet_on_edge:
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
                        aux_pl_id = _resolve_object_by_ref(state, [third_id, pt_target_id, m_id], "plane3")
                        slant_id = _resolve_object_by_ref(state, [third_id, m_id], "line3")
                        vert_id = _resolve_object_by_ref(state, [third_id, pt_target_id], "line3")
                        am_id = _resolve_object_by_ref(state, [pt_target_id, m_id], "line3")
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
                                        "hint": f"Chứng minh {edge_id} ⟂ ({third_id}{pt_target_id}{m_id}) vì vuông góc với hai đường cắt nhau",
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
                                    candidates.append(
                                        {
                                            "operator_id": "op.project_point_to_line",
                                            "inputs": {"point": pt_target_id, "line": slant_id},
                                            "params": {},
                                            "overrides": {"foot": f"K_alt_{pt_target_id}", "segment": f"seg_{pt_target_id}_K", "line": f"ln_{pt_target_id}_K"},
                                            "pending_id": None,
                                            "origin": "AUXILIARY_CONSTRUCTION",
                                            "hint": f"Kẻ đường vuông góc từ {pt_target_id} xuống {slant_id}",
                                        }
                                    )
                                else:
                                    k_id = (state.key_to_ids.get(feet_on_slant[0]) or [None])[0]
                                    ak_ln_id = _resolve_object_by_ref(state, [pt_target_id, k_id], "line3") if k_id else None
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
                                                "hint": f"Chứng minh {pt_target_id}{k_id} ⟂ {pl_target_id} do vuông góc với {slant_id} và {edge_id}",
                                                "extra_dep_nids": (req_rel_nid,) if req_rel_nid else (),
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
                candidates.append(
                    {
                        "operator_id": "op.project_point_to_line",
                        "inputs": {"point": pt_dpl, "line": target_ln_id},
                        "params": {},
                        "overrides": {"foot": f"H_{pt_dpl}", "segment": f"seg_{pt_dpl}_H", "line": f"ln_{pt_dpl}_H"},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Hạ chân đường vuông góc từ {pt_dpl} xuống {target_ln_id}",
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
                                    "hint": f"Hạ {pt_dpl}O vuông góc xuống {hpl_id}",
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
                                        aux_pl_k_id = _resolve_object_by_ref(state, [pt_dpl, foot_pl_id, k_ln_id], "plane3") if k_ln_id else None
                                        if k_ln_id and aux_pl_k_id is None:
                                            candidates.append(
                                                {
                                                    "operator_id": "op.plane_through_three_points",
                                                    "inputs": {"a": pt_dpl, "b": foot_pl_id, "c": k_ln_id},
                                                    "params": {},
                                                    "overrides": {"plane": f"pl_{pt_dpl}{foot_pl_id}{k_ln_id}"},
                                                    "pending_id": None,
                                                    "origin": "AUXILIARY_CONSTRUCTION",
                                                    "hint": f"Xác định mặt phẳng ba đường vuông góc ({pt_dpl}{foot_pl_id}{k_ln_id})",
                                                }
                                            )
                                        elif k_ln_id and aux_pl_k_id:
                                            perp_pl_ln = _resolve_object_by_ref(state, [pt_dpl, foot_pl_id], "line3")
                                            base_ln_k = _resolve_object_by_ref(state, [foot_pl_id, k_ln_id], "line3")
                                            pk_ln = _resolve_object_by_ref(state, [pt_dpl, k_ln_id], "line3")
                                            if pk_ln is None:
                                                candidates.append(
                                                    {
                                                        "operator_id": "op.line_through_points",
                                                        "inputs": {"a": pt_dpl, "b": k_ln_id},
                                                        "params": {},
                                                        "overrides": {"line": f"ln_{pt_dpl}_{k_ln_id}"},
                                                        "pending_id": None,
                                                        "origin": "AUXILIARY_CONSTRUCTION",
                                                        "hint": f"Nối {pt_dpl}{k_ln_id}",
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
                                                            "hint": f"Chứng minh {target_ln_id} vuông góc mặt phẳng ({pt_dpl}{foot_pl_id}{k_ln_id})",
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
                                                            "hint": f"Suy ra {pt_dpl}{k_ln_id} vuông góc với {target_ln_id} (định lý ba đường vuông góc)",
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
                for pid, pval in sorted(pts.items()):
                    if ("point_on_line", (canonical_point_key(pval), k1)) in state.relations:
                        candidates.append(
                            {
                                "operator_id": "op.line_parallel_through_point",
                                "inputs": {"point": pid, "line": target_ln2_id},
                                "params": {},
                                "overrides": {"line": f"par_{target_ln2_id}_{pid}"},
                                "pending_id": None,
                                "origin": "AUXILIARY_CONSTRUCTION",
                                "hint": f"Qua {pid} ∈ {target_ln1_id} dựng đường thẳng song song với {target_ln2_id}",
                            }
                        )
                        break
                for pid, pval in sorted(pts.items()):
                    if ("point_on_line", (canonical_point_key(pval), k2)) in state.relations:
                        candidates.append(
                            {
                                "operator_id": "op.line_parallel_through_point",
                                "inputs": {"point": pid, "line": target_ln1_id},
                                "params": {},
                                "overrides": {"line": f"par_{target_ln1_id}_{pid}"},
                                "pending_id": None,
                                "origin": "AUXILIARY_CONSTRUCTION",
                                "hint": f"Qua {pid} ∈ {target_ln2_id} dựng đường thẳng song song với {target_ln1_id}",
                            }
                        )
                        break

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
                    "hint": f"Tìm giao tuyến Δ của hai mặt phẳng {target_pl1_id} và {target_pl2_id}",
                }
            )
        else:
            edge_k = edges[0]
            edge_id = (state.key_to_ids.get(edge_k) or [None])[0]
            if edge_id:
                candidates.append(
                    {
                        "operator_id": "op.construct_dihedral_linear_angle",
                        "inputs": {"plane1": target_pl1_id, "plane2": target_pl2_id, "edge": edge_id},
                        "params": {},
                        "overrides": {"ray1": "ray_p1", "ray2": "ray_p2", "perp_plane": "pl_dihedral"},
                        "pending_id": None,
                        "origin": "AUXILIARY_CONSTRUCTION",
                        "hint": f"Dựng góc phẳng nhị diện của hai mặt phẳng qua hai tia vuông góc giao tuyến {edge_id}",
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
                                        "hint": f"Kẻ {pid}M ⟂ {edge_id} để tìm mặt phẳng vuông góc giao tuyến",
                                    }
                                )
                            else:
                                m_id = (state.key_to_ids.get(feet[0]) or [None])[0]
                                if m_id:
                                    for other_id, oval in sorted(pts.items()):
                                        if other_id != pid and pls[target_pl2_id].signed_eval(oval) == 0 and M.dot(oval - pval, lns[edge_id].direction) == 0:
                                            if len({other_id, pid, m_id}) == 3:
                                                aux_pl_id = _resolve_object_by_ref(state, [other_id, pid, m_id], "plane3")
                                                l_a = _resolve_object_by_ref(state, [pid, m_id], "line3")
                                                l_b = _resolve_object_by_ref(state, [other_id, pid], "line3")
                                                if aux_pl_id is None:
                                                    candidates.append(
                                                        {
                                                            "operator_id": "op.plane_through_three_points",
                                                            "inputs": {"a": other_id, "b": pid, "c": m_id},
                                                            "params": {},
                                                            "overrides": {"plane": f"pl_orth_{other_id}{pid}{m_id}"},
                                                            "pending_id": None,
                                                            "origin": "AUXILIARY_CONSTRUCTION",
                                                            "hint": f"Tạo mặt phẳng vuông góc với giao tuyến ({other_id}{pid}{m_id})",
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
                                                            "hint": f"Dựng đường vuông góc phụ {other_id}{pid}",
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
                                                            "hint": f"Chứng minh {edge_id} ⟂ mặt phẳng ({other_id}{pid}{m_id})",
                                                        }
                                                    )
                            break

    return candidates


def _plan_footprint(pg: ConstructionProofGraph) -> str:
    """Substantive plan identity used to deduplicate collected plans: operator multiset + derived geometry keys."""
    ops_used = tuple(sorted(n.producing_operation_id or "" for n in pg.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")))
    geom_footprint = tuple(
        sorted(o.canonical_geom_key for o in pg.objects.values() if o.origin in ("AUXILIARY_CONSTRUCTION", "DERIVED_OBJECT") and o.object_kind != "quantity")
    )
    return f"{ops_used}::{geom_footprint}"


def _compute_heuristic(state: PlannerSearchState, goal_specs: tuple[GoalSpec, ...]) -> float:
    """Structural admissible-style goal distance estimate (ZERO numerical oracles)."""
    h = float(len(state.pending))
    for goal_spec in goal_specs:
        gk = goal_spec.goal_kind
        if gk in ("distance_point_plane", "distance_line_plane", "distance_planes", "solid_volume"):
            if not any(r[0] == "perp_point_plane_witness" for r in state.relations):
                h += 1.5 if not any(r[0] == "perp_point_line_witness" for r in state.relations) else 0.9
        elif gk == "distance_skew_lines":
            if not any(r[0] == "common_perpendicular_witness" for r in state.relations):
                h += 0.8 if any(r[0] == "parallel_line_plane" for r in state.relations) else 1.5
        elif gk == "angle_plane_plane":
            if not any(r[0] == "dihedral_linear_angle_witness" for r in state.relations):
                h += 0.7 if any(r[0] == "planes_intersection_line" for r in state.relations) else 1.5
        elif gk in ("section_area", "construct_section"):
            if not any(r[0] == "section_of_solid_plane" for r in state.relations):
                h += 1.0
        elif gk == "construct_intersection_line":
            if not any(r[0] == "planes_intersection_line" for r in state.relations):
                h += 1.0
        elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
            if not any(r[0] == "circumscribed_sphere_witness" for r in state.relations):
                if not any(r[0] == "triangle_circumcenter_witness" for r in state.relations):
                    h += 2.0
                elif not any(r[0] == "perp_line_plane" for r in state.relations):
                    h += 1.2
                else:
                    h += 0.6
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
        elif gk in ("distance_point_plane", "distance_point_line"):
            err = _check_pt(ops.get("point"), "point")
            if err:
                return err
            other_k = "plane" if gk == "distance_point_plane" else "line"
            ref = ops.get(other_k)
            if isinstance(ref, list):
                for x in ref:
                    if isinstance(x, str) and x not in known_pts:
                        return f"Operand {x!r} in {other_k!r} is missing."
            elif isinstance(ref, str) and ref not in known_all:
                return f"Operand {other_k!r}={ref!r} is missing."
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
        elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
            base = ops.get("base") or ()
            if len(base) < 3:
                return f"{gk} goal requires at least 3 base vertices."
            for x in base:
                err = _check_pt(x, "base")
                if err:
                    return err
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
        dup_verify_skipped = 0
        guidance_rekeyed = False
        expanded_states = 0
        generated_states = 0
        pruned_states = 0
        candidate_ops_evaluated = 0
        rejection_reasons: list[str] = []
        visited_sigs: dict[str, int] = {}
        advisory_telemetry: dict[str, Any] = {"advisor_used": False, "fallback_used": False}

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
                **({"policy_guidance": policy_guide.telemetry()} if policy_guide is not None else {}),
                **({"resource_guard": "structural", "structural_counters": dict(guard_stats)} if structural_guard else {}),
                **({"operator_cache": {"hits": op_cache.get("__hits__", 0), "misses": op_cache.get("__misses__", 0)}} if op_cache is not None else {}),
                **({"duplicate_plan_verifications_skipped": dup_verify_skipped} if cfg.skip_duplicate_plan_verification else {}),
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
            if gs.goal_kind == "unsupported_goal" or gs.goal_kind not in SUPPORTED_GOAL_KINDS:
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

        init_state = make_initial_search_state(frame)
        if structural_guard:  # client facts build the initial state AND the Gram metric: bound both before any operator runs
            bits0 = max([_max_fraction_bits(frame.chart_metric), *(_max_fraction_bits(o.exact_value) for o in init_state.objects.values())])
            guard_stats["max_objects_seen"], guard_stats["max_coordinate_bits_seen"] = len(init_state.objects), bits0
            if len(init_state.objects) > cfg.max_state_objects:
                guard_stats["violation"] = f"initial state objects {len(init_state.objects)} > {cfg.max_state_objects}"
            elif bits0 > cfg.max_coordinate_bits:
                guard_stats["violation"] = f"initial exact input {bits0} bits > {cfg.max_coordinate_bits}"
        visited_sigs[init_state.canonical_state_signature()] = 0
        seq_counter = itertools.count(1)
        frontier: list[tuple[float, int, int, str, PlannerSearchState]] = []
        heapq.heappush(frontier, (_compute_heuristic(init_state, goals), 0, next(seq_counter), init_state.canonical_state_signature(), init_state))

        collected_solutions: list[tuple[tuple[Any, ...], ConstructionProofGraph, PresentationStepGraph, VerificationReport, tuple[dict[str, Any], ...], tuple[str, ...]]] = []
        seen_solution_sigs: set[str] = set()
        path_nll: dict[str, float] = {init_state.canonical_state_signature(): 0.0}
        last_reject_code: str | None = None
        last_reject_detail: str | None = None

        while frontier:
            now = time.perf_counter()
            elapsed_ms = (now - t_start) * 1000.0
            if elapsed_ms >= cfg.max_wall_clock_ms or (deadline is not None and now >= deadline):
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

            if policy_guide is not None and not guidance_rekeyed:
                switch = getattr(policy_guide, "switch_reason", None)
                why = switch(expanded_states, len(collected_solutions)) if switch is not None else None
                if why is not None and policy_guide.disabled_reason is None:
                    policy_guide.disabled_reason = why
                if policy_guide.disabled_reason is not None:
                    # Guidance is off from here on: re-key the frontier to plain M0 priorities.
                    frontier = [(st.cost + _compute_heuristic(st, goals), d, s, sg, st) for _, d, s, sg, st in frontier]
                    heapq.heapify(frontier)
                    guidance_rekeyed = True

            _, _, _, sig, cur = heapq.heappop(frontier)
            expanded_states += 1

            pts, lns, pls, segs, secs, sols = _collect_typed_views(cur)
            goal_evals: list[dict[str, Any] | None] = []
            unmet_goals: list[GoalSpec] = []
            spheres_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "sphere3"}
            for gs in goals:
                ev = evaluate_goal_if_witnessed(
                    gs,
                    points_by_id=pts,
                    lines_by_id=lns,
                    planes_by_id=pls,
                    segments_by_id=segs,
                    sections_by_id=secs,
                    solids_by_id=sols,
                    spheres_by_id=spheres_,
                    relations=set(cur.relations),
                    key_to_ids={k: list(v) for k, v in cur.key_to_ids.items()},
                    chart_metric=frame.chart_metric,
                    label_aliases=cur.label_aliases,
                )
                goal_evals.append(ev)
                if ev is None:
                    unmet_goals.append(gs)

            if not cur.pending and all(ev is not None for ev in goal_evals):
                eval_tuple = tuple(ev for ev in goal_evals if ev is not None)
                p_idx = len(collected_solutions) + 1
                pg = materialize_proof_graph_from_state(
                    frame,
                    cur,
                    goal_specs=goals,
                    goal_evals=eval_tuple,
                    plan_index=p_idx,
                )
                if cfg.skip_duplicate_plan_verification and experience is None and _plan_footprint(pg) in seen_solution_sigs:
                    dup_verify_skipped += 1  # same footprint as a verified, collected plan: never served, never re-verified
                    continue
                report = verify_full_proof_and_scene(pg, frame.chart_metric, strict_node_replay=(self.mode == "v2"))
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
                    pres = project_to_presentation_graph(pg)
                    substantive_sig = _plan_footprint(pg)
                    if substantive_sig not in seen_solution_sigs:
                        seen_solution_sigs.add(substantive_sig)
                        score_tuple = (
                            round(cur.cost, 4),
                            len([o for o in pg.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"]),
                            cur.depth,
                            len(pres.steps),
                            substantive_sig,
                        )
                        collected_solutions.append((score_tuple, pg, pres, report, eval_tuple, cur.lineage))
                        if len(collected_solutions) >= cfg.max_plans:
                            break
                    continue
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
            for ag in active_goals:
                for cand in _generate_candidates(cur, frame, ag, mode=self.mode):
                    ck = f"{cand['operator_id']}:{sorted(cand['inputs'].items())}:{cand.get('pending_id')}"
                    if ck not in seen_cand_keys:
                        seen_cand_keys.add(ck)
                        cand["goal_kind"] = ag.goal_kind
                        cands.append(cand)
                if cur.pending and cands:
                    break

            feats: list[list[float]] = []
            offsets: list[float] | None = None
            warmup_k = int(getattr(policy_guide, "warmup_m0_expansions", 0) or 0) if policy_guide is not None else 0
            guiding = (
                policy_guide is not None
                and policy_guide.disabled_reason is None
                and expanded_states > warmup_k
            )
            if (guiding or experience is not None) and cands:  # no feature work once guidance is off
                from .policy import candidate_features_batch

                h_cur = _compute_heuristic(cur, goals)
                feats = candidate_features_batch(cur, frame.chart_metric, goals, unmet_goals, cands, state_heuristic=h_cur)
                if guiding:
                    offsets = policy_guide.offsets(feats)
            outcomes: list[dict[str, Any]] = [{"outcome": "NOT_EVALUATED"} for _ in cands]
            parent_nll = path_nll.get(sig, 0.0)

            for cand_idx, cand in enumerate(cands):
                if candidate_ops_evaluated >= cfg.max_candidate_operators:
                    break
                candidate_ops_evaluated += 1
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
                    pruned_states += 1
                    last_reject_code = exc.code
                    last_reject_detail = exc.detail
                    if exc.code not in rejection_reasons:
                        rejection_reasons.append(f"{exc.code}: {exc.detail[:120]}")
                    outcomes[cand_idx] = {"outcome": "INVALID", "code": exc.code}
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
                nxt_sig = nxt.canonical_state_signature()
                if nxt_sig in visited_sigs and visited_sigs[nxt_sig] <= nxt.depth:
                    pruned_states += 1
                    outcomes[cand_idx] = {"outcome": "DUPLICATE", "child_sig": nxt_sig}
                    continue
                visited_sigs[nxt_sig] = nxt.depth
                outcomes[cand_idx] = {"outcome": "CHILD", "child_sig": nxt_sig}
                prio = nxt.cost + _compute_heuristic(nxt, goals)
                if offsets is not None:
                    path_nll[nxt_sig] = parent_nll + offsets[cand_idx]
                    prio += path_nll[nxt_sig]
                heapq.heappush(frontier, (prio, nxt.depth, next(seq_counter), nxt_sig, nxt))

            if experience is not None and cands:
                experience.record_expansion(sig, cur.depth, cands, feats, outcomes)

        if collected_solutions:
            collected_solutions.sort(key=lambda item: item[0])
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
                            ranked_list = reordered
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
            )

        if last_reject_code and last_reject_code.startswith("DEGENERATE_"):
            term_status = "DEGENERATE_CONSTRUCTION" if self.mode == "v2" else "CONTRADICTORY_CONSTRAINTS"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        elif last_reject_code == "IMPOSSIBLE_PERPENDICULARITY":
            term_status = "VERIFICATION_FAILED"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        elif last_reject_code == "UNSUPPORTED_OPERATOR":
            term_status = "UNSUPPORTED_OPERATOR"
            fail_code = last_reject_code
            fail_detail = last_reject_detail
        else:
            missing_reason = _goal_missing_operand_reason(frame, goals)
            if missing_reason is not None:
                term_status = "MISSING_PRECONDITION"
                fail_code = "MISSING_PRECONDITION"
                fail_detail = missing_reason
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
