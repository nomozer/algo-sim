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
from fractions import Fraction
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

LOCAL_CURVED_SPHERE_LOWERING_VERSION = "local-curved-sphere-lowering/4"

_CURVED_KIND_CYLINDER = "cylinder"
_CURVED_KIND_CONE = "cone"
_CURVED_KIND_SPHERE = "sphere"
_CURVED_AXIAL_KINDS = frozenset((_CURVED_KIND_CYLINDER, _CURVED_KIND_CONE))

WAITING_CONTRACT_IDS: tuple[str, ...] = (
    "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
    "CONTRACT_C2_STANDALONE_FRUSTUMS",
    "CONTRACT_C3_CURVED_QUANTITIES",
    "CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS",
    "CONTRACT_C5_SOURCE_GATE_PHRASINGS",
)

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
    r"(?P<noun>(?:hình|khối)\s+nón(?:\s+tròn\s+xoay)?|(?:hình|khối)\s+trụ(?:\s+tròn\s+xoay)?|(?:mặt|hình|khối)\s+cầu)"
    r"(?:\s+(?P<not>(?-i:\([A-ZΑ-Ω][0-9]*'*\)|[A-Z][0-9]*'?\.[A-Z][0-9]*'?)))?(?![\w'.])",
    re.IGNORECASE,
)

_RADIUS_CLAUSE_RE = re.compile(
    rf"(?:có\s+)?(?:bán\s+kính(?:\s+đáy)?(?:\s+của\s+(?:hình|khối|mặt)\s+(?:nón|trụ|cầu))?(?:\s+(?:(?-i:R)|r))?\s*(?:bằng|là|=)?|(?<![A-Za-zÀ-ỹ])(?-i:R)\s*=)\s*(?P<val>{_DIM_TOKEN_RE})",
    re.IGNORECASE,
)

_RADIUS_SEG_CLAUSE_RE = re.compile(
    rf"(?:có\s+)?bán\s+kính(?:\s+đáy)?\s+(?-i:(?P<p>[A-Z][0-9]*'?)(?P<q>[A-Z][0-9]*'?))(?![\w'])\s*(?:bằng|là|=)\s*(?P<val>{_DIM_TOKEN_RE})",
    re.IGNORECASE,
)

_HEIGHT_CLAUSE_RE = re.compile(
    rf"(?:có\s+)?(?:(?:chiều\s+cao|đường\s+cao)(?:\s+của\s+(?:hình|khối)\s+(?:nón|trụ))?(?:\s+h)?\s*(?:bằng|là|=)?|(?<![A-Za-zÀ-ỹ])h\s*=)\s*(?P<val>{_DIM_TOKEN_RE})",
    re.IGNORECASE,
)

_HEIGHT_SEG_CLAUSE_RE = re.compile(
    rf"(?:có\s+)?(?:chiều|đường)\s+cao\s+(?-i:(?P<p>[A-Z][0-9]*'?)(?P<q>[A-Z][0-9]*'?))(?![\w'])\s*(?:bằng|là|=)\s*(?P<val>{_DIM_TOKEN_RE})",
    re.IGNORECASE,
)

_CYL_CENTERS_RE = re.compile(
    r"(?:(?:có\s+)?tâm(?:\s+của)?\s+(?:hai|các)\s+đáy(?:\s+lần\s+lượt)?\s+(?:là\s+)?|"
    r"(?:hai|các)\s+đáy(?:\s+lần\s+lượt)?\s+có\s+tâm(?:\s+(?:lần\s+lượt\s+)?là)?\s+|"
    r"(?:có\s+)?(?:hai|các)\s+đáy(?:\s+lần\s+lượt)?\s+là\s+(?:hai|các)\s+(?:hình|đường)\s+tròn(?:\s+có)?\s+tâm(?:\s+(?:lần\s+lượt\s+)?là)?\s+)"
    r"(?P<c1>[A-Z][0-9]*'*)\s+và\s+(?P<c2>[A-Z][0-9]*'*)",
    re.IGNORECASE,
)

_CYL_LOWER_CENTER_RE = re.compile(
    r"(?:có\s+)?tâm(?:\s+của)?(?:\s+mặt)?\s+đáy\s+dưới(?:\s+là)?\s+(?P<c>[A-Z][0-9]*'*)(?![\w'])",
    re.IGNORECASE,
)

_CYL_UPPER_CENTER_RE = re.compile(
    r"(?:có\s+)?tâm(?:\s+của)?(?:\s+mặt)?\s+đáy\s+trên(?:\s+là)?\s+(?P<c>[A-Z][0-9]*'*)(?![\w'])",
    re.IGNORECASE,
)

_CONE_APEX_CENTER_RE = re.compile(
    r"(?:có\s+)?đỉnh\s+(?P<ap>[A-Z][0-9]*'*)(?:\s*,|\s+và)?\s+(?:đáy\s+(?:là\s+(?:một\s+)?đường\s+tròn\s+)?tâm|tâm(?:\s+của)?(?:\s+mặt)?\s+đáy(?:\s+là)?)\s+(?P<c>[A-Z][0-9]*'*)",
    re.IGNORECASE,
)

_CONE_BASE_CENTER_ONLY_RE = re.compile(
    r"(?:đáy(?:\s+là)?(?:\s+một)?\s+đường\s+tròn\s+tâm|(?:có\s+)?(?:tâm(?:\s+của)?(?:\s+mặt)?\s+đáy|đáy\s+có\s+tâm|đường\s+tròn\s+đáy\s+(?:có\s+)?tâm)(?:\s+là)?)\s+(?P<c>[A-Z][0-9]*'*)(?![\w'])",
    re.IGNORECASE,
)

_CONE_APEX_ONLY_RE = re.compile(
    r"(?:có\s+)?đỉnh\s+(?P<ap>[A-Z][0-9]*'*)(?![\w'])",
    re.IGNORECASE,
)

_RIM_CLAUSE_RE = re.compile(
    r"(?:điểm\s+)?(?P<x>[A-Z][0-9]*'*)\s+(?:thuộc|nằm\s+trên|trên)\s+(?:(?P<day>đường\s+tròn\s+đáy)(?:\s+(?P<tang>dưới|trên))?(?:\s+tâm\s+(?P<c>[A-Z][0-9]*'*)|\s+\((?P<c2>[A-Z][0-9]*'*)\))?|(?P<cau>mặt\s+cầu))(?![\w'])",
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
    r"^\s*(?:(?:Cho|Gọi)\s+)?(?:một\s+)?Mặt\s+phẳng(?:\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\))?\s+(?:đi\s+)?qua\s+trục(?:\s+của\s+(?:hình|khối)\s+(?:nón|trụ))?\s+cắt\s+(?:hình|khối)\s+(?:trụ|nón)(?:\s+theo\s+(?:một\s+)?(?:(?:thiết\s+diện\s+là\s+(?:một\s+)?)?(?:hình\s+chữ\s+nhật|hình\s+vuông|tam\s+giác[^.?!]*)|thiết\s+diện))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CONE_RATIO_SECTION_RE = re.compile(
    r"^\s*(?:(?:Cho|Gọi)\s+)?(?:một\s+)?Mặt\s+phẳng(?:\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\))?\s+(?:đi\s+)?qua\s+trung\s+điểm(?:\s+của)?\s+đường\s+cao\s+[A-Z0-9']+\s+và\s+song\s+song\s+với\s+đáy\s+cắt\s+(?:hình|khối)\s+(?:nón|trụ)\s+theo\s+(?:một\s+)?(?:thiết\s+diện\s+là\s+(?:một\s+)?)?đường\s+tròn\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CURVED_PAR_DIST_SECTION_RE = re.compile(
    rf"^\s*(?:(?:Cho|Gọi)\s+)?(?:một\s+)?Mặt\s+phẳng(?:\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\))?\s+"
    rf"song\s+song\s+với\s+(?:mặt\s+phẳng\s+)?(?:mặt\s+)?đáy\s+và\s+"
    rf"cách\s+(?P<ref>đáy|đỉnh(?:\s+(?P<ap>[A-Z][0-9]*'*))?)(?:\s+một\s+khoảng)?(?:\s+(?:là|bằng|=))?\s*(?P<dist>{_DIM_TOKEN_RE})\s+"
    rf"cắt\s+(?:hình|khối)\s+(?:nón|trụ)\s+theo\s+(?:một\s+)?(?:(?:thiết\s+diện\s+là\s+(?:một\s+)?)?đường\s+tròn(?:\s+thiết\s+diện)?|thiết\s+diện(?:\s+hình\s+tròn)?)\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CURVED_PAR_DIST_SECTION_PASSIVE_RE = re.compile(
    rf"^\s*Cắt\s+(?:hình|khối)\s+(?:nón|trụ)(?:\s+(?-i:[A-Z][0-9]*'?(?:\.[A-Z][0-9]*'?)?))?\s+bởi\s+(?:một\s+)?mặt\s+phẳng(?:\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\))?\s+"
    rf"song\s+song\s+với\s+(?:mặt\s+phẳng\s+)?(?:mặt\s+)?đáy\s+và\s+"
    rf"cách\s+(?P<ref>đáy|đỉnh(?:\s+(?P<ap>[A-Z][0-9]*'*))?)(?:\s+một\s+khoảng)?(?:\s+(?:là|bằng|=))?\s*(?P<dist>{_DIM_TOKEN_RE})\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CONE_DIAM_ENDPOINTS_RE = re.compile(
    r"^\s*(?:Gọi|Cho|Biết)\s+(?:"
    r"(?-i:(?P<p1>[A-Z][0-9]*'*))\s*(?:,|và)\s*(?-i:(?P<p2>[A-Z][0-9]*'*))\s+là\s+hai\s+đầu(?:\s+mút)?(?:\s+của)?|"
    r"(?-i:(?P<s1>[A-Z][0-9]*'*)(?P<s2>[A-Z][0-9]*'*))\s+là)\s+"
    r"(?:một\s+)?đường\s+kính(?:\s+(?:của\s+)?(?:đường\s+tròn\s+)?)?đáy\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CONE_DIAM_SECTION_GOAL_PLANE_RE = re.compile(
    r"thiết\s+diện\s+(?:"
    r"(?:của\s+(?:hình|khối)\s+nón\s+)?(?:với|cắt\s+bởi|tạo\s+bởi)\s+(?:mặt\s+phẳng\s+)?\((?-i:(?P<pts>[A-Z0-9']+))\)|"
    r"\((?-i:(?P<pts2>[A-Z0-9']+))\)(?:\s+của\s+(?:hình|khối)\s+nón)?)",
    re.IGNORECASE,
)

# a cylinder's plane parallel to its axis (mirrors `registry._CAU_MAT_CAT` "parallel_axis" + "axis_distance" + "cuts")
_CYL_AXIS_LABEL = r"(?:\s+(?:của\s+)?(?:hình|khối)\s+trụ)?(?:\s+(?-i:(?P<{x}>[A-Z][0-9]*'*)(?P<{y}>[A-Z][0-9]*'*)))?"
_CYL_PAR_AXIS_SECTION_RE = re.compile(
    rf"^\s*(?:(?:Cho|Gọi)\s+)?(?:một\s+)?Mặt\s+phẳng(?:\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\))?\s+"
    rf"song\s+song\s+với\s+(?:trục{_CYL_AXIS_LABEL.format(x='x', y='y')}|(?-i:(?P<x3>[A-Z][0-9]*'*)(?P<y3>[A-Z][0-9]*'*)))(?![\w'])\s*(?:,\s*)?(?:và\s+)?"
    rf"cách\s+trục{_CYL_AXIS_LABEL.format(x='x2', y='y2')}(?![\w'])\s+(?:một\s+)?(?:khoảng\s+)?(?:bằng\s+|là\s+)?(?P<dist>{_DIM_TOKEN_RE})\s+"
    rf"cắt\s+(?:hình|khối)\s+trụ\s+theo\s+(?:một\s+)?(?:(?:thiết\s+diện\s+là\s+(?:một\s+)?)?hình\s+chữ\s+nhật|thiết\s+diện)\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_SPHERE_DIST_SECTION_RE = re.compile(
    rf"^\s*(?:bị\s+cắt\s+bởi\s+|(?:Cho|Gọi)\s+)?(?:một\s+)?Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\)\s+"
    rf"cách\s+(?:tâm\s+)?(?P<cpt>[A-Z][0-9]*'*)\s+(?:một\s+)?khoảng(?:\s+(?:là|bằng|=))?\s*(?P<dist>{_DIM_TOKEN_RE})"
    rf"(?:\s+(?:cắt\s+(?:mặt|khối)\s+cầu(?:\s+(?P<snot>(?-i:\([A-ZΑ-Ω][0-9]*'?\))))?(?:\s+theo\s+(?:một\s+)?(?:giao\s+tuyến(?:\s+là(?:\s+một)?)?\s+đường\s+tròn|đường\s+tròn(?:\s+giao\s+tuyến|\s+thiết\s+diện)?|thiết\s+diện(?:\s+là(?:\s+một)?)?(?:\s+hình)?\s+tròn|thiết\s+diện)(?:\s+(?-i:\([A-ZΑ-Ω][0-9]*'?\)))?)?|"
    rf"theo\s+(?:một\s+)?(?:giao\s+tuyến(?:\s+là(?:\s+một)?)?\s+đường\s+tròn|đường\s+tròn(?:\s+giao\s+tuyến|\s+thiết\s+diện)?|thiết\s+diện(?:\s+là(?:\s+một)?)?(?:\s+hình)?\s+tròn|thiết\s+diện)(?:\s+(?-i:\([A-ZΑ-Ω][0-9]*'?\)))?))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_INLINE_SPHERE_SEC_SPLIT_RE = re.compile(
    r"(?:\s+và\s+(?P<sec_and>(?:một\s+)?mặt\s+phẳng\s+\([A-Z0-9'α-ωΑ-Ω]+\).*)|"
    r"\s+(?P<sec_bi>bị\s+cắt\s+bởi\s+(?:một\s+)?mặt\s+phẳng\s+\([A-Z0-9'α-ωΑ-Ω]+\).*))$",
    re.IGNORECASE,
)

_SPHERE_CENTER_SECTION_RE = re.compile(
    r"^\s*Mặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\)\s+(?:đi\s+)?qua\s+tâm\s+(?P<cpt>[A-Z][0-9]*'*)\s+cắt\s+(?:mặt|khối)\s+cầu(?:\s+(?P<snot>(?-i:\([A-ZΑ-Ω][0-9]*'?\))))?\s+theo\s+một\s+đường\s+tròn(?:\s+(?:giao\s+tuyến|thiết\s+diện))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_CONE_SPLIT_SUBSOLID_RE = re.compile(
    r"^\s*(?:(?:Một\s+)?[Mm]ặt\s+phẳng\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\)\s+)?[Cc]hia\s+(?:hình|khối)\s+nón"
    r"(?:\s+(?P<sn>(?-i:[A-Z][0-9]*'?\.[A-Z][0-9]*'?|\([A-ZΑ-Ω][0-9]*'?\))))?\s+"
    r"thành\s+(?:hai\s+phần\s*:?\s*)?(?:một\s+)?khối\s+nón\s+nhỏ(?:\s+đỉnh\s+(?P<ap>[A-Z][0-9]*'*))?"
    r"\s+và\s+(?:một\s+)?(?:khối\s+nón\s+cụt|phần\s+còn\s+lại)\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_TANGENT_SPHERE_NAMED_RE = re.compile(
    r"(?P<decl>Gọi\s+(?P<snot>(?-i:\([A-ZΑ-Ω][0-9]*'*\)))\s+là\s+(?:mặt\s+cầu|khối\s+cầu)\s+tâm\s+(?P<center>[A-Z][0-9]*'*)\s+"
    r"tiếp\s+xúc\s+với\s+(?:mặt\s+phẳng\s+|mp\s*)?\((?P<plane>[A-Z0-9']{3,6})\)\s+tại\s+(?:điểm\s+)?(?P<contact>[A-Z][0-9]*'*))\s*[.?!]\s+"
    r"(?P<goal>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+bán\s+kính\s+(?:của\s+)?(?:mặt\s+cầu|khối\s+cầu)\s+(?P=snot))\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_SPHERE_MEASUREMENT = r"bán\s+kính|diện\s+tích(?:\s+xung\s+quanh|\s+toàn\s+phần)?|thể\s+tích"

_HOSTED_SPHERE_INLINE_RE = re.compile(
    r"(?P<goal>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+"
    rf"(?P<qword>{_SPHERE_MEASUREMENT})\s+"
    r"(?:của\s+)?(?P<snoun>mặt\s+cầu|khối\s+cầu)\s+(?P<rel>ngoại\s+tiếp|nội\s+tiếp)\s+"
    r"(?:(?:hình|khối)\s+)?(?:chóp(?:\s+tứ\s+giác\s+đều|\s+tam\s+giác\s+đều|\s+lục\s+giác\s+đều)?|"
    r"tứ\s+diện(?:\s+đều)?|lăng\s+trụ(?:\s+đứng|\s+tam\s+giác\s+đều|\s+lục\s+giác\s+đều|\s+đều)?|"
    r"hộp(?:\s+chữ\s+nhật)?|lập\s+phương)\s+"
    r"(?P<host>[A-Z][A-Za-z0-9'.]+?))"
    rf"(?:\s+và\s+(?P<goal2>(?P<qword2>{_SPHERE_MEASUREMENT})\s+(?:của\s+)?(?P=snoun)\s+(?:đó|này)))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_HOSTED_SPHERE_NAMED_RE = re.compile(
    r"(?P<decl>Gọi\s+(?P<snot>(?-i:\([A-ZΑ-Ω][0-9]*'*\)))\s+là\s+(?:mặt\s+cầu|khối\s+cầu)"
    r"(?:\s+(?:có\s+)?tâm\s+(?:là\s+)?(?P<center>[A-Z][0-9]*'*))?\s+"
    r"(?P<rel>ngoại\s+tiếp|nội\s+tiếp)\s+[^.?!]*?(?P<host>[A-Z][A-Za-z0-9'.]+))\s*[.?!]\s+"
    r"(?P<goal>(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+|Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+"
    rf"(?P<qword>{_SPHERE_MEASUREMENT})\s+"
    r"(?:của\s+)?(?:mặt\s+cầu|khối\s+cầu)\s+(?P=snot))"
    rf"(?:\s+và\s+(?P<goal2>(?P<qword2>{_SPHERE_MEASUREMENT})\s+(?:của\s+)?(?:mặt\s+cầu|khối\s+cầu)\s+(?P=snot)))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_AXIAL_SPH_DECL_RE = re.compile(
    r"^\s*(?:(?:Gọi|Cho|Biết(?:\s+rằng)?)\s+)?"
    r"(?:(?P<snot>(?-i:\([A-ZΑ-Ω][0-9]*'*\)))\s+là\s+)?(?:hình|khối|mặt)\s+cầu"
    r"(?:\s+(?P<snot2>(?-i:\([A-ZΑ-Ω][0-9]*'*\))))?"
    r"(?:\s+(?:có\s+)?tâm\s+(?:là\s+)?(?P<center>[A-Z][0-9]*'*))?"
    r"\s+(?P<rel>ngoại\s+tiếp|nội\s+tiếp|tiếp\s+xúc\s+với\s+tất\s+cả\s+các\s+mặt\s+của)"
    r"\s+(?:hình|khối)\s+(?P<hk>trụ|nón)(?:\s+tròn\s+xoay)?"
    r"(?:\s+(?P<hnot>\([A-Z][0-9]*'*\)|[A-Z][0-9]*'?\.[A-Z][0-9]*'?|\bđã\s+cho\b))?\s*[.?!]?\s*$",
    re.IGNORECASE,
)

_AXIAL_SPH_INLINE_PHRASE_RE = re.compile(
    r"(?P<phrase>(?P<qword>bán\s+kính|diện\s+tích(?:\s+xung\s+quanh|\s+toàn\s+phần)?|thể\s+tích)\s+"
    r"(?:của\s+)?(?:hình|khối|mặt)\s+cầu(?:\s+(?P<snot>(?-i:\([A-ZΑ-Ω][0-9]*'*\))))?"
    r"(?:\s+(?:có\s+)?tâm\s+(?:là\s+)?(?P<center>[A-Z][0-9]*'*))?\s+"
    r"(?P<rel>ngoại\s+tiếp|nội\s+tiếp|tiếp\s+xúc\s+với\s+tất\s+cả\s+các\s+mặt\s+của)\s+"
    r"(?:hình|khối)\s+(?P<hk>trụ|nón)(?:\s+tròn\s+xoay)?"
    r"(?:\s+(?P<hnot>\([A-Z][0-9]*'*\)|[A-Z][0-9]*'?\.[A-Z][0-9]*'?))?)",
    re.IGNORECASE,
)

_SECTION_RATIO_MO_RE = re.compile(
    r"^\s*(?:(?:cho|gọi)\s+)?(?:một\s+)?mặt\s+phẳng(?:\s+\((?P<pname>[A-Z0-9'α-ωΑ-Ω]+)\))?",
    re.IGNORECASE,
)

_SECTION_PARALLEL_RE = re.compile(r"song\s+song\s+với\s+(?:mặt\s+phẳng\s+)?(?:mặt\s+)?đáy(?![\w])", re.IGNORECASE)
_SECTION_AXIS_PT_RE = re.compile(
    r"cắt\s+(?:trục|đường\s+cao)\s+(?-i:(?P<x>[A-Z][0-9]*'?)(?P<y>[A-Z][0-9]*'?))(?![\w'])\s+tại\s+(?:điểm\s+)?"
    r"(?-i:(?P<m>[A-Z][0-9]*'?))(?![\w'])\s+sao\s+cho\s+(?-i:(?P<a1>[A-Z][0-9]*'?)(?P<a2>[A-Z][0-9]*'?))\s*/\s*"
    r"(?-i:(?P<b1>[A-Z][0-9]*'?)(?P<b2>[A-Z][0-9]*'?))\s*=\s*(?P<k>\d+(?:/\d+)?)(?![\w'√/])",
    re.IGNORECASE,
)
_SECTION_AXIS_RATIO_RE = re.compile(
    r"cắt\s+(?:trục|đường\s+cao)\s+(?-i:(?P<x>[A-Z][0-9]*'?)(?P<y>[A-Z][0-9]*'?))(?![\w'])\s+theo\s+tỉ\s+(?P<w>lệ|số)\s+"
    r"(?P<k>\d+(?:/\d+)?)(?![\w'√/])\s+(?:tính\s+)?từ\s+(?:đỉnh|điểm)\s+(?-i:(?P<z>[A-Z][0-9]*'?))(?![\w'])",
    re.IGNORECASE,
)
_SECTION_CUTS_RE = re.compile(
    r"cắt\s+(?:hình|khối)\s+(?P<k2>trụ|nón)(?:\s+(?P<sn>\([A-Z][0-9]*'*\)|[A-Z][0-9]*'?\.[A-Z][0-9]*'?))?(?:\s+theo\s+(?:một\s+)?(?P<shape>thiết\s+diện|đường\s+tròn)(?:\s+giao\s+tuyến)?)?(?![\w])",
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


def _parse_curved_stem_spec(stem_quote: str) -> tuple[dict[str, Any], list[str], str | None] | None:
    """Parse a standalone curved solid stem strictly inside `_CAU_CONG` source-gate clauses.

    Returns `(solid_spec, dim_tokens, explicit_decl_notation)` or `None` when unread clauses or no named identity exist.
    """
    m_decl = _STANDALONE_CURVED_DECL_RE.match(stem_quote)
    if not m_decl:
        return None
    noun = m_decl.group("noun").lower()
    stype = next((solid_t for kw, solid_t in _STANDALONE_NOUN_TYPE if kw in noun), "sphere")
    decl_notation = m_decl.group("not").strip() if m_decl.group("not") else None

    tail = stem_quote[m_decl.end():]
    r_matches = list(_RADIUS_CLAUSE_RE.finditer(tail))
    rs_matches = list(_RADIUS_SEG_CLAUSE_RE.finditer(tail))
    h_matches = list(_HEIGHT_CLAUSE_RE.finditer(tail))
    hs_matches = list(_HEIGHT_SEG_CLAUSE_RE.finditer(tail))
    if (len(r_matches) + len(rs_matches)) > 1 or (len(h_matches) + len(hs_matches)) > 1:
        return None
    if stype == "sphere" and (h_matches or hs_matches):
        return None

    center_pt: str | None = None
    apex_or_top: str | None = None
    rim_pt: str | None = None
    rim_center: str | None = None
    rim_tier: str | None = None
    extra_masks: list[tuple[int, int]] = []

    if stype == _CURVED_KIND_CYLINDER:
        m_cc = _CYL_CENTERS_RE.search(tail)
        if m_cc:
            center_pt = m_cc.group("c1").strip()
            apex_or_top = m_cc.group("c2").strip()
            extra_masks.append((m_decl.end() + m_cc.start(), m_decl.end() + m_cc.end()))
        else:
            m_low = _CYL_LOWER_CENTER_RE.search(tail)
            m_up = _CYL_UPPER_CENTER_RE.search(tail)
            if m_low:
                center_pt = m_low.group("c").strip()
                extra_masks.append((m_decl.end() + m_low.start(), m_decl.end() + m_low.end()))
            if m_up:
                apex_or_top = m_up.group("c").strip()
                extra_masks.append((m_decl.end() + m_up.start(), m_decl.end() + m_up.end()))
            if m_low and not m_up:
                return None
            if m_up and not m_low:
                return None
    elif stype == _CURVED_KIND_CONE:
        m_ac = _CONE_APEX_CENTER_RE.search(tail)
        if m_ac:
            apex_or_top = m_ac.group("ap").strip()
            center_pt = m_ac.group("c").strip()
            extra_masks.append((m_decl.end() + m_ac.start(), m_decl.end() + m_ac.end()))
        else:
            m_ap = _CONE_APEX_ONLY_RE.search(tail)
            m_bc = _CONE_BASE_CENTER_ONLY_RE.search(tail)
            if m_ap:
                apex_or_top = m_ap.group("ap").strip()
                extra_masks.append((m_decl.end() + m_ap.start(), m_decl.end() + m_ap.end()))
            if m_bc:
                center_pt = m_bc.group("c").strip()
                extra_masks.append((m_decl.end() + m_bc.start(), m_decl.end() + m_bc.end()))
    else:
        m_sc = _SPHERE_CENTER_RE.search(tail)
        if m_sc:
            center_pt = m_sc.group("c").strip()
            extra_masks.append((m_decl.end() + m_sc.start(), m_decl.end() + m_sc.end()))

    for m_rim in _RIM_CLAUSE_RE.finditer(tail):
        is_sphere_rim = bool(m_rim.group("cau"))
        if is_sphere_rim != (stype == "sphere"):
            return None
        if rim_pt is not None:
            return None
        rim_pt = m_rim.group("x").strip()
        rim_center = (m_rim.group("c") or m_rim.group("c2") or "").strip() or None
        rim_tier = (m_rim.group("tang") or "").strip().lower() or None
        extra_masks.append((m_decl.end() + m_rim.start(), m_decl.end() + m_rim.end()))

    if hs_matches:
        hs = hs_matches[0]
        if center_pt is None or apex_or_top is None or {hs.group("p"), hs.group("q")} != {center_pt, apex_or_top}:
            return None
        extra_masks.append((m_decl.end() + hs.start(), m_decl.end() + hs.end()))
    if rs_matches:
        rs = rs_matches[0]
        if center_pt is None or rim_pt is None or {rs.group("p"), rs.group("q")} != {center_pt, rim_pt}:
            return None
        extra_masks.append((m_decl.end() + rs.start(), m_decl.end() + rs.end()))
    if r_matches:
        extra_masks.append((m_decl.end() + r_matches[0].start(), m_decl.end() + r_matches[0].end()))
    if h_matches:
        extra_masks.append((m_decl.end() + h_matches[0].start(), m_decl.end() + h_matches[0].end()))

    if rim_pt is not None:
        if center_pt is None:
            return None
        if stype == _CURVED_KIND_CYLINDER:
            ok_rim = rim_center == center_pt and rim_tier in (None, "dưới")
            if not ok_rim:
                return None
        elif rim_center not in (None, center_pt) or rim_tier is not None:
            return None

    mask = [True] * len(stem_quote)
    for i in range(0, min(len(stem_quote), m_decl.end())):
        mask[i] = False
    for ms, me in extra_masks:
        for i in range(ms, min(len(stem_quote), me)):
            mask[i] = False
    residual = "".join(ch for i, ch in enumerate(stem_quote) if mask[i])
    residual_clean = re.sub(r"\b(?:có|và|với|biết|là)\b", "", residual, flags=re.IGNORECASE)
    if re.search(r"[0-9A-Za-zÀ-ỹ]", residual_clean):
        return None

    if decl_notation:
        notation = decl_notation
    elif stype == _CURVED_KIND_CONE and apex_or_top and center_pt:
        notation = f"{apex_or_top}.{center_pt}"
    elif stype == _CURVED_KIND_CYLINDER and center_pt and apex_or_top:
        notation = f"{center_pt}.{apex_or_top}"
    elif stype == _CURVED_KIND_SPHERE and center_pt:
        notation = center_pt
    else:
        notation = "()"  # Contract C1: standalone unnamed curved solid uses anonymous placeholder without inventing symbols.

    if center_pt and apex_or_top and center_pt == apex_or_top:
        return None

    r_val = _compact_dim((r_matches[0] if r_matches else rs_matches[0]).group("val")) if (r_matches or rs_matches) else None
    h_val = _compact_dim((h_matches[0] if h_matches else hs_matches[0]).group("val")) if (h_matches or hs_matches) else None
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
    if rim_pt:
        solid_spec["rim_point"] = rim_pt
    if r_val is not None:
        solid_spec["radius"] = r_val
    if h_val is not None:
        solid_spec["height"] = h_val
    return solid_spec, dim_tokens, decl_notation


def _parse_parallel_axis_section(
    sq: str,
    *,
    center_pt: str | None,
    apex_or_top: str | None,
    stype: str,
    notation: str,
) -> tuple[dict[str, Any] | None, str | None]:
    """Parse general C2 `axis_point` / `axis_ratio` cone sections strictly aligned with `registry._CAU_MAT_CAT`."""
    if stype != _CURVED_KIND_CONE or center_pt is None or apex_or_top is None:
        return None, None
    mo = _SECTION_RATIO_MO_RE.match(sq)
    if not mo or not mo.group("pname"):
        return None, None
    pname = mo.group("pname").strip()
    tail = sq[mo.end():]
    m_par = _SECTION_PARALLEL_RE.search(tail)
    m_ap = _SECTION_AXIS_PT_RE.search(tail)
    m_ar = None if m_ap else _SECTION_AXIS_RATIO_RE.search(tail)
    m_cut = _SECTION_CUTS_RE.search(tail)
    if not m_par or not (m_ap or m_ar):
        return None, None

    mask = [True] * len(tail)
    for m_sub in (m_par, m_ap or m_ar, m_cut):
        if m_sub is not None:
            for i in range(m_sub.start(), min(len(tail), m_sub.end())):
                mask[i] = False
    leftover = re.sub(r"\b(?:và|có|với)\b", "", "".join(ch for i, ch in enumerate(tail) if mask[i]), flags=re.IGNORECASE)
    if re.search(r"[0-9A-Za-zÀ-ỹ]", leftover):
        return None, None
    if m_cut and m_cut.group("k2").lower() != "nón":
        return None, None
    if m_cut and m_cut.group("sn") and m_cut.group("sn").strip() != notation:
        return None, None

    axis = {center_pt, apex_or_top}
    m_ax = m_ap or m_ar
    assert m_ax is not None
    if {m_ax.group("x"), m_ax.group("y")} != axis:
        return None, None

    if m_ar is not None and m_ar.group("w").lower() == "số":
        return None, "AMBIGUOUS_REFERENCE"

    try:
        kk = Fraction(m_ax.group("k"))
    except (ValueError, ZeroDivisionError):
        return None, None
    if kk <= 0 or kk >= 1:
        return None, None

    through_pt: str | None = None
    if m_ap is not None:
        num = (m_ap.group("a1"), m_ap.group("a2"))
        den = (m_ap.group("b1"), m_ap.group("b2"))
        frm = next((e for e in num if e in den and e in axis), None)
        pt_m = m_ap.group("m")
        if frm is None or {*num} != {frm, pt_m} or {*den} != axis or pt_m in axis:
            return None, None
        through_pt = pt_m
        eff_ratio = kk if frm == apex_or_top else (1 - kk)
    else:
        assert m_ar is not None
        frm_z = m_ar.group("z")
        if frm_z not in axis:
            return None, None
        eff_ratio = kk if frm_z == apex_or_top else (1 - kk)

    if eff_ratio <= 0 or eff_ratio >= 1:
        return None, None
    ratio_str = f"{eff_ratio.numerator}/{eff_ratio.denominator}" if eff_ratio.denominator != 1 else str(eff_ratio.numerator)
    sec: dict[str, Any] = {
        "section_id": "td",
        "plane_name": pname,
        "target_solid_id": "s1",
        "plane_kind": "parallel_to_base_at_ratio",
        "ratio_from_apex": ratio_str,
        "section_shape": "circle",
        "quote": sq,
    }
    if through_pt is not None:
        sec["through_point"] = through_pt
    return sec, None


def _has_cone_base_diameter_axial_form(text: str) -> bool:
    """True when `đường kính` appears ONLY to define endpoints of a cone base diameter for an axial section `(apex,p1,p2)`."""
    sents = _split_curved_sentences(text)
    if len(sents) < 3:
        return False
    if not re.search(r"(?:hình|khối)\s+nón", sents[0], re.IGNORECASE):
        return False
    diam_sents = [s for s in sents[1:] if _CONE_DIAM_ENDPOINTS_RE.match(s)]
    if len(diam_sents) != 1:
        return False
    # No other sentence may mention 'đường kính' (e.g. 'đường kính đáy bằng 8a' stays fail-closed under C3)
    other_diam = [s for s in sents if s is not diam_sents[0] and re.search(r"đường\s+kính", s, re.IGNORECASE)]
    if other_diam:
        return False
    return any(_CONE_DIAM_SECTION_GOAL_PLANE_RE.search(s) for s in sents[1:])


def _try_lower_standalone_curved_p3(problem_text: str, t0: float) -> LocalParseResult | None:
    text = (problem_text or "").strip()
    if not text:
        return None
    m_bail = _CURVED_BAILOUT_P3_RE.search(text)
    if m_bail:
        is_diam_axial = (
            m_bail.group(0).lower().replace("  ", " ") == "đường kính"
            and _has_cone_base_diameter_axial_form(text)
            and not _CURVED_BAILOUT_P3_RE.search(re.sub(r"đường\s+kính", "", text, flags=re.IGNORECASE))
        )
        if not is_diam_axial:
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
            mid_sents = sents[1:]
            goal_sents = []
            # A declared cut can be the construction target even without a measurement question.
            while mid_sents and _STANDALONE_GOAL_RE.match(mid_sents[-1]):
                goal_sents.insert(0, mid_sents.pop())

    if "cầu" in m_decl.group("noun").lower():
        m_sp_inline = _INLINE_SPHERE_SEC_SPLIT_RE.search(stem_quote)
        if m_sp_inline and m_sp_inline.start() > m_decl.end():
            stem_prefix = stem_quote[: m_sp_inline.start()].strip().rstrip(".,;: ")
            inline_sec = (m_sp_inline.group("sec_and") or m_sp_inline.group("sec_bi") or "").strip().rstrip(".,;: ")
            if stem_prefix and inline_sec and inline_sec in problem_text:
                stem_quote = stem_prefix
                mid_sents = [inline_sec, *mid_sents]

    if not stem_quote or stem_quote not in problem_text:
        return None

    parsed_stem = _parse_curved_stem_spec(stem_quote)
    if parsed_stem is None:
        return None
    solid_spec, dim_tokens, _decl_not = parsed_stem
    stype = solid_spec["solid_type"]
    notation = solid_spec["notation"]
    center_pt = solid_spec.get("center")
    apex_or_top = solid_spec.get("apex_or_top")
    r_val = solid_spec.get("radius")
    h_val = solid_spec.get("height")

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
    diam_axial_endpoints: tuple[str, str, str] | None = None

    for ms_idx, ms_txt in enumerate(mid_sents):
        sq = ms_txt.strip()
        if not sq or sq not in problem_text:
            return None
        if re.search(r"nón\s+cụt", sq, re.IGNORECASE) and not _CONE_SPLIT_SUBSOLID_RE.match(sq):
            return None
        m_diam = _CONE_DIAM_ENDPOINTS_RE.match(sq) if (stype == _CURVED_KIND_CONE and apex_or_top and diam_axial_endpoints is None) else None
        if m_diam:
            p1_d = (m_diam.group("p1") or m_diam.group("s1") or "").strip()
            p2_d = (m_diam.group("p2") or m_diam.group("s2") or "").strip()
            if not p1_d or not p2_d or p1_d == p2_d or p1_d in (apex_or_top, center_pt) or p2_d in (apex_or_top, center_pt):
                return None
            diam_axial_endpoints = (p1_d, p2_d, sq)
            clause_records.append(_make_clause(len(clause_records), sq, CLAUSE_MAPPED_FACT, problem_text))
            continue
        m_ax = _AXIAL_SECTION_RE.match(sq) if stype in _CURVED_AXIAL_KINDS else None
        m_cr = _CONE_RATIO_SECTION_RE.match(sq) if stype in _CURVED_AXIAL_KINDS else None
        m_cd = (_CURVED_PAR_DIST_SECTION_RE.match(sq) or _CURVED_PAR_DIST_SECTION_PASSIVE_RE.match(sq)) if stype in _CURVED_AXIAL_KINDS else None
        m_sd = _SPHERE_DIST_SECTION_RE.match(sq) if stype == _CURVED_KIND_SPHERE else None
        m_sc2 = _SPHERE_CENTER_SECTION_RE.match(sq) if stype == _CURVED_KIND_SPHERE else None
        m_sp = _CONE_SPLIT_SUBSOLID_RE.match(sq) if (stype == _CURVED_KIND_CONE and derived_sections and not has_subsolid) else None
        m_pa = _CYL_PAR_AXIS_SECTION_RE.match(sq) if stype == _CURVED_KIND_CYLINDER else None
        if m_pa:
            for ax_x, ax_y in (("x", "y"), ("x2", "y2"), ("x3", "y3")):
                if m_pa.group(ax_x) and {m_pa.group(ax_x), m_pa.group(ax_y)} != {center_pt, apex_or_top}:
                    return None             # an axis written by labels must be THIS cylinder's (centre, top)
            d_val = _compact_dim(m_pa.group("dist"))
            dim_tokens.append(d_val)
            sec_pa: dict[str, Any] = {
                "section_id": "td",
                "target_solid_id": "s1",
                "plane_kind": "parallel_to_axis_at_distance",
                "distance_from_axis": d_val,
                "section_shape": "polygon",
                "quote": sq,
            }
            if m_pa.group("pname"):
                sec_pa["plane_name"] = m_pa.group("pname").strip()
            derived_sections.append(sec_pa)
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_ax:
            sec_ax: dict[str, Any] = {
                "section_id": "td",
                "target_solid_id": "s1",
                "plane_kind": "axial_section",
                "section_shape": "polygon",
                "quote": sq,
            }
            if m_ax.group("pname"):
                sec_ax["plane_name"] = m_ax.group("pname").strip()
            derived_sections.append(sec_ax)
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_cr:
            sec_cr: dict[str, Any] = {
                "section_id": "td",
                "target_solid_id": "s1",
                "plane_kind": "parallel_to_base_at_ratio",
                "ratio_from_apex": "1/2",
                "section_shape": "circle",
                "quote": sq,
            }
            if m_cr.group("pname"):
                sec_cr["plane_name"] = m_cr.group("pname").strip()
            derived_sections.append(sec_cr)
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_cd:
            d_val = _compact_dim(m_cd.group("dist"))
            dim_tokens.append(d_val)
            ref_low = (m_cd.group("ref") or "").lower()
            if ref_low.startswith("đỉnh"):
                if stype != _CURVED_KIND_CONE:
                    return None
                ap_sec = (m_cd.groupdict().get("ap") or "").strip()
                if ap_sec and apex_or_top and ap_sec != apex_or_top:
                    return None
                sec_cd: dict[str, Any] = {
                    "section_id": "td",
                    "target_solid_id": "s1",
                    "plane_kind": "parallel_to_base_at_apex_distance",
                    "distance_from_apex": d_val,
                    "section_shape": "circle",
                    "quote": sq,
                }
            else:
                sec_cd = {
                    "section_id": "td",
                    "target_solid_id": "s1",
                    "plane_kind": "parallel_to_base_at_distance",
                    "distance_from_base": d_val,
                    "section_shape": "circle",
                    "quote": sq,
                }
            if m_cd.group("pname"):
                sec_cd["plane_name"] = m_cd.group("pname").strip()
            derived_sections.append(sec_cd)
            sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
        elif m_sd:
            cpt_sec = m_sd.group("cpt").strip()
            if center_pt and cpt_sec != center_pt:
                return None
            if m_sd.group("snot") and notation and m_sd.group("snot").strip() != notation:
                return None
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
            cpt_sec = m_sc2.group("cpt").strip()
            if center_pt and cpt_sec != center_pt:
                return None
            if m_sc2.group("snot") and notation and m_sc2.group("snot").strip() != notation:
                return None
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
            sp_apex = (m_sp.groupdict().get("ap") or apex_or_top or "").strip()
            if not sp_apex:
                return None
            sp_sn = (m_sp.groupdict().get("sn") or "").strip()
            if sp_sn and sp_sn != notation:
                return None
            sim_goals.append(
                {
                    "goal_id": f"sg{len(sim_goals) + 1}",
                    "kind": "construct_derived_solid",
                    "derived_solid_id": "kn",
                    "parent_solid_id": "s1",
                    "target_section_id": derived_sections[-1]["section_id"],
                    "apex_ref": sp_apex,
                    "quote": sq,
                }
            )
            has_subsolid = True
        else:
            sec_par_ax, sec_err = _parse_parallel_axis_section(
                sq,
                center_pt=center_pt,
                apex_or_top=apex_or_top,
                stype=stype,
                notation=notation,
            )
            if sec_err == "AMBIGUOUS_REFERENCE":
                return LocalParseResult(
                    parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
                    status=LOCAL_PARSE_AMBIGUOUS,
                    payload=None,
                    parsed_contract=None,
                    ast={"lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION, "waiting_contract_id": None, "ambiguous_section_clause": sq},
                    source_coverage=_coverage_report(len(clause_records), 0, clause_records),
                    reason_code="AMBIGUOUS_REFERENCE",
                    fallback_reason="ambiguous_section_ratio_keyword",
                    parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
                )
            if sec_par_ax is not None:
                derived_sections.append(sec_par_ax)
                sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": sq})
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
        # Split compound goals cleanly without splitting "tỉ số thể tích ... A và B" on its internal "và".
        if re.search(r"\bvà\b", gs, re.IGNORECASE):
            cand_subs = [
                p.strip()
                for p in re.split(
                    r"\s+\bvà\b\s+(?=(?:(?:hãy|em|bạn)\s+)?(?:tính|tìm|xác\s+định|t[ỉỷ]\s+số\s+thể\s+tích|thể\s+tích|diện\s+tích|bán\s+kính)\b)",
                    gs,
                    flags=re.IGNORECASE,
                )
                if p.strip()
            ]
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
            goal_quote = (
                gs.rstrip(".,;: ")
                if len(sub_quotes) > 1
                and (
                    not re.search(r"(?:khối|hình|mặt)\s+(?:trụ|nón|cầu)|thiết\s+diện|giao\s+tuyến", sq_clean, re.IGNORECASE)
                    or not re.search(r"\b(?:tính|tìm|xác\s+định)\b", sq_clean, re.IGNORECASE)
                )
                and gs.rstrip(".,;: ") in problem_text
                else sq_clean
            )
            sq_low = sq_clean.lower()
            gq_low = goal_quote.lower()
            sq_targets_section = (
                "thiết diện" in sq_low
                or "đường tròn giao tuyến" in sq_low
                or "giao tuyến" in sq_low
                or bool(re.search(r"(?:hình|đường)\s+tròn\s+\([A-ZΑ-Ω][0-9]*'?\)", sq_clean))
                or (
                    len(sub_quotes) > 1
                    and not re.search(r"(?:khối|hình|mặt)\s+(?:trụ|nón|cầu)", sq_low)
                    and (
                        "thiết diện" in gq_low
                        or "đường tròn giao tuyến" in gq_low
                        or "giao tuyến" in gq_low
                        or bool(re.search(r"(?:hình|đường)\s+tròn\s+\([A-ZΑ-Ω][0-9]*'?\)", goal_quote))
                    )
                )
            )
            gid = f"q{len(math_goals) + 1}"
            if re.search(r"t[ỉỷ]\s+số\s+thể\s+tích", sq_low) and has_subsolid:
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "volume_ratio",
                        "numerator_solid_id": "kn",
                        "denominator_solid_id": "s1",
                        "quote": goal_quote,
                    }
                )
            elif re.search(r"thể\s+tích(?:\s+của)?\s+(?:khối\s+nón\s+cụt|phần\s+còn\s+lại)", sq_low) and has_subsolid:
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "residual_volume",
                        "parent_solid_id": "s1",
                        "cut_solid_id": "kn",
                        "quote": goal_quote,
                    }
                )
            elif sq_targets_section and (
                derived_sections
                or (stype in _CURVED_AXIAL_KINDS and "thiết diện qua trục" in sq_low)
                or (diam_axial_endpoints is not None and _CONE_DIAM_SECTION_GOAL_PLANE_RE.search(sq_clean))
            ):
                if not derived_sections and stype in _CURVED_AXIAL_KINDS and "thiết diện qua trục" in sq_low:
                    derived_sections.append(
                        {
                            "section_id": "td",
                            "target_solid_id": "s1",
                            "plane_kind": "axial_section",
                            "section_shape": "polygon",
                            "quote": goal_quote,
                        }
                    )
                    sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": goal_quote})
                elif not derived_sections and diam_axial_endpoints is not None:
                    m_dp = _CONE_DIAM_SECTION_GOAL_PLANE_RE.search(sq_clean)
                    if not m_dp or not apex_or_top:
                        return None
                    p1_d, p2_d, diam_sq = diam_axial_endpoints
                    pts_raw = m_dp.group("pts") or m_dp.group("pts2") or ""
                    pts_toks = re.findall(r"[A-Z][0-9]*'*", pts_raw)
                    if len(pts_toks) != 3 or set(pts_toks) != {apex_or_top, p1_d, p2_d}:
                        return None
                    diam_sec_quote = f"{diam_sq.rstrip('. ')}. {goal_quote.rstrip('. ')}"
                    if diam_sec_quote not in problem_text:
                        diam_sec_quote = goal_quote
                    derived_sections.append(
                        {
                            "section_id": "td",
                            "target_solid_id": "s1",
                            "plane_kind": "axial_section",
                            "section_shape": "polygon",
                            "quote": diam_sec_quote,
                        }
                    )
                    sim_goals.append({"goal_id": f"sg{len(sim_goals) + 1}", "kind": "construct_plane_section", "target_section_id": "td", "quote": diam_sec_quote})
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
                        "quote": goal_quote,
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
                        "quote": goal_quote,
                    }
                )
        clause_records.append(_make_clause(len(clause_records), gs.rstrip(".,;: "), CLAUSE_MAPPED_GOAL, problem_text))

    if not math_goals and not derived_sections:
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
    sph_center = (m_named.groupdict().get("center") or "").strip() if m_named else ""
    sph_quote = (m.group("decl") if m_named else m.group("goal")).strip().rstrip(".,;: ")
    goal_quote = m.group("goal").strip().rstrip(".,;: ")
    if not sph_quote or sph_quote not in problem_text or not goal_quote or goal_quote not in problem_text:
        return None

    gtype = _goal_kind_from_phrase(m.group("qword"), "sphere")
    if gtype is None:
        return None
    measurements = [(gtype, goal_quote)]
    if second_quote := m.group("goal2"):
        second_kind = _goal_kind_from_phrase(m.group("qword2"), "sphere")
        if not resolve_p3_expansion_enabled() or second_kind is None or second_kind == gtype:
            return None
        measurements.append((second_kind, second_quote))

    # Ensure every original premise quote remains a verbatim substring of `problem_text`.
    for item in base_payload.get("premises") or ():
        if str(item.get("quote") or "") not in problem_text:
            return None
    for s_item in solids:
        if str(s_item.get("quote") or "") not in problem_text:
            return None

    sph_entry: dict[str, Any] = {
        "solid_id": "sph",
        "solid_type": "sphere",
        "notation": sph_not,
        rel_key: host_sid,
        "quote": sph_quote,
    }
    if sph_center:
        sph_entry["center"] = sph_center
    solids.append(sph_entry)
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
                "goal_id": f"q{index}",
                "kind": "measurement",
                "goal_type": kind,
                "solid_id": "sph",
                "target": {"solid": "sph"},
                "quote": quote,
            }
            for index, (kind, quote) in enumerate(measurements, 1)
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
    for _, quote in measurements:
        clauses.append(_make_clause(len(clauses), quote, CLAUSE_MAPPED_GOAL, problem_text))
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
        source_coverage=_coverage_report(
            probe_res.source_coverage.mapped_fact_clauses + 1, len(measurements), clauses
        ),
        reason_code=None,
        fallback_reason=None,
        parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
    )


def _try_lower_axial_sphere_composite(problem_text: str, t0: float) -> LocalParseResult | None:
    """Lower axial solid (`cylinder` / `cone`) + inscribed/circumscribed sphere composites (`is_axial_sphere_composite`)."""
    text = (problem_text or "").strip()
    if not text or re.search(r"\b(?:nếu|khi\s+đó|giả\s+sử|chứng\s+minh|thiết\s+diện)\b", text, re.IGNORECASE):
        return None
    if re.search(r"(?:hình|khối)\s+(?:chóp|tứ\s+diện|lăng\s+trụ|hộp|lập\s+phương)", text, re.IGNORECASE):
        return None
    sents = _split_curved_sentences(text)
    if len(sents) < 2:
        return None

    stem_quote = sents[0].rstrip(".,;: ")
    parsed_stem = _parse_curved_stem_spec(stem_quote)
    if parsed_stem is None:
        return None
    solid_spec, dim_tokens, _decl_not = parsed_stem
    stype = solid_spec["solid_type"]
    if stype not in _CURVED_AXIAL_KINDS:
        return None
    host_not = solid_spec["notation"]

    rest = sents[1:]
    sph_quote: str | None = None
    sph_not = "()"
    sph_center: str | None = None
    rel_key: str | None = None
    goal_sents: list[str] = []
    clause_records: list[dict[str, Any]] = [_make_clause(0, stem_quote, CLAUSE_MAPPED_FACT, problem_text)]

    m_sph_sent = _AXIAL_SPH_DECL_RE.match(rest[0]) if len(rest) >= 2 else None
    if m_sph_sent is not None:
        hk_kw = m_sph_sent.group("hk").lower()
        hk_type = _CURVED_KIND_CYLINDER if "trụ" in hk_kw else _CURVED_KIND_CONE
        if hk_type != stype:
            return None
        hnot = (m_sph_sent.group("hnot") or "").strip()
        if hnot and not re.fullmatch(r"đã\s+cho", hnot, re.IGNORECASE) and hnot != host_not:
            return None
        sph_quote = rest[0].rstrip(".,;: ")
        sph_not = (m_sph_sent.group("snot") or m_sph_sent.group("snot2") or "()").strip()
        sph_center = (m_sph_sent.group("center") or "").strip() or None
        rel_key = "circumscribes" if "ngoại" in m_sph_sent.group("rel").lower() else "inscribed_in"
        clause_records.append(_make_clause(1, sph_quote, CLAUSE_MAPPED_FACT, problem_text))
        goal_sents = rest[1:]
    else:
        goal_sents = rest

    if not goal_sents or not all(_STANDALONE_GOAL_RE.match(g) for g in goal_sents):
        return None

    math_goals: list[dict[str, Any]] = []
    for gs_raw in goal_sents:
        gs = gs_raw.strip()
        if not gs or gs not in problem_text:
            return None
        sub_quotes = [gs]
        if re.search(r"\bvà\b", gs, re.IGNORECASE) and not re.search(r"t[ỉỷ]\s+số", gs, re.IGNORECASE):
            cand_subs = [p.strip() for p in re.split(r"\s+\bvà\b\s+", gs, flags=re.IGNORECASE) if p.strip()]
            if len(cand_subs) >= 2 and all(sub in problem_text for sub in cand_subs):
                sub_quotes = cand_subs

        for sq in sub_quotes:
            sq_clean = sq.rstrip(".,;: ") if len(sub_quotes) == 1 and sq == gs else sq
            if sq_clean not in problem_text:
                sq_clean = sq
            gid = f"q{len(math_goals) + 1}"
            m_inl = _AXIAL_SPH_INLINE_PHRASE_RE.search(sq_clean)
            if m_inl is not None:
                hk_kw = m_inl.group("hk").lower()
                hk_type = _CURVED_KIND_CYLINDER if "trụ" in hk_kw else _CURVED_KIND_CONE
                if hk_type != stype:
                    return None
                hnot = (m_inl.group("hnot") or "").strip()
                if hnot and hnot != host_not:
                    return None
                cand_rel = "circumscribes" if "ngoại" in m_inl.group("rel").lower() else "inscribed_in"
                cand_not = (m_inl.group("snot") or "()").strip()
                cand_ctr = (m_inl.group("center") or "").strip() or None
                if rel_key is None:
                    rel_key = cand_rel
                    sph_not = cand_not
                    sph_center = cand_ctr
                    sph_quote = m_inl.group("phrase").strip().rstrip(".,;: ")
                elif rel_key != cand_rel:
                    return None
                gtype = _goal_kind_from_phrase(m_inl.group("qword"), "sphere")
                if gtype is None:
                    return None
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "measurement",
                        "goal_type": gtype,
                        "solid_id": "sph",
                        "target": {"solid": "sph"},
                        "quote": sq_clean,
                    }
                )
            elif re.search(r"\b(?:mặt|khối|hình)\s+cầu\b", sq_clean, re.IGNORECASE):
                if rel_key is None:
                    return None
                if sph_not != "()" and sph_not not in sq_clean:
                    return None
                gtype = _goal_kind_from_phrase(sq_clean, "sphere")
                if gtype is None:
                    return None
                math_goals.append(
                    {
                        "goal_id": gid,
                        "kind": "measurement",
                        "goal_type": gtype,
                        "solid_id": "sph",
                        "target": {"solid": "sph"},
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
                        "solid_id": "s1",
                        "target": {"solid": "s1"},
                        "quote": sq_clean,
                    }
                )
        clause_records.append(_make_clause(len(clause_records), gs.rstrip(".,;: "), CLAUSE_MAPPED_GOAL, problem_text))

    if rel_key is None or not sph_quote or sph_quote not in problem_text or not math_goals:
        return None

    sph_spec: dict[str, Any] = {
        "solid_id": "sph",
        "solid_type": "sphere",
        "notation": sph_not,
        rel_key: "s1",
        "quote": sph_quote,
    }
    if sph_center:
        sph_spec["center"] = sph_center

    length_unit = "a" if any("a" in v for v in dim_tokens) else "1"
    payload = {
        "schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": [solid_spec, sph_spec],
        "premises": [],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": stem_quote},
            {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": sph_quote},
        ],
        "math_goals": math_goals,
    }
    try:
        contract = parse_typed_fact_next_v2(payload)
    except TypedFactNextValidationError:
        return None

    r_val = solid_spec.get("radius")
    h_val = solid_spec.get("height")
    missing_dims = (r_val is None) or (h_val is None)
    return LocalParseResult(
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
        status=LOCAL_PARSE_AMBIGUOUS if missing_dims else LOCAL_PARSE_COMPLETE,
        payload=payload,
        parsed_contract=contract,
        ast={
            "lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION,
            "family": "axial_sphere_composite",
            "host_kind": stype,
            "host_solid": host_not,
            "sphere_relation": rel_key,
            "goals_count": len(math_goals),
        },
        source_coverage=_coverage_report(1 + (1 if m_sph_sent else 0), len(goal_sents), clause_records),
        reason_code="MISSING_DIMENSION" if missing_dims else None,
        fallback_reason=None,
        parse_latency_ms=(time.perf_counter() - t0) * 1000.0,
    )


def analyze_unnamed_curved_solid_request(problem_text: str) -> dict[str, Any]:
    """Recognize standalone unnamed curved solid prompts and classify fail-closed contract status (`CONTRACT_C1_UNNAMED_CURVED_SOLIDS`)."""
    text = (problem_text or "").strip()
    if not text:
        return {"matched": False}
    if re.search(r"(?:hình|khối)\s+(?:chóp(?!\s+cụt)|tứ\s+diện|lăng\s+trụ|hộp|lập\s+phương)", text, re.IGNORECASE):
        return {"matched": False}
    if re.search(r"nón\s+cụt|chóp\s+cụt|ngoại\s+tiếp|nội\s+tiếp", text, re.IGNORECASE):
        return {"matched": False}
    # If named notation `(S)` / `S.O` / named center or apex appears on first solid sentence, not C1 unnamed
    sents = _split_curved_sentences(text)
    if not sents:
        return {"matched": False}
    if re.search(r"\([A-Z][0-9]*'*\)|\b[A-Z][0-9]*'?\.[A-Z][0-9]*'?|\b(?:tâm|đỉnh)\s+[A-Z][0-9]*'*", sents[0]):
        return {"matched": False}
    prem_part = text
    m_g0 = _STANDALONE_GOAL_RE.search(text)
    if len(sents) > 1:
        prem_part = " ".join(s for s in sents if not _STANDALONE_GOAL_RE.match(s)) or sents[0]
    elif m_g0:
        prem_part = text[: m_g0.start()].strip() or text

    decl_matches = list(
        re.finditer(
            r"(?:^|[.,;?!]\s*|\b(?:cho|xét|một|với|và)\s+)(?:một\s+)?(?:(?:hình|khối)\s+(?P<k>nón|trụ)|(?:mặt|hình|khối)\s+(?P<kc>cầu))(?:\s+tròn\s+xoay)?\b",
            prem_part,
            re.IGNORECASE,
        )
    )
    if not decl_matches:
        return {"matched": False}

    kinds = [
        (_CURVED_KIND_CONE if (m.group("k") or "").lower() == "nón" else (_CURVED_KIND_CYLINDER if (m.group("k") or "").lower() == "trụ" else _CURVED_KIND_SPHERE))
        for m in decl_matches
    ]
    if len(kinds) >= 2:
        return {
            "matched": True,
            "solid_count": len(kinds),
            "solid_kinds": kinds,
            "reason_code": "AMBIGUOUS_REFERENCE",
            "waiting_contract_id": "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
            "detail": "multiple_unnamed_curved_solids",
        }
    stype = kinds[0]
    has_r = bool(_RADIUS_CLAUSE_RE.search(prem_part))
    has_h = bool(_HEIGHT_CLAUSE_RE.search(prem_part))
    missing = ([] if has_r else ["radius"]) + ([] if (stype == "sphere" or has_h) else ["height"])
    return {
        "matched": True,
        "solid_count": 1,
        "solid_kinds": kinds,
        "missing_fields": missing,
        "reason_code": "MISSING_DIMENSION" if missing else "BRIDGE_UNSUPPORTED_CURVED",
        "waiting_contract_id": "CONTRACT_C1_UNNAMED_CURVED_SOLIDS",
        "detail": "missing_unnamed_curved_dimension" if missing else "unnamed_curved_solid_requires_shared_contract",
    }


def analyze_standalone_frustum_request(problem_text: str) -> dict[str, Any]:
    """Recognize standalone frustum prompts (`nón cụt`, `chóp cụt`) awaiting `CONTRACT_C2_STANDALONE_FRUSTUMS`."""
    text = (problem_text or "").strip()
    if not text or not re.search(r"(?:nón|chóp)\s+cụt", text, re.IGNORECASE):
        return {"matched": False}
    if any(_CONE_SPLIT_SUBSOLID_RE.match(s) for s in _split_curved_sentences(text)):
        return {"matched": False}
    return {
        "matched": True,
        "reason_code": "BRIDGE_UNSUPPORTED_CURVED",
        "waiting_contract_id": "CONTRACT_C2_STANDALONE_FRUSTUMS",
        "detail": "standalone_frustum_requires_shared_contract",
    }


def analyze_unsupported_curved_quantity_request(problem_text: str) -> dict[str, Any]:
    """Recognize curved quantities outside `_CAU_CONG` awaiting `CONTRACT_C3_CURVED_QUANTITIES`."""
    text = (problem_text or "").strip()
    if not text or re.search(r"(?:hình|khối)\s+(?:chóp(?!\s+cụt)|tứ\s+diện|lăng\s+trụ|hộp|lập\s+phương)", text, re.IGNORECASE):
        return {"matched": False}
    if not re.search(r"(?:hình|khối|mặt)\s+(?:nón|trụ|cầu)", text, re.IGNORECASE):
        return {"matched": False}
    m = re.search(
        r"\b(?P<kw>đường\s+sinh|nửa\s+góc\s+ở\s+đỉnh|góc\s+ở\s+đỉnh|đường\s+kính|t[ỉỷ]\s+số\s+bán\s+kính)\b",
        text,
        re.IGNORECASE,
    )
    if not m:
        return {"matched": False}
    if (
        m.group("kw").lower().replace("  ", " ") == "đường kính"
        and _has_cone_base_diameter_axial_form(text)
        and not re.search(r"\b(?:đường\s+sinh|nửa\s+góc\s+ở\s+đỉnh|góc\s+ở\s+đỉnh|t[ỉỷ]\s+số\s+bán\s+kính)\b", text, re.IGNORECASE)
    ):
        return {"matched": False}
    return {
        "matched": True,
        "keyword": m.group("kw"),
        "reason_code": "BRIDGE_UNSUPPORTED_CURVED",
        "waiting_contract_id": "CONTRACT_C3_CURVED_QUANTITIES",
        "detail": "curved_quantity_outside_source_gate_contract",
    }


def analyze_unsupported_composite_request(problem_text: str) -> dict[str, Any]:
    """Recognize unsupported curved composite / tangency / similarity prompts awaiting `CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS`."""
    text = (problem_text or "").strip()
    if not text or not re.search(r"(?:hình|khối|mặt)\s+(?:nón|trụ|cầu)", text, re.IGNORECASE):
        return {"matched": False}
    if re.search(
        r"(?:tiếp\s+xúc\s+(?:ngoài|trong|với\s+nhau|nhau)|t[ỉỷ]\s+số\s+diện\s+tích|đồng\s+dạng|"
        r"(?:hình|khối)\s+trụ\s+nội\s+tiếp\s+(?:hình|khối)\s+nón|"
        r"(?:hình|khối)\s+nón\s+nội\s+tiếp\s+(?:hình|khối)\s+trụ)",
        text,
        re.IGNORECASE,
    ):
        return {
            "matched": True,
            "reason_code": "BRIDGE_UNSUPPORTED_CURVED_COMPOSITE",
            "waiting_contract_id": "CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS",
            "detail": "curved_composite_or_similarity_requires_shared_contract",
        }
    return {"matched": False}


def analyze_conditional_curved_request(problem_text: str) -> dict[str, Any]:
    """Keep conditional curved prompts fail-closed as `CONDITIONAL_CLAUSE` (`CONTRACT_C5_SOURCE_GATE_PHRASINGS`)."""
    text = (problem_text or "").strip()
    if not text or not re.search(r"(?:hình|khối|mặt)\s+(?:nón|trụ|cầu)", text, re.IGNORECASE):
        return {"matched": False}
    if re.search(r"\b(?:nếu|giả\s+sử|với\s+điều\s+kiện)\b", text, re.IGNORECASE):
        return {
            "matched": True,
            "reason_code": "CONDITIONAL_CLAUSE",
            "waiting_contract_id": "CONTRACT_C5_SOURCE_GATE_PHRASINGS",
            "detail": "conditional_curved_premise_refused_fail_closed",
        }
    return {"matched": False}


def _make_contract_refusal_result(problem_text: str, diag: dict[str, Any], t0: float) -> LocalParseResult:
    rc = str(diag.get("reason_code") or "BRIDGE_UNSUPPORTED_CURVED")
    cid = str(diag.get("waiting_contract_id") or "")
    status = LOCAL_PARSE_AMBIGUOUS if rc in ("AMBIGUOUS_REFERENCE", "MISSING_DIMENSION") else LOCAL_PARSE_UNSUPPORTED
    return LocalParseResult(
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
        status=status,
        payload=None,
        parsed_contract=None,
        ast={
            "lowering": LOCAL_CURVED_SPHERE_LOWERING_VERSION,
            "waiting_contract_id": cid,
            "contract_diagnostic": diag,
        },
        source_coverage=_coverage_report(0, 0, [_make_clause(0, problem_text, CLAUSE_BENIGN_DISCOURSE, problem_text)]),
        reason_code=rc,
        fallback_reason=cid or rc,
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
    res_ax = _try_lower_axial_sphere_composite(problem_text, t0)
    if res_ax is not None:
        return res_ax
    res_host = _try_lower_hosted_polyhedral_sphere(problem_text, t0)
    if res_host is not None:
        return res_host
    if resolve_p3_expansion_enabled():
        for analyzer in (
            analyze_conditional_curved_request,
            analyze_standalone_frustum_request,
            analyze_unsupported_composite_request,
            analyze_unsupported_curved_quantity_request,
            analyze_unnamed_curved_solid_request,
        ):
            diag = analyzer(problem_text)
            if diag.get("matched"):
                return _make_contract_refusal_result(problem_text, diag, t0)
    return None
