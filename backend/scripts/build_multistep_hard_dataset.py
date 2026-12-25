# -*- coding: utf-8 -*-
"""Cycle 1 (Phase C3-C5, D1-D6): Preregistered Disjoint Benchmark Partition,
Hard-Decision Mining & Censored Long-Horizon Counterfactual Rollouts.

Strictly segregates:
- `ms_dev`: development / mining / training / ablation split ONLY.
- `ms_final_eval` & `ms_structural_holdout`: constructed, verified frame-valid,
  and SHA-256 frozen BEFORE any training, feature selection, or gate tuning.
- Prior benchmarks (`Prospective_75`, `S2_48`, `Bridged_D144_DC_and_LFA12`,
  `Vi-138`, `dev_v6`, `eval_v6`, `VC79`, `structured_701`): tagged strictly as
  `EXPOSED_REGRESSION_AND_DIAGNOSTIC`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import model2_experiment_dir, resolve_script_out_dir  # noqa: E402

import argparse
import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import heapq
import itertools
import json
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import construction_policy_pipeline as PIPE  # noqa: E402
import run_model2_v6_campaign as V6  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.objects import (  # noqa: E402
    CurvedSolidWitness,
    SphereWitness,
)
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    GoalSpec,
    evaluate_goal_if_witnessed,
)
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _collect_typed_views,
    _compute_goal_heuristic,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.state import (  # noqa: E402
    InitialGeometryFrame,
    PendingConstruction,
    build_initial_frame,
    make_initial_search_state,
)
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402

DEV_FAMILIES = V6.DEV_V6_FAMILIES
EVAL_FAMILIES = V6.EVAL_V6_FAMILIES

# 9-class Censored Outcome Taxonomy (Phase C5)
OUTCOME_9CLASS = (
    "VERIFIED_PREFERRED_ACTION",
    "VERIFIED_VALID_SUCCESSFUL",
    "VERIFIED_VALID_SUBOPTIMAL",
    "VERIFIED_EQUIVALENT_ACTION",
    "REJECTED_INVALID",
    "PROVEN_DEAD_END",
    "VALID_UNEXPLORED",
    "BUDGET_EXHAUSTED_CONTINUATION",
    "UNKNOWN_OUTCOME",
)


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _item_problem_spec_to_input(prob: dict[str, Any]) -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    kind = prob.get("spec_kind", "pipeline")
    if kind == "cycle3":
        spec = dict(prob)
        spec.setdefault("case_id", prob["problem_id"])
        fr, gs = V6._hydrate_cycle3_case(spec)
        if prob.get("goal_specs"):
            gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in prob["goal_specs"])
        return fr, gs
    if kind == "custom_frame":
        cs = prob["custom_frame"]
        eye = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
        g_strs = tuple(tuple(str(x) for x in r) for r in cs.get("metric_strs", eye))
        g_mat = M.Metric(tuple(tuple(Fraction(x) for x in r) for r in g_strs))
        pts = {k: E.Vec3(*(Fraction(str(x)) for x in v)) for k, v in cs["coords"].items()}
        solid_spec = dict(cs["solid_spec"])
        poly = None
        if cs.get("kind") == "polyhedron":
            from app.simulation.construction.state import _extract_solid_polyhedron

            poly, _, _ = _extract_solid_polyhedron(solid_spec, pts)
        pends = tuple(
            PendingConstruction(
                req_id=p["req_id"],
                operator_id=p["operator_id"],
                output_label=p["output_label"],
                input_refs=dict(p["input_refs"]),
                params=dict(p.get("params") or {}),
            )
            for p in cs.get("pending") or ()
        )
        fr = InitialGeometryFrame(
            case_id=prob["problem_id"],
            problem_text=cs["problem_text"],
            length_unit="a",
            chart_metric=g_mat,
            chart_metric_strs=g_strs,
            points=pts,
            lines={},
            segments={},
            planes={},
            polyhedron=poly,
            given_relations=tuple(tuple(r) for r in cs.get("given_relations", ())),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=pends,
            spheres={
                k: SphereWitness(E.Vec3(*(Fraction(x) for x in v["center"])), Fraction(v["r2"]), E.Vec3(*(Fraction(x) for x in v["center"])))
                for k, v in (cs.get("spheres") or {}).items()
            },
            curved_solids={
                k: CurvedSolidWitness(v["solid_kind"], E.Vec3(*(Fraction(x) for x in v["anchor"])), E.Vec3(*(Fraction(x) for x in v["top"])), Fraction(v["r2"]))
                for k, v in (cs.get("curved_solids") or {}).items()
            },
        )
        goals = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in prob["goal_specs"])
        return fr, goals
    return PIPE.problem_to_planner_input(prob)


def _sample_coupled_multigoal(solid: dict[str, Any], fr: InitialGeometryFrame, rng: random.Random) -> list[dict[str, Any]] | None:
    """Create coupled multi-goal problems sharing an apex, base plane, edge, or circumcenter."""
    pts = {lbl: fr.points[lbl] for lbl in solid["roles"] if lbl in fr.points}
    roles = solid["roles"]
    apex = next((k for k, v in roles.items() if v == "apex"), None)
    base = [k for k, v in sorted(roles.items(), key=lambda x: x[1]) if v.startswith("base")]
    top = [k for k, v in sorted(roles.items(), key=lambda x: x[1]) if v.startswith("top")]
    if len(base) < 3:
        return None
    vg = solid["volume_goal"]
    fam = solid["family"]
    mode = rng.choice(["vol_dist_face", "dihedral_inter_vol", "circ_dist_seg", "skew_dist_angle"])
    if apex and apex in pts and len(base) >= 3:
        b0, b1, b2 = base[0], base[1], base[2]
        if mode == "vol_dist_face":
            # Distance from base vertex perpendicular-adjacent + solid volume + angle(line, base)
            target_pt = b2 if len(base) <= 3 else base[2]
            pl_lat = [apex, b0, b1]
            if E.Plane3.through(*(pts[x] for x in pl_lat)).signed_eval(pts[target_pt]) != 0:
                return [
                    {"goal_kind": "distance_point_plane", "operands": {"point": target_pt, "plane": pl_lat}},
                    {"goal_kind": "solid_volume", "operands": dict(vg)},
                ]
        elif mode == "dihedral_inter_vol":
            p1, p2 = [apex, b1, b2], base[:3]
            n1 = E.Plane3.through(*(pts[x] for x in p1)).normal
            n2 = E.Plane3.through(*(pts[x] for x in p2)).normal
            if not n1.cross(n2).is_zero():
                return [
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": p1, "plane2": p2}},
                    {"goal_kind": "construct_intersection_line", "operands": {"plane1": p1, "plane2": p2}},
                    {"goal_kind": "solid_volume", "operands": dict(vg)},
                ]
        elif mode == "circ_dist_seg" and fam in ("F2_square_prism", "F4_square_pyramid_perp_edge", "F6_right_tri_pyramid_perp_edge", "F8_regular_square_pyramid", "F9_regular_tri_pyramid", "F12_cube", "F3_regular_tri_prism", "F7_equilateral_pyramid_perp_edge", "F11_right_tri_prism", "F13_regular_hex_pyramid", "F14_regular_hex_prism", "F21_square_pyramid_perp_second_vertex", "F5_rect_pyramid_perp_edge", "F15_rect_pyramid_perp_second_vertex"):
            return [
                {"goal_kind": "circumscribed_sphere_radius", "operands": dict(vg)},
                {"goal_kind": "angle_line_plane", "operands": {"line": [apex, base[-1]], "plane": base[:3]}},
            ]
    if top and len(top) >= 3:
        pl_slant = [top[0], base[1], base[2]]
        n1 = E.Plane3.through(*(pts[x] for x in pl_slant)).normal
        n2 = E.Plane3.through(*(pts[x] for x in base[:3])).normal
        if not n1.cross(n2).is_zero():
            if mode == "skew_dist_angle":
                return [
                    {"goal_kind": "distance_skew_lines", "operands": {"line1": [top[0], base[1]], "line2": [base[0], base[2]]}},
                    {"goal_kind": "angle_lines", "operands": {"line1": [top[0], base[1]], "line2": [base[0], base[2]]}},
                ]
            return [
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": pl_slant, "plane2": base[:3]}},
                {"goal_kind": "solid_volume", "operands": dict(vg)},
            ]
    return None


def _build_unseen_holdout_specs(seed: int) -> list[dict[str, Any]]:
    """Construct F25-F28 + H1_H3_oblique topologies structurally absent from F1..F24 and dev sets."""
    out: list[dict[str, Any]] = []
    rng = random.Random(f"{seed}:ms_structural_holdout")

    # 1. F25_oblique_rect_prism (10 problems): oblique rectangular prism ABCD.A'B'C'D' with shifted top
    for i in range(10):
        lx = rng.choice([2, 3, 4])
        ly = rng.choice([3, 4, 5])
        h = rng.choice([3, 4, 5])
        sx, sy = rng.choice([(1, 0), (0, 1), (1, 1)])
        coords = {
            "A": [0, 0, 0], "B": [lx, 0, 0], "C": [lx, ly, 0], "D": [0, ly, 0],
            "A'": [sx, sy, h], "B'": [lx + sx, sy, h], "C'": [lx + sx, ly + sy, h], "D'": [sx, ly + sy, h],
        }
        sspec = {"solid_name": "ABCD.A'B'C'D'", "solid_type": "prism", "right": False, "base_vertices": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}
        goals_pool = [
            [{"goal_kind": "distance_point_plane", "operands": {"point": "C", "plane": ["A'", "B", "D"]}, "length_unit": "a"},
             {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "D"], "plane2": ["A", "B", "C"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["A'", "B"], "line2": ["C", "D"]}, "length_unit": "a"},
             {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"}],
            [{"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "length_unit": "a"},
             {"goal_kind": "section_area", "operands": {"plane": ["A'", "B", "D"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "C"], "plane": ["A", "B", "B'"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_line_plane", "operands": {"line": ["A'", "B'"], "plane": ["A", "B", "C"]}, "length_unit": "a"}],
        ]
        gs = goals_pool[i % len(goals_pool)]
        out.append({
            "problem_id": f"MS_SH_F25_oblique_rect_prism_{i:02d}",
            "spec_kind": "custom_frame",
            "split": "ms_structural_holdout",
            "family": "F25_oblique_rect_prism",
            "structural_fingerprint": f"F25_oblique_rect_prism|{'+'.join(g['goal_kind'] for g in gs)}",
            "goal_specs": gs,
            "stratum": "Multi_goal_hard" if len(gs) >= 2 else "Hard",
            "custom_frame": {
                "kind": "polyhedron",
                "solid_spec": sspec,
                "coords": coords,
                "metric_strs": [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
                "problem_text": f"[MS Holdout F25] Lăng trụ xiên đáy chữ nhật ABCD.A'B'C'D' chiều cao h={h}a.",
            },
        })

    # 2. F26_parallelogram_oblique_prism (10 problems): non-orthogonal Gram base g12 = 1/3 or 1/4 + oblique top
    for i in range(10):
        h = rng.choice([2, 3, 4])
        g12 = "1/3" if i % 2 == 0 else "1/2"
        lx, ly = rng.choice([2, 3]), rng.choice([2, 4])
        coords = {
            "P": [0, 0, 0], "Q": [lx, 0, 0], "R": [lx, ly, 0], "T": [0, ly, 0],
            "P'": [1, 0, h], "Q'": [lx + 1, 0, h], "R'": [lx + 1, ly, h], "T'": [1, ly, h],
        }
        sspec = {"solid_name": "PQRT.P'Q'R'T'", "solid_type": "prism", "right": False, "base_vertices": ["P", "Q", "R", "T"], "top_vertices": ["P'", "Q'", "R'", "T'"]}
        gs_pool = [
            [{"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["Q'", "R", "T"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P'", "Q", "T"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
             {"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P'", "Q", "T"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "T"]}, "length_unit": "a"}],
            [{"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "T"], "top_vertices": ["P'", "Q'", "R'", "T'"]}, "length_unit": "a"},
             {"goal_kind": "distance_point_line", "operands": {"point": "R", "line": ["P'", "T"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "T"]}, "length_unit": "a"}],
        ]
        gs = gs_pool[i % len(gs_pool)]
        out.append({
            "problem_id": f"MS_SH_F26_parallelogram_oblique_{i:02d}",
            "spec_kind": "custom_frame",
            "split": "ms_structural_holdout",
            "family": "F26_parallelogram_oblique_prism",
            "structural_fingerprint": f"F26_parallelogram_oblique_prism|g={g12}|{'+'.join(g['goal_kind'] for g in gs)}",
            "goal_specs": gs,
            "stratum": "Multi_goal_hard" if len(gs) >= 2 else "Hard",
            "custom_frame": {
                "kind": "polyhedron",
                "solid_spec": sspec,
                "coords": coords,
                "metric_strs": [["1", g12, "0"], [g12, "1", "0"], ["0", "0", "1"]],
                "problem_text": f"[MS Holdout F26] Lăng trụ xiên đáy hình bình hành PQRT.P'Q'R'T' với hệ metric xiên cos={g12}.",
            },
        })

    # 3. F27_centroid_height_tri_pyramid (10 problems): Pyramid S.ABC with S projected onto base centroid G (pending centroid!)
    for i in range(10):
        a = rng.choice([3, 6])
        b = rng.choice([3, 6])
        h = rng.choice([2, 3, 4])
        # G = (a/3, b/3, 0), S = (a/3, b/3, h) in integer-compatible coordinates
        coords = {"S": [a, b, 3 * h], "A": [0, 0, 0], "B": [3 * a, 0, 0], "C": [0, 3 * b, 0]}
        # Use uniform 1/3 scale via metric_strs [["1/9",0,0],[0,"1/9",0],[0,0,"1/9"]] or direct Fraction coords [a/3, b/3, h]
        coords_exact = {"S": [f"{a}/3", f"{b}/3", str(h)], "A": [0, 0, 0], "B": [a, 0, 0], "C": [0, b, 0]}
        sspec = {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}
        gs_pool = [
            [{"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"},
             {"goal_kind": "distance_point_plane", "operands": {"point": "G", "plane": ["S", "B", "C"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
             {"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["S", "A"], "line2": ["B", "C"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["S", "B"], "plane": ["S", "A", "C"]}, "length_unit": "a"},
             {"goal_kind": "polygon_area", "operands": {"points": ["G", "B", "C"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_point_line", "operands": {"point": "G", "line": ["B", "C"]}, "length_unit": "a"},
             {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"}],
        ]
        gs = gs_pool[i % len(gs_pool)]
        out.append({
            "problem_id": f"MS_SH_F27_centroid_height_pyr_{i:02d}",
            "spec_kind": "custom_frame",
            "split": "ms_structural_holdout",
            "family": "F27_centroid_height_tri_pyramid",
            "structural_fingerprint": f"F27_centroid_height_tri_pyramid|{'+'.join(g['goal_kind'] for g in gs)}",
            "goal_specs": gs,
            "stratum": "Policy_sensitive" if len(gs) >= 2 else "Hard",
            "custom_frame": {
                "kind": "polyhedron",
                "solid_spec": sspec,
                "coords": coords_exact,
                "pending": [{"req_id": "pend_G", "operator_id": "op.triangle_centroid", "output_label": "G", "input_refs": {"a": "A", "b": "B", "c": "C"}}],
                "metric_strs": [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
                "problem_text": f"[MS Holdout F27] Chóp S.ABC đáy vuông tại A có trọng tâm G là hình chiếu của S lên (ABC), SG={h}a.",
            },
        })

    # 4. H1/H2/H3 unseen oblique / multi-goal combinations (6 problems)
    c3_sh = [
        {
            "problem_id": "MS_SH_H1_oblique_circ_tan",
            "spec_kind": "cycle3",
            "split": "ms_structural_holdout",
            "family": "H1_holdout_oblique",
            "kind": "H1_sphere_plane",
            "center": [0, 0, 3],
            "r2": 100,
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 4]],
            "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]],
            "goal_kind": "sphere_plane_section_area",
            "goal_specs": [{"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}],
            "structural_fingerprint": "H1_holdout_oblique|sphere_plane_section_area",
            "stratum": "Hard",
        },
        {
            "problem_id": "MS_SH_H2_cone_perp",
            "spec_kind": "cycle3",
            "split": "ms_structural_holdout",
            "family": "H2_holdout",
            "kind": "H2_curved",
            "solid_kind": "cone",
            "anchor": [0, 0, 0],
            "top": [0, 0, 10],
            "r2": 25,
            "plane_pts": [[0, 0, 4], [1, 0, 4], [0, 1, 4]],
            "goal_kind": "curved_section_area",
            "goal_specs": [{"goal_kind": "curved_section_area", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}],
            "structural_fingerprint": "H2_holdout|cone_circle|curved_section_area",
            "stratum": "Medium",
        },
        {
            "problem_id": "MS_SH_H2_cyl_perp",
            "spec_kind": "cycle3",
            "split": "ms_structural_holdout",
            "family": "H2_holdout",
            "kind": "H2_curved",
            "solid_kind": "cylinder",
            "anchor": [0, 0, 0],
            "top": [0, 0, 9],
            "r2": 16,
            "plane_pts": [[0, 0, 5], [2, 0, 5], [0, 2, 5]],
            "goal_kind": "construct_curved_section",
            "goal_specs": [{"goal_kind": "construct_curved_section", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}],
            "structural_fingerprint": "H2_holdout|cyl_circle|construct_curved_section",
            "stratum": "Medium",
        },
        {
            "problem_id": "MS_SH_H3_pyr_vol",
            "spec_kind": "cycle3",
            "split": "ms_structural_holdout",
            "family": "H3_holdout",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, 12], "A": [-5, -5, 0], "B": [5, -5, 0], "C": [5, 5, 0], "D": [-5, 5, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_volume",
            "goal_specs": [{"goal_kind": "inscribed_sphere_volume", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
            "structural_fingerprint": "H3_holdout|inscribed_sphere_volume",
            "stratum": "Hard",
        },
        {
            "problem_id": "MS_SH_H3_tet_area",
            "spec_kind": "cycle3",
            "split": "ms_structural_holdout",
            "family": "H3_holdout",
            "kind": "H3_insphere",
            "solid_name": "S.ABC",
            "base": ["A", "B", "C"],
            "metric": [[9, "9/2", "9/2"], ["9/2", 9, "9/2"], ["9/2", "9/2", 9]],
            "points": {"S": [0, 0, 1], "A": [0, 0, 0], "B": [1, 0, 0], "C": [0, 1, 0]},
            "verts_order": ["S", "A", "B", "C"],
            "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]],
            "goal_kind": "inscribed_sphere_surface_area",
            "goal_specs": [{"goal_kind": "inscribed_sphere_surface_area", "operands": {"solid": "S.ABC", "base": ["A", "B", "C"]}, "length_unit": "a"}],
            "structural_fingerprint": "H3_holdout|reg_tet_s3|inscribed_sphere_surface_area",
            "stratum": "Hard",
        },
        {
            "problem_id": "MS_SH_H1_H3_multigoal",
            "spec_kind": "cycle3",
            "split": "ms_structural_holdout",
            "family": "H3_holdout",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, 4], "A": [-3, -3, 0], "B": [3, -3, 0], "C": [3, 3, 0], "D": [-3, 3, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_radius",
            "goal_specs": [
                {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            ],
            "structural_fingerprint": "H3_holdout|inscribed_sphere_radius+solid_volume",
            "stratum": "Multi_goal_hard",
        },
    ]
    out.extend(c3_sh)
    return out


def _stratify_static(prob: dict[str, Any]) -> str:
    if prob.get("stratum"):
        return str(prob["stratum"])
    gs = prob.get("goal_specs") or []
    pend = prob.get("pending") or []
    if len(gs) >= 2:
        return "Multi_goal_hard"
    gk = gs[0]["goal_kind"] if gs else ""
    if pend or gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume", "inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
        return "Policy_sensitive"
    if gk in ("distance_skew_lines", "angle_plane_plane", "section_area", "distance_line_plane", "distance_planes"):
        return "Hard"
    if gk in ("angle_line_plane", "angle_lines", "distance_point_plane", "distance_point_line", "construct_intersection_line"):
        return "Medium"
    return "Easy"


def build_splits(seed: int = 20261210) -> tuple[dict[str, list[dict[str, Any]]], dict[str, Any]]:
    # Collect exposed signatures from historical V6 dev/eval so we exclude exact signature collisions
    old_dev, old_eval, _ = V6.build_disjoint_v6_splits(seed=20261202, per_family=8)
    exposed_geom_sigs = {x["geom_sig"] for x in old_dev + old_eval}

    def _build_split(
        split_name: str,
        fams: tuple[str, ...],
        per_fam: int,
        mg_quota: int,
        rng_tag: str,
        forbidden_sigs: set[str],
        forbidden_fps: set[str],
    ) -> list[dict[str, Any]]:
        rng = random.Random(f"{seed}:{rng_tag}:{split_name}")
        items: list[dict[str, Any]] = []
        seen_fp: collections.Counter[str] = collections.Counter()
        # 1. Family-sampled single + multi-goal problems
        for fam in fams:
            made = guard = 0
            while made < per_fam and guard < per_fam * 35:
                guard += 1
                solid = PIPE.build_solid(fam, rng)
                fr = PIPE._frame(solid, "probe")
                if fr.error_code:
                    continue
                for g0 in PIPE._sample_goals(solid, fr, rng, 3):
                    want_multi = rng.random() < 0.35
                    gs = [g0]
                    if want_multi:
                        coupled = _sample_coupled_multigoal(solid, fr, rng)
                        if coupled and not g0.get("pending"):
                            gs = coupled
                        else:
                            extra = PIPE._sample_goals(solid, fr, rng, 1)
                            if extra and not extra[0].get("pending") and not g0.get("pending"):
                                gs.append(extra[0])
                    fp = " + ".join(PIPE._role_fingerprint(solid, g) for g in gs)
                    if fp in forbidden_fps or seen_fp[fp] >= 2:
                        continue
                    pid = f"{split_name}_{fam}_{made:03d}"
                    prob = {
                        "problem_id": pid,
                        "spec_kind": "pipeline",
                        "split": split_name,
                        "family": fam,
                        "structural_fingerprint": fp,
                        **{k: solid[k] for k in ("solid_spec", "chart_premises", "problem_text", "roles")},
                        "goal_specs": [{"goal_kind": g["goal_kind"], "operands": g["operands"], "length_unit": "a"} for g in gs],
                        "pending": [p for g in gs for p in (g.get("pending") or [])],
                    }
                    fr_p, gs_p = _item_problem_spec_to_input(prob)
                    if fr_p.error_code:
                        continue
                    gsig = V6._geom_sig(fr_p, gs_p)
                    if gsig in forbidden_sigs:
                        continue
                    seen_fp[fp] += 1
                    forbidden_sigs.add(gsig)
                    prob["geom_sig"] = gsig
                    prob["stratum"] = _stratify_static(prob)
                    items.append(prob)
                    made += 1
                    if made >= per_fam:
                        break
        # 2. Dedicated coupled multi-goal hard quota
        mg_made = mg_guard = 0
        while mg_made < mg_quota and mg_guard < mg_quota * 40:
            mg_guard += 1
            fam = fams[mg_guard % len(fams)]
            solid = PIPE.build_solid(fam, rng)
            fr = PIPE._frame(solid, "probe")
            if fr.error_code:
                continue
            coupled = _sample_coupled_multigoal(solid, fr, rng)
            if not coupled:
                continue
            fp = " + ".join(PIPE._role_fingerprint(solid, g) for g in coupled)
            if fp in forbidden_fps or seen_fp[fp] >= 2:
                continue
            pid = f"{split_name}_MG_{fam}_{mg_made:03d}"
            prob = {
                "problem_id": pid,
                "spec_kind": "pipeline",
                "split": split_name,
                "family": fam,
                "structural_fingerprint": fp,
                **{k: solid[k] for k in ("solid_spec", "chart_premises", "problem_text", "roles")},
                "goal_specs": [{"goal_kind": g["goal_kind"], "operands": g["operands"], "length_unit": "a"} for g in coupled],
                "pending": [],
                "stratum": "Multi_goal_hard",
            }
            fr_p, gs_p = _item_problem_spec_to_input(prob)
            if fr_p.error_code:
                continue
            gsig = V6._geom_sig(fr_p, gs_p)
            if gsig in forbidden_sigs:
                continue
            seen_fp[fp] += 1
            forbidden_sigs.add(gsig)
            prob["geom_sig"] = gsig
            items.append(prob)
            mg_made += 1
        return items

    forb_sigs = set(exposed_geom_sigs)
    ms_dev = _build_split("ms_dev", DEV_FAMILIES, 10, 20, "dev_r1", forb_sigs, set())
    dev_fps = {p["structural_fingerprint"] for p in ms_dev}
    dev_sigs = {p["geom_sig"] for p in ms_dev}

    ms_final_eval = _build_split("ms_final_eval", EVAL_FAMILIES, 8, 12, "eval_r99", forb_sigs, dev_fps)

    # Add Cycle 3 slices strictly isolated between ms_dev and ms_final_eval
    c3_dev = [
        {"problem_id": "MSDEV_H1_SEC1", "spec_kind": "cycle3", "split": "ms_dev", "family": "H1_ms_dev", "kind": "H1_sphere_plane", "center": [0, 0, 5], "r2": 169, "plane_pts": [[0, 0, 12], [1, 0, 12], [0, 1, 12]], "goal_kind": "sphere_plane_section_radius", "goal_specs": [{"goal_kind": "sphere_plane_section_radius", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H1_ms_dev|sec_5_12_13", "stratum": "Medium"},
        {"problem_id": "MSDEV_H1_TAN", "spec_kind": "cycle3", "split": "ms_dev", "family": "H1_ms_dev", "kind": "H1_sphere_plane", "center": [1, 1, 4], "r2": 16, "plane_pts": [[0, 0, 0], [1, 0, 0], [0, 1, 0]], "goal_kind": "sphere_plane_tangent_point", "goal_specs": [{"goal_kind": "sphere_plane_tangent_point", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H1_ms_dev|tan_z4", "stratum": "Ambiguous_decision_state"},
        {"problem_id": "MSDEV_H3_PYR", "spec_kind": "cycle3", "split": "ms_dev", "family": "H3_ms_dev", "kind": "H3_insphere", "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"S": [0, 0, 8], "A": [-6, -6, 0], "B": [6, -6, 0], "C": [6, 6, 0], "D": [-6, 6, 0]}, "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]], "goal_kind": "inscribed_sphere_radius", "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}], "structural_fingerprint": "H3_ms_dev|sq6_h8", "stratum": "Policy_sensitive"},
    ]
    c3_eval = [
        {"problem_id": "MSEVAL_H1_OBL", "spec_kind": "cycle3", "split": "ms_final_eval", "family": "H1_ms_eval", "kind": "H1_sphere_plane", "center": [0, 0, 3], "r2": 45, "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 4]], "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]], "goal_kind": "sphere_plane_section_radius", "goal_specs": [{"goal_kind": "sphere_plane_section_radius", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H1_ms_eval|oblique_z3_g4", "stratum": "Hard"},
        {"problem_id": "MSEVAL_H1_GC", "spec_kind": "cycle3", "split": "ms_final_eval", "family": "H1_ms_eval", "kind": "H1_sphere_plane", "center": [0, 0, 0], "r2": 49, "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]], "goal_kind": "sphere_plane_section_circumference", "goal_specs": [{"goal_kind": "sphere_plane_section_circumference", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H1_ms_eval|gc_r7", "stratum": "Easy"},
        {"problem_id": "MSEVAL_H1_TAN_AMB", "spec_kind": "cycle3", "split": "ms_final_eval", "family": "H1_ms_eval", "kind": "H1_sphere_plane", "center": [0, 0, 7], "r2": 49, "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]], "goal_kind": "sphere_plane_tangent_point", "goal_specs": [{"goal_kind": "sphere_plane_tangent_point", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H1_ms_eval|tan_z7", "stratum": "Ambiguous_decision_state"},
        {"problem_id": "MSEVAL_H2_CYL_RECT", "spec_kind": "cycle3", "split": "ms_final_eval", "family": "H2_ms_eval", "kind": "H2_curved", "solid_kind": "cylinder", "anchor": [0, 0, 0], "top": [0, 0, 14], "r2": 100, "plane_pts": [[6, 0, 0], [6, 1, 0], [6, 0, 1]], "goal_kind": "curved_section_area", "goal_specs": [{"goal_kind": "curved_section_area", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H2_ms_eval|cyl_rect_d6_r10", "stratum": "Hard"},
        {"problem_id": "MSEVAL_H2_CONE_EL", "spec_kind": "cycle3", "split": "ms_final_eval", "family": "H2_ms_eval", "kind": "H2_curved", "solid_kind": "cone", "anchor": [0, 0, 0], "top": [0, 0, 15], "r2": 64, "plane_pts": [[0, 0, 5], [4, 0, 2], [0, 1, 5]], "goal_kind": "curved_section_area", "goal_specs": [{"goal_kind": "curved_section_area", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}], "structural_fingerprint": "H2_ms_eval|cone_oblique_ell_r8", "stratum": "Hard"},
    ]
    for p in c3_dev:
        fr, gs = _item_problem_spec_to_input(p)
        p["geom_sig"] = V6._geom_sig(fr, gs)
        ms_dev.append(p)
    for p in c3_eval:
        fr, gs = _item_problem_spec_to_input(p)
        p["geom_sig"] = V6._geom_sig(fr, gs)
        ms_final_eval.append(p)

    ms_holdout = _build_unseen_holdout_specs(seed)
    for p in ms_holdout:
        fr, gs = _item_problem_spec_to_input(p)
        assert not fr.error_code, f"Holdout build error {p['problem_id']}: {fr.error_code} {fr.error_detail}"
        p["geom_sig"] = V6._geom_sig(fr, gs)

    # Strict disjointness assertions across all 3 partitions
    ids_dev = {p["problem_id"] for p in ms_dev}
    ids_eval = {p["problem_id"] for p in ms_final_eval}
    ids_sh = {p["problem_id"] for p in ms_holdout}
    sigs_dev = {p["geom_sig"] for p in ms_dev}
    sigs_eval = {p["geom_sig"] for p in ms_final_eval}
    sigs_sh = {p["geom_sig"] for p in ms_holdout}
    fams_dev = {p["family"] for p in ms_dev}
    fams_eval = {p["family"] for p in ms_final_eval}
    fams_sh = {p["family"] for p in ms_holdout}
    fps_dev = {p["structural_fingerprint"] for p in ms_dev}
    fps_eval = {p["structural_fingerprint"] for p in ms_final_eval}
    fps_sh = {p["structural_fingerprint"] for p in ms_holdout}

    assert not (ids_dev & ids_eval) and not (ids_dev & ids_sh) and not (ids_eval & ids_sh)
    assert not (fams_dev & fams_eval) and not (fams_dev & fams_sh) and not (fams_eval & fams_sh)
    assert not (sigs_dev & sigs_eval) and not (sigs_dev & sigs_sh) and not (sigs_eval & sigs_sh)
    assert not (fps_dev & fps_eval) and not (fps_dev & fps_sh) and not (fps_eval & fps_sh)

    splits = {"ms_dev": ms_dev, "ms_final_eval": ms_final_eval, "ms_structural_holdout": ms_holdout}
    manifest = {
        "schema_version": "ms-split-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "frozen_untouched_before_selection": True,
        "exposed_regression_and_diagnostic_corpora": [
            "Prospective_75", "S2_48", "Bridged_D144_DC_and_LFA12", "Vi-138",
            "dev_v6", "eval_v6", "VC79", "structured_701",
        ],
        "disjointness_checks": {
            "id_overlap_dev_eval": 0,
            "id_overlap_dev_holdout": 0,
            "id_overlap_eval_holdout": 0,
            "family_overlap_dev_eval": 0,
            "family_overlap_dev_holdout": 0,
            "family_overlap_eval_holdout": 0,
            "geom_sig_overlap_dev_eval": 0,
            "geom_sig_overlap_dev_holdout": 0,
            "structural_fingerprint_overlap_dev_eval": 0,
            "structural_fingerprint_overlap_dev_holdout": 0,
            "geom_sig_overlap_eval_vs_v6_exposed": len(sigs_eval & exposed_geom_sigs),
        },
        "splits": {
            sname: {
                "problem_count": len(slist),
                "families": sorted({p["family"] for p in slist}),
                "strata_counts": dict(collections.Counter(p["stratum"] for p in slist)),
                "multi_goal_count": sum(1 for p in slist if len(p.get("goal_specs") or []) >= 2),
                "split_sha256": _sha256_bytes(json.dumps(slist, sort_keys=True, ensure_ascii=False).encode("utf-8")),
            }
            for sname, slist in splits.items()
        },
    }
    return splits, manifest


def _scalar_objective(mc: dict[str, Any], sc: dict[str, Any], scheme: str) -> float:
    if scheme == "math_cost_primary":
        return float(mc["rem_ops"]) + 0.35 * float(mc["rem_aux_delta"]) + 0.02 * float(sc["rem_expansions"]) - 0.25 * float(mc["shared_aux_reuse"])
    if scheme == "balanced_math_search":
        return float(mc["rem_ops"]) + 0.35 * float(mc["rem_aux_delta"]) + 0.25 * float(sc["rem_expansions"]) - 0.25 * float(mc["shared_aux_reuse"])
    # search_effort_primary
    return float(sc["rem_expansions"]) + 0.5 * float(mc["rem_ops"]) + 0.1 * float(sc["rem_cand_evals"])


def _mine_state_cands(cur: Any, fr: InitialGeometryFrame, goals: tuple[GoalSpec, ...]) -> tuple[list[GoalSpec], list[dict[str, Any]]]:
    tv = _collect_typed_views(cur)
    pts, lns, pls, segs, secs, sols = tv
    sph_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "sphere3"}
    cir_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "circle3"}
    cs_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_solid3"}
    csec_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_section3"}
    unmet = [
        gs for gs in goals
        if evaluate_goal_if_witnessed(
            gs, points_by_id=pts, lines_by_id=lns, planes_by_id=pls, segments_by_id=segs,
            sections_by_id=secs, solids_by_id=sols, spheres_by_id=sph_, circles_by_id=cir_,
            curved_solids_by_id=cs_, curved_sections_by_id=csec_,
            relations=set(cur.relations), key_to_ids={k: list(v) for k, v in cur.key_to_ids.items()},
            chart_metric=fr.chart_metric, label_aliases=cur.label_aliases,
        ) is None
    ]
    if not unmet:
        return [], []
    # Match planner multi-goal candidate gathering
    seen_ck: set[str] = set()
    cands: list[dict[str, Any]] = []
    cand_goal_hits: dict[str, int] = {}
    per_goal: list[tuple[GoalSpec, list[dict[str, Any]]]] = []
    for ag in unmet:
        ag_list = _generate_candidates(cur, fr, ag, mode="v2", typed_views=tv)
        for cand in ag_list:
            ck = f"{cand['operator_id']}:{sorted(cand['inputs'].items())}:{cand.get('pending_id')}"
            cand["_ck"] = ck
            cand_goal_hits[ck] = cand_goal_hits.get(ck, 0) + 1
        per_goal.append((ag, ag_list))
        if cur.pending and ag_list:
            break
    for ag, ag_list in per_goal:
        for cand in ag_list:
            ck = cand.pop("_ck")
            if cand_goal_hits.get(ck, 0) >= 2:
                cand["shared_multi_goal"] = True
            if ck not in seen_ck:
                seen_ck.add(ck)
                cand["goal_kind"] = ag.goal_kind
                cands.append(cand)
    return unmet, cands


def _rollout_child_bounded(
    cur: Any,
    child: Any,
    fr: InitialGeometryFrame,
    goals: tuple[GoalSpec, ...],
    *,
    max_expansions: int = 64,
    max_cand_ops: int = 220,
    max_depth: int = 7,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    ctr = itertools.count(1)
    fq: list[tuple[float, int, Any]] = [(float(child.cost) + _compute_heuristic(child, goals), next(ctr), child)]
    vis = {child.canonical_state_signature()}
    exp = cand_evals = 0
    hit_budget = False
    while fq and exp < max_expansions and cand_evals < max_cand_ops:
        _, _, st = heapq.heappop(fq)
        exp += 1
        tv = _collect_typed_views(st)
        pts, lns, pls, segs, secs, sols = tv
        sph_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "sphere3"}
        cir_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "circle3"}
        cs_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_solid3"}
        csec_ = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_section3"}
        unmet = []
        solved_evals = []
        for gs in goals:
            ev = evaluate_goal_if_witnessed(
                gs, points_by_id=pts, lines_by_id=lns, planes_by_id=pls, segments_by_id=segs,
                sections_by_id=secs, solids_by_id=sols, spheres_by_id=sph_, circles_by_id=cir_,
                curved_solids_by_id=cs_, curved_sections_by_id=csec_,
                relations=set(st.relations), key_to_ids={k: list(v) for k, v in st.key_to_ids.items()},
                chart_metric=fr.chart_metric, label_aliases=st.label_aliases,
            )
            if ev is None:
                unmet.append(gs)
            else:
                solved_evals.append(ev)
        if not st.pending and not unmet:
            # Measure aux objects shared across multiple goal closures + premise reuse
            aux_oids = {oid for oid, o in st.objects.items() if o.origin == "AUXILIARY_CONSTRUCTION"}
            shared_reuse = 0
            if len(goals) >= 2:
                # Objects referenced as dependencies for >= 2 goal witness keys or supporting nodes
                oid_goal_hits: collections.Counter[str] = collections.Counter()
                for ev in solved_evals:
                    for wk in ev.get("witness_keys") or ():
                        for oid in st.key_to_ids.get(wk, ()):
                            oid_goal_hits[oid] += 1
                shared_reuse = sum(1 for oid, c in oid_goal_hits.items() if c >= 2 and oid in aux_oids)
            given_used = sum(
                1 for nd in st.nodes if nd.node_type != "GIVEN"
                and any(i in st.objects and st.objects[i].origin == "GIVEN_OBJECT" for i in nd.input_object_ids)
            )
            rem_ops = int(st.depth - cur.depth)
            rem_aux = int(st.aux_count - cur.aux_count)
            return {
                "solved": True,
                "hit_budget": False,
                "outcome_raw": "SOLVED",
                "math_cost": {
                    "rem_ops": rem_ops,
                    "total_ops": int(st.depth),
                    "aux_count": int(st.aux_count),
                    "rem_aux_delta": rem_aux,
                    "goals_completed": len(goals),
                    "shared_aux_reuse": shared_reuse,
                },
                "search_cost": {
                    "rem_expansions": exp,
                    "rem_cand_evals": cand_evals,
                    "rem_wall_ms": round((time.perf_counter() - t0) * 1000.0, 3),
                },
                "pedagogical_proxy": {
                    "premise_reuse_count": given_used,
                    "aux_necessity_ratio": round(1.0 / max(1, st.aux_count), 4) if st.aux_count else 1.0,
                },
                "verified_answer": str(solved_evals[0].get("answer") or ""),
            }
        if st.depth >= max_depth:
            hit_budget = True
            continue
        _, sub_cs = _mine_state_cands(st, fr, goals)
        for s_i, sc in enumerate(sub_cs[:12]):
            if cand_evals >= max_cand_ops:
                hit_budget = True
                break
            cand_evals += 1
            try:
                nx = _apply_candidate_step(
                    st, fr, operator_id=sc["operator_id"], input_id_map=sc["inputs"],
                    output_label_overrides=sc.get("overrides"), params=sc.get("params"),
                    pending_resolved_id=sc.get("pending_id"), origin=sc.get("origin", "AUXILIARY_CONSTRUCTION"),
                    learner_hint="", step_seq=s_i + 1,
                )
            except Exception:
                nx = None
            if nx is not None:
                ns = nx.canonical_state_signature()
                if ns not in vis:
                    vis.add(ns)
                    heapq.heappush(fq, (float(nx.cost) + _compute_heuristic(nx, goals), next(ctr), nx))
    is_exhausted = hit_budget or exp >= max_expansions or cand_evals >= max_cand_ops or bool(fq)
    return {
        "solved": False,
        "hit_budget": is_exhausted,
        "outcome_raw": "BUDGET_EXHAUSTED_CONTINUATION" if is_exhausted else "PROVEN_DEAD_END",
        "math_cost": None,
        "search_cost": {
            "rem_expansions": exp,
            "rem_cand_evals": cand_evals,
            "rem_wall_ms": round((time.perf_counter() - t0) * 1000.0, 3),
        },
        "pedagogical_proxy": None,
        "verified_answer": None,
    }


def collect_ms_dev_counterfactuals(ms_dev: list[dict[str, Any]]) -> dict[str, Any]:
    """Mine hard decision states & run censored counterfactual rollouts on `ms_dev` ONLY."""
    planner = DynamicConstructionPlanner(mode="v2")
    groups: list[dict[str, Any]] = []
    outcome_counts: collections.Counter[str] = collections.Counter()
    pair_counts: collections.Counter[str] = collections.Counter()
    budget_exhausted_labeled_negative = 0
    m0_top1_matches = 0
    m0_suboptimal_count = 0
    disagreement_states = 0
    multi_goal_groups = 0
    rollout_budget = {"max_expansions": 64, "max_cand_ops": 220, "max_depth": 7, "max_cands_per_state": 10}

    # Sensitivity across 3 scalar weightings
    sens_top1_agrees = {"balanced_vs_math": 0, "search_vs_math": 0, "total_groups": 0}

    for prob in ms_dev:
        fr, goals = _item_problem_spec_to_input(prob)
        res0 = planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1, max_wall_clock_ms=1000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS))
        if res0.status != "GOAL_VERIFIED" or not res0.best_plan:
            continue

        init_st = make_initial_search_state(fr)
        # Tuple queue item: (state, action_path)
        q: collections.deque[tuple[Any, list[dict[str, Any]]]] = collections.deque([(init_st, [])])
        visited = {init_st.canonical_state_signature()}
        expanded = 0
        while q and expanded < 3:
            cur, action_path = q.popleft()
            if cur.depth > 4:
                continue
            expanded += 1
            unmet, cands = _mine_state_cands(cur, fr, goals)
            if not cands:
                continue
            h_cur = _compute_heuristic(cur, goals)
            feats_133 = P.candidate_features_v2_batch(cur, fr.chart_metric, goals, unmet, cands, state_heuristic=h_cur)

            if len(cands) == 1:
                try:
                    nx1 = _apply_candidate_step(
                        cur, fr, operator_id=cands[0]["operator_id"], input_id_map=cands[0]["inputs"],
                        output_label_overrides=cands[0].get("overrides"), params=cands[0].get("params"),
                        pending_resolved_id=cands[0].get("pending_id"), origin=cands[0].get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=1,
                    )
                except Exception:
                    nx1 = None
                if nx1 is not None:
                    sg1 = nx1.canonical_state_signature()
                    if sg1 not in visited and nx1.depth <= 3:
                        visited.add(sg1)
                        q.append((nx1, [*action_path, {"operator_id": cands[0]["operator_id"], "inputs": dict(cands[0]["inputs"]), "params": dict(cands[0].get("params") or {}), "pending_id": cands[0].get("pending_id"), "origin": cands[0].get("origin", "AUXILIARY_CONSTRUCTION")}]))
                continue

            cur_sig = cur.canonical_state_signature()
            cand_recs: list[dict[str, Any]] = []
            valid_next: list[tuple[int, str, Any, dict[str, Any]]] = []

            for idx_c, (cand, fv) in enumerate(zip(cands, feats_133)):
                if idx_c >= rollout_budget["max_cands_per_state"]:
                    cand_recs.append({
                        "action_id": P.action_id(cand),
                        "operator_id": cand["operator_id"],
                        "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"),
                        "params": dict(cand.get("params") or {}),
                        "pending_id": cand.get("pending_id"),
                        "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        "features_v2": fv,
                        "outcome_class": "VALID_UNEXPLORED",
                        "label_certainty": "UNEXPLORED_CAPPED",
                        "math_cost": None,
                        "search_cost": None,
                        "pedagogical_proxy": None,
                        "scalar_obj": None,
                        "cost_to_go": None,
                        "verified_answer": None,
                    })
                    continue
                try:
                    nxt = _apply_candidate_step(
                        cur, fr, operator_id=cand["operator_id"], input_id_map=cand["inputs"],
                        output_label_overrides=cand.get("overrides"), params=cand.get("params"),
                        pending_resolved_id=cand.get("pending_id"), origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=idx_c + 1,
                    )
                except Exception:
                    nxt = None
                if nxt is None:
                    cand_recs.append({
                        "action_id": P.action_id(cand),
                        "operator_id": cand["operator_id"],
                        "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"),
                        "params": dict(cand.get("params") or {}),
                        "pending_id": cand.get("pending_id"),
                        "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        "features_v2": fv,
                        "outcome_class": "REJECTED_INVALID",
                        "label_certainty": "EXACT_PRECONDITION_OR_VERIFIER_REJECTED",
                        "math_cost": None,
                        "search_cost": None,
                        "pedagogical_proxy": None,
                        "scalar_obj": None,
                        "cost_to_go": None,
                        "verified_answer": None,
                    })
                    continue
                nsig = nxt.canonical_state_signature()
                if nsig == cur_sig:
                    cand_recs.append({
                        "action_id": P.action_id(cand),
                        "operator_id": cand["operator_id"],
                        "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"),
                        "params": dict(cand.get("params") or {}),
                        "pending_id": cand.get("pending_id"),
                        "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        "features_v2": fv,
                        "outcome_class": "PROVEN_DEAD_END",
                        "label_certainty": "DUPLICATE_NO_PROGRESS",
                        "math_cost": None,
                        "search_cost": {"rem_expansions": 0, "rem_cand_evals": 0, "rem_wall_ms": 0.0},
                        "pedagogical_proxy": None,
                        "scalar_obj": None,
                        "cost_to_go": None,
                        "verified_answer": None,
                    })
                    continue

                step_spec = {
                    "operator_id": cand["operator_id"],
                    "inputs": dict(cand["inputs"]),
                    "overrides": cand.get("overrides"),
                    "params": dict(cand.get("params") or {}),
                    "pending_id": cand.get("pending_id"),
                    "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                }
                if nsig not in visited and nxt.depth <= 3:
                    valid_next.append((idx_c, nsig, nxt, step_spec))

                roll = _rollout_child_bounded(
                    cur, nxt, fr, goals,
                    max_expansions=rollout_budget["max_expansions"],
                    max_cand_ops=rollout_budget["max_cand_ops"],
                    max_depth=rollout_budget["max_depth"],
                )
                if roll["solved"]:
                    obj_val = _scalar_objective(roll["math_cost"], roll["search_cost"], "math_cost_primary")
                    cand_recs.append({
                        "action_id": P.action_id(cand),
                        "operator_id": cand["operator_id"],
                        "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"),
                        "params": dict(cand.get("params") or {}),
                        "pending_id": cand.get("pending_id"),
                        "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        "features_v2": fv,
                        "outcome_class": "SOLVED_PENDING_REL",
                        "label_certainty": "BEST_FOUND_UNDER_DEFINED_BUDGET",
                        "math_cost": roll["math_cost"],
                        "search_cost": roll["search_cost"],
                        "pedagogical_proxy": roll["pedagogical_proxy"],
                        "scalar_obj": round(obj_val, 6),
                        "scalar_obj_balanced": round(_scalar_objective(roll["math_cost"], roll["search_cost"], "balanced_math_search"), 6),
                        "scalar_obj_search": round(_scalar_objective(roll["math_cost"], roll["search_cost"], "search_effort_primary"), 6),
                        "cost_to_go": roll["math_cost"]["rem_ops"],
                        "verified_answer": roll["verified_answer"],
                    })
                else:
                    oc = roll["outcome_raw"]
                    cand_recs.append({
                        "action_id": P.action_id(cand),
                        "operator_id": cand["operator_id"],
                        "input_slots": dict(cand["inputs"]),
                        "goal_kind": cand.get("goal_kind"),
                        "params": dict(cand.get("params") or {}),
                        "pending_id": cand.get("pending_id"),
                        "origin": cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        "features_v2": fv,
                        "outcome_class": oc,
                        "label_certainty": "CENSORED_BOUND_ONLY" if oc == "BUDGET_EXHAUSTED_CONTINUATION" else "EXHAUSTIVE_WITHIN_DEPTH_CAP",
                        "math_cost": None,
                        "search_cost": roll["search_cost"],
                        "pedagogical_proxy": None,
                        "scalar_obj": None,
                        "cost_to_go": None,
                        "verified_answer": None,
                    })

            # Enqueue diverse children to explore depth >= 1
            seen_op_q: set[str] = set()
            enq = 0
            for _, nsig, nxt, sspec in valid_next:
                if sspec["operator_id"] in seen_op_q and enq >= 1:
                    continue
                if nsig not in visited:
                    visited.add(nsig)
                    q.append((nxt, [*action_path, sspec]))
                    seen_op_q.add(sspec["operator_id"])
                    enq += 1
                    if enq >= 2:
                        break

            # Assign 9-class outcome labels strictly honoring censored discipline
            solved_recs = [c for c in cand_recs if c["outcome_class"] == "SOLVED_PENDING_REL"]
            if solved_recs:
                best_obj = min(c["scalar_obj"] for c in solved_recs)
                for c in solved_recs:
                    if abs(c["scalar_obj"] - best_obj) <= 1e-6:
                        c["outcome_class"] = "VERIFIED_PREFERRED_ACTION"
                    else:
                        c["outcome_class"] = "VERIFIED_VALID_SUBOPTIMAL"

                # Sensitivity comparison across weighting schemes
                sens_top1_agrees["total_groups"] += 1
                b_pref = {i for i, c in enumerate(cand_recs) if c.get("scalar_obj_balanced") is not None and abs(c["scalar_obj_balanced"] - min(x["scalar_obj_balanced"] for x in solved_recs)) <= 1e-6}
                s_pref = {i for i, c in enumerate(cand_recs) if c.get("scalar_obj_search") is not None and abs(c["scalar_obj_search"] - min(x["scalar_obj_search"] for x in solved_recs)) <= 1e-6}
                m_pref = {i for i, c in enumerate(cand_recs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"}
                if m_pref & b_pref:
                    sens_top1_agrees["balanced_vs_math"] += 1
                if m_pref & s_pref:
                    sens_top1_agrees["search_vs_math"] += 1

            for c in cand_recs:
                outcome_counts[c["outcome_class"]] += 1

            # Build strictly justified preference pairs (never labeling BUDGET_EXHAUSTED as invalid/negative)
            prefs = [i for i, c in enumerate(cand_recs) if c["outcome_class"] == "VERIFIED_PREFERRED_ACTION"]
            pairs: list[dict[str, Any]] = []
            for pi in prefs:
                p_exp = int(cand_recs[pi]["search_cost"]["rem_expansions"])
                p_obj = float(cand_recs[pi]["scalar_obj"])
                for ni, nc in enumerate(cand_recs):
                    if ni == pi:
                        continue
                    oc = nc["outcome_class"]
                    if oc == "VERIFIED_VALID_SUBOPTIMAL":
                        pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": "VERIFIED_COST_DOMINANCE", "margin_obj": round(float(nc["scalar_obj"]) - p_obj, 4)})
                        pair_counts["VERIFIED_COST_DOMINANCE"] += 1
                    elif oc in ("REJECTED_INVALID", "PROVEN_DEAD_END"):
                        pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": f"VERIFIED_VS_{oc}", "margin_obj": 2.0})
                        pair_counts[f"VERIFIED_VS_{oc}"] += 1
                    elif oc == "BUDGET_EXHAUSTED_CONTINUATION" and p_exp <= int(rollout_budget["max_expansions"] * 0.25):
                        # Lower-bound effort dominance only when preferred solves in <= 25% of budget
                        pairs.append({"pref_idx": pi, "other_idx": ni, "pair_evidence_kind": "CENSORED_EFFORT_BOUND_DOMINANCE", "margin_obj": 1.2})
                        pair_counts["CENSORED_EFFORT_BOUND_DOMINANCE"] += 1

            if len(cand_recs) >= 2 and prefs and pairs:
                m0_ok = cand_recs[0]["outcome_class"] == "VERIFIED_PREFERRED_ACTION"
                if m0_ok:
                    m0_top1_matches += 1
                else:
                    m0_suboptimal_count += 1
                    disagreement_states += 1
                is_mg = len(goals) >= 2
                if is_mg:
                    multi_goal_groups += 1

                grp = {
                    "problem_id": prob["problem_id"],
                    "structural_family": prob["family"],
                    "geom_sig": prob["geom_sig"],
                    "state_sig": cur_sig,
                    "goal_sig": "|".join(g.goal_kind for g in goals),
                    "is_multi_goal": is_mg,
                    "depth": cur.depth,
                    "feature_schema": P.POLICY_FEATURE_SCHEMA_V2,
                    "planner_version": "dynamic-construction-planner/2",
                    "operator_contract_hash": P.operator_contract_hash_v2(),
                    "data_split": "ms_dev",
                    "search_budget": rollout_budget,
                    "action_path_to_state": action_path,
                    "m0_first_is_preferred": m0_ok,
                    "same_op_multi_binding": len({c["operator_id"] for c in cand_recs}) < len(cand_recs),
                    "candidates": cand_recs,
                    "preference_pairs": pairs,
                }
                groups.append(grp)

    return {
        "schema_version": "ms-dev-counterfactual-dataset/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "rollout_budget": rollout_budget,
        "scalar_objective_weights": {
            "primary": "rem_ops + 0.35*rem_aux_delta + 0.02*rem_expansions - 0.25*shared_aux_reuse",
            "balanced_sensitivity": "rem_ops + 0.35*rem_aux_delta + 0.25*rem_expansions - 0.25*shared_aux_reuse",
            "search_sensitivity": "rem_expansions + 0.5*rem_ops + 0.1*rem_cand_evals",
        },
        "summary": {
            "total_rankable_groups": len(groups),
            "multi_goal_groups": multi_goal_groups,
            "m0_list_order_top1_rate": round(m0_top1_matches / max(1, len(groups)), 4),
            "m0_suboptimal_hard_groups": m0_suboptimal_count,
            "budget_exhausted_labeled_negative": budget_exhausted_labeled_negative,
            "outcome_9class_counts": {k: outcome_counts.get(k, 0) for k in OUTCOME_9CLASS},
            "preference_pair_counts": dict(pair_counts),
            "total_preference_pairs": sum(pair_counts.values()),
            "weighting_sensitivity": {
                "total_groups": sens_top1_agrees["total_groups"],
                "balanced_vs_math_agreement": round(sens_top1_agrees["balanced_vs_math"] / max(1, sens_top1_agrees["total_groups"]), 4),
                "search_vs_math_agreement": round(sens_top1_agrees["search_vs_math"] / max(1, sens_top1_agrees["total_groups"]), 4),
            },
        },
        "groups": groups,
    }


def _audit_historical_experience_reuse() -> dict[str, Any]:
    """Phase D5 accounting across all 4 historical stores without mixing schemas or leaking EVAL families."""
    hist_dir = model2_experiment_dir("model2-experience-learning")
    agv_dir = model2_experiment_dir("automated-geometry-validation")
    out: dict[str, Any] = {}

    rg_p = hist_dir / "dataset" / "ranking_groups.json"
    if rg_p.is_file():
        rg = json.loads(rg_p.read_text(encoding="utf-8"))["groups"]
        dev_rg = [g for g in rg if g.get("family") in DEV_FAMILIES]
        out["historical_ranking_groups_1320"] = {
            "total_groups": len(rg),
            "feature_schema": "construction-policy-features/1 (86d)",
            "dev_family_segregated_groups": len(dev_rg),
            "eval_or_other_family_quarantined_groups": len(rg) - len(dev_rg),
        }

    exp_p = hist_dir / "dataset" / "experience_records.jsonl"
    if exp_p.is_file():
        n_exp = sum(1 for ln in exp_p.read_text(encoding="utf-8").splitlines() if ln.strip())
        out["historical_experience_records_10383"] = {
            "total_records": n_exp,
            "feature_schema": "construction-policy-features/1 (86d)",
            "disposition": "HISTORICAL_REFERENCE_REEXTRACT_BY_STATE_PROVENANCE_ONLY (never concatenate V1 86d with V2/V3)",
        }

    vp_p = agv_dir / "datasets" / "verified_preference_pairs.jsonl"
    if vp_p.is_file():
        pairs = [json.loads(ln) for ln in vp_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
        out["historical_verified_preference_pairs_192"] = {
            "total_pairs": len(pairs),
            "dev_family_pairs": sum(1 for p in pairs if str(p.get("structural_cluster", "")).split("|")[0] in DEV_FAMILIES),
            "disposition": "STRICTLY_DEV_SEGREGATED_IF_USED_ELSE_DIAGNOSTIC",
        }

    vc_p = hist_dir / "corrections" / "verified_corrections.jsonl"
    sp_p = hist_dir / "dataset" / "structured_problems.json"
    if vc_p.is_file() and sp_p.is_file():
        vc_rows = [json.loads(ln) for ln in vc_p.read_text(encoding="utf-8").splitlines() if ln.strip()]
        out["historical_vc79"] = {
            "total_groups": len(vc_rows),
            "dev_family_groups": sum(1 for r in vc_rows if any(r["problem_id"].startswith(f"S2P_{f}") for f in DEV_FAMILIES)),
            "note": "57 replayed across V1/V2; DEV-family replayable subset isolated from EVAL families.",
        }
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261210)
    ap.add_argument(
        "--out-tmp",
        type=Path,
        default=model2_experiment_dir("ms-intel"),
    )
    ap.add_argument(
        "--run-dir",
        type=Path,
        default=resolve_script_out_dir("learnable-multi-step-construction-intelligence", repo_root=Path(__file__).resolve().parents[2]),
    )
    args = ap.parse_args()

    t0 = time.perf_counter()
    splits, manifest = build_splits(seed=args.seed)
    splits_path = args.out_tmp / "splits" / "ms_splits.json"
    splits_path.parent.mkdir(parents=True, exist_ok=True)
    splits_path.write_text(json.dumps(splits, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    man_path = args.run_dir / "manifests" / "ms_split_manifest.json"
    man_path.parent.mkdir(parents=True, exist_ok=True)
    manifest["frozen_splits_file"] = str(splits_path)
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Frozen split manifest:", man_path, flush=True)
    print("Split counts:", {k: v["problem_count"] for k, v in manifest["splits"].items()}, flush=True)

    # Mine & run censored rollouts strictly on ms_dev ONLY (ms_final_eval and ms_structural_holdout remain UNTOUCHED)
    cf_doc = collect_ms_dev_counterfactuals(splits["ms_dev"])
    cf_path = args.out_tmp / "datasets" / "ms_dev_counterfactual.json"
    cf_path.parent.mkdir(parents=True, exist_ok=True)
    cf_path.write_text(json.dumps(cf_doc, ensure_ascii=False) + "\n", encoding="utf-8")

    hist_reuse = _audit_historical_experience_reuse()
    # Diagnose V6 ceiling vs ms_dev hard corpus
    report = {
        "schema_version": "hard-decision-and-counterfactual-dataset-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "split_manifest_path": str(man_path),
        "disjointness_verified": manifest["disjointness_checks"],
        "splits_frozen_untouched": ["ms_final_eval", "ms_structural_holdout"],
        "ceiling_diagnosis_phase_d1": {
            "historical_eval_v6_m0_top1": 1.0,
            "ms_dev_m0_list_order_top1": cf_doc["summary"]["m0_list_order_top1_rate"],
            "ms_dev_m0_suboptimal_hard_groups": cf_doc["summary"]["m0_suboptimal_hard_groups"],
            "diagnosis": (
                "Historical eval_v6 yielded M0 Top-1 = 1.0 (ceiling) because single-goal frames placed direct 1-step operators at cands[0]. "
                "ms_dev specifically surfaces non-trivial branching, multi-goal prerequisite ordering, and right-angle/auxiliary-reuse states where M0 list-order is suboptimal."
            ),
        },
        "ms_dev_counterfactual_summary": cf_doc["summary"],
        "scalar_objective_weights_and_sensitivity": {
            "weights": cf_doc["scalar_objective_weights"],
            "sensitivity": cf_doc["summary"]["weighting_sensitivity"],
        },
        "historical_experience_reuse_phase_d5": hist_reuse,
        "dataset_file": str(cf_path),
    }
    rep_path = args.run_dir / "HARD_DECISION_AND_COUNTERFACTUAL_DATASET_REPORT.json"
    rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Wrote", rep_path, flush=True)
    print(json.dumps(cf_doc["summary"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
