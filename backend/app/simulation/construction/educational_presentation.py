# -*- coding: utf-8 -*-
"""Structure-driven progressive solid formation & educational Scene3D presentation helpers.

Strictly derives all progressive construction steps, geometric classifications (e.g. orthogonality,
pyramid vs tetrahedron vs prism/cuboid/cube, cone/cylinder/sphere), and textbook Vietnamese
verbalizations directly from exact coordinates, `S.Polyhedron` topology, and `frame.chart_metric`.
ZERO hardcoding by case ID, vertex labels, or sample IDs.
"""
from __future__ import annotations

from fractions import Fraction
import functools
import itertools
import math
import re
from typing import Any

from app.simulation.geometry import exact as E
from app.simulation.geometry import measure as MS
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S
from app.simulation.geometry_functions import certificates

from .graph import ConstructionNode, ConstructionProofGraph
from .objects import CurvedSolidWitness, SphereWitness, _fmt_frac, canonical_plane_key, vec3_to_rational_list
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


_UNIT_CAN_RE = re.compile(r"\bcăn\s*(\d+)", re.IGNORECASE | re.UNICODE)
_UNIT_EQ_SPACE_RE = re.compile(r"\s*=\s*")
_UNIT_METRIC_RE = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*(cm|dm|mm|m)(?![A-Za-zÀ-Ỹà-ỹ])")
_UNIT_SYM_A_NUM_RE = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*a(?![A-Za-zÀ-Ỹà-ỹ])")
_UNIT_SYM_A_RAD_RE = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])a\s*(?:√\s*\d+|[²³])")
_UNIT_SYM_A_EQ_RE = re.compile(
    r"(?:=|bằng|cạnh|dài|bán\s+kính|chiều\s+cao|cao|khoảng\s+cách)\s*a(?![A-Za-zÀ-Ỹà-ỹ])",
    re.IGNORECASE | re.UNICODE,
)
_UNIT_PURE_NUM_DIM_RE = re.compile(
    r"(?:(?<![A-Za-zÀ-Ỹà-ỹ])(?:[A-Z][0-9]*'*){1,2}=\d+(?:[.,/]\d+)?|\b(?:bán\s+kính(?:\s+đáy)?|đường\s+kính|chiều\s+cao|cao|cạnh|khoảng\s+cách)(?:\s+\w+){0,3}\s+(?:bằng|=)?\s*\d+(?:[.,/]\d+)?|\b[RrHh]\s*=\s*\d+(?:[.,/]\d+)?)(?![A-Za-zÀ-Ỹà-ỹ°])",
    re.IGNORECASE | re.UNICODE,
)


def _infer_problem_text_length_unit(problem_text: str) -> str | None:
    """Infer explicit source length unit ('cm'/'dm'/'mm'/'m', 'a', or '1') from problem prose without word collisions."""
    import unicodedata

    pt = unicodedata.normalize("NFC", str(problem_text or ""))
    pt = _UNIT_CAN_RE.sub(r"√\1", pt)
    pt = _UNIT_EQ_SPACE_RE.sub("=", pt)
    if not pt.strip():
        return None
    mm = _UNIT_METRIC_RE.search(pt)
    if mm:
        return mm.group(1)
    if _UNIT_SYM_A_NUM_RE.search(pt) or _UNIT_SYM_A_RAD_RE.search(pt) or _UNIT_SYM_A_EQ_RE.search(pt):
        return "a"
    if _UNIT_PURE_NUM_DIM_RE.search(pt):
        return "1"
    return None


def resolve_effective_display_length_unit(frame: InitialGeometryFrame) -> tuple[str, dict[str, Any]]:
    """Resolve display length unit grounded in problem source wording, flagging stale frame mismatches."""
    raw_lu = str(getattr(frame, "length_unit", "") or "1").strip() or "1"
    inferred = _infer_problem_text_length_unit(str(getattr(frame, "problem_text", "") or ""))
    if inferred is None:
        return raw_lu, {
            "frame_length_unit": raw_lu,
            "inferred_source_unit": raw_lu,
            "effective_display_unit": raw_lu,
            "source_unit_mismatch": False,
        }
    mismatch = inferred != raw_lu and not (inferred == "1" and raw_lu in ("", "1"))
    return inferred, {
        "frame_length_unit": raw_lu,
        "inferred_source_unit": inferred,
        "effective_display_unit": inferred,
        "source_unit_mismatch": bool(mismatch),
    }


_PHYSICAL_LENGTH_UNITS = frozenset({"cm", "dm", "mm", "m", "km"})


@functools.lru_cache(maxsize=4096)
def _exact_sqrt_parts(n: int, d: int) -> tuple[int, int, int]:
    """Return exact `(num_c, den_c, rad)` with `rad` square-free so `sqrt(n/d) == (num_c/den_c)*sqrt(rad)`."""
    def _split_sq(x: int) -> tuple[int, int]:
        s = math.isqrt(x)
        if s * s == x:
            return s, 1
        sq = 1
        rem = x
        tz = (rem & -rem).bit_length() - 1
        if tz:
            sq <<= tz >> 1
            rem >>= tz
            sf = 2 if (tz & 1) else 1
        else:
            sf = 1
        s = math.isqrt(rem)
        if s * s == rem:
            return sq * s, sf
        f = 3
        while f * f <= rem:
            if rem % f == 0:
                cnt = 0
                while rem % f == 0:
                    rem //= f
                    cnt += 1
                if cnt >= 2:
                    sq *= f ** (cnt >> 1)
                if cnt & 1:
                    sf *= f
                s = math.isqrt(rem)
                if s * s == rem:
                    return sq * s, sf
            f += 2
        return sq, sf * rem

    kn, rn = _split_sq(n)
    kd, rd = _split_sq(d)
    # `Fraction(n, d)` guarantees gcd(n, d) == 1 -> gcd(rn, rd) == 1 -> rn * rd is square-free.
    den_raw = kd * rd
    g = math.gcd(kn, den_raw)
    return kn // g, den_raw // g, rn * rd


def format_exact_length_sq(norm_sq: Fraction, raw_unit: str | None = "a") -> str:
    """Format exact sqrt(norm_sq) in textbook Vietnamese style (e.g. 'a', 'a/2', '3a/2', '1cm', 'a√2', '5'), zero float drift."""
    if norm_sq <= 0:
        return "0"
    unit = _clean_unit(raw_unit)
    num_c, den_c, rad = _exact_sqrt_parts(norm_sq.numerator, norm_sq.denominator)
    if rad == 1:
        if not unit:
            return str(num_c) if den_c == 1 else f"{num_c}/{den_c}"
        if unit.lower() in _PHYSICAL_LENGTH_UNITS:
            return f"{num_c}{unit}" if den_c == 1 else f"{num_c}/{den_c}{unit}"
        coef = "" if num_c == 1 else str(num_c)
        return f"{coef}{unit}" if den_c == 1 else f"{coef}{unit}/{den_c}"
    coef = "" if num_c == 1 else str(num_c)
    mid = f"{coef}{unit}√{rad}" if unit else f"{coef}√{rad}"
    return mid if den_c == 1 else f"{mid}/{den_c}"


def _edge_len_str(u: E.Vec3, v: E.Vec3, chart: M.Metric, unit: str | None) -> str:
    return format_exact_length_sq(_metric_norm_sq(v - u, chart), unit)


_PRIME_CHARS_TRANS = str.maketrans({"′": "'", "’": "'", "″": "''"})


def _is_segment_length_explicitly_given(
    problem_text: str,
    u_sym: str,
    v_sym: str,
    *,
    is_altitude: bool = False,
    is_right_prism: bool = False,
) -> bool:
    """Return True iff `problem_text` explicitly specifies the length of edge `(u_sym, v_sym)`."""
    pt_raw = str(problem_text or "").strip()
    if not pt_raw or " " not in pt_raw:
        return True
    pt_norm = pt_raw.translate(_PRIME_CHARS_TRANS)
    u_norm = str(u_sym or "").translate(_PRIME_CHARS_TRANS)
    v_norm = str(v_sym or "").translate(_PRIME_CHARS_TRANS)

    def _prime_aliases(s: str) -> tuple[str, ...]:
        outs = [s]
        if s.endswith("'") and len(s) >= 2:
            outs.append(f"{s[:-1]}1")
        elif s.endswith("1") and len(s) >= 2:
            outs.append(f"{s[:-1]}'")
        return tuple(dict.fromkeys(outs))

    cands: list[str] = []
    for ua in _prime_aliases(u_norm):
        for va in _prime_aliases(v_norm):
            cands.append(f"{ua}{va}")
            cands.append(f"{va}{ua}")
    # The point-label guard is case-sensitive: under IGNORECASE `[A-Z]` would also reject the bare length `a`.
    val_tok = r"(?:(?-i:(?!(?:[A-Z][0-9]*'*){1,2}(?![a-z0-9'√])))(?:[0-9√]|căn\b|(?<![A-Za-zÀ-ỹ])a(?![A-Za-zÀ-ỹ])))"
    for cand in dict.fromkeys(cands):
        if re.search(
            rf"(?<![A-Za-z0-9']){re.escape(cand)}(?:\s*=\s*(?:[A-Z][0-9]*'*){{1,2}})*\s*(?:=|bằng|có\s+độ\s+dài(?:\s+bằng)?)\s*{val_tok}",
            pt_norm,
            re.IGNORECASE | re.UNICODE,
        ):
            return True
    if is_altitude and re.search(
        r"(?:\b(?:chiều\s+cao|đường\s+cao)(?:\s+(?:của\s+)?(?:hình|khối)\s+(?:chóp|tứ\s+diện|lăng\s+trụ(?:\s+(?:đứng|xiên))?))?(?:\s+[A-Z0-9']+)?\s*(?:là|bằng|=)\s*[0-9a-zA-Z√]|\bh\s*=\s*[0-9a-zA-Z√])",
        pt_norm,
        re.IGNORECASE | re.UNICODE,
    ):
        return True
    if is_right_prism and (
        re.search(
            r"\b(?:cạnh\s+bên(?:\s+dài)?|chiều\s+cao)\s*(?:cùng\s*)?(?:bằng|là|=)\s*[0-9a-zA-Z√]",
            pt_norm,
            re.IGNORECASE | re.UNICODE,
        )
        or re.search(
            r"\b(?:cạnh\s+bên|chiều\s+cao)\s+[0-9]+\s*(?:a|cm|dm|mm|m)?\b",
            pt_norm,
            re.IGNORECASE | re.UNICODE,
        )
        or re.search(r"\blập\s+phương\b[^.?!]*\bcạnh\b", pt_norm, re.IGNORECASE | re.UNICODE)
    ):
        return True
    return False


def circle3_membership_issues(objs: list[dict[str, Any]], chart: M.Metric | None) -> list[dict[str, str]]:
    """Exact check that every `circle3` passes through the points it is built from.

    Each point3 in a circle's `depends`, other than its centre, must lie on the circle's plane
    (`normal` is a plane covector: `n·(p − c) = 0`) at Gram distance² `radius_sq` from the centre.
    """
    pts = {
        str(o.get("id")): E.Vec3(*(Fraction(str(x)) for x in o["xyz"]))
        for o in objs
        if o.get("type") == "point3" and isinstance(o.get("xyz"), (list, tuple)) and len(o["xyz"]) == 3
    }
    out: list[dict[str, str]] = []
    for o in objs:
        if o.get("type") != "circle3" or not all(o.get(k) is not None for k in ("center", "normal", "radius_sq")):
            continue
        c = E.Vec3(*(Fraction(str(x)) for x in o["center"]))
        n = E.Vec3(*(Fraction(str(x)) for x in o["normal"]))
        r_sq = Fraction(str(o["radius_sq"]))
        for pid in o.get("depends") or ():
            p = pts.get(str(pid))
            if p is None or p == c:
                continue
            d = p - c
            on_plane = n.x * d.x + n.y * d.y + n.z * d.z == 0
            on_sphere = (d.x * d.x + d.y * d.y + d.z * d.z if chart is None else _metric_norm_sq(d, chart)) == r_sq
            if not (on_plane and on_sphere):
                out.append({"circle_id": str(o.get("id")), "point_id": str(pid),
                            "reason": "off_plane" if not on_plane else "off_radius"})
    return out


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
        if e[0].cross(e[2]).is_zero() != e[1].cross(e[3]).is_zero():
            legs = (1, 3) if e[0].cross(e[2]).is_zero() else (0, 2)
            if any(_metric_dot(e[i], e[(i + 1) % 4], chart) == 0 for i in legs):
                return "hình thang vuông"
            return "hình thang cân" if lens[legs[0]] == lens[legs[1]] else "hình thang"
        return "tứ giác"
    e = [verts[(i + 1) % n] - verts[i] for i in range(n)]
    if (
        len({_metric_norm_sq(v, chart) for v in e}) == 1
        and len({_metric_dot(e[i], e[(i + 1) % n], chart) for i in range(n)}) == 1
        and n in _REGULAR_POLYGON_NOUN_VI
    ):
        return f"{_REGULAR_POLYGON_NOUN_VI[n]} đều"
    return _REGULAR_POLYGON_NOUN_VI.get(n, f"đa giác {n} cạnh")


_REGULAR_POLYGON_NOUN_VI = {5: "ngũ giác", 6: "lục giác", 8: "bát giác"}


def _ancestors_touch_any(
    oid: str,
    forbidden_ids: set[str],
    proof_graph: ConstructionProofGraph | None,
) -> bool:
    """Return True if `oid` is in `forbidden_ids` or causally depends on any forbidden object/projection."""
    if oid in forbidden_ids:
        return True
    if proof_graph is None:
        return False
    node_map = proof_graph.node_map()
    visited: set[str] = set()
    stack: list[str] = [oid]
    while stack:
        cur = stack.pop()
        if cur in forbidden_ids:
            return True
        if cur in visited:
            continue
        visited.add(cur)
        obj = proof_graph.objects.get(cur)
        if obj is None or not obj.supporting_node_id:
            continue
        nd = node_map.get(obj.supporting_node_id)
        if nd is None or nd.node_type == "GIVEN":
            continue
        for sub in (*nd.input_object_ids,):
            if sub in forbidden_ids:
                return True
            if sub not in visited:
                stack.append(sub)
        for dep_nid in nd.dependency_ids:
            dnd = node_map.get(dep_nid)
            if dnd is not None and any(x in forbidden_ids for x in (*dnd.object_refs, *dnd.output_objects)):
                return True
    return False


def _source_pyramid_name(problem_text: str, vertex_syms: list[str]) -> tuple[str, str]:
    """`("tứ diện", "ABCD")` / `("hình chóp", "S.ABC")` as the problem names this very solid; `("", "")` when it does not."""
    want = sorted(vertex_syms)
    for m in re.finditer(r"(tứ\s+diện|chóp)(?:\s+[a-zà-ỹ]+)*\s+((?:[A-Z]['′]?\d?\.?)+)(?!\w)", problem_text or ""):
        name = m.group(2).rstrip(".")
        if sorted(re.findall(r"[A-Z]['′]?\d?", name)) == want:
            return ("hình chóp" if m.group(1) == "chóp" else "tứ diện"), name
    return "", ""


def _analyze_polyhedron_topology(
    poly: S.Polyhedron,
    frame: InitialGeometryFrame,
    point_coords: dict[str, E.Vec3],
    names: dict[str, str],
    *,
    proof_graph: ConstructionProofGraph | None = None,
    problem_text: str = "",
    base_face: list[int] | None = None,
) -> dict[str, Any] | None:
    """Classify `S.Polyhedron` deterministically as pyramid or prism without hardcoding labels.

    `base_face` fixes the base of a pyramid (vertex indices in the wanted order) instead of choosing one.
    """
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
                        lat_pairs.sort(key=lambda uw: bot_idx.index(uw[0]))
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
                        oblique_altitude: dict[str, Any] | None = None
                        if not is_right:
                            try:
                                bot_pl = E.Plane3.through(b_vecs[0], b_vecs[1], b_vecs[2])
                            except E.GeometryError:
                                bot_pl = None
                            if bot_pl is not None:
                                v_id_set = set(v_ids)
                                forbidden_top = {v_ids[k] for k in top_idx} | {"solid_main"}
                                lat_set = set(lat_pairs)
                                ob_cands: list[tuple[tuple[int, int, int, int, str], dict[str, Any]]] = []
                                for ti in top_idx:
                                    tv = poly.vertices[ti]
                                    t_vid = v_ids[ti]
                                    t_sym = _norm_disp(t_vid, names)
                                    for bi in bot_idx:
                                        if (bi, ti) in lat_set:
                                            continue
                                        edge_vec = tv - poly.vertices[bi]
                                        if _metric_dot(edge_vec, e_b1, frame.chart_metric) == 0 and _metric_dot(edge_vec, e_b2, frame.chart_metric) == 0:
                                            f_vid = v_ids[bi]
                                            f_sym = _norm_disp(f_vid, names)
                                            in_txt = 0 if _edge_symbol_in_problem_text(problem_text, t_sym, f_sym) else 1
                                            ob_cands.append((
                                                (in_txt, 0, 0, ti, f_vid),
                                                {"top_index": ti, "foot_bot_index": bi, "foot_id": f_vid, "foot_derived_nid": None},
                                            ))
                                    for pid_f, pt_f in sorted(point_coords.items()):
                                        if pid_f in v_id_set or bot_pl.signed_eval(pt_f) != 0:
                                            continue
                                        if _ancestors_touch_any(pid_f, forbidden_top, proof_graph):
                                            continue
                                        edge_vec = tv - pt_f
                                        if edge_vec.is_zero():
                                            continue
                                        if _metric_dot(edge_vec, e_b1, frame.chart_metric) == 0 and _metric_dot(edge_vec, e_b2, frame.chart_metric) == 0:
                                            f_sym = _norm_disp(pid_f, names)
                                            in_txt = 0 if _edge_symbol_in_problem_text(problem_text, t_sym, f_sym) else 1
                                            is_given_pt = 0 if pid_f in frame.points else 1
                                            sup_nid = (
                                                str(proof_graph.objects[pid_f].supporting_node_id or "")
                                                if (proof_graph is not None and pid_f in proof_graph.objects and proof_graph.objects[pid_f].origin != "GIVEN_OBJECT")
                                                else ""
                                            )
                                            ob_cands.append((
                                                (in_txt, 1, is_given_pt, ti, pid_f),
                                                {"top_index": ti, "foot_bot_index": None, "foot_id": pid_f, "foot_derived_nid": sup_nid or None},
                                            ))
                                if ob_cands:
                                    ob_cands.sort(key=lambda item: item[0])
                                    oblique_altitude = ob_cands[0][1]
                        return {
                            "kind": "prism",
                            "kind_vi": kind_vi,
                            "is_right": is_right,
                            "vertex_ids": v_ids,
                            "bottom_indices": bot_idx,
                            "top_indices": top_idx,
                            "lateral_pairs": lat_pairs,
                            "base_shape_vi": b_shape,
                            "oblique_altitude": oblique_altitude,
                        }

    # Try Pyramid detection: 1 base face (highest vertex count, or containing lowest-z vertices) + 1 apex
    candidate_bases = [base_face] if base_face else sorted(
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
            interior_foot_id: str | None = None
            interior_foot_derived_nid: str | None = None
            if perp_foot_idx is None:
                v_id_set = set(v_ids)
                forbidden_apex = {v_ids[apex_i], "solid_main"}
                try:
                    b_pl = E.Plane3.through(b_vecs[0], b_vecs[1], b_vecs[2])
                    b_centroid = E.Vec3(
                        sum((bv.x for bv in b_vecs), Fraction(0)) / Fraction(len(b_vecs)),
                        sum((bv.y for bv in b_vecs), Fraction(0)) / Fraction(len(b_vecs)),
                        sum((bv.z for bv in b_vecs), Fraction(0)) / Fraction(len(b_vecs)),
                    )
                    foot_cands: list[tuple[int, int, str, str | None]] = []
                    for pid_f, pt_f in sorted(point_coords.items()):
                        if pid_f in v_id_set or b_pl.signed_eval(pt_f) != 0:
                            continue
                        in_frame = 0 if pid_f in frame.points else 1
                        if in_frame != 0:
                            if proof_graph is None or pid_f not in proof_graph.objects:
                                continue
                            if _ancestors_touch_any(pid_f, forbidden_apex, proof_graph):
                                continue
                        edge_vec = apex_v - pt_f
                        if _metric_dot(edge_vec, e1, frame.chart_metric) == 0 and _metric_dot(edge_vec, e2, frame.chart_metric) == 0:
                            der_nid: str | None = None
                            if in_frame != 0 and proof_graph is not None and pid_f in proof_graph.objects:
                                pgo = proof_graph.objects[pid_f]
                                if pgo.origin != "GIVEN_OBJECT" and pgo.supporting_node_id:
                                    der_nid = str(pgo.supporting_node_id)
                            foot_cands.append((in_frame, 0 if pt_f == b_centroid else 1, pid_f, der_nid))
                    if foot_cands:
                        foot_cands.sort()
                        interior_foot_id = foot_cands[0][2]
                        interior_foot_derived_nid = foot_cands[0][3]
                except E.GeometryError:
                    interior_foot_id = None
                    interior_foot_derived_nid = None
            if n_verts == 4 and base_face is None and perp_foot_idx is None and interior_foot_id is None:
                # Any face of a tetrahedron can be its base: take one whose altitude is an edge (OA ⊥ (OBC) when OA, OB,
                # OC are mutually perpendicular), so the given right angles are built instead of an apex placed by eye.
                _, named = _source_pyramid_name(problem_text, [_norm_disp(v, names) for v in v_ids])
                order = sorted(range(4), key=lambda k: named.find(_norm_disp(v_ids[k], names)) if named else k)
                for top in order:
                    others = [k for k in order if k != top]
                    if any(
                        all(
                            _metric_dot(poly.vertices[top] - poly.vertices[f], poly.vertices[k] - poly.vertices[f], frame.chart_metric) == 0
                            for k in others
                        )
                        for f in others
                    ):
                        return _analyze_polyhedron_topology(
                            poly, frame, point_coords, names, proof_graph=proof_graph, problem_text=problem_text, base_face=others,
                        )
            src_kind, src_name = _source_pyramid_name(problem_text, [_norm_disp(v, names) for v in v_ids])
            return {
                "kind": "pyramid",
                "kind_vi": src_kind or ("tứ diện" if n_verts == 4 else "hình chóp"),
                "source_name": src_name,
                "base_is_chosen": base_face is not None,
                "vertex_ids": v_ids,
                "apex_index": apex_i,
                "base_indices": f_base,
                "perp_foot_index": perp_foot_idx,
                "interior_perp_foot_id": interior_foot_id,
                "interior_perp_foot_derived_nid": interior_foot_derived_nid,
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
    formation_roles: list[str] | None = None,
    boundary_edge_ids: list[str] | None = None,
    perpendicular_witness: dict[str, Any] | None = None,
) -> dict[str, Any]:
    u_disp, v_disp = _norm_disp(u_id, names), _norm_disp(v_id, names)
    pa = vec3_to_rational_list(u_pt)
    pb = vec3_to_rational_list(v_pt)
    oid = f"edge_given_{u_id}_{v_id}"
    out: dict[str, Any] = {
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
    if formation_roles:
        out["formation_roles"] = list(formation_roles)
    if boundary_edge_ids:
        out["boundary_edge_ids"] = list(boundary_edge_ids)
    if perpendicular_witness is not None:
        out["perpendicular_witness"] = perpendicular_witness
    return out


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


def _edge_symbol_in_problem_text(problem_text: str, a_sym: str, b_sym: str) -> str | None:
    """Return 'AB' or 'BA' if explicitly mentioned in source problem_text, preferring `AB =` match."""
    pt = str(problem_text or "")
    if not pt or not a_sym or not b_sym:
        return None
    for cand in (f"{a_sym}{b_sym}", f"{b_sym}{a_sym}"):
        if re.search(rf"(?<![A-Za-z0-9'′]){re.escape(cand)}\s*=", pt):
            return cand
    for cand in (f"{a_sym}{b_sym}", f"{b_sym}{a_sym}"):
        if re.search(rf"(?<![A-Za-z0-9'′]){re.escape(cand)}(?![A-Za-z0-9'′])", pt):
            return cand
    return None


#: "cạnh 2a", "cạnh đáy bằng 6a", "mọi cạnh đều bằng a√2", "các cạnh đáy đều là 2a" — the polygon's common side is
#: stated. "cạnh bên …" is a lateral edge and never states the base side.
_STATED_COMMON_SIDE_RE = re.compile(
    r"(?<![A-Za-zÀ-ỹ])cạnh(?!\s+bên)(?:\s+đáy)?(?:\s+đều)?\s*(?:bằng|là|dài|=)?\s*(?:\d|a(?![A-Za-zÀ-ỹ])|√)",
    re.IGNORECASE | re.UNICODE,
)


def _given_base_edge_parts(
    problem_text: str,
    vids: list[str],
    pts: list[E.Vec3],
    chart: M.Metric,
    unit: str | None,
    names: dict[str, str],
) -> list[str]:
    """`'AB = 3a'` for every base edge or diagonal whose length the source states, in source order.

    The value is the verified frame length (the engine already checked it against the source); an edge the source does
    not state is never listed, so an internal scale or a derived length is not presented as given data.
    """
    found: list[tuple[int, str]] = []
    n = len(vids)
    for i in range(n):
        for j in range(i + 1, n):
            si, sj = _norm_disp(vids[i], names), _norm_disp(vids[j], names)
            if not _is_segment_length_explicitly_given(problem_text, si, sj):
                continue
            sym = _edge_symbol_in_problem_text(problem_text, si, sj) or f"{si}{sj}"
            m = re.search(rf"(?<![A-Za-z0-9'′]){re.escape(sym)}(?![A-Za-z0-9'′])", problem_text)
            found.append((m.start() if m else len(problem_text), f"{sym} = {_edge_len_str(pts[i], pts[j], chart, unit)}"))
    return [part for _, part in sorted(found)]


def _extract_verified_source_base_angle(
    shape_vi: str,
    base_vids: list[str],
    base_pts: list[E.Vec3],
    chart: M.Metric,
    problem_text: str,
) -> str | None:
    """Return verified source interior angle string like `'∠BAD = 120°'` when explicitly stated and Gram-verified."""
    if shape_vi in ("hình vuông", "hình chữ nhật", "tam giác đều", "tam giác vuông", "tam giác vuông cân"):
        return None
    found = verified_source_base_angles(base_vids, base_pts, chart, problem_text)
    return f"∠{found[0][1]} = {found[0][2]}°" if found else None


def verified_source_base_angles(
    base_vids: list[str],
    base_pts: list[E.Vec3],
    chart: M.Metric,
    problem_text: str,
) -> list[tuple[int, str, int]]:
    """Interior base angles the SOURCE states (`góc BAD bằng 60°`, `∠NMQ = 120°`), each Gram-verified on the base.

    Returns `(corner index in base_vids, angle name as written, degrees)` in source order. The one authority for a
    stated base angle: the narration clause and the drawn angle arc both read it, so an angle used only internally
    to place the base is never shown as a premise.
    """
    pt = str(problem_text or "")
    if not pt or len(base_pts) < 3:
        return []
    out: list[tuple[int, str, int]] = []
    # Match explicit interior angle premise in Vietnamese prose: `góc BAD bằng 120°`, `∠NMQ = 120°`, `∠A'B'C' = 60°`, `∠A1B1C1 = 60°`
    _pt_tok = r"[A-Z][0-9₀-₉]*['′]*"
    ang_re = re.compile(
        rf"(?:góc\s+|∠)\s*({_pt_tok})({_pt_tok})({_pt_tok})\s*(?:=|bằng)\s*(30|45|60|90|120|135|150)\s*(?:°|độ)",
        re.IGNORECASE | re.UNICODE,
    )
    n = len(base_vids)
    def _norm_vid(s: str) -> str:
        return s.replace("′", "'").replace("’", "'").upper()
    # Build lookup by vertex ID -> (prev_id, v_id, next_id, exact cos^2 & dot sign)
    for m_a in ang_re.finditer(pt):
        a_l, v_l, b_l = _norm_vid(m_a.group(1)), _norm_vid(m_a.group(2)), _norm_vid(m_a.group(3))
        tri = f"{m_a.group(1)}{m_a.group(2)}{m_a.group(3)}"
        deg = int(m_a.group(4))
        for idx, vid in enumerate(base_vids):
            if _norm_vid(vid) != v_l:
                continue
            prev_vid = base_vids[(idx - 1) % n]
            next_vid = base_vids[(idx + 1) % n]
            if {a_l, b_l} != {_norm_vid(prev_vid), _norm_vid(next_vid)}:
                continue
            u = base_pts[(idx - 1) % n] - base_pts[idx]
            v = base_pts[(idx + 1) % n] - base_pts[idx]
            dot_uv = _metric_dot(u, v, chart)
            nu = _metric_norm_sq(u, chart)
            nv = _metric_norm_sq(v, chart)
            if nu <= 0 or nv <= 0:
                continue
            cos_sq = (dot_uv * dot_uv) / (nu * nv)
            expected = {
                30: (Fraction(3, 4), 1),
                45: (Fraction(1, 2), 1),
                60: (Fraction(1, 4), 1),
                90: (Fraction(0, 1), 0),
                120: (Fraction(1, 4), -1),
                135: (Fraction(1, 2), -1),
                150: (Fraction(3, 4), -1),
            }.get(deg)
            if expected is None:
                continue
            exp_csq, exp_sgn = expected
            act_sgn = 1 if dot_uv > 0 else (-1 if dot_uv < 0 else 0)
            if cos_sq == exp_csq and act_sgn == exp_sgn and all(o[0] != idx for o in out):
                out.append((idx, tri, deg))
    return out


def _format_base_given_phrase(
    shape_vi: str,
    base_vids: list[str],
    base_pts: list[E.Vec3],
    chart: M.Metric,
    unit: str | None,
    names: dict[str, str],
    *,
    problem_text: str = "",
) -> tuple[str, str]:
    """Build concise, source-grounded textbook description for a pyramid/prism base face."""
    base_sym = "".join(_norm_disp(x, names) for x in base_vids)
    angle_clause = _extract_verified_source_base_angle(shape_vi, base_vids, base_pts, chart, problem_text)
    ang_suffix = f", {angle_clause}" if angle_clause else ""
    n = len(base_pts)
    has_prose_pt = bool(problem_text and " " in problem_text.strip())
    if not has_prose_pt:
        return (
            f"Dựng {shape_vi} {base_sym}{ang_suffix}.",
            f"Đa giác {base_sym} xác định mặt phẳng đáy ban đầu cùng các đỉnh và cạnh cơ bản.",
        )
    # Only lengths the source states are presented as given (an internal scale or a derived edge never is).
    given_parts = _given_base_edge_parts(problem_text, base_vids, base_pts, chart, unit, names)
    is_regular = shape_vi in ("hình vuông", "hình thoi", "tam giác đều") or shape_vi.endswith("giác đều")
    side_clause = ""
    if is_regular and (given_parts or _STATED_COMMON_SIDE_RE.search(problem_text)):
        side_clause = f" cạnh {_edge_len_str(base_pts[0], base_pts[1], chart, unit)}"
        given_parts = []

    def _with(parts: list[str], sep: str = " với ") -> str:
        return f"{sep}{', '.join(parts)}" if parts else ""

    if n == 4:
        if shape_vi == "hình vuông":
            return (f"Dựng hình vuông {base_sym}{side_clause}.", "")
        if shape_vi == "hình thoi":
            return (f"Dựng hình thoi {base_sym}{side_clause}{ang_suffix}.", "")
        if shape_vi == "hình chữ nhật":
            return (f"Dựng hình chữ nhật {base_sym}{_with(given_parts)}.", "")
        if shape_vi == "hình thang vuông":
            right_at = sorted(
                _norm_disp(base_vids[i], names) for i in range(4)
                if _metric_dot(base_pts[i - 1] - base_pts[i], base_pts[(i + 1) % 4] - base_pts[i], chart) == 0
            )
            return (f"Dựng hình thang {base_sym} vuông tại {' và '.join(right_at)}{_with(given_parts)}.", "")
        return (
            f"Dựng {shape_vi} {base_sym}{_with(given_parts)}{ang_suffix}.",
            "",
        )
    if n == 3:
        if shape_vi == "tam giác đều":
            return (f"Dựng tam giác đều {base_sym}{side_clause}.", "")
        if shape_vi in ("tam giác vuông", "tam giác vuông cân"):
            for k in range(3):
                p_prev = base_pts[(k - 1) % 3] - base_pts[k]
                p_next = base_pts[(k + 1) % 3] - base_pts[k]
                if _metric_dot(p_prev, p_next, chart) == 0:
                    vk = _norm_disp(base_vids[k], names)
                    v1 = _norm_disp(base_vids[(k + 1) % 3], names)
                    v2 = _norm_disp(base_vids[(k - 1) % 3], names)
                    s1 = _edge_symbol_in_problem_text(problem_text, vk, v1) or f"{vk}{v1}"
                    s2 = _edge_symbol_in_problem_text(problem_text, vk, v2) or f"{vk}{v2}"
                    if 0 <= problem_text.find(s2) < problem_text.find(s1):
                        s1, s2 = s2, s1
                    is_src_right_iso = (
                        shape_vi == "tam giác vuông cân"
                        and (
                            not problem_text
                            or bool(re.search(r"\bvuông\s+cân\b|\bcân\s+(?:tại|ở)\b", problem_text, re.IGNORECASE))
                            or len(given_parts) >= 2
                        )
                    )
                    rt_phrase = "vuông cân tại" if is_src_right_iso else "vuông tại"
                    return (
                        f"Dựng tam giác {base_sym} {rt_phrase} {vk}{_with([' và '.join(given_parts)] if given_parts else [], ', ')}.",
                        "",
                    )
        data = ", ".join([*given_parts, *([angle_clause] if angle_clause else [])])
        return (
            f"Dựng {shape_vi} {base_sym}{f' ({data})' if data else ''}.",
            "",
        )
    return (
        f"Dựng {shape_vi} {base_sym}{side_clause}.",
        "",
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
    return line_ids, face_plane_ids


def _describe_interior_base_foot(
    foot_id: str,
    base_vids: list[str],
    coords_map: dict[str, E.Vec3],
    names: dict[str, str],
) -> tuple[str | None, str | None, list[tuple[str, str]]]:
    """Exact diagonal-intersection or centroid description for a base centre/foot point.

    Returns `(text, subtitle, diagonals)`: `diagonals` lists the vertex pairs the text names, which the caller must draw
    in the same step (a step never names an object the learner cannot see).
    """
    if foot_id not in coords_map:
        return None, None, []
    p_vec = coords_map[foot_id]
    p_sym = _norm_disp(foot_id, names)
    base_vecs = [coords_map.get(v) for v in base_vids]
    n = len(base_vids)
    if n >= 4 and n % 2 == 0 and all(v is not None for v in base_vecs):
        # Centrally symmetric base (parallelogram, regular hexagon, …): the centre halves every main diagonal.
        two_p = p_vec + p_vec
        h = n // 2
        if all(two_p == (base_vecs[i] + base_vecs[i + h]) for i in range(h)):  # type: ignore[operator]
            b_syms = [_norm_disp(v, names) for v in base_vids]
            b_name = "".join(b_syms)
            d1, d2 = f"{b_syms[0]}{b_syms[h]}", f"{b_syms[1]}{b_syms[1 + h]}"
            return (
                f"Xác định tâm {p_sym} của đáy {b_name} (giao điểm hai đường chéo {d1} và {d2}).",
                f"Hai đường chéo {d1} và {d2} cắt nhau tại trung điểm mỗi đường, tạo nên tâm đối xứng của hình {b_name}.",
                [(base_vids[0], base_vids[h]), (base_vids[1], base_vids[1 + h])],
            )
    elif len(base_vids) == 3 and all(v is not None for v in base_vecs):
        v0, v1, v2 = base_vecs  # type: ignore[misc]
        if (p_vec + p_vec + p_vec) == (v0 + v1 + v2):  # type: ignore[operator]
            b_name = "".join(_norm_disp(v, names) for v in base_vids)
            return (
                f"Xác định tâm {p_sym} của tam giác đáy {b_name}.",
                f"{p_sym} là tâm đường tròn ngoại tiếp (trọng tâm) của tam giác đáy {b_name}.",
                [],
            )
    return None, None, []


def _unused_letters(names: dict[str, str], frame: InitialGeometryFrame, proof_graph: ConstructionProofGraph, order: str) -> list[str]:
    """Letters of `order` that name no point, line or plane of this problem (a plane "(P)" keeps its P), then numbered
    names, so that a crowded figure never runs out."""
    used = {ch for v in names.values() for ch in re.findall(r"[A-Z]", str(v))}
    used |= {str(k)[:1] for k in (*frame.points, *proof_graph.objects) if re.fullmatch(r"[A-Z]['′]?\d?", str(k))}
    taken = {*map(str, names.values()), *map(str, frame.points), *map(str, proof_graph.objects)}
    return [ch for ch in order if ch not in used] + [n for k in range(1, 9) if (n := f"{order[0]}{k}") not in taken]


def _aux_point_obj(
    oid: str, sym: str, vec: E.Vec3, depends: list[str], role: str, *, producer: str, roles: list[str], helper: bool = True,
) -> dict[str, Any]:
    """A point the presentation adds; `helper=False` when given objects are drawn from it (the foot of the altitude)."""
    return {
        "id": oid,
        "label": f"Điểm {sym}",
        "notation": sym,
        "reference": oid,
        "role": role,
        "display_label": sym,
        "type": "point3",
        "render": "point_marker",
        "origin": "derived",
        **({"authoritative": False} if helper else {}),
        "producer": producer,
        "depends": list(depends),
        "visible_prerequisites": list(depends),
        "computational_depends": list(depends),
        "dependency_edges": [{"source_id": d, "relation": "construction"} for d in depends],
        "display_group": ["construction"],
        "formation_roles": list(roles),
        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
        "source": {"provenance": "DERIVED_OBJECT", "proof_node_id": None, "producing_operation_id": producer},
        "xyz": vec3_to_rational_list(vec),
    }


def _altitude_foot_on_base_edge(
    apex_vec: E.Vec3,
    base_vids: list[str],
    base_pts: list[E.Vec3],
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Foot of the altitude when it lies inside a base edge, i.e. a side face is perpendicular to the base.

    None when the plan itself creates a point there (it would be drawn twice) or the foot is elsewhere.
    """
    m = frame.chart_metric
    n = len(base_vids)
    for i in range(n):
        u, w = base_pts[i], base_pts[(i + 1) % n]
        t = Fraction(_metric_dot(apex_vec - u, w - u, m), _metric_dot(w - u, w - u, m))
        if not 0 < t < 1:
            continue
        foot = u + (w - u).scale(t)
        if any(_metric_dot(apex_vec - foot, p - foot, m) != 0 for p in base_pts):
            continue
        if any(ob.object_kind == "point3" and ob.exact_value == foot for ob in proof_graph.objects.values()):
            return None
        u_id, w_id = base_vids[i], base_vids[(i + 1) % n]
        if _norm_disp(w_id, names) < _norm_disp(u_id, names):
            u_id, w_id, u, w = w_id, u_id, w, u
        edge = f"{_norm_disp(u_id, names)}{_norm_disp(w_id, names)}"
        sym = _unused_letters(names, frame, proof_graph, "HIKMNEF")[0]
        is_mid = t == Fraction(1, 2)
        apex_id = next(pid for pid, pv in sorted(frame.points.items()) if pv == apex_vec)
        face_kind = _classify_polygon_face_vi([apex_vec, u, w], m)
        right_or_top = f" tại {_norm_disp(apex_id, names)}"
        face_shape = {
            "tam giác đều": "đều",
            "tam giác vuông cân": f"vuông cân{right_or_top}" if _metric_dot(u - apex_vec, w - apex_vec, m) == 0 else "",
            "tam giác vuông": f"vuông{right_or_top}",
            "tam giác cân": f"cân{right_or_top}" if is_mid else "",
        }.get(face_kind, "")
        face = f"{_norm_disp(apex_id, names)}{edge}"
        base = "".join(_norm_disp(v, names) for v in base_vids)
        why = f"{{apex}}{sym} là trung tuyến của tam giác {face} có {{apex}}{edge[0]} = {{apex}}{edge[-1]} nên {{apex}}{sym} ⊥ {edge}. " if is_mid and len(edge) == 2 else ""
        oid = f"altitude_foot_{u_id}_{w_id}"
        return {
            "id": oid,
            "symbol": sym,
            "vec": foot,
            "object": _aux_point_obj(
                oid, sym, foot, [u_id, w_id], f"Chân đường cao {sym} thuộc cạnh {edge}",
                producer="presentation.altitude_foot", roles=["CONSTRUCT_BASE"], helper=False,
            ),
            "text": f"Lấy {sym} là trung điểm của {edge}." if is_mid else f"Trên cạnh {edge}, lấy {sym} là chân đường cao của hình chóp.",
            "midpoint_record": (oid, u_id, w_id) if is_mid else None,
            "face_shape": f"tam giác {face} {face_shape}" if face_shape else "",
            "altitude_reason": f"{why}({face}) ⊥ ({base}) theo giao tuyến {edge} và {{apex}}{sym} ⊥ {edge} nên {{apex}}{sym} ⊥ ({base}).",
        }
    return None


def plane_spanning_triple(ids: list[str], coords: dict[str, Any]) -> list[str]:
    """First three of `ids` that span a plane (not collinear); `ids[:3]` when none do (the certificate then refuses).

    Collinearity is affine, so the frame's Gram metric does not matter. `coords` maps id → Vec3 or exact triple.
    """
    def vec(pid: str) -> E.Vec3:
        v = coords[pid]
        return v if isinstance(v, E.Vec3) else E.Vec3(*(Fraction(str(x)) for x in v))

    usable = [pid for pid in ids if pid in coords]
    for i in range(len(usable)):
        for j in range(i + 1, len(usable)):
            for k in range(j + 1, len(usable)):
                a, b, c = vec(usable[i]), vec(usable[j]), vec(usable[k])
                if not (b - a).cross(c - a).is_zero():
                    return [usable[i], usable[j], usable[k]]
    return list(ids[:3])


def _materialize_interior_base_foot_witnesses(
    foot_id: str,
    base_vids: list[str],
    coords_map: dict[str, E.Vec3],
    names: dict[str, str],
    scene_objs: list[dict[str, Any]],
    obj_map: dict[str, dict[str, Any]],
    included_ids: set[str],
    *,
    frame: InitialGeometryFrame | None = None,
    proof_graph: ConstructionProofGraph | None = None,
    base_shape_vi: str = "",
) -> tuple[str | None, str | None, list[str], tuple[str, str, str] | None]:
    """Construct exact geometric witnesses (diagonals for even n>=4, midpoint+median for n=3 centroid) for an interior base foot."""
    txt, sub, diags = _describe_interior_base_foot(foot_id, base_vids, coords_map, names)
    if diags:
        seg_ids = _ensure_segments(diags, coords_map, names, scene_objs, obj_map, included_ids)
        return txt, sub, seg_ids, None
    if len(base_vids) == 3 and foot_id in coords_map and all(v in coords_map for v in base_vids):
        p_vec = coords_map[foot_id]
        v0, v1, v2 = coords_map[base_vids[0]], coords_map[base_vids[1]], coords_map[base_vids[2]]
        if (p_vec + p_vec + p_vec) == (v0 + v1 + v2):
            future_pg_coords: set[tuple[Fraction, Fraction, Fraction]] = set()
            if proof_graph is not None:
                for oid_pg, po_pg in proof_graph.objects.items():
                    if po_pg.object_kind == "point3" and isinstance(po_pg.exact_value, E.Vec3):
                        if oid_pg not in (frame.points if frame is not None else {}):
                            ev_pg = po_pg.exact_value
                            future_pg_coords.add((ev_pg.x, ev_pg.y, ev_pg.z))
            edge_choices = [
                (base_vids[0], base_vids[1], base_vids[2]),
                (base_vids[1], base_vids[2], base_vids[0]),
                (base_vids[2], base_vids[0], base_vids[1]),
            ]
            chosen: tuple[str, str, str, E.Vec3] | None = None
            for a_id, b_id, c_id in edge_choices:
                va_c, vb_c = coords_map[a_id], coords_map[b_id]
                mv_c = E.Vec3((va_c.x + vb_c.x) / 2, (va_c.y + vb_c.y) / 2, (va_c.z + vb_c.z) / 2)
                if (mv_c.x, mv_c.y, mv_c.z) not in future_pg_coords:
                    chosen = (a_id, b_id, c_id, mv_c)
                    break
            if chosen is not None:
                a_id, b_id, c_id, m_vec = chosen
                existing_mid_id = next(
                    (
                        oid_x for oid_x, o_x in obj_map.items()
                        if o_x.get("type") == "point3" and o_x.get("origin") == "given"
                        and oid_x in coords_map and coords_map[oid_x] == m_vec
                    ),
                    None,
                )
                extra_ids: list[str] = []
                if existing_mid_id is not None:
                    m_id = existing_mid_id
                    m_sym = _norm_disp(m_id, names)
                else:
                    used_syms = (
                        {str(v).strip() for v in names.values() if str(v).strip()}
                        | set(coords_map.keys())
                        | (set(frame.points.keys()) if frame is not None else set())
                        | (set(proof_graph.objects.keys()) if proof_graph is not None else set())
                    )
                    m_sym = next((ch for ch in "MNKPQRDEFGHUVWX" if ch not in used_syms), "M₁")
                    m_id = f"base_mid_{a_id}_{b_id}"
                    names[m_id] = m_sym
                    coords_map[m_id] = m_vec
                    if m_id not in obj_map:
                        a_s_m, b_s_m = _norm_disp(a_id, names), _norm_disp(b_id, names)
                        pt_m_obj: dict[str, Any] = {
                            "id": m_id,
                            "label": f"Trung điểm {m_sym}",
                            "notation": m_sym,
                            "reference": m_id,
                            "role": f"Trung điểm {m_sym} của cạnh {a_s_m}{b_s_m}",
                            "display_label": m_sym,
                            "type": "point3",
                            "render": "point_marker",
                            "origin": "derived",
                            "producer": "presentation.base_median",
                            "depends": [a_id, b_id],
                            "dependency_edges": [
                                {"source_id": a_id, "relation": "construction"},
                                {"source_id": b_id, "relation": "construction"},
                            ],
                            "display_group": ["construction"],
                            "formation_roles": ["CONSTRUCT_BASE"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "source": {
                                "provenance": "DERIVED_OBJECT",
                                "proof_node_id": None,
                                "producing_operation_id": "presentation.base_median",
                            },
                            "computational_depends": [a_id, b_id],
                            "visible_prerequisites": [a_id, b_id],
                            "xyz": vec3_to_rational_list(m_vec),
                        }
                        scene_objs.append(pt_m_obj)
                        included_ids.add(m_id)
                        obj_map[m_id] = pt_m_obj
                    extra_ids.append(m_id)
                pair_med = frozenset((c_id, m_id))
                med_sid = next(
                    (
                        str(o["id"]) for o in scene_objs
                        if o.get("type") == "segment3"
                        and frozenset(str(x) for x in (o.get("endpoint_ids") or ())) == pair_med
                    ),
                    None,
                )
                if med_sid is None:
                    med_seg = _make_given_edge_obj(
                        c_id, m_id, coords_map[c_id], m_vec,
                        role_desc="Đường trung tuyến", names=names,
                        formation_roles=["CONSTRUCT_BASE"],
                    )
                    med_sid = f"median_{c_id}_{m_id}"
                    med_seg.update(
                        id=med_sid, reference=med_sid, origin="derived",
                        producer="presentation.base_median",
                        display_group=["construction"],
                        source={
                            "provenance": "DERIVED_OBJECT",
                            "proof_node_id": None,
                            "producing_operation_id": "presentation.base_median",
                        },
                    )
                    scene_objs.append(med_seg)
                    included_ids.add(med_sid)
                    obj_map[med_sid] = med_seg
                extra_ids.append(med_sid)
                a_sym = _norm_disp(a_id, names)
                b_sym = _norm_disp(b_id, names)
                c_sym = _norm_disp(c_id, names)
                p_sym = _norm_disp(foot_id, names)
                b_name = "".join(_norm_disp(v, names) for v in base_vids)
                is_eq_tri = base_shape_vi == "tam giác đều"
                if not is_eq_tri and frame is not None:
                    d01 = _metric_norm_sq(v1 - v0, frame.chart_metric)
                    d12 = _metric_norm_sq(v2 - v1, frame.chart_metric)
                    d20 = _metric_norm_sq(v0 - v2, frame.chart_metric)
                    is_eq_tri = d01 > 0 and d01 == d12 == d20
                med_txt = (
                    f"Lấy trung điểm {m_sym} của cạnh {a_sym}{b_sym}, nối trung tuyến {c_sym}{m_sym} và xác định trọng tâm {p_sym} của tam giác {b_name}."
                )
                med_sub = (
                    f"Trong tam giác đều {b_name}, trọng tâm {p_sym} nằm trên {c_sym}{m_sym} ({c_sym}{p_sym} = 2/3 {c_sym}{m_sym}) và trùng tâm đường tròn ngoại tiếp đáy."
                    if is_eq_tri
                    else f"{p_sym} nằm trên trung tuyến {c_sym}{m_sym} với {c_sym}{p_sym} = 2/3 {c_sym}{m_sym}."
                )
                return med_txt, med_sub, extra_ids, (m_id, a_id, b_id)
    return txt, sub, [], None


def _ensure_segments(
    pairs: list[tuple[str, str]],
    coords_map: dict[str, E.Vec3],
    names: dict[str, str],
    scene_objs: list[dict[str, Any]],
    obj_map: dict[str, dict[str, Any]],
    included_ids: set[str],
    *,
    role_desc: str = "Đường chéo",
) -> list[str]:
    """Segment ids for `pairs`: an existing segment with the same endpoints is reused, otherwise a construction
    segment is added (e.g. the base diagonals a step reasons with)."""
    out: list[str] = []
    for a, b in pairs:
        pair = frozenset((a, b))
        sid = next(
            (str(o["id"]) for o in scene_objs
             if o.get("type") == "segment3" and frozenset(str(x) for x in (o.get("endpoint_ids") or ())) == pair),
            None,
        )
        if sid is None:
            seg = _make_given_edge_obj(a, b, coords_map[a], coords_map[b], role_desc=role_desc, names=names,
                                       formation_roles=["CONSTRUCT_AUXILIARY"])
            sid = f"diag_{a}_{b}"
            seg.update(
                id=sid, reference=sid, origin="derived", producer="presentation.base_diagonal",
                display_group=["construction"],
                source={"provenance": "DERIVED_OBJECT", "proof_node_id": None,
                        "producing_operation_id": "presentation.base_diagonal"},
            )
            if any((obj_map.get(p) or {}).get("authoritative") is False for p in (a, b)):
                seg["authoritative"] = False  # what ends at a presentation helper is one too
            scene_objs.append(seg)
            included_ids.add(sid)
            obj_map[sid] = seg
        out.append(sid)
    return out


def locate_triangle_centre(
    centre_id: str,
    tri_ids: list[str],
    coords_map: dict[str, E.Vec3],
    names: dict[str, str],
    scene_objs: list[dict[str, Any]],
    obj_map: dict[str, dict[str, Any]],
    included_ids: set[str],
    *,
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
) -> tuple[str, str, list[str], list[tuple[str, str, str]]] | None:
    """Lines that show where a centroid (one median) or a circumcentre (two perpendicular bisectors) lies.

    Returns `(text, subtitle, ids to draw, midpoint records)`; new points are added to `coords_map`. None when the plan
    itself builds a midpoint of these edges later (it would be drawn twice): the step then only names the centre.
    """
    text, sub, ids, mid = _materialize_interior_base_foot_witnesses(
        centre_id, tri_ids, coords_map, names, scene_objs, obj_map, included_ids, frame=frame, proof_graph=proof_graph,
    )
    if mid is not None:
        return str(text), str(sub), [mid[0], *(i for i in ids if i != mid[0])], [mid]
    centre = coords_map[centre_id]
    radii = {_metric_norm_sq(coords_map[v] - centre, frame.chart_metric) for v in tri_ids}
    if len(radii) != 1:
        return None
    built = {o.exact_value for o in proof_graph.objects.values() if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3)}
    edges = [(a, b, (coords_map[a] + coords_map[b]).scale(Fraction(1, 2))) for a, b in itertools.combinations(tri_ids, 2)]
    edges = [e for e in edges if e[2] not in built | set(frame.points.values())][:2]
    letters = _unused_letters(names, frame, proof_graph, "MNKEFHPQ")
    if len(edges) < 2 or len(letters) < 2:
        return None
    records: list[tuple[str, str, str]] = []
    for (a, b, vec), sym in zip(edges, letters):
        oid = f"base_mid_{a}_{b}"
        names[oid], coords_map[oid] = sym, vec
        obj_map[oid] = _aux_point_obj(
            oid, sym, vec, [a, b], f"Trung điểm {sym} của cạnh {_norm_disp(a, names)}{_norm_disp(b, names)}",
            producer="presentation.perpendicular_bisector", roles=["CONSTRUCT_AUXILIARY_GEOMETRY"],
        )
        scene_objs.append(obj_map[oid])
        included_ids.add(oid)
        records.append((oid, a, b))
    segs = _ensure_segments(
        [(m, centre_id) for m, _a, _b in records], coords_map, names, scene_objs, obj_map, included_ids, role_desc="Đường trung trực",
    )
    o = _norm_disp(centre_id, names)
    (m1, e1), (m2, e2) = ((names[m], f"{_norm_disp(a, names)}{_norm_disp(b, names)}") for m, a, b in records)
    tri = "".join(_norm_disp(v, names) for v in tri_ids)
    return (
        f"Gọi {m1}, {m2} là trung điểm của {e1}, {e2}; hai đường trung trực {m1}{o}, {m2}{o} cắt nhau tại tâm {o} của đường tròn ngoại tiếp tam giác {tri}.",
        f"{m1}{o} ⊥ {e1} và {m2}{o} ⊥ {e2} nên {' = '.join(f'{o}{_norm_disp(v, names)}' for v in tri_ids)}.",
        [*(m for m, _a, _b in records), *segs],
        records,
    )


def append_missing_source_planes_and_collect_init_steps(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene_objs: list[dict[str, Any]],
    included_ids: set[str],
    names: dict[str, str],
    *,
    deferred_out: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build ordered progressive GIVEN steps + source planes without premature point/plane leakage.

    When `deferred_out` is supplied, curved-solid cutting planes and cutting-plane intersection points that belong to
    later `op.curved_solid_plane_section` nodes can be deferred cleanly until that cutting operation so they NEVER
    appear before the solid shell and cutting plane exist.
    """
    problem_text = str(getattr(frame, "problem_text", "") or "")
    eff_unit, unit_diag = resolve_effective_display_length_unit(frame)
    pt_necessity = classify_point_necessity(frame, proof_graph)
    orphan_point_ids = {pid for pid, info in pt_necessity.items() if not info.get("necessary", True)}
    obj_map = {o["id"]: o for o in scene_objs if o.get("id")}
    points_coords: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            points_coords[oid] = o.exact_value
    if deferred_out is not None:
        deferred_out.setdefault("deferred_plane_steps", {})
        deferred_out.setdefault("deferred_plane_points", {})
        deferred_out.setdefault("deferred_face_planes", [])
        deferred_out.setdefault("edge_line_ref_ids", [])
        deferred_out.setdefault("consumed_proof_node_ids", [])
        deferred_out.setdefault("init_midpoint_records", [])
        deferred_out["unit_diagnostics"] = unit_diag
        deferred_out["omitted_unnecessary_points"] = sorted(orphan_point_ids)

    # Preserve explicitly stated source planes (e.g. axial plane pl_Q on cones, cutting plane pl_P on spheres)
    # while leaving internal polyhedron face candidate planes (`day_*`, `mat_*`, `pl_base`) hidden until needed.
    explicit_source_plane_ids: list[str] = []
    for pl_id, pl_val in sorted(frame.planes.items()):
        if pl_id.startswith(("day_", "mat_", "pl_base")):
            continue
        if isinstance(pl_val, E.Plane3):
            if pl_id not in included_ids:
                m = re.fullmatch(r"pl_([A-Za-z0-9'′α-ωΑ-Ω]+)", pl_id)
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
            if pl_id in obj_map and obj_map[pl_id].get("origin") == "given":
                explicit_source_plane_ids.append(pl_id)

    # Refresh given init IDs (excluding internal computational orphan points)
    given_objs = [o for o in scene_objs if o.get("origin") == "given" and o.get("id") not in orphan_point_ids]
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
        retired_ids: list[str] | None = None,
        pedagogical_category: str = "given",
        verification_refs: list[str] | None = None,
    ) -> None:
        fresh = [x for x in ids if x in obj_map and x not in released]
        if not fresh:
            return
        released.update(fresh)
        spec: dict[str, Any] = {
            "created_ids": fresh,
            "focus_ids": [x for x in (focus or fresh) if x in obj_map][:8],
            "action": action,
            "formation_roles": roles,
            "learner_text": text,
            "pedagogical_subtitle": subtitle,
            "justification_text": explanation,
            "pedagogical_category": pedagogical_category,
        }
        if verification_refs:
            spec["verification_refs"] = list(verification_refs)
        if retired_ids:
            spec["retired_ids"] = [r for r in retired_ids if r in obj_map]
        init_steps.append(spec)

    def _remap_base_face_dep_on_seg(seg_oid: str, poly_target_id: str, poly_vids: list[str]) -> None:
        so = obj_map.get(seg_oid)
        if so is None or len(poly_vids) < 3:
            return
        try:
            b_pl_r = E.Plane3.through(*(points_coords[v] for v in poly_vids[:3]))
            b_key = canonical_plane_key(b_pl_r)
        except Exception:
            return
        remap_ids: set[str] = set()
        for dep in so.get("depends") or ():
            ds = str(dep)
            if ds.startswith(("day_", "mat_", "pl_base")) and ds not in released:
                do = obj_map.get(ds)
                if do and do.get("type") == "plane3" and isinstance(do.get("point"), list) and isinstance(do.get("normal"), list):
                    try:
                        pl_d = E.Plane3(
                            point=E.Vec3(*(Fraction(str(x)) for x in do["point"])),
                            normal=E.Vec3(*(Fraction(str(x)) for x in do["normal"])),
                        )
                        if canonical_plane_key(pl_d) == b_key:
                            remap_ids.add(ds)
                    except Exception:
                        pass
        if not remap_ids:
            return
        for key_r in ("depends", "visible_prerequisites", "computational_depends"):
            vals_r = list(so.get(key_r) or ())
            if vals_r:
                so[key_r] = list(dict.fromkeys(poly_target_id if str(x) in remap_ids else str(x) for x in vals_r))
        if isinstance(so.get("dependency_edges"), list):
            for de in so["dependency_edges"]:
                if isinstance(de, dict) and str(de.get("source_id") or "") in remap_ids:
                    de["source_id"] = poly_target_id

    def _collect_foot_prereqs(
        target_foot_id: str,
        base_poly: str,
        base_vs: list[str],
        forbidden_ids: set[str],
    ) -> tuple[bool, list[str], list[str]]:
        """Collect uncreated causal prerequisites of `target_foot_id` in topological order."""
        if target_foot_id not in obj_map:
            return False, [], []
        _remap_base_face_dep_on_seg(target_foot_id, base_poly, base_vs)
        visited_f: set[str] = set()
        visiting_f: set[str] = set()
        prereq_ids: list[str] = []
        valid_f = True

        def _visit(dep_id: str) -> None:
            nonlocal valid_f
            if not valid_f or dep_id in released or dep_id in visited_f:
                return
            if dep_id == target_foot_id:
                for k_dep in ("depends", "visible_prerequisites", "computational_depends"):
                    for sub in obj_map[target_foot_id].get(k_dep) or ():
                        ds = str(sub)
                        if ds and ds != target_foot_id:
                            _visit(ds)
                return
            if dep_id in forbidden_ids or dep_id in visiting_f:
                valid_f = False
                return
            if dep_id.startswith(("day_", "mat_", "pl_base")):
                valid_f = False
                return
            do = obj_map.get(dep_id)
            if do is None or do.get("render") == "non_visual" or do.get("type") == "quantity":
                return
            visiting_f.add(dep_id)
            _remap_base_face_dep_on_seg(dep_id, base_poly, base_vs)
            for k_dep in ("depends", "visible_prerequisites", "computational_depends"):
                for sub in do.get(k_dep) or ():
                    ds = str(sub)
                    if ds and ds != dep_id:
                        _visit(ds)
            visiting_f.remove(dep_id)
            visited_f.add(dep_id)
            if dep_id not in prereq_ids:
                prereq_ids.append(dep_id)

        _visit(target_foot_id)
        if not valid_f:
            return False, [], []

        will_exist = set(released) | set(prereq_ids) | {target_foot_id}
        node_map_loc = proof_graph.node_map()
        prereq_nids: list[str] = []
        for oid_c in prereq_ids:
            co = obj_map.get(oid_c) or {}
            snid = str((co.get("source") or {}).get("proof_node_id") or "")
            if not snid:
                continue
            nd = node_map_loc.get(snid)
            if nd is None or nd.node_type == "GIVEN":
                continue
            vis_outs = {
                out_o
                for out_o in nd.output_objects
                if out_o in obj_map
                and obj_map[out_o].get("type") != "quantity"
                and obj_map[out_o].get("render") != "non_visual"
            }
            if vis_outs.issubset(will_exist) and snid not in prereq_nids:
                prereq_nids.append(snid)
        return True, prereq_ids, prereq_nids

    # ── Branch 1: Polyhedron Progressive Solid Decomposition ─────────────────────────────────────
    if frame.polyhedron is not None and "solid_main" in obj_map:
        topo = _analyze_polyhedron_topology(
            frame.polyhedron, frame, points_coords, names, proof_graph=proof_graph, problem_text=problem_text
        )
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
                    eid_b = given_seg_by_pair[pair]
                    if eid_b in obj_map and not obj_map[eid_b].get("formation_roles"):
                        obj_map[eid_b]["formation_roles"] = ["CONSTRUCT_BASE"]
                    base_seg_ids.append(eid_b)
                else:
                    eo = _make_given_edge_obj(
                        u_id, w_id, poly.vertices[u_i], poly.vertices[w_i],
                        role_desc="Cạnh đáy", names=names, formation_roles=["CONSTRUCT_BASE"],
                    )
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
                topo["base_shape_vi"], base_vids, base_pts, frame.chart_metric, eff_unit, names,
                problem_text=problem_text,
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
            int_foot_id = topo.get("interior_perp_foot_id")
            edge_foot: dict[str, Any] | None = None
            if perp_bi is None and not int_foot_id:
                edge_foot = _altitude_foot_on_base_edge(poly.vertices[apex_i], base_vids, base_pts, frame, proof_graph, names)
            if edge_foot is not None:
                int_foot_id = edge_foot["id"]
                names[int_foot_id] = edge_foot["symbol"]
                points_coords[int_foot_id] = edge_foot["vec"]
                scene_objs.append(edge_foot["object"])
                included_ids.add(int_foot_id)
                obj_map[int_foot_id] = edge_foot["object"]
            rem_base_indices = list(base_idx)
            if perp_bi is not None:
                foot_id = v_ids[perp_bi]
                foot_sym = _norm_disp(foot_id, names)
                h_len = _edge_len_str(poly.vertices[apex_i], poly.vertices[perp_bi], frame.chart_metric, eff_unit)
                alt_step_idx = len(init_steps)
                alt_pw: dict[str, Any] | None = None
                if len(base_vids) >= 3:
                    try:
                        pts_rat_local = {pid_x: [pv_x.x, pv_x.y, pv_x.z] for pid_x, pv_x in points_coords.items()}
                        cert = certificates.certify_line_plane_perpendicularity(
                            from_id=apex_id,
                            foot_id=foot_id,
                            plane_id=base_poly_id,
                            plane_vertex_ids=base_vids[:3],
                            points_by_id=pts_rat_local,
                            chart_metric=frame.chart_metric,
                            provenance_status="PROVEN",
                            rule="given_solid_altitude",
                        )
                        cert["min_step"] = alt_step_idx
                        alt_pw = cert
                    except certificates.CertificateError:
                        alt_pw = None
                pair = frozenset((apex_id, foot_id))
                if pair in given_seg_by_pair:
                    h_seg_id = given_seg_by_pair[pair]
                    if h_seg_id in obj_map:
                        if not obj_map[h_seg_id].get("formation_roles"):
                            obj_map[h_seg_id]["formation_roles"] = ["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"]
                        if alt_pw is not None and not obj_map[h_seg_id].get("perpendicular_witness"):
                            obj_map[h_seg_id]["perpendicular_witness"] = alt_pw
                else:
                    heo = _make_given_edge_obj(
                        apex_id, foot_id, poly.vertices[apex_i], poly.vertices[perp_bi],
                        role_desc="Đường cao", names=names,
                        formation_roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"],
                        perpendicular_witness=alt_pw,
                    )
                    scene_objs.append(heo)
                    included_ids.add(heo["id"])
                    obj_map[heo["id"]] = heo
                    given_seg_by_pair[pair] = heo["id"]
                    h_seg_id = heo["id"]
                show_h_len = _is_segment_length_explicitly_given(
                    problem_text, apex_sym, foot_sym, is_altitude=True
                )
                h_name = _edge_symbol_in_problem_text(problem_text, apex_sym, foot_sym) or f"{apex_sym}{foot_sym}"
                h_len_clause = f", {h_name} = {h_len}" if show_h_len else ""
                _add_step(
                    ids=[apex_id, h_seg_id],
                    focus=[apex_id, foot_id, h_seg_id],
                    action="CREATE",
                    roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"],
                    text=f"Từ {foot_sym} dựng {h_name} ⊥ ({base_sym}){h_len_clause}.",
                    subtitle="",
                    explanation=f"Vì {h_name} ⊥ ({base_sym}) tại hình chiếu {foot_sym} nên {h_name} vuông góc với mọi đường thẳng nằm trong ({base_sym}).",
                )
                rem_base_indices = [k for k in base_idx if k != perp_bi]
            elif int_foot_id and int_foot_id in obj_map and int_foot_id in points_coords:
                foot_id = str(int_foot_id)
                int_foot_nid = topo.get("interior_perp_foot_derived_nid")
                foot_vec = points_coords[foot_id]
                foot_sym = _norm_disp(foot_id, names)
                ok_foot, foot_prereq_ids, foot_prereq_nids = _collect_foot_prereqs(
                    foot_id, base_poly_id, base_vids, {apex_id}
                )
                if ok_foot:
                    foot_txt, foot_sub, foot_witness_ids, foot_mid_rec = _materialize_interior_base_foot_witnesses(
                        foot_id, base_vids, points_coords, names, scene_objs, obj_map, included_ids,
                        frame=frame, proof_graph=proof_graph, base_shape_vi=str(topo.get("base_shape_vi") or ""),
                    )
                    if edge_foot is not None:
                        foot_txt, foot_mid_rec = edge_foot["text"], edge_foot["midpoint_record"]
                    foot_vrefs = [f"proof_node:{nid_f}" for nid_f in (*foot_prereq_nids, int_foot_nid) if nid_f]
                    foot_step_idx = len(init_steps)
                    _add_step(
                        ids=[*foot_prereq_ids, *foot_witness_ids, foot_id],
                        focus=[foot_id, *foot_witness_ids, base_poly_id],
                        action="CREATE",
                        roles=["CONSTRUCT_BASE"],
                        text=foot_txt or f"Xác định chân đường cao {foot_sym} của hình chóp trên đáy ({base_sym}).",
                        subtitle=foot_sub or "",
                        pedagogical_category=("derived" if (int_foot_nid or foot_prereq_nids) else "given"),
                        verification_refs=foot_vrefs or None,
                    )
                    if deferred_out is not None and foot_mid_rec is not None:
                        deferred_out["init_midpoint_records"].append((*foot_mid_rec, foot_step_idx))
                    if deferred_out is not None:
                        for nid_c in (*foot_prereq_nids, int_foot_nid):
                            if nid_c and nid_c not in deferred_out["consumed_proof_node_ids"]:
                                deferred_out["consumed_proof_node_ids"].append(nid_c)
                h_len = _edge_len_str(poly.vertices[apex_i], foot_vec, frame.chart_metric, eff_unit)
                alt_step_idx = len(init_steps)
                alt_pw = None
                if len(base_vids) >= 3:
                    try:
                        pts_rat_local = {pid_x: [pv_x.x, pv_x.y, pv_x.z] for pid_x, pv_x in points_coords.items()}
                        cert = certificates.certify_line_plane_perpendicularity(
                            from_id=apex_id,
                            foot_id=foot_id,
                            plane_id=base_poly_id,
                            plane_vertex_ids=base_vids[:3],
                            points_by_id=pts_rat_local,
                            chart_metric=frame.chart_metric,
                            provenance_status="PROVEN",
                            rule="given_solid_altitude",
                        )
                        cert["min_step"] = alt_step_idx
                        alt_pw = cert
                    except certificates.CertificateError:
                        alt_pw = None
                pair = frozenset((apex_id, foot_id))
                existing_any_seg = given_seg_by_pair.get(pair) or next(
                    (
                        so_a["id"]
                        for so_a in scene_objs
                        if so_a.get("type") == "segment3"
                        and len(so_a.get("endpoint_ids") or ()) == 2
                        and frozenset((str(so_a["endpoint_ids"][0]), str(so_a["endpoint_ids"][1]))) == pair
                    ),
                    None,
                )
                prereq_given_deps: list[str] = []
                can_promote_existing = False
                if existing_any_seg and existing_any_seg in obj_map and existing_any_seg not in released:
                    _remap_base_face_dep_on_seg(existing_any_seg, base_poly_id, base_vids)
                    visited_pr: set[str] = set()
                    can_promote_existing = True
                    exempt_pr = {apex_id, foot_id, existing_any_seg}

                    def _collect_prereq_given(dep_id: str) -> None:
                        nonlocal can_promote_existing
                        if not can_promote_existing or dep_id in visited_pr or dep_id in released or dep_id in exempt_pr:
                            return
                        if dep_id.startswith(("day_", "mat_", "pl_base")):
                            return
                        visited_pr.add(dep_id)
                        dep_obj = obj_map.get(dep_id)
                        if dep_obj is None or dep_obj.get("origin") != "given":
                            can_promote_existing = False
                            return
                        for k_dep in ("depends", "visible_prerequisites", "computational_depends"):
                            for sub in dep_obj.get(k_dep) or ():
                                _collect_prereq_given(str(sub))
                        if can_promote_existing and dep_id not in prereq_given_deps:
                            prereq_given_deps.append(dep_id)

                    seg_obj = obj_map[existing_any_seg]
                    for k_dep in ("depends", "visible_prerequisites", "computational_depends"):
                        for sub in seg_obj.get(k_dep) or ():
                            _collect_prereq_given(str(sub))

                h_step_ids: list[str]
                h_verif_refs: list[str] | None = None
                h_ped_cat = "given"
                if existing_any_seg and can_promote_existing:
                    h_seg_id = existing_any_seg
                    if not obj_map[h_seg_id].get("formation_roles"):
                        obj_map[h_seg_id]["formation_roles"] = ["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"]
                    pw_cur = obj_map[h_seg_id].get("perpendicular_witness")
                    if isinstance(pw_cur, dict):
                        pw_cur["min_step"] = alt_step_idx
                    elif alt_pw is not None:
                        obj_map[h_seg_id]["perpendicular_witness"] = alt_pw
                    h_step_ids = [apex_id, h_seg_id, *prereq_given_deps]
                    if obj_map[h_seg_id].get("origin") != "given":
                        h_ped_cat = "constructed"
                    src_nid = str((obj_map[h_seg_id].get("source") or {}).get("proof_node_id") or "")
                    if src_nid:
                        h_verif_refs = [f"proof_node:{src_nid}"]
                        src_nd = proof_graph.node_map().get(src_nid)
                        if (
                            src_nd is not None
                            and src_nd.producing_operation_id == "op.project_point_to_plane"
                            and deferred_out is not None
                            and not ({"target", "distance_witness"} & set(obj_map[h_seg_id].get("display_group") or ()))
                        ):
                            for out_o in src_nd.output_objects:
                                if out_o != h_seg_id and out_o in obj_map and obj_map[out_o].get("type") == "line3":
                                    _remap_base_face_dep_on_seg(out_o, base_poly_id, base_vids)
                                    dg_l = list(obj_map[out_o].get("display_group") or [])
                                    if "edge_line_ref" not in dg_l:
                                        dg_l.append("edge_line_ref")
                                    obj_map[out_o]["display_group"] = dg_l
                                    if out_o not in deferred_out["edge_line_ref_ids"]:
                                        deferred_out["edge_line_ref_ids"].append(out_o)
                                    released.add(out_o)
                            if src_nid not in deferred_out["consumed_proof_node_ids"]:
                                deferred_out["consumed_proof_node_ids"].append(src_nid)
                else:
                    heo = _make_given_edge_obj(
                        apex_id, foot_id, poly.vertices[apex_i], foot_vec,
                        role_desc="Đường cao", names=names,
                        formation_roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"],
                        perpendicular_witness=alt_pw,
                    )
                    scene_objs.append(heo)
                    included_ids.add(heo["id"])
                    obj_map[heo["id"]] = heo
                    given_seg_by_pair[pair] = heo["id"]
                    h_seg_id = heo["id"]
                    h_step_ids = [apex_id, h_seg_id]
                show_h_len = _is_segment_length_explicitly_given(
                    problem_text, apex_sym, foot_sym, is_altitude=True
                )
                h_len_clause = f", {apex_sym}{foot_sym} = {h_len}" if show_h_len else ""
                h_sub = ""
                h_expl = f"Vì {apex_sym}{foot_sym} ⊥ ({base_sym}) tại hình chiếu {foot_sym} nên {apex_sym}{foot_sym} vuông góc với mọi đường thẳng nằm trong ({base_sym})."
                if not show_h_len and base_idx:
                    lat_nsqs = [_metric_norm_sq(poly.vertices[apex_i] - poly.vertices[bi], frame.chart_metric) for bi in base_idx]
                    if lat_nsqs and lat_nsqs[0] > 0 and all(x == lat_nsqs[0] for x in lat_nsqs):
                        eq_edges_str = " = ".join(f"{apex_sym}{_norm_disp(v_ids[bi], names)}" for bi in base_idx)
                        lat_len_str = _edge_len_str(poly.vertices[apex_i], poly.vertices[base_idx[0]], frame.chart_metric, eff_unit)
                        lat_len_stated = (
                            any(
                                _is_segment_length_explicitly_given(problem_text, apex_sym, _norm_disp(v_ids[bi], names))
                                for bi in base_idx
                            )
                            or bool(re.search(r"cạnh\s+bên|tứ\s+diện\s+đều|các\s+cạnh\s+(?:đều\s+)?bằng", problem_text, re.IGNORECASE | re.UNICODE))
                        )
                        if lat_len_stated and lat_len_str:
                            h_len_clause = f" sao cho {eq_edges_str} = {lat_len_str}"
                        else:
                            h_len_clause = f" sao cho {eq_edges_str}"
                        h_sub = f"Do {eq_edges_str} nên hình chiếu vuông góc của {apex_sym} lên ({base_sym}) trùng tâm {foot_sym}."
                        h_expl = f"Vì {eq_edges_str} nên chân đường cao {foot_sym} cách đều các đỉnh đáy; đường cao {apex_sym}{foot_sym} ⊥ ({base_sym}) xác định duy nhất vị trí đỉnh {apex_sym}."
                if edge_foot is not None:
                    h_sub = edge_foot["altitude_reason"].format(apex=apex_sym)
                    if not show_h_len and edge_foot["face_shape"]:
                        h_len_clause = f" sao cho {edge_foot['face_shape']}"
                _add_step(
                    ids=h_step_ids,
                    focus=[apex_id, foot_id, h_seg_id],
                    action="CREATE",
                    roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"],
                    text=f"Từ {foot_sym} dựng {apex_sym}{foot_sym} ⊥ ({base_sym}){h_len_clause}.",
                    subtitle=h_sub,
                    explanation=h_expl,
                    pedagogical_category=h_ped_cat,
                    verification_refs=h_verif_refs,
                )
                if deferred_out is not None:
                    # The altitude already drawn IS any perpendicular-to-base line through its foot (the circumscribed
                    # axis of a regular pyramid): reuse the segment, never draw that line again as its own step.
                    apex_vec_h = poly.vertices[apex_i]
                    for ax_nd in proof_graph.nodes:
                        if ax_nd.producing_operation_id != "op.line_perp_plane_through_point":
                            continue
                        for ax_o in ax_nd.output_objects:
                            ax_val = getattr(proof_graph.objects.get(ax_o), "exact_value", None)
                            if (
                                isinstance(ax_val, E.Line3)
                                and (apex_vec_h - ax_val.point).cross(ax_val.direction).is_zero()
                                and (foot_vec - ax_val.point).cross(ax_val.direction).is_zero()
                                and ax_o in obj_map
                            ):
                                dg_ax = list(obj_map[ax_o].get("display_group") or [])
                                if "edge_line_ref" not in dg_ax:
                                    dg_ax.append("edge_line_ref")
                                obj_map[ax_o]["display_group"] = dg_ax
                                if ax_o not in deferred_out["edge_line_ref_ids"]:
                                    deferred_out["edge_line_ref_ids"].append(ax_o)
                                released.add(ax_o)
                                if ax_nd.node_id not in deferred_out["consumed_proof_node_ids"]:
                                    deferred_out["consumed_proof_node_ids"].append(ax_nd.node_id)

            lat_seg_ids: list[str] = []
            lat_syms: list[str] = []
            other_vert_syms: list[str] = []
            for bi in rem_base_indices:
                b_id = v_ids[bi]
                pair = frozenset((apex_id, b_id))
                if pair in given_seg_by_pair:
                    sid = given_seg_by_pair[pair]
                    if sid in obj_map and not obj_map[sid].get("formation_roles"):
                        obj_map[sid]["formation_roles"] = ["CONSTRUCT_LATERAL_BOUNDARY"]
                else:
                    leo = _make_given_edge_obj(
                        apex_id, b_id, poly.vertices[apex_i], poly.vertices[bi],
                        role_desc="Cạnh bên", names=names, formation_roles=["CONSTRUCT_LATERAL_BOUNDARY"],
                    )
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
            if deferred_out is not None:
                for pl_g in face_plane_givens:
                    if pl_g not in deferred_out["deferred_face_planes"]:
                        deferred_out["deferred_face_planes"].append(pl_g)
                for ln_g in line_givens:
                    if ln_g not in deferred_out["edge_line_ref_ids"]:
                        deferred_out["edge_line_ref_ids"].append(ln_g)
                released.update(face_plane_givens)
                released.update(line_givens)
            solid_name = topo.get("source_name") or f"{apex_sym}.{base_sym}"
            v_join = ", ".join(other_vert_syms)
            close_text = (
                f"Nối {apex_sym} với {v_join} hoàn thiện {topo['kind_vi']} {solid_name}."
                if (perp_bi is not None or (int_foot_id and apex_id in released))
                else f"Xác định đỉnh {apex_sym}, nối {', '.join(lat_syms)} và hoàn thiện {topo['kind_vi']} {solid_name}."
            )
            _add_step(
                ids=[*solid_extra_pts, apex_id, *lat_seg_ids, "solid_main"],
                focus=[apex_id, *lat_seg_ids, "solid_main"],
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY", "CLOSE_SOLID"],
                text=close_text,
                subtitle="",
            )

        elif topo is not None and topo["kind"] == "prism":
            v_ids = topo["vertex_ids"]
            bot_idx, top_idx = topo["bottom_indices"], topo["top_indices"]
            bot_vids = [v_ids[k] for k in bot_idx]
            top_vids = [v_ids[k] for k in top_idx]
            bot_pts = [poly.vertices[k] for k in bot_idx]
            bot_sym = "".join(_norm_disp(x, names) for x in bot_vids)
            top_sym = "".join(_norm_disp(x, names) for x in top_vids)

            def _ensure_ring(indices: list[int], prefix: str, edge_roles: list[str]) -> list[str]:
                sids: list[str] = []
                for k in range(len(indices)):
                    u_i, w_i = indices[k], indices[(k + 1) % len(indices)]
                    u_id, w_id = v_ids[u_i], v_ids[w_i]
                    pair = frozenset((u_id, w_id))
                    if pair in given_seg_by_pair:
                        eid_r = given_seg_by_pair[pair]
                        if eid_r in obj_map and not obj_map[eid_r].get("formation_roles"):
                            obj_map[eid_r]["formation_roles"] = list(edge_roles)
                        sids.append(eid_r)
                    else:
                        eo = _make_given_edge_obj(
                            u_id, w_id, poly.vertices[u_i], poly.vertices[w_i],
                            role_desc=prefix, names=names, formation_roles=list(edge_roles),
                        )
                        scene_objs.append(eo)
                        included_ids.add(eo["id"])
                        obj_map[eo["id"]] = eo
                        given_seg_by_pair[pair] = eo["id"]
                        sids.append(eo["id"])
                return sids

            bot_seg_ids = _ensure_ring(bot_idx, "Cạnh đáy dưới", ["CONSTRUCT_BASE"])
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
                topo["base_shape_vi"], bot_vids, bot_pts, frame.chart_metric, eff_unit, names,
                problem_text=problem_text,
            )
            _add_step(
                ids=[*bot_vids, *bot_seg_ids, bot_poly_id],
                focus=[*bot_vids, bot_poly_id],
                action="INIT",
                roles=["CONSTRUCT_BASE"],
                text=bot_title,
                subtitle=bot_sub,
            )

            ob_alt = topo.get("oblique_altitude") if not topo["is_right"] else None
            if ob_alt is not None and len(bot_vids) >= 3:
                top_i_ob = int(ob_alt["top_index"])
                top_id_ob = v_ids[top_i_ob]
                top_sym_ob = _norm_disp(top_id_ob, names)
                foot_id_ob = str(ob_alt["foot_id"])
                foot_nid_ob = ob_alt.get("foot_derived_nid")
                foot_sym_ob = _norm_disp(foot_id_ob, names)
                if ob_alt.get("foot_bot_index") is None and foot_id_ob in obj_map and foot_id_ob not in released and foot_id_ob in points_coords:
                    top_forbidden_ob = {v_ids[i_top] for i_top in top_idx if v_ids[i_top] not in released}
                    ok_foot_ob, foot_prereq_ids_ob, foot_prereq_nids_ob = _collect_foot_prereqs(
                        foot_id_ob, bot_poly_id, bot_vids, top_forbidden_ob
                    )
                    if ok_foot_ob:
                        f_txt_ob, f_sub_ob, f_wit_ids_ob, f_mid_ob = _materialize_interior_base_foot_witnesses(
                            foot_id_ob, bot_vids, points_coords, names, scene_objs, obj_map, included_ids,
                            frame=frame, proof_graph=proof_graph, base_shape_vi=str(topo.get("base_shape_vi") or ""),
                        )
                        if not f_txt_ob and obj_map[foot_id_ob].get("origin") == "derived":
                            f_deps_ob = [str(d) for d in (obj_map[foot_id_ob].get("depends") or ()) if d in points_coords]
                            if len(f_deps_ob) == 2:
                                da_ob, db_ob = points_coords[f_deps_ob[0]], points_coords[f_deps_ob[1]]
                                if (points_coords[foot_id_ob] + points_coords[foot_id_ob]) == (da_ob + db_ob):
                                    sa_ob, sb_ob = _norm_disp(f_deps_ob[0], names), _norm_disp(f_deps_ob[1], names)
                                    f_txt_ob = f"Lấy trung điểm {foot_sym_ob} của cạnh {sa_ob}{sb_ob} trên đáy ({bot_sym})."
                                    f_sub_ob = f"{foot_sym_ob} là trung điểm của đoạn {sa_ob}{sb_ob}, đóng vai trò chân đường cao lăng trụ xiên."
                        foot_vrefs_ob = [f"proof_node:{nid_f}" for nid_f in (*foot_prereq_nids_ob, foot_nid_ob) if nid_f]
                        f_step_idx_ob = len(init_steps)
                        _add_step(
                            ids=[*foot_prereq_ids_ob, *f_wit_ids_ob, foot_id_ob],
                            focus=[foot_id_ob, *f_wit_ids_ob, bot_poly_id],
                            action="CREATE",
                            roles=["CONSTRUCT_BASE"],
                            text=f_txt_ob or f"Xác định chân đường cao {foot_sym_ob} của lăng trụ trên đáy ({bot_sym}).",
                            subtitle=f_sub_ob or "",
                            pedagogical_category=("derived" if (foot_nid_ob or foot_prereq_nids_ob) else "given"),
                            verification_refs=foot_vrefs_ob or None,
                        )
                        if deferred_out is not None and f_mid_ob is not None:
                            deferred_out["init_midpoint_records"].append((*f_mid_ob, f_step_idx_ob))
                        if deferred_out is not None:
                            for nid_c in (*foot_prereq_nids_ob, foot_nid_ob):
                                if nid_c and nid_c not in deferred_out["consumed_proof_node_ids"]:
                                    deferred_out["consumed_proof_node_ids"].append(nid_c)

                if foot_id_ob in points_coords and top_id_ob in obj_map:
                    foot_vec_ob = points_coords[foot_id_ob]
                    alt_step_idx_ob = len(init_steps)
                    alt_pw_ob: dict[str, Any] | None = None
                    try:
                        pts_rat_local = {pid_x: [pv_x.x, pv_x.y, pv_x.z] for pid_x, pv_x in points_coords.items()}
                        cert_ob = certificates.certify_line_plane_perpendicularity(
                            from_id=top_id_ob,
                            foot_id=foot_id_ob,
                            plane_id=bot_poly_id,
                            plane_vertex_ids=bot_vids[:3],
                            points_by_id=pts_rat_local,
                            chart_metric=frame.chart_metric,
                            provenance_status="PROVEN",
                            rule="given_oblique_prism_altitude",
                        )
                        cert_ob["min_step"] = alt_step_idx_ob
                        alt_pw_ob = cert_ob
                    except certificates.CertificateError:
                        alt_pw_ob = None
                    pair_ob = frozenset((top_id_ob, foot_id_ob))
                    alt_seg_ob = given_seg_by_pair.get(pair_ob) or next(
                        (
                            so_a["id"]
                            for so_a in scene_objs
                            if so_a.get("type") == "segment3"
                            and len(so_a.get("endpoint_ids") or ()) == 2
                            and frozenset((str(so_a["endpoint_ids"][0]), str(so_a["endpoint_ids"][1]))) == pair_ob
                        ),
                        None,
                    )
                    if alt_seg_ob and alt_seg_ob in obj_map:
                        _remap_base_face_dep_on_seg(alt_seg_ob, bot_poly_id, bot_vids)
                        if "CONSTRUCT_HEIGHT" not in (obj_map[alt_seg_ob].get("formation_roles") or ()):
                            obj_map[alt_seg_ob]["formation_roles"] = ["CONSTRUCT_HEIGHT"]
                        if alt_pw_ob is not None and not obj_map[alt_seg_ob].get("perpendicular_witness"):
                            obj_map[alt_seg_ob]["perpendicular_witness"] = alt_pw_ob
                        elif isinstance(obj_map[alt_seg_ob].get("perpendicular_witness"), dict):
                            obj_map[alt_seg_ob]["perpendicular_witness"]["min_step"] = alt_step_idx_ob
                    else:
                        heo_ob = _make_given_edge_obj(
                            top_id_ob, foot_id_ob, poly.vertices[top_i_ob], foot_vec_ob,
                            role_desc="Đường cao", names=names,
                            formation_roles=["CONSTRUCT_HEIGHT"],
                            perpendicular_witness=alt_pw_ob,
                        )
                        scene_objs.append(heo_ob)
                        included_ids.add(heo_ob["id"])
                        obj_map[heo_ob["id"]] = heo_ob
                        given_seg_by_pair[pair_ob] = heo_ob["id"]
                        alt_seg_ob = heo_ob["id"]

                    alt_verif_ob: list[str] | None = None
                    alt_ped_cat_ob = "given" if obj_map[alt_seg_ob].get("origin") == "given" else "constructed"
                    src_nid_ob = str((obj_map[alt_seg_ob].get("source") or {}).get("proof_node_id") or "")
                    if src_nid_ob:
                        alt_verif_ob = [f"proof_node:{src_nid_ob}"]
                        src_nd_ob = proof_graph.node_map().get(src_nid_ob)
                        if (
                            src_nd_ob is not None
                            and src_nd_ob.producing_operation_id == "op.project_point_to_plane"
                            and deferred_out is not None
                            and not ({"target", "distance_witness"} & set(obj_map[alt_seg_ob].get("display_group") or ()))
                        ):
                            for out_o in src_nd_ob.output_objects:
                                if out_o != alt_seg_ob and out_o in obj_map and obj_map[out_o].get("type") == "line3":
                                    _remap_base_face_dep_on_seg(out_o, bot_poly_id, bot_vids)
                                    dg_l = list(obj_map[out_o].get("display_group") or [])
                                    if "edge_line_ref" not in dg_l:
                                        dg_l.append("edge_line_ref")
                                    obj_map[out_o]["display_group"] = dg_l
                                    if out_o not in deferred_out["edge_line_ref_ids"]:
                                        deferred_out["edge_line_ref_ids"].append(out_o)
                                    released.add(out_o)
                            if src_nid_ob not in deferred_out["consumed_proof_node_ids"]:
                                deferred_out["consumed_proof_node_ids"].append(src_nid_ob)
                    alt_len_ob = _edge_len_str(poly.vertices[top_i_ob], foot_vec_ob, frame.chart_metric, eff_unit)
                    show_ob_len = _is_segment_length_explicitly_given(
                        problem_text, top_sym_ob, foot_sym_ob, is_altitude=True
                    )
                    ob_len_clause = f", {top_sym_ob}{foot_sym_ob} = {alt_len_ob}" if show_ob_len else ""
                    _add_step(
                        ids=[top_id_ob, alt_seg_ob],
                        focus=[top_id_ob, foot_id_ob, alt_seg_ob],
                        action="CREATE",
                        roles=["CONSTRUCT_HEIGHT"],
                        text=f"Từ {foot_sym_ob} dựng {top_sym_ob}{foot_sym_ob} ⊥ ({bot_sym}){ob_len_clause}.",
                        subtitle="",
                        explanation=f"Đường cao {top_sym_ob}{foot_sym_ob} ⊥ ({bot_sym}) tại {foot_sym_ob} xác định cao độ giữa hai mặt đáy song song của lăng trụ xiên.",
                        pedagogical_category=alt_ped_cat_ob,
                        verification_refs=alt_verif_ob,
                    )

            lat_seg_ids = []
            lat_syms = []
            lat_len0 = ""
            lat_preferred_sym = ""
            lat_preferred_len = ""
            lat_pair_by_sym: dict[str, tuple[str, str, str]] = {}
            lat_edge_roles = ["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"] if topo["is_right"] else ["CONSTRUCT_LATERAL_BOUNDARY"]
            for u_i, w_i in topo["lateral_pairs"]:
                u_id, w_id = v_ids[u_i], v_ids[w_i]
                cur_len = _edge_len_str(poly.vertices[u_i], poly.vertices[w_i], frame.chart_metric, eff_unit)
                if not lat_len0:
                    lat_len0 = cur_len
                pair = frozenset((u_id, w_id))
                if pair in given_seg_by_pair:
                    sid = given_seg_by_pair[pair]
                    if sid in obj_map and not obj_map[sid].get("formation_roles"):
                        obj_map[sid]["formation_roles"] = list(lat_edge_roles)
                else:
                    leo = _make_given_edge_obj(
                        u_id, w_id, poly.vertices[u_i], poly.vertices[w_i],
                        role_desc="Cạnh bên", names=names, formation_roles=list(lat_edge_roles),
                    )
                    scene_objs.append(leo)
                    included_ids.add(leo["id"])
                    obj_map[leo["id"]] = leo
                    given_seg_by_pair[pair] = leo["id"]
                    sid = leo["id"]
                lat_seg_ids.append(sid)
                u_disp = _norm_disp(u_id, names)
                w_disp = _norm_disp(w_id, names)
                sym_uw = f"{u_disp}{w_disp}"
                lat_syms.append(sym_uw)
                lat_pair_by_sym[sym_uw] = (sid, w_id, u_id)
                lat_pair_by_sym[sym_uw[::-1]] = (sid, w_id, u_id)
                if not lat_preferred_sym and _edge_symbol_in_problem_text(problem_text, u_disp, w_disp):
                    lat_preferred_sym = _edge_symbol_in_problem_text(problem_text, u_disp, w_disp) or sym_uw
                    lat_preferred_len = cur_len

            if lat_preferred_sym and lat_preferred_sym not in lat_syms:
                # Replace reversed spelling if matched in reverse
                lat_syms = [lat_preferred_sym if s[::-1] == lat_preferred_sym else s for s in lat_syms]
            chosen_lat_sym = lat_preferred_sym or (lat_syms[0] if lat_syms else "")
            chosen_lat_len = lat_preferred_len or lat_len0
            lat_verif_refs: list[str] = []
            if topo["is_right"] and len(bot_vids) >= 3:
                pts_rat_local = {pid_x: [pv_x.x, pv_x.y, pv_x.z] for pid_x, pv_x in points_coords.items()}
                bot_vid_set = set(bot_vids)
                bot_vecs_r = [poly.vertices[k] for k in bot_idx[:3]]
                top_to_bot_lat: dict[str, tuple[str, str]] = {}
                for u_i_r, w_i_r in topo["lateral_pairs"]:
                    u_id_r, w_id_r = v_ids[u_i_r], v_ids[w_i_r]
                    sid_r = given_seg_by_pair.get(frozenset((u_id_r, w_id_r)))
                    if not sid_r or sid_r not in obj_map:
                        continue
                    top_v_r, bot_v_r = (w_id_r, u_id_r) if u_id_r in bot_vid_set else (u_id_r, w_id_r)
                    top_to_bot_lat[top_v_r] = (bot_v_r, sid_r)
                if deferred_out is not None:
                    for cand_nd_r in proof_graph.nodes:
                        if cand_nd_r.producing_operation_id != "op.project_point_to_plane":
                            continue
                        in_ctx_r = (cand_nd_r.geometry_context or {}).get("inputs") or {}
                        pt_in_r = str(in_ctx_r.get("point") or (cand_nd_r.input_object_ids[0] if len(cand_nd_r.input_object_ids) > 0 else ""))
                        pl_in_r = str(in_ctx_r.get("plane") or (cand_nd_r.input_object_ids[1] if len(cand_nd_r.input_object_ids) > 1 else ""))
                        if pt_in_r not in top_to_bot_lat:
                            continue
                        bot_v_r, sid_r = top_to_bot_lat[pt_in_r]
                        if {"target", "distance_witness"} & set(obj_map[sid_r].get("display_group") or ()):
                            continue
                        pl_r_obj = proof_graph.objects.get(pl_in_r)
                        pl_r_val = pl_r_obj.exact_value if pl_r_obj is not None else None
                        is_onto_base = bool(
                            isinstance(pl_r_val, E.Plane3)
                            and all(pl_r_val.signed_eval(bv) == 0 for bv in bot_vecs_r)
                        )
                        if not is_onto_base:
                            continue
                        if not obj_map[sid_r].get("perpendicular_witness"):
                            try:
                                cert_r = certificates.certify_line_plane_perpendicularity(
                                    from_id=pt_in_r,
                                    foot_id=bot_v_r,
                                    plane_id=bot_poly_id,
                                    plane_vertex_ids=bot_vids[:3],
                                    points_by_id=pts_rat_local,
                                    chart_metric=frame.chart_metric,
                                    provenance_status="PROVEN",
                                    rule="given_prism_altitude",
                                )
                                cert_r["min_step"] = len(init_steps)
                                obj_map[sid_r]["perpendicular_witness"] = cert_r
                            except certificates.CertificateError:
                                pass
                        for out_o_r in (*cand_nd_r.output_objects, *cand_nd_r.object_refs):
                            if out_o_r != sid_r and out_o_r in obj_map and obj_map[out_o_r].get("type") == "line3":
                                _remap_base_face_dep_on_seg(out_o_r, bot_poly_id, bot_vids)
                                dg_lr = list(obj_map[out_o_r].get("display_group") or [])
                                if "edge_line_ref" not in dg_lr:
                                    dg_lr.append("edge_line_ref")
                                obj_map[out_o_r]["display_group"] = dg_lr
                                if out_o_r not in deferred_out["edge_line_ref_ids"]:
                                    deferred_out["edge_line_ref_ids"].append(out_o_r)
                                released.add(out_o_r)
                        if cand_nd_r.node_id not in deferred_out["consumed_proof_node_ids"]:
                            deferred_out["consumed_proof_node_ids"].append(cand_nd_r.node_id)
                        vref_r = f"proof_node:{cand_nd_r.node_id}"
                        if vref_r not in lat_verif_refs:
                            lat_verif_refs.append(vref_r)
                if chosen_lat_sym in lat_pair_by_sym:
                    lat_sid_p, top_vid_p, bot_vid_p = lat_pair_by_sym[chosen_lat_sym]
                    if lat_sid_p in obj_map and not obj_map[lat_sid_p].get("perpendicular_witness"):
                        try:
                            cert = certificates.certify_line_plane_perpendicularity(
                                from_id=top_vid_p,
                                foot_id=bot_vid_p,
                                plane_id=bot_poly_id,
                                plane_vertex_ids=bot_vids[:3],
                                points_by_id=pts_rat_local,
                                chart_metric=frame.chart_metric,
                                provenance_status="PROVEN",
                                rule="given_prism_altitude",
                            )
                            cert["min_step"] = len(init_steps)
                            obj_map[lat_sid_p]["perpendicular_witness"] = cert
                        except certificates.CertificateError:
                            pass
            dir_note = "vuông góc với mặt đáy" if topo["is_right"] else "song song và bằng nhau"
            lat_u_disp_chk, lat_w_disp_chk = ("", "")
            if chosen_lat_sym in lat_pair_by_sym:
                _, tw_c, tu_c = lat_pair_by_sym[chosen_lat_sym]
                lat_u_disp_chk, lat_w_disp_chk = _norm_disp(tu_c, names), _norm_disp(tw_c, names)
            show_lat_len = bool(
                chosen_lat_sym
                and chosen_lat_len
                and _is_segment_length_explicitly_given(
                    problem_text,
                    lat_u_disp_chk,
                    lat_w_disp_chk,
                    is_right_prism=topo["is_right"],
                )
            )
            lat_dim_note = f", {chosen_lat_sym} = {chosen_lat_len}" if show_lat_len else ""
            _add_step(
                ids=[*top_vids, *lat_seg_ids],
                focus=[*top_vids, *lat_seg_ids],
                action="CREATE",
                roles=["CONSTRUCT_HEIGHT", "CONSTRUCT_LATERAL_BOUNDARY"] if topo["is_right"] else ["CONSTRUCT_LATERAL_BOUNDARY"],
                text=f"Dựng các cạnh bên {', '.join(lat_syms)} ({dir_note}{lat_dim_note}).",
                subtitle=(
                    "Trong hình lăng trụ đứng, các cạnh bên bằng nhau và vuông góc hai đáy nên mỗi mặt bên là hình chữ nhật."
                    if topo["is_right"]
                    else "Mỗi cạnh bên nối một đỉnh đáy dưới với đỉnh tương ứng ở đáy trên, các mặt bên đều là hình bình hành."
                ),
                verification_refs=lat_verif_refs or None,
                # No explanation: the lateral edges restate the definition of the given solid.
            )

            top_seg_ids = _ensure_ring(top_idx, "Cạnh đáy trên", ["CONSTRUCT_TRANSLATED_FACE"])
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
            if deferred_out is not None:
                for pl_g in face_plane_givens2:
                    if pl_g not in deferred_out["deferred_face_planes"]:
                        deferred_out["deferred_face_planes"].append(pl_g)
                for ln_g in line_givens2:
                    if ln_g not in deferred_out["edge_line_ref_ids"]:
                        deferred_out["edge_line_ref_ids"].append(ln_g)
                released.update(face_plane_givens2)
                released.update(line_givens2)
            _add_step(
                ids=[*top_seg_ids, top_poly_id, *solid_extra_pts2, "solid_main"],
                focus=[top_poly_id, "solid_main"],
                action="CREATE",
                roles=["CONSTRUCT_TRANSLATED_FACE", "CLOSE_SOLID"],
                text=f"Dựng đáy trên {top_sym} song song và bằng đáy dưới {bot_sym}, hoàn thiện {topo['kind_vi']} {bot_sym}.{top_sym}.",
                subtitle=f"Mỗi đỉnh của {top_sym} là ảnh tịnh tiến của đỉnh đáy {bot_sym} qua các cạnh bên tương ứng.",
                explanation=f"Do hai đáy {top_sym} và {bot_sym} song song và bằng nhau nên mọi cặp cạnh tương ứng trên hai đáy đều song song và bằng nhau.",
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

        r_str = format_exact_length_sq(c_wit.radius_sq, eff_unit) if c_wit else ""
        h_sq = (
            _metric_norm_sq(top_vec - anchor_vec, frame.chart_metric)
            if (anchor_vec is not None and top_vec is not None)
            else (c_wit.height_sq if c_wit and c_wit.height_sq is not None else Fraction(0))
        )
        h_str = format_exact_length_sq(h_sq, eff_unit) if h_sq > 0 else ""

        # `circle3.normal` is a plane covector: the base plane ⊥ axis has covector G·axis, not the axis itself.
        axis_normal = (
            vec3_to_rational_list(
                top_vec - anchor_vec if frame.chart_metric is None else frame.chart_metric.covector(top_vec - anchor_vec)
            )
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

        # Bind given base/top cap planes (e.g. pl_base / pl_top) silently to the curved solid's cap steps
        # so they never emit a separate spurious "Xác định mặt phẳng đáy (α)." step.
        curved_cap_keys_b2 = collect_solid_boundary_plane_keys(
            curved_solids=[c_wit] if c_wit is not None else (),
            chart_metric=frame.chart_metric,
        )
        bot_cap_plane_ids: list[str] = []
        top_cap_plane_ids: list[str] = []
        for pl_g in list(given_objs):
            if pl_g.get("type") != "plane3":
                continue
            pl_gid = str(pl_g["id"])
            if pl_gid in released:
                continue
            pl_pg_b2 = proof_graph.objects.get(pl_gid)
            pl_ex_b2 = pl_pg_b2.exact_value if pl_pg_b2 is not None else frame.planes.get(pl_gid)
            is_cap_b2 = pl_gid.startswith(("pl_base", "pl_top", "mp_day")) or (
                bool(curved_cap_keys_b2)
                and isinstance(pl_ex_b2, E.Plane3)
                and canonical_plane_key(pl_ex_b2) in curved_cap_keys_b2
            )
            if not is_cap_b2:
                continue
            is_top_cap_b2 = bool(
                c_kind == "cylinder"
                and (
                    pl_gid.startswith("pl_top")
                    or (
                        isinstance(pl_ex_b2, E.Plane3)
                        and top_vec is not None
                        and anchor_vec is not None
                        and pl_ex_b2.signed_eval(top_vec) == 0
                        and pl_ex_b2.signed_eval(anchor_vec) != 0
                    )
                )
            )
            pl_g["coincides_with_solid_face"] = True
            pl_g["surface_role"] = "SOLID_FACE" if is_top_cap_b2 else "BASE_REGION"
            dg_cap = list(pl_g.get("display_group") or [])
            if "face_plane_ref" not in dg_cap:
                dg_cap.append("face_plane_ref")
            pl_g["display_group"] = dg_cap
            if is_top_cap_b2:
                top_cap_plane_ids.append(pl_gid)
            else:
                bot_cap_plane_ids.append(pl_gid)
            if pl_gid in explicit_source_plane_ids:
                explicit_source_plane_ids.remove(pl_gid)

        _rad_sym_m = (
            re.search(
                r"[bB]án\s+[kK]ính(?:\s+(?:đáy|đường\s+tròn\s+đáy))?\s*(?:là\s+|bằng\s+)?([rR])\s*=",
                problem_text,
                re.UNICODE,
            )
            or re.search(r"(?:^|[\s,(;])([rR])\s*=", problem_text, re.UNICODE)
        )
        r_var_prefix = f"{_rad_sym_m.group(1)} = " if (_rad_sym_m and r_str) else ""
        r_note = f", bán kính {r_var_prefix}{r_str}" if r_str else ""
        _add_step(
            ids=[x for x in (center_id, base_circle_id, *bot_cap_plane_ids) if x],
            focus=[x for x in (center_id, base_circle_id) if x],
            action="INIT",
            roles=["CONSTRUCT_BASE"],
            text=(
                f"Dựng đường tròn đáy dưới tâm {ctr_sym}{r_note}."
                if c_kind == "cylinder"
                else f"Dựng đường tròn đáy tâm {ctr_sym}{r_note}."
            ),
            subtitle="",
            explanation="",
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
            ids=[*top_step_ids, *top_cap_plane_ids],
            focus=top_step_ids,
            action="CREATE",
            roles=["CONSTRUCT_HEIGHT"] if c_kind == "cone" else ["CONSTRUCT_HEIGHT", "CONSTRUCT_TRANSLATED_FACE"],
            text=(
                f"Dựng trục {ctr_sym}{top_sym} ⊥ đáy{h_note} và đường tròn đáy trên tâm {top_sym}."
                if c_kind == "cylinder"
                else f"Dựng đường cao {top_sym}{ctr_sym} ⊥ đáy{h_note}."
            ),
            subtitle="",
            explanation="",
        )

        # Build the complete curved solid shell BEFORE introducing representative surface points or cutting planes
        axial_extra_ids: list[str] = []
        _add_step(
            ids=["csolid_main"],
            focus=["csolid_main"],
            action="CREATE",
            roles=["CLOSE_SOLID"],
            text=(
                f"Hoàn thiện hình trụ hai đáy tâm {ctr_sym} và {top_sym}."
                if c_kind == "cylinder"
                else (
                    f"Hoàn thiện hình nón đỉnh {top_sym}, tâm đáy {ctr_sym}."
                    if c_kind == "cone"
                    else f"Hoàn thiện {(_SOLID_DISPLAY_NAMES.get(c_kind, 'khối tròn xoay')).lower()} tâm {ctr_sym} và {top_sym}."
                )
            ),
            subtitle="",
        )

        # Partition non-axis given points strictly by provenance:
        # 1) Representative points strictly on base/top circle NOT on any cutting plane -> introduce AFTER solid shell
        # 2) Points lying on a cutting plane `pl_cut`:
        #    - On cone parallel cutting plane intersecting generators: defer until (Q) cuts the cone!
        #    - On cylinder cutting plane parallel to axis: introduce together with that cutting plane after solid shell!
        non_base_planes: dict[str, E.Plane3] = {
            pid: frame.planes[pid]
            for pid in sorted(frame.planes)
            if not pid.startswith(("day_", "mat_", "pl_base")) and isinstance(frame.planes.get(pid), E.Plane3)
        }
        rem_curved_pts = [x for x in given_point_ids if x not in released]
        rem_curved_segs = [o["id"] for o in given_objs if o.get("type") == "segment3" and o["id"] not in released]
        pts_on_cutting: dict[str, list[str]] = {}
        pure_surface_pts: list[str] = []
        for pid in rem_curved_pts:
            pvec = points_coords.get(pid)
            incident_cuts = [pl_id for pl_id, pl_v in sorted(non_base_planes.items()) if pvec is not None and pl_v.signed_eval(pvec) == 0]
            if incident_cuts:
                pts_on_cutting.setdefault(incident_cuts[0], []).append(pid)
            else:
                pure_surface_pts.append(pid)

        # Release pure base/top circle points AFTER csolid_main with explicit circle dependency
        if pure_surface_pts or rem_curved_segs:
            top_plane_val = frame.planes.get("pl_top")
            top_circle_exists = "circle_base_top" in obj_map
            for pid in pure_surface_pts:
                po = obj_map.get(pid)
                pvec = points_coords.get(pid)
                on_top = bool(top_circle_exists and c_kind == "cylinder" and top_vec is not None and anchor_vec is not None and pvec is not None and _metric_dot(pvec - top_vec, top_vec - anchor_vec, frame.chart_metric) == 0)
                dep_c = "circle_base_top" if on_top else base_circle_id
                if po is not None and dep_c in obj_map:
                    po["depends"] = [dep_c]
                    po["visible_prerequisites"] = [dep_c]
                    po["dependency_edges"] = [{"source_id": dep_c, "relation": "construction"}]
            p_syms = ", ".join(_norm_disp(x, names) for x in pure_surface_pts)
            pt_verb = "các điểm đại diện" if len(pure_surface_pts) >= 2 else "điểm đại diện"
            _add_step(
                ids=[*pure_surface_pts, *rem_curved_segs],
                focus=[*pure_surface_pts, *rem_curved_segs],
                action="CREATE",
                roles=["CONSTRUCT_LATERAL_BOUNDARY"],
                text=(
                    f"Trên đường tròn đáy tâm {ctr_sym}, lấy {pt_verb} {p_syms}."
                    if p_syms
                    else f"Xác định đường sinh liên hệ trên {(_SOLID_DISPLAY_NAMES.get(c_kind, 'khối tròn xoay')).lower()}."
                ),
                subtitle=(
                    f"Các điểm thuộc vành tròn đáy có khoảng cách tới {ctr_sym} bằng bán kính đáy."
                    if p_syms
                    else "Đường sinh nằm trên mặt xung quanh giúp xác định thiết diện hoặc góc nghiêng theo giả thiết."
                ),
            )

        # Handle cutting planes with incident points (cone parallel cutting plane or cylinder parallel section)
        axis_dir_v = (top_vec - anchor_vec) if (anchor_vec is not None and top_vec is not None) else None
        curved_sec_planes_in_pg = {
            (n.geometry_context or {}).get("inputs", {}).get("plane") or (n.input_object_ids[1] if len(n.input_object_ids) > 1 else "")
            for n in proof_graph.nodes
            if n.producing_operation_id == "op.curved_solid_plane_section"
        }
        # Find earliest non-GOAL proof node referencing each cutting plane or point
        for pl_id in list(explicit_source_plane_ids):
            pl_val = frame.planes.get(pl_id)
            if not isinstance(pl_val, E.Plane3):
                continue
            # Check if axial plane on cone already handled below
            if c_kind == "cone" and anchor_vec is not None and top_vec is not None and pl_val.signed_eval(anchor_vec) == 0 and pl_val.signed_eval(top_vec) == 0:
                continue

            pl_sym = _norm_disp(pl_id, names)
            inc_pts = [x for x in pts_on_cutting.get(pl_id, ()) if x not in released]
            is_par_base = False
            if axis_dir_v is not None:
                with M.using(frame.chart_metric):
                    is_par_base = M.plane_covector(axis_dir_v).cross(pl_val.normal).is_zero()
            is_par_axis = bool(axis_dir_v is not None and pl_val.normal.dot(axis_dir_v) == 0)

            if c_kind == "cone" and is_par_base and inc_pts and pl_id in curved_sec_planes_in_pg:
                # Verify if each incident point lies on a cone generator apex -> base_pt
                gen_descs: list[dict[str, Any]] = []
                for p_id in inc_pts:
                    pvec = points_coords.get(p_id)
                    gen_label = ""
                    ratio_lbl = ""
                    if pvec is not None and top_vec is not None:
                        for b_id in pure_surface_pts:
                            bvec = points_coords.get(b_id)
                            if bvec is None or bvec == top_vec:
                                continue
                            v_sb = bvec - top_vec
                            v_sp = pvec - top_vec
                            if v_sp.cross(v_sb).is_zero():
                                num = v_sp.dot(v_sb)
                                den = v_sb.dot(v_sb)
                                if den > 0 and 0 < num < den:
                                    r_frac = Fraction(num, den)
                                    gen_label = f"{top_sym}{_norm_disp(b_id, names)}"
                                    ratio_lbl = "trung điểm" if r_frac == Fraction(1, 2) else f"tỉ số {r_frac}"
                                    break
                    gen_descs.append({"id": p_id, "symbol": _norm_disp(p_id, names), "generator_label": gen_label, "ratio_label": ratio_lbl})

                pl_text = f"Dựng mặt phẳng {pl_sym} ∥ đáy hình nón."
                pl_sub = f"{pl_sym} vuông góc trục {top_sym}{ctr_sym}."
                # Check if any non-GOAL node earlier than op.curved_solid_plane_section uses pl_id or inc_pts
                first_sec_pos = next((idx for idx, nd in enumerate(proof_graph.nodes) if nd.producing_operation_id == "op.curved_solid_plane_section"), len(proof_graph.nodes))
                used_earlier = False
                inc_set = set(inc_pts) | {pl_id}
                for nd in proof_graph.nodes[:first_sec_pos]:
                    if nd.node_type in ("CONSTRUCTION", "DERIVED_RELATION") and (set(nd.input_object_ids) & inc_set):
                        used_earlier = True
                        break
                if deferred_out is not None and not used_earlier:
                    for pid_x in inc_pts:
                        po = obj_map.get(pid_x)
                        if po is not None:
                            po["depends"] = ["csolid_main", pl_id]
                            po["visible_prerequisites"] = ["csolid_main", pl_id]
                            po["dependency_edges"] = [
                                {"source_id": "csolid_main", "relation": "construction"},
                                {"source_id": pl_id, "relation": "construction"},
                            ]
                    deferred_out["deferred_plane_steps"][pl_id] = {
                        "created_ids": [pl_id],
                        "focus_ids": [pl_id],
                        "action": "CREATE",
                        "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                        "learner_text": pl_text,
                        "pedagogical_subtitle": pl_sub,
                        "justification_text": "",
                    }
                    deferred_out["deferred_plane_points"][pl_id] = gen_descs
                    released.add(pl_id)
                    released.update(inc_pts)
                    explicit_source_plane_ids.remove(pl_id)
                    continue
                else:
                    _add_step(
                        ids=[pl_id],
                        focus=[pl_id],
                        action="CREATE",
                        roles=["CONSTRUCT_CUTTING_OBJECT"],
                        text=pl_text,
                        subtitle=pl_sub,
                    )
                    explicit_source_plane_ids.remove(pl_id)
                    for pid_x in inc_pts:
                        po = obj_map.get(pid_x)
                        if po is not None:
                            po["depends"] = ["csolid_main", pl_id]
                            po["visible_prerequisites"] = ["csolid_main", pl_id]
                            po["dependency_edges"] = [
                                {"source_id": "csolid_main", "relation": "construction"},
                                {"source_id": pl_id, "relation": "construction"},
                            ]
                    if deferred_out is not None:
                        deferred_out["deferred_plane_points"][pl_id] = gen_descs
                        released.update(inc_pts)
                        continue
            elif is_par_axis and c_kind == "cylinder" and (inc_pts or pl_id in curved_sec_planes_in_pg):
                if inc_pts:
                    # Cylinder parallel-to-axis cutting plane: release plane + bottom/top circle intersection points AFTER csolid_main
                    bot_pts_pl: list[str] = []
                    top_pts_pl: list[str] = []
                    for p_id in inc_pts:
                        po = obj_map.get(p_id)
                        pvec = points_coords.get(p_id)
                        on_top = bool(top_vec is not None and anchor_vec is not None and pvec is not None and _metric_dot(pvec - top_vec, top_vec - anchor_vec, frame.chart_metric) == 0)
                        dep_c = "circle_base_top" if (on_top and "circle_base_top" in obj_map) else base_circle_id
                        if on_top:
                            top_pts_pl.append(p_id)
                        else:
                            bot_pts_pl.append(p_id)
                        if po is not None and dep_c in obj_map:
                            po["depends"] = [dep_c]
                            po["visible_prerequisites"] = [dep_c]
                            po["dependency_edges"] = [{"source_id": dep_c, "relation": "construction"}]
                    loc_parts: list[str] = []
                    if bot_pts_pl:
                        loc_parts.append(f"{', '.join(_norm_disp(x, names) for x in bot_pts_pl)} trên đường tròn đáy tâm {ctr_sym}")
                    if top_pts_pl:
                        loc_parts.append(f"{', '.join(_norm_disp(x, names) for x in top_pts_pl)} trên đường tròn đáy tâm {top_sym}")
                    loc_clause = " và ".join(loc_parts)
                    _add_step(
                        ids=[pl_id, *inc_pts],
                        focus=[pl_id, *inc_pts],
                        action="CREATE",
                        roles=["CONSTRUCT_CUTTING_OBJECT"],
                        text=f"Dựng mặt phẳng cắt {pl_sym} ∥ {ctr_sym}{top_sym}, xác định {loc_clause}.",
                        subtitle="Mặt phẳng song song với trục cắt mặt trụ theo thiết diện hình chữ nhật có hai cạnh là đường sinh.",
                        explanation=f"Vì {pl_sym} ∥ trục {ctr_sym}{top_sym} nên {pl_sym} cắt hai đáy theo hai dây cung bằng nhau và cắt mặt xung quanh theo hai đường sinh song song trục.",
                    )
                else:
                    d_cyl_str = ""
                    if anchor_vec is not None:
                        with M.using(frame.chart_metric):
                            d_sq_cyl = MS.distance_sq_point_plane(anchor_vec, pl_val)
                        if d_sq_cyl > 0:
                            d_cyl_str = format_exact_length_sq(d_sq_cyl, eff_unit)
                    cyl_pl_text, cyl_pl_sub = (
                        (f"Dựng mặt phẳng cắt {pl_sym} ∥ trục {ctr_sym}{top_sym}.",
                         f"{pl_sym} song song với trục {ctr_sym}{top_sym} và cách trục một khoảng {d_cyl_str}.")
                        if d_cyl_str
                        else (f"Dựng mặt phẳng {pl_sym} qua trục {ctr_sym}{top_sym}.",
                              f"Mọi mặt phẳng chứa trục {ctr_sym}{top_sym} cho thiết diện bằng nhau; hình vẽ chọn một mặt phẳng {pl_sym}.")
                    )
                    _add_step(
                        ids=[pl_id],
                        focus=[pl_id],
                        action="CREATE",
                        roles=["CONSTRUCT_CUTTING_OBJECT"],
                        text=cyl_pl_text,
                        subtitle=cyl_pl_sub,
                    )
                explicit_source_plane_ids.remove(pl_id)
                continue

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
                        first_ax_sec = next(
                            (
                                idx
                                for idx, nd in enumerate(proof_graph.nodes)
                                if nd.producing_operation_id == "op.curved_solid_plane_section"
                                and (
                                    pl_id in (nd.input_object_ids or ())
                                    or ((nd.geometry_context or {}).get("inputs") or {}).get("plane") == pl_id
                                )
                            ),
                            len(proof_graph.nodes),
                        )
                        # The exact section already is this triangle; a second face over it would only blend the two colours.
                        has_section = first_ax_sec < len(proof_graph.nodes)
                        if not has_section:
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
                        ax_all_ids = [pl_id, a_id, b_id, *ax_seg_ids, *(() if has_section else (tri_id,))]
                        ax_focus = [pl_id, *(() if has_section else (tri_id,)), *ax_seg_ids]
                        ax_section_meta = {
                            "learner_text": f"{pl_sym} cắt hình nón theo thiết diện qua trục là tam giác cân {tri_not}.",
                            "pedagogical_subtitle": f"{a_sym}{b_sym} là đường kính đáy; {top_sym}{a_sym} = {top_sym}{b_sym} là hai đường sinh.",
                            "justification_text": f"Vì {pl_sym} chứa trục {top_sym}{ctr_sym} nên {pl_sym} cắt đáy theo đường kính {a_sym}{b_sym} và cắt mặt xung quanh theo hai đường sinh {top_sym}{a_sym} = {top_sym}{b_sym}.",
                        }
                        ax_text = f"Chọn mặt phẳng đại diện {pl_sym} qua trục {top_sym}{ctr_sym}, cắt hình nón theo tam giác cân {tri_not}."
                        ax_sub = f"Có vô số mặt phẳng qua trục {top_sym}{ctr_sym}; chọn một mặt phẳng đại diện {pl_sym} để minh họa thiết diện tam giác cân {tri_not}."
                        ax_just = f"Vì có vô số mặt phẳng chứa trục {top_sym}{ctr_sym}, phép dựng chọn một mặt phẳng đại diện {pl_sym}. Mọi mặt phẳng như vậy đều cắt đáy theo đường kính {a_sym}{b_sym} và cắt mặt xung quanh theo hai đường sinh {top_sym}{a_sym} = {top_sym}{b_sym}, tạo tam giác cân tại {top_sym}."
                        ax_used_earlier = False
                        ax_check_ids = {pl_id, a_id, b_id}
                        for nd in proof_graph.nodes[:first_ax_sec]:
                            if nd.node_type in ("CONSTRUCTION", "DERIVED_RELATION") and (set(nd.input_object_ids) & ax_check_ids):
                                ax_used_earlier = True
                                break
                        if deferred_out is not None and pl_id in curved_sec_planes_in_pg and not ax_used_earlier:
                            deferred_out["deferred_plane_steps"][pl_id] = {
                                "created_ids": [pl_id, a_id, b_id, ax_seg_ids[0]],
                                "focus_ids": [pl_id, ax_seg_ids[0]],
                                "action": "CREATE",
                                "formation_roles": ["CONSTRUCT_CUTTING_OBJECT"],
                                "learner_text": f"Dựng mặt phẳng {pl_sym} qua trục {top_sym}{ctr_sym}, cắt đường tròn đáy tại {a_sym} và {b_sym}.",
                                "pedagogical_subtitle": f"Mọi mặt phẳng chứa trục {top_sym}{ctr_sym} cho thiết diện bằng nhau; hình vẽ chọn một mặt phẳng {pl_sym}.",
                                "justification_text": ax_just,
                                "section_ids": [*ax_seg_ids[1:], *(() if has_section else (tri_id,))],
                                "section_meta": ax_section_meta,
                            }
                            released.update(ax_all_ids)
                        else:
                            _add_step(
                                ids=ax_all_ids,
                                focus=ax_focus,
                                action="CREATE",
                                roles=["CONSTRUCT_CUTTING_OBJECT"],
                                text=ax_text,
                                subtitle=ax_sub,
                                explanation=ax_just,
                            )
                        explicit_source_plane_ids.remove(pl_id)
                        axial_extra_ids.append(pl_id)

    elif "sph_main" in obj_map and obj_map["sph_main"].get("origin") == "given":
        sph_pg = proof_graph.objects.get("sph_main")
        sph_wit = sph_pg.exact_value if (sph_pg and isinstance(sph_pg.exact_value, SphereWitness)) else None
        sph_dep_ids = [str(d) for d in (obj_map["sph_main"].get("depends") or ()) if str(d) in obj_map]
        sph_centers: list[str] = []
        if sph_wit is not None:
            for cand_id in (*sph_dep_ids, *given_point_ids):
                if cand_id not in obj_map or obj_map[cand_id].get("type") != "point3":
                    continue
                if cand_id in frame.points and frame.points[cand_id] == sph_wit.center:
                    sph_centers = [cand_id]
                    break
        if not sph_centers:
            sph_centers = [x for x in given_point_ids if x in obj_map][:1]
        c_syms = ", ".join(_norm_disp(x, names) for x in sph_centers) or "O"
        c_ref_id = sph_centers[0] if sph_centers else None
        r_str = format_exact_length_sq(sph_wit.radius_sq, eff_unit) if sph_wit else ""
        r_clause = f", bán kính R = {r_str}" if r_str else ""
        sph_disp_lbl = _norm_disp("sph_main", names)
        sph_s = sph_disp_lbl if re.match(r"^\([A-Za-zΑ-Ωα-ω0-9_′']+\)$", sph_disp_lbl.strip()) else "(S)"
        is_volume_goal = any(
            str((nd.geometry_context or {}).get("goal_kind") or "") == "curved_solid_volume"
            for nd in proof_graph.nodes
            if nd.node_type == "GOAL"
        )
        sph_extra = [
            str(d) for d in (obj_map["sph_main"].get("depends") or ())
            if str(d) != "sph_main" and str(d) in obj_map and str(d) not in released and str(d) not in sph_centers
        ]
        sph_ref_ids: list[str] = []
        ref_pt_id: str | None = None
        ref_pt_sym = ""
        ref_seg_id: str | None = None
        rim_vec: E.Vec3 | None = None
        reused_existing_point = False

        if sph_wit is not None and sph_wit.radius_sq > 0:
            c_xyz = (
                obj_map[c_ref_id]["xyz"]
                if c_ref_id and "xyz" in obj_map[c_ref_id]
                else vec3_to_rational_list(sph_wit.center)
            )
            # Reuse an existing point on the sphere before synthesizing any reference point.
            for pid_cand, pv_cand in sorted(frame.points.items()):
                if pid_cand in sph_centers or pid_cand not in obj_map:
                    continue
                if _metric_norm_sq(pv_cand - sph_wit.center, frame.chart_metric) == sph_wit.radius_sq:
                    ref_pt_id = pid_cand
                    rim_vec = pv_cand
                    ref_pt_sym = _norm_disp(pid_cand, names)
                    reused_existing_point = True
                    break

            # The radius carries the given R from the first step, as in the library samples. The problem names no point
            # on the sphere, so its end stays unnamed; the renderer retires it once a section radius (KM) is drawn.
            if ref_pt_id is None and not (sph_wit.rim_point - sph_wit.center).is_zero():
                ref_pt_id = "sph_main__ref_pt"
                rim_vec = sph_wit.rim_point
                if ref_pt_id not in included_ids:
                    scene_objs.append({
                        "id": ref_pt_id,
                        "label": "Điểm trên mặt cầu",
                        "reference": ref_pt_id,
                        "role": "Điểm trên mặt cầu dùng để vẽ bán kính",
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
                        "source": {
                            "provenance": "PRESENTATION_SPHERE_FOUNDATION",
                            "proof_node_id": None,
                            "producing_operation_id": "sphere_foundation_ref",
                        },
                        "xyz": vec3_to_rational_list(rim_vec),
                    })
                    included_ids.add(ref_pt_id)
                    obj_map[ref_pt_id] = scene_objs[-1]
                sph_ref_ids.append(ref_pt_id)
            elif ref_pt_id is not None and ref_pt_id not in released and ref_pt_id not in sph_centers:
                sph_ref_ids.append(ref_pt_id)

            if ref_pt_id is not None and rim_vec is not None:
                existing_rad = (
                    given_seg_by_pair.get(frozenset((str(c_ref_id), str(ref_pt_id))))
                    if c_ref_id
                    else None
                )
                if existing_rad and existing_rad in obj_map:
                    ref_seg_id = existing_rad
                    if ref_seg_id not in released:
                        sph_ref_ids.append(ref_seg_id)
                else:
                    ref_seg_id = "sph_main__radius"
                    if ref_seg_id not in included_ids:
                        ep_rad = [c_ref_id, ref_pt_id] if c_ref_id else [ref_pt_id]
                        rad_disp = f"{c_syms}{ref_pt_sym}" if (c_ref_id and ref_pt_sym) else "R"
                        rim_xyz = obj_map[ref_pt_id].get("xyz") or vec3_to_rational_list(rim_vec)
                        scene_objs.append({
                            "id": ref_seg_id,
                            "label": f"Bán kính {rad_disp}",
                            **({"notation": rad_disp, "display_label": rad_disp} if ref_pt_sym else {}),
                            "reference": ref_seg_id,
                            "role": "Bán kính mặt cầu theo giả thiết",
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
                            "source": {
                                "provenance": "PRESENTATION_SPHERE_FOUNDATION",
                                "proof_node_id": None,
                                "producing_operation_id": "sphere_foundation_ref",
                            },
                            "point_a": c_xyz,
                            "point_b": rim_xyz,
                            "endpoints": [c_xyz, rim_xyz],
                        })
                        included_ids.add(ref_seg_id)
                        obj_map[ref_seg_id] = scene_objs[-1]
                    sph_ref_ids.append(ref_seg_id)

        rad_name = f"{c_syms}{ref_pt_sym}" if (c_ref_id and ref_pt_sym) else "R"
        foundation_ids = [x for x in (*sph_centers, *sph_ref_ids, *sph_extra) if x in obj_map]
        if reused_existing_point and ref_pt_sym:
            sph_sub = f"Điểm {ref_pt_sym} thuộc {sph_s} xác định đoạn bán kính {rad_name}."
        else:
            sph_sub = None
        _add_step(
            ids=[*foundation_ids, "sph_main"],
            focus=["sph_main", *sph_centers, *sph_ref_ids],
            action="INIT",
            roles=["CONSTRUCT_BASE", "CLOSE_SOLID"],
            text=f"Dựng mặt cầu {sph_s} tâm {c_syms}{r_clause}.",
            subtitle=sph_sub,
        )

    # Reveal any remaining GIVEN objects (explicit source planes like (P)/(Q), non-edge lines, segments)
    for pl_id in explicit_source_plane_ids:
        if pl_id in released:
            continue
        pl_sym = _norm_disp(pl_id, names)
        pl_val_cut = frame.planes.get(pl_id)
        cs_cut_w = next(
            (o.exact_value for o in proof_graph.objects.values() if isinstance(o.exact_value, CurvedSolidWitness)),
            None,
        )
        is_verified_cone_axial = bool(
            cs_cut_w is not None
            and cs_cut_w.kind == "cone"
            and isinstance(pl_val_cut, E.Plane3)
            and cs_cut_w.anchor is not None
            and cs_cut_w.apex_or_top is not None
            and pl_val_cut.signed_eval(cs_cut_w.anchor) == 0
            and pl_val_cut.signed_eval(cs_cut_w.apex_or_top) == 0
        )
        # A plane cutting a sphere is given by its distance to the centre: say that, not a generic phrase.
        pl_cut_sub: str | None = None
        sph_cut = next(
            (o.exact_value for o in proof_graph.objects.values() if isinstance(o.exact_value, SphereWitness)), None
        )
        if isinstance(pl_val_cut, E.Plane3) and sph_cut is not None:
            with M.using(frame.chart_metric):
                d_sq_cut = MS.distance_sq_point_plane(sph_cut.center, pl_val_cut)
            ctr_cut = next(
                (_norm_disp(pid, names) for pid, pv in sorted(frame.points.items()) if pv == sph_cut.center), ""
            )
            if ctr_cut and d_sq_cut > 0:
                pl_cut_sub = f"{pl_sym} cách tâm {ctr_cut} một khoảng {format_exact_length_sq(d_sq_cut, eff_unit)}."
        _add_step(
            ids=[pl_id],
            focus=[pl_id],
            action="CREATE",
            roles=["CONSTRUCT_CUTTING_OBJECT"],
            text=(
                f"Chọn mặt phẳng đại diện {pl_sym} qua trục của hình nón."
                if is_verified_cone_axial
                else f"Dựng mặt phẳng cắt {pl_sym}."
            ),
            subtitle=(
                f"Vì có vô số mặt phẳng qua trục, chọn một mặt phẳng đại diện {pl_sym}."
                if is_verified_cone_axial
                else pl_cut_sub
            ),
        )

    leftover_given = [
        oid for oid in [o["id"] for o in scene_objs if o.get("origin") == "given"]
        if oid not in released and oid not in orphan_point_ids
    ]
    if leftover_given:
        left_planes = [oid for oid in leftover_given if obj_map[oid].get("type") == "plane3"]
        other_left = [oid for oid in leftover_given if oid not in left_planes]
        if other_left:
            act0 = "INIT" if not init_steps else "CREATE"
            pt_ids = [x for x in other_left if obj_map[x].get("type") == "point3"]
            pt_lbls = ", ".join(_norm_disp(x, names) for x in pt_ids[:6])

            # Derive Exact-Kernel provenance for single given interior points (e.g., base center O, edge midpoint M)
            base_poly_obj = next(
                (
                    o for o in scene_objs
                    if o.get("type") == "polygon3"
                    and (o.get("surface_role") == "BASE_REGION" or str(o.get("id") or "").startswith("base_poly_"))
                    and len(o.get("vertex_ids") or ()) >= 3
                ),
                None,
            )
            solid_pts_coords: dict[str, E.Vec3] = {}
            for so in scene_objs:
                if so.get("type") == "point3" and so.get("xyz"):
                    try:
                        solid_pts_coords[so["id"]] = E.Vec3(*(Fraction(str(c)) for c in so["xyz"]))
                    except Exception:
                        pass
            solid_pts_coords.update(frame.points)

            provenance_text: str | None = None
            provenance_sub: str | None = None
            if len(pt_ids) == 1 and pt_ids[0] in solid_pts_coords:
                pid_0 = pt_ids[0]
                p_vec = solid_pts_coords[pid_0]
                p_sym = _norm_disp(pid_0, names)
                two_p = p_vec + p_vec
                base_vids = list(base_poly_obj.get("vertex_ids") or ()) if base_poly_obj else []
                provenance_text, provenance_sub, prov_wit_ids, prov_mid_rec = _materialize_interior_base_foot_witnesses(
                    pid_0, base_vids, solid_pts_coords, names, scene_objs, obj_map, included_ids,
                    frame=frame, proof_graph=proof_graph,
                )
                other_left = [*prov_wit_ids, *other_left]
                if deferred_out is not None and prov_mid_rec is not None:
                    deferred_out["init_midpoint_records"].append((*prov_mid_rec, len(init_steps)))
                if provenance_text is None:
                    for so_e in scene_objs:
                        if so_e.get("type") != "segment3":
                            continue
                        eps_e = list(so_e.get("endpoint_ids") or ())
                        if len(eps_e) != 2 or pid_0 in eps_e:
                            continue
                        va_e = solid_pts_coords.get(str(eps_e[0]))
                        vb_e = solid_pts_coords.get(str(eps_e[1]))
                        if va_e is not None and vb_e is not None and va_e != vb_e and two_p == (va_e + vb_e):
                            sa_e = _norm_disp(str(eps_e[0]), names)
                            sb_e = _norm_disp(str(eps_e[1]), names)
                            provenance_text = f"Xác định trung điểm {p_sym} của cạnh {sa_e}{sb_e}."
                            provenance_sub = None
                            break

            _add_step(
                ids=other_left,
                focus=other_left,
                action=act0,
                roles=["CONSTRUCT_BASE"] if not init_steps else ["CONSTRUCT_LATERAL_BOUNDARY"],
                text=(
                    provenance_text
                    if provenance_text
                    else (
                        f"Xác định các điểm {pt_lbls} theo giả thiết."
                        if pt_lbls
                        else "Xác định các đoạn thẳng bổ sung theo giả thiết."
                    )
                ),
                subtitle=provenance_sub or "",
            )
        csolid_val = next(
            (
                po.exact_value for po in proof_graph.objects.values()
                if po.object_kind == "curved_solid3"
                and po.origin == "GIVEN_OBJECT"
                and getattr(po.exact_value, "kind", None) in ("cone", "cylinder")
            ),
            None,
        )
        curved_cap_keys = collect_solid_boundary_plane_keys(
            curved_solids=[csolid_val] if csolid_val is not None else (),
            chart_metric=frame.chart_metric,
        )
        for pl_id in left_planes:
            pl_sym = _norm_disp(pl_id, names)
            act_p = "INIT" if not init_steps else "CREATE"
            is_poly_face = str(pl_id).startswith(("mat_", "day_"))
            pl_proof_obj = proof_graph.objects.get(pl_id)
            pl_exact = pl_proof_obj.exact_value if pl_proof_obj is not None else None
            is_curved_cap = str(pl_id).startswith(("pl_base", "pl_top", "mp_day")) or (
                bool(curved_cap_keys)
                and isinstance(pl_exact, E.Plane3)
                and canonical_plane_key(pl_exact) in curved_cap_keys
            )
            _add_step(
                ids=[pl_id],
                focus=[pl_id],
                action=act_p,
                roles=(
                    ["CONSTRUCT_BASE"]
                    if is_curved_cap
                    else (["CONSTRUCT_LATERAL_BOUNDARY"] if is_poly_face else ["CONSTRUCT_CUTTING_OBJECT"])
                ),
                text=(
                    f"Xác định mặt phẳng đáy {pl_sym}."
                    if is_curved_cap
                    else (
                        f"Xét mặt phẳng {pl_sym}."
                        if is_poly_face
                        else f"Dựng mặt phẳng cắt {pl_sym}."
                    )
                ),
                subtitle="",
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

    def _find_pt_by_vec(target_v: E.Vec3 | None) -> str | None:
        if target_v is None:
            return None
        tk = _coord_key(target_v)
        for oid, o in sorted(proof_graph.objects.items()):
            if o.object_kind == "point3" and o.exact_value is not None and _coord_key(o.exact_value) == tk:
                return oid
        for pid, pv in sorted(frame.points.items()):
            if _coord_key(pv) == tk:
                return pid
        return None

    if goal_kind.startswith(("circumscribed_sphere_", "inscribed_sphere_", "sphere_plane_", "curved_circumscribed_sphere_", "curved_inscribed_sphere_")):
        # Match actual sphere center coordinate against exact `point3` objects (Workstream G2 #3)
        sph_target = next(
            (
                o for oid, o in sorted(proof_graph.objects.items())
                if o.object_kind == "sphere3" and isinstance(o.exact_value, SphereWitness)
            ),
            None,
        )
        ctr_id: str | None = _find_pt_by_vec(sph_target.exact_value.center) if sph_target is not None else None
        if ctr_id is None:
            ctr_id = next((oid for oid in sorted(proof_graph.objects) if oid in ("I_sph", "ctr", "O") or oid.startswith(("I_", "ctr"))), None)
        ctr_s = disp(ctr_id) if ctr_id else "O"
        raw_pl_ref = cut_pls[0] if cut_pls else ""
        pl_phrase = (f"mặt phẳng {raw_pl_ref}" if (raw_pl_ref and not raw_pl_ref.lower().startswith("mặt phẳng")) else raw_pl_ref) or "mặt phẳng cắt"
        sph_oid = next((oid for oid, o in sorted(proof_graph.objects.items()) if o.object_kind == "sphere3"), "sph_main")
        sph_s = disp(sph_oid) if sph_oid in proof_graph.objects else "(S)"
        if goal_kind.startswith("sphere_plane_"):
            h_circ_id = next(
                (
                    oid for oid, o in sorted(proof_graph.objects.items())
                    if o.object_kind == "point3" and oid != ctr_id and (oid.startswith("H_") or oid.startswith("I_"))
                ),
                None,
            )
            h_circ_s = disp(h_circ_id) if h_circ_id else ""
            circ_ctr_clause = f" tâm {h_circ_s}" if h_circ_s else ""
            return f"Đường tròn giao tuyến {circ_sym}{circ_ctr_clause} trên {pl_phrase} là thiết diện cắt mặt cầu {sph_s} tâm {ctr_s}."
        if goal_kind.startswith("inscribed_sphere_"):
            return f"Mặt cầu nội tiếp {sph_s} có tâm {ctr_s} tiếp xúc bên trong với mọi mặt của khối đa diện."
        if goal_kind.startswith("curved_inscribed_sphere_") and cs_obj is not None and isinstance(cs_obj.exact_value, CurvedSolidWitness):
            ck_in = cs_obj.exact_value.kind
            if ck_in == "cylinder":
                return f"Mặt cầu nội tiếp {sph_s} có tâm {ctr_s} là trung điểm trục, tiếp xúc cả hai mặt đáy và mặt xung quanh của hình trụ."
            return f"Mặt cầu nội tiếp {sph_s} có tâm {ctr_s} trên trục, tiếp xúc mặt đáy và mặt xung quanh của hình nón."
        if goal_kind.startswith("curved_circumscribed_sphere_") and cs_obj is not None and isinstance(cs_obj.exact_value, CurvedSolidWitness):
            ck_w = cs_obj.exact_value
            if ck_w.kind == "cylinder":
                return f"Mặt cầu ngoại tiếp {sph_s} có tâm {ctr_s} là trung điểm trục, đi qua cả hai đường tròn đáy của hình trụ."
            apex_id = _find_pt_by_vec(ck_w.apex_or_top)
            apex_s = disp(apex_id) if apex_id else "S"
            return f"Mặt cầu ngoại tiếp {sph_s} có tâm {ctr_s} trên trục và bán kính {ctr_s}{apex_s} đi qua đỉnh {apex_s} và đường tròn đáy của hình nón."
        rim_pid = None
        if sph_target is not None:
            r_vec = sph_target.exact_value.rim_point
            rim_pid = next((pid for pid, pv in sorted(frame.points.items()) if _coord_key(pv) == _coord_key(r_vec) and pid != ctr_id), None)
            if rim_pid is None and frame.points:
                rim_pid = next((pid for pid in sorted(frame.points) if pid != ctr_id), None)
        rad_s = f"{ctr_s}{disp(rim_pid)}" if rim_pid else (names.get(f"seg_circ_radius_{sph_oid}") or f"{ctr_s}R")
        return f"Mặt cầu ngoại tiếp {sph_s} có tâm {ctr_s}, bán kính R = {rad_s} đi qua mọi đỉnh của khối đa diện."

    if goal_kind in ("curved_solid_volume", "curved_solid_surface_area", "curved_solid_lateral_area") and cs_obj is None:
        sph_target = next(
            (
                o for _oid, o in sorted(proof_graph.objects.items())
                if o.object_kind == "sphere3" and isinstance(o.exact_value, SphereWitness)
            ),
            None,
        )
        if sph_target is not None:
            ctr_id = _find_pt_by_vec(sph_target.exact_value.center)
            ctr_s = disp(ctr_id) if ctr_id else "O"
            sph_s = disp(sph_target.object_id) or "(S)"
            if goal_kind == "curved_solid_volume":
                return f"Mặt cầu {sph_s} tâm {ctr_s} và bán kính mặt cầu đã xác định thể tích khối cầu."
            return f"Mặt cầu {sph_s} tâm {ctr_s} và bán kính mặt cầu đã xác định diện tích mặt cầu."

    if cs_obj is not None and isinstance(cs_obj.exact_value, CurvedSolidWitness):
        ck = cs_obj.exact_value.kind
        kind_vi = _SOLID_DISPLAY_NAMES.get(ck, "khối tròn xoay").lower()
        ctr_match = _find_pt_by_vec(cs_obj.exact_value.anchor)
        top_match = _find_pt_by_vec(cs_obj.exact_value.apex_or_top)
        ctr = disp(ctr_match) if ctr_match else "O"
        top = disp(top_match) if top_match else ("S" if ck == "cone" else "O′")

        if goal_kind == "curved_solid_volume":
            has_axial_cut = False
            if cut_pls:
                for pl_oid_c, pl_v_c in frame.planes.items():
                    if _norm_disp(pl_oid_c, names) == cut_pls[0] and isinstance(pl_v_c, E.Plane3):
                        if pl_v_c.signed_eval(cs_obj.exact_value.anchor) == 0 and pl_v_c.signed_eval(cs_obj.exact_value.apex_or_top) == 0:
                            has_axial_cut = True
                            break
            pl_note = f" và thiết diện qua trục trên {cut_pls[0]}" if (cut_pls and has_axial_cut) else ""
            if ck == "cone":
                return f"Xác định đường tròn đáy tâm {ctr}, đường cao {top}{ctr} của hình nón{pl_note}."
            if ck == "cylinder":
                return f"Xác định hai đáy tâm {ctr}, {top} và chiều cao {ctr}{top} của hình trụ{pl_note}."
        if goal_kind == "curved_solid_lateral_area":
            # Name only drawn objects (axis, base circle): no radius or generatrix segment exists in the scene.
            if ck == "cylinder":
                return f"Xét mặt xung quanh của hình trụ: mọi đường sinh song song và bằng trục {ctr}{top}, bán kính đáy là bán kính đường tròn tâm {ctr}."
            if ck == "cone":
                return f"Xét mặt xung quanh của hình nón: mỗi đường sinh nối đỉnh {top} với một điểm của đường tròn đáy tâm {ctr}."
            return f"Xét mặt xung quanh của {kind_vi} tâm {ctr}, {top}."
        if goal_kind == "curved_solid_surface_area":
            if ck == "cone":
                return f"Xác định mặt xung quanh và mặt đáy của hình nón đỉnh {top}, tâm đáy {ctr}."
            if ck == "cylinder":
                return f"Xác định mặt xung quanh và hai mặt đáy của hình trụ tâm {ctr}, {top}."
            return f"Xác định mặt xung quanh và các mặt đáy của {kind_vi} tâm {ctr}, {top}."
        if goal_kind in ("curved_section_radius", "curved_section_area", "construct_curved_section"):
            pl_ref = f" mặt phẳng {cut_pls[0]}" if cut_pls else ""
            csec_obj = next((o for o in proof_graph.objects.values() if o.object_kind == "curved_section3"), None)
            if csec_obj and getattr(csec_obj.exact_value, "section_type", "") == "CIRCLE_PERP_AXIS":
                return f"Đường tròn thiết diện song song đáy do{pl_ref} cắt {kind_vi} tâm {ctr} là hình cần khảo sát."
            return f"Thiết diện tạo bởi{pl_ref} cắt {kind_vi} tâm {ctr} là hình cần khảo sát."

    if goal_kind == "solid_volume" and solid_obj is not None and isinstance(solid_obj.exact_value, S.Polyhedron):
        pts_c = {oid: o.exact_value for oid, o in proof_graph.objects.items() if o.object_kind == "point3"}
        topo = _analyze_polyhedron_topology(solid_obj.exact_value, frame, pts_c, names)
        if topo and topo["kind"] == "pyramid":
            b_sym = "".join(disp(topo["vertex_ids"][k]) for k in topo["base_indices"])
            a_sym = disp(topo["vertex_ids"][topo["apex_index"]])
            alt_fid = (
                topo["vertex_ids"][topo["perp_foot_index"]]
                if topo.get("perp_foot_index") is not None
                else topo.get("interior_perp_foot_id")
            )
            kind_khoi = topo["kind_vi"][5:] if str(topo["kind_vi"]).lower().startswith("hình ") else topo["kind_vi"]
            if alt_fid:
                alt_sym = f"{a_sym}{disp(str(alt_fid))}"
                return f"Khối {kind_khoi} {a_sym}.{b_sym} có đáy {b_sym} và đường cao {alt_sym} xác định thể tích."
            return f"Khối {kind_khoi} {a_sym}.{b_sym} có đáy {b_sym} và đường cao hạ từ đỉnh {a_sym} xác định thể tích."
        if topo and topo["kind"] == "prism":
            kind_khoi = topo["kind_vi"][5:] if str(topo["kind_vi"]).lower().startswith("hình ") else topo["kind_vi"]
            b_sym = "".join(disp(topo["vertex_ids"][k]) for k in topo["bottom_indices"])
            return f"Khối {kind_khoi} có mặt đáy {b_sym} và chiều cao bằng khoảng cách hai đáy."

    return None


def classify_circle_section_points(
    points_map: dict[str, E.Vec3],
    circle_center: E.Vec3,
    radius_sq: Fraction,
    chart: M.Metric,
) -> dict[str, Any]:
    """Partition cutting-plane points strictly via exact rational distance into center vs boundary vs other."""
    center_ids: list[str] = []
    boundary_ids: list[str] = []
    other_ids: list[str] = []
    roles: dict[str, str] = {}
    for pid, pvec in sorted(points_map.items()):
        dsq = _metric_norm_sq(pvec - circle_center, chart)
        if dsq == 0:
            center_ids.append(pid)
            roles[pid] = "circle_center"
        elif dsq == radius_sq:
            boundary_ids.append(pid)
            roles[pid] = "circle_boundary_point"
        else:
            other_ids.append(pid)
            roles[pid] = "plane_point"
    return {
        "center_ids": center_ids,
        "boundary_ids": boundary_ids,
        "other_ids": other_ids,
        "roles": roles,
    }


def collect_solid_boundary_plane_keys(
    *,
    poly: S.Polyhedron | None = None,
    curved_solids: Any = None,
    chart_metric: M.Metric | None = None,
    scene_objs: list[dict[str, Any]] | None = None,
) -> set[str]:
    """Collect canonical plane keys for all polyhedron faces and curved-solid base/top cap planes."""
    keys: set[str] = set()

    def _add_plane_through_pts(p0: E.Vec3, p1: E.Vec3, p2: E.Vec3) -> None:
        try:
            pl = E.Plane3.through(p0, p1, p2)
            if not pl.normal.is_zero():
                keys.add(canonical_plane_key(pl))
        except Exception:
            pass

    def _add_plane_pn(pt: E.Vec3, norm: E.Vec3) -> None:
        try:
            if not norm.is_zero():
                keys.add(canonical_plane_key(E.Plane3(point=pt, normal=norm)))
        except Exception:
            pass

    metric_ctx = M.using(chart_metric) if chart_metric is not None else None
    if metric_ctx is not None:
        metric_ctx.__enter__()
    try:
        if poly is not None:
            for f_verts in poly.faces:
                if len(f_verts) >= 3:
                    _add_plane_through_pts(
                        poly.vertices[f_verts[0]],
                        poly.vertices[f_verts[1]],
                        poly.vertices[f_verts[2]],
                    )
        if curved_solids is not None:
            c_iter = curved_solids.values() if isinstance(curved_solids, dict) else curved_solids
            for cw in c_iter:
                ckind = getattr(cw, "kind", None) or (cw.get("curved_kind") if isinstance(cw, dict) else None)
                anchor = getattr(cw, "anchor", None)
                apex_or_top = getattr(cw, "apex_or_top", None)
                if ckind in ("cone", "cylinder") and anchor is not None and apex_or_top is not None:
                    axis_v = apex_or_top - anchor
                    if not axis_v.is_zero():
                        axis_cov = M.plane_covector(axis_v)
                        _add_plane_pn(anchor, axis_cov)
                        if ckind == "cylinder":
                            _add_plane_pn(apex_or_top, axis_cov)
        if scene_objs is not None:
            for so in scene_objs:
                if not isinstance(so, dict) or so.get("origin") == "derived":
                    continue
                stype = so.get("type")
                if stype == "solid" and so.get("vertices") and so.get("faces"):
                    try:
                        s_verts = [E.Vec3(*(Fraction(str(c)) for c in v)) for v in so["vertices"]]
                        for f in so["faces"]:
                            if len(f) >= 3:
                                _add_plane_through_pts(s_verts[f[0]], s_verts[f[1]], s_verts[f[2]])
                    except Exception:
                        pass
                elif stype == "curved_solid" and so.get("curved_kind") in ("cone", "cylinder"):
                    anch_raw = so.get("anchor")
                    top_raw = so.get("apex_or_top")
                    if isinstance(anch_raw, (list, tuple)) and isinstance(top_raw, (list, tuple)) and len(anch_raw) == 3 and len(top_raw) == 3:
                        try:
                            av = E.Vec3(*(Fraction(str(c)) for c in anch_raw))
                            tv = E.Vec3(*(Fraction(str(c)) for c in top_raw))
                            axis_v = tv - av
                            if not axis_v.is_zero():
                                axis_cov = M.plane_covector(axis_v)
                                _add_plane_pn(av, axis_cov)
                                if so.get("curved_kind") == "cylinder":
                                    _add_plane_pn(tv, axis_cov)
                        except Exception:
                            pass
                elif stype == "circle3" and (so.get("surface_role") in ("BASE_REGION", "SOLID_FACE") or so.get("id") in ("circle_base_bottom", "circle_base_top")):
                    c_raw = so.get("center")
                    n_raw = so.get("normal")
                    if isinstance(c_raw, (list, tuple)) and isinstance(n_raw, (list, tuple)) and len(c_raw) == 3 and len(n_raw) == 3:
                        try:
                            cv = E.Vec3(*(Fraction(str(c)) for c in c_raw))
                            nv = E.Vec3(*(Fraction(str(c)) for c in n_raw))
                            _add_plane_pn(cv, nv)
                        except Exception:
                            pass
    finally:
        if metric_ctx is not None:
            metric_ctx.__exit__(None, None, None)
    return keys


def detect_perp_face_altitude_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    plane_id: str,
    foot_id: str,
    names: dict[str, str],
    drawn: dict[str, E.Vec3] | None = None,
    later: dict[str, E.Vec3] | None = None,
) -> dict[str, Any] | None:
    """Detect general Gram-verified 3-perpendiculars face-altitude decomposition for `op.project_point_to_plane`.

    Checks whether `foot_id` lies strictly on a target-plane edge `A-B` and another target-plane vertex `C`
    satisfies `BC ⊥ (point_id, A)` and `BC ⊥ (point_id, B)` (equivalently `BC ⊥ aux_plane(point_id, A, B)`).
    Works cleanly across arbitrary vertex renames, edge orders, and non-orthogonal Gram charts.
    `drawn` holds the points of the scene so far, `later` those that a later step draws (the foot of another question):
    a foot at one of them takes its name, and is drawn here when it is not drawn yet.
    """
    poly = frame.polyhedron
    pl_obj = proof_graph.objects.get(plane_id)
    pt_vec = frame.points.get(point_id)
    foot_obj = proof_graph.objects.get(foot_id)
    if poly is None or pl_obj is None or not isinstance(pl_obj.exact_value, E.Plane3) or pt_vec is None or foot_obj is None:
        return None
    if not isinstance(foot_obj.exact_value, E.Vec3):
        return None
    f_vec = foot_obj.exact_value

    coord_to_pid = {_coord_key(v): k for k, v in sorted(frame.points.items())}
    pl_val = pl_obj.exact_value
    pl_vids = [k for k, v in sorted(frame.points.items()) if pl_val.signed_eval(v) == 0]
    if len(pl_vids) < 3:
        return None

    # Gather pairs (A, B) in `pl_vids` such that foot_id lies strictly on line(A, B) and differs from A, B
    for i, a_id in enumerate(pl_vids):
        if a_id == point_id:
            continue
        va = frame.points[a_id]
        for b_id in pl_vids[i + 1 :]:
            if b_id == point_id:
                continue
            vb = frame.points[b_id]
            d_ab = vb - va
            if d_ab.is_zero() or f_vec == va or f_vec == vb:
                continue
            if not (f_vec - va).cross(d_ab).is_zero():
                continue
            # Also check f_vec lies between va and vb on segment AB
            dot_span = (f_vec - va).dot(d_ab)
            if not (0 <= dot_span <= d_ab.dot(d_ab)):
                continue
            # Ensure point_id, a_id, b_id are non-collinear (forming a well-defined auxiliary plane)
            if (va - pt_vec).cross(vb - pt_vec).is_zero():
                continue

            # Look for a third vertex C in pl_vids forming an orthogonal edge C-B or C-A to plane(point_id, A, B)
            v_pa = va - pt_vec
            v_pb = vb - pt_vec
            v_pf = f_vec - pt_vec
            for c_id in pl_vids:
                if c_id in (point_id, a_id, b_id):
                    continue
                vc = frame.points[c_id]
                for anchor_in_ab, other_in_ab in ((b_id, a_id), (a_id, b_id)):
                    v_anc = frame.points[anchor_in_ab]
                    v_oth = frame.points[other_in_ab]
                    e_perp_vec = vc - v_anc
                    if e_perp_vec.is_zero():
                        continue
                    # Orthogonal to both `pt_vec -> v_anc` and `pt_vec -> v_oth` => orthogonal to plane(point_id, a_id, b_id)
                    if (
                        _metric_dot(e_perp_vec, v_anc - pt_vec, frame.chart_metric) == 0
                        and _metric_dot(e_perp_vec, v_oth - pt_vec, frame.chart_metric) == 0
                        and _metric_dot(e_perp_vec, d_ab, frame.chart_metric) == 0
                        and _metric_dot(v_pf, d_ab, frame.chart_metric) == 0
                    ):
                        # Order auxiliary plane vertices starting from non-base apex/height vertex if possible
                        aux_vids = [anchor_in_ab, other_in_ab, point_id]
                        # Check which base vertex is foot of vertical height (`point_id`, `other_in_ab`, `anchor_in_ab`)
                        p_s = _norm_disp(point_id, names)
                        anc_s = _norm_disp(anchor_in_ab, names)
                        oth_s = _norm_disp(other_in_ab, names)
                        c_s = _norm_disp(c_id, names)
                        f_s = _norm_disp(foot_id, names)
                        pl_s = _norm_disp(plane_id, names)
                        # Prefer putting apex first if it's higher z than both
                        z_p, z_o, z_a = pt_vec.z, v_oth.z, v_anc.z
                        if z_o >= z_p and z_o >= z_a:
                            aux_lbl = f"({oth_s}{p_s}{anc_s})"
                            perp_pair1 = f"{p_s}{anc_s}"
                            perp_pair2 = f"{oth_s}{p_s}"
                            aux_ordered_ids = [other_in_ab, point_id, anchor_in_ab]
                            aux_ordered_pts = [v_oth, pt_vec, v_anc]
                        elif z_a >= z_p and z_a >= z_o:
                            aux_lbl = f"({anc_s}{p_s}{oth_s})"
                            perp_pair1 = f"{p_s}{oth_s}"
                            perp_pair2 = f"{anc_s}{p_s}"
                            aux_ordered_ids = [anchor_in_ab, point_id, other_in_ab]
                            aux_ordered_pts = [v_anc, pt_vec, v_oth]
                        else:
                            aux_lbl = f"({p_s}{anc_s}{oth_s})"
                            perp_pair1 = f"{p_s}{anc_s}"
                            perp_pair2 = f"{p_s}{oth_s}"
                            aux_ordered_ids = [point_id, anchor_in_ab, other_in_ab]
                            aux_ordered_pts = [pt_vec, v_anc, v_oth]
                        # Check which of p_s->anc_s or p_s->oth_s matches base edge & vertical height nicely
                        edge_ab_s = f"{oth_s}{anc_s}" if z_o >= z_a else f"{anc_s}{oth_s}"
                        orth_edge_s = f"{anc_s}{c_s}"
                        aux_plane_spec: dict[str, Any] | None = None
                        try:
                            aux_pl_a = E.Plane3.through(aux_ordered_pts[0], aux_ordered_pts[1], aux_ordered_pts[2])
                            if not aux_pl_a.normal.is_zero():
                                aux_plane_spec = {
                                    "id": f"plane_aux_{'_'.join(aux_ordered_ids)}",
                                    "label": aux_lbl,
                                    "vertex_ids": list(aux_ordered_ids),
                                    "vertices_xyz": [vec3_to_rational_list(v) for v in aux_ordered_pts],
                                    "point": vec3_to_rational_list(aux_pl_a.point),
                                    "normal": vec3_to_rational_list(aux_pl_a.normal),
                                }
                        except E.GeometryError:
                            aux_plane_spec = None
                        # Find existing polyhedron face plane object if present in proof_graph
                        target_aux_ids = [
                            oid for oid, o in sorted(proof_graph.objects.items())
                            if o.object_kind == "plane3" and isinstance(o.exact_value, E.Plane3)
                            and o.exact_value.signed_eval(pt_vec) == 0
                            and o.exact_value.signed_eval(va) == 0
                            and o.exact_value.signed_eval(vb) == 0
                        ]
                        # An existing face is not an auxiliary plane: name it as drawn and just consider it.
                        face_lbl = next(
                            (str(names[x]) for x in target_aux_ids if str(names.get(x) or "").startswith("(")), None
                        )
                        if face_lbl is None and aux_plane_spec is not None:
                            for fc in getattr(poly, "faces", ()) or ():
                                fv = [poly.vertices[k] for k in fc]
                                if len(fv) < 3 or any(aux_pl_a.signed_eval(v) != 0 for v in fv):
                                    continue
                                f_ids = [next((pid for pid, pv in frame.points.items() if pv == v), None) for v in fv]
                                if all(f_ids):
                                    face_lbl = "(" + "".join(_norm_disp(str(x), names) for x in f_ids) + ")"
                                    # Keep bounded solid-face carrier spec so renderer tints the existing solid face
                                    # (SOLID_FACE / solid_face_plane) without emitting a detached AUXILIARY_PLANE sheet.
                                    aux_plane_spec["is_solid_face"] = True
                                    aux_plane_spec["label"] = face_lbl
                                    aux_plane_spec["vertex_ids"] = [str(x) for x in f_ids]
                                    aux_plane_spec["vertices_xyz"] = [vec3_to_rational_list(v) for v in fv]
                                break
                        step1_text = f"Xác định mặt phẳng phụ {aux_lbl}."
                        step1_sub = f"Mặt phẳng phụ {aux_lbl}: {orth_edge_s} ⊥ {aux_lbl} tại {anc_s}."
                        if face_lbl:
                            aux_lbl = face_lbl
                            step1_text = f"Xét mặt {aux_lbl}."
                            step1_sub = f"{orth_edge_s} ⊥ {aux_lbl} tại {anc_s}."
                        return {
                            "aux_plane_label": aux_lbl,
                            "aux_plane_ids": target_aux_ids,
                            "aux_plane_spec": aux_plane_spec,
                            "orth_edge_sym": orth_edge_s,
                            "leg1_sym": perp_pair1,
                            "leg2_sym": perp_pair2,
                            "hyp_edge_sym": edge_ab_s,
                            "foot_sym": f_s,
                            "point_sym": p_s,
                            "target_plane_sym": pl_s,
                            "highlight_vertex_ids": [point_id, anchor_in_ab, other_in_ab, c_id],
                            "step1_text": step1_text,
                            "step1_sub": step1_sub,
                            "step1_just": f"Vì {orth_edge_s} ⊥ {perp_pair1} và {orth_edge_s} ⊥ {perp_pair2} (cùng nằm trong {aux_lbl}), suy ra {orth_edge_s} ⊥ {aux_lbl}.",
                            "step2_text": f"Trong {aux_lbl}, kẻ {p_s}{f_s} ⊥ {edge_ab_s} tại {f_s}.",
                            "step2_sub": f"{p_s}{f_s} ⊥ {pl_s} tại {f_s}.",
                            "step2_just": f"Vì {orth_edge_s} ⊥ {aux_lbl} và {p_s}{f_s} ⊂ {aux_lbl} nên {p_s}{f_s} ⊥ {orth_edge_s}. Kết hợp {p_s}{f_s} ⊥ {edge_ab_s} (cắt {orth_edge_s} trong {pl_s}), suy ra {p_s}{f_s} ⊥ {pl_s}.",
                        }

    # Case B: `foot_id` lies strictly inside plane(s_id, b_id, c_id) on segment s_id -> base_foot (3-perp with interior base foot on BC)
    # When several edges would do, the foot is taken in the level face through the point, where the lengths are given.
    m = frame.chart_metric
    for s_id in sorted(pl_vids, key=lambda k: frame.points[k].z == pt_vec.z):
        if s_id == point_id:
            continue
        s_vec = frame.points[s_id]
        v_ps = s_vec - pt_vec
        if v_ps.is_zero():
            continue
        for idx_b, b_id in enumerate(pl_vids):
            if b_id in (point_id, s_id):
                continue
            b_vec = frame.points[b_id]
            if _metric_dot(v_ps, b_vec - pt_vec, m) != 0:
                continue
            for c_id in pl_vids[idx_b + 1 :]:
                if c_id in (point_id, s_id):
                    continue
                c_vec = frame.points[c_id]
                if _metric_dot(v_ps, c_vec - pt_vec, m) != 0:
                    continue
                d_bc = c_vec - b_vec
                den_bc = _metric_dot(d_bc, d_bc, m)
                if den_bc <= 0:
                    continue
                t = Fraction(_metric_dot(pt_vec - b_vec, d_bc, m), den_bc)
                if not (0 < t < 1):
                    continue
                i_vec = b_vec + d_bc.scale(t)
                if i_vec == b_vec or i_vec == c_vec:
                    continue
                d_si = i_vec - s_vec
                den_si = _metric_dot(d_si, d_si, m)
                if den_si <= 0 or f_vec == s_vec or f_vec == i_vec or not (f_vec - s_vec).cross(d_si).is_zero():
                    continue
                u_si = _metric_dot(f_vec - s_vec, d_si, m)
                if not (0 < u_si < den_si):
                    continue
                if not (
                    _metric_dot(d_bc, v_ps, m) == 0
                    and _metric_dot(d_bc, i_vec - pt_vec, m) == 0
                    and _metric_dot(f_vec - pt_vec, d_si, m) == 0
                ):
                    continue
                # A point already at the foot (e.g. a given midpoint) is reused, never duplicated under a new name.
                reuse_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == i_vec), None) or next(
                    (oid for oid, ob in sorted(proof_graph.objects.items())
                     if ob.object_kind == "point3" and isinstance(ob.exact_value, E.Vec3) and ob.exact_value == i_vec),
                    None,
                ) or next((oid for oid, vec in (drawn or {}).items() if vec == i_vec), None)
                later_id = None if reuse_id else next((oid for oid, vec in (later or {}).items() if vec == i_vec), None)
                used_syms = set(names.values()) | set(frame.points.keys()) | set(proof_graph.objects.keys())
                cand_syms = [ch for ch in "MNIJKPQR" if ch not in used_syms]
                i_sym = _norm_disp(reuse_id or later_id, names) if reuse_id or later_id else (cand_syms[0] if cand_syms else "M₁")
                p_s = _norm_disp(point_id, names)
                s_s = _norm_disp(s_id, names)
                b_s = _norm_disp(b_id, names)
                c_s = _norm_disp(c_id, names)
                f_s = _norm_disp(foot_id, names)
                pl_s = _norm_disp(plane_id, names)
                is_mid = i_vec + i_vec == b_vec + c_vec
                aux_lbl = f"({s_s}{p_s}{i_sym})"
                mid_clause = " là trung điểm" if is_mid else ""
                foot_aux_id = reuse_id or later_id or f"aux_base_foot_{i_sym}"
                aux_plane_spec_b: dict[str, Any] | None = None
                try:
                    aux_pl_b = E.Plane3.through(s_vec, pt_vec, i_vec)
                    if not aux_pl_b.normal.is_zero():
                        aux_plane_spec_b = {
                            "id": f"plane_aux_{s_id}_{point_id}_{i_sym}",
                            "label": aux_lbl,
                            "vertex_ids": [s_id, point_id, foot_aux_id],
                            "vertices_xyz": [
                                vec3_to_rational_list(s_vec),
                                vec3_to_rational_list(pt_vec),
                                vec3_to_rational_list(i_vec),
                            ],
                            "point": vec3_to_rational_list(aux_pl_b.point),
                            "normal": vec3_to_rational_list(aux_pl_b.normal),
                        }
                except E.GeometryError:
                    aux_plane_spec_b = None
                containing_face_lbl = f"({p_s}{b_s}{c_s})"
                is_base_face = False
                try:
                    containing_pl = E.Plane3.through(pt_vec, b_vec, c_vec)
                    containing_key = canonical_plane_key(containing_pl)
                    topo_b = _analyze_polyhedron_topology(poly, frame, frame.points, names)
                    if topo_b is not None:
                        base_idx_b = topo_b.get("base_indices") if topo_b["kind"] == "pyramid" else topo_b.get("bottom_indices")
                        if base_idx_b and len(base_idx_b) >= 3:
                            b_pl = E.Plane3.through(
                                poly.vertices[base_idx_b[0]],
                                poly.vertices[base_idx_b[1]],
                                poly.vertices[base_idx_b[2]],
                            )
                            # a face we chose as base of a tetrahedron is no "đáy" to the reader: call it by its name
                            if canonical_plane_key(b_pl) == containing_key and not topo_b.get("base_is_chosen"):
                                is_base_face = True
                    if not is_base_face:
                        matched_face_lbl = None
                        for f_vidx in poly.faces:
                            if len(f_vidx) < 3:
                                continue
                            try:
                                f_pl = E.Plane3.through(poly.vertices[f_vidx[0]], poly.vertices[f_vidx[1]], poly.vertices[f_vidx[2]])
                                if canonical_plane_key(f_pl) == containing_key:
                                    f_vids = [coord_to_pid.get(_coord_key(poly.vertices[vi])) for vi in f_vidx]
                                    f_vids = [vid for vid in f_vids if vid]
                                    if len(f_vids) >= 3:
                                        if topo_b and topo_b["kind"] == "pyramid":
                                            apex_vid_b = topo_b["vertex_ids"][topo_b["apex_index"]]
                                            if apex_vid_b in f_vids:
                                                k_a = f_vids.index(apex_vid_b)
                                                f_vids = f_vids[k_a:] + f_vids[:k_a]
                                        matched_face_lbl = f"({''.join(_norm_disp(v, names) for v in f_vids)})"
                                        break
                            except E.GeometryError:
                                pass
                        if matched_face_lbl:
                            containing_face_lbl = matched_face_lbl
                        else:
                            tri_pts = [(c_id, c_vec), (point_id, pt_vec), (b_id, b_vec)]
                            tri_pts.sort(key=lambda item: (-item[1].z, _norm_disp(item[0], names)))
                            containing_face_lbl = f"({''.join(_norm_disp(pid_x, names) for pid_x, _ in tri_pts)})"
                except E.GeometryError:
                    is_base_face = False
                step1_title = (
                    f"Nối {p_s}{i_sym} và {s_s}{i_sym} ({i_sym} là trung điểm của {b_s}{c_s})."
                    if is_mid and reuse_id and (drawn is None or reuse_id in drawn)
                    else f"Lấy {i_sym} là trung điểm của {b_s}{c_s}, nối {p_s}{i_sym} và {s_s}{i_sym}."
                    if is_mid
                    else (
                        f"Trong đáy, kẻ {p_s}{i_sym} ⊥ {b_s}{c_s} tại {i_sym}, nối {s_s}{i_sym}."
                        if is_base_face
                        else f"Trong mặt phẳng {containing_face_lbl}, kẻ {p_s}{i_sym} ⊥ {b_s}{c_s} tại {i_sym}, nối {s_s}{i_sym}."
                    )
                )
                plane_phrase = "đáy" if is_base_face else containing_face_lbl
                mid_reason_b = ""
                if is_mid:
                    d_pb_nsq = _metric_norm_sq(b_vec - pt_vec, m)
                    d_pc_nsq = _metric_norm_sq(c_vec - pt_vec, m)
                    if d_pb_nsq > 0 and d_pb_nsq == d_pc_nsq:
                        d_bc_nsq = _metric_norm_sq(c_vec - b_vec, m)
                        tri_kind_b = "đều" if d_bc_nsq == d_pb_nsq else f"cân tại {p_s}"
                        mid_reason_b = f"Vì tam giác {p_s}{b_s}{c_s} {tri_kind_b} và {i_sym} là trung điểm {b_s}{c_s} nên đường trung tuyến {p_s}{i_sym} ⊥ {b_s}{c_s}. "
                return {
                    "aux_plane_label": aux_lbl,
                    "aux_plane_ids": [],
                    "aux_plane_spec": aux_plane_spec_b,
                    "orth_edge_sym": f"{b_s}{c_s}",
                    "leg1_sym": f"{p_s}{i_sym}",
                    "leg2_sym": f"{s_s}{p_s}",
                    "hyp_edge_sym": f"{s_s}{i_sym}",
                    "foot_sym": f_s,
                    "point_sym": p_s,
                    "target_plane_sym": pl_s,
                    "highlight_vertex_ids": [point_id, s_id, b_id, c_id],
                    "interior_base_foot": {
                        "foot_id": foot_aux_id,
                        "symbol": i_sym,
                        "xyz": vec3_to_rational_list(i_vec),
                        "point_id": point_id,
                        "apex_id": s_id,
                        "edge_b": b_id,
                        "edge_c": c_id,
                        "is_midpoint": is_mid,
                    },
                    "step1_text": step1_title,
                    "step1_sub": f"Mặt phẳng phụ {aux_lbl}: {b_s}{c_s} ⊥ {aux_lbl} tại {i_sym}.",
                    "step1_just": (
                        f"{mid_reason_b}"
                        + ("" if mid_reason_b else f"Trong {plane_phrase}, dựng {p_s}{i_sym} ⊥ {b_s}{c_s} tại {i_sym} ({i_sym}{mid_clause} thuộc {b_s}{c_s}). ")
                        + f"Vì {s_s}{p_s} vuông góc với {plane_phrase} nên {b_s}{c_s} ⊥ {s_s}{p_s}. Do {b_s}{c_s} vuông góc với {p_s}{i_sym} và {s_s}{p_s} cắt nhau trong {aux_lbl}, suy ra {b_s}{c_s} ⊥ {aux_lbl}."
                    ),
                    "step2_text": f"Trong {aux_lbl}, kẻ {p_s}{f_s} ⊥ {s_s}{i_sym} tại {f_s}.",
                    "step2_sub": f"{p_s}{f_s} ⊥ {pl_s} tại {f_s}.",
                    "step2_just": f"Trong {aux_lbl}, dựng {p_s}{f_s} ⊥ {s_s}{i_sym} tại {f_s}. Vì {b_s}{c_s} ⊥ {aux_lbl} và {p_s}{f_s} ⊂ {aux_lbl} nên {p_s}{f_s} ⊥ {b_s}{c_s}. Kết hợp {p_s}{f_s} ⊥ {s_s}{i_sym} trong {pl_s}, suy ra {p_s}{f_s} ⊥ {pl_s}.",
                }
    return None


def _foot_beside_the_altitude(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    plane_id: str,
    foot_id: str,
    names: dict[str, str],
    drawn: dict[str, E.Vec3],
    edges: set[tuple[int, int]],
    verts: list[str | None],
) -> dict[str, Any] | None:
    """The foot of P on the plane an altitude SF already stands on: SP meets that plane at X, and PH ∥ SF meets FX at H."""
    at = {**{k: o.exact_value for k, o in proof_graph.objects.items() if o.object_kind == "point3"}, **drawn, **frame.points}
    p_vec, plane, poly = at[point_id], proof_graph.objects[plane_id].exact_value, frame.polyhedron
    known = {k: v for k, v in at.items() if k != foot_id and (k in frame.points or k in drawn)}
    options = []
    for s_id, s_vec in sorted(frame.points.items()):
        side_s, side_p = plane.signed_eval(s_vec), plane.signed_eval(p_vec)
        if side_s == 0 or not 0 < Fraction(side_p, side_s) < 1:
            continue
        x_vec = s_vec + (p_vec - s_vec).scale(1 / (1 - Fraction(side_p, side_s)))
        for f_id, f_vec in sorted(frame.points.items()):
            if plane.signed_eval(f_vec) != 0 or not _is_normal_to(s_vec - f_vec, plane, frame.chart_metric) or x_vec == f_vec:
                continue
            x_id = next((k for k, v in sorted(known.items()) if v == x_vec), None)
            side = next(
                (e for e in sorted(edges) if (x_vec - poly.vertices[e[0]]).cross(poly.vertices[e[1]] - x_vec).is_zero()
                 and plane.signed_eval(poly.vertices[e[0]]) == 0 == plane.signed_eval(poly.vertices[e[1]])), None)
            if x_id is not None or side is not None:
                options.append((x_id is None, s_id, f_id, x_id or "", x_vec, side))
    if not options:
        return None
    x_new, s_id, f_id, x_id, x_vec, side = min(options, key=lambda o: o[:4])
    x_s = _norm_disp(x_id, names) if x_id else next(iter(_unused_letters(names, frame, proof_graph, "NEFIJMPQ")))
    x_id = x_id or f"foot_line_{x_s}"
    b_id, c_id = (str(verts[side[0]]), str(verts[side[1]])) if side else (f_id, x_id)
    p_s, h_s, s_s, f_s, b_s, c_s, pl_s = (_norm_disp(i, names) for i in (point_id, foot_id, s_id, f_id, b_id, c_id, plane_id))
    height, trace, aux = f"{s_s}{f_s}", f"{f_s}{x_s}", f"({s_s}{f_s}{x_s})"
    aux_pl = E.Plane3.through(frame.points[s_id], frame.points[f_id], x_vec)
    corners = (frame.points[s_id], frame.points[f_id], x_vec)
    return {
        "aux_plane_label": aux,
        "aux_plane_ids": [],
        "aux_plane_spec": {
            "id": f"plane_aux_{s_id}_{f_id}_{x_s}",
            "label": aux,
            "vertex_ids": [s_id, f_id, x_id],
            "vertices_xyz": [vec3_to_rational_list(v) for v in corners],
            "point": vec3_to_rational_list(aux_pl.point),
            "normal": vec3_to_rational_list(aux_pl.normal),
        },
        "leg1_sym": trace,
        "hyp_edge_sym": f"{s_s}{x_s}",
        "highlight_vertex_ids": [point_id, s_id, f_id],
        "interior_base_foot": {
            "foot_id": x_id,
            "symbol": x_s,
            "xyz": vec3_to_rational_list(x_vec),
            "point_id": f_id,
            "apex_id": s_id,
            "edge_b": b_id,
            "edge_c": c_id,
            "is_midpoint": False,
        },
        "far_point": None,
        "step1_text": f"Kéo dài {s_s}{p_s} cắt {b_s}{c_s} tại {x_s}, nối {trace}." if x_new else f"Nối {trace}; xét mặt phẳng {aux} chứa {height} và {p_s}.",
        "step1_text_leg2_drawn": f"Nối {trace}; xét mặt phẳng {aux} chứa {height} và {p_s}.",
        "step1_sub": f"{height} ⊥ {pl_s} nên đường thẳng qua {p_s} song song với {height} cũng vuông góc với {pl_s}.",
        "step1_just": f"{p_s} thuộc {s_s}{x_s} và {height} ⊥ {pl_s} nên trong mặt phẳng {aux}, đường thẳng qua {p_s} song song với {height} cắt {trace} tại hình chiếu của {p_s}.",
        "step2_text": f"Trong {aux}, kẻ {p_s}{h_s} ∥ {height}, {h_s} thuộc {trace}.",
        "step2_sub": f"{height} ⊥ {pl_s} và {p_s}{h_s} ∥ {height} nên {p_s}{h_s} ⊥ {pl_s} tại {h_s}.",
        "step2_just": f"Vì hai đường thẳng song song {p_s}{h_s}, {height} cùng vuông góc với một mặt phẳng và {height} ⊥ {pl_s} nên {p_s}{h_s} ⊥ {pl_s}.",
    }


def locate_perpendicular_foot(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    plane_id: str,
    foot_id: str,
    names: dict[str, str],
    drawn: dict[str, E.Vec3] | None = None,
    later: dict[str, E.Vec3] | None = None,
) -> dict[str, Any] | None:
    """Textbook construction of the foot H of P on a plane when no face or altitude gives it (three perpendiculars).

    Take an edge line BC of the plane, drop PE ⊥ BC, and in the plane draw EF ⊥ BC: then BC ⊥ (PEF), so the altitude PH of
    triangle PEF is perpendicular to the plane. Same shape as `detect_perp_face_altitude_witness` (`interior_base_foot`),
    plus `far_point` when F is a new point. Prefers points that exist, then midpoints, then edges of the solid.
    `drawn` holds the points of the scene, so a point the narrative already drew is reused; `later` the points that a
    later step draws (the foot of another question), so that step finds its point instead of a second one beside it.
    """
    poly, pl_obj, foot_obj = frame.polyhedron, proof_graph.objects.get(plane_id), proof_graph.objects.get(foot_id)
    p_vec = frame.points.get(point_id) or getattr(proof_graph.objects.get(point_id), "exact_value", None)
    if poly is None or p_vec is None or pl_obj is None or not isinstance(pl_obj.exact_value, E.Plane3):
        return None
    if foot_obj is None or not isinstance(foot_obj.exact_value, E.Vec3):
        return None
    m, h_vec, plane = frame.chart_metric, foot_obj.exact_value, pl_obj.exact_value
    id_at = {_coord_key(v): k for k, v in sorted(frame.points.items(), reverse=True)}
    verts = [id_at.get(_coord_key(v)) for v in poly.vertices]
    if None in verts:
        return None
    edges = {tuple(sorted((f[i], f[(i + 1) % len(f)]))) for f in poly.faces for i in range(len(f))}
    beside_height = _foot_beside_the_altitude(frame, proof_graph, point_id, plane_id, foot_id, names, drawn or {}, edges, verts)
    if beside_height is not None:
        return beside_height
    in_plane = [k for k, v in enumerate(poly.vertices) if plane.signed_eval(v) == 0 and verts[k] != point_id]
    k_p = verts.index(point_id) if point_id in verts else -1

    best: tuple[tuple[Any, ...], tuple[Any, ...]] | None = None
    for i_b, kb in enumerate(in_plane):
        for kc in in_plane[i_b + 1 :]:
            b_vec, c_vec = poly.vertices[kb], poly.vertices[kc]
            d = c_vec - b_vec
            t = Fraction(_metric_dot(p_vec - b_vec, d, m), _metric_dot(d, d, m))
            # An edge that already meets BC at a right angle (SA ⊥ AC at A) is the leg PE itself.
            if not 0 < t < 1 and not (t in (0, 1) and tuple(sorted((k_p, kc if t else kb))) in edges):
                continue
            e_vec = b_vec + d.scale(t)
            g = h_vec - e_vec
            if g.is_zero():
                continue
            far: list[tuple[int, Fraction, E.Vec3, tuple[int, int] | None]] = [(3, Fraction(3, 2), e_vec + g.scale(Fraction(3, 2)), None)]
            gg = _metric_dot(g, g, m)
            for k in in_plane:
                w = poly.vertices[k] - e_vec
                if not w.is_zero() and w.cross(g).is_zero():
                    far.append((0, Fraction(_metric_dot(w, g, m), gg), poly.vertices[k], None))
            for u, v in edges:
                a_uv, d_uv = poly.vertices[u], poly.vertices[v] - poly.vertices[u]
                nrm = g.cross(d_uv)
                if nrm.is_zero() or (a_uv - e_vec).dot(nrm) != 0:
                    continue
                r = Fraction((g.cross(e_vec - a_uv)).dot(nrm), nrm.dot(nrm))
                x = a_uv + d_uv.scale(r)
                if 0 < r < 1 and (x - e_vec).cross(g).is_zero() and x != e_vec:
                    far.append((1, Fraction(_metric_dot(x - e_vec, g, m), gg), x, (u, v)))
            for rank, s, f_vec, on_edge in far:
                if s <= 1:  # the foot must lie on the drawn segment EF
                    continue
                e_known, f_known = _coord_key(e_vec) in id_at, rank and _coord_key(f_vec) in id_at
                key = (
                    0 if f_known else rank, 0 if e_known else 1, 0 if t == Fraction(1, 2) else 1,
                    0 if tuple(sorted((kb, kc))) in edges else 1, kb, kc, on_edge or (), s,
                )
                if best is None or key < best[0]:
                    best = (key, (kb, kc, t, e_vec, f_vec, rank, on_edge))
    if best is None:
        return None
    kb, kc, t, e_vec, f_vec, rank, on_edge = best[1]

    def existing(v: E.Vec3) -> str | None:
        return id_at.get(_coord_key(v)) or next(
            (oid for oid, ob in sorted(proof_graph.objects.items()) if ob.object_kind == "point3" and ob.exact_value == v), None
        ) or next((oid for oid, vec in (drawn or {}).items() if vec == v), None)

    def sym_of(pid: str) -> str:
        return _norm_disp(pid, names)

    free = iter(_unused_letters(names, frame, proof_graph, "EFIJMNPQ"))
    e_id, f_id = existing(e_vec), existing(f_vec)
    e_new, f_new = e_id is None or (drawn is not None and e_id not in drawn), f_id is None
    e_id, f_id = (pid or next((oid for oid, vec in (later or {}).items() if vec == v), None) for pid, v in ((e_id, e_vec), (f_id, f_vec)))
    e_s = sym_of(e_id) if e_id else next(free)
    f_s = sym_of(f_id) if f_id else next(free)
    e_id, f_id = e_id or f"foot_line_{e_s}", f_id or f"foot_line_{f_s}"
    b_id, c_id = str(verts[kb]), str(verts[kc])
    p_s, h_s, pl_s, b_s, c_s = sym_of(point_id), sym_of(foot_id), sym_of(plane_id), sym_of(b_id), sym_of(c_id)
    bc, pe, ef = f"{b_s}{c_s}", f"{p_s}{e_s}", f"{e_s}{f_s}"
    aux = f"({p_s}{ef})"
    is_mid = t == Fraction(1, 2)
    where = f" ({f_s} ∈ {sym_of(str(verts[on_edge[0]]))}{sym_of(str(verts[on_edge[1]]))})" if on_edge else ""
    if is_mid:
        first = f"Lấy {e_s} là trung điểm của {bc}, nối {pe}" if e_new else f"Nối {pe} ({e_s} là trung điểm của {bc})"
        why_e = f"{p_s}{b_s} = {p_s}{c_s} và {e_s} là trung điểm của {bc} nên {pe} ⊥ {bc}."
    else:
        first, why_e = f"Kẻ {pe} ⊥ {bc} tại {e_s}", f"{pe} ⊥ {bc} theo cách dựng."
    second = f"trong {pl_s}, kẻ {ef} ⊥ {bc}{where}" if f_new or not is_mid else f"nối {ef}"
    if t in (0, 1):
        base = next((pl for k, pl in frame.planes.items() if k.startswith("day_") and _is_normal_to(p_vec - e_vec, pl, m)), None)
        why_e = f"{pe} vuông góc với đáy nên {pe} ⊥ {bc}." if base is not None and base.normal.dot(poly.vertices[kc] - poly.vertices[kb]) == 0 else f"{pe} ⊥ {bc} tại {e_s}."
    why_f = f"{f_s}{b_s} = {f_s}{c_s} nên {ef} ⊥ {bc}." if is_mid and not f_new else f"{ef} ⊥ {bc} theo cách dựng."
    try:
        aux_pl = E.Plane3.through(p_vec, e_vec, f_vec)
    except E.GeometryError:
        return None
    return {
        "aux_plane_label": aux,
        "aux_plane_ids": [],
        "aux_plane_spec": {
            "id": f"plane_aux_{point_id}_{e_s}_{f_s}",
            "label": aux,
            "vertex_ids": [point_id, e_id, f_id],
            "vertices_xyz": [vec3_to_rational_list(v) for v in (p_vec, e_vec, f_vec)],
            "point": vec3_to_rational_list(aux_pl.point),
            "normal": vec3_to_rational_list(aux_pl.normal),
        },
        "leg1_sym": pe,
        "hyp_edge_sym": ef,
        "highlight_vertex_ids": [point_id, b_id, c_id],
        "interior_base_foot": {
            "foot_id": e_id,
            "symbol": e_s,
            "xyz": vec3_to_rational_list(e_vec),
            "point_id": point_id,
            "apex_id": f_id,
            "edge_b": b_id,
            "edge_c": c_id,
            "is_midpoint": is_mid,
        },
        "far_point": _aux_point_obj(
            f_id, f_s, f_vec, [e_id, *([str(verts[on_edge[0]]), str(verts[on_edge[1]])] if on_edge else [b_id, c_id])],
            f"Điểm {f_s} thuộc {pl_s} với {ef} ⊥ {bc}", producer="perp_face_altitude_witness", roles=["DERIVE_WITNESS"],
        ) if f_new else None,
        "step1_text": f"{first}; {second}.",
        "step1_text_leg1_drawn": f"{second[0].upper()}{second[1:]}; xét mặt phẳng {aux} chứa {pe} và {ef}." if f_new else None,
        "step1_sub": f"Mặt phẳng phụ {aux}: {bc} ⊥ {aux} tại {e_s}.",
        "step1_just": f"{why_e} {why_f} {bc} vuông góc với hai đường cắt nhau {pe} và {ef} nên {bc} ⊥ {aux}.",
        "step2_text": f"Trong {aux}, kẻ {p_s}{h_s} ⊥ {ef} tại {h_s}.",
        "step2_sub": f"{p_s}{h_s} ⊥ {pl_s} tại {h_s}.",
        "step2_just": f"Vì {bc} ⊥ {aux} và {p_s}{h_s} ⊂ {aux} nên {p_s}{h_s} ⊥ {bc}. Kết hợp {p_s}{h_s} ⊥ {ef} trong {pl_s}, suy ra {p_s}{h_s} ⊥ {pl_s}.",
    }


def detect_cylinder_chord_perp_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    plane_id: str,
    foot_id: str,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Detect cylinder center-to-chord-midpoint perpendicularity (`OH ⊥ AB` and `OH ⊥ OO'` => `OH ⊥ pl_sec`)."""
    cs_obj = proof_graph.objects.get("csolid_main")
    pl_obj = proof_graph.objects.get(plane_id)
    pt_vec = frame.points.get(point_id)
    foot_obj = proof_graph.objects.get(foot_id)
    if cs_obj is None or not isinstance(cs_obj.exact_value, CurvedSolidWitness) or cs_obj.exact_value.kind != "cylinder":
        return None
    if pl_obj is None or not isinstance(pl_obj.exact_value, E.Plane3) or pt_vec is None or foot_obj is None or not isinstance(foot_obj.exact_value, E.Vec3):
        return None
    f_vec = foot_obj.exact_value
    pl_val = pl_obj.exact_value
    cs_w = cs_obj.exact_value
    if cs_w.apex_or_top is None or pt_vec != cs_w.anchor:
        return None
    axis_v = cs_w.apex_or_top - cs_w.anchor
    top_id = next((k for k, v in sorted(frame.points.items()) if v == cs_w.apex_or_top), "")
    # Find two given points on cutting plane lying on the SAME base plane as `pt_vec` whose midpoint IS `f_vec`
    pts_on_same_cap = [
        k for k, v in sorted(frame.points.items())
        if k != point_id and pl_val.signed_eval(v) == 0 and _metric_dot(v - pt_vec, axis_v, frame.chart_metric) == 0
    ]
    if len(pts_on_same_cap) < 2:
        return None
    for i, a_id in enumerate(pts_on_same_cap):
        for b_id in pts_on_same_cap[i + 1 :]:
            va, vb = frame.points[a_id], frame.points[b_id]
            if va + vb == f_vec + f_vec:
                p_s = _norm_disp(point_id, names)
                f_s = _norm_disp(foot_id, names)
                a_s = _norm_disp(a_id, names)
                b_s = _norm_disp(b_id, names)
                t_s = _norm_disp(top_id, names) if top_id else "O′"
                pl_s = _norm_disp(plane_id, names)
                return {
                    "text": f"Lấy {f_s} là trung điểm dây cung {a_s}{b_s}, nối {p_s}{f_s}.",
                    "subtitle": f"{p_s}{f_s} ⊥ {pl_s} tại {f_s}.",
                    "justification": f"Vì {p_s}{a_s} = {p_s}{b_s} = R và {f_s} là trung điểm {a_s}{b_s} nên {p_s}{f_s} ⊥ {a_s}{b_s}. Lại có {pl_s} ∥ {p_s}{t_s} và trục {p_s}{t_s} ⊥ đáy nên {p_s}{f_s} ⊥ {p_s}{t_s}, suy ra {p_s}{f_s} ⊥ {pl_s}.",
                }
    return None


def _is_normal_to(v: E.Vec3, plane: E.Plane3, metric: M.Metric) -> bool:
    with M.using(metric):
        return not v.is_zero() and M.plane_covector(v).cross(plane.normal).is_zero()


def detect_reused_foot_perp_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    point_id: str,
    tgt_id: str,
    foot_id: str,
    names: dict[str, str],
) -> dict[str, str] | None:
    """Detect exact orthogonal edges/lines justifying why an existing vertex `foot_id` is the perpendicular foot."""
    pts_coords: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            pts_coords[oid] = o.exact_value
    p_vec = pts_coords.get(point_id)
    f_vec = pts_coords.get(foot_id)
    tgt_obj = proof_graph.objects.get(tgt_id)
    if p_vec is None or f_vec is None or tgt_obj is None:
        return None
    drop_v = p_vec - f_vec
    if drop_v.is_zero():
        return None
    p_s = _norm_disp(point_id, names)
    f_s = _norm_disp(foot_id, names)
    tgt_s = _norm_disp(tgt_id, names)

    if tgt_obj.object_kind == "plane3" and isinstance(tgt_obj.exact_value, E.Plane3):
        pl_val = tgt_obj.exact_value
        base = next((pl for k, pl in sorted(frame.planes.items()) if k.startswith("day_") and isinstance(pl, E.Plane3) and pl.normal.cross(pl_val.normal).is_zero()), None)
        if base is not None and point_id in frame.points and foot_id in frame.points and _is_normal_to(drop_v, base, frame.chart_metric):
            topo = _analyze_polyhedron_topology(frame.polyhedron, frame, dict(frame.points), names) if frame.polyhedron else None
            role = "cạnh bên vuông góc với đáy" if topo and topo["kind"] == "prism" else "đường cao của khối"
            h_sym = _edge_symbol_in_problem_text(getattr(frame, "problem_text", ""), f_s, p_s) or f"{p_s}{f_s}"
            return {
                "text": f"Xác định {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
                "subtitle": f"{h_sym} là {role} nên {h_sym} ⊥ {tgt_s}.",
                "justification": f"Vì {h_sym} vuông góc với mặt phẳng đáy và cắt {tgt_s} tại {f_s} nên {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
            }
        # Case 1: polyhedron altitude (solid height) already given at INIT/CREATE (`PP' ⊥ (PQRU)`)
        if frame.polyhedron is not None and pl_val.signed_eval(f_vec) == 0:
            # Find two orthogonal lines through frame vertices in `tgt_id` perpendicular to `drop_v`
            in_pl_vids = [k for k, v in sorted(frame.points.items()) if k != foot_id and pl_val.signed_eval(v) == 0]
            # Look for non-parallel pair of segments through foot_id or in pl orthogonal to drop_v
            bases = [pl for k, pl in frame.planes.items() if k.startswith("day_") and isinstance(pl, E.Plane3)]

            def is_known(a: E.Vec3, b: E.Vec3) -> bool:
                """BC ⊥ AB is a right angle of the base and BC ⊥ SA holds as SA ⊥ (ABCD); BC ⊥ SB only follows from the claim."""
                return any(
                    pl.signed_eval(p_vec) == 0 == pl.signed_eval(f_vec)
                    and (pl.signed_eval(a) == 0 == pl.signed_eval(b) or _is_normal_to(b - a, pl, frame.chart_metric))
                    for pl in bases
                )

            cand_dirs: list[tuple[str, E.Vec3, bool]] = []
            for a_i, u in enumerate(in_pl_vids):
                vu = frame.points[u]
                if _metric_dot(drop_v, vu - f_vec, frame.chart_metric) == 0:
                    cand_dirs.append((f"{f_s}{_norm_disp(u, names)}", vu - f_vec, is_known(f_vec, vu)))
            # Also allow edge NOT touching foot_id (like KP when foot Q=f_vec and PQ ⊂ plane, KP ⊂ plane!)
            for i, u in enumerate(in_pl_vids):
                for w in in_pl_vids[i + 1 :]:
                    vu, vw = frame.points[u], frame.points[w]
                    d_uw = vw - vu
                    if not d_uw.is_zero() and _metric_dot(drop_v, d_uw, frame.chart_metric) == 0:
                        pair_s = f"{_norm_disp(u, names)}{_norm_disp(w, names)}"
                        if all(d.cross(d_uw) != E.Vec3(0, 0, 0) for _, d, _known in cand_dirs):
                            cand_dirs.append((pair_s, d_uw, is_known(vu, vw)))
            # Two non-parallel directions: known right angles first, then segments attached to foot_id, then other edges
            cand_dirs.sort(key=lambda c: not c[2])
            second = next((c for c in cand_dirs[1:] if not c[1].cross(cand_dirs[0][1]).is_zero()), None)
            if second is None and cand_dirs:
                # (α) through AA' parallel to BC holds one named line only: the edge BC ∥ (α) at the point gives the other.
                e1_s, d1, _known = cand_dirs[0]
                par = next(
                    (
                        k for k, v in sorted(frame.points.items())
                        if k != point_id and pl_val.normal.dot(v - p_vec) == 0 and not (v - p_vec).cross(d1).is_zero()
                        and _metric_dot(drop_v, v - p_vec, frame.chart_metric) == 0
                    ),
                    None,
                )
                if par is not None:
                    e2_s = f"{p_s}{_norm_disp(par, names)}"
                    return {
                        "text": f"Xác định {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
                        "subtitle": f"{p_s}{f_s} ⊥ {e1_s}; {p_s}{f_s} ⊥ {e2_s} và {e2_s} ∥ {tgt_s}.",
                        "justification": f"Ta có {p_s}{f_s} ⊥ {e1_s} với {e1_s} ⊂ {tgt_s}, {p_s}{f_s} ⊥ {e2_s} với {e2_s} ∥ {tgt_s}, mà {e1_s} và {e2_s} không song song nên {p_s}{f_s} ⊥ {tgt_s} tại {f_s}.",
                    }
            if second is not None:
                e1_s, e2_s = cand_dirs[0][0], second[0]
                # Check if point_id -> foot_id is literally a given pyramid/prism altitude edge of solid_main
                poly_topo = _analyze_polyhedron_topology(frame.polyhedron, frame, dict(frame.points), names) if frame.polyhedron else None
                is_prism_height = bool(poly_topo and poly_topo["kind"] == "prism" and poly_topo.get("is_right") and tgt_id.startswith("day_"))
                if is_prism_height:
                    h_sym = _edge_symbol_in_problem_text(getattr(frame, "problem_text", ""), f_s, p_s) or f"{p_s}{f_s}"
                    return {
                        "text": f"Xác định {h_sym} là đường cao của {poly_topo['kind_vi']}.",
                        "subtitle": f"{h_sym} ⊥ {tgt_s} tại {f_s}.",
                        "justification": f"Theo giả thiết {poly_topo['kind_vi']} có cạnh bên vuông góc mặt đáy nên {h_sym} ⊥ {tgt_s}.",
                    }
                return {
                    "text": f"Xác định {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
                    "subtitle": f"{p_s}{f_s} ⊥ {e1_s} và {p_s}{f_s} ⊥ {e2_s} trong {tgt_s}.",
                    "justification": f"Ta có {p_s}{f_s} ⊥ {e1_s} và {p_s}{f_s} ⊥ {e2_s}; hai đường {e1_s}, {e2_s} không song song cùng nằm trong {tgt_s}, suy ra {p_s}{f_s} ⊥ {tgt_s} tại {f_s}.",
                }

    if tgt_obj.object_kind == "line3" and isinstance(tgt_obj.exact_value, E.Line3):
        ln_val = tgt_obj.exact_value
        ln_dir = ln_val.direction
        f_frame_adj = [k for k, v in sorted(frame.points.items()) if k != foot_id and _metric_dot(ln_dir, v - f_vec, frame.chart_metric) == 0]
        if len(f_frame_adj) >= 2:
            # Resolve canonical existing plane object (preferring `day_*` / `mat_*` face planes over fabricating `(BAC)`)
            all_planes: list[tuple[int, str, E.Plane3]] = []
            for oid_pl, o_pl in sorted(proof_graph.objects.items()):
                if o_pl.object_kind == "plane3" and isinstance(o_pl.exact_value, E.Plane3):
                    prio = 0 if oid_pl.startswith("day_") else (1 if oid_pl.startswith("mat_") else 2)
                    all_planes.append((prio, oid_pl, o_pl.exact_value))
            for pl_id_f, pl_val_f in sorted(frame.planes.items()):
                if isinstance(pl_val_f, E.Plane3) and not any(x[1] == pl_id_f for x in all_planes):
                    prio = 0 if pl_id_f.startswith("day_") else (1 if pl_id_f.startswith("mat_") else 2)
                    all_planes.append((prio, pl_id_f, pl_val_f))
            all_planes.sort(key=lambda item: (item[0], item[1]))

            # Prefer actual solid/base vertices directly adjacent to foot_id on polygon edges
            edge_adj_set: set[str] = set()
            if frame.polyhedron is not None:
                c_to_p = {_coord_key(v): k for k, v in frame.points.items()}
                v_ids_p = [c_to_p.get(_coord_key(v), "") for v in frame.polyhedron.vertices]
                for fc in frame.polyhedron.faces:
                    for fi in range(len(fc)):
                        va_id = v_ids_p[fc[fi]] if fc[fi] < len(v_ids_p) else ""
                        vb_id = v_ids_p[fc[(fi + 1) % len(fc)]] if fc[(fi + 1) % len(fc)] < len(v_ids_p) else ""
                        if va_id == foot_id and vb_id in f_frame_adj:
                            edge_adj_set.add(vb_id)
                        elif vb_id == foot_id and va_id in f_frame_adj:
                            edge_adj_set.add(va_id)
            ordered_adj = sorted(f_frame_adj, key=lambda x: (0 if x in edge_adj_set else 1, x))

            for i, u in enumerate(ordered_adj):
                for w in ordered_adj[i + 1 :]:
                    vu, vw = frame.points[u], frame.points[w]
                    d_fu = vu - f_vec
                    d_fw = vw - f_vec
                    if d_fu.cross(d_fw).is_zero():
                        continue
                    n_uw = d_fu.cross(d_fw)
                    if n_uw.dot(p_vec - f_vec) != 0:
                        continue
                    # Find canonical plane containing f_vec, vu, vw whose normal aligns with n_uw
                    canon_pl_id = next(
                        (
                            pl_id_c
                            for _pr, pl_id_c, pl_v_c in all_planes
                            if pl_v_c.signed_eval(f_vec) == 0
                            and pl_v_c.signed_eval(vu) == 0
                            and pl_v_c.signed_eval(vw) == 0
                        ),
                        None,
                    )
                    u_s, w_s = _norm_disp(u, names), _norm_disp(w, names)
                    aux_s = names.get(canon_pl_id or "") or f"({u_s}{f_s}{w_s})"
                    legs = [f"{f_s}{u_s}", f"{f_s}{w_s}"]
                    if point_id in (u, w):
                        # BC ⊥ SB is the claim itself; the known fact is SA ⊥ (ABCD) ⊃ BC.
                        q = w if point_id == u else u
                        host = next(
                            (
                                pl_id_h for _pr, pl_id_h, pl_v_h in all_planes
                                if pl_v_h.signed_eval(f_vec) == 0 and pl_v_h.normal.dot(ln_dir) == 0
                                and _metric_dot(ln_dir, p_vec - frame.points[q], frame.chart_metric) == 0
                                and pl_v_h.signed_eval(frame.points[q]) == 0
                                and _metric_dot(p_vec - frame.points[q], frame.points[q] - f_vec, frame.chart_metric) == 0
                            ),
                            None,
                        )
                        if host is None:
                            continue
                        q_s = _norm_disp(q, names)
                        legs = [f"{f_s}{q_s}", f"{p_s}{q_s}"]
                    return {
                        "text": f"Xác định {f_s} là hình chiếu vuông góc của {p_s} lên {tgt_s}.",
                        "subtitle": f"{tgt_s} ⊥ {aux_s} nên {p_s}{f_s} ⊥ {tgt_s}.",
                        "justification": f"Vì {tgt_s} ⊥ {legs[0]} và {tgt_s} ⊥ {legs[1]} cắt nhau trong {aux_s}, suy ra {tgt_s} ⊥ {aux_s}. Do {p_s}{f_s} ⊂ {aux_s} nên {p_s}{f_s} ⊥ {tgt_s} tại {f_s}.",
                    }
    return None


def detect_right_triangle_hypotenuse_midpoint(
    frame: InitialGeometryFrame,
    tri_ids: tuple[str, str, str],
    names: dict[str, str],
) -> dict[str, str] | None:
    """Check if triangle `tri_ids` has an exact right angle; if so return hypotenuse & right-angle labels."""
    if len(tri_ids) != 3 or any(x not in frame.points for x in tri_ids):
        return None
    pts = [frame.points[x] for x in tri_ids]
    for k in range(3):
        u = pts[(k - 1) % 3] - pts[k]
        v = pts[(k + 1) % 3] - pts[k]
        if _metric_dot(u, v, frame.chart_metric) == 0:
            vk = _norm_disp(tri_ids[k], names)
            v1 = _norm_disp(tri_ids[(k - 1) % 3], names)
            v2 = _norm_disp(tri_ids[(k + 1) % 3], names)
            return {
                "tri_sym": "".join(_norm_disp(x, names) for x in tri_ids),
                "right_vertex": vk,
                "hypotenuse_sym": f"{v1}{v2}",
                "hypotenuse_ids": (tri_ids[(k - 1) % 3], tri_ids[(k + 1) % 3]),
            }
    return None


def classify_and_attach_point_provenance(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    scene3d: dict[str, Any],
    names: dict[str, str],
) -> None:
    """Attach structured `point_provenance` onto every `point3` object and per-step `introduced_point_provenance`.

    Distinguishes free/representative points (`free_representative_on_*`) from uniquely determined points,
    records dependencies and first valid step index directly from `scene3d['formation']['steps']` and
    exact geometry — zero hardcoding.
    """
    objs = scene3d.get("objects") or []
    obj_map = {o["id"]: o for o in objs if o.get("id")}
    steps = (scene3d.get("formation") or {}).get("steps") or []
    node_map = proof_graph.node_map()

    first_step_by_oid: dict[str, int] = {}
    for st in steps:
        sidx = int(st.get("step_index", 0))
        for oid in st.get("visible_ids") or ():
            if oid not in first_step_by_oid:
                first_step_by_oid[oid] = sidx

    csolid_obj = obj_map.get("csolid_main")
    csolid_pg = proof_graph.objects.get("csolid_main")
    cs_w = csolid_pg.exact_value if (csolid_pg and isinstance(csolid_pg.exact_value, CurvedSolidWitness)) else None

    for o in objs:
        if o.get("type") != "point3":
            continue
        oid = str(o.get("id") or "")
        lbl = str(o.get("notation") or o.get("display_label") or names.get(oid, oid))
        sidx = first_step_by_oid.get(oid, 0)
        st = steps[sidx] if 0 <= sidx < len(steps) else {}
        roles = set(st.get("formation_roles") or ())
        prod = str(o.get("producer") or "")
        deps = [str(d) for d in (o.get("depends") or ()) if str(d) in obj_map]
        src_nd = node_map.get((o.get("source") or {}).get("proof_node_id") or "")
        op_id = (src_nd.producing_operation_id if src_nd else None) or prod

        category = "determined_by_construction_operator"
        is_free = False
        vis_role = "determined_point"
        ped_role = str(o.get("role") or lbl)
        src_rel = "constructed_from_dependencies"
        witness = ""

        if o.get("origin") == "given":
            pvec = frame.points.get(oid)
            if "circle_base_bottom" in deps or "circle_base_top" in deps:
                # Check if incident to an explicit cutting plane on cylinder vs pure representative base point
                on_cut = any(
                    pid for pid, pl in frame.planes.items()
                    if not pid.startswith(("day_", "mat_", "pl_base")) and pvec is not None and isinstance(pl, E.Plane3) and pl.signed_eval(pvec) == 0
                )
                if on_cut:
                    category = "determined_by_cutting_plane_intersection"
                    is_free = True if csolid_obj and csolid_obj.get("curved_kind") == "cylinder" else False
                    src_rel = "cutting_plane_and_base_circle_incidence"
                    vis_role = "section_boundary_point"
                else:
                    category = "free_representative_on_base_circle"
                    is_free = True
                    src_rel = "representative_point_on_base_circle"
                    vis_role = "representative_base_point"
            elif csolid_obj is not None and any(d == "csolid_main" or d.startswith("pl_") for d in deps):
                category = "determined_by_cutting_plane_intersection"
                is_free = False
                src_rel = "cutting_plane_cuts_curved_surface"
                vis_role = "section_intersection_point"
            elif cs_w is not None and pvec is not None and pvec == cs_w.anchor:
                category = "axis_or_height_vertex"
                src_rel = "base_circle_center"
                vis_role = "primary_center"
            elif cs_w is not None and pvec is not None and cs_w.apex_or_top is not None and pvec == cs_w.apex_or_top:
                category = "axis_or_height_vertex"
                src_rel = "curved_solid_apex_or_top"
                vis_role = "primary_apex"
            elif "sph_main" in obj_map and obj_map["sph_main"].get("origin") == "given":
                category = "axis_or_height_vertex"
                src_rel = "sphere_center"
                vis_role = "primary_center"
            elif "CONSTRUCT_BASE" in roles:
                category = "base_vertex"
                src_rel = "polyhedron_base_given"
                vis_role = "primary_base_vertex"
            elif "CONSTRUCT_HEIGHT" in roles or "CONSTRUCT_LATERAL_BOUNDARY" in roles or "CONSTRUCT_TRANSLATED_FACE" in roles:
                category = "translated_top_vertex" if "CONSTRUCT_TRANSLATED_FACE" in roles or (oid.endswith(("'", "′", "p"))) else "axis_or_height_vertex"
                src_rel = "polyhedron_height_or_top_given"
                vis_role = "primary_vertex"
            else:
                category = "given_reference_point"
                src_rel = "problem_premise"
        else:
            if prod in ("sphere_foundation_ref", "sphere_plane_radius_witness", "sphere_rim_contact_witness"):
                category = (
                    "free_representative_on_sphere"
                    if prod in ("sphere_foundation_ref", "sphere_rim_contact_witness")
                    else "free_representative_on_circle"
                )
                is_free = True
                src_rel = "illustrative_representative_point"
                vis_role = "representative_witness_point"
            elif prod == "cone_axial_section_witness":
                category = "free_representative_on_circle"
                is_free = True
                src_rel = "axial_cutting_plane_diameter_endpoint"
                vis_role = "illustrative_section_vertex"
            elif prod == "section.edge_intersection":
                category = "determined_by_section_edge_intersection"
                is_free = False
                src_rel = "cutting_plane_edge_intersection"
                vis_role = "section_vertex"
            else:
                category = "determined_by_construction_operator"
                is_free = False
                src_rel = op_id or "geometric_operator"
                vis_role = "derived_construction_point"

        if src_nd is not None and src_nd.exact_computation_ref:
            witness = str(src_nd.exact_computation_ref)
        elif o.get("perpendicular_witness"):
            witness = "certificates.certify_line_plane_perpendicularity"
        elif deps:
            witness = f"depends:{','.join(deps)}"

        prov = {
            "point_id": oid,
            "label": lbl,
            "category": category,
            "is_free_representative": bool(is_free),
            "source_relation": src_rel,
            "construction_action": str(st.get("presentation_role") or "CONSTRUCTION"),
            "supporting_objects": deps,
            "dependency_ids": deps,
            "first_valid_step_index": sidx,
            "witness": witness,
            "pedagogical_role": ped_role,
            "visibility_role": vis_role,
        }
        o["point_provenance"] = prov

    # Populate per-step summary `introduced_point_provenance` strictly matching new points at each step
    seen_pts: set[str] = set()
    for st in steps:
        intro: list[dict[str, Any]] = []
        for oid in st.get("visible_ids") or ():
            if oid in seen_pts:
                continue
            o = obj_map.get(oid)
            if o is not None and o.get("type") == "point3":
                seen_pts.add(oid)
                if isinstance(o.get("point_provenance"), dict):
                    intro.append(dict(o["point_provenance"]))
        if intro:
            st["introduced_point_provenance"] = intro


def classify_point_necessity(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
) -> dict[str, dict[str, Any]]:
    """Classify every point3 in `frame`/`proof_graph` into semantic necessity roles; flag internal orphans."""
    from .objects import canonical_point_key

    all_pt_coords: dict[str, E.Vec3] = {k: v for k, v in (frame.points or {}).items()}
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            all_pt_coords.setdefault(oid, o.exact_value)

    solid_vert_coords: set[str] = set()
    poly_structural_center_coords: set[str] = set()
    if frame.polyhedron is not None:
        verts = frame.polyhedron.vertices
        for v in verts:
            solid_vert_coords.add(canonical_point_key(v))
        for face in frame.polyhedron.faces:
            if len(face) >= 3:
                f_pts = [verts[idx] for idx in face]
                cx = sum((p.x for p in f_pts), Fraction(0)) / Fraction(len(f_pts))
                cy = sum((p.y for p in f_pts), Fraction(0)) / Fraction(len(f_pts))
                cz = sum((p.z for p in f_pts), Fraction(0)) / Fraction(len(f_pts))
                poly_structural_center_coords.add(canonical_point_key(E.Vec3(cx, cy, cz)))

    curved_anchor_coords: set[str] = set()
    for cw in (getattr(frame, "curved_solids", None) or {}).values():
        if getattr(cw, "anchor", None) is not None:
            curved_anchor_coords.add(canonical_point_key(cw.anchor))
        if getattr(cw, "apex_or_top", None) is not None:
            curved_anchor_coords.add(canonical_point_key(cw.apex_or_top))
    for sp in (getattr(frame, "spheres", None) or {}).values():
        if getattr(sp, "center", None) is not None:
            curved_anchor_coords.add(canonical_point_key(sp.center))

    pending_refs: set[str] = set()
    for pc in getattr(frame, "pending_constructions", ()) or ():
        if getattr(pc, "output_label", None):
            pending_refs.add(str(pc.output_label))
        for val in (getattr(pc, "input_refs", None) or {}).values():
            if isinstance(val, str):
                pending_refs.add(val)
            elif isinstance(val, (list, tuple)):
                pending_refs.update(str(x) for x in val)

    proof_node_refs: set[str] = set()
    for nd in proof_graph.nodes:
        if nd.node_type == "GIVEN":
            continue
        proof_node_refs.update(str(x) for x in (nd.input_object_ids or ()))
        proof_node_refs.update(str(x) for x in (nd.output_objects or ()))
        proof_node_refs.update(str(x) for x in (nd.object_refs or ()))
        ctx_in = (nd.geometry_context or {}).get("inputs") if isinstance(nd.geometry_context, dict) else None
        if isinstance(ctx_in, dict):
            for val in ctx_in.values():
                if isinstance(val, str):
                    proof_node_refs.add(val)
                elif isinstance(val, (list, tuple)):
                    proof_node_refs.update(str(x) for x in val)

    rel_pt_keys: set[str] = set()
    for _rk, rargs, _neg in getattr(frame, "given_relations", ()) or ():
        for arg in rargs:
            if isinstance(arg, str) and arg.startswith("pt("):
                rel_pt_keys.add(arg)

    pt_text = str(getattr(frame, "problem_text", "") or "")
    text_tokens: set[str] = set()
    for tok in re.findall(r"(?<![A-Za-zÀ-Ỹà-ỹ])[A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']*)*(?![A-Za-zÀ-Ỹà-ỹ])", pt_text):
        for atom in re.findall(r"[A-Z][0-9]*'*", tok):
            text_tokens.add(atom)

    # Fallback spanning set for used non-base curved/sphere planes ONLY if <3 points already covered by text/proof refs
    used_plane_span_ids: set[str] = set()
    if frame.polyhedron is None:
        for pl_id, pl_val in (getattr(frame, "planes", None) or {}).items():
            if str(pl_id).startswith(("day_", "mat_", "pl_base")) or not isinstance(pl_val, E.Plane3):
                continue
            on_pl = [pid for pid, pv in sorted(all_pt_coords.items()) if pl_val.signed_eval(pv) == 0]
            already = [
                pid
                for pid in on_pl
                if pid in proof_node_refs
                or pid in pending_refs
                or pid in text_tokens
                or (re.fullmatch(r"([A-Z])p", pid) and f"{pid[0]}'" in text_tokens)
            ]
            if len(already) < 3:
                for pid in on_pl:
                    if pid not in already:
                        used_plane_span_ids.add(pid)
                        already.append(pid)
                        if len(already) >= 3:
                            break

    result: dict[str, dict[str, Any]] = {}
    for pid, vec in sorted(all_pt_coords.items()):
        ck = canonical_point_key(vec)
        pg_obj = proof_graph.objects.get(pid)
        alt_syms = {pid}
        m_prime = re.fullmatch(r"([A-Z])p", pid)
        if m_prime:
            alt_syms.add(f"{m_prime.group(1)}'")
        m_ax = re.fullmatch(r"([A-Z])_ax", pid)
        if m_ax:
            alt_syms.add(m_ax.group(1))

        if pg_obj is not None and pg_obj.origin != "GIVEN_OBJECT":
            role, necessary = "derived_construction_output", True
        elif ck in solid_vert_coords:
            role, necessary = "solid_vertex", True
        elif ck in poly_structural_center_coords:
            role, necessary = "polyhedron_base_center_or_altitude_foot", True
        elif ck in curved_anchor_coords:
            role, necessary = "curved_axis_anchor", True
        elif pid in proof_node_refs or pid in pending_refs:
            role, necessary = "goal_or_witness_dependency", True
        elif bool(alt_syms & text_tokens) or ck in rel_pt_keys or pid in used_plane_span_ids:
            role, necessary = "stated_premise_or_plane_anchor", True
        else:
            role, necessary = "internal_computational_orphan", False
        result[pid] = {"point_id": pid, "role": role, "necessary": necessary}
    return result


def detect_cone_circumsphere_bisector_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    center_pid: str,
    center_vec: E.Vec3,
    names: dict[str, str],
    points_rat_map: dict[str, list[Any]],
) -> dict[str, Any] | None:
    """Compute exact midpoint + perpendicular bisector of a cone generatrix meeting axis at sphere center `I`."""
    c_obj = proof_graph.objects.get("csolid_main")
    c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None
    if c_wit is None or c_wit.kind != "cone" or c_wit.apex_or_top is None:
        return None
    top_vec = c_wit.apex_or_top
    anchor_vec = c_wit.anchor
    axis_dir = top_vec - anchor_vec
    if axis_dir.is_zero():
        return None

    top_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == top_vec), None)
    anchor_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == anchor_vec), None)
    if top_id is None or anchor_id is None:
        return None
    top_sym = _norm_disp(top_id, names)
    anchor_sym = _norm_disp(anchor_id, names)
    center_sym = _norm_disp(center_pid, names)

    # Prefer existing non-derived point on the base rim circle
    rim_id: str | None = None
    rim_vec: E.Vec3 | None = None
    for pid, coords in sorted(points_rat_map.items()):
        if pid in (top_id, anchor_id, center_pid):
            continue
        pv = E.Vec3(*coords)
        if _metric_dot(pv - anchor_vec, axis_dir, frame.chart_metric) == 0 and _metric_norm_sq(pv - anchor_vec, frame.chart_metric) == c_wit.radius_sq:
            rim_id = pid
            rim_vec = pv
            break

    rim_is_synthetic = False
    if rim_vec is None:
        ax_cov = M.plane_covector(axis_dir)
        for cand in (E.Vec3(4, -3, 0), E.Vec3(1, 0, 0), E.Vec3(0, 1, 0), E.Vec3(0, 0, 1)):
            u_cand = ax_cov.cross(cand)
            if not u_cand.is_zero():
                u_nsq = _metric_norm_sq(u_cand, frame.chart_metric)
                k_rat = _exact_frac_sqrt(c_wit.radius_sq / u_nsq) if u_nsq > 0 else None
                if k_rat is not None and k_rat > 0:
                    rim_vec = anchor_vec + u_cand.scale(k_rat)
                    used_syms = (
                        set(frame.points.keys())
                        | set(points_rat_map.keys())
                        | set(proof_graph.objects.keys())
                        | set(names.keys())
                        | set(names.values())
                        | {top_sym, anchor_sym, center_sym}
                    )
                    r_sym = next((ch for ch in "ABCDEFGHMNKPQRUVW" if ch not in used_syms), "A₁")
                    rim_id = f"cone_rim_{r_sym}"
                    names[rim_id] = r_sym
                    rim_is_synthetic = True
                    break
    if rim_vec is None or rim_id is None:
        return None

    rim_sym = _norm_disp(rim_id, names)
    mid_vec = E.Vec3(
        (top_vec.x + rim_vec.x) * Fraction(1, 2),
        (top_vec.y + rim_vec.y) * Fraction(1, 2),
        (top_vec.z + rim_vec.z) * Fraction(1, 2),
    )
    gen_vec = rim_vec - top_vec
    bis_vec = center_vec - mid_vec
    perp_ok = _metric_dot(bis_vec, gen_vec, frame.chart_metric) == 0
    eq_ok = _metric_norm_sq(center_vec - top_vec, frame.chart_metric) == _metric_norm_sq(center_vec - rim_vec, frame.chart_metric)
    if not (perp_ok and eq_ok):
        return None

    used_syms = (
        set(frame.points.keys())
        | set(points_rat_map.keys())
        | set(proof_graph.objects.keys())
        | set(names.keys())
        | set(names.values())
        | {top_sym, anchor_sym, center_sym, rim_sym}
    )
    m_sym = next((ch for ch in "MNEFHPQRKLUVW" if ch not in used_syms), "M₁")
    mid_id = f"cone_bis_mid_{m_sym}"
    names[mid_id] = m_sym
    return {
        "top_id": top_id,
        "top_sym": top_sym,
        "top_vec": top_vec,
        "anchor_id": anchor_id,
        "anchor_sym": anchor_sym,
        "anchor_vec": anchor_vec,
        "rim_id": rim_id,
        "rim_sym": rim_sym,
        "rim_vec": rim_vec,
        "rim_is_synthetic": rim_is_synthetic,
        "midpoint_id": mid_id,
        "midpoint_sym": m_sym,
        "midpoint_vec": mid_vec,
        "center_id": center_pid,
        "center_sym": center_sym,
        "center_vec": center_vec,
        "exact_bisector_perp": True,
        "exact_equidistant": True,
    }


def _find_or_synthesize_base_rim_point(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    c_wit: CurvedSolidWitness,
    anchor_id: str,
    top_id: str,
    center_pid: str,
    names: dict[str, str],
    points_rat_map: dict[str, list[Any]],
    prefix: str,
) -> tuple[str, str, E.Vec3, bool] | None:
    """Resolve an existing or exact-rational synthesized point `A` on the base circle `(anchor; r)`."""
    anchor_vec = c_wit.anchor
    top_vec = c_wit.apex_or_top
    if top_vec is None:
        return None
    axis_dir = top_vec - anchor_vec
    if axis_dir.is_zero():
        return None
    top_sym = _norm_disp(top_id, names)
    anchor_sym = _norm_disp(anchor_id, names)
    center_sym = _norm_disp(center_pid, names)
    for pid, coords in sorted(points_rat_map.items()):
        if pid in (top_id, anchor_id, center_pid):
            continue
        pv = E.Vec3(*coords)
        if _metric_dot(pv - anchor_vec, axis_dir, frame.chart_metric) == 0 and _metric_norm_sq(pv - anchor_vec, frame.chart_metric) == c_wit.radius_sq:
            return pid, _norm_disp(pid, names), pv, False
    ax_cov = M.plane_covector(axis_dir)
    for cand in (E.Vec3(4, -3, 0), E.Vec3(1, 0, 0), E.Vec3(0, 1, 0), E.Vec3(0, 0, 1)):
        u_cand = ax_cov.cross(cand)
        if not u_cand.is_zero():
            u_nsq = _metric_norm_sq(u_cand, frame.chart_metric)
            k_rat = _exact_frac_sqrt(c_wit.radius_sq / u_nsq) if u_nsq > 0 else None
            if k_rat is not None and k_rat > 0:
                rim_vec = anchor_vec + u_cand.scale(k_rat)
                used_syms = (
                    set(frame.points.keys())
                    | set(points_rat_map.keys())
                    | set(proof_graph.objects.keys())
                    | set(names.keys())
                    | set(names.values())
                    | {top_sym, anchor_sym, center_sym}
                )
                r_sym = next((ch for ch in "ABCDEFGHMNKPQRUVW" if ch not in used_syms), "A₁")
                rim_id = f"{prefix}_{r_sym}"
                names[rim_id] = r_sym
                return rim_id, r_sym, rim_vec, True
    return None


def detect_cylinder_circumsphere_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    center_pid: str,
    center_vec: E.Vec3,
    names: dict[str, str],
    points_rat_map: dict[str, list[Any]],
) -> dict[str, Any] | None:
    """Compute exact axis midpoint + base rim witness `A` (`OA ⊥ OO'`, `IA = R`) for cylinder circumsphere."""
    c_obj = proof_graph.objects.get("csolid_main")
    c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None
    if c_wit is None or c_wit.kind != "cylinder" or c_wit.apex_or_top is None:
        return None
    top_vec = c_wit.apex_or_top
    anchor_vec = c_wit.anchor
    axis_dir = top_vec - anchor_vec
    if axis_dir.is_zero() or (center_vec + center_vec) != (anchor_vec + top_vec):
        return None
    top_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == top_vec), None)
    anchor_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == anchor_vec), None)
    if top_id is None or anchor_id is None:
        return None
    top_sym = _norm_disp(top_id, names)
    anchor_sym = _norm_disp(anchor_id, names)
    center_sym = _norm_disp(center_pid, names)
    rim_res = _find_or_synthesize_base_rim_point(
        frame, proof_graph, c_wit, anchor_id, top_id, center_pid, names, points_rat_map, "cyl_rim",
    )
    if rim_res is None:
        return None
    rim_id, rim_sym, rim_vec, rim_is_synthetic = rim_res
    if _metric_dot(center_vec - anchor_vec, rim_vec - anchor_vec, frame.chart_metric) != 0:
        return None
    return {
        "top_id": top_id,
        "top_sym": top_sym,
        "top_vec": top_vec,
        "anchor_id": anchor_id,
        "anchor_sym": anchor_sym,
        "anchor_vec": anchor_vec,
        "rim_id": rim_id,
        "rim_sym": rim_sym,
        "rim_vec": rim_vec,
        "rim_is_synthetic": rim_is_synthetic,
        "center_id": center_pid,
        "center_sym": center_sym,
        "center_vec": center_vec,
    }


def detect_cone_insphere_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    center_pid: str,
    center_vec: E.Vec3,
    radius_sq: Fraction,
    names: dict[str, str],
    points_rat_map: dict[str, list[Any]],
) -> dict[str, Any] | None:
    """Compute exact axial section (`OA`, `KA`), angle bisector `AI`, and tangent foot `H` (`IH ⊥ KA`) for cone insphere."""
    c_obj = proof_graph.objects.get("csolid_main")
    c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None
    if c_wit is None or c_wit.kind != "cone" or c_wit.apex_or_top is None:
        return None
    top_vec = c_wit.apex_or_top
    anchor_vec = c_wit.anchor
    axis_dir = top_vec - anchor_vec
    if axis_dir.is_zero():
        return None
    top_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == top_vec), None)
    anchor_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == anchor_vec), None)
    if top_id is None or anchor_id is None:
        return None
    top_sym = _norm_disp(top_id, names)
    anchor_sym = _norm_disp(anchor_id, names)
    center_sym = _norm_disp(center_pid, names)
    rim_res = _find_or_synthesize_base_rim_point(
        frame, proof_graph, c_wit, anchor_id, top_id, center_pid, names, points_rat_map, "cone_ins_rim",
    )
    if rim_res is None:
        return None
    rim_id, rim_sym, rim_vec, rim_is_synthetic = rim_res
    gen_vec = top_vec - rim_vec
    gen_nsq = _metric_norm_sq(gen_vec, frame.chart_metric)
    if gen_nsq <= 0:
        return None
    t_h = _metric_dot(center_vec - rim_vec, gen_vec, frame.chart_metric) / gen_nsq
    if not (0 < t_h < 1):
        return None
    tan_vec = rim_vec + gen_vec.scale(t_h)
    if _metric_dot(center_vec - tan_vec, gen_vec, frame.chart_metric) != 0:
        return None
    if _metric_norm_sq(center_vec - tan_vec, frame.chart_metric) != radius_sq:
        return None
    if _metric_norm_sq(center_vec - anchor_vec, frame.chart_metric) != radius_sq:
        return None
    used_syms = (
        set(frame.points.keys())
        | set(points_rat_map.keys())
        | set(proof_graph.objects.keys())
        | set(names.keys())
        | set(names.values())
        | {top_sym, anchor_sym, center_sym, rim_sym}
    )
    tan_sym = next((ch for ch in "HTEFMNPQRUVWXYZ" if ch not in used_syms), "H₁")
    tan_id = f"cone_ins_tan_{tan_sym}"
    names[tan_id] = tan_sym
    return {
        "top_id": top_id,
        "top_sym": top_sym,
        "top_vec": top_vec,
        "anchor_id": anchor_id,
        "anchor_sym": anchor_sym,
        "anchor_vec": anchor_vec,
        "rim_id": rim_id,
        "rim_sym": rim_sym,
        "rim_vec": rim_vec,
        "rim_is_synthetic": rim_is_synthetic,
        "tan_id": tan_id,
        "tan_sym": tan_sym,
        "tan_vec": tan_vec,
        "center_id": center_pid,
        "center_sym": center_sym,
        "center_vec": center_vec,
    }


def detect_cylinder_insphere_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    center_pid: str,
    center_vec: E.Vec3,
    radius_sq: Fraction,
    names: dict[str, str],
    points_rat_map: dict[str, list[Any]],
) -> dict[str, Any] | None:
    """Compute exact generatrix `AB` and tangent midpoint `H` (`IH ⊥ AB`, `IO = IO' = IH = r`) for cylinder insphere."""
    c_obj = proof_graph.objects.get("csolid_main")
    c_wit = c_obj.exact_value if (c_obj and isinstance(c_obj.exact_value, CurvedSolidWitness)) else None
    if c_wit is None or c_wit.kind != "cylinder" or c_wit.apex_or_top is None:
        return None
    top_vec = c_wit.apex_or_top
    anchor_vec = c_wit.anchor
    axis_dir = top_vec - anchor_vec
    if axis_dir.is_zero() or (center_vec + center_vec) != (anchor_vec + top_vec):
        return None
    top_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == top_vec), None)
    anchor_id = next((pid for pid, pv in sorted(frame.points.items()) if pv == anchor_vec), None)
    if top_id is None or anchor_id is None:
        return None
    top_sym = _norm_disp(top_id, names)
    anchor_sym = _norm_disp(anchor_id, names)
    center_sym = _norm_disp(center_pid, names)
    rim_res = _find_or_synthesize_base_rim_point(
        frame, proof_graph, c_wit, anchor_id, top_id, center_pid, names, points_rat_map, "cyl_ins_rim",
    )
    if rim_res is None:
        return None
    rim_id, rim_sym, rim_vec, rim_is_synthetic = rim_res
    top_rim_vec = rim_vec + axis_dir
    tan_vec = E.Vec3(
        (rim_vec.x + top_rim_vec.x) * Fraction(1, 2),
        (rim_vec.y + top_rim_vec.y) * Fraction(1, 2),
        (rim_vec.z + top_rim_vec.z) * Fraction(1, 2),
    )
    if _metric_dot(center_vec - tan_vec, axis_dir, frame.chart_metric) != 0:
        return None
    if _metric_norm_sq(center_vec - tan_vec, frame.chart_metric) != radius_sq:
        return None
    if _metric_norm_sq(center_vec - anchor_vec, frame.chart_metric) != radius_sq:
        return None
    used_syms = (
        set(frame.points.keys())
        | set(points_rat_map.keys())
        | set(proof_graph.objects.keys())
        | set(names.keys())
        | set(names.values())
        | {top_sym, anchor_sym, center_sym, rim_sym}
    )
    top_rim_sym = next((ch for ch in "BCDEFGHMNPQRUVWXYZ" if ch not in used_syms), "B₁")
    top_rim_id = f"cyl_ins_top_{top_rim_sym}"
    names[top_rim_id] = top_rim_sym
    used_syms.add(top_rim_sym)
    tan_sym = next((ch for ch in "HTEFMNPQRUVWXYZ" if ch not in used_syms), "H₁")
    tan_id = f"cyl_ins_tan_{tan_sym}"
    names[tan_id] = tan_sym
    return {
        "top_id": top_id,
        "top_sym": top_sym,
        "top_vec": top_vec,
        "anchor_id": anchor_id,
        "anchor_sym": anchor_sym,
        "anchor_vec": anchor_vec,
        "rim_id": rim_id,
        "rim_sym": rim_sym,
        "rim_vec": rim_vec,
        "rim_is_synthetic": rim_is_synthetic,
        "top_rim_id": top_rim_id,
        "top_rim_sym": top_rim_sym,
        "top_rim_vec": top_rim_vec,
        "tan_id": tan_id,
        "tan_sym": tan_sym,
        "tan_vec": tan_vec,
        "center_id": center_pid,
        "center_sym": center_sym,
        "center_vec": center_vec,
    }


def _ray_hits_segment(origin: E.Vec3, direction: E.Vec3, a: E.Vec3, b: E.Vec3) -> Fraction | None:
    """t > 0 with origin + t·direction strictly between a and b (all in one plane); None when the ray misses them."""
    ab = b - a
    nrm = ab.cross(direction)
    if nrm.is_zero():
        return None
    t = ab.cross(a - origin).dot(nrm) / nrm.dot(nrm)
    hit = origin + direction.scale(t)
    return t if t > 0 and (hit - a).dot(hit - b) < 0 else None


def detect_dihedral_linear_angle_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    node: ConstructionNode,
    names: dict[str, str],
    *,
    swapped: bool = False,
) -> dict[str, Any] | None:
    """Resolve an exact interior foot `M` on the common edge and two half-plane perpendicular rays for a dihedral angle.

    `swapped` takes the two planes in the other order, and only accepts a second ray that ends on an edge."""
    in_ids = list(node.input_object_ids)
    ctx_in = (node.geometry_context or {}).get("inputs") if isinstance(node.geometry_context, dict) else {}
    p1_id = (ctx_in.get("plane1") if isinstance(ctx_in, dict) else None) or (in_ids[0] if len(in_ids) > 0 else "")
    p2_id = (ctx_in.get("plane2") if isinstance(ctx_in, dict) else None) or (in_ids[1] if len(in_ids) > 1 else "")
    edge_id = (ctx_in.get("edge") if isinstance(ctx_in, dict) else None) or (in_ids[2] if len(in_ids) > 2 else "")
    if swapped:
        p1_id, p2_id = p2_id, p1_id
    p1_obj = proof_graph.objects.get(p1_id)
    p2_obj = proof_graph.objects.get(p2_id)
    edge_obj = proof_graph.objects.get(edge_id)
    if not (
        p1_obj
        and p2_obj
        and edge_obj
        and isinstance(p1_obj.exact_value, E.Plane3)
        and isinstance(p2_obj.exact_value, E.Plane3)
        and isinstance(edge_obj.exact_value, E.Line3)
    ):
        return None
    p1_val, p2_val, edge_ln = p1_obj.exact_value, p2_obj.exact_value, edge_obj.exact_value
    ed = edge_ln.direction
    ed_nsq = _metric_norm_sq(ed, frame.chart_metric)
    if ed_nsq <= 0:
        return None

    pts: dict[str, E.Vec3] = dict(frame.points)
    for oid_p, po_p in sorted(proof_graph.objects.items()):
        if (
            po_p.object_kind == "point3"
            and isinstance(po_p.exact_value, E.Vec3)
            and oid_p not in pts
            and not str(oid_p).startswith("dih_tip_")
        ):
            pts[oid_p] = po_p.exact_value

    on_edge = [pid for pid, pv in sorted(pts.items()) if (pv - edge_ln.point).cross(ed).is_zero()]
    w1_cands = [pid for pid, pv in sorted(pts.items()) if pid not in on_edge and p1_val.signed_eval(pv) == 0]
    w2_cands = [pid for pid, pv in sorted(pts.items()) if pid not in on_edge and p2_val.signed_eval(pv) == 0]
    if not w1_cands or not w2_cands:
        return None

    # Find visible edge segment endpoints on `edge_ln` so interior feet & exact midpoints take priority
    on_edge_given = [pid for pid in on_edge if pid in frame.points] or on_edge
    seg_end_a: E.Vec3 | None = None
    seg_end_b: E.Vec3 | None = None
    seg_end_nsq = Fraction(0)
    for i_s, u_s in enumerate(on_edge_given):
        for w_s in on_edge_given[i_s + 1 :]:
            d_s = pts[w_s] - pts[u_s]
            nsq_s = _metric_norm_sq(d_s, frame.chart_metric)
            if nsq_s > seg_end_nsq:
                seg_end_nsq = nsq_s
                seg_end_a, seg_end_b = pts[u_s], pts[w_s]

    def _foot_metrics(fv: E.Vec3) -> tuple[bool, bool, bool, str | None]:
        ex_id = next(
            (
                pid for pid, pv in sorted(pts.items(), key=lambda kv: (0 if kv[0] in frame.points else 1, kv[0]))
                if pv == fv
            ),
            None,
        )
        is_mid = False
        on_seg = False
        strictly_interior = False
        if seg_end_a is not None and seg_end_b is not None and seg_end_nsq > 0:
            is_mid = (seg_end_a + seg_end_b) == (fv + fv)
            t_seg = _metric_dot(fv - seg_end_a, seg_end_b - seg_end_a, frame.chart_metric) / seg_end_nsq
            on_seg = Fraction(0) <= t_seg <= Fraction(1)
            strictly_interior = Fraction(0) < t_seg < Fraction(1)
        return (is_mid, strictly_interior, on_seg, ex_id)

    def _proj(pv: E.Vec3) -> E.Vec3:
        t_val = _metric_dot(pv - edge_ln.point, ed, frame.chart_metric) / ed_nsq
        return edge_ln.point + ed.scale(t_val)

    # Tier 0: Exact-Kernel matched pairs (w1, w2) whose orthogonal projections onto `edge_ln` coincide (`f1 == f2`)
    shared_pair_best: tuple[tuple[int, int, int, int, int, int, str, str], str, str, E.Vec3, str | None] | None = None
    for c1_id in w1_cands:
        f1 = _proj(pts[c1_id])
        d1_c = pts[c1_id] - f1
        if d1_c.is_zero():
            continue
        for c2_id in w2_cands:
            f2 = _proj(pts[c2_id])
            if f1 != f2 or (pts[c2_id] - f1).is_zero():
                continue
            is_mid, strict_int, on_seg, ex_id = _foot_metrics(f1)
            rk = (
                0 if ex_id is not None else 1,
                0 if is_mid else 1,
                0 if strict_int else 1,
                0 if on_seg else 1,
                0 if c1_id in frame.points else 1,
                0 if c2_id in frame.points else 1,
                c1_id,
                c2_id,
            )
            if shared_pair_best is None or rk < shared_pair_best[0]:
                shared_pair_best = (rk, c1_id, c2_id, f1, ex_id)

    tip1_id: str | None = None
    tip1_vec: E.Vec3 | None = None
    tip1_on: tuple[str, str] | None = None
    w2_id: str
    w2_vec: E.Vec3
    foot_vec: E.Vec3
    foot_existing_id: str | None

    if shared_pair_best is not None:
        _, tip1_id, w2_id, foot_vec, foot_existing_id = shared_pair_best
        tip1_vec = pts[tip1_id]
        w2_vec = pts[w2_id]
        w1_ref = tip1_vec
    else:
        # Tier 1: Rank `w2` projections preferring existing foot -> midpoint -> strictly interior to edge -> given vertex
        w2_scored: list[tuple[tuple[int, int, int, int, int, str], str, E.Vec3, str | None]] = []
        for cand2 in w2_cands:
            fv = _proj(pts[cand2])
            if (pts[cand2] - fv).is_zero():
                continue
            is_mid, strict_int, on_seg, ex_id = _foot_metrics(fv)
            rk2 = (
                0 if ex_id is not None else 1,
                0 if is_mid else 1,
                0 if strict_int else 1,
                0 if on_seg else 1,
                0 if cand2 in frame.points else 1,
                cand2,
            )
            w2_scored.append((rk2, cand2, fv, ex_id))
        if not w2_scored:
            return None
        w2_scored.sort(key=lambda item: item[0])
        _, w2_id, foot_vec, foot_existing_id = w2_scored[0]
        w2_vec = pts[w2_id]

        # Match an exact tip in plane1 orthogonal to edge at foot_vec (preferring given vertices like A' or D')
        for cand_id in sorted(w1_cands, key=lambda x: (0 if x in frame.points else 1, x)):
            cv = pts[cand_id]
            if _metric_dot(cv - foot_vec, ed, frame.chart_metric) == 0:
                tip1_id, tip1_vec = cand_id, cv
                break

        w1_ref = pts[w1_cands[0]]
        if tip1_vec is None:
            # Intersect p1 with plane through foot_vec perpendicular to ed under active chart_metric
            with M.using(frame.chart_metric):
                perp_cov = M.plane_covector(ed)
            ray1_dir = p1_val.normal.cross(perp_cov)
            if ray1_dir.is_zero():
                return None
            if _metric_dot(ray1_dir, w1_ref - foot_vec, frame.chart_metric) < 0:
                ray1_dir = ray1_dir.scale(Fraction(-1))
            # The ray ends where it leaves the named part of the plane (N ∈ SB); one that never meets it is as long as the other.
            corners = [pid for pid, pv in sorted(frame.points.items()) if p1_val.signed_eval(pv) == 0]
            hits = [
                (t, a, b) for a, b in itertools.combinations(corners, 2)
                if (t := _ray_hits_segment(foot_vec, ray1_dir, pts[a], pts[b])) is not None
            ]
            if hits:
                t_exit, on_a, on_b = max(hits)
                tip1_on = (on_a, on_b)
            elif swapped:
                return None
            elif (other := detect_dihedral_linear_angle_witness(frame, proof_graph, node, names, swapped=True)) is not None:
                return other  # dropping the perpendicular in the other plane first leaves both rays on the figure
            else:
                ratio_sq = _metric_norm_sq(w2_vec - foot_vec, frame.chart_metric) / _metric_norm_sq(ray1_dir, frame.chart_metric)
                t_exit = Fraction(math.sqrt(ratio_sq)).limit_denominator(10**6) or ratio_sq
            tip1_vec = foot_vec + ray1_dir.scale(t_exit)
            used_s = set(names.values()) | set(pts.keys())
            t1_s = next((ch for ch in "NHKPQRMUVW" if ch not in used_s), "N₁")
            tip1_id = f"dih_tip_{t1_s}"
            names[tip1_id] = t1_s

    d1 = tip1_vec - foot_vec
    d2 = w2_vec - foot_vec
    if _metric_dot(d1, ed, frame.chart_metric) != 0 or _metric_dot(d2, ed, frame.chart_metric) != 0:
        return None
    if _metric_dot(d1, w1_ref - foot_vec, frame.chart_metric) <= 0 or _metric_dot(d2, w2_vec - foot_vec, frame.chart_metric) <= 0:
        return None

    dot_rays = _metric_dot(d1, d2, frame.chart_metric)
    is_obtuse = dot_rays < 0
    foot_is_midpoint = False
    edge_seg_sym = _norm_disp(edge_id, names)
    for i_e, u_e in enumerate(on_edge):
        for w_e in on_edge[i_e + 1 :]:
            vu, vw = pts[u_e], pts[w_e]
            if vu != vw and vu + vw == foot_vec + foot_vec:
                foot_is_midpoint = True
                edge_seg_sym = f"{_norm_disp(u_e, names)}{_norm_disp(w_e, names)}"
                break
        if foot_is_midpoint:
            break
    edge_u_dir = ed
    for cand_e in on_edge:
        if pts[cand_e] != foot_vec:
            edge_u_dir = pts[cand_e] - foot_vec
            break

    # Verify exact geometric rationales for BOTH perpendicular rays (non-circular, Gram-verified)
    t1_sym_d = _norm_disp(tip1_id, names)
    t2_sym_d = _norm_disp(w2_id, names)
    pl2_sym_d = _norm_disp(p2_id, names)
    mid_pair_ids: tuple[str, str] | None = None
    if foot_is_midpoint:
        for i_e, u_e in enumerate(on_edge):
            for w_e in on_edge[i_e + 1 :]:
                vu, vw = pts[u_e], pts[w_e]
                if vu != vw and vu + vw == foot_vec + foot_vec:
                    mid_pair_ids = (u_e, w_e)
                    break
            if mid_pair_ids is not None:
                break

    def _is_vec_perp_plane(v_dir: E.Vec3, ref_pt: E.Vec3, plane_pts: list[str]) -> bool:
        if v_dir.is_zero():
            return False
        indep: list[E.Vec3] = []
        for pid_q in plane_pts:
            dv = pts[pid_q] - ref_pt
            if dv.is_zero():
                continue
            if not indep:
                indep.append(dv)
            elif not indep[0].cross(dv).is_zero():
                indep.append(dv)
                break
        return len(indep) == 2 and all(_metric_dot(v_dir, u_b, frame.chart_metric) == 0 for u_b in indep)

    ray2_reason = ""
    if mid_pair_ids is not None:
        u_m, w_m = mid_pair_ids
        du2 = _metric_norm_sq(pts[u_m] - w2_vec, frame.chart_metric)
        dw2 = _metric_norm_sq(pts[w_m] - w2_vec, frame.chart_metric)
        if du2 > 0 and du2 == dw2:
            duw = _metric_norm_sq(pts[w_m] - pts[u_m], frame.chart_metric)
            tri_lbl2 = f"{t2_sym_d}{_norm_disp(u_m, names)}{_norm_disp(w_m, names)}"
            kind2 = "đều" if duw == du2 else f"cân tại {t2_sym_d}"
            ray2_reason = f"Vì tam giác {tri_lbl2} {kind2} nên đường trung tuyến hạ từ {t2_sym_d} xuống {edge_seg_sym} đồng thời là đường cao."

    ray1_reason_kind = ""
    ray1_reason = ""
    p2_all_pts = [pid for pid, pv in pts.items() if p2_val.signed_eval(pv) == 0]
    if _is_vec_perp_plane(tip1_vec - w2_vec, w2_vec, p2_all_pts):
        ray1_reason_kind = "three_perp"
        ray1_reason = (
            f"Vì {t1_sym_d}{t2_sym_d} ⊥ {pl2_sym_d} và {{t2_m}} ⊥ {edge_seg_sym} trong {pl2_sym_d} "
            f"nên theo định lý ba đường vuông góc ta có {{t1_m}} ⊥ {edge_seg_sym}."
        )
    elif mid_pair_ids is not None:
        u_m, w_m = mid_pair_ids
        du1 = _metric_norm_sq(pts[u_m] - tip1_vec, frame.chart_metric)
        dw1 = _metric_norm_sq(pts[w_m] - tip1_vec, frame.chart_metric)
        if du1 > 0 and du1 == dw1:
            duw = _metric_norm_sq(pts[w_m] - pts[u_m], frame.chart_metric)
            tri_lbl1 = f"{t1_sym_d}{_norm_disp(u_m, names)}{_norm_disp(w_m, names)}"
            kind1 = "đều" if duw == du1 else f"cân tại {t1_sym_d}"
            ray1_reason_kind = "isosceles_median"
            ray1_reason = f"Vì tam giác {tri_lbl1} {kind1} và {{m_sym}} là trung điểm {edge_seg_sym} nên {{t1_m}} ⊥ {edge_seg_sym}."
    if not ray1_reason and frame.polyhedron is not None:
        # The edge is parallel to a side of a square or rectangle joining the two ray tips: Δ ∥ CD, AD ⊥ CD.
        vec_ids = {_coord_key(v): k for k, v in sorted(frame.points.items(), reverse=True)}
        for f in frame.polyhedron.faces:
            f_vecs = [frame.polyhedron.vertices[k] for k in f]
            if tip1_vec not in f_vecs or w2_vec not in f_vecs or _classify_polygon_face_vi(f_vecs, frame.chart_metric) not in ("hình vuông", "hình chữ nhật"):
                continue
            side = next((x for x in f_vecs if x != w2_vec and (x - w2_vec).cross(ed).is_zero()), None)
            if side is None or _coord_key(side) not in vec_ids or _metric_dot(tip1_vec - w2_vec, ed, frame.chart_metric) != 0:
                continue
            side_sym = "".join(sorted((t2_sym_d, _norm_disp(vec_ids[_coord_key(side)], names))))
            tips_sym = "".join(sorted((t1_sym_d, t2_sym_d)))
            ray1_reason_kind = "parallel_side"
            ray1_reason = (
                f"Vì {edge_seg_sym} ∥ {side_sym} và {tips_sym} ⊥ {side_sym} nên {edge_seg_sym} ⊥ {tips_sym}; kết hợp {{t2_m}} ⊥ {edge_seg_sym} "
                f"suy ra {edge_seg_sym} ⊥ ({tips_sym}{{m_sym}}), do đó {{t1_m}} ⊥ {edge_seg_sym}."
            )
            break

    return {
        "plane1_id": p1_id,
        "plane2_id": p2_id,
        "edge_id": edge_id,
        "plane1_sym": _norm_disp(p1_id, names),
        "plane2_sym": _norm_disp(p2_id, names),
        "edge_sym": _norm_disp(edge_id, names),
        "edge_seg_sym": edge_seg_sym,
        "foot_existing_id": foot_existing_id,
        "foot_is_midpoint": foot_is_midpoint,
        "foot_vec": foot_vec,
        "edge_u_dir": edge_u_dir,
        "ray1_tip_id": tip1_id,
        "ray1_tip_vec": tip1_vec,
        "ray1_sym": _norm_disp(tip1_id, names),
        "ray1_tip_on": tip1_on,
        "ray2_tip_id": w2_id,
        "ray2_tip_vec": w2_vec,
        "ray2_sym": _norm_disp(w2_id, names),
        "dot_rays": dot_rays,
        "is_obtuse": is_obtuse,
        "edge_dot_1_zero": True,
        "edge_dot_2_zero": True,
        "half_plane_1_pos": True,
        "half_plane_2_pos": True,
        "ray2_reason": ray2_reason,
        "ray1_reason": ray1_reason,
        "ray1_reason_kind": ray1_reason_kind,
    }


def build_plane_angle_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    goal_node: ConstructionNode,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Resolve exact two-ray perpendicular witness for `angle_plane_plane` / `dihedral_angle` without `construct_dihedral_linear_angle`."""
    ctx = goal_node.geometry_context or {}
    goal_kind = str(ctx.get("goal_kind") or "")
    if goal_kind not in ("angle_plane_plane", "dihedral_angle"):
        return None
    ops = ctx.get("operands") if isinstance(ctx.get("operands"), dict) else {}

    pts: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            pts[oid] = o.exact_value

    def _resolve_plane_obj(op_key: str) -> tuple[str, E.Plane3] | None:
        raw = ops.get(op_key)
        if isinstance(raw, str) and raw in proof_graph.objects and isinstance(proof_graph.objects[raw].exact_value, E.Plane3):
            return raw, proof_graph.objects[raw].exact_value
        if isinstance(raw, (list, tuple)) and len(raw) >= 3:
            pvecs = [pts.get(str(x)) for x in raw if str(x) in pts]
            if len(pvecs) >= 3:
                for oid_p, po in sorted(proof_graph.objects.items()):
                    if po.object_kind == "plane3" and isinstance(po.exact_value, E.Plane3):
                        if all(po.exact_value.signed_eval(v) == 0 for v in pvecs[:3]):
                            return oid_p, po.exact_value
        return None

    r1 = _resolve_plane_obj("plane1")
    r2 = _resolve_plane_obj("plane2")
    if r1 is None or r2 is None:
        return None
    p1_id, p1_val = r1
    p2_id, p2_val = r2

    # Find common intersection line in proof_graph / frame
    zero_v = E.Vec3(Fraction(0), Fraction(0), Fraction(0))
    edge_id: str | None = None
    edge_ln: E.Line3 | None = None
    for oid_l, lo in sorted(proof_graph.objects.items()):
        if lo.object_kind == "line3" and isinstance(lo.exact_value, E.Line3):
            lv = lo.exact_value
            if (
                p1_val.signed_eval(lv.point) == 0
                and p1_val.signed_eval(lv.point + lv.direction) == 0
                and p2_val.signed_eval(lv.point) == 0
                and p2_val.signed_eval(lv.point + lv.direction) == 0
            ):
                edge_id, edge_ln = oid_l, lv
                break
    if edge_id is None or edge_ln is None:
        return None

    ed = edge_ln.direction
    if _metric_norm_sq(ed, frame.chart_metric) <= 0:
        return None
    on_edge = [pid for pid, pv in sorted(pts.items()) if (pv - edge_ln.point).cross(ed) == zero_v]
    # Prefer given corner foot on edge that admits perpendicular rays in BOTH planes
    raw_op1 = [str(x) for x in (ops.get("plane1") or ()) if isinstance(ops.get("plane1"), (list, tuple))]
    raw_op2 = [str(x) for x in (ops.get("plane2") or ()) if isinstance(ops.get("plane2"), (list, tuple))]
    shared_op_pts = [x for x in on_edge if x in raw_op1 and x in raw_op2]
    ordered_feet = [*shared_op_pts, *(x for x in on_edge if x not in shared_op_pts)]

    for foot_id in ordered_feet:
        f_vec = pts[foot_id]
        # Candidate points in plane1 not on edge & orthogonal to edge at foot_id
        c1 = [
            pid for pid, pv in sorted(pts.items())
            if pid not in on_edge and p1_val.signed_eval(pv) == 0 and _metric_dot(pv - f_vec, ed, frame.chart_metric) == 0
        ]
        c2 = [
            pid for pid, pv in sorted(pts.items())
            if pid not in on_edge and p2_val.signed_eval(pv) == 0 and _metric_dot(pv - f_vec, ed, frame.chart_metric) == 0
        ]
        if not c1 or not c2:
            continue
        c1.sort(key=lambda x: (0 if x in raw_op1 else 1, 0 if x in frame.points else 1, x))
        c2.sort(key=lambda x: (0 if x in raw_op2 else 1, 0 if x in frame.points else 1, x))
        t1_id, t2_id = c1[0], c2[0]
        v1, v2 = pts[t1_id], pts[t2_id]
        d1, d2 = v1 - f_vec, v2 - f_vec
        if d1.is_zero() or d2.is_zero() or d1.cross(d2) == zero_v:
            continue
        dot_rays = _metric_dot(d1, d2, frame.chart_metric)
        is_obtuse = dot_rays < 0
        # Resolve canonical common plane containing foot_id, t1_id, t2_id (e.g. (ABCD) instead of (BAC))
        base_pl_id = next(
            (
                oid_pl for oid_pl, o_pl in sorted(proof_graph.objects.items(), key=lambda kv: (0 if kv[0].startswith("day_") else 1, kv[0]))
                if o_pl.object_kind == "plane3" and isinstance(o_pl.exact_value, E.Plane3)
                and o_pl.exact_value.signed_eval(f_vec) == 0
                and o_pl.exact_value.signed_eval(v1) == 0
                and o_pl.exact_value.signed_eval(v2) == 0
            ),
            None,
        )
        edge_u_dir = next((pts[ep] - f_vec for ep in on_edge if pts[ep] != f_vec), ed)
        f_s = _norm_disp(foot_id, names)
        t1_s = _norm_disp(t1_id, names)
        t2_s = _norm_disp(t2_id, names)
        pl1_s = _norm_disp(p1_id, names)
        pl2_s = _norm_disp(p2_id, names)
        edge_s = _norm_disp(edge_id, names)
        base_pl_s = _norm_disp(base_pl_id, names) if base_pl_id else ""
        ang_sym = f"∠{t1_s}{f_s}{t2_s}"
        edge_seg_lbl = next(
            (
                f"{f_s}{_norm_disp(ep, names)}"
                for ep in on_edge if ep != foot_id and _norm_disp(ep, names)
            ),
            edge_s,
        )
        # Keep edge direction notation matching problem/display label (e.g. `SA`)
        if f"{edge_s}" in (pl1_s, pl2_s) or len(edge_s) == 2:
            edge_lbl = edge_s
        else:
            edge_lbl = edge_seg_lbl

        if goal_kind == "angle_plane_plane":
            title = f"Tại {f_s} trên giao tuyến {edge_lbl}, xét hai tia {f_s}{t1_s} ⊂ {pl1_s} và {f_s}{t2_s} ⊂ {pl2_s} cùng vuông góc với {edge_lbl}, tạo góc phẳng nhị diện {ang_sym}."
            if is_obtuse:
                in_base = f" trong {base_pl_s}" if base_pl_s else ""
                sub = f"Vì {ang_sym} tù{in_base} nên góc giữa {pl1_s} và {pl2_s} là góc nhọn kề bù 180° − {ang_sym}."
                just = (
                    f"Vì {edge_lbl} ⊥ {base_pl_s or 'đáy'} tại {f_s} nên {f_s}{t1_s} ⊥ {edge_lbl} trong {pl1_s} và {f_s}{t2_s} ⊥ {edge_lbl} trong {pl2_s}. "
                    f"Góc phẳng nhị diện {ang_sym} là góc tù (> 90°), mà góc giữa hai mặt phẳng thuộc [0°, 90°] nên bằng 180° − {ang_sym}."
                )
            else:
                in_base = f" trong {base_pl_s}" if base_pl_s else ""
                edge_perp_base = bool(
                    base_pl_id
                    and _metric_dot(ed, d1, frame.chart_metric) == 0
                    and _metric_dot(ed, d2, frame.chart_metric) == 0
                )
                sub = f"{f_s}{t1_s} ⊥ {edge_lbl} và {f_s}{t2_s} ⊥ {edge_lbl} tại {f_s}{in_base} xác định góc giữa {pl1_s} và {pl2_s}."
                if edge_perp_base and base_pl_s:
                    just = (
                        f"Vì {edge_lbl} ⊥ {base_pl_s} tại {f_s} nên {f_s}{t1_s} ⊥ {edge_lbl} trong {pl1_s} và {f_s}{t2_s} ⊥ {edge_lbl} trong {pl2_s}; "
                        f"góc phẳng nhị diện không tù {ang_sym} bằng góc giữa hai mặt phẳng."
                    )
                else:
                    just = f"Trong {pl1_s} và {pl2_s}, {f_s}{t1_s} ⊥ {edge_lbl} và {f_s}{t2_s} ⊥ {edge_lbl} tại {f_s} tạo góc phẳng nhị diện không tù {ang_sym}, bằng góc giữa hai mặt phẳng."
        else:
            edge_brackets = f"[{t1_s}, {edge_lbl}, {t2_s}]"
            title = f"Tại {f_s} trên cạnh {edge_lbl}, xét hai tia {f_s}{t1_s} ⊂ {pl1_s} và {f_s}{t2_s} ⊂ {pl2_s} cùng vuông góc với {edge_lbl} tạo góc nhị diện {edge_brackets}."
            if is_obtuse:
                sub = f"Góc nhị diện {edge_brackets} có số đo bằng chính góc phẳng nhị diện tù {ang_sym}."
                just = (
                    f"Vì {f_s}{t1_s} ⊥ {edge_lbl} và {f_s}{t2_s} ⊥ {edge_lbl} tại {f_s}, góc phẳng nhị diện tương ứng là {ang_sym}. "
                    f"Khác với góc giữa hai mặt phẳng luôn trong [0°, 90°], góc nhị diện {edge_brackets} lấy trực tiếp số đo của góc {ang_sym} (dù {ang_sym} tù)."
                )
            else:
                sub = f"{f_s}{t1_s} ⊥ {edge_lbl} và {f_s}{t2_s} ⊥ {edge_lbl} xác định góc phẳng nhị diện {ang_sym}."
                just = f"Hai tia {f_s}{t1_s} ⊂ {pl1_s} và {f_s}{t2_s} ⊂ {pl2_s} cùng vuông góc giao tuyến {edge_lbl} tại {f_s} nên góc nhị diện {edge_brackets} bằng {ang_sym}."

        return {
            "goal_kind": goal_kind,
            "plane1_id": p1_id,
            "plane2_id": p2_id,
            "base_plane_id": base_pl_id,
            "edge_id": edge_id,
            "foot_id": foot_id,
            "foot_vec": f_vec,
            "edge_u_dir": edge_u_dir,
            "tip1_id": t1_id,
            "tip1_vec": v1,
            "tip2_id": t2_id,
            "tip2_vec": v2,
            "dot_rays": dot_rays,
            "is_obtuse": is_obtuse,
            "angle_sym": ang_sym,
            "learner_text": title,
            "pedagogical_subtitle": sub,
            "justification_text": just,
        }
    return None


def _resolve_line_from_operand(
    raw: Any,
    pts: dict[str, E.Vec3],
    proof_graph: ConstructionProofGraph,
    frame: InitialGeometryFrame,
) -> tuple[str | None, E.Line3 | None]:
    """Resolve a `(line_id, Line3)` pair from a goal operand (string ID or two-point tuple)."""
    if isinstance(raw, str):
        po = proof_graph.objects.get(raw)
        if po is not None and isinstance(po.exact_value, E.Line3):
            return raw, po.exact_value
        if raw in frame.lines and isinstance(frame.lines[raw], E.Line3):
            return raw, frame.lines[raw]
        seg = frame.segments.get(raw) or (po.exact_value if po is not None and isinstance(po.exact_value, E.Segment3) else None)
        if isinstance(seg, E.Segment3) and seg.point_a != seg.point_b:
            return raw, E.Line3.through(seg.point_a, seg.point_b)
    if isinstance(raw, (list, tuple)) and len(raw) >= 2:
        p0, p1 = pts.get(str(raw[0])), pts.get(str(raw[1]))
        if p0 is not None and p1 is not None and p0 != p1:
            ln_target = E.Line3.through(p0, p1)
            for oid_l, lo in sorted(proof_graph.objects.items()):
                if lo.object_kind == "line3" and isinstance(lo.exact_value, E.Line3):
                    lv = lo.exact_value
                    if lv.direction.cross(ln_target.direction).is_zero() and (lv.point - p0).cross(lv.direction).is_zero():
                        return oid_l, lv
            return f"ln_{raw[0]}_{raw[1]}", ln_target
    return None, None


def _resolve_plane_from_operand(
    raw: Any,
    pts: dict[str, E.Vec3],
    proof_graph: ConstructionProofGraph,
    frame: InitialGeometryFrame,
) -> tuple[str | None, E.Plane3 | None]:
    """Resolve a `(plane_id, Plane3)` pair from a goal operand (string ID or >=3 point tuple)."""
    if isinstance(raw, str):
        po = proof_graph.objects.get(raw)
        if po is not None and isinstance(po.exact_value, E.Plane3):
            return raw, po.exact_value
        if raw in frame.planes and isinstance(frame.planes[raw], E.Plane3):
            return raw, frame.planes[raw]
    if isinstance(raw, (list, tuple)) and len(raw) >= 3:
        pvecs = [pts.get(str(x)) for x in raw if str(x) in pts]
        if len(pvecs) >= 3:
            for oid_p, po in sorted(proof_graph.objects.items()):
                if po.object_kind == "plane3" and isinstance(po.exact_value, E.Plane3):
                    if all(po.exact_value.signed_eval(v) == 0 for v in pvecs[:3]):
                        return oid_p, po.exact_value
            for pid_f, pf in sorted(frame.planes.items()):
                if isinstance(pf, E.Plane3) and all(pf.signed_eval(v) == 0 for v in pvecs[:3]):
                    return pid_f, pf
    return None, None


def build_line_plane_angle_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    goal_node: ConstructionNode,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Resolve exact projection triangle `(V, E, H)` or degenerate witness for `angle_line_plane`."""
    ctx = goal_node.geometry_context or {}
    if str(ctx.get("goal_kind") or "") != "angle_line_plane":
        return None
    ops = ctx.get("operands") if isinstance(ctx.get("operands"), dict) else {}

    pts: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            pts[oid] = o.exact_value

    line_id, line_val = _resolve_line_from_operand(ops.get("line"), pts, proof_graph, frame)
    plane_id, plane_val = _resolve_plane_from_operand(ops.get("plane"), pts, proof_graph, frame)
    if not line_id or line_val is None or not plane_id or plane_val is None:
        return None

    zero_v = E.Vec3(Fraction(0), Fraction(0), Fraction(0))
    with M.using(frame.chart_metric):
        sin_sq = MS.sin_sq_line_plane(line_val, plane_val)

    raw_line_pts = [str(x) for x in (ops.get("line") or ()) if isinstance(ops.get("line"), (list, tuple))]
    if len(raw_line_pts) >= 2:
        line_lbl = f"{_norm_disp(raw_line_pts[0], names)}{_norm_disp(raw_line_pts[1], names)}"
    else:
        line_lbl = _norm_disp(line_id, names)
    plane_lbl = _norm_disp(plane_id, names)
    on_line_pts = [
        pid for pid, pv in sorted(pts.items())
        if (pv - line_val.point).cross(line_val.direction) == zero_v
    ]

    if sin_sq == 0:
        contained = plane_val.signed_eval(line_val.point) == 0
        rel_verb = "nằm trong" if contained else "song song với"
        return {
            "goal_kind": "angle_line_plane",
            "degenerate_kind": "parallel_0",
            "arc_expected": False,
            "line_id": line_id,
            "plane_id": plane_id,
            "vertex_id": on_line_pts[0] if on_line_pts else None,
            "tip1_id": on_line_pts[1] if len(on_line_pts) > 1 else None,
            "learner_text": f"Đường thẳng {line_lbl} {rel_verb} mặt phẳng {plane_lbl}.",
            "pedagogical_subtitle": f"Hình chiếu vuông góc của {line_lbl} lên {plane_lbl} cùng phương với {line_lbl}.",
            "justification_text": f"Do {line_lbl} {rel_verb} {plane_lbl} nên góc giữa {line_lbl} và {plane_lbl} đạt cực tiểu trùng nhau.",
        }

    meet_cands = [pid for pid in on_line_pts if plane_val.signed_eval(pts[pid]) == 0]
    if not meet_cands:
        return None
    meet_cands.sort(key=lambda x: (0 if x in raw_line_pts else 1, 0 if x in frame.points else 1, x))
    v_id = meet_cands[0]
    v_vec = pts[v_id]
    v_sym = _norm_disp(v_id, names)

    elevated_cands = [pid for pid in on_line_pts if pid != v_id]
    elevated_cands.sort(key=lambda x: (0 if x in raw_line_pts else 1, 0 if x in frame.points else 1, x))
    if not elevated_cands:
        return None

    if sin_sq == 1:
        e_id = elevated_cands[0]
        e_vec = pts[e_id]
        e_sym = _norm_disp(e_id, names)
        in_plane_all = [
            pid for pid, pv in sorted(pts.items())
            if pid != v_id and plane_val.signed_eval(pv) == 0
        ]
        in_plane_3: list[str] = [v_id]
        for cand_p in in_plane_all:
            if len(in_plane_3) == 1:
                if pts[cand_p] != v_vec:
                    in_plane_3.append(cand_p)
            elif len(in_plane_3) == 2:
                p0_v, p1_v, p2_v = pts[in_plane_3[0]], pts[in_plane_3[1]], pts[cand_p]
                if not (p1_v - p0_v).cross(p2_v - p0_v).is_zero():
                    in_plane_3.append(cand_p)
                    break
        return {
            "goal_kind": "angle_line_plane",
            "degenerate_kind": "perpendicular_90",
            "arc_expected": False,
            "line_id": line_id,
            "plane_id": plane_id,
            "plane_vertex_ids": in_plane_3 if len(in_plane_3) >= 3 else [],
            "vertex_id": v_id,
            "foot_id": v_id,
            "perp_foot_id": v_id,
            "tip1_id": e_id,
            "v_vec": v_vec,
            "e_vec": e_vec,
            "learner_text": f"Xác định {v_sym}{e_sym} ⊥ {plane_lbl} tại chân đường vuông góc {v_sym}.",
            "pedagogical_subtitle": f"Đường thẳng {line_lbl} vuông góc với mặt phẳng {plane_lbl} tại {v_sym}.",
            "justification_text": f"Vì {v_sym}{e_sym} vuông góc với {plane_lbl} tại {v_sym} nên góc giữa đường thẳng và mặt phẳng là góc vuông.",
        }

    # General (0°, 90°) case: locate elevated E on line and foot H = proj_plane(E) in existing points
    best_pair: tuple[int, str, str] | None = None
    in_plane_pts = [pid for pid, pv in sorted(pts.items()) if pid != v_id and plane_val.signed_eval(pv) == 0]
    with M.using(frame.chart_metric):
        for e_id in elevated_cands:
            ev = pts[e_id]
            for h_id in in_plane_pts:
                hv = pts[h_id]
                eh = ev - hv
                if eh.is_zero() or (hv - v_vec).is_zero():
                    continue
                if M.plane_covector(eh).cross(plane_val.normal) == zero_v:
                    rk = (0 if e_id in raw_line_pts else 1) + (0 if h_id in frame.points else 1)
                    if best_pair is None or rk < best_pair[0]:
                        best_pair = (rk, e_id, h_id)
    if best_pair is None:
        # Derive exact orthogonal projection foot H of elevated E onto plane when op.project_line_to_plane
        # emitted only a verified line3 without a materialized point3 foot (fail closed via exact Kernel).
        from app.simulation.geometry import kernel as K

        def _line_matches(a: E.Line3, b: E.Line3) -> bool:
            return (a.point - b.point).cross(a.direction) == zero_v and a.direction.cross(b.direction) == zero_v

        def _plane_matches(a: E.Plane3, b: E.Plane3) -> bool:
            return a.signed_eval(b.point) == 0 and a.normal.cross(b.normal) == zero_v

        for proj_node in proof_graph.nodes:
            if proj_node.verification_status != "VERIFIED" or proj_node.producing_operation_id != "op.project_line_to_plane":
                continue
            p_ctx = (proj_node.geometry_context or {}).get("inputs") or {}
            p_in_ids = list(proj_node.input_object_ids or ())
            in_ln_id = p_ctx.get("line") or (p_in_ids[0] if len(p_in_ids) > 0 else "")
            in_pl_id = p_ctx.get("plane") or (p_in_ids[1] if len(p_in_ids) > 1 else "")
            _, in_ln_val = _resolve_line_from_operand(in_ln_id, pts, proof_graph, frame)
            _, in_pl_val = _resolve_plane_from_operand(in_pl_id, pts, proof_graph, frame)
            if in_ln_val is None or in_pl_val is None:
                continue
            if not (_line_matches(in_ln_val, line_val) and _plane_matches(in_pl_val, plane_val)):
                continue
            proj_out_id = next(
                (r for r in (proj_node.object_refs or ()) if r in proof_graph.objects and proof_graph.objects[r].object_kind == "line3"),
                "",
            )
            proj_obj = proof_graph.objects.get(proj_out_id) if proj_out_id else None
            proj_ln = proj_obj.exact_value if proj_obj is not None else None
            if not isinstance(proj_ln, E.Line3):
                continue
            for cand_e_id in elevated_cands:
                cand_e_vec = pts[cand_e_id]
                with M.using(frame.chart_metric):
                    cand_h_vec = K.project_point_onto_plane(cand_e_vec, plane_val)
                    if (
                        plane_val.signed_eval(cand_h_vec) != 0
                        or (cand_h_vec - v_vec).is_zero()
                        or (cand_e_vec - cand_h_vec).is_zero()
                        or (cand_h_vec - proj_ln.point).cross(proj_ln.direction) != zero_v
                        or M.plane_covector(cand_e_vec - cand_h_vec).cross(plane_val.normal) != zero_v
                    ):
                        continue
                used_syms = (
                    {str(v).strip() for v in names.values() if v}
                    | set(frame.points.keys())
                    | set(pts.keys())
                )
                h_sym = next((c for c in ("H", "H'", "H1", "H2", "H3", "K1", "K2") if c not in used_syms), "H9")
                h_id_base = f"H_proj_{cand_e_id}"
                h_id = h_id_base
                idx_s = 1
                while h_id in pts:
                    h_id = f"{h_id_base}_{idx_s}"
                    idx_s += 1
                e_sym = _norm_disp(cand_e_id, names)
                ang_sym = f"∠{e_sym}{v_sym}{h_sym}"
                return {
                    "goal_kind": "angle_line_plane",
                    "degenerate_kind": None,
                    "arc_expected": True,
                    "line_id": line_id,
                    "plane_id": plane_id,
                    "vertex_id": v_id,
                    "apex_id": v_id,
                    "foot_id": v_id,
                    "perp_foot_id": h_id,
                    "tip1_id": cand_e_id,
                    "tip2_id": h_id,
                    "v_vec": v_vec,
                    "e_vec": cand_e_vec,
                    "h_vec": cand_h_vec,
                    "is_obtuse": False,
                    "angle_sym": ang_sym,
                    "derived_foot_needed": True,
                    "derived_foot_id": h_id,
                    "derived_foot_label": h_sym,
                    "derived_foot_vec": cand_h_vec,
                    "supporting_projection_node_id": proj_node.node_id,
                    "supporting_proj_line_id": proj_out_id,
                    "learner_text": f"Xác định góc giữa {line_lbl} và {plane_lbl} là góc {ang_sym}.",
                    "pedagogical_subtitle": f"{v_sym}{h_sym} là hình chiếu vuông góc của {v_sym}{e_sym} lên {plane_lbl} (vì {e_sym}{h_sym} ⊥ {plane_lbl} tại {h_sym}).",
                    "justification_text": f"Vì {v_sym} = {line_lbl} ∩ {plane_lbl} và {e_sym}{h_sym} ⊥ {plane_lbl} tại {h_sym} nên {v_sym}{h_sym} là hình chiếu của {v_sym}{e_sym} trên {plane_lbl}; suy ra góc ({line_lbl}, {plane_lbl}) = {ang_sym}.",
                }
        return None
    _, e_id, h_id = best_pair
    e_vec = pts[e_id]
    h_vec = pts[h_id]
    e_sym = _norm_disp(e_id, names)
    h_sym = _norm_disp(h_id, names)
    ang_sym = f"∠{e_sym}{v_sym}{h_sym}"

    return {
        "goal_kind": "angle_line_plane",
        "degenerate_kind": None,
        "arc_expected": True,
        "line_id": line_id,
        "plane_id": plane_id,
        "vertex_id": v_id,
        "apex_id": v_id,
        "foot_id": v_id,
        "perp_foot_id": h_id,
        "tip1_id": e_id,
        "tip2_id": h_id,
        "v_vec": v_vec,
        "e_vec": e_vec,
        "h_vec": h_vec,
        "is_obtuse": False,
        "angle_sym": ang_sym,
        "learner_text": f"Xác định góc giữa {line_lbl} và {plane_lbl} là góc {ang_sym}.",
        "pedagogical_subtitle": f"{v_sym}{h_sym} là hình chiếu vuông góc của {v_sym}{e_sym} lên {plane_lbl} (vì {e_sym}{h_sym} ⊥ {plane_lbl} tại {h_sym}).",
        "justification_text": f"Vì {v_sym} = {line_lbl} ∩ {plane_lbl} và {e_sym}{h_sym} ⊥ {plane_lbl} tại {h_sym} nên {v_sym}{h_sym} là hình chiếu của {v_sym}{e_sym} trên {plane_lbl}; suy ra góc ({line_lbl}, {plane_lbl}) = {ang_sym}.",
    }


def build_line_line_angle_witness(
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph,
    goal_node: ConstructionNode,
    names: dict[str, str],
) -> dict[str, Any] | None:
    """Resolve exact vertex + finite two-ray witness for `angle_lines` / `angle_line_line` when constructed."""
    ctx = goal_node.geometry_context or {}
    gk = str(ctx.get("goal_kind") or "")
    if gk not in ("angle_lines", "angle_line_line"):
        return None
    ops = ctx.get("operands") if isinstance(ctx.get("operands"), dict) else {}

    pts: dict[str, E.Vec3] = dict(frame.points)
    for oid, o in proof_graph.objects.items():
        if o.object_kind == "point3" and isinstance(o.exact_value, E.Vec3):
            pts[oid] = o.exact_value

    l1_id, l1_val = _resolve_line_from_operand(ops.get("line1"), pts, proof_graph, frame)
    l2_id, l2_val = _resolve_line_from_operand(ops.get("line2"), pts, proof_graph, frame)
    if not l1_id or l1_val is None or not l2_id or l2_val is None:
        return None

    def _lbl_line(lid: str, raw: Any) -> str:
        if isinstance(raw, (list, tuple)) and len(raw) >= 2:
            return f"{_norm_disp(str(raw[0]), names)}{_norm_disp(str(raw[1]), names)}"
        return _norm_disp(lid, names)

    l1_lbl = _lbl_line(l1_id, ops.get("line1"))
    l2_lbl = _lbl_line(l2_id, ops.get("line2"))
    zero_v = E.Vec3(Fraction(0), Fraction(0), Fraction(0))

    if l1_val.direction.cross(l2_val.direction) == zero_v:
        return {
            "goal_kind": gk,
            "degenerate_kind": "parallel_0",
            "arc_expected": False,
            "line1_id": l1_id,
            "line2_id": l2_id,
            "learner_text": f"Hai đường thẳng {l1_lbl} và {l2_lbl} song song hoặc trùng nhau.",
            "pedagogical_subtitle": f"{l1_lbl} ∥ {l2_lbl} nên chúng tạo với nhau hướng song song.",
            "justification_text": f"Vì {l1_lbl} và {l2_lbl} cùng phương trong không gian nên góc giữa hai đường thẳng triệt tiêu.",
        }

    # Build candidate active lines including parallel translations created in proof_graph
    par_cands1 = [(l1_id, l1_val)]
    par_cands2 = [(l2_id, l2_val)]
    for oid_l, lo in sorted(proof_graph.objects.items()):
        if lo.object_kind == "line3" and isinstance(lo.exact_value, E.Line3) and oid_l not in (l1_id, l2_id):
            lv = lo.exact_value
            if lv.direction.cross(l1_val.direction) == zero_v:
                par_cands1.append((oid_l, lv))
            elif lv.direction.cross(l2_val.direction) == zero_v:
                par_cands2.append((oid_l, lv))

    def _on(ln: E.Line3, skip: str) -> list[str]:
        """The points of the line, those of the given figure first: the angle is ∠SBA, not ∠HBA."""
        by_age = sorted(pts.items(), key=lambda kv: (kv[0] not in frame.points, kv[0]))
        return [pid for pid, pv in by_age if pid != skip and (pv - ln.point).cross(ln.direction) == zero_v]

    meets = [
        (la_id, la, lb_id, lb, v_id)
        for la_id, la in par_cands1 for lb_id, lb in par_cands2
        if (lb.point - la.point).dot(la.direction.cross(lb.direction)) == 0
        for v_id in [p for p in _on(la, "") if (pts[p] - lb.point).cross(lb.direction) == zero_v][:1]
    ]
    # Sides that already join known points come first; a freshly drawn parallel needs a second point to show its side.
    meets.sort(key=lambda m: not (_on(m[1], m[4]) and _on(m[3], m[4])))
    for la_id, la, lb_id, lb, v_id in meets:
        v_vec = pts[v_id]
        c1, c2 = _on(la, v_id), _on(lb, v_id)
        derived_tip: dict[str, Any] = {}
        if not c1 or not c2:
            bare_id, src_ln, raw_src, seen_tips = (
                (la_id, l1_val, ops.get("line1"), c2) if not c1 else (lb_id, l2_val, ops.get("line2"), c1)
            )
            src = [str(x) for x in raw_src] if isinstance(raw_src, (list, tuple)) else _on(src_ln, "")
            if not seen_tips or len(src) < 2 or src[0] not in pts or src[1] not in pts:
                continue
            # Fourth vertex of the parallelogram on the asked segment, turned to the acute side.
            q0, q1 = src[0], src[1]
            side = _metric_dot(pts[q1] - pts[q0], pts[seen_tips[0]] - v_vec, frame.chart_metric)
            if side == 0:  # a right angle either way: end the ray on the side that stretches the figure less
                def _reach(a: str, b: str) -> Fraction:
                    end = v_vec + (pts[b] - pts[a])
                    return max(_metric_norm_sq(end - p, frame.chart_metric) for p in frame.points.values())
                side = _reach(q1, q0) - _reach(q0, q1)
            if side < 0:
                q0, q1 = q1, q0
            used_syms = {str(x).strip() for x in names.values() if x} | set(pts)
            tip_id = f"T_par_{bare_id}"
            derived_tip = {
                "id": tip_id,
                "label": next((c for c in ("E", "F", "K", "T", "N", "E1") if c not in used_syms), "E2"),
                "vec": v_vec + (pts[q1] - pts[q0]),
                "translate_ids": [v_id, q0, q1],
                "line_id": bare_id,
            }
            pts = {**pts, tip_id: derived_tip["vec"]}
            names = {**names, tip_id: derived_tip["label"]}
            c1, c2 = c1 or [tip_id], c2 or [tip_id]
        # Prefer acute or orthogonal ray pair if available
        best_t: tuple[int, str, str] | None = None
        for t1 in c1:
            for t2 in c2:
                d_val = _metric_dot(pts[t1] - v_vec, pts[t2] - v_vec, frame.chart_metric)
                rk = 0 if d_val >= 0 else 1
                if best_t is None or rk < best_t[0]:
                    best_t = (rk, t1, t2)
        assert best_t is not None
        _, t1_id, t2_id = best_t
        t1_vec, t2_vec = pts[t1_id], pts[t2_id]
        dot_rays = _metric_dot(t1_vec - v_vec, t2_vec - v_vec, frame.chart_metric)
        is_perp = dot_rays == 0
        is_obtuse = dot_rays < 0
        v_s, t1_s, t2_s = _norm_disp(v_id, names), _norm_disp(t1_id, names), _norm_disp(t2_id, names)
        ang_sym = f"∠{t1_s}{v_s}{t2_s}"
        par_note = ""
        if la_id != l1_id:
            par_note = f" (do {v_s}{t1_s} ∥ {l1_lbl})"
        elif lb_id != l2_id:
            par_note = f" (do {v_s}{t2_s} ∥ {l2_lbl})"
        lead = (
            f"Lấy {derived_tip['label']} trên {_norm_disp(str(derived_tip['line_id']), names)} sao cho "
            f"{v_s}{derived_tip['label']}{''.join(_norm_disp(p, names) for p in reversed(derived_tip['translate_ids'][1:]))} là hình bình hành. "
            if derived_tip else ""
        )
        par_id, src_lbl, other_lbl = (la_id, l1_lbl, l2_lbl) if la_id != l1_id else (lb_id, l2_lbl, l1_lbl)
        par_s = _norm_disp(par_id, names)
        par_reason = (
            {"parallel_line_id": par_id,
             "parallel_reason": f"{par_s} ∥ {src_lbl} nên góc giữa {l1_lbl} và {l2_lbl} bằng góc giữa {par_s} và {other_lbl}."}
            if par_note else {}
        )
        if par_note:  # the ray and the asked line it stands for, for the figure to mark them parallel
            tip_p, asked_ln, asked_raw = (t1_id, l1_val, ops.get("line1")) if la_id != l1_id else (t2_id, l2_val, ops.get("line2"))
            asked_pts = [str(x) for x in asked_raw] if isinstance(asked_raw, (list, tuple)) else _on(asked_ln, "")
            if len(asked_pts) >= 2:
                par_reason["parallel_segments"] = [[v_id, tip_p], asked_pts[:2]]
        if is_perp:
            return {
                **par_reason,
                "goal_kind": gk,
                "degenerate_kind": "perpendicular_90",
                "arc_expected": False,
                "asked_line_ids": (l1_id, l2_id),
                "line1_id": la_id,
                "line2_id": lb_id,
                "vertex_id": v_id,
                "apex_id": v_id,
                "foot_id": v_id,
                "tip1_id": t1_id,
                "tip2_id": t2_id,
                "v_vec": v_vec,
                "t1_vec": t1_vec,
                "t2_vec": t2_vec,
                "is_obtuse": False,
                "angle_sym": ang_sym,
                **({"derived_tip": derived_tip} if derived_tip else {}),
                "learner_text": f"{lead}Góc giữa {l1_lbl} và {l2_lbl} là góc vuông {ang_sym} tại {v_s}{par_note}.",
                "pedagogical_subtitle": f"{v_s}{t1_s} ⊥ {v_s}{t2_s} tại {v_s} nên {l1_lbl} ⊥ {l2_lbl}.",
                "justification_text": f"Vì {v_s}{t1_s} ⊥ {v_s}{t2_s} tại {v_s}{par_note} nên hai đường thẳng {l1_lbl} và {l2_lbl} vuông góc với nhau.",
            }
        sub_txt = (
            f"Góc nhọn giữa hai đường thẳng {l1_lbl} và {l2_lbl} là góc kề bù 180° − {ang_sym}{par_note}."
            if is_obtuse
            else f"Hai tia {v_s}{t1_s} và {v_s}{t2_s} cắt nhau tại {v_s}{par_note}, tạo góc nhọn {ang_sym}."
        )
        just_txt = (
            f"Vì hai tia {v_s}{t1_s} và {v_s}{t2_s} cắt nhau tại {v_s}{par_note} và tạo góc {ang_sym}, "
            + ("nên góc giữa hai đường thẳng luôn nằm trong khoảng góc nhọn bằng góc kề bù với nó." if is_obtuse else f"nên góc giữa {l1_lbl} và {l2_lbl} là {ang_sym}.")
        )
        return {
            **par_reason,
            "goal_kind": gk,
            "degenerate_kind": None,
            "arc_expected": True,
            "line1_id": la_id,
            "line2_id": lb_id,
            "vertex_id": v_id,
            "apex_id": v_id,
            "foot_id": v_id,
            "tip1_id": t1_id,
            "tip2_id": t2_id,
            "v_vec": v_vec,
            "t1_vec": t1_vec,
            "t2_vec": t2_vec,
            "is_obtuse": is_obtuse,
            "angle_sym": ang_sym,
            **({"derived_tip": derived_tip} if derived_tip else {}),
            "learner_text": f"{lead}Xác định góc giữa {l1_lbl} và {l2_lbl} qua góc {ang_sym} tại {v_s}{par_note}.",
            "pedagogical_subtitle": sub_txt,
            "justification_text": just_txt,
        }
    return None


_VN_STOPWORDS = frozenset({
    "là", "của", "và", "với", "trên", "trong", "tại", "từ", "đến", "tới", "qua", "cho", "theo",
    "để", "nhằm", "vì", "do", "nên", "một", "hai", "ba", "các", "những", "đã", "được", "này",
    "đó", "cùng", "đoạn", "thẳng", "điểm", "mặt", "phẳng", "đường", "hình", "khối", "góc",
    "dựng", "vẽ", "kẻ", "hạ", "nối", "lấy", "gọi", "xác", "định", "tìm", "đặt", "hoàn", "thiện",
})

_SUBTITLE_FILLER_RE = re.compile(
    r"(?:phục\s+vụ\s+(?:các\s+)?(?:bước|phép)\s+dựng\s+tiếp\s+theo|"
    r"làm\s+mặt\s+phẳng\s+(?:chuẩn|gốc)\s+để\s+dựng\s+hình|"
    r"làm\s+điểm\s+tựa\s+cho\s+phép\s+dựng|"
    r"để\s+thực\s+hiện\s+bước\s+tiếp\s+theo|"
    r"làm\s+yếu\s+tố\s+tựa\s+để\s+thực\s+hiện|"
    r"để\s+tạo\s+trực\s+tiếp\s+cho\s+bước|"
    r"làm\s+chuẩn\s+cho\s+hình\s+tròn\s+xoay|"
    r"tạo\s+thành\s+thiết\s+diện\s+xác\s+định|"
    r"khép\s+kín\s+các\s+mặt\s+bên\s+của|"
    r"nối\s+hai\s+điểm\s+thuộc\s+thiết\s+diện\s+cùng\s+nằm\s+trên\s+mặt|"
    r"đưa\s+các\s+yếu\s+tố\s+còn\s+lại\s+từ\s+giả\s+thiết\s+đề\s+bài\s+vào\s+mô\s+hình|"
    r"mặt\s+phẳng\s+cắt\s+giao\s+với\s+khối\s+tròn\s+xoay)",
    re.IGNORECASE | re.UNICODE,
)

_JUSTIFICATION_THEOREM_RE = re.compile(
    r"(?:vì|do|suy\s+ra|định\s+lý|tính\s+chất|cách\s+đều|vuông\s+góc|song\s+song|"
    r"đồng\s+dạng|pitago|pythagore|kề\s+bù|nhị\s+diện|trung\s+trực|giao\s+tuyến|⊥|∥|∠|90°|180°)",
    re.IGNORECASE | re.UNICODE,
)

_RELATION_SIGNALS_RE = re.compile(r"(?:⊥|∥|∠|=|∈|⊂|nhị\s+diện|kề\s+bù|đồng\s+dạng|Pitago|Pythagore|trung\s+trực|vuông\s+góc|song\s+song|cách\s+đều)", re.IGNORECASE | re.UNICODE)


_PUNCT_TO_SPACE = str.maketrans({ch: " " for ch in ".,;:!?\"'«»()[]{}"})


def _content_tokens_vi(text: str) -> set[str]:
    cleaned = (text or "").translate(_PUNCT_TO_SPACE)
    toks = cleaned.split()
    out: set[str] = set()
    for t in toks:
        tl = t.lower()
        if tl in _VN_STOPWORDS:
            continue
        out.add(tl)
    return out


def _canonicalize_relation_signals(text: str) -> set[str]:
    out: set[str] = set()
    for raw in _RELATION_SIGNALS_RE.findall(text or ""):
        low = " ".join(raw.lower().split())
        if low in ("⊥", "vuông góc"):
            out.add("⊥")
        elif low in ("∥", "song song"):
            out.add("∥")
        elif low in ("=", "bằng"):
            out.add("=")
        elif low in ("∈", "thuộc"):
            out.add("∈")
        elif low in ("⊂",):
            out.add("⊂")
        else:
            out.add(low)
    return out


def _canonicalize_paraphrase_text(text: str) -> str:
    s = " ".join((text or "").split())
    s = re.sub(r"\bvuông\s+góc\b", " ⊥ ", s, flags=re.IGNORECASE | re.UNICODE)
    s = re.sub(r"\bsong\s+song\b", " ∥ ", s, flags=re.IGNORECASE | re.UNICODE)
    s = re.sub(r"\bthuộc\b", " ∈ ", s, flags=re.IGNORECASE | re.UNICODE)
    return s


def are_texts_paraphrase_or_duplicate(a: str | None, b: str | None) -> bool:
    """Return True if `b` merely restates or paraphrases `a` without adding geometric relations."""
    sa = " ".join((a or "").split()).strip().rstrip(".")
    sb = " ".join((b or "").split()).strip().rstrip(".")
    if not sb:
        return False
    if not sa or sa.lower() == sb.lower():
        return sa.lower() == sb.lower()
    if sb.lower() in sa.lower():
        if not _RELATION_SIGNALS_RE.search(sb):
            return True
    elif len(sa) >= 16 and sa.lower() in sb.lower():
        extra_tail = sb[len(sa) :] if sb.lower().startswith(sa.lower()) else sb
        extra_toks = _content_tokens_vi(_canonicalize_paraphrase_text(extra_tail)) - _content_tokens_vi(_canonicalize_paraphrase_text(sa))
        new_tail_rels = _canonicalize_relation_signals(extra_tail) - _canonicalize_relation_signals(sa)
        if not new_tail_rels and len(extra_toks) < 4 and ";" not in extra_tail:
            return True
    ta = _content_tokens_vi(_canonicalize_paraphrase_text(sa))
    tb = _content_tokens_vi(_canonicalize_paraphrase_text(sb))
    if not tb:
        return True
    if tb <= ta:
        return True
    inter = len(ta & tb)
    union = len(ta | tb)
    jacc = inter / union if union else 0.0
    contain_b = inter / len(tb)
    new_rels = _canonicalize_relation_signals(sb) - _canonicalize_relation_signals(sa)
    if (jacc >= 0.70 or contain_b >= 0.85) and not new_rels:
        return True
    return False


def normalize_three_tier_step_copy(
    title: str | None,
    subtitle: str | None,
    justification: str | None,
) -> tuple[str, str | None, str | None]:
    """Enforce Generalized 3-Tier Construction Language Policy across Cấp 1 / Cấp 2 / Cấp 3."""
    t = re.sub(
        r"\s*(?:làm yếu tố tựa để thực hiện|phục vụ (?:các )?(?:bước|phép) dựng (?:tiếp theo|sau)|để tạo trực tiếp cho bước)[^.]*\.?",
        ".",
        " ".join(str(title or "").split()),
        flags=re.IGNORECASE | re.UNICODE,
    ).strip()
    t = re.sub(r"\.\.+", ".", t)
    sub = " ".join(str(subtitle or "").split()).strip() or None
    if sub is not None:
        if _SUBTITLE_FILLER_RE.search(sub) or are_texts_paraphrase_or_duplicate(t, sub):
            sub = None
    just = " ".join(str(justification or "").split()).strip() or None
    if just is not None:
        if (
            _SUBTITLE_FILLER_RE.search(just)
            or are_texts_paraphrase_or_duplicate(t, just)
            or (sub is not None and are_texts_paraphrase_or_duplicate(sub, just))
            or len(just) < 16
            or not _JUSTIFICATION_THEOREM_RE.search(just)
        ):
            just = None
    return t, sub, just


_NAMED_PT = r"[A-Z](?:['′]|[₀-₉])*"
_PERP_CLAIM_RE = re.compile(rf"({_NAMED_PT})({_NAMED_PT}) ⊥ (?:\(((?:{_NAMED_PT}){{3,}})\)|({_NAMED_PT})({_NAMED_PT})(?!{_NAMED_PT}))")
_COMMON_PERP_RE = re.compile(rf"^Xác định đoạn vuông góc chung ({_NAMED_PT})({_NAMED_PT}) của ({_NAMED_PT})({_NAMED_PT}) và ({_NAMED_PT})({_NAMED_PT})\.")
_TWO_LINES_RE = re.compile(rf"hai đường(?: thẳng)? cắt nhau ({_NAMED_PT})({_NAMED_PT}) và ({_NAMED_PT})({_NAMED_PT})(?!{_NAMED_PT})")
_RIGHT_ANGLE_ONLY_RE = re.compile(rf"^(?:{_NAMED_PT}){{2}} ⊥ (?:{_NAMED_PT}){{2}} tại {_NAMED_PT} nên ((?:{_NAMED_PT}){{2}} ⊥ (?:{_NAMED_PT}){{2}})\.$")
_ARGUED_RE = re.compile(r"ba đường vuông góc|tam giác|vuông góc với (?:đáy|\()|⊂")
_REASONED_RE = re.compile(r"\bnên\b|\bvì\b|\bdo đó\b", re.IGNORECASE)


def explain_joined_perpendiculars(frame: InitialGeometryFrame, scene3d: dict[str, Any]) -> None:
    """Say why a perpendicular holds when a step only joins two points already there ("Nối AM ⊥ (SBC)").

    A segment dropped or erected is perpendicular by construction and needs no reason. Every reason is checked on the
    exact coordinates and rests only on the right angles of the base, the height, an isosceles triangle, or what an
    earlier step has established; where none of these is enough, or the step's own justification argues it, nothing changes.
    """
    objs = {str(o["id"]): o for o in scene3d["objects"]}
    spelt = {i: str(o.get("notation") or i) for i, o in objs.items()}
    bases = [(k, pl) for k, pl in sorted(frame.planes.items()) if k.startswith("day_") and isinstance(pl, E.Plane3)]
    corners = {spelt.get(k, k) for k in frame.points}
    at: dict[str, E.Vec3] = {}
    drawn: dict[frozenset[str], str] = {}
    said: list[tuple[tuple[str, ...], tuple[str, ...]]] = []  # (line, line or plane) established by an earlier step

    def d(a: tuple[str, ...]) -> E.Vec3:
        return at[a[1]] - at[a[0]]

    def seg(a: str, b: str) -> str:
        return drawn.get(frozenset((a, b))) or a + b

    def within(line: tuple[str, ...], plane: tuple[str, ...]) -> bool:
        n = (at[plane[1]] - at[plane[0]]).cross(at[plane[2]] - at[plane[0]])
        return all(n.dot(at[p] - at[plane[0]]) == 0 for p in line)

    def fact(m: tuple[str, ...], ln: tuple[str, ...]) -> str | None:
        """A right angle that needs no argument here: of the base, of the height, or of an earlier step."""
        if M.dot(d(m), d(ln)) != 0:
            return None
        for one, other in ((m, ln), (ln, m)):
            # The height is a fact of the figure; a foot dropped later is what is being argued, not a reason for it.
            if not {*one} <= corners and not any(len(t) > 2 and d(line).cross(d(one)).is_zero() for line, t in said):
                continue
            for k, pl in bases:
                if M.plane_covector(d(one)).cross(pl.normal).is_zero() and pl.normal.dot(d(other)) == 0:
                    base = next((b for b, q in bases if all(q.signed_eval(at[x]) == 0 for x in other)), k)
                    return f"{seg(*one)} ⊥ ({base[4:]}) nên {seg(*one)} ⊥ {seg(*other)}"
        for one, other in ((m, ln), (ln, m)):
            if any(len(t) == 2 and d(line).cross(d(one)).is_zero() and d(t).cross(d(other)).is_zero() for line, t in said):
                return f"{seg(*m)} ⊥ {seg(*ln)}"
        for one, other in ((m, ln), (ln, m)):
            for line, tgt in reversed(said):
                if len(tgt) > 2 and d(line).cross(d(one)).is_zero() and within(other, tgt):
                    return f"{seg(*line)} ⊥ ({''.join(tgt)}) nên {seg(*line)} ⊥ {seg(*other)}"
        if {*m, *ln} <= corners and any(all(pl.signed_eval(at[p]) == 0 for p in (*m, *ln)) for _k, pl in bases):
            return f"{seg(*m)} ⊥ {seg(*ln)}"
        return None

    def why(m: tuple[str, ...], ln: tuple[str, ...], claimed: tuple[str, ...] = ()) -> str | None:
        """Why m ⊥ ln, without leaning on the plane `claimed` to be perpendicular to m."""
        if d(m).is_zero() or d(ln).is_zero() or M.dot(d(m), d(ln)) != 0:
            return None
        known = fact(m, ln)
        if known is not None:
            return known

        def spans(e: tuple[str, ...]) -> list[tuple[str, ...]]:
            return [e, *(x for x in sorted(tuple(sorted(s)) for s in drawn) if {*x} & {*e} and {*x} != {*e} and d(x).cross(d(e)).is_zero())]

        for (p, f), (u, v) in ((pf, uv) for one, other in ((m, ln), (ln, m)) for pf in (one, one[::-1]) for uv in spans(other)):
            pu, pv = at[u] - at[p], at[v] - at[p]
            if (at[u] - at[f] + at[v] - at[f]).is_zero() and M.dot(pu, pu) == M.dot(pv, pv) and {frozenset((p, u)), frozenset((p, v))} <= drawn.keys():
                return f"{seg(p, u)} = {seg(p, v)} và {f} là trung điểm của {seg(u, v)} nên {seg(p, f)} ⊥ {seg(u, v)}"
        for one, other in ((m, ln), (ln, m)):
            legs = [e for e in (tuple(sorted(x)) for x in drawn) if not d(e).is_zero() and M.dot(d(one), d(e)) == 0]
            best = None
            for a, b in ((a, b) for i, a in enumerate(legs) for b in legs[i + 1:] if len({*a, *b}) == 3):
                x = next(iter({*a} & {*b}))
                tri = (next(p for p in a if p != x), x, next(p for p in b if p != x))
                if d(a).cross(d(b)).is_zero() or not within(other, tri) or (claimed and within(tri, claimed)) or fact(one, a) is None or fact(one, b) is None:
                    continue
                rank = (-len({*other} & {*tri}), tri)
                if best is None or rank < best[0]:
                    best = (rank, a, b, "".join(tri))
            if best is not None:
                s1, s2, s3, s4 = seg(*one), seg(*best[1]), seg(*best[2]), seg(*other)
                return f"{s1} ⊥ {s2}, {s1} ⊥ {s3} nên {s1} ⊥ ({best[3]}), do đó {s1} ⊥ {s4}"
            for e in ((a, b) for a in sorted(at) for b in sorted(at) if a < b and (frozenset((a, b)) in drawn or {a, b} <= corners)):
                if not set(e) & set(other) and d(e).cross(d(other)).is_zero() and fact(one, e) is not None:
                    return f"{seg(*other)} ∥ {seg(*e)}, {seg(*one)} ⊥ {seg(*e)} nên {seg(*one)} ⊥ {seg(*other)}"
        return None

    def why_plane(m: tuple[str, ...], plane: tuple[str, ...]) -> str | None:
        n = (at[plane[1]] - at[plane[0]]).cross(at[plane[2]] - at[plane[0]])
        if any(pl.normal.cross(n).is_zero() for _k, pl in bases) or any(len(t) > 2 and {*t} == {*plane} and d(ln).cross(d(m)).is_zero() for ln, t in said):
            return f"{seg(*m)} ⊥ ({''.join(plane)})"
        found: list[tuple[tuple[str, ...], str]] = []
        flat = [p for p in sorted(at) if within((p,), plane)]
        pairs = [(a, b) for i, a in enumerate(flat) for b in flat[i + 1:]]
        pairs.sort(key=lambda e: (frozenset(e) not in drawn, len({*e} & {*plane}) < 2, e))
        for e in (*(e for e in pairs if frozenset(e) in drawn and not d(e).is_zero() and fact(m, e) is not None), *pairs):
            if not d(e).is_zero() and all(not d(e).cross(d(o)).is_zero() for o, _t in found):
                text = why(m, e, plane)
                if text is not None:
                    found.append((e, text))
                    if len(found) == 2:
                        return f"{found[0][1]}; {found[1][1]}. Suy ra {seg(*m)} ⊥ ({''.join(plane)})"
        return None

    with M.using(frame.chart_metric):
        for st in scene3d["formation"]["steps"]:
            at.clear()
            drawn.clear()
            for oid in (*(st.get("visible_ids") or ()), *(st.get("created_ids") or ())):
                o = objs.get(str(oid)) or {}
                if o.get("type") == "point3" and o.get("xyz") and not any(isinstance(c, dict) for c in o["xyz"]):
                    at[spelt[str(oid)]] = E.Vec3(*(Fraction(str(c)) for c in o["xyz"]))
            for oid in (*(st.get("visible_ids") or ()), *(st.get("created_ids") or ())):
                o = objs.get(str(oid)) or {}
                ends = [spelt.get(str(e), str(e)) for e in o.get("endpoint_ids") or ()]
                if o.get("type") == "line3":
                    ends = re.findall(_NAMED_PT, str(o.get("notation") or ""))
                if len(ends) == 2 and ends[0] != ends[1] and {*ends} <= at.keys():
                    drawn.setdefault(frozenset(ends), str(o.get("notation") or "".join(ends)))
            title, sub = str(st.get("learner_text") or ""), str(st.get("pedagogical_subtitle") or "")

            def claims(text: str) -> list[tuple[tuple[str, ...], tuple[str, ...]]]:
                got = [((a, b), tuple(re.findall(_NAMED_PT, pl)) if pl else (u, v)) for a, b, pl, u, v in _PERP_CLAIM_RE.findall(text)]
                return [(m, t) for m, t in got if {*m, *t} <= at.keys()]

            for m, _t in claims(title):
                drawn[frozenset(m)] = "".join(m)
            made = re.search(r"\b(?:[Hh]ạ|[Kk]ẻ|[Dd]ựng)\b", title) and "trung điểm" not in title
            head, _sep, tail = title.partition("suy ra")
            if made:
                said.extend(claims(head))
            claimed: tuple[str, ...] = ()
            common, two, loop = _COMMON_PERP_RE.match(title), None if "do đó" in sub else _TWO_LINES_RE.search(sub), _RIGHT_ANGLE_ONLY_RE.match(sub)
            if two and claims(sub + title) and {*two.groups()} <= at.keys():
                m, claimed = claims(sub + title)[0]
                todo = [(m, two.groups()[:2]), (m, two.groups()[2:])]
            elif loop:
                todo = claims(loop.group(1))
            elif common:
                p = common.groups()
                todo = [(p[:2], p[2:4]), (p[:2], p[4:])] if {*p} <= at.keys() else []
            elif made:
                todo = claims(tail) or claims(sub)
            else:
                todo = claims(title) or claims(sub)
            told_why = str(st.get("justification_text") or "")
            argued = _ARGUED_RE.search(told_why) and "luôn tồn tại duy nhất" not in told_why  # "Xem giải thích" already gives the reason
            if todo and not argued and (two or loop or not (_REASONED_RE.search(sub) or " trong (" in sub)):
                reasons = [why(m, t, claimed if len(claimed) > 2 else ()) if len(t) == 2 else why_plane(m, t) for m, t in todo]
                if all(reasons) and any(_REASONED_RE.search(r) for r in reasons if r):
                    text = "; ".join(dict.fromkeys(r for r in reasons if r and (not two or _REASONED_RE.search(r)))) + "."
                    keep = "" if common or loop or re.search(r"^Đoạn vuông góc hạ tới| tại [^ ]+\.$", sub) else sub
                    if "suy ra" in title:  # the title states the drop and the conclusion; only the other line needs words
                        text = "; ".join(p for p in text.partition(". Suy ra")[0].split("; ") if _REASONED_RE.search(p)) + "."
                    if title.startswith("Nối"):  # "FG ⊥ (KEF) nên FG ⊥ IF" would read as the title again: say where IF lies
                        text = re.sub(r"^(\S+ ⊥ )(\(\S+\)) nên (\S+ ⊥ (\S+))\.$", r"\1\2 và \4 ⊂ \2 nên \3.", text)
                    _t, text, just = normalize_three_tier_step_copy(title, f"{text} {keep}".strip(), st.get("justification_text"))
                    if text:
                        st["pedagogical_subtitle"] = text
                        if just is None:
                            st.pop("justification_text", None)
            said.extend(claims(title) + claims(str(st.get("pedagogical_subtitle") or "")))


_VALIDATOR_BANNED_PHRASES_RE = re.compile(
    r"(?:Chứng nhận điểm|đại lượng mục tiêu|điều kiện trực giao|mặt phẳng quy chiếu|"
    r"Kết luận mục tiêu|bước dựng kế thừa trực tiếp|hệ quy chiếu|chứng chỉ đại số|"
    r"trạng thái hình học hợp lệ của bước liền trước)",
    re.IGNORECASE | re.UNICODE,
)
_VALIDATOR_RAW_ID_RE = re.compile(
    r"(?:\b(?:solid_main|csolid_main|sph_main|kq_goal|pl_base|pl_sec|pl_Q|pl_P)\b|"
    r"\b(?:csec_\d+|mp_target_\d+|ray_p[12]|pl_dihedral|edge_given_[A-Za-z0-9_]+|ln_[A-Za-z0-9_]+|seg_[A-Za-z0-9_]+)\b|"
    r"\b(?:[A-Z]_ax|Op|Ip|Kp)\b)"
)
_VALIDATOR_PURPOSE_FILLER_RE = re.compile(
    r"(?:làm yếu tố tựa để thực hiện|phục vụ phép dựng tiếp theo|để tạo trực tiếp cho bước)",
    re.IGNORECASE | re.UNICODE,
)
_CONTINUITY_SEMANTIC_FILLER_RE = re.compile(
    r"(?:Dựng\s+các\s+yếu\s+tố\s+xuất\s+phát\s+từ\s+giả\s+thiết\s+đã\s+kiểm\s+tra\s+của\s+đề\s+bài|"
    r"Tiếp\s+tục\s+dựng\s+từ\s+hình\s+đã\s+có\s+ở\s+bước\s+trước|"
    r"Dựng\s+đối\s+tượng\s+từ\s+các\s+điểm\s+và\s+cạnh\s+đã\s+xác\s+định\s+ở\s+các\s+bước\s+trước|"
    r"Mặt\s+phẳng\s+được\s+xác\s+định\s+từ\s+các\s+yếu\s+tố\s+hình\s+học\s+đã\s+dựng\s+ở\s+các\s+bước\s+trước|"
    r"Quan\s+sát\s+các\s+đối\s+tượng\s+hình\s+học\s+đã\s+dựng\s+để\s+suy\s+luận\s+đại\s+lượng\s+mục\s+tiêu|"
    r"Giữ\s+trong\s+mô\s+hình\s+3D\s+để\s+quan\s+sát|"
    r"Là\s+kết\s+quả\s+cần\s+tìm\s+ở\s+bước\s+kết\s+luận)",
    re.IGNORECASE | re.UNICODE,
)
_SRC_PLANE_MENTION_RE = re.compile(
    r"(?:mặt\s+phẳng|mp|cắt[^.]{0,30}bởi)\s*\(([A-Za-zα-ωΑ-Ω][0-9₀-₉'′]*)\)",
    re.IGNORECASE | re.UNICODE,
)


def _coords_equal_str_or_frac(a: Any, b: Any) -> bool:
    if not isinstance(a, (list, tuple)) or not isinstance(b, (list, tuple)) or len(a) != 3 or len(b) != 3:
        return False
    try:
        return all(Fraction(str(a[i])) == Fraction(str(b[i])) for i in range(3))
    except Exception:
        return False


def _audit_spcsc_semantic_contract_checks(
    scene3d: dict[str, Any],
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph | None,
) -> dict[str, dict[str, Any]]:
    """Run Workstream G deep semantic presentation checks inside `validate_student_presentation_output`."""
    objs = list(scene3d.get("objects") or ())
    obj_by_id = {str(o.get("id")): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())
    sem: dict[str, dict[str, Any]] = {}

    # G1: Semantic Presentation Contract present & aligned
    spc = scene3d.get("semantic_presentation_contract")
    spc_ok = isinstance(spc, dict) and spc.get("schema_version") == "semantic-presentation-contract/1"
    sem["semantic_contract_present_and_aligned"] = {
        "passed": spc_ok,
        "detail": "" if spc_ok else "Missing semantic_presentation_contract/1 unified contract.",
    }

    # G2: Object-role semantic consistency (circle/sphere center vs rim points)
    role_ok = True
    role_detail = ""
    for co in objs:
        if co.get("type") not in ("circle3", "curved_solid"):
            continue
        if co.get("type") == "circle3":
            ctr = co.get("center")
        elif co.get("curved_kind") == "ball":
            ctr = co.get("anchor")
        else:
            continue
        if not ctr:
            continue
        center_pts = [
            o for o in objs
            if o.get("type") == "point3" and _coords_equal_str_or_frac(o.get("xyz"), ctr)
        ]
        for cpt in center_pts:
            if cpt.get("geometric_role") in ("circle_boundary_point", "sphere_boundary_point"):
                role_ok = False
                role_detail = f"Point {cpt.get('id')!r} matches center but has boundary geometric_role."
                break
            c_cands = {
                str(cpt.get("notation") or "").strip(),
                str(cpt.get("display_label") or "").strip(),
                str(cpt.get("label") or "").replace("Điểm ", "").strip(),
                str(cpt.get("id") or "").strip(),
            } - {""}
            if not c_cands:
                continue
            for st in steps:
                if co.get("id") not in (st.get("created_ids") or ()) and co.get("id") not in (st.get("focus_ids") or ()):
                    continue
                lt = str(st.get("learner_text") or "")
                m_qua = re.search(r"(?:đường\s+tròn|mặt\s+cầu)[^.]*\bqua\s+([^.]+)", lt, re.IGNORECASE | re.UNICODE)
                if m_qua:
                    rim_toks = {
                        t.strip()
                        for t in re.split(r"(?:\s*,\s*|\s*;\s*|\s+\bvà\b\s*|\s+)", m_qua.group(1))
                        if t.strip()
                    }
                    bad_hit = c_cands & rim_toks
                    if bad_hit:
                        hit_lbl = sorted(bad_hit)[0]
                        role_ok = False
                        role_detail = f"Center {hit_lbl!r} falsely listed as circumference/rim point in step {st.get('step_index')}: {lt!r}"
                        break
            if not role_ok:
                break
        if not role_ok:
            break
    sem["object_role_semantic_consistency"] = {"passed": role_ok, "detail": role_detail}

    # G3: Source symbol fidelity (explicit source plane names like (β), (γ), (P), (Q), (R) preserved)
    sym_ok = True
    sym_detail = ""
    pt_txt = str(getattr(frame, "problem_text", "") or "")
    expected_src_planes = {f"({m.group(1)})" for m in _SRC_PLANE_MENTION_RE.finditer(pt_txt)}
    if expected_src_planes:
        scene_plane_labels = {
            str(o.get("display_label") or o.get("notation") or "")
            for o in objs
            if o.get("type") == "plane3"
        }
        missing_pls = sorted(expected_src_planes - scene_plane_labels)
        if missing_pls:
            sym_ok = False
            sym_detail = f"Explicit source plane symbol(s) missing from scene planes: {missing_pls} (got {sorted(scene_plane_labels)})"
    sem["source_symbol_fidelity"] = {"passed": sym_ok, "detail": sym_detail}

    # G4: Angle semantics & two-ray witness completeness (dihedral_angle & angle_plane_plane)
    ang_ok = True
    ang_detail = ""
    if proof_graph is not None:
        angle_goals = [
            n for n in proof_graph.nodes
            if n.node_type == "GOAL" and (n.geometry_context or {}).get("goal_kind") in ("angle_plane_plane", "dihedral_angle")
        ]
        for ag in angle_goals:
            gk = str((ag.geometry_context or {}).get("goal_kind") or "")
            has_two_ray_step = any(
                isinstance(st.get("angle_witness_meta"), dict)
                and bool(st["angle_witness_meta"].get("ray1_id"))
                and bool(st["angle_witness_meta"].get("ray2_id"))
                for st in steps
            ) or any(
                o.get("producer") == "dihedral_linear_angle_witness"
                for o in objs
            ) or (
                len([o for o in objs if o.get("type") == "segment3" and isinstance(o.get("perpendicular_witness"), dict) and o["perpendicular_witness"].get("relation") == "line_perp_line"]) >= 2
            )
            if not has_two_ray_step:
                ang_ok = False
                ang_detail = f"Goal {gk} lacks two perpendicular rays witness in scene."
                break
            # Check obtuse angle_plane_plane wording distinction + no bogus `(BAC)` alias when `(ABCD)` exists
            all_text = " ".join(
                str(st.get(k) or "")
                for st in steps
                for k in ("learner_text", "pedagogical_subtitle", "justification_text")
            )
            if "(BAC)" in all_text and any(str(o.get("display_label") or "") == "(ABCD)" for o in objs if o.get("type") == "plane3"):
                ang_ok = False
                ang_detail = "Fabricated plane alias '(BAC)' used when canonical face plane '(ABCD)' exists."
                break
            if gk == "angle_plane_plane":
                obtuse_meta = next(
                    (
                        st["angle_witness_meta"]
                        for st in steps
                        if isinstance(st.get("angle_witness_meta"), dict) and st["angle_witness_meta"].get("is_obtuse") is True
                    ),
                    None,
                )
                has_obtuse_prose = any(
                    "180° −" in str(st.get(k) or "") or "180° -" in str(st.get(k) or "")
                    for st in steps
                    for k in ("learner_text", "pedagogical_subtitle", "justification_text")
                )
                if obtuse_meta is not None and not has_obtuse_prose:
                    ang_ok = False
                    ang_detail = "Obtuse ray configuration on angle_plane_plane omitted acute supplement explanation."
                    break
    sem["angle_semantics_and_witness_completeness"] = {"passed": ang_ok, "detail": ang_detail}

    # G5: Zero semantic filler on student-facing step fields
    filler_ok = True
    filler_detail = ""
    for st in steps:
        for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
            v = str(st.get(k) or "")
            if v and _CONTINUITY_SEMANTIC_FILLER_RE.search(v):
                filler_ok = False
                filler_detail = f"Step {st.get('step_index')} field {k} contains continuity filler: {v!r}"
                break
        if not filler_ok:
            break
    sem["no_semantic_filler_on_steps"] = {"passed": filler_ok, "detail": filler_detail}

    # G6: Lifecycle & retired_ids / retired-label hygiene
    ret_ok = True
    ret_detail = ""
    for oid, o in obj_by_id.items():
        vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else {}
        ha = vlc.get("hide_after_step")
        reappear = set(int(x) for x in (vlc.get("reappear_steps") or ()))
        if isinstance(ha, int) and ha >= 0 and ha + 1 < len(steps) and (ha + 1) not in reappear:
            ret_list = [str(x) for x in (steps[ha + 1].get("retired_ids") or ())]
            if oid not in ret_list:
                ret_ok = False
                ret_detail = f"Object {oid!r} hide_after_step={ha} missing from step[{ha + 1}].retired_ids={ret_list}"
                break
        if isinstance(ha, int) and ha >= 0:
            for st in steps:
                sidx = int(st.get("step_index") or 0)
                if sidx > ha and sidx not in reappear:
                    if oid in (st.get("focus_ids") or ()) or oid in (st.get("highlighted_ids") or ()):
                        ret_ok = False
                        ret_detail = f"Retired object {oid!r} (hide_after={ha}) still focused/highlighted at step {sidx}"
                        break
        if not ret_ok:
            break
    sem["lifecycle_and_retired_label_hygiene"] = {"passed": ret_ok, "detail": ret_detail}

    # G7: Focused step highlight hygiene (no whole-solid over-highlighting on local witness/observation steps)
    whole_solid_goal_kinds = {
        "solid_volume",
        "solid_lateral_area",
        "solid_total_area",
        "curved_solid_volume",
        "curved_solid_lateral_area",
        "curved_solid_total_area",
        "frustum_volume",
    }
    whole_solid_goal_node_ids = (
        {
            str(n.node_id)
            for n in proof_graph.nodes
            if n.node_type == "GOAL" and str((n.geometry_context or {}).get("goal_kind") or "") in whole_solid_goal_kinds
        }
        if proof_graph is not None
        else set()
    )
    focus_ok = True
    focus_detail = ""
    for idx_s, st in enumerate(steps):
        ev_act = str(events[idx_s].get("action") or "") if idx_s < len(events) else ""
        if ev_act == "INIT" or st.get("pedagogical_category") == "given":
            continue
        created_set = set(st.get("created_ids") or ())
        if "solid_main" in created_set or "csolid_main" in created_set or any(obj_by_id.get(c, {}).get("type") in ("solid", "curved_solid") for c in created_set):
            continue
        is_whole_solid_goal = any(
            isinstance(vref, str) and vref.startswith("proof_node:") and vref[len("proof_node:"):] in whole_solid_goal_node_ids
            for vref in (st.get("verification_refs") or ())
        ) or any(
            str((obj_by_id.get(rid, {}).get("source") or {}).get("producing_operation_id") or "") in {f"goal.{gk}" for gk in whole_solid_goal_kinds}
            for rid in (st.get("readout_ids") or ())
        )
        if is_whole_solid_goal and (st.get("semantic_kind") == "FINAL_RESULT" or ev_act == "READOUT"):
            continue
        hi_and_focus = set(st.get("highlighted_ids") or ()) | set(st.get("focus_ids") or ())
        for hid in hi_and_focus:
            ho = obj_by_id.get(hid)
            if ho and ho.get("type") in ("solid", "curved_solid") and ho.get("visual_role") == "primary_solid":
                focus_ok = False
                focus_detail = f"Local non-solid step {idx_s} over-highlights primary solid {hid!r}"
                break
        if not focus_ok:
            break
    sem["focused_step_highlight_hygiene"] = {"passed": focus_ok, "detail": focus_detail}

    return sem


SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_MAJOR = "MAJOR"
SEVERITY_MINOR = "MINOR"
SEVERITY_ADVISORY = "ADVISORY"
SEVERITY_NONE = "NONE"

PRESENTATION_ISSUE_SEVERITY: dict[str, str] = {
    # CRITICAL: math/premise/witness error, answer leak, auth/training contamination
    "UNIT_MISMATCH": SEVERITY_CRITICAL,
    "STUDENT_ANSWER_LEAK": SEVERITY_CRITICAL,
    "UNVERIFIED_WITNESS_GEOMETRY": SEVERITY_CRITICAL,
    "INVALID_DIHEDRAL_PERP_WITNESS": SEVERITY_CRITICAL,
    "SOURCE_SYMBOL_FIDELITY_ERROR": SEVERITY_CRITICAL,
    "SAMPLE_ANSWER_LEAK": SEVERITY_CRITICAL,
    "PROHIBITED_ANSWER_KEY": SEVERITY_CRITICAL,
    "BUNDLE_CONTRACT_VIOLATION": SEVERITY_CRITICAL,
    "MULTIPLAN_ANSWER_MISMATCH": SEVERITY_CRITICAL,
    "MULTIPLAN_L0_L4_FAILURE": SEVERITY_CRITICAL,
    "AUTH_OR_TRAINING_CONTAMINATION": SEVERITY_CRITICAL,
    "PREMATURE_OBJECT_APPEARANCE": SEVERITY_CRITICAL,
    "INVALID_ANGLE_WITNESS_GEOMETRY": SEVERITY_CRITICAL,
    "PLANE_SECTION_BINDING_MISMATCH": SEVERITY_CRITICAL,
    "PREMATURE_GOAL_WITNESS_RETIREMENT": SEVERITY_CRITICAL,
    "INCONSISTENT_MULTIPLAN_STATE_LEAK": SEVERITY_CRITICAL,
    # MAJOR: missing required step/contract, wrong object/relation, misleading lifecycle, duplicate disguised plan
    "ORPHAN_POINTS_PRESENT": SEVERITY_MAJOR,
    "INVALID_POINT_PROVENANCE": SEVERITY_MAJOR,
    "CONTINUITY_OR_MONOTONICITY_ERROR": SEVERITY_MAJOR,
    "BANNED_PHRASE_OR_RAW_ID": SEVERITY_MAJOR,
    "EMPTY_VISUAL_DELTA": SEVERITY_MAJOR,
    "NON_SAMPLE_GRADE_COPY": SEVERITY_MAJOR,
    "REDUNDANT_TRAILING_MEASURE_STEP": SEVERITY_MAJOR,
    "MISSING_PLANE_FACE_FLAG": SEVERITY_MAJOR,
    "PARAPHRASE_OR_FILLER_SUBTITLE": SEVERITY_MAJOR,
    "LOW_VALUE_OR_DUPLICATE_JUSTIFICATION": SEVERITY_MAJOR,
    "STEP_COPY_SEMANTIC_MISALIGNMENT": SEVERITY_MAJOR,
    "INCOMPLETE_MULTI_GOAL_READOUT": SEVERITY_MAJOR,
    "INVALID_AUXILIARY_LIFECYCLE": SEVERITY_MAJOR,
    "CROSS_GOAL_AUXILIARY_LEAK": SEVERITY_MAJOR,
    "SAMPLE_GENERATED_CONTRACT_MISMATCH": SEVERITY_MAJOR,
    "MISSING_SEMANTIC_CONTRACT": SEVERITY_MAJOR,
    "SEMANTIC_FILLER_LEAK": SEVERITY_MAJOR,
    "OBJECT_ROLE_SEMANTIC_MISMATCH": SEVERITY_MAJOR,
    "ANGLE_WITNESS_OR_ALIAS_ERROR": SEVERITY_MAJOR,
    "RETIRED_LIFECYCLE_HYGIENE_ERROR": SEVERITY_MAJOR,
    "OVER_HIGHLIGHT_HYGIENE_ERROR": SEVERITY_MAJOR,
    "DISGUISED_DUPLICATE_PLAN": SEVERITY_MAJOR,
    "MULTIPLAN_SWITCH_INVARIANT_ERROR": SEVERITY_MAJOR,
    "EMPTY_SAMPLE_SCENE": SEVERITY_MAJOR,
    "SAMPLE_BANNED_PHRASE": SEVERITY_MAJOR,
    "SAMPLE_RAW_ID": SEVERITY_MAJOR,
    "SAMPLE_PARAPHRASE_SUBTITLE": SEVERITY_MAJOR,
    "UNRETIRED_CUTTING_PLANE_AFTER_SECTION_CLOSED": SEVERITY_MAJOR,
    "UNRETIRED_CIRCUMSPHERE_SCAFFOLDING": SEVERITY_MAJOR,
    "MISSING_REUSED_OBJECT_REACTIVATION": SEVERITY_MAJOR,
    "MISSING_TARGET_ANGLE_WITNESS": SEVERITY_MAJOR,
    "ORPHAN_LABEL_OR_MARKER_ON_HIDDEN_OBJECT": SEVERITY_MAJOR,
    "STEP_MENTIONS_INACTIVE_SYMBOL": SEVERITY_MAJOR,
    "ACTIVE_SEGMENT_WITH_INACTIVE_ENDPOINT": SEVERITY_CRITICAL,
    "UNUSED_PRESENTATION_AUXILIARY": SEVERITY_MAJOR,
    "MISSTATED_PERPENDICULAR_THEOREM": SEVERITY_MAJOR,
    # MINOR: non-blocking phrasing or aesthetic polish advisories (e.g. U ≡ B co-located labels)
    "COLOCATED_POINT_LABELS": SEVERITY_MINOR,
    "LONG_STEP_COPY_POLISH": SEVERITY_MINOR,
}


def classify_presentation_issue_severity(code: str) -> str:
    """Map a quality-gate issue code to its canonical severity (`CRITICAL` / `MAJOR` / `MINOR`)."""
    return PRESENTATION_ISSUE_SEVERITY.get(str(code or "").strip(), SEVERITY_MAJOR)


def _summarize_issue_severities(
    blocking_issues: list[dict[str, str]],
    minor_advisories: list[dict[str, str]] | None = None,
) -> tuple[dict[str, int], str]:
    counts = {SEVERITY_CRITICAL: 0, SEVERITY_MAJOR: 0, SEVERITY_MINOR: 0}
    for item in blocking_issues:
        sev = item.get("severity") or classify_presentation_issue_severity(item.get("code", ""))
        if sev in counts:
            counts[sev] += 1
        else:
            counts[SEVERITY_MAJOR] += 1
    for adv in minor_advisories or ():
        sev = adv.get("severity") or SEVERITY_MINOR
        if sev in counts:
            counts[sev] += 1
    if counts[SEVERITY_CRITICAL] > 0:
        max_sev = SEVERITY_CRITICAL
    elif counts[SEVERITY_MAJOR] > 0:
        max_sev = SEVERITY_MAJOR
    elif counts[SEVERITY_MINOR] > 0:
        max_sev = SEVERITY_MINOR
    else:
        max_sev = SEVERITY_NONE
    return counts, max_sev


def _detect_minor_presentation_advisories(
    objs: list[dict[str, Any]],
    steps: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """Detect non-blocking MINOR aesthetic/polish advisories without failing valid mathematical scenes."""
    advisories: list[dict[str, str]] = []
    max_step = max((int(st.get("step_index") or i) for i, st in enumerate(steps)), default=0)

    pt_records: list[tuple[tuple[Fraction, Fraction, Fraction], str, set[int]]] = []
    for o in objs:
        if o.get("type") != "point3":
            continue
        raw_xyz = o.get("xyz") or o.get("position") or o.get("coords")
        if not isinstance(raw_xyz, (list, tuple)) or len(raw_xyz) != 3:
            continue
        lbl = str(o.get("display_label") or o.get("notation") or o.get("label") or "").strip()
        if not lbl:
            continue
        try:
            coord_key = (Fraction(str(raw_xyz[0])), Fraction(str(raw_xyz[1])), Fraction(str(raw_xyz[2])))
        except Exception:
            continue
        vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else None
        if vlc is not None:
            fs = int(vlc.get("first_step") or 0)
            ha = vlc.get("hide_after_step")
            if isinstance(ha, int) and ha < 0:
                continue
            end_s = int(ha) if isinstance(ha, int) else max_step
            reappear = {int(s) for s in (vlc.get("reappear_steps") or ())}
            vis_steps = set(range(fs, min(end_s, max_step) + 1)) | reappear
        else:
            oid = str(o.get("id") or "")
            vis_steps = {
                int(st.get("step_index") or idx)
                for idx, st in enumerate(steps)
                if oid in (st.get("visible_ids") or ())
            }
            if not vis_steps:
                vis_steps = {0}
        if vis_steps:
            pt_records.append((coord_key, lbl, vis_steps))

    by_coord: dict[tuple[Fraction, Fraction, Fraction], list[tuple[str, set[int]]]] = {}
    for ck, lbl, vsteps in pt_records:
        by_coord.setdefault(ck, []).append((lbl, vsteps))
    for ck, entries in sorted(by_coord.items(), key=lambda kv: tuple(float(c) for c in kv[0])):
        if len({lbl for lbl, _ in entries}) < 2:
            continue
        co_visible_labels: set[str] = set()
        for i in range(len(entries)):
            for j in range(i + 1, len(entries)):
                if entries[i][0] != entries[j][0] and (entries[i][1] & entries[j][1]):
                    co_visible_labels.add(entries[i][0])
                    co_visible_labels.add(entries[j][0])
        if len(co_visible_labels) >= 2:
            joined = " ≡ ".join(sorted(co_visible_labels))
            advisories.append(
                {
                    "code": "COLOCATED_POINT_LABELS",
                    "severity": SEVERITY_MINOR,
                    "detail": f"Co-located visible point labels {joined} at ({ck[0]}, {ck[1]}, {ck[2]}).",
                }
            )
    return advisories


def validate_student_presentation_output(
    scene3d: dict[str, Any],
    frame: InitialGeometryFrame,
    proof_graph: ConstructionProofGraph | None = None,
    *,
    strict: bool = False,
    check_student_leak: bool = True,
) -> dict[str, Any]:
    """Runtime validation of 19 student-presentation invariants (bounded, deterministic, zero LLM calls)."""
    import time
    from app.simulation.geometry_functions import certificates, construction_continuity

    t0 = time.perf_counter()
    objs = list(scene3d.get("objects") or ())
    obj_by_id = {str(o.get("id")): o for o in objs if o.get("id")}
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())

    checks: dict[str, bool] = {}
    issues: list[dict[str, str]] = []

    def _fail(code: str, check_name: str, detail: str) -> None:
        checks[check_name] = False
        issues.append(
            {
                "code": code,
                "check": check_name,
                "severity": classify_presentation_issue_severity(code),
                "detail": detail,
            }
        )

    # 1. unit_fidelity
    eff_unit, _u_diag = resolve_effective_display_length_unit(frame)
    sc_unit = str(scene3d.get("length_unit") or "1").strip() or "1"
    unit_ok = sc_unit == str(eff_unit)
    if eff_unit == "1":
        sym_a_leak_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*a(?![A-Za-zÀ-Ỹà-ỹ])")
        for st in steps:
            for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
                txt = str(st.get(k) or "")
                if txt and sym_a_leak_re.search(txt):
                    unit_ok = False
                    break
    checks["unit_fidelity"] = unit_ok
    if not unit_ok:
        _fail("UNIT_MISMATCH", "unit_fidelity", f"Expected length_unit={eff_unit!r}, scene has {sc_unit!r} or phantom 'a' in prose.")

    # 2. no_orphan_unexplained_points
    orphan_hit: list[str] = []
    if proof_graph is not None:
        pt_nec = classify_point_necessity(frame, proof_graph)
        orphan_hit = [
            pid for pid, info in pt_nec.items()
            if not info.get("necessary", True) and pid in obj_by_id
        ]
    checks["no_orphan_unexplained_points"] = len(orphan_hit) == 0
    if orphan_hit:
        _fail("ORPHAN_POINTS_PRESENT", "no_orphan_unexplained_points", f"Unnecessary points visible: {orphan_hit}")

    # 3. point_provenance_and_visibility
    first_seen_step: dict[str, int] = {}
    for st in steps:
        sidx = int(st.get("step_index") or 0)
        for vid in st.get("visible_ids") or ():
            first_seen_step.setdefault(str(vid), sidx)
    prov_ok = bool(steps)
    for oid, o in obj_by_id.items():
        if o.get("type") == "point3":
            sidx = first_seen_step.get(oid)
            pp = o.get("point_provenance")
            if sidx is None or not isinstance(pp, dict):
                prov_ok = False
                break
            if not pp.get("is_free_representative", False) and str(pp.get("category") or "").startswith("FREE"):
                prov_ok = False
                break
    checks["point_provenance_and_visibility"] = prov_ok
    if not prov_ok:
        _fail("INVALID_POINT_PROVENANCE", "point_provenance_and_visibility", "Missing point visibility or invalid provenance metadata.")

    # 4. step_monotonicity_and_continuity
    cont_rep = construction_continuity.validate_construction_continuity(scene3d)
    mono_ok = (len(cont_rep) == 0) if isinstance(cont_rep, list) else bool(cont_rep.get("passed"))
    prev_vis: set[str] = set()
    for st in steps:
        cur_vis = {str(x) for x in (st.get("visible_ids") or ()) if str(x) in obj_by_id}
        if prev_vis - cur_vis:
            mono_ok = False
            break
        for grp_k in ("created_ids", "focus_ids", "highlighted_ids"):
            for x in st.get(grp_k) or ():
                sx = str(x)
                if sx in obj_by_id and obj_by_id[sx].get("type") != "quantity" and sx not in cur_vis:
                    mono_ok = False
                    break
        prev_vis = cur_vis
    checks["step_monotonicity_and_continuity"] = mono_ok
    if not mono_ok:
        _fail("CONTINUITY_OR_MONOTONICITY_ERROR", "step_monotonicity_and_continuity", str(cont_rep or "Non-monotonic visible_ids"))

    # 5. no_banned_phrases_or_raw_ids
    prose_strs = [
        *(str(o.get(k) or "") for o in objs for k in ("label", "display_label", "notation")),
        *(str(st.get(k) or "") for st in steps for k in ("learner_text", "pedagogical_subtitle", "justification_text")),
        *(str(ev.get(k) or "") for ev in events for k in ("explanation", "pedagogical_subtitle", "justification_text")),
    ]
    bad_phrase = next((s for s in prose_strs if s and _VALIDATOR_BANNED_PHRASES_RE.search(s)), None)
    raw_scan_strs = [
        *(str(o.get(k) or "") for o in objs for k in ("label", "display_label", "notation")),
        *(str(st.get("learner_text") or "") for st in steps),
        *(str(st.get("pedagogical_subtitle") or "") for st in steps),
    ]
    bad_raw = next((s for s in raw_scan_strs if s and _VALIDATOR_RAW_ID_RE.search(s)), None)
    text_clean_ok = (bad_phrase is None and bad_raw is None)
    checks["no_banned_phrases_or_raw_ids"] = text_clean_ok
    if not text_clean_ok:
        _fail("BANNED_PHRASE_OR_RAW_ID", "no_banned_phrases_or_raw_ids", f"phrase={bad_phrase!r} raw={bad_raw!r}")

    # 6. non_empty_visual_delta_per_step
    delta_ok = bool(steps)
    prev_v: set[str] = set()
    for st in steps:
        cur_v = {str(x) for x in (st.get("visible_ids") or ())}
        added = cur_v - prev_v
        has_act = bool(st.get("highlighted_ids") or st.get("readout_ids") or st.get("geometry_progress"))
        if not added and not has_act:
            delta_ok = False
            break
        prev_v = cur_v
    checks["non_empty_visual_delta_per_step"] = delta_ok
    if not delta_ok:
        _fail("EMPTY_VISUAL_DELTA", "non_empty_visual_delta_per_step", "At least one step lacks visual delta or highlight.")

    # 7. sample_grade_three_level_copy
    copy_ok = bool(steps)
    for st in steps:
        lt = str(st.get("learner_text") or "").strip()
        sub = str(st.get("pedagogical_subtitle") or "").strip()
        if len(lt) < 8 or _VALIDATOR_PURPOSE_FILLER_RE.search(lt) or (sub and sub == lt):
            copy_ok = False
            break
        if st.get("pedagogical_category") == "conclusion":
            copy_ok = False
            break
    checks["sample_grade_three_level_copy"] = copy_ok
    if not copy_ok:
        _fail("NON_SAMPLE_GRADE_COPY", "sample_grade_three_level_copy", "Step text contains purpose-clause filler, conclusion category, or duplicated subtitle.")

    # 8. no_redundant_trailing_measure_step (generalized DAG scan across ALL steps)
    no_trailing_ok = True
    nd_map_val = proof_graph.node_map() if proof_graph is not None else {}

    def _goal_has_non_given_ancestor(g_nd: Any) -> bool:
        if g_nd is None:
            return False
        seen_a: set[str] = set()
        queue_a: list[str] = [str(d) for d in (getattr(g_nd, "dependency_ids", ()) or ())]
        for oid_in in (*getattr(g_nd, "input_object_ids", ()), *getattr(g_nd, "object_refs", ())):
            po_in = proof_graph.objects.get(str(oid_in)) if proof_graph is not None else None
            if po_in is not None and po_in.supporting_node_id:
                queue_a.append(str(po_in.supporting_node_id))
        while queue_a:
            cn = queue_a.pop(0)
            if cn in seen_a:
                continue
            seen_a.add(cn)
            nd_a = nd_map_val.get(cn)
            if cn == g_nd.node_id or nd_a is None or nd_a.node_type in ("GIVEN", "GOAL"):
                continue
            return True
        return False

    seen_readout_ids: set[str] = set()
    has_prior_non_given_construction = False
    for s_idx_chk, st in enumerate(steps):
        st_readouts = [str(r) for r in (st.get("readout_ids") or ()) if str(r)]
        non_qty_c = [oid for oid in (st.get("created_ids") or ()) if obj_by_id.get(oid, {}).get("type") != "quantity"]
        is_given_st = (
            st.get("pedagogical_category") == "given"
            or (events and s_idx_chk < len(events) and events[s_idx_chk].get("action") == "INIT")
        )
        if not is_given_st and (st.get("presentation_role") == "CONSTRUCTION" or "CLOSE_SECTION" in (st.get("formation_roles") or ())):
            has_prior_non_given_construction = True
        if not non_qty_c and st_readouts and st.get("semantic_kind") == "FINAL_RESULT" and s_idx_chk >= 1:
            if proof_graph is not None:
                # Duplicate readout from earlier step or goal with non-GIVEN construction ancestor must be folded
                dup_r = any(r in seen_readout_ids for r in st_readouts)
                has_supp = False
                if has_prior_non_given_construction:
                    for r in st_readouts:
                        po_r = proof_graph.objects.get(r)
                        g_nd_r = nd_map_val.get(po_r.supporting_node_id or "") if po_r else None
                        if g_nd_r is not None and _goal_has_non_given_ancestor(g_nd_r):
                            has_supp = True
                            break
                if dup_r or has_supp:
                    no_trailing_ok = False
                    break
            else:
                prev_st_c = steps[s_idx_chk - 1]
                prev_is_init = (
                    prev_st_c.get("pedagogical_category") == "given"
                    or (events and s_idx_chk - 1 < len(events) and events[s_idx_chk - 1].get("action") == "INIT")
                )
                if not prev_is_init and not prev_st_c.get("readout_ids") and (
                    prev_st_c.get("presentation_role") == "CONSTRUCTION" or "CLOSE_SECTION" in (prev_st_c.get("formation_roles") or ())
                ):
                    no_trailing_ok = False
                    break
        seen_readout_ids.update(st_readouts)
    checks["no_redundant_trailing_measure_step"] = no_trailing_ok
    if not no_trailing_ok:
        _fail("REDUNDANT_TRAILING_MEASURE_STEP", "no_redundant_trailing_measure_step", "Quantity-only observation step has a supporting construction step and must be folded.")

    # 9. exact_plane_face_classification
    planes = [o for o in objs if o.get("type") == "plane3"]
    plane_cls_ok = all(isinstance(o.get("coincides_with_solid_face"), bool) for o in planes)
    checks["exact_plane_face_classification"] = plane_cls_ok
    if not plane_cls_ok:
        _fail("MISSING_PLANE_FACE_FLAG", "exact_plane_face_classification", "One or more plane3 objects lack boolean coincides_with_solid_face.")

    # 10. student_zero_answer_leak
    leak_ok = True
    if check_student_leak:
        leak_pat = re.compile(r"(?:đáp\s*án|kết\s*quả\s*(?:là|bằng)\s*[-0-9a√/π]+)", re.IGNORECASE | re.UNICODE)
        for st in steps:
            for k in ("learner_text", "pedagogical_subtitle", "justification_text"):
                txt = str(st.get(k) or "")
                if txt and leak_pat.search(txt):
                    leak_ok = False
                    break
        for o in objs:
            if o.get("type") == "quantity" and (o.get("value") is not None or o.get("exact") is not None):
                # Allowed only on internal non-student scene; ensure learner_text doesn't leak exact numeric answers
                pass
    checks["student_zero_answer_leak"] = leak_ok
    if not leak_ok:
        _fail("STUDENT_ANSWER_LEAK", "student_zero_answer_leak", "Final answer text leaked into pedagogical step prose.")

    # 11. witness_geometric_soundness
    witness_ok = True
    for o in objs:
        bw = o.get("bisector_witness")
        if isinstance(bw, dict) and not (bw.get("exact_bisector_perp") is True and bw.get("exact_equidistant") is True):
            witness_ok = False
            break
        dw = o.get("dihedral_ray_witness")
        if isinstance(dw, dict) and not (dw.get("edge_dot_zero") is True and dw.get("half_plane_pos") is True):
            witness_ok = False
            break
    circle_miss = circle3_membership_issues(objs, frame.chart_metric)
    witness_ok = witness_ok and not circle_miss
    checks["witness_geometric_soundness"] = witness_ok
    if not witness_ok:
        _fail(
            "UNVERIFIED_WITNESS_GEOMETRY",
            "witness_geometric_soundness",
            f"Circles missing their defining points: {circle_miss}" if circle_miss
            else "Emitted structural witness failed exact rational verification flags.",
        )

    # 12. no_paraphrase_or_duplicate_subtitle
    sub_clean_ok = bool(steps)
    sub_bad_detail = ""
    for st in steps:
        lt = str(st.get("learner_text") or "").strip()
        sub = str(st.get("pedagogical_subtitle") or "").strip()
        if sub:
            if _SUBTITLE_FILLER_RE.search(sub) or are_texts_paraphrase_or_duplicate(lt, sub):
                sub_clean_ok = False
                sub_bad_detail = f"step={st.get('step_index')} sub={sub!r} vs title={lt!r}"
                break
    checks["no_paraphrase_or_duplicate_subtitle"] = sub_clean_ok
    if not sub_clean_ok:
        _fail("PARAPHRASE_OR_FILLER_SUBTITLE", "no_paraphrase_or_duplicate_subtitle", sub_bad_detail)

    # 13. selective_valuable_justification
    just_ok = bool(steps)
    just_bad_detail = ""
    for st in steps:
        lt = str(st.get("learner_text") or "").strip()
        sub = str(st.get("pedagogical_subtitle") or "").strip()
        just = str(st.get("justification_text") or "").strip()
        if not just:
            continue
        if (
            (st.get("pedagogical_category") == "given" and int(st.get("step_index") or 0) == 0)
            or len(just) < 16
            or _SUBTITLE_FILLER_RE.search(just)
            or not _JUSTIFICATION_THEOREM_RE.search(just)
            or are_texts_paraphrase_or_duplicate(lt, just)
            or (sub and are_texts_paraphrase_or_duplicate(sub, just))
        ):
            just_ok = False
            just_bad_detail = f"step={st.get('step_index')} just={just!r}"
            break
    checks["selective_valuable_justification"] = just_ok
    if not just_ok:
        _fail("LOW_VALUE_OR_DUPLICATE_JUSTIFICATION", "selective_valuable_justification", just_bad_detail)

    # 14. step_copy_semantic_alignment
    align_ok = bool(steps)
    align_detail = ""
    proof_prefix_re = re.compile(r"^\s*(?:vì|do)\b", re.IGNORECASE | re.UNICODE)
    allowed_cats = {"given", "constructed", "auxiliary", "derived"}
    for st in steps:
        lt = str(st.get("learner_text") or "").strip()
        cat = st.get("pedagogical_category")
        if cat not in allowed_cats:
            align_ok = False
            align_detail = f"step={st.get('step_index')} invalid category={cat!r}"
            break
        if proof_prefix_re.match(lt) or "quan sát mục tiêu" in lt.lower() or "kết luận mục tiêu" in lt.lower():
            align_ok = False
            align_detail = f"step={st.get('step_index')} invalid Cap 1 title={lt!r}"
            break
    checks["step_copy_semantic_alignment"] = align_ok
    if not align_ok:
        _fail("STEP_COPY_SEMANTIC_MISALIGNMENT", "step_copy_semantic_alignment", align_detail)

    # 15. multi_goal_readout_completeness
    all_goal_qty_ids = {str(o.get("id")) for o in objs if o.get("type") == "quantity" and o.get("id")}
    qty_ids = {
        str(o.get("id"))
        for o in objs
        if o.get("type") == "quantity" and o.get("id") and not o.get("witness_only")
    }
    emitted_readouts = {str(rid) for st in steps for rid in (st.get("readout_ids") or ()) if str(rid)}
    mg_ok = qty_ids <= emitted_readouts
    mg_detail = f"missing_readouts={sorted(qty_ids - emitted_readouts)}" if not mg_ok else ""
    if mg_ok and (len(emitted_readouts) >= 2 or len(all_goal_qty_ids) >= 2):
        for st in steps:
            agg = st.get("active_goal_groups")
            if not isinstance(agg, list) or len(agg) == 0:
                mg_ok = False
                mg_detail = f"step={st.get('step_index')} missing active_goal_groups in multi-goal scene"
                break
    checks["multi_goal_readout_completeness"] = mg_ok
    if not mg_ok:
        _fail("INCOMPLETE_MULTI_GOAL_READOUT", "multi_goal_readout_completeness", mg_detail)

    # 16. auxiliary_lifecycle_completeness
    valid_visual_roles = {
        "primary_solid",
        "section",
        "cutting_plane",
        "solid_face_plane",
        "construction_helper",
        "goal_witness",
        "superseded_math_helper",
    }
    superseded_ids_set = {str(o.get("id")) for o in objs if o.get("visual_role") == "superseded_math_helper"}
    lc_ok = True
    lc_detail = ""
    for o in objs:
        oid = str(o.get("id") or "")
        vr = o.get("visual_role")
        vlc = o.get("visibility_lifecycle")
        if vr not in valid_visual_roles or not isinstance(vlc, dict):
            lc_ok = False
            lc_detail = f"object={oid!r} invalid visual_role={vr!r} or missing visibility_lifecycle"
            break
        for req_k in ("first_step", "hide_after_step", "active_steps", "reappear_steps", "goal_group_ids", "lifecycle_reason"):
            if req_k not in vlc:
                lc_ok = False
                lc_detail = f"object={oid!r} visibility_lifecycle missing {req_k!r}"
                break
        if not lc_ok:
            break
        if vr == "superseded_math_helper" and (vlc.get("hide_after_step") != -1 or vlc.get("reappear_steps") != []):
            lc_ok = False
            lc_detail = f"superseded helper {oid!r} must have hide_after_step=-1 and reappear_steps=[]"
            break
    if lc_ok and superseded_ids_set:
        for st in steps:
            bad_focus = superseded_ids_set & (set(st.get("focus_ids") or ()) | set(st.get("highlighted_ids") or ()))
            if bad_focus:
                lc_ok = False
                lc_detail = f"superseded helper in focus/highlighted at step={st.get('step_index')}: {sorted(bad_focus)}"
                break
    checks["auxiliary_lifecycle_completeness"] = lc_ok
    if not lc_ok:
        _fail("INVALID_AUXILIARY_LIFECYCLE", "auxiliary_lifecycle_completeness", lc_detail)

    # 17. cross_goal_auxiliary_isolation
    cg_ok = True
    cg_detail = ""
    if len(emitted_readouts) >= 2 and steps:
        last_sidx = max(int(st.get("step_index") or 0) for st in steps)
        goal_end_by_gid: dict[str, int] = {}
        for st in steps:
            sidx = int(st.get("step_index") or 0)
            if st.get("pedagogical_category") == "given":
                continue
            for gid in st.get("active_goal_groups") or ():
                goal_end_by_gid[str(gid)] = max(goal_end_by_gid.get(str(gid), -1), sidx)
        if len(goal_end_by_gid) >= 2:
            for o in objs:
                if o.get("origin") == "given":
                    continue
                vr = o.get("visual_role")
                if vr not in ("construction_helper", "cutting_plane", "solid_face_plane"):
                    continue
                vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else {}
                g_ids = [str(g) for g in (vlc.get("goal_group_ids") or ()) if str(g) in goal_end_by_gid]
                if not g_ids:
                    continue
                max_g_end = max(goal_end_by_gid[g] for g in g_ids)
                if max_g_end < last_sidx:
                    ha = vlc.get("hide_after_step")
                    if ha is None or not isinstance(ha, int) or ha > max_g_end:
                        cg_ok = False
                        cg_detail = f"object={o.get('id')!r} owned by {g_ids} ends at {max_g_end} (< {last_sidx}) but hide_after_step={ha!r}"
                        break
    checks["cross_goal_auxiliary_isolation"] = cg_ok
    if not cg_ok:
        _fail("CROSS_GOAL_AUXILIARY_LEAK", "cross_goal_auxiliary_isolation", cg_detail)

    # 18. dihedral_grounded_perp_witness
    dih_ok = True
    dih_detail = ""
    dih_segs = [o for o in objs if o.get("producer") == "dihedral_linear_angle_witness" and o.get("type") == "segment3"]
    for ds in dih_segs:
        pw = ds.get("perpendicular_witness")
        if not isinstance(pw, dict):
            dih_ok = False
            dih_detail = f"dihedral segment {ds.get('id')!r} missing perpendicular_witness"
            break
        ok_w, code_w = certificates.verify_perpendicular_witness(pw, scene3d, segment_obj=ds)
        if not ok_w:
            dih_ok = False
            dih_detail = f"dihedral segment {ds.get('id')!r} failed verify_perpendicular_witness: {code_w}"
            break
    if dih_ok and proof_graph is not None:
        downstream_const_inputs = {
            oid_in
            for other_nd in proof_graph.nodes
            if other_nd.producing_operation_id != "op.construct_dihedral_linear_angle" and other_nd.node_type == "CONSTRUCTION"
            for oid_in in other_nd.input_object_ids
        }
        has_dih_node = any(n.producing_operation_id == "op.construct_dihedral_linear_angle" for n in proof_graph.nodes)
        if has_dih_node and any(
            o.get("producer") == "dihedral_linear_angle_witness" or isinstance(o.get("dihedral_ray_witness"), dict)
            for o in objs
        ):
            for nd in proof_graph.nodes:
                if nd.producing_operation_id != "op.construct_dihedral_linear_angle":
                    continue
                for out_oid in nd.output_objects:
                    so = obj_by_id.get(out_oid)
                    if so is not None and so.get("type") in ("plane3", "line3") and out_oid not in downstream_const_inputs:
                        if so.get("visual_role") != "superseded_math_helper" or (so.get("visibility_lifecycle") or {}).get("hide_after_step") != -1:
                            dih_ok = False
                            dih_detail = f"dihedral helper {out_oid!r} not retired as superseded_math_helper"
                            break
                if not dih_ok:
                    break
    checks["dihedral_grounded_perp_witness"] = dih_ok
    if not dih_ok:
        _fail("INVALID_DIHEDRAL_PERP_WITNESS", "dihedral_grounded_perp_witness", dih_detail)

    # 19. sample_and_generated_contract_consistency
    consistency_ok = (
        len(events) == len(steps)
        and all(int(steps[i].get("step_index") or i) == i for i in range(len(steps)))
        and checks["no_banned_phrases_or_raw_ids"]
        and checks["no_paraphrase_or_duplicate_subtitle"]
        and checks["selective_valuable_justification"]
        and checks["step_copy_semantic_alignment"]
        and checks["sample_grade_three_level_copy"]
    )
    checks["sample_and_generated_contract_consistency"] = consistency_ok
    if not consistency_ok:
        _fail("SAMPLE_GENERATED_CONTRACT_MISMATCH", "sample_and_generated_contract_consistency", "Step/event contract consistency or 3-tier copy policy failed.")

    sem_checks = _audit_spcsc_semantic_contract_checks(scene3d, frame, proof_graph)
    is_dyn = bool((scene3d.get("diagnostics") or {}).get("dynamic_planner_used"))
    if is_dyn and not sem_checks["semantic_contract_present_and_aligned"]["passed"]:
        checks["step_copy_semantic_alignment"] = False
        _fail("MISSING_SEMANTIC_CONTRACT", "step_copy_semantic_alignment", sem_checks["semantic_contract_present_and_aligned"]["detail"])
    if not sem_checks["no_semantic_filler_on_steps"]["passed"]:
        text_clean_ok = False
        checks["no_banned_phrases_or_raw_ids"] = False
        _fail("SEMANTIC_FILLER_LEAK", "no_banned_phrases_or_raw_ids", sem_checks["no_semantic_filler_on_steps"]["detail"])
    if not sem_checks["object_role_semantic_consistency"]["passed"]:
        checks["witness_geometric_soundness"] = False
        _fail("OBJECT_ROLE_SEMANTIC_MISMATCH", "witness_geometric_soundness", sem_checks["object_role_semantic_consistency"]["detail"])
    if not sem_checks["source_symbol_fidelity"]["passed"]:
        checks["step_copy_semantic_alignment"] = False
        _fail("SOURCE_SYMBOL_FIDELITY_ERROR", "step_copy_semantic_alignment", sem_checks["source_symbol_fidelity"]["detail"])
    if not sem_checks["angle_semantics_and_witness_completeness"]["passed"]:
        checks["step_copy_semantic_alignment"] = False
        _fail("ANGLE_WITNESS_OR_ALIAS_ERROR", "step_copy_semantic_alignment", sem_checks["angle_semantics_and_witness_completeness"]["detail"])
    if not sem_checks["lifecycle_and_retired_label_hygiene"]["passed"]:
        checks["auxiliary_lifecycle_completeness"] = False
        _fail("RETIRED_LIFECYCLE_HYGIENE_ERROR", "auxiliary_lifecycle_completeness", sem_checks["lifecycle_and_retired_label_hygiene"]["detail"])
    if not sem_checks["focused_step_highlight_hygiene"]["passed"]:
        checks["auxiliary_lifecycle_completeness"] = False
        _fail("OVER_HIGHLIGHT_HYGIENE_ERROR", "auxiliary_lifecycle_completeness", sem_checks["focused_step_highlight_hygiene"]["detail"])

    minor_advisories = _detect_minor_presentation_advisories(objs, steps)
    spiq_layer_checks, spiq_issues, spiq_advisories = _audit_spiq_five_layer_decisions(scene3d, frame, proof_graph)
    seq_quality_checks, seq_quality_issues = _audit_construction_sequence_quality(scene3d, frame, proof_graph)
    existing_codes = {(i.get("code"), i.get("detail")) for i in issues}
    for sp_iss in (*spiq_issues, *seq_quality_issues):
        k_iss = (sp_iss.get("code"), sp_iss.get("detail"))
        if k_iss not in existing_codes:
            issues.append(sp_iss)
            existing_codes.add(k_iss)
    severity_counts, max_severity = _summarize_issue_severities(issues, minor_advisories)
    four_tier_counts = {
        **severity_counts,
        SEVERITY_ADVISORY: len(spiq_advisories),
    }
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
    blocking_ok = all(
        (iss.get("severity") or classify_presentation_issue_severity(iss.get("code", ""))) not in (SEVERITY_CRITICAL, SEVERITY_MAJOR)
        for iss in issues
    )
    passed = len(issues) == 0
    if strict and not passed:
        raise ValueError(f"STUDENT_PRESENTATION_VALIDATION_FAILED: {issues[0]['code']} - {issues[0]['detail']}")
    return {
        "valid": passed,
        "blocking_valid": blocking_ok,
        "check_count": len(checks),
        "checks": checks,
        "semantic_check_count": len(sem_checks),
        "semantic_checks": {k: bool(v["passed"]) for k, v in sem_checks.items()},
        "semantic_details": sem_checks,
        "spiq_layer_check_count": len(spiq_layer_checks),
        "spiq_layer_checks": spiq_layer_checks,
        "sequence_quality_check_count": len(seq_quality_checks),
        "sequence_quality_checks": seq_quality_checks,
        "spiq_advisories": spiq_advisories,
        "issue_count": len(issues),
        "issues": issues,
        "advisory_count": len(minor_advisories),
        "minor_advisories": minor_advisories,
        "severity_counts": severity_counts,
        "four_tier_severity_counts": four_tier_counts,
        "max_severity": max_severity,
        "overhead_ms": elapsed_ms,
    }


def _audit_spiq_five_layer_decisions(
    scene3d: dict[str, Any],
    frame: InitialGeometryFrame | None,
    proof_graph: ConstructionProofGraph | None,
) -> tuple[dict[str, bool], list[dict[str, str]], list[dict[str, str]]]:
    """Independent 5-layer semantic decision audit verifying math grounding, lifecycle, visual witness, copy, and reversibility."""
    objs = [o for o in (scene3d.get("objects") or ()) if isinstance(o, dict) and o.get("id")]
    obj_by_id = {str(o["id"]): o for o in objs}
    steps = [st for st in ((scene3d.get("formation") or {}).get("steps") or ()) if isinstance(st, dict)]
    last_step_idx = max((int(st.get("step_index") or i) for i, st in enumerate(steps)), default=0)
    layer_checks: dict[str, bool] = {}
    layer_issues: list[dict[str, str]] = []
    advisories: list[dict[str, str]] = []

    def _lfail(check_name: str, code: str, detail: str) -> None:
        layer_checks[check_name] = False
        layer_issues.append({
            "code": code,
            "check": check_name,
            "severity": classify_presentation_issue_severity(code),
            "detail": detail,
        })

    def _first_step_of(oid: str) -> int:
        o = obj_by_id.get(oid) or {}
        vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else {}
        vlc_fs = int(vlc["first_step"]) if isinstance(vlc.get("first_step"), int) else None
        step_fs: int | None = None
        for i, st in enumerate(steps):
            sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i)
            if oid in (st.get("visible_ids") or ()) or oid in (st.get("created_ids") or ()):
                step_fs = sidx
                break
        if vlc_fs is not None and step_fs is not None:
            return min(vlc_fs, step_fs)
        if vlc_fs is not None:
            return vlc_fs
        if step_fs is not None:
            return step_fs
        return 0

    def _is_active_at(o: dict[str, Any], sidx: int) -> bool:
        if o.get("visual_role") == "superseded_math_helper":
            return False
        vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else {}
        if vlc.get("hide_after_step") == -1:
            return False
        wins = vlc.get("active_windows")
        if isinstance(wins, list):
            return any(isinstance(w, (list, tuple)) and len(w) >= 2 and int(w[0]) <= sidx <= int(w[1]) for w in wins)
        fs = int(vlc.get("first_step") or 0)
        if sidx < fs:
            return False
        reap = {int(x) for x in (vlc.get("reappear_steps") or ())}
        if sidx in reap:
            return True
        ha = vlc.get("hide_after_step")
        if isinstance(ha, int) and sidx > ha:
            return False
        return True

    def _parse_vec(raw: Any) -> E.Vec3 | None:
        if not isinstance(raw, (list, tuple)) or len(raw) != 3:
            return None
        try:
            return E.Vec3(*(Fraction(str(c)) for c in raw))
        except Exception:
            return None

    # --- Layer 1: Mathematical Grounding ---
    # 1a. No premature object appearance before geometric prerequisites are constructed
    premature_detail = ""
    if steps:
        for oid, o in obj_by_id.items():
            if o.get("origin") == "given" or o.get("type") in ("quantity", "solid", "curved_solid"):
                continue
            if o.get("visual_role") == "superseded_math_helper":
                continue
            fs_o = _first_step_of(oid)
            deps_check = list(dict.fromkeys([
                *(o.get("endpoint_ids") or ()),
                *(d for d in (o.get("visible_prerequisites") or ()) if obj_by_id.get(str(d), {}).get("type") not in ("quantity", "solid", "curved_solid")),
            ]))
            for dep in deps_check:
                if dep == oid or dep not in obj_by_id:
                    continue
                fs_dep = _first_step_of(str(dep))
                if fs_o < fs_dep:
                    premature_detail = f"Object {oid!r} first active at step {fs_o} before prerequisite {dep!r} at step {fs_dep}."
                    break
            if premature_detail:
                break
    layer_checks["L1_no_premature_object_appearance"] = not bool(premature_detail)
    if premature_detail:
        _lfail("L1_no_premature_object_appearance", "PREMATURE_OBJECT_APPEARANCE", premature_detail)

    # 1b. Independent exact coordinate validation of `angle_witness_meta`
    ang_geom_detail = ""
    chart_m = getattr(frame, "chart_metric", None)
    if chart_m is None:
        raw_cm = scene3d.get("chart_metric")
        if isinstance(raw_cm, list) and len(raw_cm) == 3:
            try:
                chart_m = M.Metric(tuple(tuple(Fraction(str(c)) for c in r) for r in raw_cm))
            except Exception:
                chart_m = None
    for st in steps:
        awm = st.get("angle_witness_meta")
        if not isinstance(awm, dict) or awm.get("arc_expected") is False:
            continue
        vid = awm.get("vertex_id") or awm.get("apex_id") or awm.get("foot_id")
        r1id, r2id = awm.get("ray1_id"), awm.get("ray2_id")
        v_obj = obj_by_id.get(str(vid)) if vid else None
        v_vec = _parse_vec(v_obj.get("xyz")) if v_obj else None
        if v_vec is None or not r1id or not r2id or str(r1id) not in obj_by_id or str(r2id) not in obj_by_id:
            ang_geom_detail = f"Step {st.get('step_index')} angle_witness_meta missing vertex/ray objects: {awm!r}"
            break

        def _ray_vec(ray_id: str, tip_id: Any) -> E.Vec3 | None:
            if isinstance(tip_id, str) and tip_id in obj_by_id:
                tv = _parse_vec(obj_by_id[tip_id].get("xyz"))
                if tv is not None:
                    return tv - v_vec
            ro = obj_by_id.get(ray_id) or {}
            eps = ro.get("endpoint_ids") or ()
            if len(eps) == 2 and str(vid) in eps:
                other = str(eps[1] if eps[0] == str(vid) else eps[0])
                ov = _parse_vec((obj_by_id.get(other) or {}).get("xyz"))
                if ov is not None:
                    return ov - v_vec
            return None

        d1 = _ray_vec(str(r1id), awm.get("tip1_id"))
        d2 = _ray_vec(str(r2id), awm.get("tip2_id"))
        if d1 is None or d2 is None or d1.is_zero() or d2.is_zero() or d1.cross(d2).is_zero():
            ang_geom_detail = f"Step {st.get('step_index')} angle_witness_meta rays degenerate/collinear: {awm!r}"
            break
        if awm.get("goal_kind") == "angle_line_plane" and awm.get("perp_foot_id") and awm.get("tip1_id"):
            h_vec = _parse_vec((obj_by_id.get(str(awm["perp_foot_id"])) or {}).get("xyz"))
            e_vec = _parse_vec((obj_by_id.get(str(awm["tip1_id"])) or {}).get("xyz"))
            if h_vec is None or e_vec is None or (e_vec - h_vec).is_zero():
                ang_geom_detail = f"Step {st.get('step_index')} angle_line_plane missing elevation/foot vector."
                break
            if chart_m is not None and _metric_dot(h_vec - v_vec, e_vec - h_vec, chart_m) != 0:
                ang_geom_detail = f"Step {st.get('step_index')} VH is not orthogonal to EH under Gram metric."
                break
    layer_checks["L1_angle_witness_geometry_valid"] = not bool(ang_geom_detail)
    if ang_geom_detail:
        _lfail("L1_angle_witness_geometry_valid", "INVALID_ANGLE_WITNESS_GEOMETRY", ang_geom_detail)

    # 1c. Independent plane <-> section binding verification
    bind_detail = ""
    closed_sections: list[tuple[str, int, dict[str, Any], E.Plane3 | None]] = []
    for o in objs:
        if o.get("origin") == "given" or o.get("producer") in ("cone_axial_section_witness", "sphere_foundation_great_circle"):
            continue
        if o.get("type") in ("section", "circle3", "ellipse3") or o.get("surface_role") == "SECTION_REGION":
            oid_sec = str(o["id"])
            sec_sidx = _first_step_of(oid_sec)
            # In incremental samples with `geometry_progress` (`closed: False` -> `CLOSE_SECTION`), use actual closure step!
            for i_s, st_s in enumerate(steps):
                si_s = int(st_s.get("step_index") if isinstance(st_s.get("step_index"), int) else i_s)
                if si_s < sec_sidx:
                    continue
                if "CLOSE_SECTION" in (st_s.get("formation_roles") or ()):
                    sec_sidx = si_s
                elif any(
                    isinstance(gp, dict) and gp.get("object_id") == oid_sec and gp.get("closed") is True
                    for gp in (st_s.get("geometry_progress") or ())
                ):
                    sec_sidx = si_s
            sec_pl: E.Plane3 | None = None
            poly_pts = o.get("polygon") or ()
            if isinstance(poly_pts, list) and len(poly_pts) >= 3:
                v0, v1, v2 = _parse_vec(poly_pts[0]), _parse_vec(poly_pts[1]), _parse_vec(poly_pts[2])
                if v0 and v1 and v2 and not (v1 - v0).cross(v2 - v0).is_zero():
                    sec_pl = E.Plane3.through(v0, v1, v2)
            elif o.get("center") and o.get("normal"):
                cv, nv = _parse_vec(o.get("center")), _parse_vec(o.get("normal"))
                if cv and nv and not nv.is_zero():
                    sec_pl = E.Plane3(point=cv, normal=nv)
            closed_sections.append((str(o["id"]), sec_sidx, o, sec_pl))
    for oid_sec, _ss, so_sec, sec_pl in closed_sections:
        sec_deps = [str(d) for d in (so_sec.get("depends") or ())]
        if so_sec.get("producer") == "op.polyhedron_plane_section":
            has_plane_dep = any(obj_by_id.get(dep, {}).get("type") == "plane3" for dep in sec_deps)
            if not has_plane_dep:
                bind_detail = f"Polyhedron section {oid_sec!r} lacks a bound plane3 dependency in depends={sec_deps!r}."
                break
        for dep in sec_deps:
            po_cut = obj_by_id.get(dep)
            if po_cut and po_cut.get("visual_role") == "cutting_plane" and sec_pl is not None:
                p_cut = _parse_vec(po_cut.get("point"))
                n_cut = _parse_vec(po_cut.get("normal"))
                if p_cut is not None and n_cut is not None:
                    if not n_cut.cross(sec_pl.normal).is_zero() or sec_pl.signed_eval(p_cut) != 0:
                        bind_detail = f"Cutting plane {dep!r} is not coplanar with section {oid_sec!r}."
                        break
        if bind_detail:
            break
    layer_checks["L1_plane_section_binding_sound"] = not bool(bind_detail)
    if bind_detail:
        _lfail("L1_plane_section_binding_sound", "PLANE_SECTION_BINDING_MISMATCH", bind_detail)

    # --- Layer 2: Pedagogical Lifecycle ---
    poly = getattr(frame, "polyhedron", None) if frame is not None else None
    # 2a. Cutting plane retirement unless exterior intersection witness point exists
    cut_ret_detail = ""
    for oid, o in obj_by_id.items():
        if o.get("visual_role") != "cutting_plane":
            continue
        fs_c = _first_step_of(oid)
        matched_c = [
            (sid, s_idx, s_obj)
            for sid, s_idx, s_obj, s_pl in closed_sections
            if s_idx > fs_c and (
                oid in (s_obj.get("depends") or ())
                or oid in ((steps[s_idx].get("depends_on") or ()) if 0 <= s_idx < len(steps) else ())
                or (
                    s_pl is not None
                    and _parse_vec(o.get("point")) is not None
                    and _parse_vec(o.get("normal")) is not None
                    and _parse_vec(o.get("normal")).cross(s_pl.normal).is_zero()
                    and s_pl.signed_eval(_parse_vec(o.get("point"))) == 0
                )
            )
        ]
        if not matched_c:
            continue
        _sid_m, sec_step_m, _so_m = max(matched_c, key=lambda x: x[1])
        # Only closed interior polyhedron polygon sections retire their cutting plane on `sec_step_m`;
        # curved-solid/sphere circular & elliptical sections keep `(P)` active on the section step itself.
        if poly is None or _so_m.get("type") != "section":
            continue
        has_ext = False
        if poly is not None:
            for p_o in objs:
                if p_o.get("type") != "point3" or not p_o.get("xyz"):
                    continue
                if _first_step_of(str(p_o["id"])) > sec_step_m:
                    continue
                if oid in (p_o.get("depends") or ()) or str(p_o.get("producer") or "") == "section.edge_intersection":
                    if _point_strictly_outside_polyhedron_coords(poly, p_o.get("xyz")):
                        has_ext = True
                        break
        if not has_ext and _is_active_at(o, sec_step_m):
            cut_ret_detail = f"Cutting plane {oid!r} (first_step={fs_c}) stays active at closed interior section step {sec_step_m}."
            break
    layer_checks["L2_cutting_plane_retired_on_closed_interior_section"] = not bool(cut_ret_detail)
    if cut_ret_detail:
        _lfail("L2_cutting_plane_retired_on_closed_interior_section", "UNRETIRED_CUTTING_PLANE_AFTER_SECTION_CLOSED", cut_ret_detail)

    # 2b. Circumsphere scaffolding must retire before multi-step circumsphere build
    circ_ret_detail = ""
    sph_objs = [
        o for o in objs
        if o.get("origin") != "given"
        and (o.get("type") == "sphere3" or (o.get("type") == "curved_solid" and o.get("curved_kind") == "ball"))
    ]
    if sph_objs:
        sph_step = max(_first_step_of(str(so["id"])) for so in sph_objs)
        ctr_ids = {
            str(d) for so in sph_objs for d in (so.get("depends") or ())
            if obj_by_id.get(str(d), {}).get("type") == "point3"
        }
        for oid, o in obj_by_id.items():
            if o.get("origin") == "given" or oid in ctr_ids or oid.startswith("seg_circ_radius_"):
                continue
            prod_op = str((o.get("source") or {}).get("producing_operation_id") or "")
            is_scaff = (
                o.get("type") == "plane3"
                and (
                    oid.startswith(("bis_", "mp_tt_"))
                    or prod_op == "op.plane_through_point_perp_line"
                )
            )
            if is_scaff and o.get("visual_role") == "construction_helper":
                fs_s = _first_step_of(oid)
                if fs_s < sph_step and _is_active_at(o, sph_step):
                    circ_ret_detail = f"Circumsphere scaffolding {oid!r} (first_step={fs_s}) remains active on sphere step {sph_step}."
                    break
    layer_checks["L2_circumsphere_scaffolding_retired"] = not bool(circ_ret_detail)
    if circ_ret_detail:
        _lfail("L2_circumsphere_scaffolding_retired", "UNRETIRED_CIRCUMSPHERE_SCAFFOLDING", circ_ret_detail)

    # 2c. Direct goal witnesses must remain active during owning goal observation step
    witness_ret_detail = ""
    for st in steps:
        sidx = int(st.get("step_index") or 0)
        for rid in st.get("readout_ids") or ():
            q_o = obj_by_id.get(str(rid))
            if q_o is None:
                continue
            ann = q_o.get("annotation") if isinstance(q_o.get("annotation"), dict) else {}
            subj_ids = list(ann.get("subject_ids") or ())
            for wid in subj_ids:
                wo = obj_by_id.get(str(wid))
                if wo is None or wo.get("type") == "quantity" or wo.get("visual_role") in ("superseded_math_helper", "cutting_plane", "solid_face_plane"):
                    continue
                if wo.get("visual_role") == "goal_witness" and not _is_active_at(wo, sidx):
                    witness_ret_detail = f"Direct goal witness {wid!r} hidden during owning readout step {sidx} ({rid})."
                    break
            if witness_ret_detail:
                break
        if witness_ret_detail:
            break
    layer_checks["L2_goal_witness_active_during_goal"] = not bool(witness_ret_detail)
    if witness_ret_detail:
        _lfail("L2_goal_witness_active_during_goal", "PREMATURE_GOAL_WITNESS_RETIREMENT", witness_ret_detail)

    # 2d. Cross-goal auxiliary leak across derived helpers / segment3 helpers
    cg_aux_detail = ""
    goal_count = len({r for st in steps for r in (st.get("readout_ids") or ())})
    if goal_count >= 2:
        for i, st in enumerate(steps):
            sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i)
            if st.get("pedagogical_category") == "given":
                continue
            st_groups = {str(g) for g in (st.get("active_goal_groups") or ())}
            if not st_groups:
                continue
            for oid, o in obj_by_id.items():
                if o.get("origin") == "given":
                    continue
                if o.get("visual_role") not in ("construction_helper", "cutting_plane", "solid_face_plane"):
                    continue
                if not _is_active_at(o, sidx):
                    continue
                vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else {}
                obj_groups = {str(g) for g in (vlc.get("goal_group_ids") or ())}
                if obj_groups and not (obj_groups & st_groups):
                    cg_aux_detail = f"Auxiliary object {oid!r} owned by {sorted(obj_groups)} still active during unrelated step {sidx} goals {sorted(st_groups)}."
                    break
            if cg_aux_detail:
                break
    layer_checks["L2_cross_goal_auxiliary_isolated"] = not bool(cg_aux_detail)
    if cg_aux_detail:
        _lfail("L2_cross_goal_auxiliary_isolated", "CROSS_GOAL_AUXILIARY_LEAK", cg_aux_detail)

    # 2e. Reused object reactivation across retired intervals
    react_detail = ""
    retired_seen: dict[str, int] = {}
    for i, st in enumerate(steps):
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i)
        for rid in st.get("retired_ids") or ():
            retired_seen.setdefault(str(rid), sidx)
        refs_need = set(st.get("focus_ids") or ()) | set(st.get("highlighted_ids") or ())
        if st.get("presentation_role") == "CONSTRUCTION" and not (
            (st.get("angle_witness_meta") and any(obj_by_id.get(c, {}).get("type") == "segment3" for c in (st.get("created_ids") or ())))
        ):
            refs_need |= set(st.get("depends_on") or ())
        for oid_need in refs_need:
            o = obj_by_id.get(str(oid_need))
            if o is None or o.get("type") in ("quantity", "solid", "curved_solid") or o.get("visual_role") == "superseded_math_helper":
                continue
            if o.get("visual_role") in ("cutting_plane", "solid_face_plane"):
                continue
            if str(oid_need) in retired_seen and sidx > retired_seen[str(oid_need)]:
                if not _is_active_at(o, sidx):
                    react_detail = f"Object {oid_need!r} retired at step {retired_seen[str(oid_need)]} is required at step {sidx} without reactivation."
                    break
        if react_detail:
            break
    layer_checks["L2_reused_object_reactivated"] = not bool(react_detail)
    if react_detail:
        _lfail("L2_reused_object_reactivated", "MISSING_REUSED_OBJECT_REACTIVATION", react_detail)

    # --- Layer 3: Visual Witness Completeness ---
    ang_miss_detail = ""
    if proof_graph is not None and chart_m is not None:
        for nd in proof_graph.nodes:
            if nd.node_type != "GOAL":
                continue
            gk = str((nd.geometry_context or {}).get("goal_kind") or "")
            if gk not in ("angle_line_plane", "angle_plane_plane", "dihedral_angle"):
                continue
            # Check non-degenerate angle using exact geometry when resolvable
            ops = (nd.geometry_context or {}).get("operands") if isinstance((nd.geometry_context or {}).get("operands"), dict) else {}
            pts_pg = {oid: po.exact_value for oid, po in proof_graph.objects.items() if po.object_kind == "point3" and isinstance(po.exact_value, E.Vec3)}
            if frame is not None:
                pts_pg = {**frame.points, **pts_pg}
            is_non_deg = True
            if gk == "angle_line_plane" and frame is not None:
                _, lval = _resolve_line_from_operand(ops.get("line"), pts_pg, proof_graph, frame)
                _, pval = _resolve_plane_from_operand(ops.get("plane"), pts_pg, proof_graph, frame)
                if lval is not None and pval is not None:
                    with M.using(chart_m):
                        s2 = MS.sin_sq_line_plane(lval, pval)
                    if s2 == 0 or s2 == 1:
                        is_non_deg = False
            if not is_non_deg:
                continue
            matched_awm = any(
                isinstance(st.get("angle_witness_meta"), dict)
                and st["angle_witness_meta"].get("arc_expected") is not False
                and bool(st["angle_witness_meta"].get("ray1_id"))
                and bool(st["angle_witness_meta"].get("ray2_id"))
                and (st["angle_witness_meta"].get("vertex_id") or st["angle_witness_meta"].get("apex_id") or st["angle_witness_meta"].get("foot_id"))
                and _is_active_at(obj_by_id[str(st["angle_witness_meta"]["ray1_id"])], int(st.get("step_index") or i))
                and _is_active_at(obj_by_id[str(st["angle_witness_meta"]["ray2_id"])], int(st.get("step_index") or i))
                for i, st in enumerate(steps)
                if str((st.get("angle_witness_meta") or {}).get("ray1_id") or "") in obj_by_id
                and str((st.get("angle_witness_meta") or {}).get("ray2_id") or "") in obj_by_id
            )
            if not matched_awm:
                ang_miss_detail = f"Non-degenerate goal {nd.node_id} ({gk}) lacks complete visible angle_witness_meta."
                break
    layer_checks["L3_target_angle_witness_complete"] = not bool(ang_miss_detail)
    if ang_miss_detail:
        _lfail("L3_target_angle_witness_complete", "MISSING_TARGET_ANGLE_WITNESS", ang_miss_detail)

    # --- Layer 4: Copy & 4-tier Advisory ---
    for i, st in enumerate(steps):
        lt = str(st.get("learner_text") or "").strip()
        if len(lt) > 150:
            advisories.append({
                "code": "STEP_VERBOSITY_ADVISORY",
                "severity": SEVERITY_ADVISORY,
                "detail": f"Step {st.get('step_index', i)} Cấp 1 title has {len(lt)} chars (>150); consider tightening.",
            })
    layer_checks["L4_copy_advisory_checked"] = True

    # --- Layer 5: State Reversibility & Cross-Layer Consistency ---
    orphan_marker_detail = ""
    multi_leak_detail = ""
    for i, st in enumerate(steps):
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i)
        awm = st.get("angle_witness_meta")
        check_refs = list(st.get("focus_ids") or ()) + list(st.get("highlighted_ids") or ())
        if isinstance(awm, dict):
            for ak in ("vertex_id", "apex_id", "foot_id", "ray1_id", "ray2_id"):
                if isinstance(awm.get(ak), str):
                    check_refs.append(str(awm[ak]))
        for rid_ref in check_refs:
            ro = obj_by_id.get(str(rid_ref))
            if ro is not None and ro.get("type") not in ("quantity", "solid", "curved_solid") and not _is_active_at(ro, sidx):
                orphan_marker_detail = f"Step {sidx} references hidden/inactive object {rid_ref!r} in focus/highlight/angle_witness_meta."
                break
        if orphan_marker_detail:
            break
    layer_checks["L5_no_orphan_label_or_marker_on_hidden"] = not bool(orphan_marker_detail)
    if orphan_marker_detail:
        _lfail("L5_no_orphan_label_or_marker_on_hidden", "ORPHAN_LABEL_OR_MARKER_ON_HIDDEN_OBJECT", orphan_marker_detail)

    for oid, o in obj_by_id.items():
        if o.get("type") == "quantity":
            continue
        vlc = o.get("visibility_lifecycle")
        if not isinstance(vlc, dict):
            continue
        wins = vlc.get("active_windows")
        if isinstance(wins, list):
            if o.get("visual_role") == "superseded_math_helper" and len(wins) > 0:
                multi_leak_detail = f"Superseded helper {oid!r} has non-empty active_windows={wins!r}."
                break
            prev_end = -1
            for w in wins:
                if not isinstance(w, (list, tuple)) or len(w) != 2 or int(w[0]) > int(w[1]) or int(w[0]) <= prev_end:
                    multi_leak_detail = f"Invalid or overlapping active_windows on {oid!r}: {wins!r}."
                    break
                prev_end = int(w[1])
            if multi_leak_detail:
                break
            if len(wins) >= 1 and o.get("visual_role") != "superseded_math_helper":
                ha = vlc.get("hide_after_step")
                expected_reap = [k for w in wins[1:] for k in range(int(w[0]), int(w[1]) + 1)]
                actual_reap = [int(x) for x in (vlc.get("reappear_steps") or ())]
                if actual_reap != expected_reap:
                    multi_leak_detail = f"reappear_steps mismatch on {oid!r}: actual={actual_reap} expected={expected_reap}"
                    break
                if int(wins[0][1]) < last_step_idx and ha != int(wins[0][1]):
                    multi_leak_detail = f"hide_after_step mismatch on {oid!r}: ha={ha!r} vs active_windows[0][1]={wins[0][1]}"
                    break
    layer_checks["L5_lifecycle_fields_consistent"] = not bool(multi_leak_detail)
    if multi_leak_detail:
        _lfail("L5_lifecycle_fields_consistent", "INCONSISTENT_MULTIPLAN_STATE_LEAK", multi_leak_detail)

    return layer_checks, layer_issues, advisories


_MISSTATED_THREE_PERP_RE = re.compile(
    r"vuông\s+góc\s+với\s+(?:toàn\s+bộ\s+)?mặt\s+phẳng[^.]{0,100}mọi\s+đường\s+thẳng[^.]{0,80}định\s+lý\s+ba\s+đường\s+vuông\s+góc",
    re.IGNORECASE | re.UNICODE,
)


def _audit_construction_sequence_quality(
    scene3d: dict[str, Any],
    frame: InitialGeometryFrame | None,
    proof_graph: ConstructionProofGraph | None,
) -> tuple[dict[str, bool], list[dict[str, str]]]:
    """Shared construction sequence quality audit enforcing §4 causal/visual/pedagogical coherence."""
    objs = [o for o in (scene3d.get("objects") or ()) if isinstance(o, dict) and o.get("id")]
    obj_by_id = {str(o["id"]): o for o in objs}
    steps = [st for st in ((scene3d.get("formation") or {}).get("steps") or ()) if isinstance(st, dict)]
    seq_checks: dict[str, bool] = {}
    seq_issues: list[dict[str, str]] = []

    def _sfail(check_name: str, code: str, detail: str) -> None:
        seq_checks[check_name] = False
        seq_issues.append({
            "code": code,
            "check": check_name,
            "severity": classify_presentation_issue_severity(code),
            "detail": detail,
        })

    def _is_active_at(o: dict[str, Any], sidx: int, vis_ids_set: set[str] | None = None) -> bool:
        if o.get("visual_role") == "superseded_math_helper":
            return False
        oid_c = str(o.get("id") or "")
        vlc = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else None
        if vlc is not None:
            if vlc.get("hide_after_step") == -1:
                return False
            wins = vlc.get("active_windows")
            if isinstance(wins, list):
                return any(isinstance(w, (list, tuple)) and len(w) >= 2 and int(w[0]) <= sidx <= int(w[1]) for w in wins)
            fs = int(vlc.get("first_step") or 0)
            if sidx < fs:
                return False
            reap = {int(x) for x in (vlc.get("reappear_steps") or ())}
            if sidx in reap:
                return True
            ha = vlc.get("hide_after_step")
            if isinstance(ha, int) and sidx > ha:
                return False
            return True
        if vis_ids_set is not None:
            return oid_c in vis_ids_set
        return True

    # 1. active_segment_endpoints_active: every active segment3 must have active point3 endpoints at step k
    seg_ep_detail = ""
    for i_s, st in enumerate(steps):
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i_s)
        vis_set = {str(x) for x in (st.get("visible_ids") or ())}
        for oid_s in vis_set:
            so = obj_by_id.get(oid_s)
            if so is None or so.get("type") != "segment3":
                continue
            if not _is_active_at(so, sidx, vis_set):
                continue
            for ep in so.get("endpoint_ids") or ():
                ep_o = obj_by_id.get(str(ep))
                if ep_o is not None and ep_o.get("type") == "point3":
                    if str(ep) not in vis_set or not _is_active_at(ep_o, sidx, vis_set):
                        seg_ep_detail = (
                            f"Step {sidx}: active segment {oid_s!r} references inactive/hidden endpoint {ep!r}."
                        )
                        break
            if seg_ep_detail:
                break
        if seg_ep_detail:
            break
    seq_checks["active_segment_endpoints_active"] = not bool(seg_ep_detail)
    if seg_ep_detail:
        _sfail("active_segment_endpoints_active", "ACTIVE_SEGMENT_WITH_INACTIVE_ENDPOINT", seg_ep_detail)

    # 2. mentioned_symbols_active_at_step: derived point symbols (and their incident segments) named in a step's
    # learner_text or pedagogical_subtitle must already exist and be active at that step (never future or retired).
    sym_active_detail = ""
    pt_objs_by_sym: dict[str, list[dict[str, Any]]] = {}
    for o in objs:
        if o.get("type") != "point3":
            continue
        sym = str(o.get("display_label") or o.get("notation") or "").strip()
        if sym and re.fullmatch(r"[A-Z][0-9'′₁₂₃₄₅₆₇₈₉]*", sym):
            pt_objs_by_sym.setdefault(sym, []).append(o)
    plane_or_sphere_syms = {
        str(o.get("display_label") or o.get("notation") or "").strip("() ")
        for o in objs
        if o.get("type") in ("plane3", "sphere3", "curved_solid")
    }
    # Map segment notation (e.g. "IH", "HI") to point3 endpoints
    seg_notations_by_pt: dict[str, set[str]] = {}
    for o in objs:
        if o.get("type") != "segment3":
            continue
        eps = [str(e) for e in (o.get("endpoint_ids") or ()) if str(e) in obj_by_id]
        if len(eps) != 2:
            continue
        s0 = str(obj_by_id[eps[0]].get("display_label") or obj_by_id[eps[0]].get("notation") or "").strip()
        s1 = str(obj_by_id[eps[1]].get("display_label") or obj_by_id[eps[1]].get("notation") or "").strip()
        if s0 and s1 and s0 != s1:
            for ep_id in eps:
                seg_notations_by_pt.setdefault(ep_id, set()).update((f"{s0}{s1}", f"{s1}{s0}"))

    for i_s, st in enumerate(steps):
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i_s)
        vis_set = {str(x) for x in (st.get("visible_ids") or ())}
        prose = " ".join(
            str(st.get(k) or "") for k in ("learner_text", "pedagogical_subtitle")
        ).strip()
        if not prose:
            continue
        # Strip parenthesized plane/sphere/solid symbols like "(S)", "(P)", "(SBC)" when checking standalone point mentions
        prose_no_parens = re.sub(r"\([^)]*\)", " ", prose)
        for sym, pt_list in pt_objs_by_sym.items():
            # Only guard symbols whose point objects are ALL derived/non-given (avoid false positives on generic prose letters)
            if not any(p.get("origin") != "given" for p in pt_list):
                continue
            if any(str(p["id"]) in vis_set and _is_active_at(p, sidx, vis_set) for p in pt_list):
                continue
            # None of the point3 objects bearing `sym` are active at step `sidx`!
            # Check explicit standalone point reference (excluding formulas like `S =`, `V =`, `R =`, `d(...)`)
            esc = re.escape(sym)
            pt_ref_re = re.compile(
                rf"(?:điểm|tại|qua|từ|trung\s+điểm|chân|tâm|tiếp\s+điểm|hình\s+chiếu|giao\s+điểm)\s+{esc}(?![A-Za-zÀ-Ỹà-ỹ0-9'′_₁₂₃₄₅₆₇₈₉])",
                re.IGNORECASE | re.UNICODE,
            )
            hit_reason = ""
            if pt_ref_re.search(prose_no_parens):
                # Do not flag "(S)" / sphere/plane label collision when preceded by "mặt cầu" or "mặt phẳng"
                if not (sym in plane_or_sphere_syms and re.search(rf"(?:mặt\s+cầu|mặt\s+phẳng|hình)\s+\(?{esc}\)?", prose, re.IGNORECASE)):
                    hit_reason = f"standalone point symbol {sym!r}"
            if not hit_reason:
                for p_o in pt_list:
                    for seg_not in sorted(seg_notations_by_pt.get(str(p_o["id"]), ())):
                        if re.search(rf"(?<![A-Za-zÀ-Ỹà-ỹ0-9'′_₁₂₃₄₅₆₇₈₉]){re.escape(seg_not)}(?![A-Za-zÀ-Ỹà-ỹ0-9'′_₁₂₃₄₅₆₇₈₉])", prose_no_parens):
                            hit_reason = f"segment {seg_not!r} using inactive point {sym!r}"
                            break
                    if hit_reason:
                        break
            if hit_reason:
                sym_active_detail = f"Step {sidx} mentions {hit_reason} while {[p['id'] for p in pt_list]} is not active."
                break
        if sym_active_detail:
            break
    seq_checks["mentioned_symbols_active_at_step"] = not bool(sym_active_detail)
    if sym_active_detail:
        _sfail("mentioned_symbols_active_at_step", "STEP_MENTIONS_INACTIVE_SYMBOL", sym_active_detail)

    # 3. no_unused_presentation_auxiliaries: every non-given construction_helper must serve at least one step or witness
    unused_aux_detail = ""
    all_step_refs: set[str] = set()
    for st in steps:
        for rk in ("created_ids", "focus_ids", "highlighted_ids", "depends_on"):
            all_step_refs.update(str(x) for x in (st.get(rk) or ()))
        awm = st.get("angle_witness_meta")
        if isinstance(awm, dict):
            for av in awm.values():
                if isinstance(av, str):
                    all_step_refs.add(av)
    all_obj_deps: set[str] = set()
    for o in objs:
        for dk in ("depends", "visible_prerequisites", "computational_depends", "endpoint_ids"):
            all_obj_deps.update(str(x) for x in (o.get(dk) or ()))
        pw = o.get("perpendicular_witness")
        if isinstance(pw, dict):
            for pk in ("from", "foot_id", "on", "plane_id"):
                if isinstance(pw.get(pk), str):
                    all_obj_deps.add(str(pw[pk]))
    for o in objs:
        oid_a = str(o.get("id") or "")
        if o.get("origin") == "given" or o.get("visual_role") != "construction_helper":
            continue
        if o.get("producer") == "sphere_foundation_great_circle" or "edge_line_ref" in (o.get("display_group") or ()):
            continue
        if oid_a not in all_step_refs and oid_a not in all_obj_deps:
            unused_aux_detail = f"Construction helper {oid_a!r} (producer={o.get('producer')!r}) is never referenced by any step or object."
            break
    seq_checks["no_unused_presentation_auxiliaries"] = not bool(unused_aux_detail)
    if unused_aux_detail:
        _sfail("no_unused_presentation_auxiliaries", "UNUSED_PRESENTATION_AUXILIARY", unused_aux_detail)

    # 4. perpendicular_claim_non_circular_grounding: guard against misstated perpendicularity theorems
    perp_thm_detail = ""
    for i_s, st in enumerate(steps):
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i_s)
        for fk in ("pedagogical_subtitle", "justification_text"):
            txt_p = str(st.get(fk) or "")
            if txt_p and _MISSTATED_THREE_PERP_RE.search(txt_p):
                perp_thm_detail = f"Step {sidx} {fk} falsely cites 'định lý ba đường vuông góc' for d ⊥ (P) ⇒ d ⊥ a."
                break
        if perp_thm_detail:
            break
    seq_checks["perpendicular_claim_non_circular_grounding"] = not bool(perp_thm_detail)
    if perp_thm_detail:
        _sfail("perpendicular_claim_non_circular_grounding", "MISSTATED_PERPENDICULAR_THEOREM", perp_thm_detail)

    return seq_checks, seq_issues


def _point_strictly_outside_polyhedron_coords(poly: S.Polyhedron, pt_coords: Any) -> bool:
    if not isinstance(pt_coords, (list, tuple)) or len(pt_coords) != 3 or not poly.vertices:
        return False
    try:
        pv = E.Vec3(*(Fraction(str(c)) for c in pt_coords))
        cen = E.Vec3(
            sum((v.x for v in poly.vertices), Fraction(0)) / Fraction(len(poly.vertices)),
            sum((v.y for v in poly.vertices), Fraction(0)) / Fraction(len(poly.vertices)),
            sum((v.z for v in poly.vertices), Fraction(0)) / Fraction(len(poly.vertices)),
        )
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


def normalize_official_sample_semantic_contract(scene3d: dict[str, Any]) -> dict[str, Any]:
    """Idempotent non-fabricating semantic contract normalizer for the 22 official samples & legacy envelopes.

    Derives `visual_role`, `active_windows`, `hide_after_step`, `reappear_steps`, `retired_ids`, and
    `semantic_presentation_contract` solely from existing `formation.steps`, `events`, and geometry without
    mutating `visible_ids` or fabricating `point_provenance`.
    """
    if not isinstance(scene3d, dict):
        return scene3d
    objs = list(scene3d.get("objects") or ())
    steps = list((scene3d.get("formation") or {}).get("steps") or ())
    events = list(scene3d.get("events") or ())
    if not objs or not steps:
        return scene3d
    spc = scene3d.get("semantic_presentation_contract")
    already_normalized_all = (
        isinstance(spc, dict)
        and bool(spc.get("schema_version"))
        and all(
            o.get("type") == "quantity"
            or (isinstance(o.get("visibility_lifecycle"), dict) and "active_windows" in o["visibility_lifecycle"])
            for o in objs
            if isinstance(o, dict)
        )
    )
    if already_normalized_all and (
        spc.get("adapter_mode") != "official_sample_normalized"
        or spc.get("helper_lifecycle_unified") is True
    ):
        return scene3d

    obj_by_id = {str(o.get("id")): o for o in objs if isinstance(o, dict) and o.get("id")}
    last_step_idx = len(steps) - 1
    solid_obj = next((o for o in objs if isinstance(o, dict) and o.get("type") == "solid"), None)

    primary_polyhedron: S.Polyhedron | None = None
    has_exterior_pt = False
    if solid_obj and isinstance(solid_obj.get("vertices"), list) and isinstance(solid_obj.get("faces"), list):
        try:
            s_verts = [E.Vec3(*(Fraction(str(c)) for c in v)) for v in solid_obj["vertices"]]
            s_poly = S.Polyhedron(vertices=tuple(s_verts), faces=tuple(tuple(int(i) for i in f) for f in solid_obj["faces"]))
            if solid_obj.get("authoritative") is not False and solid_obj.get("producer") == "construct_solid":
                primary_polyhedron = s_poly
            cen = E.Vec3(
                sum((v.x for v in s_poly.vertices), Fraction(0)) / len(s_poly.vertices),
                sum((v.y for v in s_poly.vertices), Fraction(0)) / len(s_poly.vertices),
                sum((v.z for v in s_poly.vertices), Fraction(0)) / len(s_poly.vertices),
            )
            face_pls = [
                E.Plane3.through(s_poly.vertices[f[0]], s_poly.vertices[f[1]], s_poly.vertices[f[2]])
                for f in s_poly.faces if len(f) >= 3
            ]
            for o in objs:
                if o.get("type") != "point3" or not isinstance(o.get("xyz"), list) or len(o["xyz"]) != 3:
                    continue
                pv = E.Vec3(*(Fraction(str(c)) for c in o["xyz"]))
                for pl_f in face_pls:
                    sc_v = pl_f.signed_eval(cen)
                    sp_v = pl_f.signed_eval(pv)
                    if sc_v != 0 and sp_v != 0 and ((sc_v > 0) != (sp_v > 0)):
                        has_exterior_pt = True
                        break
                if has_exterior_pt:
                    break
        except Exception:
            has_exterior_pt = False

    first_step_by_id: dict[str, int] = {}
    active_steps_by_id: dict[str, set[int]] = {}
    section_step: int | None = None
    section_closed_step: int | None = None
    sph_built_step: int | None = None

    for i, st in enumerate(steps):
        if not isinstance(st, dict):
            continue
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i)
        prev_vis = set(steps[i - 1].get("visible_ids") or ()) if i > 0 and isinstance(steps[i - 1], dict) else set()
        vis_list = list(st.get("visible_ids") or ())
        for vid in vis_list:
            first_step_by_id.setdefault(str(vid), sidx)
        new_at_step = [str(v) for v in vis_list if v not in prev_vis]
        ev = events[i] if i < len(events) and isinstance(events[i], dict) else {}
        touched = (
            set(st.get("focus_ids") or ())
            | set(st.get("created_ids") or ())
            | set(st.get("highlighted_ids") or ())
            | set(st.get("readout_ids") or ())
            | ({str(ev["object"])} if ev.get("object") else set())
            | {str(x) for x in (ev.get("objects") or ())}
        )
        for tid in touched:
            active_steps_by_id.setdefault(str(tid), set()).add(sidx)
        if "CLOSE_SECTION" in (st.get("formation_roles") or ()) or any(
            obj_by_id.get(c, {}).get("surface_role") != "BASE_REGION"
            and obj_by_id.get(c, {}).get("producer") != "sphere_foundation_great_circle"
            and (obj_by_id.get(c, {}).get("type") in ("section", "circle3") or obj_by_id.get(c, {}).get("surface_role") == "SECTION_REGION")
            for c in new_at_step
        ):
            section_step = sidx
        if section_closed_step is None and any(
            item.get("closed") for item in st.get("geometry_progress") or () if isinstance(item, dict)
        ):
            section_closed_step = sidx
        if any(
            (obj_by_id.get(c, {}).get("type") == "sphere3" or (obj_by_id.get(c, {}).get("type") == "curved_solid" and obj_by_id.get(c, {}).get("curved_kind") == "ball"))
            and first_step_by_id.get(c) != 0
            for c in new_at_step
        ):
            sph_built_step = sidx

    if section_closed_step is not None:
        section_step = section_closed_step
    solid_face_keys = collect_solid_boundary_plane_keys(poly=primary_polyhedron, scene_objs=objs)
    finite_edge_pairs: set[frozenset[str]] = set()
    non_qty_consumers_by_id: dict[str, set[str]] = {}
    base_poly_plane_keys: set[tuple[Any, ...]] = set()
    solid_edge_pairs: set[frozenset[str]] = set()
    solid_vertex_ids: set[str] = set()
    if solid_obj and isinstance(solid_obj.get("vertex_ids"), list) and isinstance(solid_obj.get("faces"), list):
        s_vids = [str(v) for v in solid_obj["vertex_ids"]]
        solid_vertex_ids.update(s_vids)
        for f in solid_obj["faces"]:
            if not isinstance(f, list) or len(f) < 3:
                continue
            for idx in range(len(f)):
                ia, ib = f[idx], f[(idx + 1) % len(f)]
                if isinstance(ia, int) and isinstance(ib, int) and 0 <= ia < len(s_vids) and 0 <= ib < len(s_vids) and ia != ib:
                    pair_se = frozenset((s_vids[ia], s_vids[ib]))
                    finite_edge_pairs.add(pair_se)
                    solid_edge_pairs.add(pair_se)
    for co in objs:
        if not isinstance(co, dict) or not co.get("id"):
            continue
        ctype = co.get("type")
        if ctype == "segment3":
            eps = co.get("endpoint_ids") or co.get("depends") or ()
            if len(eps) == 2 and eps[0] != eps[1]:
                finite_edge_pairs.add(frozenset((str(eps[0]), str(eps[1]))))
        elif ctype in ("polygon3", "section"):
            vids = list(co.get("vertex_ids") or ())
            for idx in range(len(vids)):
                a, b = str(vids[idx]), str(vids[(idx + 1) % len(vids)])
                if a != b:
                    finite_edge_pairs.add(frozenset((a, b)))
            if ctype == "polygon3" and "CONSTRUCT_BASE" in (co.get("formation_roles") or ()) and len(vids) >= 3:
                pts_b: list[E.Vec3] = []
                for vid in vids:
                    pt_o = obj_by_id.get(vid)
                    if isinstance(pt_o, dict) and isinstance(pt_o.get("xyz"), list) and len(pt_o["xyz"]) == 3:
                        try:
                            pts_b.append(E.Vec3(*(Fraction(str(c)) for c in pt_o["xyz"])))
                        except Exception:
                            pass
                if len(pts_b) >= 3:
                    p0 = pts_b[0]
                    for j in range(1, len(pts_b) - 1):
                        if not (pts_b[j] - p0).cross(pts_b[j + 1] - p0).is_zero():
                            try:
                                base_poly_plane_keys.add(canonical_plane_key(E.Plane3.through(p0, pts_b[j], pts_b[j + 1])))
                            except Exception:
                                pass
                            break
        if ctype != "quantity" and not co.get("parent"):
            for dep in co.get("depends") or ():
                non_qty_consumers_by_id.setdefault(str(dep), set()).add(str(co["id"]))
    # Identify derived-sphere clutter scaffolding (mediator planes + their exclusive helpers + base construction diagonals)
    # purely from dependency structure while RETAINING essential geometric basis witnesses (base circumcenter `O` and
    # circumsphere axis `Δ` / `truc`) so the completion step preserves how the sphere center is determined.
    derived_sphere_ids: set[str] = set()
    circumsphere_center_ids: set[str] = set()
    circumsphere_scaffolding_ids: set[str] = set()
    if sph_built_step is not None:
        for oid_s, o_s in obj_by_id.items():
            if (
                (o_s.get("type") == "sphere3" or (o_s.get("type") == "curved_solid" and o_s.get("curved_kind") == "ball"))
                and first_step_by_id.get(oid_s, 0) > 0
            ):
                derived_sphere_ids.add(oid_s)
                anchor_s = o_s.get("anchor") or o_s.get("center")
                for dep_s in o_s.get("depends") or ():
                    dep_o = obj_by_id.get(str(dep_s))
                    if dep_o and dep_o.get("type") == "point3":
                        if not anchor_s or dep_o.get("xyz") == anchor_s:
                            circumsphere_center_ids.add(str(dep_s))
        sink_ids = derived_sphere_ids | circumsphere_center_ids
        # 1. Seed with auxiliary mediator planes (plane3 feeding only the sphere / its center, not coinciding with a solid face)
        #    AND mediator-plane intersection lines (line3 whose depends are >=2 non-solid-face planes),
        #    never seeding a base circumcircle axis constructed through base circumcenter O ⊥ base plane.
        def _is_mediator_plane(cand: dict[str, Any] | None) -> bool:
            return bool(
                cand
                and cand.get("type") == "plane3"
                and not cand.get("coincides_with_solid_face")
                and cand.get("origin") not in ("given", "free")
                and "target" not in (cand.get("display_group") or ())
            )

        for oid_c, o_c in obj_by_id.items():
            if first_step_by_id.get(oid_c, 0) >= sph_built_step:
                continue
            cons_c = non_qty_consumers_by_id.get(oid_c, set())
            if not cons_c or not (cons_c <= sink_ids):
                continue
            if _is_mediator_plane(o_c):
                circumsphere_scaffolding_ids.add(oid_c)
            elif (
                o_c.get("type") == "line3"
                and o_c.get("origin") not in ("given", "free")
                and sum(1 for d in (o_c.get("depends") or ()) if _is_mediator_plane(obj_by_id.get(str(d)))) >= 2
            ):
                circumsphere_scaffolding_ids.add(oid_c)
        # 2. Propagate backwards ONLY through objects whose non-quantity consumers are exclusively mediator planes / already retired scaffolding
        changed_scaf = True
        while changed_scaf:
            changed_scaf = False
            for oid_c, o_c in obj_by_id.items():
                if (
                    oid_c in circumsphere_scaffolding_ids
                    or oid_c in sink_ids
                    or oid_c in solid_vertex_ids
                    or o_c.get("type") in ("quantity", "solid", "curved_solid", "sphere3", "polygon3", "section")
                    or o_c.get("origin") in ("given", "free")
                    or "target" in (o_c.get("display_group") or ())
                    or first_step_by_id.get(oid_c, 0) >= sph_built_step
                ):
                    continue
                cons_c = non_qty_consumers_by_id.get(oid_c, set())
                if cons_c and cons_c <= circumsphere_scaffolding_ids:
                    circumsphere_scaffolding_ids.add(oid_c)
                    changed_scaf = True
        # 3. Also retire non-solid base construction diagonals connecting two solid vertices whose midpoint is a derived center point
        derived_mid_pairs: set[frozenset[str]] = set()
        for oid_m, o_m in obj_by_id.items():
            if (
                o_m.get("type") == "point3"
                and o_m.get("origin") not in ("given", "free")
                and oid_m not in sink_ids
                and first_step_by_id.get(oid_m, 0) < sph_built_step
            ):
                pt_deps_m = [str(d) for d in (o_m.get("depends") or ()) if obj_by_id.get(str(d), {}).get("type") == "point3"]
                if len(pt_deps_m) == 2 and pt_deps_m[0] != pt_deps_m[1]:
                    derived_mid_pairs.add(frozenset((pt_deps_m[0], pt_deps_m[1])))
        if derived_mid_pairs:
            for oid_d, o_d in obj_by_id.items():
                if (
                    o_d.get("type") == "segment3"
                    and o_d.get("origin") not in ("given", "free")
                    and "target" not in (o_d.get("display_group") or ())
                    and first_step_by_id.get(oid_d, 0) < sph_built_step
                ):
                    eps_d = [str(x) for x in (o_d.get("endpoint_ids") or o_d.get("depends") or ())]
                    if len(eps_d) == 2 and eps_d[0] != eps_d[1]:
                        pair_d = frozenset((eps_d[0], eps_d[1]))
                        if pair_d in derived_mid_pairs and pair_d not in solid_edge_pairs:
                            cons_d = non_qty_consumers_by_id.get(oid_d, set())
                            if not cons_d or cons_d <= (sink_ids | circumsphere_scaffolding_ids):
                                circumsphere_scaffolding_ids.add(oid_d)

    retired_by_step: dict[int, list[str]] = {}
    object_roles: dict[str, dict[str, Any]] = {}
    for o in objs:
        if not isinstance(o, dict) or not o.get("id") or o.get("type") == "quantity":
            continue
        oid = str(o["id"])
        if o.get("type") == "plane3" and (
            "coincides_with_solid_face" not in o
            or (solid_face_keys and o.get("coincides_with_solid_face") is False)
        ):
            is_face = False
            if solid_face_keys and isinstance(o.get("point"), list) and isinstance(o.get("normal"), list):
                try:
                    pl_o = E.Plane3(
                        point=E.Vec3(*(Fraction(str(c)) for c in o["point"])),
                        normal=E.Vec3(*(Fraction(str(c)) for c in o["normal"])),
                    )
                    is_face = canonical_plane_key(pl_o) in solid_face_keys
                except Exception:
                    is_face = False
            o["coincides_with_solid_face"] = is_face

        vlc_old = o.get("visibility_lifecycle") if isinstance(o.get("visibility_lifecycle"), dict) else {}
        first_step = int(vlc_old.get("first_step") if "first_step" in vlc_old else first_step_by_id.get(oid, 0))
        act_steps = sorted(active_steps_by_id.get(oid, set()))
        is_cut_plane = (
            o.get("type") == "plane3"
            and not o.get("coincides_with_solid_face")
            and not (oid.startswith("mp_tt_") or "trung trực" in str(o.get("label") or "").lower())
            and (
                "CONSTRUCT_CUTTING_OBJECT" in (o.get("formation_roles") or ())
                or o.get("surface_role") == "CUTTING_PLANE"
                or any(
                    so.get("type") in ("section", "circle3")
                    and so.get("surface_role") != "BASE_REGION"
                    and oid in (so.get("depends") or ())
                    for so in objs if isinstance(so, dict)
                )
            )
        )
        is_aux_plane = (
            o.get("type") == "plane3"
            and not o.get("coincides_with_solid_face")
            and not is_cut_plane
            and (
                oid.startswith("mp_tt_")
                or "trung trực" in str(o.get("label") or "").lower()
                or "CONSTRUCT_AUXILIARY_GEOMETRY" in (o.get("formation_roles") or ())
                or o.get("authoritative") is False
            )
        )
        if o.get("type") == "plane3" and not o.get("surface_role"):
            if o.get("coincides_with_solid_face"):
                o["surface_role"] = "SOLID_FACE"
            elif is_cut_plane:
                o["surface_role"] = "CUTTING_PLANE"
            elif is_aux_plane:
                o["surface_role"] = "AUXILIARY_PLANE"
        v_role = o.get("visual_role")
        non_qty_cons = non_qty_consumers_by_id.get(oid, set())
        is_target_obj = "target" in (o.get("display_group") or ())
        line_pt_deps = (
            [str(d) for d in (o.get("depends") or ()) if obj_by_id.get(str(d), {}).get("type") == "point3"]
            if o.get("type") == "line3"
            else []
        )
        coincides_with_finite_edge = (
            o.get("type") == "line3"
            and len(line_pt_deps) == 2
            and frozenset(line_pt_deps) in finite_edge_pairs
        )
        max_non_qty_cons_step = max((first_step_by_id.get(cid, first_step) for cid in non_qty_cons), default=first_step)
        is_redundant_base_face = (
            o.get("type") == "plane3"
            and bool(o.get("coincides_with_solid_face"))
            and o.get("surface_role") != "AUXILIARY_PLANE"
            and not is_target_obj
            and not non_qty_cons
            and bool(base_poly_plane_keys)
        )
        if is_redundant_base_face and isinstance(o.get("point"), list) and isinstance(o.get("normal"), list):
            try:
                pl_chk = E.Plane3(
                    point=E.Vec3(*(Fraction(str(c)) for c in o["point"])),
                    normal=E.Vec3(*(Fraction(str(c)) for c in o["normal"])),
                )
                is_redundant_base_face = canonical_plane_key(pl_chk) in base_poly_plane_keys
            except Exception:
                is_redundant_base_face = False
        is_scaf_helper = oid in circumsphere_scaffolding_ids
        if not v_role or (is_scaf_helper and v_role == "goal_witness"):
            if o.get("type") in ("solid", "curved_solid") or (o.get("type") == "sphere3" and first_step == 0):
                v_role = "primary_solid"
            elif o.get("type") == "section" or o.get("surface_role") == "SECTION_REGION" or (o.get("type") == "circle3" and o.get("surface_role") != "BASE_REGION"):
                v_role = "section"
            elif is_cut_plane:
                v_role = "cutting_plane"
            elif o.get("type") == "plane3" and o.get("coincides_with_solid_face") and o.get("surface_role") != "AUXILIARY_PLANE":
                v_role = "solid_face_plane"
            elif coincides_with_finite_edge and not non_qty_cons and not is_target_obj:
                v_role = "superseded_math_helper"
            elif (
                is_scaf_helper
                or (coincides_with_finite_edge and bool(non_qty_cons) and not is_target_obj)
                or is_aux_plane
                or o.get("authoritative") is False
                or "auxiliary" in (o.get("display_group") or ())
            ):
                v_role = "construction_helper"
            else:
                v_role = "goal_witness"
            o["visual_role"] = v_role

        hide_after = vlc_old.get("hide_after_step")
        reason = vlc_old.get("lifecycle_reason") or "persistent_active"
        need_recompute_lifecycle = (not vlc_old) or (
            hide_after is None
            and reason == "persistent_active"
            and (
                is_scaf_helper
                or (v_role == "construction_helper" and coincides_with_finite_edge and bool(non_qty_cons) and not is_target_obj)
            )
        )
        if need_recompute_lifecycle:
            has_polygon_section = any(
                (other.get("type") == "section" or other.get("surface_role") == "SECTION_REGION")
                and other.get("type") not in ("circle3", "ellipse3")
                and (not other.get("depends") or oid in other["depends"])
                for other in obj_by_id.values()
            )
            if v_role == "superseded_math_helper":
                hide_after = -1
                reason = "superseded_measurement_only_line"
            elif is_redundant_base_face:
                hide_after = -1
                reason = "superseded_base_face_plane"
            elif (
                v_role == "cutting_plane" and section_step is not None and first_step < section_step
                and has_polygon_section and not has_exterior_pt
            ):
                hide_after = section_step
                reason = "retired_after_section_formed"
            elif (
                v_role == "construction_helper"
                and sph_built_step is not None
                and (is_aux_plane or is_scaf_helper)
                and first_step < sph_built_step
            ):
                hide_after = sph_built_step - 1
                reason = "retired_after_circumsphere_built"
            elif (
                v_role == "construction_helper"
                and coincides_with_finite_edge
                and bool(non_qty_cons)
                and not is_target_obj
                and first_step <= max_non_qty_cons_step < last_step_idx
            ):
                hide_after = max_non_qty_cons_step
                reason = "retired_after_helper_consumed"
            elif v_role == "solid_face_plane" and act_steps and act_steps[-1] < last_step_idx and act_steps[-1] >= first_step:
                hide_after = act_steps[-1]
                reason = "retired_after_solid_face_reference"

        active_windows = [] if need_recompute_lifecycle else list(vlc_old.get("active_windows") or ())
        reappear = list(vlc_old.get("reappear_steps") or ())
        if not active_windows:
            if v_role == "superseded_math_helper" or (isinstance(hide_after, int) and hide_after < 0):
                active_windows = []
            elif isinstance(hide_after, int) and first_step <= hide_after < last_step_idx:
                active_windows = [[first_step, hide_after]]
            else:
                active_windows = [[first_step, last_step_idx]]

        if active_windows and v_role != "superseded_math_helper":
            active_u = {k for w in active_windows for k in range(int(w[0]), int(w[1]) + 1)}
            for w in active_windows:
                ret_at = int(w[1]) + 1
                if 0 <= ret_at <= last_step_idx and ret_at not in active_u:
                    retired_by_step.setdefault(ret_at, []).append(oid)

        o["visibility_lifecycle"] = {
            **vlc_old,
            "first_step": first_step,
            "hide_after_step": hide_after,
            "active_steps": vlc_old.get("active_steps", act_steps),
            "active_windows": active_windows,
            "reappear_steps": reappear,
            "goal_group_ids": vlc_old.get("goal_group_ids", ["q1"]),
            "pedagogical_role": vlc_old.get("pedagogical_role") or (
                "primary_solid" if v_role == "primary_solid"
                else "cutting_plane" if v_role == "cutting_plane"
                else "section_witness" if v_role == "section"
                else "scaffolding_helper" if v_role == "construction_helper"
                else "direct_goal_witness"
            ),
            "lifecycle_reason": reason,
        }
        object_roles[oid] = {
            "type": o.get("type"),
            "origin": o.get("origin"),
            "visual_role": v_role,
        }

    for i, st in enumerate(steps):
        if not isinstance(st, dict):
            continue
        sidx = int(st.get("step_index") if isinstance(st.get("step_index"), int) else i)
        cur_ret = list(st.get("retired_ids") or ())
        for rid in retired_by_step.get(sidx, ()):
            if rid not in cur_ret:
                cur_ret.append(rid)
        st["retired_ids"] = cur_ret

    if not isinstance(spc, dict) or not spc.get("schema_version"):
        scene3d["semantic_presentation_contract"] = {
            "schema_version": "semantic-presentation-contract/1",
            "lifecycle_schema": "active-windows/2",
            "adapter_mode": "official_sample_normalized",
            "helper_lifecycle_unified": True,
            "authoritative_pedagogy": True,
            "retired_plane_label_policy": "hide_with_plane",
            "focus_policy": "step_contract_only",
            "object_roles": object_roles,
        }
    elif spc.get("adapter_mode") == "official_sample_normalized":
        spc["helper_lifecycle_unified"] = True
        spc["object_roles"] = object_roles
    return scene3d


def validate_official_sample_scene_presentation(sample_scene: dict[str, Any]) -> dict[str, Any]:
    """Validate an official sample scene payload against CPPFV 3-tier language, category, and zero-leak contracts."""
    events = list(sample_scene.get("events") or ())
    objs = list(sample_scene.get("objects") or ())
    checks: dict[str, bool] = {}
    issues: list[dict[str, str]] = []

    def _sfail(code: str, name: str, detail: str) -> None:
        checks[name] = False
        issues.append(
            {
                "code": code,
                "check": name,
                "severity": classify_presentation_issue_severity(code),
                "detail": detail,
            }
        )

    has_events = len(events) >= 1 and len(objs) >= 1
    checks["non_empty_sample_scene"] = has_events
    if not has_events:
        _sfail("EMPTY_SAMPLE_SCENE", "non_empty_sample_scene", "Sample lacks objects or events.")

    raw_id_bad = False
    banned_bad = False
    leak_bad = False
    paraphrase_bad = False
    proof_prefix_re = re.compile(r"^\s*(?:vì|do)\b", re.IGNORECASE | re.UNICODE)
    leak_pat = re.compile(r"(?:đáp\s*án|kết\s*quả\s*(?:là|bằng)\s*[-0-9a√/π]+)", re.IGNORECASE | re.UNICODE)

    for ev_i, ev in enumerate(events):
        lt = str(ev.get("learner_text") or ev.get("explanation") or "").strip()
        sub = str(ev.get("pedagogical_subtitle") or "").strip()
        just = str(ev.get("justification_text") or "").strip()
        if not lt or _VALIDATOR_BANNED_PHRASES_RE.search(lt) or _VALIDATOR_BANNED_PHRASES_RE.search(sub):
            banned_bad = True
        if _VALIDATOR_RAW_ID_RE.search(lt) or _VALIDATOR_RAW_ID_RE.search(sub):
            raw_id_bad = True
        if leak_pat.search(lt) or leak_pat.search(sub) or leak_pat.search(just):
            leak_bad = True
        if sub and (_SUBTITLE_FILLER_RE.search(sub) or are_texts_paraphrase_or_duplicate(lt, sub)):
            paraphrase_bad = True
        if proof_prefix_re.match(lt):
            banned_bad = True

    checks["sample_no_banned_phrases"] = not banned_bad
    checks["sample_no_raw_ids"] = not raw_id_bad
    checks["sample_zero_answer_leak"] = not leak_bad
    checks["sample_no_paraphrase_or_filler_subtitle"] = not paraphrase_bad
    if banned_bad:
        _sfail("SAMPLE_BANNED_PHRASE", "sample_no_banned_phrases", "Sample event has empty or banned prose.")
    if raw_id_bad:
        _sfail("SAMPLE_RAW_ID", "sample_no_raw_ids", "Sample event exposes raw object ID.")
    if leak_bad:
        _sfail("SAMPLE_ANSWER_LEAK", "sample_zero_answer_leak", "Sample event leaks answer value.")
    if paraphrase_bad:
        _sfail("SAMPLE_PARAPHRASE_SUBTITLE", "sample_no_paraphrase_or_filler_subtitle", "Sample event has filler or duplicate subtitle.")

    sample_steps = list((sample_scene.get("formation") or {}).get("steps") or ())
    minor_advisories = _detect_minor_presentation_advisories(objs, sample_steps)
    severity_counts, max_severity = _summarize_issue_severities(issues, minor_advisories)
    return {
        "valid": len(issues) == 0,
        "blocking_valid": len(issues) == 0,
        "check_count": len(checks),
        "checks": checks,
        "issue_count": len(issues),
        "issues": issues,
        "advisory_count": len(minor_advisories),
        "minor_advisories": minor_advisories,
        "severity_counts": severity_counts,
        "max_severity": max_severity,
    }


def format_curved_solid_display_prose(solid_kind: str) -> tuple[str, str]:
    """Return Vietnamese noun and circumsphere radius subtitle for a curved solid (display-only)."""
    if solid_kind == "cylinder":
        return (
            "hình trụ",
            "Bán kính mặt cầu ngoại tiếp hình trụ bằng khoảng cách từ trung điểm trục tới một điểm trên đường tròn đáy.",
        )
    noun = "hình nón" if solid_kind == "cone" else "khối tròn xoay"
    return (
        noun,
        f"Bán kính mặt cầu ngoại tiếp {noun} bằng khoảng cách từ tâm trên trục tới đỉnh hoặc vành đáy.",
    )


def format_curved_section_fallback_label(solid_kind: str) -> str:
    """Return Vietnamese fallback section description for a curved solid (display-only)."""
    if solid_kind == "cone":
        return "Thiết diện là phần giao của mặt phẳng cắt với mặt xung quanh và mặt đáy của hình nón."
    return "Thiết diện là phần giao của mặt phẳng cắt với mặt xung quanh và các mặt đáy của khối tròn xoay."
