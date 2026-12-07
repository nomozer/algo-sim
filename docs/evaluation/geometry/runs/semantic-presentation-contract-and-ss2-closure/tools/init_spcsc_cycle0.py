# -*- coding: utf-8 -*-
"""Phase 0: Lock brand-new 16-case SPCSC Internal Qualification Set & Protocol BEFORE any product edits."""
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

SPCSC_RUN_DIR = Path(__file__).resolve().parent.parent
SPCSC_WORK_ROOT = H.STORAGE_ROOT / "research" / "SS2" / "spcsc-working"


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


def build_spcsc_qualification_16() -> list[dict[str, Any]]:
    """16 brand-new internal qualification cases (14 solvable + 2 fail-closed negative), disjoint from all prior pools."""
    return [
        # 1. Cone parallel section: center I vs boundary points E, F, ratio 1/3, unit cm, multi-goal similar volume ratio
        _curved(
            case_id="SPCSC_IQ_01_CONE_PAR_SEC_CM",
            family_bucket="curved_cone_parallel_section",
            title="Hình nón đỉnh V, tâm đáy T bán kính 9cm — thiết diện song song đáy tâm I qua E, F",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình nón đỉnh V, tâm đáy T bán kính 9cm, chiều cao 12cm. Mặt phẳng (R) song song với đáy qua điểm I thuộc trục VT thỏa mãn VI = 1/3 VT cắt hình nón theo đường tròn thiết diện. Tính diện tích thiết diện và tỉ số thể tích khối nón nhỏ với phần còn lại.",
            curved_config={
                "solid_kind": "cone",
                "length_unit": "cm",
                "center_label": "T",
                "top_label": "V",
                "radius": "9",
                "points": {
                    "V": ["0", "0", "12"],
                    "T": ["0", "0", "0"],
                    "I": ["0", "0", "8"],
                    "E": ["3", "0", "8"],
                    "F": ["0", "3", "8"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_R": {"three_points": ["I", "E", "F"]},
                },
                "lines": {"ln_VT": ["T", "V"]},
                "segments": {"seg_VT": ["T", "V"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_VT"], ["pl", "pl_base"]]],
                    ["parallel_plane_plane", [["pl", "pl_R"], ["pl", "pl_base"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_R", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "length_unit": "cm"},
                    {"goal_kind": "curved_volume_ratio", "operands": {"curved_solid": "csolid_main", "plane": "pl_R", "section_id": "td", "derived_id": "kn", "numerator_role": "sub"}, "length_unit": "cm"},
                    {"goal_kind": "curved_residual_volume", "operands": {"curved_solid": "csolid_main", "plane": "pl_R", "section_id": "td", "derived_id": "kn"}, "length_unit": "cm"},
                ],
            },
        ),
        # 2. Cone parallel section: unit a, midpoint ratio 1/2 with base generators, plane (γ)
        _curved(
            case_id="SPCSC_IQ_02_CONE_SEC_GAMMA_A",
            family_bucket="curved_cone_parallel_section",
            title="Hình nón đỉnh K, tâm đáy H — mặt phẳng (γ) qua trung điểm trục và hai đường sinh",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình nón đỉnh K, tâm đáy H bán kính 8a, chiều cao 10a; lấy A, B trên đường tròn đáy. Mặt phẳng (γ) song song đáy đi qua trung điểm M của trục KH cắt hình nón theo đường tròn thiết diện. Tính bán kính thiết diện cắt bởi (γ).",
            curved_config={
                "solid_kind": "cone",
                "length_unit": "a",
                "center_label": "H",
                "top_label": "K",
                "radius": "8",
                "points": {
                    "K": ["0", "0", "10"],
                    "H": ["0", "0", "0"],
                    "A": ["8", "0", "0"],
                    "B": ["0", "8", "0"],
                    "M": ["0", "0", "5"],
                    "E": ["4", "0", "5"],
                    "F": ["0", "4", "5"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_gamma": {"three_points": ["M", "E", "F"]},
                },
                "lines": {"ln_KH": ["H", "K"]},
                "segments": {"seg_KH": ["H", "K"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_KH"], ["pl", "pl_base"]]],
                    ["parallel_plane_plane", [["pl", "pl_gamma"], ["pl", "pl_base"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_section_radius", "operands": {"curved_solid": "csolid_main", "plane": "pl_gamma", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "length_unit": "a"},
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_gamma", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "length_unit": "a"},
                ],
            },
        ),
        # 3. Pyramid parallel section with explicit source plane symbol (γ) and ratio 2/5
        _poly(
            case_id="SPCSC_IQ_03_PYR_SEC_GAMMA_SYMBOL",
            family_bucket="pyramid_parallel_section_symbol",
            title="Chóp T.EFGH đáy vuông — thiết diện song song đáy bởi mặt phẳng (γ) tỉ số 2/5",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp T.EFGH có đáy EFGH là hình vuông cạnh 10a, TE vuông góc với (EFGH) và TE = 15a. Trên cạnh TE lấy điểm M sao cho TM = 2/5 TE; qua M dựng mặt phẳng (γ) song song với (EFGH). Tính diện tích thiết diện cắt chóp bởi (γ).",
            poly_config={
                "length_unit": "a",
                "points": {
                    "E": ["0", "0", "0"],
                    "F": ["10", "0", "0"],
                    "G": ["10", "10", "0"],
                    "H": ["0", "10", "0"],
                    "T": ["0", "0", "15"],
                },
                "poly_vertices": ["T", "E", "F", "G", "H"],
                "faces": [
                    ["day_EFGH", ["E", "F", "G", "H"]],
                    ["mat_TEF", ["T", "E", "F"]],
                    ["mat_TFG", ["T", "F", "G"]],
                    ["mat_TGH", ["T", "G", "H"]],
                    ["mat_THE", ["T", "H", "E"]],
                ],
                "edges": [["E", "F"], ["F", "G"], ["G", "H"], ["H", "E"], ["T", "E"], ["T", "F"], ["T", "G"], ["T", "H"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_T_E"], ["pl", "day_EFGH"]]],
                    ["perp_point_plane_witness", [["pt", "T"], ["pl", "day_EFGH"], ["pt", "E"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_m",
                        "operator_id": "op.divide_segment_ratio",
                        "output_label": "M",
                        "input_refs": {"a": "T", "b": "E"},
                        "params": {"ratio": "2/5"},
                        "source_fact_ref": "p4",
                        "description": "Lấy M thuộc cạnh TE thỏa mãn TM = 2/5 TE.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_point_parallel_plane",
                        "output_label": "pl_sec",
                        "input_refs": {"point": "M", "plane": "day_EFGH"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Qua M dựng mặt phẳng (γ) song song với (EFGH).",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "a"},
                ],
            },
        ),
        # 4. Rhombus-base pyramid obtuse vertex 120 deg -> angle between two planes (acute 60 deg)
        _poly(
            case_id="SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES",
            family_bucket="obtuse_angle_plane_plane",
            title="Chóp K.MNPQ đáy thoi góc NMQ = 120° — góc giữa hai mặt phẳng (KMN) và (KQM)",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp K.MNPQ có đáy MNPQ là hình thoi cạnh 6m, góc NMQ bằng 120°, KM vuông góc với (MNPQ) và KM = 8m. Tính góc giữa hai mặt phẳng (KMN) và (KQM).",
            poly_config={
                "length_unit": "m",
                "chart_metric": [["36", "-18", "0"], ["-18", "36", "0"], ["0", "0", "64"]],
                "points": {
                    "M": ["0", "0", "0"],
                    "N": ["1", "0", "0"],
                    "P": ["1", "1", "0"],
                    "Q": ["0", "1", "0"],
                    "K": ["0", "0", "1"],
                },
                "poly_vertices": ["K", "M", "N", "P", "Q"],
                "faces": [
                    ["day_MNPQ", ["M", "N", "P", "Q"]],
                    ["mat_KMN", ["K", "M", "N"]],
                    ["mat_KNP", ["K", "N", "P"]],
                    ["mat_KPQ", ["K", "P", "Q"]],
                    ["mat_KQM", ["K", "Q", "M"]],
                ],
                "edges": [["M", "N"], ["N", "P"], ["P", "Q"], ["Q", "M"], ["K", "M"], ["K", "N"], ["K", "P"], ["K", "Q"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_K_M"], ["pl", "day_MNPQ"]]],
                    ["perp_point_plane_witness", [["pt", "K"], ["pl", "day_MNPQ"], ["pt", "M"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "M", "N"], "plane2": ["K", "Q", "M"]}, "length_unit": "m"},
                ],
            },
        ),
        # 5. Obtuse dihedral_angle (distinguish true dihedral 120 deg vs plane-plane 60 deg!)
        _poly(
            case_id="SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL",
            family_bucket="true_dihedral_obtuse",
            title="Tứ diện P.EUV có góc EUV = 120° — góc nhị diện [E, PU, V] bằng 120°",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp P.EUV có EU = UV = 4dm, góc EUV bằng 120°, PU vuông góc với (EUV) và PU = 7dm. Tính số đo góc nhị diện [E, PU, V].",
            poly_config={
                "length_unit": "dm",
                "chart_metric": [["16", "-8", "0"], ["-8", "16", "0"], ["0", "0", "49"]],
                "points": {
                    "U": ["0", "0", "0"],
                    "E": ["1", "0", "0"],
                    "V": ["0", "1", "0"],
                    "P": ["0", "0", "1"],
                },
                "poly_vertices": ["P", "U", "E", "V"],
                "faces": [
                    ["day_UEV", ["U", "E", "V"]],
                    ["mat_PUE", ["P", "U", "E"]],
                    ["mat_PEV", ["P", "E", "V"]],
                    ["mat_PVU", ["P", "V", "U"]],
                ],
                "edges": [["U", "E"], ["E", "V"], ["V", "U"], ["P", "U"], ["P", "E"], ["P", "V"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_P_U"], ["pl", "day_UEV"]]],
                    ["perp_point_plane_witness", [["pt", "P"], ["pl", "day_UEV"], ["pt", "U"]]],
                ],
                "goals": [
                    {"goal_kind": "dihedral_angle", "operands": {"plane1": ["P", "U", "E"], "plane2": ["P", "V", "U"], "edge": ["P", "U"]}, "length_unit": "dm"},
                ],
            },
        ),
        # 6. Right triangular prism non-reused edge interior foot dihedral angle
        _poly(
            case_id="SPCSC_IQ_06_PRISM_DIHEDRAL_INTERIOR",
            family_bucket="prism_dihedral_interior",
            title="Lăng trụ tam giác đều EFG.E'F'G' cạnh 6, cao 9 — nhị diện chân nội tại",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho lăng trụ tam giác đều EFG.E'F'G' có cạnh đáy bằng 6 và cạnh bên bằng 9. Tính góc giữa mặt phẳng (E'FG) và mặt phẳng (EFG).",
            poly_config={
                "length_unit": "1",
                "chart_metric": [["36", "18", "0"], ["18", "36", "0"], ["0", "0", "81"]],
                "points": {
                    "E": ["0", "0", "0"],
                    "F": ["1", "0", "0"],
                    "G": ["0", "1", "0"],
                    "E'": ["0", "0", "1"],
                    "F'": ["1", "0", "1"],
                    "G'": ["0", "1", "1"],
                },
                "poly_vertices": ["E", "F", "G", "E'", "F'", "G'"],
                "faces": [
                    ["day_EFG", ["E", "F", "G"]],
                    ["day_E'F'G'", ["E'", "F'", "G'"]],
                    ["mat_EFF'E'", ["E", "F", "F'", "E'"]],
                    ["mat_FGG'F'", ["F", "G", "G'", "F'"]],
                    ["mat_GEE'G'", ["G", "E", "E'", "G'"]],
                ],
                "edges": [
                    ["E", "F"], ["F", "G"], ["G", "E"],
                    ["E'", "F'"], ["F'", "G'"], ["G'", "E'"],
                    ["E", "E'"], ["F", "F'"], ["G", "G'"],
                ],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_E_E'"], ["pl", "day_EFG"]]],
                    ["perp_point_plane_witness", [["pt", "E'"], ["pl", "day_EFG"], ["pt", "E"]]],
                ],
                "goals": [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["E'", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "1"},
                ],
            },
        ),
        # 7. Skew lines distance where given premise length numerically equals target answer (5a)!
        _tfn2(
            case_id="SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION",
            family_bucket="skew_provenance_collision",
            title="Chóp T.ABCD đáy chữ nhật AB = 3a, AD = 5a — khoảng cách chéo nhau bằng 5a (trùng số đo giả thiết)",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp T.ABCD có đáy ABCD là hình chữ nhật với AB = 3a, AD = 5a, TA vuông góc với (ABCD) và TA = 4a. Tính khoảng cách giữa hai đường thẳng TB và CD.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "T.ABCD", "quote": "Cho hình chóp T.ABCD"}],
            premises=[
                {"kind": "rectangle", "args": {"vertices": ["A", "B", "C", "D"]}, "quote": "đáy ABCD là hình chữ nhật", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["T", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "TA vuông góc với (ABCD)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["A", "B"], "value": "3a"}, "quote": "AB = 3a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["A", "D"], "value": "5a"}, "quote": "AD = 5a", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["T", "A"], "value": "4a"}, "quote": "TA = 4a", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"line1": ["T", "B"], "line2": ["C", "D"]}, "solid_id": "s1", "quote": "Tính khoảng cách giữa hai đường thẳng TB và CD"}
            ],
        ),
        # 8. Cylinder chord perp + cutting plane (R) + 2 goals
        _curved(
            case_id="SPCSC_IQ_08_CYL_CHORD_CUT_2GOAL",
            family_bucket="curved_cylinder_section",
            title="Hình trụ trục OO' đơn vị dm — dây cung và mặt phẳng (R) song song trục",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình trụ có hai đáy tâm O và O', bán kính R = 5dm, chiều cao OO' = 8dm. Lấy dây cung EF trên đáy (O) và dựng mặt phẳng (R) song song với trục OO' qua EF, cách tâm O khoảng 3dm (H là trung điểm EF). Tính khoảng cách từ O đến (R) và diện tích thiết diện cắt bởi (R).",
            curved_config={
                "solid_kind": "cylinder",
                "length_unit": "dm",
                "center_label": "O",
                "top_label": "Op",
                "radius": "5",
                "points": {
                    "O": ["0", "0", "0"],
                    "Op": ["0", "0", "8"],
                    "E": ["3", "-4", "0"],
                    "F": ["3", "4", "0"],
                    "Ep": ["3", "-4", "8"],
                    "Fp": ["3", "4", "8"],
                    "H": ["3", "0", "0"],
                },
                "planes": {
                    "pl_base": {"three_points": ["O", "E", "F"]},
                    "pl_R": {"three_points": ["E", "F", "Ep"]},
                },
                "lines": {"ln_OOp": ["O", "Op"]},
                "segments": {"seg_OOp": ["O", "Op"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_OOp"], ["pl", "pl_base"]]],
                    ["parallel_line_plane", [["ln", "ln_OOp"], ["pl", "pl_R"]]],
                ],
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "O", "plane": "pl_R"}, "length_unit": "dm"},
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_R", "section_id": "td", "section_kind": "parallel_to_axis"}, "length_unit": "dm"},
                ],
            },
        ),
        # 9. Sphere cut by plane (β) + Pythagorean relation + distance & circle section area
        _sphere(
            case_id="SPCSC_IQ_09_SPHERE_BETA_SEC",
            family_bucket="sphere_plane_section",
            title="Mặt cầu tâm I bán kính 13a cắt mặt phẳng (β) cách tâm 5a — khoảng cách & diện tích đường tròn",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho mặt cầu (S) tâm I bán kính R = 13a. Mặt phẳng (β) cách tâm I một khoảng bằng 5a cắt mặt cầu theo đường tròn giao tuyến tâm H. Tính khoảng cách từ I đến (β) và diện tích đường tròn thiết diện.",
            sphere_config={
                "length_unit": "a",
                "center_label": "I",
                "radius": "13",
                "points": {"I": ["0", "0", "0"]},
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_beta": {"point": ["0", "0", "5"], "normal": ["0", "0", "1"]},
                },
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "I", "plane": "pl_beta"}, "length_unit": "a"},
                    {"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_main", "plane": "pl_beta", "section_id": "td", "section_kind": "at_distance_from_center"}, "length_unit": "a"},
                ],
            },
        ),
        # 10. Cone circumsphere + axial section 2-goal lifecycle switch
        _curved(
            case_id="SPCSC_IQ_10_CONE_CIRCUM_AXIAL",
            family_bucket="curved_cone_circumsphere_axial",
            title="Hình nón đỉnh P, tâm đáy Q — mặt cầu ngoại tiếp và diện tích thiết diện qua trục",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình nón đỉnh P, đáy tâm Q bán kính 6, chiều cao PQ = 8; lấy U trên đường tròn đáy và mặt phẳng (P_ax) đi qua trục PQ. Tính bán kính mặt cầu ngoại tiếp và diện tích thiết diện qua trục của hình nón.",
            curved_config={
                "solid_kind": "cone",
                "length_unit": "1",
                "center_label": "Q",
                "top_label": "P",
                "radius": "6",
                "points": {
                    "P": ["0", "0", "8"],
                    "Q": ["0", "0", "0"],
                    "U": ["6", "0", "0"],
                    "V": ["-6", "0", "0"],
                },
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_Pax": {"three_points": ["P", "Q", "U"]},
                },
                "lines": {"ln_PQ": ["Q", "P"]},
                "segments": {"seg_PQ": ["Q", "P"]},
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_PQ"], ["pl", "pl_base"]]],
                ],
                "goals": [
                    {"goal_kind": "curved_circumscribed_sphere_radius", "operands": {"curved_solid": "csolid_main", "solid_ref": "P.Q", "center_label": "I"}, "length_unit": "1"},
                    {"goal_kind": "curved_section_area", "operands": {"curved_solid": "csolid_main", "plane": "pl_Pax", "section_id": "td_ax", "section_kind": "axial_plane"}, "length_unit": "1"},
                ],
            },
        ),
        # 11. 3-goal pyramid with right-triangle base (cross-goal isolation & retirement)
        _poly(
            case_id="SPCSC_IQ_11_PYR_3GOAL_ISOLATION",
            family_bucket="pyramid_3goal_isolation",
            title="Tứ diện T.UVW vuông tại V — 3 mục tiêu khoảng cách, góc đường-mặt và mặt cầu ngoại tiếp",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho tứ diện T.UVW có đáy UVW vuông tại V với UV = 6a, VW = 8a, TU vuông góc với (UVW) và TU = 10a. Tính khoảng cách từ U đến mặt phẳng (TVW), góc giữa TW và mặt phẳng (TUV), và bán kính mặt cầu ngoại tiếp tứ diện T.UVW.",
            poly_config={
                "length_unit": "a",
                "points": {
                    "U": ["0", "0", "0"],
                    "V": ["6", "0", "0"],
                    "W": ["6", "8", "0"],
                    "T": ["0", "0", "10"],
                },
                "poly_vertices": ["T", "U", "V", "W"],
                "faces": [
                    ["day_UVW", ["U", "V", "W"]],
                    ["mat_TUV", ["T", "U", "V"]],
                    ["mat_TVW", ["T", "V", "W"]],
                    ["mat_TWU", ["T", "W", "U"]],
                ],
                "edges": [["U", "V"], ["V", "W"], ["W", "U"], ["T", "U"], ["T", "V"], ["T", "W"]],
                "given_relations": [
                    ["perp_lines", [["ln", "ln_U_V"], ["ln", "ln_V_W"]]],
                    ["perp_line_plane", [["ln", "ln_T_U"], ["pl", "day_UVW"]]],
                    ["perp_point_plane_witness", [["pt", "T"], ["pl", "day_UVW"], ["pt", "U"]]],
                ],
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["T", "W"], "plane": ["T", "U", "V"]}, "length_unit": "a"},
                    {"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "T.UVW", "base": ["U", "V", "W"]}, "length_unit": "a"},
                ],
            },
        ),
        # 12. Cuboid 3-goal + multi-plan equivalence in m
        _poly(
            case_id="SPCSC_IQ_12_CUBOID_3GOAL_MULTIPLAN",
            family_bucket="cuboid_multi_goal_plan",
            title="Hình hộp chữ nhật EFGH.E'F'G'H' đơn vị m — đa mục tiêu & đa phương án",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình hộp chữ nhật EFGH.E'F'G'H' có EF = 4m, EH = 6m, EE' = 12m. Tính độ dài đường chéo EG', góc giữa đường thẳng EG' và mặt phẳng (EFGH), và thể tích khối hộp chữ nhật.",
            poly_config={
                "length_unit": "m",
                "points": {
                    "E": ["0", "0", "0"],
                    "F": ["4", "0", "0"],
                    "G": ["4", "6", "0"],
                    "H": ["0", "6", "0"],
                    "E'": ["0", "0", "12"],
                    "F'": ["4", "0", "12"],
                    "G'": ["4", "6", "12"],
                    "H'": ["0", "6", "12"],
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
                    ["perp_line_plane", [["ln", "ln_E_E'"], ["pl", "day_EFGH"]]],
                    ["perp_lines", [["ln", "ln_E_F"], ["ln", "ln_H_E"]]],
                ],
                "goals": [
                    {"goal_kind": "segment_length", "operands": {"a": "E", "b": "G'"}, "length_unit": "m"},
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["E", "G'"], "plane": ["E", "F", "G", "H"]}, "length_unit": "m"},
                    {"goal_kind": "solid_volume", "operands": {"base": ["E", "F", "G", "H"], "top_vertices": ["E'", "F'", "G'", "H'"]}, "length_unit": "m"},
                ],
            },
        ),
        # 13. Pyramid 3-perps interior foot oblique face distance in cm
        _poly(
            case_id="SPCSC_IQ_13_PYR_3PERP_DIST_CM",
            family_bucket="pyramid_distance_3perps",
            title="Chóp T.MNP đáy cân tại M đơn vị cm — khoảng cách ba đường vuông góc",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp T.MNP có đáy MNP cân tại M với MN = MP = 10cm, NP = 12cm, TM vuông góc với (MNP) và TM = 6cm. Tính khoảng cách từ M đến mặt phẳng (TNP).",
            poly_config={
                "length_unit": "cm",
                "points": {
                    "M": ["0", "0", "0"],
                    "N": ["6", "8", "0"],
                    "P": ["-6", "8", "0"],
                    "T": ["0", "0", "6"],
                },
                "poly_vertices": ["T", "M", "N", "P"],
                "faces": [
                    ["day_MNP", ["M", "N", "P"]],
                    ["mat_TMN", ["T", "M", "N"]],
                    ["mat_TNP", ["T", "N", "P"]],
                    ["mat_TPM", ["T", "P", "M"]],
                ],
                "edges": [["M", "N"], ["N", "P"], ["P", "M"], ["T", "M"], ["T", "N"], ["T", "P"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_T_M"], ["pl", "day_MNP"]]],
                    ["perp_point_plane_witness", [["pt", "T"], ["pl", "day_MNP"], ["pt", "M"]]],
                ],
                "goals": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["T", "N", "P"]}, "length_unit": "cm"},
                ],
            },
        ),
        # 14. Oblique pyramid section through midpoints (dimensionless pure unit 1, multi-wave trace + cutting plane retire)
        _poly(
            case_id="SPCSC_IQ_14_PYR_OBLIQUE_SEC_1",
            family_bucket="pyramid_oblique_section",
            title="Chóp V.PQRS đáy vuông số đo thuần — thiết diện qua trung điểm cạnh bên và đáy",
            expected_outcome="GOAL_VERIFIED",
            problem_text="Cho hình chóp V.PQRS có đáy PQRS là hình vuông cạnh 4, VP vuông góc với (PQRS) và VP = 6. Gọi M là trung điểm VQ, N là trung điểm VS. Dựng thiết diện cắt hình chóp bởi mặt phẳng (PMN) và tính diện tích thiết diện.",
            poly_config={
                "length_unit": "1",
                "points": {
                    "P": ["0", "0", "0"],
                    "Q": ["4", "0", "0"],
                    "R": ["4", "4", "0"],
                    "S": ["0", "4", "0"],
                    "V": ["0", "0", "6"],
                },
                "poly_vertices": ["V", "P", "Q", "R", "S"],
                "faces": [
                    ["day_PQRS", ["P", "Q", "R", "S"]],
                    ["mat_VPQ", ["V", "P", "Q"]],
                    ["mat_VQR", ["V", "Q", "R"]],
                    ["mat_VRS", ["V", "R", "S"]],
                    ["mat_VSP", ["V", "S", "P"]],
                ],
                "edges": [["P", "Q"], ["Q", "R"], ["R", "S"], ["S", "P"], ["V", "P"], ["V", "Q"], ["V", "R"], ["V", "S"]],
                "given_relations": [
                    ["perp_line_plane", [["ln", "ln_V_P"], ["pl", "day_PQRS"]]],
                    ["perp_point_plane_witness", [["pt", "V"], ["pl", "day_PQRS"], ["pt", "P"]]],
                ],
                "pending_constructions": [
                    {
                        "req_id": "p_m",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "M",
                        "input_refs": {"a": "V", "b": "Q"},
                        "params": {},
                        "source_fact_ref": "p4",
                        "description": "Gọi M là trung điểm VQ.",
                    },
                    {
                        "req_id": "p_n",
                        "operator_id": "op.midpoint_segment",
                        "output_label": "N",
                        "input_refs": {"a": "V", "b": "S"},
                        "params": {},
                        "source_fact_ref": "p5",
                        "description": "Gọi N là trung điểm VS.",
                    },
                    {
                        "req_id": "p_pl",
                        "operator_id": "op.plane_through_three_points",
                        "output_label": "pl_sec",
                        "input_refs": {"a": "P", "b": "M", "c": "N"},
                        "params": {},
                        "source_fact_ref": "sec1",
                        "description": "Mặt phẳng (PMN) cắt hình chóp.",
                    },
                ],
                "goals": [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_sec"}, "length_unit": "1"},
                ],
            },
        ),
        # 15. Negative case: missing height dimension (underdetermined -> FAIL_CLOSED_REFUSED)
        _tfn2(
            case_id="SPCSC_IQ_15_NEG_MISSING_HEIGHT",
            family_bucket="fail_closed_negative",
            title="Biên âm: thiếu chiều cao làm khối lăng trụ đứng không xác định",
            expected_outcome="FAIL_CLOSED_REFUSED",
            problem_text="Cho hình chóp K.MNPQ có đáy MNPQ là hình vuông cạnh 4a và KM vuông góc với (MNPQ). Tính thể tích khối chóp K.MNPQ.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "K.MNPQ", "quote": "Cho hình chóp K.MNPQ"}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["M", "N", "P", "Q"], "side": "4a"}, "quote": "đáy MNPQ là hình vuông cạnh 4a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["K", "M"], "plane": ["M", "N", "P", "Q"]}, "quote": "KM vuông góc với (MNPQ)", "solid_id": "s1"},
            ],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối chóp K.MNPQ"}
            ],
        ),
        # 16. Negative case: sphere disjoint plane d > R (contradictory -> FAIL_CLOSED_REFUSED)
        _sphere(
            case_id="SPCSC_IQ_16_NEG_NONCUTTING_SPHERE",
            family_bucket="fail_closed_negative",
            title="Biên âm: mặt phẳng (γ) cách tâm I khoảng 12 > R = 8 không cắt mặt cầu",
            expected_outcome="FAIL_CLOSED_REFUSED",
            problem_text="Cho mặt cầu (S) tâm I bán kính R = 8. Mặt phẳng (γ) cách tâm I một khoảng bằng 12 cắt mặt cầu theo đường tròn. Tính diện tích thiết diện.",
            sphere_config={
                "length_unit": "1",
                "center_label": "I",
                "radius": "8",
                "points": {"I": ["0", "0", "0"]},
                "planes": {
                    "pl_base": {"point": ["0", "0", "0"], "normal": ["0", "0", "1"]},
                    "pl_gamma": {"point": ["0", "0", "12"], "normal": ["0", "0", "1"]},
                },
                "goals": [
                    {"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_main", "plane": "pl_gamma", "section_id": "td", "section_kind": "at_distance_from_center"}, "length_unit": "1"},
                ],
            },
        ),
    ]


def _all_prior_fingerprints() -> tuple[set[str], set[str]]:
    import crpf_rubric_and_cases as CR

    cids: set[str] = set()
    tsha: set[str] = set()
    for s in CR.build_22_sample_envelopes():
        cids.add(str(s["ucp_meta"]["case_id"]))
        tsha.add(H.text_sha256(str(s["problem_statement"])))
    for sp in CR.build_22_acceptance_cases():
        cids.add(str(sp["case_id"]))
        tsha.add(H.text_sha256(str(sp["problem_text"])))
    for sp in CR.build_12_generalization_cases():
        cids.add(str(sp["case_id"]))
        tsha.add(H.text_sha256(str(sp["frame"].problem_text)))
    gcrpq_fp = H.gcrpq_blind_fingerprints()
    cids.update(gcrpq_fp["case_ids"])
    tsha.update(gcrpq_fp["text_sha256"])
    h69 = H.G.holdout69_fingerprints()
    cids.update(h69["case_ids"])
    tsha.update(h69["text_sha256"])
    ih = json.loads((H.RUN_DIR / "preregistered" / "internal_holdout_set.json").read_text(encoding="utf-8"))
    for c in ih["cases"]:
        cids.add(str(c["case_id"]))
        tsha.add(H.text_sha256(str(c["problem_text"])))
    return cids, tsha


def main() -> int:
    SPCSC_WORK_ROOT.mkdir(parents=True, exist_ok=True)
    prereq_dir = SPCSC_RUN_DIR / "preregistered"
    prereq_dir.mkdir(parents=True, exist_ok=True)

    prior_cids, prior_tsha = _all_prior_fingerprints()
    iq_cases = build_spcsc_qualification_16()
    assert len(iq_cases) == 16
    seen_texts: set[str] = set()
    for c in iq_cases:
        cid = c["case_id"]
        ts = H.text_sha256(c["problem_text"])
        assert cid not in prior_cids and ts not in prior_tsha, f"Prior corpus collision: {cid}"
        assert ts not in seen_texts, f"Duplicate within SPCSC IQ: {cid}"
        seen_texts.add(ts)

    iq_payload = {
        "schema_version": "spcsc-internal-qualification/1",
        "evaluation_scope": "INTERNAL_QUALIFICATION_1SHOT",
        "note": "Locked before product code edits; demotes prior CPPFV 20-case holdout to diagnostic regression; strictly 1-shot eval with zero post-run tuning; NOT claimed as external validation.",
        "frozen_before_code_edits": True,
        "count": len(iq_cases),
        "cases": iq_cases,
    }
    iq_path = prereq_dir / "spcsc_internal_qualification_set.json"
    H.write_json_clean(iq_path, iq_payload)
    iq_sha = H.sha256_file(iq_path)

    # Declarative materialization-only verification (NO planner or presentation calls)
    mat_rows = []
    for sp in iq_cases:
        cid, fr, gs, info = H.materialize_case(sp)
        fr_err = getattr(fr, "error_code", None) if fr is not None else "NO_FRAME"
        if sp["expected_outcome"] == "GOAL_VERIFIED":
            assert info["bridge_accepted"] and fr is not None and fr_err is None and len(gs) >= 1, (
                f"Positive case {cid} failed materialization: {info} {fr_err}"
            )
        elif cid == "SPCSC_IQ_16_NEG_NONCUTTING_SPHERE":
            assert info["bridge_accepted"] and fr is not None and fr_err is None and len(gs) >= 1
        else:
            assert fr_err == "MISSING_PRECONDITION", f"Underdetermined case {cid} got {fr_err!r}"
        mat_rows.append({
            "case_id": cid,
            "family_bucket": sp["family_bucket"],
            "expected_outcome": sp["expected_outcome"],
            "spec_kind": sp["spec_kind"],
            "bridge_status": info["bridge_status"],
            "frame_error": fr_err,
            "goal_count": len(gs),
        })

    protocol = {
        "schema_version": "spcsc-qualification-protocol/1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": H.run_git(H.REPO_ROOT, "rev-parse", "HEAD").strip(),
        "campaign_id": "semantic-presentation-contract-and-ss2-closure",
        "qualification_file": "preregistered/spcsc_internal_qualification_set.json",
        "qualification_sha256": iq_sha,
        "case_count": len(iq_cases),
        "positive_expected_count": sum(1 for c in iq_cases if c["expected_outcome"] == "GOAL_VERIFIED"),
        "negative_expected_count": sum(1 for c in iq_cases if c["expected_outcome"] != "GOAL_VERIFIED"),
        "prior_cppfv_holdout_status": "DEMOTED_TO_DIAGNOSTIC_REGRESSION",
        "pass_criteria": {
            "positive_planner_and_l4_rate": "14/14",
            "positive_validator_and_semantic_contract_rate": "14/14",
            "positive_provenance_no_leak_rate": "14/14",
            "negative_fail_closed_rate": "2/2",
            "zero_post_run_tuning": True,
        },
        "materialization_only_summary": mat_rows,
    }
    H.write_json_clean(prereq_dir / "qualification_protocol.json", protocol)
    print("SPCSC_PHASE0_LOCKED_OK", json.dumps({"count": len(iq_cases), "sha256": iq_sha}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
