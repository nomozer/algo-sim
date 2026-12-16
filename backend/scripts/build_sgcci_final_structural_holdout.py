# -*- coding: utf-8 -*-
"""Cycle 4 Step 1: Build & Lock Fresh Final Structural Holdout (150 cases, 8 strata, zero overlap against all prior corpora)."""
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
import build_sgcci_confirmatory_rel98_corpus as BRE  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"structural-generalization-confidence-aware-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_SGCCI = Path(r"D:\tmp\axo-session2-sgcci")
SPLITS_OUT = TMP_SGCCI / "splits/sgcci_final_structural_holdout.json"
REL98_CONF_PATH = TMP_SGCCI / "splits/rel98_confirmatory_eval.json"


def _build_strata() -> dict[str, list[dict[str, Any]]]:
    # 1. final_multi_goal_shared_prereq (20 pos - safe primes in 503..683 so squared cross products <= 10^12)
    s_mg: list[dict[str, Any]] = []
    for i, (r, h) in enumerate([(503, 613), (509, 617), (521, 619), (523, 631), (541, 641), (547, 643), (557, 647), (563, 653)]):
        goals = [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ] if i % 2 == 0 else [
            {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ]
        s_mg.append(BG._hex_prism(f"FIN_MG_HEX_{i:02d}", "final_multi_goal_shared_prereq", r, h, 0 if i < 5 else 29, 0, goals, "final_multi_goal_shared_prereq"))
    for i, (lx, ly, h) in enumerate([(509, 541, 613), (521, 547, 619), (523, 557, 631), (541, 563, 641), (547, 569, 643), (557, 571, 647)]):
        s_mg.append(BG._rect_prism(
            f"FIN_MG_PR_{i:02d}", "final_multi_goal_shared_prereq", lx, ly, h, 31 if i >= 3 else 0, 0,
            [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
            ],
            "final_multi_goal_shared_prereq",
        ))
    for i, (lx, ly, h) in enumerate([(563, 577, 653), (569, 587, 659), (571, 593, 661), (577, 599, 673), (587, 601, 677), (593, 607, 683)]):
        s_mg.append(BG._rect_pyr(
            f"FIN_MG_PYR_{i:02d}", "final_multi_goal_shared_prereq", lx, ly, h, 37 if i >= 3 else 0, 19 if i % 2 else 0,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
            "final_multi_goal_shared_prereq",
        ))

    # 2. final_deep_compositional_aux (18 pos - safe primes in 137..359)
    s_deep: list[dict[str, Any]] = []
    for i, (a, b, h, sx, sy) in enumerate([
        (139, 167, 199, 23, 19), (149, 173, 211, 29, 23), (151, 179, 223, 31, 29),
        (157, 181, 227, 37, 31), (163, 191, 229, 41, 17), (167, 193, 233, 43, 19),
    ]):
        s_deep.append(BG._tri_pyr(
            f"FIN_DEEP_CENT_{i:02d}", "final_deep_compositional_aux", a, b, h, sx, sy,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "G_c", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
            "final_deep_compositional_aux",
            pending=[
                BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "T", "b": "U"}),
                BG._pend("p2", "op.triangle_centroid", "G_c", {"a": "M_1", "b": "V", "c": "W"}),
                BG._pend("p_dist", "op.midpoint_segment", "D_unused", {"a": "U", "b": "V"}),
            ],
        ))
    for i, (a, b, h, w_x) in enumerate([
        (173, 199, 239, 53), (179, 211, 241, 59), (181, 223, 251, 61),
        (191, 227, 257, 67), (193, 229, 263, 71), (197, 233, 269, 73),
    ]):
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [29 + 2 * i, 41, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [w_x, b, 0]}
        s_deep.append(BG._cf_poly(
            f"FIN_DEEP_ORTH_{i:02d}", "final_deep_compositional_aux", "FIN_ORTH", "final_deep_compositional_aux", ss, coords,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
            ],
            pending=[BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"})],
        ))
    for i, (lx1, lx2, ly, h) in enumerate([
        (211, 109, 239, 269), (223, 113, 241, 271), (227, 127, 251, 277),
        (229, 131, 257, 281), (233, 139, 263, 283), (239, 149, 269, 293),
    ]):
        s_deep.append(BG._trapezoid_pyr(
            f"FIN_DEEP_TRAP_{i:02d}", "final_deep_compositional_aux", lx1, lx2, ly, h, 0, 0,
            [{"goal_kind": "polygon_area", "operands": {"points": ["K", "E", "P_k"]}, "length_unit": "a"}],
            "final_deep_compositional_aux",
            pending=[
                BG._pend("p1", "op.plane_through_three_points", "pl_kfg", {"a": "K", "b": "F", "c": "G"}),
                BG._pend("p2", "op.project_point_to_plane", "P_k", {"point": "E", "plane": "pl_kfg"}),
            ],
        ))

    # 3. final_multiplan_distinct_method (18 pos - bounded primes)
    s_mpm: list[dict[str, Any]] = []
    for i, (lx, ly, h) in enumerate([
        (227, 257, 293), (229, 263, 307), (233, 269, 311), (239, 271, 313), (241, 277, 317),
        (251, 281, 331), (257, 283, 337), (263, 293, 347), (269, 307, 349),
    ]):
        gk = ("distance_skew_lines", "angle_plane_plane", "distance_point_plane")[i % 3]
        goals = (
            [{"goal_kind": gk, "operands": {"line1": ["K", "F"], "line2": ["E", "G"]}, "length_unit": "a"}]
            if gk == "distance_skew_lines"
            else [{"goal_kind": gk, "operands": {"plane1": ["K", "E", "F"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}]
            if gk == "angle_plane_plane"
            else [{"goal_kind": gk, "operands": {"point": "H", "plane": ["K", "F", "G"]}, "length_unit": "a"}]
        )
        s_mpm.append(BG._rect_pyr(f"FIN_MPM_PYR_{i:02d}", "final_multiplan_distinct_method", lx, ly, h, 0, 0, goals, "final_multiplan_distinct_method"))
    for i, (lx, ly, h) in enumerate([
        (271, 311, 353), (277, 313, 359), (281, 317, 367), (283, 331, 373), (293, 337, 379),
        (307, 347, 383), (311, 349, 389), (313, 353, 397), (317, 359, 401),
    ]):
        gk = ("distance_skew_lines", "section_area", "angle_line_plane")[i % 3]
        goals = (
            [{"goal_kind": gk, "operands": {"line1": ["P'", "S"], "line2": ["P", "Q"]}, "length_unit": "a"}]
            if gk == "distance_skew_lines"
            else [{"goal_kind": gk, "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"}]
            if gk == "section_area"
            else [{"goal_kind": gk, "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "R"]}, "length_unit": "a"}]
        )
        s_mpm.append(BG._rect_prism(f"FIN_MPM_PR_{i:02d}", "final_multiplan_distinct_method", lx, ly, h, 0, 0, goals, "final_multiplan_distinct_method"))

    # 4. final_skew_parallel_transfer (16 pos - bounded primes <=359)
    s_sk: list[dict[str, Any]] = []
    for i, (lx, ly, h) in enumerate([
        (233, 277, 317), (241, 281, 331), (251, 283, 337), (257, 293, 347),
        (263, 307, 349), (269, 311, 353), (271, 313, 359), (277, 317, 367),
    ]):
        s_sk.append(BG._rect_prism(
            f"FIN_SKHT_RP_{i:02d}", "final_skew_parallel_transfer", lx, ly, h, 23 + 2 * i, 17 + (i % 4),
            [
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "R"], "line2": ["Q", "S"]}, "length_unit": "a"},
            ],
            "final_skew_parallel_transfer",
        ))
    for i, (a, b, h) in enumerate([
        (239, 281, 331), (251, 293, 337), (263, 307, 347), (269, 311, 349),
        (271, 313, 353), (277, 317, 359), (281, 331, 367), (283, 337, 373),
    ]):
        s_sk.append(BG._tri_prism(
            f"FIN_SKHT_TP_{i:02d}", "final_skew_parallel_transfer", a, b, h, 19 + 2 * i, 29 + (i % 3),
            [
                {"goal_kind": "angle_line_plane", "operands": {"line": ["M'", "P"], "plane": ["M", "N", "P"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"},
            ],
            "final_skew_parallel_transfer",
        ))

    # 5. final_section_sphere_dihedral (16 pos - brand-new primitive Pythagorean sphere triples)
    s_sph: list[dict[str, Any]] = []
    for i, (hv, azv) in enumerate([(119, 120), (120, 119), (161, 240), (95, 168), (105, 208), (135, 352)]):
        gk = ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "circumscribed_sphere_radius")[i % 3]
        s_sph.append({
            "problem_id": f"FIN_SPH_H3_{i:02d}", "spec_kind": "cycle3", "split": "final_section_sphere_dihedral",
            "family": "FIN_H3_SPHERE", "stratum": "final_section_sphere_dihedral", "kind": "H3_insphere",
            "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": gk, "goal_specs": [{"goal_kind": gk, "operands": ({"apex": "S", "base": ["A", "B", "C", "D"]} if "circumscribed" in gk else {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}), "length_unit": "a"}],
        })
    for i, (lx, ly, h) in enumerate([(59, 89, 137), (61, 97, 149), (67, 101, 151), (71, 103, 157)]):
        gk = ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference")[i % 3]
        s_sph.append(BG._rect_pyr(
            f"FIN_SPH_CS_{i:02d}", "final_section_sphere_dihedral", lx, ly, h, 0, 0,
            [{"goal_kind": gk, "operands": {"sphere": f"sph_fin_{i}", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "final_section_sphere_dihedral",
        ))
    for pid, ctr, r2, pls, gk in [
        ("FIN_H1_00", (31, 37, 23), 7225, {"pl_cut": [(67, 114, 23), (67, 114, 52), (-10, 150, 23)]}, "sphere_plane_tangent_point"),
        ("FIN_H1_01", (17, 43, 29), 5625, {"pl_cut": [(53, 91, 29), (53, 91, 59), (49, 94, 29)]}, "sphere_plane_section_radius"),
        ("FIN_H1_02", (19, 47, 31), 7921, {"pl_cut": [(52, 91, 31), (52, 91, 61), (48, 94, 31)]}, "sphere_plane_section_area"),
    ]:
        s_sph.append(BG.CT._make_sphere_plane_spec(pid, "FIN_H1", center=ctr, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "final_section_sphere_dihedral", "stratum": "final_section_sphere_dihedral"})
    for pid, kd, anc, apx, r2, pls, gk in [
        ("FIN_H2_00", "cone", (0, 0, 0), (0, 0, 251), 6889, {"pl_cut": [(0, 0, 89), (29, 0, 89), (0, 31, 89)]}, "curved_section_area"),
        ("FIN_H2_01", "cylinder", (0, 0, 0), (0, 0, 257), 7569, {"pl_cut": [(0, 0, 97), (31, 0, 97), (0, 37, 97)]}, "curved_section_area"),
        ("FIN_H2_02", "cylinder", (0, 0, 0), (0, 0, 263), 8281, {"pl_cut": [(29, 43, 0), (29, -53, 0), (29, 43, 263)]}, "curved_section_area"),
    ]:
        s_sph.append(BG.CT._make_curved_solid_spec(pid, "FIN_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "final_section_sphere_dihedral", "stratum": "final_section_sphere_dihedral"})

    # 6. final_mixed_domain_gram_unseen (16 pos)
    s_mix: list[dict[str, Any]] = []
    for i, ((ax, ay, ah), nb, db) in enumerate([
        ((13, 19, 29), 1000231, 1151), ((15, 23, 31), 1000249, 1153),
        ((9, 13, 19), 1000253, 1163), ((11, 17, 23), 1000273, 1171),
    ]):
        lx, ly, h = Fraction(ax * nb, db), Fraction(ay * nb, db), Fraction(ah * nb, db)
        ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
        coords = {"K": [0, 0, str(h)], "E": [0, 0, 0], "F": [str(lx), 0, 0], "G": [str(lx), str(ly), 0], "H": [0, str(ly), 0]}
        s_mix.append(BG._cf_poly(
            f"FIN_MIX_LR_{i:02d}", "final_mixed_domain_gram_unseen", "FIN_MIX_LRAT", "final_mixed_domain_gram_unseen", ss, coords,
            [
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
        ))
    for i, (lx, ly, h) in enumerate([(431, 439, 449), (457, 461, 463), (467, 479, 487), (491, 499, 503)]):
        s_mix.append(BG._rect_prism(
            f"FIN_MIX_CS_{i:02d}", "final_mixed_domain_gram_unseen", lx, ly, h, 0, 0,
            [
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
            ],
            "final_mixed_domain_gram_unseen",
        ))
    gram_mats = [
        [["16", "4", "1"], ["4", "16", "1"], ["1", "1", "9"]],
        [["25", "5", "0"], ["5", "25", "0"], ["0", "0", "9"]],
        [["9", "1", "2"], ["1", "16", "1"], ["2", "1", "9"]],
        [["25", "6", "2"], ["6", "25", "2"], ["2", "2", "16"]],
    ]
    for i, gm in enumerate(gram_mats):
        a, b, h = 67 + 4 * i, 79 + 4 * i, 97 + 4 * i
        if i % 2 == 0:
            s_mix.append(BG._tri_pyr(f"FIN_MIX_GRAM_{i:02d}", "final_mixed_domain_gram_unseen", a, b, h, 5, 7, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "final_mixed_domain_gram_unseen", metric_strs=gm))
        else:
            s_mix.append(BG._tri_prism(f"FIN_MIX_GRAM_{i:02d}", "final_mixed_domain_gram_unseen", a, b, h, 7, 11, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "P"]}, "length_unit": "a"}], "final_mixed_domain_gram_unseen", metric_strs=gm))
    for i, (hv, azv) in enumerate([(140, 171), (240, 161), (168, 95), (208, 105)]):
        s_mix.append({
            "problem_id": f"FIN_MIX_H3_{i:02d}", "spec_kind": "cycle3", "split": "final_mixed_domain_gram_unseen",
            "family": "FIN_MIX_H3", "stratum": "final_mixed_domain_gram_unseen", "kind": "H3_insphere",
            "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_radius",
            "goal_specs": [
                {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            ],
        })

    # 7. final_near_boundary_valid_controls (16 pos - strict false-refusal regression traps)
    s_nb: list[dict[str, Any]] = []
    for i, (lx, ly, h) in enumerate([(229, 3, 241), (233, 5, 251), (239, 3, 257), (241, 5, 263)]):
        s_nb.append(BG._rect_pyr(f"FIN_NB_THIN_{i:02d}", "final_near_boundary_valid_controls", lx, ly, h, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "final_near_boundary_valid_controls"))
    for i, (lx, ly, h) in enumerate([(193, 197, 211), (199, 211, 223), (211, 223, 227), (223, 227, 229)]):
        s_nb.append(BG._rect_pyr(f"FIN_NB_CIRC_{i:02d}", "final_near_boundary_valid_controls", lx, ly, h, 0, 0, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "final_near_boundary_valid_controls"))
    for i, (lx, ly, h) in enumerate([(181, 191, 223), (191, 193, 227), (197, 199, 229), (211, 227, 233)]):
        s_nb.append(BG._rect_pyr(
            f"FIN_NB_PEND_{i:02d}", "final_near_boundary_valid_controls", lx, ly, h, 0, 0,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
            "final_near_boundary_valid_controls",
            pending=[BG._pend("p1", "op.midpoint_segment", "M_EF", {"a": "E", "b": "F"}), BG._pend("p2", "op.midpoint_segment", "N_MG", {"a": "M_EF", "b": "G"})],
        ))
    for i, (a, b, h) in enumerate([(197, 7, 211), (199, 11, 223), (211, 13, 229), (223, 17, 233)]):
        s_nb.append(BG._tri_pyr(f"FIN_NB_STEEP_{i:02d}", "final_near_boundary_valid_controls", a, b, h, 3, 5, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["T", "U", "V"], "plane2": ["U", "V", "W"]}, "length_unit": "a"}], "final_near_boundary_valid_controls"))

    # 8. final_negative_structural_controls (30 neg)
    s_neg: list[dict[str, Any]] = []
    for i, (bad_op, bad_out, bad_refs) in enumerate([
        ("op.plane_through_three_points", "pl_bad", {"a": "E", "b": "E", "c": "F"}),
        ("op.line_through_points", "ln_bad", {"a": "H", "b": "H"}),
        ("op.intersect_planes", "ln_bad_par", {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}),
        ("op.project_line_to_plane", "ln_bad_perp", {"line": ["K", "E"], "plane": ["E", "F", "G"]}),
        ("op.plane_through_three_points", "pl_bad_col", {"a": "F", "b": "G", "c": "F"}),
        ("op.line_through_points", "ln_bad2", {"a": "F", "b": "F"}),
    ]):
        if "P'" in str(bad_refs):
            s_neg.append(BG._rect_prism(
                f"FIN_NEG_UPEND_{i:02d}", "final_negative_structural_controls", 983 + 4 * i, 991, 1009, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["P", "Q", "R"]}, "length_unit": "a"}],
                "final_negative_structural_controls",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            ))
        else:
            s_neg.append(BG._rect_pyr(
                f"FIN_NEG_UPEND_{i:02d}", "final_negative_structural_controls", 977 + 4 * i, 1013 + 2 * i, 1031, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["E", "F", "G"]}, "length_unit": "a"}],
                "final_negative_structural_controls",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "F"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            ))
    for i, (nm, kd, ax, r2, pts) in enumerate([
        ("FIN_NEG_CON0", "cone", 269, 3969, [(0, 0, 31), (29, 0, 61), (0, 43, 31)]),
        ("FIN_NEG_CON1", "cylinder", 271, 5041, [(0, 0, 47), (31, 0, 79), (0, 53, 47)]),
        ("FIN_NEG_DISJ2", "cylinder", 277, 361, [(127, 0, 0), (127, 23, 0), (127, 0, 37)]),
        ("FIN_NEG_DISJ3", "cone", 281, 441, [(0, 0, 307), (23, 0, 307), (0, 31, 307)]),
    ]):
        s_neg.append(BG.CT._make_curved_solid_spec(nm, "FIN_NEG", kind=kd, anchor=(0, 0, 0), apex_or_top=(0, 0, ax), r2=r2, planes={"pl_cut": pts}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "final_negative_structural_controls", "stratum": "final_negative_structural_controls", "expected_negative": True})
    s_neg.append(BG.CT._make_sphere_plane_spec("FIN_NEG_SPHD", "FIN_NEG", center=(23, 29, 31), r2=441, planes={"pl_cut": [(23, 29, 251), (47, 29, 251), (23, 61, 251)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "final_negative_structural_controls", "stratum": "final_negative_structural_controls", "expected_negative": True})
    s_neg.append(BG.CT._make_sphere_plane_spec("FIN_NEG_TANC", "FIN_NEG", center=(0, 0, 109), r2=11881, planes={"pl_cut": [(0, 0, 0), (29, 0, 0), (0, 37, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "final_negative_structural_controls", "stratum": "final_negative_structural_controls", "expected_negative": True})
    s_neg.append(BG._rect_pyr("FIN_NEG_DEGP", "final_negative_structural_controls", 1019, 1033, 1049, 0, 0, [{"goal_kind": "polygon_area", "operands": {"points": ["E", "E", "G"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    s_neg.append(BG._rect_pyr("FIN_NEG_COPL", "final_negative_structural_controls", 1021, 1039, 0, 19, 23, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    s_neg.append(BG._tri_pyr("FIN_NEG_DEGT", "final_negative_structural_controls", 1031, 1049, 0, 11, 13, [{"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    for i, (lx, ly, h, sx, sy) in enumerate([(1039, 1051, 1061, 29, 31), (1049, 1063, 1069, 37, 41), (1061, 1087, 1091, 43, 47)]):
        s_neg.append(BG._rect_prism(f"FIN_NEG_NOCIR_{i:02d}", "final_negative_structural_controls", lx, ly, h, sx, sy, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    for i, (lx, ly, h, sx, sy) in enumerate([(1069, 1091, 1097, 31, 37), (1087, 1093, 1103, 41, 43), (1091, 1097, 1109, 47, 53)]):
        s_neg.append(BG._rect_prism(f"FIN_NEG_NOINS_{i:02d}", "final_negative_structural_controls", lx, ly, h, sx, sy, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    for i, (a_v, b_v, h_v) in enumerate([(3117241, 1429318, 1913007), (3719233, 2143118, 2871011), (4319821, 2917414, 3619013), (4913779, 3419218, 4411019)]):
        s_neg.append(BG._tri_pyr(f"FIN_NEG_OVD_{i:02d}", "final_negative_structural_controls", a_v, b_v, h_v, 0, 0, [{"goal_kind": "segment_length", "operands": {"a": "V", "b": "W"}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    for i in range(3):
        s_neg.append(BG._rect_pyr(f"FIN_NEG_UNS_{i:02d}", "final_negative_structural_controls", 1093 + 4 * i, 1103 + 2 * i, 1117, 0, 0, [{"goal_kind": "unsupported_goal", "operands": {"reason": f"Final holdout out-of-inventory {i}"}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    s_neg.append(BG._rect_prism("FIN_NEG_PARI", "final_negative_structural_controls", 1109, 1123, 1151, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))
    s_neg.append(BG._rect_pyr("FIN_NEG_MISS", "final_negative_structural_controls", 1117, 1129, 1153, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "MISSING_PT", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "final_negative_structural_controls", expected_negative=True))

    return {
        "final_multi_goal_shared_prereq": s_mg,
        "final_deep_compositional_aux": s_deep,
        "final_multiplan_distinct_method": s_mpm,
        "final_skew_parallel_transfer": s_sk,
        "final_section_sphere_dihedral": s_sph,
        "final_mixed_domain_gram_unseen": s_mix,
        "final_near_boundary_valid_controls": s_nb,
        "final_negative_structural_controls": s_neg,
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)

    hist, sources = BRE.absorb_all_historical_and_prior(extra_paths=[(REL98_CONF_PATH, "rel98_confirmatory_eval")])
    seen_ids = set(hist["hist_ids"])
    seen_ex = set(hist["hist_exact_sigs"])
    seen_nm = set(hist["hist_norm_sigs"])

    planner = DynamicConstructionPlanner(mode="v2")
    budget_chk = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])

    raw_strata = _build_strata()
    final_strata: dict[str, list[dict[str, Any]]] = {}
    pos_count = neg_count = 0
    for sname, specs in raw_strata.items():
        kept: list[dict[str, Any]] = []
        for sp in specs:
            pid = str(sp["problem_id"])
            assert pid not in seen_ids, f"ID overlap: {pid}"
            it = BG.hydrate_agci_spec(sp)
            fr, gs = it["frame"], tuple(it["goal_specs"])
            es, ns = BG.BAF._canonical_geom_sig(fr, gs)
            assert es not in seen_ex, f"Exact sig overlap: {pid}"
            assert ns not in seen_nm, f"Norm sig overlap: {pid}"

            is_neg = bool(sp.get("expected_negative"))
            ora = BG.verify_spec_with_independent_oracle(it)
            if not is_neg:
                assert ora["ok"], f"Positive case {pid} failed oracle: {ora}"
                res = planner.plan(frame=fr, goal_specs=gs, budget=budget_chk)
                assert res.status == "GOAL_VERIFIED", f"Positive case {pid} failed planner check: {res.status} {res.failure_code}"
                sp_out = {**sp, "is_positive": True, "_geom_sig": es, "_norm_sig": ns, "_oracle_verified": True, "_oracle_answers": {str(k): v for k, v in ora["answers"].items()}}
                pos_count += 1
            else:
                assert not ora["ok"], f"Negative case {pid} succeeded unexpectedly in oracle: {ora}"
                res = planner.plan(frame=fr, goal_specs=gs, budget=budget_chk)
                assert res.status != "GOAL_VERIFIED", f"Negative case {pid} unexpectedly solved!"
                sp_out = {**sp, "is_positive": False, "_geom_sig": es, "_norm_sig": ns, "_oracle_verified": True, "_oracle_error_code": ora["error_code"]}
                neg_count += 1

            seen_ids.add(pid); seen_ex.add(es); seen_nm.add(ns)
            kept.append(sp_out)
        final_strata[sname] = kept
        print(f"  final stratum={sname}: {len(kept)} cases verified", flush=True)

    payload = {
        "schema_version": "sgcci-final-structural-holdout/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zero_overlap_guarantees": {
            "checked_sources": sources,
            "historical_ids_checked": len(hist["hist_ids"]),
            "historical_exact_sigs_checked": len(hist["hist_exact_sigs"]),
            "historical_norm_sigs_checked": len(hist["hist_norm_sigs"]),
            "zero_id_overlap": True, "zero_exact_sig_overlap": True, "zero_norm_sig_overlap": True,
        },
        "counts": {k: len(v) for k, v in final_strata.items()},
        "total_cases": sum(len(v) for v in final_strata.values()),
        "positive_total": pos_count,
        "negative_total": neg_count,
        "strata": final_strata,
    }
    raw_bytes = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    SPLITS_OUT.write_bytes(raw_bytes)
    corpus_sha = hashlib.sha256(raw_bytes).hexdigest()

    manifest = {
        "schema_version": "sgcci-final-structural-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "holdout_path": str(SPLITS_OUT),
        "holdout_sha256": corpus_sha,
        "strata_count": len(final_strata),
        "counts": payload["counts"],
        "total_cases": payload["total_cases"],
        "positive_total": pos_count,
        "negative_total": neg_count,
        "zero_overlap_guarantees": payload["zero_overlap_guarantees"],
    }
    (MANIFESTS_DIR / "sgcci_final_structural_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"FINAL STRUCTURAL HOLDOUT LOCKED: total={payload['total_cases']} pos={pos_count} neg={neg_count} sha256={corpus_sha[:16]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
