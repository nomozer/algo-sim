"""Construct, verify, deduplicate, and lock the multi-capability Phase 10 dataset & holdout."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import sys
from typing import Any

import sympy as sp

RUN = Path(__file__).resolve().parents[1]
REPO = Path(__file__).resolve().parents[6]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2  # noqa: E402
from app.simulation.geometry_functions import typed_fact_next as tfn  # noqa: E402
from build_slm_v10_curated_dataset import norm_exact_text, skeleton_key  # noqa: E402
from evaluate_learning import norm_sections, structured_oracle  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402


# Disjoint vertex pools to reduce lexical memorization and guarantee zero skeleton collision.
TRI_POOLS = [
    ("A", "B", "C"), ("D", "E", "F"), ("M", "N", "P"), ("H", "K", "L"),
    ("P", "Q", "R"), ("X", "Y", "Z"), ("E", "G", "H"), ("B", "D", "F"),
]
QUAD_POOLS = [
    ("A", "B", "C", "D"), ("M", "N", "P", "Q"), ("E", "F", "G", "H"),
    ("D", "H", "V", "K"), ("K", "L", "M", "N"), ("P", "Q", "R", "T"),
    ("B", "C", "D", "E"), ("A", "C", "E", "G"),
]
APEX_POOL = ["S", "O", "I", "K"]


def _q(val: int | sp.Expr, symbolic: bool, unit: str = "a") -> str:
    s = str(val)
    if not symbolic:
        return s
    return unit if s == "1" else f"{s}{unit}"


def _verify_record(rec: dict[str, Any], gen: dict[str, Any]) -> dict[str, Any] | None:
    """Strictly verify lossless r2 round-trip, Source Gate, Exact Kernel, oracle, and witnesses."""
    gold = rec["canonical"]
    try:
        enc = w2.encode(gold)
        raw = json.dumps(enc, ensure_ascii=False, separators=(",", ":"))
        low = w2.lower(gold["problem_text"], raw)
    except Exception:
        return None
    if norm_sections(gold) != norm_sections(low):
        return None

    src_ok, _ = gen["check_raw_source_gate"](gold["problem_text"], low)
    live = gen["run_typed_fact_next_v2_route"](low)
    expected = rec["expected_status"]
    if expected == "SERVED":
        if not src_ok or live.status != "SERVED":
            return None
        formulas = rec.get("exact_oracle_formulas") or {}
        if formulas:
            if not structured_oracle(rec.get("oracle") or {}, formulas, live.answer_exact, gen["equivalent_number"]):
                return None
        elif live.answer_exact:
            return None
        resp = gen["build_adapter4_response"](live, gold["problem_text"])
        scene = (resp.get("envelope") or {}).get("scene3d") or {}
        objs = {o["id"]: o for o in scene.get("objects", [])}
        wits = rec.get("witnesses") or []
        try:
            if not objs or (wits and not all(gen["verify_witness"](w, resp, objs) for w in wits)):
                return None
        except Exception:
            return None
    else:
        accepted = set(rec.get("accepted_refusal_codes") or ([rec["refusal_code"]] if rec.get("refusal_code") else []))
        if live.status != "REFUSED" or live.scene3d or (accepted and live.code not in accepted):
            return None

    return {
        **rec,
        "text": gold["problem_text"],
        "canonical": low,
        "encoded_r2": enc,
        "r2_json": raw,
        "verified": True,
        "skeleton": skeleton_key(gold["problem_text"]),
        "norm_text": norm_exact_text(gold["problem_text"]),
    }


def _make_oracle_meta(formulas: dict[str, str], symbolic: bool, dim_map: dict[str, int], unit: str = "a") -> dict[str, dict[str, Any]]:
    out = {}
    for k, expr_s in formulas.items():
        d = dim_map[k]
        out[k] = {"dim": d if symbolic and d > 0 else 0, "unit": unit if symbolic and d > 0 else None}
    return out


def _cap_flags(payload: dict[str, Any]) -> dict[str, bool]:
    d = payload.get("described_points") or []
    curved = any(s.get("solid_type") in ("cone", "cylinder", "sphere", "cone_frustum") for s in payload.get("solids") or [])
    construct = not payload.get("math_goals") and any(g.get("kind") != "construct_object" for g in payload.get("simulation_goals") or [])
    nested = any(any(tfn.is_described_ref(op) for op in tfn.DescribedPointSpec.model_validate(p).point_operands()) for p in d)
    multi = (len(payload.get("math_goals") or []) + max(0, len(payload.get("simulation_goals") or []) - len(payload.get("solids") or []))) >= 2
    return {
        "curved": curved,
        "construction_only": construct,
        "anonymous_points": bool(d),
        "nested": nested,
        "section": bool(payload.get("derived_sections")),
        "multi_goal": multi,
        "negative": bool(payload.get("unresolved")) or False,
    }


def build_poly_problem(
    *,
    case_id: str,
    host: str,
    goal_kind: str,
    style: str,
    pool_idx: int,
    dims: tuple[int, int, int],
    symbolic: bool,
    stage: int,
    stratum: str = "train",
) -> dict[str, Any]:
    """Parametric multi-style generator spanning polyhedra, angles, distances, nested @d, sections, multi-goal."""
    apex = APEX_POOL[pool_idx % len(APEX_POOL)]
    if apex in ("A", "B", "C", "D") and host != "tetrahedron":
        apex = "S"
    rect = host in ("square_pyramid", "cube", "cuboid")
    base = list(QUAD_POOLS[pool_idx % len(QUAD_POOLS)] if rect else TRI_POOLS[pool_idx % len(TRI_POOLS)])
    if apex in base:
        apex = "S" if "S" not in base else "O"
    u, v, w = base[:3]
    z = base[-1]
    top = [p + "'" for p in base]
    poly = host in ("tetrahedron", "square_pyramid")
    x, y, h = dims
    if host in ("square_pyramid", "cube"):
        y = x
    if host == "cube":
        h = x

    top_apex = top[0]
    p_apex = apex if poly else top_apex
    notation = f"{apex}.{''.join(base)}" if poly else f"{''.join(base)}.{''.join(top)}"
    host_names = {
        "tetrahedron": "tứ diện" if style != "holdout_syn" else "hình chóp tam giác",
        "square_pyramid": "hình chóp" if style != "exam" else "khối chóp tứ giác",
        "right_prism": "hình lăng trụ đứng" if style != "holdout_syn" else "lăng trụ đứng",
        "oblique_prism": "hình lăng trụ xiên" if style != "holdout_syn" else "khối lăng trụ",
        "cube": "hình lập phương",
        "cuboid": "hình hộp chữ nhật",
    }
    sid = "s1"
    intro_verb = {
        "textbook": "Cho",
        "compact": "Cho",
        "exam": "Xét",
        "reordered": "Cho",
        "colloquial": "Trong không gian, cho",
        "val_a": "Trong không gian, xét",
        "val_b": "Cho trước",
        "holdout_syn": "Cho một",
        "holdout_s2": "Xét trong không gian, cho",
        "holdout_s3": "Xét một",
        "holdout_s3b": "Trong không gian, xét",
    }.get(style, "Cho")
    header = f"{intro_verb} {host_names[host]} {notation}"

    premises: list[dict[str, Any]] = []
    clauses: list[str] = []

    def add_p(kind: str, quote: str, show: bool = True, **args: Any) -> None:
        premises.append({"kind": kind, "args": args, "solid_id": sid, "quote": quote})
        if show:
            clauses.append(quote)

    def add_len(p1: str, p2: str, val: int) -> None:
        q = _q(val, symbolic)
        if style == "holdout_syn":
            add_p("segment_length", f"độ dài cạnh {p1}{p2} bằng {q}", segment=[p1, p2], value=q)
        elif style == "colloquial":
            add_p("segment_length", f"cạnh {p1}{p2} = {q}", segment=[p1, p2], value=q)
        else:
            add_p("segment_length", f"Biết {p1}{p2} = {q}", segment=[p1, p2], value=q)

    if not poly and host != "oblique_prism":
        add_p("right_prism", header, show=False, base=base, top=top)

    if host == "cube":
        add_p("regular_polygon", header, show=False, vertices=base)
        add_p("equal_length", header, show=False, segment_a=[u, p_apex], segment_b=[u, v])
        add_len(u, v, x)
    elif host == "square_pyramid":
        sq_txt = (
            f"có mặt đáy {''.join(base)} là hình vuông cạnh {_q(x, symbolic)}"
            if style == "holdout_syn"
            else f"Đáy {''.join(base)} là hình vuông cạnh {_q(x, symbolic)}"
        )
        add_p("regular_polygon", sq_txt, vertices=base, side=_q(x, symbolic))
    elif rect:
        add_p("rectangle", header, show=False, vertices=base)
        add_len(u, v, x)
        add_len(u, z, y)
    else:
        rt_txt = (
            f"đáy {''.join(base)} vuông tại đỉnh {u}"
            if style == "holdout_syn"
            else f"Đáy {''.join(base)} là tam giác vuông tại {u}"
        )
        add_p("right_angle", rt_txt, vertex=u, rays=[v, w])
        add_len(u, v, x)
        add_len(u, w, y)

    if poly or host == "oblique_prism":
        foot = v if host == "oblique_prism" else u
        perp_txt = (
            f"đường thẳng {p_apex}{foot} vuông góc với mặt phẳng ({''.join(base)})"
            if style == "holdout_syn"
            else f"{p_apex}{foot} vuông góc với ({''.join(base)})"
        )
        add_p("perpendicular_line_plane", perp_txt, line=[p_apex, foot], plane=base)
        add_len(p_apex, foot, h)
    elif host != "cube":
        add_len(u, p_apex, h)

    if style == "reordered":
        clauses.reverse()
    elif style == "holdout_syn" and len(clauses) >= 2:
        clauses = clauses[1:] + clauses[:1]

    # Exact coordinates for oracle computation
    coords: dict[str, sp.Matrix] = {u: sp.Matrix((0, 0, 0)), v: sp.Matrix((x, 0, 0))}
    if rect:
        coords.update({w: sp.Matrix((x, y, 0)), z: sp.Matrix((0, y, 0))})
    else:
        coords[w] = sp.Matrix((0, y, 0))
    if poly:
        coords[p_apex] = sp.Matrix((0, 0, h))
    else:
        shift = sp.Matrix(((x if host == "oblique_prism" else 0), 0, h))
        coords.update({ti: coords[bi] + shift for ti, bi in zip(top, base, strict=True)})

    solids = [{"solid_id": sid, "solid_type": "pyramid" if poly else "prism", "notation": notation, "quote": header}]
    sim_goals = [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": sid, "quote": header}]
    described: list[dict[str, Any]] = []
    math_goals: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    witnesses: list[dict[str, Any]] = []
    formulas: dict[str, str] = {}
    dim_map: dict[str, int] = {}

    ask_prefix = {
        "textbook": "Tính",
        "compact": "Tính",
        "exam": "Hãy xác định",
        "reordered": "Yêu cầu tính",
        "colloquial": "Tìm",
        "val_a": "Hãy tìm",
        "val_b": "Tính toán",
        "holdout_syn": "Hãy tính",
        "holdout_s2": "Tìm giá trị",
        "holdout_s3": "Xác định",
    }.get(style, "Tính")
    if style in ("holdout_s2", "holdout_s3", "val_b"):
        ask_prefix = {"val_b": "Xác định", "holdout_s2": "Hãy tính", "holdout_s3": "Tìm"}[style]

    vol_noun = {
        "tetrahedron": "tứ diện",
        "square_pyramid": "khối chóp",
        "right_prism": "khối lăng trụ",
        "oblique_prism": "khối lăng trụ",
        "cube": "khối lập phương",
        "cuboid": "khối hộp chữ nhật",
    }[host]
    mid_lbl = next(ch for ch in ("M", "I", "J", "N", "E") if ch not in base and ch != p_apex)

    def append_vol() -> None:
        gid = f"q{len(math_goals) + 1}"
        gq = f"{ask_prefix} thể tích {vol_noun} {notation}"
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "volume", "solid_id": sid, "target": {"solid_id": sid}, "quote": gq})
        vol = sp.Rational(x * y * h, (1 if rect else 2) * (3 if poly else 1))
        formulas[gid] = str(vol)
        dim_map[gid] = 3

    def append_dist_pt_plane() -> None:
        # Distance from apex/midpoint or base vertex to slanted plane (p_apex, v, w or z)
        gid = f"q{len(math_goals) + 1}"
        # dist from u to (p_apex, v, z) when poly/cube/cuboid or (p_apex, v, w) when triangular
        p3 = w if not rect else z
        pln = [p_apex, v, p3]
        if host == "oblique_prism":
            pt = u
            pln = [p_apex, v, w]
        elif not poly:
            pt = top[1] if rect else top[2]
            pln = [u, v, p_apex]
            # Wait: u, v, p_apex all on plane u-v-z? Pick u to (p_apex, v, p3)!
            pt = u
            pln = [p_apex, v, p3]
        else:
            pt = u
        a, b, c = coords[pln[0]], coords[pln[1]], coords[pln[2]]
        nvec = (b - a).cross(c - a)
        dist = abs((coords[pt] - a).dot(nvec)) / nvec.norm()
        gq = f"{ask_prefix} khoảng cách từ {pt} đến mặt phẳng ({''.join(pln)})"
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "distance", "solid_id": sid, "target": {"point": pt, "plane": pln}, "quote": gq})
        formulas[gid] = str(dist)
        dim_map[gid] = 1

    def append_ang_lp() -> None:
        gid = f"q{len(math_goals) + 1}"
        other = w if not rect else z
        line = [p_apex, other]
        p_vec = coords[other] - coords[p_apex]
        nvec = sp.Matrix((0, 0, 1))
        sin_sq = (p_vec.dot(nvec) ** 2) / p_vec.dot(p_vec)
        cos_sq = sp.simplify(1 - sin_sq)
        gq = f"{ask_prefix} góc giữa đường thẳng {''.join(line)} và mặt phẳng ({''.join(base)})"
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "angle", "solid_id": sid, "target": {"line": line, "plane": base}, "quote": gq})
        formulas[gid] = str(cos_sq)
        dim_map[gid] = 0

    def append_dist_midpoint_line() -> None:
        gid = f"q{len(math_goals) + 1}"
        edge = [p_apex, v]
        add_p("midpoint", f"Gọi {mid_lbl} là trung điểm của {''.join(edge)}", show=True, point=mid_lbl, segment=edge)
        mid = (coords[p_apex] + coords[v]) / 2
        gq = f"{ask_prefix} khoảng cách từ {mid_lbl} đến đường thẳng {u}{w}"
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "distance", "solid_id": sid, "target": {"point": mid_lbl, "line": [u, w]}, "quote": gq})
        dvec = coords[w] - coords[u]
        formulas[gid] = str((mid - coords[u]).cross(dvec).norm() / dvec.norm())
        dim_map[gid] = 1

    def append_described_area(nested_mode: str = "none") -> None:
        gid = f"q{len(math_goals) + 1}"
        edge = [p_apex, v]
        desc1 = f"trung điểm của {''.join(edge)}"
        described.append({"described_id": "m1", "kind": "midpoint", "segment": edge, "quote": desc1})
        pt1 = (coords[edge[0]] + coords[edge[1]]) / 2
        if nested_mode == "proj_on_base":
            # Projection of midpoint of p_apex-v onto base
            desc2 = f"hình chiếu vuông góc của {desc1} lên mặt phẳng ({''.join(base)})"
            described.append({"described_id": "h1", "kind": "orthogonal_projection", "point": "@m1", "plane": base, "quote": desc2})
            proj = sp.Matrix((pt1[0], pt1[1], 0))
            edge2 = [p_apex, z]
            desc3 = f"trung điểm của {''.join(edge2)}"
            described.append({"described_id": "m2", "kind": "midpoint", "segment": edge2, "quote": desc3})
            pt_m2 = (coords[edge2[0]] + coords[edge2[1]]) / 2
            gq = f"{ask_prefix} diện tích tam giác tạo bởi {u}, {desc2} và {desc3}"
            poly_refs = [u, "@h1", "@m2"]
            pA, pB, pC = coords[u], proj, pt_m2
        elif nested_mode == "double_midpoint":
            edge2 = [p_apex, z]
            desc2 = f"trung điểm của {''.join(edge2)}"
            described.append({"described_id": "m2", "kind": "midpoint", "segment": edge2, "quote": desc2})
            desc3 = f"trung điểm của đoạn nối {desc1} với {desc2}"
            described.append({"described_id": "m3", "kind": "midpoint", "segment": ["@m1", "@m2"], "quote": desc3})
            pt3 = (pt1 + (coords[edge2[0]] + coords[edge2[1]]) / 2) / 2
            gq = f"{ask_prefix} diện tích tam giác tạo bởi {desc3}, {u} và {w}"
            poly_refs = ["@m3", u, w]
            pA, pB, pC = pt3, coords[u], coords[w]
        elif nested_mode == "nested_midpoint":
            desc2 = f"trung điểm của đoạn nối {z} với {desc1}"
            described.append({"described_id": "m2", "kind": "midpoint", "segment": [z, "@m1"], "quote": desc2})
            pt2 = (coords[z] + pt1) / 2
            gq = f"{ask_prefix} diện tích tam giác tạo bởi {desc2}, {u} và {w}"
            poly_refs = ["@m2", u, w]
            pA, pB, pC = pt2, coords[u], coords[w]
            witnesses.append({"goal_kind": "nested_midpoint_triangle", "operands": {"other_vertices": [u, w], "segment": edge, "outer_endpoint": z}})
        else:
            gq = f"{ask_prefix} diện tích tam giác tạo bởi {desc1}, {u} và {w}"
            poly_refs = ["@m1", u, w]
            pA, pB, pC = pt1, coords[u], coords[w]
            witnesses.append({
                "goal_kind": "described_triangle",
                "operands": {"other_vertices": [u, w], "segment": edge, "outer_endpoint": z},
            })
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "area", "solid_id": sid, "target": {"polygon": poly_refs}, "quote": gq})
        formulas[gid] = str((pB - pA).cross(pC - pA).norm() / 2)
        dim_map[gid] = 2

    def append_midpoint_construction() -> None:
        edge = [p_apex, w]
        add_p("midpoint", f"Gọi {mid_lbl} là trung điểm của {''.join(edge)}", show=True, point=mid_lbl, segment=edge)
        q = f"Dựng điểm {mid_lbl}"
        clauses.append(q)
        sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "highlight_geometry", "target_refs": [mid_lbl], "quote": q})
        witnesses.append({"goal_kind": "midpoint", "operands": {"point": mid_lbl, "segment": edge}})

    def append_constrained_section() -> None:
        edge = [p_apex, w]
        add_p("midpoint", f"Gọi {mid_lbl} là trung điểm của {''.join(edge)}", show=True, point=mid_lbl, segment=edge)
        q = f"Dựng thiết diện của hình cắt bởi mặt phẳng ({u}{v}{mid_lbl})"
        clauses.append(q)
        sections.append({
            "section_id": "sec",
            "target_solid_id": sid,
            "plane_kind": "constrained",
            "constraints": [{"kind": "contains_points", "operands": [u, v, mid_lbl]}],
            "quote": q,
        })
        sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "sec", "quote": q})

    def append_intersection_line() -> None:
        pl1, pl2 = [u, v, w], [p_apex, u, v]
        q = f"Dựng giao tuyến của hai mặt phẳng ({''.join(pl1)}) và ({''.join(pl2)})"
        clauses.append(q)
        sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_intersection_line", "target_planes": [pl1, pl2], "quote": q})
        witnesses.append({"goal_kind": "construct_intersection_line", "operands": {"plane1": pl1, "plane2": pl2}})

    premise_end = len(clauses)
    if goal_kind == "volume":
        append_vol()
    elif goal_kind == "dist_pt_plane":
        append_dist_pt_plane()
    elif goal_kind == "ang_lp":
        append_ang_lp()
    elif goal_kind == "dist_midpoint_line":
        append_dist_midpoint_line()
    elif goal_kind == "described_area":
        append_described_area("none")
    elif goal_kind == "proj_midpoint_area":
        append_described_area("proj_on_base")
    elif goal_kind == "double_midpoint_area":
        append_described_area("double_midpoint")
    elif goal_kind == "midpoint_construction":
        append_midpoint_construction()
    elif goal_kind == "constrained_section":
        append_constrained_section()
    elif goal_kind == "intersection_line":
        append_intersection_line()
    elif goal_kind == "multi_area_volume":
        append_described_area("none")
        append_vol()
    elif goal_kind == "multi_dist_volume":
        append_dist_pt_plane()
        append_vol()
    elif goal_kind == "multi_constructions":
        append_intersection_line()
        append_midpoint_construction()
    else:
        raise ValueError(goal_kind)

    prem_clauses = clauses[:premise_end]
    goal_clauses = clauses[premise_end:]
    sep = "; " if style in ("compact", "val_a", "holdout_s2", "holdout_s3b") else (", " if style == "holdout_s3" else ". ")
    prem_str = sep.join(prem_clauses)
    goal_str = ". ".join(goal_clauses)
    text = f"{header}. {prem_str}. {goal_str}." if prem_str else f"{header}. {goal_str}."
    payload: dict[str, Any] = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": text,
        "solids": solids,
        "premises": premises,
        "simulation_goals": sim_goals,
    }
    if described:
        payload["described_points"] = described
    if sections:
        payload["derived_sections"] = sections
    if math_goals:
        payload["math_goals"] = math_goals
    if symbolic:
        payload["length_unit"] = "a"

    return {
        "case_id": case_id,
        "group": f"{host}/{goal_kind}",
        "host": host,
        "stratum": stratum,
        "stage": stage,
        "style": style,
        "capability": _cap_flags(payload),
        "canonical": payload,
        "oracle": _make_oracle_meta(formulas, symbolic, dim_map),
        "exact_oracle_formulas": formulas,
        "witnesses": witnesses,
        "expected_status": "SERVED",
    }


def build_curved_problem(
    *,
    case_id: str,
    host: str,
    pattern: str,
    with_section: bool,
    style: str,
    name_idx: int,
    r: int,
    h: int,
    symbolic: bool,
    stage: int,
    stratum: str = "train",
) -> dict[str, Any]:
    names = ["(N)", "(T)", "(C)", "(H)", "(K)", "(M)", "(P)", "(Q)"]
    notat = names[name_idx % len(names)]
    surf = {"cone": "hình nón", "cylinder": "hình trụ", "sphere": "mặt cầu"}[host]
    sol_noun = {"cone": "khối nón", "cylinder": "khối trụ", "sphere": "khối cầu"}[host]
    rq = _q(r, symbolic)
    hq = _q(h, symbolic)

    if host == "sphere":
        dim_s = f"có bán kính bằng {rq}"
    else:
        if style in ("reordered", "val_b", "holdout_syn", "holdout_s3"):
            dim_s = f"có chiều cao bằng {hq} và bán kính đáy bằng {rq}"
        else:
            dim_s = f"có bán kính đáy bằng {rq} và chiều cao bằng {hq}"

    intro = "Xét" if style in ("exam", "colloquial", "val_b", "holdout_syn", "holdout_s3") else "Cho"
    header = f"{intro} {surf} {notat} {dim_s}"
    sid = "s1"
    solid: dict[str, Any] = {"solid_id": sid, "solid_type": host, "notation": notat, "radius": rq, "quote": header}
    if host != "sphere":
        solid["height"] = hq

    clauses: list[str] = []
    sim_goals: list[dict[str, Any]] = [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": sid, "quote": header}]
    sections: list[dict[str, Any]] = []
    witnesses: list[dict[str, Any]] = []
    math_goals: list[dict[str, Any]] = []
    formulas: dict[str, str] = {}
    dim_map: dict[str, int] = {}

    if with_section and host in ("cone", "cylinder"):
        p_name = "Q" if style == "holdout_syn" else "P"
        shape = "tam giác" if host == "cone" else "hình chữ nhật"
        sec_q = f"Mặt phẳng ({p_name}) đi qua trục của {surf} cắt {surf} theo một {shape}"
        clauses.append(sec_q)
        sections.append({"section_id": "sec", "plane_name": p_name, "target_solid_id": sid, "plane_kind": "axial_section", "quote": sec_q})
        sim_goals.append({"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": sec_q})
        witnesses.append({"goal_kind": "axial_polygon", "operands": {"plane": f"({p_name})", "kind": host, "radius": r, "height": h}})
    elif with_section and host == "sphere":
        p_name = "P"
        sec_q = f"Mặt phẳng ({p_name}) đi qua tâm của {surf}"
        clauses.append(sec_q)
        sections.append({"section_id": "sec", "plane_name": p_name, "target_solid_id": sid, "plane_kind": "through_center", "quote": sec_q})
        sim_goals.append({"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": sec_q})

    ask = {
        "textbook": "Tính",
        "compact": "Tính",
        "exam": "Hãy xác định",
        "reordered": "Yêu cầu tính",
        "colloquial": "Tìm",
        "val_a": "Hãy tìm",
        "val_b": "Xác định",
        "holdout_syn": "Hãy tính",
        "holdout_s2": "Hãy tính",
        "holdout_s3": "Tìm",
        "holdout_s3b": "Hãy tìm",
    }.get(style, "Tính")
    for k in pattern.split("+"):
        gid = f"q{len(math_goals) + 1}"
        if k == "volume":
            gq = f"{ask} thể tích của {sol_noun} {notat}"
            ans = {"sphere": sp.Rational(4, 3) * r**3, "cylinder": r * r * h, "cone": sp.Rational(1, 3) * r * r * h}[host]
            tgt = {"solid_id": sid}
            dm = 3
        elif k == "area":
            gq = f"{ask} diện tích{' toàn phần' if host != 'sphere' else ''} của {surf} {notat}"
            ans = {"sphere": 4 * r * r, "cylinder": 2 * r * (r + h), "cone": r * (r + sp.sqrt(r * r + h * h))}[host]
            tgt = {"solid": sid}
            dm = 2
        else:
            gq = f"{ask} diện tích xung quanh của {surf} {notat}"
            ans = 2 * r * h if host == "cylinder" else r * sp.sqrt(r * r + h * h)
            tgt = {"solid": sid}
            dm = 2
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": k, "solid_id": sid, "target": tgt, "quote": gq})
        formulas[gid] = str(sp.pi * ans)
        dim_map[gid] = dm

    text = f"{header}. {'. '.join(clauses)}."
    payload: dict[str, Any] = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": text,
        "solids": [solid],
        "premises": [],
        "simulation_goals": sim_goals,
        "math_goals": math_goals,
    }
    if sections:
        payload["derived_sections"] = sections
    if symbolic:
        payload["length_unit"] = "a"

    return {
        "case_id": case_id,
        "group": f"{host}/{pattern}{'+sec' if with_section else ''}",
        "host": host,
        "stratum": stratum,
        "stage": stage,
        "style": style,
        "capability": _cap_flags(payload),
        "canonical": payload,
        "oracle": _make_oracle_meta(formulas, symbolic, dim_map),
        "exact_oracle_formulas": formulas,
        "witnesses": witnesses,
        "expected_status": "SERVED",
    }


def build_negative_problem(case_id: str, kind: str, idx: int, stratum: str) -> dict[str, Any]:
    """Generate fail-closed hard negative test & train cases (zero fabricated facts)."""
    tri = TRI_POOLS[idx % len(TRI_POOLS)]
    quad = QUAD_POOLS[idx % len(QUAD_POOLS)]
    u, v, w = tri
    a, b, c, d = quad
    stratum_tag = {"train": "tr", "val": "va", "S4_hard_negative": "ho"}.get(stratum, "tr")
    wrappers_by_stratum = {
        "tr": [
            ("Cho hình chóp ", " có đáy là hình vuông cạnh 4a, SA vuông góc đáy và SA = 5a. "),
            ("Xét hình chóp ", " có đáy là hình vuông cạnh 6a và SA = 7a vuông góc với đáy. "),
            ("Trong không gian cho hình chóp ", " đáy hình vuông cạnh 3a, SA vuông góc đáy, SA = 4a. "),
            ("Cho tứ diện ", " có đáy vuông, SA vuông góc đáy và SA = 5a. "),
            ("Xét tứ diện ", " với đáy vuông tại đỉnh đầu, cạnh bên SA vuông góc đáy. "),
            ("Cho khối chóp ", " có SA vuông góc với đáy hình vuông cạnh 5a. "),
        ],
        "va": [
            ("Trong không gian, xét hình chóp ", " có đáy hình vuông cạnh 7a và đường cao bằng 9a. "),
            ("Cho trước hình chóp ", " có đáy là hình vuông cạnh 5a, chiều cao 8a. "),
            ("Xét khối chóp ", " biết đáy hình vuông cạnh 6a; cạnh bên vuông góc đáy. "),
            ("Cho một hình chóp ", " đáy hình vuông cạnh 4a, đường cao là 7a. "),
        ],
        "ho": [
            ("Cho một khối chóp ", " đáy là hình vuông cạnh 9a, SA vuông góc mặt đáy và SA = 11a. "),
            ("Xét một hình chóp ", " với mặt đáy vuông cạnh 8a; đường cao hạ từ đỉnh dài 10a. "),
            ("Trong không gian xét hình chóp ", " đáy hình vuông cạnh 10a, cạnh SA vuông đáy bằng 12a. "),
            ("Giả sử có hình chóp ", " mặt đáy hình vuông cạnh 7a, SA vuông góc đáy, SA = 9a. "),
            ("Xét trong không gian, cho hình chóp ", " có đáy vuông cạnh 6a và SA = 11a. "),
        ],
    }
    w_list = wrappers_by_stratum[stratum_tag]
    w_prefix, w_mid = w_list[idx % len(w_list)]
    if kind == "undefined_plane":
        pname = ["T", "P", "R", "Q"][idx % 4]
        stem = w_prefix + f"S.{''.join(quad)}" + w_mid
        sec_phrases = [
            f"Dựng thiết diện của khối với mặt phẳng ({pname})",
            f"Xác định thiết diện cắt bởi mặt phẳng ({pname})",
            f"Tìm thiết diện của hình chóp với mặt phẳng ({pname})",
            f"Hãy dựng mặt cắt bởi mặt phẳng ({pname})",
            f"Dựng thiết diện tạo bởi mặt phẳng ({pname})",
            f"Hãy xác định thiết diện khi cắt bởi mặt phẳng ({pname})",
        ]
        uq = sec_phrases[idx % len(sec_phrases)]
        payload = {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": stem + uq + ".",
            "solids": [],
            "unresolved": [{"unresolved_id": "u1", "kind": "missing_operand", "quote": uq, "subject_ref": pname, "missing_roles": ["target_line_or_plane"]}],
            "simulation_goals": [],
        }
        accepted = ["AMBIGUOUS_FACT"]
    elif kind == "ambiguous_midpoint":
        stem = w_prefix + f"S.{''.join(tri)}" + w_mid
        amb_phrases = [
            "Gọi M là trung điểm và dựng điểm M",
            "Lấy N là trung điểm rồi xác định vị trí N",
            "Gọi I là trung điểm, hãy dựng điểm I",
            "Đặt K là trung điểm rồi dựng điểm K",
            "Cho E là trung điểm và vẽ điểm E",
            "Hãy lấy P là trung điểm và biểu diễn điểm P",
        ]
        uq = amb_phrases[idx % len(amb_phrases)]
        payload = {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": stem + uq + ".",
            "solids": [],
            "unresolved": [{"unresolved_id": "u1", "kind": "ambiguous", "quote": uq, "missing_roles": ["goal_object"]}],
            "simulation_goals": [],
        }
        accepted = ["AMBIGUOUS_FACT"]
    elif kind == "unsupported_surface":
        term = ["mặt trụ parabol", "hình xuyến tròn xoay", "mặt hypeboloit một tầng", "mặt nón eliptic", "paraboloit tròn xoay", "khối đa diện đều hai mươi mặt"][idx % 6]
        verbs_map = {
            "tr": ["Cho", "Xét", "Trong không gian cho", "Cho khối", "Xét trước", "Tìm biết"],
            "va": ["Cho một", "Xét một", "Đề bài xét", "Cho trước một"],
            "ho": ["Trong không gian, xét", "Giả sử có", "Cho hình học gồm", "Xét trong không gian"],
        }
        verbs = verbs_map[stratum_tag]
        asks = ["tính thể tích", "xác định thể tích", "tính diện tích toàn phần", "tìm thể tích", "hãy tính thể tích"][idx % 5]
        uq = f"{verbs[idx % len(verbs)]} {term} (H) có tham số {2 + (idx % 5)}a, {asks} của (H)"
        payload = {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": uq + ".",
            "solids": [],
            "unresolved": [{"unresolved_id": "u1", "kind": "unsupported", "quote": uq, "missing_roles": ["solid_notation"]}],
            "simulation_goals": [],
        }
        accepted = ["OUT_OF_SCOPE", "AMBIGUOUS_FACT", "UNSUPPORTED_CAPABILITY"]
    elif kind == "missing_dimension":
        side = 3 + (idx % 6)
        intros_map = {
            "tr": ["Cho hình chóp", "Xét hình chóp"],
            "va": ["Cho một hình chóp", "Trong không gian, xét hình chóp"],
            "ho": ["Cho trước hình chóp", "Giả sử có hình chóp", "Xét một khối chóp", "Trong không gian xét khối chóp", "Cho một khối chóp"],
        }
        asks = ["Tính thể tích khối chóp", "Hãy tính thể tích hình chóp", "Tìm thể tích khối chóp", "Xác định thể tích khối chóp", "Yêu cầu tính thể tích hình chóp"]
        s0 = f"{intros_map[stratum_tag][idx % len(intros_map[stratum_tag])]} S.{''.join(quad)}"
        p1 = f"Đáy {''.join(quad)} là hình vuông cạnh {side}a"
        p2 = f"S{a} vuông góc với ({''.join(quad)})"
        mg = f"{asks[idx % len(asks)]} S.{''.join(quad)}"
        sep_m = "; " if idx % 2 == 1 else ". "
        order_p = f"{p2}{sep_m}{p1}" if (idx % 2 == 0) else f"{p1}{sep_m}{p2}"
        payload = {
            "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
            "problem_text": f"{s0}. {order_p}. {mg}.",
            "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": f"S.{''.join(quad)}", "quote": s0}],
            "premises": [
                {"kind": "regular_polygon", "solid_id": "s1", "args": {"vertices": list(quad), "side": f"{side}a"}, "quote": p1},
                {"kind": "perpendicular_line_plane", "solid_id": "s1", "args": {"line": ["S", a], "plane": list(quad)}, "quote": p2},
            ],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": s0}],
            "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": mg}],
            "length_unit": "a",
        }
        accepted = ["MISSING_DIMENSION"]
    else:
        raise ValueError(kind)

    return {
        "case_id": case_id,
        "group": f"negative/{kind}",
        "host": kind,
        "stratum": stratum,
        "stage": 7,
        "style": "negative",
        "capability": _cap_flags(payload),
        "canonical": payload,
        "oracle": {},
        "exact_oracle_formulas": {},
        "witnesses": [],
        "expected_status": "REFUSED",
        "refusal_code": accepted[0],
        "accepted_refusal_codes": accepted,
    }


def _collect_historical_exclusions(storage_root: Path, slm_root: Path) -> tuple[set[str], set[str]]:
    exact_set: set[str] = set()
    skel_set: set[str] = set()

    def reg(txt: str) -> None:
        if txt:
            exact_set.add(norm_exact_text(txt))
            skel_set.add(skeleton_key(txt))

    for vp in (
        slm_root / "training/datasets_v10/train_v10.jsonl",
        slm_root / "training/datasets_v10/val_v10.jsonl",
        slm_root / "training/datasets_v11/train_v11.jsonl",
        slm_root / "training/datasets_v11/val_v11.jsonl",
    ):
        if vp.is_file():
            for line in vp.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    msgs = r.get("messages") or []
                    if len(msgs) >= 2:
                        reg(str(msgs[1].get("content") or ""))

    p8_cand = storage_root / "research/SS1/learned-semantics-20261205/verified-learning-data/learning_data_candidates.jsonl"
    if p8_cand.is_file():
        for line in p8_cand.read_text(encoding="utf-8").splitlines():
            if line.strip():
                reg((json.loads(line).get("gold_typed_facts") or {}).get("problem_text", ""))

    p9_dir = storage_root / "research/SS1/semantic-representation-20261206"
    for sub in ("learning/train.jsonl", "learning/validation.jsonl", "learning/holdout.jsonl", "curved/holdout.jsonl", "development/composition.jsonl"):
        p = p9_dir / sub
        if p.is_file():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    reg(r.get("text") or (r.get("canonical") or r.get("gold_typed_facts") or {}).get("problem_text", ""))
    return exact_set, skel_set


def _to_chatml(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "sample_id": row["case_id"],
        "case_id": row["case_id"],
        "split_group_id": row["group"],
        "stage": row["stage"],
        "stratum": row["stratum"],
        "messages": w2.build_messages(row["text"]) + [{"role": "assistant", "content": row["r2_json"]}],
    }


def _file_sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--storage-root", type=Path, default=Path(os.environ["AXO_STORAGE_ROOT"]))
    p.add_argument("--slm-root", type=Path, default=Path(os.environ["AXO_SLM_ROOT"]))
    p.add_argument("--output", type=Path)
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    out_dir = args.output or (args.storage_root / "research/SS1/semantic-learning-generalization-20261206/dataset")
    out_dir.mkdir(parents=True, exist_ok=True)
    gen = generate_historical_context()
    hist_exact, hist_skel = _collect_historical_exclusions(args.storage_root, args.slm_root)

    train_specs: list[dict[str, Any]] = []
    val_specs: list[dict[str, Any]] = []
    holdout_specs: list[dict[str, Any]] = []

    train_styles = ["textbook", "compact", "exam", "reordered", "colloquial"]
    hosts_poly = ["tetrahedron", "square_pyramid", "right_prism", "oblique_prism", "cube", "cuboid"]

    # Stage 1: Core polyhedra volume + dist_pt_plane + ang_lp + dist_midpoint_line across 5 styles
    idx = 0
    for h_i, host in enumerate(hosts_poly):
        for g_k in ("volume", "dist_pt_plane", "ang_lp", "dist_midpoint_line"):
            for s_i in range(4):
                st = train_styles[(h_i + s_i) % len(train_styles)]
                dims = (3 + (idx % 4), 4 + ((idx * 2) % 5), 5 + ((idx * 3) % 6))
                sym = (idx % 2 == 0)
                rec = build_poly_problem(
                    case_id=f"P10T-{host}-{g_k}-{s_i+1}",
                    host=host,
                    goal_kind=g_k,
                    style=st,
                    pool_idx=idx % len(QUAD_POOLS),
                    dims=dims,
                    symbolic=sym,
                    stage=1 if g_k == "volume" else 2,
                    stratum="train",
                )
                train_specs.append(rec)
                idx += 1

    # Stage 2-3: Described points depth-1 + highlighted construction + constrained section + intersection line
    for h_i, host in enumerate(hosts_poly):
        for g_k in ("described_area", "midpoint_construction", "constrained_section", "intersection_line"):
            for s_i in range(3):
                st = train_styles[(h_i + s_i + 1) % len(train_styles)]
                dims = (4 + (idx % 5), 5 + (idx % 4), 6 + ((idx * 2) % 5))
                sym = (s_i % 2 == 0)
                stg = 4 if g_k == "described_area" else 2
                rec = build_poly_problem(
                    case_id=f"P10T-{host}-{g_k}-{s_i+1}",
                    host=host,
                    goal_kind=g_k,
                    style=st,
                    pool_idx=(idx + 1) % len(QUAD_POOLS),
                    dims=dims,
                    symbolic=sym,
                    stage=stg,
                    stratum="train",
                )
                train_specs.append(rec)
                idx += 1

    # Stage 3: Curved solids + axial/center sections + lateral area + multi-goal curved
    curved_combos = [
        ("cone", "volume", False), ("cone", "area", False), ("cone", "lateral_area", False),
        ("cone", "volume", True), ("cone", "volume+area", False),
        ("cylinder", "volume", False), ("cylinder", "area", False), ("cylinder", "lateral_area", False),
        ("cylinder", "volume", True), ("cylinder", "volume+lateral_area", False),
        ("sphere", "volume", False), ("sphere", "area", False), ("sphere", "volume+area", False),
    ]
    for c_i, (chost, cpat, csec) in enumerate(curved_combos):
        for rep in range(3):
            st = train_styles[(c_i + rep) % len(train_styles)]
            r_v = 3 + ((c_i + rep) % 5)
            h_v = 5 + ((c_i * 2 + rep) % 6)
            sym = (rep != 1)
            train_specs.append(
                build_curved_problem(
                    case_id=f"P10T-{chost}-{cpat}{'+sec' if csec else ''}-{rep+1}",
                    host=chost,
                    pattern=cpat,
                    with_section=csec,
                    style=st,
                    name_idx=(c_i + rep),
                    r=r_v,
                    h=h_v,
                    symbolic=sym,
                    stage=3,
                    stratum="train",
                )
            )

    # Stage 5: Depth-2 nested & multi-goal polyhedra (excluding S2/S3 held-out combos)
    for h_i, host in enumerate(hosts_poly):
        for g_k in ("proj_midpoint_area", "double_midpoint_area", "multi_area_volume", "multi_constructions"):
            for rep in range(3):
                # Hold out oblique_prism nested/multi & cube dist+volume for S3_unseen_host_goal!
                if host == "oblique_prism" and g_k in ("proj_midpoint_area", "multi_area_volume"):
                    continue
                if host == "cube" and g_k == "double_midpoint_area":
                    continue
                st = train_styles[(h_i + rep + 2) % len(train_styles)]
                dims = (4 + (idx % 4), 6 + (idx % 5), 5 + ((idx * 3) % 5))
                train_specs.append(
                    build_poly_problem(
                        case_id=f"P10T-{host}-{g_k}-{rep+1}",
                        host=host,
                        goal_kind=g_k,
                        style=st,
                        pool_idx=(idx + 2) % len(QUAD_POOLS),
                        dims=dims,
                        symbolic=(rep % 2 == 0),
                        stage=5,
                        stratum="train",
                    )
                )
                idx += 1

    # Stage 7: Training negatives (18 cases)
    for nk_i, nk in enumerate(("undefined_plane", "ambiguous_midpoint", "unsupported_surface")):
        for rep in range(6):
            train_specs.append(build_negative_problem(f"P10T-neg-{nk}-{rep+1}", nk, nk_i * 7 + rep, "train"))

    # Validation split (val_r2): 38+ stratified distinct cases using dedicated val styles (0 cross-split overlap)
    val_styles = ["val_a", "val_b"]
    val_poly_picks = [
        ("tetrahedron", "volume", 1), ("square_pyramid", "dist_pt_plane", 2),
        ("right_prism", "ang_lp", 3), ("cuboid", "dist_midpoint_line", 4),
        ("cube", "described_area", 5), ("tetrahedron", "midpoint_construction", 6),
        ("square_pyramid", "constrained_section", 7), ("right_prism", "intersection_line", 0),
        ("square_pyramid", "proj_midpoint_area", 1), ("tetrahedron", "double_midpoint_area", 2),
        ("cuboid", "multi_area_volume", 3), ("right_prism", "multi_constructions", 4),
        ("oblique_prism", "volume", 5), ("cuboid", "constrained_section", 6),
        ("tetrahedron", "dist_pt_plane", 7), ("square_pyramid", "ang_lp", 0),
        ("cube", "volume", 1), ("right_prism", "volume", 2),
        ("oblique_prism", "dist_midpoint_line", 3), ("cuboid", "volume", 4),
        ("tetrahedron", "described_area", 5), ("square_pyramid", "volume", 6),
        ("right_prism", "described_area", 7), ("cube", "dist_pt_plane", 0),
    ]
    for v_i, (vh, vg, vp) in enumerate(val_poly_picks):
        st = val_styles[v_i % len(val_styles)]
        dims = (7 + (v_i % 5), 9 + ((v_i * 2) % 4), 11 + (v_i % 5))
        val_specs.append(
            build_poly_problem(
                case_id=f"P10V-{vh}-{vg}-{v_i+1}",
                host=vh,
                goal_kind=vg,
                style=st,
                pool_idx=vp,
                dims=dims,
                symbolic=(v_i % 2 == 0),
                stage=5 if "multi" in vg or "proj" in vg or "double" in vg else 2,
                stratum="val",
            )
        )
    for c_i, (ch, cp, cs) in enumerate([
        ("cone", "volume", True), ("cone", "lateral_area", False),
        ("cylinder", "volume+area", False), ("cylinder", "volume", True),
        ("sphere", "volume", False), ("sphere", "area", False),
        ("cone", "volume", False), ("cylinder", "area", False),
    ]):
        val_specs.append(
            build_curved_problem(
                case_id=f"P10V-{ch}-{cp}-{c_i+1}",
                host=ch,
                pattern=cp,
                with_section=cs,
                style=val_styles[c_i % len(val_styles)],
                name_idx=c_i + 5,
                r=7 + c_i,
                h=13 + c_i,
                symbolic=(c_i % 2 == 1),
                stage=3,
                stratum="val",
            )
        )
    for nk_i, nk in enumerate(("undefined_plane", "ambiguous_midpoint", "unsupported_surface", "missing_dimension")):
        for rep in range(2):
            val_specs.append(build_negative_problem(f"P10V-neg-{nk}-{rep+1}", nk, rep + nk_i * 2, "val"))

    # Phase 10 Internal Holdout: 4 strata x 18 cases = 72 cases!
    # S1_language (18): Unseen holdout_syn phrasing & clause orderings
    s1_jobs = [
        ("tetrahedron", "volume"), ("square_pyramid", "volume"), ("right_prism", "volume"),
        ("cuboid", "volume"), ("cube", "dist_pt_plane"), ("tetrahedron", "ang_lp"),
        ("square_pyramid", "dist_midpoint_line"), ("right_prism", "described_area"),
        ("cuboid", "midpoint_construction"), ("tetrahedron", "constrained_section"),
        ("square_pyramid", "intersection_line"), ("oblique_prism", "dist_pt_plane"),
        ("right_prism", "dist_pt_plane"), ("cube", "ang_lp"),
    ]
    for h_i, (hh, hg) in enumerate(s1_jobs):
        dims = (8 + (h_i % 4), 10 + (h_i % 5), 12 + (h_i % 6))
        holdout_specs.append(
            build_poly_problem(
                case_id=f"P10H-S1-{hh}-{hg}-{h_i+1}",
                host=hh,
                goal_kind=hg,
                style="holdout_syn",
                pool_idx=(h_i + 3) % len(QUAD_POOLS),
                dims=dims,
                symbolic=(h_i % 2 == 0),
                stage=6,
                stratum="S1_language",
            )
        )
    for c_i, (ch, cp, cs) in enumerate([
        ("cone", "volume", False), ("cone", "lateral_area", False),
        ("cylinder", "area", False), ("sphere", "volume", False),
    ]):
        holdout_specs.append(
            build_curved_problem(
                case_id=f"P10H-S1-{ch}-{cp}-{c_i+1}",
                host=ch,
                pattern=cp,
                with_section=cs,
                style="holdout_syn",
                name_idx=c_i + 2,
                r=9 + c_i,
                h=15 + c_i,
                symbolic=(c_i % 2 == 0),
                stage=6,
                stratum="S1_language",
            )
        )

    # S2_compositional (18): Depth-2 nested & multi-goal combinations using holdout_s2
    s2_jobs = [
        ("tetrahedron", "proj_midpoint_area"), ("square_pyramid", "proj_midpoint_area"),
        ("right_prism", "proj_midpoint_area"), ("cuboid", "proj_midpoint_area"),
        ("cube", "proj_midpoint_area"), ("tetrahedron", "double_midpoint_area"),
        ("square_pyramid", "double_midpoint_area"), ("right_prism", "double_midpoint_area"),
        ("cuboid", "double_midpoint_area"), ("tetrahedron", "multi_area_volume"),
        ("square_pyramid", "multi_area_volume"), ("right_prism", "multi_area_volume"),
        ("cuboid", "multi_constructions"), ("square_pyramid", "multi_constructions"),
        ("tetrahedron", "multi_constructions"), ("cube", "multi_dist_volume"),
        ("square_pyramid", "multi_dist_volume"), ("right_prism", "multi_dist_volume"),
    ]
    for s_i, (sh, sg) in enumerate(s2_jobs):
        dims = (9 + (s_i % 4), 11 + (s_i % 5), 14 + (s_i % 6))
        holdout_specs.append(
            build_poly_problem(
                case_id=f"P10H-S2-{sh}-{sg}-{s_i+1}",
                host=sh,
                goal_kind=sg,
                style="holdout_s2",
                pool_idx=(s_i + 5) % len(QUAD_POOLS),
                dims=dims,
                symbolic=(s_i % 2 == 1),
                stage=6,
                stratum="S2_compositional",
            )
        )

    # S3_unseen_host_goal (18): Combinations deliberately excluded from train_specs using holdout_s3
    s3_jobs = [
        ("oblique_prism", "proj_midpoint_area", 0), ("oblique_prism", "proj_midpoint_area", 1),
        ("oblique_prism", "multi_area_volume", 2), ("oblique_prism", "multi_area_volume", 3),
        ("cube", "double_midpoint_area", 4), ("cube", "double_midpoint_area", 5),
        ("oblique_prism", "multi_dist_volume", 6), ("tetrahedron", "multi_dist_volume", 7),
        ("cuboid", "multi_dist_volume", 0), ("oblique_prism", "ang_lp", 1),
    ]
    for u_i, (uh, ug, up) in enumerate(s3_jobs):
        dims = (10 + (u_i % 4), 12 + (u_i % 5), 15 + (u_i % 5))
        st_s3 = "holdout_s3b" if (u_i % 2 == 1) else "holdout_s3"
        holdout_specs.append(
            build_poly_problem(
                case_id=f"P10H-S3-{uh}-{ug}-{u_i+1}",
                host=uh,
                goal_kind=ug,
                style=st_s3,
                pool_idx=up,
                dims=dims,
                symbolic=(u_i % 2 == 0),
                stage=6,
                stratum="S3_unseen_host_goal",
            )
        )
    s3_curved = [
        ("cone", "lateral_area", True), ("cone", "area+lateral_area", True),
        ("cylinder", "lateral_area", True), ("cylinder", "area+lateral_area", True),
        ("cone", "area", True), ("cylinder", "area", True),
        ("cone", "volume+lateral_area", True), ("cylinder", "volume+area", True),
    ]
    for c_i, (ch, cp, cs) in enumerate(s3_curved):
        holdout_specs.append(
            build_curved_problem(
                case_id=f"P10H-S3-{ch}-{cp}{'+sec' if cs else ''}-{c_i+1}",
                host=ch,
                pattern=cp,
                with_section=cs,
                style="holdout_s3" if (c_i % 2 == 0) else "holdout_s3b",
                name_idx=c_i + 1,
                r=10 + c_i,
                h=16 + c_i,
                symbolic=(c_i % 2 == 1),
                stage=6,
                stratum="S3_unseen_host_goal",
            )
        )

    # S4_hard_negative (18): Holdout negative traps with distinct idx per kind
    for k_i, nk in enumerate(("undefined_plane", "ambiguous_midpoint", "unsupported_surface", "missing_dimension")):
        reps = 5 if k_i < 2 else 4
        for rep in range(reps):
            holdout_specs.append(build_negative_problem(f"P10H-S4-{nk}-{rep+1}", nk, rep, "S4_hard_negative"))

    def verify_split(name: str, specs: list[dict[str, Any]], seen_exact: set[str], seen_skel: set[str]) -> tuple[list[dict[str, Any]], Counter]:
        kept: list[dict[str, Any]] = []
        drops: Counter = Counter()
        for sp_row in specs:
            ver = _verify_record(sp_row, gen)
            if ver is None:
                drops["verify_failed"] += 1
                continue
            nt, sk = ver["norm_text"], ver["skeleton"]
            if nt in seen_exact or nt in hist_exact:
                drops["exact_overlap"] += 1
                continue
            if sk in seen_skel:
                drops["split_skeleton_overlap"] += 1
                continue
            # Require zero skeleton overlap across train/val/holdout!
            if name == "val" and sk in train_skel_seen:
                drops["cross_split_skeleton_overlap"] += 1
                continue
            if name == "holdout" and (sk in train_skel_seen or sk in val_skel_seen):
                drops["cross_split_skeleton_overlap"] += 1
                continue
            seen_exact.add(nt)
            seen_skel.add(sk)
            kept.append(ver)
        return kept, drops

    train_exact_seen: set[str] = set()
    train_skel_seen: set[str] = set()
    train_kept, train_drops = verify_split("train", train_specs, train_exact_seen, train_skel_seen)

    val_exact_seen: set[str] = set(train_exact_seen)
    val_skel_seen: set[str] = set()
    val_kept, val_drops = verify_split("val", val_specs, val_exact_seen, val_skel_seen)

    hold_exact_seen: set[str] = set(val_exact_seen)
    hold_skel_seen: set[str] = set()
    hold_kept, hold_drops = verify_split("holdout", holdout_specs, hold_exact_seen, hold_skel_seen)

    # Pull vetted V10 replay rows from datasets_v11/train_v11.jsonl (32 compact_tuple_v10 rows + original 8 if unique)
    v10_replay_rows: list[dict[str, Any]] = []
    v11_path = args.slm_root / "training/datasets_v11/train_v11.jsonl"
    if v11_path.is_file():
        rng = random.Random(20261206)
        raw_v11 = [json.loads(l) for l in v11_path.read_text(encoding="utf-8").splitlines() if l.strip()]
        rng.shuffle(raw_v11)
        for r in raw_v11:
            msgs = r.get("messages") or []
            if len(msgs) != 3:
                continue
            # Mark replay rows stage=7 for mixed late curriculum
            v10_replay_rows.append({
                "sample_id": f"V10R-{r['sample_id']}",
                "case_id": f"V10R-{r['sample_id']}",
                "split_group_id": f"v10_replay/{r.get('split_group_id', 'v11')}",
                "stage": 7,
                "stratum": "v10_replay",
                "messages": msgs,
            })
            if len(v10_replay_rows) >= 32:
                break

    train_chatml = [_to_chatml(r) for r in train_kept] + v10_replay_rows
    val_chatml = [_to_chatml(r) for r in val_kept]
    hold_chatml = [_to_chatml(r) for r in hold_kept]

    # Half stratified subset (50% of train_kept + 50% v10_replay_rows)
    rng_half = random.Random(20261206)
    half_r2 = [_to_chatml(r) for i, r in enumerate(sorted(train_kept, key=lambda x: (x["group"], x["case_id"]))) if i % 2 == 0]
    half_v10 = [r for i, r in enumerate(v10_replay_rows) if i % 2 == 0]
    half_chatml = half_r2 + half_v10

    def write_jsonl(path: Path, rows_list: list[dict[str, Any]]) -> None:
        path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows_list) + "\n", encoding="utf-8")

    # Strip temp keys before persisting canonical label files
    def clean_label(r: dict[str, Any]) -> dict[str, Any]:
        return {k: v for k, v in r.items() if k not in ("encoded_r2", "r2_json", "skeleton", "norm_text")}

    write_jsonl(out_dir / "train_labels.jsonl", [clean_label(r) for r in train_kept])
    write_jsonl(out_dir / "val_labels.jsonl", [clean_label(r) for r in val_kept])
    write_jsonl(out_dir / "holdout.jsonl", [clean_label(r) for r in hold_kept])
    write_jsonl(out_dir / "train_r2.jsonl", train_chatml)
    write_jsonl(out_dir / "train_r2_half.jsonl", half_chatml)
    write_jsonl(out_dir / "val_r2.jsonl", val_chatml)
    write_jsonl(out_dir / "holdout_r2.jsonl", hold_chatml)

    # Non-overlap audit verification
    t_norm = {r["norm_text"] for r in train_kept}
    v_norm = {r["norm_text"] for r in val_kept}
    h_norm = {r["norm_text"] for r in hold_kept}
    t_sk = {r["skeleton"] for r in train_kept}
    v_sk = {r["skeleton"] for r in val_kept}
    h_sk = {r["skeleton"] for r in hold_kept}

    audit = {
        "schema": "p10-dataset-audit/1",
        "counts": {
            "train_r2_verified": len(train_kept),
            "v10_replay": len(v10_replay_rows),
            "train_total": len(train_chatml),
            "train_half_total": len(half_chatml),
            "val_r2": len(val_kept),
            "holdout_total": len(hold_kept),
            "holdout_by_stratum": dict(Counter(r["stratum"] for r in hold_kept)),
            "train_by_stage": dict(Counter(r["stage"] for r in train_kept)),
            "train_by_host": dict(Counter(r["host"] for r in train_kept)),
        },
        "drops": {"train": dict(train_drops), "val": dict(val_drops), "holdout": dict(hold_drops)},
        "dedup_and_nonoverlap": {
            "exact_overlap_train_val": len(t_norm & v_norm),
            "exact_overlap_train_holdout": len(t_norm & h_norm),
            "exact_overlap_val_holdout": len(v_norm & h_norm),
            "skeleton_overlap_train_val": len(t_sk & v_sk),
            "skeleton_overlap_train_holdout": len(t_sk & h_sk),
            "skeleton_overlap_val_holdout": len(v_sk & h_sk),
            "historical_exact_overlap_train": len(t_norm & hist_exact),
            "historical_exact_overlap_val": len(v_norm & hist_exact),
            "historical_exact_overlap_holdout": len(h_norm & hist_exact),
            "protected_overlap": "NOT_MEASURED",
        },
        "artifacts_sha256": {
            fn: _file_sha(out_dir / fn)
            for fn in ("train_labels.jsonl", "val_labels.jsonl", "holdout.jsonl", "train_r2.jsonl", "train_r2_half.jsonl", "val_r2.jsonl", "holdout_r2.jsonl")
        },
    }
    (RUN / "DATASET_AUDIT_AND_NONOVERLAP.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit["counts"], ensure_ascii=False, indent=2))
    print("DEDUP:", audit["dedup_and_nonoverlap"])
    print("DROPS:", audit["drops"])


if __name__ == "__main__":
    main()
