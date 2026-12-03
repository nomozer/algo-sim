# -*- coding: utf-8 -*-
"""Deterministic local lowering for standalone curved solids and hosted polyhedral spheres (`local-curved-sphere-lowering/2`).

Session-1-owned companion to `local_geometry_parser.py` (never modifies Session 2's `local_geometry_parser.py`
or `registry.py`). Strictly rule-based and fail-closed:
- Zero AI/network calls, zero hardcoded case IDs/coordinates/answers.
- Every emitted `quote` is an exact substring of `problem_text` verified by `parse_typed_fact_next_v2`.
- Complex curved wording (`thiết diện`, `đường sinh`, `góc`, unnamed standalone solids, extra hypotheses) returns
  `None` so `local-first` escalates cleanly to Gemini or fails closed without guessing.
"""
from __future__ import annotations

from copy import deepcopy
import re
import time
from typing import Any

from .local_geometry_parser import (
    CLAUSE_BENIGN_DISCOURSE,
    CLAUSE_MAPPED_FACT,
    CLAUSE_MAPPED_GOAL,
    LOCAL_GEOMETRY_PARSER_VERSION,
    LOCAL_PARSE_AMBIGUOUS,
    LOCAL_PARSE_COMPLETE,
    LOCAL_PARSE_PARTIAL,
    LOCAL_PARSE_UNSUPPORTED,
    LocalParseResult,
    SourceCoverageReport,
    parse_geometry_problem_locally,
)
from ..simulation.geometry_functions.typed_fact_next import (
    TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
    parse_typed_fact_next_v2,
)

from app.ai.local_slm_runtime import resolve_p3_expansion_enabled

LOCAL_CURVED_SPHERE_LOWERING_VERSION = "local-curved-sphere-lowering/3"

_DIM_TOKEN_RE = (
    r"(?:\d+(?:[.,]\d+)?\s*a(?:\s*√\s*\d+)?(?:/\d+)?|"
    r"a\s*√\s*\d+(?:/\d+)?|"
    r"\d*\s*√\s*\d+\s*a(?:/\d+)?|"
    r"\d+(?:[.,]\d+)?(?:\s*√\s*\d+)?(?:/\d+)?)"
)

_CURVED_BAILOUT_P2_RE = re.compile(
    r"(?:ngoại\s+tiếp|nội\s+tiếp|thiết\s+diện|mặt\s+phẳng|đường\s+sinh|đường\s+kính|"
    r"góc\s+giữa|góc\s+ở\s+đỉnh|song\s+song|vuông\s+góc|trung\s+điểm|trọng\s+tâm|"
    r"cắt\s+bởi|tỉ\s+số|tỷ\s+số|phần\s+còn\s+lại|quay\s+quanh|nón\s+cụt|chứng\s+minh|"
    r"\bnếu\b|\bkhi\s+đó\b|\bgiả\s+sử\b)",
    re.IGNORECASE,
)

_CURVED_BAILOUT_P3_RE = re.compile(
    r"(?:ngoại\s+tiếp|nội\s+tiếp|đường\s+sinh|đường\s+kính|"
    r"góc\s+giữa|góc\s+ở\s+đỉnh|quay\s+quanh|chứng\s+minh|"
    r"\bnếu\b|\bkhi\s+đó\b|\bgiả\s+sử\b|\belip\b|\bellipse\b|"
    r"không\s+song\s+song|không\s+vuông\s+góc|không\s+qua\s+trục)",
    re.IGNORECASE,
)

_STANDALONE_CURVED_DECL_RE = re.compile(
    r"^\s*(?:(?:Cho|Xét|Một)\s+)?"
    r"(?P<noun>(?:hình|khối)\s+nón|(?:hình|khối)\s+trụ|(?:mặt|khối)\s+cầu)\s+"
    r"(?P<not>\([A-Z][0-9]*'*\)|[A-Z]\.[A-Z]'?)",
    re.IGNORECASE,
)

_RADIUS_CLAUSE_RE = re.compile(
    rf"(?:bán\s+kính(?:\s+đáy)?(?:\s+của\s+(?:hình|khối|mặt)\s+(?:nón|trụ|cầu))?(?:\s+(?:[Rr]\s*)?(?:là|bằng|=)|(?:\s+[Rr]\s*=))|(?<![A-Za-zÀ-ỹ])[Rr]\s*=)\s*(?P<val>{_DIM_TOKEN_RE})",
    re.IGNORECASE,
)

_HEIGHT_CLAUSE_RE = re.compile(
    rf"(?:(?:chiều\s+cao|đường\s+cao)(?:\s+của\s+(?:hình|khối)\s+(?:nón|trụ))?(?:\s+(?:[A-Z][0-9]*'*[A-Z][0-9]*'*|h))?\s*(?:là|bằng|=)|(?<![A-Za-zÀ-ỹ])h\s*=)\s*(?P<val>{_DIM_TOKEN_RE})",
    re.IGNORECASE,
)

_CYL_CENTERS_RE = re.compile(
    r"(?:có\s+)?tâm(?:\s+của)?\s+hai\s+đáy\s+(?:lần\s+lượt\s+)?là\s+(?P<c1>[A-Z][0-9]*'*)\s+và\s+(?P<c2>[A-Z][0-9]*'*)",
    re.IGNORECASE,
)

_CONE_APEX_CENTER_RE = re.compile(
    r"đỉnh\s+(?P<ap>[A-Z][0-9]*'*)(?:\s*,)?\s+tâm\s+đáy\s+(?P<c>[A-Z][0-9]*'*)",
    re.IGNORECASE,
)

_SPHERE_CENTER_RE = re.compile(
    r"(?:có\s+)?tâm\s+(?P<c>[A-Z][0-9]*'*)",
    re.IGNORECASE,
)

_STANDALONE_GOAL_RE = re.compile(
    r"(?P<quote>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+[^.?!]+)",
    re.IGNORECASE,
)

_AXIAL_SECTION_RE = re.compile(
    r"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ω]+)\)\s+(?:đi\s+)?qua\s+trục(?:\s+của\s+(?:hình|khối)\s+(?:nón|trụ))?\s+cắt\s+(?:hình|khối)\s+(?:trụ|nón)(?:\s+theo\s+(?:một\s+)?(?:hình\s+chữ\s+nhật|hình\s+vuông|tam\s+giác[^.?!]*))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CONE_RATIO_SECTION_RE = re.compile(
    r"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ω]+)\)\s+(?:đi\s+)?qua\s+trung\s+điểm(?:\s+của)?\s+đường\s+cao\s+[A-Z0-9']+\s+và\s+song\s+song\s+với\s+đáy\s+cắt\s+(?:hình|khối)\s+(?:nón|trụ)\s+theo\s+một\s+đường\s+tròn\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CURVED_PAR_DIST_SECTION_RE = re.compile(
    rf"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ω]+)\)\s+song\s+song\s+với\s+đáy\s+và\s+cách\s+đáy\s+một\s+khoảng(?:\s+(?:là|bằng|=))?\s*(?P<dist>{_DIM_TOKEN_RE})\s+cắt\s+(?:hình|khối)\s+(?:nón|trụ)\s+theo\s+một\s+đường\s+tròn\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_SPHERE_DIST_SECTION_RE = re.compile(
    rf"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ω]+)\)\s+cách\s+tâm\s+(?P<cpt>[A-Z][0-9]*'*)\s+một\s+khoảng(?:\s+(?:là|bằng|=))?\s*(?P<dist>{_DIM_TOKEN_RE})\s+cắt\s+(?:mặt|khối)\s+cầu\s+theo\s+một\s+đường\s+tròn\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_SPHERE_CENTER_SECTION_RE = re.compile(
    r"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ω]+)\)\s+(?:đi\s+)?qua\s+tâm\s+(?P<cpt>[A-Z][0-9]*'*)\s+cắt\s+(?:mặt|khối)\s+cầu\s+theo\s+một\s+đường\s+tròn\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CONE_SPLIT_SUBSOLID_RE = re.compile(
    r"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ω]+)\)\s+chia\s+(?:hình|khối)\s+nón\s+thành\s+(?:một\s+)?khối\s+nón\s+nhỏ\s+đỉnh\s+(?P<ap>[A-Z][0-9]*'*)\s+và\s+(?:một\s+)?khối\s+nón\s+cụt\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_TANGENT_SPHERE_NAMED_RE = re.compile(
    r"(?P<decl>Gọi\s+(?P<snot>\([A-Z][0-9]*'*\))\s+là\s+(?:mặt\s+cầu|khối\s+cầu)\s+tâm\s+(?P<center>[A-Z][0-9]*'*)\s+"
    r"tiếp\s+xúc\s+với\s+(?:mặt\s+phẳng\s+|mp\s*)?\((?P<plane>[A-Z0-9']{3,6})\)\s+tại\s+(?:điểm\s+)?(?P<contact>[A-Z][0-9]*'*))\s*[.?!]\s+"
    r"(?P<goal>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+bán\s+kính\s+(?:của\s+)?(?:mặt\s+cầu|khối\s+cầu)\s+(?P=snot))\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_HOSTED_SPHERE_INLINE_RE = re.compile(
    r"(?P<goal>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+"
    r"(?P<qword>bán\s+kính|diện\s+tích(?:\s+xung\s+quanh|\s+toàn\s+phần)?|thể\s+tích)\s+"
    r"(?:của\s+)?(?P<snoun>mặt\s+cầu|khối\s+cầu)\s+(?P<rel>ngoại\s+tiếp|nội\s+tiếp)\s+"
    r"(?:(?:hình|khối)\s+)?(?:chóp(?:\s+tứ\s+giác\s+đều|\s+tam\s+giác\s+đều|\s+lục\s+giác\s+đều)?|"
    r"tứ\s+diện(?:\s+đều)?|lăng\s+trụ(?:\s+đứng|\s+tam\s+giác\s+đều|\s+lục\s+giác\s+đều|\s+đều)?|"
    r"hộp(?:\s+chữ\s+nhật)?|lập\s+phương)\s+"
    r"(?P<host>[A-Z][A-Za-z0-9'.]+))\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_HOSTED_SPHERE_NAMED_RE = re.compile(
    r"(?P<decl>Gọi\s+(?P<snot>\([A-Z][0-9]*'*\))\s+là\s+(?:mặt\s+cầu|khối\s+cầu)\s+"
    r"(?P<rel>ngoại\s+tiếp|nội\s+tiếp)\s+[^.?!]*?(?P<host>[A-Z][A-Za-z0-9'.]+))\s*[.?!]\s+"
    r"(?P<goal>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+"
    r"(?P<qword>bán\s+kính|diện\s+tích(?:\s+xung\s+quanh|\s+toàn\s+phần)?|thể\s+tích)\s+"
    r"(?:của\s+)?(?:mặt\s+cầu|khối\s+cầu)\s+(?P=snot))\s*[.?!]?\s*$",
    re.IGNORECASE,
)


def _compact_dim(raw: str) -> str:
    return re.sub(r"\s+", "", raw.strip())


def _make_clause(index: int, text: str, classification: str, full_text: str) -> dict[str, Any]:
    pos = full_text.find(text) if text else 0
    start = pos if pos >= 0 else 0
    return {
        "index": index,
        "start": start,
        "end": start + len(text),
        "text": text,
        "classification": classification,
        "notes": [],
    }


def _coverage_report(fact_count: int, goal_count: int, clauses: list[dict[str, Any]]) -> SourceCoverageReport:
    normalized_clauses = [
        {
            "index": c.get("index", i),
            "start": c.get("start", 0),
            "end": c.get("end", len(str(c.get("text") or ""))),
            "text": c.get("text", ""),
            "classification": c.get("classification", CLAUSE_BENIGN_DISCOURSE),
            "notes": list(c.get("notes") or ()),
        }
        for i, c in enumerate(clauses)
    ]
    return SourceCoverageReport(
        total_clauses=len(normalized_clauses),
        mapped_fact_clauses=fact_count,
        mapped_goal_clauses=goal_count,
        benign_discourse_clauses=sum(1 for c in normalized_clauses if c.get("classification") == CLAUSE_BENIGN_DISCOURSE),
        unparsed_fact_candidates=(),
        unparsed_goal_candidates=(),
        unresolved_references=(),
        clauses=tuple(normalized_clauses),
        coverage_complete=True,
    )


def _goal_kind_from_phrase(goal_text: str, solid_type: str) -> str | None:
    low = goal_text.lower()
    if "bán kính" in low:
        return "radius"
    if "xung quanh" in low:
        return "lateral_area"
    if "diện tích toàn phần" in low:
        return "area"
    if "diện tích" in low:
        # Leave unqualified cone/cylinder area as "area" so Source Gate refuses PREDICATE_NOT_IN_QUOTE fail-closed.
        return "area"
    if "thể tích" in low:
        return "volume"
    return None


_STANDALONE_NOUN_TYPE: tuple[tuple[str, str], ...] = (
    ("nón", "cone"),
    ("trụ", "cylinder"),
)


def _split_curved_sentences(text: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"(?<=[.?!])\s+", (text or "").strip()) if s and s.strip()]
    return parts if parts else ([text.strip()] if (text or "").strip() else [])


def _try_lower_standalone_curved_p3(problem_text: str, t0: float) -> LocalParseResult | None:
    text = (problem_text or "").strip()
    if not text or _CURVED_BAILOUT_P3_RE.search(text):
        return None
    sents = _split_curved_sentences(text)
    if not sents:
        return None
    s0_raw = sents[0]
    if re.search(r"nón\s+cụt", s0_raw, re.IGNORECASE):
        return None

    m_decl = _STANDALONE_CURVED_DECL_RE.match(s0_raw)
    if not m_decl:
        return None
    noun = m_decl.group("noun").lower()
    stype = next((solid_t for kw, solid_t in _STANDALONE_NOUN_TYPE if kw in noun), "sphere")
    notation = m_decl.group("not").strip()

    # Handle single-sentence stems where goal follows in the same sentence ("... Tính thể tích ...").
    m_inline_goal = _STANDALONE_GOAL_RE.search(s0_raw)
    if len(sents) == 1:
        if not m_inline_goal or m_inline_goal.start() <= m_decl.end():
            return None
        stem_slice = s0_raw[: m_inline_goal.start()].strip()
        stem_quote = stem_slice.rstrip(".,;: ")
        goal_sents = [m_inline_goal.group("quote").strip()]
        mid_sents: list[str] = []
    else:
        if m_inline_goal and m_inline_goal.start() <= m_decl.end():
            return None
        if m_inline_goal:
            stem_quote = s0_raw[: m_inline_goal.start()].strip().rstrip(".,;: ")
            goal_sents = [m_inline_goal.group("quote").strip(), *sents[1:]]
            mid_sents = []
        else:
            stem_quote = s0_raw
            mid_sents = sents[1:-1]
            goal_sents = [sents[-1]]
            # Consume trailing consecutive goal sentences cleanly.
            while mid_sents and _STANDALONE_GOAL_RE.match(mid_sents[-1]):
                goal_sents.insert(0, mid_sents.pop())

    if not stem_quote or stem_quote not in problem_text:
        return None

    radii = list(_RADIUS_CLAUSE_RE.finditer(stem_quote))
    heights = list(_HEIGHT_CLAUSE_RE.finditer(stem_quote))
    if len(radii) > 1 or len(heights) > 1:
        return None
    if stype == "sphere" and heights:
        return None

    center_pt: str | None = None
    apex_or_top: str | None = None
    extra_masks: list[tuple[int, int]] = []
    if stype == "cylinder":
        m_cc = _CYL_CENTERS_RE.search(stem_quote[m_decl.end():])
        if m_cc:
            center_pt = m_cc.group("c1").strip()
            apex_or_top = m_cc.group("c2").strip()
            extra_masks.append((m_decl.end() + m_cc.start(), m_decl.end() + m_cc.end()))
    elif stype == "cone":
        m_ac = _CONE_APEX_CENTER_RE.search(stem_quote[m_decl.end():])
        if m_ac:
            apex_or_top = m_ac.group("ap").strip()
            center_pt = m_ac.group("c").strip()
            extra_masks.append((m_decl.end() + m_ac.start(), m_decl.end() + m_ac.end()))
    else:
        m_sc = _SPHERE_CENTER_RE.search(stem_quote[m_decl.end():])
        if m_sc:
            center_pt = m_sc.group("c").strip()
            extra_masks.append((m_decl.end() + m_sc.start(), m_decl.end() + m_sc.end()))

    mask = [True] * len(stem_quote)
    for i in range(0, min(len(stem_quote), m_decl.end())):
        mask[i] = False
    for ms, me in (*((r.start(), r.end()) for r in radii), *((h.start(), h.end()) for h in heights), *extra_masks):
        for i in range(ms, min(len(stem_quote), me)):
            mask[i] = False
    residual = "".join(ch for i, ch in enumerate(stem_quote) if mask[i])
    residual_clean = re.sub(r"\b(?:có|và|với|biết|là)\b", "", residual, flags=re.IGNORECASE)
    if re.search(r"[0-9A-Za-zÀ-ỹ]", residual_clean):
        return None

    r_val = _compact_dim(radii[0].group("val")) if radii else None
    h_val = _compact_dim(heights[0].group("val")) if heights else None
    dim_tokens = [v for v in (r_val, h_val) if v]

    solid_spec: dict[str, Any] = {
        "solid_id": "s1",
        "solid_type": stype,
        "notation": notation,
        "quote": stem_quote,
    }
    if center_pt:
        solid_spec["center"] = center_pt
    if apex_or_top:
        solid_spec["apex_or_top"] = apex_or_top
    if r_val is not None:
        solid_spec["radius"] = r_val
    if h_val is not None:
        solid_spec["height"] = h_val

    derived_sections: list[dict[str, Any]] = []
    sim_goals: list[dict[str, Any]] = [
        {
            "goal_id": "sg1",
            "kind": "construct_object",
            "target_solid_id": "s1",
            "quote": stem_quote,
        }
    ]
    clause_records: list[dict[str, Any]] = [_make_clause(0, stem_quote, CLAUSE_MAPPED_FACT, problem_text)]
    has_subsolid = False

    for ms_idx, ms_txt in enumerate(mid_sents):
        sq = ms_txt.strip()
        if not sq or sq not in problem_text:
            return None
        if re.search(r"nón\s+cụt", sq, re.IGNORECASE) and not _CONE_SPLIT_SUBSOLID_RE.match(sq):
            return None
        m_ax = _AXIAL_SECTION_RE.match(sq) if stype in ("cylinder", "cone") else None
        m_cr = _CONE_RATIO_SECTION_RE.match(sq) if stype in ("cone", "cylinder") else None
        m_cd = _CURVED_PAR_DIST_SECTION_RE.match(sq) if stype in ("cone", "cylinder") else None
        m_sd = _SPHERE_DIST_SECTION_RE.match(sq) if stype == "sphere" else None
        m_sc2 = _SPHERE_CENTER_SECTION_RE.match(sq) if stype == "sphere" else None
        m_sp = _CONE_SPLIT_SUBSOLID_RE.match(sq) if (stype == "cone" and derived_sections and not has_subsolid) else None
        if m_ax:
            derived_sections.append(
                {
                    "section_id": "td",
                    "plane_name": m_ax.group("pname").strip(),
                    "target_solid_id": "s1",
                    "plane_kind": "axial_section",
                    "section_shape": "polygon",
                    "quote": sq,
                }
            )
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_cr:
            derived_sections.append(
                {
                    "section_id": "td",
                    "plane_name": m_cr.group("pname").strip(),
                    "target_solid_id": "s1",
                    "plane_kind": "parallel_to_base_at_ratio",
                    "ratio_from_apex": "1/2",
                    "section_shape": "circle",
                    "quote": sq,
                }
            )
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_cd:
            d_val = _compact_dim(m_cd.group("dist"))
            dim_tokens.append(d_val)
            derived_sections.append(
                {
                    "section_id": "td",
                    "plane_name": m_cd.group("pname").strip(),
                    "target_solid_id": "s1",
                    "plane_kind": "parallel_to_base_at_distance",
                    "distance_from_base": d_val,
                    "section_shape": "circle",
                    "quote": sq,
                }
            )
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_sd:
            d_val = _compact_dim(m_sd.group("dist"))
            dim_tokens.append(d_val)
            derived_sections.append(
                {
                    "section_id": "td",
                    "plane_name": m_sd.group("pname").strip(),
                    "target_solid_id": "s1",
                    "plane_kind": "at_distance_from_center",
                    "distance_from_center": d_val,
                    "section_shape": "circle",
                    "quote": sq,
                }
            )
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_sc2:
            derived_sections.append(
                {
                    "section_id": "td",
                    "plane_name": m_sc2.group("pname").strip(),
                    "target_solid_id": "s1",
                    "plane_kind": "through_center",
                    "section_shape": "circle",
                    "quote": sq,
                }
            )
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_sp:
            sim_goals.append(
                {
                    "goal_id": f"sg{len(sim_goals) + 1}",
                    "kind": "construct_derived_solid",
                    "derived_solid_id": "kn",
                    "parent_solid_id": "s1",
                    "target_section_id": derived_sections[-1]["section_id"],
                    "apex_ref": m_sp.group("ap").strip(),
                    "quote": sq,
                }
            )
            has_subsolid = True
        else:
            return None
        clause_records.append(_make_clause(len(clause_records), sq, CLAUSE_MAPPED_FACT, problem_text))

    if any(re.search(r"nón\s+cụt", gs, re.IGNORECASE) for gs in goal_sents) and not has_subsolid:
        return None

    math_goals: list[dict[str, Any]] = []
    for gs_raw in goal_sents:
        gs = gs_raw.strip()
        if not gs or gs not in problem_text:
            return None
        if not _STANDALONE_GOAL_RE.match(gs):
            return None
        sub_quotes = [gs]
        # Split compound goals like "Tính diện tích mặt cầu (S) và thể tích khối cầu (S)."
        if re.search(r"\bvà\b", gs, re.IGNORECASE) and not re.search(r"t[ỉỷ]\s+số", gs, re.IGNORECASE):
            cand_subs = [p.strip() for p in re.split(r"\s+\bvà\b\s+", gs, flags=re.IGNORECASE) if p.strip()]
            if len(cand_subs) >= 2 and all(sub in problem_text for sub in cand_subs):
                gtypes_check = [
                    (_goal_kind_from_phrase(sub, stype) or ("section" if "thiết diện" in sub.lower() else None))
                    for sub in cand_subs
                ]
                if all(g is not None for g in gtypes_check):
                    sub_quotes = cand_subs
        for sq in sub_quotes:
            sq_clean = sq.rstrip(".,;: ") if len(sub_quotes) == 1 and sq == gs else sq
            if sq_clean not in problem_text:
                sq_clean = sq
            sq_low = sq_clean.lower()
            gid = f"q{len(math_goals) + 1}"
            if re.search(r"t[ỉỷ]\s+số\s+thể\s+tích", sq_low) and has_subsolid:
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "volume_ratio",
                        "numerator_solid_id": "kn",
                        "denominator_solid_id": "s1",
                        "quote": sq_clean,
                    }
                )
            elif "thể tích phần còn lại" in sq_low and has_subsolid:
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "residual_volume",
                        "parent_solid_id": "s1",
                        "cut_solid_id": "kn",
                        "quote": sq_clean,
                    }
                )
            elif "thiết diện" in sq_low and derived_sections:
                sec_id = derived_sections[-1]["section_id"]
                gtype = _goal_kind_from_phrase(sq_clean, stype)
                if gtype not in ("area", "radius"):
                    return None
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "measurement",
                        "goal_type": gtype,
                        "target": {"section_id": sec_id},
                        "solid_id": "s1",
                        "quote": sq_clean,
                    }
                )
            else:
                gtype = _goal_kind_from_phrase(sq_clean, stype)
                if gtype is None:
                    return None
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "measurement",
                        "goal_type": gtype,
                        "target": {"solid": "s1"},
                        "solid_id": "s1",
                        "quote": sq_clean,
                    }
                )
        clause_records.append(_make_clause(len(clause_records), gs.rstrip(".,;: "), CLAUSE_MAPPED_GOAL, problem_text))

    if not math_goals:
        return None

    length_unit = "a" if any("a" in v for v in dim_tokens) else "1"
    payload = {
        "schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": [solid_spec],
        "premises": [],
        "relations": [],
        "derived_sections": derived_sections,
        "simulation_goals": sim_goals,
        "math_goals": math_goals,
    }
    try:
        contract = parse_typed_fact_next_v2(payload)
    except TypedFactNextValidationError:
        return None
    missing_dims = (r_val is None) or (stype != "sphere" and h_val is None)
    return LocalParseResult(
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
        status=LOCAL_PARSE_AMBIGUOUS if missing_dims else LOCAL_PARSE_COMPLETE,
        payload=payload,
        parsed_contract=contract,
        ast={
            "lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION,
            "family": stype,
            "notation": notation,
            "sections_count": len(derived_sections),
            "goals_count": len(math_goals),
        },
        source_coverage=_coverage_report(len(mid_sents) + 1, len(goal_sents), clause_records),
        reason_code="MISSING_DIMENSION" if missing_dims else None,
        fallback_reason=None,
        parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
    )


def _try_lower_standalone_curved(problem_text: str, t0: float) -> LocalParseResult | None:
    if resolve_p3_expansion_enabled():
        return _try_lower_standalone_curved_p3(problem_text, t0)
    text = (problem_text or "").strip()
    if not text or _CURVED_BAILOUT_P2_RE.search(text):
        return None
    m_decl = _STANDALONE_CURVED_DECL_RE.match(text)
    if not m_decl:
        return None

    m_goal = _STANDALONE_GOAL_RE.search(text)
    if not m_goal or m_goal.start() <= m_decl.end():
        return None

    stem_slice = text[: m_goal.start()].strip()
    stem_quote = stem_slice.rstrip(".,;: ")
    goal_quote = m_goal.group("quote").strip().rstrip(".,;: ")
    if not stem_quote or stem_quote not in text or not goal_quote or goal_quote not in text:
        return None

    noun = m_decl.group("noun").lower()
    stype = next((solid_t for kw, solid_t in _STANDALONE_NOUN_TYPE if kw in noun), "sphere")
    notation = m_decl.group("not").strip()

    radii = list(_RADIUS_CLAUSE_RE.finditer(stem_quote))
    heights = list(_HEIGHT_CLAUSE_RE.finditer(stem_quote))
    if len(radii) > 1 or len(heights) > 1:
        return None
    if stype == "sphere" and heights:
        return None

    # Ensure zero unparsed fact clauses remain in the stem after removing the header, radius, and height clauses.
    remainder = stem_quote[m_decl.end() :]
    for m_dim in (*radii, *heights):
        s_rel = m_dim.start() - m_decl.end()
        e_rel = m_dim.end() - m_decl.end()
        if s_rel >= 0 and e_rel <= len(remainder):
            pass
    # Clean via offset mask relative to stem_quote
    mask = [True] * len(stem_quote)
    for i in range(0, min(len(stem_quote), m_decl.end())):
        mask[i] = False
    for m_dim in (*radii, *heights):
        for i in range(m_dim.start(), m_dim.end()):
            mask[i] = False
    residual = "".join(ch for i, ch in enumerate(stem_quote) if mask[i])
    residual_clean = re.sub(r"\b(?:có|và|với|biết|là)\b", "", residual, flags=re.IGNORECASE)
    if re.search(r"[0-9A-Za-zÀ-ỹ]", residual_clean):
        return None

    r_val = _compact_dim(radii[0].group("val")) if radii else None
    h_val = _compact_dim(heights[0].group("val")) if heights else None
    gtype = _goal_kind_from_phrase(goal_quote, stype)
    if gtype is None:
        return None

    dim_tokens = [v for v in (r_val, h_val) if v]
    length_unit = "a" if any("a" in v for v in dim_tokens) else "1"
    solid_spec: dict[str, Any] = {
        "solid_id": "s1",
        "solid_type": stype,
        "notation": notation,
        "quote": stem_quote,
    }
    if r_val is not None:
        solid_spec["radius"] = r_val
    if h_val is not None:
        solid_spec["height"] = h_val

    payload = {
        "schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": [solid_spec],
        "premises": [],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [
            {
                "goal_id": "sg1",
                "kind": "construct_object",
                "target_solid_id": "s1",
                "quote": stem_quote,
            }
        ],
        "math_goals": [
            {
                "goal_id": "q1",
                "kind": "measurement",
                "goal_type": gtype,
                "solid_id": "s1",
                "target": {"solid": "s1"},
                "quote": goal_quote,
            }
        ],
    }
    try:
        contract = parse_typed_fact_next_v2(payload)
    except TypedFactNextValidationError:
        return None
    missing_dims = (r_val is None) or (stype != "sphere" and h_val is None)
    return LocalParseResult(
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
        status=LOCAL_PARSE_AMBIGUOUS if missing_dims else LOCAL_PARSE_COMPLETE,
        payload=payload,
        parsed_contract=contract,
        ast={"lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION, "family": stype, "notation": notation},
        source_coverage=_coverage_report(
            1,
            1,
            [
                _make_clause(0, stem_quote, CLAUSE_MAPPED_FACT, problem_text),
                _make_clause(1, goal_quote, CLAUSE_MAPPED_GOAL, problem_text),
            ],
        ),
        reason_code="MISSING_DIMENSION" if missing_dims else None,
        fallback_reason=None,
        parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
    )


def _try_lower_hosted_polyhedral_sphere(problem_text: str, t0: float) -> LocalParseResult | None:
    text = (problem_text or "").strip()
    if not text or re.search(r"\b(?:nếu|khi\s+đó|giả\s+sử|chứng\s+minh|thiết\s+diện)\b", text, re.IGNORECASE):
        return None

    m_tan = _TANGENT_SPHERE_NAMED_RE.search(text) if resolve_p3_expansion_enabled() else None
    if m_tan:
        stem = text[: m_tan.start()].strip()
        if stem:
            # Parse host polyhedron deterministically via probe goal on its base vertices.
            pts_host = re.findall(r"[A-Z][0-9]*'?", stem)
            if len(pts_host) >= 4:
                sep = "" if stem.endswith((".", "!", "?")) else "."
                probe_text = f"{stem}{sep} Tính thể tích khối đa diện."
                # Use explicit vertices from the first declared plane/notation in stem.
                m_not = re.search(r"\b([A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']{3,}))\b", stem)
                if m_not:
                    h_pts = re.findall(r"[A-Z][0-9]*'?", m_not.group(1))
                    if len(h_pts) >= 4:
                        probe_text = f"{stem}{sep} Tính khoảng cách từ {h_pts[0]} đến mặt phẳng ({''.join(h_pts[1:4])})."
                probe_res = parse_geometry_problem_locally(probe_text)
                if (
                    probe_res.status == LOCAL_PARSE_COMPLETE
                    and probe_res.payload is not None
                    and not probe_res.source_coverage.unparsed_fact_candidates
                    and len(probe_res.payload.get("solids") or []) == 1
                ):
                    base_payload = deepcopy(probe_res.payload)
                    solids = list(base_payload["solids"])
                    host_sid = solids[0]["solid_id"]
                    snot = m_tan.group("snot").strip()
                    sid_sph = re.sub(r"[^A-Za-z0-9_]", "", snot) or "I"
                    sph_quote = m_tan.group("decl").strip().rstrip(".,;: ")
                    goal_quote = m_tan.group("goal").strip().rstrip(".,;: ")
                    plane_pts = re.findall(r"[A-Z][0-9]*'?", m_tan.group("plane"))
                    contact_pt = m_tan.group("contact").strip()
                    center_pt = m_tan.group("center").strip()
                    ok_quotes = (
                        sph_quote in problem_text
                        and goal_quote in problem_text
                        and all(str(item.get("quote") or "") in problem_text for item in (base_payload.get("premises") or ()))
                        and all(str(s_item.get("quote") or "") in problem_text for s_item in solids)
                    )
                    if ok_quotes and len(plane_pts) >= 3:
                        solids.append(
                            {
                                "solid_id": sid_sph,
                                "solid_type": "sphere",
                                "notation": snot,
                                "center": center_pt,
                                "quote": sph_quote,
                            }
                        )
                        sim_goals = [
                            sg
                            for sg in (base_payload.get("simulation_goals") or [])
                            if str(sg.get("quote") or "") in problem_text
                        ]
                        sim_goals.append(
                            {
                                "goal_id": f"sg{len(sim_goals) + 1}",
                                "kind": "construct_object",
                                "target_solid_id": sid_sph,
                                "quote": sph_quote,
                            }
                        )
                        payload = {
                            **base_payload,
                            "problem_text": problem_text,
                            "solids": solids,
                            "relations": [
                                {
                                    "relation_id": "r1",
                                    "kind": "tangent_to",
                                    "solid_a": sid_sph,
                                    "solid_b": host_sid,
                                    "entity_b": plane_pts,
                                    "contact_ref": contact_pt,
                                    "quote": sph_quote,
                                }
                            ],
                            "simulation_goals": sim_goals,
                            "math_goals": [
                                {
                                    "goal_id": "q1",
                                    "kind": "measurement",
                                    "goal_type": "radius",
                                    "target": {"solid": snot},
                                    "solid_id": sid_sph,
                                    "quote": goal_quote,
                                }
                            ],
                        }
                        try:
                            contract = parse_typed_fact_next_v2(payload)
                            clauses = [
                                c
                                for c in probe_res.source_coverage.clauses
                                if c.get("classification") != CLAUSE_MAPPED_GOAL
                            ]
                            clauses.append(_make_clause(len(clauses), sph_quote, CLAUSE_MAPPED_FACT, problem_text))
                            clauses.append(_make_clause(len(clauses) + 1, goal_quote, CLAUSE_MAPPED_GOAL, problem_text))
                            return LocalParseResult(
                                parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
                                status=LOCAL_PARSE_COMPLETE,
                                payload=payload,
                                parsed_contract=contract,
                                ast={
                                    "lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION,
                                    "family": "tangent_polyhedral_sphere",
                                    "sphere": snot,
                                    "host_solid": solids[0].get("notation"),
                                },
                                source_coverage=_coverage_report(probe_res.source_coverage.mapped_fact_clauses + 1, 1, clauses),
                                reason_code=None,
                                fallback_reason=None,
                                parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
                            )
                        except TypedFactNextValidationError:
                            pass

    m_named = _HOSTED_SPHERE_NAMED_RE.search(text)
    m_inline = None if m_named else _HOSTED_SPHERE_INLINE_RE.search(text)
    m = m_named or m_inline
    if not m:
        return None

    host_not = m.group("host").strip().rstrip(".")
    pts = re.findall(r"[A-Z][0-9]*'?", host_not)
    if len(pts) < 4:
        return None

    stem = text[: m.start()].strip()
    if not stem:
        return None
    sep = "" if stem.endswith((".", "!", "?")) else "."
    probe_text = f"{stem}{sep} Tính khoảng cách từ {pts[0]} đến mặt phẳng ({''.join(pts[1:4])})."
    probe_res = parse_geometry_problem_locally(probe_text)
    if (
        probe_res.status != LOCAL_PARSE_COMPLETE
        or probe_res.payload is None
        or probe_res.source_coverage.unparsed_fact_candidates
    ):
        return None

    base_payload = deepcopy(probe_res.payload)
    solids = list(base_payload.get("solids") or [])
    if len(solids) != 1:
        return None
    solid_not = str(solids[0].get("notation") or "")
    if solid_not != host_not and not (
        solid_not.replace(".", "") == host_not.replace(".", "")
        and len(pts) == 4
    ):
        return None

    host_sid = solids[0]["solid_id"]
    rel_key = "circumscribes" if "ngoại tiếp" in m.group("rel").lower() else "inscribed_in"
    sph_not = m.group("snot").strip() if m_named else "()"
    sph_quote = (m.group("decl") if m_named else m.group("goal")).strip().rstrip(".,;: ")
    goal_quote = m.group("goal").strip().rstrip(".,;: ")
    if not sph_quote or sph_quote not in problem_text or not goal_quote or goal_quote not in problem_text:
        return None

    gtype = _goal_kind_from_phrase(m.group("qword"), "sphere")
    if gtype is None:
        return None

    # Ensure every original premise quote remains a verbatim substring of `problem_text`.
    for item in base_payload.get("premises") or ():
        if str(item.get("quote") or "") not in problem_text:
            return None
    for s_item in solids:
        if str(s_item.get("quote") or "") not in problem_text:
            return None

    solids.append(
        {
            "solid_id": "sph",
            "solid_type": "sphere",
            "notation": sph_not,
            rel_key: host_sid,
            "quote": sph_quote,
        }
    )
    sim_goals = [
        sg
        for sg in (base_payload.get("simulation_goals") or [])
        if str(sg.get("quote") or "") in problem_text
    ]
    sim_goals.append(
        {
            "goal_id": f"sg{len(sim_goals) + 1}",
            "kind": "construct_object",
            "target_solid_id": "sph",
            "quote": sph_quote,
        }
    )

    payload = {
        **base_payload,
        "problem_text": problem_text,
        "solids": solids,
        "simulation_goals": sim_goals,
        "math_goals": [
            {
                "goal_id": "q1",
                "kind": "measurement",
                "goal_type": gtype,
                "solid_id": "sph",
                "target": {"solid": "sph"},
                "quote": goal_quote,
            }
        ],
    }
    try:
        contract = parse_typed_fact_next_v2(payload)
    except TypedFactNextValidationError:
        return None

    clauses = [
        c
        for c in probe_res.source_coverage.clauses
        if c.get("classification") != CLAUSE_MAPPED_GOAL
    ]
    clauses.append(_make_clause(len(clauses), goal_quote, CLAUSE_MAPPED_GOAL, problem_text))
    return LocalParseResult(
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
        status=LOCAL_PARSE_COMPLETE,
        payload=payload,
        parsed_contract=contract,
        ast={
            "lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION,
            "family": "hosted_polyhedral_sphere",
            "sphere_relation": rel_key,
            "host_solid": host_not,
        },
        source_coverage=_coverage_report(probe_res.source_coverage.mapped_fact_clauses + 1, 1, clauses),
        reason_code=None,
        fallback_reason=None,
        parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
    )


def try_lower_curved_or_hosted_sphere_locally(
    problem_text: str,
    base_local_res: LocalParseResult | None,
) -> LocalParseResult | None:
    """Attempt deterministic local lowering for standalone curved solids or hosted spheres on partial/unsupported
    results from `local_geometry_parser`, returning `None` unless verified complete or unambiguously missing dims."""
    if base_local_res is not None and (
        base_local_res.status in (LOCAL_PARSE_COMPLETE, LOCAL_PARSE_AMBIGUOUS)
        or base_local_res.reason_code == "GATE_OUT_OF_SCOPE"
    ):
        return None
    t0 = time.perf_counter()
    res = _try_lower_standalone_curved(problem_text, t0)
    if res is not None:
        return res
    return _try_lower_hosted_polyhedral_sphere(problem_text, t0)
