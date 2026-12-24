# -*- coding: utf-8 -*-
"""`verified-construction-graph/1` and `presentation-step-graph/1` schemas, serializers, and DAG validators."""
from __future__ import annotations

import hashlib
import heapq
import json
import re
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal

from . import PRESENTATION_STEP_GRAPH_SCHEMA, VERIFIED_CONSTRUCTION_GRAPH_SCHEMA
from .objects import ConstructionObject, _json_safe

NodeType = Literal["GIVEN", "CONSTRUCTION", "DERIVED_RELATION", "VERIFICATION", "GOAL"]
VerificationStatus = Literal["VERIFIED", "UNVERIFIED", "REFUSED", "UNSUPPORTED", "CONTRADICTORY"]
PresentationActionType = Literal[
    "INIT_GIVEN",
    "CONSTRUCT_AUXILIARY",
    "CONSTRUCT_DERIVED",
    "ESTABLISH_RELATION",
    "MEASURE_GOAL",
]

VALID_NODE_TYPES = frozenset({"GIVEN", "CONSTRUCTION", "DERIVED_RELATION", "VERIFICATION", "GOAL"})
VALID_VERIFICATION_STATUSES = frozenset({"VERIFIED", "UNVERIFIED", "REFUSED", "UNSUPPORTED", "CONTRADICTORY"})

ERR_CYCLIC = "CYCLIC_DEPENDENCY"
ERR_MISSING_PRECOND = "MISSING_PRECONDITION"
ERR_UNVERIFIED = "UNVERIFIED_CONSTRUCTION"
ERR_CONTRADICTORY = "CONTRADICTORY_CONSTRAINTS"
ERR_DUPLICATE_GEOM = "DUPLICATE_GEOMETRIC_CONSTRUCTION"
ERR_INVALID_REF = "INVALID_REFERENCE"


def classify_polyhedron_shape(poly: Any) -> tuple[str, str]:
    """Classify a `Polyhedron` deterministically from vertex/face topology: `(shape_class, vi_label)`."""
    verts = getattr(poly, "vertices", None) or ()
    faces = [list(f) for f in (getattr(poly, "faces", None) or ()) if len(f) >= 3]
    v_cnt = len(verts)
    if faces and v_cnt >= 6:
        for i in range(len(faces)):
            f1 = faces[i]
            s1 = set(f1)
            if len(s1) * 2 != v_cnt:
                continue
            for j in range(i + 1, len(faces)):
                f2 = faces[j]
                if len(f2) == len(f1) and s1.isdisjoint(f2) and len(s1 | set(f2)) == v_cnt:
                    return ("PRISM_LIKE", "Hình lăng trụ")
    if faces and any(len(set(f)) == v_cnt - 1 for f in faces):
        return ("PYRAMID_LIKE", "Tứ diện" if v_cnt == 4 else "Hình chóp")
    if v_cnt == 4:
        return ("PYRAMID_LIKE", "Tứ diện")
    if v_cnt == 5:
        return ("PYRAMID_LIKE", "Hình chóp")
    if v_cnt >= 6:
        return ("PRISM_LIKE", "Hình lăng trụ")
    return ("PYRAMID_LIKE", "Khối đa diện")


def polyhedron_vertex_ids(
    poly: Any,
    points_map: dict[str, Any],
    *,
    fallback_ids: Iterable[str] = (),
) -> list[str]:
    """Map `poly.vertices` strictly to matching vertex point IDs in `points_map` (excluding interior points)."""
    verts = getattr(poly, "vertices", None) or ()
    if not verts:
        return [str(x) for x in fallback_ids]
    coord_to_pid: dict[tuple[Any, Any, Any], str] = {}
    for pid, val in sorted(points_map.items()):
        pt_v = getattr(val, "exact_value", val)
        if hasattr(pt_v, "x") and hasattr(pt_v, "y") and hasattr(pt_v, "z"):
            coord_to_pid[(pt_v.x, pt_v.y, pt_v.z)] = str(pid)
    vids: list[str] = []
    for pv in verts:
        pid = coord_to_pid.get((pv.x, pv.y, pv.z))
        if pid is None:
            return [str(x) for x in fallback_ids]
        vids.append(pid)
    return vids


class GraphValidationError(ValueError):
    """Fail-closed validation error for `ConstructionProofGraph`."""

    def __init__(self, code: str, detail: str, node_ids: tuple[str, ...] = ()) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.node_ids = node_ids


@dataclass(frozen=True)
class ConstructionNode:
    """Typed node inside `ConstructionProofGraph` (`verified-construction-graph/1`)."""

    node_id: str
    node_type: NodeType
    geometric_object_type: str
    object_refs: tuple[str, ...]
    geometry_context: dict[str, Any]
    source_fact_refs: tuple[str, ...]
    producing_operation_id: str | None
    input_object_ids: tuple[str, ...]
    preconditions: tuple[str, ...]
    derived_constraints: tuple[str, ...]
    output_objects: tuple[str, ...]
    dependency_ids: tuple[str, ...]
    verification_status: VerificationStatus
    verification_evidence: dict[str, Any]
    exact_computation_ref: str | None = None
    registry_function_id: str | None = None
    scene3d_render_hints: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.node_type not in VALID_NODE_TYPES:
            raise ValueError(f"Unsupported node_type={self.node_type!r}")
        if self.verification_status not in VALID_VERIFICATION_STATUSES:
            raise ValueError(f"Unsupported verification_status={self.verification_status!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "node_type": self.node_type,
            "geometric_object_type": self.geometric_object_type,
            "object_refs": list(self.object_refs),
            "geometry_context": _json_safe(self.geometry_context),
            "source_fact_refs": list(self.source_fact_refs),
            "producing_operation_id": self.producing_operation_id,
            "registry_function_id": self.registry_function_id,
            "input_object_ids": list(self.input_object_ids),
            "preconditions": list(self.preconditions),
            "derived_constraints": list(self.derived_constraints),
            "output_objects": list(self.output_objects),
            "dependency_ids": list(self.dependency_ids),
            "verification_status": self.verification_status,
            "verification_evidence": _json_safe(self.verification_evidence),
            "exact_computation_ref": self.exact_computation_ref,
            "scene3d_render_hints": _json_safe(self.scene3d_render_hints),
        }


@dataclass(frozen=True)
class GraphValidationReport:
    valid: bool
    failure_codes: tuple[str, ...]
    issues: tuple[dict[str, Any], ...]
    topological_node_order: tuple[str, ...]
    unused_node_ids: tuple[str, ...]
    duplicate_construction_groups: tuple[tuple[str, ...], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "failure_codes": list(self.failure_codes),
            "issues": [dict(x) for x in self.issues],
            "topological_node_order": list(self.topological_node_order),
            "unused_node_ids": list(self.unused_node_ids),
            "duplicate_construction_groups": [list(g) for g in self.duplicate_construction_groups],
        }


@dataclass(frozen=True)
class ConstructionProofGraph:
    """Full mathematically verified construction and proof DAG (`verified-construction-graph/1`)."""

    graph_id: str
    nodes: tuple[ConstructionNode, ...]
    objects: dict[str, ConstructionObject]
    goal_node_ids: tuple[str, ...]
    chart_metric: tuple[tuple[str, ...], ...]
    length_unit: str
    metadata: dict[str, Any] = field(default_factory=dict)
    schema_version: str = VERIFIED_CONSTRUCTION_GRAPH_SCHEMA

    def node_map(self) -> dict[str, ConstructionNode]:
        return {n.node_id: n for n in self.nodes}

    def to_dict(self) -> dict[str, Any]:
        order = topological_order_safe(self)
        by_id = self.node_map()
        ordered_nodes = [by_id[nid].to_dict() for nid in order] if order else [n.to_dict() for n in self.nodes]
        return {
            "schema_version": self.schema_version,
            "graph_id": self.graph_id,
            "length_unit": self.length_unit,
            "chart_metric": [list(r) for r in self.chart_metric],
            "goal_node_ids": list(self.goal_node_ids),
            "objects": {oid: self.objects[oid].to_dict() for oid in sorted(self.objects)},
            "nodes": ordered_nodes,
            "metadata": _json_safe(self.metadata),
        }


@dataclass(frozen=True)
class PresentationStep:
    """Student-facing pedagogical step projected exclusively from verified proof nodes."""

    step_id: str
    step_index: int
    construction_graph_refs: tuple[str, ...]
    object_ids: tuple[str, ...]
    action_type: PresentationActionType
    prerequisite_steps: tuple[str, ...]
    visual_emphasis: tuple[str, ...]
    camera_target: dict[str, Any] | None
    explanation_evidence: dict[str, Any]
    completion_condition: dict[str, Any]
    learner_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "step_index": self.step_index,
            "construction_graph_refs": list(self.construction_graph_refs),
            "object_ids": list(self.object_ids),
            "action_type": self.action_type,
            "prerequisite_steps": list(self.prerequisite_steps),
            "visual_emphasis": list(self.visual_emphasis),
            "camera_target": _json_safe(self.camera_target) if self.camera_target is not None else None,
            "explanation_evidence": _json_safe(self.explanation_evidence),
            "completion_condition": _json_safe(self.completion_condition),
            "learner_text": self.learner_text,
        }


@dataclass(frozen=True)
class PresentationStepGraph:
    """Pedagogical presentation DAG projected from a verified `ConstructionProofGraph`."""

    graph_id: str
    source_proof_graph_id: str
    steps: tuple[PresentationStep, ...]
    schema_version: str = PRESENTATION_STEP_GRAPH_SCHEMA
    suppressed_redundant_auxiliary_ids: tuple[str, ...] = ()
    dependency_layers: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "schema_version": self.schema_version,
            "graph_id": self.graph_id,
            "source_proof_graph_id": self.source_proof_graph_id,
            "steps": [s.to_dict() for s in self.steps],
        }
        if self.suppressed_redundant_auxiliary_ids:
            out["suppressed_redundant_auxiliary_ids"] = list(self.suppressed_redundant_auxiliary_ids)
        if self.dependency_layers:
            out["dependency_layers"] = _json_safe(self.dependency_layers)
        return out


def topological_order(graph: ConstructionProofGraph) -> tuple[str, ...]:
    """Deterministic topological ordering over `graph.nodes`; raises `CYCLIC_DEPENDENCY` or `MISSING_PRECONDITION`."""
    by_id = graph.node_map()
    if len(by_id) != len(graph.nodes):
        seen: set[str] = set()
        dups = tuple(sorted({n.node_id for n in graph.nodes if n.node_id in seen or seen.add(n.node_id)}))
        raise GraphValidationError(ERR_MISSING_PRECOND, f"Duplicate node IDs in graph: {dups}", dups)

    in_deg: dict[str, int] = {nid: 0 for nid in by_id}
    adj: dict[str, list[str]] = {nid: [] for nid in by_id}
    priority_rank = {"GIVEN": 0, "CONSTRUCTION": 1, "DERIVED_RELATION": 2, "VERIFICATION": 3, "GOAL": 4}
    index_of = {n.node_id: idx for idx, n in enumerate(graph.nodes)}

    for node in graph.nodes:
        for dep in node.dependency_ids:
            if dep == node.node_id:
                raise GraphValidationError(ERR_CYCLIC, f"Node {node.node_id!r} depends on itself", (node.node_id,))
            if dep not in by_id:
                raise GraphValidationError(
                    ERR_MISSING_PRECOND,
                    f"Node {node.node_id!r} depends on missing node {dep!r}",
                    (node.node_id, dep),
                )
            adj[dep].append(node.node_id)
            in_deg[node.node_id] += 1

    # A relation that identifies an existing plane as the one it needs (e.g. a face is the plane ∥ the skew line) is
    # what justifies working inside that plane afterwards: later nodes consuming it come after the relation. Only
    # planes: a relation that reuses given points must not be hoisted ahead of unrelated steps.
    for node in graph.nodes:
        reused = (node.geometry_context or {}).get("reused_outputs") if node.node_type == "DERIVED_RELATION" else None
        if not isinstance(reused, dict) or not reused:
            continue
        reused_ids = {
            str(v) for v in reused.values()
            if getattr(graph.objects.get(str(v)), "object_kind", None) == "plane3"
        }
        if not reused_ids:
            continue
        for later in graph.nodes[index_of[node.node_id] + 1 :]:
            if reused_ids & set(later.input_object_ids) and later.node_id not in adj[node.node_id]:
                adj[node.node_id].append(later.node_id)
                in_deg[later.node_id] += 1

    heap: list[tuple[int, int, str]] = [
        (priority_rank.get(by_id[nid].node_type, 9), index_of[nid], nid)
        for nid, deg in in_deg.items()
        if deg == 0
    ]
    heapq.heapify(heap)
    order: list[str] = []
    while heap:
        _, _, cur = heapq.heappop(heap)
        order.append(cur)
        for nxt in adj[cur]:
            in_deg[nxt] -= 1
            if in_deg[nxt] == 0:
                heapq.heappush(heap, (priority_rank.get(by_id[nxt].node_type, 9), index_of[nxt], nxt))

    if len(order) != len(by_id):
        rem = tuple(sorted(nid for nid, deg in in_deg.items() if deg > 0))
        raise GraphValidationError(ERR_CYCLIC, f"Cyclic dependency detected among nodes {rem}", rem)
    return tuple(order)


def topological_order_safe(graph: ConstructionProofGraph) -> tuple[str, ...]:
    try:
        return topological_order(graph)
    except GraphValidationError:
        return ()


def trace_dependencies(graph: ConstructionProofGraph, target_node_ids: tuple[str, ...]) -> tuple[str, ...]:
    """Return full transitive backward dependency closure for `target_node_ids` in deterministic topological order."""
    by_id = graph.node_map()
    closure: set[str] = set()
    queue: deque[str] = deque()
    for tid in target_node_ids:
        if tid not in by_id:
            raise GraphValidationError(ERR_MISSING_PRECOND, f"Target node {tid!r} missing from graph", (tid,))
        if tid not in closure:
            closure.add(tid)
            queue.append(tid)
    while queue:
        cur = queue.popleft()
        for dep in by_id[cur].dependency_ids:
            if dep not in by_id:
                raise GraphValidationError(ERR_MISSING_PRECOND, f"Dangling dependency {dep!r}", (cur, dep))
            if dep not in closure:
                closure.add(dep)
                queue.append(dep)
    topo = topological_order(graph)
    return tuple(nid for nid in topo if nid in closure)


def find_unused_nodes(graph: ConstructionProofGraph) -> tuple[str, ...]:
    """Identify nodes not required by the backward dependency closure of `graph.goal_node_ids`."""
    if not graph.goal_node_ids:
        return ()
    by_id = graph.node_map()
    valid_goals = tuple(gid for gid in graph.goal_node_ids if gid in by_id)
    if not valid_goals:
        return tuple(n.node_id for n in graph.nodes)
    used = set(trace_dependencies(graph, valid_goals))
    return tuple(n.node_id for n in graph.nodes if n.node_id not in used)


def detect_duplicate_constructions(graph: ConstructionProofGraph) -> tuple[tuple[str, ...], ...]:
    """Detect distinct CONSTRUCTION nodes producing geometrically identical objects via `canonical_geom_key`."""
    by_geom_key: dict[str, list[str]] = {}
    for node in graph.nodes:
        if node.node_type != "CONSTRUCTION":
            continue
        for oid in node.output_objects:
            obj = graph.objects.get(oid)
            if obj is None or obj.object_kind in ("relation", "quantity"):
                continue
            by_geom_key.setdefault(obj.canonical_geom_key, []).append(node.node_id)
    groups = [tuple(sorted(set(nids))) for nids in by_geom_key.values() if len(set(nids)) > 1]
    return tuple(sorted(groups))


def prune_to_goal_closure(graph: ConstructionProofGraph) -> ConstructionProofGraph:
    """Return a clean copy containing only nodes & objects referenced inside `goal_node_ids` closure."""
    used_nids = set(trace_dependencies(graph, graph.goal_node_ids)) if graph.goal_node_ids else {n.node_id for n in graph.nodes}
    kept_nodes = tuple(n for n in graph.nodes if n.node_id in used_nids)
    kept_obj_ids = {
        oid
        for n in kept_nodes
        for oid in (*n.object_refs, *n.input_object_ids, *n.output_objects)
        if oid in graph.objects
    }
    kept_objects = {oid: graph.objects[oid] for oid in sorted(kept_obj_ids)}
    return ConstructionProofGraph(
        graph_id=graph.graph_id,
        nodes=kept_nodes,
        objects=kept_objects,
        goal_node_ids=graph.goal_node_ids,
        chart_metric=graph.chart_metric,
        length_unit=graph.length_unit,
        metadata={**graph.metadata, "pruned_unused_count": len(graph.nodes) - len(kept_nodes)},
        schema_version=graph.schema_version,
    )


def validate_construction_graph(
    graph: ConstructionProofGraph,
    *,
    require_verified_goal_closure: bool = True,
    allow_unused_nodes: bool = True,
    allow_duplicate_geometry: bool = False,
) -> GraphValidationReport:
    """Validate structural DAG invariants, preconditions, exact verification provenance, and consistency."""
    issues: list[dict[str, Any]] = []
    codes: list[str] = []

    def add_issue(code: str, detail: str, node_id: str | None = None) -> None:
        if code not in codes:
            codes.append(code)
        issues.append({"code": code, "detail": detail, "node_id": node_id})

    by_id = graph.node_map()
    if len(by_id) != len(graph.nodes):
        add_issue(ERR_MISSING_PRECOND, "Duplicate node_id detected in ConstructionProofGraph.")

    for node in graph.nodes:
        if node.verification_status == "CONTRADICTORY":
            add_issue(ERR_CONTRADICTORY, f"Node {node.node_id!r} marked CONTRADICTORY.", node.node_id)
        for oid in node.input_object_ids:
            if oid not in graph.objects:
                add_issue(ERR_MISSING_PRECOND, f"Node {node.node_id!r} references missing input object {oid!r}.", node.node_id)
        for oid in node.output_objects:
            if oid not in graph.objects:
                add_issue(ERR_MISSING_PRECOND, f"Node {node.node_id!r} references missing output object {oid!r}.", node.node_id)
            else:
                obj = graph.objects[oid]
                if obj.origin == "AUXILIARY_CONSTRUCTION" and node.node_type == "GIVEN":
                    add_issue(
                        ERR_CONTRADICTORY,
                        f"AUXILIARY_CONSTRUCTION {oid!r} cannot be produced by a GIVEN node.",
                        node.node_id,
                    )
        if node.node_type != "VERIFICATION":
            for oid in node.object_refs:
                if oid not in graph.objects:
                    add_issue(ERR_INVALID_REF, f"Node {node.node_id!r} has invalid object_ref {oid!r}.", node.node_id)
        if node.node_type in ("CONSTRUCTION", "DERIVED_RELATION", "GOAL"):
            if not node.preconditions and node.node_type != "DERIVED_RELATION":
                add_issue(ERR_MISSING_PRECOND, f"Node {node.node_id!r} has empty preconditions.", node.node_id)
        if require_verified_goal_closure and node.verification_status != "VERIFIED":
            add_issue(
                ERR_UNVERIFIED,
                f"Node {node.node_id!r} has verification_status={node.verification_status!r} != 'VERIFIED'.",
                node.node_id,
            )
        if node.verification_status == "VERIFIED" and not node.verification_evidence:
            add_issue(
                ERR_UNVERIFIED,
                f"Node {node.node_id!r} marked VERIFIED without verification_evidence.",
                node.node_id,
            )

    topo: tuple[str, ...] = ()
    try:
        topo = topological_order(graph)
    except GraphValidationError as exc:
        add_issue(exc.code, exc.detail, exc.node_ids[0] if exc.node_ids else None)

    for gid in graph.goal_node_ids:
        if gid not in by_id:
            add_issue(ERR_MISSING_PRECOND, f"Goal node {gid!r} missing from graph.", gid)
        elif by_id[gid].node_type != "GOAL":
            add_issue(ERR_MISSING_PRECOND, f"Goal node {gid!r} has node_type={by_id[gid].node_type!r} != 'GOAL'.", gid)

    unused: tuple[str, ...] = ()
    dup_groups: tuple[tuple[str, ...], ...] = ()
    if topo and all(gid in by_id for gid in graph.goal_node_ids):
        unused = find_unused_nodes(graph)
        if unused and not allow_unused_nodes:
            add_issue(ERR_UNVERIFIED, f"Graph contains unused nodes outside goal closure: {unused}")
    dup_groups = detect_duplicate_constructions(graph)
    if dup_groups and not allow_duplicate_geometry:
        add_issue(ERR_DUPLICATE_GEOM, f"Duplicate geometric constructions detected: {dup_groups}")

    return GraphValidationReport(
        valid=len(issues) == 0,
        failure_codes=tuple(codes),
        issues=tuple(issues),
        topological_node_order=topo,
        unused_node_ids=unused,
        duplicate_construction_groups=dup_groups,
    )


MACHINE_ID_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b")
_TEXTBOOK_POINT = re.compile(r"^[A-Z](?:_[0-9]+|[0-9₀-₉]*)['′]*$")
_POINT_TOKEN = re.compile(r"[A-Z](?:_[0-9]+|[0-9₀-₉]*)['′]*")
_FREE_POINT_LETTERS = "HKIMNEFGOJLPQRTUVXYZW"


_GIVEN_PLANE_SYM_RE = re.compile(r"\(([A-Za-z0-9'′α-ωΑ-Ω]+)\)")
_SINGLE_PLANE_SYM_RE = re.compile(r"\(([PQRSα-ωΑ-Ω][0-9'′]*)\)")
_CONTEXT_PLANE_SYM_RE = re.compile(r"(?:mặt\s+phẳng|mp|cắt[^.]{0,30}bởi)\s*\(([A-Za-zα-ωΑ-Ω][0-9'′]*)\)", re.IGNORECASE | re.UNICODE)
_GIVEN_PLANE_ID_RE = re.compile(
    r"^pl_([A-Zα-ωΑ-Ω][0-9₀-₉'′]*|alpha|beta|gamma|delta|sigma|omega|pi|phi|lambda|Alpha|Beta|Gamma|Delta|Sigma|Omega|Pi|Phi|Lambda)$"
)
_SPHERE_EXPLICIT_SYM_RE = re.compile(r"\(([A-Za-zΑ-Ωα-ω][0-9₀-₉'′]*)\)")
_CONTEXT_SPHERE_SYM_RE = re.compile(r"(?:mặt|khối)\s+cầu\s*\(([A-Za-zΑ-Ωα-ω][0-9₀-₉'′]*)\)", re.IGNORECASE | re.UNICODE)
_SPHERE_CENTER_POOL = ("I", "J", "K", "O")
_GREEK_PLANE_ID_MAP = {
    "alpha": "α",
    "beta": "β",
    "gamma": "γ",
    "delta": "δ",
    "sigma": "Σ",
    "omega": "Ω",
    "pi": "Π",
    "phi": "Φ",
    "lambda": "Λ",
}
_POINT_POOL_EXTRA = ("H₁", "K₁", "I₁", "M₁", "N₁", "E₁", "F₁", "G₁", "O₁", "P₁", "Q₁", "R₁")
_LINE_FREE_POOL = ("d", "d′", "d″", "Δ", "Δ′", "Δ″", "d₁", "d₂", "d₃", "Δ₁")
_AXIS_INTER_POOL = ("Δ", "Δ′", "Δ″", "d", "d′", "d″", "Δ₁", "d₁", "d₂", "d₃")
_PLANE_FREE_POOL = ("(α)", "(β)", "(γ)", "(Q)", "(R)", "(P)", "(P₁)", "(P₂)", "(P₃)", "(Q₁)")
_SPHERE_FREE_POOL = ("(S)", "(S′)", "(S″)", "(S₁)", "(S₂)")
_CIRCLE_FREE_POOL = ("(C)", "(C′)", "(C₁)", "(C₂)", "(C₃)")


def _compute_birth_ranks(proof_graph: "ConstructionProofGraph") -> tuple[dict[str, int], dict[str, int]]:
    """Return `(birth_rank, creation_seq)` over objects in deterministic topological order."""
    objs = proof_graph.objects
    node_map = proof_graph.node_map()
    try:
        order = topological_order(proof_graph)
    except Exception:
        order = [n.node_id for n in proof_graph.nodes]

    birth_rank: dict[str, int] = {}
    creation_seq: dict[str, int] = {}
    seq = 0

    for oid, obj in sorted(objs.items()):
        if obj.origin == "GIVEN_OBJECT" or obj.supporting_node_id is None:
            birth_rank[oid] = 0
            creation_seq[oid] = seq
            seq += 1

    for step_rank, nid in enumerate(order, start=1):
        node = node_map.get(nid)
        if node is None:
            continue
        if node.node_type == "GIVEN":
            for oid in (*node.object_refs, *node.output_objects):
                if oid not in birth_rank:
                    birth_rank[oid] = 0
                    creation_seq[oid] = seq
                    seq += 1
        elif node.node_type in ("CONSTRUCTION", "DERIVED_RELATION"):
            for oid in node.output_objects:
                if oid not in birth_rank:
                    birth_rank[oid] = step_rank
                    creation_seq[oid] = seq
                    seq += 1

    tail_rank = len(order) + 1
    for oid in sorted(objs):
        if oid not in birth_rank:
            birth_rank[oid] = tail_rank
            creation_seq[oid] = seq
            seq += 1
    return birth_rank, creation_seq


def learner_display_names(
    proof_graph: "ConstructionProofGraph",
    *,
    reserved_points: Iterable[str] = (),
    problem_text: str = "",
    shared_point_labels_by_coord: dict[tuple[str, ...], str] | None = None,
) -> dict[str, str]:
    """Causal authority for learner-facing object symbols in topological `birth_rank` order.

    Invariants preserved:
    - Textbook given points keep their exact symbols (`taken_pts`).
    - Symbols are locked deterministically by `birth_rank` (never allocated out-of-order and never referencing
      objects born later than the named object).
    - No two derived `point3`, `line3`, `plane3`, or `sphere3` share the same `display_label`.
    - Pre-existing plane names such as `(P)` are reserved so derived auxiliary planes use `(α)` / `(β)` / `(Q)`.
    - Circumscribed axes (`ax_*`) and plane-plane intersections (`delta_*`) prefer `Δ`/`Δ′` when `< 2`
      already-born points lie on them.
    """
    from fractions import Fraction
    from itertools import combinations

    from app.simulation.geometry import exact as E
    from app.simulation.geometry.predicates import collinear

    objs = proof_graph.objects
    node_map = proof_graph.node_map()
    birth_rank, creation_seq = _compute_birth_ranks(proof_graph)
    causal_order = sorted(objs.keys(), key=lambda oid: (birth_rank.get(oid, 10**6), creation_seq.get(oid, 10**6), oid))

    pts: dict[str, E.Vec3] = {
        oid: objs[oid].exact_value
        for oid in causal_order
        if objs[oid].object_kind == "point3" and isinstance(objs[oid].exact_value, E.Vec3)
    }
    named: dict[str, str] = {}
    taken_pts: set[str] = {oid for oid in pts if _TEXTBOOK_POINT.match(oid)}
    taken_pts.update(str(p) for p in reserved_points if _TEXTBOOK_POINT.match(str(p)))
    taken_planes: set[str] = set()
    used_derived_labels: set[str] = set()

    for oid, o in sorted(objs.items()):
        if o.origin == "GIVEN_OBJECT" and o.object_kind == "plane3":
            for m in _GIVEN_PLANE_SYM_RE.findall(str(o.label or "")):
                taken_planes.add(f"({m})")
            if _GIVEN_PLANE_SYM_RE.fullmatch(oid):
                taken_planes.add(oid)
            m_single = _SINGLE_PLANE_SYM_RE.search(str(o.label or ""))
            m_pl_id = _GIVEN_PLANE_ID_RE.fullmatch(oid)
            if m_single and oid not in named:
                given_sym = f"({m_single.group(1)})"
                taken_planes.add(given_sym)
                named[oid] = given_sym
            elif m_pl_id and oid not in named:
                tok_raw = m_pl_id.group(1)
                mapped_tok = _GREEK_PLANE_ID_MAP.get(tok_raw.lower(), tok_raw)
                given_sym = f"({mapped_tok})"
                if given_sym not in taken_planes:
                    taken_planes.add(given_sym)
                    named[oid] = given_sym

    # Also extract explicit single-symbol cutting/target plane names mentioned in source problem_text (e.g. `(β)`, `(γ)`)
    explicit_ctx_planes: list[str] = []
    if problem_text:
        for m_ctx in _CONTEXT_PLANE_SYM_RE.finditer(str(problem_text)):
            cand_ctx = f"({m_ctx.group(1)})"
            if cand_ctx not in explicit_ctx_planes and cand_ctx not in taken_planes:
                explicit_ctx_planes.append(cand_ctx)

    sphere_center_coords: set[tuple[str, str, str]] = {
        (str(o_sp.exact_value.center.x), str(o_sp.exact_value.center.y), str(o_sp.exact_value.center.z))
        for o_sp in objs.values()
        if o_sp.object_kind == "sphere3" and hasattr(o_sp.exact_value, "center") and isinstance(o_sp.exact_value.center, E.Vec3)
    }

    def _alloc_non_textbook_point(
        pid: str,
        sup_op: str | None = None,
        *,
        is_sphere_center: bool = False,
        blocked: set[str] | None = None,
    ) -> str:
        # (P) is a plane of the problem: no helper point is called P.
        disallowed = taken_pts | used_derived_labels | (blocked or set()) | {
            pl[1:-1] for pl in (*taken_planes, *explicit_ctx_planes)
        }
        if is_sphere_center:
            cand_sph_c = next((c for c in _SPHERE_CENTER_POOL if c not in disallowed), None)
            if cand_sph_c is not None:
                return cand_sph_c
        if sup_op == "op.triangle_centroid" and "G" not in disallowed:
            return "G"
        m_prime = re.fullmatch(r"([A-Z])p", pid)
        if m_prime:
            cand = f"{m_prime.group(1)}'"
            if cand not in disallowed:
                return cand
        m_ax = re.fullmatch(r"([A-Z])_ax", pid)
        if m_ax:
            cand = m_ax.group(1)
            if cand not in disallowed:
                return cand
        lead = pid.split("_")[0]
        # O reads as the centre of the base, so no foot of a perpendicular is called O.
        if re.fullmatch(r"[A-Z]", lead) and lead not in disallowed and (lead, sup_op) != ("O", "op.project_point_to_plane"):
            return lead
        return next(
            (c for c in (*_FREE_POINT_LETTERS, *_POINT_POOL_EXTRA) if c not in disallowed),
            "X₁",
        )

    # Reserve learner-facing names for non-textbook given points (e.g. `S_ax`, `T_ax`, `Op`, `Ip`, `Kp`) present in frame.points.
    for rp in reserved_points:
        rp_s = str(rp)
        if not rp_s or _TEXTBOOK_POINT.match(rp_s) or rp_s in pts or rp_s in named:
            continue
        if re.fullmatch(r"[A-Z]p|[A-Z]_ax", rp_s) or MACHINE_ID_RE.search(rp_s):
            rp_name = _alloc_non_textbook_point(rp_s)
            taken_pts.add(rp_name)
            used_derived_labels.add(rp_name)
            named[rp_s] = rp_name

    # First allocate point names strictly in topological creation order.
    # When `shared_point_labels_by_coord` is supplied across alternative plans of the same problem,
    # equal 3D coordinates reuse the same display letter and distinct coordinates never collide on the same letter.
    for oid in causal_order:
        if oid not in pts or _TEXTBOOK_POINT.match(oid):
            continue
        sup_node = node_map.get(objs[oid].supporting_node_id or "")
        sup_op = sup_node.producing_operation_id if sup_node else None
        pv_oid = pts[oid]
        coord_key: tuple[str, str, str] = (str(pv_oid.x), str(pv_oid.y), str(pv_oid.z))
        is_sph_c = coord_key in sphere_center_coords
        if shared_point_labels_by_coord is not None:
            preferred_shared = shared_point_labels_by_coord.get(coord_key)
            if preferred_shared and preferred_shared not in taken_pts and preferred_shared not in used_derived_labels:
                name = preferred_shared
            else:
                foreign_labels = {lbl for ck, lbl in shared_point_labels_by_coord.items() if ck != coord_key}
                name = _alloc_non_textbook_point(oid, sup_op, is_sphere_center=is_sph_c, blocked=foreign_labels)
            shared_point_labels_by_coord.setdefault(coord_key, name)
        else:
            name = _alloc_non_textbook_point(oid, sup_op, is_sphere_center=is_sph_c)
        taken_pts.add(name)
        used_derived_labels.add(name)
        named[oid] = name

    disp = lambda pid: named.get(pid, pid)  # noqa: E731
    zero = E.Vec3(Fraction(0), Fraction(0), Fraction(0))

    def ordered(oid: str, on: list[str], k: int) -> list[str]:
        hint = [t for t in _POINT_TOKEN.findall(oid.split("_", 1)[-1]) if t in on]
        return list(dict.fromkeys([*hint, *on]))[:k]

    pts_alpha = sorted(pts.keys())
    solid_face_vertex_lists: list[list[str]] = []
    coord_to_given_pid = {(pts[pid].x, pts[pid].y, pts[pid].z): pid for pid in pts_alpha}
    for _oid_s, _o_s in sorted(objs.items()):
        if _o_s.object_kind == "solid" and hasattr(_o_s.exact_value, "vertices") and hasattr(_o_s.exact_value, "faces"):
            _poly = _o_s.exact_value
            _meta_vids = list((_o_s.metadata or {}).get("vertex_ids") or ())
            _idx_to_pid: dict[int, str] = {}
            for _idx_v, _vec_v in enumerate(_poly.vertices):
                if _idx_v < len(_meta_vids) and _meta_vids[_idx_v] in pts and pts[_meta_vids[_idx_v]] == _vec_v:
                    _idx_to_pid[_idx_v] = str(_meta_vids[_idx_v])
                else:
                    _matched = coord_to_given_pid.get((_vec_v.x, _vec_v.y, _vec_v.z))
                    if _matched:
                        _idx_to_pid[_idx_v] = _matched
            for _face in _poly.faces:
                if len(_face) >= 3 and all(_idx in _idx_to_pid for _idx in _face):
                    solid_face_vertex_lists.append([_idx_to_pid[_idx] for _idx in _face])

    taken_spheres: set[str] = set()
    taken_circles: set[str] = set()

    for oid in causal_order:
        o = objs[oid]
        val = o.exact_value
        if oid in named:
            continue
        if o.object_kind in ("circle3", "curved_solid3", "solid", "sphere3") or _GIVEN_PLANE_ID_RE.fullmatch(oid):
            pass
        elif not MACHINE_ID_RE.search(oid):
            continue
        rank_cur = birth_rank.get(oid, 10**6)
        sup_node = node_map.get(o.supporting_node_id or "")
        sup_op = sup_node.producing_operation_id if sup_node else None
        prior_pts = [p for p in pts_alpha if birth_rank.get(p, 0) <= rank_cur]

        if isinstance(val, E.Line3):
            on_line = [p for p in prior_pts if (pts[p] - val.point).cross(val.direction) == zero]
            is_axis_or_inter = (
                oid.startswith("ax_")
                or oid.startswith("delta_")
                or sup_op in ("op.line_perp_plane_through_point", "op.intersect_planes")
            )
            pool = _AXIS_INTER_POOL if is_axis_or_inter else _LINE_FREE_POOL
            label: str | None = None
            # An axis is "Δ" unless two given points already span it (the altitude SO of a regular pyramid IS the axis).
            given_on_line = [p for p in on_line if objs[p].origin == "GIVEN_OBJECT"]
            if oid.startswith("ax_") and len(given_on_line) >= 2:
                on_line = given_on_line
            if len(on_line) >= 2 and not (is_axis_or_inter and oid.startswith("ax_") and len(given_on_line) < 2):
                two = ordered(oid, on_line, 2)
                cand = "".join(disp(p) for p in two)
                if cand and cand not in used_derived_labels and cand not in taken_pts:
                    label = cand
            if label is None:
                label = next((c for c in pool if c not in used_derived_labels and c not in taken_pts), f"d{len(used_derived_labels) + 1}")
            used_derived_labels.add(label)
            named[oid] = label

        elif isinstance(val, E.Segment3):
            on_seg = [p for p in prior_pts if pts[p] in (val.point_a, val.point_b)]
            two = ordered(oid, on_seg, 2)
            named[oid] = "".join(disp(p) for p in two) if len(two) == 2 else next(
                (c for c in _LINE_FREE_POOL if c not in used_derived_labels), "d"
            )

        elif isinstance(val, E.Plane3):
            if oid in ("pl_base", "pl_top", "mp_day"):
                named[oid] = "mặt phẳng đáy trên" if oid == "pl_top" else "mặt phẳng đáy"
                continue
            on_pl = [p for p in prior_pts if val.signed_eval(pts[p]) == 0]
            given_on = [p for p in on_pl if objs[p].origin == "GIVEN_OBJECT"]
            cand_label: str | None = None
            hint_txt = str((sup_node.scene3d_render_hints or {}).get("learner_text") or "") if sup_node is not None else ""
            # 1) Honor explicit plane symbol attached to object ID, object label, or generating node hint (e.g. `pl_beta` or `(β)`)
            m_derived_id = _GIVEN_PLANE_ID_RE.fullmatch(oid)
            if m_derived_id:
                tok_d = m_derived_id.group(1)
                trial_d = f"({_GREEK_PLANE_ID_MAP.get(tok_d.lower(), tok_d)})"
                if trial_d not in taken_planes and trial_d not in used_derived_labels:
                    cand_label = trial_d
            if cand_label is None:
                for src_txt in (str(o.label or ""), hint_txt):
                    if not src_txt:
                        continue
                    m_ctx = _CONTEXT_PLANE_SYM_RE.search(src_txt) or _SINGLE_PLANE_SYM_RE.search(src_txt)
                    if m_ctx:
                        trial_s = f"({m_ctx.group(1)})"
                        if trial_s not in taken_planes and trial_s not in used_derived_labels:
                            cand_label = trial_s
                            break
            if cand_label is None:
                for _f_vids in solid_face_vertex_lists:
                    if all(birth_rank.get(_fv, 0) <= rank_cur and val.signed_eval(pts[_fv]) == 0 for _fv in _f_vids):
                        trial_face = f"({''.join(disp(p) for p in _f_vids)})"
                        if trial_face not in taken_planes and trial_face not in used_derived_labels:
                            cand_label = trial_face
                            break
            if cand_label is None and sup_op == "op.plane_through_three_points" and sup_node is not None:
                in_pts = [p for p in sup_node.input_object_ids if p in pts and birth_rank.get(p, 0) <= rank_cur and val.signed_eval(pts[p]) == 0]
                if len(in_pts) >= 3:
                    trial = f"({''.join(disp(p) for p in in_pts[:3])})"
                    if trial not in taken_planes and trial not in used_derived_labels:
                        cand_label = trial
            if cand_label is None:
                # A plane is named by points that determine it: A, C and the midpoint O of AC name no plane.
                for pool_pts in ([given_on, on_pl] if len(given_on) >= 3 else [on_pl]):
                    order = ordered(oid, pool_pts, len(pool_pts))
                    triples = list(combinations(order, 3))
                    some = next((list(t) for t in triples if not collinear(*(pts[p] for p in t))), [])
                    if len(order) == 4 and not any(collinear(*(pts[p] for p in t)) for t in triples):
                        some = order
                    if not some:
                        continue
                    trial = f"({''.join(disp(p) for p in some)})"
                    if trial not in taken_planes and trial not in used_derived_labels:
                        cand_label = trial
                    break
            if cand_label is None and oid in ("pl_sec", "pl_target") and explicit_ctx_planes:
                for trial_ctx in explicit_ctx_planes:
                    if trial_ctx not in taken_planes and trial_ctx not in used_derived_labels:
                        cand_label = trial_ctx
                        break
            if cand_label is None:
                cand_label = next(
                    (c for c in _PLANE_FREE_POOL if c not in taken_planes and c not in used_derived_labels),
                    f"(P{len(taken_planes) + 1})",
                )
            taken_planes.add(cand_label)
            used_derived_labels.add(cand_label)
            named[oid] = cand_label

        elif o.object_kind == "sphere3":
            sph_label: str | None = None
            raw_src_sym = str(getattr(val, "source_symbol", "") or (o.metadata or {}).get("source_symbol") or "").strip()
            if raw_src_sym:
                cand_src = raw_src_sym if (raw_src_sym.startswith("(") and raw_src_sym.endswith(")")) else f"({raw_src_sym})"
                if cand_src not in taken_spheres and cand_src not in used_derived_labels:
                    sph_label = cand_src
            if sph_label is None:
                m_sph_lbl = _SPHERE_EXPLICIT_SYM_RE.search(str(o.label or ""))
                if m_sph_lbl:
                    cand_lbl = f"({m_sph_lbl.group(1)})"
                    if cand_lbl not in taken_spheres and cand_lbl not in used_derived_labels:
                        sph_label = cand_lbl
            if sph_label is None and o.origin == "GIVEN_OBJECT" and problem_text:
                m_sph_ctx = _CONTEXT_SPHERE_SYM_RE.search(str(problem_text))
                if m_sph_ctx:
                    cand_ctx_s = f"({m_sph_ctx.group(1)})"
                    if cand_ctx_s not in taken_spheres and cand_ctx_s not in used_derived_labels:
                        sph_label = cand_ctx_s
            if sph_label is None:
                sph_label = next((c for c in _SPHERE_FREE_POOL if c not in taken_spheres and c not in used_derived_labels), "(S₁)")
            taken_spheres.add(sph_label)
            used_derived_labels.add(sph_label)
            named[oid] = sph_label

        elif o.object_kind == "circle3":
            circ_label = next((c for c in _CIRCLE_FREE_POOL if c not in taken_circles and c not in used_derived_labels), "(C₁)")
            taken_circles.add(circ_label)
            used_derived_labels.add(circ_label)
            named[oid] = circ_label

        elif o.object_kind == "curved_solid3":
            ckind = str(getattr(val, "kind", "") or "cone")
            named[oid] = {
                "cone": "Hình nón",
                "cylinder": "Hình trụ",
                "frustum": "Hình nón cụt",
                "ball": "Mặt cầu",
            }.get(ckind, "Khối tròn xoay")

        elif o.object_kind == "solid":
            _, named[oid] = classify_polyhedron_shape(val)

        elif o.object_kind == "section":
            poly = getattr(val, "polygon", None) or ()
            ordered_poly_pts: list[str] = []
            for v in poly:
                hit = next((p for p in prior_pts if pts[p] == v), None)
                if hit and hit not in ordered_poly_pts:
                    ordered_poly_pts.append(hit)
            named[oid] = "".join(disp(p) for p in ordered_poly_pts) if len(ordered_poly_pts) >= 3 else "Thiết diện"

        elif o.object_kind == "curved_section3":
            if getattr(val, "radius_sq", None) is not None and getattr(val, "semi_major_sq", None) is None:
                named[oid] = "Thiết diện tròn"
            elif getattr(val, "semi_major_sq", None) is not None:
                named[oid] = "Thiết diện elip"
            else:
                named[oid] = "Thiết diện"

        elif o.object_kind == "quantity":
            named[oid] = "Kết quả"

    return named


_VERTEX_RUN = re.compile(r"(?<![\w'′∠])((?:[A-Z](?:['′]|[₀-₉]+)?){2,})(?![\w'′])")
_VERTEX = re.compile(r"[A-Z](?:['′]|[₀-₉]+)?")


def vertex_name_speller(
    frame: Any, names: dict[str, str], objects: Iterable[dict[str, Any]] = (), stated: Iterable[str] = (),
) -> Callable[[str], str]:
    """One spelling per edge and face of the given solid: apex first (SD, (SAD)), else unprimed and alphabetical (AA', AD).

    A radius of a ball in the scene's `objects` keeps its centre first (IS). A spelling the problem itself uses wins:
    the premises are in the frame, the names in the question come as `stated`.
    Angles (∠SBA), rays ("hai tia BS và BA") and polygon names keep their order.
    """
    pts, text, objects = frame.points, str(getattr(frame, "problem_text", "") or ""), list(objects)
    balls = [o.get("anchor") for o in objects if o.get("curved_kind") == "ball"]
    centres = {names.get(o["id"], o["id"]) for o in objects if o.get("xyz") and o["xyz"] in balls}
    sym_at = {v: names.get(pid, pid) for pid, v in sorted(pts.items(), reverse=True)}
    poly, apex, verts = frame.polyhedron, None, set()
    if poly is not None and poly.vertices:
        verts = {sym_at[v] for v in poly.vertices if v in sym_at}
        tops = [sym_at.get(v) for i, v in enumerate(poly.vertices) if sum(i in f for f in poly.faces) == len(poly.faces) - 1]
        # Any vertex of a tetrahedron could be the apex; the problem says which ("tứ diện S.ABC").
        apex = tops[0] if len(tops) == 1 else next((t for t in tops if t and re.search(rf"\b{re.escape(t)}\.[A-Z]", text)), None)
    for cone in (c for c in frame.curved_solids.values() if c.kind == "cone" and c.apex_or_top is not None):
        apex = sym_at.get(cone.apex_or_top)
        verts = {apex, sym_at.get(cone.anchor)} - {None}
    stated = {m.group(1).replace("′", "'") for t in (text, *stated) for m in _VERTEX_RUN.finditer(t)}
    order = lambda s: (s != apex, s[0], len(s))  # noqa: E731

    def _spell(m: re.Match[str]) -> str:
        run, vs = m.group(1), _VERTEX.findall(m.group(1))
        in_plane = m.string[m.start() - 1:m.start()] == "(" and m.string[m.end():m.end() + 1] == ")"
        if not (set(vs) <= verts or (len(vs) == 2 and apex in vs and not centres & set(vs))) or len(set(vs)) != len(vs) or run.replace("′", "'") in stated:
            return run
        if len(vs) == 2:
            return run if re.search(r"tia (?:\S+ và )?$", m.string[:m.start()]) else "".join(sorted(vs, key=order))
        if not in_plane:
            return run
        if len(vs) == 3:
            return "".join(sorted(vs, key=order))
        i = min(range(len(vs)), key=lambda k: (vs[k] != apex, len(vs[k]), vs[k]))
        ring = vs[i:] + vs[:i]
        back = [ring[0], *reversed(ring[1:])]
        return "".join(min(ring, back, key=lambda r: (len(r[1]), r[1])))

    return lambda t: _VERTEX_RUN.sub(_spell, t) if verts and isinstance(t, str) else t


def derive_section_constituents(
    proof_graph: "ConstructionProofGraph",
    base_names: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Deterministically synthesize verified section vertex points and face-trace segments for presentation & Scene3D.

    Reuses any pre-existing `point3`/`segment3` objects whose exact coordinates match (`canonical_point_key`), and creates
    unique constituent `point3`/`segment3` specs with non-colliding display names only for vertices/traces not yet in `proof_graph`.
    """
    from fractions import Fraction

    from app.simulation.geometry import exact as E
    from app.simulation.geometry import section as S
    from .objects import canonical_point_key

    names = dict(base_names if base_names is not None else learner_display_names(proof_graph))
    disp = lambda pid: names.get(pid, pid)  # noqa: E731
    objs = proof_graph.objects
    node_map = proof_graph.node_map()
    birth_rank, _ = _compute_birth_ranks(proof_graph)

    taken_pts: set[str] = {
        *(oid for oid, o in objs.items() if o.object_kind == "point3" and _TEXTBOOK_POINT.match(oid)),
        *(names[oid] for oid, o in objs.items() if o.object_kind == "point3" and oid in names),
    }
    used_derived: set[str] = {
        *(names[oid] for oid, o in objs.items() if oid in names and o.object_kind in ("point3", "line3", "plane3")),
        *(names[oid].strip("()") for oid, o in objs.items() if oid in names and o.object_kind == "plane3"),
        *taken_pts,
    }

    pts_by_ck: dict[str, tuple[int, str]] = {}
    for oid, o in sorted(objs.items()):
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            ck = o.canonical_geom_key
            rk = birth_rank.get(oid, 10**6)
            if ck not in pts_by_ck or rk < pts_by_ck[ck][0]:
                pts_by_ck[ck] = (rk, oid)

    segs_by_ck: dict[frozenset[str], tuple[int, str]] = {}
    for oid, o in sorted(objs.items()):
        if o.object_kind == "segment3" and isinstance(o.exact_value, E.Segment3):
            ep_ck = frozenset((canonical_point_key(o.exact_value.point_a), canonical_point_key(o.exact_value.point_b)))
            rk = birth_rank.get(oid, 10**6)
            if ep_ck not in segs_by_ck or rk < segs_by_ck[ep_ck][0]:
                segs_by_ck[ep_ck] = (rk, oid)

    solid_vid_map: dict[str, list[str]] = {}
    for oid, o in objs.items():
        if o.object_kind == "solid" and isinstance(o.exact_value, S.Polyhedron):
            mapped: list[str] = []
            for v in o.exact_value.vertices:
                hit = pts_by_ck.get(canonical_point_key(v))
                mapped.append(hit[1] if hit else f"V{len(mapped) + 1}")
            solid_vid_map[oid] = mapped

    by_section: dict[str, dict[str, Any]] = {}
    extra_names: dict[str, str] = {}
    all_constituent_ids: set[str] = set()

    for node in sorted(
        (n for n in proof_graph.nodes if n.verification_status == "VERIFIED" and n.producing_operation_id == "op.polyhedron_plane_section"),
        key=lambda n: birth_rank.get((n.output_objects or ("",))[0], 10**6),
    ):
        for sec_oid in node.output_objects:
            sec_obj = objs.get(sec_oid)
            if sec_obj is None or not isinstance(sec_obj.exact_value, S.Section):
                continue
            sec_val: S.Section = sec_obj.exact_value
            sec_rank = birth_rank.get(sec_oid, 10**6)
            inputs_ctx = (node.geometry_context or {}).get("inputs") or {}
            solid_id = inputs_ctx.get("solid") or (node.input_object_ids[0] if node.input_object_ids else "solid_main")
            plane_id = inputs_ctx.get("plane") or (node.input_object_ids[1] if len(node.input_object_ids) > 1 else None)
            solid_obj = objs.get(solid_id)
            solid_poly = solid_obj.exact_value if (solid_obj and isinstance(solid_obj.exact_value, S.Polyhedron)) else None
            svids = solid_vid_map.get(solid_id, [])

            point_specs: list[dict[str, Any]] = []
            new_point_ids: list[str] = []
            reused_point_ids: list[str] = []
            all_point_ids: list[str] = []
            edge_descriptions: list[str] = []
            local_pts_by_ck: dict[str, str] = {}

            for idx, v in enumerate(sec_val.polygon):
                ck = canonical_point_key(v)
                edge_lbl = ""
                if idx < len(sec_val.vertex_sources):
                    vs = sec_val.vertex_sources[idx]
                    if vs.solid_edge_vertex_indices is not None:
                        u_i, w_i = vs.solid_edge_vertex_indices
                        if u_i < len(svids) and w_i < len(svids):
                            edge_lbl = f"{disp(svids[u_i])}{disp(svids[w_i])}"
                    elif vs.solid_vertex_index is not None and vs.solid_vertex_index < len(svids):
                        edge_lbl = disp(svids[vs.solid_vertex_index])
                existing = pts_by_ck.get(ck)
                if existing is not None and existing[0] <= sec_rank:
                    pid = existing[1]
                    if pid not in reused_point_ids:
                        reused_point_ids.append(pid)
                else:
                    pid = f"{sec_oid}_pt_{idx}"
                    sym = next((c for c in (*_FREE_POINT_LETTERS, *_POINT_POOL_EXTRA) if c not in taken_pts and c not in used_derived), f"Q{idx + 1}")
                    taken_pts.add(sym)
                    used_derived.add(sym)
                    names[pid] = sym
                    extra_names[pid] = sym
                    pts_by_ck[ck] = (sec_rank, pid)
                    all_constituent_ids.add(pid)
                    new_point_ids.append(pid)
                    deps_pt = [d for d in (solid_id, plane_id) if d and d in objs]
                    role_txt = f"Giao điểm {sym} trên cạnh {edge_lbl}" if edge_lbl else f"Giao điểm {sym} của thiết diện"
                    point_specs.append(
                        {
                            "id": pid,
                            "vec": v,
                            "label": sym,
                            "role": role_txt,
                            "depends": deps_pt,
                            "supporting_node_id": node.node_id,
                            "edge_label": edge_lbl,
                        }
                    )
                local_pts_by_ck[ck] = pid
                if pid not in all_point_ids:
                    all_point_ids.append(pid)
                if edge_lbl:
                    edge_descriptions.append(f"{disp(pid)} ∈ {edge_lbl}")
                else:
                    edge_descriptions.append(disp(pid))

            raw_steps = list(sec_val.steps)
            if not raw_steps and len(sec_val.polygon) >= 2:
                raw_steps = [
                    S.SectionStep(face_index=-1, a=sec_val.polygon[i], b=sec_val.polygon[(i + 1) % len(sec_val.polygon)])
                    for i in range(len(sec_val.polygon))
                ]

            segment_specs: list[dict[str, Any]] = []
            new_segment_ids: list[str] = []
            reused_segment_ids: list[str] = []
            all_segment_ids: list[str] = []
            face_labels: list[str] = []
            seen_seg_pairs: set[frozenset[str]] = set()

            for s_idx, sstep in enumerate(raw_steps):
                cka = canonical_point_key(sstep.a)
                ckb = canonical_point_key(sstep.b)
                if cka == ckb:
                    continue
                pair_ck = frozenset((cka, ckb))
                if pair_ck in seen_seg_pairs:
                    continue
                seen_seg_pairs.add(pair_ck)
                pa_id = local_pts_by_ck.get(cka) or (pts_by_ck[cka][1] if cka in pts_by_ck else None)
                pb_id = local_pts_by_ck.get(ckb) or (pts_by_ck[ckb][1] if ckb in pts_by_ck else None)
                if not pa_id or not pb_id or pa_id == pb_id:
                    continue

                f_lbl = ""
                if solid_poly is not None and 0 <= sstep.face_index < len(solid_poly.faces):
                    f_verts = [disp(svids[vi]) for vi in solid_poly.faces[sstep.face_index] if vi < len(svids)]
                    if f_verts:
                        f_lbl = f"({''.join(f_verts)})"
                        if f_lbl not in face_labels:
                            face_labels.append(f_lbl)

                ex_seg = segs_by_ck.get(pair_ck)
                if ex_seg is not None and ex_seg[0] <= sec_rank:
                    sid = ex_seg[1]
                    if sid not in reused_segment_ids:
                        reused_segment_ids.append(sid)
                else:
                    sid = f"{sec_oid}_tr_{len(segment_specs)}"
                    seg_sym = f"{disp(pa_id)}{disp(pb_id)}"
                    names[sid] = seg_sym
                    extra_names[sid] = seg_sym
                    segs_by_ck[pair_ck] = (sec_rank, sid)
                    all_constituent_ids.add(sid)
                    new_segment_ids.append(sid)
                    segment_specs.append(
                        {
                            "id": sid,
                            "point_a": sstep.a,
                            "point_b": sstep.b,
                            "endpoint_ids": [pa_id, pb_id],
                            "depends": [pa_id, pb_id],
                            "label": seg_sym,
                            "role": f"Đoạn giao tuyến {seg_sym}" + (f" trên mặt {f_lbl}" if f_lbl else ""),
                            "supporting_node_id": node.node_id,
                            "face_label": f_lbl,
                        }
                    )
                if sid not in all_segment_ids:
                    all_segment_ids.append(sid)

            poly_label = "".join(disp(pid) for pid in all_point_ids) if len(all_point_ids) >= 3 else disp(sec_oid)
            names[sec_oid] = poly_label
            extra_names[sec_oid] = poly_label

            by_section[sec_oid] = {
                "section_id": sec_oid,
                "polygon_label": poly_label,
                "point_specs": point_specs,
                "new_point_ids": tuple(new_point_ids),
                "reused_point_ids": tuple(reused_point_ids),
                "all_point_ids": tuple(all_point_ids),
                "segment_specs": segment_specs,
                "new_segment_ids": tuple(new_segment_ids),
                "reused_segment_ids": tuple(reused_segment_ids),
                "all_segment_ids": tuple(all_segment_ids),
                "face_labels": tuple(face_labels),
                "edge_descriptions": tuple(edge_descriptions),
            }

    return {
        "by_section": by_section,
        "extra_names": extra_names,
        "all_constituent_ids": all_constituent_ids,
    }


def _obj_sym(oid: str, names: dict[str, str] | None = None) -> str:
    """Return ONLY the bare mathematical symbol for `oid` (no Vietnamese kind noun prefix)."""
    if not oid:
        return "đối tượng"
    n = (names or {}).get(oid)
    if n:
        return n
    if oid == "delta_inter":
        return "Δ"
    if _TEXTBOOK_POINT.match(oid):
        return oid.replace("_", "")
    return oid if not MACHINE_ID_RE.search(oid) else "đối tượng phụ"


def _friendly_obj_name(oid: str, names: dict[str, str] | None = None) -> str:
    """Kind word from the id family + bare symbol from `learner_display_names`."""
    sym = _obj_sym(oid, names)
    if sym == "đối tượng phụ":
        return sym
    if oid == "delta_inter":
        return f"giao tuyến {sym}"
    if oid.startswith("M_"):
        kind_w = "hình chiếu" if (oid.endswith("_edge") or oid.count("_") == 1) else "trung điểm"
        return f"{kind_w} {sym}"
    for pfx, word in (
        ("day_", "đáy"),
        ("mat_", "mặt phẳng"),
        ("pl_par_skew_", "mặt phẳng phụ"),
        ("pl_", "mặt phẳng"),
        ("mp_", "mặt phẳng"),
        ("bis_", "mặt phẳng trung trực"),
        ("sph_main", "mặt cầu"),
        ("sph_in", "mặt cầu nội tiếp"),
        ("sph_", "mặt cầu ngoại tiếp"),
        ("circ_", "đường tròn"),
        ("csolid_", "khối"),
        ("solid_", ""),
        ("sec_", "thiết diện"),
        ("ax_", "trục ngoại tiếp"),
        ("ln_", "đường thẳng"),
        ("dt_", "đường thẳng"),
        ("seg_", "đoạn"),
        ("O_base", "tâm ngoại tiếp đáy"),
        ("I_meet", "giao điểm"),
        ("I_", "tâm"),
        ("H_", "hình chiếu"),
        ("K_alt_", "hình chiếu"),
        ("O_", "hình chiếu"),
    ):
        if oid.startswith(pfx):
            return f"{word} {sym}"
    return sym


_DEDUP_NOUNS = (
    r"tâm\s+ngoại\s+tiếp\s+đáy|"
    r"mặt\s+phẳng\s+trung\s+trực|"
    r"mặt\s+phẳng\s+phụ(?:\s+song\s+song)?|"
    r"mặt\s+cầu\s+ngoại\s+tiếp|"
    r"chân\s+đường\s+vuông\s+góc|"
    r"trục\s+ngoại\s+tiếp|"
    r"đường\s+thẳng|đoạn\s+thẳng|"
    r"mặt\s+phẳng|giao\s+tuyến|giao\s+điểm|"
    r"trung\s+điểm|trọng\s+tâm|trực\s+tâm|"
    r"hình\s+chiếu|thiết\s+diện|mặt\s+cầu|"
    r"điểm\s+dựng|đối\s+tượng\s+phụ|"
    r"đoạn|trục|tâm|đáy|của"
)
_DEDUP_RE = re.compile(rf"\b({_DEDUP_NOUNS})\s+\1\b", re.IGNORECASE | re.UNICODE)


def _normalize_vi_math_prose(text: str) -> str:
    """Clean doubled Vietnamese nouns, redundant compound kind prefixes, and spacing glitches."""
    txt = str(text or "").strip()
    if not txt:
        return txt
    for _ in range(3):
        txt = _DEDUP_RE.sub(r"\1", txt)
    replacements = (
        (r"\bmặt\s+phẳng\s+(mặt\s+phẳng(?:\s+phụ(?:\s+song\s+song)?|\s+trung\s+trực)?)\b", r"\1"),
        (r"\bmặt\s+phẳng\s+(đáy\s+[A-ZΔ])", r"\1"),
        (r"\btâm\s+(?:tâm\s+ngoại\s+tiếp\s+đáy|trung\s+điểm|chân\s+đường\s+vuông\s+góc)\b", "tâm"),
        (r"\bhình\s+chiếu\s+(?:chân\s+đường\s+vuông\s+góc|hình\s+chiếu)\b", "hình chiếu"),
        (r"\bgiao\s+tuyến\s+giao\s+tuyến\b", "giao tuyến"),
        (r"\btrục\s+trục\s+ngoại\s+tiếp\b", "trục ngoại tiếp"),
        (r"\bđoạn(?:\s+thẳng)?\s+đường\s+thẳng\b", "đoạn thẳng"),
        (r"\s{2,}", " "),
    )
    for pat, rep in replacements:
        txt = re.sub(pat, rep, txt, flags=re.IGNORECASE | re.UNICODE)
    return txt.strip()


def _finalize_step_sentence(text: str) -> str:
    """Normalize Vietnamese math prose and ensure terminal sentence punctuation."""
    txt = _normalize_vi_math_prose(text)
    if txt and txt[-1] not in (".", "?", "!", ":", ";"):
        txt = f"{txt}."
    return txt


def _substitute_raw_hint(
    node: ConstructionNode,
    raw_hint: str,
    names: dict[str, str],
    allowed_ids: set[str] | None = None,
) -> str:
    """Substitute known non-future machine IDs cleanly, avoiding noun-doubling when a noun already precedes `{id}`."""
    preceding_nouns = (
        "mặt phẳng phụ",
        "mặt phẳng trung trực",
        "mặt phẳng",
        "mặt cầu ngoại tiếp",
        "mặt cầu",
        "trục ngoại tiếp",
        "giao tuyến",
        "giao điểm",
        "trung điểm",
        "trọng tâm",
        "trực tâm",
        "hình chiếu",
        "chân đường vuông góc",
        "đường thẳng",
        "đoạn thẳng",
        "đoạn",
        "thiết diện",
        "đáy",
        "tâm",
        "trục",
    )
    noun_pat = "|".join(re.escape(w) for w in sorted(preceding_nouns, key=len, reverse=True))
    txt = raw_hint.strip()
    candidate_ids = sorted(
        {oid for oid in (*node.object_refs, *node.output_objects, *names) if allowed_ids is None or oid in allowed_ids},
        key=len,
        reverse=True,
    )
    for raw_id in candidate_ids:
        if MACHINE_ID_RE.fullmatch(raw_id.rstrip("'′")):
            pat_with_noun = re.compile(rf"({noun_pat})\s+{re.escape(raw_id)}(?![\w'′])", re.IGNORECASE | re.UNICODE)
            txt = pat_with_noun.sub(lambda m: f"{m.group(1)} {_obj_sym(raw_id, names)}", txt)
            pat_bare = re.compile(rf"(?<![\w'′]){re.escape(raw_id)}(?![\w'′])")
            txt = pat_bare.sub(_friendly_obj_name(raw_id, names), txt)
    return _normalize_vi_math_prose(txt)


def _resolve_dihedral_ray_rays_and_angle(
    node: ConstructionNode,
    out_objs: tuple[str, ...],
    proof_graph: "ConstructionProofGraph | None",
    names: dict[str, str],
) -> tuple[str | None, list[str], str]:
    """Resolve dihedral shared vertex on intersection edge, outward rays `tia VX`, and linear angle `∠X1VX2`."""
    ctx = node.geometry_context or {}
    inputs_dict = ctx.get("inputs") if isinstance(ctx.get("inputs"), dict) else {}
    vtx = (ctx.get("params") or {}).get("vertex") or inputs_dict.get("vertex")
    if not isinstance(vtx, str) or not vtx:
        return None, [], ""
    v_sym = _obj_sym(vtx, names)
    if not v_sym or MACHINE_ID_RE.search(v_sym):
        return None, [], ""
    reused_out = ctx.get("reused_outputs") if isinstance(ctx.get("reused_outputs"), dict) else {}
    slot_out = ctx.get("slot_objects") if isinstance(ctx.get("slot_objects"), dict) else {}
    ray_ids = [
        slot_out.get(k) or reused_out.get(k)
        for k in ("ray1", "ray2")
        if (slot_out.get(k) or reused_out.get(k))
    ]
    if not ray_ids:
        ray_ids = [
            oid for oid in out_objs
            if proof_graph and proof_graph.objects.get(oid) and proof_graph.objects[oid].object_kind == "line3"
        ][:2]

    other_pts: list[str] = []
    if proof_graph is not None:
        for rid in ray_ids:
            r_obj = proof_graph.objects.get(rid)
            r_sym = _obj_sym(rid, names)
            matched_other = ""
            # 1) Parse 2-point line symbol containing `v_sym` first (e.g. "KF" -> "K" when v_sym="F")
            if r_sym and v_sym in r_sym and not MACHINE_ID_RE.search(r_sym):
                if r_sym.startswith(v_sym) and len(r_sym) > len(v_sym):
                    cand_m = r_sym[len(v_sym):]
                    if cand_m and not cand_m.startswith("_"):
                        matched_other = cand_m
                elif r_sym.endswith(v_sym) and len(r_sym) > len(v_sym):
                    cand_m = r_sym[: len(r_sym) - len(v_sym)]
                    if cand_m and not cand_m.endswith("_"):
                        matched_other = cand_m
            # 2) Otherwise find a point3 on this line distinct from vtx (preferring GIVEN_OBJECT vertices over derived feet)
            if not matched_other and r_obj is not None and hasattr(r_obj.exact_value, "point") and hasattr(r_obj.exact_value, "direction"):
                ln_val = r_obj.exact_value
                cand_pts = sorted(
                    proof_graph.objects.items(),
                    key=lambda kv: (0 if kv[1].origin == "GIVEN_OBJECT" else 1, kv[0]),
                )
                for oid, po in cand_pts:
                    if oid == vtx or po.object_kind != "point3" or MACHINE_ID_RE.search(_obj_sym(oid, names)):
                        continue
                    pv = po.exact_value
                    if hasattr(pv, "x") and (pv - ln_val.point).cross(ln_val.direction).is_zero():
                        matched_other = _obj_sym(oid, names)
                        break
            if matched_other and not MACHINE_ID_RE.search(matched_other):
                other_pts.append(matched_other)

    if len(other_pts) >= 2:
        rays = [f"tia {v_sym}{other_pts[0]}", f"tia {v_sym}{other_pts[1]}"]
        ang = f"∠{other_pts[0]}{v_sym}{other_pts[1]}"
        return v_sym, rays, ang
    return v_sym, [], ""


def _friendly_learner_text(
    node: ConstructionNode,
    out_objs: tuple[str, ...],
    names: dict[str, str] | None = None,
    proof_graph: "ConstructionProofGraph | None" = None,
    allowed_ids: set[str] | None = None,
) -> str:
    """Synthesize fluent, mathematically grounded Vietnamese step explanations (zero generic fallbacks or forward refs)."""
    n_map = names or {}
    sym = lambda oid: _obj_sym(oid, n_map)  # noqa: E731
    fn = lambda oid: _friendly_obj_name(oid, n_map)  # noqa: E731
    ctx = node.geometry_context or {}
    inputs_dict = ctx.get("inputs") if isinstance(ctx.get("inputs"), dict) else {}
    in_ids = node.input_object_ids
    op_id = node.producing_operation_id

    if node.node_type == "GOAL":
        goal_kind = str(ctx.get("goal_kind") or "")
        ops_g = ctx.get("operands") if isinstance(ctx.get("operands"), dict) else {}

        def _g_sym(raw: Any, *, as_plane: bool = False) -> str:
            if isinstance(raw, str) and raw in n_map:
                s = n_map[raw]
                return s if s and not MACHINE_ID_RE.search(s) else ""
            if isinstance(raw, str) and _TEXTBOOK_POINT.match(raw):
                return raw
            if isinstance(raw, (list, tuple)) and raw:
                parts = [_g_sym(item, as_plane=False) for item in raw]
                if all(parts):
                    joined = "".join(parts)
                    return f"({joined})" if as_plane else joined
            return ""

        def _find_in_kind(kind: str) -> list[str]:
            if not proof_graph:
                return []
            return [
                oid for oid in in_ids
                if proof_graph.objects.get(oid) and proof_graph.objects[oid].object_kind == kind
            ]

        # Product Mission & Output Policy: describe exact geometric configuration & witness cleanly — NEVER disclose answers.
        if goal_kind == "construct_point":
            tgt = _g_sym(ops_g.get("target_object_id"))
            return _normalize_vi_math_prose(f"Xác định xong điểm {tgt} thỏa mãn yêu cầu dựng hình.") if tgt else "Hoàn thiện dựng điểm thỏa mãn yêu cầu bài toán."
        if goal_kind == "distance_skew_lines" and ops_g.get("construction_only"):
            return "Hoàn thiện đoạn vuông góc chung của hai đường thẳng chéo nhau."
        if goal_kind == "construct_intersection_line":
            return "Xác nhận giao tuyến đã dựng nằm đồng thời trong cả hai mặt phẳng."
        if goal_kind == "construct_section":
            secs = _find_in_kind("section")
            sec_s = sym(secs[0]) if secs else ""
            if sec_s and not MACHINE_ID_RE.search(sec_s):
                return f"Hoàn thiện thiết diện {sec_s} cắt khối đa diện."
            return "Hoàn thiện đa giác thiết diện cắt khối đa diện."
        if goal_kind == "section_area":
            pl_s = _g_sym(ops_g.get("plane"), as_plane=True)
            secs = _find_in_kind("section")
            sec_s = sym(secs[0]) if secs else ""
            if sec_s and pl_s:
                return _normalize_vi_math_prose(f"Thiết diện tạo bởi mặt phẳng {pl_s} cắt khối đa diện là đa giác {sec_s}.")
            if pl_s:
                return _normalize_vi_math_prose(f"Hoàn thiện thiết diện tạo bởi mặt phẳng {pl_s} cắt khối đa diện.")
            return "Hoàn thiện đa giác thiết diện của khối đa diện."
        if goal_kind == "polygon_area":
            pts_g = [_g_sym(p) for p in (ops_g.get("points") or ())]
            if len(pts_g) >= 3 and all(pts_g):
                noun = "Tam giác" if len(pts_g) == 3 else "Đa giác"
                return _normalize_vi_math_prose(f"{noun} {''.join(pts_g)} đã được dựng đầy đủ các cạnh và đỉnh.")
            return "Đa giác cần xét diện tích đã được dựng đầy đủ."
        if goal_kind in ("distance_point_plane", "distance_line_plane", "distance_planes"):
            pt_s = _g_sym(ops_g.get("point"))
            raw_pl = ops_g.get("plane") or ops_g.get("plane2")
            pl_s = _g_sym(raw_pl, as_plane=True)
            segs = _find_in_kind("segment3")
            seg_s = sym(segs[0]) if segs else ""
            pl_phrase = f"mặt phẳng {pl_s}" if pl_s.startswith("(") else (fn(str(raw_pl)) if isinstance(raw_pl, str) else "mặt phẳng")
            if seg_s and not MACHINE_ID_RE.search(seg_s) and pl_s:
                if pt_s:
                    return _normalize_vi_math_prose(f"Đoạn vuông góc {seg_s} biểu diễn khoảng cách từ điểm {pt_s} đến {pl_phrase}.")
                return _normalize_vi_math_prose(f"Đoạn vuông góc {seg_s} biểu diễn khoảng cách đến {pl_phrase}.")
            if pt_s and pl_s:
                return _normalize_vi_math_prose(f"Đoạn vuông góc hạ từ {pt_s} xuống {pl_s} biểu diễn khoảng cách cần tìm.")
            return "Đoạn vuông góc hạ tới mặt phẳng biểu diễn khoảng cách cần tìm."
        if goal_kind == "distance_point_line":
            pt_s = _g_sym(ops_g.get("point"))
            lns_g = ops_g.get("line")
            ln_lbl = "".join(_g_sym(x) for x in lns_g) if isinstance(lns_g, (list, tuple)) else _g_sym(lns_g)
            segs = _find_in_kind("segment3")
            seg_s = sym(segs[0]) if segs else ""
            if seg_s and not MACHINE_ID_RE.search(seg_s) and ln_lbl:
                return _normalize_vi_math_prose(f"Đoạn vuông góc {seg_s} biểu diễn khoảng cách từ {pt_s or 'điểm'} đến đường thẳng {ln_lbl}.")
            if pt_s:
                return _normalize_vi_math_prose(f"Chân đường vuông góc hạ từ {pt_s} xuống đường thẳng xác định khoảng cách cần tìm.")
            return "Đoạn vuông góc hạ xuống đường thẳng biểu diễn khoảng cách cần tìm."
        if goal_kind == "distance_skew_lines":
            l1_g = ops_g.get("line1")
            l2_g = ops_g.get("line2")
            l1_lbl = "".join(_g_sym(x) for x in l1_g) if isinstance(l1_g, (list, tuple)) else _g_sym(l1_g)
            l2_lbl = "".join(_g_sym(x) for x in l2_g) if isinstance(l2_g, (list, tuple)) else _g_sym(l2_g)
            segs = _find_in_kind("segment3")
            seg_s = sym(segs[0]) if segs else ""
            if (node.verification_evidence or {}).get("line_relation") == "parallel_distinct":
                return _normalize_vi_math_prose(
                    f"Đoạn vuông góc {seg_s} biểu diễn khoảng cách giữa hai đường thẳng song song {l1_lbl} và {l2_lbl}."
                    if seg_s and l1_lbl and l2_lbl
                    else "Đoạn vuông góc giữa hai đường thẳng song song biểu diễn khoảng cách cần tìm."
                )
            has_par_plane = proof_graph and any(n.producing_operation_id == "op.plane_through_line_parallel_line" for n in proof_graph.nodes)
            if seg_s and l1_lbl and l2_lbl:
                if has_par_plane:
                    return _normalize_vi_math_prose(f"Đoạn vuông góc {seg_s} hạ xuống mặt phẳng phụ song song biểu diễn khoảng cách giữa {l1_lbl} và {l2_lbl}.")
                return _normalize_vi_math_prose(f"Đoạn vuông góc chung {seg_s} biểu diễn khoảng cách giữa hai đường thẳng chéo nhau {l1_lbl} và {l2_lbl}.")
            return "Đoạn vuông góc đại diện khoảng cách giữa hai đường thẳng chéo nhau đã được dựng đầy đủ."
        if goal_kind == "angle_plane_plane":
            dih_nd = next((n for n in (proof_graph.nodes if proof_graph else ()) if n.producing_operation_id == "op.construct_dihedral_linear_angle"), None)
            if dih_nd is not None:
                v_s, rays, ang_s = _resolve_dihedral_ray_rays_and_angle(dih_nd, dih_nd.output_objects or dih_nd.object_refs, proof_graph, n_map)
                if v_s and len(rays) == 2 and ang_s:
                    return _normalize_vi_math_prose(
                        f"Góc phẳng nhị diện được xác định là {ang_s} ({rays[0]} và {rays[1]} tại {v_s})."
                    )
            return "Hai tia cùng vuông góc với giao tuyến đã xác định góc phẳng nhị diện."
        if goal_kind == "angle_line_plane":
            ln_g = ops_g.get("line") or ()
            pl_g = ops_g.get("plane") or ()
            ln_pts = [_g_sym(p) for p in ln_g] if isinstance(ln_g, (list, tuple)) else []
            pl_pts = [_g_sym(p) for p in pl_g] if isinstance(pl_g, (list, tuple)) else []
            pl_lbl = f"({''.join(pl_pts)})" if pl_pts else "mặt phẳng"
            ln_lbl = "".join(ln_pts) if len(ln_pts) >= 2 else "đường thẳng"
            shared = next((p for p in ln_pts if p in pl_pts), "")
            other = next((p for p in ln_pts if p != shared), "")
            segs = _find_in_kind("segment3")
            proj_s = sym(segs[0]) if segs else ""
            foot_cands = [
                sym(oid) for oid in _find_in_kind("point3")
                if sym(oid) not in (shared, other) and not MACHINE_ID_RE.search(sym(oid))
            ]
            # Find foot endpoint on proj_s opposite `shared`
            foot_s = ""
            if proj_s and shared:
                if proj_s.startswith(shared) and len(proj_s) > len(shared):
                    foot_s = proj_s[len(shared):]
                elif proj_s.endswith(shared) and len(proj_s) > len(shared):
                    foot_s = proj_s[: len(proj_s) - len(shared)]
            if not foot_s:
                foot_s = next((sym(oid) for oid in _find_in_kind("point3") if sym(oid) in pl_pts and sym(oid) != shared), "") or (foot_cands[0] if foot_cands else "")
            if shared and other and foot_s and shared != foot_s:
                return _normalize_vi_math_prose(
                    f"Xác định góc giữa {ln_lbl} và {pl_lbl} bằng ∠{other}{shared}{foot_s} qua hình chiếu {shared}{foot_s}."
                )
            return f"Đường thẳng {ln_lbl} và hình chiếu vuông góc trên {pl_lbl} đã xác định góc cần tìm."
        if goal_kind == "angle_lines":
            return "Cặp đường thẳng và giao điểm hoặc đường song song trung gian đã xác định góc cần tìm."
        if goal_kind == "solid_volume":
            return "Mặt đáy và đường cao tương ứng của khối đa diện đã được xác định."
        if goal_kind in ("segment_length", "point_distance"):
            a_s = _g_sym(ops_g.get("a"))
            b_s = _g_sym(ops_g.get("b"))
            segs = _find_in_kind("segment3")
            seg_s = sym(segs[0]) if segs else (f"{a_s}{b_s}" if a_s and b_s else "")
            if seg_s and not MACHINE_ID_RE.search(seg_s):
                return _normalize_vi_math_prose(f"Đoạn thẳng {seg_s} và các yếu tố vuông góc liên quan đã được dựng đầy đủ để tính độ dài.")
            return "Đoạn thẳng cần tính độ dài và các tam giác liên hệ đã được dựng đầy đủ."
        if goal_kind.startswith(("circumscribed_sphere_", "inscribed_sphere_", "sphere_plane_")):
            return "Tâm, bán kính và mặt cầu đã được dựng đầy đủ trên mô hình."
        if goal_kind in ("curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area"):
            has_sphere = bool(
                proof_graph
                and any(o.object_kind == "sphere3" for o in proof_graph.objects.values())
                and not any(o.object_kind == "curved_solid3" for o in proof_graph.objects.values())
            )
            if has_sphere:
                if goal_kind == "curved_solid_volume":
                    return "Tâm và bán kính của mặt cầu đã được xác định để tính thể tích khối cầu."
                return "Tâm và bán kính của mặt cầu đã được xác định để tính diện tích mặt cầu."
            return "Các kích thước đáy, chiều cao và đường sinh của khối tròn xoay đã được xác định."
        if goal_kind in ("curved_section_radius", "curved_section_area", "construct_curved_section"):
            return "Thiết diện cắt khối tròn xoay bởi mặt phẳng đã được xác định."
        if goal_kind in ("curved_volume_ratio", "curved_residual_volume"):
            return "Khối nón nhỏ đồng dạng và phần thiết diện song song đáy đã được xác định để đối chiếu tỉ số thể tích."
        if goal_kind in ("curved_circumscribed_sphere_radius", "curved_circumscribed_sphere_surface_area", "curved_circumscribed_sphere_volume"):
            cs_kind_g = ""
            if proof_graph is not None:
                cs_g = next((o for o in proof_graph.objects.values() if o.object_kind == "curved_solid3"), None)
                cs_kind_g = str(getattr(getattr(cs_g, "exact_value", None), "kind", "") or "")
            solid_noun_g = "hình trụ" if cs_kind_g == "cylinder" else ("hình nón" if cs_kind_g == "cone" else "khối tròn xoay")
            return f"Tâm và bán kính mặt cầu ngoại tiếp {solid_noun_g} trên trục đối xứng đã được xác định."
        if goal_kind in ("curved_inscribed_sphere_radius", "curved_inscribed_sphere_surface_area", "curved_inscribed_sphere_volume"):
            cs_kind_g = ""
            if proof_graph is not None:
                cs_g = next((o for o in proof_graph.objects.values() if o.object_kind == "curved_solid3"), None)
                cs_kind_g = str(getattr(getattr(cs_g, "exact_value", None), "kind", "") or "")
            solid_noun_g = "hình trụ" if cs_kind_g == "cylinder" else ("hình nón" if cs_kind_g == "cone" else "khối tròn xoay")
            return f"Tâm và bán kính mặt cầu nội tiếp {solid_noun_g} trên trục đối xứng đã được xác định."
        if goal_kind == "length_ratio":
            return "Hai đoạn thẳng cần đối chiếu tỉ số độ dài đã được xác định."
        return "Hoàn tất các đối tượng hình học cần khảo sát trên mô hình."

    def _safe_hint() -> str | None:
        raw_hint = node.scene3d_render_hints.get("learner_text")
        if isinstance(raw_hint, str) and raw_hint.strip():
            cand = _substitute_raw_hint(node, raw_hint, n_map, allowed_ids)
            if not any(tok in cand for tok in ("op.", "n_step_", "VERIFIED", "schema_version")) and not MACHINE_ID_RE.search(cand):
                return cand
        return None

    # Handle DERIVED_RELATION reuse (e.g. reused foot/segment instead of new perpendicular drop)
    if node.node_type == "DERIVED_RELATION" and op_id in ("op.project_point_to_plane", "op.project_point_to_line"):
        pt_id = inputs_dict.get("point") or (in_ids[0] if in_ids else "")
        tgt_id = inputs_dict.get("plane") or inputs_dict.get("line") or (in_ids[1] if len(in_ids) > 1 else "")
        reused = tuple(ctx.get("reused_objects") or ())
        foot_id = ""
        if reused:
            foot_id = next(
                (r for r in reused if proof_graph and proof_graph.objects.get(r) and proof_graph.objects[r].object_kind == "point3"),
                reused[0],
            )
        elif proof_graph:
            foot_id = next(
                (
                    r for r in node.object_refs
                    if r != pt_id and proof_graph.objects.get(r) and proof_graph.objects[r].object_kind == "point3"
                ),
                "",
            )
        if foot_id:
            return _normalize_vi_math_prose(
                f"Hình chiếu vuông góc của {sym(pt_id)} lên {sym(tgt_id)} là {sym(foot_id)}."
            )
    if node.node_type == "DERIVED_RELATION" and ctx.get("reused_objects"):
        hinted = _safe_hint()
        if hinted:
            return hinted

    # Operator-specific clear Vietnamese templates (covers all 29 operators: what + how + why)
    if op_id == "op.midpoint_segment":
        a = inputs_dict.get("a") or (in_ids[0] if len(in_ids) > 0 else "")
        b = inputs_dict.get("b") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Lấy {sym(out)} là trung điểm của đoạn {sym(a)}{sym(b)}.")

    if op_id == "op.divide_segment_ratio":
        a = inputs_dict.get("a") or (in_ids[0] if len(in_ids) > 0 else "")
        b = inputs_dict.get("b") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        ratio_raw = str((ctx.get("params") or {}).get("ratio") or "").strip()
        if ratio_raw:
            return _normalize_vi_math_prose(
                f"Lấy điểm {sym(out)} trên đoạn {sym(a)}{sym(b)} sao cho {sym(a)}{sym(out)} = ({ratio_raw}){sym(a)}{sym(b)}."
            )
        return _normalize_vi_math_prose(f"Lấy điểm {sym(out)} trên đoạn {sym(a)}{sym(b)} theo đúng tỉ số của giả thiết.")

    if op_id == "op.triangle_centroid":
        pts3 = "".join(sym(x) for x in in_ids[:3])
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định trọng tâm {sym(out)} của tam giác {pts3} (giao điểm các đường trung tuyến).")

    if op_id == "op.triangle_circumcenter":
        out = out_objs[0] if out_objs else ""
        out_sym = sym(out)
        pts3 = "".join(sym(x) for x in in_ids[:3])
        hinted = _safe_hint()
        if hinted and "tam giác đáy" not in hinted:
            if out_sym and not MACHINE_ID_RE.search(out_sym):
                if out_sym in hinted:
                    return _finalize_step_sentence(hinted)
                if hinted.startswith("Xác định tâm đường tròn"):
                    rewritten = hinted.replace("Xác định tâm đường tròn", f"Xác định {out_sym} là tâm đường tròn", 1)
                    return _finalize_step_sentence(rewritten)
                return _finalize_step_sentence(f"Xác định {out_sym}: {hinted}")
            return _finalize_step_sentence(hinted)
        return _normalize_vi_math_prose(f"Xác định {out_sym} là tâm đường tròn ngoại tiếp tam giác {pts3}.")

    if op_id == "op.triangle_orthocenter":
        pts3 = "".join(sym(x) for x in in_ids[:3])
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định trực tâm {sym(out)} của tam giác {pts3} (giao điểm các đường cao).")

    if op_id == "op.point_reflection":
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        c = inputs_dict.get("center") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Dựng {sym(out)} đối xứng với {sym(p)} qua tâm {sym(c)}.")

    if op_id == "op.translate_point_by_vector":
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        u = inputs_dict.get("u") or (in_ids[1] if len(in_ids) > 1 else "")
        v = inputs_dict.get("v") or (in_ids[2] if len(in_ids) > 2 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Tịnh tiến điểm {sym(p)} theo vectơ {sym(u)}{sym(v)} để xác định {sym(out)}.")

    if op_id == "op.connect_segment":
        a = inputs_dict.get("a") or (in_ids[0] if len(in_ids) > 0 else "")
        b = inputs_dict.get("b") or (in_ids[1] if len(in_ids) > 1 else "")
        return _normalize_vi_math_prose(f"Nối đoạn thẳng {sym(a)}{sym(b)}.")

    if op_id == "op.line_through_points":
        a = inputs_dict.get("a") or (in_ids[0] if len(in_ids) > 0 else "")
        b = inputs_dict.get("b") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        # The name already says which two points determine the line; the incidence axiom is not news.
        if sorted(sym(out)) == sorted(f"{sym(a)}{sym(b)}"):
            return _normalize_vi_math_prose(f"Dựng đường thẳng {sym(out)}.")
        return _normalize_vi_math_prose(f"Dựng đường thẳng {sym(out)} qua {sym(a)} và {sym(b)}.")

    if op_id == "op.line_parallel_through_point":
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        ln = inputs_dict.get("line") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Qua {sym(p)} dựng đường thẳng {sym(out)} song song với {fn(ln)}.")

    if op_id == "op.line_perp_plane_through_point":
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Qua {sym(p)} dựng trục {sym(out)} ⊥ {fn(pl)}.")

    if op_id == "op.plane_through_three_points":
        pts3 = [sym(x) for x in in_ids[:3]]
        out = out_objs[0] if out_objs else ""
        if sorted(sym(out).strip("()")) == sorted("".join(pts3)):
            return _normalize_vi_math_prose(f"Xác định mặt phẳng {sym(out)}.")
        return _normalize_vi_math_prose(f"Xác định mặt phẳng {sym(out)} qua {', '.join(pts3)}.")

    if op_id == "op.plane_through_point_perp_line":
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        ln = inputs_dict.get("line") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        if out.startswith("bis_") or p.startswith("M_"):
            return _normalize_vi_math_prose(f"Dựng mặt phẳng trung trực {sym(out)} của đoạn thẳng {sym(ln)}.")
        return _normalize_vi_math_prose(f"Dựng mặt phẳng {sym(out)} đi qua {sym(p)} và ⊥ {fn(ln)}.")

    if op_id == "op.plane_through_line_parallel_line":
        hl = inputs_dict.get("host_line") or (in_ids[0] if len(in_ids) > 0 else "")
        pl = inputs_dict.get("parallel_to_line") or inputs_dict.get("parallel_line") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        # A plane that IS a face of the solid is already drawn: the student uses that face, nothing is built.
        from app.simulation.geometry import exact as E

        pl_val_f = getattr(proof_graph.objects.get(out), "exact_value", None) if proof_graph else None
        solid_f = getattr(proof_graph.objects.get("solid_main"), "exact_value", None) if proof_graph else None
        if isinstance(pl_val_f, E.Plane3) and getattr(solid_f, "faces", None) and any(
            len(fc) >= 3 and all(pl_val_f.signed_eval(solid_f.vertices[k]) == 0 for k in fc) for fc in solid_f.faces
        ):
            return _normalize_vi_math_prose(f"Xét mặt {sym(out)} chứa {sym(hl)} và song song với {sym(pl)}.")
        return _normalize_vi_math_prose(f"Dựng mặt phẳng phụ {sym(out)} chứa {sym(hl)} và song song với {sym(pl)}.")

    if op_id == "op.plane_through_point_parallel_plane":
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        pl_label = fn(pl)
        if str(pl).startswith(("pl_base", "mp_day")):
            pl_label = "mặt phẳng đáy"
        elif proof_graph is not None and pl in proof_graph.objects:
            cs_pg = proof_graph.objects.get("csolid_main")
            pl_pg = proof_graph.objects.get(pl)
            if (
                cs_pg is not None
                and pl_pg is not None
                and getattr(cs_pg.exact_value, "kind", None) in ("cone", "cylinder")
                and hasattr(pl_pg.exact_value, "signed_eval")
                and getattr(cs_pg.exact_value, "anchor", None) is not None
                and pl_pg.exact_value.signed_eval(cs_pg.exact_value.anchor) == 0
            ):
                pl_label = "mặt phẳng đáy"
        return _normalize_vi_math_prose(f"Qua {sym(p)} dựng mặt phẳng {sym(out)} song song với {pl_label}.")

    if op_id == "op.plane_through_point_parallel_two_lines":
        from app.simulation.geometry import exact as E

        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        l1 = inputs_dict.get("line1") or (in_ids[1] if len(in_ids) > 1 else "")
        l2 = inputs_dict.get("line2") or (in_ids[2] if len(in_ids) > 2 else "")
        out = out_objs[0] if out_objs else ""
        p_val = proof_graph.objects[p].exact_value if (proof_graph and p in proof_graph.objects) else None
        l1_val = proof_graph.objects[l1].exact_value if (proof_graph and l1 in proof_graph.objects) else None
        l2_val = proof_graph.objects[l2].exact_value if (proof_graph and l2 in proof_graph.objects) else None
        on_l1 = (
            isinstance(p_val, E.Vec3)
            and isinstance(l1_val, E.Line3)
            and (p_val - l1_val.point).cross(l1_val.direction).is_zero()
        )
        on_l2 = (
            isinstance(p_val, E.Vec3)
            and isinstance(l2_val, E.Line3)
            and (p_val - l2_val.point).cross(l2_val.direction).is_zero()
        )
        if on_l1 and not on_l2:
            return _normalize_vi_math_prose(f"Qua đường thẳng {sym(l1)} (chứa {sym(p)}) dựng mặt phẳng {sym(out)} song song với đường thẳng {sym(l2)}.")
        if on_l2 and not on_l1:
            return _normalize_vi_math_prose(f"Qua đường thẳng {sym(l2)} (chứa {sym(p)}) dựng mặt phẳng {sym(out)} song song với đường thẳng {sym(l1)}.")
        return _normalize_vi_math_prose(f"Qua {sym(p)} dựng mặt phẳng {sym(out)} song song với cả hai đường thẳng {sym(l1)} và {sym(l2)}.")

    if op_id == "op.intersect_coplanar_lines":
        l1 = inputs_dict.get("line1") or (in_ids[0] if len(in_ids) > 0 else "")
        l2 = inputs_dict.get("line2") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định giao điểm {sym(out)} của hai đường thẳng cắt nhau {sym(l1)} và {sym(l2)}.")

    if op_id == "op.intersect_line_plane":
        ln = inputs_dict.get("line") or (in_ids[0] if len(in_ids) > 0 else "")
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        if out == "I_sph" or str(ln).startswith("ax_"):
            return _normalize_vi_math_prose(f"Xác định giao điểm {sym(out)} của trục {sym(ln)} và mặt phẳng trung trực {sym(pl)}.")
        return _normalize_vi_math_prose(f"Xác định giao điểm {sym(out)} của {fn(ln)} và {fn(pl)}.")

    if op_id == "op.intersect_planes":
        p1 = inputs_dict.get("plane1") or (in_ids[0] if len(in_ids) > 0 else "")
        p2 = inputs_dict.get("plane2") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định giao tuyến {sym(out)} của hai mặt phẳng {sym(p1)} và {sym(p2)}.")

    if op_id in ("op.project_point_to_line", "op.project_point_to_plane"):
        p = inputs_dict.get("point") or (in_ids[0] if len(in_ids) > 0 else "")
        tgt = inputs_dict.get("plane") or inputs_dict.get("line") or (in_ids[1] if len(in_ids) > 1 else "")
        prep = "lên" if op_id == "op.project_point_to_plane" else "tới"
        foot_pt = next(
            (o for o in out_objs if proof_graph and proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "point3"),
            "",
        ) or next(
            (o for o in node.object_refs if o != p and proof_graph and proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "point3"),
            "",
        )
        if foot_pt:
            if foot_pt not in out_objs and "segment" in ((node.geometry_context or {}).get("reused_outputs") or {}):
                # Foot and segment already drawn: the step adds only the perpendicularity, so it states it.
                return _normalize_vi_math_prose(
                    f"Ta có {sym(p)}{sym(foot_pt)} ⊥ {fn(tgt)} tại {sym(foot_pt)}, nên {sym(foot_pt)} là hình chiếu vuông góc của {sym(p)} "
                    f"{'lên' if op_id == 'op.project_point_to_plane' else 'trên'} {fn(tgt)}."
                )
            if foot_pt not in out_objs:
                return _normalize_vi_math_prose(f"Nối {sym(p)}{sym(foot_pt)} ⊥ {sym(tgt)}.")
            return _normalize_vi_math_prose(f"Hạ {sym(p)}{sym(foot_pt)} ⊥ {sym(tgt)}.")
        seg_out = next(
            (o for o in out_objs if proof_graph and proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "segment3"),
            out_objs[0] if out_objs else "",
        )
        if seg_out:
            return _normalize_vi_math_prose(f"Hạ {sym(seg_out)} ⊥ {sym(tgt)}.")
        return _normalize_vi_math_prose(f"Từ {sym(p)} hạ đường vuông góc {prep} {fn(tgt)}.")

    if op_id == "op.project_line_to_plane":
        ln = inputs_dict.get("line") or (in_ids[0] if len(in_ids) > 0 else "")
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        out = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định hình chiếu vuông góc {sym(out)} của {fn(ln)} lên mặt phẳng {sym(pl)}.")

    if op_id == "op.common_perpendicular_skew_lines":
        l1 = inputs_dict.get("line1") or (in_ids[0] if len(in_ids) > 0 else "")
        l2 = inputs_dict.get("line2") or (in_ids[1] if len(in_ids) > 1 else "")
        seg = next((o for o in out_objs if o.startswith("seg_") or (proof_graph and proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "segment3")), out_objs[0] if out_objs else "")
        return _normalize_vi_math_prose(f"Dựng đoạn vuông góc chung {sym(seg)} cắt và vuông góc đồng thời với hai đường chéo nhau {sym(l1)} và {sym(l2)}.")

    if op_id == "op.construct_dihedral_linear_angle":
        p1 = inputs_dict.get("plane1") or (in_ids[0] if len(in_ids) > 0 else "")
        p2 = inputs_dict.get("plane2") or (in_ids[1] if len(in_ids) > 1 else "")
        edge = inputs_dict.get("edge") or (in_ids[2] if len(in_ids) > 2 else "")
        v_s, oriented_rays, ang_s = _resolve_dihedral_ray_rays_and_angle(node, out_objs, proof_graph, n_map)
        vtx_raw = (ctx.get("params") or {}).get("vertex") or inputs_dict.get("vertex")
        if v_s and isinstance(vtx_raw, str) and (allowed_ids is None or vtx_raw in allowed_ids):
            if len(oriented_rays) == 2 and ang_s:
                return _normalize_vi_math_prose(
                    f"Tại {v_s} trên giao tuyến {sym(edge)}, dựng {oriented_rays[0]} và {oriented_rays[1]} cùng ⊥ {sym(edge)}, tạo góc {ang_s}."
                )
            return _normalize_vi_math_prose(
                f"Tại {v_s} trên giao tuyến {sym(edge)}, xác định hai tia trong {sym(p1)} và {sym(p2)} cùng ⊥ {sym(edge)}."
            )
        return _normalize_vi_math_prose(
            f"Xác định hai tia trong {sym(p1)} và {sym(p2)} cùng vuông góc với giao tuyến {sym(edge)}."
        )

    if op_id == "op.deduce_line_perp_plane_two_lines":
        ln = inputs_dict.get("line") or (in_ids[0] if len(in_ids) > 0 else "")
        l1 = inputs_dict.get("planar_line1") or (in_ids[1] if len(in_ids) > 1 else "")
        l2 = inputs_dict.get("planar_line2") or (in_ids[2] if len(in_ids) > 2 else "")
        pl = inputs_dict.get("plane") or (in_ids[3] if len(in_ids) > 3 else "")
        return _normalize_vi_math_prose(f"Xét mặt phẳng {sym(pl)}." if pl else f"Xét {sym(ln)} vuông góc với {sym(l1)} và {sym(l2)}.")

    if op_id == "op.deduce_parallel_line_plane_transfer":
        ln = inputs_dict.get("line") or (in_ids[0] if len(in_ids) > 0 else "")
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        pt = inputs_dict.get("sample_point") or inputs_dict.get("point") or (in_ids[2] if len(in_ids) > 2 else "")
        return _normalize_vi_math_prose(f"Chọn điểm {sym(pt)} trên {sym(ln)} để dựng khoảng cách tới {sym(pl)}.")

    if op_id == "op.deduce_planar_perp_from_perp_plane":
        pl_ln = inputs_dict.get("perp_line") or (in_ids[0] if len(in_ids) > 0 else "")
        in_pl = inputs_dict.get("line_in_plane") or (in_ids[1] if len(in_ids) > 1 else "")
        return _normalize_vi_math_prose(f"Suy ra {sym(in_pl)} ⊥ {sym(pl_ln)}.")

    if op_id == "op.polyhedron_plane_section":
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        sec = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định các giao điểm với cạnh và nối giao tuyến của {sym(pl)} trên từng mặt để khép kín thiết diện {sym(sec)}.")

    if op_id == "op.circumscribed_sphere_polyhedron":
        ctr = inputs_dict.get("center") or (in_ids[-1] if in_ids else "")
        sph = out_objs[0] if out_objs else ""
        return _normalize_vi_math_prose(f"Xác định mặt cầu ngoại tiếp {sym(sph)} có tâm {sym(ctr)} đi qua mọi đỉnh của khối đa diện.")

    if op_id == "op.inscribed_sphere_polyhedron":
        return _normalize_vi_math_prose("Xác định tâm mặt cầu nội tiếp cách đều tất cả các mặt của khối đa diện và tiếp xúc bên trong từng mặt.")

    if op_id == "op.sphere_plane_intersection":
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        return _normalize_vi_math_prose(f"Hạ hình chiếu từ tâm mặt cầu xuống {sym(pl)} và áp dụng hệ thức Pitago để xác định đường tròn giao tuyến.")

    if op_id == "op.sphere_plane_tangency":
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        return _normalize_vi_math_prose(f"Kiểm chứng khoảng cách từ tâm mặt cầu tới {sym(pl)} bằng đúng bán kính và xác định tiếp điểm.")

    if op_id == "op.curved_solid_plane_section":
        pl = inputs_dict.get("plane") or (in_ids[1] if len(in_ids) > 1 else "")
        sec_out = out_objs[0] if out_objs else ""
        sec_obj = proof_graph.objects.get(sec_out) if (proof_graph and sec_out) else None
        solid_kind_w = getattr(getattr(sec_obj, "exact_value", None), "solid_kind", "")
        sec_type_w = getattr(getattr(sec_obj, "exact_value", None), "section_type", "")
        solid_noun = "hình nón" if solid_kind_w == "cone" else ("hình trụ" if solid_kind_w == "cylinder" else "khối tròn xoay")
        if sec_type_w == "CIRCLE_PERP_AXIS":
            return _normalize_vi_math_prose(f"{sym(pl)} ⊥ trục cắt {solid_noun} theo thiết diện hình tròn.")
        if sec_type_w == "RECTANGLE_PARALLEL_TO_AXIS":
            return _normalize_vi_math_prose(f"{sym(pl)} ∥ trục cắt {solid_noun} theo thiết diện hình chữ nhật.")
        if sec_type_w in ("TRIANGLE_THROUGH_AXIS", "ISOSCELES_TRIANGLE_AXIAL"):
            return _normalize_vi_math_prose(f"{sym(pl)} qua trục cắt {solid_noun} theo thiết diện tam giác cân.")
        if sec_type_w in ("ISOSCELES_TRIANGLE_THROUGH_APEX", "TRIANGLE_THROUGH_APEX"):
            return _normalize_vi_math_prose(f"{sym(pl)} qua đỉnh cắt {solid_noun} theo thiết diện tam giác cân tại đỉnh.")
        return _normalize_vi_math_prose(f"Xác định thiết diện khi mặt phẳng {sym(pl)} cắt {solid_noun}.")

    if op_id == "op.circumscribed_sphere_cone":
        ctr = out_objs[0] if out_objs else ""
        sph = out_objs[1] if len(out_objs) > 1 else ""
        return _normalize_vi_math_prose(
            f"Trên trục hình nón, xác định tâm {sym(ctr)} và dựng mặt cầu ngoại tiếp {sym(sph)}."
        )

    if op_id == "op.circumscribed_sphere_cylinder":
        ctr = out_objs[0] if out_objs else ""
        sph = out_objs[1] if len(out_objs) > 1 else ""
        return _normalize_vi_math_prose(
            f"Lấy trung điểm {sym(ctr)} của trục hình trụ làm tâm và dựng mặt cầu ngoại tiếp {sym(sph)}."
        )

    if op_id == "op.inscribed_sphere_cone":
        ctr = out_objs[0] if out_objs else ""
        sph = out_objs[1] if len(out_objs) > 1 else ""
        return _normalize_vi_math_prose(
            f"Xác định tâm {sym(ctr)} trên trục từ thiết diện qua trục và dựng mặt cầu nội tiếp hình nón {sym(sph)}."
        )

    if op_id == "op.inscribed_sphere_cylinder":
        ctr = out_objs[0] if out_objs else ""
        sph = out_objs[1] if len(out_objs) > 1 else ""
        return _normalize_vi_math_prose(
            f"Lấy trung điểm {sym(ctr)} của trục hình trụ và dựng mặt cầu nội tiếp {sym(sph)}."
        )

    if op_id == "op.derive_cone_subsolid_from_section":
        return _normalize_vi_math_prose(
            "Xác định khối nón nhỏ đồng dạng giới hạn bởi thiết diện song song đáy."
        )

    hinted = _safe_hint()
    if hinted:
        return hinted

    listed = ", ".join(fn(oid) for oid in out_objs) if out_objs else ", ".join(fn(oid) for oid in in_ids)
    if node.node_type == "DERIVED_RELATION":
        return _normalize_vi_math_prose(f"Kiểm chứng và ghi nhận quan hệ hình học trên {listed}.")
    return _normalize_vi_math_prose(f"Xác định {listed} từ các đối tượng đã dựng trước đó.")


def classify_auxiliary_objects(proof_graph: ConstructionProofGraph) -> dict[str, dict[str, Any]]:
    """Classify every `AUXILIARY_CONSTRUCTION` object into the 8 educational-simulation categories (Phase B2).

    Distinguishes true mathematical/construction/visual dependencies from equivalent collinear `line3` duplicates
    co-emitted alongside finite perpendicular `segment3` drops and genuine zero-consumer irrelevant auxiliaries.
    """
    nd_map = proof_graph.node_map()
    used_inputs = {
        oid for nd in proof_graph.nodes if nd.node_type != "GIVEN" for oid in nd.input_object_ids
    }
    goal_witness_ids: set[str] = set()
    for nd in proof_graph.nodes:
        if nd.node_type == "GOAL":
            goal_witness_ids.update((nd.geometry_context or {}).get("witness_object_ids") or ())

    adj: dict[str, list[str]] = {}
    for nd in proof_graph.nodes:
        for dep in nd.dependency_ids:
            adj.setdefault(dep, []).append(nd.node_id)

    result: dict[str, dict[str, Any]] = {}
    for oid, obj in sorted(proof_graph.objects.items()):
        if obj.origin != "AUXILIARY_CONSTRUCTION":
            continue
        src = nd_map.get(obj.supporting_node_id or "")
        op = str(src.producing_operation_id or "") if src else ""
        out_objs = list(src.output_objects) if src else []
        sib_used = any(s != oid and s in used_inputs for s in out_objs)
        # A reused foot segment is still this node's segment: the co-emitted carrier line only re-draws it.
        reused = list(((src.geometry_context or {}).get("reused_outputs") or {}).values()) if src else []
        sib_seg = [s for s in (*out_objs, *reused) if s != oid and s in proof_graph.objects and proof_graph.objects[s].object_kind == "segment3"]
        ref_consumers = [
            nd.node_id
            for nd in proof_graph.nodes
            if nd.node_type != "GIVEN"
            and nd.node_id != obj.supporting_node_id
            and oid not in nd.input_object_ids
            and oid in nd.object_refs
        ]
        dep_consumers = [
            nd.node_id
            for nd in proof_graph.nodes
            if nd.node_type != "GIVEN" and oid in nd.input_object_ids
        ]

        if oid in used_inputs:
            cls_name = (
                "1_ESSENTIAL_MATH_PREREQUISITE"
                if src and any(nd_map[c].node_type in ("CONSTRUCTION", "GOAL") for c in adj.get(src.node_id, ()))
                else "2_REQUIRED_CONSTRUCTION_DEPENDENCY"
            )
            suppress = False
        elif oid in goal_witness_ids:
            cls_name = "1_ESSENTIAL_MATH_PREREQUISITE"
            suppress = False
        elif (
            op in ("op.project_point_to_plane", "op.project_point_to_line", "op.common_perpendicular_skew_lines")
            and obj.object_kind == "line3"
            and sib_seg
            and not dep_consumers
            and not ref_consumers
        ):
            cls_name = "5_EQUIVALENT_DUPLICATE"
            suppress = True
        elif obj.object_kind in ("line3", "plane3") and ref_consumers:
            cls_name = "2_REQUIRED_CONSTRUCTION_DEPENDENCY"
            suppress = False
        elif obj.object_kind in ("segment3", "point3") and (sib_used or ref_consumers):
            cls_name = "3_REQUIRED_VISUAL_CONTEXT"
            suppress = False
        elif op == "op.construct_dihedral_linear_angle" and obj.object_kind == "plane3" and sib_used:
            cls_name = "4_PEDAGOGICALLY_USEFUL_AUXILIARY"
            suppress = False
        elif not dep_consumers and not ref_consumers and not sib_used:
            cls_name = "6_IRRELEVANT_AUXILIARY"
            suppress = True
        else:
            cls_name = "8_UNCERTAIN_PEDAGOGICAL_VALUE"
            suppress = False

        result[oid] = {
            "object_id": oid,
            "object_kind": obj.object_kind,
            "producing_operation_id": op,
            "sibling_segments": sib_seg,
            "sibling_used": sib_used,
            "ref_consumers": ref_consumers,
            "classification": cls_name,
            "suppress_in_presentation": suppress,
        }
    return result


def compute_suppressed_redundant_presentation_ids(proof_graph: ConstructionProofGraph) -> tuple[str, ...]:
    """Return auxiliary IDs safe to suppress from student presentation/render layers without mutating `ProofGraph`.

    Only suppresses co-emitted infinite `line3` duplicates that have ZERO proof/witness/ref consumers AND possess a
    visible sibling `segment3` carrier on the exact same node (never drops visible foot `point3` or perpendicular `segment3`).
    """
    classified = classify_auxiliary_objects(proof_graph)
    return tuple(
        oid
        for oid, info in sorted(classified.items())
        if info["suppress_in_presentation"] and info["classification"] == "5_EQUIVALENT_DUPLICATE"
    )


def project_to_presentation_graph(
    proof_graph: ConstructionProofGraph,
    *,
    reserved_points: Iterable[str] = (),
    problem_text: str = "",
    shared_point_labels_by_coord: dict[tuple[str, ...], str] | None = None,
) -> PresentationStepGraph:
    """Deterministically project a validated `ConstructionProofGraph` into `PresentationStepGraph`.

    Strictly separates internal mathematical verification (`ProofGraph`) from student-facing presentation steps:
    - Filters out internal `VERIFICATION` nodes while attaching verification provenance onto owning steps.
    - Suppresses verified collinear `line3` equivalent-duplicate clutter from visual step outputs while keeping
      `ConstructionProofGraph` unpruned for strict L0-L3 mathematical replay.
    - Decomposes composite operators into ordered pedagogical steps with causal symbol names.
    """
    from app.simulation.geometry import exact as E

    report = validate_construction_graph(proof_graph, require_verified_goal_closure=True, allow_duplicate_geometry=False)
    if not report.valid:
        raise GraphValidationError(
            report.failure_codes[0],
            f"Cannot project unverified ConstructionProofGraph: {report.issues[0]['detail']}",
        )

    aux_classification = classify_auxiliary_objects(proof_graph)
    suppressed_ids = set(compute_suppressed_redundant_presentation_ids(proof_graph))
    display_names = learner_display_names(
        proof_graph,
        reserved_points=reserved_points,
        problem_text=problem_text,
        shared_point_labels_by_coord=shared_point_labels_by_coord,
    )
    constituents = derive_section_constituents(proof_graph, display_names)
    full_names = {**display_names, **constituents["extra_names"]}
    birth_rank, _ = _compute_birth_ranks(proof_graph)
    by_id = proof_graph.node_map()
    ordered_nodes = [by_id[nid] for nid in report.topological_node_order]
    downstream_map: dict[str, list[ConstructionNode]] = {}
    for node in ordered_nodes:
        for dep in node.dependency_ids:
            downstream_map.setdefault(dep, []).append(node)
    verif_evidence_by_target: dict[str, list[dict[str, Any]]] = {}
    for node in ordered_nodes:
        if node.node_type == "VERIFICATION":
            for dep in node.dependency_ids:
                verif_evidence_by_target.setdefault(dep, []).append(
                    {
                        "verification_node_id": node.node_id,
                        "exact_computation_ref": node.exact_computation_ref,
                        "evidence": dict(node.verification_evidence),
                    }
                )

    steps: list[PresentationStep] = []
    node_to_step: dict[str, str] = {}

    given_nodes = [n for n in ordered_nodes if n.node_type == "GIVEN"]
    if given_nodes:
        step_id = "pstep_0"
        given_refs = tuple(n.node_id for n in given_nodes)
        given_objs = tuple(dict.fromkeys(oid for n in given_nodes for oid in n.object_refs))
        for nid in given_refs:
            node_to_step[nid] = step_id
        steps.append(
            PresentationStep(
                step_id=step_id,
                step_index=0,
                construction_graph_refs=given_refs,
                object_ids=given_objs,
                action_type="INIT_GIVEN",
                prerequisite_steps=(),
                visual_emphasis=given_objs[:6],
                camera_target={"focus_object_ids": list(given_objs[:4])},
                explanation_evidence={
                    "source_fact_refs": sorted({r for n in given_nodes for r in n.source_fact_refs}),
                    "verified_by": [n.verification_evidence for n in given_nodes],
                },
                completion_condition={"required_objects_visible": list(given_objs)},
                learner_text="Khởi tạo các đối tượng hình học ban đầu từ giả thiết đã kiểm chứng của đề bài.",
            )
        )

    def _base_evidence(node: ConstructionNode, **extra: Any) -> dict[str, Any]:
        ev = {
            "producing_operation_id": node.producing_operation_id,
            "preconditions": list(node.preconditions),
            "derived_constraints": list(node.derived_constraints),
            "node_verification": dict(node.verification_evidence),
            "attached_verifications": verif_evidence_by_target.get(node.node_id, []),
        }
        ev.update(extra)
        return ev

    for node in ordered_nodes:
        if node.node_type in ("GIVEN", "VERIFICATION"):
            continue
        if node.geometry_context.get("presentation_internal_only"):
            for dep in node.dependency_ids:
                if dep in node_to_step:
                    node_to_step[node.node_id] = node_to_step[dep]
                    break
            continue

        prereq_steps = tuple(dict.fromkeys(node_to_step[d] for d in node.dependency_ids if d in node_to_step))
        raw_out_objs = node.output_objects or node.object_refs
        filtered_out = tuple(oid for oid in raw_out_objs if oid not in suppressed_ids)
        # Safety invariant: only keep suppression if at least one non-suppressed object remains (or node produces none)
        out_objs = filtered_out if (filtered_out or not raw_out_objs) else raw_out_objs
        if node.producing_operation_id in ("op.project_point_to_line", "op.project_point_to_plane") and not any(
            o in proof_graph.objects and proof_graph.objects[o].object_kind == "segment3" for o in out_objs
        ):
            reused_seg = next(
                (s for s in ((node.geometry_context or {}).get("reused_outputs") or {}).values()
                 if s in proof_graph.objects and proof_graph.objects[s].object_kind == "segment3"),
                None,
            )
            if reused_seg:
                # The foot segment was drawn earlier; its carrier line runs through it and past both ends: present the
                # segment only. (A segment created by this node keeps the line, which the adapter retires in-step.)
                out_objs = tuple(dict.fromkeys(
                    reused_seg if proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "line3" else o
                    for o in out_objs
                ))
        any_aux = any(
            (oid in proof_graph.objects and proof_graph.objects[oid].origin == "AUXILIARY_CONSTRUCTION")
            for oid in out_objs
        )
        if node.node_type == "GOAL":
            action_type: PresentationActionType = "MEASURE_GOAL"
        elif node.node_type == "DERIVED_RELATION":
            action_type = "ESTABLISH_RELATION"
        elif any_aux:
            action_type = "CONSTRUCT_AUXILIARY"
        else:
            action_type = "CONSTRUCT_DERIVED"

        # Composite decomposition 1: Section (`edge_intersections` -> `face_traces` -> `polygon_close`)
        if node.producing_operation_id == "op.polyhedron_plane_section" and out_objs:
            sec_oid = out_objs[0]
            s_info = constituents["by_section"].get(sec_oid)
            if s_info is not None:
                cut_pl_id = (node.geometry_context or {}).get("inputs", {}).get("plane") or (
                    node.input_object_ids[1] if len(node.input_object_ids) > 1 else ""
                )
                cut_pl_sym = _obj_sym(cut_pl_id, full_names)

                # Phase 1: Edge/vertex intersection points
                s1_idx = len(steps)
                s1_id = f"pstep_{s1_idx}"
                new_pts = tuple(s_info["new_point_ids"])
                all_pts = tuple(s_info["all_point_ids"])
                new_pt_desc = ", ".join(_obj_sym(pid, full_names) for pid in new_pts)
                all_pt_desc = ", ".join(_obj_sym(pid, full_names) for pid in all_pts)
                if new_pts:
                    edge_notes = [
                        spec["edge_label"] and f"{spec['label']} ∈ {spec['edge_label']}" or spec["label"]
                        for spec in s_info["point_specs"]
                    ]
                    t1 = _normalize_vi_math_prose(
                        f"Tìm các giao điểm mới {', '.join(edge_notes)} trên cạnh của khối đa diện với mặt phẳng {cut_pl_sym} để có đủ các đỉnh {all_pt_desc}."
                    )
                else:
                    t1 = _normalize_vi_math_prose(
                        f"Xác định các giao điểm thuộc cạnh khối đa diện gồm {all_pt_desc} cùng nằm trong mặt phẳng cắt {cut_pl_sym}."
                    )
                steps.append(
                    PresentationStep(
                        step_id=s1_id,
                        step_index=s1_idx,
                        construction_graph_refs=(node.node_id,),
                        object_ids=new_pts,
                        action_type="CONSTRUCT_DERIVED",
                        prerequisite_steps=prereq_steps,
                        visual_emphasis=all_pts or (cut_pl_id,),
                        camera_target={"focus_object_ids": list(all_pts or out_objs)},
                        explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="edge_intersections"),
                        completion_condition={"required_objects_visible": list(all_pts)},
                        learner_text=t1,
                    )
                )

                # Phase 2: Face-by-face intersection traces
                s2_idx = len(steps)
                s2_id = f"pstep_{s2_idx}"
                new_segs = tuple(s_info["new_segment_ids"])
                all_segs = tuple(s_info["all_segment_ids"])
                seg_syms = ", ".join(_obj_sym(sid, full_names) for sid in all_segs)
                face_list = ", ".join(s_info["face_labels"])
                if face_list and seg_syms:
                    t2 = _normalize_vi_math_prose(
                        f"Trên các mặt bị cắt {face_list}, nối các đoạn giao tuyến {seg_syms}."
                    )
                elif seg_syms:
                    t2 = _normalize_vi_math_prose(
                        f"Nối lần lượt các đoạn giao tuyến {seg_syms} trên từng mặt của khối đa diện."
                    )
                else:
                    t2 = _normalize_vi_math_prose(f"Liên kết các đoạn giao tuyến nối {all_pt_desc} trên các mặt bị cắt.")
                steps.append(
                    PresentationStep(
                        step_id=s2_id,
                        step_index=s2_idx,
                        construction_graph_refs=(node.node_id,),
                        object_ids=new_segs,
                        action_type="CONSTRUCT_DERIVED",
                        prerequisite_steps=(s1_id,),
                        visual_emphasis=all_segs or all_pts,
                        camera_target={"focus_object_ids": list(all_segs or all_pts or out_objs)},
                        explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="face_traces"),
                        completion_condition={"required_objects_visible": list(all_segs or all_pts)},
                        learner_text=t2,
                    )
                )

                # Phase 3: Closed polygon surface
                s3_idx = len(steps)
                s3_id = f"pstep_{s3_idx}"
                poly_sym = s_info["polygon_label"]
                t3 = _normalize_vi_math_prose(
                    f"Hoàn thiện thiết diện {poly_sym}."
                )
                steps.append(
                    PresentationStep(
                        step_id=s3_id,
                        step_index=s3_idx,
                        construction_graph_refs=(node.node_id,),
                        object_ids=out_objs,
                        action_type="CONSTRUCT_DERIVED",
                        prerequisite_steps=(s2_id,),
                        visual_emphasis=out_objs,
                        camera_target={"focus_object_ids": list(out_objs)},
                        explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="polygon_close"),
                        completion_condition={"required_objects_visible": list(out_objs)},
                        learner_text=t3,
                    )
                )
                node_to_step[node.node_id] = s3_id
                continue

        # Composite decomposition 2: Circumscribed sphere (`equidistant_check` -> `sphere_construct`)
        if node.producing_operation_id == "op.circumscribed_sphere_polyhedron" and out_objs:
            ctx_in = (node.geometry_context or {}).get("inputs") or {}
            center_id = ctx_in.get("center") or (node.input_object_ids[-1] if node.input_object_ids else "")
            solid_id = ctx_in.get("solid") or "solid_main"
            axis_id = ctx_in.get("axis") or ""
            bis_id = ctx_in.get("bisector_plane") or ""
            center_sym = _obj_sym(center_id, full_names)
            sph_sym = _obj_sym(out_objs[0], full_names)

            solid_obj = proof_graph.objects.get(solid_id)
            raw_v_ids = list((solid_obj.metadata.get("vertex_ids") or ()) if solid_obj else ())
            if solid_obj is not None and hasattr(solid_obj.exact_value, "vertices"):
                given_pts_map = {
                    oid: o for oid, o in proof_graph.objects.items()
                    if o.object_kind == "point3" and hasattr(o.exact_value, "x")
                }
                v_ids = polyhedron_vertex_ids(
                    solid_obj.exact_value, given_pts_map, fallback_ids=raw_v_ids
                )
            else:
                v_ids = raw_v_ids
            if not v_ids:
                v_ids = [oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "point3" and o.origin == "GIVEN_OBJECT"][:6]
            v_desc = ", ".join(_obj_sym(vid, full_names) for vid in v_ids) if v_ids else "tất cả đỉnh"
            eq_terms = " = ".join(f"{center_sym}{_obj_sym(vid, full_names)}" for vid in v_ids[:5])
            if len(v_ids) > 5:
                eq_terms += " = …"

            # One step: the centre's equidistance is the reasoning OF this step (its explanation), not a step that adds
            # nothing to the figure.
            mid_id = ctx_in.get("midpoint") or ""
            if axis_id and bis_id:
                eq_basis = (
                    f"{center_sym} thuộc trục {_obj_sym(axis_id, full_names)} nên cách đều các đỉnh đáy; "
                    f"{center_sym} thuộc mặt phẳng trung trực {_obj_sym(bis_id, full_names)} nên cách đều hai đầu mút cạnh bên."
                )
            elif axis_id and mid_id and mid_id == center_id:
                ea_s = _obj_sym(ctx_in.get("edge_a") or "", full_names)
                eb_s = _obj_sym(ctx_in.get("edge_b") or "", full_names)
                eq_basis = (
                    f"Trung điểm {center_sym} của {ea_s}{eb_s} nằm trên trục {_obj_sym(axis_id, full_names)} nên cách đều các đỉnh đáy, "
                    f"đồng thời cách đều {ea_s} và {eb_s}."
                )
            else:
                eq_basis = ""
            eq_line = f"{eq_terms} = R." if eq_terms else ""
            s2_idx = len(steps)
            s2_id = f"pstep_{s2_idx}"
            t2 = _normalize_vi_math_prose(f"Dựng mặt cầu ngoại tiếp {sph_sym} tâm {center_sym}.")
            steps.append(
                PresentationStep(
                    step_id=s2_id,
                    step_index=s2_idx,
                    construction_graph_refs=(node.node_id,),
                    object_ids=out_objs,
                    action_type=action_type,
                    prerequisite_steps=prereq_steps,
                    visual_emphasis=out_objs,
                    camera_target={"focus_object_ids": list(out_objs)},
                    explanation_evidence=_base_evidence(
                        node,
                        composite_parent=node.node_id,
                        composite_phase="sphere_construct",
                        equidistance_terms=eq_line,
                        equidistance_basis=_normalize_vi_math_prose(eq_basis) if eq_basis else "",
                        vertex_description=v_desc,
                    ),
                    completion_condition={"required_objects_visible": list(out_objs)},
                    learner_text=t2,
                )
            )
            node_to_step[node.node_id] = s2_id
            continue

        # Composite decomposition 3: Skew common perpendicular (`common_perp_feet` -> `common_perp_segment`)
        if node.producing_operation_id == "op.common_perpendicular_skew_lines" and out_objs:
            ctx_in = (node.geometry_context or {}).get("inputs") or {}
            canon_out = (node.geometry_context or {}).get("canonical_outputs") or {}
            l1_id = ctx_in.get("line1") or (node.input_object_ids[0] if len(node.input_object_ids) > 0 else "")
            l2_id = ctx_in.get("line2") or (node.input_object_ids[1] if len(node.input_object_ids) > 1 else "")

            def _resolve_canon_oid(slot: str, okind: str) -> str:
                ck = canon_out.get(slot)
                if ck:
                    for oid in out_objs:
                        o = proof_graph.objects.get(oid)
                        if o and o.object_kind == okind and o.canonical_geom_key == ck:
                            return oid
                    for oid, o in sorted(proof_graph.objects.items()):
                        if o.object_kind == okind and o.canonical_geom_key == ck:
                            return oid
                return ""

            f1_id = _resolve_canon_oid("foot1", "point3")
            f2_id = _resolve_canon_oid("foot2", "point3")
            new_foot_pts = tuple(
                o for o in out_objs
                if proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "point3"
            )
            seg_id = _resolve_canon_oid("segment", "segment3") or next(
                (o for o in out_objs if proof_graph.objects.get(o) and proof_graph.objects[o].object_kind == "segment3"),
                "",
            )
            seg_and_line_objs = tuple(o for o in out_objs if o not in new_foot_pts)
            l1_sym = _obj_sym(l1_id, full_names)
            l2_sym = _obj_sym(l2_id, full_names)
            f1_sym = _obj_sym(f1_id, full_names) if f1_id else ""
            f2_sym = _obj_sym(f2_id, full_names) if f2_id else ""
            seg_sym = _obj_sym(seg_id, full_names) if seg_id else (
                f"{f1_sym}{f2_sym}" if f1_sym and f2_sym else _obj_sym(seg_and_line_objs[0], full_names) if seg_and_line_objs else ""
            )
            hi_lines = tuple(x for x in (l1_id, l2_id) if x and x in proof_graph.objects)

            s1_idx = len(steps)
            s1_id = f"pstep_{s1_idx}"
            t1 = _normalize_vi_math_prose(
                f"Xác định hai đường thẳng chéo nhau {l1_sym} và {l2_sym} làm cơ sở dựng đoạn vuông góc chung."
            )
            steps.append(
                PresentationStep(
                    step_id=s1_id,
                    step_index=s1_idx,
                    construction_graph_refs=(node.node_id,),
                    object_ids=(),
                    action_type="ESTABLISH_RELATION",
                    prerequisite_steps=prereq_steps,
                    visual_emphasis=hi_lines,
                    camera_target={"focus_object_ids": list(hi_lines)},
                    explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="skew_check"),
                    completion_condition={"required_objects_visible": list(hi_lines)},
                    learner_text=t1,
                )
            )

            s2_idx = len(steps)
            s2_id = f"pstep_{s2_idx}"
            if f1_id and f2_id:
                f1_reused = f1_id not in new_foot_pts
                f2_reused = f2_id not in new_foot_pts
                if f1_reused and f2_reused:
                    t2 = ""  # both feet already drawn: the segment step alone identifies the common perpendicular
                elif f1_reused or f2_reused:
                    r_sym = f1_sym if f1_reused else f2_sym
                    n_sym, n_ln = (f2_sym, l2_sym) if f1_reused else (f1_sym, l1_sym)
                    t2 = _normalize_vi_math_prose(f"Từ {r_sym} xác định chân vuông góc chung {n_sym} trên {n_ln}.")
                else:
                    t2 = _normalize_vi_math_prose(
                        f"Xác định hai chân {f1_sym} ∈ {l1_sym}, {f2_sym} ∈ {l2_sym} của đường vuông góc chung."
                    )
            else:
                t2 = _normalize_vi_math_prose(
                    f"Xác định hai chân đường vuông góc chung thuộc hai đường chéo nhau {l1_sym} và {l2_sym}."
                )
            foot_hi = tuple(dict.fromkeys([*new_foot_pts, *(x for x in (f1_id, f2_id) if x), *hi_lines]))
            perp_rel = f"{seg_sym} ⊥ {l1_sym} và {seg_sym} ⊥ {l2_sym}." if seg_sym else ""
            if not t2:
                s2_id = s1_id
            else:
                steps.append(
                    PresentationStep(
                        step_id=s2_id,
                        step_index=s2_idx,
                        construction_graph_refs=(node.node_id,),
                        object_ids=new_foot_pts,
                        action_type="CONSTRUCT_AUXILIARY" if new_foot_pts else "ESTABLISH_RELATION",
                        prerequisite_steps=(s1_id,),
                        visual_emphasis=foot_hi,
                        camera_target={"focus_object_ids": list(foot_hi)},
                        explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="common_perp_feet", perpendicular_relation=perp_rel),
                        completion_condition={"required_objects_visible": list(foot_hi)},
                        learner_text=t2,
                    )
                )

            s3_idx = len(steps)
            s3_id = f"pstep_{s3_idx}"
            t3 = _normalize_vi_math_prose(
                f"Xác định đoạn vuông góc chung {seg_sym} của {l1_sym} và {l2_sym}."
                if s2_id == s1_id
                else f"Nối đoạn vuông góc chung {seg_sym}."
            )
            steps.append(
                PresentationStep(
                    step_id=s3_id,
                    step_index=s3_idx,
                    construction_graph_refs=(node.node_id,),
                    object_ids=seg_and_line_objs,
                    action_type="CONSTRUCT_AUXILIARY" if (any_aux and seg_and_line_objs) else ("CONSTRUCT_DERIVED" if seg_and_line_objs else "ESTABLISH_RELATION"),
                    prerequisite_steps=(s2_id,),
                    visual_emphasis=seg_and_line_objs or foot_hi,
                    camera_target={"focus_object_ids": list(seg_and_line_objs or foot_hi)},
                    explanation_evidence=_base_evidence(
                        node,
                        composite_parent=node.node_id,
                        composite_phase="common_perp_segment",
                        perpendicular_relation=perp_rel,
                        identify_text=_normalize_vi_math_prose(f"Xác định đoạn vuông góc chung {seg_sym} của {l1_sym} và {l2_sym}."),
                    ),
                    completion_condition={"required_objects_visible": list(seg_and_line_objs or foot_hi)},
                    learner_text=t3,
                )
            )
            node_to_step[node.node_id] = s3_id
            continue

        # Composite decomposition 4: Line-to-plane projection (`line_projection_anchors` -> `line_projection_construct`)
        if node.producing_operation_id == "op.project_line_to_plane" and out_objs:
            ctx_in = (node.geometry_context or {}).get("inputs") or {}
            ln_id = ctx_in.get("line") or (node.input_object_ids[0] if len(node.input_object_ids) > 0 else "")
            pl_id = ctx_in.get("plane") or (node.input_object_ids[1] if len(node.input_object_ids) > 1 else "")
            ln_obj = proof_graph.objects.get(ln_id)
            pl_obj = proof_graph.objects.get(pl_id)
            zero_v = E.Point3.of(0, 0, 0)
            max_r_node = max((birth_rank.get(oid, 0) for oid in out_objs), default=10**6)
            on_ln_pts = [
                oid for oid, o in sorted(proof_graph.objects.items())
                if o.object_kind == "point3"
                and isinstance(o.exact_value, E.Vec3)
                and ln_obj is not None
                and isinstance(ln_obj.exact_value, E.Line3)
                and birth_rank.get(oid, 0) < max_r_node
                and (o.exact_value - ln_obj.exact_value.point).cross(ln_obj.exact_value.direction) == zero_v
            ]
            reused_in_pl = [
                oid for oid in on_ln_pts
                if pl_obj is not None and isinstance(pl_obj.exact_value, E.Plane3) and pl_obj.exact_value.signed_eval(proof_graph.objects[oid].exact_value) == 0
            ]
            ln_fn = _friendly_obj_name(ln_id, full_names)
            pl_sym = _obj_sym(pl_id, full_names)
            out_sym = _obj_sym(out_objs[0], full_names)

            s1_idx = len(steps)
            s1_id = f"pstep_{s1_idx}"
            if reused_in_pl:
                r_pt_sym = _obj_sym(reused_in_pl[0], full_names)
                t1 = _normalize_vi_math_prose(
                    f"{r_pt_sym} ∈ {pl_sym} nên giữ nguyên làm hình chiếu; chiếu thêm một điểm khác của {ln_fn} xuống {pl_sym}."
                )
            elif on_ln_pts:
                pt_desc = ", ".join(_obj_sym(pid, full_names) for pid in on_ln_pts[:2])
                t1 = _normalize_vi_math_prose(
                    f"Chọn các điểm tựa {pt_desc} trên {ln_fn} và xét hình chiếu vuông góc theo phương pháp tuyến xuống mặt phẳng {pl_sym}."
                )
            else:
                t1 = _normalize_vi_math_prose(
                    f"Xác định hai điểm tựa phân biệt trên {ln_fn} và chiếu vuông góc theo phương pháp tuyến xuống mặt phẳng {pl_sym}."
                )
            hi_in = tuple(dict.fromkeys([*(x for x in (ln_id, pl_id) if x and x in proof_graph.objects), *on_ln_pts[:2]]))
            steps.append(
                PresentationStep(
                    step_id=s1_id,
                    step_index=s1_idx,
                    construction_graph_refs=(node.node_id,),
                    object_ids=(),
                    action_type="ESTABLISH_RELATION",
                    prerequisite_steps=prereq_steps,
                    visual_emphasis=hi_in,
                    camera_target={"focus_object_ids": list(hi_in)},
                    explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="line_projection_anchors"),
                    completion_condition={"required_objects_visible": list(hi_in)},
                    learner_text=t1,
                )
            )

            s2_idx = len(steps)
            s2_id = f"pstep_{s2_idx}"
            t2 = _normalize_vi_math_prose(
                f"Hình chiếu vuông góc của {ln_fn} lên {pl_sym} là {out_sym}."
            )
            steps.append(
                PresentationStep(
                    step_id=s2_id,
                    step_index=s2_idx,
                    construction_graph_refs=(node.node_id,),
                    object_ids=out_objs,
                    action_type=action_type,
                    prerequisite_steps=(s1_id,),
                    visual_emphasis=out_objs,
                    camera_target={"focus_object_ids": list(out_objs)},
                    explanation_evidence=_base_evidence(node, composite_parent=node.node_id, composite_phase="line_projection_construct"),
                    completion_condition={"required_objects_visible": list(out_objs)},
                    learner_text=t2,
                )
            )
            node_to_step[node.node_id] = s2_id
            continue

        step_idx = len(steps)
        step_id = f"pstep_{step_idx}"
        node_to_step[node.node_id] = step_id
        prereq_clean = tuple(d for d in prereq_steps if d != step_id)
        max_rank = max((birth_rank.get(oid, 0) for oid in out_objs), default=10**6)
        allowed_here = {oid for oid, rk in birth_rank.items() if rk <= max_rank} | set(out_objs)
        learner_text = _finalize_step_sentence(
            _friendly_learner_text(node, out_objs, full_names, proof_graph=proof_graph, allowed_ids=allowed_here)
        )
        steps.append(
            PresentationStep(
                step_id=step_id,
                step_index=step_idx,
                construction_graph_refs=(node.node_id,),
                object_ids=out_objs,
                action_type=action_type,
                prerequisite_steps=prereq_clean,
                visual_emphasis=out_objs,
                camera_target={"focus_object_ids": list(out_objs)},
                explanation_evidence=_base_evidence(node),
                completion_condition={"required_objects_visible": list(out_objs)},
                learner_text=learner_text,
            )
        )

    aux_summary: dict[str, int] = {}
    for info in aux_classification.values():
        k = info["classification"]
        aux_summary[k] = aux_summary.get(k, 0) + 1
    dep_layers = {
        "mathematical_proof_graph": {
            "node_count": len(proof_graph.nodes),
            "construction_or_relation_nodes": sum(1 for n in proof_graph.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")),
            "verification_nodes": sum(1 for n in proof_graph.nodes if n.node_type == "VERIFICATION"),
            "object_count": len(proof_graph.objects),
        },
        "construction_dependency_graph": {
            "auxiliary_object_count": len(aux_classification),
            "auxiliary_classification_counts": aux_summary,
        },
        "presentation_dependency_graph": {
            "step_count": len(steps),
            "suppressed_redundant_auxiliary_count": len(suppressed_ids),
            "materialized_step_object_count": sum(len(s.object_ids) for s in steps if s.action_type != "INIT_GIVEN"),
        },
    }

    return PresentationStepGraph(
        graph_id=f"pres_{proof_graph.graph_id}",
        source_proof_graph_id=proof_graph.graph_id,
        steps=tuple(steps),
        suppressed_redundant_auxiliary_ids=tuple(sorted(suppressed_ids)),
        dependency_layers=dep_layers,
    )


def canonical_json_dumps(payload: Any) -> str:
    return json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False).replace("\r\n", "\n") + "\n"


def serialize_proof_graph(graph: ConstructionProofGraph) -> str:
    return canonical_json_dumps(graph.to_dict())


def serialize_presentation_graph(graph: PresentationStepGraph) -> str:
    return canonical_json_dumps(graph.to_dict())


def graph_sha256(graph: ConstructionProofGraph) -> str:
    return hashlib.sha256(serialize_proof_graph(graph).encode("utf-8")).hexdigest()


def presentation_sha256(graph: PresentationStepGraph) -> str:
    return hashlib.sha256(serialize_presentation_graph(graph).encode("utf-8")).hexdigest()


def simplify_proof_graph_preserving_dependencies(
    graph: ConstructionProofGraph,
) -> tuple[ConstructionProofGraph, dict[str, Any]]:
    """Deterministically prune unused non-goal nodes while preserving every goal dependency & DAG validity."""
    before_nodes = len(graph.nodes)
    unused_ids = find_unused_nodes(graph)
    dup_groups = detect_duplicate_constructions(graph)
    pruned = prune_to_goal_closure(graph)
    report_after = validate_construction_graph(pruned)
    after_nodes = len(pruned.nodes)
    kept_ids = {n.node_id for n in pruned.nodes}
    removed_ids = tuple(n.node_id for n in graph.nodes if n.node_id not in kept_ids)
    # Fail-safe fallback: never emit an invalid pruned graph
    if not report_after.valid:
        report_orig = validate_construction_graph(graph)
        return graph, {
            "simplified": False,
            "before_nodes": before_nodes,
            "after_nodes": before_nodes,
            "removed_node_ids": (),
            "unused_detected": unused_ids,
            "duplicate_groups": dup_groups,
            "valid_after": report_orig.valid,
            "fallback_reason": "pruned_validation_failed",
        }
    return pruned, {
        "simplified": after_nodes < before_nodes,
        "before_nodes": before_nodes,
        "after_nodes": after_nodes,
        "removed_node_ids": removed_ids,
        "unused_detected": unused_ids,
        "duplicate_groups": dup_groups,
        "valid_after": True,
        "fallback_reason": None,
    }


def extract_proof_graph_explainability(graph: ConstructionProofGraph) -> dict[str, Any]:
    """Extract structured, deterministic explainability metadata strictly from verified graph nodes."""
    node_map = graph.node_map()
    goal_nodes = [n for n in graph.nodes if n.node_type == "GOAL"]
    const_nodes = [n for n in graph.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")]
    given_nodes = [n for n in graph.nodes if n.node_type == "GIVEN"]

    # Compute exact topological longest path depth in verified DAG
    depths: dict[str, int] = {}
    for nid in topological_order_safe(graph):
        nd = node_map.get(nid)
        if nd is None:
            continue
        par_depths = [depths[d] for d in nd.dependency_ids if d in depths]
        depths[nid] = (max(par_depths) + 1) if par_depths else 0

    ops_seq = [str(n.producing_operation_id) for n in const_nodes if n.producing_operation_id]
    grounded_count = sum(1 for n in given_nodes if n.source_fact_refs)
    unused_ids = find_unused_nodes(graph)
    return {
        "schema_version": "proof-explainability/1",
        "graph_id": graph.graph_id,
        "given_node_count": len(given_nodes),
        "source_fact_grounded_given_count": grounded_count,
        "construction_node_count": len(const_nodes),
        "goal_node_count": len(goal_nodes),
        "essential_max_depth": max(depths.values()) if depths else 0,
        "operator_sequence": ops_seq,
        "unused_node_ids": list(unused_ids),
        "goal_answers": [
            {
                "goal_kind": (n.geometry_context or {}).get("goal_kind"),
                "answer": (n.geometry_context or {}).get("answer"),
                "supporting_deps": list(n.dependency_ids),
            }
            for n in goal_nodes
        ],
    }
