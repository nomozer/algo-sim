# -*- coding: utf-8 -*-
"""Build and lock Prospective-75 Construction Benchmark (15 categories x 5 = 75 cases).

Strictly geometric/structural generation:
- Calls `build_initial_frame(...)` and algebraic non-degeneracy checks ONLY (`0` policy calls, `0` planner tuning).
- Verifies zero overlap (`problem_id`, `problem_text`, `structural_fingerprint`) against all V5 integrated splits
  (`train`, `dev`, `corrective_dev`, `frozen_internal_holdout`, `structural_holdout`) and `S2_34`.

Writes `docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import sys
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import measure as MS  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.state import PendingConstruction, build_initial_frame  # noqa: E402
import construction_policy_pipeline as CPP  # noqa: E402
import construction_prospective_cases as S2  # noqa: E402

RUN_DIR = resolve_script_out_dir(f"local-native-finalization-learned-policy-adoption", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
OUT_PATH = RUN_DIR / "PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"

# Disjoint fresh vertex labels and dimension combinations not used in V5 splits or S2_34
def _prism_cuboid(base: tuple[str, str, str, str], d1: int, d2: int, h: int) -> dict[str, Any]:
    b0, b1, b2, b3 = base
    t0, t1, t2, t3 = (f"{x}'" for x in base)
    top = [t0, t1, t2, t3]
    name = f"{''.join(base)}.{''.join(top)}"
    txt = f"Cho hình hộp chữ nhật {name} có {b0}{b1} = {d1}a, {b0}{b3} = {d2}a, {b0}{t0} = {h}a."
    solid = {"solid_name": name, "solid_type": "prism", "right": True, "base_vertices": list(base), "top_vertices": top, "quote": f"Cho hình hộp chữ nhật {name}"}
    prems = [
        {"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": list(base), "quotes": [txt]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b1], "value": f"{d1}a" if d1 != 1 else "a", "quotes": [f"{b0}{b1} = {d1}a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b3], "value": f"{d2}a" if d2 != 1 else "a", "quotes": [f"{b0}{b3} = {d2}a"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, t0], "value": f"{h}a" if h != 1 else "a", "quotes": [f"{b0}{t0} = {h}a"]},
    ]
    return {"family": "P75_cuboid", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {**{x: f"base{i}" for i, x in enumerate(base)}, **{x: f"top{i}" for i, x in enumerate(top)}}, "base": list(base), "top": top}


def _cube(base: tuple[str, str, str, str], side: int) -> dict[str, Any]:
    b0, b1, b2, b3 = base
    top = [f"{x}'" for x in base]
    name = f"{''.join(base)}.{''.join(top)}"
    sval = f"{side}a" if side != 1 else "a"
    txt = f"Cho hình lập phương {name} có cạnh bằng {sval}."
    solid = {"solid_name": name, "solid_type": "prism", "right": True, "regular": True, "base_vertices": list(base), "top_vertices": top, "quote": f"Cho hình lập phương {name}"}
    prems = [
        {"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": list(base), "quotes": [txt]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b1], "value": sval, "quotes": [f"cạnh bằng {sval}"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, top[0]], "value": sval, "quotes": [f"cạnh bằng {sval}"]},
    ]
    return {"family": "P75_cube", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {**{x: f"base{i}" for i, x in enumerate(base)}, **{x: f"top{i}" for i, x in enumerate(top)}}, "base": list(base), "top": top}


def _pyr_sq(apex: str, base: tuple[str, str, str, str], side: int, h: int, *, foot_idx: int = 0) -> dict[str, Any]:
    b0, b1, b2, b3 = base
    foot = base[foot_idx]
    bname = "".join(base)
    name = f"{apex}.{bname}"
    sval = f"{side}a" if side != 1 else "a"
    hval = f"{h}a" if h != 1 else "a"
    txt = f"Cho hình chóp {name} có đáy {bname} là hình vuông cạnh {sval}, {apex}{foot} vuông góc với ({bname}) và {apex}{foot} = {hval}."
    solid = {"solid_name": name, "solid_type": "pyramid", "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp {name}"}
    prems = [
        {"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": list(base), "quotes": [f"đáy {bname} là hình vuông"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b1], "value": sval, "quotes": [f"cạnh {sval}"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [apex, foot], "points_b": list(base), "quotes": [f"{apex}{foot} vuông góc với ({bname})"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, foot], "value": hval, "quotes": [f"{apex}{foot} = {hval}"]},
    ]
    return {"family": "P75_sq_pyr", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base), "foot": foot}


def _pyr_rect(apex: str, base: tuple[str, str, str, str], d1: int, d2: int, h: int, *, foot_idx: int = 0) -> dict[str, Any]:
    b0, b1, b2, b3 = base
    foot = base[foot_idx]
    bname = "".join(base)
    name = f"{apex}.{bname}"
    txt = f"Cho hình chóp {name} có đáy {bname} là hình chữ nhật với {b0}{b1} = {d1}a, {b0}{b3} = {d2}a, {apex}{foot} vuông góc ({bname}) và {apex}{foot} = {h}a."
    solid = {"solid_name": name, "solid_type": "pyramid", "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp {name}"}
    prems = [
        {"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": list(base), "quotes": [f"đáy {bname} là hình chữ nhật"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b1], "value": f"{d1}a", "quotes": [f"{b0}{b1} = {d1}a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b3], "value": f"{d2}a", "quotes": [f"{b0}{b3} = {d2}a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [apex, foot], "points_b": list(base), "quotes": [f"{apex}{foot} vuông góc ({bname})"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, foot], "value": f"{h}a", "quotes": [f"{apex}{foot} = {h}a"]},
    ]
    return {"family": "P75_rect_pyr", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base), "foot": foot}


def _pyr_rtri(apex: str, base: tuple[str, str, str], right_idx: int, d1: int, d2: int, h: int, *, foot_idx: int = 0) -> dict[str, Any]:
    b0, b1, b2 = base
    rat = base[right_idx]
    other = [x for x in base if x != rat]
    foot = base[foot_idx]
    bname = "".join(base)
    name = f"{apex}.{bname}"
    e1, e2 = (b0, b1), (b1, b2)
    txt = f"Cho hình chóp {name} có đáy {bname} vuông tại {rat}, {e1[0]}{e1[1]} = {d1}a, {e2[0]}{e2[1]} = {d2}a, {apex}{foot} vuông góc ({bname}), {apex}{foot} = {h}a."
    solid = {"solid_name": name, "solid_type": "pyramid", "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp {name}"}
    prems = [
        {"id": "p_ra", "role": "premise", "kind": "right_angle", "at": rat, "points": other, "quotes": [f"đáy {bname} vuông tại {rat}"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": list(e1), "value": f"{d1}a", "quotes": [f"{e1[0]}{e1[1]} = {d1}a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": list(e2), "value": f"{d2}a", "quotes": [f"{e2[0]}{e2[1]} = {d2}a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [apex, foot], "points_b": list(base), "quotes": [f"{apex}{foot} vuông góc ({bname})"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, foot], "value": f"{h}a", "quotes": [f"{apex}{foot} = {h}a"]},
    ]
    return {"family": "P75_rtri_pyr", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base), "foot": foot}


def _reg_sq(apex: str, base: tuple[str, str, str, str], side: int, lat: int) -> dict[str, Any]:
    bname = "".join(base)
    name = f"{apex}.{bname}"
    txt = f"Cho hình chóp tứ giác đều {name} có cạnh đáy {side}a, cạnh bên {lat}a."
    solid = {"solid_name": name, "solid_type": "pyramid", "regular": True, "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp tứ giác đều {name}"}
    prems = [
        {"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": f"{side}a", "quotes": [f"cạnh đáy {side}a"]},
        {"id": "p_l", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, base[0]], "value": f"{lat}a", "quotes": [f"cạnh bên {lat}a"]},
    ]
    return {"family": "P75_reg_sq", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base)}


def _reg_tri_pyr(apex: str, base: tuple[str, str, str], side: int, lat: int) -> dict[str, Any]:
    bname = "".join(base)
    name = f"{apex}.{bname}"
    txt = f"Cho hình chóp tam giác đều {name} có cạnh đáy {side}a, cạnh bên {lat}a."
    solid = {"solid_name": name, "solid_type": "pyramid", "regular": True, "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp tam giác đều {name}"}
    prems = [
        {"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": f"{side}a", "quotes": [f"cạnh đáy {side}a"]},
        {"id": "p_l", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, base[0]], "value": f"{lat}a", "quotes": [f"cạnh bên {lat}a"]},
    ]
    return {"family": "P75_reg_tri", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base)}


def _reg_tri_prism(base: tuple[str, str, str], side: int, h: int) -> dict[str, Any]:
    top = [f"{x}'" for x in base]
    name = f"{''.join(base)}.{''.join(top)}"
    txt = f"Cho lăng trụ tam giác đều {name} có {base[0]}{base[1]} = {side}a, {base[0]}{top[0]} = {h}a."
    solid = {"solid_name": name, "solid_type": "prism", "right": True, "regular": True, "base_vertices": list(base), "top_vertices": top, "quote": f"Cho lăng trụ tam giác đều {name}"}
    prems = [
        {"id": "p_b", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], base[1]], "value": f"{side}a", "quotes": [f"{base[0]}{base[1]} = {side}a"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [base[0], top[0]], "value": f"{h}a", "quotes": [f"{base[0]}{top[0]} = {h}a"]},
    ]
    return {"family": "P75_reg_tri_prism", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {**{x: f"base{i}" for i, x in enumerate(base)}, **{x: f"top{i}" for i, x in enumerate(top)}}, "base": list(base), "top": top}


def _rhombus_pyr(apex: str, base: tuple[str, str, str, str], d_ac: int, d_bd: int, h: int) -> dict[str, Any]:
    b0, b1, b2, b3 = base
    bname = "".join(base)
    name = f"{apex}.{bname}"
    txt = f"Cho hình chóp {name} có đáy {bname} là hình thoi với {b0}{b2} = {d_ac}a, {b1}{b3} = {d_bd}a, {apex}{b0} vuông góc ({bname}), {apex}{b0} = {h}a."
    solid = {"solid_name": name, "solid_type": "pyramid", "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp {name}"}
    prems = [
        {"id": "p_shape", "role": "premise", "kind": "polygon_shape", "shape": "rhombus", "points": list(base), "quotes": [f"đáy {bname} là hình thoi"]},
        {"id": "p_d1", "role": "premise", "kind": "length", "measure": "segment", "points": [b0, b2], "value": f"{d_ac}a", "quotes": [f"{b0}{b2} = {d_ac}a"]},
        {"id": "p_d2", "role": "premise", "kind": "length", "measure": "segment", "points": [b1, b3], "value": f"{d_bd}a", "quotes": [f"{b1}{b3} = {d_bd}a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [apex, b0], "points_b": list(base), "quotes": [f"{apex}{b0} vuông góc ({bname})"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, b0], "value": f"{h}a", "quotes": [f"{apex}{b0} = {h}a"]},
    ]
    return {"family": "P75_rhombus_pyr", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base), "foot": b0}


def _right_trap_pyr(apex: str, base: tuple[str, str, str, str], ab: int, ad: int, dc: int, h: int) -> dict[str, Any]:
    a, b, c, d = base
    bname = "".join(base)
    name = f"{apex}.{bname}"
    txt = f"Cho hình chóp {name}, đáy {bname} vuông tại {a}, đáy {bname} vuông tại {d}, {a}{b} = {ab}a, {a}{d} = {ad}a, {d}{c} = {dc}a, {apex}{a} vuông góc ({bname}), {apex}{a} = {h}a."
    solid = {"solid_name": name, "solid_type": "pyramid", "apex": apex, "base_vertices": list(base), "quote": f"Cho hình chóp {name}"}
    prems = [
        {"id": "p_ra1", "role": "premise", "kind": "right_angle", "at": a, "points": [b, d], "quotes": [f"đáy {bname} vuông tại {a}"]},
        {"id": "p_ra2", "role": "premise", "kind": "right_angle", "at": d, "points": [a, c], "quotes": [f"đáy {bname} vuông tại {d}"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": [a, b], "value": f"{ab}a", "quotes": [f"{a}{b} = {ab}a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": [a, d], "value": f"{ad}a", "quotes": [f"{a}{d} = {ad}a"]},
        {"id": "p_e3", "role": "premise", "kind": "length", "measure": "segment", "points": [d, c], "value": f"{dc}a", "quotes": [f"{d}{c} = {dc}a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": [apex, a], "points_b": list(base), "quotes": [f"{apex}{a} vuông góc ({bname})"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": [apex, a], "value": f"{h}a", "quotes": [f"{apex}{a} = {h}a"]},
    ]
    return {"family": "P75_rtrap_pyr", "solid_spec": solid, "chart_premises": prems, "problem_text": txt, "roles": {apex: "apex", **{x: f"base{i}" for i, x in enumerate(base)}}, "apex": apex, "base": list(base), "foot": a}


def _p_mid(req_id: str, out: str, a: str, b: str) -> dict[str, Any]:
    return {"req_id": req_id, "operator_id": "op.midpoint_segment", "output_label": out, "input_refs": {"a": a, "b": b}, "params": {}}


def _p_div(req_id: str, out: str, a: str, b: str, ratio: str) -> dict[str, Any]:
    return {"req_id": req_id, "operator_id": "op.divide_segment_ratio", "output_label": out, "input_refs": {"a": a, "b": b}, "params": {"ratio": ratio}}


def _p_cent(req_id: str, out: str, a: str, b: str, c: str) -> dict[str, Any]:
    return {"req_id": req_id, "operator_id": "op.triangle_centroid", "output_label": out, "input_refs": {"a": a, "b": b, "c": c}, "params": {}}


def _p_proj(req_id: str, out: str, pt: str, pl: list[str]) -> dict[str, Any]:
    return {"req_id": req_id, "operator_id": "op.project_point_to_plane", "output_label": out, "input_refs": {"point": pt, "plane": pl}, "params": {}}


def _p_refl(req_id: str, out: str, pt: str, ctr: str) -> dict[str, Any]:
    return {"req_id": req_id, "operator_id": "op.point_reflection", "output_label": out, "input_refs": {"point": pt, "center": ctr}, "params": {}}


def _role_fp(solid_bundle: dict[str, Any], goals: list[dict[str, Any]], pending: list[dict[str, Any]], cat: str) -> str:
    roles = solid_bundle["roles"]
    def r(x: Any) -> Any:
        if isinstance(x, list):
            return sorted(roles.get(v, "derived")[:4] for v in x)
        return roles.get(x, "derived")[:4]
    parts = [
        f"{cat}|{solid_bundle['family']}|{g['goal_kind']}|{json.dumps({k: r(v) for k, v in sorted(g['operands'].items())}, sort_keys=True)}|pend={len(pending)}"
        for g in goals
    ]
    return " + ".join(parts)


def _load_existing_fingerprints_and_texts() -> tuple[set[str], set[str]]:
    fps: set[str] = set()
    texts: set[str] = set()
    v5_pdir = Path(os.environ["LOCALAPPDATA"]) / "axo-slm/model2-policy/v5_integrated/problems"
    for p in sorted(v5_pdir.glob("*.json")):
        if p.name == "MANIFEST.json":
            continue
        for item in json.loads(p.read_text("utf-8")).get("problems", []):
            fps.add(item["structural_fingerprint"])
            texts.add(item["problem_text"].strip())
    for item in S2.build_prospective_s2_cases():
        texts.add(item["problem_text"].strip())
    return fps, texts


def build_all_75() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    def add(
        cid: str,
        category: str,
        sb: dict[str, Any],
        goals: list[dict[str, Any]],
        pending: list[dict[str, Any]] | None = None,
        *,
        q_text: str,
        min_expected_plans: int = 1,
        notes: str = "",
    ) -> None:
        pend_list = pending or []
        pend_objs = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in pend_list]
        fr = build_initial_frame(
            case_id=cid,
            problem_text=sb["problem_text"],
            solid_spec=sb["solid_spec"],
            chart_premises=sb["chart_premises"],
            pending_constructions=pend_objs,
            length_unit="a",
        )
        assert fr.error_code is None, f"Frame error for {cid}: {fr.error_code} {fr.error_detail}"
        cases.append({
            "case_id": cid,
            "category": category,
            "family": sb["family"],
            "structural_fingerprint": _role_fp(sb, goals, pend_list, category),
            "solid_spec": sb["solid_spec"],
            "chart_premises": sb["chart_premises"],
            "problem_text": sb["problem_text"],
            "full_problem_text": f"{sb['problem_text']} {q_text}",
            "pending": pend_list,
            "goal_specs": [{"goal_kind": g["goal_kind"], "operands": g["operands"], "length_unit": "a"} for g in goals],
            "min_expected_plans": min_expected_plans,
            "notes": notes,
        })

    # 1. dist_point_plane (5)
    add("P75_01_dpp_rect_pyr", "dist_point_plane", _pyr_rect("K", ("E", "F", "G", "H"), 3, 5, 4), [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}}], q_text="Tính d(E, (KFG)).")
    add("P75_02_dpp_rtri_pyr", "dist_point_plane", _pyr_rtri("T", ("M", "N", "P"), 1, 5, 6, 8), [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["T", "N", "P"]}}], q_text="Tính d(M, (TNP)).")
    add("P75_03_dpp_cuboid", "dist_point_plane", _prism_cuboid(("E", "F", "G", "H"), 3, 4, 5), [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["E'", "F", "H"]}}], q_text="Tính d(E, (E'FH)).")
    add("P75_04_dpp_regsq", "dist_point_plane", _reg_sq("K", ("P", "Q", "R", "U"), 6, 5), [{"goal_kind": "distance_point_plane", "operands": {"point": "K", "plane": ["P", "Q", "R"]}}], q_text="Tính d(K, (PQR)).")
    add("P75_05_dpp_rhomb", "dist_point_plane", _rhombus_pyr("T", ("E", "F", "G", "H"), 6, 8, 5), [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["T", "F", "G"]}}], q_text="Tính d(E, (TFG)).")

    # 2. dist_skew_lines (5)
    add("P75_06_skew_cuboid", "dist_skew_lines", _prism_cuboid(("M", "N", "P", "Q"), 4, 5, 7), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["M'", "N"], "line2": ["N'", "P"]}}], q_text="Tính d(M'N, N'P).", min_expected_plans=2)
    add("P75_07_skew_sq_pyr", "dist_skew_lines", _pyr_sq("K", ("E", "F", "G", "H"), 4, 6), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "G"]}}], q_text="Tính d(KF, EG).", min_expected_plans=2)
    add("P75_08_skew_rtri_pyr", "dist_skew_lines", _pyr_rtri("U", ("E", "F", "G"), 1, 4, 7, 9), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["U", "E"], "line2": ["F", "G"]}}], q_text="Tính d(UE, FG).", min_expected_plans=2)
    add("P75_09_skew_regtri_prism", "dist_skew_lines", _reg_tri_prism(("P", "Q", "R"), 4, 5), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P", "P'"], "line2": ["Q", "R"]}}], q_text="Tính d(PP', QR).", min_expected_plans=2)
    add("P75_10_skew_rect_pyr", "dist_skew_lines", _pyr_rect("W", ("E", "F", "G", "H"), 3, 6, 4), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["W", "F"], "line2": ["G", "H"]}}], q_text="Tính d(WF, GH).", min_expected_plans=2)

    # 3. angle_line_plane (5)
    add("P75_11_alp_cuboid", "angle_line_plane", _prism_cuboid(("E", "F", "G", "H"), 3, 5, 4), [{"goal_kind": "angle_line_plane", "operands": {"line": ["E", "G'"], "plane": ["E", "F", "G", "H"]}}], q_text="Tính góc (EG', (EFGH)).")
    add("P75_12_alp_rtri_pyr", "angle_line_plane", _pyr_rtri("K", ("P", "Q", "R"), 1, 5, 6, 7), [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "R"], "plane": ["K", "P", "Q"]}}], q_text="Tính góc (KR, (KPQ)).")
    add("P75_13_alp_sq_pyr", "angle_line_plane", _pyr_sq("T", ("M", "N", "P", "Q"), 4, 5), [{"goal_kind": "angle_line_plane", "operands": {"line": ["T", "P"], "plane": ["M", "N", "P", "Q"]}}], q_text="Tính góc (TP, (MNPQ)).")
    add("P75_14_alp_regtri_prism", "angle_line_plane", _reg_tri_prism(("E", "F", "G"), 3, 4), [{"goal_kind": "angle_line_plane", "operands": {"line": ["E'", "F"], "plane": ["E", "F", "G"]}}], q_text="Tính góc (E'F, (EFG)).")
    add("P75_15_alp_rtrap", "angle_line_plane", _right_trap_pyr("K", ("E", "F", "G", "H"), 4, 3, 2, 5), [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G", "H"]}}], q_text="Tính góc (KG, (EFGH)).")

    # 4. angle_dihedral (5)
    add("P75_16_dih_rtri_pyr", "angle_dihedral", _pyr_rtri("K", ("E", "F", "G"), 1, 4, 5, 6), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}}], q_text="Tính góc giữa (KFG) và (EFG).")
    add("P75_17_dih_sq_pyr", "angle_dihedral", _pyr_sq("T", ("E", "F", "G", "H"), 3, 5), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["T", "F", "G"], "plane2": ["E", "F", "G", "H"]}}], q_text="Tính góc giữa (TFG) và (EFGH).")
    add("P75_18_dih_regtri_prism", "angle_dihedral", _reg_tri_prism(("M", "N", "P"), 4, 3), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "P"]}}], q_text="Tính góc giữa (M'NP) và (MNP).")
    add("P75_19_dih_rect_pyr", "angle_dihedral", _pyr_rect("U", ("P", "Q", "R", "X"), 4, 6, 3), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["U", "R", "X"], "plane2": ["P", "Q", "R", "X"]}}], q_text="Tính góc giữa (URX) và (PQRX).")
    add("P75_20_dih_cuboid", "angle_dihedral", _prism_cuboid(("M", "N", "P", "Q"), 3, 4, 6), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "Q"], "plane2": ["M", "N", "P", "Q"]}}], q_text="Tính góc giữa (M'NQ) và (MNPQ).")

    # 5. intersection_line (5)
    add("P75_21_int_sq_pyr", "intersection_line", _pyr_sq("K", ("E", "F", "G", "H"), 4, 5), [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["K", "E", "G"], "plane2": ["K", "F", "H"]}}], q_text="Tìm giao tuyến của (KEG) và (KFH).")
    add("P75_22_int_cuboid", "intersection_line", _prism_cuboid(("P", "Q", "R", "U"), 2, 5, 4), [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P'", "Q", "U"], "plane2": ["P", "Q", "R", "U"]}}], q_text="Tìm giao tuyến của (P'QU) và (PQRU).")
    add("P75_23_int_mid_sq", "intersection_line", _pyr_sq("T", ("E", "F", "G", "H"), 4, 6), [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["I", "G", "H"], "plane2": ["T", "E", "F"]}}], pending=[_p_mid("p_i", "I", "T", "G")], q_text="I trung điểm TG. Tìm giao tuyến (IGH) và (TEF).")
    add("P75_24_int_regtri", "intersection_line", _reg_tri_prism(("M", "N", "P"), 3, 5), [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "N'"]}}], q_text="Tìm giao tuyến của (M'NP) và (MNN').")
    add("P75_25_int_rect_pyr", "intersection_line", _pyr_rect("K", ("M", "N", "P", "Q"), 4, 5, 6), [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["K", "M", "P"], "plane2": ["K", "N", "Q"]}}], q_text="Tìm giao tuyến của (KMP) và (KNQ).")

    # 6. section (5)
    add("P75_26_sec_cuboid", "section", _prism_cuboid(("E", "F", "G", "H"), 3, 4, 5), [{"goal_kind": "section_area", "operands": {"plane": ["E", "G", "G'"]}}], q_text="Tính diện tích thiết diện (EGG'E').")
    add("P75_27_sec_sq_mid", "section", _pyr_sq("K", ("E", "F", "G", "H"), 4, 6), [{"goal_kind": "section_area", "operands": {"plane": ["J", "G", "H"]}}], pending=[_p_mid("p_j", "J", "K", "F")], q_text="J trung điểm KF. Tính diện tích thiết diện cắt bởi (JGH).")
    add("P75_28_sec_tri_mids", "section", _pyr_rtri("T", ("P", "Q", "R"), 1, 4, 6, 5), [{"goal_kind": "section_area", "operands": {"plane": ["I", "J", "L"]}}], pending=[_p_mid("p1", "I", "T", "P"), _p_mid("p2", "J", "T", "Q"), _p_mid("p3", "L", "T", "R")], q_text="I, J, L trung điểm TP, TQ, TR. Tính diện tích thiết diện (IJL).")
    add("P75_29_sec_cube_construct", "section", _cube(("M", "N", "P", "Q"), 4), [{"goal_kind": "construct_section", "operands": {"plane": ["M'", "N", "Q"]}}], q_text="Dựng thiết diện của hình lập phương cắt bởi (M'NQ).")
    add("P75_30_sec_prism_construct", "section", _reg_tri_prism(("E", "F", "G"), 4, 6), [{"goal_kind": "construct_section", "operands": {"plane": ["I", "F", "G"]}}], pending=[_p_mid("p_i", "I", "E", "E'")], q_text="I trung điểm EE'. Dựng thiết diện qua (IFG).")

    # 7. projection (5)
    add("P75_31_proj_sq_foot", "projection", _pyr_sq("K", ("E", "F", "G", "H"), 4, 4), [{"goal_kind": "segment_length", "operands": {"a": "E", "b": "J"}}], pending=[_p_proj("p_j", "J", "E", ["K", "F", "G"])], q_text="J hình chiếu của E lên (KFG). Tính EJ.")
    add("P75_32_proj_rect_foot", "projection", _pyr_rect("T", ("M", "N", "P", "Q"), 3, 4, 6), [{"goal_kind": "segment_length", "operands": {"a": "M", "b": "I"}}], pending=[_p_proj("p_i", "I", "M", ["T", "N", "P"])], q_text="I hình chiếu của M lên (TNP). Tính MI.")
    add("P75_33_proj_rtri_foot", "projection", _pyr_rtri("W", ("E", "F", "G"), 1, 3, 4, 5), [{"goal_kind": "distance_point_line", "operands": {"point": "J", "line": ["F", "G"]}}], pending=[_p_proj("p_j", "J", "E", ["W", "F", "G"])], q_text="J hình chiếu của E lên (WFG). Tính d(J, FG).")
    add("P75_34_proj_cuboid_foot", "projection", _prism_cuboid(("M", "N", "P", "Q"), 2, 4, 4), [{"goal_kind": "segment_length", "operands": {"a": "M", "b": "I"}}], pending=[_p_proj("p_i", "I", "M", ["M'", "N", "Q"])], q_text="I hình chiếu của M lên (M'NQ). Tính MI.")
    add("P75_35_proj_rhomb_lineplane", "projection", _rhombus_pyr("K", ("E", "F", "G", "H"), 6, 8, 5), [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "F"], "plane": ["E", "F", "G", "H"]}}], q_text="Tính góc giữa KF và mặt phẳng chiếu (EFGH).")

    # 8. aux_plane (5)
    add("P75_36_aux_lp_cuboid", "aux_plane", _prism_cuboid(("E", "F", "G", "H"), 4, 5, 6), [{"goal_kind": "distance_line_plane", "operands": {"line": ["E", "F"], "plane": ["E'", "G", "H"]}}], q_text="Tính d(EF, (E'GH)).")
    add("P75_37_aux_lp_sq", "aux_plane", _pyr_sq("K", ("P", "Q", "R", "U"), 4, 6), [{"goal_kind": "distance_line_plane", "operands": {"line": ["P", "Q"], "plane": ["K", "R", "U"]}}], q_text="Tính d(PQ, (KRU)).")
    add("P75_38_aux_planes_cube", "aux_plane", _cube(("E", "F", "G", "H"), 5), [{"goal_kind": "distance_planes", "operands": {"plane1": ["E'", "F", "H"], "plane2": ["G", "F'", "H'"]}}], q_text="Tính khoảng cách giữa (E'FH) và (GF'H').")
    add("P75_39_aux_planes_rect", "aux_plane", _prism_cuboid(("P", "Q", "R", "U"), 3, 4, 6), [{"goal_kind": "distance_planes", "operands": {"plane1": ["P'", "Q", "U"], "plane2": ["R", "Q'", "U'"]}}], q_text="Tính khoảng cách giữa (P'QU) và (RQ'U').")
    add("P75_40_aux_lp_rect", "aux_plane", _pyr_rect("T", ("E", "F", "G", "H"), 4, 6, 5), [{"goal_kind": "distance_line_plane", "operands": {"line": ["F", "G"], "plane": ["T", "E", "H"]}}], q_text="Tính d(FG, (TEH)).")

    # 9. circumscribed_sphere (5)
    add("P75_41_sph_cuboid_r", "circumscribed_sphere", _prism_cuboid(("E", "F", "G", "H"), 4, 4, 7), [{"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "EFGH.E'F'G'H'", "base": ["E", "F", "G", "H"]}}], q_text="Tính bán kính mặt cầu ngoại tiếp EFGH.E'F'G'H'.")
    add("P75_42_sph_rtri_r", "circumscribed_sphere", _pyr_rtri("K", ("E", "F", "G"), 1, 6, 8, 24), [{"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "K.EFG", "base": ["E", "F", "G"]}}], q_text="Tính bán kính mặt cầu ngoại tiếp K.EFG.")
    add("P75_43_sph_regtri_area", "circumscribed_sphere", _reg_tri_prism(("M", "N", "P"), 6, 8), [{"goal_kind": "circumscribed_sphere_surface_area", "operands": {"solid": "MNP.M'N'P'", "base": ["M", "N", "P"]}}], q_text="Tính diện tích mặt cầu ngoại tiếp MNP.M'N'P'.")
    add("P75_44_sph_sq_vol", "circumscribed_sphere", _pyr_sq("T", ("P", "Q", "R", "U"), 6, 8), [{"goal_kind": "circumscribed_sphere_volume", "operands": {"solid": "T.PQRU", "base": ["P", "Q", "R", "U"]}}], q_text="Tính thể tích khối cầu ngoại tiếp T.PQRU.")
    add("P75_45_sph_regsq_r", "circumscribed_sphere", _reg_sq("K", ("E", "F", "G", "H"), 4, 6), [{"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "K.EFGH", "base": ["E", "F", "G", "H"]}}], q_text="Tính bán kính mặt cầu ngoại tiếp K.EFGH.")

    # 10. multi_goal (5)
    add("P75_46_mg_cuboid", "multi_goal", _prism_cuboid(("M", "N", "P", "Q"), 3, 4, 12), [
        {"goal_kind": "segment_length", "operands": {"a": "M", "b": "P'"}},
        {"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P", "Q"], "top_vertices": ["M'", "N'", "P'", "Q'"]}},
        {"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["M'", "N", "Q"]}},
    ], q_text="Tính MP', thể tích MNPQ.M'N'P'Q' và d(M, (M'NQ)).")
    add("P75_47_mg_rtri", "multi_goal", _pyr_rtri("K", ("E", "F", "G"), 1, 3, 4, 12), [
        {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}},
        {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}},
        {"goal_kind": "circumscribed_sphere_radius", "operands": {"solid": "K.EFG", "base": ["E", "F", "G"]}},
    ], q_text="Tính d(E, (KFG)), góc ((KFG),(EFG)) và R ngoại tiếp K.EFG.")
    add("P75_48_mg_sq", "multi_goal", _pyr_sq("T", ("P", "Q", "R", "U"), 4, 6), [
        {"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["P", "Q", "R", "U"]}},
        {"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "P"], "line2": ["Q", "U"]}},
        {"goal_kind": "angle_line_plane", "operands": {"line": ["T", "R"], "plane": ["P", "Q", "R", "U"]}},
    ], q_text="Tính V(T.PQRU), d(TP, QU) và góc (TR, (PQRU)).")
    add("P75_49_mg_regtri_prism", "multi_goal", _reg_tri_prism(("E", "F", "G"), 4, 6), [
        {"goal_kind": "solid_volume", "operands": {"base": ["E", "F", "G"], "top_vertices": ["E'", "F'", "G'"]}},
        {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["E'", "F", "G"], "plane2": ["E", "F", "G"]}},
    ], q_text="Tính V(EFG.E'F'G') và góc ((E'FG),(EFG)).")
    add("P75_50_mg_rect_pyr", "multi_goal", _pyr_rect("K", ("M", "N", "P", "Q"), 3, 5, 4), [
        {"goal_kind": "polygon_area", "operands": {"points": ["K", "N", "P"]}},
        {"goal_kind": "distance_line_plane", "operands": {"line": ["M", "N"], "plane": ["K", "P", "Q"]}},
    ], q_text="Tính S(KNP) và d(MN, (KPQ)).")

    # 11. multi_plan (5)
    add("P75_51_mp_cuboid_skew", "multi_plan", _prism_cuboid(("E", "F", "G", "H"), 3, 4, 5), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["E'", "F"], "line2": ["F'", "G"]}}], q_text="Tính d(E'F, F'G) theo nhiều phương án.", min_expected_plans=2)
    add("P75_52_mp_sq_skew", "multi_plan", _pyr_sq("T", ("P", "Q", "R", "U"), 4, 8), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "P"], "line2": ["Q", "U"]}}], q_text="Tính d(TP, QU).", min_expected_plans=2)
    add("P75_53_mp_rtri_dpp", "multi_plan", _pyr_rtri("K", ("M", "N", "P"), 1, 5, 12, 8), [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "N", "P"]}}], q_text="Tính d(M, (KNP)).", min_expected_plans=2)
    add("P75_54_mp_regtri_skew", "multi_plan", _reg_tri_pyr("T", ("E", "F", "G"), 4, 4), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "E"], "line2": ["F", "G"]}}], q_text="Tính d(TE, FG).", min_expected_plans=2)
    add("P75_55_mp_regtri_prism_skew", "multi_plan", _reg_tri_prism(("M", "N", "P"), 6, 4), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["M", "M'"], "line2": ["N", "P"]}}], q_text="Tính d(MM', NP).", min_expected_plans=2)

    # 12. deep_search (5) — derived chain + downstream multi-step goal
    add("P75_56_deep_centroid_dpp", "deep_search", _pyr_sq("K", ("E", "F", "G", "H"), 6, 9), [{"goal_kind": "distance_point_plane", "operands": {"point": "J", "plane": ["K", "E", "G"]}}], pending=[_p_cent("p_j", "J", "K", "F", "G")], q_text="J trọng tâm KFG. Tính d(J, (KEG)).")
    add("P75_57_deep_ratio_dpl", "deep_search", _pyr_rect("T", ("M", "N", "P", "Q"), 4, 6, 8), [{"goal_kind": "distance_point_line", "operands": {"point": "I", "line": ["P", "Q"]}}], pending=[_p_div("p_i", "I", "T", "M", "1/4")], q_text="I thuộc TM với TI = 1/4 TM. Tính d(I, PQ).")
    add("P75_58_deep_reflect_skew", "deep_search", _pyr_sq("K", ("P", "Q", "R", "U"), 4, 4), [{"goal_kind": "distance_point_plane", "operands": {"point": "L", "plane": ["K", "Q", "R"]}}], pending=[_p_refl("p_l", "L", "P", "Q")], q_text="L đối xứng P qua Q. Tính d(L, (KQR)).")
    add("P75_59_deep_two_mids_dpp", "deep_search", _prism_cuboid(("M", "N", "P", "Q"), 4, 6, 8), [{"goal_kind": "distance_point_plane", "operands": {"point": "I", "plane": ["J", "N", "Q"]}}], pending=[_p_mid("p_i", "I", "M", "P'"), _p_mid("p_j", "J", "M", "M'")], q_text="I trung điểm MP', J trung điểm MM'. Tính d(I, (JNQ)).")
    add("P75_60_deep_centroid_ang", "deep_search", _pyr_rtri("T", ("E", "F", "G"), 1, 6, 6, 9), [{"goal_kind": "angle_line_plane", "operands": {"line": ["T", "J"], "plane": ["E", "F", "G"]}}], pending=[_p_cent("p_j", "J", "E", "F", "G")], q_text="J trọng tâm EFG. Tính góc (TJ, (EFG)).")

    # 13. near_budget (5) — multi-candidate rhombus/trapezoid/prism frames with multiple auxiliary branches
    add("P75_61_nb_rtrap_dih", "near_budget", _right_trap_pyr("T", ("P", "Q", "R", "U"), 6, 4, 3, 5), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["T", "Q", "R"], "plane2": ["P", "Q", "R", "U"]}}], pending=[_p_mid("p_i", "I", "T", "R"), _p_mid("p_j", "J", "P", "Q")], q_text="I trung điểm TR, J trung điểm PQ. Tính góc ((TQR),(PQRU)).")
    add("P75_62_nb_rhomb_skew", "near_budget", _rhombus_pyr("K", ("M", "N", "P", "Q"), 6, 8, 6), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "N"], "line2": ["P", "Q"]}}], q_text="Tính d(KN, PQ).")
    add("P75_63_nb_cuboid_two_mids_skew", "near_budget", _prism_cuboid(("E", "F", "G", "H"), 4, 6, 8), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["I", "G"], "line2": ["J", "H"]}}], pending=[_p_mid("p_i", "I", "E", "E'"), _p_mid("p_j", "J", "F'", "G'")], q_text="I trung điểm EE', J trung điểm F'G'. Tính d(IG, JH).")
    add("P75_64_nb_rtrap_dpp", "near_budget", _right_trap_pyr("K", ("M", "N", "P", "Q"), 8, 4, 4, 6), [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "N", "P"]}}], q_text="Tính d(M, (KNP)).")
    add("P75_65_nb_rhomb_dpp_mid", "near_budget", _rhombus_pyr("T", ("P", "Q", "R", "U"), 8, 6, 4), [{"goal_kind": "distance_point_plane", "operands": {"point": "I", "plane": ["T", "Q", "R"]}}], pending=[_p_mid("p_i", "I", "P", "R"), _p_mid("p_j", "J", "T", "P")], q_text="I trung điểm PR, J trung điểm TP. Tính d(I, (TQR)).")

    # 14. m0_fast (5) — direct baseline where M0 succeeds in few expansions
    add("P75_66_m0_cube_diag", "m0_fast", _cube(("E", "F", "G", "H"), 5), [{"goal_kind": "segment_length", "operands": {"a": "E", "b": "G'"}}], q_text="Tính đường chéo EG'.")
    add("P75_67_m0_cuboid_vol", "m0_fast", _prism_cuboid(("P", "Q", "R", "U"), 4, 5, 7), [{"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "U"], "top_vertices": ["P'", "Q'", "R'", "U'"]}}], q_text="Tính V(PQRU.P'Q'R'U').")
    add("P75_68_m0_sq_vol", "m0_fast", _pyr_sq("K", ("M", "N", "P", "Q"), 5, 9), [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["M", "N", "P", "Q"]}}], q_text="Tính V(K.MNPQ).")
    add("P75_69_m0_rtri_area", "m0_fast", _pyr_rtri("T", ("P", "Q", "R"), 1, 6, 8, 10), [{"goal_kind": "polygon_area", "operands": {"points": ["P", "Q", "R"]}}], q_text="Tính S(PQR).")
    add("P75_70_m0_regtri_vol", "m0_fast", _reg_tri_pyr("W", ("E", "F", "G"), 6, 6), [{"goal_kind": "solid_volume", "operands": {"apex": "W", "base": ["E", "F", "G"]}}], q_text="Tính V(W.EFG).")

    # 15. policy_opportunity (5) — larger candidate pool / oblique feet where guidance helps prune dead branches
    add("P75_71_po_foot_b1_sq", "policy_opportunity", _pyr_sq("K", ("E", "F", "G", "H"), 4, 6, foot_idx=1), [{"goal_kind": "distance_point_plane", "operands": {"point": "F", "plane": ["K", "G", "H"]}}], pending=[_p_mid("p_m", "M", "E", "G")], q_text="M trung điểm EG, KF vuông góc đáy. Tính d(F, (KGH)).")
    add("P75_72_po_foot_b1_rect", "policy_opportunity", _pyr_rect("T", ("M", "N", "P", "Q"), 4, 6, 5, foot_idx=1), [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "N"], "line2": ["P", "Q"]}}], pending=[_p_mid("p_i", "I", "M", "P")], q_text="TN vuông góc đáy, I trung điểm MP. Tính d(TN, PQ).")
    add("P75_73_po_cuboid_dpl_mid", "policy_opportunity", _prism_cuboid(("M", "N", "P", "Q"), 3, 5, 6), [{"goal_kind": "distance_point_line", "operands": {"point": "I", "line": ["N'", "Q'"]}}], pending=[_p_mid("p_i", "I", "M", "P"), _p_mid("p_j", "J", "M'", "Q")], q_text="I trung điểm MP, J trung điểm M'Q. Tính d(I, N'Q').")
    add("P75_74_po_rtri_foot_b2", "policy_opportunity", _pyr_rtri("K", ("E", "F", "G"), 1, 6, 8, 5, foot_idx=2), [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "E", "F"], "plane2": ["E", "F", "G"]}}], pending=[_p_mid("p_i", "I", "E", "F")], q_text="KG vuông góc đáy, I trung điểm EF. Tính góc ((KEF),(EFG)).")
    add("P75_75_po_regsq_dpl_cent", "policy_opportunity", _reg_sq("T", ("M", "N", "P", "Q"), 6, 7), [{"goal_kind": "distance_point_line", "operands": {"point": "I", "line": ["T", "P"]}}], pending=[_p_cent("p_i", "I", "M", "N", "P"), _p_mid("p_j", "J", "T", "M")], q_text="I trọng tâm MNP, J trung điểm TM. Tính d(I, TP).")

    return cases


def main() -> int:
    os.environ["ALLOW_LIVE_AI"] = "0"
    v5_fps, v5_texts = _load_existing_fingerprints_and_texts()
    cases = build_all_75()
    cat_counts = dict(Counter(c["category"] for c in cases))
    assert len(cases) == 75, len(cases)
    assert len(cat_counts) == 15 and all(v == 5 for v in cat_counts.values()), cat_counts

    case_ids = {c["case_id"] for c in cases}
    full_texts = {c["full_problem_text"].strip() for c in cases}
    base_texts = {c["problem_text"].strip() for c in cases}
    fps = {c["structural_fingerprint"] for c in cases}
    assert len(case_ids) == 75
    assert not (base_texts & v5_texts), f"Text overlap: {base_texts & v5_texts}"
    assert not (full_texts & v5_texts), f"Full text overlap: {full_texts & v5_texts}"
    assert not (fps & v5_fps), f"Fingerprint overlap: {fps & v5_fps}"

    payload = {
        "schema_version": "axo-prospective-75-construction-benchmark/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "generation_policy": "Geometric + algebraic well-posedness ONLY; ZERO Model 2 policy calls or search tuning during creation.",
        "total_cases": len(cases),
        "categories_count": len(cat_counts),
        "category_counts": cat_counts,
        "overlap_vs_v5_integrated_and_s2": {
            "base_problem_text_overlap": 0,
            "full_problem_text_overlap": 0,
            "structural_fingerprint_overlap": 0,
        },
        "cases": cases,
    }
    raw = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    OUT_PATH.write_text(raw, encoding="utf-8", newline="\n")
    sha = hashlib.sha256(OUT_PATH.read_bytes()).hexdigest()
    print(json.dumps({"total": len(cases), "categories": len(cat_counts), "sha256": sha, "out": str(OUT_PATH)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
