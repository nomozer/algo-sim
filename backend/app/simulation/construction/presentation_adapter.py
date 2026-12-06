# -*- coding: utf-8 -*-
"""Scene3D compatibility adapter (`construction-scene3d-bridge/3`) and presentation step auditor."""
from __future__ import annotations

import copy
import math
import re
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S
from app.simulation.geometry_functions import certificates, construction_continuity

from . import PRESENTATION_VALIDATOR_VERSION, SCENE3D_BRIDGE_VERSION
from .educational_presentation import (
    append_missing_source_planes_and_collect_init_steps,
    describe_curved_or_solid_goal_observation,
)
from .graph import (
    ConstructionProofGraph,
    PresentationStepGraph,
    derive_section_constituents,
    graph_sha256,
    learner_display_names,
    presentation_sha256,
)
from .objects import Circle3Witness, ConstructionObject, CurvedSectionWitness, CurvedSolidWitness, _fmt_frac, vec3_to_rational_list
from .state import InitialGeometryFrame
from .verifier import VerificationReport, verify_full_proof_and_scene

_INTERNAL_LEAK_TOKENS = ("VERIFIED", "UNVERIFIED", "node_id", "schema_version", "n_step_", "n_goal_", "op.")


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
    for s in scene["formation"]["steps"]:
        s["learner_text"] = sub(s.get("learner_text"))
        ssum = s.get("step_summary")
        if isinstance(ssum, dict):
            for sk in ("what", "result"):
                if isinstance(ssum.get(sk), str):
                    ssum[sk] = sub(ssum[sk])
            if isinstance(ssum.get("inputs"), list):
                ssum["inputs"] = [sub(x) if isinstance(x, str) else x for x in ssum["inputs"]]


def _scene_object_from_construction_obj(
    obj: ConstructionObject,
    proof_graph: ConstructionProofGraph,
    points_rat_map: dict[str, list[Any]],
    chart_metric: M.Metric | None = None,
    *,
    _node_map: dict[str, Any] | None = None,
    _coord_to_pid: dict[tuple[str, ...], str] | None = None,
) -> dict[str, Any]:
    nid = obj.supporting_node_id
    nmap = _node_map if _node_map is not None else proof_graph.node_map()
    node = nmap.get(nid) if nid else None
    is_given = obj.origin == "GIVEN_OBJECT"
    deps = list(node.input_object_ids) if node is not None else []
    producer = None if is_given else (node.producing_operation_id if node else "dynamic_planner")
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
        "display_group": ["given"] if is_given else (["auxiliary"] if obj.origin == "AUXILIARY_CONSTRUCTION" else ["construction"]),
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
        if _coord_to_pid is not None:
            for target_pt in (base["point_a"], base["point_b"]):
                oid = _coord_to_pid.get(tuple(target_pt))
                if oid is not None:
                    ep_ids.append(oid)
                    if oid not in base["depends"]:
                        base["depends"].append(oid)
        else:
            for target_pt in (base["point_a"], base["point_b"]):
                for oid, coords in sorted(points_rat_map.items()):
                    if [str(x) for x in coords] == target_pt:
                        ep_ids.append(oid)
                        if oid not in base["depends"]:
                            base["depends"].append(oid)
                        break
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
        base["vertex_ids"] = v_ids or [oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "point3" and o.origin == "GIVEN_OBJECT"][:len(val.vertices)]
        base["faces"] = [list(f) for f in val.faces]
        base["depends"] = [vid for vid in base["vertex_ids"] if vid in points_rat_map]
        base["shape_class"] = "PYRAMID_LIKE" if len(val.vertices) <= 5 else "PRISM_LIKE"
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
        if "solid_main" in proof_graph.objects and "solid_main" not in base["depends"]:
            base["depends"].append("solid_main")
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
        base["value"] = str(ex.get("text") or ex.get("coef") or "")
        base["exact"] = dict(ex)
    else:
        base["render"] = "non_visual"
    return base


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
    coord_to_pid: dict[tuple[str, ...], str] = {}
    for oid, coords in sorted(points_rat_map.items()):
        coord_to_pid.setdefault(tuple(str(x) for x in coords), oid)

    scene_objs: list[dict[str, Any]] = []
    included_ids: set[str] = set()
    for pid, pt in sorted(frame.points.items()):
        if pid in proof_graph.objects and proof_graph.objects[pid].origin == "GIVEN_OBJECT":
            scene_objs.append(_scene_object_from_construction_obj(proof_graph.objects[pid], proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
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
            scene_objs.append(_scene_object_from_construction_obj(frame_pt_obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
            included_ids.add(pid)

    if frame.polyhedron is not None and "solid_main" not in included_ids:
        if "solid_main" in proof_graph.objects and proof_graph.objects["solid_main"].origin == "GIVEN_OBJECT":
            scene_objs.append(_scene_object_from_construction_obj(proof_graph.objects["solid_main"], proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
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
                metadata={"vertex_ids": sorted(frame.points.keys())},
            )
            scene_objs.append(_scene_object_from_construction_obj(frame_solid_obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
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
        if oid not in included_ids and oid not in suppressed_ids and obj.origin == "GIVEN_OBJECT" and obj.object_kind in ("point3", "solid", "segment3", "curved_solid3", "sphere3"):
            scene_objs.append(_scene_object_from_construction_obj(obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
            included_ids.add(oid)
    for node in proof_graph.nodes:
        for oid in node.output_objects:
            if oid in proof_graph.objects and oid not in included_ids and oid not in suppressed_ids and proof_graph.objects[oid].object_kind != "relation":
                scene_objs.append(_scene_object_from_construction_obj(proof_graph.objects[oid], proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
                included_ids.add(oid)
    for oid, obj in sorted(proof_graph.objects.items()):
        if oid not in included_ids and oid not in suppressed_ids and obj.object_kind != "relation":
            scene_objs.append(_scene_object_from_construction_obj(obj, proof_graph, points_rat_map, frame.chart_metric, _node_map=node_map, _coord_to_pid=coord_to_pid))
            included_ids.add(oid)

    base_names = learner_display_names(proof_graph, reserved_points=tuple(frame.points))
    constituents = derive_section_constituents(proof_graph, base_names)
    for sec_info in constituents["by_section"].values():
        for spec in sec_info["point_specs"]:
            pid = spec["id"]
            if pid not in included_ids:
                pv = spec["vec"]
                points_rat_map[pid] = [pv.x, pv.y, pv.z]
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
                            plane_vertex_ids=in_pl_ids[:3],
                            points_by_id=points_rat_map,
                            chart_metric=frame.chart_metric,
                            provenance_status="PROVEN",
                            rule="dynamic_planner_orthogonal_projection",
                        )
                        o["perpendicular_witness"] = cert
                    except certificates.CertificateError:
                        pass

    events: list[dict[str, Any]] = []
    formation_steps: list[dict[str, Any]] = []
    cumulative_visible: list[str] = []
    seen_created: set[str] = set()

    all_names = {**base_names, **constituents["extra_names"]}
    init_step_specs = append_missing_source_planes_and_collect_init_steps(
        frame, proof_graph, scene_objs, included_ids, all_names
    )
    obj_map = {o["id"]: o for o in scene_objs}

    pstep_idx = -1
    for st_spec in init_step_specs:
        pstep_idx += 1
        cids = list(st_spec["created_ids"])
        fids = list(st_spec["focus_ids"])
        prior_here = set(cumulative_visible)
        for oid in cids:
            if oid not in cumulative_visible:
                cumulative_visible.append(oid)
            seen_created.add(oid)
        ev_deps = sorted({dep for oid in cids for dep in (obj_map[oid].get("depends") or ()) if dep in prior_here})
        reused_init = [d for d in ev_deps if d in prior_here]
        events.append(
            {
                "step_index": pstep_idx,
                "action": st_spec["action"],
                "object": cids[0] if cids else ("solid_main" if "solid_main" in obj_map else None),
                "objects": cids,
                "depends": ev_deps,
                "explanation": st_spec["learner_text"],
                "semantic_kind": "GEOMETRY_CONSTRUCTION",
                "formation_roles": list(st_spec["formation_roles"]),
                "learner_text": st_spec["learner_text"],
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
                "retired_ids": [],
                "verification_refs": ["source_gate:verified", "spd_metric:verified"],
                "semantic_kind": "GEOMETRY_CONSTRUCTION",
                "presentation_role": "CONSTRUCTION",
                "formation_roles": list(st_spec["formation_roles"]),
                "learner_text": st_spec["learner_text"],
            }
        )

    if pstep_idx < 0:
        pstep_idx = 0

    sec_progress_edges: dict[str, list[str]] = {}
    for pstep in presentation_graph.steps:
        if pstep.action_type == "INIT_GIVEN":
            continue
        comp_phase = (pstep.explanation_evidence or {}).get("composite_phase")
        comp_parent_nid = (pstep.explanation_evidence or {}).get("composite_parent")
        parent_node = node_map.get(str(comp_parent_nid or "")) or (
            node_map.get(pstep.construction_graph_refs[0]) if pstep.construction_graph_refs else None
        )

        # Progressive per-trace section substeps (`CONSTRUCT_INTERSECTION` with geometry_progress closed=False)
        if comp_phase == "face_traces" and parent_node is not None and parent_node.output_objects:
            sec_oid = parent_node.output_objects[0]
            sec_info = constituents["by_section"].get(sec_oid)
            if sec_info is not None:
                seg_spec_by_id = {sp["id"]: sp for sp in sec_info["segment_specs"]}
                new_segs = [oid for oid in pstep.object_ids if oid in obj_map and oid not in seen_created]
                cum_edges = sec_progress_edges.setdefault(sec_oid, [sid for sid in sec_info["all_segment_ids"] if sid in seen_created])
                # Emit one progressive trace substep per new face-trace segment (or one consolidated highlight step if all reused)
                trace_batches = [[sid] for sid in new_segs] if new_segs else [[]]
                for b_idx, batch in enumerate(trace_batches):
                    pstep_idx += 1
                    prior_set = set(cumulative_visible)
                    for sid in batch:
                        seen_created.add(sid)
                        if sid not in cumulative_visible:
                            cumulative_visible.append(sid)
                        if sid not in cum_edges:
                            cum_edges.append(sid)
                    if not batch:
                        for sid in sec_info["all_segment_ids"]:
                            if sid not in cum_edges:
                                cum_edges.append(sid)
                    sp0 = seg_spec_by_id.get(batch[0]) if batch else None
                    f_lbl = sp0["face_label"] if sp0 else ""
                    s_lbl = sp0["label"] if sp0 else ""
                    sub_txt = (
                        f"Trên mặt {f_lbl}, nối đoạn giao tuyến {s_lbl}."
                        if (sp0 and f_lbl and s_lbl)
                        else (f"Nối đoạn giao tuyến {s_lbl} của thiết diện." if s_lbl else pstep.learner_text)
                    )
                    ev_deps = sorted({dep for oid in batch for dep in (obj_map[oid].get("depends") or ())})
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
                            "action": "CREATE" if batch else "HIGHLIGHT",
                            "object": batch[0] if batch else (hi_list[0] if hi_list else sec_oid),
                            "objects": batch if batch else hi_list,
                            "depends": ev_deps,
                            "explanation": sub_txt,
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "formation_roles": ["CONSTRUCT_INTERSECTION"],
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
                            "focus_ids": list(batch or hi_list),
                            "depends_on": list(reused),
                            "visible_prerequisites": list(reused),
                            "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                            "created_ids": list(batch),
                            "reused_ids": list(reused),
                            "highlighted_ids": hi_list if not batch else [],
                            "retired_ids": [],
                            "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                            "semantic_kind": "GEOMETRY_CONSTRUCTION",
                            "presentation_role": "CONSTRUCTION",
                            "formation_roles": ["CONSTRUCT_INTERSECTION"],
                            "geometry_progress": [gp_entry],
                            "learner_text": sub_txt,
                        }
                    )
                continue

        pstep_idx += 1
        new_vis_objs = [oid for oid in pstep.object_ids if oid in obj_map and oid not in seen_created and obj_map[oid]["type"] != "quantity"]
        new_read_objs = [oid for oid in pstep.object_ids if oid in obj_map and obj_map[oid]["type"] == "quantity"]
        for oid in [*new_vis_objs, *new_read_objs]:
            for dep in obj_map[oid].get("depends") or ():
                if dep in obj_map and dep not in seen_created and obj_map[dep]["type"] != "quantity":
                    new_vis_objs.insert(0, dep)
                    seen_created.add(dep)
            seen_created.add(oid)

        for oid in new_vis_objs:
            if oid not in cumulative_visible:
                cumulative_visible.append(oid)

        prior_set = set(cumulative_visible) - set(new_vis_objs)
        ev_deps = sorted({dep for oid in [*new_vis_objs, *new_read_objs] for dep in (obj_map[oid].get("depends") or ())})
        reused = [d for d in ev_deps if d in prior_set]
        hi_ids = [eid for eid in pstep.visual_emphasis if eid in prior_set]

        step_learner_text = pstep.learner_text
        gp_list: list[dict[str, Any]] = []
        f_roles: list[str] = []

        if pstep.action_type == "MEASURE_GOAL" or new_read_objs:
            skind = "FINAL_RESULT"
            pres_role = "OBSERVATION"
            ev_act = "READOUT"
            ev_obj = new_read_objs[0] if new_read_objs else None
            # Enrich GOAL observation wording specifically from scene geometry & source premises
            g_node = node_map.get(pstep.construction_graph_refs[0]) if pstep.construction_graph_refs else None
            if g_node is not None and g_node.node_type == "GOAL":
                gk = str((g_node.geometry_context or {}).get("goal_kind") or "")
                specific_obs = describe_curved_or_solid_goal_observation(gk, proof_graph, frame, all_names)
                if specific_obs:
                    step_learner_text = specific_obs
        else:
            skind = "GEOMETRY_CONSTRUCTION"
            pres_role = "CONSTRUCTION"
            ev_act = "CREATE" if new_vis_objs else "HIGHLIGHT"
            ev_obj = new_vis_objs[0] if new_vis_objs else (
                pstep.object_ids[0]
                if pstep.object_ids
                else (pstep.visual_emphasis[0] if pstep.visual_emphasis else None)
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
            # Ensure non-empty highlight/delta on derived relation steps
            if ev_act == "HIGHLIGHT" and not hi_ids:
                hi_ids = [oid for oid in reused if oid in prior_set][:4] or [oid for oid in cumulative_visible if obj_map[oid].get("type") in ("point3", "segment3", "solid", "curved_solid")][:3]

        events.append(
            {
                "step_index": pstep_idx,
                "action": ev_act,
                "object": ev_obj,
                "objects": [*new_vis_objs, *new_read_objs] if new_vis_objs or new_read_objs else list(hi_ids or pstep.visual_emphasis),
                "depends": ev_deps,
                "explanation": step_learner_text,
                "semantic_kind": skind,
                **({"formation_roles": f_roles} if f_roles else {}),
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
                "focus_ids": list(new_vis_objs or new_read_objs or hi_ids or pstep.visual_emphasis),
                "depends_on": list(reused),
                "visible_prerequisites": list(reused),
                "preconditions": list((pstep.explanation_evidence.get("preconditions") or [])),
                "created_ids": [*new_vis_objs, *new_read_objs],
                "reused_ids": list(reused),
                "highlighted_ids": list(hi_ids),
                "retired_ids": [],
                "verification_refs": [f"proof_node:{ref}" for ref in pstep.construction_graph_refs],
                "semantic_kind": skind,
                "presentation_role": pres_role,
                **({"formation_roles": f_roles} if f_roles else {}),
                **({"geometry_progress": gp_list} if gp_list else {}),
                "learner_text": step_learner_text,
            }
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
        "diagnostics": {
            "source_proof_graph_id": proof_graph.graph_id,
            "source_presentation_graph_id": presentation_graph.graph_id,
            "dynamic_planner_used": True,
            "suppressed_redundant_auxiliary_ids": sorted(suppressed_ids),
            "dependency_layers": pres_layers,
        },
        "chart_metric": [list(r) for r in frame.chart_metric_strs],
        "length_unit": frame.length_unit,
    }
    _apply_learner_names(scene3d, all_names)
    construction_continuity.enrich_construction_continuity(scene3d)
    # Re-apply learner names AFTER enrich_construction_continuity so step_summary.what/result/inputs never retain raw tokens
    _apply_learner_names(scene3d, all_names)
    return scene3d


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


def validate_multiplan_switching(
    frame: InitialGeometryFrame,
    plans: tuple[Any, ...],
    *,
    compiled_scenes: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Compile and audit all multi-plan Scene3D switch invariants."""
    if not plans:
        return {"valid": False, "issues": ["empty plans list"], "plan_bundles": []}

    bundles: list[dict[str, Any]] = []
    issues: list[str] = []
    answers: set[str] = set()
    given_sets: list[frozenset[str]] = []

    for idx, plan in enumerate(plans):
        pres_check = validate_presentation_step_graph(plan.proof_graph, plan.presentation_graph)
        if not pres_check["valid"]:
            issues.extend(f"plan_{idx + 1}: {x}" for x in pres_check["issues"])
        if compiled_scenes is not None and idx < len(compiled_scenes):
            scene = compiled_scenes[idx]
        else:
            scene = compile_proof_graph_to_scene3d(frame, plan.proof_graph, plan.presentation_graph)
        rep: VerificationReport = verify_full_proof_and_scene(
            plan.proof_graph, frame.chart_metric, scene3d=scene, strict_node_replay=True
        )
        if not rep.passed:
            issues.append(f"plan_{idx + 1} failed L0-L4 Scene3D verification: {rep.failure_code}")

        answers.add(str(plan.answer))
        given_core_ids = frozenset(
            o["id"] for o in scene["objects"] if o.get("origin") == "given" and o.get("type") in ("point3", "solid")
        )
        missing_frame_pts = set(frame.points.keys()) - given_core_ids
        if missing_frame_pts:
            issues.append(f"plan_{idx + 1} dropped given frame points: {sorted(missing_frame_pts)}")
        given_sets.append(given_core_ids)

        scene_ids = {o["id"] for o in scene["objects"]}
        for step in scene["formation"]["steps"]:
            for vis in step.get("visible_ids", []):
                if vis not in scene_ids:
                    issues.append(f"plan_{idx + 1} step {step['step_id']} references missing object {vis!r}")
            for hi in step.get("highlighted_ids", []):
                if hi not in scene_ids:
                    issues.append(f"plan_{idx + 1} step {step['step_id']} highlights non-existent {hi!r}")
        if scene.get("chart_metric") != [list(r) for r in frame.chart_metric_strs]:
            issues.append(f"plan_{idx + 1} altered chart_metric")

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
        issues.append(f"Alternative plans produced conflicting mathematical answers: {sorted(answers)}")
    if len(set(given_sets)) != 1:
        issues.append("Given object set changed when switching plans")
    pg_ids = [b["source_proof_graph_id"] for b in bundles]
    if len(pg_ids) != len(set(pg_ids)):
        issues.append("Duplicate source_proof_graph_id across alternative plan bundles")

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
) -> str:
    """Derive a concise, mathematically grounded Vietnamese method label distinguishing alternative plans."""
    names = learner_display_names(proof_graph, reserved_points=reserved_points)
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
        base_lbl = f"Mặt phẳng phụ chứa {h_s} ∥ {p_s}" if h_s and p_s else "Mặt phẳng phụ song song"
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
                base_lbl = f"Chứng minh {sym(ln)} ⟂ {sym(pl)} qua mp phụ {sym(aux_pl)}"
            elif ln and pl and l1 and l2:
                base_lbl = f"Chứng minh {sym(ln)} ⟂ {sym(pl)} qua {sym(l1)}, {sym(l2)}"
            else:
                base_lbl = "Chứng minh vuông góc bằng hai đường cắt nhau"
        elif ln and pl and l1 and l2:
            base_lbl = f"Chứng minh {sym(ln)} ⟂ {sym(pl)} qua {sym(l1)}, {sym(l2)}"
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


_BUNDLE_SCENE_CACHE: dict[tuple[str, str, str, str], dict[str, Any]] = {}


def compile_multiplan_scene3d_bundle(
    frame: InitialGeometryFrame,
    plans: tuple[Any, ...],
) -> dict[str, Any]:
    """Build multi-plan Scene3D response payload ready for `Scene3DExplorer.tsx` consumption."""
    plan_payloads = []
    seen_method_labels: set[str] = set()
    base_plan = plans[0] if plans else None
    metric_sig = repr(frame.chart_metric_strs)
    for idx, p in enumerate(plans):
        ckey = (graph_sha256(p.proof_graph), presentation_sha256(p.presentation_graph), metric_sig, str(frame.length_unit))
        cached_sc = _BUNDLE_SCENE_CACHE.get(ckey)
        if cached_sc is not None:
            sc = copy.deepcopy(cached_sc)
        else:
            sc = compile_proof_graph_to_scene3d(frame, p.proof_graph, p.presentation_graph)
            if len(_BUNDLE_SCENE_CACHE) >= 256:
                _BUNDLE_SCENE_CACHE.pop(next(iter(_BUNDLE_SCENE_CACHE)))
            _BUNDLE_SCENE_CACHE[ckey] = copy.deepcopy(sc)
        mlabel = _infer_plan_method_label(p.proof_graph, p.rank, seen_method_labels, reserved_points=tuple(frame.points))
        alt_cls = "primary_verified_method" if idx == 0 else classify_alternative_plan_pair(base_plan, p)
        if idx >= 2 and alt_cls != "different_mathematical_method":
            if any(classify_alternative_plan_pair(prev, p) == "symmetric_construction_variant" for prev in plans[1:idx]):
                alt_cls = "symmetric_construction_variant"
        diag = sc.setdefault("diagnostics", {})
        diag["method_label"] = mlabel
        diag["alternative_method_classification"] = alt_cls
        aux_count = len([o for o in p.proof_graph.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"])
        auth_steps = len((sc.get("formation") or {}).get("steps") or p.presentation_graph.steps)
        plan_payloads.append(
            {
                "rank": p.rank,
                "label": f"Cách {p.rank}",
                "method_label": mlabel,
                "alternative_method_classification": alt_cls,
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
        plans,
        compiled_scenes=[p["scene3d"] for p in plan_payloads],
    )
    return {
        "active_plan_index": 0,
        "plans_count": len(plan_payloads),
        "plans": plan_payloads,
        "multiplan_validation": validation,
    }


def compile_single_verified_plan_payload(
    frame: InitialGeometryFrame,
    plan: Any,
    *,
    plan_index: int = 1,
) -> dict[str, Any]:
    """Compile and verify a standalone verified plan payload for internal first-plan readiness (Option D)."""
    pres_check = validate_presentation_step_graph(plan.proof_graph, plan.presentation_graph)
    sc = compile_proof_graph_to_scene3d(frame, plan.proof_graph, plan.presentation_graph)
    mlabel = _infer_plan_method_label(plan.proof_graph, plan.rank, set(), reserved_points=tuple(frame.points))
    alt_cls = "primary_verified_method" if plan_index == 1 else "alternative_construction_chain"
    diag = sc.setdefault("diagnostics", {})
    diag["method_label"] = mlabel
    diag["alternative_method_classification"] = alt_cls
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
    # Radical notation variants: sqrt(k) <-> √k, a/√b <-> a√b/b
    m_rad_frac = re.fullmatch(r"([0-9]*)/√([0-9]+)", s)
    if m_rad_frac:
        num = m_rad_frac.group(1) or "1"
        rad = m_rad_frac.group(2)
        forms.append(f"{'' if num == '1' else num}√{rad}/{rad}")
        forms.append(f"sqrt({rad})" if num == "1" else f"{num}/sqrt({rad})")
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
    elif "√" in s:
        forms.append(re.sub(r"√([0-9]+)", r"sqrt(\1)", s))
    return tuple(dict.fromkeys(f for f in forms if f))


def _is_short_or_given_colliding(tok: str, given_blob: str) -> bool:
    if len(tok) <= 1 and tok.isdigit():
        return True
    if bool(given_blob) and tok in given_blob:
        return True
    return False


def validate_student_facing_no_answer_leakage(
    proof_graph: ConstructionProofGraph,
    pres_graph: PresentationStepGraph,
    scene3d: dict[str, Any],
    *,
    target_answers: dict[str, Any] | tuple[str, ...] | list[str] = (),
    method_label: str | None = None,
    given_texts: tuple[str, ...] = (),
) -> dict[str, Any]:
    """Audit student-facing construction artifacts for final-answer or full-solution disclosure (Phase D3-D5).

    Target-aware defense:
    - Expands equivalent exact representations (radicals, decimals, pi, degrees).
    - Catches single-digit integers and premise-colliding tokens in answer-disclosure contexts (`= 6`,
      `bằng 6`, `đáp số 6`, etc.) WITHOUT stripping or false-positiving on given-premise restatements.
    - Audits PresentationStep.learner_text, scene3d.events, scene3d.formation.steps (including step_summary),
      scene3d.objects metadata, and method_label.
    """
    issues: list[str] = []
    given_blob = " ".join(given_texts or ())
    raw_answers = _extract_answer_leak_tokens(target_answers)
    all_variants: list[tuple[str, bool]] = []
    seen_v: set[str] = set()
    for raw in raw_answers:
        for var in _expand_equivalent_answer_forms(raw):
            if var not in seen_v:
                seen_v.add(var)
                all_variants.append((var, _is_short_or_given_colliding(var, given_blob)))

    # Disallowed solution/conclusion narration prefixes on GOAL/construction steps
    solution_leak_re = re.compile(
        r"(?:kết\s+luận\s+giá\s+trị\s*:|đáp\s+(?:số|án)\s*(?::|=|là)|giá\s+trị\s+đại\s+lượng\s+mục\s+tiêu\s*:|vậy\s+giá\s+trị\s+cần\s+tìm\s+là|ta\s+tính\s+được\s+đáp\s+án|kết\s+quả\s*(?::|=|là))",
        re.IGNORECASE | re.UNICODE,
    )
    ans_context_prefix = r"(?:=|bằng|là|đáp\s*số\s*[:=]?\s*|kết\s*quả\s*[:=]?\s*|giá\s*trị\s*[:=]?\s*)"

    def _scan_text(surface: str, text: Any, *, strict_value_surface: bool = False) -> None:
        if not isinstance(text, str) or not text:
            return
        if solution_leak_re.search(text):
            issues.append(f"{surface} discloses solution phrasing: {text!r}")
        for tok, ctx_only in all_variants:
            tok_boundary = rf"(?<![0-9A-Za-zÀ-ỹ_./]){re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π°])"
            if strict_value_surface:
                hit = bool(re.search(tok_boundary, text) if len(tok) <= 2 or tok.isdigit() else tok in text)
            elif ctx_only:
                # Single-digit or given-colliding values only trigger when explicitly disclosed as a result/equality
                hit = bool(re.search(rf"{ans_context_prefix}\s*{re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π°])", text, re.IGNORECASE | re.UNICODE))
            elif len(tok) <= 2 and tok.isalnum():
                hit = bool(re.search(rf"(?<![0-9A-Za-zÀ-ỹ_]){re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π])", text))
            elif len(tok) <= 4 and any(ch.isdigit() for ch in tok) and not any(ch in tok for ch in ("/", "√", "π", "°")):
                hit = bool(re.search(tok_boundary, text))
            else:
                hit = tok in text
            if hit:
                issues.append(f"{surface} leaks target answer {tok!r}: {text!r}")

    final_obj_ids = {
        ev.get("object")
        for ev in (scene3d.get("events") or ())
        if ev.get("semantic_kind") == "FINAL_RESULT" and ev.get("object")
    }

    for st in pres_graph.steps:
        _scan_text(f"presentation_step:{st.step_id}.learner_text", st.learner_text)

    for ev in scene3d.get("events") or ():
        sidx = ev.get("step_index")
        _scan_text(f"scene3d.event[{sidx}].learner_text", ev.get("learner_text"))
        _scan_text(f"scene3d.event[{sidx}].explanation", ev.get("explanation"))

    for fst in (scene3d.get("formation") or {}).get("steps") or ():
        sidx = fst.get("step_index")
        _scan_text(f"scene3d.formation.step[{sidx}].learner_text", fst.get("learner_text"))
        ssum = fst.get("step_summary")
        if isinstance(ssum, dict):
            is_final_step = fst.get("semantic_kind") == "FINAL_RESULT" or any(
                cid in final_obj_ids for cid in (fst.get("created_ids") or ())
            )
            has_unstripped_final = is_final_step and any(
                str(obj.get("id") or "") in final_obj_ids and "value" in obj
                for obj in (scene3d.get("objects") or ())
            )
            for sk_k, sk_v in ssum.items():
                if sk_k == "result" and has_unstripped_final:
                    continue  # continuity-generated readout mirrors wire-compatibility `kq_goal.value` before student projection
                if isinstance(sk_v, str):
                    _scan_text(f"scene3d.formation.step[{sidx}].step_summary.{sk_k}", sk_v)
                elif isinstance(sk_v, list):
                    for li, lv in enumerate(sk_v):
                        if isinstance(lv, str):
                            _scan_text(f"scene3d.formation.step[{sidx}].step_summary.{sk_k}[{li}]", lv)

    if method_label:
        _scan_text("method_label", method_label)

    # Identify FINAL_RESULT readout object IDs (allowed in legacy wire mode before projection, disallowed as non-FINAL leaks)
    for obj in scene3d.get("objects") or ():
        oid = str(obj.get("id") or "")
        for field_name in ("label", "display_label", "role", "tooltip", "annotation", "explanation"):
            _scan_text(f"scene3d.object[{oid}].{field_name}", obj.get(field_name))
        if obj.get("type") == "quantity" and oid not in final_obj_ids and obj.get("origin") != "given":
            _scan_text(f"scene3d.derived_quantity[{oid}].value", obj.get("value"), strict_value_surface=True)

    return {
        "schema_version": "student-facing-no-answer-audit/2",
        "valid": len(issues) == 0,
        "issue_count": len(issues),
        "issues": issues,
        "checked_answer_tokens": [v for v, _ in all_variants],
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

    # Textual leakage audit across every projected plan
    given_blob = " ".join(given_texts or ())
    raw_answers = _extract_answer_leak_tokens(target_answers)
    variants: list[tuple[str, bool]] = []
    seen_v: set[str] = set()
    for raw in raw_answers:
        for var in _expand_equivalent_answer_forms(raw):
            if var not in seen_v:
                seen_v.add(var)
                variants.append((var, _is_short_or_given_colliding(var, given_blob)))

    solution_leak_re = re.compile(
        r"(?:kết\s+luận\s+giá\s+trị\s*:|đáp\s+(?:số|án)\s*(?::|=|là)|giá\s+trị\s+đại\s+lượng\s+mục\s+tiêu\s*:|vậy\s+giá\s+trị\s+cần\s+tìm\s+là|ta\s+tính\s+được\s+đáp\s+án|kết\s+quả\s*(?::|=|là))",
        re.IGNORECASE | re.UNICODE,
    )
    ans_context_prefix = r"(?:=|bằng|là|đáp\s*số\s*[:=]?\s*|kết\s*quả\s*[:=]?\s*|giá\s*trị\s*[:=]?\s*)"

    def _scan(surface: str, text: Any) -> None:
        if not isinstance(text, str) or not text:
            return
        if solution_leak_re.search(text):
            leakage_violations.append(f"{surface} discloses solution phrasing: {text!r}")
        for tok, ctx_only in variants:
            tok_boundary = rf"(?<![0-9A-Za-zÀ-ỹ_./]){re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π°])"
            if ctx_only:
                hit = bool(re.search(rf"{ans_context_prefix}\s*{re.escape(tok)}(?![0-9A-Za-zÀ-ỹ_/√²³π°])", text, re.IGNORECASE | re.UNICODE))
            elif len(tok) <= 4:
                hit = bool(re.search(tok_boundary, text))
            else:
                hit = tok in text
            if hit:
                leakage_violations.append(f"{surface} leaks {tok!r}: {text!r}")

    for idx, pl in enumerate(projected_bundle.get("plans") or ()):
        _scan(f"plan[{idx}].method_label", pl.get("method_label"))
        _scan(f"plan[{idx}].method_description", pl.get("method_description"))
        psg = pl.get("presentation_step_graph") or {}
        for st in psg.get("steps") or ():
            _scan(f"plan[{idx}].psg.{st.get('step_id')}.learner_text", st.get("learner_text"))
        sc = pl.get("scene3d") or {}
        if not sc.get("objects") or not sc.get("events"):
            structural_issues.append(f"plan[{idx}] missing Scene3D objects/events")
        for ev in sc.get("events") or ():
            _scan(f"plan[{idx}].event[{ev.get('step_index')}].learner_text", ev.get("learner_text"))
            _scan(f"plan[{idx}].event[{ev.get('step_index')}].explanation", ev.get("explanation"))
        for fst in (sc.get("formation") or {}).get("steps") or ():
            sidx = fst.get("step_index")
            _scan(f"plan[{idx}].formation[{sidx}].learner_text", fst.get("learner_text"))
            ssum = fst.get("step_summary")
            if isinstance(ssum, dict):
                for sk_k, sk_v in ssum.items():
                    if isinstance(sk_v, str):
                        _scan(f"plan[{idx}].formation[{sidx}].step_summary.{sk_k}", sk_v)
                    elif isinstance(sk_v, list):
                        for li, lv in enumerate(sk_v):
                            if isinstance(lv, str):
                                _scan(f"plan[{idx}].formation[{sidx}].step_summary.{sk_k}[{li}]", lv)
        for obj in sc.get("objects") or ():
            for fname in ("label", "display_label", "role", "tooltip", "annotation", "explanation"):
                _scan(f"plan[{idx}].obj[{obj.get('id')}].{fname}", obj.get(fname))

    valid = not (structural_issues or prohibited_keys_found or leakage_violations)
    return {
        "schema_version": "projected-student-bundle-audit/1",
        "valid": valid,
        "structural_issues": structural_issues,
        "prohibited_keys_found": prohibited_keys_found,
        "leakage_violations": leakage_violations,
    }
