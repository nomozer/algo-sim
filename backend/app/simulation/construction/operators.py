# -*- coding: utf-8 -*-
"""Atomic construction operator contract (`construction-operator/1`) and goal witness evaluators.

Strict separation:
- Construction operators produce geometric objects or proved geometric relations inside `app.simulation.geometry`
  with exact `Fraction` + Gram `Metric` certificates.
- Goal witness evaluators check whether the required constructed geometric witnesses and proved relations exist
  before computing any exact radical/rational answer (`metric != construction`).
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from fractions import Fraction
from types import MappingProxyType
from typing import Any, Callable

from app.simulation.geometry import curved as CV
from app.simulation.geometry import exact as E
from app.simulation.geometry import kernel as K
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import radical as R
from app.simulation.geometry import section as S

from . import CONSTRUCTION_OPERATOR_SCHEMA
from .objects import (
    Circle3Witness,
    CurvedSectionWitness,
    CurvedSolidWitness,
    SphereWitness,
    _fmt_frac,
    _json_safe,
    canonical_circle_key,
    canonical_curved_section_key,
    canonical_curved_solid_key,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
    canonical_polygon_key,
    canonical_segment_key,
    canonical_sphere_key,
)
from .verifier import (
    VerificationError,
    format_exact_unit_answer,
    map_kernel_error_code,
    verify_dihedral_linear_angle,
    verify_line_perp_plane_gram,
    verify_lines_perpendicular,
    verify_non_collinear,
    verify_point_on_line,
    verify_point_on_plane,
    verify_points_distinct,
    verify_two_lines_deductive_perp_plane,
)

SUPPORTED_GOAL_KINDS = frozenset({
    "distance_point_plane",
    "distance_point_line",
    "distance_line_plane",
    "distance_planes",
    "distance_skew_lines",
    "point_distance",
    "segment_length",
    "angle_line_plane",
    "angle_lines",
    "angle_plane_plane",
    "polygon_area",
    "section_area",
    "construct_section",
    "construct_intersection_line",
    "solid_volume",
    "circumscribed_sphere_radius",
    "circumscribed_sphere_surface_area",
    "circumscribed_sphere_volume",
    "inscribed_sphere_radius",
    "inscribed_sphere_surface_area",
    "inscribed_sphere_volume",
    "sphere_plane_section_radius",
    "sphere_plane_section_area",
    "sphere_plane_section_circumference",
    "construct_sphere_plane_circle",
    "sphere_plane_tangent_point",
    "curved_section_area",
    "construct_curved_section",
    "construct_point",
    "unsupported_goal",
})

#: Step 2 Research V3 goal kinds (separate from frozen V2 `SUPPORTED_GOAL_KINDS` 30-goal contract).
RESEARCH_V3_GOAL_KINDS = frozenset({
    "length_ratio",
    "curved_solid_volume",
    "curved_solid_lateral_area",
    "curved_solid_surface_area",
    "curved_section_radius",
    "curved_volume_ratio",
    "curved_residual_volume",
    "curved_circumscribed_sphere_radius",
    "curved_circumscribed_sphere_surface_area",
    "curved_circumscribed_sphere_volume",
    "curved_inscribed_sphere_radius",
    "curved_inscribed_sphere_surface_area",
    "curved_inscribed_sphere_volume",
})

ALL_GOAL_KINDS = SUPPORTED_GOAL_KINDS | RESEARCH_V3_GOAL_KINDS


@dataclass(frozen=True)
class OperatorSpec:
    """Typed schema metadata for one operator in `construction-operator/1`."""

    operator_id: str
    category: str  # "point", "line", "segment", "plane", "section", "relation"
    input_types: tuple[str, ...]
    preconditions: tuple[str, ...]
    applicable_object_types: tuple[str, ...]
    output_types: tuple[str, ...]
    derived_relationships: tuple[str, ...]
    exact_verifier: str
    degeneracy_checks: tuple[str, ...]
    estimated_cost: float
    visualization_semantics: dict[str, Any]
    registry_backing: str  # EXISTS_IN_REGISTRY_33 | KERNEL_PRIMITIVE_MISSING_CONTRACT | PROTOTYPE_DEDUCTIVE_COMPOSITION
    executor: Callable[..., dict[str, Any]] = field(repr=False, compare=False)
    registry_function_id: str | None = None
    verification_authority_kind: str = "REGISTRY_33_DIRECT"  # REGISTRY_33_DIRECT | EXACT_KERNEL_PRIMITIVE | DEDUCTIVE_THEOREM_CERTIFICATE
    unification_decision: str = "MAPPED_DIRECT"  # MAPPED_DIRECT | WRAP_COMPATIBLE_PRIMITIVE | WRAP_DEDUCTIVE_THEOREM_CONTRACT | DEFER_PROPOSE_REGISTRY_ADDITION
    exact_kernel_backing: str = ""

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "schema_version": CONSTRUCTION_OPERATOR_SCHEMA,
            "operator_id": self.operator_id,
            "category": self.category,
            "input_types": list(self.input_types),
            "preconditions": list(self.preconditions),
            "applicable_object_types": list(self.applicable_object_types),
            "output_types": list(self.output_types),
            "derived_relationships": list(self.derived_relationships),
            "exact_verifier": self.exact_verifier,
            "degeneracy_checks": list(self.degeneracy_checks),
            "estimated_cost": self.estimated_cost,
            "visualization_semantics": _json_safe(self.visualization_semantics),
            "registry_backing": self.registry_backing,
            "registry_function_id": self.registry_function_id,
            "verification_authority_kind": self.verification_authority_kind,
            "unification_decision": self.unification_decision,
            "exact_kernel_backing": self.exact_kernel_backing,
        }


def _call_kernel_checked(fn: Callable[..., Any], *args: Any) -> Any:
    try:
        return fn(*args)
    except E.GeometryError as exc:
        raise VerificationError(map_kernel_error_code(exc), "L1", str(exc)) from exc


# ---------------------------------------------------------------------------
# Individual Operator Implementations (all execute inside `with M.using(metric):`)
# ---------------------------------------------------------------------------


def _exec_midpoint_segment(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    verify_points_distinct(a, b, "a", "b")
    with M.using(chart_metric):
        m = _call_kernel_checked(K.midpoint, a, b)
        ln = E.Line3.through(a, b)
        verify_point_on_line(m, ln, chart_metric)
        eq_ratio = (m - a) == (b - m)
    if not eq_ratio:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Midpoint failed vector bisection check.")
    return {
        "outputs": {"point": m},
        "canonical_keys": {"point": canonical_point_key(m)},
        "derived_constraints": [f"midpoint_of({canonical_point_key(m)})"],
        "relations": [("collinear_on_segment", (canonical_point_key(m), canonical_segment_key(E.Segment3.between(a, b))), True)],
        "verification_evidence": {"point_on_line_dist_sq": "0", "bisects_vector": True},
        "exact_computation_ref": "kernel.midpoint",
    }


def _exec_divide_segment_ratio(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    ratio = Fraction(params["ratio"])
    if ratio <= 0 or ratio >= 1:
        raise VerificationError("NON_POSITIVE_DIMENSION", "L1", f"Interior divide_segment ratio must be in (0,1), got {ratio}.")
    verify_points_distinct(a, b, "a", "b")
    with M.using(chart_metric):
        pt = _call_kernel_checked(K.divide_segment, a, b, ratio)
        ln = E.Line3.through(a, b)
        verify_point_on_line(pt, ln, chart_metric)
        ratio_ok = (pt - a) == (b - a).scale(ratio)
    if not ratio_ok:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Divided point failed exact affine ratio check.")
    return {
        "outputs": {"point": pt},
        "canonical_keys": {"point": canonical_point_key(pt)},
        "derived_constraints": [f"divide_segment_ratio={_fmt_frac(ratio)}"],
        "relations": [("collinear_on_segment", (canonical_point_key(pt), canonical_segment_key(E.Segment3.between(a, b))), True)],
        "verification_evidence": {"ratio": _fmt_frac(ratio), "affine_ratio_exact": True},
        "exact_computation_ref": "kernel.divide_segment",
    }


def _exec_triangle_centroid(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    c: E.Point3 = inputs["c"]
    verify_non_collinear(a, b, c)
    g = E.Vec3(
        (a.x + b.x + c.x) / 3,
        (a.y + b.y + c.y) / 3,
        (a.z + b.z + c.z) / 3,
    )
    pl = E.Plane3.through(a, b, c)
    verify_point_on_plane(g, pl, chart_metric)
    bary_ok = (a - g) + (b - g) + (c - g) == E.Vec3.of(0, 0, 0)
    if not bary_ok:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Centroid failed zero vector-sum invariant.")
    return {
        "outputs": {"point": g},
        "canonical_keys": {"point": canonical_point_key(g)},
        "derived_constraints": ["triangle_centroid"],
        "relations": [("point_on_plane", (canonical_point_key(g), canonical_plane_key(pl)), False)],
        "verification_evidence": {"signed_eval": "0", "zero_barycentric_sum": True},
        "exact_computation_ref": "exact.centroid",
    }


def _exec_triangle_circumcenter(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    c: E.Point3 = inputs["c"]
    verify_non_collinear(a, b, c)
    pl = E.Plane3.through(a, b, c)
    u = b - a
    v = c - a
    with M.using(chart_metric):
        g11 = M.dot(u, u)
        g12 = M.dot(u, v)
        g22 = M.dot(v, v)
        delta = g11 * g22 - g12 * g12
        if delta <= 0:
            raise VerificationError("DEGENERATE_COLLINEAR_POINTS", "L1", "Triangle is degenerate in chart metric.")
        alpha = (g22 * (g11 - g12)) / (2 * delta)
        beta = (g11 * (g22 - g12)) / (2 * delta)
        o = a + u.scale(alpha) + v.scale(beta)
        verify_point_on_plane(o, pl, chart_metric)
        r2_a = MS.distance_sq(o, a)
        r2_b = MS.distance_sq(o, b)
        r2_c = MS.distance_sq(o, c)
    if r2_a <= 0 or r2_a != r2_b or r2_a != r2_c:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Circumcenter failed exact equidistant invariant.")
    ok, ak, bk, ck = canonical_point_key(o), canonical_point_key(a), canonical_point_key(b), canonical_point_key(c)
    return {
        "outputs": {"point": o},
        "canonical_keys": {"point": ok},
        "derived_constraints": ["triangle_circumcenter"],
        "relations": [
            ("point_on_plane", (ok, canonical_plane_key(pl)), False),
            ("triangle_circumcenter_witness", (ok, *sorted((ak, bk, ck))), False),
        ],
        "verification_evidence": {"signed_eval": "0", "equidistant_r_sq": _fmt_frac(r2_a)},
        "exact_computation_ref": "metric.gram_circumcenter",
    }


def _exec_triangle_orthocenter(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    c: E.Point3 = inputs["c"]
    verify_non_collinear(a, b, c)
    pl = E.Plane3.through(a, b, c)
    u = b - a
    v = c - a
    with M.using(chart_metric):
        g11 = M.dot(u, u)
        g12 = M.dot(u, v)
        g22 = M.dot(v, v)
        delta = g11 * g22 - g12 * g12
        if delta <= 0:
            raise VerificationError("DEGENERATE_COLLINEAR_POINTS", "L1", "Triangle is degenerate in chart metric.")
        alpha = (g12 * (g22 - g12)) / delta
        beta = (g12 * (g11 - g12)) / delta
        h = a + u.scale(alpha) + v.scale(beta)
        verify_point_on_plane(h, pl, chart_metric)
        d1 = M.dot(h - a, c - b)
        d2 = M.dot(h - b, c - a)
        d3 = M.dot(h - c, b - a)
    if d1 != 0 or d2 != 0 or d3 != 0:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Orthocenter failed exact altitude orthogonality check.")
    hk, ak, bk, ck = canonical_point_key(h), canonical_point_key(a), canonical_point_key(b), canonical_point_key(c)
    return {
        "outputs": {"point": h},
        "canonical_keys": {"point": hk},
        "derived_constraints": ["triangle_orthocenter"],
        "relations": [
            ("point_on_plane", (hk, canonical_plane_key(pl)), False),
            ("triangle_orthocenter_witness", (hk, *sorted((ak, bk, ck))), False),
        ],
        "verification_evidence": {"signed_eval": "0", "altitude_dots_zero": True},
        "exact_computation_ref": "metric.gram_orthocenter",
    }


def _exec_point_reflection(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    p: E.Point3 = inputs["point"]
    center: E.Point3 = inputs["center"]
    verify_points_distinct(p, center, "point", "center")
    with M.using(chart_metric):
        img = _call_kernel_checked(K.translate, center, center - p)
        mid = _call_kernel_checked(K.midpoint, p, img)
    if mid != center:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Point reflection failed midpoint reflection invariant.")
    return {
        "outputs": {"point": img},
        "canonical_keys": {"point": canonical_point_key(img)},
        "derived_constraints": [f"point_reflection_center={canonical_point_key(center)}"],
        "relations": [],
        "verification_evidence": {"midpoint_equals_center": True},
        "exact_computation_ref": "kernel.translate(point_reflection)",
    }


def _exec_translate_point_by_vector(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    origin: E.Point3 = inputs["origin"]
    vec_a: E.Point3 = inputs["vec_from"]
    vec_b: E.Point3 = inputs["vec_to"]
    verify_points_distinct(vec_a, vec_b, "vec_from", "vec_to")
    with M.using(chart_metric):
        img = _call_kernel_checked(K.translate, origin, vec_b - vec_a)
    if (img - origin) != (vec_b - vec_a):
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Translated vector equality failed.")
    return {
        "outputs": {"point": img},
        "canonical_keys": {"point": canonical_point_key(img)},
        "derived_constraints": ["parallel_translation"],
        "relations": [],
        "verification_evidence": {"displacement_exact": True},
        "exact_computation_ref": "kernel.translate",
    }


def _exec_connect_segment(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    verify_points_distinct(a, b, "a", "b")
    seg = _call_kernel_checked(E.Segment3.between, a, b)
    with M.using(chart_metric):
        len_sq = M.norm_sq(seg.vector())
    if len_sq <= 0:
        raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Segment has non-positive squared length.")
    return {
        "outputs": {"segment": seg},
        "canonical_keys": {"segment": canonical_segment_key(seg)},
        "derived_constraints": [f"segment_length_sq={_fmt_frac(len_sq)}"],
        "relations": [],
        "verification_evidence": {"length_sq": _fmt_frac(len_sq)},
        "exact_computation_ref": "exact.Segment3.between",
    }


def _exec_line_through_points(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    verify_points_distinct(a, b, "a", "b")
    ln = _call_kernel_checked(E.Line3.through, a, b)
    ev1 = verify_point_on_line(a, ln, chart_metric)
    verify_point_on_line(b, ln, chart_metric)
    return {
        "outputs": {"line": ln},
        "canonical_keys": {"line": canonical_line_key(ln)},
        "derived_constraints": ["line_through_distinct_points"],
        "relations": [
            ("point_on_line", (canonical_point_key(a), canonical_line_key(ln)), False),
            ("point_on_line", (canonical_point_key(b), canonical_line_key(ln)), False),
        ],
        "verification_evidence": {**ev1, "two_points_incident": True},
        "exact_computation_ref": "exact.Line3.through",
    }


def _exec_line_parallel_through_point(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    ref_line: E.Line3 = inputs["line"]
    with M.using(chart_metric):
        if MS.distance_sq_point_line(pt, ref_line) == 0:
            raise VerificationError(
                "DEGENERATE_POINT_ALREADY_INCIDENT",
                "L1",
                "Anchor point already lies on reference line; parallel line is identical to original.",
            )
        par_line = _call_kernel_checked(K.line_through_point_parallel_to, pt, ref_line)
        cross_zero = par_line.direction.cross(ref_line.direction).is_zero()
    if not cross_zero:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Constructed line is not parallel to reference line.")
    return {
        "outputs": {"line": par_line},
        "canonical_keys": {"line": canonical_line_key(par_line)},
        "derived_constraints": [f"parallel_line({canonical_line_key(par_line)}, {canonical_line_key(ref_line)})"],
        "relations": [
            ("point_on_line", (canonical_point_key(pt), canonical_line_key(par_line)), False),
            ("parallel_lines", (canonical_line_key(par_line), canonical_line_key(ref_line)), True),
        ],
        "verification_evidence": {"direction_cross_zero": True, "anchor_on_new_line": True},
        "exact_computation_ref": "kernel.line_through_point_parallel_to",
    }


def _exec_plane_through_three_points(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    a: E.Point3 = inputs["a"]
    b: E.Point3 = inputs["b"]
    c: E.Point3 = inputs["c"]
    verify_non_collinear(a, b, c)
    pl = _call_kernel_checked(E.Plane3.through, a, b, c)
    verify_point_on_plane(a, pl, chart_metric)
    verify_point_on_plane(b, pl, chart_metric)
    verify_point_on_plane(c, pl, chart_metric)
    plk = canonical_plane_key(pl)
    edge_rels = [
        ("line_in_plane", (canonical_line_key(E.Line3.through(u, v)), plk), False)
        for u, v in ((a, b), (b, c), (a, c))
    ]
    return {
        "outputs": {"plane": pl},
        "canonical_keys": {"plane": plk},
        "derived_constraints": ["plane_through_noncollinear_points"],
        "relations": [
            ("point_on_plane", (canonical_point_key(a), plk), False),
            ("point_on_plane", (canonical_point_key(b), plk), False),
            ("point_on_plane", (canonical_point_key(c), plk), False),
            *edge_rels,
        ],
        "verification_evidence": {"three_points_signed_eval_zero": True},
        "exact_computation_ref": "exact.Plane3.through",
    }


def _exec_plane_through_point_parallel_plane(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    ref_pl: E.Plane3 = inputs["plane"]
    if ref_pl.signed_eval(pt) == 0:
        raise VerificationError(
            "DEGENERATE_POINT_ALREADY_INCIDENT",
            "L1",
            "Anchor point already lies on reference plane; parallel plane coincides.",
        )
    new_pl = _call_kernel_checked(K.plane_through_point_parallel_to, pt, ref_pl)
    verify_point_on_plane(pt, new_pl, chart_metric)
    with M.using(chart_metric):
        par_ok = MS.parallel_planes(new_pl, ref_pl)
    if not par_ok:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Constructed plane failed parallel_planes check.")
    return {
        "outputs": {"plane": new_pl},
        "canonical_keys": {"plane": canonical_plane_key(new_pl)},
        "derived_constraints": [f"parallel_planes({canonical_plane_key(new_pl)}, {canonical_plane_key(ref_pl)})"],
        "relations": [
            ("point_on_plane", (canonical_point_key(pt), canonical_plane_key(new_pl)), False),
            ("parallel_planes", (canonical_plane_key(new_pl), canonical_plane_key(ref_pl)), True),
        ],
        "verification_evidence": {"parallel_planes": True, "anchor_signed_eval": "0"},
        "exact_computation_ref": "kernel.plane_through_point_parallel_to",
    }


def _exec_plane_through_point_parallel_two_lines(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    l1: E.Line3 = inputs["line1"]
    l2: E.Line3 = inputs["line2"]
    n = l1.direction.cross(l2.direction)
    if n.is_zero():
        raise VerificationError(
            "NON_UNIQUE_AUXILIARY",
            "L1",
            "Two lines are parallel or coincident; plane through point parallel to both is not unique.",
        )
    pl = E.Plane3(pt, n)
    ev_pt = verify_point_on_plane(pt, pl, chart_metric)
    if pl.normal.dot(l1.direction) != 0 or pl.normal.dot(l2.direction) != 0:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Plane normal is not orthogonal to both line directions.")
    pk = canonical_point_key(pt)
    plk = canonical_plane_key(pl)
    rels: list[tuple[str, tuple[str, ...], bool]] = [("point_on_plane", (pk, plk), False)]
    for ln in (l1, l2):
        lk = canonical_line_key(ln)
        rel_name = "line_in_plane" if pl.signed_eval(ln.point) == 0 else "parallel_line_plane"
        rels.append((rel_name, (lk, plk), False))
    return {
        "outputs": {"plane": pl},
        "canonical_keys": {"plane": plk},
        "derived_constraints": [
            f"point_on_plane({pk}, {plk})",
            f"plane_parallel_dirs({canonical_line_key(l1)}, {canonical_line_key(l2)})",
        ],
        "relations": rels,
        "verification_evidence": {**ev_pt, "dot_l1": "0", "dot_l2": "0"},
        "exact_computation_ref": "exact.Plane3(point_parallel_two_lines)",
    }


def _exec_plane_through_line_parallel_line(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    host_line: E.Line3 = inputs["host_line"]
    par_line: E.Line3 = inputs["parallel_to_line"]
    n = host_line.direction.cross(par_line.direction)
    if n.is_zero():
        raise VerificationError(
            "NON_UNIQUE_AUXILIARY",
            "L1",
            "Lines are parallel or coincident; plane through one parallel to the other is not unique.",
        )
    with M.using(chart_metric):
        if not MS.skew_lines(host_line, par_line):
            raise VerificationError(
                "DEGENERATE_NON_SKEW_LINES",
                "L1",
                "Lines are coplanar (intersecting); auxiliary parallel plane does not separate skew lines.",
            )
    pl = E.Plane3(host_line.point, n)
    with M.using(chart_metric):
        par_ok = MS.parallel_line_plane(par_line, pl) and pl.normal.dot(host_line.direction) == 0
    if not par_ok or pl.signed_eval(host_line.point) != 0:
        raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Auxiliary skew-transfer plane failed containment/parallelism check.")
    return {
        "outputs": {"plane": pl},
        "canonical_keys": {"plane": canonical_plane_key(pl)},
        "derived_constraints": [
            f"line_in_plane({canonical_line_key(host_line)}, {canonical_plane_key(pl)})",
            f"parallel_line_plane({canonical_line_key(par_line)}, {canonical_plane_key(pl)})",
        ],
        "relations": [
            ("line_in_plane", (canonical_line_key(host_line), canonical_plane_key(pl)), False),
            ("parallel_line_plane", (canonical_line_key(par_line), canonical_plane_key(pl)), False),
        ],
        "verification_evidence": {"host_line_contained": True, "other_line_parallel": True},
        "exact_computation_ref": "exact.Plane3(skew_parallel_span)",
    }


def _exec_plane_through_point_perp_line(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    ln: E.Line3 = inputs["line"]
    if ln.direction.is_zero():
        raise VerificationError("DEGENERATE_COINCIDENT_POINTS", "L1", "Zero line direction.")
    with M.using(chart_metric):
        pl = _call_kernel_checked(K.plane_through_point_perpendicular_to, pt, ln)
    ev_pt = verify_point_on_plane(pt, pl, chart_metric)
    ev_orth = verify_line_perp_plane_gram(ln.direction, pl, chart_metric)
    return {
        "outputs": {"plane": pl},
        "canonical_keys": {"plane": canonical_plane_key(pl)},
        "derived_constraints": [f"perp_line_plane({canonical_line_key(ln)}, {canonical_plane_key(pl)})"],
        "relations": [
            ("point_on_plane", (canonical_point_key(pt), canonical_plane_key(pl)), False),
            ("perp_line_plane", (canonical_line_key(ln), canonical_plane_key(pl)), False),
        ],
        "verification_evidence": {**ev_pt, **ev_orth},
        "exact_computation_ref": "kernel.plane_through_point_perpendicular_to",
    }


def _exec_project_point_to_line(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    ln: E.Line3 = inputs["line"]
    with M.using(chart_metric):
        if MS.distance_sq_point_line(pt, ln) == 0:
            raise VerificationError(
                "DEGENERATE_POINT_ALREADY_INCIDENT",
                "L1",
                "Point already lies on line; auxiliary perpendicular segment is degenerate.",
            )
        foot = _call_kernel_checked(K.project_point_onto_line, pt, ln)
        verify_point_on_line(foot, ln, chart_metric)
        seg = E.Segment3.between(pt, foot)
        orth_line = E.Line3.through(pt, foot)
        ev_orth = verify_lines_perpendicular(orth_line, ln, chart_metric)
    return {
        "outputs": {"foot": foot, "segment": seg, "line": orth_line},
        "canonical_keys": {
            "foot": canonical_point_key(foot),
            "segment": canonical_segment_key(seg),
            "line": canonical_line_key(orth_line),
        },
        "derived_constraints": [f"perp_lines({canonical_line_key(orth_line)}, {canonical_line_key(ln)})"],
        "relations": [
            ("point_on_line", (canonical_point_key(foot), canonical_line_key(ln)), False),
            ("perp_lines", (canonical_line_key(orth_line), canonical_line_key(ln)), True),
            ("perp_point_line_witness", (canonical_point_key(pt), canonical_line_key(ln), canonical_point_key(foot)), False),
        ],
        "verification_evidence": {**ev_orth, "foot_on_line": True},
        "exact_computation_ref": "kernel.project_point_onto_line",
    }


def _exec_project_point_to_plane(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    pl: E.Plane3 = inputs["plane"]
    with M.using(chart_metric):
        if pl.signed_eval(pt) == 0:
            raise VerificationError(
                "DEGENERATE_POINT_ALREADY_INCIDENT",
                "L1",
                "Point already lies in plane; auxiliary altitude segment is zero.",
            )
        foot = _call_kernel_checked(K.project_point_onto_plane, pt, pl)
        verify_point_on_plane(foot, pl, chart_metric)
        seg = E.Segment3.between(pt, foot)
        orth_line = E.Line3.through(pt, foot)
        ev_orth = verify_line_perp_plane_gram(orth_line.direction, pl, chart_metric)
    return {
        "outputs": {"foot": foot, "segment": seg, "line": orth_line},
        "canonical_keys": {
            "foot": canonical_point_key(foot),
            "segment": canonical_segment_key(seg),
            "line": canonical_line_key(orth_line),
        },
        "derived_constraints": [f"perp_line_plane({canonical_line_key(orth_line)}, {canonical_plane_key(pl)})"],
        "relations": [
            ("point_on_plane", (canonical_point_key(foot), canonical_plane_key(pl)), False),
            ("perp_line_plane", (canonical_line_key(orth_line), canonical_plane_key(pl)), False),
            ("perp_point_plane_witness", (canonical_point_key(pt), canonical_plane_key(pl), canonical_point_key(foot)), False),
        ],
        "verification_evidence": {**ev_orth, "foot_on_plane": True},
        "exact_computation_ref": "kernel.project_point_onto_plane",
    }


def _exec_project_line_to_plane(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    ln: E.Line3 = inputs["line"]
    pl: E.Plane3 = inputs["plane"]
    if not isinstance(ln, E.Line3) or not isinstance(pl, E.Plane3):
        raise VerificationError(
            "MISSING_PRECONDITION",
            "L1",
            "Operator requires line3 and plane3.",
        )
    with M.using(chart_metric):
        sin_sq_in = MS.sin_sq_line_plane(ln, pl)
        if sin_sq_in == 1:
            raise VerificationError(
                "DEGENERATE_PERPENDICULAR_LINE_PROJECTION",
                "L1",
                "Line is perpendicular to plane; orthogonal projection collapses to a point.",
            )
        p_src_1 = ln.point
        p_src_2 = ln.point + ln.direction
        p1 = _call_kernel_checked(K.project_point_onto_plane, p_src_1, pl)
        p2 = _call_kernel_checked(K.project_point_onto_plane, p_src_2, pl)
        ev1 = verify_point_on_plane(p1, pl, chart_metric)
        ev2 = verify_point_on_plane(p2, pl, chart_metric)
        drop1_perp = M.plane_covector(p1 - p_src_1).cross(pl.normal).is_zero()
        drop2_perp = M.plane_covector(p2 - p_src_2).cross(pl.normal).is_zero()
        if not (drop1_perp and drop2_perp):
            raise VerificationError(
                "UNVERIFIED_CONSTRUCTION",
                "L2",
                "Projection drop directions are not orthogonal to target plane in chart metric.",
            )
        if p1 == p2:
            raise VerificationError(
                "DEGENERATE_PERPENDICULAR_LINE_PROJECTION",
                "L1",
                "Line is perpendicular to plane; orthogonal projection collapses to a point.",
            )
        proj_ln = E.Line3.through(p1, p2)
        sin_sq_out = MS.sin_sq_line_plane(proj_ln, pl)
        if sin_sq_out != 0:
            raise VerificationError(
                "UNVERIFIED_CONSTRUCTION",
                "L2",
                "Projected line fails incidence in target plane.",
            )
    lnk = canonical_line_key(ln)
    plk = canonical_plane_key(pl)
    proj_k = canonical_line_key(proj_ln)
    return {
        "outputs": {"line": proj_ln},
        "canonical_keys": {"line": proj_k},
        "derived_constraints": [
            f"line_in_plane({proj_k}, {plk})",
            f"line_plane_projection_witness({lnk}, {plk}, {proj_k})",
        ],
        "relations": [
            ("line_in_plane", (proj_k, plk), False),
            ("line_plane_projection_witness", (lnk, plk, proj_k), False),
        ],
        "verification_evidence": {
            "p1_on_plane": ev1,
            "p2_on_plane": ev2,
            "projection_direction_perp_plane": True,
            "proj_line_in_plane": True,
            "sin_sq_input_line_plane": _fmt_frac(sin_sq_in),
            "sin_sq_proj_plane": _fmt_frac(sin_sq_out),
        },
        "exact_computation_ref": "kernel.project_point_onto_plane(line_endpoints)",
    }


def _exec_line_perp_plane_through_point(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    pt: E.Point3 = inputs["point"]
    pl: E.Plane3 = inputs["plane"]
    with M.using(chart_metric):
        axis_dir = M.normal_vector(pl.normal)
        if axis_dir.is_zero():
            raise VerificationError("DEGENERATE_UNDEFINED_PLANE", "L1", "Plane normal is zero.")
        axis = E.Line3(pt, axis_dir)
        ev_pt = verify_point_on_line(pt, axis, chart_metric)
        ev_orth = verify_line_perp_plane_gram(axis.direction, pl, chart_metric)
    pk = canonical_point_key(pt)
    plk = canonical_plane_key(pl)
    lk = canonical_line_key(axis)
    return {
        "outputs": {"line": axis},
        "canonical_keys": {"line": lk},
        "derived_constraints": [f"point_on_line({pk}, {lk})", f"perp_line_plane({lk}, {plk})"],
        "relations": [
            ("point_on_line", (pk, lk), False),
            ("perp_line_plane", (lk, plk), False),
        ],
        "verification_evidence": {**ev_pt, **ev_orth},
        "exact_computation_ref": "metric.normal_vector",
    }


def _exec_circumscribed_sphere_polyhedron(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    poly: S.Polyhedron = inputs["solid"]
    axis: E.Line3 = inputs["axis"]
    edge_a: E.Point3 = inputs["edge_a"]
    edge_b: E.Point3 = inputs["edge_b"]
    primitive_chain = bool(params.get("primitive_chain"))
    verify_points_distinct(edge_a, edge_b, "edge_a", "edge_b")
    with M.using(chart_metric):
        mid = K.midpoint(edge_a, edge_b)
        eln = E.Line3.through(edge_a, edge_b)
        bis_pl = K.plane_through_point_perpendicular_to(mid, eln)
        try:
            center = K.intersect_line_plane(axis, bis_pl)
        except E.GeometryError as exc:
            raise VerificationError(
                "NO_CIRCUMSCRIBED_SPHERE",
                "L1",
                f"Axis does not intersect perpendicular bisector plane of edge: {exc}",
            ) from exc
        if primitive_chain:
            if inputs.get("midpoint") != mid:
                raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Supplied edge midpoint disagrees with exact midpoint.")
            in_bis = inputs.get("bisector_plane")
            if inputs.get("center") != center:
                raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Supplied sphere center disagrees with axis-bisector intersection.")
            verify_point_on_line(center, axis, chart_metric)
            if in_bis is None:
                # A midpoint lying on the axis is itself the centre (equidistant from the base vertices via the axis and
                # from both ends of its segment); the bisector plane adds nothing to the chain.
                if center != mid:
                    raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Without a bisector plane the centre must be the on-axis edge midpoint.")
            else:
                if canonical_plane_key(in_bis) != canonical_plane_key(bis_pl):
                    raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Supplied perpendicular bisector plane disagrees with edge bisector.")
                verify_point_on_plane(center, in_bis, chart_metric)
        if not poly.vertices:
            raise VerificationError("DEGENERATE_COINCIDENT_POINTS", "L1", "Polyhedron has no vertices.")
        r_sq = MS.distance_sq(center, poly.vertices[0])
        if r_sq <= 0:
            raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Circumscribed sphere radius squared must be positive.")
        for idx, v in enumerate(poly.vertices):
            d_sq = MS.distance_sq(center, v)
            if d_sq != r_sq:
                raise VerificationError(
                    "NO_CIRCUMSCRIBED_SPHERE",
                    "L2",
                    f"Vertex[{idx}] distance_sq={d_sq} disagrees with r_sq={r_sq}; polyhedron is not inscribable in a sphere.",
                )
    sw = SphereWitness(center=center, radius_sq=r_sq, rim_point=poly.vertices[0], vertex_count=len(poly.vertices))
    ck = canonical_point_key(center)
    bk = canonical_plane_key(bis_pl)
    sk = canonical_sphere_key(center, r_sq)
    if primitive_chain:
        return {
            "outputs": {"sphere": sw},
            "canonical_keys": {"sphere": sk},
            "derived_constraints": [f"circumscribed_sphere({ck}, r_sq={_fmt_frac(r_sq)})"],
            "relations": [("circumscribed_sphere_witness", (ck, sk), False)],
            "verification_evidence": {
                "vertex_count": len(poly.vertices),
                "r_sq": _fmt_frac(r_sq),
                "all_vertices_equidistant": True,
                "primitive_chain": True,
            },
            "exact_computation_ref": "metric.circumscribed_sphere_certification(primitive_chain)",
        }
    return {
        "outputs": {"center": center, "bisector_plane": bis_pl, "sphere": sw},
        "canonical_keys": {"center": ck, "bisector_plane": bk, "sphere": sk},
        "derived_constraints": [f"circumscribed_sphere({ck}, r_sq={_fmt_frac(r_sq)})"],
        "relations": [("circumscribed_sphere_witness", (ck, sk), False)],
        "verification_evidence": {
            "vertex_count": len(poly.vertices),
            "r_sq": _fmt_frac(r_sq),
            "all_vertices_equidistant": True,
        },
        "exact_computation_ref": "kernel.intersect_line_plane(axis, edge_bisector)",
    }


def _exec_common_perpendicular_skew_lines(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    ln1: E.Line3 = inputs["line1"]
    ln2: E.Line3 = inputs["line2"]
    with M.using(chart_metric):
        if not MS.skew_lines(ln1, ln2):
            raise VerificationError("DEGENERATE_NON_SKEW_LINES", "L1", "Lines are not skew; unique common perpendicular segment does not exist.")
        p1, p2 = _call_kernel_checked(K.common_perpendicular_feet, ln1, ln2)
        verify_point_on_line(p1, ln1, chart_metric)
        verify_point_on_line(p2, ln2, chart_metric)
        seg = E.Segment3.between(p1, p2)
        comm_line = E.Line3.through(p1, p2)
        ev1 = verify_lines_perpendicular(comm_line, ln1, chart_metric)
        ev2 = verify_lines_perpendicular(comm_line, ln2, chart_metric)
    return {
        "outputs": {"foot1": p1, "foot2": p2, "segment": seg, "line": comm_line},
        "canonical_keys": {
            "foot1": canonical_point_key(p1),
            "foot2": canonical_point_key(p2),
            "segment": canonical_segment_key(seg),
            "line": canonical_line_key(comm_line),
        },
        "derived_constraints": [
            f"perp_lines({canonical_line_key(comm_line)}, {canonical_line_key(ln1)})",
            f"perp_lines({canonical_line_key(comm_line)}, {canonical_line_key(ln2)})",
        ],
        "relations": [
            ("point_on_line", (canonical_point_key(p1), canonical_line_key(ln1)), False),
            ("point_on_line", (canonical_point_key(p2), canonical_line_key(ln2)), False),
            ("common_perpendicular_witness", (*sorted((canonical_line_key(ln1), canonical_line_key(ln2))), canonical_segment_key(seg)), False),
        ],
        "verification_evidence": {"perp_line1": ev1, "perp_line2": ev2},
        "exact_computation_ref": "kernel.common_perpendicular_feet",
    }


def _exec_intersect_coplanar_lines(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    ln1: E.Line3 = inputs["line1"]
    ln2: E.Line3 = inputs["line2"]
    with M.using(chart_metric):
        pt = _call_kernel_checked(K.intersect_line_line, ln1, ln2)
        ev1 = verify_point_on_line(pt, ln1, chart_metric)
        ev2 = verify_point_on_line(pt, ln2, chart_metric)
    return {
        "outputs": {"point": pt},
        "canonical_keys": {"point": canonical_point_key(pt)},
        "derived_constraints": [f"intersection_point({canonical_line_key(ln1)}, {canonical_line_key(ln2)})"],
        "relations": [
            ("point_on_line", (canonical_point_key(pt), canonical_line_key(ln1)), False),
            ("point_on_line", (canonical_point_key(pt), canonical_line_key(ln2)), False),
            ("intersecting_lines_witness", (canonical_line_key(ln1), canonical_line_key(ln2), canonical_point_key(pt)), True),
        ],
        "verification_evidence": {"on_line1": ev1, "on_line2": ev2},
        "exact_computation_ref": "kernel.intersect_line_line",
    }


def _exec_intersect_line_plane(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    ln: E.Line3 = inputs["line"]
    pl: E.Plane3 = inputs["plane"]
    if not isinstance(ln, E.Line3) or not isinstance(pl, E.Plane3):
        raise VerificationError(
            "MISSING_PRECONDITION",
            "L1",
            "Operator requires line3 and plane3.",
        )
    with M.using(chart_metric):
        pt = _call_kernel_checked(K.intersect_line_plane, ln, pl)
        ev1 = verify_point_on_line(pt, ln, chart_metric)
        ev2 = verify_point_on_plane(pt, pl, chart_metric)
    return {
        "outputs": {"point": pt},
        "canonical_keys": {"point": canonical_point_key(pt)},
        "derived_constraints": [f"intersect_line_plane({canonical_line_key(ln)}, {canonical_plane_key(pl)})"],
        "relations": [
            ("point_on_line", (canonical_point_key(pt), canonical_line_key(ln)), False),
            ("point_on_plane", (canonical_point_key(pt), canonical_plane_key(pl)), False),
            ("line_plane_intersection_witness", (canonical_line_key(ln), canonical_plane_key(pl), canonical_point_key(pt)), False),
        ],
        "verification_evidence": {"on_line": ev1, "on_plane": ev2},
        "exact_computation_ref": "kernel.intersect_line_plane",
    }


def _exec_intersect_planes(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    p1: E.Plane3 = inputs["plane1"]
    p2: E.Plane3 = inputs["plane2"]
    with M.using(chart_metric):
        edge = _call_kernel_checked(K.intersect_plane_plane, p1, p2)
        ev1 = verify_point_on_plane(edge.point, p1, chart_metric)
        ev2 = verify_point_on_plane(edge.point, p2, chart_metric)
        if p1.normal.dot(edge.direction) != 0 or p2.normal.dot(edge.direction) != 0:
            raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Intersection direction does not lie in both planes.")
    return {
        "outputs": {"line": edge},
        "canonical_keys": {"line": canonical_line_key(edge)},
        "derived_constraints": [f"intersection_line({canonical_plane_key(p1)}, {canonical_plane_key(p2)})"],
        "relations": [
            ("line_in_plane", (canonical_line_key(edge), canonical_plane_key(p1)), False),
            ("line_in_plane", (canonical_line_key(edge), canonical_plane_key(p2)), False),
            ("planes_intersection_line", (*sorted((canonical_plane_key(p1), canonical_plane_key(p2))), canonical_line_key(edge)), False),
        ],
        "verification_evidence": {"anchor_on_p1": ev1, "anchor_on_p2": ev2, "direction_in_both_planes": True},
        "exact_computation_ref": "kernel.intersect_plane_plane",
    }


def _exec_polyhedron_plane_section(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    poly: S.Polyhedron = inputs["solid"]
    pl: E.Plane3 = inputs["plane"]
    with M.using(chart_metric):
        sec = _call_kernel_checked(S.cross_section, poly, pl)
        if len(sec.polygon) < 3:
            raise VerificationError("DEGENERATE_COLLINEAR_POINTS", "L1", "Section polygon has fewer than 3 distinct vertices.")
        for v in sec.polygon:
            verify_point_on_plane(v, pl, chart_metric)
        area_ex = MS.area_section(sec)
    if area_ex == 0:
        raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Section polygon has zero area.")
    return {
        "outputs": {"section": sec},
        "canonical_keys": {"section": canonical_polygon_key(sec.polygon, kind="sec")},
        "derived_constraints": [f"closed_section({len(sec.polygon)}_vertices)"],
        "relations": [("section_of_solid_plane", (canonical_plane_key(pl),), False)],
        "verification_evidence": {"vertex_count": len(sec.polygon), "all_vertices_signed_eval_zero": True, "area": R.display(area_ex)},
        "exact_computation_ref": "section.cross_section",
    }


def _exec_deduce_line_perp_plane_two_lines(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    ln: E.Line3 = inputs["line"]
    d1_line: E.Line3 = inputs["planar_line1"]
    d2_line: E.Line3 = inputs["planar_line2"]
    pl: E.Plane3 = inputs["plane"]
    cert = verify_two_lines_deductive_perp_plane(
        ln.direction,
        d1_line.direction,
        d2_line.direction,
        pl,
        chart_metric,
    )
    gram_cert = verify_line_perp_plane_gram(ln.direction, pl, chart_metric)
    anchor_pt: E.Point3 | None = inputs.get("anchor_on_plane")
    extra_rels: list[tuple[str, tuple[str, ...], bool]] = [
        ("perp_line_plane", (canonical_line_key(ln), canonical_plane_key(pl)), False),
    ]
    if anchor_pt is not None and pl.signed_eval(anchor_pt) == 0 and canonical_point_key(anchor_pt) != canonical_point_key(ln.point):
        from_pt = ln.point if pl.signed_eval(ln.point) != 0 else (ln.point + ln.direction)
        if pl.signed_eval(from_pt) != 0:
            extra_rels.append(
                ("perp_point_plane_witness", (canonical_point_key(from_pt), canonical_plane_key(pl), canonical_point_key(anchor_pt)), False)
            )
    return {
        "outputs": {},
        "canonical_keys": {},
        "derived_constraints": [f"deduced_perp_line_plane({canonical_line_key(ln)}, {canonical_plane_key(pl)})"],
        "relations": extra_rels,
        "verification_evidence": {**cert, **gram_cert},
        "exact_computation_ref": "certificates.certify_deductive_line_plane_perpendicularity",
    }


def _exec_construct_dihedral_linear_angle(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    p1: E.Plane3 = inputs["plane1"]
    p2: E.Plane3 = inputs["plane2"]
    edge: E.Line3 = inputs["edge"]
    vertex: E.Point3 | None = inputs.get("vertex")
    with M.using(chart_metric):
        if MS.parallel_planes(p1, p2):
            raise VerificationError("DEGENERATE_PARALLEL_NO_INTERSECTION", "L1", "Parallel/coincident planes lack a dihedral edge.")
        anchor = vertex if vertex is not None else edge.point
        verify_point_on_line(anchor, edge, chart_metric)
        perp_plane = _call_kernel_checked(K.plane_through_point_perpendicular_to, anchor, edge)
        ray1 = _call_kernel_checked(K.intersect_plane_plane, p1, perp_plane)
        ray2 = _call_kernel_checked(K.intersect_plane_plane, p2, perp_plane)
        cert = verify_dihedral_linear_angle(edge, ray1, ray2, p1, p2, anchor, chart_metric)
    return {
        "outputs": {"ray1": ray1, "ray2": ray2, "perp_plane": perp_plane},
        "canonical_keys": {
            "ray1": canonical_line_key(ray1),
            "ray2": canonical_line_key(ray2),
            "perp_plane": canonical_plane_key(perp_plane),
        },
        "derived_constraints": [f"dihedral_linear_angle(cos_sq={cert['cos_sq']})"],
        "relations": [
            (
                "dihedral_linear_angle_witness",
                (*sorted((canonical_plane_key(p1), canonical_plane_key(p2))), *sorted((canonical_line_key(ray1), canonical_line_key(ray2)))),
                False,
            ),
        ],
        "verification_evidence": cert,
        "exact_computation_ref": "kernel.intersect_plane_plane(dihedral_linear_angle)",
    }


def _exec_deduce_parallel_line_plane_transfer(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    ln: E.Line3 = inputs["line"]
    pl: E.Plane3 = inputs["plane"]
    if not isinstance(ln, E.Line3) or not isinstance(pl, E.Plane3):
        raise VerificationError(
            "MISSING_PRECONDITION",
            "L1",
            "Operator requires line3 and plane3.",
        )
    pt: E.Point3 = inputs["sample_point"]
    verify_point_on_line(pt, ln, chart_metric)
    with M.using(chart_metric):
        if not MS.parallel_line_plane(ln, pl):
            raise VerificationError("IMPOSSIBLE_PERPENDICULARITY", "L2", "Line is not parallel to plane; distance cannot transfer.")
        if pl.signed_eval(pt) == 0:
            raise VerificationError("DEGENERATE_CONTAINED_INFINITE_INTERSECTION", "L1", "Line is contained inside plane (distance=0).")
    return {
        "outputs": {},
        "canonical_keys": {},
        "derived_constraints": [f"parallel_line_plane_transfer({canonical_line_key(ln)}, {canonical_plane_key(pl)})"],
        "relations": [
            ("parallel_line_plane", (canonical_line_key(ln), canonical_plane_key(pl)), False),
            ("distance_transfer_line_to_point", (canonical_line_key(ln), canonical_plane_key(pl), canonical_point_key(pt)), False),
        ],
        "verification_evidence": {"normal_dot_direction_zero": True, "sample_point_off_plane": True},
        "exact_computation_ref": "measure.parallel_line_plane",
    }


def _exec_deduce_planar_perp_from_perp_plane(
    inputs: dict[str, Any],
    params: dict[str, Any],
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    perp_ln: E.Line3 = inputs["perp_line"]
    in_ln: E.Line3 = inputs["line_in_plane"]
    host_pl: E.Plane3 = inputs["host_plane"]
    with M.using(chart_metric):
        ev_pl = verify_line_perp_plane_gram(perp_ln.direction, host_pl, chart_metric)
        if host_pl.normal.dot(in_ln.direction) != 0:
            raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Second line does not lie parallel to / inside host plane.")
        ev_ln = verify_lines_perpendicular(perp_ln, in_ln, chart_metric)
    return {
        "outputs": {},
        "canonical_keys": {},
        "derived_constraints": [f"deduced_perp_lines({canonical_line_key(perp_ln)}, {canonical_line_key(in_ln)})"],
        "relations": [("perp_lines", (canonical_line_key(perp_ln), canonical_line_key(in_ln)), True)],
        "verification_evidence": {"line_perp_host_plane": ev_pl, "exact_lines_perp": ev_ln},
        "exact_computation_ref": "exact.perp_plane_implies_perp_line",
    }


def _solve_3x3_fraction_local(rows: list[list[Fraction]], rhs: list[Fraction]) -> tuple[list[Fraction] | None, int]:
    mat = [[Fraction(x) for x in r] + [Fraction(b)] for r, b in zip(rows, rhs)]
    rank = 0
    for col in range(3):
        piv = next((r for r in range(col, 3) if mat[r][col] != 0), None)
        if piv is None:
            continue
        mat[col], mat[piv] = mat[piv], mat[col]
        inv = Fraction(1, 1) / mat[col][col]
        mat[col] = [x * inv for x in mat[col]]
        for r in range(3):
            if r != col and mat[r][col] != 0:
                fac = mat[r][col]
                mat[r] = [mat[r][c] - fac * mat[col][c] for c in range(4)]
        rank += 1
    if rank < 3:
        return None, rank
    return [mat[i][3] for i in range(3)], rank


def _point_strictly_inside_convex_face(pt: E.Vec3, face: tuple[E.Vec3, ...]) -> bool:
    if len(face) < 3 or E.Plane3.through(face[0], face[1], face[2]).signed_eval(pt) != 0:
        return False
    ref_cross: E.Vec3 | None = None
    k = len(face)
    zero_vec = E.Vec3(Fraction(0), Fraction(0), Fraction(0))
    for i in range(k):
        ei = face[(i + 1) % k] - face[i]
        pi = pt - face[i]
        c = ei.cross(pi)
        if c.is_zero():
            return False
        if ref_cross is None:
            ref_cross = c
        elif c.cross(ref_cross) != zero_vec or c.dot(ref_cross) <= 0:
            return False
    return True


def _exec_inscribed_sphere_polyhedron(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    sol = inputs.get("solid")
    if not isinstance(sol, S.Polyhedron):
        raise VerificationError("MISSING_PRECONDITION", "L2", "inscribed_sphere_polyhedron requires solid Polyhedron.")
    verts = tuple(sol.vertices)
    if len(verts) < 4 or len(sol.faces) < 4:
        raise VerificationError("DEGENERATE_SOLID", "L2", "Polyhedron requires >= 4 vertices and >= 4 faces for an inscribed sphere.")
    interior_pt = E.Vec3(
        sum((v.x for v in verts), Fraction(0)) / len(verts),
        sum((v.y for v in verts), Fraction(0)) / len(verts),
        sum((v.z for v in verts), Fraction(0)) / len(verts),
    )
    faces = tuple(tuple(verts[idx] for idx in f) for f in sol.faces)
    face_planes: list[tuple[E.Plane3, Fraction, int]] = []
    with M.using(m):
        for f_pts in faces:
            if len(f_pts) < 3:
                raise VerificationError("DEGENERATE_SOLID", "L2", "Polyhedron face has < 3 vertices.")
            pl = E.Plane3.through(f_pts[0], f_pts[1], f_pts[2])
            for pt in f_pts[3:]:
                if pl.signed_eval(pt) != 0:
                    raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Polyhedron face vertices are non-coplanar.")
            s_in = pl.signed_eval(interior_pt)
            if s_in == 0:
                raise VerificationError("DEGENERATE_SOLID", "L2", "Polyhedron is flat at vertex centroid.")
            sign = 1 if s_in > 0 else -1
            d_sq_in = MS.distance_sq_point_plane(interior_pt, pl)
            n_dual_sq = Fraction(s_in * s_in, d_sq_in)
            face_planes.append((pl, n_dual_sq, sign))

    n0_sq = face_planes[0][1]
    ratios: list[Fraction] = []
    for _, n_sq, _ in face_planes:
        q = Fraction(n_sq, n0_sq)
        rad = R.sqrt_rational(q)
        if isinstance(rad, Fraction):
            ratios.append(rad)
        elif isinstance(rad, R.Radical) and rad.can == 1:
            ratios.append(Fraction(rad.he))
        else:
            raise VerificationError(
                "EXACT_DOMAIN_EXCEEDED",
                "L2",
                "Face normal metric norm ratios are irrational; polyhedron incenter lies outside Q^3.",
            )

    p0_ref = face_planes[0][0].point
    n0 = face_planes[0][0].normal
    s0 = face_planes[0][2]
    rhs0 = Fraction(s0) * n0.dot(p0_ref)

    center_vec: E.Vec3 | None = None
    for idxs in itertools.combinations(range(1, len(face_planes)), 3):
        r_mat, r_vec = [], []
        for idx in idxs:
            pl_i, _, s_i = face_planes[idx]
            ri = ratios[idx]
            ni = pl_i.normal
            r_mat.append([
                Fraction(s_i) * ni.x - ri * Fraction(s0) * n0.x,
                Fraction(s_i) * ni.y - ri * Fraction(s0) * n0.y,
                Fraction(s_i) * ni.z - ri * Fraction(s0) * n0.z,
            ])
            r_vec.append(Fraction(s_i) * ni.dot(pl_i.point) - ri * rhs0)
        sol_vec, _rank = _solve_3x3_fraction_local(r_mat, r_vec)
        if sol_vec is not None:
            center_vec = E.Vec3(*sol_vec)
            break

    if center_vec is None:
        raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Bisector planes of polyhedron faces do not intersect at a unique point.")

    with M.using(m):
        dists_sq: list[Fraction] = []
        rim_pt: E.Vec3 | None = None
        for f_pts, (pl_i, _, s_i) in zip(faces, face_planes):
            if pl_i.signed_eval(center_vec) * s_i <= 0:
                raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Solved incenter does not lie strictly in polyhedron interior.")
            dists_sq.append(MS.distance_sq_point_plane(center_vec, pl_i))
            hi = K.project_point_onto_plane(center_vec, pl_i)
            if not _point_strictly_inside_convex_face(hi, f_pts):
                raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Tangent projection onto polyhedron face falls outside finite face interior.")
            if rim_pt is None:
                rim_pt = hi

    if len(set(dists_sq)) != 1 or dists_sq[0] <= 0 or rim_pt is None:
        raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Polyhedron faces are not equidistant from solved incenter.")

    r_sq = dists_sq[0]
    sph = SphereWitness(center=center_vec, radius_sq=r_sq, rim_point=rim_pt, vertex_count=len(verts), sphere_kind="inscribed")
    ck = canonical_point_key(center_vec)
    sk = canonical_sphere_key(center_vec, r_sq)
    rels = [("inscribed_sphere_witness", (ck, sk), False)]
    return {
        "outputs": {"center": center_vec, "sphere": sph},
        "canonical_keys": {"center": ck, "sphere": sk},
        "relations": rels,
        "derived_constraints": [f"inscribed_sphere_witness({ck},{sk})"],
        "verification_evidence": {
            "inscribed_sphere_verified": True,
            "face_count": len(faces),
            "r_sq": _fmt_frac(r_sq),
        },
        "exact_computation_ref": "measure.distance_sq_point_plane + interior_convex_face_contact",
    }


def _exec_sphere_plane_intersection(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    sph = inputs.get("sphere")
    pl = inputs.get("plane")
    if not isinstance(sph, SphereWitness) or not isinstance(pl, E.Plane3):
        raise VerificationError("MISSING_PRECONDITION", "L2", "sphere_plane_intersection requires sphere3 and plane3.")
    if sph.radius_sq <= 0:
        raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Sphere radius^2 must be positive.")
    with M.using(m):
        d_sq = MS.distance_sq_point_plane(sph.center, pl)
        if d_sq > sph.radius_sq:
            raise VerificationError("DEGENERATE_DISJOINT_NO_INTERSECTION", "L2", f"d^2={d_sq} > R^2={sph.radius_sq}: plane misses sphere.")
        if d_sq == sph.radius_sq:
            raise VerificationError("DEGENERATE_TANGENCY_NOT_CIRCLE", "L2", "d^2 == R^2: plane is tangent to sphere at a single point, not a circle.")
        foot = K.project_point_onto_plane(sph.center, pl)
    r_circ_sq = sph.radius_sq - d_sq
    circ = Circle3Witness(center=foot, radius_sq=r_circ_sq, normal=pl.normal, rim_point=None)
    sk = canonical_sphere_key(sph.center, sph.radius_sq)
    plk = canonical_plane_key(pl)
    fk = canonical_point_key(foot)
    ck = canonical_circle_key(foot, r_circ_sq, pl.normal)
    rels = [
        ("point_on_plane", (fk, plk), False),
        ("sphere_plane_circle_witness", (sk, plk, fk, ck), False),
    ]
    return {
        "outputs": {"foot": foot, "circle": circ},
        "canonical_keys": {"foot": fk, "circle": ck},
        "relations": rels,
        "derived_constraints": [f"sphere_plane_circle_witness({sk},{plk},{fk},{ck})"],
        "verification_evidence": {
            "sphere_plane_secant": True,
            "d_sq": _fmt_frac(d_sq),
            "radius_sq": _fmt_frac(sph.radius_sq),
            "circle_radius_sq": _fmt_frac(r_circ_sq),
        },
        "exact_computation_ref": "kernel.project_point_onto_plane + measure.distance_sq_point_plane",
    }


def _exec_sphere_plane_tangency(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    sph = inputs.get("sphere")
    pl = inputs.get("plane")
    if not isinstance(sph, SphereWitness) or not isinstance(pl, E.Plane3):
        raise VerificationError("MISSING_PRECONDITION", "L2", "sphere_plane_tangency requires sphere3 and plane3.")
    if sph.radius_sq <= 0:
        raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Sphere radius^2 must be positive.")
    with M.using(m):
        d_sq = MS.distance_sq_point_plane(sph.center, pl)
        if d_sq > sph.radius_sq:
            raise VerificationError("DEGENERATE_DISJOINT_NO_INTERSECTION", "L2", f"d^2={d_sq} > R^2={sph.radius_sq}: plane is disjoint from sphere.")
        if d_sq < sph.radius_sq:
            raise VerificationError("IMPOSSIBLE_TANGENCY", "L2", f"d^2={d_sq} < R^2={sph.radius_sq}: plane cuts sphere in a circle, not tangent.")
        foot = K.project_point_onto_plane(sph.center, pl)
    seg = E.Segment3.between(sph.center, foot)
    ln = E.Line3.through(sph.center, foot)
    sk = canonical_sphere_key(sph.center, sph.radius_sq)
    plk = canonical_plane_key(pl)
    fk = canonical_point_key(foot)
    segk = canonical_segment_key(seg)
    lnk = canonical_line_key(ln)
    rels = [
        ("point_on_plane", (fk, plk), False),
        ("perp_line_plane", (lnk, plk), False),
        ("perp_point_plane_witness", (canonical_point_key(sph.center), plk, fk), False),
        ("sphere_plane_tangent_witness", (sk, plk, fk), False),
    ]
    return {
        "outputs": {"foot": foot, "segment": seg, "line": ln},
        "canonical_keys": {"foot": fk, "segment": segk, "line": lnk},
        "relations": rels,
        "derived_constraints": [f"sphere_plane_tangent_witness({sk},{plk},{fk})"],
        "verification_evidence": {
            "sphere_plane_tangent": True,
            "d_sq": _fmt_frac(d_sq),
            "radius_sq": _fmt_frac(sph.radius_sq),
        },
        "exact_computation_ref": "kernel.project_point_onto_plane + measure.distance_sq_point_plane",
    }


def _is_euclidean_metric_or_none(m: M.Metric | None) -> bool:
    if m is None:
        return True
    eye = ((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))
    return m.g == eye


def _exec_curved_solid_plane_section(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    cs_w = inputs.get("curved_solid")
    pl = inputs.get("plane")
    if not isinstance(cs_w, CurvedSolidWitness) or not isinstance(pl, E.Plane3):
        raise VerificationError("MISSING_PRECONDITION", "L2", "curved_solid_plane_section requires curved_solid3 and plane3.")
    if not _is_euclidean_metric_or_none(m):
        raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "curved_solid_plane_section requires orthonormal Euclidean chart metric.")
    try:
        solid = _make_cv_solid(cs_w)
        with M.using(m):
            sec_fields = CV.intersect_plane_curved_planar_section(solid, pl)
    except E.GeometryError as exc:
        code = getattr(exc, "code", "")
        if code == CV.ERR_KHOI_CONG_HONG:
            raise VerificationError("DEGENERATE_SOLID", "L2", str(exc)) from exc
        if code == CV.ERR_TIEP_XUC:
            raise VerificationError("DEGENERATE_POINT_SECTION", "L2", str(exc)) from exc
        if code == CV.ERR_TIEP_XUC_DUONG_SINH:
            raise VerificationError("DEGENERATE_TANGENT_GENERATRIX", "L2", str(exc)) from exc
        if code == CV.ERR_KHONG_CAT:
            raise VerificationError("DEGENERATE_DISJOINT_NO_INTERSECTION", "L2", str(exc)) from exc
        if code in (CV.ERR_ELIP_CAT_DAY, CV.ERR_CONIC_PARABOL, CV.ERR_CONIC_HYPERBOL, CV.ERR_ELIP_NGOAI_BAO_DONG):
            raise VerificationError("UNSUPPORTED_CLIPPED_OR_OPEN_CONIC", "L2", str(exc)) from exc
        raise VerificationError("UNSUPPORTED_OPERATOR", "L2", str(exc)) from exc

    sec_w = CurvedSectionWitness(solid_kind=cs_w.kind, **sec_fields)

    csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
    plk = canonical_plane_key(pl)
    seck = canonical_curved_section_key(sec_w)
    rels = [("curved_section_witness", (csk, plk, seck), False)]
    return {
        "outputs": {"section": sec_w},
        "canonical_keys": {"section": seck},
        "relations": rels,
        "derived_constraints": [f"curved_section_witness({csk},{plk},{seck})"],
        "verification_evidence": {
            "curved_section_verified": True,
            "solid_kind": cs_w.kind,
            "section_type": sec_w.section_type,
        },
        "exact_computation_ref": "geometry.curved finite cone/cylinder exact section",
    }


def _make_cv_solid(cs_w: CurvedSolidWitness) -> CV.CurvedSolid:
    """Instantiate authoritative `geometry.curved.CurvedSolid` from exact witness."""
    if cs_w.apex_or_top is not None:
        return CV.CurvedSolid(kind=cs_w.kind, anchor=cs_w.anchor, apex_or_top=cs_w.apex_or_top, radius_sq_khai=cs_w.radius_sq)
    return CV.CurvedSolid(kind=cs_w.kind, anchor=cs_w.anchor, apex_or_top=None, radius_sq_khai=cs_w.radius_sq, height_sq_khai=cs_w.height_sq)


def _curved_solid_height_sq(cs_w: CurvedSolidWitness, m: M.Metric | None) -> Fraction:
    if cs_w.apex_or_top is not None:
        with M.using(m):
            return M.norm_sq(cs_w.apex_or_top - cs_w.anchor)
    if cs_w.height_sq is not None:
        return cs_w.height_sq
    raise VerificationError("MISSING_PRECONDITION", "L2", "Curved solid lacks axis endpoint and height^2.")


def _exec_circumscribed_sphere_cone(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    cs_w = inputs.get("curved_solid")
    if not isinstance(cs_w, CurvedSolidWitness) or cs_w.apex_or_top is None:
        raise VerificationError("MISSING_PRECONDITION", "L2", "circumscribed_sphere_cone requires an axial curved_solid3 with apex.")
    kc = CV.KHOI_CONG.get(cs_w.kind)
    if kc is None or kc.vai_dinh != "đỉnh":
        raise VerificationError("MISSING_PRECONDITION", "L2", "circumscribed_sphere_cone requires a right circular cone (apex-bearing curved solid).")
    if not _is_euclidean_metric_or_none(m):
        raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "circumscribed_sphere_cone requires orthonormal Euclidean metric.")
    axis = cs_w.apex_or_top - cs_w.anchor
    with M.using(m):
        h_sq = M.norm_sq(axis)
        r_sq = cs_w.radius_sq
        if h_sq <= 0 or r_sq <= 0:
            raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Cone radius^2 and height^2 must be positive.")
        # Axial center solving ||center - apex||^2 = ||center - base_center||^2 + r^2.
        t = (h_sq - r_sq) / (Fraction(2) * h_sq)
        center = cs_w.anchor + axis.scale(t)
        r_sph_sq = ((h_sq + r_sq) * (h_sq + r_sq)) / (Fraction(4) * h_sq)
        d_apex = MS.distance_sq(center, cs_w.apex_or_top)
        d_rim = MS.distance_sq(center, cs_w.anchor) + r_sq
        if r_sph_sq <= 0 or d_apex != r_sph_sq or d_rim != r_sph_sq:
            raise VerificationError("NO_CIRCUMSCRIBED_SPHERE", "L2", "Equidistance check failed on cone circumscribed sphere.")
    regime = "inside_axis" if Fraction(0) < t < Fraction(1) else ("base_center" if t == 0 else "below_base_outside")
    sph = SphereWitness(center=center, radius_sq=r_sph_sq, rim_point=cs_w.apex_or_top, vertex_count=0, sphere_kind="circumscribed")
    csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
    ck = canonical_point_key(center)
    sk = canonical_sphere_key(center, r_sph_sq)
    rels = [("circumscribed_sphere_cone_witness", (csk, ck, sk), False)]
    return {
        "outputs": {"center": center, "sphere": sph},
        "canonical_keys": {"center": ck, "sphere": sk},
        "relations": rels,
        "derived_constraints": [f"circumscribed_sphere_cone_witness({csk},{ck},{sk})"],
        "verification_evidence": {
            "circumscribed_sphere_cone_verified": True,
            "h_sq": _fmt_frac(h_sq),
            "r_sq": _fmt_frac(r_sq),
            "sphere_radius_sq": _fmt_frac(r_sph_sq),
            "axis_param_t": _fmt_frac(t),
            "center_regime": regime,
        },
        "exact_computation_ref": "axis perpendicular bisector of slant generator: R_sph^2 = (h^2 + r^2)^2 / (4h^2)",
    }


def _exact_frac_sqrt_op(q: Fraction) -> Fraction | None:
    from math import isqrt

    if q < 0:
        return None
    rn = isqrt(q.numerator)
    rd = isqrt(q.denominator)
    if rn * rn == q.numerator and rd * rd == q.denominator:
        return Fraction(rn, rd)
    return None


def _exec_circumscribed_sphere_cylinder(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    cs_w = inputs.get("curved_solid")
    if not isinstance(cs_w, CurvedSolidWitness) or cs_w.apex_or_top is None:
        raise VerificationError("MISSING_PRECONDITION", "L2", "circumscribed_sphere_cylinder requires an axial curved_solid3 with both base centers.")
    kc = CV.KHOI_CONG.get(cs_w.kind)
    if kc is None or not kc.co_truc or kc.vai_dinh == "đỉnh":
        raise VerificationError("MISSING_PRECONDITION", "L2", "circumscribed_sphere_cylinder requires a right circular cylinder.")
    if not _is_euclidean_metric_or_none(m):
        raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "circumscribed_sphere_cylinder requires orthonormal Euclidean metric.")
    axis = cs_w.apex_or_top - cs_w.anchor
    with M.using(m):
        h_sq = M.norm_sq(axis)
        r_sq = cs_w.radius_sq
        if h_sq <= 0 or r_sq <= 0:
            raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Cylinder radius^2 and height^2 must be positive.")
        center = cs_w.anchor + axis.scale(Fraction(1, 2))
        r_sph_sq = r_sq + h_sq / Fraction(4)
        d_bot = MS.distance_sq(center, cs_w.anchor) + r_sq
        d_top = MS.distance_sq(center, cs_w.apex_or_top) + r_sq
        if r_sph_sq <= 0 or d_bot != r_sph_sq or d_top != r_sph_sq:
            raise VerificationError("NO_CIRCUMSCRIBED_SPHERE", "L2", "Equidistance check failed on cylinder circumscribed sphere.")
    sph = SphereWitness(center=center, radius_sq=r_sph_sq, rim_point=None, vertex_count=0, sphere_kind="circumscribed")
    csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
    ck = canonical_point_key(center)
    sk = canonical_sphere_key(center, r_sph_sq)
    rels = [("circumscribed_sphere_cylinder_witness", (csk, ck, sk), False)]
    return {
        "outputs": {"center": center, "sphere": sph},
        "canonical_keys": {"center": ck, "sphere": sk},
        "relations": rels,
        "derived_constraints": [f"circumscribed_sphere_cylinder_witness({csk},{ck},{sk})"],
        "verification_evidence": {
            "circumscribed_sphere_cylinder_verified": True,
            "h_sq": _fmt_frac(h_sq),
            "r_sq": _fmt_frac(r_sq),
            "sphere_radius_sq": _fmt_frac(r_sph_sq),
        },
        "exact_computation_ref": "axis midpoint center: R_sph^2 = r^2 + h^2 / 4",
    }


def _exec_inscribed_sphere_cone(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    cs_w = inputs.get("curved_solid")
    if not isinstance(cs_w, CurvedSolidWitness) or cs_w.apex_or_top is None:
        raise VerificationError("MISSING_PRECONDITION", "L2", "inscribed_sphere_cone requires an axial curved_solid3 with apex.")
    kc = CV.KHOI_CONG.get(cs_w.kind)
    if kc is None or kc.vai_dinh != "đỉnh":
        raise VerificationError("MISSING_PRECONDITION", "L2", "inscribed_sphere_cone requires a right circular cone.")
    if not _is_euclidean_metric_or_none(m):
        raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "inscribed_sphere_cone requires orthonormal Euclidean metric.")
    axis = cs_w.apex_or_top - cs_w.anchor
    with M.using(m):
        h_sq = M.norm_sq(axis)
        r_sq = cs_w.radius_sq
        if h_sq <= 0 or r_sq <= 0:
            raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Cone radius^2 and height^2 must be positive.")
        r_q = _exact_frac_sqrt_op(r_sq)
        h_q = _exact_frac_sqrt_op(h_sq)
        l_q = _exact_frac_sqrt_op(r_sq + h_sq)
        if r_q is None or h_q is None or l_q is None:
            raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "Cone inscribed sphere center/radius requires rational (r, h, l).")
        r_in = (r_q * h_q) / (r_q + l_q)
        if r_in <= 0:
            raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Cone inscribed sphere radius must be positive.")
        t = r_in / h_q
        center = cs_w.anchor + axis.scale(t)
        r_sph_sq = r_in * r_in
        d_base = MS.distance_sq(center, cs_w.anchor)
        if d_base != r_sph_sq or r_sq * (h_q - r_in) ** 2 != r_sph_sq * (r_sq + h_sq):
            raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Tangency check failed on cone inscribed sphere.")
    sph = SphereWitness(center=center, radius_sq=r_sph_sq, rim_point=cs_w.anchor, vertex_count=0, sphere_kind="inscribed")
    csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
    ck = canonical_point_key(center)
    sk = canonical_sphere_key(center, r_sph_sq)
    rels = [("inscribed_sphere_cone_witness", (csk, ck, sk), False)]
    return {
        "outputs": {"center": center, "sphere": sph},
        "canonical_keys": {"center": ck, "sphere": sk},
        "relations": rels,
        "derived_constraints": [f"inscribed_sphere_cone_witness({csk},{ck},{sk})"],
        "verification_evidence": {
            "inscribed_sphere_cone_verified": True,
            "h_sq": _fmt_frac(h_sq),
            "r_sq": _fmt_frac(r_sq),
            "slant_sq": _fmt_frac(r_sq + h_sq),
            "sphere_radius_sq": _fmt_frac(r_sph_sq),
            "axis_param_t": _fmt_frac(t),
        },
        "exact_computation_ref": "axial triangle incircle: r_in = r*h / (r + l), tangency verified",
    }


def _exec_inscribed_sphere_cylinder(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    cs_w = inputs.get("curved_solid")
    if not isinstance(cs_w, CurvedSolidWitness) or cs_w.apex_or_top is None:
        raise VerificationError("MISSING_PRECONDITION", "L2", "inscribed_sphere_cylinder requires an axial curved_solid3 with both base centers.")
    kc = CV.KHOI_CONG.get(cs_w.kind)
    if kc is None or not kc.co_truc or kc.vai_dinh == "đỉnh":
        raise VerificationError("MISSING_PRECONDITION", "L2", "inscribed_sphere_cylinder requires a right circular cylinder.")
    if not _is_euclidean_metric_or_none(m):
        raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "inscribed_sphere_cylinder requires orthonormal Euclidean metric.")
    axis = cs_w.apex_or_top - cs_w.anchor
    with M.using(m):
        h_sq = M.norm_sq(axis)
        r_sq = cs_w.radius_sq
        if h_sq <= 0 or r_sq <= 0:
            raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Cylinder radius^2 and height^2 must be positive.")
        if h_sq != Fraction(4) * r_sq:
            raise VerificationError("NO_INSCRIBED_SPHERE", "L2", f"Cylinder inscribed sphere requires h = 2r (h^2={h_sq} != 4r^2={4 * r_sq}).")
        center = cs_w.anchor + axis.scale(Fraction(1, 2))
        r_sph_sq = r_sq
        if MS.distance_sq(center, cs_w.anchor) != r_sph_sq or MS.distance_sq(center, cs_w.apex_or_top) != r_sph_sq:
            raise VerificationError("NO_INSCRIBED_SPHERE", "L2", "Tangency check failed on cylinder inscribed sphere.")
    sph = SphereWitness(center=center, radius_sq=r_sph_sq, rim_point=cs_w.anchor, vertex_count=0, sphere_kind="inscribed")
    csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
    ck = canonical_point_key(center)
    sk = canonical_sphere_key(center, r_sph_sq)
    rels = [("inscribed_sphere_cylinder_witness", (csk, ck, sk), False)]
    return {
        "outputs": {"center": center, "sphere": sph},
        "canonical_keys": {"center": ck, "sphere": sk},
        "relations": rels,
        "derived_constraints": [f"inscribed_sphere_cylinder_witness({csk},{ck},{sk})"],
        "verification_evidence": {
            "inscribed_sphere_cylinder_verified": True,
            "h_sq": _fmt_frac(h_sq),
            "r_sq": _fmt_frac(r_sq),
            "sphere_radius_sq": _fmt_frac(r_sph_sq),
        },
        "exact_computation_ref": "axis midpoint with h = 2r: R_sph = r tangent to both bases and lateral surface",
    }


def _exec_derive_cone_subsolid_from_section(inputs: dict[str, Any], params: dict[str, Any], m: M.Metric | None) -> dict[str, Any]:
    cs_w = inputs.get("curved_solid")
    sec_w = inputs.get("section")
    if not isinstance(cs_w, CurvedSolidWitness) or cs_w.apex_or_top is None or not isinstance(sec_w, CurvedSectionWitness):
        raise VerificationError("MISSING_PRECONDITION", "L2", "derive_cone_subsolid_from_section requires an apex curved_solid3 and curved_section3.")
    kc = CV.KHOI_CONG.get(cs_w.kind)
    if kc is None or kc.vai_dinh != "đỉnh":
        raise VerificationError("MISSING_PRECONDITION", "L2", "derive_cone_subsolid_from_section requires a cone solid.")
    if not _is_euclidean_metric_or_none(m):
        raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L2", "derive_cone_subsolid_from_section requires orthonormal Euclidean metric.")
    if sec_w.section_type != "CIRCLE_PERP_AXIS" or sec_w.center is None or sec_w.normal is None or sec_w.radius_sq is None or sec_w.radius_sq <= 0:
        raise VerificationError("MISSING_PRECONDITION", "L2", "Section must be a positive circular parallel section.")
    axis = cs_w.apex_or_top - cs_w.anchor
    with M.using(m):
        h_sq = M.norm_sq(axis)
        if h_sq <= 0 or cs_w.radius_sq <= 0:
            raise VerificationError("NON_POSITIVE_DIMENSION", "L2", "Parent cone must have positive dimensions.")
        if not sec_w.normal.cross(axis).is_zero():
            raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Section normal must be parallel to cone axis.")
        offset = sec_w.center - cs_w.anchor
        if not offset.cross(axis).is_zero():
            raise VerificationError("UNVERIFIED_CONSTRUCTION", "L2", "Section center does not lie on cone axis.")
        t_from_base = offset.dot(axis) / h_sq
        k_from_apex = Fraction(1) - t_from_base
        if not (Fraction(0) < k_from_apex < Fraction(1)):
            raise VerificationError("DEGENERATE_DISJOINT_NO_INTERSECTION", "L2", f"Cut ratio from apex k={k_from_apex} must satisfy 0 < k < 1.")
        if sec_w.radius_sq != k_from_apex * k_from_apex * cs_w.radius_sq:
            raise VerificationError("CONTRADICTORY_CONSTRAINTS", "L2", "Section circle radius^2 fails cone similarity certificate r'^2 == k^2 * r^2.")
    sub_w = CurvedSolidWitness(kind=cs_w.kind, anchor=sec_w.center, apex_or_top=cs_w.apex_or_top, radius_sq=sec_w.radius_sq)
    csk_parent = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
    seck = canonical_curved_section_key(sec_w)
    csk_sub = canonical_curved_solid_key(sub_w.kind, sub_w.anchor, sub_w.apex_or_top, sub_w.radius_sq)
    rels = [("derived_cone_subsolid_witness", (csk_parent, seck, csk_sub), False)]
    return {
        "outputs": {"sub_solid": sub_w},
        "canonical_keys": {"sub_solid": csk_sub},
        "relations": rels,
        "derived_constraints": [f"derived_cone_subsolid_witness({csk_parent},{seck},{csk_sub})"],
        "verification_evidence": {
            "derived_cone_subsolid_verified": True,
            "scale_ratio": _fmt_frac(k_from_apex),
            "sub_radius_sq": _fmt_frac(sub_w.radius_sq),
        },
        "exact_computation_ref": "similar cones: k = h'/h in (0, 1), r'^2 = k^2 * r^2",
    }


OPERATOR_SPECS: dict[str, OperatorSpec] = {
    "op.midpoint_segment": OperatorSpec(
        operator_id="op.midpoint_segment",
        category="point",
        input_types=("point3", "point3"),
        preconditions=("distinct_points(a, b)",),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=("collinear_on_segment",),
        exact_verifier="exact vector bisection (m - a == b - m) + point_on_line",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS",),
        estimated_cost=1.0,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "marker": "midpoint"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="midpoint",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.midpoint",
        executor=_exec_midpoint_segment,
    ),
    "op.divide_segment_ratio": OperatorSpec(
        operator_id="op.divide_segment_ratio",
        category="point",
        input_types=("point3", "point3", "ratio"),
        preconditions=("distinct_points(a, b)", "0 < ratio < 1"),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=("collinear_on_segment",),
        exact_verifier="exact affine ratio (p - a == ratio * (b - a))",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS", "NON_POSITIVE_DIMENSION"),
        estimated_cost=1.0,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "marker": "ratio_point"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="divide_segment",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.divide_segment",
        executor=_exec_divide_segment_ratio,
    ),
    "op.triangle_centroid": OperatorSpec(
        operator_id="op.triangle_centroid",
        category="point",
        input_types=("point3", "point3", "point3"),
        preconditions=("non_collinear(a, b, c)",),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=("point_on_plane",),
        exact_verifier="(a-g)+(b-g)+(c-g)==0 + signed_eval==0",
        degeneracy_checks=("DEGENERATE_COLLINEAR_POINTS",),
        estimated_cost=1.0,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "marker": "centroid"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="centroid",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="exact.Vec3_barycentric_centroid",
        executor=_exec_triangle_centroid,
    ),
    "op.triangle_circumcenter": OperatorSpec(
        operator_id="op.triangle_circumcenter",
        category="point",
        input_types=("point3", "point3", "point3"),
        preconditions=("non_collinear(a, b, c)", "spd_metric"),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=("point_on_plane", "triangle_circumcenter_witness"),
        exact_verifier="distance_sq(O,a)==distance_sq(O,b)==distance_sq(O,c)>0 in Gram metric + signed_eval==0",
        degeneracy_checks=("DEGENERATE_COLLINEAR_POINTS",),
        estimated_cost=1.2,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "circumcenter"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="WRAP_DEDUCTIVE_THEOREM_CONTRACT",
        exact_kernel_backing="metric.gram_circumcenter",
        executor=_exec_triangle_circumcenter,
    ),
    "op.triangle_orthocenter": OperatorSpec(
        operator_id="op.triangle_orthocenter",
        category="point",
        input_types=("point3", "point3", "point3"),
        preconditions=("non_collinear(a, b, c)", "spd_metric"),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=("point_on_plane", "triangle_orthocenter_witness"),
        exact_verifier="dot(H-a,c-b)==0 and dot(H-b,c-a)==0 in Gram metric + signed_eval==0",
        degeneracy_checks=("DEGENERATE_COLLINEAR_POINTS",),
        estimated_cost=1.2,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "orthocenter"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="WRAP_DEDUCTIVE_THEOREM_CONTRACT",
        exact_kernel_backing="metric.gram_orthocenter",
        executor=_exec_triangle_orthocenter,
    ),
    "op.point_reflection": OperatorSpec(
        operator_id="op.point_reflection",
        category="point",
        input_types=("point3", "point3"),
        preconditions=("distinct_points(point, center)",),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=(),
        exact_verifier="midpoint(point, image) == center",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS",),
        estimated_cost=1.2,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "reflection"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="point_reflection",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.translate(center, center - point)",
        executor=_exec_point_reflection,
    ),
    "op.translate_point_by_vector": OperatorSpec(
        operator_id="op.translate_point_by_vector",
        category="point",
        input_types=("point3", "point3", "point3"),
        preconditions=("distinct_points(vec_from, vec_to)",),
        applicable_object_types=("point3",),
        output_types=("point3",),
        derived_relationships=(),
        exact_verifier="(image - origin) == (vec_to - vec_from)",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS",),
        estimated_cost=1.2,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "translated_point"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="translate_point",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.translate",
        executor=_exec_translate_point_by_vector,
    ),
    "op.connect_segment": OperatorSpec(
        operator_id="op.connect_segment",
        category="segment",
        input_types=("point3", "point3"),
        preconditions=("distinct_points(a, b)",),
        applicable_object_types=("point3",),
        output_types=("segment3",),
        derived_relationships=(),
        exact_verifier="Gram norm_sq(b - a) > 0",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS", "NON_POSITIVE_DIMENSION"),
        estimated_cost=0.5,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "segment"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="WRAP_COMPATIBLE_PRIMITIVE",
        exact_kernel_backing="exact.Segment3.between",
        executor=_exec_connect_segment,
    ),
    "op.line_through_points": OperatorSpec(
        operator_id="op.line_through_points",
        category="line",
        input_types=("point3", "point3"),
        preconditions=("distinct_points(a, b)",),
        applicable_object_types=("point3",),
        output_types=("line3",),
        derived_relationships=("point_on_line",),
        exact_verifier="distance_sq(a, line)==0 and distance_sq(b, line)==0",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS",),
        estimated_cost=0.6,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "line"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="WRAP_COMPATIBLE_PRIMITIVE",
        exact_kernel_backing="exact.Line3.through",
        executor=_exec_line_through_points,
    ),
    "op.line_parallel_through_point": OperatorSpec(
        operator_id="op.line_parallel_through_point",
        category="line",
        input_types=("point3", "line3"),
        preconditions=("not point_on_line(point, line)",),
        applicable_object_types=("point3", "line3"),
        output_types=("line3",),
        derived_relationships=("point_on_line", "parallel_lines"),
        exact_verifier="d_new x d_ref == 0 and point_on_line(point, new_line)",
        degeneracy_checks=("DEGENERATE_POINT_ALREADY_INCIDENT",),
        estimated_cost=1.3,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "line"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.line_through_point_parallel_to",
        executor=_exec_line_parallel_through_point,
    ),
    "op.plane_through_three_points": OperatorSpec(
        operator_id="op.plane_through_three_points",
        category="plane",
        input_types=("point3", "point3", "point3"),
        preconditions=("non_collinear(a, b, c)",),
        applicable_object_types=("point3",),
        output_types=("plane3",),
        derived_relationships=("point_on_plane",),
        exact_verifier="signed_eval(a)==signed_eval(b)==signed_eval(c)==0",
        degeneracy_checks=("DEGENERATE_COLLINEAR_POINTS",),
        estimated_cost=0.8,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "surface"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="WRAP_COMPATIBLE_PRIMITIVE",
        exact_kernel_backing="exact.Plane3.through",
        executor=_exec_plane_through_three_points,
    ),
    "op.plane_through_point_parallel_plane": OperatorSpec(
        operator_id="op.plane_through_point_parallel_plane",
        category="plane",
        input_types=("point3", "plane3"),
        preconditions=("not point_on_plane(point, plane)",),
        applicable_object_types=("point3", "plane3"),
        output_types=("plane3",),
        derived_relationships=("point_on_plane", "parallel_planes"),
        exact_verifier="parallel_planes(new, ref) and signed_eval(point)==0",
        degeneracy_checks=("DEGENERATE_POINT_ALREADY_INCIDENT",),
        estimated_cost=1.4,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "surface"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.plane_through_point_parallel_to",
        executor=_exec_plane_through_point_parallel_plane,
    ),
    "op.plane_through_point_parallel_two_lines": OperatorSpec(
        operator_id="op.plane_through_point_parallel_two_lines",
        category="plane",
        input_types=("point3", "line3", "line3"),
        preconditions=("not parallel(line1, line2)",),
        applicable_object_types=("point3", "line3"),
        output_types=("plane3",),
        derived_relationships=("point_on_plane", "parallel_line_plane", "line_in_plane"),
        exact_verifier="signed_eval(point)==0 and dot(normal, l1.dir)==0 and dot(normal, l2.dir)==0",
        degeneracy_checks=("NON_UNIQUE_AUXILIARY",),
        estimated_cost=1.5,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "surface"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="exact.Plane3(point_parallel_two_lines)",
        executor=_exec_plane_through_point_parallel_two_lines,
    ),
    "op.plane_through_line_parallel_line": OperatorSpec(
        operator_id="op.plane_through_line_parallel_line",
        category="plane",
        input_types=("line3", "line3"),
        preconditions=("skew_lines(host_line, parallel_to_line)",),
        applicable_object_types=("line3",),
        output_types=("plane3",),
        derived_relationships=("line_in_plane", "parallel_line_plane"),
        exact_verifier="host_line contained in plane and parallel_line_plane(other, plane)",
        degeneracy_checks=("NON_UNIQUE_AUXILIARY", "DEGENERATE_NON_SKEW_LINES"),
        estimated_cost=1.6,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "surface"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="exact.Plane3 + measure.skew_lines + measure.parallel_line_plane",
        executor=_exec_plane_through_line_parallel_line,
    ),
    "op.plane_through_point_perp_line": OperatorSpec(
        operator_id="op.plane_through_point_perp_line",
        category="plane",
        input_types=("point3", "line3"),
        preconditions=("non_zero_direction(line)",),
        applicable_object_types=("point3", "line3"),
        output_types=("plane3",),
        derived_relationships=("point_on_plane", "perp_line_plane"),
        exact_verifier="plane_covector(line.dir) collinear with plane.normal",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS",),
        estimated_cost=1.4,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "surface"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.plane_through_point_perpendicular_to",
        executor=_exec_plane_through_point_perp_line,
    ),
    "op.project_point_to_line": OperatorSpec(
        operator_id="op.project_point_to_line",
        category="point",
        input_types=("point3", "line3"),
        preconditions=("not point_on_line(point, line)", "spd_metric"),
        applicable_object_types=("point3", "line3"),
        output_types=("point3", "segment3", "line3"),
        derived_relationships=("point_on_line", "perp_lines", "perp_point_line_witness"),
        exact_verifier="dot(foot - point, line.dir) == 0 in Gram metric + foot on line",
        degeneracy_checks=("DEGENERATE_POINT_ALREADY_INCIDENT",),
        estimated_cost=1.3,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "perp_foot"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="orthogonal_projection_line",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.project_point_onto_line",
        executor=_exec_project_point_to_line,
    ),
    "op.project_point_to_plane": OperatorSpec(
        operator_id="op.project_point_to_plane",
        category="point",
        input_types=("point3", "plane3"),
        preconditions=("not point_on_plane(point, plane)", "spd_metric"),
        applicable_object_types=("point3", "plane3"),
        output_types=("point3", "segment3", "line3"),
        derived_relationships=("point_on_plane", "perp_line_plane", "perp_point_plane_witness"),
        exact_verifier="sin_sq(line(point,foot), plane)==1 in Gram metric + signed_eval(foot)==0",
        degeneracy_checks=("DEGENERATE_POINT_ALREADY_INCIDENT",),
        estimated_cost=1.8,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "altitude_foot"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="orthogonal_projection",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.project_point_onto_plane",
        executor=_exec_project_point_to_plane,
    ),
    "op.project_line_to_plane": OperatorSpec(
        operator_id="op.project_line_to_plane",
        category="line",
        input_types=("line3", "plane3"),
        preconditions=("sin_sq_line_plane(line, plane) != 1", "spd_metric"),
        applicable_object_types=("line3", "plane3"),
        output_types=("line3",),
        derived_relationships=("line_in_plane", "line_plane_projection_witness"),
        exact_verifier="endpoints projected to plane satisfy signed_eval==0 and projections distinct",
        degeneracy_checks=("DEGENERATE_PERPENDICULAR_LINE_PROJECTION",),
        estimated_cost=1.9,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "line"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.project_point_onto_plane(line_endpoints)",
        executor=_exec_project_line_to_plane,
    ),
    "op.line_perp_plane_through_point": OperatorSpec(
        operator_id="op.line_perp_plane_through_point",
        category="line",
        input_types=("point3", "plane3"),
        preconditions=("non_zero_plane_normal(plane)", "spd_metric"),
        applicable_object_types=("point3", "plane3"),
        output_types=("line3",),
        derived_relationships=("point_on_line", "perp_line_plane"),
        exact_verifier="axis passes through point and covector(axis.dir) collinear with plane.normal",
        degeneracy_checks=("DEGENERATE_UNDEFINED_PLANE", "IMPOSSIBLE_PERPENDICULARITY"),
        estimated_cost=1.2,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "render": "line"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="metric.normal_vector",
        executor=_exec_line_perp_plane_through_point,
    ),
    "op.circumscribed_sphere_polyhedron": OperatorSpec(
        operator_id="op.circumscribed_sphere_polyhedron",
        category="sphere",
        input_types=("solid", "line3", "point3", "point3"),
        preconditions=("edge_a != edge_b", "axis intersects edge bisector plane", "all vertices equidistant from center"),
        applicable_object_types=("solid", "line3", "point3"),
        output_types=("point3", "plane3", "sphere3"),
        derived_relationships=("circumscribed_sphere_witness",),
        exact_verifier="distance_sq(center, v) == r_sq > 0 for every polyhedron vertex",
        degeneracy_checks=("DEGENERATE_COINCIDENT_POINTS", "NON_POSITIVE_DIMENSION", "NO_CIRCUMSCRIBED_SPHERE"),
        estimated_cost=2.2,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "curved_solid", "curved_kind": "ball"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.intersect_line_plane(axis, edge_bisector)",
        executor=_exec_circumscribed_sphere_polyhedron,
    ),
    "op.common_perpendicular_skew_lines": OperatorSpec(
        operator_id="op.common_perpendicular_skew_lines",
        category="segment",
        input_types=("line3", "line3"),
        preconditions=("skew_lines(line1, line2)", "spd_metric"),
        applicable_object_types=("line3",),
        output_types=("point3", "point3", "segment3", "line3"),
        derived_relationships=("point_on_line", "common_perpendicular_witness"),
        exact_verifier="dot(p2 - p1, d1)==0 and dot(p2 - p1, d2)==0 in Gram metric",
        degeneracy_checks=("DEGENERATE_NON_SKEW_LINES",),
        estimated_cost=2.0,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "common_perp"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.common_perpendicular_feet",
        executor=_exec_common_perpendicular_skew_lines,
    ),
    "op.intersect_coplanar_lines": OperatorSpec(
        operator_id="op.intersect_coplanar_lines",
        category="point",
        input_types=("line3", "line3"),
        preconditions=("coplanar_non_parallel(line1, line2)",),
        applicable_object_types=("line3",),
        output_types=("point3",),
        derived_relationships=("point_on_line", "intersecting_lines_witness"),
        exact_verifier="point_on_line(pt, line1) and point_on_line(pt, line2)",
        degeneracy_checks=("DEGENERATE_PARALLEL_NO_INTERSECTION", "DEGENERATE_SKEW_NO_INTERSECTION", "DEGENERATE_CONTAINED_INFINITE_INTERSECTION"),
        estimated_cost=1.1,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "marker": "intersection"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="intersect_line_line",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.intersect_line_line",
        executor=_exec_intersect_coplanar_lines,
    ),
    "op.intersect_line_plane": OperatorSpec(
        operator_id="op.intersect_line_plane",
        category="point",
        input_types=("line3", "plane3"),
        preconditions=("not parallel_or_contained(line, plane)",),
        applicable_object_types=("line3", "plane3"),
        output_types=("point3",),
        derived_relationships=("point_on_line", "point_on_plane", "line_plane_intersection_witness"),
        exact_verifier="point_on_line(pt, line) and signed_eval(pt, plane)==0",
        degeneracy_checks=("DEGENERATE_PARALLEL_NO_INTERSECTION", "DEGENERATE_CONTAINED_INFINITE_INTERSECTION"),
        estimated_cost=1.1,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "marker": "intersection"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="intersect_line_plane",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.intersect_line_plane",
        executor=_exec_intersect_line_plane,
    ),
    "op.intersect_planes": OperatorSpec(
        operator_id="op.intersect_planes",
        category="line",
        input_types=("plane3", "plane3"),
        preconditions=("not parallel_planes(plane1, plane2)",),
        applicable_object_types=("plane3",),
        output_types=("line3",),
        derived_relationships=("line_in_plane", "planes_intersection_line"),
        exact_verifier="edge anchor + direction lie in both plane1 and plane2",
        degeneracy_checks=("DEGENERATE_PARALLEL_NO_INTERSECTION", "DEGENERATE_CONTAINED_INFINITE_INTERSECTION"),
        estimated_cost=1.1,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "line"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="intersection_line",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.intersect_plane_plane",
        executor=_exec_intersect_planes,
    ),
    "op.polyhedron_plane_section": OperatorSpec(
        operator_id="op.polyhedron_plane_section",
        category="section",
        input_types=("solid", "plane3"),
        preconditions=("plane_cuts_polyhedron_with_positive_area(solid, plane)",),
        applicable_object_types=("solid", "plane3"),
        output_types=("section",),
        derived_relationships=("section_of_solid_plane",),
        exact_verifier="all section vertices satisfy signed_eval==0 and closed area > 0",
        degeneracy_checks=("DEGENERATE_COLLINEAR_POINTS", "NON_POSITIVE_DIMENSION"),
        estimated_cost=1.5,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "polygon"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="section",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="section.cross_section",
        executor=_exec_polyhedron_plane_section,
    ),
    "op.deduce_line_perp_plane_two_lines": OperatorSpec(
        operator_id="op.deduce_line_perp_plane_two_lines",
        category="relation",
        input_types=("line3", "line3", "line3", "plane3"),
        preconditions=("line ⟂ d1", "line ⟂ d2", "d1 ∦ d2 in plane"),
        applicable_object_types=("line3", "plane3"),
        output_types=("relation",),
        derived_relationships=("perp_line_plane", "perp_point_plane_witness"),
        exact_verifier="Gram dot(line,d1)==0 and dot(line,d2)==0 and d1,d2 independent in plane",
        degeneracy_checks=("DEGENERATE_COLLINEAR_POINTS", "IMPOSSIBLE_PERPENDICULARITY"),
        estimated_cost=0.4,
        visualization_semantics={"action_hint": "ESTABLISH_RELATION", "theorem": "perp_two_lines"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="perpendicular_line_plane",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="certificates.certify_deductive_line_plane_perpendicularity",
        executor=_exec_deduce_line_perp_plane_two_lines,
    ),
    "op.construct_dihedral_linear_angle": OperatorSpec(
        operator_id="op.construct_dihedral_linear_angle",
        category="line",
        input_types=("plane3", "plane3", "line3"),
        preconditions=("edge == plane1 ∩ plane2", "not parallel_planes(plane1, plane2)"),
        applicable_object_types=("plane3", "line3"),
        output_types=("line3", "line3", "plane3"),
        derived_relationships=("dihedral_linear_angle_witness",),
        exact_verifier="ray1 ⊂ plane1, ray2 ⊂ plane2, ray1 ⟂ edge, ray2 ⟂ edge, cos_sq(ray1,ray2)==cos_sq(plane1,plane2)",
        degeneracy_checks=("DEGENERATE_PARALLEL_NO_INTERSECTION", "IMPOSSIBLE_PERPENDICULARITY"),
        estimated_cost=1.7,
        visualization_semantics={"action_hint": "CONSTRUCT_AUXILIARY", "marker": "dihedral_angle"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="dihedral_angle",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="kernel.plane_through_point_perpendicular_to + kernel.intersect_plane_plane",
        executor=_exec_construct_dihedral_linear_angle,
    ),
    "op.deduce_parallel_line_plane_transfer": OperatorSpec(
        operator_id="op.deduce_parallel_line_plane_transfer",
        category="relation",
        input_types=("line3", "plane3", "point3"),
        preconditions=("parallel_line_plane(line, plane)", "point_on_line(sample_point, line)", "not point_on_plane(sample_point, plane)"),
        applicable_object_types=("line3", "plane3", "point3"),
        output_types=("relation",),
        derived_relationships=("parallel_line_plane", "distance_transfer_line_to_point"),
        exact_verifier="normal_dot_dir==0 and sample_point off plane",
        degeneracy_checks=("DEGENERATE_CONTAINED_INFINITE_INTERSECTION", "IMPOSSIBLE_PERPENDICULARITY"),
        estimated_cost=0.5,
        visualization_semantics={"action_hint": "ESTABLISH_RELATION", "theorem": "parallel_distance_transfer"},
        registry_backing="PROTOTYPE_DEDUCTIVE_COMPOSITION",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="WRAP_DEDUCTIVE_THEOREM_CONTRACT",
        exact_kernel_backing="measure.parallel_line_plane + Plane3.signed_eval",
        executor=_exec_deduce_parallel_line_plane_transfer,
    ),
    "op.deduce_planar_perp_from_perp_plane": OperatorSpec(
        operator_id="op.deduce_planar_perp_from_perp_plane",
        category="relation",
        input_types=("line3", "line3", "plane3"),
        preconditions=("perp_line_plane(perp_line, host_plane)", "line_in_plane(line_in_plane, host_plane)"),
        applicable_object_types=("line3", "plane3"),
        output_types=("relation",),
        derived_relationships=("perp_lines",),
        exact_verifier="exact Gram perp_line_plane + dot(perp_line, line_in_plane)==0",
        degeneracy_checks=("IMPOSSIBLE_PERPENDICULARITY",),
        estimated_cost=0.35,
        visualization_semantics={"action_hint": "ESTABLISH_RELATION", "theorem": "line_perp_plane_implies_perp_line"},
        registry_backing="EXISTS_IN_REGISTRY_33",
        registry_function_id="perpendicular_lines",
        verification_authority_kind="REGISTRY_33_DIRECT",
        unification_decision="MAPPED_DIRECT",
        exact_kernel_backing="verifier.verify_line_perp_plane_gram + verifier.verify_lines_perpendicular",
        executor=_exec_deduce_planar_perp_from_perp_plane,
    ),
    "op.inscribed_sphere_polyhedron": OperatorSpec(
        operator_id="op.inscribed_sphere_polyhedron",
        category="sphere",
        input_types=("solid",),
        preconditions=("solid_faces >= 4", "rational_normal_norm_ratios", "interior_strict_face_contact"),
        applicable_object_types=("solid",),
        output_types=("point3", "sphere3"),
        derived_relationships=("inscribed_sphere_witness",),
        exact_verifier="equal Gram distance_sq to all faces + strict convex face interior contact",
        degeneracy_checks=("NO_INSCRIBED_SPHERE", "EXACT_DOMAIN_EXCEEDED", "DEGENERATE_SOLID"),
        estimated_cost=0.7,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "object": "sphere"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="measure.distance_sq_point_plane + kernel.project_point_onto_plane",
        executor=_exec_inscribed_sphere_polyhedron,
    ),
    "op.sphere_plane_intersection": OperatorSpec(
        operator_id="op.sphere_plane_intersection",
        category="section",
        input_types=("sphere3", "plane3"),
        preconditions=("radius_sq > 0", "d_sq < radius_sq"),
        applicable_object_types=("sphere3", "plane3"),
        output_types=("point3", "circle3"),
        derived_relationships=("point_on_plane", "sphere_plane_circle_witness"),
        exact_verifier="Pythagorean r_circle_sq = R^2 - d^2 under Gram metric",
        degeneracy_checks=("DEGENERATE_DISJOINT_NO_INTERSECTION", "DEGENERATE_TANGENCY_NOT_CIRCLE"),
        estimated_cost=0.5,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "object": "circle"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.project_point_onto_plane + measure.distance_sq_point_plane",
        executor=_exec_sphere_plane_intersection,
    ),
    "op.sphere_plane_tangency": OperatorSpec(
        operator_id="op.sphere_plane_tangency",
        category="point",
        input_types=("sphere3", "plane3"),
        preconditions=("radius_sq > 0", "d_sq == radius_sq"),
        applicable_object_types=("sphere3", "plane3"),
        output_types=("point3", "segment3", "line3"),
        derived_relationships=("point_on_plane", "perp_line_plane", "perp_point_plane_witness", "sphere_plane_tangent_witness"),
        exact_verifier="exact d^2 == R^2 and foot perpendicular on plane under Gram metric",
        degeneracy_checks=("IMPOSSIBLE_TANGENCY", "DEGENERATE_DISJOINT_NO_INTERSECTION"),
        estimated_cost=0.5,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "object": "point"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="kernel.project_point_onto_plane + measure.distance_sq_point_plane",
        executor=_exec_sphere_plane_tangency,
    ),
    "op.curved_solid_plane_section": OperatorSpec(
        operator_id="op.curved_solid_plane_section",
        category="section",
        input_types=("curved_solid3", "plane3"),
        preconditions=("orthonormal_chart", "closed_finite_domain_section"),
        applicable_object_types=("curved_solid3", "plane3"),
        output_types=("curved_section3",),
        derived_relationships=("curved_section_witness",),
        exact_verifier="curved.intersect_plane_curved / intersect_plane_curved_ellipse / exact strip/apex triangle",
        degeneracy_checks=("UNSUPPORTED_CLIPPED_OR_OPEN_CONIC", "DEGENERATE_DISJOINT_NO_INTERSECTION", "DEGENERATE_TANGENT_GENERATRIX"),
        estimated_cost=0.6,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "object": "section"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="EXACT_KERNEL_PRIMITIVE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="geometry.curved",
        executor=_exec_curved_solid_plane_section,
    ),
}

#: Research V3 operators kept separate from frozen V2 `OPERATOR_SPECS` (33 operators).
RESEARCH_V3_OPERATOR_SPECS: dict[str, OperatorSpec] = {
    "op.circumscribed_sphere_cone": OperatorSpec(
        operator_id="op.circumscribed_sphere_cone",
        category="sphere",
        input_types=("curved_solid3",),
        preconditions=("orthonormal_chart", "apex_bearing_cone", "r_sq > 0", "h_sq > 0"),
        applicable_object_types=("curved_solid3",),
        output_types=("point3", "sphere3"),
        derived_relationships=("circumscribed_sphere_cone_witness",),
        exact_verifier="distance_sq(center, apex) == R_sph^2 == distance_sq(center, anchor) + r^2",
        degeneracy_checks=("NON_POSITIVE_DIMENSION", "NO_CIRCUMSCRIBED_SPHERE"),
        estimated_cost=0.8,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "sphere"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="axis perpendicular bisector: R_sph^2 = (h^2 + r^2)^2 / (4h^2)",
        executor=_exec_circumscribed_sphere_cone,
    ),
    "op.circumscribed_sphere_cylinder": OperatorSpec(
        operator_id="op.circumscribed_sphere_cylinder",
        category="sphere",
        input_types=("curved_solid3",),
        preconditions=("orthonormal_chart", "right_circular_cylinder", "r_sq > 0", "h_sq > 0"),
        applicable_object_types=("curved_solid3",),
        output_types=("point3", "sphere3"),
        derived_relationships=("circumscribed_sphere_cylinder_witness",),
        exact_verifier="center == (O + O')/2 and R_sph^2 == r^2 + h^2 / 4",
        degeneracy_checks=("NON_POSITIVE_DIMENSION", "NO_CIRCUMSCRIBED_SPHERE"),
        estimated_cost=0.8,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "sphere"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="cylinder axis midpoint: R_sph^2 = r^2 + h^2 / 4",
        executor=_exec_circumscribed_sphere_cylinder,
    ),
    "op.inscribed_sphere_cone": OperatorSpec(
        operator_id="op.inscribed_sphere_cone",
        category="sphere",
        input_types=("curved_solid3",),
        preconditions=("orthonormal_chart", "apex_bearing_cone", "r_sq > 0", "h_sq > 0", "rational_slant"),
        applicable_object_types=("curved_solid3",),
        output_types=("point3", "sphere3"),
        derived_relationships=("inscribed_sphere_cone_witness",),
        exact_verifier="axial section incenter: r_in = r*h / (r + l), tangent to base and generatrix",
        degeneracy_checks=("NON_POSITIVE_DIMENSION", "EXACT_DOMAIN_EXCEEDED", "NO_INSCRIBED_SPHERE"),
        estimated_cost=0.85,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "sphere"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="axial triangle incircle: r_in = r*h / (r + l)",
        executor=_exec_inscribed_sphere_cone,
    ),
    "op.inscribed_sphere_cylinder": OperatorSpec(
        operator_id="op.inscribed_sphere_cylinder",
        category="sphere",
        input_types=("curved_solid3",),
        preconditions=("orthonormal_chart", "right_circular_cylinder", "h_sq == 4 * r_sq"),
        applicable_object_types=("curved_solid3",),
        output_types=("point3", "sphere3"),
        derived_relationships=("inscribed_sphere_cylinder_witness",),
        exact_verifier="h == 2r and center == (O + O')/2, R_sph == r",
        degeneracy_checks=("NON_POSITIVE_DIMENSION", "NO_INSCRIBED_SPHERE"),
        estimated_cost=0.8,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "sphere"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="cylinder axis midpoint with h = 2r: R_sph = r",
        executor=_exec_inscribed_sphere_cylinder,
    ),
    "op.derive_cone_subsolid_from_section": OperatorSpec(
        operator_id="op.derive_cone_subsolid_from_section",
        category="curved_solid",
        input_types=("curved_solid3", "curved_section3"),
        preconditions=("orthonormal_chart", "apex_bearing_cone", "parallel_circle_section", "0 < k < 1"),
        applicable_object_types=("curved_solid3", "curved_section3"),
        output_types=("curved_solid3",),
        derived_relationships=("derived_cone_subsolid_witness",),
        exact_verifier="0 < k < 1 along cone axis and r'^2 == k^2 * r^2",
        degeneracy_checks=("DEGENERATE_DISJOINT_NO_INTERSECTION", "CONTRADICTORY_CONSTRAINTS"),
        estimated_cost=0.7,
        visualization_semantics={"action_hint": "CONSTRUCT_DERIVED", "render": "curved_solid"},
        registry_backing="KERNEL_PRIMITIVE_MISSING_CONTRACT",
        registry_function_id=None,
        verification_authority_kind="DEDUCTIVE_THEOREM_CERTIFICATE",
        unification_decision="DEFER_PROPOSE_REGISTRY_ADDITION",
        exact_kernel_backing="similar cones (apex, section circle, ratio k)",
        executor=_exec_derive_cone_subsolid_from_section,
    ),
}

ALL_OPERATOR_SPECS: MappingProxyType[str, OperatorSpec] = MappingProxyType({**OPERATOR_SPECS, **RESEARCH_V3_OPERATOR_SPECS})


def execute_operator(
    operator_id: str,
    inputs: dict[str, Any],
    params: dict[str, Any] | None,
    chart_metric: M.Metric | None,
) -> dict[str, Any]:
    spec = ALL_OPERATOR_SPECS.get(operator_id)
    if spec is None:
        raise VerificationError("UNSUPPORTED_OPERATOR", "L0", f"Unknown operator {operator_id!r}.")
    return spec.executor(inputs, params or {}, chart_metric)


# ---------------------------------------------------------------------------
# Witness-Enforcing Goal Evaluation (L3) — Never Evaluates Unwitnessed Goals
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GoalSpec:
    """Explicit structured goal for dynamic planner (independent of oracle answer)."""

    goal_kind: str
    operands: dict[str, Any]
    length_unit: str = "a"

    def to_dict(self) -> dict[str, Any]:
        return {"goal_kind": self.goal_kind, "operands": _json_safe(self.operands), "length_unit": self.length_unit}


def evaluate_goal_if_witnessed(
    goal: GoalSpec,
    *,
    points_by_id: Any,
    lines_by_id: Any,
    planes_by_id: Any,
    segments_by_id: Any,
    sections_by_id: Any,
    relations: Any,
    key_to_ids: Any,
    chart_metric: M.Metric | None,
    solids_by_id: Any = None,
    spheres_by_id: Any = None,
    circles_by_id: Any = None,
    curved_solids_by_id: Any = None,
    curved_sections_by_id: Any = None,
    label_aliases: Any = None,
    compute_scalar_answer: bool = True,
) -> dict[str, Any] | None:
    """Return L3 exact verification dict ONLY when the full geometric witness exists in state; else `None`."""

    gk = goal.goal_kind
    ops = goal.operands
    unit = goal.length_unit
    aliases = label_aliases or {}

    def _witness_only_result(
        witness_keys: list[str],
        *,
        witness_object_ids: list[str] | None = None,
        extra: dict[str, Any] | None = None,
        answer_exact_extra: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        ax: dict[str, Any] = {
            "mode": "witness_only",
            "witness_verified": True,
            "goal_kind": gk,
        }
        if answer_exact_extra:
            ax.update(answer_exact_extra)
        out: dict[str, Any] = {
            "witness_verified": True,
            "witness_only": True,
            "witness_keys": list(witness_keys),
            "answer": "",
            "answer_exact": ax,
        }
        if witness_object_ids:
            out["witness_object_ids"] = list(witness_object_ids)
        if extra:
            out.update(extra)
        return out

    def _alias(ref: Any) -> Any:
        if not isinstance(ref, str) or not aliases:
            return ref
        cur = ref
        for _ in range(4):
            nxt = aliases.get(cur)
            if not nxt or nxt == cur:
                break
            cur = nxt
        return cur

    def _resolve_point(ref: Any) -> tuple[str, E.Point3] | None:
        r = _alias(ref)
        if isinstance(r, str) and r in points_by_id:
            return r, points_by_id[r]
        return None

    def _resolve_line(ref: Any) -> E.Line3 | None:
        r = _alias(ref)
        if isinstance(r, str) and r in lines_by_id:
            return lines_by_id[r]
        if isinstance(r, (list, tuple)) and len(r) == 2:
            p1, p2 = _resolve_point(r[0]), _resolve_point(r[1])
            if p1 and p2 and p1[1] != p2[1]:
                return E.Line3.through(p1[1], p2[1])
        return None

    def _resolve_plane(ref: Any) -> E.Plane3 | None:
        r = _alias(ref)
        if isinstance(r, str) and r in planes_by_id:
            return planes_by_id[r]
        if isinstance(r, (list, tuple)) and len(r) >= 3:
            pts = [_resolve_point(x) for x in r[:3]]
            if all(pts):
                try:
                    return E.Plane3.through(pts[0][1], pts[1][1], pts[2][1])
                except E.GeometryError:
                    return None
        return None

    with M.using(chart_metric):
        if gk == "point_distance":
            p1 = _resolve_point(ops.get("a"))
            p2 = _resolve_point(ops.get("b"))
            if not p1 or not p2:
                return None
            if p1[1] == p2[1]:
                pk = canonical_point_key(p1[1])
                if not compute_scalar_answer:
                    return _witness_only_result([pk], witness_object_ids=list(dict.fromkeys([p1[0], p2[0]])), extra={"coincident_zero_distance": True})
                return {
                    "witness_verified": True,
                    "coincident_zero_distance": True,
                    "witness_keys": [pk],
                    "witness_object_ids": list(dict.fromkeys([p1[0], p2[0]])),
                    "answer": "0",
                    "answer_exact": {"text": "0", "coef": "0", "dim": 1, "unit": unit},
                }
            seg_k = canonical_segment_key(E.Segment3.between(p1[1], p2[1]))
            if not any(canonical_segment_key(seg) == seg_k for seg in segments_by_id.values()):
                return None
            if not compute_scalar_answer:
                return _witness_only_result([seg_k], witness_object_ids=list(dict.fromkeys([p1[0], p2[0]])))
            d2 = MS.distance_sq(p1[1], p2[1])
            ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
            return {"witness_verified": True, "witness_keys": [seg_k], "answer": ans["text"], "answer_exact": ans}

        if gk == "segment_length":
            p1 = _resolve_point(ops.get("a"))
            p2 = _resolve_point(ops.get("b"))
            if not p1 or not p2:
                return None
            if p1[1] == p2[1]:
                if ops.get("allow_zero_length") is True:
                    pk = canonical_point_key(p1[1])
                    if not compute_scalar_answer:
                        return _witness_only_result([pk], witness_object_ids=list(dict.fromkeys([p1[0], p2[0]])), extra={"coincident_zero_distance": True})
                    return {
                        "witness_verified": True,
                        "coincident_zero_distance": True,
                        "witness_keys": [pk],
                        "witness_object_ids": list(dict.fromkeys([p1[0], p2[0]])),
                        "answer": "0",
                        "answer_exact": {"text": "0", "coef": "0", "dim": 1, "unit": unit},
                    }
                return None
            seg_k = canonical_segment_key(E.Segment3.between(p1[1], p2[1]))
            if not any(canonical_segment_key(seg) == seg_k for seg in segments_by_id.values()):
                return None
            if not compute_scalar_answer:
                return _witness_only_result([seg_k], witness_object_ids=list(dict.fromkeys([p1[0], p2[0]])))
            d2 = MS.distance_sq(p1[1], p2[1])
            ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
            return {"witness_verified": True, "witness_keys": [seg_k], "answer": ans["text"], "answer_exact": ans}

        if gk == "construct_point":
            target_id = ops.get("target_object_id")
            resolved_id = _alias(target_id)
            if isinstance(resolved_id, str) and resolved_id in points_by_id:
                pt = points_by_id[resolved_id]
                pt_k = canonical_point_key(pt)
                is_const_only = bool(ops.get("construction_only"))
                ans_txt = f"point:{resolved_id}:{pt_k}" if is_const_only else str(target_id)
                ax = {
                    "text": ans_txt,
                    "kind": "point",
                    "resolved_object_id": resolved_id,
                    "xyz": [str(pt.x), str(pt.y), str(pt.z)],
                    "dim": 0,
                    "unit": "",
                }
                if not compute_scalar_answer:
                    ax["mode"] = "witness_only"
                    ax["witness_verified"] = True
                return {
                    "witness_verified": True,
                    **({"witness_only": True} if not compute_scalar_answer else {}),
                    "witness_keys": [pt_k],
                    "witness_object_ids": [resolved_id],
                    "answer": "" if not compute_scalar_answer else ans_txt,
                    "answer_exact": ax,
                }
            return None

        if gk == "distance_point_plane":
            p = _resolve_point(ops.get("point"))
            pl = _resolve_plane(ops.get("plane"))
            if not p or not pl:
                return None
            pk = canonical_point_key(p[1])
            plk = canonical_plane_key(pl)
            if pl.signed_eval(p[1]) == 0:
                if not compute_scalar_answer:
                    return _witness_only_result([pk, plk], witness_object_ids=[p[0]])
                return {
                    "witness_verified": True,
                    "witness_keys": [pk, plk],
                    "answer": "0",
                    "answer_exact": {"text": "0", "coef": "0", "dim": 1, "unit": unit},
                }
            feet = [rel[1][2] for rel in relations if rel[0] == "perp_point_plane_witness" and rel[1][0] == pk and rel[1][1] == plk]
            if not feet:
                return None
            fk = feet[0]
            foot_id = (key_to_ids.get(fk) or [None])[0]
            if not foot_id or foot_id not in points_by_id:
                return None
            d2 = MS.distance_sq(p[1], points_by_id[foot_id])
            d2_ref = MS.distance_sq_point_plane(p[1], pl)
            if d2 != d2_ref:
                return None
            seg_k = canonical_segment_key(E.Segment3.between(p[1], points_by_id[foot_id]))
            witness_keys = [pk, plk, fk]
            if any(canonical_segment_key(s) == seg_k for s in segments_by_id.values()):
                witness_keys.append(seg_k)
            if not compute_scalar_answer:
                return _witness_only_result(witness_keys, witness_object_ids=[foot_id])
            ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
            return {
                "witness_verified": True,
                "witness_keys": witness_keys,
                "witness_object_ids": [foot_id],
                "answer": ans["text"],
                "answer_exact": ans,
            }

        if gk == "distance_planes":
            p1 = _resolve_plane(ops.get("plane1"))
            p2 = _resolve_plane(ops.get("plane2"))
            if not p1 or not p2 or not MS.parallel_planes(p1, p2):
                return None
            pk1, pk2 = canonical_plane_key(p1), canonical_plane_key(p2)
            if pk1 == pk2:
                return None
            for rel in relations:
                if rel[0] != "perp_point_plane_witness":
                    continue
                src_pk, tgt_plk, foot_pk = rel[1]
                if tgt_plk == pk2:
                    src_host, tgt_pl = p1, p2
                elif tgt_plk == pk1:
                    src_host, tgt_pl = p2, p1
                else:
                    continue
                src_id = (key_to_ids.get(src_pk) or [None])[0]
                foot_id = (key_to_ids.get(foot_pk) or [None])[0]
                if not src_id or not foot_id or src_id not in points_by_id or foot_id not in points_by_id:
                    continue
                src_pt, foot_pt = points_by_id[src_id], points_by_id[foot_id]
                if src_host.signed_eval(src_pt) != 0:
                    continue
                d2 = MS.distance_sq(src_pt, foot_pt)
                d2_ref = MS.distance_sq_point_plane(src_pt, tgt_pl)
                if d2 > 0 and d2 == d2_ref:
                    if not compute_scalar_answer:
                        return _witness_only_result([pk1, pk2, src_pk, foot_pk], witness_object_ids=[foot_id])
                    ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
                    return {
                        "witness_verified": True,
                        "witness_keys": [pk1, pk2, src_pk, foot_pk],
                        "witness_object_ids": [foot_id],
                        "answer": ans["text"],
                        "answer_exact": ans,
                    }
            return None

        if gk == "distance_point_line":
            p = _resolve_point(ops.get("point"))
            ln = _resolve_line(ops.get("line"))
            if not p or not ln:
                return None
            pk, lnk = canonical_point_key(p[1]), canonical_line_key(ln)
            if MS.distance_sq_point_line(p[1], ln) == 0:
                if not compute_scalar_answer:
                    return _witness_only_result([pk, lnk], witness_object_ids=[p[0]])
                return {
                    "witness_verified": True,
                    "witness_keys": [pk, lnk],
                    "answer": "0",
                    "answer_exact": {"text": "0", "coef": "0", "dim": 1, "unit": unit},
                }
            feet = [rel[1][2] for rel in relations if rel[0] == "perp_point_line_witness" and rel[1][0] == pk and rel[1][1] == lnk]
            if feet:
                fk = feet[0]
                foot_id = (key_to_ids.get(fk) or [None])[0]
                if foot_id and foot_id in points_by_id:
                    d2 = MS.distance_sq(p[1], points_by_id[foot_id])
                    if d2 == MS.distance_sq_point_line(p[1], ln):
                        seg_k = canonical_segment_key(E.Segment3.between(p[1], points_by_id[foot_id]))
                        witness_keys = [pk, lnk, fk]
                        if any(canonical_segment_key(s) == seg_k for s in segments_by_id.values()):
                            witness_keys.append(seg_k)
                        if not compute_scalar_answer:
                            return _witness_only_result(witness_keys, witness_object_ids=[foot_id])
                        ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
                        return {
                            "witness_verified": True,
                            "witness_keys": witness_keys,
                            "witness_object_ids": [foot_id],
                            "answer": ans["text"],
                            "answer_exact": ans,
                        }
            # Additive compositional path: plane through P perpendicular to L intersecting L at foot F
            perp_pls = [rel[1][1] for rel in relations if rel[0] == "perp_line_plane" and rel[1][0] == lnk and ("point_on_plane", (pk, rel[1][1])) in relations]
            for pl_perp_k in perp_pls:
                cand_fks = [rel[1][0] for rel in relations if rel[0] == "point_on_line" and rel[1][1] == lnk and ("point_on_plane", (rel[1][0], pl_perp_k)) in relations]
                for fk in cand_fks:
                    foot_id = (key_to_ids.get(fk) or [None])[0]
                    if foot_id and foot_id in points_by_id and points_by_id[foot_id] != p[1]:
                        d2 = MS.distance_sq(p[1], points_by_id[foot_id])
                        if d2 == MS.distance_sq_point_line(p[1], ln):
                            seg_k = canonical_segment_key(E.Segment3.between(p[1], points_by_id[foot_id]))
                            witness_keys = [pk, lnk, pl_perp_k, fk]
                            if any(canonical_segment_key(s) == seg_k for s in segments_by_id.values()):
                                witness_keys.append(seg_k)
                            if not compute_scalar_answer:
                                return _witness_only_result(witness_keys, witness_object_ids=[foot_id])
                            ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
                            return {
                                "witness_verified": True,
                                "witness_keys": witness_keys,
                                "witness_object_ids": [foot_id],
                                "answer": ans["text"],
                                "answer_exact": ans,
                            }
            return None

        if gk == "distance_line_plane":
            ln = _resolve_line(ops.get("line"))
            pl = _resolve_plane(ops.get("plane"))
            if not ln or not pl:
                return None
            lnk, plk = canonical_line_key(ln), canonical_plane_key(pl)
            transfers = [rel[1][2] for rel in relations if rel[0] == "distance_transfer_line_to_point" and rel[1][0] == lnk and rel[1][1] == plk]
            for pk in transfers:
                feet = [rel[1][2] for rel in relations if rel[0] == "perp_point_plane_witness" and rel[1][0] == pk and rel[1][1] == plk]
                if feet:
                    pt_id = (key_to_ids.get(pk) or [None])[0]
                    foot_id = (key_to_ids.get(feet[0]) or [None])[0]
                    if pt_id in points_by_id and foot_id in points_by_id:
                        d2 = MS.distance_sq(points_by_id[pt_id], points_by_id[foot_id])
                        if d2 == MS.distance_sq_line_plane(ln, pl):
                            if not compute_scalar_answer:
                                return _witness_only_result([lnk, plk, pk, feet[0]], witness_object_ids=[foot_id])
                            ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
                            return {
                                "witness_verified": True,
                                "witness_keys": [lnk, plk, pk, feet[0]],
                                "answer": ans["text"],
                                "answer_exact": ans,
                            }
            return None

        if gk == "distance_skew_lines":
            l1 = _resolve_line(ops.get("line1"))
            l2 = _resolve_line(ops.get("line2"))
            if not l1 or not l2:
                return None
            k1, k2 = canonical_line_key(l1), canonical_line_key(l2)
            pair_sorted = tuple(sorted((k1, k2)))
            if not MS.skew_lines(l1, l2):
                # `distance_skew_lines` is the planner lowering of the general "distance between two lines" ask.
                # Classify exactly before measuring: only DISTINCT PARALLEL lines carry a positive line-line distance
                # witnessed by a perpendicular dropped from a point of one line to the other line. Intersecting or
                # coincident lines are rejected by the planner precondition gate; here they are simply not witnessed.
                if not MS.parallel_lines(l1, l2):
                    return None
                d2_par = MS.distance_sq_parallel_lines(l1, l2)
                if d2_par == 0:
                    return None
                for rel in relations:
                    if rel[0] != "perp_point_line_witness":
                        continue
                    src_pk, tgt_lk, foot_pk = rel[1]
                    if tgt_lk == k2:
                        src_host = l1
                    elif tgt_lk == k1:
                        src_host = l2
                    else:
                        continue
                    src_id = (key_to_ids.get(src_pk) or [None])[0]
                    foot_id = (key_to_ids.get(foot_pk) or [None])[0]
                    if not src_id or not foot_id or src_id not in points_by_id or foot_id not in points_by_id:
                        continue
                    src_pt, foot_pt = points_by_id[src_id], points_by_id[foot_id]
                    if MS.distance_sq_point_line(src_pt, src_host) != 0:
                        continue
                    d2 = MS.distance_sq(src_pt, foot_pt)
                    if d2 > 0 and d2 == d2_par:
                        if not compute_scalar_answer:
                            return _witness_only_result([k1, k2, src_pk, foot_pk], witness_object_ids=[src_id, foot_id], extra={"line_relation": "parallel_distinct"})
                        ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
                        return {
                            "witness_verified": True,
                            "witness_keys": [k1, k2, src_pk, foot_pk],
                            "witness_object_ids": [src_id, foot_id],
                            "line_relation": "parallel_distinct",
                            "answer": ans["text"],
                            "answer_exact": ans,
                        }
                return None
            d2_ref = MS.distance_sq_skew_lines(l1, l2)
            for rel in relations:
                if rel[0] == "common_perpendicular_witness" and tuple(sorted((rel[1][0], rel[1][1]))) == pair_sorted:
                    if ops.get("construction_only") or not compute_scalar_answer:
                        if ops.get("construction_only"):
                            ans_txt = f"common_perpendicular:{rel[1][2]}"
                            ax: dict[str, Any] = {
                                "text": ans_txt,
                                "kind": "common_perpendicular",
                                "line1": list(ops.get("line1") or ()),
                                "line2": list(ops.get("line2") or ()),
                                "segment_key": rel[1][2],
                                "dim": 0,
                                "unit": "",
                            }
                            if not compute_scalar_answer:
                                ax["mode"] = "witness_only"
                                ax["witness_verified"] = True
                            return {
                                "witness_verified": True,
                                **({"witness_only": True} if not compute_scalar_answer else {}),
                                "witness_keys": [k1, k2, rel[1][2]],
                                "answer": "" if not compute_scalar_answer else ans_txt,
                                "answer_exact": ax,
                            }
                        return _witness_only_result([k1, k2, rel[1][2]])
                    ans = format_exact_unit_answer(MS.sqrt_rational(d2_ref), unit=unit, dim=1)
                    return {"witness_verified": True, "witness_keys": [k1, k2, rel[1][2]], "answer": ans["text"], "answer_exact": ans}
            if ops.get("construction_only"):
                return None
            for host_k, par_k in ((k1, k2), (k2, k1)):
                planes_par = [
                    rel[1][1]
                    for rel in relations
                    if rel[0] == "parallel_line_plane" and rel[1][0] == par_k
                    and ("line_in_plane", (host_k, rel[1][1])) in relations
                ]
                for plk in planes_par:
                    for rel in relations:
                        if rel[0] == "perp_point_plane_witness" and rel[1][1] == plk:
                            pt_id = (key_to_ids.get(rel[1][0]) or [None])[0]
                            foot_id = (key_to_ids.get(rel[1][2]) or [None])[0]
                            if pt_id in points_by_id and foot_id in points_by_id:
                                d2 = MS.distance_sq(points_by_id[pt_id], points_by_id[foot_id])
                                if d2 == d2_ref:
                                    if not compute_scalar_answer:
                                        return _witness_only_result([k1, k2, plk, rel[1][0], rel[1][2]], witness_object_ids=[pt_id, foot_id])
                                    ans = format_exact_unit_answer(MS.sqrt_rational(d2), unit=unit, dim=1)
                                    return {
                                        "witness_verified": True,
                                        "witness_keys": [k1, k2, plk, rel[1][0], rel[1][2]],
                                        "answer": ans["text"],
                                        "answer_exact": ans,
                                    }
            return None

        if gk == "angle_line_plane":
            ln = _resolve_line(ops.get("line"))
            pl = _resolve_plane(ops.get("plane"))
            if not ln or not pl:
                return None
            lnk, plk = canonical_line_key(ln), canonical_plane_key(pl)
            sin_sq = MS.sin_sq_line_plane(ln, pl)
            if sin_sq == 0 or sin_sq == 1:
                deg_s = "0°" if sin_sq == 0 else "90°"
                has_rel = (
                    (("parallel_line_plane", (lnk, plk)) in relations)
                    or (("perp_line_plane", (lnk, plk)) in relations)
                )
                if not has_rel:
                    return None
                if not compute_scalar_answer:
                    return _witness_only_result([lnk, plk])
                return {"witness_verified": True, "witness_keys": [lnk, plk], "answer": deg_s, "answer_exact": {"text": deg_s, "dim": 0, "unit": ""}}
            meets = [rel[1][2] for rel in relations if rel[0] == "line_plane_intersection_witness" and rel[1][0] == lnk and rel[1][1] == plk]
            if not meets:
                meets = [
                    canonical_point_key(mpt)
                    for _mid, mpt in sorted(points_by_id.items())
                    if pl.signed_eval(mpt) == 0
                    and ("point_on_line", (canonical_point_key(mpt), lnk)) in relations
                    and MS.distance_sq_point_line(mpt, ln) == 0
                ]
            feet = [rel[1] for rel in relations if rel[0] == "perp_point_plane_witness" and rel[1][1] == plk]
            if not meets:
                return None
            meet_id = (key_to_ids.get(meets[0]) or [None])[0]
            if meet_id:
                for src_pk, _, fk in feet:
                    src_id = (key_to_ids.get(src_pk) or [None])[0]
                    foot_id = (key_to_ids.get(fk) or [None])[0]
                    if src_id and foot_id and src_pk != meets[0]:
                        if MS.distance_sq_point_line(points_by_id[src_id], ln) == 0:
                            proj_seg_k = canonical_segment_key(E.Segment3.between(points_by_id[meet_id], points_by_id[foot_id]))
                            proj_ln_k = canonical_line_key(E.Line3.through(points_by_id[meet_id], points_by_id[foot_id]))
                            matched_seg = any(canonical_segment_key(s) == proj_seg_k for s in segments_by_id.values())
                            matched_ln = any(canonical_line_key(l) == proj_ln_k for l in lines_by_id.values())
                            if matched_seg or matched_ln:
                                wkeys = [lnk, plk, meets[0], src_pk, fk]
                                if matched_seg:
                                    wkeys.append(proj_seg_k)
                                if matched_ln:
                                    wkeys.append(proj_ln_k)
                                w_oids = [oid for oid in (meet_id, src_id, foot_id) if oid]
                                if not compute_scalar_answer:
                                    return _witness_only_result(wkeys, witness_object_ids=w_oids)
                                cos_sq = MS.cos_sq_line_plane(ln, pl)
                                ans = _format_angle_answer(cos_sq, mode=ops.get("output_mode", "cos_or_deg"))
                                return {"witness_verified": True, "witness_keys": wkeys, "witness_object_ids": w_oids, "answer": ans, "answer_exact": {"text": ans, "cos_sq": _fmt_frac(cos_sq), "dim": 0, "unit": ""}}
            proj_lns = [
                rel[1][2]
                for rel in relations
                if rel[0] == "line_plane_projection_witness" and rel[1][0] == lnk and rel[1][1] == plk
            ]
            if proj_lns:
                proj_ln_id = (key_to_ids.get(proj_lns[0]) or [None])[0]
                if not compute_scalar_answer:
                    return _witness_only_result([lnk, plk, meets[0], proj_lns[0]], witness_object_ids=[oid for oid in (meet_id, proj_ln_id) if oid])
                cos_sq = MS.cos_sq_line_plane(ln, pl)
                ans = _format_angle_answer(cos_sq, mode=ops.get("output_mode", "cos_or_deg"))
                return {
                    "witness_verified": True,
                    "witness_keys": [lnk, plk, meets[0], proj_lns[0]],
                    "witness_object_ids": [oid for oid in (meet_id, proj_ln_id) if oid],
                    "answer": ans,
                    "answer_exact": {"text": ans, "cos_sq": _fmt_frac(cos_sq), "dim": 0, "unit": ""},
                }
            return None

        if gk == "angle_lines":
            l1 = _resolve_line(ops.get("line1"))
            l2 = _resolve_line(ops.get("line2"))
            if not l1 or not l2:
                return None
            k1, k2 = canonical_line_key(l1), canonical_line_key(l2)
            cand_pairs: list[tuple[E.Line3, E.Line3, list[str]]] = [(l1, l2, [k1, k2])]
            for rel in relations:
                if rel[0] == "parallel_lines":
                    a_k, b_k = rel[1]
                    if a_k == k1 or b_k == k1:
                        other_k = b_k if a_k == k1 else a_k
                        if other_k != k1:
                            id_other = (key_to_ids.get(other_k) or [None])[0]
                            if id_other in lines_by_id:
                                cand_pairs.append((lines_by_id[id_other], l2, [k1, k2, other_k]))
                    if a_k == k2 or b_k == k2:
                        other_k = b_k if a_k == k2 else a_k
                        if other_k != k2:
                            id_other = (key_to_ids.get(other_k) or [None])[0]
                            if id_other in lines_by_id:
                                cand_pairs.append((l1, lines_by_id[id_other], [k1, k2, other_k]))
            cos_sq = MS.cos_sq_between_lines(l1, l2) if compute_scalar_answer else None
            for la, lb, wk in cand_pairs:
                if la.direction.cross(lb.direction).is_zero():
                    if not compute_scalar_answer:
                        return _witness_only_result(wk)
                    ans = "0°"
                    return {"witness_verified": True, "witness_keys": wk, "answer": ans, "answer_exact": {"text": ans, "cos_sq": "1", "dim": 0, "unit": ""}}
                if (lb.point - la.point).dot(la.direction.cross(lb.direction)) == 0:
                    try:
                        ipt = K.intersect_line_line(la, lb)
                        if canonical_point_key(ipt) in key_to_ids:
                            if not compute_scalar_answer:
                                return _witness_only_result([*wk, canonical_point_key(ipt)])
                            assert cos_sq is not None
                            ans = _format_angle_answer(cos_sq, mode=ops.get("output_mode", "cos_or_deg"))
                            return {"witness_verified": True, "witness_keys": [*wk, canonical_point_key(ipt)], "answer": ans, "answer_exact": {"text": ans, "cos_sq": _fmt_frac(cos_sq), "dim": 0, "unit": ""}}
                    except E.GeometryError:
                        pass
            return None

        if gk == "angle_plane_plane":
            p1 = _resolve_plane(ops.get("plane1"))
            p2 = _resolve_plane(ops.get("plane2"))
            if not p1 or not p2:
                return None
            pk1, pk2 = canonical_plane_key(p1), canonical_plane_key(p2)
            cos_sq = MS.cos_sq_between_planes(p1, p2) if compute_scalar_answer else None
            for rel in relations:
                if rel[0] == "dihedral_linear_angle_witness" and tuple(sorted((rel[1][0], rel[1][1]))) == tuple(sorted((pk1, pk2))):
                    if not compute_scalar_answer:
                        return _witness_only_result(list(rel[1]))
                    assert cos_sq is not None
                    ans = _format_angle_answer(cos_sq, mode=ops.get("output_mode", "cos_or_deg"))
                    return {"witness_verified": True, "witness_keys": list(rel[1]), "answer": ans, "answer_exact": {"text": ans, "cos_sq": _fmt_frac(cos_sq), "dim": 0, "unit": ""}}
            edges = [rel[1][2] for rel in relations if rel[0] == "planes_intersection_line" and tuple(sorted((rel[1][0], rel[1][1]))) == tuple(sorted((pk1, pk2)))]
            if edges:
                ek = edges[0]
                perp_feet = [(rel[1][0], rel[1][2]) for rel in relations if rel[0] == "perp_point_line_witness" and rel[1][1] == ek]
                plane_perps = [
                    rel[1][1]
                    for rel in relations
                    if rel[0] == "perp_line_plane" and rel[1][0] == ek
                ]
                for src_pk, fk in perp_feet:
                    for plp_k in plane_perps:
                        if ("point_on_plane", (src_pk, plp_k)) in relations and ("point_on_plane", (fk, plp_k)) in relations:
                            if not compute_scalar_answer:
                                return _witness_only_result([pk1, pk2, ek, src_pk, fk, plp_k])
                            assert cos_sq is not None
                            ans = _format_angle_answer(cos_sq, mode=ops.get("output_mode", "cos_or_deg"))
                            return {"witness_verified": True, "witness_keys": [pk1, pk2, ek, src_pk, fk, plp_k], "answer": ans, "answer_exact": {"text": ans, "cos_sq": _fmt_frac(cos_sq), "dim": 0, "unit": ""}}
                # Additive compositional path: two-face perpendicular plane intersection cut
                for plp_k in plane_perps:
                    pair1 = tuple(sorted((pk1, plp_k)))
                    pair2 = tuple(sorted((pk2, plp_k)))
                    r1s = [rel[1][2] for rel in relations if rel[0] == "planes_intersection_line" and tuple(sorted((rel[1][0], rel[1][1]))) == pair1]
                    r2s = [rel[1][2] for rel in relations if rel[0] == "planes_intersection_line" and tuple(sorted((rel[1][0], rel[1][1]))) == pair2]
                    if r1s and r2s:
                        if not compute_scalar_answer:
                            return _witness_only_result([pk1, pk2, ek, plp_k, r1s[0], r2s[0]])
                        assert cos_sq is not None
                        ans = _format_angle_answer(cos_sq, mode=ops.get("output_mode", "cos_or_deg"))
                        return {
                            "witness_verified": True,
                            "witness_keys": [pk1, pk2, ek, plp_k, r1s[0], r2s[0]],
                            "answer": ans,
                            "answer_exact": {"text": ans, "cos_sq": _fmt_frac(cos_sq), "dim": 0, "unit": ""},
                        }
            return None

        if gk == "polygon_area":
            pts = [_resolve_point(x) for x in (ops.get("points") or ())]
            if len(pts) < 3 or not all(pts):
                return None
            verts = [p[1] for p in pts]
            seg_keys = []
            for i in range(len(verts)):
                sk = canonical_segment_key(E.Segment3.between(verts[i], verts[(i + 1) % len(verts)]))
                if not any(canonical_segment_key(s) == sk for s in segments_by_id.values()):
                    return None
                seg_keys.append(sk)
            if not compute_scalar_answer:
                return _witness_only_result(seg_keys)
            area_ex = MS.area_polygon(verts)
            ans = format_exact_unit_answer(area_ex, unit=unit, dim=2)
            return {"witness_verified": True, "witness_keys": seg_keys, "answer": ans["text"], "answer_exact": ans}

        if gk == "section_area":
            pl = _resolve_plane(ops.get("plane"))
            if not pl:
                return None
            plk = canonical_plane_key(pl)
            for sid, sec in sections_by_id.items():
                if all(pl.signed_eval(v) == 0 for v in sec.polygon):
                    wkeys = [plk, canonical_polygon_key(sec.polygon, "sec")]
                    if not compute_scalar_answer:
                        return _witness_only_result(wkeys, witness_object_ids=[sid])
                    area_ex = MS.area_section(sec)
                    ans = format_exact_unit_answer(area_ex, unit=unit, dim=2)
                    return {"witness_verified": True, "witness_keys": wkeys, "answer": ans["text"], "answer_exact": ans}
            return None

        if gk == "construct_section":
            pl = _resolve_plane(ops.get("plane"))
            if not pl:
                return None
            plk = canonical_plane_key(pl)
            for sid, sec in sections_by_id.items():
                if len(sec.polygon) >= 3 and all(pl.signed_eval(v) == 0 for v in sec.polygon):
                    wkeys = [plk, canonical_polygon_key(sec.polygon, "sec")]
                    if not compute_scalar_answer:
                        return _witness_only_result(
                            wkeys,
                            witness_object_ids=[sid],
                            extra={
                                "answer_exact": {
                                    "mode": "witness_only",
                                    "witness_verified": True,
                                    "goal_kind": gk,
                                    "kind": "section",
                                    "vertex_count": len(sec.polygon),
                                }
                            },
                        )
                    area_ex = MS.area_section(sec)
                    area_ans = format_exact_unit_answer(area_ex, unit=unit, dim=2)
                    ans_txt = f"section:{len(sec.polygon)}_vertices"
                    return {
                        "witness_verified": True,
                        "witness_keys": wkeys,
                        "answer": ans_txt,
                        "answer_exact": {
                            "text": ans_txt,
                            "kind": "section",
                            "vertex_count": len(sec.polygon),
                            "area": area_ans,
                        },
                    }
            return None

        if gk == "construct_intersection_line":
            p1 = _resolve_plane(ops.get("plane1"))
            p2 = _resolve_plane(ops.get("plane2"))
            if not p1 or not p2:
                return None
            pk1, pk2 = canonical_plane_key(p1), canonical_plane_key(p2)
            if pk1 == pk2:
                return None
            pair_k = tuple(sorted((pk1, pk2)))
            for rel in relations:
                if rel[0] == "planes_intersection_line" and tuple(sorted((rel[1][0], rel[1][1]))) == pair_k:
                    ek = rel[1][2]
                    ans_txt = f"intersection_line:{ek}"
                    ax_il: dict[str, Any] = {"text": ans_txt, "kind": "intersection_line", "line_key": ek}
                    if not compute_scalar_answer:
                        ax_il["mode"] = "witness_only"
                        ax_il["witness_verified"] = True
                    return {
                        "witness_verified": True,
                        **({"witness_only": True} if not compute_scalar_answer else {}),
                        "witness_keys": [pk1, pk2, ek],
                        "answer": "" if not compute_scalar_answer else ans_txt,
                        "answer_exact": ax_il,
                    }
            return None

        if gk == "solid_volume":
            base_raw = ops.get("base") or ()
            base_pts = [_resolve_point(x) for x in base_raw]
            if len(base_pts) < 3 or not all(base_pts):
                return None
            base_pl = _resolve_plane(list(base_raw[:3]))
            if not base_pl:
                return None
            if any(base_pl.signed_eval(p[1]) != 0 for p in base_pts):
                return None
            plk = canonical_plane_key(base_pl)
            base_v = [p[1] for p in base_pts]

            apex = _resolve_point(ops.get("apex")) if ops.get("apex") else None
            if apex is not None:
                ak = canonical_point_key(apex[1])
                if base_pl.signed_eval(apex[1]) == 0:
                    return None
                feet = [rel[1][2] for rel in relations if rel[0] == "perp_point_plane_witness" and rel[1][0] == ak and rel[1][1] == plk]
                if not feet:
                    return None
                if not compute_scalar_answer:
                    return _witness_only_result([ak, plk, feet[0]])
                signed_sum = Fraction(0)
                for i in range(1, len(base_v) - 1):
                    signed_sum += MS.det3(base_v[0] - apex[1], base_v[i] - apex[1], base_v[i + 1] - apex[1])
                vol_frac = abs(signed_sum) / 6
                vol_sq = vol_frac * vol_frac * M.volume_det_factor_sq()
                vol_ex = MS.sqrt_rational(vol_sq)
                ans = format_exact_unit_answer(vol_ex, unit=unit, dim=3)
                return {"witness_verified": True, "witness_keys": [ak, plk, feet[0]], "answer": ans["text"], "answer_exact": ans}

            top_raw = ops.get("top_vertices") or ()
            top_pts = [_resolve_point(x) for x in top_raw]
            if len(top_pts) == len(base_pts) and all(top_pts):
                t0 = top_pts[0][1]
                h0 = base_pl.signed_eval(t0)
                if h0 == 0 or any(base_pl.signed_eval(tp[1]) != h0 for tp in top_pts):
                    return None
                for tp in top_pts:
                    tk = canonical_point_key(tp[1])
                    feet = [rel[1][2] for rel in relations if rel[0] == "perp_point_plane_witness" and rel[1][0] == tk and rel[1][1] == plk]
                    if feet:
                        if not compute_scalar_answer:
                            return _witness_only_result([tk, plk, feet[0]])
                        signed_sum = Fraction(0)
                        for i in range(1, len(base_v) - 1):
                            signed_sum += MS.det3(base_v[i] - base_v[0], base_v[i + 1] - base_v[0], t0 - base_v[0])
                        vol_frac = abs(signed_sum) / 2
                        vol_sq = vol_frac * vol_frac * M.volume_det_factor_sq()
                        vol_ex = MS.sqrt_rational(vol_sq)
                        ans = format_exact_unit_answer(vol_ex, unit=unit, dim=3)
                        return {"witness_verified": True, "witness_keys": [tk, plk, feet[0]], "answer": ans["text"], "answer_exact": ans}

        if gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
            sph_map = spheres_by_id or {}
            sol_map = solids_by_id or {}
            poly_main = sol_map.get("solid_main") or next(iter(sol_map.values()), None)
            if poly_main is None:
                return None
            for _sid, sw in sorted(sph_map.items()):
                ck = canonical_point_key(sw.center)
                sk = canonical_sphere_key(sw.center, sw.radius_sq)
                if ("circumscribed_sphere_witness", (ck, sk)) not in relations:
                    continue
                if any(MS.distance_sq(sw.center, v) != sw.radius_sq for v in poly_main.vertices):
                    continue
                if not compute_scalar_answer:
                    return _witness_only_result([ck, sk], witness_object_ids=[_sid])
                if gk == "circumscribed_sphere_radius":
                    val_ex = MS.sqrt_rational(sw.radius_sq)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=1)
                elif gk == "circumscribed_sphere_surface_area":
                    val_ex = R.times_rational(R.radical(1, 1, 1), Fraction(4) * sw.radius_sq)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=2)
                else:
                    val_ex = R.multiply(R.times_rational(R.radical(1, 1, 1), Fraction(4, 3) * sw.radius_sq), MS.sqrt_rational(sw.radius_sq))
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=3)
                return {"witness_verified": True, "witness_keys": [ck, sk], "answer": ans["text"], "answer_exact": ans}
            return None

        if gk in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
            sph_map = spheres_by_id or {}
            sol_map = solids_by_id or {}
            poly_main = sol_map.get("solid_main") or next(iter(sol_map.values()), None)
            if poly_main is None:
                return None
            for _sid, sw in sorted(sph_map.items()):
                ck = canonical_point_key(sw.center)
                sk = canonical_sphere_key(sw.center, sw.radius_sq)
                if ("inscribed_sphere_witness", (ck, sk)) not in relations:
                    continue
                if not compute_scalar_answer:
                    return _witness_only_result([ck, sk], witness_object_ids=[_sid])
                if gk == "inscribed_sphere_radius":
                    val_ex = MS.sqrt_rational(sw.radius_sq)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=1)
                elif gk == "inscribed_sphere_surface_area":
                    val_ex = R.times_rational(R.radical(1, 1, 1), Fraction(4) * sw.radius_sq)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=2)
                else:
                    val_ex = R.multiply(R.times_rational(R.radical(1, 1, 1), Fraction(4, 3) * sw.radius_sq), MS.sqrt_rational(sw.radius_sq))
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=3)
                return {"witness_verified": True, "witness_keys": [ck, sk], "answer": ans["text"], "answer_exact": ans}
            return None

        if gk in (
            "sphere_plane_section_radius",
            "sphere_plane_section_area",
            "sphere_plane_section_circumference",
            "construct_sphere_plane_circle",
        ):
            circ_map = circles_by_id or {}
            pl = _resolve_plane(ops.get("plane"))
            if not pl:
                return None
            plk = canonical_plane_key(pl)
            sph_ref = _alias(ops.get("sphere")) if isinstance(ops.get("sphere"), str) else None
            target_sph = (spheres_by_id or {}).get(sph_ref) if sph_ref else None
            target_sk = canonical_sphere_key(target_sph.center, target_sph.radius_sq) if target_sph else None
            for rel in relations:
                if rel[0] != "sphere_plane_circle_witness":
                    continue
                r_sk, r_plk, r_fk, r_ck = rel[1]
                if r_plk != plk or (target_sk is not None and r_sk != target_sk):
                    continue
                c_id = next((cid for cid, cw in sorted(circ_map.items()) if canonical_circle_key(cw.center, cw.radius_sq, cw.normal) == r_ck), None)
                if c_id is None:
                    continue
                cw = circ_map[c_id]
                if not compute_scalar_answer:
                    ax_cw = {"kind": "circle3", "circle_key": r_ck} if gk == "construct_sphere_plane_circle" else None
                    return _witness_only_result([r_sk, r_plk, r_fk, r_ck], witness_object_ids=[c_id], answer_exact_extra=ax_cw)
                if gk == "sphere_plane_section_radius":
                    val_ex = MS.sqrt_rational(cw.radius_sq)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=1)
                elif gk == "sphere_plane_section_area":
                    val_ex = R.times_rational(R.radical(1, 1, 1), cw.radius_sq)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=2)
                elif gk == "sphere_plane_section_circumference":
                    val_ex = R.times_rational(R.multiply(R.radical(1, 1, 1), MS.sqrt_rational(cw.radius_sq)), 2)
                    ans = format_exact_unit_answer(val_ex, unit=unit, dim=1)
                else:
                    r_ans = format_exact_unit_answer(MS.sqrt_rational(cw.radius_sq), unit=unit, dim=1)
                    ans_txt = f"circle:{r_ck}"
                    ans = {"text": ans_txt, "kind": "circle3", "circle_key": r_ck, "radius": r_ans}
                    return {"witness_verified": True, "witness_keys": [r_sk, r_plk, r_fk, r_ck], "answer": ans_txt, "answer_exact": ans}
                return {"witness_verified": True, "witness_keys": [r_sk, r_plk, r_fk, r_ck], "answer": ans["text"], "answer_exact": ans}
            return None

        if gk == "sphere_plane_tangent_point":
            pl = _resolve_plane(ops.get("plane"))
            if not pl:
                return None
            plk = canonical_plane_key(pl)
            sph_ref = _alias(ops.get("sphere")) if isinstance(ops.get("sphere"), str) else None
            target_sph = (spheres_by_id or {}).get(sph_ref) if sph_ref else None
            target_sk = canonical_sphere_key(target_sph.center, target_sph.radius_sq) if target_sph else None
            for rel in relations:
                if rel[0] != "sphere_plane_tangent_witness":
                    continue
                r_sk, r_plk, r_fk = rel[1]
                if r_plk != plk or (target_sk is not None and r_sk != target_sk):
                    continue
                foot_id = (key_to_ids.get(r_fk) or [None])[0]
                if foot_id and foot_id in points_by_id:
                    pt = points_by_id[foot_id]
                    return {
                        "witness_verified": True,
                        "witness_keys": [r_sk, r_plk, r_fk],
                        "witness_object_ids": [foot_id],
                        "answer": f"{foot_id}",
                        "answer_exact": {"text": str(foot_id), "resolved_object_id": foot_id, "xyz": [str(pt.x), str(pt.y), str(pt.z)], "dim": 0, "unit": ""},
                    }
            return None

        if gk in ("curved_section_area", "construct_curved_section"):
            pl = _resolve_plane(ops.get("plane"))
            csec_map = curved_sections_by_id or {}
            if not pl:
                return None
            plk = canonical_plane_key(pl)
            cs_ref = _alias(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else None
            cs_w = (curved_solids_by_id or {}).get(cs_ref) if cs_ref else None
            target_csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq) if cs_w else None
            for rel in relations:
                if rel[0] != "curved_section_witness":
                    continue
                r_csk, r_plk, r_seck = rel[1]
                if r_plk != plk or (target_csk is not None and r_csk != target_csk):
                    continue
                sec_id = next((sid for sid, sw in sorted(csec_map.items()) if canonical_curved_section_key(sw) == r_seck), None)
                if sec_id is None:
                    continue
                sw = csec_map[sec_id]
                if sw.area_sq is None:
                    continue
                if not compute_scalar_answer:
                    ax_csec = {"kind": "curved_section3", "section_type": sw.section_type} if gk == "construct_curved_section" else None
                    return _witness_only_result([r_plk, r_seck], witness_object_ids=[sec_id], answer_exact_extra=ax_csec)
                val_root = MS.sqrt_rational(sw.area_sq)
                val_ex = R.multiply(R.radical(1, 1, 1), val_root) if sw.is_pi_multiple else val_root
                area_ans = format_exact_unit_answer(val_ex, unit=unit, dim=2)
                if gk == "curved_section_area":
                    return {"witness_verified": True, "witness_keys": [r_plk, r_seck], "answer": area_ans["text"], "answer_exact": area_ans}
                ans_txt = f"curved_section:{sw.section_type}"
                return {
                    "witness_verified": True,
                    "witness_keys": [r_plk, r_seck],
                    "answer": ans_txt,
                    "answer_exact": {"text": ans_txt, "kind": "curved_section3", "section_type": sw.section_type, "area": area_ans},
                }
            return None

        if gk == "length_ratio":
            s1 = ops.get("segment1") or ()
            s2 = ops.get("segment2") or ()
            if len(s1) != 2 or len(s2) != 2:
                return None
            p1a, p1b = _resolve_point(s1[0]), _resolve_point(s1[1])
            p2a, p2b = _resolve_point(s2[0]), _resolve_point(s2[1])
            if not (p1a and p1b and p2a and p2b):
                return None
            d1_sq = MS.distance_sq(p1a[1], p1b[1])
            d2_sq = MS.distance_sq(p2a[1], p2b[1])
            if d2_sq <= 0:
                return None
            if not compute_scalar_answer:
                return _witness_only_result([canonical_point_key(p1a[1]), canonical_point_key(p1b[1]), canonical_point_key(p2a[1]), canonical_point_key(p2b[1])])
            try:
                val_ex = MS.sqrt_rational(d1_sq / d2_sq)
            except R.RadicalDomainError as exc:
                raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", str(exc)) from exc
            ans = format_exact_unit_answer(val_ex, unit="", dim=0)
            return {
                "witness_verified": True,
                "witness_keys": [canonical_point_key(p1a[1]), canonical_point_key(p1b[1]), canonical_point_key(p2a[1]), canonical_point_key(p2b[1])],
                "answer": ans["text"],
                "answer_exact": ans,
            }

        if gk in ("curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area"):
            if not _is_euclidean_metric_or_none(chart_metric):
                raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", "Curved measurements require Euclidean metric.")
            c_map = curved_solids_by_id or {}
            sph_map = spheres_by_id or {}
            cs_ref = _alias(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else None
            sph_ref = _alias(ops.get("sphere")) if isinstance(ops.get("sphere"), str) else None
            cs_w = c_map.get(cs_ref) if cs_ref else (c_map.get("csolid_main") or next(iter(sorted(c_map.items())), (None, None))[1])
            sph_w = sph_map.get(sph_ref) if sph_ref else (sph_map.get("sph_main") or next((w for _sid, w in sorted(sph_map.items()) if w.sphere_kind == "given"), None))
            if cs_w is not None:
                csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq)
                if not compute_scalar_answer:
                    return _witness_only_result([csk])
                try:
                    cv_solid = _make_cv_solid(cs_w)
                    kc = CV.KHOI_CONG[cs_w.kind]
                    if gk == "curved_solid_volume":
                        val_ex = CV.the_tich(cv_solid)
                        dim = 3
                    elif gk == "curved_solid_lateral_area":
                        val_ex = CV.dien_tich_mat_cong(cv_solid)
                        dim = 2
                    else:
                        side = CV.dien_tich_mat_cong(cv_solid)
                        n_bases = 1 if kc.vai_dinh == "đỉnh" else 2
                        val_ex = R.add(side, R.times_rational(R.radical(1, 1, 1), cs_w.radius_sq * n_bases))
                        dim = 2
                except (E.GeometryError, R.RadicalDomainError) as exc:
                    raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", str(exc)) from exc
                ans = format_exact_unit_answer(val_ex, unit=unit, dim=dim)
                return {"witness_verified": True, "witness_keys": [csk], "answer": ans["text"], "answer_exact": ans}
            if sph_w is not None:
                if gk == "curved_solid_lateral_area":
                    return None
                sk = canonical_sphere_key(sph_w.center, sph_w.radius_sq)
                if not compute_scalar_answer:
                    return _witness_only_result([sk])
                try:
                    cv_sph = CV.CurvedSolid(kind=CV.LOAI_TU_NGUON["sphere"], anchor=sph_w.center, apex_or_top=None, radius_sq_khai=sph_w.radius_sq)
                    if gk == "curved_solid_volume":
                        val_ex = CV.the_tich(cv_sph)
                        dim = 3
                    else:
                        val_ex = CV.dien_tich_mat_cong(cv_sph)
                        dim = 2
                except (E.GeometryError, R.RadicalDomainError) as exc:
                    raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", str(exc)) from exc
                ans = format_exact_unit_answer(val_ex, unit=unit, dim=dim)
                return {"witness_verified": True, "witness_keys": [sk], "answer": ans["text"], "answer_exact": ans}
            return None

        if gk == "curved_section_radius":
            pl = _resolve_plane(ops.get("plane"))
            csec_map = curved_sections_by_id or {}
            if not pl:
                return None
            plk = canonical_plane_key(pl)
            cs_ref = _alias(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else None
            cs_w = (curved_solids_by_id or {}).get(cs_ref) if cs_ref else None
            target_csk = canonical_curved_solid_key(cs_w.kind, cs_w.anchor, cs_w.apex_or_top, cs_w.radius_sq, height_sq=cs_w.height_sq) if cs_w else None
            for rel in relations:
                if rel[0] != "curved_section_witness":
                    continue
                r_csk, r_plk, r_seck = rel[1]
                if r_plk != plk or (target_csk is not None and r_csk != target_csk):
                    continue
                sec_id = next((sid for sid, sw in sorted(csec_map.items()) if canonical_curved_section_key(sw) == r_seck), None)
                if sec_id is None:
                    continue
                sw = csec_map[sec_id]
                if sw.section_type != "CIRCLE_PERP_AXIS" or sw.radius_sq is None or sw.radius_sq <= 0:
                    continue
                if not compute_scalar_answer:
                    return _witness_only_result([r_plk, r_seck], witness_object_ids=[sec_id])
                ans = format_exact_unit_answer(MS.sqrt_rational(sw.radius_sq), unit=unit, dim=1)
                return {"witness_verified": True, "witness_keys": [r_plk, r_seck], "answer": ans["text"], "answer_exact": ans}
            return None

        if gk in ("curved_volume_ratio", "curved_residual_volume"):
            if not _is_euclidean_metric_or_none(chart_metric):
                raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", "Curved derived volume requires Euclidean metric.")
            c_map = curved_solids_by_id or {}
            cs_ref = _alias(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else None
            target_cs = c_map.get(cs_ref) if cs_ref else None
            target_csk = canonical_curved_solid_key(target_cs.kind, target_cs.anchor, target_cs.apex_or_top, target_cs.radius_sq, height_sq=target_cs.height_sq) if target_cs else None
            pl = _resolve_plane(ops.get("plane")) if ops.get("plane") is not None else None
            target_plk = canonical_plane_key(pl) if pl is not None else None
            sec_rel_keys = {r[1][2] for r in relations if r[0] == "curved_section_witness" and (target_plk is None or r[1][1] == target_plk)}
            for rel in relations:
                if rel[0] != "derived_cone_subsolid_witness":
                    continue
                r_parent_k, r_sec_k, r_sub_k = rel[1]
                if target_csk is not None and r_parent_k != target_csk:
                    continue
                if target_plk is not None and r_sec_k not in sec_rel_keys:
                    continue
                parent_cs = next((w for _sid, w in sorted(c_map.items()) if canonical_curved_solid_key(w.kind, w.anchor, w.apex_or_top, w.radius_sq, height_sq=w.height_sq) == r_parent_k), None)
                sub_cs = next((w for _sid, w in sorted(c_map.items()) if canonical_curved_solid_key(w.kind, w.anchor, w.apex_or_top, w.radius_sq, height_sq=w.height_sq) == r_sub_k), None)
                if parent_cs is None or sub_cs is None:
                    continue
                h_p_sq = _curved_solid_height_sq(parent_cs, chart_metric)
                h_s_sq = _curved_solid_height_sq(sub_cs, chart_metric)
                sub_over_parent_sq = (sub_cs.radius_sq * sub_cs.radius_sq * h_s_sq) / (parent_cs.radius_sq * parent_cs.radius_sq * h_p_sq)
                if not compute_scalar_answer:
                    return _witness_only_result([r_parent_k, r_sec_k, r_sub_k])
                try:
                    sub_over_parent = MS.sqrt_rational(sub_over_parent_sq)
                    if gk == "curved_volume_ratio":
                        role = str(ops.get("numerator_role") or "sub")
                        if role == "parent":
                            ratio_ex = MS.sqrt_rational(Fraction(1) / sub_over_parent_sq)
                        else:
                            ratio_ex = sub_over_parent
                        ans = format_exact_unit_answer(ratio_ex, unit="", dim=0)
                        return {"witness_verified": True, "witness_keys": [r_parent_k, r_sec_k, r_sub_k], "answer": ans["text"], "answer_exact": ans}
                    if not isinstance(sub_over_parent, Fraction) or sub_over_parent >= Fraction(1):
                        v_p = CV.the_tich(_make_cv_solid(parent_cs))
                        v_s = CV.the_tich(_make_cv_solid(sub_cs))
                        v_res = R.add(v_p, R.times_rational(v_s, Fraction(-1)))
                    else:
                        v_p = CV.the_tich(_make_cv_solid(parent_cs))
                        v_res = R.times_rational(v_p, Fraction(1) - sub_over_parent)
                    # Reject non-positive residual volume
                    he_check = v_res.he if isinstance(v_res, R.Radical) else v_res
                    if Fraction(he_check) <= 0:
                        raise VerificationError("NON_POSITIVE_DIMENSION", "L3", "Residual volume must be positive.")
                    ans = format_exact_unit_answer(v_res, unit=unit, dim=3)
                    return {"witness_verified": True, "witness_keys": [r_parent_k, r_sec_k, r_sub_k], "answer": ans["text"], "answer_exact": ans}
                except (E.GeometryError, R.RadicalDomainError) as exc:
                    raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", str(exc)) from exc
            return None

        if gk in (
            "curved_circumscribed_sphere_radius",
            "curved_circumscribed_sphere_surface_area",
            "curved_circumscribed_sphere_volume",
            "curved_inscribed_sphere_radius",
            "curved_inscribed_sphere_surface_area",
            "curved_inscribed_sphere_volume",
        ):
            is_inscribed_curved_gk = gk.startswith("curved_inscribed_sphere_")
            accepted_rels = (
                ("inscribed_sphere_cone_witness", "inscribed_sphere_cylinder_witness")
                if is_inscribed_curved_gk
                else ("circumscribed_sphere_cone_witness", "circumscribed_sphere_cylinder_witness")
            )
            sph_map = spheres_by_id or {}
            c_map = curved_solids_by_id or {}
            cs_ref = _alias(ops.get("curved_solid")) if isinstance(ops.get("curved_solid"), str) else None
            target_cs = c_map.get(cs_ref) if cs_ref else None
            target_csk = canonical_curved_solid_key(target_cs.kind, target_cs.anchor, target_cs.apex_or_top, target_cs.radius_sq, height_sq=target_cs.height_sq) if target_cs else None
            for rel in relations:
                if rel[0] not in accepted_rels:
                    continue
                r_csk, r_ck, r_sk = rel[1]
                if target_csk is not None and r_csk != target_csk:
                    continue
                sw = next((w for _sid, w in sorted(sph_map.items()) if canonical_sphere_key(w.center, w.radius_sq) == r_sk), None)
                if sw is None:
                    continue
                if not compute_scalar_answer:
                    return _witness_only_result([r_csk, r_ck, r_sk])
                try:
                    cv_sph = CV.CurvedSolid(kind=CV.LOAI_TU_NGUON["sphere"], anchor=sw.center, apex_or_top=None, radius_sq_khai=sw.radius_sq)
                    if gk.endswith("_radius"):
                        val_ex = CV.ban_kinh(cv_sph)
                        dim = 1
                    elif gk.endswith("_surface_area"):
                        val_ex = CV.dien_tich_mat_cong(cv_sph)
                        dim = 2
                    else:
                        val_ex = CV.the_tich(cv_sph)
                        dim = 3
                except (E.GeometryError, R.RadicalDomainError) as exc:
                    raise VerificationError("EXACT_DOMAIN_EXCEEDED", "L3", str(exc)) from exc
                ans = format_exact_unit_answer(val_ex, unit=unit, dim=dim)
                return {"witness_verified": True, "witness_keys": [r_csk, r_ck, r_sk], "answer": ans["text"], "answer_exact": ans}
            return None

    return None


def _format_angle_answer(cos_sq: Fraction, mode: str = "cos_or_deg") -> str:
    special = {
        Fraction(1): "0°",
        Fraction(3, 4): "30°",
        Fraction(1, 2): "45°",
        Fraction(1, 4): "60°",
        Fraction(0): "90°",
    }
    if cos_sq in special:
        return special[cos_sq]
    if mode == "cos":
        return f"cos={R.display(MS.sqrt_rational(cos_sq))}"
    return f"cos²={_fmt_frac(cos_sq)}"


def verify_operator_contract_compliance() -> dict[str, Any]:
    """Verify every construction operator has either a live Registry /33 ID or a verified Exact Kernel contract."""
    from app.simulation.geometry_functions import registry

    missing_registry_ids: list[str] = []
    invalid_contracts: list[str] = []
    counts_by_decision: dict[str, int] = {}
    counts_by_authority: dict[str, int] = {}

    for oid, spec in sorted(OPERATOR_SPECS.items()):
        counts_by_decision[spec.unification_decision] = counts_by_decision.get(spec.unification_decision, 0) + 1
        counts_by_authority[spec.verification_authority_kind] = counts_by_authority.get(spec.verification_authority_kind, 0) + 1
        if spec.registry_function_id is not None and spec.registry_function_id not in registry.REGISTRY:
            missing_registry_ids.append(f"{oid}->{spec.registry_function_id}")
        if spec.unification_decision == "MAPPED_DIRECT" and not spec.registry_function_id:
            invalid_contracts.append(f"{oid}: MAPPED_DIRECT missing registry_function_id")
        if not spec.exact_kernel_backing or not spec.exact_verifier or not spec.preconditions or not spec.degeneracy_checks:
            invalid_contracts.append(f"{oid}: incomplete verification/precondition contract metadata")

    return {
        "schema_version": "operator-contract-compliance/1",
        "operator_count": len(OPERATOR_SPECS),
        "registry_33_count": len(registry.REGISTRY),
        "mapped_direct_count": sum(1 for s in OPERATOR_SPECS.values() if s.registry_function_id is not None),
        "counts_by_decision": counts_by_decision,
        "counts_by_authority": counts_by_authority,
        "missing_registry_ids": missing_registry_ids,
        "invalid_contracts": invalid_contracts,
        "compliant": not missing_registry_ids and not invalid_contracts,
    }


def export_operator_inventory() -> list[dict[str, Any]]:
    return [OPERATOR_SPECS[k].to_metadata_dict() for k in sorted(OPERATOR_SPECS)]
