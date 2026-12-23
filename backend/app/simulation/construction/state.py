# -*- coding: utf-8 -*-
"""Search state representation and certified premise-only initial frame loader."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from fractions import Fraction
from types import MappingProxyType
from typing import Any, Mapping

from app.simulation.geometry import curved as CV
from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import radical as R
from app.simulation.geometry import section as S
from app.simulation.geometry_functions import (
    certificates,
    engine,
    planner,
    typed_fact_next_bridge as tfnb,
)

from .graph import (
    ConstructionNode,
    ConstructionProofGraph,
    polyhedron_vertex_ids,
    prune_to_goal_closure,
)
from .objects import (
    ConstructionObject,
    CurvedSolidWitness,
    SphereWitness,
    _fmt_frac,
    _json_safe,
    canonical_curved_solid_key,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
    canonical_polygon_key,
    canonical_segment_key,
    canonical_sphere_key,
    vec3_to_rational_list,
)
from .operators import GoalSpec, execute_operator



@dataclass(frozen=True)
class PendingConstruction:
    """Explicitly stated premise/derived construction requirement left for dynamic planner composition."""

    req_id: str
    operator_id: str
    output_label: str
    input_refs: dict[str, Any]
    params: dict[str, Any] = field(default_factory=dict)
    source_fact_ref: str = ""
    description: str = ""


@dataclass(frozen=True)
class InitialGeometryFrame:
    """Certified base solid coordinates + Gram metric extracted strictly from premises (zero goal input)."""

    case_id: str
    problem_text: str
    length_unit: str
    chart_metric: M.Metric
    chart_metric_strs: tuple[tuple[str, ...], ...]
    points: dict[str, E.Point3]
    lines: dict[str, E.Line3]
    segments: dict[str, E.Segment3]
    planes: dict[str, E.Plane3]
    polyhedron: S.Polyhedron | None
    given_relations: tuple[tuple[str, tuple[str, ...], bool], ...]
    source_fact_refs: dict[str, tuple[str, ...]]
    pending_constructions: tuple[PendingConstruction, ...]
    error_code: str | None = None
    error_detail: str | None = None
    spheres: Mapping[str, SphereWitness] = field(default_factory=dict)
    curved_solids: Mapping[str, CurvedSolidWitness] = field(default_factory=dict)


def stated_objects(frame: InitialGeometryFrame) -> dict[str, Any]:
    """The objects of the frame and those the statement defines from them (midpoint, centroid, intersection …), exact."""
    objs: dict[str, Any] = {**frame.points, **frame.lines, **frame.segments, **frame.planes}
    for item in frame.pending_constructions:
        try:  # an input may be one object or a list of them; one not stated here leaves the object undefined
            args = {k: [objs[r] for r in v] if isinstance(v, (list, tuple)) else objs[v] for k, v in item.input_refs.items()}
            out = execute_operator(item.operator_id, args, dict(item.params), frame.chart_metric)
        except Exception:
            continue
        outs = out.get("outputs") or {}
        if len(outs) == 1:
            objs[item.output_label] = next(iter(outs.values()))
    return objs


@dataclass(frozen=True)
class PlannerSearchState:
    """Immutable search frontier state inside `dynamic-construction-planner/2`."""

    objects: Mapping[str, ConstructionObject]
    nodes: tuple[ConstructionNode, ...]
    relations: frozenset[tuple[str, tuple[str, ...]]]
    key_to_ids: Mapping[str, tuple[str, ...]]
    pending: tuple[PendingConstruction, ...]
    cost: float
    depth: int
    aux_count: int
    lineage: tuple[str, ...]
    last_node_by_object: Mapping[str, str]
    relation_node_ids: Mapping[tuple[str, tuple[str, ...]], str]
    label_aliases: Mapping[str, str] = field(default_factory=lambda: MappingProxyType({}))
    _sig_cache: str | None = field(default=None, init=False, repr=False, compare=False, hash=False)

    def __post_init__(self) -> None:
        for attr in ("objects", "key_to_ids", "last_node_by_object", "relation_node_ids", "label_aliases"):
            val = getattr(self, attr)
            if not isinstance(val, MappingProxyType):
                object.__setattr__(self, attr, MappingProxyType(dict(val)))

    def resolve_alias(self, oid: str) -> str:
        cur = oid
        for _ in range(4):
            nxt = self.label_aliases.get(cur)
            if not nxt or nxt == cur:
                break
            cur = nxt
        return cur

    def _compute_canonical_state_signature(self) -> str:
        geom_keys = sorted(
            f"{obj.object_kind}:{obj.canonical_geom_key}"
            for obj in self.objects.values()
            if obj.object_kind not in ("relation", "quantity")
        )
        rel_keys = sorted(f"{r[0]}({'|'.join(r[1])})" for r in self.relations)
        pend_keys = sorted(f"{p.operator_id}:{p.output_label}" for p in self.pending)
        alias_keys = sorted(f"{k}={v}" for k, v in self.label_aliases.items())
        raw = "||".join([
            "O:" + ",".join(geom_keys),
            "R:" + ",".join(rel_keys),
            "P:" + ",".join(pend_keys),
            "A:" + ",".join(alias_keys),
        ])
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    def recompute_state_signature(self) -> str:
        """Compute canonical signature from current contents without reading `_sig_cache`."""
        return self._compute_canonical_state_signature()

    def canonical_state_signature(self) -> str:
        """Order-independent canonical state key for permutation deduplication + alias soundness."""
        if self._sig_cache is not None:
            return self._sig_cache
        sig = self._compute_canonical_state_signature()
        object.__setattr__(self, "_sig_cache", sig)
        return sig


def _extract_solid_polyhedron(
    solid_spec: dict[str, Any],
    points: dict[str, E.Point3],
) -> tuple[S.Polyhedron | None, list[tuple[str, str]], list[tuple[str, list[str]]]]:
    """Build exact `Polyhedron`, edge pairs, and face vertex-label tuples from solid spec."""
    solid_type = solid_spec.get("solid_type") or "pyramid"
    edges: list[tuple[str, str]] = []
    faces_labels: list[tuple[str, list[str]]] = []
    if solid_type == "pyramid":
        apex = solid_spec.get("apex")
        base = list(solid_spec.get("base_vertices") or ())
        if not apex or len(base) < 3:
            return None, [], []
        all_labels = [apex, *base]
        if not all(lbl in points for lbl in all_labels):
            return None, [], []
        idx = {lbl: i for i, lbl in enumerate(all_labels)}
        faces_idx = [tuple(idx[v] for v in base)]
        faces_labels.append(("day_" + "".join(base), base))
        for i in range(len(base)):
            u, v = base[i], base[(i + 1) % len(base)]
            edges.append((u, v))
            edges.append((apex, base[i]))
            faces_idx.append((idx[apex], idx[u], idx[v]))
            faces_labels.append((f"mat_{apex}{u}{v}", [apex, u, v]))
        poly = S.Polyhedron(vertices=tuple(points[l] for l in all_labels), faces=tuple(faces_idx))
        return poly, edges, faces_labels
    base = list(solid_spec.get("base_vertices") or ())
    top = list(solid_spec.get("top_vertices") or ())
    if len(base) < 3 or len(base) != len(top):
        return None, [], []
    all_labels = [*base, *top]
    if not all(lbl in points for lbl in all_labels):
        return None, [], []
    idx = {lbl: i for i, lbl in enumerate(all_labels)}
    faces_idx = [tuple(idx[v] for v in base), tuple(idx[v] for v in top)]
    faces_labels.append(("day_" + "".join(base), base))
    faces_labels.append(("day_" + "".join(top), top))
    n = len(base)
    for i in range(n):
        u0, v0 = base[i], base[(i + 1) % n]
        u1, v1 = top[i], top[(i + 1) % n]
        edges.extend([(u0, v0), (u1, v1), (u0, u1)])
        faces_idx.append((idx[u0], idx[v0], idx[v1], idx[u1]))
        faces_labels.append((f"mat_{u0}{v0}{v1}{u1}", [u0, v0, v1, u1]))
    poly = S.Polyhedron(vertices=tuple(points[l] for l in all_labels), faces=tuple(faces_idx))
    return poly, edges, faces_labels


def _check_explicit_edge_contradictions(
    premises: list[dict[str, Any]],
    points: dict[str, E.Point3],
    chart_metric: M.Metric,
) -> tuple[str, str] | None:
    """Verify no given triangle-inequality / equal-length / non-positive contradictions slip past layout."""
    length_by_pair: dict[tuple[str, str], Fraction] = {}
    uf_parent: dict[tuple[str, str], tuple[str, str]] = {}

    def _pair(u: Any, v: Any) -> tuple[str, str]:
        a, b = str(u), str(v)
        return (a, b) if a <= b else (b, a)

    def _find(x: tuple[str, str]) -> tuple[str, str]:
        uf_parent.setdefault(x, x)
        while uf_parent[x] != x:
            uf_parent[x] = uf_parent[uf_parent[x]]
            x = uf_parent[x]
        return x

    def _union(a: tuple[str, str], b: tuple[str, str]) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            uf_parent[rb] = ra

    for p in premises:
        kind = p.get("kind")
        if kind == "length" and p.get("measure") in ("segment", None, "height"):
            pts = p.get("points") or []
            val_s = str(p.get("value") or "").strip()
            if val_s in ("a", "1"):
                num_val = Fraction(1)
            else:
                m_num = re.fullmatch(r"([0-9]+(?:/[0-9]+)?)\*?a?", val_s.replace(" ", ""))
                if not m_num:
                    continue
                num_val = Fraction(m_num.group(1))
            if num_val <= 0:
                return ("NON_POSITIVE_DIMENSION", f"Premise {p.get('id')} specifies non-positive length {val_s!r}.")
            if len(pts) == 2:
                pair = _pair(pts[0], pts[1])
                if pair in length_by_pair and length_by_pair[pair] != num_val:
                    return ("CONTRADICTORY_CONSTRAINTS", f"Conflicting lengths on {pair}: {length_by_pair[pair]} vs {num_val}.")
                length_by_pair[pair] = num_val
        elif kind == "equal_lengths":
            pa = p.get("points_a") or []
            pb = p.get("points_b") or []
            if len(pa) == 2 and len(pb) == 2:
                _union(_pair(pa[0], pa[1]), _pair(pb[0], pb[1]))
        elif kind == "polygon_shape":
            pts = p.get("points") or []
            shape = str(p.get("shape") or "").strip().lower()
            if len(pts) >= 3 and shape in ("equilateral", "square", "rhombus", "regular"):
                edges_poly = [_pair(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts))]
                for ep in edges_poly[1:]:
                    _union(edges_poly[0], ep)
            elif len(pts) == 4 and shape == "rectangle":
                _union(_pair(pts[0], pts[1]), _pair(pts[2], pts[3]))
                _union(_pair(pts[1], pts[2]), _pair(pts[3], pts[0]))

    class_lengths: dict[tuple[str, str], tuple[tuple[str, str], Fraction]] = {}
    for pair, val in sorted(length_by_pair.items()):
        root = _find(pair)
        prev = class_lengths.get(root)
        if prev is not None and prev[1] != val:
            return (
                "CONTRADICTORY_CONSTRAINTS",
                f"Equal-length pairs {prev[0]} and {pair} have conflicting lengths ({prev[1]} vs {val}).",
            )
        if prev is None:
            class_lengths[root] = (pair, val)

    verts = sorted({x for pair in length_by_pair for x in pair})
    for i in range(len(verts)):
        for j in range(i + 1, len(verts)):
            for k in range(j + 1, len(verts)):
                a, b, c = verts[i], verts[j], verts[k]
                p1, p2, p3 = _pair(a, b), _pair(b, c), _pair(a, c)
                if p1 in length_by_pair and p2 in length_by_pair and p3 in length_by_pair:
                    l1, l2, l3 = length_by_pair[p1], length_by_pair[p2], length_by_pair[p3]
                    if l1 + l2 <= l3 or l1 + l3 <= l2 or l2 + l3 <= l1:
                        return (
                            "CONTRADICTORY_CONSTRAINTS",
                            f"Triangle ({a},{b},{c}) violates triangle inequality: lengths ({l1}, {l2}, {l3}).",
                        )
    with M.using(chart_metric):
        for (u, v), _ in length_by_pair.items():
            if u in points and v in points and points[u] == points[v]:
                return ("DEGENERATE_COINCIDENT_POINTS", f"Vertices {u!r} and {v!r} coincide despite length premise.")
    return None


def _build_curved_initial_frame(
    *,
    case_id: str,
    problem_text: str,
    solid_spec: dict[str, Any],
    pending: tuple[PendingConstruction, ...],
    length_unit: str,
) -> InitialGeometryFrame:
    """Build certified exact Euclidean InitialGeometryFrame for a named cylinder, cone, or sphere."""
    chart_m = _euclidean_metric()
    metric_strs = tuple(tuple(_fmt_frac(x) for x in r) for r in chart_m.g)

    def _fail(code: str, detail: str) -> InitialGeometryFrame:
        return InitialGeometryFrame(
            case_id=case_id,
            problem_text=problem_text,
            length_unit=length_unit,
            chart_metric=chart_m,
            chart_metric_strs=metric_strs,
            points={},
            lines={},
            segments={},
            planes={},
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=pending,
            error_code=code,
            error_detail=detail,
        )

    curved = dict(solid_spec.get("curved") or {})
    raw_kind = str(curved.get("kind") or "")
    internal_kind = CV.LOAI_TU_NGUON.get(raw_kind)
    kc = CV.KHOI_CONG.get(internal_kind or "")
    if kc is None:
        return _fail("UNSUPPORTED_OPERATOR", f"Unsupported curved solid kind {raw_kind!r}.")

    center_lbl = str(curved.get("center") or "O")
    top_lbl = str(curved["top"]) if curved.get("top") else None
    rim_lbl = str(curved["rim"]) if curved.get("rim") else None
    if (top_lbl is not None and not kc.co_truc):
        return _fail("CONTRADICTORY_CONSTRAINTS", f"Non-axial curved solid cannot declare top/apex {top_lbl!r}.")

    roles: dict[frozenset[str], tuple[int, int]] = {}
    if rim_lbl is not None:
        roles[frozenset((center_lbl, rim_lbl))] = (1, 0)
    if top_lbl is not None:
        roles[frozenset((center_lbl, top_lbl))] = (0, 1)
    if top_lbl is not None and rim_lbl is not None:
        roles[frozenset((top_lbl, rim_lbl))] = (1, 1)

    eqs: list[tuple[tuple[int, int], tuple[Fraction, Any], str]] = []
    try:
        if curved.get("radius"):
            eqs.append(((1, 0), engine.doc_so(str(curved["radius"])), "radius"))
        if curved.get("height"):
            eqs.append(((0, 1), engine.doc_so(str(curved["height"])), "height"))
        for lp in solid_spec.get("curved_length_premises") or ():
            pts_lp = list(lp.get("points") or ())
            if len(pts_lp) != 2:
                continue
            role = roles.get(frozenset((str(pts_lp[0]), str(pts_lp[1]))))
            if role is None:
                return _fail("UNSUPPORTED_OPERATOR", f"Unsupported length segment {pts_lp} on curved solid.")
            eqs.append((role, engine.doc_so(str(lp.get("value") or "")), str(lp.get("id") or "len")))
    except Exception as exc:
        return _fail("MISSING_PRECONDITION", f"Invalid curved dimension: {exc}")

    if len({has_a for _r, (_v, has_a), _i in eqs}) > 1:
        return _fail("CONTRADICTORY_CONSTRAINTS", "Mixed symbolic unit 'a' and dimensionless lengths on curved solid.")
    unit = eqs[0][1][1][0][0] if eqs and eqs[0][1][1] else None
    eff_lu = str(unit) if unit else (length_unit or "1")
    r2 = next((v for (x, y), (v, _a), _i in eqs if (x, y) == (1, 0)), None)
    h2 = next((v for (x, y), (v, _a), _i in eqs if (x, y) == (0, 1)), None)
    for (x, y), (v, _a), _i in eqs:
        if (x, y) == (1, 1) and (r2 is None) != (h2 is None):
            if r2 is None:
                r2 = v - h2
            else:
                h2 = v - r2
    if r2 is None or (kc.co_truc and h2 is None):
        return _fail("MISSING_PRECONDITION", "Missing radius or height on curved solid.")
    if r2 <= 0 or (kc.co_truc and h2 <= 0):
        return _fail("NON_POSITIVE_DIMENSION", f"Non-positive curved solid dimension (r^2={r2}, h^2={h2}).")
    for (x, y), (v, _a), _i in eqs:
        if x * r2 + y * (h2 or Fraction(0)) != v:
            return _fail("CONTRADICTORY_CONSTRAINTS", "Inconsistent curved solid lengths.")

    O_pt = E.Vec3(Fraction(0), Fraction(0), Fraction(0))
    points: dict[str, E.Point3] = {center_lbl: O_pt}
    segments: dict[str, E.Segment3] = {}
    lines: dict[str, E.Line3] = {}
    pl_base = E.Plane3(O_pt, E.Vec3(Fraction(0), Fraction(0), Fraction(1)))
    planes: dict[str, E.Plane3] = {"pl_base": pl_base}
    rels: list[tuple[str, tuple[str, ...], bool]] = [
        ("point_on_plane", (canonical_point_key(O_pt), canonical_plane_key(pl_base)), False)
    ]
    curved_solids: dict[str, CurvedSolidWitness] = {}
    spheres: dict[str, SphereWitness] = {}

    r_rad = R.sqrt_rational(r2)
    h_rad = R.sqrt_rational(h2) if h2 is not None else None
    if kc.co_truc:
        eff_top_lbl: str | None = None
        if isinstance(h_rad, Fraction):
            eff_top_lbl = top_lbl or (
                f"{center_lbl}'" if kc.vai_dinh != "đỉnh" else ("S_ax" if center_lbl != "S_ax" else "T_ax")
            )
            T_pt = E.Vec3(Fraction(0), Fraction(0), h_rad)
            points[eff_top_lbl] = T_pt
            seg_ax = E.Segment3.between(O_pt, T_pt)
            ln_ax = E.Line3.through(O_pt, T_pt)
            segments[f"seg_{center_lbl}_{eff_top_lbl}"] = seg_ax
            lines[f"ln_{center_lbl}_{eff_top_lbl}"] = ln_ax
            ax_k = canonical_line_key(ln_ax)
            plb_k = canonical_plane_key(pl_base)
            rels.append(("perp_line_plane", (ax_k, plb_k), False))
            rels.append(("perp_point_plane_witness", (canonical_point_key(T_pt), plb_k, canonical_point_key(O_pt)), False))
            rels.append(("point_on_line", (canonical_point_key(O_pt), ax_k), False))
            rels.append(("point_on_line", (canonical_point_key(T_pt), ax_k), False))
            curved_solids["csolid_main"] = CurvedSolidWitness(kind=internal_kind, anchor=O_pt, apex_or_top=T_pt, radius_sq=r2)
        else:
            curved_solids["csolid_main"] = CurvedSolidWitness(kind=internal_kind, anchor=O_pt, apex_or_top=None, radius_sq=r2, height_sq=h2)
        if rim_lbl is not None and isinstance(r_rad, Fraction):
            R_pt = E.Vec3(r_rad, Fraction(0), Fraction(0))
            points[rim_lbl] = R_pt
            segments[f"seg_{center_lbl}_{rim_lbl}"] = E.Segment3.between(O_pt, R_pt)
            rels.append(("point_on_plane", (canonical_point_key(R_pt), canonical_plane_key(pl_base)), False))
            if eff_top_lbl is not None and eff_top_lbl in points:
                segments[f"seg_{eff_top_lbl}_{rim_lbl}"] = E.Segment3.between(points[eff_top_lbl], R_pt)
    else:
        rim_pt = E.Vec3(r_rad, Fraction(0), Fraction(0)) if isinstance(r_rad, Fraction) else E.Vec3(Fraction(1), Fraction(0), Fraction(0))
        raw_sph_sym = str(solid_spec.get("solid_name") or "").strip() or None
        spheres["sph_main"] = SphereWitness(
            center=O_pt,
            radius_sq=r2,
            rim_point=rim_pt,
            vertex_count=0,
            sphere_kind="given",
            # A sphere the problem does not name is keyed by its centre; "(I) tâm I" is not a name.
            source_symbol=raw_sph_sym if raw_sph_sym != center_lbl else None,
        )

    for cp in solid_spec.get("curved_planes") or ():
        cp_kind = str(cp.get("kind") or "")
        pl_id = str(cp.get("plane_id") or "pl_P")
        if cp_kind == "axial_section":
            if not isinstance(h_rad, Fraction) or not isinstance(r_rad, Fraction):
                return _fail("CURVED_SECTION_OUTSIDE_V1_CLOSURE", "Curved axial section requires rational radius and height.")
            planes[pl_id] = E.Plane3(O_pt, E.Vec3(Fraction(0), Fraction(1), Fraction(0)))
        elif cp_kind == "parallel_to_axis_at_distance":
            if not kc.co_truc or kc.vai_dinh == "đỉnh":
                return _fail("SOURCE_OBJECT_MISMATCH", "Parallel-to-axis section applies to cylinders.")
            if not isinstance(h_rad, Fraction):
                return _fail("CURVED_SECTION_OUTSIDE_V1_CLOSURE", "Cylinder parallel-to-axis section requires rational height.")
            if cp.get("distance") is None:
                d_sq = Fraction(0)
                x_d = Fraction(0)
            else:
                try:
                    d_sq, d_has_a = engine.doc_so(str(cp["distance"]))
                except Exception as exc:
                    return _fail("MISSING_PRECONDITION", f"Invalid cylinder section distance: {exc}")
                d_unit = d_has_a[0][0] if d_has_a else None
                if (unit is not None and d_unit != unit) or (unit is None and bool(d_has_a)):
                    return _fail("CONTRADICTORY_CONSTRAINTS", "Cylinder section distance unit differs from cylinder radius unit.")
                x_rad = R.sqrt_rational(d_sq)
                if not isinstance(x_rad, Fraction):
                    return _fail("CURVED_SECTION_OUTSIDE_V1_CLOSURE", "Cylinder section distance must be rational.")
                x_d = x_rad
            if cp.get("distance") is not None and d_sq <= 0:
                return _fail("NON_POSITIVE_DIMENSION", "Cylinder parallel-to-axis section distance must be positive.")
            if d_sq > r2:
                return _fail("DEGENERATE_DISJOINT_NO_INTERSECTION", "Plane distance exceeds cylinder radius (plane misses cylinder).")
            if d_sq == r2:
                return _fail("DEGENERATE_TANGENCY_GENERATRIX", "Plane distance equals cylinder radius (tangent along generatrix).")
            planes[pl_id] = E.Plane3(E.Vec3(x_d, Fraction(0), Fraction(0)), E.Vec3(Fraction(1), Fraction(0), Fraction(0)))
        elif cp_kind in ("at_distance_from_center", "through_center"):
            if cp.get("distance") is None:
                d_sq = Fraction(0)
                z = Fraction(0)
            else:
                try:
                    d_sq, d_has_a = engine.doc_so(str(cp["distance"]))
                except Exception as exc:
                    return _fail("MISSING_PRECONDITION", f"Invalid sphere section distance: {exc}")
                d_unit = d_has_a[0][0] if d_has_a else None
                if (unit is not None and d_unit != unit) or (unit is None and bool(d_has_a)):
                    return _fail("CONTRADICTORY_CONSTRAINTS", "Sphere section distance unit differs from sphere radius unit.")
                z_rad = R.sqrt_rational(d_sq)
                if not isinstance(z_rad, Fraction):
                    return _fail("CURVED_SECTION_OUTSIDE_V1_CLOSURE", "Sphere section distance must be rational.")
                z = z_rad
            if d_sq > r2:
                return _fail("DEGENERATE_DISJOINT_NO_INTERSECTION", "Plane distance exceeds sphere radius (plane misses sphere).")
            if d_sq == r2:
                return _fail("DEGENERATE_TANGENCY_NOT_CIRCLE", "Plane distance equals sphere radius (tangent at one point).")
            planes[pl_id] = E.Plane3(E.Vec3(Fraction(0), Fraction(0), z), E.Vec3(Fraction(0), Fraction(0), Fraction(1)))

    return InitialGeometryFrame(
        case_id=case_id,
        problem_text=problem_text,
        length_unit=eff_lu,
        chart_metric=chart_m,
        chart_metric_strs=metric_strs,
        points=points,
        lines=lines,
        segments=segments,
        planes=planes,
        polyhedron=None,
        given_relations=tuple(dict.fromkeys(rels)),
        source_fact_refs={"solid": (str(solid_spec.get("fact_id", "s1")),)},
        pending_constructions=pending,
        spheres=spheres,
        curved_solids=curved_solids,
    )


def _euclidean_metric() -> M.Metric:
    return M.Metric.euclidean() if hasattr(M.Metric, "euclidean") else M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


def build_initial_frame(
    *,
    case_id: str,
    problem_text: str,
    solid_spec: dict[str, Any],
    chart_premises: list[dict[str, Any]],
    pending_constructions: list[PendingConstruction] | None = None,
    typed_fact_next_payload: dict[str, Any] | None = None,
    layout_premises: list[dict[str, Any]] | None = None,
    length_unit: str = "a",
    allow_illustrative_construction: bool = False,
) -> InitialGeometryFrame:
    """Build exact `InitialGeometryFrame` strictly from premise facts via `engine.dung_tu_loi_goi` (zero goal leakage)."""
    pending = tuple(pending_constructions or ())
    if isinstance(solid_spec.get("curved"), dict):
        return _build_curved_initial_frame(
            case_id=case_id,
            problem_text=problem_text,
            solid_spec=solid_spec,
            pending=pending,
            length_unit=length_unit,
        )
    pre_err = _check_explicit_edge_contradictions(chart_premises, {}, _euclidean_metric())
    if pre_err is not None:
        return InitialGeometryFrame(
            case_id=case_id,
            problem_text=problem_text,
            length_unit=length_unit,
            chart_metric=_euclidean_metric(),
            chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
            points={},
            lines={},
            segments={},
            planes={},
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=pending,
            error_code=pre_err[0],
            error_detail=pre_err[1],
        )

    if typed_fact_next_payload is not None:
        p_txt = problem_text
        for mg in typed_fact_next_payload.get("math_goals", []):
            q = mg.get("quote", "")
            if q and q in p_txt:
                p_txt = p_txt.replace(q, "")
        p_txt = p_txt.strip().rstrip(". ") + "."
        premise_payload = {
            **typed_fact_next_payload,
            "problem_text": p_txt,
            "simulation_goals": list(typed_fact_next_payload.get("simulation_goals") or [])[:1],
            "math_goals": [],
        }
        try:
            tf2 = tfnb.bridge_v2(premise_payload)
            kh = planner.lap_ke_hoach(tf2, p_txt)
            plan_dict = {"calls": kh.calls, "goals": [], "negated": []}
            kq = engine.dung_tu_loi_goi(
                p_txt,
                plan_dict,
                auxiliary=tuple(kh.auxiliary),
                allow_illustrative_construction=allow_illustrative_construction,
            )
        except Exception as exc:
            code = getattr(exc, "code", None) or "CONTRADICTORY_CONSTRAINTS"
            mapped = "CONTRADICTORY_CONSTRAINTS" if any(t in str(code) for t in ("INCONSISTENT", "DEGENERATE", "COLLINEAR", "TRUNG", "NON_POSITIVE")) else (
                "MISSING_PRECONDITION" if any(t in str(code) for t in ("MISSING", "UNDERDETERMINED", "INCOMPLETE", "UNREAD", "UNKNOWN")) else str(code)
            )
            return InitialGeometryFrame(
                case_id=case_id,
                problem_text=problem_text,
                length_unit=length_unit,
                chart_metric=_euclidean_metric(),
                chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
                points={},
                lines={},
                segments={},
                planes={},
                polyhedron=None,
                given_relations=(),
                source_fact_refs={},
                pending_constructions=pending,
                error_code=mapped,
                error_detail=str(exc),
            )
    else:
        eff_layout = layout_premises if layout_premises is not None else chart_premises
        facts_list = [dict(solid_spec_to_typed_fact(solid_spec)), *eff_layout]
        p_txt = problem_text.strip() or (". ".join(dict.fromkeys(str(q) for f in facts_list for q in (f.get("quotes") or ()) if q)) + ".")
        try:
            kh = planner.lap_ke_hoach({"schema": "typed-facts/2", "facts": facts_list}, p_txt)
            plan_dict = {"calls": kh.calls, "goals": [], "negated": []}
            kq = engine.dung_tu_loi_goi(
                p_txt,
                plan_dict,
                auxiliary=tuple(kh.auxiliary),
                allow_illustrative_construction=allow_illustrative_construction,
            )
        except Exception as exc:
            code = getattr(exc, "code", None) or "CONTRADICTORY_CONSTRAINTS"
            return InitialGeometryFrame(
                case_id=case_id,
                problem_text=problem_text,
                length_unit=length_unit,
                chart_metric=_euclidean_metric(),
                chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
                points={},
                lines={},
                segments={},
                planes={},
                polyhedron=None,
                given_relations=(),
                source_fact_refs={},
                pending_constructions=pending,
                error_code="MISSING_PRECONDITION" if "MISSING" in str(code) or "UNDERDETERMINED" in str(code) or "INCOMPLETE" in str(code) else "CONTRADICTORY_CONSTRAINTS",
                error_detail=str(exc),
            )

    if kq.status != "SERVED" or not kq.points:
        c = kq.code or "MISSING_PRECONDITION"
        if any(tok in c for tok in ("INCONSISTENT", "CONTRADICT", "NON_POSITIVE", "DEGENERATE", "COLLINEAR", "CONFLICT")):
            mapped = "CONTRADICTORY_CONSTRAINTS"
        elif any(tok in c for tok in ("UNSUPPORTED", "CURVED", "OUT_OF_SCOPE")):
            mapped = "UNSUPPORTED_OPERATOR"
        else:
            mapped = "MISSING_PRECONDITION"
        return InitialGeometryFrame(
            case_id=case_id,
            problem_text=problem_text,
            length_unit=length_unit,
            chart_metric=_euclidean_metric(),
            chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
            points={},
            lines={},
            segments={},
            planes={},
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=pending,
            error_code=mapped,
            error_detail=f"{kq.code}: {kq.reason}",
        )

    chart_m: M.Metric = kq.chart_metric or _euclidean_metric()
    try:
        certificates.validate_gram_metric_spd(chart_m)
    except certificates.CertificateError as exc:
        return InitialGeometryFrame(
            case_id=case_id,
            problem_text=problem_text,
            length_unit=kq.length_unit or length_unit,
            chart_metric=chart_m,
            chart_metric_strs=tuple(tuple(_fmt_frac(x) for x in r) for r in chart_m.g),
            points={},
            lines={},
            segments={},
            planes={},
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=pending,
            error_code="CONTRADICTORY_CONSTRAINTS",
            error_detail=str(exc),
        )

    pts_all: dict[str, E.Point3] = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in kq.points.items()}
    metric_err = _check_explicit_edge_contradictions(chart_premises, pts_all, chart_m)
    if metric_err is not None:
        return InitialGeometryFrame(
            case_id=case_id,
            problem_text=problem_text,
            length_unit=kq.length_unit or length_unit,
            chart_metric=chart_m,
            chart_metric_strs=tuple(tuple(_fmt_frac(x) for x in r) for r in chart_m.g),
            points=pts_all,
            lines={},
            segments={},
            planes={},
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=pending,
            error_code=metric_err[0],
            error_detail=metric_err[1],
        )

    solid_vert_set: set[str] = set()
    if solid_spec.get("apex"):
        solid_vert_set.add(str(solid_spec["apex"]))
    solid_vert_set.update(str(v) for v in (solid_spec.get("base_vertices") or ()))
    solid_vert_set.update(str(v) for v in (solid_spec.get("top_vertices") or ()))
    pending_point_outs = {
        p.output_label
        for p in pending
        if p.output_label and p.operator_id not in ("op.line_through_points", "op.plane_through_three_points", "op.plane_through_point_parallel_plane", "op.plane_through_point_perp_line", "op.plane_through_point_parallel_two_lines")
    }
    pts: dict[str, E.Point3] = {k: v for k, v in pts_all.items() if k in solid_vert_set or k not in pending_point_outs}

    poly, edges, faces = _extract_solid_polyhedron(solid_spec, pts_all)
    segs: dict[str, E.Segment3] = {}
    lines: dict[str, E.Line3] = {}
    planes: dict[str, E.Plane3] = {}
    rels: list[tuple[str, tuple[str, ...], bool]] = []

    with M.using(chart_m):
        for u, v in edges:
            sid = f"seg_{u}_{v}"
            lid = f"ln_{u}_{v}"
            try:
                seg = E.Segment3.between(pts[u], pts[v])
                ln = E.Line3.through(pts[u], pts[v])
            except E.GeometryError as exc:
                return InitialGeometryFrame(
                    case_id=case_id,
                    problem_text=problem_text,
                    length_unit=kq.length_unit or length_unit,
                    chart_metric=chart_m,
                    chart_metric_strs=tuple(tuple(_fmt_frac(x) for x in r) for r in chart_m.g),
                    points=pts,
                    lines={},
                    segments={},
                    planes={},
                    polyhedron=None,
                    given_relations=(),
                    source_fact_refs={},
                    pending_constructions=pending,
                    error_code="DEGENERATE_COINCIDENT_POINTS",
                    error_detail=str(exc),
                )
            segs[sid] = seg
            lines[lid] = ln
            lk = canonical_line_key(ln)
            rels.append(("point_on_line", (canonical_point_key(pts[u]), lk), False))
            rels.append(("point_on_line", (canonical_point_key(pts[v]), lk), False))

        for fname, fverts in faces:
            if len(fverts) >= 3:
                try:
                    pl = E.Plane3.through(pts[fverts[0]], pts[fverts[1]], pts[fverts[2]])
                except E.GeometryError as exc:
                    return InitialGeometryFrame(
                        case_id=case_id,
                        problem_text=problem_text,
                        length_unit=kq.length_unit or length_unit,
                        chart_metric=chart_m,
                        chart_metric_strs=tuple(tuple(_fmt_frac(x) for x in r) for r in chart_m.g),
                        points=pts,
                        lines={},
                        segments={},
                        planes={},
                        polyhedron=None,
                        given_relations=(),
                        source_fact_refs={},
                        pending_constructions=pending,
                        error_code="DEGENERATE_COLLINEAR_POINTS",
                        error_detail=str(exc),
                    )
                planes[fname] = pl
                plk = canonical_plane_key(pl)
                for fv in fverts:
                    if pl.signed_eval(pts[fv]) == 0:
                        rels.append(("point_on_plane", (canonical_point_key(pts[fv]), plk), False))
                for i in range(len(fverts)):
                    u, v = fverts[i], fverts[(i + 1) % len(fverts)]
                    lk = canonical_line_key(E.Line3.through(pts[u], pts[v]))
                    rels.append(("line_in_plane", (lk, plk), False))

        for p in chart_premises:
            if p.get("kind") == "perpendicular":
                pa = p.get("points_a") or []
                pb = p.get("points_b") or []
                if len(pa) == 2 and pa[0] in pts and pa[1] in pts:
                    ln = E.Line3.through(pts[pa[0]], pts[pa[1]])
                    lk = canonical_line_key(ln)
                    if len(pb) >= 3 and all(x in pts for x in pb[:3]):
                        pl = E.Plane3.through(pts[pb[0]], pts[pb[1]], pts[pb[2]])
                        if M.plane_covector(ln.direction).cross(pl.normal).is_zero():
                            plk = canonical_plane_key(pl)
                            rels.append(("perp_line_plane", (lk, plk), False))
                            for ep in (pa[0], pa[1]):
                                other = pa[1] if ep == pa[0] else pa[0]
                                if pl.signed_eval(pts[ep]) == 0 and pl.signed_eval(pts[other]) != 0:
                                    rels.append(
                                        ("perp_point_plane_witness", (canonical_point_key(pts[other]), plk, canonical_point_key(pts[ep])), False)
                                    )
                    elif len(pb) == 2 and pb[0] in pts and pb[1] in pts:
                        ln2 = E.Line3.through(pts[pb[0]], pts[pb[1]])
                        if M.dot(ln.direction, ln2.direction) == 0:
                            rels.append(("perp_lines", (lk, canonical_line_key(ln2)), True))
            elif p.get("kind") == "projection":
                src = p.get("point")
                img = p.get("at")
                pl_pts = p.get("points") or ()
                if src in pts and img in pts and len(pl_pts) >= 3 and all(x in pts for x in pl_pts[:3]) and src != img:
                    pl = E.Plane3.through(pts[pl_pts[0]], pts[pl_pts[1]], pts[pl_pts[2]])
                    diff = pts[src] - pts[img]
                    if pl.signed_eval(pts[img]) == 0 and pl.signed_eval(pts[src]) != 0 and not diff.is_zero() and M.plane_covector(diff).cross(pl.normal).is_zero():
                        plk = canonical_plane_key(pl)
                        ln_si = E.Line3.through(pts[src], pts[img])
                        rels.append(("perp_line_plane", (canonical_line_key(ln_si), plk), False))
                        rels.append(("perp_point_plane_witness", (canonical_point_key(pts[src]), plk, canonical_point_key(pts[img])), False))

    return InitialGeometryFrame(
        case_id=case_id,
        problem_text=problem_text,
        length_unit=kq.length_unit or length_unit,
        chart_metric=chart_m,
        chart_metric_strs=tuple(tuple(_fmt_frac(x) for x in r) for r in chart_m.g),
        points=pts,
        lines=lines,
        segments=segs,
        planes=planes,
        polyhedron=poly,
        given_relations=tuple(dict.fromkeys(rels)),
        source_fact_refs={"solid": (str(solid_spec.get("fact_id", "s1")),)},
        pending_constructions=pending,
    )


def solid_spec_to_typed_fact(solid_spec: dict[str, Any]) -> dict[str, Any]:
    stype = solid_spec.get("solid_type", "pyramid")
    if stype == "cube":
        return {
            "id": str(solid_spec.get("fact_id", "s1")),
            "kind": "solid",
            "role": "premise",
            "solid": solid_spec["solid_name"],
            "solid_type": "prism",
            "right": True,
            "quotes": [solid_spec["quote"]],
        }
    out = {
        "id": str(solid_spec.get("fact_id", "s1")),
        "kind": "solid",
        "role": "premise",
        "solid": solid_spec["solid_name"],
        "solid_type": stype,
        "regular": bool(solid_spec.get("regular", False)),
        "quotes": [solid_spec["quote"]],
    }
    if stype == "prism" and solid_spec.get("right") is not None:
        out["right"] = bool(solid_spec["right"])
    return out


def make_initial_search_state(frame: InitialGeometryFrame) -> PlannerSearchState:
    """Convert a certified `InitialGeometryFrame` into the initial `PlannerSearchState` with `GIVEN` nodes."""
    objects: dict[str, ConstructionObject] = {}
    nodes: list[ConstructionNode] = []
    key_to_ids: dict[str, list[str]] = {}
    last_node_by_obj: dict[str, str] = {}
    relations: set[tuple[str, tuple[str, ...]]] = set()
    rel_nodes: dict[tuple[str, tuple[str, ...]], str] = {}

    def _reg_key(k: str, oid: str) -> None:
        key_to_ids.setdefault(k, [])
        if oid not in key_to_ids[k]:
            key_to_ids[k].append(oid)

    pt_ids = sorted(frame.points.keys())
    for pid in pt_ids:
        pt = frame.points[pid]
        k = canonical_point_key(pt)
        _reg_key(k, pid)
        nid = f"n_given_pt_{pid}"
        objects[pid] = ConstructionObject(
            object_id=pid,
            object_kind="point3",
            origin="GIVEN_OBJECT",
            canonical_geom_key=k,
            label=f"Điểm {pid}",
            exact_value=pt,
            source_fact_refs=frame.source_fact_refs.get("solid", ("s1",)),
            supporting_node_id=nid,
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="point3",
                object_refs=(pid,),
                geometry_context={"xyz": vec3_to_rational_list(pt)},
                source_fact_refs=frame.source_fact_refs.get("solid", ("s1",)),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=("source_gate:verified",),
                derived_constraints=(),
                output_objects=(pid,),
                dependency_ids=(),
                verification_status="VERIFIED",
                verification_evidence={"source_premise": True, "exact_rational": True},
                exact_computation_ref="engine.dung_tu_loi_goi(premise_only)",
                scene3d_render_hints={"render": "point_marker", "learner_text": f"Khởi tạo điểm {pid}"},
            )
        )
        last_node_by_obj[pid] = nid

    if frame.polyhedron is not None:
        nid = "n_given_solid"
        sk = canonical_polygon_key(frame.polyhedron.vertices, kind="solid")
        _reg_key(sk, "solid_main")
        solid_vids = polyhedron_vertex_ids(frame.polyhedron, frame.points, fallback_ids=pt_ids)
        objects["solid_main"] = ConstructionObject(
            object_id="solid_main",
            object_kind="solid",
            origin="GIVEN_OBJECT",
            canonical_geom_key=sk,
            label="Khối đa diện",
            exact_value=frame.polyhedron,
            source_fact_refs=frame.source_fact_refs.get("solid", ("s1",)),
            supporting_node_id=nid,
            metadata={"vertex_ids": solid_vids},
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="solid",
                object_refs=("solid_main",),
                geometry_context={"vertex_count": len(frame.polyhedron.vertices), "face_count": len(frame.polyhedron.faces)},
                source_fact_refs=frame.source_fact_refs.get("solid", ("s1",)),
                producing_operation_id=None,
                input_object_ids=tuple(pt_ids),
                preconditions=("source_gate:verified", "spd_metric"),
                derived_constraints=(),
                output_objects=("solid_main",),
                dependency_ids=tuple(last_node_by_obj[p] for p in pt_ids),
                verification_status="VERIFIED",
                verification_evidence={"spd_metric": True, "vertex_count": len(frame.polyhedron.vertices)},
                exact_computation_ref="engine.dung_tu_loi_goi(premise_only)",
                scene3d_render_hints={"render": "mesh"},
            )
        )
        last_node_by_obj["solid_main"] = nid

    for sid, seg in sorted(frame.segments.items()):
        sk = canonical_segment_key(seg)
        _reg_key(sk, sid)
        nid = f"n_given_{sid}"
        objects[sid] = ConstructionObject(
            object_id=sid,
            object_kind="segment3",
            origin="GIVEN_OBJECT",
            canonical_geom_key=sk,
            label=sid.replace("seg_", "").replace("_", ""),
            exact_value=seg,
            source_fact_refs=("s1",),
            supporting_node_id=nid,
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="segment3",
                object_refs=(sid,),
                geometry_context={"canonical_key": sk},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=("solid_edge",),
                derived_constraints=(),
                output_objects=(sid,),
                dependency_ids=("n_given_solid",) if "n_given_solid" in last_node_by_obj.values() else (),
                verification_status="VERIFIED",
                verification_evidence={"solid_edge": True},
                exact_computation_ref="exact.Segment3.between",
            )
        )
        last_node_by_obj[sid] = nid

    for lid, ln in sorted(frame.lines.items()):
        lk = canonical_line_key(ln)
        _reg_key(lk, lid)
        nid = f"n_given_{lid}"
        objects[lid] = ConstructionObject(
            object_id=lid,
            object_kind="line3",
            origin="GIVEN_OBJECT",
            canonical_geom_key=lk,
            label=lid.replace("ln_", "đt "),
            exact_value=ln,
            source_fact_refs=("s1",),
            supporting_node_id=nid,
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="line3",
                object_refs=(lid,),
                geometry_context={"canonical_key": lk},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=("solid_edge",),
                derived_constraints=(),
                output_objects=(lid,),
                dependency_ids=("n_given_solid",) if "n_given_solid" in last_node_by_obj.values() else (),
                verification_status="VERIFIED",
                verification_evidence={"solid_edge_line": True},
                exact_computation_ref="exact.Line3.through",
            )
        )
        last_node_by_obj[lid] = nid

    for plid, pl in sorted(frame.planes.items()):
        plk = canonical_plane_key(pl)
        _reg_key(plk, plid)
        nid = f"n_given_{plid}"
        objects[plid] = ConstructionObject(
            object_id=plid,
            object_kind="plane3",
            origin="GIVEN_OBJECT",
            canonical_geom_key=plk,
            label=plid,
            exact_value=pl,
            source_fact_refs=("s1",),
            supporting_node_id=nid,
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="plane3",
                object_refs=(plid,),
                geometry_context={"canonical_key": plk},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=("solid_face",),
                derived_constraints=(),
                output_objects=(plid,),
                dependency_ids=("n_given_solid",) if "n_given_solid" in last_node_by_obj.values() else (),
                verification_status="VERIFIED",
                verification_evidence={"solid_face_plane": True},
                exact_computation_ref="exact.Plane3.through",
            )
        )
        last_node_by_obj[plid] = nid

    for sp_id, sph in sorted((frame.spheres or {}).items()):
        spk = canonical_sphere_key(sph.center, sph.radius_sq)
        _reg_key(spk, sp_id)
        nid = f"n_given_{sp_id}"
        sph_sym = str(getattr(sph, "source_symbol", "") or "").strip()
        objects[sp_id] = ConstructionObject(
            object_id=sp_id,
            object_kind="sphere3",
            origin="GIVEN_OBJECT",
            canonical_geom_key=spk,
            label=f"Mặt cầu {sph_sym}" if sph_sym else f"Mặt cầu {sp_id}",
            exact_value=sph,
            source_fact_refs=("s1",),
            supporting_node_id=nid,
            metadata={"source_symbol": sph_sym} if sph_sym else {},
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="sphere3",
                object_refs=(sp_id,),
                geometry_context={"canonical_key": spk},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=("source_gate:verified",),
                derived_constraints=(),
                output_objects=(sp_id,),
                dependency_ids=(),
                verification_status="VERIFIED",
                verification_evidence={"given_sphere": True},
                exact_computation_ref="construction.SphereWitness",
            )
        )
        last_node_by_obj[sp_id] = nid

    for cs_id, csw in sorted((frame.curved_solids or {}).items()):
        csk = canonical_curved_solid_key(csw.kind, csw.anchor, csw.apex_or_top, csw.radius_sq, height_sq=csw.height_sq)
        _reg_key(csk, cs_id)
        nid = f"n_given_{cs_id}"
        objects[cs_id] = ConstructionObject(
            object_id=cs_id,
            object_kind="curved_solid3",
            origin="GIVEN_OBJECT",
            canonical_geom_key=csk,
            label=f"Khối {csw.kind} {cs_id}",
            exact_value=csw,
            source_fact_refs=("s1",),
            supporting_node_id=nid,
        )
        nodes.append(
            ConstructionNode(
                node_id=nid,
                node_type="GIVEN",
                geometric_object_type="curved_solid3",
                object_refs=(cs_id,),
                geometry_context={"canonical_key": csk},
                source_fact_refs=("s1",),
                producing_operation_id=None,
                input_object_ids=(),
                preconditions=("source_gate:verified",),
                derived_constraints=(),
                output_objects=(cs_id,),
                dependency_ids=(),
                verification_status="VERIFIED",
                verification_evidence={"given_curved_solid": True},
                exact_computation_ref="construction.CurvedSolidWitness",
            )
        )
        last_node_by_obj[cs_id] = nid

    for r_kind, r_ops, sym in frame.given_relations:
        ops = tuple(sorted(r_ops)) if sym else tuple(r_ops)
        rel = (r_kind, ops)
        relations.add(rel)
        rel_nodes[rel] = "n_given_solid" if "n_given_solid" in last_node_by_obj.values() else nodes[0].node_id

    return PlannerSearchState(
        objects=objects,
        nodes=tuple(nodes),
        relations=frozenset(relations),
        key_to_ids={k: tuple(v) for k, v in key_to_ids.items()},
        pending=frame.pending_constructions,
        cost=0.0,
        depth=0,
        aux_count=0,
        lineage=(),
        last_node_by_object=last_node_by_obj,
        relation_node_ids=rel_nodes,
        label_aliases={},
    )


def materialize_proof_graph_from_state(
    frame: InitialGeometryFrame,
    state: PlannerSearchState,
    *,
    goal_spec: GoalSpec | None = None,
    goal_eval: dict[str, Any] | None = None,
    plan_index: int = 1,
    goal_specs: tuple[GoalSpec, ...] | None = None,
    goal_evals: tuple[dict[str, Any], ...] | None = None,
) -> ConstructionProofGraph:
    """Append single or multiple verified `GOAL` node(s) and prune unused nodes to union closure."""
    specs = goal_specs if goal_specs is not None else ((goal_spec,) if goal_spec is not None else ())
    evals = goal_evals if goal_evals is not None else ((goal_eval,) if goal_eval is not None else ())
    if len(specs) != len(evals) or not specs:
        raise ValueError("Mismatched or empty goal_specs/goal_evals in materialize_proof_graph_from_state.")

    extra_objects: dict[str, ConstructionObject] = {}
    goal_nodes: list[ConstructionNode] = []
    goal_node_ids: list[str] = []

    for idx, (gs, ge) in enumerate(zip(specs, evals), start=1):
        goal_nid = f"n_goal_{plan_index}" if len(specs) == 1 else f"n_goal_{plan_index}_{idx}"
        qty_id = "kq_goal" if len(specs) == 1 else f"kq_goal_{idx}"
        dep_ids: list[str] = []
        witness_keys = tuple(ge.get("witness_keys") or ())
        for wk in witness_keys:
            for oid in state.key_to_ids.get(wk, ()):
                if oid in state.last_node_by_object:
                    dep_ids.append(state.last_node_by_object[oid])
        for w_oid in (ge.get("witness_object_ids") or ()):
            res_oid = state.resolve_alias(str(w_oid))
            if res_oid in state.last_node_by_object:
                dep_ids.append(state.last_node_by_object[res_oid])
        for rel, nid in state.relation_node_ids.items():
            if all(part in witness_keys for part in rel[1]):
                dep_ids.append(nid)
        operand_obj_ids: list[str] = []

        def _walk_operands(val: Any) -> None:
            if isinstance(val, str):
                r_oid = state.resolve_alias(val)
                if r_oid in state.objects:
                    if state.last_node_by_object.get(r_oid):
                        dep_ids.append(state.last_node_by_object[r_oid])
                    operand_obj_ids.append(r_oid)
            elif isinstance(val, dict):
                for item in val.values():
                    _walk_operands(item)
            elif isinstance(val, (list, tuple)):
                for item in val:
                    _walk_operands(item)

        _walk_operands(gs.operands)
        dep_ids = [did for did in dict.fromkeys(dep_ids) if did]

        is_wo = bool(ge.get("witness_only"))
        extra_objects[qty_id] = ConstructionObject(
            object_id=qty_id,
            object_kind="quantity",
            origin="DERIVED_OBJECT",
            canonical_geom_key=f"qty({gs.goal_kind}=witness_only)" if is_wo else f"qty({gs.goal_kind}={ge['answer']})",
            label=f"Mục tiêu {gs.goal_kind}" if is_wo else f"Kết quả {gs.goal_kind}",
            exact_value=ge["answer_exact"],
            source_fact_refs=(),
            supporting_node_id=goal_nid,
        )
        g_ctx: dict[str, Any] = {
            "goal_kind": gs.goal_kind,
            "operands": _json_safe(gs.operands),
            "length_unit": gs.length_unit,
            "answer": ge["answer"],
            "answer_exact": ge["answer_exact"],
        }
        if is_wo:
            g_ctx["witness_only"] = True
        if state.label_aliases:
            g_ctx["label_aliases"] = _json_safe(state.label_aliases)

        resolved_w_objs = tuple(
            dict.fromkeys(state.resolve_alias(str(oid)) for oid in (ge.get("witness_object_ids") or ()))
        )
        ans_txt = str(ge["answer"])
        if gs.goal_kind == "construct_section" or ans_txt.startswith("section:"):
            goal_learner_txt = "Hoàn thiện và xác nhận đa giác thiết diện của khối đa diện."
        elif gs.goal_kind == "construct_intersection_line" or ans_txt.startswith("intersection_line:"):
            goal_learner_txt = "Hoàn thiện và xác nhận đường thẳng giao tuyến của hai mặt phẳng."
        else:
            goal_learner_txt = "Hoàn thiện đối tượng và xác nhận mục tiêu đại lượng hình học cần khảo sát."
        goal_nodes.append(
            ConstructionNode(
                node_id=goal_nid,
                node_type="GOAL",
                geometric_object_type="quantity",
                object_refs=(qty_id, *resolved_w_objs),
                geometry_context=g_ctx,
                source_fact_refs=(),
                producing_operation_id=f"goal.{gs.goal_kind}",
                registry_function_id=None,
                input_object_ids=tuple(
                    dict.fromkeys(
                        [
                            *(oid for wk in witness_keys for oid in state.key_to_ids.get(wk, ())[:1]),
                            *operand_obj_ids,
                        ]
                    )
                ),
                preconditions=(f"verified_witness({gs.goal_kind})",),
                derived_constraints=("witness_verified=True",) if is_wo else (f"answer={ge['answer']}",),
                output_objects=(qty_id,),
                dependency_ids=tuple(dep_ids),
                verification_status="VERIFIED",
                verification_evidence=ge,
                exact_computation_ref=f"exact_witness_eval.{gs.goal_kind}",
                scene3d_render_hints={"render": "readout", "learner_text": goal_learner_txt},
            )
        )
        goal_node_ids.append(goal_nid)

    full_objects = {**state.objects, **extra_objects}
    full_graph = ConstructionProofGraph(
        graph_id=f"pg_{frame.case_id}_plan_{plan_index}",
        nodes=(*state.nodes, *goal_nodes),
        objects=full_objects,
        goal_node_ids=tuple(goal_node_ids),
        chart_metric=frame.chart_metric_strs,
        length_unit=frame.length_unit,
        metadata={
            "case_id": frame.case_id,
            "plan_index": plan_index,
            "goal_count": len(goal_nodes),
            "operator_lineage": list(state.lineage),
            "auxiliary_count": state.aux_count,
            "search_depth": state.depth,
            "label_aliases": dict(state.label_aliases),
        },
    )
    return prune_to_goal_closure(full_graph)
