# -*- coding: utf-8 -*-
"""Scene3D compatibility adapter (`construction-scene3d-bridge/4`) and presentation step auditor."""
from __future__ import annotations

import copy
import heapq
import math
import re
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S
from app.simulation.geometry_functions import certificates, construction_continuity

from . import PRESENTATION_VALIDATOR_VERSION, SCENE3D_BRIDGE_VERSION


def _canonical_edge_id(
    solid_id: str, vertex_ids: list[str], ia: int, ib: int
) -> str:
    """Machine edge id ordered by the solid's stable vertex ordinal."""
    a, b = (ia, ib) if ia <= ib else (ib, ia)
    return f"{solid_id}::edge:{vertex_ids[a]}-{vertex_ids[b]}"


def _coordinate_hash(coordinate: list[str]) -> str:
    """Stable hash of exact rational spellings, used only by legacy payloads."""
    value = 1469598103934665603
    for byte in "|".join(coordinate).encode("utf-8"):
        value ^= byte
        value = (value * 1099511628211) & ((1 << 64) - 1)
    return f"{value:016x}"


def _attach_topology(
    objects: list[dict[str, Any]],
    doan_tren_canh: dict[str, dict[str, Any]] | None = None,
) -> None:
    """Local dict-only topology pass matching scene3d.py without violating test_scene3d's one-way import rule."""
    solids: dict[str, dict[str, Any]] = {}
    edge_ids_by_solid: dict[str, dict[frozenset[str], str]] = {}
    for obj in objects:
        if obj.get("type") != "solid":
            continue
        vertex_ids = obj.get("vertex_ids") or []
        vertices = obj.get("vertices") or []
        faces = obj.get("faces") or []
        if len(vertex_ids) != len(vertices):
            continue
        ownership: dict[tuple[int, int], dict[str, Any]] = {}
        surfaces: list[dict[str, Any]] = []
        for face_index, face in enumerate(faces):
            if len(face) < 3 or any(
                not isinstance(index, int) or index < 0 or index >= len(vertex_ids)
                for index in face
            ):
                continue
            boundary: list[str] = []
            surface_id = f"{obj['id']}::face:{face_index}"
            for index, ia in enumerate(face):
                ib = face[(index + 1) % len(face)]
                key = (ia, ib) if ia <= ib else (ib, ia)
                edge_id = _canonical_edge_id(obj["id"], vertex_ids, ia, ib)
                boundary.append(edge_id)
                edge = ownership.setdefault(key, {
                    "edge_id": edge_id,
                    "endpoint_ids": [vertex_ids[key[0]], vertex_ids[key[1]]],
                    "adjacent_surface_ids": [],
                })
                edge["adjacent_surface_ids"].append(surface_id)
            surfaces.append({
                "surface_id": surface_id,
                "vertex_indices": list(face),
                "boundary_edge_ids": boundary,
                "surface_role": "SOLID_FACE",
                "occludes_edges": True,
            })
        obj["edge_ownership"] = list(ownership.values())
        obj["surfaces"] = surfaces
        solids[obj["id"]] = obj
        edge_ids_by_solid[obj["id"]] = {
            frozenset(edge["endpoint_ids"]): edge["edge_id"]
            for edge in ownership.values()
        }

    for obj in objects:
        kind = obj.get("type")
        if kind == "solid":
            continue
        obj["occludes_edges"] = False
        if kind == "plane3":
            if not obj.get("surface_role"):
                dgrp = obj.get("display_group") or ()
                froles = obj.get("formation_roles") or ()
                oid_s = str(obj.get("id") or "")
                is_non_cutting = (
                    obj.get("origin") == "given"
                    or obj.get("coincides_with_solid_face") is True
                    or "face_plane_ref" in dgrp
                    or "auxiliary" in dgrp
                    or "CONSTRUCT_AUXILIARY_GEOMETRY" in froles
                    or oid_s.startswith(("bis_", "mp_tt_"))
                )
                if not is_non_cutting:
                    obj["surface_role"] = "CUTTING_PLANE"
        elif kind == "section":
            if not obj.get("surface_role"):
                obj["surface_role"] = "SECTION_REGION"
            polygon = obj.get("polygon") or []
            sources = obj.get("vertex_sources") or []
            parent = solids.get(obj.get("parent"))
            vertex_ids = (parent or {}).get("vertex_ids") or []
            edge_map = edge_ids_by_solid.get(obj.get("parent"), {})
            endpoints: list[dict[str, Any]] = []
            diagnostics: list[str] = []
            for ordinal, coordinate in enumerate(polygon):
                source = sources[ordinal] if ordinal < len(sources) else {}
                entity_id = None
                if source.get("kind") == "SOLID_VERTEX":
                    index = source.get("solid_vertex_index")
                    if isinstance(index, int) and 0 <= index < len(vertex_ids):
                        entity_id = vertex_ids[index]
                elif source.get("kind") == "SOLID_EDGE_INTERSECTION":
                    indices = source.get("solid_edge_vertex_indices") or []
                    if len(indices) == 2 and all(
                        isinstance(index, int) and 0 <= index < len(vertex_ids)
                        for index in indices
                    ):
                        solid_edge_id = edge_map.get(frozenset((
                            vertex_ids[indices[0]], vertex_ids[indices[1]],
                        )))
                        if solid_edge_id:
                            entity_id = f"section:{obj['id']}:point:on:{solid_edge_id}"
                fallback = entity_id is None
                coordinate_hash = _coordinate_hash(coordinate)
                if fallback:
                    entity_id = f"section:{obj['id']}:anonymous:{coordinate_hash}"
                    diagnostics.append("ANONYMOUS_SECTION_ENDPOINT_ID_FALLBACK")
                endpoints.append({
                    "entity_id": entity_id,
                    "section_vertex_ordinal": ordinal,
                    "provenance_kind": source.get("kind") or "LEGACY_COORDINATE",
                    "coordinate_hash": coordinate_hash,
                    "anonymous_coordinate_fallback": fallback,
                })
            obj["endpoint_entities"] = endpoints
            obj["identity_diagnostics"] = sorted(set(diagnostics))
            boundary: list[str] = []
            edge_hashes: dict[str, str] = {}
            for ordinal in range(len(endpoints)):
                other = (ordinal + 1) % len(endpoints)
                first, second = (ordinal, other) if ordinal <= other else (other, ordinal)
                edge_id = (
                    f"section:{obj['id']}:edge:"
                    f"{endpoints[first]['entity_id']}:{endpoints[second]['entity_id']}"
                )
                coordinate_hash = ":".join(sorted((
                    endpoints[first]["coordinate_hash"],
                    endpoints[second]["coordinate_hash"],
                )))
                if edge_id in edge_hashes and edge_hashes[edge_id] != coordinate_hash:
                    raise ValueError("SECTION_EDGE_IDENTITY_DRIFT")
                edge_hashes[edge_id] = coordinate_hash
                boundary.append(edge_id)
            obj["boundary_edge_ids"] = boundary
            obj["section_edge_coordinate_hashes"] = edge_hashes
        elif kind == "polygon3":
            parent = obj.get("parent")
            vertex_ids = obj.get("vertex_ids") or []
            edge_map = edge_ids_by_solid.get(parent, {})
            boundary = []
            if len(vertex_ids) >= 3:
                boundary = [
                    edge_map.get(frozenset((vertex_ids[i], vertex_ids[(i + 1) % len(vertex_ids)])))
                    for i in range(len(vertex_ids))
                ]
            if boundary and all(boundary):
                obj["surface_role"] = "BASE_REGION"
                obj["boundary_edge_ids"] = boundary
            else:
                obj["surface_role"] = "AUXILIARY_SURFACE"
        elif kind == "segment3":
            key = frozenset(obj.get("endpoint_ids") or ())
            owned = [edges[key] for edges in edge_ids_by_solid.values() if key in edges]
            if len(key) == 2 and owned:
                obj["boundary_edge_ids"] = owned
            elif (tren := (doan_tren_canh or {}).get(obj.get("id"))) and (
                    edge_id := edge_ids_by_solid.get(tren["solid"], {}).get(frozenset(tren["edge"]))):
                obj["boundary_edge_ids"] = [edge_id]
                obj["edge_span"] = {"edge_id": edge_id, "t0": tren["t0"], "t1": tren["t1"]}
from .educational_presentation import (
    _exact_frac_sqrt,
    _metric_dot,
    _metric_norm_sq,
    _norm_disp,
    append_missing_source_planes_and_collect_init_steps,
    build_line_line_angle_witness,
    build_line_plane_angle_witness,
    build_plane_angle_witness,
    classify_and_attach_point_provenance,
    classify_circle_section_points,
    classify_point_necessity,
    collect_solid_boundary_plane_keys,
    compute_sphere_great_circle_normal,
    describe_curved_or_solid_goal_observation,
    detect_cone_circumsphere_bisector_witness,
    detect_cylinder_chord_perp_witness,
    detect_dihedral_linear_angle_witness,
    detect_perp_face_altitude_witness,
    detect_reused_foot_perp_witness,
    detect_right_triangle_hypotenuse_midpoint,
    _ensure_segments,
    normalize_three_tier_step_copy,
    plane_spanning_triple,
    resolve_effective_display_length_unit,
    validate_student_presentation_output,
)
from .graph import (
    ConstructionProofGraph,
    PresentationStepGraph,
    classify_polyhedron_shape,
    derive_section_constituents,
    graph_sha256,
    learner_display_names,
    polyhedron_vertex_ids,
    presentation_sha256,
)
from .objects import (
    Circle3Witness,
    ConstructionObject,
    CurvedSectionWitness,
    CurvedSolidWitness,
    _fmt_frac,
    canonical_plane_key,
    vec3_to_rational_list,
)
from .state import InitialGeometryFrame
from .verifier import VerificationReport, verify_full_proof_and_scene

_INTERNAL_LEAK_TOKENS = ("VERIFIED", "UNVERIFIED", "node_id", "schema_version", "n_step_", "n_goal_", "op.")
_SPHERE_RADIUS_WITNESS_PRODUCERS = frozenset({
    "circumscribed_sphere_radius_witness",
    "inscribed_sphere_tangent_witness",
    "sphere_rim_contact_witness",
})


def _apply_learner_names(scene: dict[str, Any], names: dict[str, str]) -> None:
    """Display fields + learner text get `graph.learner_display_names`; `id`, `reference`, edges and step id lists keep
    machine ids (entity id ≠ display label)."""
    if not names:
        return
    # Prime-aware boundaries: `\b` cannot close after the prime of a vertex id ("ln_A_A' và BD"), so `\b…\b` left every
    # line through a primed vertex as a raw machine id in learner text (run local-first-cutover-acceptance, Tier E).
    pat = re.compile(r"(?<![\w'′])(" + "|".join(re.escape(k) for k in sorted(names, key=len, reverse=True)) + r")(?![\w'′])")
    sub = lambda t: pat.sub(lambda m: names[m.group(1)], t) if isinstance(t, str) else t  # noqa: E731
    for o in scene["objects"]:
        if o["id"] in names:
            old = o.get("label")
            new_sym = names[o["id"]]
            if o.get("type") in ("circle3",) and new_sym.startswith("("):
                o["label"] = f"Đường tròn giao tuyến {new_sym}"
                o["display_label"] = o["notation"] = new_sym
            elif o.get("type") in ("curved_solid", "solid", "sphere3"):
                o["label"] = new_sym
                o["display_label"] = new_sym
                if o.get("notation") in (o["id"], old) or (isinstance(o.get("notation"), str) and ("_" in o["notation"] or "Khối cone" in o["notation"])):
                    o["notation"] = new_sym
            else:
                o["label"] = o["display_label"] = o["notation"] = new_sym
            if o.get("role") == old or (isinstance(o.get("role"), str) and o["id"] in o["role"]):
                o["role"] = o["label"]
        o["role"] = sub(o.get("role"))
        for lk in ("label", "display_label", "notation"):
            if isinstance(o.get(lk), str):
                cleaned_v = sub(o[lk])
                cleaned_v = re.sub(r"\bKhối\s+(?:cone|cylinder|frustum|ball)\s+", "", cleaned_v, flags=re.IGNORECASE).strip()
                o[lk] = cleaned_v
    for e in scene["events"]:
        e["learner_text"], e["explanation"] = sub(e.get("learner_text")), sub(e.get("explanation"))
        if isinstance(e.get("pedagogical_subtitle"), str):
            e["pedagogical_subtitle"] = sub(e["pedagogical_subtitle"])
        if isinstance(e.get("justification_text"), str):
            e["justification_text"] = sub(e["justification_text"])
    for s in scene["formation"]["steps"]:
        s["learner_text"] = sub(s.get("learner_text"))
        if isinstance(s.get("pedagogical_subtitle"), str):
            s["pedagogical_subtitle"] = sub(s["pedagogical_subtitle"])
        if isinstance(s.get("justification_text"), str):
            s["justification_text"] = sub(s["justification_text"])
        ssum = s.get("step_summary")
        if isinstance(ssum, dict):
            for sk in ("what", "result"):
                if isinstance(ssum.get(sk), str):
                    ssum[sk] = sub(ssum[sk])
            if isinstance(ssum.get("inputs"), list):
                ssum["inputs"] = [sub(x) if isinstance(x, str) else x for x in ssum["inputs"]]


def _resolve_causal_point_id(
    target_pt: list[str],
    points_rat_map: dict[str, list[Any]],
    coord_to_pid: dict[tuple[str, ...], str] | None = None,
    *,
    prefer_ids: tuple[str, ...] = (),
    avail_point_ids: set[str] | frozenset[str] | None = None,
) -> str | None:
    target_t = tuple(target_pt)
    for pid in prefer_ids:
        if avail_point_ids is not None and pid not in avail_point_ids:
            continue
        coords = points_rat_map.get(pid)
        if coords is not None and [str(x) for x in coords] == list(target_t):
            return pid
    if coord_to_pid is not None:
        oid = coord_to_pid.get(target_t)
        if oid is not None and (avail_point_ids is None or oid in avail_point_ids):
            return oid
    for oid, coords in sorted(points_rat_map.items()):
        if avail_point_ids is not None and oid not in avail_point_ids:
            continue
        if [str(x) for x in coords] == list(target_t):
            return oid
    return None


def _collect_uncreated_deps_topo(
    seed_ids: list[str],
    obj_map: dict[str, dict[str, Any]],
    seen_created: set[str],
    deferred_ids: set[str] | frozenset[str] = frozenset(),
) -> list[str]:
    """Collect reachable uncreated visual dependencies in strict topological order."""
    first_idx: dict[str, int] = {}
    traversed: set[str] = set()
    stack: list[str] = [str(s) for s in seed_ids if s]
    # Preserve seed discovery order during non-recursive DFS traversal
    queue_bfs: list[str] = list(stack)
    idx_walk = 0
    while idx_walk < len(queue_bfs):
        cur = queue_bfs[idx_walk]
        idx_walk += 1
        if not cur or cur in traversed or cur not in obj_map:
            continue
        if cur in seen_created or cur in deferred_ids:
            continue
        traversed.add(cur)
        o_cur = obj_map[cur]
        if o_cur.get("type") != "quantity" and cur not in first_idx:
            first_idx[cur] = len(first_idx)
        for dep in o_cur.get("depends") or ():
            d_str = str(dep)
            if d_str and d_str not in traversed:
                queue_bfs.append(d_str)

    if not first_idx:
        return []

    def _type_rank(oid: str) -> int:
        tp = obj_map[oid].get("type")
        return 0 if tp == "point3" else 1 if tp == "segment3" else 2

    indeg: dict[str, int] = {}
    children: dict[str, list[str]] = {u: [] for u in first_idx}
    for u in first_idx:
        deps_u = {
            str(d)
            for d in (obj_map[u].get("depends") or ())
            if str(d) in first_idx and str(d) != u
        }
        indeg[u] = len(deps_u)
        for d in deps_u:
            children[d].append(u)

    ready: list[tuple[int, int, str]] = [
        (_type_rank(u), first_idx[u], u) for u, deg in indeg.items() if deg == 0
    ]
    heapq.heapify(ready)
    ordered: list[str] = []
    while ready:
        _, _, u = heapq.heappop(ready)
        ordered.append(u)
        for ch in children[u]:
            indeg[ch] -= 1
            if indeg[ch] == 0:
                heapq.heappush(ready, (_type_rank(ch), first_idx[ch], ch))

    if len(ordered) < len(first_idx):
        emitted = set(ordered)
        rem = [u for u in first_idx if u not in emitted]
        rem.sort(key=lambda u: (_type_rank(u), first_idx[u]))
        ordered.extend(rem)
    return ordered


def _scene_object_from_construction_obj(
    obj: ConstructionObject,
    proof_graph: ConstructionProofGraph,
    points_rat_map: dict[str, list[Any]],
    chart_metric: M.Metric | None = None,
    *,
    _node_map: dict[str, Any] | None = None,
    _coord_to_pid: dict[tuple[str, ...], str] | None = None,
    avail_point_ids: set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    nid = obj.supporting_node_id
    nmap = _node_map if _node_map is not None else proof_graph.node_map()
    node = nmap.get(nid) if nid else None
    is_given = obj.origin == "GIVEN_OBJECT"
    deps = list(node.input_object_ids) if node is not None else []
    direct_pt_prefer = tuple(
        dict.fromkeys([
            *(str(x) for x in (node.input_object_ids if node is not None else ())),
            *(str(x) for x in (node.output_objects if node is not None else ())),
        ])
    )
    producer = None if is_given else (node.producing_operation_id if node else "dynamic_planner")
    goal_target_witness_ids = {
        str(oid)
        for gn in proof_graph.nodes
        if gn.node_type == "GOAL"
        and str((gn.geometry_context or {}).get("goal_kind") or "") in (
            "distance_point_plane",
            "distance_point_line",
            "distance_skew_lines",
            "distance_line_plane",
            "distance_planes",
        )
        for oid in (*getattr(gn, "input_object_ids", ()), *getattr(gn, "object_refs", ()))
    }
    has_skew_dist_goal = any(
        gn.node_type == "GOAL"
        and str((gn.geometry_context or {}).get("goal_kind") or "") == "distance_skew_lines"
        for gn in proof_graph.nodes
    )
    is_target_distance_witness = (
        not is_given
        and obj.object_kind == "segment3"
        and (
            (
                producer in ("op.project_point_to_plane", "op.project_point_to_line", "op.common_perpendicular_skew_lines")
                and obj.object_id in goal_target_witness_ids
            )
            or (producer == "op.common_perpendicular_skew_lines" and has_skew_dist_goal)
        )
    )
    display_group = (
        ["given"]
        if is_given
        else (
            ["construction", "target", "distance_witness"]
            if is_target_distance_witness
            else (["auxiliary"] if obj.origin == "AUXILIARY_CONSTRUCTION" else ["construction"])
        )
    )
    base: dict[str, Any] = {
        "id": obj.object_id,
        "label": obj.label,
        "notation": obj.object_id if obj.object_kind == "point3" else obj.label,
        "reference": obj.object_id,
        "role": (node.scene3d_render_hints.get("learner_text") if node else None) or obj.label,
        "display_label": obj.label,
        "type": obj.object_kind if obj.object_kind != "relation" else "quantity",
        "origin": "given" if is_given else "derived",
        "producer": producer,
        "depends": [d for d in deps if d in proof_graph.objects and d != obj.object_id],
        "dependency_edges": [{"source_id": d, "relation": "construction"} for d in deps if d in proof_graph.objects and d != obj.object_id],
        "display_group": display_group,
        **({"formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"]} if (not is_given and obj.origin == "AUXILIARY_CONSTRUCTION" and obj.object_kind in ("plane3", "line3")) else {}),
        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
        "source": {
            "provenance": obj.origin,
            "proof_node_id": nid,
            "producing_operation_id": producer,
        },
        "computational_depends": [d for d in deps if d in proof_graph.objects and d != obj.object_id],
        "visible_prerequisites": [d for d in deps if d in proof_graph.objects and d != obj.object_id],
    }

    val = obj.exact_value
    # Scene3D contract (`scene3d-semantic-policy.isIntersectionLineOrSegment`): a derived line with ≥ 2 plane `depends` IS a
    # plane–plane intersection and must lie in both. A dihedral linear-angle ray is computed FROM both planes but lies in
    # ONE: keep in `depends` only the planes that contain it (exact incidence); `computational_depends` keeps every input.
    if not is_given and isinstance(val, (E.Line3, E.Segment3)):
        plane_deps = [d for d in base["depends"] if isinstance(proof_graph.objects[d].exact_value, E.Plane3)]
        if len(plane_deps) >= 2:
            on = (lambda pl: pl.signed_eval(val.point) == 0 and pl.signed_eval(val.point + val.direction) == 0) if isinstance(val, E.Line3) \
                else (lambda pl: pl.signed_eval(val.point_a) == 0 and pl.signed_eval(val.point_b) == 0)
            drop = {d for d in plane_deps if not on(proof_graph.objects[d].exact_value)}
            if drop:
                base["depends"] = [d for d in base["depends"] if d not in drop]
                base["dependency_edges"] = [e for e in base["dependency_edges"] if e["source_id"] not in drop]
                base["visible_prerequisites"] = [d for d in base["visible_prerequisites"] if d not in drop]
    if obj.object_kind == "point3" and isinstance(val, E.Vec3):
        base["render"] = "point_marker"
        base["xyz"] = vec3_to_rational_list(val)
    elif obj.object_kind == "segment3" and isinstance(val, E.Segment3):
        base["render"] = "segment"
        base["point_a"] = vec3_to_rational_list(val.point_a)
        base["point_b"] = vec3_to_rational_list(val.point_b)
        base["endpoints"] = [base["point_a"], base["point_b"]]
        ep_ids: list[str] = []
        for target_pt in (base["point_a"], base["point_b"]):
            oid = _resolve_causal_point_id(
                target_pt,
                points_rat_map,
                _coord_to_pid,
                prefer_ids=direct_pt_prefer,
                avail_point_ids=avail_point_ids,
            )
            if oid is not None:
                ep_ids.append(oid)
                if oid not in base["depends"]:
                    base["depends"].append(oid)
        if len(ep_ids) == 2 and ep_ids[0] != ep_ids[1]:
            base["endpoint_ids"] = ep_ids
    elif obj.object_kind == "line3" and isinstance(val, E.Line3):
        base["render"] = "line"
        base["point"] = vec3_to_rational_list(val.point)
        base["direction"] = vec3_to_rational_list(val.direction)
    elif obj.object_kind == "plane3" and isinstance(val, E.Plane3):
        base["render"] = "surface"
        base["point"] = vec3_to_rational_list(val.point)
        base["normal"] = vec3_to_rational_list(val.normal)
    elif obj.object_kind == "solid" and isinstance(val, S.Polyhedron):
        base["render"] = "mesh"
        v_ids = list(obj.metadata.get("vertex_ids") or ())
        base["vertices"] = [vec3_to_rational_list(v) for v in val.vertices]
        def _coords_match(vid: str, vec: E.Vec3) -> bool:
            c = points_rat_map.get(vid)
            return c is not None and len(c) == 3 and c[0] == vec.x and c[1] == vec.y and c[2] == vec.z
        if len(v_ids) == len(val.vertices) and all(_coords_match(vid, val.vertices[i]) for i, vid in enumerate(v_ids)):
            base["vertex_ids"] = v_ids
        else:
            matched_vids: list[str] = []
            for v in val.vertices:
                vr = vec3_to_rational_list(v)
                pid = _resolve_causal_point_id(
                    vr,
                    points_rat_map,
                    _coord_to_pid,
                    prefer_ids=tuple(v_ids) + direct_pt_prefer,
                    avail_point_ids=avail_point_ids,
                )
                if pid is not None:
                    matched_vids.append(pid)
            base["vertex_ids"] = (
                matched_vids
                if len(matched_vids) == len(val.vertices)
                else (v_ids or [oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "point3" and o.origin == "GIVEN_OBJECT"][:len(val.vertices)])
            )
        base["faces"] = [list(f) for f in val.faces]
        base["depends"] = [vid for vid in base["vertex_ids"] if vid in points_rat_map]
        base["shape_class"], _ = classify_polyhedron_shape(val)
        base["formation_requirements"] = ["CONSTRUCT_BASE", "CONSTRUCT_LATERAL_BOUNDARY", "CLOSE_SOLID"]
    elif obj.object_kind == "section" and isinstance(val, S.Section):
        base["render"] = "polygon"
        base["polygon"] = [vec3_to_rational_list(v) for v in val.polygon]
        base["closed"] = True
        base["steps"] = [
            {
                "face_index": st.face_index,
                "a": vec3_to_rational_list(st.a),
                "b": vec3_to_rational_list(st.b),
            }
            for st in (val.steps or ())
        ]
        base["vertex_sources"] = [
            {
                "kind": vs.kind,
                "solid_vertex_index": vs.solid_vertex_index,
                "solid_edge_vertex_indices": (
                    list(vs.solid_edge_vertex_indices)
                    if vs.solid_edge_vertex_indices is not None
                    else None
                ),
            }
            for vs in (val.vertex_sources or ())
        ]
        base["shape_class"] = "SECTION_POLYGON"
        base["formation_requirements"] = ["CUT_SOLID", "CLOSE_SECTION"]
        if "solid_main" in proof_graph.objects and "solid_main" not in base["depends"]:
            base["depends"].append("solid_main")
    elif obj.object_kind == "sphere3" and hasattr(val, "center") and hasattr(val, "radius_sq"):
        base["type"] = "curved_solid"
        base["render"] = "curved_solid"
        base["curved_kind"] = "ball"
        base["curved_part"] = "ball"
        base["sphere_kind"] = getattr(val, "sphere_kind", "circumscribed")
        base["anchor"] = vec3_to_rational_list(val.center)
        base["apex_or_top"] = None
        base["rim_point"] = vec3_to_rational_list(val.rim_point)
        base["radius_sq"] = _fmt_frac(val.radius_sq)
        base["height_sq"] = "0"
        base["occludes_edges"] = False
        base["formation_requirements"] = ["CLOSE_SOLID"]
        center_pid = _resolve_causal_point_id(
            base["anchor"],
            points_rat_map,
            _coord_to_pid,
            prefer_ids=direct_pt_prefer,
            avail_point_ids=avail_point_ids,
        )
        if center_pid and center_pid not in base["depends"]:
            base["depends"].append(center_pid)
        if "solid_main" in proof_graph.objects and "solid_main" not in base["depends"]:
            base["depends"].append("solid_main")
        base["depends"] = list(dict.fromkeys(base["depends"]))
    elif obj.object_kind == "circle3" and isinstance(val, Circle3Witness):
        base["type"] = "circle3"
        base["render"] = "circle"
        base["center"] = vec3_to_rational_list(val.center)
        base["normal"] = vec3_to_rational_list(val.normal)
        base["radius_sq"] = _fmt_frac(val.radius_sq)
        base["shape_class"] = "SPHERE_PLANE_CIRCLE"
    elif obj.object_kind == "curved_solid3" and isinstance(val, CurvedSolidWitness):
        base["type"] = "curved_solid"
        base["render"] = "curved_solid"
        base["curved_kind"] = val.kind
        base["curved_part"] = val.kind
        base["anchor"] = vec3_to_rational_list(val.anchor)
        base["apex_or_top"] = vec3_to_rational_list(val.apex_or_top) if val.apex_or_top is not None else None
        base["rim_point"] = None
        base["radius_sq"] = _fmt_frac(val.radius_sq)
        if val.apex_or_top is not None:
            with M.using(chart_metric):
                base["height_sq"] = _fmt_frac(MS.distance_sq(val.anchor, val.apex_or_top))
        else:
            base["height_sq"] = _fmt_frac(val.height_sq or Fraction(0))
    elif obj.object_kind == "curved_section3" and isinstance(val, CurvedSectionWitness):
        base["solid_kind"] = val.solid_kind
        base["section_type"] = val.section_type
        if (
            val.section_type == "CIRCLE_PERP_AXIS"
            and val.center is not None
            and val.normal is not None
            and val.radius_sq is not None
        ):
            base["type"] = "circle3"
            base["render"] = "circle"
            base["surface_role"] = "SECTION_REGION"
            base["center"] = vec3_to_rational_list(val.center)
            base["normal"] = vec3_to_rational_list(val.normal)
            base["radius_sq"] = _fmt_frac(val.radius_sq)
        elif (
            val.section_type == "ELLIPSE_OBLIQUE_INTERIOR"
            and val.center is not None
            and val.normal is not None
            and val.major_dir is not None
            and val.minor_dir is not None
            and val.semi_major_sq is not None
            and val.semi_minor_sq is not None
        ):
            base["type"] = "ellipse3"
            base["render"] = "ellipse"
            base["surface_role"] = "SECTION_REGION"
            base["center"] = vec3_to_rational_list(val.center)
            base["normal"] = vec3_to_rational_list(val.normal)
            base["major_dir"] = vec3_to_rational_list(val.major_dir)
            base["minor_dir"] = vec3_to_rational_list(val.minor_dir)
            base["semi_major_sq"] = _fmt_frac(val.semi_major_sq)
            base["semi_minor_sq"] = _fmt_frac(val.semi_minor_sq)
        elif val.polygon_vertices is not None and len(val.polygon_vertices) >= 3:
            base["type"] = "section"
            base["render"] = "polygon"
            base["surface_role"] = "SECTION_REGION"
            base["polygon"] = [vec3_to_rational_list(v) for v in val.polygon_vertices]
            base["closed"] = True
            base["steps"] = []
            base["vertex_sources"] = []
            base["shape_class"] = "SECTION_POLYGON"
        else:
            base["type"] = "polygon3"
            base["render"] = "non_visual"
            base["vertices"] = []
            base["vertex_ids"] = None
            if (
                val.half_chord_sq is not None
                and val.chord_midpoint is not None
                and val.chord_dir is not None
            ):
                base["exact_radical_witness"] = {
                    "chord_midpoint": vec3_to_rational_list(val.chord_midpoint),
                    "apex_or_top_foot": vec3_to_rational_list(val.apex_or_top_foot) if val.apex_or_top_foot is not None else None,
                    "chord_dir": vec3_to_rational_list(val.chord_dir),
                    "half_chord_sq": _fmt_frac(val.half_chord_sq),
                    "algebraic_field": f"Q(sqrt({_fmt_frac(val.half_chord_sq)}))",
                }
                if val.half_chord_sq > 0:
                    d_len_sq = float(val.chord_dir.norm_sq())
                    scale = math.sqrt(float(val.half_chord_sq) / d_len_sq) if d_len_sq > 0 else 0.0
                    mx, my, mz = float(val.chord_midpoint.x), float(val.chord_midpoint.y), float(val.chord_midpoint.z)
                    dx, dy, dz = float(val.chord_dir.x) * scale, float(val.chord_dir.y) * scale, float(val.chord_dir.z) * scale
                    p_minus = [round(mx - dx, 6), round(my - dy, 6), round(mz - dz, 6)]
                    p_plus = [round(mx + dx, 6), round(my + dy, 6), round(mz + dz, 6)]
                    approx_poly = (
                        [[round(float(val.apex_or_top_foot.x), 6), round(float(val.apex_or_top_foot.y), 6), round(float(val.apex_or_top_foot.z), 6)], p_minus, p_plus]
                        if val.apex_or_top_foot is not None
                        else [p_minus, p_plus]
                    )
                    base["certified_render_approximation"] = {
                        "render_only_approximate": True,
                        "derived_from_exact_witness": True,
                        "endpoints_approx": [p_minus, p_plus],
                        "polygon_approx": approx_poly,
                    }
        if val.area_sq is not None:
            base["area_sq"] = _fmt_frac(val.area_sq)
    elif obj.object_kind == "quantity":
        base["render"] = "readout"
        ex = val if isinstance(val, dict) else {"text": str(val), "coef": str(val), "dim": 0, "unit": ""}
        if ex.get("mode") == "witness_only":
            base["illustrative_only"] = True
            base["numeric_answer_determined"] = False
            base["witness_only"] = True
        else:
            base["value"] = str(ex.get("text") or ex.get("coef") or "")
            base["exact"] = dict(ex)
    else:
        base["render"] = "non_visual"
    return base


def _semantic_annotation_kind(goal_kind: str) -> str:
    """Map goal_kind to spoiler-free student annotation kind."""
    gk = str(goal_kind or "").strip()
    if gk in ("angle_line_plane", "angle_lines", "angle_line_line", "angle_plane_plane", "dihedral_angle"):
        return "angle"
    if gk in ("distance_point_plane", "distance_point_line", "distance_skew_lines", "distance_planes", "distance_line_plane", "segment_length"):
        return "distance"
    if "section" in gk or gk == "polygon_area":
        return "section"
    if "radius" in gk:
        return "radius"
    if "volume" in gk or gk == "frustum_volume":
        return "volume"
    if "area" in gk:
        return "area"
    return "quantity"


def _coalesce_step_windows(step_indices: list[int] | set[int]) -> list[list[int]]:
    """Collapse sorted step indices into disjoint closed `[start, end]` intervals."""
    ordered = sorted({int(s) for s in step_indices if int(s) >= 0})
    if not ordered:
        return []
    windows: list[list[int]] = [[ordered[0], ordered[0]]]
    for s in ordered[1:]:
        if s == windows[-1][1] + 1:
            windows[-1][1] = s
        else:
            windows.append([s, s])
    return windows


def _point_strictly_outside_polyhedron(poly: S.Polyhedron | None, pt_coords: Any) -> bool:
    """Return True strictly when exact point coords lie outside the convex hull / half-spaces of `poly`."""
    if poly is None or not isinstance(pt_coords, (list, tuple)) or len(pt_coords) != 3 or not poly.vertices:
        return False
    from fractions import Fraction as _Frac

    try:
        pv = E.Vec3(*(_Frac(str(x)) for x in pt_coords))
        cx = sum((v.x for v in poly.vertices), _Frac(0)) / _Frac(len(poly.vertices))
        cy = sum((v.y for v in poly.vertices), _Frac(0)) / _Frac(len(poly.vertices))
        cz = sum((v.z for v in poly.vertices), _Frac(0)) / _Frac(len(poly.vertices))
        cen = E.Vec3(cx, cy, cz)
        for f in poly.faces:
            if len(f) < 3:
                continue
            pl = E.Plane3.through(poly.vertices[f[0]], poly.vertices[f[1]], poly.vertices[f[2]])
            sc = pl.signed_eval(cen)
            sp = pl.signed_eval(pv)
            if sc != 0 and sp != 0 and ((sc > 0) != (sp > 0)):
                return True
    except Exception:
        return False
    return False


def _find_point_id_by_vec(
    vec: E.Vec3,
    points_rat_map: dict[str, list[Any]],
    coord_to_pid: dict[tuple[str, ...], str],
    *,
    prefer_ids: tuple[str, ...] = (),
    allowed_ids: set[str] | frozenset[str] | None = None,
) -> str | None:
    vr = tuple(vec3_to_rational_list(vec))
    for pid in prefer_ids:
        if allowed_ids is not None and pid not in allowed_ids:
            continue
        c = points_rat_map.get(pid)
        if c is not None and len(c) == 3 and c[0] == vec.x and c[1] == vec.y and c[2] == vec.z:
            return pid
    pid = coord_to_pid.get(vr)
    if pid is not None and (allowed_ids is None or pid in allowed_ids):
        return pid
    for oid, c in sorted(points_rat_map.items()):
        if allowed_ids is not None and oid not in allowed_ids:
            continue
        if len(c) == 3 and c[0] == vec.x and c[1] == vec.y and c[2] == vec.z:
            return oid
    return None


def _add_aux_segment_obj(
    scene_objs: list[dict[str, Any]],
    included_ids: set[str],
    *,
    seg_id: str,
    ua: str,
    ub: str,
    va: E.Vec3,
    vb: E.Vec3,
    label: str,
    notation: str,
    role: str,
    producer: str,
    display_group: list[str],
    formation_roles: list[str],
    proof_node_id: str | None = None,
    authoritative: bool = False,
) -> dict[str, Any]:
    pa_l, pb_l = vec3_to_rational_list(va), vec3_to_rational_list(vb)
    obj = {
        "id": seg_id,
        "label": label,
        "notation": notation,
        "reference": seg_id,
        "role": role,
        "display_label": notation,
        "type": "segment3",
        "render": "segment",
        "origin": "derived",
        "authoritative": authoritative,
        "producer": producer,
        "depends": [ua, ub],
        "endpoint_ids": [ua, ub],
        "dependency_edges": [{"source_id": x, "relation": "construction"} for x in (ua, ub)],
        "display_group": list(display_group),
        "formation_roles": list(formation_roles),
        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
        "source": {
            "provenance": "DERIVED_OBJECT" if authoritative else "PRESENTATION_RADIUS_WITNESS",
            "proof_node_id": proof_node_id,
            "producing_operation_id": producer,
        },
        "computational_depends": [ua, ub],
        "visible_prerequisites": [ua, ub],
        "point_a": pa_l,
        "point_b": pb_l,
        "endpoints": [pa_l, pb_l],
    }
    scene_objs.append(obj)
    included_ids.add(seg_id)
    return obj


def _is_interior_hinge_foot(
    foot_vec: E.Vec3,
    edge_on_id: str,
    objs_by_id: dict[str, dict[str, Any]],
    points_rat_map: dict[str, list[Any]],
    chart_metric: M.Metric,
) -> bool:
    """Return True when `foot_vec` lies strictly between the two endpoints of `edge_on_id`."""
    eo = objs_by_id.get(edge_on_id)
    if eo is None or eo.get("type") != "segment3":
        return False
    eps = eo.get("endpoint_ids") or ()
    if len(eps) != 2:
        return False
    p0_id, p1_id = str(eps[0]), str(eps[1])
    if p0_id not in points_rat_map or p1_id not in points_rat_map:
        return False
    v0 = E.Vec3(*points_rat_map[p0_id])
    v1 = E.Vec3(*points_rat_map[p1_id])
    return _metric_dot(foot_vec - v0, v1 - foot_vec, chart_metric) > 0


def _build_dihedral_ray_perp_cert(
    *,
    tip_id: str,
    foot_id: str,
    foot_vec: E.Vec3,
    ray_vec: E.Vec3,
    edge_dir: E.Vec3,
    edge_on_id: str,
    chart_metric: M.Metric,
    u_sign: int = 1,
    rule: str = "dihedral_ray_perp_edge",
) -> dict[str, Any] | None:
    """Exact right-angle witness between a ray from `foot` and an edge through `foot` (Gram-orthogonal or None)."""
    if (
        not edge_on_id
        or _metric_dot(edge_dir, edge_dir, chart_metric) <= 0
        or _metric_dot(ray_vec, ray_vec, chart_metric) <= 0
        or _metric_dot(edge_dir, ray_vec, chart_metric) != 0
    ):
        return None
    u_vec = edge_dir if u_sign >= 0 else E.Vec3(-edge_dir.x, -edge_dir.y, -edge_dir.z)
    return {
        "from": tip_id,
        "foot_id": foot_id,
        "foot": [str(foot_vec.x), str(foot_vec.y), str(foot_vec.z)],
        "on": edge_on_id,
        "relation": "line_perp_line",
        "marker": {
            "u": [str(u_vec.x), str(u_vec.y), str(u_vec.z)],
            "v": [str(ray_vec.x), str(ray_vec.y), str(ray_vec.z)],
        },
        "certificate": certificates.CERTIFICATE_SCHEMA,
        "status": "PROVEN",
        "rule": rule,
        "metric_spd": True,
        "can_present_as_proven": True,
    }


def _append_sphere_and_section_radius_witnesses(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    node_map: dict[str, Any],
    scene_objs: list[dict[str, Any]],
    included_ids: set[str],
    points_rat_map: dict[str, list[Any]],
    coord_to_pid: dict[tuple[str, ...], str],
    all_names: dict[str, str],
    causally_available_fn: Any | None = None,
) -> tuple[dict[str, list[str]], dict[str, dict[str, str]], dict[str, dict[str, str]], set[str]]:
    """Add exact rational radius segments, sphere-plane witnesses, and grounded dihedral ray witnesses."""
    extra_by_target: dict[str, list[str]] = {}
    step_meta_by_target: dict[str, dict[str, str]] = {}
    dihedral_node_meta: dict[str, dict[str, str]] = {}
    superseded_dihedral_helpers: set[str] = set()
    existing_seg_by_pair: dict[frozenset[str], dict[str, Any]] = {
        frozenset(o.get("endpoint_ids") or ()): o
        for o in scene_objs
        if o.get("type") == "segment3" and len(o.get("endpoint_ids") or ()) == 2
    }
    existing_seg_pairs = set(existing_seg_by_pair.keys())

    # 1. Circumscribed / derived sphere radius segment matching rim_point (one-step sphere construction)
    for oid, obj in sorted(proof_graph.objects.items()):
        if oid in included_ids and obj.object_kind == "sphere3" and obj.origin != "GIVEN_OBJECT":
            val = obj.exact_value
            if not (hasattr(val, "center") and hasattr(val, "rim_point")):
                continue
            nd = node_map.get(obj.supporting_node_id or "")
            avail_ids = causally_available_fn(obj.supporting_node_id) if causally_available_fn is not None else None
            is_inscribed_sph = bool(
                nd is not None and nd.producing_operation_id == "op.inscribed_sphere_polyhedron"
            )
            prefer = tuple(dict.fromkeys([*(nd.input_object_ids if nd else ()), *(nd.output_objects if nd else ())]))
            c_pid = _find_point_id_by_vec(
                val.center,
                points_rat_map,
                coord_to_pid,
                prefer_ids=prefer,
                allowed_ids=avail_ids,
            )
            r_pid = _find_point_id_by_vec(
                val.rim_point,
                points_rat_map,
                coord_to_pid,
                prefer_ids=tuple(sorted(frame.points.keys())),
                allowed_ids=avail_ids,
            )
            if r_pid is None and hasattr(val, "radius_sq"):
                cand_r_ids = [*sorted(frame.points.keys()), *(oid_p for oid_p in sorted(points_rat_map.keys()) if oid_p not in frame.points)]
                for vid in cand_r_ids:
                    if vid == c_pid or vid not in included_ids or vid not in points_rat_map:
                        continue
                    if avail_ids is not None and vid not in avail_ids:
                        continue
                    if _metric_norm_sq(E.Vec3(*points_rat_map[vid]) - val.center, frame.chart_metric) == val.radius_sq:
                        r_pid = vid
                        break
            if (
                r_pid is None
                and c_pid
                and c_pid in included_ids
                and isinstance(val.rim_point, E.Vec3)
                and getattr(val, "radius_sq", 0) > 0
                and _metric_norm_sq(val.rim_point - val.center, frame.chart_metric) == val.radius_sq
            ):
                c_sym_tmp = _norm_disp(c_pid, all_names)
                used_syms_tan = (
                    {str(v).strip() for v in all_names.values() if str(v).strip()}
                    | set(frame.points.keys())
                    | {c_sym_tmp}
                )
                tan_sym = next((ch for ch in "TKMNPEFQRUVWXYZ" if ch not in used_syms_tan), None)
                if tan_sym is None:
                    tan_sym = next((f"T{k}" for k in range(1, 50) if f"T{k}" not in used_syms_tan), "T₁")
                tan_pid = f"sph_tan_{oid}"
                if tan_pid not in included_ids:
                    all_names[tan_pid] = tan_sym
                    points_rat_map[tan_pid] = [val.rim_point.x, val.rim_point.y, val.rim_point.z]
                    tan_producer = "inscribed_sphere_tangent_witness" if is_inscribed_sph else "sphere_rim_contact_witness"
                    tan_role = (
                        f"Tiếp điểm {tan_sym} của mặt cầu nội tiếp"
                        if is_inscribed_sph
                        else f"Điểm {tan_sym} trên mặt cầu"
                    )
                    scene_objs.append({
                        "id": tan_pid,
                        "label": f"Điểm {tan_sym}",
                        "notation": tan_sym,
                        "reference": tan_pid,
                        "role": tan_role,
                        "display_label": tan_sym,
                        "type": "point3",
                        "render": "point_marker",
                        "origin": "derived",
                        "authoritative": False,
                        "producer": tan_producer,
                        "depends": [c_pid],
                        "dependency_edges": [{"source_id": c_pid, "relation": "construction"}],
                        "display_group": ["construction", "sphere_radius"],
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "source": {
                            "provenance": "PRESENTATION_RADIUS_WITNESS",
                            "proof_node_id": obj.supporting_node_id,
                            "producing_operation_id": tan_producer,
                        },
                        "computational_depends": [c_pid],
                        "visible_prerequisites": [c_pid],
                        "xyz": vec3_to_rational_list(val.rim_point),
                    })
                    included_ids.add(tan_pid)
                    extra_by_target.setdefault(oid, []).append(tan_pid)
                r_pid = tan_pid
            if c_pid and r_pid and c_pid in included_ids and r_pid in included_ids and c_pid != r_pid:
                r_vec = E.Vec3(*points_rat_map[r_pid])
                c_sym = _norm_disp(c_pid, all_names)
                r_sym = _norm_disp(r_pid, all_names)
                pair_key = frozenset((c_pid, r_pid))
                rad_seg_obj: dict[str, Any] | None = None
                if pair_key not in existing_seg_pairs:
                    rad_seg_id = f"seg_circ_radius_{oid}"
                    if rad_seg_id not in included_ids:
                        all_names[rad_seg_id] = f"{c_sym}{r_sym}"
                        _add_aux_segment_obj(
                            scene_objs,
                            included_ids,
                            seg_id=rad_seg_id,
                            ua=c_pid,
                            ub=r_pid,
                            va=val.center,
                            vb=r_vec,
                            label=f"Bán kính {c_sym}{r_sym}",
                            notation=f"{c_sym}{r_sym}",
                            role=(
                                f"Bán kính tiếp xúc {c_sym}{r_sym} của mặt cầu nội tiếp"
                                if is_inscribed_sph
                                else f"Bán kính {c_sym}{r_sym} của mặt cầu ngoại tiếp"
                            ),
                            producer="circumscribed_sphere_radius_witness",
                            display_group=["construction", "sphere_radius"],
                            formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                            proof_node_id=obj.supporting_node_id,
                            authoritative=False,
                        )
                        rad_seg_obj = scene_objs[-1]
                        existing_seg_pairs.add(pair_key)
                        extra_by_target.setdefault(oid, []).append(rad_seg_id)
                else:
                    rad_seg_obj = existing_seg_by_pair[pair_key]
                    rad_seg_id = str(rad_seg_obj["id"])
                if (
                    is_inscribed_sph
                    and rad_seg_obj is not None
                    and not rad_seg_obj.get("perpendicular_witness")
                    and frame.polyhedron is not None
                    and len(frame.polyhedron.vertices) >= 4
                ):
                    poly_vids_ins = polyhedron_vertex_ids(frame.polyhedron, frame.points, fallback_ids=())
                    for face_idx in frame.polyhedron.faces:
                        if len(face_idx) < 3 or len(poly_vids_ins) != len(frame.polyhedron.vertices):
                            continue
                        f_vids = [poly_vids_ins[idx] for idx in face_idx]
                        if any(fv not in points_rat_map or fv not in included_ids for fv in f_vids[:3]):
                            continue
                        f_vecs = [frame.polyhedron.vertices[idx] for idx in face_idx]
                        try:
                            f_pl = E.Plane3.through(f_vecs[0], f_vecs[1], f_vecs[2])
                        except Exception:
                            continue
                        if f_pl.signed_eval(r_vec) == 0:
                            r_dir = r_vec - val.center
                            if (
                                not r_dir.is_zero()
                                and _metric_dot(r_dir, f_vecs[1] - f_vecs[0], frame.chart_metric) == 0
                                and _metric_dot(r_dir, f_vecs[2] - f_vecs[0], frame.chart_metric) == 0
                            ):
                                f_key = canonical_plane_key(f_pl)
                                target_on_id: str | None = None
                                target_vids: list[str] = f_vids[:3]
                                for cand_o in scene_objs:
                                    if cand_o.get("type") == "polygon3":
                                        c_vids = [str(v) for v in (cand_o.get("vertex_ids") or ()) if str(v) in points_rat_map]
                                        if len(c_vids) >= 3:
                                            try:
                                                c_pl = E.Plane3.through(*(E.Vec3(*points_rat_map[v]) for v in c_vids[:3]))
                                                if canonical_plane_key(c_pl) == f_key:
                                                    target_on_id = str(cand_o["id"])
                                                    target_vids = c_vids[:3]
                                                    break
                                            except Exception:
                                                pass
                                if target_on_id is None:
                                    for cand_o in scene_objs:
                                        if cand_o.get("type") == "plane3" and isinstance(cand_o.get("point"), list) and isinstance(cand_o.get("normal"), list):
                                            try:
                                                c_pl = E.Plane3(
                                                    point=E.Vec3(*(cand_o["point"][k] for k in range(3))),
                                                    normal=E.Vec3(*(cand_o["normal"][k] for k in range(3))),
                                                )
                                                if canonical_plane_key(c_pl) == f_key:
                                                    target_on_id = str(cand_o["id"])
                                                    break
                                            except Exception:
                                                pass
                                if target_on_id:
                                    try:
                                        rad_seg_obj["perpendicular_witness"] = certificates.certify_line_plane_perpendicularity(
                                            from_id=c_pid,
                                            foot_id=r_pid,
                                            plane_id=target_on_id,
                                            plane_vertex_ids=target_vids,
                                            points_by_id=points_rat_map,
                                            chart_metric=frame.chart_metric,
                                            provenance_status="PROVEN",
                                            rule="inscribed_sphere_face_tangency",
                                        )
                                    except certificates.CertificateError:
                                        pass
                                break

                gc_norm = compute_sphere_great_circle_normal(r_vec - val.center)
                gc_id = f"circ_great_circle_{oid}"
                if gc_norm is not None and val.radius_sq > 0 and gc_id not in included_ids:
                    gc_deps = [x for x in (c_pid, r_pid, rad_seg_id) if x]
                    scene_objs.append({
                        "id": gc_id,
                        "label": f"Đường tròn lớn tâm {c_sym}",
                        "notation": "",
                        "reference": gc_id,
                        "role": f"Đường tròn lớn tâm {c_sym} chứa bán kính {c_sym}{r_sym}",
                        "display_label": f"Đường tròn lớn tâm {c_sym}",
                        "type": "circle3",
                        "render": "circle",
                        "origin": "derived",
                        "authoritative": False,
                        "producer": "sphere_foundation_great_circle",
                        "sphere_owner_id": oid,
                        "depends": gc_deps,
                        "dependency_edges": [{"source_id": x, "relation": "construction"} for x in gc_deps],
                        "display_group": ["construction", "sphere_foundation_great_circle"],
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "source": {
                            "provenance": "PRESENTATION_SPHERE_FOUNDATION",
                            "proof_node_id": obj.supporting_node_id,
                            "producing_operation_id": "sphere_foundation_great_circle",
                        },
                        "center": vec3_to_rational_list(val.center),
                        "normal": vec3_to_rational_list(gc_norm),
                        "radius_sq": _fmt_frac(val.radius_sq),
                        "fill_visible": False,
                    })
                    included_ids.add(gc_id)
                    is_inscribed_sph = bool(
                        nd is not None and nd.producing_operation_id == "op.inscribed_sphere_polyhedron"
                    )
                    is_cone_circum = bool(
                        nd is not None and nd.producing_operation_id == "op.circumscribed_sphere_cone"
                    )
                    is_volume_goal = any(
                        str((g_nd.geometry_context or {}).get("goal_kind") or "").endswith("_volume")
                        for g_nd in proof_graph.nodes
                        if g_nd.node_type == "GOAL"
                    )
                    step_meta_by_target[f"__sphere_split__:{oid}"] = {  # type: ignore[assignment]
                        "center_id": c_pid,
                        "rim_id": r_pid,
                        "radius_id": rad_seg_id,
                        "great_circle_id": gc_id,
                        "center_sym": c_sym,
                        "rim_sym": r_sym,
                        "radius_sym": f"{c_sym}{r_sym}",
                        "sph_sym": _norm_disp(oid, all_names) or "(S)",
                        "is_inscribed": is_inscribed_sph,
                        "is_cone_circum": is_cone_circum,
                        "is_volume_goal": is_volume_goal,
                    }

            if nd is not None and nd.producing_operation_id == "op.circumscribed_sphere_cone" and c_pid:
                bis_points_map = (
                    {k: v for k, v in points_rat_map.items() if avail_ids is None or k in avail_ids}
                    if avail_ids is not None
                    else points_rat_map
                )
                bis_wit = detect_cone_circumsphere_bisector_witness(
                    frame, proof_graph, c_pid, val.center, all_names, bis_points_map
                )
                if bis_wit is not None:
                    r_pid_b = str(bis_wit["rim_id"])
                    r_vec_b = bis_wit["rim_vec"]
                    t_pid_b = str(bis_wit["top_id"])
                    t_vec_b = bis_wit["top_vec"]
                    m_pid_b = str(bis_wit["midpoint_id"])
                    m_vec_b = bis_wit["midpoint_vec"]
                    m_sym_b = str(bis_wit["midpoint_sym"])
                    t_sym_b = str(bis_wit["top_sym"])
                    a_sym_b = str(bis_wit["anchor_sym"])
                    r_sym_b = str(bis_wit["rim_sym"])
                    c_sym_b = str(bis_wit["center_sym"])

                    if bis_wit.get("rim_is_synthetic") and r_pid_b not in included_ids:
                        all_names[r_pid_b] = r_sym_b
                        points_rat_map[r_pid_b] = [r_vec_b.x, r_vec_b.y, r_vec_b.z]
                        coord_to_pid.setdefault(tuple(vec3_to_rational_list(r_vec_b)), r_pid_b)
                        scene_objs.append({
                            "id": r_pid_b,
                            "label": f"Điểm {r_sym_b}",
                            "notation": r_sym_b,
                            "reference": r_pid_b,
                            "role": f"Điểm {r_sym_b} trên đường tròn đáy",
                            "display_label": r_sym_b,
                            "type": "point3",
                            "render": "point_marker",
                            "origin": "derived",
                            "authoritative": False,
                            "producer": "cone_circumsphere_bisector_witness",
                            "depends": [nd.input_object_ids[0]] if nd.input_object_ids else [],
                            "dependency_edges": [{"source_id": d, "relation": "construction"} for d in (nd.input_object_ids[:1] if nd.input_object_ids else ())],
                            "display_group": ["construction", "sphere_bisector"],
                            "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {"provenance": "PRESENTATION_CONE_BISECTOR", "proof_node_id": nd.node_id, "producing_operation_id": "cone_circumsphere_bisector_witness"},
                            "xyz": vec3_to_rational_list(r_vec_b),
                        })
                        included_ids.add(r_pid_b)
                        extra_by_target.setdefault(oid, []).append(r_pid_b)

                    if frozenset((t_pid_b, r_pid_b)) not in existing_seg_pairs:
                        gen_id = f"seg_gen_{t_pid_b}_{r_pid_b}"
                        if gen_id not in included_ids:
                            all_names[gen_id] = f"{t_sym_b}{r_sym_b}"
                            _add_aux_segment_obj(
                                scene_objs, included_ids, seg_id=gen_id, ua=t_pid_b, ub=r_pid_b,
                                va=t_vec_b, vb=r_vec_b, label=f"Đường sinh {t_sym_b}{r_sym_b}",
                                notation=f"{t_sym_b}{r_sym_b}", role=f"Đường sinh {t_sym_b}{r_sym_b}",
                                producer="cone_circumsphere_bisector_witness",
                                display_group=["construction", "sphere_bisector"],
                                formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                proof_node_id=nd.node_id, authoritative=False,
                            )
                            existing_seg_pairs.add(frozenset((t_pid_b, r_pid_b)))
                            extra_by_target.setdefault(oid, []).append(gen_id)

                    if m_pid_b not in included_ids:
                        all_names[m_pid_b] = m_sym_b
                        points_rat_map[m_pid_b] = [m_vec_b.x, m_vec_b.y, m_vec_b.z]
                        coord_to_pid.setdefault(tuple(vec3_to_rational_list(m_vec_b)), m_pid_b)
                        scene_objs.append({
                            "id": m_pid_b,
                            "label": f"Trung điểm {m_sym_b}",
                            "notation": m_sym_b,
                            "reference": m_pid_b,
                            "role": f"Trung điểm {m_sym_b} của đường sinh {t_sym_b}{r_sym_b}",
                            "display_label": m_sym_b,
                            "type": "point3",
                            "render": "point_marker",
                            "origin": "derived",
                            "authoritative": False,
                            "producer": "cone_circumsphere_bisector_witness",
                            "depends": [t_pid_b, r_pid_b],
                            "dependency_edges": [{"source_id": t_pid_b, "relation": "construction"}, {"source_id": r_pid_b, "relation": "construction"}],
                            "display_group": ["construction", "sphere_bisector"],
                            "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {"provenance": "PRESENTATION_CONE_BISECTOR", "proof_node_id": nd.node_id, "producing_operation_id": "cone_circumsphere_bisector_witness"},
                            "xyz": vec3_to_rational_list(m_vec_b),
                        })
                        included_ids.add(m_pid_b)
                        extra_by_target.setdefault(oid, []).append(m_pid_b)

                    if frozenset((c_pid, m_pid_b)) not in existing_seg_pairs:
                        bis_seg_id = f"seg_bis_{oid}"
                        if bis_seg_id not in included_ids:
                            all_names[bis_seg_id] = f"{c_sym_b}{m_sym_b}"
                            b_obj = _add_aux_segment_obj(
                                scene_objs, included_ids, seg_id=bis_seg_id, ua=c_pid, ub=m_pid_b,
                                va=val.center, vb=m_vec_b, label=f"Đường trung trực {c_sym_b}{m_sym_b}",
                                notation=f"{c_sym_b}{m_sym_b}", role=f"Trung trực của đường sinh {t_sym_b}{r_sym_b}",
                                producer="cone_circumsphere_bisector_witness",
                                display_group=["construction", "sphere_bisector"],
                                formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                proof_node_id=nd.node_id, authoritative=False,
                            )
                            b_obj["bisector_witness"] = {
                                "exact_bisector_perp": bool(bis_wit["exact_bisector_perp"]),
                                "exact_equidistant": bool(bis_wit["exact_equidistant"]),
                                "generatrix": f"{t_sym_b}{r_sym_b}",
                            }
                            existing_seg_pairs.add(frozenset((c_pid, m_pid_b)))
                            extra_by_target.setdefault(oid, []).append(bis_seg_id)

                    step_meta_by_target[oid] = {
                        "learner_text": f"Dựng trung trực {c_sym_b}{m_sym_b} của đường sinh {t_sym_b}{r_sym_b} cắt trục {t_sym_b}{a_sym_b} tại tâm {c_sym_b}, vẽ mặt cầu ngoại tiếp.",
                        "pedagogical_subtitle": f"{m_sym_b} là trung điểm {t_sym_b}{r_sym_b}; {c_sym_b}{m_sym_b} ⊥ {t_sym_b}{r_sym_b} cắt trục tại tâm {c_sym_b}.",
                        "justification_text": f"Mặt cầu ngoại tiếp hình nón có tâm {c_sym_b} thuộc trục {t_sym_b}{a_sym_b} và cách đều đỉnh {t_sym_b} cùng đường tròn đáy; giao của trung trực {c_sym_b}{m_sym_b} với trục thỏa {c_sym_b}{t_sym_b} = {c_sym_b}{r_sym_b}.",
                    }

    # 2. Sphere-plane intersection (`op.sphere_plane_intersection`): OH perpendicular + optional M_sec / HM / OM
    for nd in proof_graph.nodes:
        if nd.producing_operation_id != "op.sphere_plane_intersection" or len(nd.input_object_ids) < 2:
            continue
        sph_id, pl_id = nd.input_object_ids[0], nd.input_object_ids[1]
        sph_obj = proof_graph.objects.get(sph_id)
        pl_obj = proof_graph.objects.get(pl_id)
        if not (sph_obj and pl_obj and isinstance(pl_obj.exact_value, E.Plane3) and hasattr(sph_obj.exact_value, "center")):
            continue
        h_id = next((o for o in nd.output_objects if o in proof_graph.objects and proof_graph.objects[o].object_kind == "point3"), None)
        circ_id = next((o for o in nd.output_objects if o in proof_graph.objects and proof_graph.objects[o].object_kind == "circle3"), None)
        if not (h_id and circ_id):
            continue
        h_vec = proof_graph.objects[h_id].exact_value
        circ_val = proof_graph.objects[circ_id].exact_value
        sph_pl_avail = causally_available_fn(nd.node_id) if causally_available_fn is not None else None
        c_pid = _find_point_id_by_vec(
            sph_obj.exact_value.center,
            points_rat_map,
            coord_to_pid,
            prefer_ids=tuple(dict.fromkeys([*nd.input_object_ids, *sorted(frame.points.keys())])),
            allowed_ids=sph_pl_avail,
        )
        if not (c_pid and isinstance(h_vec, E.Vec3) and c_pid != h_id and isinstance(circ_val, Circle3Witness)):
            continue
        c_vec = E.Vec3(*points_rat_map[c_pid])
        pl_val = pl_obj.exact_value
        if (c_vec - h_vec).is_zero():
            continue
        n_cov = pl_val.normal
        u1 = E.Vec3(0, 0, 0)
        for cand_b in (E.Vec3(1, 0, 0), E.Vec3(0, 1, 0), E.Vec3(0, 0, 1)):
            u1_try = n_cov.cross(cand_b)
            if not u1_try.is_zero():
                u1 = u1_try
                break
        u2 = n_cov.cross(u1) if not u1.is_zero() else E.Vec3(0, 0, 0)
        c_sym = _norm_disp(c_pid, all_names)
        h_sym = _norm_disp(h_id, all_names)
        seg_oh_id = f"seg_sph_dist_{h_id}"
        added_here: list[str] = []
        if seg_oh_id not in included_ids and frozenset((c_pid, h_id)) not in existing_seg_pairs:
            all_names[seg_oh_id] = f"{c_sym}{h_sym}"
            oh_obj = _add_aux_segment_obj(
                scene_objs,
                included_ids,
                seg_id=seg_oh_id,
                ua=c_pid,
                ub=h_id,
                va=c_vec,
                vb=h_vec,
                label=f"Khoảng cách {c_sym}{h_sym}",
                notation=f"{c_sym}{h_sym}",
                role=f"Đoạn vuông góc {c_sym}{h_sym} từ tâm {c_sym} xuống mặt phẳng cắt",
                producer="op.sphere_plane_intersection",
                display_group=["construction", "sphere_plane_aux"],
                formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                proof_node_id=nd.node_id,
                authoritative=True,
            )
            if not u1.is_zero() and not u2.is_zero() and pl_val.signed_eval(h_vec) == 0:
                try:
                    cert = certificates.certify_line_plane_perpendicularity(
                        from_id=c_pid,
                        foot_id=h_id,
                        plane_id=pl_id,
                        plane_vertex_ids=[],
                        points_by_id=points_rat_map,
                        chart_metric=frame.chart_metric,
                        provenance_status="PROVEN",
                        rule="sphere_center_plane_projection",
                        direction_vectors=([u1.x, u1.y, u1.z], [u2.x, u2.y, u2.z]),
                    )
                    oh_obj["perpendicular_witness"] = cert
                except certificates.CertificateError:
                    pass
            existing_seg_pairs.add(frozenset((c_pid, h_id)))
            added_here.append(seg_oh_id)

        m_clause = ""
        m_sym_active: str | None = None
        just_extra = ""
        if circ_val.radius_sq > 0 and not u1.is_zero():
            chosen_vec: E.Vec3 | None = None
            for d_cand in (u1, u2):
                if d_cand.is_zero():
                    continue
                d_nsq = _metric_norm_sq(d_cand, frame.chart_metric)
                k_rat = _exact_frac_sqrt(circ_val.radius_sq / d_nsq) if d_nsq > 0 else None
                if k_rat is not None and k_rat > 0:
                    chosen_vec = h_vec + d_cand.scale(k_rat)
                    break
            if chosen_vec is not None:
                used_syms = set(all_names.values()) | set(frame.points.keys()) | {c_sym, h_sym}
                m_sym = next((ch for ch in "MNKPQRUVW" if ch not in used_syms), "M₁")
                m_id = f"sph_rim_{m_sym}"
                if m_id not in included_ids:
                    all_names[m_id] = m_sym
                    points_rat_map[m_id] = [chosen_vec.x, chosen_vec.y, chosen_vec.z]
                    coord_to_pid.setdefault(tuple(vec3_to_rational_list(chosen_vec)), m_id)
                    scene_objs.append({
                        "id": m_id,
                        "label": f"Điểm {m_sym}",
                        "notation": m_sym,
                        "reference": m_id,
                        "role": f"Điểm {m_sym} thuộc đường tròn giao tuyến",
                        "display_label": m_sym,
                        "type": "point3",
                        "render": "point_marker",
                        "origin": "derived",
                        "authoritative": False,
                        "producer": "sphere_plane_radius_witness",
                        "depends": [circ_id],
                        "dependency_edges": [{"source_id": circ_id, "relation": "construction"}],
                        "display_group": ["construction", "sphere_plane_aux"],
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "source": {"provenance": "PRESENTATION_RADIUS_WITNESS", "proof_node_id": nd.node_id, "producing_operation_id": "sphere_plane_radius_witness"},
                        "xyz": vec3_to_rational_list(chosen_vec),
                    })
                    included_ids.add(m_id)
                    added_here.append(m_id)
                    seg_hm_id = f"seg_rad_sec_{m_id}"
                    all_names[seg_hm_id] = f"{h_sym}{m_sym}"
                    _add_aux_segment_obj(
                        scene_objs, included_ids, seg_id=seg_hm_id, ua=h_id, ub=m_id, va=h_vec, vb=chosen_vec,
                        label=f"Bán kính đường tròn giao tuyến {h_sym}{m_sym}", notation=f"{h_sym}{m_sym}",
                        role=f"Bán kính thiết diện {h_sym}{m_sym}", producer="sphere_plane_radius_witness",
                        display_group=["construction", "sphere_plane_aux"], formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        proof_node_id=nd.node_id, authoritative=False,
                    )
                    added_here.append(seg_hm_id)
                    seg_om_id = f"seg_rad_sph_{m_id}"
                    all_names[seg_om_id] = f"{c_sym}{m_sym}"
                    _add_aux_segment_obj(
                        scene_objs, included_ids, seg_id=seg_om_id, ua=c_pid, ub=m_id, va=c_vec, vb=chosen_vec,
                        label=f"Bán kính mặt cầu {c_sym}{m_sym}", notation=f"{c_sym}{m_sym}",
                        role=f"Bán kính mặt cầu {c_sym}{m_sym}", producer="sphere_plane_radius_witness",
                        display_group=["construction", "sphere_plane_aux"], formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        proof_node_id=nd.node_id, authoritative=False,
                    )
                    added_here.append(seg_om_id)
                    m_sym_active = m_sym
                    m_clause = f", lấy {m_sym} trên giao tuyến"
                    just_extra = f"; {c_sym}{h_sym} ⊥ {h_sym}{m_sym} tạo tam giác vuông {c_sym}{h_sym}{m_sym} với R = {c_sym}{m_sym}, d = {c_sym}{h_sym}, r = {h_sym}{m_sym}"

        if added_here:
            extra_by_target.setdefault(circ_id, []).extend(added_here)
        pl_sym = _norm_disp(pl_id, all_names)
        c_sym_name = _norm_disp(circ_id, all_names)
        step_meta_by_target[circ_id] = {
            "learner_text": f"Hạ {c_sym}{h_sym} ⊥ {pl_sym} tại {h_sym}{m_clause}, vẽ đường tròn giao tuyến {c_sym_name}.",
            "pedagogical_subtitle": (
                f"{h_sym} là tâm đường tròn giao tuyến {c_sym_name}"
                + (f"; nối tam giác vuông {c_sym}{h_sym}{m_sym_active}." if m_sym_active else f" trên {pl_sym}.")
            ),
            "justification_text": f"Mọi mặt phẳng cắt mặt cầu theo đường tròn có tâm là hình chiếu vuông góc {h_sym} của tâm {c_sym} lên {pl_sym}{just_extra}.",
        }

    # 3. Dihedral linear angle witness (`op.construct_dihedral_linear_angle`): interior foot + two perpendicular half-plane segments
    for nd in proof_graph.nodes:
        if nd.producing_operation_id != "op.construct_dihedral_linear_angle":
            continue
        dih_wit = detect_dihedral_linear_angle_witness(frame, proof_graph, nd, all_names)
        if dih_wit is None:
            continue
        target_oid = nd.output_objects[0] if nd.output_objects else nd.node_id
        foot_id = dih_wit.get("foot_existing_id")
        foot_vec = dih_wit["foot_vec"]
        if not foot_id:
            used_pts = (
                set(frame.points.keys())
                | set(points_rat_map.keys())
                | set(proof_graph.objects.keys())
                | set(all_names.keys())
                | set(all_names.values())
            )
            m_sym = next((ch for ch in "MHNKPQRUVW" if ch not in used_pts), "M₁")
            foot_id = f"dih_mid_{m_sym}"
            if foot_id not in included_ids:
                all_names[foot_id] = m_sym
                points_rat_map[foot_id] = [foot_vec.x, foot_vec.y, foot_vec.z]
                coord_to_pid.setdefault(tuple(vec3_to_rational_list(foot_vec)), foot_id)
                scene_objs.append({
                    "id": foot_id,
                    "label": f"Điểm {m_sym}",
                    "notation": m_sym,
                    "reference": foot_id,
                    "role": f"Chân đường vuông góc {m_sym} trên giao tuyến {dih_wit['edge_sym']}",
                    "display_label": m_sym,
                    "type": "point3",
                    "render": "point_marker",
                    "origin": "derived",
                    "authoritative": False,
                    "producer": "dihedral_linear_angle_witness",
                    "depends": [dih_wit["edge_id"]],
                    "dependency_edges": [{"source_id": dih_wit["edge_id"], "relation": "construction"}],
                    "display_group": ["construction", "dihedral_witness"],
                    "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                    "source": {"provenance": "PRESENTATION_DIHEDRAL_WITNESS", "proof_node_id": nd.node_id, "producing_operation_id": "dihedral_linear_angle_witness"},
                    "xyz": vec3_to_rational_list(foot_vec),
                })
                included_ids.add(foot_id)
                extra_by_target.setdefault(target_oid, []).append(foot_id)
        m_sym = _norm_disp(foot_id, all_names)

        tip1_id = str(dih_wit["ray1_tip_id"])
        tip1_vec = dih_wit["ray1_tip_vec"]
        tip1_sym = str(dih_wit["ray1_sym"])
        if tip1_id not in included_ids:
            all_names[tip1_id] = tip1_sym
            points_rat_map[tip1_id] = [tip1_vec.x, tip1_vec.y, tip1_vec.z]
            coord_to_pid.setdefault(tuple(vec3_to_rational_list(tip1_vec)), tip1_id)
            scene_objs.append({
                "id": tip1_id,
                "label": f"Điểm {tip1_sym}",
                "notation": tip1_sym,
                "reference": tip1_id,
                "role": f"Điểm {tip1_sym} trên tia vuông góc giao tuyến trong {dih_wit['plane1_sym']}",
                "display_label": tip1_sym,
                "type": "point3",
                "render": "point_marker",
                "origin": "derived",
                "authoritative": False,
                "producer": "dihedral_linear_angle_witness",
                "depends": [dih_wit["plane1_id"], foot_id],
                "dependency_edges": [{"source_id": dih_wit["plane1_id"], "relation": "construction"}],
                "display_group": ["construction", "dihedral_witness"],
                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                "source": {"provenance": "PRESENTATION_DIHEDRAL_WITNESS", "proof_node_id": nd.node_id, "producing_operation_id": "dihedral_linear_angle_witness"},
                "xyz": vec3_to_rational_list(tip1_vec),
            })
            included_ids.add(tip1_id)
            extra_by_target.setdefault(target_oid, []).append(tip1_id)

        tip2_id = str(dih_wit["ray2_tip_id"])
        tip2_vec = dih_wit["ray2_tip_vec"]
        tip2_sym = str(dih_wit["ray2_sym"])

        # Resolve edge object ID actually present in `scene_objs` for exact perpendicular_witness certification
        raw_edge_id = str(dih_wit["edge_id"])
        edge_on_id = raw_edge_id if raw_edge_id in included_ids else ""
        if not edge_on_id:
            edge_pg_obj = proof_graph.objects.get(raw_edge_id)
            if edge_pg_obj is not None and isinstance(edge_pg_obj.exact_value, E.Line3):
                edge_ln_val = edge_pg_obj.exact_value
                for so in scene_objs:
                    if so.get("type") == "segment3" and len(so.get("endpoint_ids") or ()) == 2:
                        ep0, ep1 = str(so["endpoint_ids"][0]), str(so["endpoint_ids"][1])
                        if ep0 in points_rat_map and ep1 in points_rat_map:
                            v0 = E.Vec3(*points_rat_map[ep0])
                            v1 = E.Vec3(*points_rat_map[ep1])
                            if (v0 - edge_ln_val.point).cross(edge_ln_val.direction).is_zero() and (
                                v1 - edge_ln_val.point
                            ).cross(edge_ln_val.direction).is_zero():
                                edge_on_id = str(so["id"])
                                break

        u_edge_vec: E.Vec3 = dih_wit["edge_u_dir"]
        scene_by_id_dih = {str(so["id"]): so for so in scene_objs if so.get("id")}
        is_int_hinge = _is_interior_hinge_foot(foot_vec, edge_on_id, scene_by_id_dih, points_rat_map, frame.chart_metric)

        grounded_rays = 0
        dih_ray_seg_ids: list[str] = []
        for s_tag, ua, ub, va, vb, us, vs in (
            ("r1", foot_id, tip1_id, foot_vec, tip1_vec, m_sym, tip1_sym),
            ("r2", foot_id, tip2_id, foot_vec, tip2_vec, m_sym, tip2_sym),
        ):
            pair_k = frozenset((ua, ub))
            perp_cert = _build_dihedral_ray_perp_cert(
                tip_id=ub,
                foot_id=ua,
                foot_vec=va,
                ray_vec=vb - va,
                edge_dir=u_edge_vec,
                edge_on_id=edge_on_id,
                chart_metric=frame.chart_metric,
                u_sign=(-1 if (s_tag == "r2" and is_int_hinge) else 1),
            )
            if pair_k in existing_seg_pairs:
                ex_seg = existing_seg_by_pair.get(pair_k)
                if ex_seg is not None and perp_cert is not None:
                    ex_pw = ex_seg.get("perpendicular_witness")
                    if ex_pw is None:
                        ex_seg["perpendicular_witness"] = perp_cert
                    elif isinstance(ex_pw, dict) and ex_pw.get("on") != edge_on_id and "second" not in ex_pw:
                        ex_pw["second"] = perp_cert
                dih_ray_seg_ids.append(str(ex_seg["id"]) if ex_seg is not None else ub)
                grounded_rays += 1
                continue
            seg_id = f"seg_dih_{s_tag}_{ua}_{ub}"
            if seg_id not in included_ids:
                all_names[seg_id] = f"{us}{vs}"
                d_obj = _add_aux_segment_obj(
                    scene_objs, included_ids, seg_id=seg_id, ua=ua, ub=ub,
                    va=va, vb=vb, label=f"Đoạn vuông góc giao tuyến {us}{vs}",
                    notation=f"{us}{vs}", role=f"Tia {us}{vs} vuông góc với {dih_wit['edge_sym']}",
                    producer="dihedral_linear_angle_witness",
                    display_group=["construction", "dihedral_witness"],
                    formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                    proof_node_id=nd.node_id, authoritative=False,
                )
                d_obj["dihedral_ray_witness"] = {
                    "edge_dot_zero": True,
                    "half_plane_pos": True,
                    "edge_id": dih_wit["edge_id"],
                }
                if perp_cert is not None:
                    d_obj["perpendicular_witness"] = perp_cert
                existing_seg_pairs.add(pair_k)
                existing_seg_by_pair[pair_k] = d_obj
                extra_by_target.setdefault(target_oid, []).append(seg_id)
                dih_ray_seg_ids.append(seg_id)
                grounded_rays += 1
            else:
                dih_ray_seg_ids.append(seg_id)

        if grounded_rays == 2:
            downstream_const_inputs = {
                oid_in
                for other_nd in proof_graph.nodes
                if other_nd.node_id != nd.node_id and other_nd.node_type == "CONSTRUCTION"
                for oid_in in other_nd.input_object_ids
            }
            for out_oid in nd.output_objects:
                p_out = proof_graph.objects.get(out_oid)
                if (
                    out_oid in included_ids
                    and p_out is not None
                    and p_out.object_kind in ("plane3", "line3")
                    and out_oid not in downstream_const_inputs
                ):
                    superseded_dihedral_helpers.add(out_oid)

        edge_lbl = str(dih_wit.get("edge_seg_sym") or dih_wit["edge_sym"])
        pl1_sym = str(dih_wit["plane1_sym"])
        pl2_sym = str(dih_wit["plane2_sym"])
        ang_sym = f"∠{tip1_sym}{m_sym}{tip2_sym}"
        if dih_wit.get("foot_existing_id") is None:
            if dih_wit.get("foot_is_midpoint"):
                d_title = f"Gọi {m_sym} là trung điểm {edge_lbl}; dựng tia {m_sym}{tip1_sym} ⊥ {edge_lbl} và tia {m_sym}{tip2_sym} ⊥ {edge_lbl}, tạo góc {ang_sym}."
            else:
                d_title = f"Lấy {m_sym} trên {edge_lbl}; kẻ tia {m_sym}{tip1_sym} ⊥ {edge_lbl} trong {pl1_sym} và tia {m_sym}{tip2_sym} ⊥ {edge_lbl} trong {pl2_sym}, tạo góc {ang_sym}."
        else:
            d_title = f"Tại {m_sym} trên {edge_lbl}, xét tia {m_sym}{tip1_sym} ⊂ {pl1_sym} và tia {m_sym}{tip2_sym} ⊂ {pl2_sym} cùng vuông góc {edge_lbl}, tạo góc {ang_sym}."

        if dih_wit.get("is_obtuse"):
            d_sub = f"Góc phẳng nhị diện {ang_sym} tù; góc giữa hai mặt phẳng {pl1_sym} và {pl2_sym} là góc nhọn kề bù 180° − {ang_sym}."
            d_just = (
                f"Trong {pl1_sym} và {pl2_sym}, hai tia {m_sym}{tip1_sym}, {m_sym}{tip2_sym} cùng vuông góc giao tuyến {edge_lbl} tại {m_sym} "
                f"tạo góc phẳng nhị diện {ang_sym} > 90°; góc giữa hai mặt phẳng nằm trong [0°, 90°] nên bằng 180° − {ang_sym}."
            )
        else:
            d_sub = f"{m_sym}{tip1_sym} ⊥ {edge_lbl} và {m_sym}{tip2_sym} ⊥ {edge_lbl} cùng tại {m_sym} xác định góc phẳng nhị diện {ang_sym}."
            d_just = f"Trong {pl1_sym} và {pl2_sym}, {m_sym}{tip1_sym} ⊥ {edge_lbl} và {m_sym}{tip2_sym} ⊥ {edge_lbl} tại {m_sym} nên góc phẳng nhị diện là {ang_sym}, bằng góc giữa hai mặt phẳng."

        d_meta = {
            "learner_text": d_title,
            "pedagogical_subtitle": d_sub,
            "justification_text": d_just,
            "angle_witness_meta": {
                "goal_id": next(
                    (
                        n.node_id for n in proof_graph.nodes
                        if n.node_type == "GOAL" and target_oid in (n.input_object_ids or ())
                    ),
                    nd.node_id,
                ),
                "goal_kind": "dihedral_angle",
                "edge_id": str(dih_wit["edge_id"]),
                "vertex_id": str(foot_id),
                "apex_id": str(foot_id),
                "foot_id": str(foot_id),
                "ray1_id": dih_ray_seg_ids[0] if len(dih_ray_seg_ids) > 0 else tip1_id,
                "ray2_id": dih_ray_seg_ids[1] if len(dih_ray_seg_ids) > 1 else tip2_id,
                "tip1_id": str(tip1_id),
                "tip2_id": str(tip2_id),
                "is_obtuse": bool(dih_wit.get("is_obtuse")),
                "base_plane_id": str(dih_wit["plane2_id"]),
                "arc_expected": True,
            },
        }
        dihedral_node_meta[nd.node_id] = d_meta
        if dih_wit.get("foot_existing_id") is None:
            step_meta_by_target[target_oid] = dict(d_meta)
    return extra_by_target, step_meta_by_target, dihedral_node_meta, superseded_dihedral_helpers


def _detect_parallel_section_trace(
    seg_spec: dict[str, Any],
    pt_id_to_create: str,
    poly: S.Polyhedron | None,
    mp_obj: ConstructionObject | None,
    points_rat_map: dict[str, list[Any]],
    all_names: dict[str, str],
) -> tuple[str, str, str] | None:
    """Detect exact rational parallel-line section trace (e.g. qua M ∥ JK cắt DP tại H)."""
    if poly is None or mp_obj is None or not isinstance(mp_obj.exact_value, E.Plane3):
        return None
    eps = list(seg_spec.get("endpoint_ids") or ())
    if len(eps) != 2 or pt_id_to_create not in eps:
        return None
    u_id = eps[1] if eps[0] == pt_id_to_create else eps[0]
    v_id = pt_id_to_create
    if u_id not in points_rat_map or v_id not in points_rat_map:
        return None
    u_vec = E.Vec3(*points_rat_map[u_id])
    v_vec = E.Vec3(*points_rat_map[v_id])
    seg_dir = v_vec - u_vec
    if seg_dir.is_zero():
        return None

    solid_pts = {k: E.Vec3(*points_rat_map[k]) for k in points_rat_map}
    mp_plane = mp_obj.exact_value
    poly_vids_by_coord = {tuple(vec3_to_rational_list(E.Vec3(*points_rat_map[k]))): k for k in sorted(points_rat_map)}

    # Find polyhedron edge containing v_vec in its interior
    edge_sym = ""
    face_vids_match: list[str] | None = None
    pq_sym = ""
    for f in poly.faces:
        f_vids = [poly_vids_by_coord.get(tuple(vec3_to_rational_list(poly.vertices[idx]))) for idx in f]
        if any(x is None for x in f_vids):
            continue
        f_pts = [solid_pts[x] for x in f_vids]  # type: ignore[index]
        # Verify u_vec and v_vec coplanar with face
        if len(f_pts) < 3:
            continue
        fn = (f_pts[1] - f_pts[0]).cross(f_pts[2] - f_pts[0])
        if fn.is_zero() or fn.dot(u_vec - f_pts[0]) != 0 or fn.dot(v_vec - f_pts[0]) != 0:
            continue
        for i in range(len(f_vids)):
            a_vid, b_vid = f_vids[i], f_vids[(i + 1) % len(f_vids)]
            a_v, b_v = solid_pts[a_vid], solid_pts[b_vid]  # type: ignore[index]
            d_edge = b_v - a_v
            if not d_edge.is_zero() and (v_vec - a_v).cross(d_edge).is_zero():
                t_num = (v_vec - a_v).dot(d_edge)
                t_den = d_edge.dot(d_edge)
                if 0 <= t_num <= t_den and v_vec != a_v and v_vec != b_v:
                    edge_sym = f"{_norm_disp(a_vid, all_names)}{_norm_disp(b_vid, all_names)}"  # type: ignore[arg-type]
                    face_vids_match = [x for x in f_vids if x]  # type: ignore[misc]
                    # Check another edge of the SAME face parallel to seg_dir
                    for j in range(len(f_vids)):
                        p_vid, q_vid = f_vids[j], f_vids[(j + 1) % len(f_vids)]
                        if {p_vid, q_vid} == {a_vid, b_vid}:
                            continue
                        p_v, q_v = solid_pts[p_vid], solid_pts[q_vid]  # type: ignore[index]
                        if not (q_v - p_v).is_zero() and (q_v - p_v).cross(seg_dir).is_zero():
                            pq_sym = f"{_norm_disp(p_vid, all_names)}{_norm_disp(q_vid, all_names)}"  # type: ignore[arg-type]
                            break
                    break
        if face_vids_match and pq_sym:
            break

    if not (face_vids_match and edge_sym and pq_sym):
        return None

    u_sym = _norm_disp(u_id, all_names)
    v_sym = _norm_disp(v_id, all_names)
    face_lbl = str(seg_spec.get("face_label") or f"({''.join(_norm_disp(x, all_names) for x in face_vids_match)})")
    pl_lbl = _norm_disp(mp_obj.object_id, all_names)
    seg_sym = f"{u_sym}{v_sym}"

    # Case 1: polyhedron edge XY lies inside cutting plane `mp_plane` (e.g. JK ⊂ (JKM) ∩ (DLP))
    xy_sym = ""
    for f in poly.faces:
        f_vids = [poly_vids_by_coord.get(tuple(vec3_to_rational_list(poly.vertices[idx]))) for idx in f]
        if any(x is None for x in f_vids):
            continue
        for i in range(len(f_vids)):
            x_vid, y_vid = f_vids[i], f_vids[(i + 1) % len(f_vids)]
            x_v, y_v = solid_pts[x_vid], solid_pts[y_vid]  # type: ignore[index]
            if mp_plane.signed_eval(x_v) == 0 and mp_plane.signed_eval(y_v) == 0:
                if not (y_v - x_v).is_zero() and (y_v - x_v).cross(seg_dir).is_zero():
                    cand = f"{_norm_disp(x_vid, all_names)}{_norm_disp(y_vid, all_names)}"  # type: ignore[arg-type]
                    if cand != pq_sym and cand[::-1] != pq_sym:
                        xy_sym = cand
                        break
        if xy_sym:
            break

    if xy_sym:
        title_txt = f"Trong {face_lbl}, qua {u_sym} kẻ đường song song {xy_sym} cắt {edge_sym} tại {v_sym}, nối {seg_sym}."
        sub_txt = f"Giao tuyến của {pl_lbl} và {face_lbl} qua {u_sym} song song với {xy_sym}, xác định {v_sym} ∈ {edge_sym}."
        just_txt = f"Vì {xy_sym} ⊂ {pl_lbl}, {pq_sym} ⊂ {face_lbl} và {xy_sym} ∥ {pq_sym} nên giao tuyến của {pl_lbl} với {face_lbl} đi qua {u_sym} phải song song với {xy_sym}, cắt cạnh {edge_sym} tại {v_sym}."
        return title_txt, sub_txt, just_txt

    # Case 2: cutting plane `mp_plane` is parallel to a polyhedron face sharing edge `pq_sym` with `face_lbl`
    par_face_lbl = ""
    for f in poly.faces:
        f_vids = [poly_vids_by_coord.get(tuple(vec3_to_rational_list(poly.vertices[idx]))) for idx in f]
        if any(x is None for x in f_vids) or len(f_vids) < 3:
            continue
        f_pts = [solid_pts[x] for x in f_vids]  # type: ignore[index]
        fn = (f_pts[1] - f_pts[0]).cross(f_pts[2] - f_pts[0])
        if fn.is_zero() or not fn.cross(mp_plane.normal).is_zero() or mp_plane.signed_eval(f_pts[0]) == 0:
            continue
        for i in range(len(f_vids)):
            x_vid, y_vid = f_vids[i], f_vids[(i + 1) % len(f_vids)]
            cand = f"{_norm_disp(x_vid, all_names)}{_norm_disp(y_vid, all_names)}"  # type: ignore[arg-type]
            if cand == pq_sym or cand[::-1] == pq_sym:
                par_face_lbl = f"({''.join(_norm_disp(x, all_names) for x in f_vids if x)})"
                break
        if par_face_lbl:
            break

    if par_face_lbl:
        title_txt = f"Trong {face_lbl}, qua {u_sym} kẻ đường song song {pq_sym} cắt {edge_sym} tại {v_sym}, nối {seg_sym}."
        sub_txt = f"Do {pl_lbl} ∥ {par_face_lbl}, giao tuyến trên {face_lbl} qua {u_sym} song song với {pq_sym}."
        just_txt = f"Vì {pl_lbl} ∥ {par_face_lbl} và mặt phẳng {face_lbl} cắt cả hai theo các giao tuyến chứa {pq_sym} và qua {u_sym}, giao tuyến qua {u_sym} phải song song với {pq_sym}, cắt cạnh {edge_sym} tại {v_sym}."
        return title_txt, sub_txt, just_txt

    return None


def _derive_step_pedagogical_metadata(
    pstep: Any,
    parent_node: Any,
    step_learner_text: str,
    obj_map: dict[str, dict[str, Any]],
    proof_graph: ConstructionProofGraph,
    all_names: dict[str, str],
) -> tuple[str | None, str | None]:
    """Return `(pedagogical_subtitle, justification_text)` grounded in geometric roles and theorems."""
    ev = pstep.explanation_evidence or {}
    comp_phase = ev.get("composite_phase")
    op_id = getattr(parent_node, "producing_operation_id", "") if parent_node is not None else ""
    in_ids = list(getattr(parent_node, "input_object_ids", ()) or ()) if parent_node is not None else []
    out_ids = list(getattr(parent_node, "object_refs", ()) or ()) if parent_node is not None else []
    in_ctx = ((getattr(parent_node, "geometry_context", None) or {}).get("inputs") or {}) if parent_node is not None else {}

    def _sym(oid: str) -> str:
        if not oid:
            return ""
        val = str(_norm_disp(oid, all_names) or "").strip()
        if not val or any(tok in val for tok in ("_auto", "obj_", "n_step")):
            return ""
        return val

    if pstep.action_type == "MEASURE_GOAL" or (parent_node is not None and parent_node.node_type == "GOAL"):
        gk = str((getattr(parent_node, "geometry_context", None) or {}).get("goal_kind") or "")
        is_pure_sphere_goal = bool(
            proof_graph
            and any(o.object_kind == "sphere3" for o in proof_graph.objects.values())
            and not any(o.object_kind == "curved_solid3" for o in proof_graph.objects.values())
        )
        if is_pure_sphere_goal and gk in ("curved_solid_volume", "curved_solid_surface_area", "curved_solid_lateral_area"):
            if gk == "curved_solid_volume":
                return "Thể tích khối cầu được xác định từ tâm và bán kính của mặt cầu.", None
            return "Diện tích mặt cầu được xác định hoàn toàn bởi bán kính mặt cầu.", None
        sub_by_goal = {
            "distance_point_plane": "Dùng đoạn vuông góc vừa dựng để xác định khoảng cách từ điểm tới mặt phẳng.",
            "distance_point_line": "Dùng đoạn vuông góc hạ tới đường thẳng để xác định khoảng cách.",
            "distance_skew_lines": "Độ dài đoạn vuông góc chung là khoảng cách giữa hai đường thẳng chéo nhau.",
            "angle_line_plane": "Góc giữa đường thẳng và mặt phẳng là góc giữa đường thẳng và hình chiếu vuông góc của nó.",
            "angle_plane_plane": "Góc giữa hai mặt phẳng bằng góc giữa hai tia cùng vuông góc giao tuyến tại một điểm (hoặc góc kề bù nếu góc nhị diện tù).",
            "circumscribed_sphere_radius": "Bán kính mặt cầu ngoại tiếp là khoảng cách từ tâm cách đều đến các đỉnh của khối.",
            "curved_circumscribed_sphere_radius": "Bán kính mặt cầu ngoại tiếp hình nón bằng khoảng cách từ tâm trên trục tới đỉnh hoặc vành đáy.",
            "sphere_plane_section_area": "Liên hệ R, khoảng cách d và bán kính đường tròn giao tuyến r qua định lý Pitago.",
            "solid_volume": "Thể tích được xác định từ diện tích đáy và chiều cao tương ứng của khối đa diện.",
            "section_area": "Tổng hợp hình dạng và kích thước các cạnh của đa giác thiết diện vừa khép kín.",
            "polygon_area": "Sử dụng độ dài các cạnh và đường cao trong đa giác để tính diện tích.",
            "segment_length": "Áp dụng các hệ thức lượng trong tam giác liên hệ để tính độ dài đoạn thẳng.",
            "curved_volume_ratio": "Áp dụng tính chất đồng dạng giữa hai khối nón theo tỉ số đường cao tương ứng.",
            "curved_section_area": "Sử dụng bán kính hoặc cạnh của thiết diện để xác định diện tích mặt cắt.",
            "curved_solid_lateral_area": "Liên hệ bán kính đáy, chiều cao và đường sinh để xác định diện tích xung quanh.",
            "curved_solid_volume": "Xác định bán kính đáy và chiều cao tương ứng trên mô hình để tính thể tích.",
        }
        return sub_by_goal.get(gk), None

    if op_id == "op.common_perpendicular_skew_lines":
        if comp_phase == "common_perp_feet":
            return (
                "Đoạn vuông góc chung vừa cắt vừa vuông góc cả hai đường thẳng chéo nhau.",
                "Hai đường thẳng chéo nhau luôn có duy nhất một đường vuông góc chung cắt và vuông góc với cả hai đường thẳng; hai giao điểm là hai chân đường vuông góc chung.",
            )
        return (
            "Khoảng cách giữa hai đường thẳng chéo nhau bằng độ dài đoạn vuông góc chung nối hai chân vuông góc.",
            "Đoạn nối hai chân đường vuông góc chung vuông góc với cả hai đường thẳng chéo nhau nên là đoạn ngắn nhất nối hai đường thẳng đó.",
        )
    if op_id == "op.derive_cone_subsolid_from_section":
        return "Mặt phẳng song song đáy tách ra hình nón nhỏ đồng dạng với hình nón ban đầu.", None
    if op_id == "op.circumscribed_sphere_cone":
        return (
            "Tâm mặt cầu ngoại tiếp nằm trên trục hình nón và cách đều đỉnh cùng vành đáy.",
            "Mọi điểm nằm trên trục hình nón đều cách đều đường tròn đáy; chọn giao điểm trên trục cách đều đỉnh và vành đáy làm tâm mặt cầu ngoại tiếp.",
        )
    if op_id == "op.project_point_to_plane":
        return (
            "Đoạn vuông góc hạ tới mặt phẳng xác định hình chiếu và khoảng cách.",
            "Đường thẳng đi qua điểm và vuông góc mặt phẳng cho trước xác định duy nhất hình chiếu vuông góc; mọi đường nằm trong mặt phẳng và đi qua hình chiếu đều vuông góc với đoạn hạ này.",
        )
    if op_id == "op.project_point_to_line":
        return (
            "Đoạn vuông góc hạ tới đường thẳng xác định chân hình chiếu và khoảng cách ngắn nhất.",
            "Vì trong mặt phẳng chứa điểm và đường thẳng đã cho luôn tồn tại duy nhất một đường vuông góc kẻ từ điểm đó nên đoạn hạ là khoảng cách ngắn nhất.",
        )
    if op_id == "op.project_line_to_plane":
        return (
            "Góc giữa đường thẳng và mặt phẳng được quy về góc nhọn với hình chiếu vuông góc này.",
            "Vì hình chiếu của đường thẳng lên mặt phẳng đi qua giao điểm chung và hình chiếu của một điểm trên đường thẳng nên góc cần tìm nằm giữa đường thẳng và hình chiếu.",
        )
    if op_id == "op.construct_dihedral_linear_angle":
        return (
            "Hai tia trong hai mặt phẳng cùng vuông góc giao tuyến tại một điểm lập thành góc phẳng nhị diện.",
            "Tại một điểm thuộc giao tuyến của hai mặt phẳng, hai tia nằm trong mỗi mặt và cùng vuông góc với giao tuyến tạo thành góc phẳng nhị diện đo góc giữa hai mặt.",
        )
    if op_id == "op.line_perp_plane_through_point":
        return (
            "Mọi điểm trên trục đường tròn ngoại tiếp đều cách đều các đỉnh đáy.",
            "Trục đường tròn ngoại tiếp đi qua tâm đường tròn ngoại tiếp đáy và vuông góc mặt đáy nên mọi điểm trên trục đều có khoảng cách bằng nhau tới các đỉnh đáy.",
        )
    if op_id == "op.plane_through_point_perp_line":
        return (
            "Mọi điểm thuộc mặt phẳng trung trực đều cách đều hai đầu mút đoạn thẳng.",
            "Mặt phẳng đi qua trung điểm và vuông góc đoạn thẳng là mặt phẳng trung trực của đoạn đó, nên mọi điểm nằm trên nó đều cách đều hai đầu mút.",
        )
    if op_id == "op.circumscribed_sphere_polyhedron":
        if comp_phase == "equidistant_check":
            return (
                "Giao điểm trục đáy và mặt phẳng trung trực cạnh bên cách đều mọi đỉnh.",
                "Vì điểm nằm trên trục đáy nên cách đều các đỉnh đáy, đồng thời nằm trên mặt phẳng trung trực cạnh bên nên cách đều đỉnh chóp và đỉnh đáy còn lại.",
            )
        return (
            "Mọi đỉnh của khối đa diện đều cách đều tâm mặt cầu một khoảng bằng đúng bán kính.",
            "Vì tâm cách đều mọi đỉnh nên toàn bộ các đỉnh của khối đa diện cùng nằm trên mặt cầu ngoại tiếp đó.",
        )
    if op_id == "op.inscribed_sphere_polyhedron":
        return (
            "Tâm mặt cầu nội tiếp nằm bên trong khối đa diện và cách đều tất cả các mặt.",
            "Vì mặt cầu nội tiếp tiếp xúc bên trong với mọi mặt của khối đa diện nên khoảng cách từ tâm tới từng mặt bằng nhau và bằng bán kính mặt cầu.",
        )
    if op_id == "op.plane_through_point_parallel_plane":
        return (
            "Mặt phẳng song song đáy cắt các mặt bên theo giao tuyến song song cạnh đáy.",
            "Hai mặt phẳng song song bị cắt bởi một mặt phẳng thứ ba tạo thành các giao tuyến đôi một song song.",
        )
    if op_id == "op.plane_through_line_parallel_line":
        return (
            "Mặt phẳng phụ song song giúp chuyển khoảng cách hai đường chéo nhau về khoảng cách từ điểm tới mặt.",
            "Vì mặt phẳng phụ chứa đường thẳng thứ nhất và song song với đường thẳng thứ hai nên khoảng cách giữa hai đường chéo nhau bằng khoảng cách từ một điểm thuộc đường này đến mặt phẳng đó.",
        )
    if op_id == "op.plane_through_point_parallel_two_lines":
        return (
            "Mặt phẳng chứa đồng thời hai phương đường thẳng tạo cơ sở xét góc và giao tuyến song song.",
            "Do mặt phẳng song song với cả hai phương đường thẳng nên các giao tuyến cắt mặt phẳng này đều bảo toàn quan hệ song song tương ứng.",
        )
    if op_id == "op.line_parallel_through_point":
        return (
            "Đường thẳng phụ bảo toàn phương song song để quy góc hoặc dựng hình đồng phẳng.",
            "Vì hai đường thẳng song song có cùng phương trong không gian nên phép kẻ qua điểm bảo toàn góc giữa các đường thẳng liên hệ.",
        )
    if op_id == "op.deduce_line_perp_plane_two_lines":
        ln_s = _sym(in_ctx.get("line") or (in_ids[0] if len(in_ids) > 0 else ""))
        l1_s = _sym(in_ctx.get("planar_line1") or (in_ids[1] if len(in_ids) > 1 else ""))
        l2_s = _sym(in_ctx.get("planar_line2") or (in_ids[2] if len(in_ids) > 2 else ""))
        pl_s = _sym(in_ctx.get("plane") or (in_ids[3] if len(in_ids) > 3 else ""))
        pair_desc = f"hai đường thẳng cắt nhau {l1_s} và {l2_s}" if (l1_s and l2_s) else "hai đường thẳng cắt nhau"
        return (
            f"{ln_s or 'Đường thẳng'} vuông góc với {pair_desc} cùng nằm trong {pl_s or 'mặt phẳng'}.",
            "Theo định lý đường thẳng vuông góc với mặt phẳng, nếu một đường thẳng vuông góc với hai đường thẳng cắt nhau cùng thuộc một mặt phẳng thì vuông góc với toàn bộ mặt phẳng đó.",
        )
    if op_id == "op.deduce_planar_perp_from_perp_plane":
        pl_ln_s = _sym(in_ctx.get("perp_line") or (in_ids[0] if len(in_ids) > 0 else ""))
        in_pl_s = _sym(in_ctx.get("line_in_plane") or (in_ids[1] if len(in_ids) > 1 else ""))
        hp_s = _sym(in_ctx.get("host_plane") or (in_ids[2] if len(in_ids) > 2 else ""))
        return (
            f"{in_pl_s or 'Đường thẳng'} nằm trong mặt phẳng {hp_s} nhận {pl_ln_s or 'đường thẳng đã cho'} làm đường vuông góc.",
            f"Do {pl_ln_s or 'đường thẳng'} vuông góc với toàn bộ mặt phẳng {hp_s} nên nó vuông góc với mọi đường thẳng nằm trong {hp_s or 'mặt phẳng đó'} (định lý ba đường vuông góc).",
        )
    if op_id == "op.deduce_parallel_line_plane_transfer":
        ln_s = _sym(in_ctx.get("line") or (in_ids[0] if len(in_ids) > 0 else ""))
        pl_s = _sym(in_ctx.get("plane") or (in_ids[1] if len(in_ids) > 1 else ""))
        pt_s = _sym(in_ctx.get("point") or (in_ids[2] if len(in_ids) > 2 else ""))
        return (
            f"Chuyển khoảng cách từ đường thẳng {ln_s} về khoảng cách từ điểm {pt_s} tới mặt phẳng {pl_s}.".strip(),
            f"Vì {ln_s or 'đường thẳng'} song song với mặt phẳng {pl_s} nên mọi điểm thuộc {ln_s or 'nó'} đều có khoảng cách tới {pl_s or 'mặt phẳng'} bằng nhau.",
        )
    if op_id == "op.polyhedron_plane_section":
        if comp_phase == "edge_intersections" and len(in_ids) >= 2:
            mp_nd = proof_graph.objects.get(in_ids[1])
            src_nd = proof_graph.node_map().get(mp_nd.supporting_node_id or "") if mp_nd else None
            if src_nd is not None and src_nd.producing_operation_id == "op.plane_through_point_parallel_plane":
                return (
                    "Giao tuyến trên từng mặt bên song song với cạnh đáy tương ứng.",
                    "Do mặt phẳng cắt song song với đáy nên trên từng mặt bên, giao tuyến đi qua giao điểm đã biết và song song với cạnh đáy tương ứng.",
                )
        return (
            "Xác định giao điểm trên các cạnh liên quan rồi nối đoạn nằm cùng một mặt để khép kín đa giác thiết diện.",
            "Vì thiết diện là giao của mặt phẳng cắt với khối đa diện nên mỗi cạnh thiết diện là đoạn giao tuyến nằm trong một mặt của khối.",
        )
    if op_id == "op.curved_solid_plane_section":
        return (
            "Thiết diện là phần giao của mặt phẳng cắt với mặt xung quanh và các đáy khối tròn xoay.",
            "Tùy vị trí tương đối giữa mặt phẳng cắt và trục khối tròn xoay, giao tuyến thu được có tính chất đối xứng dạng tam giác cân, hình chữ nhật hoặc hình tròn.",
        )
    if op_id == "op.midpoint_segment":
        m_s = _sym(out_ids[0] if out_ids else "")
        return (
            f"{m_s or 'Trung điểm'} chia đôi đoạn thẳng thành hai đoạn có độ dài bằng nhau.",
            f"Theo tính chất trung điểm, {m_s or 'điểm chia'} nằm giữa đoạn thẳng và cách đều hai đầu mút.",
        )
    if op_id == "op.divide_segment_ratio":
        return (
            "Điểm chia theo tỉ số xác định giúp áp dụng định lý Thales và tính tỉ lệ đoạn thẳng.",
            None,  # restating the given ratio is not a reason
        )
    if op_id == "op.line_through_points":
        return (
            "Xác định giá đường thẳng đi qua cặp điểm đã biết để xét giao điểm và góc trong không gian.",
            None,  # incidence axiom: no geometric reasoning to explain
        )
    if op_id == "op.connect_segment":
        return (
            "Nối hai điểm đã xác định để tạo cạnh cho tam giác vuông hoặc đa giác thiết diện.",
            None,
        )
    if op_id == "op.plane_through_three_points":
        return (
            "Ba điểm không thẳng hàng tạo thành mặt phẳng duy nhất chứa các cạnh nối đôi một của chúng.",
            None,  # incidence axiom
        )
    if op_id == "op.intersect_line_plane":
        return (
            "Tìm điểm chung duy nhất của đường thẳng cắt với mặt phẳng chứa các yếu tố liên hệ.",
            None,  # incidence axiom
        )
    if op_id == "op.intersect_coplanar_lines":
        return (
            "Hai đường cùng nằm trong một mặt phẳng và không song song cắt nhau tại điểm chung duy nhất.",
            None,  # incidence axiom
        )
    if op_id == "op.intersect_planes":
        return (
            "Đường thẳng giao tuyến chứa mọi điểm chung của hai mặt phẳng phân biệt cắt nhau.",
            "Theo tính chất giao tuyến, nếu hai mặt phẳng phân biệt có một điểm chung thì chúng cắt nhau theo một đường thẳng duy nhất chứa mọi điểm chung đó.",
        )
    if op_id == "op.triangle_centroid":
        return (
            "Trọng tâm nằm tại giao điểm các đường trung tuyến và chia mỗi trung tuyến theo tỉ số 2 : 1.",
            "Theo tính chất trọng tâm tam giác, ba đường trung tuyến đồng quy tại một điểm cách mỗi đỉnh bằng 2/3 độ dài đường trung tuyến tương ứng.",
        )
    if op_id == "op.triangle_circumcenter":
        return (
            "Tâm đường tròn ngoại tiếp nằm tại giao điểm các đường trung trực và cách đều ba đỉnh.",
            "Vì mỗi điểm thuộc đường trung trực đều cách đều hai đầu mút đoạn thẳng nên giao điểm ba đường trung trực cách đều ba đỉnh tam giác.",
        )
    if op_id == "op.triangle_orthocenter":
        return (
            "Trực tâm là giao điểm đồng quy của ba đường cao kẻ từ các đỉnh của tam giác.",
            "Vì mỗi đường cao đi qua đỉnh và vuông góc cạnh đối diện nên ba đường cao cắt nhau tại trực tâm tạo các cặp đoạn thẳng vuông góc.",
        )
    if op_id == "op.point_reflection":
        return (
            "Tâm đối xứng là trung điểm của đoạn thẳng nối điểm ban đầu với điểm ảnh đối xứng.",
            "Theo tính chất phép đối xứng tâm, tâm đối xứng chia đôi đoạn nối và bảo toàn quan hệ song song cùng độ dài các đoạn thẳng tương ứng.",
        )
    if op_id == "op.translate_point_by_vector":
        return (
            "Phép tịnh tiến xác định ảnh sao cho đoạn nối hai điểm cùng phương, cùng hướng và bằng vectơ đã cho.",
            "Vì phép tịnh tiến bảo toàn độ dài và phương nên cặp điểm cùng vectơ tịnh tiến tạo thành hình bình hành có cạnh đối song song bằng nhau.",
        )
    return None, None


def _synthesize_aux_plane_obj(
    spec: dict[str, Any],
    all_names: dict[str, str],
    proof_node_id: str | None,
) -> dict[str, Any]:
    """Build a bounded auxiliary `plane3` (`AUXILIARY_PLANE`) from Exact Kernel witness geometry."""
    pl_id = str(spec["id"])
    lbl = str(spec["label"])
    vids = [str(x) for x in spec["vertex_ids"]]
    all_names[pl_id] = lbl
    return {
        "id": pl_id,
        "label": f"Mặt phẳng phụ {lbl}",
        "notation": lbl,
        "reference": pl_id,
        "role": f"Mặt phẳng phụ {lbl}",
        "display_label": lbl,
        "type": "plane3",
        "render": "surface",
        "origin": "derived",
        "authoritative": False,
        "occludes_edges": False,
        "surface_role": "AUXILIARY_PLANE",
        "visual_role": "construction_helper",
        "producer": "perp_face_altitude_witness",
        "depends": list(vids),
        "vertex_ids": list(vids),
        "vertices": [list(v) for v in spec["vertices_xyz"]],
        "polygon": [list(v) for v in spec["vertices_xyz"]],
        "point": list(spec["point"]),
        "normal": list(spec["normal"]),
        "visible_prerequisites": list(vids),
        "dependency_edges": [{"source_id": vid, "relation": "construction"} for vid in vids],
        "display_group": ["construction", "auxiliary_perpendicular_witness"],
        "formation_roles": ["DERIVE_WITNESS"],
        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
        "source": {
            "provenance": "PRESENTATION_PERP_WITNESS",
            "proof_node_id": proof_node_id,
            "producing_operation_id": "op.project_point_to_plane",
        },
    }


def _compute_base_right_angles_and_equal_marks(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene_objs: list[dict[str, Any]],
    formation_steps: list[dict[str, Any]],
    points_rat_map: dict[str, list[Any]],
    obj_creation_step: dict[str, int],
    obj_first_step: dict[str, int],
    midpoint_witness_records: list[tuple[str, str, str, int]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Compute Exact-Kernel verified `base_right_angles` and `equal_segment_marks`."""
    from fractions import Fraction as _Frac

    def _vec(pid: str, fallback_coords: Any = None) -> E.Vec3 | None:
        if pid in points_rat_map:
            c = points_rat_map[pid]
            return E.Vec3(_Frac(str(c[0])), _Frac(str(c[1])), _Frac(str(c[2])))
        if pid in frame.points:
            return frame.points[pid]
        if isinstance(fallback_coords, (list, tuple)) and len(fallback_coords) == 3:
            try:
                return E.Vec3(*(_Frac(str(x)) for x in fallback_coords))
            except Exception:
                return None
        return None

    base_step_idx = next(
        (int(st.get("step_index") or 0) for st in formation_steps if "CONSTRUCT_BASE" in (st.get("formation_roles") or ())),
        0,
    )
    alt_foot_ids = {
        str((o.get("perpendicular_witness") or {}).get("foot_id") or "")
        for o in scene_objs
        if o.get("type") == "segment3" and o.get("origin") == "given"
    }
    base_right_angles: list[dict[str, Any]] = []
    seen_base_corners: set[tuple[str, str, str]] = set()
    for o in scene_objs:
        if o.get("type") != "polygon3":
            continue
        if (
            o.get("surface_role") != "BASE_REGION"
            and "CONSTRUCT_BASE" not in (o.get("formation_roles") or ())
        ):
            continue
        vids = [str(x) for x in (o.get("vertex_ids") or ())]
        if len(vids) < 3:
            continue
        verts_raw = o.get("vertices") or o.get("polygon") or ()
        vecs: list[E.Vec3] = []
        valid_poly = True
        for idx, vid in enumerate(vids):
            fb = verts_raw[idx] if idx < len(verts_raw) else None
            vv = _vec(vid, fb)
            if vv is None:
                valid_poly = False
                break
            vecs.append(vv)
        if not valid_poly:
            continue
        n = len(vids)
        cands: list[dict[str, Any]] = []
        for idx in range(n):
            prev_id = vids[(idx - 1) % n]
            corner_id = vids[idx]
            next_id = vids[(idx + 1) % n]
            u_vec = vecs[(idx - 1) % n] - vecs[idx]
            v_vec = vecs[(idx + 1) % n] - vecs[idx]
            if u_vec.is_zero() or v_vec.is_zero():
                continue
            if _metric_dot(u_vec, v_vec, frame.chart_metric) == 0:
                cands.append({
                    "vertex_id": corner_id,
                    "arm1_id": prev_id,
                    "arm2_id": next_id,
                    "at": vec3_to_rational_list(vecs[idx]),
                    "u": vec3_to_rational_list(u_vec),
                    "v": vec3_to_rational_list(v_vec),
                    "step_index": base_step_idx,
                })
        selected_cands = cands
        if n == 4 and len(cands) == 4:
            pref = next((i for i, c in enumerate(cands) if c["vertex_id"] in alt_foot_ids), 0)
            selected_cands = [cands[pref], cands[(pref + 1) % 4]]
        for c in selected_cands:
            key_c = (c["vertex_id"], min(c["arm1_id"], c["arm2_id"]), max(c["arm1_id"], c["arm2_id"]))
            if key_c not in seen_base_corners:
                seen_base_corners.add(key_c)
                base_right_angles.append(c)

    raw_midpoints: list[tuple[str, str, str, int]] = []
    seen_mids: set[tuple[str, frozenset[str]]] = set()
    obj_id_set = {str(o.get("id")) for o in scene_objs if o.get("id")}
    for nd in proof_graph.nodes:
        if nd.producing_operation_id != "op.midpoint_segment" or not nd.output_objects:
            continue
        mid_id = str(nd.output_objects[0])
        in_ctx = (nd.geometry_context or {}).get("inputs") or {}
        ep_cands = [str(x) for x in in_ctx.values() if isinstance(x, str) and x in points_rat_map]
        if len(ep_cands) < 2:
            ep_cands = [str(x) for x in nd.input_object_ids if str(x) in points_rat_map]
        if len(ep_cands) < 2:
            continue
        a_id, b_id = ep_cands[0], ep_cands[1]
        sidx = obj_creation_step.get(mid_id, obj_first_step.get(mid_id, -1))
        if sidx < 0 or mid_id not in obj_id_set or a_id not in obj_id_set or b_id not in obj_id_set:
            continue
        k_m = (mid_id, frozenset((a_id, b_id)))
        if k_m not in seen_mids:
            seen_mids.add(k_m)
            raw_midpoints.append((mid_id, a_id, b_id, sidx))

    for mid_id, a_id, b_id, sidx in midpoint_witness_records:
        if sidx < 0 or mid_id not in obj_id_set or a_id not in obj_id_set or b_id not in obj_id_set:
            continue
        k_m = (mid_id, frozenset((a_id, b_id)))
        if k_m not in seen_mids:
            seen_mids.add(k_m)
            raw_midpoints.append((mid_id, a_id, b_id, sidx))

    raw_midpoints.sort(key=lambda item: (item[3], item[0]))
    equal_segment_marks: list[dict[str, Any]] = []
    for mid_id, a_id, b_id, sidx in raw_midpoints:
        va, vm, vb = _vec(a_id), _vec(mid_id), _vec(b_id)
        if va is None or vm is None or vb is None or va == vb:
            continue
        if not (vm + vm == va + vb):
            continue
        tick_count = (len(equal_segment_marks) % 3) + 1
        equal_segment_marks.append({
            "midpoint_id": mid_id,
            "endpoint_a_id": a_id,
            "endpoint_b_id": b_id,
            "point_a": vec3_to_rational_list(va),
            "midpoint": vec3_to_rational_list(vm),
            "point_b": vec3_to_rational_list(vb),
            "tick_count": tick_count,
            "step_index": int(sidx),
        })

    return base_right_angles, equal_segment_marks


def _plane_tangents(normal: E.Vec3) -> tuple[list[Fraction], list[Fraction]] | None:
    """Two independent tangent directions of a plane given its normal covector (`n·t = 0`)."""
    cands = [normal.cross(e) for e in (E.Vec3(1, 0, 0), E.Vec3(0, 1, 0), E.Vec3(0, 0, 1))]
    for i, a in enumerate(cands):
        for b in cands[i + 1:]:
            if not a.is_zero() and not b.is_zero() and not a.cross(b).is_zero():
                return [a.x, a.y, a.z], [b.x, b.y, b.z]
    return None


def _attach_line_plane_construction_witnesses(
    scene_objs: list[dict],
    proof_graph: ConstructionProofGraph,
    node_map: dict,
    points_rat_map: dict,
    chart_metric: Any,
) -> None:
    """Certify the ⊥ a construction asserts at its foot: axis Δ ⊥ (base) at O, mediator plane ⊥ segment at M.

    The certificate is exact (Gram metric); a construction it cannot certify keeps no marker.
    """
    for o in scene_objs:
        if o.get("perpendicular_witness"):
            continue
        node = node_map.get(str((o.get("source") or {}).get("proof_node_id") or ""))
        if node is None:
            continue
        inputs = (node.geometry_context or {}).get("inputs") or {}
        foot_id = str(inputs.get("point") or "")
        foot = points_rat_map.get(foot_id)
        if foot is None:
            continue
        op_id = node.producing_operation_id
        if op_id == "op.line_perp_plane_through_point" and o.get("type") == "line3":
            ln, pl = proof_graph.objects.get(str(o["id"])), proof_graph.objects.get(str(inputs.get("plane") or ""))
            if ln is None or pl is None or not isinstance(ln.exact_value, E.Line3) or not isinstance(pl.exact_value, E.Plane3):
                continue
            d = ln.exact_value.direction
            # The axis has no second named point: its direction stands in for the far end.
            from_id, from_pt, plane_id, normal = f"{o['id']}::direction", [foot[0] + d.x, foot[1] + d.y, foot[2] + d.z], str(pl.object_id), pl.exact_value.normal
            if pl.exact_value.signed_eval(E.Vec3(*foot)) != 0:
                continue
        elif op_id == "op.plane_through_point_perp_line" and o.get("type") == "plane3":
            pl, ln = proof_graph.objects.get(str(o["id"])), proof_graph.objects.get(str(inputs.get("line") or ""))
            if ln is None or pl is None or not isinstance(ln.exact_value, E.Line3) or not isinstance(pl.exact_value, E.Plane3):
                continue
            from_id = next(
                (pid for pid, pv in sorted(points_rat_map.items())
                 if pid != foot_id and pv != foot and (E.Vec3(*pv) - ln.exact_value.point).cross(ln.exact_value.direction).is_zero()),
                "",
            )
            if not from_id or pl.exact_value.signed_eval(E.Vec3(*foot)) != 0:
                continue
            from_pt, plane_id, normal = points_rat_map[from_id], str(o["id"]), pl.exact_value.normal
        else:
            continue
        tangents = _plane_tangents(normal)
        if tangents is None:
            continue
        try:
            cert = certificates.certify_line_plane_perpendicularity(
                from_id=from_id,
                foot_id=foot_id,
                plane_id=plane_id,
                plane_vertex_ids=[],
                points_by_id={from_id: list(from_pt), foot_id: list(foot)},
                chart_metric=chart_metric,
                provenance_status="PROVEN",
                rule="construction_line_perp_plane",
                direction_vectors=tangents,
            )
        except certificates.CertificateError:
            continue
        cert["relation"] = "line_perp_plane"
        o["perpendicular_witness"] = cert


def compile_proof_graph_to_scene3d(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    presentation_graph: PresentationStepGraph,
) -> dict[str, Any]:
    """Compile verified proof & presentation graphs into Scene3D format and run L4 enrichment."""
    from fractions import Fraction

    points_rat_map: dict[str, list[Fraction]] = {
        pid: [pt.x, pt.y, pt.z]
        for pid, pt in frame.points.items()
    }
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            points_rat_map[oid] = [o.exact_value.x, o.exact_value.y, o.exact_value.z]

    node_map = proof_graph.node_map()
    eff_unit, unit_diag = resolve_effective_display_length_unit(frame)
    pt_necessity = classify_point_necessity(frame, proof_graph)
    orphan_point_ids = {pid for pid, info in pt_necessity.items() if not info.get("necessary", True)}

    node_rank: dict[str, int] = {nd.node_id: idx for idx, nd in enumerate(proof_graph.nodes)}
    pstep_rank_by_nid: dict[str, int] = {}
    pstep_rank_by_oid: dict[str, int] = {}
    for ps_idx, ps in enumerate(presentation_graph.steps):
        for ref in ps.construction_graph_refs:
            pstep_rank_by_nid.setdefault(str(ref), ps_idx)
        comp_parent = (ps.explanation_evidence or {}).get("composite_parent")
        if comp_parent:
            pstep_rank_by_nid.setdefault(str(comp_parent), ps_idx)
        for oid_s in ps.object_ids:
            pstep_rank_by_oid.setdefault(str(oid_s), ps_idx)

    n_nodes = len(proof_graph.nodes)
    n_psteps = len(presentation_graph.steps)
    pt_rank: dict[str, tuple[int, int, int, str]] = {}
    for pid_p in points_rat_map:
        pg_p = proof_graph.objects.get(pid_p)
        is_given_p = (pg_p is not None and pg_p.origin == "GIVEN_OBJECT") or (
            pid_p in frame.points and pg_p is None
        )
        if is_given_p:
            pt_rank[pid_p] = (0, -1, -1, pid_p)
        else:
            nid_p = pg_p.supporting_node_id if pg_p else None
            n_idx_p = node_rank.get(nid_p, n_nodes) if nid_p else n_nodes
            p_idx_p = pstep_rank_by_oid.get(
                pid_p, pstep_rank_by_nid.get(nid_p or "", n_psteps)
            )
            pt_rank[pid_p] = (1, p_idx_p, n_idx_p, pid_p)

    coord_to_pid: dict[tuple[str, ...], str] = {}
    for oid, coords in sorted(
        points_rat_map.items(),
        key=lambda kv: pt_rank.get(kv[0], (2, n_psteps, n_nodes, kv[0])),
    ):
        if oid in orphan_point_ids:
            continue
        coord_to_pid.setdefault(tuple(str(x) for x in coords), oid)

    def _causally_available_point_ids(target_nid: str | None) -> frozenset[str]:
        target_nd = node_map.get(target_nid) if target_nid else None
        direct_ids: set[str] = set()
        if target_nd is not None:
            direct_ids.update(str(x) for x in target_nd.input_object_ids if str(x) in points_rat_map)
            direct_ids.update(str(x) for x in target_nd.output_objects if str(x) in points_rat_map)
        avail: set[str] = {
            pid for pid in direct_ids if pid not in orphan_point_ids
        }
        if target_nd is None or target_nd.node_type == "GIVEN":
            for pid, rk in pt_rank.items():
                if rk[0] == 0 and pid not in orphan_point_ids:
                    avail.add(pid)
            return frozenset(avail)
        t_n = node_rank.get(target_nid or "", n_nodes)
        t_p = pstep_rank_by_nid.get(target_nid or "")
        for pid, rk in pt_rank.items():
            if pid in orphan_point_ids:
                continue
            if rk[0] == 0:
                avail.add(pid)
            elif t_p is not None and rk[1] < n_psteps:
                if rk[1] < t_p or (rk[1] == t_p and rk[2] <= t_n):
                    avail.add(pid)
            elif rk[2] <= t_n:
                avail.add(pid)
        return frozenset(avail)

    scene_objs: list[dict[str, Any]] = []
    included_ids: set[str] = set()
    for pid, pt in sorted(frame.points.items()):
        if pid in orphan_point_ids:
            continue
        if pid in proof_graph.objects and proof_graph.objects[pid].origin == "GIVEN_OBJECT":
            scene_objs.append(_scene_object_from_construction_obj(proof_graph.objects[pid], proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(proof_graph.objects[pid].supporting_node_id)))
            included_ids.add(pid)
        elif pid not in proof_graph.objects:
            frame_pt_obj = ConstructionObject(
                object_id=pid,
                object_kind="point3",
                origin="GIVEN_OBJECT",
                canonical_geom_key="",
                label=f"Điểm {pid}",
                exact_value=pt,
                source_fact_refs=frame.source_fact_refs.get("solid", ("s1",)),
                supporting_node_id=None,
            )
            scene_objs.append(_scene_object_from_construction_obj(frame_pt_obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(None)))
            included_ids.add(pid)

    if frame.polyhedron is not None and "solid_main" not in included_ids:
        if "solid_main" in proof_graph.objects and proof_graph.objects["solid_main"].origin == "GIVEN_OBJECT":
            scene_objs.append(_scene_object_from_construction_obj(proof_graph.objects["solid_main"], proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(proof_graph.objects["solid_main"].supporting_node_id)))
            included_ids.add("solid_main")
        elif "solid_main" not in proof_graph.objects:
            frame_solid_obj = ConstructionObject(
                object_id="solid_main",
                object_kind="solid",
                origin="GIVEN_OBJECT",
                canonical_geom_key="",
                label="Khối đa diện",
                exact_value=frame.polyhedron,
                source_fact_refs=frame.source_fact_refs.get("solid", ("s1",)),
                supporting_node_id=None,
                metadata={"vertex_ids": polyhedron_vertex_ids(frame.polyhedron, frame.points, fallback_ids=sorted(frame.points.keys()))},
            )
            scene_objs.append(_scene_object_from_construction_obj(frame_solid_obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(None)))
            included_ids.add("solid_main")

    suppressed_raw = set(getattr(presentation_graph, "suppressed_redundant_auxiliary_ids", ()) or ())
    required_input_ids = {
        did for nd in proof_graph.nodes if nd.node_type != "GIVEN" for did in nd.input_object_ids
    }
    step_referenced_ids = {
        oid
        for st in presentation_graph.steps
        for oid in (*st.object_ids, *st.visual_emphasis)
    }
    suppressed_ids = {
        oid for oid in suppressed_raw if oid not in required_input_ids and oid not in step_referenced_ids
    }

    for oid, obj in sorted(proof_graph.objects.items()):
        if oid in orphan_point_ids:
            continue
        if oid not in included_ids and oid not in suppressed_ids and obj.origin == "GIVEN_OBJECT" and obj.object_kind in ("point3", "solid", "segment3", "curved_solid3", "sphere3"):
            scene_objs.append(_scene_object_from_construction_obj(obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(obj.supporting_node_id)))
            included_ids.add(oid)
    for node in proof_graph.nodes:
        for oid in node.output_objects:
            if oid in orphan_point_ids:
                continue
            if oid in proof_graph.objects and oid not in included_ids and oid not in suppressed_ids and proof_graph.objects[oid].object_kind != "relation":
                scene_objs.append(_scene_object_from_construction_obj(proof_graph.objects[oid], proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(proof_graph.objects[oid].supporting_node_id)))
                included_ids.add(oid)
    for oid, obj in sorted(proof_graph.objects.items()):
        if oid in orphan_point_ids:
            continue
        if oid not in included_ids and oid not in suppressed_ids and obj.object_kind != "relation":
            scene_objs.append(_scene_object_from_construction_obj(obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid, avail_point_ids=_causally_available_point_ids(obj.supporting_node_id)))
            included_ids.add(oid)

    base_names = learner_display_names(
        proof_graph,
        reserved_points=tuple(frame.points),
        problem_text=str(getattr(frame, "problem_text", "") or ""),
    )
    constituents = derive_section_constituents(proof_graph, base_names)
    for sec_info in constituents["by_section"].values():
        for spec in sec_info["point_specs"]:
            pid = spec["id"]
            if pid not in included_ids:
                pv = spec["vec"]
                points_rat_map[pid] = [pv.x, pv.y, pv.z]
                sec_nid = str(spec.get("supporting_node_id") or "")
                pt_rank[pid] = (
                    1,
                    pstep_rank_by_oid.get(pid, pstep_rank_by_nid.get(sec_nid, n_psteps)),
                    node_rank.get(sec_nid, n_nodes),
                    pid,
                )
                coord_to_pid.setdefault(tuple(str(x) for x in [pv.x, pv.y, pv.z]), pid)
                scene_objs.append(
                    {
                        "id": pid,
                        "label": spec["label"],
                        "notation": spec["label"],
                        "reference": pid,
                        "role": spec["role"],
                        "display_label": spec["label"],
                        "type": "point3",
                        "origin": "derived",
                        "producer": "section.edge_intersection",
                        "depends": list(spec["depends"]),
                        "dependency_edges": [{"source_id": d, "relation": "construction"} for d in spec["depends"]],
                        "display_group": ["construction"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "source": {
                            "provenance": "DERIVED_OBJECT",
                            "proof_node_id": spec["supporting_node_id"],
                            "producing_operation_id": "op.polyhedron_plane_section",
                        },
                        "computational_depends": list(spec["depends"]),
                        "visible_prerequisites": list(spec["depends"]),
                        "render": "point_marker",
                        "xyz": vec3_to_rational_list(pv),
                    }
                )
                included_ids.add(pid)
        for spec in sec_info["segment_specs"]:
            sid = spec["id"]
            if sid not in included_ids:
                pa_rat = vec3_to_rational_list(spec["point_a"])
                pb_rat = vec3_to_rational_list(spec["point_b"])
                scene_objs.append(
                    {
                        "id": sid,
                        "label": spec["label"],
                        "notation": spec["label"],
                        "reference": sid,
                        "role": spec["role"],
                        "display_label": spec["label"],
                        "type": "segment3",
                        "origin": "derived",
                        "producer": "section.face_trace",
                        "depends": list(spec["depends"]),
                        "dependency_edges": [{"source_id": d, "relation": "construction"} for d in spec["depends"]],
                        "display_group": ["construction"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "source": {
                            "provenance": "DERIVED_OBJECT",
                            "proof_node_id": spec["supporting_node_id"],
                            "producing_operation_id": "op.polyhedron_plane_section",
                        },
                        "computational_depends": list(spec["depends"]),
                        "visible_prerequisites": list(spec["depends"]),
                        "render": "segment",
                        "point_a": pa_rat,
                        "point_b": pb_rat,
                        "endpoints": [pa_rat, pb_rat],
                        "endpoint_ids": list(spec["endpoint_ids"]),
                    }
                )
                included_ids.add(sid)

    obj_map = {o["id"]: o for o in scene_objs}
    for oid, o in obj_map.items():
        if o.get("type") == "segment3" and o.get("producer") in ("op.project_point_to_plane",) and len(o.get("endpoint_ids") or ()) == 2:
            pa_id, pb_id = o["endpoint_ids"]
            src_node = node_map.get(o["source"].get("proof_node_id") or "")
            pl_id = (src_node.geometry_context.get("inputs") or {}).get("plane") if src_node else None
            if pl_id and pl_id in proof_graph.objects and isinstance(proof_graph.objects[pl_id].exact_value, E.Plane3):
                pl_obj = proof_graph.objects[pl_id].exact_value
                avail_pl_pts = _causally_available_point_ids(src_node.node_id if src_node else None)
                in_pl_ids = [
                    pid for pid, pval in sorted(points_rat_map.items())
                    if pid in avail_pl_pts and pl_obj.signed_eval(E.Vec3(*pval)) == 0
                ]
                if len(in_pl_ids) < 3:
                    in_pl_ids = [
                        pid for pid, pval in sorted(points_rat_map.items())
                        if pl_obj.signed_eval(E.Vec3(*pval)) == 0
                    ]
                foot_id = pb_id if pl_obj.signed_eval(E.Vec3(*points_rat_map[pb_id])) == 0 else pa_id
                from_id = pa_id if foot_id == pb_id else pb_id
                if len(in_pl_ids) >= 3:
                    try:
                        cert = certificates.certify_line_plane_perpendicularity(
                            from_id=from_id,
                            foot_id=foot_id,
                            plane_id=pl_id,
                            plane_vertex_ids=plane_spanning_triple(in_pl_ids, points_rat_map),
                            points_by_id=points_rat_map,
                            chart_metric=frame.chart_metric,
                            provenance_status="PROVEN",
                            rule="dynamic_planner_orthogonal_projection",
                        )
                        o["perpendicular_witness"] = cert
                    except certificates.CertificateError:
                        pass
        elif o.get("type") == "segment3" and o.get("producer") in ("op.project_point_to_line",) and len(o.get("endpoint_ids") or ()) == 2:
            pa_id, pb_id = o["endpoint_ids"]
            src_node = node_map.get((o.get("source") or {}).get("proof_node_id") or "")
            ln_id = (src_node.geometry_context.get("inputs") or {}).get("line") if src_node else None
            if not ln_id:
                ln_id = next(
                    (
                        str(d)
                        for d in (o.get("depends") or ())
                        if str(d) in proof_graph.objects and isinstance(proof_graph.objects[str(d)].exact_value, E.Line3)
                    ),
                    None,
                )
            if ln_id and ln_id in proof_graph.objects and isinstance(proof_graph.objects[ln_id].exact_value, E.Line3) and pa_id in points_rat_map and pb_id in points_rat_map:
                ln_val = proof_graph.objects[ln_id].exact_value
                pa_v = E.Vec3(*points_rat_map[pa_id])
                pb_v = E.Vec3(*points_rat_map[pb_id])
                pb_on = (pb_v - ln_val.point).cross(ln_val.direction).is_zero()
                pa_on = (pa_v - ln_val.point).cross(ln_val.direction).is_zero()
                if pb_on != pa_on:
                    foot_id = pb_id if pb_on else pa_id
                    from_id = pa_id if foot_id == pb_id else pb_id
                    try:
                        g_mat = certificates.validate_gram_metric_spd(frame.chart_metric)
                        foot_pt = points_rat_map[foot_id]
                        from_pt = points_rat_map[from_id]
                        v_vec = certificates.vec_sub(from_pt, foot_pt)
                        ln_dir = [ln_val.direction.x, ln_val.direction.y, ln_val.direction.z]
                        if any(c != 0 for c in v_vec) and certificates.gram_dot(g_mat, v_vec, ln_dir) == 0:
                            avail_pts = _causally_available_point_ids(src_node.node_id if src_node else None)
                            on_ln_pts = [
                                pid
                                for pid, pval in sorted(points_rat_map.items())
                                if pid in avail_pts
                                and pid not in (from_id, foot_id)
                                and pval != foot_pt
                                and (E.Vec3(*pval) - ln_val.point).cross(ln_val.direction).is_zero()
                            ]
                            if not on_ln_pts:
                                on_ln_pts = [
                                    pid
                                    for pid, pval in sorted(points_rat_map.items())
                                    if pid not in (from_id, foot_id)
                                    and pval != foot_pt
                                    and (E.Vec3(*pval) - ln_val.point).cross(ln_val.direction).is_zero()
                                ]
                            ln_dep_pts = {str(d) for d in (obj_map.get(ln_id, {}).get("depends") or ())}
                            if on_ln_pts:
                                u_to = min(
                                    on_ln_pts,
                                    key=lambda pid: (
                                        0 if pid in ln_dep_pts else 1,
                                        certificates.gram_dot(
                                            g_mat,
                                            certificates.vec_sub(points_rat_map[pid], foot_pt),
                                            certificates.vec_sub(points_rat_map[pid], foot_pt),
                                        ),
                                        pid,
                                    ),
                                )
                                u_vec = certificates.vec_sub(points_rat_map[u_to], foot_pt)
                            else:
                                u_to = None
                                u_vec = ln_dir
                            if any(c != 0 for c in u_vec) and certificates.gram_dot(g_mat, u_vec, v_vec) == 0:
                                marker_d: dict[str, Any] = {
                                    "u": [str(c) for c in u_vec],
                                    "v": [str(c) for c in v_vec],
                                }
                                if u_to is not None:
                                    marker_d["u_to"] = u_to
                                o["perpendicular_witness"] = {
                                    "certificate": "exact-gram-line-line-orthogonality/1",
                                    "relation": "line_perpendicular_line",
                                    "status": "PROVEN",
                                    "rule": "dynamic_planner_orthogonal_projection",
                                    "from": from_id,
                                    "foot_id": foot_id,
                                    "foot": [str(c) for c in foot_pt],
                                    "on": ln_id,
                                    "supporting_calls": [],
                                    "supporting_step_index": None,
                                    "conclusion_step_index": None,
                                    "can_present_as_proven": True,
                                    "marker": marker_d,
                                }
                    except certificates.CertificateError:
                        pass

    events: list[dict[str, Any]] = []
    formation_steps: list[dict[str, Any]] = []
    cumulative_visible: list[str] = []
    seen_created: set[str] = set()

    all_names = {**base_names, **constituents["extra_names"]}
    deferred_curved: dict[str, Any] = {}
    init_step_specs = append_missing_source_planes_and_collect_init_steps(
        frame, proof_graph, scene_objs, included_ids, all_names, deferred_out=deferred_curved
    )
    deferred_plane_steps: dict[str, dict[str, Any]] = dict(deferred_curved.get("deferred_plane_steps") or {})
    deferred_plane_points: dict[str, list[dict[str, Any]]] = dict(deferred_curved.get("deferred_plane_points") or {})
    deferred_face_plane_ids: set[str] = set(deferred_curved.get("deferred_face_planes") or ())
    edge_line_ref_ids: set[str] = set(deferred_curved.get("edge_line_ref_ids") or ())
    consumed_proof_node_ids: set[str] = set(deferred_curved.get("consumed_proof_node_ids") or ())
    extra_witnesses_by_target, witness_step_meta, dihedral_node_meta, superseded_dihedral_helpers = _append_sphere_and_section_radius_witnesses(
        frame, proof_graph, node_map, scene_objs, included_ids, points_rat_map, coord_to_pid, all_names,
        causally_available_fn=_causally_available_point_ids,
    )
    _attach_topology(scene_objs)
    solid_edge_by_pair: dict[frozenset[str], str] = {}
    for so_t in scene_objs:
        if so_t.get("type") == "solid":
            for eo_t in so_t.get("edge_ownership") or ():
                eps_t = eo_t.get("endpoint_ids") or ()
                if len(eps_t) == 2 and eo_t.get("edge_id"):
                    solid_edge_by_pair[frozenset((str(eps_t[0]), str(eps_t[1])))] = str(eo_t["edge_id"])
    if solid_edge_by_pair:
        for so_t in scene_objs:
            if so_t.get("type") == "segment3" and so_t.get("origin") == "given" and not so_t.get("boundary_edge_ids"):
                eps_t = so_t.get("endpoint_ids") or ()
                if len(eps_t) == 2:
                    matched_eid = solid_edge_by_pair.get(frozenset((str(eps_t[0]), str(eps_t[1]))))
                    if matched_eid:
                        so_t["boundary_edge_ids"] = [matched_eid]
    obj_map = {o["id"]: o for o in scene_objs}
    deferred_perp_min_step_targets: list[tuple[dict[str, Any], str | None]] = []
    midpoint_witness_records: list[tuple[str, str, str, int]] = []
    for so_d in scene_objs:
        pw_d = so_d.get("perpendicular_witness")
        if (
            isinstance(pw_d, dict)
            and pw_d.get("rule") == "dihedral_ray_perp_edge"
            and "min_step" not in pw_d
            and so_d.get("origin") == "given"
        ):
            matched_dn_ref: str | None = None
            for dn_id, dn_meta in dihedral_node_meta.items():
                awm = dn_meta.get("angle_witness_meta") or {}
                if any(awm.get(k) in (pw_d.get("from"), pw_d.get("foot_id"), so_d.get("id")) for k in ("ray1_id", "ray2_id", "tip1_id", "tip2_id")):
                    matched_dn_ref = f"proof_node:{dn_id}"
                    break
            deferred_perp_min_step_targets.append((pw_d, matched_dn_ref))

    # Certify Exact-Kernel dual right-angle witnesses & target emphasis for every `op.common_perpendicular_skew_lines`
    # node (covering both newly constructed `seg_common_perp` and reused existing solid edges such as `seg_A_B`).
    _seg_by_ep_pair_cp: dict[frozenset[str], dict[str, Any]] = {}
    for _so_cp in scene_objs:
        if _so_cp.get("type") == "segment3" and len(_so_cp.get("endpoint_ids") or ()) == 2:
            _seg_by_ep_pair_cp[frozenset((str(_so_cp["endpoint_ids"][0]), str(_so_cp["endpoint_ids"][1])))] = _so_cp
    for _nd_cp in proof_graph.nodes:
        if _nd_cp.producing_operation_id != "op.common_perpendicular_skew_lines":
            continue
        _ctx_cp = (_nd_cp.geometry_context or {}).get("inputs") or {}
        _canon_cp = (_nd_cp.geometry_context or {}).get("canonical_outputs") or {}
        _l1_id = str(_ctx_cp.get("line1") or (_nd_cp.input_object_ids[0] if len(_nd_cp.input_object_ids) > 0 else ""))
        _l2_id = str(_ctx_cp.get("line2") or (_nd_cp.input_object_ids[1] if len(_nd_cp.input_object_ids) > 1 else ""))
        _l1_pg = proof_graph.objects.get(_l1_id)
        _l2_pg = proof_graph.objects.get(_l2_id)
        if not (
            _l1_pg and _l2_pg
            and isinstance(_l1_pg.exact_value, E.Line3)
            and isinstance(_l2_pg.exact_value, E.Line3)
        ):
            continue
        _l1_val, _l2_val = _l1_pg.exact_value, _l2_pg.exact_value

        def _cp_oid(slot: str, okind: str) -> str:
            _ck = _canon_cp.get(slot)
            if _ck:
                for _oid in _nd_cp.output_objects:
                    _po = proof_graph.objects.get(_oid)
                    if _po and _po.object_kind == okind and _po.canonical_geom_key == _ck:
                        return _oid
                for _oid, _po in sorted(proof_graph.objects.items()):
                    if _po.object_kind == okind and _po.canonical_geom_key == _ck:
                        return _oid
            return ""

        _f1_id = _cp_oid("foot1", "point3")
        _f2_id = _cp_oid("foot2", "point3")
        _seg_cp_id = _cp_oid("segment", "segment3")
        if (not _f1_id or not _f2_id) and _seg_cp_id in obj_map:
            _eps_fb = obj_map[_seg_cp_id].get("endpoint_ids") or ()
            if len(_eps_fb) == 2:
                _f1_id = _f1_id or str(_eps_fb[0])
                _f2_id = _f2_id or str(_eps_fb[1])
        if not (_f1_id in points_rat_map and _f2_id in points_rat_map):
            continue
        _f1_vec = E.Vec3(*points_rat_map[_f1_id])
        _f2_vec = E.Vec3(*points_rat_map[_f2_id])
        _d12 = _f2_vec - _f1_vec
        _d21 = _f1_vec - _f2_vec
        if _d12.is_zero() or _l1_val.direction.is_zero() or _l2_val.direction.is_zero():
            continue
        if (
            _metric_dot(_l1_val.direction, _d12, frame.chart_metric) != 0
            or _metric_dot(_l2_val.direction, _d21, frame.chart_metric) != 0
        ):
            continue

        _seg_cp_obj = obj_map.get(_seg_cp_id) or _seg_by_ep_pair_cp.get(frozenset((_f1_id, _f2_id)))
        if _seg_cp_obj is None:
            continue
        _eps_cp = [str(x) for x in (_seg_cp_obj.get("endpoint_ids") or ())]
        if len(_eps_cp) != 2 or _f1_id not in _eps_cp or _f2_id not in _eps_cp or _f1_id == _f2_id:
            continue

        def _resolve_vis_carrier_id(_lid_raw: str, _lval_raw: E.Line3) -> str:
            if _lid_raw in obj_map:
                return _lid_raw
            for _oid_m, _so_m in obj_map.items():
                if _so_m.get("type") in ("line3", "segment3"):
                    _eps_m = _so_m.get("endpoint_ids") or ()
                    if len(_eps_m) == 2 and all(str(ep) in points_rat_map for ep in _eps_m):
                        _pa = E.Vec3(*points_rat_map[str(_eps_m[0])])
                        _pb = E.Vec3(*points_rat_map[str(_eps_m[1])])
                        if (
                            (_pa - _lval_raw.point).cross(_lval_raw.direction).is_zero()
                            and (_pb - _lval_raw.point).cross(_lval_raw.direction).is_zero()
                        ):
                            return _oid_m
            return ""

        _l1_on_id = _resolve_vis_carrier_id(_l1_id, _l1_val)
        _l2_on_id = _resolve_vis_carrier_id(_l2_id, _l2_val)
        if not _l1_on_id or not _l2_on_id:
            continue

        _dg_cp = list(_seg_cp_obj.get("display_group") or [])
        for _tag in ("target", "distance_witness", "perp_witness"):
            if _tag not in _dg_cp:
                _dg_cp.append(_tag)
        _seg_cp_obj["display_group"] = _dg_cp

        def _orient_along_line(_foot_v: E.Vec3, _lval: E.Line3) -> E.Vec3:
            _best_dir: E.Vec3 | None = None
            for _pid_c, _prat_c in sorted(
                points_rat_map.items(),
                key=lambda kv: (0 if obj_map.get(kv[0], {}).get("origin") == "given" else 1, kv[0]),
            ):
                _pv_c = E.Vec3(*_prat_c)
                if _pv_c != _foot_v and (_pv_c - _lval.point).cross(_lval.direction).is_zero():
                    _best_dir = _pv_c - _foot_v
                    break
            return _best_dir if (_best_dir is not None and not _best_dir.is_zero()) else _lval.direction

        _u1_cp = _orient_along_line(_f1_vec, _l1_val)
        _u2_cp = _orient_along_line(_f2_vec, _l2_val)
        _f1_rat = [str(_f1_vec.x), str(_f1_vec.y), str(_f1_vec.z)]
        _f2_rat = [str(_f2_vec.x), str(_f2_vec.y), str(_f2_vec.z)]
        _cp_pw = {
            "from": _f2_id,
            "from_point": _f2_rat,
            "on": _l1_on_id,
            "foot": _f1_rat,
            "foot_id": _f1_id,
            "relation": "common_perpendicular",
            "marker": {
                "u": [str(_u1_cp.x), str(_u1_cp.y), str(_u1_cp.z)],
                "v": [str(_d12.x), str(_d12.y), str(_d12.z)],
            },
            "second": {
                "on": _l2_on_id,
                "foot": _f2_rat,
                "foot_id": _f2_id,
                "marker": {
                    "u": [str(_u2_cp.x), str(_u2_cp.y), str(_u2_cp.z)],
                    "v": [str(_d21.x), str(_d21.y), str(_d21.z)],
                },
            },
            "certificate": certificates.CERTIFICATE_SCHEMA,
            "status": "PROVEN",
            "rule": "common_perpendicular_skew_lines",
            "metric_spd": True,
            "can_present_as_proven": True,
        }
        _seg_cp_obj["perpendicular_witness"] = _cp_pw
        deferred_perp_min_step_targets.append((_cp_pw, f"proof_node:{_nd_cp.node_id}"))

    pstep_idx = -1

    def _emit_init_style_step(st_spec: dict[str, Any]) -> None:
        nonlocal pstep_idx
        cids = [oid for oid in st_spec["created_ids"] if oid in obj_map and oid not in seen_created]
        if not cids:
            return
        pstep_idx += 1
        fids = [oid for oid in st_spec["focus_ids"] if oid in obj_map]
        prior_here = set(cumulative_visible)
        for oid in cids:
            if oid not in cumulative_visible:
                cumulative_visible.append(oid)
            seen_created.add(oid)
            deferred_face_plane_ids.discard(oid)
        ev_deps = sorted({dep for oid in cids for dep in (obj_map[oid].get("depends") or ()) if dep in prior_here})
        reused_init = [d for d in ev_deps if d in prior_here]
        st_title, st_sub_norm, st_just_norm = normalize_three_tier_step_copy(
            st_spec["learner_text"],
            st_spec.get("pedagogical_subtitle"),
            st_spec.get("justification_text"),
        )
        st_sub = st_sub_norm or ""
        st_just = st_just_norm or ""
        ev_action = st_spec["action"] if pstep_idx == 0 else ("CREATE" if st_spec["action"] == "INIT" else st_spec["action"])
        ret_init = [r for r in (st_spec.get("retired_ids") or ()) if r in obj_map and r not in (st_spec.get("retired_ids_seen") or ())]
        ped_cat_init = str(st_spec.get("pedagogical_category") or "given")
        v_refs_init = list(st_spec.get("verification_refs") or ["source_gate:verified", "spd_metric:verified"])
        events.append(
            {
                "step_index": pstep_idx,
                "action": ev_action,
                "object": cids[0] if cids else ("solid_main" if "solid_main" in obj_map else None),
                "objects": cids,
                "depends": ev_deps,
                "explanation": st_title,
                "semantic_kind": "GEOMETRY_CONSTRUCTION",
                "formation_roles": list(st_spec["formation_roles"]),
                **({"pedagogical_subtitle": st_sub} if st_sub else {}),
                **({"justification_text": st_just} if st_just else {}),
                "learner_text": st_title,
            }
        )
        formation_steps.append(
            {
                "step_index": pstep_idx,
                "step_id": f"pstep_{pstep_idx}",
                "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                "visible_ids": list(cumulative_visible),
                "readout_ids": [],
                "focus_ids": fids or cids[:6],
                "depends_on": list(reused_init),
                "visible_prerequisites": list(reused_init),
                "preconditions": (
                    ["frame:canonical_chart_v1", "source_gate:verified"]
                    if pstep_idx == 0
                    else [f"constructed:{d}" for d in reused_init] or [f"state_inherited:step_{pstep_idx - 1}"]
                ),
                "created_ids": cids,
                "reused_ids": list(reused_init),
                "highlighted_ids": [d for d in reused_init if d in prior_here][:4],
                "retired_ids": ret_init,
                "verification_refs": v_refs_init,
                "semantic_kind": "GEOMETRY_CONSTRUCTION",
                "presentation_role": "CONSTRUCTION",
                "pedagogical_category": ped_cat_init,
                "formation_roles": list(st_spec["formation_roles"]),
                **({"pedagogical_subtitle": st_sub} if st_sub else {}),
                **({"justification_text": st_just} if st_just else {}),
                "learner_text": st_title,
            }
        )

    for st_spec in init_step_specs:
        _emit_init_style_step(st_spec)

    if pstep_idx < 0:
        pstep_idx = 0

    sec_progress_edges: dict[str, list[str]] = {}
    deferred_sec_pt_to_seg: dict[str, dict[str, Any]] = {}
    seg_trace_overrides: dict[str, dict[str, Any]] = {}
    trace_wave_order: dict[str, int] = {}
    carrier_retire_at_step: dict[str, int] = {}

    def _find_visible_edge_segment_for_line(line_id: str, allowed_ids: set[str]) -> str | None:
        if line_id not in obj_map:
            return None
        lo = obj_map[line_id]
        if line_id not in edge_line_ref_ids and "edge_line_ref" not in (lo.get("display_group") or ()):
            return None
        from fractions import Fraction as _Frac
        line_pt_deps = {
            str(d) for d in (lo.get("depends") or ())
            if obj_map.get(str(d), {}).get("type") == "point3"
        }
        raw_dir = lo.get("direction") or lo.get("dir")
        ln_p = ln_d = None
        if isinstance(lo.get("point"), (list, tuple)) and len(lo["point"]) == 3 and isinstance(raw_dir, (list, tuple)) and len(raw_dir) == 3:
            try:
                ln_p = E.Vec3(*(_Frac(str(c)) for c in lo["point"]))
                ln_d = E.Vec3(*(_Frac(str(c)) for c in raw_dir))
                if ln_d.is_zero():
                    ln_p = ln_d = None
            except Exception:
                ln_p = ln_d = None
        candidates = [
            so for so in scene_objs
            if so.get("type") == "segment3"
            and str(so.get("id") or "") in allowed_ids
            and len(so.get("endpoint_ids") or ()) == 2
        ]
        candidates.sort(key=lambda s: (0 if s.get("origin") == "given" else 1, str(s.get("id") or "")))
        for so in candidates:
            e0, e1 = str(so["endpoint_ids"][0]), str(so["endpoint_ids"][1])
            if len(line_pt_deps) == 2 and {e0, e1} == line_pt_deps:
                return str(so["id"])
            if ln_p is not None and ln_d is not None and e0 in points_rat_map and e1 in points_rat_map:
                v0 = E.Vec3(*points_rat_map[e0])
                v1 = E.Vec3(*points_rat_map[e1])
                if (v0 - ln_p).cross(ln_d).is_zero() and (v1 - ln_p).cross(ln_d).is_zero():
                    return str(so["id"])
        return None

    def _find_visible_face_polygon_for_plane(plane_id: str, allowed_ids: set[str]) -> str | None:
        if plane_id not in obj_map:
            return None
        po = obj_map[plane_id]
        if (
            plane_id not in deferred_face_plane_ids
            and "face_plane_ref" not in (po.get("display_group") or ())
            and not po.get("coincides_with_solid_face")
        ):
            return None
        from fractions import Fraction as _Frac
        pl_p = pl_n = None
        if (
            isinstance(po.get("point"), (list, tuple)) and len(po["point"]) == 3
            and isinstance(po.get("normal"), (list, tuple)) and len(po["normal"]) == 3
        ):
            try:
                pl_p = E.Vec3(*(_Frac(str(c)) for c in po["point"]))
                pl_n = E.Vec3(*(_Frac(str(c)) for c in po["normal"]))
                if pl_n.is_zero():
                    pl_p = pl_n = None
            except Exception:
                pl_p = pl_n = None
        if pl_p is None or pl_n is None:
            return None
        poly_cands = [
            poly for poly in scene_objs
            if poly.get("type") == "polygon3"
            and str(poly.get("id") or "") in allowed_ids
            and len(poly.get("vertex_ids") or ()) >= 3
        ]
        poly_cands.sort(key=lambda p: (0 if p.get("origin") == "given" else 1, str(p.get("id") or "")))
        for poly in poly_cands:
            vids = [str(v) for v in (poly.get("vertex_ids") or ())]
            if vids and all(v in points_rat_map for v in vids):
                if all(pl_n.dot(E.Vec3(*points_rat_map[v]) - pl_p) == 0 for v in vids):
                    return str(poly["id"])
        return None

    def _ensure_readout_deps_created(read_ids: list[str], step_pos: int | None = None) -> None:
        if not read_ids:
            return
        if step_pos is not None and 0 <= step_pos < len(formation_steps):
            allowed_seg_ids = set(formation_steps[step_pos].get("visible_ids") or ()) | set(formation_steps[step_pos].get("created_ids") or ())
        else:
            allowed_seg_ids = set(cumulative_visible) | set(seen_created)
        for rid in read_ids:
            ro = obj_map.get(rid)
            if ro is None:
                continue
            remap: dict[str, str] = {}
            for key in ("depends", "visible_prerequisites"):
                vals = list(ro.get(key) or ())
                if not vals:
                    continue
                new_vals: list[str] = []
                for dep in vals:
                    ds = str(dep)
                    lo_dep = obj_map.get(ds) or {}
                    is_edge_ref = ds in edge_line_ref_ids or "edge_line_ref" in (lo_dep.get("display_group") or ())
                    is_face_ref = ds in deferred_face_plane_ids or "face_plane_ref" in (lo_dep.get("display_group") or ())
                    if is_edge_ref and ds not in allowed_seg_ids:
                        if ds not in remap:
                            seg_match = _find_visible_edge_segment_for_line(ds, allowed_seg_ids)
                            if seg_match:
                                remap[ds] = seg_match
                        ds = remap.get(ds, ds)
                    elif is_face_ref and ds not in allowed_seg_ids:
                        if ds not in remap:
                            poly_match = _find_visible_face_polygon_for_plane(ds, allowed_seg_ids)
                            if poly_match:
                                remap[ds] = poly_match
                        ds = remap.get(ds, ds)
                    if ds not in new_vals:
                        new_vals.append(ds)
                ro[key] = new_vals
            if remap and isinstance(ro.get("dependency_edges"), list):
                for de in ro["dependency_edges"]:
                    if isinstance(de, dict) and str(de.get("source_id") or "") in remap:
                        de["source_id"] = remap[str(de["source_id"])]
        if step_pos is not None and 0 <= step_pos < len(formation_steps):
            dep_roots = [
                str(d) for rid in read_ids
                for d in (obj_map.get(rid, {}).get("depends") or ())
            ]
            missing_deps = [
                d for d in _collect_uncreated_deps_topo(
                    dep_roots, obj_map, seen_created, deferred_ids=deferred_sec_pt_to_seg
                )
                if d not in read_ids
            ]
            if missing_deps:
                st_target = formation_steps[step_pos]
                c_list = list(st_target.get("created_ids") or ())
                ins_idx = next((idx for idx, x in enumerate(c_list) if x in read_ids), len(c_list))
                for mid in missing_deps:
                    seen_created.add(mid)
                    deferred_face_plane_ids.discard(mid)
                    if mid not in c_list:
                        c_list.insert(ins_idx, mid)
                        ins_idx += 1
                    if step_pos < len(events):
                        ev_objs_t = events[step_pos].setdefault("objects", [])
                        if mid not in ev_objs_t:
                            ev_objs_t.append(mid)
                    for k_s in range(step_pos, len(formation_steps)):
                        v_k = formation_steps[k_s].setdefault("visible_ids", [])
                        if mid not in v_k:
                            v_k.append(mid)
                    if mid not in cumulative_visible:
                        cumulative_visible.append(mid)
                st_target["created_ids"] = c_list

    for pstep in presentation_graph.steps:
        if pstep.action_type == "INIT_GIVEN":
            continue
        comp_phase = (pstep.explanation_evidence or {}).get("composite_phase")
        comp_parent_nid = (pstep.explanation_evidence or {}).get("composite_parent")
        parent_node = node_map.get(str(comp_parent_nid or "")) or (
            node_map.get(pstep.construction_graph_refs[0]) if pstep.construction_graph_refs else None
        )

        # Flush deferred curved cutting plane immediately BEFORE its section operation, or before any GOAL step
        if parent_node is not None and parent_node.producing_operation_id == "op.curved_solid_plane_section":
            pl_in_sec = (parent_node.geometry_context or {}).get("inputs", {}).get("plane") or (
                parent_node.input_object_ids[1] if len(parent_node.input_object_ids) > 1 else ""
            )
            if pl_in_sec and pl_in_sec in deferred_plane_steps:
                _emit_init_style_step(deferred_plane_steps.pop(pl_in_sec))
        if (pstep.action_type == "MEASURE_GOAL" or (parent_node is not None and parent_node.node_type == "GOAL")) and deferred_plane_steps:
            for rem_pl in list(deferred_plane_steps):
                _emit_init_style_step(deferred_plane_steps.pop(rem_pl))

        if comp_phase == "skew_check":
            continue
        if parent_node is not None and parent_node.node_id in consumed_proof_node_ids:
            rem_node_objs = [
                oid for oid in pstep.object_ids
                if oid in obj_map
                and oid not in seen_created
                and oid not in edge_line_ref_ids
                and obj_map[oid].get("type") != "quantity"
            ]
            if not rem_node_objs:
                continue

        # Avoid emitting redundant zero-object highlight for `edge_intersections` & defer parallel-trace pts via multi-pass wave closure
        if comp_phase == "edge_intersections" and parent_node is not None and parent_node.output_objects:
            sec_oid = parent_node.output_objects[0]
            sec_info = constituents["by_section"].get(sec_oid)
            new_pts = [oid for oid in pstep.object_ids if oid in obj_map and oid not in seen_created]
            if not new_pts:
                continue
            if sec_info is not None and frame.polyhedron is not None:
                mp_id = parent_node.input_object_ids[1] if len(parent_node.input_object_ids) >= 2 else None
                mp_obj = proof_graph.objects.get(mp_id) if mp_id else None
                seg_specs = list(sec_info["segment_specs"])
                virt_created = set(seen_created)
                new_pt_set = set(new_pts)
                wave_idx = 0
                while True:
                    progressed = False
                    for sg in seg_specs:
                        sg_id = sg["id"]
                        if sg_id in seg_trace_overrides:
                            continue
                        eps = list(sg.get("endpoint_ids") or ())
                        if len(eps) != 2:
                            continue
                        ep0, ep1 = str(eps[0]), str(eps[1])
                        cand_target: str | None = None
                        if ep0 in virt_created and ep1 in new_pt_set and ep1 not in deferred_sec_pt_to_seg:
                            cand_target = ep1
                        elif ep1 in virt_created and ep0 in new_pt_set and ep0 not in deferred_sec_pt_to_seg:
                            cand_target = ep0
                        if cand_target is None:
                            continue
                        det = _detect_parallel_section_trace(sg, cand_target, frame.polyhedron, mp_obj, points_rat_map, all_names)
                        if det is not None:
                            deferred_sec_pt_to_seg[cand_target] = {"seg_id": sg_id}
                            seg_trace_overrides[sg_id] = {
                                "pt_id": cand_target,
                                "title": det[0],
                                "subtitle": det[1],
                                "justification": det[2],
                            }
                            trace_wave_order[sg_id] = wave_idx
                            wave_idx += 1
                            virt_created.add(cand_target)
                            progressed = True
                    if not progressed:
                        break
                remaining_pts = [oid for oid in new_pts if oid not in deferred_sec_pt_to_seg]
                if not remaining_pts:
                    continue

        # Progressive per-trace section substeps (`CONSTRUCT_INTERSECTION` with geometry_progress closed=False)
        if comp_phase == "face_traces" and parent_node is not None and parent_node.output_objects:
            sec_oid = parent_node.output_objects[0]
            sec_info = constituents["by_section"].get(sec_oid)
            if sec_info is not None:
                seg_spec_by_id = {sp["id"]: sp for sp in sec_info["segment_specs"]}
                new_segs = [oid for oid in pstep.object_ids if oid in obj_map and oid not in seen_created]
                # Order segments respecting multi-pass parallel-trace wave dependencies so every other endpoint is visible first
                if trace_wave_order:
                    new_segs.sort(key=lambda sid: (trace_wave_order.get(sid, 10**5), pstep.object_ids.index(sid) if sid in pstep.object_ids else 10**5))
                cum_edges = sec_progress_edges.setdefault(sec_oid, [sid for sid in sec_info["all_segment_ids"] if sid in seen_created])
                # Emit one progressive trace substep per new face-trace segment (or one consolidated highlight step if all reused)
                trace_batches = [[sid] for sid in new_segs] if new_segs else [[]]
                for b_idx, batch in enumerate(trace_batches):
                    pstep_idx += 1
                    prior_set = set(cumulative_visible)
                    created_here: list[str] = []
                    for sid in batch:
                        ovr = seg_trace_overrides.get(sid)
                        if ovr and ovr.get("pt_id") and ovr["pt_id"] not in seen_created:
                            dpid = str(ovr["pt_id"])
                            seen_created.add(dpid)
                            if dpid not in cumulative_visible:
                                cumulative_visible.append(dpid)
                            created_here.append(dpid)
                        seen_created.add(sid)
                        if sid not in cumulative_visible:
                            cumulative_visible.append(sid)
                        if sid not in cum_edges:
                            cum_edges.append(sid)
                        created_here.append(sid)
                    if not batch:
                        for sid in sec_info["all_segment_ids"]:
                            if sid not in cum_edges:
                                cum_edges.append(sid)
                    sid0 = batch[0] if batch else ""
                    sp0 = seg_spec_by_id.get(sid0) if sid0 else None
                    ovr0 = seg_trace_overrides.get(sid0) if sid0 else None
                    f_lbl = sp0["face_label"] if sp0 else ""
                    s_lbl = sp0["label"] if sp0 else ""
                    if ovr0:
                        sub_txt = ovr0["title"]
                        sub_sub = ovr0["subtitle"]
                        sub_just = ovr0["justification"]
                    elif sp0 and f_lbl and s_lbl:
                        eps0 = list(sp0.get("endpoint_ids") or ())
                        both_solid_vertices = len(eps0) == 2 and all(ep in frame.points for ep in eps0)
                        if both_solid_vertices:
                            sub_txt = f"Trên mặt {f_lbl}, đoạn giao tuyến trùng với cạnh {s_lbl}."
                            sub_sub = f"Hai đỉnh {s_lbl} của khối đều nằm trên mặt phẳng cắt."
                            sub_just = f"Vì hai đỉnh {s_lbl} thuộc mặt {f_lbl} đều nằm trên mặt phẳng cắt nên giao tuyến trên {f_lbl} chính là cạnh {s_lbl}."
                        else:
                            sub_txt = f"Trên mặt {f_lbl}, nối đoạn giao tuyến {s_lbl}."
                            sub_sub = f"Hai đầu mút của đoạn {s_lbl} cùng thuộc mặt phẳng cắt và mặt {f_lbl}."
                            sub_just = f"Vì hai đầu mút đoạn {s_lbl} đều là điểm chung của mặt phẳng cắt và mặt {f_lbl} nên đoạn nối chính là giao tuyến trên {f_lbl}."
                    else:
                        sub_txt = f"Nối đoạn giao tuyến {s_lbl} của thiết diện." if s_lbl else pstep.learner_text
                        sub_sub = "Hai điểm chung xác định một cạnh thiết diện nằm trên giao tuyến hai mặt phẳng."
                        sub_just = "Theo tính chất giao tuyến, đoạn thẳng nối hai điểm chung cùng thuộc hai mặt phẳng nằm trọn trên giao tuyến của chúng."
                    sub_txt, sub_sub_norm, sub_just_norm = normalize_three_tier_step_copy(sub_txt, sub_sub, sub_just)
                    sub_sub = sub_sub_norm or ""
                    sub_just = sub_just_norm or ""
                    ev_deps = sorted({dep for oid in created_here for dep in (obj_map[oid].get("depends") or ()) if dep in prior_set})
                    reused = [d for d in ev_deps if d in prior_set]
                    hi_list = [eid for eid in pstep.visual_emphasis if eid in prior_set]
                    gp_entry = {
                        "object_id": sec_oid,
                        "visible_edge_ids": list(cum_edges),
                        "ordered_construction_ids": list(cum_edges),
                        "closed": False,
                        "fill_visible": False,
                    }
                    events.append(
                        {
                            "step_index": pstep_idx,
                            "action": "CREATE" if created_here else "HIGHLIGHT",
                            "object": created_here[-1] if created_here else (hi_list[0] if hi_list else sec_oid),
                            "objects": created_here if created_here else hi_list,
                            "depends": ev_deps,
                            "explanation": sub_txt,
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "formation_roles": ["CONSTRUCT_INTERSECTION"],
                            **({"pedagogical_subtitle": sub_sub} if sub_sub else {}),
                            **({"justification_text": sub_just} if sub_just else {}),
                            "learner_text": sub_txt,
                        }
                    )
                    formation_steps.append(
                        {
                            "step_index": pstep_idx,
                            "step_id": f"{pstep.step_id}_tr{b_idx}" if len(trace_batches) > 1 else pstep.step_id,
                            "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                            "visible_ids": list(cumulative_visible),
                            "readout_ids": [],
                            "focus_ids": list(created_here or hi_list),
                            "depends_on": list(reused),
                            "visible_prerequisites": list(reused),
                            "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                            "created_ids": list(created_here),
                            "reused_ids": list(reused),
                            "highlighted_ids": hi_list if not created_here else [],
                            "retired_ids": [],
                            "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "presentation_role": "CONSTRUCTION",
                            "pedagogical_category": "derived",
                            "formation_roles": ["CONSTRUCT_INTERSECTION"],
                            "geometry_progress": [gp_entry],
                            **({"pedagogical_subtitle": sub_sub} if sub_sub else {}),
                            **({"justification_text": sub_just} if sub_just else {}),
                            "learner_text": sub_txt,
                        }
                    )
                continue

        raw_vis_objs = [
            oid for oid in pstep.object_ids
            if oid in obj_map
            and oid not in seen_created
            and oid not in deferred_sec_pt_to_seg
            and oid not in edge_line_ref_ids
            and not (pstep.action_type == "ESTABLISH_RELATION" and oid in deferred_face_plane_ids)
            and obj_map[oid]["type"] != "quantity"
        ]
        # Attach deferred curved cutting-plane points when their cutting section (`op.curved_solid_plane_section`) runs
        curved_pt_override_meta: dict[str, str] = {}
        if parent_node is not None and parent_node.producing_operation_id == "op.curved_solid_plane_section":
            pl_in_sec = (parent_node.geometry_context or {}).get("inputs", {}).get("plane") or (
                parent_node.input_object_ids[1] if len(parent_node.input_object_ids) > 1 else ""
            )
            gen_descs = deferred_plane_points.pop(pl_in_sec, [])
            if gen_descs:
                for gitem in gen_descs:
                    pid_g = gitem["id"]
                    if pid_g in obj_map and pid_g not in seen_created and pid_g not in raw_vis_objs:
                        raw_vis_objs.insert(0, pid_g)
                pl_sym_s = _norm_disp(pl_in_sec, all_names)
                circ_pg_obj = next(
                    (
                        proof_graph.objects.get(oid)
                        for oid in pstep.object_ids
                        if oid in proof_graph.objects and proof_graph.objects[oid].object_kind == "curved_section3"
                    ),
                    None,
                )
                center_descs: list[dict[str, Any]] = []
                rim_descs: list[dict[str, Any]] = []
                if (
                    circ_pg_obj is not None
                    and isinstance(circ_pg_obj.exact_value, CurvedSectionWitness)
                    and circ_pg_obj.exact_value.center is not None
                    and circ_pg_obj.exact_value.radius_sq is not None
                ):
                    pt_vecs_sec = {
                        str(g["id"]): E.Vec3(*points_rat_map[g["id"]])
                        for g in gen_descs
                        if g.get("id") in points_rat_map
                    }
                    cls_res = classify_circle_section_points(
                        pt_vecs_sec,
                        circ_pg_obj.exact_value.center,
                        circ_pg_obj.exact_value.radius_sq,
                        frame.chart_metric,
                    )
                    ctr_set = set(cls_res["center_ids"])
                    rim_set = set(cls_res["boundary_ids"])
                    for pid_cls, r_lbl in cls_res["roles"].items():
                        if pid_cls in obj_map:
                            obj_map[pid_cls]["geometric_role"] = r_lbl
                            if r_lbl == "circle_center":
                                obj_map[pid_cls]["role"] = f"Tâm {all_names.get(pid_cls, pid_cls)} của đường tròn thiết diện"
                    if circ_pg_obj.object_id in obj_map:
                        obj_map[circ_pg_obj.object_id]["center_id"] = cls_res["center_ids"][0] if cls_res["center_ids"] else None
                        obj_map[circ_pg_obj.object_id]["boundary_point_ids"] = list(cls_res["boundary_ids"])
                    for gitem in gen_descs:
                        if gitem["id"] in ctr_set:
                            center_descs.append(gitem)
                        else:
                            rim_descs.append(gitem)
                else:
                    rim_descs = list(gen_descs)

                ctr_sym = center_descs[0]["symbol"] if center_descs else ""
                rim_syms = [gitem["symbol"] for gitem in rim_descs]
                rim_gens = [gitem for gitem in rim_descs if gitem.get("generator_label")]
                if rim_gens and len(rim_gens) == len(rim_descs):
                    same_ratio = len({gitem.get("ratio_label") for gitem in rim_gens}) == 1
                    gen_list_str = ", ".join(gitem["generator_label"] for gitem in rim_gens)
                    ctr_clause = f" tâm {ctr_sym}," if ctr_sym else ""
                    ctr_sub_note = f"{ctr_sym} là giao điểm của {pl_sym_s} với trục, " if ctr_sym else ""
                    if same_ratio and rim_gens[0].get("ratio_label") == "trung điểm":
                        curved_pt_override_meta = {
                            "learner_text": f"Mặt phẳng {pl_sym_s} cắt hình nón theo đường tròn thiết diện{ctr_clause} đi qua {', '.join(rim_syms)}.",
                            "pedagogical_subtitle": f"{ctr_sub_note}{', '.join(rim_syms)} là trung điểm các đường sinh {gen_list_str}.",
                            "justification_text": f"Vì {pl_sym_s} song song với mặt đáy nên {pl_sym_s} cắt mặt xung quanh theo đường tròn có tâm nằm trên trục và cắt các đường sinh {gen_list_str} tương ứng tại {', '.join(rim_syms)}.",
                        }
                    else:
                        curved_pt_override_meta = {
                            "learner_text": f"Mặt phẳng {pl_sym_s} cắt hình nón theo đường tròn thiết diện{ctr_clause} đi qua {', '.join(rim_syms)}.",
                            "pedagogical_subtitle": f"{ctr_sub_note}{', '.join(rim_syms)} thuộc các đường sinh {gen_list_str}.",
                            "justification_text": f"Do {pl_sym_s} song song với mặt phẳng đáy, giao của {pl_sym_s} với hình nón là đường tròn thiết diện đi qua {', '.join(rim_syms)} trên {gen_list_str}.",
                        }
                elif ctr_sym and rim_syms:
                    curved_pt_override_meta = {
                        "learner_text": f"Mặt phẳng {pl_sym_s} cắt hình nón theo đường tròn thiết diện tâm {ctr_sym}, song song đáy, đi qua {', '.join(rim_syms)}.",
                        "pedagogical_subtitle": f"{ctr_sym} là tâm đường tròn thiết diện trên trục; {', '.join(rim_syms)} nằm trên đường tròn thiết diện.",
                    }
                elif ctr_sym:
                    curved_pt_override_meta = {
                        "learner_text": f"Mặt phẳng {pl_sym_s} cắt hình nón theo đường tròn thiết diện tâm {ctr_sym} song song đáy.",
                        "pedagogical_subtitle": f"{ctr_sym} là tâm đường tròn thiết diện nằm trên trục hình nón.",
                    }
                else:
                    p_syms_list = [gitem["symbol"] for gitem in gen_descs]
                    curved_pt_override_meta = {
                        "learner_text": f"Mặt phẳng {pl_sym_s} cắt hình nón theo đường tròn thiết diện song song đáy qua {', '.join(p_syms_list)}.",
                        "pedagogical_subtitle": f"Thiết diện của {pl_sym_s} và hình nón là đường tròn song song mặt đáy đi qua {', '.join(p_syms_list)}.",
                    }

        all_read_objs = [oid for oid in pstep.object_ids if oid in obj_map and obj_map[oid]["type"] == "quantity"]
        new_read_objs = [oid for oid in all_read_objs if not obj_map[oid].get("witness_only")]
        # Generalized DAG multi-goal folding: attach each `MEASURE_GOAL` readout onto its own supporting construction/relation step
        if pstep.action_type == "MEASURE_GOAL" and not raw_vis_objs and all_read_objs and formation_steps:
            g_chk = node_map.get(pstep.construction_graph_refs[0]) if pstep.construction_graph_refs else None
            gk_chk = str((g_chk.geometry_context or {}).get("goal_kind") or "") if (g_chk is not None and g_chk.node_type == "GOAL") else ""
            supp_dist: dict[str, int] = {}
            if g_chk is not None:
                queue_g: list[tuple[str, int]] = [(str(d), 1) for d in (getattr(g_chk, "dependency_ids", ()) or ())]
                for oid_in in (*getattr(g_chk, "input_object_ids", ()), *getattr(g_chk, "object_refs", ())):
                    po = proof_graph.objects.get(str(oid_in))
                    if po is not None and po.supporting_node_id:
                        queue_g.append((str(po.supporting_node_id), 1))
                while queue_g:
                    nid_q, d_hop = queue_g.pop(0)
                    nd_cur = node_map.get(nid_q)
                    if nid_q == g_chk.node_id or nd_cur is None or nd_cur.node_type in ("GIVEN", "GOAL"):
                        continue
                    if nid_q in supp_dist and supp_dist[nid_q] <= d_hop:
                        continue
                    supp_dist[nid_q] = d_hop
                    for nxt_nid in getattr(nd_cur, "dependency_ids", ()) or ():
                        queue_g.append((str(nxt_nid), d_hop + 1))
                    for oid_in in (*getattr(nd_cur, "input_object_ids", ()), *getattr(nd_cur, "object_refs", ())):
                        po = proof_graph.objects.get(str(oid_in))
                        if po is not None and po.supporting_node_id:
                            queue_g.append((str(po.supporting_node_id), d_hop + 1))
            non_given_goal_objs = {
                str(oid_in)
                for oid_in in ((*getattr(g_chk, "input_object_ids", ()), *getattr(g_chk, "object_refs", ())) if g_chk is not None else ())
                if (proof_graph.objects.get(str(oid_in)) is not None and proof_graph.objects[str(oid_in)].origin != "GIVEN_OBJECT")
            }
            best_tgt_idx: int | None = None
            best_tgt_rank: tuple[int, int, int] | None = None
            for s_idx in range(len(formation_steps) - 1, -1, -1):
                cand_st = formation_steps[s_idx]
                cand_act = str(events[s_idx].get("action") or "") if s_idx < len(events) else ""
                if cand_act == "INIT":
                    continue
                completes_given = cand_st.get("pedagogical_category") == "given"
                # A goal read off the given solid alone keeps its own observation step; only a goal resting on a
                # construction (non-empty `supp_dist`) must fold, and may fold onto the step completing the given solid.
                if completes_given and (cand_st.get("presentation_role") != "CONSTRUCTION" or not supp_dist):
                    continue
                cand_roles = cand_st.get("formation_roles") or ()
                is_elig = (
                    cand_st.get("presentation_role") == "CONSTRUCTION"
                    or "CLOSE_SECTION" in cand_roles
                    or (cand_st.get("pedagogical_category") in ("constructed", "auxiliary", "derived") and bool(cand_st.get("created_ids") or cand_st.get("highlighted_ids")))
                )
                if not is_elig:
                    continue
                cand_vis = set(cand_st.get("visible_ids") or ()) | set(cand_st.get("created_ids") or ())
                read_deps_req = {
                    str(d)
                    for rid in all_read_objs
                    for d in (obj_map.get(rid, {}).get("depends") or ())
                    if str(d) in obj_map and str(d) not in edge_line_ref_ids and str(d) not in deferred_face_plane_ids
                }
                if not read_deps_req.issubset(cand_vis):
                    continue
                if completes_given:
                    # A step completing the given solid carries the readout only when no constructed step shows all it
                    # reads (a volume reads the whole solid, finished after the height was built).
                    rk = (3, 0, -s_idx)
                    if best_tgt_rank is None or rk < best_tgt_rank:
                        best_tgt_rank = rk
                        best_tgt_idx = s_idx
                    continue
                if gk_chk == "construct_section" and "CLOSE_SECTION" in cand_roles:
                    rk = (0, 0, -s_idx)
                    if best_tgt_rank is None or rk < best_tgt_rank:
                        best_tgt_rank = rk
                        best_tgt_idx = s_idx
                    continue
                min_hop: int | None = None
                for vref in cand_st.get("verification_refs") or ():
                    if isinstance(vref, str) and vref.startswith("proof_node:"):
                        rnid = vref[len("proof_node:") :]
                        if rnid in supp_dist and (min_hop is None or supp_dist[rnid] < min_hop):
                            min_hop = supp_dist[rnid]
                if min_hop is not None:
                    rk = (1, min_hop, -s_idx)
                    if best_tgt_rank is None or rk < best_tgt_rank:
                        best_tgt_rank = rk
                        best_tgt_idx = s_idx
                    continue
                if non_given_goal_objs and any(c in non_given_goal_objs for c in (cand_st.get("created_ids") or ())):
                    rk = (2, 1, -s_idx)
                    if best_tgt_rank is None or rk < best_tgt_rank:
                        best_tgt_rank = rk
                        best_tgt_idx = s_idx

            tgt_st = formation_steps[best_tgt_idx] if best_tgt_idx is not None else None
            has_explicit_dih = any(
                nd_d.producing_operation_id == "op.construct_dihedral_linear_angle"
                for nd_d in proof_graph.nodes
            )
            ang_wit = None
            if g_chk is not None and (tgt_st is None or not tgt_st.get("angle_witness_meta")):
                if gk_chk in ("angle_plane_plane", "dihedral_angle") and not has_explicit_dih:
                    ang_wit = build_plane_angle_witness(frame, proof_graph, g_chk, all_names)
                elif gk_chk == "angle_line_plane":
                    ang_wit = build_line_plane_angle_witness(frame, proof_graph, g_chk, all_names)
                elif gk_chk in ("angle_lines", "angle_line_line"):
                    ang_wit = build_line_line_angle_witness(frame, proof_graph, g_chk, all_names)

            if best_tgt_idx is not None or ang_wit is not None:

                if ang_wit is not None and gk_chk in ("angle_plane_plane", "dihedral_angle"):
                    # Emit a dedicated two-ray linear-angle witness step without erasing prior theorem/construction steps
                    f_id = str(ang_wit["foot_id"])
                    f_vec = ang_wit["foot_vec"]
                    t1_id = str(ang_wit["tip1_id"])
                    t1_vec = ang_wit["tip1_vec"]
                    t2_id = str(ang_wit["tip2_id"])
                    t2_vec = ang_wit["tip2_vec"]
                    raw_e_id = str(ang_wit["edge_id"])
                    ed_vec = ang_wit["edge_u_dir"]

                    edge_on_id = ""
                    edge_seg_cands = [
                        so for so in scene_objs
                        if so.get("type") == "segment3" and len(so.get("endpoint_ids") or ()) == 2
                    ]
                    edge_seg_cands.sort(
                        key=lambda s: (
                            0 if str(s.get("id") or "") in cumulative_visible else 1,
                            0 if s.get("origin") == "given" else 1,
                            str(s.get("id") or ""),
                        )
                    )
                    for so in edge_seg_cands:
                        e0, e1 = str(so["endpoint_ids"][0]), str(so["endpoint_ids"][1])
                        if e0 in points_rat_map and e1 in points_rat_map:
                            v0, v1 = E.Vec3(*points_rat_map[e0]), E.Vec3(*points_rat_map[e1])
                            if (v0 - f_vec).cross(ed_vec).is_zero() and (v1 - f_vec).cross(ed_vec).is_zero():
                                edge_on_id = str(so["id"])
                                break
                    if not edge_on_id and raw_e_id in obj_map:
                        edge_on_id = raw_e_id
                    vis_e_id = (
                        edge_on_id
                        if (
                            edge_on_id
                            and edge_on_id in obj_map
                            and (raw_e_id in edge_line_ref_ids or raw_e_id not in cumulative_visible)
                        )
                        else raw_e_id
                    )

                    seg_by_pair: dict[frozenset[str], dict[str, Any]] = {
                        frozenset(str(x) for x in (so.get("endpoint_ids") or ())): so
                        for so in scene_objs
                        if so.get("type") == "segment3" and len(so.get("endpoint_ids") or ()) == 2
                    }
                    prior_vis_ang = set(cumulative_visible)
                    ray_seg_ids: list[str] = []
                    created_ray_ids: list[str] = []
                    for pl_r_chk in (str(ang_wit["plane1_id"]), str(ang_wit["plane2_id"])):
                        if pl_r_chk in deferred_face_plane_ids and pl_r_chk in obj_map and pl_r_chk not in seen_created:
                            deferred_face_plane_ids.discard(pl_r_chk)
                            seen_created.add(pl_r_chk)
                            created_ray_ids.append(pl_r_chk)
                            if pl_r_chk not in cumulative_visible:
                                cumulative_visible.append(pl_r_chk)
                    newly_certified_pws_dih: list[dict[str, Any]] = []
                    is_int_hinge_fold = _is_interior_hinge_foot(f_vec, edge_on_id, obj_map, points_rat_map, frame.chart_metric)
                    for r_tag, tip_id_r, tip_vec_r, pl_r_id in (
                        ("r1", t1_id, t1_vec, ang_wit["plane1_id"]),
                        ("r2", t2_id, t2_vec, ang_wit["plane2_id"]),
                    ):
                        pair_k = frozenset((f_id, tip_id_r))
                        ex_so = seg_by_pair.get(pair_k)
                        pw_cert = _build_dihedral_ray_perp_cert(
                            tip_id=tip_id_r,
                            foot_id=f_id,
                            foot_vec=f_vec,
                            ray_vec=tip_vec_r - f_vec,
                            edge_dir=ed_vec,
                            edge_on_id=edge_on_id,
                            chart_metric=frame.chart_metric,
                            u_sign=(-1 if (r_tag == "r2" and is_int_hinge_fold) else 1),
                        )
                        if ex_so is not None:
                            sid_r = str(ex_so["id"])
                            if pw_cert is not None and not ex_so.get("perpendicular_witness"):
                                ex_so["perpendicular_witness"] = pw_cert
                                newly_certified_pws_dih.append(pw_cert)
                        else:
                            sid_r = f"seg_ang_{r_tag}_{f_id}_{tip_id_r}"
                            if sid_r not in obj_map:
                                f_s_r = _norm_disp(f_id, all_names)
                                t_s_r = _norm_disp(tip_id_r, all_names)
                                all_names[sid_r] = f"{f_s_r}{t_s_r}"
                                new_so = _add_aux_segment_obj(
                                    scene_objs, included_ids, seg_id=sid_r, ua=f_id, ub=tip_id_r,
                                    va=f_vec, vb=tip_vec_r, label=f"Tia {f_s_r}{t_s_r}",
                                    notation=f"{f_s_r}{t_s_r}", role=f"Tia {f_s_r}{t_s_r} vuông góc giao tuyến trong {_norm_disp(pl_r_id, all_names)}",
                                    producer="dihedral_linear_angle_witness",
                                    display_group=["construction", "dihedral_witness"],
                                    formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                    proof_node_id=g_chk.node_id, authoritative=False,
                                )
                                if pw_cert is not None:
                                    new_so["perpendicular_witness"] = pw_cert
                                    newly_certified_pws_dih.append(pw_cert)
                                obj_map[sid_r] = new_so
                                seen_created.add(sid_r)
                                created_ray_ids.append(sid_r)
                                if sid_r not in cumulative_visible:
                                    cumulative_visible.append(sid_r)
                        ray_seg_ids.append(sid_r)

                    for rid in all_read_objs:
                        seen_created.add(rid)

                    a_title, a_sub, a_just = normalize_three_tier_step_copy(
                        ang_wit["learner_text"],
                        ang_wit["pedagogical_subtitle"],
                        ang_wit["justification_text"],
                    )
                    focused_ang = list(
                        dict.fromkeys(
                            x for x in [f_id, vis_e_id, *ray_seg_ids, t1_id, t2_id]
                            if x in obj_map and obj_map[x].get("type") not in ("solid", "curved_solid", "quantity")
                        )
                    )
                    deps_ang = [
                        x for x in dict.fromkeys([f_id, vis_e_id, t1_id, t2_id, *(r for r in ray_seg_ids if r not in created_ray_ids)])
                        if x in prior_vis_ang
                    ]
                    ang_meta = {
                        "goal_id": g_chk.node_id,
                        "goal_kind": ang_wit["goal_kind"],
                        "edge_id": vis_e_id,
                        "vertex_id": f_id,
                        "apex_id": f_id,
                        "foot_id": f_id,
                        "ray1_id": ray_seg_ids[0] if len(ray_seg_ids) > 0 else t1_id,
                        "ray2_id": ray_seg_ids[1] if len(ray_seg_ids) > 1 else t2_id,
                        "tip1_id": t1_id,
                        "tip2_id": t2_id,
                        "is_obtuse": bool(ang_wit["is_obtuse"]),
                        "base_plane_id": ang_wit.get("base_plane_id"),
                        "arc_expected": True,
                    }
                    pstep_idx += 1
                    for pw_c in newly_certified_pws_dih:
                        pw_c["min_step"] = pstep_idx
                    geom_ev_ang = [*created_ray_ids, *focused_ang]
                    ev_objs_ang = [*geom_ev_ang, *(r for r in new_read_objs if r not in geom_ev_ang)]
                    events.append(
                        {
                            "step_index": pstep_idx,
                            "action": "CREATE" if created_ray_ids else "HIGHLIGHT",
                            "object": geom_ev_ang[0] if geom_ev_ang else None,
                            "objects": ev_objs_ang,
                            "depends": list(deps_ang),
                            "explanation": a_title,
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            **({"pedagogical_subtitle": a_sub} if a_sub else {}),
                            **({"justification_text": a_just} if a_just else {}),
                            "learner_text": a_title,
                        }
                    )
                    formation_steps.append(
                        {
                            "step_index": pstep_idx,
                            "step_id": f"{pstep.step_id}_linear_angle",
                            "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                            "visible_ids": list(cumulative_visible),
                            "readout_ids": list(new_read_objs),
                            "focus_ids": list(focused_ang),
                            "depends_on": list(deps_ang),
                            "visible_prerequisites": list(deps_ang),
                            "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                            "created_ids": [*created_ray_ids, *new_read_objs],
                            "reused_ids": list(deps_ang),
                            "highlighted_ids": list(focused_ang),
                            "retired_ids": [],
                            "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "presentation_role": "CONSTRUCTION",
                            "pedagogical_category": "derived",
                            "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                            "angle_witness_meta": ang_meta,
                            **({"pedagogical_subtitle": a_sub} if a_sub else {}),
                            **({"justification_text": a_just} if a_just else {}),
                            "learner_text": a_title,
                        }
                    )
                    _ensure_readout_deps_created(new_read_objs, len(formation_steps) - 1)
                    continue

                if ang_wit is not None and gk_chk in ("angle_line_plane", "angle_lines", "angle_line_line"):
                    seg_by_pair: dict[frozenset[str], dict[str, Any]] = {
                        frozenset(str(x) for x in (so.get("endpoint_ids") or ())): so
                        for so in scene_objs
                        if so.get("type") == "segment3" and len(so.get("endpoint_ids") or ()) == 2
                    }
                    prior_vis_ang = set(cumulative_visible)
                    created_ray_ids: list[str] = []
                    v_id = ang_wit.get("vertex_id")
                    deg_k = ang_wit.get("degenerate_kind")
                    ang_meta: dict[str, Any] = {
                        "goal_id": g_chk.node_id,
                        "goal_kind": gk_chk,
                        "arc_expected": bool(ang_wit.get("arc_expected", False)),
                        "is_obtuse": bool(ang_wit.get("is_obtuse", False)),
                        **({"degenerate_kind": deg_k} if deg_k else {}),
                    }
                    focused_cands: list[str] = []
                    deps_cands: list[str] = []
                    retire_carriers: list[str] = []
                    newly_certified_pws_ang: list[dict[str, Any]] = []

                    if gk_chk == "angle_line_plane":
                        pl_id_a = str(ang_wit["plane_id"])
                        if pl_id_a in deferred_face_plane_ids and pl_id_a in obj_map and pl_id_a not in seen_created:
                            deferred_face_plane_ids.discard(pl_id_a)
                            seen_created.add(pl_id_a)
                            created_ray_ids.append(pl_id_a)
                            if pl_id_a not in cumulative_visible:
                                cumulative_visible.append(pl_id_a)
                        ang_meta["line_id"] = ang_wit["line_id"]
                        ang_meta["plane_id"] = ang_wit["plane_id"]
                        ang_meta["base_plane_id"] = ang_wit["plane_id"]
                        if deg_k is None and v_id and ang_wit.get("tip1_id") and ang_wit.get("tip2_id"):
                            e_id = str(ang_wit["tip1_id"])
                            h_id = str(ang_wit["tip2_id"])
                            v_vec, e_vec, h_vec = ang_wit["v_vec"], ang_wit["e_vec"], ang_wit["h_vec"]
                            if ang_wit.get("derived_foot_needed") and h_id not in obj_map:
                                h_lbl_new = str(ang_wit.get("derived_foot_label") or "H")
                                sup_proj_id = str(ang_wit.get("supporting_proj_line_id") or "")
                                sup_node_id = str(ang_wit.get("supporting_projection_node_id") or g_chk.node_id)
                                h_deps = [d for d in (e_id, sup_proj_id, pl_id_a) if d and d in obj_map]
                                all_names[h_id] = h_lbl_new
                                points_rat_map[h_id] = [h_vec.x, h_vec.y, h_vec.z]
                                coord_to_pid.setdefault(tuple(vec3_to_rational_list(h_vec)), h_id)
                                h_pt_obj = {
                                    "id": h_id,
                                    "label": f"Điểm {h_lbl_new}",
                                    "notation": h_lbl_new,
                                    "reference": h_id,
                                    "role": f"Hình chiếu vuông góc của {_norm_disp(e_id, all_names)} lên {_norm_disp(pl_id_a, all_names)}",
                                    "display_label": h_lbl_new,
                                    "type": "point3",
                                    "render": "point_marker",
                                    "origin": "derived",
                                    "authoritative": False,
                                    "producer": "angle_line_plane_projection_foot",
                                    "depends": h_deps,
                                    "dependency_edges": [{"source_id": d, "relation": "construction"} for d in h_deps],
                                    "display_group": ["construction", "angle_witness"],
                                    "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                    "source": {
                                        "provenance": "PRESENTATION_ANGLE_FOOT",
                                        "proof_node_id": sup_node_id,
                                        "producing_operation_id": "op.project_line_to_plane",
                                    },
                                    "computational_depends": h_deps,
                                    "visible_prerequisites": h_deps,
                                    "xyz": vec3_to_rational_list(h_vec),
                                }
                                scene_objs.append(h_pt_obj)
                                included_ids.add(h_id)
                                obj_map[h_id] = h_pt_obj
                                seen_created.add(h_id)
                                created_ray_ids.append(h_id)
                                if h_id not in cumulative_visible:
                                    cumulative_visible.append(h_id)
                            v_s, e_s, h_s = _norm_disp(v_id, all_names), _norm_disp(e_id, all_names), _norm_disp(h_id, all_names)
                            pl_val_a = proof_graph.objects[pl_id_a].exact_value if (pl_id_a in proof_graph.objects and isinstance(proof_graph.objects[pl_id_a].exact_value, E.Plane3)) else frame.planes.get(pl_id_a)
                            alp_avail = _causally_available_point_ids(g_chk.node_id) | {e_id, h_id}
                            in_pl_ids = [
                                pid for pid, pval in sorted(points_rat_map.items())
                                if pid in alp_avail and isinstance(pl_val_a, E.Plane3) and pl_val_a.signed_eval(E.Vec3(*pval)) == 0
                            ]
                            if len(in_pl_ids) < 3:
                                in_pl_ids = [
                                    pid for pid, pval in sorted(points_rat_map.items())
                                    if isinstance(pl_val_a, E.Plane3) and pl_val_a.signed_eval(E.Vec3(*pval)) == 0
                                ]
                            ray_ids_alp: list[str] = []
                            eh_seg_id: str | None = None
                            for r_tag, ua, ub, va, vb, lbl_r, not_r, role_r, add_pw in (
                                ("alp_r1", v_id, e_id, v_vec, e_vec, f"Đoạn {v_s}{e_s}", f"{v_s}{e_s}", f"Đoạn thẳng tạo góc {v_s}{e_s}", False),
                                ("alp_r2", v_id, h_id, v_vec, h_vec, f"Hình chiếu {v_s}{h_s}", f"{v_s}{h_s}", f"Hình chiếu vuông góc {v_s}{h_s} trên {_norm_disp(pl_id_a, all_names)}", False),
                                ("alp_perp", e_id, h_id, e_vec, h_vec, f"Đường vuông góc {e_s}{h_s}", f"{e_s}{h_s}", f"Đoạn vuông góc {e_s}{h_s} ⊥ {_norm_disp(pl_id_a, all_names)}", True),
                            ):
                                pair_k = frozenset((ua, ub))
                                ex_so = seg_by_pair.get(pair_k)
                                if ex_so is not None:
                                    sid_a = str(ex_so["id"])
                                else:
                                    sid_a = f"seg_{r_tag}_{ua}_{ub}"
                                    if sid_a not in obj_map:
                                        all_names[sid_a] = not_r
                                        ex_so = _add_aux_segment_obj(
                                            scene_objs, included_ids, seg_id=sid_a, ua=ua, ub=ub, va=va, vb=vb,
                                            label=lbl_r, notation=not_r, role=role_r,
                                            producer="angle_line_plane_witness",
                                            display_group=["construction", "angle_witness"],
                                            formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                            proof_node_id=g_chk.node_id, authoritative=False,
                                        )
                                        obj_map[sid_a] = ex_so
                                        seg_by_pair[pair_k] = ex_so
                                        seen_created.add(sid_a)
                                        created_ray_ids.append(sid_a)
                                        if sid_a not in cumulative_visible:
                                            cumulative_visible.append(sid_a)
                                if add_pw and ex_so is not None and not ex_so.get("perpendicular_witness") and len(in_pl_ids) >= 3:
                                    try:
                                        cert = certificates.certify_line_plane_perpendicularity(
                                            from_id=e_id, foot_id=h_id, plane_id=pl_id_a,
                                            plane_vertex_ids=plane_spanning_triple(in_pl_ids, points_rat_map), points_by_id=points_rat_map,
                                            chart_metric=frame.chart_metric, provenance_status="PROVEN",
                                            rule="angle_line_plane_projection_foot",
                                        )
                                        ex_so["perpendicular_witness"] = cert
                                        newly_certified_pws_ang.append(cert)
                                    except certificates.CertificateError:
                                        pass
                                if r_tag == "alp_perp":
                                    eh_seg_id = sid_a
                                else:
                                    ray_ids_alp.append(sid_a)
                            ang_meta.update({
                                "vertex_id": v_id,
                                "apex_id": v_id,
                                "foot_id": v_id,
                                "ray1_id": ray_ids_alp[0],
                                "ray2_id": ray_ids_alp[1],
                                "tip1_id": e_id,
                                "tip2_id": h_id,
                                "perp_foot_id": h_id,
                                "perp_segment_id": eh_seg_id,
                            })
                            focused_cands.extend([v_id, *ray_ids_alp, *(x for x in (eh_seg_id, e_id, h_id, pl_id_a) if x)])
                            deps_cands.extend([v_id, e_id, h_id, pl_id_a, *(r for r in (*ray_ids_alp, eh_seg_id) if r and r not in created_ray_ids)])
                            # Retire infinite target/projection carrier lines once finite witness rays exist
                            for cid_l in (ang_wit["line_id"], f"ln_proj_{ang_wit['line_id']}"):
                                if cid_l in obj_map and obj_map[cid_l].get("type") == "line3":
                                    retire_carriers.append(cid_l)
                        elif deg_k == "perpendicular_90" and v_id and ang_wit.get("tip1_id"):
                            e_id = str(ang_wit["tip1_id"])
                            ang_meta.update({"vertex_id": v_id, "apex_id": v_id, "foot_id": v_id, "perp_foot_id": v_id, "tip1_id": e_id})
                            pair_k = frozenset((v_id, e_id))
                            ex_so = seg_by_pair.get(pair_k)
                            pl_vids_90 = list(ang_wit.get("plane_vertex_ids") or ())
                            if ex_so is not None:
                                ang_meta["ray1_id"] = str(ex_so["id"])
                                if not ex_so.get("perpendicular_witness") and len(pl_vids_90) >= 3:
                                    try:
                                        cert_90 = certificates.certify_line_plane_perpendicularity(
                                            from_id=e_id,
                                            foot_id=v_id,
                                            plane_id=pl_id_a,
                                            plane_vertex_ids=pl_vids_90[:3],
                                            points_by_id=points_rat_map,
                                            chart_metric=frame.chart_metric,
                                            provenance_status="PROVEN",
                                            rule="angle_line_plane_perpendicular_90",
                                        )
                                        ex_so["perpendicular_witness"] = cert_90
                                        newly_certified_pws_ang.append(cert_90)
                                    except certificates.CertificateError:
                                        pass
                                focused_cands.extend([v_id, e_id, str(ex_so["id"]), pl_id_a])
                                deps_cands.extend([v_id, e_id, str(ex_so["id"]), pl_id_a])
                            else:
                                focused_cands.extend([v_id, e_id, pl_id_a])
                                deps_cands.extend([v_id, e_id, pl_id_a])
                            if ang_wit["line_id"] in obj_map and obj_map[ang_wit["line_id"]].get("type") == "line3":
                                retire_carriers.append(str(ang_wit["line_id"]))
                    else:
                        # angle_lines / angle_line_line
                        ang_meta["line1_id"] = ang_wit["line1_id"]
                        ang_meta["line2_id"] = ang_wit["line2_id"]
                        if v_id and ang_wit.get("tip1_id") and ang_wit.get("tip2_id"):
                            t1_id, t2_id = str(ang_wit["tip1_id"]), str(ang_wit["tip2_id"])
                            v_vec, t1_vec, t2_vec = ang_wit["v_vec"], ang_wit["t1_vec"], ang_wit["t2_vec"]
                            v_s, t1_s, t2_s = _norm_disp(v_id, all_names), _norm_disp(t1_id, all_names), _norm_disp(t2_id, all_names)
                            ray_ids_ll: list[str] = []
                            for r_tag, tip_id_l, tip_vec_l, tip_s_l in (
                                ("ll_r1", t1_id, t1_vec, t1_s),
                                ("ll_r2", t2_id, t2_vec, t2_s),
                            ):
                                pair_k = frozenset((v_id, tip_id_l))
                                ex_so = seg_by_pair.get(pair_k)
                                if ex_so is not None:
                                    sid_l = str(ex_so["id"])
                                else:
                                    sid_l = f"seg_{r_tag}_{v_id}_{tip_id_l}"
                                    if sid_l not in obj_map:
                                        all_names[sid_l] = f"{v_s}{tip_s_l}"
                                        ex_so = _add_aux_segment_obj(
                                            scene_objs, included_ids, seg_id=sid_l, ua=v_id, ub=tip_id_l, va=v_vec, vb=tip_vec_l,
                                            label=f"Tia {v_s}{tip_s_l}", notation=f"{v_s}{tip_s_l}",
                                            role=f"Tia tạo góc {v_s}{tip_s_l}", producer="angle_lines_witness",
                                            display_group=["construction", "angle_witness"],
                                            formation_roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                            proof_node_id=g_chk.node_id, authoritative=False,
                                        )
                                        obj_map[sid_l] = ex_so
                                        seg_by_pair[pair_k] = ex_so
                                        seen_created.add(sid_l)
                                        created_ray_ids.append(sid_l)
                                        if sid_l not in cumulative_visible:
                                            cumulative_visible.append(sid_l)
                                ray_ids_ll.append(sid_l)
                            ang_meta.update({
                                "vertex_id": v_id,
                                "apex_id": v_id,
                                "foot_id": v_id,
                                "ray1_id": ray_ids_ll[0],
                                "ray2_id": ray_ids_ll[1],
                                "tip1_id": t1_id,
                                "tip2_id": t2_id,
                            })
                            focused_cands.extend([v_id, *ray_ids_ll, t1_id, t2_id])
                            deps_cands.extend([v_id, t1_id, t2_id, *(r for r in ray_ids_ll if r not in created_ray_ids)])
                            for cid_l in (ang_wit["line1_id"], ang_wit["line2_id"]):
                                if cid_l in obj_map and obj_map[cid_l].get("type") == "line3":
                                    retire_carriers.append(cid_l)

                    for rid in all_read_objs:
                        seen_created.add(rid)
                    a_title, a_sub, a_just = normalize_three_tier_step_copy(
                        ang_wit["learner_text"],
                        ang_wit["pedagogical_subtitle"],
                        ang_wit["justification_text"],
                    )
                    focused_ang = list(
                        dict.fromkeys(
                            x for x in focused_cands
                            if x in obj_map and obj_map[x].get("type") not in ("solid", "curved_solid", "quantity")
                        )
                    )
                    deps_ang = [x for x in dict.fromkeys(deps_cands) if x in prior_vis_ang]
                    if created_ray_ids or tgt_st is None:
                        pstep_idx += 1
                        for pw_c in newly_certified_pws_ang:
                            pw_c["min_step"] = pstep_idx
                        for cid_r in retire_carriers:
                            carrier_retire_at_step[cid_r] = pstep_idx
                        geom_ev_ang = [*created_ray_ids, *focused_ang]
                        ev_objs_ang = [*geom_ev_ang, *(r for r in new_read_objs if r not in geom_ev_ang)]
                        events.append(
                            {
                                "step_index": pstep_idx,
                                "action": "CREATE" if created_ray_ids else "HIGHLIGHT",
                                "object": geom_ev_ang[0] if geom_ev_ang else None,
                                "objects": ev_objs_ang,
                                "depends": list(deps_ang),
                                "explanation": a_title,
                                "semantic_kind": "GEOMETRY_CONSTRUCTION",
                                **({"pedagogical_subtitle": a_sub} if a_sub else {}),
                                **({"justification_text": a_just} if a_just else {}),
                                "learner_text": a_title,
                            }
                        )
                        formation_steps.append(
                            {
                                "step_index": pstep_idx,
                                "step_id": f"{pstep.step_id}_angle_witness",
                                "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                                "visible_ids": list(cumulative_visible),
                                "readout_ids": list(new_read_objs),
                                "focus_ids": list(focused_ang),
                                "depends_on": list(deps_ang),
                                "visible_prerequisites": list(deps_ang),
                                "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                                "created_ids": [*created_ray_ids, *new_read_objs],
                                "reused_ids": list(deps_ang),
                                "highlighted_ids": list(focused_ang),
                                "retired_ids": [],
                                "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                                "semantic_kind": "GEOMETRY_CONSTRUCTION",
                                "presentation_role": "CONSTRUCTION",
                                "pedagogical_category": "derived",
                                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                "angle_witness_meta": ang_meta,
                                **({"pedagogical_subtitle": a_sub} if a_sub else {}),
                                **({"justification_text": a_just} if a_just else {}),
                                "learner_text": a_title,
                            }
                        )
                        _ensure_readout_deps_created(new_read_objs, len(formation_steps) - 1)
                    else:
                        tgt_idx_real = int(tgt_st.get("step_index") or best_tgt_idx)
                        for pw_c in newly_certified_pws_ang:
                            pw_c["min_step"] = tgt_idx_real
                        for cid_r in retire_carriers:
                            carrier_retire_at_step[cid_r] = tgt_idx_real
                        tgt_st["angle_witness_meta"] = ang_meta
                        tgt_st["learner_text"] = a_title
                        if a_sub:
                            tgt_st["pedagogical_subtitle"] = a_sub
                        if a_just:
                            tgt_st["justification_text"] = a_just
                        if focused_ang:
                            tgt_st["focus_ids"] = list(focused_ang)
                            tgt_st["highlighted_ids"] = list(focused_ang)
                        for rid in new_read_objs:
                            if rid not in tgt_st["readout_ids"]:
                                tgt_st["readout_ids"].append(rid)
                            if rid not in tgt_st["created_ids"]:
                                tgt_st["created_ids"].append(rid)
                        if best_tgt_idx < len(events):
                            ev_b = events[best_tgt_idx]
                            ev_b["explanation"] = a_title
                            ev_b["learner_text"] = a_title
                            if a_sub:
                                ev_b["pedagogical_subtitle"] = a_sub
                            if a_just:
                                ev_b["justification_text"] = a_just
                            if focused_ang and (not ev_b.get("object") or obj_map.get(str(ev_b.get("object")), {}).get("type") == "quantity"):
                                ev_b["object"] = focused_ang[0]
                            for rid in new_read_objs:
                                if rid not in ev_b["objects"]:
                                    ev_b["objects"].append(rid)
                        for ref in pstep.construction_graph_refs:
                            pr = f"proof_node:{ref}"
                            if pr not in tgt_st["verification_refs"]:
                                tgt_st["verification_refs"].append(pr)
                    _ensure_readout_deps_created(new_read_objs, best_tgt_idx)
                    continue

                for rid in all_read_objs:
                    seen_created.add(rid)
                if tgt_st is not None and best_tgt_idx is not None:
                    for rid in new_read_objs:
                        if rid not in tgt_st["readout_ids"]:
                            tgt_st["readout_ids"].append(rid)
                        if rid not in tgt_st["created_ids"]:
                            tgt_st["created_ids"].append(rid)
                        if best_tgt_idx < len(events) and rid not in events[best_tgt_idx]["objects"]:
                            events[best_tgt_idx]["objects"].append(rid)
                    for ref in pstep.construction_graph_refs:
                        pr = f"proof_node:{ref}"
                        if pr not in tgt_st["verification_refs"]:
                            tgt_st["verification_refs"].append(pr)
                    _ensure_readout_deps_created(new_read_objs, best_tgt_idx)
                continue

        # Workstream C2: Decompose direct `op.project_point_to_plane` into 2 verified educational steps when 3-perpendiculars witness applies
        if (
            parent_node is not None
            and parent_node.node_type == "CONSTRUCTION"
            and parent_node.producing_operation_id == "op.project_point_to_plane"
            and raw_vis_objs
        ):
            in_ctx = (parent_node.geometry_context or {}).get("inputs") or {}
            pt_c = in_ctx.get("point") or (parent_node.input_object_ids[0] if parent_node.input_object_ids else "")
            pl_c = in_ctx.get("plane") or (parent_node.input_object_ids[1] if len(parent_node.input_object_ids) > 1 else "")
            foot_c = next((oid for oid in raw_vis_objs if obj_map[oid].get("type") == "point3"), "")
            pf_wit = detect_perp_face_altitude_witness(frame, proof_graph, str(pt_c), str(pl_c), str(foot_c), all_names) if (pt_c and pl_c and foot_c) else None
            if pf_wit is not None:
                prior_aux = set(cumulative_visible)
                pf_step1_helpers: list[str] = []
                ibf = pf_wit.get("interior_base_foot")
                if ibf:
                    foot_oid = str(ibf["foot_id"])
                    foot_sym = str(ibf["symbol"])
                    pt_oid = str(ibf["point_id"])
                    ap_oid = str(ibf["apex_id"])
                    eb_oid = str(ibf["edge_b"])
                    ec_oid = str(ibf["edge_c"])
                    pt_xyz = obj_map[pt_oid]["xyz"] if pt_oid in obj_map else vec3_to_rational_list(frame.points[pt_oid])
                    ap_xyz = obj_map[ap_oid]["xyz"] if ap_oid in obj_map else vec3_to_rational_list(frame.points[ap_oid])
                    f_xyz = list(ibf["xyz"])
                    seg_am_id = f"seg_aux_{pt_oid}_{foot_sym}"
                    seg_sm_id = f"seg_aux_{ap_oid}_{foot_sym}"
                    all_names[foot_oid] = foot_sym
                    all_names[seg_am_id] = f"{_norm_disp(pt_oid, all_names)}{foot_sym}"
                    all_names[seg_sm_id] = f"{_norm_disp(ap_oid, all_names)}{foot_sym}"
                    new_ibf_objs = [
                        {
                            "id": foot_oid,
                            "label": f"Điểm {foot_sym}",
                            "notation": foot_sym,
                            "reference": foot_oid,
                            "role": f"Chân đường vuông góc từ {_norm_disp(pt_oid, all_names)} xuống {_norm_disp(eb_oid, all_names)}{_norm_disp(ec_oid, all_names)}",
                            "display_label": foot_sym,
                            "type": "point3",
                            "render": "point_marker",
                            "origin": "derived",
                            "authoritative": False,
                            "producer": "perp_face_altitude_witness",
                            "depends": [pt_oid, eb_oid, ec_oid],
                            "visible_prerequisites": [pt_oid, eb_oid, ec_oid],
                            "dependency_edges": [
                                {"source_id": pt_oid, "relation": "construction"},
                                {"source_id": eb_oid, "relation": "construction"},
                                {"source_id": ec_oid, "relation": "construction"},
                            ],
                            "display_group": ["construction", "auxiliary_perpendicular_witness"],
                            "formation_roles": ["DERIVE_WITNESS"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {"provenance": "PRESENTATION_PERP_WITNESS", "proof_node_id": None, "producing_operation_id": "op.project_point_to_plane"},
                            "xyz": f_xyz,
                        },
                        {
                            "id": seg_am_id,
                            "label": all_names[seg_am_id],
                            "notation": all_names[seg_am_id],
                            "reference": seg_am_id,
                            "role": f"Đường vuông góc phụ {all_names[seg_am_id]}",
                            "display_label": all_names[seg_am_id],
                            "type": "segment3",
                            "render": "segment",
                            "origin": "derived",
                            "authoritative": False,
                            "producer": "perp_face_altitude_witness",
                            "depends": [pt_oid, foot_oid],
                            "endpoint_ids": [pt_oid, foot_oid],
                            "visible_prerequisites": [pt_oid, foot_oid],
                            "dependency_edges": [
                                {"source_id": pt_oid, "relation": "construction"},
                                {"source_id": foot_oid, "relation": "construction"},
                            ],
                            "display_group": ["construction", "auxiliary_perpendicular_witness"],
                            "formation_roles": ["DERIVE_WITNESS"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {"provenance": "PRESENTATION_PERP_WITNESS", "proof_node_id": None, "producing_operation_id": "op.project_point_to_plane"},
                            "point_a": pt_xyz,
                            "point_b": f_xyz,
                            "endpoints": [pt_xyz, f_xyz],
                        },
                        {
                            "id": seg_sm_id,
                            "label": all_names[seg_sm_id],
                            "notation": all_names[seg_sm_id],
                            "reference": seg_sm_id,
                            "role": f"Đoạn nối phụ {all_names[seg_sm_id]}",
                            "display_label": all_names[seg_sm_id],
                            "type": "segment3",
                            "render": "segment",
                            "origin": "derived",
                            "authoritative": False,
                            "producer": "perp_face_altitude_witness",
                            "depends": [ap_oid, foot_oid],
                            "endpoint_ids": [ap_oid, foot_oid],
                            "visible_prerequisites": [ap_oid, foot_oid],
                            "dependency_edges": [
                                {"source_id": ap_oid, "relation": "construction"},
                                {"source_id": foot_oid, "relation": "construction"},
                            ],
                            "display_group": ["construction", "auxiliary_perpendicular_witness"],
                            "formation_roles": ["DERIVE_WITNESS"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {"provenance": "PRESENTATION_PERP_WITNESS", "proof_node_id": None, "producing_operation_id": "op.project_point_to_plane"},
                            "point_a": ap_xyz,
                            "point_b": f_xyz,
                            "endpoints": [ap_xyz, f_xyz],
                        },
                    ]
                    # Both auxiliary segments meet the edge at a right angle at the foot: certify it exactly.
                    edge_seg_id = next(
                        (str(so["id"]) for so in scene_objs if so.get("type") == "segment3"
                         and frozenset(str(x) for x in (so.get("endpoint_ids") or ())) == frozenset((eb_oid, ec_oid))),
                        "",
                    )
                    if edge_seg_id and eb_oid in points_rat_map and ec_oid in points_rat_map:
                        foot_v = E.Vec3(*(Fraction(str(c)) for c in f_xyz))
                        edge_v = E.Vec3(*points_rat_map[ec_oid]) - E.Vec3(*points_rat_map[eb_oid])
                        for seg_obj, tip_xyz, tip_id in ((new_ibf_objs[1], pt_xyz, pt_oid), (new_ibf_objs[2], ap_xyz, ap_oid)):
                            pw_aux = _build_dihedral_ray_perp_cert(
                                tip_id=tip_id, foot_id=foot_oid, foot_vec=foot_v,
                                ray_vec=E.Vec3(*(Fraction(str(c)) for c in tip_xyz)) - foot_v,
                                edge_dir=edge_v, edge_on_id=edge_seg_id, chart_metric=frame.chart_metric,
                                rule="foot_perp_edge",
                            )
                            if pw_aux is not None:
                                seg_obj["perpendicular_witness"] = pw_aux
                    if pf_wit.get("aux_plane_spec"):
                        new_ibf_objs.append(_synthesize_aux_plane_obj(pf_wit["aux_plane_spec"], all_names, parent_node.node_id))
                    created_ibf: list[str] = []
                    reused_seg_ids: list[str] = []
                    for n_obj in new_ibf_objs:
                        nid_x = str(n_obj["id"])
                        if nid_x in seen_created:  # an existing point reused as the foot is not created twice
                            continue
                        if n_obj.get("type") == "segment3":
                            # A segment the plan already drew is reused (with this step's ⊥ witness), never redrawn.
                            ex_seg = next(
                                (so for so in scene_objs if so.get("type") == "segment3" and str(so.get("id")) != nid_x
                                 and frozenset(str(x) for x in (so.get("endpoint_ids") or ())) == frozenset(n_obj["endpoint_ids"])),
                                None,
                            )
                            if ex_seg is not None and str(ex_seg["id"]) in seen_created:
                                if n_obj.get("perpendicular_witness") and not ex_seg.get("perpendicular_witness"):
                                    ex_seg["perpendicular_witness"] = n_obj["perpendicular_witness"]
                                reused_seg_ids.append(str(ex_seg["id"]))
                                continue
                        if nid_x not in included_ids:
                            scene_objs.append(n_obj)
                            included_ids.add(nid_x)
                            obj_map[nid_x] = n_obj
                        if nid_x not in cumulative_visible:
                            cumulative_visible.append(nid_x)
                        seen_created.add(nid_x)
                        created_ibf.append(nid_x)
                    deps_step1 = [x for x in (pt_oid, eb_oid, ec_oid, ap_oid, foot_oid, *reused_seg_ids) if x in prior_aux]
                    s1_text = pf_wit["step1_text"]

                    def _on_drawn_line(seg: dict) -> bool:
                        # Both endpoints on a line the plan already drew (e.g. the studied line IM): nothing is joined.
                        ends = [points_rat_map.get(str(e)) for e in (seg.get("endpoint_ids") or ())]
                        if len(ends) != 2 or None in ends:
                            return False
                        for lid in seen_created:
                            ln = proof_graph.objects.get(lid)
                            if ln is not None and isinstance(ln.exact_value, E.Line3) and all(
                                (E.Vec3(*v) - ln.exact_value.point).cross(ln.exact_value.direction).is_zero() for v in ends
                            ):
                                return True
                        return False

                    legs_on_line = [seg["id"] for seg in (new_ibf_objs[1], new_ibf_objs[2]) if seg["id"] in created_ibf and _on_drawn_line(seg)]
                    if reused_seg_ids or legs_on_line:  # a leg the plan already drew is not "joined" again: name only the new ones
                        legs_new = [sym for sym, seg in ((pf_wit["leg1_sym"], new_ibf_objs[1]), (pf_wit["hyp_edge_sym"], new_ibf_objs[2]))
                                    if seg["id"] in created_ibf and seg["id"] not in legs_on_line]
                        s1_text = " ".join(filter(None, (
                            f"Nối {' và '.join(legs_new)}." if legs_new else "",
                            f"Xét mặt phẳng {pf_wit['aux_plane_label']} chứa {pf_wit['leg1_sym']} và {pf_wit['hyp_edge_sym']}.",
                        )))
                    s1_title, s1_sub, s1_just = normalize_three_tier_step_copy(
                        s1_text, pf_wit["step1_sub"], pf_wit["step1_just"]
                    )
                    pstep_idx += 1
                    if ibf.get("is_midpoint") and foot_oid in created_ibf:
                        midpoint_witness_records.append((foot_oid, eb_oid, ec_oid, pstep_idx))
                    pf_step1_helpers = list(created_ibf)
                    events.append(
                        {
                            "step_index": pstep_idx,
                            "action": "CREATE",
                            "object": created_ibf[0] if created_ibf else None,
                            "objects": list(created_ibf),
                            "depends": list(deps_step1),
                            "explanation": s1_title,
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            **({"pedagogical_subtitle": s1_sub} if s1_sub else {}),
                            **({"justification_text": s1_just} if s1_just else {}),
                            "learner_text": s1_title,
                        }
                    )
                    formation_steps.append(
                        {
                            "step_index": pstep_idx,
                            "step_id": f"{pstep.step_id}_aux_perp",
                            "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                            "visible_ids": list(cumulative_visible),
                            "readout_ids": [],
                            "focus_ids": list(created_ibf),
                            "depends_on": list(deps_step1),
                            "visible_prerequisites": list(deps_step1),
                            "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                            "created_ids": list(created_ibf),
                            "reused_ids": list(deps_step1),
                            "highlighted_ids": [*created_ibf, *deps_step1],
                            "retired_ids": [],
                            "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "presentation_role": "CONSTRUCTION",
                            "pedagogical_category": "auxiliary",
                            **({"pedagogical_subtitle": s1_sub} if s1_sub else {}),
                            **({"justification_text": s1_just} if s1_just else {}),
                            "learner_text": s1_title,
                        }
                    )
                else:
                    created_aux_a: list[str] = []
                    for ex_aux_id in pf_wit.get("aux_plane_ids") or ():
                        ex_a_str = str(ex_aux_id)
                        if ex_a_str in deferred_face_plane_ids and ex_a_str in obj_map and ex_a_str not in seen_created:
                            deferred_face_plane_ids.discard(ex_a_str)
                            seen_created.add(ex_a_str)
                            if ex_a_str not in cumulative_visible:
                                cumulative_visible.append(ex_a_str)
                            created_aux_a.append(ex_a_str)
                    if not pf_wit.get("aux_plane_ids") and pf_wit.get("aux_plane_spec"):
                        aux_pl_obj = _synthesize_aux_plane_obj(pf_wit["aux_plane_spec"], all_names, parent_node.node_id)
                        aux_pl_id = str(aux_pl_obj["id"])
                        if aux_pl_id not in included_ids:
                            scene_objs.append(aux_pl_obj)
                            included_ids.add(aux_pl_id)
                            obj_map[aux_pl_id] = aux_pl_obj
                        if aux_pl_id not in cumulative_visible:
                            cumulative_visible.append(aux_pl_id)
                        seen_created.add(aux_pl_id)
                        created_aux_a.append(aux_pl_id)
                    hi_step1 = [x for x in (*pf_wit["aux_plane_ids"], *pf_wit["highlight_vertex_ids"]) if x in prior_aux]
                    if not hi_step1:
                        hi_step1 = [x for x in (pt_c, pl_c) if x and x in prior_aux]
                    pf_step1_helpers = list(created_aux_a) or [x for x in pf_wit.get("aux_plane_ids", ()) if x in obj_map]
                    s1_title, s1_sub, s1_just = normalize_three_tier_step_copy(
                        pf_wit["step1_text"], pf_wit["step1_sub"], pf_wit["step1_just"]
                    )
                    pstep_idx += 1
                    focus_a = [*created_aux_a, *[x for x in hi_step1 if x not in created_aux_a]]
                    deps_a = list(dict.fromkeys(hi_step1))
                    events.append(
                        {
                            "step_index": pstep_idx,
                            "action": "CREATE" if created_aux_a else "HIGHLIGHT",
                            "object": created_aux_a[0] if created_aux_a else (hi_step1[0] if hi_step1 else None),
                            "objects": list(created_aux_a) if created_aux_a else list(hi_step1),
                            "depends": deps_a,
                            "explanation": s1_title,
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            **({"pedagogical_subtitle": s1_sub} if s1_sub else {}),
                            **({"justification_text": s1_just} if s1_just else {}),
                            "learner_text": s1_title,
                        }
                    )
                    formation_steps.append(
                        {
                            "step_index": pstep_idx,
                            "step_id": f"{pstep.step_id}_aux_perp",
                            "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                            "visible_ids": list(cumulative_visible),
                            "readout_ids": [],
                            "focus_ids": list(focus_a),
                            "depends_on": deps_a,
                            "visible_prerequisites": deps_a,
                            "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                            "created_ids": list(created_aux_a),
                            "reused_ids": deps_a,
                            "highlighted_ids": list(focus_a),
                            "retired_ids": [],
                            "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "presentation_role": "CONSTRUCTION",
                            "pedagogical_category": "auxiliary" if created_aux_a else "derived",
                            **({"pedagogical_subtitle": s1_sub} if s1_sub else {}),
                            **({"justification_text": s1_just} if s1_just else {}),
                            "learner_text": s1_title,
                        }
                    )
                # Override next emitted step with Step 2 exact face-altitude & 3-perps conclusion
                curved_pt_override_meta = {
                    "learner_text": pf_wit["step2_text"],
                    "pedagogical_subtitle": pf_wit["step2_sub"],
                    "justification_text": pf_wit["step2_just"],
                    "extra_reused_ids": list(pf_step1_helpers),
                }

        # Decompose derived sphere completion into Center/Radius -> Great Circle -> Sphere Surface
        # rather than lumping radius + sphere into a single step.
        sphere_completion_override: dict[str, str] = {}
        derived_sphere_targets = [
            oid for oid in raw_vis_objs
            if isinstance(witness_step_meta.get(f"__sphere_split__:{oid}"), dict)
        ]
        for sph_oid in derived_sphere_targets:
            sp_info: dict[str, Any] = witness_step_meta[f"__sphere_split__:{sph_oid}"]  # type: ignore[assignment]
            c_id_sp = str(sp_info.get("center_id") or "")
            r_id_sp = str(sp_info.get("radius_id") or "")
            gc_id_sp = str(sp_info.get("great_circle_id") or "")
            c_sym_sp = str(sp_info.get("center_sym") or "I")
            r_sym_sp = str(sp_info.get("rim_sym") or "")
            rad_sym_sp = str(sp_info.get("radius_sym") or "R")
            sph_sym_sp = str(sp_info.get("sph_sym") or "(S)")
            is_inscribed_sp = bool(sp_info.get("is_inscribed"))
            is_cone_sp = bool(sp_info.get("is_cone_circum"))
            is_vol_sp = bool(sp_info.get("is_volume_goal"))
            proof_refs_sp = [f"proof_node:{ref}" for ref in pstep.construction_graph_refs] or ["derived:sphere"]

            # Pull in deferred witnesses (points first, then segments) created for this sphere
            extra_pts_for_sph = [
                ex_id for ex_id in extra_witnesses_by_target.get(sph_oid, ())
                if ex_id in obj_map and obj_map[ex_id].get("type") == "point3" and ex_id not in seen_created
            ]
            rad_extra_for_sph = [
                ex_id for ex_id in extra_witnesses_by_target.get(sph_oid, ())
                if ex_id in obj_map and obj_map[ex_id].get("type") == "segment3" and ex_id not in seen_created
            ]
            center_created_now = bool(c_id_sp and c_id_sp in raw_vis_objs and c_id_sp not in seen_created)
            if center_created_now:
                raw_vis_objs = [x for x in raw_vis_objs if x != c_id_sp]

            def _with_uncreated_deps(seed_ids: list[str]) -> list[str]:
                ordered = _collect_uncreated_deps_topo(
                    seed_ids,
                    obj_map,
                    seen_created,
                    deferred_ids=deferred_sec_pt_to_seg,
                )
                for oid_v in ordered:
                    if oid_v in raw_vis_objs:
                        raw_vis_objs.remove(oid_v)
                return ordered

            def _emit_great_circle_substep(title: str, sub: str, created_override: list[str] | None = None) -> None:
                c_list = created_override if created_override is not None else ([gc_id_sp] if gc_id_sp and gc_id_sp in obj_map and gc_id_sp not in seen_created else [])
                if not c_list:
                    return
                _emit_init_style_step({
                    "created_ids": c_list,
                    "focus_ids": [x for x in (gc_id_sp, r_id_sp, c_id_sp, *(c_list if created_override else ())) if x and x in obj_map],
                    "action": "CREATE",
                    "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                    "pedagogical_category": "derived",
                    "verification_refs": proof_refs_sp,
                    "learner_text": title,
                    "pedagogical_subtitle": sub,
                    "justification_text": f"Vì mặt phẳng chứa bán kính {rad_sym_sp} đi qua tâm {c_sym_sp} nên giao tuyến với mặt cầu là đường tròn lớn tâm {c_sym_sp}, bán kính {rad_sym_sp}. Khi vẽ phẳng trên giấy, đường tròn lớn này được biểu diễn bằng hình elip phối cảnh gồm nửa cung nét liền và nửa cung nét khuất.",
                })

            def _circum_completion_override() -> dict[str, str]:
                role_phrase = (
                    f"Tâm {c_sym_sp} nằm trên trục hình nón cách đều đỉnh và vành đáy; quay đường tròn lớn quanh đường kính chứa {rad_sym_sp} tạo mặt cầu ngoại tiếp {sph_sym_sp}."
                    if is_cone_sp
                    else (
                        f"Quay đường tròn lớn quanh đường kính nằm trong mặt phẳng chứa {rad_sym_sp} để dựng mặt cầu ngoại tiếp {sph_sym_sp} (phân biệt lớp vỏ mặt cầu với khối cầu bên trong)."
                        if is_vol_sp
                        else f"Quay đường tròn lớn quanh đường kính nằm trong mặt phẳng chứa {rad_sym_sp} để tạo mặt cầu ngoại tiếp {sph_sym_sp} đi qua mọi đỉnh."
                    )
                )
                math_reason = (
                    f"Mọi điểm nằm trên trục hình nón đều cách đều đường tròn đáy; giao điểm {c_sym_sp} cách đều đỉnh và vành đáy nên cách đều toàn bộ mặt nón một khoảng {rad_sym_sp}. "
                    if is_cone_sp
                    else f"Vì tâm {c_sym_sp} cách đều toàn bộ các đỉnh nên mọi đỉnh đều nằm trên mặt cầu {sph_sym_sp} tâm {c_sym_sp}, bán kính {rad_sym_sp}. "
                )
                return {
                    "pedagogical_subtitle": role_phrase,
                    "justification_text": (
                        math_reason
                        + f"Về hình thành không gian, đường tròn lớn tâm {c_sym_sp} quay quanh một đường kính nằm TRONG mặt phẳng của nó (chứa {rad_sym_sp}, không quay quanh đường vuông góc với mặt phẳng đường tròn) sẽ quét nên mặt cầu {sph_sym_sp}. "
                        "Trên giấy, vẽ đường bao tròn, tâm và elip phối cảnh (nét liền/nét khuất); không đánh đồng elip phối cảnh hay phép quay không gian với nét bút trực tiếp trên giấy; phân biệt mặt cầu (bề mặt) với khối cầu (gồm phần bên trong)."
                    ),
                }

            def _inscribed_completion_override() -> dict[str, str]:
                return {
                    "learner_text": f"Hoàn thiện mặt cầu nội tiếp {sph_sym_sp} tâm {c_sym_sp}, bán kính {rad_sym_sp}.",
                    "pedagogical_subtitle": (
                        f"Quay đường tròn lớn quanh đường kính nằm trong mặt phẳng của nó để tạo mặt cầu nội tiếp {sph_sym_sp} (phân biệt phần vỏ mặt cầu với phần khối cầu bên trong)."
                        if is_vol_sp
                        else f"Quay đường tròn lớn quanh một đường kính nằm trong mặt phẳng của đường tròn (chứa {rad_sym_sp}) để hoàn thiện mặt cầu nội tiếp {sph_sym_sp}."
                    ),
                    "justification_text": (
                        f"Quay đường tròn lớn tâm {c_sym_sp} quanh đường kính nằm TRONG mặt phẳng của đường tròn (không quay quanh trục vuông góc với mặt phẳng đường tròn) quét thành mặt cầu nội tiếp {sph_sym_sp} tiếp xúc bên trong từng mặt của khối đa diện. "
                        "Trên giấy, học sinh vẽ đường bao tròn, chấm tâm và phác đường tròn lớn bằng elip nét liền–nét khuất; phân biệt mặt cầu (lớp vỏ) với khối cầu (gồm cả phần bên trong)."
                    ),
                }

            if is_inscribed_sp and center_created_now:
                step1_ids = _with_uncreated_deps([
                    *extra_pts_for_sph,
                    c_id_sp,
                    *([r_id_sp] if r_id_sp and r_id_sp in obj_map and r_id_sp not in seen_created else []),
                    *rad_extra_for_sph,
                ])
                _emit_init_style_step({
                    "created_ids": step1_ids,
                    "focus_ids": step1_ids,
                    "action": "CREATE",
                    "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                    "pedagogical_category": "derived",
                    "verification_refs": proof_refs_sp,
                    "learner_text": f"Xác định tâm mặt cầu nội tiếp {c_sym_sp} và dựng bán kính tiếp xúc {rad_sym_sp}.",
                    "pedagogical_subtitle": f"Tâm {c_sym_sp} cách đều tất cả các mặt của khối đa diện; đoạn vuông góc hạ tới một mặt tiếp xúc là bán kính mặt cầu nội tiếp.",
                    "justification_text": f"Vì mặt cầu nội tiếp tiếp xúc bên trong với mọi mặt của khối đa diện nên khoảng cách từ tâm {c_sym_sp} tới các mặt đều bằng nhau và bằng bán kính {rad_sym_sp}.",
                })
                _emit_great_circle_substep(
                    f"Dựng đường tròn lớn tâm {c_sym_sp} trong mặt phẳng chứa bán kính {rad_sym_sp}.",
                    f"Mặt phẳng chứa tâm {c_sym_sp} và đoạn bán kính {rad_sym_sp} cắt mặt cầu nội tiếp theo một đường tròn lớn.",
                )
                sphere_completion_override = _inscribed_completion_override()
            elif is_inscribed_sp and (center_created_now or extra_pts_for_sph or rad_extra_for_sph):
                step1_ids = _with_uncreated_deps([
                    *extra_pts_for_sph,
                    *([c_id_sp] if center_created_now else []),
                    *([r_id_sp] if r_id_sp and r_id_sp in obj_map and r_id_sp not in seen_created else []),
                    *rad_extra_for_sph,
                ])
                if step1_ids:
                    _emit_init_style_step({
                        "created_ids": step1_ids,
                        "focus_ids": [x for x in (c_id_sp, r_id_sp, *extra_pts_for_sph, *rad_extra_for_sph) if x and x in obj_map],
                        "action": "CREATE",
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        "pedagogical_category": "derived",
                        "verification_refs": proof_refs_sp,
                        "learner_text": f"Dựng bán kính tiếp xúc {rad_sym_sp} của mặt cầu nội tiếp tâm {c_sym_sp}.",
                        "pedagogical_subtitle": f"Từ tâm {c_sym_sp} sẵn có, dựng tiếp điểm {r_sym_sp} và bán kính tiếp xúc {rad_sym_sp} làm cơ sở dựng mặt cầu nội tiếp.",
                        "justification_text": f"Mặt cầu nội tiếp tâm {c_sym_sp} tiếp xúc bên trong từng mặt của khối đa diện tại tiếp điểm {r_sym_sp} với bán kính {rad_sym_sp}.",
                    })
                _emit_great_circle_substep(
                    f"Dựng đường tròn lớn tâm {c_sym_sp} trong mặt phẳng chứa bán kính {rad_sym_sp}.",
                    f"Mặt phẳng chứa tâm {c_sym_sp} và đoạn bán kính {rad_sym_sp} cắt mặt cầu nội tiếp theo một đường tròn lớn.",
                )
                sphere_completion_override = _inscribed_completion_override()
            elif center_created_now or extra_pts_for_sph:
                step1_ids = _with_uncreated_deps([
                    *extra_pts_for_sph,
                    *([c_id_sp] if center_created_now else []),
                    *([r_id_sp] if r_id_sp and r_id_sp in obj_map and r_id_sp not in seen_created else []),
                    *rad_extra_for_sph,
                ])
                if step1_ids:
                    _emit_init_style_step({
                        "created_ids": step1_ids,
                        "focus_ids": [x for x in (c_id_sp, r_id_sp, *extra_pts_for_sph, *rad_extra_for_sph) if x and x in obj_map],
                        "action": "CREATE",
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        "pedagogical_category": "derived",
                        "verification_refs": proof_refs_sp,
                        "learner_text": (
                            f"Xác định tâm mặt cầu ngoại tiếp {c_sym_sp} trên trục qua trung trực đường sinh và nối bán kính {rad_sym_sp}."
                            if is_cone_sp
                            else f"Xác định tâm mặt cầu ngoại tiếp {c_sym_sp} và nối bán kính {rad_sym_sp}."
                        ),
                        "pedagogical_subtitle": (
                            f"Mặt phẳng trung trực của đường sinh cắt trục hình nón tại tâm {c_sym_sp}; nối bán kính {rad_sym_sp}."
                            if is_cone_sp
                            else f"Từ tâm {c_sym_sp} cách đều mọi đỉnh, nối bán kính {rad_sym_sp} làm cơ sở dựng mặt cầu."
                        ),
                        "justification_text": (
                            f"Vì mọi điểm trên trục hình nón đều cách đều đường tròn đáy nên giao điểm {c_sym_sp} với đường trung trực của đường sinh cách đều đỉnh và vành đáy, là tâm mặt cầu ngoại tiếp với bán kính {rad_sym_sp}."
                            if is_cone_sp
                            else f"Vì tâm {c_sym_sp} cách đều toàn bộ các đỉnh nên đoạn {rad_sym_sp} nối tâm với đỉnh đại diện là bán kính mặt cầu ngoại tiếp."
                        ),
                    })
                _emit_great_circle_substep(
                    f"Dựng đường tròn lớn tâm {c_sym_sp} trong mặt phẳng chứa bán kính {rad_sym_sp}.",
                    f"Mặt phẳng chứa tâm {c_sym_sp} và đoạn bán kính {rad_sym_sp} cắt mặt cầu ngoại tiếp theo một đường tròn lớn.",
                )
                sphere_completion_override = _circum_completion_override()
            else:
                step_gc_ids = _with_uncreated_deps([*rad_extra_for_sph, *([gc_id_sp] if gc_id_sp and gc_id_sp in obj_map and gc_id_sp not in seen_created else [])])
                if step_gc_ids:
                    if rad_extra_for_sph:
                        gc_title = f"Nối bán kính {rad_sym_sp} và dựng đường tròn lớn tâm {c_sym_sp} trong mặt phẳng chứa {rad_sym_sp}."
                        gc_sub = f"Sử dụng tâm {c_sym_sp} và điểm {r_sym_sp} sẵn có trên mặt cầu để nối {rad_sym_sp} và mở đường tròn lớn."
                    else:
                        gc_title = f"Dựng đường tròn lớn tâm {c_sym_sp} trong mặt phẳng chứa bán kính {rad_sym_sp}."
                        gc_sub = f"Mặt phẳng chứa tâm {c_sym_sp} và đoạn bán kính {rad_sym_sp} cắt mặt cầu ngoại tiếp theo một đường tròn lớn."
                    _emit_great_circle_substep(gc_title, gc_sub, created_override=step_gc_ids)
                sphere_completion_override = _circum_completion_override()

        # Release deferred face planes referenced on active CONSTRUCTION steps (never passive highlight/readout steps)
        if deferred_face_plane_ids and pstep.action_type not in ("MEASURE_GOAL", "ESTABLISH_RELATION"):
            ref_plane_cands = [
                *(str(x) for x in (pstep.object_ids or ())),
                *(str(x) for x in (getattr(parent_node, "input_object_ids", ()) or ())),
                *(str(v) for v in ((getattr(parent_node, "geometry_context", None) or {}).get("inputs") or {}).values() if isinstance(v, str)),
            ]
            for pl_rel_id in ref_plane_cands:
                if pl_rel_id in deferred_face_plane_ids and pl_rel_id in obj_map and pl_rel_id not in seen_created and pl_rel_id not in raw_vis_objs:
                    raw_vis_objs.insert(0, pl_rel_id)

        pstep_idx += 1
        new_vis_objs = list(raw_vis_objs)
        for oid in list(raw_vis_objs):
            for ex_id in extra_witnesses_by_target.get(oid, ()):
                if ex_id in obj_map and ex_id not in seen_created and ex_id not in new_vis_objs:
                    if obj_map[ex_id]["type"] == "segment3":
                        # Put before target so center -> radius segment ordering stays coherent
                        idx_t = new_vis_objs.index(oid) if oid in new_vis_objs else len(new_vis_objs)
                        new_vis_objs.insert(idx_t, ex_id)
                    else:
                        new_vis_objs.append(ex_id)
        if parent_node is not None:
            for ex_id in extra_witnesses_by_target.get(parent_node.node_id, ()):
                if ex_id in obj_map and ex_id not in seen_created and ex_id not in new_vis_objs:
                    new_vis_objs.append(ex_id)
        if new_read_objs:
            _ensure_readout_deps_created(new_read_objs, step_pos=None)
        read_dep_roots = [
            str(d) for r in new_read_objs
            for d in (obj_map.get(r, {}).get("depends") or ())
        ]
        new_vis_objs = _collect_uncreated_deps_topo(
            [*new_vis_objs, *new_read_objs, *read_dep_roots],
            obj_map,
            seen_created,
            deferred_ids=deferred_sec_pt_to_seg,
        )
        for oid in [*new_vis_objs, *new_read_objs]:
            seen_created.add(oid)
            deferred_face_plane_ids.discard(oid)

        for oid in new_vis_objs:
            if oid not in cumulative_visible:
                cumulative_visible.append(oid)

        prior_set = set(cumulative_visible) - set(new_vis_objs)
        ev_deps = sorted({dep for oid in [*new_vis_objs, *new_read_objs] for dep in (obj_map[oid].get("depends") or ())})
        reused = [d for d in ev_deps if d in prior_set]
        hi_ids = [eid for eid in pstep.visual_emphasis if eid in prior_set]
        extra_reused_step2 = [
            str(x) for x in (curved_pt_override_meta.get("extra_reused_ids") or ())
            if str(x) in prior_set
        ]
        if extra_reused_step2:
            reused = list(dict.fromkeys([*reused, *extra_reused_step2]))
            ev_deps = sorted(set(ev_deps) | set(extra_reused_step2))
            for xid in extra_reused_step2:
                if xid not in hi_ids:
                    hi_ids.append(xid)

        step_learner_text = pstep.learner_text
        step_sub: str | None = None
        step_just: str | None = None
        step_angle_meta: dict[str, Any] | None = None
        if sphere_completion_override:
            step_learner_text = sphere_completion_override.get("learner_text") or step_learner_text
            step_sub = sphere_completion_override.get("pedagogical_subtitle") or step_sub
            step_just = sphere_completion_override.get("justification_text") or step_just
        if parent_node is not None and parent_node.node_id in dihedral_node_meta and not curved_pt_override_meta and not sphere_completion_override:
            dm = dihedral_node_meta[parent_node.node_id]
            step_learner_text = dm.get("learner_text") or step_learner_text
            step_sub = dm.get("pedagogical_subtitle") or step_sub
            step_just = dm.get("justification_text") or step_just
            if isinstance(dm.get("angle_witness_meta"), dict):
                step_angle_meta = dict(dm["angle_witness_meta"])
        for oid in new_vis_objs:
            if oid in witness_step_meta and oid not in superseded_dihedral_helpers:
                wm = witness_step_meta[oid]
                step_learner_text = wm.get("learner_text") or step_learner_text
                step_sub = wm.get("pedagogical_subtitle") or step_sub
                step_just = wm.get("justification_text") or step_just
                break
        if curved_pt_override_meta:
            step_learner_text = curved_pt_override_meta.get("learner_text") or step_learner_text
            step_sub = curved_pt_override_meta.get("pedagogical_subtitle") or step_sub
            step_just = curved_pt_override_meta.get("justification_text") or step_just

        # Structure-driven method enrichment for cylinder chord perp, reused feet, and right-triangle circumcenter
        if parent_node is not None and not curved_pt_override_meta:
            p_op = parent_node.producing_operation_id
            in_ctx = (parent_node.geometry_context or {}).get("inputs") or {}
            if parent_node.node_type == "CONSTRUCTION" and p_op == "op.project_point_to_plane" and new_vis_objs:
                pt_c = in_ctx.get("point") or (parent_node.input_object_ids[0] if parent_node.input_object_ids else "")
                pl_c = in_ctx.get("plane") or (parent_node.input_object_ids[1] if len(parent_node.input_object_ids) > 1 else "")
                foot_c = next((oid for oid in new_vis_objs if obj_map[oid].get("type") == "point3"), "")
                cyl_wit = detect_cylinder_chord_perp_witness(frame, proof_graph, str(pt_c), str(pl_c), str(foot_c), all_names) if (pt_c and pl_c and foot_c) else None
                if cyl_wit is not None:
                    step_learner_text = cyl_wit["text"]
                    step_sub = cyl_wit["subtitle"]
                    step_just = cyl_wit["justification"]
            elif parent_node.node_type == "DERIVED_RELATION" and p_op in ("op.project_point_to_plane", "op.project_point_to_line"):
                pt_c = in_ctx.get("point") or (parent_node.input_object_ids[0] if parent_node.input_object_ids else "")
                tgt_c = in_ctx.get("plane") or in_ctx.get("line") or (parent_node.input_object_ids[1] if len(parent_node.input_object_ids) > 1 else "")
                reused_obs = tuple(parent_node.geometry_context.get("reused_objects") or ())
                foot_c = next((r for r in reused_obs if proof_graph.objects.get(r) and proof_graph.objects[r].object_kind == "point3"), "") or next(
                    (r for r in parent_node.object_refs if r != pt_c and proof_graph.objects.get(r) and proof_graph.objects[r].object_kind == "point3"),
                    "",
                )
                rf_wit = detect_reused_foot_perp_witness(frame, proof_graph, str(pt_c), str(tgt_c), str(foot_c), all_names) if (pt_c and tgt_c and foot_c) else None
                if rf_wit is not None:
                    step_learner_text = rf_wit["text"]
                    step_sub = rf_wit["subtitle"]
                    step_just = rf_wit["justification"]
            elif parent_node.node_type == "CONSTRUCTION" and p_op == "op.triangle_circumcenter" and len(parent_node.input_object_ids) >= 3:
                out_sym = _norm_disp(new_vis_objs[0], all_names) if new_vis_objs else "O"
                rt_wit = detect_right_triangle_hypotenuse_midpoint(frame, tuple(parent_node.input_object_ids[:3]), all_names)
                if rt_wit is not None:
                    # The step names the hypotenuse / base diagonal: it is drawn here, never named while unseen.
                    for hyp_id in _ensure_segments(
                        [rt_wit["hypotenuse_ids"]], {k: E.Vec3(*v) for k, v in points_rat_map.items()},
                        all_names, scene_objs, obj_map, included_ids,
                    ):
                        if hyp_id not in seen_created:
                            seen_created.add(hyp_id)
                            new_vis_objs.append(hyp_id)
                            cumulative_visible.append(hyp_id)
                        elif hyp_id not in hi_ids:
                            hi_ids.append(hyp_id)
                    cyclic_base_sym: str | None = None
                    out_pt_id = new_vis_objs[0] if new_vis_objs else ""
                    if out_pt_id in points_rat_map:
                        out_vec = E.Vec3(*points_rat_map[out_pt_id])
                        in3 = {str(x) for x in parent_node.input_object_ids[:3]}
                        for so_b in scene_objs:
                            if so_b.get("type") != "polygon3":
                                continue
                            if so_b.get("surface_role") != "BASE_REGION" and "CONSTRUCT_BASE" not in (so_b.get("formation_roles") or ()):
                                continue
                            b_vids = [str(v) for v in (so_b.get("vertex_ids") or ()) if str(v) in points_rat_map]
                            if len(b_vids) >= 4 and in3.issubset(set(b_vids)):
                                d0 = _metric_norm_sq(E.Vec3(*points_rat_map[b_vids[0]]) - out_vec, frame.chart_metric)
                                if d0 > 0 and all(
                                    _metric_norm_sq(E.Vec3(*points_rat_map[bv]) - out_vec, frame.chart_metric) == d0
                                    for bv in b_vids[1:]
                                ):
                                    cyclic_base_sym = "".join(_norm_disp(bv, all_names) for bv in b_vids)
                                    break
                    if cyclic_base_sym:
                        step_learner_text = f"Lấy trung điểm {out_sym} của đường chéo {rt_wit['hypotenuse_sym']} làm tâm đường tròn ngoại tiếp đáy {cyclic_base_sym}."
                        step_sub = f"Đáy {cyclic_base_sym} nội tiếp đường tròn tâm {out_sym} là giao điểm hai đường chéo (trung điểm {rt_wit['hypotenuse_sym']})."
                        step_just = f"Mọi đỉnh của đáy {cyclic_base_sym} đều cách đều trung điểm {out_sym} của đường chéo {rt_wit['hypotenuse_sym']} nên {out_sym} là tâm đường tròn ngoại tiếp đáy."
                    else:
                        step_learner_text = f"Lấy trung điểm {out_sym} của cạnh huyền {rt_wit['hypotenuse_sym']} làm tâm đường tròn ngoại tiếp tam giác {rt_wit['tri_sym']}."
                        step_sub = f"Tam giác {rt_wit['tri_sym']} vuông tại {rt_wit['right_vertex']} nên tâm ngoại tiếp trùng trung điểm cạnh huyền {rt_wit['hypotenuse_sym']}."
                        step_just = f"Tam giác {rt_wit['tri_sym']} vuông tại {rt_wit['right_vertex']} nên cạnh huyền {rt_wit['hypotenuse_sym']} nhìn góc vuông 90°; trung điểm {out_sym} cách đều cả ba đỉnh."
            elif p_op == "op.circumscribed_sphere_polyhedron" and comp_phase == "equidistant_check":
                # Check via exact Gram geometry whether center coincides with an edge midpoint whose opposite base vertices subtend 90 deg
                ctr_c = in_ctx.get("center") or ""
                ea_c = in_ctx.get("edge_a") or ""
                eb_c = in_ctx.get("edge_b") or ""
                if ctr_c and ea_c and eb_c:
                    ctr_s = _norm_disp(str(ctr_c), all_names)
                    ea_s = _norm_disp(str(ea_c), all_names)
                    eb_s = _norm_disp(str(eb_c), all_names)
                    ctr_v = points_rat_map.get(str(ctr_c))
                    ea_v = points_rat_map.get(str(ea_c))
                    eb_v = points_rat_map.get(str(eb_c))
                    if ctr_v and ea_v and eb_v and all(2 * ctr_v[k] == ea_v[k] + eb_v[k] for k in range(3)):
                        step_sub = f"Trung điểm {ctr_s} của {ea_s}{eb_s} đồng thời nằm trên trục đáy và mặt phẳng trung trực nên là tâm mặt cầu ngoại tiếp."
        gp_list: list[dict[str, Any]] = []
        f_roles: list[str] = []

        if new_read_objs:
            skind = "FINAL_RESULT"
            pres_role = "OBSERVATION"
            ev_act = "READOUT"
            ev_obj = new_read_objs[0]
            # Enrich GOAL observation wording specifically from scene geometry & source premises
            g_node = node_map.get(pstep.construction_graph_refs[0]) if pstep.construction_graph_refs else None
            if (g_node is None or g_node.node_type != "GOAL") and (
                parent_node is not None
                and parent_node.producing_operation_id == "op.project_point_to_plane"
                and not any(obj_map.get(x, {}).get("type") in ("point3", "segment3") for x in new_vis_objs)
            ):
                for r_oid in new_read_objs:
                    r_pg = proof_graph.objects.get(str(r_oid))
                    cand_g = node_map.get(r_pg.supporting_node_id or "") if r_pg else None
                    if cand_g is not None and cand_g.node_type == "GOAL":
                        g_node = cand_g
                        break
            if g_node is not None and g_node.node_type == "GOAL":
                gk = str((g_node.geometry_context or {}).get("goal_kind") or "")
                specific_obs = describe_curved_or_solid_goal_observation(gk, proof_graph, frame, all_names)
                if specific_obs:
                    step_learner_text = specific_obs
        else:
            skind = "GEOMETRY_CONSTRUCTION"
            pres_role = "CONSTRUCTION"
            ev_act = "CREATE" if new_vis_objs else "HIGHLIGHT"
            primary_created = [oid for oid in new_vis_objs if obj_map.get(oid, {}).get("origin") != "given"]
            ev_obj = primary_created[0] if primary_created else (
                new_vis_objs[0] if new_vis_objs else (
                    pstep.object_ids[0]
                    if pstep.object_ids
                    else (pstep.visual_emphasis[0] if pstep.visual_emphasis else None)
                )
            )
            if comp_phase == "polygon_close" and parent_node is not None and parent_node.output_objects:
                sec_oid = parent_node.output_objects[0]
                sec_info = constituents["by_section"].get(sec_oid)
                all_edges = list(sec_info["all_segment_ids"]) if sec_info else sec_progress_edges.get(sec_oid, [])
                gp_list = [{
                    "object_id": sec_oid,
                    "visible_edge_ids": all_edges,
                    "ordered_construction_ids": all_edges,
                    "closed": True,
                    "fill_visible": True,
                }]
                f_roles = ["CLOSE_SECTION"]
            elif any(obj_map.get(x, {}).get("surface_role") == "SECTION_REGION" for x in new_vis_objs):
                f_roles = ["CONSTRUCT_CUTTING_OBJECT"]
            # Ensure non-empty highlight/delta on derived relation steps (without dragging in whole solid)
            if ev_act == "HIGHLIGHT" and not hi_ids:
                hi_ids = [
                    oid for oid in reused
                    if oid in prior_set and obj_map.get(oid, {}).get("type") not in ("solid", "curved_solid")
                ][:4] or [
                    oid for oid in cumulative_visible
                    if obj_map[oid].get("type") in ("point3", "segment3", "section")
                ][:3]

        der_sub, der_just = _derive_step_pedagogical_metadata(
            pstep, parent_node, step_learner_text, obj_map, proof_graph, all_names
        )
        step_sub = (step_sub or der_sub or "").strip() or None
        step_just = (step_just or der_just or "").strip() or None
        # Enforce generalized 3-tier copy hierarchy cleanly across all generated steps
        step_learner_text, step_sub, step_just = normalize_three_tier_step_copy(
            step_learner_text, step_sub, step_just
        )

        cum_vis_set = set(cumulative_visible)

        def _remap_vis_focus_id(fid: str) -> str | None:
            if fid in superseded_dihedral_helpers:
                return None
            if fid in edge_line_ref_ids and fid not in cum_vis_set:
                return _find_visible_edge_segment_for_line(fid, cum_vis_set)
            return fid

        non_superseded_vis = sorted(
            (oid for oid in new_vis_objs if oid not in superseded_dihedral_helpers),
            key=lambda x: (
                1 if (
                    "face_plane_ref" in (obj_map.get(x, {}).get("display_group") or ())
                    or obj_map.get(x, {}).get("visual_role") == "solid_face_plane"
                ) else 0,
                0,
            ),
        )
        hi_ids_clean = list(
            dict.fromkeys(
                r for eid in hi_ids
                if not (obj_map.get(eid, {}).get("type") in ("solid", "curved_solid") and eid not in new_vis_objs)
                for r in (_remap_vis_focus_id(eid),)
                if r
            )
        )
        if non_superseded_vis:
            focus_ids_clean = list(non_superseded_vis)
        elif new_read_objs or hi_ids_clean:
            focus_ids_clean = list(
                dict.fromkeys(
                    r for oid in (new_read_objs or hi_ids_clean)
                    if not (obj_map.get(oid, {}).get("type") in ("solid", "curved_solid") and oid not in new_vis_objs)
                    for r in (_remap_vis_focus_id(oid),)
                    if r
                )
            )
        else:
            focus_ids_clean = [
                oid for oid in (reused or cumulative_visible)
                if oid not in superseded_dihedral_helpers and obj_map.get(oid, {}).get("type") in ("point3", "segment3", "section")
            ][:4]
        if ev_act == "HIGHLIGHT" and not hi_ids_clean and focus_ids_clean:
            hi_ids_clean = list(focus_ids_clean[:4])

        if pres_role == "OBSERVATION" or skind == "FINAL_RESULT":
            ped_cat = "derived"
        elif "CLOSE_SECTION" in f_roles or "CONSTRUCT_CUTTING_OBJECT" in f_roles or any(
            obj_map.get(x, {}).get("type") == "section" or obj_map.get(x, {}).get("surface_role") == "SECTION_REGION"
            for x in new_vis_objs
        ):
            ped_cat = "derived"
        elif new_vis_objs and all(
            ("auxiliary" in (obj_map.get(x, {}).get("display_group") or [])) or (x in superseded_dihedral_helpers)
            for x in new_vis_objs
        ):
            ped_cat = "auxiliary"
        elif ev_act == "HIGHLIGHT" and not new_vis_objs:
            ped_cat = "derived"
        else:
            ped_cat = "constructed"

        events.append(
            {
                "step_index": pstep_idx,
                "action": ev_act,
                "object": focus_ids_clean[0] if (ev_obj in superseded_dihedral_helpers and focus_ids_clean) else ev_obj,
                "objects": (
                    [*new_vis_objs, *new_read_objs]
                    if (new_vis_objs or new_read_objs)
                    else list(hi_ids_clean or focus_ids_clean or pstep.visual_emphasis)
                ),
                "depends": ev_deps,
                "explanation": step_learner_text,
                "semantic_kind": skind,
                **({"formation_roles": f_roles} if f_roles else {}),
                **({"pedagogical_subtitle": step_sub} if step_sub else {}),
                **({"justification_text": step_just} if step_just else {}),
                "learner_text": step_learner_text,
            }
        )
        formation_steps.append(
            {
                "step_index": pstep_idx,
                "step_id": pstep.step_id,
                "coordinate_frame_id": construction_continuity.CANONICAL_COORDINATE_FRAME_ID,
                "visible_ids": list(cumulative_visible),
                "readout_ids": list(new_read_objs),
                "focus_ids": list(focus_ids_clean),
                "depends_on": list(reused),
                "visible_prerequisites": list(reused),
                "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                "created_ids": [*new_vis_objs, *new_read_objs],
                "reused_ids": list(reused),
                "highlighted_ids": list(hi_ids_clean),
                "retired_ids": [],
                "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                "semantic_kind": skind,
                "presentation_role": pres_role,
                "pedagogical_category": ped_cat,
                **({"formation_roles": f_roles} if f_roles else {}),
                **({"geometry_progress": gp_list} if gp_list else {}),
                **({"angle_witness_meta": step_angle_meta} if step_angle_meta else {}),
                **({"pedagogical_subtitle": step_sub} if step_sub else {}),
                **({"justification_text": step_just} if step_just else {}),
                "learner_text": step_learner_text,
            }
        )

    # Compute exact rational solid-face & curved-cap boundary plane keys cleanly via shared helper
    curved_wits = [
        *(getattr(frame, "curved_solids", None) or {}).values(),
        *(
            po.exact_value
            for po in proof_graph.objects.values()
            if po.object_kind == "curved_solid3"
            and po.origin == "GIVEN_OBJECT"
            and isinstance(po.exact_value, CurvedSolidWitness)
        ),
    ]
    solid_face_plane_keys: set[str] = collect_solid_boundary_plane_keys(
        poly=frame.polyhedron,
        curved_solids=curved_wits,
        chart_metric=frame.chart_metric,
    )

    from fractions import Fraction as _Frac

    # Identify cutting planes & DAG goal ownership across all goals in the scene
    cutting_plane_ids: set[str] = set()
    for nd in proof_graph.nodes:
        if nd.producing_operation_id == "op.plane_through_point_parallel_plane":
            for oid_out in nd.output_objects:
                cutting_plane_ids.add(str(oid_out))
        if nd.producing_operation_id in (
            "op.polyhedron_plane_section",
            "op.curved_solid_plane_section",
            "op.sphere_plane_intersection",
        ):
            in_ctx_nd = (nd.geometry_context or {}).get("inputs") or {}
            pl_ref = in_ctx_nd.get("plane") or (nd.input_object_ids[1] if len(nd.input_object_ids) > 1 else "")
            if pl_ref:
                cutting_plane_ids.add(str(pl_ref))

    goal_entries: list[tuple[str, int, Any, str]] = []
    goal_counter = 0
    for st in formation_steps:
        sidx = int(st.get("step_index") or 0)
        for rid in st.get("readout_ids") or ():
            q_obj = proof_graph.objects.get(str(rid))
            g_nd = node_map.get(q_obj.supporting_node_id or "") if q_obj else None
            if g_nd is None:
                for vref in st.get("verification_refs") or ():
                    if isinstance(vref, str) and vref.startswith("proof_node:"):
                        cand_g = node_map.get(vref[len("proof_node:") :])
                        if cand_g is not None and cand_g.node_type == "GOAL" and str(rid) in cand_g.output_objects:
                            g_nd = cand_g
                            break
            goal_counter += 1
            goal_entries.append((f"q{goal_counter}", sidx, g_nd, str(rid)))

    all_goal_ids = [g_id for g_id, _s, _n, _r in goal_entries]
    goal_end_step: dict[str, int] = {g_id: s_end for g_id, s_end, _n, _r in goal_entries}
    goal_owned_nodes: dict[str, set[str]] = {}
    goal_owned_objs: dict[str, set[str]] = {}
    for g_id, _s, g_nd, rid in goal_entries:
        owned_nids: set[str] = set()
        owned_oids: set[str] = {rid}
        if g_nd is not None:
            owned_nids.add(g_nd.node_id)
            queue_own: list[str] = [str(d) for d in (getattr(g_nd, "dependency_ids", ()) or ())]
            for oid_in in (*getattr(g_nd, "input_object_ids", ()), *getattr(g_nd, "object_refs", ())):
                po = proof_graph.objects.get(str(oid_in))
                if po is not None and po.origin != "GIVEN_OBJECT":
                    owned_oids.add(str(oid_in))
                    if po.supporting_node_id:
                        queue_own.append(str(po.supporting_node_id))
            visited_q: set[str] = set()
            while queue_own:
                cnid = queue_own.pop(0)
                if cnid in visited_q:
                    continue
                visited_q.add(cnid)
                cnd = node_map.get(cnid)
                if cnd is None or cnd.node_type in ("GIVEN", "GOAL"):
                    continue
                owned_nids.add(cnid)
                for oid_out in getattr(cnd, "output_objects", ()) or ():
                    po_out = proof_graph.objects.get(str(oid_out))
                    if po_out is not None and po_out.origin != "GIVEN_OBJECT":
                        owned_oids.add(str(oid_out))
                        for w_oid in extra_witnesses_by_target.get(str(oid_out), ()):
                            owned_oids.add(str(w_oid))
                for nxt_d in getattr(cnd, "dependency_ids", ()) or ():
                    queue_own.append(str(nxt_d))
                for oid_in in (*getattr(cnd, "input_object_ids", ()), *getattr(cnd, "object_refs", ())):
                    po_in = proof_graph.objects.get(str(oid_in))
                    if po_in is not None and po_in.origin != "GIVEN_OBJECT":
                        owned_oids.add(str(oid_in))
                        if po_in.supporting_node_id:
                            queue_own.append(str(po_in.supporting_node_id))
        goal_owned_nodes[g_id] = owned_nids
        goal_owned_objs[g_id] = owned_oids

    for st in formation_steps:
        if not all_goal_ids:
            st["active_goal_groups"] = []
            continue
        if st.get("pedagogical_category") == "given":
            st["active_goal_groups"] = list(all_goal_ids)
            continue
        matched_groups: list[str] = []
        vrefs_st = [
            vref[len("proof_node:") :]
            for vref in (st.get("verification_refs") or ())
            if isinstance(vref, str) and vref.startswith("proof_node:")
        ]
        st_objs = set(st.get("created_ids") or ()) | set(st.get("readout_ids") or ())
        for g_id in all_goal_ids:
            if any(nid in goal_owned_nodes[g_id] for nid in vrefs_st) or any(oid in goal_owned_objs[g_id] for oid in st_objs):
                matched_groups.append(g_id)
        if not matched_groups and len(all_goal_ids) == 1:
            matched_groups = [all_goal_ids[0]]
        st["active_goal_groups"] = matched_groups

    last_step_idx = max((int(st.get("step_index") or 0) for st in formation_steps), default=0)

    # Identify direct goal witnesses across geometry roles and attach spoiler-free annotation on every quantity readout
    direct_goal_witness_by_goal: dict[str, set[str]] = {}
    all_direct_goal_witnesses: set[str] = set()
    for g_id, g_end, g_nd, rid in goal_entries:
        wset: set[str] = set()
        gk_g = str((g_nd.geometry_context or {}).get("goal_kind") or "") if (g_nd is not None and hasattr(g_nd, "geometry_context")) else ""
        if g_nd is not None:
            for oid_in in (*getattr(g_nd, "input_object_ids", ()), *getattr(g_nd, "object_refs", ())):
                so_in = obj_map.get(str(oid_in))
                if so_in is None:
                    continue
                if so_in.get("type") in ("point3", "segment3", "section", "circle3", "ellipse3", "polygon3", "curved_solid", "sphere3"):
                    wset.add(str(oid_in))
            # Include direct witness children of goal-owned construction nodes (e.g. seg_circ_radius_*, seg_P_H, H_P, sec_goal_*)
            for oid_o in goal_owned_objs.get(g_id, ()):
                so_o = obj_map.get(str(oid_o))
                if so_o is None:
                    continue
                prod_o = str(so_o.get("producer") or "")
                op_o = str((so_o.get("source") or {}).get("producing_operation_id") or "")
                if (
                    prod_o in _SPHERE_RADIUS_WITNESS_PRODUCERS or prod_o in ("op.polyhedron_plane_section", "section.edge_intersection", "section.face_trace")
                    or isinstance(so_o.get("perpendicular_witness"), dict)
                    or so_o.get("type") in ("section", "circle3", "ellipse3", "curved_solid", "sphere3")
                    or op_o in ("op.connect_segment", "op.common_perpendicular_skew_lines")
                    or (op_o in ("op.project_point_to_plane", "op.project_point_to_line") and so_o.get("type") in ("point3", "segment3"))
                    or ("radius" in gk_g and so_o.get("type") == "point3" and oid_o in (g_nd.input_object_ids or ()))
                ):
                    wset.add(str(oid_o))
                    for ex_w in extra_witnesses_by_target.get(str(oid_o), ()):
                        if obj_map.get(str(ex_w), {}).get("producer") in _SPHERE_RADIUS_WITNESS_PRODUCERS:
                            wset.add(str(ex_w))
        # Inspect angle_witness_meta attached to steps of this goal
        for st in formation_steps:
            awm = st.get("angle_witness_meta")
            if isinstance(awm, dict) and (rid in (st.get("readout_ids") or ()) or g_id in (st.get("active_goal_groups") or ())):
                for wk in ("vertex_id", "apex_id", "foot_id", "ray1_id", "ray2_id", "tip1_id", "tip2_id", "perp_foot_id", "perp_segment_id", "edge_id"):
                    wv = awm.get(wk)
                    if isinstance(wv, str) and wv in obj_map and obj_map[wv].get("type") in ("point3", "segment3"):
                        wset.add(wv)
        direct_goal_witness_by_goal[g_id] = wset
        all_direct_goal_witnesses.update(wset)
        q_scene_obj = obj_map.get(rid)
        if q_scene_obj is not None and q_scene_obj.get("type") == "quantity":
            q_scene_obj["annotation"] = {
                "role": "result",
                "goal_kind": gk_g,
                "kind": _semantic_annotation_kind(gk_g),
                "subject_ids": sorted(wset),
            }

    scaffolding_ops = {
        "op.line_perp_plane_through_point",
        "op.plane_through_point_perp_line",
        "op.triangle_circumcenter",
        "op.project_line_to_plane",
        "op.line_parallel_through_point",
    }
    witness_capable_ops = {
        "op.midpoint_segment",
        "op.project_point_to_line",
        "op.project_point_to_plane",
    }
    auxiliary_producers = {
        "cone_circumsphere_bisector_witness",
        "sphere_plane_radius_witness",
        "sphere_foundation_great_circle",
        "perp_face_altitude_witness",
        "cone_axial_section_witness",
    }
    circumsphere_helper_ops = {
        "op.line_perp_plane_through_point",
        "op.plane_through_point_perp_line",
        "op.triangle_circumcenter",
        "op.circumscribed_sphere_polyhedron",
        "op.circumscribed_sphere_cone",
    }

    # Precompute object created/readout/consumer steps and milestone steps (circumsphere & closed sections)
    obj_first_step: dict[str, int] = {}
    obj_creation_step: dict[str, int] = {}
    obj_active_steps: dict[str, list[int]] = {}
    obj_geom_steps: dict[str, set[int]] = {}
    obj_max_dep_consumer_step: dict[str, int] = {}
    step_map = {int(st.get("step_index") or 0): st for st in formation_steps}

    for st in formation_steps:
        sidx = int(st.get("step_index") or 0)
        for vid in st.get("visible_ids") or ():
            obj_first_step.setdefault(str(vid), sidx)
        for cid_s in st.get("created_ids") or ():
            cid_s_str = str(cid_s)
            obj_creation_step.setdefault(cid_s_str, sidx)
            obj_geom_steps.setdefault(cid_s_str, set()).add(sidx)
        for rid_s in st.get("readout_ids") or ():
            rid_str = str(rid_s)
            obj_first_step.setdefault(rid_str, sidx)
            obj_creation_step.setdefault(rid_str, sidx)
            obj_geom_steps.setdefault(rid_str, set()).add(sidx)
        refs = (
            set(st.get("created_ids") or ())
            | set(st.get("depends_on") or ())
            | set(st.get("highlighted_ids") or ())
            | set(st.get("focus_ids") or ())
            | set(st.get("readout_ids") or ())
        )
        for rid_ref in refs:
            obj_active_steps.setdefault(str(rid_ref), []).append(sidx)
        for dep_ref in (set(st.get("depends_on") or ()) | set(st.get("created_ids") or ()) | set(st.get("focus_ids") or ())):
            d_str = str(dep_ref)
            obj_max_dep_consumer_step[d_str] = max(obj_max_dep_consumer_step.get(d_str, -1), sidx)
            obj_geom_steps.setdefault(d_str, set()).add(sidx)
        # Mirror construction_continuity transitive object dependencies so helpers/witnesses required by later
        # created or readout objects are never retired immediately before (or during) their consumer step.
        has_fin_ang_seg = bool(
            st.get("angle_witness_meta")
            and any(obj_map.get(str(c), {}).get("type") == "segment3" for c in (st.get("created_ids") or ()))
        )
        if not has_fin_ang_seg:
            for out_ref in (set(st.get("created_ids") or ()) | set(st.get("readout_ids") or ())):
                so_out = obj_map.get(str(out_ref))
                if not so_out:
                    continue
                for td_ref in (so_out.get("depends") or ()):
                    td_str = str(td_ref)
                    if td_str in obj_first_step or td_str in obj_creation_step:
                        obj_max_dep_consumer_step[td_str] = max(obj_max_dep_consumer_step.get(td_str, -1), sidx)
                        obj_geom_steps.setdefault(td_str, set()).add(sidx)

    circumsphere_steps = [
        obj_creation_step.get(str(o.get("id")), obj_first_step.get(str(o.get("id")), 0))
        for o in scene_objs
        if o.get("origin") != "given"
        and (o.get("type") == "sphere3" or (o.get("type") == "curved_solid" and o.get("curved_kind") == "ball"))
    ]
    sph_built_step = max(circumsphere_steps) if circumsphere_steps else None
    circumsphere_center_ids = {
        str(d)
        for o in scene_objs
        if o.get("origin") != "given"
        and (o.get("type") == "sphere3" or (o.get("type") == "curved_solid" and o.get("curved_kind") == "ball"))
        for d in (o.get("depends") or ())
        if obj_map.get(str(d), {}).get("type") == "point3"
    }

    section_obj_steps: list[tuple[str, int, dict[str, Any]]] = []
    for st in formation_steps:
        sidx = int(st.get("step_index") or 0)
        for cid_s in st.get("created_ids") or ():
            c_obj = obj_map.get(str(cid_s))
            if c_obj is None or c_obj.get("origin") == "given":
                continue
            if c_obj.get("type") in ("section", "circle3", "ellipse3") or c_obj.get("surface_role") == "SECTION_REGION":
                if c_obj.get("producer") not in ("cone_axial_section_witness", "sphere_foundation_great_circle"):
                    section_obj_steps.append((str(cid_s), sidx, c_obj))

    def _plane_linked_to_section(plane_oid: str, sec_oid: str, sec_step_idx: int, sec_obj: dict[str, Any]) -> bool:
        if plane_oid in (sec_obj.get("depends") or ()):
            return True
        st_sec = step_map.get(sec_step_idx)
        if st_sec is not None and plane_oid in (st_sec.get("depends_on") or ()):
            return True
        if plane_oid in goal_owned_objs.get(f"sec:{sec_oid}", set()):
            return True
        # Walk proof_graph ancestors from section object
        pg_sec = proof_graph.objects.get(sec_oid)
        if pg_sec is not None:
            q_nids = [pg_sec.supporting_node_id] if pg_sec.supporting_node_id else []
            seen_n: set[str] = set()
            while q_nids:
                cn = q_nids.pop(0)
                if not cn or cn in seen_n:
                    continue
                seen_n.add(cn)
                nd_c = node_map.get(cn)
                if nd_c is None:
                    continue
                if plane_oid in (nd_c.input_object_ids or ()) or plane_oid in (nd_c.object_refs or ()):
                    return True
                q_nids.extend(str(d) for d in (getattr(nd_c, "dependency_ids", ()) or ()))
        return False

    def _plane_has_exterior_witness_at_step(plane_oid: str, max_step_excl_later: int) -> bool:
        """Counterexample check: keep cutting plane if any active trace/foot point on it lies outside host solid."""
        if frame.polyhedron is None:
            return False
        pl_so = obj_map.get(plane_oid)
        if pl_so is None:
            return False
        for oid_pt, p_so in obj_map.items():
            if p_so.get("type") != "point3" or not p_so.get("xyz"):
                continue
            p_step = obj_creation_step.get(oid_pt, obj_first_step.get(oid_pt, 0))
            if p_step > max_step_excl_later:
                continue
            deps_p = set(p_so.get("depends") or ())
            if plane_oid in deps_p or str(p_so.get("producer") or "") == "section.edge_intersection":
                if _point_strictly_outside_polyhedron(frame.polyhedron, p_so.get("xyz")):
                    return True
        return False

    derived_goal_requested_planes: set[str] = set()
    for _g_id, _g_end, g_nd, _rid in goal_entries:
        if g_nd is None:
            continue
        ops_g = (g_nd.geometry_context or {}).get("operands") if hasattr(g_nd, "geometry_context") else {}
        if isinstance(ops_g, dict):
            for k_op, v_op in ops_g.items():
                if "plane" in str(k_op) and isinstance(v_op, str):
                    derived_goal_requested_planes.add(v_op)

    _attach_line_plane_construction_witnesses(scene_objs, proof_graph, node_map, points_rat_map, frame.chart_metric)

    finite_seg_proof_nodes: set[str] = {
        str((so.get("source") or {}).get("proof_node_id") or "")
        for so in scene_objs
        if so.get("type") == "segment3"
        and so.get("producer") in ("op.project_point_to_line", "op.project_point_to_plane")
        and (so.get("source") or {}).get("proof_node_id")
    } | {
        # A projection whose foot segment already existed: its carrier line would only re-draw that segment.
        n.node_id
        for n in proof_graph.nodes
        if n.producing_operation_id in ("op.project_point_to_line", "op.project_point_to_plane")
        and "segment" in ((n.geometry_context or {}).get("reused_outputs") or {})
    }
    construction_step_indices: set[int] = {
        int(st.get("step_index") or 0)
        for st in formation_steps
        if st.get("presentation_role") != "OBSERVATION"
    }
    focused_or_highlighted_ids: set[str] = {
        str(fid)
        for st in formation_steps
        for fid in (*(st.get("focus_ids") or ()), *(st.get("highlighted_ids") or ()))
    }

    for o in scene_objs:
        oid = str(o.get("id") or "")
        if not oid:
            continue
        if o.get("type") == "plane3":
            is_face = False
            pt_l = o.get("point")
            norm_l = o.get("normal")
            if solid_face_plane_keys and isinstance(pt_l, list) and isinstance(norm_l, list) and len(pt_l) == 3 and len(norm_l) == 3:
                try:
                    pl_ex = E.Plane3(
                        point=E.Vec3(*(_Frac(str(x)) for x in pt_l)),
                        normal=E.Vec3(*(_Frac(str(x)) for x in norm_l)),
                    )
                    is_face = canonical_plane_key(pl_ex) in solid_face_plane_keys
                except Exception:
                    is_face = False
            o["coincides_with_solid_face"] = bool(is_face)

        active_steps = sorted(set(obj_active_steps.get(oid, [])))
        never_shown = oid not in obj_first_step and oid not in obj_creation_step and o.get("type") != "quantity"
        first_step = -1 if never_shown else obj_creation_step.get(oid, obj_first_step.get(oid, 0))
        s_role = o.get("surface_role")
        prod_op = str((o.get("source") or {}).get("producing_operation_id") or "")
        prod_name = str(o.get("producer") or "")
        is_direct_witness = oid in all_direct_goal_witnesses or oid in circumsphere_center_ids

        # Ensure every perpendicular_witness carries a step-gated `min_step`
        pw_meta_o = o.get("perpendicular_witness")
        if isinstance(pw_meta_o, dict) and "min_step" not in pw_meta_o and first_step >= 0:
            pw_meta_o["min_step"] = int(first_step)

        is_redundant_edge_carrier = (
            o.get("type") == "line3"
            and oid not in focused_or_highlighted_ids
            and "target" not in (o.get("display_group") or ())
            and "skew" not in prod_op
            and (oid in edge_line_ref_ids or "edge_line_ref" in (o.get("display_group") or ()))
            and bool(_find_visible_edge_segment_for_line(oid, set(obj_map)))
            and not is_direct_witness
        )
        is_redundant_proj_line = (
            o.get("type") == "line3"
            and oid not in focused_or_highlighted_ids
            and "target" not in (o.get("display_group") or ())
            and prod_name in ("op.project_point_to_line", "op.project_point_to_plane")
            and str((o.get("source") or {}).get("proof_node_id") or "") in finite_seg_proof_nodes
            and not is_direct_witness
            and not any(
                int(st.get("step_index") or 0) > first_step
                and st.get("presentation_role") != "OBSERVATION"
                and oid in (st.get("depends_on") or ())
                for st in formation_steps
            )
        )

        if (
            never_shown
            or oid in superseded_dihedral_helpers
            or (oid in edge_line_ref_ids and not obj_active_steps.get(oid))
            or is_redundant_edge_carrier
            or is_redundant_proj_line
        ):
            v_role = "superseded_math_helper"
        elif prod_name == "sphere_foundation_great_circle":
            v_role = "construction_helper"
        elif o.get("type") in ("solid", "curved_solid") or (o.get("type") == "sphere3" and o.get("origin") == "given"):
            v_role = "primary_solid"
        elif prod_name in _SPHERE_RADIUS_WITNESS_PRODUCERS:
            v_role = "goal_witness"
        elif (o.get("type") == "section" and prod_name != "cone_axial_section_witness") or s_role == "SECTION_REGION" or (o.get("type") in ("circle3", "ellipse3") and o.get("origin") == "derived"):
            v_role = "section"
        elif (
            o.get("type") == "plane3"
            and o.get("coincides_with_solid_face") is True
            and s_role != "AUXILIARY_PLANE"
            and not is_direct_witness
            and oid not in derived_goal_requested_planes
        ):
            v_role = "solid_face_plane"
            if o.get("surface_role") == "CUTTING_PLANE":
                o["surface_role"] = "SOLID_FACE"
        elif (
            o.get("type") == "plane3"
            and (
                oid in cutting_plane_ids
                or (
                    (s_role == "CUTTING_PLANE" or "CONSTRUCT_CUTTING_OBJECT" in (o.get("formation_roles") or ()))
                    and not oid.startswith(("bis_", "mp_tt_"))
                    and "auxiliary" not in (o.get("display_group") or ())
                )
            )
        ):
            v_role = "cutting_plane"
        elif (
            prod_name in auxiliary_producers
            or oid in edge_line_ref_ids
            or "edge_line_ref" in (o.get("display_group") or ())
            or (o.get("type") in ("plane3", "line3") and prod_op in scaffolding_ops)
            or (
                o.get("type") in ("plane3", "line3")
                and prod_op in witness_capable_ops
                and not is_direct_witness
            )
            or (
                o.get("type") == "plane3"
                and prod_op in ("op.plane_through_three_points", "op.plane_through_line_and_point")
                and oid not in derived_goal_requested_planes
                and not _plane_has_exterior_witness_at_step(oid, last_step_idx)
            )
            or (
                o.get("type") == "segment3"
                and o.get("authoritative") is False
                and not is_direct_witness
                and (
                    "auxiliary" in (o.get("display_group") or ())
                    or "sphere_bisector" in (o.get("display_group") or ())
                    or "axial_section_witness" in (o.get("display_group") or ())
                    or "sphere_plane_aux" in (o.get("display_group") or ())
                    or oid.startswith(("seg_bis_", "seg_gen_"))
                )
            )
            or (
                "auxiliary" in (o.get("display_group") or ())
                and not is_direct_witness
            )
            or (o.get("authoritative") is False and not is_direct_witness and prod_op not in witness_capable_ops)
        ):
            v_role = "construction_helper"
        else:
            v_role = "goal_witness"
        o["visual_role"] = v_role

        # Goal group membership combining DAG ownership & active step ownership
        goal_groups: list[str] = []
        if all_goal_ids:
            if prod_name == "cone_axial_section_witness" and o.get("depends"):
                dep_pl = next((str(d) for d in (o.get("depends") or ()) if obj_map.get(str(d), {}).get("type") == "plane3"), None)
                if dep_pl:
                    for g_id in all_goal_ids:
                        if dep_pl in goal_owned_objs[g_id]:
                            goal_groups.append(g_id)
            if not goal_groups:
                for g_id in all_goal_ids:
                    if oid in goal_owned_objs[g_id] or oid in direct_goal_witness_by_goal.get(g_id, ()):
                        goal_groups.append(g_id)
                if goal_groups:
                    # An object reused across goals also belongs to the goal of the step that creates it.
                    for st in formation_steps:
                        if oid in (st.get("created_ids") or ()):
                            goal_groups += [g for g in (st.get("active_goal_groups") or ()) if g in all_goal_ids and g not in goal_groups]
                            break
            if not goal_groups and active_steps:
                active_set_s = set(active_steps)
                for st in formation_steps:
                    if int(st.get("step_index") or 0) in active_set_s:
                        for g_id in st.get("active_goal_groups") or ():
                            if g_id not in goal_groups:
                                goal_groups.append(g_id)
            if not goal_groups:
                goal_groups = [all_goal_ids[0]]

        # Compute completion-aware pedagogical retirement boundary `retire_after`
        hide_after: int | None = None
        lifecycle_reason = "persistent_active"
        has_exterior_ext = False

        if v_role == "superseded_math_helper":
            hide_after = -1
            lifecycle_reason = "superseded_by_finite_witness"
        elif oid in carrier_retire_at_step:
            ret_at = carrier_retire_at_step[oid]
            downstream_used = any(
                int(st.get("step_index") or 0) > ret_at and st.get("presentation_role") == "CONSTRUCTION" and oid in (st.get("depends_on") or ())
                and not st.get("angle_witness_meta")
                for st in formation_steps
            )
            if not downstream_used:
                if ret_at > first_step:
                    if v_role == "construction_helper" and o.get("origin") != "given":
                        pre_ret_uses = [
                            s for s in (*active_steps, obj_max_dep_consumer_step.get(oid, first_step))
                            if first_step <= s < ret_at
                        ]
                        hide_after = max(pre_ret_uses) if pre_ret_uses else (ret_at - 1)
                    else:
                        hide_after = ret_at - 1
                    lifecycle_reason = "superseded_by_finite_angle_rays"
                else:
                    v_role = "superseded_math_helper"
                    o["visual_role"] = v_role
                    hide_after = -1
                    lifecycle_reason = "superseded_by_finite_witness"
        elif v_role == "solid_face_plane" and active_steps:
            # Find highest step that actually constructs/projects on or witnesses this face plane
            geom_face_steps = [
                int(st.get("step_index") or 0)
                for st in formation_steps
                if (
                    oid in (st.get("created_ids") or ())
                    or (
                        oid in (st.get("depends_on") or ())
                        and not (
                            st.get("angle_witness_meta")
                            and st.get("created_ids")
                            and oid not in (st.get("focus_ids") or ())
                            and oid != (st.get("angle_witness_meta") or {}).get("plane_id")
                        )
                    )
                    or oid in (st.get("focus_ids") or ())
                    or oid == (st.get("angle_witness_meta") or {}).get("plane_id")
                )
            ]
            max_act = max(geom_face_steps) if geom_face_steps else max(active_steps)
            hide_after = max_act
            lifecycle_reason = "retired_after_solid_face_reference"
        elif v_role == "cutting_plane":
            matched_secs = [
                (sec_id, sec_sidx, sec_obj)
                for sec_id, sec_sidx, sec_obj in section_obj_steps
                if sec_sidx >= first_step and _plane_linked_to_section(oid, sec_id, sec_sidx, sec_obj)
            ]
            if matched_secs:
                sec_id_m, sec_step, _sec_obj_m = max(matched_secs, key=lambda x: x[1])
                has_exterior_ext = _plane_has_exterior_witness_at_step(oid, sec_step)
                if not has_exterior_ext and first_step < sec_step:
                    hide_after = sec_step - 1
                    lifecycle_reason = "retired_after_section_formed"
                elif not has_exterior_ext and sec_step < last_step_idx:
                    hide_after = sec_step
                    lifecycle_reason = "retired_after_section_formed"
                elif has_exterior_ext and sec_step < last_step_idx and len(all_goal_ids) >= 2:
                    max_owned_end = max((goal_end_step[g] for g in goal_groups if g in goal_end_step), default=last_step_idx)
                    if max_owned_end < last_step_idx:
                        hide_after = max(sec_step, max_owned_end)
                        lifecycle_reason = "retired_after_goal_group"
        elif prod_name == "sphere_foundation_great_circle":
            owner_sph_id = str(o.get("sphere_owner_id") or "")
            owner_sph_step = (
                obj_creation_step.get(owner_sph_id, obj_first_step.get(owner_sph_id))
                if owner_sph_id
                else sph_built_step
            )
            if owner_sph_step is not None and first_step < owner_sph_step:
                hide_after = owner_sph_step - 1
                lifecycle_reason = "retired_after_sphere_formed"
            elif owner_sph_step is not None and owner_sph_step < last_step_idx:
                hide_after = owner_sph_step
                lifecycle_reason = "retired_after_sphere_formed"
        elif (
            v_role == "construction_helper"
            and sph_built_step is not None
            and (
                prod_op in circumsphere_helper_ops
                or "bisector" in prod_name
                or "sphere" in prod_name
                or oid.startswith(("bis_", "ax_circ", "seg_bis_", "seg_gen_", "cone_bis_mid_"))
                or prod_op in ("op.triangle_circumcenter",)
            )
            and oid not in circumsphere_center_ids
            and o.get("type") in ("plane3", "line3", "segment3", "point3")
        ):
            if first_step < sph_built_step:
                hide_after = sph_built_step - 1
                lifecycle_reason = "retired_after_circumsphere_built"
            elif sph_built_step < last_step_idx and o.get("type") in ("plane3", "line3", "segment3", "point3"):
                hide_after = sph_built_step
                lifecycle_reason = "retired_after_circumsphere_built"
        elif (
            v_role in ("section", "construction_helper")
            and prod_name == "cone_axial_section_witness"
        ):
            dep_pl = next((str(d) for d in (o.get("depends") or ()) if obj_map.get(str(d), {}).get("type") == "plane3"), None)
            if dep_pl:
                matched_ax = [
                    (sec_id, sec_sidx, sec_obj)
                    for sec_id, sec_sidx, sec_obj in section_obj_steps
                    if sec_sidx >= first_step and _plane_linked_to_section(dep_pl, sec_id, sec_sidx, sec_obj)
                ]
                if matched_ax and o.get("type") == "polygon3":
                    _sid_ax, sec_step_ax, _so_ax = max(matched_ax, key=lambda x: x[1])
                    if first_step < sec_step_ax:
                        hide_after = sec_step_ax - 1
                        lifecycle_reason = "retired_after_section_formed"
        elif (
            v_role == "construction_helper"
            and (o.get("origin") != "given" or oid in edge_line_ref_ids or "edge_line_ref" in (o.get("display_group") or ()))
            and o.get("type") in ("plane3", "line3", "segment3")
            and active_steps
        ):
            max_helper_act = max(max(active_steps), obj_max_dep_consumer_step.get(oid, first_step))
            if prod_name == "perp_face_altitude_witness" and goal_groups:
                own_goal_end = max((goal_end_step[g] for g in goal_groups if g in goal_end_step), default=max_helper_act)
                max_helper_act = max(max_helper_act, own_goal_end)
            if (oid in edge_line_ref_ids or "edge_line_ref" in (o.get("display_group") or ())) and _find_visible_edge_segment_for_line(oid, set(obj_map)):
                # Retire an infinite carrier line as soon as its explicit helper/consumer steps end.
                helper_constr = [s for s in active_steps if s in construction_step_indices]
                max_helper_act = max(helper_constr) if helper_constr else (max(active_steps) if active_steps else obj_max_dep_consumer_step.get(oid, first_step))
            elif o.get("type") == "line3" and "target" not in (o.get("display_group") or ()):
                helper_constr = [
                    s for s in (*active_steps, obj_max_dep_consumer_step.get(oid, first_step))
                    if s in construction_step_indices
                ]
                has_active_dep_point = any(
                    so_c.get("type") == "point3"
                    and oid in (so_c.get("depends") or ())
                    for so_c in scene_objs
                )
                if helper_constr and max(helper_constr) < last_step_idx and not has_active_dep_point:
                    max_helper_act = max(helper_constr)
            if max_helper_act < last_step_idx:
                hide_after = max_helper_act
                lifecycle_reason = "retired_after_helper_consumed"

        # Cross-goal isolation: objects owned strictly by earlier goals retire when their last owning goal finishes,
        # while NEVER retiring before an owning goal's conclusion/observation step!
        if (
            len(all_goal_ids) >= 2
            and v_role in ("construction_helper", "cutting_plane", "solid_face_plane")
            and o.get("origin") != "given"
            and goal_groups
        ):
            max_owned_end = max((goal_end_step[g] for g in goal_groups if g in goal_end_step), default=last_step_idx)
            if max_owned_end < last_step_idx and (hide_after is None or (hide_after >= 0 and max_owned_end < hide_after)):
                hide_after = max_owned_end
                lifecycle_reason = "retired_after_goal_group"
        elif (
            len(all_goal_ids) >= 2
            and v_role == "goal_witness"
            and o.get("origin") == "derived"
            and o.get("type") in ("line3", "plane3", "segment3", "point3")
            and oid not in all_direct_goal_witnesses - set().union(*(direct_goal_witness_by_goal.get(g, set()) for g in goal_groups))
            and goal_groups
            # An edge or height of the given solid is part of the figure every later goal stands on, never goal-scoped.
            and not {"CONSTRUCT_BASE", "CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY", "CONSTRUCT_TRANSLATED_FACE"} & set(o.get("formation_roles") or ())
        ):
            is_shared_multi = len(goal_groups) >= 2 and any(g_end == last_step_idx for g_id_x, g_end, _, _ in goal_entries if g_id_x in goal_groups)
            if not is_shared_multi and o.get("producer") not in ("section.edge_intersection", "section.face_trace"):
                max_owned_end = max((goal_end_step[g] for g in goal_groups if g in goal_end_step), default=last_step_idx)
                later_goal_nodes = [g_nd_l for _gid_l, g_end_l, g_nd_l, _rid_l in goal_entries if g_end_l > max_owned_end]
                passive_scalar_kinds = {
                    "solid_volume",
                    "curved_solid_volume",
                    "curved_solid_lateral_area",
                    "curved_solid_surface_area",
                    "curved_solid_total_area",
                    "curved_volume_ratio",
                    "curved_residual_volume",
                }
                only_passive_scalar_later = bool(later_goal_nodes) and all(
                    g_nd_l is not None
                    and str((g_nd_l.geometry_context or {}).get("goal_kind") or "") in passive_scalar_kinds
                    for g_nd_l in later_goal_nodes
                ) and not any(
                    st_l.get("step_index", -1) > max_owned_end
                    and any(
                        obj_map.get(c_l, {}).get("type") in ("sphere3", "section")
                        or (obj_map.get(c_l, {}).get("type") == "curved_solid" and obj_map.get(c_l, {}).get("curved_kind") == "ball")
                        or (
                            obj_map.get(c_l, {}).get("type") == "point3"
                            and obj_map.get(c_l, {}).get("origin") != "given"
                        )
                        for c_l in (st_l.get("created_ids") or ())
                    )
                    for st_l in formation_steps
                )
                if max_owned_end < last_step_idx and (
                    o.get("type") in ("line3", "plane3")
                    or (
                        not only_passive_scalar_later
                        and (
                            o.get("authoritative") is False
                            or o.get("producer") in ("op.project_point_to_plane", "op.project_point_to_line", *_SPHERE_RADIUS_WITNESS_PRODUCERS)
                        )
                    )
                ):
                    if hide_after is None or (hide_after >= 0 and max_owned_end < hide_after):
                        hide_after = max_owned_end
                        lifecycle_reason = "retired_after_goal_group"

        # Normalize `hide_after` when `>= last_step_idx` back to `None` (persists to end)
        if isinstance(hide_after, int) and hide_after >= last_step_idx:
            hide_after = None

        # Multi-interval `active_windows` computation separating initial window and genuine later re-uses
        reappear_steps: list[int] = []
        active_windows: list[list[int]] = []
        if v_role == "superseded_math_helper" or (isinstance(hide_after, int) and hide_after < 0):
            active_windows = []
            reappear_steps = []
        elif hide_after is not None:
            # First contiguous active span from first_step through hide_after; a genuine disjoint reactivation must occur at >= hide_after + 2
            span0_end = max(first_step, hide_after)
            excluded_reactivation_steps: set[int] = set()
            if lifecycle_reason == "retired_after_circumsphere_built" and sph_built_step is not None:
                excluded_reactivation_steps.add(sph_built_step)
            if lifecycle_reason == "retired_after_sphere_formed":
                owner_sph_id = str(o.get("sphere_owner_id") or "")
                owner_sph_step = (
                    obj_creation_step.get(owner_sph_id, obj_first_step.get(owner_sph_id))
                    if owner_sph_id
                    else sph_built_step
                )
                if owner_sph_step is not None:
                    excluded_reactivation_steps.add(owner_sph_step)
            if lifecycle_reason == "retired_after_section_formed" and not has_exterior_ext:
                excluded_reactivation_steps.update(sec_s for _, sec_s, _ in section_obj_steps)
            if v_role == "solid_face_plane":
                excluded_reactivation_steps.update(
                    int(st.get("step_index") or 0)
                    for st in formation_steps
                    if st.get("angle_witness_meta") and oid not in (st.get("focus_ids") or ())
                )
            later_geom_uses = sorted(
                s for s in obj_geom_steps.get(oid, set())
                if s >= span0_end + 2 and s not in excluded_reactivation_steps
            )
            # Only reactivate on genuine downstream non-passive consumer steps after a >=1-step retired gap
            if v_role in ("goal_witness", "construction_helper", "solid_face_plane") and later_geom_uses:
                tail_windows = _coalesce_step_windows(later_geom_uses)
                active_windows = [[first_step, span0_end], *tail_windows]
                reappear_steps = [k for w in active_windows[1:] for k in range(w[0], w[1] + 1)]
                if len(active_windows) >= 2:
                    lifecycle_reason = "multi_window_reactivated"
            else:
                active_windows = [[first_step, span0_end]]
                reappear_steps = []
        else:
            active_windows = [[first_step, last_step_idx]]
            reappear_steps = []

        # Cross-goal isolation for active_windows: close windows across intervening unrelated goal steps
        if (
            len(all_goal_ids) >= 2
            and o.get("origin") != "given"
            and v_role in ("construction_helper", "cutting_plane", "solid_face_plane")
            and goal_groups
            and active_windows
        ):
            raw_win_steps = [k for w in active_windows for k in range(w[0], w[1] + 1)]
            own_group_set = set(goal_groups)
            filtered_steps: list[int] = []
            for k_s in raw_win_steps:
                if 0 <= k_s < len(formation_steps):
                    fst_k = formation_steps[k_s]
                    st_g = set(fst_k.get("active_goal_groups") or ())
                    direct_refs_k = (
                        set(fst_k.get("created_ids") or ())
                        | set(fst_k.get("focus_ids") or ())
                        | set(fst_k.get("highlighted_ids") or ())
                        | set(fst_k.get("depends_on") or ())
                    )
                    if fst_k.get("pedagogical_category") != "given" and st_g and not (own_group_set & st_g) and oid not in direct_refs_k:
                        continue
                filtered_steps.append(k_s)
            if len(filtered_steps) < len(raw_win_steps):
                if not filtered_steps:
                    v_role = "superseded_math_helper"
                    o["visual_role"] = v_role
                    hide_after = -1
                    active_windows = []
                    reappear_steps = []
                    lifecycle_reason = "superseded_by_finite_witness"
                else:
                    active_windows = _coalesce_step_windows(filtered_steps)
                    hide_after = active_windows[0][1] if active_windows[0][1] < last_step_idx else None
                    reappear_steps = [k for w in active_windows[1:] for k in range(w[0], w[1] + 1)]
                    if len(active_windows) >= 2:
                        lifecycle_reason = "multi_window_reactivated"
                    for w_tail in active_windows[1:]:
                        if 0 <= w_tail[0] < len(formation_steps):
                            rl = formation_steps[w_tail[0]].setdefault("reappear_ids", [])
                            if oid not in rl:
                                rl.append(oid)

        # Populate `retired_ids` at every window boundary `e_m + 1 <= last_step_idx` when inactive at `e_m + 1`
        if v_role != "superseded_math_helper" and active_windows:
            active_step_union = {k for w in active_windows for k in range(w[0], w[1] + 1)}
            for w in active_windows:
                ret_step_idx = w[1] + 1
                if 0 <= ret_step_idx <= last_step_idx and ret_step_idx not in active_step_union:
                    ret_list = formation_steps[ret_step_idx].setdefault("retired_ids", [])
                    if oid not in ret_list:
                        ret_list.append(oid)

        ped_role_name = (
            "superseded_math_helper" if v_role == "superseded_math_helper"
            else "primary_solid" if v_role == "primary_solid"
            else "cutting_plane" if v_role == "cutting_plane"
            else "section_witness" if v_role == "section"
            else "direct_goal_witness" if is_direct_witness
            else "scaffolding_helper"
        )

        o["visibility_lifecycle"] = {
            "first_step": int(first_step),
            "hide_after_step": hide_after,
            "active_steps": active_steps,
            "active_windows": active_windows,
            "reappear_steps": reappear_steps,
            "goal_group_ids": goal_groups,
            "pedagogical_role": ped_role_name,
            "lifecycle_reason": lifecycle_reason,
        }

    for pw_d, dn_vref in deferred_perp_min_step_targets:
        if dn_vref:
            matching_sidxs = [
                int(st.get("step_index") or 0)
                for st in formation_steps
                if dn_vref in (st.get("verification_refs") or ())
            ]
            if matching_sidxs:
                pw_d["min_step"] = (
                    max(matching_sidxs)
                    if pw_d.get("rule") == "common_perpendicular_skew_lines"
                    else matching_sidxs[0]
                )

    _attach_topology(scene_objs)
    for idx_sync in range(min(len(events), len(formation_steps))):
        events[idx_sync]["step_index"] = idx_sync
        formation_steps[idx_sync]["step_index"] = idx_sync
    assert len(events) == len(formation_steps), f"events/formation.steps mismatch: {len(events)} != {len(formation_steps)}"

    base_right_angles, equal_segment_marks = _compute_base_right_angles_and_equal_marks(
        frame,
        proof_graph,
        scene_objs,
        formation_steps,
        points_rat_map,
        obj_creation_step,
        obj_first_step,
        midpoint_witness_records,
    )

    render_dep_summary = {
        "render_object_count": len(scene_objs),
        "render_auxiliary_count": sum(1 for o in scene_objs if "auxiliary" in (o.get("display_group") or [])),
        "suppressed_redundant_auxiliary_count": len(suppressed_ids),
        "render_event_count": len(events),
        "formation_step_count": len(formation_steps),
        "render_dependency_edge_count": sum(len(o.get("depends") or ()) for o in scene_objs),
    }
    pres_layers = dict(getattr(presentation_graph, "dependency_layers", None) or {})
    pres_layers["render_dependency_graph"] = render_dep_summary

    scene3d: dict[str, Any] = {
        "bridge_version": SCENE3D_BRIDGE_VERSION,
        "objects": scene_objs,
        "events": events,
        "formation": {"steps": formation_steps},
        "free_objects": [],
        "unused_auxiliary_ids": [],
        **({"base_right_angles": base_right_angles} if base_right_angles else {}),
        **({"equal_segment_marks": equal_segment_marks} if equal_segment_marks else {}),
        "semantic_presentation_contract": {
            "schema_version": "semantic-presentation-contract/1",
            "lifecycle_schema": "active-windows/2",
            "authoritative_pedagogy": True,
            "retired_plane_label_policy": "hide_with_plane",
            "focus_policy": "step_contract_only",
            "object_roles": {
                str(o["id"]): {
                    "type": o.get("type"),
                    "origin": o.get("origin"),
                    "visual_role": o.get("visual_role"),
                    **({"geometric_role": o["geometric_role"]} if o.get("geometric_role") else {}),
                }
                for o in scene_objs
                if o.get("id") and o.get("type") != "quantity"
            },
        },
        "diagnostics": {
            "source_proof_graph_id": proof_graph.graph_id,
            "source_presentation_graph_id": presentation_graph.graph_id,
            "dynamic_planner_used": True,
            "suppressed_redundant_auxiliary_ids": sorted(suppressed_ids),
            "omitted_unnecessary_points": sorted(orphan_point_ids),
            "unit_diagnostics": unit_diag,
            "dependency_layers": pres_layers,
        },
        "chart_metric": [list(r) for r in frame.chart_metric_strs],
        "length_unit": eff_unit,
    }
    saved_retired_by_step = {i: list(st.get("retired_ids") or ()) for i, st in enumerate(formation_steps)}
    _apply_learner_names(scene3d, all_names)
    construction_continuity.enrich_construction_continuity(scene3d)
    # Restore lifecycle `retired_ids` wiped by continuity enrichment (without breaking continuity fields)
    for i, st in enumerate(formation_steps):
        if i in saved_retired_by_step:
            st["retired_ids"] = list(saved_retired_by_step[i])
    # Re-apply learner names AFTER enrich_construction_continuity so step_summary.what/result/inputs never retain raw tokens
    _apply_learner_names(scene3d, all_names)
    classify_and_attach_point_provenance(frame, proof_graph, scene3d, all_names)
    return scene3d


def validate_point_provenance_and_visibility(scene3d: dict[str, Any]) -> dict[str, Any]:
    """Audit structured point provenance, dependency step order, and zero premature point leakage."""
    issues: list[str] = []
    objs = list(scene3d.get("objects") or ())
    obj_map = {o.get("id"): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())

    first_vis_step: dict[str, int] = {}
    for st in steps:
        sidx = int(st.get("step_index", 0))
        for oid in st.get("visible_ids") or ():
            if oid not in first_vis_step:
                first_vis_step[oid] = sidx

    pt_first: dict[str, int] = {}
    for o in objs:
        if o.get("type") != "point3":
            continue
        oid = str(o.get("id") or "")
        prov = o.get("point_provenance")
        if not isinstance(prov, dict):
            issues.append(f"point {oid!r} missing point_provenance")
            continue
        for req_k in (
            "point_id", "label", "category", "is_free_representative", "source_relation",
            "construction_action", "supporting_objects", "dependency_ids",
            "first_valid_step_index", "witness", "pedagogical_role", "visibility_role",
        ):
            if req_k not in prov:
                issues.append(f"point {oid!r} point_provenance missing {req_k!r}")
        fvs = int(prov.get("first_valid_step_index", -1))
        if fvs != first_vis_step.get(oid, -2):
            issues.append(f"point {oid!r} first_valid_step_index {fvs} != actual first visible step {first_vis_step.get(oid)}")
        pt_first[oid] = fvs
        for dep in prov.get("dependency_ids") or ():
            if dep in obj_map and obj_map[dep].get("render") != "non_visual":
                dep_step = first_vis_step.get(dep, 10**6)
                if dep_step > fvs:
                    issues.append(f"point {oid!r} at step {fvs} depends on future object {dep!r} at step {dep_step}")

    for st in steps:
        sidx = int(st.get("step_index", 0))
        for key in ("visible_ids", "created_ids", "highlighted_ids", "focus_ids"):
            for oid in st.get(key) or ():
                if oid in pt_first and sidx < pt_first[oid]:
                    issues.append(f"step {sidx} {key} exposes premature point {oid!r} (valid at step {pt_first[oid]})")

    return {
        "valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "point_count": len(pt_first),
    }


def validate_presentation_step_graph(
    proof_graph: ConstructionProofGraph,
    pres_graph: PresentationStepGraph,
) -> dict[str, Any]:
    """Audit all student-facing pedagogical & epistemic invariants."""
    issues: list[str] = []
    if pres_graph.source_proof_graph_id != proof_graph.graph_id:
        issues.append("source_proof_graph_id mismatch")

    node_map = proof_graph.node_map()
    verified_objs = {oid for oid, obj in proof_graph.objects.items() if obj.supporting_node_id in node_map and node_map[obj.supporting_node_id].verification_status == "VERIFIED"}
    for n in proof_graph.nodes:
        if n.verification_status == "VERIFIED":
            verified_objs.update(n.output_objects)
    constituents = derive_section_constituents(proof_graph)
    verified_objs.update(constituents["all_constituent_ids"])

    seen_step_ids: set[str] = set()
    for expected_idx, step in enumerate(pres_graph.steps):
        if step.step_index != expected_idx:
            issues.append(f"non-sequential step_index at {step.step_id}: {step.step_index} != {expected_idx}")
        if step.step_id in seen_step_ids:
            issues.append(f"duplicate step_id {step.step_id}")

        for oid in step.object_ids:
            if oid not in verified_objs:
                issues.append(f"{step.step_id} introduces object {oid!r} absent from verified ProofGraph")

        if not step.construction_graph_refs:
            issues.append(f"{step.step_id} lacks construction_graph_refs evidence")
        for ref in step.construction_graph_refs:
            if ref not in node_map:
                issues.append(f"{step.step_id} references missing proof node {ref!r}")
            elif node_map[ref].verification_status != "VERIFIED":
                issues.append(f"{step.step_id} references non-VERIFIED node {ref!r}")

        for req in step.prerequisite_steps:
            if req not in seen_step_ids:
                issues.append(f"{step.step_id} depends on unseen/future step {req!r}")

        if step.action_type == "MEASURE_GOAL":
            if not any(node_map[r].node_type == "GOAL" for r in step.construction_graph_refs if r in node_map):
                issues.append(f"{step.step_id} is MEASURE_GOAL without backing GOAL node")

        if step.action_type != "INIT_GIVEN" and "node_verification" not in step.explanation_evidence:
            issues.append(f"{step.step_id} missing node_verification provenance in explanation_evidence")

        for bad_tok in _INTERNAL_LEAK_TOKENS:
            if bad_tok in step.learner_text:
                issues.append(f"{step.step_id} learner_text leaks internal token {bad_tok!r}: {step.learner_text!r}")

        seen_step_ids.add(step.step_id)

    return {
        "validator_version": PRESENTATION_VALIDATOR_VERSION,
        "valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "step_count": len(pres_graph.steps),
    }


def _compiled_scene_step_distinctness_signature(scene: dict[str, Any]) -> tuple[tuple[str, ...], tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...]]:
    """Canonical student-facing step sequence signature for detecting disguised duplicate alternative plans."""
    by_id = {str(o.get("id")): o for o in (scene.get("objects") or ()) if o.get("id")}
    steps = list((scene.get("formation") or {}).get("steps") or ())
    text_sig: list[str] = []
    full_sig: list[tuple[str, tuple[str, ...], tuple[str, ...]]] = []
    for st in steps:
        norm_txt = re.sub(r"\s+", " ", str(st.get("learner_text") or "").strip().lower()).rstrip(".")
        c_non_qty = tuple(
            sorted(
                str(x)
                for x in (st.get("created_ids") or ())
                if by_id.get(str(x), {}).get("type") != "quantity"
            )
        )
        f_non_qty = tuple(
            sorted(
                str(x)
                for x in (st.get("focus_ids") or ())
                if by_id.get(str(x), {}).get("type") != "quantity"
            )
        )
        text_sig.append(norm_txt)
        full_sig.append((norm_txt, c_non_qty, f_non_qty))
    return tuple(text_sig), tuple(full_sig)


def validate_multiplan_switching(
    frame: InitialGeometryFrame,
    plans: tuple[Any, ...],
    *,
    compiled_scenes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compile and audit all multi-plan Scene3D switch invariants (including disguised duplicate plan detection)."""
    if not plans:
        return {
            "valid": False,
            "issues": ["empty plans list"],
            "classified_issues": [{"code": "MULTIPLAN_SWITCH_INVARIANT_ERROR", "severity": "MAJOR", "detail": "empty plans list"}],
            "severity_counts": {"CRITICAL": 0, "MAJOR": 1, "MINOR": 0},
            "max_severity": "MAJOR",
            "plan_bundles": [],
        }

    bundles: list[dict[str, Any]] = []
    issues: list[str] = []
    classified_issues: list[dict[str, str]] = []
    answers: set[str] = set()
    given_sets: list[frozenset[str]] = []
    scene_step_sigs: list[tuple[tuple[str, ...], tuple[tuple[str, tuple[str, ...], tuple[str, ...]], ...]]] = []

    def _add_mp_issue(code: str, sev: str, msg: str) -> None:
        issues.append(msg)
        classified_issues.append({"code": code, "severity": sev, "detail": msg})

    for idx, plan in enumerate(plans):
        pres_check = validate_presentation_step_graph(plan.proof_graph, plan.presentation_graph)
        if not pres_check["valid"]:
            for x in pres_check["issues"]:
                _add_mp_issue("MULTIPLAN_SWITCH_INVARIANT_ERROR", "MAJOR", f"plan_{idx + 1}: {x}")
        if compiled_scenes is not None and idx < len(compiled_scenes):
            scene = compiled_scenes[idx]
        else:
            scene = compile_proof_graph_to_scene3d(frame, plan.proof_graph, plan.presentation_graph)
        rep: VerificationReport = verify_full_proof_and_scene(
            plan.proof_graph, frame.chart_metric, scene3d=scene, strict_node_replay=True
        )
        if not rep.passed:
            _add_mp_issue(
                "MULTIPLAN_L0_L4_FAILURE",
                "CRITICAL",
                f"plan_{idx + 1} failed L0-L4 Scene3D verification: {rep.failure_code}",
            )

        answers.add(str(plan.answer))
        omitted_orphans = set((scene.get("diagnostics") or {}).get("omitted_unnecessary_points") or ())
        given_core_ids = frozenset(
            o["id"] for o in scene["objects"] if o.get("origin") == "given" and o.get("type") in ("point3", "solid")
        )
        missing_frame_pts = set(frame.points.keys()) - given_core_ids - omitted_orphans
        if missing_frame_pts:
            _add_mp_issue(
                "MULTIPLAN_SWITCH_INVARIANT_ERROR",
                "MAJOR",
                f"plan_{idx + 1} dropped given frame points: {sorted(missing_frame_pts)}",
            )
        given_sets.append(given_core_ids)

        scene_ids = {o["id"] for o in scene["objects"]}
        for step in scene["formation"]["steps"]:
            for vis in step.get("visible_ids", []):
                if vis not in scene_ids:
                    _add_mp_issue(
                        "MULTIPLAN_SWITCH_INVARIANT_ERROR",
                        "MAJOR",
                        f"plan_{idx + 1} step {step['step_id']} references missing object {vis!r}",
                    )
            for hi in step.get("highlighted_ids", []):
                if hi not in scene_ids:
                    _add_mp_issue(
                        "MULTIPLAN_SWITCH_INVARIANT_ERROR",
                        "MAJOR",
                        f"plan_{idx + 1} step {step['step_id']} highlights non-existent {hi!r}",
                    )
        if scene.get("chart_metric") != [list(r) for r in frame.chart_metric_strs]:
            _add_mp_issue("MULTIPLAN_L0_L4_FAILURE", "CRITICAL", f"plan_{idx + 1} altered chart_metric")

        scene_step_sigs.append(_compiled_scene_step_distinctness_signature(scene))
        bundles.append(
            {
                "plan_rank": plan.rank,
                "answer": plan.answer,
                "source_proof_graph_id": scene["diagnostics"]["source_proof_graph_id"],
                "scene_object_ids": sorted(scene_ids),
                "step_count": len(scene["formation"]["steps"]),
                "auxiliary_object_ids": sorted(
                    o["id"] for o in scene["objects"] if "auxiliary" in (o.get("display_group") or [])
                ),
                "l0_l4_passed": rep.passed,
                "presentation_valid": pres_check["valid"],
            }
        )

    if len(answers) != 1:
        _add_mp_issue(
            "MULTIPLAN_ANSWER_MISMATCH",
            "CRITICAL",
            f"Alternative plans produced conflicting mathematical answers: {sorted(answers)}",
        )
    if len(set(given_sets)) != 1:
        _add_mp_issue(
            "MULTIPLAN_SWITCH_INVARIANT_ERROR",
            "MAJOR",
            "Given object set changed when switching plans",
        )
    pg_ids = [b["source_proof_graph_id"] for b in bundles]
    if len(pg_ids) != len(set(pg_ids)):
        _add_mp_issue(
            "DISGUISED_DUPLICATE_PLAN",
            "MAJOR",
            "Duplicate source_proof_graph_id across alternative plan bundles",
        )

    for i in range(len(scene_step_sigs)):
        for j in range(i + 1, len(scene_step_sigs)):
            txt_i, full_i = scene_step_sigs[i]
            txt_j, full_j = scene_step_sigs[j]
            if txt_i and (txt_i == txt_j or full_i == full_j):
                _add_mp_issue(
                    "DISGUISED_DUPLICATE_PLAN",
                    "MAJOR",
                    f"DISGUISED_DUPLICATE_PLAN: plan_{i + 1} and plan_{j + 1} compile to identical student-facing step sequences",
                )

    sev_counts = {"CRITICAL": 0, "MAJOR": 0, "MINOR": 0}
    for ci in classified_issues:
        sev_counts[ci["severity"]] = sev_counts.get(ci["severity"], 0) + 1
    max_sev = "CRITICAL" if sev_counts["CRITICAL"] > 0 else ("MAJOR" if sev_counts["MAJOR"] > 0 else "NONE")

    parity_verified = bool(
        len(answers) == 1
        and bundles
        and all(b.get("l0_l4_passed") and b.get("presentation_valid") for b in bundles)
        and len(issues) == 0
    )
    return {
        "valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "classified_issues": classified_issues,
        "severity_counts": sev_counts,
        "max_severity": max_sev,
        "plans_count": len(bundles),
        "unique_answer": next(iter(answers)) if len(answers) == 1 else None,
        "answer_parity_verified": parity_verified,
        "plan_bundles": bundles,
    }


def _method_theorem_family(proof_graph: ConstructionProofGraph) -> str:
    ops = {n.producing_operation_id for n in proof_graph.nodes if n.producing_operation_id}
    if "op.common_perpendicular_skew_lines" in ops:
        return "skew_common_perpendicular_direct"
    if "op.plane_through_line_parallel_line" in ops:
        return "skew_parallel_plane_transfer"
    if "op.deduce_parallel_line_plane_transfer" in ops:
        return "parallel_line_plane_transfer"
    if "op.circumscribed_sphere_cone" in ops:
        return "circumscribed_sphere_cone_axis"
    if "op.inscribed_sphere_polyhedron" in ops:
        return "inscribed_sphere_incenter"
    if "op.derive_cone_subsolid_from_section" in ops:
        return "cone_homothetic_subsolid"
    if "op.curved_solid_plane_section" in ops:
        return "curved_solid_plane_section"
    if "op.plane_through_point_parallel_plane" in ops and "op.project_point_to_plane" in ops:
        return "parallel_plane_height_transfer"
    if "op.deduce_planar_perp_from_perp_plane" in ops:
        return "three_perpendiculars_theorem"
    if "op.deduce_line_perp_plane_two_lines" in ops:
        return "two_intersecting_lines_perp_plane"
    if "op.construct_dihedral_linear_angle" in ops and "op.project_point_to_line" in ops:
        return "dihedral_altitude_and_linear_rays"
    if "op.construct_dihedral_linear_angle" in ops:
        return "dihedral_linear_rays_at_edge"
    if "op.circumscribed_sphere_polyhedron" in ops:
        return "circumscribed_sphere_axis_bisector"
    if "op.plane_through_point_parallel_two_lines" in ops:
        return "parallel_two_lines_plane_section"
    if "op.plane_through_point_parallel_plane" in ops:
        return "parallel_plane_section_or_distance"
    if "op.plane_through_point_perp_line" in ops and ("op.intersect_line_plane" in ops or "op.intersect_planes" in ops):
        return "perp_plane_cut_method"
    if "op.triangle_orthocenter" in ops:
        return "triangle_orthocenter_altitude"
    if "op.polyhedron_plane_section" in ops:
        return "polyhedron_plane_section"
    if "op.project_line_to_plane" in ops:
        return "orthogonal_line_projection"
    if "op.line_parallel_through_point" in ops:
        return "parallel_line_shift_angle"
    return "direct_projection_or_formula"


def canonical_method_signature(
    proof_graph: ConstructionProofGraph,
    goal_specs: tuple[Any, ...] | None = None,
) -> str:
    """Vertex-label-invariant and uniform-scale-invariant canonical signature of the proof method."""
    fam = _method_theorem_family(proof_graph)
    ops = sorted(
        n.producing_operation_id
        for n in proof_graph.nodes
        if n.node_type == "CONSTRUCTION" and n.producing_operation_id
    )
    der_rels = sorted(
        {
            str(n.geometry_context.get("relation_kind") or n.producing_operation_id or "")
            for n in proof_graph.nodes
            if n.node_type == "DERIVED_RELATION"
        }
    )
    aux_cnt = len([o for o in proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"])
    goal_kinds = sorted(str(getattr(g, "goal_kind", "") or "") for g in (goal_specs or ()))
    return f"{fam}|aux={aux_cnt}|ops={','.join(ops)}|rels={','.join(der_rels)}|goals={','.join(goal_kinds)}"


def classify_alternative_plan_pair(base_plan: Any, alt_plan: Any) -> str:
    """Truthfully classify why `alt_plan` differs from `base_plan` (no symmetric inflation)."""
    from collections import Counter

    fam_0 = _method_theorem_family(base_plan.proof_graph)
    fam_k = _method_theorem_family(alt_plan.proof_graph)
    if fam_0 != fam_k:
        return "different_mathematical_method"
    ops_0 = [n.producing_operation_id for n in base_plan.proof_graph.nodes if n.producing_operation_id]
    ops_k = [n.producing_operation_id for n in alt_plan.proof_graph.nodes if n.producing_operation_id]
    if Counter(ops_0) != Counter(ops_k):
        return "alternative_operator_chain"
    aux_0 = sorted(
        o.canonical_geom_key
        for o in base_plan.proof_graph.objects.values()
        if o.origin == "AUXILIARY_CONSTRUCTION"
    )
    aux_k = sorted(
        o.canonical_geom_key
        for o in alt_plan.proof_graph.objects.values()
        if o.origin == "AUXILIARY_CONSTRUCTION"
    )
    if fam_0 in ("circumscribed_sphere_axis_bisector", "skew_parallel_plane_transfer", "parallel_line_shift_angle") and aux_0 != aux_k:
        return "symmetric_construction_variant"
    return "alternative_auxiliary_choice"


_COMMUTATIVE_SLOTS_V2: dict[str, frozenset[str]] = {
    "op.plane_through_three_points": frozenset(("a", "b", "c")),
    "op.midpoint_segment": frozenset(("a", "b")),
    "op.connect_segment": frozenset(("a", "b")),
    "op.line_through_points": frozenset(("a", "b")),
    "op.intersect_coplanar_lines": frozenset(("line1", "line2")),
    "op.intersect_planes": frozenset(("plane1", "plane2")),
    "op.common_perpendicular_skew_lines": frozenset(("line1", "line2")),
    "op.deduce_line_perp_plane_two_lines": frozenset(("planar_line1", "planar_line2")),
    "op.plane_through_point_parallel_two_lines": frozenset(("line1", "line2")),
    "op.triangle_centroid": frozenset(("a", "b", "c")),
    "op.triangle_circumcenter": frozenset(("a", "b", "c")),
    "op.triangle_orthocenter": frozenset(("a", "b", "c")),
    "op.construct_dihedral_linear_angle": frozenset(("plane1", "plane2")),
}


def _extract_method_dag_info(
    plan_or_graph: Any,
    goal_specs: tuple[Any, ...] | None = None,
) -> dict[str, Any]:
    """Build role-canonical, commutative-folded, topologically normalized DAG representation of a proof graph."""
    import hashlib
    import json

    pg = getattr(plan_or_graph, "proof_graph", plan_or_graph)
    fam = _method_theorem_family(pg)
    objs = pg.objects

    # 1. Collect role tags from GOAL nodes / goal_specs (invariant to vertex rename and commutative operand list order)
    obj_goal_tags: dict[str, list[str]] = {oid: [] for oid in objs}
    goal_kinds: list[str] = []
    goal_nodes = [n for n in pg.nodes if n.node_type == "GOAL"]
    if goal_nodes:
        for gn in goal_nodes:
            gk = str((gn.geometry_context or {}).get("goal_kind") or "")
            goal_kinds.append(gk)
            ops_map = (gn.geometry_context or {}).get("operands") or {}
            for ok, ov in ops_map.items():
                if isinstance(ov, str) and ov in obj_goal_tags:
                    obj_goal_tags[ov].append(f"g:{gk}.{ok}")
                elif isinstance(ov, (list, tuple)):
                    for item in ov:
                        if isinstance(item, str) and item in obj_goal_tags:
                            obj_goal_tags[item].append(f"g:{gk}.{ok}[]")
    elif goal_specs:
        for gs in goal_specs:
            gk = str(getattr(gs, "goal_kind", "") or "")
            goal_kinds.append(gk)
            for ok, ov in (getattr(gs, "operands", None) or {}).items():
                if isinstance(ov, str) and ov in obj_goal_tags:
                    obj_goal_tags[ov].append(f"g:{gk}.{ok}")
                elif isinstance(ov, (list, tuple)):
                    for item in ov:
                        if isinstance(item, str) and item in obj_goal_tags:
                            obj_goal_tags[item].append(f"g:{gk}.{ok}[]")

    # 2. Identify active construction & derived-relation steps in node list order
    active_nodes = [n for n in pg.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")]
    given_oids = sorted(
        oid for oid, o in objs.items() if getattr(o, "origin", "") == "GIVEN_OBJECT"
    )
    if not given_oids:
        given_oids = sorted(
            o_id
            for n in pg.nodes
            if n.node_type == "GIVEN"
            for o_id in (n.output_objects or ())
        )

    def _norm_step_inputs(nd: Any) -> list[tuple[str, str]]:
        op = str(nd.producing_operation_id or (nd.geometry_context or {}).get("relation_kind") or nd.node_type)
        comm = _COMMUTATIVE_SLOTS_V2.get(op, frozenset())
        ctx_in = (nd.geometry_context or {}).get("inputs")
        if isinstance(ctx_in, dict) and ctx_in:
            items: list[tuple[str, str]] = []
            for sk, sv in ctx_in.items():
                if isinstance(sv, str):
                    items.append(("_sym" if sk in comm else str(sk), sv))
            return items
        return [(f"arg{i}", str(oid)) for i, oid in enumerate(nd.input_object_ids or ())]

    # 3. 2-round structural role coloring for GIVEN objects (zero raw vertex names, zero coordinates)
    colors: dict[str, Any] = {}
    for oid in given_oids:
        okind = getattr(objs.get(oid), "object_kind", "obj")
        colors[oid] = (okind, tuple(sorted(obj_goal_tags.get(oid, ()))))
    for _ in range(2):
        nxt_colors: dict[str, Any] = {}
        for oid in given_oids:
            inc: list[tuple[str, str, tuple[str, ...]]] = []
            for nd in active_nodes:
                op = str(nd.producing_operation_id or (nd.geometry_context or {}).get("relation_kind") or "")
                pairs = _norm_step_inputs(nd)
                if any(v == oid for _, v in pairs):
                    slots = tuple(sorted(sk for sk, v in pairs if v == oid))
                    inc.append((str(nd.node_type), op, slots))
            nxt_colors[oid] = (colors[oid], tuple(sorted(inc)))
        colors = nxt_colors

    # Bucket GIVEN objects by invariant structural role color
    bucket_counts: dict[Any, int] = {}
    given_canon: dict[str, str] = {}
    sorted_buckets = sorted({c for c in colors.values()}, key=lambda x: json.dumps(x, sort_keys=True))
    bucket_idx_map = {b: idx for idx, b in enumerate(sorted_buckets)}
    for oid in given_oids:
        bidx = bucket_idx_map[colors[oid]]
        bucket_counts[bidx] = bucket_counts.get(bidx, 0) + 1
        # Keep bucket ID without tying arbitrary congruent tie order across vertex renames when symmetric
        given_canon[oid] = f"@g{bidx}"

    # 4. Compute topological step depth & bottom-up canonical expressions for constructed/derived outputs
    produced_by: dict[str, tuple[int, Any, str]] = {}
    for s_idx, nd in enumerate(active_nodes):
        slot_map = (nd.geometry_context or {}).get("slot_objects") or {}
        rev_slot = {v: str(k) for k, v in slot_map.items()}
        for oi, out_oid in enumerate(nd.output_objects or ()):
            produced_by[out_oid] = (s_idx, nd, rev_slot.get(out_oid, f"out{oi}"))

    memo_expr: dict[str, tuple[int, Any]] = {}

    def _obj_expr(oid: str, stack: set[str] | None = None) -> tuple[int, Any]:
        if oid in memo_expr:
            return memo_expr[oid]
        if oid in given_canon or oid not in produced_by:
            res = (0, given_canon.get(oid, "@ext"))
            memo_expr[oid] = res
            return res
        seen = stack if stack is not None else set()
        if oid in seen:
            return (0, "@cycle")
        seen.add(oid)
        _, nd, out_slot = produced_by[oid]
        d, step_expr, _ = _node_expr(nd, seen)
        seen.remove(oid)
        res = (d, ("out", out_slot, step_expr))
        memo_expr[oid] = res
        return res

    def _node_expr(nd: Any, seen: set[str] | None = None) -> tuple[int, Any, list[tuple[str, Any]]]:
        op = str(nd.producing_operation_id or (nd.geometry_context or {}).get("relation_kind") or nd.node_type)
        raw_pairs = _norm_step_inputs(nd)
        norm_pairs: list[tuple[str, Any]] = []
        max_d = 0
        for sk, sv in raw_pairs:
            dep_d, dep_e = _obj_expr(sv, seen)
            max_d = max(max_d, dep_d)
            norm_pairs.append((sk, dep_e))
        # Commutative folding: sort pairs by (slot, canonical serialized operand expression)
        norm_pairs_sorted = sorted(norm_pairs, key=lambda kv: (kv[0], json.dumps(kv[1], sort_keys=True)))
        raw_params = (nd.geometry_context or {}).get("params") or {}
        norm_params = sorted((str(pk), str(pv)) for pk, pv in raw_params.items() if "coord" not in str(pk).lower())
        step_d = max_d + 1
        step_expr = (str(nd.node_type), op, tuple(norm_pairs_sorted), tuple(norm_params))
        return step_d, step_expr, raw_pairs

    topo_layers: dict[int, list[Any]] = {}
    seq_canon_ops: list[Any] = []
    op_list: list[str] = []
    for nd in active_nodes:
        step_d, step_expr, raw_pairs = _node_expr(nd)
        topo_layers.setdefault(step_d, []).append(step_expr)
        op_id = str(nd.producing_operation_id or (nd.geometry_context or {}).get("relation_kind") or nd.node_type)
        op_list.append(op_id)
        # Sequential representation preserves step execution order + un-permuted slot names
        raw_slot_items = []
        ctx_in = (nd.geometry_context or {}).get("inputs")
        if isinstance(ctx_in, dict) and ctx_in:
            for rk, rv in sorted(ctx_in.items()):
                if isinstance(rv, str):
                    raw_slot_items.append((str(rk), _obj_expr(rv)[1]))
        else:
            raw_slot_items = [(f"arg{i}", _obj_expr(rv)[1]) for i, rv in enumerate(nd.input_object_ids or ())]
        seq_canon_ops.append((str(nd.node_type), op_id, tuple(raw_slot_items)))

    dag_repr = [
        (d, sorted(layer_exprs, key=lambda e: json.dumps(e, sort_keys=True)))
        for d, layer_exprs in sorted(topo_layers.items())
    ]
    roles_repr = sorted((k, v) for k, v in bucket_counts.items())
    aux_objs = [o for o in objs.values() if getattr(o, "origin", "") == "AUXILIARY_CONSTRUCTION"]
    aux_roles = sorted(
        (str(getattr(o, "object_kind", "")), json.dumps(_obj_expr(oid)[1], sort_keys=True))
        for oid, o in objs.items()
        if getattr(o, "origin", "") == "AUXILIARY_CONSTRUCTION"
    )
    aux_geom_keys = tuple(sorted(str(o.canonical_geom_key) for o in aux_objs))

    dag_hash = hashlib.sha256(json.dumps({"dag": dag_repr, "aux_roles": aux_roles}, sort_keys=True).encode("utf-8")).hexdigest()
    roles_hash = hashlib.sha256(json.dumps(roles_repr, sort_keys=True).encode("utf-8")).hexdigest()
    goals_str = ",".join(sorted(goal_kinds))
    v2_sig = f"{fam}|aux={len(aux_objs)}|roles={roles_hash[:8]}|dag={dag_hash[:16]}|goals={goals_str}"
    return {
        "v2_sig": v2_sig,
        "theorem_family": fam,
        "aux_count": len(aux_objs),
        "aux_geom_keys": aux_geom_keys,
        "op_list": op_list,
        "dag_repr": dag_repr,
        "seq_canon_ops": seq_canon_ops,
        "goal_kinds": tuple(sorted(goal_kinds)),
    }


def canonical_method_signature_v2(
    plan_or_graph: Any,
    goal_specs: tuple[Any, ...] | None = None,
) -> str:
    """DAG-topological, role-canonicalized, commutative-normalized method signature (v2)."""
    return _extract_method_dag_info(plan_or_graph, goal_specs=goal_specs)["v2_sig"]


def classify_method_equivalence(
    plan_a: Any,
    plan_b: Any,
    goal_specs: tuple[Any, ...] | None = None,
) -> tuple[str, dict[str, Any]]:
    """Classify proof plan pair into IDENTICAL_CORE_METHOD, TRIVIAL_REORDERING, EQUIVALENT_AUXILIARY_PERMUTATION, or GENUINELY_DISTINCT_METHOD."""
    from collections import Counter

    info_a = _extract_method_dag_info(plan_a, goal_specs=goal_specs)
    info_b = _extract_method_dag_info(plan_b, goal_specs=goal_specs)
    dag_match = info_a["v2_sig"] == info_b["v2_sig"]
    aux_geom_match = info_a["aux_geom_keys"] == info_b["aux_geom_keys"]
    seq_match = info_a["seq_canon_ops"] == info_b["seq_canon_ops"]
    same_ops_multiset = Counter(info_a["op_list"]) == Counter(info_b["op_list"])

    if dag_match and aux_geom_match and seq_match:
        label = "IDENTICAL_CORE_METHOD"
    elif dag_match and aux_geom_match:
        label = "TRIVIAL_REORDERING"
    elif dag_match:
        label = "EQUIVALENT_AUXILIARY_PERMUTATION"
    else:
        label = "GENUINELY_DISTINCT_METHOD"

    details = {
        "v2_sig_a": info_a["v2_sig"],
        "v2_sig_b": info_b["v2_sig"],
        "dag_match": dag_match,
        "aux_geom_match": aux_geom_match,
        "seq_match": seq_match,
        "same_ops_multiset": same_ops_multiset,
        "theorem_family_a": info_a["theorem_family"],
        "theorem_family_b": info_b["theorem_family"],
    }
    return label, details


def _infer_plan_method_label(
    proof_graph: ConstructionProofGraph,
    rank: int,
    seen_labels: set[str],
    *,
    reserved_points: tuple[str, ...] = (),
    problem_text: str = "",
) -> str:
    """Derive a concise, mathematically grounded Vietnamese method label distinguishing alternative plans."""
    names = learner_display_names(proof_graph, reserved_points=reserved_points, problem_text=problem_text)
    sym = lambda oid: names.get(oid, oid)  # noqa: E731
    ops: list[str] = []
    op_nodes: dict[str, list[Any]] = {}
    goal_kinds: set[str] = set()
    for n in proof_graph.nodes:
        if n.node_type == "GOAL" and n.geometry_context.get("goal_kind"):
            goal_kinds.add(str(n.geometry_context["goal_kind"]))
        if n.producing_operation_id:
            ops.append(n.producing_operation_id)
            op_nodes.setdefault(n.producing_operation_id, []).append(n)

    if "op.common_perpendicular_skew_lines" in ops:
        base_lbl = "Đoạn vuông góc chung trực tiếp"
    elif "op.plane_through_line_parallel_line" in ops:
        nd = op_nodes["op.plane_through_line_parallel_line"][0]
        ctx_in = (nd.geometry_context or {}).get("inputs") or {}
        hl = ctx_in.get("host_line") or (nd.input_object_ids[0] if nd.input_object_ids else "")
        pl = ctx_in.get("parallel_line") or (nd.input_object_ids[1] if len(nd.input_object_ids) > 1 else "")
        h_s, p_s = sym(hl), sym(pl)
        # "chứa SA ∥ CD" reads as "SA ∥ CD"; the relation is between the auxiliary plane and the second line.
        base_lbl = f"Mặt phẳng phụ chứa {h_s}, song song với {p_s}" if h_s and p_s else "Mặt phẳng phụ song song"
    elif "op.deduce_parallel_line_plane_transfer" in ops:
        nd = op_nodes["op.deduce_parallel_line_plane_transfer"][0]
        ctx_in = (nd.geometry_context or {}).get("inputs") or {}
        pt = sym(ctx_in.get("point") or "")
        base_lbl = f"Chuyển khoảng cách qua đường song song tại {pt}" if pt else "Chuyển khoảng cách qua đường song song"
    elif "op.circumscribed_sphere_cone" in ops:
        base_lbl = "Trục hình nón & mặt cầu ngoại tiếp"
    elif "op.inscribed_sphere_polyhedron" in ops:
        base_lbl = "Tâm cách đều các mặt & mặt cầu nội tiếp"
    elif "op.derive_cone_subsolid_from_section" in ops:
        base_lbl = "Thiết diện song song đáy & khối nón đồng dạng"
    elif "op.curved_solid_plane_section" in ops:
        base_lbl = "Mặt phẳng cắt & thiết diện khối tròn xoay"
    elif "op.plane_through_point_parallel_plane" in ops:
        base_lbl = "Mặt phẳng song song phụ"
    elif "op.construct_dihedral_linear_angle" in ops:
        nd = op_nodes["op.construct_dihedral_linear_angle"][0]
        vtx = ((nd.geometry_context or {}).get("params") or {}).get("vertex")
        if "op.project_point_to_line" in ops:
            base_lbl = f"Hạ đường cao tới giao tuyến & dựng góc nhị diện tại {sym(vtx)}" if vtx else "Hạ đường cao tới giao tuyến & dựng góc nhị diện"
        else:
            base_lbl = f"Góc phẳng nhị diện tại {sym(vtx)}" if vtx else "Góc phẳng nhị diện tại giao tuyến"
    elif "op.plane_through_point_perp_line" in ops and "angle_plane_plane" in goal_kinds:
        base_lbl = "Mặt phẳng vuông góc giao tuyến"
    elif "op.circumscribed_sphere_polyhedron" in ops:
        nd = op_nodes["op.circumscribed_sphere_polyhedron"][0]
        ctx_in = (nd.geometry_context or {}).get("inputs") or {}
        ea, eb = ctx_in.get("edge_a"), ctx_in.get("edge_b")
        base_lbl = f"Trục đáy & trung trực {sym(ea)}{sym(eb)}" if ea and eb else "Trục đáy & mặt cầu ngoại tiếp"
    elif "op.polyhedron_plane_section" in ops:
        base_lbl = "Giao tuyến từng mặt & thiết diện"
    elif "op.deduce_planar_perp_from_perp_plane" in ops:
        base_lbl = "Định lý ba đường vuông góc"
    elif "op.deduce_line_perp_plane_two_lines" in ops:
        dnodes = op_nodes["op.deduce_line_perp_plane_two_lines"]
        nd_last = dnodes[-1]
        ctx_last = (nd_last.geometry_context or {}).get("inputs") or {}
        ln = ctx_last.get("line") or (nd_last.input_object_ids[0] if nd_last.input_object_ids else "")
        l1 = ctx_last.get("planar_line1") or (nd_last.input_object_ids[1] if len(nd_last.input_object_ids) > 1 else "")
        l2 = ctx_last.get("planar_line2") or (nd_last.input_object_ids[2] if len(nd_last.input_object_ids) > 2 else "")
        pl = ctx_last.get("plane") or (nd_last.input_object_ids[3] if len(nd_last.input_object_ids) > 3 else "")
        if len(dnodes) >= 2:
            ctx_aux = (dnodes[0].geometry_context or {}).get("inputs") or {}
            aux_pl = ctx_aux.get("plane") or (dnodes[0].input_object_ids[3] if len(dnodes[0].input_object_ids) > 3 else "")
            if ln and pl and aux_pl:
                base_lbl = f"Chứng minh {sym(ln)} ⊥ {sym(pl)} qua mp phụ {sym(aux_pl)}"
            elif ln and pl and l1 and l2:
                base_lbl = f"Chứng minh {sym(ln)} ⊥ {sym(pl)} qua {sym(l1)}, {sym(l2)}"
            else:
                base_lbl = "Chứng minh vuông góc bằng hai đường cắt nhau"
        elif ln and pl and l1 and l2:
            base_lbl = f"Chứng minh {sym(ln)} ⊥ {sym(pl)} qua {sym(l1)}, {sym(l2)}"
        else:
            base_lbl = "Chứng minh vuông góc bằng hai đường cắt nhau"
    elif "op.project_point_to_plane" in ops and "op.project_point_to_line" in ops:
        base_lbl = "Hình chiếu qua mặt phẳng phụ & chứng nhận vuông góc"
    elif "op.project_line_to_plane" in ops:
        base_lbl = "Hình chiếu vuông góc đường thẳng lên mặt phẳng"
    elif "op.project_point_to_line" in ops:
        base_lbl = "Hạ đường vuông góc trực tiếp xuống đường"
    elif "op.project_point_to_plane" in ops:
        nd = op_nodes["op.project_point_to_plane"][0]
        ctx_in = (nd.geometry_context or {}).get("inputs") or {}
        pt = sym(ctx_in.get("point") or "")
        pl = sym(ctx_in.get("plane") or "")
        base_lbl = f"Hạ hình chiếu từ {pt} xuống {pl}" if pt and pl else "Đường cao & hình chiếu vuông góc xuống mặt"
    elif "op.intersect_planes" in ops:
        base_lbl = "Xác định giao tuyến hai mặt phẳng"
    else:
        base_lbl = "Suy luận trực tiếp từ giả thiết"

    lbl = base_lbl
    if lbl in seen_labels:
        # Attempt semantic disambiguation via distinct derived/auxiliary object symbols before rank suffix
        derived_syms: list[str] = []
        for nd in reversed(proof_graph.nodes):
            if nd.node_type in ("GIVEN", "VERIFICATION", "GOAL"):
                continue
            for oid in nd.output_objects:
                obj = proof_graph.objects.get(oid)
                if obj is None or obj.object_kind in ("point3", "segment3"):
                    continue
                s_oid = sym(oid)
                if s_oid and s_oid not in lbl and s_oid not in derived_syms:
                    derived_syms.append(s_oid)
        for cand_sym in derived_syms:
            alt_lbl = f"{base_lbl} qua {cand_sym}"
            if alt_lbl not in seen_labels:
                lbl = alt_lbl
                break
        if lbl in seen_labels:
            lbl = f"{base_lbl} (phương án {rank})"
    seen_labels.add(lbl)
    return lbl


_BUNDLE_SCENE_CACHE: dict[tuple[str, str, str, str], tuple[dict[str, Any], dict[str, Any], float]] = {}


def _validate_and_cache_bundle_scene(
    frame: InitialGeometryFrame,
    plan: Any,
    *,
    metric_sig: str,
    eff_u: str | None,
    pt_sig: str,
) -> tuple[dict[str, Any], dict[str, Any], float]:
    """Deterministically compile, validate, and cache `(scene3d, val_rep, val_ms)` by proof/presentation hash."""
    import time

    ckey = (graph_sha256(plan.proof_graph), presentation_sha256(plan.presentation_graph), metric_sig, f"{frame.length_unit}:{eff_u}:{pt_sig}")
    cached = _BUNDLE_SCENE_CACHE.get(ckey)
    if isinstance(cached, tuple) and len(cached) == 3:
        return copy.deepcopy(cached[0]), copy.deepcopy(cached[1]), float(cached[2])
    sc = compile_proof_graph_to_scene3d(frame, plan.proof_graph, plan.presentation_graph)
    t_val0 = time.perf_counter()
    val_rep = validate_student_presentation_output(sc, frame, plan.proof_graph, strict=False)
    if not val_rep["valid"]:
        # Bounded 1-step safe prose/diagnostic recovery (never mutates exact geometry or answer values)
        fatal_codes = {"CONTINUITY_OR_MONOTONICITY_ERROR", "STUDENT_ANSWER_LEAK", "UNVERIFIED_WITNESS_GEOMETRY", "ORPHAN_POINTS_PRESENT"}
        if not any(iss.get("code") in fatal_codes for iss in val_rep["issues"]):
            for st in (sc.get("formation") or {}).get("steps") or ():
                lt = str(st.get("learner_text") or "").strip()
                sub = str(st.get("pedagogical_subtitle") or "").strip()
                if sub and sub == lt:
                    st.pop("pedagogical_subtitle", None)
            val_rep = validate_student_presentation_output(sc, frame, plan.proof_graph, strict=False)
    val_ms = round((time.perf_counter() - t_val0) * 1000.0, 3)
    if len(_BUNDLE_SCENE_CACHE) >= 256:
        _BUNDLE_SCENE_CACHE.pop(next(iter(_BUNDLE_SCENE_CACHE)))
    _BUNDLE_SCENE_CACHE[ckey] = (copy.deepcopy(sc), copy.deepcopy(val_rep), val_ms)
    return sc, val_rep, val_ms


def _canon_plane_equation(plane_val: Any) -> tuple[str, ...] | None:
    """Return sign- and scale-canonical `(nx, ny, nz, d)` rational tuple for `n·X + d = 0`."""
    pt = getattr(plane_val, "point", None)
    norm = getattr(plane_val, "normal", None)
    if pt is None or norm is None:
        return None
    try:
        from fractions import Fraction

        nx, ny, nz = Fraction(norm.x), Fraction(norm.y), Fraction(norm.z)
        px, py, pz = Fraction(pt.x), Fraction(pt.y), Fraction(pt.z)
    except Exception:
        return None
    d = -(nx * px + ny * py + nz * pz)
    lead = next((c for c in (nx, ny, nz) if c != 0), None)
    if lead is None:
        return None
    return tuple(str(c / lead) for c in (nx, ny, nz, d))


def _canonical_student_method_witness_key(
    plan: Any,
    scene3d: dict[str, Any],
    proof_graph: ConstructionProofGraph,
) -> tuple[Any, ...]:
    """Canonical geometric witness signature collapsing isomorphic H/K twins while preserving distinct methods."""
    goal_kinds = tuple(
        sorted(
            str((n.geometry_context or {}).get("goal_kind") or "")
            for n in proof_graph.nodes
            if n.node_type == "GOAL"
        )
    )
    sc_objs = list(scene3d.get("objects") or ())
    sc_by_id = {str(o.get("id") or ""): o for o in sc_objs if o.get("id")}
    derived_pts = tuple(
        sorted(
            {
                tuple(str(c) for c in (o.get("xyz") or ()))
                for o in sc_objs
                if o.get("type") == "point3" and o.get("origin") != "given" and o.get("xyz")
            }
        )
    )
    node_map = proof_graph.node_map()
    _AUX_PLANE_OPS = {
        "op.plane_through_line_parallel_line",
        "op.plane_through_point_parallel_two_lines",
        "op.plane_through_point_parallel_plane",
        "op.plane_through_point_perp_line",
        "op.polyhedron_plane_section",
        "op.curved_solid_plane_section",
    }
    aux_planes_set: set[tuple[str, ...]] = set()
    for pobj in proof_graph.objects.values():
        if pobj.object_kind != "plane3":
            continue
        sup = node_map.get(pobj.supporting_node_id or "")
        if sup is None or sup.producing_operation_id not in _AUX_PLANE_OPS:
            continue
        eq = _canon_plane_equation(pobj.exact_value)
        if eq is not None:
            aux_planes_set.add(eq)

    ops_in_pg = {
        n.producing_operation_id
        for n in proof_graph.nodes
        if n.producing_operation_id
    }
    strategy_tags: list[str] = []
    if "op.common_perpendicular_skew_lines" in ops_in_pg:
        strategy_tags.append("common_perp")
    if ops_in_pg & {"op.plane_through_line_parallel_line", "op.plane_through_point_parallel_two_lines"}:
        strategy_tags.append("skew_parallel_plane")
    if "op.deduce_parallel_line_plane_transfer" in ops_in_pg:
        strategy_tags.append("parallel_line_transfer")
    if "op.line_parallel_through_point" in ops_in_pg:
        strategy_tags.append("parallel_line_shift")
    if ops_in_pg & {"op.circumscribed_sphere_polyhedron", "op.circumscribed_sphere_cone"}:
        strategy_tags.append("circumscribed_sphere")
    if "op.inscribed_sphere_polyhedron" in ops_in_pg:
        strategy_tags.append("inscribed_sphere")
    if "op.polyhedron_plane_section" in ops_in_pg:
        strategy_tags.append("section_polyhedron")
    if "op.curved_solid_plane_section" in ops_in_pg:
        strategy_tags.append("section_curved")

    angle_witnesses: list[tuple[Any, ...]] = []
    for o in sc_objs:
        if o.get("type") != "quantity":
            continue
        ann = o.get("annotation") or {}
        gk = str(ann.get("goal_kind") or "")
        if not gk.startswith("angle_"):
            continue
        pt_coords: set[tuple[str, ...]] = set()
        for sid in (ann.get("subject_ids") or ()):
            so = sc_by_id.get(str(sid))
            if so is None:
                continue
            if so.get("type") == "point3" and so.get("xyz"):
                pt_coords.add(tuple(str(c) for c in so["xyz"]))
            elif so.get("type") == "segment3":
                eps = so.get("endpoint_ids") or ()
                for ep in eps:
                    eo = sc_by_id.get(str(ep))
                    if eo and eo.get("xyz"):
                        pt_coords.add(tuple(str(c) for c in eo["xyz"]))
        angle_witnesses.append((gk, tuple(sorted(pt_coords)), str(o.get("value") or "")))

    return (
        goal_kinds,
        derived_pts,
        tuple(sorted(aux_planes_set)),
        tuple(sorted(strategy_tags)),
        tuple(sorted(angle_witnesses)),
        str(getattr(plan, "answer", "") or ""),
    )


def compile_multiplan_scene3d_bundle(
    frame: InitialGeometryFrame,
    plans: tuple[Any, ...],
    *,
    deduplicate_isomorphic: bool = False,
) -> dict[str, Any]:
    """Build multi-plan Scene3D response payload ready for `Scene3DExplorer.tsx` consumption."""
    plan_payloads = []
    seen_method_labels: set[str] = set()
    base_plan = plans[0] if plans else None
    metric_sig = repr(frame.chart_metric_strs)
    eff_u, _ = resolve_effective_display_length_unit(frame)
    pt_sig = str(len(frame.problem_text or ""))
    val_summaries: list[dict[str, Any]] = []
    passing_indices: list[int] = []
    raw_entries: list[tuple[Any, dict[str, Any], dict[str, Any], float, str, str, int, int]] = []
    for idx, p in enumerate(plans):
        sc, val_rep, val_ms = _validate_and_cache_bundle_scene(
            frame, p, metric_sig=metric_sig, eff_u=eff_u, pt_sig=pt_sig
        )
        mlabel = _infer_plan_method_label(
            p.proof_graph, p.rank, seen_method_labels, reserved_points=tuple(frame.points),
            problem_text=str(getattr(frame, "problem_text", "") or ""),
        )
        alt_cls = "primary_verified_method" if idx == 0 else classify_alternative_plan_pair(base_plan, p)
        if idx >= 2 and alt_cls != "different_mathematical_method":
            if any(classify_alternative_plan_pair(prev, p) == "symmetric_construction_variant" for prev in plans[1:idx]):
                alt_cls = "symmetric_construction_variant"
        diag = sc.setdefault("diagnostics", {})
        diag["method_label"] = mlabel
        diag["alternative_method_classification"] = alt_cls
        diag["student_presentation_validation"] = val_rep
        diag["validator_overhead_ms"] = val_ms
        is_block_ok = bool(val_rep.get("blocking_valid", val_rep.get("valid", True)))
        val_summaries.append({
            "rank": p.rank,
            "valid": val_rep["valid"],
            "blocking_valid": is_block_ok,
            "overhead_ms": val_ms,
            "issue_count": val_rep["issue_count"],
        })
        if is_block_ok:
            passing_indices.append(idx)
        aux_count = len([o for o in p.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"])
        auth_steps = len((sc.get("formation") or {}).get("steps") or p.presentation_graph.steps)
        raw_entries.append((p, sc, val_rep, val_ms, mlabel, alt_cls, aux_count, auth_steps))

    # Runtime serving-path enforcement: filter out plans failing blocking_valid if a valid alternative exists;
    # if ALL candidate plans fail blocking_valid, mark multiplan_validation invalid so caller fails closed.
    if passing_indices and len(passing_indices) < len(raw_entries):
        selected_indices = passing_indices
    else:
        selected_indices = list(range(len(raw_entries)))

    invalid_filtered_count = len(raw_entries) - len(selected_indices)
    dedup_dropped = 0
    if deduplicate_isomorphic and len(selected_indices) > 1:
        seen_witness_keys: set[tuple[Any, ...]] = set()
        deduped_indices: list[int] = []
        for idx in selected_indices:
            p, sc, *_ = raw_entries[idx]
            wkey = _canonical_student_method_witness_key(p, sc, p.proof_graph)
            if wkey in seen_witness_keys:
                dedup_dropped += 1
                continue
            seen_witness_keys.add(wkey)
            deduped_indices.append(idx)
        selected_indices = deduped_indices

    reindexed = (invalid_filtered_count > 0) or (dedup_dropped > 0)
    kept_plans = tuple(raw_entries[i][0] for i in selected_indices)
    for out_pos, orig_idx in enumerate(selected_indices):
        p, sc, val_rep, _val_ms, mlabel, alt_cls, aux_count, auth_steps = raw_entries[orig_idx]
        plan_payloads.append(
            {
                "rank": out_pos + 1 if reindexed else p.rank,
                "label": f"Cách {out_pos + 1}" if reindexed else f"Cách {p.rank}",
                "method_label": mlabel,
                "alternative_method_classification": "primary_verified_method" if out_pos == 0 else alt_cls,
                "answer": p.answer,
                "answers": dict(getattr(p, "answers", {"q1": p.answer})),
                "auxiliary_count": aux_count,
                "step_count": auth_steps,
                "proof_graph_id": p.proof_graph.graph_id,
                "presentation_step_graph": p.presentation_graph.to_dict(),
                "scene3d": sc,
            }
        )
    validation = validate_multiplan_switching(
        frame,
        kept_plans,
        compiled_scenes=[p["scene3d"] for p in plan_payloads],
    )
    if not passing_indices and raw_entries:
        first_bad = next(
            (iss for _p, _sc, vr, *_r in raw_entries for iss in (vr.get("issues") or ()) if iss.get("severity") in ("CRITICAL", "MAJOR")),
            None,
        )
        msg = f"PRESENTATION_BLOCKING_VALIDATION_FAILED: {first_bad.get('code') if first_bad else 'BLOCKING_INVALID'} - {first_bad.get('detail') if first_bad else 'No candidate plan passed blocking validation.'}"
        validation["valid"] = False
        validation.setdefault("issues", []).append(msg)
        validation["issue_count"] = len(validation["issues"])
    return {
        "active_plan_index": 0,
        "plans_count": len(plan_payloads),
        "raw_plans_count": len(raw_entries),
        "deduplicated_isomorphic_count": dedup_dropped,
        "filtered_invalid_plan_count": invalid_filtered_count,
        "plans": plan_payloads,
        "multiplan_validation": validation,
        "student_presentation_validation_summary": val_summaries,
    }


def compile_single_verified_plan_payload(
    frame: InitialGeometryFrame,
    plan: Any,
    *,
    plan_index: int = 1,
) -> dict[str, Any]:
    """Compile and verify a standalone verified plan payload for internal first-plan readiness (Option D)."""
    pres_check = validate_presentation_step_graph(plan.proof_graph, plan.presentation_graph)
    metric_sig = repr(frame.chart_metric_strs)
    eff_u, _ = resolve_effective_display_length_unit(frame)
    pt_sig = str(len(frame.problem_text or ""))
    sc, val_rep, val_ms = _validate_and_cache_bundle_scene(
        frame, plan, metric_sig=metric_sig, eff_u=eff_u, pt_sig=pt_sig
    )
    mlabel = _infer_plan_method_label(
        plan.proof_graph, plan.rank, set(), reserved_points=tuple(frame.points),
        problem_text=str(getattr(frame, "problem_text", "") or ""),
    )
    alt_cls = "primary_verified_method" if plan_index == 1 else "alternative_construction_chain"
    diag = sc.setdefault("diagnostics", {})
    diag["method_label"] = mlabel
    diag["alternative_method_classification"] = alt_cls
    diag["student_presentation_validation"] = val_rep
    diag["validator_overhead_ms"] = val_ms
    rep = verify_full_proof_and_scene(plan.proof_graph, frame.chart_metric, scene3d=sc, strict_node_replay=True)
    aux_count = len([o for o in plan.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"])
    auth_steps = len((sc.get("formation") or {}).get("steps") or plan.presentation_graph.steps)
    plan_payload = {
        "rank": plan.rank,
        "label": f"Cách {plan.rank}",
        "method_label": mlabel,
        "alternative_method_classification": alt_cls,
        "answer": plan.answer,
        "answers": dict(getattr(plan, "answers", {"q1": plan.answer})),
        "auxiliary_count": aux_count,
        "step_count": auth_steps,
        "proof_graph_id": plan.proof_graph.graph_id,
        "presentation_step_graph": plan.presentation_graph.to_dict(),
        "scene3d": sc,
    }
    return {
        "event": "FIRST_VERIFIED_PLAN_READY" if plan_index == 1 else "ADDITIONAL_VERIFIED_PLAN",
        "contract_ready": bool(pres_check["valid"] and rep.passed),
        "plan": plan_payload,
        "verification": {
            "presentation_valid": bool(pres_check["valid"]),
            "presentation_issues": list(pres_check["issues"]),
            "proof_and_scene_passed": bool(rep.passed),
            "failure_code": rep.failure_code,
        },
    }


_PROHIBITED_STUDENT_ANSWER_KEYS = frozenset({
    "answer",
    "answers",
    "answer_exact",
    "unique_answer",
    "exact_answer",
    "final_answer",
    "goal_answers",
})


def _extract_answer_leak_tokens(target_answers: dict[str, Any] | tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """Collect raw non-empty answer strings; equivalent & contextual forms are derived separately."""
    vals: list[str] = []
    if isinstance(target_answers, dict):
        vals.extend(str(v) for v in target_answers.values() if v is not None)
    else:
        vals.extend(str(v) for v in target_answers if v is not None)
    return tuple(dict.fromkeys(v.strip() for v in vals if isinstance(v, str) and v.strip()))


def _expand_equivalent_answer_forms(raw_tok: str) -> tuple[str, ...]:
    """Generate target-aware equivalent exact representations (fractions, decimals, radicals, pi, degrees)."""
    from fractions import Fraction

    s = raw_tok.strip()
    if not s:
        return ()
    forms: list[str] = [s]
    # Pi variants
    if "π" in s:
        forms.append(s.replace("π", "*pi"))
        forms.append(s.replace("π", " pi"))
        forms.append(s.replace("π", "pi"))
    # Degree variants
    if s.endswith("°"):
        core = s[:-1].strip()
        if core:
            forms.append(f"{core} độ")
    # Radical notation variants: sqrt(k) <-> √k, a/√b <-> a√b/b (with optional symbolic scale `a`)
    m_rad_frac = re.fullmatch(r"([0-9]*a?)/√([0-9]+)", s)
    if m_rad_frac:
        coeff = m_rad_frac.group(1) or ""
        rad = m_rad_frac.group(2)
        prefix = "" if coeff in ("", "1") else coeff
        forms.append(f"{prefix}√{rad}/{rad}")
        if prefix.endswith("a") and len(prefix) > 1:
            forms.append(f"{prefix[:-1]}√{rad}a/{rad}")
        elif prefix == "a":
            forms.append(f"√{rad}a/{rad}")
        forms.append(f"sqrt({rad})" if not prefix else f"{prefix}/sqrt({rad})")
    m_rat = re.fullmatch(r"(-?[0-9]+)/([0-9]+)", s)
    if m_rat:
        try:
            fr = Fraction(int(m_rat.group(1)), int(m_rat.group(2)))
            forms.append(str(fr))
            # Exact terminating decimal only when denominator has only 2/5 factors
            d = fr.denominator
            tmp = d
            while tmp % 2 == 0:
                tmp //= 2
            while tmp % 5 == 0:
                tmp //= 5
            if tmp == 1 and fr.denominator != 1:
                dec = f"{float(fr):g}"
                forms.append(dec)
        except Exception:
            pass
    else:
        m_sym_rat = re.fullmatch(r"(-?[0-9]*)a/([0-9]+)", s)
        if m_sym_rat:
            try:
                num_i = int(m_sym_rat.group(1) or "1")
                den_i = int(m_sym_rat.group(2))
                fr = Fraction(num_i, den_i)
                if fr.denominator == 1:
                    forms.append("a" if fr.numerator == 1 else f"{fr.numerator}a")
                else:
                    coeff_str = "" if fr.numerator == 1 else ("-" if fr.numerator == -1 else str(fr.numerator))
                    forms.append(f"{coeff_str}a/{fr.denominator}")
                    tmp = fr.denominator
                    while tmp % 2 == 0:
                        tmp //= 2
                    while tmp % 5 == 0:
                        tmp //= 5
                    if tmp == 1:
                        forms.append(f"{float(fr):g}a")
            except Exception:
                pass
    if "√" in s:
        forms.append(re.sub(r"√([0-9]+)", r"sqrt(\1)", s))
    # Algebraic commutation & grouping variants: c*a^p*√k/d <-> c*√k*a^p/d <-> (c*a^p*√k)/d <-> (c*√k/d)a^p
    m_alg_a_rad = re.fullmatch(r"([0-9]*)a(²|³)?√([0-9]+)(?:/([0-9]+))?", s)
    if m_alg_a_rad:
        c_p, pw, rad_k, den_k = m_alg_a_rad.group(1) or "", m_alg_a_rad.group(2) or "", m_alg_a_rad.group(3), m_alg_a_rad.group(4)
        div_s = f"/{den_k}" if den_k else ""
        forms.append(f"{c_p}√{rad_k}a{pw}{div_s}")
        if den_k:
            forms.append(f"({c_p}a{pw}√{rad_k})/{den_k}")
            forms.append(f"({c_p}√{rad_k}/{den_k})a{pw}")
    m_alg_rad_a = re.fullmatch(r"([0-9]*)√([0-9]+)a(²|³)?(?:/([0-9]+))?", s)
    if m_alg_rad_a:
        c_p, rad_k, pw, den_k = m_alg_rad_a.group(1) or "", m_alg_rad_a.group(2), m_alg_rad_a.group(3) or "", m_alg_rad_a.group(4)
        div_s = f"/{den_k}" if den_k else ""
        forms.append(f"{c_p}a{pw}√{rad_k}{div_s}")
        if den_k:
            forms.append(f"({c_p}a{pw}√{rad_k})/{den_k}")
            forms.append(f"({c_p}√{rad_k}/{den_k})a{pw}")
    m_alg_pi = re.fullmatch(r"([0-9]*)πa(²|³)?(?:/([0-9]+))?", s)
    if m_alg_pi:
        c_p, pw, den_k = m_alg_pi.group(1) or "", m_alg_pi.group(2) or "", m_alg_pi.group(3)
        div_s = f"/{den_k}" if den_k else ""
        forms.append(f"{c_p}a{pw}π{div_s}")
        if den_k:
            num_pi = c_p or "1"
            forms.append(f"({num_pi}/{den_k})πa{pw}")
    return tuple(dict.fromkeys(f for f in forms if f))


_PREMISE_ROLE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("base_edge", re.compile(r"\bcạnh\s+đáy\b", re.IGNORECASE | re.UNICODE)),
    ("lateral_edge", re.compile(r"\bcạnh\s+bên\b", re.IGNORECASE | re.UNICODE)),
    ("edge", re.compile(r"\bcạnh\b", re.IGNORECASE | re.UNICODE)),
    ("base", re.compile(r"\b(?:mặt\s+)?đáy\b", re.IGNORECASE | re.UNICODE)),
    ("radius", re.compile(r"\bbán\s+kính(?:\s+(?:đáy|mặt\s+cầu|đường\s+tròn))?\b", re.IGNORECASE | re.UNICODE)),
    ("diameter", re.compile(r"\bđường\s+kính\b", re.IGNORECASE | re.UNICODE)),
    ("height", re.compile(r"\b(?:chiều\s+cao|độ\s+cao|đường\s+cao)\b", re.IGNORECASE | re.UNICODE)),
    ("slant", re.compile(r"\bđường\s+sinh\b", re.IGNORECASE | re.UNICODE)),
    ("distance", re.compile(r"\bkhoảng\s+cách\b", re.IGNORECASE | re.UNICODE)),
    ("angle", re.compile(r"\b(?:góc|nhị\s+diện)\b", re.IGNORECASE | re.UNICODE)),
    ("area", re.compile(r"\bdiện\s+tích\b", re.IGNORECASE | re.UNICODE)),
    ("volume", re.compile(r"\bthể\s+tích\b", re.IGNORECASE | re.UNICODE)),
    ("ratio", re.compile(r"\b(?:tỉ\s*số|tỷ\s*số)\b", re.IGNORECASE | re.UNICODE)),
)

_REGULAR_BASE_SHAPE_RE = re.compile(
    r"\b(?:hình\s+vuông|tam\s+giác\s+đều|hình\s+lập\s+phương|tứ\s+diện\s+đều|lăng\s+trụ\s+đều|chóp\s+tứ\s+giác\s+đều|chóp\s+tam\s+giác\s+đều)\b",
    re.IGNORECASE | re.UNICODE,
)

_CONCLUSION_OR_GOAL_PHRASE_RE = re.compile(
    r"(?:kết\s+quả|đáp\s+(?:số|án)|cần\s+tìm|tính\s+được|suy\s+ra|thu\s+được|mục\s+tiêu|đạt\s+giá\s*trị)",
    re.IGNORECASE | re.UNICODE,
)

_GOAL_OBJECT_MARKER_RE = re.compile(
    r"(?:^kq_|goal|final_result|cần\s+tìm|kết\s+quả|mục\s+tiêu)",
    re.IGNORECASE | re.UNICODE,
)

_ANS_CONTEXT_PREFIX_RE = (
    r"(?:=|≈|bằng|là|đáp\s*số\s*[:=]?\s*|đáp\s*án\s*[:=]?\s*|kết\s*quả\s*[:=]?\s*"
    r"|giá\s*trị\s*[:=]?\s*|thu\s*được\s*|tính\s*được\s*|đạt(?:\s+giá\s*trị)?\s*"
    r"|có\s+độ\s+dài\s*(?:là|bằng)?\s*|độ\s+dài\s*(?:là|bằng|:)?\s*"
    r"|khoảng\s+cách\s*(?:là|bằng|:)?\s*|bán\s+kính\s*(?:là|bằng|:)?\s*"
    r"|đường\s+kính\s*(?:là|bằng|:)?\s*|chiều\s+cao\s*(?:là|bằng|:)?\s*"
    r"|đường\s+sinh\s*(?:là|bằng|:)?\s*|diện\s+tích\s*(?:là|bằng|:)?\s*"
    r"|thể\s+tích\s*(?:là|bằng|:)?\s*|cạnh\s*(?:đáy|bên)?\s*(?:là|bằng|:)\s*"
    r"|t[ỉỷ]\s*số\s*(?:là|bằng|:)?\s*|:)"
)


def _canon_math_token(tok: str) -> str:
    return re.sub(r"\s+", "", tok.strip())


def _split_semantic_clauses(text: str) -> tuple[str, ...]:
    """Split prose into clause fragments without splitting inside parenthesized math expressions."""
    if not isinstance(text, str) or not text.strip():
        return ()
    chunks: list[str] = []
    buf: list[str] = []
    depth = 0
    for i, ch in enumerate(text):
        if ch in "([{":
            depth += 1
            buf.append(ch)
        elif ch in ")]}":
            depth = max(0, depth - 1)
            buf.append(ch)
        elif depth == 0 and ch in ";\n":
            seg = "".join(buf).strip()
            if seg:
                chunks.append(seg)
            buf.clear()
        elif depth == 0 and ch == ".":
            next_is_boundary = (i + 1 >= len(text)) or text[i + 1].isspace()
            if next_is_boundary:
                seg = "".join(buf).strip()
                if seg:
                    chunks.append(seg)
                buf.clear()
            else:
                buf.append(ch)
        elif depth == 0 and ch == ",":
            prev_is_d = i > 0 and text[i - 1].isdigit()
            next_is_d = i + 1 < len(text) and text[i + 1].isdigit()
            if prev_is_d and next_is_d:
                buf.append(ch)
            else:
                seg = "".join(buf).strip()
                if seg:
                    chunks.append(seg)
                buf.clear()
        else:
            buf.append(ch)
    tail = "".join(buf).strip()
    if tail:
        chunks.append(tail)

    discourse_split_re = re.compile(
        r"\b(?:suy\s+ra|do\s+đó|từ\s+đó|vì\s+vậy|nên|tính\s+được|suy\s+được)\b",
        re.IGNORECASE | re.UNICODE,
    )
    out: list[str] = []
    for ch_s in chunks:
        parts = discourse_split_re.split(ch_s)
        # Keep the connective attached to the following half when present so derived intent stays visible
        matches = list(discourse_split_re.finditer(ch_s))
        if not matches:
            if ch_s.strip():
                out.append(ch_s.strip())
            continue
        cursor = 0
        for idx, m in enumerate(matches):
            before = ch_s[cursor : m.start()].strip()
            if before:
                out.append(before)
            cursor = m.start()
            if idx + 1 == len(matches):
                rem = ch_s[cursor:].strip()
                if rem:
                    out.append(rem)
        if not out:
            out.append(ch_s.strip())
    return tuple(out)


def _extract_clause_subjects_and_roles(clause: str) -> tuple[frozenset[str], frozenset[str], frozenset[str]]:
    """Extract normalized math entity symbols, geometric noun roles, and implied shape edges from one clause."""
    roles: set[str] = set()
    for role_name, pat in _PREMISE_ROLE_PATTERNS:
        if pat.search(clause):
            roles.add(role_name)
    # Hierarchical compatibility: base_edge / lateral_edge / radius are specific kinds of edge / distance measurement
    if "base_edge" in roles or "lateral_edge" in roles:
        roles.add("edge")
    if "base_edge" in roles:
        roles.add("base")

    symbols: set[str] = set()
    # Plane / function expressions: (ABCD), d(S,(ABCD)), ∠(SA,(ABCD))
    for m in re.finditer(r"d\(\s*[^()]+(?:\([^()]+\))?[^()]*\)", clause):
        symbols.add(_canon_math_token(m.group(0)).lower())
        roles.add("distance")
    for m in re.finditer(r"\([A-Zαβγ][A-Za-z0-9'₀-₉()]*\)", clause):
        symbols.add(_canon_math_token(m.group(0)).lower())
    # Multi-character uppercase segment/polygon tokens (e.g. SA, AB, SH, ABCD, A'B')
    for m in re.finditer(r"(?<![0-9A-Za-zÀ-ỹ])[A-Z][A-Z0-9']{1,6}(?![0-9A-Za-zÀ-ỹ])", clause):
        tok_s = m.group(0)
        symbols.add(tok_s.lower())
    # Single-letter explicit mathematical variable bindings (R =, h =, r =, l =, d =, V =, S =)
    for m in re.finditer(r"(?<![A-Za-zÀ-ỹ0-9_])([RrhlVdS])(?:\s*(?:=|:)|\s+(?:là|bằng)\b)", clause):
        symbols.add(m.group(1).lower())
    for m in re.finditer(r"\b(?:bán\s+kính|đường\s+cao|chiều\s+cao|đường\s+sinh|khoảng\s+cách|thể\s+tích|diện\s+tích)\s+([RrhlVdS])\b", clause, re.IGNORECASE | re.UNICODE):
        symbols.add(m.group(1).lower())

    implied_edges: set[str] = set()
    if _REGULAR_BASE_SHAPE_RE.search(clause) and ("edge" in roles or "base_edge" in roles):
        for poly_m in re.finditer(r"(?<![A-Za-zÀ-ỹ])([A-Z]'?(?:\.[A-Z][A-Z0-9']{2,}|[A-Z][A-Z0-9']{2,4}))(?![A-Za-zÀ-ỹ])", clause):
            poly = poly_m.group(1).split(".")[-1]
            if 3 <= len(poly) <= 6:
                verts = re.findall(r"[A-Z]'?", poly)
                for i in range(len(verts)):
                    u, v = verts[i], verts[(i + 1) % len(verts)]
                    implied_edges.add((u + v).lower())
                    implied_edges.add((v + u).lower())

    return frozenset(symbols), frozenset(roles), frozenset(implied_edges)


def _math_token_pattern(tok: str) -> re.Pattern[str]:
    return re.compile(
        rf"(?<![0-9A-Za-zÀ-ỹ_./√²³π]){re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π°])"
    )


def _extract_verified_source_premises(given_texts: tuple[str, ...]) -> tuple[dict[str, Any], ...]:
    """Parse explicit named/role-tagged source measurements and verified boundary tokens from problem text."""
    premises: list[dict[str, Any]] = []
    # Match numeric/symbolic measurement literals in problem statement (e.g. 6a, 2√3/3, 60°, 4π, 0.5, 6)
    val_re = re.compile(
        r"(?<![0-9A-Za-zÀ-ỹ_./√²³π])"
        r"(?:\d+(?:[.,]\d+)?(?:√\d+)?(?:[π°]?)(?:a(?:²|³|\^\d+)?)?(?:/(?:√\d+|\d+))?"
        r"|a(?:²|³|\^\d+)?(?:√\d+)?(?:/(?:√\d+|\d+))?"
        r"|√\d+(?:a(?:²|³)?)?(?:/\d+)?)"
        r"(?![0-9A-Za-zÀ-ỹ_/√²³π°])"
    )
    for gtext in given_texts or ():
        if not isinstance(gtext, str) or not gtext.strip():
            continue
        clauses = _split_semantic_clauses(gtext)
        # Inherit immediate geometric base/shape context (e.g. "hình chóp S.ABCD có đáy là hình vuông cạnh 6a")
        for cl_idx, clause in enumerate(clauses):
            syms, roles, implied_edges = _extract_clause_subjects_and_roles(clause)
            expanded_syms = set(syms) | set(implied_edges)
            if not expanded_syms and cl_idx > 0:
                prev_syms, prev_roles, prev_edges = _extract_clause_subjects_and_roles(clauses[cl_idx - 1])
                if "edge" in roles and ("base" in prev_roles or prev_edges):
                    expanded_syms.update(prev_edges)
                    if "base" in prev_roles:
                        roles = frozenset(set(roles) | {"base"})
            # Further split compound "và" inside a clause into assignment segments while keeping sentence shape context
            sub_parts = re.split(r"\bvà\b", clause, flags=re.IGNORECASE | re.UNICODE)
            for sp in sub_parts:
                sp_syms, sp_roles, _ = _extract_clause_subjects_and_roles(sp)
                eff_syms = sp_syms or expanded_syms
                eff_roles = sp_roles or roles
                if "edge" in roles and sp_roles == frozenset({"edge"}) and implied_edges:
                    eff_syms = frozenset(set(eff_syms) | set(implied_edges))
                for m in val_re.finditer(sp):
                    raw_val = m.group(0).strip()
                    canon_set = frozenset(_canon_math_token(v) for v in _expand_equivalent_answer_forms(raw_val))
                    premises.append(
                        {
                            "raw_val": raw_val,
                            "canonical_forms": canon_set,
                            "symbols": frozenset(eff_syms),
                            "roles": frozenset(eff_roles),
                            "clause": sp.strip(),
                        }
                    )
    return tuple(premises)


_METRIC_ROLES = frozenset({
    "distance",
    "height",
    "radius",
    "diameter",
    "slant",
    "area",
    "volume",
    "angle",
    "ratio",
})
_BOUND_EDGE_ROLES = _METRIC_ROLES | {"base_edge", "lateral_edge"}


def _matches_bound_edge(symbols: set[str], roles: frozenset[str], premise: dict[str, Any]) -> bool:
    specific_roles = roles & _BOUND_EDGE_ROLES
    return bool(symbols) and symbols == premise["symbols"] and specific_roles <= premise["roles"]


def _isolate_local_value_slice(clause: str, tok: str) -> str:
    """Narrow compound parenthetical notes or `và` conjunction chains to the local measurement binding of `tok`."""
    tok_pat = _math_token_pattern(tok)
    m_tok = tok_pat.search(clause)
    if not m_tok:
        return clause
    pos = m_tok.start()
    candidate = clause
    # Find enclosing top-level parentheses if not part of math function `d(...)` or plane `(ABCD)`
    depth = 0
    open_idx = -1
    for i in range(pos):
        if clause[i] == "(":
            if depth == 0:
                open_idx = i
            depth += 1
        elif clause[i] == ")":
            depth = max(0, depth - 1)
    if depth > 0 and open_idx >= 0:
        prefix_ch = clause[open_idx - 1] if open_idx > 0 else " "
        if prefix_ch.isspace():
            close_idx = clause.find(")", pos)
            inner = clause[open_idx + 1 : close_idx] if close_idx > pos else clause[open_idx + 1 :]
            if tok_pat.search(inner):
                for ip in (p.strip() for p in re.split(r"[,;]+", inner) if p.strip()):
                    if tok_pat.search(ip):
                        candidate = ip
                        break
    # Narrow compound `"OA = 3 và OB = 3"` conjunctions to the local `và`-segment holding `tok`
    conj_parts = [p.strip() for p in re.split(r"\bvà\b", candidate, flags=re.IGNORECASE | re.UNICODE) if p.strip()]
    if len(conj_parts) > 1:
        for cp in conj_parts:
            if tok_pat.search(cp):
                return cp
    return candidate


def _is_verified_given_clause(
    clause: str,
    tok: str,
    source_premises: tuple[dict[str, Any], ...],
    *,
    is_final_or_goal_step: bool = False,
    strict_value_surface: bool = False,
) -> bool:
    """Return True iff the occurrence of `tok` in `clause` is a bona fide restatement of a verified given premise."""
    if strict_value_surface or is_final_or_goal_step:
        return False
    local_clause = _isolate_local_value_slice(clause, tok)
    if _CONCLUSION_OR_GOAL_PHRASE_RE.search(local_clause) or _CONCLUSION_OR_GOAL_PHRASE_RE.search(clause):
        return False
    tok_canon = _canon_math_token(tok)
    matching_premises = [
        pr for pr in source_premises if tok_canon in (pr.get("canonical_forms") or ())
    ]
    if not matching_premises:
        return False

    cl_syms, cl_roles, _ = _extract_clause_subjects_and_roles(local_clause)
    # Only enforce metric/role strictness against local measurement phrase when `và` wasn't holding context earlier
    loc_metric_roles = cl_roles & _METRIC_ROLES
    measurement_syms = {s for s in cl_syms if not (len(s) >= 3 and s.isalpha() and "'" not in s)}
    for pr in matching_premises:
        pr_syms: frozenset[str] = pr.get("symbols") or frozenset()
        pr_roles: frozenset[str] = pr.get("roles") or frozenset()
        if pr.get("bound_edge"):
            if _matches_bound_edge(measurement_syms, cl_roles, pr):
                return True
            continue
        # Reject if clause introduces an explicit measurement symbol (e.g. `SH`, `d(...)`, `h`, `V`) absent from this premise
        if cl_syms:
            unresolved_syms = {
                s for s in cl_syms
                if s not in pr_syms and not (len(s) >= 3 and s.isalpha() and "'" not in s)
            }
            if unresolved_syms:
                continue
        exact_sym_match = bool(measurement_syms & pr_syms)
        if exact_sym_match:
            if loc_metric_roles and (pr_roles & _METRIC_ROLES) and not (loc_metric_roles & pr_roles):
                continue
            return True
        if cl_roles:
            if not (cl_roles & pr_roles):
                continue
        elif not cl_syms and not pr_roles:
            continue
        return True
    return False


def _build_answer_leak_scanner(
    target_answers: dict[str, Any] | tuple[str, ...] | list[str],
    given_texts: tuple[str, ...],
    *,
    bound_edges: tuple[tuple[str, str, str], ...] = (),
) -> dict[str, Any]:
    """Compile provenance-aware target answer variants and clause/object leak predicates."""
    raw_answers = _extract_answer_leak_tokens(target_answers)
    variants: list[tuple[str, bool]] = []
    seen_v: set[str] = set()
    for raw in raw_answers:
        for var in _expand_equivalent_answer_forms(raw):
            if var not in seen_v:
                seen_v.add(var)
                is_single_digit = len(var) <= 1 and var.isdigit()
                variants.append((var, is_single_digit))

    source_premises = _extract_verified_source_premises(given_texts) + tuple(
        {
            "canonical_forms": frozenset(_canon_math_token(v) for v in _expand_equivalent_answer_forms(value)),
            "symbols": frozenset({edge.lower()}),
            "roles": frozenset({role, "edge"}),
            "bound_edge": True,
        }
        for edge, role, value in bound_edges
    )
    solution_leak_re = re.compile(
        r"(?:kết\s+luận\s+giá\s+trị\s*:|đáp\s+(?:số|án)\s*(?::|=|là|bằng)"
        r"|giá\s+trị\s+đại\s+lượng\s+mục\s+tiêu\s*:|vậy\s+giá\s+trị\s+cần\s+tìm\s+là"
        r"|ta\s+tính\s+được\s+đáp\s+án|kết\s+quả\s*(?::|=|là|bằng)"
        r"|kết\s+quả\s+tính\s+được|giá\s+trị\s+tìm\s+được)",
        re.IGNORECASE | re.UNICODE,
    )

    def scan_text(
        surface: str,
        text: Any,
        *,
        strict_value_surface: bool = False,
        is_final_or_goal_step: bool = False,
        out_issues: list[str],
    ) -> None:
        if not isinstance(text, str) or not text:
            return
        if solution_leak_re.search(text):
            out_issues.append(f"{surface} discloses solution phrasing: {text!r}")
        clauses = _split_semantic_clauses(text) or (text,)
        for tok, is_single_digit in variants:
            tok_pat = _math_token_pattern(tok)
            ctx_pat = re.compile(
                rf"{_ANS_CONTEXT_PREFIX_RE}\s*{re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π°])",
                re.IGNORECASE | re.UNICODE,
            )
            for clause in clauses:
                if strict_value_surface:
                    hit = bool(tok_pat.search(clause))
                elif is_single_digit:
                    hit = bool(ctx_pat.search(clause))
                else:
                    hit = bool(tok_pat.search(clause))
                if not hit:
                    continue
                if _is_verified_given_clause(
                    clause,
                    tok,
                    source_premises,
                    is_final_or_goal_step=is_final_or_goal_step,
                    strict_value_surface=strict_value_surface,
                ):
                    continue
                out_issues.append(f"{surface} leaks target answer {tok!r}: {clause!r}")
                break

    def check_quantity_object_value(
        obj: dict[str, Any],
        *,
        final_obj_ids: set[str],
        has_given_texts: bool,
        out_issues: list[str],
    ) -> None:
        if obj.get("type") != "quantity":
            return
        oid = str(obj.get("id") or "")
        val = obj.get("value")
        is_given_origin = obj.get("origin") == "given"
        if not is_given_origin:
            if oid not in final_obj_ids:
                scan_text(
                    f"scene3d.derived_quantity[{oid}].value",
                    val,
                    strict_value_surface=True,
                    is_final_or_goal_step=True,
                    out_issues=out_issues,
                )
            return
        # Spoofed `origin="given"` check: a goal/derived quantity object must never masquerade as a given
        if not isinstance(val, str) or not val.strip():
            return
        obj_desc = " ".join(
            str(obj.get(k) or "") for k in ("label", "display_label", "role", "annotation", "explanation") if obj.get(k)
        )
        is_goal_marked = bool(
            oid in final_obj_ids
            or _GOAL_OBJECT_MARKER_RE.search(oid)
            or _GOAL_OBJECT_MARKER_RE.search(obj_desc)
            or str(obj.get("semantic_kind") or "").upper() in ("FINAL_RESULT", "GOAL")
        )
        matched_toks = [tok for tok, _ in variants if _math_token_pattern(tok).search(val)]
        if not matched_toks:
            return
        if is_goal_marked:
            out_issues.append(f"scene3d.spoofed_given_quantity[{oid}].value leaks goal value {val!r}")
            return
        if has_given_texts:
            obj_syms, obj_roles, _ = _extract_clause_subjects_and_roles(f"{oid} {obj_desc} = {val}")
            verified_any = False
            for tok in matched_toks:
                tok_canon = _canon_math_token(tok)
                for pr in source_premises:
                    if tok_canon not in (pr.get("canonical_forms") or ()):
                        continue
                    pr_syms = pr.get("symbols") or frozenset()
                    pr_roles = pr.get("roles") or frozenset()
                    measurement_syms = {s for s in obj_syms if not (len(s) >= 3 and s.isalpha() and "'" not in s)}
                    if pr.get("bound_edge"):
                        if _matches_bound_edge(measurement_syms, obj_roles, pr):
                            verified_any = True
                            break
                        continue
                    unresolved = measurement_syms - pr_syms
                    if unresolved:
                        continue
                    if obj_roles and not (obj_roles & pr_roles):
                        continue
                    verified_any = True
                    break
                if verified_any:
                    break
            if not verified_any:
                out_issues.append(
                    f"scene3d.spoofed_given_quantity[{oid}].value ({val!r}) is not grounded in given source premises"
                )

    return {
        "variants": [v for v, _ in variants],
        "source_premises": source_premises,
        "scan_text": scan_text,
        "check_quantity_object_value": check_quantity_object_value,
    }


def validate_student_facing_no_answer_leakage(
    proof_graph: ConstructionProofGraph,
    pres_graph: PresentationStepGraph,
    scene3d: dict[str, Any],
    *,
    target_answers: dict[str, Any] | tuple[str, ...] | list[str] = (),
    method_label: str | None = None,
    given_texts: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Audit student-facing construction artifacts for final-answer or full-solution disclosure (Phase D3-D5 / SPCSC H).

    Provenance-aware defense:
    - Expands equivalent exact representations (radicals, decimals, pi, degrees).
    - Parses verified source premises `(symbols, roles, values)` from `given_texts` instead of blind substring
      exemption (`tok in given_blob`) or blanket `INIT`/`STEP[0]`/`origin="given"` exemptions.
    - Audits PresentationStep.learner_text, scene3d.events, scene3d.formation.steps (including step_summary),
      scene3d.objects metadata (and spoofed `origin="given"` quantities), and method_label.
    """
    issues: list[str] = []
    has_given_texts = any(isinstance(t, str) and t.strip() for t in (given_texts or ()))
    scanner = _build_answer_leak_scanner(target_answers, given_texts)
    scan_text = scanner["scan_text"]
    check_qty = scanner["check_quantity_object_value"]

    final_obj_ids = {
        str(ev.get("object"))
        for ev in (scene3d.get("events") or ())
        if ev.get("semantic_kind") == "FINAL_RESULT" and ev.get("object")
    } | {
        str(rid)
        for fst in ((scene3d.get("formation") or {}).get("steps") or ())
        for rid in (fst.get("readout_ids") or ())
        if rid
    }

    goal_step_indices = {
        int(ev.get("step_index"))
        for ev in (scene3d.get("events") or ())
        if ev.get("semantic_kind") == "FINAL_RESULT" and ev.get("step_index") is not None
    }
    for st in pres_graph.steps:
        is_goal_st = (st.step_index in goal_step_indices) or (getattr(st, "action_type", None) == "MEASURE_GOAL")
        scan_text(
            f"presentation_step:{st.step_id}.learner_text",
            st.learner_text,
            is_final_or_goal_step=is_goal_st,
            out_issues=issues,
        )

    def _scan_nested_overlay_strings(prefix: str, node: Any, *, is_goal_ctx: bool, out_list: list[str]) -> None:
        if isinstance(node, str):
            scan_text(prefix, node, is_final_or_goal_step=is_goal_ctx, out_issues=out_list)
        elif isinstance(node, list):
            for i_ov, item_ov in enumerate(node):
                _scan_nested_overlay_strings(f"{prefix}[{i_ov}]", item_ov, is_goal_ctx=is_goal_ctx, out_list=out_list)
        elif isinstance(node, dict):
            for k_ov, v_ov in node.items():
                _scan_nested_overlay_strings(f"{prefix}.{k_ov}", v_ov, is_goal_ctx=is_goal_ctx, out_list=out_list)

    for ev in scene3d.get("events") or ():
        sidx = ev.get("step_index")
        is_goal_ev = ev.get("semantic_kind") == "FINAL_RESULT"
        scan_text(f"scene3d.event[{sidx}].learner_text", ev.get("learner_text"), is_final_or_goal_step=is_goal_ev, out_issues=issues)
        scan_text(f"scene3d.event[{sidx}].explanation", ev.get("explanation"), is_final_or_goal_step=is_goal_ev, out_issues=issues)
        scan_text(f"scene3d.event[{sidx}].pedagogical_subtitle", ev.get("pedagogical_subtitle"), is_final_or_goal_step=is_goal_ev, out_issues=issues)
        scan_text(f"scene3d.event[{sidx}].justification_text", ev.get("justification_text"), is_final_or_goal_step=is_goal_ev, out_issues=issues)

    for fst in (scene3d.get("formation") or {}).get("steps") or ():
        sidx = fst.get("step_index")
        is_final_step = fst.get("semantic_kind") == "FINAL_RESULT" or any(
            str(cid) in final_obj_ids for cid in (fst.get("created_ids") or ())
        )
        scan_text(f"scene3d.formation.step[{sidx}].learner_text", fst.get("learner_text"), is_final_or_goal_step=is_final_step, out_issues=issues)
        scan_text(f"scene3d.formation.step[{sidx}].pedagogical_subtitle", fst.get("pedagogical_subtitle"), is_final_or_goal_step=is_final_step, out_issues=issues)
        scan_text(f"scene3d.formation.step[{sidx}].justification_text", fst.get("justification_text"), is_final_or_goal_step=is_final_step, out_issues=issues)
        s_contract = fst.get("semantic_contract")
        if isinstance(s_contract, dict):
            for sc_k in ("primary_action", "goal_link", "why_needed", "visual_focus"):
                sc_val = s_contract.get(sc_k)
                if isinstance(sc_val, str):
                    scan_text(f"scene3d.formation.step[{sidx}].semantic_contract.{sc_k}", sc_val, is_final_or_goal_step=is_final_step, out_issues=issues)
        if fst.get("overlays") is not None:
            _scan_nested_overlay_strings(f"scene3d.formation.step[{sidx}].overlays", fst.get("overlays"), is_goal_ctx=is_final_step, out_list=issues)
        ssum = fst.get("step_summary")
        if isinstance(ssum, dict):
            has_unstripped_final = is_final_step and any(
                str(obj.get("id") or "") in final_obj_ids and "value" in obj
                for obj in (scene3d.get("objects") or ())
            )
            for sk_k, sk_v in ssum.items():
                if sk_k == "result" and has_unstripped_final:
                    continue  # continuity-generated readout mirrors wire-compatibility `kq_goal.value` before student projection
                if isinstance(sk_v, str):
                    scan_text(
                        f"scene3d.formation.step[{sidx}].step_summary.{sk_k}",
                        sk_v,
                        is_final_or_goal_step=is_final_step,
                        out_issues=issues,
                    )
                elif isinstance(sk_v, list):
                    for li, lv in enumerate(sk_v):
                        if isinstance(lv, str):
                            scan_text(
                                f"scene3d.formation.step[{sidx}].step_summary.{sk_k}[{li}]",
                                lv,
                                is_final_or_goal_step=is_final_step,
                                out_issues=issues,
                            )

    if method_label:
        scan_text("method_label", method_label, is_final_or_goal_step=True, out_issues=issues)

    for obj in scene3d.get("objects") or ():
        oid = str(obj.get("id") or "")
        for field_name in ("label", "display_label", "role", "tooltip", "annotation", "explanation"):
            scan_text(f"scene3d.object[{oid}].{field_name}", obj.get(field_name), out_issues=issues)
        if obj.get("overlays") is not None:
            _scan_nested_overlay_strings(f"scene3d.object[{oid}].overlays", obj.get("overlays"), is_goal_ctx=False, out_list=issues)
        check_qty(obj, final_obj_ids=final_obj_ids, has_given_texts=has_given_texts, out_issues=issues)

    for top_ov_k in ("overlays", "annotations", "badges", "semantic_presentation_contract"):
        if scene3d.get(top_ov_k) is not None:
            _scan_nested_overlay_strings(f"scene3d.{top_ov_k}", scene3d.get(top_ov_k), is_goal_ctx=True, out_list=issues)

    classified_leak_issues = [
        {"code": "STUDENT_ANSWER_LEAK", "severity": "CRITICAL", "detail": msg}
        for msg in issues
    ]
    return {
        "schema_version": "student-facing-no-answer-audit/2",
        "valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "classified_issues": classified_leak_issues,
        "severity_counts": {"CRITICAL": len(issues), "MAJOR": 0, "MINOR": 0},
        "max_severity": "CRITICAL" if issues else "NONE",
        "checked_answer_tokens": scanner["variants"],
        "verified_source_premises_count": len(scanner["source_premises"]),
    }


def _strip_prohibited_student_fields_recursive(node: Any) -> Any:
    """Recursively strip prohibited answer keys and non-given quantity readouts without mutating geometry coords."""
    if isinstance(node, list):
        return [_strip_prohibited_student_fields_recursive(x) for x in node]
    if isinstance(node, dict):
        # Preserve `given` quantity objects intact (problem premises are allowed in student UI)
        is_given_qty = node.get("type") == "quantity" and node.get("origin") == "given"
        cleaned: dict[str, Any] = {}
        for k, v in node.items():
            if k in _PROHIBITED_STUDENT_ANSWER_KEYS:
                continue
            if node.get("type") == "quantity" and not is_given_qty and k in ("value", "exact", "display_value"):
                continue
            cleaned[k] = _strip_prohibited_student_fields_recursive(v)
        return cleaned
    return node


def project_student_facing_construction_bundle(bundle: dict[str, Any]) -> dict[str, Any]:
    """Return a strictly projected student-safe bundle (`student-construction-bundle/1`).

    Server-side answer parity is verified BEFORE projection and stored honestly in
    `multiplan_validation['answer_parity_verified']`; all prohibited answer keys and goal readouts
    are stripped recursively across every plan, Scene3D object/event, and nested structure.
    """
    out = copy.deepcopy(bundle)
    mv = out.get("multiplan_validation")
    if isinstance(mv, dict):
        bundles = mv.get("plan_bundles") or ()
        if "answer_parity_verified" in mv:
            parity_verified = bool(mv["answer_parity_verified"])
        else:
            parity_verified = bool(
                mv.get("valid")
                and not mv.get("issues")
                and mv.get("unique_answer") is not None
                and bundles
                and all(bool(b.get("l0_l4_passed", True)) for b in bundles)
            )
        mv["answer_parity_verified"] = parity_verified
        mv.pop("unique_answer", None)

    out = _strip_prohibited_student_fields_recursive(out)
    # Also sanitize `formation.steps[*].step_summary.result` on FINAL_RESULT / quantity-readout steps, where
    # `enrich_construction_continuity` copies `"Kết quả = <value>"` during internal L4 Scene3D compilation.
    for pl in out.get("plans") or ():
        sc = pl.get("scene3d")
        if not isinstance(sc, dict):
            continue
        non_given_qty_ids = {
            str(o.get("id") or "")
            for o in (sc.get("objects") or ())
            if o.get("type") == "quantity" and o.get("origin") != "given"
        }
        final_ev_objs = {
            str(ev.get("object") or "")
            for ev in (sc.get("events") or ())
            if ev.get("semantic_kind") == "FINAL_RESULT" and ev.get("object")
        }
        redacted_qids = non_given_qty_ids | final_ev_objs
        for fst in (sc.get("formation") or {}).get("steps") or ():
            is_final_or_qty = (
                fst.get("semantic_kind") == "FINAL_RESULT"
                or any(str(x) in redacted_qids for x in (fst.get("readout_ids") or ()))
                or any(str(x) in redacted_qids for x in (fst.get("created_ids") or ()))
            )
            ssum = fst.get("step_summary")
            if is_final_or_qty and isinstance(ssum, dict):
                safe_summary = str(fst.get("learner_text") or "").strip()
                ssum["result"] = safe_summary or "Hoàn tất các bước dựng hình để học sinh tự quan sát và suy luận đại lượng mục tiêu."
    out["student_projection_version"] = "student-construction-bundle/1"
    out["audience"] = "student"
    out["answer_disclosure_policy"] = "no_final_answer_or_worked_solution"
    return out


def validate_projected_student_bundle(
    projected_bundle: dict[str, Any],
    *,
    target_answers: dict[str, Any] | tuple[str, ...] | list[str] = (),
    given_texts: tuple[str, ...] = (),
    bound_edges: tuple[tuple[str, str, str], ...] = (),
) -> dict[str, Any]:
    """Validate an already-projected `student-construction-bundle/1` against contract & zero-leakage rules."""
    structural_issues: list[str] = []
    prohibited_keys_found: list[str] = []
    leakage_violations: list[str] = []

    if projected_bundle.get("student_projection_version") != "student-construction-bundle/1":
        structural_issues.append("missing or invalid student_projection_version")
    if projected_bundle.get("audience") != "student":
        structural_issues.append("invalid audience (must be 'student')")

    mv = projected_bundle.get("multiplan_validation")
    if not isinstance(mv, dict):
        structural_issues.append("missing multiplan_validation")
    else:
        if mv.get("answer_parity_verified") is not True:
            structural_issues.append("answer_parity_verified is not True")

    def _walk(node: Any, path: str) -> None:
        if isinstance(node, list):
            for idx, item in enumerate(node):
                _walk(item, f"{path}[{idx}]")
        elif isinstance(node, dict):
            if node.get("type") == "quantity" and node.get("origin") != "given":
                for qk in ("value", "exact", "display_value"):
                    if qk in node:
                        prohibited_keys_found.append(f"{path}.{qk}")
            for k, v in node.items():
                if k in _PROHIBITED_STUDENT_ANSWER_KEYS:
                    prohibited_keys_found.append(f"{path}.{k}")
                else:
                    _walk(v, f"{path}.{k}")

    _walk(projected_bundle, "bundle")

    has_given_texts = any(isinstance(t, str) and t.strip() for t in (given_texts or ()))
    scanner = _build_answer_leak_scanner(target_answers, given_texts, bound_edges=bound_edges)
    scan_text = scanner["scan_text"]
    check_qty = scanner["check_quantity_object_value"]

    def _scan_proj_overlays(prefix: str, node: Any, *, is_goal_ctx: bool) -> None:
        if isinstance(node, str):
            scan_text(prefix, node, is_final_or_goal_step=is_goal_ctx, out_issues=leakage_violations)
        elif isinstance(node, list):
            for i_ov, item_ov in enumerate(node):
                _scan_proj_overlays(f"{prefix}[{i_ov}]", item_ov, is_goal_ctx=is_goal_ctx)
        elif isinstance(node, dict):
            for k_ov, v_ov in node.items():
                _scan_proj_overlays(f"{prefix}.{k_ov}", v_ov, is_goal_ctx=is_goal_ctx)

    for top_b_ov in ("overlays", "annotations", "badges"):
        if projected_bundle.get(top_b_ov) is not None:
            _scan_proj_overlays(f"bundle.{top_b_ov}", projected_bundle.get(top_b_ov), is_goal_ctx=True)

    for idx, pl in enumerate(projected_bundle.get("plans") or ()):
        scan_text(f"plan[{idx}].method_label", pl.get("method_label"), is_final_or_goal_step=True, out_issues=leakage_violations)
        scan_text(f"plan[{idx}].method_description", pl.get("method_description"), is_final_or_goal_step=True, out_issues=leakage_violations)
        psg = pl.get("presentation_step_graph") or {}
        sc = pl.get("scene3d") or {}
        final_obj_ids = {
            str(ev.get("object"))
            for ev in (sc.get("events") or ())
            if ev.get("semantic_kind") == "FINAL_RESULT" and ev.get("object")
        }
        goal_step_indices = {
            int(ev.get("step_index"))
            for ev in (sc.get("events") or ())
            if ev.get("semantic_kind") == "FINAL_RESULT" and ev.get("step_index") is not None
        }
        for st in psg.get("steps") or ():
            is_goal_st = (st.get("step_index") in goal_step_indices) or (st.get("action_type") == "MEASURE_GOAL")
            scan_text(
                f"plan[{idx}].psg.{st.get('step_id')}.learner_text",
                st.get("learner_text"),
                is_final_or_goal_step=is_goal_st,
                out_issues=leakage_violations,
            )
        if not sc.get("objects") or not sc.get("events"):
            structural_issues.append(f"plan[{idx}] missing Scene3D objects/events")
        for ev in sc.get("events") or ():
            is_goal_ev = ev.get("semantic_kind") == "FINAL_RESULT"
            scan_text(f"plan[{idx}].event[{ev.get('step_index')}].learner_text", ev.get("learner_text"), is_final_or_goal_step=is_goal_ev, out_issues=leakage_violations)
            scan_text(f"plan[{idx}].event[{ev.get('step_index')}].explanation", ev.get("explanation"), is_final_or_goal_step=is_goal_ev, out_issues=leakage_violations)
            scan_text(f"plan[{idx}].event[{ev.get('step_index')}].pedagogical_subtitle", ev.get("pedagogical_subtitle"), is_final_or_goal_step=is_goal_ev, out_issues=leakage_violations)
            scan_text(f"plan[{idx}].event[{ev.get('step_index')}].justification_text", ev.get("justification_text"), is_final_or_goal_step=is_goal_ev, out_issues=leakage_violations)
        for fst in (sc.get("formation") or {}).get("steps") or ():
            sidx = fst.get("step_index")
            is_goal_fst = fst.get("semantic_kind") == "FINAL_RESULT" or any(
                str(cid) in final_obj_ids for cid in (fst.get("created_ids") or ())
            )
            scan_text(f"plan[{idx}].formation[{sidx}].learner_text", fst.get("learner_text"), is_final_or_goal_step=is_goal_fst, out_issues=leakage_violations)
            scan_text(f"plan[{idx}].formation[{sidx}].pedagogical_subtitle", fst.get("pedagogical_subtitle"), is_final_or_goal_step=is_goal_fst, out_issues=leakage_violations)
            scan_text(f"plan[{idx}].formation[{sidx}].justification_text", fst.get("justification_text"), is_final_or_goal_step=is_goal_fst, out_issues=leakage_violations)
            s_contract = fst.get("semantic_contract")
            if isinstance(s_contract, dict):
                for sc_k in ("primary_action", "goal_link", "why_needed", "visual_focus"):
                    sc_val = s_contract.get(sc_k)
                    if isinstance(sc_val, str):
                        scan_text(f"plan[{idx}].formation[{sidx}].semantic_contract.{sc_k}", sc_val, is_final_or_goal_step=is_goal_fst, out_issues=leakage_violations)
            if fst.get("overlays") is not None:
                _scan_proj_overlays(f"plan[{idx}].formation[{sidx}].overlays", fst.get("overlays"), is_goal_ctx=is_goal_fst)
            ssum = fst.get("step_summary")
            if isinstance(ssum, dict):
                for sk_k, sk_v in ssum.items():
                    if isinstance(sk_v, str):
                        scan_text(f"plan[{idx}].formation[{sidx}].step_summary.{sk_k}", sk_v, is_final_or_goal_step=is_goal_fst, out_issues=leakage_violations)
                    elif isinstance(sk_v, list):
                        for li, lv in enumerate(sk_v):
                            if isinstance(lv, str):
                                scan_text(f"plan[{idx}].formation[{sidx}].step_summary.{sk_k}[{li}]", lv, is_final_or_goal_step=is_goal_fst, out_issues=leakage_violations)
        for obj in sc.get("objects") or ():
            for fname in ("label", "display_label", "role", "tooltip", "annotation", "explanation"):
                scan_text(f"plan[{idx}].obj[{obj.get('id')}].{fname}", obj.get(fname), out_issues=leakage_violations)
            if obj.get("overlays") is not None:
                _scan_proj_overlays(f"plan[{idx}].obj[{obj.get('id')}].overlays", obj.get("overlays"), is_goal_ctx=False)
            check_qty(obj, final_obj_ids=final_obj_ids, has_given_texts=has_given_texts, out_issues=leakage_violations)
        for top_ov_k in ("overlays", "annotations", "badges", "semantic_presentation_contract"):
            if sc.get(top_ov_k) is not None:
                _scan_proj_overlays(f"plan[{idx}].scene3d.{top_ov_k}", sc.get(top_ov_k), is_goal_ctx=True)

    valid = not (structural_issues or prohibited_keys_found or leakage_violations)
    classified_proj_issues = [
        *(
            {"code": "BUNDLE_CONTRACT_VIOLATION", "severity": "CRITICAL", "detail": m}
            for m in structural_issues
        ),
        *(
            {"code": "PROHIBITED_ANSWER_KEY", "severity": "CRITICAL", "detail": m}
            for m in prohibited_keys_found
        ),
        *(
            {"code": "STUDENT_ANSWER_LEAK", "severity": "CRITICAL", "detail": m}
            for m in leakage_violations
        ),
    ]
    return {
        "schema_version": "projected-student-bundle-audit/1",
        "valid": valid,
        "structural_issues": structural_issues,
        "prohibited_keys_found": prohibited_keys_found,
        "leakage_violations": leakage_violations,
        "classified_issues": classified_proj_issues,
        "severity_counts": {"CRITICAL": len(classified_proj_issues), "MAJOR": 0, "MINOR": 0},
        "max_severity": "CRITICAL" if classified_proj_issues else "NONE",
    }
