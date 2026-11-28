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

    solid_fact = next((f for f in facts if f.get("kind") == "solid" and f.get("role", "premise") == "premise"), None)
    if solid_fact is None:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "UNSUPPORTED_GOAL", "No base solid premise.", None, None, (), tuple(kh.calls))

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

    chart_premises: list[dict[str, Any]] = []
    pending: list[PendingConstruction] = []
    goal_specs: list[GoalSpec] = []
    seq = 0
    for f in facts:
        kind = f.get("kind")
        role = f.get("role", "premise")
        if kind == "solid":
            continue
        if role == "question" and kind == "question":
            if f.get("quantity") == "area" and f.get("plane_relation") == "parallel" and f.get("point") and f.get("points_b"):
                seq += 1
                ref_pts = list(f.get("points_b") or ())
                base_lbls = list(solid_spec.get("base_vertices") or ())
                target_pl_ref: Any = f"day_{''.join(base_lbls)}" if base_lbls and set(ref_pts) == set(base_lbls) else ref_pts[:3]
                pending.append(
                    PendingConstruction(
                        f"pend_{seq}_pl",
                        "op.plane_through_point_parallel_plane",
                        "pl_sec",
                        {"point": str(f["point"]), "plane": target_pl_ref},
                        description=str((f.get("quotes") or [""])[0]),
                    )
                )
                goal_specs.append(GoalSpec("section_area", {"plane": "pl_sec"}, goal_lu))
            else:
                goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            continue
        if kind == "unsupported" and role == "question":
            goal_specs.append(GoalSpec("unsupported_goal", {"reason": str(f.get("reason") or "Unsupported question")}, goal_lu))
            continue
        if kind in ("polygon_shape", "right_angle", "equal_lengths", "length", "perpendicular", "altitude", "vertex_angle", "line_plane_angle", "dihedral_angle"):
            chart_premises.append(f)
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
