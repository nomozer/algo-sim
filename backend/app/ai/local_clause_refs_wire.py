"""Opt-in compact clause-indexed entity wire (`compact_clause_refs_v2`) for Model 1.

Public downstream contract stays ``typed-fact-next/2``. Every emitted row cites a
1-line clause index ``cid`` from the deterministically split input text instead of
copying verbatim Vietnamese quotes, packs vertex lists into compact chains, derives
``length_unit`` and default ``construct_object`` goals deterministically, and
constrains every row kind and arity via a closed GBNF grammar (zero free-form dicts).
"""
from __future__ import annotations

from functools import lru_cache
import json
import re
from typing import Any

from app.simulation.geometry_functions import registry, typed_fact_next as facts


WIRE_FORMAT = "compact_clause_refs_v2"
WIRE_VERSION = "r2"
MAX_WIRE_BYTES = 8000
MAX_ROWS = 48
MAX_CLAUSES = 32
MAX_VALUE_DEPTH = 4
MAX_CONTAINER_ITEMS = 32

_PRIME_LABEL = re.compile(r"[A-Za-z@][A-Za-z0-9_.'′:]*\Z")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?;])\s+|\n+")
_SYMBOLIC_LEN_RE = re.compile(
    r"(?<![A-Za-zÀ-Ỹà-ỹ])(?:\d+(?:[.,]\d+)?\s*\*?\s*)?(?P<sym>a|b|h|r)(?=(?:\s*√|\s*\d|\s*/|\s*\*|$|[^A-Za-zÀ-Ỹà-ỹ]))"
)
_SOLID_ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,15}$")

_INSTRUCTIONS = """/no_think
Trích xuất hình học không gian tiếng Việt thành JSON r2 theo chỉ số câu [cid].
Thứ tự khóa (bỏ rỗng): v="r2",s,p,d,x,r,g,m,u.
s:[cid,type,sid,ký_hiệu,(r,h...)] p:[cid,sid,kind,...] d:[cid,kind,did,...] x:[cid,sid,kind,xid,mp,...] r:[cid,kind,rid,...] g:[cid,kind,gid,...] m:[cid,sid,gtag,gid,...]|[cid,rkind,gid,a,b] u:[cid,ukind,uid,subj?,roles?]
VD:
[0] Cho tứ diện S.ABC có đáy ABC vuông tại B, AB=a, BC=2a
[1] SA vuông góc với (ABC) và SA=a
[2] Tính diện tích tam giác tạo bởi trung điểm của SC, A và B
-> {"v":"r2","s":[[0,"pyramid","s1","S.ABC"]],"p":[[0,"s1","right_angle","B","AC"],[0,"s1","segment_length","AB","a"],[0,"s1","segment_length","BC","2a"],[1,"s1","perpendicular_line_plane","SA","ABC"],[1,"s1","segment_length","SA","a"]],"d":[[2,"midpoint","d1","SC"]],"m":[[2,"s1","area","q1",["@d1","A","B"]]]}"""


class WireV2Error(ValueError):
    """Fail-closed validation error for compact_clause_refs_v2 wire."""


def split_verbatim_clauses(problem_text: str) -> list[str]:
    """Split problem text into numbered clauses, each an exact verbatim substring."""
    if not isinstance(problem_text, str) or not problem_text.strip():
        raise WireV2Error("Empty problem_text.")
    out: list[str] = []
    for seg in _SENTENCE_SPLIT_RE.split(problem_text.strip()):
        cand = seg.strip()
        while cand and cand[-1] in ".!?;":
            trimmed = cand[:-1].strip()
            if trimmed and trimmed in problem_text:
                cand = trimmed
            else:
                break
        if cand:
            if cand not in problem_text:
                raise WireV2Error(f"Non-verbatim clause slice: {cand!r}")
            out.append(cand)
    if not out:
        out = [problem_text.strip()]
    return out[:MAX_CLAUSES]


def build_messages(problem_text: str) -> list[dict[str, str]]:
    clauses = split_verbatim_clauses(problem_text)
    numbered = "\n".join(f"[{i}] {c}" for i, c in enumerate(clauses))
    return [
        {"role": "system", "content": _INSTRUCTIONS},
        {"role": "user", "content": f"Đề bài:\n{numbered}\nJSON:"},
    ]


def _compact_json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _prime_norm(val: Any) -> Any:
    if isinstance(val, dict):
        return {k: (v if k == "quote" else _prime_norm(v)) for k, v in val.items()}
    if isinstance(val, list):
        return [_prime_norm(x) for x in val]
    if isinstance(val, str) and "′" in val and _PRIME_LABEL.fullmatch(val):
        return val.replace("′", "'")
    return val


def _pack_refs(refs: list[str] | tuple[str, ...]) -> str | list[str]:
    items = [str(x).replace("′", "'").strip() for x in refs]
    if not items or any(facts.is_described_ref(x) or "::" in x for x in items):
        return items
    joined = "".join(items)
    try:
        if list(facts.split_vertex_chain(joined)) == items:
            return joined
    except ValueError:
        pass
    return items


def _unpack_refs(val: Any, min_len: int = 1, max_len: int | None = None) -> list[str]:
    if isinstance(val, list):
        out = [str(x).replace("′", "'").strip() for x in val]
    elif isinstance(val, str):
        s = val.replace("′", "'").strip()
        if not s:
            raise WireV2Error("Empty reference operand.")
        if facts.is_described_ref(s) or "::" in s:
            out = [s]
        else:
            try:
                out = list(facts.split_vertex_chain(s))
            except ValueError as exc:
                raise WireV2Error(str(exc)) from exc
    else:
        raise WireV2Error(f"Expected vertex chain or ref list, got {type(val).__name__}.")
    if len(out) < min_len or (max_len is not None and len(out) > max_len):
        raise WireV2Error(f"Expected {min_len}..{max_len} refs, got {len(out)} ({out!r}).")
    return out


def _single_ref(val: Any) -> str:
    if not isinstance(val, str) or not val.strip():
        raise WireV2Error("Expected non-empty point reference string.")
    return val.replace("′", "'").strip()


# ── Canonical premise table (kind -> (shape_group, arg_names)) ───────────────────────
_P_BASE_CHAIN = frozenset({
    "rectangle", "parallelogram", "base_is_rectangle",
    "regular_polygon", "rhombus", "base_is_square",
    "base_is_regular_polygon", "base_is_equilateral_triangle",
})
_P_OPT_SIDE = frozenset({
    "regular_polygon", "rhombus", "base_is_square",
    "base_is_regular_polygon", "base_is_equilateral_triangle",
})
_P_PT_CHAIN: dict[str, tuple[str, str]] = {
    "right_angle": ("vertex", "rays"),
    "base_is_right_triangle": ("vertex", "rays"),
    "midpoint": ("point", "segment"),
    "point_is_midpoint": ("point", "segment"),
    "centroid": ("point", "polygon"),
    "point_is_centroid": ("point", "polygon"),
    "regular_pyramid": ("apex", "base"),
}
_P_CHAIN_CHAIN: dict[str, tuple[str, str, int, int]] = {
    "right_prism": ("base", "top", 3, 3),
    "perpendicular_line_plane": ("line", "plane", 2, 3),
    "line_perp_plane": ("line", "plane", 2, 3),
    "perpendicular_lines": ("line1", "line2", 2, 2),
    "line_perp_line": ("line1", "line2", 2, 2),
    "face_perpendicular_base": ("face", "base", 3, 3),
    "plane_perp_base": ("face", "base", 3, 3),
    "equal_length": ("segment_a", "segment_b", 2, 2),
    "equal_segments": ("segment_a", "segment_b", 2, 2),
}
_P_PT_PT = {"altitude": ("apex", "foot")}
_P_CHAIN_QTY: dict[str, tuple[str, str, int, str | None]] = {
    "segment_length": ("segment", "value", 2, None),
    "face_area": ("polygon", "value", 3, "shape"),
}
_P_QTY_ONLY = frozenset({"height", "solid_volume"})
_P_TRI_SPEC: dict[str, tuple[tuple[str, str, int | None], ...]] = {
    "orthogonal_projection": (("point", "pt", 1), ("image", "pt", 1), ("plane", "refs", 3)),
    "point_is_foot": (("point", "pt", 1), ("image", "pt", 1), ("plane", "refs", 3)),
    "orthogonal_projection_line": (("point", "pt", 1), ("image", "pt", 1), ("line", "refs", 2)),
    "point_reflection": (("point", "pt", 1), ("center", "pt", 1), ("image", "pt", 1)),
    "intersect_line_line": (("point", "pt", 1), ("line1", "refs", 2), ("line2", "refs", 2)),
    "intersect_line_plane": (("point", "pt", 1), ("line", "refs", 2), ("plane", "refs", 3)),
    "divide_segment": (("point", "pt", 1), ("segment", "refs", 2), ("ratio", "val", None)),
    "point_divides_segment": (("point", "pt", 1), ("segment", "refs", 2), ("ratio", "val", None)),
    "vertex_angle": (("vertex", "pt", 1), ("rays", "refs", 2), ("value", "val", None)),
    "line_plane_angle": (("line", "refs", 2), ("plane", "refs", 3), ("value", "val", None)),
    "plane_plane_angle": (("plane1", "refs", 3), ("plane2", "refs", 3), ("value", "val", None)),
    "line_line_angle": (("line1", "refs", 2), ("line2", "refs", 2), ("value", "val", None)),
    "segment_ratio": (("segment_a", "refs", 2), ("segment_b", "refs", 2), ("ratio", "val", None)),
    "trapezoid": (("vertices", "refs", 4), ("base_a", "refs", 2), ("base_b", "refs", 2)),
    "isosceles_trapezoid": (("vertices", "refs", 4), ("base_a", "refs", 2), ("base_b", "refs", 2)),
}
_P_QUAD_SPEC = {"dihedral_angle": (("point_a", "pt", 1), ("edge", "refs", 2), ("point_b", "pt", 1), ("value", "val", None))}

ALL_PREMISE_KINDS = tuple(sorted({
    *_P_BASE_CHAIN, *_P_PT_CHAIN, *_P_CHAIN_CHAIN, *_P_PT_PT, *_P_CHAIN_QTY, *_P_QTY_ONLY, *_P_TRI_SPEC, *_P_QUAD_SPEC
}))

# ── Encode Canonical TypedFactNext /2 -> compact_clause_refs_v2 ──────────────────────
def _clause_for_quote(quote: str, clauses: list[str], source: str) -> int:
    q = str(quote or "").strip()
    if q:
        for i, c in enumerate(clauses):
            if q in c:
                return i
        qn = registry.chuan_hoa(q)
        for i, c in enumerate(clauses):
            if qn in registry.chuan_hoa(c):
                return i
    if not clauses:
        raise WireV2Error("No clauses available.")
    raise WireV2Error(f"Cannot locate quote {q!r} in any split clause of {source!r}.")


def encode(payload: dict[str, Any]) -> dict[str, Any]:
    """Losslessly encode a canonical TypedFactNext /2 payload into compact_clause_refs_v2."""
    spec = facts.parse_typed_fact_next_v2(payload)
    clauses = split_verbatim_clauses(spec.problem_text)
    doc: dict[str, Any] = {"v": WIRE_VERSION}

    # Solids
    s_rows = []
    default_construct_sids: set[str] = set()
    for s in spec.solids:
        cid = _clause_for_quote(s.quote, clauses, spec.problem_text)
        if s.solid_type in ("pyramid", "prism") and not any(
            getattr(s, k) is not None for k in ("center", "apex_or_top", "rim_point", "radius", "height", "circumscribes", "inscribed_in")
        ):
            s_rows.append([cid, s.solid_type, s.solid_id, s.notation])
        else:
            row: list[Any] = [
                cid, s.solid_type, s.solid_id, s.notation,
                s.radius or "", s.height or "",
            ]
            trailing = [s.center or "", s.circumscribes or "", s.inscribed_in or "", s.apex_or_top or "", s.rim_point or ""]
            while trailing and trailing[-1] == "":
                trailing.pop()
            row.extend(trailing)
            s_rows.append(row)
        default_construct_sids.add(s.solid_id)
    if s_rows:
        doc["s"] = s_rows

    # Premises
    p_rows = []
    for p in spec.premises:
        cid = _clause_for_quote(p.quote, clauses, spec.problem_text)
        sid = p.solid_id or (spec.solids[0].solid_id if spec.solids else "s1")
        k = p.kind
        a = p.args
        if k in _P_BASE_CHAIN:
            row = [cid, sid, k, _pack_refs(a["vertices"])]
            if k in _P_OPT_SIDE and a.get("side") is not None:
                row.append(str(a["side"]))
        elif k in _P_PT_CHAIN:
            if k in ("right_angle", "base_is_right_triangle") and "vertices" in a and "right_at" in a:
                ra = str(a["right_at"])
                rays = [x for x in a["vertices"] if x != ra]
                row = [cid, sid, k, ra, _pack_refs(rays)]
            else:
                k1, k2 = _P_PT_CHAIN[k]
                row = [cid, sid, k, _single_ref(a[k1]), _pack_refs(a[k2])]
        elif k in _P_CHAIN_CHAIN:
            k1, k2, _, _ = _P_CHAIN_CHAIN[k]
            row = [cid, sid, k, _pack_refs(a[k1]), _pack_refs(a[k2])]
        elif k in _P_PT_PT:
            k1, k2 = _P_PT_PT[k]
            row = [cid, sid, k, _single_ref(a[k1]), _single_ref(a[k2])]
        elif k in _P_CHAIN_QTY:
            k1, k2, _, _ = _P_CHAIN_QTY[k]
            row = [cid, sid, k, _pack_refs(a[k1]), str(a[k2])]
        elif k in _P_QTY_ONLY:
            row = [cid, sid, k, str(a["value"])]
        elif k in _P_TRI_SPEC:
            fields = _P_TRI_SPEC[k]
            vals = []
            for fname, kind_tag, _ in fields:
                v = a[fname]
                vals.append(_pack_refs(v) if kind_tag == "refs" else (_single_ref(v) if kind_tag == "pt" else str(v)))
            row = [cid, sid, k, *vals]
        elif k in _P_QUAD_SPEC:
            fields = _P_QUAD_SPEC[k]
            vals = []
            for fname, kind_tag, _ in fields:
                v = a[fname]
                vals.append(_pack_refs(v) if kind_tag == "refs" else (_single_ref(v) if kind_tag == "pt" else str(v)))
            row = [cid, sid, k, *vals]
        else:
            raise WireV2Error(f"Unsupported premise kind: {k}")
        p_rows.append(row)
    if p_rows:
        doc["p"] = p_rows

    # Described points
    d_rows = []
    for d in spec.described_points:
        cid = _clause_for_quote(d.quote, clauses, spec.problem_text)
        ops = []
        for field, shape in facts.DESCRIBED_POINT_FIELDS[d.kind].items():
            v = getattr(d, field)
            ops.append(_single_ref(v) if shape == "pt" else _pack_refs(v))
        d_rows.append([cid, d.kind, d.described_id, *ops])
    if d_rows:
        doc["d"] = d_rows

    # Derived sections
    x_rows = []
    for x in spec.derived_sections:
        cid = _clause_for_quote(x.quote, clauses, spec.problem_text)
        pk = x.plane_kind
        pname = x.plane_name or ""
        if pk in ("axial_section", "through_center"):
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname])
        elif pk == "at_distance_from_center":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, str(x.distance_from_center)])
        elif pk == "parallel_to_base_at_distance":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, str(x.distance_from_base)])
        elif pk == "parallel_to_base_at_ratio":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, str(x.ratio_from_apex)])
        elif pk == "through_point_parallel_plane":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, _single_ref(x.through_point), _pack_refs(x.parallel_plane)])
        elif pk == "through_point_perpendicular_line":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, _single_ref(x.through_point), _pack_refs(x.perpendicular_line)])
        elif pk == "through_point_parallel_two_lines":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, _single_ref(x.through_point), _pack_refs(x.parallel_line_a), _pack_refs(x.parallel_line_b)])
        elif pk == "constrained":
            x_rows.append([cid, x.target_solid_id, pk, x.section_id, pname, [[c.kind, _pack_refs(c.operands)] for c in x.constraints]])
        else:
            raise WireV2Error(f"Derived section {pk!r} not supported in r2 tuple.")
    if x_rows:
        doc["x"] = x_rows

    # Relations
    r_rows = []
    for rel in spec.relations:
        cid = _clause_for_quote(rel.quote, clauses, spec.problem_text)
        rk = rel.kind
        if rk in ("circumscribes", "inscribed_in"):
            r_rows.append([cid, rk, rel.relation_id, rel.solid_a, rel.solid_b])
        elif rk == "tangent_to":
            row = [cid, rk, rel.relation_id, rel.solid_a, rel.solid_b, _pack_refs(rel.entity_b)]
            if rel.contact_ref:
                row.append(rel.contact_ref)
            r_rows.append(row)
        elif rk in ("parallel", "perpendicular"):
            r_rows.append([cid, rk, rel.relation_id, _pack_refs(rel.entity_a), _pack_refs(rel.entity_b)])
        elif rk == "containment":
            r_rows.append([cid, rk, rel.relation_id, rel.container_ref, rel.member_ref])
        elif rk == "section_membership":
            r_rows.append([cid, rk, rel.relation_id, rel.section_id, _pack_refs(rel.member_refs)])
        else:
            raise WireV2Error(f"Relation {rk!r} not supported in r2 tuple.")
    if r_rows:
        doc["r"] = r_rows

    # Simulation goals (omit default primary construct_object cleanly)
    g_rows = []
    for g in spec.simulation_goals:
        cid = _clause_for_quote(g.quote, clauses, spec.problem_text)
        gk = g.kind
        if gk == "construct_object" and not g.target_refs and g.style_role == "primary" and g.target_solid_id in default_construct_sids:
            continue
        if gk == "construct_object":
            g_rows.append([cid, gk, g.goal_id, g.target_solid_id])
        elif gk == "construct_plane_section":
            g_rows.append([cid, gk, g.goal_id, g.target_section_id])
        elif gk == "construct_intersection_line":
            tp = getattr(g, "target_planes", None) or ()
            row = [cid, gk, g.goal_id, _pack_refs(tp[0]), _pack_refs(tp[1])]
            if g.target_solid_id:
                row.append(g.target_solid_id)
            g_rows.append(row)
        elif gk == "construct_common_perpendicular":
            tl = getattr(g, "target_lines", None) or ()
            row = [cid, gk, g.goal_id, _pack_refs(tl[0]), _pack_refs(tl[1])]
            if g.target_solid_id:
                row.append(g.target_solid_id)
            g_rows.append(row)
        elif gk == "highlight_geometry":
            g_rows.append([cid, gk, g.goal_id, _pack_refs(g.target_refs)])
        elif gk == "construct_derived_solid":
            g_rows.append([cid, gk, g.goal_id, g.derived_solid_id, g.parent_solid_id or "", g.target_section_id, g.apex_ref])
        else:
            raise WireV2Error(f"Simulation goal {gk!r} not supported in r2.")
    if g_rows:
        doc["g"] = g_rows

    # Math goals
    m_rows = []
    for mg in spec.math_goals:
        cid = _clause_for_quote(mg.quote, clauses, spec.problem_text)
        mk = mg.kind
        if mk == "volume_ratio":
            m_rows.append([cid, mk, mg.goal_id, mg.numerator_solid_id, mg.denominator_solid_id])
        elif mk == "residual_volume":
            m_rows.append([cid, mk, mg.goal_id, mg.parent_solid_id, mg.cut_solid_id])
        elif mk == "length_ratio":
            m_rows.append([cid, mk, mg.goal_id, _pack_refs(mg.numerator_segment), _pack_refs(mg.denominator_segment)])
        elif mk == "area_ratio":
            m_rows.append([cid, mk, mg.goal_id, _pack_refs(mg.numerator_polygon), _pack_refs(mg.denominator_polygon)])
        else:
            sid = mg.solid_id or (spec.solids[0].solid_id if spec.solids else "s1")
            gt = mg.goal_type
            t = mg.target
            if gt == "volume":
                tgt = t.get("solid_id") or t.get("solid") or sid
                m_rows.append([cid, sid, "volume", mg.goal_id, tgt])
            elif gt == "area":
                if "polygon" in t:
                    tgt = _pack_refs(t["polygon"])
                elif "section_id" in t:
                    tgt = "sec:" + t["section_id"]
                else:
                    tgt = t.get("solid") or sid
                m_rows.append([cid, sid, "area", mg.goal_id, tgt])
            elif gt in ("lateral_area", "radius"):
                tgt = ("sec:" + t["section_id"]) if "section_id" in t else (t.get("solid") or sid)
                m_rows.append([cid, sid, gt, mg.goal_id, tgt])
            elif gt == "distance":
                if "point" in t and "plane" in t:
                    m_rows.append([cid, sid, "dist_pt_plane", mg.goal_id, _single_ref(t["point"]), _pack_refs(t["plane"])])
                elif "point" in t and "line" in t:
                    m_rows.append([cid, sid, "dist_pt_line", mg.goal_id, _single_ref(t["point"]), _pack_refs(t["line"])])
                elif "line1" in t and "line2" in t:
                    m_rows.append([cid, sid, "dist_lines", mg.goal_id, _pack_refs(t["line1"]), _pack_refs(t["line2"])])
                elif "line" in t and "plane" in t:
                    m_rows.append([cid, sid, "dist_line_plane", mg.goal_id, _pack_refs(t["line"]), _pack_refs(t["plane"])])
                elif "plane1" in t and "plane2" in t:
                    m_rows.append([cid, sid, "dist_planes", mg.goal_id, _pack_refs(t["plane1"]), _pack_refs(t["plane2"])])
                elif "segment" in t:
                    m_rows.append([cid, sid, "len", mg.goal_id, _pack_refs(t["segment"])])
                else:
                    raise WireV2Error(f"Unsupported distance target keys: {sorted(t)}")
            elif gt == "angle":
                if "line" in t and "plane" in t:
                    m_rows.append([cid, sid, "ang_lp", mg.goal_id, _pack_refs(t["line"]), _pack_refs(t["plane"])])
                elif "plane1" in t and "plane2" in t:
                    m_rows.append([cid, sid, "ang_pp", mg.goal_id, _pack_refs(t["plane1"]), _pack_refs(t["plane2"])])
                elif "line1" in t and "line2" in t:
                    m_rows.append([cid, sid, "ang_ll", mg.goal_id, _pack_refs(t["line1"]), _pack_refs(t["line2"])])
                else:
                    raise WireV2Error(f"Unsupported angle target keys: {sorted(t)}")
    if m_rows:
        doc["m"] = m_rows

    # Unresolved
    u_rows = []
    for u in spec.unresolved:
        cid = _clause_for_quote(u.quote, clauses, spec.problem_text)
        row = [cid, u.kind, u.unresolved_id, u.subject_ref or ""]
        if u.missing_roles:
            row.append(list(u.missing_roles))
        u_rows.append(row)
    if u_rows:
        doc["u"] = u_rows

    if len(_compact_json(doc).encode("utf-8")) > MAX_WIRE_BYTES:
        raise WireV2Error("Encoded r2 wire exceeds MAX_WIRE_BYTES.")
    return doc


# ── Deterministic Described-Point Verbatim Provenance Extraction ─────────────────────
def _match_descriptor_span(
    kind: str,
    operands: list[str],
    clause: str,
    child_quotes: list[str],
) -> str:
    """Extract an exact verbatim descriptor sub-span inside `clause` for Source Gate & Bridge V2."""
    expected_norm = [x.split("::")[-1].replace("′", "'") for x in operands if not facts.is_described_ref(x)]

    # 1. Leaf descriptors: match exact registry.descriptor_contracts phrase regexes verbatim
    if not child_quotes:
        dcs = [c for c in registry.descriptor_contracts(kind) if isinstance(c, registry.PlanningContract) and getattr(c, "phrase", None)]
        # Build prime-aware regex preserving char-for-char offsets vs clause
        norm_clause = clause.replace("′", "'")
        if len(norm_clause) == len(clause):
            for dc in dcs:
                pat = dc.phrase.replace("{P}", registry._P1)
                for m in re.finditer(pat, norm_clause, re.I):
                    gd = m.groupdict()
                    captured: list[str] = []
                    for key in ("op_p", "op_l", "op_l1", "op_l2", "op_q", "ops"):
                        if key in gd and gd[key]:
                            captured.extend(facts.split_vertex_chain(gd[key]))
                    if captured == expected_norm or set(captured) == set(expected_norm):
                        span = clause[m.start():m.end()]
                        if span in clause:
                            return span

    # 2. Nested depth-2 descriptors: capture outer descriptor phrase enclosing ALL inner descriptor quotes
    if child_quotes:
        spans = [(clause.find(c), clause.find(c) + len(c), c) for c in child_quotes if c]
        if spans and all(s >= 0 for s, _, _ in spans):
            first_s = min(s for s, _, _ in spans)
            last_e = max(e for _, e, _ in spans)
            cues = {
                "midpoint": r"(?:trung điểm|điểm chính giữa)\s+(?:của\s+)?(?:đoạn(?:\s+thẳng)?\s+)?(?:nối\s+)?",
                "orthogonal_projection": r"hình chiếu(?:\s+vuông góc)?\s+của\s+",
                "orthogonal_projection_line": r"hình chiếu(?:\s+vuông góc)?\s+của\s+",
                "centroid": r"trọng tâm\s+(?:của\s+)?(?:tam giác\s+)?",
                "intersect_line_line": r"giao điểm\s+(?:của\s+)?",
                "intersect_line_plane": r"giao điểm\s+(?:của\s+)?",
            }
            cue_pat = cues.get(kind, "")
            if cue_pat:
                outer_matches = [m for m in re.finditer(cue_pat, clause, re.I) if m.start() < first_s]
                for m in reversed(outer_matches):
                    tail = clause[last_e:]
                    m_tail = re.match(
                        r"^(?:\s+(?:với|và|cùng|lên|trên|xuống)\s+(?:(?:đáy|mặt phẳng|mặt|đường thẳng|cạnh)\s+)?\(?[A-Z][A-Z0-9'′]*\)?)?",
                        tail,
                    )
                    end_pos = last_e + (m_tail.end() if (expected_norm and m_tail) else 0)
                    cand = clause[m.start():end_pos]
                    if all(c in cand for c in child_quotes) and all(tok in cand.replace("′", "'") for tok in expected_norm):
                        return cand
        return clause

    return clause


def _infer_length_unit(payload: dict[str, Any]) -> str | None:
    vals: list[str] = []
    for s in payload.get("solids") or ():
        for k in ("radius", "height"):
            if s.get(k):
                vals.append(str(s[k]))
    for p in payload.get("premises") or ():
        args = p.get("args") or {}
        for k in ("value", "side"):
            if args.get(k) is not None:
                vals.append(str(args[k]))
    for x in payload.get("derived_sections") or ():
        for k in ("distance_from_base", "distance_from_center"):
            if x.get(k):
                vals.append(str(x[k]))
    for v in vals:
        m = _SYMBOLIC_LEN_RE.search(v)
        if m:
            return m.group("sym")
    return None


def _unique_object(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise WireV2Error("Duplicate JSON member.")
    return data


def _finite(_token):
    raise WireV2Error("Non-finite JSON number.")


def lower(problem_text: str, raw: str) -> dict[str, Any]:
    """Deterministically lower compact_clause_refs_v2 into canonical TypedFactNext /2."""
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > MAX_WIRE_BYTES:
        raise WireV2Error("Wire output exceeds MAX_WIRE_BYTES.")
    try:
        doc = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_finite)
    except (ValueError, RecursionError) as exc:
        raise WireV2Error(f"Invalid r2 JSON: {exc}") from exc
    if not isinstance(doc, dict) or doc.get("v") != WIRE_VERSION:
        raise WireV2Error("Missing or mismatched wire version 'r2'.")
    ordered_keys = ("v", "s", "p", "d", "x", "r", "g", "m", "u")
    if list(doc) != [k for k in ordered_keys if k in doc]:
        raise WireV2Error(f"Unknown or out-of-order root keys: {list(doc)}")

    clauses = split_verbatim_clauses(problem_text)

    def clause_at(cid: Any) -> str:
        if not isinstance(cid, int) or isinstance(cid, bool) or not (0 <= cid < len(clauses)):
            raise WireV2Error(f"Invalid clause index {cid!r} (have {len(clauses)} clauses).")
        return clauses[cid]

    row_count = sum(len(doc.get(k) or []) for k in ordered_keys[1:] if isinstance(doc.get(k), list))
    if row_count > MAX_ROWS:
        raise WireV2Error("Row count exceeds MAX_ROWS.")

    out: dict[str, Any] = {"schema_version": facts.TYPED_FACT_NEXT_V2_SCHEMA_VERSION, "problem_text": problem_text}

    # Solids (fail-closed if distinct solids attempt to reuse the same solid_id)
    solids_out: list[dict[str, Any]] = []
    seen_sids: set[str] = set()
    explicit_construct_sids: set[str] = set()
    for row in doc.get("s") or []:
        if not isinstance(row, list) or len(row) < 4:
            raise WireV2Error("Invalid solid row.")
        quote = clause_at(row[0])
        stype, sid, notation = str(row[1]), str(row[2]), str(row[3]).replace("′", "'")
        if sid in seen_sids:
            raise WireV2Error(f"Duplicate solid_id {sid!r}: distinct solids must not share an ID.")
        seen_sids.add(sid)
        if stype == "sphere" and "cầu" not in quote.lower() and notation and notation not in quote:
            sph_matches = [
                c
                for c in clauses
                if "cầu" in c.lower()
                and notation in c.replace("′", "'")
                and not re.match(r"^\s*(?:hãy\s+)?(?:tính|tìm|xác\s+định|hỏi|cho\s+biết)\b", c, re.IGNORECASE)
            ]
            if len(sph_matches) == 1:
                quote = sph_matches[0]
        srec: dict[str, Any] = {"solid_id": sid, "solid_type": stype, "notation": notation, "quote": quote}
        if stype in ("pyramid", "prism"):
            if len(row) != 4:
                raise WireV2Error("Polyhedron row must have 4 items.")
        else:
            if len(row) < 6 or len(row) > 11:
                raise WireV2Error("Curved solid row must have 6..11 items.")
            opt_keys = ("radius", "height", "center", "circumscribes", "inscribed_in", "apex_or_top", "rim_point")
            for k_opt, val_opt in zip(opt_keys, row[4:]):
                if isinstance(val_opt, str) and val_opt.strip():
                    srec[k_opt] = val_opt.replace("′", "'").strip()
        solids_out.append(srec)
    if solids_out:
        out["solids"] = solids_out

    def _localize_premise_quote(p_kind: str, p_quote: str, p_args: dict[str, Any]) -> str:
        """Select a narrower verbatim comma/semicolon sub-span when multiple constructions share one sentence."""
        if p_kind not in (
            "midpoint", "point_is_midpoint", "orthogonal_projection", "orthogonal_projection_line",
            "point_is_foot", "centroid", "point_is_centroid", "intersect_line_line", "intersect_line_plane",
            "segment_length", "divide_segment", "point_divides_segment",
        ):
            return p_quote
        if "," not in p_quote and ";" not in p_quote:
            return p_quote
        req_pts: list[str] = []
        for v in p_args.values():
            if isinstance(v, list):
                req_pts.extend(str(x).replace("′", "'") for x in v)
            elif isinstance(v, str) and v not in ("s1", "s2") and re.fullmatch(r"[A-Z][0-9]*'?", v.replace("′", "'")):
                req_pts.append(v.replace("′", "'"))
        cue_map = {
            "midpoint": ("trung điểm", "chính giữa"),
            "point_is_midpoint": ("trung điểm", "chính giữa"),
            "orthogonal_projection": ("hình chiếu", "chiếu"),
            "orthogonal_projection_line": ("hình chiếu", "chiếu"),
            "point_is_foot": ("hình chiếu", "chân đường"),
            "centroid": ("trọng tâm",),
            "point_is_centroid": ("trọng tâm",),
            "intersect_line_line": ("giao điểm", "cắt"),
            "intersect_line_plane": ("giao điểm", "cắt"),
            "segment_length": ("=", "bằng", "dài", "cạnh", "chiều cao", "đường cao"),
        }
        cues = cue_map.get(p_kind, ())
        parts = [seg.strip() for seg in re.split(r"[,;]+", p_quote) if seg.strip()]
        best: str | None = None
        for seg in parts:
            seg_norm = seg.replace("′", "'")
            if seg not in problem_text:
                continue
            if cues and not any(c in seg.lower() for c in cues):
                continue
            if all(re.search(rf"(?<![A-Z0-9']){re.escape(pt)}(?![A-Z0-9'])", seg_norm) or pt in seg_norm for pt in req_pts):
                if best is None or len(seg) < len(best):
                    best = seg
        return best or p_quote

    # Premises
    premises_out: list[dict[str, Any]] = []
    for row in doc.get("p") or []:
        if not isinstance(row, list) or len(row) < 4:
            raise WireV2Error("Invalid premise row.")
        quote = clause_at(row[0])
        sid, kind = str(row[1]), str(row[2])
        if kind == "right_prism" and "xiên" in quote.lower() and "đứng" not in quote.lower():
            continue
        tail = row[3:]
        args: dict[str, Any] = {}
        if kind in _P_BASE_CHAIN:
            if not (1 <= len(tail) <= 2):
                raise WireV2Error(f"Premise {kind} arity mismatch.")
            min_v = 4 if kind in ("rectangle", "parallelogram", "base_is_rectangle", "rhombus") else 3
            args["vertices"] = _unpack_refs(tail[0], min_len=min_v)
            if len(tail) == 2:
                if kind not in _P_OPT_SIDE:
                    raise WireV2Error(f"Premise {kind} does not accept optional side.")
                args["side"] = str(tail[1]).strip()
        elif kind in _P_PT_CHAIN:
            if len(tail) != 2:
                raise WireV2Error(f"Premise {kind} expects 2 operands.")
            k1, k2 = _P_PT_CHAIN[kind]
            min_c = 3 if k2 in ("polygon", "base") else 2
            args[k1] = _single_ref(tail[0])
            args[k2] = _unpack_refs(tail[1], min_len=min_c)
        elif kind in _P_CHAIN_CHAIN:
            if len(tail) != 2:
                raise WireV2Error(f"Premise {kind} expects 2 operands.")
            k1, k2, n1, n2 = _P_CHAIN_CHAIN[kind]
            args[k1] = _unpack_refs(tail[0], min_len=n1)
            args[k2] = _unpack_refs(tail[1], min_len=n2)
        elif kind in _P_PT_PT:
            if len(tail) != 2:
                raise WireV2Error("Premise altitude expects 2 point operands.")
            k1, k2 = _P_PT_PT[kind]
            args[k1] = _single_ref(tail[0])
            args[k2] = _single_ref(tail[1])
        elif kind in _P_CHAIN_QTY:
            if len(tail) != 2:
                raise WireV2Error(f"Premise {kind} expects chain + value.")
            k1, k2, min_c, _ = _P_CHAIN_QTY[kind]
            args[k1] = _unpack_refs(tail[0], min_len=min_c)
            args[k2] = str(tail[1]).strip()
        elif kind in _P_QTY_ONLY:
            if len(tail) != 1:
                raise WireV2Error(f"Premise {kind} expects 1 value.")
            args["value"] = str(tail[0]).strip()
        elif kind in _P_TRI_SPEC:
            spec_fields = _P_TRI_SPEC[kind]
            if len(tail) != len(spec_fields):
                raise WireV2Error(f"Premise {kind} expects {len(spec_fields)} args.")
            for (fname, kind_tag, min_n), val in zip(spec_fields, tail):
                if kind_tag == "refs":
                    args[fname] = _unpack_refs(val, min_len=min_n or 2)
                elif kind_tag == "pt":
                    args[fname] = _single_ref(val)
                else:
                    sval = str(val).strip()
                    if fname == "value" and kind == "vertex_angle":
                        sval = re.sub(r"(?:°|\s*độ)$", "", sval, flags=re.IGNORECASE).strip()
                    args[fname] = sval
        elif kind in _P_QUAD_SPEC:
            spec_fields = _P_QUAD_SPEC[kind]
            if len(tail) != len(spec_fields):
                raise WireV2Error(f"Premise {kind} expects {len(spec_fields)} args.")
            for (fname, kind_tag, min_n), val in zip(spec_fields, tail):
                if kind_tag == "refs":
                    args[fname] = _unpack_refs(val, min_len=min_n or 2)
                elif kind_tag == "pt":
                    args[fname] = _single_ref(val)
                else:
                    args[fname] = str(val).strip()
        else:
            raise WireV2Error(f"Unknown premise kind {kind!r}.")
        loc_quote = _localize_premise_quote(kind, quote, args)
        premises_out.append({"kind": kind, "args": args, "quote": loc_quote, "solid_id": sid})

    # Grounded polyhedral prism header entailment (never guesses on oblique prisms or missing metrics)
    def _has_p(sk: str, kinds: tuple[str, ...]) -> bool:
        return any(p["solid_id"] == sk and p["kind"] in kinds for p in premises_out)

    for srec in solids_out:
        if srec["solid_type"] != "prism" or "." not in srec["notation"]:
            continue
        sq = srec["quote"]
        sq_low = sq.lower()
        if "xiên" in sq_low and "đứng" not in sq_low:
            continue
        if not re.search(r"lăng\s+trụ\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều|lăng\s+trụ\s+đứng|lập\s+phương|hộp\s+chữ\s+nhật", sq_low):
            continue
        sid = srec["solid_id"]
        left_s, right_s = srec["notation"].split(".", 1)
        b_verts = re.findall(r"[A-Z][0-9]*'*", left_s)
        t_verts = re.findall(r"[A-Z][0-9]*'*", right_s)
        if len(b_verts) < 3 or len(b_verts) != len(t_verts):
            continue
        if not _has_p(sid, ("right_prism",)):
            premises_out.append({"kind": "right_prism", "args": {"base": b_verts, "top": t_verts}, "quote": sq, "solid_id": sid})
        if "hộp chữ nhật" in sq_low and not _has_p(sid, ("rectangle", "base_is_rectangle")):
            premises_out.append({"kind": "rectangle", "args": {"vertices": b_verts}, "quote": sq, "solid_id": sid})
        if "lập phương" in sq_low:
            edge_m = re.findall(r"(?<![A-Za-z0-9'])(?:bằng\s+|cạnh\s+)(\d*(?:[.,]\d+)?[a-z]?(?:√\d+)?(?:/\d+)?)(?![A-Za-z0-9√'])", sq)
            has_non_edge = any(k in sq_low for k in ("đường chéo", "diện tích", "thể tích", "bán kính"))
            if not _has_p(sid, ("regular_polygon", "base_is_square")):
                if len(edge_m) == 1 and not has_non_edge:
                    val = edge_m[0].replace(",", ".")
                    premises_out.append({"kind": "regular_polygon", "args": {"vertices": b_verts, "side": val}, "quote": sq, "solid_id": sid})
                    if not _has_p(sid, ("segment_length",)):
                        premises_out.append({"kind": "segment_length", "args": {"segment": [b_verts[0], t_verts[0]], "value": val}, "quote": sq, "solid_id": sid})
                else:
                    premises_out.append({"kind": "regular_polygon", "args": {"vertices": b_verts}, "quote": sq, "solid_id": sid})
            if not _has_p(sid, ("equal_length", "equal_segments")):
                premises_out.append({"kind": "equal_length", "args": {"segment_a": [b_verts[0], t_verts[0]], "segment_b": [b_verts[0], b_verts[1]]}, "quote": sq, "solid_id": sid})
        elif re.search(r"lăng\s+trụ\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều", sq_low) and not _has_p(sid, ("regular_polygon", "base_is_square", "base_is_equilateral_triangle", "base_is_regular_polygon")):
            premises_out.append({"kind": "regular_polygon", "args": {"vertices": b_verts}, "quote": sq, "solid_id": sid})
    if premises_out:
        out["premises"] = premises_out

    # Described points (resolve leaves before depth-2 nested consumers)
    raw_d_items: list[tuple[int, str, str, dict[str, Any], list[str]]] = []
    for row in doc.get("d") or []:
        if not isinstance(row, list) or len(row) < 4:
            raise WireV2Error("Invalid described point row.")
        cid_val = row[0]
        _ = clause_at(cid_val)
        kind, did = str(row[1]), str(row[2])
        if kind not in facts.DESCRIBED_POINT_FIELDS:
            raise WireV2Error(f"Unknown described point kind {kind!r}.")
        field_shapes = facts.DESCRIBED_POINT_FIELDS[kind]
        tail = row[3:]
        if len(tail) != len(field_shapes):
            raise WireV2Error(f"Described point {kind} operand count mismatch.")
        d_fields: dict[str, Any] = {}
        flat_ops: list[str] = []
        for (fname, shape), val in zip(field_shapes.items(), tail):
            if shape == "pt":
                r = _single_ref(val)
                d_fields[fname] = r
                flat_ops.append(r)
            else:
                min_n = 3 if shape.startswith("labels3") else 2
                max_n = 3 if shape == "labels3" else (2 if shape == "pt2" else None)
                refs = _unpack_refs(val, min_len=min_n, max_len=max_n)
                d_fields[fname] = refs
                flat_ops.extend(refs)
        raw_d_items.append((cid_val, kind, did, d_fields, flat_ops))

    # Dependency depth bound check + topological quote extraction
    edges = {did: [op[1:] for op in ops if facts.is_described_ref(op)] for _, _, did, _, ops in raw_d_items}
    frontier = set(edges)
    for _ in range(facts.MAX_DESCRIBED_DEPTH):
        frontier = {child for pt in frontier for child in edges[pt] if child in edges}
    if frontier:
        raise WireV2Error("Described point dependency depth exceeds limit or contains a cycle.")

    resolved_quotes: dict[str, str] = {}
    remaining = list(raw_d_items)
    ordered_d_map: dict[str, dict[str, Any]] = {}
    for _pass in range(facts.MAX_DESCRIBED_DEPTH + 1):
        if not remaining:
            break
        nxt_rem = []
        progressed = False
        for item in remaining:
            cid_val, kind, did, d_fields, flat_ops = item
            deps = [op[1:] for op in flat_ops if facts.is_described_ref(op)]
            if any(dep not in resolved_quotes for dep in deps):
                nxt_rem.append(item)
                continue
            c_txt = clauses[cid_val]
            child_qs = [resolved_quotes[dep] for dep in deps]
            q_str = _match_descriptor_span(kind, flat_ops, c_txt, child_qs)
            resolved_quotes[did] = q_str
            ordered_d_map[did] = {"kind": kind, "described_id": did, "quote": q_str, **d_fields}
            progressed = True
        remaining = nxt_rem
        if not progressed and remaining:
            raise WireV2Error("Unresolvable or cyclic described point reference.")
    if raw_d_items:
        out["described_points"] = [ordered_d_map[did] for _, _, did, _, _ in raw_d_items]

    # Derived sections (fail-closed on duplicate section_id — never silently alias or merge)
    x_out: list[dict[str, Any]] = []
    seen_x_ids: set[str] = set()
    for row in doc.get("x") or []:
        if not isinstance(row, list) or len(row) < 5:
            raise WireV2Error("Invalid derived section row.")
        quote = clause_at(row[0])
        sid, pk, xid_raw, pname = str(row[1]), str(row[2]), str(row[3]), str(row[4]).replace("′", "'").strip()
        if xid_raw in seen_x_ids:
            raise WireV2Error(f"Duplicate section_id {xid_raw!r}: distinct sections must not share an ID.")
        seen_x_ids.add(xid_raw)
        xid = xid_raw
        xrec: dict[str, Any] = {"section_id": xid, "target_solid_id": sid, "plane_kind": pk, "quote": quote}
        if pname:
            xrec["plane_name"] = pname
        tail = row[5:]
        if pk in ("axial_section", "through_center"):
            if tail:
                raise WireV2Error(f"Section {pk} takes 5 elements.")
        elif pk == "at_distance_from_center":
            if len(tail) != 1:
                raise WireV2Error("at_distance_from_center requires distance.")
            xrec["distance_from_center"] = str(tail[0]).strip()
        elif pk == "parallel_to_base_at_distance":
            if len(tail) != 1:
                raise WireV2Error("parallel_to_base_at_distance requires distance.")
            xrec["distance_from_base"] = str(tail[0]).strip()
        elif pk == "parallel_to_base_at_ratio":
            if len(tail) != 1:
                raise WireV2Error("parallel_to_base_at_ratio requires ratio.")
            xrec["ratio_from_apex"] = str(tail[0]).strip()
        elif pk == "through_point_parallel_plane":
            if len(tail) != 2:
                raise WireV2Error("through_point_parallel_plane requires point + plane.")
            xrec["through_point"] = _single_ref(tail[0])
            xrec["parallel_plane"] = _unpack_refs(tail[1], min_len=3, max_len=3)
        elif pk == "through_point_perpendicular_line":
            if len(tail) != 2:
                raise WireV2Error("through_point_perpendicular_line requires point + line.")
            xrec["through_point"] = _single_ref(tail[0])
            xrec["perpendicular_line"] = _unpack_refs(tail[1], min_len=2, max_len=2)
        elif pk == "through_point_parallel_two_lines":
            if len(tail) != 3:
                raise WireV2Error("through_point_parallel_two_lines requires point + 2 lines.")
            xrec["through_point"] = _single_ref(tail[0])
            xrec["parallel_line_a"] = _unpack_refs(tail[1], min_len=2, max_len=2)
            xrec["parallel_line_b"] = _unpack_refs(tail[2], min_len=2, max_len=2)
        elif pk == "constrained":
            if len(tail) != 1 or not isinstance(tail[0], list) or not tail[0]:
                raise WireV2Error("constrained section requires non-empty constraints list.")
            cons: list[dict[str, Any]] = []
            for item in tail[0]:
                if not isinstance(item, list) or len(item) != 2:
                    raise WireV2Error("Invalid constrained plane constraint item.")
                ck = str(item[0])
                if ck not in facts.PLANE_CONSTRAINT_ARITY:
                    raise WireV2Error(f"Unsupported plane constraint kind {ck!r}.")
                lo, hi = facts.PLANE_CONSTRAINT_ARITY[ck]
                cons.append({"kind": ck, "operands": _unpack_refs(item[1], min_len=lo, max_len=hi)})
            xrec["constraints"] = cons
        else:
            raise WireV2Error(f"Unsupported section kind {pk!r}.")
        x_out.append(xrec)
    if x_out:
        out["derived_sections"] = x_out

    # Relations
    r_out: list[dict[str, Any]] = []
    for row in doc.get("r") or []:
        if not isinstance(row, list) or len(row) < 5:
            raise WireV2Error("Invalid relation row.")
        quote = clause_at(row[0])
        rk, rid = str(row[1]), str(row[2])
        tail = row[3:]
        rrec: dict[str, Any] = {"kind": rk, "relation_id": rid, "quote": quote}
        if rk in ("circumscribes", "inscribed_in"):
            if len(tail) != 2:
                raise WireV2Error(f"Relation {rk} expects solid_a, solid_b.")
            rrec["solid_a"], rrec["solid_b"] = str(tail[0]), str(tail[1])
        elif rk == "tangent_to":
            if not (3 <= len(tail) <= 4):
                raise WireV2Error("Relation tangent_to expects solid_a, solid_b, entity_b[, contact_ref].")
            rrec["solid_a"], rrec["solid_b"] = str(tail[0]), str(tail[1])
            rrec["entity_b"] = _unpack_refs(tail[2], min_len=3)
            if len(tail) == 4 and str(tail[3]).strip():
                rrec["contact_ref"] = _single_ref(tail[3])
        elif rk in ("parallel", "perpendicular"):
            if len(tail) != 2:
                raise WireV2Error(f"Relation {rk} expects 2 entities.")
            rrec["entity_a"] = _unpack_refs(tail[0], min_len=2)
            rrec["entity_b"] = _unpack_refs(tail[1], min_len=2)
        elif rk == "containment":
            if len(tail) != 2:
                raise WireV2Error("Relation containment expects container, member.")
            rrec["container_ref"], rrec["member_ref"] = _single_ref(tail[0]), _single_ref(tail[1])
        elif rk == "section_membership":
            if len(tail) != 2:
                raise WireV2Error("Relation section_membership expects section_id, member_refs.")
            rrec["section_id"] = str(tail[0])
            rrec["member_refs"] = _unpack_refs(tail[1], min_len=1)
        else:
            raise WireV2Error(f"Unsupported relation kind {rk!r}.")
        r_out.append(rrec)
    if r_out:
        out["relations"] = r_out

    # Simulation goals
    g_out: list[dict[str, Any]] = []
    used_gids: set[str] = set()
    for row in doc.get("g") or []:
        if not isinstance(row, list) or len(row) < 4:
            raise WireV2Error("Invalid simulation goal row.")
        quote = clause_at(row[0])
        gk, gid = str(row[1]), str(row[2])
        used_gids.add(gid)
        tail = row[3:]
        grec: dict[str, Any] = {"kind": gk, "goal_id": gid, "quote": quote}
        if gk == "construct_object":
            if len(tail) != 1:
                raise WireV2Error("construct_object expects target_solid_id.")
            grec["target_solid_id"] = str(tail[0])
            explicit_construct_sids.add(str(tail[0]))
        elif gk == "construct_plane_section":
            if len(tail) != 1:
                raise WireV2Error("construct_plane_section expects target_section_id.")
            grec["target_section_id"] = str(tail[0])
        elif gk == "construct_intersection_line":
            if not (2 <= len(tail) <= 3):
                raise WireV2Error("construct_intersection_line expects 2 planes[, target_solid_id].")
            grec["target_planes"] = [_unpack_refs(tail[0], min_len=3), _unpack_refs(tail[1], min_len=3)]
            if len(tail) == 3 and str(tail[2]).strip():
                grec["target_solid_id"] = str(tail[2]).strip()
        elif gk == "construct_common_perpendicular":
            if not (2 <= len(tail) <= 3):
                raise WireV2Error("construct_common_perpendicular expects 2 lines[, target_solid_id].")
            grec["target_lines"] = [_unpack_refs(tail[0], min_len=2), _unpack_refs(tail[1], min_len=2)]
            if len(tail) == 3 and str(tail[2]).strip():
                grec["target_solid_id"] = str(tail[2]).strip()
        elif gk == "highlight_geometry":
            if len(tail) != 1:
                raise WireV2Error("highlight_geometry expects target_refs.")
            grec["target_refs"] = _unpack_refs(tail[0], min_len=1)
        elif gk == "construct_derived_solid":
            if len(tail) != 4:
                raise WireV2Error("construct_derived_solid expects 4 targets.")
            grec["derived_solid_id"] = str(tail[0])
            if str(tail[1]).strip():
                grec["parent_solid_id"] = str(tail[1]).strip()
            grec["target_section_id"] = str(tail[2])
            grec["apex_ref"] = _single_ref(tail[3])
        else:
            raise WireV2Error(f"Unsupported simulation goal {gk!r}.")
        g_out.append(grec)

    # Auto-emit default primary construct_object for declared solids when unresolved is empty
    u_raw = doc.get("u") or []
    if solids_out and not u_raw:
        auto_goals: list[dict[str, Any]] = []
        idx = 1
        for s in solids_out:
            if s["solid_id"] in explicit_construct_sids:
                continue
            gid = "sg1" if idx == 1 and "sg1" not in used_gids else f"sg_obj_{idx}"
            while gid in used_gids:
                idx += 1
                gid = f"sg_obj_{idx}"
            used_gids.add(gid)
            auto_goals.append({"kind": "construct_object", "goal_id": gid, "target_solid_id": s["solid_id"], "quote": s["quote"]})
            idx += 1
        g_out = auto_goals + g_out
    if g_out:
        out["simulation_goals"] = g_out

    # Math goals
    m_out: list[dict[str, Any]] = []
    solid_ids = {s["solid_id"] for s in solids_out}
    section_ids = {x["section_id"] for x in x_out}
    for row in doc.get("m") or []:
        if not isinstance(row, list) or len(row) < 5:
            raise WireV2Error("Invalid math goal row.")
        quote = clause_at(row[0])
        if row[1] in ("volume_ratio", "residual_volume", "length_ratio", "area_ratio"):
            mk, gid = str(row[1]), str(row[2])
            tail = row[3:]
            if len(tail) != 2:
                raise WireV2Error(f"Math goal {mk} expects 2 args.")
            mrec: dict[str, Any] = {"kind": mk, "goal_id": gid, "quote": quote}
            if mk == "volume_ratio":
                mrec["numerator_solid_id"], mrec["denominator_solid_id"] = str(tail[0]), str(tail[1])
            elif mk == "residual_volume":
                mrec["parent_solid_id"], mrec["cut_solid_id"] = str(tail[0]), str(tail[1])
            elif mk == "length_ratio":
                mrec["numerator_segment"] = _unpack_refs(tail[0], min_len=2, max_len=2)
                mrec["denominator_segment"] = _unpack_refs(tail[1], min_len=2, max_len=2)
            elif mk == "area_ratio":
                mrec["numerator_polygon"] = _unpack_refs(tail[0], min_len=3)
                mrec["denominator_polygon"] = _unpack_refs(tail[1], min_len=3)
            m_out.append(mrec)
            continue

        sid, gtag, gid = str(row[1]), str(row[2]), str(row[3])
        tail = row[4:]
        if gtag == "volume":
            if len(tail) != 1:
                raise WireV2Error("volume goal expects 1 target.")
            tgt_s = str(tail[0])
            target = {"solid_id": tgt_s} if tgt_s in solid_ids else {"solid": tgt_s}
            gt = "volume"
        elif gtag in ("area", "lateral_area", "radius"):
            if len(tail) != 1:
                raise WireV2Error(f"{gtag} goal expects 1 target.")
            raw_t = tail[0]
            if isinstance(raw_t, str) and raw_t.startswith("sec:"):
                target = {"section_id": raw_t[4:]}
            elif isinstance(raw_t, str) and raw_t in section_ids:
                target = {"section_id": raw_t}
            elif (
                gtag == "area"
                and isinstance(raw_t, str)
                and raw_t in solid_ids
                and len(section_ids) == 1
                and any(w in quote.lower() for w in ("thiết diện", "mặt cắt"))
            ):
                target = {"section_id": next(iter(section_ids))}
            elif isinstance(raw_t, str) and raw_t in solid_ids:
                target = {"solid": raw_t}
            elif gtag == "area":
                target = {"polygon": _unpack_refs(raw_t, min_len=3)}
            else:
                target = {"solid": str(raw_t)}
            gt = gtag
        elif gtag == "len":
            if len(tail) != 1:
                raise WireV2Error("len goal expects segment target.")
            target = {"segment": _unpack_refs(tail[0], min_len=2, max_len=2)}
            gt = "distance"
        elif gtag == "dist_pt_plane":
            if len(tail) != 2:
                raise WireV2Error("dist_pt_plane expects point, plane.")
            target = {"point": _single_ref(tail[0]), "plane": _unpack_refs(tail[1], min_len=3)}
            gt = "distance"
        elif gtag == "dist_pt_line":
            if len(tail) != 2:
                raise WireV2Error("dist_pt_line expects point, line.")
            target = {"point": _single_ref(tail[0]), "line": _unpack_refs(tail[1], min_len=2, max_len=2)}
            gt = "distance"
        elif gtag == "dist_lines":
            if len(tail) != 2:
                raise WireV2Error("dist_lines expects 2 lines.")
            target = {"line1": _unpack_refs(tail[0], min_len=2, max_len=2), "line2": _unpack_refs(tail[1], min_len=2, max_len=2)}
            gt = "distance"
        elif gtag == "dist_line_plane":
            if len(tail) != 2:
                raise WireV2Error("dist_line_plane expects line, plane.")
            target = {"line": _unpack_refs(tail[0], min_len=2, max_len=2), "plane": _unpack_refs(tail[1], min_len=3)}
            gt = "distance"
        elif gtag == "dist_planes":
            if len(tail) != 2:
                raise WireV2Error("dist_planes expects 2 planes.")
            target = {"plane1": _unpack_refs(tail[0], min_len=3), "plane2": _unpack_refs(tail[1], min_len=3)}
            gt = "distance"
        elif gtag == "ang_lp":
            if len(tail) != 2:
                raise WireV2Error("ang_lp expects line, plane.")
            target = {"line": _unpack_refs(tail[0], min_len=2, max_len=2), "plane": _unpack_refs(tail[1], min_len=3)}
            gt = "angle"
        elif gtag == "ang_pp":
            if len(tail) != 2:
                raise WireV2Error("ang_pp expects 2 planes.")
            target = {"plane1": _unpack_refs(tail[0], min_len=3), "plane2": _unpack_refs(tail[1], min_len=3)}
            gt = "angle"
        elif gtag == "ang_ll":
            if len(tail) != 2:
                raise WireV2Error("ang_ll expects 2 lines.")
            target = {"line1": _unpack_refs(tail[0], min_len=2, max_len=2), "line2": _unpack_refs(tail[1], min_len=2, max_len=2)}
            gt = "angle"
        else:
            raise WireV2Error(f"Unsupported math goal tag {gtag!r}.")
        m_out.append({"kind": "measurement", "goal_id": gid, "goal_type": gt, "target": target, "solid_id": sid, "quote": quote})
    if m_out:
        out["math_goals"] = m_out

    # Unresolved
    u_out: list[dict[str, Any]] = []
    for row in u_raw:
        if not isinstance(row, list) or len(row) < 3 or len(row) > 5:
            raise WireV2Error("Invalid unresolved row.")
        quote = clause_at(row[0])
        uk, uid = str(row[1]), str(row[2])
        urec: dict[str, Any] = {"kind": uk, "unresolved_id": uid, "quote": quote}
        if len(row) >= 4 and isinstance(row[3], str) and row[3].strip():
            urec["subject_ref"] = row[3].strip()
        if len(row) == 5:
            if not isinstance(row[4], list) or not all(isinstance(x, str) and x.strip() for x in row[4]):
                raise WireV2Error("Invalid unresolved missing_roles.")
            urec["missing_roles"] = [x.strip() for x in row[4]]
        u_out.append(urec)
    if u_out:
        out["unresolved"] = u_out

    if (lu := _infer_length_unit(out)) is not None:
        out["length_unit"] = lu

    out = _prime_norm(out)
    facts.parse_typed_fact_next_v2(out)
    return out


# ── Strictly Typed GBNF Grammar (zero free-form dicts) ───────────────────────────────
@lru_cache(maxsize=1)
def build_grammar() -> str:
    """Strictly typed, closed-enum, closed-arity GBNF for compact_clause_refs_v2."""
    def lit(s: str) -> str:
        return json.dumps(s, ensure_ascii=False)

    def alts(items) -> str:
        return " | ".join(lit(_compact_json(x)) for x in items)

    sec_clauses = "".join(
        f' (comma {lit(_compact_json(sec))} sep "[" ws (row-{sec} (comma row-{sec})*)? "]" ws)?'
        for sec in ("s", "p", "d", "x", "r", "g", "m", "u")
    )
    root = f'root ::= "{{" ws {lit(_compact_json("v"))} sep {lit(_compact_json(WIRE_VERSION))}{sec_clauses} "}}" ws'

    p_base_noside = alts(sorted(_P_BASE_CHAIN - _P_OPT_SIDE))
    p_base_side = alts(sorted(_P_OPT_SIDE))
    p_ptc_seg = alts(["base_is_right_triangle", "midpoint", "point_is_midpoint", "right_angle"])
    p_ptc_poly = alts(["centroid", "point_is_centroid", "regular_pyramid"])
    p_cc_ss = alts(["equal_length", "equal_segments", "line_perp_line", "perpendicular_lines"])
    p_cc_sp = alts(["line_perp_plane", "perpendicular_line_plane"])
    p_cc_pp = alts(["face_perpendicular_base", "plane_perp_base", "right_prism"])
    p_pt_pt = alts(sorted(_P_PT_PT))
    p_cq_seg = alts(["segment_length"])
    p_cq_poly = alts(["face_area"])
    p_qty_only = alts(sorted(_P_QTY_ONLY))
    p_tri_ppp = alts(["point_reflection"])
    p_tri_ppr_p = alts(["orthogonal_projection", "point_is_foot"])
    p_tri_ppr_l = alts(["orthogonal_projection_line"])
    p_tri_prr_ll = alts(["intersect_line_line"])
    p_tri_prr_lp = alts(["intersect_line_plane"])
    p_tri_prq = alts(["divide_segment", "point_divides_segment", "vertex_angle"])
    p_tri_rrq_ll = alts(["line_line_angle", "segment_ratio"])
    p_tri_rrq_lp = alts(["line_plane_angle"])
    p_tri_rrq_pp = alts(["plane_plane_angle"])
    p_tri_rrr = alts(["isosceles_trapezoid", "trapezoid"])
    p_quad = alts(sorted(_P_QUAD_SPEC))
    u_roles = alts(sorted(facts.MISSING_ROLES))

    rules = f'''
ws ::= [ \\t\\r\\n]*
comma ::= "," ws
sep ::= ":" ws
cid ::= ([0-9] | [12][0-9] | "3"[01]) ws
sid ::= "\\"s" [1-9] [0-9]? "\\"" ws
id-tok ::= "\\"" [a-z] [A-Za-z0-9_]{{0,15}} "\\"" ws
vlabel-core ::= [A-Z] [0-9]* ("'" | "′")?
qual-core ::= "s" [1-9] [0-9]? "::" vlabel-core
dref-core ::= "@" [A-Za-z] [A-Za-z0-9_]{{0,24}}
vlabel ::= "\\"" vlabel-core "\\"" ws
ptref ::= "\\"" (vlabel-core | qual-core | dref-core) "\\"" ws
plane-pt ::= "\\"" (vlabel-core | qual-core) "\\"" ws
opt-pname ::= ("\\"" vlabel-core "\\"" ws) | "\\"α\\"" ws | "\\"\\"" ws
opt-curved-tail ::= ("\\"" (vlabel-core | qual-core | dref-core) "\\"" ws) | sid | "\\"\\"" ws
tok ::= "\\"" [@A-Za-z0-9_.′'():*+/-]{{1,32}} "\\"" ws
opt-tok ::= "\\"" [@A-Za-z0-9_.′'():*+/-]{{0,32}} "\\"" ws
qty ::= "\\"" [A-Za-z0-9.,√π°^²³'()/* +-]{{1,28}} "\\"" ws
opt-qty ::= "\\"" [A-Za-z0-9.,√π°^²³'()/* +-]{{0,28}} "\\"" ws
subj ::= vlabel | "\\"\\"" ws
role ::= ({u_roles}) ws
role-list ::= "[" ws (role (comma role)*)? "]" ws
seg-chain ::= "\\"" vlabel-core vlabel-core "\\"" ws
seg-ref ::= seg-chain | ("[" ws ptref comma ptref "]" ws)
poly3-chain ::= "\\"" vlabel-core vlabel-core vlabel-core "\\"" ws
poly3-ref ::= poly3-chain | ("[" ws ptref comma ptref comma ptref "]" ws)
plane3-ref ::= poly3-chain | ("[" ws plane-pt comma plane-pt comma plane-pt "]" ws)
plane-chain ::= "\\"" vlabel-core vlabel-core vlabel-core vlabel-core* "\\"" ws
plane-ref ::= plane-chain | ("[" ws plane-pt comma plane-pt comma plane-pt (comma plane-pt)* "]" ws)
poly-ref ::= plane-chain | ("[" ws ptref comma ptref comma ptref (comma ptref)* "]" ws)
ref2plus ::= seg-ref | poly-ref
any-ref ::= ptref | seg-ref | poly-ref
sec-tgt ::= "\\"sec:" [A-Za-z0-9_]+ "\\"" ws

row-s ::= "[" ws cid comma (s-poly-tail | s-curved-tail) "]" ws
s-poly-tail ::= ("\\"pyramid\\"" | "\\"prism\\"") ws comma sid comma tok
s-curved-tail ::= ("\\"cone\\"" | "\\"cylinder\\"" | "\\"sphere\\"" | "\\"cone_frustum\\"") ws comma sid comma tok comma opt-qty comma opt-qty (comma opt-curved-tail (comma opt-curved-tail (comma opt-curved-tail (comma opt-curved-tail (comma opt-curved-tail)?)?)?)?)?

row-p ::= "[" ws cid comma sid comma (p-base | p-ptc | p-cc | p-pp | p-cq | p-q | p-tri | p-quad) "]" ws
p-base ::= (({p_base_noside}) ws comma poly-ref) | (({p_base_side}) ws comma poly-ref (comma qty)?)
p-ptc ::= (({p_ptc_seg}) ws comma ptref comma seg-ref) | (({p_ptc_poly}) ws comma ptref comma poly-ref)
p-cc ::= (({p_cc_ss}) ws comma seg-ref comma seg-ref) | (({p_cc_sp}) ws comma seg-ref comma plane-ref) | (({p_cc_pp}) ws comma plane-ref comma plane-ref)
p-pp ::= ({p_pt_pt}) ws comma ptref comma ptref
p-cq ::= (({p_cq_seg}) ws comma seg-ref comma qty) | (({p_cq_poly}) ws comma poly-ref comma qty)
p-q ::= ({p_qty_only}) ws comma qty
p-tri ::= (({p_tri_ppp}) ws comma ptref comma ptref comma ptref) | (({p_tri_ppr_p}) ws comma ptref comma ptref comma plane-ref) | (({p_tri_ppr_l}) ws comma ptref comma ptref comma seg-ref) | (({p_tri_prr_ll}) ws comma ptref comma seg-ref comma seg-ref) | (({p_tri_prr_lp}) ws comma ptref comma seg-ref comma plane-ref) | (({p_tri_prq}) ws comma ptref comma seg-ref comma qty) | (({p_tri_rrq_ll}) ws comma seg-ref comma seg-ref comma qty) | (({p_tri_rrq_lp}) ws comma seg-ref comma plane-ref comma qty) | (({p_tri_rrq_pp}) ws comma plane-ref comma plane-ref comma qty) | (({p_tri_rrr}) ws comma poly-ref comma seg-ref comma seg-ref)
p-quad ::= ({p_quad}) ws comma ptref comma seg-ref comma ptref comma qty

row-d ::= "[" ws cid comma (d-mid | d-tri | d-proj-p | d-proj-l | d-ill | d-ilp) "]" ws
d-mid ::= "\\"midpoint\\"" ws comma id-tok comma seg-ref
d-tri ::= ("\\"centroid\\"" | "\\"orthocenter\\"" | "\\"circumcenter\\"") ws comma id-tok comma poly3-ref
d-proj-p ::= "\\"orthogonal_projection\\"" ws comma id-tok comma ptref comma plane-ref
d-proj-l ::= "\\"orthogonal_projection_line\\"" ws comma id-tok comma ptref comma seg-ref
d-ill ::= "\\"intersect_line_line\\"" ws comma id-tok comma seg-ref comma seg-ref
d-ilp ::= "\\"intersect_line_plane\\"" ws comma id-tok comma seg-ref comma plane-ref

row-x ::= "[" ws cid comma sid comma (x-zero | x-dist | x-pt2-plane | x-pt2-line | x-pt3 | x-con) "]" ws
x-zero ::= ("\\"axial_section\\"" | "\\"through_center\\"") ws comma id-tok comma opt-pname
x-dist ::= ("\\"at_distance_from_center\\"" | "\\"parallel_to_base_at_distance\\"" | "\\"parallel_to_base_at_ratio\\"") ws comma id-tok comma opt-pname comma qty
x-pt2-plane ::= "\\"through_point_parallel_plane\\"" ws comma id-tok comma opt-pname comma ptref comma plane3-ref
x-pt2-line ::= "\\"through_point_perpendicular_line\\"" ws comma id-tok comma opt-pname comma ptref comma seg-ref
x-pt3 ::= "\\"through_point_parallel_two_lines\\"" ws comma id-tok comma opt-pname comma ptref comma seg-ref comma seg-ref
x-con ::= "\\"constrained\\"" ws comma id-tok comma opt-pname comma "[" ws con-item (comma con-item)* "]" ws
con-item ::= "[" ws (("\\"contains_points\\"" ws comma any-ref) | ("\\"parallel_to_line\\"" ws comma seg-ref) | ("\\"perpendicular_to_plane\\"" ws comma plane-ref)) "]" ws

row-r ::= "[" ws cid comma (r-pair-sid | r-pair-ent | r-pair-con | r-pair-sec | r-tan-tail) "]" ws
r-pair-sid ::= ("\\"circumscribes\\"" | "\\"inscribed_in\\"") ws comma id-tok comma sid comma sid
r-pair-ent ::= ("\\"parallel\\"" | "\\"perpendicular\\"") ws comma id-tok comma ref2plus comma ref2plus
r-pair-con ::= "\\"containment\\"" ws comma id-tok comma (ptref | sid) comma (ptref | sid)
r-pair-sec ::= "\\"section_membership\\"" ws comma id-tok comma id-tok comma any-ref
r-tan-tail ::= "\\"tangent_to\\"" ws comma id-tok comma sid comma sid comma plane-ref (comma ptref)?

row-g ::= "[" ws cid comma (g-obj | g-sec | g-hi | g-pair-tail | g-der-tail) "]" ws
g-obj ::= "\\"construct_object\\"" ws comma id-tok comma sid
g-sec ::= "\\"construct_plane_section\\"" ws comma id-tok comma id-tok
g-hi ::= "\\"highlight_geometry\\"" ws comma id-tok comma any-ref
g-pair-tail ::= "\\"construct_intersection_line\\"" ws comma id-tok comma plane-ref comma plane-ref (comma sid)?
g-der-tail ::= "\\"construct_derived_solid\\"" ws comma id-tok comma (id-tok | sid) comma (sid | "\\"\\"" ws) comma id-tok comma ptref

row-m ::= "[" ws cid comma (m-ratio-sid | m-ratio-seg | m-ratio-poly | sid comma (m-vol | m-area | m-lat-rad | m-len | m-pt-plane | m-pt-line | m-ll | m-lp | m-pp)) "]" ws
m-vol ::= "\\"volume\\"" ws comma id-tok comma (sid | tok)
m-area ::= "\\"area\\"" ws comma id-tok comma (sec-tgt | sid | poly-ref)
m-lat-rad ::= ("\\"lateral_area\\"" | "\\"radius\\"") ws comma id-tok comma (sec-tgt | sid | tok)
m-len ::= "\\"len\\"" ws comma id-tok comma seg-ref
m-pt-plane ::= "\\"dist_pt_plane\\"" ws comma id-tok comma ptref comma plane-ref
m-pt-line ::= "\\"dist_pt_line\\"" ws comma id-tok comma ptref comma seg-ref
m-ll ::= ("\\"dist_lines\\"" | "\\"ang_ll\\"") ws comma id-tok comma seg-ref comma seg-ref
m-lp ::= ("\\"dist_line_plane\\"" | "\\"ang_lp\\"") ws comma id-tok comma seg-ref comma plane-ref
m-pp ::= ("\\"dist_planes\\"" | "\\"ang_pp\\"") ws comma id-tok comma plane-ref comma plane-ref
m-ratio-sid ::= ("\\"volume_ratio\\"" | "\\"residual_volume\\"") ws comma id-tok comma sid comma sid
m-ratio-seg ::= "\\"length_ratio\\"" ws comma id-tok comma seg-ref comma seg-ref
m-ratio-poly ::= "\\"area_ratio\\"" ws comma id-tok comma poly-ref comma poly-ref

row-u ::= "[" ws cid comma ("\\"ambiguous\\"" | "\\"missing_operand\\"" | "\\"unrecognized_term\\"" | "\\"unsupported\\"") ws comma id-tok comma subj (comma role-list)? "]" ws
'''
    return (root + "\n" + rules.strip()).strip()


def build_grammar_for_source(problem_text: str) -> str:
    """Context-conditioned dynamic GBNF for `compact_clause_refs_v2`.

    Bounds `cid`, whitespace (`ws ::= ""`), allowed solid families (preventing curved hallucinations on pure
    polyhedra), harvested point tokens, solid notations, and source-grounded quantity tokens without changing the
    `r2` wire contract.
    """
    clauses = split_verbatim_clauses(problem_text)
    low = problem_text.lower()

    def lit(s: str) -> str:
        return json.dumps(s, ensure_ascii=False)

    def alts(items: list[str]) -> str:
        uniq = list(dict.fromkeys(items))
        return " | ".join(lit(_compact_json(x)) for x in uniq)

    cid_rule = " | ".join(lit(str(i)) for i in range(len(clauses)))

    # Source-grounded curved solid gating (never confuse "lăng trụ" prism with cylinder)
    curved_kinds: list[str] = []
    if re.search(r"\b(?:hình|khối)\s+nón\s+cụt\b", low):
        curved_kinds.append("cone_frustum")
    if re.search(r"\b(?:hình|khối)\s+nón\b(?!\s+cụt)", low):
        curved_kinds.append("cone")
    if re.search(r"\b(?:hình|khối)\s+trụ\b|trụ\s+tròn\s+xoay", low):
        curved_kinds.append("cylinder")
    if re.search(r"\b(?:hình|khối|mặt)\s+cầu\b|bán\s+kính\s+mặt\s+cầu|ngoại\s+tiếp|nội\s+tiếp", low):
        curved_kinds.append("sphere")

    poly_kinds = []
    if any(k in low for k in ("chóp", "tứ diện")):
        poly_kinds.append("pyramid")
    if any(k in low for k in ("lăng trụ", "lập phương", "hộp chữ nhật", "hình hộp")):
        poly_kinds.append("prism")
    if not poly_kinds and not curved_kinds:
        poly_kinds = ["pyramid", "prism"]

    # Harvest source points, solid notations, and numeric/symbolic quantities cleanly (never harvest Vietnamese words)
    norm_src = problem_text.replace("′", "'")
    pt_tokens: list[str] = []
    for tok in re.findall(r"[A-Z][0-9]*'?(?![a-zà-ỹ])", norm_src):
        if tok not in pt_tokens:
            pt_tokens.append(tok)
    if "′" in problem_text:
        for tok in list(pt_tokens):
            if "'" in tok:
                p_tok = tok.replace("'", "′")
                if p_tok not in pt_tokens:
                    pt_tokens.append(p_tok)

    solid_toks: list[str] = []
    explicit_poly_solids: list[str] = []
    for sm in re.findall(r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'])[A-Z][A-Z0-9']*\.[A-Z][A-Z0-9']*(?![A-Za-zÀ-Ỹà-ỹ0-9'])", norm_src):
        if sm not in solid_toks:
            solid_toks.append(sm)
            explicit_poly_solids.append(sm)
    for tm in re.finditer(
        r"\b(?:tứ\s+diện(?:\s+đều)?|lăng\s+trụ(?:\s+đứng|\s+đều|\s+xiên)?|hình\s+lập\s+phương|khối\s+lập\s+phương|hình\s+hộp(?:\s+chữ\s+nhật)?|khối\s+hộp(?:\s+chữ\s+nhật)?)\s+([A-Z][0-9']*(?:[A-Z][0-9']*){2,7})(?![A-Za-zÀ-Ỹà-ỹ0-9'])",
        norm_src,
        re.IGNORECASE | re.UNICODE,
    ):
        cand = tm.group(1)
        if len(re.findall(r"[A-Z][0-9]*'?", cand)) >= 4 and cand not in solid_toks:
            solid_toks.append(cand)
            explicit_poly_solids.append(cand)
    if "′" in problem_text:
        for tok in list(solid_toks):
            if "'" in tok:
                p_tok = tok.replace("'", "′")
                if p_tok not in solid_toks:
                    solid_toks.append(p_tok)
    if not solid_toks and not curved_kinds:
        for m4 in re.findall(r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'])[A-Z][0-9']*(?:[A-Z][0-9']*){3,7}(?![A-Za-zÀ-Ỹà-ỹ0-9'])", norm_src):
            if m4 not in solid_toks:
                solid_toks.append(m4)
    if curved_kinds:
        for p in pt_tokens:
            for c_lit in (p, f"({p})", f"({p};{p})"):
                if c_lit not in solid_toks:
                    solid_toks.append(c_lit)
        if "()" not in solid_toks:
            solid_toks.append("()")

    is_multi_solid = (
        len(explicit_poly_solids) >= 2
        or (bool(poly_kinds) and bool(curved_kinds))
        or len(curved_kinds) >= 2
        or any(w in low for w in ("ngoại tiếp", "nội tiếp", "tiếp xúc", "tỉ số thể tích", "tỷ số thể tích", "phần còn lại", "thể tích phần"))
    )
    # Dynamic r2 GBNF allocates up to 2 solids (s1..s2) and up to 2 derived sections (sec1..sec2).
    section_mentions = len(re.findall(r"(?:thiết\s+diện|mặt\s+cắt)", low))
    distinct_plane_tokens = set(re.findall(r"\(([A-Zα-ωΑ-Ω][A-Z0-9'α-ωΑ-Ω]*)\)", norm_src))
    is_multi_section = (
        any(
            w in low
            for w in ("hai thiết diện", "2 thiết diện", "thiết diện thứ hai", "hai mặt cắt", "hai mặt phẳng cắt")
        )
        or (section_mentions >= 2 and len(distinct_plane_tokens) >= 2)
    )

    qty_tokens: list[str] = []
    raw_qtys = re.findall(
        r"(?<![A-Za-zÀ-Ỹà-ỹ])(?:\d+(?:[.,]\d+)?\s*)?(?:a(?:\s*√\s*\d+)?|\d+(?:[.,]\d+)?(?:\s*√\s*\d+)?)(?:/\d+)?(?![A-Za-zÀ-Ỹà-ỹ])",
        norm_src,
    )
    for rq in raw_qtys:
        cq = "".join(rq.split()).rstrip(".,;:")
        if not cq:
            continue
        if len(cq) <= 18 and re.fullmatch(r"[A-Za-z0-9.,√π^²³()/+-]+", cq):
            if cq not in qty_tokens:
                qty_tokens.append(cq)
    for qd in re.findall(r"\b(\d+(?:[.,]\d+)?)\s*(?:°|độ)\b", norm_src, re.IGNORECASE):
        qdn = qd.replace(",", ".")
        if qdn not in qty_tokens:
            qty_tokens.append(qdn)
    _has_ratio_cue = any(w in low for w in ("nửa", "gấp đôi", "hai lần", "ba lần", "chia", "tỉ số", "tỷ số"))
    _has_unit_cue = ("đơn vị" in low) or ("lập phương" in low and not qty_tokens)
    for base_q in ("1", "2", "3", "4", "1/2", "1/3", "2/3", "3/2", "a", "2a", "30", "45", "60", "90"):
        if base_q in qty_tokens:
            continue
        _literal_hit = bool(re.search(rf"(?<![0-9A-Za-zÀ-ỹ]){re.escape(base_q)}(?![0-9A-Za-zÀ-ỹ])", norm_src))
        _ratio_hit = _has_ratio_cue and base_q in ("1", "2", "3", "4", "1/2", "1/3", "2/3", "3/2", "a")
        _unit_hit = _has_unit_cue and base_q in ("1", "a")
        if _literal_hit or _ratio_hit or _unit_hit:
            qty_tokens.append(base_q)
    if not qty_tokens:
        qty_tokens = ["a", "1", "2"]

    vlabel_core_def = (
        "vlabel-core ::= " + " | ".join(lit(tok) for tok in dict.fromkeys(pt_tokens))
        if pt_tokens
        else 'vlabel-core ::= [A-Z] [0-9]* ("\'" | "′")?'
    )
    poly_tok_rule = alts(solid_toks) if solid_toks else '"\\"" [@A-Za-z0-9_.′\'():*+/-]{1,24} "\\""'
    qty_rule = alts(qty_tokens)
    opt_qty_rule = f'({qty_rule}) | {lit(_compact_json(""))}'

    has_section_cue = any(
        k in low
        for k in (
            "thiết diện", "mặt cắt", "qua trục", "cắt bởi", "khi cắt", "cắt hình", "cắt khối",
            "song song với mặt đáy", "cách đáy", "cách tâm", "cách trục", "nối tiếp",
        )
    )
    has_inter_cue = "giao tuyến" in low
    has_construct_only_cue = any(
        k in low for k in ("dựng ", "vẽ ", "mô phỏng", "chỉ ra", "chỉ cần vẽ", "chỉ cần dựng", "không cần tính")
    )
    has_sec_or_con = has_section_cue or bool(curved_kinds) or is_multi_solid
    has_goal_g = has_section_cue or has_inter_cue or has_construct_only_cue
    allowed_secs = (
        ["s", "p", "d"]
        + (["x"] if has_sec_or_con else [])
        + ["r"]
        + (["g"] if has_goal_g else [])
        + ["m", "u"]
    )
    sec_clauses_list: list[str] = []
    for sec in allowed_secs:
        if sec == "s":
            s_body = "(row-s (comma row-s)?)?" if is_multi_solid else "row-s?"
            sec_clauses_list.append(f' (comma {lit(_compact_json(sec))} sep "[" {s_body} "]")?')
        else:
            sec_clauses_list.append(f' (comma {lit(_compact_json(sec))} sep "[" (row-{sec} (comma row-{sec})*)? "]")?')
    sec_clauses = "".join(sec_clauses_list)
    root = f'root ::= "{{" {lit(_compact_json("v"))} sep {lit(_compact_json(WIRE_VERSION))}{sec_clauses} "}}"'

    g_tails = ["g-obj"] + (["g-sec"] if has_section_cue else []) + ["g-hi"] + (["g-pair-tail"] if has_inter_cue else []) + (["g-der-tail"] if (has_section_cue and is_multi_solid) else [])
    g_body_expr = " | ".join(g_tails)
    m_vol_tgt = "sid" if not is_multi_solid else "(sid | poly-tok)"

    noside_ops = [op for op in sorted(_P_BASE_CHAIN - _P_OPT_SIDE) if (op != "parallelogram" or "bình hành" in low) and (op not in ("rectangle", "base_is_rectangle") or "chữ nhật" in low)]
    side_ops = [op for op in sorted(_P_OPT_SIDE) if (op != "rhombus" or "thoi" in low)]
    if not side_ops:
        side_ops = sorted(_P_OPT_SIDE)
    p_base_noside = alts(noside_ops) if noside_ops else ""
    p_base_side = alts(side_ops)
    p_ptc_seg = alts(["base_is_right_triangle", "midpoint", "point_is_midpoint", "right_angle"])
    p_ptc_poly = alts(["centroid", "point_is_centroid", "regular_pyramid"])
    p_cc_ss = alts(["equal_length", "equal_segments", "line_perp_line", "perpendicular_lines"])
    p_cc_sp = alts(["line_perp_plane", "perpendicular_line_plane"])
    is_oblique_prism = ("lăng trụ xiên" in low) or (
        "lăng trụ" in low
        and "hình chiếu" in low
        and not any(w in low for w in ("đứng", "đều", "lập phương", "hộp chữ nhật"))
    )
    cc_pp_ops = ["face_perpendicular_base", "plane_perp_base"] + ([] if is_oblique_prism else ["right_prism"])
    p_cc_pp = alts(cc_pp_ops)
    p_pt_pt = alts(sorted(_P_PT_PT))
    p_cq_seg = alts(["segment_length"])
    p_cq_poly = alts(["face_area"])
    p_qty_only = alts(sorted(_P_QTY_ONLY))
    p_tri_ppp = alts(["point_reflection"])
    p_tri_ppr_p = alts(["orthogonal_projection", "point_is_foot"])
    p_tri_ppr_l = alts(["orthogonal_projection_line"])
    p_tri_prr_ll = alts(["intersect_line_line"])
    p_tri_prr_lp = alts(["intersect_line_plane"])
    p_tri_prq = alts(["divide_segment", "point_divides_segment", "vertex_angle"])
    p_tri_rrq_ll = alts(["line_line_angle", "segment_ratio"])
    p_tri_rrq_lp = alts(["line_plane_angle"])
    p_tri_rrq_pp = alts(["plane_plane_angle"])
    has_trapezoid = "thang" in low
    p_tri_rrr = alts(["isosceles_trapezoid", "trapezoid"]) if has_trapezoid else ""
    p_quad = alts(sorted(_P_QUAD_SPEC))
    u_roles = alts(sorted(facts.MISSING_ROLES))
    sid_rule = '"\\"s1\\"" | "\\"s2\\""' if is_multi_solid else '"\\"s1\\""'
    sec_id_rule = '"\\"sec1\\"" | "\\"sec2\\""' if is_multi_section else '"\\"sec1\\""'
    sec_tgt_rule = '"\\"sec:sec1\\"" | "\\"sec:sec2\\""' if is_multi_section else '"\\"sec:sec1\\""'
    qual_prefix = '("s1" | "s2")' if is_multi_solid else '"s1"'
    p_base_body = f'(({p_base_noside}) comma poly-ref) | (({p_base_side}) comma poly-ref (comma qty)?)' if p_base_noside else f'(({p_base_side}) comma poly-ref (comma qty)?)'
    p_tri_trap = f' | (({p_tri_rrr}) comma quad-ref comma seg-ref comma seg-ref)' if p_tri_rrr else ""
    has_plane_in_src = any(w in low for w in ("mặt", "đáy", "("))
    m_lp_branch = " | m-lp" if has_plane_in_src else ""
    m_pp_branch = " | m-pp" if has_plane_in_src else ""
    if not curved_kinds and has_section_cue:
        m_area_tgt_expr = "(sec-tgt | poly-ref)"
    elif not curved_kinds:
        m_area_tgt_expr = "poly-ref"
    else:
        m_area_tgt_expr = "(sec-tgt | sid | poly-ref)"

    s_tails: list[str] = []
    if poly_kinds:
        s_tails.append("s-poly-tail")
    if curved_kinds:
        s_tails.append("s-curved-tail")
    if not s_tails:
        s_tails = ["s-poly-tail"]

    poly_tail_def = (
        f's-poly-tail ::= ({alts(poly_kinds)}) comma sid comma poly-tok'
        if poly_kinds
        else 's-poly-tail ::= "\\"prism\\"" comma sid comma poly-tok'
    )
    curved_tail_def = (
        f's-curved-tail ::= ({alts(curved_kinds)}) comma sid comma tok comma opt-qty comma opt-qty (comma opt-curved-tail (comma opt-curved-tail (comma opt-curved-tail (comma opt-curved-tail (comma opt-curved-tail)?)?)?)?)?'
        if curved_kinds
        else ""
    )

    rules = f'''
ws ::= ""
comma ::= ","
sep ::= ":"
cid ::= ({cid_rule})
sid ::= {sid_rule}
sec-id ::= {sec_id_rule}
id-tok ::= "\\"" [a-z] [A-Za-z0-9_]{{0,11}} "\\""
{vlabel_core_def}
qual-core ::= {qual_prefix} "::" vlabel-core
dref-core ::= "@" [A-Za-z] [A-Za-z0-9_]{{0,16}}
vlabel ::= "\\"" vlabel-core "\\""
ptref ::= "\\"" (vlabel-core | qual-core | dref-core) "\\""
plane-pt ::= "\\"" (vlabel-core | qual-core | dref-core) "\\""
opt-pname ::= vlabel | "\\"α\\"" | "\\"β\\"" | "\\"P\\"" | "\\"Q\\"" | "\\"\\""
opt-curved-tail ::= ptref | sid | "\\"\\""
poly-tok ::= {poly_tok_rule}
tok ::= {poly_tok_rule}
qty ::= {qty_rule}
opt-qty ::= {opt_qty_rule}
subj ::= vlabel | "\\"\\""
role ::= ({u_roles})
role-list ::= "[" (role (comma role)*)? "]"
seg-chain ::= "\\"" vlabel-core vlabel-core "\\""
seg-ref ::= seg-chain | ("[" ptref comma ptref "]")
poly3-chain ::= "\\"" vlabel-core vlabel-core vlabel-core "\\""
poly3-ref ::= poly3-chain | ("[" ptref comma ptref comma ptref "]")
plane3-ref ::= poly3-chain | ("[" plane-pt comma plane-pt comma plane-pt "]")
plane-chain ::= "\\"" vlabel-core vlabel-core vlabel-core (vlabel-core (vlabel-core (vlabel-core)?)?)? "\\""
plane-ref ::= plane-chain | ("[" plane-pt comma plane-pt comma plane-pt (comma plane-pt)* "]")
quad-chain ::= "\\"" vlabel-core vlabel-core vlabel-core vlabel-core "\\""
quad-ref ::= quad-chain | ("[" plane-pt comma plane-pt comma plane-pt comma plane-pt "]")
poly-ref ::= plane-ref
ref2plus ::= seg-ref | poly-ref
any-ref ::= ptref | seg-ref | poly-ref
sec-tgt ::= {sec_tgt_rule}

row-s ::= "[" cid comma ({" | ".join(s_tails)}) "]"
{poly_tail_def}
{curved_tail_def}

row-p ::= "[" cid comma sid comma (p-base | p-ptc | p-cc | p-pp | p-cq | p-q | p-tri | p-quad) "]"
p-base ::= {p_base_body}
p-ptc ::= (({p_ptc_seg}) comma ptref comma seg-ref) | (({p_ptc_poly}) comma ptref comma poly-ref)
p-cc ::= (({p_cc_ss}) comma seg-ref comma seg-ref) | (({p_cc_sp}) comma seg-ref comma plane-ref) | (({p_cc_pp}) comma plane-ref comma plane-ref)
p-pp ::= ({p_pt_pt}) comma ptref comma ptref
p-cq ::= (({p_cq_seg}) comma seg-ref comma qty) | (({p_cq_poly}) comma poly-ref comma qty)
p-q ::= ({p_qty_only}) comma qty
p-tri ::= (({p_tri_ppp}) comma ptref comma ptref comma ptref) | (({p_tri_ppr_p}) comma ptref comma ptref comma plane-ref) | (({p_tri_ppr_l}) comma ptref comma ptref comma seg-ref) | (({p_tri_prr_ll}) comma ptref comma seg-ref comma seg-ref) | (({p_tri_prr_lp}) comma ptref comma seg-ref comma plane-ref) | (({p_tri_prq}) comma ptref comma seg-ref comma qty) | (({p_tri_rrq_ll}) comma seg-ref comma seg-ref comma qty) | (({p_tri_rrq_lp}) comma seg-ref comma plane-ref comma qty) | (({p_tri_rrq_pp}) comma plane-ref comma plane-ref comma qty){p_tri_trap}
p-quad ::= ({p_quad}) comma ptref comma seg-ref comma ptref comma qty

row-d ::= "[" cid comma (d-mid | d-tri | d-proj-p | d-proj-l | d-ill | d-ilp) "]"
d-mid ::= "\\"midpoint\\"" comma id-tok comma seg-ref
d-tri ::= ("\\"centroid\\"" | "\\"orthocenter\\"" | "\\"circumcenter\\"") comma id-tok comma poly3-ref
d-proj-p ::= "\\"orthogonal_projection\\"" comma id-tok comma ptref comma plane-ref
d-proj-l ::= "\\"orthogonal_projection_line\\"" comma id-tok comma ptref comma seg-ref
d-ill ::= "\\"intersect_line_line\\"" comma id-tok comma seg-ref comma seg-ref
d-ilp ::= "\\"intersect_line_plane\\"" comma id-tok comma seg-ref comma plane-ref

row-x ::= "[" cid comma sid comma (x-zero | x-dist | x-pt2-plane | x-pt2-line | x-pt3 | x-con) "]"
x-zero ::= ("\\"axial_section\\"" | "\\"through_center\\"") comma sec-id comma opt-pname
x-dist ::= ("\\"at_distance_from_center\\"" | "\\"parallel_to_base_at_distance\\"" | "\\"parallel_to_base_at_ratio\\"") comma sec-id comma opt-pname comma qty
x-pt2-plane ::= "\\"through_point_parallel_plane\\"" comma sec-id comma opt-pname comma ptref comma plane3-ref
x-pt2-line ::= "\\"through_point_perpendicular_line\\"" comma sec-id comma opt-pname comma ptref comma seg-ref
x-pt3 ::= "\\"through_point_parallel_two_lines\\"" comma sec-id comma opt-pname comma ptref comma seg-ref comma seg-ref
x-con ::= "\\"constrained\\"" comma sec-id comma opt-pname comma "[" con-item (comma con-item)* "]"
con-item ::= "[" (("\\"contains_points\\"" comma any-ref) | ("\\"parallel_to_line\\"" comma seg-ref) | ("\\"perpendicular_to_plane\\"" comma plane-ref)) "]"

row-r ::= "[" cid comma (r-pair-sid | r-pair-ent | r-pair-con | r-pair-sec | r-tan-tail) "]"
r-pair-sid ::= ("\\"circumscribes\\"" | "\\"inscribed_in\\"") comma id-tok comma sid comma sid
r-pair-ent ::= ("\\"parallel\\"" | "\\"perpendicular\\"") comma id-tok comma ref2plus comma ref2plus
r-pair-con ::= "\\"containment\\"" comma id-tok comma (ptref | sid) comma (ptref | sid)
r-pair-sec ::= "\\"section_membership\\"" comma id-tok comma sec-id comma any-ref
r-tan-tail ::= "\\"tangent_to\\"" comma id-tok comma sid comma sid comma plane-ref (comma ptref)?

row-g ::= "[" cid comma ({g_body_expr}) "]"
g-obj ::= "\\"construct_object\\"" comma id-tok comma sid
g-sec ::= "\\"construct_plane_section\\"" comma id-tok comma sec-id
g-hi ::= "\\"highlight_geometry\\"" comma id-tok comma any-ref
g-pair-tail ::= "\\"construct_intersection_line\\"" comma id-tok comma plane-ref comma plane-ref (comma sid)?
g-der-tail ::= "\\"construct_derived_solid\\"" comma id-tok comma (id-tok | sid) comma (sid | "\\"\\"") comma sec-id comma ptref

row-m ::= "[" cid comma (m-ratio-sid | m-ratio-seg | m-ratio-poly | sid comma (m-vol | m-area | m-lat-rad | m-len | m-pt-plane | m-pt-line | m-ll{m_lp_branch}{m_pp_branch})) "]"
m-vol ::= "\\"volume\\"" comma id-tok comma {m_vol_tgt}
m-area ::= "\\"area\\"" comma id-tok comma {m_area_tgt_expr}
m-lat-rad ::= ("\\"lateral_area\\"" | "\\"radius\\"") comma id-tok comma (sec-tgt | sid | tok)
m-len ::= "\\"len\\"" comma id-tok comma seg-ref
m-pt-plane ::= "\\"dist_pt_plane\\"" comma id-tok comma ptref comma plane-ref
m-pt-line ::= "\\"dist_pt_line\\"" comma id-tok comma ptref comma seg-ref
m-ll ::= ("\\"dist_lines\\"" | "\\"ang_ll\\"") comma id-tok comma seg-ref comma seg-ref
m-lp ::= ("\\"dist_line_plane\\"" | "\\"ang_lp\\"") comma id-tok comma seg-ref comma plane-ref
m-pp ::= ("\\"dist_planes\\"" | "\\"ang_pp\\"") comma id-tok comma plane-ref comma plane-ref
m-ratio-sid ::= ("\\"volume_ratio\\"" | "\\"residual_volume\\"") comma id-tok comma sid comma sid
m-ratio-seg ::= "\\"length_ratio\\"" comma id-tok comma seg-ref comma seg-ref
m-ratio-poly ::= "\\"area_ratio\\"" comma id-tok comma poly-ref comma poly-ref

row-u ::= "[" cid comma ("\\"ambiguous\\"" | "\\"missing_operand\\"" | "\\"unrecognized_term\\"" | "\\"unsupported\\"") comma id-tok comma subj (comma role-list)? "]"
'''
    return (root + "\n" + rules.strip()).strip()
