# -*- coding: utf-8 -*-
"""Structure-driven progressive solid formation & educational Scene3D presentation helpers.

Strictly derives all progressive construction steps, geometric classifications (e.g. orthogonality,
pyramid vs tetrahedron vs prism/cuboid/cube, cone/cylinder/sphere), and textbook Vietnamese
verbalizations directly from exact coordinates, `S.Polyhedron` topology, and `frame.chart_metric`.
ZERO hardcoding by case ID, vertex labels, or sample IDs.
"""
from __future__ import annotations

from fractions import Fraction
import re
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S

from .graph import ConstructionProofGraph
from .objects import CurvedSolidWitness, _fmt_frac, vec3_to_rational_list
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


def append_missing_source_planes_and_collect_init_steps(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene_objs: list[dict[str, Any]],
    included_ids: set[str],
    names: dict[str, str],
) -> list[dict[str, Any]]:
    """Build ordered progressive GIVEN steps + any extra explicit source planes without dropping given invariants.

    Returns a list of step specs (`created_ids`, `focus_ids`, `action`, `formation_roles`, `learner_text`)
    whose cumulative union equals ALL initial `given` objects in `scene_objs`.
    """
    from .graph import _compute_birth_ranks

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
                "point": vec3_to_rational_list(pl_val.point),
                "normal": vec3_to_rational_list(pl_val.normal),
            })
            included_ids.add(pl_id)
            obj_map[pl_id] = scene_objs[-1]
            explicit_source_plane_ids.append(pl_id)

    # Refresh given init IDs
    given_objs = [o for o in scene_objs if o.get("origin") == "given"]
    all_given_ids = [o["id"] for o in given_objs]
    given_point_ids = [o["id"] for o in given_objs if o.get("type") == "point3"]
    given_seg_by_pair: dict[frozenset[str], str] = {}
    for o in given_objs:
        if o.get("type") == "segment3" and len(o.get("endpoint_ids") or ()) == 2:
            ep = o["endpoint_ids"]
            given_seg_by_pair[frozenset((str(ep[0]), str(ep[1])))] = o["id"]

    init_steps: list[dict[str, Any]] = []
    released: set[str] = set()

    def _add_step(*, ids: list[str], focus: list[str], action: str, roles: list[str], text: str) -> None:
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

            # Base polygon & base edge segments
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

            _add_step(
                ids=[*base_vids, *base_seg_ids, base_poly_id],
                focus=[*base_vids, base_poly_id],
                action="INIT",
                roles=["CONSTRUCT_BASE"],
                text=f"Dựng đáy {base_sym} là {topo['base_shape_vi']} theo giả thiết.",
            )

            # Altitude step ONLY if exact Gram metric proves perpendicularity!
            perp_bi = topo["perp_foot_index"]
            rem_base_indices = list(base_idx)
            if perp_bi is not None:
                foot_id = v_ids[perp_bi]
                foot_sym = _norm_disp(foot_id, names)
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
                    text=f"Từ {foot_sym} dựng đường cao {apex_sym}{foot_sym} vuông góc với mặt phẳng đáy ({base_sym}) xác định đỉnh {apex_sym}.",
                )
                rem_base_indices = [k for k in base_idx if k != perp_bi]

            lat_seg_ids: list[str] = []
            lat_syms: list[str] = []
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
                lat_syms.append(f"{apex_sym}{_norm_disp(b_id, names)}")

            _add_step(
                ids=[apex_id, *lat_seg_ids],
                focus=[apex_id, *lat_seg_ids],
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY"],
                text=(
                    f"Nối các cạnh bên {', '.join(lat_syms)}."
                    if perp_bi is not None
                    else f"Xác định đỉnh {apex_sym} và nối các cạnh bên {', '.join(lat_syms)} xuống các đỉnh đáy {base_sym}."
                ),
            )

            # Flush any remaining given dependencies of solid_main (e.g. auxiliary base center O) BEFORE closing solid
            solid_extra_deps: list[str] = []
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
                solid_extra_deps.append(oid)
            for dep in (obj_map["solid_main"].get("depends") or ()):
                _collect_sd(str(dep))
            if solid_extra_deps:
                pt_lbls = ", ".join(_norm_disp(x, names) for x in solid_extra_deps if obj_map[x].get("type") == "point3")
                _add_step(
                    ids=solid_extra_deps,
                    focus=solid_extra_deps,
                    action="CREATE",
                    roles=["CONSTRUCT_BASE"],
                    text=(
                        f"Xác định yếu tố phụ trợ {pt_lbls} trên hình theo giả thiết."
                        if pt_lbls
                        else "Xác định các yếu tố hình học bổ sung thuộc giả thiết trước khi khép khối."
                    ),
                )

            solid_name = f"{apex_sym}.{base_sym}"
            _add_step(
                ids=["solid_main"],
                focus=["solid_main", apex_id],
                action="CREATE",
                roles=["CLOSE_SOLID"],
                text=f"Hoàn thiện {topo['kind_vi']} {solid_name} ({len(poly.vertices)} đỉnh, {len(poly.faces)} mặt).",
            )

        elif topo is not None and topo["kind"] == "prism":
            v_ids = topo["vertex_ids"]
            bot_idx, top_idx = topo["bottom_indices"], topo["top_indices"]
            bot_vids = [v_ids[k] for k in bot_idx]
            top_vids = [v_ids[k] for k in top_idx]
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
                    bot_poly_id, bot_vids, [poly.vertices[k] for k in bot_idx],
                    label=f"Đáy dưới {bot_sym}", notation=bot_sym,
                    surface_role="BASE_REGION", formation_roles=["CONSTRUCT_BASE"],
                )
                scene_objs.append(bpo)
                included_ids.add(bot_poly_id)
                obj_map[bot_poly_id] = bpo

            _add_step(
                ids=[*bot_vids, *bot_seg_ids, bot_poly_id],
                focus=[*bot_vids, bot_poly_id],
                action="INIT",
                roles=["CONSTRUCT_BASE"],
                text=f"Dựng đáy dưới {bot_sym} ({topo['base_shape_vi']}).",
            )

            lat_seg_ids = []
            lat_syms = []
            for u_i, w_i in topo["lateral_pairs"]:
                u_id, w_id = v_ids[u_i], v_ids[w_i]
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
            _add_step(
                ids=[*top_vids, *lat_seg_ids],
                focus=[*top_vids, *lat_seg_ids],
                action="CREATE",
                roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"] if topo["is_right"] else ["CONSTRUCT_LATERAL_BOUNDARY"],
                text=f"Dựng các cạnh bên {', '.join(lat_syms)} ({dir_note}) xác định các đỉnh trên {', '.join(_norm_disp(x, names) for x in top_vids)}.",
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

            _add_step(
                ids=[*top_seg_ids, top_poly_id],
                focus=[top_poly_id],
                action="CREATE",
                roles=["CONSTRUCT_TRANSLATED_FACE"],
                text=f"Dựng đáy trên {top_sym} song song và bằng đáy dưới {bot_sym}.",
            )

            solid_extra_deps: list[str] = []
            seen_sd2: set[str] = set()
            def _collect_sd2(oid: str) -> None:
                if oid in seen_sd2 or oid == "solid_main" or oid in released:
                    return
                seen_sd2.add(oid)
                do = obj_map.get(oid)
                if do is None or do.get("origin") != "given":
                    return
                for sub in (do.get("depends") or ()):
                    _collect_sd2(str(sub))
                solid_extra_deps.append(oid)
            for dep in (obj_map["solid_main"].get("depends") or ()):
                _collect_sd2(str(dep))
            if solid_extra_deps:
                pt_lbls = ", ".join(_norm_disp(x, names) for x in solid_extra_deps if obj_map[x].get("type") == "point3")
                _add_step(
                    ids=solid_extra_deps,
                    focus=solid_extra_deps,
                    action="CREATE",
                    roles=["CONSTRUCT_BASE"],
                    text=(
                        f"Xác định yếu tố phụ trợ {pt_lbls} trên hình theo giả thiết."
                        if pt_lbls
                        else "Xác định các yếu tố hình học bổ sung thuộc giả thiết trước khi khép khối."
                    ),
                )

            _add_step(
                ids=["solid_main"],
                focus=["solid_main"],
                action="CREATE",
                roles=["CLOSE_SOLID"],
                text=f"Hoàn thiện {topo['kind_vi']} {bot_sym}.{top_sym} ({len(poly.vertices)} đỉnh, {len(poly.faces)} mặt).",
            )

    # ── Branch 2: Curved Solid Progressive Formation (Cone / Cylinder / Sphere) ──────────────────
    elif "csolid_main" in obj_map and obj_map["csolid_main"].get("origin") == "given":
        cs = obj_map["csolid_main"]
        c_kind = str(cs.get("curved_kind") or "cone")
        c_obj = proof_graph.objects.get("csolid_main")
        c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None

        # Resolve center and apex/top point IDs cleanly from coordinate match
        anchor_vec = c_wit.anchor if c_wit else None
        top_vec = c_wit.apex_or_top if c_wit else None
        center_id = next((pid for pid, pt in sorted(points_coords.items()) if anchor_vec is not None and pt == anchor_vec), None)
        top_id = next((pid for pid, pt in sorted(points_coords.items()) if top_vec is not None and pt == top_vec), None)
        ctr_sym = _norm_disp(center_id, names) if center_id else "O"
        top_sym = _norm_disp(top_id, names) if top_id else ("S" if c_kind == "cone" else "O′")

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
                "notation": f"(O)" if ctr_sym == "O" else f"({ctr_sym})",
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

        _add_step(
            ids=[x for x in (center_id, base_circle_id) if x],
            focus=[x for x in (center_id, base_circle_id) if x],
            action="INIT",
            roles=["CONSTRUCT_BASE"],
            text=(
                f"Xác định tâm {ctr_sym} và dựng đường tròn đáy dưới của hình trụ."
                if c_kind == "cylinder"
                else f"Xác định tâm {ctr_sym} và dựng đường tròn đáy của hình nón."
            ),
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

        _add_step(
            ids=top_step_ids,
            focus=top_step_ids,
            action="CREATE",
            roles=["CONSTRUCT_HEIGHT"],
            text=(
                f"Từ {ctr_sym} dựng trục {ctr_sym}{top_sym} vuông góc đáy, xác định tâm {top_sym} và đường tròn đáy trên."
                if c_kind == "cylinder"
                else f"Từ tâm đáy {ctr_sym} dựng trục vuông góc xác định đỉnh {top_sym} và chiều cao {top_sym}{ctr_sym}."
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
            )

        _add_step(
            ids=["csolid_main"],
            focus=["csolid_main"],
            action="CREATE",
            roles=["CLOSE_SOLID"],
            text=(
                f"Dựng mặt xung quanh hoàn thiện hình trụ có hai đáy tâm {ctr_sym} và {top_sym}."
                if c_kind == "cylinder"
                else f"Dựng mặt xung quanh hoàn thiện hình nón đỉnh {top_sym}, tâm đáy {ctr_sym}."
            ),
        )

    elif "sph_main" in obj_map and obj_map["sph_main"].get("origin") == "given":
        sph_centers = [x for x in given_point_ids if x in obj_map]
        if sph_centers:
            c_syms = ", ".join(_norm_disp(x, names) for x in sph_centers)
            _add_step(
                ids=sph_centers,
                focus=sph_centers,
                action="INIT",
                roles=["CONSTRUCT_BASE"],
                text=f"Xác định tâm {c_syms} của mặt cầu (S) trong không gian.",
            )
        sph_extra = [
            str(d) for d in (obj_map["sph_main"].get("depends") or ())
            if str(d) != "sph_main" and str(d) in obj_map and str(d) not in released
        ]
        if sph_extra:
            _add_step(
                ids=sph_extra,
                focus=sph_extra,
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY"],
                text="Xác định các điểm và đối tượng phụ thuộc trên mặt cầu theo giả thiết.",
            )
        _add_step(
            ids=["sph_main"],
            focus=["sph_main", *sph_centers],
            action="CREATE",
            roles=["CLOSE_SOLID"],
            text="Dựng mặt cầu (S) với bán kính xác định theo giả thiết.",
        )

    # Reveal any remaining GIVEN objects (explicit source planes like (Q)/(P), lines, segments)
    for pl_id in explicit_source_plane_ids:
        pl_sym = _norm_disp(pl_id, names)
        has_cone = "csolid_main" in obj_map and obj_map["csolid_main"].get("curved_kind") == "cone"
        _add_step(
            ids=[pl_id],
            focus=[pl_id],
            action="CREATE",
            roles=["CONSTRUCT_CUTTING_OBJECT"],
            text=(
                f"Xác định mặt phẳng {pl_sym} đi qua trục của hình nón theo giả thiết."
                if has_cone
                else f"Xác định mặt phẳng {pl_sym} theo giả thiết của đề bài."
            ),
        )

    leftover_given = [oid for oid in [o["id"] for o in scene_objs if o.get("origin") == "given"] if oid not in released]
    if leftover_given:
        # Check if leftover contains planes (like pl_P in sphere section or pl_Q if present in proof_graph)
        left_planes = [oid for oid in leftover_given if obj_map[oid].get("type") == "plane3"]
        other_left = [oid for oid in leftover_given if oid not in left_planes]
        if other_left:
            # First step must be INIT if init_steps is empty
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
                    else "Hoàn thiện các cạnh và yếu tố hình học xuất phát từ giả thiết đề bài."
                ),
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
                    f"Xác định mặt phẳng {pl_sym} của khối đa diện để phục vụ bước dựng tiếp theo."
                    if is_poly_face
                    else f"Dựng mặt phẳng cắt {pl_sym} theo giả thiết của đề bài."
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
    sph_obj = proof_graph.objects.get("sph_main")
    solid_obj = proof_graph.objects.get("solid_main")

    # Resolve circle section if any
    circ_ids = [oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "circle3"]
    circ_sym = disp(circ_ids[0]) if circ_ids else "đường tròn giao tuyến"
    # Resolve explicit cutting/axial planes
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
        ctr_id = next((oid for oid, o in sorted(proof_graph.objects.items()) if oid in ("I_sph", "ctr", "O") or oid.startswith(("I_", "ctr"))), None)
        ctr_s = disp(ctr_id) if ctr_id else "O"
        pl_ref = f" bởi mặt phẳng {cut_pls[0]}" if cut_pls else ""
        sph_s = disp("sph_main") if "sph_main" in proof_graph.objects else "(S)"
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
