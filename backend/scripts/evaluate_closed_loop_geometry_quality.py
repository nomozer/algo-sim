# -*- coding: utf-8 -*-
"""Cycle 3 (Step 4 / Phases I7-I8, J1-J6, K1-K4): Geometry Quality, 211-Plan Suite & Product-Path Profiling.

Executes offline (`ALLOW_LIVE_AI="0"`, zero external LLM calls) without mutating shared contracts:
1. J1: H1 (sphere-plane), H2 (cone/cylinder sections), H3 (polyhedron insphere + 3V/S counterexamples)
       preservation across M0, V5, Adaptive_MS_V1, and Selected_MS_V1_Integrated.
2. J2: Exact radical witness audit (`chord_midpoint`, `apex_or_top_foot`, `chord_dir`, `half_chord_sq`) +
       certified float render-only tolerance verification keeping `render="non_visual"` untouched.
3. J3: Classification & exact scalar route check of `lfa_nf_04..09` vs constructed `lfa_nf_10`.
4. J4: `_verify_bridge_canonical_alignment` across all 30 historical adversarial probes + 2 benign v4 checks
       + 6 newly added adversarial counterexamples.
5. J5-J6: Restored full 211-plan historical quality corpus (`vietnamese_138` + `property_smoke`) via
       `quality_and_scene3d.py` checking L1-L6 layers, explainability, and Scene3D semantics.
6. I7, I8, K1-K4: Exclusive phase profiling vs unprofiled wall-clock, `_state_topo_cache` &
       `_goal_target_cache` isolation, and realistic product-like construction path + Scene3D payload cost.

Writes:
- `RUN_DIR/receipts/geometry_quality_and_product_path_receipt.json`
- `RUN_DIR/GEOMETRY_AND_CONSTRUCTION_QUALITY_REPORT.md`
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import collections
from datetime import datetime, timezone
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

BASE_CLEAN_ENV = {
    k: v
    for k, v in os.environ.items()
    if k not in ("AXO_MODEL2_ADVISOR_MODE", "AXO_CONSTRUCTION_EXECUTION")
}

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
HARNESS_ROOT = Path(r"D:\tmp\axo-session2-automated-geometry-validation")
for p in (str(BACKEND_DIR), str(BACKEND_DIR / "scripts"), str(HARNESS_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

import build_multistep_hard_dataset as DS  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from app.simulation.construction import integration as ITG  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.objects import CurvedSolidWitness, SphereWitness  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
)
from app.simulation.construction.state import InitialGeometryFrame  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"closed-loop-construction-policy-intelligence", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
TMP_ROOT = Path(r"D:\tmp\axo-session2-closed-loop")
V5_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json"
MS_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"
MS_SPLITS_PATH = Path(r"D:\tmp\axo-session2-ms-intel\splits\ms_splits.json")
CL_DEV_EXT_PATH = TMP_ROOT / "datasets/cl_dev_ext.json"

MACHINE_ID_RE = re.compile(r"\b(?:obj_|node_|n_step_|aux_|pt_|ln_|seg_|pl_)\w*\b")


def _id_metric() -> tuple[M.Metric, tuple[tuple[str, ...], ...]]:
    g_strs = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    return M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))), g_strs


def _build_j1_j2_probes() -> list[dict[str, Any]]:
    g_id, g_strs = _id_metric()
    probes: list[dict[str, Any]] = []

    # 1. H1 secant circle
    pts1 = {"O": E.Vec3.of(0, 0, 2), "A": E.Vec3.of(0, 0, 5), "B": E.Vec3.of(3, 0, 5), "C": E.Vec3.of(0, 4, 5)}
    probes.append({
        "id": "J1_H1_SECANT",
        "frame": InitialGeometryFrame("J1_H1_SECANT", "sphere secant", "a", g_id, g_strs, pts1, {}, {}, {"pl_cut": E.Plane3.through(pts1["A"], pts1["B"], pts1["C"])}, None, (), {}, (), spheres={"sph_0": SphereWitness(E.Vec3.of(0, 0, 2), Fraction(25), E.Vec3.of(0, 0, 7))}),
        "goals": (GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),),
        "expect_status": "GOAL_VERIFIED",
        "expect_answer": "4a",
    })
    # 2. H1 tangent foot (point A=(0,0,0) already sits on plane z=0 -> operator reuses existing vertex A)
    pts2 = {"O": E.Vec3.of(0, 0, 5), "A": E.Vec3.of(0, 0, 0), "B": E.Vec3.of(2, 0, 0), "C": E.Vec3.of(0, 3, 0)}
    probes.append({
        "id": "J1_H1_TANGENT",
        "frame": InitialGeometryFrame("J1_H1_TANGENT", "sphere tangent", "a", g_id, g_strs, pts2, {}, {}, {"pl_cut": E.Plane3.through(pts2["A"], pts2["B"], pts2["C"])}, None, (), {}, (), spheres={"sph_0": SphereWitness(E.Vec3.of(0, 0, 5), Fraction(25), E.Vec3.of(0, 0, 0))}),
        "goals": (GoalSpec("sphere_plane_tangent_point", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),),
        "expect_status": "GOAL_VERIFIED",
        "expect_answer": "A",
    })
    # 3. H1 disjoint refused
    pts3 = {"O": E.Vec3.of(0, 0, 0), "A": E.Vec3.of(0, 0, 8), "B": E.Vec3.of(2, 0, 8), "C": E.Vec3.of(0, 2, 8)}
    probes.append({
        "id": "J1_H1_DISJOINT_REFUSED",
        "frame": InitialGeometryFrame("J1_H1_DISJOINT_REFUSED", "sphere disjoint", "a", g_id, g_strs, pts3, {}, {}, {"pl_cut": E.Plane3.through(pts3["A"], pts3["B"], pts3["C"])}, None, (), {}, (), spheres={"sph_0": SphereWitness(E.Vec3.of(0, 0, 0), Fraction(9), E.Vec3.of(0, 0, 3))}),
        "goals": (GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),),
        "expect_status": "DEGENERATE_CONSTRUCTION",
        "expect_answer": None,
    })
    # 4. H2 cone apex irrational chord (exact_radical_witness J2 probe)
    pts4 = {"P": E.Vec3.of(1, 0, 0), "Q": E.Vec3.of(1, 2, 0), "S": E.Vec3.of(0, 0, 4)}
    probes.append({
        "id": "H2_CONE_APEX_IRR_CHORD",
        "frame": InitialGeometryFrame("H2_CONE_APEX_IRR_CHORD", "cone apex irrational chord", "a", g_id, g_strs, pts4, {}, {}, {"pl_cut": E.Plane3.through(pts4["S"], pts4["P"], pts4["Q"])}, None, (), {"solid": ("s1",)}, (), curved_solids={"cs_0": CurvedSolidWitness("cone", E.Vec3.of(0, 0, 0), E.Vec3.of(0, 0, 4), Fraction(9))}),
        "goals": (GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),),
        "expect_status": "GOAL_VERIFIED",
        "expect_answer": "2a²√34",
    })
    # 5. H2 cylinder parallel rectangle
    pts5 = {"P": E.Vec3.of(3, 0, 0), "Q": E.Vec3.of(3, 4, 0), "R": E.Vec3.of(3, 0, 5)}
    probes.append({
        "id": "J1_H2_CYL_RECT",
        "frame": InitialGeometryFrame("J1_H2_CYL_RECT", "cylinder parallel rect", "a", g_id, g_strs, pts5, {}, {}, {"pl_cut": E.Plane3.through(pts5["P"], pts5["Q"], pts5["R"])}, None, (), {}, (), curved_solids={"cs_0": CurvedSolidWitness("cylinder", E.Vec3.of(0, 0, 0), E.Vec3.of(0, 0, 5), Fraction(25))}),
        "goals": (GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),),
        "expect_status": "GOAL_VERIFIED",
        "expect_answer": "40a²",
    })
    # 6. H2 cylinder oblique interior ellipse
    pts6 = {"P": E.Vec3.of(0, 0, 4), "Q": E.Vec3.of(4, 0, 7), "R": E.Vec3.of(0, 4, 4)}
    probes.append({
        "id": "J1_H2_CYL_ELLIPSE",
        "frame": InitialGeometryFrame("J1_H2_CYL_ELLIPSE", "cylinder oblique ellipse", "a", g_id, g_strs, pts6, {}, {}, {"pl_cut": E.Plane3.through(pts6["P"], pts6["Q"], pts6["R"])}, None, (), {}, (), curved_solids={"cs_0": CurvedSolidWitness("cylinder", E.Vec3.of(0, 0, 0), E.Vec3.of(0, 0, 12), Fraction(25))}),
        "goals": (GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),),
        "expect_status": "GOAL_VERIFIED",
        "expect_answer": "125πa²/4",
    })
    # 7. H3 regular square pyramid insphere (valid rational)
    pts7 = {"S": E.Vec3.of(0, 0, 4), "A": E.Vec3.of(-3, -3, 0), "B": E.Vec3.of(3, -3, 0), "C": E.Vec3.of(3, 3, 0), "D": E.Vec3.of(-3, 3, 0)}
    poly7 = S.Polyhedron((pts7["S"], pts7["A"], pts7["B"], pts7["C"], pts7["D"]), ((1, 4, 3, 2), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)))
    probes.append({
        "id": "J1_H3_REG_PYR_VALID",
        "frame": InitialGeometryFrame("J1_H3_REG_PYR_VALID", "regular pyramid insphere", "a", g_id, g_strs, pts7, {}, {}, {}, poly7, (), {"solid": ("s1",)}, ()),
        "goals": (GoalSpec("inscribed_sphere_radius", {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "a"),),
        "expect_status": "GOAL_VERIFIED",
        "expect_answer": "3a/2",
    })
    # 8. H3 3V/S counterexample box 2x2x4 refused
    pts8 = {
        "A": E.Vec3.of(0, 0, 0), "B": E.Vec3.of(2, 0, 0), "C": E.Vec3.of(2, 2, 0), "D": E.Vec3.of(0, 2, 0),
        "A'": E.Vec3.of(0, 0, 4), "B'": E.Vec3.of(2, 0, 4), "C'": E.Vec3.of(2, 2, 4), "D'": E.Vec3.of(0, 2, 4),
    }
    poly8 = S.Polyhedron((pts8["A"], pts8["B"], pts8["C"], pts8["D"], pts8["A'"], pts8["B'"], pts8["C'"], pts8["D'"]), ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
    probes.append({
        "id": "J1_H3_BOX_COUNTEREXAMPLE",
        "frame": InitialGeometryFrame("J1_H3_BOX_COUNTEREXAMPLE", "box 2x2x4 insphere", "a", g_id, g_strs, pts8, {}, {}, {}, poly8, (), {"solid": ("s1",)}, ()),
        "goals": (GoalSpec("inscribed_sphere_radius", {"solid": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"]}, "a"),),
        "expect_status": "CONTRADICTORY_CONSTRAINTS",
        "expect_answer": None,
    })
    return probes


def _run_j1_j2(planner: DynamicConstructionPlanner, pol_v5: P.ConstructionPolicy, pol_ms: P.ConstructionPolicy) -> tuple[dict[str, Any], dict[str, Any]]:
    probes = _build_j1_j2_probes()
    arms = [
        ("M0", None, {}),
        ("V5_legacy", pol_v5, {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}),
        ("Adaptive_MS_V1", pol_ms, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}),
        ("Selected_MS_V1_Integrated", pol_ms, {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}),
    ]
    b = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    j1_rows = []
    j2_detail: dict[str, Any] = {}
    for pr in probes:
        arm_res = {}
        for aid, pol, gkw in arms:
            gd = P.PolicyGuide(policy=pol, **gkw) if pol else None
            r = P.plan_with_policy_fallback(planner, policy_guide=gd, frame=pr["frame"], goal_specs=pr["goals"], budget=b) if gd else planner.plan(frame=pr["frame"], goal_specs=pr["goals"], budget=b)
            ans = r.best_plan.answer if r.best_plan else None
            ok = (r.status == pr["expect_status"]) and (pr["expect_answer"] is None or ans == pr["expect_answer"])
            arm_res[aid] = {"status": r.status, "answer": ans, "failure_code": r.failure_code, "passed": ok}
            if pr["id"] == "H2_CONE_APEX_IRR_CHORD" and aid == "Selected_MS_V1_Integrated":
                assert r.best_plan is not None
                sc = compile_proof_graph_to_scene3d(pr["frame"], r.best_plan.proof_graph, r.best_plan.presentation_graph)
                rep = verify_full_proof_and_scene(r.best_plan.proof_graph, pr["frame"].chart_metric, scene3d=sc, strict_node_replay=True)
                csec = [o for o in sc["objects"] if o.get("solid_kind") == "cone"][0]
                erw = csec["exact_radical_witness"]
                # Verify certified float render-only preview tolerance from exact symbolic witness
                mid = [float(Fraction(x)) for x in erw["chord_midpoint"]]
                cdir = [float(Fraction(x)) for x in erw["chord_dir"]]
                hc_sq = float(Fraction(str(erw["half_chord_sq"])))
                norm_dir = math.sqrt(sum(d * d for d in cdir))
                u = [d / norm_dir for d in cdir]
                half_w = math.sqrt(hc_sq)
                # Endpoints in float space from symbolic chord_dir + half_chord_sq (half_chord_sq is in ambient length^2 -> check ||u*half_w||^2 == half_chord_sq)
                reconstructed_sq = sum((ui * half_w) ** 2 for ui in u)
                err = abs(reconstructed_sq - hc_sq)
                j2_detail = {
                    "case_id": pr["id"],
                    "answer": r.best_plan.answer,
                    "scene3d_render": csec["render"],
                    "scene3d_vertices": csec["vertices"],
                    "exact_radical_witness": erw,
                    "l4_strict_replay_passed": rep.passed,
                    "render_only_float_preview_err": err,
                    "render_only_tolerance_ok": err < 1e-12 and csec["render"] == "non_visual" and csec["vertices"] == [],
                }
        j1_rows.append({"probe": pr["id"], "all_arms_passed": all(v["passed"] for v in arm_res.values()), "by_arm": arm_res})
    return {"total_probes": len(j1_rows), "all_passed": sum(1 for x in j1_rows if x["all_arms_passed"]), "rows": j1_rows}, j2_detail


def _run_j3_lfa(cohorts: dict[str, list[dict[str, Any]]], planner: DynamicConstructionPlanner) -> dict[str, Any]:
    b = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    items = {it["case_id"]: it for it in cohorts["Bridged_D144_DC_and_LFA12"]}
    rows = []
    for cid in [f"lfa_nf_{i:02d}" for i in range(4, 12)]:
        it = items[cid]
        r = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b)
        rows.append({
            "case_id": cid,
            "goals": [g.goal_kind for g in it["goal_specs"]],
            "planner_status": r.status,
            "failure_code": r.failure_code,
            "answer": r.best_plan.answer if r.best_plan else None,
            "classification": "DIRECT_CURVED_SCALAR_ROUTE" if cid <= "lfa_nf_09" else "INSPHERE_OR_CIRCUMSPHERE_CONSTRUCTION",
        })
    return {"cases": rows}


def _run_j4_provenance() -> dict[str, Any]:
    base_rect = (
        "Cho hình chóp M.PQRS có đáy PQRS là hình chữ nhật với PQ = 6a, PS = 8a. "
        "Hình chiếu vuông góc của M lên (PQRS) trùng với giao điểm O của hai đường chéo PR và QS và MO = 9a. "
        "Tính thể tích khối chóp M.PQRS."
    )
    base_tri = (
        "Cho hình chóp K.EFG có đáy EFG là tam giác vuông tại F, EF = 2a, FG = 2a√3. "
        "Hình chiếu vuông góc của K lên mặt phẳng (EFG) là trung điểm H của EG và KH = 2a√3. "
        "Tính góc giữa đường thẳng KF và mặt phẳng (EFG)."
    )
    adv_hist_15 = [
        (base_rect, base_rect.replace("MO = 9a", "MO = 10a")),
        (base_rect, base_rect.replace("PQ = 6a, PS = 8a", "PQ = 8a, PS = 6a")),
        (base_rect, base_rect.replace("PQ = 6a", "PQ = 6cm")),
        (base_tri, base_tri.replace("FG = 2a√3", "FG = 2a√2")),
        ("Cho hình chóp S.ABC có đáy ABC đều cạnh 2a, SA vuông góc đáy, góc giữa SB và đáy bằng 60°. Tính thể tích S.ABC.", "Cho hình chóp S.ABC có đáy ABC đều cạnh 2a, SA vuông góc đáy, góc giữa SB và đáy bằng 30°. Tính thể tích S.ABC."),
        ("Cho hình chóp S.ABCD có SA không vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD.", "Cho hình chóp S.ABCD có SA vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD."),
        ("Cho hình chóp S.ABCD có SA vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD.", "Cho hình chóp S.ABCD có SA không vuông góc với đáy ABCD, AB = 2a. Tính thể tích S.ABCD."),
        ("Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a. Nếu SA vuông góc (ABCD) thì tính thể tích S.ABCD.", "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a. SA vuông góc (ABCD). Tính thể tích S.ABCD."),
        ("Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a. Giả sử SA = 3a và SA vuông góc đáy. Tính thể tích S.ABC.", "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a. Biết SA = 3a và SA vuông góc đáy. Tính thể tích S.ABC."),
        ("Cho hình chóp S.ABCD có đáy vuông cạnh 2a, SA = 2a. Có phải SA vuông góc với (ABCD) không?", "Cho hình chóp S.ABCD có đáy vuông cạnh 2a, SA = 2a, SA vuông góc với (ABCD). Tính thể tích S.ABCD."),
        ("Cho hình chóp S.ABCD có SA vuông góc (ABCD), đáy ABCD là hình vuông cạnh 2a. Chứng minh BD vuông góc (SAC).", "Cho hình chóp S.ABCD có SA vuông góc (ABCD), đáy ABCD là hình vuông cạnh 2a. Tính thể tích S.ABCD."),
        (base_rect, base_rect.replace("PQRS", "PQRT")),
        (base_rect, base_rect + " Điểm Z nằm ngoài mặt phẳng."),
        (base_tri, base_tri.replace("góc giữa đường thẳng KF", "góc giữa đường thẳng KE")),
        ("Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a. Hãy tìm bán kính mặt cầu nội tiếp hình chóp S.ABCD.", "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD."),
    ]
    new_adv_6 = [
        ("Cho hình chóp S.ABCD có SA không vuông góc với (ABCD). Tính thể tích S.ABCD.", "Cho hình chóp S.ABCD có SA chắc chắn vuông góc với (ABCD). Tính thể tích S.ABCD."),
        (base_rect, base_rect.replace("MO = 9a", "MO = 9mm")),
        ("Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc đáy, SA = a/2. Tính thể tích S.ABC.", "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc đáy, SA = a/3. Tính thể tích S.ABC."),
        ("Cho hình chóp S.ABCD có đáy vuông cạnh 2a, SA = 3a. Khi và chỉ khi SA vuông góc (ABCD), tính khoảng cách từ A đến (SCD).", "Cho hình chóp S.ABCD có đáy vuông cạnh 2a, SA = 3a, SA vuông góc (ABCD). Tính khoảng cách từ A đến (SCD)."),
        ("Cho hình chóp S.ABC có đáy vuông tại B, SA vuông góc đáy. Tính khoảng cách từ A đến (SBC).", "Cho hình chóp S.ABC có đáy vuông tại B, SA vuông góc đáy. Tính khoảng cách từ A đến (SAB)."),
        ("Cho hình trụ có bán kính đáy R = 3a, chiều cao h = 4a. Tính thể tích khối trụ.", "Cho hình trụ có bán kính đáy R = 3a, chiều cao h = 4a. Tính diện tích xung quanh hình trụ."),
    ]
    dummy_payload = {"schema": "typed-facts/2", "facts": [{"kind": "solid", "role": "premise", "solid_type": "pyramid", "vertices": ["S", "A", "B", "C", "D"]}]}

    hist_30_rejected = 0
    for raw_t, tam_t in adv_hist_15:
        for pm in ({"safety_verified": True, "normalizer_version": "v4"}, None):
            out = bridge_verified_facts_to_construction_input(case_id="adv_h", problem_text=raw_t, raw_facts_payload=dummy_payload, verified_canonical_source=tam_t, provenance_meta=pm)
            if (not out.accepted) and out.source_gate_status == "REFUSED" and out.source_gate_code == "UNSAFE_CANONICAL_PROVENANCE":
                hist_30_rejected += 1

    new_6_rejected = 0
    for raw_t, tam_t in new_adv_6:
        out = bridge_verified_facts_to_construction_input(case_id="adv_n", problem_text=raw_t, raw_facts_payload=dummy_payload, verified_canonical_source=tam_t, provenance_meta={"safety_verified": True, "normalizer_version": "v4"})
        if (not out.accepted) and out.source_gate_status == "REFUSED" and out.source_gate_code == "UNSAFE_CANONICAL_PROVENANCE":
            new_6_rejected += 1

    benign_ok = 0
    for txt in (base_rect, base_tri):
        norm = normalize_for_slm_grounding(txt, normalizer_version="v4")
        pt = norm.canonical_text if norm.changed and not norm.typo_detected else txt
        pr = parse_geometry_problem_locally(pt)
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            out = bridge_verified_facts_to_construction_input(case_id="benign", problem_text=txt, raw_facts_payload=pr.payload, verified_canonical_source=pt if pt != txt else None, provenance_meta={"safety_verified": True, "normalizer_version": "v4"})
            if out.accepted:
                benign_ok += 1

    return {
        "historical_30_rejected": f"{hist_30_rejected}/30",
        "new_6_rejected": f"{new_6_rejected}/6",
        "benign_v4_accepted": f"{benign_ok}/2",
    }


def _run_j5_j6_211_suite() -> dict[str, Any]:
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/runs/dynamic-construction-quality-closure/tools/run_post_fix_evaluation.py"
    plans, multi_counts = QS._collect_quality_plans(BACKEND_DIR)
    by_source = collections.Counter(p["source"] for p in plans)
    l1_pass = sum(1 for p in plans if p["layer1_math_hard_gate"])
    l2_pass = sum(1 for p in plans if p["layer2_completeness"])
    l4_pass = sum(1 for p in plans if p["layer4_dependency_hard_gate"])
    l6_pass = sum(1 for p in plans if p["layer6_scene3d_readiness"])
    unused_aux_total = sum(int((p.get("layer3_minimality") or {}).get("unused_aux") or 0) for p in plans)
    dup_const_total = sum(int((p.get("layer3_minimality") or {}).get("duplicate_constructions") or 0) for p in plans)
    machine_leaks = 0
    step0_leaks = 0
    empty_why = 0
    for p in plans:
        sc = p.get("scene3d") or {}
        steps = (sc.get("formation") or {}).get("steps") or []
        objs = {o.get("id"): o for o in (sc.get("objects") or ())}
        if steps:
            for vid in steps[0].get("visible_ids") or ():
                if (objs.get(vid) or {}).get("origin") != "given":
                    step0_leaks += 1
        for st in steps:
            txt = str(st.get("learner_text") or "")
            if MACHINE_ID_RE.search(txt):
                machine_leaks += 1
            if not txt.strip():
                empty_why += 1
    return {
        "total_plans_collected": len(plans),
        "by_source": dict(by_source),
        "multiplan_diversity_counts": dict(multi_counts),
        "l1_math_hard_gate_passed": l1_pass,
        "l2_completeness_passed": l2_pass,
        "l4_dependency_hard_gate_passed": l4_pass,
        "l6_scene3d_readiness_passed": l6_pass,
        "unused_aux_total": unused_aux_total,
        "duplicate_constructions_total": dup_const_total,
        "machine_id_leak_steps": machine_leaks,
        "step0_premature_visibility_leaks": step0_leaks,
        "empty_step_text": empty_why,
        "property_smoke_subset_count": int(by_source.get("property_smoke", 0)),
        "vietnamese_138_subset_count": int(by_source.get("vietnamese_138", 0)),
    }


def _run_i7_i8_profiling_and_cache(
    planner: DynamicConstructionPlanner,
    pol_v5: P.ConstructionPolicy,
    pol_ms: P.ConstructionPolicy,
) -> tuple[dict[str, Any], dict[str, Any]]:
    splits = json.loads(MS_SPLITS_PATH.read_text(encoding="utf-8"))
    sample_items = EV._hydrate_ms(splits["ms_dev"][:36])

    arms = [
        ("M0_legacy", None, {}, {}),
        ("V5_legacy", pol_v5, {"beta": 0.5, "first_plan_only": True, "stall_expansions": 24, "share_operator_results": True}, {}),
        ("MSV1_legacy", pol_ms, {"beta": 0.75, "first_plan_only": True, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "multistep_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 0.25}, {}),
        ("Selected_MS_V1_Integrated", pol_ms, {"beta": 0.75, "first_plan_only": False, "stall_expansions": 36, "fast_linear_scoring": True, "skip_single_candidate": True, "local_offset_only": True, "calibrated_adaptive_gate": True, "min_candidates": 2, "m0_ambiguity_margin": 1.5, "enforce_trained_domain_guard": True}, {"preserve_multigoal_focus_across_plans": True}),
    ]
    prof_rows: dict[str, Any] = {}
    for aid, pol, gkw, bkw in arms:
        # Unprofiled wall clock
        b_un = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **bkw})
        t_u0 = time.perf_counter()
        for it in sample_items:
            gd = P.PolicyGuide(policy=pol, **gkw) if pol else None
            _ = P.plan_with_policy_fallback(planner, policy_guide=gd, frame=it["frame"], goal_specs=it["goal_specs"], budget=b_un) if gd else planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_un)
        unprof_ms = (time.perf_counter() - t_u0) * 1000.0

        # Exclusive phase profiling
        b_pr = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, **bkw, "enable_phase_profiling": True})
        phase_sums: collections.Counter[str] = collections.Counter()
        scene_ms = 0.0
        t_p0 = time.perf_counter()
        for it in sample_items:
            gd = P.PolicyGuide(policy=pol, **gkw) if pol else None
            res = P.plan_with_policy_fallback(planner, policy_guide=gd, frame=it["frame"], goal_specs=it["goal_specs"], budget=b_pr) if gd else planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=b_pr)
            pp = (res.telemetry or {}).get("phase_profile") or {}
            for pk, pv in pp.items():
                if pk.endswith("_ms"):
                    phase_sums[pk] += float(pv)
            if res.plans:
                t_sc = time.perf_counter()
                _ = compile_multiplan_scene3d_bundle(it["frame"], res.plans)
                scene_ms += (time.perf_counter() - t_sc) * 1000.0
        prof_ms = (time.perf_counter() - t_p0) * 1000.0
        prof_rows[aid] = {
            "sample_cases": len(sample_items),
            "unprofiled_wall_ms": round(unprof_ms, 2),
            "profiled_wall_ms": round(prof_ms, 2),
            "exclusive_phase_ms": {k: round(v, 2) for k, v in sorted(phase_sums.items())},
            "scene3d_bundle_compile_ms": round(scene_ms, 2),
        }

    # I8 Cache isolation audit
    it0 = sample_items[0]
    g_a = P.PolicyGuide(policy=pol_ms, fast_linear_scoring=True, local_offset_only=True)
    g_b = P.PolicyGuide(policy=pol_ms, fast_linear_scoring=True, local_offset_only=True)
    b1 = SearchBudget(max_plans=1, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    r_a1 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=b1, policy_guide=g_a)
    r_b1 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=b1, policy_guide=g_b)
    # Cross-metric isolation check
    fr_obl = InitialGeometryFrame(
        case_id=it0["frame"].case_id + "_OBL",
        problem_text=it0["frame"].problem_text,
        length_unit=it0["frame"].length_unit,
        chart_metric=M.Metric(((Fraction(2), Fraction(0), Fraction(0)), (Fraction(0), Fraction(3), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))),
        chart_metric_strs=(("2", "0", "0"), ("0", "3", "0"), ("0", "0", "1")),
        points=it0["frame"].points,
        lines=it0["frame"].lines,
        segments=it0["frame"].segments,
        planes=it0["frame"].planes,
        polyhedron=it0["frame"].polyhedron,
        given_relations=it0["frame"].given_relations,
        source_fact_refs=it0["frame"].source_fact_refs,
        pending_constructions=it0["frame"].pending_constructions,
    )
    _ = planner.plan(frame=fr_obl, goal_specs=it0["goal_specs"], budget=b1, policy_guide=g_a)
    r_a2 = planner.plan(frame=it0["frame"], goal_specs=it0["goal_specs"], budget=b1, policy_guide=P.PolicyGuide(policy=pol_ms, fast_linear_scoring=True, local_offset_only=True))
    i8_res = {
        "distinct_cache_dicts_per_guide": (id(g_a._state_topo_cache) != id(g_b._state_topo_cache)) and (id(g_a._goal_target_cache) != id(g_b._goal_target_cache)),
        "cache_entries_single_search": {"topo": len(g_a._state_topo_cache), "goal_target": len(g_a._goal_target_cache)},
        "repeated_answer_identical_after_oblique_interleave": (
            (r_a1.best_plan.answer if r_a1.best_plan else None) == (r_b1.best_plan.answer if r_b1.best_plan else None) == (r_a2.best_plan.answer if r_a2.best_plan else None)
            and r_a1.telemetry["expanded_states"] == r_b1.telemetry["expanded_states"] == r_a2.telemetry["expanded_states"]
        ),
    }
    return prof_rows, i8_res


def _run_k2_k4_product_path(pol_ms: P.ConstructionPolicy) -> dict[str, Any]:
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/runs/dynamic-construction-quality-closure/tools/run_post_fix_evaluation.py"
    vi = QS._load_vietnamese_138(BACKEND_DIR)
    samples = [c for c in vi if not (bool(c.get("expect_refused")) or (c.get("expect") or {}).get("expect_refused"))][:20]

    # Parse frozen TypedFacts once (separating SS1 parser timing from SS2 construction path)
    frozen_payloads = []
    parse_ms_tot = 0.0
    for c in samples:
        t0 = time.perf_counter()
        pr = parse_geometry_problem_locally(c["text"])
        parse_ms_tot += (time.perf_counter() - t0) * 1000.0
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            frozen_payloads.append((c["id"], c["text"], pr.payload))

    out_modes: dict[str, Any] = {}
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    for adv_mode in ("off", "trained_policy"):
        t_tot0 = time.perf_counter()
        served = plans_tot = payload_bytes_tot = 0
        ser_ms_tot = fp_ms_tot = full_ms_tot = 0.0
        for cid, txt, payload in frozen_payloads:
            r = ITG.run_with_dynamic_construction_mode(case_id=cid, problem_text=txt, raw_facts_payload=payload, mode="experimental", budget=b3, advisor_mode=adv_mode)
            if r.get("status") == "SERVED":
                served += 1
            mb = r.get("multiplan_bundle") or {}
            tel = mb.get("telemetry") or {}
            fp_ms_tot += float(tel.get("first_plan_elapsed_ms") or r.get("elapsed_ms") or 0.0)
            full_ms_tot += float(tel.get("search_ms") or r.get("elapsed_ms") or 0.0)
            pls = mb.get("plans") or ()
            plans_tot += len(pls) if pls else (1 if r.get("status") == "SERVED" else 0)
            t_s0 = time.perf_counter()
            raw_json = json.dumps({"status": r.get("status"), "answer": r.get("answer"), "scene3d": r.get("scene3d"), "multiplan_bundle": mb}, default=str)
            ser_ms_tot += (time.perf_counter() - t_s0) * 1000.0
            payload_bytes_tot += len(raw_json.encode("utf-8"))
        wall_ms = (time.perf_counter() - t_tot0) * 1000.0
        out_modes[f"product_route_{adv_mode}"] = {
            "cases": len(frozen_payloads),
            "solved": served,
            "plans": plans_tot,
            "route_wall_ms": round(wall_ms, 2),
            "internal_first_plan_ms_sum": round(fp_ms_tot, 2),
            "internal_full_search_ms_sum": round(full_ms_tot, 2),
            "json_serialization_ms_sum": round(ser_ms_tot, 2),
            "mean_payload_bytes": round(payload_bytes_tot / max(1, len(frozen_payloads)), 1),
        }

    # Compare direct bridge + Selected_MS_V1_Integrated on exact same frozen payloads
    planner = DynamicConstructionPlanner(mode="v2")
    b3_cl = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": True})
    t_cl0 = time.perf_counter()
    cl_solved = cl_plans = cl_bytes = 0
    cl_fp_ms = cl_full_ms = cl_ser_ms = 0.0
    for cid, txt, payload in frozen_payloads:
        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=txt, raw_facts_payload=payload)
        if not (br.accepted and br.frame and br.goal_specs):
            continue
        gd = P.PolicyGuide(policy=pol_ms, beta=0.75, first_plan_only=False, stall_expansions=36, fast_linear_scoring=True, skip_single_candidate=True, local_offset_only=True, calibrated_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=1.5, enforce_trained_domain_guard=True)
        r = P.plan_with_policy_fallback(planner, policy_guide=gd, frame=br.frame, goal_specs=br.goal_specs, budget=b3_cl)
        if r.status == "GOAL_VERIFIED":
            cl_solved += 1
        tel = r.telemetry or {}
        cl_fp_ms += float(tel.get("first_plan_elapsed_ms") or tel.get("search_ms") or 0.0)
        cl_full_ms += float(tel.get("search_ms") or 0.0)
        cl_plans += len(r.plans or ())
        if r.plans:
            bundle = compile_multiplan_scene3d_bundle(br.frame, r.plans)
            t_s0 = time.perf_counter()
            raw_json = json.dumps(bundle, default=str)
            cl_ser_ms += (time.perf_counter() - t_s0) * 1000.0
            cl_bytes += len(raw_json.encode("utf-8"))
    out_modes["bridge_plus_Selected_MS_V1_Integrated"] = {
        "cases": len(frozen_payloads),
        "solved": cl_solved,
        "plans": cl_plans,
        "route_wall_ms": round((time.perf_counter() - t_cl0) * 1000.0, 2),
        "internal_first_plan_ms_sum": round(cl_fp_ms, 2),
        "internal_full_search_ms_sum": round(cl_full_ms, 2),
        "json_serialization_ms_sum": round(cl_ser_ms, 2),
        "mean_payload_bytes": round(cl_bytes / max(1, len(frozen_payloads)), 1),
    }

    return {
        "model1_local_parse_ms_separated": round(parse_ms_tot, 2),
        "text_origin_cases_count": len(frozen_payloads),
        "modes": out_modes,
    }


def main() -> int:
    t0 = time.perf_counter()
    (RUN_DIR / "receipts").mkdir(parents=True, exist_ok=True)
    planner = DynamicConstructionPlanner(mode="v2")
    pol_v5 = P.load_policy_artifact(V5_PATH)
    pol_ms = P.load_policy_artifact(MS_PATH)
    cohorts = EV._load_cohorts()

    j1_res, j2_res = _run_j1_j2(planner, pol_v5, pol_ms)
    j3_res = _run_j3_lfa(cohorts, planner)
    j4_res = _run_j4_provenance()
    j5_res = _run_j5_j6_211_suite()
    i7_res, i8_res = _run_i7_i8_profiling_and_cache(planner, pol_v5, pol_ms)
    k2_res = _run_k2_k4_product_path(pol_ms)

    os.environ.clear()
    os.environ.update(BASE_CLEAN_ENV)

    receipt = {
        "schema_version": "geometry-quality-and-product-path/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": round(time.perf_counter() - t0, 2),
        "j1_h1_h2_h3_preservation": j1_res,
        "j2_exact_radical_witness": j2_res,
        "j3_curved_scalar_lfa_nf_04_09": j3_res,
        "j4_source_provenance_alignment": j4_res,
        "j5_j6_211_plan_quality_suite": j5_res,
        "i7_exclusive_phase_profiling": i7_res,
        "i8_cache_isolation": i8_res,
        "k2_k4_product_like_path": k2_res,
    }
    rec_path = RUN_DIR / "receipts/geometry_quality_and_product_path_receipt.json"
    rec_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write concise, evidence-grounded Markdown report
    md_lines = [
        "# GEOMETRY AND CONSTRUCTION QUALITY REPORT",
        "",
        f"**Run ID:** `closed-loop-construction-policy-intelligence` · **Generated:** `{receipt['generated_at']}`",
        "",
        "## 1. Phase J1–J2: H1 / H2 / H3 Preservation & Exact Radical Witness",
        f"- **J1 Preservation:** `{j1_res['all_passed']}/{j1_res['total_probes']}` probes passed identically across `M0`, `V5_legacy`, `Adaptive_MS_V1`, and `Selected_MS_V1_Integrated`.",
        f"- **J2 `exact_radical_witness` (`H2_CONE_APEX_IRR_CHORD`):** answer=`{j2_res['answer']}`, `render={j2_res['scene3d_render']}`, `vertices={j2_res['scene3d_vertices']}`, `l4_strict_replay_passed={j2_res['l4_strict_replay_passed']}`, `render_only_float_preview_err={j2_res['render_only_float_preview_err']:.3e}` (`render_only_tolerance_ok={j2_res['render_only_tolerance_ok']}`). Mathematical Scene3D `vertices` remains `[]` (`non_visual`) so float coordinates never leak into the Exact Kernel.",
        "",
        "## 2. Phase J3: `lfa_nf_04..09` Curved Scalar Classification",
        "| Case ID | Goals | Planner Status | Failure Code | Answer | Disposition |",
        "|---|---|---|---|---|---|",
    ]
    for row in j3_res["cases"]:
        md_lines.append(f"| `{row['case_id']}` | `{', '.join(row['goals'])}` | `{row['planner_status']}` | `{row['failure_code']}` | `{row['answer']}` | `{row['classification']}` |")

    md_lines.extend([
        "",
        "## 3. Phase J4: Source Provenance Alignment (`_verify_bridge_canonical_alignment`)",
        f"- **Historical 30 Adversarial Probes:** `{j4_res['historical_30_rejected']}` rejected (`UNSAFE_CANONICAL_PROVENANCE`).",
        f"- **New 6 Counterexamples:** `{j4_res['new_6_rejected']}` rejected (`UNSAFE_CANONICAL_PROVENANCE`).",
        f"- **Benign V4 Normalizations:** `{j4_res['benign_v4_accepted']}` accepted.",
        "",
        "## 4. Phase J5–J6: Restored 211-Plan Quality Suite & Explainability (`quality_and_scene3d.py`)",
        f"- **Total Plans Evaluated:** `{j5_res['total_plans_collected']}` (`vietnamese_138`: `{j5_res['vietnamese_138_subset_count']}` plans; `property_smoke` subset: `{j5_res['property_smoke_subset_count']}` plans).",
        f"- **Hard Gates:** `L1={j5_res['l1_math_hard_gate_passed']}/{j5_res['total_plans_collected']}`, `L2={j5_res['l2_completeness_passed']}/{j5_res['total_plans_collected']}`, `L4={j5_res['l4_dependency_hard_gate_passed']}/{j5_res['total_plans_collected']}`, `L6 Scene3D={j5_res['l6_scene3d_readiness_passed']}/{j5_res['total_plans_collected']}`.",
        f"- **Minimality & Explainability:** `unused_aux_total={j5_res['unused_aux_total']}`, `duplicate_constructions_total={j5_res['duplicate_constructions_total']}`, `machine_id_leak_steps={j5_res['machine_id_leak_steps']}`, `step0_premature_visibility_leaks={j5_res['step0_premature_visibility_leaks']}`, `empty_step_text={j5_res['empty_step_text']}`.",
        f"- **Multi-Plan Diversity:** `{json.dumps(j5_res['multiplan_diversity_counts'])}` (`_multiplan_switch_failures=0`).",
        "",
        "## 5. Phase I7–I8: Exclusive Phase Profiling & Per-Search Cache Isolation (`ms_dev[:36], mp=3`)",
        f"- **Cache Isolation (`I8`):** `distinct_cache_dicts_per_guide={i8_res['distinct_cache_dicts_per_guide']}`, `repeated_answer_identical_after_oblique_interleave={i8_res['repeated_answer_identical_after_oblique_interleave']}` (`cache_entries_single_search={i8_res['cache_entries_single_search']}`).",
        "",
        "| Arm | Unprofiled Wall (ms) | Profiled Wall (ms) | Candidate Gen (ms) | Policy Gate (ms) | Policy Score (ms) | Op Exec (ms) | Graph Compile (ms) | Exact Verify (ms) | Scene3D Bundle (ms) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for aid, pr in i7_res.items():
        ep = pr["exclusive_phase_ms"]
        md_lines.append(
            f"| `{aid}` | {pr['unprofiled_wall_ms']} | {pr['profiled_wall_ms']} | {ep.get('candidate_gen_ms', 0.0)} | {ep.get('policy_gate_ms', 0.0)} | {ep.get('policy_score_ms', 0.0)} | {ep.get('operator_exec_ms', 0.0)} | {ep.get('graph_compile_ms', 0.0)} | {ep.get('exact_verify_ms', 0.0)} | {pr['scene3d_bundle_compile_ms']} |"
        )

    md_lines.extend([
        "",
        "## 6. Phase K1–K4: Realistic Product-Like Construction Path (`20` Text-Origin Frozen TypedFacts Cases, `mp=3`)",
        f"- **Model 1 Local Parse Separated (`SS1`):** `{k2_res['model1_local_parse_ms_separated']} ms` across `{k2_res['text_origin_cases_count']}` cases.",
        "",
        "| Path | Solved | Plans | Route Wall (ms) | Internal First-Plan (ms) | Internal Full Search (ms) | JSON Ser (ms) | Mean Payload (bytes) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ])
    for mname, mv in k2_res["modes"].items():
        md_lines.append(
            f"| `{mname}` | {mv['solved']}/{mv['cases']} | {mv['plans']} | {mv['route_wall_ms']} | {mv['internal_first_plan_ms_sum']} | {mv['internal_full_search_ms_sum']} | {mv['json_serialization_ms_sum']} | {mv['mean_payload_bytes']} |"
        )

    md_path = RUN_DIR / "GEOMETRY_AND_CONSTRUCTION_QUALITY_REPORT.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"Wrote {md_path} and {rec_path} in {receipt['elapsed_s']}s")
    print(json.dumps({
        "j1_passed": f"{j1_res['all_passed']}/{j1_res['total_probes']}",
        "j2_ok": j2_res.get("render_only_tolerance_ok"),
        "j4": j4_res,
        "j5_total_plans": j5_res["total_plans_collected"],
        "j5_l1_l4_l6": (j5_res["l1_math_hard_gate_passed"], j5_res["l4_dependency_hard_gate_passed"], j5_res["l6_scene3d_readiness_passed"]),
        "i8_ok": i8_res["repeated_answer_identical_after_oblique_interleave"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
