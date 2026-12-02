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

import hashlib
import json
import math
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M

from .operators import OPERATOR_SPECS, SUPPORTED_GOAL_KINDS, GoalSpec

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
        spec = OPERATOR_SPECS.get(op)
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
        if spec is not None:
            ci = _CAT_IDX.get(spec.category)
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
    spec = OPERATOR_SPECS.get(op)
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
    vec += [1.0 if spec is not None and spec.category == c else 0.0 for c in OP_CATEGORIES]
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
    """Shared forward pass (runtime + trainer) — linear when hidden == 0, else one tanh hidden layer."""
    if int(arch["hidden"]) == 0:
        return weights["b"] + sum(w * xi for w, xi in zip(weights["w"], x))
    h = [math.tanh(b + sum(w * xi for w, xi in zip(row, x))) for row, b in zip(weights["W1"], weights["b1"])]
    return weights["b2"] + sum(w * hj for w, hj in zip(weights["w2"], h))


@dataclass
class ConstructionPolicy:
    """Frozen, validated policy artifact. Construct via `load_policy_artifact`."""

    artifact: dict[str, Any]
    file_sha256: str
    _fast_hidden: int = field(init=False, repr=False, default=0)
    _lin_w: list[float] = field(init=False, repr=False, default_factory=list)
    _lin_b: float = field(init=False, repr=False, default=0.0)
    _W1_s: list[list[float]] = field(init=False, repr=False, default_factory=list)
    _b1_s: list[float] = field(init=False, repr=False, default_factory=list)
    _w2: list[float] = field(init=False, repr=False, default_factory=list)
    _b2: float = field(init=False, repr=False, default=0.0)

    def __post_init__(self) -> None:
        arch = self.artifact["architecture"]
        w = self.artifact["weights"]
        norm = self.artifact["normalization"]
        mean, std = norm["mean"], norm["std"]
        inv_std = [1.0 / s for s in std]
        self._fast_hidden = int(arch["hidden"])
        if self._fast_hidden == 0:
            self._lin_w = [wi * inv_s for wi, inv_s in zip(w["w"], inv_std)]
            self._lin_b = float(w["b"]) - sum(wi * m * inv_s for wi, m, inv_s in zip(w["w"], mean, inv_std))
        else:
            self._W1_s = [[wi * inv_s for wi, inv_s in zip(row, inv_std)] for row in w["W1"]]
            self._b1_s = [
                float(bj) - sum(wi * m * inv_s for wi, m, inv_s in zip(row, mean, inv_std))
                for row, bj in zip(w["W1"], w["b1"])
            ]
            self._w2 = list(w["w2"])
            self._b2 = float(w["b2"])

    @property
    def model_id(self) -> str:
        return f"{self.artifact['model_id']}@{self.artifact['model_version']}"

    def score(self, feats: list[list[float]]) -> list[float]:
        out: list[float] = []
        tanh = math.tanh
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
        for f in feats:
            if len(f) != FEATURE_DIM:
                raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", f"feature dim {len(f)} != {FEATURE_DIM}")
            s = b2
            for row, bj, w2j in zip(w1_s, b1_s, w2):
                z = bj
                for wi, vi in zip(row, f):
                    if vi:
                        z += wi * vi
                s += w2j * tanh(z)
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
    ) -> list[float]:
        """Sparse linear scoring directly from state/candidate attributes (zero 86-dim list allocation)."""
        if not cands:
            return []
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
            spec = OPERATOR_SPECS.get(op)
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
            if spec is not None:
                ci = _CAT_IDX.get(spec.category)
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
    if art.get("feature_schema") != POLICY_FEATURE_SCHEMA or list(art.get("feature_names") or []) != list(FEATURE_NAMES):
        raise PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA", str(art.get("feature_schema")))
    if art.get("operator_contract") != operator_contract_hash():
        raise PolicyLoadError("INCOMPATIBLE_OPERATOR_CONTRACT", f"{art.get('operator_contract')} != {operator_contract_hash()}")
    for k in ("architecture", "normalization", "weights", "weights_sha256", "model_id", "model_version"):
        if k not in art:
            raise PolicyLoadError("CORRUPTED_WEIGHTS", f"missing {k}")
    if weights_payload_sha256(art) != art["weights_sha256"]:
        raise PolicyLoadError("CHECKSUM_MISMATCH", "weights payload sha256 does not match recorded weights_sha256")
    arch, w, norm = art["architecture"], art["weights"], art["normalization"]
    d, h = FEATURE_DIM, int(arch.get("hidden", -1))
    ok = _finite_matrix(norm.get("mean"), d, None) and _finite_matrix(norm.get("std"), d, None) and all(s > 0 for s in norm["std"])
    if h == 0:
        ok = ok and _finite_matrix(w.get("w"), d, None) and isinstance(w.get("b"), (int, float)) and math.isfinite(w["b"])
    elif h > 0:
        ok = ok and _finite_matrix(w.get("W1"), h, d) and _finite_matrix(w.get("b1"), h, None) and _finite_matrix(w.get("w2"), h, None)
        ok = ok and isinstance(w.get("b2"), (int, float)) and math.isfinite(w["b2"])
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


def effective_trained_policy_config() -> dict[str, Any]:
    """Resolve effective Step 21 Option 1 (`Arm_C_Runtime_Adaptive_V5`) pin + controller config from env."""
    raw_path = os.getenv("AXO_MODEL2_POLICY_PATH")
    raw_pin = os.getenv("AXO_MODEL2_POLICY_SHA256")
    configured = True
    path: str | None = None
    pin: str | None = None
    if raw_path is None and raw_pin is None:
        path, pin = DEFAULT_MODEL2_POLICY_PATH, DEFAULT_MODEL2_POLICY_SHA256
    elif (raw_path is not None and not raw_path.strip()) or (raw_pin is not None and not raw_pin.strip()):
        configured = False
    elif raw_path is not None:
        path = raw_path.strip()
        if raw_pin is not None:
            pin = raw_pin.strip()
        elif path == DEFAULT_MODEL2_POLICY_PATH:
            pin = DEFAULT_MODEL2_POLICY_SHA256
        else:
            configured = False
    else:
        path = DEFAULT_MODEL2_POLICY_PATH
        pin = raw_pin.strip() if raw_pin is not None else None

    if configured and path and not Path(path).is_absolute():
        resolved_path = str(_BACKEND_DIR / path)
    else:
        resolved_path = path

    beta_raw = os.getenv("AXO_MODEL2_POLICY_BETA")
    beta_str = str(DEFAULT_MODEL2_POLICY_BETA) if (beta_raw is None or not beta_raw.strip()) else beta_raw.strip()

    first_raw = os.getenv("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY")
    first_plan_only = (
        DEFAULT_MODEL2_POLICY_FIRST_PLAN_ONLY if first_raw is None else (first_raw.strip() == "1")
    )

    stall_raw = os.getenv("AXO_MODEL2_POLICY_STALL_EXPANSIONS")
    if stall_raw is None:
        stall_expansions: int | None = DEFAULT_MODEL2_POLICY_STALL_EXPANSIONS
    else:
        s = stall_raw.strip()
        stall_expansions = int(s) if s.isdigit() and int(s) > 0 else None

    warm_raw = os.getenv("AXO_MODEL2_POLICY_WARMUP_EXPANSIONS")
    warmup_m0_expansions = int(warm_raw.strip()) if warm_raw and warm_raw.strip().isdigit() else 0

    share_raw = os.getenv("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS")
    share_operator_results = (
        DEFAULT_MODEL2_POLICY_SHARE_OPERATOR_RESULTS if share_raw is None else (share_raw.strip() == "1")
    )
    restart_raw = os.getenv("AXO_MODEL2_POLICY_RESTART")
    restart_on_exhaustion = True if restart_raw is None else (restart_raw.strip() != "0")

    return {
        "configured": configured,
        "raw_path": path,
        "resolved_path": resolved_path,
        "sha256": pin,
        "beta_str": beta_str,
        "first_plan_only": first_plan_only,
        "stall_expansions": stall_expansions,
        "warmup_m0_expansions": warmup_m0_expansions,
        "share_operator_results": share_operator_results,
        "restart_on_exhaustion": restart_on_exhaustion,
    }


def policy_guide_from_env() -> tuple["PolicyGuide | None", str | None]:
    """Resolve pinned Model 2 `PolicyGuide` (default `Arm_C_Runtime_Adaptive_V5` V5 + controller pin).
    Any missing/blank/tampered/incompatible fault ⇒ (None, reason): the caller runs the deterministic M0 planner."""
    cfg = effective_trained_policy_config()
    if not cfg["configured"] or not cfg["resolved_path"] or not cfg["sha256"]:
        return None, "MODEL_ARTIFACT_NOT_CONFIGURED"
    try:
        beta = float(cfg["beta_str"])
        if not math.isfinite(beta) or beta < 0:
            return None, "INVALID_POLICY_BETA"
        return PolicyGuide(policy=_load_pinned_policy(cfg["resolved_path"], cfg["sha256"]), beta=beta), None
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
    "legacy-r1": {"resource_guard": "structural"},  # rollback without operator reuse, still concurrency-safe
    "legacy": {},  # R0 tracemalloc: process-global, BLIND under concurrent searches — single-request debugging only
}
DEFAULT_SEARCH_ENGINE = "optimized"
OPTIMIZED_SEARCH_FLAGS = SEARCH_ENGINES["optimized-o1"]  # trajectory-preserving parity target (legacy == optimized-o1 on expanded_states)
OPTIMIZED_S2_SEARCH_FLAGS = SEARCH_ENGINES["optimized-s2"]  # Session 2 pruned search flags (fewer expansions, same verified plans)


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
    "skip_duplicate_plan_verification": False,
    "prune_redundant_root_actions": False,
}


def plan_for_advisor_mode(planner: Any, advisor_mode: str, **plan_kwargs: Any) -> Any:
    """Single entry used by the construction routes: `trained_policy` ⇒ guided search + M0 fallback.

    Default controller (`Arm_C_Runtime_Adaptive_V5` when unset): `first_plan_only=1`, `stall_expansions=24`,
    `share_operator_results=1`, `beta=0.5`, shipped V5 artifact (`bd190eae...479abb`)."""
    engine = _apply_search_engine_env(plan_kwargs)
    if advisor_mode != "trained_policy":
        res = planner.plan(**plan_kwargs)
        res.telemetry["search_engine"] = engine
        return res
    cfg = effective_trained_policy_config()
    guide, reason = policy_guide_from_env()
    if guide is not None:
        guide.first_plan_only = bool(cfg["first_plan_only"])
        guide.stall_expansions = cfg["stall_expansions"]
        guide.warmup_m0_expansions = int(cfg["warmup_m0_expansions"])
        guide.share_operator_results = bool(cfg["share_operator_results"])
    if not cfg["restart_on_exhaustion"] and guide is not None:
        res = planner.plan(policy_guide=guide, **plan_kwargs)
    else:
        res = plan_with_policy_fallback(planner, policy_guide=guide, **plan_kwargs)
    res.telemetry["search_engine"] = engine
    res.telemetry["model2_policy"] = {
        "mode": "trained_policy",
        "loaded": guide is not None,
        "load_failure": reason,
        "model_id": guide.policy.model_id if guide is not None else None,
        "artifact_sha256": guide.policy.file_sha256 if guide is not None else None,
        "policy_calls": guide.calls if guide is not None else 0,
        "switch_or_fallback": guide.disabled_reason if guide is not None else None,
        "m0_restart": "policy_fallback" in res.telemetry,
    }
    return res


def trained_policy_cache_identity() -> str:
    """Everything of `trained_policy` that shapes the plans a search returns (effective artifact pin + controller),
    or `""` when the server mode is not `trained_policy`. Part of the dynamic-construction cache namespace."""
    from .model2_advisor import resolve_model2_advisor_mode

    if resolve_model2_advisor_mode(None) != "trained_policy":
        return ""
    cfg = effective_trained_policy_config()
    pairs = (
        ("AXO_MODEL2_POLICY_SHA256", str(cfg["sha256"] or "")),
        ("AXO_MODEL2_POLICY_BETA", str(cfg["beta_str"])),
        ("AXO_MODEL2_POLICY_FIRST_PLAN_ONLY", "1" if cfg["first_plan_only"] else "0"),
        ("AXO_MODEL2_POLICY_STALL_EXPANSIONS", str(cfg["stall_expansions"] or 0)),
        ("AXO_MODEL2_POLICY_WARMUP_EXPANSIONS", str(cfg["warmup_m0_expansions"])),
        ("AXO_MODEL2_POLICY_RESTART", "1" if cfg["restart_on_exhaustion"] else "0"),
        ("AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS", "1" if cfg["share_operator_results"] else "0"),
    )
    return "trained_policy|" + POLICY_GUIDE_VERSION + "|" + "|".join(f"{k}={v}" for k, v in pairs)


# ---------------------------------------------------------------------------------------------
# Search guidance (used inside DynamicConstructionPlanner.plan)
# ---------------------------------------------------------------------------------------------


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
    # Runtime breakdown accumulators
    skipped_calls: int = 0
    skip_reasons: dict[str, int] = field(default_factory=dict)
    gate_ms_total: float = 0.0
    feature_ms_total: float = 0.0
    inference_ms_total: float = 0.0

    def record_skip(self, reason: str, gate_ms: float = 0.0) -> None:
        self.skipped_calls += 1
        self.skip_reasons[reason] = self.skip_reasons.get(reason, 0) + 1
        self.gate_ms_total += gate_ms

    def check_v1_domain_compatible(self, cands: list[dict[str, Any]], goals: tuple[GoalSpec, ...]) -> bool:
        art = getattr(self.policy, "artifact", None)
        if isinstance(art, dict) and art.get("feature_schema") == POLICY_FEATURE_SCHEMA:
            if any(
                c.get("operator_id") not in V1_OP_SET
                or (isinstance(c.get("goal_kind"), str) and c["goal_kind"] not in V1_GOAL_SET)
                for c in cands
            ) or any(g.goal_kind not in V1_GOAL_SET for g in goals):
                self.record_skip("out_of_v1_action_domain", 0.0)
                return False
        return True

    def switch_reason(self, expanded_states: int, solutions: int) -> str | None:
        if self.first_plan_only and solutions >= 1:
            return "SWITCH_TO_M0_AFTER_FIRST_PLAN"
        if self.stall_expansions is not None and solutions == 0 and expanded_states >= self.stall_expansions:
            return "SWITCH_TO_M0_ON_STALL"
        return None

    def _scores_to_offsets(self, scores: Any, expected_len: int) -> list[float]:
        if not isinstance(scores, list) or len(scores) != expected_len:
            raise PolicyLoadError("UNKNOWN_ACTION_IDS", "score vector does not align with candidate set")
        if not all(isinstance(s, (int, float)) and math.isfinite(s) for s in scores):
            raise PolicyLoadError("NON_FINITE_SCORES", "NaN/Inf policy score")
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
        if ms > self.max_call_ms:
            self.disabled_reason = "POLICY_TIMEOUT"
            return None
        return out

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
    ) -> list[float] | None:
        if self.disabled_reason is not None or not cands:
            return None
        if not self.check_v1_domain_compatible(cands, goals):
            return None
        t0 = time.perf_counter()
        try:
            fast_fn = getattr(self.policy, "score_candidates_fast", None)
            if self.fast_linear_scoring and getattr(self.policy, "_fast_hidden", 1) == 0 and fast_fn is not None:
                ti = time.perf_counter()
                scores = fast_fn(
                    state,
                    chart_metric,
                    goals,
                    unmet_goals,
                    cands,
                    state_heuristic=state_heuristic,
                    goal_op_cache=goal_op_cache,
                    n_siblings=n_siblings,
                )
                self.inference_ms_total += (time.perf_counter() - ti) * 1000.0
            else:
                tf = time.perf_counter()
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
                self.feature_ms_total += (time.perf_counter() - tf) * 1000.0
                ti = time.perf_counter()
                scores = self.policy.score(feats)
                self.inference_ms_total += (time.perf_counter() - ti) * 1000.0
            out = self._scores_to_offsets(scores, len(cands))
        except Exception as exc:  # fail closed to deterministic M0
            self.failures += 1
            if self.failures >= self.max_failures:
                self.disabled_reason = getattr(exc, "code", None) or "POLICY_RUNTIME_FAULT"
            return None
        finally:
            ms = (time.perf_counter() - t0) * 1000.0
            self.total_ms += ms
            self.calls += 1
        if ms > self.max_call_ms:
            self.disabled_reason = "POLICY_TIMEOUT"
            return None
        return out

    def telemetry(self) -> dict[str, Any]:
        return {
            "guide_version": POLICY_GUIDE_VERSION,
            "model_id": getattr(self.policy, "model_id", type(self.policy).__name__),
            "beta": self.beta,
            "first_plan_only": self.first_plan_only,
            "stall_expansions": self.stall_expansions,
            "warmup_m0_expansions": self.warmup_m0_expansions,
            "fast_linear_scoring": self.fast_linear_scoring,
            "skip_single_candidate": self.skip_single_candidate,
            "adaptive_post_filter": self.adaptive_post_filter,
            "min_candidates": self.min_candidates,
            "m0_ambiguity_margin": self.m0_ambiguity_margin,
            "progress_min_expansions": self.progress_min_expansions,
            "aux_only_gate": self.aux_only_gate,
            "calls": self.calls,
            "skipped_calls": self.skipped_calls,
            "skip_reasons": dict(self.skip_reasons),
            "failures": self.failures,
            "fallback_reason": self.disabled_reason,
            "policy_ms_total": round(self.total_ms, 3),
            "gate_ms_total": round(self.gate_ms_total, 3),
            "feature_ms_total": round(self.feature_ms_total, 3),
            "inference_ms_total": round(self.inference_ms_total, 3),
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
