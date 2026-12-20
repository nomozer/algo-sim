# -*- coding: utf-8 -*-
"""Trainable construction policy (Model 2) — features, artifact runtime, search guidance, experience log.

The policy NEVER computes geometry and NEVER sees mutable state: it receives label-invariant
feature vectors (floats) for the candidate actions the planner already enumerated, and returns
one score per candidate. The planner turns scores into a priority offset for child states;
every child is still produced by `execute_operator` (exact kernel) and every plan is still
replayed by `verify_full_proof_and_scene` (L0–L4). Any policy fault ⇒ deterministic M0 order.

Weights are frozen at load time (no online learning). Training is offline in
`backend/scripts/construction_policy_pipeline.py`; stdlib only, no production dependency.
"""
from __future__ import annotations

import collections
from fractions import Fraction
import hashlib
import json
import math
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M

from .operators import (
    ALL_GOAL_KINDS,
    ALL_OPERATOR_SPECS,
    OPERATOR_SPECS,
    RESEARCH_V3_GOAL_KINDS,
    RESEARCH_V3_OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    GoalSpec,
)
from .prerequisites import (
    GROUP_G6_PREREQ_FEATURE_NAMES,
    build_prerequisite_plan_for_goals,
    extract_prereq_compositional_features,
)

POLICY_FEATURE_SCHEMA = "construction-policy-features/1"
POLICY_ARTIFACT_SCHEMA = "construction-policy-artifact/1"
EXPERIENCE_SCHEMA = "construction-policy-experience/1"
POLICY_GUIDE_VERSION = "policy-guided-best-first/1"

V1_OPERATOR_IDS: tuple[str, ...] = (
    "op.circumscribed_sphere_polyhedron",
    "op.common_perpendicular_skew_lines",
    "op.connect_segment",
    "op.construct_dihedral_linear_angle",
    "op.deduce_line_perp_plane_two_lines",
    "op.deduce_parallel_line_plane_transfer",
    "op.deduce_planar_perp_from_perp_plane",
    "op.divide_segment_ratio",
    "op.intersect_coplanar_lines",
    "op.intersect_line_plane",
    "op.intersect_planes",
    "op.line_parallel_through_point",
    "op.line_perp_plane_through_point",
    "op.line_through_points",
    "op.midpoint_segment",
    "op.plane_through_line_parallel_line",
    "op.plane_through_point_parallel_plane",
    "op.plane_through_point_parallel_two_lines",
    "op.plane_through_point_perp_line",
    "op.plane_through_three_points",
    "op.point_reflection",
    "op.polyhedron_plane_section",
    "op.project_line_to_plane",
    "op.project_point_to_line",
    "op.project_point_to_plane",
    "op.translate_point_by_vector",
    "op.triangle_centroid",
    "op.triangle_circumcenter",
    "op.triangle_orthocenter",
)
V1_GOAL_KINDS: tuple[str, ...] = (
    "angle_line_plane",
    "angle_lines",
    "angle_plane_plane",
    "circumscribed_sphere_radius",
    "circumscribed_sphere_surface_area",
    "circumscribed_sphere_volume",
    "construct_intersection_line",
    "construct_point",
    "construct_section",
    "distance_line_plane",
    "distance_planes",
    "distance_point_line",
    "distance_point_plane",
    "distance_skew_lines",
    "point_distance",
    "polygon_area",
    "section_area",
    "segment_length",
    "solid_volume",
    "unsupported_goal",
)
V1_OP_SET = frozenset(V1_OPERATOR_IDS)
V1_GOAL_SET = frozenset(V1_GOAL_KINDS)
V1_OPERATOR_COUNT = len(V1_OPERATOR_IDS)
V1_GOAL_COUNT = len(V1_GOAL_KINDS)
OPERATOR_IDS: tuple[str, ...] = V1_OPERATOR_IDS
GOAL_KINDS: tuple[str, ...] = V1_GOAL_KINDS
CYCLE3_OPERATOR_IDS: tuple[str, ...] = tuple(sorted(OPERATOR_SPECS))
CYCLE3_GOAL_KINDS: tuple[str, ...] = tuple(sorted(SUPPORTED_GOAL_KINDS))
OP_CATEGORIES: tuple[str, ...] = ("line", "plane", "point", "relation", "section", "segment", "sphere")
WITNESS_RELATIONS: tuple[str, ...] = (
    "circumscribed_sphere_witness",
    "common_perpendicular_witness",
    "dihedral_linear_angle_witness",
    "distance_transfer_line_to_point",
    "line_plane_intersection_witness",
    "line_plane_projection_witness",
    "parallel_line_plane",
    "perp_line_plane",
    "perp_point_line_witness",
    "perp_point_plane_witness",
    "planes_intersection_line",
    "section_of_solid_plane",
    "triangle_circumcenter_witness",
    "triangle_orthocenter_witness",
)


def operator_contract_hash() -> str:
    """Identity of the action space the policy was trained on (operator ids, categories, I/O types, goal kinds)."""
    payload = {
        "operators": [
            [oid, OPERATOR_SPECS[oid].category, list(OPERATOR_SPECS[oid].input_types), list(OPERATOR_SPECS[oid].output_types)]
            for oid in OPERATOR_IDS
        ],
        "goal_kinds": list(GOAL_KINDS),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


FEATURE_NAMES: tuple[str, ...] = (
    *(f"op={o}" for o in OPERATOR_IDS),
    *(f"cat={c}" for c in OP_CATEGORIES),
    *(f"goal={g}" for g in GOAL_KINDS),
    "origin_aux",
    "is_pending",
    "n_inputs",
    "inputs_goal_operand",
    "inputs_goal_operand_frac",
    "inputs_from_aux",
    "inputs_from_derived",
    "inputs_from_last_step",
    "op_uses_in_lineage",
    "depth",
    "aux_count",
    "pending_count",
    "unmet_goals",
    "goal_count",
    "state_heuristic",
    "log_siblings",
    *(f"rel={r}" for r in WITNESS_RELATIONS),
)
FEATURE_DIM = len(FEATURE_NAMES)


def _goal_point_refs(goal: GoalSpec) -> list[Any]:
    out: list[Any] = []
    for v in goal.operands.values():
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, (list, tuple)):
            out.extend(x for x in v if isinstance(x, str))
    return out


def _input_is_goal_operand(state: Any, goal: GoalSpec, oid: str, pts: dict[str, Any], chart_metric: M.Metric) -> bool:
    """Label-free: an input matches a goal operand if it IS a goal point/object, or a line/plane through the goal's point list."""
    obj = state.objects.get(oid)
    if obj is None:
        return False
    refs = [state.resolve_alias(r) for r in _goal_point_refs(goal)]
    if oid in refs:
        return True
    for key in ("line", "line1", "line2", "plane", "plane1", "plane2", "base"):
        ref = goal.operands.get(key)
        if not isinstance(ref, (list, tuple)):
            continue
        gpts = [pts.get(state.resolve_alias(x)) for x in ref if isinstance(x, str)]
        if not gpts or any(p is None for p in gpts):
            continue
        try:
            with M.using(chart_metric):
                if obj.object_kind == "plane3" and len(gpts) >= 3:
                    if all(obj.exact_value.signed_eval(p) == 0 for p in gpts):
                        return True
                elif obj.object_kind == "line3" and len(gpts) == 2:
                    if all(MS.distance_sq_point_line(p, obj.exact_value) == 0 for p in gpts):
                        return True
        except Exception:
            continue
    return False


_OP_IDX: dict[str, int] = {o: i for i, o in enumerate(OPERATOR_IDS)}
_CAT_IDX: dict[str, int] = {c: i for i, c in enumerate(OP_CATEGORIES)}
_GK_IDX: dict[str, int] = {g: i for i, g in enumerate(GOAL_KINDS)}
_REL_IDX: dict[str, int] = {r: i for i, r in enumerate(WITNESS_RELATIONS)}
_BASE_PREFIX_LEN = len(OPERATOR_IDS) + len(OP_CATEGORIES) + len(GOAL_KINDS)
_STATE_SCALAR_IDX = _BASE_PREFIX_LEN + 9
_REL_BASE_IDX = _STATE_SCALAR_IDX + 7


def _count_op_uses(lineage: tuple[str, ...]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for step in lineage:
        op_name = step.split("(", 1)[0]
        counts[op_name] = counts.get(op_name, 0) + 1
    return counts


def _prepare_goal_operand_matcher(
    state: Any,
    goal: GoalSpec | None,
    pts: dict[str, Any],
    chart_metric: M.Metric,
    goal_op_cache: dict[Any, Any] | None = None,
) -> tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]]:
    """Precompute resolved goal point IDs and point tuples once per (state, goal)."""
    if goal is None:
        return frozenset(), ()
    refs = frozenset(state.resolve_alias(r) for r in _goal_point_refs(goal))
    clauses: list[tuple[str, tuple[Any, ...]]] = []
    ops = goal.operands
    for key in ("line", "line1", "line2", "plane", "plane1", "plane2", "base"):
        ref = ops.get(key)
        if not isinstance(ref, (list, tuple)):
            continue
        gpts = [pts.get(state.resolve_alias(x)) for x in ref if isinstance(x, str)]
        if not gpts or any(p is None for p in gpts):
            continue
        if len(gpts) >= 3:
            clauses.append(("plane3", tuple(gpts)))
        elif len(gpts) == 2:
            clauses.append(("line3", tuple(gpts)))
    return refs, tuple(clauses)


def _match_goal_operand(
    obj: Any,
    oid: str,
    prepared: tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]],
    chart_metric: M.Metric,
    goal_op_cache: dict[Any, bool] | None = None,
) -> bool:
    refs, clauses = prepared
    if oid in refs:
        return True
    if obj is None or not clauses:
        return False
    okind = obj.object_kind
    if okind not in ("plane3", "line3"):
        return False
    ckey = (okind, obj.canonical_geom_key, clauses) if goal_op_cache is not None else None
    if goal_op_cache is not None and ckey in goal_op_cache:
        return goal_op_cache[ckey]
    matched = False
    try:
        with M.using(chart_metric):
            if okind == "plane3":
                for ckind, gpts in clauses:
                    if ckind == "plane3" and all(obj.exact_value.signed_eval(p) == 0 for p in gpts):
                        matched = True
                        break
            else:
                for ckind, gpts in clauses:
                    if ckind == "line3" and all(MS.distance_sq_point_line(p, obj.exact_value) == 0 for p in gpts):
                        matched = True
                        break
    except Exception:
        matched = False
    if goal_op_cache is not None and len(goal_op_cache) < 4096:
        goal_op_cache[ckey] = matched
    return matched


def candidate_features_batch(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cands: list[dict[str, Any]],
    *,
    state_heuristic: float,
    goal_op_cache: dict[Any, bool] | None = None,
    n_siblings: int | None = None,
) -> list[list[float]]:
    """Optimized batched feature extraction over siblings; bit-identical to `[candidate_features(...)]`."""
    if not cands:
        return []
    pts = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    last_nid = state.nodes[-1].node_id if state.nodes else None
    rel_kinds = {r[0] for r in state.relations}
    rel_tail = [1.0 if r in rel_kinds else 0.0 for r in WITNESS_RELATIONS]
    op_counts = _count_op_uses(state.lineage)
    depth_f = min(state.depth, 20) / 10.0
    aux_f = min(state.aux_count, 10) / 5.0
    pend_f = min(len(state.pending), 5) / 5.0
    unmet_f = float(len(unmet_goals))
    goals_f = float(len(goals))
    heur_f = min(state_heuristic, 6.0) / 3.0
    log_sib_f = math.log1p(len(cands) if n_siblings is None else n_siblings)
    goal_first = goals[0] if goals else None
    goal_prepared: dict[Any, tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]]] = {}
    objs = state.objects
    last_node_map = state.last_node_by_object
    resolve_alias = state.resolve_alias
    state_goal_memo: dict[tuple[Any, str], bool] = {}

    out: list[list[float]] = []
    for cand in cands:
        op = cand["operator_id"]
        spec = ALL_OPERATOR_SPECS.get(op)
        goal_kind = cand.get("goal_kind")
        prep = goal_prepared.get(goal_kind)
        if prep is None:
            gen_goal = next((g for g in goals if g.goal_kind == goal_kind), goal_first)
            prep = _prepare_goal_operand_matcher(state, gen_goal, pts, chart_metric, goal_op_cache)
            goal_prepared[goal_kind] = prep

        inputs = [resolve_alias(v) for v in cand["inputs"].values() if isinstance(v, str)]
        n_in = len(inputs)
        n_goal = 0
        n_aux = 0
        n_der = 0
        n_last = 0
        for oid in inputs:
            key = (goal_kind, oid)
            is_g = state_goal_memo.get(key)
            obj = objs.get(oid)
            if is_g is None:
                is_g = _match_goal_operand(obj, oid, prep, chart_metric, goal_op_cache)
                state_goal_memo[key] = is_g
            if is_g:
                n_goal += 1
            if obj is not None:
                orig = obj.origin
                if orig == "AUXILIARY_CONSTRUCTION":
                    n_aux += 1
                elif orig == "DERIVED_OBJECT":
                    n_der += 1
            if last_nid is not None and last_node_map.get(oid) == last_nid:
                n_last += 1

        op_uses = op_counts.get(op, 0)
        vec = [0.0] * _BASE_PREFIX_LEN
        oi = _OP_IDX.get(op)
        if oi is not None:
            vec[oi] = 1.0
        ci = _semantic_cat_idx(op, spec, _CAT_IDX)
        if ci is not None:
            vec[len(OPERATOR_IDS) + ci] = 1.0
        gi = _GK_IDX.get(goal_kind) if isinstance(goal_kind, str) else None
        if gi is not None:
            vec[len(OPERATOR_IDS) + len(OP_CATEGORIES) + gi] = 1.0
        vec.extend((
            1.0 if cand.get("origin") == "AUXILIARY_CONSTRUCTION" else 0.0,
            1.0 if cand.get("pending_id") else 0.0,
            n_in / 4.0,
            n_goal / 4.0,
            (n_goal / n_in) if n_in else 0.0,
            n_aux / 4.0,
            n_der / 4.0,
            n_last / 4.0,
            min(op_uses, 4) / 4.0,
            depth_f,
            aux_f,
            pend_f,
            unmet_f,
            goals_f,
            heur_f,
            log_sib_f,
        ))
        vec.extend(rel_tail)
        out.append(vec)
    return out


def candidate_features(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cand: dict[str, Any],
    *,
    n_siblings: int,
    state_heuristic: float,
    memo: dict[Any, Any] | None = None,
) -> list[float]:
    """Label-invariant feature vector for one candidate action (no names, no coordinates, no oracle).

    `memo` (one dict per expanded state) caches the exact goal-operand tests shared by sibling candidates."""
    memo = {} if memo is None else memo
    op = cand["operator_id"]
    spec = ALL_OPERATOR_SPECS.get(op)
    goal_kind = cand.get("goal_kind")
    gen_goal = next((g for g in goals if g.goal_kind == goal_kind), goals[0] if goals else None)
    if "__pts__" not in memo:
        memo["__pts__"] = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
    pts = memo["__pts__"]
    inputs = [state.resolve_alias(v) for v in cand["inputs"].values() if isinstance(v, str)]
    last_nid = state.nodes[-1].node_id if state.nodes else None
    n_in = len(inputs)

    def _is_goal(oid: str) -> bool:
        key = (goal_kind, oid)
        if key not in memo:
            memo[key] = gen_goal is not None and _input_is_goal_operand(state, gen_goal, oid, pts, chart_metric)
        return memo[key]

    n_goal = sum(1 for oid in inputs if _is_goal(oid))
    n_aux = sum(1 for oid in inputs if oid in state.objects and state.objects[oid].origin == "AUXILIARY_CONSTRUCTION")
    n_der = sum(1 for oid in inputs if oid in state.objects and state.objects[oid].origin == "DERIVED_OBJECT")
    n_last = sum(1 for oid in inputs if last_nid is not None and state.last_node_by_object.get(oid) == last_nid)
    op_uses = sum(1 for step in state.lineage if step.startswith(op + "("))
    rel_kinds = {r[0] for r in state.relations}
    vec: list[float] = [1.0 if op == o else 0.0 for o in OPERATOR_IDS]
    eff_cat_name = spec.category if (spec is not None and spec.category in _CAT_IDX) else (
        ALL_OPERATOR_SPECS[_V3_SEMANTIC_ROLE_OP_MAP[op]].category
        if op in _V3_SEMANTIC_ROLE_OP_MAP and _V3_SEMANTIC_ROLE_OP_MAP[op] in ALL_OPERATOR_SPECS
        else None
    )
    vec += [1.0 if eff_cat_name == c else 0.0 for c in OP_CATEGORIES]
    vec += [1.0 if goal_kind == g else 0.0 for g in GOAL_KINDS]
    vec += [
        1.0 if cand.get("origin") == "AUXILIARY_CONSTRUCTION" else 0.0,
        1.0 if cand.get("pending_id") else 0.0,
        n_in / 4.0,
        n_goal / 4.0,
        (n_goal / n_in) if n_in else 0.0,
        n_aux / 4.0,
        n_der / 4.0,
        n_last / 4.0,
        min(op_uses, 4) / 4.0,
        min(state.depth, 20) / 10.0,
        min(state.aux_count, 10) / 5.0,
        min(len(state.pending), 5) / 5.0,
        float(len(unmet_goals)),
        float(len(goals)),
        min(state_heuristic, 6.0) / 3.0,
        math.log1p(n_siblings),
    ]
    vec += [1.0 if r in rel_kinds else 0.0 for r in WITNESS_RELATIONS]
    return vec


def action_id(cand: dict[str, Any]) -> str:
    raw = f"{cand['operator_id']}|{sorted((k, str(v)) for k, v in cand['inputs'].items())}|{cand.get('pending_id')}"
    return "act_" + hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

# ---------------------------------------------------------------------------------------------
# V2 NextGen Feature Schema (`construction-policy-features/2`, 133-dim & validated subsets)
# ---------------------------------------------------------------------------------------------

POLICY_FEATURE_SCHEMA_V2 = "construction-policy-features/2"
# Frozen V2 contract pins (33 operators, 30 goal kinds); RESEARCH_V3_* MUST NOT mutate V2_*.
V2_FROZEN_OPERATOR_COUNT = 33
V2_FROZEN_GOAL_COUNT = 30
V2_OPERATOR_IDS: tuple[str, ...] = tuple(sorted(OPERATOR_SPECS))
V2_OP_CATEGORIES: tuple[str, ...] = tuple(sorted({s.category for s in OPERATOR_SPECS.values()}))
V2_GOAL_KINDS: tuple[str, ...] = tuple(sorted(SUPPORTED_GOAL_KINDS))
assert len(V2_OPERATOR_IDS) == V2_FROZEN_OPERATOR_COUNT
assert len(V2_GOAL_KINDS) == V2_FROZEN_GOAL_COUNT
V2_WITNESS_RELATIONS: tuple[str, ...] = tuple(
    sorted(
        set(WITNESS_RELATIONS)
        | {
            "inscribed_sphere_witness",
            "sphere_plane_circle_witness",
            "sphere_plane_tangent_witness",
            "curved_section_witness",
        }
    )
)

V2_GOAL_REL_CONTRACTS: dict[str, frozenset[str]] = {
    "point_distance": frozenset(),
    "segment_length": frozenset(),
    "distance_point_line": frozenset({"perp_point_line_witness"}),
    "distance_point_plane": frozenset({"perp_point_plane_witness", "perp_line_plane"}),
    "distance_line_plane": frozenset({"distance_transfer_line_to_point", "perp_point_plane_witness"}),
    "distance_planes": frozenset({"perp_point_plane_witness", "perp_line_plane"}),
    "distance_skew_lines": frozenset({"common_perpendicular_witness", "parallel_line_plane", "perp_point_plane_witness"}),
    "angle_lines": frozenset({"parallel_lines", "intersecting_lines_witness"}),
    "angle_line_plane": frozenset({"line_plane_intersection_witness", "perp_point_plane_witness", "line_plane_projection_witness"}),
    "angle_plane_plane": frozenset({"planes_intersection_line", "dihedral_linear_angle_witness", "perp_point_line_witness"}),
    "polygon_area": frozenset(),
    "solid_volume": frozenset({"perp_point_plane_witness"}),
    "construct_section": frozenset({"section_of_solid_plane"}),
    "section_area": frozenset({"section_of_solid_plane"}),
    "circumscribed_sphere_radius": frozenset({"triangle_circumcenter_witness", "perp_line_plane", "circumscribed_sphere_witness"}),
    "circumscribed_sphere_surface_area": frozenset({"triangle_circumcenter_witness", "perp_line_plane", "circumscribed_sphere_witness"}),
    "circumscribed_sphere_volume": frozenset({"triangle_circumcenter_witness", "perp_line_plane", "circumscribed_sphere_witness"}),
    "inscribed_sphere_radius": frozenset({"inscribed_sphere_witness"}),
    "inscribed_sphere_surface_area": frozenset({"inscribed_sphere_witness"}),
    "inscribed_sphere_volume": frozenset({"inscribed_sphere_witness"}),
    "sphere_plane_section_radius": frozenset({"sphere_plane_circle_witness"}),
    "sphere_plane_section_area": frozenset({"sphere_plane_circle_witness"}),
    "sphere_plane_section_circumference": frozenset({"sphere_plane_circle_witness"}),
    "construct_sphere_plane_circle": frozenset({"sphere_plane_circle_witness"}),
    "sphere_plane_tangent_point": frozenset({"sphere_plane_tangent_witness", "perp_point_plane_witness"}),
    "curved_section_area": frozenset({"curved_section_witness"}),
    "construct_curved_section": frozenset({"curved_section_witness"}),
    "construct_intersection_line": frozenset({"planes_intersection_line"}),
    "construct_point": frozenset(),
    "unsupported_goal": frozenset(),
}

# Research V3 semantic-role adapters (preserve V2 pins/hashes untouched while avoiding zero vectors on V3 ops/goals).
_V3_SEMANTIC_ROLE_OP_MAP: dict[str, str] = {
    "op.circumscribed_sphere_cone": "op.circumscribed_sphere_polyhedron",
    "op.circumscribed_sphere_cylinder": "op.circumscribed_sphere_polyhedron",
    "op.inscribed_sphere_cone": "op.inscribed_sphere_polyhedron",
    "op.inscribed_sphere_cylinder": "op.inscribed_sphere_polyhedron",
    "op.derive_cone_subsolid_from_section": "op.curved_solid_plane_section",
}
_V3_SEMANTIC_ROLE_GOAL_MAP: dict[str, str] = {
    "length_ratio": "segment_length",
    "curved_solid_volume": "solid_volume",
    "curved_solid_lateral_area": "polygon_area",
    "curved_solid_surface_area": "polygon_area",
    "curved_section_radius": "curved_section_area",
    "curved_volume_ratio": "curved_section_area",
    "curved_residual_volume": "curved_section_area",
    "curved_circumscribed_sphere_radius": "circumscribed_sphere_radius",
    "curved_circumscribed_sphere_surface_area": "circumscribed_sphere_surface_area",
    "curved_circumscribed_sphere_volume": "circumscribed_sphere_volume",
    "curved_inscribed_sphere_radius": "inscribed_sphere_radius",
    "curved_inscribed_sphere_surface_area": "inscribed_sphere_surface_area",
    "curved_inscribed_sphere_volume": "inscribed_sphere_volume",
}
_ALL_GOAL_REL_CONTRACTS: dict[str, frozenset[str]] = {
    **V2_GOAL_REL_CONTRACTS,
    "length_ratio": frozenset(),
    "curved_solid_volume": frozenset(),
    "curved_solid_lateral_area": frozenset(),
    "curved_solid_surface_area": frozenset(),
    "curved_section_radius": frozenset({"curved_section_witness"}),
    "curved_volume_ratio": frozenset({"curved_section_witness", "derived_cone_subsolid_witness"}),
    "curved_residual_volume": frozenset({"curved_section_witness", "derived_cone_subsolid_witness"}),
    "curved_circumscribed_sphere_radius": frozenset({"circumscribed_sphere_cone_witness", "circumscribed_sphere_cylinder_witness"}),
    "curved_circumscribed_sphere_surface_area": frozenset({"circumscribed_sphere_cone_witness", "circumscribed_sphere_cylinder_witness"}),
    "curved_circumscribed_sphere_volume": frozenset({"circumscribed_sphere_cone_witness", "circumscribed_sphere_cylinder_witness"}),
    "curved_inscribed_sphere_radius": frozenset({"inscribed_sphere_cone_witness", "inscribed_sphere_cylinder_witness"}),
    "curved_inscribed_sphere_surface_area": frozenset({"inscribed_sphere_cone_witness", "inscribed_sphere_cylinder_witness"}),
    "curved_inscribed_sphere_volume": frozenset({"inscribed_sphere_cone_witness", "inscribed_sphere_cylinder_witness"}),
}


def _semantic_cat_idx(op: str, spec: Any, cat_idx_map: Mapping[str, int]) -> int | None:
    if spec is not None and spec.category in cat_idx_map:
        return cat_idx_map[spec.category]
    mapped = _V3_SEMANTIC_ROLE_OP_MAP.get(op)
    if mapped is not None:
        mspec = ALL_OPERATOR_SPECS.get(mapped)
        if mspec is not None and mspec.category in cat_idx_map:
            return cat_idx_map[mspec.category]
    return None

V2_BASE_CAND_SCALARS: tuple[str, ...] = (
    "origin_aux",
    "is_pending",
    "n_inputs",
    "inputs_goal_operand",
    "inputs_goal_operand_frac",
    "inputs_from_aux",
    "inputs_from_derived",
    "inputs_from_last_step",
    "op_uses_in_lineage",
)
V2_STATE_SCALARS: tuple[str, ...] = (
    "depth",
    "aux_count",
    "pending_count",
    "unmet_goals",
    "goal_count",
    "state_heuristic",
    "log_siblings",
)
V2_G1_NAMES: tuple[str, ...] = (
    "g1_all_inputs_goal_operand",
    "g1_cand_rel_overlaps_unmet_goal",
    "g1_inputs_on_target_plane_frac",
    "g1_inputs_on_target_line_frac",
    "g1_inputs_already_perp_goal",
    "g1_apex_base_bridge_binding",
)
V2_G2_NAMES: tuple[str, ...] = (
    "g2_bound_inputs_perp_degree",
    "g2_bound_inputs_incidence_degree",
    "g2_inputs_pairwise_related",
    "g2_inputs_canonical_use_count",
    "g2_novel_rel_for_inputs",
    "g2_same_op_sibling_count",
    "g2_bound_inputs_rel_degree",
    "g2_slot0_rel_deg_diff",
    "g2_slot0_perp_deg_diff",
    "g2_slot0_perp_lp_diff",
    "g2_slot0_on_plane_diff",
)
V2_G3_NAMES: tuple[str, ...] = (
    "g3_inputs_max_birth_depth",
    "g3_inputs_mean_birth_depth",
    "g3_top_pending_exact_match",
    "g3_canonical_input_tuple_unseen",
    "g3_inputs_share_derived_parent",
    "g3_slot0_birth_depth_diff",
)
V2_G4_NAMES: tuple[str, ...] = (
    "g4_op_estimated_cost_norm",
    "g4_aux_budget_impact",
    "g4_remaining_depth_frac",
    "g4_uniform_sibling_prior",
    "g4_shared_unmet_goals_count",
    "g4_unmet_goals_ratio",
)

V2_FEATURE_NAMES: tuple[str, ...] = (
    *(f"op={o}" for o in V2_OPERATOR_IDS),
    *(f"cat={c}" for c in V2_OP_CATEGORIES),
    *(f"goal={g}" for g in V2_GOAL_KINDS),
    *V2_BASE_CAND_SCALARS,
    *V2_STATE_SCALARS,
    *(f"rel={r}" for r in V2_WITNESS_RELATIONS),
    *V2_G1_NAMES,
    *V2_G2_NAMES,
    *V2_G3_NAMES,
    *V2_G4_NAMES,
)
V2_FEATURE_DIM = len(V2_FEATURE_NAMES)
V2_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V2_FEATURE_NAMES)}

_V2_OP_IDX: dict[str, int] = {o: i for i, o in enumerate(V2_OPERATOR_IDS)}
_V2_CAT_IDX: dict[str, int] = {c: i for i, c in enumerate(V2_OP_CATEGORIES)}
_V2_GK_IDX: dict[str, int] = {g: i for i, g in enumerate(V2_GOAL_KINDS)}
_V2_REL_IDX: dict[str, int] = {r: i for i, r in enumerate(V2_WITNESS_RELATIONS)}
_V2_CAT_OFF = len(V2_OPERATOR_IDS)
_V2_GK_OFF = _V2_CAT_OFF + len(V2_OP_CATEGORIES)
_V2_BASE_PREFIX_LEN = _V2_GK_OFF + len(V2_GOAL_KINDS)
_V2_STATE_SCALAR_IDX = _V2_BASE_PREFIX_LEN + len(V2_BASE_CAND_SCALARS)
_V2_REL_BASE_IDX = _V2_STATE_SCALAR_IDX + len(V2_STATE_SCALARS)
_V2_G1_BASE = _V2_REL_BASE_IDX + len(V2_WITNESS_RELATIONS)
_V2_G2_BASE = _V2_G1_BASE + len(V2_G1_NAMES)
_V2_G3_BASE = _V2_G2_BASE + len(V2_G2_NAMES)
_V2_G4_BASE = _V2_G3_BASE + len(V2_G3_NAMES)


def operator_contract_hash_v2() -> str:
    """Identity of Cycle 3 / V2 33-operator, 30-goal action space."""
    payload = {
        "operators": [
            [oid, OPERATOR_SPECS[oid].category, list(OPERATOR_SPECS[oid].input_types), list(OPERATOR_SPECS[oid].output_types)]
            for oid in V2_OPERATOR_IDS
        ],
        "goal_kinds": list(V2_GOAL_KINDS),
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _safe_plane_key_pts(pvals: list[Any]) -> str | None:
    from .objects import canonical_plane_key

    try:
        return canonical_plane_key(E.Plane3.through(pvals[0], pvals[1], pvals[2]))
    except Exception:
        return None


def _safe_line_key_pts(pvals: list[Any]) -> str | None:
    from .objects import canonical_line_key

    try:
        return canonical_line_key(E.Line3.through(pvals[0], pvals[1]))
    except Exception:
        return None


def _compute_v2_goal_targets(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    pts: dict[str, Any],
) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    objs = state.objects
    resolve = state.resolve_alias
    tpl: set[str] = set()
    tln: set[str] = set()
    urel: set[str] = set()
    with M.using(chart_metric):
        for ug in (unmet_goals or list(goals)):
            urel.update(_ALL_GOAL_REL_CONTRACTS.get(ug.goal_kind, frozenset()))
            for k in ("plane", "plane1", "plane2", "base"):
                ref = ug.operands.get(k)
                if isinstance(ref, str) and resolve(ref) in objs and objs[resolve(ref)].object_kind == "plane3":
                    tpl.add(objs[resolve(ref)].canonical_geom_key)
                elif isinstance(ref, (list, tuple)) and len(ref) >= 3:
                    pvals = [pts.get(resolve(x)) for x in ref[:3] if isinstance(x, str)]
                    if len(pvals) == 3 and all(p is not None for p in pvals):
                        pk = _safe_plane_key_pts(pvals)
                        if pk:
                            tpl.add(pk)
            for k in ("line", "line1", "line2"):
                ref = ug.operands.get(k)
                if isinstance(ref, str) and resolve(ref) in objs and objs[resolve(ref)].object_kind == "line3":
                    tln.add(objs[resolve(ref)].canonical_geom_key)
                elif isinstance(ref, (list, tuple)) and len(ref) == 2:
                    pvals = [pts.get(resolve(x)) for x in ref if isinstance(x, str)]
                    if len(pvals) == 2 and all(p is not None for p in pvals):
                        lk = _safe_line_key_pts(pvals)
                        if lk:
                            tln.add(lk)
    return frozenset(tpl), frozenset(tln), frozenset(urel)


def _compute_v2_state_topology(
    state: Any,
    *,
    need_nodes: bool = True,
) -> dict[str, Any]:
    objs = state.objects
    resolve = state.resolve_alias
    perp_deg: dict[str, int] = collections.Counter()
    perp_lp_deg: dict[str, int] = collections.Counter()
    inc_deg: dict[str, int] = collections.Counter()
    rel_pairs_by_ck: dict[str, set[str]] = collections.defaultdict(set)
    rel_kinds_by_ck: dict[str, set[str]] = collections.defaultdict(set)
    on_plane_pairs: set[tuple[str, str]] = set()
    on_line_pairs: set[tuple[str, str]] = set()
    perp_pairs: set[tuple[str, str]] = set()
    rel_kinds_present: set[str] = set()

    for rk, rops in state.relations:
        rel_kinds_present.add(rk)
        for ok in rops:
            rel_kinds_by_ck[ok].add(rk)
        for i in range(len(rops)):
            for j in range(i + 1, len(rops)):
                rel_pairs_by_ck[rops[i]].add(rops[j])
                rel_pairs_by_ck[rops[j]].add(rops[i])
        if rk.startswith("perp_"):
            for ok in rops:
                perp_deg[ok] += 1
            if rk == "perp_line_plane":
                for ok in rops:
                    perp_lp_deg[ok] += 1
            if len(rops) >= 2:
                perp_pairs.add((rops[0], rops[1]))
                perp_pairs.add((rops[1], rops[0]))
        if rk in ("point_on_line", "point_on_plane", "line_in_plane"):
            for ok in rops:
                inc_deg[ok] += 1
            if rk in ("point_on_plane", "line_in_plane") and len(rops) >= 2:
                on_plane_pairs.add((rops[0], rops[1]))
            elif rk == "point_on_line" and len(rops) >= 2:
                on_line_pairs.add((rops[0], rops[1]))
    on_pl_deg = collections.Counter(ck for ck, _plk in on_plane_pairs)

    node_depth_by_oid: dict[str, int] = {}
    node_use_by_ck: dict[str, int] = collections.Counter()
    seen_op_input_cks: set[tuple[str, tuple[str, ...]]] = set()
    if need_nodes:
        for nd in state.nodes:
            nd_d = 0 if nd.node_type == "GIVEN" else max((node_depth_by_oid.get(i, 0) for i in nd.input_object_ids), default=0) + 1
            for ooid in nd.output_objects:
                node_depth_by_oid[ooid] = nd_d
            if nd.node_type != "GIVEN" and nd.producing_operation_id:
                in_cks_n = tuple(sorted(objs[resolve(i)].canonical_geom_key for i in nd.input_object_ids if resolve(i) in objs))
                seen_op_input_cks.add((nd.producing_operation_id, in_cks_n))
            for i in nd.input_object_ids:
                ri = resolve(i)
                if ri in objs:
                    node_use_by_ck[objs[ri].canonical_geom_key] += 1

    return {
        "rel_kinds_present": rel_kinds_present,
        "perp_deg": perp_deg,
        "perp_lp_deg": perp_lp_deg,
        "inc_deg": inc_deg,
        "on_pl_deg": on_pl_deg,
        "rel_pairs_by_ck": rel_pairs_by_ck,
        "rel_kinds_by_ck": rel_kinds_by_ck,
        "on_plane_pairs": on_plane_pairs,
        "on_line_pairs": on_line_pairs,
        "perp_pairs": perp_pairs,
        "node_depth_by_oid": node_depth_by_oid,
        "node_use_by_ck": node_use_by_ck,
        "seen_op_input_cks": seen_op_input_cks,
    }


def _compute_v2_unmet_goal_matcher(
    state: Any,
    unmet_goals: list[GoalSpec],
    pts: dict[str, Any],
    chart_metric: M.Metric,
    goal_op_cache: dict[Any, bool] | None,
) -> dict[str, list[tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]]]]:
    by_gk: dict[str, list[Any]] = collections.defaultdict(list)
    for ug in unmet_goals:
        by_gk[ug.goal_kind].append(_prepare_goal_operand_matcher(state, ug, pts, chart_metric, goal_op_cache))
    return by_gk


def candidate_features_v2_batch(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cands: list[dict[str, Any]],
    *,
    state_heuristic: float,
    goal_op_cache: dict[Any, bool] | None = None,
    n_siblings: int | None = None,
    active_cols: tuple[int, ...] | None = None,
) -> list[list[float]]:
    """Compute strictly pre-execution, vertex-label & metric-chart invariant `construction-policy-features/2` vectors (133 dims or slice)."""
    if not cands:
        return []
    objs = state.objects
    pts = {oid: o.exact_value for oid, o in objs.items() if o.object_kind == "point3"}
    resolve = state.resolve_alias
    topo = _compute_v2_state_topology(state, need_nodes=True)
    target_plane_keys, target_line_keys, unmet_rel_targets = _compute_v2_goal_targets(
        state, chart_metric, goals, unmet_goals, pts
    )
    target_both_keys = target_plane_keys | target_line_keys

    last_nid = state.nodes[-1].node_id if state.nodes else None
    last_node_map = state.last_node_by_object
    op_counts = _count_op_uses(state.lineage)
    sib_n = len(cands) if n_siblings is None else n_siblings
    rel_tail = [1.0 if r in topo["rel_kinds_present"] else 0.0 for r in V2_WITNESS_RELATIONS]
    state_scalars = (
        min(state.depth, 20) / 10.0,
        min(state.aux_count, 10) / 5.0,
        min(len(state.pending), 5) / 5.0,
        float(len(unmet_goals)),
        float(len(goals)),
        min(state_heuristic, 6.0) / 3.0,
        math.log1p(sib_n),
    )

    op_sib_counts = collections.Counter(c["operator_id"] for c in cands)
    goal_first = goals[0] if goals else None
    goal_prepared: dict[Any, tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]]] = {}
    unmet_preps = [_prepare_goal_operand_matcher(state, ug, pts, chart_metric, goal_op_cache) for ug in unmet_goals]
    state_goal_memo: dict[tuple[Any, str], bool] = {}

    perp_deg = topo["perp_deg"]
    perp_lp_deg = topo["perp_lp_deg"]
    inc_deg = topo["inc_deg"]
    on_pl_deg = topo["on_pl_deg"]
    rel_pairs_by_ck = topo["rel_pairs_by_ck"]
    rel_kinds_by_ck = topo["rel_kinds_by_ck"]
    on_plane_pairs = topo["on_plane_pairs"]
    on_line_pairs = topo["on_line_pairs"]
    perp_pairs = topo["perp_pairs"]
    node_depth_by_oid = topo["node_depth_by_oid"]
    node_use_by_ck = topo["node_use_by_ck"]
    seen_op_input_cks = topo["seen_op_input_cks"]

    top_pending_id = state.pending[0].req_id if state.pending else None
    n_cands_f = float(max(1, len(cands)))
    rem_d_frac = max(0, 8 - state.depth) / 8.0
    sib_prior = 1.0 / n_cands_f
    unmet_ratio = len(unmet_goals) / float(max(1, len(goals)))

    out: list[list[float]] = []
    for cand in cands:
        op = cand["operator_id"]
        spec = ALL_OPERATOR_SPECS.get(op)
        gk = cand.get("goal_kind")
        prep = goal_prepared.get(gk)
        if prep is None:
            gen_goal = next((g for g in goals if g.goal_kind == gk), goal_first)
            prep = _prepare_goal_operand_matcher(state, gen_goal, pts, chart_metric, goal_op_cache)
            goal_prepared[gk] = prep

        # Fixed slot ordering guarantees canonical vertex-label permutation invariance
        slot_items = [(k, resolve(v)) for k, v in sorted(cand["inputs"].items()) if isinstance(v, str)]
        all_inputs = [oid for _, oid in slot_items]
        in_oids = [oid for oid in all_inputs if oid in objs]
        in_cks = [objs[oid].canonical_geom_key for oid in in_oids]
        n_base = len(all_inputs)
        n_in_div = max(1, len(in_oids))

        n_goal = 0
        n_aux = 0
        n_der = 0
        n_last = 0
        has_given = False
        for oid in all_inputs:
            key = (gk, oid)
            is_g = state_goal_memo.get(key)
            obj = objs.get(oid)
            if is_g is None:
                is_g = _match_goal_operand(obj, oid, prep, chart_metric, goal_op_cache)
                state_goal_memo[key] = is_g
            if is_g:
                n_goal += 1
            if obj is not None:
                orig = obj.origin
                if orig == "AUXILIARY_CONSTRUCTION":
                    n_aux += 1
                elif orig == "DERIVED_OBJECT":
                    n_der += 1
                elif orig == "GIVEN_OBJECT":
                    has_given = True
            if last_nid is not None and last_node_map.get(oid) == last_nid:
                n_last += 1

        vec = [0.0] * _V2_BASE_PREFIX_LEN
        oi = _V2_OP_IDX.get(op)
        if oi is not None:
            vec[oi] = 1.0
        ci = _semantic_cat_idx(op, spec, _V2_CAT_IDX)
        if ci is not None:
            vec[_V2_CAT_OFF + ci] = 1.0
        gi = _V2_GK_IDX.get(gk) if isinstance(gk, str) else None
        if gi is not None:
            vec[_V2_GK_OFF + gi] = 1.0

        is_aux_orig = cand.get("origin") == "AUXILIARY_CONSTRUCTION"
        op_uses = op_counts.get(op, 0)
        vec.extend((
            1.0 if is_aux_orig else 0.0,
            1.0 if cand.get("pending_id") else 0.0,
            n_base / 4.0,
            n_goal / 4.0,
            (n_goal / n_base) if n_base else 0.0,
            n_aux / 4.0,
            n_der / 4.0,
            n_last / 4.0,
            min(op_uses, 4) / 4.0,
        ))
        vec.extend(state_scalars)
        vec.extend(rel_tail)

        # G1 Goal-Conditioned
        derived_rels = set(spec.derived_relationships) if spec else set()
        g1_all_goal = 1.0 if (in_oids and n_goal == len(in_oids)) else 0.0
        g1_rel_overlap = 1.0 if (derived_rels & unmet_rel_targets) else 0.0
        n_on_pl = sum(1 for ck in in_cks if any((ck, tplk) in on_plane_pairs or ck == tplk for tplk in target_plane_keys))
        n_on_ln = sum(1 for ck in in_cks if any((ck, tlnk) in on_line_pairs or ck == tlnk for tlnk in target_line_keys))
        g1_on_pl_frac = n_on_pl / n_in_div
        g1_on_ln_frac = n_on_ln / n_in_div
        g1_already_perp = 1.0 if any((ck, tk) in perp_pairs for ck in in_cks for tk in target_both_keys) else 0.0
        g1_bridge = 1.0 if (0 < n_goal < len(in_oids) and has_given) else 0.0

        # G2 Structural Topology & Canonical Slot Asymmetry
        g2_perp_deg = min(6, sum(perp_deg[ck] for ck in in_cks)) / 6.0
        g2_inc_deg = min(12, sum(inc_deg[ck] for ck in in_cks)) / 12.0
        g2_pair_rel = 1.0 if any(in_cks[j] in rel_pairs_by_ck[in_cks[i]] for i in range(len(in_cks)) for j in range(i + 1, len(in_cks))) else 0.0
        g2_use_cnt = min(6.0, sum(node_use_by_ck[ck] for ck in in_cks) / n_in_div) / 6.0
        g2_novel_rel = 1.0 if (derived_rels and not all(any(rk in rel_kinds_by_ck[ck] for ck in in_cks) for rk in derived_rels)) else 0.0
        g2_sib_same_op = min(12, op_sib_counts[op]) / 12.0
        g2_rel_deg = min(30, sum(len(rel_pairs_by_ck[ck]) for ck in in_cks)) / 30.0
        if len(in_cks) >= 2:
            ck0, ck1 = in_cks[0], in_cks[1]
            g2_s0_rel = max(-1.0, min(1.0, (len(rel_pairs_by_ck[ck0]) - len(rel_pairs_by_ck[ck1])) / 12.0))
            g2_s0_perp = max(-1.0, min(1.0, (perp_deg[ck0] - perp_deg[ck1]) / 6.0))
            g2_s0_plp = max(-1.0, min(1.0, (perp_lp_deg[ck0] - perp_lp_deg[ck1]) / 4.0))
            g2_s0_onpl = max(-1.0, min(1.0, (on_pl_deg[ck0] - on_pl_deg[ck1]) / 6.0))
        else:
            g2_s0_rel = g2_s0_perp = g2_s0_plp = g2_s0_onpl = 0.0

        # G3 Construction DAG Dependency
        b_depths = [node_depth_by_oid.get(oid, 0) for oid in in_oids]
        g3_max_d = min(8, max(b_depths, default=0)) / 8.0
        g3_mean_d = min(8.0, sum(b_depths) / n_in_div) / 8.0
        g3_top_pend = 1.0 if (top_pending_id is not None and cand.get("pending_id") == top_pending_id) else 0.0
        g3_unseen_tuple = 0.0 if (op, tuple(sorted(in_cks))) in seen_op_input_cks else 1.0
        sup_parents = [objs[oid].supporting_node_id for oid in in_oids if objs[oid].origin != "GIVEN_OBJECT" and objs[oid].supporting_node_id]
        g3_shared_parent = 1.0 if len(sup_parents) >= 2 and len(sup_parents) > len(set(sup_parents)) else 0.0
        g3_s0_depth = max(-1.0, min(1.0, (b_depths[0] - b_depths[1]) / 8.0)) if len(b_depths) >= 2 else 0.0

        # G4 Cost, Budget & Multi-Goal Coordination
        est_c = spec.estimated_cost if spec else 1.0
        g4_cost = min(3.0, est_c) / 3.0
        g4_aux = min(6, state.aux_count + 1) / 6.0 if is_aux_orig else 0.0
        shared_hits = 0
        if len(unmet_preps) >= 2:
            for up in unmet_preps:
                if any(_match_goal_operand(objs[oid], oid, up, chart_metric, goal_op_cache) for oid in in_oids):
                    shared_hits += 1
        elif cand.get("shared_multi_goal"):
            shared_hits = 2
        g4_shared_goals = min(3, shared_hits) / 3.0

        vec.extend((
            g1_all_goal, g1_rel_overlap, g1_on_pl_frac, g1_on_ln_frac, g1_already_perp, g1_bridge,
            g2_perp_deg, g2_inc_deg, g2_pair_rel, g2_use_cnt, g2_novel_rel, g2_sib_same_op,
            g2_rel_deg, g2_s0_rel, g2_s0_perp, g2_s0_plp, g2_s0_onpl,
            g3_max_d, g3_mean_d, g3_top_pend, g3_unseen_tuple, g3_shared_parent, g3_s0_depth,
            g4_cost, g4_aux, rem_d_frac, sib_prior, g4_shared_goals, unmet_ratio,
        ))
        out.append([vec[i] for i in active_cols] if active_cols is not None else vec)
    return out


def build_v2_feature_manifest() -> list[dict[str, Any]]:
    """Return metadata catalog for all 133 `construction-policy-features/2` dimensions."""
    entries: list[dict[str, Any]] = []
    for idx, name in enumerate(V2_FEATURE_NAMES):
        if idx < _V2_CAT_OFF:
            grp, lvl, metric_dep = "v2_op_onehot", "candidate", False
        elif idx < _V2_GK_OFF:
            grp, lvl, metric_dep = "v2_cat_onehot", "candidate", False
        elif idx < _V2_BASE_PREFIX_LEN:
            grp, lvl, metric_dep = "v2_goal_onehot", "state_goal", False
        elif idx < _V2_STATE_SCALAR_IDX:
            grp, lvl, metric_dep = "v2_cand_scalars", "candidate", name in ("inputs_goal_operand", "inputs_goal_operand_frac")
        elif idx < _V2_REL_BASE_IDX:
            grp, lvl, metric_dep = "v2_state_scalars", "state", name == "state_heuristic"
        elif idx < _V2_G1_BASE:
            grp, lvl, metric_dep = "v2_witness_rel", "state", False
        elif idx < _V2_G2_BASE:
            grp, lvl, metric_dep = "G1_goal_conditioned", "candidate", name == "g1_all_inputs_goal_operand"
        elif idx < _V2_G3_BASE:
            grp, lvl, metric_dep = "G2_structural_topology", "candidate", False
        elif idx < _V2_G4_BASE:
            grp, lvl, metric_dep = "G3_dag_dependency", "candidate", False
        else:
            grp, lvl, metric_dep = "G4_cost_and_multigoal", "state_candidate", False
        entries.append({
            "index": idx,
            "name": name,
            "group": grp,
            "level": lvl,
            "available_pre_execution": True,
            "metric_dependent": metric_dep,
            "vertex_label_invariant": True,
        })
    return entries


# ---------------------------------------------------------------------------------------------
# V3 Dependency-Aware & Metric-Incidence Feature Schema (`construction-policy-features/3`)
# ---------------------------------------------------------------------------------------------

POLICY_FEATURE_SCHEMA_V3 = "construction-policy-features/3"
V3_G5_NAMES: tuple[str, ...] = (
    "v3_cand_enables_unmet_goal_prereq",
    "v3_seg_gram_right_angle_subtended_frac",
    "v3_seg_midpoint_on_aux_line",
    "v3_shared_unmet_goal_prereq_score",
    "v3_reuses_verified_perp_or_parallel",
    "v3_cand_redundant_with_state",
    "v3_unmet_prereq_gap_norm",
    "v3_cand_multi_goal_bridge",
)
V3_FEATURE_NAMES: tuple[str, ...] = (*V2_FEATURE_NAMES, *V3_G5_NAMES)
V3_FEATURE_DIM = len(V3_FEATURE_NAMES)
V3_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V3_FEATURE_NAMES)}
_V3_G5_BASE = V2_FEATURE_DIM


def _prepare_v3_g5_state(
    state: Any,
    pts: dict[str, Any],
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    rel_kinds_present: set[str],
    unmet_rel_targets: frozenset[str],
    chart_metric: M.Metric,
    goal_op_cache: dict[Any, bool] | None,
    *,
    need_given_pts: bool = True,
    need_aux_lines: bool = True,
    need_shared_prereq: bool = True,
    need_gap: bool = True,
) -> dict[str, Any]:
    objs = state.objects
    given_pts = [(pid, pval) for pid, pval in pts.items() if pid in objs and objs[pid].origin == "GIVEN_OBJECT"] if need_given_pts else []
    aux_lines = [o.exact_value for o in objs.values() if o.object_kind == "line3" and o.origin != "GIVEN_OBJECT"] if need_aux_lines else []
    ug_list = unmet_goals or list(goals)
    gap_norm = 0.0
    if need_gap and ug_list:
        ratios = []
        for ug in ug_list:
            req = _ALL_GOAL_REL_CONTRACTS.get(ug.goal_kind, frozenset())
            ratios.append((len(req - rel_kinds_present) / len(req)) if req else 0.0)
        gap_norm = sum(ratios) / len(ratios)
    mg_goal_preps: list[tuple[frozenset[str], Any]] = []
    if need_shared_prereq and len(unmet_goals) >= 2:
        for ug in unmet_goals:
            mg_goal_preps.append((
                _ALL_GOAL_REL_CONTRACTS.get(ug.goal_kind, frozenset()),
                _prepare_goal_operand_matcher(state, ug, pts, chart_metric, goal_op_cache),
            ))
    return {
        "given_pts": given_pts,
        "aux_lines": aux_lines,
        "missing_rel_targets": unmet_rel_targets - rel_kinds_present,
        "gap_norm": gap_norm,
        "mg_goal_preps": mg_goal_preps,
        "n_unmet": len(unmet_goals),
    }


def _compute_v3_g5_vals(
    g5_ctx: dict[str, Any],
    cand: dict[str, Any],
    objs: Mapping[str, Any],
    pts: dict[str, Any],
    in_oids: list[str],
    in_cks: list[str],
    derived_rels: set[str],
    has_given: bool,
    perp_deg: Mapping[str, int],
    rel_kinds_by_ck: Mapping[str, set[str]],
    chart_metric: M.Metric,
    goal_op_cache: dict[Any, bool] | None,
    *,
    flags: tuple[bool, ...] = (True,) * 8,
) -> tuple[float, ...]:
    f0, f1, f2, f3, f4, f5, f6, f7 = flags
    v0 = 1.0 if (f0 and derived_rels and (derived_rels & g5_ctx["missing_rel_targets"])) else 0.0

    v1 = 0.0
    v2 = 0.0
    if f1 or f2:
        pt_in = [oid for oid in in_oids if oid in pts]
        if len(pt_in) == 2 and pt_in[0] != pt_in[1]:
            oid_a, oid_b = pt_in[0], pt_in[1]
            pa, pb = pts[oid_a], pts[oid_b]
            with M.using(chart_metric):
                if f1:
                    gpts = g5_ctx["given_pts"]
                    right_hits = total_other = 0
                    for gpid, pw in gpts:
                        if gpid == oid_a or gpid == oid_b:
                            continue
                        total_other += 1
                        if M.dot(pw - pa, pw - pb) == 0:
                            right_hits += 1
                    if total_other > 0:
                        v1 = right_hits / float(total_other)
                if f2 and g5_ctx["aux_lines"]:
                    mid = (pa + pb).scale(Fraction(1, 2))
                    if any(MS.distance_sq_point_line(mid, ln) == 0 for ln in g5_ctx["aux_lines"]):
                        v2 = 1.0

    v3 = 0.0
    if (f3 or f7) and g5_ctx["n_unmet"] >= 2:
        hits = 0
        for req_rels, up in g5_ctx["mg_goal_preps"]:
            if (derived_rels & req_rels) or any(_match_goal_operand(objs[oid], oid, up, chart_metric, goal_op_cache) for oid in in_oids):
                hits += 1
        v3 = min(3, hits) / 3.0

    v4 = 1.0 if (f4 and any(perp_deg.get(ck, 0) > 0 or any(rk.startswith("parallel_") for rk in rel_kinds_by_ck.get(ck, ())) for ck in in_cks)) else 0.0
    v5 = 1.0 if (f5 and cand.get("pending_id") is None and derived_rels and all(any(rk in rel_kinds_by_ck.get(ck, ()) for ck in in_cks) for rk in derived_rels)) else 0.0
    v6 = g5_ctx["gap_norm"] if f6 else 0.0
    v7 = 1.0 if (f7 and g5_ctx["n_unmet"] >= 2 and has_given and (bool(cand.get("shared_multi_goal")) or v3 >= (2.0 / 3.0) - 1e-9)) else 0.0
    return (v0, v1, v2, v3, v4, v5, v6, v7)


def candidate_features_v3_batch(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cands: list[dict[str, Any]],
    *,
    state_heuristic: float,
    goal_op_cache: dict[Any, bool] | None = None,
    n_siblings: int | None = None,
    active_cols: tuple[int, ...] | None = None,
) -> list[list[float]]:
    """Compute strictly pre-execution, label-invariant `construction-policy-features/3` vectors (141 full or subset)."""
    if not cands:
        return []
    v2_vecs = candidate_features_v2_batch(
        state, chart_metric, goals, unmet_goals, cands,
        state_heuristic=state_heuristic, goal_op_cache=goal_op_cache, n_siblings=n_siblings, active_cols=None,
    )
    objs = state.objects
    pts = {oid: o.exact_value for oid, o in objs.items() if o.object_kind == "point3"}
    resolve = state.resolve_alias
    topo = _compute_v2_state_topology(state, need_nodes=False)
    _, _, unmet_rel_targets = _compute_v2_goal_targets(state, chart_metric, goals, unmet_goals, pts)
    g5_ctx = _prepare_v3_g5_state(
        state, pts, goals, unmet_goals, topo["rel_kinds_present"], unmet_rel_targets, chart_metric, goal_op_cache,
    )
    out: list[list[float]] = []
    for cand, v2 in zip(cands, v2_vecs):
        spec = ALL_OPERATOR_SPECS.get(cand["operator_id"])
        derived_rels = set(spec.derived_relationships) if spec else set()
        in_oids = [resolve(v) for _, v in sorted(cand["inputs"].items()) if isinstance(v, str)]
        in_oids = [oid for oid in in_oids if oid in objs]
        in_cks = [objs[oid].canonical_geom_key for oid in in_oids]
        has_given = any(objs[oid].origin == "GIVEN_OBJECT" for oid in in_oids)
        g5 = _compute_v3_g5_vals(
            g5_ctx, cand, objs, pts, in_oids, in_cks, derived_rels, has_given,
            topo["perp_deg"], topo["rel_kinds_by_ck"], chart_metric, goal_op_cache,
        )
        full = v2 + list(g5)
        out.append([full[i] for i in active_cols] if active_cols is not None else full)
    return out


def build_v3_feature_manifest() -> list[dict[str, Any]]:
    """Return metadata catalog for all 141 `construction-policy-features/3` dimensions."""
    entries = build_v2_feature_manifest()
    for offset, name in enumerate(V3_G5_NAMES):
        entries.append({
            "index": _V3_G5_BASE + offset,
            "name": name,
            "group": "G5_long_horizon_and_metric_incidence",
            "level": "candidate",
            "available_pre_execution": True,
            "metric_dependent": name in (
                "v3_seg_gram_right_angle_subtended_frac",
                "v3_seg_midpoint_on_aux_line",
                "v3_shared_unmet_goal_prereq_score",
                "v3_cand_multi_goal_bridge",
            ),
            "vertex_label_invariant": True,
        })
    return entries


# ---------------------------------------------------------------------------------------------
# V4 feature schema: construction-policy-features/4 (V3 141 + G6 prerequisite composition 10 = 151)
# + ID-free V4_RELATIONAL view (88 dims excluding `op=*` and `goal=*`)
# ---------------------------------------------------------------------------------------------

POLICY_FEATURE_SCHEMA_V4 = "construction-policy-features/4"
V4_G6_NAMES: tuple[str, ...] = GROUP_G6_PREREQ_FEATURE_NAMES
V4_FEATURE_NAMES: tuple[str, ...] = (*V3_FEATURE_NAMES, *V4_G6_NAMES)
V4_FEATURE_DIM = len(V4_FEATURE_NAMES)
V4_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V4_FEATURE_NAMES)}
_V4_G6_BASE = V3_FEATURE_DIM
V4_RELATIONAL_FEATURE_NAMES: tuple[str, ...] = tuple(
    name for name in V4_FEATURE_NAMES if not name.startswith("op=") and not name.startswith("goal=")
)
V4_RELATIONAL_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V4_RELATIONAL_FEATURE_NAMES)}


def candidate_features_v4_batch(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cands: list[dict[str, Any]],
    *,
    state_heuristic: float,
    goal_op_cache: dict[Any, bool] | None = None,
    n_siblings: int | None = None,
    active_cols: tuple[int, ...] | None = None,
) -> list[list[float]]:
    """Compute strictly pre-execution, label-invariant `construction-policy-features/4` vectors (151 full or subset)."""
    if not cands:
        return []
    v3_vecs = candidate_features_v3_batch(
        state,
        chart_metric,
        goals,
        unmet_goals,
        cands,
        state_heuristic=state_heuristic,
        goal_op_cache=goal_op_cache,
        n_siblings=n_siblings,
        active_cols=None,
    )
    active_g = tuple(unmet_goals) if unmet_goals else goals
    prereq_plan = build_prerequisite_plan_for_goals(state, active_g)
    out: list[list[float]] = []
    for cand, v3 in zip(cands, v3_vecs):
        g6 = extract_prereq_compositional_features(state, cand, active_g, prereq_plan)
        full = v3 + g6
        out.append([full[i] for i in active_cols] if active_cols is not None else full)
    return out


def build_v4_feature_manifest() -> list[dict[str, Any]]:
    """Return metadata catalog for all 151 `construction-policy-features/4` dimensions."""
    entries = build_v3_feature_manifest()
    for offset, name in enumerate(V4_G6_NAMES):
        entries.append({
            "index": _V4_G6_BASE + offset,
            "name": name,
            "group": "G6_prerequisite_and_compositional",
            "level": "candidate",
            "available_pre_execution": True,
            "metric_dependent": False,
            "vertex_label_invariant": True,
        })
    return entries



# ---------------------------------------------------------------------------------------------
# V5 Multi-Objective Stage-Aware Feature Schema (`construction-policy-features/5`, 161d & 98d rel)
# ---------------------------------------------------------------------------------------------

POLICY_FEATURE_SCHEMA_V5 = "construction-policy-features/5"
V5_G7_NAMES: tuple[str, ...] = (
    "v5_is_stage_b",
    "v5_plans_found_ratio",
    "v5_remaining_plans_norm",
    "v5_budget_exp_remaining_frac",
    "v5_cand_op_seen_in_accepted",
    "v5_cand_op_freq_in_accepted",
    "v5_cand_novel_op_vs_accepted",
    "v5_cand_novel_method_family_proxy",
    "v5_cand_shared_prereq_unmet_ratio",
    "v5_multi_plan_requested",
)
V5_FEATURE_NAMES: tuple[str, ...] = (*V4_FEATURE_NAMES, *V5_G7_NAMES)
V5_FEATURE_DIM = len(V5_FEATURE_NAMES)
V5_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V5_FEATURE_NAMES)}
_V5_G7_BASE = V4_FEATURE_DIM
V5_RELATIONAL_FEATURE_NAMES: tuple[str, ...] = tuple(
    name for name in V5_FEATURE_NAMES if not name.startswith("op=") and not name.startswith("goal=")
)
V5_RELATIONAL_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V5_RELATIONAL_FEATURE_NAMES)}


def _candidate_method_family_proxy(op_id: str, goal_kind: Any) -> str:
    """Strictly pre-execution proxy of the theorem family an operator choice supports (zero future info)."""
    if op_id == "op.common_perpendicular_skew_lines":
        return "skew_common_perpendicular"
    if op_id == "op.plane_through_line_parallel_line":
        return "skew_parallel_plane_transfer"
    if op_id == "op.plane_through_point_parallel_two_lines":
        return "skew_parallel_two_lines_plane"
    if op_id == "op.deduce_parallel_line_plane_transfer":
        return "parallel_line_distance_transfer"
    if op_id == "op.construct_dihedral_linear_angle":
        return "dihedral_linear_angle_theorem"
    if op_id == "op.circumscribed_sphere_polyhedron":
        return "circumscribed_sphere_axis_bisector"
    if op_id == "op.circumscribed_sphere_cone":
        return "circumscribed_sphere_cone_axis"
    if op_id == "op.circumscribed_sphere_cylinder":
        return "circumscribed_sphere_cylinder_axis"
    if op_id == "op.inscribed_sphere_cone":
        return "inscribed_sphere_cone_axial_section"
    if op_id == "op.inscribed_sphere_cylinder":
        return "inscribed_sphere_cylinder_axis"
    if op_id == "op.inscribed_sphere_polyhedron":
        return "inscribed_sphere_incenter"
    if op_id == "op.derive_cone_subsolid_from_section":
        return "cone_homothetic_subsolid"
    if op_id == "op.curved_solid_plane_section":
        return "curved_solid_plane_section"
    if op_id == "op.deduce_planar_perp_from_perp_plane":
        return "three_perpendiculars_theorem"
    if op_id == "op.deduce_line_perp_plane_two_lines":
        return "line_perp_plane_two_lines"
    if op_id == "op.plane_through_point_parallel_plane":
        return "parallel_plane_section_or_distance"
    if op_id == "op.plane_through_point_perp_line":
        return "perp_plane_cut_method"
    if op_id == "op.triangle_orthocenter":
        return "triangle_orthocenter_altitude"
    if op_id == "op.polyhedron_plane_section":
        return "polyhedron_plane_section"
    if op_id == "op.project_line_to_plane":
        return "orthogonal_line_projection"
    if op_id == "op.line_parallel_through_point":
        return "parallel_line_shift_angle"
    if op_id == "op.project_point_to_line" and goal_kind == "distance_point_line":
        return "direct_projection_or_formula"
    return "direct_projection_or_formula"


def _compute_v5_g7_vals(
    cand: dict[str, Any],
    objs: Mapping[str, Any],
    resolve: Any,
    unmet_preps: list[Any],
    chart_metric: M.Metric,
    goal_op_cache: dict[Any, bool] | None,
    stage_ctx: Mapping[str, Any] | None,
    *,
    flags: tuple[bool, ...] = (True,) * 10,
) -> tuple[float, ...]:
    ctx = stage_ctx or {}
    sols_found = int(ctx.get("solutions_found") or 0)
    max_pl = max(1, int(ctx.get("max_plans") or 1))
    exp_done = int(ctx.get("expanded_states") or 0)
    max_exp = max(1, int(ctx.get("max_expanded_states") or 250))
    acc_ops: Mapping[str, int] = ctx.get("accepted_op_counts") or {}
    acc_fams = ctx.get("accepted_method_families") or ()

    is_b = 1.0 if sols_found >= 1 else 0.0
    found_rat = min(sols_found, max_pl) / float(max_pl)
    rem_pl_norm = max(0, max_pl - sols_found) / float(max_pl)
    rem_exp_frac = max(0.0, (max_exp - exp_done) / float(max_exp))

    op = str(cand.get("operator_id") or "")
    cnt_acc = int(acc_ops.get(op, 0))
    seen_acc = 1.0 if (flags[4] and cnt_acc > 0) else 0.0
    freq_acc = min(1.0, cnt_acc / float(max(1, sols_found * 3))) if (flags[5] and sols_found >= 1) else 0.0
    novel_op = 1.0 if (flags[6] and sols_found >= 1 and cnt_acc == 0) else 0.0
    fam_proxy = _candidate_method_family_proxy(op, cand.get("goal_kind"))
    novel_fam = 1.0 if (flags[7] and sols_found >= 1 and fam_proxy not in acc_fams) else 0.0

    shared_ratio = 0.0
    if flags[8] and unmet_preps:
        in_oids = [resolve(v) for _, v in sorted(cand["inputs"].items()) if isinstance(v, str)]
        in_oids = [oid for oid in in_oids if oid in objs]
        hits = sum(
            1
            for up in unmet_preps
            if any(_match_goal_operand(objs[oid], oid, up, chart_metric, goal_op_cache) for oid in in_oids)
        )
        shared_ratio = min(1.0, hits / float(len(unmet_preps)))

    multi_req = 1.0 if max_pl >= 2 else 0.0
    return (
        is_b if flags[0] else 0.0,
        found_rat if flags[1] else 0.0,
        rem_pl_norm if flags[2] else 0.0,
        rem_exp_frac if flags[3] else 0.0,
        seen_acc,
        freq_acc,
        novel_op,
        novel_fam,
        shared_ratio,
        multi_req if flags[9] else 0.0,
    )


def candidate_features_v5_batch(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cands: list[dict[str, Any]],
    *,
    state_heuristic: float,
    goal_op_cache: dict[Any, bool] | None = None,
    n_siblings: int | None = None,
    active_cols: tuple[int, ...] | None = None,
    stage_ctx: Mapping[str, Any] | None = None,
) -> list[list[float]]:
    """Compute strictly pre-execution, label-invariant `construction-policy-features/5` vectors (161 full or subset)."""
    if not cands:
        return []
    v4_vecs = candidate_features_v4_batch(
        state,
        chart_metric,
        goals,
        unmet_goals,
        cands,
        state_heuristic=state_heuristic,
        goal_op_cache=goal_op_cache,
        n_siblings=n_siblings,
        active_cols=None,
    )
    objs = state.objects
    pts = {oid: o.exact_value for oid, o in objs.items() if o.object_kind == "point3"}
    resolve = state.resolve_alias
    unmet_preps = [_prepare_goal_operand_matcher(state, ug, pts, chart_metric, goal_op_cache) for ug in (unmet_goals or goals)]
    out: list[list[float]] = []
    for cand, v4 in zip(cands, v4_vecs):
        g7 = _compute_v5_g7_vals(cand, objs, resolve, unmet_preps, chart_metric, goal_op_cache, stage_ctx)
        full = v4 + list(g7)
        out.append([full[i] for i in active_cols] if active_cols is not None else full)
    return out


def build_v5_feature_manifest() -> list[dict[str, Any]]:
    """Return metadata catalog for all 161 `construction-policy-features/5` dimensions."""
    entries = build_v4_feature_manifest()
    for offset, name in enumerate(V5_G7_NAMES):
        entries.append({
            "index": _V5_G7_BASE + offset,
            "name": name,
            "group": "G7_stage_and_continuation_context",
            "level": "stage_candidate",
            "available_pre_execution": True,
            "metric_dependent": False,
            "vertex_label_invariant": True,
        })
    return entries


# ---------------------------------------------------------------------------------------------
# V6 Structural Graph & Objective-Interaction Feature Schema (`construction-policy-features/6`)
# Full = 175d (V5 161 + G8 graph 8 + G9 interactions 6); Compact Rel = 107d (ID-free & zero-const)
# ---------------------------------------------------------------------------------------------

POLICY_FEATURE_SCHEMA_V6 = "construction-policy-features/6"
_V5_STATE_CONSTANT_G7_NAMES: frozenset[str] = frozenset({
    "v5_is_stage_b",
    "v5_plans_found_ratio",
    "v5_remaining_plans_norm",
    "v5_budget_exp_remaining_frac",
    "v5_multi_plan_requested",
})
V6_G8_GRAPH_NAMES: tuple[str, ...] = (
    "g8_unmet_prereq_depth_norm",
    "g8_shared_dep_node_count_norm",
    "g8_goal_reachability_hops_inv",
    "g8_alt_prereq_branch_count_norm",
    "g8_local_verified_rel_density",
    "g8_cand_to_existing_method_overlap",
    "g8_cand_distinct_aux_family_signal",
    "g8_frontier_novelty_ratio",
)
V6_G9_STAGE_INTERACTION_NAMES: tuple[str, ...] = (
    "g9_stage_b_x_prereq_completion",
    "g9_stage_b_x_unmet_goal_prereq",
    "g9_stage_b_x_inputs_aux",
    "g9_stage_b_x_all_goal_ops",
    "g9_stage_b_x_cost_norm",
    "g9_stage_b_x_method_overlap",
)
V6_FEATURE_NAMES: tuple[str, ...] = (*V5_FEATURE_NAMES, *V6_G8_GRAPH_NAMES, *V6_G9_STAGE_INTERACTION_NAMES)
V6_FEATURE_DIM = len(V6_FEATURE_NAMES)
V6_FEATURE_INDEX: dict[str, int] = {name: i for i, name in enumerate(V6_FEATURE_NAMES)}
_V6_G8_BASE = V5_FEATURE_DIM
_V6_G9_BASE = V5_FEATURE_DIM + len(V6_G8_GRAPH_NAMES)
V6_COMPACT_REL_NAMES: tuple[str, ...] = tuple(
    name for name in V6_FEATURE_NAMES
    if not name.startswith("op=") and not name.startswith("goal=") and name not in _V5_STATE_CONSTANT_G7_NAMES
)
V6_COMPACT_REL_INDEX: dict[str, int] = {name: i for i, name in enumerate(V6_COMPACT_REL_NAMES)}


def _prepare_v6_graph_state(prereq_plan: Any) -> dict[str, Any]:
    """Compute pre-execution topological depth & goal-hop map over `PrerequisitePlan`."""
    nodes = prereq_plan.nodes_by_id
    depth_memo: dict[str, int] = {}

    def _unmet_depth(nid: str, seen: frozenset[str] = frozenset()) -> int:
        if nid in depth_memo:
            return depth_memo[nid]
        nd = nodes.get(nid)
        if nd is None or nd.satisfied or nid in seen:
            return 0
        nxt_seen = seen | {nid}
        best_child = 0
        for d in nd.dependencies:
            best_child = max(best_child, _unmet_depth(d, nxt_seen))
        val = 1 + best_child
        depth_memo[nid] = val
        return val

    unmet_nodes = [nd for nd in nodes.values() if not nd.satisfied]
    max_unmet_depth = max((_unmet_depth(nd.node_id) for nd in unmet_nodes), default=0)
    shared_nodes = [nd for nd in unmet_nodes if len(nd.shared_goal_indices) >= 2]
    root_set = set(prereq_plan.root_node_ids)
    # Minimal hop count downward from an unmet root goal node (1 = direct root/unmet goal resolver, 2 = 1 step below root, etc.)
    min_hops_from_root: dict[str, int] = {}
    q: list[tuple[str, int]] = [(rid, 1) for rid in prereq_plan.root_node_ids if rid in nodes and not nodes[rid].satisfied]
    for rid, hp in q:
        min_hops_from_root[rid] = hp
    head = 0
    while head < len(q):
        nid, hp = q[head]
        head += 1
        nd = nodes.get(nid)
        if nd is None:
            continue
        for dep in nd.dependencies:
            if dep in nodes and not nodes[dep].satisfied:
                nhp = hp + 1
                if nhp < min_hops_from_root.get(dep, 99):
                    min_hops_from_root[dep] = nhp
                    q.append((dep, nhp))
    return {
        "max_unmet_depth": max_unmet_depth,
        "unmet_nodes": unmet_nodes,
        "shared_nodes": shared_nodes,
        "min_hops_from_root": min_hops_from_root,
        "root_set": root_set,
        "alt_branches": tuple(prereq_plan.alternative_branches or ()),
    }


def _compute_v6_g8_vals(
    g8_ctx: Mapping[str, Any],
    cand: Mapping[str, Any],
    in_cks: list[str],
    rel_kinds_by_ck: Mapping[str, set[str]],
    rel_pairs_by_ck: Mapping[str, set[str]],
    op_counts: Mapping[str, int],
    stage_ctx: Mapping[str, Any] | None,
) -> tuple[float, ...]:
    op = str(cand.get("operator_id") or "")
    gk = cand.get("goal_kind")
    unmet_nodes = g8_ctx["unmet_nodes"]
    shared_nodes = g8_ctx["shared_nodes"]
    min_hops = g8_ctx["min_hops_from_root"]
    matched = [nd for nd in unmet_nodes if op in nd.operator_hints]

    d_norm = min(6.0, float(g8_ctx["max_unmet_depth"])) / 6.0
    if shared_nodes:
        s_hits = sum(1 for nd in shared_nodes if op in nd.operator_hints)
        shared_norm = min(1.0, float(s_hits) / float(len(shared_nodes)))
    elif matched:
        shared_norm = min(1.0, float(len(matched)) / float(max(1, len(unmet_nodes))))
    else:
        shared_norm = 0.0

    best_hp = min((min_hops.get(nd.node_id, 4) for nd in matched), default=(3 if (cand.get("pending_id") or cand.get("origin") == "AUXILIARY_CONSTRUCTION") else 0))
    hops_inv = (1.0 / float(best_hp)) if best_hp > 0 else 0.0

    alt_branches = g8_ctx["alt_branches"]
    alt_hits = sum(1 for br in alt_branches if op in br)
    alt_norm = min(4.0, float(alt_hits)) / 4.0

    n_cks = max(1, len(in_cks))
    rel_dens_raw = sum(len(rel_kinds_by_ck.get(ck, ())) for ck in in_cks) / float(n_cks)
    rel_dens = min(12.0, rel_dens_raw) / 12.0

    ctx = stage_ctx or {}
    sols_found = int(ctx.get("solutions_found") or 0)
    acc_ops: Mapping[str, int] = ctx.get("accepted_op_counts") or {}
    acc_aux_cks = ctx.get("accepted_aux_keys") or frozenset()
    acc_fams = ctx.get("accepted_method_families") or frozenset()

    if sols_found >= 1:
        op_seen = 1.0 if acc_ops.get(op, 0) > 0 else 0.0
        aux_ov = (sum(1 for ck in in_cks if ck in acc_aux_cks) / float(n_cks)) if in_cks else 0.0
        method_overlap = 0.5 * op_seen + 0.5 * aux_ov
        fam_proxy = _candidate_method_family_proxy(op, gk)
        distinct_sig = 1.0 if (fam_proxy not in acc_fams and not any(ck in acc_aux_cks for ck in in_cks)) else 0.0
    else:
        method_overlap = 0.0
        distinct_sig = 0.5 if cand.get("origin") == "AUXILIARY_CONSTRUCTION" else 0.0

    no_rel_link = (
        len(in_cks) >= 2
        and not any(
            in_cks[j] in rel_pairs_by_ck.get(in_cks[i], ())
            for i in range(len(in_cks))
            for j in range(i + 1, len(in_cks))
        )
    )
    nov_ratio = (1.0 / (1.0 + float(op_counts.get(op, 0)))) * (1.0 if no_rel_link else 0.5)
    return (d_norm, shared_norm, hops_inv, alt_norm, rel_dens, method_overlap, distinct_sig, nov_ratio)


def _compute_v6_g9_vals(
    is_stage_b: float,
    g6_completion: float,
    v3_enables_prereq: float,
    inputs_from_aux: float,
    all_goal_ops: float,
    cost_norm: float,
    method_overlap: float,
) -> tuple[float, ...]:
    if not is_stage_b:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    return (
        is_stage_b * g6_completion,
        is_stage_b * v3_enables_prereq,
        is_stage_b * inputs_from_aux,
        is_stage_b * all_goal_ops,
        is_stage_b * cost_norm,
        is_stage_b * method_overlap,
    )


def candidate_features_v6_batch(
    state: Any,
    chart_metric: M.Metric,
    goals: tuple[GoalSpec, ...],
    unmet_goals: list[GoalSpec],
    cands: list[dict[str, Any]],
    *,
    state_heuristic: float,
    goal_op_cache: dict[Any, bool] | None = None,
    n_siblings: int | None = None,
    active_cols: tuple[int, ...] | None = None,
    stage_ctx: Mapping[str, Any] | None = None,
) -> list[list[float]]:
    """Compute strictly pre-execution, label-invariant `construction-policy-features/6` vectors (175 full or subset)."""
    if not cands:
        return []
    v5_vecs = candidate_features_v5_batch(
        state,
        chart_metric,
        goals,
        unmet_goals,
        cands,
        state_heuristic=state_heuristic,
        goal_op_cache=goal_op_cache,
        n_siblings=n_siblings,
        active_cols=None,
        stage_ctx=stage_ctx,
    )
    active_g = tuple(unmet_goals) if unmet_goals else goals
    prereq_plan = build_prerequisite_plan_for_goals(state, active_g)
    g8_ctx = _prepare_v6_graph_state(prereq_plan)
    topo = _compute_v2_state_topology(state, need_nodes=False)
    objs = state.objects
    resolve = state.resolve_alias
    op_counts = _count_op_uses(state.lineage)

    idx_g6_comp = V5_FEATURE_INDEX["g6_prereq_and_frontier_completion"]
    idx_v3_pr = V5_FEATURE_INDEX["v3_cand_enables_unmet_goal_prereq"]
    idx_aux = V5_FEATURE_INDEX["inputs_from_aux"]
    idx_goal_all = V5_FEATURE_INDEX["g1_all_inputs_goal_operand"]
    idx_cost = V5_FEATURE_INDEX["g4_op_estimated_cost_norm"]
    idx_stage_b = V5_FEATURE_INDEX["v5_is_stage_b"]

    out: list[list[float]] = []
    for cand, v5 in zip(cands, v5_vecs):
        in_oids = [resolve(v) for _, v in sorted(cand["inputs"].items()) if isinstance(v, str)]
        in_cks = [objs[oid].canonical_geom_key for oid in in_oids if oid in objs]
        g8 = _compute_v6_g8_vals(
            g8_ctx, cand, in_cks, topo["rel_kinds_by_ck"], topo["rel_pairs_by_ck"], op_counts, stage_ctx
        )
        g9 = _compute_v6_g9_vals(
            v5[idx_stage_b], v5[idx_g6_comp], v5[idx_v3_pr], v5[idx_aux], v5[idx_goal_all], v5[idx_cost], g8[5]
        )
        full = v5 + list(g8) + list(g9)
        out.append([full[i] for i in active_cols] if active_cols is not None else full)
    return out


def build_v6_feature_manifest() -> list[dict[str, Any]]:
    """Return metadata catalog for all 175 `construction-policy-features/6` dimensions."""
    entries = build_v5_feature_manifest()
    for offset, name in enumerate(V6_G8_GRAPH_NAMES):
        entries.append({
            "index": _V6_G8_BASE + offset,
            "name": name,
            "group": "G8_structural_graph_descriptors",
            "level": "candidate",
            "available_pre_execution": True,
            "metric_dependent": False,
            "vertex_label_invariant": True,
            "in_compact_rel107": name in V6_COMPACT_REL_INDEX,
        })
    for offset, name in enumerate(V6_G9_STAGE_INTERACTION_NAMES):
        entries.append({
            "index": _V6_G9_BASE + offset,
            "name": name,
            "group": "G9_objective_conditioned_interactions",
            "level": "stage_candidate_interaction",
            "available_pre_execution": True,
            "metric_dependent": False,
            "vertex_label_invariant": True,
            "in_compact_rel107": name in V6_COMPACT_REL_INDEX,
        })
    for ent in entries[:V5_FEATURE_DIM]:
        ent["in_compact_rel107"] = ent["name"] in V6_COMPACT_REL_INDEX
    return entries


# ---------------------------------------------------------------------------------------------
# Artifact runtime
# ---------------------------------------------------------------------------------------------


class PolicyLoadError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def weights_payload_sha256(artifact: dict[str, Any]) -> str:
    payload = {k: artifact[k] for k in ("architecture", "normalization", "weights")}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def _finite_matrix(m: Any, rows: int, cols: int | None) -> bool:
    if cols is None:
        return isinstance(m, list) and len(m) == rows and all(isinstance(x, (int, float)) and math.isfinite(x) for x in m)
    return isinstance(m, list) and len(m) == rows and all(_finite_matrix(r, cols, None) for r in m)


def mlp_forward(arch: dict[str, Any], weights: dict[str, Any], x: list[float]) -> float:
    """Shared forward pass (runtime + trainer) — linear when hidden == 0, else one tanh hidden layer (+ optional skip)."""
    if int(arch["hidden"]) == 0:
        return weights["b"] + sum(w * xi for w, xi in zip(weights["w"], x))
    h = [math.tanh(b + sum(w * xi for w, xi in zip(row, x))) for row, b in zip(weights["W1"], weights["b1"])]
    out = weights["b2"] + sum(w * hj for w, hj in zip(weights["w2"], h))
    if arch.get("residual") and "w_skip" in weights:
        out += sum(ws * xi for ws, xi in zip(weights["w_skip"], x))
    return out


@dataclass
class ConstructionPolicy:
    """Frozen, validated policy artifact (V1 86d, V2 133d, V3 141d, or V4 151d/subset). Construct via `load_policy_artifact`."""

    artifact: dict[str, Any]
    file_sha256: str
    _fast_hidden: int = field(init=False, repr=False, default=0)
    _is_v2: bool = field(init=False, repr=False, default=False)
    _is_v3: bool = field(init=False, repr=False, default=False)
    _is_v4: bool = field(init=False, repr=False, default=False)
    _is_v5: bool = field(init=False, repr=False, default=False)
    _is_v6: bool = field(init=False, repr=False, default=False)
    _is_v2_or_v3: bool = field(init=False, repr=False, default=False)
    _expected_dim: int = field(init=False, repr=False, default=FEATURE_DIM)
    _full_schema_dim: int = field(init=False, repr=False, default=FEATURE_DIM)
    _v2_cols: tuple[int, ...] = field(init=False, repr=False, default_factory=tuple)
    _lin_w: list[float] = field(init=False, repr=False, default_factory=list)
    _lin_b: float = field(init=False, repr=False, default=0.0)
    _v2_full_lin_w: list[float] = field(init=False, repr=False, default_factory=list)
    _v2_nz_cols: frozenset[int] = field(init=False, repr=False, default_factory=frozenset)
    _v2_need_g1_targets: bool = field(init=False, repr=False, default=False)
    _v2_need_g2_topo: bool = field(init=False, repr=False, default=False)
    _v2_need_g3_nodes: bool = field(init=False, repr=False, default=False)
    _v2_need_goal_match: bool = field(init=False, repr=False, default=False)
    _v2_need_multigoal_hits: bool = field(init=False, repr=False, default=False)
    _v3_need_g5: bool = field(init=False, repr=False, default=False)
    _v3_g5_flags: tuple[bool, ...] = field(init=False, repr=False, default=(False,) * 8)
    _v4_need_g6: bool = field(init=False, repr=False, default=False)
    _v4_g6_flags: tuple[bool, ...] = field(init=False, repr=False, default=(False,) * 10)
    _v5_need_g7: bool = field(init=False, repr=False, default=False)
    _v5_g7_flags: tuple[bool, ...] = field(init=False, repr=False, default=(False,) * 10)
    _v6_need_g8: bool = field(init=False, repr=False, default=False)
    _v6_g8_flags: tuple[bool, ...] = field(init=False, repr=False, default=(False,) * 8)
    _v6_need_g9: bool = field(init=False, repr=False, default=False)
    _v6_g9_flags: tuple[bool, ...] = field(init=False, repr=False, default=(False,) * 6)
    _goal_target_cache: dict[tuple[Any, ...], Any] = field(init=False, repr=False, default_factory=dict)
    _state_topo_cache: dict[tuple[Any, ...], Any] = field(init=False, repr=False, default_factory=dict)
    _W1_s: list[list[float]] = field(init=False, repr=False, default_factory=list)
    _b1_s: list[float] = field(init=False, repr=False, default_factory=list)
    _w2: list[float] = field(init=False, repr=False, default_factory=list)
    _b2: float = field(init=False, repr=False, default=0.0)
    _has_skip: bool = field(init=False, repr=False, default=False)
    _skip_w: list[float] = field(init=False, repr=False, default_factory=list)
    _skip_b: float = field(init=False, repr=False, default=0.0)

    def __post_init__(self) -> None:
        arch = self.artifact["architecture"]
        w = self.artifact["weights"]
        norm = self.artifact["normalization"]
        mean, std = norm["mean"], norm["std"]
        inv_std = [1.0 / s for s in std]
        self._fast_hidden = int(arch["hidden"])
        fschema = self.artifact.get("feature_schema")
        self._is_v2 = fschema == POLICY_FEATURE_SCHEMA_V2
        self._is_v3 = fschema == POLICY_FEATURE_SCHEMA_V3
        self._is_v4 = fschema == POLICY_FEATURE_SCHEMA_V4
        self._is_v5 = fschema == POLICY_FEATURE_SCHEMA_V5
        self._is_v6 = fschema == POLICY_FEATURE_SCHEMA_V6
        self._is_v2_or_v3 = self._is_v2 or self._is_v3 or self._is_v4 or self._is_v5 or self._is_v6
        if self._is_v6:
            fnames = list(self.artifact["feature_names"])
            self._v2_cols = tuple(V6_FEATURE_INDEX[n] for n in fnames)
            self._expected_dim = len(self._v2_cols)
            self._full_schema_dim = V6_FEATURE_DIM
        elif self._is_v5:
            fnames = list(self.artifact["feature_names"])
            self._v2_cols = tuple(V5_FEATURE_INDEX[n] for n in fnames)
            self._expected_dim = len(self._v2_cols)
            self._full_schema_dim = V5_FEATURE_DIM
        elif self._is_v4:
            fnames = list(self.artifact["feature_names"])
            self._v2_cols = tuple(V4_FEATURE_INDEX[n] for n in fnames)
            self._expected_dim = len(self._v2_cols)
            self._full_schema_dim = V4_FEATURE_DIM
        elif self._is_v3:
            fnames = list(self.artifact["feature_names"])
            self._v2_cols = tuple(V3_FEATURE_INDEX[n] for n in fnames)
            self._expected_dim = len(self._v2_cols)
            self._full_schema_dim = V3_FEATURE_DIM
        elif self._is_v2:
            fnames = list(self.artifact["feature_names"])
            self._v2_cols = tuple(V2_FEATURE_INDEX[n] for n in fnames)
            self._expected_dim = len(self._v2_cols)
            self._full_schema_dim = V2_FEATURE_DIM
        else:
            self._v2_cols = ()
            self._expected_dim = FEATURE_DIM
            self._full_schema_dim = FEATURE_DIM

        if self._fast_hidden == 0:
            self._lin_w = [wi * inv_s for wi, inv_s in zip(w["w"], inv_std)]
            self._lin_b = float(w["b"]) - sum(wi * m * inv_s for wi, m, inv_s in zip(w["w"], mean, inv_std))
            if self._is_v2_or_v3:
                full_w = [0.0] * self._full_schema_dim
                for col_i, wi_s in zip(self._v2_cols, self._lin_w):
                    full_w[col_i] = wi_s
                self._v2_full_lin_w = full_w
                nz = frozenset(i for i, v in enumerate(full_w) if v != 0.0)
                self._v2_nz_cols = nz
                has_v3 = self._is_v3 or self._is_v4 or self._is_v5 or self._is_v6
                has_v4 = self._is_v4 or self._is_v5 or self._is_v6
                has_v5 = self._is_v5 or self._is_v6
                self._v6_g9_flags = tuple((_V6_G9_BASE + i) in nz for i in range(6)) if self._is_v6 else (False,) * 6
                self._v6_need_g9 = any(self._v6_g9_flags)
                raw_g8 = [((_V6_G8_BASE + i) in nz) for i in range(8)] if self._is_v6 else [False] * 8
                if self._v6_g9_flags[5]:
                    raw_g8[5] = True
                self._v6_g8_flags = tuple(raw_g8)
                self._v6_need_g8 = any(self._v6_g8_flags)
                raw_v3 = [((_V3_G5_BASE + i) in nz) for i in range(8)] if has_v3 else [False] * 8
                if self._v6_g9_flags[1]:
                    raw_v3[0] = True
                self._v3_g5_flags = tuple(raw_v3)
                self._v3_need_g5 = any(self._v3_g5_flags)
                raw_v4 = [((_V4_G6_BASE + i) in nz) for i in range(10)] if has_v4 else [False] * 10
                if self._v6_g9_flags[0]:
                    raw_v4[4] = True
                self._v4_g6_flags = tuple(raw_v4)
                self._v4_need_g6 = any(self._v4_g6_flags)
                self._v5_g7_flags = tuple((_V5_G7_BASE + i) in nz for i in range(10)) if has_v5 else (False,) * 10
                self._v5_need_g7 = any(self._v5_g7_flags)
                self._v2_need_g1_targets = bool(nz & {_V2_G1_BASE + 1, _V2_G1_BASE + 2, _V2_G1_BASE + 3, _V2_G1_BASE + 4, _V3_G5_BASE, _V3_G5_BASE + 6}) or self._v3_g5_flags[0] or self._v3_g5_flags[7]
                self._v2_need_g2_topo = bool(nz & (set(range(_V2_G2_BASE, _V2_G3_BASE)) | {_V3_G5_BASE + 4, _V3_G5_BASE + 5})) or self._v6_need_g8
                self._v2_need_g3_nodes = bool(
                    nz & {_V2_G2_BASE + 3, _V2_G3_BASE, _V2_G3_BASE + 1, _V2_G3_BASE + 3, _V2_G3_BASE + 5}
                )
                self._v2_need_goal_match = bool(
                    nz & {_V2_BASE_PREFIX_LEN + 3, _V2_BASE_PREFIX_LEN + 4, _V2_G1_BASE, _V2_G1_BASE + 5}
                ) or self._v6_g9_flags[3]
                self._v2_need_multigoal_hits = (_V2_G4_BASE + 4) in nz
        else:
            self._W1_s = [[wi * inv_s for wi, inv_s in zip(row, inv_std)] for row in w["W1"]]
            self._b1_s = [
                float(bj) - sum(wi * m * inv_s for wi, m, inv_s in zip(row, mean, inv_std))
                for row, bj in zip(w["W1"], w["b1"])
            ]
            self._w2 = list(w["w2"])
            self._b2 = float(w["b2"])
            self._has_skip = bool(arch.get("residual") and "w_skip" in w)
            if self._has_skip:
                w_sk = w["w_skip"]
                self._skip_w = [float(ws) * inv_s for ws, inv_s in zip(w_sk, inv_std)]
                self._skip_b = -sum(float(ws) * m * inv_s for ws, m, inv_s in zip(w_sk, mean, inv_std))
            else:
                self._skip_w = []
                self._skip_b = 0.0
        self._goal_target_cache = {}
        self._state_topo_cache = {}

    @property
    def model_id(self) -> str:
        return f"{self.artifact['model_id']}@{self.artifact['model_version']}"

    def score(self, feats: list[list[float]]) -> list[float]:
        out: list[float] = []
        tanh = math.tanh
        if self._is_v2_or_v3:
            exp_sub = self._expected_dim
            full_d = self._full_schema_dim
            cols = self._v2_cols
            if self._fast_hidden == 0:
                fw, lb, lw = self._v2_full_lin_w, self._lin_b, self._lin_w
                for f in feats:
                    lf = len(f)
                    if lf == full_d:
                        s = lb
                        for ci in cols:
                            vi = f[ci]
                            if vi:
                                s += fw[ci] * vi
                        out.append(s)
                    elif lf == exp_sub:
                        s = lb
                        for wi, vi in zip(lw, f):
                            if vi:
                                s += wi * vi
                        out.append(s)
                    else:
                        raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"feature dim {lf} not in ({full_d}, {exp_sub})")
                return out
            w1_s, b1_s, w2, b2 = self._W1_s, self._b1_s, self._w2, self._b2
            has_skip, skip_w, skip_b = self._has_skip, self._skip_w, self._skip_b
            for f in feats:
                lf = len(f)
                if lf == full_d:
                    fv = [f[ci] for ci in cols]
                elif lf == exp_sub:
                    fv = f
                else:
                    raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"feature dim {lf} not in ({full_d}, {exp_sub})")
                s = b2 + (skip_b if has_skip else 0.0)
                for row, bj, w2j in zip(w1_s, b1_s, w2):
                    z = bj
                    for wi, vi in zip(row, fv):
                        if vi:
                            z += wi * vi
                    s += w2j * tanh(z)
                if has_skip:
                    for wi, vi in zip(skip_w, fv):
                        if vi:
                            s += wi * vi
                out.append(s)
            return out

        if self._fast_hidden == 0:
            lw, lb = self._lin_w, self._lin_b
            for f in feats:
                if len(f) != FEATURE_DIM:
                    raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"feature dim {len(f)} != {FEATURE_DIM}")
                s = lb
                for wi, vi in zip(lw, f):
                    if vi:
                        s += wi * vi
                out.append(s)
            return out
        w1_s, b1_s, w2, b2 = self._W1_s, self._b1_s, self._w2, self._b2
        has_skip, skip_w, skip_b = self._has_skip, self._skip_w, self._skip_b
        for f in feats:
            if len(f) != FEATURE_DIM:
                raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"feature dim {len(f)} != {FEATURE_DIM}")
            s = b2 + (skip_b if has_skip else 0.0)
            for row, bj, w2j in zip(w1_s, b1_s, w2):
                z = bj
                for wi, vi in zip(row, f):
                    if vi:
                        z += wi * vi
                s += w2j * tanh(z)
            if has_skip:
                for wi, vi in zip(skip_w, f):
                    if vi:
                        s += wi * vi
            out.append(s)
        return out

    def _score_v2_candidates_fast(
        self,
        state: Any,
        chart_metric: M.Metric,
        goals: tuple[GoalSpec, ...],
        unmet_goals: list[GoalSpec],
        cands: list[dict[str, Any]],
        *,
        state_heuristic: float,
        goal_op_cache: dict[Any, bool] | None = None,
        n_siblings: int | None = None,
        state_sig: str | None = None,
        pts: dict[str, Any] | None = None,
        topo_cache: dict[tuple[Any, ...], Any] | None = None,
        goal_target_cache: dict[tuple[Any, ...], Any] | None = None,
        stage_ctx: Mapping[str, Any] | None = None,
    ) -> list[float]:
        if self._fast_hidden != 0:
            if self._is_v6:
                feats = candidate_features_v6_batch(
                    state,
                    chart_metric,
                    goals,
                    unmet_goals,
                    cands,
                    state_heuristic=state_heuristic,
                    goal_op_cache=goal_op_cache,
                    n_siblings=n_siblings,
                    active_cols=self._v2_cols,
                    stage_ctx=stage_ctx,
                )
            elif self._is_v5:
                feats = candidate_features_v5_batch(
                    state,
                    chart_metric,
                    goals,
                    unmet_goals,
                    cands,
                    state_heuristic=state_heuristic,
                    goal_op_cache=goal_op_cache,
                    n_siblings=n_siblings,
                    active_cols=self._v2_cols,
                    stage_ctx=stage_ctx,
                )
            else:
                fn_batch = (
                    candidate_features_v4_batch
                    if self._is_v4
                    else (candidate_features_v3_batch if self._is_v3 else candidate_features_v2_batch)
                )
                feats = fn_batch(
                    state,
                    chart_metric,
                    goals,
                    unmet_goals,
                    cands,
                    state_heuristic=state_heuristic,
                    goal_op_cache=goal_op_cache,
                    n_siblings=n_siblings,
                    active_cols=self._v2_cols,
                )
            return self.score(feats)

        fw = self._v2_full_lin_w
        sib_n = len(cands) if n_siblings is None else n_siblings
        si = _V2_STATE_SCALAR_IDX
        n_cands_f = float(max(1, len(cands)))
        g4b = _V2_G4_BASE
        state_base = (
            self._lin_b
            + fw[si] * (min(state.depth, 20) / 10.0)
            + fw[si + 1] * (min(state.aux_count, 10) / 5.0)
            + fw[si + 2] * (min(len(state.pending), 5) / 5.0)
            + fw[si + 3] * float(len(unmet_goals))
            + fw[si + 4] * float(len(goals))
            + fw[si + 5] * (min(state_heuristic, 6.0) / 3.0)
            + fw[si + 6] * math.log1p(sib_n)
            + fw[g4b + 2] * (max(0, 8 - state.depth) / 8.0)
            + fw[g4b + 3] * (1.0 / n_cands_f)
            + fw[g4b + 5] * (len(unmet_goals) / float(max(1, len(goals))))
        )

        eff_topo_cache = topo_cache if topo_cache is not None else self._state_topo_cache
        eff_tgt_cache = goal_target_cache if goal_target_cache is not None else self._goal_target_cache
        need_full_topo = self._v2_need_g1_targets or self._v2_need_g2_topo or self._v2_need_g3_nodes or bool(fw[_V2_G3_BASE + 3]) or self._v6_need_g8
        if need_full_topo:
            sig_cur = state_sig if state_sig is not None else state.canonical_state_signature()
            s_key = (sig_cur, len(state.relations), len(state.nodes), len(state.objects), self._v2_need_g3_nodes)
            topo = eff_topo_cache.get(s_key)
            if topo is None:
                topo = _compute_v2_state_topology(state, need_nodes=self._v2_need_g3_nodes)
                if len(eff_topo_cache) >= 64:
                    eff_topo_cache.clear()
                eff_topo_cache[s_key] = topo
            rel_kinds_present = topo["rel_kinds_present"]
        else:
            topo = None
            rel_kinds_present = {r[0] for r in state.relations}

        rb = _V2_REL_BASE_IDX
        for rk in rel_kinds_present:
            ri = _V2_REL_IDX.get(rk)
            if ri is not None and fw[rb + ri]:
                state_base += fw[rb + ri]

        objs = state.objects
        resolve = state.resolve_alias
        pts_map = pts if pts is not None else {oid: o.exact_value for oid, o in objs.items() if o.object_kind == "point3"}
        last_nid = state.nodes[-1].node_id if state.nodes else None
        last_node_map = state.last_node_by_object
        op_counts = _count_op_uses(state.lineage)
        goal_first = goals[0] if goals else None
        goal_prepared: dict[Any, tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]]] = {}
        state_goal_memo: dict[tuple[Any, str], bool] = {}

        if self._v2_need_g1_targets:
            ug_list = unmet_goals or list(goals)
            sig_items = []
            for ug in ug_list:
                ref_cks = []
                for k in ("plane", "plane1", "plane2", "base", "line", "line1", "line2"):
                    rv = ug.operands.get(k)
                    if isinstance(rv, str):
                        r_oid = resolve(rv)
                        ref_cks.append((k, objs[r_oid].canonical_geom_key if r_oid in objs else r_oid))
                    elif isinstance(rv, (list, tuple)):
                        ref_cks.append((k, tuple(objs[resolve(x)].canonical_geom_key if (isinstance(x, str) and resolve(x) in objs) else str(x) for x in rv)))
                sig_items.append((ug.goal_kind, tuple(ref_cks)))
            g_key = (chart_metric.g, tuple(sig_items))
            tgt = eff_tgt_cache.get(g_key)
            if tgt is None:
                tgt = _compute_v2_goal_targets(state, chart_metric, goals, unmet_goals, pts_map)
                if len(eff_tgt_cache) >= 64:
                    eff_tgt_cache.clear()
                eff_tgt_cache[g_key] = tgt
            target_plane_keys, target_line_keys, unmet_rel_targets = tgt
        else:
            target_plane_keys = frozenset()
            target_line_keys = frozenset()
            unmet_rel_targets = frozenset()
        target_both_keys = (target_plane_keys | target_line_keys) if fw[_V2_G1_BASE + 4] else frozenset()

        unmet_preps = (
            [_prepare_goal_operand_matcher(state, ug, pts_map, chart_metric, goal_op_cache) for ug in unmet_goals]
            if (self._v2_need_multigoal_hits and len(unmet_goals) >= 2)
            else ()
        )

        g5_ctx = None
        if self._v3_need_g5:
            fl = self._v3_g5_flags
            g5_ctx = _prepare_v3_g5_state(
                state,
                pts_map,
                goals,
                unmet_goals,
                rel_kinds_present,
                unmet_rel_targets,
                chart_metric,
                goal_op_cache,
                need_given_pts=fl[1],
                need_aux_lines=fl[2],
                need_shared_prereq=(fl[3] or fl[7]),
                need_gap=fl[6],
            )
            if fl[6]:
                state_base += fw[_V3_G5_BASE + 6] * g5_ctx["gap_norm"]

        top_pending_id = state.pending[0].req_id if state.pending else None
        op_sib_counts = collections.Counter(c["operator_id"] for c in cands) if fw[_V2_G2_BASE + 5] else None
        need_in_cks = need_full_topo or self._v3_need_g5

        if topo is not None:
            perp_deg = topo["perp_deg"]
            perp_lp_deg = topo["perp_lp_deg"]
            inc_deg = topo["inc_deg"]
            on_pl_deg = topo["on_pl_deg"]
            rel_pairs_by_ck = topo["rel_pairs_by_ck"]
            rel_kinds_by_ck = topo["rel_kinds_by_ck"]
            on_plane_pairs = topo["on_plane_pairs"]
            on_line_pairs = topo["on_line_pairs"]
            perp_pairs = topo["perp_pairs"]
            node_depth_by_oid = topo["node_depth_by_oid"]
            node_use_by_ck = topo["node_use_by_ck"]
            seen_op_input_cks = topo["seen_op_input_cks"]
        else:
            perp_deg = perp_lp_deg = inc_deg = on_pl_deg = {}
            rel_pairs_by_ck = rel_kinds_by_ck = {}
            on_plane_pairs = on_line_pairs = perp_pairs = seen_op_input_cks = frozenset()
            node_depth_by_oid = node_use_by_ck = {}

        c_idx = _V2_BASE_PREFIX_LEN
        w_aux_orig, w_pend, w_nin, w_ngoal, w_gfrac, w_naux, w_nder, w_nlast, w_opuse = fw[c_idx:c_idx + 9]
        g1b, g2b, g3b = _V2_G1_BASE, _V2_G2_BASE, _V2_G3_BASE
        need_in_cks_calc = need_in_cks or bool(fw[g3b + 3])
        prereq_goals_v4 = tuple(unmet_goals) if unmet_goals else goals
        prereq_plan_v4 = (
            build_prerequisite_plan_for_goals(state, prereq_goals_v4)
            if (self._v4_need_g6 or self._v6_need_g8 or self._v6_need_g9)
            else None
        )
        g8_ctx_v6 = _prepare_v6_graph_state(prereq_plan_v4) if (self._v6_need_g8 and prereq_plan_v4 is not None) else None
        is_stage_b_v6 = 1.0 if int((stage_ctx or {}).get("solutions_found") or 0) >= 1 else 0.0
        unmet_preps_v5: list[Any] = []
        if self._v5_need_g7 and self._v5_g7_flags[8]:
            ug_v5 = unmet_goals or list(goals)
            if unmet_preps and len(unmet_preps) == len(ug_v5) and unmet_goals:
                unmet_preps_v5 = list(unmet_preps)
            else:
                unmet_preps_v5 = [_prepare_goal_operand_matcher(state, ug, pts_map, chart_metric, goal_op_cache) for ug in ug_v5]

        out: list[float] = []
        for cand in cands:
            op = cand["operator_id"]
            spec = ALL_OPERATOR_SPECS.get(op)
            gk = cand.get("goal_kind")

            s = state_base
            oi = _V2_OP_IDX.get(op)
            if oi is not None:
                s += fw[oi]
            ci = _semantic_cat_idx(op, spec, _V2_CAT_IDX)
            if ci is not None:
                s += fw[_V2_CAT_OFF + ci]
            gi = _V2_GK_IDX.get(gk) if isinstance(gk, str) else None
            if gi is not None:
                s += fw[_V2_GK_OFF + gi]

            is_aux_orig = cand.get("origin") == "AUXILIARY_CONSTRUCTION"
            if is_aux_orig:
                s += w_aux_orig
            pend_id = cand.get("pending_id")
            if pend_id:
                s += w_pend
            op_uses = op_counts.get(op, 0)
            if op_uses and w_opuse:
                s += w_opuse * (min(op_uses, 4) / 4.0)

            derived_rels = set(spec.derived_relationships) if spec else set()
            if fw[g1b + 1] and derived_rels and (derived_rels & unmet_rel_targets):
                s += fw[g1b + 1]
            if op_sib_counts is not None and fw[g2b + 5]:
                s += fw[g2b + 5] * (min(12, op_sib_counts[op]) / 12.0)
            if fw[g3b + 2] and top_pending_id is not None and pend_id == top_pending_id:
                s += fw[g3b + 2]
            if fw[g4b]:
                s += fw[g4b] * (min(3.0, spec.estimated_cost if spec else 1.0) / 3.0)
            if fw[g4b + 1] and is_aux_orig:
                s += fw[g4b + 1] * (min(6, state.aux_count + 1) / 6.0)

            slot_items = [(k, resolve(v)) for k, v in sorted(cand["inputs"].items()) if isinstance(v, str)]
            all_inputs = [oid for _, oid in slot_items]
            in_oids = [oid for oid in all_inputs if oid in objs]
            n_base = len(all_inputs)
            n_in_div = max(1, len(in_oids))

            if self._v2_need_goal_match:
                prep = goal_prepared.get(gk)
                if prep is None:
                    gen_goal = next((g for g in goals if g.goal_kind == gk), goal_first)
                    prep = _prepare_goal_operand_matcher(state, gen_goal, pts_map, chart_metric, goal_op_cache)
                    goal_prepared[gk] = prep
            else:
                prep = None

            n_goal = n_aux = n_der = n_last = 0
            has_given = False
            for oid in all_inputs:
                obj = objs.get(oid)
                if prep is not None:
                    key = (gk, oid)
                    is_g = state_goal_memo.get(key)
                    if is_g is None:
                        is_g = _match_goal_operand(obj, oid, prep, chart_metric, goal_op_cache)
                        state_goal_memo[key] = is_g
                    if is_g:
                        n_goal += 1
                if obj is not None:
                    orig = obj.origin
                    if orig == "AUXILIARY_CONSTRUCTION":
                        n_aux += 1
                    elif orig == "DERIVED_OBJECT":
                        n_der += 1
                    elif orig == "GIVEN_OBJECT":
                        has_given = True
                if last_nid is not None and last_node_map.get(oid) == last_nid:
                    n_last += 1

            if n_base:
                s += w_nin * (n_base / 4.0)
                if n_goal:
                    s += w_ngoal * (n_goal / 4.0) + w_gfrac * (n_goal / n_base)
                if n_aux:
                    s += w_naux * (n_aux / 4.0)
                if n_der:
                    s += w_nder * (n_der / 4.0)
                if n_last:
                    s += w_nlast * (n_last / 4.0)

            if fw[g1b] and in_oids and n_goal == len(in_oids):
                s += fw[g1b]
            if fw[g1b + 5] and 0 < n_goal < len(in_oids) and has_given:
                s += fw[g1b + 5]

            if self._v2_need_multigoal_hits:
                shared_hits = 0
                if unmet_preps:
                    for up in unmet_preps:
                        if any(_match_goal_operand(objs[oid], oid, up, chart_metric, goal_op_cache) for oid in in_oids):
                            shared_hits += 1
                elif cand.get("shared_multi_goal"):
                    shared_hits = 2
                if shared_hits:
                    s += fw[g4b + 4] * (min(3, shared_hits) / 3.0)

            in_cks: list[str] = []
            if need_in_cks_calc:
                in_cks = [objs[oid].canonical_geom_key for oid in in_oids]
                if fw[g1b + 2]:
                    n_on_pl = sum(1 for ck in in_cks if any((ck, tplk) in on_plane_pairs or ck == tplk for tplk in target_plane_keys))
                    if n_on_pl:
                        s += fw[g1b + 2] * (n_on_pl / n_in_div)
                if fw[g1b + 3]:
                    n_on_ln = sum(1 for ck in in_cks if any((ck, tlnk) in on_line_pairs or ck == tlnk for tlnk in target_line_keys))
                    if n_on_ln:
                        s += fw[g1b + 3] * (n_on_ln / n_in_div)
                if fw[g1b + 4] and any((ck, tk) in perp_pairs for ck in in_cks for tk in target_both_keys):
                    s += fw[g1b + 4]
                if fw[g2b]:
                    s += fw[g2b] * (min(6, sum(perp_deg[ck] for ck in in_cks)) / 6.0)
                if fw[g2b + 1]:
                    s += fw[g2b + 1] * (min(12, sum(inc_deg[ck] for ck in in_cks)) / 12.0)
                if fw[g2b + 2] and any(in_cks[j] in rel_pairs_by_ck[in_cks[i]] for i in range(len(in_cks)) for j in range(i + 1, len(in_cks))):
                    s += fw[g2b + 2]
                if fw[g2b + 3]:
                    s += fw[g2b + 3] * (min(6.0, sum(node_use_by_ck[ck] for ck in in_cks) / n_in_div) / 6.0)
                if fw[g2b + 4] and derived_rels and not all(any(rk in rel_kinds_by_ck[ck] for ck in in_cks) for rk in derived_rels):
                    s += fw[g2b + 4]
                if fw[g2b + 6]:
                    s += fw[g2b + 6] * (min(30, sum(len(rel_pairs_by_ck[ck]) for ck in in_cks)) / 30.0)
                if len(in_cks) >= 2:
                    ck0, ck1 = in_cks[0], in_cks[1]
                    if fw[g2b + 7]:
                        s += fw[g2b + 7] * max(-1.0, min(1.0, (len(rel_pairs_by_ck[ck0]) - len(rel_pairs_by_ck[ck1])) / 12.0))
                    if fw[g2b + 8]:
                        s += fw[g2b + 8] * max(-1.0, min(1.0, (perp_deg[ck0] - perp_deg[ck1]) / 6.0))
                    if fw[g2b + 9]:
                        s += fw[g2b + 9] * max(-1.0, min(1.0, (perp_lp_deg[ck0] - perp_lp_deg[ck1]) / 4.0))
                    if fw[g2b + 10]:
                        s += fw[g2b + 10] * max(-1.0, min(1.0, (on_pl_deg[ck0] - on_pl_deg[ck1]) / 6.0))
                if fw[g3b + 3] and (op, tuple(sorted(in_cks))) not in seen_op_input_cks:
                    s += fw[g3b + 3]

            if fw[g3b] or fw[g3b + 1] or fw[g3b + 5]:
                b_depths = [node_depth_by_oid.get(oid, 0) for oid in in_oids]
                if fw[g3b] and b_depths:
                    s += fw[g3b] * (min(8, max(b_depths)) / 8.0)
                if fw[g3b + 1] and b_depths:
                    s += fw[g3b + 1] * (min(8.0, sum(b_depths) / n_in_div) / 8.0)
                if fw[g3b + 5] and len(b_depths) >= 2:
                    s += fw[g3b + 5] * max(-1.0, min(1.0, (b_depths[0] - b_depths[1]) / 8.0))
            if fw[g3b + 4]:
                sup_parents = [objs[oid].supporting_node_id for oid in in_oids if objs[oid].origin != "GIVEN_OBJECT" and objs[oid].supporting_node_id]
                if len(sup_parents) >= 2 and len(sup_parents) > len(set(sup_parents)):
                    s += fw[g3b + 4]

            if g5_ctx is not None:
                v3_vals = _compute_v3_g5_vals(
                    g5_ctx,
                    cand,
                    objs,
                    pts_map,
                    in_oids,
                    in_cks,
                    derived_rels,
                    has_given,
                    perp_deg,
                    rel_kinds_by_ck,
                    chart_metric,
                    goal_op_cache,
                    flags=self._v3_g5_flags,
                )
                for off_i, v_i in enumerate(v3_vals):
                    if v_i and off_i != 6:  # gap_norm (off_i=6) already added to state_base
                        s += fw[_V3_G5_BASE + off_i] * v_i
            if prereq_plan_v4 is not None and (self._v4_need_g6 or self._v6_need_g9):
                v4_vals = extract_prereq_compositional_features(state, cand, prereq_goals_v4, prereq_plan_v4)
                if self._v4_need_g6:
                    for off_i, v_i in enumerate(v4_vals):
                        if v_i:
                            s += fw[_V4_G6_BASE + off_i] * v_i
            else:
                v4_vals = []
            if self._v5_need_g7:
                v5_vals = _compute_v5_g7_vals(
                    cand,
                    objs,
                    resolve,
                    unmet_preps_v5,
                    chart_metric,
                    goal_op_cache,
                    stage_ctx,
                    flags=self._v5_g7_flags,
                )
                for off_i, v_i in enumerate(v5_vals):
                    if v_i:
                        s += fw[_V5_G7_BASE + off_i] * v_i
            g8_vals_v6: tuple[float, ...] = ()
            if g8_ctx_v6 is not None:
                g8_vals_v6 = _compute_v6_g8_vals(
                    g8_ctx_v6, cand, in_cks, rel_kinds_by_ck, rel_pairs_by_ck, op_counts, stage_ctx
                )
                for off_i, v_i in enumerate(g8_vals_v6):
                    if v_i and self._v6_g8_flags[off_i]:
                        s += fw[_V6_G8_BASE + off_i] * v_i
            if self._v6_need_g9 and is_stage_b_v6:
                g6_comp = v4_vals[4] if len(v4_vals) > 4 else 0.0
                v3_pr = v3_vals[0] if g5_ctx is not None and len(v3_vals) > 0 else 0.0
                in_aux_f = n_aux / 4.0 if n_base else 0.0
                all_g_op = 1.0 if (in_oids and n_goal == len(in_oids)) else 0.0
                c_norm = (min(3.0, spec.estimated_cost if spec else 1.0) / 3.0)
                m_ov = g8_vals_v6[5] if len(g8_vals_v6) > 5 else 0.0
                g9_vals_v6 = _compute_v6_g9_vals(is_stage_b_v6, g6_comp, v3_pr, in_aux_f, all_g_op, c_norm, m_ov)
                for off_i, v_i in enumerate(g9_vals_v6):
                    if v_i and self._v6_g9_flags[off_i]:
                        s += fw[_V6_G9_BASE + off_i] * v_i
            out.append(s)
        return out

    def score_candidates_fast(
        self,
        state: Any,
        chart_metric: M.Metric,
        goals: tuple[GoalSpec, ...],
        unmet_goals: list[GoalSpec],
        cands: list[dict[str, Any]],
        *,
        state_heuristic: float,
        goal_op_cache: dict[Any, bool] | None = None,
        n_siblings: int | None = None,
        state_sig: str | None = None,
        pts: dict[str, Any] | None = None,
        topo_cache: dict[tuple[Any, ...], Any] | None = None,
        goal_target_cache: dict[tuple[Any, ...], Any] | None = None,
        stage_ctx: Mapping[str, Any] | None = None,
    ) -> list[float]:
        """Sparse linear scoring directly from state/candidate attributes (zero dense list allocation)."""
        if not cands:
            return []
        if self._is_v2_or_v3:
            return self._score_v2_candidates_fast(
                state,
                chart_metric,
                goals,
                unmet_goals,
                cands,
                state_heuristic=state_heuristic,
                goal_op_cache=goal_op_cache,
                n_siblings=n_siblings,
                state_sig=state_sig,
                pts=pts,
                topo_cache=topo_cache,
                goal_target_cache=goal_target_cache,
                stage_ctx=stage_ctx,
            )
        if self._fast_hidden != 0:
            feats = candidate_features_batch(
                state,
                chart_metric,
                goals,
                unmet_goals,
                cands,
                state_heuristic=state_heuristic,
                goal_op_cache=goal_op_cache,
                n_siblings=n_siblings,
            )
            return self.score(feats)
        if any(
            c.get("operator_id") not in V1_OP_SET
            or (isinstance(c.get("goal_kind"), str) and c["goal_kind"] not in V1_GOAL_SET)
            for c in cands
        ) or any(g.goal_kind not in V1_GOAL_SET for g in goals):
            raise PolicyLoadError("OUT_OF_V1_ACTION_DOMAIN", "V1 policy received non-V1 candidate or goal")

        lw = self._lin_w
        if len(lw) != FEATURE_DIM:
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"weight dim {len(lw)} != {FEATURE_DIM}")

        s_idx = _STATE_SCALAR_IDX
        sib_n = len(cands) if n_siblings is None else n_siblings
        state_base = (
            self._lin_b
            + lw[s_idx] * (min(state.depth, 20) / 10.0)
            + lw[s_idx + 1] * (min(state.aux_count, 10) / 5.0)
            + lw[s_idx + 2] * (min(len(state.pending), 5) / 5.0)
            + lw[s_idx + 3] * float(len(unmet_goals))
            + lw[s_idx + 4] * float(len(goals))
            + lw[s_idx + 5] * (min(state_heuristic, 6.0) / 3.0)
            + lw[s_idx + 6] * math.log1p(sib_n)
        )
        rel_base_idx = _REL_BASE_IDX
        for rk in {r[0] for r in state.relations}:
            ri = _REL_IDX.get(rk)
            if ri is not None:
                state_base += lw[rel_base_idx + ri]

        pts = {oid: o.exact_value for oid, o in state.objects.items() if o.object_kind == "point3"}
        last_nid = state.nodes[-1].node_id if state.nodes else None
        op_counts = _count_op_uses(state.lineage)
        goal_first = goals[0] if goals else None
        goal_prepared: dict[Any, tuple[frozenset[str], tuple[tuple[str, tuple[Any, ...]], ...]]] = {}
        objs = state.objects
        last_node_map = state.last_node_by_object
        resolve_alias = state.resolve_alias
        state_goal_memo: dict[tuple[Any, str], bool] = {}

        c_idx = _BASE_PREFIX_LEN
        cat_off = len(OPERATOR_IDS)
        gk_off = cat_off + len(OP_CATEGORIES)
        w_aux_orig = lw[c_idx]
        w_pend = lw[c_idx + 1]
        w_nin = lw[c_idx + 2]
        w_ngoal = lw[c_idx + 3]
        w_gfrac = lw[c_idx + 4]
        w_naux = lw[c_idx + 5]
        w_nder = lw[c_idx + 6]
        w_nlast = lw[c_idx + 7]
        w_opuse = lw[c_idx + 8]

        out: list[float] = []
        for cand in cands:
            op = cand["operator_id"]
            spec = ALL_OPERATOR_SPECS.get(op)
            goal_kind = cand.get("goal_kind")
            prep = goal_prepared.get(goal_kind)
            if prep is None:
                gen_goal = next((g for g in goals if g.goal_kind == goal_kind), goal_first)
                prep = _prepare_goal_operand_matcher(state, gen_goal, pts, chart_metric, goal_op_cache)
                goal_prepared[goal_kind] = prep

            s = state_base
            oi = _OP_IDX.get(op)
            if oi is not None:
                s += lw[oi]
            ci = _semantic_cat_idx(op, spec, _CAT_IDX)
            if ci is not None:
                s += lw[cat_off + ci]
            gi = _GK_IDX.get(goal_kind) if isinstance(goal_kind, str) else None
            if gi is not None:
                s += lw[gk_off + gi]
            if cand.get("origin") == "AUXILIARY_CONSTRUCTION":
                s += w_aux_orig
            if cand.get("pending_id"):
                s += w_pend

            inputs = [resolve_alias(v) for v in cand["inputs"].values() if isinstance(v, str)]
            n_in = len(inputs)
            if n_in:
                n_goal = 0
                n_aux = 0
                n_der = 0
                n_last = 0
                for oid in inputs:
                    key = (goal_kind, oid)
                    is_g = state_goal_memo.get(key)
                    obj = objs.get(oid)
                    if is_g is None:
                        is_g = _match_goal_operand(obj, oid, prep, chart_metric, goal_op_cache)
                        state_goal_memo[key] = is_g
                    if is_g:
                        n_goal += 1
                    if obj is not None:
                        orig = obj.origin
                        if orig == "AUXILIARY_CONSTRUCTION":
                            n_aux += 1
                        elif orig == "DERIVED_OBJECT":
                            n_der += 1
                    if last_nid is not None and last_node_map.get(oid) == last_nid:
                        n_last += 1
                s += w_nin * (n_in / 4.0)
                if n_goal:
                    s += w_ngoal * (n_goal / 4.0) + w_gfrac * (n_goal / n_in)
                if n_aux:
                    s += w_naux * (n_aux / 4.0)
                if n_der:
                    s += w_nder * (n_der / 4.0)
                if n_last:
                    s += w_nlast * (n_last / 4.0)

            op_uses = op_counts.get(op, 0)
            if op_uses:
                s += w_opuse * (min(op_uses, 4) / 4.0)
            out.append(s)
        return out


def validate_policy_artifact(art: dict[str, Any]) -> None:
    if not isinstance(art, dict) or art.get("schema_version") != POLICY_ARTIFACT_SCHEMA:
        raise PolicyLoadError("INCOMPATIBLE_ARTIFACT_SCHEMA", str(art.get("schema_version") if isinstance(art, dict) else type(art)))
    fschema = art.get("feature_schema")
    fnames = list(art.get("feature_names") or [])
    if fschema == POLICY_FEATURE_SCHEMA:
        if fnames != list(FEATURE_NAMES):
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", str(fschema))
        if art.get("operator_contract") != operator_contract_hash():
            raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash()}")
        d = FEATURE_DIM
    elif fschema == POLICY_FEATURE_SCHEMA_V2:
        if not fnames or len(set(fnames)) != len(fnames) or any(n not in V2_FEATURE_INDEX for n in fnames):
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"invalid V2 feature_names in {fschema}")
        if art.get("operator_contract") != operator_contract_hash_v2():
            raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash_v2()}")
        d = len(fnames)
    elif fschema == POLICY_FEATURE_SCHEMA_V3:
        if not fnames or len(set(fnames)) != len(fnames) or any(n not in V3_FEATURE_INDEX for n in fnames):
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"invalid V3 feature_names in {fschema}")
        if art.get("operator_contract") != operator_contract_hash_v2():
            raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash_v2()}")
        d = len(fnames)
    elif fschema == POLICY_FEATURE_SCHEMA_V4:
        if not fnames or len(set(fnames)) != len(fnames) or any(n not in V4_FEATURE_INDEX for n in fnames):
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"invalid V4 feature_names in {fschema}")
        if art.get("operator_contract") != operator_contract_hash_v2():
            raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash_v2()}")
        d = len(fnames)
    elif fschema == POLICY_FEATURE_SCHEMA_V5:
        if not fnames or len(set(fnames)) != len(fnames) or any(n not in V5_FEATURE_INDEX for n in fnames):
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"invalid V5 feature_names in {fschema}")
        if art.get("operator_contract") != operator_contract_hash_v2():
            raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash_v2()}")
        d = len(fnames)
    elif fschema == POLICY_FEATURE_SCHEMA_V6:
        if not fnames or len(set(fnames)) != len(fnames) or any(n not in V6_FEATURE_INDEX for n in fnames):
            raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"invalid V6 feature_names in {fschema}")
        if art.get("operator_contract") != operator_contract_hash_v2():
            raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash_v2()}")
        d = len(fnames)
    else:
        raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", str(fschema))
    for k in ("architecture", "normalization", "weights", "weights_sha256", "model_id", "model_version"):
        if k not in art:
            raise PolicyLoadError("CORRUPTED_WEIGHTS", f"missing {k}")
    if weights_payload_sha256(art) != art["weights_sha256"]:
        raise PolicyLoadError("CHECKSUM_MISMATCH", "weights payload sha256 does not match recorded weights_sha256")
    arch, w, norm = art["architecture"], art["weights"], art["normalization"]
    h = int(arch.get("hidden", -1))
    ok = _finite_matrix(norm.get("mean"), d, None) and _finite_matrix(norm.get("std"), d, None) and all(s > 0 for s in norm["std"])
    if h == 0:
        ok = ok and _finite_matrix(w.get("w"), d, None) and isinstance(w.get("b"), (int, float)) and math.isfinite(w["b"])
    elif h > 0:
        ok = ok and _finite_matrix(w.get("W1"), h, d) and _finite_matrix(w.get("b1"), h, None) and _finite_matrix(w.get("w2"), h, None)
        ok = ok and isinstance(w.get("b2"), (int, float)) and math.isfinite(w["b2"])
        if arch.get("residual"):
            ok = ok and _finite_matrix(w.get("w_skip"), d, None)
    else:
        ok = False
    if not ok:
        raise PolicyLoadError("CORRUPTED_WEIGHTS", "shape/finite check failed")


def load_policy_artifact(path: str | os.PathLike[str], *, expected_sha256: str | None = None) -> ConstructionPolicy:
    p = Path(path)
    if not p.is_file():
        raise PolicyLoadError("MISSING_MODEL_ARTIFACT", str(p))
    raw = p.read_bytes()
    file_sha = hashlib.sha256(raw).hexdigest()
    if expected_sha256 is not None and file_sha != expected_sha256:
        raise PolicyLoadError("CHECKSUM_MISMATCH", f"file sha256 {file_sha[:16]} != pinned {expected_sha256[:16]}")
    try:
        art = json.loads(raw.decode("utf-8"))
    except Exception as exc:
        raise PolicyLoadError("CORRUPTED_WEIGHTS", f"not JSON: {exc}") from exc
    validate_policy_artifact(art)
    return ConstructionPolicy(artifact=art, file_sha256=file_sha)


#: A relative `AXO_MODEL2_POLICY_PATH` is read from `backend/` (where `policy_artifacts/` ships with the code), never from
#: the process cwd, so a fresh checkout or the Docker image (`/app`) loads the same pinned bytes.
_BACKEND_DIR = Path(__file__).resolve().parents[3]

#: Verified artifacts by (resolved path, size, mtime_ns, pin). The hook builds a guide per request; re-reading and
#: re-hashing the same immutable file each time cost ~0.5 ms of every guided request. Any change of the file's size or
#: mtime (or of the pin) misses the key and re-runs the full `load_policy_artifact` verification; failures are never kept.
_VERIFIED_POLICIES: dict[tuple[str, int, int, str], "ConstructionPolicy"] = {}


def _load_pinned_policy(path: str, pin: str) -> "ConstructionPolicy":
    p = Path(path)
    if not p.is_file():
        return load_policy_artifact(p, expected_sha256=pin)  # raises MISSING_MODEL_ARTIFACT
    st = p.stat()
    key = (str(p.resolve()), st.st_size, st.st_mtime_ns, pin)
    pol = _VERIFIED_POLICIES.get(key)
    if pol is None:
        pol = load_policy_artifact(p, expected_sha256=pin)
        if len(_VERIFIED_POLICIES) >= 8:
            _VERIFIED_POLICIES.clear()
        _VERIFIED_POLICIES[key] = pol
    return pol


DEFAULT_MODEL2_POLICY_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
DEFAULT_MODEL2_POLICY_SHA256 = "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"
DEFAULT_MODEL2_POLICY_BETA = 0.5
DEFAULT_MODEL2_POLICY_FIRST_PLAN_ONLY = True
DEFAULT_MODEL2_POLICY_STALL_EXPANSIONS = 24
DEFAULT_MODEL2_POLICY_SHARE_OPERATOR_RESULTS = True

MS_V1_MODEL2_POLICY_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
MS_V1_MODEL2_POLICY_SHA256 = "e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294"
DOMAIN_AWARE_93D_MODEL2_POLICY_SHA256 = "1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f"
UNIFIED_REL98_MODEL2_POLICY_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json"
UNIFIED_REL98_MODEL2_POLICY_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
REL98_NEURAL_CANDIDATE_POLICY_PATH = "app/simulation/construction/policy_artifacts/axo-construction-policy-rel98-neural-candidate.json"
REL98_NEURAL_CANDIDATE_POLICY_SHA256 = "a55232171bb815fd254f83283f3a210b55831e842609909cdbb6947e6a89311e"
DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"

MODEL2_POLICY_PROFILES: dict[str, dict[str, Any]] = {
    "v5_shipped": {
        "default_path": DEFAULT_MODEL2_POLICY_PATH,
        "default_sha256": DEFAULT_MODEL2_POLICY_SHA256,
        "requires_explicit_artifact_env": False,
        "beta": DEFAULT_MODEL2_POLICY_BETA,
        "first_plan_only": DEFAULT_MODEL2_POLICY_FIRST_PLAN_ONLY,
        "goal_scoped_first_plan_only": False,
        "rekey_frontier_on_stop": True,
        "post_first_plan_max_calls": None,
        "stall_expansions": DEFAULT_MODEL2_POLICY_STALL_EXPANSIONS,
        "warmup_m0_expansions": 0,
        "share_operator_results": DEFAULT_MODEL2_POLICY_SHARE_OPERATOR_RESULTS,
        "restart_on_exhaustion": True,
        "fast_linear_scoring": False,
        "skip_single_candidate": False,
        "local_offset_only": False,
        "calibrated_adaptive_gate": False,
        "min_candidates": 1,
        "m0_ambiguity_margin": None,
        "enforce_trained_domain_guard": False,
        "mixed_domain_mode": "permissive_legacy",
        "preserve_multigoal_focus_across_plans": False,
    },
    "ms_v1_scoped": {
        "default_path": MS_V1_MODEL2_POLICY_PATH,
        "default_sha256": MS_V1_MODEL2_POLICY_SHA256,
        "requires_explicit_artifact_env": False,
        "beta": 0.75,
        "first_plan_only": False,
        "goal_scoped_first_plan_only": True,
        "rekey_frontier_on_stop": True,
        "post_first_plan_max_calls": None,
        "stall_expansions": 36,
        "warmup_m0_expansions": 0,
        "share_operator_results": True,
        "restart_on_exhaustion": True,
        "fast_linear_scoring": True,
        "skip_single_candidate": True,
        "local_offset_only": True,
        "calibrated_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 1.5,
        "enforce_trained_domain_guard": True,
        "mixed_domain_mode": "selective_normalized",
        "preserve_multigoal_focus_across_plans": True,
    },
    "domain_aware_93d_scoped_cap8": {
        "default_path": None,
        "default_sha256": DOMAIN_AWARE_93D_MODEL2_POLICY_SHA256,
        "requires_explicit_artifact_env": True,
        "beta": 0.75,
        "first_plan_only": False,
        "goal_scoped_first_plan_only": True,
        "rekey_frontier_on_stop": True,
        "post_first_plan_max_calls": 8,
        "stall_expansions": 36,
        "warmup_m0_expansions": 0,
        "share_operator_results": True,
        "restart_on_exhaustion": True,
        "fast_linear_scoring": True,
        "skip_single_candidate": True,
        "local_offset_only": True,
        "calibrated_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 1.5,
        "enforce_trained_domain_guard": True,
        "mixed_domain_mode": "safe_fallback",
        "preserve_multigoal_focus_across_plans": True,
    },
    "unified_rel98_consolidated": {
        "default_path": UNIFIED_REL98_MODEL2_POLICY_PATH,
        "default_sha256": UNIFIED_REL98_MODEL2_POLICY_SHA256,
        "requires_explicit_artifact_env": False,
        "beta": 0.75,
        "first_plan_only": False,
        "goal_scoped_first_plan_only": True,
        "rekey_frontier_on_stop": True,
        "post_first_plan_max_calls": None,
        "stall_expansions": 36,
        "warmup_m0_expansions": 0,
        "share_operator_results": True,
        "restart_on_exhaustion": True,
        "fast_linear_scoring": True,
        "skip_single_candidate": True,
        "local_offset_only": True,
        "calibrated_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 1.5,
        "enforce_trained_domain_guard": False,
        "mixed_domain_mode": "selective_normalized",
        "preserve_multigoal_focus_across_plans": True,
    },
    "rel98_neural_candidate": {
        "default_path": REL98_NEURAL_CANDIDATE_POLICY_PATH,
        "default_sha256": REL98_NEURAL_CANDIDATE_POLICY_SHA256,
        "requires_explicit_artifact_env": False,
        "beta": 0.75,
        "first_plan_only": False,
        "goal_scoped_first_plan_only": True,
        "rekey_frontier_on_stop": True,
        "post_first_plan_max_calls": None,
        "stall_expansions": 36,
        "warmup_m0_expansions": 0,
        "share_operator_results": True,
        "restart_on_exhaustion": True,
        "fast_linear_scoring": False,
        "skip_single_candidate": True,
        "local_offset_only": True,
        "calibrated_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 1.5,
        "enforce_trained_domain_guard": False,
        "mixed_domain_mode": "selective_normalized",
        "preserve_multigoal_focus_across_plans": True,
    },
}


def effective_trained_policy_config() -> dict[str, Any]:
    """Resolve effective Model 2 pin + controller config from env (explicit opt-in profiles; V5 default unchanged)."""
    raw_profile = os.getenv("AXO_MODEL2_POLICY_PROFILE")
    profile = DEFAULT_MODEL2_POLICY_PROFILE if (raw_profile is None or not raw_profile.strip()) else raw_profile.strip().lower()
    if profile not in MODEL2_POLICY_PROFILES:
        return {
            "configured": False,
            "invalid_profile_reason": "INVALID_POLICY_PROFILE",
            "profile": profile,
            "raw_path": None,
            "resolved_path": None,
            "sha256": None,
            "beta_str": "0.5",
            "first_plan_only": True,
            "goal_scoped_first_plan_only": False,
            "rekey_frontier_on_stop": True,
            "post_first_plan_max_calls": None,
            "stall_expansions": DEFAULT_MODEL2_POLICY_STALL_EXPANSIONS,
            "warmup_m0_expansions": 0,
            "share_operator_results": DEFAULT_MODEL2_POLICY_SHARE_OPERATOR_RESULTS,
            "restart_on_exhaustion": True,
            "fast_linear_scoring": False,
            "skip_single_candidate": False,
            "local_offset_only": False,
            "calibrated_adaptive_gate": False,
            "min_candidates": 1,
            "m0_ambiguity_margin": None,
            "enforce_trained_domain_guard": False,
            "mixed_domain_mode": "permissive_legacy",
            "preserve_multigoal_focus_across_plans": False,
        }

    prof = MODEL2_POLICY_PROFILES[profile]
    prof_default_path = prof["default_path"]
    prof_default_sha = prof["default_sha256"]

    raw_path = os.getenv("AXO_MODEL2_POLICY_PATH")
    raw_pin = os.getenv("AXO_MODEL2_POLICY_SHA256")
    configured = True
    path: str | None = None
    pin: str | None = None
    if prof["requires_explicit_artifact_env"]:
        if raw_path is None or not raw_path.strip() or raw_pin is None or not raw_pin.strip():
            configured = False
        else:
            path = raw_path.strip()
            pin = raw_pin.strip()
    elif raw_path is None and raw_pin is None:
        path, pin = prof_default_path, prof_default_sha
    elif (raw_path is not None and not raw_path.strip()) or (raw_pin is not None and not raw_pin.strip()):
        configured = False
    elif raw_path is not None:
        path = raw_path.strip()
        if raw_pin is not None:
            pin = raw_pin.strip()
        elif path == prof_default_path:
            pin = prof_default_sha
        else:
            configured = False
    else:
        path = prof_default_path
        pin = raw_pin.strip() if raw_pin is not None else None

    if configured and path and not Path(path).is_absolute():
        resolved_path = str(_BACKEND_DIR / path)
    else:
        resolved_path = path

    beta_raw = os.getenv("AXO_MODEL2_POLICY_BETA")
    beta_str = str(prof["beta"]) if (beta_raw is None or not beta_raw.strip()) else beta_raw.strip()

    first_raw = os.getenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY")
    first_plan_only = (
        bool(prof["first_plan_only"]) if first_raw is None else (first_raw.strip() == "1")
    )

    stall_raw = os.getenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS")
    if stall_raw is None:
        stall_expansions: int | None = prof["stall_expansions"]
    else:
        s = stall_raw.strip()
        stall_expansions = int(s) if s.isdigit() and int(s) > 0 else None

    warm_raw = os.getenv("AXO_MODEL2_POLICY_WARMUP_EXPANSIONS")
    warmup_m0_expansions = int(warm_raw.strip()) if warm_raw and warm_raw.strip().isdigit() else int(prof["warmup_m0_expansions"])

    share_raw = os.getenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS")
    share_operator_results = (
        bool(prof["share_operator_results"]) if share_raw is None else (share_raw.strip() == "1")
    )
    restart_raw = os.getenv("AXO_MODEL2_POLICY_RESTART")
    restart_on_exhaustion = bool(prof["restart_on_exhaustion"]) if restart_raw is None else (restart_raw.strip() != "0")

    return {
        "configured": configured,
        "invalid_profile_reason": None,
        "profile": profile,
        "raw_path": path,
        "resolved_path": resolved_path,
        "sha256": pin,
        "beta_str": beta_str,
        "first_plan_only": first_plan_only,
        "goal_scoped_first_plan_only": bool(prof["goal_scoped_first_plan_only"]),
        "rekey_frontier_on_stop": bool(prof["rekey_frontier_on_stop"]),
        "post_first_plan_max_calls": prof["post_first_plan_max_calls"],
        "stall_expansions": stall_expansions,
        "warmup_m0_expansions": warmup_m0_expansions,
        "share_operator_results": share_operator_results,
        "restart_on_exhaustion": restart_on_exhaustion,
        "fast_linear_scoring": bool(prof["fast_linear_scoring"]),
        "skip_single_candidate": bool(prof["skip_single_candidate"]),
        "local_offset_only": bool(prof["local_offset_only"]),
        "calibrated_adaptive_gate": bool(prof["calibrated_adaptive_gate"]),
        "min_candidates": int(prof["min_candidates"]),
        "m0_ambiguity_margin": prof["m0_ambiguity_margin"],
        "enforce_trained_domain_guard": bool(prof["enforce_trained_domain_guard"]),
        "mixed_domain_mode": str(prof["mixed_domain_mode"]),
        "preserve_multigoal_focus_across_plans": bool(prof["preserve_multigoal_focus_across_plans"]),
    }


def policy_guide_from_env() -> tuple["PolicyGuide | None", str | None]:
    """Resolve pinned Model 2 `PolicyGuide` (default `v5_shipped`, or explicit opt-in profile).
    Any missing/blank/tampered/incompatible/invalid-profile fault ⇒ (None, reason): caller runs deterministic M0."""
    cfg = effective_trained_policy_config()
    if cfg.get("invalid_profile_reason"):
        return None, str(cfg["invalid_profile_reason"])
    if not cfg["configured"] or not cfg["resolved_path"] or not cfg["sha256"]:
        return None, "MODEL_ARTIFACT_NOT_CONFIGURED"
    try:
        beta = float(cfg["beta_str"])
        if not math.isfinite(beta) or beta < 0:
            return None, "INVALID_POLICY_BETA"
        pol = _load_pinned_policy(cfg["resolved_path"], cfg["sha256"])
        guide = PolicyGuide(
            policy=pol,
            beta=beta,
            first_plan_only=bool(cfg["first_plan_only"]),
            goal_scoped_first_plan_only=bool(cfg["goal_scoped_first_plan_only"]),
            rekey_frontier_on_stop=bool(cfg["rekey_frontier_on_stop"]),
            post_first_plan_max_calls=cfg["post_first_plan_max_calls"],
            stall_expansions=cfg["stall_expansions"],
            warmup_m0_expansions=int(cfg["warmup_m0_expansions"]),
            share_operator_results=bool(cfg["share_operator_results"]),
            fast_linear_scoring=bool(cfg["fast_linear_scoring"]),
            skip_single_candidate=bool(cfg["skip_single_candidate"]),
            local_offset_only=bool(cfg["local_offset_only"]),
            calibrated_adaptive_gate=bool(cfg["calibrated_adaptive_gate"]),
            min_candidates=int(cfg["min_candidates"]),
            m0_ambiguity_margin=cfg["m0_ambiguity_margin"],
            enforce_trained_domain_guard=bool(cfg["enforce_trained_domain_guard"]),
            mixed_domain_mode=str(cfg["mixed_domain_mode"]),
        )
        return guide, None
    except PolicyLoadError as exc:
        return None, exc.code
    except ValueError:
        return None, "INVALID_POLICY_BETA"


# Search engines of the construction routes (`AXO_CONSTRUCTION_SEARCH_ENGINE`). Owner decision 2026-11-27
# (run `optimized-engine-production-hardening`): the product default is `optimized` = structural guard R1 + per-search
# operator reuse O2, whose search trajectory equals legacy. O1 (duplicate-plan replay skip) is NOT trajectory-equivalent
# (a duplicate whose own replay fails is dropped instead of expanded) and stays opt-in.
SEARCH_ENGINES: dict[str, dict[str, Any]] = {
    "optimized": {"resource_guard": "structural", "reuse_operator_results": True},
    "optimized-o1": {"resource_guard": "structural", "reuse_operator_results": True, "skip_duplicate_plan_verification": True},
    "optimized-s2": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
    },
    "optimized-prereq": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
    },
    "optimized-s2-prereq": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
    },
    "optimized-deep-prereq": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
    },
    "optimized-deep-prereq-certified": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
    },
    "optimized-s2-deep-prereq": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
    },
    "optimized-s2-deep-prereq-certified": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
    },
    # SBRC opt-in candidate (stage-b-search-budget-runtime-closure): identical Stage A to
    # `optimized-s2-deep-prereq-certified`; Stage B (after verified Plan 1) stops once 128 expansions pass without a NEW
    # verified plan, inside the unchanged global envelope (250 states / 600 operators / wall clock). Never the default.
    "optimized-s2-deep-prereq-certified-stage-b-progress": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "stage_b_progress_window": 128,
    },
    # CSISV research-only opt-in engines (never alter product defaults or SBRC/CIRC historical arms).
    "optimized-s2-ucs": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "stage_b_progress_window": 128,
        "disable_heuristic": True,
    },
    "optimized-s2-strategy-aware": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
    },
    "optimized-s2-strategy-aware-stage-b-progress": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "stage_b_progress_window": 128,
    },
    "optimized-s2-strategy-aware-novelty-stage-b-progress": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "enable_method_novelty_continuation": True,
        "stage_b_progress_window": 128,
    },
    "optimized-s2-cpseq-opt-res-stage-b-progress": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "enable_fast_target_resolution": True,
        "stage_b_progress_window": 128,
    },
    "optimized-s2-cpseq-inc-prereq-stage-b-progress": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "enable_fast_strategy_heuristic": True,
        "stage_b_progress_window": 128,
    },
    "optimized-s2-cpseq-stage-b-progress": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "enable_fast_target_resolution": True,
        "enable_fast_strategy_heuristic": True,
        "stage_b_progress_window": 128,
    },
    "optimized-s2-cpseq": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_certified_early_rejection": True,
        "enable_fast_target_resolution": True,
        "enable_fast_strategy_heuristic": True,
    },
    "optimized-s2-cinsl-symbolic": {
        "resource_guard": "structural",
        "reuse_operator_results": True,
        "skip_duplicate_plan_verification": True,
        "prune_redundant_root_actions": True,
        "enable_action_equivalence_pruning": True,
        "enable_prerequisite_intelligence": True,
        "enable_advanced_compositions": True,
        "enable_dependency_aware_heuristic": True,
        "enable_strategy_aware_prereq_heuristic": True,
        "enable_multigoal_prereq_sharing": True,
        "preserve_multigoal_focus_across_plans": True,
        "enable_lazy_pending_closure": True,
        "enable_method_novelty_continuation": True,
        "enable_certified_early_rejection": True,
        "enable_fast_target_resolution": True,
        "enable_fast_strategy_heuristic": True,
        "enable_direct_witness_stage_b_cut": True,
        "stage_b_progress_window": 128,
    },
    "legacy-r1": {"resource_guard": "structural"},  # rollback without operator reuse, still concurrency-safe
    "legacy": {},  # R0 tracemalloc: process-global, BLIND under concurrent searches — single-request debugging only
}
DEFAULT_SEARCH_ENGINE = "optimized"
OPTIMIZED_SEARCH_FLAGS = SEARCH_ENGINES["optimized-o1"]  # trajectory-preserving parity target (legacy == optimized-o1 on expanded_states)
OPTIMIZED_S2_SEARCH_FLAGS = SEARCH_ENGINES["optimized-s2"]  # Session 2 pruned search flags (fewer expansions, same verified plans)
OPTIMIZED_PREREQ_SEARCH_FLAGS = SEARCH_ENGINES["optimized-prereq"]

_OBJECTIVE_M0_COMPOSITIONAL_GOALS = frozenset({
    "angle_line_plane",
    "angle_plane_plane",
    "distance_skew_lines",
    "distance_planes",
    "section_area",
    "construct_section",
    "circumscribed_sphere_radius",
    "circumscribed_sphere_surface_area",
    "circumscribed_sphere_volume",
    "inscribed_sphere_radius",
    "inscribed_sphere_surface_area",
    "inscribed_sphere_volume",
})

_OBJECTIVE_M0_MULTIPLAN_ADVANCED_GOALS = _OBJECTIVE_M0_COMPOSITIONAL_GOALS | frozenset({
    "distance_point_line",
    "distance_point_plane",
    "distance_line_plane",
    "solid_volume",
    "polygon_area",
    "construct_point",
    "sphere_plane_section_radius",
    "sphere_plane_section_area",
    "construct_sphere_plane_section",
})


def select_objective_aware_m0_engine(
    frame: Any,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    *,
    max_plans: int = 3,
) -> str:
    """Domain-invariant, zero-oracle M0 selector aware of irrelevant pending closure & search objective."""
    from .prerequisites import compute_goal_relevant_pending_ids
    from .state import make_initial_search_state

    pending = tuple(getattr(frame, "pending_constructions", ()) or ())
    goals = tuple(goal_specs)
    if pending:
        if len(pending) >= 4:
            return "optimized-deep-prereq"
        init_st = make_initial_search_state(frame)
        rel_ids, irrel_ids = compute_goal_relevant_pending_ids(init_st, goals)
        if irrel_ids or (max_plans >= 2 and len(rel_ids) >= 2 and len(goals) >= 2):
            return "optimized-deep-prereq"
        return "optimized-prereq"
    adv_set = _OBJECTIVE_M0_MULTIPLAN_ADVANCED_GOALS if max_plans >= 2 else _OBJECTIVE_M0_COMPOSITIONAL_GOALS
    if len(goals) >= 2 or any(g.goal_kind in adv_set for g in goals):
        return "optimized-prereq"
    return "optimized"


def select_adaptive_m0_engine_v2(
    frame: Any,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    *,
    max_plans: int = 3,
) -> str:
    """Adaptive M0 selector v2: activates certified depth-0 early rejection on pending/sphere/deep workloads."""
    base = select_objective_aware_m0_engine(frame, goal_specs, max_plans=max_plans)
    if base == "optimized-deep-prereq":
        return "optimized-deep-prereq-certified"
    goals = tuple(goal_specs)
    pending = tuple(getattr(frame, "pending_constructions", ()) or ())
    if pending:
        return "optimized-deep-prereq-certified"
    for g in goals:
        gk = str(getattr(g, "goal_kind", "") or "")
        sk = str((getattr(g, "operands", None) or {}).get("sphere_kind") or "")
        if gk.startswith(("circumscribed_sphere_", "inscribed_sphere_")) or sk in ("circumscribed", "inscribed"):
            return "optimized-deep-prereq-certified"
    return base


def _apply_search_engine_env(plan_kwargs: dict[str, Any]) -> str:
    """Apply `AXO_CONSTRUCTION_SEARCH_ENGINE` (default `optimized`; an unknown value also gets the default) to this
    request's budget. Only the engine flags change; depth/expansion/wall-clock bounds are the caller's."""
    engine = (os.getenv("AXO_CONSTRUCTION_SEARCH_ENGINE") or DEFAULT_SEARCH_ENGINE).strip().lower()
    if engine not in SEARCH_ENGINES:
        engine = DEFAULT_SEARCH_ENGINE
    from dataclasses import replace

    from .planner import SearchBudget

    plan_kwargs["budget"] = replace(plan_kwargs.get("budget") or SearchBudget(), **{**_ENGINE_RESET, **SEARCH_ENGINES[engine]})
    return engine


# Every engine flag back to the SearchBudget default first, so an engine never inherits another's flags from the budget.
_ENGINE_RESET = {
    "resource_guard": "tracemalloc",
    "reuse_operator_results": False,
    "reuse_verified_proof_fragments": False,
    "skip_duplicate_plan_verification": False,
    "prune_redundant_root_actions": False,
    "enable_multigoal_prereq_sharing": False,
    "preserve_multigoal_focus_across_plans": False,
    "enable_prerequisite_intelligence": False,
    "enable_advanced_compositions": False,
    "enable_dependency_aware_heuristic": False,
    "enable_lazy_pending_closure": False,
    "enable_method_novelty_continuation": False,
    "enable_certified_early_rejection": False,
    "enable_action_equivalence_pruning": False,
    "enable_partial_order_reduction": False,
    "stage_b_max_expansions": None,
    "stage_b_progress_window": None,
    "enable_strategy_aware_prereq_heuristic": False,
    "enable_fast_target_resolution": False,
    "enable_fast_strategy_heuristic": False,
    "enable_direct_witness_stage_b_cut": False,
    "disable_heuristic": False,
}


def plan_for_advisor_mode(planner: Any, advisor_mode: str, **plan_kwargs: Any) -> Any:
    """Single entry used by the construction routes: `trained_policy` ⇒ guided search + M0 fallback.

    Default profile (`v5_shipped` when `AXO_MODEL2_POLICY_PROFILE` unset): `first_plan_only=1`,
    `stall_expansions=24`, `share_operator_results=1`, `beta=0.5`, shipped V5 artifact (`bd190eae...479abb`).
    Explicit opt-in profile (`ms_v1_scoped`, `domain_aware_93d_scoped_cap8`) enables Option C controller,
    Domain Guard, and coupled `preserve_multigoal_focus_across_plans=True` (only while guide is active)."""
    engine = _apply_search_engine_env(plan_kwargs)
    if advisor_mode != "trained_policy":
        res = planner.plan(**plan_kwargs)
        res.telemetry["search_engine"] = engine
        return res
    cfg = effective_trained_policy_config()
    guide, reason = policy_guide_from_env()
    if guide is not None:
        guide.first_plan_only = bool(cfg["first_plan_only"])
        guide.goal_scoped_first_plan_only = bool(cfg["goal_scoped_first_plan_only"])
        guide.rekey_frontier_on_stop = bool(cfg["rekey_frontier_on_stop"])
        guide.post_first_plan_max_calls = cfg["post_first_plan_max_calls"]
        guide.stall_expansions = cfg["stall_expansions"]
        guide.warmup_m0_expansions = int(cfg["warmup_m0_expansions"])
        guide.share_operator_results = bool(cfg["share_operator_results"])
        if cfg["preserve_multigoal_focus_across_plans"]:
            from dataclasses import replace

            from .planner import SearchBudget

            plan_kwargs["budget"] = replace(
                plan_kwargs.get("budget") or SearchBudget(),
                preserve_multigoal_focus_across_plans=True,
            )
    if not cfg["restart_on_exhaustion"] and guide is not None:
        res = planner.plan(policy_guide=guide, **plan_kwargs)
    else:
        res = plan_with_policy_fallback(planner, policy_guide=guide, **plan_kwargs)
    res.telemetry["search_engine"] = engine
    m0_restart = "policy_fallback" in res.telemetry
    pg_tel = (res.telemetry.get("policy_fallback") or {}).get("guide") or res.telemetry.get("policy_guidance") or {}
    disabled_reason = guide.disabled_reason if guide is not None else None
    skipped_calls = int(pg_tel.get("skipped_calls") or 0)
    if guide is None:
        fb_class = "ARTIFACT_FALLBACK"
    elif m0_restart:
        fb_class = "FULL_REQUEST_M0_FALLBACK"
    elif disabled_reason is not None and not str(disabled_reason).startswith("SWITCH_TO_M0"):
        fb_class = "POLICY_DISABLED"
    elif (disabled_reason is not None and str(disabled_reason).startswith("SWITCH_TO_M0")) or skipped_calls > 0:
        fb_class = "PER_STATE_M0_FALLBACK"
    else:
        fb_class = "NONE"

    res.telemetry["model2_policy"] = {
        "mode": "trained_policy",
        "profile": cfg["profile"],
        "loaded": guide is not None,
        "load_failure": reason,
        "model_id": guide.policy.model_id if guide is not None else None,
        "artifact_sha256": guide.policy.file_sha256 if guide is not None else None,
        "feature_schema": (guide.policy.artifact.get("feature_schema") if guide is not None else None),
        "policy_calls": guide.calls if guide is not None else 0,
        "policy_calls_before_first_plan": int(res.telemetry.get("policy_calls_before_first_plan") or 0),
        "policy_calls_after_first_plan": int(res.telemetry.get("policy_calls_after_first_plan") or 0),
        "policy_skipped_calls": skipped_calls,
        "skip_reasons": dict(pg_tel.get("skip_reasons") or {}),
        "switch_or_fallback": disabled_reason,
        "m0_restart": m0_restart,
        "fallback_classification": fb_class,
        "controller_effective": (
            {k: v for k, v in guide.telemetry().items() if not k.endswith("_ms_total")}
            if guide is not None
            else None
        ),
    }
    return res


def trained_policy_cache_identity() -> str:
    """Everything of `trained_policy` that shapes the plans a search returns (effective artifact pin + controller),
    or `""` when the server mode is not `trained_policy`. Part of the dynamic-construction cache namespace.
    Exact byte-for-byte parity is preserved for default `v5_shipped`; opt-in profiles emit distinct namespaces."""
    from .model2_advisor import resolve_model2_advisor_mode

    if resolve_model2_advisor_mode(None) != "trained_policy":
        return ""
    cfg = effective_trained_policy_config()
    pairs: list[tuple[str, str]] = [
        ("AXO_MODEL2_POLICY_SHA256", str(cfg["sha256"] or "")),
        ("AXO_MODEL2_POLICY_BETA", str(cfg["beta_str"])),
        ("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "1" if cfg["first_plan_only"] else "0"),
        ("AXO_MODEL2_POLICY_STALL_EXPANSIONS", str(cfg["stall_expansions"] or 0)),
        ("AXO_MODEL2_POLICY_WARMUP_EXPANSIONS", str(cfg["warmup_m0_expansions"])),
        ("AXO_MODEL2_POLICY_RESTART", "1" if cfg["restart_on_exhaustion"] else "0"),
        ("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "1" if cfg["share_operator_results"] else "0"),
    ]
    if cfg["profile"] != DEFAULT_MODEL2_POLICY_PROFILE or cfg.get("invalid_profile_reason"):
        pairs.extend([
            ("AXO_MODEL2_POLICY_PROFILE", str(cfg["profile"])),
            ("GOAL_SCOPED_FIRST_PLAN_ONLY", "1" if cfg["goal_scoped_first_plan_only"] else "0"),
            ("REKEY_FRONTIER_ON_STOP", "1" if cfg["rekey_frontier_on_stop"] else "0"),
            ("POST_FIRST_PLAN_MAX_CALLS", str(cfg["post_first_plan_max_calls"] or "")),
            ("MIXED_DOMAIN_MODE", str(cfg["mixed_domain_mode"])),
            ("PRESERVE_MULTIGOAL_FOCUS", "1" if cfg["preserve_multigoal_focus_across_plans"] else "0"),
        ])
    return "trained_policy|" + POLICY_GUIDE_VERSION + "|" + "|".join(f"{k}={v}" for k, v in pairs)


# ---------------------------------------------------------------------------------------------
# Search guidance (used inside DynamicConstructionPlanner.plan)
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class ConfidenceSupportProfile:
    """Offline-calibrated empirical support & Platt confidence parameters (zero future outcome leakage)."""

    op_goal_counts: dict[str, int] = field(default_factory=dict)  # key "op|goal"
    op_counts: dict[str, int] = field(default_factory=dict)
    goal_counts: dict[str, int] = field(default_factory=dict)
    stage_counts: dict[str, int] = field(default_factory=dict)
    total_decisions: int = 0
    support_min_pair_count: int = 1
    platt_weights: tuple[float, float, float, float, float] = (0.0, 0.0, 0.0, 0.0, 0.0)
    # Weights order: (bias, margin_norm, neg_entropy, top1_pair_ok, pair_ok_frac)

    def to_dict(self) -> dict[str, Any]:
        return {
            "op_goal_counts": dict(self.op_goal_counts),
            "op_counts": dict(self.op_counts),
            "goal_counts": dict(self.goal_counts),
            "stage_counts": dict(self.stage_counts),
            "total_decisions": int(self.total_decisions),
            "support_min_pair_count": int(self.support_min_pair_count),
            "platt_weights": list(self.platt_weights),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> ConfidenceSupportProfile:
        pw = tuple(float(x) for x in (data.get("platt_weights") or (0.0, 0.0, 0.0, 0.0, 0.0)))
        return cls(
            op_goal_counts={str(k): int(v) for k, v in (data.get("op_goal_counts") or {}).items()},
            op_counts={str(k): int(v) for k, v in (data.get("op_counts") or {}).items()},
            goal_counts={str(k): int(v) for k, v in (data.get("goal_counts") or {}).items()},
            stage_counts={str(k): int(v) for k, v in (data.get("stage_counts") or {}).items()},
            total_decisions=int(data.get("total_decisions") or 0),
            support_min_pair_count=int(data.get("support_min_pair_count") or 1),
            platt_weights=(pw + (0.0,) * 5)[:5],  # type: ignore[arg-type]
        )


@dataclass
class PolicyGuide:
    """Turns policy scores into child-priority offsets: beta * (−log softmax). Fail-closed to M0."""

    policy: Any
    beta: float = 1.0
    max_call_ms: float = 50.0
    max_failures: int = 1
    calls: int = 0
    failures: int = 0
    disabled_reason: str | None = None
    total_ms: float = 0.0
    # Search-controller options (default = V2 behaviour: guide the whole search).
    first_plan_only: bool = False  # after the first verified plan, alternatives are searched in M0 order
    goal_scoped_first_plan_only: bool = False  # stop guiding after Plan 1 only for single-goal problems (len(goals) == 1)
    rekey_frontier_on_stop: bool = True  # when guidance stops, re-key existing frontier entries back to M0 priorities
    post_first_plan_max_calls: int | None = None  # optional cap on post-Plan-1 policy calls before switching to M0
    stall_expansions: int | None = None  # no verified plan after N expansions ⇒ continue the SAME search in M0 order
    warmup_m0_expansions: int = 0  # M0-first k-escalation: 0 policy overhead on first k expansions; guides >= k+1 if unsolved
    share_operator_results: bool = False  # the M0 re-run after an exhausted guided search reuses its operator memo
    # Phase G/H opt-in fast-scoring & adaptive gate controls (all False / 0 by default -> unchanged baseline)
    fast_linear_scoring: bool = False
    skip_single_candidate: bool = False
    adaptive_post_filter: bool = False
    min_candidates: int = 1
    m0_ambiguity_margin: float | None = None
    progress_min_expansions: int = 0
    aux_only_gate: bool = False
    multistep_adaptive_gate: bool = False
    calibrated_adaptive_gate: bool = False
    enforce_trained_domain_guard: bool = False
    mixed_domain_mode: str = "permissive_legacy"  # "permissive_legacy" | "safe_fallback" | "selective_normalized"
    priority_mode: str = "cumulative_nll"
    score_temperature: float = 4.0
    local_offset_only: bool = False
    _trained_domain_cache: tuple[frozenset[str], frozenset[str]] | None = field(default=None, init=False, repr=False)
    _trained_pairs_cache: frozenset[tuple[str, str]] | None = field(default=None, init=False, repr=False)
    _invalid_domain_metadata: bool = field(default=False, init=False, repr=False)
    # Stage-aware transition controls (opt-in; default None keeps baseline single-guide behavior unchanged)
    stage_b_mode: str | None = None  # None | "stop_to_m0" | "goal_scoped_stop_to_m0" | "switch_policy" | "stage_conditioned"
    stage_b_guide: Any | None = None
    stage_b_rekey_frontier: bool = True
    # Runtime breakdown & isolated per-search caches (prevent cross-request singleton mutation)
    skipped_calls: int = 0
    skip_reasons: dict[str, int] = field(default_factory=dict)
    stage_a_calls: int = 0
    stage_b_calls: int = 0
    stage_a_skipped_calls: int = 0
    stage_b_skipped_calls: int = 0
    stage_switch_event: str | None = None
    stage_switch_rekey_ms: float = 0.0
    stage_b_policy_id: str | None = None
    gate_ms_total: float = 0.0
    feature_ms_total: float = 0.0
    inference_ms_total: float = 0.0
    fused_extract_and_score_ms_total: float = 0.0
    # Opt-in confidence-aware selective guidance (default None preserves baseline behavior 100%)
    confidence_mode: str | None = None  # None | "deterministic_rules" | "calibrated_benefit"
    confidence_profile: ConfidenceSupportProfile | None = None
    confidence_threshold: float = 0.55
    confidence_min_margin: float = 0.04
    confidence_min_pair_support: float = 0.25
    confidence_abstain_stage_b: bool = False
    confidence_abstain_on_m0_disagree_low_support: bool = True
    confidence_decisions: int = 0
    confidence_accepted: int = 0
    confidence_abstained: int = 0
    confidence_abstain_reasons: dict[str, int] = field(default_factory=dict)
    confidence_ms_total: float = 0.0
    confidence_score_type: str = "none"
    # Opt-in deterministic per-call budget (CIRC). The default "wall_clock" keeps the shipped behaviour byte-identical:
    # a call whose wall time exceeds `max_call_ms` disables guidance (POLICY_TIMEOUT). CIRC Cycle 2 showed that the only
    # observed POLICY_TIMEOUT was a 59 ms generation-2 GC pause landing inside a ~1 ms policy call, i.e. wall-clock noise.
    # "work_units" bounds the call by a deterministic work count instead (candidates x (state objects + 1) for
    # `offsets_for_candidates`, candidates for `offsets`), so trajectories no longer depend on GC/scheduler timing;
    # "wall_and_work_units" applies both (wall ceiling = `max_call_ms`). The request deadline still bounds the search.
    timeout_mode: str = "wall_clock"  # "wall_clock" | "work_units" | "wall_and_work_units"
    max_call_work_units: int = 4096
    max_call_work_units_seen: int = 0
    timeout_basis: str | None = None
    _state_topo_cache: dict[tuple[Any, ...], Any] = field(default_factory=dict, init=False, repr=False)
    _goal_target_cache: dict[tuple[Any, ...], Any] = field(default_factory=dict, init=False, repr=False)

    def record_skip(self, reason: str, gate_ms: float = 0.0, *, stage_b: bool = False) -> None:
        self.skipped_calls += 1
        if stage_b:
            self.stage_b_skipped_calls += 1
        else:
            self.stage_a_skipped_calls += 1
        self.skip_reasons[reason] = self.skip_reasons.get(reason, 0) + 1
        self.gate_ms_total += gate_ms

    def is_v2_schema(self) -> bool:
        art = getattr(self.policy, "artifact", None)
        return isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA_V2

    def is_v3_schema(self) -> bool:
        art = getattr(self.policy, "artifact", None)
        return isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA_V3

    def is_v4_schema(self) -> bool:
        art = getattr(self.policy, "artifact", None)
        return isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA_V4

    def is_v5_schema(self) -> bool:
        art = getattr(self.policy, "artifact", None)
        return isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA_V5

    def is_v6_schema(self) -> bool:
        art = getattr(self.policy, "artifact", None)
        return isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA_V6

    def evaluate_confidence(
        self,
        scores: list[float],
        cands: list[dict[str, Any]],
        goals: tuple[GoalSpec, ...],
        *,
        stage_ctx: Mapping[str, Any] | None = None,
    ) -> tuple[bool, float, str, dict[str, Any]]:
        """Pre-decision confidence evaluation separating score strength from domain support & risk."""
        if not scores or not cands:
            return False, 0.0, "empty_candidates", {}
        if len(scores) < 2:
            return False, 0.0, "single_candidate", {}
        temp = max(1e-6, float(self.score_temperature))
        sorted_idx = sorted(range(len(scores)), key=lambda i: float(scores[i]), reverse=True)
        top1_i = sorted_idx[0]
        top2_i = sorted_idx[1]
        mx = float(scores[top1_i])
        margin_raw = mx - float(scores[top2_i])
        margin_norm = min(1.0, max(0.0, margin_raw / temp))

        exps = [math.exp(max(-40.0, min(0.0, float(s) - mx))) for s in scores]
        z_sum = max(1e-12, sum(exps))
        probs = [e / z_sum for e in exps]
        entropy = -sum(p * math.log(max(1e-12, p)) for p in probs) / max(1e-12, math.log(float(len(scores))))
        entropy = min(1.0, max(0.0, entropy))
        m0_disagree = 1.0 if top1_i != 0 else 0.0
        is_stage_b = bool(stage_ctx and int(stage_ctx.get("solutions_found") or 0) >= 1)

        prof = self.confidence_profile
        min_cnt = int(prof.support_min_pair_count) if prof is not None else 1
        top1_pair_ok = 1.0
        pair_ok_frac = 1.0
        all_goals_supported = 1.0
        if prof is not None:
            def _has_pair(cd: Mapping[str, Any]) -> bool:
                op = str(cd.get("operator_id") or "")
                gk = cd.get("goal_kind")
                if isinstance(gk, str) and gk:
                    return prof.op_goal_counts.get(f"{op}|{gk}", 0) >= min_cnt
                return any(prof.op_goal_counts.get(f"{op}|{g.goal_kind}", 0) >= min_cnt for g in goals)

            top1_pair_ok = 1.0 if _has_pair(cands[top1_i]) else 0.0
            pair_ok_frac = sum(1 for c in cands if _has_pair(c)) / float(len(cands))
            if prof.goal_counts and goals:
                all_goals_supported = 1.0 if all(prof.goal_counts.get(g.goal_kind, 0) >= min_cnt for g in goals) else 0.0

        signals = {
            "score_margin_norm": round(margin_norm, 4),
            "normalized_entropy": round(entropy, 4),
            "top1_pair_supported": bool(top1_pair_ok >= 1.0),
            "pair_support_frac": round(pair_ok_frac, 4),
            "all_goals_supported": bool(all_goals_supported >= 1.0),
            "m0_top1_disagreement": bool(m0_disagree >= 1.0),
            "is_stage_b": is_stage_b,
        }
        if self.confidence_abstain_stage_b and is_stage_b:
            return False, 0.0, "stage_b_abstain", signals

        if str(self.confidence_mode) == "calibrated_benefit" and prof is not None and any(x != 0.0 for x in prof.platt_weights):
            self.confidence_score_type = "calibrated_probability"
            b0, w_m, w_e, w_t1, w_pf = prof.platt_weights
            logit = b0 + w_m * margin_norm + w_e * (1.0 - entropy) + w_t1 * top1_pair_ok + w_pf * pair_ok_frac
            logit = max(-30.0, min(30.0, logit))
            conf_score = 1.0 / (1.0 + math.exp(-logit))
            if margin_norm < self.confidence_min_margin:
                return False, conf_score, "low_margin", signals
            if self.confidence_abstain_on_m0_disagree_low_support and m0_disagree >= 1.0 and top1_pair_ok < 1.0:
                return False, conf_score, "unsupported_top1_disagreement", signals
            if pair_ok_frac < self.confidence_min_pair_support:
                return False, conf_score, "low_pair_support", signals
            if conf_score < self.confidence_threshold:
                return False, conf_score, "below_calibrated_threshold", signals
            return True, conf_score, "accepted", signals

        self.confidence_score_type = "heuristic_confidence_score"
        heur = 0.35 * top1_pair_ok + 0.25 * pair_ok_frac + 0.20 * all_goals_supported + 0.15 * min(1.0, margin_norm / 0.25) + 0.05 * (1.0 - entropy)
        if margin_norm < self.confidence_min_margin:
            return False, heur, "low_margin", signals
        if self.confidence_abstain_on_m0_disagree_low_support and m0_disagree >= 1.0 and top1_pair_ok < 1.0:
            return False, heur, "unsupported_top1_disagreement", signals
        if pair_ok_frac < self.confidence_min_pair_support:
            return False, heur, "low_pair_support", signals
        if heur < self.confidence_threshold:
            return False, heur, "below_heuristic_threshold", signals
        return True, heur, "accepted", signals

    def check_v1_domain_compatible(self, cands: list[dict[str, Any]], goals: tuple[GoalSpec, ...]) -> bool:
        art = getattr(self.policy, "artifact", None)
        if isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA:
            if any(
                c.get("operator_id") not in V1_OP_SET
                or (isinstance(c.get("goal_kind"), str) and c["goal_kind"] not in V1_GOAL_SET)
                for c in cands
            ) or any(g.goal_kind not in V1_GOAL_SET for g in goals):
                self.record_skip("out_of_v1_action_domain", 0.0)
                if self.disabled_reason is None:
                    self.disabled_reason = "SWITCH_TO_M0_OUT_OF_V1_DOMAIN"
                return False
            return True
        for c in cands:
            op_id = c.get("operator_id")
            if not isinstance(op_id, str) or op_id not in ALL_OPERATOR_SPECS:
                # An operator outside the full 35-op contract is a contract fault, not a domain gap:
                # fail closed to M0 for the rest of this search (pre-V3 behaviour preserved).
                self.record_skip("out_of_semantic_feature_domain", 0.0)
                self.failures += 1
                if self.failures >= self.max_failures and self.disabled_reason is None:
                    self.disabled_reason = "UNKNOWN_OPERATOR_CONTRACT_FAULT"
                return False
            spec = ALL_OPERATOR_SPECS[op_id]
            if op_id not in OPERATOR_SPECS and op_id not in _V3_SEMANTIC_ROLE_OP_MAP and spec.category not in _V2_CAT_IDX:
                self.record_skip("out_of_semantic_feature_domain", 0.0)
                return False
            cand_gk = c.get("goal_kind")
            if isinstance(cand_gk, str) and cand_gk and cand_gk not in _ALL_GOAL_REL_CONTRACTS:
                self.record_skip("out_of_semantic_feature_domain", 0.0)
                return False
        for g in goals:
            if g.goal_kind not in _ALL_GOAL_REL_CONTRACTS:
                self.record_skip("out_of_semantic_feature_domain", 0.0)
                return False
        return True

    def switch_reason(
        self,
        expanded_states: int,
        solutions: int,
        *,
        goal_count: int | None = None,
        post_first_plan_calls: int = 0,
    ) -> str | None:
        if (
            self.first_plan_only
            or self.stage_b_mode == "stop_to_m0"
            or ((self.goal_scoped_first_plan_only or self.stage_b_mode == "goal_scoped_stop_to_m0") and goal_count == 1)
        ) and solutions >= 1:
            return "SWITCH_TO_M0_AFTER_FIRST_PLAN"
        if (
            self.post_first_plan_max_calls is not None
            and solutions >= 1
            and post_first_plan_calls >= self.post_first_plan_max_calls
        ):
            return "SWITCH_TO_M0_POST_PLAN_BUDGET"
        if self.stall_expansions is not None and solutions == 0 and expanded_states >= self.stall_expansions:
            return "SWITCH_TO_M0_ON_STALL"
        return None

    def _resolve_trained_domain(self) -> tuple[frozenset[str], frozenset[str]] | None:
        if self._invalid_domain_metadata:
            return None
        if self._trained_domain_cache is not None:
            return self._trained_domain_cache
        art = getattr(self.policy, "artifact", None)
        if not isinstance(art, dict):
            self._invalid_domain_metadata = True
            return None

        if "trained_op_goal_pairs" in art:
            pairs_raw = art.get("trained_op_goal_pairs")
            if not isinstance(pairs_raw, (list, tuple)):
                self._invalid_domain_metadata = True
                return None
            parsed_pairs: set[tuple[str, str]] = set()
            for pair in pairs_raw:
                if (
                    not isinstance(pair, (list, tuple))
                    or len(pair) != 2
                    or not isinstance(pair[0], str)
                    or not isinstance(pair[1], str)
                    or not pair[0]
                    or not pair[1]
                ):
                    self._invalid_domain_metadata = True
                    return None
                parsed_pairs.add((pair[0], pair[1]))
            self._trained_pairs_cache = frozenset(parsed_pairs)

        has_ops_key = "trained_ops" in art
        has_goals_key = "trained_goals" in art
        if has_ops_key or has_goals_key:
            ops_raw = art.get("trained_ops")
            goals_raw = art.get("trained_goals")
            if (
                not has_ops_key
                or not has_goals_key
                or not isinstance(ops_raw, (list, tuple))
                or not isinstance(goals_raw, (list, tuple))
                or not ops_raw
                or not goals_raw
                or not all(isinstance(x, str) and x for x in ops_raw)
                or not all(isinstance(x, str) and x for x in goals_raw)
            ):
                self._invalid_domain_metadata = True
                return None
            self._trained_domain_cache = (frozenset(ops_raw), frozenset(goals_raw))
            return self._trained_domain_cache

        schema = art.get("feature_schema")
        if schema == POLICY_FEATURE_SCHEMA:
            self._trained_domain_cache = (frozenset(V1_OP_SET), frozenset(V1_GOAL_SET))
            return self._trained_domain_cache
        fnames = art.get("feature_names")
        if not isinstance(fnames, (list, tuple)) or not fnames or not all(isinstance(x, str) for x in fnames):
            self._invalid_domain_metadata = True
            return None
        full_dim = (
            V6_FEATURE_DIM
            if schema == POLICY_FEATURE_SCHEMA_V6
            else (
                V5_FEATURE_DIM
                if schema == POLICY_FEATURE_SCHEMA_V5
                else (
                    V4_FEATURE_DIM
                    if schema == POLICY_FEATURE_SCHEMA_V4
                    else (V3_FEATURE_DIM if schema == POLICY_FEATURE_SCHEMA_V3 else V2_FEATURE_DIM)
                )
            )
        )
        active_indices: set[int] | None = None
        if len(fnames) >= full_dim:
            arch = art.get("architecture") or {}
            hidden = int(arch.get("hidden", 0) or 0)
            weights = art.get("weights") or {}
            if hidden == 0 and isinstance(weights.get("w"), (list, tuple)):
                active_indices = {i for i, val in enumerate(weights["w"]) if float(val) != 0.0}
            elif hidden > 0 and isinstance(weights.get("W1"), (list, tuple)):
                w1 = weights["W1"]
                active_indices = {i for i in range(len(fnames)) if any(i < len(row) and float(row[i]) != 0.0 for row in w1)}
        ops: set[str] = set()
        goals_set: set[str] = set()
        for idx, name in enumerate(fnames):
            if active_indices is not None and idx not in active_indices:
                continue
            if name.startswith("op="):
                ops.add(name[3:])
            elif name.startswith("goal="):
                goals_set.add(name[5:])
        self._trained_domain_cache = (frozenset(ops), frozenset(goals_set))
        return self._trained_domain_cache

    def _candidate_in_domain(
        self,
        cand: dict[str, Any],
        goals: tuple[GoalSpec, ...],
        trained_ops: frozenset[str],
        trained_goals: frozenset[str],
    ) -> bool:
        op_id = cand.get("operator_id")
        if not isinstance(op_id, str) or (trained_ops and op_id not in trained_ops):
            return False
        if self._trained_pairs_cache is not None:
            cand_gk = cand.get("goal_kind")
            if isinstance(cand_gk, str) and cand_gk:
                return (op_id, cand_gk) in self._trained_pairs_cache
            return any((op_id, g.goal_kind) in self._trained_pairs_cache for g in goals)
        if trained_goals:
            cand_gk = cand.get("goal_kind")
            if isinstance(cand_gk, str) and cand_gk:
                return cand_gk in trained_goals
        return True

    def is_in_trained_domain(self, cands: list[dict[str, Any]], goals: tuple[GoalSpec, ...]) -> bool:
        domain = self._resolve_trained_domain()
        if self._invalid_domain_metadata or domain is None:
            return False
        mode = str(self.mixed_domain_mode or "permissive_legacy")
        if mode not in ("permissive_legacy", "safe_fallback", "selective_normalized"):
            return False
        trained_ops, trained_goals = domain
        art = getattr(self.policy, "artifact", None)
        explicit = isinstance(art, dict) and "trained_ops" in art and "trained_goals" in art
        if explicit or mode == "safe_fallback":
            if trained_goals and any(g.goal_kind not in trained_goals for g in goals):
                return False
            if cands:
                per_cand = [self._candidate_in_domain(c, goals, trained_ops, trained_goals) for c in cands]
                if mode == "safe_fallback":
                    return all(per_cand)
                return any(per_cand)
            return True
        # Inferred from pruned feature_names (e.g., 83d subset where generic helpers were pruned out)
        # under permissive_legacy / selective_normalized: preserve compatibility on partial op/goal overlap.
        goal_unseen = bool(trained_goals) and all(g.goal_kind not in trained_goals for g in goals)
        if self._trained_pairs_cache is not None:
            ops_all_unseen = bool(cands) and all(
                not self._candidate_in_domain(c, goals, trained_ops, trained_goals) for c in cands
            )
            if mode == "selective_normalized" and cands:
                if not any(self._candidate_in_domain(c, goals, trained_ops, trained_goals) for c in cands):
                    return False
        else:
            ops_all_unseen = bool(trained_ops) and bool(cands) and all(
                isinstance(c.get("operator_id"), str) and c["operator_id"] not in trained_ops for c in cands
            )
        return not (goal_unseen and ops_all_unseen)

    def _scores_to_offsets(self, scores: Any, expected_len: int) -> list[float]:
        if not isinstance(scores, list) or len(scores) != expected_len:
            raise PolicyLoadError("UNKNOWN_ACTION_IDS", "score vector does not align with candidate set")
        if not all(isinstance(s, (int, float)) and math.isfinite(s) for s in scores):
            raise PolicyLoadError("NON_FINITE_SCORES", "NaN/Inf policy score")
        mode = str(self.priority_mode or "cumulative_nll")
        if mode == "bounded_local_margin":
            temp = max(1e-6, float(self.score_temperature))
            mx = max(scores)
            return [self.beta * math.tanh((mx - s) / temp) for s in scores]
        if mode == "rank_offset":
            if expected_len <= 1:
                return [0.0 for _ in scores]
            order = sorted(range(expected_len), key=lambda idx: scores[idx], reverse=True)
            ranks = [0] * expected_len
            prev_s: float | None = None
            cur_rank = 0
            for pos, idx in enumerate(order):
                if prev_s is None or abs(float(scores[idx]) - prev_s) > 1e-12:
                    cur_rank = pos
                    prev_s = float(scores[idx])
                ranks[idx] = cur_rank
            denom = float(expected_len - 1)
            return [self.beta * (ranks[i] / denom) for i in range(expected_len)]
        if mode == "tie_break_only":
            temp = max(1e-6, float(self.score_temperature))
            mx = max(scores)
            return [1e-3 * self.beta * math.tanh((mx - s) / temp) for s in scores]
        if mode != "cumulative_nll":
            raise PolicyLoadError("INVALID_PRIORITY_MODE", mode)
        mx = max(scores)
        z = sum(math.exp(s - mx) for s in scores)
        return [self.beta * (math.log(z) - (s - mx)) for s in scores]

    def offsets(self, feats: list[list[float]]) -> list[float] | None:
        if self.disabled_reason is not None or not feats:
            return None
        t0 = time.perf_counter()
        try:
            scores = self.policy.score(feats)
            out = self._scores_to_offsets(scores, len(feats))
        except Exception as exc:  # any fault: deterministic fallback for the rest of this search
            self.failures += 1
            if self.failures >= self.max_failures:
                self.disabled_reason = getattr(exc, "code", None) or "POLICY_RUNTIME_FAULT"
            return None
        finally:
            ms = (time.perf_counter() - t0) * 1000.0
            self.total_ms += ms
            self.inference_ms_total += ms
            self.calls += 1
        if self._call_budget_exceeded(ms, len(feats)):
            self.disabled_reason = "POLICY_TIMEOUT"
            return None
        return out

    def _call_budget_exceeded(self, wall_ms: float, work_units: int) -> bool:
        """Per-call budget check. `wall_clock` (default) is the unchanged shipped rule."""
        mode = self.timeout_mode
        if mode == "wall_clock":
            return wall_ms > self.max_call_ms
        if work_units > self.max_call_work_units_seen:
            self.max_call_work_units_seen = work_units
        if mode not in ("work_units", "wall_and_work_units"):
            self.timeout_basis = "INVALID_TIMEOUT_MODE"  # fail closed: misconfiguration disables guidance (M0)
            return True
        if work_units > self.max_call_work_units:
            self.timeout_basis = "work_units"
            return True
        if mode == "wall_and_work_units" and wall_ms > self.max_call_ms:
            self.timeout_basis = "wall_clock"
            return True
        return False

    def offsets_for_candidates(
        self,
        state: Any,
        chart_metric: M.Metric,
        goals: tuple[GoalSpec, ...],
        unmet_goals: list[GoalSpec],
        cands: list[dict[str, Any]],
        *,
        state_heuristic: float,
        goal_op_cache: dict[Any, bool] | None = None,
        n_siblings: int | None = None,
        state_sig: str | None = None,
        pts: dict[str, Any] | None = None,
        stage_ctx: Mapping[str, Any] | None = None,
    ) -> list[float] | None:
        if self.disabled_reason is not None or not cands:
            return None
        if not self.check_v1_domain_compatible(cands, goals):
            return None
        if self.enforce_trained_domain_guard and not self.is_in_trained_domain(cands, goals):
            self.record_skip("out_of_trained_domain", 0.0)
            return None
        t0 = time.perf_counter()
        try:
            score_cands = cands
            in_domain_indices: list[int] | None = None
            if (
                self.enforce_trained_domain_guard
                and str(self.mixed_domain_mode or "permissive_legacy") == "selective_normalized"
            ):
                domain = self._resolve_trained_domain()
                art = getattr(self.policy, "artifact", None)
                explicit = isinstance(art, dict) and "trained_ops" in art and "trained_goals" in art and not self._invalid_domain_metadata
                if domain is not None and explicit and (not domain[1] or all(g.goal_kind in domain[1] for g in goals)):
                    t_ops, t_goals = domain
                    in_idx = [i for i, c in enumerate(cands) if self._candidate_in_domain(c, goals, t_ops, t_goals)]
                    if 0 < len(in_idx) < len(cands):
                        if len(in_idx) < 2:
                            out = [0.0 for _ in cands]
                            return out
                        in_domain_indices = in_idx
                        score_cands = [cands[i] for i in in_idx]

            fast_fn = getattr(self.policy, "score_candidates_fast", None)
            if self.fast_linear_scoring and getattr(self.policy, "_fast_hidden", 1) == 0 and fast_fn is not None:
                ti = time.perf_counter()
                try:
                    scores = fast_fn(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                        state_sig=state_sig,
                        pts=pts,
                        topo_cache=self._state_topo_cache,
                        goal_target_cache=self._goal_target_cache,
                        stage_ctx=stage_ctx,
                    )
                except TypeError:
                    scores = fast_fn(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                    )
                dt_fast = (time.perf_counter() - ti) * 1000.0
                self.fused_extract_and_score_ms_total += dt_fast
                self.inference_ms_total += dt_fast
            else:
                tf = time.perf_counter()
                if self.is_v6_schema():
                    cols = getattr(self.policy, "_v2_cols", None) or None
                    feats = candidate_features_v6_batch(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                        active_cols=cols,
                        stage_ctx=stage_ctx,
                    )
                elif self.is_v5_schema():
                    cols = getattr(self.policy, "_v2_cols", None) or None
                    feats = candidate_features_v5_batch(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                        active_cols=cols,
                        stage_ctx=stage_ctx,
                    )
                elif self.is_v4_schema():
                    cols = getattr(self.policy, "_v2_cols", None) or None
                    feats = candidate_features_v4_batch(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                        active_cols=cols,
                    )
                elif self.is_v3_schema():
                    cols = getattr(self.policy, "_v2_cols", None) or None
                    feats = candidate_features_v3_batch(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                        active_cols=cols,
                    )
                elif self.is_v2_schema():
                    cols = getattr(self.policy, "_v2_cols", None) or None
                    feats = candidate_features_v2_batch(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                        active_cols=cols,
                    )
                else:
                    feats = candidate_features_batch(
                        state,
                        chart_metric,
                        goals,
                        unmet_goals,
                        score_cands,
                        state_heuristic=state_heuristic,
                        goal_op_cache=goal_op_cache,
                        n_siblings=n_siblings,
                    )
                self.feature_ms_total += (time.perf_counter() - tf) * 1000.0
                ti = time.perf_counter()
                scores = self.policy.score(feats)
                self.inference_ms_total += (time.perf_counter() - ti) * 1000.0
            abstained = False
            if self.confidence_mode is not None and in_domain_indices is None:
                tc0 = time.perf_counter()
                allow, _c_score, c_reason, _csig = self.evaluate_confidence(scores, cands, goals, stage_ctx=stage_ctx)
                dt_conf = (time.perf_counter() - tc0) * 1000.0
                self.confidence_ms_total += dt_conf
                self.confidence_decisions += 1
                if not allow:
                    abstained = True
                    self.confidence_abstained += 1
                    self.confidence_abstain_reasons[c_reason] = self.confidence_abstain_reasons.get(c_reason, 0) + 1
                    is_sb = bool(stage_ctx and int(stage_ctx.get("solutions_found") or 0) >= 1)
                    self.record_skip(f"conf_abstain:{c_reason}", dt_conf, stage_b=is_sb)
                    return None
                self.confidence_accepted += 1
            if in_domain_indices is not None:
                if not isinstance(scores, list) or len(scores) != len(in_domain_indices):
                    raise PolicyLoadError("UNKNOWN_ACTION_IDS", "score vector does not align with in-domain candidate subset")
                if not all(isinstance(s, (int, float)) and math.isfinite(s) for s in scores):
                    raise PolicyLoadError("NON_FINITE_SCORES", "NaN/Inf policy score")
                mean_s = sum(float(s) for s in scores) / len(scores)
                norm_scores = [float(s) - mean_s for s in scores]
                in_offsets = self._scores_to_offsets(norm_scores, len(in_domain_indices))
                out = [0.0 for _ in cands]
                for sub_i, orig_i in enumerate(in_domain_indices):
                    out[orig_i] = in_offsets[sub_i]
            else:
                out = self._scores_to_offsets(scores, len(cands))
        except Exception as exc:  # fail closed to deterministic M0
            self.failures += 1
            if self.failures >= self.max_failures:
                self.disabled_reason = getattr(exc, "code", None) or "POLICY_RUNTIME_FAULT"
            return None
        finally:
            ms = (time.perf_counter() - t0) * 1000.0
            self.total_ms += ms
            if not locals().get("abstained", False):
                self.calls += 1
        if self._call_budget_exceeded(ms, len(cands) * (len(getattr(state, "objects", None) or ()) + 1)):
            self.disabled_reason = "POLICY_TIMEOUT"
            return None
        return out

    def telemetry(self) -> dict[str, Any]:
        return {
            "guide_version": POLICY_GUIDE_VERSION,
            "model_id": getattr(self.policy, "model_id", type(self.policy).__name__),
            "beta": self.beta,
            "first_plan_only": self.first_plan_only,
            "goal_scoped_first_plan_only": self.goal_scoped_first_plan_only,
            "rekey_frontier_on_stop": self.rekey_frontier_on_stop,
            "post_first_plan_max_calls": self.post_first_plan_max_calls,
            "stall_expansions": self.stall_expansions,
            "warmup_m0_expansions": self.warmup_m0_expansions,
            "fast_linear_scoring": self.fast_linear_scoring,
            "skip_single_candidate": self.skip_single_candidate,
            "adaptive_post_filter": self.adaptive_post_filter,
            "multistep_adaptive_gate": self.multistep_adaptive_gate,
            "calibrated_adaptive_gate": self.calibrated_adaptive_gate,
            "enforce_trained_domain_guard": self.enforce_trained_domain_guard,
            "mixed_domain_mode": self.mixed_domain_mode,
            "priority_mode": self.priority_mode,
            "score_temperature": self.score_temperature,
            "local_offset_only": self.local_offset_only,
            "min_candidates": self.min_candidates,
            "m0_ambiguity_margin": self.m0_ambiguity_margin,
            "progress_min_expansions": self.progress_min_expansions,
            "aux_only_gate": self.aux_only_gate,
            "calls": self.calls,
            "stage_a_calls": self.stage_a_calls,
            "stage_b_calls": self.stage_b_calls,
            "skipped_calls": self.skipped_calls,
            "stage_a_skipped_calls": self.stage_a_skipped_calls,
            "stage_b_skipped_calls": self.stage_b_skipped_calls,
            "stage_b_mode": self.stage_b_mode,
            "stage_switch_event": self.stage_switch_event,
            "stage_switch_rekey_ms": round(self.stage_switch_rekey_ms, 3),
            "stage_b_policy_id": self.stage_b_policy_id,
            "skip_reasons": dict(self.skip_reasons),
            "failures": self.failures,
            "fallback_reason": self.disabled_reason,
            "policy_ms_total": round(self.total_ms, 3),
            "gate_ms_total": round(self.gate_ms_total, 3),
            "feature_ms_total": round(self.feature_ms_total, 3),
            "inference_ms_total": round(self.inference_ms_total, 3),
            "fused_extract_and_score_ms_total": round(self.fused_extract_and_score_ms_total, 3),
            **({
                "confidence_mode": self.confidence_mode,
                "confidence_score_type": self.confidence_score_type,
                "confidence_decisions": self.confidence_decisions,
                "confidence_accepted": self.confidence_accepted,
                "confidence_abstained": self.confidence_abstained,
                "confidence_abstain_reasons": dict(self.confidence_abstain_reasons),
                "confidence_ms_total": round(self.confidence_ms_total, 3),
            } if self.confidence_mode is not None else {}),
            **({
                "timeout_mode": self.timeout_mode,
                "max_call_work_units": self.max_call_work_units,
                "max_call_work_units_seen": self.max_call_work_units_seen,
                "timeout_basis": self.timeout_basis,
            } if self.timeout_mode != "wall_clock" else {}),
        }


BUDGET_EXHAUSTION_STATUSES = frozenset({"NO_PLAN_FOUND_WITHIN_BUDGET", "SEARCH_RESOURCE_LIMIT", "SEARCH_TIMEOUT"})


def plan_with_policy_fallback(planner: Any, *, policy_guide: Any | None, share_deadline: bool = False, **plan_kwargs: Any) -> Any:
    """Policy-guided search, then the deterministic M0 search if guidance exhausted the budget.

    A wrong priority can only cost budget (states are never added/dropped by the policy), so re-running
    M0 restores baseline completeness. Refusals decided before search (missing/contradictory/unsupported)
    are not re-run. The returned telemetry records `policy_fallback`.

    `share_deadline=True` (candidate F1): both phases share ONE request clock of `budget.max_wall_clock_ms`
    — the fallback does not get a fresh wall clock. Expansion/operator budgets are per phase.
    """
    if share_deadline and "deadline" not in plan_kwargs:
        budget = plan_kwargs.get("budget")
        wall = budget.max_wall_clock_ms if budget is not None else 2000.0
        plan_kwargs["deadline"] = time.perf_counter() + wall / 1000.0
    # Shared operator memo (opt-in): the re-run below expands EXACTLY the M0 trajectory, it only skips re-executing the
    # operators the guided phase already ran on this frame (pure function of operator + exact inputs + params + metric).
    shared = {"shared_op_cache": {}} if getattr(policy_guide, "share_operator_results", False) else {}
    res = planner.plan(policy_guide=policy_guide, **shared, **plan_kwargs)
    if policy_guide is None or res.status not in BUDGET_EXHAUSTION_STATUSES:
        return res
    det = planner.plan(policy_guide=None, **shared, **plan_kwargs)
    det.telemetry["policy_fallback"] = {"reason": "GUIDED_SEARCH_EXHAUSTED_BUDGET", "guided_status": res.status, "guided_expanded_states": res.telemetry.get("expanded_states"), **({"guide": policy_guide.telemetry()} if hasattr(policy_guide, "telemetry") else {})}
    return det


# ---------------------------------------------------------------------------------------------
# Experience collection (bounded; synthetic/benchmark use only — never wired to user traffic)
# ---------------------------------------------------------------------------------------------


@dataclass
class ExperienceLog:
    """Per-expansion decision records + verified solution receipts for one planner search."""

    max_expansions: int = 2000
    use_v2_features: bool = False
    use_v3_features: bool = False
    expansions: list[dict[str, Any]] = field(default_factory=list)
    solutions: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False

    def record_expansion(self, sig: str, depth: int, cands: list[dict[str, Any]], feats: list[list[float]], outcomes: list[dict[str, Any]]) -> None:
        if len(self.expansions) >= self.max_expansions:
            self.truncated = True
            return
        self.expansions.append({
            "state_sig": sig,
            "depth": depth,
            "candidates": [
                {"action_id": action_id(c), "operator_id": c["operator_id"], "goal_kind": c.get("goal_kind"), "features": f, **o}
                for c, f, o in zip(cands, feats, outcomes)
            ],
        })

    def record_solution(self, sig: str, *, verified: bool, failure_code: str | None, graph_sha256: str | None, answers: dict[str, str] | None, depth: int, aux: int) -> None:
        self.solutions.append({
            "state_sig": sig,
            "kernel_verified": verified,
            "failure_code": failure_code,
            "graph_sha256": graph_sha256,
            "answers": answers,
            "depth": depth,
            "aux_count": aux,
        })

    def export_research_trajectories(
        self,
        *,
        case_id: str,
        problem_category: str = "unknown",
        goal_kind: str = "unknown",
        advisor_mode: str = "deterministic",
        search_engine: str = "optimized-s2",
    ) -> list[dict[str, Any]]:
        """Export strictly 14-field decision trajectory records for offline Policy/Value research."""
        sol_by_sig = {s["state_sig"]: bool(s.get("kernel_verified")) for s in self.solutions}
        records: list[dict[str, Any]] = []
        for exp in self.expansions:
            st_sig = str(exp["state_sig"])
            depth = int(exp["depth"])
            for c in exp.get("candidates") or ():
                child_sig = c.get("child_sig")
                term_ok = bool(sol_by_sig.get(child_sig, False)) if child_sig else False
                records.append({
                    "case_id": case_id,
                    "problem_category": problem_category,
                    "goal_kind": goal_kind,
                    "advisor_mode": advisor_mode,
                    "search_engine": search_engine,
                    "state_sig": st_sig,
                    "depth": depth,
                    "action_id": str(c.get("action_id") or ""),
                    "operator_id": str(c.get("operator_id") or ""),
                    "candidate_goal_kind": str(c.get("goal_kind") or goal_kind),
                    "features": list(c.get("features") or []),
                    "outcome": str(c.get("outcome") or "NOT_EVALUATED"),
                    "child_sig": child_sig,
                    "terminal_verified": term_ok,
                })
        return records


def audit_policy_feature_coverage(policy: ConstructionPolicy | None = None) -> dict[str, Any]:
    """Phase H2 coverage audit across all 35 operators and 40 goal kinds (detect silent zero mappings)."""
    art = getattr(policy, "artifact", None) if policy is not None else None
    fnames = list(art.get("feature_names") or ()) if isinstance(art, dict) else []
    uses_op_ident = any(str(n).startswith("op=") for n in fnames)
    uses_goal_ident = any(str(n).startswith("goal=") for n in fnames)

    op_entries: list[dict[str, Any]] = []
    uncovered_ops: list[str] = []
    for oid in sorted(ALL_OPERATOR_SPECS):
        spec = ALL_OPERATOR_SPECS[oid]
        in_v2 = oid in OPERATOR_SPECS
        mapped_role = _V3_SEMANTIC_ROLE_OP_MAP.get(oid)
        cat_idx = _semantic_cat_idx(oid, spec, _V2_CAT_IDX)
        fam_proxy = _candidate_method_family_proxy(oid, None)
        covered = bool(spec is not None and cat_idx is not None and (in_v2 or mapped_role in OPERATOR_SPECS))
        if not covered:
            uncovered_ops.append(oid)
        op_entries.append({
            "operator_id": oid,
            "in_v2_frozen": in_v2,
            "in_research_v3": oid in RESEARCH_V3_OPERATOR_SPECS,
            "semantic_role_anchor": mapped_role or oid,
            "semantic_cat_resolved": cat_idx is not None,
            "category": spec.category,
            "derived_relationships": list(spec.derived_relationships),
            "estimated_cost": float(spec.estimated_cost),
            "method_family_proxy": fam_proxy,
            "covered": covered,
        })

    goal_entries: list[dict[str, Any]] = []
    uncovered_goals: list[str] = []
    for gk in sorted(ALL_GOAL_KINDS):
        in_v2 = gk in SUPPORTED_GOAL_KINDS
        mapped_goal = _V3_SEMANTIC_ROLE_GOAL_MAP.get(gk)
        in_contracts = gk in _ALL_GOAL_REL_CONTRACTS
        covered = bool(in_contracts and (in_v2 or mapped_goal in SUPPORTED_GOAL_KINDS))
        if not covered:
            uncovered_goals.append(gk)
        goal_entries.append({
            "goal_kind": gk,
            "in_v2_frozen": in_v2,
            "in_research_v3": gk in RESEARCH_V3_GOAL_KINDS,
            "semantic_role_anchor": mapped_goal or gk,
            "rel_contract": sorted(_ALL_GOAL_REL_CONTRACTS.get(gk, frozenset())),
            "covered": covered,
        })

    return {
        "schema_version": "gce-policy-feature-coverage-audit/1",
        "policy_model_id": policy.model_id if policy is not None else None,
        "feature_schema": art.get("feature_schema") if isinstance(art, dict) else None,
        "feature_dim": len(fnames) if fnames else None,
        "uses_explicit_op_identity_features": uses_op_ident,
        "uses_explicit_goal_identity_features": uses_goal_ident,
        "total_operators": len(ALL_OPERATOR_SPECS),
        "covered_operators": len(ALL_OPERATOR_SPECS) - len(uncovered_ops),
        "uncovered_operators": uncovered_ops,
        "total_goal_kinds": len(ALL_GOAL_KINDS),
        "covered_goal_kinds": len(ALL_GOAL_KINDS) - len(uncovered_goals),
        "uncovered_goal_kinds": uncovered_goals,
        "zero_silent_mapping_verified": (len(uncovered_ops) == 0 and len(uncovered_goals) == 0),
        "operators": op_entries,
        "goals": goal_entries,
    }


def classify_continuation_outcome(
    *,
    status: str,
    verified_solved: bool,
    rejected_invalid: bool,
    exhaustive_search_completed: bool,
    certified_impossibility_reason: str | None = None,
    budget_exhausted: bool = False,
    depth_truncated: bool = False,
    unexplored_branches: int = 0,
) -> tuple[str, dict[str, Any]]:
    """Phase H6 strict supervision labeler: never emit PROVEN_DEAD_END from bounded rollout cutoff alone."""
    if verified_solved and status == "GOAL_VERIFIED":
        return "SOLVED", {
            "proven_dead_end": False,
            "subreason": "VERIFIED_GOAL_SOLVED",
            "eligible_for_negative_supervision": False,
        }
    if rejected_invalid:
        return "REJECTED_INVALID", {
            "proven_dead_end": False,
            "subreason": certified_impossibility_reason or "ALGEBRAIC_OR_CONTRACT_REJECTION",
            "eligible_for_negative_supervision": True,
        }
    if certified_impossibility_reason:
        return "PROVEN_DEAD_END", {
            "proven_dead_end": True,
            "subreason": str(certified_impossibility_reason),
            "eligible_for_negative_supervision": True,
        }
    if (
        exhaustive_search_completed
        and not budget_exhausted
        and not depth_truncated
        and int(unexplored_branches) == 0
        and status in ("UNSOLVED", "NO_SOLUTION", "NO_PATH", "FAILED")
    ):
        return "PROVEN_DEAD_END", {
            "proven_dead_end": True,
            "subreason": "EXHAUSTIVE_SEARCH_NO_SOLUTION",
            "eligible_for_negative_supervision": True,
        }
    if budget_exhausted or status == "BUDGET_EXCEEDED":
        sub = "BUDGET_EXHAUSTED_CONTINUATION"
    elif depth_truncated:
        sub = "DEPTH_LIMITED_UNRESOLVED"
    elif int(unexplored_branches) > 0 or not exhaustive_search_completed:
        sub = "UNEXPLORED_CONTINUATION"
    else:
        sub = "UNKNOWN_OUTCOME"
    return "BOUNDED_UNRESOLVED", {
        "proven_dead_end": False,
        "subreason": sub,
        "eligible_for_negative_supervision": False,
    }
