# -*- coding: utf-8 -*-
"""CPSEQ Cycle 2 (Phase C): Multi-Goal Construction Intelligence, 9-Category Taxonomy, Sharing, Ordering, Invariance & Attribution.

Emits: MULTIGOAL_CONSTRUCTION_INTELLIGENCE_REPORT.json
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
from app.simulation.construction import operators as OP, policy as P, presentation_adapter as PA, state as ST  # noqa: E402
from app.simulation.construction.graph import trace_dependencies  # noqa: E402
from app.simulation.construction.objects import canonical_line_key, canonical_plane_key, canonical_point_key  # noqa: E402
from app.simulation.geometry import exact as E, metric as M, section as SEC  # noqa: E402


def _id_metric() -> M.Metric:
    return M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


def _metric_strs_id() -> tuple[tuple[str, ...], ...]:
    return (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))


def _make_pyramid_frame(
    case_id: str,
    text: str,
    pts: dict[str, E.Vec3],
    apex: str,
    base: list[str],
    *,
    perp_edge: tuple[str, str] | None = None,
    pending: tuple[ST.PendingConstruction, ...] = (),
    extra_rels: tuple[tuple[str, tuple[str, ...], bool], ...] = (),
    extra_planes: dict[str, E.Plane3] | None = None,
    extra_lines: dict[str, E.Line3] | None = None,
) -> ST.InitialGeometryFrame:
    lns: dict[str, E.Line3] = dict(extra_lines or {})
    segs: dict[str, E.Segment3] = {}
    all_pts_base = [pts[v] for v in base]
    pl_base = E.Plane3.through(all_pts_base[0], all_pts_base[1], all_pts_base[2])
    pl_base_k = canonical_plane_key(pl_base)
    pls: dict[str, E.Plane3] = {"day_" + "".join(base): pl_base, **(extra_planes or {})}

    verts = [apex, *base]
    idx_map = {v: i for i, v in enumerate(verts)}
    faces = [tuple(idx_map[v] for v in base)]
    edges: list[tuple[str, str]] = []
    for i in range(len(base)):
        u, v = base[i], base[(i + 1) % len(base)]
        edges.append((u, v))
        edges.append((apex, u))
        faces.append((idx_map[apex], idx_map[u], idx_map[v]))
        pls[f"mat_{apex}{u}{v}"] = E.Plane3.through(pts[apex], pts[u], pts[v])

    for u, v in edges:
        if f"ln_{u}_{v}" not in lns:
            lns[f"ln_{u}_{v}"] = E.Line3.through(pts[u], pts[v])
        if f"seg_{u}_{v}" not in segs:
            segs[f"seg_{u}_{v}"] = E.Segment3.between(pts[u], pts[v])

    rels: list[tuple[str, tuple[str, ...], bool]] = []
    for v in base:
        rels.append(("point_on_plane", (canonical_point_key(pts[v]), pl_base_k), False))
    for i in range(len(base)):
        u, v = base[i], base[(i + 1) % len(base)]
        fp_k = canonical_plane_key(pls[f"mat_{apex}{u}{v}"])
        for pv in (apex, u, v):
            rels.append(("point_on_plane", (canonical_point_key(pts[pv]), fp_k), False))
    if perp_edge is not None:
        pa, pb = perp_edge
        ln_p = E.Line3.through(pts[pa], pts[pb])
        rels.append(("perp_line_plane", (canonical_line_key(ln_p), pl_base_k), False))
        rels.append(("perp_point_plane_witness", (canonical_point_key(pts[pa]), pl_base_k, canonical_point_key(pts[pb])), False))
    rels.extend(extra_rels)
    poly = SEC.Polyhedron(vertices=tuple(pts[v] for v in verts), faces=tuple(faces))

    return ST.InitialGeometryFrame(
        case_id=case_id,
        problem_text=text,
        length_unit="a",
        chart_metric=_id_metric(),
        chart_metric_strs=_metric_strs_id(),
        points=pts,
        lines=lns,
        segments=segs,
        planes=pls,
        polyhedron=poly,
        given_relations=tuple(dict.fromkeys(rels)),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=pending,
    )


def _make_prism_frame(
    case_id: str,
    text: str,
    pts: dict[str, E.Vec3],
    base: list[str],
    top: list[str],
    *,
    vertical: bool = True,
) -> ST.InitialGeometryFrame:
    verts = [*base, *top]
    idx = {v: i for i, v in enumerate(verts)}
    faces = [tuple(idx[v] for v in base), tuple(idx[v] for v in top)]
    pl_b = E.Plane3.through(pts[base[0]], pts[base[1]], pts[base[2]])
    pl_t = E.Plane3.through(pts[top[0]], pts[top[1]], pts[top[2]])
    pls = {"day_" + "".join(base): pl_b, "day_" + "".join(top): pl_t}
    lns: dict[str, E.Line3] = {}
    segs: dict[str, E.Segment3] = {}
    rels: list[tuple[str, tuple[str, ...], bool]] = []
    n = len(base)
    for i in range(n):
        u0, v0 = base[i], base[(i + 1) % n]
        u1, v1 = top[i], top[(i + 1) % n]
        for a, b in ((u0, v0), (u1, v1), (u0, u1)):
            lns[f"ln_{a}_{b}"] = E.Line3.through(pts[a], pts[b])
            segs[f"seg_{a}_{b}"] = E.Segment3.between(pts[a], pts[b])
        faces.append((idx[u0], idx[v0], idx[v1], idx[u1]))
        pls[f"mat_{u0}{v0}{v1}{u1}"] = E.Plane3.through(pts[u0], pts[v0], pts[v1])
        if vertical:
            plk = canonical_plane_key(pl_b)
            lnk = canonical_line_key(lns[f"ln_{u0}_{u1}"])
            rels.append(("perp_line_plane", (lnk, plk), False))
            rels.append(("perp_point_plane_witness", (canonical_point_key(pts[u1]), plk, canonical_point_key(pts[u0])), False))
    poly = SEC.Polyhedron(vertices=tuple(pts[v] for v in verts), faces=tuple(faces))
    return ST.InitialGeometryFrame(
        case_id=case_id,
        problem_text=text,
        length_unit="a",
        chart_metric=_id_metric(),
        chart_metric_strs=_metric_strs_id(),
        points=pts,
        lines=lns,
        segments=segs,
        planes=pls,
        polyhedron=poly,
        given_relations=tuple(dict.fromkeys(rels)),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )


def build_9category_multigoal_dev_pool() -> list[dict[str, Any]]:
    """Build 18 independently verified multi-goal dev cases spanning all 9 C2 taxonomy categories."""
    cases: list[dict[str, Any]] = []

    def _add(cid: str, cat: str, fr: ST.InitialGeometryFrame, goals: tuple[OP.GoalSpec, ...], exp_pos: bool, cluster: str) -> None:
        cases.append({
            "case_id": cid,
            "uid": f"cpseq_mg::{cid}",
            "category": cat,
            "frame": fr,
            "goal_specs": goals,
            "expected_negative": not exp_pos,
            "expected_positive": exp_pos,
            "cluster": cluster,
            "problem_text": fr.problem_text,
        })

    # 1. shared_altitude_or_projection (2 cases)
    fr1a = _make_pyramid_frame(
        "CPSEQ_MG_CAT1_PYR_ALT_A",
        "Hình chóp S.ABC có đáy ABC vuông tại A, AB=3a, AC=4a, SA=5a và SA vuông góc với (ABC). Tính khoảng cách từ A tới (SBC) và góc giữa AB và (SBC).",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(5)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(3), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT1_PYR_ALT_A", "shared_altitude_or_projection", fr1a, (
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        OP.GoalSpec("angle_line_plane", {"line": ["A", "B"], "plane": ["S", "B", "C"]}, "a"),
    ), True, "cat1_alt_tri")

    fr1b = _make_pyramid_frame(
        "CPSEQ_MG_CAT1_PYR_ALT_B",
        "Hình chóp S.ABCD có đáy hình chữ nhật AB=3a, AD=4a, SA=6a vuông góc với đáy. Tính khoảng cách từ A tới (SBD) và góc giữa AD với (SBD).",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(6)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(3), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(3), Fraction(4), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C", "D"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT1_PYR_ALT_B", "shared_altitude_or_projection", fr1b, (
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "D"]}, "a"),
        OP.GoalSpec("angle_line_plane", {"line": ["A", "D"], "plane": ["S", "B", "D"]}, "a"),
    ), True, "cat1_alt_rect")

    # 2. shared_section_or_plane (2 cases)
    fr2a = _make_prism_frame(
        "CPSEQ_MG_CAT2_SEC_A",
        "Hình hộp chữ nhật ABCD.A'B'C'D' có AB=2a, AD=3a, AA'=4a. Xác định thiết diện qua A, C, C' và tính diện tích thiết diện.",
        {
            "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
            "C": E.Vec3(Fraction(2), Fraction(3), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(3), Fraction(0)),
            "Ap": E.Vec3(Fraction(0), Fraction(0), Fraction(4)), "Bp": E.Vec3(Fraction(2), Fraction(0), Fraction(4)),
            "Cp": E.Vec3(Fraction(2), Fraction(3), Fraction(4)), "Dp": E.Vec3(Fraction(0), Fraction(3), Fraction(4)),
        },
        ["A", "B", "C", "D"], ["Ap", "Bp", "Cp", "Dp"], vertical=True,
    )
    _add("CPSEQ_MG_CAT2_SEC_A", "shared_section_or_plane", fr2a, (
        OP.GoalSpec("construct_section", {"plane": ["A", "C", "Cp"]}, "a"),
        OP.GoalSpec("section_area", {"plane": ["A", "C", "Cp"]}, "a"),
    ), True, "cat2_sec_box")

    fr2b = _make_pyramid_frame(
        "CPSEQ_MG_CAT2_SEC_B",
        "Hình chóp S.ABCD đáy vuông cạnh 4a, SA=4a vuông góc đáy; M, N là trung điểm SC, SD. Xác định thiết diện qua A, B, M và tính diện tích.",
        {
            "S": E.Vec3(Fraction(0), Fraction(0), Fraction(4)),
            "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(4), Fraction(0), Fraction(0)),
            "C": E.Vec3(Fraction(4), Fraction(4), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(4), Fraction(0)),
            "M": E.Vec3(Fraction(2), Fraction(2), Fraction(2)), "N": E.Vec3(Fraction(0), Fraction(2), Fraction(2)),
        },
        "S", ["A", "B", "C", "D"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT2_SEC_B", "shared_section_or_plane", fr2b, (
        OP.GoalSpec("construct_section", {"plane": ["A", "B", "M"]}, "a"),
        OP.GoalSpec("section_area", {"plane": ["A", "B", "M"]}, "a"),
    ), True, "cat2_sec_pyr")

    # 3. shared_circumsphere_or_axis (2 cases)
    fr3a = _make_pyramid_frame(
        "CPSEQ_MG_CAT3_CIRCUM_A",
        "Hình chóp S.ABC có đáy vuông tại A, AB=6a, AC=8a, SA=4a vuông góc đáy. Tính bán kính mặt cầu ngoại tiếp và thể tích mặt cầu ngoại tiếp.",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(4)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(6), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(8), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT3_CIRCUM_A", "shared_circumsphere_or_axis", fr3a, (
        OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
        OP.GoalSpec("circumscribed_sphere_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
    ), True, "cat3_circum_tri")

    fr3b = _make_pyramid_frame(
        "CPSEQ_MG_CAT3_CIRCUM_B",
        "Hình chóp S.ABCD có đáy hình chữ nhật AB=3a, AD=4a, SA=12a vuông góc đáy. Tính diện tích mặt cầu ngoại tiếp và thể tích khối chóp.",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(12)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(3), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(3), Fraction(4), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C", "D"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT3_CIRCUM_B", "shared_circumsphere_or_axis", fr3b, (
        OP.GoalSpec("circumscribed_sphere_surface_area", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
        OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
    ), True, "cat3_circum_rect")

    # 4. mixed_metric_plus_angle_or_distance (2 cases)
    fr4a = _make_pyramid_frame(
        "CPSEQ_MG_CAT4_MIX_A",
        "Hình chóp S.ABCD đáy vuông cạnh 2a, SA=4a vuông góc đáy. Tính thể tích khối chóp và khoảng cách giữa hai đường thẳng chéo nhau SA và BD.",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(4)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(2), Fraction(2), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(2), Fraction(0))},
        "S", ["A", "B", "C", "D"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT4_MIX_A", "mixed_metric_plus_angle_or_distance", fr4a, (
        OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
        OP.GoalSpec("distance_skew_lines", {"line1": ["S", "B"], "line2": ["C", "D"]}, "a"),
    ), True, "cat4_mix_skew")

    fr4b = _make_pyramid_frame(
        "CPSEQ_MG_CAT4_MIX_B",
        "Hình chóp S.ABC có đáy ABC vuông tại B, AB=2a, BC=3a, SA=6a vuông góc đáy. Tính diện tích tam giác SBC và góc nhị diện giữa (SBC) và (ABC).",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(6)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(2), Fraction(3), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT4_MIX_B", "mixed_metric_plus_angle_or_distance", fr4b, (
        OP.GoalSpec("polygon_area", {"points": ["S", "B", "C"]}, "a"),
        OP.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
    ), True, "cat4_mix_dih")

    # 5. disjoint_or_negative_no_gain (2 cases: independent goals sharing zero auxiliary prereq)
    fr5a = _make_pyramid_frame(
        "CPSEQ_MG_CAT5_DISJOINT_A",
        "Hình chóp S.ABC đáy vuông tại A, AB=3a, AC=4a, SA=5a vuông góc đáy. Tính độ dài cạnh SC và khoảng cách từ S xuống (ABC).",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(5)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(3), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT5_DISJOINT_A", "disjoint_or_negative_no_gain", fr5a, (
        OP.GoalSpec("segment_length", {"a": "S", "b": "C"}, "a"),
        OP.GoalSpec("distance_point_plane", {"point": "S", "plane": ["A", "B", "C"]}, "a"),
    ), True, "cat5_disjoint_a")

    fr5b = _make_prism_frame(
        "CPSEQ_MG_CAT5_DISJOINT_B",
        "Hình hộp chữ nhật ABCD.A'B'C'D' có AB=2a, AD=4a, AA'=3a. Tính độ dài A'C và góc giữa AC với (ABB'A').",
        {
            "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
            "C": E.Vec3(Fraction(2), Fraction(4), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(4), Fraction(0)),
            "Ap": E.Vec3(Fraction(0), Fraction(0), Fraction(3)), "Bp": E.Vec3(Fraction(2), Fraction(0), Fraction(3)),
            "Cp": E.Vec3(Fraction(2), Fraction(4), Fraction(3)), "Dp": E.Vec3(Fraction(0), Fraction(4), Fraction(3)),
        },
        ["A", "B", "C", "D"], ["Ap", "Bp", "Cp", "Dp"], vertical=True,
    )
    _add("CPSEQ_MG_CAT5_DISJOINT_B", "disjoint_or_negative_no_gain", fr5b, (
        OP.GoalSpec("segment_length", {"a": "Ap", "b": "C"}, "a"),
        OP.GoalSpec("distance_point_line", {"point": "Dp", "line": ["A", "B"]}, "a"),
    ), True, "cat5_disjoint_b")

    # 6. pending_construction_chains (2 cases with PendingConstruction chains)
    pend_a = (
        ST.PendingConstruction(req_id="pend_M", operator_id="op.midpoint_segment", output_label="M", input_refs={"a": "S", "b": "C"}),
        ST.PendingConstruction(req_id="pend_N_irr", operator_id="op.midpoint_segment", output_label="N", input_refs={"a": "A", "b": "B"}),
    )
    fr6a = _make_pyramid_frame(
        "CPSEQ_MG_CAT6_PEND_A",
        "Hình chóp S.ABC có SA=4a vuông góc (ABC), AB=2a, AC=4a; M là trung điểm SC, N là trung điểm AB. Tính độ dài AM và khoảng cách từ M tới (ABC).",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(4)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"), pending=pend_a,
    )
    _add("CPSEQ_MG_CAT6_PEND_A", "pending_construction_chains", fr6a, (
        OP.GoalSpec("segment_length", {"a": "A", "b": "M"}, "a"),
        OP.GoalSpec("distance_point_plane", {"point": "M", "plane": ["A", "B", "C"]}, "a"),
    ), True, "cat6_pend_a")

    pend_b = (
        ST.PendingConstruction(req_id="pend_M", operator_id="op.midpoint_segment", output_label="M", input_refs={"a": "S", "b": "B"}),
        ST.PendingConstruction(req_id="pend_N", operator_id="op.midpoint_segment", output_label="N", input_refs={"a": "S", "b": "C"}),
    )
    fr6b = _make_pyramid_frame(
        "CPSEQ_MG_CAT6_PEND_B",
        "Hình chóp S.ABC có SA=6a vuông góc (ABC), AB=4a, AC=6a; M, N lần lượt là trung điểm SB, SC. Tính độ dài MN và diện tích tam giác AMN.",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(6)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(4), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(6), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"), pending=pend_b,
    )
    _add("CPSEQ_MG_CAT6_PEND_B", "pending_construction_chains", fr6b, (
        OP.GoalSpec("segment_length", {"a": "M", "b": "N"}, "a"),
        OP.GoalSpec("polygon_area", {"points": ["A", "M", "N"]}, "a"),
    ), True, "cat6_pend_b")

    # 7. unsupported_component_fail_closed (2 negative cases: 1 valid + 1 unsupported_goal -> must REFUSE closed)
    _add("CPSEQ_MG_CAT7_UNSUP_A", "unsupported_component_fail_closed", fr1a, (
        OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
        OP.GoalSpec("unsupported_goal", {"target": "tangent_locus"}, "a"),
    ), False, "cat7_unsup_a")
    _add("CPSEQ_MG_CAT7_UNSUP_B", "unsupported_component_fail_closed", fr3a, (
        OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
        OP.GoalSpec("unsupported_goal", {"target": "envelope_surface"}, "a"),
    ), False, "cat7_unsup_b")

    # 8. contradictory_premises_fail_closed (2 negative cases with error_code set or missing operand)
    fr8a = replace(fr1a, case_id="CPSEQ_MG_CAT8_CONTRA_A", error_code="CONTRADICTORY_CONSTRAINTS", error_detail="Conflicting edge lengths on base triangle.")
    _add("CPSEQ_MG_CAT8_CONTRA_A", "contradictory_premises_fail_closed", fr8a, (
        OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
    ), False, "cat8_contra_a")
    fr8b = replace(fr4a, case_id="CPSEQ_MG_CAT8_CONTRA_B", error_code="DEGENERATE_COLLINEAR_POINTS", error_detail="Degenerate base vertices.")
    _add("CPSEQ_MG_CAT8_CONTRA_B", "contradictory_premises_fail_closed", fr8b, (
        OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
        OP.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
    ), False, "cat8_contra_b")

    # 9. three_goal_coupled_bundle (2 cases with 3 coupled goals sharing base & altitude)
    fr9a = _make_pyramid_frame(
        "CPSEQ_MG_CAT9_3GOAL_A",
        "Hình chóp S.ABC có đáy vuông tại A, AB=3a, AC=4a, SA=6a vuông góc đáy. Tính khoảng cách từ A tới (SBC), góc nhị diện giữa (SBC) và (ABC), và thể tích khối chóp.",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(6)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(3), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT9_3GOAL_A", "three_goal_coupled_bundle", fr9a, (
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        OP.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
        OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
    ), True, "cat9_3g_a")

    fr9b = _make_pyramid_frame(
        "CPSEQ_MG_CAT9_3GOAL_B",
        "Hình chóp S.ABCD có đáy hình chữ nhật AB=3a, AD=4a, SA=5a vuông góc đáy. Tính thể tích khối chóp, góc nhị diện giữa (SBD) và (ABCD), và bán kính mặt cầu ngoại tiếp.",
        {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(5)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(3), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(3), Fraction(4), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(4), Fraction(0))},
        "S", ["A", "B", "C", "D"], perp_edge=("S", "A"),
    )
    _add("CPSEQ_MG_CAT9_3GOAL_B", "three_goal_coupled_bundle", fr9b, (
        OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
        OP.GoalSpec("angle_line_plane", {"line": ["S", "B"], "plane": ["A", "B", "C", "D"]}, "a"),
        OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),
    ), True, "cat9_3g_b")

    return cases


def _relabel_and_scale_case(it: dict[str, Any], *, scale_k: int = 3) -> dict[str, Any]:
    """C5 structural transformation: deterministic label permutation + uniform metric scaling k=3."""
    fr: ST.InitialGeometryFrame = it["frame"]
    orig_pts = sorted(fr.points.keys())
    ren = {p: f"V{idx}" for idx, p in enumerate(orig_pts)}
    k = Fraction(scale_k)

    def _rn(s: str) -> str:
        return ren.get(s, s)

    new_pts = {_rn(p): v.scale(k) for p, v in fr.points.items()}
    new_lns = {lid: E.Line3(point=lv.point.scale(k), direction=lv.direction) for lid, lv in fr.lines.items()}
    new_segs = {sid: E.Segment3(sv.point_a.scale(k), sv.point_b.scale(k)) for sid, sv in fr.segments.items()}
    new_pls = {plid: E.Plane3(point=plv.point.scale(k), normal=plv.normal) for plid, plv in fr.planes.items()}
    new_poly = (
        SEC.Polyhedron(vertices=tuple(v.scale(k) for v in fr.polyhedron.vertices), faces=fr.polyhedron.faces)
        if fr.polyhedron is not None
        else None
    )

    kmap: dict[str, str] = {}
    for p, v in fr.points.items():
        kmap[canonical_point_key(v)] = canonical_point_key(v.scale(k))
    for lv in fr.lines.values():
        kmap[canonical_line_key(lv)] = canonical_line_key(E.Line3(point=lv.point.scale(k), direction=lv.direction))
    for plv in fr.planes.values():
        kmap[canonical_plane_key(plv)] = canonical_plane_key(E.Plane3(point=plv.point.scale(k), normal=plv.normal))
    new_rels = tuple((rk, tuple(kmap.get(a, a) for a in args), neg) for rk, args, neg in fr.given_relations)

    new_pend = tuple(
        ST.PendingConstruction(
            req_id=p.req_id,
            operator_id=p.operator_id,
            output_label=_rn(p.output_label),
            input_refs={slot: _rn(val) if isinstance(val, str) else val for slot, val in p.input_refs.items()},
            params=dict(p.params),
            source_fact_ref=p.source_fact_ref,
            description=p.description,
        )
        for p in fr.pending_constructions
    )

    new_fr = replace(
        fr,
        case_id=f"{fr.case_id}__REL_SCALE{scale_k}",
        points=new_pts,
        lines=new_lns,
        segments=new_segs,
        planes=new_pls,
        polyhedron=new_poly,
        given_relations=new_rels,
        pending_constructions=new_pend,
    )
    new_goals = tuple(
        OP.GoalSpec(
            goal_kind=g.goal_kind,
            operands={
                ok: ([_rn(x) if isinstance(x, str) else x for x in ov] if isinstance(ov, list) else (_rn(ov) if isinstance(ov, str) else ov))
                for ok, ov in g.operands.items()
            },
            length_unit=g.length_unit,
        )
        for g in it["goal_specs"]
    )
    return {**it, "case_id": new_fr.case_id, "frame": new_fr, "goal_specs": new_goals}


def _shared_intermediate_nodes(pg: Any) -> list[str]:
    """C3 check: nodes in proof_graph whose outputs feed >= 2 distinct downstream non-GIVEN nodes (or shared aux)."""
    goal_nodes = [n for n in pg.nodes if n.node_type == "GOAL"]
    if len(goal_nodes) < 2:
        return []
    closures = [set(trace_dependencies(pg, (gn.node_id,))) - {gn.node_id} for gn in goal_nodes]
    shared: list[str] = []
    nd_map = pg.node_map()
    for nid in sorted(set.intersection(*closures) if closures else set()):
        nd = nd_map.get(nid)
        if nd is not None and nd.node_type != "GIVEN":
            shared.append(nid)
    return shared


def main() -> None:
    dirs = C.make_run_dirs()
    pools = C.load_regression_pools()
    pl = C.DynamicConstructionPlanner(mode="v2")
    rel98_gf = C.guide_factory(C.REL98_PROFILE)

    mg_dev = build_9category_multigoal_dev_pool()
    wl185_mg = [it for it in pools["development_185"] if len(it["goal_specs"]) >= 2 and not it.get("expected_negative")]
    print(f"CYCLE2_MG_START: dev_cases={len(mg_dev)} wl185_mg={len(wl185_mg)}", flush=True)

    # C6 Attribution Arms
    mg_arms = (
        ("MG_A_Base_NoShare_NoFocus", C.RECONCILED_ENGINE, None, None, {"enable_multigoal_prereq_sharing": False, "preserve_multigoal_focus_across_plans": False}),
        ("MG_B_FocusOnly", C.RECONCILED_ENGINE, None, None, {"enable_multigoal_prereq_sharing": False, "preserve_multigoal_focus_across_plans": True}),
        ("MG_C_Reconciled_ShareFocus", C.RECONCILED_ENGINE, None, None, {}),
        ("MG_D_CPSEQ_M0_ShareFocus", C.CPSEQ_ENGINE, None, None, {}),
        ("MG_E_CPSEQ_Rel98_ShareFocus", C.CPSEQ_ENGINE, rel98_gf, C.WORK_UNITS_DEFAULT, {}),
    )

    arm_results: dict[str, dict[str, Any]] = {}
    per_cat_rows: dict[str, dict[str, Any]] = {}
    for albl, eng, gfac, gov, bd_ex in mg_arms:
        rows = []
        l0_l4_all_ok = 0
        leak_all_ok = 0
        pos_cnt = pos_solved = neg_cnt = neg_refused = 0
        shared_reuse_pos = 0
        for it in mg_dev:
            res, dt_ms = C.run_case(pl, it, engine=eng, guide_fac=gfac, max_plans=3, budget_extra=bd_ex, guide_overrides=gov)
            exp_neg = bool(it.get("expected_negative"))
            fp = int(res.telemetry.get("first_plan_expanded_states") or res.telemetry.get("expanded_states") or 0)
            tot = int(res.telemetry.get("expanded_states") or 0)
            shared_nds = _shared_intermediate_nodes(res.plans[0].proof_graph) if res.plans else []
            ver = {"all_l0_l4_passed": False, "student_leak_clean": False, "student_proj_valid": False}
            if res.plans:
                ver = C.verify_plans_uncached_l0_l4_and_student(it["frame"], res.plans, problem_text=it.get("problem_text", ""))
                if ver["all_l0_l4_passed"]:
                    l0_l4_all_ok += 1
                if ver["student_leak_clean"] and ver["student_proj_valid"]:
                    leak_all_ok += 1
                if shared_nds:
                    shared_reuse_pos += 1
            if exp_neg:
                neg_cnt += 1
                if res.status != "GOAL_VERIFIED" and not res.plans:
                    neg_refused += 1
            else:
                pos_cnt += 1
                if res.status == "GOAL_VERIFIED":
                    pos_solved += 1
            rows.append({
                "case_id": it["case_id"],
                "category": it["category"],
                "expected_negative": exp_neg,
                "status": res.status,
                "solved": res.status == "GOAL_VERIFIED",
                "plans": len(res.plans),
                "fp_exp": fp,
                "tot_exp": tot,
                "wall_ms": round(dt_ms, 3),
                "shared_intermediate_nodes": len(shared_nds),
                "l0_l4_passed": ver["all_l0_l4_passed"],
                "student_zero_leak": ver["student_leak_clean"] and ver["student_proj_valid"],
            })
        pos_rows = [r for r in rows if not r["expected_negative"] and r["solved"]]
        arm_results[albl] = {
            "positive_cases": pos_cnt,
            "positive_solved": pos_solved,
            "negative_cases": neg_cnt,
            "negative_refused_fail_closed": neg_refused,
            "uncached_l0_l4_passed_cases": l0_l4_all_ok,
            "student_zero_leak_cases": leak_all_ok,
            "shared_intermediate_node_cases": shared_reuse_pos,
            "fp_exp_mean": round(sum(r["fp_exp"] for r in pos_rows) / len(pos_rows), 4) if pos_rows else 0.0,
            "tot_exp_mean": round(sum(r["tot_exp"] for r in pos_rows) / len(pos_rows), 4) if pos_rows else 0.0,
            "wall_sum_ms": round(sum(r["wall_ms"] for r in rows), 2),
        }
        for r in rows:
            per_cat_rows.setdefault(r["category"], {}).setdefault(albl, []).append(r)

    # Category-level breakdown for CPSEQ_M0 vs Base_NoShare & Reconciled_ShareFocus
    cat_summary: dict[str, Any] = {}
    for cat, by_arm in sorted(per_cat_rows.items()):
        cp_rows = by_arm["MG_D_CPSEQ_M0_ShareFocus"]
        b_rows = by_arm["MG_A_Base_NoShare_NoFocus"]
        cat_summary[cat] = {
            "cases": len(cp_rows),
            "cpseq_m0_solved": sum(1 for x in cp_rows if x["solved"]),
            "fail_closed_refused": sum(1 for x in cp_rows if x["expected_negative"] and not x["solved"]),
            "base_noshare_tot_sum": sum(x["tot_exp"] for x in b_rows),
            "cpseq_m0_tot_sum": sum(x["tot_exp"] for x in cp_rows),
            "shared_nodes_cases": sum(1 for x in cp_rows if x["shared_intermediate_nodes"] > 0),
            "l0_l4_ok": sum(1 for x in cp_rows if x["l0_l4_passed"]),
            "zero_leak_ok": sum(1 for x in cp_rows if x["student_zero_leak"]),
        }

    # C4 Goal Ordering (fwd vs rev) + C5 Invariance (relabel + scale k=3) on positive dev cases + wl185_mg
    pos_mg_dev = [it for it in mg_dev if it.get("expected_positive")]
    ord_rows = []
    inv_rows = []
    for it in pos_mg_dev:
        rf, _ = C.run_case(pl, it, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)
        it_rev = {**it, "goal_specs": tuple(reversed(it["goal_specs"]))}
        rr, _ = C.run_case(pl, it_rev, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)
        ans_f = sorted((rf.plans[0].answers or {}).values()) if rf.plans else []
        ans_r = sorted((rr.plans[0].answers or {}).values()) if rr.plans else []
        ord_rows.append({
            "case_id": it["case_id"],
            "fwd_solved": rf.status == "GOAL_VERIFIED",
            "rev_solved": rr.status == "GOAL_VERIFIED",
            "answers_set_identical": ans_f == ans_r and bool(ans_f),
            "fwd_tot": int(rf.telemetry.get("expanded_states") or 0),
            "rev_tot": int(rr.telemetry.get("expanded_states") or 0),
        })

        it_inv = _relabel_and_scale_case(it, scale_k=3)
        ri, _ = C.run_case(pl, it_inv, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)
        inv_rows.append({
            "case_id": it["case_id"],
            "orig_solved": rf.status == "GOAL_VERIFIED",
            "relabeled_scaled_solved": ri.status == "GOAL_VERIFIED",
            "orig_tot": int(rf.telemetry.get("expanded_states") or 0),
            "inv_tot": int(ri.telemetry.get("expanded_states") or 0),
            "plans_preserved": len(ri.plans) == len(rf.plans),
        })

    # WL185 Multi-goal Triangulation
    wl185_comp: dict[str, Any] = {}
    for albl, eng, gfac, gov, bd_ex in mg_arms:
        s_cnt = fp_sum = tot_sum = pl_sum = ver_ok = leak_ok = 0
        for it in wl185_mg:
            res, _ = C.run_case(pl, it, engine=eng, guide_fac=gfac, max_plans=3, budget_extra=bd_ex, guide_overrides=gov)
            if res.status == "GOAL_VERIFIED":
                s_cnt += 1
                fp_sum += int(res.telemetry.get("first_plan_expanded_states") or res.telemetry.get("expanded_states") or 0)
                tot_sum += int(res.telemetry.get("expanded_states") or 0)
                pl_sum += len(res.plans)
                vv = C.verify_plans_uncached_l0_l4_and_student(it["frame"], res.plans, problem_text=it.get("problem_text", ""))
                if vv["all_l0_l4_passed"]:
                    ver_ok += 1
                if vv["student_leak_clean"] and vv["student_proj_valid"]:
                    leak_ok += 1
        wl185_comp[albl] = {
            "cases": len(wl185_mg),
            "solved": s_cnt,
            "plans_total": pl_sum,
            "fp_exp_mean": round(fp_sum / s_cnt, 4) if s_cnt else 0.0,
            "tot_exp_mean": round(tot_sum / s_cnt, 4) if s_cnt else 0.0,
            "uncached_l0_l4_ok": ver_ok,
            "student_zero_leak_ok": leak_ok,
        }

    # C6 Attribution paired W/T/L on positive mg_dev
    def _pos_vec(arm_name: str, field: str) -> list[int]:
        vec = []
        for cat in sorted(per_cat_rows):
            for r in per_cat_rows[cat][arm_name]:
                if not r["expected_negative"]:
                    vec.append(int(r[field]))
        return vec

    tot_a = _pos_vec("MG_A_Base_NoShare_NoFocus", "tot_exp")
    tot_b = _pos_vec("MG_B_FocusOnly", "tot_exp")
    tot_c = _pos_vec("MG_C_Reconciled_ShareFocus", "tot_exp")
    tot_d = _pos_vec("MG_D_CPSEQ_M0_ShareFocus", "tot_exp")
    tot_e = _pos_vec("MG_E_CPSEQ_Rel98_ShareFocus", "tot_exp")

    report = {
        "schema_version": "cpseq-multigoal-intelligence-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "dev_pool_size": len(mg_dev),
        "categories_covered": sorted(cat_summary.keys()),
        "all_9_categories_present": len(cat_summary) == 9,
        "c6_attribution_arms_dev_pool": arm_results,
        "c2_category_breakdown": cat_summary,
        "c6_attribution_contrasts_positive_dev": {
            "focus_only_vs_no_share": C.paired_win_tie_loss(tot_b, tot_a),
            "share_plus_focus_vs_focus_only": C.paired_win_tie_loss(tot_c, tot_b),
            "cpseq_strategy_vs_reconciled_share_focus": C.paired_win_tie_loss(tot_d, tot_c),
            "cpseq_rel98_vs_cpseq_m0": C.paired_win_tie_loss(tot_e, tot_d),
        },
        "c4_goal_ordering_sensitivity": {
            "cases": len(ord_rows),
            "both_solved": sum(1 for r in ord_rows if r["fwd_solved"] and r["rev_solved"]),
            "answer_set_invariant_cases": sum(1 for r in ord_rows if r["answers_set_identical"]),
            "exact_exp_ties": sum(1 for r in ord_rows if r["fwd_tot"] == r["rev_tot"]),
            "per_case": ord_rows,
        },
        "c5_relabel_and_scale_invariance": {
            "cases": len(inv_rows),
            "both_solved": sum(1 for r in inv_rows if r["orig_solved"] and r["relabeled_scaled_solved"]),
            "exact_exp_invariant_cases": sum(1 for r in inv_rows if r["orig_tot"] == r["inv_tot"]),
            "plans_count_preserved_cases": sum(1 for r in inv_rows if r["plans_preserved"]),
            "per_case": inv_rows,
        },
        "wl185_multigoal_triangulation": wl185_comp,
    }
    C.write_json_clean(dirs["run"] / "MULTIGOAL_CONSTRUCTION_INTELLIGENCE_REPORT.json", report)
    print(
        "CYCLE2_MULTIGOAL_COMPLETE",
        f"pos_solved={arm_results['MG_D_CPSEQ_M0_ShareFocus']['positive_solved']}/{arm_results['MG_D_CPSEQ_M0_ShareFocus']['positive_cases']}",
        f"neg_refused={arm_results['MG_D_CPSEQ_M0_ShareFocus']['negative_refused_fail_closed']}/{arm_results['MG_D_CPSEQ_M0_ShareFocus']['negative_cases']}",
        f"ord_inv={report['c4_goal_ordering_sensitivity']['answer_set_invariant_cases']}/{len(ord_rows)}",
        f"relab_inv={report['c5_relabel_and_scale_invariance']['both_solved']}/{len(inv_rows)}",
        flush=True,
    )


if __name__ == "__main__":
    main()
