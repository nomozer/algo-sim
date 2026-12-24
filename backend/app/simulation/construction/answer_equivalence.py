# -*- coding: utf-8 -*-
"""Exact semantic answer comparator (`exact-answer-equivalence/2`): Hybrid (the answer authority) vs the dynamic planner.

Three states, per goal and overall: EQUIVALENT (proved), NOT_EQUIVALENT (proved different), UNKNOWN (cannot decide).
Only EQUIVALENT lets construction plans be attached; the other two keep attachment fail-closed. Nothing here changes an
answer, a fact or a verification result — it only reads the two solvers' exact outputs.

- Goals are matched by IDENTITY (goal kind + canonical operands), never by position (`q1`, `q2`): Hybrid's `ask_*` call
  vs the planner's `GoalSpec`. The goal sets must be equal; a missing, extra, duplicate or unmapped goal is UNKNOWN.
- Values are compared EXACTLY through the repository's dimensional exact-quantity algebra (`geometry.expression`:
  the parser the Source Gate uses — no `eval`, no floats). `coeff·Πsym^e` with equal sign, equal `coeff²` and equal
  symbols is the same value. Anything outside that exact domain (sums of radicals, π, oversized input) is UNKNOWN.
- Angles: Hybrid's `ask_angle_*` answer is `cos²θ` (engine.py: `cos²={coef}`); the planner gives `cos_sq` or, on one
  path, a degree text. cos² determines θ only where θ ∈ [0°, 90°] — the undirected angle between two lines, a line and
  a plane, or two planes (the kernel's `cos_sq_between_*` measures). cos²60° = cos²120°: any other angle goal (e.g. a
  dihedral angle in [0°, 180°]) is UNKNOWN, and an out-of-domain value (120° for these goals) is malformed ⇒ UNKNOWN.
"""
from __future__ import annotations

import re
from fractions import Fraction
from typing import Any

COMPARATOR_VERSION = "exact-answer-equivalence/4"  # /4: derived-plane section provenance & simulation identity matching
EQUIVALENT, NOT_EQUIVALENT, UNKNOWN = "EQUIVALENT", "NOT_EQUIVALENT", "UNKNOWN"

#: Hybrid `ask_*` function → planner goal family. Unmapped asks are UNKNOWN (never guessed).
ASK_TO_FAMILY = {
    "ask_distance_point_plane": "distance_point_plane",
    "ask_distance_line_plane": "distance_line_plane",
    "ask_distance_planes": "distance_planes",
    "ask_distance_lines": "distance_skew_lines",
    "ask_angle_line_plane": "angle_line_plane",
    "ask_angle_lines": "angle_lines",
    "ask_angle_plane_plane": "angle_plane_plane",
    "ask_length": "length",
    "ask_length_ratio": "length_ratio",
    "ask_area": "polygon_area",
    "ask_section_area": "section_area",
    "ask_volume": "solid_volume",
    "ask_radius": "circumscribed_sphere_radius",
    "ask_surface_area": "circumscribed_sphere_surface_area",
    "ask_curved_volume": "circumscribed_sphere_volume",
    "ask_lateral_area": "curved_solid_lateral_area",
    "ask_curved_section_area": "curved_section_area",
    "ask_curved_section_radius": "curved_section_radius",
    "ask_curved_volume_ratio": "curved_volume_ratio",
    "ask_curved_residual_volume": "curved_residual_volume",
}
PLANNER_TO_FAMILY = {
    "segment_length": "length",
    "point_distance": "length",
    "sphere_plane_section_area": "curved_section_area",
    "sphere_plane_section_radius": "curved_section_radius",
}
#: Goals whose angle is undirected and lies in [0°, 90°] by definition, so cos² is injective on their domain.
ANGLE_0_90_FAMILIES = frozenset({"angle_lines", "angle_line_plane", "angle_plane_plane"})
_SPECIAL_DEGREES = {0: Fraction(1), 30: Fraction(3, 4), 45: Fraction(1, 2), 60: Fraction(1, 4), 90: Fraction(0)}
_LABEL = re.compile(r"^[A-Z][0-9]*'?$")
_MAX_EXPR_CHARS = 64
_AXIAL_SECTION_REQUIRED_SUBSTR: dict[str, str] = {
    "cone": "triangle",
    "cylinder": "rectangle",
}


def _label(v: Any) -> str | None:
    if not isinstance(v, str):
        return None
    s = v.strip().replace("′", "'")
    return s if _LABEL.match(s) else None


def _prov_sort_key(item: Any) -> Any:
    if isinstance(item, str):
        return (0, item)
    return (1, tuple(_prov_sort_key(x) for x in item))


def _canon_operand(v: Any) -> tuple[str, Any]:
    if (lb := _label(v)) is not None:
        return ("point", lb)
    if isinstance(v, (list, tuple)) and v and all(_label(x) is not None for x in v):
        labels = frozenset(_label(x) for x in v)
        if len(labels) == len(v) and len(labels) >= 2:
            return ("line" if len(labels) == 2 else "plane", tuple(sorted(labels)))
    return ("raw", repr(v))  # unmatchable on purpose: no guessing about non-label operands


def _canon_solid_volume(operands: dict[str, Any]) -> tuple[str, Any] | None:
    if isinstance(operands.get("solid"), str) and "." in operands["solid"]:
        left, right = operands["solid"].strip().replace("′", "'").split(".", 1)
        pa = re.findall(r"[A-Z][0-9]*'?", left)
        pb = re.findall(r"[A-Z][0-9]*'?", right)
        if not pa or not pb or len(set(pa)) != len(pa) or len(set(pb)) != len(pb) or (set(pa) & set(pb)):
            return None
        if (len(pa) == 1 and len(pb) >= 3) or (len(pa) >= 3 and len(pa) == len(pb)):
            return ("solid_volume", tuple(sorted((tuple(sorted(pa)), tuple(sorted(pb))))))
        return None
    base_raw = operands.get("base")
    if not isinstance(base_raw, (list, tuple)) or len(base_raw) < 3:
        return None
    base = [_label(x) for x in base_raw]
    if any(x is None for x in base) or len(set(base)) != len(base):
        return None
    apex = _label(operands.get("apex"))
    if apex is not None and apex not in base:
        return ("solid_volume", tuple(sorted(((apex,), tuple(sorted(base))))))  # type: ignore[arg-type]
    top_raw = operands.get("top_vertices")
    if isinstance(top_raw, (list, tuple)) and len(top_raw) == len(base):
        top = [_label(x) for x in top_raw]
        if all(x is not None for x in top) and len(set(top)) == len(top) and not (set(base) & set(top)):
            return ("solid_volume", tuple(sorted((tuple(sorted(base)), tuple(sorted(top))))))  # type: ignore[arg-type]
    return None


def _build_hybrid_provenance_context(hybrid_calls: list[Any]) -> dict[str, Any]:
    """Extract solid faces & point construction provenance from Hybrid's verified call list."""
    solid_faces: dict[str, list[frozenset[str]]] = {}
    solid_verts: dict[str, frozenset[str]] = {}
    pt_defs: dict[str, tuple[str, dict[str, Any]]] = {}
    translates: dict[str, tuple[str, list[str]]] = {}
    proj_lines: dict[str, tuple[str, list[str]]] = {}
    curved_solids: dict[str, dict[str, Any]] = {}
    curved_sections: dict[str, dict[str, Any]] = {}
    curved_subsolids: dict[str, dict[str, Any]] = {}

    for c in hybrid_calls:
        if not isinstance(c, dict):
            continue
        fn = str(c.get("fn") or "")
        args = c.get("args") if isinstance(c.get("args"), dict) else {}
        if fn == "curved_solid":
            s_tok = str(args.get("solid") or c.get("id") or "")
            if s_tok:
                curved_solids[s_tok] = dict(args)
            if c.get("id"):
                curved_solids[str(c["id"])] = dict(args)
        elif fn == "curved_section":
            sec_id = str(args.get("section") or c.get("id") or "")
            if sec_id:
                curved_sections[sec_id] = dict(args)
        elif fn == "curved_subsolid":
            der_id = str(args.get("derived") or "")
            if der_id:
                curved_subsolids[der_id] = dict(args)
        elif fn in ("pyramid", "regular_pyramid"):
            ap = _label(args.get("apex"))
            base = [_label(x) for x in (args.get("base") or ()) if _label(x)]
            if ap and len(base) >= 3:
                sol_name = f"{ap}.{''.join(base)}"
                verts = frozenset([ap, *base])
                faces = [frozenset(base), *(frozenset([ap, base[i], base[(i + 1) % len(base)]]) for i in range(len(base)))]
                solid_verts[sol_name] = verts
                solid_faces[sol_name] = faces
        elif fn in ("prism", "cube"):
            base = [_label(x) for x in (args.get("base") or ()) if _label(x)]
            top = [_label(x) for x in (args.get("top") or args.get("top_vertices") or ()) if _label(x)]
            if len(base) >= 3 and len(top) == len(base):
                sol_name = f"{''.join(base)}.{''.join(top)}"
                verts = frozenset([*base, *top])
                faces = [
                    frozenset(base),
                    frozenset(top),
                    *(frozenset([base[i], base[(i + 1) % len(base)], top[(i + 1) % len(base)], top[i]]) for i in range(len(base))),
                ]
                solid_verts[sol_name] = verts
                solid_faces[sol_name] = faces
        elif fn in ("midpoint", "centroid", "orthocenter", "circumcenter", "divide_segment", "point_reflection", "intersect_line_line", "intersect_line_plane", "orthogonal_projection", "orthogonal_projection_line"):
            img = _label(args.get("point") if fn in ("midpoint", "centroid", "orthocenter", "circumcenter", "divide_segment") else args.get("image"))
            if img:
                pt_defs[img] = (fn, dict(args))
            if fn == "orthogonal_projection_line" and img and _label(args.get("point")) and isinstance(args.get("line"), (list, tuple)) and len(args["line"]) == 2:
                lp = [_label(x) for x in args["line"]]
                if all(lp):
                    proj_lines[img] = (_label(args["point"]), lp)  # type: ignore[assignment]
        elif fn == "translate_point":
            img = _label(args.get("image"))
            pt0 = _label(args.get("point"))
            vec = args.get("vector")
            if img and pt0 and isinstance(vec, (list, tuple)) and len(vec) == 2:
                v0, v1 = _label(vec[0]), _label(vec[1])
                if v0 and v1:
                    translates[img] = (pt0, [v0, v1])

    all_verts = frozenset(v for vs in solid_verts.values() for v in vs)
    all_faces = [f for fs in solid_faces.values() for f in fs]

    def _pt_prov(lbl: str, seen: frozenset[str] = frozenset()) -> tuple[Any, ...]:
        if lbl in all_verts:
            return ("vertex", lbl)
        if lbl in seen or lbl not in pt_defs:
            return ("label", lbl)
        fn_name, d_args = pt_defs[lbl]
        nxt = seen | {lbl}
        def _ep_prov(x: str) -> Any:
            if x in all_verts or x not in pt_defs or x in nxt:
                return x
            return _pt_prov(x, nxt)
        if fn_name == "midpoint" and isinstance(d_args.get("segment"), (list, tuple)) and len(d_args["segment"]) == 2:
            return ("midpoint", tuple(sorted((_ep_prov(str(x)) for x in d_args["segment"]), key=_prov_sort_key)))
        if fn_name in ("centroid", "orthocenter", "circumcenter") and isinstance(d_args.get("triangle") or d_args.get("points"), (list, tuple)):
            pts_tri = d_args.get("triangle") or d_args.get("points")
            return (fn_name, tuple(sorted((_ep_prov(str(x)) for x in pts_tri[:3]), key=_prov_sort_key)))
        if fn_name in ("centroid", "orthocenter", "circumcenter") and isinstance(d_args.get("polygon"), (list, tuple)) and len(d_args["polygon"]) == 3:
            # Hybrid emits `centroid(point, polygon=[3 vertices])`; only a triangle is a planner triangle-centre witness.
            return (fn_name, tuple(sorted((_ep_prov(str(x)) for x in d_args["polygon"]), key=_prov_sort_key)))
        if fn_name == "divide_segment" and isinstance(d_args.get("segment"), (list, tuple)) and len(d_args["segment"]) == 2:
            return ("divide_segment", _ep_prov(str(d_args["segment"][0])), _ep_prov(str(d_args["segment"][1])), str(d_args.get("ratio", "1/2")))
        if fn_name == "point_reflection" and _label(d_args.get("point")) and _label(d_args.get("center")):
            return ("reflection", _pt_prov(_label(d_args["point"]), nxt), _pt_prov(_label(d_args["center"]), nxt))  # type: ignore[arg-type]
        if fn_name == "orthogonal_projection_line" and _label(d_args.get("point")) and isinstance(d_args.get("line"), (list, tuple)):
            return ("proj_line", _pt_prov(_label(d_args["point"]), nxt), tuple(sorted(str(x) for x in d_args["line"][:2])))  # type: ignore[arg-type]
        if fn_name == "orthogonal_projection" and _label(d_args.get("point")) and isinstance(d_args.get("plane"), (list, tuple)):
            return ("proj_plane", _pt_prov(_label(d_args["point"]), nxt), tuple(sorted(str(x) for x in d_args["plane"][:3])))  # type: ignore[arg-type]
        if fn_name == "intersect_line_line" and isinstance(d_args.get("line1"), (list, tuple)) and isinstance(d_args.get("line2"), (list, tuple)):
            return ("intersect_line_line", tuple(sorted((tuple(sorted(str(x) for x in d_args["line1"][:2])), tuple(sorted(str(x) for x in d_args["line2"][:2]))))))
        if fn_name == "intersect_line_plane" and isinstance(d_args.get("line"), (list, tuple)) and isinstance(d_args.get("plane"), (list, tuple)):
            return ("intersect_line_plane", tuple(sorted(str(x) for x in d_args["line"][:2])), tuple(sorted(str(x) for x in d_args["plane"][:3])))
        return ("label", lbl)

    return {
        "solid_faces": solid_faces,
        "all_faces": all_faces,
        "translates": translates,
        "proj_lines": proj_lines,
        "pt_prov": _pt_prov,
        "curved_solids": curved_solids,
        "curved_sections": curved_sections,
        "curved_subsolids": curved_subsolids,
    }


def _norm_prov_item(v: Any) -> Any:
    if isinstance(v, list):
        return tuple(_norm_prov_item(x) for x in v)
    return v


def _canonical_parallel_directions(pt_prov: tuple[Any, ...], dirs: tuple[tuple[str, str], tuple[str, str]], faces: list[frozenset[str]]) -> tuple[Any, ...]:
    d1, d2 = dirs[0], dirs[1]
    u_verts = frozenset([*d1, *d2])
    for f in faces:
        if u_verts <= f and len(u_verts) >= 3:
            return ("parallel_face_carrier", pt_prov, tuple(sorted(f)))
    return ("parallel_two_lines", pt_prov, tuple(sorted((tuple(sorted(d1)), tuple(sorted(d2))))))


def _canon_section_identity(
    *,
    plane_raw: Any,
    plane_prov: Any = None,
    solid_raw: Any = None,
    hyb_ctx: dict[str, Any] | None = None,
) -> tuple[Any, ...] | None:
    """Canonical geometric provenance identity for derived/named cutting planes; never matches on scalar answers."""
    all_faces: list[frozenset[str]] = (hyb_ctx or {}).get("all_faces") or []

    # Planner structured provenance path
    if isinstance(plane_prov, dict):
        kind = plane_prov.get("kind")
        if kind == "parallel_plane":
            pt_p = _norm_prov_item(plane_prov.get("point"))
            ref = frozenset(str(x) for x in (plane_prov.get("ref_plane") or ()))
            if not ref:
                return None
            matched_face = next((f for f in all_faces if ref <= f and len(ref) >= 3), ref)
            return ("parallel_face_carrier", pt_p, tuple(sorted(matched_face)))
        if kind == "parallel_two_lines":
            pt_p = _norm_prov_item(plane_prov.get("point"))
            lines = plane_prov.get("lines") or ()
            if len(lines) != 2 or len(lines[0]) < 2 or len(lines[1]) < 2:
                return None
            d1 = (str(lines[0][0]), str(lines[0][1]))
            d2 = (str(lines[1][0]), str(lines[1][1]))
            return _canonical_parallel_directions(pt_p, (d1, d2), all_faces)
        if kind == "perp_line":
            pt_p = _norm_prov_item(plane_prov.get("point"))
            ln = plane_prov.get("line") or ()
            if len(ln) < 2:
                return None
            return ("perp_line", pt_p, tuple(sorted((str(ln[0]), str(ln[1])))))
        if kind == "three_points":
            pts = plane_prov.get("points") or ()
            if len(pts) < 3:
                return None
            return ("three_points", tuple(sorted((_norm_prov_item(p) for p in pts), key=repr)))

    # Hybrid path from `plane` operand + `translate_point` / `orthogonal_projection_line` provenance
    if not isinstance(plane_raw, (list, tuple)) or len(plane_raw) < 3:
        return None
    labels = [_label(x) for x in plane_raw]
    if any(x is None for x in labels):
        return None
    lbls: list[str] = [x for x in labels if x is not None]
    translates: dict[str, tuple[str, list[str]]] = (hyb_ctx or {}).get("translates") or {}
    proj_lines: dict[str, tuple[str, list[str]]] = (hyb_ctx or {}).get("proj_lines") or {}
    pt_prov_fn = (hyb_ctx or {}).get("pt_prov")

    trans_items = [(x, translates[x]) for x in lbls if x in translates]
    non_trans = [x for x in lbls if x not in translates]
    if trans_items:
        # Derived plane via translate_point auxiliaries (`[M, X1, X2]` or `[M, N, X1]`)
        if len(lbls) != 3:
            return None
        if len(trans_items) == 2 and len(non_trans) == 1:
            anchor = non_trans[0]
            (_, (orig1, vec1)), (_, (orig2, vec2)) = trans_items
            if orig1 != anchor or orig2 != anchor:
                return None
            m_prov = pt_prov_fn(anchor) if pt_prov_fn else ("label", anchor)
            # Check perpendicular-line construction: translate vectors [foot_i, Z_i] with orthogonal_projection_line(Z_i, d, foot_i)
            perp_d_cands: list[tuple[str, str]] = []
            for v_from, v_to in (vec1, vec2):
                matched_d = None
                if v_from in proj_lines and proj_lines[v_from][0] == v_to:
                    matched_d = tuple(sorted(proj_lines[v_from][1]))
                elif v_to in proj_lines and proj_lines[v_to][0] == v_from:
                    matched_d = tuple(sorted(proj_lines[v_to][1]))
                if matched_d is not None:
                    perp_d_cands.append(matched_d)  # type: ignore[arg-type]
            if len(perp_d_cands) == 2 and perp_d_cands[0] == perp_d_cands[1]:
                return ("perp_line", m_prov, perp_d_cands[0])
            d1 = tuple(sorted((str(vec1[0]), str(vec1[1]))))
            d2 = tuple(sorted((str(vec2[0]), str(vec2[1]))))
            return _canonical_parallel_directions(m_prov, (d1, d2), all_faces)  # type: ignore[arg-type]
        if len(trans_items) == 1 and len(non_trans) == 2:
            anchor = trans_items[0][1][0]
            vec1 = trans_items[0][1][1]
            if anchor not in non_trans:
                return None
            other = non_trans[1] if non_trans[0] == anchor else non_trans[0]
            m_prov = pt_prov_fn(anchor) if pt_prov_fn else ("label", anchor)
            d1 = tuple(sorted((anchor, other)))
            d2 = tuple(sorted((str(vec1[0]), str(vec1[1]))))
            return _canonical_parallel_directions(m_prov, (d1, d2), all_faces)  # type: ignore[arg-type]
        return None  # Insufficient or malformed translate provenance => fail closed UNKNOWN

    # Named / 3+ non-translate point plane
    if pt_prov_fn and hyb_ctx is not None:
        return ("three_points", tuple(sorted((pt_prov_fn(x) for x in lbls[:3]), key=repr)))
    return ("plane", tuple(sorted(set(lbls))))


def _identity(family: str, operands: Any, *, hyb_ctx: dict[str, Any] | None = None) -> tuple[str, tuple[Any, ...]] | None:
    if not isinstance(operands, dict):
        return None
    if family == "solid_volume":
        sv = _canon_solid_volume(operands)
        if sv is not None:
            return sv
    if family.startswith("circumscribed_sphere_") or family.startswith("inscribed_sphere_"):
        s_raw = operands.get("solid")
        if isinstance(s_raw, str) and s_raw.strip():
            toks = tuple(sorted(re.findall(r"[A-Z][0-9]*'?", s_raw.strip().replace("′", "'"))))
            if len(toks) >= 4:
                return (family, (("solid", toks),))
        return None
    if family == "section_area":
        sec_id = _canon_section_identity(
            plane_raw=operands.get("plane"),
            plane_prov=operands.get("plane_provenance"),
            solid_raw=operands.get("solid"),
            hyb_ctx=hyb_ctx,
        )
        if sec_id is not None:
            return (family, (("section_plane", sec_id),))
        pl_c = _canon_operand(operands.get("plane"))
        if pl_c[0] == "plane":
            return (family, (pl_c,))
        return None
    if family == "polygon_area":
        prov_raw = operands.get("point_provenances")
        if isinstance(prov_raw, (list, tuple)) and len(prov_raw) >= 3:
            provs = tuple(sorted((_norm_prov_item(p) for p in prov_raw), key=_prov_sort_key))
            if len(set(provs)) == len(provs):
                return (family, (("polygon_prov", provs),))
            return None
        pts_raw = operands.get("polygon") or operands.get("points")
        if isinstance(pts_raw, (list, tuple)) and len(pts_raw) >= 3:
            labels = [_label(x) for x in pts_raw]
            if any(x is None for x in labels) or len(set(labels)) != len(labels):
                return None
            if hyb_ctx and callable(hyb_ctx.get("pt_prov")):
                provs = tuple(sorted((hyb_ctx["pt_prov"](lb) for lb in labels), key=_prov_sort_key))
                if len(set(provs)) == len(provs):
                    return (family, (("polygon_prov", provs),))
                return None
            return (family, (("polygon", tuple(sorted(labels))),))  # type: ignore[arg-type]
        return None
    canon = [_canon_operand(v) for v in operands.values()]
    if family == "length":  # Hybrid `segment: [A, B]` vs planner `a: A, b: B`: the identity is the endpoint pair
        ends = [lb for kind, val in canon for lb in ((val,) if kind == "point" else val if kind == "line" else ())]
        if len(ends) != 2 or len(set(ends)) != 2 or any(kind not in ("point", "line") for kind, _ in canon):
            return family, tuple(sorted(canon))
        return family, (("segment", tuple(sorted(ends))),)
    if family == "length_ratio":
        s1 = operands.get("numerator_segment") or operands.get("segment1")
        s2 = operands.get("denominator_segment") or operands.get("segment2")
        c1, c2 = _canon_operand(s1), _canon_operand(s2)
        if c1[0] == "line" and c2[0] == "line":
            return family, (("num", c1[1]), ("den", c2[1]))
        return None
    if family in (
        "curved_solid_volume",
        "curved_solid_lateral_area",
        "curved_solid_surface_area",
        "curved_circumscribed_sphere_radius",
        "curved_circumscribed_sphere_surface_area",
        "curved_circumscribed_sphere_volume",
        "curved_inscribed_sphere_radius",
        "curved_inscribed_sphere_surface_area",
        "curved_inscribed_sphere_volume",
    ):
        cs_map = (hyb_ctx or {}).get("curved_solids") or {}
        s_tok = str(operands.get("solid_ref") or operands.get("solid") or operands.get("curved_solid") or operands.get("sphere") or "").strip()
        if s_tok in cs_map and cs_map[s_tok].get("solid"):
            s_tok = str(cs_map[s_tok]["solid"])
        if not s_tok:
            return None
        return (family, (("solid", s_tok),))
    if family in ("curved_section_area", "curved_section_radius"):
        csec_map = (hyb_ctx or {}).get("curved_sections") or {}
        sec_id = str(operands.get("section_id") or operands.get("section") or "").strip()
        pl_raw = str(operands.get("plane") or "").strip()
        if sec_id and not pl_raw and sec_id in csec_map:
            pl_raw = f"pl_{csec_map[sec_id].get('plane') or 'P'}"
        if sec_id and pl_raw:
            return (family, (("plane", pl_raw), ("section", sec_id)))
        if sec_id:
            return (family, (("section", sec_id),))
        if pl_raw:
            return (family, (("plane", pl_raw),))
        return None
    if family in ("curved_volume_ratio", "curved_residual_volume"):
        csub_map = (hyb_ctx or {}).get("curved_subsolids") or {}
        if "first" in operands and "second" in operands:
            first_id = str(operands["first"])
            second_id = str(operands["second"])
            der_id = first_id if first_id in csub_map else (second_id if second_id in csub_map else "")
            if not der_id:
                return None
            sec_id = str(csub_map[der_id].get("section") or "")
            if family == "curved_volume_ratio":
                num_role = "sub" if first_id == der_id else "parent"
                return (family, (("derived", der_id), ("numerator_role", num_role), ("section", sec_id)))
            return (family, (("derived", der_id), ("section", sec_id)))
        der_id = str(operands.get("derived_id") or "")
        sec_id = str(operands.get("section_id") or "")
        if not der_id or not sec_id:
            return None
        if family == "curved_volume_ratio":
            num_role = str(operands.get("numerator_role") or "sub")
            return (family, (("derived", der_id), ("numerator_role", num_role), ("section", sec_id)))
        return (family, (("derived", der_id), ("section", sec_id)))
    return family, tuple(sorted(canon))


def _exact(text: Any) -> Any:
    """Exact monomial `(sign, coeff², symbols)` or None when outside the exact domain / malformed / oversized."""
    from app.simulation.geometry.expression import ExpressionError, evaluate_quantity, parse_quantity_expr

    if not isinstance(text, str) or not text.strip() or len(text) > _MAX_EXPR_CHARS:
        return None
    try:
        ev = evaluate_quantity(parse_quantity_expr(text.strip(), allow_signed=True, allow_unit=False))
        return ev.sign, ev.coeff_sq, ev.symbols
    except (ExpressionError, ValueError, ArithmeticError, TypeError):
        return None


def _rational_in_unit_interval(text: Any) -> Fraction | None:
    v = _exact(text)
    if v is None or v[2]:
        return None
    sign, sq, _ = v
    if sign < 0:
        return None
    # cos² must itself be rational here: its square root's square is the value; recover it exactly when it is a square
    num, den = sq.numerator, sq.denominator
    rn, rd = _isqrt_exact(num), _isqrt_exact(den)
    if rn is None or rd is None:
        return None
    val = Fraction(rn, rd)
    return val if 0 <= val <= 1 else None


def _isqrt_exact(n: int) -> int | None:
    from math import isqrt

    r = isqrt(n)
    return r if r * r == n else None


def _planner_cos2(exact: dict[str, Any]) -> Fraction | None:
    if "cos_sq" in exact:
        return _rational_in_unit_interval(exact.get("cos_sq"))
    m = re.fullmatch(r"\s*(\d{1,3})\s*°\s*", str(exact.get("text") or ""))
    return _SPECIAL_DEGREES.get(int(m.group(1))) if m else None  # non-special or > 90° ⇒ None ⇒ UNKNOWN


def _unit(u: Any) -> Any:
    """`None`, `""` and `"1"` all mean "no symbolic unit" (Hybrid writes `None`, the bridge writes `"1"` for numeric
    problems since the P4 `length_unit` fix)."""
    return None if u in (None, "", "1") else u


def _compare_values(family: str, hybrid: Any, planner: Any) -> tuple[str, str]:
    if not isinstance(hybrid, dict) or not isinstance(planner, dict):
        return UNKNOWN, "MALFORMED_EXACT_PAYLOAD"
    if family in ANGLE_0_90_FAMILIES:
        if hybrid.get("dim") not in (0, None) or planner.get("dim") not in (0, None):
            return UNKNOWN, "ANGLE_WITH_DIMENSION"
        h, p = _rational_in_unit_interval(hybrid.get("coef")), _planner_cos2(planner)
        if h is None or p is None:
            return UNKNOWN, "ANGLE_OUTSIDE_EXACT_0_90_DOMAIN"
        return (EQUIVALENT, "EQUAL_COS2_ON_0_90") if h == p else (NOT_EQUIVALENT, "DIFFERENT_COS2_ON_0_90")
    if family.startswith("angle") or family.startswith("dihedral"):
        return UNKNOWN, "ANGLE_DOMAIN_NOT_REGISTERED"
    if not isinstance(hybrid.get("dim"), int) or not isinstance(planner.get("dim"), int):
        return UNKNOWN, "MALFORMED_DIMENSION"
    hu, pu = _unit(hybrid.get("unit")), _unit(planner.get("unit"))
    # A pure number carries no dimension in Hybrid (`dim 0`); the matched goal family already fixes the quantity kind,
    # so for two unitless values only the coefficient decides. With a symbolic unit, dimension and unit must agree.
    if hu != pu or (hu is not None and hybrid["dim"] != planner["dim"]):
        return UNKNOWN, "DIMENSION_OR_UNIT_MISMATCH"
    hc_raw = str(hybrid.get("coef") or "").strip()
    pc_raw = str(planner.get("coef") or "").strip()
    h_pi = hc_raw.count("π")
    p_pi = pc_raw.count("π")
    if h_pi > 1 or p_pi > 1:
        return UNKNOWN, "OUTSIDE_EXACT_MONOMIAL_DOMAIN"
    if h_pi != p_pi:
        return NOT_EQUIVALENT, "EXACT_PI_DEGREE_DIFFERENT"
    if h_pi == 1:
        hc_no_pi = hc_raw.replace("π", "", 1).strip() or "1"
        pc_no_pi = pc_raw.replace("π", "", 1).strip() or "1"
        if hc_no_pi.startswith("/"):
            hc_no_pi = "1" + hc_no_pi
        if pc_no_pi.startswith("/"):
            pc_no_pi = "1" + pc_no_pi
        h, p = _exact(hc_no_pi), _exact(pc_no_pi)
    else:
        h, p = _exact(hybrid.get("coef")), _exact(planner.get("coef"))
    if h is None or p is None:
        return UNKNOWN, "OUTSIDE_EXACT_MONOMIAL_DOMAIN"
    return (EQUIVALENT, "EXACT_EQUAL") if h == p else (NOT_EQUIVALENT, "EXACT_DIFFERENT")


def compare_answers(
    *,
    hybrid_calls: Any,
    hybrid_exact: Any,
    planner_goals: Any,
    hybrid_points: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """`hybrid_calls`: Hybrid's calls (only `ask_*` are goals); `hybrid_exact`: `KetQuaTuyen.answer_exact`;
    `planner_goals`: `[{"goal_kind", "operands", "exact"}]` for EVERY planner goal. Returns verdict + per-goal detail."""
    out: dict[str, Any] = {"version": COMPARATOR_VERSION, "verdict": UNKNOWN, "per_goal": [], "reason": None}
    if not isinstance(hybrid_calls, list) or not isinstance(hybrid_exact, dict) or not isinstance(planner_goals, list):
        out["reason"] = "MALFORMED_INPUT"
        return out
    # Hybrid states d(X, line) as `ask_length([X, F])` with F = `orthogonal_projection_line(point=X, line=…, image=F)`,
    # a foot IT constructed and verified: that exact pair (same X, two-label line) is the point–line distance goal.
    feet = {}
    sphere_hosts = {}
    inscribed_hosts = {}
    for c in hybrid_calls:
        a = c.get("args") if isinstance(c, dict) and c.get("fn") == "orthogonal_projection_line" else None
        if isinstance(a, dict) and _label(a.get("image")) and _label(a.get("point")) and _canon_operand(a.get("line"))[0] == "line":
            feet[_label(a["image"])] = (_label(a["point"]), a["line"])
        if isinstance(c, dict) and c.get("fn") == "curved_solid" and isinstance(c.get("args"), dict):
            ca = c["args"]
            if ca.get("solid") and ca.get("circumscribes"):
                sphere_hosts[str(ca["solid"])] = str(ca["circumscribes"])
            elif ca.get("solid") and ca.get("inscribed_in"):
                inscribed_hosts[str(ca["solid"])] = str(ca["inscribed_in"])
    hyb_ctx = _build_hybrid_provenance_context(hybrid_calls)
    hyb: dict[Any, tuple[str, Any]] = {}
    for c in hybrid_calls:
        if not isinstance(c, dict) or not str(c.get("fn", "")).startswith("ask_"):
            continue
        fam = ASK_TO_FAMILY.get(str(c["fn"]))
        c_args = c.get("args")
        if fam and fam.startswith("circumscribed_sphere_") and isinstance(c_args, dict):
            sol_tok = c_args.get("solid")
            if sol_tok is not None and str(sol_tok) in inscribed_hosts:
                host_tok = inscribed_hosts[str(sol_tok)]
                if str(host_tok) in hyb_ctx.get("curved_solids", {}):
                    fam = fam.replace("circumscribed_sphere_", "curved_inscribed_sphere_", 1)
                    c_args = {"curved_solid": host_tok, "solid_ref": host_tok}
                else:
                    fam = fam.replace("circumscribed_sphere_", "inscribed_sphere_", 1)
                    c_args = {"solid": host_tok}
            elif sol_tok is not None and str(sol_tok) in sphere_hosts:
                host_tok = sphere_hosts[str(sol_tok)]
                if str(host_tok) in hyb_ctx.get("curved_solids", {}):
                    fam = fam.replace("circumscribed_sphere_", "curved_circumscribed_sphere_", 1)
                    c_args = {"curved_solid": host_tok, "solid_ref": host_tok}
                else:
                    c_args = {"solid": host_tok}
            elif sol_tok is not None and str(sol_tok) in hyb_ctx.get("curved_solids", {}):
                if c["fn"] == "ask_surface_area":
                    fam = "curved_solid_surface_area"
                    c_args = {"solid_ref": str(sol_tok)}
                elif c["fn"] == "ask_curved_volume":
                    fam = "curved_solid_volume"
                    c_args = {"solid_ref": str(sol_tok)}
        ident = _identity(fam, c_args, hyb_ctx=hyb_ctx) if fam else None
        seg = (c.get("args") or {}).get("segment") if c["fn"] == "ask_length" and isinstance(c.get("args"), dict) else None
        if isinstance(seg, list) and len(seg) == 2:
            ends = [_label(x) for x in seg]
            for x, f in ((ends[0], ends[1]), (ends[1], ends[0])):
                if f in feet and feet[f][0] == x:
                    ident = _identity("distance_point_line", {"point": x, "line": feet[f][1]}, hyb_ctx=hyb_ctx)
        if ident is None:
            out["reason"] = f"UNMAPPED_HYBRID_GOAL:{c.get('fn')}"
            return out
        if ident in hyb:
            out["reason"] = "DUPLICATE_HYBRID_GOAL"
            return out
        hyb[ident] = (str(c.get("id")), hybrid_exact.get(str(c.get("id"))))
    def _is_pure_construction_goal(g: Any) -> bool:
        if not isinstance(g, dict):
            return False
        gk = g.get("goal_kind")
        if gk in (
            "construct_section",
            "construct_intersection_line",
            "construct_curved_section",
            "construct_sphere_plane_circle",
            "construct_point",
        ):
            return True
        if gk == "distance_skew_lines" and isinstance(g.get("operands"), dict) and g["operands"].get("construction_only"):
            return True
        return False

    if not hyb and planner_goals and all(_is_pure_construction_goal(g) for g in planner_goals):
        hyb_secs = [c for c in hybrid_calls if isinstance(c, dict) and c.get("fn") == "section"]
        hyb_ils = [c for c in hybrid_calls if isinstance(c, dict) and c.get("fn") == "intersection_line"]
        hyb_csecs = [c for c in hybrid_calls if isinstance(c, dict) and c.get("fn") == "curved_section"]
        hyb_cps = [c for c in hybrid_calls if isinstance(c, dict) and c.get("fn") == "common_perpendicular"]
        n_sec_goals = sum(1 for g in planner_goals if g["goal_kind"] == "construct_section")
        n_il_goals = sum(1 for g in planner_goals if g["goal_kind"] == "construct_intersection_line")
        n_csec_goals = sum(
            1 for g in planner_goals if g["goal_kind"] in ("construct_curved_section", "construct_sphere_plane_circle")
        )
        n_cp_goals = sum(1 for g in planner_goals if g["goal_kind"] == "distance_skew_lines")
        if (
            len(hyb_secs) != n_sec_goals
            or len(hyb_ils) != n_il_goals
            or len(hyb_csecs) != n_csec_goals
            or (n_cp_goals > 0 and len(hyb_cps) != n_cp_goals)
        ):
            out["reason"] = "GOAL_SETS_DIFFER"
            return out
        used_secs: set[int] = set()
        used_ils: set[int] = set()
        used_csecs: set[int] = set()
        used_cps: set[int] = set()
        curved_solids = (hyb_ctx or {}).get("curved_solids") or {}
        known_hyb_pts: set[str] = set()
        for c in hybrid_calls:
            if not isinstance(c, dict):
                continue
            ca = c.get("args") if isinstance(c.get("args"), dict) else {}
            if isinstance(ca.get("apex"), str):
                known_hyb_pts.add(str(ca["apex"]))
            for k_list in ("base", "top", "top_vertices"):
                for v in ca.get(k_list) or ():
                    if isinstance(v, str):
                        known_hyb_pts.add(v)
            for k_pt in ("point", "image", "at"):
                if isinstance(ca.get(k_pt), str):
                    known_hyb_pts.add(str(ca[k_pt]))
        if isinstance(hybrid_points, dict):
            known_hyb_pts.update(str(k) for k in hybrid_points)
        for g in planner_goals:
            gk = g["goal_kind"]
            ex = g.get("exact")
            ops = g.get("operands") if isinstance(g.get("operands"), dict) else {}
            if gk == "construct_point":
                tid = str(ops.get("target_object_id") or "")
                xyz = ex.get("xyz") if isinstance(ex, dict) else None
                if (
                    not tid
                    or not isinstance(ex, dict)
                    or ex.get("kind") != "point"
                    or not isinstance(xyz, list)
                    or len(xyz) != 3
                ):
                    out["reason"] = "SIMULATION_ONLY_WITNESS_MISSING"
                    return out
                if tid not in known_hyb_pts:
                    out["reason"] = "GOAL_SETS_DIFFER"
                    return out
                if isinstance(hybrid_points, dict) and tid in hybrid_points:
                    h_pt = hybrid_points[tid]
                    h_xyz = [str(c) for c in h_pt]
                    if h_xyz != [str(c) for c in xyz]:
                        out["verdict"] = NOT_EQUIVALENT
                        out["reason"] = f"POINT_COORDINATES_DIFFER:{tid}"
                        out["per_goal"].append({"hybrid_goal": tid, "family": gk, "verdict": NOT_EQUIVALENT, "reason": out["reason"]})
                        return out
                out["per_goal"].append({"hybrid_goal": tid, "family": gk, "verdict": EQUIVALENT, "reason": "SIMULATION_ONLY_WITNESS_MATCHED"})
                continue
            if gk == "distance_skew_lines":
                if not isinstance(ex, dict) or ex.get("kind") != "common_perpendicular" or not ex.get("segment_key"):
                    out["reason"] = "SIMULATION_ONLY_WITNESS_MISSING"
                    return out
                l_pair = tuple(sorted((_canon_operand(ops.get("line1")), _canon_operand(ops.get("line2")))))
                idx = next(
                    (
                        i
                        for i, hc in enumerate(hyb_cps)
                        if i not in used_cps
                        and tuple(sorted((_canon_operand((hc.get("args") or {}).get("line1")), _canon_operand((hc.get("args") or {}).get("line2"))))) == l_pair
                    ),
                    None,
                )
                if idx is None:
                    out["reason"] = "GOAL_SETS_DIFFER"
                    return out
                used_cps.add(idx)
                out["per_goal"].append({"hybrid_goal": str(hyb_cps[idx].get("id")), "family": "common_perpendicular", "verdict": EQUIVALENT, "reason": "SIMULATION_ONLY_WITNESS_MATCHED"})
                continue
            if gk in ("construct_section", "construct_intersection_line"):
                if not isinstance(ex, dict) or ex.get("kind") != ("section" if gk == "construct_section" else "intersection_line"):
                    out["reason"] = "SIMULATION_ONLY_WITNESS_MISSING"
                    return out
                if gk == "construct_section":
                    if int(ex.get("vertex_count") or 0) < 3:
                        out["reason"] = "SIMULATION_ONLY_SECTION_DEGENERATE"
                        return out
                    pg_sec_id = _canon_section_identity(
                        plane_raw=ops.get("plane"),
                        plane_prov=ops.get("plane_provenance"),
                        solid_raw=ops.get("solid"),
                        hyb_ctx=hyb_ctx,
                    )
                    if pg_sec_id is None:
                        out["reason"] = "SIMULATION_ONLY_SECTION_PROVENANCE_MISSING"
                        return out
                    idx = next(
                        (
                            i for i, hc in enumerate(hyb_secs)
                            if i not in used_secs
                            and _canon_section_identity(
                                plane_raw=(hc.get("args") or {}).get("plane"),
                                solid_raw=(hc.get("args") or {}).get("solid"),
                                hyb_ctx=hyb_ctx,
                            ) == pg_sec_id
                        ),
                        None,
                    )
                    if idx is None:
                        out["reason"] = "GOAL_SETS_DIFFER"
                        return out
                    used_secs.add(idx)
                    out["per_goal"].append({"hybrid_goal": str(hyb_secs[idx].get("id")), "family": gk, "verdict": EQUIVALENT, "reason": "SIMULATION_ONLY_WITNESS_MATCHED"})
                else:
                    if not ex.get("line_key"):
                        out["reason"] = "SIMULATION_ONLY_INTERSECTION_MISSING"
                        return out
                    p_pair = tuple(sorted((_canon_operand(ops.get("plane1")), _canon_operand(ops.get("plane2")))))
                    idx = next(
                        (
                            i for i, hc in enumerate(hyb_ils)
                            if i not in used_ils
                            and tuple(sorted((_canon_operand((hc.get("args") or {}).get("plane1")), _canon_operand((hc.get("args") or {}).get("plane2"))))) == p_pair
                        ),
                        None,
                    )
                    if idx is None:
                        out["reason"] = "GOAL_SETS_DIFFER"
                        return out
                    used_ils.add(idx)
                    out["per_goal"].append({"hybrid_goal": str(hyb_ils[idx].get("id")), "family": gk, "verdict": EQUIVALENT, "reason": "SIMULATION_ONLY_WITNESS_MATCHED"})
            else:
                expected_kinds = ("curved_section3",) if gk == "construct_curved_section" else ("circle3", "sphere_plane_circle", "curved_section3")
                if not isinstance(ex, dict) or ex.get("kind") not in expected_kinds:
                    out["reason"] = "SIMULATION_ONLY_WITNESS_MISSING"
                    return out
                if gk == "construct_curved_section" and not ex.get("section_type"):
                    out["reason"] = "SIMULATION_ONLY_WITNESS_MISSING"
                    return out
                op_sec = str(ops.get("section_id") or "")
                op_kind = str(ops.get("section_kind") or "")
                op_pl = str(ops.get("plane") or "")

                def _csec_matches(hc: dict[str, Any]) -> bool:
                    hc_args = hc.get("args") or {}
                    hc_sec = str(hc_args.get("section") or hc.get("id") or "")
                    hc_kind = str(hc_args.get("kind") or "")
                    hc_pl_raw = str(hc_args.get("plane") or "")
                    if op_sec and hc_sec and op_sec != hc_sec:
                        return False
                    if op_kind and hc_kind and op_kind != hc_kind:
                        return False
                    if hc_pl_raw and op_pl not in (f"pl_{hc_pl_raw}", hc_pl_raw):
                        return False
                    if gk == "construct_curved_section" and (op_kind == "axial_section" or hc_kind == "axial_section"):
                        cs = curved_solids.get(str(hc_args.get("solid") or ""))
                        if cs is None and len(curved_solids) == 1:
                            cs = next(iter(curved_solids.values()))
                        if isinstance(cs, dict):
                            req_sub = _AXIAL_SECTION_REQUIRED_SUBSTR.get(str(cs.get("kind") or ""))
                            if req_sub and req_sub not in str(ex.get("section_type") or "").lower():
                                return False
                    return True

                idx = next((i for i, hc in enumerate(hyb_csecs) if i not in used_csecs and _csec_matches(hc)), None)
                if idx is None:
                    out["reason"] = "GOAL_SETS_DIFFER"
                    return out
                used_csecs.add(idx)
                out["per_goal"].append({"hybrid_goal": str(hyb_csecs[idx].get("id")), "family": gk, "verdict": EQUIVALENT, "reason": "SIMULATION_ONLY_WITNESS_MATCHED"})
        out["verdict"] = EQUIVALENT
        out["reason"] = "SIMULATION_ONLY_WITNESS_MATCHED"
        return out
    seen: set[Any] = set()
    verdicts = []
    for g in planner_goals:
        kind = g.get("goal_kind") if isinstance(g, dict) else None
        ops = g.get("operands") if isinstance(g, dict) else None
        ident = _identity(PLANNER_TO_FAMILY.get(kind, kind), ops, hyb_ctx=hyb_ctx) if isinstance(kind, str) else None
        if ident is not None and ident not in hyb and kind in ("segment_length", "point_distance") and isinstance(ops, dict):
            pa, pb = _label(ops.get("a")), _label(ops.get("b"))
            if pa and pb:
                for x, f in ((pa, pb), (pb, pa)):
                    if f in feet and feet[f][0] == x:
                        alt = _identity("distance_point_line", {"point": x, "line": feet[f][1]}, hyb_ctx=hyb_ctx)
                        if alt in hyb:
                            ident = alt
                            break
        if ident is None or ident in seen or ident not in hyb:
            out["reason"] = "PLANNER_GOAL_NOT_MATCHED" if ident not in seen else "DUPLICATE_PLANNER_GOAL"
            return out
        seen.add(ident)
        qid, h_exact = hyb[ident]
        v, why = _compare_values(ident[0], h_exact, g.get("exact"))
        out["per_goal"].append({"hybrid_goal": qid, "family": ident[0], "verdict": v, "reason": why})
        verdicts.append(v)
    if seen != set(hyb) or not verdicts:
        out["reason"] = "GOAL_SETS_DIFFER"
        return out
    out["verdict"] = NOT_EQUIVALENT if NOT_EQUIVALENT in verdicts else UNKNOWN if UNKNOWN in verdicts else EQUIVALENT
    out["reason"] = next((p["reason"] for p in out["per_goal"] if p["verdict"] == out["verdict"]), None)
    return out
