# -*- coding: utf-8 -*-
"""Cycle 4 Holdout Builder: Strictly Zero-Overlap Fresh Multi-Objective Compositional Benchmark (>=140 cases, 9 strata)."""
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
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"adaptive-multi-objective-construction-learning", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AMOCL = Path(r"D:\tmp\axo-session2-amocl")
SPLITS_OUT = TMP_AMOCL / "splits/amocl_fresh_eval.json"
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")


def _extend_with_all_prior_corpora(hist: dict[str, Any]) -> list[str]:
    """Collect exact + normalized signatures from ALL prior historical + MS + AD + AGCI + DCP corpora."""
    sources = ["historical_13_including_p75_s2_48"]

    def _absorb_spec(sp: dict[str, Any]) -> None:
        if sp.get("problem_id"):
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

    for path, lbl in (
        (Path(BG.SPLITS_OUT), "agci_splits"),
        (Path(BG.AD_SPLITS_PATH), "ad_splits"),
        (DCP_FRESH_PATH, "dcp_fresh_eval"),
        (Path(C0.MS_SPLITS_PATH), "ms_splits"),
    ):
        if path.is_file():
            doc = json.loads(path.read_text(encoding="utf-8"))
            sources.append(lbl)
            for k, v in doc.items():
                if isinstance(v, list):
                    for item in v:
                        if isinstance(item, dict):
                            _absorb_spec(item)
                elif isinstance(v, dict):
                    for _sk, arr in v.items():
                        if isinstance(arr, list):
                            for item in arr:
                                if isinstance(item, dict):
                                    _absorb_spec(item)
    return sources


def _build_multi_goal_shared_prereq() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    # 6 hex prisms (distinct primes >= 101)
    for i, (r, h) in enumerate([(101, 251), (103, 257), (107, 263), (109, 269), (113, 271), (127, 277)]):
        goals = [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ] if i % 2 == 0 else [
            {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ]
        specs.append(BG._hex_prism(f"AMOCL_MG_HEX_{i:02d}", "multi_goal_shared_prereq", r, h, 0 if i < 4 else 17, 0, goals, "multi_goal_shared_prereq"))

    # 6 rect prisms & 6 rect pyramids (3-goal shared prerequisite graphs, dims >= 307)
    for i in range(6):
        lx, ly, h = 307 + 4 * i, 331 + 2 * i, 353 + 6 * i
        specs.append(BG._rect_prism(
            f"AMOCL_MG_PR_{i:02d}", "multi_goal_shared_prereq", lx, ly, h, 19 if i >= 3 else 0, 0,
            [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
            ],
            "multi_goal_shared_prereq",
        ))
    for i in range(6):
        lx, ly, h = 313 + 6 * i, 347 + 4 * i, 379 + 2 * i
        specs.append(BG._rect_pyr(
            f"AMOCL_MG_PYR_{i:02d}", "multi_goal_shared_prereq", lx, ly, h, 23 if i >= 3 else 0, 11 if i % 2 else 0,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
            "multi_goal_shared_prereq",
        ))
    return specs


def _build_deep_compositional_aux() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    # 6 3-step midpoint -> centroid -> line -> distance_point_plane + distractors
    for i in range(6):
        a, b, h = 311 + 6 * i, 337 + 4 * i, 367 + 2 * i
        specs.append(BG._tri_pyr(
            f"AMOCL_DEEP_CENT_{i:02d}", "deep_compositional_aux", a, b, h, 17 + 2 * i, 13,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "G_c", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
            "deep_compositional_aux",
            pending=[
                BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "T", "b": "U"}),
                BG._pend("p2", "op.triangle_centroid", "G_c", {"a": "M_1", "b": "V", "c": "W"}),
                BG._pend("p_dist", "op.midpoint_segment", "D_unused", {"a": "U", "b": "V"}),
            ],
        ))
    # 6 orthocenter + projection chains on general triangle pyramids
    for i in range(6):
        a, b, h = 317 + 4 * i, 349 + 6 * i, 383 + 2 * i
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [19, 29, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [41 + 2 * i, b, 0]}
        specs.append(BG._cf_poly(
            f"AMOCL_DEEP_ORTH_{i:02d}", "deep_compositional_aux", "AMOCL_ORTH", "deep_compositional_aux", ss, coords,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
            ],
            pending=[BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"})],
        ))
    # 6 trapezoid pyramids with projection to plane + midpoint + polygon_area + unused plane distractor
    for i in range(6):
        lx1, lx2, ly, h = 331 + 4 * i, 181 + 2 * i, 359 + 6 * i, 397 + 2 * i
        specs.append(BG._trapezoid_pyr(
            f"AMOCL_DEEP_TRAP_{i:02d}", "deep_compositional_aux", lx1, lx2, ly, h, 0, 0,
            [{"goal_kind": "polygon_area", "operands": {"points": ["K", "E", "P_k"]}, "length_unit": "a"}],
            "deep_compositional_aux",
            pending=[
                BG._pend("p1", "op.plane_through_three_points", "pl_kfg", {"a": "K", "b": "F", "c": "G"}),
                BG._pend("p2", "op.project_point_to_plane", "P_k", {"point": "E", "plane": "pl_kfg"}),
            ],
        ))
    return specs


def _build_multiplan_distinct_method() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    # 9 rectangular pyramids & 9 rect prisms specifically configured for multi-method proofs (skew, dihedral, section)
    for i in range(9):
        lx, ly, h = 401 + 4 * i, 419 + 6 * i, 439 + 2 * i
        gk = ("distance_skew_lines", "angle_plane_plane", "distance_point_plane")[i % 3]
        if gk == "distance_skew_lines":
            goals = [{"goal_kind": gk, "operands": {"line1": ["K", "F"], "line2": ["E", "G"]}, "length_unit": "a"}]
        elif gk == "angle_plane_plane":
            goals = [{"goal_kind": gk, "operands": {"plane1": ["K", "E", "F"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}]
        else:
            goals = [{"goal_kind": gk, "operands": {"point": "H", "plane": ["K", "F", "G"]}, "length_unit": "a"}]
        specs.append(BG._rect_pyr(f"AMOCL_MPM_PYR_{i:02d}", "multiplan_distinct_method", lx, ly, h, 0, 0, goals, "multiplan_distinct_method"))

    for i in range(9):
        lx, ly, h = 409 + 6 * i, 431 + 4 * i, 457 + 2 * i
        gk = ("distance_skew_lines", "section_area", "angle_line_plane")[i % 3]
        if gk == "distance_skew_lines":
            goals = [{"goal_kind": gk, "operands": {"line1": ["P'", "S"], "line2": ["P", "Q"]}, "length_unit": "a"}]
        elif gk == "section_area":
            goals = [{"goal_kind": gk, "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"}]
        else:
            goals = [{"goal_kind": gk, "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "R"]}, "length_unit": "a"}]
        specs.append(BG._rect_prism(f"AMOCL_MPM_PR_{i:02d}", "multiplan_distinct_method", lx, ly, h, 0, 0, goals, "multiplan_distinct_method"))
    return specs


def _build_skew_parallel_height_transfer() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    for i in range(8):
        lx, ly, h = 421 + 4 * i, 443 + 6 * i, 461 + 2 * i
        sx, sy = 23 + 2 * i, 17 + (i % 4)
        goals = [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "R"], "line2": ["Q", "S"]}, "length_unit": "a"},
        ]
        specs.append(BG._rect_prism(f"AMOCL_SKHT_RP_{i:02d}", "skew_parallel_height_transfer", lx, ly, h, sx, sy, goals, "skew_parallel_height_transfer"))
    for i in range(8):
        a, b, h = 433 + 6 * i, 449 + 4 * i, 467 + 2 * i
        sx, sy = 19 + 2 * i, 29 + (i % 3)
        goals = [
            {"goal_kind": "angle_line_plane", "operands": {"line": ["M'", "P"], "plane": ["M", "N", "P"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"},
        ]
        specs.append(BG._tri_prism(f"AMOCL_SKHT_TP_{i:02d}", "skew_parallel_height_transfer", a, b, h, sx, sy, goals, "skew_parallel_height_transfer"))
    return specs


def _build_section_sphere_dihedral() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    # 6 H3 large Pythagorean square pyramids (ap^2 = hv^2 + azv^2!)
    h3_triples = [
        (220, 231),  # 20*11, 21*11 -> 29*11 = 319
        (132, 385),  # 12*11, 35*11 -> 37*11 = 407
        (196, 315),  # 28*7,  45*7  -> 53*7  = 371
        (112, 441),  # 16*7,  63*7  -> 65*7  = 455
        (180, 385),  # 36*5,  77*5  -> 85*5  = 425
        (77, 420),   # 11*7,  60*7  -> 61*7  = 427
    ]
    for i, (hv, azv) in enumerate(h3_triples):
        gk = ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "circumscribed_sphere_radius")[i % 3]
        specs.append({
            "problem_id": f"AMOCL_SPH_H3_{i:02d}",
            "spec_kind": "cycle3",
            "split": "section_sphere_dihedral",
            "family": "AMOCL_H3_SPHERE",
            "stratum": "section_sphere_dihedral",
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

    # 4 distinct-aspect-ratio Pythagorean quadruple circumsphere -> sphere_plane sections
    csph_quads = [
        (51, 68, 204),    # 3:4:12 * 17 -> R^2*4 = 221^2
        (84, 112, 147),   # 12:16:21 * 7 -> R^2*4 = 203^2
        (75, 180, 260),   # 15:36:52 * 5 -> R^2*4 = 325^2
        (49, 168, 420),   # 7:24:60 * 7 -> R^2*4 = 455^2
    ]
    for i, (lx, ly, h) in enumerate(csph_quads):
        gk = ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference")[i % 3]
        specs.append(BG._rect_pyr(
            f"AMOCL_SPH_CS_{i:02d}", "section_sphere_dihedral", lx, ly, h, 0, 0,
            [{"goal_kind": gk, "operands": {"sphere": f"sph_am_{i}", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "section_sphere_dihedral",
        ))

    # 4 fresh H1 sphere-plane & 4 fresh H2 curved solid sections (unique normalized plane/center geometries)
    h1_defs = [
        ("AMOCL_H1_00", (19, 23, 29), 2809, {"pl_cut": [(47, 68, 29), (47, 68, 52), (2, 96, 29)]}, "sphere_plane_tangent_point"),
        ("AMOCL_H1_01", (17, 31, 13), 7225, {"pl_cut": [(41, 63, 13), (41, 63, 44), (37, 66, 13)]}, "sphere_plane_section_radius"),
        ("AMOCL_H1_02", (11, 29, 37), 9409, {"pl_cut": [(47, 77, 37), (47, 77, 78), (43, 80, 37)]}, "sphere_plane_section_area"),
        ("AMOCL_H1_03", (23, 13, 41), 10201, {"pl_cut": [(43, 13, 62), (43, 50, 62), (22, 13, 82)]}, "sphere_plane_section_radius"),
    ]
    for pid, ctr, r2, pls, gk in h1_defs:
        specs.append(BG.CT._make_sphere_plane_spec(pid, "AMOCL_H1", center=ctr, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "section_sphere_dihedral", "stratum": "section_sphere_dihedral"})

    h2_defs = [
        ("AMOCL_H2_00", "cone", (0, 0, 0), (0, 0, 193), 4225, {"pl_cut": [(0, 0, 67), (17, 0, 67), (0, 29, 67)]}, "curved_section_area"),
        ("AMOCL_H2_01", "cone", (0, 0, 0), (0, 0, 197), 5329, {"pl_cut": [(0, 0, 197), (19, 31, 0), (-29, 31, 0)]}, "curved_section_area"),
        ("AMOCL_H2_02", "cylinder", (0, 0, 0), (0, 0, 211), 3721, {"pl_cut": [(0, 0, 73), (23, 0, 73), (0, 31, 73)]}, "curved_section_area"),
        ("AMOCL_H2_03", "cylinder", (0, 0, 0), (0, 0, 223), 5625, {"pl_cut": [(19, 37, 0), (19, -43, 0), (19, 37, 223)]}, "curved_section_area"),
    ]
    for pid, kd, anc, apx, r2, pls, gk in h2_defs:
        specs.append(BG.CT._make_curved_solid_spec(pid, "AMOCL_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "section_sphere_dihedral", "stratum": "section_sphere_dihedral"})
    return specs


def _build_degenerate_contradictory_negative() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    # 4 contradictory unused pending premises (fresh dims >= 487)
    for i, (bad_op, bad_out, bad_refs) in enumerate([
        ("op.plane_through_three_points", "pl_bad", {"a": "E", "b": "E", "c": "F"}),
        ("op.line_through_points", "ln_bad", {"a": "G", "b": "G"}),
        ("op.intersect_planes", "ln_bad_par", {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}),
        ("op.project_line_to_plane", "ln_bad_perp", {"line": ["K", "E"], "plane": ["E", "F", "G"]}),
    ]):
        if "P'" in str(bad_refs):
            sp = BG._rect_prism(
                f"AMOCL_NEG_UPEND_{i:02d}", "degenerate_contradictory_negative", 487 + 4 * i, 491, 503, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["P", "Q", "R"]}, "length_unit": "a"}],
                "degenerate_contradictory_negative",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            )
        else:
            sp = BG._rect_pyr(
                f"AMOCL_NEG_UPEND_{i:02d}", "degenerate_contradictory_negative", 499 + 4 * i, 509 + 2 * i, 521, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["E", "F", "G"]}, "length_unit": "a"}],
                "degenerate_contradictory_negative",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "F"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            )
        specs.append(sp)

    # 4 clipped oblique / disjoint curved sections (fresh unique normalized ratios >= 167)
    specs.append(BG.CT._make_curved_solid_spec("AMOCL_NEG_CON0", "AMOCL_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 181), r2=2809, planes={"pl_cut": [(0, 0, 23), (19, 0, 41), (0, 37, 23)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "degenerate_contradictory_negative", "stratum": "degenerate_contradictory_negative", "expected_negative": True})
    specs.append(BG.CT._make_curved_solid_spec("AMOCL_NEG_CON1", "AMOCL_NEG", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 167), r2=3721, planes={"pl_cut": [(0, 0, 37), (23, 0, 67), (0, 41, 37)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "degenerate_contradictory_negative", "stratum": "degenerate_contradictory_negative", "expected_negative": True})
    specs.append(BG.CT._make_curved_solid_spec("AMOCL_NEG_DISJ2", "AMOCL_NEG", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 193), r2=169, planes={"pl_cut": [(97, 0, 0), (97, 17, 0), (97, 0, 29)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "degenerate_contradictory_negative", "stratum": "degenerate_contradictory_negative", "expected_negative": True})
    specs.append(BG.CT._make_curved_solid_spec("AMOCL_NEG_DISJ3", "AMOCL_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 163), r2=196, planes={"pl_cut": [(0, 0, 211), (17, 0, 211), (0, 23, 211)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "degenerate_contradictory_negative", "stratum": "degenerate_contradictory_negative", "expected_negative": True})

    # 3 disjoint sphere / tangent-asked-as-circle / degenerate polygon
    specs.append(BG.CT._make_sphere_plane_spec("AMOCL_NEG_SPHD", "AMOCL_NEG", center=(17, 19, 23), r2=289, planes={"pl_cut": [(17, 19, 191), (41, 19, 191), (17, 53, 191)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "degenerate_contradictory_negative", "stratum": "degenerate_contradictory_negative", "expected_negative": True})
    specs.append(BG.CT._make_sphere_plane_spec("AMOCL_NEG_TANC", "AMOCL_NEG", center=(0, 0, 89), r2=7921, planes={"pl_cut": [(0, 0, 0), (19, 0, 0), (0, 29, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "degenerate_contradictory_negative", "stratum": "degenerate_contradictory_negative", "expected_negative": True})
    specs.append(BG._rect_pyr("AMOCL_NEG_DEGP", "degenerate_contradictory_negative", 523, 541, 547, 0, 0, [{"goal_kind": "polygon_area", "operands": {"points": ["E", "E", "G"]}, "length_unit": "a"}], "degenerate_contradictory_negative", expected_negative=True))

    # 3 non-inscribable/non-circumscribable oblique prisms
    specs.append(BG._rect_prism("AMOCL_NEG_NOINS", "degenerate_contradictory_negative", 509, 521, 541, 23, 29, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "degenerate_contradictory_negative", expected_negative=True))
    specs.append(BG._rect_prism("AMOCL_NEG_NOCIR", "degenerate_contradictory_negative", 523, 547, 557, 19, 23, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "degenerate_contradictory_negative", expected_negative=True))
    specs.append(BG._rect_pyr("AMOCL_NEG_COPL", "degenerate_contradictory_negative", 541, 557, 0, 11, 13, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "degenerate_contradictory_negative", expected_negative=True))
    return specs


def _build_underdetermined_negative() -> list[dict[str, Any]]:
    specs: list[dict[str, Any]] = []
    # 4 over-domain square-free > MAX_RADICAND (distinct normalized aspect ratios, a^2+b^2 = 2 mod 4 > 2*MAX_RADICAND)
    for i, (a_v, b_v, h_v) in enumerate([
        (2000003, 619991, 919991),
        (2000023, 829991, 1129999),
        (2000039, 1039999, 1349999),
        (3000017, 1739993, 1989991),
    ]):
        specs.append(BG._tri_pyr(
            f"AMOCL_UND_OVD_{i:02d}", "underdetermined_negative", a_v, b_v, h_v, 0, 0,
            [{"goal_kind": "segment_length", "operands": {"a": "V", "b": "W"}, "length_unit": "a"}],
            "underdetermined_negative", expected_negative=True,
        ))
    # 4 unsupported_goal
    for i in range(4):
        specs.append(BG._rect_pyr(
            f"AMOCL_UND_UNS_{i:02d}", "underdetermined_negative", 563 + 2 * i, 571 + 4 * i, 587 + 6 * i, 0, 0,
            [{"goal_kind": "unsupported_goal", "operands": {"reason": f"AMOCL out-of-inventory test {i}"}, "length_unit": "a"}],
            "underdetermined_negative", expected_negative=True,
        ))
    # 4 parallel plane intersection / non-parallel distance_planes / collinear angle
    specs.append(BG._rect_prism("AMOCL_UND_PARI", "underdetermined_negative", 569, 577, 593, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "underdetermined_negative", expected_negative=True))
    specs.append(BG._rect_prism("AMOCL_UND_NPAR", "underdetermined_negative", 571, 587, 599, 0, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P", "Q", "P'"]}, "length_unit": "a"}], "underdetermined_negative", expected_negative=True))
    specs.append(BG._rect_pyr("AMOCL_UND_MISS", "underdetermined_negative", 577, 593, 601, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "MISSING_PT", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "underdetermined_negative", expected_negative=True))
    specs.append(BG._rect_pyr("AMOCL_UND_LINE", "underdetermined_negative", 587, 601, 607, 0, 0, [{"goal_kind": "distance_point_line", "operands": {"point": "F", "line": ["E", "E"]}, "length_unit": "a"}], "underdetermined_negative", expected_negative=True))
    return specs


def _build_scale_label_invariance_control() -> list[dict[str, Any]]:
    """16 distinct fresh aspect ratios tagged for runtime k=3 scaling + vertex rename invariance auditing."""
    specs: list[dict[str, Any]] = []
    ratios = [
        (307, 359, 419), (311, 367, 431), (313, 373, 439), (317, 379, 443),
        (331, 383, 449), (337, 389, 457), (347, 397, 461), (349, 401, 463),
        (353, 409, 467), (359, 419, 479), (367, 421, 487), (373, 431, 491),
        (379, 433, 499), (383, 439, 503), (389, 443, 509), (397, 449, 521),
    ]
    for i, (a, b, h) in enumerate(ratios):
        if i % 2 == 0:
            goals = [
                {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"},
            ]
            sp = BG._rect_pyr(f"AMOCL_INV_RP_{i:02d}", "scale_label_invariance_control", a, b, h, 17 if i >= 8 else 0, 0, goals, "scale_label_invariance_control", extra_meta={"invariance_control": True})
        else:
            goals = [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "V"], "line2": ["U", "W"]}, "length_unit": "a"},
            ]
            sp = BG._tri_pyr(f"AMOCL_INV_TP_{i:02d}", "scale_label_invariance_control", a, b, h, 13 if i >= 9 else 0, 7 if i >= 9 else 0, goals, "scale_label_invariance_control", extra_meta={"invariance_control": True})
        specs.append(sp)
    return specs


def _build_mixed_domain_unseen_ops() -> list[dict[str, Any]]:
    """16 valid problems combining goal/operator sets outside agci_train domain to test domain-guard vs relational transfer."""
    specs: list[dict[str, Any]] = []
    # 6 large rational distance/section problems + 5 circumscribed_sphere_radius + 5 inscribed_sphere_radius
    for i, ((ax, ay, ah), nb, db) in enumerate([
        ((3, 5, 11), 1000081, 991),
        ((5, 7, 13), 1000099, 1013),
        ((7, 11, 17), 1000117, 1021),
        ((11, 13, 19), 1000121, 1031),
        ((5, 13, 21), 1000133, 1033),
        ((7, 17, 23), 1000151, 1039),
    ]):
        lx, ly, h = Fraction(ax * nb, db), Fraction(ay * nb, db), Fraction(ah * nb, db)
        ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
        coords = {"K": [0, 0, str(h)], "E": [0, 0, 0], "F": [str(lx), 0, 0], "G": [str(lx), str(ly), 0], "H": [0, str(ly), 0]}
        specs.append(BG._cf_poly(
            f"AMOCL_MIX_LR_{i:02d}", "mixed_domain_unseen_ops", "AMOCL_MIX_LRAT", "mixed_domain_unseen_ops", ss, coords,
            [
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
        ))
    # 5 right rect prisms with circumscribed_sphere_radius + solid_volume
    for i, (lx, ly, h) in enumerate([(601, 613, 617), (619, 631, 641), (643, 647, 653), (659, 661, 673), (677, 683, 691)]):
        specs.append(BG._rect_prism(
            f"AMOCL_MIX_CS_{i:02d}", "mixed_domain_unseen_ops", lx, ly, h, 0, 0,
            [
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
            ],
            "mixed_domain_unseen_ops",
        ))
    # 5 H3 pyramids asking both inscribed_sphere_radius + solid_volume (distinct Pythagorean triples)
    extra_h3 = [
        (104, 153),  # 104^2 + 153^2 = 185^2
        (135, 352),  # 135^2 + 352^2 = 377^2
        (115, 252),  # 115^2 + 252^2 = 277^2
        (207, 224),  # 207^2 + 224^2 = 305^2
        (95, 168),   # 95^2 + 168^2 = 193^2
    ]
    for i, (hv, azv) in enumerate(extra_h3):
        specs.append({
            "problem_id": f"AMOCL_MIX_H3_{i:02d}",
            "spec_kind": "cycle3",
            "split": "mixed_domain_unseen_ops",
            "family": "AMOCL_MIX_H3",
            "stratum": "mixed_domain_unseen_ops",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_radius",
            "goal_specs": [
                {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            ],
        })
    return specs


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)

    hist = BG.collect_historical_13_index()
    checked_sources = _extend_with_all_prior_corpora(hist)

    raw_strata = {
        "multi_goal_shared_prereq": _build_multi_goal_shared_prereq(),
        "deep_compositional_aux": _build_deep_compositional_aux(),
        "multiplan_distinct_method": _build_multiplan_distinct_method(),
        "skew_parallel_height_transfer": _build_skew_parallel_height_transfer(),
        "section_sphere_dihedral": _build_section_sphere_dihedral(),
        "degenerate_contradictory_negative": _build_degenerate_contradictory_negative(),
        "underdetermined_negative": _build_underdetermined_negative(),
        "scale_label_invariance_control": _build_scale_label_invariance_control(),
        "mixed_domain_unseen_ops": _build_mixed_domain_unseen_ops(),
    }

    seen_ids = set(hist["hist_ids"])
    seen_ex = set(hist["hist_exact_sigs"])
    seen_nm = set(hist["hist_norm_sigs"])

    planner = DynamicConstructionPlanner(mode="v2")
    budget_chk = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])

    final_strata: dict[str, list[dict[str, Any]]] = {}
    pos_count = 0
    neg_count = 0
    for sname, specs in raw_strata.items():
        kept: list[dict[str, Any]] = []
        for sp in specs:
            pid = str(sp["problem_id"])
            assert pid not in seen_ids, f"ID overlap: {pid}"
            it = BG.hydrate_agci_spec(sp)
            fr = it["frame"]
            gs = tuple(it["goal_specs"])
            es, ns = BG.BAF._canonical_geom_sig(fr, gs)
            assert es not in seen_ex, f"Exact sig overlap with prior/self corpus: {pid} ({sname})"
            assert ns not in seen_nm, f"Normalized sig overlap with prior/self corpus: {pid} ({sname})"

            is_neg = bool(sp.get("expected_negative"))
            ora = BG.verify_spec_with_independent_oracle(it)
            if not is_neg:
                assert ora["ok"], f"Positive case {pid} failed oracle: {ora}"
                # Also verify M0_deep solves it cleanly so oracle+solver consistency is 100% locked
                res = planner.plan(frame=fr, goal_specs=gs, budget=budget_chk)
                assert res.status == "GOAL_VERIFIED", f"Positive case {pid} failed planner check: {res.status} {res.failure_code} {res.failure_detail}"
                sp_out = {
                    **sp,
                    "is_positive": True,
                    "_geom_sig": es,
                    "_norm_sig": ns,
                    "_oracle_verified": True,
                    "_oracle_answers": {str(k): v for k, v in ora["answers"].items()},
                }
                pos_count += 1
            else:
                assert not ora["ok"], f"Negative case {pid} succeeded unexpectedly in oracle: {ora}"
                res = planner.plan(frame=fr, goal_specs=gs, budget=budget_chk)
                assert res.status != "GOAL_VERIFIED", f"Negative case {pid} was unexpectedly solved by planner!"
                sp_out = {
                    **sp,
                    "is_positive": False,
                    "_geom_sig": es,
                    "_norm_sig": ns,
                    "_oracle_verified": True,
                    "_oracle_error_code": ora["error_code"],
                }
                neg_count += 1

            seen_ids.add(pid)
            seen_ex.add(es)
            seen_nm.add(ns)
            kept.append(sp_out)
        final_strata[sname] = kept
        print(f"  stratum={sname}: {len(kept)} cases verified", flush=True)

    payload = {
        "schema_version": "amocl-fresh-eval-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zero_overlap_guarantees": {
            "checked_sources": checked_sources,
            "historical_ids_checked": len(hist["hist_ids"]),
            "historical_exact_sigs_checked": len(hist["hist_exact_sigs"]),
            "historical_norm_sigs_checked": len(hist["hist_norm_sigs"]),
            "zero_id_overlap": True,
            "zero_exact_sig_overlap": True,
            "zero_norm_sig_overlap": True,
        },
        "counts": {k: len(v) for k, v in final_strata.items()},
        "total_cases": sum(len(v) for v in final_strata.values()),
        "positive_total": pos_count,
        "negative_total": neg_count,
        "strata": final_strata,
    }
    raw_bytes = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    SPLITS_OUT.write_bytes(raw_bytes)
    file_sha = hashlib.sha256(raw_bytes).hexdigest()

    manifest = {
        "schema_version": "amocl-fresh-eval-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "holdout_path": str(SPLITS_OUT),
        "holdout_sha256": file_sha,
        "strata_count": len(final_strata),
        "counts": payload["counts"],
        "total_cases": payload["total_cases"],
        "positive_total": pos_count,
        "negative_total": neg_count,
        "zero_overlap_guarantees": payload["zero_overlap_guarantees"],
    }
    (MANIFESTS_DIR / "amocl_fresh_eval_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"AMOCL FRESH HOLDOUT LOCKED: total={payload['total_cases']} pos={pos_count} neg={neg_count} strata={len(final_strata)} sha256={file_sha[:16]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
