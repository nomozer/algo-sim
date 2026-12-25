# -*- coding: utf-8 -*-
"""Deterministic local construction-step parser, dependency graph, and partial kernel rebuild engine.

Executes learner edits to Vietnamese geometry construction steps without calling
any external LLM or mutating unrelated steps:

    Edited Vietnamese Step
      -> Local Vietnamese Parser (zero-LLM, closed op grammar)
      -> Normalized Construction Intent & Equivalence Check
      -> Object/Step Dependency DAG + Cycle / Missing-Reference Gate
      -> Topological Partial Execution in Exact Kernel (Fraction / Radical / Gram Metric)
      -> Exact Geometric Predicate Verification & Continuity Validation
      -> Atomic Rebuild Snapshot (or fail-closed structured refusal)
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import re
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass, field, replace
from fractions import Fraction
from types import SimpleNamespace
from typing import Any, Callable

from app.simulation.geometry import (
    GeometryError,
    Line3,
    Plane3,
    Point3,
    Segment3,
    Vec3,
    circumscribed_sphere,
    kernel as K,
    metric as _m,
    predicates as P,
)
from app.simulation.geometry import curved as CV
from app.simulation.geometry import measure as M
from app.simulation.geometry.curved import Circle3, CurvedSolid, Ellipse3
from app.simulation.geometry.radical import (
    Radical,
    RadicalDomainError,
    add as radical_add,
    display as radical_display,
    negate as radical_negate,
    parse_exact,
    radical as radical_make,
    sqrt_rational,
    times_rational,
    to_json as radical_to_json,
)
from app.simulation.geometry.section import Polyhedron, Section, cross_section
from app.simulation.geometry_functions.construction_continuity import (
    enrich_construction_continuity,
    validate_construction_continuity,
)
from app.simulation.geometry_functions.registry import REGISTRY
from app.simulation.semantic_program import quantity_annotations
from app.simulation.semantic_program.geometry_exec import area_of, lateral_area_of, phan_loai_quan_he_do, volume_of


@dataclass(frozen=True)
class SceneProjectionHooks:
    """Inversion-of-control bundle injecting app.simulation.semantic_program.scene3d projections from app.ai."""

    attach_topology: Callable[[list[dict[str, Any]]], Any]
    attach_formulas: Callable[[list[dict[str, Any]]], Any]
    build_formation: Callable[[list[dict[str, Any]], list[dict[str, Any]], list[str]], dict[str, Any]]
    cau_canh_thiet_dien: Callable[[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]], str]
    nhan_canh_thiet_dien: Callable[[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]]], str]
    cau_thiet_dien: Callable[[dict[str, Any], dict[str, dict[str, Any]]], str]
    project_student_scene: Callable[[dict[str, Any]], dict[str, Any]]


STEP_EDITOR_VERSION = "step-editor/1"

_AXISLESS_CURVED_KIND = CV.LOAI_TU_NGUON["sphere"]


def _is_axisless_curved_kind(kind: Any) -> bool:
    kc = CV.KHOI_CONG.get(str(kind or ""))
    return kc is not None and not kc.co_truc


def _is_axial_curved_kind(kind: Any) -> bool:
    kc = CV.KHOI_CONG.get(str(kind or ""))
    return kc is not None and kc.co_truc


def _curved_base_disc_count(kind: Any) -> int:
    kc = CV.KHOI_CONG.get(str(kind or ""))
    if kc is None or not kc.co_truc:
        return 0
    return 1 if kc.vai_dinh == "đỉnh" else 2

_POINT_TOKEN_RE = re.compile(r"[A-Z][0-9]*'?")
_VERB_PREFIX_RE = re.compile(
    r"^(?:xác\s+định|gọi|lấy|chọn|dựng|kẻ|hạ|vẽ|nối|tìm|hoàn\s+thiện|cắt)\b",
    re.IGNORECASE,
)

# Registry operation mapping for provenance & feedback logging
OP_TO_REGISTRY: dict[str, tuple[str, ...]] = {
    "midpoint": ("midpoint",),
    "divide_segment": ("divide_segment",),
    "centroid": ("centroid",),
    "orthogonal_projection_plane": ("orthogonal_projection",),
    "orthogonal_projection_line": ("orthogonal_projection_line",),
    "perpendicular_bisector_plane": ("midpoint", "plane_perpendicular_to_line"),
    "plane_perpendicular_to_line": ("plane_perpendicular_to_line",),
    "plane_parallel_to_plane": ("plane_parallel_to_plane",),
    "plane_through_three_points": ("construct_plane",),
    "intersect_line_plane": ("intersect_line_plane",),
    "intersect_line_line": ("intersect_line_line",),
    "intersect_three_planes": ("intersection_line", "intersect_line_plane"),
    "intersection_line": ("intersection_line",),
    "construct_segment": ("construct_segment",),
    "construct_line": ("construct_line",),
    "construct_polygon": ("construct_polygon",),
    "construct_solid": ("construct_solid",),
    "construct_section": ("section",),
    "ball_center_rim": ("curved_solid",),
    "circumscribed_sphere": ("curved_solid",),
}


class StepEditRefusal(Exception):
    """Fail-closed actionable refusal raised during parsing, planning, kernel execution, or validation."""

    def __init__(
        self,
        error_code: str,
        failed_stage: str,
        learner_error: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(f"{error_code}: {learner_error}")
        self.error_code = error_code
        self.failed_stage = failed_stage
        self.learner_error = learner_error
        self.details = dict(details or {})


@dataclass(frozen=True)
class AtomicClause:
    op: str
    output_symbol: str | None = None
    point_inputs: tuple[str, ...] = ()
    plane_inputs: tuple[str, ...] = ()
    line_inputs: tuple[str, ...] = ()
    solid_input: str | None = None
    params: dict[str, Any] = field(default_factory=dict)
    raw_clause: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "op": self.op,
            "output_symbol": self.output_symbol,
            "point_inputs": list(self.point_inputs),
            "plane_inputs": list(self.plane_inputs),
            "line_inputs": list(self.line_inputs),
            "solid_input": self.solid_input,
            "params": copy.deepcopy(self.params),
            "raw_clause": self.raw_clause,
        }


@dataclass(frozen=True)
class ParsedStepIntent:
    raw_text: str
    normalized_text: str
    clauses: tuple[AtomicClause, ...]
    registry_operations: tuple[str, ...]
    intent_signature: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "raw_text": self.raw_text,
            "normalized_text": self.normalized_text,
            "clauses": [c.to_dict() for c in self.clauses],
            "registry_operations": list(self.registry_operations),
            "intent_signature": self.intent_signature,
        }


def is_step_deletion_request(text: str) -> bool:
    """Does the teacher only ask to drop the step, as in "Bỏ bước này" or "Bỏ điểm M vì thừa"?

    VACL learns from such a report that the step is not needed. A sentence that also gives another reason or another
    construction says something else and is no report.
    """
    build = r"dựng|vẽ|kẻ|nối|lấy|gọi|hạ|chọn|tìm|dùng|xác\s+định"
    bare = re.fullmatch(
        r"(?:xóa|xoá|bỏ|loại\s+bỏ|hủy|huỷ)\s+"
        rf"(?:bước(?:\s+(?:{build}))?|đối\s+tượng|điểm|đoạn|cạnh|đường|trung\s+điểm|giao\s+điểm|chân\s+đường\s+cao|mặt\s+phẳng|hình)\b"
        r"(?P<step>.*?)(?:\s+đi)?(?:\s+(?:vì|do)\s+(?:nó\s+|bước\s+này\s+)?(?:bị\s+)?(?:thừa|dư|không\s+cần(?:\s+thiết)?))?\s*\.?",
        _normalize_vi_math(text).lower().strip(),
    )
    return bare is not None and not re.search(rf"[,;.:]|\b(?:và|rồi|vì|do|nhưng|chứ|thay|để|sang|thành|sai|{build})\b", bare["step"])


def _normalize_vi_math(text: str) -> str:
    s = unicodedata.normalize("NFC", text or "")
    s = (
        s.replace("′", "'")
        .replace("’", "'")
        .replace("‘", "'")
        .replace("`", "'")
        .replace("⟂", " ⊥ ")
        .replace("∥", " // ")
        .replace("∩", " ∩ ")
    )
    greek_aliases = (
        ("alpha", "α"),
        ("beta", "β"),
        ("gamma", "γ"),
        ("delta", "δ"),
        ("phi", "φ"),
    )
    for word, sym in greek_aliases:
        s = re.sub(rf"\(\s*{word}\s*\)", f"({sym})", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _display_sym(sym: str) -> str:
    return sym.replace("_prime", "′").replace("'", "′")


def _extract_points(token: str) -> list[str]:
    return _POINT_TOKEN_RE.findall(_normalize_vi_math(token))


def _extract_segment_endpoints(token: str) -> list[str]:
    """Extract 2 endpoints from `AB`, `A'B'`, or lowercase segment reference like `ab`."""
    t = _normalize_vi_math(token).strip()
    pts = _POINT_TOKEN_RE.findall(t)
    if len(pts) == 2:
        return pts
    if re.fullmatch(r"[a-z][0-9]*'?[a-z][0-9]*'?", t):
        up_pts = _POINT_TOKEN_RE.findall(t.upper())
        if len(up_pts) == 2:
            return up_pts
    return pts


def _parse_point_ref_phrase(raw_phrase: str) -> tuple[str, dict[str, Any] | None] | None:
    """Parse point reference phrases such as `O`, `điểm O`, `tâm O`, `tâm O của hình vuông ABCD`,
    `trung điểm O của AC`, or `giao điểm O của AC và BD`. Returns `(point_symbol, role_assertion)`."""
    p = _normalize_vi_math(raw_phrase).strip(" ,.;:")
    if not p:
        return None
    pt_pat = r"[A-Z][0-9]*'?"
    # Case 1: bare point `"O"` or lowercase single letter `"o"`
    if re.fullmatch(r"[A-Za-z][0-9]*'?", p):
        return p.upper(), None
    # Case 2: `"điểm O"`
    m_pt = re.fullmatch(rf"(?:điểm|đỉnh)\s+(?P<pt>{pt_pat})", p, re.IGNORECASE)
    if m_pt:
        return m_pt.group("pt").upper(), None
    # Case 3: `"tâm O"` or `"tâm O của (hình vuông|hình chữ nhật|hình bình hành|mặt đáy|đáy) (ABCD)"`
    m_ctr_plain = re.fullmatch(rf"tâm(?:\s+(?:mặt\s+)?đáy)?\s+(?P<pt>{pt_pat})", p, re.IGNORECASE)
    if m_ctr_plain:
        return m_ctr_plain.group("pt").upper(), {
            "kind": "center",
            "pt": m_ctr_plain.group("pt").upper(),
            "shape": None,
            "target": None,
        }
    m_ctr2 = re.fullmatch(
        rf"tâm(?:\s+(?:mặt\s+)?đáy)?\s+(?P<pt>{pt_pat})"
        rf"\s+của\s+(?:(?P<shape>hình\s+vuông|hình\s+chữ\s+nhật|hình\s+bình\s+hành|mặt\s+đáy|đáy)\s+)?"
        rf"\(?(?P<poly>(?:{pt_pat}){{3,}})\)?",
        p,
        re.IGNORECASE,
    )
    if m_ctr2:
        shape_raw = (m_ctr2.group("shape") or "").strip().lower() or None
        return m_ctr2.group("pt").upper(), {
            "kind": "center",
            "pt": m_ctr2.group("pt").upper(),
            "shape": shape_raw,
            "target": m_ctr2.group("poly").upper(),
        }
    # Case 4: `"trung điểm O của AC"` or anonymous `"trung điểm của AC"`
    m_mid = re.fullmatch(
        rf"(?:trung\s+điểm|điểm\s+chính\s+giữa)(?:\s+(?P<pt>{pt_pat}))?\s+(?:của\s+)?(?:cạnh\s+|đoạn\s+thẳng\s+|đoạn\s+|đường\s+chéo\s+)?(?P<seg>[A-Za-z][0-9]*'?[A-Za-z][0-9]*'?)",
        p,
        re.IGNORECASE,
    )
    if m_mid:
        eps = _extract_segment_endpoints(m_mid.group("seg"))
        if len(eps) == 2 and eps[0] != eps[1]:
            pt_tok = m_mid.group("pt").upper() if m_mid.group("pt") else "__ANON_MID__"
            return pt_tok, {
                "kind": "midpoint" if m_mid.group("pt") else "anon_midpoint",
                "pt": pt_tok,
                "a": eps[0],
                "b": eps[1],
            }
    # Case 5: `"giao điểm O của AC và BD"`
    m_inter = re.fullmatch(
        rf"giao\s+điểm\s+(?P<pt>{pt_pat})\s+(?:của\s+)?(?:đường\s+thẳng\s+|đường\s+chéo\s+|hai\s+đường\s+chéo\s+|cạnh\s+)?(?P<l1>[A-Za-z][0-9]*'?[A-Za-z][0-9]*'?)\s+(?:và|với)\s+(?:đường\s+thẳng\s+|đường\s+chéo\s+|cạnh\s+)?(?P<l2>[A-Za-z][0-9]*'?[A-Za-z][0-9]*'?)",
        p,
        re.IGNORECASE,
    )
    if m_inter:
        l1 = _extract_segment_endpoints(m_inter.group("l1"))
        l2 = _extract_segment_endpoints(m_inter.group("l2"))
        if len(l1) == 2 and len(l2) == 2 and l1[0] != l1[1] and l2[0] != l2[1]:
            return m_inter.group("pt").upper(), {
                "kind": "intersection",
                "pt": m_inter.group("pt").upper(),
                "line1": l1,
                "line2": l2,
            }
    # Case 6: `"chân đường cao H"` / `"hình chiếu H"`
    m_foot = re.fullmatch(
        rf"(?:chân\s+đường\s+(?:cao|vuông\s+góc)|hình\s+chiếu(?:\s+vuông\s+góc)?)\s+(?P<pt>{pt_pat})",
        p,
        re.IGNORECASE,
    )
    if m_foot:
        return m_foot.group("pt").upper(), None
    return None


def _canon_plane_name(raw: str | None) -> str | None:
    if not raw:
        return None
    s = _normalize_vi_math(raw).strip()
    if s.startswith("(") and s.endswith(")"):
        return s
    return f"({s})"


_IN_PLANE_PREFIX = r"\btrong\s+(?:mặt\s+phẳng\s+|mp\s+|đáy\s+)?\([^()]+\)"


def _split_compound_clauses(norm_text: str) -> list[str]:
    """Split multi-clause Vietnamese construction sentences safely without breaking vertex lists or coordinates."""
    cleaned = norm_text.rstrip(".").strip()
    if not cleaned:
        return []
    cleaned = re.sub(rf"({_IN_PLANE_PREFIX})\s*,\s*", r"\1 ", cleaned, flags=re.IGNORECASE)
    # Normalize explicit sequential connectors into a sentinel before verb phrases
    marked = re.sub(
        r"\s*(?:;|,(?=\s*(?:xác\s+định|gọi|lấy|chọn|dựng|kẻ|hạ|vẽ|nối|tìm)\b)|"
        r"\b(?:rồi|sau\s+đó|từ\s+đó|để)\b(?=\s*(?:xác\s+định|gọi|lấy|chọn|dựng|kẻ|hạ|vẽ|nối|tìm)\b))\s*",
        " || ",
        cleaned,
        flags=re.IGNORECASE,
    )
    # Also split `"và <verb>..."` when preceded by a construction clause
    marked = re.sub(
        r"\s+\bvà\b\s+(?=(?:xác\s+định|gọi|lấy|chọn|dựng|kẻ|hạ|vẽ|nối|tìm)\b)",
        " || ",
        marked,
        flags=re.IGNORECASE,
    )
    parts: list[str] = []
    pt_pat = r"[A-Z][0-9]*'?"
    seg_pat = r"[A-Z][0-9]*'?[A-Z][0-9]*'?"
    plane_pat = r"\([^()]+\)|(?-i:[A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,})|[α-ω]'?"
    inline_mid_re = re.compile(
        rf"^(?:dựng|vẽ|xác\s+định)\s+(?:mặt\s+phẳng|mp)\s*(?P<pname>{plane_pat})?\s*"
        rf"(?:đi\s+)?qua\s+(?:trung\s+điểm|điểm\s+chính\s+giữa)(?:\s+(?P<pt>{pt_pat}))?\s+(?:của\s+)?(?:cạnh\s+|đoạn\s+thẳng\s+|đoạn\s+)?(?P<seg>{seg_pat})"
        rf"\s*(?:và|,)?\s*(?:vuông\s+góc\s+(?:với\s+)?|⊥\s*)(?:(?:cạnh|đoạn\s+thẳng|đoạn|đường\s+thẳng|đt)\s+)?(?P<line>{seg_pat}|[a-zΔ][0-9']*)$",
        re.IGNORECASE,
    )
    for raw_p in marked.split("||"):
        p = raw_p.strip(" ,.;")
        if not p:
            continue
        m_inline = inline_mid_re.fullmatch(p)
        if m_inline:
            pt = m_inline.group("pt")
            seg = m_inline.group("seg")
            pname = (m_inline.group("pname") or "").strip()
            line = m_inline.group("line").strip()
            p_lbl = f" {pname}" if pname else ""
            if pt:
                parts.append(f"Xác định trung điểm {pt} của {seg}")
                parts.append(f"Dựng mặt phẳng{p_lbl} đi qua {pt} và vuông góc với {line}")
            elif set(_extract_segment_endpoints(seg)) == set(_extract_segment_endpoints(line)):
                parts.append(f"Dựng mặt phẳng trung trực{p_lbl} của {seg}")
            else:
                parts.append(p)
        else:
            parts.append(p)
    return parts


def _clause_builds_a_point(clause: AtomicClause, *, or_segment: bool = False) -> bool:
    return clause.op in {
        "midpoint", "divide_segment", "centroid", "orthogonal_projection_line", "orthogonal_projection_plane",
        "intersect_line_plane", "intersect_line_line", "intersect_three_planes",
    } or (or_segment and clause.op == "construct_segment")


def _parse_ratio_fraction(raw: str) -> Fraction | None:
    s = _normalize_vi_math(raw).replace(" ", "").replace(",", ".")
    if not s:
        return None
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        return None


def _resolve_divide_segment_ratio(seg_pts: tuple[str, str], pt: str, expr_rhs: str) -> tuple[str, str, Fraction]:
    """Parse ratio equations like `SM = 1/3 SA`, `AP/AB = 1/4`, `AP/PB = 1/3`, `AB/AP = 4`, `SM = 2 MA`."""
    a, b = seg_pts
    e = _normalize_vi_math(expr_rhs)
    # Form 1: X/Y = k  (e.g. "SM/SA = 1/3", "AP/PB = 1/3", "AB/AP = 4") -> delegate to canonical s1 = k s2
    m_div = re.fullmatch(
        r"(?P<s1>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*/\s*(?P<s2>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*(?P<k>-?[\d.,/]+)",
        e,
    )
    if m_div:
        k = _parse_ratio_fraction(m_div.group("k"))
        p1 = tuple(_extract_points(m_div.group("s1")))
        p2 = tuple(_extract_points(m_div.group("s2")))
        if k is None or k <= 0 or len(p1) != 2 or len(p2) != 2 or p1[0] == p1[1] or p2[0] == p2[1]:
            raise StepEditRefusal(
                "INVALID_RATIO",
                "parser",
                f"Tỉ số chia đoạn '{e}' không đúng định dạng phân số hợp lệ.",
            )
        e = f"{m_div.group('s1')} = {k} {m_div.group('s2')}"

    # Form 1b: X : Y = num : den (e.g. "SM:MA = 1:2", "AM:AB = 1:3")
    m_colon = re.fullmatch(
        r"(?P<s1>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*:\s*(?P<s2>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*(?P<num>-?[\d.,]+)\s*:\s*(?P<den>-?[\d.,]+)",
        e,
    )
    if m_colon:
        num = _parse_ratio_fraction(m_colon.group("num"))
        den = _parse_ratio_fraction(m_colon.group("den"))
        if num is None or den is None or den <= 0 or num <= 0:
            raise StepEditRefusal("INVALID_RATIO", "parser", f"Tỉ số chia đoạn '{e}' không hợp lệ.")
        e = f"{m_colon.group('s1')} = {num / den} {m_colon.group('s2')}"

    # Form 2: seg1 = k seg2  (e.g. "SM = 1/3 SA", "SM = 2 MA", "AM = 2 MB", "MA = 2MB")
    m_eq = re.fullmatch(
        r"(?P<s1>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*(?P<k>-?[\d.,/]+)?\s*\*?\s*(?P<s2>[A-Z][0-9]*'?[A-Z][0-9]*'?)",
        e,
    )
    if m_eq:
        k = _parse_ratio_fraction(m_eq.group("k") or "1")
        p1 = tuple(_extract_points(m_eq.group("s1")))
        p2 = tuple(_extract_points(m_eq.group("s2")))
        if k is None or k <= 0 or len(p1) != 2 or len(p2) != 2 or p1[0] == p1[1] or p2[0] == p2[1]:
            raise StepEditRefusal(
                "INVALID_RATIO",
                "parser",
                f"Hệ thức chia đoạn '{e}' không hợp lệ.",
            )
        if set(p1) == {a, pt} and set(p2) == {a, b}:
            if not (Fraction(0) < k < Fraction(1)):
                raise StepEditRefusal("INVALID_RATIO", "parser", f"Hệ thức '{e}' phải có tỉ số trong (0, 1).")
            return a, b, k
        if set(p1) == {b, pt} and set(p2) == {a, b}:
            if not (Fraction(0) < k < Fraction(1)):
                raise StepEditRefusal("INVALID_RATIO", "parser", f"Hệ thức '{e}' phải có tỉ số trong (0, 1).")
            return b, a, k
        if set(p1) == {a, pt} and set(p2) == {pt, b}:
            return a, b, k / (k + 1)
        if set(p1) == {b, pt} and set(p2) == {pt, a}:
            return b, a, k / (k + 1)
        if set(p1) == {a, b} and set(p2) == {a, pt}:
            t = Fraction(1) / k
            if not (Fraction(0) < t < Fraction(1)):
                raise StepEditRefusal("INVALID_RATIO", "parser", f"Hệ thức '{e}' đẩy điểm {pt} ra ngoài đoạn {a}{b}.")
            return a, b, t
        if set(p1) == {a, b} and set(p2) == {b, pt}:
            t = Fraction(1) / k
            if not (Fraction(0) < t < Fraction(1)):
                raise StepEditRefusal("INVALID_RATIO", "parser", f"Hệ thức '{e}' đẩy điểm {pt} ra ngoài đoạn {a}{b}.")
            return b, a, t

    raise StepEditRefusal(
        "INVALID_RATIO",
        "parser",
        f"Chưa hiểu hệ thức chia đoạn '{e}'. Ví dụ hợp lệ: 'SM = 1/3 SA' hoặc 'AM = 2 MB'.",
    )


def _parse_single_clause(clause: str) -> AtomicClause:
    c = _normalize_vi_math(clause).strip(" .;:")
    if not c:
        raise StepEditRefusal("EMPTY_STEP_INSTRUCTION", "parser", "Mệnh đề bước dựng không được để trống.")
    in_plane = re.match(_IN_PLANE_PREFIX, c, re.IGNORECASE)
    if in_plane:
        inner = _parse_single_clause(c[in_plane.end():])
        plane = in_plane.group(0)[in_plane.group(0).index("("):]
        return replace(inner, params={**inner.params, "within_plane": plane}, raw_clause=clause)

    pt_pat = r"[A-Z][0-9]*'?"
    seg_pat = r"[A-Z][0-9]*'?[A-Z][0-9]*'?"
    seg_or_pair_pat = r"[A-Z][0-9]*'?[A-Z][0-9]*'?|[A-Z][0-9]*'?\s*(?:,|và)\s*[A-Z][0-9]*'?"
    plane_pat = r"\([^()]+\)|(?-i:[A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,})|[α-ω]'?"

    # 1a. Midpoint: "Xác định/Gọi/Lấy trung điểm H của AB" / "Xác định điểm chính giữa H của AB"
    m = re.fullmatch(
        rf"(?:xác\s+định|gọi|lấy|chọn|dựng)\s+(?:trung\s+điểm|điểm\s+chính\s+giữa)\s+(?P<pt>{pt_pat})\s+(?:của\s+)?(?:cạnh\s+|đoạn\s+thẳng\s+|đoạn\s+)?(?P<seg>{seg_or_pair_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        if len(pts) != 2 or pts[0] == pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", f"Đoạn thẳng '{m.group('seg')}' cần đúng hai đầu mút phân biệt.")
        return AtomicClause(
            op="midpoint",
            output_symbol=m.group("pt"),
            point_inputs=(pts[0], pts[1]),
            raw_clause=clause,
        )

    # 1b. Midpoint reverse wording: "Gọi H là trung điểm (của) AB"
    m = re.fullmatch(
        rf"(?:xác\s+định|gọi|lấy|chọn|dựng)\s+(?:điểm\s+)?(?P<pt>{pt_pat})\s+là\s+(?:trung\s+điểm|điểm\s+chính\s+giữa)\s+(?:của\s+)?(?:cạnh\s+|đoạn\s+thẳng\s+|đoạn\s+)?(?P<seg>{seg_or_pair_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        if len(pts) != 2 or pts[0] == pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", f"Đoạn thẳng '{m.group('seg')}' cần đúng hai đầu mút phân biệt.")
        return AtomicClause(
            op="midpoint",
            output_symbol=m.group("pt"),
            point_inputs=(pts[0], pts[1]),
            raw_clause=clause,
        )

    # 2. Ratio point on segment: "Lấy điểm M thuộc/trên cạnh SA sao cho SM = 1/3 SA" or "P thuộc AB, AP/AB = 1/3"
    m = re.fullmatch(
        rf"(?:(?:lấy|xác\s+định|gọi|chọn|dựng)\s+)?(?:điểm\s+)?(?P<pt>{pt_pat})\s+(?:thuộc|trên|nằm\s+trên)\s+(?:cạnh\s+|đoạn\s+thẳng\s+|đoạn\s+)?(?P<seg>{seg_pat})(?:\s+(?:sao\s+cho|thỏa\s+mãn|với)\s+|\s*,\s*)(?P<expr>.+)",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        if len(pts) != 2 or pts[0] == pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", f"Đoạn '{m.group('seg')}' không hợp lệ.")
        pt = m.group("pt")
        a, b, ratio_q = _resolve_divide_segment_ratio((pts[0], pts[1]), pt, m.group("expr"))
        return AtomicClause(
            op="divide_segment",
            output_symbol=pt,
            point_inputs=(a, b),
            params={"a": a, "b": b, "ratio": str(ratio_q)},
            raw_clause=clause,
        )

    # 3. Centroid: "Xác định trọng tâm G của tam giác ABC"
    m = re.fullmatch(
        rf"(?:xác\s+định|gọi|lấy|chọn|dựng)\s+(?:(?P<pt>{pt_pat})\s+là\s+)?trọng\s+tâm\s+(?:(?P<pt2>{pt_pat})\s+)?(?:của\s+)?(?:tam\s+giác\s+|Δ\s*)?(?P<poly>(?:{pt_pat}){{3}})",
        c,
        re.IGNORECASE,
    )
    if m:
        pt = m.group("pt") or m.group("pt2")
        pts = _extract_points(m.group("poly"))
        if pt and len(pts) == 3 and len(set(pts)) == 3:
            return AtomicClause(
                op="centroid",
                output_symbol=pt,
                point_inputs=tuple(pts),
                raw_clause=clause,
            )

    # 4. Perpendicular bisector plane: "Dựng mặt phẳng trung trực [(α)] của cạnh AB"
    m = re.fullmatch(
        rf"(?:dựng|vẽ|xác\s+định|gọi)\s+(?:(?:mặt\s+phẳng|mp)\s+trung\s+trực(?:\s+(?P<pname>{plane_pat}))?|(?P<pname2>{plane_pat})\s+là\s+(?:mặt\s+phẳng|mp)\s+trung\s+trực)\s+(?:của\s+)?(?:cạnh\s+|đoạn\s+thẳng\s+|đoạn\s+)?(?P<seg>{seg_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        if len(pts) != 2 or pts[0] == pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", f"Cạnh '{m.group('seg')}' cần đúng hai điểm phân biệt.")
        pname = _canon_plane_name(m.group("pname") or m.group("pname2"))
        return AtomicClause(
            op="perpendicular_bisector_plane",
            output_symbol=pname,
            point_inputs=(pts[0], pts[1]),
            raw_clause=clause,
        )

    # 5a. Plane through point (incl. role qualifiers: "tâm O", "tâm O của hình vuông ABCD", "Dựng (α) đi qua O...") perpendicular to AB:
    m = re.fullmatch(
        rf"(?:(?:dựng|vẽ|xác\s+định)\s+(?:mặt\s+phẳng|mp)\s*(?P<pname>{plane_pat})?"
        rf"|(?:dựng|vẽ|xác\s+định)\s+(?P<pname_bare>{plane_pat})"
        rf"|(?:mặt\s+phẳng|mp)\s+(?P<pname_np>{plane_pat})"
        rf"|gọi\s+(?P<pname2>{plane_pat})\s+là\s+(?:mặt\s+phẳng|mp))"
        rf"\s+(?:đi\s+)?qua\s+(?P<pt_phrase>.+?)\s+(?:và|rồi|,)?\s*(?:vuông\s+góc\s+(?:với\s+)?|⊥\s*)(?:(?:cạnh|đoạn\s+thẳng|đoạn|đường\s+thẳng|đt)\s+)?(?P<line>{seg_pat}|[a-zΔ][a-zA-Z0-9_']*)",
        c,
        re.IGNORECASE,
    )
    if m:
        parsed_pt = _parse_point_ref_phrase(m.group("pt_phrase"))
        if parsed_pt is not None:
            pt_sym, role_assertion = parsed_pt
            pname = _canon_plane_name(
                m.group("pname") or m.group("pname_bare") or m.group("pname_np") or m.group("pname2")
            )
            line_tok = m.group("line").strip()
            lpts = _extract_segment_endpoints(line_tok)
            if len(lpts) == 2 and lpts[0] == lpts[1]:
                raise StepEditRefusal("INVALID_OPERAND", "parser", f"Đường thẳng '{line_tok}' cần hai điểm phân biệt.")
            params_5a: dict[str, Any] = {}
            if role_assertion is not None:
                params_5a["point_role_assertion"] = role_assertion
            return AtomicClause(
                op="plane_perpendicular_to_line",
                output_symbol=pname,
                point_inputs=(pt_sym, *(lpts if len(lpts) == 2 else ())),
                line_inputs=() if len(lpts) == 2 else (line_tok,),
                params=params_5a,
                raw_clause=clause,
            )

    # 5b. Reverse clause order: "Dựng mặt phẳng (α) vuông góc với AB tại H" / "qua tâm O vuông góc với AB"
    m = re.fullmatch(
        rf"(?:(?:dựng|vẽ|xác\s+định)\s+(?:(?:mặt\s+phẳng|mp)\s*)?(?P<pname>{plane_pat})?|(?:mặt\s+phẳng|mp)\s+(?P<pname_np>{plane_pat}))\s*(?:vuông\s+góc\s+(?:với\s+)?|⊥\s*)(?:(?:cạnh|đoạn\s+thẳng|đoạn|đường\s+thẳng|đt)\s+)?(?P<line>{seg_pat}|[a-zΔ][a-zA-Z0-9_']*)\s+(?:tại|đi\s+qua|qua)\s+(?P<pt_phrase>.+)",
        c,
        re.IGNORECASE,
    )
    if m:
        parsed_pt = _parse_point_ref_phrase(m.group("pt_phrase"))
        if parsed_pt is not None:
            pt_sym, role_assertion = parsed_pt
            pname = _canon_plane_name(m.group("pname") or m.group("pname_np"))
            line_tok = m.group("line").strip()
            lpts = _extract_segment_endpoints(line_tok)
            if len(lpts) == 2 and lpts[0] == lpts[1]:
                raise StepEditRefusal("INVALID_OPERAND", "parser", f"Đường thẳng '{line_tok}' cần hai điểm phân biệt.")
            params_5b: dict[str, Any] = {}
            if role_assertion is not None:
                params_5b["point_role_assertion"] = role_assertion
            return AtomicClause(
                op="plane_perpendicular_to_line",
                output_symbol=pname,
                point_inputs=(pt_sym, *(lpts if len(lpts) == 2 else ())),
                line_inputs=() if len(lpts) == 2 else (line_tok,),
                params=params_5b,
                raw_clause=clause,
            )

    # 6. Plane through point parallel to another plane: "Dựng mặt phẳng (α) qua M song song với (ABCD)"
    m = re.fullmatch(
        rf"(?:dựng|vẽ|xác\s+định)\s+(?:mặt\s+phẳng|mp)\s*(?P<pname>{plane_pat})?\s*(?:đi\s+)?qua\s+(?:điểm\s+)?(?P<pt>{pt_pat})\s+(?:và\s+)?(?:song\s+song\s+(?:với\s+)?|//\s*)(?:(?:mặt\s+phẳng|mặt|mp)\s+)?(?P<ref>{plane_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        pname = _canon_plane_name(m.group("pname"))
        ref = _canon_plane_name(m.group("ref")) or m.group("ref")
        return AtomicClause(
            op="plane_parallel_to_plane",
            output_symbol=pname,
            point_inputs=(m.group("pt"),),
            plane_inputs=(ref,),
            raw_clause=clause,
        )

    # 7a. Plane through named points: "Dựng mặt phẳng (P) đi qua ba điểm M, N, P"
    m = re.fullmatch(
        rf"(?:dựng|vẽ|xác\s+định)\s+(?:mặt\s+phẳng|mp)\s*(?P<pname>{plane_pat})?\s*(?:đi\s+)?qua\s+(?:ba\s+|3\s+)?điểm\s+(?P<pts>.+)",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("pts"))
        if len(pts) < 3:
            raise StepEditRefusal("INSUFFICIENT_POINTS", "parser", "Cần ít nhất 3 điểm phân biệt để xác định mặt phẳng.")
        pname = _canon_plane_name(m.group("pname")) or f"({''.join(pts)})"
        return AtomicClause(
            op="plane_through_three_points",
            output_symbol=pname,
            point_inputs=tuple(pts),
            raw_clause=clause,
        )

    # 7b. Plane named by points directly: "Dựng mặt phẳng (MNP)" / "Dựng mặt phẳng cắt (MNP)" / "Dựng (MNP)"
    m = re.fullmatch(
        rf"(?:dựng|vẽ|xác\s+định)\s+(?:(?:(?:mặt\s+phẳng|mp)(?:\s+cắt)?|mặt\s+đáy|đáy)\s+)?\((?P<pts>(?:{pt_pat}){{3,}})\)",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("pts"))
        if len(pts) >= 3:
            return AtomicClause(
                op="plane_through_three_points",
                output_symbol=f"({''.join(pts)})",
                point_inputs=tuple(pts),
                raw_clause=clause,
            )

    # 8a. Orthogonal projection onto plane/line: "Hạ/Xác định hình chiếu vuông góc H của A lên (SBC)"
    m = re.fullmatch(
        rf"(?:hạ|kẻ|dựng|xác\s+định|gọi|lấy)\s+(?:(?P<img_first>{pt_pat})\s+là\s+)?(?:hình\s+chiếu(?:\s+vuông\s+góc)?|chân\s+đường\s+(?:vuông\s+góc|cao))\s+(?(img_first)|(?P<img>{pt_pat})\s+)(?:của|kẻ\s+từ|hạ\s+từ)\s+(?:điểm\s+)?(?P<pt>{pt_pat})\s+(?:lên|xuống|trên|đến)\s+(?P<kind>mặt\s+phẳng|mp|đường\s+thẳng|đt|cạnh|đoạn)?\s*(?P<target>.+)",
        c,
        re.IGNORECASE,
    )
    if m:
        img = m.group("img_first") or m.group("img")
        target_raw = m.group("target").strip()
        kind_kw = (m.group("kind") or "").lower()
        t_pts = _extract_points(target_raw)
        is_line = kind_kw in ("đường thẳng", "đt", "cạnh", "đoạn") or (
            not target_raw.startswith("(") and len(t_pts) == 2
        )
        if is_line:
            return AtomicClause(
                op="orthogonal_projection_line",
                output_symbol=img,
                point_inputs=(m.group("pt"), *(t_pts if len(t_pts) == 2 else ())),
                line_inputs=() if len(t_pts) == 2 else (target_raw,),
                raw_clause=clause,
            )
        return AtomicClause(
            op="orthogonal_projection_plane",
            output_symbol=img,
            point_inputs=(m.group("pt"),),
            plane_inputs=(_canon_plane_name(target_raw) or target_raw,),
            raw_clause=clause,
        )

    # 8b. Altitude / Drop perpendicular: "Dựng đường cao SA ⊥ (ABCD) tại A" / "Kẻ đường cao SH vuông góc với mặt phẳng (ABCD)"
    m = re.fullmatch(
        rf"(?:dựng|hạ|kẻ)\s+(?:đường\s+cao|đoạn\s+vuông\s+góc|đoạn)?\s*(?P<seg>{seg_pat})\s*(?:vuông\s+góc\s+(?:với\s+)?|⊥\s*)(?:mặt\s+phẳng\s+|mp\s+|mặt\s+đáy\s+|đáy\s+|đường\s+thẳng\s+|cạnh\s+)?(?P<target>{plane_pat}|(?-i:{seg_pat})|(?-i:[a-zΔ][0-9']*))(?:\s+tại\s+(?P<foot>{pt_pat}))?",
        c,
        re.IGNORECASE,
    )
    if m:
        seg_pts = _extract_points(m.group("seg"))
        foot = m.group("foot") or (seg_pts[1] if len(seg_pts) == 2 else None)
        if len(seg_pts) == 2 and foot and foot in seg_pts:
            other = seg_pts[1] if seg_pts[0] == foot else seg_pts[0]
            target_raw = m.group("target").strip()
            t_pts = _extract_points(target_raw)
            if not target_raw.startswith("(") and len(t_pts) == 2:
                return AtomicClause(
                    op="orthogonal_projection_line",
                    output_symbol=foot,
                    point_inputs=(other, *t_pts),
                    params={"segment_symbol": m.group("seg"), "is_altitude": "đường cao" in c.lower()},
                    raw_clause=clause,
                )
            return AtomicClause(
                op="orthogonal_projection_plane",
                output_symbol=foot,
                point_inputs=(other,),
                plane_inputs=(_canon_plane_name(target_raw) or target_raw,),
                params={"segment_symbol": m.group("seg"), "is_altitude": "đường cao" in c.lower()},
                raw_clause=clause,
            )

    # 9a. Line-plane or line-line intersection: "Xác định giao điểm E của SB với (MNP)" / "Xác định giao điểm E = SB ∩ (MNP)"
    m = re.fullmatch(
        rf"(?:(?:xác\s+định|tìm|gọi|lấy)\s+(?:(?P<pt_first>{pt_pat})\s+là\s+)?giao\s+điểm\s+(?(pt_first)|(?P<pt>{pt_pat})\s+)của\s+(?:cạnh\s+|đoạn\s+|đường\s+thẳng\s+|đt\s+)?(?P<l1>{seg_pat}|[a-zΔ][0-9']*)\s+(?:và|với)\s+(?:(?P<k2>mặt\s+phẳng|mp|cạnh|đoạn|đường\s+thẳng|đt)\s+)?(?P<t2>{plane_pat}|{seg_pat}|[a-zΔ][0-9']*)|(?:gọi|xác\s+định|tìm)\s+(?:giao\s+điểm\s+)?(?P<pt_b>{pt_pat})\s*=\s*(?P<l1_b>{seg_pat}|[a-zΔ][0-9']*)\s*∩\s*(?P<t2_b>{plane_pat}|{seg_pat}|[a-zΔ][0-9']*))",
        c,
        re.IGNORECASE,
    )
    if m:
        pt = m.group("pt_first") or m.group("pt") or m.group("pt_b")
        l1 = (m.group("l1") or m.group("l1_b")).strip()
        k2 = (m.group("k2") or "").lower()
        t2 = (m.group("t2") or m.group("t2_b")).strip()
        l1_pts = _extract_points(l1)
        t2_pts = _extract_points(t2)
        if k2 in ("cạnh", "đoạn", "đường thẳng", "đt") or (not t2.startswith("(") and len(t2_pts) == 2):
            return AtomicClause(
                op="intersect_line_line",
                output_symbol=pt,
                point_inputs=(*(l1_pts if len(l1_pts) == 2 else ()), *(t2_pts if len(t2_pts) == 2 else ())),
                line_inputs=(
                    *((() if len(l1_pts) == 2 else (l1,))),
                    *((() if len(t2_pts) == 2 else (t2,))),
                ),
                params={"line1": l1, "line2": t2},
                raw_clause=clause,
            )
        return AtomicClause(
            op="intersect_line_plane",
            output_symbol=pt,
            point_inputs=tuple(l1_pts) if len(l1_pts) == 2 else (),
            line_inputs=() if len(l1_pts) == 2 else (l1,),
            plane_inputs=(_canon_plane_name(t2) or t2,),
            params={"line": l1},
            raw_clause=clause,
        )

    # 9a-bis. Intersection of two planes' line and third plane / three planes:
    # "Xác định giao điểm I = Giao tuyến của (α) và (β) ∩ (γ)" / "Xác định giao điểm I của ba mặt phẳng (α), (β) và (γ)"
    m = re.fullmatch(
        rf"(?:xác\s+định|tìm|gọi)\s+(?:giao\s+điểm\s+)?(?P<pt>{pt_pat})\s*(?:=\s*(?:giao\s+tuyến\s+(?:của\s+)?)?(?P<p1>{plane_pat})\s+(?:và|với)\s+(?P<p2>{plane_pat})\s*∩\s*(?P<p3>{plane_pat})|(?:của\s+)?(?:ba|3)\s+(?:mặt\s+phẳng|mp)\s+(?P<p1_b>{plane_pat})\s*,\s*(?P<p2_b>{plane_pat})\s*(?:,|và)\s*(?P<p3_b>{plane_pat}))",
        c,
        re.IGNORECASE,
    )
    if m:
        p1_raw = m.group("p1") or m.group("p1_b")
        p2_raw = m.group("p2") or m.group("p2_b")
        p3_raw = m.group("p3") or m.group("p3_b")
        return AtomicClause(
            op="intersect_three_planes",
            output_symbol=m.group("pt"),
            plane_inputs=(
                _canon_plane_name(p1_raw) or p1_raw,
                _canon_plane_name(p2_raw) or p2_raw,
                _canon_plane_name(p3_raw) or p3_raw,
            ),
            raw_clause=clause,
        )

    # 9b. Plane-plane intersection line: "Dựng giao tuyến (d) của (α) và (β)" / "Tìm giao tuyến d của mặt phẳng (SBC) và mặt phẳng (MNP)"
    m = re.fullmatch(
        rf"(?:dựng|vẽ|tìm|xác\s+định)\s+(?:giao\s+tuyến|trục[^()]*?là\s+giao\s+tuyến)\s*(?P<lname>\([^()]+\)|[a-zΔ][0-9']*)?\s*(?:của\s+)?(?:(?:hai\s+)?(?:mặt\s+phẳng|mp)\s+)?(?P<p1>{plane_pat})\s+(?:và|với)\s+(?:(?:mặt\s+phẳng|mp)\s+)?(?P<p2>{plane_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        return AtomicClause(
            op="intersection_line",
            output_symbol=(m.group("lname") or "").strip("() ") or None,
            plane_inputs=(_canon_plane_name(m.group("p1")) or m.group("p1"), _canon_plane_name(m.group("p2")) or m.group("p2")),
            raw_clause=clause,
        )

    # 10. Base polygon / lateral edges / common perpendicular / segment / line / section / sphere / solid
    m = re.fullmatch(
        r"(?:dựng|vẽ|xác\s+định)\s+(?:mặt\s+)?đáy(?:\s+(?:dưới|trên|đối\s+diện))?\s+(?P<poly>(?:[A-Z][0-9]*'?){3,})(?:\s+của\s+.+)?",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("poly"))
        return AtomicClause(
            op="construct_polygon",
            output_symbol=f"Đáy {''.join(_display_sym(p) for p in pts)}",
            point_inputs=tuple(pts),
            raw_clause=clause,
        )

    m = re.fullmatch(
        r"(?:dựng|vẽ|nối)\s+(?:các\s+)?cạnh\s+bên\s+(?P<segs>.+)",
        c,
        re.IGNORECASE,
    )
    if m:
        segs = [s.strip() for s in m.group("segs").split(",") if s.strip()]
        all_pts: list[str] = []
        pairs: list[list[str]] = []
        for s in segs:
            pts = _extract_points(s)
            if len(pts) != 2:
                raise StepEditRefusal("INVALID_OPERAND", "parser", f"Cạnh '{s}' cần đúng hai điểm đầu mút.")
            pairs.append(pts)
            for p in pts:
                if p not in all_pts:
                    all_pts.append(p)
        return AtomicClause(
            op="construct_segment",
            output_symbol=", ".join(segs),
            point_inputs=tuple(all_pts),
            params={"segments": pairs},
            raw_clause=clause,
        )

    m = re.fullmatch(
        rf"(?:dựng|vẽ|kẻ|nối|xác\s+định)\s+đoạn\s+vuông\s+góc\s+chung\s+(?P<seg>{seg_pat})\s+của\s+(?:hai\s+(?:đường\s+thẳng|cạnh|đường\s+chéo\s+nhau)\s+)?(?:(?:đường\s+thẳng|cạnh|đt)\s+)?(?P<l1>{seg_pat})\s+và\s+(?:(?:đường\s+thẳng|cạnh|đt)\s+)?(?P<l2>{seg_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        l1_pts = _extract_points(m.group("l1"))
        l2_pts = _extract_points(m.group("l2"))
        if len(pts) != 2 or pts[0] == pts[1] or len(l1_pts) != 2 or l1_pts[0] == l1_pts[1] or len(l2_pts) != 2 or l2_pts[0] == l2_pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", "Đoạn vuông góc chung và hai đường thẳng cần các đầu mút phân biệt.")
        return AtomicClause(
            op="construct_segment",
            output_symbol=f"{pts[0]}{pts[1]}",
            point_inputs=(pts[0], pts[1]),
            params={
                "segments": [pts],
                "segment_role": "common_perpendicular",
                "line1_pts": l1_pts,
                "line2_pts": l2_pts,
            },
            raw_clause=clause,
        )

    m = re.fullmatch(
        rf"(?:dựng|vẽ|nối|kẻ)\s+(?:(?P<kind>đoạn\s+thẳng|đoạn|bán\s+kính|đường\s+kính|đường\s+cao|chiều\s+cao|cạnh|đường\s+chéo)\s+)?(?P<seg>[A-Z][0-9]*'?[A-Z][0-9]*'?)(?:\s+của\s+(?P<of>mặt\s+cầu|hình\s+cầu|khối\s+cầu|hình\s+chóp|lăng\s+trụ|mặt\s+đáy|đáy|{plane_pat}))?",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        if len(pts) != 2 or pts[0] == pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", f"Đoạn thẳng '{m.group('seg')}' cần đúng hai đầu mút phân biệt.")
        kind_kw = (m.group("kind") or "").lower()
        of_kw = (m.group("of") or "").lower()
        seg_params: dict[str, Any] = {"segments": [pts]}
        if "bán kính" in kind_kw and ("cầu" in of_kw or not of_kw):
            seg_params["segment_role"] = "sphere_radius"
        elif "đường cao" in kind_kw or "chiều cao" in kind_kw:
            seg_params["segment_role"] = "altitude"
        return AtomicClause(
            op="construct_segment",
            output_symbol=f"{pts[0]}{pts[1]}",
            point_inputs=(pts[0], pts[1]),
            params=seg_params,
            raw_clause=clause,
        )

    m = re.fullmatch(
        r"(?:hoàn\s+thiện|dựng|vẽ)\s+(?:đa\s+giác(?:\s+thiết\s+diện)?|tam\s+giác|tứ\s+giác|ngũ\s+giác)\s+(?P<poly>(?:[A-Z][0-9]*'?){3,})",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("poly"))
        return AtomicClause(
            op="construct_polygon",
            output_symbol="".join(_display_sym(p) for p in pts),
            point_inputs=tuple(pts),
            raw_clause=clause,
        )

    m = re.fullmatch(
        rf"(?:dựng|vẽ|kẻ)\s+(?:đường\s+thẳng|đt)\s*(?P<lname>[a-zΔ][0-9']*|\([^()]+\))?\s*(?:đi\s+)?qua\s+(?:điểm\s+)?(?P<pt>{pt_pat})\s+(?:và\s+)?(?:vuông\s+góc\s+(?:với\s+)?|⊥\s*)(?:(?:mặt\s+phẳng|mp|đáy)\s+)?(?P<pl>{plane_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        return AtomicClause(
            op="construct_line",
            output_symbol=(m.group("lname") or "Δ").strip("() "),
            point_inputs=(m.group("pt"),),
            plane_inputs=(_canon_plane_name(m.group("pl")) or m.group("pl"),),
            params={"mode": "perpendicular_to_plane"},
            raw_clause=clause,
        )

    m = re.fullmatch(
        r"(?:dựng|vẽ|kẻ|xác\s+định)\s+(?:đường\s+thẳng|đt)\s+(?:qua\s+hai\s+điểm\s+|chứa\s+(?:cạnh\s+|đoạn\s+)?)?(?P<seg>[A-Z][0-9]*'?[A-Z][0-9]*'?|[A-Z][0-9]*'?\s*(?:,|và)\s*[A-Z][0-9]*'?)",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("seg"))
        if len(pts) != 2 or pts[0] == pts[1]:
            raise StepEditRefusal("INVALID_OPERAND", "parser", "Đường thẳng cần đúng hai điểm phân biệt.")
        return AtomicClause(
            op="construct_line",
            output_symbol=f"{pts[0]}{pts[1]}",
            point_inputs=(pts[0], pts[1]),
            raw_clause=clause,
        )

    m = re.fullmatch(
        r"(?:dựng\s+các\s+giao\s+tuyến\s+và\s+)?(?:hoàn\s+thiện|dựng|vẽ|xác\s+định)\s+thiết\s+diện(?:\s+(?:tam\s+giác|tứ\s+giác|ngũ\s+giác|lục\s+giác|đa\s+giác))?\s+\(?(?P<poly>(?:[A-Z][0-9]*'?){3,})\)?",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("poly"))
        return AtomicClause(
            op="construct_section",
            output_symbol="".join(_display_sym(p) for p in pts),
            point_inputs=tuple(pts),
            raw_clause=clause,
        )

    m = re.fullmatch(
        rf"(?:dựng|vẽ|tạo|xác\s+định)\s+thiết\s+diện(?:\s+[^()]+?)?\s+(?:cắt\s+bởi|của\s+mặt\s+phẳng|bởi)\s+(?:mặt\s+phẳng\s+|mp\s+)?(?P<plane>{plane_pat})",
        c,
        re.IGNORECASE,
    )
    if m:
        return AtomicClause(
            op="construct_section",
            plane_inputs=(_canon_plane_name(m.group("plane")) or m.group("plane"),),
            raw_clause=clause,
        )

    m = re.fullmatch(
        rf"(?:xác\s+định|gọi|tìm)\s+tâm\s+mặt\s+cầu\s+ngoại\s+tiếp\s+(?P<pt>{pt_pat})\s+của\s+(?:hình\s+chóp\s+|khối\s+chóp\s+|lăng\s+trụ\s+|tứ\s+diện\s+)?(?P<solid>(?:[A-Z][0-9]*'?)+(?:\.(?:[A-Z][0-9]*'?)+)?)",
        c,
        re.IGNORECASE,
    )
    if m:
        return AtomicClause(
            op="circumscribed_sphere",
            output_symbol=m.group("pt"),
            solid_input=m.group("solid"),
            point_inputs=(m.group("pt"),),
            params={"target_kind": "center_point"},
            raw_clause=clause,
        )

    m = re.fullmatch(
        rf"(?:dựng|vẽ)\s+mặt\s+cầu(?:\s+ngoại\s+tiếp|\s+nội\s+tiếp)?\s*(?P<sname>\([^()]+\))?\s*tâm\s+(?P<center>{pt_pat})(?:\s*(?:,|và)?\s*(?:đi\s+)?qua\s+(?P<rim>{pt_pat}))?",
        c,
        re.IGNORECASE,
    )
    if m:
        op = "circumscribed_sphere" if "ngoại tiếp" in c.lower() else "ball_center_rim"
        pts = [m.group("center")] + ([m.group("rim")] if m.group("rim") else [])
        return AtomicClause(
            op=op,
            output_symbol=m.group("sname") or "(S)",
            point_inputs=tuple(pts),
            raw_clause=clause,
        )

    m = re.fullmatch(
        r"(?:hoàn\s+thiện|dựng)\s+(?:(?:hình|khối)\s+)?(?:chóp|lăng\s+trụ|tứ\s+diện|lập\s+phương|hộp)(?:\s+(?:đứng|đều|xiên|tam\s+giác|tứ\s+giác|chữ\s+nhật))*\s+(?P<solid>(?:[A-Z][0-9]*'?)+(?:\.(?:[A-Z][0-9]*'?)+)?)",
        c,
        re.IGNORECASE,
    )
    if m:
        pts = _extract_points(m.group("solid"))
        return AtomicClause(
            op="construct_solid",
            output_symbol=m.group("solid"),
            solid_input=m.group("solid"),
            point_inputs=tuple(pts),
            raw_clause=clause,
        )

    if re.search(r"\b(?:hình\s+nón|khối\s+nón|mặt\s+nón|hình\s+trụ|khối\s+trụ|mặt\s+trụ|nón\s+tròn\s+xoay|khối\s+tròn\s+xoay)\b", c, re.IGNORECASE):
        raise StepEditRefusal(
            "UNSUPPORTED_CURVED_OR_FREEFORM_STEP",
            "parser",
            f"Phép dựng khối/mặt tròn xoay trong '{clause}' nằm ngoài phạm vi chỉnh sửa bước dựng hình phẳng/chóp hiện tại.",
        )

    raise StepEditRefusal(
        "UNSUPPORTED_STEP_SYNTAX",
        "parser",
        (
            f"Chưa nhận diện được phép dựng hình hợp lệ trong câu '{clause}'. "
            "Hãy mô tả rõ phép dựng (ví dụ: 'Xác định trung điểm H của AB', "
            "'Lấy điểm M thuộc SA sao cho SM = 1/3 SA', "
            "'Dựng mặt phẳng (α) qua H và vuông góc với AB', "
            "'Xác định giao điểm E của SB với (MNP)')."
        ),
    )


def parse_vietnamese_construction_step(text: str) -> ParsedStepIntent:
    """Parse one or more Vietnamese geometry construction clauses deterministically (0 LLM calls)."""
    norm = _normalize_vi_math(text)
    if not norm:
        raise StepEditRefusal("EMPTY_STEP_INSTRUCTION", "parser", "Nội dung bước dựng không được để trống.")
    if any(tok in norm.lower() for tok in ("chọn bừa", "đoán", "tọa độ giả", "giả sử tọa độ")):
        raise StepEditRefusal(
            "UNSUPPORTED_STEP_SYNTAX",
            "parser",
            "Không thể áp dụng tọa độ tự gán; mọi điểm mới phải được xác định bằng phép dựng hình học.",
        )
    raw_clauses = _split_compound_clauses(norm)
    if not raw_clauses:
        raise StepEditRefusal("EMPTY_STEP_INSTRUCTION", "parser", "Không tìm thấy câu lệnh dựng hình hợp lệ.")

    clauses = tuple(_parse_single_clause(cl) for cl in raw_clauses)
    reg_ops: list[str] = []
    for cl in clauses:
        for rop in OP_TO_REGISTRY.get(cl.op, (cl.op,)):
            if rop not in reg_ops:
                reg_ops.append(rop)
    sig_payload = [
        {
            "op": c.op,
            "out": c.output_symbol,
            "pts": list(c.point_inputs),
            "pls": list(c.plane_inputs),
            "lns": list(c.line_inputs),
            "params": c.params,
        }
        for c in clauses
    ]
    intent_signature = hashlib.sha256(
        json.dumps(sig_payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ).hexdigest()[:24]
    return ParsedStepIntent(
        raw_text=text,
        normalized_text=norm,
        clauses=clauses,
        registry_operations=tuple(reg_ops),
        intent_signature=intent_signature,
    )


# ── Exact memory hydration / serialization helpers ──────────────────────────────
def _scene_metric(scene3d: dict[str, Any]) -> _m.Metric | None:
    mat = scene3d.get("chart_metric")
    if mat is None:
        return None
    return _m.Metric(tuple(tuple(Fraction(cell) for cell in row) for row in mat))


def _hydrate_object_value(obj: dict[str, Any], mem: dict[str, Any]) -> Any:
    """Hydrate exact Kernel value from a Scene3D JSON object without floating-point approximation."""
    otype = obj.get("type")
    if otype == "point3":
        xyz = obj.get("xyz")
        return Vec3.of(*xyz)
    if otype == "vector3":
        xyz = obj.get("xyz")
        return Vec3.of(*xyz)
    if otype == "line3":
        return Line3(Vec3.of(*obj["point"]), Vec3.of(*obj["direction"]))
    if otype == "segment3":
        return Segment3(Vec3.of(*obj["point_a"]), Vec3.of(*obj["point_b"]))
    if otype == "plane3":
        return Plane3(Vec3.of(*obj["point"]), Vec3.of(*obj["normal"]))
    if otype == "polygon3":
        return tuple(Vec3.of(*v) for v in (obj.get("vertices") or ()))
    if otype == "solid":
        verts = tuple(Vec3.of(*v) for v in (obj.get("vertices") or ()))
        faces = tuple(tuple(int(i) for i in f) for f in (obj.get("faces") or ()))
        return Polyhedron(vertices=verts, faces=faces)
    if otype == "section":
        solid_id = next((d for d in (obj.get("depends") or ()) if isinstance(mem.get(d), Polyhedron)), None)
        plane_id = next((d for d in (obj.get("depends") or ()) if isinstance(mem.get(d), Plane3)), None)
        if solid_id and plane_id:
            return cross_section(mem[solid_id], mem[plane_id])
        return Section(
            polygon=tuple(Vec3.of(*v) for v in (obj.get("polygon") or ())),
            steps=tuple(),
            vertex_sources=tuple(),
        )
    if otype == "circle3":
        return Circle3(
            center=Vec3.of(*obj["center"]),
            normal=Vec3.of(*obj["normal"]),
            radius_sq=Fraction(obj["radius_sq"]),
        )
    if otype == "ellipse3":
        return Ellipse3(
            center=Vec3.of(*obj["center"]),
            normal=Vec3.of(*obj["normal"]),
            major_dir=Vec3.of(*obj["major_dir"]),
            minor_dir=Vec3.of(*obj["minor_dir"]),
            semi_major_sq=Fraction(obj["semi_major_sq"]),
            semi_minor_sq=Fraction(obj["semi_minor_sq"]),
        )
    if otype == "curved_solid":
        anchor = Vec3.of(*obj["anchor"])
        apex = Vec3.of(*obj["apex_or_top"]) if obj.get("apex_or_top") else None
        rim = Vec3.of(*obj["rim_point"]) if obj.get("rim_point") else None
        rsq = Fraction(obj["radius_sq"]) if obj.get("radius_sq") is not None else None
        is_axial = _is_axial_curved_kind(obj.get("curved_kind"))
        hsq = Fraction(obj["height_sq"]) if (is_axial and obj.get("height_sq") is not None) else None
        return CurvedSolid(
            kind=obj["curved_kind"],
            anchor=anchor,
            apex_or_top=apex,
            rim_point=rim,
            radius_sq_khai=rsq if rim is None else None,
            height_sq_khai=hsq if (apex is None and is_axial) else None,
        )
    if otype == "quantity":
        ex_raw = obj.get("exact")
        if obj.get("witness_only") or (isinstance(ex_raw, dict) and ex_raw.get("mode") == "witness_only"):
            if isinstance(ex_raw, dict) and isinstance(ex_raw.get("line_key"), str):
                return ("quantity_line_key", ex_raw["line_key"])
            return ("quantity_witness_only", json.dumps(ex_raw if isinstance(ex_raw, dict) else {"mode": "witness_only"}, sort_keys=True, ensure_ascii=False))
        if isinstance(ex_raw, dict) and isinstance(ex_raw.get("coef"), str):
            ex_coef = parse_exact(ex_raw["coef"])
            if ex_coef is not None:
                return ex_coef
        if ex_raw is not None:
            ex = parse_exact(ex_raw)
            if ex is not None:
                return ex
        if obj.get("value") is not None:
            parsed_val = parse_exact(obj["value"])
            if parsed_val is not None:
                return parsed_val
        if isinstance(ex_raw, dict):
            if isinstance(ex_raw.get("cos_sq"), str):
                try:
                    return ("quantity_cos_sq", Fraction(ex_raw["cos_sq"]))
                except (ValueError, ZeroDivisionError):
                    pass
            if isinstance(ex_raw.get("line_key"), str):
                return ("quantity_line_key", ex_raw["line_key"])
            if isinstance(ex_raw.get("area"), dict) and isinstance(ex_raw["area"].get("coef"), str):
                ar = parse_exact(ex_raw["area"]["coef"])
                if ar is not None:
                    return ("quantity_section", ex_raw.get("kind"), ex_raw.get("vertex_count"), ex_raw.get("section_type"), ar)
            if isinstance(ex_raw.get("xyz"), list) and len(ex_raw["xyz"]) == 3:
                try:
                    return ("quantity_point", Vec3.of(*ex_raw["xyz"]))
                except (ValueError, ZeroDivisionError):
                    pass
            return ("quantity_dict", json.dumps(ex_raw, sort_keys=True, ensure_ascii=False))
        if obj.get("value") is not None:
            return ("quantity_text", str(obj["value"]).strip())
    return None


def _exact_xyz_list(v: Vec3) -> list[str]:
    return [str(v.x), str(v.y), str(v.z)]


def _recover_divide_segment_params(
    obj: dict[str, Any],
    mem: dict[str, Any],
) -> tuple[str, str, Fraction] | None:
    """Recover exact `(a_id, b_id, t)` for an existing `divide_segment` point from `source.params` or `Vec3` coordinates."""
    src = obj.get("source") or {}
    params = src.get("params") or {}
    if isinstance(params.get("a"), str) and isinstance(params.get("b"), str) and params.get("ratio"):
        try:
            return params["a"], params["b"], Fraction(str(params["ratio"]))
        except (ValueError, ZeroDivisionError):
            pass
    deps = [d for d in (obj.get("depends") or ()) if isinstance(mem.get(d), Vec3)]
    if len(deps) != 2 or not obj.get("xyz"):
        return None
    a_id, b_id = deps[0], deps[1]
    pa, pb = mem[a_id], mem[b_id]
    pt = Vec3.of(*obj["xyz"])
    d = pb - pa
    if d.is_zero():
        return None
    for attr in ("x", "y", "z"):
        dv = getattr(d, attr)
        if dv != 0:
            t = (getattr(pt, attr) - getattr(pa, attr)) / dv
            if (pa + d.scale(t)) == pt:
                return a_id, b_id, t
    return None


def _reevaluate_object(
    obj: dict[str, Any],
    mem: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
) -> Any:
    """Deterministically re-evaluate a single downstream dependent object using Exact Kernel primitives."""
    prod = obj.get("producer") or (obj.get("source") or {}).get("instruction") or ""
    raw_deps = list(obj.get("depends") or ())
    if obj.get("type") == "quantity" and obj.get("computational_depends"):
        comp_deps = list(obj.get("computational_depends") or ())
        deps = [*comp_deps, *(d for d in raw_deps if d not in comp_deps)]
    else:
        deps = raw_deps
    otype = obj.get("type")

    if prod in ("construct_point.midpoint", "op.midpoint_segment"):
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Điểm '{obj['id']}' thiếu hai đầu mút.")
        return K.midpoint(mem[pts[0]], mem[pts[1]])

    if prod in ("construct_point.divide_segment", "op.divide_segment_ratio"):
        recovered = _recover_divide_segment_params(obj, mem)
        if recovered is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Không xác định được tỉ lệ chia đoạn của điểm '{obj['id']}'.")
        a_id, b_id, t = recovered
        return K.divide_segment(mem[a_id], mem[b_id], t)

    if prod in ("construct_point.centroid", "op.triangle_centroid"):
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) < 3:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Trọng tâm '{obj['id']}' thiếu đủ đỉnh tam giác.")
        acc = mem[pts[0]] + mem[pts[1]] + mem[pts[2]]
        return acc.scale(Fraction(1, 3))

    if prod in ("op.triangle_circumcenter", "op.triangle_orthocenter"):
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) < 3:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Điểm đặc biệt '{obj['id']}' thiếu ba đỉnh tam giác.")
        pa, pb, pc = mem[pts[0]], mem[pts[1]], mem[pts[2]]
        u, v = pb - pa, pc - pa
        g11, g12, g22 = _m.dot(u, u), _m.dot(u, v), _m.dot(v, v)
        delta = g11 * g22 - g12 * g12
        if delta <= 0:
            raise GeometryError("COLLINEAR_POINTS", "Tam giác suy biến khi tính lại điểm đặc biệt.")
        if prod == "op.triangle_circumcenter":
            alpha = (g22 * (g11 - g12)) / (2 * delta)
            beta = (g11 * (g22 - g12)) / (2 * delta)
        else:
            alpha = (g12 * (g22 - g12)) / delta
            beta = (g12 * (g11 - g12)) / delta
        return pa + u.scale(alpha) + v.scale(beta)

    if prod == "construct_point.project_onto":
        pt_id = next((d for d in deps if isinstance(mem.get(d), Vec3)), None)
        target_id = next((d for d in deps if isinstance(mem.get(d), (Plane3, Line3))), None)
        if pt_id is None or target_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Hình chiếu '{obj['id']}' thiếu điểm hoặc đối tượng chiếu.")
        tgt = mem[target_id]
        if isinstance(tgt, Plane3):
            return K.project_point_onto_plane(mem[pt_id], tgt)
        return K.project_point_onto_line(mem[pt_id], tgt)

    if prod in ("op.project_point_to_line", "op.project_point_to_plane", "op.sphere_plane_tangency"):
        pt_deps = [d for d in deps if isinstance(mem.get(d), Vec3)]
        tgt_id = next((d for d in deps if isinstance(mem.get(d), (Plane3, Line3))), None)
        if not pt_deps or tgt_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Phép chiếu '{obj['id']}' thiếu điểm nguồn hoặc đối tượng chiếu.")
        src_pt = mem[pt_deps[0]]
        tgt = mem[tgt_id]
        foot = K.project_point_onto_plane(src_pt, tgt) if isinstance(tgt, Plane3) else K.project_point_onto_line(src_pt, tgt)
        if otype == "point3":
            return foot
        if P.same_point(src_pt, foot):
            raise GeometryError("DEGENERATE_SEGMENT", "Điểm nguồn trùng với hình chiếu vuông góc.")
        if otype == "segment3":
            return Segment3.between(src_pt, foot)
        if otype == "line3":
            return Line3.through(src_pt, foot)

    if prod in ("construct_point.intersect_line_plane", "op.intersect_line_plane"):
        ln_id = next((d for d in deps if isinstance(mem.get(d), Line3)), None)
        pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if ln_id is None or pl_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Giao điểm '{obj['id']}' thiếu đường thẳng hoặc mặt phẳng.")
        return K.intersect_line_plane(mem[ln_id], mem[pl_id])

    if prod in ("construct_point.intersect_line_line", "construct_point.intersect_lines", "op.intersect_coplanar_lines"):
        lns = [d for d in deps if isinstance(mem.get(d), Line3)]
        if len(lns) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Giao điểm '{obj['id']}' cần hai đường thẳng.")
        return K.intersect_line_line(mem[lns[0]], mem[lns[1]])

    if prod == "construct_point.translate":
        pt_id = next((d for d in deps if by_id.get(d, {}).get("type") == "point3"), None)
        vec_id = next((d for d in deps if by_id.get(d, {}).get("type") == "vector3"), None)
        if pt_id is None or vec_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Điểm tịnh tiến '{obj['id']}' thiếu điểm gốc hoặc vectơ.")
        return K.translate(mem[pt_id], mem[vec_id])

    if prod == "op.translate_point_by_vector":
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 3:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Điểm tịnh tiến '{obj['id']}' thiếu điểm gốc hoặc vectơ.")
        return K.translate(mem[pts[0]], mem[pts[2]] - mem[pts[1]])

    if prod == "op.point_reflection":
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Điểm đối xứng '{obj['id']}' thiếu điểm gốc hoặc tâm đối xứng.")
        return K.translate(mem[pts[1]], mem[pts[1]] - mem[pts[0]])

    if prod in ("construct_line", "op.line_through_points"):
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Đường thẳng '{obj['id']}' thiếu hai điểm.")
        return Line3.through(mem[pts[0]], mem[pts[1]])

    if prod == "op.line_parallel_through_point":
        pt_id = next((d for d in deps if isinstance(mem.get(d), Vec3)), None)
        ln_id = next((d for d in deps if isinstance(mem.get(d), Line3)), None)
        if pt_id is None or ln_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Đường thẳng song song '{obj['id']}' thiếu điểm hoặc đường tham chiếu.")
        return K.line_through_point_parallel_to(mem[pt_id], mem[ln_id])

    if prod == "op.project_line_to_plane":
        ln_id = next((d for d in deps if isinstance(mem.get(d), Line3)), None)
        pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if ln_id is None or pl_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Hình chiếu đường thẳng '{obj['id']}' thiếu toán hạng.")
        ln_v, pl_v = mem[ln_id], mem[pl_id]
        return Line3.through(K.project_point_onto_plane(ln_v.point, pl_v), K.project_point_onto_plane(ln_v.point + ln_v.direction, pl_v))

    if prod in (
        "construct_segment",
        "op.connect_segment",
    ) or (
        otype == "segment3"
        and prod
        in (
            "angle_line_plane_witness",
            "angle_lines_witness",
            "dihedral_linear_angle_witness",
            "circumscribed_sphere_radius_witness",
            "sphere_plane_radius_witness",
            "cone_circumsphere_bisector_witness",
            "perp_face_altitude_witness",
        )
    ):
        eids = list(obj.get("endpoint_ids") or ())
        pts = eids if (len(eids) == 2 and all(isinstance(mem.get(x), Vec3) for x in eids)) else [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Đoạn thẳng '{obj['id']}' thiếu hai đầu mút.")
        return Segment3.between(mem[pts[0]], mem[pts[1]])

    if prod == "cone_circumsphere_bisector_witness" and otype == "point3":
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Điểm trung điểm '{obj['id']}' thiếu hai đầu mút.")
        return K.midpoint(mem[pts[0]], mem[pts[1]])

    if prod == "cone_circumsphere_bisector_witness" and otype == "plane3":
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Mặt trung trực '{obj['id']}' thiếu hai đầu mút.")
        mid = K.midpoint(mem[pts[0]], mem[pts[1]])
        axis_ln = Line3.through(mem[pts[0]], mem[pts[1]])
        return K.plane_through_point_perpendicular_to(mid, axis_ln)

    if prod == "perp_face_altitude_witness" and otype == "point3":
        pt_deps = [d for d in deps if isinstance(mem.get(d), Vec3)]
        tgt_id = next((d for d in deps if isinstance(mem.get(d), (Plane3, Line3))), None)
        if pt_deps and tgt_id is not None:
            tgt = mem[tgt_id]
            return K.project_point_onto_plane(mem[pt_deps[0]], tgt) if isinstance(tgt, Plane3) else K.project_point_onto_line(mem[pt_deps[0]], tgt)

    if prod in ("construct_plane", "op.plane_through_three_points"):
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) < 3:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Mặt phẳng '{obj['id']}' cần ít nhất ba điểm.")
        p0 = mem[pts[0]]
        chosen: tuple[Vec3, Vec3, Vec3] | None = None
        for i in range(1, len(pts)):
            for j in range(i + 1, len(pts)):
                if not P.collinear(p0, mem[pts[i]], mem[pts[j]]):
                    chosen = (p0, mem[pts[i]], mem[pts[j]])
                    break
            if chosen:
                break
        if chosen is None:
            raise GeometryError("COLLINEAR_POINTS", "Các điểm thẳng hàng, không xác định được mặt phẳng.")
        pl = Plane3.through(*chosen)
        for p in pts[3:]:
            if not P.point_on_plane(mem[p], pl):
                raise GeometryError("NON_COPLANAR_POINTS", f"Điểm '{p}' không đồng phẳng với các điểm còn lại.")
        return pl

    if prod == "op.plane_through_line_parallel_line":
        lns = [d for d in deps if isinstance(mem.get(d), Line3)]
        if len(lns) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Mặt phẳng '{obj['id']}' thiếu hai đường thẳng.")
        ln_base, ln_dir = mem[lns[0]], mem[lns[1]]
        return Plane3.through(ln_base.point, ln_base.point + ln_base.direction, ln_base.point + ln_dir.direction)

    if prod in ("plane_perpendicular_to_line", "op.plane_through_point_perp_line"):
        pt_id = next((d for d in deps if by_id.get(d, {}).get("type") == "point3"), None)
        ln_id = next((d for d in deps if by_id.get(d, {}).get("type") == "line3"), None)
        if pt_id is None or ln_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Mặt phẳng '{obj['id']}' thiếu điểm đi qua hoặc đường vuông góc.")
        return K.plane_through_point_perpendicular_to(mem[pt_id], mem[ln_id])

    if prod in ("intersect_plane_plane", "op.intersect_planes"):
        pls = [d for d in deps if isinstance(mem.get(d), Plane3)]
        if len(pls) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Giao tuyến '{obj['id']}' cần hai mặt phẳng.")
        return K.intersect_plane_plane(mem[pls[0]], mem[pls[1]])

    if prod == "construct_polygon":
        vids = list(obj.get("vertex_ids") or deps)
        pts = tuple(mem[v] for v in vids)
        for idx_k in range(3, len(pts)):
            if not P.coplanar(pts[0], pts[1], pts[2], pts[idx_k]):
                raise GeometryError("NON_COPLANAR_POINTS", f"Đỉnh '{vids[idx_k]}' không đồng phẳng trong đa giác.")
        return pts

    if prod == "construct_solid":
        vids = list(obj.get("vertex_ids") or deps)
        faces = tuple(tuple(int(i) for i in f) for f in (obj.get("faces") or ()))
        return Polyhedron(vertices=tuple(mem[v] for v in vids), faces=faces)

    if prod in ("construct_section", "op.polyhedron_plane_section"):
        sol_id = next((d for d in deps if isinstance(mem.get(d), Polyhedron)), None)
        pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if sol_id is None or pl_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Thiết diện '{obj['id']}' thiếu khối hoặc mặt phẳng cắt.")
        return cross_section(mem[sol_id], mem[pl_id])

    if prod.startswith("construct_curved_solid"):
        kind = obj["curved_kind"]
        # Infer center/top/rim from `depends` order (first non-quantity point is anchor when originalrim/top match)
        pt_deps = [d for d in deps if by_id.get(d, {}).get("type") == "point3"]
        qty_deps = [d for d in deps if by_id.get(d, {}).get("type") == "quantity"]
        if not pt_deps:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Khối cong '{obj['id']}' thiếu tâm.")
        anchor_id = pt_deps[0]
        is_axisless = _is_axisless_curved_kind(kind)
        is_axial = _is_axial_curved_kind(kind)
        rim_id = pt_deps[-1] if (is_axisless and len(pt_deps) >= 2) else (pt_deps[1] if len(pt_deps) >= 2 and obj.get("rim_point") else None)
        top_id = pt_deps[1] if (is_axial and len(pt_deps) >= 2 and obj.get("apex_or_top")) else None
        if is_axisless and len(pt_deps) == 2 and obj.get("anchor"):
            # Preserve semantic distinction: in balls with `depends = [I, S]`, center matches `anchor` originally
            orig_anchor = Vec3.of(*obj["anchor"])
            for cand in pt_deps:
                orig_cand_obj = by_id.get(cand)
                if orig_cand_obj and orig_cand_obj.get("xyz") and Vec3.of(*orig_cand_obj["xyz"]) == orig_anchor:
                    anchor_id = cand
                    rim_id = next((x for x in pt_deps if x != cand), cand)
                    break
        rsq = None
        if rim_id is None and obj.get("radius_sq") is not None:
            rsq = Fraction(obj["radius_sq"])
            for qd in qty_deps:
                qv = mem.get(qd)
                if isinstance(qv, Fraction):
                    rsq = qv * qv
                elif isinstance(qv, Radical) and qv.mu == 0:
                    rsq = qv.he * qv.he * qv.can
        return CurvedSolid(
            kind=kind,
            anchor=mem[anchor_id],
            apex_or_top=mem[top_id] if top_id else None,
            rim_point=mem[rim_id] if rim_id else None,
            radius_sq_khai=rsq if rim_id is None else None,
            height_sq_khai=Fraction(obj["height_sq"]) if (is_axial and top_id is None and obj.get("height_sq") is not None) else None,
        )

    if prod == "intersect_plane_curved":
        sol_id = next((d for d in deps if isinstance(mem.get(d), CurvedSolid)), None)
        pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if sol_id is None or pl_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Đường tròn giao tuyến '{obj['id']}' thiếu khối cong hoặc mặt phẳng.")
        return CV.intersect_plane_curved(mem[sol_id], mem[pl_id])

    if prod == "intersect_plane_curved_ellipse":
        sol_id = next((d for d in deps if isinstance(mem.get(d), CurvedSolid)), None)
        pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if sol_id is None or pl_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Elip giao tuyến '{obj['id']}' thiếu khối trụ hoặc mặt phẳng.")
        return CV.intersect_plane_curved_ellipse(mem[sol_id], mem[pl_id])

    if prod.startswith("measure."):
        qty = prod.split(".", 1)[1]
        if qty == "volume":
            subj = next((mem[d] for d in deps if isinstance(mem.get(d), (Polyhedron, CurvedSolid))), None)
            if subj is None:
                raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Không tìm thấy khối cho phép đo thể tích '{obj['id']}'.")
            return volume_of(subj)
        if qty == "area":
            subj = next(
                (mem[d] for d in deps if isinstance(mem.get(d), (Section, Circle3, Ellipse3, tuple))),
                None,
            )
            if subj is None:
                raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Không tìm thấy hình phẳng cho phép đo diện tích '{obj['id']}'.")
            return area_of(subj)
        if qty == "radius":
            subj = next((mem[d] for d in deps if isinstance(mem.get(d), (Circle3, CurvedSolid))), None)
            if subj is None:
                raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Không tìm thấy khối cầu/đường tròn cho bán kính '{obj['id']}'.")
            return CV.ban_kinh(subj)
        if qty == "lateral_area":
            subj = next((mem[d] for d in deps if isinstance(mem.get(d), CurvedSolid)), None)
            return lateral_area_of(subj)
        if qty == "distance" and len(deps) >= 2:
            a, b = mem[deps[0]], mem[deps[1]]
            if isinstance(a, Vec3) and isinstance(b, Plane3):
                d2 = M.distance_sq_point_plane(a, b)
            elif isinstance(a, Plane3) and isinstance(b, Vec3):
                d2 = M.distance_sq_point_plane(b, a)
            elif isinstance(a, Vec3) and isinstance(b, Line3):
                d2 = M.distance_sq_point_line(a, b)
            elif isinstance(a, Line3) and isinstance(b, Vec3):
                d2 = M.distance_sq_point_line(b, a)
            elif isinstance(a, Vec3) and isinstance(b, Vec3):
                d2 = M.distance_sq(a, b)
            elif isinstance(a, Line3) and isinstance(b, Line3):
                d2 = M.distance_sq_lines(a, b)
            elif isinstance(a, Line3) and isinstance(b, Plane3):
                d2 = M.distance_sq_line_plane(a, b)
            elif isinstance(a, Plane3) and isinstance(b, Line3):
                d2 = M.distance_sq_line_plane(b, a)
            elif isinstance(a, Plane3) and isinstance(b, Plane3):
                d2 = M.distance_sq_planes(a, b)
            else:
                raise GeometryError("INVALID_MEASURE_OPERANDS", "Cặp đối tượng đo khoảng cách không hợp lệ.")
            return sqrt_rational(d2)
        if qty == "angle_cos_sq" and len(deps) >= 2:
            return M.cos_sq_giua(mem[deps[0]], mem[deps[1]])
        if qty == "total_area":
            subj = next((mem[d] for d in deps if isinstance(mem.get(d), CurvedSolid)), None)
            if subj is not None:
                lat = lateral_area_of(subj)
                n_bases = _curved_base_disc_count(subj.kind)
                if n_bases == 0:
                    return lat
                base_disc = radical_make(subj.radius_sq, 1, 1)
                bases = times_rational(base_disc, Fraction(n_bases))
                return radical_add(lat, bases)
            q_vals = [mem[d] for d in deps if isinstance(mem.get(d), (Fraction, Radical))]
            if len(q_vals) == 2:
                return radical_add(q_vals[0], q_vals[1])
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Không tìm thấy khối cong cho diện tích toàn phần '{obj['id']}'.")

    if prod in ("plane_parallel_to_plane", "op.plane_through_point_parallel_plane"):
        pt_id = next((d for d in deps if isinstance(mem.get(d), Vec3)), None)
        ref_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if pt_id is None or ref_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Mặt phẳng song song '{obj['id']}' thiếu điểm đi qua hoặc mặt phẳng tham chiếu.")
        return K.plane_through_point_parallel_to(mem[pt_id], mem[ref_id])

    if prod in ("line_perpendicular_to_plane", "op.line_perp_plane_through_point"):
        pt_id = next((d for d in deps if isinstance(mem.get(d), Vec3)), None)
        pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
        if pt_id is None or pl_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Đường thẳng vuông góc '{obj['id']}' thiếu điểm hoặc mặt phẳng.")
        dir_v = _m.normal_vector(mem[pl_id].normal)
        if dir_v.is_zero():
            raise GeometryError("ZERO_VECTOR", "Vectơ pháp tuyến suy biến.")
        return Line3(mem[pt_id], dir_v)

    if prod == "op.common_perpendicular_skew_lines":
        lns = [d for d in deps if isinstance(mem.get(d), Line3)]
        if len(lns) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Đoạn vuông góc chung '{obj['id']}' thiếu hai đường thẳng.")
        p1, p2 = K.common_perpendicular_feet(mem[lns[0]], mem[lns[1]])
        if otype == "segment3":
            return Segment3.between(p1, p2)
        if otype == "line3":
            return Line3.through(p1, p2)
        if otype == "point3":
            return p1 if not deps or "2" not in str(obj.get("id") or "") else p2

    if prod == "construct_plane_from_equation":
        return _hydrate_object_value(obj, mem)

    if prod == "circumscribed_sphere.center" or (prod == "op.circumscribed_sphere_polyhedron" and otype == "point3"):
        sol_id = next((d for d in deps if isinstance(mem.get(d), Polyhedron)), None)
        if sol_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Tâm mặt cầu ngoại tiếp '{obj['id']}' thiếu khối đa diện.")
        c_ex, _ = circumscribed_sphere(mem[sol_id].vertices)
        return c_ex

    if prod == "op.circumscribed_sphere_polyhedron" and otype == "curved_solid":
        sol_id = next((d for d in deps if isinstance(mem.get(d), Polyhedron)), None)
        if sol_id is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Mặt cầu ngoại tiếp '{obj['id']}' thiếu khối đa diện.")
        c_ex, rsq_ex = circumscribed_sphere(mem[sol_id].vertices)
        return CurvedSolid(_AXISLESS_CURVED_KIND, anchor=c_ex, apex_or_top=None, rim_point=None, radius_sq_khai=rsq_ex)

    if prod.startswith("goal.") and otype == "quantity":
        ex_d = obj.get("exact") if isinstance(obj.get("exact"), dict) else {}
        is_witness_only = bool(obj.get("witness_only")) or ex_d.get("mode") == "witness_only"
        if "value" not in obj and "exact" not in obj and not is_witness_only:
            return None
        gkind = prod.split(".", 1)[1]
        if gkind == "construct_intersection_line":
            from app.simulation.construction.state import canonical_line_key

            pls = [mem[d] for d in deps if isinstance(mem.get(d), Plane3)]
            ln_v = K.intersect_plane_plane(pls[0], pls[1]) if len(pls) >= 2 else next((mem[d] for d in deps if isinstance(mem.get(d), Line3)), None)
            if isinstance(ln_v, Line3):
                return ("quantity_line_key", canonical_line_key(ln_v))
        if gkind in ("construct_section", "construct_curved_section"):
            sec_v = next((mem[d] for d in deps if isinstance(mem.get(d), (Section, Circle3, Ellipse3))), None)
            if is_witness_only:
                return ("quantity_witness_only", json.dumps(ex_d or {"mode": "witness_only"}, sort_keys=True, ensure_ascii=False))
            if sec_v is not None and isinstance(ex_d.get("area"), dict):
                vc = len(sec_v.polygon) if isinstance(sec_v, Section) else ex_d.get("vertex_count")
                return ("quantity_section", ex_d.get("kind"), vc, ex_d.get("section_type"), area_of(sec_v))
        if is_witness_only:
            return _hydrate_object_value(obj, mem)
        if gkind == "distance_point_plane":
            pt_id = next((d for d in deps if isinstance(mem.get(d), Vec3)), None)
            pl_id = next((d for d in deps if isinstance(mem.get(d), Plane3)), None)
            if pt_id and pl_id:
                return sqrt_rational(M.distance_sq_point_plane(mem[pt_id], mem[pl_id]))
        if gkind == "distance_point_line":
            pt_id = next((d for d in deps if isinstance(mem.get(d), Vec3)), None)
            ln_id = next((d for d in deps if isinstance(mem.get(d), Line3)), None)
            if pt_id and ln_id:
                return sqrt_rational(M.distance_sq_point_line(mem[pt_id], mem[ln_id]))
        if gkind == "distance_skew_lines":
            lns = [d for d in deps if isinstance(mem.get(d), Line3)]
            if len(lns) >= 2:
                return sqrt_rational(M.distance_sq_lines(mem[lns[0]], mem[lns[1]]))
        if gkind in ("segment_length", "point_distance"):
            seg_id = next((d for d in deps if isinstance(mem.get(d), Segment3)), None)
            if seg_id:
                return sqrt_rational(M.distance_sq(mem[seg_id].point_a, mem[seg_id].point_b))
            pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
            if len(pts) >= 2:
                return sqrt_rational(M.distance_sq(mem[pts[0]], mem[pts[1]]))
        if gkind in ("section_area", "polygon_area"):
            subj = next((mem[d] for d in deps if isinstance(mem.get(d), (Section, Circle3, Ellipse3, tuple))), None)
            if subj is not None:
                return area_of(subj)
        if gkind == "solid_volume":
            subj = next((mem[d] for d in deps if isinstance(mem.get(d), (Polyhedron, CurvedSolid))), None)
            if subj is not None:
                return volume_of(subj)
        if gkind == "circumscribed_sphere_radius":
            sol = next((mem[d] for d in deps if isinstance(mem.get(d), Polyhedron)), None)
            if sol is not None:
                _, rsq = circumscribed_sphere(sol.vertices)
                return sqrt_rational(rsq)
        if gkind in ("angle_line_plane", "angle_plane_plane", "angle_lines", "angle_line_line", "dihedral_angle"):
            ang_ops = [mem[d] for d in deps if isinstance(mem.get(d), (Line3, Plane3))]
            if len(ang_ops) >= 2:
                return ("quantity_cos_sq", M.cos_sq_giua(ang_ops[0], ang_ops[1]))
        return _hydrate_object_value(obj, mem)

    if prod == "vector_from_points":
        pts = [d for d in deps if isinstance(mem.get(d), Vec3)]
        if len(pts) != 2:
            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", f"Vectơ '{obj['id']}' thiếu hai điểm.")
        return mem[pts[1]] - mem[pts[0]]

    if prod in ("assign", "assign.residual_volume", "assign.volume_ratio"):
        q_deps = [d for d in deps if isinstance(mem.get(d), (Fraction, Radical))]
        if prod == "assign" and len(q_deps) == 1:
            return mem[q_deps[0]]
        if prod == "assign" and len(q_deps) == 2:
            # Handle composed total_area = lateral_area + k * base_area when linked to a curved solid
            mul = 1
            for qd in q_deps:
                for sub_d in by_id.get(qd, {}).get("depends") or ():
                    cs_obj = mem.get(sub_d)
                    if isinstance(cs_obj, CurvedSolid):
                        mul = _curved_base_disc_count(cs_obj.kind) or 1
                        break
            return radical_add(mem[q_deps[0]], times_rational(mem[q_deps[1]], Fraction(mul)))
        if prod == "assign.residual_volume" and len(q_deps) == 2:
            return radical_add(mem[q_deps[0]], radical_negate(mem[q_deps[1]]))
        if prod == "assign.volume_ratio" and len(q_deps) == 2:
            va, vb = mem[q_deps[0]], mem[q_deps[1]]
            ha = va if isinstance(va, Fraction) else va.he
            ca = 1 if isinstance(va, Fraction) else va.can
            ma = 0 if isinstance(va, Fraction) else va.mu
            hb = vb if isinstance(vb, Fraction) else vb.he
            cb = 1 if isinstance(vb, Fraction) else vb.can
            mb = 0 if isinstance(vb, Fraction) else vb.mu
            if ca == cb and ma == mb and hb != 0:
                return ha / hb
        if not deps:
            return _hydrate_object_value(obj, mem)

    if obj.get("origin") == "free":
        return _hydrate_object_value(obj, mem)

    raise StepEditRefusal(
        "UNSUPPORTED_DOWNSTREAM_RECOMPUTE",
        "dependency_rebuild",
        f"Chưa sửa được bước này: hệ thống chưa dựng lại được «{obj.get('label') or 'hình dựng'}» ở bước phía sau.",
        details={"object": obj.get("id"), "producer": prod},
    )


def _sync_scene_object_from_value(
    obj: dict[str, Any],
    val: Any,
    by_id: dict[str, dict[str, Any]],
) -> None:
    """Write exact Kernel value back into a Scene3D object dict in exact rational/radical form."""
    if isinstance(val, Vec3):
        obj["xyz"] = _exact_xyz_list(val)
    elif isinstance(val, Line3):
        obj["point"] = _exact_xyz_list(val.point)
        obj["direction"] = _exact_xyz_list(val.direction)
    elif isinstance(val, Segment3):
        pa = _exact_xyz_list(val.point_a)
        pb = _exact_xyz_list(val.point_b)
        obj["point_a"] = pa
        obj["point_b"] = pb
        obj["endpoints"] = [pa, pb]
        if isinstance(obj.get("perpendicular_witness"), dict):
            pw = obj["perpendicular_witness"]
            from_pt = Vec3.of(*(by_id[pw["from"]]["xyz"])) if pw.get("from") in by_id else val.point_b
            foot_pt = Vec3.of(*(by_id[pw["foot_id"]]["xyz"])) if pw.get("foot_id") in by_id else val.point_a
            pw["foot"] = _exact_xyz_list(foot_pt)
            pw["line_direction"] = _exact_xyz_list(from_pt - foot_pt)
    elif isinstance(val, Plane3):
        obj["point"] = _exact_xyz_list(val.point)
        obj["normal"] = _exact_xyz_list(val.normal)
    elif isinstance(val, Section):
        named_pts = [
            o
            for o in by_id.values()
            if o.get("type") == "point3" and isinstance(o.get("notation"), str) and o["notation"].strip() and o.get("xyz")
        ]
        sol_id = next((d for d in (obj.get("depends") or ()) if by_id.get(d, {}).get("type") == "solid"), None)
        sol_vids = list((by_id.get(sol_id or "") or {}).get("vertex_ids") or ())
        poly_list = list(val.polygon)
        vsrc_list = list(val.vertex_sources)
        steps_list = list(val.steps)

        def _match_pt(v: Vec3) -> dict[str, Any] | None:
            return next((po for po in named_pts if P.same_point(Vec3.of(*po["xyz"]), v)), None)

        matched_pts: list[dict[str, Any] | None] = [_match_pt(v) for v in poly_list]
        prev_syms = [str(s).strip() for s in (obj.get("ordered_vertex_symbols") or ()) if isinstance(s, str) and s.strip()]
        if (
            prev_syms
            and len(matched_pts) == len(poly_list)
            and len(poly_list) >= 3
            and all(m is not None for m in matched_pts)
            and len({m["id"] for m in matched_pts if m}) == len(poly_list)
        ):
            raw_syms = [str(m["notation"]).strip() for m in matched_pts if m is not None]
            if prev_syms[0] in raw_syms:
                start_i = raw_syms.index(prev_syms[0])
                n_v = len(poly_list)
                order_idx = [(start_i + k) % n_v for k in range(n_v)]
                rot_syms = [raw_syms[k] for k in order_idx]
                if len(prev_syms) >= 2 and rot_syms[1] != prev_syms[1] and rot_syms[-1] == prev_syms[1]:
                    order_idx = [order_idx[0], *reversed(order_idx[1:])]
                    steps_list = list(reversed(steps_list))
                poly_list = [poly_list[k] for k in order_idx]
                matched_pts = [matched_pts[k] for k in order_idx]
                if len(vsrc_list) == n_v:
                    vsrc_list = [vsrc_list[k] for k in order_idx]

        obj["polygon"] = [_exact_xyz_list(v) for v in poly_list]
        obj["closed"] = bool(val.is_closed)
        obj["steps"] = [
            {"face_index": s.face_index, "a": _exact_xyz_list(s.a), "b": _exact_xyz_list(s.b)}
            for s in steps_list
        ]
        obj["vertex_sources"] = [
            {
                "kind": vs.kind,
                "solid_vertex_index": vs.solid_vertex_index,
                "solid_edge_vertex_indices": list(vs.solid_edge_vertex_indices)
                if vs.solid_edge_vertex_indices is not None
                else None,
            }
            for vs in vsrc_list
        ]
        ordered_vids: list[str] = []
        for idx_v, (m_po, vs) in enumerate(zip(matched_pts, vsrc_list)):
            if m_po is not None:
                ordered_vids.append(str(m_po["id"]))
            elif vs.kind == "SOLID_VERTEX" and vs.solid_vertex_index is not None and vs.solid_vertex_index < len(sol_vids):
                ordered_vids.append(sol_vids[vs.solid_vertex_index])
            elif vs.kind == "SOLID_EDGE_INTERSECTION" and vs.solid_edge_vertex_indices and len(vs.solid_edge_vertex_indices) == 2 and sol_id:
                i0, i1 = sorted(vs.solid_edge_vertex_indices)
                if i0 < len(sol_vids) and i1 < len(sol_vids):
                    ordered_vids.append(f"section:{obj['id']}:point:on:{sol_id}::edge:{sol_vids[i0]}-{sol_vids[i1]}")
                    continue
                ordered_vids.append(f"section:{obj['id']}:v{idx_v}")
            else:
                ordered_vids.append(f"section:{obj['id']}:v{idx_v}")
        obj["ordered_vertex_ids"] = ordered_vids
        if len(matched_pts) == len(poly_list) and all(m is not None for m in matched_pts) and len({m["id"] for m in matched_pts if m}) == len(poly_list):
            syms = [str(m["notation"]).strip() for m in matched_pts if m is not None]
            cyc = "".join(syms)
            obj["ordered_vertex_symbols"] = syms
            obj["ordered_boundary_edges"] = [f"{syms[i]}{syms[(i + 1) % len(syms)]}" for i in range(len(syms))]
            obj["notation"] = cyc
            obj["reference"] = cyc
            obj["label"] = f"Thiết diện {cyc}"
            obj["display_label"] = f"Thiết diện {cyc}"
        else:
            obj["ordered_vertex_symbols"] = [str(m["notation"]).strip() for m in matched_pts if m is not None]
            obj["ordered_boundary_edges"] = []
            poly_desc = f"Thiết diện {len(poly_list)} đỉnh"
            obj["notation"] = None
            obj["reference"] = poly_desc
            obj["label"] = poly_desc
            obj["display_label"] = poly_desc
    elif isinstance(val, Circle3):
        obj["center"] = _exact_xyz_list(val.center)
        obj["normal"] = _exact_xyz_list(val.normal)
        obj["radius_sq"] = str(val.radius_sq)
    elif isinstance(val, Ellipse3):
        obj["center"] = _exact_xyz_list(val.center)
        obj["normal"] = _exact_xyz_list(val.normal)
        obj["major_dir"] = _exact_xyz_list(val.major_dir)
        obj["minor_dir"] = _exact_xyz_list(val.minor_dir)
        obj["semi_major_sq"] = str(val.semi_major_sq)
        obj["semi_minor_sq"] = str(val.semi_minor_sq)
    elif isinstance(val, CurvedSolid):
        obj["anchor"] = _exact_xyz_list(val.anchor)
        obj["apex_or_top"] = _exact_xyz_list(val.apex_or_top) if val.apex_or_top else None
        obj["rim_point"] = _exact_xyz_list(val.rim_point) if val.rim_point else None
        obj["radius_sq"] = str(val.radius_sq)
        obj["height_sq"] = str(val.height_sq)
    elif isinstance(val, Polyhedron):
        obj["vertices"] = [_exact_xyz_list(v) for v in val.vertices]
        obj["faces"] = [list(f) for f in val.faces]
    elif isinstance(val, tuple) and val and all(isinstance(x, Vec3) for x in val):
        obj["vertices"] = [_exact_xyz_list(v) for v in val]
    elif isinstance(val, (Fraction, Radical)):
        txt = radical_display(val)
        prev_ex = obj.get("exact")
        if isinstance(prev_ex, dict) and "dim" in prev_ex and "unit" in prev_ex:
            from app.simulation.construction.verifier import format_exact_unit_answer

            fmt = format_exact_unit_answer(val, unit=str(prev_ex.get("unit") or "a"), dim=int(prev_ex.get("dim", 0)))
            obj["value"] = str(fmt.get("text") or txt)
            obj["exact"] = fmt
        else:
            obj["value"] = txt
            obj["exact"] = radical_to_json(val)
        if isinstance(obj.get("formula"), dict):
            prefix = (obj.get("notation") or obj.get("reference") or obj.get("label") or "Giá trị")
            obj["formula"]["text"] = f"{prefix} = {obj['value']}"
    elif isinstance(val, tuple) and len(val) == 2 and val[0] == "quantity_cos_sq" and isinstance(val[1], Fraction) and not obj.get("witness_only"):
        csq = val[1]
        prev_ex = obj.get("exact") if isinstance(obj.get("exact"), dict) else {}
        if prev_ex.get("cos_sq") != str(csq):
            deg_map = {Fraction(0): "90°", Fraction(1, 4): "60°", Fraction(1, 2): "45°", Fraction(3, 4): "30°", Fraction(1): "0°"}
            txt = deg_map.get(csq, f"cos²={csq}")
            obj["value"] = txt
            obj["exact"] = {**prev_ex, "cos_sq": str(csq), "text": txt}
    elif isinstance(val, tuple) and len(val) == 2 and val[0] == "quantity_line_key" and isinstance(val[1], str) and not obj.get("witness_only"):
        lk = val[1]
        prev_ex = obj.get("exact") if isinstance(obj.get("exact"), dict) else {}
        if prev_ex.get("line_key") != lk:
            txt = f"intersection_line:{lk}"
            obj["value"] = txt
            obj["exact"] = {**prev_ex, "line_key": lk, "text": txt}


# ── Dependency DAG builder & cycle/closure analyzer ────────────────────────────
def build_construction_dependency_graph(
    scene3d: dict[str, Any],
    *,
    target_ids: list[str] | None = None,
    step_id: str | None = None,
    step_index: int | None = None,
    absorbed_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Build explicit object & step dependency DAG from a canonical Scene3D contract."""
    objs = [o for o in (scene3d.get("objects") or ()) if isinstance(o, dict) and o.get("id")]
    by_id: dict[str, dict[str, Any]] = {o["id"]: o for o in objs}

    deps_of: dict[str, list[str]] = {}
    consumers_of: dict[str, list[str]] = {oid: [] for oid in by_id}
    for o in objs:
        oid = o["id"]
        raw_deps: list[str] = []
        for dep in o.get("depends") or ():
            if dep != oid and dep not in raw_deps:
                if dep not in by_id:
                    raise StepEditRefusal(
                        "MISSING_REFERENCE",
                        "dependency_graph",
                        f"Đối tượng '{oid}' phụ thuộc vào '{dep}' không tồn tại trong cảnh 3D.",
                    )
                raw_deps.append(dep)
        for ep in o.get("endpoint_ids") or ():
            if ep != oid and ep not in raw_deps:
                if ep not in by_id:
                    raise StepEditRefusal(
                        "MISSING_REFERENCE",
                        "dependency_graph",
                        f"Đoạn thẳng '{oid}' trỏ tới đầu mút '{ep}' không tồn tại.",
                    )
                raw_deps.append(ep)
        deps_of[oid] = raw_deps
        for dep in raw_deps:
            consumers_of[dep].append(oid)

    # Cycle detection via Kahn's algorithm on object graph
    indegree = {oid: len(deps_of[oid]) for oid in by_id}
    ready = [o["id"] for o in objs if indegree[o["id"]] == 0]
    topo_objects: list[str] = []
    while ready:
        cur = ready.pop(0)
        topo_objects.append(cur)
        for nxt in consumers_of[cur]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    if len(topo_objects) != len(by_id):
        cycled = sorted(set(by_id) - set(topo_objects))
        raise StepEditRefusal(
            "CYCLE_DEPENDENCY",
            "dependency_graph",
            f"Phát hiện chu trình phụ thuộc giữa các đối tượng: {', '.join(cycled)}.",
        )

    event_step_of: dict[str, int] = {}
    for ev in scene3d.get("events") or ():
        sidx = ev.get("step_index")
        if isinstance(sidx, int):
            if ev.get("object"):
                event_step_of.setdefault(str(ev["object"]), sidx)
            for oid in ev.get("objects") or ():
                event_step_of.setdefault(str(oid), sidx)

    object_nodes = {
        o["id"]: {
            "object_id": o["id"],
            "symbol": o.get("notation") or o.get("reference") or o.get("label"),
            "object_type": o.get("type"),
            "producer_op": o.get("producer") or (o.get("source") or {}).get("instruction") or o.get("origin"),
            "inputs": list(deps_of[o["id"]]),
            "consumers": list(consumers_of[o["id"]]),
            "event_step_index": event_step_of.get(o["id"], 0),
        }
        for o in objs
    }

    target_set = set(target_ids or ())
    absorbed_set = set(absorbed_ids or ())
    step_record = {
        "step_id": step_id or (f"step:{target_ids[0]}" if target_ids else f"step_{step_index or 0}"),
        "step_index": step_index if step_index is not None else 0,
        "outputs": sorted(target_set | absorbed_set),
        "inputs": sorted(
            {
                d
                for tid in target_set
                for d in deps_of.get(tid, [])
                if d not in target_set and d not in absorbed_set
            }
        ),
    }

    return {
        "deps_of": deps_of,
        "consumers_of": consumers_of,
        "topo_order": topo_objects,
        "object_nodes": object_nodes,
        "event_step_of": event_step_of,
        "edited_step": step_record,
    }


def _transitive_closure(seeds: set[str], adj: dict[str, list[str]]) -> set[str]:
    visited: set[str] = set()
    stack = list(seeds)
    while stack:
        cur = stack.pop()
        for nxt in adj.get(cur, ()):
            if nxt not in visited:
                visited.add(nxt)
                stack.append(nxt)
    return visited


def _scene_digest(scene3d: dict[str, Any]) -> str:
    payload = json.dumps(scene3d.get("objects") or [], sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def _symbol_index_before_step(
    scene3d: dict[str, Any],
    graph: dict[str, Any],
    excluded_ids: set[str],
    *,
    allow_post_step: bool = False,
    target_step_anchor: int | None = None,
    prior_step_ids: set[str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Map canonical math symbols (`A`, `(α)`, `AB`, `(ABCD)`, `(MNP)`) to objects eligible as inputs."""
    event_step_of = graph["event_step_of"]
    by_sym: dict[str, list[dict[str, Any]]] = {}

    def _add(sym: str | None, obj: dict[str, Any]) -> None:
        if not sym:
            return
        k = _normalize_vi_math(sym).upper() if obj.get("type") == "point3" else _normalize_vi_math(sym)
        lst = by_sym.setdefault(k, [])
        if all(x.get("id") != obj.get("id") for x in lst):
            lst.append(obj)

    for o in scene3d.get("objects") or ():
        oid = o.get("id")
        if not oid or oid in excluded_ids:
            continue
        if not allow_post_step and target_step_anchor is not None:
            is_prior_by_ui = prior_step_ids is not None and oid in prior_step_ids
            if o.get("origin") not in ("free", "given") and not is_prior_by_ui and event_step_of.get(oid, 0) > target_step_anchor:
                continue
        if o.get("type") == "point3":
            if o.get("origin") == "derived" and "notation" in o and o.get("notation") is None:
                continue
            ref_tok = o.get("reference")
            ref_sym = ref_tok if (isinstance(ref_tok, str) and re.fullmatch(r"[A-Z][0-9]*[′']?", ref_tok.strip())) else None
            disp_tok = o.get("display_label")
            disp_sym = disp_tok if (isinstance(disp_tok, str) and re.fullmatch(r"[A-Z][0-9]*[′']?", disp_tok.strip())) else None
            for cand in (o.get("notation"), disp_sym, ref_sym, oid if re.fullmatch(r"[A-Z][0-9]*(?:'|_prime)?", oid) else None):
                if cand:
                    _add(cand.replace("_prime", "'"), o)
        elif o.get("type") == "plane3":
            for cand in (o.get("notation"), o.get("reference"), o.get("label")):
                if cand and isinstance(cand, str):
                    nc = _normalize_vi_math(cand).replace("_prime", "'").strip()
                    if not nc:
                        continue
                    _add(nc, o)
                    if nc.startswith("(") and nc.endswith(")"):
                        _add(nc[1:-1], o)
                    else:
                        _add(f"({nc})", o)
        elif o.get("type") == "line3":
            for cand in (o.get("notation"), o.get("reference"), o.get("label")):
                if cand and isinstance(cand, str):
                    _add(_normalize_vi_math(cand).replace("_prime", "'"), o)
            pts = [d for d in (o.get("depends") or ()) if by_id_lookup(scene3d, d, "point3")]
            if len(pts) == 2:
                _add(f"{pts[0]}{pts[1]}".replace("_prime", "'"), o)
                _add(f"{pts[1]}{pts[0]}".replace("_prime", "'"), o)
        elif o.get("type") == "solid":
            for cand in (o.get("notation"), o.get("label")):
                if cand:
                    _add(_normalize_vi_math(cand), o)
    return by_sym


def by_id_lookup(scene3d: dict[str, Any], oid: str, expected_type: str | None = None) -> dict[str, Any] | None:
    for o in scene3d.get("objects") or ():
        if o.get("id") == oid:
            if expected_type is None or o.get("type") == expected_type:
                return o
            return None
    return None


def _resolve_point_id(
    sym: str,
    available: dict[str, list[dict[str, Any]]],
    local_mem: dict[str, Any],
    all_objs_by_id: dict[str, dict[str, Any]],
    downstream_ids: set[str],
    post_step_ids: set[str],
    edit_action: str,
) -> str:
    norm = _normalize_vi_math(sym).upper()
    cands = [o for o in available.get(norm, ()) if o.get("type") == "point3"]
    if cands:
        return cands[0]["id"]
    if norm in local_mem and isinstance(local_mem[norm], Vec3):
        return norm
    # Check whether it exists downstream / in a later step to report cycle / ordering error specifically
    for o in all_objs_by_id.values():
        if o.get("type") != "point3":
            continue
        if o.get("origin") == "derived" and "notation" in o and o.get("notation") is None:
            continue
        onorm = _normalize_vi_math(o.get("notation") or o["id"]).replace("_prime", "'").upper()
        if onorm == norm:
            if o["id"] in downstream_ids or o["id"] in post_step_ids:
                raise StepEditRefusal(
                    "CYCLE_DEPENDENCY",
                    "dependency_analysis",
                    f"Không thể thực hiện {edit_action} vì tham chiếu tới điểm {_display_sym(norm)} phụ thuộc hoặc được dựng ở bước sau (tránh phụ thuộc vòng).",
                )
    raise StepEditRefusal(
        "MISSING_DEPENDENCY",
        "planner",
        f"Không thể {edit_action} vì chưa xác định được điểm {_display_sym(norm)}.",
    )


def _resolve_plane_id(
    sym: str,
    available: dict[str, list[dict[str, Any]]],
    local_objs: dict[str, dict[str, Any]],
    all_objs_by_id: dict[str, dict[str, Any]],
    downstream_ids: set[str],
    post_step_ids: set[str],
    edit_action: str,
    *,
    mem: dict[str, Any] | None = None,
    materialize_face_plane: Any = None,
) -> str:
    norm = _canon_plane_name(sym) or _normalize_vi_math(sym)
    for cand_map in (local_objs, available):
        if isinstance(cand_map, dict):
            val = cand_map.get(norm)
            if isinstance(val, dict) and val.get("type") == "plane3":
                return val["id"]
            if isinstance(val, list):
                pl = next((o for o in val if o.get("type") == "plane3"), None)
                if pl:
                    return pl["id"]
    # Also allow matching vertex-named planes e.g. `(ABCD)` / `(SBC)` against existing prior planes or prior vertex sets
    inner_norm = _normalize_vi_math(norm.strip("()")).strip()
    is_vertex_plane_label = bool(
        re.fullmatch(
            r"(?:[A-Z][0-9]*'?(?:[\s,]+[A-Z][0-9]*'?){2,}|(?:[A-Z][0-9]*'?){3,})",
            inner_norm,
        )
    )
    inner_pts = _extract_points(inner_norm) if is_vertex_plane_label else []
    if len(inner_pts) >= 3:
        for o in all_objs_by_id.values():
            if o.get("type") != "plane3" or o["id"] in downstream_ids or o["id"] in post_step_ids:
                continue
            dep_syms = {_normalize_vi_math(all_objs_by_id.get(d, {}).get("notation") or d) for d in (o.get("depends") or ())}
            # A plane with no exact value in the replay memory cannot be used; fall through to materialising it.
            if set(inner_pts) <= dep_syms and (mem is None or o["id"] in mem):
                return o["id"]
            if mem is not None and isinstance(mem.get(o["id"]), Plane3):
                pt_ids_avail = []
                for p in inner_pts:
                    po = next((cand for cand in available.get(p.upper(), ()) if cand.get("type") == "point3" and cand["id"] in mem), None)
                    if po:
                        pt_ids_avail.append(po["id"])
                if len(pt_ids_avail) == len(inner_pts) and all(P.point_on_plane(mem[pid], mem[o["id"]]) for pid in pt_ids_avail):
                    return o["id"]
        # Materialize face/base plane from prior existing vertices when e.g. (ABCD) is referenced before `day` step
        if mem is not None and materialize_face_plane is not None:
            prior_pt_ids: list[str] = []
            for p in inner_pts:
                po = next(
                    (cand for cand in available.get(p.upper(), ()) if cand.get("type") == "point3" and cand["id"] in mem),
                    None,
                )
                if po is not None:
                    prior_pt_ids.append(po["id"])
            if len(prior_pt_ids) == len(inner_pts):
                return materialize_face_plane(norm, prior_pt_ids)
    for o in all_objs_by_id.values():
        if o.get("type") == "plane3" and _canon_plane_name(o.get("notation") or o.get("label")) == norm:
            if o["id"] in downstream_ids or o["id"] in post_step_ids:
                raise StepEditRefusal(
                    "CYCLE_DEPENDENCY",
                    "dependency_analysis",
                    f"Không thể {edit_action} vì mặt phẳng {norm} phụ thuộc hoặc được dựng ở bước sau.",
                )
    raise StepEditRefusal(
        "MISSING_DEPENDENCY",
        "planner",
        f"Không thể {edit_action} vì chưa xác định được mặt phẳng {norm}.",
    )


# ── Exact Kernel role & predicate verification (§2.2, §8) ────────────────────────
def _verify_point_role_assertion(
    assertion: dict[str, Any],
    pt_id: str,
    pt_val: Vec3,
    mem: dict[str, Any],
    by_id: dict[str, dict[str, Any]],
    available_symbols: dict[str, list[dict[str, Any]]],
    all_objs: list[dict[str, Any]],
) -> None:
    """Strictly verify role-qualified point claims (`tâm O của hình vuông ABCD`, `trung điểm O của AC`,
    `giao điểm O của AC và BD`) against Exact Kernel coordinates without guessing by name."""
    kind = assertion.get("kind")
    disp = _display_sym(assertion.get("pt") or pt_id)

    if kind == "midpoint":
        a_sym, b_sym = assertion["a"], assertion["b"]
        a_obj = next((o for o in available_symbols.get(a_sym.upper(), ()) if o.get("type") == "point3" and o["id"] in mem), None)
        b_obj = next((o for o in available_symbols.get(b_sym.upper(), ()) if o.get("type") == "point3" and o["id"] in mem), None)
        if a_obj is None or b_obj is None:
            raise StepEditRefusal("MISSING_DEPENDENCY", "validation", f"Không thể kiểm chứng trung điểm {disp} của {a_sym}{b_sym} vì thiếu đầu mút.")
        if not P.same_point(pt_val, K.midpoint(mem[a_obj["id"]], mem[b_obj["id"]])):
            raise StepEditRefusal(
                "ROLE_ASSERTION_FAILED",
                "validation",
                f"Điểm {disp} không phải là trung điểm của đoạn {a_sym}{b_sym}.",
            )
        return

    if kind == "intersection":
        l1_syms = assertion["line1"]
        l2_syms = assertion["line2"]
        pts: list[Vec3] = []
        for psym in (*l1_syms, *l2_syms):
            po = next((o for o in available_symbols.get(psym.upper(), ()) if o.get("type") == "point3" and o["id"] in mem), None)
            if po is None:
                raise StepEditRefusal("MISSING_DEPENDENCY", "validation", f"Thiếu điểm '{psym}' để kiểm chứng giao điểm {disp}.")
            pts.append(mem[po["id"]])
        ln1 = Line3.through(pts[0], pts[1])
        ln2 = Line3.through(pts[2], pts[3])
        inter = K.intersect_line_line(ln1, ln2)
        if not P.same_point(pt_val, inter):
            raise StepEditRefusal(
                "ROLE_ASSERTION_FAILED",
                "validation",
                f"Điểm {disp} không trùng với giao điểm của {''.join(l1_syms)} và {''.join(l2_syms)}.",
            )
        return

    if kind == "center":
        target_poly = assertion.get("target")
        shape = assertion.get("shape")
        verts: list[Vec3] = []
        if target_poly:
            ps = _extract_points(target_poly)
            if len(ps) != 4:
                raise StepEditRefusal(
                    "ROLE_ASSERTION_FAILED",
                    "validation",
                    f"Chỉ hỗ trợ kiểm chứng tâm hình bình hành/chữ nhật/hình vuông 4 đỉnh (nhận được '{target_poly}').",
                )
            for psym in ps:
                po = next((o for o in available_symbols.get(psym.upper(), ()) if o.get("type") == "point3" and o["id"] in mem), None)
                if po is None:
                    raise StepEditRefusal("MISSING_DEPENDENCY", "validation", f"Thiếu đỉnh {psym} của '{target_poly}' để kiểm chứng tâm {disp}.")
                verts.append(mem[po["id"]])
        else:
            poly_obj = next(
                (
                    o
                    for o in all_objs
                    if o.get("type") == "polygon3"
                    and len(o.get("depends") or o.get("vertices") or ()) == 4
                    and (o.get("surface_role") == "BASE_REGION" or "day" in str(o.get("id", "")).lower())
                ),
                None,
            )
            if poly_obj is None:
                poly_obj = next(
                    (o for o in all_objs if o.get("type") == "polygon3" and len(o.get("depends") or o.get("vertices") or ()) == 4),
                    None,
                )
            if poly_obj is None:
                raise StepEditRefusal(
                    "ROLE_ASSERTION_FAILED",
                    "validation",
                    f"Không tìm thấy tứ giác đáy hợp lệ để kiểm chứng '{disp}' là tâm.",
                )
            deps4 = list(poly_obj.get("depends") or ())
            if len(deps4) == 4 and all(d in mem for d in deps4):
                verts = [mem[d] for d in deps4]
            elif poly_obj.get("vertices") and len(poly_obj["vertices"]) == 4:
                verts = [Vec3.of(*v) for v in poly_obj["vertices"]]
        if len(verts) != 4:
            raise StepEditRefusal("ROLE_ASSERTION_FAILED", "validation", f"Không xác định được 4 đỉnh để kiểm chứng tâm {disp}.")
        mid02 = K.midpoint(verts[0], verts[2])
        mid13 = K.midpoint(verts[1], verts[3])
        if not (P.same_point(mid02, mid13) and P.same_point(pt_val, mid02)):
            raise StepEditRefusal(
                "ROLE_ASSERTION_FAILED",
                "validation",
                f"Điểm {disp} không phải tâm (giao điểm hai đường chéo) của tứ giác {target_poly or 'đáy'}.",
            )
        if shape in ("hình vuông", "hình chữ nhật"):
            if _m.norm_sq(verts[2] - verts[0]) != _m.norm_sq(verts[3] - verts[1]):
                raise StepEditRefusal("ROLE_ASSERTION_FAILED", "validation", f"Tứ giác {target_poly or 'đáy'} không thỏa mãn tính chất {shape}.")
        if shape == "hình vuông":
            if _m.norm_sq(verts[1] - verts[0]) != _m.norm_sq(verts[2] - verts[1]):
                raise StepEditRefusal("ROLE_ASSERTION_FAILED", "validation", f"Tứ giác {target_poly or 'đáy'} không phải hình vuông.")
        return


def _is_redacted_measurement(obj: dict[str, Any]) -> bool:
    producer = obj.get("producer")
    measure = obj.get("measured_quantity")
    subjects = measure.get("subject_ids") if isinstance(measure, dict) else None
    return bool(
        obj.get("type") == "quantity"
        and obj.get("origin") == "derived"
        and obj.get("value") is None
        and obj.get("exact") is None
        and isinstance(producer, str)
        and producer.startswith("measure.")
        and isinstance(subjects, list)
        and subjects
        and measure.get("producer") == producer
        and all(subject in (obj.get("depends") or ()) for subject in subjects)
    )


def _replay_redacted_measurements(
    by_id: dict[str, dict[str, Any]], mem: dict[str, Any],
) -> dict[str, Fraction | Radical]:
    replayed: dict[str, Fraction | Radical] = {}
    for oid, obj in by_id.items():
        if not _is_redacted_measurement(obj):
            continue
        try:
            value = _reevaluate_object(obj, mem, by_id)
        except (GeometryError, KeyError, RadicalDomainError, StepEditRefusal):
            # The continuity validator still rejects unresolved measurements.
            continue
        if isinstance(value, (Fraction, Radical)):
            mem[oid] = replayed[oid] = value
    return replayed


def verify_rebuilt_geometry(
    scene3d: dict[str, Any],
    *,
    before_scene: dict[str, Any],
    edited_intent: ParsedStepIntent,
    created_or_updated_ids: list[str],
    expected_perpendicular_bisector_for: tuple[str, str, str, str] | None = None,
) -> dict[str, Any]:
    """Run exact Fraction/Radical/Gram-metric geometric predicate verification and continuity validation."""
    metric = _scene_metric(scene3d)
    objs = scene3d.get("objects") or []
    # 0. Strict object ID & notation uniqueness gate (BUG-4 / §7 #13)
    seen_ids: set[str] = set()
    seen_notations: dict[tuple[str, str], str] = {}
    for o in objs:
        oid = str(o.get("id") or "")
        if not oid or oid in seen_ids:
            raise StepEditRefusal(
                "DUPLICATE_OBJECT_IDENTIFIER",
                "validation",
                f"Phát hiện định danh đối tượng trùng lặp hoặc rỗng '{oid}'.",
            )
        seen_ids.add(oid)
        otype = str(o.get("type") or "")
        raw_not = o.get("notation")
        if otype in ("point3", "plane3") and isinstance(raw_not, str) and raw_not.strip():
            norm_not = _canon_plane_name(raw_not) if otype == "plane3" else _normalize_vi_math(raw_not).replace("_prime", "'").upper()
            key = (otype, norm_not or raw_not.strip())
            if key in seen_notations and seen_notations[key] != oid:
                raise StepEditRefusal(
                    "DUPLICATE_OBJECT_IDENTIFIER",
                    "validation",
                    f"Ký hiệu '{raw_not}' bị trùng giữa '{seen_notations[key]}' và '{oid}'.",
                )
            seen_notations[key] = oid

    by_id: dict[str, dict[str, Any]] = {o["id"]: o for o in objs if o.get("id")}
    mem: dict[str, Any] = {}
    for o in objs:
        if o.get("type") in ("section", "quantity"):
            continue
        val = _hydrate_object_value(o, mem)
        if val is not None:
            mem[o["id"]] = val
    for o in objs:
        if o.get("type") in ("section", "quantity"):
            val = _hydrate_object_value(o, mem)
            if val is not None:
                mem[o["id"]] = val
    with _m.using(metric):
        replayed_readouts = _replay_redacted_measurements(by_id, mem)

    # 1. Preserve root / GIVEN point coordinates immutably
    before_free = {
        o["id"]: o.get("xyz")
        for o in (before_scene.get("objects") or ())
        if o.get("type") == "point3" and o.get("origin") in ("free", "given")
    }
    for fid, old_xyz in before_free.items():
        if by_id.get(fid, {}).get("xyz") != old_xyz:
            raise StepEditRefusal(
                "GIVEN_POINT_MUTATION",
                "validation",
                f"Không được phép thay đổi tọa độ điểm gốc '{fid}'.",
            )

    checks_passed: list[str] = ["given_points_immutable"]
    with _m.using(metric):
        # 2. Verify every constructed object's exact geometric predicates
        for oid in created_or_updated_ids:
            o = by_id.get(oid)
            if o is None:
                continue
            prod = o.get("producer") or (o.get("source") or {}).get("instruction") or ""
            deps = list(o.get("depends") or ())

            if o.get("type") == "point3" and isinstance(mem.get(oid), Vec3):
                pt = mem[oid]
                if prod in ("construct_point.midpoint", "op.midpoint_segment"):
                    p_ids = [d for d in deps if isinstance(mem.get(d), Vec3)]
                    if len(p_ids) != 2 or not P.same_point(pt, K.midpoint(mem[p_ids[0]], mem[p_ids[1]])):
                        raise StepEditRefusal("MIDPOINT_VERIFICATION_FAILED", "validation", f"Kiểm chứng trung điểm '{o.get('notation') or oid}' thất bại.")
                    checks_passed.append(f"midpoint:{oid}")

                elif prod in ("construct_point.divide_segment", "op.divide_segment_ratio"):
                    rec = _recover_divide_segment_params(o, mem)
                    if rec is None:
                        raise StepEditRefusal("RATIO_VERIFICATION_FAILED", "validation", f"Thiếu tỉ lệ chia đoạn của '{oid}'.")
                    a_id, b_id, t = rec
                    if not (Fraction(0) < t < Fraction(1)) or not P.same_point(pt, K.divide_segment(mem[a_id], mem[b_id], t)):
                        raise StepEditRefusal("RATIO_VERIFICATION_FAILED", "validation", f"Điểm chia đoạn '{o.get('notation') or oid}' không đúng tỉ lệ trong đoạn.")
                    checks_passed.append(f"divide_segment:{oid}")

                elif prod in ("construct_point.project_onto", "op.project_point_to_line", "op.project_point_to_plane"):
                    src_pt = next((mem[d] for d in deps if isinstance(mem.get(d), Vec3)), None)
                    tgt = next((mem[d] for d in deps if isinstance(mem.get(d), (Plane3, Line3))), None)
                    if src_pt is None or tgt is None:
                        raise StepEditRefusal("PROJECTION_VERIFICATION_FAILED", "validation", f"Hình chiếu '{oid}' thiếu toán hạng.")
                    if isinstance(tgt, Plane3):
                        if not P.point_on_plane(pt, tgt):
                            raise StepEditRefusal("PROJECTION_VERIFICATION_FAILED", "validation", f"Hình chiếu '{oid}' không nằm trên mặt phẳng chiếu.")
                        drop = pt - src_pt
                        if not drop.is_zero() and not P.parallel_vectors(drop, _m.normal_vector(tgt.normal)):
                            raise StepEditRefusal("PROJECTION_VERIFICATION_FAILED", "validation", f"Đoạn hạ hình chiếu tại '{oid}' không vuông góc với mặt phẳng.")
                    else:
                        if not P.point_on_line(pt, tgt):
                            raise StepEditRefusal("PROJECTION_VERIFICATION_FAILED", "validation", f"Hình chiếu '{oid}' không nằm trên đường thẳng chiếu.")
                        drop = pt - src_pt
                        if not drop.is_zero() and _m.dot(drop, tgt.direction) != 0:
                            raise StepEditRefusal("PROJECTION_VERIFICATION_FAILED", "validation", f"Đoạn hạ hình chiếu tại '{oid}' không vuông góc với đường thẳng.")
                    checks_passed.append(f"projection:{oid}")

                elif prod in ("construct_point.intersect_line_plane", "op.intersect_line_plane"):
                    ln = next((mem[d] for d in deps if isinstance(mem.get(d), Line3)), None)
                    pl = next((mem[d] for d in deps if isinstance(mem.get(d), Plane3)), None)
                    if ln is None or pl is None or not P.point_on_line(pt, ln) or not P.point_on_plane(pt, pl):
                        raise StepEditRefusal("INTERSECTION_VERIFICATION_FAILED", "validation", f"Giao điểm '{o.get('notation') or oid}' không thuộc đồng thời đường thẳng và mặt phẳng.")
                    checks_passed.append(f"intersect_line_plane:{oid}")

                elif prod in ("construct_point.intersect_line_line", "construct_point.intersect_lines", "op.intersect_coplanar_lines"):
                    lns = [mem[d] for d in deps if isinstance(mem.get(d), Line3)]
                    if len(lns) != 2 or not P.point_on_line(pt, lns[0]) or not P.point_on_line(pt, lns[1]):
                        raise StepEditRefusal("INTERSECTION_VERIFICATION_FAILED", "validation", f"Giao điểm '{o.get('notation') or oid}' không thuộc hai đường thẳng.")
                    checks_passed.append(f"intersect_line_line:{oid}")

            elif o.get("type") == "plane3" and isinstance(mem.get(oid), Plane3):
                pl = mem[oid]
                if _m.conorm_sq(pl.normal) <= 0:
                    raise StepEditRefusal("DEGENERATE_PLANE", "validation", "Mặt phẳng bị suy biến (pháp tuyến bằng không).")
                if prod == "plane_perpendicular_to_line":
                    pt_v = next((mem[d] for d in deps if isinstance(mem.get(d), Vec3)), None)
                    ln_v = next((mem[d] for d in deps if isinstance(mem.get(d), Line3)), None)
                    if pt_v is None or ln_v is None:
                        raise StepEditRefusal("PLANE_VERIFICATION_FAILED", "validation", "Mặt phẳng thiếu điểm đi qua hoặc đường vuông góc.")
                    if not P.point_on_plane(pt_v, pl) or not P.line_perpendicular_plane(ln_v, pl):
                        raise StepEditRefusal("PERPENDICULAR_VERIFICATION_FAILED", "validation", "Mặt phẳng không thỏa mãn đi qua điểm hoặc không vuông góc với đường thẳng đã nêu.")
                    checks_passed.append(f"plane_perpendicular_to_line:{oid}")
                elif prod == "construct_plane":
                    pt_vs = [mem[d] for d in deps if isinstance(mem.get(d), Vec3)]
                    if len(pt_vs) < 3 or any(not P.point_on_plane(pv, pl) for pv in pt_vs):
                        raise StepEditRefusal("COPLANAR_VERIFICATION_FAILED", "validation", "Các điểm định nghĩa mặt phẳng không đồng phẳng.")
                    checks_passed.append(f"construct_plane:{oid}")
                elif prod == "plane_parallel_to_plane":
                    pt_v = next((mem[d] for d in deps if isinstance(mem.get(d), Vec3)), None)
                    ref_pl = next((mem[d] for d in deps if isinstance(mem.get(d), Plane3)), None)
                    if pt_v is None or ref_pl is None:
                        raise StepEditRefusal("PLANE_VERIFICATION_FAILED", "validation", "Mặt phẳng song song thiếu điểm đi qua hoặc mặt phẳng tham chiếu.")
                    if not P.point_on_plane(pt_v, pl) or not pl.normal.cross(ref_pl.normal).is_zero():
                        raise StepEditRefusal("PARALLEL_VERIFICATION_FAILED", "validation", "Mặt phẳng không thỏa mãn đi qua điểm hoặc không song song với mặt phẳng đã nêu.")
                    checks_passed.append(f"plane_parallel_to_plane:{oid}")
                raw_pl_not = str(o.get("notation") or "").strip()
                if raw_pl_not.startswith("(") and raw_pl_not.endswith(")"):
                    pl_pt_syms = _extract_points(raw_pl_not[1:-1])
                    if len(pl_pt_syms) >= 3:
                        for p_sym in pl_pt_syms:
                            p_norm = _normalize_vi_math(p_sym).upper()
                            matched_pt_obj = next(
                                (
                                    po
                                    for po in objs
                                    if po.get("type") == "point3"
                                    and po.get("id") in mem
                                    and isinstance(mem[po["id"]], Vec3)
                                    and not (po.get("origin") == "derived" and "notation" in po and po.get("notation") is None)
                                    and _normalize_vi_math(str(po.get("notation") or po["id"])).replace("_prime", "'").upper() == p_norm
                                ),
                                None,
                            )
                            if matched_pt_obj is not None and not P.point_on_plane(mem[matched_pt_obj["id"]], pl):
                                raise StepEditRefusal(
                                    "PLANE_VERTEX_INCIDENCE_MISMATCH",
                                    "validation",
                                    f"Mặt phẳng {raw_pl_not} không đi qua đỉnh {_display_sym(p_sym)} nêu trong tên mặt phẳng.",
                                )

            elif o.get("type") == "line3" and isinstance(mem.get(oid), Line3):
                ln = mem[oid]
                if _m.norm_sq(ln.direction) <= 0:
                    raise StepEditRefusal("DEGENERATE_LINE", "validation", "Đường thẳng có vectơ chỉ phương bằng không.")
                if prod == "intersect_plane_plane":
                    pls = [mem[d] for d in deps if isinstance(mem.get(d), Plane3)]
                    if len(pls) != 2 or not (P.line_in_plane(ln, pls[0]) and P.line_in_plane(ln, pls[1])):
                        raise StepEditRefusal("INTERSECTION_VERIFICATION_FAILED", "validation", f"Giao tuyến '{oid}' không nằm đồng thời trên cả hai mặt phẳng.")
                    checks_passed.append(f"intersect_plane_plane:{oid}")
                elif prod == "line_perpendicular_to_plane":
                    pt_v = next((mem[d] for d in deps if isinstance(mem.get(d), Vec3)), None)
                    ref_pl = next((mem[d] for d in deps if isinstance(mem.get(d), Plane3)), None)
                    if pt_v is None or ref_pl is None:
                        raise StepEditRefusal("LINE_VERIFICATION_FAILED", "validation", "Đường thẳng vuông góc thiếu điểm đi qua hoặc mặt phẳng tham chiếu.")
                    if not P.point_on_line(pt_v, ln) or not P.line_perpendicular_plane(ln, ref_pl):
                        raise StepEditRefusal("PERPENDICULAR_VERIFICATION_FAILED", "validation", "Đường thẳng không đi qua điểm hoặc không vuông góc với mặt phẳng đã nêu.")
                    checks_passed.append(f"line_perpendicular_to_plane:{oid}")

            elif o.get("type") == "section" and isinstance(mem.get(oid), Section):
                sec = mem[oid]
                pl = next((mem[d] for d in deps if isinstance(mem.get(d), Plane3)), None)
                if not sec.is_closed or len(sec.polygon) < 3 or (pl is not None and any(not P.point_on_plane(v, pl) for v in sec.polygon)):
                    raise StepEditRefusal("SECTION_VERIFICATION_FAILED", "validation", "Thiết diện mới không tạo thành đa giác khép kín hợp lệ trên mặt phẳng cắt.")
                checks_passed.append(f"section:{oid}")

            elif o.get("type") == "curved_solid" and isinstance(mem.get(oid), CurvedSolid):
                cs = mem[oid]
                if cs.radius_sq <= 0:
                    raise StepEditRefusal("DEGENERATE_CURVED_SOLID", "validation", "Bán kính khối cong không dương.")
                checks_passed.append(f"curved_solid:{oid}")

        # 2b. Verify every circumscribed sphere invariant still holds across ALL Polyhedron vertices
        before_by_id = {o["id"]: o for o in (before_scene.get("objects") or ()) if o.get("id")}
        before_mem: dict[str, Any] = {}
        for bo in before_scene.get("objects") or ():
            if bo.get("id") and bo.get("type") != "section":
                bval = _hydrate_object_value(bo, before_mem)
                if bval is not None:
                    before_mem[bo["id"]] = bval
        _replay_redacted_measurements(before_by_id, before_mem)
        for bo in before_scene.get("objects") or ():
            boid = bo.get("id")
            if not boid or bo.get("type") != "curved_solid" or not _is_axisless_curved_kind(bo.get("curved_kind")):
                continue
            orig_ball = before_mem.get(boid)
            rebuilt_ball = mem.get(boid)
            if not isinstance(orig_ball, CurvedSolid) or not isinstance(rebuilt_ball, CurvedSolid):
                continue
            # Identify circumscribed polyhedra in the original verified scene
            circumscribed_solids: list[str] = []
            for so in before_scene.get("objects") or ():
                sid = so.get("id")
                sval = before_mem.get(sid)
                if sid and isinstance(sval, Polyhedron) and sval.vertices:
                    if all(_m.norm_sq(v - orig_ball.anchor) == orig_ball.radius_sq for v in sval.vertices):
                        circumscribed_solids.append(sid)
            if not circumscribed_solids and ("ngoai_tiep" in boid.lower() or "ngoại tiếp" in str(bo.get("label") or "").lower()):
                circumscribed_solids = [
                    so["id"]
                    for so in objs
                    if so.get("id") and isinstance(mem.get(so["id"]), Polyhedron) and mem[so["id"]].vertices
                ]
            for sid in circumscribed_solids:
                rsol = mem.get(sid)
                if isinstance(rsol, Polyhedron):
                    for v in rsol.vertices:
                        if _m.norm_sq(v - rebuilt_ball.anchor) != rebuilt_ball.radius_sq:
                            raise StepEditRefusal(
                                "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN",
                                "validation",
                                "Phép dựng mới làm tâm ở bước sau không còn cách đều mọi đỉnh của khối đa diện, nên mặt cầu ngoại tiếp không còn hợp lệ.",
                            )
                    checks_passed.append(f"circumscribed_sphere_equidistant:{boid}")
            # The ball is rebuilt from the solid, so it stays right even when the construction no longer reaches its centre.
            # Whatever located the centre before the edit (a point on it, a line or plane through it) must still do so.
            for did in bo.get("depends") or ():
                if (
                    did in mem
                    and _passes_through(before_mem.get(did), orig_ball.anchor)
                    and not _passes_through(mem[did], rebuilt_ball.anchor)
                ):
                    raise StepEditRefusal(
                        "DOWNSTREAM_CIRCUMSCRIBED_SPHERE_BROKEN",
                        "validation",
                        "Phép dựng mới không còn xác định đúng tâm mặt cầu ở bước sau, nên mặt cầu đó không còn hợp lệ.",
                    )

        # 3. Special mandatory bisector check when Step 8 defines perpendicular bisector via midpoint + perp plane
        if expected_perpendicular_bisector_for is not None:
            mid_id, a_id, b_id, pl_id = expected_perpendicular_bisector_for
            pa, pb, pm, pl = mem[a_id], mem[b_id], mem[mid_id], mem[pl_id]
            ab_line = Line3.through(pa, pb)
            if not (
                P.same_point(pm, K.midpoint(pa, pb))
                and P.point_on_plane(pm, pl)
                and P.line_perpendicular_plane(ab_line, pl)
                and _m.norm_sq(pa - pm) == _m.norm_sq(pb - pm)
            ):
                raise StepEditRefusal(
                    "BISECTOR_VERIFICATION_FAILED",
                    "validation",
                    f"Mặt phẳng không phải mặt phẳng trung trực của đoạn {a_id}{b_id}.",
                )
            checks_passed.append(f"perpendicular_bisector:{pl_id}")

        # 3a. The named corners of a section stay on it (the section of a round solid is not recomputed from them)
        for o in objs:
            if o.get("type") != "section" or not o.get("polygon"):
                continue
            corners = [Vec3.of(*v) for v in o["polygon"]]
            for vid in o.get("vertex_ids") or ():
                if vid in created_or_updated_ids and isinstance(mem.get(vid), Vec3) and mem[vid] not in corners:
                    raise StepEditRefusal(
                        "GEOMETRIC_STEP_CONTRADICTION",
                        "validation",
                        f"Điểm {_display_sym(by_id[vid].get('notation') or vid)} là đỉnh của thiết diện nên không thể dựng ở vị trí khác.",
                    )

        # 3b. Enforce fixed solid altitude witness invariants & downstream orthogonality proof certificates
        before_by_id_chk = {bo["id"]: bo for bo in (before_scene.get("objects") or ()) if bo.get("id")}
        for bo in before_scene.get("objects") or ():
            boid = bo.get("id")
            if not boid:
                continue
            pw = bo.get("perpendicular_witness")
            if isinstance(pw, dict) and pw.get("rule") in ("formation_construct_height", "prism_lateral_altitude"):
                cur_seg = mem.get(boid)
                if not isinstance(cur_seg, Segment3) or P.same_point(cur_seg.point_a, cur_seg.point_b):
                    raise StepEditRefusal(
                        "DOWNSTREAM_PERPENDICULAR_INVARIANT_BROKEN",
                        "validation",
                        f"Đoạn '{bo.get('label') or boid}' là chiều cao cố định của khối, không được làm mất tính vuông góc với mặt đáy.",
                    )
                pl_target: Plane3 | None = None
                on_id = pw.get("on")
                if isinstance(on_id, str) and isinstance(mem.get(on_id), Plane3):
                    pl_target = mem[on_id]
                else:
                    pvids = list(pw.get("plane_vertex_ids") or ())
                    p_vecs = [mem[vid] for vid in pvids if isinstance(mem.get(vid), Vec3)]
                    if len(p_vecs) >= 3 and not P.collinear(p_vecs[0], p_vecs[1], p_vecs[2]):
                        pl_target = Plane3.through(p_vecs[0], p_vecs[1], p_vecs[2])
                if pl_target is not None:
                    seg_ln = Line3.through(cur_seg.point_a, cur_seg.point_b)
                    hits_plane = P.point_on_plane(cur_seg.point_a, pl_target) or P.point_on_plane(cur_seg.point_b, pl_target)
                    if not (P.line_perpendicular_plane(seg_ln, pl_target) and hits_plane):
                        raise StepEditRefusal(
                            "DOWNSTREAM_PERPENDICULAR_INVARIANT_BROKEN",
                            "validation",
                            f"Phép dựng mới làm đoạn '{bo.get('label') or boid}' không còn vuông góc với mặt đáy.",
                        )
                    checks_passed.append(f"fixed_altitude:{boid}")

            if bo.get("type") == "quantity" and bo.get("producer") == "measure.angle_cos_sq":
                b_q = before_mem.get(boid)
                a_q = mem.get(boid)
                if b_q == Fraction(0) and a_q != Fraction(0):
                    # Check whether any transitive dependency of this right-angle witness is an orthogonal construction
                    has_orth_ancestor = False
                    q_stack = list(bo.get("depends") or ())
                    q_seen: set[str] = set()
                    while q_stack:
                        cur_qid = q_stack.pop()
                        if cur_qid in q_seen:
                            continue
                        q_seen.add(cur_qid)
                        anc = before_by_id_chk.get(cur_qid) or by_id.get(cur_qid)
                        if not anc:
                            continue
                        anc_prod = anc.get("producer") or (anc.get("source") or {}).get("instruction") or ""
                        if (
                            anc_prod in ("construct_point.project_onto", "plane_perpendicular_to_line", "line_perpendicular_to_plane")
                            or anc.get("perpendicular_witness")
                            or (anc.get("source") or {}).get("segment_role") in ("altitude", "common_perpendicular")
                        ):
                            has_orth_ancestor = True
                            break
                        q_stack.extend(anc.get("depends") or ())
                    if has_orth_ancestor:
                        raise StepEditRefusal(
                            "DOWNSTREAM_ORTHOGONALITY_BROKEN",
                            "validation",
                            f"Phép dựng mới làm mất quan hệ vuông góc bắt buộc ({bo.get('label') or boid} khác 0).",
                        )
                    checks_passed.append(f"orth_witness:{boid}")

    # 4. Continuity validation across all 7 invariants
    numeric_scene = scene3d
    if replayed_readouts:
        numeric_objects = [
            {**obj, "value": radical_display(replayed_readouts[obj["id"]]),
             "exact": radical_to_json(replayed_readouts[obj["id"]])}
            if obj["id"] in replayed_readouts else obj
            for obj in objs
        ]
        numeric_scene = {**scene3d, "objects": numeric_objects}
    issues = validate_construction_continuity(numeric_scene)
    if issues:
        raise StepEditRefusal(
            issues[0].get("code", "CONTINUITY_VALIDATION_FAILED"),
            "validation",
            "Chưa sửa được bước này: hình dựng ở các bước phía sau sẽ không còn khớp với hình mới.",
            details={"continuity_issues": issues},
        )
    checks_passed.append("continuity_invariants_7_of_7")

    return {
        "valid": True,
        "passed": True,
        "checks_passed": checks_passed,
        "exact_arithmetic": True,
        "edited_operations": [c.op for c in edited_intent.clauses],
        "continuity": {"passed": True, "issues": []},
    }


def _passes_through(value: Any, point: Vec3) -> bool:
    if isinstance(value, Vec3):
        return P.same_point(value, point)
    if isinstance(value, Line3):
        return P.point_on_line(point, value)
    return isinstance(value, Plane3) and P.point_on_plane(point, value)


def _exact_values_equivalent(v1: Any, v2: Any) -> bool:
    """Compare two hydrated Exact Kernel objects mathematically (ignoring parameterization/sign)."""
    if type(v1) is not type(v2):
        return False
    if isinstance(v1, Vec3):
        return P.same_point(v1, v2)
    if isinstance(v1, Line3):
        return v1.direction.cross(v2.direction).is_zero() and P.point_on_line(v1.point, v2)
    if isinstance(v1, Segment3):
        return {v1.point_a, v1.point_b} == {v2.point_a, v2.point_b}
    if isinstance(v1, Plane3):
        return v1.normal.cross(v2.normal).is_zero() and P.point_on_plane(v1.point, v2)
    if isinstance(v1, CurvedSolid):
        return (
            v1.kind == v2.kind
            and P.same_point(v1.anchor, v2.anchor)
            and v1.apex_or_top == v2.apex_or_top
            and v1.radius_sq == v2.radius_sq
            and v1.height_sq == v2.height_sq
        )
    if isinstance(v1, Section):
        if bool(v1.is_closed) != bool(v2.is_closed) or len(v1.polygon) != len(v2.polygon):
            return False
        n = len(v1.polygon)
        if n == 0:
            return True

        def _cyc_eq(seq_a: tuple[Vec3, ...], seq_b: tuple[Vec3, ...]) -> bool:
            return any(
                all(P.same_point(seq_a[i], seq_b[(i + shift) % n]) for i in range(n))
                for shift in range(n)
            )

        return _cyc_eq(v1.polygon, v2.polygon) or _cyc_eq(v1.polygon, tuple(reversed(v2.polygon)))
    if isinstance(v1, Polyhedron):
        return v1.vertices == v2.vertices and v1.faces == v2.faces
    return v1 == v2


def _compute_geometric_equivalence(
    before_scene: dict[str, Any],
    after_scene: dict[str, Any],
    *,
    primary_ids: list[str],
    metric: _m.Metric | None,
) -> dict[str, Any]:
    """Verify mathematically via Exact Kernel whether primary & downstream objects changed geometry."""
    with _m.using(metric):
        b_mem: dict[str, Any] = {}
        for o in before_scene.get("objects") or ():
            if o.get("id") and o.get("type") not in ("section", "quantity"):
                v = _hydrate_object_value(o, b_mem)
                if v is not None:
                    b_mem[o["id"]] = v
        for o in before_scene.get("objects") or ():
            if o.get("id") and o.get("type") in ("section", "quantity"):
                v = _hydrate_object_value(o, b_mem)
                if v is not None:
                    b_mem[o["id"]] = v

        a_mem: dict[str, Any] = {}
        for o in after_scene.get("objects") or ():
            if o.get("id") and o.get("type") not in ("section", "quantity"):
                v = _hydrate_object_value(o, a_mem)
                if v is not None:
                    a_mem[o["id"]] = v
        for o in after_scene.get("objects") or ():
            if o.get("id") and o.get("type") in ("section", "quantity"):
                v = _hydrate_object_value(o, a_mem)
                if v is not None:
                    a_mem[o["id"]] = v

        changed_primary_ids = [
            pid for pid in primary_ids
            if not (pid in b_mem and pid in a_mem and _exact_values_equivalent(b_mem[pid], a_mem[pid]))
        ]
        primary_equiv = not changed_primary_ids
        shared_ids = set(b_mem.keys()) & set(a_mem.keys()) - set(primary_ids)
        mutated_downstream_ids = sorted(
            oid for oid in shared_ids if not _exact_values_equivalent(b_mem[oid], a_mem[oid])
        )
        downstream_invariant = len(mutated_downstream_ids) == 0
        # Quantities/sections/balls present before must also be present after with identical exact value
        b_q = {
            o["id"]
            for o in (before_scene.get("objects") or ())
            if o.get("id")
            and o.get("type") in ("quantity", "section", "curved_solid", "solid")
            and not (o.get("type") == "quantity" and o.get("value") is None and o.get("exact") is None)
        }
        if not (b_q <= set(a_mem.keys())):
            downstream_invariant = False
        geometrically_equivalent = bool(primary_equiv and downstream_invariant)
        # Another helper that later steps really use, that nothing measured refers to, and that moves nothing else is a
        # different way to build the same thing. Whether the problem itself defines it is for the caller to rule out.
        after_objs = [o for o in (after_scene.get("objects") or ()) if o.get("id")]
        derived = {o["id"] for o in after_objs if o.get("origin") == "derived"}
        measured = {d for o in after_objs if o.get("type") == "quantity" for d in (o.get("depends") or ())}
        used = {d for o in after_objs if o.get("type") != "quantity" for d in (o.get("depends") or ())}
        is_helper_swap = downstream_invariant and set(changed_primary_ids) <= (derived & used) - measured
        return {
            "geometrically_equivalent": geometrically_equivalent,
            "primary_equivalent": bool(primary_equiv),
            "downstream_invariant": bool(downstream_invariant),
            "mutated_downstream_ids": mutated_downstream_ids,
            "alternative_auxiliary_ids": changed_primary_ids if is_helper_swap else [],
            "change_classification": "EQUIVALENT_GEOMETRY" if geometrically_equivalent else "GEOMETRY_MUTATED",
        }


def _names_in(part: Any) -> set[str]:
    """Every string a mark holds, which includes the ids it was built from."""
    if isinstance(part, str):
        return {part}
    parts = part.values() if isinstance(part, dict) else part if isinstance(part, (list, tuple)) else ()
    return set().union(*map(_names_in, parts))


def _reprove_right_angle(sign: dict[str, Any], owner_id: str, from_id: str | None, mem: dict[str, Any]) -> bool:
    """Move a right-angle sign to where its foot now is; False when the new geometry no longer proves it."""
    on, owner = mem.get(sign.get("on") or sign.get("plane") or sign.get("target") or ""), mem.get(owner_id)
    if isinstance(on, tuple):  # polygon: any three corners that are not in line fix its plane
        on = next((Plane3.through(*c) for c in itertools.combinations(on, 3) if not P.collinear(*c)), None)
    elif isinstance(on, Segment3):
        on = Line3.through(on.point_a, on.point_b)
    if sign.get("foot_id"):
        foot = mem.get(sign["foot_id"])
    else:  # a projected point is itself the foot of its sign
        foot = owner if isinstance(owner, Vec3) else Vec3.of(*sign["foot"])
    # An axis has no second named point: its own direction is the arm.
    axis, far = owner if from_id == f"{owner_id}::direction" else None, mem.get(from_id or "")
    arm = axis.direction if axis else far - foot if far and foot else None
    if foot is None or arm is None or arm.is_zero():
        return False
    if isinstance(on, Plane3):
        proved = P.point_on_plane(foot, on) and P.line_perpendicular_plane(Line3(foot, arm), on)
        along = next(d for e in ((1, 0, 0), (0, 1, 0)) if not (d := on.normal.cross(Vec3.of(*e))).is_zero())
    elif isinstance(on, Line3):
        proved = P.point_on_line(foot, on) and P.perpendicular_vectors(arm, on.direction)
        along = on.direction
    else:
        return False
    if not proved:
        return False

    def lies_in(d: Vec3) -> bool:
        return not d.is_zero() and (on.normal.dot(d) == 0 if isinstance(on, Plane3) else d.cross(on.direction).is_zero())

    sign["foot"] = _exact_xyz_list(foot)
    if marker := sign.get("marker"):
        tip = mem.get(marker.get("u_to") or "")
        if isinstance(tip, Vec3) and lies_in(tip - foot):
            marker["u"] = _exact_xyz_list(tip - foot)
        else:
            marker.pop("u_to", None)
            if not lies_in(Vec3.of(*marker["u"])):
                marker["u"] = _exact_xyz_list(along)
        marker["v"] = _exact_xyz_list(arm)
    if not all(lies_in(Vec3.of(*d)) for d in sign.get("plane_directions") or ()):
        sign["plane_directions"] = [_exact_xyz_list(along), _exact_xyz_list(on.normal.cross(along))]
    if "line_direction" in sign:
        sign["line_direction"] = _exact_xyz_list(arm)
    if "from_point" in sign:
        sign["from_point"] = _exact_xyz_list(foot + arm)
    return True


def _remeasure_marks(objs: dict[str, dict[str, Any]], mem: dict[str, Any], changed_ids: set[str]) -> None:
    """Marks and the certified relation of a measured quantity, rewritten by the code that first derives them."""
    kinds = {oid: o["type"] for oid, o in objs.items()}
    drawn = {frozenset(o.get("endpoint_ids") or ()) for o in objs.values() if o["type"] == "segment3"}
    measured: dict[str, Any] = {}
    for oid, obj in objs.items():
        quantity = str(obj.get("producer") or "").removeprefix("measure.")
        facts = obj.get("measured_quantity") or {}  # scenes saved before this field existed only name what they measure
        subjects = facts.get("subject_ids") or (obj.get("annotation") or {}).get("subject_ids") or obj.get("depends") or ()
        if facts:
            facts.update({k: obj.get(k) for k in ("value", "exact") if k in facts})  # a student scene has neither
            named = [objs.get(s) or {} for s in subjects]
            facts["subject_labels"] = [str(o.get("reference") or o.get("label") or s) for s, o in zip(subjects, named)]
        if quantity not in ("distance", "angle_cos_sq", "volume") or not subjects:
            continue
        drawings = ("angle_construction", "altitude_construction")
        if not ({oid, *subjects} | _names_in([obj.get(k) for k in ("annotation", *drawings)])) & changed_ids:
            continue
        for k in drawings:
            obj.pop(k, None)
        of, wrt = [*subjects, None][:2]
        mem = {**mem, oid: _reevaluate_object(obj, mem, objs)}
        measured[oid] = SimpleNamespace(expr=SimpleNamespace(kind="measure", quantity=quantity, of=of, wrt=wrt))
        if facts:
            facts["certified_relation"] = phan_loai_quan_he_do(quantity, mem[oid], mem.get(of), mem.get(wrt))
        if quantity == "volume":  # its label names the solid and holds no position
            continue
        old = obj.pop("annotation", None) or {}
        new = quantity_annotations._gan_mot(oid, measured[oid], None, kinds, mem, "", True)
        if isinstance(new, dict) and new["kind"] == "distance" and new["anchor"] == "witness":
            new = quantity_annotations._bam_doan_da_dung(new, kinds, mem, drawn)
        if isinstance(new, dict):
            role = "result" if "target" in (obj.get("display_group") or ()) else "intermediate"
            obj["annotation"] = {**new, "category": "result" if role == "result" else "measurement", "role": role,
                                 **{k: old[k] for k in ("category", "role", "same_as") if k in old}}
    quantity_annotations.gan_dung_goc(measured, list(objs.values()), mem)
    quantity_annotations.gan_duong_cao(measured, list(objs.values()), mem)


def _surviving_steps(before: list[dict[str, Any]], after: list[dict[str, Any]]) -> dict[int, int]:
    """Old step index -> new one, for every step whose event is still there after the edit."""
    def named(events: list[dict[str, Any]]) -> dict[Any, int]:
        seen: Counter[Any] = Counter()
        out: dict[Any, int] = {}
        for step, ev in enumerate(events):
            key = (ev.get("action"), ev.get("object") or tuple(ev.get("objects") or ()))
            out[key, seen[key]] = step
            seen[key] += 1
        return out

    now = named(after)
    return {step: now[key] for key, step in named(before).items() if key in now}


def _refresh_carried_marks(
    scene3d: dict[str, Any], mem: dict[str, Any], changed_ids: set[str], before_scene: dict[str, Any],
) -> None:
    """What a scene states beside its objects was derived before the edit: equal-length ticks, right-angle signs, marks of
    measured quantities, and the steps at which things show or hide. Move all of it to the edited scene and drop what the
    new geometry no longer proves, as the presentation adapter does when it first draws them."""
    objs = {o["id"]: o for o in scene3d["objects"]}
    mem = {oid: val for oid, val in mem.items() if oid in objs}  # helpers the edit retired are gone
    kept = _surviving_steps(before_scene.get("events") or [], scene3d["events"])

    def starts(step: int) -> int:
        return next((kept[s] for s in sorted(kept) if s >= step), len(scene3d["events"]))

    def ends(step: int) -> int:  # steps the edit put before the next one still belong to what was shown until then
        return max([starts(step + 1) - 1, *(new for old, new in kept.items() if old <= step)])

    was = {o["id"]: o.get("producer") for o in before_scene.get("objects") or ()}
    drawn_at = {oid: step for step, ev in reversed([*enumerate(scene3d["events"])]) for oid in (ev.get("object"), *(ev.get("objects") or ()))}
    for obj in objs.values():
        sign, life = obj.get("perpendicular_witness"), obj.get("visibility_lifecycle")
        if obj["id"] not in was:  # drawn by this edit
            if isinstance(sign, dict):
                sign["min_step"] = drawn_at[obj["id"]]
            continue
        if isinstance((origin := obj.get("point_provenance") or {}).get("first_valid_step_index"), int):
            origin["first_valid_step_index"] = starts(origin["first_valid_step_index"])
        if isinstance(sign, dict) and isinstance(sign.get("min_step"), int):
            sign["min_step"] = starts(sign["min_step"])
        if not isinstance(life, dict) or life.get("first_step", -1) < 0:
            continue
        life["first_step"] = starts(life["first_step"])
        if isinstance(life.get("hide_after_step"), int) and life["hide_after_step"] >= 0:
            life["hide_after_step"] = ends(life["hide_after_step"])
        if life.get("active_windows"):
            life["active_windows"] = [[starts(a), ends(b)] for a, b in life["active_windows"]]
        life.update({k: sorted(kept[s] for s in life[k] if s in kept) for k in ("active_steps", "reappear_steps") if life.get(k)})

    # a point the edit makes a midpoint is marked as well
    made_midpoints = [o for oid, o in objs.items() if o.get("notation") and oid in drawn_at
                      and o.get("producer") == "construct_point.midpoint" != was.get(oid)]
    if scene3d.get("equal_segment_marks") or made_midpoints:
        marks: list[tuple[Any, dict[str, Any]]] = []
        for mark in scene3d.get("equal_segment_marks") or ():
            mid_id, tips = mark["midpoint_id"], [mark["endpoint_a_id"], mark["endpoint_b_id"]]
            sources = [d for d in objs.get(mid_id, {}).get("depends") or () if isinstance(mem.get(d), Vec3)]
            if mid_id in changed_ids and len(sources) == 2 and set(sources) != set(tips):
                tips = sources
            mid, a, b = (mem.get(i) for i in (mid_id, *tips))
            if not all(isinstance(p, Vec3) for p in (mid, a, b)) or a == b or mid + mid != a + b:
                continue
            half = _m.norm_sq(mid - a)
            same = half == _m.norm_sq(Vec3.of(*mark["midpoint"]) - Vec3.of(*mark["point_a"]))
            marks.append((half, {
                **mark,
                "endpoint_a_id": tips[0],
                "endpoint_b_id": tips[1],
                "point_a": _exact_xyz_list(a),
                "midpoint": _exact_xyz_list(mid),
                "point_b": _exact_xyz_list(b),
                "tick_count": mark["tick_count"] if same else None,
                "step_index": starts(mark["step_index"]),
            }))
        marked = {mark["midpoint_id"] for _, mark in marks}
        for obj in (o for o in made_midpoints if o["id"] not in marked):
            a, b = (mem[i] for i in obj["depends"])
            marks.append((_m.norm_sq(mem[obj["id"]] - a), {
                "midpoint_id": obj["id"],
                "endpoint_a_id": obj["depends"][0],
                "endpoint_b_id": obj["depends"][1],
                "point_a": _exact_xyz_list(a),
                "midpoint": _exact_xyz_list(mem[obj["id"]]),
                "point_b": _exact_xyz_list(b),
                "tick_count": None,
                "step_index": drawn_at[obj["id"]],
            }))
        tick_of = {half: mark["tick_count"] for half, mark in marks if mark["tick_count"]}
        for half, mark in marks:  # a length that changed takes the count of an equal one, or one that is free
            if not mark["tick_count"]:
                used = {m["tick_count"] for _, m in marks}
                free = next((n for n in (1, 2, 3) if n not in used), None)
                mark["tick_count"] = tick_of.setdefault(half, free)
        # A fourth length has no count of its own: no ticks, rather than those of another length.
        scene3d["equal_segment_marks"] = [mark for _, mark in marks if mark["tick_count"]]

    if scene3d.get("base_right_angles"):  # the square between two rays follows its points while the angle stays right
        squares = []
        for sq in scene3d["base_right_angles"]:
            corner = [sq["vertex_id"], sq["arm1_id"], sq["arm2_id"]]
            if changed_ids & set(corner):
                at, a, b = (mem.get(i) for i in corner)
                if not all(isinstance(p, Vec3) for p in (at, a, b)) or at in (a, b) or _m.dot(a - at, b - at) != 0:
                    continue
                sq = {**sq, "at": _exact_xyz_list(at), "u": _exact_xyz_list(a - at), "v": _exact_xyz_list(b - at)}
            squares.append({**sq, "step_index": starts(sq["step_index"])})
        scene3d["base_right_angles"] = squares

    for oid, obj in objs.items():
        sign = obj.get("perpendicular_witness")
        if not isinstance(sign, dict) or not ({oid} | _names_in(sign)) & changed_ids:
            continue
        second = sign.get("second")
        if not _reprove_right_angle(sign, oid, sign.get("from"), mem) or (
            second and not _reprove_right_angle(second, oid, second.get("from") or sign.get("foot_id"), mem)
        ):
            del obj["perpendicular_witness"]
    _remeasure_marks(objs, mem, changed_ids)
    for ev in scene3d["events"]:  # the step of a quantity repeats what the quantity states
        facts = (objs.get(ev.get("object") or "") or {}).get("measured_quantity")
        if not facts or ev.get("measured_quantity") in (None, facts):
            continue
        ev["measured_quantity"] = copy.deepcopy(facts)
        ev["explanation"] = ev.get("learner_text") or ev.get("explanation")
        if exact := facts.get("exact"):
            ev["details"] = {**(ev.get("details") or {}), "value": exact["value"] if exact["kind"] == "rational" else exact}


def _semantic_equivalence_check(
    parsed_new: ParsedStepIntent,
    previous_instruction: str,
    target_objs: list[dict[str, Any]],
    absorbed_objs: list[dict[str, Any]],
    scene3d: dict[str, Any],
) -> tuple[bool, dict[str, Any] | None]:
    """Detect whether the new instruction is mathematically identical to existing scene objects using Exact Kernel predicates (no text-only shortcut)."""
    if len(parsed_new.clauses) == 1 and len(target_objs) == 1:
        c = parsed_new.clauses[0]
        tgt = target_objs[0]
        t_prod = tgt.get("producer") or (tgt.get("source") or {}).get("instruction") or ""
        t_not = _canon_plane_name(tgt.get("notation")) if tgt.get("type") == "plane3" else tgt.get("notation")
        objs_by_id = {o["id"]: o for o in (scene3d.get("objects") or ()) if o.get("id")}
        mem_pre: dict[str, Any] = {}
        for o in scene3d.get("objects") or ():
            if o.get("id") and o.get("type") not in ("section", "quantity"):
                hv = _hydrate_object_value(o, mem_pre)
                if hv is not None:
                    mem_pre[o["id"]] = hv

        if c.op == "midpoint" and tgt.get("type") == "point3" and t_prod == "construct_point.midpoint":
            if len(c.point_inputs) == 2 and (c.output_symbol or t_not) == t_not:
                pa_o = next((o for o in objs_by_id.values() if o.get("type") == "point3" and _normalize_vi_math(o.get("notation") or o["id"]).upper() == _normalize_vi_math(c.point_inputs[0]).upper()), None)
                pb_o = next((o for o in objs_by_id.values() if o.get("type") == "point3" and _normalize_vi_math(o.get("notation") or o["id"]).upper() == _normalize_vi_math(c.point_inputs[1]).upper()), None)
                if pa_o and pb_o and pa_o["id"] in mem_pre and pb_o["id"] in mem_pre and tgt["id"] in mem_pre:
                    if P.same_point(mem_pre[tgt["id"]], K.midpoint(mem_pre[pa_o["id"]], mem_pre[pb_o["id"]])):
                        return True, {
                            "mode": "existing_midpoint_match",
                            "geometrically_equivalent": True,
                            "primary_equivalent": True,
                            "downstream_invariant": True,
                            "change_classification": "EQUIVALENT_GEOMETRY",
                        }
        if c.op == "perpendicular_bisector_plane" and tgt.get("type") == "plane3" and t_prod == "plane_perpendicular_to_line" and (c.output_symbol in (None, t_not)):
            # Only NO-OP if there is NO named inline point H that needs to be anonymized
            mid_dep = next((o for o in absorbed_objs if (o.get("producer") or "") == "construct_point.midpoint" and o.get("notation") is None), None)
            pa_o = next((o for o in objs_by_id.values() if o.get("type") == "point3" and _normalize_vi_math(o.get("notation") or o["id"]).upper() == _normalize_vi_math(c.point_inputs[0]).upper()), None)
            pb_o = next((o for o in objs_by_id.values() if o.get("type") == "point3" and _normalize_vi_math(o.get("notation") or o["id"]).upper() == _normalize_vi_math(c.point_inputs[1]).upper()), None)
            if mid_dep and pa_o and pb_o and pa_o["id"] in mem_pre and pb_o["id"] in mem_pre and tgt["id"] in mem_pre:
                mid_val = K.midpoint(mem_pre[pa_o["id"]], mem_pre[pb_o["id"]])
                ab_ln = Line3.through(mem_pre[pa_o["id"]], mem_pre[pb_o["id"]])
                pl_tgt = mem_pre[tgt["id"]]
                if P.point_on_plane(mid_val, pl_tgt) and P.line_perpendicular_plane(ab_ln, pl_tgt):
                    return True, {
                        "mode": "existing_bisector_match",
                        "geometrically_equivalent": True,
                        "primary_equivalent": True,
                        "downstream_invariant": True,
                        "change_classification": "EQUIVALENT_GEOMETRY",
                    }
        if c.op == "plane_perpendicular_to_line" and tgt.get("type") == "plane3" and t_prod == "plane_perpendicular_to_line" and (c.output_symbol in (None, t_not)) and not c.params.get("point_role_assertion"):
            tgt_deps = list(tgt.get("depends") or ())
            pt_dep = next((objs_by_id[d] for d in tgt_deps if objs_by_id.get(d, {}).get("type") == "point3"), None)
            ln_dep = next((objs_by_id[d] for d in tgt_deps if objs_by_id.get(d, {}).get("type") == "line3"), None)
            if pt_dep and ln_dep and c.point_inputs:
                pt_sym = _normalize_vi_math(c.point_inputs[0]).upper()
                cand_pt = next(
                    (
                        o
                        for o in objs_by_id.values()
                        if o.get("type") == "point3"
                        and _normalize_vi_math(o.get("notation") or o.get("reference") or o["id"]).replace("_prime", "'").upper() == pt_sym
                    ),
                    None,
                )
                if cand_pt and cand_pt.get("id") == pt_dep.get("id") and cand_pt.get("xyz") and pt_dep.get("xyz"):
                    v_cand = Vec3.of(*cand_pt["xyz"])
                    v_tgt = Vec3.of(*pt_dep["xyz"])
                    if P.same_point(v_cand, v_tgt) and tgt["id"] in mem_pre:
                        ln_dir = Vec3.of(*ln_dep["direction"])
                        cand_dir = None
                        if len(c.point_inputs) >= 3:
                            p_a = next((o for o in objs_by_id.values() if o.get("type") == "point3" and _normalize_vi_math(o.get("notation") or o["id"]).upper() == _normalize_vi_math(c.point_inputs[1]).upper()), None)
                            p_b = next((o for o in objs_by_id.values() if o.get("type") == "point3" and _normalize_vi_math(o.get("notation") or o["id"]).upper() == _normalize_vi_math(c.point_inputs[2]).upper()), None)
                            if p_a and p_b and p_a.get("xyz") and p_b.get("xyz"):
                                d_vec = Vec3.of(*p_b["xyz"]) - Vec3.of(*p_a["xyz"])
                                if not d_vec.is_zero():
                                    cand_dir = d_vec
                        elif c.line_inputs:
                            ln_sym = _normalize_vi_math(c.line_inputs[0])
                            ln_o = next((o for o in objs_by_id.values() if o.get("type") == "line3" and _normalize_vi_math(o.get("notation") or o["id"]) == ln_sym), None)
                            if ln_o and ln_o.get("direction"):
                                cand_dir = Vec3.of(*ln_o["direction"])
                        if cand_dir is not None and P.parallel_vectors(ln_dir, cand_dir):
                            return True, {
                                "mode": "existing_perp_plane_match",
                                "geometrically_equivalent": True,
                                "primary_equivalent": True,
                                "downstream_invariant": True,
                                "change_classification": "EQUIVALENT_GEOMETRY",
                            }
    return False, None


def _apply_notation_renames(text: str, renames: dict[str, str]) -> str:
    """Propagate renamed mathematical notations (e.g., `(α)` -> `(P)`) cleanly across downstream step labels."""
    out = text
    for old_sym, new_sym in renames.items():
        if not old_sym or old_sym == new_sym:
            continue
        if old_sym.startswith("(") and old_sym.endswith(")"):
            out = out.replace(old_sym, new_sym)
        else:
            out = re.sub(
                rf"(?<![A-Za-z0-9_]){re.escape(old_sym)}(?![A-Za-z0-9_])",
                new_sym,
                out,
            )
    return out


# ── Main Entry Point: Execute Step Edit Atomically ─────────────────────────────
def execute_step_edit(
    *,
    scene3d: dict[str, Any],
    step_id: str,
    step_index: int,
    previous_instruction: str,
    edited_instruction: str,
    target_ids: list[str] | None = None,
    absorbed_ids: list[str] | None = None,
    step_overrides: dict[str, str] | None = None,
    prior_step_ids: list[str] | None = None,
    force_full_rebuild: bool = False,
    scene_hooks: SceneProjectionHooks | None = None,
) -> dict[str, Any]:
    """Parse, plan, topologically rebuild, and verify an edited construction step atomically."""
    if scene_hooks is None:
        raise RuntimeError(
            "scene_hooks is required; invoke app.ai.step_edit_route.execute_step_edit."
        )
    t_start = time.perf_counter()
    timings: dict[str, float] = {}
    before_snapshot = copy.deepcopy(scene3d)
    before_digest = _scene_digest(before_snapshot)
    existing_overrides = dict(step_overrides or {})

    # ── Stage 0: Explicit step deletion guard against downstream dependencies ──
    if is_step_deletion_request(edited_instruction):
        del_graph = build_construction_dependency_graph(
            before_snapshot,
            target_ids=target_ids,
            step_id=step_id,
            step_index=step_index,
            absorbed_ids=absorbed_ids,
        )
        del_objs = {o["id"]: o for o in (before_snapshot.get("objects") or ()) if isinstance(o, dict) and o.get("id")}
        del_tids: list[str] = []
        for raw_t in (target_ids or ()):
            t_str = str(raw_t).strip()
            cand_t = t_str[:-7] if t_str.endswith("__label") else t_str
            cand_obj = del_objs.get(cand_t)
            if cand_obj is not None and cand_obj.get("type") != "quantity" and cand_t not in del_tids:
                del_tids.append(cand_t)
        if not del_tids:
            f_steps_del = (before_snapshot.get("formation") or {}).get("steps") or []
            if 0 <= step_index < len(f_steps_del):
                for oid in (f_steps_del[step_index].get("created_ids") or f_steps_del[step_index].get("focus_ids") or ()):
                    oid_s = str(oid).strip()
                    cand_o = oid_s[:-7] if oid_s.endswith("__label") else oid_s
                    if cand_o in del_objs and del_objs[cand_o].get("type") != "quantity" and cand_o not in del_tids:
                        del_tids.append(cand_o)
        del_scope_list: list[str] = list(del_tids)
        for raw_a in (absorbed_ids or ()):
            a_str = str(raw_a).strip()
            cand_a = a_str[:-7] if a_str.endswith("__label") else a_str
            if cand_a and cand_a not in del_scope_list:
                del_scope_list.append(cand_a)
        del_scope = set(del_scope_list)
        blocked_dependents: list[str] = []
        obj_nodes = del_graph.get("object_nodes") or {}
        for tid in del_scope_list:
            for consumer_id in (obj_nodes.get(tid) or {}).get("consumers") or ():
                if consumer_id not in del_scope and consumer_id not in blocked_dependents:
                    blocked_dependents.append(str(consumer_id))
        if blocked_dependents:
            named = list(dict.fromkeys(
                _display_sym(str(del_objs[d]["notation"])) for d in blocked_dependents if (del_objs.get(d) or {}).get("notation")
            ))
            raise StepEditRefusal(
                "MISSING_DEPENDENCY",
                "dependency_analysis",
                f"Không thể xóa bước này vì các bước sau còn dùng đến{': ' + ', '.join(named) if named else ''}.",
                details={"target_ids": del_tids, "blocked_dependents": blocked_dependents},
            )
        raise StepEditRefusal(
            "STEP_DELETION_NOT_SUPPORTED",
            "planner",
            "Không thể xóa trực tiếp bước dựng; hãy chỉnh sửa lại phép dựng hợp lệ.",
            details={"target_ids": del_tids},
        )

    # ── Stage 1: Parse Edited Vietnamese Step & Typed Facts Transformation ─────
    t0 = time.perf_counter()
    parsed_new = parse_vietnamese_construction_step(edited_instruction)
    t_after_parse = time.perf_counter()
    timings["parser_ms"] = round((t_after_parse - t0) * 1000.0, 3)

    t_tf = time.perf_counter()
    _ = parsed_new.to_dict()
    timings["typed_facts_ms"] = round((time.perf_counter() - t_tf) * 1000.0, 3)

    # ── Stage 2: Build Dependency Graph & Locate Edited Target Scope ───────────
    t_plan = time.perf_counter()
    t_dep_inv = time.perf_counter()
    graph = build_construction_dependency_graph(
        before_snapshot,
        target_ids=target_ids,
        step_id=step_id,
        step_index=step_index,
        absorbed_ids=absorbed_ids,
    )
    all_objs: list[dict[str, Any]] = copy.deepcopy(before_snapshot.get("objects") or [])
    by_id: dict[str, dict[str, Any]] = {o["id"]: o for o in all_objs if o.get("id")}
    incoming_tids = [str(t).strip() for t in (target_ids or ()) if str(t).strip()]
    resolved_target_ids: list[str] = []
    for raw_tid in incoming_tids:
        cand_tid = raw_tid[:-7] if raw_tid.endswith("__label") else raw_tid
        cand_obj = by_id.get(cand_tid)
        if cand_obj is not None and cand_obj.get("type") != "quantity" and cand_tid not in resolved_target_ids:
            resolved_target_ids.append(cand_tid)
    if not resolved_target_ids and incoming_tids:
        for raw_tid in incoming_tids:
            base_tid = raw_tid.split("__", 1)[0]
            base_obj = by_id.get(base_tid)
            if base_obj is not None:
                if base_obj.get("type") == "quantity":
                    raise StepEditRefusal(
                        "READOUT_STEP_NOT_EDITABLE",
                        "planner",
                        "Bước đo đại lượng/kết quả được tính tự động từ hình đã dựng; hãy chỉnh sửa các bước dựng hình học phía trước.",
                    )
                if base_obj.get("type") in ("curved_solid", "circle3", "ellipse3") and not _is_axisless_curved_kind(base_obj.get("curved_kind")):
                    raise StepEditRefusal(
                        "UNSUPPORTED_CURVED_OR_FREEFORM_STEP",
                        "planner",
                        "Bước dựng khối/đường cong tròn xoay hiện chưa hỗ trợ chỉnh sửa trực tiếp.",
                    )
        raise StepEditRefusal(
            "STEP_TARGET_NOT_FOUND",
            "dependency_analysis",
            f"Không tìm thấy đối tượng hình học tương ứng với bước cần sửa ({', '.join(incoming_tids)}).",
        )
    if not resolved_target_ids:
        # Fallback only when caller omitted target_ids entirely: locate by step_index formation created_ids
        f_steps = (before_snapshot.get("formation") or {}).get("steps") or []
        if 0 <= step_index < len(f_steps):
            resolved_target_ids = [
                oid
                for oid in (f_steps[step_index].get("created_ids") or f_steps[step_index].get("focus_ids") or ())
                if oid in by_id and by_id[oid].get("type") != "quantity"
            ]
    if not resolved_target_ids:
        raise StepEditRefusal(
            "STEP_TARGET_NOT_FOUND",
            "dependency_analysis",
            f"Không xác định được đối tượng hình học tương ứng với bước {step_index + 1}.",
        )

    if str(step_id or "") in ("step_0", "pstep_0") or all(by_id[tid].get("origin") == "given" for tid in resolved_target_ids):
        raise StepEditRefusal(
            "INITIAL_STEP_NOT_EDITABLE",
            "planner",
            "Bước khởi tạo hình ban đầu từ giả thiết không thể chỉnh sửa trực tiếp; hãy chỉnh sửa từ các bước dựng tiếp theo.",
        )

    # The clause that rebuilds the step's own object is the last one ("dựng E; dựng (P)" ends in the plane), unless the
    # teacher adds something after it: then the earlier clause still carries the step's own name.
    main_idx = len(parsed_new.clauses) - 1
    own_names = {
        _normalize_vi_math(by_id[t]["notation"]).strip("()") for t in resolved_target_ids if by_id[t].get("notation")
    }
    named_here = [_normalize_vi_math(c.output_symbol or "").strip("()") in own_names for c in parsed_new.clauses]
    if any(named_here) and not named_here[-1] and _clause_builds_a_point(parsed_new.clauses[-1], or_segment=True):
        main_idx = max(i for i, named in enumerate(named_here) if named)

    # Disambiguate multi-object B7b steps (e.g., ['H_E', 'seg_E_H'] or ['seg_I_H', 'ln_I_H']) by matching expected clause output type.
    if len(resolved_target_ids) > 1 and parsed_new.clauses:
        last_cl = parsed_new.clauses[main_idx]
        desired_type: str | None = {
            "midpoint": "point3",
            "divide_segment": "point3",
            "centroid": "point3",
            "orthogonal_projection_line": "point3",
            "intersect_line_plane": "point3",
            "intersect_three_planes": "point3",
            "intersect_line_line": "point3",
            "construct_line": "line3",
            "intersection_line": "line3",
            "construct_segment": "segment3",
            "perpendicular_bisector_plane": "plane3",
            "plane_perpendicular_to_line": "plane3",
            "plane_parallel_to_plane": "plane3",
            "plane_through_three_points": "plane3",
            "construct_solid": "solid",
            "ball_center_rim": "curved_solid",
        }.get(last_cl.op)
        if last_cl.op == "orthogonal_projection_plane":
            desired_type = "segment3" if last_cl.params.get("segment_role") == "altitude" else "point3"
        elif last_cl.op == "circumscribed_sphere":
            desired_type = "point3" if any(by_id[t].get("type") == "point3" for t in resolved_target_ids) else "curved_solid"
        elif last_cl.op in ("construct_section", "construct_polygon"):
            desired_type = "section" if any(by_id[t].get("type") == "section" for t in resolved_target_ids) else "polygon3"
        if desired_type is not None:
            typed_matches = [t for t in resolved_target_ids if by_id[t].get("type") == desired_type]
            if typed_matches and (last_cl.op != "construct_segment" or len(last_cl.params.get("segments") or [1]) != len(resolved_target_ids)):
                resolved_target_ids = [typed_matches[0]]

    primary_id = resolved_target_ids[0]
    primary_obj = by_id[primary_id]
    # Identify helper objects exclusively owned by this UI step (absorbed or inline_step_parent == primary_id)
    target_set = set(resolved_target_ids)
    exclusive_helpers: list[str] = []
    for hid in (absorbed_ids or ()):
        if hid in by_id and hid not in target_set:
            if set(graph["consumers_of"].get(hid, ())) <= target_set:
                exclusive_helpers.append(hid)
    # Scan exclusive inline helpers & anonymous derived points in fixed-point closure
    changed_helpers = True
    while changed_helpers:
        changed_helpers = False
        owned_scope = target_set | set(exclusive_helpers)
        for owner_id in list(owned_scope):
            owner_obj = by_id.get(owner_id)
            if owner_obj is None:
                continue
            for dep in list(owner_obj.get("depends") or ()):
                if dep not in by_id or dep in target_set or dep in exclusive_helpers:
                    continue
                dep_obj = by_id[dep]
                dep_src = dep_obj.get("source") or {}
                is_inline_child = dep_src.get("inline_step_parent") == primary_id
                is_anon_derived_pt = (
                    dep_obj.get("type") == "point3"
                    and dep_obj.get("origin") == "derived"
                    and not dep_obj.get("notation")
                )
                if (is_inline_child or is_anon_derived_pt) and set(graph["consumers_of"].get(dep, ())) <= owned_scope:
                    exclusive_helpers.append(dep)
                    changed_helpers = True

    target_objs = [by_id[tid] for tid in resolved_target_ids]
    absorbed_objs = [by_id[hid] for hid in exclusive_helpers if hid in by_id]
    downstream_ids = _transitive_closure(target_set, graph["consumers_of"]) - target_set - set(exclusive_helpers)

    event_step_of = graph["event_step_of"]
    primary_ev_step = max((event_step_of.get(oid, 0) for oid in (target_set | set(exclusive_helpers))), default=0)
    prior_set = (set(prior_step_ids) - target_set - set(exclusive_helpers) - downstream_ids) if prior_step_ids else set()
    post_step_ids = {
        oid
        for oid, o in by_id.items()
        if o.get("origin") not in ("free", "given")
        and oid not in target_set
        and oid not in exclusive_helpers
        and oid not in downstream_ids
        and oid not in prior_set
        and event_step_of.get(oid, 0) > primary_ev_step
    }
    timings["dependency_invalidation_ms"] = round((time.perf_counter() - t_dep_inv) * 1000.0, 3)

    # Verify Registry availability for every parsed clause
    t_reg = time.perf_counter()
    for reg_op in parsed_new.registry_operations:
        if reg_op not in REGISTRY and reg_op not in {
            "plane_perpendicular_to_line",
            "plane_parallel_to_plane",
            "construct_plane",
            "construct_segment",
            "construct_line",
            "construct_polygon",
            "construct_solid",
        }:
            raise StepEditRefusal(
                "UNSUPPORTED_REGISTRY_OPERATION",
                "registry",
                f"Thao tác '{reg_op}' chưa được hỗ trợ trong thư viện Registry.",
            )
    timings["registry_ms"] = round((time.perf_counter() - t_reg) * 1000.0, 3)

    # Check if this is purely a wording-only mathematically equivalent edit (exact Kernel verified)
    is_equiv, equiv_info = _semantic_equivalence_check(
        parsed_new,
        previous_instruction,
        target_objs,
        absorbed_objs,
        before_snapshot,
    )
    if is_equiv and not force_full_rebuild:
        t_val = time.perf_counter()
        equiv_scene = copy.deepcopy(before_snapshot)
        for ev in equiv_scene.get("events") or ():
            if ev.get("object") == primary_id and parsed_new.normalized_text:
                ev["learner_text"] = parsed_new.normalized_text
                break
        if not (equiv_scene.get("formation") or {}).get("steps"):
            equiv_scene["formation"] = scene_hooks.build_formation(
                equiv_scene.get("objects") or [],
                equiv_scene.get("events") or [],
                equiv_scene.get("free_objects") or [],
            )
        else:
            for st in equiv_scene["formation"]["steps"]:
                if primary_id in (st.get("focus_ids") or ()) and parsed_new.normalized_text:
                    st["learner_text"] = parsed_new.normalized_text
                    break
        enrich_construction_continuity(equiv_scene)
        val_res = verify_rebuilt_geometry(
            equiv_scene,
            before_scene=before_snapshot,
            edited_intent=parsed_new,
            created_or_updated_ids=resolved_target_ids,
        )
        timings["validation_ms"] = round((time.perf_counter() - t_val) * 1000.0, 3)
        timings["planner_ms"] = round((time.perf_counter() - t_plan) * 1000.0, 3)
        timings["kernel_ms"] = 0.0
        timings["dependency_rebuild_ms"] = 0.0
        timings["scene3d_build_ms"] = 0.0
        timings["total_ms"] = round((time.perf_counter() - t_start) * 1000.0, 3)
        next_overrides = dict(existing_overrides)
        next_overrides[primary_id] = parsed_new.normalized_text
        equiv_digest = _scene_digest(equiv_scene)
        return {
            "status": "committed",
            "mode": "NO_OP_EQUIVALENT",
            "equivalence_info": equiv_info,
            "scene3d": equiv_scene,
            "step_overrides": next_overrides,
            "normalized_intent": parsed_new.to_dict(),
            "registry_operations": list(parsed_new.registry_operations),
            "dependency_summary": {
                "edited_target_ids": resolved_target_ids,
                "created_ids": [],
                "reused_ids": resolved_target_ids,
                "retired_ids": [],
                "recomputed_ids": [],
                "skipped_unaffected_ids": [o["id"] for o in all_objs if o["id"] not in resolved_target_ids],
                "cycle_detected": False,
            },
            "validation_result": val_res,
            "before_after_diff": {"changed": False, "changed_objects": {}},
            "before_scene_digest": before_digest,
            "after_scene_digest": equiv_digest,
            "stage_timings_ms": timings,
            "primary_target_id": primary_id,
        }

    # ── Stage 3: Execute Edited Clauses & Topological Downstream Closure ────────
    metric = _scene_metric(before_snapshot)
    available_symbols = _symbol_index_before_step(
        before_snapshot,
        graph,
        excluded_ids=target_set | set(exclusive_helpers) | downstream_ids,
        allow_post_step=False,
        target_step_anchor=primary_ev_step,
        prior_step_ids=prior_set if prior_set else None,
    )

    # Seed memory with UNAFFECTED objects (or only free/prior objects in full rebuild)
    unaffected_ids = [
        oid
        for oid in graph["topo_order"]
        if oid not in target_set and oid not in exclusive_helpers and oid not in downstream_ids
    ]
    mem: dict[str, Any] = {}
    for oid in unaffected_ids:
        val = _hydrate_object_value(by_id[oid], mem)
        if val is not None:
            mem[oid] = val

    timings["planner_ms"] = round((time.perf_counter() - t_plan) * 1000.0, 3)
    t_kernel = time.perf_counter()

    # Local scope for newly created/reused items within this edit
    local_objects_by_symbol: dict[str, dict[str, Any]] = {}
    newly_created_objs: list[dict[str, Any]] = []
    reused_ids: list[str] = []
    retired_helper_ids: list[str] = list(exclusive_helpers)
    kept_helpers: list[str] = []
    updated_ids: list[str] = []
    created_inline_point_for_bisector: tuple[str, str, str] | None = None  # (pt_id, a_id, b_id)

    def _next_helper_id(prefix: str) -> str:
        cand = prefix
        i = 2
        while cand in by_id:
            cand = f"{prefix}_{i}"
            i += 1
        return cand

    with _m.using(metric):
        try:
            def _add_segment(a_id: str, b_id: str) -> dict[str, Any] | None:
                """Draw the segment between two points unless the scene has it."""
                if any(o.get("type") == "segment3" and set(o.get("endpoint_ids") or o.get("depends") or ()) == {a_id, b_id} for o in by_id.values()):
                    return None
                disp = "".join(_display_sym(by_id[i].get("notation") or i) for i in (a_id, b_id))
                seg_id = _next_helper_id(f"seg_{a_id}_{b_id}")
                by_id[seg_id] = {
                    "id": seg_id, "type": "segment3", "label": disp, "notation": disp, "reference": disp,
                    "role": "Đoạn thẳng", "origin": "derived", "producer": "construct_segment", "depends": [a_id, b_id],
                    "endpoint_ids": [a_id, b_id], "render": "line", "display_role": "visual_owner", "display_group": ["construction"],
                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                    "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                    "source": {"instruction": "construct_segment", "inline_step_parent": primary_id},
                }
                mem[seg_id] = Segment3.between(mem[a_id], mem[b_id])
                _sync_scene_object_from_value(by_id[seg_id], mem[seg_id], by_id)
                newly_created_objs.append(by_id[seg_id])
                return by_id[seg_id]

            def _draw_added_perpendicular(src_id: str, foot_id: str, on_id: str) -> None:
                """A perpendicular the teacher adds is drawn with its right-angle sign, like those of the plan."""
                if P.same_point(mem[src_id], mem[foot_id]) or (seg := _add_segment(src_id, foot_id)) is None:
                    return
                kind = "plane" if isinstance(mem[on_id], Plane3) else "line"
                sign = {
                    "certificate": f"exact-gram-line-{kind}-orthogonality/1", "relation": f"line_perpendicular_{kind}",
                    "status": "PROVEN", "rule": "verified_step_edit", "can_present_as_proven": True,
                    "from": src_id, "foot_id": foot_id, "on": on_id, "marker": {"u": ["0", "0", "0"], "v": ["0", "0", "0"]},
                }
                if _reprove_right_angle(sign, seg["id"], src_id, mem):
                    seg["perpendicular_witness"] = sign

            for c_idx, clause in enumerate(parsed_new.clauses):
                is_main_clause = c_idx == main_idx

                def _assert_point_target() -> None:
                    if is_main_clause and primary_obj.get("type") != "point3":
                        raise StepEditRefusal(
                            "STEP_TYPE_MISMATCH",
                            "planner",
                            f"Bước đang sửa dựng đối tượng loại '{primary_obj.get('type')}', không thể thay trực tiếp bằng phép dựng điểm '{clause.op}'.",
                        )

                def _assert_unique_plane_or_line_notation(obj_type: str, cand_not: str | None) -> None:
                    if not cand_not:
                        return
                    canon = _canon_plane_name(cand_not) if obj_type == "plane3" else _normalize_vi_math(cand_not).upper()
                    retired_now = set(retired_helper_ids)
                    for other_o in by_id.values():
                        oid_o = other_o.get("id")
                        if not oid_o or oid_o == primary_id or oid_o in retired_now or other_o.get("type") != obj_type:
                            continue
                        raw_o = other_o.get("notation")
                        if not isinstance(raw_o, str) or not raw_o.strip():
                            continue
                        canon_o = _canon_plane_name(raw_o) if obj_type == "plane3" else _normalize_vi_math(raw_o).upper()
                        if canon == canon_o:
                            raise StepEditRefusal(
                                "DUPLICATE_OBJECT_IDENTIFIER",
                                "planner",
                                f"Ký hiệu '{cand_not}' đã được gán cho đối tượng '{oid_o}'.",
                            )

                def _materialize_face_plane(plane_sym: str, prior_pt_ids: list[str]) -> str:
                    if len(prior_pt_ids) < 3:
                        raise StepEditRefusal("MISSING_DEPENDENCY", "planner", f"Không đủ 3 điểm để xác định mặt phẳng {plane_sym}.")
                    chosen: tuple[Vec3, Vec3, Vec3] | None = None
                    p0 = mem[prior_pt_ids[0]]
                    for i in range(1, len(prior_pt_ids)):
                        for j in range(i + 1, len(prior_pt_ids)):
                            if not P.collinear(p0, mem[prior_pt_ids[i]], mem[prior_pt_ids[j]]):
                                chosen = (p0, mem[prior_pt_ids[i]], mem[prior_pt_ids[j]])
                                break
                        if chosen is not None:
                            break
                    if chosen is None:
                        raise GeometryError("COLLINEAR_POINTS", f"Các điểm {''.join(prior_pt_ids)} thẳng hàng, không xác định được mặt phẳng {plane_sym}.")
                    pl_val = Plane3.through(*chosen)
                    for pid_extra in prior_pt_ids:
                        if not P.point_on_plane(mem[pid_extra], pl_val):
                            raise GeometryError("NON_COPLANAR_POINTS", f"Điểm '{pid_extra}' không đồng phẳng trong {plane_sym}.")
                    pl_id = _next_helper_id(f"plane_{''.join(prior_pt_ids[:3])}")
                    pl_obj = {
                        "id": pl_id,
                        "type": "plane3",
                        "label": f"Mặt phẳng {plane_sym}",
                        "notation": None,
                        "reference": plane_sym,
                        "role": "Mặt phẳng dựng phụ",
                        "origin": "derived",
                        "producer": "construct_plane",
                        "depends": list(prior_pt_ids[:3]),
                        "render": "non_visual",
                        "display_role": "non_visual",
                        "display_group": ["construction"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                        "point": _exact_xyz_list(pl_val.point),
                        "normal": _exact_xyz_list(pl_val.normal),
                        "source": {"instruction": "construct_plane", "inline_step_parent": primary_id},
                    }
                    mem[pl_id] = pl_val
                    by_id[pl_id] = pl_obj
                    newly_created_objs.append(pl_obj)
                    local_objects_by_symbol[plane_sym] = pl_obj
                    return pl_id

                def _resolve_pl(sym: str, act: str) -> str:
                    return _resolve_plane_id(
                        sym,
                        available_symbols,
                        local_objects_by_symbol,
                        by_id,
                        downstream_ids,
                        post_step_ids,
                        act,
                        mem=mem,
                        materialize_face_plane=_materialize_face_plane,
                    )

                def _obj_display_ref(oid: str) -> str:
                    obj = by_id.get(oid) or {}
                    raw_not = obj.get("notation")
                    if isinstance(raw_not, str) and raw_not.strip():
                        return _display_sym(raw_not.strip())
                    raw_ref = obj.get("reference") or obj.get("label")
                    if isinstance(raw_ref, str) and raw_ref.strip():
                        return f"«{_display_sym(raw_ref.strip())}»"
                    return _display_sym(oid)

                # Lookup symbol in local_objects first (allows earlier clause in compound step to feed later clause!)
                def _find_pt(sym: str, act: str) -> str:
                    norm = _normalize_vi_math(sym).upper()
                    if norm in local_objects_by_symbol and local_objects_by_symbol[norm].get("type") == "point3":
                        return local_objects_by_symbol[norm]["id"]
                    return _resolve_point_id(sym, available_symbols, {}, by_id, downstream_ids, post_step_ids, act)

                def _reuse_or_assign_point(pt_sym: str, coords: Vec3, producer: str, deps: list[str], label_text: str, extra_source: dict[str, Any] | None = None) -> dict[str, Any]:
                    norm = _normalize_vi_math(pt_sym).upper()
                    if norm in local_objects_by_symbol and local_objects_by_symbol[norm].get("type") == "point3":
                        raise StepEditRefusal(
                            "DUPLICATE_OBJECT_IDENTIFIER",
                            "planner",
                            f"Ký hiệu điểm '{_display_sym(pt_sym)}' bị định nghĩa trùng lặp trong cùng bước dựng.",
                        )
                    existing_cands = [o for o in available_symbols.get(norm, ()) if o.get("type") == "point3"]
                    if existing_cands:
                        ex = existing_cands[0]
                        ex_val = mem.get(ex["id"])
                        if isinstance(ex_val, Vec3) and P.same_point(ex_val, coords):
                            if ex["id"] not in reused_ids:
                                reused_ids.append(ex["id"])
                            local_objects_by_symbol[norm] = ex
                            return ex
                        raise StepEditRefusal(
                            "SYMBOL_CONFLICT",
                            "kernel",
                            f"Điểm {_display_sym(norm)} đã tồn tại ở bước trước nhưng ở vị trí khác với phép dựng mới.",
                        )
                    # Determine ID: reuse `primary_id` if this is the final/only clause targeting a point step!
                    use_primary = is_main_clause and primary_obj.get("type") == "point3"
                    # Guard against duplicate point notation across all surviving objects (incl. when renaming primary point3)
                    retired_now = set(retired_helper_ids)
                    for other_o in by_id.values():
                        oid_o = other_o.get("id")
                        if not oid_o or oid_o in retired_now or other_o.get("type") != "point3":
                            continue
                        if use_primary and oid_o == primary_id:
                            continue
                        other_not = other_o.get("notation")
                        if isinstance(other_not, str) and other_not.strip():
                            other_norm = _normalize_vi_math(other_not).replace("_prime", "'").upper()
                            if other_norm == norm:
                                raise StepEditRefusal(
                                    "DUPLICATE_OBJECT_IDENTIFIER",
                                    "planner",
                                    f"Ký hiệu điểm '{_display_sym(pt_sym)}' đã thuộc về điểm khác ('{oid_o}') trong hình.",
                                )
                    oid = primary_id if use_primary else _normalize_vi_math(pt_sym).replace("'", "_prime")
                    if not use_primary and oid in by_id and oid not in set(exclusive_helpers):
                        # If existing point belongs downstream or post-step, forbid silent overwrite!
                        if oid in downstream_ids or oid in post_step_ids:
                            raise StepEditRefusal(
                                "SYMBOL_CONFLICT",
                                "dependency_analysis",
                                f"Tên điểm {_display_sym(norm)} đã được dùng ở bước sau.",
                            )
                        oid = _next_helper_id(oid)
                    obj = primary_obj if use_primary else {
                        "id": oid,
                        "render": "point_marker",
                        "display_role": "visual_owner",
                        "origin": "derived",
                        "display_group": ["construction"],
                        "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                        "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                    }
                    disp = _display_sym(pt_sym)
                    obj.update({
                        "id": oid,
                        "type": "point3",
                        "label": label_text,
                        "notation": disp,
                        "reference": disp,
                        "role": f"Điểm {disp}",
                        "display_label": label_text,
                        "origin": "derived",
                        "producer": producer,
                        "depends": list(deps),
                        "xyz": _exact_xyz_list(coords),
                        "source": {
                            "instruction": producer,
                            "binding": "TEXT_RELATION",
                            **(extra_source or {}),
                            **({"inline_step_parent": primary_id} if not use_primary else {}),
                        },
                    })
                    mem[oid] = coords
                    by_id[oid] = obj
                    local_objects_by_symbol[norm] = obj
                    if not use_primary:
                        newly_created_objs.append(obj)
                    else:
                        if oid not in updated_ids:
                            updated_ids.append(oid)
                    return obj

                if clause.op == "midpoint":
                    _assert_point_target()
                    a_id = _find_pt(clause.point_inputs[0], "xác định trung điểm")
                    b_id = _find_pt(clause.point_inputs[1], "xác định trung điểm")
                    pt_sym = clause.output_symbol or (primary_obj.get("notation") or "M")
                    mid_val = K.midpoint(mem[a_id], mem[b_id])
                    pt_obj = _reuse_or_assign_point(
                        pt_sym,
                        mid_val,
                        "construct_point.midpoint",
                        [a_id, b_id],
                        f"Trung điểm {_display_sym(pt_sym)} của {_display_sym(a_id)}{_display_sym(b_id)}",
                    )
                    if not is_main_clause:
                        created_inline_point_for_bisector = (pt_obj["id"], a_id, b_id)

                elif clause.op == "divide_segment":
                    _assert_point_target()
                    a_id = _find_pt(clause.params["a"], "chia đoạn thẳng")
                    b_id = _find_pt(clause.params["b"], "chia đoạn thẳng")
                    t_val = Fraction(clause.params["ratio"])
                    pt_val = K.divide_segment(mem[a_id], mem[b_id], t_val)
                    pt_sym = clause.output_symbol or (primary_obj.get("notation") or "M")
                    _reuse_or_assign_point(
                        pt_sym,
                        pt_val,
                        "construct_point.divide_segment",
                        [a_id, b_id],
                        f"Điểm {_display_sym(pt_sym)} trên {_display_sym(a_id)}{_display_sym(b_id)} (tỉ lệ {t_val})",
                        extra_source={"params": {"a": a_id, "b": b_id, "ratio": str(t_val)}},
                    )

                elif clause.op == "centroid":
                    _assert_point_target()
                    p0 = _find_pt(clause.point_inputs[0], "xác định trọng tâm")
                    p1 = _find_pt(clause.point_inputs[1], "xác định trọng tâm")
                    p2 = _find_pt(clause.point_inputs[2], "xác định trọng tâm")
                    c_val = (mem[p0] + mem[p1] + mem[p2]).scale(Fraction(1, 3))
                    pt_sym = clause.output_symbol or (primary_obj.get("notation") or "G")
                    _reuse_or_assign_point(
                        pt_sym,
                        c_val,
                        "construct_point.centroid",
                        [p0, p1, p2],
                        f"Trọng tâm {_display_sym(pt_sym)} của tam giác {_display_sym(p0)}{_display_sym(p1)}{_display_sym(p2)}",
                    )

                elif clause.op in ("perpendicular_bisector_plane", "plane_perpendicular_to_line"):
                    if not is_main_clause or primary_obj.get("type") != "plane3":
                        raise StepEditRefusal(
                            "STEP_TYPE_MISMATCH",
                            "planner",
                            f"Bước đang sửa tạo đối tượng kiểu '{primary_obj.get('type')}', không tương thích với phép dựng mặt phẳng ở mệnh đề '{clause.raw_clause}'.",
                        )
                    if clause.op == "perpendicular_bisector_plane":
                        a_id = _find_pt(clause.point_inputs[0], "dựng mặt phẳng trung trực")
                        b_id = _find_pt(clause.point_inputs[1], "dựng mặt phẳng trung trực")
                        mid_val = K.midpoint(mem[a_id], mem[b_id])
                        mid_helper = next(
                            (
                                by_id[hid]
                                for hid in exclusive_helpers
                                if by_id[hid].get("type") == "point3"
                                and (by_id[hid].get("producer") or "") == "construct_point.midpoint"
                                and str(hid).startswith(("M_", "mid_"))
                            ),
                            None,
                        )
                        ab_phrase = f"Trung điểm của {_display_sym(a_id)} và {_display_sym(b_id)}"
                        if mid_helper is not None:
                            mid_helper.update({
                                "depends": [a_id, b_id],
                                "xyz": _exact_xyz_list(mid_val),
                                "label": ab_phrase,
                                "notation": None,
                                "reference": ab_phrase,
                                "display_label": ab_phrase,
                                "role": "Điểm dựng phụ",
                            })
                            mem[mid_helper["id"]] = mid_val
                            if mid_helper["id"] in retired_helper_ids:
                                retired_helper_ids.remove(mid_helper["id"])
                            kept_helpers.append(mid_helper["id"])
                            mid_id = mid_helper["id"]
                        else:
                            mid_id = _next_helper_id(f"mid_{a_id}_{b_id}")
                            h_obj = {
                                "id": mid_id,
                                "type": "point3",
                                "label": ab_phrase,
                                "notation": None,
                                "reference": ab_phrase,
                                "role": "Điểm dựng phụ",
                                "origin": "derived",
                                "producer": "construct_point.midpoint",
                                "depends": [a_id, b_id],
                                "render": "point_marker",
                                "display_role": "visual_owner",
                                "display_group": ["construction"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                "xyz": _exact_xyz_list(mid_val),
                                "source": {"instruction": "construct_point.midpoint", "binding": "AUXILIARY", "inline_step_parent": primary_id},
                            }
                            mem[mid_id] = mid_val
                            by_id[mid_id] = h_obj
                            newly_created_objs.append(h_obj)
                        # Line through A, B
                        ln_id = next(
                            (
                                cand["id"]
                                for cand in all_objs
                                if cand.get("type") == "line3"
                                and set(cand.get("depends") or ()) == {a_id, b_id}
                                and cand["id"] not in downstream_ids
                            ),
                            None,
                        )
                        if ln_id is not None and ln_id in retired_helper_ids:
                            retired_helper_ids.remove(ln_id)
                            kept_helpers.append(ln_id)
                            if ln_id not in mem:
                                mem[ln_id] = Line3.through(mem[a_id], mem[b_id])
                        elif ln_id is None:
                            ln_id = _next_helper_id(f"line_{a_id}_{b_id}")
                            ln_val = Line3.through(mem[a_id], mem[b_id])
                            ab_disp = f"{_display_sym(a_id)}{_display_sym(b_id)}"
                            ln_obj = {
                                "id": ln_id,
                                "type": "line3",
                                "label": ab_disp,
                                "notation": ab_disp,
                                "reference": ab_disp,
                                "role": "Đường thẳng",
                                "origin": "derived",
                                "producer": "construct_line",
                                "depends": [a_id, b_id],
                                "render": "line",
                                "display_role": "visual_owner",
                                "display_group": ["construction"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                "point": _exact_xyz_list(ln_val.point),
                                "direction": _exact_xyz_list(ln_val.direction),
                                "source": {"instruction": "construct_line", "inline_step_parent": primary_id},
                            }
                            mem[ln_id] = ln_val
                            by_id[ln_id] = ln_obj
                            newly_created_objs.append(ln_obj)
                        pt_id = mid_id
                        ln_ref_id = ln_id
                    else:
                        # plane_perpendicular_to_line(point=H, line=AB or named line)
                        pt_sym = clause.point_inputs[0]
                        is_anon_mid_role = (
                            clause.params.get("point_role_assertion") or {}
                        ).get("kind") == "anon_midpoint"
                        if is_anon_mid_role:
                            r_a = _find_pt(clause.params["point_role_assertion"]["a"], "xác định trung điểm")
                            r_b = _find_pt(clause.params["point_role_assertion"]["b"], "xác định trung điểm")
                            mid_val_anon = K.midpoint(mem[r_a], mem[r_b])
                            pt_id = _next_helper_id(f"mid_{r_a}_{r_b}")
                            anon_h_obj = {
                                "id": pt_id,
                                "type": "point3",
                                "label": f"Trung điểm của {_display_sym(r_a)} và {_display_sym(r_b)}",
                                "notation": None,
                                "reference": f"Trung điểm của {_display_sym(r_a)} và {_display_sym(r_b)}",
                                "display_label": f"Trung điểm của {_display_sym(r_a)} và {_display_sym(r_b)}",
                                "role": "Điểm dựng phụ",
                                "origin": "derived",
                                "producer": "construct_point.midpoint",
                                "depends": [r_a, r_b],
                                "render": "point_marker",
                                "display_role": "visual_owner",
                                "display_group": ["construction"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                "xyz": _exact_xyz_list(mid_val_anon),
                                "source": {
                                    "instruction": "construct_point.midpoint",
                                    "binding": "AUXILIARY",
                                    "inline_step_parent": primary_id,
                                },
                            }
                            mem[pt_id] = mid_val_anon
                            by_id[pt_id] = anon_h_obj
                            newly_created_objs.append(anon_h_obj)
                        else:
                            pt_id = _find_pt(pt_sym, f"dựng mặt phẳng {clause.output_symbol or primary_obj.get('notation') or ''}")
                        if len(clause.point_inputs) >= 3:
                            a_id = _find_pt(clause.point_inputs[1], "dựng mặt phẳng vuông góc")
                            b_id = _find_pt(clause.point_inputs[2], "dựng mặt phẳng vuông góc")
                            # Reuse an existing line through (a_id, b_id) if already built before or owned here
                            ln_ref_id = next(
                                (
                                    cand["id"]
                                    for cand in all_objs
                                    if cand.get("type") == "line3"
                                    and set(cand.get("depends") or ()) == {a_id, b_id}
                                    and cand["id"] not in downstream_ids
                                    and cand["id"] not in post_step_ids
                                ),
                                None,
                            )
                            if ln_ref_id is not None:
                                if ln_ref_id in retired_helper_ids:
                                    retired_helper_ids.remove(ln_ref_id)
                                    kept_helpers.append(ln_ref_id)
                                if ln_ref_id not in mem:
                                    mem[ln_ref_id] = Line3.through(mem[a_id], mem[b_id])
                                    by_id[ln_ref_id]["point"] = _exact_xyz_list(mem[ln_ref_id].point)
                                    by_id[ln_ref_id]["direction"] = _exact_xyz_list(mem[ln_ref_id].direction)
                            else:
                                ln_ref_id = _next_helper_id(f"line_{a_id}_{b_id}")
                                ln_val = Line3.through(mem[a_id], mem[b_id])
                                ab_disp = f"{_display_sym(a_id)}{_display_sym(b_id)}"
                                ln_obj = {
                                    "id": ln_ref_id,
                                    "type": "line3",
                                    "label": ab_disp,
                                    "notation": ab_disp,
                                    "reference": ab_disp,
                                    "role": "Đường thẳng",
                                    "origin": "derived",
                                    "producer": "construct_line",
                                    "depends": [a_id, b_id],
                                    "render": "line",
                                    "display_role": "visual_owner",
                                    "display_group": ["construction"],
                                    "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                    "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                    "point": _exact_xyz_list(ln_val.point),
                                    "direction": _exact_xyz_list(ln_val.direction),
                                    "source": {"instruction": "construct_line", "inline_step_parent": primary_id},
                                }
                                mem[ln_ref_id] = ln_val
                                by_id[ln_ref_id] = ln_obj
                                newly_created_objs.append(ln_obj)
                            if (
                                created_inline_point_for_bisector is not None
                                and created_inline_point_for_bisector[0] == pt_id
                                and set(created_inline_point_for_bisector[1:]) == {a_id, b_id}
                            ):
                                expected_bisector = (pt_id, a_id, b_id, primary_id)
                            else:
                                expected_bisector = None
                        else:
                            ln_tok = _normalize_vi_math(clause.line_inputs[0])
                            ln_cand = next(
                                (
                                    o["id"]
                                    for o in available_symbols.get(ln_tok, ())
                                    if o.get("type") == "line3"
                                ),
                                None,
                            )
                            if ln_cand is None:
                                raise StepEditRefusal(
                                    "MISSING_DEPENDENCY",
                                    "planner",
                                    f"Không thể dựng mặt phẳng vì chưa xác định được đường thẳng '{clause.line_inputs[0]}'.",
                                )
                            ln_ref_id = ln_cand
                            expected_bisector = None

                    if clause.params.get("point_role_assertion") and (clause.params["point_role_assertion"].get("kind") != "anon_midpoint"):
                        _verify_point_role_assertion(
                            clause.params["point_role_assertion"],
                            pt_id,
                            mem[pt_id],
                            mem,
                            by_id,
                            available_symbols,
                            all_objs,
                        )
                    if pt_id not in reused_ids and pt_id not in {o["id"] for o in newly_created_objs}:
                        reused_ids.append(pt_id)
                    pl_val = K.plane_through_point_perpendicular_to(mem[pt_id], mem[ln_ref_id])
                    pname = _display_sym(clause.output_symbol or primary_obj.get("notation") or "(α)")
                    _assert_unique_plane_or_line_notation("plane3", pname)
                    pt_disp = _obj_display_ref(pt_id)
                    ln_disp = _obj_display_ref(ln_ref_id)
                    new_label = f"Mặt phẳng {pname} qua {pt_disp} và vuông góc với {ln_disp}"
                    primary_obj.update({
                        "label": new_label,
                        "notation": pname,
                        "reference": pname,
                        "display_label": new_label,
                        "producer": "plane_perpendicular_to_line",
                        "depends": [pt_id, ln_ref_id],
                        "point": _exact_xyz_list(pl_val.point),
                        "normal": _exact_xyz_list(pl_val.normal),
                        "source": {**(primary_obj.get("source") or {}), "instruction": "plane_perpendicular_to_line"},
                    })
                    mem[primary_id] = pl_val
                    updated_ids.append(primary_id)

                elif clause.op == "plane_through_three_points":
                    if not is_main_clause or primary_obj.get("type") != "plane3":
                        raise StepEditRefusal(
                            "STEP_TYPE_MISMATCH",
                            "planner",
                            "Bước đang sửa không phải bước dựng mặt phẳng.",
                        )
                    pt_ids = [_find_pt(s, f"dựng mặt phẳng {clause.output_symbol or ''}") for s in clause.point_inputs]
                    p0, p1, p2 = mem[pt_ids[0]], mem[pt_ids[1]], mem[pt_ids[2]]
                    pl_val = Plane3.through(p0, p1, p2)
                    for extra in pt_ids[3:]:
                        if not P.point_on_plane(mem[extra], pl_val):
                            raise GeometryError("NON_COPLANAR_POINTS", f"Điểm '{_display_sym(extra)}' không nằm trên mặt phẳng qua ba điểm đầu.")
                    pname = _display_sym(clause.output_symbol or f"({''.join(_display_sym(pid) for pid in pt_ids)})")
                    _assert_unique_plane_or_line_notation("plane3", pname)
                    primary_obj.update({
                        "label": pname,
                        "notation": pname,
                        "reference": pname,
                        "display_label": pname,
                        "producer": "construct_plane",
                        "depends": list(pt_ids),
                        "point": _exact_xyz_list(pl_val.point),
                        "normal": _exact_xyz_list(pl_val.normal),
                        "source": {**(primary_obj.get("source") or {}), "instruction": "construct_plane"},
                    })
                    mem[primary_id] = pl_val
                    updated_ids.append(primary_id)
                    expected_bisector = None

                elif clause.op == "plane_parallel_to_plane":
                    if not is_main_clause or primary_obj.get("type") != "plane3":
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng mặt phẳng.")
                    pt_id = _find_pt(clause.point_inputs[0], "dựng mặt phẳng song song")
                    ref_id = _resolve_pl(clause.plane_inputs[0], "dựng mặt phẳng song song")
                    pl_val = K.plane_through_point_parallel_to(mem[pt_id], mem[ref_id])
                    pname = _display_sym(clause.output_symbol or primary_obj.get("notation") or "(α)")
                    _assert_unique_plane_or_line_notation("plane3", pname)
                    ref_not = _display_sym(by_id[ref_id].get("notation") or clause.plane_inputs[0])
                    pt_disp = _obj_display_ref(pt_id)
                    new_label = f"Mặt phẳng {pname} qua {pt_disp} và song song với {ref_not}"
                    primary_obj.update({
                        "label": new_label,
                        "notation": pname,
                        "reference": pname,
                        "display_label": new_label,
                        "producer": "plane_parallel_to_plane",
                        "depends": [pt_id, ref_id],
                        "point": _exact_xyz_list(pl_val.point),
                        "normal": _exact_xyz_list(pl_val.normal),
                        "source": {**(primary_obj.get("source") or {}), "instruction": "plane_parallel_to_plane"},
                    })
                    mem[primary_id] = pl_val
                    updated_ids.append(primary_id)
                    expected_bisector = None

                elif clause.op == "orthogonal_projection_plane":
                    src_id = _find_pt(clause.point_inputs[0], "hạ hình chiếu vuông góc")
                    pl_id = _resolve_pl(clause.plane_inputs[0], "hạ hình chiếu vuông góc")
                    foot_val = K.project_point_onto_plane(mem[src_id], mem[pl_id])
                    if is_main_clause and clause.params.get("segment_symbol") and primary_obj.get("type") == "segment3":
                        # Altitude segment edit: e.g. "Kẻ đường cao SA ⊥ (ABCD) tại A" on chieu_cao_SA
                        foot_sym = clause.output_symbol or "H"
                        norm_foot = _normalize_vi_math(foot_sym).upper()
                        existing_foot = next(
                            (o for o in available_symbols.get(norm_foot, ()) if o.get("type") == "point3"),
                            None,
                        )
                        if existing_foot is not None:
                            foot_id = existing_foot["id"]
                            if not P.same_point(mem[foot_id], foot_val):
                                raise StepEditRefusal(
                                    "ROLE_ASSERTION_FAILED",
                                    "validation",
                                    f"Đoạn {_display_sym(src_id)}{_display_sym(foot_id)} không vuông góc với {clause.plane_inputs[0]} tại {_display_sym(foot_id)}.",
                                )
                        else:
                            foot_obj = _reuse_or_assign_point(
                                foot_sym,
                                foot_val,
                                "construct_point.project_onto",
                                [src_id, pl_id],
                                f"Chân đường cao {_display_sym(foot_sym)} trên {clause.plane_inputs[0]}",
                            )
                            foot_id = foot_obj["id"]
                        if P.same_point(mem[foot_id], mem[src_id]):
                            raise GeometryError("DEGENERATE_SEGMENT", "Đoạn đường cao có hai đầu mút trùng nhau.")
                        sv = Segment3.between(mem[foot_id], mem[src_id])
                        seg_sym = f"{_display_sym(src_id)}{_display_sym(foot_id)}"
                        primary_obj.update({
                            "label": f"Đường cao {seg_sym}",
                            "notation": seg_sym,
                            "reference": seg_sym,
                            "display_label": f"Đường cao {seg_sym}",
                            "producer": "construct_segment",
                            "depends": [foot_id, src_id],
                            "endpoint_ids": [foot_id, src_id],
                            "perpendicular_witness": {
                                "from": src_id,
                                "foot_id": foot_id,
                                "plane": pl_id,
                                "foot": _exact_xyz_list(mem[foot_id]),
                                "line_direction": _exact_xyz_list(mem[src_id] - mem[foot_id]),
                            },
                        })
                        mem[primary_id] = sv
                        _sync_scene_object_from_value(primary_obj, sv, by_id)
                        updated_ids.append(primary_id)
                    else:
                        _assert_point_target()
                        img_sym = clause.output_symbol or "H"
                        foot_obj = _reuse_or_assign_point(
                            img_sym,
                            foot_val,
                            "construct_point.project_onto",
                            [src_id, pl_id],
                            f"Hình chiếu {_display_sym(img_sym)} của {_display_sym(src_id)} lên {_display_sym(clause.plane_inputs[0])}",
                        )
                        if not is_main_clause:
                            _draw_added_perpendicular(src_id, foot_obj["id"], pl_id)

                elif clause.op == "orthogonal_projection_line":
                    _assert_point_target()
                    src_id = _find_pt(clause.point_inputs[0], "hạ hình chiếu vuông góc lên đường thẳng")
                    if len(clause.point_inputs) >= 3:
                        la = _find_pt(clause.point_inputs[1], "xác định đường thẳng chiếu")
                        lb = _find_pt(clause.point_inputs[2], "xác định đường thẳng chiếu")
                        ln_val = Line3.through(mem[la], mem[lb])
                        ln_disp_target = f"{_display_sym(la)}{_display_sym(lb)}"
                        ln_id = next(
                            (o["id"] for o in all_objs if o.get("type") == "line3" and set(o.get("depends") or ()) == {la, lb} and o["id"] not in downstream_ids),
                            None,
                        )
                        if ln_id is None:
                            ln_id = _next_helper_id(f"line_{la}_{lb}")
                            ln_obj = {
                                "id": ln_id,
                                "type": "line3",
                                "label": ln_disp_target,
                                "notation": ln_disp_target,
                                "reference": ln_disp_target,
                                "role": "Đường thẳng",
                                "origin": "derived",
                                "producer": "construct_line",
                                "depends": [la, lb],
                                "render": "line",
                                "display_role": "visual_owner",
                                "display_group": ["construction"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                "point": _exact_xyz_list(ln_val.point),
                                "direction": _exact_xyz_list(ln_val.direction),
                                "source": {"instruction": "construct_line", "inline_step_parent": primary_id},
                            }
                            mem[ln_id] = ln_val
                            by_id[ln_id] = ln_obj
                            newly_created_objs.append(ln_obj)
                    else:
                        ln_tok = _normalize_vi_math(clause.line_inputs[0])
                        ln_id = next((o["id"] for o in available_symbols.get(ln_tok, ()) if o.get("type") == "line3"), None)
                        if ln_id is None:
                            raise StepEditRefusal("MISSING_DEPENDENCY", "planner", f"Không tìm thấy đường thẳng '{clause.line_inputs[0]}'.")
                        ln_disp_target = _display_sym(by_id[ln_id].get("notation") or clause.line_inputs[0])
                    foot_val = K.project_point_onto_line(mem[src_id], mem[ln_id])
                    img_sym = clause.output_symbol or "H"
                    foot_obj = _reuse_or_assign_point(
                        img_sym,
                        foot_val,
                        "construct_point.project_onto",
                        [src_id, ln_id],
                        f"Hình chiếu {_display_sym(img_sym)} của {_display_sym(src_id)} lên đường thẳng {ln_disp_target}",
                    )
                    if not is_main_clause:
                        _draw_added_perpendicular(src_id, foot_obj["id"], ln_id)

                elif clause.op == "intersect_line_plane":
                    _assert_point_target()
                    if len(clause.point_inputs) >= 2:
                        la = _find_pt(clause.point_inputs[0], "tìm giao điểm đường và mặt phẳng")
                        lb = _find_pt(clause.point_inputs[1], "tìm giao điểm đường và mặt phẳng")
                        ln_val = Line3.through(mem[la], mem[lb])
                        ln_id = next(
                            (o["id"] for o in all_objs if o.get("type") == "line3" and set(o.get("depends") or ()) == {la, lb} and o["id"] not in downstream_ids),
                            None,
                        )
                        if ln_id is None:
                            ln_id = _next_helper_id(f"line_{la}_{lb}")
                            ab_disp = f"{_display_sym(la)}{_display_sym(lb)}"
                            ln_obj = {
                                "id": ln_id,
                                "type": "line3",
                                "label": ab_disp,
                                "notation": ab_disp,
                                "reference": ab_disp,
                                "role": "Đường thẳng",
                                "origin": "derived",
                                "producer": "construct_line",
                                "depends": [la, lb],
                                "render": "line",
                                "display_role": "visual_owner",
                                "display_group": ["construction"],
                                "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                                "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                                "point": _exact_xyz_list(ln_val.point),
                                "direction": _exact_xyz_list(ln_val.direction),
                                "source": {"instruction": "construct_line", "inline_step_parent": primary_id},
                            }
                            mem[ln_id] = ln_val
                            by_id[ln_id] = ln_obj
                            newly_created_objs.append(ln_obj)
                    else:
                        ln_tok = _normalize_vi_math(clause.line_inputs[0])
                        ln_id = next((o["id"] for o in available_symbols.get(ln_tok, ()) if o.get("type") == "line3"), None)
                        if ln_id is None:
                            raise StepEditRefusal("MISSING_DEPENDENCY", "planner", f"Không tìm thấy đường thẳng '{clause.line_inputs[0]}'.")
                    pl_id = _resolve_pl(clause.plane_inputs[0], "tìm giao điểm đường và mặt phẳng")
                    pt_val = K.intersect_line_plane(mem[ln_id], mem[pl_id])
                    pt_sym = clause.output_symbol or "E"
                    _reuse_or_assign_point(
                        pt_sym,
                        pt_val,
                        "construct_point.intersect_line_plane",
                        [ln_id, pl_id],
                        f"Giao điểm {_display_sym(pt_sym)}",
                    )

                elif clause.op == "intersect_three_planes":
                    _assert_point_target()
                    p1_id = _resolve_pl(clause.plane_inputs[0], "tìm giao điểm ba mặt phẳng")
                    p2_id = _resolve_pl(clause.plane_inputs[1], "tìm giao điểm ba mặt phẳng")
                    p3_id = _resolve_pl(clause.plane_inputs[2], "tìm giao điểm ba mặt phẳng")
                    ln12_val = K.intersect_plane_plane(mem[p1_id], mem[p2_id])
                    # Prefer an existing prior intersection line of (p1, p2) if present (e.g. `truc_day`)
                    ln12_id = next(
                        (
                            o["id"]
                            for o in all_objs
                            if o.get("type") == "line3"
                            and o["id"] in mem
                            and set(o.get("depends") or ()) == {p1_id, p2_id}
                            and o["id"] not in downstream_ids
                            and o["id"] not in post_step_ids
                        ),
                        None,
                    )
                    if ln12_id is None:
                        ln12_id = _next_helper_id(f"line_{p1_id}_{p2_id}")
                        ln12_obj = {
                            "id": ln12_id,
                            "type": "line3",
                            "label": f"Giao tuyến {clause.plane_inputs[0]} ∩ {clause.plane_inputs[1]}",
                            "notation": None,
                            "reference": f"{clause.plane_inputs[0]} ∩ {clause.plane_inputs[1]}",
                            "role": "Giao tuyến",
                            "origin": "derived",
                            "producer": "intersect_plane_plane",
                            "depends": [p1_id, p2_id],
                            "render": "line",
                            "display_role": "visual_owner",
                            "display_group": ["construction"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                            "point": _exact_xyz_list(ln12_val.point),
                            "direction": _exact_xyz_list(ln12_val.direction),
                            "source": {"instruction": "intersect_plane_plane", "inline_step_parent": primary_id},
                        }
                        mem[ln12_id] = ln12_val
                        by_id[ln12_id] = ln12_obj
                        newly_created_objs.append(ln12_obj)
                    pt_val = K.intersect_line_plane(mem[ln12_id], mem[p3_id])
                    if not (P.point_on_plane(pt_val, mem[p1_id]) and P.point_on_plane(pt_val, mem[p2_id]) and P.point_on_plane(pt_val, mem[p3_id])):
                        raise StepEditRefusal("INTERSECTION_VERIFICATION_FAILED", "kernel", "Giao điểm không đồng thời thuộc cả ba mặt phẳng.")
                    pt_sym = clause.output_symbol or primary_obj.get("notation") or "I"
                    _reuse_or_assign_point(
                        pt_sym,
                        pt_val,
                        "construct_point.intersect_line_plane",
                        [ln12_id, p3_id],
                        f"Giao điểm {_display_sym(pt_sym)}",
                    )

                elif clause.op == "intersect_line_line":
                    _assert_point_target()
                    pts_l = [_find_pt(p, "tìm giao điểm hai đường thẳng") for p in clause.point_inputs]
                    if len(pts_l) < 4:
                        raise StepEditRefusal("MISSING_DEPENDENCY", "planner", "Cần nêu đủ hai đường thẳng cắt nhau qua bốn đầu mút.")
                    la_val = Line3.through(mem[pts_l[0]], mem[pts_l[1]])
                    lb_val = Line3.through(mem[pts_l[2]], mem[pts_l[3]])
                    pt_val = K.intersect_line_line(la_val, lb_val)
                    la_id = _next_helper_id(f"line_{pts_l[0]}_{pts_l[1]}")
                    lb_id = _next_helper_id(f"line_{pts_l[2]}_{pts_l[3]}")
                    for lid, lv, p_pair in ((la_id, la_val, pts_l[:2]), (lb_id, lb_val, pts_l[2:4])):
                        pair_disp = "".join(_display_sym(x) for x in p_pair)
                        lo = {
                            "id": lid,
                            "type": "line3",
                            "label": pair_disp,
                            "notation": pair_disp,
                            "reference": pair_disp,
                            "role": "Đường thẳng",
                            "origin": "derived",
                            "producer": "construct_line",
                            "depends": list(p_pair),
                            "render": "line",
                            "display_role": "visual_owner",
                            "display_group": ["construction"],
                            "visual_transform": {"translate": [0, 0, 0], "scale": 1},
                            "formation_roles": ["CONSTRUCT_AUXILIARY_GEOMETRY"],
                            "point": _exact_xyz_list(lv.point),
                            "direction": _exact_xyz_list(lv.direction),
                            "source": {"instruction": "construct_line", "inline_step_parent": primary_id},
                        }
                        mem[lid] = lv
                        by_id[lid] = lo
                        newly_created_objs.append(lo)
                    pt_sym = clause.output_symbol or "O"
                    _reuse_or_assign_point(
                        pt_sym,
                        pt_val,
                        "construct_point.intersect_line_line",
                        [la_id, lb_id],
                        f"Giao điểm {_display_sym(pt_sym)}",
                    )

                elif clause.op == "construct_line":
                    if primary_obj.get("type") != "line3":
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng đường thẳng.")
                    _assert_unique_plane_or_line_notation("line3", clause.output_symbol)
                    if clause.params.get("mode") == "perpendicular_to_plane" and clause.plane_inputs:
                        pt_id = _find_pt(clause.point_inputs[0], "dựng đường thẳng vuông góc với mặt phẳng")
                        pl_id = _resolve_pl(clause.plane_inputs[0], "dựng đường thẳng vuông góc với mặt phẳng")
                        dir_v = _m.normal_vector(mem[pl_id].normal)
                        if dir_v.is_zero():
                            raise GeometryError("ZERO_VECTOR", "Vectơ pháp tuyến suy biến.")
                        ln_val = Line3(mem[pt_id], dir_v)
                        ln_disp = _display_sym(clause.output_symbol or primary_obj.get("notation") or "Δ")
                        primary_obj.update({
                            "label": ln_disp,
                            "notation": ln_disp,
                            "reference": ln_disp,
                            "display_label": ln_disp,
                            "producer": "line_perpendicular_to_plane",
                            "depends": [pt_id, pl_id],
                            "point": _exact_xyz_list(ln_val.point),
                            "direction": _exact_xyz_list(ln_val.direction),
                            "source": {**(primary_obj.get("source") or {}), "instruction": "line_perpendicular_to_plane"},
                        })
                    else:
                        pa_id = _find_pt(clause.point_inputs[0], "dựng đường thẳng")
                        pb_id = _find_pt(clause.point_inputs[1], "dựng đường thẳng")
                        ln_val = Line3.through(mem[pa_id], mem[pb_id])
                        ln_disp = _display_sym(clause.output_symbol or f"{_display_sym(pa_id)}{_display_sym(pb_id)}")
                        primary_obj.update({
                            "label": ln_disp,
                            "notation": ln_disp,
                            "reference": ln_disp,
                            "display_label": ln_disp,
                            "producer": "construct_line",
                            "depends": [pa_id, pb_id],
                            "point": _exact_xyz_list(ln_val.point),
                            "direction": _exact_xyz_list(ln_val.direction),
                        })
                    mem[primary_id] = ln_val
                    updated_ids.append(primary_id)

                elif clause.op == "intersection_line":
                    if primary_obj.get("type") != "line3":
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng giao tuyến hai mặt phẳng.")
                    _assert_unique_plane_or_line_notation("line3", clause.output_symbol)
                    p1_id = _resolve_pl(clause.plane_inputs[0], "dựng giao tuyến")
                    p2_id = _resolve_pl(clause.plane_inputs[1], "dựng giao tuyến")
                    ln_val = K.intersect_plane_plane(mem[p1_id], mem[p2_id])
                    primary_obj.update({
                        "producer": "intersect_plane_plane",
                        "depends": [p1_id, p2_id],
                        "point": _exact_xyz_list(ln_val.point),
                        "direction": _exact_xyz_list(ln_val.direction),
                    })
                    mem[primary_id] = ln_val
                    updated_ids.append(primary_id)

                elif clause.op == "construct_segment" and not is_main_clause:
                    for pair in clause.params["segments"]:
                        _add_segment(*(_find_pt(name, "nối đoạn thẳng") for name in pair))

                elif clause.op == "construct_segment":
                    if primary_obj.get("type") != "segment3":
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng đoạn thẳng.")
                    seg_pairs = clause.params.get("segments") or [list(clause.point_inputs)]
                    if len(seg_pairs) != len(resolved_target_ids):
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Số đoạn thẳng sửa đổi không khớp với các đoạn của bước hiện tại.")
                    seg_role = clause.params.get("segment_role")
                    for tid, pair in zip(resolved_target_ids, seg_pairs):
                        pa_id = _find_pt(pair[0], "dựng đoạn thẳng")
                        pb_id = _find_pt(pair[1], "dựng đoạn thẳng")
                        altitude_witness: dict[str, Any] | None = None
                        if seg_role == "sphere_radius":
                            # Verify via Exact Kernel against scene ball(s) or circumscribed sphere of host polyhedron
                            balls = [
                                mem[o["id"]]
                                for o in all_objs
                                if o.get("type") == "curved_solid"
                                and _is_axisless_curved_kind(o.get("curved_kind"))
                                and isinstance(mem.get(o["id"]), CurvedSolid)
                            ]
                            if not balls:
                                sol_c = next(
                                    (mem[o["id"]] for o in all_objs if o.get("type") == "solid" and isinstance(mem.get(o["id"]), Polyhedron)),
                                    None,
                                )
                                if sol_c is not None and sol_c.vertices:
                                    c_ex, rsq_ex = circumscribed_sphere(sol_c.vertices)
                                    balls = [CurvedSolid(_AXISLESS_CURVED_KIND, anchor=c_ex, apex_or_top=None, rim_point=None, radius_sq_khai=rsq_ex)]
                            if not balls:
                                raise StepEditRefusal("MISSING_DEPENDENCY", "validation", "Chưa tìm thấy mặt cầu để kiểm chứng bán kính.")
                            matched_ball = any(
                                (P.same_point(mem[pa_id], b.anchor) and _m.norm_sq(mem[pb_id] - b.anchor) == b.radius_sq)
                                or (P.same_point(mem[pb_id], b.anchor) and _m.norm_sq(mem[pa_id] - b.anchor) == b.radius_sq)
                                for b in balls
                            )
                            if not matched_ball:
                                raise StepEditRefusal(
                                    "ROLE_ASSERTION_FAILED",
                                    "validation",
                                    f"Đoạn {_display_sym(pa_id)}{_display_sym(pb_id)} không phải là bán kính của mặt cầu (khoảng cách tới tâm không bằng bán kính R).",
                                )
                        elif seg_role == "altitude":
                            candidate_pl_ids: list[str] = []
                            if clause.plane_inputs:
                                candidate_pl_ids.append(_resolve_pl(clause.plane_inputs[0], "dựng đường cao"))
                            else:
                                base_pls = [
                                    o["id"]
                                    for o in all_objs
                                    if o.get("type") == "plane3"
                                    and isinstance(mem.get(o["id"]), Plane3)
                                    and ("day" in o["id"].lower() or "đáy" in str(o.get("label") or "").lower())
                                ]
                                candidate_pl_ids = base_pls or [
                                    o["id"]
                                    for o in all_objs
                                    if o.get("type") == "plane3" and isinstance(mem.get(o["id"]), Plane3)
                                ]
                            if not candidate_pl_ids:
                                raise StepEditRefusal("MISSING_DEPENDENCY", "validation", "Chưa tìm thấy mặt phẳng đáy để kiểm chứng đường cao.")
                            matched_alt: tuple[str, str, str] | None = None
                            for pl_cand in candidate_pl_ids:
                                pl_v = mem[pl_cand]
                                if not P.same_point(mem[pa_id], mem[pb_id]):
                                    if P.same_point(mem[pa_id], K.project_point_onto_plane(mem[pb_id], pl_v)):
                                        matched_alt = (pl_cand, pb_id, pa_id)
                                        break
                                    if P.same_point(mem[pb_id], K.project_point_onto_plane(mem[pa_id], pl_v)):
                                        matched_alt = (pl_cand, pa_id, pb_id)
                                        break
                            if matched_alt is None:
                                raise StepEditRefusal(
                                    "ROLE_ASSERTION_FAILED",
                                    "validation",
                                    f"Đoạn {_display_sym(pa_id)}{_display_sym(pb_id)} không vuông góc với mặt phẳng đáy nên không phải là đường cao.",
                                )
                            pl_cand, top_id, foot_id = matched_alt
                            altitude_witness = {
                                "from": top_id,
                                "foot_id": foot_id,
                                "foot": _exact_xyz_list(mem[foot_id]),
                                "target": pl_cand,
                                "target_kind": "plane",
                                "line_direction": _exact_xyz_list(mem[top_id] - mem[foot_id]),
                            }
                        elif seg_role == "common_perpendicular":
                            l1_pts = clause.params.get("line1_pts") or ()
                            l2_pts = clause.params.get("line2_pts") or ()
                            if len(l1_pts) != 2 or len(l2_pts) != 2:
                                raise StepEditRefusal("INVALID_OPERAND", "parser", "Đoạn vuông góc chung cần nêu rõ hai đường thẳng.")
                            l1a = _find_pt(l1_pts[0], "kiểm chứng đoạn vuông góc chung")
                            l1b = _find_pt(l1_pts[1], "kiểm chứng đoạn vuông góc chung")
                            l2a = _find_pt(l2_pts[0], "kiểm chứng đoạn vuông góc chung")
                            l2b = _find_pt(l2_pts[1], "kiểm chứng đoạn vuông góc chung")
                            ln1 = Line3.through(mem[l1a], mem[l1b])
                            ln2 = Line3.through(mem[l2a], mem[l2b])
                            if P.same_point(mem[pa_id], mem[pb_id]):
                                raise GeometryError("DEGENERATE_SEGMENT", "Đoạn vuông góc chung có hai đầu mút trùng nhau.")
                            dir_seg = mem[pb_id] - mem[pa_id]
                            hits_both = (
                                (P.point_on_line(mem[pa_id], ln1) and P.point_on_line(mem[pb_id], ln2))
                                or (P.point_on_line(mem[pb_id], ln1) and P.point_on_line(mem[pa_id], ln2))
                            )
                            perp_both = (
                                P.perpendicular_vectors(dir_seg, ln1.direction)
                                and P.perpendicular_vectors(dir_seg, ln2.direction)
                            )
                            if not (hits_both and perp_both):
                                raise StepEditRefusal(
                                    "ROLE_ASSERTION_FAILED",
                                    "validation",
                                    f"Đoạn {_display_sym(pa_id)}{_display_sym(pb_id)} không phải đoạn vuông góc chung của {_display_sym(l1a)}{_display_sym(l1b)} và {_display_sym(l2a)}{_display_sym(l2b)}.",
                                )
                        sv = Segment3.between(mem[pa_id], mem[pb_id])
                        seg_o = by_id[tid]
                        seg_o.pop("perpendicular_witness", None)
                        seg_disp = f"{_display_sym(pa_id)}{_display_sym(pb_id)}"
                        seg_o.update({
                            "label": seg_disp,
                            "notation": seg_disp,
                            "reference": seg_disp,
                            "depends": [pa_id, pb_id],
                            "endpoint_ids": [pa_id, pb_id],
                        })
                        if altitude_witness is not None:
                            seg_o["perpendicular_witness"] = altitude_witness
                        mem[tid] = sv
                        _sync_scene_object_from_value(seg_o, sv, by_id)
                        updated_ids.append(tid)

                elif clause.op in ("construct_section", "construct_polygon"):
                    def _apply_polygon_target(pt_inputs_src: tuple[str, ...], label_override: str | None) -> None:
                        if primary_obj.get("type") != "polygon3":
                            raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng đa giác.")
                        pt_ids_loc = [_find_pt(s, "dựng đa giác") for s in pt_inputs_src]
                        if len(pt_ids_loc) < 3:
                            raise StepEditRefusal("INSUFFICIENT_POINTS", "planner", "Đa giác cần ít nhất 3 đỉnh.")
                        if len(set(pt_ids_loc)) != len(pt_ids_loc):
                            raise StepEditRefusal("DEGENERATE_POLYGON", "validation", "Đa giác có đỉnh bị lặp lại, không hợp lệ.")
                        orig_vids = list(primary_obj.get("vertex_ids") or primary_obj.get("depends") or ())
                        disp_new = "".join(_display_sym(x) for x in pt_ids_loc)
                        disp_orig = "".join(_display_sym(x) for x in orig_vids)
                        if len(orig_vids) >= 3 and set(pt_ids_loc) != set(orig_vids):
                            raise StepEditRefusal(
                                "STEP_TYPE_MISMATCH",
                                "validation",
                                f"Tập đỉnh đa giác mới {disp_new} không khớp với mặt đa giác ban đầu ({disp_orig}).",
                            )
                        pts_vals_loc = tuple(mem[pid] for pid in pt_ids_loc)
                        n_pts_loc = len(pts_vals_loc)
                        ref_cross = None
                        for idx_k in range(n_pts_loc):
                            v0 = pts_vals_loc[idx_k]
                            v1 = pts_vals_loc[(idx_k + 1) % n_pts_loc]
                            v2 = pts_vals_loc[(idx_k + 2) % n_pts_loc]
                            cr = (v1 - v0).cross(v2 - v1)
                            if cr.is_zero():
                                raise StepEditRefusal(
                                    "COLLINEAR_POINTS",
                                    "validation",
                                    f"Ba đỉnh liên tiếp trong đa giác {disp_new} thẳng hàng.",
                                )
                            if ref_cross is None:
                                ref_cross = cr
                            elif cr.dot(ref_cross) <= 0:
                                raise StepEditRefusal(
                                    "SELF_INTERSECTING_POLYGON",
                                    "validation",
                                    f"Thứ tự các đỉnh {disp_new} tạo thành đa giác tự cắt (chéo cạnh) hoặc lõm.",
                                )
                        for idx_k in range(3, len(pts_vals_loc)):
                            if not P.coplanar(pts_vals_loc[0], pts_vals_loc[1], pts_vals_loc[2], pts_vals_loc[idx_k]):
                                raise GeometryError("NON_COPLANAR_POINTS", f"Đỉnh '{_display_sym(pt_ids_loc[idx_k])}' không đồng phẳng.")
                        poly_label = _display_sym(label_override) if label_override else f"Đáy {disp_new}"
                        primary_obj.update({
                            "label": poly_label,
                            "notation": disp_new,
                            "depends": list(pt_ids_loc),
                            "vertex_ids": list(pt_ids_loc),
                            "vertices": [_exact_xyz_list(v) for v in pts_vals_loc],
                        })
                        mem[primary_id] = pts_vals_loc
                        updated_ids.append(primary_id)

                    if clause.op == "construct_polygon":
                        _apply_polygon_target(clause.point_inputs, clause.output_symbol)
                    elif primary_obj.get("type") == "polygon3" and len(clause.point_inputs) >= 3:
                        _apply_polygon_target(clause.point_inputs, clause.output_symbol)
                    else:
                        if primary_obj.get("type") != "section":
                            raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng thiết diện.")
                        sol_id = next((d for d in (primary_obj.get("depends") or ()) if by_id.get(d, {}).get("type") == "solid"), None)
                        if sol_id is None:
                            raise StepEditRefusal("MISSING_DEPENDENCY", "planner", "Không tìm thấy khối đa diện gốc cho thiết diện.")
                        if clause.plane_inputs:
                            pl_id = _resolve_pl(clause.plane_inputs[0], "dựng thiết diện")
                            sec_val = cross_section(mem[sol_id], mem[pl_id])
                        else:
                            pt_ids_sec = [_find_pt(s, "dựng thiết diện") for s in clause.point_inputs]
                            if len(pt_ids_sec) < 3 or len(set(pt_ids_sec)) != len(pt_ids_sec):
                                raise StepEditRefusal("DEGENERATE_POLYGON", "validation", "Đa giác thiết diện cần ít nhất 3 đỉnh phân biệt.")
                            chosen_sec: tuple[Vec3, Vec3, Vec3] | None = None
                            for ii in range(1, len(pt_ids_sec)):
                                for jj in range(ii + 1, len(pt_ids_sec)):
                                    if not P.collinear(mem[pt_ids_sec[0]], mem[pt_ids_sec[ii]], mem[pt_ids_sec[jj]]):
                                        chosen_sec = (mem[pt_ids_sec[0]], mem[pt_ids_sec[ii]], mem[pt_ids_sec[jj]])
                                        break
                                if chosen_sec is not None:
                                    break
                            if chosen_sec is None:
                                raise GeometryError("COLLINEAR_POINTS", "Các điểm thiết diện thẳng hàng, không xác định được mặt phẳng cắt.")
                            pl_sec_val = Plane3.through(*chosen_sec)
                            for pid_extra in pt_ids_sec:
                                if not P.point_on_plane(mem[pid_extra], pl_sec_val):
                                    raise GeometryError("NON_COPLANAR_POINTS", f"Đỉnh '{_display_sym(pid_extra)}' không đồng phẳng.")
                            retired_now_sec = set(retired_helper_ids)
                            preferred_deps = [d for d in (primary_obj.get("depends") or ()) if by_id.get(d, {}).get("type") == "plane3"]
                            cand_planes = preferred_deps + [
                                oid for oid, o in by_id.items()
                                if oid not in preferred_deps
                                and o.get("type") == "plane3"
                                and oid in mem
                                and oid not in downstream_ids
                                and oid not in post_step_ids
                                and oid not in retired_now_sec
                            ]
                            pl_id = next(
                                (
                                    cid for cid in cand_planes
                                    if isinstance(mem.get(cid), Plane3)
                                    and P.parallel_planes(pl_sec_val, mem[cid])
                                    and P.point_on_plane(pl_sec_val.point, mem[cid])
                                ),
                                None,
                            )
                            if pl_id is None:
                                pl_id = _materialize_face_plane(f"({''.join(_display_sym(p) for p in pt_ids_sec[:3])})", pt_ids_sec)
                            sec_val = cross_section(mem[sol_id], mem[pl_id])
                            disp_sec = "".join(_display_sym(p) for p in pt_ids_sec)
                            if len(pt_ids_sec) != len(sec_val.polygon) or any(
                                not any(P.same_point(mem[pid_s], sv_pt) for sv_pt in sec_val.polygon)
                                for pid_s in pt_ids_sec
                            ):
                                raise StepEditRefusal(
                                    "SECTION_BOUNDARY_MISMATCH",
                                    "validation",
                                    f"Đa giác thiết diện {disp_sec} không khớp với giao tuyến khép kín thực tế của khối và mặt phẳng cắt ({len(sec_val.polygon)} đỉnh).",
                                )
                        primary_obj["depends"] = [sol_id, pl_id]
                        mem[primary_id] = sec_val
                        _sync_scene_object_from_value(primary_obj, sec_val, by_id)
                        updated_ids.append(primary_id)

                elif clause.op in ("ball_center_rim", "circumscribed_sphere"):
                    if primary_obj.get("type") == "point3" and clause.op == "circumscribed_sphere":
                        sol = next((mem[o["id"]] for o in all_objs if o.get("type") == "solid" and isinstance(mem.get(o["id"]), Polyhedron)), None)
                        sol_id = next((o["id"] for o in all_objs if o.get("type") == "solid" and isinstance(mem.get(o["id"]), Polyhedron)), None)
                        if sol is None or sol_id is None:
                            raise StepEditRefusal("MISSING_DEPENDENCY", "kernel", "Không tìm thấy khối đa diện để xác định tâm mặt cầu ngoại tiếp.")
                        center_ex, _ = circumscribed_sphere(sol.vertices)
                        pt_sym = clause.output_symbol or primary_obj.get("notation") or "I"
                        _reuse_or_assign_point(
                            pt_sym,
                            center_ex,
                            "circumscribed_sphere.center",
                            [sol_id],
                            f"Tâm mặt cầu ngoại tiếp {_display_sym(pt_sym)}",
                        )
                    else:
                        if primary_obj.get("type") != "curved_solid":
                            raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng mặt cầu.")
                        c_id = _find_pt(clause.point_inputs[0], "dựng mặt cầu")
                        r_id = _find_pt(clause.point_inputs[1], "dựng mặt cầu") if len(clause.point_inputs) >= 2 else None
                        if clause.op == "circumscribed_sphere":
                            sol = next((mem[o["id"]] for o in all_objs if o.get("type") == "solid" and isinstance(mem.get(o["id"]), Polyhedron)), None)
                            if sol is not None:
                                center_ex, _ = circumscribed_sphere(sol.vertices)
                                if not P.same_point(mem[c_id], center_ex):
                                    raise StepEditRefusal(
                                        "NO_CIRCUMSCRIBED_SPHERE",
                                        "kernel",
                                        f"Điểm {_display_sym(c_id)} không phải tâm mặt cầu ngoại tiếp của khối đa diện.",
                                    )
                        if r_id is None:
                            rsq = Fraction(primary_obj["radius_sq"])
                            cs_val = CurvedSolid(_AXISLESS_CURVED_KIND, anchor=mem[c_id], apex_or_top=None, rim_point=None, radius_sq_khai=rsq)
                            primary_obj["depends"] = [c_id]
                        else:
                            cs_val = CurvedSolid(_AXISLESS_CURVED_KIND, anchor=mem[c_id], apex_or_top=None, rim_point=mem[r_id])
                            primary_obj["depends"] = [c_id, r_id]
                        mem[primary_id] = cs_val
                        _sync_scene_object_from_value(primary_obj, cs_val, by_id)
                        updated_ids.append(primary_id)

                elif clause.op == "construct_solid":
                    if primary_obj.get("type") != "solid":
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Bước đang sửa không phải bước dựng khối đa diện.")
                    pt_ids = [_find_pt(s, "dựng khối đa diện") for s in clause.point_inputs]
                    existing_vids = list(primary_obj.get("vertex_ids") or primary_obj.get("depends") or ())
                    if set(pt_ids) != set(existing_vids):
                        raise StepEditRefusal("STEP_TYPE_MISMATCH", "planner", "Danh sách đỉnh khối đa diện không khớp với cấu trúc mặt của khối.")
                    sol_faces = tuple(tuple(int(i) for i in f) for f in (primary_obj.get("faces") or ()))
                    sol_val = Polyhedron(vertices=tuple(mem[v] for v in existing_vids), faces=sol_faces)
                    mem[primary_id] = sol_val
                    updated_ids.append(primary_id)

                else:
                    raise StepEditRefusal(
                        "STEP_TYPE_MISMATCH",
                        "planner",
                        f"Phép dựng '{clause.op}' chưa tương thích để thay thế trực tiếp bước hiện tại.",
                    )

                if clause.params.get("within_plane"):  # "Trong (SAM), ..." is a claim to check, not decoration
                    plane_sym = clause.params["within_plane"]
                    named_pts = _extract_points(plane_sym)
                    plane_val = (
                        Plane3.through(*(mem[_find_pt(name, "xác định mặt phẳng")] for name in named_pts[:3]))
                        if len(named_pts) >= 3
                        else mem[_resolve_pl(plane_sym, "xác định mặt phẳng")]
                    )
                    used_pts = [*clause.point_inputs, *([clause.output_symbol] if _clause_builds_a_point(clause) else [])]
                    if not all(P.point_on_plane(mem[_find_pt(name, "kiểm tra mặt phẳng")], plane_val) for name in used_pts):
                        raise StepEditRefusal(
                            "ROLE_ASSERTION_FAILED", "validation", f"Phép dựng này không nằm trong mặt phẳng {plane_sym}."
                        )
                if is_main_clause:
                    built_before_main = len(newly_created_objs)

            # Recompute transitive downstream closure (or full derived DAG if `force_full_rebuild=True`) in topological order!
            t_dep = time.perf_counter()
            recomputed_ids: list[str] = []
            # Ensure local `depends` updated cleanly; filter objects to rebuild
            retired_set = set(retired_helper_ids)
            if primary_obj["id"] not in (updated_ids or []):
                updated_ids.append(primary_obj["id"])
            for oid in {*updated_ids, *kept_helpers, *(o["id"] for o in newly_created_objs)}:
                if oid in by_id:
                    dep_list = list(by_id[oid].get("depends") or ())
                    if "computational_depends" in by_id[oid]:
                        by_id[oid]["computational_depends"] = list(dep_list)
                    if "visible_prerequisites" in by_id[oid]:
                        by_id[oid]["visible_prerequisites"] = list(dep_list)
                    if "dependency_edges" in by_id[oid]:
                        by_id[oid]["dependency_edges"] = [
                            {"source_id": dep_id, "relation": "topological"}
                            for dep_id in dep_list
                        ]

            for oid in updated_ids:
                if oid not in mem or oid not in by_id:
                    raise StepEditRefusal(
                        "STEP_TYPE_MISMATCH",
                        "kernel",
                        f"Phép dựng vừa nhập không tạo được giá trị hình học hợp lệ cho '{oid}'.",
                    )
                _sync_scene_object_from_value(by_id[oid], mem[oid], by_id)

            new_helper_ids = {o["id"] for o in newly_created_objs}
            topo_targets = (
                [
                    oid
                    for oid in graph["topo_order"]
                    if oid not in target_set
                    and oid not in retired_set
                    and oid not in new_helper_ids
                    and by_id.get(oid, {}).get("origin") not in ("free", "given")
                ]
                if force_full_rebuild
                else [oid for oid in graph["topo_order"] if oid in downstream_ids and oid not in retired_set]
            )
            # Cache original divide_segment_ratio parameters BEFORE overwriting upstream mem coordinates
            for did in topo_targets:
                d_obj = by_id[did]
                d_prod = d_obj.get("producer") or (d_obj.get("source") or {}).get("instruction") or ""
                if d_prod in ("construct_point.divide_segment", "op.divide_segment_ratio"):
                    rec_orig = _recover_divide_segment_params(d_obj, mem)
                    if rec_orig is not None:
                        src_d = dict(d_obj.get("source") or {})
                        src_params = dict(src_d.get("params") or {})
                        src_params.setdefault("a", rec_orig[0])
                        src_params.setdefault("b", rec_orig[1])
                        src_params.setdefault("ratio", str(rec_orig[2]))
                        src_d["params"] = src_params
                        d_obj["source"] = src_d

            for did in topo_targets:
                d_obj = by_id[did]
                # Ensure all depends still exist and aren't retired
                for ddep in d_obj.get("depends") or ():
                    if ddep in retired_set or ddep not in mem:
                        raise StepEditRefusal(
                            "DANGLING_REFERENCE",
                            "dependency_rebuild",
                            f"Phép dựng phía sau '{d_obj.get('label') or did}' tham chiếu đối tượng '{ddep}' đã bị loại bỏ.",
                        )
                new_val = _reevaluate_object(d_obj, mem, by_id)
                if new_val is not None:
                    mem[did] = new_val
                    _sync_scene_object_from_value(d_obj, new_val, by_id)
                    recomputed_ids.append(did)
            timings["dependency_rebuild_ms"] = round((time.perf_counter() - t_dep) * 1000.0, 3)

        except StepEditRefusal:
            raise
        except GeometryError as ge:
            raise StepEditRefusal(ge.code, "kernel", str(ge).split(": ", 1)[-1]) from ge
        except RadicalDomainError as rde:
            raise StepEditRefusal("EXACT_DOMAIN_EXCEEDED", "kernel", f"Giá trị căn thức vượt miền chính xác: {rde}") from rde

    timings["kernel_ms"] = round((time.perf_counter() - t_kernel) * 1000.0, 3)

    # ── Stage 4: Sync Scene3D (events, topology, formulas, formation, continuity) ──
    t_scene = time.perf_counter()
    # Build ordered object list: keep existing unaffected/recomputed ordering, retire exclusive helpers, splice new inline objs
    surviving_objs = [by_id[o["id"]] for o in all_objs if o["id"] not in set(retired_helper_ids)]
    # Insert newly created inline objects immediately before `primary_id`
    insert_pos = next((idx_o for idx_o, o in enumerate(surviving_objs) if o["id"] == primary_id), len(surviving_objs))
    for offset, new_o in enumerate(newly_created_objs):
        if not any(x["id"] == new_o["id"] for x in surviving_objs):
            surviving_objs.insert(insert_pos + offset + (offset >= built_before_main), new_o)

    before_objs_map = {o["id"]: o for o in (before_snapshot.get("objects") or ())}
    notation_renames: dict[str, str] = {}
    for oid in [*updated_ids, *recomputed_ids]:
        b_obj = before_objs_map.get(oid)
        a_obj = by_id.get(oid)
        if not b_obj or not a_obj:
            continue
        old_not = b_obj.get("notation")
        new_not = a_obj.get("notation") or a_obj.get("reference")
        if isinstance(old_not, str) and isinstance(new_not, str) and old_not.strip() and new_not.strip() and old_not != new_not:
            notation_renames[old_not] = new_not
        if b_obj.get("type") == "section":
            b_lbl = str(b_obj.get("label") or "")
            if b_lbl.startswith("Thiết diện ") and isinstance(new_not, str) and new_not.strip():
                old_lbl_tok = b_lbl.removeprefix("Thiết diện ").strip()
                if old_lbl_tok and old_lbl_tok != new_not:
                    notation_renames[old_lbl_tok] = new_not
    if notation_renames:
        for d_obj in surviving_objs:
            oid_cur = d_obj.get("id")
            if oid_cur in recomputed_ids:
                for field_name in ("notation", "label", "display_label", "reference", "role"):
                    val_str = d_obj.get(field_name)
                    if isinstance(val_str, str):
                        d_obj[field_name] = _apply_notation_renames(val_str, notation_renames)
                if isinstance(d_obj.get("formula"), dict) and isinstance(d_obj["formula"].get("text"), str):
                    d_obj["formula"]["text"] = _apply_notation_renames(d_obj["formula"]["text"], notation_renames)
            ann = d_obj.get("annotation")
            if isinstance(ann, dict):
                if isinstance(ann.get("subject_labels"), list):
                    ann["subject_labels"] = [
                        _apply_notation_renames(lbl, notation_renames) if isinstance(lbl, str) else lbl
                        for lbl in ann["subject_labels"]
                    ]
                for ann_k in ("summary", "title", "label"):
                    if isinstance(ann.get(ann_k), str):
                        ann[ann_k] = _apply_notation_renames(ann[ann_k], notation_renames)

    rebuilt_scene = copy.deepcopy(before_snapshot)
    rebuilt_scene["objects"] = surviving_objs
    scene_hooks.attach_topology(rebuilt_scene["objects"])
    scene_hooks.attach_formulas(rebuilt_scene["objects"])
    if notation_renames:
        for d_obj in rebuilt_scene["objects"]:
            if d_obj.get("id") in recomputed_ids and isinstance(d_obj.get("formula"), dict) and isinstance(d_obj["formula"].get("text"), str):
                d_obj["formula"]["text"] = _apply_notation_renames(d_obj["formula"]["text"], notation_renames)

    # Rebuild timeline events preserving step order while splicing new inline events,
    # hoisting any existing dependencies needed earlier at `primary_id`, & updating sections.
    orig_events = copy.deepcopy(before_snapshot.get("events") or [])
    new_events: list[dict[str, Any]] = []
    retired_set = set(retired_helper_ids)
    # Remove old EXTEND/STEP events for rebuilt sections if we are regenerating them
    rebuilt_sections = {oid for oid in [*updated_ids, *recomputed_ids] if by_id.get(oid, {}).get("type") == "section"}
    inserted_inline = False
    emitted_section_events: set[str] = set()
    emitted_obj_events: set[str] = set()
    primary_deps_closure: set[str] = set()
    stack_pd = list(primary_obj.get("depends") or ())
    while stack_pd:
        d_cur = stack_pd.pop()
        if d_cur in primary_deps_closure or d_cur in retired_set:
            continue
        primary_deps_closure.add(d_cur)
        if d_cur in by_id:
            stack_pd.extend(by_id[d_cur].get("depends") or ())
    hoist_ev_by_obj = {
        str(ev.get("object")): copy.deepcopy(ev)
        for ev in orig_events
        if ev.get("action") == "CREATE" and ev.get("object") in primary_deps_closure
    }

    def _sync_rebuilt_event(ev_copy: dict[str, Any]) -> dict[str, Any]:
        ev_oid = ev_copy.get("object")
        if ev_oid in updated_ids or ev_oid in recomputed_ids or ev_oid in kept_helpers:
            cur_o = next((o for o in surviving_objs if o["id"] == ev_oid), None)
            if cur_o is not None:
                ev_copy["depends"] = list(cur_o.get("depends") or ())
                if "visible_prerequisites" in ev_copy:
                    ev_copy["visible_prerequisites"] = list(cur_o.get("depends") or ())
                if notation_renames and ev_oid in recomputed_ids:
                    for ev_field in ("learner_text", "display_label", "explanation", "title", "justification_text"):
                        if isinstance(ev_copy.get(ev_field), str):
                            ev_copy[ev_field] = _apply_notation_renames(ev_copy[ev_field], notation_renames)
                if (
                    cur_o.get("type") == "quantity"
                    and cur_o.get("value") is not None
                    and not str(cur_o.get("producer") or "").startswith("goal.")
                ):
                    ev_copy["learner_text"] = f"{cur_o.get('label') or cur_o['id']} bằng {cur_o['value']}."
                elif ev_oid == primary_id and parsed_new.normalized_text:
                    ev_copy["learner_text"] = parsed_new.normalized_text
                elif (
                    (ev_oid in kept_helpers or ev_oid in updated_ids or (ev_oid in recomputed_ids and not cur_o.get("notation")))
                    and ev_copy.get("action") == "CREATE"
                    and cur_o.get("label")
                ):
                    lbl = str(cur_o["label"]).strip()
                    mid_lbl = lbl[:1].lower() + lbl[1:] if lbl[:1].isupper() and lbl[1:2].islower() else lbl
                    ev_copy["learner_text"] = f"Dựng {mid_lbl}."
                elif not ev_copy.get("learner_text"):
                    ev_copy["learner_text"] = cur_o.get("label") or ""
                if ev_oid in updated_ids or ev_oid in kept_helpers or (ev_oid in recomputed_ids and not cur_o.get("notation")):
                    ev_copy["display_label"] = cur_o.get("display_label") or cur_o.get("label") or ev_copy.get("display_label")
                    ev_copy["explanation"] = (
                        (parsed_new.normalized_text if ev_oid == primary_id and parsed_new.normalized_text else None)
                        or cur_o.get("label")
                        or ev_copy.get("explanation")
                    )
                ev_details = ev_copy.get("details")
                if isinstance(ev_details, dict):
                    if "toa_do" in ev_details and "xyz" in cur_o:
                        ev_details["toa_do"] = list(cur_o["xyz"])
                    if "label" in ev_details and (cur_o.get("notation") or cur_o.get("label")):
                        ev_details["label"] = cur_o.get("notation") or cur_o.get("label")
                    ev_val = ev_details.get("value")
                    if isinstance(ev_val, dict):
                        for vk in ("point", "normal", "direction"):
                            if vk in ev_val and isinstance(cur_o.get(vk), list):
                                ev_val[vk] = list(cur_o[vk])
        return ev_copy

    def _announce(new_o: dict[str, Any]) -> None:
        new_events.append({
            "step_index": len(new_events),
            "action": "CREATE",
            "object": new_o["id"],
            "depends": list(new_o.get("depends") or ()),
            "explanation": new_o.get("label") or f"Dựng {new_o.get('notation') or new_o['id']}.",
            "display_label": new_o.get("label") or new_o["id"],
            "semantic_kind": "GEOMETRY_CONSTRUCTION",
            "details": {},
            "learner_text": new_o.get("label") or f"Dựng {new_o.get('notation') or new_o['id']}.",
        })
        emitted_obj_events.add(new_o["id"])

    for ev in orig_events:
        ev_obj_id = ev.get("object")
        if ev_obj_id in retired_set:
            continue
        if ev.get("action") == "CREATE" and ev_obj_id in emitted_obj_events:
            continue
        if ev_obj_id in rebuilt_sections:
            if ev_obj_id not in emitted_section_events:
                emitted_section_events.add(ev_obj_id)
                sec_o = next(o for o in surviving_objs if o["id"] == ev_obj_id)
                for edge_idx, _st in enumerate(sec_o.get("steps") or ()):
                    edge_ev = {
                        "step_index": len(new_events),
                        "action": "EXTEND",
                        "object": ev_obj_id,
                        "depends": list(sec_o.get("depends") or ()),
                        "explanation": f"Nối cạnh thiết diện thứ {edge_idx + 1}.",
                        "display_label": f"Cạnh thiết diện {edge_idx + 1}",
                        "semantic_kind": "GEOMETRY_CONSTRUCTION",
                        "details": {"canh": edge_idx},
                        "learner_text": f"Nối cạnh thiết diện thứ {edge_idx + 1}.",
                    }
                    edge_ev["learner_text"] = scene_hooks.cau_canh_thiet_dien(edge_ev, sec_o, by_id)
                    edge_title = scene_hooks.nhan_canh_thiet_dien(edge_ev, sec_o, by_id)
                    if edge_title:
                        edge_ev["display_label"] = edge_title
                    new_events.append(edge_ev)
                new_events.append({
                    "step_index": len(new_events),
                    "action": "STEP",
                    "object": ev_obj_id,
                    "depends": list(sec_o.get("depends") or ()),
                    "explanation": sec_o.get("label") or "Thiết diện khép kín.",
                    "display_label": sec_o.get("label") or "Thiết diện",
                    "semantic_kind": "GEOMETRY_CONSTRUCTION",
                    "details": {},
                    "learner_text": scene_hooks.cau_thiet_dien(sec_o, by_id),
                })
            continue

        ev_objs_list = ev.get("objects") or ()
        if (ev_obj_id == primary_id or primary_id in ev_objs_list) and not inserted_inline:
            inserted_inline = True
            for dep_oid in graph["topo_order"]:
                if dep_oid in primary_deps_closure and dep_oid not in emitted_obj_events and dep_oid in hoist_ev_by_obj:
                    h_ev = _sync_rebuilt_event(copy.deepcopy(hoist_ev_by_obj[dep_oid]))
                    new_events.append(h_ev)
                    emitted_obj_events.add(dep_oid)
            if ev_objs_list:  # this step lists what it draws, so what the edit adds to it is drawn with it
                new_ids = [o["id"] for o in newly_created_objs]
                ev = {**ev, "objects": [*new_ids[:built_before_main], *ev_objs_list, *new_ids[built_before_main:]]}
                emitted_obj_events.update(new_ids)
            for new_o in newly_created_objs[:built_before_main]:
                if new_o["id"] not in emitted_obj_events:
                    _announce(new_o)
        ev_copy = _sync_rebuilt_event(copy.deepcopy(ev))
        if ev.get("action") == "CREATE" and ev_obj_id:
            emitted_obj_events.add(str(ev_obj_id))
        new_events.append(ev_copy)
        if ev_obj_id == primary_id or primary_id in ev_objs_list:
            for new_o in newly_created_objs[built_before_main:]:
                if new_o["id"] not in emitted_obj_events:
                    _announce(new_o)

    for new_o in newly_created_objs:
        if not inserted_inline and new_o["id"] not in emitted_obj_events:
            _announce(new_o)

    for idx_e, ev in enumerate(new_events):
        ev["step_index"] = idx_e
    rebuilt_scene["events"] = new_events
    rebuilt_scene["formation"] = scene_hooks.build_formation(
        surviving_objs,
        new_events,
        rebuilt_scene.get("free_objects") or [],
    )
    with _m.using(metric):
        _refresh_carried_marks(rebuilt_scene, mem, {*updated_ids, *recomputed_ids, *retired_helper_ids}, before_snapshot)
    enrich_construction_continuity(rebuilt_scene)
    timings["scene3d_build_ms"] = round((time.perf_counter() - t_scene) * 1000.0, 3)

    # ── Stage 5: Exact Geometry Verification (§8) ─────────────────────────────
    t_val = time.perf_counter()
    bisector_arg = None
    if "expected_bisector" in locals() and expected_bisector is not None:
        bisector_arg = expected_bisector
    elif any(c.op == "perpendicular_bisector_plane" for c in parsed_new.clauses):
        pl_deps = primary_obj.get("depends") or ()
        mid_cand = next((d for d in pl_deps if by_id.get(d, {}).get("type") == "point3"), None)
        ln_cand = next((d for d in pl_deps if by_id.get(d, {}).get("type") == "line3"), None)
        if mid_cand and ln_cand and len(by_id[ln_cand].get("depends") or ()) == 2:
            a0, b0 = by_id[ln_cand]["depends"]
            bisector_arg = (mid_cand, a0, b0, primary_id)

    all_changed = [*[o["id"] for o in newly_created_objs], *updated_ids, *recomputed_ids]
    val_res = verify_rebuilt_geometry(
        rebuilt_scene,
        before_scene=before_snapshot,
        edited_intent=parsed_new,
        created_or_updated_ids=all_changed,
        expected_perpendicular_bisector_for=bisector_arg,
    )
    computed_equiv = _compute_geometric_equivalence(
        before_snapshot,
        rebuilt_scene,
        primary_ids=resolved_target_ids,
        metric=metric,
    )
    val_res["change_classification"] = computed_equiv["change_classification"]
    timings["validation_ms"] = round((time.perf_counter() - t_val) * 1000.0, 3)
    timings["total_ms"] = round((time.perf_counter() - t_start) * 1000.0, 3)

    if any(_is_redacted_measurement(obj) for obj in before_objs_map.values()):
        rebuilt_scene = scene_hooks.project_student_scene(rebuilt_scene)
    after_objs_map = {obj["id"]: obj for obj in rebuilt_scene["objects"]}
    after_digest = _scene_digest(rebuilt_scene)
    changed_objects: dict[str, dict[str, Any]] = {}
    if not computed_equiv["geometrically_equivalent"]:
        mutated_id_set = set(computed_equiv.get("mutated_downstream_ids") or ()) | set(resolved_target_ids)
        for oid in all_changed:
            if oid not in mutated_id_set and any(o["id"] == oid for o in newly_created_objs):
                pass
            elif oid not in mutated_id_set:
                continue
            after_o = after_objs_map.get(oid)
            before_o = before_objs_map.get(oid)
            if after_o is None:
                continue
            changed_objects[oid] = {
                "before": {
                    k: before_o.get(k)
                    for k in ("xyz", "point", "normal", "direction", "polygon", "anchor", "radius_sq", "value", "depends")
                    if before_o and k in before_o
                } if before_o else None,
                "after": {
                    k: after_o.get(k)
                    for k in ("xyz", "point", "normal", "direction", "polygon", "anchor", "radius_sq", "value", "depends")
                    if k in after_o
                },
            }

    next_overrides = dict(existing_overrides)
    for mid in computed_equiv.get("mutated_downstream_ids") or ():
        next_overrides.pop(mid, None)
    if notation_renames:
        for did in recomputed_ids:
            if did in next_overrides and isinstance(next_overrides[did], str):
                next_overrides[did] = _apply_notation_renames(next_overrides[did], notation_renames)
    next_overrides[primary_id] = parsed_new.normalized_text

    return {
        "status": "committed",
        "mode": "FULL_TOPOLOGICAL_REBUILD" if force_full_rebuild else "PARTIAL_TOPOLOGICAL_REBUILD",
        "equivalence_info": computed_equiv,
        "scene3d": rebuilt_scene,
        "step_overrides": next_overrides,
        "normalized_intent": parsed_new.to_dict(),
        "registry_operations": list(parsed_new.registry_operations),
        "dependency_summary": {
            "edited_target_ids": resolved_target_ids,
            "created_ids": [o["id"] for o in newly_created_objs],
            "reused_ids": list(dict.fromkeys(reused_ids)),
            "retired_ids": retired_helper_ids,
            "recomputed_ids": recomputed_ids,
            "skipped_unaffected_ids": [] if force_full_rebuild else unaffected_ids,
            "cycle_detected": False,
        },
        "validation_result": val_res,
        "before_after_diff": {
            "changed": not computed_equiv["geometrically_equivalent"],
            "changed_objects": changed_objects,
        },
        "before_scene_digest": before_digest,
        "after_scene_digest": after_digest,
        "stage_timings_ms": timings,
        "primary_target_id": primary_id,
    }
