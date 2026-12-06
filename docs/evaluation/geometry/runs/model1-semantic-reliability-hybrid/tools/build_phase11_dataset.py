"""Workstream D & E: Build verified failure-driven Phase 11 train/val datasets & fresh locked holdout."""
from __future__ import annotations

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import random
import re
import sys
from typing import Any

import sympy as sp

REPO = Path(__file__).resolve().parents[6]
RUN = Path(__file__).resolve().parents[1]
P8_TOOLS = RUN.parent / "model1-learned-semantics/tools"
P9_TOOLS = RUN.parent / "model1-semantic-representation/tools"
P10_TOOLS = RUN.parent / "model1-semantic-learning-generalization/tools"

for p in (str(REPO / "backend"), str(REPO / "backend/scripts"), str(P8_TOOLS), str(P9_TOOLS), str(P10_TOOLS)):
    if p not in sys.path:
        sys.path.insert(0, p)

from app.ai import local_clause_refs_wire as w2  # noqa: E402
from app.simulation.geometry_functions import typed_fact_next as tfn  # noqa: E402
from build_phase10_dataset import (  # noqa: E402
    _cap_flags,
    _file_sha,
    _make_oracle_meta,
    _q,
    _to_chatml,
    _verify_record,
    build_curved_problem,
    build_negative_problem,
    build_poly_problem,
)
from build_slm_v10_curated_dataset import norm_exact_text, skeleton_key  # noqa: E402
from evaluate_learning import norm_sections  # noqa: E402
from prepare_learning import generate_historical_context  # noqa: E402


P11_TRI_POOLS = [
    ("E", "G", "H"), ("K", "L", "M"), ("P", "R", "T"), ("D", "G", "H"),
    ("B", "E", "G"), ("A", "D", "F"), ("M", "P", "R"), ("H", "L", "N"),
]
P11_QUAD_POOLS = [
    ("B", "E", "G", "K"), ("L", "M", "N", "P"), ("G", "H", "K", "L"), ("C", "D", "E", "F"),
    ("A", "B", "D", "E"), ("M", "N", "R", "T"), ("P", "R", "T", "M"), ("D", "E", "G", "H"),
]
P11_APEX_POOL = ["Q", "T", "S", "O"]


def _compile_gbnf_root(grammar_str: str) -> re.Pattern[str]:
    rules: dict[str, str] = {}
    for line in grammar_str.splitlines():
        line = line.strip()
        if not line:
            continue
        name, body = line.split("::=", 1)
        rules[name.strip()] = body.strip()

    def expand(expr: str) -> str:
        out: list[str] = []
        i, n = 0, len(expr)
        while i < n:
            c = expr[i]
            if c.isspace():
                i += 1
            elif c == '"':
                j, buf = i + 1, []
                while j < n and expr[j] != '"':
                    if expr[j] == "\\":
                        j += 1
                        esc = expr[j]
                        buf.append({"t": "\t", "r": "\r", "n": "\n"}.get(esc, esc))
                    else:
                        buf.append(expr[j])
                    j += 1
                out.append(re.escape("".join(buf)))
                i = j + 1
            elif c == "[":
                j, buf = i + 1, ["["]
                while j < n and expr[j] != "]":
                    if expr[j] == "\\" and j + 1 < n:
                        buf.append(expr[j : j + 2])
                        j += 2
                    else:
                        buf.append(expr[j])
                        j += 1
                buf.append("]")
                out.append("".join(buf))
                i = j + 1
            elif c in "()|*+?{}":
                if c == "{":
                    j = expr.index("}", i)
                    out.append(expr[i : j + 1])
                    i = j + 1
                elif c == "(":
                    out.append("(?:")
                    i += 1
                else:
                    out.append(c)
                    i += 1
            elif c.isalpha():
                j = i
                while j < n and (expr[j].isalnum() or expr[j] == "-"):
                    j += 1
                out.append(f"(?:{expand(rules[expr[i:j]])})")
                i = j
            else:
                raise ValueError(f"Unexpected GBNF char {c!r} at {i}")
        return "".join(out)

    return re.compile(r"\A" + expand(rules["root"]) + r"\Z", re.DOTALL)


def semantic_key(canonical: dict[str, Any]) -> str:
    return json.dumps(norm_sections(canonical), ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _q_rich(val: int | sp.Expr, mode: str, unit: str = "a") -> str:
    """Format quantities including integer, symbolic, radical (a√2), or half-integer (3a/2)."""
    if mode == "radical":
        s = str(val)
        return f"{s}{unit}√2" if s != "1" else f"{unit}√2"
    if mode == "radical3":
        s = str(val)
        return f"{s}{unit}√3" if s != "1" else f"{unit}√3"
    if mode == "half":
        return f"{2 * val + 1}{unit}/2" if unit else f"{2 * val + 1}/2"
    return _q(val, mode == "symbolic", unit)


def _eval_q_sym(val: int, mode: str) -> sp.Expr:
    if mode == "radical":
        return val * sp.sqrt(2)
    if mode == "radical3":
        return val * sp.sqrt(3)
    if mode == "half":
        return sp.Rational(2 * val + 1, 2)
    return sp.Integer(val)


def build_p11_poly_varied(
    *,
    case_id: str,
    host: str,
    goal_kind: str,
    template_variant: int,
    pool_idx: int,
    dims: tuple[int, int, int],
    qty_mode: str,
    use_unicode_prime: bool,
    shuffle_seed: int,
    stage: int,
    stratum: str,
) -> dict[str, Any]:
    """Fresh Phase 11 polyhedral generator with clause shuffling, connectors, Unicode primes, radicals, & multi-goal."""
    apex = P11_APEX_POOL[pool_idx % len(P11_APEX_POOL)]
    rect = host in ("square_pyramid", "cube", "cuboid")
    base = list(P11_QUAD_POOLS[pool_idx % len(P11_QUAD_POOLS)] if rect else P11_TRI_POOLS[pool_idx % len(P11_TRI_POOLS)])
    if apex in base:
        apex = next(ch for ch in ("S", "O", "Q", "V", "T") if ch not in base)
    u, v, w = base[:3]
    z = base[-1]
    prime = "′" if use_unicode_prime else "'"
    top = [p + prime for p in base]
    poly = host in ("tetrahedron", "square_pyramid")
    top_apex = top[0]
    p_apex = apex if poly else top_apex
    notation = f"{apex}.{''.join(base)}" if poly else f"{''.join(base)}.{''.join(top)}"

    dx, dy, dh = dims
    if host in ("square_pyramid", "cube"):
        dy = dx
    if host == "cube":
        dh = dx
    symbolic = qty_mode != "numeric"
    x_expr = _eval_q_sym(dx, qty_mode if qty_mode in ("radical", "half") else "num")
    y_expr = _eval_q_sym(dy, "num") if host not in ("square_pyramid", "cube") else x_expr
    h_expr = _eval_q_sym(dh, qty_mode if qty_mode == "radical3" else "num") if host != "cube" else x_expr
    xq = _q_rich(dx, qty_mode if qty_mode in ("radical", "half") else ("symbolic" if symbolic else "numeric"))
    yq = _q(dy, symbolic) if host not in ("square_pyramid", "cube") else xq
    hq = _q_rich(dh, "radical3" if qty_mode == "radical3" else ("symbolic" if symbolic else "numeric")) if host != "cube" else xq

    host_vocab = [
        {
            "tetrahedron": "khối chóp tam giác",
            "square_pyramid": "khối chóp tứ giác",
            "right_prism": "khối lăng trụ đứng",
            "oblique_prism": "khối lăng trụ xiên",
            "cube": "khối lập phương",
            "cuboid": "khối hộp chữ nhật",
        },
        {
            "tetrahedron": "tứ diện",
            "square_pyramid": "khối chóp",
            "right_prism": "lăng trụ đứng",
            "oblique_prism": "hình lăng trụ xiên",
            "cube": "hình lập phương",
            "cuboid": "hình hộp chữ nhật",
        },
        {
            "tetrahedron": "hình chóp",
            "square_pyramid": "hình chóp",
            "right_prism": "hình lăng trụ đứng",
            "oblique_prism": "khối lăng trụ",
            "cube": "hình lập phương",
            "cuboid": "hình hộp chữ nhật",
        },
    ][template_variant % 3]
    intros = ["Bài toán cho", "Trong không gian, cho", "Trong không gian, xét", "Xét", "Cho"]
    intro = intros[(template_variant * 2 + shuffle_seed) % len(intros)]
    header = f"{intro} {host_vocab[host]} {notation}"
    sid = "s1"

    premises: list[dict[str, Any]] = []
    clauses: list[str] = []

    def add_p(kind: str, quote: str, show: bool = True, **args: Any) -> None:
        premises.append({"kind": kind, "args": args, "solid_id": sid, "quote": quote})
        if show:
            clauses.append(quote)

    len_templates = [
        lambda a, b, q: f"độ dài {a}{b} = {q}",
        lambda a, b, q: f"cạnh {a}{b} có độ dài bằng {q}",
        lambda a, b, q: f"đoạn {a}{b} = {q}",
        lambda a, b, q: f"biết {a}{b} bằng {q}",
        lambda a, b, q: f"đoạn thẳng {a}{b} = {q}",
    ]
    lt = len_templates[(template_variant + shuffle_seed) % len(len_templates)]

    if not poly and host != "oblique_prism":
        add_p("right_prism", header, show=False, base=base, top=top)

    if host == "cube":
        add_p("regular_polygon", header, show=False, vertices=base)
        add_p("equal_length", header, show=False, segment_a=[u, p_apex], segment_b=[u, v])
        add_p("segment_length", lt(u, v, xq), segment=[u, v], value=xq)
    elif host == "square_pyramid":
        sq_phrases = [
            f"đáy {''.join(base)} là hình vuông cạnh {xq}",
            f"biết {''.join(base)} là hình vuông cạnh bằng {xq}",
            f"có mặt đáy {''.join(base)} là hình vuông cạnh {xq}",
            f"mặt đáy {''.join(base)} là hình vuông có cạnh bằng {xq}",
        ]
        add_p("regular_polygon", sq_phrases[(template_variant + shuffle_seed) % len(sq_phrases)], vertices=base, side=xq)
    elif rect:
        add_p("rectangle", header, show=False, vertices=base)
        add_p("segment_length", lt(u, v, xq), segment=[u, v], value=xq)
        add_p("segment_length", lt(u, z, yq), segment=[u, z], value=yq)
    else:
        rt_phrases = [
            f"tam giác đáy {''.join(base)} vuông tại {u}",
            f"đáy {''.join(base)} là tam giác vuông tại đỉnh {u}",
            f"biết tam giác {''.join(base)} vuông tại {u}",
            f"tam giác {''.join(base)} vuông tại {u}",
        ]
        add_p("right_angle", rt_phrases[(template_variant + shuffle_seed) % len(rt_phrases)], vertex=u, rays=[v, w])
        add_p("segment_length", lt(u, v, xq), segment=[u, v], value=xq)
        add_p("segment_length", lt(u, w, yq), segment=[u, w], value=yq)

    if poly or host == "oblique_prism":
        foot = v if host == "oblique_prism" else u
        perp_phrases = [
            f"cạnh {p_apex}{foot} vuông góc mặt phẳng ({''.join(base)})",
            f"cạnh bên {p_apex}{foot} vuông góc với mặt phẳng ({''.join(base)})",
            f"biết đường thẳng {p_apex}{foot} vuông góc với ({''.join(base)})",
            f"đường cao {p_apex}{foot} vuông góc với ({''.join(base)})",
        ]
        add_p("perpendicular_line_plane", perp_phrases[(template_variant * 3 + shuffle_seed) % len(perp_phrases)], line=[p_apex, foot], plane=base)
        add_p("segment_length", lt(p_apex, foot, hq), segment=[p_apex, foot], value=hq)
    elif host != "cube":
        add_p("segment_length", lt(u, p_apex, hq), segment=[u, p_apex], value=hq)

    # Shuffled S1 clauses!
    rng = random.Random(shuffle_seed)
    if len(clauses) > 1:
        rng.shuffle(clauses)

    coords: dict[str, sp.Matrix] = {u: sp.Matrix((0, 0, 0)), v: sp.Matrix((x_expr, 0, 0))}
    if rect:
        coords.update({w: sp.Matrix((x_expr, y_expr, 0)), z: sp.Matrix((0, y_expr, 0))})
    else:
        coords[w] = sp.Matrix((0, y_expr, 0))
    if poly:
        coords[p_apex] = sp.Matrix((0, 0, h_expr))
    else:
        shift = sp.Matrix(((x_expr if host == "oblique_prism" else sp.Integer(0)), sp.Integer(0), h_expr))
        coords.update({ti: coords[bi] + shift for ti, bi in zip(top, base, strict=True)})

    solids = [{"solid_id": sid, "solid_type": "pyramid" if poly else "prism", "notation": notation, "quote": header}]
    sim_goals = [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": sid, "quote": header}]
    described: list[dict[str, Any]] = []
    math_goals: list[dict[str, Any]] = []
    sections: list[dict[str, Any]] = []
    witnesses: list[dict[str, Any]] = []
    formulas: dict[str, str] = {}
    dim_map: dict[str, int] = {}

    asks = ["Hãy tính", "Yêu cầu tìm", "Tính", "Xác định"]
    ask = asks[template_variant % len(asks)]
    vol_noun = {"tetrahedron": "khối tứ diện", "square_pyramid": "khối chóp", "right_prism": "khối lăng trụ", "oblique_prism": "khối lăng trụ", "cube": "khối lập phương", "cuboid": "khối hộp chữ nhật"}[host]
    mid_lbl = next(ch for ch in ("I", "J", "M", "N", "E") if ch not in base and ch != p_apex)

    def append_vol() -> None:
        gid = f"q{len(math_goals) + 1}"
        gq = f"{ask} thể tích của {vol_noun} {notation}"
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "volume", "solid_id": sid, "target": {"solid_id": sid}, "quote": gq})
        vol = sp.simplify(x_expr * y_expr * h_expr * sp.Rational(1, (1 if rect else 2) * (3 if poly else 1)))
        formulas[gid] = str(vol)
        dim_map[gid] = 3

    def append_dist_pt_plane() -> None:
        gid = f"q{len(math_goals) + 1}"
        p3 = w if not rect else z
        pln = [p_apex, v, w] if host == "oblique_prism" else [p_apex, v, p3]
        pt = u
        a_pt, b_pt, c_pt = coords[pln[0]], coords[pln[1]], coords[pln[2]]
        nvec = (b_pt - a_pt).cross(c_pt - a_pt)
        dist = sp.simplify(abs((coords[pt] - a_pt).dot(nvec)) / nvec.norm())
        gq = f"{ask} khoảng cách từ đỉnh {pt} tới mặt phẳng ({''.join(pln)})"
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "distance", "solid_id": sid, "target": {"point": pt, "plane": pln}, "quote": gq})
        formulas[gid] = str(dist)
        dim_map[gid] = 1

    if goal_kind == "volume":
        append_vol()
    elif goal_kind == "dist_pt_plane":
        append_dist_pt_plane()
    elif goal_kind == "multi_vol_dist":
        append_vol()
        append_dist_pt_plane()
    elif goal_kind == "ang_lp":
        p_t = w
        p_f = top[0] if not poly else p_apex
        edge = [p_f, p_t]
        base_tri = [u, v, w]
        vec = coords[edge[1]] - coords[edge[0]]
        nrm = sp.Matrix((0, 0, 1))
        sin_sq = (vec.dot(nrm) ** 2) / vec.dot(vec)
        cos_sq = sp.simplify(1 - sin_sq)
        gq = f"{ask} góc giữa đường thẳng {''.join(edge)} và mặt phẳng ({''.join(base_tri)})"
        clauses.append(gq)
        gid = "q1"
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": "angle", "solid_id": sid, "target": {"line": edge, "plane": base_tri}, "quote": gq})
        formulas[gid] = str(cos_sq)
        dim_map[gid] = 0
    elif goal_kind == "described_area":
        b1, b2 = (v, z) if rect else (v, w)
        seg1 = [p_apex, b1]
        seg2 = [p_apex, b2]
        gq = (
            f"{ask} diện tích tam giác có ba đỉnh là {u}, "
            f"hình chiếu vuông góc của trung điểm của {''.join(seg1)} lên mặt phẳng ({''.join(base)}) "
            f"và trung điểm của {''.join(seg2)}"
        )
        m1_c = (coords[seg1[0]] + coords[seg1[1]]) / 2
        h1_c = sp.Matrix((m1_c[0], m1_c[1], 0))
        m2_c = (coords[seg2[0]] + coords[seg2[1]]) / 2
        area = sp.simplify((h1_c - coords[u]).cross(m2_c - coords[u]).norm() / 2)
        described.extend([
            {"described_id": "m1", "kind": "midpoint", "segment": seg1, "quote": gq},
            {"described_id": "h1", "kind": "orthogonal_projection", "point": "@m1", "plane": base, "quote": gq},
            {"described_id": "m2", "kind": "midpoint", "segment": seg2, "quote": gq},
        ])
        math_goals.append({"goal_id": "q1", "kind": "measurement", "goal_type": "area", "solid_id": sid, "target": {"polygon": [u, "@h1", "@m2"]}, "quote": gq})
        formulas["q1"] = str(area)
        dim_map["q1"] = 2
        clauses.append(gq)
    elif goal_kind == "constrained_section":
        edge = [p_apex, w if not rect else z]
        add_p("midpoint", f"Gọi {mid_lbl} là trung điểm của cạnh {''.join(edge)}", point=mid_lbl, segment=edge)
        sec_q = f"Dựng thiết diện của hình cắt bởi mặt phẳng ({u}{v}{mid_lbl})"
        sections.append({
            "section_id": "sec",
            "target_solid_id": sid,
            "plane_kind": "constrained",
            "constraints": [{"kind": "contains_points", "operands": [u, v, mid_lbl]}],
            "quote": sec_q,
        })
        sim_goals.append({"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": sec_q})
        clauses.append(sec_q)
    elif goal_kind == "intersection_line":
        pl1, pl2 = [u, v, w], [p_apex, u, v]
        sec_q = f"Dựng giao tuyến của hai mặt phẳng ({''.join(pl1)}) và ({''.join(pl2)})"
        sim_goals.append({"goal_id": "sg2", "kind": "construct_intersection_line", "target_planes": [pl1, pl2], "quote": sec_q})
        clauses.append(sec_q)
    elif goal_kind == "dist_midpoint_line":
        edge = [p_apex, v]
        add_p("midpoint", f"Gọi {mid_lbl} là trung điểm của {''.join(edge)}", point=mid_lbl, segment=edge)
        mid = (coords[p_apex] + coords[v]) / 2
        gq = f"{ask} khoảng cách từ {mid_lbl} đến đường thẳng {u}{w}"
        clauses.append(gq)
        math_goals.append({"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "solid_id": sid, "target": {"point": mid_lbl, "line": [u, w]}, "quote": gq})
        dvec = coords[w] - coords[u]
        formulas["q1"] = str(sp.simplify((mid - coords[u]).cross(dvec).norm() / dvec.norm()))
        dim_map["q1"] = 1
    else:
        raise ValueError(goal_kind)

    # Mix semicolon/comma/period connectors carefully without breaking clause segmentation
    if len(clauses) >= 2 and (template_variant % 3 == 2):
        body = f"{header}; {'; '.join(clauses[:-1])}. {clauses[-1]}."
    else:
        body = f"{header}. {'. '.join(clauses)}."
    payload: dict[str, Any] = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": body,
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
    payload = w2._prime_norm(payload)
    return {
        "case_id": case_id,
        "stage": stage,
        "stratum": stratum,
        "host": host,
        "group": f"{host}/{goal_kind}",
        "style": f"p11_v{template_variant}",
        "expected_status": "SERVED",
        "canonical": payload,
        "exact_oracle_formulas": formulas,
        "oracle": _make_oracle_meta(formulas, symbolic, dim_map),
        "witnesses": witnesses,
        "capability": _cap_flags(payload),
    }


def build_p11_circumscribes_sphere(
    *,
    case_id: str,
    host: str,
    goal_type: str,
    pool_idx: int,
    dims: tuple[int, int, int],
    symbolic: bool,
    variant: int,
    stage: int,
    stratum: str,
) -> dict[str, Any]:
    """Multi-solid circumscribed sphere around square_pyramid, regular_pyramid, or right_prism."""
    apex = P11_APEX_POOL[pool_idx % len(P11_APEX_POOL)]
    rect = host == "square_pyramid"
    base = list(P11_QUAD_POOLS[pool_idx % len(P11_QUAD_POOLS)] if rect else P11_TRI_POOLS[pool_idx % len(P11_TRI_POOLS)])
    if apex in base:
        apex = next(ch for ch in ("S", "O", "Q", "V", "T") if ch not in base)
    u, v, w = base[:3]
    top = [p + "'" for p in base]
    sph_notat = ["(S)", "(C)", "(M)", "(T)"][variant % 4]
    if sph_notat == "(S)" and apex == "S":
        sph_notat = "(C)"

    x, y, h = dims
    xq, yq, hq = _q(x, symbolic), _q(y, symbolic), _q(h, symbolic)
    premises: list[dict[str, Any]] = []
    intro = ["Cho", "Xét", "Trong không gian, cho", "Trong không gian, xét"][variant % 4]
    if host == "square_pyramid":
        notation = f"{apex}.{''.join(base)}"
        sq_p = [f"đáy {''.join(base)} là hình vuông cạnh {xq}", f"mặt đáy {''.join(base)} là hình vuông cạnh {xq}"][(variant // 2) % 2]
        pp_p = [f"{apex}{u} vuông góc với ({''.join(base)})", f"đường thẳng {apex}{u} vuông góc mặt phẳng ({''.join(base)})"][(variant // 3) % 2]
        q0 = f"{intro} hình chóp {notation} có {sq_p}, {pp_p} và {apex}{u} = {hq}"
        solid1 = {"solid_id": "s1", "solid_type": "pyramid", "notation": notation, "quote": q0}
        premises.extend([
            {"kind": "regular_polygon", "solid_id": "s1", "args": {"vertices": base, "side": xq}, "quote": q0},
            {"kind": "perpendicular_line_plane", "solid_id": "s1", "args": {"line": [apex, u], "plane": base}, "quote": q0},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [apex, u], "value": hq}, "quote": q0},
        ])
        rad = sp.sqrt(2 * x * x + h * h) / 2
    elif host == "regular_pyramid":
        # regular triangular pyramid: edge side x, lateral edge h (> x/sqrt(3))
        lat_h = max(h, x + 1)
        hq = _q(lat_h, symbolic)
        notation = f"{apex}.{''.join(base)}"
        lat_p = [f"cạnh bên {apex}{u} = {hq}", f"độ dài cạnh bên {apex}{u} bằng {hq}"][(variant // 2) % 2]
        q0 = f"{intro} hình chóp {notation} đều có cạnh đáy bằng {xq} và {lat_p}"
        solid1 = {"solid_id": "s1", "solid_type": "pyramid", "notation": notation, "quote": q0}
        premises.extend([
            {"kind": "regular_pyramid", "solid_id": "s1", "args": {"apex": apex, "base": base}, "quote": q0},
            {"kind": "regular_polygon", "solid_id": "s1", "args": {"vertices": base, "side": xq}, "quote": q0},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [apex, u], "value": hq}, "quote": q0},
        ])
        pyr_h = sp.sqrt(sp.Integer(lat_h) ** 2 - sp.Rational(x * x, 3))
        rad = sp.simplify(sp.Integer(lat_h) ** 2 / (2 * pyr_h))
    else:  # right_prism
        notation = f"{''.join(base)}.{''.join(top)}"
        rt_p = [f"đáy {''.join(base)} là tam giác vuông tại {u}", f"tam giác đáy {''.join(base)} vuông tại đỉnh {u}"][(variant // 2) % 2]
        q0 = f"{intro} hình lăng trụ đứng {notation} có {rt_p}, {u}{v} = {xq}, {u}{w} = {yq} và {u}{top[0]} = {hq}"
        solid1 = {"solid_id": "s1", "solid_type": "prism", "notation": notation, "quote": q0}
        premises.extend([
            {"kind": "right_prism", "solid_id": "s1", "args": {"base": base, "top": top}, "quote": q0},
            {"kind": "right_angle", "solid_id": "s1", "args": {"vertex": u, "rays": [v, w]}, "quote": q0},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [u, v], "value": xq}, "quote": q0},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [u, w], "value": yq}, "quote": q0},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [u, top[0]], "value": hq}, "quote": q0},
        ])
        rad = sp.sqrt(x * x + y * y + h * h) / 2

    noun = "hình chóp" if host != "right_prism" else "lăng trụ"
    rel_tpls = [
        f"Mặt cầu {sph_notat} ngoại tiếp {noun} {notation}",
        f"Gọi {sph_notat} là mặt cầu ngoại tiếp {noun} {notation}",
        f"Xét mặt cầu {sph_notat} ngoại tiếp {noun} {notation}",
    ]
    q1 = rel_tpls[(variant // 4) % len(rel_tpls)]
    solid2 = {"solid_id": "s2", "solid_type": "sphere", "notation": sph_notat, "quote": q1}
    rel = {"relation_id": "r1", "kind": "circumscribes", "solid_a": "s2", "solid_b": "s1", "quote": q1}
    ask = ["Tính", "Tìm", "Hãy tính", "Hãy tìm", "Xác định"][(variant // 3) % 5]
    cua = "của " if ((variant // 5) % 2 == 1) else ""
    if goal_type == "radius":
        q2 = f"{ask} bán kính {cua}mặt cầu {sph_notat}"
        ans = rad
        dm = 1
    elif goal_type == "area":
        q2 = f"{ask} diện tích {cua}mặt cầu {sph_notat}"
        ans = 4 * sp.pi * (rad ** 2)
        dm = 2
    else:
        q2 = f"{ask} thể tích {cua}khối cầu {sph_notat}"
        ans = sp.Rational(4, 3) * sp.pi * (rad ** 3)
        dm = 3

    text = f"{q0}. {q1}. {q2}."
    tgt = {"solid_id": "s2"} if goal_type == "volume" else {"solid": "s2"}
    math_goals = [{"goal_id": "q1", "kind": "measurement", "goal_type": goal_type, "solid_id": "s2", "target": tgt, "quote": q2}]
    formulas = {"q1": str(sp.simplify(ans))}
    payload = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": text,
        "solids": [solid1, solid2],
        "premises": premises,
        "relations": [rel],
        "simulation_goals": [
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q0},
            {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "s2", "quote": q1},
        ],
        "math_goals": math_goals,
        **({"length_unit": "a"} if symbolic else {}),
    }
    return {
        "case_id": case_id,
        "stage": stage,
        "stratum": stratum,
        "host": f"circum_sphere_{host}",
        "group": f"circum_sphere_{host}/{goal_type}",
        "style": f"p11_circum_{variant}",
        "expected_status": "SERVED",
        "canonical": payload,
        "exact_oracle_formulas": formulas,
        "oracle": _make_oracle_meta(formulas, symbolic, {"q1": dm}),
        "witnesses": [],
        "capability": _cap_flags(payload),
    }


def build_p11_curved_varied(
    *,
    case_id: str,
    host: str,
    pattern: str,
    with_section: bool,
    variant: int,
    r: int,
    h: int,
    symbolic: bool,
    stage: int,
    stratum: str,
) -> dict[str, Any]:
    """Curved solid builder with rich independent skeleton diversity & verified Source Gate wording."""
    if host == "cone" and "area" in pattern:
        triples = [(3, 4), (6, 8), (5, 12), (8, 15), (9, 12), (12, 16), (7, 24), (10, 24), (15, 20), (16, 12), (20, 15), (24, 7), (12, 5), (15, 8)]
        r, h = triples[(variant + r) % len(triples)]
    names = ["(E)", "(G)", "(L)", "(U)", "(V)", "(X)", "(Y)", "(Z)", "(N)", "(T)", "(C)", "(K)", "(M)"]
    notat = names[(variant * 3 + r) % len(names)]
    surf = {"cone": "hình nón", "cylinder": "hình trụ", "sphere": "mặt cầu"}[host]
    sol_noun = {"cone": "khối nón", "cylinder": "khối trụ", "sphere": "khối cầu"}[host]
    rq = _q(r, symbolic)
    hq = _q(h, symbolic)

    intro = ["Cho", "Xét", "Trong không gian, cho", "Trong không gian, xét", "Bài toán cho", "Cho một", "Xét một", "Giả sử xét"][variant % 8]
    if host == "sphere":
        dim_s = "có bán kính bằng " + rq
    else:
        h_first = (variant % 2 == 0)
        if h_first:
            dim_s = f"có chiều cao bằng {hq} và bán kính đáy bằng {rq}"
        else:
            dim_s = f"có bán kính đáy bằng {rq} và chiều cao bằng {hq}"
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
        p_name = "Q" if ((variant // 3) % 2 == 1) else "P"
        shape = "tam giác" if host == "cone" else "hình chữ nhật"
        sec_q = f"Mặt phẳng ({p_name}) đi qua trục của {surf} cắt {surf} theo một {shape}"
        clauses.append(sec_q)
        sections.append({"section_id": "sec", "plane_name": p_name, "target_solid_id": sid, "plane_kind": "axial_section", "quote": sec_q})
        sim_goals.append({"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": sec_q})
        witnesses.append({"goal_kind": "axial_polygon", "operands": {"plane": f"({p_name})", "kind": host, "radius": r, "height": h}})
    elif with_section and host == "sphere" and "+" not in pattern:
        p_name = "Q" if ((variant // 3) % 2 == 1) else "P"
        sec_q = f"Mặt phẳng ({p_name}) đi qua tâm của {surf}"
        clauses.append(sec_q)
        sections.append({"section_id": "sec", "plane_name": p_name, "target_solid_id": sid, "plane_kind": "through_center", "quote": sec_q})
        sim_goals.append({"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "sec", "quote": sec_q})

    ask = ["Tính", "Tìm", "Hãy tính", "Hãy tìm", "Xác định", "Yêu cầu tính"][(variant // 5) % 6]
    cua = "của "
    for k in pattern.split("+"):
        gid = f"q{len(math_goals) + 1}"
        if k == "volume":
            gq = f"{ask} thể tích {cua}{sol_noun} {notat}"
            ans = {"sphere": sp.Rational(4, 3) * r**3, "cylinder": r * r * h, "cone": sp.Rational(1, 3) * r * r * h}[host]
            tgt = {"solid_id": sid}
            dm = 3
        elif k == "area":
            gq = f"{ask} diện tích{' toàn phần' if host != 'sphere' else ''} {cua}{surf} {notat}"
            ans = {"sphere": 4 * r * r, "cylinder": 2 * r * (r + h), "cone": r * (r + sp.sqrt(r * r + h * h))}[host]
            tgt = {"solid": sid}
            dm = 2
        else:
            gq = f"{ask} diện tích xung quanh {cua}{surf} {notat}"
            ans = 2 * r * h if host == "cylinder" else r * sp.sqrt(r * r + h * h)
            tgt = {"solid": sid}
            dm = 2
        clauses.append(gq)
        math_goals.append({"goal_id": gid, "kind": "measurement", "goal_type": k, "solid_id": sid, "target": tgt, "quote": gq})
        formulas[gid] = str(sp.pi * ans)
        dim_map[gid] = dm

    join_sep = ". "
    text = f"{header}. {join_sep.join(clauses)}."
    payload: dict[str, Any] = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": text,
        "solids": [solid],
        "simulation_goals": sim_goals,
        **({"derived_sections": sections} if sections else {}),
        **({"math_goals": math_goals} if math_goals else {}),
        **({"length_unit": "a"} if symbolic else {}),
    }
    return {
        "case_id": case_id,
        "stage": stage,
        "stratum": stratum,
        "host": host,
        "group": f"{host}/{pattern}{'+sec' if with_section else ''}",
        "style": f"p11_curved_{variant}",
        "expected_status": "SERVED",
        "canonical": payload,
        "exact_oracle_formulas": formulas,
        "oracle": _make_oracle_meta(formulas, symbolic, dim_map),
        "witnesses": witnesses,
        "capability": _cap_flags(payload),
    }


def build_p11_neg_other(case_id: str, kind: str, idx: int, stratum: str, ref_pool: list[str] | None = None) -> dict[str, Any]:
    """Fresh Phase 11 wrappers for undefined_plane, ambiguous_midpoint, & unsupported_surface."""
    quad = P11_QUAD_POOLS[idx % len(P11_QUAD_POOLS)]
    tri = P11_TRI_POOLS[idx % len(P11_TRI_POOLS)]
    apex = P11_APEX_POOL[idx % len(P11_APEX_POOL)]
    if apex in quad or apex in tri:
        apex = "S"
    side, h_val = 4 + (idx % 6), 6 + (idx % 5)
    intros = ["Bài toán cho", "Trong không gian, cho", "Trong không gian, xét", "Xét", "Cho"]
    intr = intros[idx % len(intros)]
    sep = "; " if (idx % 3 == 2) else ". "
    pool = ref_pool or ["A1", "B1", "C1", "D1", "E1", "G1", "H1", "K1", "L1"]
    lbl = pool[idx % len(pool)]
    if kind == "undefined_plane":
        pn = lbl
        stem = f"{intr} hình chóp {apex}.{''.join(quad)} có đáy là hình vuông cạnh {side}a{sep}{apex}{quad[0]} vuông góc đáy và {apex}{quad[0]} = {h_val}a. "
        phs = [
            f"Dựng thiết diện của hình chóp với mặt phẳng ({pn})",
            f"Xác định thiết diện tạo bởi mặt phẳng ({pn})",
            f"Hãy tìm thiết diện cắt bởi mặt phẳng ({pn})",
            f"Tìm mặt cắt của khối chóp với mặt phẳng ({pn})",
        ]
        uq = phs[(idx // 2) % len(phs)]
        payload = {"schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION, "problem_text": stem + uq + ".", "solids": [], "unresolved": [{"unresolved_id": "u1", "kind": "missing_operand", "quote": uq, "subject_ref": pn, "missing_roles": ["target_line_or_plane"]}], "simulation_goals": []}
        accepted = ["AMBIGUOUS_FACT"]
    elif kind == "ambiguous_midpoint":
        pt = lbl
        stem = f"{intr} tứ diện {apex}.{''.join(tri)} có đáy là tam giác vuông cạnh góc vuông {side}a{sep}{apex}{tri[0]} = {h_val}a vuông góc đáy. "
        phs = [
            f"Gọi {pt} là trung điểm rồi dựng điểm {pt}",
            f"Lấy {pt} là trung điểm và xác định điểm {pt}",
            f"Đặt {pt} là trung điểm, hãy vẽ điểm {pt}",
            f"Cho {pt} là trung điểm, tìm vị trí điểm {pt}",
        ]
        uq = phs[(idx // 2) % len(phs)]
        payload = {"schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION, "problem_text": stem + uq + ".", "solids": [], "unresolved": [{"unresolved_id": "u1", "kind": "ambiguous", "quote": uq, "subject_ref": pt, "missing_roles": ["goal_object"]}], "simulation_goals": []}
        accepted = ["AMBIGUOUS_FACT"]
    else:  # unsupported_surface
        sf = lbl
        terms = ["mặt trụ parabol", "hình xuyến tròn xoay", "mặt hypeboloit một tầng", "mặt nón eliptic", "paraboloit tròn xoay", "mặt cầu elipxoit"]
        asks = ["tính thể tích của", "xác định thể tích của", "tìm diện tích toàn phần của", "hãy tính thể tích của"]
        uq = f"{intr} {terms[idx % len(terms)]} ({sf}) có tham số {2 + (idx % 5)}a, {asks[(idx // 2) % len(asks)]} ({sf})"
        payload = {"schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION, "problem_text": uq + ".", "solids": [], "unresolved": [{"unresolved_id": "u1", "kind": "unsupported", "quote": uq, "subject_ref": sf, "missing_roles": ["solid_notation"]}], "simulation_goals": []}
        accepted = ["OUT_OF_SCOPE", "AMBIGUOUS_FACT", "UNSUPPORTED_CAPABILITY"]
    return {
        "case_id": case_id,
        "stage": 7,
        "stratum": stratum,
        "host": kind,
        "group": f"negative/{kind}",
        "style": "negative",
        "expected_status": "REFUSED",
        "refusal_code": accepted[0],
        "accepted_refusal_codes": accepted,
        "canonical": payload,
        "exact_oracle_formulas": {},
        "oracle": {},
        "witnesses": [],
        "capability": {**_cap_flags(payload), "negative": True},
    }


def build_p11_contradictory(case_id: str, idx: int, stratum: str) -> dict[str, Any]:
    tri = P11_TRI_POOLS[idx % len(P11_TRI_POOLS)]
    apex = P11_APEX_POOL[idx % len(P11_APEX_POOL)]
    if apex in tri:
        apex = "S"
    u, v, w = tri
    leg1, leg2, hyp = 5 + (idx % 4), 4 + (idx % 3), 2 + (idx % 2)  # hypotenuse shorter than legs!
    h_val = 6 + (idx % 4)
    sym = idx % 2 == 0
    intros = ["Cho", "Xét", "Trong không gian, cho", "Trong không gian, xét"]
    s0 = f"{intros[idx % 4]} hình chóp {apex}.{''.join(tri)}"
    p1 = [f"Đáy {''.join(tri)} là tam giác vuông tại {u}", f"Tam giác {''.join(tri)} vuông tại đỉnh {u}"][(idx // 2) % 2]
    p2 = f"{u}{v} = {_q(leg1, sym)}"
    p3 = f"{u}{w} = {_q(leg2, sym)}"
    p4 = f"{v}{w} = {_q(hyp, sym)}"
    p5 = [f"{apex}{u} vuông góc với ({''.join(tri)})", f"Đường thẳng {apex}{u} vuông góc mặt phẳng ({''.join(tri)})"][(idx // 3) % 2]
    p6 = f"{apex}{u} = {_q(h_val, sym)}"
    asks = ["Tính thể tích khối chóp", "Hãy tính thể tích khối chóp", "Tìm thể tích tứ diện", "Xác định thể tích khối chóp"]
    gq = f"{asks[(idx // 4) % len(asks)]} {apex}.{''.join(tri)}"
    text = ". ".join([s0, p1, p2, p3, p4, p5, p6, gq]) + "."
    payload = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": text,
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": f"{apex}.{''.join(tri)}", "quote": s0}],
        "premises": [
            {"kind": "right_angle", "solid_id": "s1", "args": {"vertex": u, "rays": [v, w]}, "quote": p1},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [u, v], "value": _q(leg1, sym)}, "quote": p2},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [u, w], "value": _q(leg2, sym)}, "quote": p3},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [v, w], "value": _q(hyp, sym)}, "quote": p4},
            {"kind": "perpendicular_line_plane", "solid_id": "s1", "args": {"line": [apex, u], "plane": list(tri)}, "quote": p5},
            {"kind": "segment_length", "solid_id": "s1", "args": {"segment": [apex, u], "value": _q(h_val, sym)}, "quote": p6},
        ],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": s0}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": gq}],
        **({"length_unit": "a"} if sym else {}),
    }
    return {
        "case_id": case_id,
        "stage": 7,
        "stratum": stratum,
        "host": "contradictory_right_triangle",
        "group": "negative/contradictory",
        "style": "negative",
        "expected_status": "REFUSED",
        "refusal_code": "INCONSISTENT_FACTS",
        "accepted_refusal_codes": ["INCONSISTENT_FACTS"],
        "canonical": payload,
        "exact_oracle_formulas": {},
        "oracle": {},
        "witnesses": [],
        "capability": {**_cap_flags(payload), "negative": True},
    }


def build_p11_missing_dim(case_id: str, idx: int, stratum: str, include_height_for_minimal_pair: bool = False) -> dict[str, Any]:
    """Build clean missing_dimension negative (or its complete positive minimal-pair twin)."""
    quad = P11_QUAD_POOLS[idx % len(P11_QUAD_POOLS)]
    apex = P11_APEX_POOL[(idx + 1) % len(P11_APEX_POOL)]
    if apex in quad:
        apex = "S"
    side = 3 + (idx % 7)
    h_val = 5 + (idx % 5)
    sym = idx % 2 == 1
    intros = ["Cho", "Xét", "Trong không gian, cho", "Trong không gian, xét", "Cho một", "Xét một"]
    s0 = f"{intros[idx % len(intros)]} hình chóp {apex}.{''.join(quad)}"
    p1 = [f"Đáy {''.join(quad)} là hình vuông cạnh {_q(side, sym)}", f"Mặt đáy {''.join(quad)} là hình vuông cạnh {_q(side, sym)}", f"Biết đáy {''.join(quad)} là hình vuông cạnh {_q(side, sym)}"][(idx // 2) % 3]
    p2 = [f"Đường thẳng {apex}{quad[0]} vuông góc với ({''.join(quad)})", f"Cạnh bên {apex}{quad[0]} vuông góc mặt phẳng ({''.join(quad)})"][(idx // 3) % 2]
    asks = ["Tính thể tích khối chóp", "Tìm thể tích khối chóp", "Hãy tính thể tích khối chóp", "Xác định thể tích khối chóp", "Hãy tìm thể tích hình chóp"]
    gq = f"{asks[(idx // 4) % len(asks)]} {apex}.{''.join(quad)}"
    clauses = [s0, p1, p2]
    premises = [
        {"kind": "regular_polygon", "solid_id": "s1", "args": {"vertices": list(quad), "side": _q(side, sym)}, "quote": p1},
        {"kind": "perpendicular_line_plane", "solid_id": "s1", "args": {"line": [apex, quad[0]], "plane": list(quad)}, "quote": p2},
    ]
    if include_height_for_minimal_pair:
        p3 = f"Biết {apex}{quad[0]} = {_q(h_val, sym)}"
        clauses.append(p3)
        premises.append({"kind": "segment_length", "solid_id": "s1", "args": {"segment": [apex, quad[0]], "value": _q(h_val, sym)}, "quote": p3})
    text = ". ".join(clauses + [gq]) + "."
    formulas = {"q1": str(sp.Rational(side * side * h_val, 3))} if include_height_for_minimal_pair else {}
    payload = {
        "schema_version": tfn.TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": text,
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": f"{apex}.{''.join(quad)}", "quote": s0}],
        "premises": premises,
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": s0}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "solid_id": "s1", "target": {"solid_id": "s1"}, "quote": gq}],
        **({"length_unit": "a"} if sym else {}),
    }
    return {
        "case_id": case_id,
        "stage": 7,
        "stratum": stratum,
        "host": "missing_dimension" if not include_height_for_minimal_pair else "square_pyramid_pair",
        "group": "negative/missing_dimension" if not include_height_for_minimal_pair else "square_pyramid/minimal_pair",
        "style": "negative" if not include_height_for_minimal_pair else "minimal_pair_pos",
        "expected_status": "SERVED" if include_height_for_minimal_pair else "REFUSED",
        **({} if include_height_for_minimal_pair else {"refusal_code": "MISSING_DIMENSION", "accepted_refusal_codes": ["MISSING_DIMENSION"]}),
        "canonical": payload,
        "exact_oracle_formulas": formulas,
        "oracle": _make_oracle_meta(formulas, sym, {"q1": 3}) if include_height_for_minimal_pair else {},
        "witnesses": [],
        "capability": {**_cap_flags(payload), "negative": not include_height_for_minimal_pair},
    }


def _collect_all_historical(storage_root: Path, slm_root: Path) -> tuple[set[str], set[str], set[str]]:
    norm_set: set[str] = set()
    skel_set: set[str] = set()
    canon_set: set[str] = set()

    def reg_text(txt: str) -> None:
        if txt:
            norm_set.add(norm_exact_text(txt))
            skel_set.add(skeleton_key(txt))

    def reg_canon(c: dict[str, Any] | None) -> None:
        if isinstance(c, dict) and c.get("schema_version") == "typed-fact-next/2":
            canon_set.add(semantic_key(c))

    for vp in (
        slm_root / "training/datasets_v10/train_v10.jsonl",
        slm_root / "training/datasets_v10/val_v10.jsonl",
        slm_root / "training/datasets_v11/train_v11.jsonl",
        slm_root / "training/datasets_v11/val_v11.jsonl",
    ):
        if vp.is_file():
            for line in vp.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    msgs = json.loads(line).get("messages") or []
                    if len(msgs) >= 2:
                        reg_text(str(msgs[1].get("content") or ""))

    p8_dir = storage_root / "research/SS1/learned-semantics-20261205/verified-learning-data"
    for fn in ("learning_data_candidates.jsonl", "learning_data_train.jsonl", "learning_data_validation.jsonl"):
        p = p8_dir / fn
        if p.is_file():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    g = json.loads(line).get("gold_typed_facts") or {}
                    reg_text(g.get("problem_text", ""))
                    reg_canon(g)

    p9_dir = storage_root / "research/SS1/semantic-representation-20261206"
    for sub in ("learning/train.jsonl", "learning/validation.jsonl", "learning/holdout.jsonl", "learning/reeligibility.jsonl", "curved/holdout.jsonl", "development/composition.jsonl", "development-raw-comparison/composition.jsonl"):
        p = p9_dir / sub
        if p.is_file():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    g = r.get("canonical") or r.get("gold_typed_facts") or {}
                    reg_text(r.get("text") or g.get("problem_text", ""))
                    reg_canon(g)

    p10_dir = storage_root / "research/SS1/semantic-learning-generalization-20261206/dataset"
    for fn in ("train_labels.jsonl", "val_labels.jsonl", "holdout.jsonl"):
        p = p10_dir / fn
        if p.is_file():
            for line in p.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    r = json.loads(line)
                    reg_text(r.get("text", ""))
                    reg_canon(r.get("canonical"))
    return norm_set, skel_set, canon_set


def main() -> None:
    p = ArgumentParser(description=__doc__)
    p.add_argument("--storage-root", type=Path, default=Path(os.environ.get("AXO_STORAGE_ROOT", r"D:\Documents\axo-storage")))
    p.add_argument("--slm-root", type=Path, default=Path(os.environ.get("AXO_SLM_ROOT", r"C:\tmp\axo-slm")))
    p.add_argument("--output", type=Path)
    p.add_argument("--lock-holdout", action="store_true")
    args = p.parse_args()

    os.environ.update(ALLOW_LIVE_AI="0", AXO_DYNAMIC_CONSTRUCTION_MODE="off", AXO_CONSTRUCTION_EXECUTION="inline")
    out_dir = args.output or (args.storage_root / "research/SS1/semantic-reliability-hybrid-20261206/datasets")
    out_dir.mkdir(parents=True, exist_ok=True)
    gen = generate_historical_context()
    root_pat = _compile_gbnf_root(w2.build_grammar())

    p10_ds = args.storage_root / "research/SS1/semantic-learning-generalization-20261206/dataset"
    p10_train_labels = [json.loads(l) for l in (p10_ds / "train_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    p10_val_labels = [json.loads(l) for l in (p10_ds / "val_labels.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    p10_train_r2 = [json.loads(l) for l in (p10_ds / "train_r2.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    p10_v10_replay = [r for r in p10_train_r2 if r["stratum"] == "v10_replay"]

    hist_norm, hist_skel, hist_canon = _collect_all_historical(args.storage_root, args.slm_root)

    # ── 1. Failure-Driven New Training Specs (D1–D4) ────────────────────────────────────
    new_train_specs: list[dict[str, Any]] = []
    # D1a: Curved height before radius & symbolic/int diversity
    for i, (ch, pat) in enumerate([
        ("cone", "volume"), ("cone", "lateral_area"), ("cone", "area"), ("cone", "volume+lateral_area"),
        ("cylinder", "volume"), ("cylinder", "lateral_area"), ("cylinder", "area"), ("cylinder", "volume+area"),
        ("cone", "volume"), ("cylinder", "lateral_area"), ("cone", "area"), ("cylinder", "volume"),
        ("cone", "lateral_area"), ("cylinder", "area"), ("cone", "volume+lateral_area"), ("cylinder", "volume+area"),
    ]):
        new_train_specs.append(build_p11_curved_varied(
            case_id=f"P11T-D1-hbefore-{ch}-{i+1}",
            host=ch, pattern=pat, with_section=False,
            variant=(i * 2) * 2, r=2 + (i % 5), h=5 + ((i * 2) % 6), symbolic=(i % 2 == 0), stage=2, stratum="train_d1_curved_h",
        ))
    # D1b: Curved axial_section (cone + cylinder, both single and multi-goal)
    for i, (ch, pat) in enumerate([
        ("cone", "volume"), ("cone", "lateral_area"), ("cone", "area"), ("cone", "volume+lateral_area"),
        ("cylinder", "volume"), ("cylinder", "lateral_area"), ("cylinder", "area"), ("cylinder", "volume+area"),
        ("cone", "lateral_area"), ("cylinder", "area"), ("cone", "area"), ("cylinder", "volume+area"),
        ("cone", "volume"), ("cylinder", "lateral_area"), ("cone", "volume+lateral_area"), ("cylinder", "volume"),
    ]):
        new_train_specs.append(build_p11_curved_varied(
            case_id=f"P11T-D1-axial-{ch}-{i+1}",
            host=ch, pattern=pat, with_section=True,
            variant=1 + i * 5, r=3 + (i % 4), h=6 + ((i * 2) % 7), symbolic=(i % 2 == 1), stage=3, stratum="train_d1_axial",
        ))
    # D1c: Shuffled polyhedra clauses + Unicode primes + radicals/fractions
    hosts_p = ["tetrahedron", "square_pyramid", "right_prism", "oblique_prism", "cube", "cuboid"]
    qmodes = ["symbolic", "numeric", "radical", "radical3"]
    for i in range(40):
        host = hosts_p[i % len(hosts_p)]
        gk = ("volume", "dist_pt_plane", "ang_lp", "dist_midpoint_line", "described_area")[i % 5]
        new_train_specs.append(build_p11_poly_varied(
            case_id=f"P11T-D1-var-{host}-{gk}-{i+1}",
            host=host,
            goal_kind=gk,
            template_variant=i % 5,
            pool_idx=i % len(P11_QUAD_POOLS),
            dims=(3 + (i % 4), 4 + ((i * 2) % 4), 5 + ((i * 3) % 5)),
            qty_mode=qmodes[i % len(qmodes)],
            use_unicode_prime=(i % 2 == 1 and host in ("right_prism", "oblique_prism", "cube", "cuboid")),
            shuffle_seed=1000 + i,
            stage=2,
            stratum="train_d1_shuffled",
        ))
    # D2: Compositional multi_vol_dist + constrained_section + intersection_line + described_area + sphere multi
    for i in range(32):
        host = hosts_p[i % len(hosts_p)]
        gk = ("multi_vol_dist", "described_area", "constrained_section", "intersection_line")[i % 4]
        new_train_specs.append(build_p11_poly_varied(
            case_id=f"P11T-D2-comp-{host}-{gk}-{i+1}",
            host=host,
            goal_kind=gk,
            template_variant=(i + 1) % 5,
            pool_idx=(i + 2) % len(P11_QUAD_POOLS),
            dims=(2 + (i % 4), 5 + (i % 4), 6 + ((i * 2) % 5)),
            qty_mode="symbolic" if i % 2 == 0 else "numeric",
            use_unicode_prime=False,
            shuffle_seed=2000 + i,
            stage=4,
            stratum="train_d2_comp",
        ))
    for i in range(4):
        new_train_specs.append(build_curved_problem(
            case_id=f"P11T-D2-sphere-multi-{i+1}",
            host="sphere",
            pattern="area+volume",
            with_section=(i % 2 == 1),
            style=["textbook", "reordered", "exam", "colloquial"][i],
            name_idx=i + 4,
            r=2 + i,
            h=2 + i,
            symbolic=(i % 2 == 0),
            stage=4,
            stratum="train_d2_sphere",
        ))
    # D3: Circumscribes sphere around square_pyramid & regular_pyramid (unseen multi-solid relation)
    for i in range(20):
        ch = "square_pyramid" if i < 10 else "regular_pyramid"
        gt = ("radius", "area", "volume")[i % 3]
        new_train_specs.append(build_p11_circumscribes_sphere(
            case_id=f"P11T-D3-circum-{ch}-{i+1}",
            host=ch,
            goal_type=gt,
            pool_idx=i % len(P11_QUAD_POOLS),
            dims=(2 + (i % 3), 2 + (i % 3), 4 + (i % 4)),
            symbolic=(i % 2 == 0),
            variant=i * 3,
            stage=5,
            stratum="train_d3_circum",
        ))
    # D4: Hard Negatives & Minimal Pairs
    for i in range(6):
        new_train_specs.append(build_p11_missing_dim(f"P11T-D4-minpair-pos-{i+1}", i * 2, "train_d4_pair", include_height_for_minimal_pair=True))
        new_train_specs.append(build_p11_missing_dim(f"P11T-D4-minpair-neg-{i+1}", i * 2, "train_d4_neg", include_height_for_minimal_pair=False))
    for i in range(6):
        new_train_specs.append(build_p11_contradictory(f"P11T-D4-contra-{i+1}", i * 2, "train_d4_neg"))
    for i, nk in enumerate(["undefined_plane", "ambiguous_midpoint", "unsupported_surface"] * 3):
        new_train_specs.append(build_p11_neg_other(f"P11T-D4-neg-{nk}-{i+1}", nk, i, "train_d4_neg", ref_pool=["A", "B", "C", "D", "F", "O", "P", "Q", "J"]))

    # ── 2. New Targeted Validation Specs (~22 -> val_p11 total ~60) ─────────────────────
    new_val_specs: list[dict[str, Any]] = []
    for i, (ch, pat, ws) in enumerate([
        ("cone", "volume", False),
        ("cylinder", "lateral_area", False),
        ("cone", "lateral_area", True),
        ("cylinder", "area", True),
        ("sphere", "area+volume", False),
    ]):
        new_val_specs.append(build_p11_curved_varied(
            case_id=f"P11V-curved-{ch}-{i+1}",
            host=ch, pattern=pat, with_section=ws,
            variant=50 + i * 3, r=8 + i, h=11 + i, symbolic=(i % 2 == 0), stage=3, stratum="val_p11",
        ))
    for i, (host, gk) in enumerate([
        ("tetrahedron", "multi_vol_dist"), ("square_pyramid", "described_area"),
        ("right_prism", "volume"), ("oblique_prism", "constrained_section"),
        ("cuboid", "ang_lp"), ("cube", "dist_pt_plane"), ("right_prism", "dist_midpoint_line"),
        ("tetrahedron", "volume"), ("square_pyramid", "ang_lp"), ("right_prism", "intersection_line"),
        ("cuboid", "described_area"), ("oblique_prism", "dist_pt_plane"),
    ]):
        new_val_specs.append(build_p11_poly_varied(
            case_id=f"P11V-poly-{host}-{i+1}",
            host=host, goal_kind=gk, template_variant=(i + 2) % 5,
            pool_idx=(i + 4) % len(P11_QUAD_POOLS),
            dims=(4 + (i % 3), 6 + (i % 3), 7 + (i % 3)),
            qty_mode="symbolic" if i % 2 == 0 else "numeric",
            use_unicode_prime=(i % 2 == 1 and "prism" in host),
            shuffle_seed=3000 + i * 13, stage=3, stratum="val_p11",
        ))
    for i, ch in enumerate(["square_pyramid", "regular_pyramid", "right_prism"]):
        new_val_specs.append(build_p11_circumscribes_sphere(
            case_id=f"P11V-circum-{ch}-{i+1}",
            host=ch, goal_type=("radius", "area", "volume")[i],
            pool_idx=(i + 3) % len(P11_QUAD_POOLS),
            dims=(3 + i, 4 + i, 5 + i), symbolic=(i % 2 == 1), variant=40 + i * 5, stage=5, stratum="val_p11",
        ))
    for i in range(2):
        new_val_specs.append(build_p11_missing_dim(f"P11V-minpair-pos-{i+1}", 20 + i * 3, "val_p11", include_height_for_minimal_pair=True))
        new_val_specs.append(build_p11_missing_dim(f"P11V-minpair-neg-{i+1}", 20 + i * 3, "val_p11", include_height_for_minimal_pair=False))
        new_val_specs.append(build_p11_contradictory(f"P11V-contra-{i+1}", 20 + i * 3, "val_p11"))
    for i, nk in enumerate(["undefined_plane", "ambiguous_midpoint", "unsupported_surface"]):
        new_val_specs.append(build_p11_neg_other(f"P11V-neg-{nk}", nk, i, "val_p11", ref_pool=["R1", "S1", "T1"]))

    # ── 3. Fresh Locked Phase 11 Holdout Specs (~100 cases: 25 S1, 25 S2, 25 S3, 25 S4) ───
    holdout_specs: list[dict[str, Any]] = []
    # Build custom disjoint holdout wording pools to guarantee 0 skeleton overlap!
    # We run a deterministic pass over diverse template_variants, shuffle seeds, and parameter tuples.
    # S1_language (target 25)
    for i in range(32):
        host = hosts_p[i % len(hosts_p)]
        gk = ("volume", "dist_pt_plane", "ang_lp", "dist_midpoint_line")[i % 4]
        holdout_specs.append(build_p11_poly_varied(
            case_id=f"P11H-S1-{host}-{gk}-{i+1}",
            host=host, goal_kind=gk, template_variant=(i * 2 + 1) % 5,
            pool_idx=(i + 5) % len(P11_QUAD_POOLS),
            dims=(6 + (i % 5), 7 + ((i * 2) % 5), 9 + ((i * 3) % 5)),
            qty_mode=["symbolic", "numeric", "radical", "radical3"][i % 4],
            use_unicode_prime=(host in ("right_prism", "oblique_prism", "cube", "cuboid") and i % 2 == 0),
            shuffle_seed=5000 + i * 7, stage=6, stratum="S1_language",
        ))
    for i in range(14):
        ch = "cone" if i % 2 == 0 else "cylinder"
        pat = ("volume", "lateral_area", "area", "volume+lateral_area", "volume+area")[i % 5]
        holdout_specs.append(build_curved_problem(
            case_id=f"P11H-S1-curved-{ch}-{i+1}",
            host=ch, pattern=pat, with_section=False,
            style=["reordered", "holdout_syn", "holdout_s3", "val_b"][i % 4],
            name_idx=i + 1, r=12 + i, h=17 + i, symbolic=(i % 2 == 1), stage=6, stratum="S1_language",
        ))

    # S2_compositional (target 25)
    for i in range(44):
        host = hosts_p[i % len(hosts_p)]
        gk = ("multi_vol_dist", "described_area", "constrained_section", "intersection_line", "dist_midpoint_line")[i % 5]
        holdout_specs.append(build_p11_poly_varied(
            case_id=f"P11H-S2-{host}-{gk}-{i+1}",
            host=host, goal_kind=gk, template_variant=(i + 3) % 5,
            pool_idx=(i + 6) % len(P11_QUAD_POOLS),
            dims=(5 + (i % 5), 7 + ((i + 1) % 5), 8 + ((i * 2) % 6)),
            qty_mode="symbolic" if i % 2 == 0 else "numeric",
            use_unicode_prime=False,
            shuffle_seed=6000 + i * 11, stage=6, stratum="S2_compositional",
        ))

    # S3_unseen_host_goal (target 25)
    for i in range(18):
        ch = "cone" if i % 2 == 0 else "cylinder"
        pat = ("volume", "lateral_area", "area", "volume+lateral_area", "volume+area")[i % 5]
        holdout_specs.append(build_p11_curved_varied(
            case_id=f"P11H-S3-axial-{ch}-{i+1}",
            host=ch, pattern=pat, with_section=True,
            variant=100 + i * 9, r=14 + i, h=20 + i, symbolic=(i % 2 == 0), stage=6, stratum="S3_unseen_host_goal",
        ))
    for i in range(18):
        ch = ("right_prism", "square_pyramid", "regular_pyramid")[i % 3]
        gt = ("radius", "area", "volume")[i % 3]
        holdout_specs.append(build_p11_circumscribes_sphere(
            case_id=f"P11H-S3-circum-{ch}-{i+1}",
            host=ch, goal_type=gt,
            pool_idx=(i + 5) % len(P11_QUAD_POOLS),
            dims=(5 + (i % 4), 6 + (i % 4), 8 + (i % 4)),
            symbolic=(i % 2 == 0), variant=100 + i * 7, stage=6, stratum="S3_unseen_host_goal",
        ))
    for i in range(6):
        holdout_specs.append(build_p11_curved_varied(
            case_id=f"P11H-S3-sphere-{i+1}",
            host="sphere", pattern="area+volume", with_section=False,
            variant=200 + i * 5, r=15 + i, h=15 + i, symbolic=(i % 2 == 1), stage=6, stratum="S3_unseen_host_goal",
        ))

    # S4_hard_negative (target 25)
    for i in range(9):
        holdout_specs.append(build_p11_missing_dim(f"P11H-S4-missing_dim-{i+1}", 40 + i * 3, "S4_hard_negative", include_height_for_minimal_pair=False))
    for i in range(8):
        holdout_specs.append(build_p11_contradictory(f"P11H-S4-contra-{i+1}", 40 + i * 3, "S4_hard_negative"))
    ho_refs = ["K1", "L1", "M1", "H1", "E1", "G1", "D1", "X1", "Y1", "Z1"]
    for i in range(7):
        holdout_specs.append(build_p11_neg_other(f"P11H-S4-undef_plane-{i+1}", "undefined_plane", 40 + i * 3, "S4_hard_negative", ref_pool=ho_refs))
    for i in range(6):
        holdout_specs.append(build_p11_neg_other(f"P11H-S4-ambig_mid-{i+1}", "ambiguous_midpoint", 40 + i * 3, "S4_hard_negative", ref_pool=ho_refs))
    for i in range(6):
        holdout_specs.append(build_p11_neg_other(f"P11H-S4-unsupp-{i+1}", "unsupported_surface", 40 + i * 3, "S4_hard_negative", ref_pool=ho_refs))

    # ── Verify & Deduplicate cleanly ──────────────────────────────────────────────────
    drops: dict[str, Counter] = {"train_new": Counter(), "val_new": Counter(), "holdout": Counter()}

    def _filter_specs(
        bucket: str,
        specs: list[dict[str, Any]],
        forbid_norm: set[str],
        forbid_skel: set[str],
        forbid_canon: set[str],
        cap_by_stratum: dict[str, int] | None = None,
    ) -> list[dict[str, Any]]:
        kept: list[dict[str, Any]] = []
        s_cnt: Counter = Counter()
        for sp_row in specs:
            st = sp_row["stratum"]
            if cap_by_stratum and s_cnt[st] >= cap_by_stratum.get(st, 9999):
                continue
            ver = _verify_record(sp_row, gen)
            if ver is None:
                drops[bucket]["verify_failed"] += 1
                continue
            if not root_pat.match(ver["r2_json"]):
                drops[bucket]["gbnf_mismatch"] += 1
                continue
            nt, sk = ver["norm_text"], ver["skeleton"]
            sem = semantic_key(ver["canonical"])
            if nt in forbid_norm:
                drops[bucket]["norm_overlap"] += 1
                continue
            if sk in forbid_skel:
                drops[bucket]["skeleton_overlap"] += 1
                continue
            if sem in forbid_canon:
                drops[bucket]["semantic_overlap"] += 1
                continue
            forbid_norm.add(nt)
            forbid_skel.add(sk)
            forbid_canon.add(sem)
            ver["semantic_key"] = sem
            kept.append(ver)
            s_cnt[st] += 1
        return kept

    # Seed baseline val40 + p10 train227 into forbidden sets BEFORE adding new train/val/holdout
    p10_train_verified: list[dict[str, Any]] = []
    for r in p10_train_labels:
        enc = w2.encode(r["canonical"])
        raw = json.dumps(enc, ensure_ascii=False, separators=(",", ":"))
        assert root_pat.match(raw), f"P10 train failed tightened GBNF: {r['case_id']}"
        p10_train_verified.append({
            **r,
            "encoded_r2": enc,
            "r2_json": raw,
            "skeleton": skeleton_key(r["text"]),
            "norm_text": norm_exact_text(r["text"]),
            "semantic_key": semantic_key(r["canonical"]),
        })

    p10_val_verified: list[dict[str, Any]] = []
    for r in p10_val_labels:
        enc = w2.encode(r["canonical"])
        raw = json.dumps(enc, ensure_ascii=False, separators=(",", ":"))
        assert root_pat.match(raw), f"P10 val failed tightened GBNF: {r['case_id']}"
        p10_val_verified.append({
            **r,
            "encoded_r2": enc,
            "r2_json": raw,
            "skeleton": skeleton_key(r["text"]),
            "norm_text": norm_exact_text(r["text"]),
            "semantic_key": semantic_key(r["canonical"]),
        })

    used_norm = set(hist_norm) | {r["norm_text"] for r in p10_train_verified} | {r["norm_text"] for r in p10_val_verified}
    used_skel = set(hist_skel) | {r["skeleton"] for r in p10_train_verified} | {r["skeleton"] for r in p10_val_verified}
    used_canon = set(hist_canon) | {r["semantic_key"] for r in p10_train_verified} | {r["semantic_key"] for r in p10_val_verified}

    # New train (note: for minimal_pair in train, allow train vs historical P8/P9/P10 holdout separation)
    train_new_kept = _filter_specs("train_new", new_train_specs, used_norm, used_skel, used_canon)
    val_new_kept = _filter_specs("val_new", new_val_specs, used_norm, used_skel, used_canon, {"val_p11": 20})
    holdout_kept = _filter_specs(
        "holdout",
        holdout_specs,
        used_norm,
        used_skel,
        used_canon,
        {"S1_language": 25, "S2_compositional": 25, "S3_unseen_host_goal": 25, "S4_hard_negative": 25},
    )

    val_all = p10_val_verified + val_new_kept
    train_all_r2 = p10_train_verified + train_new_kept
    train_chatml_r2 = [_to_chatml(r) for r in train_all_r2]
    train_chatml_mixed = train_chatml_r2 + p10_v10_replay
    val_chatml_r2 = [_to_chatml(r) for r in val_all]
    holdout_chatml_r2 = [_to_chatml(r) for r in holdout_kept]

    def write_jsonl(path: Path, rows_list: list[dict[str, Any]]) -> None:
        path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows_list) + "\n", encoding="utf-8")

    p_train_r2 = out_dir / "train_p11_r2.jsonl"
    p_train_mix = out_dir / "train_p11_mixed.jsonl"
    p_train_lbl = out_dir / "train_p11_labels.jsonl"
    p_val_r2 = out_dir / "val_p11_r2.jsonl"
    p_val_lbl = out_dir / "val_p11_labels.jsonl"
    p_hold_r2 = out_dir / "holdout_p11_r2.jsonl"
    p_hold_lbl = out_dir / "holdout_p11.jsonl"

    write_jsonl(p_train_r2, train_chatml_r2)
    write_jsonl(p_train_mix, train_chatml_mixed)
    write_jsonl(p_train_lbl, train_all_r2)
    write_jsonl(p_val_r2, val_chatml_r2)
    write_jsonl(p_val_lbl, val_all)
    write_jsonl(p_hold_r2, holdout_chatml_r2)
    write_jsonl(p_hold_lbl, holdout_kept)

    # Audit zero overlaps explicitly!
    tr_n = {norm_exact_text(r["text"]) for r in train_all_r2} | {norm_exact_text(r["messages"][1]["content"]) for r in p10_v10_replay}
    tr_s = {skeleton_key(r["text"]) for r in train_all_r2} | {skeleton_key(r["messages"][1]["content"]) for r in p10_v10_replay}
    tr_c = {r["semantic_key"] for r in train_all_r2}
    tr_new_c = {r["semantic_key"] for r in train_new_kept}

    va_n = {norm_exact_text(r["text"]) for r in val_all}
    va_s = {skeleton_key(r["text"]) for r in val_all}
    va_c = {r["semantic_key"] for r in val_all}
    va_new_c = {r["semantic_key"] for r in val_new_kept}

    ho_n = {norm_exact_text(r["text"]) for r in holdout_kept}
    ho_s = {skeleton_key(r["text"]) for r in holdout_kept}
    ho_c = {r["semantic_key"] for r in holdout_kept}

    audit = {
        "schema": "p11-dataset-audit/1",
        "counts": {
            "p10_train_r2": len(p10_train_verified),
            "p11_train_new_d1_d4": len(train_new_kept),
            "train_r2_total": len(train_all_r2),
            "v10_replay": len(p10_v10_replay),
            "train_mixed_total": len(train_chatml_mixed),
            "p10_val40": len(p10_val_verified),
            "p11_val_new": len(val_new_kept),
            "val_total": len(val_all),
            "holdout_total": len(holdout_kept),
            "holdout_by_stratum": dict(Counter(r["stratum"] for r in holdout_kept)),
            "holdout_positive": sum(1 for r in holdout_kept if r["expected_status"] == "SERVED"),
            "holdout_negative": sum(1 for r in holdout_kept if r["expected_status"] != "SERVED"),
            "train_new_by_stratum": dict(Counter(r["stratum"] for r in train_new_kept)),
        },
        "drops": {k: dict(v) for k, v in drops.items()},
        "dedup_and_nonoverlap": {
            "norm_overlap_train_val": len(tr_n & va_n),
            "norm_overlap_train_holdout": len(tr_n & ho_n),
            "norm_overlap_val_holdout": len(va_n & ho_n),
            "skeleton_overlap_train_val": len(tr_s & va_s),
            "skeleton_overlap_train_holdout": len(tr_s & ho_s),
            "skeleton_overlap_val_holdout": len(va_s & ho_s),
            "semantic_overlap_train_val_frozen_p10_unresolved_only": len(tr_c & va_c),
            "semantic_overlap_train_new_val": len(tr_new_c & va_c),
            "semantic_overlap_train_val_new": len(tr_c & va_new_c),
            "semantic_overlap_train_holdout": len(tr_c & ho_c),
            "semantic_overlap_val_holdout": len(va_c & ho_c),
            "historical_norm_overlap_train_new": len({r["norm_text"] for r in train_new_kept} & hist_norm),
            "historical_norm_overlap_holdout": len(ho_n & hist_norm),
            "historical_skeleton_overlap_holdout": len(ho_s & hist_skel),
            "historical_semantic_overlap_holdout": len(ho_c & hist_canon),
            "protected_overlap": "NOT_MEASURED",
        },
        "gbnf_tightened_100pct_match": True,
        "dataset_sha256": {
            "train_p11_r2.jsonl": _file_sha(p_train_r2),
            "train_p11_mixed.jsonl": _file_sha(p_train_mix),
            "val_p11_r2.jsonl": _file_sha(p_val_r2),
            "val_p11_labels.jsonl": _file_sha(p_val_lbl),
            "holdout_p11_r2.jsonl": _file_sha(p_hold_r2),
            "holdout_p11.jsonl": _file_sha(p_hold_lbl),
        },
    }
    (RUN / "DATASET_AUDIT_AND_NONOVERLAP.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.lock_holdout:
        lock = {
            "schema": "p11-holdout-lock/1",
            "locked_before_training": True,
            "holdout_path": "<AXO_STORAGE>/research/SS1/semantic-reliability-hybrid-20261206/datasets/holdout_p11.jsonl",
            "holdout_r2_path": "<AXO_STORAGE>/research/SS1/semantic-reliability-hybrid-20261206/datasets/holdout_p11_r2.jsonl",
            "count": len(holdout_kept),
            "holdout_sha256": _file_sha(p_hold_lbl),
            "holdout_r2_sha256": _file_sha(p_hold_r2),
            "by_stratum": audit["counts"]["holdout_by_stratum"],
            "case_ids": [r["case_id"] for r in holdout_kept],
        }
        (RUN / "inputs/phase11-internal-holdout.lock.json").write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(audit["counts"], ensure_ascii=False))
    print(json.dumps(audit["dedup_and_nonoverlap"], ensure_ascii=False))
    print("DROPS:", audit["drops"])


if __name__ == "__main__":
    main()
