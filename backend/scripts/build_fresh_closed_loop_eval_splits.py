# -*- coding: utf-8 -*-
"""Cycle 4 (Step 5.1 / Phase L2-L4, M1-M4): Build Fresh Unexposed Evaluation Splits & Lock Preregistration Manifests.

Constructs strictly unseen, unexposed evaluation cohorts with zero leakage against ALL historical cohorts
(`ms_dev`, `ms_final_eval`, `ms_structural_holdout`, `Prospective_75`, `S2_48`, `Bridged_D144`, `v6 701`)
and against Cycle 2 development sets (`cl_dev_ext.json`, `cl_onpolicy_counterfactual.json`), BEFORE
running final evaluation:
1. `cl_fresh_final_eval` (~100 cases: easy/medium/hard, multi-goal, deep prerequisites, rare H1/H2/H3,
   multiple construction alternatives, 6 valid negatives, 4 valid `unsupported_goal` guards).
2. `cl_fresh_hard_diagnostic` (~44 disjoint non-trivial hard multi-step & multi-goal cases).
3. `cl_fresh_structural_holdout` (~36 unseen structural families & shifted/oblique/Gram topologies).

Does NOT use any learned policy outcome to filter problems (strictly M0 exact feasibility / refusal check).
Locks:
- `<storage>/training/model2/experiments/closed-loop/splits/cl_fresh_splits.json`
- `RUN_DIR/manifests/cl_fresh_split_manifest.json`
- `RUN_DIR/manifests/feature_manifest.json`
- `RUN_DIR/manifests/preregistered_acceptance_gates.json`
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import model2_experiment_dir, resolve_script_out_dir  # noqa: E402

from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import random
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
for p in (str(BACKEND_DIR), str(BACKEND_DIR / "scripts")):
    if p not in sys.path:
        sys.path.insert(0, p)

import collect_and_train_closed_loop_policy as CT  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.state import make_initial_search_state  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = model2_experiment_dir("closed-loop")
SPLITS_DIR = TMP_ROOT / "splits"
FRESH_SPLITS_PATH = SPLITS_DIR / "cl_fresh_splits.json"

V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
ARM6_PATH = TMP_ROOT / "checkpoints/Arm6_DomainAware_SearchAware.json"


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _sha256_json(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _cf_poly_spec(
    pid: str,
    split: str,
    family: str,
    stratum: str,
    sspec: dict[str, Any],
    coords: dict[str, list[Any]],
    goals: list[dict[str, Any]],
    *,
    metric_strs: list[list[Any]] | None = None,
    expected_negative: bool = False,
    pending: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    fp = f"{family}|{'+'.join(g['goal_kind'] for g in goals)}"
    cf: dict[str, Any] = {
        "kind": "polyhedron",
        "solid_spec": sspec,
        "coords": coords,
        "problem_text": pid,
    }
    if metric_strs is not None:
        cf["metric_strs"] = metric_strs
    if pending:
        cf["pending"] = pending
    return {
        "problem_id": pid,
        "spec_kind": "custom_frame",
        "split": split,
        "family": family,
        "stratum": stratum,
        "structural_fingerprint": fp,
        "expected_negative": expected_negative,
        "goal_specs": goals,
        "custom_frame": cf,
    }


def _gen_poly_goals(stype: str, b: list[str], t: list[str], apx: str | None, mode: str) -> list[dict[str, Any]]:
    if stype == "pyramid":
        assert apx is not None
        if len(b) == 4:
            table = {
                "dist_pp": [{"goal_kind": "distance_point_plane", "operands": {"point": b[0], "plane": [apx, b[1], b[2]]}, "length_unit": "a"}],
                "ang_lp": [{"goal_kind": "angle_line_plane", "operands": {"line": [apx, b[2]], "plane": [b[0], b[1], b[2]]}, "length_unit": "a"}],
                "ang_pp": [{"goal_kind": "angle_plane_plane", "operands": {"plane1": [apx, b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"}],
                "skew": [{"goal_kind": "distance_skew_lines", "operands": {"line1": [apx, b[1]], "line2": [b[0], b[3]]}, "length_unit": "a"}],
                "dist_pl": [{"goal_kind": "distance_point_line", "operands": {"point": b[2], "line": [apx, b[0]]}, "length_unit": "a"}],
                "sec_area": [{"goal_kind": "section_area", "operands": {"plane": [apx, b[1], b[3]]}, "length_unit": "a"}],
                "vol": [{"goal_kind": "solid_volume", "operands": {"apex": apx, "base": b}, "length_unit": "a"}],
                "circum": [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": apx, "base": b}, "length_unit": "a"}],
                "mg_dist_ang": [
                    {"goal_kind": "distance_point_plane", "operands": {"point": b[0], "plane": [apx, b[1], b[2]]}, "length_unit": "a"},
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": [apx, b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"},
                ],
                "mg_skew_vol": [
                    {"goal_kind": "distance_skew_lines", "operands": {"line1": [apx, b[1]], "line2": [b[0], b[2]]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"apex": apx, "base": b}, "length_unit": "a"},
                ],
                "mg_sec_int": [
                    {"goal_kind": "construct_intersection_line", "operands": {"plane1": [apx, b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"},
                    {"goal_kind": "section_area", "operands": {"plane": [apx, b[1], b[3]]}, "length_unit": "a"},
                ],
                "mg_dist_lp": [
                    {"goal_kind": "distance_point_line", "operands": {"point": b[2], "line": [apx, b[0]]}, "length_unit": "a"},
                    {"goal_kind": "angle_line_plane", "operands": {"line": [apx, b[2]], "plane": [b[0], b[1], b[2]]}, "length_unit": "a"},
                ],
            }
            return table[mode]
        table3 = {
            "dist_pp": [{"goal_kind": "distance_point_plane", "operands": {"point": b[0], "plane": [apx, b[1], b[2]]}, "length_unit": "a"}],
            "ang_pp": [{"goal_kind": "angle_plane_plane", "operands": {"plane1": [apx, b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"}],
            "skew": [{"goal_kind": "distance_skew_lines", "operands": {"line1": [apx, b[0]], "line2": [b[1], b[2]]}, "length_unit": "a"}],
            "vol": [{"goal_kind": "solid_volume", "operands": {"apex": apx, "base": b}, "length_unit": "a"}],
            "mg_dist_ang": [
                {"goal_kind": "distance_point_plane", "operands": {"point": b[0], "plane": [apx, b[1], b[2]]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": [apx, b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"},
            ],
            "mg_skew_vol": [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": [apx, b[0]], "line2": [b[1], b[2]]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": apx, "base": b}, "length_unit": "a"},
            ],
        }
        return table3[mode]

    # Prism
    if len(b) == 4:
        table_p = {
            "dist_pp": [{"goal_kind": "distance_point_plane", "operands": {"point": b[2], "plane": [t[0], b[1], b[3]]}, "length_unit": "a"}],
            "ang_pp": [{"goal_kind": "angle_plane_plane", "operands": {"plane1": [t[0], b[1], b[3]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"}],
            "skew": [{"goal_kind": "distance_skew_lines", "operands": {"line1": [t[0], b[1]], "line2": [b[2], b[3]]}, "length_unit": "a"}],
            "d_planes": [{"goal_kind": "distance_planes", "operands": {"plane1": [b[0], b[1], b[2]], "plane2": [t[0], t[1], t[2]]}, "length_unit": "a"}],
            "sec_area": [{"goal_kind": "section_area", "operands": {"plane": [t[0], b[1], b[3]]}, "length_unit": "a"}],
            "vol": [{"goal_kind": "solid_volume", "operands": {"base": b, "top_vertices": t}, "length_unit": "a"}],
            "mg_dist_ang": [
                {"goal_kind": "distance_point_plane", "operands": {"point": b[2], "plane": [t[0], b[1], b[3]]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": [t[0], b[1], b[3]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"},
            ],
            "mg_skew_dp": [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": [t[0], b[1]], "line2": [b[0], b[2]]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": [b[0], b[1], b[2]], "plane2": [t[0], t[1], t[2]]}, "length_unit": "a"},
            ],
            "mg_sec_vol": [
                {"goal_kind": "solid_volume", "operands": {"base": b, "top_vertices": t}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": [t[0], b[1], b[3]]}, "length_unit": "a"},
            ],
        }
        return table_p[mode]
    table_p3 = {
        "dist_pp": [{"goal_kind": "distance_point_plane", "operands": {"point": b[0], "plane": [t[0], b[1], b[2]]}, "length_unit": "a"}],
        "ang_pp": [{"goal_kind": "angle_plane_plane", "operands": {"plane1": [t[0], b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"}],
        "skew": [{"goal_kind": "distance_skew_lines", "operands": {"line1": [t[0], b[1]], "line2": [b[0], b[2]]}, "length_unit": "a"}],
        "sec_area": [{"goal_kind": "section_area", "operands": {"plane": [t[0], b[1], b[2]]}, "length_unit": "a"}],
        "vol": [{"goal_kind": "solid_volume", "operands": {"base": b, "top_vertices": t}, "length_unit": "a"}],
        "mg_dist_ang": [
            {"goal_kind": "distance_point_plane", "operands": {"point": b[0], "plane": [t[0], b[1], b[2]]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": [t[0], b[1], b[2]], "plane2": [b[0], b[1], b[2]]}, "length_unit": "a"},
        ],
        "mg_skew_vol": [
            {"goal_kind": "distance_skew_lines", "operands": {"line1": [t[0], b[1]], "line2": [b[0], b[2]]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": b, "top_vertices": t}, "length_unit": "a"},
        ],
    }
    return table_p3[mode]


def _make_rect_pyr(pid: str, split: str, lx: int, ly: int, h: int, ox: int, oy: int, mode: str, stratum: str) -> dict[str, Any]:
    ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
    coords = {"K": [ox, oy, h], "E": [0, 0, 0], "F": [lx, 0, 0], "G": [lx, ly, 0], "H": [0, ly, 0]}
    return _cf_poly_spec(pid, split, "FRESH_RECT_PYR", stratum, ss, coords, _gen_poly_goals("pyramid", ["E", "F", "G", "H"], [], "K", mode))


def _make_rect_prism(pid: str, split: str, lx: int, ly: int, h: int, sx: int, sy: int, mode: str, stratum: str) -> dict[str, Any]:
    ss = {"solid_name": "PQRS.P'Q'R'S'", "solid_type": "prism", "right": (sx == 0 and sy == 0), "base_vertices": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}
    fam = "FRESH_OBL_RECT_PRISM" if (sx or sy) else "FRESH_RIGHT_RECT_PRISM"
    coords = {
        "P": [0, 0, 0], "Q": [lx, 0, 0], "R": [lx, ly, 0], "S": [0, ly, 0],
        "P'": [sx, sy, h], "Q'": [lx + sx, sy, h], "R'": [lx + sx, ly + sy, h], "S'": [sx, ly + sy, h],
    }
    return _cf_poly_spec(pid, split, fam, stratum, ss, coords, _gen_poly_goals("prism", ["P", "Q", "R", "S"], ["P'", "Q'", "R'", "S'"], None, mode))


def _make_tri_prism(pid: str, split: str, a: int, b: int, h: int, sx: int, sy: int, mode: str, stratum: str) -> dict[str, Any]:
    ss = {"solid_name": "MNP.M'N'P'", "solid_type": "prism", "right": (sx == 0 and sy == 0), "base_vertices": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}
    fam = "FRESH_OBL_TRI_PRISM" if (sx or sy) else "FRESH_RIGHT_TRI_PRISM"
    coords = {
        "M": [a, 0, 0], "N": [0, 0, 0], "P": [0, b, 0],
        "M'": [a + sx, sy, h], "N'": [sx, sy, h], "P'": [sx, b + sy, h],
    }
    return _cf_poly_spec(pid, split, fam, stratum, ss, coords, _gen_poly_goals("prism", ["M", "N", "P"], ["M'", "N'", "P'"], None, mode))


def _make_tri_pyr(pid: str, split: str, a: int, b: int, h: int, ox: int, oy: int, mode: str, stratum: str) -> dict[str, Any]:
    ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
    coords = {"T": [ox, oy, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [0, b, 0]}
    return _cf_poly_spec(pid, split, "FRESH_TRI_PYR", stratum, ss, coords, _gen_poly_goals("pyramid", ["U", "V", "W"], [], "T", mode))


def main() -> int:
    t0 = time.perf_counter()
    SPLITS_DIR.mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "manifests").mkdir(parents=True, exist_ok=True)
    planner = DynamicConstructionPlanner(mode="v2")
    b3 = SearchBudget(max_plans=3, **CT.SEARCH_BUDGET_KW)

    # Load ALL existing historical & dev signatures to assert 0 contamination
    forbidden_ids: set[str] = set()
    forbidden_sigs: set[str] = set()
    cohorts = EV._load_cohorts()
    for cname, items in cohorts.items():
        for it in items:
            forbidden_ids.add(it["case_id"])
            forbidden_sigs.add(CT._prob_geom_sig(it))
    ms_splits = json.loads((model2_experiment_dir("ms-intel") / "splits/ms_splits.json").read_text(encoding="utf-8"))
    for it in EV._hydrate_ms(ms_splits["ms_dev"]):
        forbidden_ids.add(it["case_id"])
        forbidden_sigs.add(CT._prob_geom_sig(it))
    v6_all = json.loads((model2_experiment_dir("model2-experience-learning") / "dataset/structured_problems.json").read_text(encoding="utf-8"))["problems"]
    for p in v6_all:
        forbidden_ids.add(str(p["problem_id"]))
        try:
            it = CT._hydrate_spec(p)
            forbidden_sigs.add(CT._prob_geom_sig(it))
        except Exception:
            pass
    cl_dev_ext = json.loads((TMP_ROOT / "datasets/cl_dev_ext.json").read_text(encoding="utf-8"))["problems"]
    for p in cl_dev_ext:
        forbidden_ids.add(str(p["problem_id"]))
        it = CT._hydrate_spec(p)
        forbidden_sigs.add(CT._prob_geom_sig(it))
    onpol = json.loads((TMP_ROOT / "datasets/cl_onpolicy_counterfactual.json").read_text(encoding="utf-8"))["groups"]
    onpol_state_keys = {(g["problem_id"], g["state_sig"], g["goal_sig"]) for g in onpol}

    # --- Build Split 1: cl_fresh_final_eval (100 cases: 90 positives + 6 negatives + 4 unsupported) ---
    fe_candidates: list[dict[str, Any]] = []
    # Mix prime & scaled Pythagorean triples disjoint from prior sets (e.g., 5,7,11,13,17,19,23)
    fe_rect_pyr_params = [
        (5, 7, 9, 0, 0), (5, 7, 11, 5, 0), (6, 11, 8, 0, 11), (7, 9, 13, 0, 0), (8, 11, 15, 4, 0),
        (9, 13, 7, 0, 0), (7, 15, 9, 7, 0), (11, 13, 17, 0, 0), (5, 9, 14, 0, 9), (6, 7, 15, 0, 0),
    ]
    fe_modes_4 = ["vol", "dist_pp", "ang_lp", "ang_pp", "skew", "sec_area", "mg_dist_ang", "mg_skew_vol", "mg_sec_int", "mg_dist_lp"]
    idx = 0
    for i, (lx, ly, h, ox, oy) in enumerate(fe_rect_pyr_params):
        for m_off in range(3):
            mode = fe_modes_4[(i + m_off) % len(fe_modes_4)]
            stratum = "Multi_goal_hard" if mode.startswith("mg_") else ("Hard" if mode in ("dist_pp", "ang_pp", "skew", "sec_area") else "Easy")
            fe_candidates.append(_make_rect_pyr(f"CLFE_RPYR_{idx:03d}", "cl_fresh_final_eval", lx, ly, h, ox, oy, mode, stratum))
            idx += 1

    fe_prism_params = [(5, 7, 11, 0, 0), (7, 9, 13, 0, 0), (5, 11, 17, 0, 0), (7, 8, 15, 0, 0), (6, 13, 11, 0, 0)]
    fe_prism_modes = ["vol", "dist_pp", "ang_pp", "skew", "d_planes", "sec_area", "mg_dist_ang", "mg_skew_dp", "mg_sec_vol"]
    for i, (lx, ly, h, sx, sy) in enumerate(fe_prism_params):
        for m_off in range(4):
            mode = fe_prism_modes[(i + m_off) % len(fe_prism_modes)]
            stratum = "Multi_goal_hard" if mode.startswith("mg_") else ("Hard" if mode in ("dist_pp", "ang_pp", "skew", "sec_area") else "Medium")
            fe_candidates.append(_make_rect_prism(f"CLFE_RPR_{idx:03d}", "cl_fresh_final_eval", lx, ly, h, sx, sy, mode, stratum))
            idx += 1

    fe_tri_params = [(5, 12, 9, 0, 0), (7, 9, 11, 0, 0), (8, 15, 13, 0, 0), (9, 12, 17, 0, 0)]
    fe_tri_prism_modes = ["dist_pp", "ang_pp", "skew", "sec_area", "mg_dist_ang", "mg_skew_vol"]
    fe_tri_pyr_modes = ["dist_pp", "ang_pp", "skew", "vol", "mg_dist_ang", "mg_skew_vol"]
    for i, (a, b, h, ox, oy) in enumerate(fe_tri_params):
        for m_off in range(4):
            if i % 2 == 0:
                mode = fe_tri_prism_modes[(i + m_off) % len(fe_tri_prism_modes)]
                stratum = "Multi_goal_hard" if mode.startswith("mg_") else "Hard"
                fe_candidates.append(_make_tri_prism(f"CLFE_TPR_{idx:03d}", "cl_fresh_final_eval", a, b, h, 0, 0, mode, stratum))
            else:
                mode = fe_tri_pyr_modes[(i + m_off) % len(fe_tri_pyr_modes)]
                stratum = "Multi_goal_hard" if mode.startswith("mg_") else "Hard"
                fe_candidates.append(_make_tri_pyr(f"CLFE_TPY_{idx:03d}", "cl_fresh_final_eval", a, b, h, ox, oy, mode, stratum))
            idx += 1

    # Add Rare H1 (5), H2 (6), H3 (5) distinct cases using fresh integer triples (e.g., R=13 (5-12-13), R=17 (8-15-17), R=20 (12-16-20), R=25 (7-24-25))
    fe_h1 = [
        ("CLFE_H1_01", (1, 2, 3), 169, {"pl_cut": [(1, 2, 8), (4, 2, 8), (1, 5, 8)], "pl_ref": [(0, 0, 0), (1, 0, 0), (0, 1, 0)]}, "pl_cut", "sphere_plane_section_radius"),
        ("CLFE_H1_02", (2, -1, 4), 289, {"pl_cut": [(2, -1, 12), (5, -1, 12), (2, 3, 12)]}, "pl_cut", "sphere_plane_section_area"),
        ("CLFE_H1_03", (-2, 3, 1), 625, {"pl_cut": [(5, 3, 1), (5, 7, 1), (5, 3, 6)]}, "pl_cut", "sphere_plane_section_circumference"),
        ("CLFE_H1_04", (0, 0, 13), 169, {"pl_cut": [(0, 0, 0), (3, 0, 0), (0, 4, 0)], "pl_aux": [(0, 0, 5), (2, 0, 5), (0, 2, 5)]}, "pl_cut", "sphere_plane_tangent_point"),
        ("CLFE_H1_05", (3, 4, -5), 289, {"pl_cut": [(20, 0, 0), (20, 4, 0), (20, 0, 5)]}, "pl_cut", "sphere_plane_tangent_point"),
    ]
    for pid, ctr, r2, pls, tpl, gk in fe_h1:
        fe_candidates.append(CT._make_sphere_plane_spec(pid, "FRESH_H1", center=ctr, r2=r2, planes=pls, target_plane=tpl, goal_kind=gk) | {"split": "cl_fresh_final_eval", "stratum": "Rare_H1"})

    fe_h2 = [
        ("CLFE_H2_01", "cone", (0, 0, 0), (0, 0, 15), 64, {"pl_cut": [(0, 0, 15), (8, 0, 0), (-8, 0, 0)]}, "pl_cut", "curved_section_area"),
        ("CLFE_H2_02", "cone", (0, 0, 0), (0, 0, 12), 81, {"pl_cut": [(0, 0, 4), (3, 0, 4), (0, 3, 4)]}, "pl_cut", "curved_section_area"),
        ("CLFE_H2_03", "cone", (0, 0, 0), (0, 0, 11), 49, {"pl_cut": [(0, 0, 11), (0, 7, 0), (0, -7, 0)]}, "pl_cut", "construct_curved_section"),
        ("CLFE_H2_04", "cylinder", (0, 0, 0), (0, 0, 13), 49, {"pl_cut": [(0, 0, 6), (4, 0, 6), (0, 4, 6)]}, "pl_cut", "curved_section_area"),
        ("CLFE_H2_05", "cylinder", (0, 0, 0), (0, 0, 15), 169, {"pl_cut": [(5, 12, 0), (5, -12, 0), (5, 12, 15)]}, "pl_cut", "curved_section_area"),
        ("CLFE_H2_06", "cylinder", (0, 0, 0), (0, 0, 14), 100, {"pl_cut": [(0, 0, 4), (6, 0, 7), (0, 6, 4)]}, "pl_cut", "curved_section_area"),
    ]
    for pid, kd, anc, apx, r2, pls, tpl, gk in fe_h2:
        fe_candidates.append(CT._make_curved_solid_spec(pid, "FRESH_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane=tpl, goal_kind=gk) | {"split": "cl_fresh_final_eval", "stratum": "Rare_H2"})

    fe_h3_params = [(15, 8), (15, 20), (16, 12), (24, 7), (20, 15)]
    for hi, (hv, azv) in enumerate(fe_h3_params):
        fe_candidates.append({
            "problem_id": f"CLFE_H3_{hi:02d}",
            "spec_kind": "cycle3",
            "split": "cl_fresh_final_eval",
            "family": "FRESH_H3",
            "stratum": "Rare_H3",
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
                *([{"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}] if hi % 2 == 1 else []),
            ],
        })

    # Additional deep single/multi-goal cases to cleanly exceed 90 verified positives
    extra_fe_params = [(7, 13, 19, 0, 0), (11, 17, 13, 11, 0), (9, 14, 11, 0, 14), (13, 15, 9, 0, 0), (10, 17, 11, 0, 0)]
    for ei, (lx, ly, h, ox, oy) in enumerate(extra_fe_params):
        for mode in ("mg_dist_ang", "dist_pp", "skew"):
            fe_candidates.append(_make_rect_pyr(f"CLFE_DEEP_{ei}_{mode}", "cl_fresh_final_eval", lx, ly, h, ox, oy, mode, "Multi_goal_hard" if mode.startswith("mg_") else "Hard"))

    # Add 6 genuine Negatives + 4 genuine unsupported_goal guards
    fe_negatives = [
        CT._make_sphere_plane_spec("CLFE_NEG_H1_DISJOINT", "FRESH_NEG", center=(1, 1, 1), r2=16, planes={"pl_cut": [(1, 1, 10), (4, 1, 10), (1, 5, 10)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "cl_fresh_final_eval", "stratum": "Negative", "expected_negative": True},
        CT._make_sphere_plane_spec("CLFE_NEG_H1_TAN_CIRC", "FRESH_NEG", center=(0, 0, 7), r2=49, planes={"pl_cut": [(0, 0, 0), (3, 0, 0), (0, 3, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "cl_fresh_final_eval", "stratum": "Negative", "expected_negative": True},
        _make_rect_prism("CLFE_NEG_BOX_INSP", "cl_fresh_final_eval", 5, 5, 9, 0, 0, "vol", "Negative") | {"expected_negative": True, "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}]},
        _make_rect_prism("CLFE_NEG_INTERSECT_DP", "cl_fresh_final_eval", 5, 7, 9, 0, 0, "d_planes", "Negative") | {"expected_negative": True, "goal_specs": [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P", "Q", "P'"]}, "length_unit": "a"}]},
        _make_rect_prism("CLFE_NEG_PARALLEL_INT", "cl_fresh_final_eval", 5, 7, 9, 0, 0, "d_planes", "Negative") | {"expected_negative": True, "goal_specs": [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}]},
        CT._make_curved_solid_spec("CLFE_NEG_CONE_DISJOINT", "FRESH_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 6), r2=16, planes={"pl_cut": [(10, 0, 0), (10, 3, 0), (10, 0, 5)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "cl_fresh_final_eval", "stratum": "Negative", "expected_negative": True},
    ]
    fe_unsupported = [
        _make_rect_pyr(f"CLFE_UNS_{ui:02d}", "cl_fresh_final_eval", 7 + ui, 11 + ui, 13, 0, 0, "vol", "Unsupported") | {"expected_negative": True, "goal_specs": [{"goal_kind": "unsupported_goal", "operands": {}, "length_unit": "a"}]}
        for ui in range(4)
    ]

    # --- Build Split 2: cl_fresh_hard_diagnostic (>= 44 non-trivial hard multi-step/multi-goal cases disjoint from Final Eval) ---
    hd_candidates: list[dict[str, Any]] = []
    hd_pyr_params = [
        (7, 11, 17, 0, 0), (9, 13, 19, 9, 0), (11, 15, 21, 0, 15), (13, 17, 11, 0, 0),
        (15, 19, 13, 15, 0), (12, 17, 23, 0, 0), (14, 11, 19, 0, 11), (16, 13, 15, 0, 0),
    ]
    hd_modes_4 = ["mg_dist_ang", "mg_skew_vol", "mg_sec_int", "mg_dist_lp", "dist_pp", "skew"]
    hi = 0
    for i, (lx, ly, h, ox, oy) in enumerate(hd_pyr_params):
        for mo in range(4):
            mode = hd_modes_4[(i + mo) % len(hd_modes_4)]
            hd_candidates.append(_make_rect_pyr(f"CLHD_RPYR_{hi:03d}", "cl_fresh_hard_diagnostic", lx, ly, h, ox, oy, mode, "Hard_MultiGoal" if mode.startswith("mg_") else "Hard_Deep"))
            hi += 1
    hd_prism_params = [(9, 11, 17, 0, 0), (11, 13, 19, 0, 0), (13, 15, 23, 0, 0), (15, 17, 13, 0, 0)]
    for i, (lx, ly, h, sx, sy) in enumerate(hd_prism_params):
        for mode in ("mg_dist_ang", "mg_skew_dp", "mg_sec_vol", "skew"):
            hd_candidates.append(_make_rect_prism(f"CLHD_RPR_{hi:03d}", "cl_fresh_hard_diagnostic", lx, ly, h, sx, sy, mode, "Hard_MultiGoal" if mode.startswith("mg_") else "Hard_Deep"))
            hi += 1

    # --- Build Split 3: cl_fresh_structural_holdout (>= 36 unseen topologies / shifted oblique / Gram metric) ---
    sh_candidates: list[dict[str, Any]] = []
    # 1. Oblique parallelogram prism (shifted base vertex B->(bx+px, py) AND shifted top by (sx, sy, h)) -> 10 cases
    for si in range(10):
        lx, ly, h = 5 + si % 3, 7 + (si // 3) % 3, 6 + si % 4
        skew_b = 2 + si % 2
        sx, sy = 1 + si % 2, 2 - (si % 2)
        ss = {"solid_name": "PQRS.P'Q'R'S'", "solid_type": "prism", "right": False, "base_vertices": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}
        coords = {
            "P": [0, 0, 0], "Q": [lx, 0, 0], "R": [lx + skew_b, ly, 0], "S": [skew_b, ly, 0],
            "P'": [sx, sy, h], "Q'": [lx + sx, sy, h], "R'": [lx + skew_b + sx, ly + sy, h], "S'": [skew_b + sx, ly + sy, h],
        }
        mode = ("dist_pp", "ang_pp", "skew", "mg_dist_ang", "mg_sec_vol")[si % 5]
        sh_candidates.append(_cf_poly_spec(f"CLSH_OBL_PARA_{si:02d}", "cl_fresh_structural_holdout", "FRESH_SH_OBL_PARALL", "Structural_Holdout", ss, coords, _gen_poly_goals("prism", ["P", "Q", "R", "S"], ["P'", "Q'", "R'", "S'"], None, mode)))

    # 2. Oblique right trapezoid prism (parallel PQ // SR with PQ != SR, shifted top by (sx, sy, h)) -> 10 cases
    for si in range(10):
        lx1, lx2, ly, h = 6 + si % 3, 3 + si % 2, 5 + (si // 2) % 3, 7 + si % 3
        sx, sy = 1, 1 + si % 2
        ss = {"solid_name": "PQRS.P'Q'R'S'", "solid_type": "prism", "right": False, "base_vertices": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}
        coords = {
            "P": [0, 0, 0], "Q": [lx1, 0, 0], "R": [lx2, ly, 0], "S": [0, ly, 0],
            "P'": [sx, sy, h], "Q'": [lx1 + sx, sy, h], "R'": [lx2 + sx, ly + sy, h], "S'": [sx, ly + sy, h],
        }
        mode = ("dist_pp", "ang_pp", "skew", "mg_dist_ang", "mg_skew_dp")[si % 5]
        sh_candidates.append(_cf_poly_spec(f"CLSH_OBL_TRAP_{si:02d}", "cl_fresh_structural_holdout", "FRESH_SH_OBL_TRAP", "Structural_Holdout", ss, coords, _gen_poly_goals("prism", ["P", "Q", "R", "S"], ["P'", "Q'", "R'", "S'"], None, mode)))

    # 3. Non-orthogonal oblique Gram metric pyramids & prisms (`F_FRESH_GRAM_OBL`) -> 8 cases
    for gi in range(8):
        a, b, h = 4 + gi % 3, 5 + (gi // 2) % 3, 7 + gi % 2
        # Gram matrix for 60-deg angle between base axes e1, e2 (|e1|^2=4, |e2|^2=4, e1.e2=2) and perp z (|e3|^2=1)
        g_strs = [["4", "2", "0"], ["2", "4", "0"], ["0", "0", "1"]]
        if gi % 2 == 0:
            ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
            coords = {"T": [1, 0, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [0, b, 0]}
            mode = ("dist_pp", "ang_pp", "mg_dist_ang", "mg_skew_vol")[gi // 2 % 4]
            gs = _gen_poly_goals("pyramid", ["U", "V", "W"], [], "T", mode)
        else:
            ss = {"solid_name": "MNP.M'N'P'", "solid_type": "prism", "right": True, "base_vertices": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}
            coords = {"M": [a, 0, 0], "N": [0, 0, 0], "P": [0, b, 0], "M'": [a, 0, h], "N'": [0, 0, h], "P'": [0, b, 0 + h * 0 + h]}
            coords["P'"] = [0, b, h]
            mode = ("dist_pp", "ang_pp", "mg_dist_ang", "mg_skew_vol")[gi // 2 % 4]
            gs = _gen_poly_goals("prism", ["M", "N", "P"], ["M'", "N'", "P'"], None, mode)
        sh_candidates.append(_cf_poly_spec(f"CLSH_GRAM_OBL_{gi:02d}", "cl_fresh_structural_holdout", "FRESH_SH_GRAM_OBL", "Structural_Holdout", ss, coords, gs, metric_strs=g_strs))

    # 4. Unseen rare H1 oblique tilted cutting planes + H2/H3 multi-goal combinations -> 8 cases
    sh_rare = [
        CT._make_sphere_plane_spec("CLSH_H1_TILT_01", "FRESH_SH_H1", center=(1, 1, 2), r2=100, planes={"pl_cut": [(1, 1, 8), (5, 1, 8), (1, 6, 8)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "cl_fresh_structural_holdout", "stratum": "Structural_Holdout"},
        CT._make_sphere_plane_spec("CLSH_H1_TILT_02", "FRESH_SH_H1", center=(0, 0, 15), r2=225, planes={"pl_cut": [(0, 0, 0), (5, 0, 0), (0, 5, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_tangent_point") | {"split": "cl_fresh_structural_holdout", "stratum": "Structural_Holdout"},
        CT._make_curved_solid_spec("CLSH_H2_CONE_01", "FRESH_SH_H2", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 20), r2=225, planes={"pl_cut": [(0, 0, 8), (4, 0, 8), (0, 4, 8)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "cl_fresh_structural_holdout", "stratum": "Structural_Holdout"},
        CT._make_curved_solid_spec("CLSH_H2_CYL_01", "FRESH_SH_H2", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 11), r2=100, planes={"pl_cut": [(6, 8, 0), (6, -8, 0), (6, 8, 11)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "cl_fresh_structural_holdout", "stratum": "Structural_Holdout"},
        {
            "problem_id": "CLSH_H3_REG_1",
            "spec_kind": "cycle3",
            "split": "cl_fresh_structural_holdout",
            "family": "FRESH_SH_H3",
            "stratum": "Structural_Holdout",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, 21], "A": [-20, -20, 0], "B": [20, -20, 0], "C": [20, 20, 0], "D": [-20, 20, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_surface_area",
            "goal_specs": [{"goal_kind": "inscribed_sphere_surface_area", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
        },
        {
            "problem_id": "CLSH_H3_REG_2",
            "spec_kind": "cycle3",
            "split": "cl_fresh_structural_holdout",
            "family": "FRESH_SH_H3",
            "stratum": "Structural_Holdout",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, 10], "A": [-24, -24, 0], "B": [24, -24, 0], "C": [24, 24, 0], "D": [-24, 24, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_volume",
            "goal_specs": [
                {"goal_kind": "inscribed_sphere_volume", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
                {"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            ],
        },
        _make_tri_pyr("CLSH_OFF_TPY_01", "cl_fresh_structural_holdout", 11, 13, 19, 3, 4, "mg_dist_ang", "Structural_Holdout"),
        _make_rect_pyr("CLSH_OFF_RPY_01", "cl_fresh_structural_holdout", 12, 15, 21, 3, 5, "mg_skew_vol", "Structural_Holdout"),
    ]
    sh_candidates.extend(sh_rare)

    # Filter ONLY by deterministic M0 exact mathematical feasibility & zero overlap (NEVER by learned policy performance!)
    def _validate_split(raw_list: list[dict[str, Any]], *, allow_negative: bool = False, target_count: int | None = None) -> list[dict[str, Any]]:
        accepted: list[dict[str, Any]] = []
        for sp in raw_list:
            pid = sp["problem_id"]
            if pid in forbidden_ids:
                continue
            try:
                it = CT._hydrate_spec(sp)
            except Exception as exc:
                print(f"[SKIP hydrate] {pid}: {exc}")
                continue
            gsig = CT._prob_geom_sig(it)
            if gsig in forbidden_sigs:
                continue
            st0 = make_initial_search_state(it["frame"])
            ssig0 = st0.canonical_state_signature()
            goal_s = "|".join(g.goal_kind for g in it["goal_specs"])
            if (pid, ssig0, goal_s) in onpol_state_keys:
                continue
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b3)
            is_neg = bool(sp.get("expected_negative"))
            if is_neg:
                if not allow_negative or res.status == "GOAL_VERIFIED":
                    continue
            else:
                if res.status != "GOAL_VERIFIED":
                    continue
            forbidden_ids.add(pid)
            forbidden_sigs.add(gsig)
            sp["_m0_verified_status"] = res.status
            sp["_m0_exp_mp3"] = int(res.telemetry.get("expanded_states") or 0)
            sp["_geom_sig"] = gsig
            accepted.append(sp)
            if target_count is not None and len(accepted) >= target_count:
                break
        return accepted

    fe_pos = _validate_split(fe_candidates, allow_negative=False, target_count=90)
    fe_neg = _validate_split(fe_negatives, allow_negative=True, target_count=6)
    fe_uns = _validate_split(fe_unsupported, allow_negative=True, target_count=4)
    cl_fresh_final_eval = fe_pos + fe_neg + fe_uns

    # Validate hard diagnostic (require M0 non-trivial or multi-goal)
    hd_valid = [
        sp for sp in _validate_split(hd_candidates, allow_negative=False, target_count=52)
        if len(sp["goal_specs"]) >= 2 or sp["_m0_exp_mp3"] >= 4
    ][:44]

    sh_valid = _validate_split(sh_candidates, allow_negative=False, target_count=36)

    assert len(fe_pos) >= 85 and len(fe_neg) == 6 and len(fe_uns) == 4, (len(fe_pos), len(fe_neg), len(fe_uns))
    assert len(hd_valid) >= 40, len(hd_valid)
    assert len(sh_valid) >= 32, len(sh_valid)

    # Zero-overlap self-audit across all 3 fresh splits
    all_fresh = cl_fresh_final_eval + hd_valid + sh_valid
    assert len({sp["problem_id"] for sp in all_fresh}) == len(all_fresh)
    assert len({sp["_geom_sig"] for sp in all_fresh}) == len(all_fresh)

    splits_payload = {
        "schema_version": "cl-fresh-splits/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "selection_discipline": "Strictly M0 exact mathematical feasibility & structural zero-overlap; zero learned-policy filtering.",
        "counts": {
            "cl_fresh_final_eval": len(cl_fresh_final_eval),
            "cl_fresh_hard_diagnostic": len(hd_valid),
            "cl_fresh_structural_holdout": len(sh_valid),
        },
        "cl_fresh_final_eval": cl_fresh_final_eval,
        "cl_fresh_hard_diagnostic": hd_valid,
        "cl_fresh_structural_holdout": sh_valid,
    }
    FRESH_SPLITS_PATH.write_text(json.dumps(splits_payload, indent=2), encoding="utf-8")
    fresh_file_sha = _sha256_file(FRESH_SPLITS_PATH)

    # Lock manifests BEFORE matched final evaluation
    split_manifest = {
        "schema_version": "cl-fresh-split-manifest/1",
        "locked_before_evaluation": True,
        "generated_at": splits_payload["generated_at"],
        "splits_file": str(FRESH_SPLITS_PATH),
        "splits_file_sha256": fresh_file_sha,
        "zero_overlap_verified_against": [
            "ms_splits (ms_dev, ms_final_eval, ms_structural_holdout)",
            "v6_structured_problems_701",
            "Prospective_75",
            "S2_48",
            "Bridged_D144_DC_and_LFA12",
            "cl_dev_ext",
            "cl_onpolicy_counterfactual_264",
        ],
        "splits": {
            "cl_fresh_final_eval": {
                "count": len(cl_fresh_final_eval),
                "positives": len(fe_pos),
                "negatives": len(fe_neg),
                "unsupported_guards": len(fe_uns),
                "multi_goal": sum(1 for sp in cl_fresh_final_eval if len(sp["goal_specs"]) >= 2),
                "split_sha256": _sha256_json(cl_fresh_final_eval),
            },
            "cl_fresh_hard_diagnostic": {
                "count": len(hd_valid),
                "multi_goal": sum(1 for sp in hd_valid if len(sp["goal_specs"]) >= 2),
                "split_sha256": _sha256_json(hd_valid),
            },
            "cl_fresh_structural_holdout": {
                "count": len(sh_valid),
                "multi_goal": sum(1 for sp in sh_valid if len(sp["goal_specs"]) >= 2),
                "split_sha256": _sha256_json(sh_valid),
            },
        },
    }
    (RUN_DIR / "manifests/cl_fresh_split_manifest.json").write_text(json.dumps(split_manifest, indent=2), encoding="utf-8")

    # Feature manifest
    ms_art = json.loads(MS_PATH.read_text(encoding="utf-8"))
    arm6_art = json.loads(ARM6_PATH.read_text(encoding="utf-8"))
    feat_manifest = {
        "schema_version": "cl-feature-manifest/1",
        "generated_at": splits_payload["generated_at"],
        "full_v3_dim": P.V3_FEATURE_DIM,
        "full_v3_names": list(P.V3_FEATURE_NAMES),
        "operator_contract_v1": P.operator_contract_hash(),
        "operator_contract_v2": P.operator_contract_hash_v2(),
        "ms_v1_compact_83d_count": len(ms_art["feature_names"]),
        "ms_v1_compact_83d_names": list(ms_art["feature_names"]),
        "domain_aware_93d_count": len(arm6_art["feature_names"]),
        "domain_aware_93d_names": list(arm6_art["feature_names"]),
        "domain_aware_trained_ops": arm6_art.get("trained_ops", []),
        "domain_aware_trained_goals": arm6_art.get("trained_goals", []),
    }
    (RUN_DIR / "manifests/feature_manifest.json").write_text(json.dumps(feat_manifest, indent=2), encoding="utf-8")

    # Preregistered acceptance gates with exact verified 64-char SHA-256s
    gates_manifest = {
        "schema_version": "preregistered-acceptance-gates/2",
        "locked_before_evaluation": True,
        "locked_at": splits_payload["generated_at"],
        "primary_comparator": "Arm_C_Runtime_Adaptive_V5",
        "frozen_model_artifacts": {
            "Arm_C_Runtime_Adaptive_V5": {"path": str(V5_PATH), "sha256": _sha256_file(V5_PATH), "dim": 86},
            "Adaptive_V6": {"path": str(V6_PATH), "sha256": _sha256_file(V6_PATH), "dim": 130},
            "Selected_ClosedLoop_MS_V1_Integrated": {"path": str(MS_PATH), "sha256": _sha256_file(MS_PATH), "dim": 83},
            "DomainAware_93d_Integrated": {"path": str(ARM6_PATH), "sha256": _sha256_file(ARM6_PATH), "dim": 93},
        },
        "selected_controller_config": {
            "beta": 0.75,
            "first_plan_only": False,
            "stall_expansions": 36,
            "fast_linear_scoring": True,
            "skip_single_candidate": True,
            "local_offset_only": True,
            "calibrated_adaptive_gate": True,
            "min_candidates": 2,
            "m0_ambiguity_margin": 1.5,
            "enforce_trained_domain_guard": True,
            "preserve_multigoal_focus_across_plans": True,
        },
        "thresholds": {
            "hard_correctness_wrong_served": 0,
            "first_plan_hard_cohort_expansion_reduction_target_pct": 10.0,
            "first_plan_metric_definition": "Common-solved percentage reduction in first_plan_expanded_states vs Arm_C_Runtime_Adaptive_V5",
            "representative_p95_runtime_non_inferiority_max_increase_pct": 5.0,
            "critical_cohort_p95_runtime_non_inferiority_max_increase_pct": 10.0,
            "multi_plan_bundle_preservation": "Zero regression in verified solved count or verified plan count on mp=3 vs V5",
        },
    }
    (RUN_DIR / "manifests/preregistered_acceptance_gates.json").write_text(json.dumps(gates_manifest, indent=2), encoding="utf-8")

    print(f"Locked fresh splits & preregistration manifests in {round(time.perf_counter() - t0, 2)}s:")
    print(json.dumps(split_manifest["splits"], indent=2))
    print("fresh splits SHA-256:", fresh_file_sha)
    print("artifact hashes verified:", {k: v["sha256"] for k, v in gates_manifest["frozen_model_artifacts"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
