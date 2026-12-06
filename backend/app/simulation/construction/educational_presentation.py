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


def _format_base_given_phrase(
    shape_vi: str,
    base_vids: list[str],
    base_pts: list[E.Vec3],
    chart: M.Metric,
    unit: str | None,
    names: dict[str, str],
) -> tuple[str, str]:
    """Build concise, source-grounded textbook description for a pyramid/prism base face."""
    base_sym = "".join(_norm_disp(x, names) for x in base_vids)
    n = len(base_pts)
    if n == 4:
        e01 = _edge_len_str(base_pts[0], base_pts[1], chart, unit)
        e12 = _edge_len_str(base_pts[1], base_pts[2], chart, unit)
        a_s = _norm_disp(base_vids[0], names)
        b_s = _norm_disp(base_vids[1], names)
        c_s = _norm_disp(base_vids[2], names)
        if shape_vi == "hình vuông":
            return (
                f"Dựng hình vuông {base_sym} cạnh {e01}.",
                f"Đặt hình vuông đáy {base_sym} cạnh {e01} làm mặt phẳng chuẩn để dựng hình.",
            )
        if shape_vi == "hình thoi":
            return (
                f"Dựng hình thoi {base_sym} cạnh {e01}.",
                f"Đặt hình thoi đáy {base_sym} cạnh {e01} theo giả thiết làm mặt phẳng gốc.",
            )
        if shape_vi == "hình chữ nhật":
            return (
                f"Dựng hình chữ nhật {base_sym} với {a_s}{b_s} = {e01}, {b_s}{c_s} = {e12}.",
                f"Đặt đáy chữ nhật {base_sym} với hai kích thước {a_s}{b_s} = {e01} và {b_s}{c_s} = {e12}.",
            )
        return (
            f"Dựng {shape_vi} {base_sym} với {a_s}{b_s} = {e01}, {b_s}{c_s} = {e12}.",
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
                    # Canonicalize leg order to match polygon order after vk
                    l1 = _edge_len_str(base_pts[k], base_pts[(k + 1) % 3], chart, unit)
                    l2 = _edge_len_str(base_pts[k], base_pts[(k - 1) % 3], chart, unit)
                    return (
                        f"Dựng tam giác {base_sym} vuông tại {vk}, {vk}{v1} = {l1} và {vk}{v2} = {l2}.",
                        f"Đặt tam giác đáy {base_sym} vuông tại {vk} với hai cạnh góc vuông {vk}{v1} = {l1}, {vk}{v2} = {l2}.",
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


def append_missing_source_planes_and_collect_init_steps(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene_objs: list[dict[str, Any]],
    included_ids: set[str],
    names: dict[str, str],
) -> list[dict[str, Any]]:
    """Build ordered progressive GIVEN steps + any extra explicit source planes without dropping given invariants.

    Returns a list of step specs (`created_ids`, `focus_ids`, `action`, `formation_roles`, `learner_text`,
    plus optional `pedagogical_subtitle` and `justification_text`) whose cumulative union equals ALL initial
    `given` objects in `scene_objs`.
    """
    obj_map = {o["id"]: o for o in scene_objs if o.get("id")}
    points_coords: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            points_coords[oid] = o.exact_value

    # Preserve explicitly stated source planes (e.g. axial plane pl_Q on cones, cutting plane pl_P on spheres)
    # while leaving internal polyhedron face candidate planes (`day_*`, `mat_*`, `pl_base`) hidden until needed.
    explicit_source_plane_ids: list[str] = []
    for pl_id, pl_val in sorted(frame.planes.items()):
        if pl_id.startswith(("day_", "mat_", "pl_base")):
            continue
        if pl_id not in included_ids and isinstance(pl_val, E.Plane3):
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
            explicit_source_plane_ids.append(pl_id)

    # Refresh given init IDs
    given_objs = [o for o in scene_objs if o.get("origin") == "given"]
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
                topo["base_shape_vi"], base_vids, base_pts, frame.chart_metric, frame.length_unit, names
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
                h_len = _edge_len_str(poly.vertices[apex_i], poly.vertices[perp_bi], frame.chart_metric, frame.length_unit)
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
                topo["base_shape_vi"], bot_vids, bot_pts, frame.chart_metric, frame.length_unit, names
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
            for u_i, w_i in topo["lateral_pairs"]:
                u_id, w_id = v_ids[u_i], v_ids[w_i]
                if not lat_len0:
                    lat_len0 = _edge_len_str(poly.vertices[u_i], poly.vertices[w_i], frame.chart_metric, frame.length_unit)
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
                lat_syms.append(f"{_norm_disp(u_id, names)}{_norm_disp(w_id, names)}")

            dir_note = "vuông góc với mặt đáy" if topo["is_right"] else "song song và bằng nhau"
            lat_dim_note = f", {lat_syms[0]} = {lat_len0}" if (lat_syms and lat_len0) else ""
            _add_step(
                ids=[*top_vids, *lat_seg_ids],
                focus=[*top_vids, *lat_seg_ids],
                action="CREATE",
                roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"] if topo["is_right"] else ["CONSTRUCT_LATERAL_BOUNDARY"],
                text=f"Dựng các cạnh bên {', '.join(lat_syms)} ({dir_note}{lat_dim_note}).",
                subtitle=f"Từ các đỉnh đáy dựng các cạnh bên bằng {lat_len0 or 'nhau'} xác định các đỉnh trên {', '.join(_norm_disp(x, names) for x in top_vids)}.",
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

        r_str = format_exact_length_sq(c_wit.radius_sq, frame.length_unit) if c_wit else ""
        h_sq = (
            _metric_norm_sq(top_vec - anchor_vec, frame.chart_metric)
            if (anchor_vec is not None and top_vec is not None)
            else (c_wit.height_sq if c_wit and c_wit.height_sq is not None else Fraction(0))
        )
        h_str = format_exact_length_sq(h_sq, frame.length_unit) if h_sq > 0 else ""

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

        # Any remaining given points/segments (e.g. rim points) before closing solid
        rem_curved_given = [x for x in [*given_point_ids, *(o["id"] for o in given_objs if o.get("type") == "segment3")] if x not in released]
        if rem_curved_given:
            _add_step(
                ids=rem_curved_given,
                focus=rem_curved_given,
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY"],
                text=f"Xác định điểm và đường sinh liên hệ trên {(_SOLID_DISPLAY_NAMES.get(c_kind, 'khối tròn xoay')).lower()} theo giả thiết.",
                subtitle="Đánh dấu các điểm thuộc đường tròn đáy và đường sinh phục vụ bước dựng tiếp theo.",
            )

        # Check explicit source planes containing cone axis for illustrative axial triangle (Workstreams C6, G2 #1)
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
        r_str = format_exact_length_sq(sph_wit.radius_sq, frame.length_unit) if sph_wit else ""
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

    leftover_given = [oid for oid in [o["id"] for o in scene_objs if o.get("origin") == "given"] if oid not in released]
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

    if cs_obj is not None and isinstance(cs_obj.exact_value, CurvedSolidWitness):
        ck = cs_obj.exact_value.kind
        kind_vi = _SOLID_DISPLAY_NAMES.get(ck, "khối tròn xoay").lower()
        pts = [oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "point3"]
        ctr = next((disp(p) for p in pts if proof_graph.objects[p].exact_value == cs_obj.exact_value.anchor), "O")
        top = next((disp(p) for p in pts if cs_obj.exact_value.apex_or_top is not None and proof_graph.objects[p].exact_value == cs_obj.exact_value.apex_or_top), "S" if ck == "cone" else "O′")

        if goal_kind == "curved_solid_volume":
            pl_note = f" và mặt phẳng {cut_pls[0]}" if cut_pls else ""
            if ck == "cone":
                return f"Quan sát đường tròn đáy tâm {ctr}, chiều cao {top}{ctr} của hình nón{pl_note} để tự suy luận thể tích."
            if ck == "cylinder":
                return f"Quan sát hai đáy tâm {ctr}, {top} và chiều cao {ctr}{top} của hình trụ{pl_note} để tự suy luận thể tích."
        if goal_kind == "curved_solid_lateral_area":
            return f"Quan sát bán kính đáy và đường sinh/chiều cao trên {kind_vi} tâm {ctr}, {top} để tự xác định diện tích xung quanh."
        if goal_kind == "curved_solid_surface_area":
            return f"Quan sát mặt xung quanh và các mặt đáy của {kind_vi} tâm {ctr}, {top} để tự xác định diện tích toàn phần."
        if goal_kind in ("curved_section_radius", "curved_section_area", "construct_curved_section"):
            pl_ref = f" mặt phẳng {cut_pls[0]}" if cut_pls else ""
            csec_obj = next((o for o in proof_graph.objects.values() if o.object_kind == "curved_section3"), None)
            if csec_obj and getattr(csec_obj.exact_value, "section_type", "") == "CIRCLE_PERP_AXIS":
                return f"Quan sát đường tròn thiết diện vuông góc trục của {kind_vi} do{pl_ref} tạo ra để suy luận đại lượng."
            return f"Quan sát thiết diện thu được khi cắt {kind_vi} tâm {ctr} bằng{pl_ref} để tự phân tích kích thước."

    if goal_kind.startswith(("circumscribed_sphere_", "inscribed_sphere_", "sphere_plane_", "curved_circumscribed_sphere_")):
        # Match actual sphere center coordinate against exact `point3` objects (Workstream G2 #3)
        sph_target = next(
            (
                o for oid, o in sorted(proof_graph.objects.items())
                if o.object_kind == "sphere3" and isinstance(o.exact_value, SphereWitness)
            ),
            None,
        )
        ctr_id: str | None = None
        if sph_target is not None:
            c_vec = sph_target.exact_value.center
            ctr_id = next(
                (
                    oid for oid, o in sorted(proof_graph.objects.items())
                    if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3) and o.exact_value == c_vec
                ),
                None,
            )
            if ctr_id is None:
                ctr_id = next(
                    (pid for pid, pv in sorted(frame.points.items()) if pv == c_vec),
                    None,
                )
        if ctr_id is None:
            ctr_id = next((oid for oid in sorted(proof_graph.objects) if oid in ("I_sph", "ctr", "O") or oid.startswith(("I_", "ctr"))), None)
        ctr_s = disp(ctr_id) if ctr_id else "O"
        pl_ref = f" bởi mặt phẳng {cut_pls[0]}" if cut_pls else ""
        sph_oid = next((oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "sphere3"), "sph_main")
        sph_s = disp(sph_oid) if sph_oid in proof_graph.objects else "(S)"
        if goal_kind.startswith("sphere_plane_"):
            return f"Quan sát đường tròn giao tuyến {circ_sym} tạo thành khi cắt mặt cầu {sph_s} tâm {ctr_s}{pl_ref} để tự xác định đại lượng."
        if goal_kind.startswith("inscribed_sphere_"):
            return f"Quan sát tâm nội tiếp {ctr_s} và mặt cầu nội tiếp {sph_s} tiếp xúc với các mặt của khối đa diện."
        return f"Quan sát tâm {ctr_s} và mặt cầu ngoại tiếp {sph_s} đi qua mọi đỉnh để tự suy luận bán kính và đại lượng mục tiêu."

    if goal_kind == "solid_volume" and solid_obj is not None and isinstance(solid_obj.exact_value, S.Polyhedron):
        pts_c = {oid: o.exact_value for oid, o in proof_graph.objects.items() if o.object_kind == "point3"}
        topo = _analyze_polyhedron_topology(solid_obj.exact_value, frame, pts_c, names)
        if topo and topo["kind"] == "pyramid":
            b_sym = "".join(disp(topo["vertex_ids"][k]) for k in topo["base_indices"])
            a_sym = disp(topo["vertex_ids"][topo["apex_index"]])
            return f"Quan sát {topo['base_shape_vi']} đáy {b_sym} và đường cao hạ từ đỉnh {a_sym} để tự tính thể tích khối {topo['kind_vi']}."
        if topo and topo["kind"] == "prism":
            b_sym = "".join(disp(topo["vertex_ids"][k]) for k in topo["bottom_indices"])
            return f"Quan sát mặt đáy {b_sym} và khoảng cách hai đáy của {topo['kind_vi']} để tự tính thể tích."

    return None
