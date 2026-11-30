# -*- coding: utf-8 -*-
"""Source-Gate-enforcing bridge from `typed-facts/2` or `TypedFactNext /2` -> `(InitialGeometryFrame, GoalSpec...)`."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.simulation.geometry_functions import planner, registry
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

from . import VERIFIED_INPUT_BRIDGE_VERSION
from .operators import GoalSpec
from .state import (
    InitialGeometryFrame,
    PendingConstruction,
    build_initial_frame,
)



@dataclass(frozen=True)
class VerifiedBridgeOutcome:
    bridge_version: str
    accepted: bool
    source_gate_status: str  # VERIFIED | REFUSED
    source_gate_code: str | None
    source_gate_reason: str | None
    frame: InitialGeometryFrame | None
    goal_spec: GoalSpec | None
    goal_specs: tuple[GoalSpec, ...] = ()
    baseline_calls: tuple[dict[str, Any], ...] = ()


def bridge_verified_facts_to_construction_input(
    *,
    case_id: str,
    problem_text: str,
    raw_facts_payload: Any,
    point_distance_semantics: bool = False,
) -> VerifiedBridgeOutcome:
    """Translate verified `typed-facts/2` or `typed-fact-next/2` without bypassing `Source Gate`."""
    # `/api/analyze` hands the validated `TypedFactNextPayloadV2` MODEL (tests and the opt-in routes a dict); `bridge_v2`
    # takes either. Dumping the model is lossy (defaults added; it no longer round-trips through `bridge_v2`).
    if isinstance(raw_facts_payload, dict):
        schema = raw_facts_payload.get("schema") or raw_facts_payload.get("schema_version")
    else:
        schema = getattr(raw_facts_payload, "schema_version", None)
    try:
        if schema == "typed-fact-next/2":
            tf2 = bridge_v2(raw_facts_payload)
        else:
            tf2 = dict(raw_facts_payload)
    except Exception as exc:
        code = str(getattr(exc, "code", None) or "BRIDGE_VALIDATION_ERROR")
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", code, str(exc), None, None, ())

    facts = list(tf2.get("facts") or ())
    if schema == "typed-fact-next/2":
        raw_lu = (
            raw_facts_payload.get("length_unit")
            if isinstance(raw_facts_payload, dict)
            else getattr(raw_facts_payload, "length_unit", None)
        )
        eff_lu = "1" if raw_lu in (None, "", "1") else str(raw_lu)
        frame_lu = goal_lu = eff_lu
    else:
        explicit_lu = raw_facts_payload.get("length_unit") if isinstance(raw_facts_payload, dict) else None
        if explicit_lu is not None:
            eff_lu = "1" if str(explicit_lu) in ("", "1") else str(explicit_lu)
            frame_lu = goal_lu = eff_lu
        else:
            has_a = any("a" in str(f.get("value") or "") for f in facts if isinstance(f, dict) and f.get("kind") == "length")
            frame_lu = goal_lu = "a" if has_a else "1"

    try:
        kh = planner.lap_ke_hoach({"schema": "typed-facts/2", "facts": facts}, problem_text)
    except Exception as exc:
        code = str(getattr(exc, "code", None) or "PLANNER_REFUSED")
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", code, str(exc), None, None, ())

    # Strictly run Source Gate (`registry.kiem_nguon`) FIRST
    try:
        ke_hoach = registry.doc_ke_hoach({"calls": kh.calls})
        registry.kiem_nguon(
            ke_hoach,
            problem_text,
            auxiliary=tuple(kh.auxiliary),
        )
    except registry.TuChoi as exc:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", exc.code, exc.reason, None, None, (), tuple(kh.calls))
    except Exception as exc:
        code = str(getattr(exc, "code", None) or "SOURCE_GATE_ERROR")
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", code, str(exc), None, None, (), tuple(kh.calls))

    solid_fact = next((f for f in facts if f.get("kind") == "solid" and f.get("role", "premise") == "premise" and f.get("solid_type") != "sphere"), None)
    if solid_fact is None:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "UNSUPPORTED_GOAL", "No base solid premise.", None, None, (), tuple(kh.calls))
    has_circumscribed_sphere = any(
        isinstance(c, dict)
        and c.get("fn") == "curved_solid"
        and isinstance(c.get("args"), dict)
        and c["args"].get("kind") == "sphere"
        and c["args"].get("circumscribes")
        for c in kh.calls
    )

    stype = str(solid_fact.get("solid_type") or "pyramid")
    raw_solid = str(solid_fact.get("solid") or "")
    solid_spec: dict[str, Any] = {
        "fact_id": str(solid_fact.get("id") or "s1"),
        "solid_name": raw_solid,
        "solid_type": "cube" if (stype in ("prism", "cube") and raw_solid == "ABCD.A'B'C'D'" and solid_fact.get("right")) else stype,
        "regular": bool(solid_fact.get("regular", False)),
        "quote": str((solid_fact.get("quotes") or [""])[0]),
    }
    if solid_fact.get("right") is not None:
        solid_spec["right"] = bool(solid_fact.get("right"))
    if "." in raw_solid:
        top_part, bot_part = raw_solid.split(".", 1)
        if stype == "pyramid":
            solid_spec["apex"] = top_part
            solid_spec["base_vertices"] = _split_vertex_str(bot_part)
        else:
            solid_spec["base_vertices"] = _split_vertex_str(top_part)
            solid_spec["top_vertices"] = _split_vertex_str(bot_part)
    elif stype in ("pyramid", "tetrahedron"):
        vtoks = _split_vertex_str(raw_solid)
        if len(vtoks) == 4:
            solid_spec["apex"] = vtoks[0]
            solid_spec["base_vertices"] = vtoks[1:]

    chart_premises: list[dict[str, Any]] = []
    pending: list[PendingConstruction] = []
    goal_specs: list[GoalSpec] = []
    seq = 0
    ask_calls = [c for c in kh.calls if isinstance(c, dict) and str(c.get("fn", "")).startswith("ask_")]
    q_idx = 0
    last_section_plane_id: str | None = None
    solid_verts = set()
    if solid_spec.get("apex"):
        solid_verts.add(str(solid_spec["apex"]))
    solid_verts.update(str(v) for v in (solid_spec.get("base_vertices") or ()))
    solid_verts.update(str(v) for v in (solid_spec.get("top_vertices") or ()))

    def _fresh_lbl(preferred: str | None = None) -> str:
        nonlocal seq
        if preferred and preferred not in solid_verts and not any(p.output_label == preferred for p in pending):
            return preferred
        for cand_prefix in ("P", "Q", "R", "K"):
            cand = f"{cand_prefix}{seq + 1}"
            if cand not in solid_verts and not any(p.output_label == cand for p in pending):
                return cand
        seq += 1
        return f"X{seq}"

    def _emit_described_term(term: Any, preferred_lbl: str | None = None) -> str | None:
        nonlocal seq
        if isinstance(term, str):
            return term
        if not isinstance(term, dict) or not term.get("point_kind"):
            return None
        pk = term["point_kind"]
        pts = list(term.get("points") or ())
        pt_tree = term.get("point_tree")
        seq += 1
        lbl = _fresh_lbl(preferred_lbl)
        if pk == "orthocenter" and len(pts) >= 3:
            pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_orthocenter", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=f"Dựng trực tâm {lbl} của tam giác {''.join(pts[:3])}"))
            return lbl
        if pk == "circumcenter" and len(pts) >= 3:
            pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_circumcenter", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=f"Dựng tâm đường tròn ngoại tiếp {lbl} của tam giác {''.join(pts[:3])}"))
            return lbl
        if pk == "midpoint" and len(pts) >= 2:
            pending.append(PendingConstruction(f"pend_{seq}", "op.midpoint_segment", lbl, {"a": pts[0], "b": pts[1]}, description=f"Dựng trung điểm {lbl} của {pts[0]}{pts[1]}"))
            return lbl
        if pk == "centroid" and len(pts) >= 3:
            pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_centroid", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=f"Dựng trọng tâm {lbl} của tam giác {''.join(pts[:3])}"))
            return lbl
        if pk in ("orthogonal_projection", "orthogonal_projection_line"):
            src_ref = term.get("point")
            if src_ref is None and isinstance(pt_tree, dict) and pt_tree.get("point_kind"):
                src_ref = _emit_described_term(pt_tree)
            if not src_ref:
                return None
            if pk == "orthogonal_projection_line" and len(pts) >= 2:
                ln_id = f"ln_{pts[0]}_{pts[1]}_d{seq}"
                pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": pts[0], "b": pts[1]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.project_point_to_line", lbl, {"point": src_ref, "line": ln_id}, description=f"Dựng hình chiếu {lbl} của {src_ref} lên {pts[0]}{pts[1]}"))
                return lbl
            if pk == "orthogonal_projection" and len(pts) >= 3:
                pl_id = f"pl_{''.join(pts[:3])}_d{seq}"
                pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", pl_id, {"a": pts[0], "b": pts[1], "c": pts[2]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.project_point_to_plane", lbl, {"point": src_ref, "plane": pl_id}, description=f"Dựng hình chiếu {lbl} của {src_ref} lên ({''.join(pts[:3])})"))
                return lbl
        if pk == "intersect_line_line" and isinstance(pt_tree, dict) and isinstance(pt_tree.get("arg_items"), list) and len(pt_tree["arg_items"]) == 4:
            resolved_pts = [_emit_described_term(x) for x in pt_tree["arg_items"]]
            if all(resolved_pts):
                la_id = f"ln_{resolved_pts[0]}_{resolved_pts[1]}_d{seq}"
                lb_id = f"ln_{resolved_pts[2]}_{resolved_pts[3]}_d{seq}"
                pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": resolved_pts[0], "b": resolved_pts[1]}))
                pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": resolved_pts[2], "b": resolved_pts[3]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.intersect_coplanar_lines", lbl, {"line1": la_id, "line2": lb_id}, description=f"Dựng giao điểm {lbl}"))
                return lbl
        return None

    for f in facts:
        kind = f.get("kind")
        role = f.get("role", "premise")
        if kind == "solid":
            continue
        if role == "question" and kind == "question":
            matched_ask = ask_calls[q_idx] if q_idx < len(ask_calls) else None
            q_idx += 1
            if f.get("quantity") == "area" and f.get("plane_relation") in ("parallel", "perpendicular", "parallel_two_lines") and (f.get("point") or f.get("point_kind")) and f.get("points_b"):
                seq += 1
                rel_kind = f.get("plane_relation")
                thru_pt = f.get("point") if f.get("point") else _emit_described_term({"point_kind": f["point_kind"], "points": f.get("points") or (), "point_tree": f.get("point_tree")})
                sec_pl_id = f"pl_sec_{seq}"
                q_str = str((f.get("quotes") or [""])[0])
                if thru_pt and rel_kind == "parallel":
                    ref_pts = list(f.get("points_b") or ())
                    base_lbls = list(solid_spec.get("base_vertices") or ())
                    target_pl_ref: Any = f"day_{''.join(base_lbls)}" if base_lbls and set(ref_pts) == set(base_lbls) else ref_pts[:3]
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_plane", sec_pl_id, {"point": str(thru_pt), "plane": target_pl_ref}, description=q_str))
                    last_section_plane_id = sec_pl_id
                    goal_specs.append(GoalSpec("section_area", {"plane": sec_pl_id}, goal_lu))
                elif thru_pt and rel_kind == "perpendicular" and len(f.get("points_b") or ()) >= 2:
                    pb = list(f["points_b"])[:2]
                    ln_id = f"ln_{pb[0]}_{pb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": pb[0], "b": pb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_perp_line", sec_pl_id, {"point": str(thru_pt), "line": ln_id}, description=q_str))
                    last_section_plane_id = sec_pl_id
                    goal_specs.append(GoalSpec("section_area", {"plane": sec_pl_id}, goal_lu))
                elif thru_pt and rel_kind == "parallel_two_lines" and len(f.get("points_a") or ()) >= 2 and len(f.get("points_b") or ()) >= 2:
                    pa, pb = list(f["points_a"])[:2], list(f["points_b"])[:2]
                    la_id, lb_id = f"ln_{pa[0]}_{pa[1]}_sec{seq}", f"ln_{pb[0]}_{pb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa[0], "b": pa[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": pb[0], "b": pb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_two_lines", sec_pl_id, {"point": str(thru_pt), "line1": la_id, "line2": lb_id}, description=q_str))
                    last_section_plane_id = sec_pl_id
                    goal_specs.append(GoalSpec("section_area", {"plane": sec_pl_id}, goal_lu))
                else:
                    goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            elif f.get("quantity") == "area" and not f.get("points") and last_section_plane_id and any(w in " ".join(f.get("quotes") or ()).lower() for w in ("thiết diện", "cắt")):
                goal_specs.append(GoalSpec("section_area", {"plane": last_section_plane_id}, goal_lu))
            elif f.get("point_kind"):
                pref_pt = (matched_ask or {}).get("args", {}).get("point") if isinstance(matched_ask, dict) else None
                desc_lbl = _emit_described_term({"point_kind": f["point_kind"], "points": f.get("points") or (), "point_tree": f.get("point_tree")}, preferred_lbl=pref_pt)
                if desc_lbl:
                    qty = f.get("quantity")
                    pb = list(f.get("points_b") or ())
                    ask_pl = (matched_ask or {}).get("args", {}).get("plane") if isinstance(matched_ask, dict) else None
                    if isinstance(ask_pl, list) and len(ask_pl) >= 3 and set(ask_pl) <= set(pb):
                        pb = list(ask_pl)
                    if qty == "distance" and len(pb) >= 3:
                        goal_specs.append(GoalSpec("distance_point_plane", {"point": desc_lbl, "plane": pb}, goal_lu))
                    elif qty == "distance" and len(pb) == 2:
                        goal_specs.append(GoalSpec("distance_point_line", {"point": desc_lbl, "line": pb}, goal_lu))
                    elif qty == "length" and len(pb) == 1:
                        goal_specs.append(GoalSpec("segment_length", {"a": desc_lbl, "b": pb[0]}, goal_lu))
                    elif qty == "area" and len(pb) >= 2:
                        goal_specs.append(GoalSpec("polygon_area", {"points": [desc_lbl, *pb]}, goal_lu))
                    else:
                        goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
                else:
                    goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            elif isinstance(f.get("goal_trees"), dict):
                gt = f["goal_trees"]
                mode = gt.get("mode")
                pref_pt = (matched_ask or {}).get("args", {}).get("point") if isinstance(matched_ask, dict) else None
                if mode == "distance_point_plane":
                    pt_lbl = _emit_described_term(gt.get("point"), preferred_lbl=pref_pt)
                    pl_pts = list(gt.get("plane") or ())
                    ask_pl = (matched_ask or {}).get("args", {}).get("plane") if isinstance(matched_ask, dict) else None
                    if isinstance(ask_pl, list) and len(ask_pl) >= 3 and set(ask_pl) <= set(pl_pts):
                        pl_pts = list(ask_pl)
                    if pt_lbl and len(pl_pts) >= 3:
                        goal_specs.append(GoalSpec("distance_point_plane", {"point": pt_lbl, "plane": pl_pts}, goal_lu))
                        continue
                elif mode == "distance_point_line":
                    pt_lbl = _emit_described_term(gt.get("point"), preferred_lbl=pref_pt)
                    ln_pts = [_emit_described_term(x) for x in (gt.get("line") or ())]
                    if pt_lbl and len(ln_pts) == 2 and all(ln_pts):
                        goal_specs.append(GoalSpec("distance_point_line", {"point": pt_lbl, "line": ln_pts}, goal_lu))
                        continue
                elif mode == "length" and len(gt.get("points") or ()) == 2:
                    ab = [_emit_described_term(x) for x in gt["points"]]
                    if all(ab):
                        goal_specs.append(GoalSpec("segment_length", {"a": ab[0], "b": ab[1]}, goal_lu))
                        continue
                elif mode == "area" and len(gt.get("polygon") or ()) >= 3:
                    poly = [_emit_described_term(x) for x in gt["polygon"]]
                    if all(poly):
                        goal_specs.append(GoalSpec("polygon_area", {"points": poly}, goal_lu))
                        continue
                goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            else:
                ask_fn = matched_ask.get("fn") if isinstance(matched_ask, dict) else None
                if has_circumscribed_sphere and ask_fn in ("ask_radius", "ask_surface_area", "ask_curved_volume") and len(solid_spec.get("base_vertices") or ()) >= 3:
                    gk_sph_map = {
                        "ask_radius": "circumscribed_sphere_radius",
                        "ask_surface_area": "circumscribed_sphere_surface_area",
                        "ask_curved_volume": "circumscribed_sphere_volume",
                    }
                    goal_specs.append(GoalSpec(gk_sph_map[ask_fn], {"solid": solid_spec["solid_name"], "base": list(solid_spec["base_vertices"])}, goal_lu))
                    continue
                gs = _fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu)
                if isinstance(matched_ask, dict):
                    ask_pl = (matched_ask.get("args") or {}).get("plane")
                    if gs.goal_kind == "distance_point_plane" and isinstance(ask_pl, list) and len(ask_pl) >= 3 and set(ask_pl) <= set(gs.operands.get("plane") or ()):
                        gs = GoalSpec("distance_point_plane", {"point": gs.operands["point"], "plane": list(ask_pl)}, gs.length_unit)
                goal_specs.append(gs)
            continue
        if kind == "unsupported" and role == "question":
            goal_specs.append(GoalSpec("unsupported_goal", {"reason": str(f.get("reason") or "Unsupported question")}, goal_lu))
            continue
        if kind in ("polygon_shape", "right_angle", "equal_lengths", "length", "perpendicular", "altitude", "vertex_angle", "line_plane_angle", "dihedral_angle", "face_perpendicular_base", "plane_plane_angle", "line_line_angle", "height", "polygon_area", "solid_volume", "perpendicular_lines", "parallel"):
            chart_premises.append(f)
        elif kind == "projection" and not f.get("curved_part"):
            src = f.get("point")
            img = f.get("at")
            pts = list(f.get("points") or ())
            base_set = set(solid_spec.get("base_vertices") or ())
            apex_set = {solid_spec.get("apex"), *(solid_spec.get("top_vertices") or ())}
            if src and img and pts and src in apex_set and base_set and set(pts) == base_set:
                chart_premises.append(f)
            elif src and img and len(pts) == 2:
                seq += 1
                ln_id = f"ln_{pts[0]}_{pts[1]}"
                pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": pts[0], "b": pts[1]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.project_point_to_line", str(img), {"point": str(src), "line": ln_id}, description=str((f.get("quotes") or [""])[0])))
            elif src and img and len(pts) >= 3:
                seq += 1
                pl_id = f"pl_{''.join(pts[:3])}"
                pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", pl_id, {"a": pts[0], "b": pts[1], "c": pts[2]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.project_point_to_plane", str(img), {"point": str(src), "plane": pl_id}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "point_def":
            pk = f.get("point_kind")
            lbl = str(f.get("point") or "")
            seq += 1
            if pk == "midpoint":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.midpoint_segment", lbl, {"a": pts[0], "b": pts[1]}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "centroid":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_centroid", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "divide_segment":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.divide_segment_ratio", lbl, {"a": pts[0], "b": pts[1]}, params={"ratio": str(f.get("value") or "1/2")}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "intersect_line_line":
                pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
                la_id, lb_id = f"ln_{pa[0]}_{pa[1]}", f"ln_{pb[0]}_{pb[1]}"
                pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa[0], "b": pa[1]}))
                pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": pb[0], "b": pb[1]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.intersect_coplanar_lines", lbl, {"line1": la_id, "line2": lb_id}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "intersect_line_plane":
                pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
                la_id = f"ln_{pa[0]}_{pa[1]}"
                pl_id = f"pl_{''.join(pb[:3])}"
                pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa[0], "b": pa[1]}))
                pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", pl_id, {"a": pb[0], "b": pb[1], "c": pb[2]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.intersect_line_plane", lbl, {"line": la_id, "plane": pl_id}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "segment_ratio":
            seq += 1
            pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
            pending.append(PendingConstruction(f"pend_{seq}", "op.divide_segment_ratio", pa[1], {"a": pb[0], "b": pb[1]}, params={"ratio": str(f.get("value") or "1/2")}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "point_reflection":
            seq += 1
            lbl = str(f.get("at") or "")
            pt = str(f.get("point") or "")
            ctr = str((f.get("points") or [""])[0])
            pending.append(PendingConstruction(f"pend_{seq}", "op.point_reflection", lbl, {"point": pt, "center": ctr}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "section":
            q_str = str((f.get("quotes") or [""])[0])
            target_pl_for_goal: Any = None
            if f.get("points") and len(f["points"]) >= 3:
                target_pl_for_goal = list(f["points"])[:3]
            elif f.get("plane_relation") in ("parallel", "perpendicular", "parallel_two_lines"):
                seq += 1
                rel_kind = f.get("plane_relation")
                thru_pt = f.get("point") if f.get("point") else _emit_described_term({"point_kind": f["point_kind"], "points": f.get("points") or (), "point_tree": f.get("point_tree")})
                sec_pl_id = f"pl_sec_{seq}"
                if thru_pt and rel_kind == "parallel" and len(f.get("points_b") or ()) >= 3:
                    ref_pts = list(f.get("points_b") or ())
                    base_lbls = list(solid_spec.get("base_vertices") or ())
                    target_pl_ref = f"day_{''.join(base_lbls)}" if base_lbls and set(ref_pts) == set(base_lbls) else ref_pts[:3]
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_plane", sec_pl_id, {"point": str(thru_pt), "plane": target_pl_ref}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                elif thru_pt and rel_kind == "perpendicular" and len(f.get("points_b") or ()) >= 2:
                    pb = list(f["points_b"])[:2]
                    ln_id = f"ln_{pb[0]}_{pb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": pb[0], "b": pb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_perp_line", sec_pl_id, {"point": str(thru_pt), "line": ln_id}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                elif thru_pt and rel_kind == "parallel_two_lines" and len(f.get("points_a") or ()) >= 2 and len(f.get("points_b") or ()) >= 2:
                    pa, pb = list(f["points_a"])[:2], list(f["points_b"])[:2]
                    la_id, lb_id = f"ln_{pa[0]}_{pa[1]}_sec{seq}", f"ln_{pb[0]}_{pb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa[0], "b": pa[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": pb[0], "b": pb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_two_lines", sec_pl_id, {"point": str(thru_pt), "line1": la_id, "line2": lb_id}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
            elif isinstance(f.get("plane_constraints"), list):
                seq += 1
                cs = list(f["plane_constraints"])
                resolved_pts: list[str] = []
                par_lines: list[list[str]] = []
                perp_lines: list[list[str]] = []
                par_planes: list[list[str]] = []
                for c in cs:
                    ck = c.get("kind")
                    if ck == "contains_points":
                        items = c.get("point_items") or c.get("points") or ()
                        for it in items:
                            r = _emit_described_term(it)
                            if r:
                                resolved_pts.append(r)
                    elif ck == "parallel_line" and len(c.get("points") or ()) >= 2:
                        par_lines.append(list(c["points"])[:2])
                    elif ck == "perpendicular_line" and len(c.get("points") or ()) >= 2:
                        perp_lines.append(list(c["points"])[:2])
                    elif ck == "parallel_plane" and len(c.get("points") or ()) >= 3:
                        par_planes.append(list(c["points"])[:3])
                sec_pl_id = f"pl_sec_{seq}"
                if len(resolved_pts) >= 3:
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", sec_pl_id, {"a": resolved_pts[0], "b": resolved_pts[1], "c": resolved_pts[2]}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                elif len(resolved_pts) == 1 and len(par_lines) == 2:
                    la, lb = par_lines[0], par_lines[1]
                    la_id, lb_id = f"ln_{la[0]}_{la[1]}_sec{seq}", f"ln_{lb[0]}_{lb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": la[0], "b": la[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": lb[0], "b": lb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_two_lines", sec_pl_id, {"point": resolved_pts[0], "line1": la_id, "line2": lb_id}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                elif len(resolved_pts) == 2 and len(par_lines) == 1:
                    la = resolved_pts[:2]
                    lb = par_lines[0]
                    la_id, lb_id = f"ln_{la[0]}_{la[1]}_sec{seq}", f"ln_{lb[0]}_{lb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": la[0], "b": la[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": lb[0], "b": lb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_two_lines", sec_pl_id, {"point": resolved_pts[0], "line1": la_id, "line2": lb_id}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                elif len(resolved_pts) >= 1 and len(perp_lines) == 1:
                    lb = perp_lines[0]
                    ln_id = f"ln_{lb[0]}_{lb[1]}_sec{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": lb[0], "b": lb[1]}))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_perp_line", sec_pl_id, {"point": resolved_pts[0], "line": ln_id}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                elif len(resolved_pts) >= 1 and len(par_planes) == 1:
                    ref_pts = par_planes[0]
                    base_lbls = list(solid_spec.get("base_vertices") or ())
                    target_pl_ref = f"day_{''.join(base_lbls)}" if base_lbls and set(ref_pts) == set(base_lbls) else ref_pts[:3]
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_plane", sec_pl_id, {"point": resolved_pts[0], "plane": target_pl_ref}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
            if role == "question" and target_pl_for_goal is not None:
                if not any(isinstance(c, dict) and c.get("fn") == "ask_section_area" for c in ask_calls):
                    goal_specs.append(GoalSpec("construct_section", {"plane": target_pl_for_goal}, goal_lu))
        elif kind == "intersection_line" and role == "question":
            pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
            if len(pa) >= 3 and len(pb) >= 3:
                goal_specs.append(GoalSpec("construct_intersection_line", {"plane1": pa, "plane2": pb}, goal_lu))

    if not goal_specs:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "MISSING_GOAL", "No supported question fact found.", None, None, (), tuple(kh.calls))

    premise_quotes = [solid_spec["quote"], *(q for cp in chart_premises for q in (cp.get("quotes") or ()) if q)]
    premise_only_text = _merge_premise_spans(problem_text, premise_quotes)

    frame = build_initial_frame(
        case_id=case_id,
        problem_text=premise_only_text,
        solid_spec=solid_spec,
        chart_premises=chart_premises,
        pending_constructions=pending,
        length_unit=frame_lu,
    )
    return VerifiedBridgeOutcome(
        VERIFIED_INPUT_BRIDGE_VERSION,
        True,
        "VERIFIED",
        None,
        None,
        frame,
        goal_specs[0],
        tuple(goal_specs),
        tuple(kh.calls),
    )


def _merge_premise_spans(problem_text: str, quotes: list[str]) -> str:
    """Merge overlapping or connector-adjacent verbatim premise spans cleanly without leaking goals."""
    spans: list[tuple[int, int]] = []
    unmatched: list[str] = []
    seen_unmatched: set[str] = set()
    for q in quotes:
        if not q:
            continue
        idx = problem_text.find(q)
        if idx >= 0:
            spans.append((idx, idx + len(q)))
        elif q not in seen_unmatched:
            seen_unmatched.add(q)
            unmatched.append(q)
    if not spans:
        return ". ".join(unmatched).rstrip(". ") + "." if unmatched else "."
    spans.sort()
    merged: list[list[int]] = [list(spans[0])]
    for a, b in spans[1:]:
        prev_b = merged[-1][1]
        gap = problem_text[prev_b:a]
        if a <= prev_b or (
            len(gap) <= 6
            and not any(ch in gap for ch in ".?!")
            and gap.strip(" ,;") in ("", "và", "có", "với")
        ):
            merged[-1][1] = max(prev_b, b)
        else:
            merged.append([a, b])
    parts = [problem_text[a:b].strip(" ,;.") for a, b in merged if problem_text[a:b].strip(" ,;.")]
    return ". ".join([*parts, *unmatched]).rstrip(". ") + "."


def _split_vertex_str(s: str) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(s):
        tok = s[i]
        i += 1
        while i < len(s) and (s[i].isdigit() or s[i] == "'"):
            tok += s[i]
            i += 1
        out.append(tok)
    return out


def _fact_to_goal(
    f: dict[str, Any],
    solid_spec: dict[str, Any],
    *,
    point_distance_semantics: bool = False,
    length_unit: str = "a",
) -> GoalSpec:
    qty = f.get("quantity")
    if qty == "length":
        pts = list(f.get("points") or ())
        if point_distance_semantics:
            return GoalSpec("point_distance", {"a": pts[0], "b": pts[1]}, length_unit)
        return GoalSpec("segment_length", {"a": pts[0], "b": pts[1]}, length_unit)
    if qty == "distance":
        pa = list(f.get("points_a") or ())
        pb = list(f.get("points_b") or ())
        if len(pa) == 1 and len(pb) >= 3:
            return GoalSpec("distance_point_plane", {"point": pa[0], "plane": pb}, length_unit)
        if len(pa) == 1 and len(pb) == 2:
            return GoalSpec("distance_point_line", {"point": pa[0], "line": pb[:2]}, length_unit)
        if len(pa) == 2 and len(pb) >= 3:
            return GoalSpec("distance_line_plane", {"line": pa[:2], "plane": pb}, length_unit)
        if len(pa) == 2 and len(pb) == 2:
            return GoalSpec("distance_skew_lines", {"line1": pa[:2], "line2": pb[:2]}, length_unit)
        if len(pa) >= 3 and len(pb) >= 3:
            return GoalSpec("distance_planes", {"plane1": pa, "plane2": pb}, length_unit)
    if qty == "angle":
        pa = list(f.get("points_a") or ())
        pb = list(f.get("points_b") or ())
        if len(pa) == 2 and len(pb) >= 3:
            return GoalSpec("angle_line_plane", {"line": pa[:2], "plane": pb}, length_unit)
        if len(pa) == 2 and len(pb) == 2:
            return GoalSpec("angle_lines", {"line1": pa[:2], "line2": pb[:2]}, length_unit)
        if len(pa) >= 3 and len(pb) >= 3:
            return GoalSpec("angle_plane_plane", {"plane1": pa, "plane2": pb}, length_unit)
    if qty == "area":
        if f.get("points"):
            pts = list(f["points"])
            if f.get("solid") or any(w in " ".join(f.get("quotes") or ()).lower() for w in ("thiết diện", "cắt")):
                return GoalSpec("section_area", {"plane": pts}, length_unit)
            return GoalSpec("polygon_area", {"points": pts}, length_unit)
        if f.get("plane_relation") == "parallel" and f.get("point") and f.get("points_b"):
            base_pl = f"day_{''.join(solid_spec.get('base_vertices') or f['points_b'])}"
            return GoalSpec("section_area", {"plane": base_pl}, length_unit)
    if qty == "volume":
        apex = solid_spec.get("apex")
        base = solid_spec.get("base_vertices") or ()
        top = solid_spec.get("top_vertices") or ()
        if apex and len(base) >= 3:
            return GoalSpec("solid_volume", {"apex": apex, "base": list(base)}, length_unit)
        if len(base) >= 3 and len(top) == len(base):
            return GoalSpec("solid_volume", {"base": list(base), "top_vertices": list(top)}, length_unit)
    return GoalSpec("unsupported_goal", {"reason": f"Unsupported question fact {qty!r}"}, length_unit)
