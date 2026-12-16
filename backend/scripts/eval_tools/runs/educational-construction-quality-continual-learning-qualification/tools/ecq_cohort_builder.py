# -*- coding: utf-8 -*-
"""Preregistered Brand-New Independent Qualification Cohort Builder & Zero-Overlap Auditor (Cycle 0)."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import sys
from typing import Any

import ecq_common as E

for _p in (str(E.CPSEQ_TOOLS),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cpseq_common  # noqa: E402,F401
import build_agci_benchmark_corpus as BG  # noqa: E402
import build_csisv_fresh_corpus as CS  # noqa: E402
import build_gce_fresh_cross_domain_corpus as GCF  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402


def build_independent_qualification_specs() -> list[dict[str, Any]]:
    """Construct 32 brand-new parametric 3D geometry specs (28 pos + 4 neg boundary) BEFORE training."""
    specs: list[dict[str, Any]] = []

    # Family 1: Rectangular / Square Pyramids (6 pos: right & oblique, dist, angle_lp, dih, skew, sph)
    specs.append(BG._rect_pyr(
        "ECQ_IQ_PYR_01", "ecq_ind", 373, 389, 409, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "ecq_pyramid",
        problem_text_vi="Hình chóp K.EFGH có đáy chữ nhật EF=373a, FG=389a, KE=409a vuông góc đáy (EFGH). Tính khoảng cách d(E,(KFG)).",
        extra_meta={"cohort": "ECQ_PYRAMID", "cluster_id": "ecq_pyr_1", "is_positive": True},
    ))
    specs.append(BG._rect_pyr(
        "ECQ_IQ_PYR_02", "ecq_ind", 379, 379, 419, 190, 190,
        [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "F"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
        "ecq_pyramid",
        problem_text_vi="Hình chóp K.EFGH đáy hình vuông cạnh 379a, K=(190a,190a,419a). Tính góc giữa đường thẳng KF và mặt phẳng (EFG).",
        extra_meta={"cohort": "ECQ_PYRAMID", "cluster_id": "ecq_pyr_2", "is_positive": True},
    ))
    specs.append(BG._rect_pyr(
        "ECQ_IQ_PYR_03", "ecq_ind", 383, 401, 421, 0, 0,
        [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
        "ecq_pyramid",
        problem_text_vi="Hình chóp K.EFGH đáy chữ nhật EF=383a, FG=401a, KE=421a vuông góc với đáy. Tính góc giữa (KFG) và (EFG).",
        extra_meta={"cohort": "ECQ_PYRAMID", "cluster_id": "ecq_pyr_3", "is_positive": True},
    ))
    specs.append(BG._rect_pyr(
        "ECQ_IQ_PYR_04", "ecq_ind", 397, 431, 433, 29, 41,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "H"]}, "length_unit": "a"}],
        "ecq_pyramid",
        problem_text_vi="Hình chóp xiên K.EFGH đáy chữ nhật 397a x 431a, đỉnh K=(29a,41a,433a). Tính khoảng cách giữa hai đường thẳng chéo nhau KF và EH.",
        extra_meta={"cohort": "ECQ_PYRAMID", "cluster_id": "ecq_pyr_4", "is_positive": True},
    ))
    specs.append(BG._rect_pyr(
        "ECQ_IQ_PYR_05", "ecq_ind", 389, 409, 439, 0, 0,
        [{"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "K.EFGH", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
        "ecq_pyramid",
        problem_text_vi="Hình chóp K.EFGH đáy chữ nhật EF=389a, FG=409a, KE=439a vuông góc đáy. Tính bán kính mặt cầu ngoại tiếp hình chóp.",
        extra_meta={"cohort": "ECQ_PYRAMID", "cluster_id": "ecq_pyr_5", "is_positive": True},
    ))
    specs.append(BG._rect_pyr(
        "ECQ_IQ_PYR_06", "ecq_ind", 401, 419, 443, 0, 0,
        [
            {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
        ],
        "ecq_pyramid",
        problem_text_vi="Hình chóp K.EFGH đáy chữ nhật EF=401a, FG=419a, KE=443a vuông góc đáy. Tính d(E,(KFG)) và thể tích khối chóp.",
        extra_meta={"cohort": "ECQ_PYRAMID", "cluster_id": "ecq_pyr_6", "is_positive": True},
    ))

    # Family 2: Tetrahedra / Triangular Pyramids (5 pos)
    specs.append(BG._tri_pyr(
        "ECQ_IQ_TRI_01", "ecq_ind", 373, 397, 449, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        "ecq_tetrahedron",
        problem_text_vi="Tứ diện T.UVW đáy tam giác UVW vuông tại U có UV=373a, UW=397a, TU=449a vuông góc đáy. Tính d(U,(TVW)).",
        extra_meta={"cohort": "ECQ_TETRA", "cluster_id": "ecq_tri_1", "is_positive": True},
    ))
    specs.append(BG._tri_pyr(
        "ECQ_IQ_TRI_02", "ecq_ind", 383, 409, 457, 37, 43,
        [{"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"}],
        "ecq_tetrahedron",
        problem_text_vi="Tứ diện xiên T.UVW đáy vuông tại U cạnh 383a, 409a, T=(37a,43a,457a). Tính thể tích khối tứ diện.",
        extra_meta={"cohort": "ECQ_TETRA", "cluster_id": "ecq_tri_2", "is_positive": True},
    ))
    specs.append(BG._tri_pyr(
        "ECQ_IQ_TRI_03", "ecq_ind", 389, 421, 461, 0, 0,
        [{"goal_kind": "angle_line_plane", "operands": {"line": ["T", "V"], "plane": ["T", "U", "W"]}, "length_unit": "a"}],
        "ecq_tetrahedron",
        problem_text_vi="Tứ diện T.UVW có UV=389a, UW=421a, TU=461a đôi một vuông góc tại U. Tính góc giữa đường thẳng TV và (TUW).",
        extra_meta={"cohort": "ECQ_TETRA", "cluster_id": "ecq_tri_3", "is_positive": True},
    ))
    specs.append(BG._tri_pyr(
        "ECQ_IQ_TRI_04", "ecq_ind", 401, 431, 463, 0, 0,
        [{"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "T.UVW", "base": ["U", "V", "W"]}, "length_unit": "a"}],
        "ecq_tetrahedron",
        problem_text_vi="Tứ diện T.UVW có UV=401a, UW=431a, TU=463a đôi một vuông góc tại U. Tính bán kính mặt cầu ngoại tiếp.",
        extra_meta={"cohort": "ECQ_TETRA", "cluster_id": "ecq_tri_4", "is_positive": True},
    ))
    specs.append(BG._tri_pyr(
        "ECQ_IQ_TRI_05", "ecq_ind", 409, 433, 467, 19, 31,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "U"], "line2": ["V", "W"]}, "length_unit": "a"}],
        "ecq_tetrahedron",
        problem_text_vi="Tứ diện xiên T.UVW đáy vuông tại U cạnh 409a, 433a, T=(19a,31a,467a). Tính d(TU, VW).",
        extra_meta={"cohort": "ECQ_TETRA", "cluster_id": "ecq_tri_5", "is_positive": True},
    ))

    # Family 3: Prisms, Cuboids & Cubes (6 pos)
    specs.append(BG._rect_prism(
        "ECQ_IQ_PRI_01", "ecq_ind", 373, 401, 431, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["P'", "Q", "R"]}, "length_unit": "a"}],
        "ecq_prism",
        problem_text_vi="Hình hộp chữ nhật PQRS.P'Q'R'S' có PQ=373a, QR=401a, PP'=431a. Tính khoảng cách d(P,(P'QR)).",
        extra_meta={"cohort": "ECQ_PRISM", "cluster_id": "ecq_pri_1", "is_positive": True},
    ))
    specs.append(BG._rect_prism(
        "ECQ_IQ_PRI_02", "ecq_ind", 397, 397, 397, 0, 0,
        [{"goal_kind": "segment_length", "operands": {"a": "P", "b": "R'"}, "length_unit": "a"}],
        "ecq_prism",
        problem_text_vi="Hình lập phương PQRS.P'Q'R'S' cạnh 397a. Tính độ dài đường chéo PR'.",
        extra_meta={"cohort": "ECQ_PRISM", "cluster_id": "ecq_pri_2", "is_positive": True},
    ))
    specs.append(BG._rect_prism(
        "ECQ_IQ_PRI_03", "ecq_ind", 379, 419, 449, 23, 37,
        [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}],
        "ecq_prism",
        problem_text_vi="Lăng trụ xiên PQRS.P'Q'R'S' đáy 379a x 419a, cao 449a, xiên (23a,37a). Tính khoảng cách giữa hai mặt đáy.",
        extra_meta={"cohort": "ECQ_PRISM", "cluster_id": "ecq_pri_3", "is_positive": True},
    ))
    specs.append(BG._tri_prism(
        "ECQ_IQ_PRI_04", "ecq_ind", 383, 421, 457, 0, 0,
        [{"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"}],
        "ecq_prism",
        problem_text_vi="Lăng trụ đứng tam giác MNP.M'N'P' đáy vuông tại M có MN=383a, MP=421a, MM'=457a. Tính thể tích khối lăng trụ.",
        extra_meta={"cohort": "ECQ_PRISM", "cluster_id": "ecq_pri_4", "is_positive": True},
    ))
    specs.append(BG._tri_prism(
        "ECQ_IQ_PRI_05", "ecq_ind", 389, 433, 461, 0, 0,
        [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "P"]}, "length_unit": "a"}],
        "ecq_prism",
        problem_text_vi="Lăng trụ đứng MNP.M'N'P' đáy vuông tại M cạnh 389a, 433a, cạnh bên 461a. Tính góc giữa (M'NP) và (MNP).",
        extra_meta={"cohort": "ECQ_PRISM", "cluster_id": "ecq_pri_5", "is_positive": True},
    ))
    specs.append(BG._rect_prism(
        "ECQ_IQ_PRI_06", "ecq_ind", 409, 443, 467, 0, 0,
        [
            {"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "R"]}, "length_unit": "a"},
        ],
        "ecq_prism",
        problem_text_vi="Hình hộp chữ nhật PQRS.P'Q'R'S' cạnh 409a, 443a, 467a. Tính thể tích và góc giữa P'R với đáy (PQR).",
        extra_meta={"cohort": "ECQ_PRISM", "cluster_id": "ecq_pri_6", "is_positive": True},
    ))

    # Family 4: Derived Points, Midpoints & Ratios + Polyhedron Sections (6 pos)
    specs.append(BG._rect_pyr(
        "ECQ_IQ_SEC_01", "ecq_ind", 374, 398, 422, 0, 0,
        [{"goal_kind": "section_area", "operands": {"plane": ["I", "F", "G"], "solid": "K.EFGH"}, "length_unit": "a"}],
        "ecq_section",
        pending=[{"req_id": "p1", "operator_id": "op.midpoint_segment", "output_label": "I", "input_refs": {"a": "K", "b": "E"}}],
        problem_text_vi="Chóp K.EFGH đáy chữ nhật EF=374a, FG=398a, KE=422a vuông góc đáy; I là trung điểm KE. Tính diện tích thiết diện cắt bởi (IFG).",
        extra_meta={"cohort": "ECQ_SECTION", "cluster_id": "ecq_sec_1", "is_positive": True},
    ))
    specs.append(BG._rect_prism(
        "ECQ_IQ_SEC_02", "ecq_ind", 386, 410, 434, 0, 0,
        [{"goal_kind": "section_area", "operands": {"plane": ["I", "Q", "R'"], "solid": "PQRS.P'Q'R'S'"}, "length_unit": "a"}],
        "ecq_section",
        pending=[{"req_id": "p1", "operator_id": "op.midpoint_segment", "output_label": "I", "input_refs": {"a": "P", "b": "P'"}}],
        problem_text_vi="Hình hộp chữ nhật PQRS.P'Q'R'S' cạnh 386a, 410a, 434a; I là trung điểm PP'. Tính diện tích thiết diện qua (IQR').",
        extra_meta={"cohort": "ECQ_SECTION", "cluster_id": "ecq_sec_2", "is_positive": True},
    ))
    specs.append(BG._tri_pyr(
        "ECQ_IQ_SEC_03", "ecq_ind", 378, 402, 438, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "I", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        "ecq_derived_pt",
        pending=[{"req_id": "p1", "operator_id": "op.midpoint_segment", "output_label": "I", "input_refs": {"a": "T", "b": "U"}}],
        problem_text_vi="Tứ diện T.UVW có UV=378a, UW=402a, TU=438a đôi một vuông góc tại U; I là trung điểm TU. Tính d(I,(TVW)).",
        extra_meta={"cohort": "ECQ_DERIVED", "cluster_id": "ecq_sec_3", "is_positive": True},
    ))
    specs.append(BG._rect_pyr(
        "ECQ_IQ_SEC_04", "ecq_ind", 390, 414, 450, 0, 0,
        [{"goal_kind": "distance_point_line", "operands": {"point": "I", "line": ["F", "G"]}, "length_unit": "a"}],
        "ecq_derived_pt",
        pending=[{"req_id": "p1", "operator_id": "op.divide_segment_ratio", "output_label": "I", "input_refs": {"a": "K", "b": "E"}, "params": {"ratio": "1/3"}}],
        problem_text_vi="Chóp K.EFGH đáy chữ nhật 390a x 414a, KE=450a vuông góc đáy; điểm I thuộc KE sao cho KI/KE=1/3. Tính d(I, FG).",
        extra_meta={"cohort": "ECQ_DERIVED", "cluster_id": "ecq_sec_4", "is_positive": True},
    ))
    specs.append(BG._tri_pyr(
        "ECQ_IQ_SEC_05", "ecq_ind", 396, 420, 456, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        "ecq_derived_pt",
        pending=[{"req_id": "p1", "operator_id": "op.triangle_centroid", "output_label": "M", "input_refs": {"a": "U", "b": "V", "c": "W"}}],
        problem_text_vi="Tứ diện T.UVW có UV=396a, UW=420a, TU=456a đôi một vuông góc tại U; M là trọng tâm tam giác UVW. Tính d(M,(TVW)).",
        extra_meta={"cohort": "ECQ_DERIVED", "cluster_id": "ecq_sec_5", "is_positive": True},
    ))
    specs.append(BG._rect_prism(
        "ECQ_IQ_SEC_06", "ecq_ind", 400, 400, 400, 0, 0,
        [{"goal_kind": "polygon_area", "operands": {"points": ["I", "Q", "R"]}, "length_unit": "a"}],
        "ecq_derived_pt",
        pending=[{"req_id": "p1", "operator_id": "op.midpoint_segment", "output_label": "I", "input_refs": {"a": "P", "b": "P'"}}],
        problem_text_vi="Hình lập phương PQRS.P'Q'R'S' cạnh 400a; I là trung điểm PP'. Tính diện tích tam giác IQR.",
        extra_meta={"cohort": "ECQ_DERIVED", "cluster_id": "ecq_sec_6", "is_positive": True},
    ))

    # Family 5: Curved Solids (5 pos via GCF._tfn_payload -> exact typed-fact-next/2)
    q_cone = "Cho hình nón đỉnh S, tâm đáy O có bán kính đáy R = 37a và chiều cao SO = 84a."
    q_cone_g = "Tính thể tích khối nón."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_CURV_01", stratum="ECQ_CURVED", family="ECQ_CURVED_CONE",
        problem_text=f"{q_cone} {q_cone_g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": q_cone, "center": "O", "apex_or_top": "S", "radius": "37a", "height": "84a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_cone}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": q_cone_g}],
        oracle_answers={"q1": "exact"}, applicability="curved_solid", witness_formula="pi*R^2*h/3", validity_domain="R>0,h>0",
    ) | {"cohort": "ECQ_CURVED", "cluster_id": "ecq_curv_1", "is_positive": True})

    specs.append(
        CT._make_curved_solid_spec(
            "ECQ_IQ_CURV_02", "ECQ_CURVED_CYL",
            kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 61),
            r2=29 * 29, planes={"pl_cut": [(0, -29, 0), (0, 29, 0), (0, -29, 61)]},
            target_plane="pl_cut", goal_kind="curved_section_area",
        ) | {
            "split": "ecq_ind", "stratum": "ECQ_CURVED", "cohort": "ECQ_CURVED", "cluster_id": "ecq_curv_2", "is_positive": True,
            "problem_text": "Cho hình trụ có tâm hai đáy O và O', bán kính đáy R = 29a, chiều cao h = 61a; mặt phẳng qua trục cắt hình trụ theo thiết diện hình chữ nhật. Tính diện tích thiết diện.",
        }
    )

    specs.append(
        CT._make_sphere_plane_spec(
            "ECQ_IQ_CURV_03", "ECQ_CURVED_SPH",
            center=(13, 17, 23), r2=41 * 41,
            planes={"pl_cut": [(13, 17, 32), (25, 17, 32), (13, 29, 32)]},
            target_plane="pl_cut", goal_kind="sphere_plane_section_radius",
        ) | {
            "split": "ecq_ind", "stratum": "ECQ_CURVED", "cohort": "ECQ_CURVED", "cluster_id": "ecq_curv_3", "is_positive": True,
            "problem_text": "Cho mặt cầu (S) tâm O bán kính R = 41a bị cắt bởi mặt phẳng (P) cách tâm O một khoảng d = 9a. Tính bán kính đường tròn giao tuyến.",
        }
    )

    q_cs = "Cho hình nón (N1) đỉnh S, tâm đáy O, bán kính đáy R = 45a và chiều cao SO = 75a."
    q_cs_sec = "Mặt phẳng (Q) song song với đáy và cắt trục SO theo tỉ lệ 2/3 tính từ đỉnh S cắt hình nón theo một đường tròn."
    q_cs_g = "Tính diện tích thiết diện."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_CURV_04", stratum="ECQ_CURVED", family="ECQ_CURVED_CSEC",
        problem_text=f"{q_cs} {q_cs_sec} {q_cs_g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N1)", "quote": q_cs, "center": "O", "apex_or_top": "S", "radius": "45a", "height": "75a"}],
        premises=[], derived_sections=[{"section_id": "td", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "2/3", "section_shape": "circle", "quote": q_cs_sec}],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_cs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": q_cs_sec}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": q_cs_g}],
        oracle_answers={"q1": "exact"}, applicability="derived_object_construction_problem", witness_formula="k=2/3", validity_domain="0<k<1",
    ) | {"cohort": "ECQ_CURVED", "cluster_id": "ecq_curv_4", "is_positive": True})

    q_sv = "Cho mặt cầu (S) tâm O bán kính R = 47a."
    q_sv_g = "Tính thể tích khối cầu."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_CURV_05", stratum="ECQ_CURVED", family="ECQ_CURVED_SPH_VOL",
        problem_text=f"{q_sv} {q_sv_g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(S)", "quote": q_sv, "center": "O", "radius": "47a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_sv}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": q_sv_g}],
        oracle_answers={"q1": "exact"}, applicability="curved_solid", witness_formula="4/3*pi*R^3", validity_domain="R>0",
    ) | {"cohort": "ECQ_CURVED", "cluster_id": "ecq_curv_5", "is_positive": True})

    # Family 6: Honest Negative Boundaries (4 neg) — must fail closed honestly!
    q_n1s = "Cho mặt cầu (S) tâm O bán kính R = 19a."
    q_n1p = "Mặt phẳng (P) cách tâm O một khoảng d = 25a cắt mặt cầu (S)."
    q_n1g = "Tính bán kính đường tròn giao tuyến."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_NEG_01_NO_INTERSECT", stratum="ECQ_NEG", family="ECQ_NEG_SPH",
        problem_text=f"{q_n1s} {q_n1p} {q_n1g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(S)", "quote": q_n1s, "center": "O", "radius": "19a"}],
        premises=[], derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "at_distance_from_center", "distance": "25a", "section_shape": "circle", "quote": q_n1p}],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "td"}, "solid_id": "s1", "quote": q_n1g}],
        oracle_answers={}, applicability="invalid_disjoint", witness_formula="d>R", validity_domain="d<R",
        expected_positive=False, expected_bridge_refusal=True,
    ) | {"cohort": "ECQ_NEG_BOUNDARY", "cluster_id": "ecq_neg_1"})

    q_n2s = "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 11a."
    q_n2g = "Tính thể tích khối nón."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_NEG_02_MISSING_HEIGHT", stratum="ECQ_NEG", family="ECQ_NEG_MISSING",
        problem_text=f"{q_n2s} {q_n2g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": q_n2s, "center": "O", "apex_or_top": "S", "radius": "11a"}],
        premises=[], derived_sections=[], simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": q_n2g}],
        oracle_answers={}, applicability="missing_height", witness_formula="missing_h", validity_domain="h>0",
        expected_positive=False, expected_bridge_refusal=True,
    ) | {"cohort": "ECQ_NEG_BOUNDARY", "cluster_id": "ecq_neg_2"})

    q_n3s = "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 0a và chiều cao SO = 29a."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_NEG_03_ZERO_RADIUS", stratum="ECQ_NEG", family="ECQ_NEG_ZERO",
        problem_text=f"{q_n3s} {q_n2g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": q_n3s, "center": "O", "apex_or_top": "S", "radius": "0a", "height": "29a"}],
        premises=[], derived_sections=[], simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": q_n2g}],
        oracle_answers={}, applicability="nonpositive_radius", witness_formula="R=0", validity_domain="R>0",
        expected_positive=False, expected_bridge_refusal=True,
    ) | {"cohort": "ECQ_NEG_BOUNDARY", "cluster_id": "ecq_neg_3"})

    q_n4s = "Cho hình nón đỉnh S, tâm đáy O, bán kính R = 31a và chiều cao SO = 53a."
    q_n4p = "Mặt phẳng (P) song song đáy và cắt trục SO cách đáy một khoảng d = 60a."
    specs.append(GCF._tfn_payload(
        pid="ECQ_IQ_NEG_04_OUTSIDE_CONE", stratum="ECQ_NEG", family="ECQ_NEG_CONE_OUT",
        problem_text=f"{q_n4s} {q_n4p} {q_n1g}", length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": q_n4s, "center": "O", "apex_or_top": "S", "radius": "31a", "height": "53a"}],
        premises=[], derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_distance", "distance": "60a", "section_shape": "circle", "quote": q_n4p}],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "target": {"section_id": "td"}, "solid_id": "s1", "quote": q_n1g}],
        oracle_answers={}, applicability="outside_cone", witness_formula="d>h", validity_domain="0<d<h",
        expected_positive=False, expected_bridge_refusal=True,
    ) | {"cohort": "ECQ_NEG_BOUNDARY", "cluster_id": "ecq_neg_4"})

    return specs


def audit_and_build_independent_cohort() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Hydrate 32 brand-new specs and prove ZERO overlap across historical corpora + holdout69 SHA-256."""
    specs = build_independent_qualification_specs()
    hydrated: list[dict[str, Any]] = []
    for sp in specs:
        it = CS.hydrate_csisv_spec(sp)
        hydrated.append(it)

    hist_ids: set[str] = set()
    hist_text_hashes: set[str] = set()

    pools = E.load_regression_pools()
    for arr in pools.values():
        for x in arr:
            cid = str(x.get("case_id") or "").strip()
            if cid:
                hist_ids.add(cid)
            pt = str(x.get("problem_text") or getattr(x.get("frame"), "problem_text", "") or "")
            if pt:
                hist_text_hashes.add(E.text_sha256(pt))

    if E.AMOCL_DATASET_PATH.is_file():
        am = json.loads(E.AMOCL_DATASET_PATH.read_text(encoding="utf-8"))
        for arr in am.values():
            if isinstance(arr, list):
                for g in arr:
                    pid = str(g.get("problem_id") or "").strip()
                    if pid:
                        hist_ids.add(pid)

    h69 = E.holdout69_fingerprints()
    hist_ids.update(h69.get("case_ids") or ())
    hist_text_hashes.update(h69.get("text_hashes") or ())

    overlap_ids: list[str] = []
    overlap_texts: list[str] = []
    cohort_records: list[dict[str, Any]] = []
    for it in hydrated:
        cid = str(it.get("case_id") or "")
        pt = str(it.get("problem_text") or "")
        th = E.text_sha256(pt)
        if cid in hist_ids:
            overlap_ids.append(cid)
        if th in hist_text_hashes:
            overlap_texts.append(cid)
        is_pos = bool(it.get("expected_positive", True))
        if is_pos:
            assert it.get("frame") is not None and not it["frame"].error_code and it.get("goal_specs"), f"Positive independent case failed hydration: {cid} -> {getattr(it.get('frame'), 'error_code', None)}"
        cohort_records.append({
            "case_id": cid,
            "cohort": str(it.get("cohort") or ""),
            "expected_positive": is_pos,
            "expected_bridge_refusal": bool(it.get("expected_bridge_refusal", False)),
            "bridge_accepted": bool(it.get("bridge_accepted", it.get("frame") is not None)),
            "problem_text_sha256": th,
            "goal_kinds": [g.goal_kind for g in (it.get("goal_specs") or ())],
        })

    assert not overlap_ids and not overlap_texts, f"Overlap found: ids={overlap_ids}, texts={overlap_texts}"
    manifest = {
        "schema_version": "ecq-independent-qualification-cohort/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(cohort_records),
        "positive_cases": sum(1 for r in cohort_records if r["expected_positive"]),
        "negative_cases": sum(1 for r in cohort_records if not r["expected_positive"]),
        "zero_overlap_verified": True,
        "historical_ids_checked": len(hist_ids),
        "historical_text_hashes_checked": len(hist_text_hashes),
        "holdout69_checked_via_sha256_only": True,
        "overlap_ids": overlap_ids,
        "overlap_text_hashes": overlap_texts,
        "cases": cohort_records,
    }
    manifest_sha = hashlib.sha256(json.dumps(manifest, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    manifest["cohort_sha256"] = manifest_sha
    return hydrated, manifest
