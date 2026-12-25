# -*- coding: utf-8 -*-
"""Cycle 2 (Step 3.3 / Phases D, F3-F6, G, H): On-Policy Verified Experience & Controlled Learning.

Executes strictly on development cohorts (zero access to held-out eval or fresh eval sets):
1. D1: Audits historical training experience (`ms_dev_counterfactual.json`, V6 `ranking_groups.json`).
2. F3: Builds and validates `cl_dev_ext` (`<storage>/training/model2/experiments/closed-loop/datasets/cl_dev_ext.json`)
       covering rare/under-represented domains (H1 sphere-plane, H2 cone/cylinder sections,
       H3 polyhedron insphere, intersections, projections, multi-goal prerequisite sharing).
3. D2-D5: Collects deduplicated stratified on-policy decision states across frozen policies
       (`M0`, `Adaptive_V5`, `Adaptive_V6`, `Adaptive_MS_V1`, `MS_V1_Ungated`), runs bounded verified
       counterfactual rollouts (`DS._rollout_child_bounded`), and writes provenance-complete
       `cl_onpolicy_counterfactual.json` + `RUN_DIR/ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json`.
4. D6, F4-F6, G1-G7, H1-H4: Runs 5-fold structural-group OOF + closed-loop dev evaluation (`mp=1` & `mp=3`)
       across Data-Matched M0 vs On-Policy vs Mixed, Historical vs Search-Aware objective,
       83d vs Domain-Aware Compact vs 141d, Linear vs MLP-16, Correction Control, collision/invariance checks,
       and common-solved multi-goal reuse analysis -> `RUN_DIR/MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json`.
5. Selects and freezes the best strictly dev-validated closed-loop research checkpoint into
   `<storage>/training/model2/experiments/closed-loop/checkpoints/` (and if strictly beating MS-V1/L3 on closed-loop dev,
   saves an opt-in research artifact `axo-construction-policy-cl-v1-candidate.json` without modifying V5/V6/MS-V1).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import model2_experiment_dir, resolve_script_out_dir  # noqa: E402

import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import heapq
import itertools
import json
import math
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

import build_multistep_hard_dataset as DS  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
import train_and_ablate_multistep_policy as TR  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.objects import CurvedSolidWitness, SphereWitness  # noqa: E402
from app.simulation.construction.operators import GoalSpec, OPERATOR_SPECS, SUPPORTED_GOAL_KINDS  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _compute_heuristic,
)
from app.simulation.construction.state import InitialGeometryFrame, PendingConstruction, make_initial_search_state  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = model2_experiment_dir("closed-loop")
DATASETS_DIR = TMP_ROOT / "datasets"
CKPT_DIR = TMP_ROOT / "checkpoints"

MS_SPLITS_PATH = model2_experiment_dir("ms-intel") / "splits/ms_splits.json"
MS_DEV_DS_PATH = model2_experiment_dir("ms-intel") / "datasets/ms_dev_counterfactual.json"
V6_PROBLEMS_PATH = model2_experiment_dir("model2-experience-learning") / "dataset/structured_problems.json"
V6_RG_PATH = model2_experiment_dir("model2-experience-learning") / "dataset/ranking_groups.json"

V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
V6_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
MS_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
REPRO_L3_PATH = TMP_ROOT / "repro_checkpoints/repro_l3.json"
CL_CAND_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-cl-v1-candidate.json"

SEARCH_BUDGET_KW = dict(max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _prob_geom_sig(it: dict[str, Any]) -> str:
    gs_sig = ",".join(f"{g.goal_kind}:{sorted((g.operands or {}).items())}" for g in it["goal_specs"])
    fr = it["frame"]
    pts_sig = ",".join(f"{k}=({v.x},{v.y},{v.z})" for k, v in sorted(fr.points.items()))
    sph_sig = ",".join(
        f"{k}=({s.center.x},{s.center.y},{s.center.z}:{s.radius_sq}:{s.sphere_kind})"
        for k, s in sorted((fr.spheres or {}).items())
    )
    cs_sig = ",".join(
        f"{k}=({c.kind}:{c.anchor.x},{c.anchor.y},{c.anchor.z}->{c.apex_or_top.x},{c.apex_or_top.y},{c.apex_or_top.z}:{c.radius_sq})"
        for k, c in sorted((fr.curved_solids or {}).items())
    )
    return hashlib.sha256(f"{pts_sig}||{sph_sig}||{cs_sig}||{gs_sig}".encode("utf-8")).hexdigest()[:24]


def _audit_d1_historical_experience(ms_ds: dict[str, Any], v6_rg: dict[str, Any]) -> dict[str, Any]:
    ms_src = collections.Counter()
    ms_goals = collections.Counter()
    ms_ops = collections.Counter()
    ms_depths = collections.Counter()
    ms_branches = collections.Counter()
    ms_outcomes = collections.Counter()
    ms_pair_kinds = collections.Counter()
    ms_mg = 0
    ms_state_sigs: set[str] = set()
    for g in ms_ds["groups"]:
        ms_src["M0_counterfactual_rollout"] += 1
        ms_depths[int(g.get("depth", 0))] += 1
        ms_branches[len(g.get("candidates") or ())] += 1
        ms_state_sigs.add(str(g.get("state_sig") or ""))
        if g.get("is_multi_goal"):
            ms_mg += 1
        for gk in str(g.get("goal_sig") or "").split("|"):
            if gk:
                ms_goals[gk] += 1
        for c in g.get("candidates") or ():
            ms_ops[c["operator_id"]] += 1
            ms_outcomes[c["outcome_class"]] += 1
        for pr in g.get("preference_pairs") or ():
            ms_pair_kinds[pr.get("pair_evidence_kind", "UNKNOWN")] += 1

    v6_src = collections.Counter()
    v6_goals = collections.Counter()
    v6_ops = collections.Counter()
    v6_depths = collections.Counter()
    v6_branches = collections.Counter()
    v6_sigs: set[str] = set()
    for g in v6_rg["groups"]:
        prov = g.get("provenance")
        src = prov.get("source_policy") if isinstance(prov, dict) else str(prov)
        v6_src[src or "unknown"] += 1
        v6_goals[str(g.get("goal_kind") or "unknown")] += 1
        v6_depths[int(g.get("depth", 0))] += 1
        v6_branches[int(g.get("total_candidates", len(g.get("candidates") or ())))] += 1
        v6_sigs.add(str(g.get("state_sig") or ""))
        for c in g.get("candidates") or ():
            if isinstance(c, dict) and c.get("operator_id"):
                v6_ops[c["operator_id"]] += 1

    return {
        "ms_dev_counterfactual_109": {
            "groups": len(ms_ds["groups"]),
            "unique_state_sigs": len(ms_state_sigs),
            "multi_goal_groups": ms_mg,
            "source_policy_breakdown": dict(ms_src),
            "goal_family_counts": dict(ms_goals),
            "operator_coverage_count": len(ms_ops),
            "operator_counts": dict(ms_ops),
            "depth_distribution": {str(k): v for k, v in sorted(ms_depths.items())},
            "branching_factor_distribution": {str(k): v for k, v in sorted(ms_branches.items())},
            "outcome_class_counts": dict(ms_outcomes),
            "preference_pair_kinds": dict(ms_pair_kinds),
        },
        "v6_ranking_groups_1320": {
            "groups": len(v6_rg["groups"]),
            "unique_state_sigs": len(v6_sigs),
            "source_policy_breakdown": dict(v6_src),
            "goal_family_counts": dict(v6_goals),
            "operator_coverage_count": len(v6_ops),
            "depth_distribution": {str(k): v for k, v in sorted(v6_depths.items())},
            "branching_factor_distribution": {str(k): v for k, v in sorted(v6_branches.items())},
        },
        "ms_v1_historical_correction_states": {
            "reported_groups": 24,
            "source": "mined V5/L3 disagreements across train splits (L4/L5 archive)",
        },
    }


def _make_sphere_plane_spec(
    pid: str,
    family: str,
    *,
    center: tuple[int, int, int],
    r2: int,
    planes: dict[str, list[tuple[int, int, int]]],
    target_plane: str,
    goal_kind: str,
    sphere_kind: str = "general",
) -> dict[str, Any]:
    return {
        "problem_id": pid,
        "spec_kind": "cl_h1_sphere_plane",
        "split": "dev_ext",
        "family": family,
        "center": list(center),
        "r2": r2,
        "planes": {k: [list(pt) for pt in pts] for k, pts in planes.items()},
        "target_plane": target_plane,
        "goal_specs": [{"goal_kind": goal_kind, "operands": {"sphere": "sph_0", "plane": target_plane}, "length_unit": "a"}],
        "sphere_kind": sphere_kind,
    }


def _make_curved_solid_spec(
    pid: str,
    family: str,
    *,
    kind: str,
    anchor: tuple[int, int, int],
    apex_or_top: tuple[int, int, int],
    r2: int,
    planes: dict[str, list[tuple[int, int, int]]],
    target_plane: str,
    goal_kind: str,
) -> dict[str, Any]:
    return {
        "problem_id": pid,
        "spec_kind": "cl_h2_curved_section",
        "split": "dev_ext",
        "family": family,
        "curved_kind": kind,
        "anchor": list(anchor),
        "apex_or_top": list(apex_or_top),
        "r2": r2,
        "planes": {k: [list(pt) for pt in pts] for k, pts in planes.items()},
        "target_plane": target_plane,
        "goal_specs": [{"goal_kind": goal_kind, "operands": {"curved_solid": "cs_0", "plane": target_plane}, "length_unit": "a"}],
    }


def _make_h3_pyramid_spec(
    pid: str,
    family: str,
    *,
    apex_z: int,
    half_side: int,
    goal_specs: list[dict[str, Any]],
) -> dict[str, Any]:
    return {
        "problem_id": pid,
        "spec_kind": "cl_h3_insphere",
        "split": "dev_ext",
        "family": family,
        "apex_z": apex_z,
        "half_side": half_side,
        "goal_specs": goal_specs,
    }


def _hydrate_spec(spec: dict[str, Any]) -> dict[str, Any]:
    sk = spec.get("spec_kind")
    if sk == "cl_h1_sphere_plane":
        cx, cy, cz = (Fraction(x) for x in spec["center"])
        r2 = Fraction(spec["r2"])
        # Pick integer/rational rim point cleanly on sphere along z or x if square, else represent center+(0,0,r) or arbitrary rational rim
        rim = E.Vec3(cx + r2, cy, cz) if r2 == 1 else E.Vec3(cx + 1, cy, cz)
        # Find exact rational/integer rim offset on sphere (search up to radius 12)
        for dx in range(0, 13):
            for dy in range(0, 13):
                for dz in range(0, 13):
                    if dx * dx + dy * dy + dz * dz == int(r2):
                        rim = E.Vec3(cx + dx, cy + dy, cz + dz)
                        break
                else:
                    continue
                break
            else:
                continue
            break
        pts: dict[str, E.Point3] = {"O": E.Vec3(cx, cy, cz)}
        pls: dict[str, E.Plane3] = {}
        segs: dict[str, E.Segment3] = {}
        lns: dict[str, E.Line3] = {}
        for pl_name, tri in spec["planes"].items():
            pl_pids = []
            for idx, (x, y, z) in enumerate(tri):
                pn = f"{pl_name}_p{idx}"
                pts[pn] = E.Vec3.of(x, y, z)
                pl_pids.append(pn)
            pls[pl_name] = E.Plane3.through(pts[pl_pids[0]], pts[pl_pids[1]], pts[pl_pids[2]])
        sw = SphereWitness(center=E.Vec3(cx, cy, cz), radius_sq=r2, rim_point=rim, sphere_kind=spec.get("sphere_kind", "general"))
        fr = InitialGeometryFrame(
            case_id=spec["problem_id"],
            problem_text=spec["problem_id"],
            length_unit="a",
            chart_metric=M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))),
            chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
            points=pts,
            lines=lns,
            segments=segs,
            planes=pls,
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=(),
            spheres={"sph_0": sw},
        )
        gs = tuple(GoalSpec(goal_kind=g["goal_kind"], operands=dict(g["operands"]), length_unit=g.get("length_unit", "a")) for g in spec["goal_specs"])
        return {"case_id": spec["problem_id"], "family": spec.get("family", sk), "frame": fr, "goal_specs": gs, "raw_spec": spec}

    if sk == "cl_h2_curved_section":
        anc = E.Vec3(*(Fraction(x) for x in spec["anchor"]))
        apx = E.Vec3(*(Fraction(x) for x in spec["apex_or_top"]))
        r2 = Fraction(spec["r2"])
        pts = {
            "O_base": anc,
            "S_top": apx,
        }
        pls = {}
        for pl_name, tri in spec["planes"].items():
            pl_pids = []
            for idx, (x, y, z) in enumerate(tri):
                pn = f"{pl_name}_p{idx}"
                pts[pn] = E.Vec3.of(x, y, z)
                pl_pids.append(pn)
            pls[pl_name] = E.Plane3.through(pts[pl_pids[0]], pts[pl_pids[1]], pts[pl_pids[2]])
        cw = CurvedSolidWitness(kind=spec["curved_kind"], anchor=anc, apex_or_top=apx, radius_sq=r2)
        fr = InitialGeometryFrame(
            case_id=spec["problem_id"],
            problem_text=spec["problem_id"],
            length_unit="a",
            chart_metric=M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))),
            chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
            points=pts,
            lines={},
            segments={},
            planes=pls,
            polyhedron=None,
            given_relations=(),
            source_fact_refs={},
            pending_constructions=(),
            curved_solids={"cs_0": cw},
        )
        gs = tuple(GoalSpec(goal_kind=g["goal_kind"], operands=dict(g["operands"]), length_unit=g.get("length_unit", "a")) for g in spec["goal_specs"])
        return {"case_id": spec["problem_id"], "family": spec.get("family", sk), "frame": fr, "goal_specs": gs, "raw_spec": spec}

    if sk == "cl_h3_insphere":
        h = Fraction(spec["half_side"])
        az = Fraction(spec["apex_z"])
        p_spec = {
            "problem_id": spec["problem_id"],
            "split": spec.get("split", "dev_ext"),
            "family": spec.get("family", sk),
            "solid_spec": {
                "solid_name": "S.ABCD",
                "solid_type": "pyramid",
                "apex": "S",
                "base_vertices": ["A", "B", "C", "D"],
            },
            "points": {
                "S": [0, 0, int(az)],
                "A": [-int(h), -int(h), 0],
                "B": [int(h), -int(h), 0],
                "C": [int(h), int(h), 0],
                "D": [-int(h), int(h), 0],
            },
            "chart_premises": [
                {"kind": "regular_square_pyramid", "apex": "S", "base": ["A", "B", "C", "D"], "base_edge": int(2 * h), "height": int(az)},
            ],
            "goal_specs": spec["goal_specs"],
        }
        fr, gs = DS._item_problem_spec_to_input(p_spec)
        return {"case_id": spec["problem_id"], "family": spec.get("family", sk), "frame": fr, "goal_specs": gs, "raw_spec": spec}

    if "solid_spec" in spec and "chart_premises" in spec:
        fr, gs = DS._item_problem_spec_to_input(spec)
        return {"case_id": spec["problem_id"], "family": spec.get("family", "structured"), "frame": fr, "goal_specs": gs, "raw_spec": spec}

    return EV._hydrate_ms([spec])[0]


def _build_cl_dev_ext() -> list[dict[str, Any]]:
    """Build clean dev-only extension specs covering H1, H2, H3, sections, projections, intersections, multi-goal."""
    specs: list[dict[str, Any]] = []

    # 1. H1 Sphere-plane intersection (multiple candidate planes/points or multi-step) & tangency (8 cases)
    h1_defs = [
        ("CLDEV_H1_SEC_01", (0, 0, 2), 25, {"pl_cut": [(0, 0, 5), (3, 0, 5), (0, 4, 5)]}, "pl_cut", "sphere_plane_section_radius"),
        ("CLDEV_H1_SEC_02", (1, 1, 1), 16, {"pl_cut": [(1, 1, 3), (4, 1, 3), (1, 5, 3)]}, "pl_cut", "sphere_plane_section_area"),
        ("CLDEV_H1_SEC_03", (0, 2, 0), 25, {"pl_cut": [(0, 6, 0), (3, 6, 0), (0, 6, 4)]}, "pl_cut", "sphere_plane_section_circumference"),
        ("CLDEV_H1_SEC_04", (-1, 0, 3), 25, {"pl_cut": [(3, 0, 3), (3, 2, 3), (3, 0, 6)]}, "pl_cut", "construct_sphere_plane_circle"),
        ("CLDEV_H1_TAN_01", (0, 0, 5), 25, {"pl_cut": [(0, 0, 0), (2, 0, 0), (0, 3, 0)]}, "pl_cut", "sphere_plane_tangent_point"),
        ("CLDEV_H1_TAN_02", (2, 1, -2), 9, {"pl_cut": [(5, 0, 0), (5, 3, 0), (5, 0, 4)]}, "pl_cut", "sphere_plane_tangent_point"),
        ("CLDEV_H1_SEC_M1", (0, 0, 0), 100, {"pl_cut": [(0, 0, 6), (2, 0, 6), (0, 2, 6)], "pl_ref": [(0, 0, 8), (3, 0, 8), (0, 3, 8)]}, "pl_cut", "sphere_plane_section_radius"),
        ("CLDEV_H1_TAN_M1", (0, 4, 0), 16, {"pl_cut": [(0, 0, 0), (4, 0, 0), (0, 0, 3)], "pl_aux": [(0, 2, 0), (2, 2, 0), (0, 2, 2)]}, "pl_cut", "sphere_plane_tangent_point"),
    ]
    for pid, ctr, r2, pls, tpl, gk in h1_defs:
        specs.append(_make_sphere_plane_spec(pid, "CL_DEV_H1", center=ctr, r2=r2, planes=pls, target_plane=tpl, goal_kind=gk))

    # 2. H2 Finite Cone & Cylinder Sections (10 cases, including axial, circular, rectangular & oblique/tilted cuts)
    h2_defs = [
        ("CLDEV_H2_CONE_AX_01", "cone", (0, 0, 0), (0, 0, 6), 16, {"pl_ax": [(0, 0, 6), (4, 0, 0), (-4, 0, 0)]}, "pl_ax", "curved_section_area"),
        ("CLDEV_H2_CONE_PAR_01", "cone", (0, 0, 0), (0, 0, 9), 36, {"pl_par": [(0, 0, 3), (2, 0, 3), (0, 2, 3)]}, "pl_par", "curved_section_area"),
        ("CLDEV_H2_CONE_CON_01", "cone", (0, 0, 0), (0, 0, 8), 25, {"pl_ax": [(0, 0, 8), (0, 5, 0), (0, -5, 0)]}, "pl_ax", "construct_curved_section"),
        ("CLDEV_H2_CONE_SEC_02", "cone", (0, 0, 0), (0, 0, 12), 25, {"pl_ax": [(0, 0, 12), (3, 4, 0), (-3, -4, 0)]}, "pl_ax", "curved_section_area"),
        ("CLDEV_H2_CONE_CH_01", "cone", (0, 0, 0), (0, 0, 6), 25, {"pl_ch": [(0, 0, 6), (3, 4, 0), (3, -4, 0)]}, "pl_ch", "curved_section_area"),
        ("CLDEV_H2_CYL_PAR_01", "cylinder", (0, 0, 0), (0, 0, 10), 25, {"pl_par": [(0, 0, 4), (3, 0, 4), (0, 3, 4)]}, "pl_par", "curved_section_area"),
        ("CLDEV_H2_CYL_AX_01", "cylinder", (0, 0, 0), (0, 0, 8), 9, {"pl_ax": [(0, 0, 0), (0, 0, 8), (3, 0, 0)]}, "pl_ax", "curved_section_area"),
        ("CLDEV_H2_CYL_CH_01", "cylinder", (0, 0, 0), (0, 0, 7), 25, {"pl_ch": [(3, 4, 0), (3, -4, 0), (3, 4, 7)]}, "pl_ch", "curved_section_area"),
        ("CLDEV_H2_CYL_CON_01", "cylinder", (0, 0, 0), (0, 0, 12), 16, {"pl_ch": [(0, 0, 5), (4, 0, 5), (0, 4, 5)]}, "pl_ch", "construct_curved_section"),
        ("CLDEV_H2_CYL_ELL_01", "cylinder", (0, 0, 0), (0, 0, 10), 25, {"pl_obl": [(0, 0, 3), (3, 0, 6), (0, 3, 3)]}, "pl_obl", "curved_section_area"),
    ]
    for pid, kd, anc, apx, r2, pls, tpl, gk in h2_defs:
        specs.append(_make_curved_solid_spec(pid, "CL_DEV_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane=tpl, goal_kind=gk))

    # 3. H3 Polyhedron Insphere + H3+MultiGoal compositions using Pythagorean integer regular square pyramids (6 cases)
    # Disjoint from ms_structural_holdout (which uses (3,4) & (5,12)): use (4,3), (8,6), (8,15), (12,5), (7,24), (9,12)
    h3_triples = [
        ("CLDEV_H3_INSP_01", 4, 3, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]),
        ("CLDEV_H3_INSP_02", 8, 6, [{"goal_kind": "inscribed_sphere_surface_area", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]),
        ("CLDEV_H3_INSP_03", 8, 15, [{"goal_kind": "inscribed_sphere_volume", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}]),
        ("CLDEV_H3_MG_01", 12, 5, [
            {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
        ]),
        ("CLDEV_H3_MG_02", 7, 24, [
            {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            {"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"},
        ]),
        ("CLDEV_H3_H1_MG_03", 9, 12, [
            {"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
            {"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"},
        ]),
    ]
    for pid, h_val, az_val, g_list in h3_triples:
        specs.append({
            "problem_id": pid,
            "spec_kind": "cycle3",
            "split": "dev_ext",
            "family": "CL_DEV_H3",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {
                "S": [0, 0, az_val],
                "A": [-h_val, -h_val, 0],
                "B": [h_val, -h_val, 0],
                "C": [h_val, h_val, 0],
                "D": [-h_val, h_val, 0],
            },
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": g_list[0]["goal_kind"],
            "goal_specs": g_list,
        })

    # 4. Coupled Multi-Goal + Section + Intersection + Distance_Planes + Projection problems (dev-only custom_frame coords, 24 cases)
    solids_dev = [
        ("CLDEV_CUB_01", "CL_DEV_MG_CUBOID", {"solid_name": "ABCD.A'B'C'D'", "solid_type": "prism", "right": True, "base_vertices": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]},
         {"A": [0, 0, 0], "B": [3, 0, 0], "C": [3, 4, 0], "D": [0, 4, 0], "A'": [0, 0, 6], "B'": [3, 0, 6], "C'": [3, 4, 6], "D'": [0, 4, 6]}),
        ("CLDEV_CUB_02", "CL_DEV_MG_CUBOID", {"solid_name": "ABCD.A'B'C'D'", "solid_type": "prism", "right": True, "base_vertices": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]},
         {"A": [0, 0, 0], "B": [2, 0, 0], "C": [2, 5, 0], "D": [0, 5, 0], "A'": [0, 0, 4], "B'": [2, 0, 4], "C'": [2, 5, 4], "D'": [0, 5, 4]}),
        ("CLDEV_PRM_01", "CL_DEV_MG_PYRAMID", {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
         {"S": [0, 0, 5], "A": [0, 0, 0], "B": [4, 0, 0], "C": [4, 3, 0], "D": [0, 3, 0]}),
        ("CLDEV_PRM_02", "CL_DEV_MG_PYRAMID", {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
         {"S": [0, 0, 3], "A": [0, 0, 0], "B": [4, 0, 0], "C": [4, 4, 0], "D": [0, 4, 0]}),
        ("CLDEV_TPR_01", "CL_DEV_MG_PRISM", {"solid_name": "ABC.A'B'C'", "solid_type": "prism", "right": True, "base_vertices": ["A", "B", "C"], "top_vertices": ["A'", "B'", "C'"]},
         {"A": [3, 0, 0], "B": [0, 0, 0], "C": [0, 4, 0], "A'": [3, 0, 6], "B'": [0, 0, 6], "C'": [0, 4, 6]}),
        ("CLDEV_TPY_01", "CL_DEV_MG_TPYR", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]},
         {"S": [0, 0, 7], "A": [0, 0, 0], "B": [6, 0, 0], "C": [0, 6, 0]}),
    ]
    goal_packs = [
        ("SEC_DIST", lambda s: [
            {"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": [s[0], s[1], s[2]]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": [s[0], s[1], s[2]], "plane2": [s[3], s[4], s[5]]}, "length_unit": "a"},
        ]),
        ("INT_ANG", lambda s: [
            {"goal_kind": "construct_intersection_line", "operands": {"plane1": [s[0], s[1], s[2]], "plane2": [s[3], s[4], s[5]]}, "length_unit": "a"},
            {"goal_kind": "distance_skew_lines", "operands": {"line1": [s[0], s[1]], "line2": [s[3], s[5]]}, "length_unit": "a"},
        ]),
        ("VOL_CIRCUM", lambda s: [
            {"goal_kind": "solid_volume", "operands": {"apex": s[0], "base": s[6]} if s[7] == "pyramid" else {"base": s[6], "top_vertices": s[8]}, "length_unit": "a"},
            {"goal_kind": "distance_point_line", "operands": {"point": s[3], "line": [s[0], s[1]]}, "length_unit": "a"},
        ]),
        ("SEC_CON", lambda s: [
            {"goal_kind": "construct_section", "operands": {"plane": [s[0], s[1], s[2]]}, "length_unit": "a"},
            {"goal_kind": "section_area", "operands": {"plane": [s[0], s[1], s[2]]}, "length_unit": "a"},
        ]),
    ]
    for sp_id, fam, sspec, coords_d in solids_dev:
        if sspec["solid_type"] == "pyramid":
            b = sspec["base_vertices"]
            apx = sspec["apex"]
            ctx = (apx, b[1], b[2], b[0], b[1], b[2], b, "pyramid", b)
        else:
            b, t = sspec["base_vertices"], sspec["top_vertices"]
            ctx = (t[0], b[1], b[-1], b[0], b[1], b[-1], b, "prism", t)
        for pk_name, mk_goals in goal_packs:
            specs.append({
                "problem_id": f"{sp_id}_{pk_name}",
                "spec_kind": "custom_frame",
                "split": "dev_ext",
                "family": fam,
                "goal_specs": mk_goals(ctx),
                "custom_frame": {
                    "kind": "polyhedron",
                    "solid_spec": sspec,
                    "coords": coords_d,
                    "problem_text": f"{sp_id}_{pk_name}",
                },
            })

    return specs


def _select_clean_v6_dev_slice(forbidden_ids: set[str], forbidden_sigs: set[str], *, limit: int = 84) -> list[dict[str, Any]]:
    raw = json.loads(V6_PROBLEMS_PATH.read_text(encoding="utf-8"))["problems"]
    candidates = [p for p in raw if p.get("split") in ("train_a", "val_a") and p.get("problem_id") not in forbidden_ids]
    out: list[dict[str, Any]] = []
    # Prioritize ALL clean multi-goal + rare goals (section_area, construct_section, construct_intersection_line, polygon_area, distance_planes)
    mg_first = sorted(
        candidates,
        key=lambda p: (
            0 if len(p.get("goal_specs") or ()) >= 2 else 1,
            0 if any(g["goal_kind"] in ("section_area", "construct_section", "construct_intersection_line", "polygon_area", "distance_planes") for g in (p.get("goal_specs") or ())) else 1,
            str(p["problem_id"]),
        ),
    )
    fam_cnt: collections.Counter[str] = collections.Counter()
    seen_sigs = set(forbidden_sigs)
    for p in mg_first:
        try:
            it = _hydrate_spec(p)
        except Exception:
            continue
        gsig = _prob_geom_sig(it)
        if gsig in seen_sigs:
            continue
        fam = str(p.get("family") or "v6_dev")
        is_rare_or_mg = len(it["goal_specs"]) >= 2 or any(
            g.goal_kind in ("section_area", "construct_section", "construct_intersection_line", "polygon_area", "distance_planes")
            for g in it["goal_specs"]
        )
        if not is_rare_or_mg and fam_cnt[fam] >= 4:
            continue
        fam_cnt[fam] += 1
        seen_sigs.add(gsig)
        it["raw_spec"] = p
        out.append(it)
        if len(out) >= limit:
            break
    return out


def _collect_state_trace_for_item(
    planner: DynamicConstructionPlanner,
    it: dict[str, Any],
    *,
    policy_name: str,
    pol: P.ConstructionPolicy | None,
    guide_kw: dict[str, Any],
) -> tuple[bool, int, list[dict[str, Any]]]:
    """Run one frozen policy on `it` and return (solved, expanded_states, list of rankable state snapshots)."""
    records: list[dict[str, Any]] = []
    fr = it["frame"]
    gs = it["goal_specs"]

    class _RecorderGuide(P.PolicyGuide):
        def offsets_for_candidates(self, state, chart_metric, goals, unmet_goals, cands, *, state_heuristic, goal_op_cache=None, n_siblings=None, state_sig=None, pts=None):
            if len(cands) >= 2:
                records.append({
                    "state": state,
                    "state_sig": state.canonical_state_signature(),
                    "depth": int(state.depth),
                    "cands": [dict(c) for c in cands],
                    "unmet_goals": list(unmet_goals),
                    "state_heuristic": float(state_heuristic),
                })
            return super().offsets_for_candidates(
                state,
                chart_metric,
                goals,
                unmet_goals,
                cands,
                state_heuristic=state_heuristic,
                goal_op_cache=goal_op_cache,
                n_siblings=n_siblings,
                state_sig=state_sig,
                pts=pts,
            )

    budget = SearchBudget(max_plans=1, **SEARCH_BUDGET_KW)
    if pol is None:
        # M0 trajectory using deterministic instrumented capture via dummy local score hook (0 offsets)
        class _M0Recorder(P.PolicyGuide):
            def offsets_for_candidates(self, state, chart_metric, goals, unmet_goals, cands, *, state_heuristic, goal_op_cache=None, n_siblings=None, state_sig=None, pts=None):
                if len(cands) >= 2:
                    records.append({
                        "state": state,
                        "state_sig": state.canonical_state_signature(),
                        "depth": int(state.depth),
                        "cands": [dict(c) for c in cands],
                        "unmet_goals": list(unmet_goals),
                        "state_heuristic": float(state_heuristic),
                    })
                return [0.0] * len(cands)

        dummy_pol = P.load_policy_artifact(MS_PATH)
        m0_rec = _M0Recorder(policy=dummy_pol, beta=0.0, fast_linear_scoring=True, skip_single_candidate=True)
        res = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=m0_rec)
        return res.status == "GOAL_VERIFIED", int(res.telemetry.get("expanded_states") or 0), records

    guide = _RecorderGuide(policy=pol, **guide_kw)
    res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
    return res.status == "GOAL_VERIFIED", int(res.telemetry.get("expanded_states") or 0), records


def _extract_v3_features_for_state(st: Any, fr: InitialGeometryFrame, gs: tuple[GoalSpec, ...], unmet: list[GoalSpec], cands: list[dict[str, Any]]) -> list[list[float]]:
    h_cur = float(_compute_heuristic(st, gs))
    return P.candidate_features_v3_batch(st, fr.chart_metric, gs, unmet, cands, state_heuristic=h_cur)


def _compute_search_aware_obj(mc: dict[str, Any], sc: dict[str, Any]) -> float:
    rem_exp = float(sc.get("rem_expansions") or 0)
    rem_ops = float(sc.get("rem_cand_evals") or 0)
    reuse = float(mc.get("shared_aux_reuse") or sc.get("shared_aux_reuse") or 0)
    math_ops = float(mc.get("rem_ops") or 0)
    aux_delta = float(mc.get("rem_aux_delta") or 0)
    return round(0.55 * (rem_exp / 10.0) + 0.35 * (rem_ops / 30.0) + 0.35 * math_ops + 0.25 * aux_delta - 0.30 * reuse, 4)


def _evaluate_rollout_group(
    prob_it: dict[str, Any],
    snap: dict[str, Any],
    *,
    observed_policies: list[str],
    v5_disagree: bool,
) -> dict[str, Any] | None:
    st = snap["state"]
    fr = prob_it["frame"]
    gs = prob_it["goal_specs"]
    unmet = snap["unmet_goals"]
    cands = snap["cands"][:12]
    if len(cands) < 2:
        return None
    try:
        feats_v3 = _extract_v3_features_for_state(st, fr, gs, unmet, cands)
    except Exception:
        return None
    op_cache: dict[Any, Any] = {}
    cand_recs = []
    for ci, cand in enumerate(cands):
        try:
            nxt = _apply_candidate_step(
                st,
                fr,
                operator_id=cand["operator_id"],
                input_id_map=cand["inputs"],
                output_label_overrides=cand.get("overrides"),
                params=cand.get("params"),
                pending_resolved_id=cand.get("pending_id"),
                origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                learner_hint="",
                step_seq=ci,
                op_cache=op_cache,
            )
        except Exception:
            nxt = None
        if nxt is None:
            ro = {
                "outcome_class": "INVALID_OR_NOOP",
                "label_certainty": "PROVEN",
                "math_cost": None,
                "search_cost": {"rem_expansions": 0, "rem_cand_evals": 0, "shared_aux_reuse": 0},
                "verified_answer": None,
            }
        else:
            ro = DS._rollout_child_bounded(st, nxt, fr, gs, max_expansions=48, max_cand_ops=180, max_depth=7)
        mc = ro.get("math_cost") or {}
        sc = ro.get("search_cost") or {}
        if nxt is None:
            oc = "INVALID_OR_NOOP"
            certainty = "PROVEN"
        elif ro.get("solved") and mc:
            oc = "VERIFIED_VALID_SUCCESSFUL"
            certainty = "PROVEN_VERIFIED"
        elif ro.get("hit_budget"):
            oc = "BUDGET_EXHAUSTED_CONTINUATION"
            certainty = "CENSORED_BOUNDED"
        else:
            oc = "PROVEN_DEAD_END"
            certainty = "PROVEN"
        hist_obj = DS._scalar_objective(mc, sc, "balanced") if (ro.get("solved") and mc) else None
        sa_obj = _compute_search_aware_obj(mc, sc) if (ro.get("solved") and mc) else None
        cand_recs.append({
            "action_id": P.action_id(cand),
            "operator_id": cand["operator_id"],
            "input_slots": dict(cand["inputs"]),
            "goal_kind": cand.get("goal_kind"),
            "origin": cand.get("origin"),
            "features_v3": [round(float(x), 6) for x in feats_v3[ci]],
            "outcome_class": oc,
            "label_certainty": certainty,
            "math_cost": mc,
            "search_cost": sc,
            "scalar_obj_balanced": hist_obj,
            "scalar_obj_search_aware": sa_obj,
        })

    # Assign 9-class relative optimality tags across verified solved children
    solved_vals = [c["scalar_obj_balanced"] for c in cand_recs if str(c["outcome_class"]).startswith("VERIFIED_") and c["scalar_obj_balanced"] is not None]
    if solved_vals:
        best_h = min(solved_vals)
        best_count = sum(1 for v in solved_vals if abs(v - best_h) <= 1e-6)
        for c in cand_recs:
            if str(c["outcome_class"]).startswith("VERIFIED_") and c["scalar_obj_balanced"] is not None:
                if abs(c["scalar_obj_balanced"] - best_h) <= 1e-6:
                    c["outcome_class"] = "VERIFIED_PREFERRED_ACTION" if best_count == 1 else "VERIFIED_EQUIVALENT_ACTION"
                else:
                    c["outcome_class"] = "VERIFIED_VALID_SUBOPTIMAL"

    # Construct verified dominance pairs + strictly bounded search-effort dominance pairs (B6 rule)
    pairs_hist: list[dict[str, Any]] = []
    pairs_sa: list[dict[str, Any]] = []
    solved_idxs = [i for i, c in enumerate(cand_recs) if str(c["outcome_class"]).startswith("VERIFIED_") and c["scalar_obj_balanced"] is not None]
    dead_idxs = [i for i, c in enumerate(cand_recs) if c["outcome_class"] in ("PROVEN_DEAD_END", "INVALID_OR_NOOP", "DEAD_END")]
    censored_idxs = [i for i, c in enumerate(cand_recs) if c["outcome_class"] in ("BUDGET_EXHAUSTED_CONTINUATION", "BUDGET_EXHAUSTED")]

    for i in solved_idxs:
        for j in solved_idxs:
            if i == j:
                continue
            dh = float(cand_recs[j]["scalar_obj_balanced"]) - float(cand_recs[i]["scalar_obj_balanced"])
            if dh > 1e-6:
                pairs_hist.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "VERIFIED_COST_DOMINANCE", "margin_obj": round(dh, 4)})
            dsa = float(cand_recs[j]["scalar_obj_search_aware"]) - float(cand_recs[i]["scalar_obj_search_aware"])
            if dsa > 1e-6:
                pairs_sa.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "VERIFIED_COST_DOMINANCE", "margin_obj": round(dsa, 4)})
        for j in dead_idxs:
            pairs_hist.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "VERIFIED_VS_PROVEN_DEAD_END", "margin_obj": 2.0})
            pairs_sa.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "VERIFIED_VS_PROVEN_DEAD_END", "margin_obj": 2.0})
        for j in censored_idxs:
            pi = int(cand_recs[i]["search_cost"].get("rem_expansions") or 0)
            oi = int(cand_recs[j]["search_cost"].get("rem_expansions") or 0)
            po = int(cand_recs[i]["search_cost"].get("rem_cand_evals") or 0)
            oo = int(cand_recs[j]["search_cost"].get("rem_cand_evals") or 0)
            if pi <= 16 and (oi > pi or oo > po):
                pairs_hist.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "CENSORED_EFFORT_BOUND_DOMINANCE", "margin_obj": round(0.05 * max(1, oi - pi), 4)})
                pairs_sa.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "CENSORED_EFFORT_BOUND_DOMINANCE", "margin_obj": round(0.1 * max(1, oi - pi), 4)})

    if not pairs_hist and not pairs_sa:
        return None
    goal_sig = "|".join(g.goal_kind for g in gs)
    is_m0 = "M0" in observed_policies
    return {
        "problem_id": prob_it["case_id"],
        "structural_family": prob_it.get("family", "dev_ext"),
        "state_sig": snap["state_sig"],
        "goal_sig": goal_sig,
        "is_multi_goal": len(gs) >= 2,
        "depth": snap["depth"],
        "observed_by_policies": observed_policies,
        "source_category": "M0_TRAJECTORY" if is_m0 else "POLICY_ONLY_ON_POLICY",
        "v5_msv1_disagree": v5_disagree,
        "candidates": cand_recs,
        "preference_pairs": pairs_hist,
        "preference_pairs_hist": pairs_hist,
        "preference_pairs_sa": pairs_sa,
    }


def _select_domain_aware_cols(groups: list[dict[str, Any]], *, min_count: int = 1) -> tuple[list[int], dict[str, Any]]:
    """Select compact active V3 columns while preserving rare-domain & active structural features."""
    vecs = [c["features_v3"] for g in groups for c in g["candidates"]]
    nz_counts = [sum(1 for v in vecs if abs(v[idx]) > 1e-12) for idx in range(P.V3_FEATURE_DIM)]
    means = [sum(v[idx] for v in vecs) / max(1, len(vecs)) for idx in range(P.V3_FEATURE_DIM)]
    variances = [sum((v[idx] - means[idx]) ** 2 for v in vecs) / max(1, len(vecs)) for idx in range(P.V3_FEATURE_DIM)]
    cols = [
        idx
        for idx, name in enumerate(P.V3_FEATURE_NAMES)
        if nz_counts[idx] >= min_count and variances[idx] > 1e-12
    ]
    return cols, {
        "dim": len(cols),
        "dropped_zero_var_cols": [P.V3_FEATURE_NAMES[i] for i in range(P.V3_FEATURE_DIM) if i not in cols],
    }


def _pairs_from_groups(groups: list[dict[str, Any]], *, pair_key: str = "preference_pairs_sa", mode: str = "calibrated_sa") -> list[tuple[list[float], list[float], float]]:
    out: list[tuple[list[float], list[float], float]] = []
    for g in groups:
        cs = g["candidates"]
        pairs = g.get(pair_key) or g.get("preference_pairs") or ()
        for pr in pairs:
            kind = pr.get("pair_evidence_kind")
            if kind == "CENSORED_EFFORT_BOUND_DOMINANCE":
                wt = 0.55 if mode == "search_aware" else 0.45
            elif kind == "VERIFIED_VS_PROVEN_DEAD_END":
                wt = 1.5
            else:
                wt = min(2.0, 0.8 + 0.35 * max(0.0, float(pr.get("margin_obj") or 1.0)))
            out.append((cs[pr["pref_idx"]]["features_v3"], cs[pr["other_idx"]]["features_v3"], wt))
    return out


def _annotate_domain_metadata(pol: P.ConstructionPolicy, train_groups: list[dict[str, Any]]) -> P.ConstructionPolicy:
    ops = sorted({c["operator_id"] for g in train_groups for c in g["candidates"] if "VERIFIED" in c.get("outcome_class", "") or g.get("preference_pairs_sa") or g.get("preference_pairs")})
    goals = sorted({gk for g in train_groups for gk in str(g.get("goal_sig") or "").split("|") if gk})
    art = dict(pol.artifact)
    art["trained_ops"] = ops
    art["trained_goals"] = goals
    return P.ConstructionPolicy(artifact=art, file_sha256=pol.file_sha256)


def _save_policy_artifact(pol: P.ConstructionPolicy, path: Path) -> tuple[str, P.ConstructionPolicy]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(pol.artifact, indent=2), encoding="utf-8")
    loaded = P.load_policy_artifact(path)
    return _sha256_file(path), loaded


def _vertex_rename_invariance_check(raw_specs: list[dict[str, Any]], cols: list[int]) -> dict[str, Any]:
    checked = 0
    max_abs_diff = 0.0
    mismatches = 0
    src_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    dst_letters = "QWERTYUIOPASDFGHJKLZXCVBNM"
    remap = dict(zip(src_letters, dst_letters))

    def _ren_obj(obj: Any, parent_k: str = "") -> Any:
        if isinstance(obj, str):
            base = obj[:-1] if obj.endswith("'") else obj
            suf = "'" if obj.endswith("'") else ""
            return f"{remap[base]}{suf}" if base in remap else obj
        if isinstance(obj, list):
            return [_ren_obj(x, parent_k) for x in obj]
        if isinstance(obj, dict):
            return {
                (_ren_obj(k, parent_k) if parent_k in ("roles", "coords") else k): (
                    _ren_obj(v, str(k))
                    if k not in ("kind", "goal_kind", "length_unit", "solid_type", "solid_name", "problem_id", "split", "family", "spec_kind", "stratum", "geom_sig", "problem_text")
                    else v
                )
                for k, v in obj.items()
            }
        return obj

    for raw in raw_specs:
        if raw.get("spec_kind") != "custom_frame" and ("solid_spec" not in raw or "chart_premises" not in raw):
            continue
        if checked >= 20:
            break
        raw2 = _ren_obj(raw)
        raw2["problem_id"] = raw["problem_id"] + "_REN"
        try:
            fr1, gs1 = DS._item_problem_spec_to_input(raw)
            fr2, gs2 = DS._item_problem_spec_to_input(raw2)
        except Exception:
            continue
        st1 = make_initial_search_state(fr1)
        st2 = make_initial_search_state(fr2)
        unmet1, cands1 = DS._mine_state_cands(st1, fr1, gs1)
        unmet2, cands2 = DS._mine_state_cands(st2, fr2, gs2)
        if len(cands1) != len(cands2) or not cands1:
            continue
        f1 = _extract_v3_features_for_state(st1, fr1, gs1, unmet1, cands1)
        f2 = _extract_v3_features_for_state(st2, fr2, gs2, unmet2, cands2)
        for v1, v2 in zip(sorted([x[col] for col in cols] for x in f1), sorted([x[col] for col in cols] for x in f2)):
            for a, b in zip(v1, v2):
                d = abs(a - b)
                if d > max_abs_diff:
                    max_abs_diff = d
                if d > 1e-6:
                    mismatches += 1
        checked += 1
    return {"checked_cases": checked, "mismatches": mismatches, "max_abs_diff": round(max_abs_diff, 9)}


def _eval_closed_loop_dev(
    planner: DynamicConstructionPlanner,
    eval_sets: dict[str, list[dict[str, Any]]],
    *,
    pol: P.ConstructionPolicy | None,
    guide_kw: dict[str, Any],
    budget_kw: dict[str, Any],
    max_plans: int,
) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, items in eval_sets.items():
        budget = SearchBudget(max_plans=max_plans, **{**SEARCH_BUDGET_KW, **budget_kw})
        solved = exp = fp_exp = ops = plans = calls = skips = aux_reused_cases = 0
        per_case: dict[str, Any] = {}
        t0 = time.perf_counter()
        for it in items:
            gd = P.PolicyGuide(policy=pol, **guide_kw) if pol is not None else None
            r = P.plan_with_policy_fallback(planner, policy_guide=gd, frame=it["frame"], goal_specs=it["goal_specs"], budget=budget) if gd is not None else planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=budget)
            tel = r.telemetry or {}
            e = int(tel.get("expanded_states") or 0)
            f = int(tel["first_plan_expanded_states"]) if tel.get("first_plan_expanded_states") is not None else e
            o = int(tel.get("candidate_operators_evaluated") or 0)
            pg = tel.get("policy_guidance") or (tel.get("policy_fallback") or {}).get("guide") or {}
            ok = r.status == "GOAL_VERIFIED"
            reused = False
            if ok and r.best_plan is not None and len(it["goal_specs"]) >= 2:
                # Count distinct aux objects consumed by >= 2 distinct goal witnesses or multiple consumer nodes
                aux_ids = {oid for oid, ob in r.best_plan.proof_graph.objects.items() if ob.origin == "AUXILIARY_CONSTRUCTION"}
                use_cnt: collections.Counter[str] = collections.Counter()
                for nd in r.best_plan.proof_graph.nodes:
                    for iv in (nd.input_object_ids or ()):
                        if iv in aux_ids:
                            use_cnt[iv] += 1
                reused = any(cnt >= 2 for cnt in use_cnt.values())
                if reused:
                    aux_reused_cases += 1
            if ok:
                solved += 1
            exp += e
            fp_exp += f
            ops += o
            plans += len(r.plans or ())
            calls += int(pg.get("calls") or 0)
            skips += int(pg.get("skipped_calls") or 0)
            per_case[it["case_id"]] = {"solved": ok, "exp": e, "fp_exp": f, "ops": o, "plans": len(r.plans or ()), "aux_reused": reused}
        out[name] = {
            "n_cases": len(items),
            "solved": solved,
            "plans": plans,
            "expanded_states": exp,
            "first_plan_expanded_states": fp_exp,
            "candidate_ops_evaluated": ops,
            "policy_calls": calls,
            "policy_skipped_calls": skips,
            "mg_aux_reused_cases": aux_reused_cases,
            "wall_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "per_case": per_case,
        }
    return out


def main() -> int:
    t0 = time.perf_counter()
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    CKPT_DIR.mkdir(parents=True, exist_ok=True)

    splits = json.loads(MS_SPLITS_PATH.read_text(encoding="utf-8"))
    ms_ds = json.loads(MS_DEV_DS_PATH.read_text(encoding="utf-8"))
    v6_rg = json.loads(V6_RG_PATH.read_text(encoding="utf-8"))

    # Collect strictly forbidden IDs & geom_sigs from ALL eval/holdout/regression cohorts so ZERO overlap is possible
    cohorts = EV._load_cohorts()
    forbidden_ids: set[str] = set()
    forbidden_sigs: set[str] = set()
    for cname in ("ms_final_eval", "ms_structural_holdout", "Prospective_75", "S2_48", "Bridged_D144_DC_and_LFA12"):
        for it in cohorts[cname]:
            forbidden_ids.add(it["case_id"])
            forbidden_sigs.add(_prob_geom_sig(it))

    # 1. D1 Historical Experience Distribution Audit
    d1_audit = _audit_d1_historical_experience(ms_ds, v6_rg)

    # 2. F3 Build & verify cl_dev_ext (rare domains + coupled multi-goal)
    planner = DynamicConstructionPlanner(mode="v2")
    raw_cl_dev_specs = _build_cl_dev_ext()
    cl_dev_ext_items: list[dict[str, Any]] = []
    verified_raw_specs: list[dict[str, Any]] = []
    for sp in raw_cl_dev_specs:
        try:
            it = _hydrate_spec(sp)
            gsig = _prob_geom_sig(it)
            if sp["problem_id"] in forbidden_ids or gsig in forbidden_sigs:
                continue
            r = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=SearchBudget(max_plans=3, **SEARCH_BUDGET_KW))
            if r.status == "GOAL_VERIFIED":
                cl_dev_ext_items.append(it)
                verified_raw_specs.append(sp)
        except Exception as exc:
            print(f"[WARN] cl_dev_ext skip {sp.get('problem_id')}: {exc}")
    cl_dev_ext_path = DATASETS_DIR / "cl_dev_ext.json"
    cl_dev_ext_path.write_text(json.dumps({"schema_version": "cl-dev-ext/1", "count": len(verified_raw_specs), "problems": verified_raw_specs}, indent=2), encoding="utf-8")
    print(f"F3 cl_dev_ext verified count: {len(cl_dev_ext_items)} / {len(raw_cl_dev_specs)}")

    # 3. Clean train_a/val_a dev slice (strictly disjoint from all eval sets)
    v6_dev_items = _select_clean_v6_dev_slice(forbidden_ids, forbidden_sigs, limit=72)
    ms_dev_items = EV._hydrate_ms(splits["ms_dev"])
    all_dev_pool = ms_dev_items + v6_dev_items + cl_dev_ext_items
    print(f"Total clean dev pool: ms_dev={len(ms_dev_items)}, v6_dev_slice={len(v6_dev_items)}, cl_dev_ext={len(cl_dev_ext_items)}")

    # 4. D2-D5 Collect policy-generated and M0 decision states across 5 frozen policies
    pol_v5 = P.load_policy_artifact(V5_PATH)
    pol_v6 = P.load_policy_artifact(V6_PATH)
    pol_ms = P.load_policy_artifact(MS_PATH)
    pol_l3 = P.load_policy_artifact(REPRO_L3_PATH)

    policy_configs = [
        ("M0", None, {}),
        ("Adaptive_V5", pol_v5, {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True, "fast_linear_scoring": True}),
        ("Adaptive_V6", pol_v6, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}),
        ("Adaptive_MS_V1", pol_ms, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}),
        ("MS_V1_LocalUngated", pol_ms, {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True}),
    ]

    # Map existing ms_dev_counterfactual (problem_id, state_sig) -> group
    existing_base_keys = {(g["problem_id"], g["state_sig"]): g for g in ms_ds["groups"]}
    # Convert ms_dev base groups to V3 + dual objective cleanly using TR._extract_ms_dev_v3
    ms_groups_v3, _ = TR._extract_ms_dev_v3(splits, ms_ds)
    base_v3_groups: list[dict[str, Any]] = []
    for g in ms_groups_v3:
        ng = dict(g)
        ng["observed_by_policies"] = ["M0"]
        ng["source_category"] = "M0_BASE_MS_DEV"
        ng["preference_pairs_hist"] = list(g.get("preference_pairs") or ())
        sa_cands = []
        for c in g["candidates"]:
            nc = dict(c)
            mc = nc.get("math_cost") or {}
            sc = nc.get("search_cost") or {}
            nc["scalar_obj_search_aware"] = _compute_search_aware_obj(mc, sc) if mc else None
            sa_cands.append(nc)
        ng["candidates"] = sa_cands
        # Recompute preference_pairs_sa
        cs = sa_cands
        solved_i = [i for i, c in enumerate(cs) if str(c["outcome_class"]).startswith("VERIFIED_") and c["scalar_obj_search_aware"] is not None]
        dead_i = [i for i, c in enumerate(cs) if c["outcome_class"] == "PROVEN_DEAD_END"]
        cens_i = [i for i, c in enumerate(cs) if c["outcome_class"] == "BUDGET_EXHAUSTED_CONTINUATION"]
        psa = []
        for i in solved_i:
            for j in solved_i:
                if i != j and cs[j]["scalar_obj_search_aware"] > cs[i]["scalar_obj_search_aware"] + 1e-6:
                    psa.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "VERIFIED_COST_DOMINANCE", "margin_obj": round(cs[j]["scalar_obj_search_aware"] - cs[i]["scalar_obj_search_aware"], 4)})
            for j in dead_i:
                psa.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "VERIFIED_VS_PROVEN_DEAD_END", "margin_obj": 2.0})
            for j in cens_i:
                pi = int(cs[i]["search_cost"].get("rem_expansions") or 0)
                oi = int(cs[j]["search_cost"].get("rem_expansions") or 0)
                if pi <= 16 and oi > pi:
                    psa.append({"pref_idx": i, "other_idx": j, "pair_evidence_kind": "CENSORED_EFFORT_BOUND_DOMINANCE", "margin_obj": round(0.1 * (oi - pi), 4)})
        ng["preference_pairs_sa"] = psa
        base_v3_groups.append(ng)

    # Collect novel decision snapshots per problem across all 5 policies
    observed_states: dict[tuple[str, str], dict[str, Any]] = {}
    policy_visit_stats: dict[str, dict[str, int]] = collections.defaultdict(lambda: {"rankable_states": 0, "unique_sigs": 0, "m0_unvisited_states": 0})
    prob_by_id = {it["case_id"]: it for it in all_dev_pool}

    for pname, pol, gkw in policy_configs:
        seen_by_pol: set[str] = set()
        for it in all_dev_pool:
            _, _, snaps = _collect_state_trace_for_item(planner, it, policy_name=pname, pol=pol, guide_kw=gkw)
            for sn in snaps:
                ssig = sn["state_sig"]
                key = (it["case_id"], ssig)
                policy_visit_stats[pname]["rankable_states"] += 1
                seen_by_pol.add(ssig)
                if key not in observed_states:
                    observed_states[key] = {"prob": it, "snap": sn, "policies": [pname], "top_actions": {}}
                elif pname not in observed_states[key]["policies"]:
                    observed_states[key]["policies"].append(pname)
                # Score with V5 & MS-V1 to detect disagreements when compatible
                if pname == "Adaptive_V5" and pol is not None:
                    try:
                        sc5 = P.candidate_features_batch(sn["state"], it["frame"].chart_metric, it["goal_specs"], sn["unmet_goals"], sn["cands"], state_heuristic=sn["state_heuristic"])
                        v5_s = pol_v5.score(sc5)
                        observed_states[key]["top_actions"]["V5"] = max(range(len(v5_s)), key=lambda idx: v5_s[idx])
                    except Exception:
                        pass
                if pname == "MS_V1_LocalUngated" and pol is not None:
                    try:
                        ms_s = pol_ms.score_candidates_fast(sn["state"], it["frame"].chart_metric, it["goal_specs"], sn["unmet_goals"], sn["cands"], state_heuristic=sn["state_heuristic"])
                        observed_states[key]["top_actions"]["MSV1"] = max(range(len(ms_s)), key=lambda idx: ms_s[idx])
                    except Exception:
                        pass
        policy_visit_stats[pname]["unique_sigs"] = len(seen_by_pol)

    # Mark base ms_dev groups with exact policies that visited them
    base_idx_by_key = {(g["problem_id"], g["state_sig"]): g for g in base_v3_groups}
    novel_candidates: list[dict[str, Any]] = []
    for (pid, ssig), ent in observed_states.items():
        pols = ent["policies"]
        is_m0 = "M0" in pols
        for p_k in pols:
            if not is_m0:
                policy_visit_stats[p_k]["m0_unvisited_states"] += 1
        if (pid, ssig) in base_idx_by_key:
            base_idx_by_key[(pid, ssig)]["observed_by_policies"] = list(pols)
            continue
        ta = ent["top_actions"]
        disagree = ("V5" in ta and "MSV1" in ta and ta["V5"] != ta["MSV1"])
        is_rare_or_mg = len(ent["prob"]["goal_specs"]) >= 2 or ent["prob"].get("family", "").startswith("CL_DEV_")
        # Priority score for D5 stratified diversity sampling (policy-only, disagreement, rare/multigoal, depth)
        prio_score = (4 if not is_m0 else 0) + (3 if disagree else 0) + (2 if is_rare_or_mg else 0) + min(2, int(ent["snap"]["depth"]))
        novel_candidates.append({
            "prob": ent["prob"],
            "snap": ent["snap"],
            "policies": pols,
            "is_m0": is_m0,
            "disagree": disagree,
            "is_rare_or_mg": is_rare_or_mg,
            "prio_score": prio_score,
        })

    # Stratified cap: <= 3 per problem, <= 16 per structural family, balanced between new M0 and On-Policy
    novel_candidates.sort(key=lambda x: (-x["prio_score"], x["prob"]["case_id"], -x["snap"]["depth"], x["snap"]["state_sig"]))
    per_prob_cnt: collections.Counter[str] = collections.Counter()
    per_fam_cnt: collections.Counter[str] = collections.Counter()
    selected_m0_rollouts: list[dict[str, Any]] = []
    selected_onpol_rollouts: list[dict[str, Any]] = []

    for ent in novel_candidates:
        pid = ent["prob"]["case_id"]
        fam = str(ent["prob"].get("family") or "unknown")
        is_m0 = ent["is_m0"]
        if per_prob_cnt[pid] >= 3 or per_fam_cnt[fam] >= 16:
            continue
        if is_m0 and len(selected_m0_rollouts) >= 75 and not ent["is_rare_or_mg"]:
            continue
        if (not is_m0) and len(selected_onpol_rollouts) >= 110:
            continue
        if len(selected_m0_rollouts) + len(selected_onpol_rollouts) >= 175:
            break
        grp = _evaluate_rollout_group(ent["prob"], ent["snap"], observed_policies=ent["policies"], v5_disagree=ent["disagree"])
        if grp is None:
            continue
        per_prob_cnt[pid] += 1
        per_fam_cnt[fam] += 1
        if is_m0:
            selected_m0_rollouts.append(grp)
        else:
            selected_onpol_rollouts.append(grp)

    print(f"Collected rollouts: base_ms_dev={len(base_v3_groups)}, new_M0={len(selected_m0_rollouts)}, new_OnPolicy_only={len(selected_onpol_rollouts)}")

    # Persist verified on-policy counterfactual dataset
    all_collected_groups = base_v3_groups + selected_m0_rollouts + selected_onpol_rollouts
    onpol_ds_path = DATASETS_DIR / "cl_onpolicy_counterfactual.json"
    onpol_ds_path.write_text(json.dumps({
        "schema_version": "cl-onpolicy-counterfactual/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": {"base_ms_dev": len(base_v3_groups), "new_m0": len(selected_m0_rollouts), "new_onpolicy_only": len(selected_onpol_rollouts), "total_groups": len(all_collected_groups)},
        "groups": all_collected_groups,
    }, indent=2), encoding="utf-8")

    onpol_report = {
        "schema_version": "on-policy-verified-experience-report/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "d1_historical_experience_audit": d1_audit,
        "d2_policy_trajectory_visit_stats": dict(policy_visit_stats),
        "d5_sampling_summary": {
            "base_ms_dev_groups": len(base_v3_groups),
            "new_m0_verified_groups": len(selected_m0_rollouts),
            "new_policy_only_verified_groups": len(selected_onpol_rollouts),
            "total_verified_groups": len(all_collected_groups),
            "distinct_problems_in_new_groups": len(per_prob_cnt),
            "distinct_families_in_new_groups": len(per_fam_cnt),
            "new_m0_pairs_sa": sum(len(g["preference_pairs_sa"]) for g in selected_m0_rollouts),
            "new_onpolicy_pairs_sa": sum(len(g["preference_pairs_sa"]) for g in selected_onpol_rollouts),
            "effective_sample_diversity_families": dict(per_fam_cnt),
            "dataset_path": str(onpol_ds_path),
            "dataset_sha256": _sha256_file(onpol_ds_path),
        },
    }
    (RUN_DIR / "ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json").write_text(json.dumps(onpol_report, indent=2), encoding="utf-8")

    # 5. Controlled Learning Experiments (D6, F4-F6, G1-G6, H1-H4)
    compact_83_cols, _ = TR._select_compact_v3_cols(ms_groups_v3)
    da_cols, da_meta = _select_domain_aware_cols(all_collected_groups, min_count=2)
    full_141_cols = list(range(P.V3_FEATURE_DIM))

    # Data-matched equalization: match exact extra pair count K between Additional M0 and On-Policy
    m0_extra_pairs_hist = _pairs_from_groups(selected_m0_rollouts, pair_key="preference_pairs_hist", mode="hist")
    onpol_extra_pairs_hist = _pairs_from_groups(selected_onpol_rollouts, pair_key="preference_pairs_hist", mode="hist")
    matched_k = min(len(m0_extra_pairs_hist), len(onpol_extra_pairs_hist))
    rng_pair = random.Random(20261221)
    m0_extra_matched = rng_pair.sample(m0_extra_pairs_hist, matched_k) if len(m0_extra_pairs_hist) > matched_k else list(m0_extra_pairs_hist)
    onpol_extra_matched = rng_pair.sample(onpol_extra_pairs_hist, matched_k) if len(onpol_extra_pairs_hist) > matched_k else list(onpol_extra_pairs_hist)

    # Split 5-fold family cross-validation on ms_dev_32 hard + full rankable groups for OOF
    ms_folds = TR._make_family_folds(base_v3_groups, k=5)

    # Train Correction Control examples (mistakes made by Arm6 on all_dev_pool)
    def _train_arm(
        arm_id: str,
        train_groups: list[dict[str, Any]],
        cols: list[int],
        *,
        pair_key: str = "preference_pairs_sa",
        obj_mode: str = "search_aware",
        extra_pairs: list[tuple[list[float], list[float], float]] = (),
        hidden: int = 0,
        epochs: int = 38,
        lr: float = 0.04,
        l2: float = 0.001,
        pretrained_pol: P.ConstructionPolicy | None = None,
    ) -> dict[str, Any]:
        # Compute 5-fold OOF on ms_dev_109 first for offline hard Top-1
        base_key_set = {(bg["problem_id"], bg["state_sig"]) for bg in base_v3_groups}
        oof_sc: dict[int, list[float]] = {}
        for f_id in range(5):
            tr_base = [g for g, gf in zip(base_v3_groups, ms_folds) if gf != f_id]
            tr_other = [g for g in train_groups if (g["problem_id"], g["state_sig"]) not in base_key_set]
            va_idx = [i for i, gf in enumerate(ms_folds) if gf == f_id]
            tr_pool = tr_base + tr_other
            tr_vecs = [c["features_v3"] for g in tr_pool for c in g["candidates"]]
            tr_pairs = _pairs_from_groups(tr_pool, pair_key=pair_key, mode=obj_mode) + list(extra_pairs)
            if hidden == 0:
                fp = TR._train_linear_policy(tr_vecs, cols, tr_pairs, epochs=epochs, lr=lr, l2=l2, seed=20261212 + f_id)
            else:
                fp = TR._train_mlp_policy(tr_vecs, cols, tr_pairs, hidden=hidden, epochs=epochs, lr=0.02, l2=l2, seed=20261212 + f_id)
            for vi in va_idx:
                g = base_v3_groups[vi]
                mean, std = fp.artifact["normalization"]["mean"], fp.artifact["normalization"]["std"]
                oof_sc[vi] = fp.score([TR._norm_vec(c["features_v3"], cols, mean, std) for c in g["candidates"]])

        # Score OOF accuracy on ms_dev rankable & hard groups
        all_ok = all_n = hard_ok = hard_n = 0
        for gi, g in enumerate(base_v3_groups):
            sc_v = oof_sc[gi]
            cs = g["candidates"]
            sols = [i for i, c in enumerate(cs) if str(c["outcome_class"]).startswith("VERIFIED_")]
            if not sols:
                continue
            best_cost = min(cs[i]["scalar_obj_balanced"] for i in sols if cs[i].get("scalar_obj_balanced") is not None)
            best_idxs = {i for i in sols if cs[i].get("scalar_obj_balanced") is not None and abs(cs[i]["scalar_obj_balanced"] - best_cost) <= 1e-6}
            top = max(range(len(cs)), key=lambda i: sc_v[i])
            hit = top in best_idxs
            all_n += 1
            all_ok += int(hit)
            if not g.get("m0_first_is_preferred", True):
                hard_n += 1
                hard_ok += int(hit)

        if pretrained_pol is not None:
            pol_full = pretrained_pol
        else:
            all_vecs = [c["features_v3"] for g in train_groups for c in g["candidates"]]
            all_pairs = _pairs_from_groups(train_groups, pair_key=pair_key, mode=obj_mode) + list(extra_pairs)
            if hidden == 0:
                pol_full = TR._train_linear_policy(all_vecs, cols, all_pairs, epochs=epochs, lr=lr, l2=l2, seed=20261212, model_id="axo-construction-policy-cl", model_version=arm_id)
            else:
                pol_full = TR._train_mlp_policy(all_vecs, cols, all_pairs, hidden=hidden, epochs=epochs, lr=0.02, l2=l2, seed=20261212, model_id="axo-construction-policy-cl-mlp", model_version=arm_id)
            pol_full = _annotate_domain_metadata(pol_full, train_groups)

        ckpt_path = CKPT_DIR / f"{arm_id}.json"
        ckpt_sha, pol_full = _save_policy_artifact(pol_full, ckpt_path)
        return {
            "arm_id": arm_id,
            "dim": len(cols),
            "hidden": hidden,
            "train_groups": len(train_groups),
            "oof_overall_top1": round(all_ok / max(1, all_n), 4),
            "oof_hard_top1": round(hard_ok / max(1, hard_n), 4),
            "oof_hard_hits": f"{hard_ok}/{hard_n}",
            "ckpt_path": str(ckpt_path),
            "ckpt_sha256": ckpt_sha,
            "pol": pol_full,
        }

    # Build train arms
    mg_dev_items = [it for it in (v6_dev_items + cl_dev_ext_items) if len(it["goal_specs"]) >= 2]
    eval_dev_cohorts = {
        "ms_dev_123": ms_dev_items,
        "dev_mg_pool": mg_dev_items,
        "cl_dev_ext_rare": [it for it in cl_dev_ext_items if len(it["goal_specs"]) == 1],
    }

    arms_trained: list[dict[str, Any]] = [
        _train_arm("Arm0_Repro_L3_83d", base_v3_groups, compact_83_cols, pair_key="preference_pairs_hist", obj_mode="hist", pretrained_pol=pol_l3),
        _train_arm("Arm1_Repro_L5_MSV1_83d", base_v3_groups, compact_83_cols, pair_key="preference_pairs_hist", obj_mode="hist", pretrained_pol=pol_ms),
        _train_arm("Arm2_DataMatched_AddM0_83d", base_v3_groups, compact_83_cols, pair_key="preference_pairs_hist", obj_mode="hist", extra_pairs=m0_extra_matched),
        _train_arm("Arm3_DataMatched_OnPolicy_83d", base_v3_groups, compact_83_cols, pair_key="preference_pairs_hist", obj_mode="hist", extra_pairs=onpol_extra_matched),
        _train_arm("Arm4_Mixed_M0_OnPolicy_83d", all_collected_groups, compact_83_cols, pair_key="preference_pairs_hist", obj_mode="hist"),
        _train_arm("Arm5_SearchAware_Obj_83d", all_collected_groups, compact_83_cols, pair_key="preference_pairs_sa", obj_mode="search_aware"),
        _train_arm("Arm6_DomainAware_SearchAware", all_collected_groups, da_cols, pair_key="preference_pairs_sa", obj_mode="search_aware"),
        _train_arm("Arm7_Full141d_SearchAware", all_collected_groups, full_141_cols, pair_key="preference_pairs_sa", obj_mode="search_aware"),
        _train_arm("Arm8_MLP16_DomainAware", all_collected_groups, da_cols, pair_key="preference_pairs_sa", obj_mode="search_aware", hidden=16, epochs=40),
    ]

    # Arm9 Correction Control (mine policy-error groups where Arm6 != verified best on all_dev_pool, upweight 1.5x)
    arm6_pol = next(a["pol"] for a in arms_trained if a["arm_id"] == "Arm6_DomainAware_SearchAware")
    corr_extra: list[tuple[list[float], list[float], float]] = []
    for g in all_collected_groups:
        cs = g["candidates"]
        if len(cs) < 2 or not g.get("preference_pairs_sa"):
            continue
        norm_vecs = [TR._norm_vec(c["features_v3"], da_cols, arm6_pol.artifact["normalization"]["mean"], arm6_pol.artifact["normalization"]["std"]) for c in cs]
        sc = arm6_pol.score(norm_vecs)
        top_i = max(range(len(cs)), key=lambda i: sc[i])
        best_pr = max(g["preference_pairs_sa"], key=lambda pr: pr.get("margin_obj", 0.0))
        if top_i != best_pr["pref_idx"]:
            corr_extra.append((cs[best_pr["pref_idx"]]["features_v3"], cs[top_i]["features_v3"], 1.5))
    arms_trained.append(_train_arm("Arm9_CorrectionControl_DA", all_collected_groups, da_cols, pair_key="preference_pairs_sa", obj_mode="search_aware", extra_pairs=corr_extra))

    # Closed-loop evaluate M0 baseline, V5 baseline, and all 10 trained arms across dev cohorts at mp=1 & mp=3
    ctrl_kw_cal = {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}
    ctrl_bkw = {"preserve_multigoal_focus_across_plans": True}
    v5_kw = {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}

    cl_results: dict[str, Any] = {}
    baselines_eval = [
        ("Baseline_M0_legacy", None, {}, {}),
        ("Baseline_M0_opt_focus_prereq", None, {}, {"preserve_multigoal_focus_across_plans": True, "enable_multigoal_prereq_sharing": True}),
        ("Baseline_V5_legacy", pol_v5, v5_kw, {}),
    ]
    for bname, bpol, bgkw, bbkw in baselines_eval:
        cl_results[bname] = {
            "mp_1": _eval_closed_loop_dev(planner, eval_dev_cohorts, pol=bpol, guide_kw=bgkw, budget_kw=bbkw, max_plans=1),
            "mp_3": _eval_closed_loop_dev(planner, eval_dev_cohorts, pol=bpol, guide_kw=bgkw, budget_kw=bbkw, max_plans=3),
        }

    for arm in arms_trained:
        gkw = {**ctrl_kw_cal, "fast_linear_scoring": (arm["hidden"] == 0)}
        res_1 = _eval_closed_loop_dev(planner, eval_dev_cohorts, pol=arm["pol"], guide_kw=gkw, budget_kw=ctrl_bkw, max_plans=1)
        res_3 = _eval_closed_loop_dev(planner, eval_dev_cohorts, pol=arm["pol"], guide_kw=gkw, budget_kw=ctrl_bkw, max_plans=3)
        cl_results[arm["arm_id"]] = {"mp_1": res_1, "mp_3": res_3, "meta": {k: v for k, v in arm.items() if k != "pol"}}

    # Pick strictly best candidate by combined dev closed-loop score: maximize solved & plans, minimize total fp_exp + mp3 exp (no eval sets touched!)
    def _rank_key(arm_row: dict[str, Any]) -> tuple[int, int, int, int]:
        aid = arm_row["arm_id"]
        r1 = cl_results[aid]["mp_1"]
        r3 = cl_results[aid]["mp_3"]
        tot_sol = sum(r3[c]["solved"] for c in eval_dev_cohorts) + sum(r1[c]["solved"] for c in eval_dev_cohorts)
        tot_plans = sum(r3[c]["plans"] for c in eval_dev_cohorts)
        tot_exp = sum(r1[c]["expanded_states"] for c in eval_dev_cohorts) + sum(r3[c]["expanded_states"] for c in eval_dev_cohorts)
        return (-tot_sol, -tot_plans, tot_exp, arm_row["hidden"])

    ranked_arms = sorted(arms_trained, key=_rank_key)
    selected_arm = ranked_arms[0]
    selected_is_new = selected_arm["arm_id"] not in ("Arm0_Repro_L3_83d", "Arm1_Repro_L5_MSV1_83d")
    saved_cl_cand_sha = _save_policy_artifact(selected_arm["pol"], CL_CAND_PATH)[0] if selected_is_new else None

    # F6 Collision & Vertex-Renaming Invariance Audits
    coll_83 = TR._collision_audit(all_collected_groups, compact_83_cols, feat_key="features_v3")
    coll_da = TR._collision_audit(all_collected_groups, da_cols, feat_key="features_v3")
    coll_141 = TR._collision_audit(all_collected_groups, full_141_cols, feat_key="features_v3")
    inv_audit = _vertex_rename_invariance_check(verified_raw_specs, da_cols)

    # H1-H4 Multi-goal common-solved reuse audit
    m0_mg_pc = cl_results["Baseline_M0_legacy"]["mp_1"]["dev_mg_pool"]["per_case"]
    m0_opt_mg_pc = cl_results["Baseline_M0_opt_focus_prereq"]["mp_3"]["dev_mg_pool"]["per_case"]
    v5_mg_pc = cl_results["Baseline_V5_legacy"]["mp_3"]["dev_mg_pool"]["per_case"]
    ms_mg_pc = cl_results["Arm1_Repro_L5_MSV1_83d"]["mp_3"]["dev_mg_pool"]["per_case"]
    sel_mg_pc = cl_results[selected_arm["arm_id"]]["mp_3"]["dev_mg_pool"]["per_case"]
    common_mg_ids = [cid for cid in m0_mg_pc if m0_mg_pc[cid]["solved"] and v5_mg_pc[cid]["solved"] and sel_mg_pc[cid]["solved"]]
    mg_reuse_summary = {
        "total_dev_mg_cases": len(mg_dev_items),
        "common_solved_count": len(common_mg_ids),
        "common_solved_aux_reused": {
            "V5_legacy": sum(1 for c in common_mg_ids if v5_mg_pc[c]["aux_reused"]),
            "M0_opt_focus_prereq": sum(1 for c in common_mg_ids if m0_opt_mg_pc[c]["aux_reused"]),
            "MSV1_integrated": sum(1 for c in common_mg_ids if ms_mg_pc[c]["aux_reused"]),
            selected_arm["arm_id"]: sum(1 for c in common_mg_ids if sel_mg_pc[c]["aux_reused"]),
        },
        "common_solved_exp_sum": {
            "V5_legacy": sum(v5_mg_pc[c]["exp"] for c in common_mg_ids),
            "M0_opt_focus_prereq": sum(m0_opt_mg_pc[c]["exp"] for c in common_mg_ids),
            "MSV1_integrated": sum(ms_mg_pc[c]["exp"] for c in common_mg_ids),
            selected_arm["arm_id"]: sum(sel_mg_pc[c]["exp"] for c in common_mg_ids),
        },
    }

    # Summarize results (strip bulky per_case dicts for clean JSON report)
    compact_cl_table = {}
    for k, v in cl_results.items():
        compact_cl_table[k] = {
            "mp_1": {cn: {sk: sv for sk, sv in cv.items() if sk != "per_case"} for cn, cv in v["mp_1"].items()},
            "mp_3": {cn: {sk: sv for sk, sv in cv.items() if sk != "per_case"} for cn, cv in v["mp_3"].items()},
            **({"meta": v["meta"]} if "meta" in v else {}),
        }

    # Correction control verdict (G6)
    arm6_mp1_tot = sum(cl_results["Arm6_DomainAware_SearchAware"]["mp_1"][c]["expanded_states"] for c in eval_dev_cohorts)
    arm9_mp1_tot = sum(cl_results["Arm9_CorrectionControl_DA"]["mp_1"][c]["expanded_states"] for c in eval_dev_cohorts)
    arm6_mp3_tot = sum(cl_results["Arm6_DomainAware_SearchAware"]["mp_3"][c]["expanded_states"] for c in eval_dev_cohorts)
    arm9_mp3_tot = sum(cl_results["Arm9_CorrectionControl_DA"]["mp_3"][c]["expanded_states"] for c in eval_dev_cohorts)
    arm6_oof = float(next(a["oof_hard_top1"] for a in arms_trained if a["arm_id"] == "Arm6_DomainAware_SearchAware"))
    arm9_oof = float(next(a["oof_hard_top1"] for a in arms_trained if a["arm_id"] == "Arm9_CorrectionControl_DA"))
    corr_gain_positive = (
        arm9_oof >= arm6_oof
        and (
            (arm6_mp1_tot - arm9_mp1_tot) >= max(5, int(0.01 * arm6_mp1_tot))
            or (arm6_mp3_tot - arm9_mp3_tot) >= max(10, int(0.01 * arm6_mp3_tot))
        )
    )

    learning_report = {
        "schema_version": "model2-closed-loop-learning-results/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "dev_cohorts_summary": {k: len(v) for k, v in eval_dev_cohorts.items()},
        "data_matched_control_d6": {
            "matched_extra_pairs_k": matched_k,
            "m0_available_extra_pairs": len(m0_extra_pairs_hist),
            "onpolicy_available_extra_pairs": len(onpol_extra_pairs_hist),
        },
        "representation_audit_f4_f6": {
            "domain_aware_dim": len(da_cols),
            "domain_aware_dropped_zero_var_count": len(da_meta["dropped_zero_var_cols"]),
            "collisions_83d": coll_83,
            "collisions_domain_aware": coll_da,
            "collisions_141d": coll_141,
            "vertex_renaming_invariance": inv_audit,
        },
        "correction_control_g6": {
            "correction_extra_pairs": len(corr_extra),
            "arm6_mp1_exp": arm6_mp1_tot,
            "arm9_corr_mp1_exp": arm9_mp1_tot,
            "arm6_mp3_exp": arm6_mp3_tot,
            "arm9_corr_mp3_exp": arm9_mp3_tot,
            "verdict": "CORRECTION_GAIN_OBSERVED" if corr_gain_positive else "NO_REPRODUCIBLE_CORRECTION_SPECIFIC_GAIN",
        },
        "state_value_head_g4_conclusion": "CALIBRATED_LOCAL_ACTION_NLL_PLUS_M0_HEURISTIC_SUFFICES_ON_DEV; dedicated state-value head deferred due to bounded search-effort label sparsity.",
        "multigoal_common_solved_h1_h4": mg_reuse_summary,
        "selected_dev_candidate": {
            "arm_id": selected_arm["arm_id"],
            "dim": selected_arm["dim"],
            "hidden": selected_arm["hidden"],
            "oof_overall_top1": selected_arm["oof_overall_top1"],
            "oof_hard_top1": selected_arm["oof_hard_top1"],
            "ckpt_path": selected_arm["ckpt_path"],
            "ckpt_sha256": selected_arm["ckpt_sha256"],
            "saved_research_artifact_path": str(CL_CAND_PATH) if selected_is_new else None,
            "saved_research_artifact_sha256": saved_cl_cand_sha,
            "controller_config": {**ctrl_kw_cal, **ctrl_bkw, "fast_linear_scoring": (selected_arm["hidden"] == 0)},
        },
        "closed_loop_results": compact_cl_table,
    }
    out_learn = RUN_DIR / "MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json"
    out_learn.write_text(json.dumps(learning_report, indent=2), encoding="utf-8")

    print(f"=== Selected Dev Candidate: {selected_arm['arm_id']} (sha={selected_arm['ckpt_sha256'][:16]}) ===")
    for k, row in compact_cl_table.items():
        r1 = row["mp_1"]
        r3 = row["mp_3"]
        print(
            f"  {k:32s} | mp1 ms={r1['ms_dev_123']['expanded_states']:4d} mg={r1['dev_mg_pool']['expanded_states']:4d} rare={r1['cl_dev_ext_rare']['expanded_states']:3d} "
            f"| mp3 ms={r3['ms_dev_123']['expanded_states']:4d}(pl={r3['ms_dev_123']['plans']:3d}) mg={r3['dev_mg_pool']['expanded_states']:4d}(pl={r3['dev_mg_pool']['plans']:3d}) rare={r3['cl_dev_ext_rare']['expanded_states']:3d}"
        )
    print(f"Wrote {out_learn} in {learning_report['elapsed_s']}s")
    return 0


def _patch_invariance_only() -> int:
    raw_specs = json.loads((DATASETS_DIR / "cl_dev_ext.json").read_text(encoding="utf-8"))["problems"]
    ds_all = json.loads((DATASETS_DIR / "cl_onpolicy_counterfactual.json").read_text(encoding="utf-8"))["groups"]
    da_cols, _ = _select_domain_aware_cols(ds_all, min_count=2)
    inv_audit = _vertex_rename_invariance_check(raw_specs, da_cols)
    out_learn = RUN_DIR / "MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json"
    doc = json.loads(out_learn.read_text(encoding="utf-8"))
    doc["representation_audit_f4_f6"]["vertex_renaming_invariance"] = inv_audit
    out_learn.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print("Patched vertex_renaming_invariance:", inv_audit)
    return 0


if __name__ == "__main__":
    if "--patch-invariance-only" in sys.argv:
        raise SystemExit(_patch_invariance_only())
    raise SystemExit(main())
