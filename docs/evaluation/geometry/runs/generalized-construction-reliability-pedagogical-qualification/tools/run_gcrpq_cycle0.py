# -*- coding: utf-8 -*-
"""Cycle 0: Baseline verification, storage audit, BEFORE snapshots, and preregistered 16-case blind set."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
from typing import Any

import gcrpq_common as G  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import (  # noqa: E402
    bridge as B,
    operators as OP,
    policy as P,
    presentation_adapter as PA,
)
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)


def _clean_safe_regenerable_caches() -> dict[str, Any]:
    """Remove safe regenerable __pycache__ / .pytest_cache inside WT-01 only (never touch protected dirs)."""
    removed_dirs = 0
    freed_bytes = 0
    for root in (G.BACKEND_DIR, G.RUN_DIR.parent.parent):
        for pat in ("__pycache__", ".pytest_cache"):
            for d in list(root.rglob(pat)):
                if d.is_dir():
                    for f in d.rglob("*"):
                        if f.is_file():
                            freed_bytes += f.stat().st_size
                    shutil.rmtree(d, ignore_errors=True)
                    removed_dirs += 1
    return {
        "removed_cache_dirs": removed_dirs,
        "freed_mib": round(freed_bytes / float(1024**2), 3),
        "protected_dirs_untouched": True,
    }


def _tfn2_poly_case(
    *,
    case_id: str,
    family_bucket: str,
    title: str,
    expected_outcome: str,
    problem_text: str,
    length_unit: str,
    solids: list[dict[str, Any]],
    premises: list[dict[str, Any]],
    relations: list[dict[str, Any]] | None = None,
    derived_sections: list[dict[str, Any]] | None = None,
    simulation_goals: list[dict[str, Any]] | None = None,
    math_goals: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "title": title,
        "expected_outcome": expected_outcome,
        "spec_kind": "typed_fact_next_v2",
        "problem_text": problem_text,
        "payload": {
            "schema_version": "typed-fact-next/2",
            "problem_text": problem_text,
            "length_unit": length_unit,
            "solids": solids,
            "premises": premises,
            "relations": list(relations or ()),
            "derived_sections": list(derived_sections or ()),
            "simulation_goals": list(
                simulation_goals
                or (
                    {
                        "goal_id": "sg1",
                        "kind": "construct_object",
                        "target_solid_id": solids[0]["solid_id"],
                        "quote": solids[0]["quote"],
                    },
                )
            ),
            "math_goals": list(math_goals or ()),
        },
    }


def _poly_frame_case(
    *,
    case_id: str,
    family_bucket: str,
    title: str,
    expected_outcome: str,
    problem_text: str,
    poly_config: dict[str, Any],
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "title": title,
        "expected_outcome": expected_outcome,
        "spec_kind": "poly_frame_v1",
        "problem_text": problem_text,
        "poly_config": poly_config,
    }


def _sphere_frame_case(
    *,
    case_id: str,
    family_bucket: str,
    title: str,
    expected_outcome: str,
    problem_text: str,
    sphere_config: dict[str, Any],
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "title": title,
        "expected_outcome": expected_outcome,
        "spec_kind": "sphere_frame_v1",
        "problem_text": problem_text,
        "sphere_config": sphere_config,
    }


def build_preregistered_16_blind_cases() -> list[dict[str, Any]]:
    """Create 16 brand-new problems never seen in CRPF/UCPFSQ/development/H-1/holdout69."""
    cases: list[dict[str, Any]] = [
        # 1. Right rectangular pyramid (pure dimensionless numeric: no 'a')
        _tfn2_poly_case(
            case_id="GCRPQ_BLIND_01_RECT_PYR_NUM",
            family_bucket="pyramid",
            title="Chóp M.NPQR đáy chữ nhật — số đo thuần không tham số a",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp M.NPQR có đáy NPQR là hình chữ nhật với NP = 4, NR = 5, MN vuông góc với (NPQR) và MN = 6. Tính khoảng cách từ N đến mặt phẳng (MPR).",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "M.NPQR", "quote": "Cho hình chóp M.NPQR"}],
            premises=[
                {"kind": "rectangle", "args": {"vertices": ["N", "P", "Q", "R"]}, "quote": "đáy NPQR là hình chữ nhật", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["M", "N"], "plane": ["N", "P", "Q", "R"]}, "quote": "MN vuông góc với (NPQR)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["N", "P"], "value": "4"}, "quote": "NP = 4", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["N", "R"], "value": "5"}, "quote": "NR = 5", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "6"}, "quote": "MN = 6", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "N", "plane": ["M", "P", "R"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ N đến mặt phẳng (MPR)"}
            ],
        ),
        # 2. Isosceles base pyramid (interior base-edge foot, symbolic cm unit -> poly_frame_v1)
        _poly_frame_case(
            case_id="GCRPQ_BLIND_02_ISO_FOOT_CM",
            family_bucket="pyramid",
            title="Chóp V.DEF đáy cân đơn vị cm — chân đường cao nội tại",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp V.DEF có DE = 10cm, DF = 10cm, EF = 12cm, VD vuông góc với (DEF) và VD = 8cm. Tính khoảng cách từ D đến mặt phẳng (VEF).",
            poly_config={
                "length_unit": "cm",
                "points": {
                    "D": ["0", "0", "0"],
                    "E": ["6", "8", "0"],
                    "F": ["-6", "8", "0"],
                    "V": ["0", "0", "8"],
                },
                "poly_vertices": ["V", "D", "E", "F"],
                "faces": [
                    ["day_DEF", ["D", "E", "F"]],
                    ["mat_VDE", ["V", "D", "E"]],
                    ["mat_VEF", ["V", "E", "F"]],
                    ["mat_VFD", ["V", "F", "D"]],
                ],
                "edges": [["D", "E"], ["E", "F"], ["F", "D"], ["V", "D"], ["V", "E"], ["V", "F"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_V_D"], ["pl", "day_DEF"]]],
                    ["perp_point_plane_witness", [["pt", "V"], ["pl", "day_DEF"], ["pt", "D"]]],
                ],
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["V", "E", "F"]}, "length_unit": "cm"},
                ],
            },
        ),
        # 3. Square pyramid skew lines (multi-plan with renamed Q.RSTU)
        _tfn2_poly_case(
            case_id="GCRPQ_BLIND_03_SKEW_MULTIPLAN",
            family_bucket="angle_distance",
            title="Chóp Q.RSTU đáy vuông — hai đường chéo nhau đa phương án",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp Q.RSTU có đáy RSTU là hình vuông cạnh 2a, QR vuông góc với (RSTU) và QR = 4a. Tính khoảng cách giữa hai đường thẳng QS và RT.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "Q.RSTU", "quote": "Cho hình chóp Q.RSTU"}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["R", "S", "T", "U"], "side": "2a"}, "quote": "đáy RSTU là hình vuông cạnh 2a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["Q", "R"], "plane": ["R", "S", "T", "U"]}, "quote": "QR vuông góc với (RSTU)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["Q", "R"], "value": "4a"}, "quote": "QR = 4a", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line1": ["Q", "S"], "line2": ["R", "T"]}, "solid_id": "s1", "quote": "Tính khoảng cách giữa hai đường thẳng QS và RT"}
            ],
        ),
        # 4. Right triangular pyramid multi-goal: angle_line_plane + circumscribed_sphere_radius
        _poly_frame_case(
            case_id="GCRPQ_BLIND_04_RTRI_MG_ANGLE_SPHERE",
            family_bucket="multi_goal",
            title="Tứ diện U.XYZ vuông tại Y — đa mục tiêu góc & mặt cầu",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp U.XYZ có đáy XYZ vuông tại Y, XY = 6a, YZ = 8a, UX vuông góc với (XYZ) và UX = 10a. Tính góc giữa UZ và (UXY) và bán kính mặt cầu ngoại tiếp U.XYZ.",
            poly_config={
                "length_unit": "a",
                "points": {
                    "X": ["0", "0", "0"],
                    "Y": ["6", "0", "0"],
                    "Z": ["6", "8", "0"],
                    "U": ["0", "0", "10"],
                },
                "poly_vertices": ["U", "X", "Y", "Z"],
                "faces": [
                    ["day_XYZ", ["X", "Y", "Z"]],
                    ["mat_UXY", ["U", "X", "Y"]],
                    ["mat_UYZ", ["U", "Y", "Z"]],
                    ["mat_UZX", ["U", "Z", "X"]],
                ],
                "edges": [["X", "Y"], ["Y", "Z"], ["Z", "X"], ["U", "X"], ["U", "Y"], ["U", "Z"]],
                "given_relations": [
                    ["perp_lines", [["ln", "ln_X_Y"], ["ln", "ln_Y_Z"]]],
                    ["perp_line_plane", [["ln", "ln_U_X"], ["pl", "day_XYZ"]]],
                    ["perp_point_plane_witness", [["pt", "U"], ["pl", "day_XYZ"], ["pt", "X"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["U", "Z"], "plane": ["U", "X", "Y"]}, "length_unit": "a"},
                    {"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "U.XYZ", "base": ["X", "Y", "Z"]}, "length_unit": "a"},
                ],
            },
        ),
        # 5. Equilateral right prism dihedral angle (pure numeric 6, 8)
        _poly_frame_case(
            case_id="GCRPQ_BLIND_05_PRISM_DIHEDRAL_NUM",
            family_bucket="prism_cuboid",
            title="Lăng trụ tam giác đều DEF.D'E'F' số đo thuần — nhị diện",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho lăng trụ tam giác đều DEF.D'E'F' có DE = 6, DD' = 8. Tính góc giữa mặt phẳng (D'EF) và mặt phẳng (DEF).",
            poly_config={
                "length_unit": "1",
                "chart_metric": [["36", "18", "0"], ["18", "36", "0"], ["0", "0", "64"]],
                "points": {
                    "D": ["0", "0", "0"],
                    "E": ["1", "0", "0"],
                    "F": ["0", "1", "0"],
                    "D'": ["0", "0", "1"],
                    "E'": ["1", "0", "1"],
                    "F'": ["0", "1", "1"],
                },
                "poly_vertices": ["D", "E", "F", "D'", "E'", "F'"],
                "faces": [
                    ["day_DEF", ["D", "E", "F"]],
                    ["day_D'E'F'", ["D'", "E'", "F'"]],
                    ["mat_DEE'D'", ["D", "E", "E'", "D'"]],
                    ["mat_EFF'E'", ["E", "F", "F'", "E'"]],
                    ["mat_FDD'F'", ["F", "D", "D'", "F'"]],
                ],
                "edges": [
                    ["D", "E"], ["E", "F"], ["F", "D"],
                    ["D'", "E'"], ["E'", "F'"], ["F'", "D'"],
                    ["D", "D'"], ["E", "E'"], ["F", "F'"],
                ],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_D_D'"], ["pl", "day_DEF"]]],
                    ["perp_point_plane_witness", [["pt", "D'"], ["pl", "day_DEF"], ["pt", "D"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["D'", "E", "F"], "plane2": ["D", "E", "F"]}, "length_unit": "1"},
                ],
            },
        ),
        # 6. Cube 3-midpoint/vertex section (renamed MNPQ.M'N'P'Q')
        _tfn2_poly_case(
            case_id="GCRPQ_BLIND_06_CUBE_SECTION",
            family_bucket="section",
            title="Hình lập phương MNPQ.M'N'P'Q' — thiết diện qua trung điểm",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình lập phương MNPQ.M'N'P'Q' có đáy MNPQ là hình vuông cạnh 4a và MM' = 4a. Gọi H là trung điểm của M'Q', K là trung điểm của P'Q'. Dựng thiết diện của hình lập phương MNPQ.M'N'P'Q' với mặt phẳng (NHK). Tính diện tích thiết diện đó.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "prism", "notation": "MNPQ.M'N'P'Q'", "quote": "Cho hình lập phương MNPQ.M'N'P'Q'"}],
            premises=[
                {"kind": "right_prism", "args": {"base": ["M", "N", "P", "Q"], "top": ["M'", "N'", "P'", "Q'"]}, "quote": "Cho hình lập phương MNPQ.M'N'P'Q'", "solid_id": "s1"},
                {"kind": "regular_polygon", "args": {"vertices": ["M", "N", "P", "Q"], "side": "4a"}, "quote": "đáy MNPQ là hình vuông cạnh 4a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "M'"], "value": "4a"}, "quote": "MM' = 4a", "solid_id": "s1"},
                {"kind": "midpoint", "args": {"point": "H", "segment": ["M'", "Q'"]}, "quote": "H là trung điểm của M'Q'", "solid_id": "s1"},
                {"kind": "midpoint", "args": {"point": "K", "segment": ["P'", "Q'"]}, "quote": "K là trung điểm của P'Q'", "solid_id": "s1"},
            ],
            derived_sections=[
                {
                    "section_id": "sec1",
                    "target_solid_id": "s1",
                    "plane_kind": "constrained",
                    "plane_name": "α",
                    "constraints": [{"kind": "contains_points", "operands": ["N", "H", "K"]}],
                    "quote": "Dựng thiết diện của hình lập phương MNPQ.M'N'P'Q' với mặt phẳng (NHK)",
                }
            ],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình lập phương MNPQ.M'N'P'Q'"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec1", "quote": "Dựng thiết diện của hình lập phương MNPQ.M'N'P'Q' với mặt phẳng (NHK)"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "sec1"}, "solid_id": "s1", "quote": "Dựng thiết diện của hình lập phương MNPQ.M'N'P'Q' với mặt phẳng (NHK). Tính diện tích thiết diện đó"}
            ],
        ),
        # 7. Parallel section through ratio 1/3 point on pyramid
        _poly_frame_case(
            case_id="GCRPQ_BLIND_07_PARALLEL_SEC_RATIO_ONE_THIRD",
            family_bucket="section",
            title="Chóp T.ABCD đáy vuông — thiết diện song song đáy tỉ số 1/3",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp T.ABCD có đáy ABCD là hình vuông cạnh 6a, TA vuông góc với (ABCD) và TA = 9a. Điểm K trên đoạn TA thỏa mãn TK = (1/3)TA; qua K dựng mặt phẳng (α) song song với (ABCD). Tính diện tích thiết diện cắt chóp bởi (α).",
            poly_config={
                "length_unit": "a",
                "points": {
                    "A": ["0", "0", "0"],
                    "B": ["6", "0", "0"],
                    "C": ["6", "6", "0"],
                    "D": ["0", "6", "0"],
                    "T": ["0", "0", "9"],
                },
                "poly_vertices": ["T", "A", "B", "C", "D"],
                "faces": [
                    ["day_ABCD", ["A", "B", "C", "D"]],
                    ["mat_TAB", ["T", "A", "B"]],
                    ["mat_TBC", ["T", "B", "C"]],
                    ["mat_TCD", ["T", "C", "D"]],
                    ["mat_TDA", ["T", "D", "A"]],
                ],
                "edges": [
                    ["A", "B"], ["B", "C"], ["C", "D"], ["D", "A"],
                    ["T", "A"], ["T", "B"], ["T", "C"], ["T", "D"],
                ],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_T_A"], ["pl", "day_ABCD"]]],
                    ["perp_point_plane_witness", [["pt", "T"], ["pl", "day_ABCD"], ["pt", "A"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_k",
                        "operator_id": "op.divide_segment_ratio",
                        "output_label": "K",
                        "input_refs": {"a": "T", "b": "A"},
                        "params": {"ratio": "1/3"},
                        "source_fact_ref": "p4",
                        "description": "Điểm K trên đoạn TA thỏa mãn TK = (1/3)TA.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_point_parallel_plane",
                        "output_label": "pl_sec",
                        "input_refs": {"point": "K", "plane": "day_ABCD"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Qua K dựng mặt phẳng (α) song song với (ABCD).",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "a"},
                ],
            },
        ),
        # 8. Right cuboid volume + space diagonal multi-goal (unit cm -> poly_frame_v1)
        _poly_frame_case(
            case_id="GCRPQ_BLIND_08_CUBOID_MG_VOL_DIAG",
            family_bucket="prism_cuboid",
            title="Hình hộp chữ nhật ABCD.A'B'C'D' đơn vị cm — thể tích & đường chéo",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 3cm, AD = 4cm, AA' = 12cm. Tính độ dài đường chéo AC' và thể tích khối hộp chữ nhật.",
            poly_config={
                "length_unit": "cm",
                "points": {
                    "A": ["0", "0", "0"],
                    "B": ["3", "0", "0"],
                    "C": ["3", "4", "0"],
                    "D": ["0", "4", "0"],
                    "A'": ["0", "0", "12"],
                    "B'": ["3", "0", "12"],
                    "C'": ["3", "4", "12"],
                    "D'": ["0", "4", "12"],
                },
                "poly_vertices": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
                "faces": [
                    ["day_ABCD", ["A", "B", "C", "D"]],
                    ["day_A'B'C'D'", ["A'", "B'", "C'", "D'"]],
                    ["mat_ABB'A'", ["A", "B", "B'", "A'"]],
                    ["mat_BCC'B'", ["B", "C", "C'", "B'"]],
                    ["mat_CDD'C'", ["C", "D", "D'", "C'"]],
                    ["mat_DAA'D'", ["D", "A", "A'", "D'"]],
                ],
                "edges": [
                    ["A", "B"], ["B", "C"], ["C", "D"], ["D", "A"],
                    ["A'", "B'"], ["B'", "C'"], ["C'", "D'"], ["D'", "A'"],
                    ["A", "A'"], ["B", "B'"], ["C", "C'"], ["D", "D'"],
                ],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_A_A'"], ["pl", "day_ABCD"]]],
                    ["perp_lines", [["ln", "ln_A_B"], ["ln", "ln_D_A"]]],
                ],
                "goals": [
                    {"goal_kind": "segment_length", "operands": {"a": "A", "b": "C'"}, "length_unit": "cm"},
                    {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "length_unit": "cm"},
                ],
            },
        ),
        # 9. Cylinder parallel-to-axis rectangular section (pure numeric R=10, h=12, d=6; ZERO unused orphan point!)
        {
            "case_id": "GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN",
            "family_bucket": "curved_cylinder",
            "title": "Hình trụ số đo thuần 10, 12 cắt song song trục d = 6 — không điểm thừa",
            "expected_outcome": "GOAL_VERIFIED",
            "spec_kind": "curved_frame_v1",
            "problem_text": "Hình trụ trục KK' bán kính 10, cao 12; thiết diện song song trục tại khoảng cách 6 qua M, N, P. Tính diện tích thiết diện và khoảng cách từ K tới (MNP).",
            "curved_config": {
                "solid_kind": "cylinder",
                "length_unit": "1",
                "center_label": "K",
                "top_label": "Kp",
                "radius": "10",
                "points": {
                    "K": ["0", "0", "0"],
                    "Kp": ["0", "0", "12"],
                    "M": ["6", "-8", "0"],
                    "N": ["6", "8", "0"],
                    "P": ["6", "8", "12"],
                },
                "planes": {
                    "pl_base": {"three_points": ["K", "M", "N"]},
                    "pl_sec": {"three_points": ["M", "N", "P"]},
                },
                "lines": {"ln_KKp": ["K", "Kp"]},
                "segments": {"seg_KKp": ["K", "Kp"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_KKp"], ["pl", "pl_base"]]],
                    ["parallel_line_plane", [["ln", "ln_KKp"], ["pl", "pl_sec"]]],
                    ["point_on_plane", [["pt", "M"], ["pl", "pl_sec"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_sec"}, "length_unit": "1"},
                    {"goal_kind": "distance_point_plane", "operands": {"point": "K", "plane": ["M", "N", "P"]}, "length_unit": "1"},
                ],
            },
        },
        # 10. Cylinder lateral area (symbolic 'a', R=2a, h=5a)
        {
            "case_id": "GCRPQ_BLIND_10_CYL_LAT_AREA_SYMB",
            "family_bucket": "curved_cylinder",
            "title": "Hình trụ tham số a — diện tích xung quanh",
            "expected_outcome": "GOAL_VERIFIED",
            "spec_kind": "curved_frame_v1",
            "problem_text": "Cho hình trụ trục OO' có bán kính đáy bằng 2a và chiều cao bằng 5a. Tính diện tích xung quanh của hình trụ.",
            "curved_config": {
                "solid_kind": "cylinder",
                "length_unit": "a",
                "center_label": "O",
                "top_label": "Op",
                "radius": "2",
                "points": {
                    "O": ["0", "0", "0"],
                    "Op": ["0", "0", "5"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                },
                "lines": {"ln_axis": ["O", "Op"]},
                "segments": {"seg_axis": ["O", "Op"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_axis"], ["pl", "pl_base"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_solid_lateral_area", "operands": {"curved_solid": "csolid_main"}, "length_unit": "a"},
                ],
            },
        },
        # 11. Cone multi-goal numeric (R=6, h=8, renamed apex V, center K, base X,Y,Z, cutting plane (beta) at z=4)
        {
            "case_id": "GCRPQ_BLIND_11_CONE_MG_NUM",
            "family_bucket": "curved_cone",
            "title": "Hình nón đỉnh V tâm K số đo thuần — mặt cầu & thiết diện song song",
            "expected_outcome": "GOAL_VERIFIED",
            "spec_kind": "curved_frame_v1",
            "problem_text": "Hình nón đỉnh V, đáy tâm K bán kính 6, chiều cao 8; mặt (β) song song đáy qua D, E, F ở độ cao 4; các điểm X, Y, Z trên đường tròn đáy.",
            "curved_config": {
                "solid_kind": "cone",
                "length_unit": "1",
                "center_label": "K",
                "top_label": "V",
                "radius": "6",
                "points": {
                    "V": ["0", "0", "8"],
                    "K": ["0", "0", "0"],
                    "X": ["6", "0", "0"],
                    "Y": ["0", "6", "0"],
                    "Z": ["-6", "0", "0"],
                    "D": ["3", "0", "4"],
                    "E": ["0", "3", "4"],
                    "F": ["-3", "0", "4"],
                },
                "planes": {
                    "pl_base": {"three_points": ["K", "X", "Y"]},
                    "pl_beta": {"three_points": ["D", "E", "F"]},
                },
                "lines": {"ln_VK": ["K", "V"], "ln_VX": ["V", "X"]},
                "segments": {"seg_VK": ["K", "V"], "seg_KX": ["K", "X"]},
                "given_relations": [
                    ["point_on_plane", [["pt", "K"], ["pl", "pl_base"]]],
                    ["point_on_plane", [["pt", "X"], ["pl", "pl_base"]]],
                    ["point_on_plane", [["pt", "Y"], ["pl", "pl_base"]]],
                    ["perp_line_plane", [["ln", "ln_VK"], ["pl", "pl_base"]]],
                    ["parallel_plane_plane", [["pl", "pl_beta"], ["pl", "pl_base"]]],
                    ["point_on_plane", [["pt", "D"], ["pl", "pl_beta"]]],
                    ["point_on_line", [["pt", "D"], ["ln", "ln_VX"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_circumscribed_sphere_radius", "operands": {"curved_solid": "csolid_main", "solid_ref": "V.K", "center_label": "I"}, "length_unit": "1"},
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_beta", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "length_unit": "1"},
                    {"goal_kind": "curved_volume_ratio", "operands": {"curved_solid": "csolid_main", "plane": "pl_beta", "section_id": "td", "derived_id": "kn", "numerator_role": "sub"}, "length_unit": "1"},
                ],
            },
        },
        # 12. Cone volume + axial witness (symbolic 'a', R=3a, h=4a)
        _tfn2_poly_case(
            case_id="GCRPQ_BLIND_12_CONE_VOL_SYMB",
            family_bucket="curved_cone",
            title="Hình nón tham số a — thể tích",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình nón (H) có bán kính đáy bằng 3a và chiều cao bằng 4a. Mặt phẳng (R) đi qua trục của hình nón cắt hình nón theo một tam giác. Tính thể tích của khối nón (H).",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(H)", "radius": "3a", "height": "4a", "quote": "Cho hình nón (H) có bán kính đáy bằng 3a và chiều cao bằng 4a"}],
            premises=[],
            derived_sections=[
                {
                    "section_id": "sec",
                    "target_solid_id": "s1",
                    "plane_kind": "axial_section",
                    "plane_name": "R",
                    "quote": "Mặt phẳng (R) đi qua trục của hình nón cắt hình nón theo một tam giác",
                }
            ],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (H) có bán kính đáy bằng 3a và chiều cao bằng 4a"},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": "Mặt phẳng (R) đi qua trục của hình nón cắt hình nón theo một tam giác"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích của khối nón (H)"}
            ],
        ),
        # 13. Sphere-plane intersection numeric (R=13, d=5, center I, plane (P))
        _sphere_frame_case(
            case_id="GCRPQ_BLIND_13_SPHERE_SEC_NUM",
            family_bucket="curved_sphere",
            title="Mặt cầu tâm I bán kính 13 cắt mặt phẳng cách 5 — số đo thuần",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho mặt cầu (S) tâm I bán kính R = 13. Mặt phẳng (P) cách tâm I một khoảng bằng 5 cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện đó.",
            sphere_config={
                "length_unit": "1",
                "center_label": "I",
                "radius": "13",
                "points": {"I": ["0", "0", "0"]},
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_P": {"point": ["0", "0", "5"], "normal": ["0", "0", "1"]},
                },
                "goals": [
                    {"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_main", "plane": "pl_P", "section_id": "td", "section_kind": "at_distance_from_center"}, "length_unit": "1"},
                ],
            },
        ),
        # 14. Deep ratio + point-to-line distance (2/5 ratio, renamed V.ABCD)
        _tfn2_poly_case(
            case_id="GCRPQ_BLIND_14_RATIO_TWO_FIFTHS_DPL",
            family_bucket="derived_point",
            title="Chóp V.ABCD điểm chia tỉ số 2/5 & khoảng cách tới đường",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp V.ABCD có đáy ABCD là hình chữ nhật với AB = 5a, AD = 10a, VA vuông góc với (ABCD) và VA = 5a. Điểm K thuộc đoạn VA sao cho VK = 2/5 VA. Tính khoảng cách từ K đến đường thẳng CD.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "V.ABCD", "quote": "Cho hình chóp V.ABCD"}],
            premises=[
                {"kind": "rectangle", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "đáy ABCD là hình chữ nhật", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["V", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "VA vuông góc với (ABCD)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "5a"}, "quote": "AB = 5a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "10a"}, "quote": "AD = 10a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["V", "A"], "value": "5a"}, "quote": "VA = 5a", "solid_id": "s1"},
                {"kind": "divide_segment", "args": {"point": "K", "segment": ["V", "A"], "ratio": "2/5"}, "quote": "Điểm K thuộc đoạn VA sao cho VK = 2/5 VA", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "K", "line": ["C", "D"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ K đến đường thẳng CD"}
            ],
        ),
        # 15. Negative fail-closed boundary: cylinder tangent generatrix d = R
        {
            "case_id": "GCRPQ_BLIND_15_NEG_CYL_TANGENT_GENERATRIX",
            "family_bucket": "fail_closed_boundary",
            "title": "Biên âm: mặt phẳng tiếp xúc đường sinh hình trụ d = R",
            "expected_outcome": "DEGENERATE_TANGENT_GENERATRIX",
            "spec_kind": "curved_frame_v1",
            "problem_text": "Hình trụ trục OO' bán kính 5, cao 8; mặt phẳng (ABC) song song trục tại khoảng cách 5. Tính diện tích thiết diện.",
            "curved_config": {
                "solid_kind": "cylinder",
                "length_unit": "1",
                "center_label": "O",
                "top_label": "Op",
                "radius": "5",
                "points": {
                    "O": ["0", "0", "0"],
                    "Op": ["0", "0", "8"],
                    "A": ["5", "0", "0"],
                    "B": ["5", "3", "0"],
                    "C": ["5", "0", "8"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_sec": {"three_points": ["A", "B", "C"]},
                },
                "lines": {"ln_OOp": ["O", "Op"]},
                "segments": {"seg_OOp": ["O", "Op"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_OOp"], ["pl", "pl_base"]]],
                    ["parallel_line_plane", [["ln", "ln_OOp"], ["pl", "pl_sec"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_sec"}, "length_unit": "1"},
                ],
            },
        },
        # 16. Negative fail-closed boundary: sphere disjoint cutting intent (d > R)
        _sphere_frame_case(
            case_id="GCRPQ_BLIND_16_NEG_SPHERE_DISJOINT",
            family_bucket="fail_closed_boundary",
            title="Biên âm: mặt phẳng cách tâm d > R không cắt mặt cầu",
            expected_outcome="FAIL_CLOSED_REFUSED",
            problem_text="Cho mặt cầu (S) tâm O bán kính R = 4. Mặt phẳng (P) cách tâm O một khoảng bằng 6 cắt mặt cầu theo đường tròn. Tính diện tích thiết diện.",
            sphere_config={
                "length_unit": "1",
                "center_label": "O",
                "radius": "4",
                "points": {"O": ["0", "0", "0"]},
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_P": {"point": ["0", "0", "6"], "normal": ["0", "0", "1"]},
                },
                "goals": [
                    {"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_main", "plane": "pl_P", "section_id": "td", "section_kind": "at_distance_from_center"}, "length_unit": "1"},
                ],
            },
        ),
    ]
    return cases


def _capture_before_snapshots(work_root: Path) -> dict[str, Any]:
    snap_dir = work_root / "before_snapshots"
    snap_dir.mkdir(parents=True, exist_ok=True)
    planner = G.DynamicConstructionPlanner(mode="v2")
    gf = G.guide_factory(G.REL98_PROFILE)
    bd = G.SearchBudget(**G.BUDGET_COMMON, **P.SEARCH_ENGINES[G.CPSEQ_ENGINE])

    gen_traces: list[dict[str, Any]] = []
    all_specs = [
        *[{**sp, "source_set": "ucpfsq_22"} for sp in CR.build_22_acceptance_cases()],
        *[{"case_id": sp["case_id"], "family_bucket": sp["family_bucket"], "label": sp["label"], "kind": "workload", "item": {"frame": sp["frame"], "goal_specs": sp["goal_specs"]}, "problem_text": sp["frame"].problem_text, "source_set": "crpf_generalization_12"} for sp in CR.build_12_generalization_cases()],
    ]
    for sp in all_specs:
        cid = str(sp["case_id"])
        pt = str(sp["problem_text"])
        if sp["kind"] == "typed_fact_next_v2":
            br = B.bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=sp["payload"])
            if not (br.accepted and br.frame is not None):
                gen_traces.append({"case_id": cid, "renderable": False, "bridge_code": str(br.source_gate_code)})
                continue
            fr, gs = br.frame, br.goal_specs
        else:
            fr, gs = sp["item"]["frame"], sp["item"]["goal_specs"]
        pr = planner.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=gf())
        sc = PA.compile_proof_graph_to_scene3d(fr, pr.best_plan.proof_graph, pr.best_plan.presentation_graph)
        gen_traces.append({
            "case_id": cid,
            "source_set": sp["source_set"],
            "renderable": True,
            "length_unit": fr.length_unit,
            "points": sorted(o["id"] for o in sc["objects"] if o.get("type") == "point3"),
            "steps": [
                {
                    "step_index": st.get("step_index"),
                    "presentation_role": st.get("presentation_role"),
                    "semantic_kind": st.get("semantic_kind"),
                    "learner_text": st.get("learner_text"),
                    "pedagogical_subtitle": st.get("pedagogical_subtitle"),
                    "justification_text": st.get("justification_text"),
                }
                for st in (sc.get("formation") or {}).get("steps") or ()
            ],
        })
    (snap_dir / "before_33_traces.json").write_text(
        json.dumps({"schema_version": "gcrpq-before-traces/1", "cases": gen_traces}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    samples = CR.build_22_sample_envelopes()
    (snap_dir / "before_22_samples.json").write_text(
        json.dumps({
            "schema_version": "gcrpq-before-samples/1",
            "count": len(samples),
            "sample_ids": [s["ucp_meta"]["case_id"] for s in samples],
        }, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return {
        "before_33_count": len(gen_traces),
        "before_22_samples_count": len(samples),
        "before_33_sha256": G.sha256_file(snap_dir / "before_33_traces.json"),
    }


def main() -> int:
    dirs = G.make_run_dirs()
    G.GCRPQ_WORK_ROOT.mkdir(parents=True, exist_ok=True)
    head_sha = G.run_git(G.REPO_ROOT, "rev-parse", "HEAD").strip()
    branch = G.run_git(G.REPO_ROOT, "rev-parse", "--abbrev-ref", "HEAD").strip()
    dirty = bool(G.run_git(G.REPO_ROOT, "status", "--short").strip())
    cpseq_tree = G.run_git(G.REPO_ROOT, "rev-parse", f"{G.CPSEQ_EVAL_COMMIT}:backend/app/simulation/construction").strip()

    cand_arts = sorted((G.BACKEND_DIR / "app/simulation/construction/policy_artifacts").glob("*rel98*.json"))
    assert cand_arts, "No rel98 artifact found in policy_artifacts"
    art_path = cand_arts[0]
    art_bytes = art_path.read_bytes()
    art_sha = hashlib.sha256(art_bytes).hexdigest()
    art_json = json.loads(art_bytes.decode("utf-8"))
    weights_sha_field = str(art_json.get("weights_sha256") or "")

    # Verify holdout69 disjointness & hash-lock 16 preregistered blind cases BEFORE any edits
    h69 = G.holdout69_fingerprints()
    blind_cases = build_preregistered_16_blind_cases()
    for c in blind_cases:
        assert c["case_id"] not in h69["case_ids"], f"Holdout69 collision on {c['case_id']}"
        assert G.text_sha256(c["problem_text"]) not in h69["text_sha256"], f"Holdout69 text collision on {c['case_id']}"

    blind_payload = {
        "schema_version": "gcrpq-preregistered-blind-set/1",
        "locked_before_edits": True,
        "count": len(blind_cases),
        "cases": blind_cases,
    }
    blind_path = dirs["preregistered"] / "independent_qualification_set.json"
    G.write_json_clean(blind_path, blind_payload)
    blind_sha = G.sha256_file(blind_path)

    # Schema/materialization-only validation (DO NOT invoke planner or presentation on blind cases!)
    blind_mat_summary = []
    for sp in blind_cases:
        cid, fr, gs, info = G.materialize_blind_case(sp)
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        assert info["bridge_accepted"] and fr is not None and fr_err is None and len(gs) >= 1, (
            f"Blind case {cid} failed schema materialization: info={info}, fr_err={fr_err}"
        )
        blind_mat_summary.append({
            "case_id": cid,
            "spec_kind": sp["spec_kind"],
            "bridge_status": info["bridge_status"],
            "goal_count": len(gs),
        })

    cache_clean = _clean_safe_regenerable_caches()
    snap_info = _capture_before_snapshots(G.GCRPQ_WORK_ROOT)

    receipt = {
        "schema_version": "gcrpq-preflight/1",
        "run_id": G.RUN_ID,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "worktree": "<WT01>",
        "branch": branch,
        "head_commit": head_sha,
        "baseline_crpf_commit": G.BASELINE_COMMIT,
        "previous_ucpfsq_commit": G.UCPFSQ_COMMIT,
        "cpseq_commit": G.CPSEQ_EVAL_COMMIT,
        "cpseq_app_tree": cpseq_tree,
        "git_clean_at_start": not dirty,
        "storage": {
            "drive_c_free_gib": G.free_disk_gib(Path("C:/")),
            "drive_d_free_gib": G.free_disk_gib(Path("D:/")),
            "min_required_d_gib": 10.0,
            "cache_cleanup": cache_clean,
            "working_dir": "<GCRPQ_WORK>",
            "temp_node_modules_junction_exists": (G.FRONTEND_DIR / "node_modules").exists(),
        },
        "frozen_rel98_artifact_sha256": art_sha,
        "frozen_rel98_weights_sha256": weights_sha_field,
        "rel98_match": (art_sha == G.REL98_SHA256 and weights_sha_field == G.REL98_WEIGHTS_SHA256),
        "runtime_defaults": {
            "cache_version": str(CACHE_VERSION),
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "axo_vacl_mode": "off",
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "base_operator_count": len(OP.OPERATOR_SPECS),
            "total_operator_count": len(OP.ALL_OPERATOR_SPECS),
            "authorized_training_roles": sorted(AUTHORIZED_TRAINING_ROLES),
            "student_training_allowed": STUDENT_TRAINING_ALLOWED,
        },
        "preregistered_blind_set": {
            "path": "preregistered/independent_qualification_set.json",
            "count": len(blind_cases),
            "sha256": blind_sha,
            "materialization_only_verified": True,
            "materialized_cases": blind_mat_summary,
        },
        "before_snapshots": snap_info,
    }
    G.write_json_clean(dirs["receipts"] / "cycle0_preflight_receipt.json", receipt)
    print(f"GCRPQ_CYCLE0_OK head={head_sha[:9]} rel98={receipt['rel98_match']} blind={len(blind_cases)} blind_sha={blind_sha[:12]} d_free={receipt['storage']['drive_d_free_gib']}GiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
