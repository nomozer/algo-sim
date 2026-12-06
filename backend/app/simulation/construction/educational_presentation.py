# -*- coding: utf-8 -*-
"""Structure-driven progressive solid formation & educational Scene3D presentation helpers.

Strictly derives all progressive construction steps, geometric classifications (e.g. orthogonality,
pyramid vs tetrahedron vs prism/cuboid/cube, cone/cylinder/sphere), and textbook Vietnamese
verbalizations directly from exact coordinates, `S.Polyhedron` topology, and `frame.chart_metric`.
ZERO hardcoding by case ID, vertex labels, or sample IDs.
"""
from __future__ import annotations

from fractions import Fraction
import math
import re
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S

from .graph import ConstructionProofGraph
from .objects import CurvedSolidWitness, SphereWitness, _fmt_frac, vec3_to_rational_list
from .state import InitialGeometryFrame

_SOLID_DISPLAY_NAMES: dict[str, str] = {
    "cone": "Hình nón",
    "cylinder": "Hình trụ",
    "frustum": "Hình nón cụt",
    "ball": "Mặt cầu",
    "sphere": "Mặt cầu",
}


def _coord_key(v: E.Vec3) -> tuple[Fraction, Fraction, Fraction]:
    return (v.x, v.y, v.z)


def _norm_disp(pid: str, names: dict[str, str]) -> str:
    return names.get(pid, pid)


def _metric_dot(u: E.Vec3, v: E.Vec3, chart: M.Metric) -> Fraction:
    with M.using(chart):
        return M.dot(u, v)


def _metric_norm_sq(u: E.Vec3, chart: M.Metric) -> Fraction:
    return _metric_dot(u, u, chart)


def _exact_frac_sqrt(val: Fraction) -> Fraction | None:
    """Return exact rational sqrt(val) when val >= 0 is a square of a Fraction, else None."""
    if val < 0:
        return None
    if val == 0:
        return Fraction(0)
    sn = math.isqrt(val.numerator)
    sd = math.isqrt(val.denominator)
    if sn * sn == val.numerator and sd * sd == val.denominator:
        return Fraction(sn, sd)
    return None


def _clean_unit(raw_unit: str | None) -> str:
    u = str(raw_unit or "").strip()
    return "" if not u or u == "1" else u


def _infer_problem_text_length_unit(problem_text: str) -> str | None:
    """Infer explicit source length unit ('cm'/'dm'/'mm'/'m', 'a', or '1') from problem prose without word collisions."""
    import unicodedata

    pt = unicodedata.normalize("NFC", str(problem_text or ""))
    pt = re.sub(r"\bcăn\s*(\d+)", r"√\1", pt, flags=re.IGNORECASE | re.UNICODE)
    pt = re.sub(r"\s*=\s*", "=", pt)
    if not pt.strip():
        return None
    metric_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*(cm|dm|mm|m)(?![A-Za-zÀ-Ỹà-ỹ])")
    mm = metric_re.search(pt)
    if mm:
        return mm.group(1)
    sym_a_num_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*a(?![A-Za-zÀ-Ỹà-ỹ])")
    sym_a_rad_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])a\s*(?:√\s*\d+|[²³])")
    sym_a_eq_re = re.compile(
        r"(?:=|bằng|cạnh|dài|bán\s+kính|chiều\s+cao|cao|khoảng\s+cách)\s*a(?![A-Za-zÀ-Ỹà-ỹ])",
        re.IGNORECASE | re.UNICODE,
    )
    if sym_a_num_re.search(pt) or sym_a_rad_re.search(pt) or sym_a_eq_re.search(pt):
        return "a"
    pure_num_dim_re = re.compile(
        r"(?:(?<![A-Za-zÀ-Ỹà-ỹ])(?:[A-Z][0-9]*'*){1,2}=\d+(?:[.,/]\d+)?|\b(?:bán\s+kính(?:\s+đáy)?|đường\s+kính|chiều\s+cao|cao|cạnh|khoảng\s+cách)(?:\s+\w+){0,3}\s+(?:bằng|=)?\s*\d+(?:[.,/]\d+)?|\b[RrHh]\s*=\s*\d+(?:[.,/]\d+)?)(?![A-Za-zÀ-Ỹà-ỹ°])",
        re.IGNORECASE | re.UNICODE,
    )
    if pure_num_dim_re.search(pt):
        return "1"
    return None


def resolve_effective_display_length_unit(frame: InitialGeometryFrame) -> tuple[str, dict[str, Any]]:
    """Resolve display length unit grounded in problem source wording, flagging stale frame mismatches."""
    raw_lu = str(getattr(frame, "length_unit", "") or "1").strip() or "1"
    inferred = _infer_problem_text_length_unit(str(getattr(frame, "problem_text", "") or ""))
    if inferred is None:
        return raw_lu, {
            "frame_length_unit": raw_lu,
            "inferred_source_unit": raw_lu,
            "effective_display_unit": raw_lu,
            "source_unit_mismatch": False,
        }
    mismatch = inferred != raw_lu and not (inferred == "1" and raw_lu in ("", "1"))
    return inferred, {
        "frame_length_unit": raw_lu,
        "inferred_source_unit": inferred,
        "effective_display_unit": inferred,
        "source_unit_mismatch": bool(mismatch),
    }


def format_exact_length_sq(norm_sq: Fraction, raw_unit: str | None = "a") -> str:
    """Format exact sqrt(norm_sq) in textbook Vietnamese style (e.g. '6a', 'a√2', '5'), zero float drift."""
    if norm_sq <= 0:
        return "0"
    unit = _clean_unit(raw_unit)
    n, d = norm_sq.numerator, norm_sq.denominator
    nd = n * d
    k = 1
    tmp = nd
    f = 2
    while f * f <= tmp:
        while tmp % (f * f) == 0:
            k *= f
            tmp //= f * f
        f += 1
    g = math.gcd(k, d)
    num_c, den_c, rad = k // g, d // g, tmp
    if rad == 1:
        if den_c == 1:
            return f"{num_c}{unit}" if unit else str(num_c)
        return f"{num_c}/{den_c}{unit}" if unit else f"{num_c}/{den_c}"
    coef = "" if num_c == 1 else str(num_c)
    mid = f"{coef}{unit}√{rad}" if unit else f"{coef}√{rad}"
    return mid if den_c == 1 else f"{mid}/{den_c}"


def _edge_len_str(u: E.Vec3, v: E.Vec3, chart: M.Metric, unit: str | None) -> str:
    return format_exact_length_sq(_metric_norm_sq(v - u, chart), unit)


def _classify_polygon_face_vi(verts: list[E.Vec3], chart: M.Metric) -> str:
    """Classify polygon shape strictly from exact Gram-metric edge lengths & angles."""
    n = len(verts)
    if n == 3:
        sides = [_metric_norm_sq(verts[(i + 1) % 3] - verts[i], chart) for i in range(3)]
        has_right = any(
            _metric_dot(verts[(i + 1) % 3] - verts[i], verts[(i + 2) % 3] - verts[(i + 1) % 3], chart) == 0
            for i in range(3)
        )
        eq_count = len(set(sides))
        if eq_count == 1:
            return "tam giác đều"
        if has_right and eq_count == 2:
            return "tam giác vuông cân"
        if has_right:
            return "tam giác vuông"
        if eq_count == 2:
            return "tam giác cân"
        return "tam giác"
    if n == 4:
        e = [verts[(i + 1) % 4] - verts[i] for i in range(4)]
        lens = [_metric_norm_sq(vec, chart) for vec in e]
        right0 = _metric_dot(e[0], e[1], chart) == 0
        all_right = all(_metric_dot(e[i], e[(i + 1) % 4], chart) == 0 for i in range(4))
        opp_par = (e[0] + e[2] == E.Vec3(Fraction(0), Fraction(0), Fraction(0)))
        if all_right and len(set(lens)) == 1:
            return "hình vuông"
        if all_right:
            return "hình chữ nhật"
        if len(set(lens)) == 1 and opp_par and not right0:
            return "hình thoi"
        if opp_par and e[1] + e[3] == E.Vec3(Fraction(0), Fraction(0), Fraction(0)):
            return "hình bình hành"
        return "tứ giác"
    return f"đa giác {n} cạnh"


def _analyze_polyhedron_topology(
    poly: S.Polyhedron,
    frame: InitialGeometryFrame,
    point_coords: dict[str, E.Vec3],
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Classify `S.Polyhedron` deterministically as pyramid or prism without hardcoding labels."""
    if not poly.vertices or not poly.faces:
        return None

    coord_to_pid = {_coord_key(v): pid for pid, v in sorted(point_coords.items())}
    v_ids: list[str] = []
    for idx, v in enumerate(poly.vertices):
        pid = coord_to_pid.get(_coord_key(v))
        if not pid:
            return None
        v_ids.append(pid)

    n_verts = len(poly.vertices)
    faces = [list(f) for f in poly.faces]

    # Try Prism detection: 2 disjoint faces covering all vertices with equal vertex count >= 3
    for i in range(len(faces)):
        for j in range(i + 1, len(faces)):
            f1, f2 = faces[i], faces[j]
            if len(f1) >= 3 and len(f1) == len(f2) and len(f1) * 2 == n_verts:
                s1, s2 = set(f1), set(f2)
                if s1.isdisjoint(s2) and len(s1 | s2) == n_verts:
                    # Pick lower-z face as bottom base (or lexicographic tiebreak)
                    z1 = sum(poly.vertices[k].z for k in f1)
                    z2 = sum(poly.vertices[k].z for k in f2)
                    bot_idx, top_idx = (f1, f2) if z1 <= z2 else (f2, f1)
                    # Build edge map across remaining quad faces
                    bot_set, top_set = set(bot_idx), set(top_idx)
                    lat_pairs: list[tuple[int, int]] = []
                    seen_u: set[int] = set()
                    for f in faces:
                        if len(f) == 4:
                            for m in range(4):
                                u, w = f[m], f[(m + 1) % 4]
                                if u in bot_set and w in top_set and u not in seen_u:
                                    lat_pairs.append((u, w))
                                    seen_u.add(u)
                                elif w in bot_set and u in top_set and w not in seen_u:
                                    lat_pairs.append((w, u))
                                    seen_u.add(w)
                    if len(lat_pairs) == len(bot_idx):
                        b_vecs = [poly.vertices[k] for k in bot_idx]
                        b_shape = _classify_polygon_face_vi(b_vecs, frame.chart_metric)
                        e_b1 = b_vecs[1] - b_vecs[0]
                        e_b2 = b_vecs[-1] - b_vecs[0]
                        is_right = all(
                            _metric_dot(poly.vertices[w] - poly.vertices[u], e_b1, frame.chart_metric) == 0
                            and _metric_dot(poly.vertices[w] - poly.vertices[u], e_b2, frame.chart_metric) == 0
                            for u, w in lat_pairs
                        )
                        lat_lens = {_metric_norm_sq(poly.vertices[w] - poly.vertices[u], frame.chart_metric) for u, w in lat_pairs}
                        b_lens = {_metric_norm_sq(b_vecs[(k + 1) % len(b_vecs)] - b_vecs[k], frame.chart_metric) for k in range(len(b_vecs))}
                        is_cube = is_right and b_shape == "hình vuông" and lat_lens == b_lens
                        is_cuboid = is_right and b_shape in ("hình vuông", "hình chữ nhật") and not is_cube
                        kind_vi = (
                            "hình lập phương"
                            if is_cube
                            else ("hình hộp chữ nhật" if is_cuboid else ("hình lăng trụ đứng" if is_right else "hình lăng trụ xiên"))
                        )
                        return {
                            "kind": "prism",
                            "kind_vi": kind_vi,
                            "is_right": is_right,
                            "vertex_ids": v_ids,
                            "bottom_indices": bot_idx,
                            "top_indices": top_idx,
                            "lateral_pairs": lat_pairs,
                            "base_shape_vi": b_shape,
                        }

    # Try Pyramid detection: 1 base face (highest vertex count, or containing lowest-z vertices) + 1 apex
    candidate_bases = sorted(
        faces,
        key=lambda f: (-len(f), sum(poly.vertices[k].z for k in f) / max(1, len(f))),
    )
    for f_base in candidate_bases:
        rem = [k for k in range(n_verts) if k not in set(f_base)]
        if len(rem) == 1:
            apex_i = rem[0]
            b_vecs = [poly.vertices[k] for k in f_base]
            b_shape = _classify_polygon_face_vi(b_vecs, frame.chart_metric)
            e1 = b_vecs[1] - b_vecs[0]
            e2 = b_vecs[-1] - b_vecs[0]
            # Check strictly via Gram metric whether any apex->base_vertex edge is an exact altitude
            perp_foot_idx: int | None = None
            apex_v = poly.vertices[apex_i]
            for bi in f_base:
                edge_vec = apex_v - poly.vertices[bi]
                if _metric_dot(edge_vec, e1, frame.chart_metric) == 0 and _metric_dot(edge_vec, e2, frame.chart_metric) == 0:
                    perp_foot_idx = bi
                    break
            kind_vi = "tứ diện" if n_verts == 4 else "hình chóp"
            return {
                "kind": "pyramid",
                "kind_vi": kind_vi,
                "vertex_ids": v_ids,
                "apex_index": apex_i,
                "base_indices": f_base,
                "perp_foot_index": perp_foot_idx,
                "base_shape_vi": b_shape,
            }

    return None


def _make_given_edge_obj(
    u_id: str,
    v_id: str,
    u_pt: E.Vec3,
    v_pt: E.Vec3,
    *,
    role_desc: str,
    names: dict[str, str],
) -> dict[str, Any]:
    u_disp, v_disp = _norm_disp(u_id, names), _norm_disp(v_id, names)
    pa = vec3_to_rational_list(u_pt)
    pb = vec3_to_rational_list(v_pt)
    oid = f"edge_given_{u_id}_{v_id}"
    return {
        "id": oid,
        "label": f"{role_desc} {u_disp}{v_disp}",
        "notation": f"{u_disp}{v_disp}",
        "reference": oid,
        "role": f"{role_desc} {u_disp}{v_disp}",
        "display_label": f"{u_disp}{v_disp}",
        "type": "segment3",
        "origin": "given",
        "producer": None,
        "depends": sorted([u_id, v_id]) if u_id == v_id else [u_id, v_id],
        "dependency_edges": [{"source_id": d, "relation": "topological"} for d in (u_id, v_id)],
        "display_group": ["given", "edge"],
        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
        "source": {"provenance": "GIVEN_OBJECT", "proof_node_id": None, "producing_operation_id": None},
        "computational_depends": [u_id, v_id],
        "visible_prerequisites": [u_id, v_id],
        "render": "segment",
        "point_a": pa,
        "point_b": pb,
        "endpoints": [pa, pb],
        "endpoint_ids": [u_id, v_id],
    }


def _make_given_polygon_obj(
    oid: str,
    vert_ids: list[str],
    vert_pts: list[E.Vec3],
    *,
    label: str,
    notation: str,
    surface_role: str,
    formation_roles: list[str],
) -> dict[str, Any]:
    coords = [vec3_to_rational_list(v) for v in vert_pts]
    return {
        "id": oid,
        "label": label,
        "notation": notation,
        "reference": oid,
        "role": label,
        "display_label": notation,
        "type": "polygon3",
        "render": "polygon",
        "origin": "given",
        "producer": None,
        "depends": list(vert_ids),
        "dependency_edges": [{"source_id": vid, "relation": "topological"} for vid in vert_ids],
        "display_group": ["given", "face"],
        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
        "source": {"provenance": "GIVEN_OBJECT", "proof_node_id": None, "producing_operation_id": None},
        "computational_depends": list(vert_ids),
        "visible_prerequisites": list(vert_ids),
        "vertices": coords,
        "polygon": coords,
        "vertex_ids": list(vert_ids),
        "closed": True,
        "fill_visible": True,
        "occludes_edges": False,
        "surface_role": surface_role,
        "formation_roles": list(formation_roles),
    }


def _edge_symbol_in_problem_text(problem_text: str, a_sym: str, b_sym: str) -> str | None:
    """Return 'AB' or 'BA' if explicitly mentioned in source problem_text, preferring `AB =` match."""
    pt = str(problem_text or "")
    if not pt or not a_sym or not b_sym:
        return None
    for cand in (f"{a_sym}{b_sym}", f"{b_sym}{a_sym}"):
        if re.search(rf"(?<![A-Za-z0-9'′]){re.escape(cand)}\s*=", pt):
            return cand
    for cand in (f"{a_sym}{b_sym}", f"{b_sym}{a_sym}"):
        if re.search(rf"(?<![A-Za-z0-9'′]){re.escape(cand)}(?![A-Za-z0-9'′])", pt):
            return cand
    return None


def _pick_source_edge_from_group(
    problem_text: str,
    pairs: list[tuple[int, int]],
    vids: list[str],
    pts: list[E.Vec3],
    chart: M.Metric,
    unit: str | None,
    names: dict[str, str],
) -> tuple[str, str]:
    """Pick `(edge_sym, exact_len)` matching `problem_text` when stated, else deterministic first pair."""
    for i, j in pairs:
        si = _norm_disp(vids[i], names)
        sj = _norm_disp(vids[j], names)
        matched = _edge_symbol_in_problem_text(problem_text, si, sj)
        if matched is not None:
            return matched, _edge_len_str(pts[i], pts[j], chart, unit)
    i0, j0 = pairs[0]
    s0 = _norm_disp(vids[i0], names)
    s1 = _norm_disp(vids[j0], names)
    return f"{s0}{s1}", _edge_len_str(pts[i0], pts[j0], chart, unit)


def _format_base_given_phrase(
    shape_vi: str,
    base_vids: list[str],
    base_pts: list[E.Vec3],
    chart: M.Metric,
    unit: str | None,
    names: dict[str, str],
    *,
    problem_text: str = "",
) -> tuple[str, str]:
    """Build concise, source-grounded textbook description for a pyramid/prism base face."""
    base_sym = "".join(_norm_disp(x, names) for x in base_vids)
    n = len(base_pts)
    if n == 4:
        e_sym_a, e_len_a = _pick_source_edge_from_group(
            problem_text, [(0, 1), (2, 3)], base_vids, base_pts, chart, unit, names
        )
        e_sym_b, e_len_b = _pick_source_edge_from_group(
            problem_text, [(1, 2), (3, 0)], base_vids, base_pts, chart, unit, names
        )
        # Preserve problem-text ordering between side A and side B if both appear in prompt
        if problem_text:
            pos_a = problem_text.find(e_sym_a)
            pos_b = problem_text.find(e_sym_b)
            if pos_a >= 0 and pos_b >= 0 and pos_b < pos_a:
                e_sym_a, e_len_a, e_sym_b, e_len_b = e_sym_b, e_len_b, e_sym_a, e_len_a
        if shape_vi == "hình vuông":
            return (
                f"Dựng hình vuông {base_sym} cạnh {e_len_a}.",
                f"Đặt hình vuông đáy {base_sym} cạnh {e_len_a} làm mặt phẳng chuẩn để dựng hình.",
            )
        if shape_vi == "hình thoi":
            return (
                f"Dựng hình thoi {base_sym} cạnh {e_len_a}.",
                f"Đặt hình thoi đáy {base_sym} cạnh {e_len_a} theo giả thiết làm mặt phẳng gốc.",
            )
        if shape_vi == "hình chữ nhật":
            return (
                f"Dựng hình chữ nhật {base_sym} với {e_sym_a} = {e_len_a}, {e_sym_b} = {e_len_b}.",
                f"Đặt đáy chữ nhật {base_sym} với hai kích thước {e_sym_a} = {e_len_a} và {e_sym_b} = {e_len_b}.",
            )
        return (
            f"Dựng {shape_vi} {base_sym} với {e_sym_a} = {e_len_a}, {e_sym_b} = {e_len_b}.",
            f"Đặt mặt đáy {base_sym} ({shape_vi}) làm mặt phẳng chuẩn để dựng hình.",
        )
    if n == 3:
        sides_sq = [_metric_norm_sq(base_pts[(i + 1) % 3] - base_pts[i], chart) for i in range(3)]
        if shape_vi == "tam giác đều":
            s0 = format_exact_length_sq(sides_sq[0], unit)
            return (
                f"Dựng tam giác đều {base_sym} cạnh {s0}.",
                f"Đặt tam giác đều đáy {base_sym} cạnh {s0} làm mặt phẳng gốc.",
            )
        if shape_vi in ("tam giác vuông", "tam giác vuông cân"):
            for k in range(3):
                p_prev = base_pts[(k - 1) % 3] - base_pts[k]
                p_next = base_pts[(k + 1) % 3] - base_pts[k]
                if _metric_dot(p_prev, p_next, chart) == 0:
                    vk = _norm_disp(base_vids[k], names)
                    v1 = _norm_disp(base_vids[(k + 1) % 3], names)
                    v2 = _norm_disp(base_vids[(k - 1) % 3], names)
                    l1 = _edge_len_str(base_pts[k], base_pts[(k + 1) % 3], chart, unit)
                    l2 = _edge_len_str(base_pts[k], base_pts[(k - 1) % 3], chart, unit)
                    s1 = _edge_symbol_in_problem_text(problem_text, vk, v1) or f"{vk}{v1}"
                    s2 = _edge_symbol_in_problem_text(problem_text, vk, v2) or f"{vk}{v2}"
                    if problem_text:
                        pos1 = problem_text.find(s1)
                        pos2 = problem_text.find(s2)
                        if pos1 >= 0 and pos2 >= 0 and pos2 < pos1:
                            s1, l1, s2, l2 = s2, l2, s1, l1
                    return (
                        f"Dựng tam giác {base_sym} vuông tại {vk}, {s1} = {l1} và {s2} = {l2}.",
                        f"Đặt tam giác đáy {base_sym} vuông tại {vk} với hai cạnh góc vuông {s1} = {l1}, {s2} = {l2}.",
                    )
        l_parts = [
            f"{_norm_disp(base_vids[i], names)}{_norm_disp(base_vids[(i + 1) % 3], names)} = {format_exact_length_sq(sides_sq[i], unit)}"
            for i in range(3)
        ]
        return (
            f"Dựng {shape_vi} {base_sym} ({', '.join(l_parts)}).",
            f"Đặt {shape_vi} đáy {base_sym} theo kích thước giả thiết để làm mặt phẳng chuẩn.",
        )
    return (
        f"Dựng đáy {base_sym} là {shape_vi} theo giả thiết.",
        f"Đặt mặt đáy {base_sym} ({shape_vi}) làm mặt phẳng gốc để dựng hình.",
    )


def _find_polyhedron_edge_and_face_givens(
    scene_objs: list[dict[str, Any]],
    released: set[str],
    v_ids: list[str],
    poly: S.Polyhedron,
    points_coords: dict[str, E.Vec3],
) -> tuple[list[str], list[str]]:
    """Collect redundant GIVEN edge lines (`ln_*`) and polyhedron face planes (`day_*`, `mat_*`) cleanly into CLOSE_SOLID."""
    edge_pairs: set[frozenset[E.Vec3]] = set()
    for f in poly.faces:
        for k in range(len(f)):
            va, vb = poly.vertices[f[k]], poly.vertices[f[(k + 1) % len(f)]]
            edge_pairs.add(frozenset((va, vb)))
    face_coord_sets = [frozenset(poly.vertices[idx] for idx in f) for f in poly.faces]

    line_ids: list[str] = []
    face_plane_ids: list[str] = []
    for o in scene_objs:
        oid = o.get("id")
        if not oid or oid in released or o.get("origin") != "given":
            continue
        otype = o.get("type")
        if oid.startswith(("day_", "mat_", "pl_base")) and otype == "plane3":
            o.setdefault("formation_roles", [])
            if "CONSTRUCT_AUXILIARY_GEOMETRY" not in o["formation_roles"]:
                o["formation_roles"] = ["CONSTRUCT_AUXILIARY_GEOMETRY"]
            dg = list(o.get("display_group") or [])
            if "face_plane_ref" not in dg:
                dg.append("face_plane_ref")
            o["display_group"] = dg
            face_plane_ids.append(oid)
        elif oid.startswith("ln_") and otype == "line3":
            deps = [points_coords.get(d) for d in (o.get("depends") or ()) if d in points_coords]
            is_edge_line = False
            if len(deps) == 2 and deps[0] is not None and deps[1] is not None:
                if frozenset((deps[0], deps[1])) in edge_pairs:
                    is_edge_line = True
            else:
                # Geometric check if line contains any solid edge
                l_pts = o.get("point")
                l_dir = o.get("direction")
                if l_pts and l_dir:
                    lp = E.Vec3(*(Fraction(x) for x in l_pts))
                    ld = E.Vec3(*(Fraction(x) for x in l_dir))
                    z0 = E.Vec3(Fraction(0), Fraction(0), Fraction(0))
                    for ep in edge_pairs:
                        va, vb = tuple(ep)
                        if (va - lp).cross(ld) == z0 and (vb - lp).cross(ld) == z0:
                            is_edge_line = True
                            break
            if is_edge_line:
                o["formation_roles"] = ["CONSTRUCT_AUXILIARY_GEOMETRY"]
                dg = list(o.get("display_group") or [])
                if "edge_line_ref" not in dg:
                    dg.append("edge_line_ref")
                o["display_group"] = dg
                line_ids.append(oid)
        elif oid.startswith("ln_") and face_coord_sets:
            pass
    return line_ids, face_plane_ids


def _plane_distance_str_from_point(
    pt: E.Vec3,
    pl: E.Plane3,
    chart: M.Metric,
    unit: str | None,
) -> str:
    """Exact formatted orthogonal distance from `pt` to `pl` in `chart` metric."""
    with M.using(chart):
        # Project using kernel/exact Gram dual of pl.normal
        # d^2 = (pl.signed_eval(pt))^2 / ||dual(pl.normal)||^2
        s_eval = pl.signed_eval(pt)
        if s_eval == 0:
            return "0"
        # Compute g^{-1}(n) = dual vector u such that g(u, ·) = n
        g = chart.g
        # Solve 3x3 linear system G * u = n via Cramer's rule with exact Fraction
        def det3(c0: tuple[Fraction, Fraction, Fraction], c1: tuple[Fraction, Fraction, Fraction], c2: tuple[Fraction, Fraction, Fraction]) -> Fraction:
            return (
                c0[0] * (c1[1] * c2[2] - c1[2] * c2[1])
                - c1[0] * (c0[1] * c2[2] - c0[2] * c2[1])
                + c2[0] * (c0[1] * c1[2] - c0[2] * c1[1])
            )
        col0 = (g[0][0], g[1][0], g[2][0])
        col1 = (g[0][1], g[1][1], g[2][1])
        col2 = (g[0][2], g[1][2], g[2][2])
        n_vec = (pl.normal.x, pl.normal.y, pl.normal.z)
        dg = det3(col0, col1, col2)
        if dg == 0:
            return ""
        u_dual = E.Vec3(det3(n_vec, col1, col2) / dg, det3(col0, n_vec, col2) / dg, det3(col0, col1, n_vec) / dg)
        n_dual_sq = pl.normal.dot(u_dual)
        if n_dual_sq <= 0:
            return ""
        d_sq = (s_eval * s_eval) / n_dual_sq
    return format_exact_length_sq(d_sq, unit)


def append_missing_source_planes_and_collect_init_steps(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene_objs: list[dict[str, Any]],
    included_ids: set[str],
    names: dict[str, str],
    *,
    deferred_out: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build ordered progressive GIVEN steps + source planes without premature point/plane leakage.

    When `deferred_out` is supplied, curved-solid cutting planes and cutting-plane intersection points that belong to
    later `op.curved_solid_plane_section` nodes can be deferred cleanly until that cutting operation so they NEVER
    appear before the solid shell and cutting plane exist.
    """
    problem_text = str(getattr(frame, "problem_text", "") or "")
    eff_unit, unit_diag = resolve_effective_display_length_unit(frame)
    pt_necessity = classify_point_necessity(frame, proof_graph)
    orphan_point_ids = {pid for pid, info in pt_necessity.items() if not info.get("necessary", True)}
    obj_map = {o["id"]: o for o in scene_objs if o.get("id")}
    points_coords: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            points_coords[oid] = o.exact_value
    if deferred_out is not None:
        deferred_out.setdefault("deferred_plane_steps", {})
        deferred_out.setdefault("deferred_plane_points", {})
        deferred_out["unit_diagnostics"] = unit_diag
        deferred_out["omitted_unnecessary_points"] = sorted(orphan_point_ids)

    # Preserve explicitly stated source planes (e.g. axial plane pl_Q on cones, cutting plane pl_P on spheres)
    # while leaving internal polyhedron face candidate planes (`day_*`, `mat_*`, `pl_base`) hidden until needed.
    explicit_source_plane_ids: list[str] = []
    for pl_id, pl_val in sorted(frame.planes.items()):
        if pl_id.startswith(("day_", "mat_", "pl_base")):
            continue
        if isinstance(pl_val, E.Plane3):
            if pl_id not in included_ids:
                m = re.fullmatch(r"pl_([A-Za-z0-9'′αβγΔ]+)", pl_id)
                disp_pl = f"({m.group(1)})" if m else names.get(pl_id, "(Q)")
                names.setdefault(pl_id, disp_pl)
                scene_objs.append({
                    "id": pl_id,
                    "label": f"Mặt phẳng {disp_pl}",
                    "notation": disp_pl,
                    "reference": pl_id,
                    "role": f"Mặt phẳng {disp_pl} theo giả thiết",
                    "display_label": disp_pl,
                    "type": "plane3",
                    "origin": "given",
                    "producer": None,
                    "depends": [],
                    "dependency_edges": [],
                    "display_group": ["given", "plane"],
                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                    "source": {"provenance": "GIVEN_OBJECT", "proof_node_id": None, "producing_operation_id": None},
                    "computational_depends": [],
                    "visible_prerequisites": [],
                    "render": "surface",
                    "surface_role": "CUTTING_PLANE",
                    "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                    "point": vec3_to_rational_list(pl_val.point),
                    "normal": vec3_to_rational_list(pl_val.normal),
                })
                included_ids.add(pl_id)
                obj_map[pl_id] = scene_objs[-1]
            if pl_id in obj_map and obj_map[pl_id].get("origin") == "given":
                explicit_source_plane_ids.append(pl_id)

    # Refresh given init IDs (excluding internal computational orphan points)
    given_objs = [o for o in scene_objs if o.get("origin") == "given" and o.get("id") not in orphan_point_ids]
    given_point_ids = [o["id"] for o in given_objs if o.get("type") == "point3"]
    given_seg_by_pair: dict[frozenset[str], str] = {}
    for o in given_objs:
        if o.get("type") == "segment3" and len(o.get("endpoint_ids") or ()) == 2:
            ep = o["endpoint_ids"]
            given_seg_by_pair[frozenset((str(ep[0]), str(ep[1])))] = o["id"]

    init_steps: list[dict[str, Any]] = []
    released: set[str] = set()

    def _add_step(
        *,
        ids: list[str],
        focus: list[str],
        action: str,
        roles: list[str],
        text: str,
        subtitle: str = "",
        explanation: str = "",
    ) -> None:
        fresh = [x for x in ids if x in obj_map and x not in released]
        if not fresh:
            return
        released.update(fresh)
        init_steps.append({
            "created_ids": fresh,
            "focus_ids": [x for x in (focus or fresh) if x in obj_map][:8],
            "action": action,
            "formation_roles": roles,
            "learner_text": text,
            "pedagogical_subtitle": subtitle,
            "justification_text": explanation,
        })

    # ── Branch 1: Polyhedron Progressive Solid Decomposition ─────────────────────────────────────
    if frame.polyhedron is not None and "solid_main" in obj_map:
        topo = _analyze_polyhedron_topology(frame.polyhedron, frame, points_coords, names)
        poly = frame.polyhedron
        if topo is not None and topo["kind"] == "pyramid":
            v_ids = topo["vertex_ids"]
            base_idx = topo["base_indices"]
            apex_i = topo["apex_index"]
            apex_id = v_ids[apex_i]
            apex_sym = _norm_disp(apex_id, names)
            base_vids = [v_ids[k] for k in base_idx]
            base_pts = [poly.vertices[k] for k in base_idx]
            base_sym = "".join(_norm_disp(x, names) for x in base_vids)

            base_seg_ids: list[str] = []
            for k in range(len(base_idx)):
                u_i, w_i = base_idx[k], base_idx[(k + 1) % len(base_idx)]
                u_id, w_id = v_ids[u_i], v_ids[w_i]
                pair = frozenset((u_id, w_id))
                if pair in given_seg_by_pair:
                    base_seg_ids.append(given_seg_by_pair[pair])
                else:
                    eo = _make_given_edge_obj(u_id, w_id, poly.vertices[u_i], poly.vertices[w_i], role_desc="Cạnh đáy", names=names)
                    scene_objs.append(eo)
                    included_ids.add(eo["id"])
                    obj_map[eo["id"]] = eo
                    given_seg_by_pair[pair] = eo["id"]
                    base_seg_ids.append(eo["id"])

            base_poly_id = f"base_poly_{base_sym}"
            if base_poly_id not in obj_map:
                bpo = _make_given_polygon_obj(
                    base_poly_id, base_vids, base_pts,
                    label=f"Đáy {base_sym}", notation=base_sym,
                    surface_role="BASE_REGION", formation_roles=["CONSTRUCT_BASE"],
                )
                scene_objs.append(bpo)
                included_ids.add(base_poly_id)
                obj_map[base_poly_id] = bpo

            base_title, base_sub = _format_base_given_phrase(
                topo["base_shape_vi"], base_vids, base_pts, frame.chart_metric, eff_unit, names,
                problem_text=problem_text,
            )
            _add_step(
                ids=[*base_vids, *base_seg_ids, base_poly_id],
                focus=[*base_vids, base_poly_id],
                action="INIT",
                roles=["CONSTRUCT_BASE"],
                text=base_title,
                subtitle=base_sub,
            )

            # Altitude step ONLY if exact Gram metric proves perpendicularity!
            perp_bi = topo["perp_foot_index"]
            rem_base_indices = list(base_idx)
            if perp_bi is not None:
                foot_id = v_ids[perp_bi]
                foot_sym = _norm_disp(foot_id, names)
                h_len = _edge_len_str(poly.vertices[apex_i], poly.vertices[perp_bi], frame.chart_metric, eff_unit)
                pair = frozenset((apex_id, foot_id))
                if pair in given_seg_by_pair:
                    h_seg_id = given_seg_by_pair[pair]
                else:
                    heo = _make_given_edge_obj(apex_id, foot_id, poly.vertices[apex_i], poly.vertices[perp_bi], role_desc="Đường cao", names=names)
                    scene_objs.append(heo)
                    included_ids.add(heo["id"])
                    obj_map[heo["id"]] = heo
                    given_seg_by_pair[pair] = heo["id"]
                    h_seg_id = heo["id"]
                _add_step(
                    ids=[apex_id, h_seg_id],
                    focus=[apex_id, foot_id, h_seg_id],
                    action="CREATE",
                    roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"],
                    text=f"Từ {foot_sym} dựng {apex_sym}{foot_sym} vuông góc với ({base_sym}), {apex_sym}{foot_sym} = {h_len}.",
                    subtitle=f"Đoạn {apex_sym}{foot_sym} vuông góc mặt phẳng đáy ({base_sym}), xác định đỉnh {apex_sym} và chiều cao {h_len}.",
                )
                rem_base_indices = [k for k in base_idx if k != perp_bi]

            lat_seg_ids: list[str] = []
            lat_syms: list[str] = []
            other_vert_syms: list[str] = []
            for bi in rem_base_indices:
                b_id = v_ids[bi]
                pair = frozenset((apex_id, b_id))
                if pair in given_seg_by_pair:
                    sid = given_seg_by_pair[pair]
                else:
                    leo = _make_given_edge_obj(apex_id, b_id, poly.vertices[apex_i], poly.vertices[bi], role_desc="Cạnh bên", names=names)
                    scene_objs.append(leo)
                    included_ids.add(leo["id"])
                    obj_map[leo["id"]] = leo
                    given_seg_by_pair[pair] = leo["id"]
                    sid = leo["id"]
                lat_seg_ids.append(sid)
                b_sym = _norm_disp(b_id, names)
                lat_syms.append(f"{apex_sym}{b_sym}")
                other_vert_syms.append(b_sym)

            # Flush explicit non-trivial auxiliary points (if any) BEFORE closing solid
            solid_extra_pts: list[str] = []
            seen_sd: set[str] = set()
            def _collect_sd(oid: str) -> None:
                if oid in seen_sd or oid == "solid_main" or oid in released:
                    return
                seen_sd.add(oid)
                do = obj_map.get(oid)
                if do is None or do.get("origin") != "given":
                    return
                for sub in (do.get("depends") or ()):
                    _collect_sd(str(sub))
                if oid not in lat_seg_ids and oid != apex_id:
                    solid_extra_pts.append(oid)
            for dep in (obj_map["solid_main"].get("depends") or ()):
                _collect_sd(str(dep))

            line_givens, face_plane_givens = _find_polyhedron_edge_and_face_givens(
                scene_objs, released, v_ids, poly, points_coords
            )
            solid_name = f"{apex_sym}.{base_sym}"
            v_join = ", ".join(other_vert_syms)
            close_text = (
                f"Nối {apex_sym} với {v_join} hoàn thiện {topo['kind_vi']} {solid_name}."
                if perp_bi is not None
                else f"Xác định đỉnh {apex_sym}, nối {', '.join(lat_syms)} và hoàn thiện {topo['kind_vi']} {solid_name}."
            )
            close_sub = f"Khép kín các mặt bên của {topo['kind_vi']} {solid_name} từ đỉnh {apex_sym} xuống đáy {base_sym}."
            _add_step(
                ids=[*solid_extra_pts, apex_id, *lat_seg_ids, "solid_main", *line_givens, *face_plane_givens],
                focus=[apex_id, *lat_seg_ids, "solid_main"],
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY", "CLOSE_SOLID"],
                text=close_text,
                subtitle=close_sub,
            )

        elif topo is not None and topo["kind"] == "prism":
            v_ids = topo["vertex_ids"]
            bot_idx, top_idx = topo["bottom_indices"], topo["top_indices"]
            bot_vids = [v_ids[k] for k in bot_idx]
            top_vids = [v_ids[k] for k in top_idx]
            bot_pts = [poly.vertices[k] for k in bot_idx]
            bot_sym = "".join(_norm_disp(x, names) for x in bot_vids)
            top_sym = "".join(_norm_disp(x, names) for x in top_vids)

            def _ensure_ring(indices: list[int], prefix: str) -> list[str]:
                sids: list[str] = []
                for k in range(len(indices)):
                    u_i, w_i = indices[k], indices[(k + 1) % len(indices)]
                    u_id, w_id = v_ids[u_i], v_ids[w_i]
                    pair = frozenset((u_id, w_id))
                    if pair in given_seg_by_pair:
                        sids.append(given_seg_by_pair[pair])
                    else:
                        eo = _make_given_edge_obj(u_id, w_id, poly.vertices[u_i], poly.vertices[w_i], role_desc=prefix, names=names)
                        scene_objs.append(eo)
                        included_ids.add(eo["id"])
                        obj_map[eo["id"]] = eo
                        given_seg_by_pair[pair] = eo["id"]
                        sids.append(eo["id"])
                return sids

            bot_seg_ids = _ensure_ring(bot_idx, "Cạnh đáy dưới")
            bot_poly_id = f"base_poly_{bot_sym}"
            if bot_poly_id not in obj_map:
                bpo = _make_given_polygon_obj(
                    bot_poly_id, bot_vids, bot_pts,
                    label=f"Đáy dưới {bot_sym}", notation=bot_sym,
                    surface_role="BASE_REGION", formation_roles=["CONSTRUCT_BASE"],
                )
                scene_objs.append(bpo)
                included_ids.add(bot_poly_id)
                obj_map[bot_poly_id] = bpo

            bot_title, bot_sub = _format_base_given_phrase(
                topo["base_shape_vi"], bot_vids, bot_pts, frame.chart_metric, eff_unit, names,
                problem_text=problem_text,
            )
            _add_step(
                ids=[*bot_vids, *bot_seg_ids, bot_poly_id],
                focus=[*bot_vids, bot_poly_id],
                action="INIT",
                roles=["CONSTRUCT_BASE"],
                text=bot_title,
                subtitle=bot_sub,
            )

            lat_seg_ids = []
            lat_syms = []
            lat_len0 = ""
            lat_preferred_sym = ""
            lat_preferred_len = ""
            for u_i, w_i in topo["lateral_pairs"]:
                u_id, w_id = v_ids[u_i], v_ids[w_i]
                cur_len = _edge_len_str(poly.vertices[u_i], poly.vertices[w_i], frame.chart_metric, eff_unit)
                if not lat_len0:
                    lat_len0 = cur_len
                pair = frozenset((u_id, w_id))
                if pair in given_seg_by_pair:
                    sid = given_seg_by_pair[pair]
                else:
                    leo = _make_given_edge_obj(u_id, w_id, poly.vertices[u_i], poly.vertices[w_i], role_desc="Cạnh bên", names=names)
                    scene_objs.append(leo)
                    included_ids.add(leo["id"])
                    obj_map[leo["id"]] = leo
                    given_seg_by_pair[pair] = leo["id"]
                    sid = leo["id"]
                lat_seg_ids.append(sid)
                u_disp = _norm_disp(u_id, names)
                w_disp = _norm_disp(w_id, names)
                sym_uw = f"{u_disp}{w_disp}"
                lat_syms.append(sym_uw)
                if not lat_preferred_sym and _edge_symbol_in_problem_text(problem_text, u_disp, w_disp):
                    lat_preferred_sym = _edge_symbol_in_problem_text(problem_text, u_disp, w_disp) or sym_uw
                    lat_preferred_len = cur_len

            if lat_preferred_sym and lat_preferred_sym in lat_syms:
                lat_syms = [lat_preferred_sym, *[s for s in lat_syms if s != lat_preferred_sym]]
            elif lat_preferred_sym and lat_syms:
                # Replace reversed spelling if matched in reverse
                lat_syms = [lat_preferred_sym if s[::-1] == lat_preferred_sym else s for s in lat_syms]
            chosen_lat_sym = lat_preferred_sym or (lat_syms[0] if lat_syms else "")
            chosen_lat_len = lat_preferred_len or lat_len0
            dir_note = "vuông góc với mặt đáy" if topo["is_right"] else "song song và bằng nhau"
            lat_dim_note = f", {chosen_lat_sym} = {chosen_lat_len}" if (chosen_lat_sym and chosen_lat_len) else ""
            _add_step(
                ids=[*top_vids, *lat_seg_ids],
                focus=[*top_vids, *lat_seg_ids],
                action="CREATE",
                roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"] if topo["is_right"] else ["CONSTRUCT_LATERAL_BOUNDARY"],
                text=f"Dựng các cạnh bên {', '.join(lat_syms)} ({dir_note}{lat_dim_note}).",
                subtitle=f"Từ các đỉnh đáy dựng các cạnh bên bằng {chosen_lat_len or 'nhau'} xác định các đỉnh trên {', '.join(_norm_disp(x, names) for x in top_vids)}.",
            )

            top_seg_ids = _ensure_ring(top_idx, "Cạnh đáy trên")
            top_poly_id = f"top_poly_{top_sym}"
            if top_poly_id not in obj_map:
                tpo = _make_given_polygon_obj(
                    top_poly_id, top_vids, [poly.vertices[k] for k in top_idx],
                    label=f"Đáy trên {top_sym}", notation=top_sym,
                    surface_role="SOLID_FACE", formation_roles=["CONSTRUCT_TRANSLATED_FACE"],
                )
                scene_objs.append(tpo)
                included_ids.add(top_poly_id)
                obj_map[top_poly_id] = tpo

            solid_extra_pts2: list[str] = []
            seen_sd2: set[str] = set()
            def _collect_sd2(oid: str) -> None:
                if oid in seen_sd2 or oid == "solid_main" or oid in released or oid in top_seg_ids or oid == top_poly_id:
                    return
                seen_sd2.add(oid)
                do = obj_map.get(oid)
                if do is None or do.get("origin") != "given":
                    return
                for sub in (do.get("depends") or ()):
                    _collect_sd2(str(sub))
                solid_extra_pts2.append(oid)
            for dep in (obj_map["solid_main"].get("depends") or ()):
                _collect_sd2(str(dep))

            line_givens2, face_plane_givens2 = _find_polyhedron_edge_and_face_givens(
                scene_objs, released, v_ids, poly, points_coords
            )
            _add_step(
                ids=[*top_seg_ids, top_poly_id, *solid_extra_pts2, "solid_main", *line_givens2, *face_plane_givens2],
                focus=[top_poly_id, "solid_main"],
                action="CREATE",
                roles=["CONSTRUCT_TRANSLATED_FACE", "CLOSE_SOLID"],
                text=f"Dựng đáy trên {top_sym} song song và bằng đáy dưới {bot_sym}, hoàn thiện {topo['kind_vi']} {bot_sym}.{top_sym}.",
                subtitle=f"Khép kín đáy trên {top_sym} và các mặt bên tạo thành {topo['kind_vi']} {bot_sym}.{top_sym}.",
            )

    # ── Branch 2: Curved Solid Progressive Formation (Cone / Cylinder / Sphere) ──────────────────
    elif "csolid_main" in obj_map and obj_map["csolid_main"].get("origin") == "given":
        cs = obj_map["csolid_main"]
        c_kind = str(cs.get("curved_kind") or "cone")
        c_obj = proof_graph.objects.get("csolid_main")
        c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None

        anchor_vec = c_wit.anchor if c_wit else None
        top_vec = c_wit.apex_or_top if c_wit else None
        center_id = next((pid for pid, pt in sorted(points_coords.items()) if anchor_vec is not None and pt == anchor_vec), None)
        top_id = next((pid for pid, pt in sorted(points_coords.items()) if top_vec is not None and pt == top_vec), None)
        ctr_sym = _norm_disp(center_id, names) if center_id else "O"
        top_sym = _norm_disp(top_id, names) if top_id else ("S" if c_kind == "cone" else "O′")

        r_str = format_exact_length_sq(c_wit.radius_sq, eff_unit) if c_wit else ""
        h_sq = (
            _metric_norm_sq(top_vec - anchor_vec, frame.chart_metric)
            if (anchor_vec is not None and top_vec is not None)
            else (c_wit.height_sq if c_wit and c_wit.height_sq is not None else Fraction(0))
        )
        h_str = format_exact_length_sq(h_sq, eff_unit) if h_sq > 0 else ""

        axis_normal = (
            vec3_to_rational_list(top_vec - anchor_vec)
            if (anchor_vec is not None and top_vec is not None)
            else ["0", "0", "1"]
        )
        base_circle_id = "circle_base_bottom"
        if base_circle_id not in obj_map and cs.get("anchor"):
            scene_objs.append({
                "id": base_circle_id,
                "label": f"Đường tròn đáy tâm {ctr_sym}",
                "notation": f"({ctr_sym})",
                "reference": base_circle_id,
                "role": f"Đường tròn đáy tâm {ctr_sym}",
                "display_label": f"Đường tròn đáy ({ctr_sym})",
                "type": "circle3",
                "render": "circle",
                "origin": "given",
                "producer": None,
                "depends": [center_id] if center_id else [],
                "dependency_edges": ([{"source_id": center_id, "relation": "topological"}] if center_id else []),
                "display_group": ["given", "base"],
                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                "source": {"provenance": "GIVEN_OBJECT", "proof_node_id": None, "producing_operation_id": None},
                "computational_depends": [center_id] if center_id else [],
                "visible_prerequisites": [center_id] if center_id else [],
                "center": list(cs["anchor"]),
                "normal": axis_normal,
                "radius_sq": str(cs.get("radius_sq") or "1"),
                "surface_role": "BASE_REGION",
                "formation_roles": ["CONSTRUCT_BASE"],
            })
            included_ids.add(base_circle_id)
            obj_map[base_circle_id] = scene_objs[-1]

        r_note = f", bán kính {r_str}" if r_str else ""
        _add_step(
            ids=[x for x in (center_id, base_circle_id) if x],
            focus=[x for x in (center_id, base_circle_id) if x],
            action="INIT",
            roles=["CONSTRUCT_BASE"],
            text=(
                f"Dựng đường tròn đáy dưới tâm {ctr_sym}{r_note}."
                if c_kind == "cylinder"
                else f"Dựng đường tròn đáy tâm {ctr_sym}{r_note}."
            ),
            subtitle=f"Xác định tâm đáy {ctr_sym} và vẽ đường tròn đáy làm chuẩn cho hình tròn xoay.",
        )

        # Axis & Top/Apex step
        axis_seg_id = given_seg_by_pair.get(frozenset((center_id, top_id))) if (center_id and top_id) else None
        if axis_seg_id is None and center_id and top_id and anchor_vec is not None and top_vec is not None:
            axo = _make_given_edge_obj(center_id, top_id, anchor_vec, top_vec, role_desc="Trục", names=names)
            scene_objs.append(axo)
            included_ids.add(axo["id"])
            obj_map[axo["id"]] = axo
            given_seg_by_pair[frozenset((center_id, top_id))] = axo["id"]
            axis_seg_id = axo["id"]

        top_step_ids = [x for x in (top_id, axis_seg_id) if x]
        if c_kind == "cylinder" and cs.get("apex_or_top"):
            top_circle_id = "circle_base_top"
            scene_objs.append({
                "id": top_circle_id,
                "label": f"Đường tròn đáy trên tâm {top_sym}",
                "notation": f"({top_sym})",
                "reference": top_circle_id,
                "role": f"Đường tròn đáy trên tâm {top_sym}",
                "display_label": f"Đường tròn đáy trên ({top_sym})",
                "type": "circle3",
                "render": "circle",
                "origin": "given",
                "producer": None,
                "depends": [top_id] if top_id else [],
                "dependency_edges": ([{"source_id": top_id, "relation": "topological"}] if top_id else []),
                "display_group": ["given", "base"],
                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                "source": {"provenance": "GIVEN_OBJECT", "proof_node_id": None, "producing_operation_id": None},
                "computational_depends": [top_id] if top_id else [],
                "visible_prerequisites": [top_id] if top_id else [],
                "center": list(cs["apex_or_top"]),
                "normal": axis_normal,
                "radius_sq": str(cs.get("radius_sq") or "1"),
                "surface_role": "SOLID_FACE",
                "formation_roles": ["CONSTRUCT_TRANSLATED_FACE"],
            })
            included_ids.add(top_circle_id)
            obj_map[top_circle_id] = scene_objs[-1]
            top_step_ids.append(top_circle_id)

        h_note = f", {top_sym if c_kind == 'cone' else ctr_sym}{ctr_sym if c_kind == 'cone' else top_sym} = {h_str}" if h_str else ""
        _add_step(
            ids=top_step_ids,
            focus=top_step_ids,
            action="CREATE",
            roles=["CONSTRUCT_HEIGHT"] if c_kind == "cone" else ["CONSTRUCT_HEIGHT", "CONSTRUCT_TRANSLATED_FACE"],
            text=(
                f"Dựng trục {ctr_sym}{top_sym} vuông góc đáy{h_note} và đường tròn đáy trên tâm {top_sym}."
                if c_kind == "cylinder"
                else f"Dựng {top_sym}{ctr_sym} vuông góc với mặt phẳng đáy{h_note}."
            ),
            subtitle=(
                f"Từ {ctr_sym} dựng trục vuông góc xác định đáy trên tâm {top_sym} của hình trụ."
                if c_kind == "cylinder"
                else f"Từ tâm đáy {ctr_sym} dựng trục vuông góc xác định đỉnh {top_sym} của hình nón."
            ),
        )

        # Build the complete curved solid shell BEFORE introducing representative surface points or cutting planes
        axial_extra_ids: list[str] = []
        _add_step(
            ids=["csolid_main"],
            focus=["csolid_main"],
            action="CREATE",
            roles=["CLOSE_SOLID"],
            text=(
                f"Hoàn thiện hình trụ hai đáy tâm {ctr_sym} và {top_sym}."
                if c_kind == "cylinder"
                else f"Hoàn thiện hình nón đỉnh {top_sym}, tâm đáy {ctr_sym}."
            ),
            subtitle=(
                "Dựng mặt xung quanh nối hai đáy song song để hoàn thiện hình trụ."
                if c_kind == "cylinder"
                else f"Dựng mặt xung quanh nối đỉnh {top_sym} xuống đường tròn đáy để hoàn thiện hình nón."
            ),
        )

        # Partition non-axis given points strictly by provenance:
        # 1) Representative points strictly on base/top circle NOT on any cutting plane -> introduce AFTER solid shell
        # 2) Points lying on a cutting plane `pl_cut`:
        #    - On cone parallel cutting plane intersecting generators: defer until (Q) cuts the cone!
        #    - On cylinder cutting plane parallel to axis: introduce together with that cutting plane after solid shell!
        non_base_planes: dict[str, E.Plane3] = {
            pid: frame.planes[pid]
            for pid in sorted(frame.planes)
            if not pid.startswith(("day_", "mat_", "pl_base")) and isinstance(frame.planes.get(pid), E.Plane3)
        }
        rem_curved_pts = [x for x in given_point_ids if x not in released]
        rem_curved_segs = [o["id"] for o in given_objs if o.get("type") == "segment3" and o["id"] not in released]
        pts_on_cutting: dict[str, list[str]] = {}
        pure_surface_pts: list[str] = []
        for pid in rem_curved_pts:
            pvec = points_coords.get(pid)
            incident_cuts = [pl_id for pl_id, pl_v in sorted(non_base_planes.items()) if pvec is not None and pl_v.signed_eval(pvec) == 0]
            if incident_cuts:
                pts_on_cutting.setdefault(incident_cuts[0], []).append(pid)
            else:
                pure_surface_pts.append(pid)

        # Release pure base/top circle points AFTER csolid_main with explicit circle dependency
        if pure_surface_pts or rem_curved_segs:
            top_plane_val = frame.planes.get("pl_top")
            top_circle_exists = "circle_base_top" in obj_map
            for pid in pure_surface_pts:
                po = obj_map.get(pid)
                pvec = points_coords.get(pid)
                on_top = bool(top_circle_exists and c_kind == "cylinder" and top_vec is not None and anchor_vec is not None and pvec is not None and (pvec - top_vec).dot(top_vec - anchor_vec) == 0)
                dep_c = "circle_base_top" if on_top else base_circle_id
                if po is not None and dep_c in obj_map:
                    po["depends"] = [dep_c]
                    po["visible_prerequisites"] = [dep_c]
                    po["dependency_edges"] = [{"source_id": dep_c, "relation": "construction"}]
            p_syms = ", ".join(_norm_disp(x, names) for x in pure_surface_pts)
            pt_verb = "các điểm đại diện" if len(pure_surface_pts) >= 2 else "điểm đại diện"
            _add_step(
                ids=[*pure_surface_pts, *rem_curved_segs],
                focus=[*pure_surface_pts, *rem_curved_segs],
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY"],
                text=(
                    f"Trên đường tròn đáy tâm {ctr_sym}, lấy {pt_verb} {p_syms} theo giả thiết."
                    if p_syms
                    else f"Xác định đường sinh liên hệ trên {(_SOLID_DISPLAY_NAMES.get(c_kind, 'khối tròn xoay')).lower()}."
                ),
                subtitle=(
                    f"Đánh dấu {pt_verb} thuộc đường tròn đáy làm cơ sở dựng mặt cắt và quan hệ hình học."
                    if p_syms
                    else "Đánh dấu đường sinh liên hệ trên bề mặt khối tròn xoay."
                ),
            )

        # Handle cutting planes with incident points (cone parallel cutting plane or cylinder parallel section)
        axis_dir_v = (top_vec - anchor_vec) if (anchor_vec is not None and top_vec is not None) else None
        curved_sec_planes_in_pg = {
            (n.geometry_context or {}).get("inputs", {}).get("plane") or (n.input_object_ids[1] if len(n.input_object_ids) > 1 else "")
            for n in proof_graph.nodes
            if n.producing_operation_id == "op.curved_solid_plane_section"
        }
        # Find earliest non-GOAL proof node referencing each cutting plane or point
        for pl_id in list(explicit_source_plane_ids):
            pl_val = frame.planes.get(pl_id)
            if not isinstance(pl_val, E.Plane3):
                continue
            # Check if axial plane on cone already handled below
            if c_kind == "cone" and anchor_vec is not None and top_vec is not None and pl_val.signed_eval(anchor_vec) == 0 and pl_val.signed_eval(top_vec) == 0:
                continue

            pl_sym = _norm_disp(pl_id, names)
            inc_pts = [x for x in pts_on_cutting.get(pl_id, ()) if x not in released]
            is_par_base = False
            if axis_dir_v is not None:
                with M.using(frame.chart_metric):
                    is_par_base = M.plane_covector(axis_dir_v).cross(pl_val.normal).is_zero()
            is_par_axis = bool(axis_dir_v is not None and pl_val.normal.dot(axis_dir_v) == 0)

            if c_kind == "cone" and is_par_base and inc_pts and pl_id in curved_sec_planes_in_pg:
                # Verify if each incident point lies on a cone generator apex -> base_pt
                gen_descs: list[dict[str, Any]] = []
                for p_id in inc_pts:
                    pvec = points_coords.get(p_id)
                    gen_label = ""
                    ratio_lbl = ""
                    if pvec is not None and top_vec is not None:
                        for b_id in pure_surface_pts:
                            bvec = points_coords.get(b_id)
                            if bvec is None or bvec == top_vec:
                                continue
                            v_sb = bvec - top_vec
                            v_sp = pvec - top_vec
                            if v_sp.cross(v_sb).is_zero():
                                num = v_sp.dot(v_sb)
                                den = v_sb.dot(v_sb)
                                if den > 0 and 0 < num < den:
                                    r_frac = Fraction(num, den)
                                    gen_label = f"{top_sym}{_norm_disp(b_id, names)}"
                                    ratio_lbl = "trung điểm" if r_frac == Fraction(1, 2) else f"tỉ số {r_frac}"
                                    break
                    gen_descs.append({"id": p_id, "symbol": _norm_disp(p_id, names), "generator_label": gen_label, "ratio_label": ratio_lbl})

                pl_text = f"Dựng mặt phẳng {pl_sym} song song với mặt phẳng đáy của hình nón."
                pl_sub = f"Mặt phẳng {pl_sym} vuông góc với trục {top_sym}{ctr_sym} và cắt hình nón theo thiết diện song song đáy."
                # Check if any non-GOAL node earlier than op.curved_solid_plane_section uses pl_id or inc_pts
                first_sec_pos = next((idx for idx, nd in enumerate(proof_graph.nodes) if nd.producing_operation_id == "op.curved_solid_plane_section"), len(proof_graph.nodes))
                used_earlier = False
                inc_set = set(inc_pts) | {pl_id}
                for nd in proof_graph.nodes[:first_sec_pos]:
                    if nd.node_type in ("CONSTRUCTION", "DERIVED_RELATION") and (set(nd.input_object_ids) & inc_set):
                        used_earlier = True
                        break
                if deferred_out is not None and not used_earlier:
                    for pid_x in inc_pts:
                        po = obj_map.get(pid_x)
                        if po is not None:
                            po["depends"] = ["csolid_main", pl_id]
                            po["visible_prerequisites"] = ["csolid_main", pl_id]
                            po["dependency_edges"] = [
                                {"source_id": "csolid_main", "relation": "construction"},
                                {"source_id": pl_id, "relation": "construction"},
                            ]
                    deferred_out["deferred_plane_steps"][pl_id] = {
                        "created_ids": [pl_id],
                        "focus_ids": [pl_id],
                        "action": "CREATE",
                        "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                        "learner_text": pl_text,
                        "pedagogical_subtitle": pl_sub,
                        "justification_text": "",
                    }
                    deferred_out["deferred_plane_points"][pl_id] = gen_descs
                    released.add(pl_id)
                    released.update(inc_pts)
                    explicit_source_plane_ids.remove(pl_id)
                    continue
                else:
                    _add_step(
                        ids=[pl_id],
                        focus=[pl_id],
                        action="CREATE",
                        roles=["CONSTRUCT_CUTTING_OBJECT"],
                        text=pl_text,
                        subtitle=pl_sub,
                    )
                    explicit_source_plane_ids.remove(pl_id)
                    for pid_x in inc_pts:
                        po = obj_map.get(pid_x)
                        if po is not None:
                            po["depends"] = ["csolid_main", pl_id]
                            po["visible_prerequisites"] = ["csolid_main", pl_id]
                            po["dependency_edges"] = [
                                {"source_id": "csolid_main", "relation": "construction"},
                                {"source_id": pl_id, "relation": "construction"},
                            ]
                    if deferred_out is not None:
                        deferred_out["deferred_plane_points"][pl_id] = gen_descs
                        released.update(inc_pts)
                        continue
            elif is_par_axis and inc_pts and c_kind == "cylinder":
                # Cylinder parallel-to-axis cutting plane: release plane + bottom/top circle intersection points AFTER csolid_main
                bot_pts_pl: list[str] = []
                top_pts_pl: list[str] = []
                for p_id in inc_pts:
                    po = obj_map.get(p_id)
                    pvec = points_coords.get(p_id)
                    on_top = bool(top_vec is not None and anchor_vec is not None and pvec is not None and (pvec - top_vec).dot(top_vec - anchor_vec) == 0)
                    dep_c = "circle_base_top" if (on_top and "circle_base_top" in obj_map) else base_circle_id
                    if on_top:
                        top_pts_pl.append(p_id)
                    else:
                        bot_pts_pl.append(p_id)
                    if po is not None and dep_c in obj_map:
                        po["depends"] = [dep_c]
                        po["visible_prerequisites"] = [dep_c]
                        po["dependency_edges"] = [{"source_id": dep_c, "relation": "construction"}]
                loc_parts: list[str] = []
                if bot_pts_pl:
                    loc_parts.append(f"{', '.join(_norm_disp(x, names) for x in bot_pts_pl)} trên đường tròn đáy tâm {ctr_sym}")
                if top_pts_pl:
                    loc_parts.append(f"{', '.join(_norm_disp(x, names) for x in top_pts_pl)} trên đường tròn đáy tâm {top_sym}")
                loc_clause = " và ".join(loc_parts)
                _add_step(
                    ids=[pl_id, *inc_pts],
                    focus=[pl_id, *inc_pts],
                    action="CREATE",
                    roles=["CONSTRUCT_CUTTING_OBJECT"],
                    text=f"Dựng mặt phẳng cắt {pl_sym} song song với trục {ctr_sym}{top_sym}, xác định {loc_clause}.",
                    subtitle=f"Mặt phẳng {pl_sym} song song với trục {ctr_sym}{top_sym} cắt hai đường tròn đáy tại {loc_clause}.",
                )
                explicit_source_plane_ids.remove(pl_id)
                continue

        if c_kind == "cone" and anchor_vec is not None and top_vec is not None and c_wit is not None:
            for pl_id in list(explicit_source_plane_ids):
                pl_val = frame.planes.get(pl_id)
                if not isinstance(pl_val, E.Plane3):
                    continue
                if pl_val.signed_eval(anchor_vec) == 0 and pl_val.signed_eval(top_vec) == 0:
                    ax_v = top_vec - anchor_vec
                    with M.using(frame.chart_metric):
                        base_cov = M.plane_covector(ax_v)
                    d_line = pl_val.normal.cross(base_cov)
                    d_nsq = _metric_norm_sq(d_line, frame.chart_metric)
                    k_sq = (c_wit.radius_sq / d_nsq) if d_nsq > 0 else Fraction(-1)
                    k_rat = _exact_frac_sqrt(k_sq)
                    if k_rat is not None and k_rat > 0:
                        p_a = anchor_vec + d_line.scale(k_rat)
                        p_b = anchor_vec - d_line.scale(k_rat)
                        used_syms = set(names.values()) | {k for k in points_coords if len(k) == 1}
                        cand_letters = [ch for ch in "ABCDEFGHMNKPQ" if ch not in used_syms]
                        a_sym = cand_letters[0] if len(cand_letters) >= 2 else "A₁"
                        b_sym = cand_letters[1] if len(cand_letters) >= 2 else "B₁"
                        a_id = f"axial_pt_{a_sym}"
                        b_id = f"axial_pt_{b_sym}"
                        names[a_id] = a_sym
                        names[b_id] = b_sym
                        for pid_x, pvec_x, psym_x in ((a_id, p_a, a_sym), (b_id, p_b, b_sym)):
                            scene_objs.append({
                                "id": pid_x,
                                "label": f"Điểm {psym_x}",
                                "notation": psym_x,
                                "reference": pid_x,
                                "role": f"Giao điểm {psym_x} của mặt phẳng qua trục với đường tròn đáy",
                                "display_label": psym_x,
                                "type": "point3",
                                "render": "point_marker",
                                "origin": "derived",
                                "authoritative": False,
                                "producer": "cone_axial_section_witness",
                                "depends": [pl_id, base_circle_id],
                                "dependency_edges": [
                                    {"source_id": pl_id, "relation": "construction"},
                                    {"source_id": base_circle_id, "relation": "construction"},
                                ],
                                "display_group": ["construction", "axial_section_witness"],
                                "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "source": {"provenance": "PRESENTATION_AXIAL_WITNESS", "proof_node_id": None, "producing_operation_id": "cone_axial_section_witness"},
                                "xyz": vec3_to_rational_list(pvec_x),
                            })
                            included_ids.add(pid_x)
                            obj_map[pid_x] = scene_objs[-1]
                        seg_specs_ax = [
                            (f"axial_seg_{a_id}_{b_id}", f"{a_sym}{b_sym}", a_id, b_id, p_a, p_b, f"Đường kính đáy {a_sym}{b_sym}"),
                            (f"axial_seg_apex_{a_id}", f"{top_sym}{a_sym}", top_id or center_id, a_id, top_vec, p_a, f"Đường sinh {top_sym}{a_sym}"),
                            (f"axial_seg_apex_{b_id}", f"{top_sym}{b_sym}", top_id or center_id, b_id, top_vec, p_b, f"Đường sinh {top_sym}{b_sym}"),
                        ]
                        ax_seg_ids: list[str] = []
                        for sid_x, snot, ua, ub, va, vb, srole in seg_specs_ax:
                            pa_l, pb_l = vec3_to_rational_list(va), vec3_to_rational_list(vb)
                            names[sid_x] = snot
                            scene_objs.append({
                                "id": sid_x,
                                "label": srole,
                                "notation": snot,
                                "reference": sid_x,
                                "role": srole,
                                "display_label": snot,
                                "type": "segment3",
                                "render": "segment",
                                "origin": "derived",
                                "authoritative": False,
                                "producer": "cone_axial_section_witness",
                                "depends": [x for x in (ua, ub) if x],
                                "endpoint_ids": [x for x in (ua, ub) if x],
                                "dependency_edges": [{"source_id": x, "relation": "construction"} for x in (ua, ub) if x],
                                "display_group": ["construction", "axial_section_witness"],
                                "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "source": {"provenance": "PRESENTATION_AXIAL_WITNESS", "proof_node_id": None, "producing_operation_id": "cone_axial_section_witness"},
                                "point_a": pa_l,
                                "point_b": pb_l,
                                "endpoints": [pa_l, pb_l],
                            })
                            included_ids.add(sid_x)
                            obj_map[sid_x] = scene_objs[-1]
                            ax_seg_ids.append(sid_x)
                        tri_id = f"axial_poly_{top_sym}{a_sym}{b_sym}"
                        tri_not = f"{top_sym}{a_sym}{b_sym}"
                        names[tri_id] = tri_not
                        tri_vids = [x for x in (top_id, a_id, b_id) if x]
                        scene_objs.append({
                            "id": tri_id,
                            "label": f"Thiết diện tam giác cân {tri_not}",
                            "notation": tri_not,
                            "reference": tri_id,
                            "role": f"Tam giác thiết diện qua trục {tri_not}",
                            "display_label": tri_not,
                            "type": "polygon3",
                            "render": "polygon",
                            "origin": "derived",
                            "authoritative": False,
                            "producer": "cone_axial_section_witness",
                            "depends": [pl_id, "csolid_main", *tri_vids],
                            "dependency_edges": [{"source_id": x, "relation": "construction"} for x in (pl_id, "csolid_main", *tri_vids)],
                            "display_group": ["construction", "axial_section_witness"],
                            "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                            "surface_role": "SECTION_REGION",
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {"provenance": "PRESENTATION_AXIAL_WITNESS", "proof_node_id": None, "producing_operation_id": "cone_axial_section_witness"},
                            "vertices": [vec3_to_rational_list(top_vec), vec3_to_rational_list(p_a), vec3_to_rational_list(p_b)],
                            "polygon": [vec3_to_rational_list(top_vec), vec3_to_rational_list(p_a), vec3_to_rational_list(p_b)],
                            "vertex_ids": tri_vids,
                            "closed": True,
                            "fill_visible": True,
                            "occludes_edges": False,
                        })
                        included_ids.add(tri_id)
                        obj_map[tri_id] = scene_objs[-1]
                        pl_sym = _norm_disp(pl_id, names)
                        _add_step(
                            ids=[pl_id, a_id, b_id, *ax_seg_ids, tri_id],
                            focus=[pl_id, tri_id, *ax_seg_ids],
                            action="CREATE",
                            roles=["CONSTRUCT_CUTTING_OBJECT"],
                            text=f"Chọn mặt phẳng đại diện {pl_sym} qua trục {top_sym}{ctr_sym}, cắt hình nón theo tam giác cân {tri_not}.",
                            subtitle=f"Có vô số mặt phẳng qua trục {top_sym}{ctr_sym}; chọn một mặt phẳng đại diện {pl_sym} để minh họa thiết diện tam giác cân {tri_not}.",
                            explanation=f"Vì có vô số mặt phẳng chứa trục {top_sym}{ctr_sym}, phép dựng chọn một mặt phẳng đại diện {pl_sym}. Mọi mặt phẳng như vậy đều cắt đáy theo đường kính {a_sym}{b_sym} và cắt mặt xung quanh theo hai đường sinh {top_sym}{a_sym} = {top_sym}{b_sym}, tạo tam giác cân tại {top_sym}.",
                        )
                        explicit_source_plane_ids.remove(pl_id)
                        axial_extra_ids.append(pl_id)

    elif "sph_main" in obj_map and obj_map["sph_main"].get("origin") == "given":
        sph_centers = [x for x in given_point_ids if x in obj_map]
        c_syms = ", ".join(_norm_disp(x, names) for x in sph_centers) or "O"
        sph_pg = proof_graph.objects.get("sph_main")
        sph_wit = sph_pg.exact_value if (sph_pg and isinstance(sph_pg.exact_value, SphereWitness)) else None
        r_str = format_exact_length_sq(sph_wit.radius_sq, eff_unit) if sph_wit else ""
        r_clause = f", bán kính R = {r_str}" if r_str else ""
        sph_extra = [
            str(d) for d in (obj_map["sph_main"].get("depends") or ())
            if str(d) != "sph_main" and str(d) in obj_map and str(d) not in released and str(d) not in sph_centers
        ]
        sph_ref_ids: list[str] = []
        if sph_wit is not None and not (sph_wit.rim_point - sph_wit.center).is_zero():
            c_ref_id = sph_centers[0] if sph_centers else None
            c_xyz = obj_map[c_ref_id]["xyz"] if c_ref_id and "xyz" in obj_map[c_ref_id] else vec3_to_rational_list(sph_wit.center)
            rim_xyz = vec3_to_rational_list(sph_wit.rim_point)
            ref_pt_id = "sph_main__ref_pt"
            ref_seg_id = "sph_main__radius"
            if ref_pt_id not in included_ids and ref_seg_id not in included_ids:
                scene_objs.append({
                    "id": ref_pt_id,
                    "label": "Điểm trên mặt cầu",
                    "notation": "",
                    "reference": ref_pt_id,
                    "role": "Điểm mẫu xác định bán kính mặt cầu",
                    "display_label": "",
                    "type": "point3",
                    "render": "point_marker",
                    "origin": "derived",
                    "authoritative": False,
                    "producer": "sphere_foundation_ref",
                    "depends": [c_ref_id] if c_ref_id else [],
                    "dependency_edges": ([{"source_id": c_ref_id, "relation": "construction"}] if c_ref_id else []),
                    "display_group": ["construction", "sphere_foundation_ref"],
                    "formation_roles": ["CONSTRUCT_BASE"],
                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                    "source": {"provenance": "PRESENTATION_SPHERE_FOUNDATION", "proof_node_id": None, "producing_operation_id": "sphere_foundation_ref"},
                    "xyz": rim_xyz,
                })
                included_ids.add(ref_pt_id)
                obj_map[ref_pt_id] = scene_objs[-1]
                ep_rad = [c_ref_id, ref_pt_id] if c_ref_id else [ref_pt_id]
                scene_objs.append({
                    "id": ref_seg_id,
                    "label": f"Bán kính {r_str or 'R'}",
                    "notation": r_str or "R",
                    "reference": ref_seg_id,
                    "role": "Bán kính mặt cầu theo giả thiết",
                    "display_label": r_str or "R",
                    "type": "segment3",
                    "render": "segment",
                    "origin": "derived",
                    "authoritative": False,
                    "producer": "sphere_foundation_ref",
                    "depends": ep_rad,
                    **({"endpoint_ids": ep_rad} if len(ep_rad) == 2 else {}),
                    "dependency_edges": [{"source_id": x, "relation": "construction"} for x in ep_rad],
                    "display_group": ["construction", "sphere_foundation_ref"],
                    "formation_roles": ["CONSTRUCT_BASE"],
                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                    "source": {"provenance": "PRESENTATION_SPHERE_FOUNDATION", "proof_node_id": None, "producing_operation_id": "sphere_foundation_ref"},
                    "point_a": c_xyz,
                    "point_b": rim_xyz,
                    "endpoints": [c_xyz, rim_xyz],
                })
                included_ids.add(ref_seg_id)
                obj_map[ref_seg_id] = scene_objs[-1]
                sph_ref_ids = [ref_pt_id, ref_seg_id]
        # Mandatory sample-style sphere construction in ONE educational step (Workstream B2)
        _add_step(
            ids=[*sph_centers, *sph_ref_ids, *sph_extra, "sph_main"],
            focus=["sph_main", *sph_centers, *sph_ref_ids],
            action="INIT",
            roles=["CONSTRUCT_BASE", "CLOSE_SOLID"],
            text=f"Dựng mặt cầu (S) tâm {c_syms}{r_clause}.",
            subtitle=f"Xác định mặt cầu tâm {c_syms}{r_clause} từ tâm và bán kính giả thiết.",
        )

    # Reveal any remaining GIVEN objects (explicit source planes like (P)/(Q), non-edge lines, segments)
    for pl_id in explicit_source_plane_ids:
        if pl_id in released:
            continue
        pl_sym = _norm_disp(pl_id, names)
        has_cone = "csolid_main" in obj_map and obj_map["csolid_main"].get("curved_kind") == "cone"
        _add_step(
            ids=[pl_id],
            focus=[pl_id],
            action="CREATE",
            roles=["CONSTRUCT_CUTTING_OBJECT"],
            text=(
                f"Chọn mặt phẳng đại diện {pl_sym} qua trục của hình nón."
                if has_cone
                else f"Dựng mặt phẳng cắt {pl_sym} theo giả thiết."
            ),
            subtitle=(
                f"Vì có vô số mặt phẳng qua trục, chọn một mặt phẳng đại diện {pl_sym} để quan sát."
                if has_cone
                else f"Đưa mặt phẳng {pl_sym} vào không gian hình học để xét giao với đối tượng đã dựng."
            ),
        )

    leftover_given = [
        oid for oid in [o["id"] for o in scene_objs if o.get("origin") == "given"]
        if oid not in released and oid not in orphan_point_ids
    ]
    if leftover_given:
        left_planes = [oid for oid in leftover_given if obj_map[oid].get("type") == "plane3"]
        other_left = [oid for oid in leftover_given if oid not in left_planes]
        if other_left:
            act0 = "INIT" if not init_steps else "CREATE"
            pt_lbls = ", ".join(_norm_disp(x, names) for x in other_left[:6] if obj_map[x].get("type") == "point3")
            _add_step(
                ids=other_left,
                focus=other_left,
                action=act0,
                roles=["CONSTRUCT_BASE"] if not init_steps else ["CONSTRUCT_LATERAL_BOUNDARY"],
                text=(
                    f"Xác định các đối tượng hình học ban đầu ({pt_lbls}) theo giả thiết."
                    if pt_lbls
                    else "Xác định các đoạn và yếu tố hình học bổ sung từ giả thiết."
                ),
                subtitle="Đưa các yếu tố còn lại từ giả thiết đề bài vào mô hình dựng.",
            )
        for pl_id in left_planes:
            pl_sym = _norm_disp(pl_id, names)
            act_p = "INIT" if not init_steps else "CREATE"
            is_poly_face = str(pl_id).startswith(("mat_", "day_"))
            _add_step(
                ids=[pl_id],
                focus=[pl_id],
                action=act_p,
                roles=["CONSTRUCT_LATERAL_BOUNDARY"] if is_poly_face else ["CONSTRUCT_CUTTING_OBJECT"],
                text=(
                    f"Xét mặt phẳng {pl_sym} của khối đa diện."
                    if is_poly_face
                    else f"Dựng mặt phẳng cắt {pl_sym} theo giả thiết."
                ),
                subtitle=(
                    f"Sử dụng mặt phẳng {pl_sym} chứa mặt bên của khối cho bước dựng tiếp theo."
                    if is_poly_face
                    else f"Đưa mặt phẳng cắt {pl_sym} vào không gian để xác định giao tuyến."
                ),
            )

    if init_steps and init_steps[0]["action"] != "INIT":
        init_steps[0]["action"] = "INIT"
    return init_steps


def describe_curved_or_solid_goal_observation(
    goal_kind: str,
    proof_graph: ConstructionProofGraph,
    frame: InitialGeometryFrame,
    names: dict[str, str],
) -> str | None:
    """Produce specific, answer-free Vietnamese OBSERVATION text for GOAL nodes using actual scene geometry."""
    disp = lambda oid: _norm_disp(oid, names)
    cs_obj = proof_graph.objects.get("csolid_main")
    solid_obj = proof_graph.objects.get("solid_main")

    circ_ids = [oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "circle3"]
    circ_sym = disp(circ_ids[0]) if circ_ids else "đường tròn giao tuyến"
    cut_pls = [disp(pid) for pid in sorted(frame.planes) if not pid.startswith(("day_", "mat_", "pl_base"))]

    def _find_pt_by_vec(target_v: E.Vec3 | None) -> str | None:
        if target_v is None:
            return None
        tk = _coord_key(target_v)
        for oid, o in sorted(proof_graph.objects.items()):
            if o.object_kind == "point3" and o.exact_value is not None and _coord_key(o.exact_value) == tk:
                return oid
        for pid, pv in sorted(frame.points.items()):
            if _coord_key(pv) == tk:
                return pid
        return None

    if goal_kind.startswith(("circumscribed_sphere_", "inscribed_sphere_", "sphere_plane_", "curved_circumscribed_sphere_")):
        # Match actual sphere center coordinate against exact `point3` objects (Workstream G2 #3)
        sph_target = next(
            (
                o for oid, o in sorted(proof_graph.objects.items())
                if o.object_kind == "sphere3" and isinstance(o.exact_value, SphereWitness)
            ),
            None,
        )
        ctr_id: str | None = _find_pt_by_vec(sph_target.exact_value.center) if sph_target is not None else None
        if ctr_id is None:
            ctr_id = next((oid for oid in sorted(proof_graph.objects) if oid in ("I_sph", "ctr", "O") or oid.startswith(("I_", "ctr"))), None)
        ctr_s = disp(ctr_id) if ctr_id else "O"
        raw_pl_ref = cut_pls[0] if cut_pls else ""
        pl_phrase = (f"mặt phẳng {raw_pl_ref}" if (raw_pl_ref and not raw_pl_ref.lower().startswith("mặt phẳng")) else raw_pl_ref) or "mặt phẳng cắt"
        sph_oid = next((oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "sphere3"), "sph_main")
        sph_s = disp(sph_oid) if sph_oid in proof_graph.objects else "(S)"
        if goal_kind.startswith("sphere_plane_"):
            h_circ_id = next(
                (
                    oid for oid, o in sorted(proof_graph.objects.items())
                    if o.object_kind == "point3" and oid != ctr_id and (oid.startswith("H_") or oid.startswith("I_"))
                ),
                None,
            )
            h_circ_s = disp(h_circ_id) if h_circ_id else ""
            circ_ctr_clause = f" tâm {h_circ_s}" if h_circ_s else ""
            return f"Đường tròn giao tuyến {circ_sym}{circ_ctr_clause} trên {pl_phrase} là thiết diện cắt mặt cầu {sph_s} tâm {ctr_s}."
        if goal_kind.startswith("inscribed_sphere_"):
            return f"Mặt cầu nội tiếp {sph_s} có tâm {ctr_s} tiếp xúc bên trong với mọi mặt của khối đa diện."
        if goal_kind.startswith("curved_circumscribed_sphere_") and cs_obj is not None and isinstance(cs_obj.exact_value, CurvedSolidWitness):
            ck_w = cs_obj.exact_value
            apex_id = _find_pt_by_vec(ck_w.apex_or_top)
            apex_s = disp(apex_id) if apex_id else "S"
            return f"Mặt cầu ngoại tiếp {sph_s} có tâm {ctr_s} trên trục và bán kính {ctr_s}{apex_s} đi qua đỉnh {apex_s} và đường tròn đáy của hình nón."
        rim_pid = None
        if sph_target is not None:
            r_vec = sph_target.exact_value.rim_point
            rim_pid = next((pid for pid, pv in sorted(frame.points.items()) if _coord_key(pv) == _coord_key(r_vec) and pid != ctr_id), None)
            if rim_pid is None and frame.points:
                rim_pid = next((pid for pid in sorted(frame.points) if pid != ctr_id), None)
        rad_s = f"{ctr_s}{disp(rim_pid)}" if rim_pid else (names.get(f"seg_circ_radius_{sph_oid}") or f"{ctr_s}R")
        return f"Mặt cầu ngoại tiếp {sph_s} có tâm {ctr_s}, bán kính R = {rad_s} đi qua mọi đỉnh của khối đa diện."

    if cs_obj is not None and isinstance(cs_obj.exact_value, CurvedSolidWitness):
        ck = cs_obj.exact_value.kind
        kind_vi = _SOLID_DISPLAY_NAMES.get(ck, "khối tròn xoay").lower()
        ctr_match = _find_pt_by_vec(cs_obj.exact_value.anchor)
        top_match = _find_pt_by_vec(cs_obj.exact_value.apex_or_top)
        ctr = disp(ctr_match) if ctr_match else "O"
        top = disp(top_match) if top_match else ("S" if ck == "cone" else "O′")

        if goal_kind == "curved_solid_volume":
            pl_note = f" và thiết diện qua trục trên {cut_pls[0]}" if cut_pls else ""
            if ck == "cone":
                return f"Xác định đường tròn đáy tâm {ctr}, đường cao {top}{ctr} của hình nón{pl_note}."
            if ck == "cylinder":
                return f"Xác định hai đáy tâm {ctr}, {top} và chiều cao {ctr}{top} của hình trụ{pl_note}."
        if goal_kind == "curved_solid_lateral_area":
            return f"Xác định bán kính đáy và đường sinh trên {kind_vi} tâm {ctr}, {top}."
        if goal_kind == "curved_solid_surface_area":
            return f"Xác định mặt xung quanh và các mặt đáy của {kind_vi} tâm {ctr}, {top}."
        if goal_kind in ("curved_section_radius", "curved_section_area", "construct_curved_section"):
            pl_ref = f" mặt phẳng {cut_pls[0]}" if cut_pls else ""
            csec_obj = next((o for o in proof_graph.objects.values() if o.object_kind == "curved_section3"), None)
            if csec_obj and getattr(csec_obj.exact_value, "section_type", "") == "CIRCLE_PERP_AXIS":
                return f"Đường tròn thiết diện song song đáy do{pl_ref} cắt {kind_vi} tâm {ctr} là hình cần khảo sát."
            return f"Thiết diện tạo bởi{pl_ref} cắt {kind_vi} tâm {ctr} là hình cần khảo sát."

    if goal_kind == "solid_volume" and solid_obj is not None and isinstance(solid_obj.exact_value, S.Polyhedron):
        pts_c = {oid: o.exact_value for oid, o in proof_graph.objects.items() if o.object_kind == "point3"}
        topo = _analyze_polyhedron_topology(solid_obj.exact_value, frame, pts_c, names)
        if topo and topo["kind"] == "pyramid":
            b_sym = "".join(disp(topo["vertex_ids"][k]) for k in topo["base_indices"])
            a_sym = disp(topo["vertex_ids"][topo["apex_index"]])
            return f"Khối {topo['kind_vi']} {a_sym}.{b_sym} có đáy {b_sym} và đường cao hạ từ đỉnh {a_sym} xác định thể tích."
        if topo and topo["kind"] == "prism":
            b_sym = "".join(disp(topo["vertex_ids"][k]) for k in topo["bottom_indices"])
            return f"Khối {topo['kind_vi']} có mặt đáy {b_sym} và chiều cao bằng khoảng cách hai đáy."

    return None


def detect_perp_face_altitude_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    plane_id: str,
    foot_id: str,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Detect general Gram-verified 3-perpendiculars face-altitude decomposition for `op.project_point_to_plane`.

    Checks whether `foot_id` lies strictly on a target-plane edge `A-B` and another target-plane vertex `C`
    satisfies `BC ⊥ (point_id, A)` and `BC ⊥ (point_id, B)` (equivalently `BC ⊥ aux_plane(point_id, A, B)`).
    Works cleanly across arbitrary vertex renames, edge orders, and non-orthogonal Gram charts.
    """
    poly = frame.polyhedron
    pl_obj = proof_graph.objects.get(plane_id)
    pt_vec = frame.points.get(point_id)
    foot_obj = proof_graph.objects.get(foot_id)
    if poly is None or pl_obj is None or not isinstance(pl_obj.exact_value, E.Plane3) or pt_vec is None or foot_obj is None:
        return None
    if not isinstance(foot_obj.exact_value, E.Vec3):
        return None
    f_vec = foot_obj.exact_value

    coord_to_pid = {_coord_key(v): k for k, v in sorted(frame.points.items())}
    pl_val = pl_obj.exact_value
    pl_vids = [k for k, v in sorted(frame.points.items()) if pl_val.signed_eval(v) == 0]
    if len(pl_vids) < 3:
        return None

    # Gather pairs (A, B) in `pl_vids` such that foot_id lies strictly on line(A, B) and differs from A, B
    for i, a_id in enumerate(pl_vids):
        if a_id == point_id:
            continue
        va = frame.points[a_id]
        for b_id in pl_vids[i + 1 :]:
            if b_id == point_id:
                continue
            vb = frame.points[b_id]
            d_ab = vb - va
            if d_ab.is_zero() or f_vec == va or f_vec == vb:
                continue
            if not (f_vec - va).cross(d_ab).is_zero():
                continue
            # Also check f_vec lies between va and vb on segment AB
            dot_span = (f_vec - va).dot(d_ab)
            if not (0 <= dot_span <= d_ab.dot(d_ab)):
                continue
            # Ensure point_id, a_id, b_id are non-collinear (forming a well-defined auxiliary plane)
            if (va - pt_vec).cross(vb - pt_vec).is_zero():
                continue

            # Look for a third vertex C in pl_vids forming an orthogonal edge C-B or C-A to plane(point_id, A, B)
            v_pa = va - pt_vec
            v_pb = vb - pt_vec
            v_pf = f_vec - pt_vec
            for c_id in pl_vids:
                if c_id in (point_id, a_id, b_id):
                    continue
                vc = frame.points[c_id]
                for anchor_in_ab, other_in_ab in ((b_id, a_id), (a_id, b_id)):
                    v_anc = frame.points[anchor_in_ab]
                    v_oth = frame.points[other_in_ab]
                    e_perp_vec = vc - v_anc
                    if e_perp_vec.is_zero():
                        continue
                    # Orthogonal to both `pt_vec -> v_anc` and `pt_vec -> v_oth` => orthogonal to plane(point_id, a_id, b_id)
                    if (
                        _metric_dot(e_perp_vec, v_anc - pt_vec, frame.chart_metric) == 0
                        and _metric_dot(e_perp_vec, v_oth - pt_vec, frame.chart_metric) == 0
                        and _metric_dot(e_perp_vec, d_ab, frame.chart_metric) == 0
                        and _metric_dot(v_pf, d_ab, frame.chart_metric) == 0
                    ):
                        # Order auxiliary plane vertices starting from non-base apex/height vertex if possible
                        aux_vids = [anchor_in_ab, other_in_ab, point_id]
                        # Check which base vertex is foot of vertical height (`point_id`, `other_in_ab`, `anchor_in_ab`)
                        p_s = _norm_disp(point_id, names)
                        anc_s = _norm_disp(anchor_in_ab, names)
                        oth_s = _norm_disp(other_in_ab, names)
                        c_s = _norm_disp(c_id, names)
                        f_s = _norm_disp(foot_id, names)
                        pl_s = _norm_disp(plane_id, names)
                        # Prefer putting apex first if it's higher z than both
                        z_p, z_o, z_a = pt_vec.z, v_oth.z, v_anc.z
                        if z_o >= z_p and z_o >= z_a:
                            aux_lbl = f"({oth_s}{p_s}{anc_s})"
                            perp_pair1 = f"{p_s}{anc_s}"
                            perp_pair2 = f"{oth_s}{p_s}"
                        elif z_a >= z_p and z_a >= z_o:
                            aux_lbl = f"({anc_s}{p_s}{oth_s})"
                            perp_pair1 = f"{p_s}{oth_s}"
                            perp_pair2 = f"{anc_s}{p_s}"
                        else:
                            aux_lbl = f"({p_s}{anc_s}{oth_s})"
                            perp_pair1 = f"{p_s}{anc_s}"
                            perp_pair2 = f"{p_s}{oth_s}"
                        # Check which of p_s->anc_s or p_s->oth_s matches base edge & vertical height nicely
                        edge_ab_s = f"{oth_s}{anc_s}" if z_o >= z_a else f"{anc_s}{oth_s}"
                        orth_edge_s = f"{anc_s}{c_s}"
                        # Find existing polyhedron face plane object if present in proof_graph
                        target_aux_ids = [
                            oid for oid, o in sorted(proof_graph.objects.items())
                            if o.object_kind == "plane3" and isinstance(o.exact_value, E.Plane3)
                            and o.exact_value.signed_eval(pt_vec) == 0
                            and o.exact_value.signed_eval(va) == 0
                            and o.exact_value.signed_eval(vb) == 0
                        ]
                        return {
                            "aux_plane_label": aux_lbl,
                            "aux_plane_ids": target_aux_ids,
                            "orth_edge_sym": orth_edge_s,
                            "leg1_sym": perp_pair1,
                            "leg2_sym": perp_pair2,
                            "hyp_edge_sym": edge_ab_s,
                            "foot_sym": f_s,
                            "point_sym": p_s,
                            "target_plane_sym": pl_s,
                            "highlight_vertex_ids": [point_id, anchor_in_ab, other_in_ab, c_id],
                            "step1_text": f"Xác định mặt phẳng phụ {aux_lbl}: vì {orth_edge_s} ⊥ {perp_pair1} và {orth_edge_s} ⊥ {perp_pair2} nên {orth_edge_s} ⊥ {aux_lbl}.",
                            "step1_sub": f"Chứng minh {orth_edge_s} vuông góc với hai đường cắt nhau nằm trong mặt phẳng phụ {aux_lbl}.",
                            "step1_just": f"Theo giả thiết có {orth_edge_s} ⊥ {perp_pair1} và {orth_edge_s} ⊥ {perp_pair2}, mà {perp_pair1} cắt {perp_pair2} trong {aux_lbl}, suy ra {orth_edge_s} ⊥ {aux_lbl}.",
                            "step2_text": f"Trong {aux_lbl}, kẻ {p_s}{f_s} ⊥ {edge_ab_s} tại {f_s}; vì {p_s}{f_s} ⊂ {aux_lbl} nên {p_s}{f_s} ⊥ {orth_edge_s}, suy ra {p_s}{f_s} ⊥ {pl_s}.",
                            "step2_sub": f"Hạ {p_s}{f_s} vuông góc với giao tuyến {edge_ab_s} trong mặt phẳng phụ {aux_lbl} để suy ra {p_s}{f_s} ⊥ {pl_s}.",
                            "step2_just": f"Trong {aux_lbl}, dựng {p_s}{f_s} ⊥ {edge_ab_s} tại {f_s}. Vì {orth_edge_s} ⊥ {aux_lbl} và {p_s}{f_s} ⊂ {aux_lbl} nên {p_s}{f_s} ⊥ {orth_edge_s}. Từ {p_s}{f_s} ⊥ {edge_ab_s} và {p_s}{f_s} ⊥ {orth_edge_s} (cùng nằm trong {pl_s}), suy ra {p_s}{f_s} ⊥ {pl_s}.",
                        }

    # Case B: `foot_id` lies strictly inside plane(s_id, b_id, c_id) on segment s_id -> base_foot (3-perp with interior base foot on BC)
    m = frame.chart_metric
    for s_id in pl_vids:
        if s_id == point_id:
            continue
        s_vec = frame.points[s_id]
        v_ps = s_vec - pt_vec
        if v_ps.is_zero():
            continue
        for idx_b, b_id in enumerate(pl_vids):
            if b_id in (point_id, s_id):
                continue
            b_vec = frame.points[b_id]
            if _metric_dot(v_ps, b_vec - pt_vec, m) != 0:
                continue
            for c_id in pl_vids[idx_b + 1 :]:
                if c_id in (point_id, s_id):
                    continue
                c_vec = frame.points[c_id]
                if _metric_dot(v_ps, c_vec - pt_vec, m) != 0:
                    continue
                d_bc = c_vec - b_vec
                den_bc = _metric_dot(d_bc, d_bc, m)
                if den_bc <= 0:
                    continue
                t = Fraction(_metric_dot(pt_vec - b_vec, d_bc, m), den_bc)
                if not (0 < t < 1):
                    continue
                i_vec = b_vec + d_bc.scale(t)
                if i_vec == b_vec or i_vec == c_vec:
                    continue
                d_si = i_vec - s_vec
                den_si = _metric_dot(d_si, d_si, m)
                if den_si <= 0 or f_vec == s_vec or f_vec == i_vec or not (f_vec - s_vec).cross(d_si).is_zero():
                    continue
                u_si = _metric_dot(f_vec - s_vec, d_si, m)
                if not (0 < u_si < den_si):
                    continue
                if not (
                    _metric_dot(d_bc, v_ps, m) == 0
                    and _metric_dot(d_bc, i_vec - pt_vec, m) == 0
                    and _metric_dot(f_vec - pt_vec, d_si, m) == 0
                ):
                    continue
                used_syms = set(names.values()) | set(frame.points.keys()) | set(proof_graph.objects.keys())
                cand_syms = [ch for ch in "MNIJKPQR" if ch not in used_syms]
                i_sym = cand_syms[0] if cand_syms else "M₁"
                p_s = _norm_disp(point_id, names)
                s_s = _norm_disp(s_id, names)
                b_s = _norm_disp(b_id, names)
                c_s = _norm_disp(c_id, names)
                f_s = _norm_disp(foot_id, names)
                pl_s = _norm_disp(plane_id, names)
                is_mid = (t == Fraction(1, 2))
                mid_note = f" (trung điểm {b_s}{c_s})" if is_mid else ""
                aux_lbl = f"({s_s}{p_s}{i_sym})"
                return {
                    "aux_plane_label": aux_lbl,
                    "aux_plane_ids": [],
                    "orth_edge_sym": f"{b_s}{c_s}",
                    "leg1_sym": f"{p_s}{i_sym}",
                    "leg2_sym": f"{s_s}{p_s}",
                    "hyp_edge_sym": f"{s_s}{i_sym}",
                    "foot_sym": f_s,
                    "point_sym": p_s,
                    "target_plane_sym": pl_s,
                    "highlight_vertex_ids": [point_id, s_id, b_id, c_id],
                    "interior_base_foot": {
                        "foot_id": f"aux_base_foot_{i_sym}",
                        "symbol": i_sym,
                        "xyz": vec3_to_rational_list(i_vec),
                        "point_id": point_id,
                        "apex_id": s_id,
                        "edge_b": b_id,
                        "edge_c": c_id,
                        "is_midpoint": is_mid,
                    },
                    "step1_text": f"Từ {p_s} kẻ {p_s}{i_sym} ⊥ {b_s}{c_s} tại {i_sym}{mid_note}, nối {s_s}{i_sym}; vì {b_s}{c_s} ⊥ {p_s}{i_sym} và {b_s}{c_s} ⊥ {s_s}{p_s} nên {b_s}{c_s} ⊥ {aux_lbl}.",
                    "step1_sub": f"Hạ chân đường vuông góc {i_sym} trên cạnh đáy {b_s}{c_s} để lập mặt phẳng phụ {aux_lbl} vuông góc với {b_s}{c_s}.",
                    "step1_just": f"Trong mặt đáy, dựng {p_s}{i_sym} ⊥ {b_s}{c_s} tại {i_sym}{mid_note}. Vì {s_s}{p_s} vuông góc đáy nên {b_s}{c_s} ⊥ {s_s}{p_s}. Do {b_s}{c_s} vuông góc với hai đường cắt nhau {p_s}{i_sym} và {s_s}{p_s} trong {aux_lbl}, suy ra {b_s}{c_s} ⊥ {aux_lbl}.",
                    "step2_text": f"Trong {aux_lbl}, kẻ {p_s}{f_s} ⊥ {s_s}{i_sym} tại {f_s}; vì {p_s}{f_s} ⊂ {aux_lbl} nên {p_s}{f_s} ⊥ {b_s}{c_s}, suy ra {p_s}{f_s} ⊥ {pl_s}.",
                    "step2_sub": f"Hạ {p_s}{f_s} vuông góc với {s_s}{i_sym} trong mặt phẳng phụ {aux_lbl} để chứng minh {p_s}{f_s} ⊥ {pl_s}.",
                    "step2_just": f"Trong {aux_lbl}, dựng {p_s}{f_s} ⊥ {s_s}{i_sym} tại {f_s}. Vì {b_s}{c_s} ⊥ {aux_lbl} và {p_s}{f_s} ⊂ {aux_lbl} nên {p_s}{f_s} ⊥ {b_s}{c_s}. Từ {p_s}{f_s} ⊥ {s_s}{i_sym} và {p_s}{f_s} ⊥ {b_s}{c_s} (cùng nằm trong {pl_s}), suy ra {p_s}{f_s} ⊥ {pl_s}.",
                }
    return None


def detect_cylinder_chord_perp_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    plane_id: str,
    foot_id: str,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Detect cylinder center-to-chord-midpoint perpendicularity (`OH ⊥ AB` and `OH ⊥ OO'` => `OH ⊥ pl_sec`)."""
    cs_obj = proof_graph.objects.get("csolid_main")
    pl_obj = proof_graph.objects.get(plane_id)
    pt_vec = frame.points.get(point_id)
    foot_obj = proof_graph.objects.get(foot_id)
    if cs_obj is None or not isinstance(cs_obj.exact_value, CurvedSolidWitness) or cs_obj.exact_value.kind != "cylinder":
        return None
    if pl_obj is None or not isinstance(pl_obj.exact_value, E.Plane3) or pt_vec is None or foot_obj is None or not isinstance(foot_obj.exact_value, E.Vec3):
        return None
    f_vec = foot_obj.exact_value
    pl_val = pl_obj.exact_value
    cs_w = cs_obj.exact_value
    if cs_w.apex_or_top is None or pt_vec != cs_w.anchor:
        return None
    axis_v = cs_w.apex_or_top - cs_w.anchor
    top_id = next((k for k, v in sorted(frame.points.items()) if v == cs_w.apex_or_top), "")
    # Find two given points on cutting plane lying on the SAME base plane as `pt_vec` whose midpoint IS `f_vec`
    pts_on_same_cap = [
        k for k, v in sorted(frame.points.items())
        if k != point_id and pl_val.signed_eval(v) == 0 and _metric_dot(v - pt_vec, axis_v, frame.chart_metric) == 0
    ]
    if len(pts_on_same_cap) < 2:
        return None
    for i, a_id in enumerate(pts_on_same_cap):
        for b_id in pts_on_same_cap[i + 1 :]:
            va, vb = frame.points[a_id], frame.points[b_id]
            if va + vb == f_vec + f_vec:
                p_s = _norm_disp(point_id, names)
                f_s = _norm_disp(foot_id, names)
                a_s = _norm_disp(a_id, names)
                b_s = _norm_disp(b_id, names)
                t_s = _norm_disp(top_id, names) if top_id else "O′"
                pl_s = _norm_disp(plane_id, names)
                return {
                    "text": f"Gọi {f_s} là trung điểm dây cung {a_s}{b_s}: vì {p_s}{f_s} ⊥ {a_s}{b_s} và {p_s}{f_s} ⊥ {p_s}{t_s} nên {p_s}{f_s} ⊥ {pl_s}.",
                    "subtitle": f"Trong đáy tâm {p_s}, đường từ tâm đến trung điểm {f_s} của dây cung {a_s}{b_s} vuông góc với {a_s}{b_s} và với trục {p_s}{t_s}.",
                    "justification": f"Vì {p_s}{a_s} = {p_s}{b_s} = R và {f_s} là trung điểm {a_s}{b_s} nên {p_s}{f_s} ⊥ {a_s}{b_s}. Lại có mặt phẳng {pl_s} song song trục {p_s}{t_s}, đường sinh qua {a_s} vuông góc đáy chứa {p_s}{f_s}, suy ra {p_s}{f_s} ⊥ {pl_s}.",
                }
    return None


def detect_reused_foot_perp_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    tgt_id: str,
    foot_id: str,
    names: dict[str, str],
) -> dict[str, str] | None:
    """Detect exact orthogonal edges/lines justifying why an existing vertex `foot_id` is the perpendicular foot."""
    pts_coords: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            pts_coords[oid] = o.exact_value
    p_vec = pts_coords.get(point_id)
    f_vec = pts_coords.get(foot_id)
    tgt_obj = proof_graph.objects.get(tgt_id)
    if p_vec is None or f_vec is None or tgt_obj is None:
        return None
    drop_v = p_vec - f_vec
    if drop_v.is_zero():
        return None
    p_s = _norm_disp(point_id, names)
    f_s = _norm_disp(foot_id, names)
    tgt_s = _norm_disp(tgt_id, names)

    if tgt_obj.object_kind == "plane3" and isinstance(tgt_obj.exact_value, E.Plane3):
        pl_val = tgt_obj.exact_value
        # Case 1: polyhedron altitude (solid height) already given at INIT/CREATE (`PP' ⊥ (PQRU)`)
        if frame.polyhedron is not None and pl_val.signed_eval(f_vec) == 0:
            # Find two orthogonal lines through frame vertices in `tgt_id` perpendicular to `drop_v`
            in_pl_vids = [k for k, v in sorted(frame.points.items()) if k != foot_id and pl_val.signed_eval(v) == 0]
            # Look for non-parallel pair of segments through foot_id or in pl orthogonal to drop_v
            cand_dirs: list[tuple[str, E.Vec3]] = []
            for a_i, u in enumerate(in_pl_vids):
                vu = frame.points[u]
                if _metric_dot(drop_v, vu - f_vec, frame.chart_metric) == 0:
                    cand_dirs.append((f"{f_s}{_norm_disp(u, names)}", vu - f_vec))
            # Also allow edge NOT touching foot_id (like KP when foot Q=f_vec and PQ ⊂ plane, KP ⊂ plane!)
            for i, u in enumerate(in_pl_vids):
                for w in in_pl_vids[i + 1 :]:
                    vu, vw = frame.points[u], frame.points[w]
                    d_uw = vw - vu
                    if not d_uw.is_zero() and _metric_dot(drop_v, d_uw, frame.chart_metric) == 0:
                        pair_s = f"{_norm_disp(u, names)}{_norm_disp(w, names)}"
                        if all(d.cross(d_uw) != E.Vec3(0, 0, 0) for _, d in cand_dirs):
                            cand_dirs.append((pair_s, d_uw))
            # Pick two non-parallel directions (prefer segment attached to foot_id first, then frame height/edge)
            if len(cand_dirs) >= 2:
                e1_s, d1 = cand_dirs[0]
                e2_s, d2 = cand_dirs[1]
                # Check if point_id -> foot_id is literally a given pyramid/prism altitude edge of solid_main
                poly_topo = _analyze_polyhedron_topology(frame.polyhedron, frame, dict(frame.points), names) if frame.polyhedron else None
                is_prism_height = bool(poly_topo and poly_topo["kind"] == "prism" and poly_topo.get("is_right") and tgt_id.startswith("day_"))
                if is_prism_height:
                    h_sym = _edge_symbol_in_problem_text(getattr(frame, "problem_text", ""), f_s, p_s) or f"{p_s}{f_s}"
                    return {
                        "text": f"Vì {h_sym} ⊥ {tgt_s} tại {f_s} nên {h_sym} là đường cao của {poly_topo['kind_vi']}.",
                        "subtitle": f"Cạnh bên {h_sym} vuông góc với đáy {tgt_s} nên chính là đường cao của hình.",
                        "justification": f"Theo giả thiết {poly_topo['kind_vi']} có cạnh bên vuông góc mặt đáy nên {h_sym} ⊥ {tgt_s}.",
                    }
                return {
                    "text": f"Vì {p_s}{f_s} ⊥ {e1_s} và {p_s}{f_s} ⊥ {e2_s} nên {p_s}{f_s} ⊥ {tgt_s}, suy ra {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
                    "subtitle": f"Từ hai quan hệ vuông góc với {e1_s} và {e2_s} cùng nằm trong {tgt_s}, xác định hình chiếu {f_s}.",
                    "justification": f"Ta có {p_s}{f_s} ⊥ {e1_s} và {p_s}{f_s} ⊥ {e2_s}; hai đường {e1_s}, {e2_s} cắt nhau (hoặc có phương độc lập) trong {tgt_s}, nên {p_s}{f_s} ⊥ {tgt_s} tại {f_s}.",
                }

    if tgt_obj.object_kind == "line3" and isinstance(tgt_obj.exact_value, E.Line3):
        ln_val = tgt_obj.exact_value
        # Look for point_id lying on an edge through another vertex V in frame such that ln_val ⊥ (foot_id, V) and ln_val ⊥ (point_id's edge)
        ln_dir = ln_val.direction
        # Find two frame vertices forming an auxiliary plane with foot_id, containing point_id and orthogonal to ln_dir
        f_frame_adj = [k for k, v in sorted(frame.points.items()) if k != foot_id and _metric_dot(ln_dir, v - f_vec, frame.chart_metric) == 0]
        if len(f_frame_adj) >= 2:
            # Find plane through foot_id & 2 adj vertices containing p_vec!
            for i, u in enumerate(f_frame_adj):
                for w in f_frame_adj[i + 1 :]:
                    vu, vw = frame.points[u], frame.points[w]
                    n_uw = (vu - f_vec).cross(vw - f_vec)
                    if not n_uw.is_zero() and n_uw.dot(p_vec - f_vec) == 0:
                        u_s, w_s = _norm_disp(u, names), _norm_disp(w, names)
                        aux_s = f"({u_s}{f_s}{w_s})"
                        return {
                            "text": f"Vì {tgt_s} ⊥ {f_s}{u_s} và {tgt_s} ⊥ {u_s}{w_s} nên {tgt_s} ⊥ {aux_s}, suy ra {tgt_s} ⊥ {p_s}{f_s}; do đó {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
                            "subtitle": f"Áp dụng định lý đường thẳng vuông góc với mặt phẳng phụ {aux_s} để xác định hình chiếu {f_s}.",
                            "justification": f"Theo giả thiết có {tgt_s} ⊥ {f_s}{u_s} và {tgt_s} ⊥ {u_s}{w_s} trong {aux_s}, suy ra {tgt_s} ⊥ {aux_s}. Vì {p_s}{f_s} ⊂ {aux_s} nên {p_s}{f_s} ⊥ {tgt_s} tại {f_s}.",
                        }
    return None


def detect_right_triangle_hypotenuse_midpoint(
    frame: InitialGeometryFrame,
    tri_ids: tuple[str, str, str],
    names: dict[str, str],
) -> dict[str, str] | None:
    """Check if triangle `tri_ids` has an exact right angle; if so return hypotenuse & right-angle labels."""
    if len(tri_ids) != 3 or any(x not in frame.points for x in tri_ids):
        return None
    pts = [frame.points[x] for x in tri_ids]
    for k in range(3):
        u = pts[(k - 1) % 3] - pts[k]
        v = pts[(k + 1) % 3] - pts[k]
        if _metric_dot(u, v, frame.chart_metric) == 0:
            vk = _norm_disp(tri_ids[k], names)
            v1 = _norm_disp(tri_ids[(k - 1) % 3], names)
            v2 = _norm_disp(tri_ids[(k + 1) % 3], names)
            return {
                "tri_sym": "".join(_norm_disp(x, names) for x in tri_ids),
                "right_vertex": vk,
                "hypotenuse_sym": f"{v1}{v2}",
            }
    return None


def classify_and_attach_point_provenance(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene3d: dict[str, Any],
    names: dict[str, str],
) -> None:
    """Attach structured `point_provenance` onto every `point3` object and per-step `introduced_point_provenance`.

    Distinguishes free/representative points (`free_representative_on_*`) from uniquely determined points,
    records dependencies and first valid step index directly from `scene3d['formation']['steps']` and
    exact geometry — zero hardcoding.
    """
    objs = scene3d.get("objects") or []
    obj_map = {o["id"]: o for o in objs if o.get("id")}
    steps = (scene3d.get("formation") or {}).get("steps") or []
    node_map = proof_graph.node_map()

    first_step_by_oid: dict[str, int] = {}
    for st in steps:
        sidx = int(st.get("step_index", 0))
        for oid in st.get("visible_ids") or ():
            if oid not in first_step_by_oid:
                first_step_by_oid[oid] = sidx

    csolid_obj = obj_map.get("csolid_main")
    csolid_pg = proof_graph.objects.get("csolid_main")
    cs_w = csolid_pg.exact_value if (csolid_pg and isinstance(csolid_pg.exact_value, CurvedSolidWitness)) else None

    for o in objs:
        if o.get("type") != "point3":
            continue
        oid = str(o.get("id") or "")
        lbl = str(o.get("notation") or o.get("display_label") or names.get(oid, oid))
        sidx = first_step_by_oid.get(oid, 0)
        st = steps[sidx] if 0 <= sidx < len(steps) else {}
        roles = set(st.get("formation_roles") or ())
        prod = str(o.get("producer") or "")
        deps = [str(d) for d in (o.get("depends") or ()) if str(d) in obj_map]
        src_nd = node_map.get((o.get("source") or {}).get("proof_node_id") or "")
        op_id = (src_nd.producing_operation_id if src_nd else None) or prod

        category = "determined_by_construction_operator"
        is_free = False
        vis_role = "determined_point"
        ped_role = str(o.get("role") or lbl)
        src_rel = "constructed_from_dependencies"
        witness = ""

        if o.get("origin") == "given":
            pvec = frame.points.get(oid)
            if "circle_base_bottom" in deps or "circle_base_top" in deps:
                # Check if incident to an explicit cutting plane on cylinder vs pure representative base point
                on_cut = any(
                    pid for pid, pl in frame.planes.items()
                    if not pid.startswith(("day_", "mat_", "pl_base")) and pvec is not None and isinstance(pl, E.Plane3) and pl.signed_eval(pvec) == 0
                )
                if on_cut:
                    category = "determined_by_cutting_plane_intersection"
                    is_free = True if csolid_obj and csolid_obj.get("curved_kind") == "cylinder" else False
                    src_rel = "cutting_plane_and_base_circle_incidence"
                    vis_role = "section_boundary_point"
                else:
                    category = "free_representative_on_base_circle"
                    is_free = True
                    src_rel = "representative_point_on_base_circle"
                    vis_role = "representative_base_point"
            elif csolid_obj is not None and any(d == "csolid_main" or d.startswith("pl_") for d in deps):
                category = "determined_by_cutting_plane_intersection"
                is_free = False
                src_rel = "cutting_plane_cuts_curved_surface"
                vis_role = "section_intersection_point"
            elif cs_w is not None and pvec is not None and pvec == cs_w.anchor:
                category = "axis_or_height_vertex"
                src_rel = "base_circle_center"
                vis_role = "primary_center"
            elif cs_w is not None and pvec is not None and cs_w.apex_or_top is not None and pvec == cs_w.apex_or_top:
                category = "axis_or_height_vertex"
                src_rel = "curved_solid_apex_or_top"
                vis_role = "primary_apex"
            elif "sph_main" in obj_map and obj_map["sph_main"].get("origin") == "given":
                category = "axis_or_height_vertex"
                src_rel = "sphere_center"
                vis_role = "primary_center"
            elif "CONSTRUCT_BASE" in roles:
                category = "base_vertex"
                src_rel = "polyhedron_base_given"
                vis_role = "primary_base_vertex"
            elif "CONSTRUCT_HEIGHT" in roles or "CONSTRUCT_LATERAL_BOUNDARY" in roles or "CONSTRUCT_TRANSLATED_FACE" in roles:
                category = "translated_top_vertex" if "CONSTRUCT_TRANSLATED_FACE" in roles or (oid.endswith(("'", "′", "p"))) else "axis_or_height_vertex"
                src_rel = "polyhedron_height_or_top_given"
                vis_role = "primary_vertex"
            else:
                category = "given_reference_point"
                src_rel = "problem_premise"
        else:
            if prod in ("sphere_foundation_ref", "sphere_plane_radius_witness"):
                category = "free_representative_on_sphere" if prod == "sphere_foundation_ref" else "free_representative_on_circle"
                is_free = True
                src_rel = "illustrative_representative_point"
                vis_role = "representative_witness_point"
            elif prod == "cone_axial_section_witness":
                category = "free_representative_on_circle"
                is_free = True
                src_rel = "axial_cutting_plane_diameter_endpoint"
                vis_role = "illustrative_section_vertex"
            elif prod == "section.edge_intersection":
                category = "determined_by_section_edge_intersection"
                is_free = False
                src_rel = "cutting_plane_edge_intersection"
                vis_role = "section_vertex"
            else:
                category = "determined_by_construction_operator"
                is_free = False
                src_rel = op_id or "geometric_operator"
                vis_role = "derived_construction_point"

        if src_nd is not None and src_nd.exact_computation_ref:
            witness = str(src_nd.exact_computation_ref)
        elif o.get("perpendicular_witness"):
            witness = "certificates.certify_line_plane_perpendicularity"
        elif deps:
            witness = f"depends:{','.join(deps)}"

        prov = {
            "point_id": oid,
            "label": lbl,
            "category": category,
            "is_free_representative": bool(is_free),
            "source_relation": src_rel,
            "construction_action": str(st.get("presentation_role") or "CONSTRUCTION"),
            "supporting_objects": deps,
            "dependency_ids": deps,
            "first_valid_step_index": sidx,
            "witness": witness,
            "pedagogical_role": ped_role,
            "visibility_role": vis_role,
        }
        o["point_provenance"] = prov

    # Populate per-step summary `introduced_point_provenance` strictly matching new points at each step
    seen_pts: set[str] = set()
    for st in steps:
        intro: list[dict[str, Any]] = []
        for oid in st.get("visible_ids") or ():
            if oid in seen_pts:
                continue
            o = obj_map.get(oid)
            if o is not None and o.get("type") == "point3":
                seen_pts.add(oid)
                if isinstance(o.get("point_provenance"), dict):
                    intro.append(dict(o["point_provenance"]))
        if intro:
            st["introduced_point_provenance"] = intro


def classify_point_necessity(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
) -> dict[str, dict[str, Any]]:
    """Classify every point3 in `frame`/`proof_graph` into semantic necessity roles; flag internal orphans."""
    from .objects import canonical_point_key

    all_pt_coords: dict[str, E.Vec3] = {k: v for k, v in (frame.points or {}).items()}
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            all_pt_coords.setdefault(oid, o.exact_value)

    solid_vert_coords: set[str] = set()
    if frame.polyhedron is not None:
        for v in frame.polyhedron.vertices:
            solid_vert_coords.add(canonical_point_key(v))

    curved_anchor_coords: set[str] = set()
    for cw in (getattr(frame, "curved_solids", None) or {}).values():
        if getattr(cw, "anchor", None) is not None:
            curved_anchor_coords.add(canonical_point_key(cw.anchor))
        if getattr(cw, "apex_or_top", None) is not None:
            curved_anchor_coords.add(canonical_point_key(cw.apex_or_top))
    for sp in (getattr(frame, "spheres", None) or {}).values():
        if getattr(sp, "center", None) is not None:
            curved_anchor_coords.add(canonical_point_key(sp.center))

    pending_refs: set[str] = set()
    for pc in getattr(frame, "pending_constructions", ()) or ():
        if getattr(pc, "output_label", None):
            pending_refs.add(str(pc.output_label))
        for val in (getattr(pc, "input_refs", None) or {}).values():
            if isinstance(val, str):
                pending_refs.add(val)
            elif isinstance(val, (list, tuple)):
                pending_refs.update(str(x) for x in val)

    proof_node_refs: set[str] = set()
    for nd in proof_graph.nodes:
        if nd.node_type == "GIVEN":
            continue
        proof_node_refs.update(str(x) for x in (nd.input_object_ids or ()))
        proof_node_refs.update(str(x) for x in (nd.output_objects or ()))
        proof_node_refs.update(str(x) for x in (nd.object_refs or ()))
        ctx_in = (nd.geometry_context or {}).get("inputs") if isinstance(nd.geometry_context, dict) else None
        if isinstance(ctx_in, dict):
            for val in ctx_in.values():
                if isinstance(val, str):
                    proof_node_refs.add(val)
                elif isinstance(val, (list, tuple)):
                    proof_node_refs.update(str(x) for x in val)

    rel_pt_keys: set[str] = set()
    for _rk, rargs, _neg in getattr(frame, "given_relations", ()) or ():
        for arg in rargs:
            if isinstance(arg, str) and arg.startswith("pt("):
                rel_pt_keys.add(arg)

    pt_text = str(getattr(frame, "problem_text", "") or "")
    text_tokens: set[str] = set()
    for tok in re.findall(r"(?<![A-Za-zÀ-Ỹà-ỹ])[A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']*)*(?![A-Za-zÀ-Ỹà-ỹ])", pt_text):
        for atom in re.findall(r"[A-Z][0-9]*'*", tok):
            text_tokens.add(atom)

    # Fallback spanning set for used non-base curved/sphere planes ONLY if <3 points already covered by text/proof refs
    used_plane_span_ids: set[str] = set()
    if frame.polyhedron is None:
        for pl_id, pl_val in (getattr(frame, "planes", None) or {}).items():
            if str(pl_id).startswith(("day_", "mat_", "pl_base")) or not isinstance(pl_val, E.Plane3):
                continue
            on_pl = [pid for pid, pv in sorted(all_pt_coords.items()) if pl_val.signed_eval(pv) == 0]
            already = [
                pid
                for pid in on_pl
                if pid in proof_node_refs
                or pid in pending_refs
                or pid in text_tokens
                or (re.fullmatch(r"([A-Z])p", pid) and f"{pid[0]}'" in text_tokens)
            ]
            if len(already) < 3:
                for pid in on_pl:
                    if pid not in already:
                        used_plane_span_ids.add(pid)
                        already.append(pid)
                        if len(already) >= 3:
                            break

    result: dict[str, dict[str, Any]] = {}
    for pid, vec in sorted(all_pt_coords.items()):
        ck = canonical_point_key(vec)
        pg_obj = proof_graph.objects.get(pid)
        alt_syms = {pid}
        m_prime = re.fullmatch(r"([A-Z])p", pid)
        if m_prime:
            alt_syms.add(f"{m_prime.group(1)}'")
        m_ax = re.fullmatch(r"([A-Z])_ax", pid)
        if m_ax:
            alt_syms.add(m_ax.group(1))

        if pg_obj is not None and pg_obj.origin != "GIVEN_OBJECT":
            role, necessary = "derived_construction_output", True
        elif ck in solid_vert_coords:
            role, necessary = "solid_vertex", True
        elif ck in curved_anchor_coords:
            role, necessary = "curved_axis_anchor", True
        elif pid in proof_node_refs or pid in pending_refs:
            role, necessary = "goal_or_witness_dependency", True
        elif bool(alt_syms & text_tokens) or ck in rel_pt_keys or pid in used_plane_span_ids:
            role, necessary = "stated_premise_or_plane_anchor", True
        else:
            role, necessary = "internal_computational_orphan", False
        result[pid] = {"point_id": pid, "role": role, "necessary": necessary}
    return result


def detect_cone_circumsphere_bisector_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    center_pid: str,
    center_vec: E.Vec3,
    names: dict[str, str],
    points_rat_map: dict[str, list[Any]],
) -> dict[str, Any] | None:
    """Compute exact midpoint + perpendicular bisector of a cone generatrix meeting axis at sphere center `I`."""
    c_obj = proof_graph.objects.get("csolid_main")
    c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None
    if c_wit is None or c_wit.kind != "cone" or c_wit.apex_or_top is None:
        return None
    top_vec = c_wit.apex_or_top
    anchor_vec = c_wit.anchor
    axis_dir = top_vec - anchor_vec
    if axis_dir.is_zero():
        return None

    top_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == top_vec), None)
    anchor_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == anchor_vec), None)
    if top_id is None or anchor_id is None:
        return None
    top_sym = _norm_disp(top_id, names)
    anchor_sym = _norm_disp(anchor_id, names)
    center_sym = _norm_disp(center_pid, names)

    # Prefer existing non-derived point on the base rim circle
    rim_id: str | None = None
    rim_vec: E.Vec3 | None = None
    for pid, coords in sorted(points_rat_map.items()):
        if pid in (top_id, anchor_id, center_pid):
            continue
        pv = E.Vec3(*coords)
        if _metric_dot(pv - anchor_vec, axis_dir, frame.chart_metric) == 0 and _metric_norm_sq(pv - anchor_vec, frame.chart_metric) == c_wit.radius_sq:
            rim_id = pid
            rim_vec = pv
            break

    rim_is_synthetic = False
    if rim_vec is None:
        ax_cov = M.plane_covector(axis_dir)
        for cand in (E.Vec3(1, 0, 0), E.Vec3(0, 1, 0), E.Vec3(0, 0, 1)):
            u_cand = ax_cov.cross(cand)
            if not u_cand.is_zero():
                u_nsq = _metric_norm_sq(u_cand, frame.chart_metric)
                k_rat = _exact_frac_sqrt(c_wit.radius_sq / u_nsq) if u_nsq > 0 else None
                if k_rat is not None and k_rat > 0:
                    rim_vec = anchor_vec + u_cand.scale(k_rat)
                    used_syms = (
                        set(frame.points.keys())
                        | set(points_rat_map.keys())
                        | set(proof_graph.objects.keys())
                        | set(names.keys())
                        | set(names.values())
                        | {top_sym, anchor_sym, center_sym}
                    )
                    r_sym = next((ch for ch in "ABCDEFGHMNKPQRUVW" if ch not in used_syms), "A₁")
                    rim_id = f"cone_rim_{r_sym}"
                    names[rim_id] = r_sym
                    rim_is_synthetic = True
                    break
    if rim_vec is None or rim_id is None:
        return None

    rim_sym = _norm_disp(rim_id, names)
    mid_vec = E.Vec3(
        (top_vec.x + rim_vec.x) * Fraction(1, 2),
        (top_vec.y + rim_vec.y) * Fraction(1, 2),
        (top_vec.z + rim_vec.z) * Fraction(1, 2),
    )
    gen_vec = rim_vec - top_vec
    bis_vec = center_vec - mid_vec
    perp_ok = _metric_dot(bis_vec, gen_vec, frame.chart_metric) == 0
    eq_ok = _metric_norm_sq(center_vec - top_vec, frame.chart_metric) == _metric_norm_sq(center_vec - rim_vec, frame.chart_metric)
    if not (perp_ok and eq_ok):
        return None

    used_syms = (
        set(frame.points.keys())
        | set(points_rat_map.keys())
        | set(proof_graph.objects.keys())
        | set(names.keys())
        | set(names.values())
        | {top_sym, anchor_sym, center_sym, rim_sym}
    )
    m_sym = next((ch for ch in "MNEFHPQRKLUVW" if ch not in used_syms), "M₁")
    mid_id = f"cone_bis_mid_{m_sym}"
    names[mid_id] = m_sym
    return {
        "top_id": top_id,
        "top_sym": top_sym,
        "top_vec": top_vec,
        "anchor_id": anchor_id,
        "anchor_sym": anchor_sym,
        "anchor_vec": anchor_vec,
        "rim_id": rim_id,
        "rim_sym": rim_sym,
        "rim_vec": rim_vec,
        "rim_is_synthetic": rim_is_synthetic,
        "midpoint_id": mid_id,
        "midpoint_sym": m_sym,
        "midpoint_vec": mid_vec,
        "center_id": center_pid,
        "center_sym": center_sym,
        "center_vec": center_vec,
        "exact_bisector_perp": True,
        "exact_equidistant": True,
    }


def detect_dihedral_linear_angle_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    node: ConstructionNode,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Resolve an exact interior foot `M` on the common edge and two half-plane perpendicular rays for a dihedral angle."""
    in_ids = list(node.input_object_ids)
    ctx_in = (node.geometry_context or {}).get("inputs") if isinstance(node.geometry_context, dict) else {}
    p1_id = (ctx_in.get("plane1") if isinstance(ctx_in, dict) else None) or (in_ids[0] if len(in_ids) > 0 else "")
    p2_id = (ctx_in.get("plane2") if isinstance(ctx_in, dict) else None) or (in_ids[1] if len(in_ids) > 1 else "")
    edge_id = (ctx_in.get("edge") if isinstance(ctx_in, dict) else None) or (in_ids[2] if len(in_ids) > 2 else "")
    p1_obj = proof_graph.objects.get(p1_id)
    p2_obj = proof_graph.objects.get(p2_id)
    edge_obj = proof_graph.objects.get(edge_id)
    if not (
        p1_obj
        and p2_obj
        and edge_obj
        and isinstance(p1_obj.exact_value, E.Plane3)
        and isinstance(p2_obj.exact_value, E.Plane3)
        and isinstance(edge_obj.exact_value, E.Line3)
    ):
        return None
    p1_val, p2_val, edge_ln = p1_obj.exact_value, p2_obj.exact_value, edge_obj.exact_value
    ed = edge_ln.direction
    ed_nsq = _metric_norm_sq(ed, frame.chart_metric)
    if ed_nsq <= 0:
        return None

    pts = dict(frame.points)
    on_edge = [pid for pid, pv in sorted(pts.items()) if (pv - edge_ln.point).cross(ed).is_zero()]
    w1_cands = [pid for pid, pv in sorted(pts.items()) if pid not in on_edge and p1_val.signed_eval(pv) == 0]
    w2_cands = [pid for pid, pv in sorted(pts.items()) if pid not in on_edge and p2_val.signed_eval(pv) == 0]
    if not w1_cands or not w2_cands:
        return None

    w2_id = w2_cands[0]
    w2_vec = pts[w2_id]
    t2 = _metric_dot(w2_vec - edge_ln.point, ed, frame.chart_metric) / ed_nsq
    foot_vec = edge_ln.point + ed.scale(t2)

    foot_existing_id = next((pid for pid, pv in sorted(pts.items()) if pv == foot_vec), None)
    # Match an exact tip in plane1 orthogonal to edge at foot_vec (preferring given vertices like A' or D')
    tip1_id: str | None = None
    tip1_vec: E.Vec3 | None = None
    for cand_id in w1_cands:
        cv = pts[cand_id]
        if _metric_dot(cv - foot_vec, ed, frame.chart_metric) == 0:
            tip1_id, tip1_vec = cand_id, cv
            break

    w1_ref = pts[w1_cands[0]]
    if tip1_vec is None:
        # Intersect p1 with plane through foot_vec perpendicular to ed
        perp_cov = M.plane_covector(ed)
        ray1_dir = p1_val.normal.cross(perp_cov)
        if ray1_dir.is_zero():
            return None
        if _metric_dot(ray1_dir, w1_ref - foot_vec, frame.chart_metric) < 0:
            ray1_dir = ray1_dir.scale(Fraction(-1))
        tip1_vec = foot_vec + ray1_dir
        used_s = set(names.values()) | set(pts.keys())
        t1_s = next((ch for ch in "NHKPQRMUVW" if ch not in used_s), "N₁")
        tip1_id = f"dih_tip_{t1_s}"
        names[tip1_id] = t1_s

    d1 = tip1_vec - foot_vec
    d2 = w2_vec - foot_vec
    if _metric_dot(d1, ed, frame.chart_metric) != 0 or _metric_dot(d2, ed, frame.chart_metric) != 0:
        return None
    if _metric_dot(d1, w1_ref - foot_vec, frame.chart_metric) <= 0 or _metric_dot(d2, w2_vec - foot_vec, frame.chart_metric) <= 0:
        return None

    return {
        "plane1_id": p1_id,
        "plane2_id": p2_id,
        "edge_id": edge_id,
        "plane1_sym": _norm_disp(p1_id, names),
        "plane2_sym": _norm_disp(p2_id, names),
        "edge_sym": _norm_disp(edge_id, names),
        "foot_existing_id": foot_existing_id,
        "foot_vec": foot_vec,
        "ray1_tip_id": tip1_id,
        "ray1_tip_vec": tip1_vec,
        "ray1_sym": _norm_disp(tip1_id, names),
        "ray2_tip_id": w2_id,
        "ray2_tip_vec": w2_vec,
        "ray2_sym": _norm_disp(w2_id, names),
        "edge_dot_1_zero": True,
        "edge_dot_2_zero": True,
        "half_plane_1_pos": True,
        "half_plane_2_pos": True,
    }


_VALIDATOR_BANNED_PHRASES_RE = re.compile(
    r"(?:Chứng nhận điểm|đại lượng mục tiêu|điều kiện trực giao|mặt phẳng quy chiếu|"
    r"Kết luận mục tiêu|bước dựng kế thừa trực tiếp|hệ quy chiếu|chứng chỉ đại số|"
    r"trạng thái hình học hợp lệ của bước liền trước)",
    re.IGNORECASE | re.UNICODE,
)
_VALIDATOR_RAW_ID_RE = re.compile(
    r"(?:\b(?:solid_main|csolid_main|sph_main|kq_goal|pl_base|pl_sec|pl_Q|pl_P)\b|"
    r"\b(?:csec_\d+|mp_target_\d+|ray_p[12]|pl_dihedral|ln_[A-Za-z0-9_]+|seg_[A-Za-z0-9_]+)\b|"
    r"\b(?:[A-Z]_ax|Op|Ip|Kp)\b)"
)
_VALIDATOR_PURPOSE_FILLER_RE = re.compile(
    r"(?:làm yếu tố tựa để thực hiện|phục vụ phép dựng tiếp theo|để tạo trực tiếp cho bước)",
    re.IGNORECASE | re.UNICODE,
)


def validate_student_presentation_output(
    scene3d: dict[str, Any],
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph | None = None,
    *,
    strict: bool = False,
    check_student_leak: bool = True,
) -> dict[str, Any]:
    """Runtime validation of 11 student-presentation invariants (bounded, deterministic, zero LLM calls)."""
    import time
    from app.simulation.geometry_functions import construction_continuity

    t0 = time.perf_counter()
    objs = list(scene3d.get("objects") or ())
    obj_by_id = {str(o.get("id")): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())

    checks: dict[str, bool] = {}
    issues: list[dict[str, str]] = []

    def _fail(code: str, check_name: str, detail: str) -> None:
        checks[check_name] = False
        issues.append({"code": code, "check": check_name, "detail": detail})

    # 1. unit_fidelity
    eff_unit, _u_diag = resolve_effective_display_length_unit(frame)
    sc_unit = str(scene3d.get("length_unit") or "1").strip() or "1"
    unit_ok = sc_unit == str(eff_unit)
    if eff_unit == "1":
        sym_a_leak_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*a(?![A-Za-zÀ-Ỹà-ỹ])")
        for st in steps:
            for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
                txt = str(st.get(k) or "")
                if txt and sym_a_leak_re.search(txt):
                    unit_ok = False
                    break
    checks["unit_fidelity"] = unit_ok
    if not unit_ok:
        _fail("UNIT_MISMATCH", "unit_fidelity", f"Expected length_unit={eff_unit!r}, scene has {sc_unit!r} or phantom 'a' in prose.")

    # 2. no_orphan_unexplained_points
    orphan_hit: list[str] = []
    if proof_graph is not None:
        pt_nec = classify_point_necessity(frame, proof_graph)
        orphan_hit = [
            pid for pid, info in pt_nec.items()
            if not info.get("necessary", True) and pid in obj_by_id
        ]
    checks["no_orphan_unexplained_points"] = len(orphan_hit) == 0
    if orphan_hit:
        _fail("ORPHAN_POINTS_PRESENT", "no_orphan_unexplained_points", f"Unnecessary points visible: {orphan_hit}")

    # 3. point_provenance_and_visibility
    first_seen_step: dict[str, int] = {}
    for st in steps:
        sidx = int(st.get("step_index") or 0)
        for vid in st.get("visible_ids") or ():
            first_seen_step.setdefault(str(vid), sidx)
    prov_ok = bool(steps)
    for oid, o in obj_by_id.items():
        if o.get("type") == "point3":
            sidx = first_seen_step.get(oid)
            pp = o.get("point_provenance")
            if sidx is None or not isinstance(pp, dict):
                prov_ok = False
                break
            if not pp.get("is_free_representative", False) and str(pp.get("category") or "").startswith("FREE"):
                prov_ok = False
                break
    checks["point_provenance_and_visibility"] = prov_ok
    if not prov_ok:
        _fail("INVALID_POINT_PROVENANCE", "point_provenance_and_visibility", "Missing point visibility or invalid provenance metadata.")

    # 4. step_monotonicity_and_continuity
    cont_rep = construction_continuity.validate_construction_continuity(scene3d)
    mono_ok = (len(cont_rep) == 0) if isinstance(cont_rep, list) else bool(cont_rep.get("passed"))
    prev_vis: set[str] = set()
    for st in steps:
        cur_vis = {str(x) for x in (st.get("visible_ids") or ()) if str(x) in obj_by_id}
        if prev_vis - cur_vis:
            mono_ok = False
            break
        for grp_k in ("created_ids", "focus_ids", "highlighted_ids"):
            for x in st.get(grp_k) or ():
                sx = str(x)
                if sx in obj_by_id and obj_by_id[sx].get("type") != "quantity" and sx not in cur_vis:
                    mono_ok = False
                    break
        prev_vis = cur_vis
    checks["step_monotonicity_and_continuity"] = mono_ok
    if not mono_ok:
        _fail("CONTINUITY_OR_MONOTONICITY_ERROR", "step_monotonicity_and_continuity", str(cont_rep or "Non-monotonic visible_ids"))

    # 5. no_banned_phrases_or_raw_ids
    prose_strs = [
        *(str(o.get(k) or "") for o in objs for k in ("label", "display_label", "notation")),
        *(str(st.get(k) or "") for st in steps for k in ("learner_text", "pedagogical_subtitle", "justification_text")),
        *(str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")),
    ]
    bad_phrase = next((s for s in prose_strs if s and _VALIDATOR_BANNED_PHRASES_RE.search(s)), None)
    raw_scan_strs = [
        *(str(o.get(k) or "") for o in objs for k in ("label", "display_label", "notation")),
        *(str(st.get("learner_text") or "") for st in steps),
        *(str(st.get("pedagogical_subtitle") or "") for st in steps),
    ]
    bad_raw = next((s for s in raw_scan_strs if s and _VALIDATOR_RAW_ID_RE.search(s)), None)
    text_clean_ok = (bad_phrase is None and bad_raw is None)
    checks["no_banned_phrases_or_raw_ids"] = text_clean_ok
    if not text_clean_ok:
        _fail("BANNED_PHRASE_OR_RAW_ID", "no_banned_phrases_or_raw_ids", f"phrase={bad_phrase!r} raw={bad_raw!r}")

    # 6. non_empty_visual_delta_per_step
    delta_ok = bool(steps)
    prev_v: set[str] = set()
    for st in steps:
        cur_v = {str(x) for x in (st.get("visible_ids") or ())}
        added = cur_v - prev_v
        has_act = bool(st.get("highlighted_ids") or st.get("readout_ids") or st.get("geometry_progress"))
        if not added and not has_act:
            delta_ok = False
            break
        prev_v = cur_v
    checks["non_empty_visual_delta_per_step"] = delta_ok
    if not delta_ok:
        _fail("EMPTY_VISUAL_DELTA", "non_empty_visual_delta_per_step", "At least one step lacks visual delta or highlight.")

    # 7. sample_grade_three_level_copy
    copy_ok = bool(steps)
    for st in steps:
        lt = str(st.get("learner_text") or "").strip()
        sub = str(st.get("pedagogical_subtitle") or "").strip()
        if len(lt) < 8 or _VALIDATOR_PURPOSE_FILLER_RE.search(lt) or (sub and sub == lt):
            copy_ok = False
            break
        if st.get("pedagogical_category") == "conclusion":
            copy_ok = False
            break
    checks["sample_grade_three_level_copy"] = copy_ok
    if not copy_ok:
        _fail("NON_SAMPLE_GRADE_COPY", "sample_grade_three_level_copy", "Step text contains purpose-clause filler, conclusion category, or duplicated subtitle.")

    # 8. no_redundant_trailing_measure_step
    no_trailing_ok = True
    if len(steps) >= 2:
        last_st = steps[-1]
        prev_st = steps[-2]
        last_non_qty = [
            oid for oid in (last_st.get("created_ids") or ())
            if obj_by_id.get(oid, {}).get("type") != "quantity"
        ]
        prev_is_init = (
            prev_st.get("pedagogical_category") == "given"
            or (events and len(events) >= 2 and events[-2].get("action") == "INIT")
        )
        if (
            not last_non_qty
            and bool(last_st.get("readout_ids"))
            and last_st.get("semantic_kind") == "FINAL_RESULT"
            and not prev_is_init
            and (prev_st.get("presentation_role") == "CONSTRUCTION" or "CLOSE_SECTION" in (prev_st.get("formation_roles") or ()))
        ):
            no_trailing_ok = False
    checks["no_redundant_trailing_measure_step"] = no_trailing_ok
    if not no_trailing_ok:
        _fail("REDUNDANT_TRAILING_MEASURE_STEP", "no_redundant_trailing_measure_step", "Trailing quantity-only step should be folded onto supporting construction step.")

    # 9. exact_plane_face_classification
    planes = [o for o in objs if o.get("type") == "plane3"]
    plane_cls_ok = all(isinstance(o.get("coincides_with_solid_face"), bool) for o in planes)
    checks["exact_plane_face_classification"] = plane_cls_ok
    if not plane_cls_ok:
        _fail("MISSING_PLANE_FACE_FLAG", "exact_plane_face_classification", "One or more plane3 objects lack boolean coincides_with_solid_face.")

    # 10. student_zero_answer_leak
    leak_ok = True
    if check_student_leak:
        leak_pat = re.compile(r"(?:đáp\s*án|kết\s*quả\s*(?:là|bằng)\s*[-0-9a√/π]+)", re.IGNORECASE | re.UNICODE)
        for st in steps:
            for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
                txt = str(st.get(k) or "")
                if txt and leak_pat.search(txt):
                    leak_ok = False
                    break
        for o in objs:
            if o.get("type") == "quantity" and (o.get("value") is not None or o.get("exact") is not None):
                # Allowed only on internal non-student scene; ensure learner_text doesn't leak exact numeric answers
                pass
    checks["student_zero_answer_leak"] = leak_ok
    if not leak_ok:
        _fail("STUDENT_ANSWER_LEAK", "student_zero_answer_leak", "Final answer text leaked into pedagogical step prose.")

    # 11. witness_geometric_soundness
    witness_ok = True
    for o in objs:
        bw = o.get("bisector_witness")
        if isinstance(bw, dict) and not (bw.get("exact_bisector_perp") is True and bw.get("exact_equidistant") is True):
            witness_ok = False
            break
        dw = o.get("dihedral_ray_witness")
        if isinstance(dw, dict) and not (dw.get("edge_dot_zero") is True and dw.get("half_plane_pos") is True):
            witness_ok = False
            break
    checks["witness_geometric_soundness"] = witness_ok
    if not witness_ok:
        _fail("UNVERIFIED_WITNESS_GEOMETRY", "witness_geometric_soundness", "Emitted structural witness failed exact rational verification flags.")

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    passed = len(issues) == 0
    if strict and not passed:
        raise ValueError(f"STUDENT_PRESENTATION_VALIDATION_FAILED: {issues[0]['code']} - {issues[0]['detail']}")
    return {
        "valid": passed,
        "check_count": len(checks),
        "checks": checks,
        "issue_count": len(issues),
        "issues": issues,
        "overhead_ms": elapsed_ms,
    }
