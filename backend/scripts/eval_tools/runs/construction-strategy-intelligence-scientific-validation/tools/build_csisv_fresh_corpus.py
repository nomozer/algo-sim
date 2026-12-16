# -*- coding: utf-8 -*-
"""Cycle 4 Step 4.1: Build Independent Fresh Structural Corpus (`C1`-`C9`, 48 cases) & Pre-Eval Candidate Lock.

ZERO `DynamicConstructionPlanner` calls anywhere in construction, ground-truth computation, or overlap checks.
All positive answers are computed via closed-form analytical exact math (`Fraction` / `Radical`) AND cross-checked
against the independent coordinate/Gram kernel oracle (`BG.verify_spec_with_independent_oracle`) or exact
curved/sphere witness formulas (`GCF`). Zero-overlap is enforced across 10 axes against all 13+ historical corpora
and SS1 Phase 4's 95 verified records.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import csisv_common as CS  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
import build_gce_fresh_cross_domain_corpus as GCF  # noqa: E402
import build_sgcci_confirmatory_rel98_corpus as BRE  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.geometry import curved as CV, exact as E, metric as M, radical as RD  # noqa: E402


def _fmt_rad_frac(num: Fraction) -> str:
    """Format sqrt(num) where num > 0 as canonical string."""
    val = RD.sqrt_rational(num)
    return BG._fmt_exact_number_str(val)


def _fmt_qty(val: Fraction | RD.Radical, dim: int, unit: str = "a") -> str:
    return GCF._fmt_unit_exact(val, dim, unit)


def _norm_vec_plane_d2(p0: E.Point3, a: E.Point3, b: E.Point3, c: E.Point3, gmat: tuple[tuple[Fraction, ...], ...]) -> Fraction:
    """Closed-form Gram-metric squared distance from p0 to plane(a, b, c) without planner."""
    u = b - a
    v = c - a
    w = p0 - a
    def dot(x: E.Vec3, y: E.Vec3) -> Fraction:
        xv = (x.x, x.y, x.z)
        yv = (y.x, y.y, y.z)
        return sum(gmat[i][j] * xv[i] * yv[j] for i in range(3) for j in range(3))
    guu = dot(u, u)
    guv = dot(u, v)
    gvv = dot(v, v)
    gwu = dot(w, u)
    gwv = dot(w, v)
    gww = dot(w, w)
    det_uv = guu * gvv - guv * guv
    alpha = (gwu * gvv - gwv * guv) / det_uv
    beta = (guu * gwv - guv * gwu) / det_uv
    perp = w - u.scale(alpha) - v.scale(beta)
    return dot(perp, perp)


def _id_g() -> tuple[tuple[Fraction, ...], ...]:
    return (
        (Fraction(1), Fraction(0), Fraction(0)),
        (Fraction(0), Fraction(1), Fraction(0)),
        (Fraction(0), Fraction(0), Fraction(1)),
    )


def hydrate_csisv_spec(sp: dict[str, Any]) -> dict[str, Any]:
    """Hydrate any CSISV spec (poly/custom/cycle3/curved/typed_fact_next_v2) into runnable planner item."""
    if sp.get("spec_kind") == "typed_fact_next_v2":
        br = bridge_verified_facts_to_construction_input(
            case_id=sp["problem_id"],
            problem_text=sp["problem_text"],
            raw_facts_payload=sp["verified_typed_facts"],
        )
        return {
            "case_id": sp["problem_id"],
            "cohort": sp["cohort"],
            "cluster_id": sp["cluster_id"],
            "problem_text": sp["problem_text"],
            "frame": br.frame,
            "goal_specs": tuple(br.goal_specs or ()),
            "bridge_accepted": bool(br.accepted),
            "bridge_code": br.source_gate_code,
            "expected_positive": bool(sp.get("is_positive", True)),
            "expected_negative": bool(sp.get("expected_negative", False)),
            "expected_bridge_refusal": bool(sp.get("expected_bridge_refusal", False)),
            "analytic_answers": sp.get("_analytic_answers", []),
        }
    it = BG.hydrate_agci_spec(sp)
    it["cohort"] = sp["cohort"]
    it["cluster_id"] = sp["cluster_id"]
    it["problem_text"] = sp.get("problem_text") or sp.get("problem_text_vi") or it["frame"].problem_text
    it["expected_positive"] = bool(sp.get("is_positive", True))
    it["expected_negative"] = bool(sp.get("expected_negative", False))
    it["expected_bridge_refusal"] = False
    it["analytic_answers"] = sp.get("_analytic_answers", [])
    return it


def _build_cohorts() -> dict[str, list[dict[str, Any]]]:
    cohorts: dict[str, list[dict[str, Any]]] = {}
    idg = _id_g()

    # ── C1: Oblique & Non-Standard Polyhedra (5 pos) ─────────────────────────────────────────────
    c1 = []
    # C1_01: Oblique rect pyr dist E -> (KFG)
    lx, ly, h, ox, oy = 179, 191, 197, 17, 23
    d2 = Fraction((lx * h) ** 2, h * h + (lx - ox) ** 2)
    c1.append(BG._rect_pyr(
        "CSISV_C1_OBLPYR_01", "csisv_fresh", lx, ly, h, ox, oy,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "C1_oblique",
        problem_text_vi=f"Hình chóp xiên K.EFGH đáy chữ nhật EF={lx}a, FG={ly}a, đỉnh K lệch trục ({ox}a,{oy}a,{h}a); tính d(E,(KFG)).",
        extra_meta={"cohort": "C1_oblique_polyhedra", "cluster_id": "C1_obl_pyr_dpp", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
    ))
    # C1_02: Oblique tri pyr volume
    a, b, h, ox, oy = 181, 193, 199, 29, 31
    vol = Fraction(a * b * h, 6)
    c1.append(BG._tri_pyr(
        "CSISV_C1_OBLTRI_02", "csisv_fresh", a, b, h, ox, oy,
        [{"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"}],
        "C1_oblique",
        problem_text_vi=f"Tứ diện xiên T.UVW đáy vuông tại U với UV={a}a, UW={b}a, chiều cao {h}a, lệch ({ox}a,{oy}a); tính thể tích.",
        extra_meta={"cohort": "C1_oblique_polyhedra", "cluster_id": "C1_obl_tri_vol", "is_positive": True, "_analytic_answers": [_fmt_qty(vol, 3, "a")]},
    ))
    # C1_03: Oblique rect prism distance_planes bases
    lx, ly, h, sx, sy = 181, 197, 211, 19, 29
    c1.append(BG._rect_prism(
        "CSISV_C1_OBLPRI_03", "csisv_fresh", lx, ly, h, sx, sy,
        [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}],
        "C1_oblique",
        problem_text_vi=f"Lăng trụ xiên PQRS.P'Q'R'S' đáy {lx}a x {ly}a, chiều cao {h}a, xiên ({sx}a,{sy}a); tính d((PQR),(P'Q'R')).",
        extra_meta={"cohort": "C1_oblique_polyhedra", "cluster_id": "C1_obl_pri_dp", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(h), 1, "a")]},
    ))
    # C1_04: Oblique tri prism distance_point_plane
    a, b, h, sx, sy = 193, 211, 223, 17, 23
    d2 = Fraction((b * h) ** 2, h * h + sy * sy)
    c1.append(BG._tri_prism(
        "CSISV_C1_OBLTPR_04", "csisv_fresh", a, b, h, sx, sy,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["M'", "N", "M"]}, "length_unit": "a"}],
        "C1_oblique",
        problem_text_vi=f"Lăng trụ tam giác xiên MNP.M'N'P' với MN={a}a, NP={b}a, h={h}a, xiên ({sx}a,{sy}a); tính d(P,(M'NM)).",
        extra_meta={"cohort": "C1_oblique_polyhedra", "cluster_id": "C1_obl_tpr_dpp", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
    ))
    # C1_05: Oblique rect pyr angle_plane_plane
    lx, ly, h, ox, oy = 197, 223, 227, 13, 19
    cos2 = Fraction((lx - ox) ** 2, h * h + (lx - ox) ** 2)
    c1.append(BG._rect_pyr(
        "CSISV_C1_OBLANG_05", "csisv_fresh", lx, ly, h, ox, oy,
        [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
        "C1_oblique",
        problem_text_vi=f"Chóp K.EFGH đáy {lx}a x {ly}a, K=({ox}a,{oy}a,{h}a); tính góc giữa (KFG) và (EFG).",
        extra_meta={"cohort": "C1_oblique_polyhedra", "cluster_id": "C1_obl_ang", "is_positive": True, "_analytic_answers": [f"cos²={BG._fmt_exact_number_str(cos2)}"]},
    ))
    cohorts["C1_oblique_polyhedra"] = c1

    # ── C2: Deep Multi-Step Auxiliary Construction Chains (5 pos) ───────────────────────────────────
    c2 = []
    for k, (lx, ly, h) in enumerate([(193, 211, 229), (197, 223, 233)], start=1):
        # Midpoint M of KF, plane through M parallel to (EFG) cuts at z = h/2 -> section area = lx * ly / 4
        ar = Fraction(lx * ly, 4)
        c2.append(BG._rect_pyr(
            f"CSISV_C2_PARSEC_0{k}", "csisv_fresh", lx, ly, h, 7 + 2 * k, 11,
            [{"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"}],
            "C2_deep",
            pending=[
                BG._pend("p_m", "op.midpoint_segment", "M", {"a": "K", "b": "F"}),
                BG._pend("p_par", "op.plane_through_point_parallel_plane", "pl_par", {"point": "M", "plane": ["E", "F", "G"]}),
            ],
            problem_text_vi=f"Chóp K.EFGH ({lx}a,{ly}a,{h}a), trung điểm M của KF, mặt phẳng qua M song song (EFG); tính diện tích thiết diện.",
            extra_meta={"cohort": "C2_deep_auxiliary_chains", "cluster_id": f"C2_parsec_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(ar, 2, "a")]},
        ))
    # C2_03, C2_04: Midpoint M of KE + ratio N on FG -> distance(M, (KNH))
    for k, (lx, ly, h) in enumerate([(199, 227, 239), (211, 229, 241)], start=3):
        pK, pE, pF, pG, pH = E.Vec3(Fraction(5), Fraction(7), Fraction(h)), E.Vec3(0, 0, 0), E.Vec3(lx, 0, 0), E.Vec3(lx, ly, 0), E.Vec3(0, ly, 0)
        pM = E.Vec3((pK.x + pE.x) / 2, (pK.y + pE.y) / 2, (pK.z + pE.z) / 2)
        pN = E.Vec3(Fraction(lx), Fraction(ly, 3), Fraction(0))
        d2m = _norm_vec_plane_d2(pM, pK, pN, pH, idg)
        c2.append(BG._rect_pyr(
            f"CSISV_C2_DEEPPT_0{k}", "csisv_fresh", lx, ly, h, 5, 7,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "N", "H"]}, "length_unit": "a"}],
            "C2_deep",
            pending=[
                BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
                BG._pend("p2", "op.divide_segment_ratio", "N", {"a": "F", "b": "G"}, {"ratio": "1/3"}),
            ],
            problem_text_vi=f"Chóp K.EFGH ({lx}a,{ly}a,{h}a), M trung điểm KE, N trên FG với FN=FG/3; tính d(M,(KNH)).",
            extra_meta={"cohort": "C2_deep_auxiliary_chains", "cluster_id": f"C2_deeppt_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2m), 1, "a")]},
        ))
    # C2_05: Skew lines on right triangular pyramid T.UVW with ox=0, oy=0 -> d(T, UW) or d(TV, UW)
    # Wait: distance_skew_lines(line1=[T,V], line2=[M, W]) on rect_pyr? Direct d(KF, EH) with ox=oy=0 is classic perpendicular transfer, OR skew d(K'Q, RS) on prism!
    lx, ly, h = 211, 227, 239
    # In rect prism lx,ly,h right: line P'Q (P'=(0,0,h), Q=(lx,0,0)) and RS (R=(lx,ly,0), S=(0,ly,0)) lie in parallel planes y=0 and y=ly! Distance = ly!
    c2.append(BG._rect_prism(
        "CSISV_C2_SKEWPAR_05", "csisv_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"}],
        "C2_deep",
        problem_text_vi=f"Hình hộp chữ nhật PQRS.P'Q'R'S' ({lx}a,{ly}a,{h}a); tính khoảng cách hai đường chéo nhau P'Q và RS.",
        extra_meta={"cohort": "C2_deep_auxiliary_chains", "cluster_id": "C2_skewpar", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(ly), 1, "a")]},
    ))
    cohorts["C2_deep_auxiliary_chains"] = c2

    # ── C3: Coupled Multi-Goal Problems (5 pos) ────────────────────────────────────────────────────
    c3 = []
    for k, (lx, ly, h) in enumerate([(199, 223, 241), (211, 229, 251)], start=1):
        d2 = Fraction((lx * h) ** 2, h * h + lx * lx)
        cos2 = Fraction(lx * lx, h * h + lx * lx)
        vol = Fraction(lx * ly * h, 3)
        c3.append(BG._rect_pyr(
            f"CSISV_C3_MGPYR_0{k}", "csisv_fresh", lx, ly, h, 0, 0,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
            "C3_multigoal",
            problem_text_vi=f"Chóp K.EFGH đáy chữ nhật ({lx}a,{ly}a), KE={h}a vuông đáy; tính d(E,(KFG)), góc ((KFG),(EFG)) và V.",
            extra_meta={
                "cohort": "C3_coupled_multigoal",
                "cluster_id": f"C3_mgpyr_{k}",
                "is_positive": True,
                "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a"), f"cos²={BG._fmt_exact_number_str(cos2)}", _fmt_qty(vol, 3, "a")],
            },
        ))
    for k, (lx, ly, h) in enumerate([(181, 227, 239), (191, 233, 257)], start=3):
        # Right rect prism: d(P'Q, RS) = ly, d((PQR),(P'Q'R')) = h, section_area((P'QS))
        pP_, pQ, pS = E.Vec3(0, 0, h), E.Vec3(lx, 0, 0), E.Vec3(0, ly, 0)
        v1 = pQ - pP_
        v2 = pS - pP_
        cp = v1.cross(v2)
        area_tri_sq = Fraction(cp.x * cp.x + cp.y * cp.y + cp.z * cp.z, 4)
        c3.append(BG._rect_prism(
            f"CSISV_C3_MGPRI_0{k}", "csisv_fresh", lx, ly, h, 0, 0,
            [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
            ],
            "C3_multigoal",
            problem_text_vi=f"Hình hộp chữ nhật PQRS.P'Q'R'S' ({lx}a,{ly}a,{h}a); tính d(P'Q,RS), d((PQR),(P'Q'R')) và S(P'QS).",
            extra_meta={
                "cohort": "C3_coupled_multigoal",
                "cluster_id": f"C3_mgpri_{k}",
                "is_positive": True,
                "_analytic_answers": [_fmt_qty(Fraction(ly), 1, "a"), _fmt_qty(Fraction(h), 1, "a"), _fmt_qty(RD.sqrt_rational(area_tri_sq), 2, "a")],
            },
        ))
    # C3_05: Hexagonal prism multi-goal
    r_hex, h_hex = 59, 107
    # Using AGCI _hex_prism base vertices (2r,0),(r,2r),(-r,2r),(-2r,0),(-r,-2r),(r,-2r) -> area = 12 * r^2
    d_pt_abf = _norm_vec_plane_d2(E.Vec3(-2 * r_hex, 0, 0), E.Vec3(2 * r_hex, 0, h_hex), E.Vec3(r_hex, 2 * r_hex, 0), E.Vec3(r_hex, -2 * r_hex, 0), idg)
    sin2_line = Fraction(h_hex * h_hex, (4 * r_hex) ** 2 + h_hex * h_hex)
    c3.append(BG._hex_prism(
        "CSISV_C3_MGHEX_05", "csisv_fresh", r_hex, h_hex, 0, 0,
        [
            {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
        ],
        "C3_multigoal",
        problem_text_vi=f"Lăng trụ đứng lục giác ABCDEF.A'B'C'D'E'F' tỉ lệ r={r_hex}a, cao {h_hex}a; tính d(D,(A'BF)) và góc(A'D,(ABC)).",
        extra_meta={
            "cohort": "C3_coupled_multigoal",
            "cluster_id": "C3_mghex",
            "is_positive": True,
            "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d_pt_abf), 1, "a"), f"cos²={BG._fmt_exact_number_str(Fraction(1) - sin2_line)}"],
        },
    ))
    cohorts["C3_coupled_multigoal"] = c3

    # ── C4: Multi-Strategy Method Families (5 pos) ─────────────────────────────────────────────────
    c4 = []
    for k, (lx, ly, h) in enumerate([(229, 229, 251), (239, 239, 263), (241, 257, 269)], start=1):
        d2 = Fraction((lx * h) ** 2, h * h + lx * lx)
        c4.append(BG._rect_pyr(
            f"CSISV_C4_MSPYR_0{k}", "csisv_fresh", lx, ly, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
            "C4_multistrategy",
            problem_text_vi=f"Chóp K.EFGH đáy {lx}a x {ly}a, KE={h}a vuông đáy; dựng và tính d(E,(KFG)) bằng nhiều hướng khác nhau.",
            extra_meta={"cohort": "C4_multistrategy_families", "cluster_id": f"C4_mspyr_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
        ))
    for k, (lx, ly, h) in enumerate([(227, 241, 269), (233, 251, 271)], start=4):
        d2 = Fraction((lx * ly * h) ** 2, lx * lx * ly * ly + h * h * (lx * lx + ly * ly))
        c4.append(BG._rect_prism(
            f"CSISV_C4_MSPRI_0{k}", "csisv_fresh", lx, ly, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"}],
            "C4_multistrategy",
            problem_text_vi=f"Hình hộp chữ nhật PQRS.P'Q'R'S' ({lx}a,{ly}a,{h}a); tính d(R,(P'QS)) theo nhiều phương pháp.",
            extra_meta={"cohort": "C4_multistrategy_families", "cluster_id": f"C4_mspri_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2), 1, "a")]},
        ))
    cohorts["C4_multistrategy_families"] = c4

    # ── C5: Hosted Polyhedron-Sphere & Sphere Plane Sections (5 pos) ───────────────────────────────
    c5 = []
    # C5_01: Circumsphere right rect pyr: R = sqrt(lx^2 + ly^2 + h^2) / 2
    lx, ly, h = 193, 211, 223
    r2_c1 = Fraction(lx * lx + ly * ly + h * h, 4)
    c5.append(BG._rect_pyr(
        "CSISV_C5_CIRCPYR_01", "csisv_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
        "C5_sphere",
        problem_text_vi=f"Chóp K.EFGH đáy chữ nhật ({lx}a,{ly}a), KE={h}a vuông đáy; tính bán kính mặt cầu ngoại tiếp.",
        extra_meta={"cohort": "C5_hosted_sphere_sections", "cluster_id": "C5_circ_pyr", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(r2_c1), 1, "a")]},
    ))
    # C5_02: Circumsphere right prism surface area = 4*pi*R^2 = pi*(lx^2 + ly^2 + h^2)
    lx, ly, h = 197, 229, 239
    c5.append(BG._rect_prism(
        "CSISV_C5_CIRCPRI_02", "csisv_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "circumscribed_sphere_surface_area", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}],
        "C5_sphere",
        problem_text_vi=f"Hình hộp chữ nhật ({lx}a,{ly}a,{h}a); tính diện tích mặt cầu ngoại tiếp.",
        extra_meta={"cohort": "C5_hosted_sphere_sections", "cluster_id": "C5_circ_pri", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.multiply(Fraction(lx * lx + ly * ly + h * h), CV.PI), 2, "a")]},
    ))
    # C5_03: Regular square pyramid inscribed sphere (hv=132, azv=85 -> 132^2+85^2=157^2)
    hv, azv = 132, 85
    r_ins = Fraction(hv * azv, hv + 157)
    c5.append({
        "problem_id": "CSISV_C5_INSPH_03",
        "spec_kind": "cycle3",
        "split": "csisv_fresh",
        "family": "CSISV_C5_INSPH",
        "stratum": "C5_sphere",
        "cohort": "C5_hosted_sphere_sections",
        "cluster_id": "C5_insph",
        "kind": "H3_insphere",
        "solid_name": "S.ABCD",
        "base": ["A", "B", "C", "D"],
        "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
        "verts_order": ["S", "A", "B", "C", "D"],
        "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        "goal_kind": "inscribed_sphere_radius",
        "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
        "problem_text": f"Hình chóp tứ giác đều S.ABCD cạnh đáy {2*hv}a, chiều cao {azv}a; tính bán kính mặt cầu nội tiếp.",
        "is_positive": True,
        "_analytic_answers": [_fmt_qty(r_ins, 1, "a")],
    })
    # C5_04 & C5_05: Sphere-plane sections via fresh Pythagorean R^2 - d^2
    c5_04 = CT._make_sphere_plane_spec(
        "CSISV_C5_SPHSEC_04", "CSISV_C5_SPHSEC", center=(17, 29, 37), r2=85 * 85,
        planes={"pl_cut": [(17, 29, 73), (27, 29, 73), (17, 41, 73)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius",
    ) | {"split": "csisv_fresh", "stratum": "C5_sphere", "cohort": "C5_hosted_sphere_sections", "cluster_id": "C5_sphsec_1", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(77), 1, "a")]}
    c5_05 = CT._make_sphere_plane_spec(
        "CSISV_C5_SPHSEC_05", "CSISV_C5_SPHSEC", center=(19, 23, 31), r2=97 * 97,
        planes={"pl_cut": [(19, 23, 96), (31, 23, 96), (19, 37, 96)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_area",
    ) | {"split": "csisv_fresh", "stratum": "C5_sphere", "cohort": "C5_hosted_sphere_sections", "cluster_id": "C5_sphsec_2", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.multiply(Fraction(72 * 72), CV.PI), 2, "a")]}
    c5.extend([c5_04, c5_05])
    cohorts["C5_hosted_sphere_sections"] = c5

    # ── C6: Curved Solids, Curved Sections, Derived Cones & Cone Spheres (6 pos via TypedFactNext) ──
    def _cone_sec(pid: str, r: int, h: int, k_str: str) -> dict[str, Any]:
        k = Fraction(k_str)
        qs = f"Cho hình nón (N9) đỉnh S, tâm đáy O, bán kính đáy R = {r} và chiều cao SO = {h}."
        qsec = f"Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ {k_str} tính từ đỉnh S cắt hình nón theo một đường tròn."
        qg = "Tính diện tích thiết diện."
        r_s = k * Fraction(r)
        return GCF._tfn_payload(
            pid=pid, stratum="C6_curved", family="CSISV_C6_CSEC",
            problem_text=f"{qs} {qsec} {qg}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N9)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": str(r), "height": str(h)}],
            premises=[], derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": k_str, "section_shape": "circle", "quote": qsec}],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": qg}],
            oracle_answers={"q1": _fmt_qty(RD.multiply(r_s * r_s, CV.PI), 2, "1")},
            applicability="derived_object_construction_problem", witness_formula=f"k={k}, r_sec={r_s}", validity_domain="0<k<1",
        ) | {"cohort": "C6_curved_derived_solids", "cluster_id": pid, "_analytic_answers": [_fmt_qty(RD.multiply(r_s * r_s, CV.PI), 2, "1")]}

    def _der_cone(pid: str, r: int, h: int, k_str: str, mode: str) -> dict[str, Any]:
        k = Fraction(k_str)
        qs = f"Cho hình nón (N10) đỉnh S, tâm đáy O, bán kính đáy R = {r} và chiều cao SO = {h}."
        qsec = f"Mặt phẳng (Q) song song với đáy và cắt trục SO theo tỉ lệ {k_str} tính từ đỉnh S cắt hình nón theo một đường tròn."
        qder = "Mặt phẳng (Q) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."
        if mode == "ratio":
            qg = "Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."
            mg = {"goal_id": "q1", "kind": "volume_ratio", "numerator_solid_id": "kn", "denominator_solid_id": "s1", "quote": qg}
            ans = _fmt_qty(k ** 3, 0, "1")
        else:
            qg = "Tính thể tích khối nón cụt."
            mg = {"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "s1", "cut_solid_id": "kn", "quote": qg}
            ans = _fmt_qty(RD.multiply((Fraction(1) - k ** 3) * Fraction(r * r * h, 3), CV.PI), 3, "1")
        return GCF._tfn_payload(
            pid=pid, stratum="C6_curved", family="CSISV_C6_DER",
            problem_text=f"{qs} {qsec} {qder} {qg}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N10)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": str(r), "height": str(h)}],
            premises=[], derived_sections=[{"section_id": "td", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": k_str, "section_shape": "circle", "quote": qsec}],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec}, {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "s1", "target_section_id": "td", "apex_ref": "S", "quote": qder}],
            math_goals=[mg], oracle_answers={"q1": ans},
            applicability="derived_object_construction_problem", witness_formula=f"k={k}", validity_domain="0<k<1",
        ) | {"cohort": "C6_curved_derived_solids", "cluster_id": pid, "_analytic_answers": [ans]}

    def _cone_sph(pid: str, r: int, h: int, gtype: str) -> dict[str, Any]:
        qs = f"Cho hình nón đỉnh S, tâm đáy O, R = {r}a, chiều cao SO = {h}a."
        qsph = "Gọi (I) là mặt cầu tâm I ngoại tiếp hình nón S.O."
        R_sph = Fraction(r * r + h * h, 2 * h)
        if gtype == "radius":
            qg = "Tính bán kính mặt cầu (I)."
            ans = _fmt_qty(R_sph, 1, "a")
        else:
            qg = "Tính diện tích mặt cầu (I)."
            ans = _fmt_qty(RD.multiply(Fraction(4) * R_sph * R_sph, CV.PI), 2, "a")
        return GCF._tfn_payload(
            pid=pid, stratum="C6_curved", family="CSISV_C6_CONESPH",
            problem_text=f"{qs} {qsph} {qg}", length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": qs, "center": "O", "apex_or_top": "S", "radius": f"{r}a", "height": f"{h}a"}, {"solid_id": "sph", "solid_type": "sphere", "notation": "(I)", "circumscribes": "s1", "quote": qsph, "center": "I"}],
            premises=[], derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": qsph}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": gtype, "solid_id": "sph", "target": {"solid": "sph"}, "quote": qg}],
            oracle_answers={"q1": ans}, applicability="geometric_construction_problem",
            witness_formula=f"R=({r}^2+{h}^2)/(2*{h})", validity_domain="r>0,h>0",
        ) | {"cohort": "C6_curved_derived_solids", "cluster_id": pid, "_analytic_answers": [ans]}

    # C6_06: Axial section of cylinder
    cyl_r, cyl_h = 37, 43
    cyl_spec = CT._make_curved_solid_spec(
        "CSISV_C6_CYLAX_06", "CSISV_C6_CYL", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, cyl_h),
        r2=cyl_r * cyl_r, planes={"pl_cut": [(0, -cyl_r, 0), (0, cyl_r, 0), (0, -cyl_r, cyl_h)]}, target_plane="pl_cut", goal_kind="curved_section_area",
    ) | {"split": "csisv_fresh", "stratum": "C6_curved", "cohort": "C6_curved_derived_solids", "cluster_id": "C6_cylax", "is_positive": True, "_analytic_answers": [_fmt_qty(Fraction(2 * cyl_r * cyl_h), 2, "a")]}

    cohorts["C6_curved_derived_solids"] = [
        _cone_sec("CSISV_C6_CSEC_01", 33, 44, "3/11"),
        _der_cone("CSISV_C6_VRAT_02", 28, 49, "4/7", "ratio"),
        _der_cone("CSISV_C6_RESV_03", 25, 45, "3/5", "residual"),
        _cone_sph("CSISV_C6_SPH_R_04", 13, 84, "radius"),
        _cone_sph("CSISV_C6_SPH_A_05", 20, 21, "area"),
        cyl_spec,
    ]

    # ── C7: Non-Orthogonal & Metric-Chart Coordinate Systems (5 pos) ───────────────────────────────
    c7 = []
    gm_defs = [
        ([["4", "1", "0"], ["1", "4", "0"], ["0", "0", "4"]], 7, 11, 13),
        ([["4", "1", "1"], ["1", "9", "1"], ["1", "1", "4"]], 7, 13, 19),
        ([["9", "2", "0"], ["2", "9", "0"], ["0", "0", "4"]], 11, 13, 17),
        ([["4", "1", "0"], ["1", "9", "2"], ["0", "2", "9"]], 11, 17, 23),
        ([["9", "3", "0"], ["3", "9", "0"], ["0", "0", "9"]], 13, 17, 23),
    ]
    for k, (gm, a, b, h) in enumerate(gm_defs, start=1):
        gmat = tuple(tuple(Fraction(x) for x in r) for r in gm)
        d2g = _norm_vec_plane_d2(E.Vec3(0, 0, 0), E.Vec3(0, 0, h), E.Vec3(a, 0, 0), E.Vec3(0, b, 0), gmat)
        c7.append(BG._tri_pyr(
            f"CSISV_C7_GRAM_0{k}", "csisv_fresh", a, b, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
            "C7_metric", metric_strs=gm,
            problem_text_vi=f"Chóp tam giác T.UVW trong hệ cơ sở Gram phi trực giao #{k} ({a}a,{b}a,{h}a); tính d(U,(TVW)).",
            extra_meta={"cohort": "C7_metric_chart_nonorth_isometric", "cluster_id": f"C7_gram_{k}", "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2g), 1, "a")]},
        ))
    cohorts["C7_metric_chart_nonorth_isometric"] = c7

    # ── C8: Invariance Transforms (Scale k=5, Isometric SO(3), Vertex Permutation — 6 pos = 3 pairs) ──
    c8 = []
    # Pair 1: Scale k=5
    lx, ly, h = 179, 193, 227
    d2_s1 = Fraction((lx * h) ** 2, h * h + lx * lx)
    c8.append(BG._rect_pyr(
        "CSISV_C8_SCALE_BASE", "csisv_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "C8_invariance",
        extra_meta={"cohort": "C8_invariance_transforms", "cluster_id": "C8_scale_pair", "is_invariance_twin": False, "is_positive": True, "_analytic_answers": [_fmt_qty(RD.sqrt_rational(d2_s1), 1, "a")]},
    ))
    c8.append(BG._rect_pyr(
        "CSISV_C8_SCALE_X5", "csisv_fresh", 5 * lx, 5 * ly, 5 * h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "C8_invariance",
        extra_meta={"cohort": "C8_invariance_transforms", "cluster_id": "C8_scale_pair", "is_invariance_twin": True, "invariance_anchor": "CSISV_C8_SCALE_BASE", "scale_factor": 5, "is_positive": True, "_analytic_answers": [_fmt_qty(RD.times_rational(RD.sqrt_rational(d2_s1), Fraction(5)), 1, "a")]},
    ))
    # Pair 2: Isometric Rotation (3/5, 4/5) on tri pyramid
    a, b, h = 181, 199, 233
    d2_r = _norm_vec_plane_d2(E.Vec3(0, 0, 0), E.Vec3(0, 0, h), E.Vec3(a, 0, 0), E.Vec3(0, b, 0), idg)
    ans_r = _fmt_qty(RD.sqrt_rational(d2_r), 1, "a")
    c8.append(BG._tri_pyr(
        "CSISV_C8_ISO_BASE", "csisv_fresh", a, b, h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        "C8_invariance",
        extra_meta={"cohort": "C8_invariance_transforms", "cluster_id": "C8_iso_pair", "is_invariance_twin": False, "is_positive": True, "_analytic_answers": [ans_r]},
    ))
    def _rot_xy(p: tuple[int, int, int]) -> list[str]:
        x, y, z = Fraction(p[0]), Fraction(p[1]), Fraction(p[2])
        xr = Fraction(3, 5) * x - Fraction(4, 5) * y
        yr = Fraction(4, 5) * x + Fraction(3, 5) * y
        return [str(xr), str(yr), str(z)]
    c8.append(BG._cf_poly(
        "CSISV_C8_ISO_ROT345", "csisv_fresh", "CSISV_ISO_ROT", "C8_invariance",
        {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]},
        {"T": _rot_xy((0, 0, h)), "U": _rot_xy((0, 0, 0)), "V": _rot_xy((a, 0, 0)), "W": _rot_xy((0, b, 0))},
        [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
        extra_meta={"cohort": "C8_invariance_transforms", "cluster_id": "C8_iso_pair", "is_invariance_twin": True, "invariance_anchor": "CSISV_C8_ISO_BASE", "scale_factor": 1, "is_positive": True, "_analytic_answers": [ans_r]},
    ))
    # Pair 3: Vertex relabeling permutation (K->S, E->A, F->B, G->C, H->D)
    lx, ly, h = 191, 223, 251
    d2_rel = Fraction((lx * h) ** 2, h * h + lx * lx)
    ans_rel = _fmt_qty(RD.sqrt_rational(d2_rel), 1, "a")
    c8.append(BG._rect_pyr(
        "CSISV_C8_RELABEL_BASE", "csisv_fresh", lx, ly, h, 0, 0,
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        "C8_invariance",
        extra_meta={"cohort": "C8_invariance_transforms", "cluster_id": "C8_relabel_pair", "is_invariance_twin": False, "is_positive": True, "_analytic_answers": [ans_rel]},
    ))
    c8.append(BG._cf_poly(
        "CSISV_C8_RELABEL_PERM", "csisv_fresh", "CSISV_RELABEL", "C8_invariance",
        {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
        {"S": [0, 0, h], "A": [0, 0, 0], "B": [lx, 0, 0], "C": [lx, ly, 0], "D": [0, ly, 0]},
        [{"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"}],
        extra_meta={"cohort": "C8_invariance_transforms", "cluster_id": "C8_relabel_pair", "is_invariance_twin": True, "invariance_anchor": "CSISV_C8_RELABEL_BASE", "scale_factor": 1, "is_positive": True, "_analytic_answers": [ans_rel]},
    ))
    cohorts["C8_invariance_transforms"] = c8

    # ── C9: Negative, Contradictory, Missing-Data & Degenerate Controls (6 neg) ────────────────────
    c9 = [
        CT._make_sphere_plane_spec("CSISV_C9_NEG_SPH_DISJ", "CSISV_NEG", center=(11, 13, 17), r2=100, planes={"pl_cut": [(11, 13, 99), (23, 13, 99), (11, 29, 99)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "csisv_fresh", "stratum": "C9_negative", "cohort": "C9_negative_fail_closed", "cluster_id": "C9_neg1", "is_positive": False, "expected_negative": True},
        CT._make_curved_solid_spec("CSISV_C9_NEG_CONE_DISJ", "CSISV_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 31), r2=169, planes={"pl_cut": [(61, 0, 0), (61, 7, 0), (61, 0, 11)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "csisv_fresh", "stratum": "C9_negative", "cohort": "C9_negative_fail_closed", "cluster_id": "C9_neg2", "is_positive": False, "expected_negative": True},
        CT._make_sphere_plane_spec("CSISV_C9_NEG_TAN_CIRC", "CSISV_NEG", center=(0, 0, 41), r2=41 * 41, planes={"pl_cut": [(0, 0, 0), (7, 0, 0), (0, 11, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "csisv_fresh", "stratum": "C9_negative", "cohort": "C9_negative_fail_closed", "cluster_id": "C9_neg3", "is_positive": False, "expected_negative": True},
        BG._rect_prism("CSISV_C9_NEG_PAR_INT", "csisv_fresh", 179, 193, 211, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "C9_negative", expected_negative=True, extra_meta={"cohort": "C9_negative_fail_closed", "cluster_id": "C9_neg4", "is_positive": False}),
        BG._rect_prism("CSISV_C9_NEG_NOINSPH", "csisv_fresh", 181, 197, 223, 0, 0, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "C9_negative", expected_negative=True, extra_meta={"cohort": "C9_negative_fail_closed", "cluster_id": "C9_neg5", "is_positive": False}),
        GCF._tfn_payload(
            pid="CSISV_C9_NEG_NONPOS_RAD", stratum="C9_negative", family="CSISV_C9_NONPOS",
            problem_text="Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 0 và chiều cao SO = 19. Tính thể tích khối nón.",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": "Cho hình nón đỉnh S, tâm đáy O, bán kính đáy R = 0 và chiều cao SO = 19.", "center": "O", "apex_or_top": "S", "radius": "0", "height": "19"}],
            premises=[], derived_sections=[], simulation_goals=[],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid": "s1"}, "quote": "Tính thể tích khối nón."}],
            oracle_answers={}, applicability="invalid_nonpositive", witness_formula="R=0 invalid", validity_domain="R>0",
            expected_positive=False, expected_bridge_refusal=True,
        ) | {"cohort": "C9_negative_fail_closed", "cluster_id": "C9_neg6"},
    ]
    cohorts["C9_negative_fail_closed"] = c9
    return cohorts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lock", action="store_true", help="Write CSISV_CANDIDATE_LOCK.json binding current code HEAD & fresh corpus.")
    args = ap.parse_args(argv)

    dirs = CS.make_run_dirs()
    # Load provenance index (13 historical corpora + SS1)
    from run_csisv_cycle2_model2_research import build_provenance_and_split_audit
    _, raw_idx = build_provenance_and_split_audit()

    cohorts = _build_cohorts()
    all_specs = [sp for arr in cohorts.values() for sp in arr]

    # Independent oracle cross-validation + 10-axis overlap verification (ZERO DynamicConstructionPlanner calls!)
    seen_ids = set(raw_idx["ids"])
    seen_txt = set(raw_idx["texts"])
    seen_ntxt = set(raw_idx["norm_texts"])
    seen_ex = set(raw_idx["exact_sigs"])
    seen_nm = set(raw_idx["norm_sigs"])
    seen_tfs = set(raw_idx["tf_sigs"])
    overlap_10 = {
        "case_id": 0, "original_text": 0, "normalized_text": 0,
        "exact_geom_sig_hist": 0, "exact_geom_sig_intra_non_c8": 0,
        "norm_geom_sig_hist": 0, "norm_geom_sig_intra_non_c8": 0,
        "typed_fact_sig": 0, "ss1_record": 0, "intra_dup_id": 0, "oracle_discrepancy": 0,
    }
    c8_expected_twin_sig_matches = {"exact_geom_sig": 0, "norm_geom_sig": 0}
    oracle_checks = 0
    for sp in all_specs:
        pid = sp["problem_id"]
        it = hydrate_csisv_spec(sp)
        pt = str(it.get("problem_text") or "")
        nt = GCF._norm_text(pt)
        if pid in seen_ids:
            overlap_10["case_id"] += 1
        if pt and pt in seen_txt:
            overlap_10["original_text"] += 1
        if nt and nt in seen_ntxt:
            overlap_10["normalized_text"] += 1

        if sp.get("spec_kind") == "typed_fact_next_v2":
            tfs = sp.get("_typed_fact_sig") or ""
            if tfs in seen_tfs:
                overlap_10["typed_fact_sig"] += 1
            seen_tfs.add(tfs)
            if sp.get("expected_bridge_refusal"):
                assert not it["bridge_accepted"], f"Expected bridge refusal on {pid}"
            else:
                assert it["bridge_accepted"] and it["frame"] is not None and not it["frame"].error_code
                es, ns = GCF._canon_geom_sigs_for_audit(it["frame"], it["goal_specs"])
                if es in raw_idx["exact_sigs"]:
                    overlap_10["exact_geom_sig_hist"] += 1
                elif es in seen_ex:
                    if sp.get("is_invariance_twin"):
                        c8_expected_twin_sig_matches["exact_geom_sig"] += 1
                    else:
                        overlap_10["exact_geom_sig_intra_non_c8"] += 1
                if ns in raw_idx["norm_sigs"]:
                    overlap_10["norm_geom_sig_hist"] += 1
                elif ns in seen_nm:
                    if sp.get("is_invariance_twin"):
                        c8_expected_twin_sig_matches["norm_geom_sig"] += 1
                    else:
                        overlap_10["norm_geom_sig_intra_non_c8"] += 1
                seen_ex.add(es); seen_nm.add(ns)
        else:
            es, ns = GCF._canon_geom_sigs_for_audit(it["frame"], it["goal_specs"])
            if es in raw_idx["exact_sigs"]:
                overlap_10["exact_geom_sig_hist"] += 1
            elif es in seen_ex:
                if sp.get("is_invariance_twin"):
                    c8_expected_twin_sig_matches["exact_geom_sig"] += 1
                else:
                    overlap_10["exact_geom_sig_intra_non_c8"] += 1
            if ns in raw_idx["norm_sigs"]:
                overlap_10["norm_geom_sig_hist"] += 1
            elif ns in seen_nm:
                if sp.get("is_invariance_twin"):
                    c8_expected_twin_sig_matches["norm_geom_sig"] += 1
                else:
                    overlap_10["norm_geom_sig_intra_non_c8"] += 1
            seen_ex.add(es); seen_nm.add(ns)
            # Independent coordinate/Gram oracle check (0 planner calls)
            ora = BG.verify_spec_with_independent_oracle(it)
            oracle_checks += 1
            if sp.get("expected_negative"):
                if ora["ok"]:
                    overlap_10["oracle_discrepancy"] += 1
            else:
                if not ora["ok"]:
                    overlap_10["oracle_discrepancy"] += 1

        seen_ids.add(pid)
        if pt:
            seen_txt.add(pt)
        if nt:
            seen_ntxt.add(nt)

    assert sum(overlap_10.values()) == 0, f"Fresh corpus check failed: {overlap_10}"

    corpus_doc = {
        "schema_version": "csisv-fresh-structural-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "total_cases": len(all_specs),
        "positive_cases": sum(1 for s in all_specs if s.get("is_positive", True)),
        "negative_cases": sum(1 for s in all_specs if not s.get("is_positive", True)),
        "cohorts_count": len(cohorts),
        "cohort_sizes": {k: len(v) for k, v in cohorts.items()},
        "zero_overlap_and_oracle_guarantees": {
            "checks": overlap_10,
            "all_zero": True,
            "c8_expected_twin_sig_matches": c8_expected_twin_sig_matches,
            "independent_oracle_cases_checked": oracle_checks,
            "planner_calls_during_build": 0,
        },
        "cohorts": cohorts,
    }
    corpus_path = dirs["inputs"] / "fresh_csisv_structural_corpus.json"
    CS.write_json(corpus_path, corpus_doc)
    corpus_sha = CS.sha256_file(corpus_path)

    manifest_doc = {
        "schema_version": "csisv-fresh-corpus-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "corpus_logical_path": f"docs/evaluation/geometry/runs/{CS.RUN_ID}/inputs/fresh_csisv_structural_corpus.json",
        "corpus_sha256": corpus_sha,
        "total_cases": len(all_specs),
        "positive_cases": corpus_doc["positive_cases"],
        "negative_cases": corpus_doc["negative_cases"],
        "cohort_sizes": corpus_doc["cohort_sizes"],
        "overlap_10_axes": overlap_10,
        "planner_calls_during_build": 0,
    }
    CS.write_json(dirs["manifests"] / "CSISV_FRESH_CORPUS_MANIFEST.json", manifest_doc)

    if args.lock:
        c2_rep = json.loads((dirs["run"] / "MODEL2_LEARNING_CAPABILITY_AND_SELECTION_REPORT.json").read_text(encoding="utf-8"))
        m2_verdict = c2_rep["final_model2_selection_verdict"]
        m2_sha = CS.REL98_SHA256
        head_sha = subprocess.run(["git", "-C", str(CS.REPO_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        lock_doc = {
            "schema_version": "csisv-candidate-lock/1",
            "locked_at_utc": datetime.now(timezone.utc).isoformat(),
            "run_id": CS.RUN_ID,
            "locked_code_commit_sha": head_sha,
            "selected_m0_engine": CS.STRATEGY_ENGINE,
            "selected_model2_verdict": m2_verdict,
            "selected_model2_profile": CS.REL98_PROFILE,
            "selected_model2_sha256": m2_sha,
            "work_units_policy": CS.WORK_UNITS_DEFAULT,
            "budget_envelope": CS.BUDGET_COMMON,
            "fresh_corpus_logical_path": manifest_doc["corpus_logical_path"],
            "fresh_corpus_sha256": corpus_sha,
            "protocol_sha256": CS.sha256_file(dirs["preregistered"] / "CSISV_EVALUATION_PROTOCOL.json"),
        }
        CS.write_json(dirs["manifests"] / "CSISV_CANDIDATE_LOCK.json", lock_doc)
    print(f"FRESH_CORPUS_COMPLETE: total={len(all_specs)} cohorts={len(cohorts)} sha={corpus_sha[:12]} lock={args.lock}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
