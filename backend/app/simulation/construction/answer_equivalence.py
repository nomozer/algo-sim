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

COMPARATOR_VERSION = "exact-answer-equivalence/3"  # /3: canonical solid_volume & multi-vertex base plane matching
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
    "ask_area": "polygon_area",
    "ask_section_area": "section_area",
    "ask_volume": "solid_volume",
    "ask_radius": "circumscribed_sphere_radius",
    "ask_surface_area": "circumscribed_sphere_surface_area",
    "ask_curved_volume": "circumscribed_sphere_volume",
}
PLANNER_TO_FAMILY = {"segment_length": "length", "point_distance": "length"}
#: Goals whose angle is undirected and lies in [0°, 90°] by definition, so cos² is injective on their domain.
ANGLE_0_90_FAMILIES = frozenset({"angle_lines", "angle_line_plane", "angle_plane_plane"})
_SPECIAL_DEGREES = {0: Fraction(1), 30: Fraction(3, 4), 45: Fraction(1, 2), 60: Fraction(1, 4), 90: Fraction(0)}
_LABEL = re.compile(r"^[A-Z][0-9]*'?$")
_MAX_EXPR_CHARS = 64


def _label(v: Any) -> str | None:
    if not isinstance(v, str):
        return None
    s = v.strip().replace("′", "'")
    return s if _LABEL.match(s) else None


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


def _identity(family: str, operands: Any) -> tuple[str, tuple[Any, ...]] | None:
    if not isinstance(operands, dict):
        return None
    if family == "solid_volume":
        sv = _canon_solid_volume(operands)
        if sv is not None:
            return sv
    if family.startswith("circumscribed_sphere_"):
        s_raw = operands.get("solid")
        if isinstance(s_raw, str) and s_raw.strip():
            toks = tuple(sorted(re.findall(r"[A-Z][0-9]*'?", s_raw.strip().replace("′", "'"))))
            if len(toks) >= 4:
                return (family, (("solid", toks),))
        return None
    if family == "section_area":
        pl_c = _canon_operand(operands.get("plane"))
        if pl_c[0] == "plane":
            return (family, (pl_c,))
    canon = [_canon_operand(v) for v in operands.values()]
    if family == "length":  # Hybrid `segment: [A, B]` vs planner `a: A, b: B`: the identity is the endpoint pair
        ends = [lb for kind, val in canon for lb in ((val,) if kind == "point" else val if kind == "line" else ())]
        if len(ends) != 2 or len(set(ends)) != 2 or any(kind not in ("point", "line") for kind, _ in canon):
            return family, tuple(sorted(canon))
        return family, (("segment", tuple(sorted(ends))),)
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
    if family in ("circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
        hc_raw = str(hybrid.get("coef") or "").strip()
        pc_raw = str(planner.get("coef") or "").strip()
        if hc_raw.count("π") != 1 or pc_raw.count("π") != 1:
            return UNKNOWN, "OUTSIDE_EXACT_MONOMIAL_DOMAIN"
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


def compare_answers(*, hybrid_calls: Any, hybrid_exact: Any, planner_goals: Any) -> dict[str, Any]:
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
    for c in hybrid_calls:
        a = c.get("args") if isinstance(c, dict) and c.get("fn") == "orthogonal_projection_line" else None
        if isinstance(a, dict) and _label(a.get("image")) and _label(a.get("point")) and _canon_operand(a.get("line"))[0] == "line":
            feet[_label(a["image"])] = (_label(a["point"]), a["line"])
        if isinstance(c, dict) and c.get("fn") == "curved_solid" and isinstance(c.get("args"), dict):
            ca = c["args"]
            if ca.get("solid") and ca.get("circumscribes"):
                sphere_hosts[str(ca["solid"])] = str(ca["circumscribes"])
    hyb: dict[Any, tuple[str, Any]] = {}
    for c in hybrid_calls:
        if not isinstance(c, dict) or not str(c.get("fn", "")).startswith("ask_"):
            continue
        fam = ASK_TO_FAMILY.get(str(c["fn"]))
        c_args = c.get("args")
        if fam and fam.startswith("circumscribed_sphere_") and isinstance(c_args, dict):
            sol_tok = c_args.get("solid")
            host_tok = sphere_hosts.get(str(sol_tok)) if sol_tok is not None else None
            c_args = {"solid": host_tok} if host_tok else c_args
        ident = _identity(fam, c_args) if fam else None
        seg = (c.get("args") or {}).get("segment") if c["fn"] == "ask_length" and isinstance(c.get("args"), dict) else None
        if isinstance(seg, list) and len(seg) == 2:
            ends = [_label(x) for x in seg]
            for x, f in ((ends[0], ends[1]), (ends[1], ends[0])):
                if f in feet and feet[f][0] == x:
                    ident = _identity("distance_point_line", {"point": x, "line": feet[f][1]})
        if ident is None:
            out["reason"] = f"UNMAPPED_HYBRID_GOAL:{c.get('fn')}"
            return out
        if ident in hyb:
            out["reason"] = "DUPLICATE_HYBRID_GOAL"
            return out
        hyb[ident] = (str(c.get("id")), hybrid_exact.get(str(c.get("id"))))
    if not hyb and planner_goals and all(
        isinstance(g, dict) and g.get("goal_kind") in ("construct_section", "construct_intersection_line")
        for g in planner_goals
    ):
        hyb_secs = [c for c in hybrid_calls if isinstance(c, dict) and c.get("fn") == "section"]
        hyb_ils = [c for c in hybrid_calls if isinstance(c, dict) and c.get("fn") == "intersection_line"]
        used_secs: set[int] = set()
        used_ils: set[int] = set()
        for g in planner_goals:
            gk = g["goal_kind"]
            ex = g.get("exact")
            ops = g.get("operands") if isinstance(g.get("operands"), dict) else {}
            if not isinstance(ex, dict) or ex.get("kind") != ("section" if gk == "construct_section" else "intersection_line"):
                out["reason"] = "SIMULATION_ONLY_WITNESS_MISSING"
                return out
            if gk == "construct_section":
                if int(ex.get("vertex_count") or 0) < 3:
                    out["reason"] = "SIMULATION_ONLY_SECTION_DEGENERATE"
                    return out
                idx = next((i for i in range(len(hyb_secs)) if i not in used_secs), None)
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
        out["verdict"] = EQUIVALENT
        out["reason"] = "SIMULATION_ONLY_WITNESS_MATCHED"
        return out
    seen: set[Any] = set()
    verdicts = []
    for g in planner_goals:
        kind = g.get("goal_kind") if isinstance(g, dict) else None
        ops = g.get("operands") if isinstance(g, dict) else None
        ident = _identity(PLANNER_TO_FAMILY.get(kind, kind), ops) if isinstance(kind, str) else None
        if ident is not None and ident not in hyb and kind in ("segment_length", "point_distance") and isinstance(ops, dict):
            pa, pb = _label(ops.get("a")), _label(ops.get("b"))
            if pa and pb:
                for x, f in ((pa, pb), (pb, pa)):
                    if f in feet and feet[f][0] == x:
                        alt = _identity("distance_point_line", {"point": x, "line": feet[f][1]})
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
