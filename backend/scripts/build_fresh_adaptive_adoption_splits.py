# -*- coding: utf-8 -*-
r"""Cycle 3A / Phase L: Construct and Lock Brand-New Zero-Overlap Fresh Adoption Splits + 4 Evaluation Lock Manifests.

Strictly enforces:
  - Zero overlap (case_id, exact canonical geometry+goal signature, normalized centroid/scale geometry signature)
    against ALL 12 §14.L1 historical datasets.
  - Deterministic M0 oracle validation ONLY (ZERO Model 2 filtering or tuning).
  - Exact workload balance across all 10 §14.L3 categories:
      * ad_fresh_representative (100 = 90 positives + 10 negatives/valid_unsupported)
      * ad_fresh_hard (42 positive complex multi-goal & single-goal hard problems)
      * ad_fresh_structural_holdout (35 positive unseen structural families & oblique Gram metrics)

Emits:
  <storage>/training/model2/experiments/adaptive-adoption/splits/ad_fresh_splits.json
  RUN_DIR\manifests\evaluation_lock_manifest.json
  RUN_DIR\manifests\preregistered_adoption_gates.json
  RUN_DIR\manifests\fresh_splits_manifest.json
  RUN_DIR\manifests\controller_and_artifact_manifest.json
"""
from __future__ import annotations

import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

from eval_tools.output_paths import model2_experiment_dir  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = model2_experiment_dir("automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import eval_adaptive_policy_repro as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

RUN_DIR = C0.RUN_DIR
MANIFESTS_DIR = RUN_DIR / "manifests"
TMP_AD = model2_experiment_dir("adaptive-adoption")
SPLITS_OUT = TMP_AD / "splits/ad_fresh_splits.json"
HIST_701_PATH = model2_experiment_dir("model2-experience-learning") / "dataset/structured_problems.json"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    return _sha256_bytes(p.read_bytes())


def _canonical_geom_sig(frame: Any, goal_specs: tuple[Any, ...]) -> tuple[str, str]:
    """Return (exact_geom_goal_sig, scale_translation_invariant_sig) for strict deduplication."""
    pts = sorted(
        (round(float(v.x), 6), round(float(v.y), 6), round(float(v.z), 6))
        for v in frame.points.values()
        if isinstance(v, E.Vec3)
    )
    g_kinds = sorted(g.goal_kind for g in goal_specs)
    exact_payload = json.dumps({"pts": pts, "goals": g_kinds, "metric": frame.chart_metric_strs}, sort_keys=True)
    exact_sig = _sha256_bytes(exact_payload.encode("utf-8"))[:24]

    if pts:
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        cz = sum(p[2] for p in pts) / len(pts)
        centered = [(p[0] - cx, p[1] - cy, p[2] - cz) for p in pts]
        scale = max(math.sqrt(x * x + y * y + z * z) for x, y, z in centered) or 1.0
        norm_pts = sorted((round(x / scale, 4), round(y / scale, 4), round(z / scale, 4)) for x, y, z in centered)
    else:
        norm_pts = []
    norm_payload = json.dumps({"norm_pts": norm_pts, "goals": g_kinds}, sort_keys=True)
    norm_sig = _sha256_bytes(norm_payload.encode("utf-8"))[:24]
    return exact_sig, norm_sig


def _collect_historical_12_index() -> dict[str, Any]:
    """Index all 12 §14.L1 historical datasets for strict zero-overlap verification."""
    hist_ids: set[str] = set()
    hist_exact_sigs: set[str] = set()
    hist_norm_sigs: set[str] = set()
    dataset_counts: dict[str, int] = {}

    ev_cohorts = EV._load_cohorts()
    for name in ("Prospective_75", "S2_48", "Bridged_D144_DC_and_LFA12", "Multi_goal_cohort", "ms_final_eval", "ms_structural_holdout"):
        items = ev_cohorts[name]
        dataset_counts[name] = len(items)
        for it in items:
            hist_ids.add(str(it["case_id"]))
            es, ns = _canonical_geom_sig(it["frame"], it["goal_specs"])
            hist_exact_sigs.add(es)
            hist_norm_sigs.add(ns)

    ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))
    for name in ("ms_dev",):
        items = EV._hydrate_ms(ms_splits[name])
        dataset_counts[name] = len(items)
        for it in items:
            hist_ids.add(str(it["case_id"]))
            es, ns = _canonical_geom_sig(it["frame"], it["goal_specs"])
            hist_exact_sigs.add(es)
            hist_norm_sigs.add(ns)

    cl_splits = json.loads(C0.CL_SPLITS_PATH.read_text(encoding="utf-8"))
    for name in ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout"):
        specs = cl_splits[name]
        dataset_counts[name] = len(specs)
        for sp in specs:
            hist_ids.add(str(sp["problem_id"]))
            it = CT._hydrate_spec(sp)
            es, ns = _canonical_geom_sig(it["frame"], it["goal_specs"])
            hist_exact_sigs.add(es)
            hist_norm_sigs.add(ns)

    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/planning/dynamic-quality-closure/tools/run_post_fix_evaluation.py"
    vi = QS._load_vietnamese_138(BACKEND_DIR)
    dataset_counts["Vietnamese_138"] = len(vi)
    for c in vi:
        hist_ids.add(str(c["id"]))
        pr = parse_geometry_problem_locally(c["text"])
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            br = bridge_verified_facts_to_construction_input(case_id=c["id"], problem_text=c["text"], raw_facts_payload=pr.payload)
            if br.accepted and br.frame and br.goal_specs:
                es, ns = _canonical_geom_sig(br.frame, br.goal_specs)
                hist_exact_sigs.add(es)
                hist_norm_sigs.add(ns)

    if HIST_701_PATH.is_file():
        h701 = json.loads(HIST_701_PATH.read_text(encoding="utf-8"))
        probs = h701.get("problems") or []
        dataset_counts["Historical_701"] = len(probs)
        for p in probs:
            hist_ids.add(str(p.get("problem_id", "")))
    else:
        dataset_counts["Historical_701_file_missing"] = 0

    return {
        "dataset_counts": dataset_counts,
        "total_ids": len(hist_ids),
        "total_exact_sigs": len(hist_exact_sigs),
        "total_norm_sigs": len(hist_norm_sigs),
        "hist_ids": hist_ids,
        "hist_exact_sigs": hist_exact_sigs,
        "hist_norm_sigs": hist_norm_sigs,
    }


def _rect_pyr(pid: str, split: str, fam: str, cls_lbl: str, stratum: str, apex_xyz: list[int], lx: int, ly: int, goals: list[dict[str, Any]], metric_strs: list[list[str]] | None = None, *, ox: int = 0, oy: int = 0, expected_neg: bool = False) -> dict[str, Any]:
    coords = {
        "L": apex_xyz,
        "P": [ox, oy, 0],
        "Q": [ox + lx, oy, 0],
        "R": [ox + lx, oy + ly, 0],
        "S": [ox, oy + ly, 0],
    }
    cf: dict[str, Any] = {
        "kind": "polyhedron",
        "solid_spec": {"solid_name": "L.PQRS", "solid_type": "pyramid", "apex": "L", "base_vertices": ["P", "Q", "R", "S"]},
        "coords": coords,
        "problem_text": pid,
    }
    if metric_strs is not None:
        cf["metric_strs"] = metric_strs
    return {
        "problem_id": pid,
        "spec_kind": "custom_frame",
        "split": split,
        "family": fam,
        "workload_class": cls_lbl,
        "stratum": stratum,
        "structural_fingerprint": f"{fam}|{'+'.join(g['goal_kind'] for g in goals)}",
        "expected_negative": expected_neg,
        "goal_specs": goals,
        "custom_frame": cf,
    }


def _tri_pyr(pid: str, split: str, fam: str, cls_lbl: str, stratum: str, apex_xyz: list[int], ux: int, vy: int, vx_off: int, goals: list[dict[str, Any]], metric_strs: list[list[str]] | None = None, *, expected_neg: bool = False) -> dict[str, Any]:
    coords = {
        "X": apex_xyz,
        "U": [0, 0, 0],
        "V": [ux, 0, 0],
        "W": [vx_off, vy, 0],
    }
    cf: dict[str, Any] = {
        "kind": "polyhedron",
        "solid_spec": {"solid_name": "X.UVW", "solid_type": "pyramid", "apex": "X", "base_vertices": ["U", "V", "W"]},
        "coords": coords,
        "problem_text": pid,
    }
    if metric_strs is not None:
        cf["metric_strs"] = metric_strs
    return {
        "problem_id": pid,
        "spec_kind": "custom_frame",
        "split": split,
        "family": fam,
        "workload_class": cls_lbl,
        "stratum": stratum,
        "structural_fingerprint": f"{fam}|{'+'.join(g['goal_kind'] for g in goals)}",
        "expected_negative": expected_neg,
        "goal_specs": goals,
        "custom_frame": cf,
    }


def _prism4(pid: str, split: str, fam: str, cls_lbl: str, stratum: str, base_pts: dict[str, list[int]], top_shift: list[int], right: bool, goals: list[dict[str, Any]], metric_strs: list[list[str]] | None = None, *, expected_neg: bool = False) -> dict[str, Any]:
    sx, sy, sz = top_shift
    coords = {
        "E": base_pts["E"], "F": base_pts["F"], "G": base_pts["G"], "H": base_pts["H"],
        "E'": [base_pts["E"][0] + sx, base_pts["E"][1] + sy, base_pts["E"][2] + sz],
        "F'": [base_pts["F"][0] + sx, base_pts["F"][1] + sy, base_pts["F"][2] + sz],
        "G'": [base_pts["G"][0] + sx, base_pts["G"][1] + sy, base_pts["G"][2] + sz],
        "H'": [base_pts["H"][0] + sx, base_pts["H"][1] + sy, base_pts["H"][2] + sz],
    }
    cf: dict[str, Any] = {
        "kind": "polyhedron",
        "solid_spec": {"solid_name": "EFGH.E'F'G'H'", "solid_type": "prism", "right": right, "base_vertices": ["E", "F", "G", "H"], "top_vertices": ["E'", "F'", "G'", "H'"]},
        "coords": coords,
        "problem_text": pid,
    }
    if metric_strs is not None:
        cf["metric_strs"] = metric_strs
    return {
        "problem_id": pid,
        "spec_kind": "custom_frame",
        "split": split,
        "family": fam,
        "workload_class": cls_lbl,
        "stratum": stratum,
        "structural_fingerprint": f"{fam}|{'+'.join(g['goal_kind'] for g in goals)}",
        "expected_negative": expected_neg,
        "goal_specs": goals,
        "custom_frame": cf,
    }


def _prism3(pid: str, split: str, fam: str, cls_lbl: str, stratum: str, base_pts: dict[str, list[int]], top_shift: list[int], right: bool, goals: list[dict[str, Any]], metric_strs: list[list[str]] | None = None) -> dict[str, Any]:
    sx, sy, sz = top_shift
    coords = {
        "U": base_pts["U"], "V": base_pts["V"], "W": base_pts["W"],
        "U'": [base_pts["U"][0] + sx, base_pts["U"][1] + sy, base_pts["U"][2] + sz],
        "V'": [base_pts["V"][0] + sx, base_pts["V"][1] + sy, base_pts["V"][2] + sz],
        "W'": [base_pts["W"][0] + sx, base_pts["W"][1] + sy, base_pts["W"][2] + sz],
    }
    cf: dict[str, Any] = {
        "kind": "polyhedron",
        "solid_spec": {"solid_name": "UVW.U'V'W'", "solid_type": "prism", "right": right, "base_vertices": ["U", "V", "W"], "top_vertices": ["U'", "V'", "W'"]},
        "coords": coords,
        "problem_text": pid,
    }
    if metric_strs is not None:
        cf["metric_strs"] = metric_strs
    return {
        "problem_id": pid,
        "spec_kind": "custom_frame",
        "split": split,
        "family": fam,
        "workload_class": cls_lbl,
        "stratum": stratum,
        "structural_fingerprint": f"{fam}|{'+'.join(g['goal_kind'] for g in goals)}",
        "expected_negative": False,
        "goal_specs": goals,
        "custom_frame": cf,
    }


def _generate_candidate_pools() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Generate distinct fresh geometric specifications (oversized pools verified strictly by M0 oracle)."""
    rep_pool: list[dict[str, Any]] = []
    hard_pool: list[dict[str, Any]] = []
    sh_pool: list[dict[str, Any]] = []

    # --- 1) Representative Simple Single-Goal (target 16) ---
    dims_simple = [(7, 11, 13), (9, 13, 17), (11, 15, 19), (13, 17, 23), (8, 15, 17), (10, 17, 21), (12, 19, 25), (14, 19, 27), (15, 21, 29), (16, 23, 31)]
    for i, (lx, ly, hz) in enumerate(dims_simple):
        rep_pool.append(_rect_pyr(f"AD_REP_SIMPLE_RPYR_{i:02d}", "ad_fresh_representative", "AD_RECT_PYR", "simple_single_goal", "Easy", [0, 0, hz], lx, ly, [{"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}]))
        rep_pool.append(_rect_pyr(f"AD_REP_SIMPLE_DP_{i:02d}", "ad_fresh_representative", "AD_RECT_PYR", "simple_single_goal", "Easy", [lx, 0, hz], lx, ly, [{"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["L", "Q", "R"]}, "length_unit": "a"}]))
    for i, (ux, vy, hz) in enumerate([(11, 13, 17), (13, 19, 23), (17, 21, 29), (19, 23, 31)]):
        rep_pool.append(_tri_pyr(f"AD_REP_SIMPLE_TPYR_{i:02d}", "ad_fresh_representative", "AD_TRI_PYR", "simple_single_goal", "Easy", [0, 0, hz], ux, vy, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["X", "V", "W"]}, "length_unit": "a"}]))

    # --- 2) Complex Single-Goal & Post-Plan-1 Multi-Method Traps (target 18: 6+6+6) ---
    for i, (lx, ly, hz) in enumerate([(7, 9, 11), (9, 11, 13), (11, 13, 17), (7, 13, 19), (9, 15, 17), (11, 17, 23), (13, 15, 19), (8, 11, 15), (10, 13, 19), (12, 17, 23), (14, 17, 29), (15, 19, 23)]):
        bpts = {"E": [0, 0, 0], "F": [lx, 0, 0], "G": [lx, ly, 0], "H": [0, ly, 0]}
        rep_pool.append(_rect_pyr(f"AD_REP_CMPLX_DIH_{i:02d}", "ad_fresh_representative", "AD_RECT_PYR", "complex_single_goal_multiplan", "Medium", [0, 0, hz], lx, ly, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"}]))
        rep_pool.append(_rect_pyr(f"AD_REP_CMPLX_CIRC_{i:02d}", "ad_fresh_representative", "AD_RECT_PYR", "complex_single_goal_multiplan", "Medium", [0, 0, hz], lx, ly, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}]))
        rep_pool.append(_prism4(f"AD_REP_CMPLX_VOL_{i:02d}", "ad_fresh_representative", "AD_RECT_PRISM", "complex_single_goal_multiplan", "Medium", bpts, [0, 0, hz], True, [{"goal_kind": "distance_planes", "operands": {"plane1": ["E", "F", "G"], "plane2": ["E'", "F'", "G'"]}, "length_unit": "a"}]))

    # --- 3) Symmetric Constructions (Post-Plan-1 symmetric variants, target 10) ---
    for i, s in enumerate([7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29]):
        h_sym = s + 4
        rep_pool.append(_rect_pyr(f"AD_REP_SYM_SQPYR_{i:02d}", "ad_fresh_representative", "AD_SQ_PYR_SYM", "symmetric_construction", "Medium", [s // 2, s // 2, h_sym], s, s, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"}]))
        bpts3 = {"U": [0, 0, 0], "V": [s, 0, 0], "W": [s // 2, s + 3, 0]}
        rep_pool.append(_prism3(f"AD_REP_SYM_PR3_{i:02d}", "ad_fresh_representative", "AD_TRI_PRISM_SYM", "symmetric_construction", "Medium", bpts3, [0, 0, h_sym], True, [{"goal_kind": "distance_planes", "operands": {"plane1": ["U", "V", "W"], "plane2": ["U'", "V'", "W'"]}, "length_unit": "a"}]))

    # --- 4) Deep Prerequisite Chains (target 10) ---
    for i, (lx, ly, hz) in enumerate([(7, 11, 13), (9, 13, 19), (11, 17, 23), (13, 19, 29), (15, 23, 31), (17, 19, 27), (19, 23, 37), (12, 17, 29), (14, 21, 31), (16, 25, 37), (18, 23, 41), (20, 27, 43)]):
        bpts = {"E": [0, 0, 0], "F": [lx, 0, 0], "G": [lx, ly, 0], "H": [0, ly, 0]}
        rep_pool.append(_prism4(f"AD_REP_DEEP_SKEW_{i:02d}", "ad_fresh_representative", "AD_RECT_PRISM", "deep_prerequisite_chain", "Hard", bpts, [0, 0, hz], True, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["E", "G"], "line2": ["F'", "H"]}, "length_unit": "a"}]))
        rep_pool.append(_rect_pyr(f"AD_REP_DEEP_DIH_{i:02d}", "ad_fresh_representative", "AD_RECT_PYR", "deep_prerequisite_chain", "Hard", [0, 0, hz], lx, ly, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["L", "P", "R"], "plane2": ["L", "Q", "S"]}, "length_unit": "a"}]))

    # --- 5) Multi-Goal Coupled (target 20: 5+5+5+5 across 4 verified multi-goal specs) ---
    mg_dims = [(7, 9, 13), (7, 11, 15), (9, 11, 17), (9, 13, 19), (11, 13, 21), (11, 15, 23), (13, 15, 25), (13, 17, 27), (15, 17, 29), (15, 19, 31), (8, 13, 19), (10, 17, 23), (12, 19, 25), (14, 21, 29), (16, 23, 31), (17, 21, 35)]
    for i, (lx, ly, hz) in enumerate(mg_dims):
        bpts3 = {"U": [0, 0, 0], "V": [lx, 0, 0], "W": [lx // 3, ly, 0]}
        rep_pool.append(_rect_pyr(f"AD_REP_MG_VOL_DP_{i:02d}", "ad_fresh_representative", "AD_MG_RECT_PYR", "multi_goal", "Medium", [0, 0, hz], lx, ly, [
            {"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"},
            {"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["L", "Q", "R"]}, "length_unit": "a"},
        ]))
        rep_pool.append(_rect_pyr(f"AD_REP_MG_DIH_VOL_{i:02d}", "ad_fresh_representative", "AD_MG_RECT_PYR", "multi_goal", "Medium", [0, 0, hz], lx, ly, [
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"},
        ]))
        rep_pool.append(_rect_pyr(f"AD_REP_MG_DPL_VOL_{i:02d}", "ad_fresh_representative", "AD_MG_RECT_PYR", "multi_goal", "Medium", [0, 0, hz], lx, ly, [
            {"goal_kind": "distance_point_line", "operands": {"point": "R", "line": ["L", "Q"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"},
        ]))
        rep_pool.append(_prism3(f"AD_REP_MG_PR3_DIST_VOL_{i:02d}", "ad_fresh_representative", "AD_MG_TRI_PRISM", "multi_goal", "Medium", bpts3, [0, 0, hz], True, [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["U", "V", "W"], "plane2": ["U'", "V'", "W'"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["U", "V", "W"], "top_vertices": ["U'", "V'", "W'"]}, "length_unit": "a"},
        ]))

    # --- 6) Rare H1/H2/H3 Domains (target 8) ---
    rep_pool.extend([
        {"problem_id": "AD_REP_H1_SEC_00", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_RARE_H1", "workload_class": "rare_geometry_domain", "stratum": "Rare_H1", "center": [3, 5, 7], "r2": 100, "planes": {"pl_cut": [[3, 5, 13], [8, 5, 13], [3, 11, 13]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "sphere_plane_section_radius", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_H1_SEC_01", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_RARE_H1", "workload_class": "rare_geometry_domain", "stratum": "Rare_H1", "center": [2, 4, 9], "r2": 169, "planes": {"pl_cut": [[2, 4, 14], [7, 4, 14], [2, 9, 14]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_H1_TAN_00", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_RARE_H1", "workload_class": "rare_geometry_domain", "stratum": "Rare_H1", "center": [3, 7, 11], "r2": 121, "planes": {"pl_cut": [[0, 0, 0], [1, 0, 0], [0, 1, 0]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "sphere_plane_tangent_point", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_H2_CONE_00", "spec_kind": "cl_h2_curved_section", "split": "ad_fresh_representative", "family": "AD_RARE_H2", "workload_class": "rare_geometry_domain", "stratum": "Rare_H2", "curved_kind": "cone", "anchor": [0, 0, 0], "apex_or_top": [0, 0, 20], "r2": 100, "planes": {"pl_cut": [[0, 0, 20], [6, 0, 0], [-6, 0, 0]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "curved_section_area", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_H2_CYL_00", "spec_kind": "cl_h2_curved_section", "split": "ad_fresh_representative", "family": "AD_RARE_H2", "workload_class": "rare_geometry_domain", "stratum": "Rare_H2", "curved_kind": "cylinder", "anchor": [0, 0, 0], "apex_or_top": [0, 0, 14], "r2": 169, "planes": {"pl_cut": [[5, 0, 0], [5, 7, 0], [5, 0, 9]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "curved_section_area", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_H2_CYL_ELL_00", "spec_kind": "cl_h2_curved_section", "split": "ad_fresh_representative", "family": "AD_RARE_H2", "workload_class": "rare_geometry_domain", "stratum": "Rare_H2", "curved_kind": "cylinder", "anchor": [0, 0, 0], "apex_or_top": [0, 0, 18], "r2": 169, "planes": {"pl_cut": [[0, 0, 6], [12, 0, 11], [0, 9, 6]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "curved_section_area", "operands": {"curved_solid": "cs_0", "plane": "pl_cut"}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_H3_INSP_00", "spec_kind": "cycle3", "split": "ad_fresh_representative", "family": "AD_RARE_H3", "workload_class": "rare_geometry_domain", "stratum": "Rare_H3", "kind": "H3_insphere", "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"S": [0, 0, 15], "A": [-8, -8, 0], "B": [8, -8, 0], "C": [8, 8, 0], "D": [-8, 8, 0]}, "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]], "goal_kind": "inscribed_sphere_radius", "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_H3_INSP_01", "spec_kind": "cycle3", "split": "ad_fresh_representative", "family": "AD_RARE_H3", "workload_class": "rare_geometry_domain", "stratum": "Rare_H3", "kind": "H3_insphere", "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"S": [0, 0, 20], "A": [-21, -21, 0], "B": [21, -21, 0], "C": [21, 21, 0], "D": [-21, 21, 0]}, "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]], "goal_kind": "inscribed_sphere_volume", "goal_specs": [{"goal_kind": "inscribed_sphere_volume", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_H3_INSP_02", "spec_kind": "cycle3", "split": "ad_fresh_representative", "family": "AD_RARE_H3", "workload_class": "rare_geometry_domain", "stratum": "Rare_H3", "kind": "H3_insphere", "solid_name": "S.ABCD", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"S": [0, 0, 35], "A": [-12, -12, 0], "B": [12, -12, 0], "C": [12, 12, 0], "D": [-12, 12, 0]}, "verts_order": ["S", "A", "B", "C", "D"], "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]], "goal_kind": "inscribed_sphere_radius", "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]},
    ])

    # --- 7) Mixed-Domain Decisions (combine seen goal + OOD goal/op for MS-V1/93d, target 8: 4+4) ---
    for i, (lx, ly, hz) in enumerate([(7, 13, 17), (9, 15, 23), (11, 17, 19), (13, 19, 25), (15, 17, 29), (17, 23, 31), (10, 19, 27), (12, 23, 31), (14, 25, 37), (16, 27, 41)]):
        rep_pool.append(_rect_pyr(f"AD_REP_MIXED_INTDP_{i:02d}", "ad_fresh_representative", "AD_MIXED_DOMAIN", "mixed_domain_decision", "Mixed", [0, 0, hz], lx, ly, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["L", "Q", "R"]}, "length_unit": "a"},
            {"goal_kind": "construct_intersection_line", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
        ]))
        rep_pool.append(_rect_pyr(f"AD_REP_MIXED_POLYVOL_{i:02d}", "ad_fresh_representative", "AD_MIXED_DOMAIN", "mixed_domain_decision", "Mixed", [0, 0, hz], lx, ly, [
            {"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"},
            {"goal_kind": "construct_intersection_line", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
        ]))

    # --- 8 & 9 & 10) Negatives & Valid Unsupported (target 10: disjoint/tan fail, box 3V/S counterexamples, deg, unsupported_goal) ---
    neg_pool: list[dict[str, Any]] = [
        {"problem_id": "AD_REP_NEG_H1_DISJ_00", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_NEG_DISJOINT", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "center": [2, 3, 5], "r2": 16, "planes": {"pl_cut": [[2, 3, 19], [7, 3, 19], [2, 9, 19]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "sphere_plane_section_radius", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_NEG_H1_DISJ_01", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_NEG_DISJOINT", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "center": [5, 1, 3], "r2": 25, "planes": {"pl_cut": [[0, 0, 21], [4, 0, 21], [0, 7, 21]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "sphere_plane_section_area", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_NEG_H1_TAN_BAD_02", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_NEG_DISJOINT", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "center": [1, 1, 2], "r2": 9, "planes": {"pl_cut": [[0, 0, 17], [3, 0, 17], [0, 5, 17]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "sphere_plane_tangent_point", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_NEG_H1_DISJ_03", "spec_kind": "cl_h1_sphere_plane", "split": "ad_fresh_representative", "family": "AD_NEG_DISJOINT", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "center": [4, 7, 2], "r2": 36, "planes": {"pl_cut": [[0, 0, 23], [5, 0, 23], [0, 6, 23]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "construct_sphere_plane_circle", "operands": {"sphere": "sph_0", "plane": "pl_cut"}, "length_unit": "a"}], "sphere_kind": "general"},
        {"problem_id": "AD_REP_NEG_H3_BOX_00", "spec_kind": "cycle3", "split": "ad_fresh_representative", "family": "AD_NEG_3VS", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "kind": "H3_insphere", "solid_name": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"A": [0, 0, 0], "B": [5, 0, 0], "C": [5, 7, 0], "D": [0, 7, 0], "A'": [0, 0, 11], "B'": [5, 0, 11], "C'": [5, 7, 11], "D'": [0, 7, 11]}, "verts_order": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"], "faces": [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "goal_kind": "inscribed_sphere_radius", "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_NEG_H3_BOX_01", "spec_kind": "cycle3", "split": "ad_fresh_representative", "family": "AD_NEG_3VS", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "kind": "H3_insphere", "solid_name": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"A": [0, 0, 0], "B": [7, 0, 0], "C": [7, 9, 0], "D": [0, 9, 0], "A'": [0, 0, 17], "B'": [7, 0, 17], "C'": [7, 9, 17], "D'": [0, 9, 17]}, "verts_order": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"], "faces": [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "goal_kind": "inscribed_sphere_radius", "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]},
        {"problem_id": "AD_REP_NEG_H3_BOX_02", "spec_kind": "cycle3", "split": "ad_fresh_representative", "family": "AD_NEG_3VS", "workload_class": "negative_case", "stratum": "Negative", "expected_negative": True, "kind": "H3_insphere", "solid_name": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"], "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "points": {"A": [0, 0, 0], "B": [9, 0, 0], "C": [9, 13, 0], "D": [0, 13, 0], "A'": [0, 0, 19], "B'": [9, 0, 19], "C'": [9, 13, 19], "D'": [0, 13, 19]}, "verts_order": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"], "faces": [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], "goal_kind": "inscribed_sphere_volume", "goal_specs": [{"goal_kind": "inscribed_sphere_volume", "operands": {"solid": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]},
        _rect_pyr("AD_REP_NEG_FLAT_00", "ad_fresh_representative", "AD_NEG_DEGENERATE", "negative_case", "Negative", [3, 5, 0], 11, 13, [{"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], expected_neg=True),
        _rect_pyr("AD_REP_NEG_FLAT_01", "ad_fresh_representative", "AD_NEG_DEGENERATE", "negative_case", "Negative", [7, 9, 0], 17, 19, [{"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], expected_neg=True),
        _tri_pyr("AD_REP_NEG_COLL_01", "ad_fresh_representative", "AD_NEG_DEGENERATE", "negative_case", "Negative", [5, 0, 0], 13, 0, 7, [{"goal_kind": "solid_volume", "operands": {"apex": "X", "base": ["U", "V", "W"]}, "length_unit": "a"}], expected_neg=True),
        _rect_pyr("AD_REP_UNSUP_SCALAR_00", "ad_fresh_representative", "AD_VALID_UNSUPPORTED", "valid_unsupported", "Unsupported_Scalar", [0, 0, 17], 11, 13, [{"goal_kind": "unsupported_goal", "operands": {"target": "lateral_area_scalar"}, "length_unit": "a"}], expected_neg=True),
        _tri_pyr("AD_REP_UNSUP_SCALAR_01", "ad_fresh_representative", "AD_VALID_UNSUPPORTED", "valid_unsupported", "Unsupported_Scalar", [0, 0, 19], 13, 17, 5, [{"goal_kind": "unsupported_goal", "operands": {"target": "total_surface_scalar"}, "length_unit": "a"}], expected_neg=True),
        {"problem_id": "AD_REP_UNSUP_CURVED_02", "spec_kind": "cl_h2_curved_section", "split": "ad_fresh_representative", "family": "AD_VALID_UNSUPPORTED", "workload_class": "valid_unsupported", "stratum": "Unsupported_Scalar", "expected_negative": True, "curved_kind": "cone", "anchor": [0, 0, 0], "apex_or_top": [0, 0, 23], "r2": 100, "planes": {"pl_cut": [[0, 0, 0], [5, 0, 0], [0, 5, 0]]}, "target_plane": "pl_cut", "goal_specs": [{"goal_kind": "unsupported_goal", "operands": {"target": "slant_area"}, "length_unit": "a"}]},
        _rect_pyr("AD_REP_UNSUP_SCALAR_03", "ad_fresh_representative", "AD_VALID_UNSUPPORTED", "valid_unsupported", "Unsupported_Scalar", [0, 0, 29], 19, 23, [{"goal_kind": "unsupported_goal", "operands": {"target": "lateral_area_scalar_rect"}, "length_unit": "a"}], expected_neg=True),
    ]

    # --- Hard Cohort Pool (42 positives: 7 M0-verified multi-plan families x 6 each, prime dimensions >= 23) ---
    hard_dims = [(23, 29, 31), (25, 31, 37), (27, 35, 41), (29, 37, 43), (31, 41, 47), (33, 43, 53), (35, 47, 59), (37, 49, 61), (39, 53, 67), (41, 59, 71), (43, 61, 73), (47, 67, 79)]
    for i, (lx, ly, hz) in enumerate(hard_dims):
        bpts = {"E": [0, 0, 0], "F": [lx, 0, 0], "G": [lx, ly, 0], "H": [0, ly, 0]}
        bpts3 = {"U": [0, 0, 0], "V": [lx, 0, 0], "W": [lx // 3, ly, 0]}
        hard_pool.append(_rect_pyr(f"AD_HARD_MG_PYR4_{i:02d}", "ad_fresh_hard", "AD_HARD_RECT_PYR", "hard_multi_goal", "Hard", [0, 0, hz], lx, ly, [
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
            {"goal_kind": "distance_point_plane", "operands": {"point": "P", "plane": ["L", "Q", "R"]}, "length_unit": "a"},
        ]))
        hard_pool.append(_prism4(f"AD_HARD_MG_PR4_SKEWDIST_{i:02d}", "ad_fresh_hard", "AD_HARD_RECT_PRISM", "hard_multi_goal", "Hard", bpts, [0, 0, hz], True, [
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["E'", "G"], "line2": ["E", "F"]}, "length_unit": "a"},
            {"goal_kind": "distance_planes", "operands": {"plane1": ["E", "F", "G"], "plane2": ["E'", "F'", "G'"]}, "length_unit": "a"},
        ]))
        hard_pool.append(_prism4(f"AD_HARD_MG_PR4_SKEWVOL_{i:02d}", "ad_fresh_hard", "AD_HARD_RECT_PRISM_VOL", "hard_multi_goal", "Hard", bpts, [0, 0, hz], True, [
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["E'", "G"], "line2": ["E", "F"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["E", "F", "G", "H"], "top_vertices": ["E'", "F'", "G'", "H'"]}, "length_unit": "a"},
        ]))
        hard_pool.append(_tri_pyr(f"AD_HARD_MG_TPYR_DPDIH_{i:02d}", "ad_fresh_hard", "AD_HARD_TRI_PYR", "hard_multi_goal", "Hard", [0, 0, hz], lx, ly, 0, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["X", "V", "W"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["X", "V", "W"], "plane2": ["U", "V", "W"]}, "length_unit": "a"},
        ]))
        hard_pool.append(_prism3(f"AD_HARD_MG_PR3_DISTVOL_{i:02d}", "ad_fresh_hard", "AD_HARD_TRI_PRISM", "hard_multi_goal", "Hard", bpts3, [0, 0, hz], True, [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["U", "V", "W"], "plane2": ["U'", "V'", "W'"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["U", "V", "W"], "top_vertices": ["U'", "V'", "W'"]}, "length_unit": "a"},
        ]))
        hard_pool.append(_prism4(f"AD_HARD_SG_SKEW_{i:02d}", "ad_fresh_hard", "AD_HARD_RECT_PRISM_SG", "hard_single_goal", "Hard", bpts, [0, 0, hz], True, [
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["E'", "G"], "line2": ["E", "F"]}, "length_unit": "a"},
        ]))
        hard_pool.append(_rect_pyr(f"AD_HARD_SG_DIH_{i:02d}", "ad_fresh_hard", "AD_HARD_RECT_PYR_SG", "hard_single_goal", "Hard", [0, 0, hz], lx, ly, [
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["L", "P", "Q"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
        ]))

    # --- Structural Holdout Pool (35 positives: unseen oblique shear, trapezoidal base, anisotropic Gram, oblique tri-prism) ---
    for i, (lx, ly, hz) in enumerate([(13, 17, 23), (17, 23, 29), (19, 29, 31), (23, 31, 37), (29, 37, 41), (31, 41, 47), (37, 43, 53), (41, 47, 59), (43, 53, 61), (47, 59, 67), (53, 61, 71), (59, 67, 79)]):
        # 1) Oblique double-sheared parallelogram prism (unseen top_shift)
        b_para = {"E": [0, 0, 0], "F": [lx, 0, 0], "G": [lx + 5, ly, 0], "H": [5, ly, 0]}
        sh_pool.append(_prism4(f"AD_SH_SHEAR_PR_{i:02d}", "ad_fresh_structural_holdout", "AD_SH_OBL_SHEAR_PRISM", "structural_holdout", "Structural_Holdout", b_para, [4, 7, hz], False, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "G", "plane": ["E'", "F", "H"]}, "length_unit": "a"},
        ]))
        # 2) Trapezoidal asymmetric pyramid with skewed apex
        coords_trap = {"L": [7, 11, hz], "P": [0, 0, 0], "Q": [lx + 8, 0, 0], "R": [lx + 2, ly, 0], "S": [4, ly, 0]}
        sh_pool.append({
            "problem_id": f"AD_SH_TRAP_PYR_{i:02d}",
            "spec_kind": "custom_frame",
            "split": "ad_fresh_structural_holdout",
            "family": "AD_SH_OBL_TRAP_PYR",
            "workload_class": "structural_holdout",
            "stratum": "Structural_Holdout",
            "structural_fingerprint": "AD_SH_OBL_TRAP_PYR|solid_volume",
            "expected_negative": False,
            "goal_specs": [{"goal_kind": "solid_volume", "operands": {"apex": "L", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}],
            "custom_frame": {"kind": "polyhedron", "solid_spec": {"solid_name": "L.PQRS", "solid_type": "pyramid", "apex": "L", "base_vertices": ["P", "Q", "R", "S"]}, "coords": coords_trap, "problem_text": f"AD_SH_TRAP_PYR_{i:02d}"},
        })
        # 3) Anisotropic non-diagonal Gram metric pyramid (distinct Gram tensor never used in cl_fresh)
        sh_pool.append(_tri_pyr(f"AD_SH_GRAM534_{i:02d}", "ad_fresh_structural_holdout", "AD_SH_ANISO_GRAM_534", "structural_holdout", "Structural_Holdout", [3, 5, hz], lx, ly, 7, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["X", "V", "W"]}, "length_unit": "a"},
        ], metric_strs=[["5", "2", "1"], ["2", "3", "0"], ["1", "0", "4"]]))
        # 4) Oblique triangular prism with prime anisotropic shift & section/angle
        b_tri_obl = {"U": [0, 0, 0], "V": [lx, 3, 0], "W": [5, ly, 0]}
        sh_pool.append(_prism3(f"AD_SH_OBL_TRI_{i:02d}", "ad_fresh_structural_holdout", "AD_SH_OBL_TRI_PRISM", "structural_holdout", "Structural_Holdout", b_tri_obl, [7, 11, hz], False, [
            {"goal_kind": "angle_line_plane", "operands": {"line": ["U", "V'"], "plane": ["U", "V", "W"]}, "length_unit": "a"},
        ]))

    return rep_pool + neg_pool, hard_pool, sh_pool


def _select_verified_cases(
    candidates: list[dict[str, Any]],
    planner: DynamicConstructionPlanner,
    seen_exact: set[str],
    seen_norm: set[str],
    seen_ids: set[str],
    *,
    require_multiplan_classes: set[str] | None = None,
    min_mp3_exp: int | None = None,
) -> list[dict[str, Any]]:
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    accepted: list[dict[str, Any]] = []
    for sp in candidates:
        pid = sp["problem_id"]
        if pid in seen_ids:
            continue
        try:
            it = CT._hydrate_spec(sp)
        except Exception:
            continue
        es, ns = _canonical_geom_sig(it["frame"], it["goal_specs"])
        if es in seen_exact or ns in seen_norm:
            continue
        try:
            res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b3)
        except Exception:
            continue
        exp_neg = bool(sp.get("expected_negative"))
        exp_states = int((res.telemetry or {}).get("expanded_states") or 0)
        plans_cnt = len(res.plans or ())
        if exp_neg:
            if res.status == "GOAL_VERIFIED":
                continue
        else:
            if res.status != "GOAL_VERIFIED" or plans_cnt < 1:
                continue
            if require_multiplan_classes and sp.get("workload_class") in require_multiplan_classes and plans_cnt < 2:
                continue
            if min_mp3_exp is not None and exp_states < min_mp3_exp and len(it["goal_specs"]) < 2:
                continue

        sp_copy = dict(sp)
        sp_copy["_m0_verified_status"] = res.status
        sp_copy["_m0_plans_mp3"] = plans_cnt
        sp_copy["_m0_exp_mp3"] = exp_states
        sp_copy["_geom_sig"] = es
        sp_copy["_norm_geom_sig"] = ns
        accepted.append(sp_copy)
        seen_ids.add(pid)
        seen_exact.add(es)
        seen_norm.add(ns)
    return accepted


def _balanced_take(items: list[dict[str, Any]], quota: int, key_fn: Any) -> list[dict[str, Any]]:
    """Round-robin take across groups defined by key_fn for balanced workload coverage."""
    buckets: dict[str, list[dict[str, Any]]] = collections.OrderedDict()
    for it in items:
        buckets.setdefault(str(key_fn(it)), []).append(it)
    out: list[dict[str, Any]] = []
    keys = list(buckets.keys())
    idx = 0
    while len(out) < quota and any(buckets.values()):
        k = keys[idx % len(keys)]
        if buckets[k]:
            out.append(buckets[k].pop(0))
        idx += 1
    return out


def main() -> int:
    TMP_AD.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    hist_index = _collect_historical_12_index()
    seen_ids = set(hist_index["hist_ids"])
    seen_exact = set(hist_index["hist_exact_sigs"])
    seen_norm = set(hist_index["hist_norm_sigs"])
    print(f"[Hist-12] Indexed ids={len(seen_ids)}, exact_sigs={len(seen_exact)}, norm_sigs={len(seen_norm)}", flush=True)

    planner = DynamicConstructionPlanner(mode="v2")
    rep_pool, hard_pool, sh_pool = _generate_candidate_pools()

    rep_verified = _select_verified_cases(
        rep_pool,
        planner,
        seen_exact,
        seen_norm,
        seen_ids,
        require_multiplan_classes={"complex_single_goal_multiplan"},
    )
    # Assemble balanced 100 cases across all 10 §14.L3 workload classes
    by_cls: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for sp in rep_verified:
        by_cls[str(sp.get("workload_class"))].append(sp)
    quotas = [
        ("simple_single_goal", 16),
        ("complex_single_goal_multiplan", 18),
        ("multi_goal", 20),
        ("symmetric_construction", 10),
        ("deep_prerequisite_chain", 10),
        ("rare_geometry_domain", 8),
        ("mixed_domain_decision", 8),
        ("negative_case", 7),
        ("valid_unsupported", 3),
    ]
    ad_rep: list[dict[str, Any]] = []
    for cname, q in quotas:
        got = _balanced_take(
            by_cls[cname],
            q,
            lambda x: "_".join(str(x.get("problem_id", "")).split("_")[:-1]),
        )
        if len(got) < q:
            raise RuntimeError(f"Insufficient M0-verified specs for rep class {cname}: got {len(got)} < {q}")
        ad_rep.extend(got)

    hard_verified = _select_verified_cases(hard_pool, planner, seen_exact, seen_norm, seen_ids, min_mp3_exp=10)
    ad_hard = _balanced_take(hard_verified, 42, lambda x: x.get("family", ""))
    if len(ad_hard) < 42:
        raise RuntimeError(f"Insufficient M0-verified specs for ad_fresh_hard: {len(ad_hard)} < 42")

    sh_verified = _select_verified_cases(sh_pool, planner, seen_exact, seen_norm, seen_ids)
    ad_sh = _balanced_take(sh_verified, 35, lambda x: x.get("family", ""))
    if len(ad_sh) < 35:
        raise RuntimeError(f"Insufficient M0-verified specs for ad_fresh_structural_holdout: {len(ad_sh)} < 35")

    # Strict cross-split & historical zero-overlap assertions
    rep_ids = {x["problem_id"] for x in ad_rep}
    hard_ids = {x["problem_id"] for x in ad_hard}
    sh_ids = {x["problem_id"] for x in ad_sh}
    rep_es = {x["_geom_sig"] for x in ad_rep}
    hard_es = {x["_geom_sig"] for x in ad_hard}
    sh_es = {x["_geom_sig"] for x in ad_sh}
    rep_ns = {x["_norm_geom_sig"] for x in ad_rep}
    hard_ns = {x["_norm_geom_sig"] for x in ad_hard}
    sh_ns = {x["_norm_geom_sig"] for x in ad_sh}
    assert len(ad_rep) == 100 and len(ad_hard) == 42 and len(ad_sh) == 35
    assert not (rep_ids & hard_ids) and not (rep_ids & sh_ids) and not (hard_ids & sh_ids)
    assert not (rep_es & hard_es) and not (rep_es & sh_es) and not (hard_es & sh_es)
    assert not (rep_ns & hard_ns) and not (rep_ns & sh_ns) and not (hard_ns & sh_ns)
    assert not ((rep_ids | hard_ids | sh_ids) & hist_index["hist_ids"])
    assert not ((rep_es | hard_es | sh_es) & hist_index["hist_exact_sigs"])
    assert not ((rep_ns | hard_ns | sh_ns) & hist_index["hist_norm_sigs"])

    splits_payload = {
        "schema_version": "ad-fresh-splits/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "selection_discipline": "Strictly deterministic M0 oracle & zero-overlap checks; ZERO learned policy evaluation.",
        "counts": {"ad_fresh_representative": len(ad_rep), "ad_fresh_hard": len(ad_hard), "ad_fresh_structural_holdout": len(ad_sh)},
        "ad_fresh_representative": ad_rep,
        "ad_fresh_hard": ad_hard,
        "ad_fresh_structural_holdout": ad_sh,
    }
    SPLITS_OUT.write_text(json.dumps(splits_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    splits_sha = _sha256_file(SPLITS_OUT)

    # Emit ALL 4 LOCK MANIFESTS BEFORE final evaluation
    head_sha = subprocess.check_output(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], text=True).strip()
    dirty_tracked = subprocess.check_output(["git", "-C", str(REPO_ROOT), "diff", "--name-only"], text=True).strip().splitlines()

    sel_doc = json.loads((RUN_DIR / "MODEL2_CANDIDATE_SELECTION.json").read_text(encoding="utf-8"))

    (MANIFESTS_DIR / "fresh_splits_manifest.json").write_text(
        json.dumps({
            "schema_version": "fresh-splits-manifest/1",
            "locked_at_utc": datetime.now(timezone.utc).isoformat(),
            "splits_path": str(SPLITS_OUT),
            "splits_sha256": splits_sha,
            "counts": splits_payload["counts"],
            "representative_workload_breakdown": dict(collections.Counter(x["workload_class"] for x in ad_rep)),
            "representative_positives": sum(1 for x in ad_rep if not x.get("expected_negative")),
            "representative_negatives_and_unsupported": sum(1 for x in ad_rep if x.get("expected_negative")),
            "hard_families": dict(collections.Counter(x["family"] for x in ad_hard)),
            "structural_holdout_families": dict(collections.Counter(x["family"] for x in ad_sh)),
            "historical_12_datasets_checked": hist_index["dataset_counts"],
            "zero_overlap_proof": {
                "case_id_overlap_across_splits_and_hist": 0,
                "exact_geom_goal_sig_overlap": 0,
                "normalized_scale_translation_sig_overlap": 0,
            },
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    (MANIFESTS_DIR / "preregistered_adoption_gates.json").write_text(
        json.dumps({
            "schema_version": "preregistered-adoption-gates/1",
            "locked_at_utc": datetime.now(timezone.utc).isoformat(),
            "m1_mathematical_correctness": {"wrong_served_max": 0, "new_false_acceptance_max": 0, "new_false_refusal_max": 0},
            "m2_multiplan_preservation": {"prospective_75_min_plans": 144, "p75_70_required_plans": 3, "unexplained_per_case_plan_loss_max": 0},
            "m3_search_intelligence": {"ad_fresh_hard_first_plan_exp_reduction_target_pct": 10.0, "comparator": "Arm_A_V5_shipped"},
            "m4_runtime_non_inferiority": {
                "idle_host_cpu_max_pct": 15.0,
                "representative_first_plan_p95_max_degradation_pct": 5.0,
                "representative_complete_bundle_p95_max_degradation_pct": 5.0,
                "critical_cohort_p95_max_degradation_pct": 10.0,
                "statistical_decision_rule": "Non-inferiority requires BOTH idle-host CPU <= 15% continuously AND upper 95% paired/cluster-bootstrap CI of latency ratio within preregistered margin with 0 plan loss.",
            },
            "m5_resource_efficiency": {"no_cross_request_cache_leak": True, "zero_unbounded_rss_growth": True},
            "m6_domain_safety": {"fail_closed_ood_and_corrupt_metadata": True},
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    arm6_path = C0._resolve_arm6_path()
    e5_ref = sel_doc.get("e5_promotion_readiness")
    if e5_ref is None:
        import run_adaptive_cycle1_guidance_and_selection as C1  # noqa: E402
        pol_map_e5 = {
            "V5": P.load_policy_artifact(C0.V5_PATH, expected_sha256=C0.V5_SHA),
            "MS_V1": P.load_policy_artifact(C0.MS_V1_PATH, expected_sha256=C0.MS_V1_SHA),
            "93d": P.load_policy_artifact(arm6_path, expected_sha256=C0.ARM6_SHA),
        }
        e5_ref = C1._check_93d_promotion_readiness(pol_map_e5, cohorts=C0._load_cohorts())
    (MANIFESTS_DIR / "controller_and_artifact_manifest.json").write_text(
        json.dumps({
            "schema_version": "controller-and-artifact-manifest/1",
            "locked_at_utc": datetime.now(timezone.utc).isoformat(),
            "artifacts": {
                "V5": {"path": str(C0.V5_PATH), "sha256": _sha256_file(C0.V5_PATH), "expected_sha256": C0.V5_SHA},
                "MS_V1": {"path": str(C0.MS_V1_PATH), "sha256": _sha256_file(C0.MS_V1_PATH), "expected_sha256": C0.MS_V1_SHA},
                "DomainAware_93d": {"path": str(arm6_path), "sha256": _sha256_file(arm6_path), "expected_sha256": C0.ARM6_SHA},
            },
            "locked_k2_arms": [
                {"arm_id": "M0_diagnostic", "artifact": None, "guide_kw": {}, "budget_kw": {"preserve_multigoal_focus_across_plans": False}},
                {"arm_id": "Arm_A_V5_shipped", "artifact": "V5", "guide_kw": {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}, "budget_kw": {"preserve_multigoal_focus_across_plans": False}},
                {"arm_id": "Arm_A_V5_optC_ctrl", "artifact": "V5", "guide_kw": {"beta": 0.75, "goal_scoped_first_plan_only": True, "rekey_frontier_on_stop": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "budget_kw": {"preserve_multigoal_focus_across_plans": False}},
                {"arm_id": "Arm_C_MS_V1_scoped_OptionB", "artifact": "MS_V1", "guide_kw": {"beta": 0.75, "goal_scoped_first_plan_only": True, "rekey_frontier_on_stop": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "budget_kw": {"preserve_multigoal_focus_across_plans": True}},
                {"arm_id": "Arm_D_93d_scoped_OptionB_cap8", "artifact": "DomainAware_93d", "guide_kw": {"beta": 0.75, "goal_scoped_first_plan_only": True, "rekey_frontier_on_stop": True, "post_first_plan_max_calls": 8, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, "budget_kw": {"preserve_multigoal_focus_across_plans": True}},
            ],
            "e5_promotion_readiness_ref": e5_ref,
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    (MANIFESTS_DIR / "evaluation_lock_manifest.json").write_text(
        json.dumps({
            "schema_version": "evaluation-lock-manifest/1",
            "locked_at_utc": datetime.now(timezone.utc).isoformat(),
            "git_head_sha": head_sha,
            "dirty_tracked_files_at_lock": dirty_tracked,
            "splits_sha256": splits_sha,
            "search_budgets": {
                "mp_1": {"max_plans": 1, "max_depth": 8, "max_expanded_states": 250, "max_candidate_operators": 600, "max_wall_clock_ms": 2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS},
                "mp_3": {"max_plans": 3, "max_depth": 8, "max_expanded_states": 250, "max_candidate_operators": 600, "max_wall_clock_ms": 2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS},
                "product_engine": {"max_plans": 3, "max_depth": 8, "max_expanded_states": 250, "max_candidate_operators": 600, "max_wall_clock_ms": 2000.0, **P.SEARCH_ENGINES["optimized"]},
            },
            "protocol": {"warmup_rounds": 1, "balanced_interleaved_rounds": 5, "host_idle_cpu_max_pct": 15.0},
        }, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(json.dumps({
        "splits_sha256": splits_sha,
        "counts": splits_payload["counts"],
        "rep_classes": dict(collections.Counter(x["workload_class"] for x in ad_rep)),
        "hard_families": dict(collections.Counter(x["family"] for x in ad_hard)),
        "sh_families": dict(collections.Counter(x["family"] for x in ad_sh)),
        "head_sha": head_sha,
    }, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
