# -*- coding: utf-8 -*-
"""Pre-Flight Test Specification Schema & Capability-Scope Validator for Campaign GACLQ (§4.2).

Validates declarative geometry test specifications BEFORE materialization or planner execution:
1. Required fields & strict types per `spec_kind` (`poly_frame_v1`, `curved_frame_v1`,
   `sphere_frame_v1`, `typed_fact_next_v2`), catching ad-hoc inline harness dicts such as
   SPCSC's malformed `meta_cone_*` (`center`/`apex`/`cut_plane`/`target` -> `KeyError: 'points'`).
2. Object identity & cross-reference integrity across `points`, `lines`, `segments`, `planes`,
   `faces`, `edges`, `extra_planes`, and sequential `pending_constructions`.
3. Fact/relation tuple arity & argument tag integrity, exact rational coordinate checks (rejecting
   `float` / `bool`), SPD Gram `chart_metric` verification, length units, and metamorphic
   transformation parameter checks.
4. Explicit capability-scope check against frozen `ALL_GOAL_KINDS` & `ALL_OPERATOR_SPECS`
   (`SUPPORTED` vs `OUT_OF_SCOPE_GOAL_KIND` / `OUT_OF_SCOPE_OPERATOR`), distinguishing:
   - `HARNESS_BUG` (inline/ad-hoc non-schema keys, bad transformation parameters, typo goal keys)
   - `FIXTURE_BUG` (broken cross-references, degenerate given face plane, invalid payload/quotes)
   - `UNSUPPORTED_CAPABILITY` (well-formed spec requesting out-of-scope goal e.g. `dihedral_angle`)
   - `SYSTEM_BUG` (spec passed pre-flight + capability scope, yet runtime/planner/adapter failed)

STRICT STAGE-B SAFETY: `validate_test_spec` and `validate_and_materialize_spec` NEVER invoke
`DynamicConstructionPlanner.plan()` or `presentation_adapter`.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Sequence

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "generalization-assurance-and-continual-learning-qualification"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"
CPPFV_TOOLS = _RUNS_DIR / "construction-presentation-policy-final-validation" / "tools"
GCRPQ_TOOLS = _RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification" / "tools"
CRPF_TOOLS = _RUNS_DIR / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_TOOLS = _RUNS_DIR / "unified-construction-presentation-final-ss2-qualification" / "tools"

for _p in (str(CPPFV_TOOLS), str(GCRPQ_TOOLS), str(CRPF_TOOLS), str(UCP_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cppfv_common as H  # noqa: E402
from pydantic import ValidationError  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    ALL_GOAL_KINDS,
    ALL_OPERATOR_SPECS,
    RESEARCH_V3_GOAL_KINDS,
    SUPPORTED_GOAL_KINDS,
)
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next import (  # noqa: E402
    TypedFactNextPayloadV2,
    TypedFactNextValidationError,
)

VALIDATOR_SCHEMA_VERSION = "gaclq-spec-validator/1"

GACLQ_WORK_ROOT = Path(
    os.environ.get("AXO_GACLQ_WORK_ROOT") or str(H.STORAGE_ROOT / "research" / "SS2" / "gaclq-working")
)

ALLOWED_SPEC_KINDS = frozenset({
    "poly_frame_v1",
    "curved_frame_v1",
    "sphere_frame_v1",
    "typed_fact_next_v2",
})

SPEC_KIND_CONFIG_KEY: dict[str, str] = {
    "poly_frame_v1": "poly_config",
    "curved_frame_v1": "curved_config",
    "sphere_frame_v1": "sphere_config",
    "typed_fact_next_v2": "payload",
}

ALLOWED_TOP_LEVEL_KEYS = frozenset({
    "case_id",
    "family_bucket",
    "family_cluster_id",
    "base_family_id",
    "title",
    "expected_outcome",
    "expected_failure_code",
    "boundary_category",
    "spec_kind",
    "problem_text",
    "poly_config",
    "curved_config",
    "sphere_config",
    "payload",
    "transformation_params",
    "notes",
})

ALLOWED_EXPECTED_OUTCOMES = frozenset({
    "GOAL_VERIFIED",
    "FAIL_CLOSED_REFUSED",
    "UNSUPPORTED_OPERATOR",
    "OUT_OF_SCOPE_UNSUPPORTED",
    "DEGENERATE_TANGENT_GENERATRIX",
    "DEGENERATE_CONSTRUCTION",
    "MISSING_PRECONDITION",
    "CONTRADICTORY_CONSTRAINTS",
})

DECLARED_UNSUPPORTED_OUTCOMES = frozenset({
    "UNSUPPORTED_OPERATOR",
    "OUT_OF_SCOPE_UNSUPPORTED",
})

ALLOWED_LENGTH_UNITS = frozenset({"1", "a", "b", "c", "r", "R", "cm", "dm", "m", "mm"})
ALLOWED_TFN2_LENGTH_UNITS = frozenset({"1", "a"})

ATTRIBUTION_CLASSES = ("HARNESS_BUG", "FIXTURE_BUG", "UNSUPPORTED_CAPABILITY", "SYSTEM_BUG")
CAPABILITY_SCOPES = ("SUPPORTED", "OUT_OF_SCOPE_GOAL_KIND", "OUT_OF_SCOPE_OPERATOR")

# Goal concepts that exist in Registry /33 or solid-geometry curriculum but are outside frozen ALL_GOAL_KINDS
KNOWN_UNBRIDGED_DOMAIN_GOAL_KINDS = frozenset({
    "dihedral_angle",
    "area_ratio",
    "frustum_volume",
    "frustum_lateral_area",
    "frustum_surface_area",
    "sphere_intersection_circle",
    "unsupported_goal",
})

# Ad-hoc inline harness keys seen in malformed harness builders (e.g. SPCSC `_run_metamorphic_suite` `meta_cone_*`)
KNOWN_ADHOC_HARNESS_CONFIG_KEYS: dict[str, dict[str, str]] = {
    "curved_frame_v1": {
        "center": "Use 'center_label' referencing a point in 'points'.",
        "apex": "Use 'top_label' referencing a point in 'points'.",
        "height": "Encode height via exact 3D coordinates of 'center_label' and 'top_label' in 'points'.",
        "cut_plane": "Declare cutting planes in 'planes' using {'three_points': [...]} or {'point': [...], 'normal': [...]}.",
    },
    "sphere_frame_v1": {
        "center": "Use 'center_label' referencing a point in 'points'.",
        "cut_plane": "Declare cutting planes in 'planes'.",
    },
    "poly_frame_v1": {
        "vertices": "Use 'points' (coordinate map) and 'poly_vertices' (ordered vertex ID list).",
        "cut_plane": "Declare extra cutting planes in 'extra_planes' or 'pending_constructions'.",
    },
}

POLY_ALLOWED_KEYS = frozenset({
    "length_unit",
    "chart_metric",
    "points",
    "poly_vertices",
    "faces",
    "edges",
    "extra_planes",
    "given_relations",
    "pending_constructions",
    "goals",
})
POLY_REQUIRED_KEYS = ("points", "poly_vertices", "faces", "edges", "goals")

CURVED_ALLOWED_KEYS = frozenset({
    "solid_kind",
    "length_unit",
    "chart_metric",
    "center_label",
    "top_label",
    "radius",
    "points",
    "planes",
    "lines",
    "segments",
    "given_relations",
    "goals",
})
CURVED_REQUIRED_KEYS = ("solid_kind", "center_label", "top_label", "radius", "points", "planes", "goals")

SPHERE_ALLOWED_KEYS = frozenset({
    "length_unit",
    "chart_metric",
    "center_label",
    "radius",
    "points",
    "planes",
    "goals",
})
SPHERE_REQUIRED_KEYS = ("center_label", "radius", "points", "planes", "goals")

GIVEN_RELATION_SIGNATURES: dict[str, tuple[str, ...]] = {
    "perp_line_plane": ("ln", "pl"),
    "perp_point_plane_witness": ("pt", "pl", "pt"),
    "perp_lines": ("ln", "ln"),
    "perp_point_line_witness": ("pt", "ln", "pt"),
    "parallel_lines": ("ln", "ln"),
    "parallel_line_plane": ("ln", "pl"),
    "parallel_plane_plane": ("pl", "pl"),
    "parallel_planes": ("pl", "pl"),
    "point_on_line": ("pt", "ln"),
    "point_on_plane": ("pt", "pl"),
    "line_in_plane": ("ln", "pl"),
}

PENDING_OPERATOR_INPUT_SCHEMAS: dict[str, dict[str, str]] = {
    "op.midpoint_segment": {"a": "pt", "b": "pt"},
    "op.divide_segment_ratio": {"a": "pt", "b": "pt"},
    "op.triangle_centroid": {"a": "pt", "b": "pt", "c": "pt"},
    "op.triangle_circumcenter": {"a": "pt", "b": "pt", "c": "pt"},
    "op.triangle_orthocenter": {"a": "pt", "b": "pt", "c": "pt"},
    "op.point_reflection": {"point": "pt", "center": "pt"},
    "op.translate_point_by_vector": {"origin": "pt", "vec_from": "pt", "vec_to": "pt"},
    "op.connect_segment": {"a": "pt", "b": "pt"},
    "op.line_through_points": {"a": "pt", "b": "pt"},
    "op.line_parallel_through_point": {"point": "pt", "line": "ln"},
    "op.plane_through_three_points": {"a": "pt", "b": "pt", "c": "pt"},
    "op.plane_through_point_parallel_plane": {"point": "pt", "plane": "pl"},
    "op.plane_through_point_parallel_two_lines": {"point": "pt", "line1": "ln", "line2": "ln"},
    "op.plane_through_line_parallel_line": {"host_line": "ln", "parallel_to_line": "ln"},
    "op.plane_through_point_perp_line": {"point": "pt", "line": "ln"},
    "op.project_point_to_line": {"point": "pt", "line": "ln"},
    "op.project_point_to_plane": {"point": "pt", "plane": "pl"},
    "op.project_line_to_plane": {"line": "ln", "plane": "pl"},
    "op.line_perp_plane_through_point": {"point": "pt", "plane": "pl"},
    "op.intersect_coplanar_lines": {"line1": "ln", "line2": "ln"},
    "op.intersect_line_plane": {"line": "ln", "plane": "pl"},
    "op.intersect_planes": {"plane1": "pl", "plane2": "pl"},
}

VALID_TRANSFORMATION_KINDS = frozenset({
    "T01_point_renaming",
    "T02_plane_symbol_renaming",
    "T03_dimension_scaling",
    "T04_coefficient_and_unit_swap",
    "T05_equivalent_object_role_swap",
    "T06_point_on_edge_ratio_change",
    "T07_orientation_and_reflection_change",
    "T08_valid_goal_reordering",
    "T09_goal_combination_change",
    "T10_multi_plan_switching",
    "point_plane_renaming",
    "dimension_scaling",
    "coefficient_unit_swap",
    "equivalent_object_role_swap",
    "point_on_edge_ratio_change",
    "orientation_reflection_change",
    "valid_goal_reordering",
    "goal_combination_change",
    "multi_plan_switching",
    "composite_metamorphic",
})


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    attribution_class: str  # HARNESS_BUG | FIXTURE_BUG | UNSUPPORTED_CAPABILITY
    field_path: str
    severity: str = "ERROR"
    remediation: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "attribution_class": self.attribution_class,
            "field_path": self.field_path,
            "severity": self.severity,
            "remediation": self.remediation,
        }


@dataclass(frozen=True)
class GoalScopeAudit:
    goal_index: int
    goal_kind: str
    capability_scope: str  # SUPPORTED | OUT_OF_SCOPE_GOAL_KIND
    tier: str  # V2_FROZEN_30 | V3_RESEARCH_10 | REGISTRY_OR_DOMAIN_UNBRIDGED | UNRECOGNIZED_HARNESS_GOAL
    attribution_class: str | None
    detail: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "goal_index": self.goal_index,
            "goal_kind": self.goal_kind,
            "capability_scope": self.capability_scope,
            "tier": self.tier,
            "attribution_class": self.attribution_class,
            "detail": self.detail,
        }


@dataclass(frozen=True)
class SpecValidationReport:
    schema_version: str
    case_id: str
    spec_kind: str
    expected_outcome: str
    valid: bool
    valid_for_declared_outcome: bool
    schema_and_xref_valid: bool
    capability_scope: str
    primary_attribution: str | None
    checked_invariants: dict[str, bool]
    goal_audits: tuple[GoalScopeAudit, ...]
    issues: tuple[ValidationIssue, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "case_id": self.case_id,
            "spec_kind": self.spec_kind,
            "expected_outcome": self.expected_outcome,
            "valid": self.valid,
            "valid_for_declared_outcome": self.valid_for_declared_outcome,
            "schema_and_xref_valid": self.schema_and_xref_valid,
            "capability_scope": self.capability_scope,
            "primary_attribution": self.primary_attribution,
            "checked_invariants": dict(self.checked_invariants),
            "goal_audits": [g.to_dict() for g in self.goal_audits],
            "issue_count": len(self.issues),
            "issues": [i.to_dict() for i in self.issues],
        }


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(GACLQ_WORK_ROOT), "<GACLQ_WORK>"),
        (str(GACLQ_WORK_ROOT).replace("\\", "/"), "<GACLQ_WORK>"),
    )
    out = txt
    for src, dst in replacements:
        out = out.replace(src, dst)
    return H.sanitize_text(out)


def write_json_clean(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    clean = sanitize_text(raw)
    if H._forbidden_regex().search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def _parse_exact_rational(val: Any) -> Fraction | None:
    if isinstance(val, bool) or isinstance(val, float):
        return None
    if isinstance(val, Fraction):
        return val
    if isinstance(val, int):
        return Fraction(val)
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None
        try:
            return Fraction(s)
        except (ValueError, ZeroDivisionError):
            return None
    return None


def _validate_unit(unit_val: Any, field_path: str, issues: list[ValidationIssue], *, attr: str = "FIXTURE_BUG") -> bool:
    if not isinstance(unit_val, str) or not unit_val.strip():
        issues.append(
            ValidationIssue(
                code="INVALID_LENGTH_UNIT",
                message=f"length_unit must be a non-empty string in {sorted(ALLOWED_LENGTH_UNITS)}, got {unit_val!r}.",
                attribution_class=attr,
                field_path=field_path,
            )
        )
        return False
    if unit_val not in ALLOWED_LENGTH_UNITS:
        issues.append(
            ValidationIssue(
                code="UNRECOGNIZED_LENGTH_UNIT",
                message=f"Unsupported length_unit {unit_val!r}; allowed units: {sorted(ALLOWED_LENGTH_UNITS)}.",
                attribution_class=attr,
                field_path=field_path,
            )
        )
        return False
    return True


def _validate_chart_metric(raw_g: Any, field_path: str, issues: list[ValidationIssue]) -> bool:
    if not isinstance(raw_g, (list, tuple)) or len(raw_g) != 3:
        issues.append(
            ValidationIssue(
                code="INVALID_CHART_METRIC_SHAPE",
                message="chart_metric must be a 3x3 matrix of exact rationals.",
                attribution_class="FIXTURE_BUG",
                field_path=field_path,
            )
        )
        return False
    mat: list[list[Fraction]] = []
    for r_idx, row in enumerate(raw_g):
        if not isinstance(row, (list, tuple)) or len(row) != 3:
            issues.append(
                ValidationIssue(
                    code="INVALID_CHART_METRIC_ROW",
                    message=f"chart_metric row {r_idx} must have length 3.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{field_path}[{r_idx}]",
                )
            )
            return False
        parsed_row: list[Fraction] = []
        for c_idx, cell in enumerate(row):
            fr = _parse_exact_rational(cell)
            if fr is None:
                issues.append(
                    ValidationIssue(
                        code="NON_EXACT_METRIC_ENTRY",
                        message=f"chart_metric[{r_idx}][{c_idx}]={cell!r} is not an exact rational (floats prohibited).",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}[{r_idx}][{c_idx}]",
                    )
                )
                return False
            parsed_row.append(fr)
        mat.append(parsed_row)

    for i in range(3):
        for j in range(i + 1, 3):
            if mat[i][j] != mat[j][i]:
                issues.append(
                    ValidationIssue(
                        code="ASYMMETRIC_CHART_METRIC",
                        message=f"chart_metric is not symmetric at ({i},{j}): {mat[i][j]} != {mat[j][i]}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=field_path,
                    )
                )
                return False
    m1 = mat[0][0]
    m2 = mat[0][0] * mat[1][1] - mat[0][1] * mat[1][0]
    det3 = (
        mat[0][0] * (mat[1][1] * mat[2][2] - mat[1][2] * mat[2][1])
        - mat[0][1] * (mat[1][0] * mat[2][2] - mat[1][2] * mat[2][0])
        + mat[0][2] * (mat[1][0] * mat[2][1] - mat[1][1] * mat[2][0])
    )
    if not (m1 > 0 and m2 > 0 and det3 > 0):
        issues.append(
            ValidationIssue(
                code="NON_SPD_CHART_METRIC",
                message=f"chart_metric failed Sylvester SPD check (minors: {m1}, {m2}, {det3}).",
                attribution_class="FIXTURE_BUG",
                field_path=field_path,
            )
        )
        return False
    return True


def _validate_points_map(
    raw_pts: Any,
    field_path: str,
    issues: list[ValidationIssue],
    *,
    expected_outcome: str,
) -> dict[str, E.Vec3]:
    pts: dict[str, E.Vec3] = {}
    if not isinstance(raw_pts, dict) or not raw_pts:
        issues.append(
            ValidationIssue(
                code="INVALID_POINTS_MAP",
                message="'points' must be a non-empty dict mapping point label -> [x, y, z] exact rationals.",
                attribution_class="FIXTURE_BUG",
                field_path=field_path,
            )
        )
        return pts
    seen_coords: dict[tuple[Fraction, Fraction, Fraction], str] = {}
    for lbl, coords in raw_pts.items():
        if not isinstance(lbl, str) or not lbl.strip():
            issues.append(
                ValidationIssue(
                    code="INVALID_POINT_LABEL",
                    message=f"Point key {lbl!r} must be a non-empty string.",
                    attribution_class="FIXTURE_BUG",
                    field_path=field_path,
                )
            )
            continue
        if not isinstance(coords, (list, tuple)) or len(coords) != 3:
            issues.append(
                ValidationIssue(
                    code="INVALID_POINT_COORDS",
                    message=f"Point {lbl!r} coordinates must be a 3-element list/tuple, got {coords!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{field_path}.{lbl}",
                )
            )
            continue
        parsed = [_parse_exact_rational(c) for c in coords]
        if any(p is None for p in parsed):
            issues.append(
                ValidationIssue(
                    code="NON_EXACT_POINT_COORD",
                    message=f"Point {lbl!r} coordinates {coords!r} must be exact rationals (floats prohibited).",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{field_path}.{lbl}",
                )
            )
            continue
        fx, fy, fz = parsed[0], parsed[1], parsed[2]
        assert fx is not None and fy is not None and fz is not None
        ck = (fx, fy, fz)
        if ck in seen_coords and expected_outcome == "GOAL_VERIFIED":
            issues.append(
                ValidationIssue(
                    code="COINCIDENT_GIVEN_POINTS",
                    message=f"Point {lbl!r} shares identical coordinates {coords!r} with given point {seen_coords[ck]!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{field_path}.{lbl}",
                )
            )
        seen_coords[ck] = lbl
        pts[lbl] = E.Vec3(fx, fy, fz)
    return pts


def _validate_planes_map(
    raw_planes: Any,
    pts: dict[str, E.Vec3],
    field_path: str,
    issues: list[ValidationIssue],
    *,
    required_non_empty: bool,
) -> set[str]:
    plane_ids: set[str] = set()
    if not isinstance(raw_planes, dict) or (required_non_empty and not raw_planes):
        issues.append(
            ValidationIssue(
                code="INVALID_PLANES_MAP",
                message=f"'{field_path}' must be a {'non-empty ' if required_non_empty else ''}dict of plane specs.",
                attribution_class="FIXTURE_BUG",
                field_path=field_path,
            )
        )
        return plane_ids
    for pl_id, pspec in raw_planes.items():
        if not isinstance(pl_id, str) or not pl_id.strip() or not isinstance(pspec, dict):
            issues.append(
                ValidationIssue(
                    code="INVALID_PLANE_ENTRY",
                    message=f"Plane {pl_id!r} must map to a dict spec.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{field_path}.{pl_id}",
                )
            )
            continue
        plane_ids.add(pl_id)
        if "three_points" in pspec:
            tp = pspec.get("three_points")
            if set(pspec.keys()) != {"three_points"} or not isinstance(tp, (list, tuple)) or len(tp) != 3:
                issues.append(
                    ValidationIssue(
                        code="INVALID_PLANE_THREE_POINTS",
                        message=f"Plane {pl_id!r} 'three_points' must contain exactly 3 point IDs.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}.three_points",
                    )
                )
                continue
            if len(set(tp)) != 3:
                issues.append(
                    ValidationIssue(
                        code="DUPLICATE_PLANE_POINTS",
                        message=f"Plane {pl_id!r} 'three_points' {list(tp)} contains duplicate point labels.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}.three_points",
                    )
                )
                continue
            missing = [p for p in tp if not isinstance(p, str) or p not in pts]
            if missing:
                issues.append(
                    ValidationIssue(
                        code="UNKNOWN_POINT_IN_PLANE",
                        message=f"Plane {pl_id!r} references undefined point(s) {missing}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}.three_points",
                    )
                )
                continue
            try:
                E.Plane3.through(pts[tp[0]], pts[tp[1]], pts[tp[2]])
            except E.GeometryError as exc:
                issues.append(
                    ValidationIssue(
                        code="COLLINEAR_GIVEN_PLANE_POINTS",
                        message=f"Plane {pl_id!r} three_points {list(tp)} are collinear ({exc}).",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}.three_points",
                    )
                )
        elif "point" in pspec and "normal" in pspec:
            if set(pspec.keys()) != {"point", "normal"}:
                issues.append(
                    ValidationIssue(
                        code="UNEXPECTED_PLANE_SPEC_KEYS",
                        message=f"Plane {pl_id!r} point-normal spec has unexpected keys {sorted(pspec.keys())}.",
                        attribution_class="HARNESS_BUG",
                        field_path=f"{field_path}.{pl_id}",
                    )
                )
                continue
            p_raw, n_raw = pspec["point"], pspec["normal"]
            if (
                not isinstance(p_raw, (list, tuple))
                or len(p_raw) != 3
                or not isinstance(n_raw, (list, tuple))
                or len(n_raw) != 3
            ):
                issues.append(
                    ValidationIssue(
                        code="INVALID_PLANE_POINT_NORMAL",
                        message=f"Plane {pl_id!r} 'point' and 'normal' must each be 3-element rational lists.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}",
                    )
                )
                continue
            p_fr = [_parse_exact_rational(x) for x in p_raw]
            n_fr = [_parse_exact_rational(x) for x in n_raw]
            if any(x is None for x in p_fr) or any(x is None for x in n_fr):
                issues.append(
                    ValidationIssue(
                        code="NON_EXACT_PLANE_VECTOR",
                        message=f"Plane {pl_id!r} point/normal contains non-exact rational entries.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}",
                    )
                )
                continue
            if all(x == 0 for x in n_fr):
                issues.append(
                    ValidationIssue(
                        code="ZERO_PLANE_NORMAL",
                        message=f"Plane {pl_id!r} has degenerate zero normal vector [0, 0, 0].",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{field_path}.{pl_id}.normal",
                    )
                )
        else:
            issues.append(
                ValidationIssue(
                    code="MALFORMED_PLANE_SPEC",
                    message=f"Plane {pl_id!r} must specify either {{'three_points': [...]}} or {{'point': [...], 'normal': [...]}}.",
                    attribution_class="HARNESS_BUG",
                    field_path=f"{field_path}.{pl_id}",
                )
            )
    return plane_ids


def _validate_given_relations(
    raw_rels: Any,
    avail_pts: set[str],
    avail_lns: set[str],
    avail_pls: set[str],
    field_path: str,
    issues: list[ValidationIssue],
) -> bool:
    if raw_rels is None:
        return True
    if not isinstance(raw_rels, (list, tuple)):
        issues.append(
            ValidationIssue(
                code="INVALID_GIVEN_RELATIONS_TYPE",
                message="given_relations must be a list of [relation_kind, [[tag, obj_id], ...]] tuples.",
                attribution_class="HARNESS_BUG",
                field_path=field_path,
            )
        )
        return False
    ok = True
    for idx, item in enumerate(raw_rels):
        ipath = f"{field_path}[{idx}]"
        if not isinstance(item, (list, tuple)) or len(item) != 2:
            issues.append(
                ValidationIssue(
                    code="INVALID_RELATION_TUPLE_ARITY",
                    message=f"Relation entry {idx} must be [rel_kind, args_list], got {item!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=ipath,
                )
            )
            ok = False
            continue
        rk, rargs = item[0], item[1]
        if not isinstance(rk, str) or rk not in GIVEN_RELATION_SIGNATURES:
            issues.append(
                ValidationIssue(
                    code="UNKNOWN_GIVEN_RELATION_KIND",
                    message=f"Unknown given_relations kind {rk!r}; allowed: {sorted(GIVEN_RELATION_SIGNATURES)}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=ipath,
                )
            )
            ok = False
            continue
        exp_sig = GIVEN_RELATION_SIGNATURES[rk]
        if not isinstance(rargs, (list, tuple)) or len(rargs) != len(exp_sig):
            issues.append(
                ValidationIssue(
                    code="INVALID_RELATION_ARGS_ARITY",
                    message=f"Relation {rk!r} expects {len(exp_sig)} typed args {list(exp_sig)}, got {rargs!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=ipath,
                )
            )
            ok = False
            continue
        for a_idx, (pair, exp_tag) in enumerate(zip(rargs, exp_sig)):
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                issues.append(
                    ValidationIssue(
                        code="INVALID_RELATION_ARG_PAIR",
                        message=f"Relation {rk!r} arg {a_idx} must be [tag, obj_id], got {pair!r}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{ipath}.args[{a_idx}]",
                    )
                )
                ok = False
                continue
            atag, aval = pair[0], pair[1]
            if atag != exp_tag or not isinstance(aval, str):
                issues.append(
                    ValidationIssue(
                        code="RELATION_ARG_TAG_MISMATCH",
                        message=f"Relation {rk!r} arg {a_idx} expects tag {exp_tag!r} + string ID, got {pair!r}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{ipath}.args[{a_idx}]",
                    )
                )
                ok = False
                continue
            if atag == "pt" and aval not in avail_pts:
                issues.append(
                    ValidationIssue(
                        code="UNKNOWN_POINT_IN_RELATION",
                        message=f"Relation {rk!r} references undefined point {aval!r}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{ipath}.args[{a_idx}]",
                    )
                )
                ok = False
            elif atag == "pl" and aval not in avail_pls:
                issues.append(
                    ValidationIssue(
                        code="UNKNOWN_PLANE_IN_RELATION",
                        message=f"Relation {rk!r} references undefined plane {aval!r}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{ipath}.args[{a_idx}]",
                    )
                )
                ok = False
            elif atag == "ln" and aval not in avail_lns:
                issues.append(
                    ValidationIssue(
                        code="UNKNOWN_LINE_IN_RELATION",
                        message=f"Relation {rk!r} references undefined line {aval!r}.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{ipath}.args[{a_idx}]",
                    )
                )
                ok = False
    return ok


def _audit_goal_scope(goal_idx: int, gk: str) -> GoalScopeAudit:
    if gk in SUPPORTED_GOAL_KINDS and gk != "unsupported_goal":
        return GoalScopeAudit(
            goal_index=goal_idx,
            goal_kind=gk,
            capability_scope="SUPPORTED",
            tier="V2_FROZEN_30",
            attribution_class=None,
            detail=f"Goal kind {gk!r} is supported in frozen SUPPORTED_GOAL_KINDS.",
        )
    if gk in RESEARCH_V3_GOAL_KINDS:
        return GoalScopeAudit(
            goal_index=goal_idx,
            goal_kind=gk,
            capability_scope="SUPPORTED",
            tier="V3_RESEARCH_10",
            attribution_class=None,
            detail=f"Goal kind {gk!r} is supported in RESEARCH_V3_GOAL_KINDS.",
        )
    if gk in KNOWN_UNBRIDGED_DOMAIN_GOAL_KINDS:
        return GoalScopeAudit(
            goal_index=goal_idx,
            goal_kind=gk,
            capability_scope="OUT_OF_SCOPE_GOAL_KIND",
            tier="REGISTRY_OR_DOMAIN_UNBRIDGED",
            attribution_class="UNSUPPORTED_CAPABILITY",
            detail=(
                f"Goal kind {gk!r} is outside frozen planner ALL_GOAL_KINDS "
                "(e.g., oriented half-plane dihedral [0°,180°] vs supported acute angle_plane_plane [0°,90°])."
            ),
        )
    return GoalScopeAudit(
        goal_index=goal_idx,
        goal_kind=gk,
        capability_scope="OUT_OF_SCOPE_GOAL_KIND",
        tier="UNRECOGNIZED_HARNESS_GOAL",
        attribution_class="HARNESS_BUG",
        detail=f"Goal kind {gk!r} is unrecognized and not in ALL_GOAL_KINDS.",
    )


def _validate_goal_operands(
    *,
    gk: str,
    ops: dict[str, Any],
    gpath: str,
    spec_kind: str,
    solid_kind: str | None,
    avail_pts: set[str],
    avail_lns: set[str],
    avail_pls: set[str],
    issues: list[ValidationIssue],
) -> None:
    def _is_pt(v: Any) -> bool:
        return isinstance(v, str) and v in avail_pts

    def _is_ln(v: Any) -> bool:
        if isinstance(v, str):
            return v in avail_lns
        if isinstance(v, (list, tuple)) and len(v) == 2:
            return _is_pt(v[0]) and _is_pt(v[1]) and v[0] != v[1]
        return False

    def _is_pl(v: Any) -> bool:
        if isinstance(v, str):
            return v in avail_pls
        if isinstance(v, (list, tuple)) and len(v) >= 3:
            return len(set(v)) == len(v) and all(_is_pt(x) for x in v)
        return False

    def _req_pt(key: str) -> None:
        if not _is_pt(ops.get(key)):
            issues.append(
                ValidationIssue(
                    code="INVALID_GOAL_POINT_OPERAND",
                    message=f"Goal {gk!r} operand {key!r}={ops.get(key)!r} must reference an existing point.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.{key}",
                )
            )

    def _req_ln(key: str) -> None:
        if not _is_ln(ops.get(key)):
            issues.append(
                ValidationIssue(
                    code="INVALID_GOAL_LINE_OPERAND",
                    message=f"Goal {gk!r} operand {key!r}={ops.get(key)!r} must be a valid line ID or [pt1, pt2].",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.{key}",
                )
            )

    def _req_pl(key: str) -> None:
        if not _is_pl(ops.get(key)):
            issues.append(
                ValidationIssue(
                    code="INVALID_GOAL_PLANE_OPERAND",
                    message=f"Goal {gk!r} operand {key!r}={ops.get(key)!r} must be a valid plane ID or >=3 distinct point IDs.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.{key}",
                )
            )

    if gk in ("point_distance", "segment_length"):
        _req_pt("a")
        _req_pt("b")
    elif gk == "construct_point":
        _req_pt("target_object_id")
    elif gk == "distance_point_plane":
        _req_pt("point")
        _req_pl("plane")
    elif gk == "distance_point_line":
        _req_pt("point")
        _req_ln("line")
    elif gk in ("distance_line_plane", "angle_line_plane"):
        _req_ln("line")
        _req_pl("plane")
    elif gk in ("distance_planes", "construct_intersection_line", "angle_plane_plane"):
        _req_pl("plane1")
        _req_pl("plane2")
    elif gk in ("distance_skew_lines", "angle_lines"):
        _req_ln("line1")
        _req_ln("line2")
    elif gk == "polygon_area":
        pts_raw = ops.get("points")
        if not isinstance(pts_raw, (list, tuple)) or len(pts_raw) < 3 or len(set(pts_raw)) != len(pts_raw) or not all(_is_pt(x) for x in pts_raw):
            issues.append(
                ValidationIssue(
                    code="INVALID_GOAL_POLYGON_OPERAND",
                    message=f"Goal {gk!r} operand 'points' must be >=3 distinct defined points.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.points",
                )
            )
    elif gk in ("section_area", "construct_section"):
        if spec_kind != "poly_frame_v1":
            issues.append(
                ValidationIssue(
                    code="GOAL_SPEC_KIND_MISMATCH",
                    message=f"Polyhedral section goal {gk!r} requires 'poly_frame_v1', got {spec_kind!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
        _req_pl("plane")
    elif gk == "solid_volume":
        base_raw = ops.get("base")
        if not isinstance(base_raw, (list, tuple)) or len(base_raw) < 3 or len(set(base_raw)) != len(base_raw) or not all(_is_pt(x) for x in base_raw):
            issues.append(
                ValidationIssue(
                    code="INVALID_SOLID_VOLUME_BASE",
                    message="Goal 'solid_volume' requires 'base' with >=3 distinct defined points.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.base",
                )
            )
        has_apex = "apex" in ops and ops.get("apex") is not None
        has_top = "top_vertices" in ops and ops.get("top_vertices") is not None
        if not has_apex and not has_top:
            issues.append(
                ValidationIssue(
                    code="MISSING_SOLID_VOLUME_APEX_OR_TOP",
                    message="Goal 'solid_volume' requires either 'apex' or 'top_vertices'.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands",
                )
            )
        if has_apex:
            _req_pt("apex")
        if has_top:
            top_raw = ops.get("top_vertices")
            if (
                not isinstance(top_raw, (list, tuple))
                or (isinstance(base_raw, (list, tuple)) and len(top_raw) != len(base_raw))
                or not all(_is_pt(x) for x in top_raw)
            ):
                issues.append(
                    ValidationIssue(
                        code="INVALID_SOLID_VOLUME_TOP",
                        message="Goal 'solid_volume' 'top_vertices' must match len(base) with defined points.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{gpath}.operands.top_vertices",
                    )
                )
    elif gk in (
        "circumscribed_sphere_radius",
        "circumscribed_sphere_surface_area",
        "circumscribed_sphere_volume",
        "inscribed_sphere_radius",
        "inscribed_sphere_surface_area",
        "inscribed_sphere_volume",
    ):
        if spec_kind != "poly_frame_v1":
            issues.append(
                ValidationIssue(
                    code="GOAL_SPEC_KIND_MISMATCH",
                    message=f"Polyhedral sphere goal {gk!r} requires 'poly_frame_v1', got {spec_kind!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
        if "base" in ops:
            b_raw = ops["base"]
            if not isinstance(b_raw, (list, tuple)) or len(b_raw) < 3 or not all(_is_pt(x) for x in b_raw):
                issues.append(
                    ValidationIssue(
                        code="INVALID_SPHERE_BASE_OPERAND",
                        message=f"Goal {gk!r} 'base' must list >=3 defined points.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{gpath}.operands.base",
                    )
                )
    elif gk in (
        "sphere_plane_section_radius",
        "sphere_plane_section_area",
        "sphere_plane_section_circumference",
        "construct_sphere_plane_circle",
        "sphere_plane_tangent_point",
    ):
        if spec_kind != "sphere_frame_v1":
            issues.append(
                ValidationIssue(
                    code="GOAL_SPEC_KIND_MISMATCH",
                    message=f"Sphere-plane goal {gk!r} requires 'sphere_frame_v1', got {spec_kind!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
        _req_pl("plane")
        if "sphere" in ops and ops["sphere"] != "sph_main":
            issues.append(
                ValidationIssue(
                    code="UNKNOWN_SPHERE_OPERAND_ID",
                    message=f"Goal {gk!r} operand 'sphere' must be 'sph_main' on sphere_frame_v1, got {ops['sphere']!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.sphere",
                )
            )
    elif gk in (
        "curved_section_area",
        "construct_curved_section",
        "curved_section_radius",
        "curved_volume_ratio",
        "curved_residual_volume",
    ):
        if spec_kind != "curved_frame_v1":
            issues.append(
                ValidationIssue(
                    code="GOAL_SPEC_KIND_MISMATCH",
                    message=f"Curved section goal {gk!r} requires 'curved_frame_v1', got {spec_kind!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
        _req_pl("plane")
        if "curved_solid" in ops and ops["curved_solid"] != "csolid_main":
            issues.append(
                ValidationIssue(
                    code="UNKNOWN_CURVED_SOLID_ID",
                    message=f"Goal {gk!r} 'curved_solid' must be 'csolid_main', got {ops['curved_solid']!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=f"{gpath}.operands.curved_solid",
                )
            )
        if gk in ("curved_volume_ratio", "curved_residual_volume") and solid_kind != "cone":
            issues.append(
                ValidationIssue(
                    code="CONE_SUBSOLID_GOAL_REQUIRES_CONE",
                    message=f"Goal {gk!r} requires solid_kind='cone', got {solid_kind!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
    elif gk in ("curved_solid_volume", "curved_solid_lateral_area", "curved_solid_surface_area"):
        if spec_kind not in ("curved_frame_v1", "sphere_frame_v1"):
            issues.append(
                ValidationIssue(
                    code="GOAL_SPEC_KIND_MISMATCH",
                    message=f"Goal {gk!r} requires 'curved_frame_v1' or 'sphere_frame_v1', got {spec_kind!r}.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
        if gk == "curved_solid_lateral_area" and spec_kind == "sphere_frame_v1":
            issues.append(
                ValidationIssue(
                    code="SPHERE_LATERAL_AREA_UNDEFINED",
                    message="Goal 'curved_solid_lateral_area' is invalid for sphere_frame_v1 (use surface_area).",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
    elif gk in (
        "curved_circumscribed_sphere_radius",
        "curved_circumscribed_sphere_surface_area",
        "curved_circumscribed_sphere_volume",
    ):
        if spec_kind != "curved_frame_v1" or solid_kind != "cone":
            issues.append(
                ValidationIssue(
                    code="CONE_CIRCUMSPHERE_REQUIRES_CONE",
                    message=f"Goal {gk!r} requires curved_frame_v1 with solid_kind='cone'.",
                    attribution_class="FIXTURE_BUG",
                    field_path=gpath,
                )
            )
    elif gk == "length_ratio":
        for skey in ("segment1", "segment2"):
            sv = ops.get(skey)
            if not isinstance(sv, (list, tuple)) or len(sv) != 2 or not (_is_pt(sv[0]) and _is_pt(sv[1]) and sv[0] != sv[1]):
                issues.append(
                    ValidationIssue(
                        code="INVALID_LENGTH_RATIO_SEGMENT",
                        message=f"Goal 'length_ratio' operand {skey!r} must be [pt1, pt2] of distinct defined points.",
                        attribution_class="FIXTURE_BUG",
                        field_path=f"{gpath}.operands.{skey}",
                    )
                )


def _validate_transformation_params(tparams: Any, issues: list[ValidationIssue]) -> bool:
    if tparams is None:
        return True
    if not isinstance(tparams, dict):
        issues.append(
            ValidationIssue(
                code="INVALID_TRANSFORMATION_PARAMS_TYPE",
                message="transformation_params must be a dict when provided.",
                attribution_class="HARNESS_BUG",
                field_path="transformation_params",
            )
        )
        return False
    ok = True
    tkind = tparams.get("transformation_kind")
    if tkind is not None and (not isinstance(tkind, str) or tkind not in VALID_TRANSFORMATION_KINDS):
        issues.append(
            ValidationIssue(
                code="INVALID_TRANSFORMATION_KIND",
                message=f"Unknown transformation_kind {tkind!r}; allowed: {sorted(VALID_TRANSFORMATION_KINDS)}.",
                attribution_class="HARNESS_BUG",
                field_path="transformation_params.transformation_kind",
            )
        )
        ok = False
    bfam = tparams.get("base_family_id")
    if "base_family_id" in tparams and (not isinstance(bfam, str) or not bfam.strip()):
        issues.append(
            ValidationIssue(
                code="INVALID_BASE_FAMILY_ID",
                message="transformation_params.base_family_id must be a non-empty string.",
                attribution_class="HARNESS_BUG",
                field_path="transformation_params.base_family_id",
            )
        )
        ok = False
    if "scale" in tparams:
        sc = _parse_exact_rational(tparams["scale"])
        if sc is None or sc <= 0:
            issues.append(
                ValidationIssue(
                    code="INVALID_SCALE_FACTOR",
                    message=f"transformation_params.scale={tparams['scale']!r} must be a positive exact rational.",
                    attribution_class="HARNESS_BUG",
                    field_path="transformation_params.scale",
                )
            )
            ok = False
    if "ratio" in tparams:
        rt = _parse_exact_rational(tparams["ratio"])
        if rt is None or not (Fraction(0) < rt < Fraction(1)):
            issues.append(
                ValidationIssue(
                    code="INVALID_TRANSFORM_RATIO",
                    message=f"transformation_params.ratio={tparams['ratio']!r} must lie strictly in (0, 1).",
                    attribution_class="HARNESS_BUG",
                    field_path="transformation_params.ratio",
                )
            )
            ok = False
    if "vmap" in tparams:
        vmap = tparams["vmap"]
        if not isinstance(vmap, dict) or not all(isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip() for k, v in vmap.items()):
            issues.append(
                ValidationIssue(
                    code="INVALID_VMAP_STRUCTURE",
                    message="transformation_params.vmap must map non-empty vertex strings to non-empty vertex strings.",
                    attribution_class="HARNESS_BUG",
                    field_path="transformation_params.vmap",
                )
            )
            ok = False
        elif len(set(vmap.values())) != len(vmap):
            issues.append(
                ValidationIssue(
                    code="COLLIDING_VMAP_TARGETS",
                    message=f"transformation_params.vmap {vmap!r} collapses distinct vertices onto the same label.",
                    attribution_class="HARNESS_BUG",
                    field_path="transformation_params.vmap",
                )
            )
            ok = False
    if "unit" in tparams:
        if not _validate_unit(tparams["unit"], "transformation_params.unit", issues, attr="HARNESS_BUG"):
            ok = False
    return ok


def validate_test_spec(
    spec: Any,
    *,
    allow_declared_unsupported_boundary: bool = False,
) -> SpecValidationReport:
    """Pre-flight validate a single declarative test case specification (ZERO planner/adapter execution)."""
    issues: list[ValidationIssue] = []
    goal_audits: list[GoalScopeAudit] = []
    operator_out_of_scope = False

    if not isinstance(spec, dict):
        issues.append(
            ValidationIssue(
                code="SPEC_NOT_A_DICT",
                message=f"Test specification must be a dict, got {type(spec).__name__}.",
                attribution_class="HARNESS_BUG",
                field_path="<root>",
            )
        )
        return SpecValidationReport(
            schema_version=VALIDATOR_SCHEMA_VERSION,
            case_id="<invalid>",
            spec_kind="<invalid>",
            expected_outcome="<invalid>",
            valid=False,
            valid_for_declared_outcome=False,
            schema_and_xref_valid=False,
            capability_scope="SUPPORTED",
            primary_attribution="HARNESS_BUG",
            checked_invariants={
                "required_fields_and_types": False,
                "object_identity_and_xrefs": False,
                "relation_tuples_and_units": False,
                "transformation_params": False,
                "capability_scope_supported": True,
            },
            goal_audits=(),
            issues=tuple(issues),
        )

    cid = str(spec.get("case_id") or "<missing_case_id>")
    skind = str(spec.get("spec_kind") or "<missing_spec_kind>")
    exp_out = str(spec.get("expected_outcome") or "<missing_expected_outcome>")

    req_fields_ok = True
    xrefs_ok = True
    tuples_units_ok = True

    unexpected_top = set(spec.keys()) - ALLOWED_TOP_LEVEL_KEYS
    if unexpected_top:
        issues.append(
            ValidationIssue(
                code="UNEXPECTED_TOP_LEVEL_KEYS",
                message=f"Unexpected top-level spec keys: {sorted(unexpected_top)}.",
                attribution_class="HARNESS_BUG",
                field_path="<root>",
            )
        )
        req_fields_ok = False

    for req_k in ("case_id", "family_bucket", "title", "expected_outcome", "spec_kind", "problem_text"):
        val = spec.get(req_k)
        if not isinstance(val, str) or not val.strip():
            issues.append(
                ValidationIssue(
                    code="MISSING_REQUIRED_TOP_LEVEL_FIELD",
                    message=f"Required top-level string field {req_k!r} is missing or empty.",
                    attribution_class="FIXTURE_BUG",
                    field_path=req_k,
                )
            )
            req_fields_ok = False

    if isinstance(spec.get("expected_outcome"), str) and spec["expected_outcome"] not in ALLOWED_EXPECTED_OUTCOMES:
        issues.append(
            ValidationIssue(
                code="INVALID_EXPECTED_OUTCOME",
                message=f"expected_outcome={spec['expected_outcome']!r} not in {sorted(ALLOWED_EXPECTED_OUTCOMES)}.",
                attribution_class="FIXTURE_BUG",
                field_path="expected_outcome",
            )
        )
        req_fields_ok = False

    tparams_ok = _validate_transformation_params(spec.get("transformation_params"), issues)

    if skind not in ALLOWED_SPEC_KINDS:
        issues.append(
            ValidationIssue(
                code="UNKNOWN_SPEC_KIND",
                message=f"Unknown spec_kind={skind!r}; allowed: {sorted(ALLOWED_SPEC_KINDS)}.",
                attribution_class="HARNESS_BUG",
                field_path="spec_kind",
            )
        )
        req_fields_ok = False
    else:
        cfg_key = SPEC_KIND_CONFIG_KEY[skind]
        for other_sk, other_ck in SPEC_KIND_CONFIG_KEY.items():
            if other_sk != skind and other_ck in spec:
                issues.append(
                    ValidationIssue(
                        code="MISMATCHED_SPEC_CONFIG_KEY",
                        message=f"spec_kind={skind!r} expects {cfg_key!r} but found mismatched key {other_ck!r}.",
                        attribution_class="HARNESS_BUG",
                        field_path=other_ck,
                    )
                )
                req_fields_ok = False
        cfg = spec.get(cfg_key)
        if not isinstance(cfg, dict):
            issues.append(
                ValidationIssue(
                    code="MISSING_SPEC_CONFIG_DICT",
                    message=f"spec_kind={skind!r} requires dict field {cfg_key!r}.",
                    attribution_class="HARNESS_BUG",
                    field_path=cfg_key,
                )
            )
            req_fields_ok = False
        elif skind == "typed_fact_next_v2":
            if cfg.get("schema_version") != "typed-fact-next/2":
                issues.append(
                    ValidationIssue(
                        code="INVALID_TFN2_SCHEMA_VERSION",
                        message=f"payload.schema_version must be 'typed-fact-next/2', got {cfg.get('schema_version')!r}.",
                        attribution_class="FIXTURE_BUG",
                        field_path="payload.schema_version",
                    )
                )
                req_fields_ok = False
            if isinstance(spec.get("problem_text"), str) and cfg.get("problem_text") != spec.get("problem_text"):
                issues.append(
                    ValidationIssue(
                        code="TFN2_PROBLEM_TEXT_DRIFT",
                        message="Top-level problem_text and payload.problem_text do not match byte-for-byte.",
                        attribution_class="FIXTURE_BUG",
                        field_path="payload.problem_text",
                    )
                )
                xrefs_ok = False
            if "length_unit" in cfg and cfg["length_unit"] is not None:
                if cfg["length_unit"] not in ALLOWED_TFN2_LENGTH_UNITS:
                    issues.append(
                        ValidationIssue(
                            code="INVALID_TFN2_LENGTH_UNIT",
                            message=(
                                f"typed-fact-next/2 payload.length_unit must be in {sorted(ALLOWED_TFN2_LENGTH_UNITS)} "
                                f"(JSON schema enum ['1', 'a']), got {cfg['length_unit']!r}."
                            ),
                            attribution_class="FIXTURE_BUG",
                            field_path="payload.length_unit",
                        )
                    )
                    tuples_units_ok = False
            try:
                parsed_tfn = TypedFactNextPayloadV2.model_validate(cfg)
                pt_src = str(spec.get("problem_text") or "")
                for idx_s, s_item in enumerate(parsed_tfn.solids):
                    if s_item.quote not in pt_src:
                        issues.append(
                            ValidationIssue(
                                code="QUOTE_NOT_IN_PROBLEM_TEXT",
                                message=f"Solid {s_item.solid_id!r} quote {s_item.quote!r} is absent from problem_text.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"payload.solids[{idx_s}].quote",
                            )
                        )
                        xrefs_ok = False
                for idx_p, p_item in enumerate(parsed_tfn.premises):
                    if p_item.quote not in pt_src:
                        issues.append(
                            ValidationIssue(
                                code="QUOTE_NOT_IN_PROBLEM_TEXT",
                                message=f"Premise[{idx_p}] ({p_item.kind}) quote {p_item.quote!r} is absent from problem_text.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"payload.premises[{idx_p}].quote",
                            )
                        )
                        xrefs_ok = False
                for idx_g, mg in enumerate(parsed_tfn.math_goals):
                    if mg.quote not in pt_src:
                        issues.append(
                            ValidationIssue(
                                code="QUOTE_NOT_IN_PROBLEM_TEXT",
                                message=f"MathGoal {mg.goal_id!r} quote {mg.quote!r} is absent from problem_text.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"payload.math_goals[{idx_g}].quote",
                            )
                        )
                        xrefs_ok = False
                    if mg.kind == "area_ratio":
                        goal_audits.append(
                            GoalScopeAudit(
                                goal_index=idx_g,
                                goal_kind="area_ratio",
                                capability_scope="OUT_OF_SCOPE_GOAL_KIND",
                                tier="REGISTRY_OR_DOMAIN_UNBRIDGED",
                                attribution_class="UNSUPPORTED_CAPABILITY",
                                detail="TypedFactNext math_goal kind='area_ratio' is outside frozen construction ALL_GOAL_KINDS.",
                            )
                        )
                    else:
                        gk_desc = f"tfn2:{mg.kind}:{getattr(mg, 'goal_type', None) or mg.kind}"
                        goal_audits.append(
                            GoalScopeAudit(
                                goal_index=idx_g,
                                goal_kind=gk_desc,
                                capability_scope="SUPPORTED",
                                tier="V2_FROZEN_30",
                                attribution_class=None,
                                detail=f"TypedFactNext math_goal {gk_desc!r} maps to supported construction goal scope.",
                            )
                        )
                if not parsed_tfn.math_goals and exp_out == "GOAL_VERIFIED":
                    has_supported_sim = any(
                        sg.kind in ("construct_plane_section", "construct_intersection_line")
                        for sg in parsed_tfn.simulation_goals
                    )
                    if not has_supported_sim:
                        issues.append(
                            ValidationIssue(
                                code="MISSING_EXECUTABLE_CONSTRUCTION_GOAL",
                                message="GOAL_VERIFIED typed_fact_next_v2 spec has no math_goals or section/intersection simulation goal.",
                                attribution_class="FIXTURE_BUG",
                                field_path="payload.math_goals",
                            )
                        )
                        req_fields_ok = False
            except (TypedFactNextValidationError, ValidationError) as exc:
                issues.append(
                    ValidationIssue(
                        code="INVALID_TFN2_PAYLOAD",
                        message=f"TypedFactNextPayloadV2 schema validation failed: {exc}",
                        attribution_class="FIXTURE_BUG",
                        field_path="payload",
                    )
                )
                req_fields_ok = False
        else:
            # Workload frame specs: poly_frame_v1, curved_frame_v1, sphere_frame_v1
            allowed_k = (
                POLY_ALLOWED_KEYS
                if skind == "poly_frame_v1"
                else CURVED_ALLOWED_KEYS
                if skind == "curved_frame_v1"
                else SPHERE_ALLOWED_KEYS
            )
            required_k = (
                POLY_REQUIRED_KEYS
                if skind == "poly_frame_v1"
                else CURVED_REQUIRED_KEYS
                if skind == "curved_frame_v1"
                else SPHERE_REQUIRED_KEYS
            )
            adhoc_hints = KNOWN_ADHOC_HARNESS_CONFIG_KEYS.get(skind, {})
            unexpected_cfg = set(cfg.keys()) - allowed_k
            for uk in sorted(unexpected_cfg):
                hint = adhoc_hints.get(uk, f"Allowed keys for {cfg_key}: {sorted(allowed_k)}.")
                issues.append(
                    ValidationIssue(
                        code="ADHOC_HARNESS_CONFIG_KEY" if uk in adhoc_hints else "UNEXPECTED_CONFIG_KEY",
                        message=f"Unexpected key {uk!r} in {cfg_key}.",
                        attribution_class="HARNESS_BUG",
                        field_path=f"{cfg_key}.{uk}",
                        remediation=hint,
                    )
                )
                req_fields_ok = False

            missing_cfg = [rk for rk in required_k if rk not in cfg]
            if missing_cfg:
                # If ad-hoc harness keys are also present (e.g. meta_cone_*), attribute missing keys to HARNESS_BUG as well!
                attr_missing = "HARNESS_BUG" if unexpected_cfg else "FIXTURE_BUG"
                for mk in missing_cfg:
                    issues.append(
                        ValidationIssue(
                            code="MISSING_REQUIRED_CONFIG_KEY",
                            message=f"Missing required key {mk!r} in {cfg_key} for spec_kind={skind!r}.",
                            attribution_class=attr_missing,
                            field_path=f"{cfg_key}.{mk}",
                        )
                    )
                req_fields_ok = False

            if "length_unit" in cfg:
                if not _validate_unit(cfg["length_unit"], f"{cfg_key}.length_unit", issues):
                    tuples_units_ok = False

            if "chart_metric" in cfg and cfg["chart_metric"] is not None:
                if not _validate_chart_metric(cfg["chart_metric"], f"{cfg_key}.chart_metric", issues):
                    tuples_units_ok = False

            pts = (
                _validate_points_map(cfg.get("points"), f"{cfg_key}.points", issues, expected_outcome=exp_out)
                if "points" in cfg
                else {}
            )
            if "points" in cfg and not pts:
                xrefs_ok = False

            avail_pts = set(pts.keys())
            avail_lns: set[str] = set()
            avail_pls: set[str] = set()
            solid_kind_val: str | None = None

            if skind == "poly_frame_v1":
                pverts = cfg.get("poly_vertices")
                if not isinstance(pverts, (list, tuple)) or len(pverts) < 4 or len(set(pverts)) != len(pverts):
                    issues.append(
                        ValidationIssue(
                            code="INVALID_POLY_VERTICES",
                            message="poly_vertices must list >=4 distinct vertex IDs.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.poly_vertices",
                        )
                    )
                    xrefs_ok = False
                    pverts_set: set[str] = set()
                else:
                    pverts_set = {str(v) for v in pverts}
                    missing_pv = [v for v in pverts if not isinstance(v, str) or v not in avail_pts]
                    if missing_pv:
                        issues.append(
                            ValidationIssue(
                                code="UNKNOWN_POLY_VERTEX",
                                message=f"poly_vertices references undefined point(s) {missing_pv}.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"{cfg_key}.poly_vertices",
                            )
                        )
                        xrefs_ok = False

                faces_raw = cfg.get("faces")
                if not isinstance(faces_raw, (list, tuple)) or len(faces_raw) < 4:
                    issues.append(
                        ValidationIssue(
                            code="INVALID_POLY_FACES",
                            message="poly_config.faces must list >=4 [face_id, [v1, v2, v3, ...]] entries.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.faces",
                        )
                    )
                    xrefs_ok = False
                else:
                    for f_idx, f_item in enumerate(faces_raw):
                        if (
                            not isinstance(f_item, (list, tuple))
                            or len(f_item) != 2
                            or not isinstance(f_item[0], str)
                            or not f_item[0].strip()
                            or not isinstance(f_item[1], (list, tuple))
                            or len(f_item[1]) < 3
                        ):
                            issues.append(
                                ValidationIssue(
                                    code="MALFORMED_FACE_ENTRY",
                                    message=f"Face[{f_idx}] must be [face_id, [>=3 vertex IDs]], got {f_item!r}.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.faces[{f_idx}]",
                                )
                            )
                            xrefs_ok = False
                            continue
                        fname, fverts = f_item[0], list(f_item[1])
                        if fname in avail_pls:
                            issues.append(
                                ValidationIssue(
                                    code="DUPLICATE_FACE_ID",
                                    message=f"Duplicate face plane ID {fname!r}.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.faces[{f_idx}]",
                                )
                            )
                            xrefs_ok = False
                        avail_pls.add(fname)
                        if len(set(fverts)) != len(fverts):
                            issues.append(
                                ValidationIssue(
                                    code="DUPLICATE_VERTEX_IN_FACE",
                                    message=f"Face {fname!r} repeats vertices in {fverts}.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.faces[{f_idx}]",
                                )
                            )
                            xrefs_ok = False
                            continue
                        bad_fv = [v for v in fverts if not isinstance(v, str) or v not in pverts_set or v not in pts]
                        if bad_fv:
                            issues.append(
                                ValidationIssue(
                                    code="FACE_VERTEX_NOT_IN_POLY_VERTICES",
                                    message=f"Face {fname!r} references vertex {bad_fv} absent from poly_vertices/points.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.faces[{f_idx}]",
                                )
                            )
                            xrefs_ok = False
                            continue
                        try:
                            pl_f = E.Plane3.through(pts[fverts[0]], pts[fverts[1]], pts[fverts[2]])
                            if exp_out == "GOAL_VERIFIED":
                                for extra_v in fverts[3:]:
                                    if pl_f.signed_eval(pts[extra_v]) != 0:
                                        issues.append(
                                            ValidationIssue(
                                                code="NON_COPLANAR_FACE_VERTICES",
                                                message=f"Face {fname!r} vertex {extra_v!r} is not coplanar with {fverts[:3]}.",
                                                attribution_class="FIXTURE_BUG",
                                                field_path=f"{cfg_key}.faces[{f_idx}]",
                                            )
                                        )
                                        xrefs_ok = False
                        except E.GeometryError as exc:
                            issues.append(
                                ValidationIssue(
                                    code="COLLINEAR_FACE_VERTICES",
                                    message=f"Face {fname!r} first 3 vertices {fverts[:3]} are collinear ({exc}).",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.faces[{f_idx}]",
                                )
                            )
                            xrefs_ok = False

                edges_raw = cfg.get("edges")
                if not isinstance(edges_raw, (list, tuple)) or len(edges_raw) < 6:
                    issues.append(
                        ValidationIssue(
                            code="INVALID_POLY_EDGES",
                            message="poly_config.edges must list >=6 [u, v] vertex pairs.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.edges",
                        )
                    )
                    xrefs_ok = False
                else:
                    seen_undir: set[tuple[str, str]] = set()
                    for e_idx, edge in enumerate(edges_raw):
                        if not isinstance(edge, (list, tuple)) or len(edge) != 2 or not all(isinstance(x, str) for x in edge):
                            issues.append(
                                ValidationIssue(
                                    code="MALFORMED_EDGE_PAIR",
                                    message=f"Edge[{e_idx}] must be [u, v] string pair, got {edge!r}.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.edges[{e_idx}]",
                                )
                            )
                            xrefs_ok = False
                            continue
                        u, v = edge[0], edge[1]
                        if u == v or u not in avail_pts or v not in avail_pts:
                            issues.append(
                                ValidationIssue(
                                    code="INVALID_EDGE_ENDPOINTS",
                                    message=f"Edge[{e_idx}]=[{u!r}, {v!r}] must connect two distinct defined points.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.edges[{e_idx}]",
                                )
                            )
                            xrefs_ok = False
                            continue
                        undir = (u, v) if u < v else (v, u)
                        if undir in seen_undir:
                            issues.append(
                                ValidationIssue(
                                    code="DUPLICATE_POLY_EDGE",
                                    message=f"Duplicate undirected edge [{u!r}, {v!r}].",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.edges[{e_idx}]",
                                )
                            )
                            xrefs_ok = False
                        seen_undir.add(undir)
                        avail_lns.add(f"ln_{u}_{v}")
                        avail_lns.add(f"ln_{v}_{u}")

                if "extra_planes" in cfg and cfg["extra_planes"] is not None:
                    before_issues = len(issues)
                    extra_pls = _validate_planes_map(
                        cfg["extra_planes"], pts, f"{cfg_key}.extra_planes", issues, required_non_empty=False
                    )
                    if len(issues) > before_issues:
                        xrefs_ok = False
                    avail_pls.update(extra_pls)

                if not _validate_given_relations(
                    cfg.get("given_relations"), avail_pts, avail_lns, avail_pls, f"{cfg_key}.given_relations", issues
                ):
                    tuples_units_ok = False

                # Validate sequential pending_constructions & extend available object IDs
                pcs_raw = cfg.get("pending_constructions")
                if pcs_raw is not None:
                    if not isinstance(pcs_raw, (list, tuple)):
                        issues.append(
                            ValidationIssue(
                                code="INVALID_PENDING_CONSTRUCTIONS_TYPE",
                                message="pending_constructions must be a list of dicts.",
                                attribution_class="HARNESS_BUG",
                                field_path=f"{cfg_key}.pending_constructions",
                            )
                        )
                        req_fields_ok = False
                    else:
                        for pc_idx, pc in enumerate(pcs_raw):
                            pc_path = f"{cfg_key}.pending_constructions[{pc_idx}]"
                            if not isinstance(pc, dict):
                                issues.append(
                                    ValidationIssue(
                                        code="INVALID_PENDING_CONSTRUCTION_ITEM",
                                        message="Each pending_construction must be a dict.",
                                        attribution_class="HARNESS_BUG",
                                        field_path=pc_path,
                                    )
                                )
                                req_fields_ok = False
                                continue
                            for rpk in ("req_id", "operator_id", "output_label", "input_refs"):
                                if rpk not in pc:
                                    issues.append(
                                        ValidationIssue(
                                            code="MISSING_PENDING_CONSTRUCTION_FIELD",
                                            message=f"PendingConstruction missing required key {rpk!r}.",
                                            attribution_class="FIXTURE_BUG",
                                            field_path=f"{pc_path}.{rpk}",
                                        )
                                    )
                                    req_fields_ok = False
                            op_id = pc.get("operator_id")
                            out_lbl = pc.get("output_label")
                            in_refs = pc.get("input_refs")
                            params = pc.get("params") or {}
                            if not isinstance(op_id, str) or op_id not in ALL_OPERATOR_SPECS:
                                issues.append(
                                    ValidationIssue(
                                        code="OUT_OF_SCOPE_OPERATOR",
                                        message=f"PendingConstruction operator_id={op_id!r} is not in ALL_OPERATOR_SPECS.",
                                        attribution_class="UNSUPPORTED_CAPABILITY",
                                        field_path=f"{pc_path}.operator_id",
                                    )
                                )
                                operator_out_of_scope = True
                                continue
                            if not isinstance(in_refs, dict) or not isinstance(params, dict):
                                issues.append(
                                    ValidationIssue(
                                        code="INVALID_PENDING_REFS_OR_PARAMS",
                                        message="PendingConstruction input_refs and params must be dicts.",
                                        attribution_class="HARNESS_BUG",
                                        field_path=pc_path,
                                    )
                                )
                                req_fields_ok = False
                                continue
                            op_in_schema = PENDING_OPERATOR_INPUT_SCHEMAS.get(op_id)
                            if op_in_schema is not None:
                                if set(in_refs.keys()) != set(op_in_schema.keys()):
                                    issues.append(
                                        ValidationIssue(
                                            code="INVALID_PENDING_INPUT_KEYS",
                                            message=f"Operator {op_id!r} expects input_refs keys {sorted(op_in_schema)}, got {sorted(in_refs)}.",
                                            attribution_class="FIXTURE_BUG",
                                            field_path=f"{pc_path}.input_refs",
                                        )
                                    )
                                    xrefs_ok = False
                                else:
                                    for ik, itag in op_in_schema.items():
                                        iv = in_refs[ik]
                                        if itag == "pt" and (not isinstance(iv, str) or iv not in avail_pts):
                                            issues.append(
                                                ValidationIssue(
                                                    code="UNKNOWN_PENDING_POINT_REF",
                                                    message=f"PendingConstruction {op_id!r} input {ik!r}={iv!r} is not a defined point.",
                                                    attribution_class="FIXTURE_BUG",
                                                    field_path=f"{pc_path}.input_refs.{ik}",
                                                )
                                            )
                                            xrefs_ok = False
                                        elif itag == "ln":
                                            ln_ok = (isinstance(iv, str) and iv in avail_lns) or (
                                                isinstance(iv, (list, tuple))
                                                and len(iv) == 2
                                                and all(isinstance(x, str) and x in avail_pts for x in iv)
                                            )
                                            if not ln_ok:
                                                issues.append(
                                                    ValidationIssue(
                                                        code="UNKNOWN_PENDING_LINE_REF",
                                                        message=f"PendingConstruction {op_id!r} input {ik!r}={iv!r} is not a defined line.",
                                                        attribution_class="FIXTURE_BUG",
                                                        field_path=f"{pc_path}.input_refs.{ik}",
                                                    )
                                                )
                                                xrefs_ok = False
                                        elif itag == "pl":
                                            pl_ok = (isinstance(iv, str) and iv in avail_pls) or (
                                                isinstance(iv, (list, tuple))
                                                and len(iv) >= 3
                                                and all(isinstance(x, str) and x in avail_pts for x in iv)
                                            )
                                            if not pl_ok:
                                                issues.append(
                                                    ValidationIssue(
                                                        code="UNKNOWN_PENDING_PLANE_REF",
                                                        message=f"PendingConstruction {op_id!r} input {ik!r}={iv!r} is not a defined plane.",
                                                        attribution_class="FIXTURE_BUG",
                                                        field_path=f"{pc_path}.input_refs.{ik}",
                                                    )
                                                )
                                                xrefs_ok = False
                            if op_id == "op.divide_segment_ratio":
                                r_frac = _parse_exact_rational(params.get("ratio"))
                                if r_frac is None or not (Fraction(0) < r_frac < Fraction(1)):
                                    issues.append(
                                        ValidationIssue(
                                            code="INVALID_DIVIDE_SEGMENT_RATIO",
                                            message=f"op.divide_segment_ratio requires params['ratio'] in (0, 1), got {params.get('ratio')!r}.",
                                            attribution_class="FIXTURE_BUG",
                                            field_path=f"{pc_path}.params.ratio",
                                        )
                                    )
                                    tuples_units_ok = False
                            if isinstance(out_lbl, str) and out_lbl.strip():
                                out_types = ALL_OPERATOR_SPECS[op_id].output_types
                                if "point3" in out_types:
                                    avail_pts.add(out_lbl)
                                if "plane3" in out_types:
                                    avail_pls.add(out_lbl)
                                if "line3" in out_types:
                                    avail_lns.add(out_lbl)

            elif skind == "curved_frame_v1":
                sk_val = cfg.get("solid_kind")
                if sk_val not in ("cone", "cylinder"):
                    if "solid_kind" in cfg:
                        issues.append(
                            ValidationIssue(
                                code="INVALID_CURVED_SOLID_KIND",
                                message=f"curved_config.solid_kind must be 'cone' or 'cylinder', got {sk_val!r}.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"{cfg_key}.solid_kind",
                            )
                        )
                        req_fields_ok = False
                else:
                    solid_kind_val = str(sk_val)

                if "radius" in cfg:
                    r_fr = _parse_exact_rational(cfg["radius"])
                    if r_fr is None or r_fr <= 0:
                        issues.append(
                            ValidationIssue(
                                code="INVALID_CURVED_RADIUS",
                                message=f"curved_config.radius={cfg['radius']!r} must be a positive exact rational.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"{cfg_key}.radius",
                            )
                        )
                        tuples_units_ok = False

                c_lbl = cfg.get("center_label")
                t_lbl = cfg.get("top_label")
                if isinstance(c_lbl, str) and pts and c_lbl not in avail_pts:
                    issues.append(
                        ValidationIssue(
                            code="UNKNOWN_CENTER_LABEL",
                            message=f"center_label={c_lbl!r} is missing from points.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.center_label",
                        )
                    )
                    xrefs_ok = False
                if isinstance(t_lbl, str) and pts and t_lbl not in avail_pts:
                    issues.append(
                        ValidationIssue(
                            code="UNKNOWN_TOP_LABEL",
                            message=f"top_label={t_lbl!r} is missing from points.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.top_label",
                        )
                    )
                    xrefs_ok = False
                if (
                    isinstance(c_lbl, str)
                    and isinstance(t_lbl, str)
                    and c_lbl in pts
                    and t_lbl in pts
                    and pts[c_lbl] == pts[t_lbl]
                ):
                    issues.append(
                        ValidationIssue(
                            code="ZERO_HEIGHT_CURVED_SOLID",
                            message=f"center_label {c_lbl!r} and top_label {t_lbl!r} have identical coordinates.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.top_label",
                        )
                    )
                    xrefs_ok = False

                if "planes" in cfg:
                    before_p = len(issues)
                    avail_pls = _validate_planes_map(
                        cfg["planes"], pts, f"{cfg_key}.planes", issues, required_non_empty=True
                    )
                    if len(issues) > before_p:
                        xrefs_ok = False

                for map_k, target_set in (("lines", avail_lns), ("segments", None)):
                    raw_m = cfg.get(map_k)
                    if raw_m is None:
                        continue
                    if not isinstance(raw_m, dict):
                        issues.append(
                            ValidationIssue(
                                code="INVALID_CURVED_LINE_SEG_MAP",
                                message=f"{cfg_key}.{map_k} must be a dict mapping id -> [p1, p2].",
                                attribution_class="HARNESS_BUG",
                                field_path=f"{cfg_key}.{map_k}",
                            )
                        )
                        req_fields_ok = False
                        continue
                    for oid, pair in raw_m.items():
                        if (
                            not isinstance(oid, str)
                            or not oid.strip()
                            or not isinstance(pair, (list, tuple))
                            or len(pair) != 2
                            or not all(isinstance(x, str) and x in avail_pts for x in pair)
                            or pair[0] == pair[1]
                        ):
                            issues.append(
                                ValidationIssue(
                                    code="INVALID_LINE_OR_SEGMENT_ENDPOINTS",
                                    message=f"{cfg_key}.{map_k}.{oid}={pair!r} must connect two distinct defined points.",
                                    attribution_class="FIXTURE_BUG",
                                    field_path=f"{cfg_key}.{map_k}.{oid}",
                                )
                            )
                            xrefs_ok = False
                        elif target_set is not None:
                            target_set.add(oid)

                if not _validate_given_relations(
                    cfg.get("given_relations"), avail_pts, avail_lns, avail_pls, f"{cfg_key}.given_relations", issues
                ):
                    tuples_units_ok = False

            elif skind == "sphere_frame_v1":
                if "radius" in cfg:
                    r_fr = _parse_exact_rational(cfg["radius"])
                    if r_fr is None or r_fr <= 0:
                        issues.append(
                            ValidationIssue(
                                code="INVALID_SPHERE_RADIUS",
                                message=f"sphere_config.radius={cfg['radius']!r} must be a positive exact rational.",
                                attribution_class="FIXTURE_BUG",
                                field_path=f"{cfg_key}.radius",
                            )
                        )
                        tuples_units_ok = False
                c_lbl = cfg.get("center_label")
                if isinstance(c_lbl, str) and pts and c_lbl not in avail_pts:
                    issues.append(
                        ValidationIssue(
                            code="UNKNOWN_SPHERE_CENTER_LABEL",
                            message=f"center_label={c_lbl!r} is missing from points.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.center_label",
                        )
                    )
                    xrefs_ok = False
                if "planes" in cfg:
                    before_p = len(issues)
                    avail_pls = _validate_planes_map(
                        cfg["planes"], pts, f"{cfg_key}.planes", issues, required_non_empty=True
                    )
                    if len(issues) > before_p:
                        xrefs_ok = False

            # Validate goals array for poly_frame_v1 / curved_frame_v1 / sphere_frame_v1
            goals_raw = cfg.get("goals")
            if not isinstance(goals_raw, (list, tuple)) or not goals_raw:
                if "goals" in cfg:
                    issues.append(
                        ValidationIssue(
                            code="EMPTY_OR_INVALID_GOALS_LIST",
                            message=f"{cfg_key}.goals must be a non-empty list of goal dicts.",
                            attribution_class="FIXTURE_BUG",
                            field_path=f"{cfg_key}.goals",
                        )
                    )
                    req_fields_ok = False
            else:
                for g_idx, g_item in enumerate(goals_raw):
                    gpath = f"{cfg_key}.goals[{g_idx}]"
                    if not isinstance(g_item, dict):
                        issues.append(
                            ValidationIssue(
                                code="GOAL_NOT_A_DICT",
                                message=f"Goal[{g_idx}] must be a dict, got {type(g_item).__name__}.",
                                attribution_class="HARNESS_BUG",
                                field_path=gpath,
                            )
                        )
                        req_fields_ok = False
                        continue
                    gk = g_item.get("goal_kind")
                    if not isinstance(gk, str) or not gk.strip():
                        issues.append(
                            ValidationIssue(
                                code="MISSING_GOAL_KIND",
                                message=f"Goal[{g_idx}] missing non-empty string 'goal_kind'.",
                                attribution_class="HARNESS_BUG",
                                field_path=f"{gpath}.goal_kind",
                            )
                        )
                        req_fields_ok = False
                        continue

                    unexpected_gk = set(g_item.keys()) - {"goal_kind", "operands", "length_unit"}
                    if unexpected_gk:
                        rem = (
                            "Use 'operands': {...} dict instead of inline 'target'."
                            if "target" in unexpected_gk
                            else "Allowed goal keys: {'goal_kind', 'operands', 'length_unit'}."
                        )
                        issues.append(
                            ValidationIssue(
                                code="ADHOC_GOAL_SPEC_KEYS",
                                message=f"Goal[{g_idx}] ({gk!r}) has non-schema keys {sorted(unexpected_gk)}.",
                                attribution_class="HARNESS_BUG",
                                field_path=gpath,
                                remediation=rem,
                            )
                        )
                        req_fields_ok = False

                    if "operands" not in g_item or not isinstance(g_item.get("operands"), dict):
                        issues.append(
                            ValidationIssue(
                                code="GOAL_MISSING_OPERANDS_DICT",
                                message=f"Goal[{g_idx}] ({gk!r}) requires 'operands' dict.",
                                attribution_class="HARNESS_BUG",
                                field_path=f"{gpath}.operands",
                                remediation="Provide 'operands': {...} matching GoalSpec contract.",
                            )
                        )
                        req_fields_ok = False

                    if "length_unit" in g_item:
                        if not _validate_unit(g_item["length_unit"], f"{gpath}.length_unit", issues):
                            tuples_units_ok = False

                    gaudit = _audit_goal_scope(g_idx, gk)
                    goal_audits.append(gaudit)

                    if gaudit.capability_scope != "SUPPORTED":
                        issues.append(
                            ValidationIssue(
                                code="OUT_OF_SCOPE_GOAL_KIND",
                                message=gaudit.detail,
                                attribution_class=gaudit.attribution_class or "UNSUPPORTED_CAPABILITY",
                                field_path=f"{gpath}.goal_kind",
                                remediation=(
                                    "Use a supported goal_kind in ALL_GOAL_KINDS (e.g. 'angle_plane_plane' for acute [0°,90°] plane-plane angle) "
                                    "or classify the case as an explicit UNSUPPORTED_OPERATOR capability boundary."
                                ),
                            )
                        )
                    elif isinstance(g_item.get("operands"), dict):
                        before_op = len(issues)
                        _validate_goal_operands(
                            gk=gk,
                            ops=g_item["operands"],
                            gpath=gpath,
                            spec_kind=skind,
                            solid_kind=solid_kind_val,
                            avail_pts=avail_pts,
                            avail_lns=avail_lns,
                            avail_pls=avail_pls,
                            issues=issues,
                        )
                        if len(issues) > before_op:
                            xrefs_ok = False

    has_out_of_scope_goal = any(g.capability_scope != "SUPPORTED" for g in goal_audits)
    if operator_out_of_scope:
        cap_scope = "OUT_OF_SCOPE_OPERATOR"
    elif has_out_of_scope_goal:
        cap_scope = "OUT_OF_SCOPE_GOAL_KIND"
    else:
        cap_scope = "SUPPORTED"

    non_cap_issues = [i for i in issues if i.code not in ("OUT_OF_SCOPE_GOAL_KIND", "OUT_OF_SCOPE_OPERATOR")]
    schema_and_xref_valid = len(non_cap_issues) == 0

    # Determine primary attribution with deterministic precedence: HARNESS_BUG -> FIXTURE_BUG -> UNSUPPORTED_CAPABILITY
    attr_set = {i.attribution_class for i in issues}
    if "HARNESS_BUG" in attr_set:
        primary_attr: str | None = "HARNESS_BUG"
    elif "FIXTURE_BUG" in attr_set:
        primary_attr = "FIXTURE_BUG"
    elif "UNSUPPORTED_CAPABILITY" in attr_set:
        primary_attr = "UNSUPPORTED_CAPABILITY"
    else:
        primary_attr = None

    boundary_declared = exp_out in DECLARED_UNSUPPORTED_OUTCOMES
    # Only genuine domain UNSUPPORTED_CAPABILITY (not HARNESS_BUG typos) qualifies as a valid declared unsupported boundary
    valid_for_declared = bool(
        schema_and_xref_valid
        and (
            cap_scope == "SUPPORTED"
            or (
                boundary_declared
                and primary_attr == "UNSUPPORTED_CAPABILITY"
                and all(i.attribution_class == "UNSUPPORTED_CAPABILITY" for i in issues)
            )
        )
    )
    strict_valid = valid_for_declared if allow_declared_unsupported_boundary else (len(issues) == 0 and cap_scope == "SUPPORTED")

    checked_invariants = {
        "required_fields_and_types": req_fields_ok and schema_and_xref_valid,
        "object_identity_and_xrefs": xrefs_ok,
        "relation_tuples_and_units": tuples_units_ok,
        "transformation_params": tparams_ok,
        "capability_scope_supported": cap_scope == "SUPPORTED",
    }

    return SpecValidationReport(
        schema_version=VALIDATOR_SCHEMA_VERSION,
        case_id=cid,
        spec_kind=skind,
        expected_outcome=exp_out,
        valid=strict_valid,
        valid_for_declared_outcome=valid_for_declared,
        schema_and_xref_valid=schema_and_xref_valid,
        capability_scope=cap_scope,
        primary_attribution=primary_attr,
        checked_invariants=checked_invariants,
        goal_audits=tuple(goal_audits),
        issues=tuple(issues),
    )


def validate_and_materialize_spec(
    spec: dict[str, Any],
    *,
    allow_declared_unsupported_boundary: bool = False,
) -> dict[str, Any]:
    """Validate spec pre-flight, and if schema_and_xref_valid, run declarative frame materialization ONLY.

    STRICT RULE §15 Stage B: NEVER invokes `DynamicConstructionPlanner.plan()` or `presentation_adapter`.
    """
    rep = validate_test_spec(spec, allow_declared_unsupported_boundary=allow_declared_unsupported_boundary)
    if not rep.schema_and_xref_valid:
        return {
            "validation": rep.to_dict(),
            "materialized": False,
            "bridge_accepted": False,
            "bridge_status": "SKIPPED_INVALID_SPEC",
            "bridge_code": "SKIPPED_INVALID_SPEC",
            "frame_error": None,
            "goal_count": 0,
            "materialized_goal_kinds": [],
            "planner_invoked": False,
            "presentation_compiled": False,
        }

    cid, fr, gs, info = H.materialize_case(spec)
    fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
    mat_gks = [str(g.goal_kind) for g in (gs or ())]

    if rep.expected_outcome == "GOAL_VERIFIED" and (not info.get("bridge_accepted") or fr is None or fr_err is not None):
        mat_issue = ValidationIssue(
            code="MATERIALIZATION_FAILED_FOR_POSITIVE_SPEC",
            message=(
                f"Positive GOAL_VERIFIED spec failed declarative materialization: "
                f"bridge_status={info.get('bridge_status')!r}, bridge_code={info.get('bridge_code')!r}, frame_error={fr_err!r}."
            ),
            attribution_class="FIXTURE_BUG",
            field_path="payload" if rep.spec_kind == "typed_fact_next_v2" else "<root>",
        )
        rep = SpecValidationReport(
            schema_version=rep.schema_version,
            case_id=cid,
            spec_kind=rep.spec_kind,
            expected_outcome=rep.expected_outcome,
            valid=False,
            valid_for_declared_outcome=False,
            schema_and_xref_valid=False,
            capability_scope=rep.capability_scope,
            primary_attribution="FIXTURE_BUG",
            checked_invariants={**rep.checked_invariants, "object_identity_and_xrefs": False},
            goal_audits=rep.goal_audits,
            issues=(*rep.issues, mat_issue),
        )

    # Secondary capability check on bridged GoalSpecs (e.g., if typed_fact_next_v2 bridged to 'unsupported_goal')
    bridged_unsupported = [gk for gk in mat_gks if gk not in ALL_GOAL_KINDS or gk == "unsupported_goal"]
    if bridged_unsupported and rep.capability_scope == "SUPPORTED":
        extra_issue = ValidationIssue(
            code="OUT_OF_SCOPE_GOAL_KIND",
            message=f"Bridged GoalSpec produced out-of-scope goal_kind(s): {bridged_unsupported}.",
            attribution_class="UNSUPPORTED_CAPABILITY",
            field_path="payload.math_goals",
        )
        new_issues = (*rep.issues, extra_issue)
        boundary_declared = rep.expected_outcome in DECLARED_UNSUPPORTED_OUTCOMES
        v_decl = bool(rep.schema_and_xref_valid and boundary_declared)
        v_strict = v_decl if allow_declared_unsupported_boundary else False
        rep = SpecValidationReport(
            schema_version=rep.schema_version,
            case_id=cid,
            spec_kind=rep.spec_kind,
            expected_outcome=rep.expected_outcome,
            valid=v_strict,
            valid_for_declared_outcome=v_decl,
            schema_and_xref_valid=rep.schema_and_xref_valid,
            capability_scope="OUT_OF_SCOPE_GOAL_KIND",
            primary_attribution="UNSUPPORTED_CAPABILITY",
            checked_invariants={**rep.checked_invariants, "capability_scope_supported": False},
            goal_audits=rep.goal_audits,
            issues=new_issues,
        )

    return {
        "validation": rep.to_dict(),
        "materialized": bool(fr is not None),
        "bridge_accepted": bool(info.get("bridge_accepted")),
        "bridge_status": str(info.get("bridge_status") or ""),
        "bridge_code": str(info.get("bridge_code") or ""),
        "frame_error": fr_err,
        "goal_count": len(mat_gks),
        "materialized_goal_kinds": mat_gks,
        "planner_invoked": False,
        "presentation_compiled": False,
    }


def validate_spec_batch(
    specs: Sequence[Any],
    *,
    allow_declared_unsupported_boundary: bool = False,
    check_unique_ids_and_texts: bool = True,
) -> dict[str, Any]:
    """Validate a batch of test specifications and check batch-level ID/text uniqueness."""
    reports: list[SpecValidationReport] = []
    batch_issues: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_texts: dict[str, str] = {}

    for idx, sp in enumerate(specs):
        rep = validate_test_spec(sp, allow_declared_unsupported_boundary=allow_declared_unsupported_boundary)
        reports.append(rep)
        if check_unique_ids_and_texts and isinstance(sp, dict):
            cid = str(sp.get("case_id") or "")
            if cid:
                if cid in seen_ids:
                    batch_issues.append({
                        "index": idx,
                        "case_id": cid,
                        "code": "DUPLICATE_CASE_ID",
                        "attribution_class": "FIXTURE_BUG",
                        "message": f"Duplicate case_id {cid!r} in specification batch.",
                    })
                seen_ids.add(cid)
            pt = str(sp.get("problem_text") or "")
            if pt.strip():
                tsha = H.text_sha256(pt)
                if tsha in seen_texts:
                    batch_issues.append({
                        "index": idx,
                        "case_id": cid,
                        "code": "DUPLICATE_PROBLEM_TEXT",
                        "attribution_class": "FIXTURE_BUG",
                        "message": f"Case {cid!r} duplicates normalized problem_text of {seen_texts[tsha]!r}.",
                    })
                seen_texts[tsha] = cid

    all_valid = all(r.valid for r in reports) and len(batch_issues) == 0
    by_attr: dict[str, int] = {}
    for r in reports:
        if r.primary_attribution:
            by_attr[r.primary_attribution] = by_attr.get(r.primary_attribution, 0) + 1
    for bi in batch_issues:
        ac = bi["attribution_class"]
        by_attr[ac] = by_attr.get(ac, 0) + 1

    return {
        "schema_version": VALIDATOR_SCHEMA_VERSION,
        "total_specs": len(reports),
        "valid_specs": sum(1 for r in reports if r.valid),
        "invalid_specs": sum(1 for r in reports if not r.valid),
        "all_valid": all_valid,
        "attribution_counts": by_attr,
        "batch_issues": batch_issues,
        "reports": [r.to_dict() for r in reports],
    }


def classify_failure_attribution(
    spec_report: SpecValidationReport,
    *,
    runtime_exception: BaseException | None = None,
    planner_status: str | None = None,
    all_checks_passed: bool | None = None,
) -> dict[str, Any]:
    """Explicit 4-way root-cause classifier: HARNESS_BUG vs FIXTURE_BUG vs UNSUPPORTED_CAPABILITY vs SYSTEM_BUG."""
    if not spec_report.schema_and_xref_valid:
        return {
            "case_id": spec_report.case_id,
            "attribution_class": spec_report.primary_attribution or "FIXTURE_BUG",
            "preflight_caught": True,
            "reason": spec_report.issues[0].message if spec_report.issues else "Invalid pre-flight test specification.",
        }
    if spec_report.capability_scope != "SUPPORTED":
        if spec_report.expected_outcome in DECLARED_UNSUPPORTED_OUTCOMES and planner_status == "UNSUPPORTED_OPERATOR":
            return {
                "case_id": spec_report.case_id,
                "attribution_class": "EXPECTED_UNSUPPORTED_BOUNDARY_PASS",
                "preflight_caught": True,
                "reason": "Out-of-scope capability matched declared fail-closed UNSUPPORTED_OPERATOR expectation.",
            }
        return {
            "case_id": spec_report.case_id,
            "attribution_class": spec_report.primary_attribution or "UNSUPPORTED_CAPABILITY",
            "preflight_caught": True,
            "reason": (
                f"Goal/operator scope {spec_report.capability_scope} is outside frozen planner ALL_GOAL_KINDS "
                f"while expected_outcome={spec_report.expected_outcome!r}."
            ),
        }

    # Spec passed pre-flight schema, cross-reference, AND capability-scope checks:
    if runtime_exception is not None:
        return {
            "case_id": spec_report.case_id,
            "attribution_class": "SYSTEM_BUG",
            "preflight_caught": False,
            "reason": f"Valid supported spec raised runtime {type(runtime_exception).__name__}: {runtime_exception}",
        }
    if spec_report.expected_outcome == "GOAL_VERIFIED":
        if planner_status != "GOAL_VERIFIED" or all_checks_passed is False:
            return {
                "case_id": spec_report.case_id,
                "attribution_class": "SYSTEM_BUG",
                "preflight_caught": False,
                "reason": f"Valid supported positive spec failed execution (planner_status={planner_status!r}, all_checks_passed={all_checks_passed}).",
            }
        return {
            "case_id": spec_report.case_id,
            "attribution_class": "CLEAN_PASS",
            "preflight_caught": False,
            "reason": "Valid supported spec verified end-to-end.",
        }

    # Negative / fail-closed boundary spec with supported goal kinds (e.g. collinear section points, disjoint sphere plane)
    if planner_status == "GOAL_VERIFIED":
        return {
            "case_id": spec_report.case_id,
            "attribution_class": "SYSTEM_BUG",
            "preflight_caught": False,
            "reason": f"Fail-closed negative spec ({spec_report.expected_outcome}) unexpectedly succeeded with GOAL_VERIFIED.",
        }
    return {
        "case_id": spec_report.case_id,
        "attribution_class": "EXPECTED_FAIL_CLOSED_PASS",
        "preflight_caught": False,
        "reason": f"Fail-closed negative spec refused safely with planner_status={planner_status!r}.",
    }
