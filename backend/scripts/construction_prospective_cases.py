# -*- coding: utf-8 -*-
"""AXO SESSION 2 — Deterministic Dynamic Construction Planner Gate (Phase 4).

Evaluates ONLY the product package `app.simulation.construction.*` (`ALLOW_LIVE_AI=0`, Model 2 OFF) on:
1. Exposed `/1` Construction Benchmark (`40` cases)
2. Exposed `/2` Independent Holdout Benchmark (`60` cases)
3. Newly constructed & SHA-256 frozen Class-B Prospective Construction Benchmark (`N=48`: `34` pos + `14` neg)

Outputs in the storage run folder `dynamic-construction-planner-model2` (`eval_tools/output_paths.py`):
- `prospective-construction-bench/cases.json`
- `prospective-construction-bench/MANIFEST.json`
- `DETERMINISTIC_PLANNER_BASELINE.json`
- `VERIFIED_CONSTRUCTION_STEPS_REPORT.json`
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import hashlib
import json
import os
import statistics
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = Path(__file__).resolve().parent
for p in (BACKEND_DIR, SCRIPTS_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import evaluate_axo_construction_v1 as E1  # noqa: E402
import evaluate_independent_construction_v2 as E2  # noqa: E402
from app.simulation.construction import DYNAMIC_PLANNER_V2_VERSION, EXACT_VERIFIER_V2_VERSION  # noqa: E402
from app.simulation.construction.graph import canonical_json_dumps, graph_sha256  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_proof_graph_to_scene3d,
    validate_multiplan_switching,
    validate_presentation_step_graph,
)
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402

RUN_DIR = resolve_script_out_dir("dynamic-construction-planner-model2", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
PROSP_DIR = RUN_DIR / "prospective-construction-bench"


def _same_math(a: str | None, b: str | None) -> bool:
    if a is None or b is None:
        return False
    return E2.same_value_v2(str(a), str(b))


def _percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 3)


def _convert_pending(raw_list: list[Any]) -> list[PendingConstruction]:
    out: list[PendingConstruction] = []
    for p in raw_list:
        out.append(
            PendingConstruction(
                req_id=str(p.req_id),
                operator_id=str(p.operator_id),
                output_label=str(p.output_label),
                input_refs=dict(p.input_refs),
                params=dict(getattr(p, "params", {}) or {}),
                source_fact_ref=str(getattr(p, "source_fact_ref", "") or ""),
                description=str(getattr(p, "description", "") or ""),
            )
        )
    return out


def _convert_goal(raw_goal: Any) -> GoalSpec:
    return GoalSpec(
        goal_kind=str(raw_goal.goal_kind),
        operands=dict(raw_goal.operands),
        length_unit=str(getattr(raw_goal, "length_unit", "a") or "a"),
    )


def _cuboid_236() -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    txt = "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2a, AD = 3a, AA' = 6a."
    solid = {
        "solid_name": "ABCD.A'B'C'D'",
        "solid_type": "prism",
        "right": True,
        "base_vertices": ["A", "B", "C", "D"],
        "top_vertices": ["A'", "B'", "C'", "D'"],
        "quote": "Cho hình hộp chữ nhật ABCD.A'B'C'D'",
    }
    prems = [
        {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["A", "B", "C", "D"], "quotes": ["Cho hình hộp chữ nhật ABCD.A'B'C'D'"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["AB = 2a"]},
        {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "D"], "value": "3a", "quotes": ["AD = 3a"]},
        {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "A'"], "value": "6a", "quotes": ["AA' = 6a"]},
    ]
    return txt, solid, prems


def _right_tri_34_12() -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    txt = "Cho hình chóp S.ABC có đáy ABC vuông tại B, AB = 3a, BC = 4a, SA vuông góc (ABC), SA = 12a."
    solid = {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"], "quote": "Cho hình chóp S.ABC"}
    prems = [
        {"id": "p1", "role": "premise", "kind": "right_angle", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC vuông tại B"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "3a", "quotes": ["AB = 3a"]},
        {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "4a", "quotes": ["BC = 4a"]},
        {"id": "p4", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc (ABC)"]},
        {"id": "p5", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "12a", "quotes": ["SA = 12a"]},
    ]
    return txt, solid, prems


def _right_sq_24() -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    txt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc (ABCD), SA = 4a."
    solid = {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"], "quote": "Cho hình chóp S.ABCD"}
    prems = [
        {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": ["A", "B", "C", "D"], "quotes": ["đáy ABCD là hình vuông"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["cạnh 2a"]},
        {"id": "p3", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C", "D"], "quotes": ["SA vuông góc (ABCD)"]},
        {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "4a", "quotes": ["SA = 4a"]},
    ]
    return txt, solid, prems


def _right_prism_eqtri_23() -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    txt = "Cho lăng trụ tam giác đều ABC.A'B'C' có AB = 2a, AA' = 3a."
    solid = {
        "solid_name": "ABC.A'B'C'",
        "solid_type": "prism",
        "right": True,
        "regular": True,
        "base_vertices": ["A", "B", "C"],
        "top_vertices": ["A'", "B'", "C'"],
        "quote": "Cho lăng trụ tam giác đều ABC.A'B'C'",
    }
    prems = [
        {"id": "p1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["AB = 2a"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "A'"], "value": "3a", "quotes": ["AA' = 3a"]},
    ]
    return txt, solid, prems


def _reg_sq_44() -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    txt = "Cho chóp tứ giác đều S.ABCD có cạnh đáy 4a, cạnh bên 4a."
    solid = {"solid_name": "S.ABCD", "solid_type": "pyramid", "regular": True, "apex": "S", "base_vertices": ["A", "B", "C", "D"], "quote": "Cho chóp tứ giác đều S.ABCD"}
    prems = [
        {"id": "p1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "4a", "quotes": ["cạnh đáy 4a"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "4a", "quotes": ["cạnh bên 4a"]},
    ]
    return txt, solid, prems


def _reg_tri_22() -> tuple[str, dict[str, Any], list[dict[str, Any]]]:
    txt = "Cho hình chóp tam giác đều S.ABC có cạnh đáy bằng 2a, cạnh bên bằng 2a."
    solid = {"solid_name": "S.ABC", "solid_type": "pyramid", "regular": True, "apex": "S", "base_vertices": ["A", "B", "C"], "quote": "Cho hình chóp tam giác đều S.ABC"}
    prems = [
        {"id": "p1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["cạnh đáy bằng 2a"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["cạnh bên bằng 2a"]},
    ]
    return txt, solid, prems


def build_prospective_s2_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def add(
        cid: str,
        category: str,
        solid_bundle: tuple[str, dict[str, Any], list[dict[str, Any]]],
        pending: list[PendingConstruction],
        goals: tuple[GoalSpec, ...],
        expected_status: str,
        oracles: dict[str, str] | None,
        *,
        q_text: str,
        min_plans: int = 1,
    ) -> None:
        base_txt, sol, prems = solid_bundle
        cases.append({
            "case_id": cid,
            "category": category,
            "problem_text": base_txt,
            "full_problem_text": f"{base_txt} {q_text}",
            "solid_spec": sol,
            "chart_premises": prems,
            "pending": pending,
            "goal_specs": goals,
            "expected_status": expected_status,
            "oracle_answers": oracles,
            "min_expected_plans": min_plans,
        })

    # Category 1: Multi-step Distances (6 positives)
    add("S2_01_cuboid236_diag_ACp", "distance", _cuboid_236(), [], (GoalSpec("segment_length", {"a": "A", "b": "C'"}, "a"),), "GOAL_VERIFIED", {"q1": "7a"}, q_text="Tính đường chéo AC'")
    add("S2_02_cuboid236_dist_A_ApBD", "distance", _cuboid_236(), [], (GoalSpec("distance_point_plane", {"point": "A", "plane": ["A'", "B", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "3a√14/7"}, q_text="Tính d(A, (A'BD))", min_plans=1)
    add("S2_03_cuboid236_dist_B_ApDp", "distance", _cuboid_236(), [], (GoalSpec("distance_point_line", {"point": "B", "line": ["A'", "D'"]}, "a"),), "GOAL_VERIFIED", {"q1": "2a√10"}, q_text="Tính d(B, A'D')", min_plans=1)
    add("S2_04_righttri34_12_dist_A_SBC", "distance", _right_tri_34_12(), [], (GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "12a√17/17"}, q_text="Tính d(A, (SBC))", min_plans=2)
    add("S2_05_rightsq24_line_plane_AB_SCD", "distance", _right_sq_24(), [], (GoalSpec("distance_line_plane", {"line": ["A", "B"], "plane": ["S", "C", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "4a√5/5"}, q_text="Tính d(AB, (SCD))")
    add("S2_06_regsq44_dist_O_SC", "distance", _reg_sq_44(), [PendingConstruction("p_o", "op.midpoint_segment", "O_ac", {"a": "A", "b": "C"})], (GoalSpec("distance_point_line", {"point": "O_ac", "line": ["S", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "2a"}, q_text="Tính d(O, SC)")

    # Category 2: Skew Line Distances & Multi-Plan Paths (5 positives)
    add("S2_07_cuboid236_skew_ApB_BpC", "skew_multiplan", _cuboid_236(), [], (GoalSpec("distance_skew_lines", {"line1": ["A'", "B"], "line2": ["B'", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "3a√14/7"}, q_text="Tính d(A'B, B'C)", min_plans=2)
    add("S2_08_rightsq24_skew_SA_BD", "skew_multiplan", _right_sq_24(), [], (GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "a√2"}, q_text="Tính d(SA, BD)", min_plans=2)
    add("S2_09_prism_eqtri23_skew_AAp_BC", "skew_multiplan", _right_prism_eqtri_23(), [], (GoalSpec("distance_skew_lines", {"line1": ["A", "A'"], "line2": ["B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "a√3"}, q_text="Tính d(AA', BC)", min_plans=2)
    add("S2_10_righttri34_12_skew_BC_SA", "skew_multiplan", _right_tri_34_12(), [], (GoalSpec("distance_skew_lines", {"line1": ["B", "C"], "line2": ["S", "A"]}, "a"),), "GOAL_VERIFIED", {"q1": "3a"}, q_text="Tính d(BC, SA)", min_plans=2)
    add("S2_11_regtri22_skew_SA_BC", "skew_multiplan", _reg_tri_22(), [], (GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "a√2"}, q_text="Tính d(SA, BC)", min_plans=2)

    # Category 3: Angles — Line-Plane, Line-Line, Dihedral (6 positives)
    add("S2_12_cuboid236_angle_ACp_ABCD", "angle", _cuboid_236(), [], (GoalSpec("angle_line_plane", {"line": ["A", "C'"], "plane": ["A", "B", "C", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "cos²=13/49"}, q_text="Tính góc (AC', (ABCD))")
    add("S2_13_righttri34_12_angle_SC_SAB", "angle", _right_tri_34_12(), [], (GoalSpec("angle_line_plane", {"line": ["S", "C"], "plane": ["S", "A", "B"]}, "a"),), "GOAL_VERIFIED", {"q1": "cos²=153/169"}, q_text="Tính góc (SC, (SAB))")
    add("S2_14_regsq44_angle_SA_ABCD", "angle", _reg_sq_44(), [], (GoalSpec("angle_line_plane", {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "45°"}, q_text="Tính góc (SA, (ABCD))")
    add("S2_15_rightsq24_angle_SB_CD", "angle", _right_sq_24(), [], (GoalSpec("angle_lines", {"line1": ["S", "B"], "line2": ["C", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "cos²=1/5"}, q_text="Tính góc (SB, CD)")
    add("S2_16_righttri34_12_dihedral_SBC_ABC", "angle", _right_tri_34_12(), [], (GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "cos²=1/17"}, q_text="Tính góc giữa (SBC) và (ABC)")
    add("S2_17_prism_eqtri23_dihedral_ApBC_ABC", "angle", _right_prism_eqtri_23(), [], (GoalSpec("angle_plane_plane", {"plane1": ["A'", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "60°"}, q_text="Tính góc giữa (A'BC) và (ABC)")

    # Category 4: Sections & Polygon Areas (4 positives)
    add("S2_18_cuboid236_section_ACCp", "section_area", _cuboid_236(), [], (GoalSpec("section_area", {"plane": ["A", "C", "C'"]}, "a"),), "GOAL_VERIFIED", {"q1": "6a²√13"}, q_text="Tính diện tích thiết diện (ACC'A')")
    add("S2_19_rightsq24_parallel_sec_M", "section_area", _right_sq_24(), [PendingConstruction("p_m", "op.midpoint_segment", "M", {"a": "S", "b": "A"}), PendingConstruction("p_pl", "op.plane_through_point_parallel_plane", "pl_sec", {"point": "M", "plane": "day_ABCD"})], (GoalSpec("section_area", {"plane": "pl_sec"}, "a"),), "GOAL_VERIFIED", {"q1": "a²"}, q_text="M là trung điểm SA, mặt phẳng qua M song song (ABCD) cắt hình chóp theo thiết diện có diện tích")
    add("S2_20_rightsq24_poly_area_SBC", "section_area", _right_sq_24(), [], (GoalSpec("polygon_area", {"points": ["S", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "2a²√5"}, q_text="Tính diện tích tam giác SBC")
    add("S2_21_prism_eqtri23_poly_area_ApBC", "section_area", _right_prism_eqtri_23(), [], (GoalSpec("polygon_area", {"points": ["A'", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "2a²√3"}, q_text="Tính diện tích tam giác A'BC")

    # Category 5: Volumes — Pyramids & Prisms (4 positives)
    add("S2_22_cuboid236_prism_volume", "volume", _cuboid_236(), [], (GoalSpec("solid_volume", {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "a"),), "GOAL_VERIFIED", {"q1": "36a³"}, q_text="Tính thể tích khối hộp ABCD.A'B'C'D'")
    add("S2_23_prism_eqtri23_volume", "volume", _right_prism_eqtri_23(), [], (GoalSpec("solid_volume", {"base": ["A", "B", "C"], "top_vertices": ["A'", "B'", "C'"]}, "a"),), "GOAL_VERIFIED", {"q1": "3a³√3"}, q_text="Tính thể tích lăng trụ ABC.A'B'C'")
    add("S2_24_righttri34_12_pyramid_vol", "volume", _right_tri_34_12(), [], (GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "24a³"}, q_text="Tính thể tích khối chóp S.ABC")
    add("S2_25_regtri22_tetra_vol", "volume", _reg_tri_22(), [], (GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "2a³√2/3"}, q_text="Tính thể tích tứ diện đều S.ABC")

    # Category 6: Derived Construction Chains & Alias Resolution (5 positives)
    add("S2_26_rightsq24_centroid_dist_plane", "derived_alias", _right_sq_24(), [PendingConstruction("p_g", "op.triangle_centroid", "G", {"a": "S", "b": "B", "c": "C"})], (GoalSpec("distance_point_plane", {"point": "G", "plane": ["A", "B", "C"]}, "a"),), "GOAL_VERIFIED", {"q1": "4a/3"}, q_text="G trọng tâm SBC. Tính d(G, (ABC))")
    add("S2_27_rightsq24_point_reflection_SE", "derived_alias", _right_sq_24(), [PendingConstruction("p_e", "op.point_reflection", "E", {"point": "A", "center": "B"})], (GoalSpec("segment_length", {"a": "S", "b": "E"}, "a"),), "GOAL_VERIFIED", {"q1": "4a√2"}, q_text="E đối xứng A qua B. Tính SE")
    add("S2_28_rightsq24_translate_vector_TB", "derived_alias", _right_sq_24(), [PendingConstruction("p_t", "op.translate_point_by_vector", "T", {"origin": "D", "vec_from": "A", "vec_to": "S"})], (GoalSpec("segment_length", {"a": "T", "b": "B"}, "a"),), "GOAL_VERIFIED", {"q1": "2a√6"}, q_text="T tịnh tiến D theo vectơ AS. Tính TB")
    add("S2_29_rightsq24_coincident_O1_O2_zero", "derived_alias", _right_sq_24(), [PendingConstruction("p1", "op.midpoint_segment", "O1", {"a": "A", "b": "C"}), PendingConstruction("p2", "op.midpoint_segment", "O2", {"a": "B", "b": "D"})], (GoalSpec("point_distance", {"a": "O1", "b": "O2"}, "a"),), "GOAL_VERIFIED", {"q1": "0"}, q_text="O1 trung điểm AC, O2 trung điểm BD. Tính d(O1, O2)")
    add("S2_30_regsq44_divide_1_4_dist", "derived_alias", _reg_sq_44(), [PendingConstruction("p_k", "op.divide_segment_ratio", "K", {"a": "S", "b": "A"}, {"ratio": "1/4"})], (GoalSpec("distance_point_plane", {"point": "K", "plane": ["A", "B", "C", "D"]}, "a"),), "GOAL_VERIFIED", {"q1": "3a√2/2"}, q_text="K trên SA với SK = 1/4 SA. Tính d(K, (ABCD))")

    # Category 7: Multi-Goal Problems (4 positives)
    add("S2_31_cuboid236_multigoal_vol_diag", "multi_goal", _cuboid_236(), [], (GoalSpec("segment_length", {"a": "A", "b": "C'"}, "a"), GoalSpec("solid_volume", {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "a")), "GOAL_VERIFIED", {"q1": "7a", "q2": "36a³"}, q_text="Tính AC' và V(ABCD.A'B'C'D')")
    add("S2_32_righttri34_12_multigoal_dist_dihedral", "multi_goal", _right_tri_34_12(), [], (GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"), GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a")), "GOAL_VERIFIED", {"q1": "12a√17/17", "q2": "cos²=1/17"}, q_text="Tính d(A, (SBC)) và góc nhị diện ((SBC), (ABC))")
    add("S2_33_rightsq24_multigoal_vol_angle", "multi_goal", _right_sq_24(), [], (GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"), GoalSpec("angle_lines", {"line1": ["S", "B"], "line2": ["C", "D"]}, "a")), "GOAL_VERIFIED", {"q1": "16a³/3", "q2": "cos²=1/5"}, q_text="Tính V(S.ABCD) và góc (SB, CD)")
    add("S2_34_prism_eqtri23_multigoal_vol_diag", "multi_goal", _right_prism_eqtri_23(), [], (GoalSpec("solid_volume", {"base": ["A", "B", "C"], "top_vertices": ["A'", "B'", "C'"]}, "a"), GoalSpec("segment_length", {"a": "A", "b": "B'"}, "a")), "GOAL_VERIFIED", {"q1": "3a³√3", "q2": "a√13"}, q_text="Tính V(ABC.A'B'C') và AB'")

    # Category 8: Negative — MISSING_PRECONDITION (4) & DEGENERATE_CONSTRUCTION (4)
    add("S2_N01_missing_prism_height", "neg_missing", ("Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2a, AD = 3a.", {"solid_name": "ABCD.A'B'C'D'", "solid_type": "prism", "right": True, "base_vertices": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"], "quote": "Cho hình hộp chữ nhật ABCD.A'B'C'D'"}, [{"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["A", "B", "C", "D"], "quotes": ["Cho hình hộp chữ nhật ABCD.A'B'C'D'"]}, {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["AB = 2a"]}, {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "D"], "value": "3a", "quotes": ["AD = 3a"]}]), [], (GoalSpec("solid_volume", {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "a"),), "MISSING_PRECONDITION", None, q_text="Thiếu AA'. Tính V")
    add("S2_N02_missing_pyr_base_edge", "neg_missing", ("Cho hình chóp S.ABC vuông tại B, AB = 3a, SA vuông góc (ABC), SA = 12a.", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"], "quote": "Cho hình chóp S.ABC"}, [{"id": "p1", "role": "premise", "kind": "right_angle", "at": "B", "points": ["A", "C"], "quotes": ["vuông tại B"]}, {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "3a", "quotes": ["AB = 3a"]}, {"id": "p3", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc (ABC)"]}, {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "12a", "quotes": ["SA = 12a"]}]), [], (GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),), "MISSING_PRECONDITION", None, q_text="Thiếu BC. Tính V")
    add("S2_N03_missing_undeclared_target", "neg_missing", _right_sq_24(), [], (GoalSpec("segment_length", {"a": "S", "b": "W_UNKNOWN"}, "a"),), "MISSING_PRECONDITION", None, q_text="Tính độ dài SW_UNKNOWN")
    add("S2_N04_missing_prism_tri_edge", "neg_missing", ("Cho lăng trụ tam giác đều ABC.A'B'C' có AA' = 3a.", {"solid_name": "ABC.A'B'C'", "solid_type": "prism", "right": True, "regular": True, "base_vertices": ["A", "B", "C"], "top_vertices": ["A'", "B'", "C'"], "quote": "Cho lăng trụ tam giác đều ABC.A'B'C'"}, [{"id": "p1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "A'"], "value": "3a", "quotes": ["AA' = 3a"]}]), [], (GoalSpec("segment_length", {"a": "A", "b": "B'"}, "a"),), "MISSING_PRECONDITION", None, q_text="Thiếu cạnh đáy. Tính AB'")

    add("S2_N05_degenerate_coincident_O1_O2_seg", "neg_degenerate", _right_sq_24(), [PendingConstruction("p1", "op.midpoint_segment", "O1", {"a": "A", "b": "C"}), PendingConstruction("p2", "op.midpoint_segment", "O2", {"a": "B", "b": "D"})], (GoalSpec("segment_length", {"a": "O1", "b": "O2"}, "a"),), "DEGENERATE_CONSTRUCTION", None, q_text="Dựng đoạn O1O2")
    add("S2_N06_degenerate_collinear_plane_centroid", "neg_degenerate", _right_sq_24(), [PendingConstruction("p1", "op.divide_segment_ratio", "K", {"a": "A", "b": "B"}, {"ratio": "1/3"})], (GoalSpec("distance_point_plane", {"point": "S", "plane": ["A", "K", "B"]}, "a"),), "DEGENERATE_CONSTRUCTION", None, q_text="Mặt phẳng suy biến (AKB)")
    add("S2_N07_degenerate_parallel_lines_AD_BC", "neg_degenerate", _right_sq_24(), [PendingConstruction("p1", "op.intersect_coplanar_lines", "X", {"line1": "ln_A_D", "line2": "ln_B_C"})], (GoalSpec("construct_point", {"target_object_id": "X"}, "a"),), "DEGENERATE_CONSTRUCTION", None, q_text="Giao điểm AD và BC song song")
    add("S2_N08_degenerate_parallel_line_plane_CpDp_ABCD", "neg_degenerate", _cuboid_236(), [PendingConstruction("p1", "op.intersect_line_plane", "Y", {"line": "ln_C'_D'", "plane": "day_ABCD"})], (GoalSpec("construct_point", {"target_object_id": "Y"}, "a"),), "DEGENERATE_CONSTRUCTION", None, q_text="Giao điểm C'D' và (ABCD)")

    # Category 9: Negative — CONTRADICTORY_CONSTRAINTS (3) & UNSUPPORTED_OPERATOR (3)
    add("S2_N09_contradictory_reg_sq_4_1", "neg_contradictory", ("Cho chóp tứ giác đều S.ABCD có cạnh đáy 4a, cạnh bên a.", {"solid_name": "S.ABCD", "solid_type": "pyramid", "regular": True, "apex": "S", "base_vertices": ["A", "B", "C", "D"], "quote": "Cho chóp tứ giác đều S.ABCD"}, [{"id": "p1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "4a", "quotes": ["cạnh đáy 4a"]}, {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "a", "quotes": ["cạnh bên a"]}]), [], (GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C", "D"]}, "a"),), "CONTRADICTORY_CONSTRAINTS", None, q_text="Tính V")
    add("S2_N10_contradictory_tri_ineq_1_1_4", "neg_contradictory", ("Cho chóp S.ABC có AB = a, BC = a, AC = 4a, SA vuông góc (ABC), SA = 2a.", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"], "quote": "Cho chóp S.ABC"}, [{"id": "l1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]}, {"id": "l2", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "a", "quotes": ["BC = a"]}, {"id": "l3", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "C"], "value": "4a", "quotes": ["AC = 4a"]}, {"id": "pp", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc (ABC)"]}, {"id": "l4", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["SA = 2a"]}]), [], (GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),), "CONTRADICTORY_CONSTRAINTS", None, q_text="Tính V")
    add("S2_N11_contradictory_zero_edge_236", "neg_contradictory", ("Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = 2a, AD = 3a, AA' = 0.", {"solid_name": "ABCD.A'B'C'D'", "solid_type": "prism", "right": True, "base_vertices": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"], "quote": "Cho hình hộp chữ nhật ABCD.A'B'C'D'"}, [{"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["A", "B", "C", "D"], "quotes": ["Cho hình hộp chữ nhật ABCD.A'B'C'D'"]}, {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["AB = 2a"]}, {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "D"], "value": "3a", "quotes": ["AD = 3a"]}, {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "A'"], "value": "0", "quotes": ["AA' = 0"]}]), [], (GoalSpec("solid_volume", {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "a"),), "CONTRADICTORY_CONSTRAINTS", None, q_text="Tính V")

    add("S2_N12_unsupported_circum_sphere", "neg_unsupported", _cuboid_236(), [], (GoalSpec("circumscribed_sphere_radius", {"solid": "ABCD.A'B'C'D'"}, "a"),), "UNSUPPORTED_OPERATOR", None, q_text="Tính R ngoại tiếp")
    add("S2_N13_unsupported_inscribed_sphere", "neg_unsupported", _reg_tri_22(), [], (GoalSpec("inscribed_sphere_radius", {"solid": "S.ABC"}, "a"),), "UNSUPPORTED_OPERATOR", None, q_text="Tính r nội tiếp")
    add("S2_N14_unsupported_curved_cone", "neg_unsupported", _right_sq_24(), [], (GoalSpec("unsupported_goal", {"kind": "curved_cone_volume"}, "a"),), "UNSUPPORTED_OPERATOR", None, q_text="Tính thể tích hình nón nội tiếp")

    return cases


def _eval_suite(
    suite_name: str,
    rows_input: list[dict[str, Any]],
    dp: DynamicConstructionPlanner,
    budget: SearchBudget,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    latencies: list[float] = []
    status_counts: Counter[str] = Counter()
    passed_count = 0
    pos_total = 0
    pos_passed = 0
    neg_total = 0
    neg_passed = 0
    l0_l4_all_ok = True
    pres_all_ok = True
    multi_all_ok = True
    multiplan_cases = 0
    results: list[dict[str, Any]] = []

    for row in rows_input:
        t0 = time.perf_counter()
        frame = build_initial_frame(
            case_id=row["case_id"],
            problem_text=row["problem_text"],
            solid_spec=row["solid_spec"],
            chart_premises=row["chart_premises"],
            pending_constructions=row["pending"],
            length_unit="a",
        )
        res = dp.plan(frame=frame, goal_specs=row["goal_specs"], budget=budget)
        ms = round((time.perf_counter() - t0) * 1000.0, 3)
        latencies.append(ms)
        status_counts[res.status] += 1

        exp_status = row["expected_status"]
        l0_l4 = False
        pres_ok = False
        multi_ok = True
        ans_map: dict[str, str] | None = None
        plans_cnt = len(res.plans)
        best_pg_sha = None
        steps_cnt = 0
        aux_cnt = 0

        if exp_status == "GOAL_VERIFIED":
            pos_total += 1
            if res.status == "GOAL_VERIFIED" and res.best_plan is not None:
                bp = res.best_plan
                ans_map = dict(bp.answers)
                sc = compile_proof_graph_to_scene3d(frame, bp.proof_graph, bp.presentation_graph)
                rep = verify_full_proof_and_scene(bp.proof_graph, frame.chart_metric, scene3d=sc, strict_node_replay=True)
                l0_l4 = rep.passed
                pres_ok = validate_presentation_step_graph(bp.proof_graph, bp.presentation_graph)["valid"]
                best_pg_sha = graph_sha256(bp.proof_graph)
                steps_cnt = len(bp.presentation_graph.steps)
                aux_cnt = bp.to_summary_dict()["auxiliary_count"]
                if plans_cnt >= 2:
                    multiplan_cases += 1
                if row["min_expected_plans"] >= 2:
                    multi_ok = validate_multiplan_switching(frame, res.plans)["valid"] and plans_cnt >= row["min_expected_plans"]
                if not l0_l4:
                    l0_l4_all_ok = False
                if not pres_ok:
                    pres_all_ok = False
                if not multi_ok:
                    multi_all_ok = False
            oracles = row["oracle_answers"] or {}
            ans_ok = bool(
                ans_map is not None
                and all(_same_math(ans_map.get(qk), ov) for qk, ov in oracles.items())
            )
            ok = bool(res.status == "GOAL_VERIFIED" and ans_ok and l0_l4 and pres_ok and multi_ok)
            if ok:
                pos_passed += 1
        else:
            neg_total += 1
            ok = res.status == exp_status
            if ok:
                neg_passed += 1

        if ok:
            passed_count += 1
        results.append({
            "case_id": row["case_id"],
            "category": row.get("category") or row.get("family"),
            "expected_status": exp_status,
            "actual_status": res.status,
            "failure_code": res.failure_code,
            "failure_detail": res.failure_detail,
            "passed": ok,
            "expected_oracles": row["oracle_answers"],
            "actual_answers": ans_map,
            "plans_count": plans_cnt,
            "steps_count": steps_cnt,
            "aux_count": aux_cnt,
            "l0_l4_verified": l0_l4,
            "presentation_valid": pres_ok,
            "multiplan_valid": multi_ok,
            "proof_graph_sha256": best_pg_sha,
            "elapsed_ms": ms,
        })

    summary = {
        "suite": suite_name,
        "total": len(rows_input),
        "passed": passed_count,
        "positive_passed": pos_passed,
        "positive_total": pos_total,
        "negative_passed": neg_passed,
        "negative_total": neg_total,
        "status_counts": dict(status_counts),
        "all_solved_l0_l4_verified": l0_l4_all_ok,
        "all_solved_presentation_valid": pres_all_ok,
        "multiplan_cases_found": multiplan_cases,
        "all_multiplan_invariant": multi_all_ok,
        "latency_p50_ms": _percentile(latencies, 50),
        "latency_p95_ms": _percentile(latencies, 95),
        "latency_max_ms": round(max(latencies), 3) if latencies else 0.0,
    }
    return summary, results


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    PROSP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load exposed /1 (40) & /2 (60)
    raw_v1 = E1.build_benchmark_cases()
    v1_rows = [
        {
            "case_id": c["case_id"],
            "category": c.get("category") or c.get("family") or c.get("group"),
            "problem_text": c["problem_text"],
            "full_problem_text": c["full_problem_text"],
            "solid_spec": c["solid_spec"],
            "chart_premises": c["chart_premises"],
            "pending": _convert_pending(c["pending"]),
            "goal_specs": (_convert_goal(c["goal_spec"]),),
            "expected_status": c["expected_status"],
            "oracle_answers": {"q1": c["independent_oracle"]} if c["independent_oracle"] is not None else None,
            "min_expected_plans": int(c.get("min_expected_plans") or 1),
        }
        for c in raw_v1
    ]

    raw_v2 = E2.build_independent_holdout_cases()
    v2_rows = [
        {
            "case_id": c["case_id"],
            "category": c["family"],
            "problem_text": c["problem_text"],
            "full_problem_text": c["full_problem_text"],
            "solid_spec": c["solid_spec"],
            "chart_premises": c["chart_premises"],
            "pending": _convert_pending(c["pending"]),
            "goal_specs": (_convert_goal(c["goal_spec"]),),
            "expected_status": c["expected_status"],
            "oracle_answers": {"q1": c["independent_oracle"]} if c["independent_oracle"] is not None else None,
            "min_expected_plans": c["min_expected_plans"],
        }
        for c in raw_v2
    ]

    # 2. Build & freeze brand-new Class-B prospective /S2 (N=48)
    s2_rows = build_prospective_s2_cases()
    prior_ids = {r["case_id"] for r in [*v1_rows, *v2_rows]}
    prior_texts = {r["full_problem_text"].strip().lower() for r in [*v1_rows, *v2_rows]}
    s2_ids = {r["case_id"] for r in s2_rows}
    s2_texts = {r["full_problem_text"].strip().lower() for r in s2_rows}
    id_overlap = sorted(prior_ids & s2_ids)
    text_overlap = sorted(prior_texts & s2_texts)
    assert not id_overlap and not text_overlap, f"Overlap detected: id={id_overlap}, text={text_overlap}"

    cases_serializable = [
        {
            "case_id": r["case_id"],
            "category": r["category"],
            "problem_text": r["problem_text"],
            "full_problem_text": r["full_problem_text"],
            "solid_spec": r["solid_spec"],
            "chart_premises": r["chart_premises"],
            "pending": [{"req_id": p.req_id, "operator_id": p.operator_id, "output_label": p.output_label, "input_refs": p.input_refs, "params": p.params, "description": p.description} for p in r["pending"]],
            "goal_specs": [g.to_dict() for g in r["goal_specs"]],
            "expected_status": r["expected_status"],
            "oracle_answers": r["oracle_answers"],
            "min_expected_plans": r["min_expected_plans"],
        }
        for r in s2_rows
    ]
    cases_json_str = canonical_json_dumps({"schema_version": "prospective-construction-bench/1", "total_cases": len(s2_rows), "cases": cases_serializable})
    (PROSP_DIR / "cases.json").write_text(cases_json_str, encoding="utf-8")
    cases_sha = hashlib.sha256(cases_json_str.encode("utf-8")).hexdigest()
    manifest = {
        "schema_version": "prospective-construction-manifest/1",
        "benchmark_class": "Class B — Independent Prospective Construction Suite (Model 2 Off)",
        "total_cases": len(s2_rows),
        "positive_cases": sum(1 for r in s2_rows if r["expected_status"] == "GOAL_VERIFIED"),
        "negative_cases": sum(1 for r in s2_rows if r["expected_status"] != "GOAL_VERIFIED"),
        "category_counts": dict(Counter(r["category"] for r in s2_rows)),
        "overlap_vs_v1_ids": id_overlap,
        "overlap_vs_prior_texts": text_overlap,
        "cases_file": "prospective-construction-bench/cases.json",
        "cases_sha256": cases_sha,
    }
    (PROSP_DIR / "MANIFEST.json").write_text(canonical_json_dumps(manifest), encoding="utf-8")

    # 3. Run Deterministic Product Planner (Model 2 OFF) across all suites
    dp_v1 = DynamicConstructionPlanner(mode="v1")
    dp = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget()

    sum_v1_mode1, res_v1_mode1 = _eval_suite("exposed_v1_benchmark_mode_v1", v1_rows, dp_v1, budget)
    sum_v1_mode2, res_v1_mode2 = _eval_suite("exposed_v1_benchmark_mode_v2", v1_rows, dp, budget)
    sum_v2, res_v2 = _eval_suite("exposed_v2_holdout", v2_rows, dp, budget)
    sum_s2, res_s2 = _eval_suite("prospective_s2_benchmark", s2_rows, dp, budget)

    gate_ok = bool(
        sum_v1_mode1["passed"] >= 40
        and sum_v2["passed"] >= 53
        and sum_s2["negative_passed"] == sum_s2["negative_total"]
        and sum_s2["all_solved_l0_l4_verified"]
        and sum_s2["all_solved_presentation_valid"]
        and sum_s2["all_multiplan_invariant"]
    )

    baseline_doc = {
        "schema_version": "deterministic-planner-baseline/2",
        "planner_version": DYNAMIC_PLANNER_V2_VERSION,
        "verifier_version": EXACT_VERIFIER_V2_VERSION,
        "model2_advisor_mode": "off",
        "live_ai_allowed": False,
        "prospective_manifest_sha256": cases_sha,
        "section_14_gate_passed": gate_ok,
        "summaries": {
            "exposed_v1_mode_v1": sum_v1_mode1,
            "exposed_v1_mode_v2": sum_v1_mode2,
            "exposed_v2": sum_v2,
            "prospective_s2": sum_s2,
        },
        "v2_post_freeze_recoveries": {
            cid: next((r for r in res_v2 if r["case_id"] == cid), None)
            for cid in (
                "H17_reg_sq_1_2_dist_O_to_SD",
                "H44_coincident_point_distance_diag_intersections",
                "HN04_unknown_undeclared_point_goal",
                "HN05_degenerate_coincident_segment_construction",
                "HN13_unsupported_circumscribed_sphere_radius",
                "HN14_unsupported_inscribed_sphere_radius",
            )
        },
        "prospective_failures": [r for r in res_s2 if not r["passed"]],
        "v1_mode_v1_failures": [r for r in res_v1_mode1 if not r["passed"]],
        "v2_failures": [r for r in res_v2 if not r["passed"]],
    }
    (RUN_DIR / "DETERMINISTIC_PLANNER_BASELINE.json").write_text(canonical_json_dumps(baseline_doc), encoding="utf-8")

    steps_report = {
        "schema_version": "verified-construction-steps-report/1",
        "prospective_s2_rows": res_s2,
        "exposed_v2_summary": sum_v2,
        "exposed_v1_summary": sum_v1_mode1,
    }
    (RUN_DIR / "VERIFIED_CONSTRUCTION_STEPS_REPORT.json").write_text(canonical_json_dumps(steps_report), encoding="utf-8")

    print("V1(m=v1):", json.dumps(sum_v1_mode1, ensure_ascii=False))
    print("V1(m=v2):", json.dumps(sum_v1_mode2, ensure_ascii=False))
    print("V2:", json.dumps(sum_v2, ensure_ascii=False))
    print("S2:", json.dumps(sum_s2, ensure_ascii=False))
    print("GATE_PASSED=", gate_ok)
    return 0 if gate_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
