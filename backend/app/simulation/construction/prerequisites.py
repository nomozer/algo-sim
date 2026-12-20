# -*- coding: utf-8 -*-
"""Cycle 1: Explicit AND/OR Goal Prerequisite Intelligence, Cycle Guards & Sub-Additive Heuristic.

Pure symbolic/deterministic planning intelligence layer. Never invokes LLMs, never depends on
problem IDs or vertex labels, and computes all Policy V4 Group G6 features strictly PRE-EXECUTION.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Iterable, Mapping

from app.simulation.geometry.exact import GeometryError, Line3, Plane3, Segment3

from .objects import canonical_line_key, canonical_plane_key, canonical_point_key, canonical_segment_key
from .operators import GoalSpec
from .state import PendingConstruction, PlannerSearchState


_COLLINEAR_PLANE_SENTINEL = "__COLLINEAR__"
_SKEW_PAR_OPS = frozenset(
    (
        "op.line_parallel_through_point",
        "op.plane_through_line_parallel_line",
        "op.plane_through_point_parallel_two_lines",
    )
)


@dataclass
class ExactTargetKeyCache:
    """Request-local bounded exact geometry canonical-key cache (zero cross-request state)."""

    line_keys: dict[tuple[Any, Any], str] = field(default_factory=dict)
    plane_keys: dict[tuple[Any, Any, Any], str] = field(default_factory=dict)
    segment_keys: dict[tuple[Any, Any], str] = field(default_factory=dict)
    canon_pts_keys: dict[Any, str] = field(default_factory=dict)
    max_entries: int = 4096

    def get_line_key(self, p0: Any, p1: Any) -> str:
        k = (p0, p1)
        res = self.line_keys.get(k)
        if res is None:
            res = canonical_line_key(Line3.through(p0, p1))
            if len(self.line_keys) < self.max_entries:
                self.line_keys[k] = res
                self.line_keys[(p1, p0)] = res
        return res

    def get_plane_key(self, p0: Any, p1: Any, p2: Any) -> str:
        k = (p0, p1, p2)
        res = self.plane_keys.get(k)
        if res is None:
            try:
                res = canonical_plane_key(Plane3.through(p0, p1, p2))
            except GeometryError:
                res = _COLLINEAR_PLANE_SENTINEL
            if len(self.plane_keys) < self.max_entries:
                self.plane_keys[k] = res
        return res

    def get_segment_key(self, p0: Any, p1: Any) -> str:
        k = (p0, p1)
        res = self.segment_keys.get(k)
        if res is None:
            res = canonical_segment_key(Segment3.between(p0, p1))
            if len(self.segment_keys) < self.max_entries:
                self.segment_keys[k] = res
                self.segment_keys[(p1, p0)] = res
        return res

    def canon_pts(self, ref: Any) -> str:
        if isinstance(ref, str):
            ck = ("s", ref)
            res = self.canon_pts_keys.get(ck)
            if res is None:
                res = f"id:{ref}"
                if len(self.canon_pts_keys) < self.max_entries:
                    self.canon_pts_keys[ck] = res
            return res
        if isinstance(ref, (list, tuple)) and all(isinstance(x, (str, int, float, bool, type(None))) for x in ref):
            ck = ("l", tuple(ref))
            res = self.canon_pts_keys.get(ck)
            if res is None:
                res = f"pts:{','.join(sorted(str(x) for x in ref))}"
                if len(self.canon_pts_keys) < self.max_entries:
                    self.canon_pts_keys[ck] = res
            return res
        return _canon_pts_key(ref)


@dataclass
class CompiledStrategyGoalContext:
    """Request-static goal topology + bounded exact state heuristic memo for strategy-aware M0."""

    key_cache: ExactTargetKeyCache = field(default_factory=ExactTargetKeyCache)
    h_memo: dict[tuple[Any, ...], float] = field(default_factory=dict)
    goal_tags: dict[int, tuple[str, ...]] = field(default_factory=dict)
    max_memo: int = 4096


def compile_strategy_goal_context(
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> CompiledStrategyGoalContext:
    """Precompute request-local strategy goal context once per `plan()` invocation."""
    kc = key_cache if key_cache is not None else ExactTargetKeyCache()
    gtags: dict[int, tuple[str, ...]] = {}
    for gs in goal_specs:
        # Warm static target key strings once
        for val in (gs.operands or {}).values():
            if isinstance(val, (str, list, tuple)):
                kc.canon_pts(val)
        gtags[id(gs)] = (gs.goal_kind,)
    return CompiledStrategyGoalContext(key_cache=kc, goal_tags=gtags)


@dataclass(frozen=True)
class PrerequisiteNode:
    """Single node in an explicit AND/OR prerequisite decomposition DAG."""

    node_id: str
    kind: str  # "AND" | "OR" | "LEAF"
    label: str
    target_key: str
    operator_hints: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    satisfied: bool = False
    cost_estimate: float = 0.0
    shared_goal_indices: tuple[int, ...] = ()
    downstream_pending_count: int = 0


@dataclass(frozen=True)
class PrerequisitePlan:
    """Decomposed AND/OR prerequisite DAG over one or more active GoalSpecs."""

    goal_key: str
    goal_kinds: tuple[str, ...]
    root_node_ids: tuple[str, ...]
    nodes_by_id: dict[str, PrerequisiteNode]
    topological_steps: tuple[str, ...]
    alternative_branches: tuple[tuple[str, ...], ...]
    shared_subgoal_keys: tuple[str, ...]
    unmet_leaf_count: int
    estimated_min_steps: float
    has_cycle: bool
    is_acyclic: bool
    active_prereq_ops: frozenset[str] = field(default_factory=frozenset)
    active_pending_ids: frozenset[str] = field(default_factory=frozenset)
    relevant_pending_ids: frozenset[str] = field(default_factory=frozenset)
    irrelevant_pending_ids: frozenset[str] = field(default_factory=frozenset)


def detect_prerequisite_cycle(nodes_by_id: Mapping[str, PrerequisiteNode | Mapping[str, Any]]) -> list[str] | None:
    """Return offending node IDs if any dependency cycle exists, else None."""
    state_mark: dict[str, int] = {}  # 0=unvisited, 1=visiting, 2=done
    parent_trace: list[str] = []

    def _deps_of(nid: str) -> tuple[str, ...]:
        nd = nodes_by_id.get(nid)
        if nd is None:
            return ()
        if isinstance(nd, PrerequisiteNode):
            return nd.dependencies
        return tuple(nd.get("dependencies") or ())

    def _dfs(nid: str) -> list[str] | None:
        mark = state_mark.get(nid, 0)
        if mark == 1:
            if nid in parent_trace:
                idx = parent_trace.index(nid)
                return [*parent_trace[idx:], nid]
            return [nid]
        if mark == 2:
            return None
        state_mark[nid] = 1
        parent_trace.append(nid)
        for dep in _deps_of(nid):
            if dep in nodes_by_id:
                cyc = _dfs(dep)
                if cyc is not None:
                    return cyc
        parent_trace.pop()
        state_mark[nid] = 2
        return None

    for nid in sorted(nodes_by_id.keys()):
        if state_mark.get(nid, 0) == 0:
            cyc = _dfs(nid)
            if cyc is not None:
                return cyc
    return None


def validate_dependency_acyclicity(target: Any) -> tuple[bool, list[str] | None]:
    """Verify DAG acyclicity for either a PrerequisitePlan, node map, or ConstructionProofGraph."""
    if isinstance(target, PrerequisitePlan):
        cyc = detect_prerequisite_cycle(target.nodes_by_id)
        return (cyc is None), cyc
    if isinstance(target, Mapping):
        cyc = detect_prerequisite_cycle(target)
        return (cyc is None), cyc
    # ConstructionProofGraph compatibility
    nodes = getattr(target, "nodes", ())
    if nodes:
        pseudo = {
            getattr(n, "node_id"): {"dependencies": tuple(getattr(n, "dependency_ids", ()) or ())}
            for n in nodes
            if getattr(n, "node_id", None)
        }
        cyc = detect_prerequisite_cycle(pseudo)
        return (cyc is None), cyc
    return True, None


_NON_OBJECT_OPERAND_KEYS = frozenset({"sphere_kind", "output_mode", "solid", "reason", "unit", "length_unit"})


def _iter_str_tokens(val: Any) -> list[str]:
    out: list[str] = []
    if isinstance(val, str):
        out.append(val)
    elif isinstance(val, (list, tuple)):
        for item in val:
            out.extend(_iter_str_tokens(item))
    elif isinstance(val, Mapping):
        for v in val.values():
            out.extend(_iter_str_tokens(v))
    return out


def compute_goal_relevant_pending_ids(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
) -> tuple[frozenset[str], frozenset[str]]:
    """Partition `state.pending` into `(relevant_ids, irrelevant_ids)` by backward operand reachability."""
    pending_rem = tuple(getattr(state, "pending", ()) or ())
    if not pending_rem:
        return frozenset(), frozenset()

    by_out: dict[str, list[PendingConstruction]] = {}
    unlabeled: list[PendingConstruction] = []
    for p in pending_rem:
        lbl = str(getattr(p, "output_label", "") or "").strip()
        if lbl:
            by_out.setdefault(lbl, []).append(p)
        else:
            unlabeled.append(p)

    queue: list[str] = []
    uncovered = False
    for gs in goal_specs:
        for ok, ov in (gs.operands or {}).items():
            if ok in _NON_OBJECT_OPERAND_KEYS:
                continue
            for tok in _iter_str_tokens(ov):
                res_tok = state.resolve_alias(tok)
                if res_tok not in state.objects and tok not in by_out and res_tok not in by_out:
                    uncovered = True
                queue.append(tok)
                if res_tok != tok:
                    queue.append(res_tok)

    if uncovered:
        return frozenset(p.req_id for p in pending_rem), frozenset()

    relevant: set[str] = set()
    for p in unlabeled:
        relevant.add(p.req_id)
        queue.extend(_iter_str_tokens(p.input_refs))

    visited: set[str] = set()
    while queue:
        tok = queue.pop(0)
        if not tok or tok in visited:
            continue
        visited.add(tok)
        matched = list(by_out.get(tok, ()))
        res_tok = state.resolve_alias(tok)
        if res_tok != tok:
            matched.extend(by_out.get(res_tok, ()))
        for p in matched:
            if p.req_id in relevant:
                continue
            relevant.add(p.req_id)
            for src_tok in _iter_str_tokens(p.input_refs):
                queue.append(src_tok)
                res_src = state.resolve_alias(src_tok)
                if res_src != src_tok:
                    queue.append(res_src)

    rel_ids = frozenset(relevant)
    irrel_ids = frozenset(p.req_id for p in pending_rem if p.req_id not in rel_ids)
    return rel_ids, irrel_ids


def _canon_pts_key(ref: Any) -> str:
    if isinstance(ref, str):
        return f"id:{ref}"
    if isinstance(ref, (list, tuple)):
        return f"pts:{','.join(sorted(str(x) for x in ref))}"
    return f"raw:{repr(ref)}"


def _resolve_point_ref_exists(state: PlannerSearchState, ref: Any) -> bool:
    return isinstance(ref, str) and state.resolve_alias(ref) in state.objects


def _resolve_line_ref_key(state: PlannerSearchState, ref: Any) -> str | None:
    if isinstance(ref, str):
        rid = state.resolve_alias(ref)
        obj = state.objects.get(rid)
        if obj is not None and obj.object_kind in ("line3", "segment3"):
            return obj.canonical_geom_key
    elif isinstance(ref, (list, tuple)) and len(ref) == 2:
        a = state.resolve_alias(str(ref[0]))
        b = state.resolve_alias(str(ref[1]))
        oa, ob = state.objects.get(a), state.objects.get(b)
        if oa is not None and ob is not None:
            for obj in state.objects.values():
                if obj.object_kind in ("line3", "segment3"):
                    ex = obj.exact_value
                    # Fast coordinate membership check via key match if segment or line
                    if hasattr(ex, "point_a") and {ex.point_a, ex.point_b} == {oa.exact_value, ob.exact_value}:
                        return obj.canonical_geom_key
    return None


def _resolve_plane_obj(
    state: PlannerSearchState,
    ref: Any,
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> tuple[bool, str | None]:
    """Return (plane_object_exists_in_state, canonical_plane_key_or_none)."""
    if isinstance(ref, str):
        rid = state.resolve_alias(ref)
        obj = state.objects.get(rid)
        if obj is not None and obj.object_kind == "plane3":
            return True, obj.canonical_geom_key
        return False, None
    if isinstance(ref, (list, tuple)) and len(ref) >= 3:
        pts_ex = []
        for x in ref[:3]:
            rx = state.resolve_alias(str(x))
            po = state.objects.get(rx)
            if po is None or po.object_kind != "point3":
                return False, None
            pts_ex.append(po.exact_value)
        if key_cache is not None and state.key_to_ids:
            pk = key_cache.get_plane_key(pts_ex[0], pts_ex[1], pts_ex[2])
            if pk != _COLLINEAR_PLANE_SENTINEL:
                for oid in state.key_to_ids.get(pk, ()):
                    o = state.objects.get(oid)
                    if o is not None and o.object_kind == "plane3":
                        return True, pk
                return False, None
        for o in state.objects.values():
            if o.object_kind == "plane3":
                pl = o.exact_value
                if pl.signed_eval(pts_ex[0]) == 0 and pl.signed_eval(pts_ex[1]) == 0 and pl.signed_eval(pts_ex[2]) == 0:
                    return True, o.canonical_geom_key
    return False, None


def _has_plane_or_3pts_ready(
    state: PlannerSearchState,
    ref: Any,
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> bool:
    ok, _ = _resolve_plane_obj(state, ref, key_cache=key_cache)
    return ok


def _pending_downstream_map(pending_list: tuple[PendingConstruction, ...]) -> dict[str, int]:
    """Count how many later pending items transitively depend on each pending output_label."""
    deps_of: dict[str, set[str]] = {}
    rev_graph: dict[str, list[str]] = {}
    label_to_req: dict[str, str] = {}
    for p in pending_list:
        label_to_req[p.output_label] = p.req_id
    for p in pending_list:
        parents: set[str] = set()
        for val in p.input_refs.values():
            if isinstance(val, str) and val in label_to_req:
                parents.add(label_to_req[val])
            elif isinstance(val, (list, tuple)):
                for sub in val:
                    if isinstance(sub, str) and sub in label_to_req:
                        parents.add(label_to_req[sub])
        deps_of[p.req_id] = parents
        for par in parents:
            rev_graph.setdefault(par, []).append(p.req_id)

    counts: dict[str, int] = {}
    for p in pending_list:
        seen: set[str] = set()
        stack = list(rev_graph.get(p.req_id, ()))
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack.extend(rev_graph.get(cur, ()))
        counts[p.req_id] = len(seen)
    return counts


def _resolve_point_obj_key(state: PlannerSearchState, ref: Any) -> tuple[bool, str | None, Any | None]:
    """Return (exists, canonical_point_key, exact_value) for a resolved `point3` object."""
    if not isinstance(ref, str):
        return False, None, None
    rid = state.resolve_alias(ref)
    obj = state.objects.get(rid)
    if obj is not None and obj.object_kind == "point3":
        return True, obj.canonical_geom_key, obj.exact_value
    return False, None, None


def _resolve_line_obj_exact(
    state: PlannerSearchState,
    ref: Any,
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> tuple[bool, str | None]:
    """Resolve a line or 2-point pair to an existing `line3` object key via alias, O(1) `key_to_ids`, or collinear scan."""
    if isinstance(ref, str):
        rid = state.resolve_alias(ref)
        obj = state.objects.get(rid)
        if obj is not None and obj.object_kind in ("line3", "segment3"):
            return True, obj.canonical_geom_key
        return False, None
    if isinstance(ref, (list, tuple)) and len(ref) == 2:
        ok0, _, p0 = _resolve_point_obj_key(state, ref[0])
        ok1, _, p1 = _resolve_point_obj_key(state, ref[1])
        if ok0 and ok1 and p0 is not None and p1 is not None and p0 != p1:
            if key_cache is not None and state.key_to_ids:
                lk = key_cache.get_line_key(p0, p1)
                for oid in state.key_to_ids.get(lk, ()):
                    obj = state.objects.get(oid)
                    if obj is not None and obj.object_kind == "line3":
                        return True, lk
                return False, None
            for obj in state.objects.values():
                if obj.object_kind == "line3":
                    lv = obj.exact_value
                    if (p0 - lv.point).cross(lv.direction).is_zero() and (p1 - lv.point).cross(lv.direction).is_zero():
                        return True, obj.canonical_geom_key
    return False, None


def _index_relations_by_kind(state: PlannerSearchState) -> dict[str, list[tuple[str, ...]]]:
    idx: dict[str, list[tuple[str, ...]]] = {}
    for rk, args in state.relations:
        idx.setdefault(rk, []).append(args)
    return idx


def _is_goal_satisfied_fast(
    state: PlannerSearchState,
    gs: GoalSpec,
    *,
    target_resolved: bool = False,
    key_cache: ExactTargetKeyCache | None = None,
    rels_by_kind: Mapping[str, list[tuple[str, ...]]] | None = None,
    obj_flags: Mapping[str, bool] | None = None,
    state_resolved: dict[tuple[Any, ...], Any] | None = None,
) -> bool:
    """Fast structural witness check using only valid `PlannerSearchState` fields."""
    gk = gs.goal_kind
    ops = gs.operands

    def _r_plane(ref: Any) -> tuple[bool, str | None]:
        if state_resolved is not None:
            ck = ("pl", tuple(ref) if isinstance(ref, list) else ref)
            res = state_resolved.get(ck)
            if res is None:
                res = _resolve_plane_obj(state, ref, key_cache=key_cache)
                state_resolved[ck] = res
            return res
        return _resolve_plane_obj(state, ref, key_cache=key_cache)

    def _r_line(ref: Any) -> tuple[bool, str | None]:
        if state_resolved is not None:
            ck = ("ln", tuple(ref) if isinstance(ref, list) else ref)
            res = state_resolved.get(ck)
            if res is None:
                res = _resolve_line_obj_exact(state, ref, key_cache=key_cache)
                state_resolved[ck] = res
            return res
        return _resolve_line_obj_exact(state, ref, key_cache=key_cache)

    def _r_pt(ref: Any) -> tuple[bool, str | None, Any | None]:
        if state_resolved is not None:
            ck = ("pt", ref) if isinstance(ref, str) else None
            if ck is not None and ck in state_resolved:
                return state_resolved[ck]
            res = _resolve_point_obj_key(state, ref)
            if ck is not None:
                state_resolved[ck] = res
            return res
        return _resolve_point_obj_key(state, ref)

    def _rels(rk: str) -> Iterable[tuple[str, ...]]:
        if rels_by_kind is not None:
            return rels_by_kind.get(rk, ())
        return (args for k, args in state.relations if k == rk)

    if gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
        if obj_flags is not None:
            return obj_flags["has_circum_sph"]
        return any(
            o.object_kind == "sphere3" and getattr(o.exact_value, "sphere_kind", "") == "circumscribed"
            for o in state.objects.values()
        )
    if gk in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
        if obj_flags is not None:
            return obj_flags["has_inscr_sph"]
        return any(
            o.object_kind == "sphere3" and getattr(o.exact_value, "sphere_kind", "") == "inscribed"
            for o in state.objects.values()
        )
    if gk in ("curved_section_area", "construct_curved_section"):
        if obj_flags is not None:
            return obj_flags["has_csec"]
        return any(o.object_kind == "curved_section3" for o in state.objects.values())
    if gk in ("section_area", "construct_section"):
        pl_ok, _ = _r_plane(ops.get("plane"))
        has_sec = obj_flags["has_section"] if obj_flags is not None else any(o.object_kind == "section" for o in state.objects.values())
        return pl_ok and has_sec
    if gk == "distance_point_plane":
        pt_ref = ops.get("point")
        pl_ok, plk = _r_plane(ops.get("plane"))
        if isinstance(pt_ref, str) and pl_ok and plk:
            pt_ok, pk, ptv = _r_pt(pt_ref)
            if pt_ok and ptv is not None:
                pl_o = None
                if state.key_to_ids:
                    for oid in state.key_to_ids.get(plk, ()):
                        cand_o = state.objects.get(oid)
                        if cand_o is not None and cand_o.object_kind == "plane3":
                            pl_o = cand_o
                            break
                else:
                    pl_o = next((o for o in state.objects.values() if o.object_kind == "plane3" and o.canonical_geom_key == plk), None)
                if pl_o is not None and pl_o.exact_value.signed_eval(ptv) == 0:
                    return True
                return any(len(args) >= 2 and args[0] == pk and args[1] == plk for args in _rels("perp_point_plane_witness"))
    if gk == "solid_volume":
        base_ok, base_plk = _r_plane(ops.get("base"))
        if base_ok and base_plk:
            pt_refs: list[Any] = []
            if ops.get("apex"):
                pt_refs.append(ops.get("apex"))
            elif ops.get("top_vertices"):
                pt_refs.extend(list(ops.get("top_vertices") or ()))
            for pref in pt_refs:
                if isinstance(pref, str):
                    _, pk, _ = _r_pt(pref)
                    if pk and any(len(args) >= 2 and args[0] == pk and args[1] == base_plk for args in _rels("perp_point_plane_witness")):
                        return True
    if gk == "angle_plane_plane":
        ok1, pk1 = _r_plane(ops.get("plane1"))
        ok2, pk2 = _r_plane(ops.get("plane2"))
        if ok1 and ok2 and pk1 and pk2:
            pair_k = tuple(sorted((pk1, pk2)))
            return any(len(args) >= 2 and tuple(sorted((args[0], args[1]))) == pair_k for args in _rels("dihedral_linear_angle_witness"))
    if target_resolved:
        if gk == "angle_line_plane":
            ln_ok, lnk = _r_line(ops.get("line"))
            pl_ok, plk = _r_plane(ops.get("plane"))
            if ln_ok and pl_ok and lnk and plk:
                return any(len(args) >= 2 and args[0] == lnk and args[1] == plk for args in _rels("line_plane_projection_witness"))
        if gk == "distance_skew_lines":
            l1_ok, lk1 = _r_line(ops.get("line1"))
            l2_ok, lk2 = _r_line(ops.get("line2"))
            if l1_ok and l2_ok and lk1 and lk2:
                pair_l = tuple(sorted((lk1, lk2)))
                if any(len(args) >= 2 and tuple(sorted((args[0], args[1]))) == pair_l for args in _rels("common_perpendicular_witness")):
                    return True
        if gk == "distance_point_line":
            _, pk, _ = _r_pt(ops.get("point"))
            ln_ok, lk = _r_line(ops.get("line"))
            if pk and ln_ok and lk:
                return any(len(args) >= 2 and args[0] == pk and args[1] == lk for args in _rels("perp_point_line_witness"))
    return False


def build_prerequisite_plan_for_goals(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
) -> PrerequisitePlan:
    """Build explicit deduplicated AND/OR prerequisite DAG over unmet goals & pending items."""
    return _build_prerequisite_plan_impl(state, goal_specs, target_resolved=False)


def build_strategy_aware_prerequisite_plan(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> PrerequisitePlan:
    """Target-resolved AND/OR prerequisite DAG with multi-step decomposition for strategy-aware M0 search."""
    return _build_prerequisite_plan_impl(state, goal_specs, target_resolved=True, key_cache=key_cache)


def _scan_state_obj_flags(state: PlannerSearchState) -> dict[str, bool]:
    has_plane = has_line = has_circum_sph = has_inscr_sph = has_any_sph = has_section = has_csec = False
    for o in state.objects.values():
        k = o.object_kind
        if k == "plane3":
            has_plane = True
        elif k == "line3":
            has_line = True
        elif k == "sphere3":
            has_any_sph = True
            sk = getattr(o.exact_value, "sphere_kind", "")
            if sk == "circumscribed":
                has_circum_sph = True
            elif sk == "inscribed":
                has_inscr_sph = True
        elif k == "section":
            has_section = True
        elif k == "curved_section3":
            has_csec = True
    return {
        "has_plane": has_plane,
        "has_line": has_line,
        "has_circum_sph": has_circum_sph,
        "has_inscr_sph": has_inscr_sph,
        "has_any_sph": has_any_sph,
        "has_section": has_section,
        "has_csec": has_csec,
    }


def _build_prerequisite_plan_impl(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    *,
    target_resolved: bool = False,
    key_cache: ExactTargetKeyCache | None = None,
    for_heuristic_only: bool = False,
    rels_by_kind: Mapping[str, list[tuple[str, ...]]] | None = None,
    obj_flags: Mapping[str, bool] | None = None,
    state_resolved: dict[tuple[Any, ...], Any] | None = None,
) -> PrerequisitePlan:
    """Shared prerequisite DAG builder parameterized by `target_resolved` and optional O1/O2 accelerations."""
    nodes_by_id: dict[str, PrerequisiteNode] = {}
    target_to_nid: dict[str, str] = {}
    goal_share_map: dict[str, list[int]] = {}
    root_ids: list[str] = []
    alt_branches: list[tuple[str, ...]] = []
    active_ops: set[str] = set()
    active_pending: set[str] = set()

    pending_rem = tuple(getattr(state, "pending", ()) or ())
    pend_down = _pending_downstream_map(pending_rem) if pending_rem else {}
    pend_by_out = {p.output_label: p for p in pending_rem} if pending_rem else {}

    flags = obj_flags if obj_flags is not None else _scan_state_obj_flags(state)
    has_plane = flags["has_plane"]
    has_line = flags["has_line"]
    has_circum_sph = flags["has_circum_sph"]
    has_inscr_sph = flags["has_inscr_sph"]
    has_any_sph = flags["has_any_sph"]
    has_section = flags["has_section"]
    has_csec = flags["has_csec"]

    if rels_by_kind is None and (for_heuristic_only or key_cache is not None):
        rels_by_kind = _index_relations_by_kind(state)

    if rels_by_kind is not None:
        has_perp_rel = bool(rels_by_kind.get("perp_point_plane_witness"))
        has_perp_lp = bool(rels_by_kind.get("perp_line_plane"))
        has_par_lp = bool(rels_by_kind.get("parallel_line_plane"))
    else:
        has_perp_rel = has_perp_lp = has_par_lp = False
        for rk, _ in state.relations:
            if rk == "perp_point_plane_witness":
                has_perp_rel = True
            elif rk == "perp_line_plane":
                has_perp_lp = True
            elif rk == "parallel_line_plane":
                has_par_lp = True

    def _rels(rk: str) -> Iterable[tuple[str, ...]]:
        if rels_by_kind is not None:
            return rels_by_kind.get(rk, ())
        return (args for k, args in state.relations if k == rk)

    def _ckey(ref: Any) -> str:
        return key_cache.canon_pts(ref) if key_cache is not None else _canon_pts_key(ref)

    def _r_plane(ref: Any) -> tuple[bool, str | None]:
        if state_resolved is not None:
            ck = ("pl", tuple(ref) if isinstance(ref, list) else ref)
            res = state_resolved.get(ck)
            if res is None:
                res = _resolve_plane_obj(state, ref, key_cache=key_cache)
                state_resolved[ck] = res
            return res
        return _resolve_plane_obj(state, ref, key_cache=key_cache)

    def _r_line(ref: Any) -> tuple[bool, str | None]:
        if state_resolved is not None:
            ck = ("ln", tuple(ref) if isinstance(ref, list) else ref)
            res = state_resolved.get(ck)
            if res is None:
                res = _resolve_line_obj_exact(state, ref, key_cache=key_cache)
                state_resolved[ck] = res
            return res
        return _resolve_line_obj_exact(state, ref, key_cache=key_cache)

    def _r_pt(ref: Any) -> tuple[bool, str | None, Any | None]:
        if state_resolved is not None:
            ck = ("pt", ref) if isinstance(ref, str) else None
            if ck is not None and ck in state_resolved:
                return state_resolved[ck]
            res = _resolve_point_obj_key(state, ref)
            if ck is not None:
                state_resolved[ck] = res
            return res
        return _resolve_point_obj_key(state, ref)

    def _plane_obj_by_key(plk: str) -> Any | None:
        if state.key_to_ids:
            for oid in state.key_to_ids.get(plk, ()):
                o = state.objects.get(oid)
                if o is not None and o.object_kind == "plane3":
                    return o
        return next((o for o in state.objects.values() if o.object_kind == "plane3" and o.canonical_geom_key == plk), None)

    def _add_node(
        *,
        kind: str,
        label: str,
        target_key: str,
        hints: tuple[str, ...],
        deps: tuple[str, ...],
        satisfied: bool,
        cost: float,
        g_idx: int,
        down_cnt: int = 0,
    ) -> str:
        goal_share_map.setdefault(target_key, [])
        if g_idx not in goal_share_map[target_key]:
            goal_share_map[target_key].append(g_idx)
        existing_id = target_to_nid.get(target_key)
        if existing_id is not None:
            ex = nodes_by_id[existing_id]
            all_deps = tuple(dict.fromkeys([*ex.dependencies, *deps]))
            deps_sat = all(nodes_by_id[d].satisfied for d in all_deps if d in nodes_by_id)
            eff_sat = bool(ex.satisfied and satisfied and deps_sat)
            nodes_by_id[existing_id] = PrerequisiteNode(
                node_id=ex.node_id,
                kind=ex.kind,
                label=ex.label,
                target_key=ex.target_key,
                operator_hints=tuple(dict.fromkeys([*ex.operator_hints, *hints])),
                dependencies=all_deps,
                satisfied=eff_sat,
                cost_estimate=0.0 if eff_sat else min(ex.cost_estimate, cost),
                shared_goal_indices=tuple(goal_share_map[target_key]),
                downstream_pending_count=max(ex.downstream_pending_count, down_cnt),
            )
            if not eff_sat:
                active_ops.update(hints)
            return existing_id
        deps_sat = all(nodes_by_id[d].satisfied for d in deps if d in nodes_by_id)
        eff_sat = bool(satisfied and deps_sat)
        nid = f"pr_{len(nodes_by_id)}"
        target_to_nid[target_key] = nid
        nodes_by_id[nid] = PrerequisiteNode(
            node_id=nid,
            kind=kind,
            label=label,
            target_key=target_key,
            operator_hints=hints,
            dependencies=deps,
            satisfied=eff_sat,
            cost_estimate=0.0 if eff_sat else cost,
            shared_goal_indices=tuple(goal_share_map[target_key]),
            downstream_pending_count=down_cnt,
        )
        if not eff_sat:
            active_ops.update(hints)
        return nid

    # First register pending construction DAG nodes accurately (preserving their real dependency chain)
    pending_nid_by_req: dict[str, str] = {}
    for p in pending_rem:
        active_pending.add(p.req_id)
        p_deps: list[str] = []
        for val in p.input_refs.values():
            if isinstance(val, str) and val in pend_by_out:
                up = pend_by_out[val]
                if up.req_id in pending_nid_by_req:
                    p_deps.append(pending_nid_by_req[up.req_id])
            elif isinstance(val, (list, tuple)):
                for sub in val:
                    if isinstance(sub, str) and sub in pend_by_out:
                        up = pend_by_out[sub]
                        if up.req_id in pending_nid_by_req:
                            p_deps.append(pending_nid_by_req[up.req_id])
        d_cnt = pend_down.get(p.req_id, 0)
        pnid = _add_node(
            kind="AND" if p_deps else "LEAF",
            label=f"pending:{p.operator_id}->{p.output_label}",
            target_key=f"pending:{p.req_id}",
            hints=(p.operator_id,),
            deps=tuple(p_deps),
            satisfied=False,
            cost=1.0,
            g_idx=-1,
            down_cnt=d_cnt,
        )
        pending_nid_by_req[p.req_id] = pnid

    def _collect_operand_pending_deps(ops: Mapping[str, Any]) -> tuple[str, ...]:
        deps: list[str] = []
        for v in ops.values():
            if isinstance(v, str) and v in pend_by_out and pend_by_out[v].req_id in pending_nid_by_req:
                deps.append(pending_nid_by_req[pend_by_out[v].req_id])
            elif isinstance(v, (list, tuple)):
                for x in v:
                    if isinstance(x, str) and x in pend_by_out and pend_by_out[x].req_id in pending_nid_by_req:
                        deps.append(pending_nid_by_req[pend_by_out[x].req_id])
        return tuple(dict.fromkeys(deps))

    # Build goal-specific AND/OR prerequisite subtrees
    for gi, gs in enumerate(goal_specs):
        gk = gs.goal_kind
        ops = gs.operands
        pend_deps = _collect_operand_pending_deps(ops)

        if gk == "distance_point_plane":
            pl_ok, plk_t = _r_plane(ops.get("plane"))
            pl_ok = pl_ok and has_plane
            if target_resolved and pl_ok and plk_t:
                pt_ok, ptk, ptv = _r_pt(ops.get("point"))
                on_pl = False
                if pt_ok and ptv is not None:
                    pl_o = _plane_obj_by_key(plk_t)
                    on_pl = bool(pl_o is not None and pl_o.exact_value.signed_eval(ptv) == 0)
                proj_sat = on_pl or bool(
                    pt_ok and ptk and any(
                        len(args) >= 2 and args[0] == ptk and args[1] == plk_t
                        for args in _rels("perp_point_plane_witness")
                    )
                )
            else:
                proj_sat = has_perp_rel and pl_ok
            n_pl = _add_node(
                kind="LEAF",
                label="construct_target_plane",
                target_key=f"plane:{_ckey(ops.get('plane'))}",
                hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane"),
                deps=pend_deps,
                satisfied=pl_ok,
                cost=1.0,
                g_idx=gi,
            )
            n_proj = _add_node(
                kind="LEAF",
                label="project_point_to_plane_or_transfer",
                target_key=f"dpp_witness:{ops.get('point')}|{_ckey(ops.get('plane'))}",
                hints=("op.project_point_to_plane", "op.line_parallel_through_point", "op.deduce_parallel_line_plane_transfer"),
                deps=(n_pl,),
                satisfied=proj_sat,
                cost=1.5 if target_resolved else 1.0,
                g_idx=gi,
            )
            alt_branches.append(("op.project_point_to_plane", "op.deduce_parallel_line_plane_transfer"))
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}:{_ckey(ops.get('point'))}|{_ckey(ops.get('plane'))}",
                    hints=("op.project_point_to_plane",),
                    deps=(n_pl, n_proj),
                    satisfied=proj_sat if target_resolved else False,
                    cost=0.3 if target_resolved else 1.0,
                    g_idx=gi,
                )
            )
        elif gk == "angle_line_plane":
            pl_ok, plk_t = _r_plane(ops.get("plane"))
            pl_ok = pl_ok and has_plane
            ln_ok_t, lnk_t = _r_line(ops.get("line")) if target_resolved else (has_line, None)
            if target_resolved and pl_ok and plk_t and ln_ok_t and lnk_t:
                witness_sat = any(
                    len(args) >= 2 and args[0] == lnk_t and args[1] == plk_t
                    for args in _rels("line_plane_projection_witness")
                )
                if not witness_sat:
                    has_lp_int = any(
                        len(args) >= 2 and args[0] == lnk_t and args[1] == plk_t
                        for args in _rels("line_plane_intersection_witness")
                    )
                    has_pt_proj = any(
                        len(args) >= 2 and args[1] == plk_t
                        for args in _rels("perp_point_plane_witness")
                    )
                else:
                    has_lp_int, has_pt_proj = True, True
            else:
                witness_sat = has_perp_rel and pl_ok and ln_ok_t
                has_lp_int, has_pt_proj = False, False
            n_pl = _add_node(
                kind="LEAF",
                label="ensure_target_plane",
                target_key=f"plane:{_ckey(ops.get('plane'))}",
                hints=("op.plane_through_three_points",),
                deps=pend_deps,
                satisfied=pl_ok,
                cost=1.0,
                g_idx=gi,
            )
            n_ln = _add_node(
                kind="LEAF",
                label="ensure_target_line",
                target_key=f"line:{_ckey(ops.get('line'))}",
                hints=("op.line_through_points",),
                deps=pend_deps,
                satisfied=ln_ok_t,
                cost=0.8 if target_resolved else 1.0,
                g_idx=gi,
            )
            witness_deps = [n_pl, n_ln]
            if target_resolved:
                n_int = _add_node(
                    kind="LEAF",
                    label="line_plane_anchor_or_projection",
                    target_key=f"alp_anchor:{_ckey(ops.get('line'))}|{_ckey(ops.get('plane'))}",
                    hints=("op.intersect_line_plane", "op.project_point_to_plane"),
                    deps=(n_pl, n_ln),
                    satisfied=witness_sat or has_lp_int or has_pt_proj,
                    cost=1.1,
                    g_idx=gi,
                )
                witness_deps.append(n_int)
            n_witness = _add_node(
                kind="OR",
                label="project_point_or_line_to_plane",
                target_key=f"alp_proj:{_ckey(ops.get('line'))}|{_ckey(ops.get('plane'))}",
                hints=("op.project_point_to_plane", "op.intersect_line_plane", "op.project_line_to_plane"),
                deps=tuple(witness_deps),
                satisfied=witness_sat,
                cost=1.5,
                g_idx=gi,
            )
            alt_branches.append(("op.project_point_to_plane", "op.project_line_to_plane"))
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}:{_ckey(ops.get('line'))}",
                    hints=("op.project_point_to_plane", "op.project_line_to_plane"),
                    deps=(n_pl, n_ln, n_witness),
                    satisfied=witness_sat if target_resolved else False,
                    cost=0.5 if target_resolved else 1.5,
                    g_idx=gi,
                )
            )
        elif gk == "angle_plane_plane":
            ok1, pk1 = _r_plane(ops.get("plane1"))
            ok2, pk2 = _r_plane(ops.get("plane2"))
            pair_k = tuple(sorted((pk1, pk2))) if (ok1 and ok2 and pk1 and pk2) else None
            has_inter = bool(
                pair_k
                and any(
                    len(args) >= 2 and tuple(sorted((args[0], args[1]))) == pair_k
                    for args in _rels("planes_intersection_line")
                )
            )
            has_dih = bool(
                pair_k
                and any(
                    len(args) >= 2 and tuple(sorted((args[0], args[1]))) == pair_k
                    for args in _rels("dihedral_linear_angle_witness")
                )
            )
            n_p1 = _add_node(
                kind="LEAF",
                label="ensure_plane1",
                target_key=f"plane:{_ckey(ops.get('plane1'))}",
                hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane"),
                deps=pend_deps,
                satisfied=ok1,
                cost=0.8,
                g_idx=gi,
            )
            n_p2 = _add_node(
                kind="LEAF",
                label="ensure_plane2",
                target_key=f"plane:{_ckey(ops.get('plane2'))}",
                hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane"),
                deps=pend_deps,
                satisfied=ok2,
                cost=0.8,
                g_idx=gi,
            )
            n_inter = _add_node(
                kind="LEAF",
                label="intersect_target_planes",
                target_key=f"inter_planes:{_ckey(ops.get('plane1'))}|{_ckey(ops.get('plane2'))}",
                hints=("op.intersect_planes",),
                deps=(n_p1, n_p2),
                satisfied=has_inter or has_dih,
                cost=0.8,
                g_idx=gi,
            )
            n_dih = _add_node(
                kind="OR",
                label="dihedral_or_normal_or_two_face_cut",
                target_key=f"app_witness:{_ckey(ops.get('plane1'))}|{_ckey(ops.get('plane2'))}",
                hints=(
                    "op.construct_dihedral_linear_angle",
                    "op.plane_through_point_perp_line",
                    "op.deduce_planar_perp_from_perp_plane",
                    "op.project_point_to_plane",
                    "op.project_point_to_line",
                ),
                deps=(n_inter,),
                satisfied=has_dih,
                cost=1.7,
                g_idx=gi,
            )
            alt_branches.append(("op.construct_dihedral_linear_angle", "op.plane_through_point_perp_line", "op.deduce_planar_perp_from_perp_plane"))
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}:{_ckey(ops.get('plane1'))}",
                    hints=("op.construct_dihedral_linear_angle", "op.plane_through_point_perp_line"),
                    deps=(n_p1, n_p2, n_inter, n_dih),
                    satisfied=has_dih,
                    cost=0.0,
                    g_idx=gi,
                )
            )
        elif gk == "distance_point_line":
            ln_ok_d, lnk_d = _r_line(ops.get("line")) if target_resolved else (has_line, None)
            _, pt_k_d, _ = _r_pt(ops.get("point")) if target_resolved else (False, None, None)
            dpl_sat = bool(
                target_resolved
                and ln_ok_d
                and lnk_d
                and pt_k_d
                and any(len(args) >= 2 and args[0] == pt_k_d and args[1] == lnk_d for args in _rels("perp_point_line_witness"))
            )
            n_ln = _add_node(
                kind="LEAF",
                label="ensure_target_line",
                target_key=f"line:{_ckey(ops.get('line'))}",
                hints=("op.line_through_points",),
                deps=pend_deps,
                satisfied=ln_ok_d,
                cost=0.8 if target_resolved else 1.0,
                g_idx=gi,
            )
            n_dpl = _add_node(
                kind="OR",
                label="project_point_to_line_or_perp_plane_cut",
                target_key=f"dpl_witness:{ops.get('point')}|{_ckey(ops.get('line'))}",
                hints=("op.project_point_to_line", "op.plane_through_point_perp_line", "op.intersect_line_plane", "op.connect_segment"),
                deps=(n_ln,),
                satisfied=dpl_sat,
                cost=1.5,
                g_idx=gi,
            )
            alt_branches.append(("op.project_point_to_line", "op.plane_through_point_perp_line"))
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}",
                    hints=("op.project_point_to_line", "op.plane_through_point_perp_line"),
                    deps=(n_ln, n_dpl),
                    satisfied=dpl_sat,
                    cost=0.5 if target_resolved else 1.5,
                    g_idx=gi,
                )
            )
        elif gk == "distance_skew_lines":
            if target_resolved:
                l1_ok, lk1 = _r_line(ops.get("line1"))
                l2_ok, lk2 = _r_line(ops.get("line2"))
                n_l1 = _add_node(kind="LEAF", label="ensure_skew_line1", target_key=f"line:{_ckey(ops.get('line1'))}", hints=("op.line_through_points",), deps=pend_deps, satisfied=l1_ok, cost=0.6, g_idx=gi)
                n_l2 = _add_node(kind="LEAF", label="ensure_skew_line2", target_key=f"line:{_ckey(ops.get('line2'))}", hints=("op.line_through_points",), deps=pend_deps, satisfied=l2_ok, cost=0.6, g_idx=gi)
                pair_k = tuple(sorted((lk1, lk2))) if (lk1 and lk2) else None
                has_cp = bool(pair_k and any(len(args) >= 2 and tuple(sorted((args[0], args[1]))) == pair_k for args in _rels("common_perpendicular_witness")))
                has_aux_par = has_cp or any(
                    len(args) >= 2 and args[0] in (lk1, lk2)
                    for args in _rels("parallel_line_plane")
                ) or any(nd.producing_operation_id in _SKEW_PAR_OPS for nd in state.nodes)
                n_aux = _add_node(
                    kind="OR",
                    label="skew_common_perp_or_parallel_bridge",
                    target_key=f"skew_aux:{_ckey(ops.get('line1'))}|{_ckey(ops.get('line2'))}",
                    hints=("op.common_perpendicular_skew_lines", "op.line_parallel_through_point", "op.plane_through_line_parallel_line", "op.plane_through_point_parallel_two_lines"),
                    deps=(n_l1, n_l2),
                    satisfied=has_aux_par,
                    cost=1.6,
                    g_idx=gi,
                )
                alt_branches.append(("op.common_perpendicular_skew_lines", "op.plane_through_line_parallel_line"))
                root_ids.append(
                    _add_node(
                        kind="OR",
                        label=f"goal:{gk}",
                        target_key=f"goal:{gi}:{gk}:{_ckey(ops)}",
                        hints=("op.common_perpendicular_skew_lines", "op.project_point_to_plane", "op.project_point_to_line"),
                        deps=(n_l1, n_l2, n_aux),
                        satisfied=has_cp,
                        cost=1.8,
                        g_idx=gi,
                    )
                )
            else:
                hs = ("op.common_perpendicular_skew_lines", "op.line_parallel_through_point", "op.plane_through_line_parallel_line", "op.plane_through_point_parallel_two_lines", "op.project_point_to_plane")
                alt_branches.append(hs[:2])
                root_ids.append(_add_node(kind="OR", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=hs, deps=pend_deps, satisfied=False, cost=1.5, g_idx=gi))
        elif gk == "distance_line_plane":
            if target_resolved:
                ln_ok_lp, lnk_lp = _r_line(ops.get("line"))
                pl_ok_lp, plk_lp = _r_plane(ops.get("plane"))
                has_tr = bool(
                    ln_ok_lp and pl_ok_lp and lnk_lp and plk_lp
                    and any(len(args) >= 2 and args[0] == lnk_lp and args[1] == plk_lp for args in _rels("distance_transfer_line_to_point"))
                )
                has_proj_lp = bool(
                    has_tr and plk_lp and any(
                        len(args) >= 2 and args[1] == plk_lp and any(len(tr_args) >= 3 and tr_args[0] == lnk_lp and tr_args[1] == plk_lp and tr_args[2] == args[0] for tr_args in _rels("distance_transfer_line_to_point"))
                        for args in _rels("perp_point_plane_witness")
                    )
                )
                n_ln = _add_node(kind="LEAF", label="ensure_target_line", target_key=f"line:{_ckey(ops.get('line'))}", hints=("op.line_through_points",), deps=pend_deps, satisfied=ln_ok_lp, cost=0.6, g_idx=gi)
                n_pl = _add_node(kind="LEAF", label="ensure_target_plane", target_key=f"plane:{_ckey(ops.get('plane'))}", hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane"), deps=pend_deps, satisfied=pl_ok_lp, cost=0.8, g_idx=gi)
                n_tr = _add_node(kind="LEAF", label="deduce_parallel_line_plane_transfer", target_key=f"dlp_transfer:{_ckey(ops.get('line'))}|{_ckey(ops.get('plane'))}", hints=("op.deduce_parallel_line_plane_transfer",), deps=(n_ln, n_pl), satisfied=has_tr, cost=0.9, g_idx=gi)
                root_ids.append(_add_node(kind="AND", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=("op.project_point_to_plane", "op.deduce_parallel_line_plane_transfer"), deps=(n_tr,), satisfied=has_proj_lp, cost=1.8, g_idx=gi))
            else:
                hs = ("op.line_through_points", "op.plane_through_three_points", "op.deduce_parallel_line_plane_transfer", "op.project_point_to_plane")
                root_ids.append(_add_node(kind="OR", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=hs, deps=pend_deps, satisfied=False, cost=1.5, g_idx=gi))
        elif gk in ("distance_planes", "angle_lines"):
            if target_resolved and gk == "distance_planes":
                ok1, pk1 = _r_plane(ops.get("plane1"))
                ok2, pk2 = _r_plane(ops.get("plane2"))
                n_p1 = _add_node(kind="LEAF", label="ensure_dist_plane1", target_key=f"plane:{_ckey(ops.get('plane1'))}", hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane"), deps=pend_deps, satisfied=ok1, cost=0.8, g_idx=gi)
                n_p2 = _add_node(kind="LEAF", label="ensure_dist_plane2", target_key=f"plane:{_ckey(ops.get('plane2'))}", hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane"), deps=pend_deps, satisfied=ok2, cost=0.8, g_idx=gi)
                has_dp = bool(ok1 and ok2 and pk1 and pk2 and any(len(args) >= 2 and args[1] in (pk1, pk2) for args in _rels("perp_point_plane_witness")))
                root_ids.append(_add_node(kind="AND", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=("op.project_point_to_plane",), deps=(n_p1, n_p2), satisfied=has_dp, cost=1.8, g_idx=gi))
            elif target_resolved and gk == "angle_lines":
                l1_ok, _ = _r_line(ops.get("line1"))
                l2_ok, _ = _r_line(ops.get("line2"))
                n_l1 = _add_node(kind="LEAF", label="ensure_angle_line1", target_key=f"line:{_ckey(ops.get('line1'))}", hints=("op.line_through_points",), deps=pend_deps, satisfied=l1_ok, cost=0.6, g_idx=gi)
                n_l2 = _add_node(kind="LEAF", label="ensure_angle_line2", target_key=f"line:{_ckey(ops.get('line2'))}", hints=("op.line_through_points",), deps=pend_deps, satisfied=l2_ok, cost=0.6, g_idx=gi)
                alt_branches.append(("op.line_through_points", "op.line_parallel_through_point"))
                root_ids.append(_add_node(kind="OR", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=("op.line_parallel_through_point", "op.intersect_coplanar_lines"), deps=(n_l1, n_l2), satisfied=False, cost=1.3, g_idx=gi))
            else:
                hints_map = {
                    "distance_planes": ("op.plane_through_three_points", "op.plane_through_point_parallel_plane", "op.project_point_to_plane"),
                    "angle_lines": ("op.line_through_points", "op.line_parallel_through_point", "op.intersect_coplanar_lines"),
                }
                hs = hints_map[gk]
                if gk == "angle_lines":
                    alt_branches.append(hs[:2])
                root_ids.append(_add_node(kind="OR", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=hs, deps=pend_deps, satisfied=False, cost=1.0, g_idx=gi))
        elif gk in ("section_area", "construct_section"):
            pl_ref = ops.get("plane")
            pl_ok = isinstance(pl_ref, str) and state.resolve_alias(pl_ref) in state.objects
            n_pl = _add_node(
                kind="LEAF",
                label="ensure_cutting_plane",
                target_key=f"plane:{_ckey(pl_ref)}",
                hints=("op.plane_through_three_points", "op.plane_through_point_parallel_plane", "op.plane_through_point_parallel_two_lines"),
                deps=pend_deps,
                satisfied=pl_ok,
                cost=1.0,
                g_idx=gi,
            )
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}:{_ckey(pl_ref)}",
                    hints=("op.polyhedron_plane_section",),
                    deps=(n_pl,),
                    satisfied=has_section and pl_ok,
                    cost=1.0,
                    g_idx=gi,
                )
            )
        elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
            if target_resolved:
                cc_sat = has_circum_sph or bool(list(_rels("triangle_circumcenter_witness")))
                _, base_plk = _r_plane(ops.get("base"))
                ax_sat = has_circum_sph or bool(
                    cc_sat
                    and base_plk
                    and any(len(args) >= 2 and args[1] == base_plk for args in _rels("perp_line_plane"))
                )
                mid_sat = has_circum_sph or any(
                    nd.producing_operation_id == "op.midpoint_segment" for nd in state.nodes
                )
                bis_sat = has_circum_sph or bool(
                    mid_sat
                    and any(len(args) >= 2 and args[1] != base_plk for args in _rels("perp_line_plane"))
                )
                n_cc = _add_node(kind="LEAF", label="base_circumcenter", target_key=f"circumcenter:{_ckey(ops.get('base'))}", hints=("op.triangle_circumcenter", "op.intersect_coplanar_lines"), deps=pend_deps, satisfied=cc_sat, cost=1.25, g_idx=gi)
                n_ax = _add_node(kind="LEAF", label="circumscribed_axis_perp_base", target_key=f"circum_axis:{_ckey(ops.get('base'))}", hints=("op.line_perp_plane_through_point",), deps=(n_cc,), satisfied=ax_sat, cost=1.25, g_idx=gi)
                n_mid = _add_node(kind="LEAF", label="lateral_edge_midpoint", target_key=f"circum_mid:{_ckey(ops.get('base'))}", hints=("op.midpoint_segment",), deps=(n_ax,), satisfied=mid_sat, cost=1.05, g_idx=gi)
                n_bis = _add_node(kind="LEAF", label="edge_perp_bisector_plane", target_key=f"circum_bis:{_ckey(ops.get('base'))}", hints=("op.plane_through_point_perp_line", "op.intersect_line_plane"), deps=(n_mid,), satisfied=bis_sat, cost=1.45, g_idx=gi)
                root_ids.append(
                    _add_node(
                        kind="AND",
                        label=f"goal:{gk}",
                        target_key=f"goal:{gi}:circum_sph:{_ckey(ops.get('base'))}",
                        hints=("op.circumscribed_sphere_polyhedron",),
                        deps=(n_bis,),
                        satisfied=has_circum_sph,
                        cost=2.2,
                        g_idx=gi,
                    )
                )
            else:
                n_cc = _add_node(
                    kind="LEAF",
                    label="base_circumcenter",
                    target_key=f"circumcenter:{_ckey(ops.get('base'))}",
                    hints=("op.triangle_circumcenter", "op.intersect_coplanar_lines", "op.midpoint_segment"),
                    deps=pend_deps,
                    satisfied=False,
                    cost=1.0,
                    g_idx=gi,
                )
                n_ax = _add_node(
                    kind="LEAF",
                    label="circumscribed_axis_perp_base",
                    target_key=f"circum_axis:{_ckey(ops.get('base'))}",
                    hints=("op.line_perp_plane_through_point",),
                    deps=(n_cc,),
                    satisfied=has_perp_lp,
                    cost=1.0,
                    g_idx=gi,
                )
                root_ids.append(
                    _add_node(
                        kind="AND",
                        label=f"goal:{gk}",
                        target_key=f"goal:{gi}:circum_sph:{_ckey(ops.get('base'))}",
                        hints=("op.circumscribed_sphere_polyhedron",),
                        deps=(n_ax,),
                        satisfied=has_circum_sph,
                        cost=1.0,
                        g_idx=gi,
                    )
                )
        elif gk in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
            root_ids.append(
                _add_node(
                    kind="LEAF",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:insphere",
                    hints=("op.inscribed_sphere_polyhedron",),
                    deps=pend_deps,
                    satisfied=has_inscr_sph,
                    cost=1.0,
                    g_idx=gi,
                )
            )
        elif gk in ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference", "sphere_plane_tangent_point", "construct_sphere_plane_circle"):
            skind = str(ops.get("sphere_kind") or "general")
            sph_ok = (has_inscr_sph if skind == "inscribed" else (has_circum_sph if skind == "circumscribed" else has_any_sph))
            if skind == "circumscribed":
                n_cc = _add_node(kind="LEAF", label="base_circumcenter", target_key="circumcenter_for_sp", hints=("op.triangle_circumcenter", "op.intersect_coplanar_lines"), deps=pend_deps, satisfied=sph_ok, cost=1.0, g_idx=gi)
                n_ax = _add_node(kind="LEAF", label="circumscribed_axis", target_key="circum_axis_for_sp", hints=("op.line_perp_plane_through_point",), deps=(n_cc,), satisfied=sph_ok, cost=1.0, g_idx=gi)
                n_sp = _add_node(kind="AND", label="circumscribed_sphere", target_key="sph_circum_shared", hints=("op.circumscribed_sphere_polyhedron",), deps=(n_ax,), satisfied=sph_ok, cost=1.0, g_idx=gi)
            elif skind == "inscribed":
                n_sp = _add_node(kind="LEAF", label="inscribed_sphere", target_key="sph_inscr_shared", hints=("op.inscribed_sphere_polyhedron",), deps=pend_deps, satisfied=sph_ok, cost=1.0, g_idx=gi)
            else:
                n_sp = _add_node(kind="LEAF", label="sphere_ready", target_key=f"sph:{ops.get('sphere')}", hints=(), deps=pend_deps, satisfied=sph_ok, cost=0.5, g_idx=gi)
            pl_r_ok, _ = _r_plane(ops.get("plane"))
            n_pl = _add_node(kind="LEAF", label="sphere_cut_plane", target_key=f"plane:{_ckey(ops.get('plane'))}", hints=("op.plane_through_three_points",), deps=pend_deps, satisfied=pl_r_ok and has_plane, cost=1.0, g_idx=gi)
            op_sp = "op.sphere_plane_tangency" if gk == "sphere_plane_tangent_point" else "op.sphere_plane_intersection"
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}",
                    hints=(op_sp,),
                    deps=(n_sp, n_pl),
                    satisfied=False,
                    cost=1.0,
                    g_idx=gi,
                )
            )
        elif gk in ("curved_section_area", "construct_curved_section", "curved_section_radius"):
            pl_c_ok, _ = _r_plane(ops.get("plane"))
            n_pl = _add_node(kind="LEAF", label="curved_cut_plane", target_key=f"plane:{_ckey(ops.get('plane'))}", hints=("op.plane_through_point_parallel_plane", "op.plane_through_three_points"), deps=pend_deps, satisfied=pl_c_ok and has_plane, cost=1.0, g_idx=gi)
            root_ids.append(_add_node(kind="AND", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=("op.curved_solid_plane_section",), deps=(n_pl,), satisfied=has_csec, cost=1.0, g_idx=gi))
        elif gk in ("curved_volume_ratio", "curved_residual_volume"):
            pl_c_ok, _ = _r_plane(ops.get("plane"))
            n_pl = _add_node(kind="LEAF", label="curved_cut_plane", target_key=f"plane:{_ckey(ops.get('plane'))}", hints=("op.plane_through_point_parallel_plane",), deps=pend_deps, satisfied=pl_c_ok and has_plane, cost=1.0, g_idx=gi)
            n_sec = _add_node(kind="AND", label="curved_section_step", target_key=f"csec:{_ckey(ops.get('plane'))}", hints=("op.curved_solid_plane_section",), deps=(n_pl,), satisfied=has_csec, cost=0.6, g_idx=gi)
            has_sub = bool(list(_rels("derived_cone_subsolid_witness")))
            root_ids.append(_add_node(kind="AND", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=("op.derive_cone_subsolid_from_section",), deps=(n_sec,), satisfied=has_sub, cost=0.7, g_idx=gi))
        elif gk in ("curved_circumscribed_sphere_radius", "curved_circumscribed_sphere_surface_area", "curved_circumscribed_sphere_volume"):
            from ..geometry import curved as CV

            has_csph = bool(list(_rels("circumscribed_sphere_cone_witness")) or list(_rels("circumscribed_sphere_cylinder_witness")))
            cs_kind_p = next((getattr(o.exact_value, "kind", "") for o in state.objects.values() if o.object_kind == "curved_solid3"), "")
            cs_spec_p = CV.KHOI_CONG.get(CV.LOAI_TU_NGUON.get(cs_kind_p, ""), None)
            hint_op = "op.circumscribed_sphere_cylinder" if (cs_spec_p is not None and cs_spec_p.co_truc and cs_spec_p.vai_dinh != "đỉnh") else "op.circumscribed_sphere_cone"
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=(hint_op,), deps=pend_deps, satisfied=has_csph, cost=0.8, g_idx=gi))
        elif gk in ("curved_inscribed_sphere_radius", "curved_inscribed_sphere_surface_area", "curved_inscribed_sphere_volume"):
            from ..geometry import curved as CV

            has_cisph = bool(list(_rels("inscribed_sphere_cone_witness")) or list(_rels("inscribed_sphere_cylinder_witness")))
            cs_kind_p = next((getattr(o.exact_value, "kind", "") for o in state.objects.values() if o.object_kind == "curved_solid3"), "")
            cs_spec_p = CV.KHOI_CONG.get(CV.LOAI_TU_NGUON.get(cs_kind_p, ""), None)
            hint_op = "op.inscribed_sphere_cylinder" if (cs_spec_p is not None and cs_spec_p.co_truc and cs_spec_p.vai_dinh != "đỉnh") else "op.inscribed_sphere_cone"
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=(hint_op,), deps=pend_deps, satisfied=has_cisph, cost=0.85, g_idx=gi))
        elif gk in ("curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area"):
            has_cs_obj = has_any_sph or any(o.object_kind == "curved_solid3" for o in state.objects.values())
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=(), deps=pend_deps, satisfied=has_cs_obj, cost=0.0, g_idx=gi))
        elif gk == "length_ratio":
            s1 = list(ops.get("segment1") or ())
            s2 = list(ops.get("segment2") or ())
            ok_pts = len(s1) == 2 and len(s2) == 2 and all(_resolve_point_ref_exists(state, p) for p in (*s1, *s2))
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=(), deps=pend_deps, satisfied=ok_pts, cost=0.5, g_idx=gi))
        elif gk in ("segment_length", "point_distance"):
            a_ok = _resolve_point_ref_exists(state, ops.get("a"))
            b_ok = _resolve_point_ref_exists(state, ops.get("b"))
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(ops)}", hints=("op.connect_segment",), deps=pend_deps, satisfied=(a_ok and b_ok), cost=0.5, g_idx=gi))
        elif gk == "polygon_area":
            pts_list = list(ops.get("points") or ())
            pts_ok = bool(pts_list) and all(_resolve_point_ref_exists(state, p) for p in pts_list)
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}:{_ckey(pts_list)}", hints=("op.connect_segment", "op.plane_through_three_points", "op.triangle_orthocenter"), deps=pend_deps, satisfied=pts_ok, cost=0.5, g_idx=gi))
        elif gk == "construct_intersection_line":
            ok_p1, _ = _r_plane(ops.get("plane1"))
            ok_p2, _ = _r_plane(ops.get("plane2"))
            n_p1 = _add_node(kind="LEAF", label="int_plane1", target_key=f"plane:{_ckey(ops.get('plane1'))}", hints=("op.plane_through_three_points",), deps=pend_deps, satisfied=ok_p1 and has_plane, cost=1.0, g_idx=gi)
            n_p2 = _add_node(kind="LEAF", label="int_plane2", target_key=f"plane:{_ckey(ops.get('plane2'))}", hints=("op.plane_through_three_points",), deps=pend_deps, satisfied=ok_p2 and has_plane, cost=1.0, g_idx=gi)
            root_ids.append(_add_node(kind="AND", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=("op.intersect_planes",), deps=(n_p1, n_p2), satisfied=False, cost=1.0, g_idx=gi))
        elif gk == "construct_point":
            p_ok = _resolve_point_ref_exists(state, ops.get("point"))
            root_ids.append(_add_node(kind="LEAF", label=f"goal:{gk}", target_key=f"goal:{gi}:{gk}", hints=("op.intersect_line_plane", "op.intersect_coplanar_lines", "op.project_point_to_plane", "op.project_point_to_line", "op.triangle_orthocenter"), deps=pend_deps, satisfied=p_ok, cost=1.0, g_idx=gi))
        elif gk == "solid_volume":
            base_ok, base_plk = _r_plane(ops.get("base"))
            n_base = _add_node(
                kind="LEAF",
                label="ensure_volume_base_plane",
                target_key=f"plane:{_ckey(ops.get('base'))}",
                hints=("op.plane_through_three_points",),
                deps=pend_deps,
                satisfied=base_ok,
                cost=0.8,
                g_idx=gi,
            )
            pt_refs_vol: list[Any] = []
            if ops.get("apex"):
                pt_refs_vol.append(ops.get("apex"))
            elif ops.get("top_vertices"):
                pt_refs_vol.extend(list(ops.get("top_vertices") or ()))
            h_sat = False
            if base_ok and base_plk:
                for pref in pt_refs_vol:
                    if isinstance(pref, str):
                        _, pk, _ = _r_pt(pref)
                        if pk and any(len(args) >= 2 and args[0] == pk and args[1] == base_plk for args in _rels("perp_point_plane_witness")):
                            h_sat = True
                            break
            n_ht = _add_node(
                kind="LEAF",
                label="project_altitude_to_base",
                target_key=f"solid_vol_ht:{_ckey(ops.get('base'))}",
                hints=("op.project_point_to_plane",),
                deps=(n_base,),
                satisfied=h_sat,
                cost=1.8,
                g_idx=gi,
            )
            root_ids.append(
                _add_node(
                    kind="AND",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}",
                    hints=("op.project_point_to_plane",),
                    deps=(n_base, n_ht),
                    satisfied=base_ok and h_sat,
                    cost=0.0,
                    g_idx=gi,
                )
            )
        else:
            # Fallback implemented goal kinds
            root_ids.append(
                _add_node(
                    kind="LEAF",
                    label=f"goal:{gk}",
                    target_key=f"goal:{gi}:{gk}",
                    hints=(),
                    deps=pend_deps,
                    satisfied=False,
                    cost=1.0,
                    g_idx=gi,
                )
            )

    if for_heuristic_only:
        has_cycle = False
        topo: list[str] = []
        rel_pend_ids: frozenset[str] = frozenset()
        irrel_pend_ids: frozenset[str] = frozenset()
    else:
        cyc = detect_prerequisite_cycle(nodes_by_id)
        has_cycle = cyc is not None
        # Topological ordering over dependency DAG (dependencies first -> roots last)
        topo = []
        if not has_cycle:
            indeg = {nid: len([d for d in nd.dependencies if d in nodes_by_id]) for nid, nd in nodes_by_id.items()}
            rev: dict[str, list[str]] = {nid: [] for nid in nodes_by_id}
            for nid, nd in nodes_by_id.items():
                for d in nd.dependencies:
                    if d in rev:
                        rev[d].append(nid)
            q = sorted(nid for nid, deg in indeg.items() if deg == 0)
            while q:
                u = q.pop(0)
                topo.append(u)
                for v in sorted(rev.get(u, ())):
                    indeg[v] -= 1
                    if indeg[v] == 0:
                        q.append(v)
                q.sort()
        rel_pend_ids, irrel_pend_ids = compute_goal_relevant_pending_ids(state, goal_specs)

    unmet_nodes = [nd for nd in nodes_by_id.values() if not nd.satisfied]
    # Sub-additive estimated cost: sum unmet unique-node lower-bound costs once across shared subgoals
    est_steps = sum(nd.cost_estimate for nd in unmet_nodes)
    if not unmet_nodes and goal_specs:
        est_steps = 0.25

    shared_keys = tuple(sorted(k for k, idxs in goal_share_map.items() if len(idxs) >= 2))
    gkey = "|".join(sorted(gs.goal_kind for gs in goal_specs))

    return PrerequisitePlan(
        goal_key=gkey,
        goal_kinds=tuple(gs.goal_kind for gs in goal_specs),
        root_node_ids=tuple(dict.fromkeys(root_ids)),
        nodes_by_id=nodes_by_id,
        topological_steps=tuple(topo),
        alternative_branches=tuple(dict.fromkeys(alt_branches)),
        shared_subgoal_keys=shared_keys,
        unmet_leaf_count=len(unmet_nodes),
        estimated_min_steps=round(est_steps, 4),
        has_cycle=has_cycle,
        is_acyclic=not has_cycle,
        active_prereq_ops=frozenset(active_ops),
        active_pending_ids=frozenset(active_pending),
        relevant_pending_ids=rel_pend_ids,
        irrelevant_pending_ids=irrel_pend_ids,
    )


def compute_dependency_aware_heuristic(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
) -> float:
    """Sub-additive admissible-style construction distance heuristic over ALL 29 implemented goal kinds."""
    unmet = [gs for gs in goal_specs if not _is_goal_satisfied_fast(state, gs)]
    if not unmet:
        return 0.0
    plan = build_prerequisite_plan_for_goals(state, unmet)
    # Count unique unmet nodes + discounted residual pending depth so multi-goal shares credit instead of double counting
    pend_rem = len(plan.active_pending_ids)
    shared_discount = 0.25 * len(plan.shared_subgoal_keys)
    score = max(0.25, plan.estimated_min_steps + 0.35 * pend_rem - shared_discount)
    return round(score, 4)


def compute_strategy_aware_heuristic(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    *,
    key_cache: ExactTargetKeyCache | None = None,
) -> float:
    """Target-resolved sub-additive prerequisite DAG heuristic with full multi-step decomposition."""
    unmet = [gs for gs in goal_specs if not _is_goal_satisfied_fast(state, gs, target_resolved=True, key_cache=key_cache)]
    if not unmet:
        return 0.0
    plan = build_strategy_aware_prerequisite_plan(state, unmet, key_cache=key_cache)
    pend_rem = len(plan.active_pending_ids)
    shared_discount = 0.25 * len(plan.shared_subgoal_keys)
    score = max(0.25, plan.estimated_min_steps + 0.35 * pend_rem - shared_discount)
    return round(score, 4)


def compute_strategy_aware_heuristic_fast(
    state: PlannerSearchState,
    goal_specs: tuple[GoalSpec, ...] | list[GoalSpec],
    ctx: CompiledStrategyGoalContext,
) -> float:
    """Exact semantics-preserving fast strategy-aware heuristic reusing per-request target keys & state memo."""
    has_skew = any(g.goal_kind == "distance_skew_lines" for g in goal_specs)
    has_csph = any(g.goal_kind.startswith("circumscribed_sphere_") for g in goal_specs)
    skew_par_flag = any(nd.producing_operation_id in _SKEW_PAR_OPS for nd in state.nodes) if has_skew else False
    mid_flag = any(nd.producing_operation_id == "op.midpoint_segment" for nd in state.nodes) if has_csph else False
    pend_sig = tuple((p.req_id, p.operator_id, p.output_label) for p in state.pending) if state.pending else ()
    # Include state object IDs when any goal uses string plane/point operand refs directly
    mkey = (
        state.canonical_state_signature(),
        tuple((g.goal_kind, id(g)) for g in goal_specs),
        skew_par_flag,
        mid_flag,
        pend_sig,
    )
    cached = ctx.h_memo.get(mkey)
    if cached is not None:
        return cached

    obj_flags = _scan_state_obj_flags(state)
    rels_by_kind = _index_relations_by_kind(state)
    state_resolved: dict[tuple[Any, ...], Any] = {}
    unmet = [
        gs
        for gs in goal_specs
        if not _is_goal_satisfied_fast(
            state,
            gs,
            target_resolved=True,
            key_cache=ctx.key_cache,
            rels_by_kind=rels_by_kind,
            obj_flags=obj_flags,
            state_resolved=state_resolved,
        )
    ]
    if not unmet:
        score = 0.0
    else:
        plan = _build_prerequisite_plan_impl(
            state,
            unmet,
            target_resolved=True,
            key_cache=ctx.key_cache,
            for_heuristic_only=True,
            rels_by_kind=rels_by_kind,
            obj_flags=obj_flags,
            state_resolved=state_resolved,
        )
        pend_rem = len(plan.active_pending_ids)
        shared_discount = 0.25 * len(plan.shared_subgoal_keys)
        score = round(max(0.25, plan.estimated_min_steps + 0.35 * pend_rem - shared_discount), 4)

    if len(ctx.h_memo) < ctx.max_memo:
        ctx.h_memo[mkey] = score
    return score


# Strictly PRE-EXECUTION 10-feature block for Policy V4 Group G6 (zero label/coord dependence)
GROUP_G6_PREREQ_FEATURE_NAMES: tuple[str, ...] = (
    "g6_prereq_direct_goal_unlock",
    "g6_prereq_shared_subgoal_cover",
    "g6_prereq_pending_chain_unblock",
    "g6_prereq_or_branch_diversity",
    "g6_prereq_and_frontier_completion",
    "g6_prereq_estimated_rem_steps_norm",
    "g6_prereq_sphere_stage_ready",
    "g6_prereq_parallel_transfer_match",
    "g6_prereq_perp_cut_composition",
    "g6_prereq_acyclicity_and_novelty",
)


def extract_prereq_compositional_features(
    state: PlannerSearchState,
    candidate: Mapping[str, Any],
    unmet_goals: Iterable[GoalSpec],
    prereq_plan: PrerequisitePlan | None = None,
) -> list[float]:
    """Compute 10 strictly pre-execution, domain-invariant prerequisite features `[0, 1]`."""
    unmet = tuple(unmet_goals)
    plan = prereq_plan if prereq_plan is not None else build_prerequisite_plan_for_goals(state, unmet)
    op_id = str(candidate.get("operator_id") or "")
    pend_id = str(candidate.get("pending_id") or candidate.get("pending_resolved_id") or "")
    goal_kinds = set(plan.goal_kinds)
    unmet_nodes = [nd for nd in plan.nodes_by_id.values() if not nd.satisfied]

    # 1. Direct match to any unmet prerequisite node's operator hints
    matched_nodes = [nd for nd in unmet_nodes if op_id in nd.operator_hints]
    f1 = 1.0 if matched_nodes else 0.0

    # 2. Shared subgoal coverage (normalized fraction of shared/multi-goal unmet prereqs unlocked)
    shared_hits = sum(1 for nd in matched_nodes if len(nd.shared_goal_indices) >= 2)
    if plan.shared_subgoal_keys:
        f2 = min(1.0, shared_hits / max(1.0, float(len(plan.shared_subgoal_keys))))
    else:
        f2 = min(1.0, len(matched_nodes) / max(1.0, float(len(unmet_nodes))))

    # 3. Pending chain unblock score (1.0 when resolving active pending item weighted by downstream fanout)
    if pend_id and f"pending:{pend_id}" in {nd.target_key for nd in unmet_nodes}:
        pnode = next((nd for nd in unmet_nodes if nd.target_key == f"pending:{pend_id}"), None)
        down_bonus = min(1.0, (1.0 + float(pnode.downstream_pending_count if pnode else 0)) / 4.0)
        f3 = 0.5 + 0.5 * down_bonus
    else:
        f3 = 0.0

    # 4. Alternative OR theorem diversity open on active goals
    f4 = min(1.0, float(len(plan.alternative_branches)) / 4.0)

    # 5. AND frontier readiness: fraction of dependencies already satisfied on matched nodes
    if matched_nodes:
        best_ready = 0.0
        for nd in matched_nodes:
            if not nd.dependencies:
                best_ready = 1.0
                break
            sat_deps = sum(1 for d in nd.dependencies if d in plan.nodes_by_id and plan.nodes_by_id[d].satisfied)
            best_ready = max(best_ready, sat_deps / float(len(nd.dependencies)))
        f5 = best_ready
    else:
        f5 = 0.0

    # 6. Normalized remaining estimated steps in prerequisite DAG
    f6 = min(1.0, float(plan.estimated_min_steps) / 12.0)

    # 7. Sphere compositional stage match (circumscribed/inscribed axis/circumcenter/sphere/section)
    is_sph_goal = bool(goal_kinds & {
        "circumscribed_sphere_radius",
        "circumscribed_sphere_surface_area",
        "circumscribed_sphere_volume",
        "inscribed_sphere_radius",
        "inscribed_sphere_surface_area",
        "inscribed_sphere_volume",
        "sphere_plane_section_radius",
        "sphere_plane_section_area",
        "sphere_plane_section_circumference",
        "sphere_plane_tangent_point",
        "construct_sphere_plane_circle",
    })
    sph_ops = {
        "op.triangle_circumcenter",
        "op.intersect_coplanar_lines",
        "op.line_perp_plane_through_point",
        "op.circumscribed_sphere_polyhedron",
        "op.inscribed_sphere_polyhedron",
        "op.sphere_plane_intersection",
        "op.sphere_plane_tangency",
    }
    f7 = 1.0 if (is_sph_goal and op_id in sph_ops) else 0.0

    # 8. Parallel transfer / parallel plane compositional match
    par_ops = {
        "op.plane_through_point_parallel_plane",
        "op.plane_through_point_parallel_two_lines",
        "op.plane_through_line_parallel_line",
        "op.line_parallel_through_point",
        "op.deduce_parallel_line_plane_transfer",
    }
    is_par_goal = bool(goal_kinds & {"section_area", "construct_section", "distance_planes", "distance_line_plane", "distance_skew_lines", "distance_point_plane", "angle_lines"})
    f8 = 1.0 if (is_par_goal and op_id in par_ops) else 0.0

    # 9. Perpendicular / dihedral / orthocenter / line-projection compositional match
    perp_ops = {
        "op.project_point_to_plane",
        "op.project_point_to_line",
        "op.project_line_to_plane",
        "op.plane_through_point_perp_line",
        "op.construct_dihedral_linear_angle",
        "op.deduce_planar_perp_from_perp_plane",
        "op.deduce_line_perp_plane_two_lines",
        "op.triangle_orthocenter",
    }
    is_perp_goal = bool(goal_kinds & {"angle_line_plane", "angle_plane_plane", "distance_point_line", "distance_point_plane", "construct_point", "polygon_area"})
    f9 = 1.0 if (is_perp_goal and op_id in perp_ops) else 0.0

    # 10. Acyclicity & non-redundancy indicator (safe, dependency-acyclic, non-self-duplicating)
    f10 = 1.0 if (plan.is_acyclic and (f1 > 0.0 or f3 > 0.0)) else (0.5 if plan.is_acyclic else 0.0)

    return [float(x) for x in (f1, f2, f3, f4, f5, f6, f7, f8, f9, f10)]
