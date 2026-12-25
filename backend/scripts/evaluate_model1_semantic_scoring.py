"""4-tier Model 1 semantic evaluation & entailment scorer.

Tiers reported:
  1. Strict explicit relation P/R/F1 & exact payload match rate
  2. Entailed/equivalent relation P/R/F1 & entailed payload match rate
     (deterministic algebraic/geometric entailment from solid/base facts;
      never waives ungrounded/wrong values or hallucinated relations)
  3. Raw SLM Source Gate pass rate (`bridge_v2 + planner + registry.kiem_nguon`)
  4. End-to-end Exact Kernel SERVED + oracle exactness (`run_hybrid_offline`)
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import re
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ai.hybrid_offline import ReplayExtractor, hybrid_offline_policy, run_hybrid_offline  # noqa: E402
from app.ai.local_slm_extractor import run_local_slm_extraction  # noqa: E402
from app.simulation.geometry_functions import planner, registry  # noqa: E402
from app.simulation.geometry_functions.registry import TuChoi  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next import parse_typed_fact_next_v2  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402
from scripts.build_local_first_acceptance_manifest import eval_answer_numeric  # noqa: E402
from scripts.slm_math_evaluator_v2 import compare_math_expressions  # noqa: E402


def _eval_answer_numeric_with_cos2(expr: str) -> float:
    s = str(expr or "").strip()
    if s.startswith("cos²="):
        c2 = min(1.0, max(0.0, float(eval_answer_numeric(s[len("cos²=") :].strip()))))
        return math.degrees(math.acos(math.sqrt(c2)))
    if s.startswith("cos^2="):
        c2 = min(1.0, max(0.0, float(eval_answer_numeric(s[len("cos^2=") :].strip()))))
        return math.degrees(math.acos(math.sqrt(c2)))
    return eval_answer_numeric(s)


def _check_positive_oracle(
    answers: dict[str, Any],
    *,
    numeric_target: float | list[float] | None = None,
    exact_oracles: list[str] | None = None,
) -> tuple[bool, str | None]:
    vals = [str(answers[k]) for k in sorted(answers or {})]
    if not vals:
        return False, "EMPTY_ANSWERS"
    if numeric_target is not None:
        targets = numeric_target if isinstance(numeric_target, list) else [numeric_target]
        if len(vals) < len(targets):
            return False, f"FEWER_ANSWERS:{len(vals)}<{len(targets)}"
        for i, tgt in enumerate(targets):
            matched = False
            for obs in vals:
                try:
                    if math.isclose(_eval_answer_numeric_with_cos2(obs), float(tgt), rel_tol=1e-5, abs_tol=1e-7):
                        matched = True
                        break
                except Exception:
                    continue
            if not matched:
                return False, f"NUMERIC_MISMATCH:idx={i}:obs={vals}:exp={targets}"
        return True, None
    if exact_oracles:
        for exp in exact_oracles:
            if not any(compare_math_expressions(obs, exp).matched is True for obs in vals):
                return False, f"EXPR_MISMATCH:obs={vals}:exp={exact_oracles}"
        return True, None
    return True, None

_SQRT_UNICODE_RE = re.compile(r"√\s*(\d+)")
_CUBE_TEXT_RE = re.compile(r"lập\s+phương", re.IGNORECASE | re.UNICODE)
_REGTET_TEXT_RE = re.compile(r"tứ\s+diện\s+đều", re.IGNORECASE | re.UNICODE)
_REG_PYR_TEXT_RE = re.compile(r"chóp\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều", re.IGNORECASE | re.UNICODE)


def _norm_pt(val: Any) -> str:
    return str(val or "").strip().upper()


def _norm_pts(vals: Any) -> tuple[str, ...]:
    if not isinstance(vals, (list, tuple)):
        return ()
    return tuple(_norm_pt(v) for v in vals if str(v or "").strip())


def _canon_seg(vals: Any) -> tuple[str, ...]:
    pts = _norm_pts(vals)
    return tuple(sorted(pts)) if len(pts) == 2 else pts


def _canon_plane(vals: Any) -> tuple[str, ...]:
    return tuple(sorted(set(_norm_pts(vals))))


def _canon_cycle(vals: Any) -> tuple[str, ...]:
    pts = list(_norm_pts(vals))
    if len(pts) < 3:
        return tuple(pts)
    rots: list[tuple[str, ...]] = []
    n = len(pts)
    for rev in (pts, list(reversed(pts))):
        for i in range(n):
            rots.append(tuple(rev[i:] + rev[:i]))
    return min(rots)


def _norm_qty(val: Any) -> str:
    s = str(val or "").strip()
    if not s:
        return ""
    s = s.replace(" ", "").lower()
    s = s.replace("°", "")
    s = _SQRT_UNICODE_RE.sub(r"sqrt(\1)", s)
    return s


def _solid_vertex_set(notation: str) -> tuple[str, ...]:
    raw = str(notation or "").strip()
    if "." in raw:
        left, right = raw.split(".", 1)
        pts = _extract_point_tokens(left) + _extract_point_tokens(right)
    else:
        pts = _extract_point_tokens(raw)
    return tuple(sorted(set(pts)))


_PT_TOK_RE = re.compile(r"[A-Z][0-9']*'*")


def _extract_point_tokens(s: str) -> list[str]:
    return [m.group(0).upper() for m in _PT_TOK_RE.finditer(str(s or "").upper())]


def canonicalize_atom(
    kind: str,
    args: dict[str, Any],
    *,
    bucket: str = "premise",
    solid_map: dict[str, str] | None = None,
) -> tuple[str, str, Any]:
    k = str(kind or "").strip().lower()
    a = dict(args or {})

    if bucket == "goal":
        gtype = str(a.get("goal_type") or k).strip().lower()
        tgt = a.get("target") if isinstance(a.get("target"), dict) else a
        if gtype == "volume":
            sid_ref = str(tgt.get("solid_id") or a.get("solid_id") or "")
            mapped = (solid_map or {}).get(sid_ref, "")
            if not mapped and solid_map and len(solid_map) == 1:
                mapped = next(iter(solid_map.values()))
            solid = str(tgt.get("solid") or tgt.get("target") or a.get("solid") or mapped or "")
            vset = _solid_vertex_set(solid)
            return ("goal", "volume", vset or solid.upper())
        if gtype == "distance":
            if "point" in tgt and "plane" in tgt:
                return ("goal", "distance_pt_plane", (_norm_pt(tgt["point"]), _canon_plane(tgt["plane"])))
            if "point" in tgt and "line" in tgt:
                return ("goal", "distance_pt_line", (_norm_pt(tgt["point"]), _canon_seg(tgt["line"])))
            if "line1" in tgt and "line2" in tgt:
                p = tuple(sorted([_canon_seg(tgt["line1"]), _canon_seg(tgt["line2"])]))
                return ("goal", "distance_line_line", p)
            if "line" in tgt and "plane" in tgt:
                return ("goal", "distance_line_plane", (_canon_seg(tgt["line"]), _canon_plane(tgt["plane"])))
        if gtype in ("line_plane_angle", "angle_line_plane"):
            return ("goal", "line_plane_angle", (_canon_seg(tgt.get("line")), _canon_plane(tgt.get("plane"))))
        if gtype in ("plane_plane_angle", "angle_plane_plane"):
            planes = tuple(sorted([_canon_plane(tgt.get("plane1")), _canon_plane(tgt.get("plane2"))]))
            return ("goal", "plane_plane_angle", planes)
        if gtype in ("line_line_angle", "angle_line_line"):
            lines = tuple(sorted([_canon_seg(tgt.get("line1")), _canon_seg(tgt.get("line2"))]))
            return ("goal", "line_line_angle", lines)
        if gtype == "dihedral_angle":
            sides = tuple(sorted([_norm_pt(tgt.get("point_a")), _norm_pt(tgt.get("point_b"))]))
            return ("goal", "dihedral_angle", (sides, _canon_seg(tgt.get("edge"))))
        if gtype in ("segment_length", "length"):
            return ("goal", "segment_length", _canon_seg(tgt.get("segment")))
        if gtype in ("face_area", "area"):
            return ("goal", "face_area", _canon_plane(tgt.get("polygon") or tgt.get("face")))
        return ("goal", gtype, json.dumps(tgt, sort_keys=True, ensure_ascii=False))

    # Premises / relations
    if k == "regular_polygon":
        verts = _canon_cycle(a.get("vertices"))
        side = _norm_qty(a.get("side"))
        return ("rel", "regular_polygon", (verts, side))
    if k in ("rectangle", "square", "rhombus", "parallelogram", "trapezoid", "triangle", "right_triangle", "isosceles_triangle", "equilateral_triangle", "isosceles_right_triangle"):
        verts = _canon_cycle(a.get("vertices")) if len(_norm_pts(a.get("vertices"))) >= 3 else _canon_plane(a.get("vertices"))
        extras = tuple(sorted((ek, _norm_qty(ev) if ek in ("side", "value", "ab", "bc") else str(ev)) for ek, ev in a.items() if ek != "vertices"))
        return ("rel", k, (verts, extras))
    if k == "right_prism":
        return ("rel", "right_prism", (_canon_cycle(a.get("base")), _canon_cycle(a.get("top"))))
    if k == "box":
        return ("rel", "box", (_canon_cycle(a.get("base")), _canon_cycle(a.get("top")), tuple(sorted((ek, _norm_qty(ev)) for ek, ev in a.items() if ek not in ("base", "top")))))
    if k == "regular_pyramid":
        return ("rel", "regular_pyramid", (_norm_pt(a.get("apex")), _canon_cycle(a.get("base"))))
    if k == "segment_length":
        return ("rel", "segment_length", (_canon_seg(a.get("segment")), _norm_qty(a.get("value"))))
    if k == "equal_length":
        pair = tuple(sorted([_canon_seg(a.get("segment_a")), _canon_seg(a.get("segment_b"))]))
        return ("rel", "equal_length", pair)
    if k == "perpendicular_line_plane":
        return ("rel", "perpendicular_line_plane", (_canon_seg(a.get("line")), _canon_plane(a.get("plane"))))
    if k == "face_perpendicular_base":
        return ("rel", "face_perpendicular_base", (_canon_plane(a.get("face")), _canon_plane(a.get("base"))))
    if k == "perpendicular_lines":
        pair = tuple(sorted([_canon_seg(a.get("line1") or a.get("segment_a")), _canon_seg(a.get("line2") or a.get("segment_b"))]))
        return ("rel", "perpendicular_lines", pair)
    if k == "parallel_lines":
        pair = tuple(sorted([_canon_seg(a.get("line1") or a.get("segment_a")), _canon_seg(a.get("line2") or a.get("segment_b"))]))
        return ("rel", "parallel_lines", pair)
    if k == "right_angle":
        rays = tuple(sorted(_norm_pts(a.get("rays") or [])))
        return ("rel", "right_angle", (_norm_pt(a.get("vertex")), rays))
    if k == "line_plane_angle":
        return ("rel", "line_plane_angle", (_canon_seg(a.get("line")), _canon_plane(a.get("plane")), _norm_qty(a.get("value"))))
    if k == "plane_plane_angle":
        planes = tuple(sorted([_canon_plane(a.get("plane1")), _canon_plane(a.get("plane2"))]))
        return ("rel", "plane_plane_angle", (planes, _norm_qty(a.get("value"))))
    if k == "dihedral_angle":
        sides = tuple(sorted([_norm_pt(a.get("point_a")), _norm_pt(a.get("point_b"))]))
        return ("rel", "dihedral_angle", (sides, _canon_seg(a.get("edge")), _norm_qty(a.get("value"))))
    if k == "line_line_angle":
        lines = tuple(sorted([_canon_seg(a.get("line1")), _canon_seg(a.get("line2"))]))
        return ("rel", "line_line_angle", (lines, _norm_qty(a.get("value"))))
    if k == "vertex_angle":
        rays = tuple(sorted(_norm_pts(a.get("rays") or [])))
        return ("rel", "vertex_angle", (_norm_pt(a.get("vertex")), rays, _norm_qty(a.get("value"))))
    if k == "midpoint":
        seg = _canon_seg(a.get("segment"))
        pt = _norm_pt(a.get("point"))
        return ("rel", "midpoint", (pt, seg))
    if k == "centroid":
        poly = _canon_plane(a.get("triangle") or a.get("polygon") or a.get("vertices"))
        return ("rel", "centroid", (_norm_pt(a.get("point")), poly))
    if k == "height":
        return ("rel", "height", (_norm_qty(a.get("value")),))
    if k == "face_area":
        return ("rel", "face_area", (_canon_plane(a.get("polygon")), _norm_qty(a.get("value"))))
    if k == "solid_volume":
        return ("rel", "solid_volume", (_norm_qty(a.get("value")),))
    return ("rel", k, json.dumps(a, sort_keys=True, ensure_ascii=False))


def extract_atoms_from_gold_item(item: dict[str, Any]) -> tuple[list[tuple[str, str, Any]], list[dict[str, Any]]]:
    """Extract canonical atomic facts from either IP3-gold or TypedFactNext-v2 item."""
    atoms: list[tuple[str, str, Any]] = []
    raw_facts: list[dict[str, Any]] = []

    if "explicit_premises" in item:
        for p in item.get("explicit_premises") or ():
            raw_facts.append({"bucket": "premise", "kind": p.get("kind"), "args": p.get("args") or {}})
            atoms.append(canonicalize_atom(p.get("kind", ""), p.get("args") or {}, bucket="premise"))
        for g in item.get("goals") or ():
            raw_facts.append({"bucket": "goal", "kind": g.get("goal_type"), "args": g})
            atoms.append(canonicalize_atom(g.get("goal_type", ""), g, bucket="goal"))
    elif "gold_typed_facts" in item and isinstance(item["gold_typed_facts"], dict):
        return extract_atoms_from_payload(item["gold_typed_facts"])
    else:
        return extract_atoms_from_payload(item)

    # Dedup preserving order
    return list(dict.fromkeys(atoms)), raw_facts


def extract_atoms_from_payload(payload: dict[str, Any]) -> tuple[list[tuple[str, str, Any]], list[dict[str, Any]]]:
    atoms: list[tuple[str, str, Any]] = []
    raw_facts: list[dict[str, Any]] = []
    solid_map: dict[str, str] = {}
    for s in payload.get("solids") or ():
        if isinstance(s, dict) and s.get("solid_id") and s.get("notation"):
            solid_map[str(s["solid_id"])] = str(s["notation"])
    for key in ("premises", "relations"):
        for p in payload.get(key) or ():
            if not isinstance(p, dict):
                continue
            raw_facts.append({"bucket": "premise", "kind": p.get("kind"), "args": p.get("args") or {}})
            atoms.append(canonicalize_atom(p.get("kind", ""), p.get("args") or {}, bucket="premise", solid_map=solid_map))
    for mg in payload.get("math_goals") or ():
        if not isinstance(mg, dict):
            continue
        raw_facts.append({"bucket": "goal", "kind": mg.get("goal_type"), "args": mg})
        atoms.append(canonicalize_atom(mg.get("goal_type", ""), mg, bucket="goal", solid_map=solid_map))
    if not (payload.get("math_goals") or ()) and (payload.get("simulation_goals") or ()):
        for sg in payload.get("simulation_goals") or ():
            if isinstance(sg, dict):
                atoms.append(("goal", "construct_object", str(sg.get("kind") or "construct_object")))
    return list(dict.fromkeys(atoms)), raw_facts


def build_entailed_closure(
    gold_item: dict[str, Any],
    gold_atoms: list[tuple[str, str, Any]],
) -> tuple[set[tuple[str, str, Any]], list[set[tuple[str, str, Any]]]]:
    """Build deterministic geometric/algebraic entailment closure from gold facts ONLY.

    Returns:
      - allowed_pred_atoms: every predicted atom that is either gold or deterministically
        entailed by the gold specification (never waives unrelated/wrong values!).
      - gold_equivalence_groups: for each gold atom, the set of accepted atoms that
        equivalently express or entail-satisfy that gold atom for recall scoring.
    """
    problem_text = str(gold_item.get("original_input") or gold_item.get("problem_text") or "")
    derived_list = list(gold_item.get("derived_premises") or ())

    allowed: set[tuple[str, str, Any]] = set(gold_atoms)
    eq_groups: list[set[tuple[str, str, Any]]] = [{a} for a in gold_atoms]

    # Collect raw geometric descriptors from gold_atoms
    seg_lengths: dict[tuple[str, str], str] = {}
    reg_polys: list[tuple[tuple[str, ...], str]] = []
    right_prisms: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    boxes: list[tuple[tuple[str, ...], tuple[str, ...]]] = []
    reg_pyrs: list[tuple[str, tuple[str, ...]]] = []
    rect_polys: list[tuple[str, ...]] = []

    raw_facts_list: list[dict[str, Any]] = []
    if "explicit_premises" in gold_item:
        raw_facts_list = list(gold_item.get("explicit_premises") or ())
    elif isinstance(gold_item.get("gold_typed_facts"), dict):
        raw_facts_list = list(gold_item["gold_typed_facts"].get("premises") or ()) + list(
            gold_item["gold_typed_facts"].get("relations") or ()
        )
    else:
        raw_facts_list = list(gold_item.get("premises") or ()) + list(gold_item.get("relations") or ())

    for p in raw_facts_list:
        if not isinstance(p, dict):
            continue
        k = str(p.get("kind") or "").lower()
        a = p.get("args") or {}
        if k == "segment_length":
            s = _canon_seg(a.get("segment"))
            v = _norm_qty(a.get("value"))
            if len(s) == 2 and v:
                seg_lengths[(s[0], s[1])] = v
        elif k == "regular_polygon":
            v = tuple(_norm_pts(a.get("vertices")))
            if len(v) >= 3:
                reg_polys.append((v, _norm_qty(a.get("side"))))
        elif k == "right_prism":
            b = tuple(_norm_pts(a.get("base")))
            t = tuple(_norm_pts(a.get("top")))
            if len(b) >= 3 and len(b) == len(t):
                right_prisms.append((b, t))
        elif k == "box":
            b = tuple(_norm_pts(a.get("base")))
            t = tuple(_norm_pts(a.get("top")))
            if len(b) >= 3 and len(b) == len(t):
                boxes.append((b, t))
        elif k == "regular_pyramid":
            apex = _norm_pt(a.get("apex"))
            b = tuple(_norm_pts(a.get("base")))
            if apex and len(b) >= 3:
                reg_pyrs.append((apex, b))
        elif k == "rectangle":
            v = tuple(_norm_pts(a.get("vertices")))
            if len(v) == 4:
                rect_polys.append(v)

    # Derived optional premises explicitly registered in gold item
    for dp in derived_list:
        if not isinstance(dp, dict):
            continue
        dk = str(dp.get("kind") or "")
        if dk == "segment_length_optional_derived":
            allowed.add(canonicalize_atom("segment_length", dp.get("args") or {}, bucket="premise"))

    # Regular polygon entailments
    for verts, side in list(reg_polys):
        n = len(verts)
        poly_sides = [_canon_seg([verts[i], verts[(i + 1) % n]]) for i in range(n)]
        inferred_side = side
        if not inferred_side:
            for ps in poly_sides:
                if ps in seg_lengths:
                    inferred_side = seg_lengths[ps]
                    break
        if inferred_side:
            allowed.add(("rel", "regular_polygon", (_canon_cycle(verts), inferred_side)))
            allowed.add(("rel", "regular_polygon", (_canon_cycle(verts), "")))
            for ps in poly_sides:
                allowed.add(("rel", "segment_length", (ps, inferred_side)))
                seg_lengths[(ps[0], ps[1])] = inferred_side
        for s1, s2 in itertools.combinations(poly_sides, 2):
            allowed.add(("rel", "equal_length", tuple(sorted([s1, s2]))))
        if n == 4:
            allowed.add(("rel", "rectangle", (_canon_cycle(verts), ())))
            for i in range(n):
                prev_v = verts[(i - 1) % n]
                curr_v = verts[i]
                next_v = verts[(i + 1) % n]
                allowed.add(("rel", "right_angle", (curr_v, tuple(sorted([prev_v, next_v])))))
                allowed.add(("rel", "perpendicular_lines", tuple(sorted([_canon_seg([prev_v, curr_v]), _canon_seg([curr_v, next_v])]))))

    # Rectangle entailments
    for verts in rect_polys:
        for i in range(4):
            prev_v, curr_v, next_v = verts[(i - 1) % 4], verts[i], verts[(i + 1) % 4]
            allowed.add(("rel", "right_angle", (curr_v, tuple(sorted([prev_v, next_v])))))
            allowed.add(("rel", "perpendicular_lines", tuple(sorted([_canon_seg([prev_v, curr_v]), _canon_seg([curr_v, next_v])]))))
        opp_a = (_canon_seg([verts[0], verts[1]]), _canon_seg([verts[2], verts[3]]))
        opp_b = (_canon_seg([verts[1], verts[2]]), _canon_seg([verts[3], verts[0]]))
        for sa, sb in (opp_a, opp_b):
            allowed.add(("rel", "equal_length", tuple(sorted([sa, sb]))))
            allowed.add(("rel", "parallel_lines", tuple(sorted([sa, sb]))))
            val = seg_lengths.get(sa) or seg_lengths.get(sb)
            if val:
                allowed.add(("rel", "segment_length", (sa, val)))
                allowed.add(("rel", "segment_length", (sb, val)))

    # Right prism + Cube entailments
    is_cube = bool(
        _CUBE_TEXT_RE.search(problem_text)
        or any(str(dp.get("kind") or "") == "entailed_right_prism_cube_side_or_perp" for dp in derived_list if isinstance(dp, dict))
    )
    for base, top in right_prisms + boxes:
        lat_edges = [_canon_seg([b, t]) for b, t in zip(base, top)]
        for le in lat_edges:
            allowed.add(("rel", "perpendicular_line_plane", (le, _canon_plane(base))))
            allowed.add(("rel", "perpendicular_line_plane", (le, _canon_plane(top))))
        for l1, l2 in itertools.combinations(lat_edges, 2):
            allowed.add(("rel", "equal_length", tuple(sorted([l1, l2]))))
            allowed.add(("rel", "parallel_lines", tuple(sorted([l1, l2]))))
        lat_val = next((seg_lengths[le] for le in lat_edges if le in seg_lengths), "")
        if lat_val:
            for le in lat_edges:
                allowed.add(("rel", "segment_length", (le, lat_val)))
            allowed.add(("rel", "height", (lat_val,)))

        # Propagate regular_polygon / rectangle from base to top
        if any(_canon_cycle(rp[0]) == _canon_cycle(base) for rp in reg_polys):
            side_b = next((rp[1] for rp in reg_polys if _canon_cycle(rp[0]) == _canon_cycle(base)), "")
            allowed.add(("rel", "regular_polygon", (_canon_cycle(top), side_b)))
            if side_b:
                allowed.add(("rel", "regular_polygon", (_canon_cycle(top), "")))

        if is_cube and len(base) == 4:
            # Equivalence between right_prism(B,T) <-> box(B,T) and all 12 cube edges
            allowed.add(("rel", "right_prism", (_canon_cycle(base), _canon_cycle(top))))
            allowed.add(("rel", "box", (_canon_cycle(base), _canon_cycle(top), ())))
            cube_edge_val = ""
            all_edges = (
                [_canon_seg([base[i], base[(i + 1) % 4]]) for i in range(4)]
                + [_canon_seg([top[i], top[(i + 1) % 4]]) for i in range(4)]
                + lat_edges
            )
            for ce in all_edges:
                if ce in seg_lengths:
                    cube_edge_val = seg_lengths[ce]
                    break
            if not cube_edge_val:
                for _, rp_side in reg_polys:
                    if rp_side:
                        cube_edge_val = rp_side
                        break
            if cube_edge_val:
                for ce in all_edges:
                    allowed.add(("rel", "segment_length", (ce, cube_edge_val)))
                for poly in (base, top):
                    allowed.add(("rel", "regular_polygon", (_canon_cycle(poly), cube_edge_val)))
                    allowed.add(("rel", "regular_polygon", (_canon_cycle(poly), "")))
                    allowed.add(("rel", "rectangle", (_canon_cycle(poly), ())))
                allowed.add(("rel", "height", (cube_edge_val,)))
            for e1, e2 in itertools.combinations(all_edges, 2):
                allowed.add(("rel", "equal_length", tuple(sorted([e1, e2]))))
            # Bind cube equivalence for gold right_prism / regular_polygon recall
            for idx, ga in enumerate(gold_atoms):
                if ga[1] == "right_prism":
                    eq_groups[idx].add(("rel", "box", (_canon_cycle(base), _canon_cycle(top), ())))
                elif ga[1] == "regular_polygon" and cube_edge_val:
                    eq_groups[idx].add(("rel", "regular_polygon", (_canon_cycle(base), cube_edge_val)))
                    eq_groups[idx].add(("rel", "regular_polygon", (_canon_cycle(base), "")))

    # Regular pyramid entailments
    for apex, base in reg_pyrs:
        allowed.add(("rel", "regular_polygon", (_canon_cycle(base), "")))
        for _, rp_side in reg_polys:
            if rp_side:
                allowed.add(("rel", "regular_polygon", (_canon_cycle(base), rp_side)))
        lat_edges = [_canon_seg([apex, v]) for v in base]
        for l1, l2 in itertools.combinations(lat_edges, 2):
            allowed.add(("rel", "equal_length", tuple(sorted([l1, l2]))))
        lat_val = next((seg_lengths[le] for le in lat_edges if le in seg_lengths), "")
        if lat_val:
            for le in lat_edges:
                allowed.add(("rel", "segment_length", (le, lat_val)))

    # Regular tetrahedron entailments
    if _REGTET_TEXT_RE.search(problem_text) and seg_lengths:
        all_pts = sorted({p for seg in seg_lengths for p in seg} | {p for rp in reg_polys for p in rp[0]})
        if len(all_pts) == 4:
            val = next(iter(seg_lengths.values()))
            for u, v in itertools.combinations(all_pts, 2):
                allowed.add(("rel", "segment_length", ((u, v), val)))
            for idx_apex in range(4):
                ap = all_pts[idx_apex]
                bs = tuple(p for j, p in enumerate(all_pts) if j != idx_apex)
                allowed.add(("rel", "regular_pyramid", (ap, _canon_cycle(bs))))
                allowed.add(("rel", "regular_polygon", (_canon_cycle(bs), val)))
                allowed.add(("rel", "regular_polygon", (_canon_cycle(bs), "")))

    # Make sure regular_polygon(side) satisfies regular_polygon(without side) and vice versa if side lengths match
    for idx, ga in enumerate(gold_atoms):
        if ga[1] == "regular_polygon":
            verts_g, side_g = ga[2]
            if not side_g:
                # Try inferred side from seg_lengths
                for c_atom in allowed:
                    if c_atom[1] == "regular_polygon" and c_atom[2][0] == verts_g:
                        eq_groups[idx].add(c_atom)
            else:
                eq_groups[idx].add(("rel", "regular_polygon", (verts_g, "")))
                # If all sides appear via segment_length(s_i, side_g), recall is satisfied!
                # Handle via predicted set expansion below during scoring too.

    return allowed, eq_groups


def _expand_pred_for_recall(pred_set: set[tuple[str, str, Any]]) -> set[tuple[str, str, Any]]:
    """Expand predicted facts only by unambiguous syntactic self-projections (e.g. regular_polygon(V, s) -> segment_length sides + regular_polygon(V,''))."""
    out = set(pred_set)
    for atom in pred_set:
        if atom[0] == "rel" and atom[1] == "regular_polygon":
            verts, side = atom[2]
            out.add(("rel", "regular_polygon", (verts, "")))
            if side:
                for i in range(len(verts)):
                    out.add(("rel", "segment_length", (_canon_seg([verts[i], verts[(i + 1) % len(verts)]]), side)))
    return out


def check_raw_source_gate(norm_text: str, payload: dict[str, Any] | None) -> tuple[bool, str | None]:
    """Run Tier 3 official Source Gate (`parse_typed_fact_next_v2 + bridge_v2 + planner + registry.kiem_nguon`)."""
    if not isinstance(payload, dict):
        return False, "NO_PAYLOAD"
    try:
        spec = parse_typed_fact_next_v2(payload)
        bridged = bridge_v2(spec)
        plan = planner.lap_ke_hoach({"facts": bridged["facts"]}, norm_text)
        doc_quotes = tuple(
            q for g in (*plan.goals, *plan.negated) if g.get("call") for q in g["call"]["source"]["quotes"]
        )
        calls_t = registry.doc_ke_hoach({"calls": plan.calls})
        tok_pol = registry._CHINH_SACH_XUAT.set(bridged["bridge"].get("output_policies"))
        try:
            registry.kiem_nguon(calls_t, norm_text, tuple(plan.auxiliary), doc_quotes)
        finally:
            registry._CHINH_SACH_XUAT.reset(tok_pol)
        return True, None
    except TuChoi as exc:
        return False, str(exc.code)
    except Exception as exc:
        return False, f"SOURCE_GATE_EXC:{type(exc).__name__}"


def score_semantic_payload(gold_item: dict[str, Any], pred_payload: dict[str, Any] | None) -> dict[str, Any]:
    """Compute Tier 1 Strict and Tier 2 Entailed semantic F1 for a single case."""
    gold_atoms, _ = extract_atoms_from_gold_item(gold_item)
    gold_set = set(gold_atoms)
    if not isinstance(pred_payload, dict):
        return {
            "strict_precision": 0.0,
            "strict_recall": 0.0,
            "strict_f1": 0.0,
            "exact_payload_match": False,
            "entailed_precision": 0.0,
            "entailed_recall": 0.0,
            "entailed_f1": 0.0,
            "entailed_payload_match": False,
            "hallucinated_count": 0,
            "gold_count": len(gold_set),
            "pred_count": 0,
            "strict_tp": 0,
            "entailed_tp_prec": 0,
            "entailed_tp_rec": 0,
        }

    pred_atoms, _ = extract_atoms_from_payload(pred_payload)
    pred_set = set(pred_atoms)

    strict_tp = len(gold_set & pred_set)
    s_prec = strict_tp / len(pred_set) if pred_set else (1.0 if not gold_set else 0.0)
    s_rec = strict_tp / len(gold_set) if gold_set else (1.0 if not pred_set else 0.0)
    s_f1 = (2 * s_prec * s_rec / (s_prec + s_rec)) if (s_prec + s_rec) > 0 else 0.0

    allowed, eq_groups = build_entailed_closure(gold_item, gold_atoms)
    entailed_tp_prec = sum(1 for a in pred_set if a in allowed)
    hallucinated = [a for a in pred_set if a not in allowed]

    pred_expanded = _expand_pred_for_recall(pred_set)
    entailed_tp_rec = sum(1 for grp in eq_groups if bool(grp & pred_expanded))

    e_prec = entailed_tp_prec / len(pred_set) if pred_set else (1.0 if not gold_set else 0.0)
    e_rec = entailed_tp_rec / len(gold_atoms) if gold_atoms else (1.0 if not pred_set else 0.0)
    e_f1 = (2 * e_prec * e_rec / (e_prec + e_rec)) if (e_prec + e_rec) > 0 else 0.0

    return {
        "strict_precision": round(s_prec, 4),
        "strict_recall": round(s_rec, 4),
        "strict_f1": round(s_f1, 4),
        "exact_payload_match": bool(pred_set == gold_set),
        "entailed_precision": round(e_prec, 4),
        "entailed_recall": round(e_rec, 4),
        "entailed_f1": round(e_f1, 4),
        "entailed_payload_match": bool(entailed_tp_prec == len(pred_set) and entailed_tp_rec == len(gold_atoms)),
        "hallucinated_count": len(hallucinated),
        "hallucinated_atoms": [repr(x) for x in hallucinated],
        "gold_count": len(gold_set),
        "pred_count": len(pred_set),
        "strict_tp": strict_tp,
        "entailed_tp_prec": entailed_tp_prec,
        "entailed_tp_rec": entailed_tp_rec,
    }


def evaluate_ip3_41_isolation(
    *,
    closure_mode: str = "v9",
    normalizer_version: str = "v4",
    model_key: str = "qwen3-0.6b-axo-v9-q4_k_m",
    use_cache: bool = False,
    runtime: Any = None,
    wire_format: str | None = None,
    allow_parser_reconcile: bool = False,
) -> dict[str, Any]:
    """Run isolated SLM + 4-tier semantic/SourceGate/ExactKernel evaluation on IP-3 41 gold cases."""
    ip3_41_path = ROOT / "backend/tests/fixtures/integration/production-runtime-cutover/inputs/ip3_gold_typed_facts_41.json"
    ip3_188_path = ROOT / "backend/tests/fixtures/planning/adaptive-construction/inputs/ip3_manifest.json"
    gold_41 = json.loads(ip3_41_path.read_text(encoding="utf-8"))["cases"]
    manifest_188 = json.loads(ip3_188_path.read_text(encoding="utf-8"))
    by_id = {
        c["case_id"]: c
        for c in (manifest_188.get("valid_cases") or []) + (manifest_188.get("negative_cases") or [])
        if isinstance(c, dict) and c.get("case_id")
    }
    pol = hybrid_offline_policy({"HYBRID_ROUTE_D_PREVIEW": "1"})

    per_case: list[dict[str, Any]] = []
    sums = defaultdict(float)
    raw_sg_pass = 0
    kernel_served = 0
    oracle_exact = 0
    exact_match = 0
    entailed_match = 0
    hallucinated_cases = 0
    hallucinated_total = 0

    for item in gold_41:
        cid = item["case_id"]
        src_item = by_id.get(cid, {})
        prompt = item["original_input"]
        t0 = time.perf_counter()
        slm_res = run_local_slm_extraction(
            prompt,
            model_key=model_key,
            closure_mode=closure_mode,
            normalizer_version=normalizer_version,
            allow_parser_reconcile=allow_parser_reconcile,
            use_cache=use_cache,
            runtime=runtime,
            wire_format=wire_format,
        )
        dt_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        sem = score_semantic_payload(item, slm_res.canonical_payload if slm_res.ok else None)
        sg_ok, sg_err = check_raw_source_gate(slm_res.norm_text, slm_res.canonical_payload) if slm_res.ok else (False, slm_res.reason_code)
        if sg_ok:
            raw_sg_pass += 1

        k_served = False
        k_oracle = False
        k_err = slm_res.reason_code
        answers: dict[str, Any] = {}
        if slm_res.ok and isinstance(slm_res.canonical_payload, dict):
            ho = run_hybrid_offline(
                slm_res.norm_text,
                ReplayExtractor({slm_res.norm_text: slm_res.canonical_payload}),
                policy=pol,
            )
            rd = ho.response.get("route_d") or {}
            k_served = str(rd.get("status") or "") == "SERVED"
            answers = rd.get("answers") or {}
            if k_served:
                k_err = None
                k_oracle, _ = _check_positive_oracle(
                    answers,
                    numeric_target=src_item.get("metric_oracle") or src_item.get("numeric_target"),
                    exact_oracles=src_item.get("exact_oracles"),
                )
            else:
                k_err = (rd.get("refusal") or {}).get("code") or (rd.get("refusal") or {}).get("reason_code")

        if k_served:
            kernel_served += 1
        if k_oracle:
            oracle_exact += 1
        if sem["exact_payload_match"]:
            exact_match += 1
        if sem["entailed_payload_match"]:
            entailed_match += 1
        if sem["hallucinated_count"] > 0:
            hallucinated_cases += 1
            hallucinated_total += int(sem["hallucinated_count"])

        sums["strict_precision"] += sem["strict_precision"]
        sums["strict_recall"] += sem["strict_recall"]
        sums["strict_f1"] += sem["strict_f1"]
        sums["entailed_precision"] += sem["entailed_precision"]
        sums["entailed_recall"] += sem["entailed_recall"]
        sums["entailed_f1"] += sem["entailed_f1"]

        per_case.append({
            "case_id": cid,
            "phrase_family": item.get("phrase_family"),
            "slm_ok": slm_res.ok,
            "raw_source_gate_ok": sg_ok,
            "raw_source_gate_err": sg_err,
            "kernel_served": k_served,
            "kernel_oracle_exact": k_oracle,
            "kernel_err": k_err,
            "latency_ms": dt_ms,
            **sem,
        })

    n = max(1, len(gold_41))
    lats = sorted(float(c["latency_ms"]) for c in per_case)
    p50_ms = lats[len(lats) // 2] if lats else 0.0
    p95_ms = lats[min(len(lats) - 1, int(0.95 * len(lats)))] if lats else 0.0
    cube_cases = [c for c in per_case if c["case_id"] in ("IP3E09", "IP3E10", "IP3E11", "IP3E12")]
    return {
        "schema": "axo-model1-4tier-semantic-score/1",
        "count": len(gold_41),
        "strict_relation_precision": round(sums["strict_precision"] / n, 4),
        "strict_relation_recall": round(sums["strict_recall"] / n, 4),
        "strict_relation_f1": round(sums["strict_f1"] / n, 4),
        "exact_payload_match_rate": round(exact_match / n, 4),
        "entailed_relation_precision": round(sums["entailed_precision"] / n, 4),
        "entailed_relation_recall": round(sums["entailed_recall"] / n, 4),
        "entailed_relation_f1": round(sums["entailed_f1"] / n, 4),
        "entailed_payload_match_rate": round(entailed_match / n, 4),
        "raw_slm_source_gate_pass_rate": round(raw_sg_pass / n, 4),
        "raw_slm_source_gate_pass_count": raw_sg_pass,
        "kernel_served_count": kernel_served,
        "kernel_oracle_exact_count": oracle_exact,
        "kernel_oracle_exact_rate": round(oracle_exact / n, 4),
        "hallucinated_case_count": hallucinated_cases,
        "hallucinated_atom_total": hallucinated_total,
        "latency_p50_ms": round(p50_ms, 2),
        "latency_p95_ms": round(p95_ms, 2),
        "latency_mean_ms": round(sum(lats) / len(lats), 2) if lats else 0.0,
        "cube_gap_proof": cube_cases,
        "cases": per_case,
    }


def _self_verify_scorer() -> None:
    """Verify exact gold identity & hallucination rejection before running live model checks."""
    ip3_41_path = ROOT / "backend/tests/fixtures/integration/production-runtime-cutover/inputs/ip3_gold_typed_facts_41.json"
    gold_41 = json.loads(ip3_41_path.read_text(encoding="utf-8"))["cases"]
    cube = next(c for c in gold_41 if c["case_id"] == "IP3E09")

    # 1. Entailed expansion (all 12 cube edges + vertical perp) yields entailed_f1 == 1.0 while strict_f1 < 1.0
    cube_entailed_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": cube["original_input"],
        "length_unit": "1",
        "solids": [{"solid_id": "s1", "solid_type": "prism", "notation": "DEFG.D'E'F'G'", "quote": "DEFG.D'E'F'G'"}],
        "premises": [
            {"kind": "right_prism", "args": {"base": ["D", "E", "F", "G"], "top": ["D'", "E'", "F'", "G'"]}},
            {"kind": "regular_polygon", "args": {"vertices": ["D", "E", "F", "G"], "side": "4"}},
            {"kind": "segment_length", "args": {"segment": ["D", "E"], "value": "4"}},
            {"kind": "segment_length", "args": {"segment": ["E", "F"], "value": "4"}},
            {"kind": "segment_length", "args": {"segment": ["D", "D'"], "value": "4"}},
            {"kind": "perpendicular_line_plane", "args": {"line": ["D", "D'"], "plane": ["D", "E", "F", "G"]}},
        ],
        "relations": [],
        "math_goals": [{"goal_type": "volume", "target": {"solid": "DEFG.D'E'F'G'"}}],
    }
    res_cube = score_semantic_payload(cube, cube_entailed_payload)
    assert res_cube["strict_f1"] < 1.0 and res_cube["entailed_f1"] == 1.0, f"Unexpected cube score: {res_cube}"
    assert res_cube["hallucinated_count"] == 0

    # 2. Wrong/hallucinated value is NEVER waived by entailed tier!
    cube_hallucinated = json.loads(json.dumps(cube_entailed_payload))
    cube_hallucinated["premises"].append({"kind": "segment_length", "args": {"segment": ["D", "F"], "value": "99"}})
    res_hal = score_semantic_payload(cube, cube_hallucinated)
    assert res_hal["hallucinated_count"] == 1 and res_hal["entailed_f1"] < 1.0, f"Hallucination was waived: {res_hal}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-self", action="store_true")
    ap.add_argument("--eval-ip3-41", action="store_true")
    ap.add_argument("--closure-mode", default="v9")
    ap.add_argument("--normalizer-version", default="v4")
    ap.add_argument("--model-key", default="qwen3-0.6b-axo-v9-q4_k_m")
    ap.add_argument("--out-json", default="")
    args = ap.parse_args(argv)

    os.environ.setdefault("DYNAMIC_CONSTRUCTION_MODE", "off")
    _self_verify_scorer()
    print("[4TIER] Self-verification PASSED (cube strict<1.0, entailed==1.0, hallucination rejected).")

    if args.eval_ip3_41:
        res = evaluate_ip3_41_isolation(
            closure_mode=args.closure_mode,
            normalizer_version=args.normalizer_version,
            model_key=args.model_key,
        )
        if args.out_json:
            Path(args.out_json).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out_json).write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(
            f"[4TIER IP3-41] strict_f1={res['strict_relation_f1']:.4f} exact={res['exact_payload_match_rate']:.4f} "
            f"entailed_f1={res['entailed_relation_f1']:.4f} entailed_match={res['entailed_payload_match_rate']:.4f} "
            f"raw_sg={res['raw_slm_source_gate_pass_count']}/{res['count']} "
            f"kernel={res['kernel_oracle_exact_count']}/{res['count']} hallucinations={res['hallucinated_atom_total']}"
        )
        for c in res["cube_gap_proof"]:
            print(
                f"  cube {c['case_id']}: strict_f1={c['strict_f1']} entailed_f1={c['entailed_f1']} "
                f"raw_sg={c['raw_source_gate_ok']} oracle={c['kernel_oracle_exact']} hal={c['hallucinated_count']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
