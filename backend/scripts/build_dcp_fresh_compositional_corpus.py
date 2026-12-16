# -*- coding: utf-8 -*-
"""Cycle 4 Step 4.1: Build & Lock Strictly Zero-Overlap Fresh Compositional Evaluation Corpus (~140 cases)."""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"deep-compositional-planning-geometry-failure-closure", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_ROOT = Path(r"D:\tmp\axo-session2-deep-compositional")
SPLITS_OUT = TMP_ROOT / "splits/dcp_fresh_eval.json"


def _extend_hist_index_with_agci_and_ad(hist: dict[str, Any]) -> None:
    agci_splits = json.loads(BG.SPLITS_OUT.read_text(encoding="utf-8"))
    for k, arr in agci_splits.items():
        if isinstance(arr, list):
            for sp in arr:
                hist["hist_ids"].add(str(sp["problem_id"]))
                if sp.get("_geom_sig"):
                    hist["hist_exact_sigs"].add(str(sp["_geom_sig"]))
                if sp.get("_norm_sig"):
                    hist["hist_norm_sigs"].add(str(sp["_norm_sig"]))
                try:
                    it = BG.hydrate_agci_spec(sp)
                    fr = it.get("frame")
                    gs = it.get("goal_specs") or ()
                    if fr is not None and not fr.error_code and gs:
                        es, ns = BG.BAF._canonical_geom_sig(fr, tuple(gs))
                        hist["hist_exact_sigs"].add(es)
                        hist["hist_norm_sigs"].add(ns)
                except Exception:
                    pass
    if BG.AD_SPLITS_PATH.is_file():
        ad_splits = json.loads(BG.AD_SPLITS_PATH.read_text(encoding="utf-8"))
        for k, arr in ad_splits.items():
            if isinstance(arr, list):
                for sp in arr:
                    hist["hist_ids"].add(str(sp["problem_id"]))
                    if sp.get("_geom_sig"):
                        hist["hist_exact_sigs"].add(str(sp["_geom_sig"]))
                    if sp.get("_norm_sig"):
                        hist["hist_norm_sigs"].add(str(sp["_norm_sig"]))


def _build_deep_prereq_stratum() -> list[dict[str, Any]]:
    """24 cases: >=9-step deep chains + unused distractors & 4-6 step compositional chains."""
    specs: list[dict[str, Any]] = []
    dims_9 = [
        (181, 193, 211), (191, 211, 223), (197, 223, 227), (199, 227, 229),
        (211, 229, 233), (223, 233, 239), (227, 239, 241), (229, 241, 251),
        (233, 251, 257), (239, 257, 263), (241, 263, 269), (251, 269, 271),
    ]
    rats_9 = ["1/3", "1/4", "1/5", "2/5", "1/6", "2/7", "3/7", "1/8", "3/8", "2/9", "4/9", "1/7"]
    for i, ((lx, ly, h), rat) in enumerate(zip(dims_9, rats_9)):
        specs.append(BG._rect_pyr(
            f"DCP_FRESH_D9P_{i:02d}", "dcp_fresh_deep_prereq", lx, ly, h, 0, 0,
            [
                {"goal_kind": "section_area", "operands": {"plane": "pl_p9"}, "length_unit": "a"},
                {"goal_kind": "distance_point_plane", "operands": {"point": "J1", "plane": "pl_p9"}, "length_unit": "a"},
                {"goal_kind": "angle_line_plane", "operands": {"line": ["M1", "J1"], "plane": ["E", "F", "G"]}, "length_unit": "a"},
            ],
            "Fresh_Deep_9Plus",
            pending=[
                BG._pend("p1", "op.midpoint_segment", "M1", {"a": "K", "b": "E"}),
                BG._pend("p2", "op.divide_segment_ratio", "N1", {"a": "F", "b": "G"}, {"ratio": rat}),
                BG._pend("p3", "op.midpoint_segment", "L1", {"a": "M1", "b": "N1"}),
                BG._pend("p4", "op.project_point_to_plane", "H1", {"point": "L1", "plane": ["K", "E", "F"]}),
                BG._pend("p5", "op.midpoint_segment", "J1", {"a": "H1", "b": "H"}),
                BG._pend("p6", "op.plane_through_three_points", "pl_unused_mnj", {"a": "M1", "b": "N1", "c": "J1"}),
                BG._pend("p7", "op.plane_through_point_parallel_plane", "pl_p9", {"point": "L1", "plane": ["E", "F", "G"]}),
            ],
        ))

    for i in range(12):
        lx, ly, h = 257 + 2 * i, 277 + 2 * i, 293 + 4 * i
        if i % 2 == 0:
            specs.append(BG._rect_prism(
                f"DCP_FRESH_DCOMP_{i:02d}", "dcp_fresh_deep_prereq", lx, ly, h, 11 + i, 13,
                [
                    {"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"},
                    {"goal_kind": "distance_point_plane", "operands": {"point": "J", "plane": "pl_par"}, "length_unit": "a"},
                ],
                "Fresh_Deep_Prism",
                pending=[
                    BG._pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q"}),
                    BG._pend("p2", "op.divide_segment_ratio", "N", {"a": "R", "b": "S"}, {"ratio": "1/3" if i < 6 else "2/5"}),
                    BG._pend("p3", "op.midpoint_segment", "J", {"a": "M", "b": "N"}),
                    BG._pend("p4", "op.plane_through_point_parallel_plane", "pl_par", {"point": "M", "plane": ["P", "Q", "R"]}),
                ],
            ))
        else:
            specs.append(BG._tri_pyr(
                f"DCP_FRESH_DCOMP_{i:02d}", "dcp_fresh_deep_prereq", lx, ly, h, 7 + i, 11,
                [{"goal_kind": "angle_line_plane", "operands": {"line": ["M", "N"], "plane": ["U", "V", "W"]}, "length_unit": "a"}],
                "Fresh_Deep_TriPyr",
                pending=[
                    BG._pend("p1", "op.midpoint_segment", "M", {"a": "T", "b": "U"}),
                    BG._pend("p2", "op.divide_segment_ratio", "N", {"a": "T", "b": "V"}, {"ratio": "1/4"}),
                    BG._pend("p3", "op.project_line_to_plane", "ln_proj", {"line": ["M", "N"], "plane": ["U", "V", "W"]}),
                ],
            ))
    return specs


def _build_projection_chains_stratum() -> list[dict[str, Any]]:
    """24 cases: oblique + Gram-metric op.project_line_to_plane -> angle_line_plane & distance."""
    specs: list[dict[str, Any]] = []
    for i in range(14):
        lx, ly, h = 191 + 4 * i, 211 + 2 * i, 239 + 6 * i
        ox, oy = (17 + 2 * i, 0) if i % 2 == 0 else (0, 19 + 2 * i)
        if i < 8:
            specs.append(BG._rect_pyr(
                f"DCP_FRESH_PROJL_{i:02d}", "dcp_fresh_projection_chains", lx, ly, h, ox, oy,
                [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
                "Fresh_Proj_LinePlane",
                pending=[BG._pend("p1", "op.project_line_to_plane", "ln_kg_proj", {"line": ["K", "G"], "plane": ["E", "F", "G"]})],
            ))
        else:
            specs.append(BG._rect_prism(
                f"DCP_FRESH_PROJL_{i:02d}", "dcp_fresh_projection_chains", lx, ly, h, 13 + i, 7,
                [
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "R"]}, "length_unit": "a"},
                    {"goal_kind": "distance_point_plane", "operands": {"point": "P'", "plane": ["P", "Q", "R"]}, "length_unit": "a"},
                ],
                "Fresh_Proj_PrismMG",
                pending=[BG._pend("p1", "op.project_line_to_plane", "ln_pr_proj", {"line": ["P'", "R"], "plane": ["P", "Q", "R"]})],
            ))

    gram_mats = [
        [["25", "7", "0"], ["7", "25", "0"], ["0", "0", "16"]],
        [["36", "5", "2"], ["5", "36", "3"], ["2", "3", "25"]],
        [["49", "9", "0"], ["9", "49", "0"], ["0", "0", "36"]],
        [["16", "2", "1"], ["2", "25", "2"], ["1", "2", "16"]],
        [["25", "4", "1"], ["4", "36", "2"], ["1", "2", "25"]],
    ]
    for i in range(10):
        gm = gram_mats[i % len(gram_mats)]
        a, b, h = 41 + 2 * i, 47 + 4 * i, 59 + 2 * i
        if i % 2 == 0:
            specs.append(BG._tri_pyr(
                f"DCP_FRESH_PGRAM_{i:02d}", "dcp_fresh_projection_chains", a, b, h, 3, 5,
                [{"goal_kind": "angle_line_plane", "operands": {"line": ["T", "V"], "plane": ["U", "V", "W"]}, "length_unit": "a"}],
                "Fresh_Proj_Gram",
                metric_strs=gm,
                pending=[BG._pend("p1", "op.project_line_to_plane", "ln_tv_proj", {"line": ["T", "V"], "plane": ["U", "V", "W"]})],
            ))
        else:
            specs.append(BG._tri_prism(
                f"DCP_FRESH_PGRAM_{i:02d}", "dcp_fresh_projection_chains", a, b, h, 7, 11,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M'", "plane": ["M", "N", "P"]}, "length_unit": "a"}],
                "Fresh_Dist_Gram",
                metric_strs=gm,
            ))
    return specs


def _build_exact_arithmetic_large_stratum() -> list[dict[str, Any]]:
    """20 cases (16 positive large rational squares + 4 negative genuine over-MAX_RADICAND square-free)."""
    specs: list[dict[str, Any]] = []
    # High-prime regular square pyramids H3 where p*q > 10^12 when unfactored OR large Pythagorean parameters
    h3_large = [
        (120, 119), (120, 209), (136, 273), (140, 171),
        (144, 17), (152, 345), (160, 231), (168, 95),
        (176, 57), (184, 513), (204, 253), (208, 105),
    ]
    for i, (hv, azv) in enumerate(h3_large):
        gk = ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "circumscribed_sphere_radius")[i % 3]
        specs.append({
            "problem_id": f"DCP_FRESH_LRAD_{i:02d}",
            "spec_kind": "cycle3",
            "split": "dcp_fresh_exact_arithmetic_large",
            "family": "DCP_FRESH_LARGE_RAD",
            "stratum": "Fresh_Large_H3",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": gk,
            "goal_specs": [
                {"goal_kind": gk, "operands": ({"apex": "S", "base": ["A", "B", "C", "D"]} if "circumscribed" in gk else {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}), "length_unit": "a"}
            ],
        })

    # 4 large square-scaled rational segment/distance cases (distinct aspect ratios + p*q > 10^12 before factoring!)
    for i, ((ax, ay, ah), num_base, den_base) in enumerate([
        ((3, 7, 4), 1000003, 997),
        ((5, 11, 12), 1000033, 1009),
        ((8, 13, 15), 1000037, 1013),
        ((7, 17, 24), 1000039, 1019),
    ]):
        lx = Fraction(ax * num_base, den_base)
        ly = Fraction(ay * num_base, den_base)
        h = Fraction(ah * num_base, den_base)
        ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
        coords = {
            "K": [0, 0, str(h)],
            "E": [0, 0, 0],
            "F": [str(lx), 0, 0],
            "G": [str(lx), str(ly), 0],
            "H": [0, str(ly), 0],
        }
        specs.append(BG._cf_poly(
            f"DCP_FRESH_LRAT_{i:02d}", "dcp_fresh_exact_arithmetic_large", "DCP_FRESH_LARGE_RAT", "Fresh_Large_Rat", ss, coords,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        ))

    # 4 negative over-domain square-free integers > MAX_RADICAND (must fail closed!)
    for i, (a_val, b_val, h_val) in enumerate([
        (1000003, 100003, 200003),
        (1000033, 200003, 300007),
        (1000037, 300007, 400009),
        (1000039, 400009, 500009),
    ]):
        specs.append(BG._tri_pyr(
            f"DCP_FRESH_OVERDOM_{i:02d}", "dcp_fresh_exact_arithmetic_large", a_val, b_val, h_val, 0, 0,
            [{"goal_kind": "segment_length", "operands": {"a": "V", "b": "W"}, "length_unit": "a"}],
            "Fresh_Neg_OverDomain",
            expected_negative=True,
        ))
    return specs


def _build_multigoal_compositional_stratum() -> list[dict[str, Any]]:
    """28 multi-goal cases mixing hex prisms, 3-goal prisms/pyramids & orthocenter chains."""
    specs: list[dict[str, Any]] = []
    for i, (r, h) in enumerate([(59, 181), (61, 191), (67, 193), (71, 197), (73, 199), (79, 211), (83, 223), (89, 227)]):
        goals = [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ] if i % 2 == 0 else [
            {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
        ]
        specs.append(BG._hex_prism(f"DCP_FRESH_MGHEX_{i:02d}", "dcp_fresh_multigoal_compositional", r, h, 0 if i < 6 else 11, 0, goals, "Fresh_MG_Hex"))

    for i in range(12):
        lx, ly, h = 193 + 2 * i, 211 + 2 * i, 239 + 2 * (i % 5)
        if i % 2 == 0:
            specs.append(BG._rect_prism(
                f"DCP_FRESH_MGPR3_{i:02d}", "dcp_fresh_multigoal_compositional", lx, ly, h, 13 if i >= 8 else 0, 0,
                [
                    {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                    {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                    {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
                ],
                "Fresh_MG_Prism3",
            ))
        else:
            specs.append(BG._rect_pyr(
                f"DCP_FRESH_MGPYR3_{i:02d}", "dcp_fresh_multigoal_compositional", lx, ly, h, lx if i == 5 else 0, 0,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
                ],
                "Fresh_MG_Pyr3",
            ))

    for i in range(8):
        a, b, h = 181 + 4 * i, 197 + 4 * i, 223 + 4 * i
        wc = 29 + 2 * i
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [23, 31, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [wc, b, 0]}
        specs.append(BG._cf_poly(
            f"DCP_FRESH_MGORTH_{i:02d}", "dcp_fresh_multigoal_compositional", "DCP_FRESH_ORTH", "Fresh_MG_Orth", ss, coords,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
            ],
            pending=[BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"})],
        ))
    return specs


def _build_curved_and_spheres_stratum() -> list[dict[str, Any]]:
    """24 cases: 8 H1 sphere-plane + 8 H2 curved section + 8 autonomous circumsphere chains."""
    specs: list[dict[str, Any]] = []
    # H1 (8 cases with distinct fresh centers/normals)
    h1_defs = [
        ("DCP_FRESH_H1_00", (31, 41, 53), 4225, {"pl_cut": [(47, 104, 53), (47, 104, 67), (-16, 120, 53)]}, "sphere_plane_tangent_point"),
        ("DCP_FRESH_H1_01", (29, -17, 43), 7225, {"pl_cut": [(65, 60, 43), (65, 60, 57), (-12, 96, 43)]}, "sphere_plane_tangent_point"),
        ("DCP_FRESH_H1_02", (13, 19, 23), 7225, {"pl_cut": [(21, 34, 62), (21, 34, 79), (6, 42, 62)]}, "sphere_plane_section_radius"),
        ("DCP_FRESH_H1_03", (17, 29, 31), 5625, {"pl_cut": [(37, 74, 31), (37, 74, 49), (22, 82, 31)]}, "sphere_plane_section_area"),
        ("DCP_FRESH_H1_04", (23, 37, 11), 6889, {"pl_cut": [(47, 69, 11), (47, 69, 25), (32, 77, 11)]}, "sphere_plane_section_circumference"),
        ("DCP_FRESH_H1_05", (19, 23, 41), 8464, {"pl_cut": [(35, 53, 89), (31, 56, 89), (47, 53, 86)]}, "sphere_plane_section_radius"),
        ("DCP_FRESH_H1_06", (7, 31, 29), 4225, {"pl_cut": [(19, 47, 68), (15, 50, 68), (31, 47, 65)]}, "sphere_plane_section_area"),
        ("DCP_FRESH_H1_07", (37, 11, 17), 5329, {"pl_cut": [(57, 26, 55), (53, 29, 55), (69, 26, 52)]}, "sphere_plane_section_radius"),
    ]
    for pid, ctr, r2, pls, gk in h1_defs:
        specs.append(BG.CT._make_sphere_plane_spec(pid, "DCP_FRESH_H1", center=ctr, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "dcp_fresh_curved_and_spheres", "stratum": "Fresh_H1"})

    # H2 (8 curved sections — high primes >= 113)
    h2_defs = [
        ("DCP_FRESH_H2_00", "cone", (0, 0, 0), (0, 0, 113), 4225, {"pl_cut": [(0, 0, 41), (13, 0, 41), (0, 17, 41)]}, "curved_section_area"),
        ("DCP_FRESH_H2_01", "cone", (0, 0, 0), (0, 0, 127), 5329, {"pl_cut": [(0, 0, 127), (73, 0, 0), (-73, 0, 0)]}, "curved_section_area"),
        ("DCP_FRESH_H2_02", "cylinder", (0, 0, 0), (0, 0, 131), 3721, {"pl_cut": [(0, 0, 53), (19, 0, 53), (0, 23, 53)]}, "curved_section_area"),
        ("DCP_FRESH_H2_03", "cylinder", (0, 0, 0), (0, 0, 137), 5625, {"pl_cut": [(21, 72, 0), (21, -72, 0), (21, 72, 137)]}, "curved_section_area"),
        ("DCP_FRESH_H2_04", "cone", (0, 0, 0), (0, 0, 139), 6889, {"pl_cut": [(0, 0, 61), (29, 0, 61), (0, 31, 61)]}, "construct_curved_section"),
        ("DCP_FRESH_H2_05", "cylinder", (0, 0, 0), (0, 0, 149), 7225, {"pl_cut": [(36, 77, 0), (36, -77, 0), (36, 77, 149)]}, "curved_section_area"),
        ("DCP_FRESH_H2_06", "cone", (0, 0, 0), (0, 0, 151), 4225, {"pl_cut": [(0, 0, 151), (65, 0, 0), (-65, 0, 0)]}, "construct_curved_section"),
        ("DCP_FRESH_H2_07", "cylinder", (0, 0, 0), (0, 0, 157), 6241, {"pl_cut": [(0, 0, 71), (11, 0, 71), (0, 13, 71)]}, "curved_section_area"),
    ]
    for pid, kd, anc, apx, r2, pls, gk in h2_defs:
        specs.append(BG.CT._make_curved_solid_spec(pid, "DCP_FRESH_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "dcp_fresh_curved_and_spheres", "stratum": "Fresh_H2"})

    # 8 autonomous circumsphere -> sphere_plane_* chains (new Pythagorean dims)
    csph_dims = [
        (36, 77, 85), (28, 195, 197), (44, 117, 125), (52, 165, 173),
        (68, 285, 293), (76, 357, 365), (84, 187, 205), (92, 525, 533),
    ]
    for i, (lx, ly, h) in enumerate(csph_dims):
        gk = ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference")[i % 3]
        specs.append(BG._rect_pyr(
            f"DCP_FRESH_CSPH_{i:02d}", "dcp_fresh_curved_and_spheres", lx, ly, h, 0, 0,
            [{"goal_kind": gk, "operands": {"sphere": f"sph_fresh_{i}", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "Fresh_Circumsphere",
        ))
    return specs


def _build_negative_fail_closed_stratum() -> list[dict[str, Any]]:
    """20 fail-closed negative / contradictory / degenerate / unsupported cases."""
    specs: list[dict[str, Any]] = []
    # 1. Contradictory unused pending premises (4 cases — MUST refuse even under optimized-deep-prereq!)
    for i, (bad_op, bad_out, bad_refs) in enumerate([
        ("op.plane_through_three_points", "pl_bad", {"a": "E", "b": "E", "c": "F"}),
        ("op.line_through_points", "ln_bad", {"a": "G", "b": "G"}),
        ("op.intersect_planes", "ln_bad_par", {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}),
        ("op.project_line_to_plane", "ln_bad_perp", {"line": ["K", "E"], "plane": ["E", "F", "G"]}),
    ]):
        if "P'" in str(bad_refs):
            sp = BG._rect_prism(
                f"DCP_FRESH_NEG_UNUSEDPEND_{i:02d}", "dcp_fresh_negative_fail_closed", 181 + 2 * i, 193, 211, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["P", "Q", "R"]}, "length_unit": "a"}],
                "Fresh_Neg_UnusedPending",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            )
        else:
            sp = BG._rect_pyr(
                f"DCP_FRESH_NEG_UNUSEDPEND_{i:02d}", "dcp_fresh_negative_fail_closed", 181 + 4 * i, 197 + 2 * i, 223, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["E", "F", "G"]}, "length_unit": "a"}],
                "Fresh_Neg_UnusedPending",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "F"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            )
        specs.append(sp)

    # 2. Perpendicular line projection degeneracies (4 cases)
    for i in range(4):
        specs.append(BG._rect_pyr(
            f"DCP_FRESH_NEG_PERPPROJ_{i:02d}", "dcp_fresh_negative_fail_closed", 199 + 2 * i, 211 + 2 * i, 229 + 2 * i, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
            "Fresh_Neg_PerpProj",
            pending=[BG._pend("p_bad", "op.project_line_to_plane", "ln_bad", {"line": ["K", "E"], "plane": ["E", "F", "G"]})],
            expected_negative=True,
        ))

    # 3. Oblique clipped conic & disjoint curved solids (4 cases)
    specs.append(BG.CT._make_curved_solid_spec("DCP_FRESH_NEG_CONIC_00", "DCP_FRESH_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 131), r2=2809, planes={"pl_cut": [(0, 0, 17), (19, 0, 31), (0, 23, 17)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "dcp_fresh_negative_fail_closed", "stratum": "Fresh_Neg_Conic", "expected_negative": True})
    specs.append(BG.CT._make_curved_solid_spec("DCP_FRESH_NEG_CONIC_01", "DCP_FRESH_NEG", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 41), r2=3721, planes={"pl_cut": [(0, 0, 29), (19, 0, 59), (0, 23, 29)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "dcp_fresh_negative_fail_closed", "stratum": "Fresh_Neg_Conic", "expected_negative": True})
    specs.append(BG.CT._make_curved_solid_spec("DCP_FRESH_NEG_CDISJ_02", "DCP_FRESH_NEG", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 113), r2=169, planes={"pl_cut": [(71, 0, 0), (71, 11, 0), (71, 0, 19)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "dcp_fresh_negative_fail_closed", "stratum": "Fresh_Neg_CurvedDisjoint", "expected_negative": True})
    specs.append(BG.CT._make_curved_solid_spec("DCP_FRESH_NEG_CDISJ_03", "DCP_FRESH_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 119), r2=196, planes={"pl_cut": [(0, 0, 160), (13, 0, 160), (0, 17, 160)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "dcp_fresh_negative_fail_closed", "stratum": "Fresh_Neg_CurvedDisjoint", "expected_negative": True})

    # 4. Disjoint sphere, tangent-asked-as-circle, parallel planes intersection, intersecting planes distance (4 cases)
    specs.append(BG.CT._make_sphere_plane_spec("DCP_FRESH_NEG_SPHDISJ_00", "DCP_FRESH_NEG", center=(11, 13, 17), r2=289, planes={"pl_cut": [(11, 13, 131), (29, 13, 131), (11, 31, 131)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "dcp_fresh_negative_fail_closed", "stratum": "Fresh_Neg_SphDisjoint", "expected_negative": True})
    specs.append(BG.CT._make_sphere_plane_spec("DCP_FRESH_NEG_TANCIRC_01", "DCP_FRESH_NEG", center=(0, 0, 79), r2=6241, planes={"pl_cut": [(0, 0, 0), (13, 0, 0), (0, 17, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "dcp_fresh_negative_fail_closed", "stratum": "Fresh_Neg_TanAsCirc", "expected_negative": True})
    specs.append(BG._rect_prism("DCP_FRESH_NEG_PARINT_02", "dcp_fresh_negative_fail_closed", 211, 223, 239, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "Fresh_Neg_ParIntersect", expected_negative=True))
    specs.append(BG._rect_prism("DCP_FRESH_NEG_NONDIST_03", "dcp_fresh_negative_fail_closed", 227, 233, 251, 0, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P", "Q", "P'"]}, "length_unit": "a"}], "Fresh_Neg_NonParDist", expected_negative=True))

    # 5. Unsupported goal, degenerate polygon, non-inscribable oblique prism (4 cases)
    specs.append(BG._rect_pyr("DCP_FRESH_NEG_UNS_00", "dcp_fresh_negative_fail_closed", 233, 241, 257, 0, 0, [{"goal_kind": "unsupported_goal", "operands": {}, "length_unit": "a"}], "Fresh_Neg_Unsupported", expected_negative=True))
    specs.append(BG._rect_pyr("DCP_FRESH_NEG_DEG_01", "dcp_fresh_negative_fail_closed", 239, 251, 263, 0, 0, [{"goal_kind": "polygon_area", "operands": {"points": ["E", "E", "F"]}, "length_unit": "a"}], "Fresh_Neg_DegPoly", expected_negative=True))
    specs.append(BG._rect_prism("DCP_FRESH_NEG_INS_02", "dcp_fresh_negative_fail_closed", 241, 257, 269, 17, 19, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "Fresh_Neg_NoInsphere", expected_negative=True))
    specs.append(BG._rect_prism("DCP_FRESH_NEG_CIRC_03", "dcp_fresh_negative_fail_closed", 251, 263, 277, 13, 17, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "Fresh_Neg_NoCircumsphere", expected_negative=True))
    return specs


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)

    hist = BG.collect_historical_13_index()
    _extend_hist_index_with_agci_and_ad(hist)

    raw_strata = {
        "dcp_fresh_deep_prereq": _build_deep_prereq_stratum(),
        "dcp_fresh_projection_chains": _build_projection_chains_stratum(),
        "dcp_fresh_exact_arithmetic_large": _build_exact_arithmetic_large_stratum(),
        "dcp_fresh_multigoal_compositional": _build_multigoal_compositional_stratum(),
        "dcp_fresh_curved_and_spheres": _build_curved_and_spheres_stratum(),
        "dcp_fresh_negative_fail_closed": _build_negative_fail_closed_stratum(),
    }

    seen_ids = set(hist["hist_ids"])
    seen_ex = set(hist["hist_exact_sigs"])
    seen_nm = set(hist["hist_norm_sigs"])

    final_strata: dict[str, list[dict[str, Any]]] = {}
    oracle_verified_pos = 0
    oracle_verified_neg = 0

    for sname, specs in raw_strata.items():
        kept: list[dict[str, Any]] = []
        for sp in specs:
            pid = str(sp["problem_id"])
            assert pid not in seen_ids, f"ID overlap detected: {pid}"
            it = BG.hydrate_agci_spec(sp)
            fr = it["frame"]
            gs = tuple(it["goal_specs"])
            es, ns = BG.BAF._canonical_geom_sig(fr, gs)
            assert es not in seen_ex, f"Exact signature overlap with history/corpus on {pid}"
            assert ns not in seen_nm, f"Normalized signature overlap with history/corpus on {pid}"

            ora = BG.verify_spec_with_independent_oracle(it)
            is_neg = bool(sp.get("expected_negative"))
            if not is_neg:
                assert ora["ok"], f"Positive case {pid} failed independent oracle: {ora}"
                sp_out = {
                    **sp,
                    "is_positive": True,
                    "_geom_sig": es,
                    "_norm_sig": ns,
                    "_oracle_verified": True,
                    "_oracle_answers": {str(k): v for k, v in ora["answers"].items()},
                }
                oracle_verified_pos += 1
            else:
                assert not ora["ok"], f"Negative case {pid} unexpectedly succeeded in oracle: {ora}"
                sp_out = {
                    **sp,
                    "is_positive": False,
                    "_geom_sig": es,
                    "_norm_sig": ns,
                    "_oracle_verified": True,
                    "_oracle_error_code": ora["error_code"],
                }
                oracle_verified_neg += 1

            seen_ids.add(pid)
            seen_ex.add(es)
            seen_nm.add(ns)
            kept.append(sp_out)
        final_strata[sname] = kept

    payload = {
        "schema_version": "dcp-fresh-eval-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zero_overlap_guarantees": {
            "historical_ids_checked": len(hist["hist_ids"]),
            "historical_exact_sigs_checked": len(hist["hist_exact_sigs"]),
            "historical_norm_sigs_checked": len(hist["hist_norm_sigs"]),
            "zero_id_overlap": True,
            "zero_exact_sig_overlap": True,
            "zero_norm_sig_overlap": True,
        },
        "counts": {k: len(v) for k, v in final_strata.items()},
        "total_cases": sum(len(v) for v in final_strata.values()),
        "positive_total": oracle_verified_pos,
        "negative_total": oracle_verified_neg,
        "strata": final_strata,
    }
    raw_bytes = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    SPLITS_OUT.write_bytes(raw_bytes)
    file_sha = hashlib.sha256(raw_bytes).hexdigest()

    manifest = {
        "schema_version": "dcp-fresh-eval-manifest/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "split_path": str(SPLITS_OUT),
        "file_sha256": file_sha,
        "total_cases": payload["total_cases"],
        "positive_total": oracle_verified_pos,
        "negative_total": oracle_verified_neg,
        "stratum_counts": payload["counts"],
        "zero_overlap_guarantees": payload["zero_overlap_guarantees"],
    }
    (MANIFESTS_DIR / "dcp_fresh_eval_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"DCP FRESH CORPUS LOCKED: total={payload['total_cases']} pos={oracle_verified_pos} neg={oracle_verified_neg} sha256={file_sha[:16]}")
    print("  Counts:", payload["counts"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
