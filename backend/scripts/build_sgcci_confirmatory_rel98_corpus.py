# -*- coding: utf-8 -*-
"""Phase B Builder: Freeze Strictly Zero-Overlap Confirmatory Corpus (120 cases, 8 strata) + Rel98 Lock Receipt."""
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
import run_agci_cycle1_symbolic_and_quality as C1  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"structural-generalization-confidence-aware-construction-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
AMOCL_MANIFESTS = REPO_ROOT / "docs/evaluation/geometry/runs/adaptive-multi-objective-construction-learning/manifests"
TMP_SGCCI = Path(r"D:\tmp\axo-session2-sgcci")
SPLITS_OUT = TMP_SGCCI / "splits/rel98_confirmatory_eval.json"
DCP_FRESH_PATH = Path(r"D:\tmp\axo-session2-deep-compositional\splits\dcp_fresh_eval.json")
AMOCL_FRESH_PATH = Path(r"D:\tmp\axo-session2-amocl\splits\amocl_fresh_eval.json")


def absorb_all_historical_and_prior(extra_paths: list[tuple[Path, str]] | None = None) -> tuple[dict[str, Any], list[str]]:
    """Collect IDs, exact sigs & normalized sigs from ALL 13+ historical, MS, AD, AGCI, DCP & AMOCL corpora."""
    hist = BG.collect_historical_13_index()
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

    all_paths = [
        (Path(BG.SPLITS_OUT), "agci_splits"),
        (Path(BG.AD_SPLITS_PATH), "ad_splits"),
        (DCP_FRESH_PATH, "dcp_fresh_eval"),
        (Path(C0.MS_SPLITS_PATH), "ms_splits"),
        (AMOCL_FRESH_PATH, "amocl_fresh_eval"),
        *(extra_paths or []),
    ]
    for path, lbl in all_paths:
        if path.is_file():
            doc = json.loads(path.read_text(encoding="utf-8"))
            sources.append(lbl)
            for _k, v in doc.items():
                if isinstance(v, list):
                    for item in v:
                        if isinstance(item, dict):
                            _absorb_spec(item)
                elif isinstance(v, dict):
                    for arr in v.values():
                        if isinstance(arr, list):
                            for item in arr:
                                if isinstance(item, dict):
                                    _absorb_spec(item)
    return hist, sources


def _build_strata() -> dict[str, list[dict[str, Any]]]:
    # 1. conf_multi_goal_shared_prereq (16 pos)
    s_mg: list[dict[str, Any]] = []
    for i, (r, h) in enumerate([(701, 811), (709, 821), (719, 827), (727, 839), (733, 853), (739, 857)]):
        goals = [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ] if i % 2 == 0 else [
            {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ]
        s_mg.append(BG._hex_prism(f"CONF_MG_HEX_{i:02d}", "conf_multi_goal_shared_prereq", r, h, 0 if i < 4 else 23, 0, goals, "conf_multi_goal_shared_prereq"))
    for i in range(5):
        lx, ly, h = 743 + 4 * i, 769 + 2 * i, 863 + 6 * i
        s_mg.append(BG._rect_prism(
            f"CONF_MG_PR_{i:02d}", "conf_multi_goal_shared_prereq", lx, ly, h, 29 if i >= 2 else 0, 0,
            [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
            ],
            "conf_multi_goal_shared_prereq",
        ))
    for i in range(5):
        lx, ly, h = 751 + 6 * i, 787 + 4 * i, 877 + 2 * i
        s_mg.append(BG._rect_pyr(
            f"CONF_MG_PYR_{i:02d}", "conf_multi_goal_shared_prereq", lx, ly, h, 31 if i >= 2 else 0, 17 if i % 2 else 0,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
            "conf_multi_goal_shared_prereq",
        ))

    # 2. conf_deep_compositional_aux (14 pos - prime dims bounded for MAX_RADICAND<=10^12 on centroid cross products)
    s_deep: list[dict[str, Any]] = []
    for i, (a, b, h, sx, sy) in enumerate([
        (137, 163, 193, 29, 17), (139, 173, 197, 31, 19), (149, 179, 211, 37, 23),
        (151, 181, 223, 41, 29), (157, 191, 227, 43, 31),
    ]):
        s_deep.append(BG._tri_pyr(
            f"CONF_DEEP_CENT_{i:02d}", "conf_deep_compositional_aux", a, b, h, sx, sy,
            [{"goal_kind": "distance_point_plane", "operands": {"point": "G_c", "plane": ["T", "V", "W"]}, "length_unit": "a"}],
            "conf_deep_compositional_aux",
            pending=[
                BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "T", "b": "U"}),
                BG._pend("p2", "op.triangle_centroid", "G_c", {"a": "M_1", "b": "V", "c": "W"}),
                BG._pend("p_dist", "op.midpoint_segment", "D_unused", {"a": "U", "b": "V"}),
            ],
        ))
    for i, (a, b, h, w_x) in enumerate([
        (163, 197, 229, 53), (167, 199, 233, 59), (173, 211, 239, 61),
        (179, 223, 241, 67), (181, 227, 251, 71),
    ]):
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [23 + 2 * i, 37, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [w_x, b, 0]}
        s_deep.append(BG._cf_poly(
            f"CONF_DEEP_ORTH_{i:02d}", "conf_deep_compositional_aux", "CONF_ORTH", "conf_deep_compositional_aux", ss, coords,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
            ],
            pending=[BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"})],
        ))
    for i, (lx1, lx2, ly, h) in enumerate([
        (263, 137, 293, 331), (269, 139, 307, 337), (271, 149, 311, 347), (277, 151, 313, 349),
    ]):
        s_deep.append(BG._trapezoid_pyr(
            f"CONF_DEEP_TRAP_{i:02d}", "conf_deep_compositional_aux", lx1, lx2, ly, h, 0, 0,
            [{"goal_kind": "polygon_area", "operands": {"points": ["K", "E", "P_k"]}, "length_unit": "a"}],
            "conf_deep_compositional_aux",
            pending=[
                BG._pend("p1", "op.plane_through_three_points", "pl_kfg", {"a": "K", "b": "F", "c": "G"}),
                BG._pend("p2", "op.project_point_to_plane", "P_k", {"point": "E", "plane": "pl_kfg"}),
            ],
        ))

    # 3. conf_multiplan_distinct_method (14 pos - bounded primes to stay within MAX_RADICAND<=10^12)
    s_mpm: list[dict[str, Any]] = []
    for i in range(7):
        lx, ly, h = 211 + 6 * i, 251 + 4 * i, 281 + 2 * i
        gk = ("distance_skew_lines", "angle_plane_plane", "distance_point_plane")[i % 3]
        goals = (
            [{"goal_kind": gk, "operands": {"line1": ["K", "F"], "line2": ["E", "G"]}, "length_unit": "a"}]
            if gk == "distance_skew_lines"
            else [{"goal_kind": gk, "operands": {"plane1": ["K", "E", "F"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}]
            if gk == "angle_plane_plane"
            else [{"goal_kind": gk, "operands": {"point": "H", "plane": ["K", "F", "G"]}, "length_unit": "a"}]
        )
        s_mpm.append(BG._rect_pyr(f"CONF_MPM_PYR_{i:02d}", "conf_multiplan_distinct_method", lx, ly, h, 0, 0, goals, "conf_multiplan_distinct_method"))
    for i in range(7):
        lx, ly, h = 223 + 6 * i, 263 + 4 * i, 293 + 2 * i
        gk = ("distance_skew_lines", "section_area", "angle_line_plane")[i % 3]
        goals = (
            [{"goal_kind": gk, "operands": {"line1": ["P'", "S"], "line2": ["P", "Q"]}, "length_unit": "a"}]
            if gk == "distance_skew_lines"
            else [{"goal_kind": gk, "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"}]
            if gk == "section_area"
            else [{"goal_kind": gk, "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "R"]}, "length_unit": "a"}]
        )
        s_mpm.append(BG._rect_prism(f"CONF_MPM_PR_{i:02d}", "conf_multiplan_distinct_method", lx, ly, h, 0, 0, goals, "conf_multiplan_distinct_method"))

    # 4. conf_skew_parallel_transfer (12 pos - bounded primes within MAX_RADICAND)
    s_sk: list[dict[str, Any]] = []
    for i in range(6):
        lx, ly, h = 239 + 6 * i, 271 + 4 * i, 311 + 2 * i
        s_sk.append(BG._rect_prism(
            f"CONF_SKHT_RP_{i:02d}", "conf_skew_parallel_transfer", lx, ly, h, 19 + 2 * i, 13 + (i % 4),
            [
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "R"], "line2": ["Q", "S"]}, "length_unit": "a"},
            ],
            "conf_skew_parallel_transfer",
        ))
    for i in range(6):
        a, b, h = 257 + 6 * i, 283 + 4 * i, 317 + 2 * i
        s_sk.append(BG._tri_prism(
            f"CONF_SKHT_TP_{i:02d}", "conf_skew_parallel_transfer", a, b, h, 17 + 2 * i, 23 + (i % 3),
            [
                {"goal_kind": "angle_line_plane", "operands": {"line": ["M'", "P"], "plane": ["M", "N", "P"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"},
            ],
            "conf_skew_parallel_transfer",
        ))

    # 5. conf_section_sphere_dihedral (14 pos)
    s_sph: list[dict[str, Any]] = []
    for i, (hv, azv) in enumerate([(39, 80), (48, 55), (65, 72), (51, 140), (60, 91)]):
        gk = ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "circumscribed_sphere_radius")[i % 3]
        s_sph.append({
            "problem_id": f"CONF_SPH_H3_{i:02d}", "spec_kind": "cycle3", "split": "conf_section_sphere_dihedral",
            "family": "CONF_H3_SPHERE", "stratum": "conf_section_sphere_dihedral", "kind": "H3_insphere",
            "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": gk, "goal_specs": [{"goal_kind": gk, "operands": ({"apex": "S", "base": ["A", "B", "C", "D"]} if "circumscribed" in gk else {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}), "length_unit": "a"}],
        })
    for i, (lx, ly, h) in enumerate([(14, 70, 77), (88, 99, 132), (42, 70, 105)]):
        gk = ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference")[i % 3]
        s_sph.append(BG._rect_pyr(
            f"CONF_SPH_CS_{i:02d}", "conf_section_sphere_dihedral", lx, ly, h, 0, 0,
            [{"goal_kind": gk, "operands": {"sphere": f"sph_conf_{i}", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "conf_section_sphere_dihedral",
        ))
    for pid, ctr, r2, pls, gk in [
        ("CONF_H1_00", (29, 31, 17), 4225, {"pl_cut": [(68, 83, 17), (68, 83, 46), (60, 89, 17)]}, "sphere_plane_tangent_point"),
        ("CONF_H1_01", (23, 37, 19), 5329, {"pl_cut": [(59, 89, 19), (59, 89, 43), (53, 92, 19)]}, "sphere_plane_section_radius"),
        ("CONF_H1_02", (13, 41, 29), 6241, {"pl_cut": [(52, 93, 29), (52, 93, 57), (47, 97, 29)]}, "sphere_plane_section_area"),
    ]:
        s_sph.append(BG.CT._make_sphere_plane_spec(pid, "CONF_H1", center=ctr, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "conf_section_sphere_dihedral", "stratum": "conf_section_sphere_dihedral"})
    for pid, kd, anc, apx, r2, pls, gk in [
        ("CONF_H2_00", "cone", (0, 0, 0), (0, 0, 227), 5625, {"pl_cut": [(0, 0, 79), (23, 0, 79), (0, 31, 79)]}, "curved_section_area"),
        ("CONF_H2_01", "cylinder", (0, 0, 0), (0, 0, 239), 4761, {"pl_cut": [(0, 0, 83), (29, 0, 83), (0, 37, 83)]}, "curved_section_area"),
        ("CONF_H2_02", "cylinder", (0, 0, 0), (0, 0, 241), 6241, {"pl_cut": [(23, 41, 0), (23, -47, 0), (23, 41, 241)]}, "curved_section_area"),
    ]:
        s_sph.append(BG.CT._make_curved_solid_spec(pid, "CONF_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "conf_section_sphere_dihedral", "stratum": "conf_section_sphere_dihedral"})

    # 6. conf_mixed_domain_unseen_ops (14 pos)
    s_mix: list[dict[str, Any]] = []
    for i, ((ax, ay, ah), nb, db) in enumerate([
        ((3, 7, 13), 1000171, 1103), ((5, 9, 17), 1000183, 1109), ((7, 13, 19), 1000193, 1117),
        ((9, 17, 23), 1000211, 1123), ((11, 19, 29), 1000213, 1129),
    ]):
        lx, ly, h = Fraction(ax * nb, db), Fraction(ay * nb, db), Fraction(ah * nb, db)
        ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
        coords = {"K": [0, 0, str(h)], "E": [0, 0, 0], "F": [str(lx), 0, 0], "G": [str(lx), str(ly), 0], "H": [0, str(ly), 0]}
        s_mix.append(BG._cf_poly(
            f"CONF_MIX_LR_{i:02d}", "conf_mixed_domain_unseen_ops", "CONF_MIX_LRAT", "conf_mixed_domain_unseen_ops", ss, coords,
            [
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ],
        ))
    for i, (lx, ly, h) in enumerate([(827, 839, 853), (857, 859, 877), (881, 883, 887), (907, 911, 919), (929, 937, 941)]):
        s_mix.append(BG._rect_prism(
            f"CONF_MIX_CS_{i:02d}", "conf_mixed_domain_unseen_ops", lx, ly, h, 0, 0,
            [
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"},
            ],
            "conf_mixed_domain_unseen_ops",
        ))
    for i, (hv, azv) in enumerate([(84, 187), (57, 176), (33, 56), (36, 77)]):
        s_mix.append({
            "problem_id": f"CONF_MIX_H3_{i:02d}", "spec_kind": "cycle3", "split": "conf_mixed_domain_unseen_ops",
            "family": "CONF_MIX_H3", "stratum": "conf_mixed_domain_unseen_ops", "kind": "H3_insphere",
            "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_radius",
            "goal_specs": [
                {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            ],
        })

    # 7. conf_invariance_pairs (12 pos)
    s_inv: list[dict[str, Any]] = []
    ratios = [
        (701, 757, 811), (709, 761, 821), (719, 769, 823), (727, 773, 827),
        (733, 787, 829), (739, 797, 839), (743, 809, 853), (751, 811, 857),
        (757, 821, 859), (761, 823, 863), (769, 827, 877), (773, 829, 881),
    ]
    for i, (a, b, h) in enumerate(ratios):
        if i % 2 == 0:
            s_inv.append(BG._rect_pyr(
                f"CONF_INV_RP_{i:02d}", "conf_invariance_pairs", a, b, h, 23 if i >= 6 else 0, 0,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"},
                ],
                "conf_invariance_pairs", extra_meta={"invariance_control": True},
            ))
        else:
            s_inv.append(BG._tri_pyr(
                f"CONF_INV_TP_{i:02d}", "conf_invariance_pairs", a, b, h, 17 if i >= 7 else 0, 11 if i >= 7 else 0,
                [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "V"], "line2": ["U", "W"]}, "length_unit": "a"}],
                "conf_invariance_pairs", extra_meta={"invariance_control": True},
            ))

    # 8. conf_negative_controls (24 neg)
    s_neg: list[dict[str, Any]] = []
    for i, (bad_op, bad_out, bad_refs) in enumerate([
        ("op.plane_through_three_points", "pl_bad", {"a": "E", "b": "E", "c": "F"}),
        ("op.line_through_points", "ln_bad", {"a": "G", "b": "G"}),
        ("op.intersect_planes", "ln_bad_par", {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}),
        ("op.project_line_to_plane", "ln_bad_perp", {"line": ["K", "E"], "plane": ["E", "F", "G"]}),
        ("op.plane_through_three_points", "pl_bad_col", {"a": "E", "b": "F", "c": "E"}),
    ]):
        if "P'" in str(bad_refs):
            s_neg.append(BG._rect_prism(
                f"CONF_NEG_UPEND_{i:02d}", "conf_negative_controls", 887 + 4 * i, 899, 907, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["P", "Q", "R"]}, "length_unit": "a"}],
                "conf_negative_controls",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            ))
        else:
            s_neg.append(BG._rect_pyr(
                f"CONF_NEG_UPEND_{i:02d}", "conf_negative_controls", 883 + 4 * i, 907 + 2 * i, 929, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["E", "F", "G"]}, "length_unit": "a"}],
                "conf_negative_controls",
                pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "F"}), BG._pend("p_bad", bad_op, bad_out, bad_refs)],
                expected_negative=True,
            ))
    for i, (nm, kd, ax, r2, pts) in enumerate([
        ("CONF_NEG_CON0", "cone", 229, 3481, [(0, 0, 29), (23, 0, 53), (0, 41, 29)]),
        ("CONF_NEG_CON1", "cylinder", 233, 4489, [(0, 0, 41), (29, 0, 73), (0, 47, 41)]),
        ("CONF_NEG_DISJ2", "cylinder", 239, 289, [(113, 0, 0), (113, 19, 0), (113, 0, 31)]),
        ("CONF_NEG_DISJ3", "cone", 211, 361, [(0, 0, 251), (19, 0, 251), (0, 29, 251)]),
        ("CONF_NEG_DISJ4", "cylinder", 241, 225, [(0, 0, 269), (17, 0, 269), (0, 23, 269)]),
    ]):
        s_neg.append(BG.CT._make_curved_solid_spec(nm, "CONF_NEG", kind=kd, anchor=(0, 0, 0), apex_or_top=(0, 0, ax), r2=r2, planes={"pl_cut": pts}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "conf_negative_controls", "stratum": "conf_negative_controls", "expected_negative": True})
    s_neg.append(BG.CT._make_sphere_plane_spec("CONF_NEG_SPHD", "CONF_NEG", center=(19, 23, 29), r2=361, planes={"pl_cut": [(19, 23, 211), (43, 23, 211), (19, 59, 211)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "conf_negative_controls", "stratum": "conf_negative_controls", "expected_negative": True})
    s_neg.append(BG.CT._make_sphere_plane_spec("CONF_NEG_TANC", "CONF_NEG", center=(0, 0, 97), r2=9409, planes={"pl_cut": [(0, 0, 0), (23, 0, 0), (0, 31, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "conf_negative_controls", "stratum": "conf_negative_controls", "expected_negative": True})
    s_neg.append(BG._rect_pyr("CONF_NEG_DEGP", "conf_negative_controls", 911, 929, 941, 0, 0, [{"goal_kind": "polygon_area", "operands": {"points": ["E", "E", "G"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    s_neg.append(BG._rect_pyr("CONF_NEG_COPL", "conf_negative_controls", 919, 937, 0, 17, 19, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    s_neg.append(BG._rect_prism("CONF_NEG_NOINS", "conf_negative_controls", 929, 947, 953, 29, 31, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    s_neg.append(BG._rect_prism("CONF_NEG_NOCIR", "conf_negative_controls", 937, 953, 967, 23, 29, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    s_neg.append(BG._rect_prism("CONF_NEG_NOCIR2", "conf_negative_controls", 941, 967, 971, 31, 37, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    for i, (a_v, b_v, h_v) in enumerate([(2000083, 719993, 999983), (2000143, 839987, 1150007), (3000047, 1839991, 2099999)]):
        s_neg.append(BG._tri_pyr(f"CONF_NEG_OVD_{i:02d}", "conf_negative_controls", a_v, b_v, h_v, 0, 0, [{"goal_kind": "segment_length", "operands": {"a": "V", "b": "W"}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    for i in range(2):
        s_neg.append(BG._rect_pyr(f"CONF_NEG_UNS_{i:02d}", "conf_negative_controls", 947 + 4 * i, 971 + 2 * i, 983, 0, 0, [{"goal_kind": "unsupported_goal", "operands": {"reason": f"Confirmatory out-of-inventory {i}"}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    s_neg.append(BG._rect_prism("CONF_NEG_PARI", "conf_negative_controls", 953, 977, 991, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))
    s_neg.append(BG._rect_pyr("CONF_NEG_MISS", "conf_negative_controls", 967, 983, 997, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "MISSING_PT", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "conf_negative_controls", expected_negative=True))

    return {
        "conf_multi_goal_shared_prereq": s_mg,
        "conf_deep_compositional_aux": s_deep,
        "conf_multiplan_distinct_method": s_mpm,
        "conf_skew_parallel_transfer": s_sk,
        "conf_section_sphere_dihedral": s_sph,
        "conf_mixed_domain_unseen_ops": s_mix,
        "conf_invariance_pairs": s_inv,
        "conf_negative_controls": s_neg,
    }


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)

    hist, sources = absorb_all_historical_and_prior()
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
        print(f"  conf stratum={sname}: {len(kept)} cases verified", flush=True)

    payload = {
        "schema_version": "sgcci-confirmatory-rel98-corpus/1",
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
        "schema_version": "sgcci-confirmatory-rel98-manifest/1",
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
    (MANIFESTS_DIR / "rel98_confirmatory_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    amocl_m = json.loads((AMOCL_MANIFESTS / "amocl_checkpoints_manifest.json").read_text(encoding="utf-8"))
    rel98_entry = amocl_m["checkpoints"]["Unified_V5_rel98_linear"]
    lock_receipt = {
        "schema_version": "sgcci-rel98-candidate-lock-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_before_confirmatory_evaluation": True,
        "primary_candidate": {
            "arm_name": "Frozen_Rel98_noguard",
            "model_id": rel98_entry["model_id"],
            "file_sha256": rel98_entry["file_sha256"],
            "weights_sha256": rel98_entry["weights_sha256"],
            "feature_schema": rel98_entry["feature_schema"],
            "feature_dim": rel98_entry["feature_dim"],
            "controller": {**C1._MS_GUIDE_KW, "enforce_trained_domain_guard": False},
            "search_engine": "optimized-deep-prereq",
        },
        "locked_comparators": [
            "Shipped_V5_Optimized",
            "M0_deep_prereq",
            "M0_objective_aware_selector",
            "Frozen_MS_V1",
            "Frozen_93d",
            "Frozen_DCP_V4_full151",
        ],
        "locked_confirmatory_corpus_sha256": corpus_sha,
        "locked_budget": {"max_plans": 3, "max_depth": 8, "max_expanded_states": 250, "max_candidate_operators": 600, "max_wall_clock_ms": 2000.0},
        "primary_hypotheses": {
            "full_search_vs_m0_deep": {"metric": "positive_attempt_mean_expanded", "min_gain_vs_m0": 0.10, "require_ci95_upper_below_1": True, "zero_plan_loss_vs_m0_deep": True},
            "first_plan_vs_m0_deep": {"metric": "c_first_all_pos_attempt_mean_expanded", "min_gain_vs_m0": 0.10, "require_ci95_upper_below_1": True},
        },
    }
    (MANIFESTS_DIR / "rel98_candidate_lock_receipt.json").write_text(json.dumps(lock_receipt, indent=2) + "\n", encoding="utf-8")
    print(f"PHASE B CONFIRMATORY CORPUS LOCKED: total={payload['total_cases']} pos={pos_count} neg={neg_count} sha256={corpus_sha[:16]}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
