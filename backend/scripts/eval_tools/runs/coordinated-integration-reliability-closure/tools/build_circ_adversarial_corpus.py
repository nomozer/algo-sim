# -*- coding: utf-8 -*-
"""Build and freeze the CIRC Cycle 6 Fresh Adversarial Reliability Corpus (zero planner calls)."""
from __future__ import annotations

import hashlib
import json
import pathlib
from pathlib import Path
import sys
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(TOOLS_DIR))

import circ_common as C  # noqa: E402
from app.simulation.construction.state import GoalSpec, build_initial_frame  # noqa: E402


def _canon_frame_geom_sig(frame: Any, goal_specs: tuple[Any, ...]) -> str:
    """Compute a self-contained label-free geometric signature for disjointness checks."""
    pts = getattr(frame, "points", {}) or {}
    metric = getattr(frame, "chart_metric", None)
    coords_count = len(pts)
    sq_dists: list[str] = []
    if metric is not None and 2 <= coords_count <= 16:
        plist = [pts[k] for k in sorted(pts)]
        try:
            with metric:
                for i in range(len(plist)):
                    for j in range(i + 1, len(plist)):
                        d2 = metric.dot(plist[i] - plist[j], plist[i] - plist[j])
                        sq_dists.append(str(d2))
        except Exception:
            sq_dists = [str(getattr(frame, "chart_metric_strs", ()))[:120]]
    sq_dists.sort()
    g_kinds = sorted(getattr(g, "goal_kind", str(g)) for g in (goal_specs or ()))
    raw = json.dumps(
        {
            "n_pts": coords_count,
            "goals": g_kinds,
            "dist_spec": sq_dists,
            "err": getattr(frame, "error_code", None),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _canon_text_sig(txt: str) -> str:
    norm = " ".join(txt.lower().split())
    return hashlib.sha256(norm.encode("utf-8")).hexdigest()[:24]


def _goal_dict_to_spec(g: dict[str, Any]) -> GoalSpec:
    return GoalSpec(goal_kind=g["goal_kind"], operands=g["operands"], length_unit=g.get("length_unit", "a"))


def _make_pyr4(prefix_text: str, apex: str, base: list[str], b_val: str, l_val: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    sname = f"{apex}.{''.join(base)}"
    q_s = f"Cho hình chóp tứ giác đều {sname}"
    q_b = f"cạnh đáy {base[0]}{base[1]} = {b_val}"
    q_l = f"cạnh bên {apex}{base[0]} = {l_val}"
    txt = f"{prefix_text} {q_s} có {q_b}, {q_l}."
    return (
        txt.strip(),
        {"solid_name": sname, "solid_type": "pyramid", "regular": True, "apex": apex, "base_vertices": base, "quote": q_s},
        [
            {"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": b_val, "quotes": [q_b]},
            {"id": "p_l", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, base[0]], "value": l_val, "quotes": [q_l]},
        ],
    )


def _make_pyr3_reg(apex: str, base: list[str], b_val: str, l_val: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    sname = f"{apex}.{''.join(base)}"
    q_s = f"Cho hình chóp tam giác đều {sname}"
    q_b = f"cạnh đáy {base[0]}{base[1]} = {b_val}"
    q_l = f"cạnh bên {apex}{base[0]} = {l_val}"
    return (
        f"{q_s} có {q_b}, {q_l}.",
        {"solid_name": sname, "solid_type": "pyramid", "regular": True, "apex": apex, "base_vertices": base, "quote": q_s},
        [
            {"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": b_val, "quotes": [q_b]},
            {"id": "p_l", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, base[0]], "value": l_val, "quotes": [q_l]},
        ],
    )


def _make_pyr3_alt(apex: str, foot: str, b1: str, b2: str, qr: str, qt: str, pq: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    sname = f"{apex}.{foot}{b1}{b2}"
    q_s = f"Cho hình chóp {sname}"
    q_p = f"{apex}{foot} vuông góc ({foot}{b1}{b2})"
    q_ra = f"đáy {foot}{b1}{b2} vuông tại {foot}"
    q_1 = f"{foot}{b1} = {qr}"
    q_2 = f"{foot}{b2} = {qt}"
    q_3 = f"{apex}{foot} = {pq}"
    return (
        f"{q_s} có {q_p}, {q_ra}, {q_1}, {q_2}, {q_3}.",
        {"solid_name": sname, "solid_type": "pyramid", "regular": False, "quote": q_s},
        [
            {"id": "p_p", "role": "premise", "kind": "perpendicular", "points_a": [apex, foot], "points_b": [foot, b1, b2], "quotes": [q_p]},
            {"id": "p_ra", "role": "premise", "kind": "right_angle", "at": foot, "points": [b1, b2], "quotes": [q_ra]},
            {"id": "p_1", "role": "premise", "kind": "length", "measure": "segment", "points": [foot, b1], "value": qr, "quotes": [q_1]},
            {"id": "p_2", "role": "premise", "kind": "length", "measure": "segment", "points": [foot, b2], "value": qt, "quotes": [q_2]},
            {"id": "p_3", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, foot], "value": pq, "quotes": [q_3]},
        ],
    )


def _make_cuboid(v: list[str], vp: list[str], len1: str, len2: str, lenh: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    sname = f"{''.join(v)}.{''.join(vp)}"
    q_s = f"Cho hình hộp chữ nhật {sname}"
    q_1 = f"{v[0]}{v[1]} = {len1}"
    q_2 = f"{v[0]}{v[3]} = {len2}"
    q_3 = f"{v[0]}{vp[0]} = {lenh}"
    return (
        f"{q_s} có {q_1}, {q_2}, {q_3}.",
        {"solid_name": sname, "solid_type": "cuboid", "right": True, "quote": q_s},
        [
            {"id": "p_1", "role": "premise", "kind": "length", "measure": "segment", "points": [v[0], v[1]], "value": len1, "quotes": [q_1]},
            {"id": "p_2", "role": "premise", "kind": "length", "measure": "segment", "points": [v[0], v[3]], "value": len2, "quotes": [q_2]},
            {"id": "p_3", "role": "premise", "kind": "length", "measure": "segment", "points": [v[0], vp[0]], "value": lenh, "quotes": [q_3]},
        ],
    )


def _make_prism3(v: list[str], vp: list[str], b_val: str, h_val: str) -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    sname = f"{''.join(v)}.{''.join(vp)}"
    q_s = f"Cho lăng trụ tam giác đều {sname}"
    q_b = f"{v[0]}{v[1]} = {b_val}"
    q_h = f"{v[0]}{vp[0]} = {h_val}"
    return (
        f"{q_s} có {q_b}, {q_h}.",
        {"solid_name": sname, "solid_type": "prism", "right": True, "regular": True, "quote": q_s},
        [
            {"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [v[0], v[1]], "value": b_val, "quotes": [q_b]},
            {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [v[0], vp[0]], "value": h_val, "quotes": [q_h]},
        ],
    )


def _build_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def add(
        cid: str,
        stratum: str,
        txt: str,
        solid_spec: dict[str, Any],
        premises: list[dict[str, Any]],
        goals: list[dict[str, Any]],
        *,
        expected_negative: bool,
        expected_note: str,
        eval_mode: str = "standard",
    ) -> None:
        cases.append(
            {
                "case_id": cid,
                "stratum": stratum,
                "expected_negative": expected_negative,
                "expected_note": expected_note,
                "eval_mode": eval_mode,
                "problem_text": txt,
                "solid_spec": solid_spec,
                "chart_premises": premises,
                "goal_specs": goals,
            }
        )

    # Stratum 1: Line relation & skew boundaries (4 positive, 4 negative)
    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "7*a", "11*a")
    add("CIRC_ADV_01_SKEW_PYR_REG4", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["M", "N"], "line2": ["P", "Q"]}}],
        expected_negative=False, expected_note="Genuine skew lines on novel reg quad pyramid")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "5*a", "7*a", "11*a")
    add("CIRC_ADV_02_SKEW_CUBOID", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "T"]}}],
        expected_negative=False, expected_note="Genuine skew face diagonal and base edge on cuboid")

    t, ss, cp = _make_prism3(["G", "H", "L"], ["G'", "H'", "L'"], "9*a", "13*a")
    add("CIRC_ADV_03_SKEW_REGTRI_PRISM", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["G'", "H"], "line2": ["G", "L"]}}],
        expected_negative=False, expected_note="Genuine skew diagonal and base edge on reg tri prism")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "7*a", "9*a", "11*a")
    add("CIRC_ADV_04_PARALLEL_DISTINCT_CUBOID", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P", "Q"], "line2": ["T'", "R'"]}}],
        expected_negative=False, expected_note="Parallel distinct cuboid edges via valid parallel witness")

    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "7*a", "13*a")
    add("CIRC_ADV_05_NEG_INTERSECT_VERTEX", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["M", "N"], "line2": ["M", "R"]}}],
        expected_negative=True, expected_note="Intersecting lateral edges at apex must fail closed")

    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "9*a", "15*a")
    add("CIRC_ADV_06_NEG_INTERSECT_DIAGS", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["N", "Q"], "line2": ["P", "R"]}}],
        expected_negative=True, expected_note="Coplanar intersecting base diagonals must fail closed")

    t, ss, cp = _make_prism3(["G", "H", "L"], ["G'", "H'", "L'"], "7*a", "11*a")
    add("CIRC_ADV_07_NEG_COINCIDENT_REVERSED", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["G", "G'"], "line2": ["G'", "G"]}}],
        expected_negative=True, expected_note="Coincident reversed edge must fail closed")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "7*a", "9*a", "13*a")
    add("CIRC_ADV_08_NEG_COINCIDENT_BASE", "skew_and_line_relation_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P", "Q"], "line2": ["Q", "P"]}}],
        expected_negative=True, expected_note="Coincident base edge must fail closed")

    # Stratum 2: Degeneracy, contradiction, and missing dimensions (6 negative)
    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "0", "9*a")
    add("CIRC_ADV_09_NEG_ZERO_LENGTH", "degeneracy_and_contradiction", t, ss, cp,
        [{"goal_kind": "solid_volume", "operands": {"apex": "U", "base": ["V", "W", "Z"]}}],
        expected_negative=True, expected_note="Zero edge length must fail closed")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "-5*a", "7*a", "9*a")
    add("CIRC_ADV_10_NEG_NEGATIVE_LENGTH", "degeneracy_and_contradiction", t, ss, cp,
        [{"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "T"], "top_vertices": ["P'", "Q'", "R'", "T'"]}}],
        expected_negative=True, expected_note="Negative length must fail closed")

    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "7*a", "9*a")
    add("CIRC_ADV_11_NEG_DUPLICATE_PLANE_PTS", "degeneracy_and_contradiction", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["V", "V", "Z"]}}],
        expected_negative=True, expected_note="Duplicate plane vertex operand must fail closed")

    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "7*a", "11*a")
    add("CIRC_ADV_12_NEG_UNKNOWN_LABEL", "degeneracy_and_contradiction", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "K_MISSING", "plane": ["U", "V", "W"]}}],
        expected_negative=True, expected_note="Undeclared vertex label must fail closed")

    add("CIRC_ADV_13_NEG_MISSING_HEIGHT", "degeneracy_and_contradiction",
        "Cho hình chóp tứ giác đều M.NPQR có cạnh đáy NP = 9a.",
        {"solid_name": "M.NPQR", "solid_type": "pyramid", "regular": True, "apex": "M", "base_vertices": ["N", "P", "Q", "R"], "quote": "Cho hình chóp tứ giác đều M.NPQR"},
        [{"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": ["N", "P"], "value": "9*a", "quotes": ["cạnh đáy NP = 9a"]}],
        [{"goal_kind": "solid_volume", "operands": {"apex": "M", "base": ["N", "P", "Q", "R"]}}],
        expected_negative=True, expected_note="Underdetermined height/lateral dimension must fail closed")

    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "11*a", "17*a")
    add("CIRC_ADV_14_NEG_DEGENERATE_LINE_OP", "degeneracy_and_contradiction", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["U", "U"], "line2": ["V", "W"]}}],
        expected_negative=True, expected_note="Degenerate coincident endpoint line operand must fail closed")

    # Stratum 3: Multi-step & non-regular fresh constructions (8 positive)
    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "7*a", "11*a")
    add("CIRC_ADV_15_PYR3_VOL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "solid_volume", "operands": {"apex": "U", "base": ["V", "W", "Z"]}}],
        expected_negative=False, expected_note="Regular tri pyramid volume with novel (7a,11a)")

    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "9*a", "13*a")
    add("CIRC_ADV_16_PYR3_DIST_PT_PL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "V", "plane": ["U", "W", "Z"]}}],
        expected_negative=False, expected_note="Point-to-lateral-face distance on (9a,13a) pyramid")

    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "5*a", "9*a")
    add("CIRC_ADV_17_PYR4_DIST_OPP_PT_PL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "Q", "plane": ["M", "N", "P"]}}],
        expected_negative=False, expected_note="Opposite vertex to lateral plane on (5a,9a) quad pyramid")

    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "7*a", "17*a")
    add("CIRC_ADV_18_PYR4_ANGLE_LN_PL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "angle_line_plane", "operands": {"line": ["M", "N"], "plane": ["N", "P", "Q"]}}],
        expected_negative=False, expected_note="Angle lateral edge to base on (7a,17a) quad pyramid")

    t, ss, cp = _make_prism3(["G", "H", "L"], ["G'", "H'", "L'"], "7*a", "13*a")
    add("CIRC_ADV_19_PRISM3_DIST_PT_PL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "G", "plane": ["G'", "H", "L"]}}],
        expected_negative=False, expected_note="Base vertex to tilted plane in (7a,13a) prism")

    t, ss, cp = _make_prism3(["G", "H", "L"], ["G'", "H'", "L'"], "11*a", "7*a")
    add("CIRC_ADV_20_PRISM3_VOL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "solid_volume", "operands": {"base": ["G", "H", "L"], "top_vertices": ["G'", "H'", "L'"]}}],
        expected_negative=False, expected_note="Prism volume (11a,7a)")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "5*a", "11*a", "7*a")
    add("CIRC_ADV_21_CUBOID_ANGLE_PL_PL", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P'", "Q", "T"], "plane2": ["P", "Q", "R"]}}],
        expected_negative=False, expected_note="Dihedral angle in (5a,11a,7a) cuboid")

    t, ss, cp = _make_pyr3_alt("P", "Q", "R", "T", "5*a", "7*a", "11*a")
    add("CIRC_ADV_22_RIGHT_PYR3_DIST", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "Q", "plane": ["P", "R", "T"]}}],
        expected_negative=False, expected_note="Foot-to-hypotenuse face distance on right altitude pyramid")

    t, ss, cp = _make_pyr3_alt("P", "Q", "R", "T", "8*a", "15*a", "12*a")
    add("CIRC_ADV_23_RIGHT_PYR3_SKEW", "multi_step_fresh", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P", "R"], "line2": ["Q", "T"]}}],
        expected_negative=False, expected_note="Right pyramid genuine skew edge distance")

    # Stratum 4: Multi-plan & student projection leak boundary checks (5 positive)
    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "5*a", "7*a")
    add("CIRC_ADV_24_MP3_PYR4_PROJ", "multiplan_and_student_projection", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "Q", "plane": ["M", "N", "P"]}}],
        expected_negative=False, expected_note="Multi-plan parity + student projection check", eval_mode="student_projection")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "3*a", "5*a", "13*a")
    add("CIRC_ADV_25_MP3_CUBOID_PROJ", "multiplan_and_student_projection", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "T"]}}],
        expected_negative=False, expected_note="Multi-plan skew projection check", eval_mode="student_projection")

    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "5*a", "7*a")
    add("CIRC_ADV_26_MP3_PYR3_VOL_PROJ", "multiplan_and_student_projection", t, ss, cp,
        [{"goal_kind": "solid_volume", "operands": {"apex": "U", "base": ["V", "W", "Z"]}}],
        expected_negative=False, expected_note="Multi-plan volume student projection check", eval_mode="student_projection")

    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "6*a", "8*a", "5*a")
    add("CIRC_ADV_27_GIVEN_COLLISION_PROJ", "multiplan_and_student_projection", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["P'", "Q", "T"]}}],
        expected_negative=False, expected_note="Given digit (5a,6a,8a) vs computed target boundary check", eval_mode="student_projection")

    t, ss, cp = _make_prism3(["G", "H", "L"], ["G'", "H'", "L'"], "5*a", "11*a")
    add("CIRC_ADV_28_MP3_PRISM_ANGLE_PROJ", "multiplan_and_student_projection", t, ss, cp,
        [{"goal_kind": "angle_line_plane", "operands": {"line": ["G'", "H"], "plane": ["G", "H", "L"]}}],
        expected_negative=False, expected_note="Prism angle student projection parity check", eval_mode="student_projection")

    # Stratum 5: Work-units determinism, fallback & cancellation boundaries (4 adversarial execution cases)
    t, ss, cp = _make_cuboid(["P", "Q", "R", "T"], ["P'", "Q'", "R'", "T'"], "7*a", "9*a", "13*a")
    add("CIRC_ADV_29_WORK_UNITS_REPEATABLE", "work_units_and_budget_boundaries", t, ss, cp,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "T"]}}],
        expected_negative=False, expected_note="Repeated work_units mode exact bit-parity", eval_mode="work_units_repeat")

    t, ss, cp = _make_pyr4("", "M", ["N", "P", "Q", "R"], "11*a", "17*a")
    add("CIRC_ADV_30_WORK_UNITS_EXHAUST_FALLBACK", "work_units_and_budget_boundaries", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "Q", "plane": ["M", "N", "P"]}}],
        expected_negative=False, expected_note="max_call_work_units=1 triggers deterministic M0 fallback cleanly", eval_mode="work_units_fallback")

    t, ss, cp = _make_pyr3_alt("P", "Q", "R", "T", "9*a", "11*a", "13*a")
    add("CIRC_ADV_31_EXPIRED_DEADLINE_REFUSAL", "work_units_and_budget_boundaries", t, ss, cp,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "Q", "plane": ["P", "R", "T"]}}],
        expected_negative=True, expected_note="Already-expired deadline fails closed cleanly", eval_mode="expired_deadline")

    t, ss, cp = _make_pyr3_reg("U", ["V", "W", "Z"], "13*a", "19*a")
    add("CIRC_ADV_32_NEG_PLANAR_3COL_GOAL", "degeneracy_and_contradiction", t, ss, cp,
        [{"goal_kind": "angle_line_plane", "operands": {"line": ["U", "V"], "plane": ["U", "V", "W"]}}],
        expected_negative=False, expected_note="Line lies in plane => zero/valid angle or clean refusal; non-crash invariance")
    # Wait: let's make case 32 unambiguously negative: collinear line points ["U", "U"] in angle_line_plane!
    cases[-1]["goal_specs"] = [{"goal_kind": "angle_line_plane", "operands": {"line": ["U", "U"], "plane": ["V", "W", "Z"]}}]
    cases[-1]["expected_negative"] = True
    cases[-1]["expected_note"] = "Degenerate line with identical endpoints in angle_line_plane must fail closed"

    return cases


def main() -> int:
    lock_doc = json.loads((RUN_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    cases = _build_cases()

    # Build reference signature sets across all existing corpora & Cycle 1 probes (zero planner calls!).
    existing_geom_sigs: dict[str, set[str]] = {}
    existing_text_sigs: set[str] = set()
    existing_cids: set[str] = set()

    pools = C.load_regression_pools()
    for pool_name, items in pools.items():
        sigs: set[str] = set()
        for it in items:
            existing_cids.add(str(it.get("case_id") or it.get("problem_id") or ""))
            if it.get("problem_text"):
                existing_text_sigs.add(_canon_text_sig(it["problem_text"]))
            sigs.add(_canon_frame_geom_sig(it["frame"], it.get("goal_specs", ())))
        existing_geom_sigs[pool_name] = sigs

    for ref_name, rel in (
        ("sbrc_fresh38_raw", "tests/fixtures/geometry/runs/stage-b-search-budget-runtime-closure/inputs/fresh_continuation_corpus.json"),
        ("cicesq_fresh64_raw", "tests/fixtures/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification/inputs/fresh_educational_simulation_corpus.json"),
    ):
        raw_doc = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
        sigs = set()
        for c in raw_doc.get("cases", []):
            existing_cids.add(str(c.get("problem_id") or c.get("case_id") or ""))
            if c.get("problem_text"):
                existing_text_sigs.add(_canon_text_sig(c["problem_text"]))
            if c.get("solid_spec"):
                f = build_initial_frame(
                    case_id=str(c.get("problem_id", "ref")),
                    problem_text=str(c.get("problem_text", "")),
                    solid_spec=c["solid_spec"],
                    chart_premises=c.get("chart_premises") or [],
                )
                gs = tuple(_goal_dict_to_spec(g) for g in (c.get("goal_specs") or []))
                sigs.add(_canon_frame_geom_sig(f, gs))
        existing_geom_sigs[ref_name] = sigs

    for p_rel in (
        "cycle1/line_relation_domain_probe.postfix.json",
        "cycle1/domain_robustness_sweep.postfix.json",
    ):
        d = json.loads((RUN_DIR / p_rel).read_text(encoding="utf-8"))
        for r in d.get("rows", []):
            if r.get("case_id"):
                existing_cids.add(str(r["case_id"]))

    # Validate each fresh case frame build (only frame check, zero planner calls!) and assert 0 overlaps.
    new_sigs: list[str] = []
    positive_frame_errors: list[dict[str, Any]] = []
    overlaps: list[dict[str, Any]] = []
    stratum_counts: dict[str, int] = {}

    for c in cases:
        stratum_counts[c["stratum"]] = stratum_counts.get(c["stratum"], 0) + 1
        f = build_initial_frame(
            case_id=c["case_id"],
            problem_text=c["problem_text"],
            solid_spec=c["solid_spec"],
            chart_premises=c["chart_premises"],
        )
        c["frame_error_code"] = f.error_code
        if not c["expected_negative"] and f.error_code is not None:
            positive_frame_errors.append({"case_id": c["case_id"], "error_code": f.error_code, "detail": f.error_detail})
        gs = tuple(_goal_dict_to_spec(g) for g in c["goal_specs"])
        gsig = _canon_frame_geom_sig(f, gs)
        tsig = _canon_text_sig(c["problem_text"])
        c["canon_geom_sig"] = gsig
        c["canon_text_sig"] = tsig
        new_sigs.append(gsig)

        if c["case_id"] in existing_cids:
            overlaps.append({"case_id": c["case_id"], "reason": "case_id_overlap"})
        if tsig in existing_text_sigs:
            overlaps.append({"case_id": c["case_id"], "reason": "problem_text_overlap"})
        for pool_name, pool_sigs in existing_geom_sigs.items():
            if gsig in pool_sigs and f.error_code is None:
                overlaps.append({"case_id": c["case_id"], "reason": f"geom_sig_overlap:{pool_name}", "sig": gsig})

    assert not positive_frame_errors, f"Positive fresh cases failed frame build: {positive_frame_errors}"
    assert not overlaps, f"Overlap detected with existing pools: {overlaps}"

    now = datetime.now(timezone.utc).isoformat()
    corpus_doc = {
        "schema": "circ-fresh-adversarial-reliability-corpus/1",
        "generated_at_utc": now,
        "locked_candidate_commit": lock_doc["locked_source_commit"],
        "zero_planner_calls_during_build": True,
        "total_cases": len(cases),
        "positive_cases": sum(1 for c in cases if not c["expected_negative"]),
        "negative_cases": sum(1 for c in cases if c["expected_negative"]),
        "stratum_counts": stratum_counts,
        "zero_overlap_audit": {
            "reference_pools_checked": sorted(existing_geom_sigs.keys()),
            "overlap_count": len(overlaps),
            "unique_new_geom_signatures": len(set(new_sigs)),
        },
        "cases": cases,
    }
    C.assert_zero_paths(corpus_doc, "fresh_adversarial_reliability_corpus")
    corpus_path = RUN_DIR / "inputs" / "fresh_adversarial_reliability_corpus.json"
    C.write_json(corpus_path, corpus_doc)

    manifest_doc = {
        "schema": "circ-fresh-adversarial-corpus-manifest/1",
        "generated_at_utc": now,
        "locked_candidate_commit": lock_doc["locked_source_commit"],
        "corpus_ref": "inputs/fresh_adversarial_reliability_corpus.json",
        "corpus_sha256": C.sha256_file(corpus_path),
        "total_cases": corpus_doc["total_cases"],
        "positive_cases": corpus_doc["positive_cases"],
        "negative_cases": corpus_doc["negative_cases"],
        "stratum_counts": stratum_counts,
        "zero_overlap_verified": True,
        "single_shot_eval_rule": "Freeze corpus before invoking run_circ_fresh_adversarial.py ONCE against locked commit.",
    }
    C.assert_zero_paths(manifest_doc, "FRESH_ADVERSARIAL_CORPUS_MANIFEST")
    manifest_path = RUN_DIR / "manifests" / "FRESH_ADVERSARIAL_CORPUS_MANIFEST.json"
    C.write_json(manifest_path, manifest_doc)
    print(
        f"BUILT {corpus_path.name}: total={corpus_doc['total_cases']} pos={corpus_doc['positive_cases']} "
        f"neg={corpus_doc['negative_cases']} overlaps=0 sha256={manifest_doc['corpus_sha256'][:16]}..."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
