# -*- coding: utf-8 -*-
"""Cycle 0: Preflight frozen invariants, BEFORE audit from existing GCRPQ envelopes, and lock 20-case INTERNAL_HOLDOUT."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import cppfv_common as H  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import operators as OP, policy as P  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)


def _tfn2(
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


def _poly(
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


def _curved(
    *,
    case_id: str,
    family_bucket: str,
    title: str,
    expected_outcome: str,
    problem_text: str,
    curved_config: dict[str, Any],
) -> dict[str, Any]:
    return {
        "case_id": case_id,
        "family_bucket": family_bucket,
        "title": title,
        "expected_outcome": expected_outcome,
        "spec_kind": "curved_frame_v1",
        "problem_text": problem_text,
        "curved_config": curved_config,
    }


def _sphere(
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


def build_internal_holdout_20() -> list[dict[str, Any]]:
    """20 brand-new internal holdout cases (disjoint from holdout69, CRPF, and GCRPQ blind)."""
    return [
        # 1. Pyramid 3-perps interior foot + unit cm
        _poly(
            case_id="CPPFV_IH_01_OBLIQUE_PYR_DPP",
            family_bucket="pyramid_distance_3perps",
            title="Chóp P.QRS đáy cân đơn vị cm — ba đường vuông góc chân nội tại",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp P.QRS có đáy QRS cân với QR = QS = 13cm, RS = 10cm, PQ vuông góc với (QRS) và PQ = 12cm. Tính khoảng cách từ Q đến mặt phẳng (PRS).",
            poly_config={
                "length_unit": "cm",
                "points": {
                    "Q": ["0", "0", "0"],
                    "R": ["5", "12", "0"],
                    "S": ["-5", "12", "0"],
                    "P": ["0", "0", "12"],
                },
                "poly_vertices": ["P", "Q", "R", "S"],
                "faces": [
                    ["day_QRS", ["Q", "R", "S"]],
                    ["mat_PQR", ["P", "Q", "R"]],
                    ["mat_PRS", ["P", "R", "S"]],
                    ["mat_PSQ", ["P", "S", "Q"]],
                ],
                "edges": [["Q", "R"], ["R", "S"], ["S", "Q"], ["P", "Q"], ["P", "R"], ["P", "S"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_P_Q"], ["pl", "day_QRS"]]],
                    ["perp_point_plane_witness", [["pt", "P"], ["pl", "day_QRS"], ["pt", "Q"]]],
                ],
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "Q", "plane": ["P", "R", "S"]}, "length_unit": "cm"},
                ],
            },
        ),
        # 2. Pyramid angle line-plane with 1/3 ratio point
        _tfn2(
            case_id="CPPFV_IH_02_PYR_ALP_RATIO",
            family_bucket="pyramid_angle_ratio",
            title="Chóp V.EFGH đáy vuông — góc đường-mặt qua điểm chia 1/3",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp V.EFGH có đáy EFGH là hình vuông cạnh 6a, VE vuông góc với (EFGH) và VE = 9a. Gọi M thuộc cạnh VE sao cho VM = 1/3 VE. Tính góc giữa đường thẳng MG và mặt phẳng (VEF).",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "V.EFGH", "quote": "Cho hình chóp V.EFGH"}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["E", "F", "G", "H"], "side": "6a"}, "quote": "đáy EFGH là hình vuông cạnh 6a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["V", "E"], "plane": ["E", "F", "G", "H"]}, "quote": "VE vuông góc với (EFGH)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["V", "E"], "value": "9a"}, "quote": "VE = 9a", "solid_id": "s1"},
                {"kind": "divide_segment", "args": {"point": "M", "segment": ["V", "E"], "ratio": "1/3"}, "quote": "M thuộc cạnh VE sao cho VM = 1/3 VE", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "angle", "target": {"line": ["M", "G"], "plane": ["V", "E", "F"]}, "solid_id": "s1", "quote": "Tính góc giữa đường thẳng MG và mặt phẳng (VEF)"}
            ],
        ),
        # 3. Triangular pyramid acute dihedral angle with interior foot + unit m
        _poly(
            case_id="CPPFV_IH_03_PYR_DIHEDRAL_ACUTE",
            family_bucket="pyramid_dihedral",
            title="Chóp K.MNP đáy đều cạnh 4m — góc nhị diện nhọn có chân nội tại",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp K.MNP có đáy MNP là tam giác đều cạnh 4m, KM vuông góc với (MNP) và KM = 6m. Tính góc giữa mặt phẳng (KNP) và mặt phẳng (MNP).",
            poly_config={
                "length_unit": "m",
                "chart_metric": [["16", "8", "0"], ["8", "16", "0"], ["0", "0", "36"]],
                "points": {
                    "M": ["0", "0", "0"],
                    "N": ["1", "0", "0"],
                    "P": ["0", "1", "0"],
                    "K": ["0", "0", "1"],
                },
                "poly_vertices": ["K", "M", "N", "P"],
                "faces": [
                    ["day_MNP", ["M", "N", "P"]],
                    ["mat_KMN", ["K", "M", "N"]],
                    ["mat_KNP", ["K", "N", "P"]],
                    ["mat_KPM", ["K", "P", "M"]],
                ],
                "edges": [["M", "N"], ["N", "P"], ["P", "M"], ["K", "M"], ["K", "N"], ["K", "P"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_K_M"], ["pl", "day_MNP"]]],
                    ["perp_point_plane_witness", [["pt", "K"], ["pl", "day_MNP"], ["pt", "M"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "N", "P"], "plane2": ["M", "N", "P"]}, "length_unit": "m"},
                ],
            },
        ),
        # 4. Right triangle pyramid circumscribed sphere radius (dimensionless 5, 12, 10)
        _poly(
            case_id="CPPFV_IH_04_PYR_CIRCUM_RTRI",
            family_bucket="circumsphere",
            title="Tứ diện P.QRS vuông tại R số đo thuần — mặt cầu ngoại tiếp",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho tứ diện P.QRS có đáy QRS vuông tại R với QR = 5, RS = 12, PQ vuông góc với (QRS) và PQ = 10. Tính bán kính mặt cầu ngoại tiếp tứ diện P.QRS.",
            poly_config={
                "length_unit": "1",
                "points": {
                    "Q": ["0", "0", "0"],
                    "R": ["5", "0", "0"],
                    "S": ["5", "12", "0"],
                    "P": ["0", "0", "10"],
                },
                "poly_vertices": ["P", "Q", "R", "S"],
                "faces": [
                    ["day_QRS", ["Q", "R", "S"]],
                    ["mat_PQR", ["P", "Q", "R"]],
                    ["mat_PRS", ["P", "R", "S"]],
                    ["mat_PSQ", ["P", "S", "Q"]],
                ],
                "edges": [["Q", "R"], ["R", "S"], ["S", "Q"], ["P", "Q"], ["P", "R"], ["P", "S"]],
                "given_relations": [
                    ["perp_lines", [["ln", "ln_Q_R"], ["ln", "ln_R_S"]]],
                    ["perp_line_plane", [["ln", "ln_P_Q"], ["pl", "day_QRS"]]],
                    ["perp_point_plane_witness", [["pt", "P"], ["pl", "day_QRS"], ["pt", "Q"]]],
                ],
                "goals": [
                    {"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "P.QRS", "base": ["Q", "R", "S"]}, "length_unit": "1"},
                ],
            },
        ),
        # 5. Right equilateral triangular prism dihedral angle
        _poly(
            case_id="CPPFV_IH_05_PRISM_DIHEDRAL",
            family_bucket="prism_dihedral",
            title="Lăng trụ tam giác đều MNP.M'N'P' cạnh 4, cao 6 — nhị diện sạch không trùng tia",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho lăng trụ tam giác đều MNP.M'N'P' có cạnh đáy bằng 4 và cạnh bên bằng 6. Tính góc phẳng nhị diện giữa hai mặt phẳng (M'NP) và (MNP).",
            poly_config={
                "length_unit": "1",
                "chart_metric": [["16", "8", "0"], ["8", "16", "0"], ["0", "0", "36"]],
                "points": {
                    "M": ["0", "0", "0"],
                    "N": ["1", "0", "0"],
                    "P": ["0", "1", "0"],
                    "M'": ["0", "0", "1"],
                    "N'": ["1", "0", "1"],
                    "P'": ["0", "1", "1"],
                },
                "poly_vertices": ["M", "N", "P", "M'", "N'", "P'"],
                "faces": [
                    ["day_MNP", ["M", "N", "P"]],
                    ["day_M'N'P'", ["M'", "N'", "P'"]],
                    ["mat_MNN'M'", ["M", "N", "N'", "M'"]],
                    ["mat_NPP'N'", ["N", "P", "P'", "N'"]],
                    ["mat_PMM'P'", ["P", "M", "M'", "P'"]],
                ],
                "edges": [
                    ["M", "N"], ["N", "P"], ["P", "M"],
                    ["M'", "N'"], ["N'", "P'"], ["P'", "M'"],
                    ["M", "M'"], ["N", "N'"], ["P", "P'"],
                ],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_M_M'"], ["pl", "day_MNP"]]],
                    ["perp_point_plane_witness", [["pt", "M'"], ["pl", "day_MNP"], ["pt", "M"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "P"]}, "length_unit": "1"},
                ],
            },
        ),
        # 6. Right triangular prism oblique plane section
        _poly(
            case_id="CPPFV_IH_06_PRISM_OBLIQUE_SEC",
            family_bucket="prism_section",
            title="Lăng trụ đứng XYZ.X'Y'Z' — thiết diện qua ba điểm trên cạnh",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho lăng trụ đứng XYZ.X'Y'Z' có đáy XYZ vuông tại X với XY = 6a, XZ = 8a và XX' = 10a. Gọi I là trung điểm X'Y', J là trung điểm X'Z'. Dựng thiết diện của lăng trụ với mặt phẳng (YIJ) và tính diện tích thiết diện.",
            poly_config={
                "length_unit": "a",
                "points": {
                    "X": ["0", "0", "0"],
                    "Y": ["6", "0", "0"],
                    "Z": ["0", "8", "0"],
                    "X'": ["0", "0", "10"],
                    "Y'": ["6", "0", "10"],
                    "Z'": ["0", "8", "10"],
                },
                "poly_vertices": ["X", "Y", "Z", "X'", "Y'", "Z'"],
                "faces": [
                    ["day_XYZ", ["X", "Y", "Z"]],
                    ["day_X'Y'Z'", ["X'", "Y'", "Z'"]],
                    ["mat_XYY'X'", ["X", "Y", "Y'", "X'"]],
                    ["mat_YZZ'Y'", ["Y", "Z", "Z'", "Y'"]],
                    ["mat_ZXX'Z'", ["Z", "X", "X'", "Z'"]],
                ],
                "edges": [
                    ["X", "Y"], ["Y", "Z"], ["Z", "X"],
                    ["X'", "Y'"], ["Y'", "Z'"], ["Z'", "X'"],
                    ["X", "X'"], ["Y", "Y'"], ["Z", "Z'"],
                ],
                "given_relations": [
                    ["perp_lines", [["ln", "ln_X_Y"], ["ln", "ln_Z_X"]]],
                    ["perp_line_plane", [["ln", "ln_X_X'"], ["pl", "day_XYZ"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_i",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "I",
                        "input_refs": {"a": "X'", "b": "Y'"},
                        "params": {},
                        "source_fact_ref": "p4",
                        "description": "Gọi I là trung điểm X'Y'.",
                    },
                    {
                        "req_id": "p_j",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "J",
                        "input_refs": {"a": "X'", "b": "Z'"},
                        "params": {},
                        "source_fact_ref": "p5",
                        "description": "Gọi J là trung điểm X'Z'.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_three_points",
                        "output_label": "pl_sec",
                        "input_refs": {"a": "Y", "b": "I", "c": "J"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Mặt phẳng (YIJ) cắt lăng trụ.",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "a"},
                ],
            },
        ),
        # 7. Cube dm unit section through midpoints M, N and top vertex G'
        _poly(
            case_id="CPPFV_IH_07_CUBE_PAR_SEC",
            family_bucket="cube_section",
            title="Hình lập phương EFGH.E'F'G'H' đơn vị dm — thiết diện qua điểm chia cạnh",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình lập phương EFGH.E'F'G'H' có cạnh bằng 6dm. Gọi M là trung điểm EF, N là trung điểm EH. Dựng thiết diện cắt hình lập phương bởi mặt phẳng (MNG') và tính diện tích thiết diện.",
            poly_config={
                "length_unit": "dm",
                "points": {
                    "E": ["0", "0", "0"],
                    "F": ["6", "0", "0"],
                    "G": ["6", "6", "0"],
                    "H": ["0", "6", "0"],
                    "E'": ["0", "0", "6"],
                    "F'": ["6", "0", "6"],
                    "G'": ["6", "6", "6"],
                    "H'": ["0", "6", "6"],
                },
                "poly_vertices": ["E", "F", "G", "H", "E'", "F'", "G'", "H'"],
                "faces": [
                    ["day_EFGH", ["E", "F", "G", "H"]],
                    ["day_E'F'G'H'", ["E'", "F'", "G'", "H'"]],
                    ["mat_EFF'E'", ["E", "F", "F'", "E'"]],
                    ["mat_FGG'F'", ["F", "G", "G'", "F'"]],
                    ["mat_GHH'G'", ["G", "H", "H'", "G'"]],
                    ["mat_HEE'H'", ["H", "E", "E'", "H'"]],
                ],
                "edges": [
                    ["E", "F"], ["F", "G"], ["G", "H"], ["H", "E"],
                    ["E'", "F'"], ["F'", "G'"], ["G'", "H'"], ["H'", "E'"],
                    ["E", "E'"], ["F", "F'"], ["G", "G'"], ["H", "H'"],
                ],
                "given_relations": [
                    ["perp_lines", [["ln", "ln_E_F"], ["ln", "ln_H_E"]]],
                    ["perp_line_plane", [["ln", "ln_E_E'"], ["pl", "day_EFGH"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_m",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "M",
                        "input_refs": {"a": "E", "b": "F"},
                        "params": {},
                        "source_fact_ref": "p4",
                        "description": "Gọi M là trung điểm EF.",
                    },
                    {
                        "req_id": "p_n",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "N",
                        "input_refs": {"a": "E", "b": "H"},
                        "params": {},
                        "source_fact_ref": "p5",
                        "description": "Gọi N là trung điểm EH.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_three_points",
                        "output_label": "pl_sec",
                        "input_refs": {"a": "M", "b": "N", "c": "G'"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Mặt phẳng (MNG') cắt hình lập phương.",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "dm"},
                ],
            },
        ),
        # 8. Square pyramid parallel section at ratio 1/4
        _poly(
            case_id="CPPFV_IH_08_PYR_RATIO_SEC",
            family_bucket="pyramid_section",
            title="Chóp K.PQRS đáy vuông — thiết diện song song đáy tại tỉ số 1/4",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp K.PQRS có đáy PQRS là hình vuông cạnh 8a, KP vuông góc với (PQRS) và KP = 12a. Trên KP lấy điểm I sao cho KI = 1/4 KP; qua I dựng mặt phẳng (β) song song với (PQRS). Tính diện tích thiết diện cắt chóp bởi (β).",
            poly_config={
                "length_unit": "a",
                "points": {
                    "P": ["0", "0", "0"],
                    "Q": ["8", "0", "0"],
                    "R": ["8", "8", "0"],
                    "S": ["0", "8", "0"],
                    "K": ["0", "0", "12"],
                },
                "poly_vertices": ["K", "P", "Q", "R", "S"],
                "faces": [
                    ["day_PQRS", ["P", "Q", "R", "S"]],
                    ["mat_KPQ", ["K", "P", "Q"]],
                    ["mat_KQR", ["K", "Q", "R"]],
                    ["mat_KRS", ["K", "R", "S"]],
                    ["mat_KSP", ["K", "S", "P"]],
                ],
                "edges": [["P", "Q"], ["Q", "R"], ["R", "S"], ["S", "P"], ["K", "P"], ["K", "Q"], ["K", "R"], ["K", "S"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_K_P"], ["pl", "day_PQRS"]]],
                    ["perp_point_plane_witness", [["pt", "K"], ["pl", "day_PQRS"], ["pt", "P"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_i",
                        "operator_id": "op.divide_segment_ratio",
                        "output_label": "I",
                        "input_refs": {"a": "K", "b": "P"},
                        "params": {"ratio": "1/4"},
                        "source_fact_ref": "p4",
                        "description": "Điểm I thuộc KP thỏa mãn KI = 1/4 KP.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_point_parallel_plane",
                        "output_label": "pl_sec",
                        "input_refs": {"point": "I", "plane": "day_PQRS"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Qua I dựng mặt phẳng (β) song song với (PQRS).",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "a"},
                ],
            },
        ),
        # 9. Skew lines multi-plan distance on rectangular pyramid
        _tfn2(
            case_id="CPPFV_IH_09_SKEW_MULTIPLAN",
            family_bucket="skew_multiplan",
            title="Chóp K.MNPQ đáy chữ nhật — hai đường chéo nhau đa phương án",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp K.MNPQ có đáy MNPQ là hình chữ nhật với MN = 3a, MQ = 4a, KM vuông góc với (MNPQ) và KM = 6a. Tính khoảng cách giữa hai đường thẳng KN và PQ.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "K.MNPQ", "quote": "Cho hình chóp K.MNPQ"}],
            premises=[
                {"kind": "rectangle", "args": {"vertices": ["M", "N", "P", "Q"]}, "quote": "đáy MNPQ là hình chữ nhật", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["K", "M"], "plane": ["M", "N", "P", "Q"]}, "quote": "KM vuông góc với (MNPQ)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "N"], "value": "3a"}, "quote": "MN = 3a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["M", "Q"], "value": "4a"}, "quote": "MQ = 4a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["K", "M"], "value": "6a"}, "quote": "KM = 6a", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line1": ["K", "N"], "line2": ["P", "Q"]}, "solid_id": "s1", "quote": "Tính khoảng cách giữa hai đường thẳng KN và PQ"}
            ],
        ),
        # 10. Multi-goal Cone: circumsphere + parallel circular section
        _curved(
            case_id="CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
            family_bucket="curved_cone_mg",
            title="Hình nón đỉnh K tâm đáy M số đo thuần — mặt cầu ngoại tiếp & thiết diện",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình nón đỉnh K, đáy tâm M bán kính 8, chiều cao 15; lấy điểm U trên đường tròn đáy và mặt phẳng (Q) vuông góc với trục tại trung điểm H của KM cắt hình nón theo đường tròn thiết diện. Tính bán kính mặt cầu ngoại tiếp và diện tích thiết diện cắt bởi (Q).",
            curved_config={
                "solid_kind": "cone",
                "length_unit": "1",
                "center_label": "M",
                "top_label": "K",
                "radius": "8",
                "points": {
                    "K": ["0", "0", "15"],
                    "M": ["0", "0", "0"],
                    "U": ["8", "0", "0"],
                    "H": ["0", "0", "15/2"],
                    "E": ["4", "0", "15/2"],
                    "F": ["0", "4", "15/2"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_Q": {"three_points": ["H", "E", "F"]},
                },
                "lines": {"ln_KM": ["M", "K"], "ln_KU": ["K", "U"]},
                "segments": {"seg_KM": ["M", "K"]},
                "given_relations": [
                    ["point_on_plane", [["pt", "M"], ["pl", "pl_base"]]],
                    ["point_on_plane", [["pt", "U"], ["pl", "pl_base"]]],
                    ["perp_line_plane", [["ln", "ln_KM"], ["pl", "pl_base"]]],
                    ["parallel_plane_plane", [["pl", "pl_Q"], ["pl", "pl_base"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_circumscribed_sphere_radius", "operands": {"curved_solid": "csolid_main", "solid_ref": "K.M", "center_label": "I"}, "length_unit": "1"},
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "length_unit": "1"},
                ],
            },
        ),
        # 11. 3-Goal Cylinder (parallel section + distance + lateral area, unit cm)
        _curved(
            case_id="CPPFV_IH_11_CYL_3GOAL",
            family_bucket="curved_cylinder_3goal",
            title="Hình trụ trục HH' đơn vị cm — đa mục tiêu 3 ý",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình trụ trục HH' có bán kính đáy 13cm và chiều cao 10cm. Mặt phẳng (PQR) song song với trục HH' cắt đáy dưới theo dây cung PQ cách H một khoảng 5cm (P, Q thuộc đáy tâm H, R thuộc đáy tâm H'). Tính diện tích thiết diện, khoảng cách từ H tới (PQR) và diện tích xung quanh hình trụ.",
            curved_config={
                "solid_kind": "cylinder",
                "length_unit": "cm",
                "center_label": "H",
                "top_label": "Hp",
                "radius": "13",
                "points": {
                    "H": ["0", "0", "0"],
                    "Hp": ["0", "0", "10"],
                    "P": ["5", "-12", "0"],
                    "Q": ["5", "12", "0"],
                    "R": ["5", "12", "10"],
                },
                "planes": {
                    "pl_base": {"three_points": ["H", "P", "Q"]},
                    "pl_sec": {"three_points": ["P", "Q", "R"]},
                },
                "lines": {"ln_HHp": ["H", "Hp"]},
                "segments": {"seg_HHp": ["H", "Hp"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_HHp"], ["pl", "pl_base"]]],
                    ["parallel_line_plane", [["ln", "ln_HHp"], ["pl", "pl_sec"]]],
                    ["point_on_plane", [["pt", "P"], ["pl", "pl_sec"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_sec"}, "length_unit": "cm"},
                    {"goal_kind": "distance_point_plane", "operands": {"point": "H", "plane": ["P", "Q", "R"]}, "length_unit": "cm"},
                    {"goal_kind": "curved_solid_lateral_area", "operands": {"curved_solid": "csolid_main"}, "length_unit": "cm"},
                ],
            },
        ),
        # 12. Multi-goal Sphere-Plane (section area + center-to-plane distance)
        _sphere(
            case_id="CPPFV_IH_12_SPHERE_MG",
            family_bucket="curved_sphere_mg",
            title="Mặt cầu tâm K bán kính 17a cắt mặt phẳng cách 8a — đa mục tiêu",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho mặt cầu (S) tâm K bán kính R = 17a. Mặt phẳng (Q) cách tâm K một khoảng bằng 8a cắt mặt cầu theo đường tròn giao tuyến. Tính khoảng cách từ K đến (Q) và diện tích đường tròn giao tuyến.",
            sphere_config={
                "length_unit": "a",
                "center_label": "K",
                "radius": "17",
                "points": {"K": ["0", "0", "0"]},
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_Q": {"point": ["0", "0", "8"], "normal": ["0", "0", "1"]},
                },
                "goals": [
                    {"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_main", "plane": "pl_Q", "section_id": "td", "section_kind": "at_distance_from_center"}, "length_unit": "a"},
                    {"goal_kind": "distance_point_plane", "operands": {"point": "K", "plane": "pl_Q"}, "length_unit": "a"},
                ],
            },
        ),
        # 13. 3-Goal Pyramid (dpp + dihedral + circumsphere)
        _poly(
            case_id="CPPFV_IH_13_PYR_3GOAL_FULL",
            family_bucket="multi_goal_3",
            title="Tứ diện K.EFG vuông tại F — 3 mục tiêu khoảng cách, nhị diện & mặt cầu",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho tứ diện K.EFG có đáy EFG vuông tại F với EF = 6a, FG = 8a, KE vuông góc với (EFG) và KE = 10a. Tính khoảng cách từ E đến (KFG), góc giữa hai mặt phẳng (KFG) và (EFG), và bán kính mặt cầu ngoại tiếp K.EFG.",
            poly_config={
                "length_unit": "a",
                "points": {
                    "E": ["0", "0", "0"],
                    "F": ["6", "0", "0"],
                    "G": ["6", "8", "0"],
                    "K": ["0", "0", "10"],
                },
                "poly_vertices": ["K", "E", "F", "G"],
                "faces": [
                    ["day_EFG", ["E", "F", "G"]],
                    ["mat_KEF", ["K", "E", "F"]],
                    ["mat_KFG", ["K", "F", "G"]],
                    ["mat_KGE", ["K", "G", "E"]],
                ],
                "edges": [["E", "F"], ["F", "G"], ["G", "E"], ["K", "E"], ["K", "F"], ["K", "G"]],
                "given_relations": [
                    ["perp_lines", [["ln", "ln_E_F"], ["ln", "ln_F_G"]]],
                    ["perp_line_plane", [["ln", "ln_K_E"], ["pl", "day_EFG"]]],
                    ["perp_point_plane_witness", [["pt", "K"], ["pl", "day_EFG"], ["pt", "E"]]],
                ],
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "K.EFG", "base": ["E", "F", "G"]}, "length_unit": "a"},
                ],
            },
        ),
        # 14. 3-Goal Cuboid (volume + space diagonal + angle line-plane, unit m)
        _poly(
            case_id="CPPFV_IH_14_CUBOID_3GOAL",
            family_bucket="cuboid_3goal",
            title="Hình hộp chữ nhật MNPQ.M'N'P'Q' đơn vị m — 3 mục tiêu",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình hộp chữ nhật MNPQ.M'N'P'Q' có MN = 6m, MQ = 8m, MM' = 24m. Tính độ dài đường chéo MP', góc giữa MP' và đáy (MNPQ), và thể tích khối hộp chữ nhật.",
            poly_config={
                "length_unit": "m",
                "points": {
                    "M": ["0", "0", "0"],
                    "N": ["6", "0", "0"],
                    "P": ["6", "8", "0"],
                    "Q": ["0", "8", "0"],
                    "M'": ["0", "0", "24"],
                    "N'": ["6", "0", "24"],
                    "P'": ["6", "8", "24"],
                    "Q'": ["0", "8", "24"],
                },
                "poly_vertices": ["M", "N", "P", "Q", "M'", "N'", "P'", "Q'"],
                "faces": [
                    ["day_MNPQ", ["M", "N", "P", "Q"]],
                    ["day_M'N'P'Q'", ["M'", "N'", "P'", "Q'"]],
                    ["mat_MNN'M'", ["M", "N", "N'", "M'"]],
                    ["mat_NPP'N'", ["N", "P", "P'", "N'"]],
                    ["mat_PQQ'P'", ["P", "Q", "Q'", "P'"]],
                    ["mat_QMM'Q'", ["Q", "M", "M'", "Q'"]],
                ],
                "edges": [
                    ["M", "N"], ["N", "P"], ["P", "Q"], ["Q", "M"],
                    ["M'", "N'"], ["N'", "P'"], ["P'", "Q'"], ["Q'", "M'"],
                    ["M", "M'"], ["N", "N'"], ["P", "P'"], ["Q", "Q'"],
                ],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_M_M'"], ["pl", "day_MNPQ"]]],
                    ["perp_lines", [["ln", "ln_M_N"], ["ln", "ln_Q_M"]]],
                ],
                "goals": [
                    {"goal_kind": "segment_length", "operands": {"a": "M", "b": "P'"}, "length_unit": "m"},
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["M", "P'"], "plane": ["M", "N", "P", "Q"]}, "length_unit": "m"},
                    {"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P", "Q"], "top_vertices": ["M'", "N'", "P'", "Q'"]}, "length_unit": "m"},
                ],
            },
        ),
        # 15. Multi-goal Section + Distance reusing cutting plane (tests auxiliary reappear_steps!)
        _poly(
            case_id="CPPFV_IH_15_SHARED_AUX_REUSE",
            family_bucket="auxiliary_reuse",
            title="Chóp T.ABCD đáy vuông — mặt cắt (α) hoàn thành thiết diện rồi dùng lại cho khoảng cách",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp T.ABCD có đáy ABCD là hình vuông cạnh 4a, TA vuông góc với (ABCD) và TA = 8a. Gọi M là trung điểm TA; qua M dựng mặt phẳng (α) song song với (ABCD). Tính diện tích thiết diện cắt chóp bởi (α) và khoảng cách từ A đến (α).",
            poly_config={
                "length_unit": "a",
                "points": {
                    "A": ["0", "0", "0"],
                    "B": ["4", "0", "0"],
                    "C": ["4", "4", "0"],
                    "D": ["0", "4", "0"],
                    "T": ["0", "0", "8"],
                },
                "poly_vertices": ["T", "A", "B", "C", "D"],
                "faces": [
                    ["day_ABCD", ["A", "B", "C", "D"]],
                    ["mat_TAB", ["T", "A", "B"]],
                    ["mat_TBC", ["T", "B", "C"]],
                    ["mat_TCD", ["T", "C", "D"]],
                    ["mat_TDA", ["T", "D", "A"]],
                ],
                "edges": [["A", "B"], ["B", "C"], ["C", "D"], ["D", "A"], ["T", "A"], ["T", "B"], ["T", "C"], ["T", "D"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_T_A"], ["pl", "day_ABCD"]]],
                    ["perp_point_plane_witness", [["pt", "T"], ["pl", "day_ABCD"], ["pt", "A"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_m",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "M",
                        "input_refs": {"a": "T", "b": "A"},
                        "params": {},
                        "source_fact_ref": "p4",
                        "description": "Gọi M là trung điểm TA.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_point_parallel_plane",
                        "output_label": "pl_sec",
                        "input_refs": {"point": "M", "plane": "day_ABCD"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Qua M dựng mặt phẳng (α) song song với (ABCD).",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "a"},
                    {"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": "pl_sec"}, "length_unit": "a"},
                ],
            },
        ),
        # 16. Obtuse dihedral linear angle (rhombus base 120 deg -> dot(AB, AD) < 0!)
        _poly(
            case_id="CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
            family_bucket="obtuse_dihedral",
            title="Chóp S.ABCD đáy thoi góc A = 120° — phân biệt góc phẳng nhị diện tù với góc hai mặt phẳng",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình thoi cạnh 4a, góc BAD bằng 120°, SA vuông góc với (ABCD) và SA = 5a. Tính góc giữa hai mặt phẳng (SAB) và (SAD).",
            poly_config={
                "length_unit": "a",
                "chart_metric": [["16", "-8", "0"], ["-8", "16", "0"], ["0", "0", "25"]],
                "points": {
                    "A": ["0", "0", "0"],
                    "B": ["1", "0", "0"],
                    "C": ["1", "1", "0"],
                    "D": ["0", "1", "0"],
                    "S": ["0", "0", "1"],
                },
                "poly_vertices": ["S", "A", "B", "C", "D"],
                "faces": [
                    ["day_ABCD", ["A", "B", "C", "D"]],
                    ["mat_SAB", ["S", "A", "B"]],
                    ["mat_SBC", ["S", "B", "C"]],
                    ["mat_SCD", ["S", "C", "D"]],
                    ["mat_SDA", ["S", "D", "A"]],
                ],
                "edges": [["A", "B"], ["B", "C"], ["C", "D"], ["D", "A"], ["S", "A"], ["S", "B"], ["S", "C"], ["S", "D"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_S_A"], ["pl", "day_ABCD"]]],
                    ["perp_point_plane_witness", [["pt", "S"], ["pl", "day_ABCD"], ["pt", "A"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "A", "B"], "plane2": ["S", "D", "A"]}, "length_unit": "a"},
                ],
            },
        ),
        # 17. Multi-goal Cone similar subsolid ratio & residual volume (unit a)
        _curved(
            case_id="CPPFV_IH_17_CONE_SIMILAR_MG",
            family_bucket="curved_cone_similar",
            title="Hình nón đồng dạng cắt song song đáy tỉ số 1/3 — tỉ số thể tích & phần còn lại",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình nón đỉnh S, tâm đáy O bán kính 6a, chiều cao 9a. Mặt phẳng (P) song song với đáy qua điểm M thuộc trục SO thỏa mãn SM = 1/3 SO cắt hình nón theo đường tròn thiết diện. Tính tỉ số thể tích khối nón nhỏ và phần thể tích còn lại.",
            curved_config={
                "solid_kind": "cone",
                "length_unit": "a",
                "center_label": "O",
                "top_label": "S",
                "radius": "6",
                "points": {
                    "S": ["0", "0", "9"],
                    "O": ["0", "0", "0"],
                    "M": ["0", "0", "6"],
                    "A": ["2", "0", "6"],
                    "B": ["0", "2", "6"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_P": {"three_points": ["M", "A", "B"]},
                },
                "lines": {"ln_SO": ["O", "S"]},
                "segments": {"seg_SO": ["O", "S"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_SO"], ["pl", "pl_base"]]],
                    ["parallel_plane_plane", [["pl", "pl_P"], ["pl", "pl_base"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_P", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "length_unit": "a"},
                    {"goal_kind": "curved_volume_ratio", "operands": {"curved_solid": "csolid_main", "plane": "pl_P", "section_id": "td", "derived_id": "kn", "numerator_role": "sub"}, "length_unit": "a"},
                    {"goal_kind": "curved_residual_volume", "operands": {"curved_solid": "csolid_main", "plane": "pl_P", "section_id": "td", "derived_id": "kn"}, "length_unit": "a"},
                ],
            },
        ),
        # 18. Negative case: degenerate collinear plane defining points (geometric fail-closed)
        _poly(
            case_id="CPPFV_IH_18_NEG_COLLINEAR",
            family_bucket="fail_closed_negative",
            title="Biên âm: ba điểm thẳng hàng không xác định được mặt phẳng cắt",
            expected_outcome="FAIL_CLOSED_REFUSED",
            problem_text="Cho hình lập phương ABCD.A'B'C'D' có cạnh 4a. Gọi M là trung điểm AB. Dựng thiết diện của hình lập phương cắt bởi mặt phẳng (AMB).",
            poly_config={
                "length_unit": "a",
                "points": {
                    "A": ["0", "0", "0"],
                    "B": ["4", "0", "0"],
                    "C": ["4", "4", "0"],
                    "D": ["0", "4", "0"],
                    "A'": ["0", "0", "4"],
                    "B'": ["4", "0", "4"],
                    "C'": ["4", "4", "4"],
                    "D'": ["0", "4", "4"],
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
                    ["perp_lines", [["ln", "ln_A_B"], ["ln", "ln_D_A"]]],
                    ["perp_line_plane", [["ln", "ln_A_A'"], ["pl", "day_ABCD"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_m",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "M",
                        "input_refs": {"a": "A", "b": "B"},
                        "params": {},
                        "source_fact_ref": "p4",
                        "description": "Gọi M là trung điểm AB.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_three_points",
                        "output_label": "pl_sec",
                        "input_refs": {"a": "A", "b": "M", "c": "B"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Mặt phẳng (AMB) đi qua ba điểm thẳng hàng.",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "a"},
                ],
            },
        ),
        # 19. Negative case: sphere disjoint cutting plane d > R
        _sphere(
            case_id="CPPFV_IH_19_NEG_NONCUTTING_SPHERE",
            family_bucket="fail_closed_negative",
            title="Biên âm: mặt phẳng cách tâm K khoảng 9 > R = 7 không cắt mặt cầu",
            expected_outcome="FAIL_CLOSED_REFUSED",
            problem_text="Cho mặt cầu (S) tâm K bán kính R = 7. Mặt phẳng (P) cách tâm K một khoảng bằng 9 cắt mặt cầu theo đường tròn. Tính diện tích thiết diện.",
            sphere_config={
                "length_unit": "1",
                "center_label": "K",
                "radius": "7",
                "points": {"K": ["0", "0", "0"]},
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_P": {"point": ["0", "0", "9"], "normal": ["0", "0", "1"]},
                },
                "goals": [
                    {"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_main", "plane": "pl_P", "section_id": "td", "section_kind": "at_distance_from_center"}, "length_unit": "1"},
                ],
            },
        ),
        # 20. Negative case: missing/underdetermined dimension in typed-fact-next/2 bridge
        _tfn2(
            case_id="CPPFV_IH_20_NEG_UNDERDETERMINED",
            family_bucket="fail_closed_negative",
            title="Biên âm: thiếu độ dài cạnh đáy làm khối chóp không xác định",
            expected_outcome="FAIL_CLOSED_REFUSED",
            problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông, SA vuông góc với (ABCD) và SA = 5a. Tính thể tích khối chóp S.ABCD.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "đáy ABCD là hình vuông", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "5a"}, "quote": "SA = 5a", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp S.ABCD"}
            ],
        ),
    ]


def _audit_existing_envelopes() -> dict[str, Any]:
    """Audit BEFORE issues from existing GCRPQ envelopes (without running on new holdout!)."""
    out: dict[str, Any] = {}
    for label, fname in (
        ("regression_33", "regression_33_envelopes.json"),
        ("diagnostic_old_blind_14", "blind_envelopes.json"),
    ):
        p = H.GCRPQ_WORK_ROOT / "envelopes" / fname
        d = json.loads(p.read_text(encoding="utf-8"))
        cases = d.get("cases") or []
        trailing_obs = []
        dup_sub = []
        filler_sub = []
        dihedral_superseded_visible = []
        section_plane_unretired = []
        circumsphere_helper_unretired = []
        for c in cases:
            cid = (c.get("gcrpq_meta") or {}).get("case_id") or (c.get("ucp_meta") or {}).get("case_id") or c.get("simulation_id")
            sc = c.get("scene3d") or {}
            steps = (sc.get("formation") or {}).get("steps") or []
            objs = sc.get("objects") or []
            if len(steps) >= 2 and steps[-1].get("presentation_role") == "OBSERVATION" and steps[-1].get("semantic_kind") == "FINAL_RESULT":
                trailing_obs.append({"case_id": cid, "readout_ids": steps[-1].get("readout_ids"), "text": steps[-1].get("learner_text")})
            for i, st in enumerate(steps):
                lt = str(st.get("learner_text") or "")
                sub = str(st.get("pedagogical_subtitle") or "")
                if sub and ("phục vụ bước dựng tiếp theo" in sub or "phục vụ các bước dựng tiếp theo" in sub or "làm điểm tựa cho phép dựng" in sub):
                    filler_sub.append({"case_id": cid, "step": i, "sub": sub})
                if sub and lt and sub.rstrip(".") == lt.rstrip("."):
                    dup_sub.append({"case_id": cid, "step": i})
            for o in objs:
                oid = o.get("id")
                lc = o.get("visibility_lifecycle") or {}
                if oid in ("pl_dihedral", "ray_p1", "ray_p2") and lc.get("hide_after_step") is not None and lc.get("hide_after_step") >= 0:
                    dihedral_superseded_visible.append({"case_id": cid, "id": oid, "hide_after_step": lc.get("hide_after_step")})
                if o.get("visual_role") == "cutting_plane" and any(s.get("type") == "section" for s in objs) and lc.get("hide_after_step") is None:
                    section_plane_unretired.append({"case_id": cid, "id": oid})
                if o.get("producer") in ("op.line_perp_plane_through_point", "op.plane_through_point_perp_line", "cone_circumsphere_bisector_witness") and lc.get("hide_after_step") is None:
                    circumsphere_helper_unretired.append({"case_id": cid, "id": oid})
        out[label] = {
            "count": len(cases),
            "trailing_observation_steps": trailing_obs,
            "filler_subtitles": filler_sub,
            "duplicate_subtitles": dup_sub,
            "dihedral_superseded_helpers_active_at_creation": dihedral_superseded_visible,
            "unretired_cutting_planes_after_poly_close": section_plane_unretired,
            "unretired_circumsphere_helpers": circumsphere_helper_unretired,
        }
    return out


def main() -> int:
    dirs = H.make_run_dirs()
    H.CPPFV_WORK_ROOT.mkdir(parents=True, exist_ok=True)
    head_sha = H.run_git(H.REPO_ROOT, "rev-parse", "HEAD").strip()
    branch = H.run_git(H.REPO_ROOT, "rev-parse", "--abbrev-ref", "HEAD").strip()
    dirty_lines = [ln for ln in H.run_git(H.REPO_ROOT, "status", "--short").splitlines() if ln.strip() and H.RUN_ID not in ln]
    dirty = bool(dirty_lines)
    main_head = H.run_git(H.MAIN_ROOT, "rev-parse", "HEAD").strip() if H.MAIN_ROOT.exists() else "MISSING"
    cpseq_tree = H.run_git(H.REPO_ROOT, "rev-parse", f"{H.CPSEQ_EVAL_COMMIT}:backend/app/simulation/construction").strip()
    assert head_sha == H.BASELINE_COMMIT, f"Unexpected HEAD {head_sha}"

    cand_arts = sorted((H.BACKEND_DIR / "app/simulation/construction/policy_artifacts").glob("*rel98*.json"))
    assert cand_arts, "Rel98 artifact missing"
    art_bytes = cand_arts[0].read_bytes()
    art_sha = hashlib.sha256(art_bytes).hexdigest()
    art_json = json.loads(art_bytes.decode("utf-8"))
    weights_sha = str(art_json.get("weights_sha256") or "")
    assert art_sha == H.REL98_SHA256
    assert weights_sha == H.REL98_WEIGHTS_SHA256
    assert P.operator_contract_hash_v2() == H.OPERATOR_CONTRACT_HASH_V2
    assert str(CACHE_VERSION) == "166"
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert STUDENT_TRAINING_ALLOWED is False
    assert sorted(AUTHORIZED_TRAINING_ROLES) == ["admin", "teacher"]

    d_free = H.free_disk_gib(Path("D:/"))
    assert d_free >= 10.0, f"D: free space {d_free} GiB < 10 GiB"

    # Build & hash-lock 20 brand-new internal holdout cases BEFORE any product code edit
    h69 = H.G.holdout69_fingerprints()
    gcrpq_fp = H.gcrpq_blind_fingerprints()
    ih_cases = build_internal_holdout_20()
    assert len(ih_cases) == 20
    for c in ih_cases:
        cid = c["case_id"]
        tsha = H.text_sha256(c["problem_text"])
        assert cid not in h69["case_ids"] and tsha not in h69["text_sha256"], f"Holdout69 collision: {cid}"
        assert cid not in gcrpq_fp["case_ids"] and tsha not in gcrpq_fp["text_sha256"], f"GCRPQ blind collision: {cid}"

    ih_payload = {
        "schema_version": "cppfv-internal-holdout/1",
        "evaluation_scope": "INTERNAL_HOLDOUT",
        "note": "Same-session authored internal holdout locked before product code changes; NOT claimed as external independent validation.",
        "frozen_before_code_edits": True,
        "count": len(ih_cases),
        "cases": ih_cases,
    }
    ih_path = dirs["preregistered"] / "internal_holdout_set.json"
    H.write_json_clean(ih_path, ih_payload)
    ih_sha = H.sha256_file(ih_path)

    # Declarative materialization-only check (DO NOT invoke planner/presentation!)
    mat_rows = []
    for sp in ih_cases:
        cid, fr, gs, info = H.materialize_case(sp)
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if sp["expected_outcome"] == "GOAL_VERIFIED":
            assert info["bridge_accepted"] and fr is not None and fr_err is None and len(gs) >= 1, (
                f"Positive holdout case {cid} failed schema materialization: info={info}, fr_err={fr_err}"
            )
        elif cid in ("CPPFV_IH_18_NEG_COLLINEAR", "CPPFV_IH_19_NEG_NONCUTTING_SPHERE"):
            assert info["bridge_accepted"] and fr is not None and fr_err is None and len(gs) >= 1, (
                f"Geometric negative case {cid} failed materialization: info={info}, fr_err={fr_err}"
            )
        else:
            assert fr_err == "MISSING_PRECONDITION", f"Underdetermined case {cid} got {fr_err!r}"
        mat_rows.append({
            "case_id": cid,
            "family_bucket": sp["family_bucket"],
            "expected_outcome": sp["expected_outcome"],
            "spec_kind": sp["spec_kind"],
            "bridge_status": info["bridge_status"],
            "bridge_code": info["bridge_code"],
            "frame_error": fr_err,
            "goal_count": len(gs),
        })

    manifest = {
        "schema_version": "cppfv-holdout-manifest/1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": head_sha,
        "evaluation_scope": "INTERNAL_HOLDOUT",
        "honesty_disclosure": "Prepared in-campaign before code edits; verified disjoint from holdout69 & GCRPQ blind; reported strictly as internal holdout.",
        "internal_holdout_file": "preregistered/internal_holdout_set.json",
        "internal_holdout_sha256": ih_sha,
        "case_count": len(ih_cases),
        "positive_expected_count": sum(1 for c in ih_cases if c["expected_outcome"] == "GOAL_VERIFIED"),
        "negative_expected_count": sum(1 for c in ih_cases if c["expected_outcome"] != "GOAL_VERIFIED"),
        "materialization_only_summary": mat_rows,
    }
    H.write_json_clean(dirs["preregistered"] / "holdout_manifest.json", manifest)

    before_audit = _audit_existing_envelopes()
    H.write_json_clean(H.CPPFV_WORK_ROOT / "before_baseline_audit.json", before_audit)

    preflight = {
        "schema_version": "cppfv-preflight/1",
        "run_id": H.RUN_ID,
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "worktree": "<WT01>",
        "branch": branch,
        "head_commit": head_sha,
        "main_head": main_head,
        "cpseq_commit": H.CPSEQ_EVAL_COMMIT,
        "cpseq_app_tree": cpseq_tree,
        "dirty_at_start": dirty,
        "drive_d_free_gib": d_free,
        "frozen_invariants": {
            "rel98_sha256": art_sha,
            "rel98_weights_sha256": weights_sha,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "cache_version": str(CACHE_VERSION),
            "default_search_engine": P.DEFAULT_SEARCH_ENGINE,
            "default_model2_policy_profile": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "axo_vacl_mode": "off",
            "authorized_training_roles": sorted(AUTHORIZED_TRAINING_ROLES),
            "student_training_allowed": STUDENT_TRAINING_ALLOWED,
            "base_operator_count": len(OP.OPERATOR_SPECS),
            "total_operator_count": len(OP.ALL_OPERATOR_SPECS),
        },
        "internal_holdout_sha256": ih_sha,
        "before_audit_summary": {
            k: {sk: (len(sv) if isinstance(sv, list) else sv) for sk, sv in v.items()}
            for k, v in before_audit.items()
        },
    }
    H.write_json_clean(H.CPPFV_WORK_ROOT / "preflight_receipt.json", preflight)
    print("CPPFV_CYCLE0_OK", json.dumps(preflight["before_audit_summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
