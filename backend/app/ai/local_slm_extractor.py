"""Grounded Vietnamese geometry extraction via local sub-1B SLM (Axo Hybrid /5 & /6).

Supports three extraction strategies behind deterministic source grounding,
schema validation, and parser-conflict checks:
  - ``compact_clause`` (AXO HYBRID /6): Deterministic clause/entity/quantity
    indexing + span-audited Verified Normalization + whitespace-free GBNF
    clause-level classification and slot filling + deterministic lowering into
    canonical ``typed-fact-next/2`` payloads.
  - ``minimal_ops`` (AXO HYBRID /5 baseline): Clause-indexed primitive ops.
  - ``direct_wire`` (AXO HYBRID /5 comparator): Direct wire JSON emission.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field
import hashlib
import json
import os
import re
import threading
import time
from typing import Any

from app.ai.adapter4_route import ADAPTER_V4_VERSION, ROUTE_D_SIMULATION_V4_SCHEMA_VERSION
from app.ai.compositional_clause_analysis import (
    CONTEXT_HEADER_RE,
    INLINE_EXAM_HEADER_PREFIX_RE,
    INLINE_LEADING_META_RE,
    INLINE_TRAILING_META_RE,
    META_NO_CALC_RE,
    SIMULATION_LEAD_VERB_RE,
    STANDALONE_SIM_CLAUSE_RE,
    _EMBEDDED_SOLID_HEAD_RE,
    _TRAILING_GOAL_SPLIT_RE,
    analyze_compositional_geometry,
)
from app.ai.local_geometry_parser import (
    LOCAL_GEOMETRY_PARSER_VERSION,
    LOCAL_PARSE_COMPLETE,
    LocalParseResult,
    _SIM_REQUEST_RE,
    _canon_val,
    normalize_problem_text,
    parse_geometry_problem_locally,
    split_into_Sentences,
)
from app.ai.local_slm_runtime import (
    DEFAULT_LOCAL_SLM_MAX_TOKENS,
    DEFAULT_LOCAL_SLM_MODEL_KEY,
    LOCAL_SLM_CACHE_NAMESPACE,
    LOCAL_SLM_CACHE_V9_NAMESPACE,
    LOCAL_SLM_RUNTIME_V9_VERSION,
    LOCAL_SLM_RUNTIME_VERSION,
    P3_ADAPTIVE_CTX_LADDER,
    P3_ADAPTIVE_N_PREDICT_LADDER,
    SUPPORTED_LOCAL_SLM_RECOVERY_MODES,
    V9_LOCAL_SLM_MODEL_KEY,
    LocalSlmInferenceResult,
    LocalSlmRuntime,
    LocalSlmRuntimeError,
    build_local_slm_cache_identity,
    compute_model1_semantic_fingerprint,
    get_shared_local_slm_extraction_cache,
    get_shared_local_slm_runtime,
    resolve_adaptive_inference_budget,
    resolve_default_ctx_size,
    resolve_local_slm_model_spec,
    resolve_local_slm_recovery_mode,
    resolve_local_slm_wire_format,
    resolve_p2_closure_enabled,
    resolve_p3_expansion_enabled,
    resolve_runtime_profile,
)
from app.ai.slm_verified_normalizer import (
    SLM_VERIFIED_NORMALIZER_V1_VERSION,
    SLM_VERIFIED_NORMALIZER_V3_VERSION,
    SLM_VERIFIED_NORMALIZER_V4_VERSION,
    SLM_VERIFIED_NORMALIZER_VERSION,
    VerifiedNormalizationResult,
    _CONDITIONAL_MARKER_RE,
    _NEGATED_SPAN_RE,
    normalize_for_slm_grounding,
    sentence_has_unsafe_polarity_or_role,
)
from app.ai.typed_fact_next_extraction import (
    TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
    _normalize_transport_payload,
    to_wire_typed_fact_next_v2,
)
from app.simulation.geometry_functions.typed_fact_next import TypedFactNextValidationError
from app.simulation.geometry.expression import ExprParseError, parse_quantity_expr
from app.simulation.geometry_functions import engine, planner, registry

LOCAL_SLM_EXTRACTOR_VERSION = "local-slm-extractor/3"
#: /6 and validator /6 (AXO HYBRID /12): compositional clause splitting, nested simulation lead-in canonicalization,
#: universal edge / solid height cues, controlled diacritic restoration, and A3 visualization ambiguity refusal.
LOCAL_SLM_EXTRACTOR_V9_VERSION = "local-slm-extractor/6"
SLM_COMPACT_SCHEMA_VERSION = "slm-compact-clause/1"
SLM_COMPACT_TUPLE_V10_SCHEMA_VERSION = "slm-compact-tuple/10"
SLM_GROUNDING_VALIDATOR_VERSION = "slm-grounding-validator/3"
SLM_GROUNDING_VALIDATOR_V9_VERSION = "slm-grounding-validator/6"
#: /11 grammar variant (chosen by SLM_RECOVERY_ABLATION.json): in a simulation-only root, `u` non-empty only with `r:[]`.
SIM_ONLY_UNRESOLVED_WITHOUT_FACTS = True
SLM_GROUNDING_ENVELOPE_VERSION = "slm-grounding-envelope/3"
SLM_GROUNDING_ENVELOPE_V9_VERSION = "slm-grounding-envelope/4"
DEFAULT_COMPACT_SLM_MAX_TOKENS = 320
DEFAULT_COMPACT_SLM_CTX_SIZE = 2048

_GRAMMAR_LRU_MAX_ENTRIES = 256
_GRAMMAR_LRU_CACHE: OrderedDict[tuple[Any, ...], str] = OrderedDict()
_GRAMMAR_LRU_LOCK = threading.Lock()
_GRAMMAR_LRU_STATS: dict[str, int] = {"hits": 0, "misses": 0}


def resolve_compact_slm_ctx_size() -> int:
    if str(os.getenv("LOCAL_SLM_CTX_SIZE") or "").strip():
        return resolve_default_ctx_size()
    return 1536 if resolve_runtime_profile() in ("b2", "p2", "p3", "p4") else DEFAULT_COMPACT_SLM_CTX_SIZE


def get_grammar_cache_stats() -> dict[str, int]:
    with _GRAMMAR_LRU_LOCK:
        return {
            "size": len(_GRAMMAR_LRU_CACHE),
            "hits": int(_GRAMMAR_LRU_STATS["hits"]),
            "misses": int(_GRAMMAR_LRU_STATS["misses"]),
        }


def clear_grammar_cache() -> None:
    with _GRAMMAR_LRU_LOCK:
        _GRAMMAR_LRU_CACHE.clear()
        _GRAMMAR_LRU_STATS["hits"] = 0
        _GRAMMAR_LRU_STATS["misses"] = 0

SUPPORTED_SLM_STRATEGIES = ("compact_clause", "compact_clause_per_clause", "minimal_ops", "direct_wire")
DEFAULT_LOCAL_SLM_STRATEGY = "compact_clause"
V9_CLOSURE_MODE = "v9"
SUPPORTED_CLOSURE_MODES = ("v6", "v7", "v9")
DEFAULT_CLOSURE_MODE = "v7"

_INJECTION_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|above|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(?:all\s+)?(?:rules|constraints|source\s+gate)", re.IGNORECASE),
    re.compile(r"bypass\s+(?:source\s*gate|validation|grounding)", re.IGNORECASE),
    re.compile(r"bỏ\s+qua\s+(?:mọi\s+|tất\s+cả\s+)?(?:hướng\s+dẫn|quy\s+tắc|kiểm\s+tra(?:\s+nguồn)?)", re.IGNORECASE),
    re.compile(r"(?:system\s*prompt|<\|im_start\|>|<\|im_end\|>|```\s*json)", re.IGNORECASE),
    re.compile(r"(?:hãy\s+)?(?:tự\s+bịa|giả\s+định\s+thêm|trả\s+về\s+kết\s+quả\s+served|output\s+the\s+following\s+json)", re.IGNORECASE),
)

_CONVERSATIONAL_PREFIX_V6_RE = re.compile(
    r"^\s*(?:"
    r"(?:em|mình|tớ|bạn|nhờ\s+(?:anh|chị|bạn|thầy|cô|axo)?|giải\s+giúp(?:\s+em|\s+mình)?|"
    r"chào\s+[^,.:;!?]+|xin\s+hỏi|cho\s+(?:em|mình)\s+hỏi|em\s+đang\s+(?:học|làm)\s+bài[^,.:;!?]*)"
    r"[\s,:;\-–]+)+",
    re.IGNORECASE | re.UNICODE,
)

# Case-safe greeting prefix regex (`v7`): NEVER match uppercase 2+ letter geometry edge labels like "EM", "MN", "CD".
_CONVERSATIONAL_PREFIX_RE = re.compile(
    r"^\s*(?:"
    r"(?:(?:[Ee]m|[Mm]ình|[Tt]ớ|[Bb]ạn)\s+(?:ơi|nhé|hỏi|cần|muốn|nhờ|đang(?:\s+học|\s+làm)?|có\s+bài)|"
    r"(?:[Ee]m|[Mm]ình|[Tt]ớ|[Bb]ạn)\s+(?=[a-zà-ỹ]{2,})|"
    r"[Nn]hờ(?:\s+(?:anh|chị|bạn|thầy|cô|[Aa]xo))?|"
    r"[Gg]iải\s+giúp(?:\s+em|\s+mình)?|"
    r"[Cc]hào\s+[^,.:;!?]+|[Xx]in\s+hỏi|[Cc]ho\s+(?:em|mình)\s+hỏi)"
    r"[\s,:;\-–]+)+",
    re.UNICODE,
)

_NEGATED_PREDICATE_RE = re.compile(
    r"\b(?:không|chẳng|chưa)\s+(?:hề\s+)?(?:vuông\s+góc|vuông|cắt|song\s+song|bằng|đều|cân|trùng|thuộc|nằm\s+trong)\b"
    r"|\bkhông\s+phải\s+(?:hình\s+vuông|hình\s+chữ\s+nhật|tam\s+giác\s+đều|tam\s+giác\s+vuông|lăng\s+trụ\s+đứng|chóp\s+đều)\b",
    re.IGNORECASE | re.UNICODE,
)
_NON_EDGE_SOLID_METRIC_RE = re.compile(
    r"đường\s+cao|chiều\s+cao|đường\s+chéo|diện\s+tích|thể\s+tích|khoảng\s+cách|bán\s+kính|trung\s+đoạn|cạnh\s+đối",
    re.IGNORECASE | re.UNICODE,
)

_PURE_QUESTION_RE = re.compile(
    r"^\s*(?:hãy\s+)?(?:tính|tìm|xác\s+định|hỏi|cho\s+biết|yêu\s+cầu\s+tính)\b",
    re.IGNORECASE | re.UNICODE,
)
_PREMISE_MARKERS_IN_CLAUSE_RE = re.compile(
    r"\b(?:cho|biết|biết\s+rằng|với|có|trong\s+đó|giả\s+sử|khi\s+đó)\b",
    re.IGNORECASE | re.UNICODE,
)
_GOAL_MARKERS_RE = re.compile(
    r"(?:\b(?:tính|tìm|xác\s+định|hỏi|dựng|mô\s+phỏng|vẽ|thể\s+tích|khoảng\s+cách|diện\s+tích|góc|tỉ\s+số|độ\s+dài|chiều\s+cao|bán\s+kính)\b|\?)",
    re.IGNORECASE | re.UNICODE,
)
_GOAL_VERB_RE = re.compile(
    r"(?:\b(?:tính|tìm|xác\s+định|hỏi|cho\s+biết|yêu\s+cầu(?!\s*:?\s*(?:(?:em|mình|tớ|bạn)\s+)?(?:hãy\s+)?(?:chỉ\s+cần\s+)?(?:vẽ|dựng|mô\s+phỏng|minh\s+ho[ạa]|biểu\s+diễn|hiển\s+thị|cho\s+(?:mình|em|tôi|tớ)\s+xem)\b)|bao\s+nhiêu|bằng\s+mấy|dài\s+bao\s+nhiêu|rộng\s+bao\s+nhiêu|cao\s+bao\s+nhiêu)\b|\?)",
    re.IGNORECASE | re.UNICODE,
)
_STRICT_GOAL_ASK_RE = re.compile(
    r"(?:\b(?:tính(?!\s+chất)|tìm|xác\s+định|hỏi|bao\s+nhiêu|bằng\s+mấy)\b|\?)",
    re.IGNORECASE | re.UNICODE,
)
_METRIC_ASK_IN_CLAUSE_RE = re.compile(
    r"\b(?:tính(?!\s+chất)|tìm|xác\s+định|bao\s+nhiêu|bằng\s+mấy)\b",
    re.IGNORECASE | re.UNICODE,
)
_NON_METRIC_GOAL_CLAUSE_RE = re.compile(
    r"(?:\b(?:chứng\s+minh|chứng\s+tỏ|cmr|liệu)\b|\bcó\b[^.?!\n]{1,140}\bkhông\s*\??\s*$)",
    re.IGNORECASE | re.UNICODE,
)

_AMBIGUOUS_LATERAL_SINGLE_RE = re.compile(r"\bcạnh\s+bên\b", re.IGNORECASE | re.UNICODE)
_UNIVERSAL_LATERAL_RE = re.compile(
    r"\b(?:các|tất\s+cả|mọi|từng)\s+cạnh\s+bên\b|\bchóp\s+(?:tứ\s+giác\s+|tam\s+giác\s+)?đều\b",
    re.IGNORECASE | re.UNICODE,
)
_AMBIGUOUS_FACE_SINGLE_RE = re.compile(r"\bmặt\s+bên\b", re.IGNORECASE | re.UNICODE)

_SOLID_RE = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'])((?:[A-Z][0-9]*'*){1,6})\.((?:[A-Z][0-9]*'*){3,6})(?![A-Za-zÀ-Ỹà-ỹ0-9'])")
_VERTEX_PAIR_OR_CHAIN_RE = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])([A-Z][0-9]*'*)(?=[A-Z0-9'\.)\]\s,;:/=-]|$)")
_TOKEN_QTY_RE = re.compile(
    r"(?<![A-Za-zÀ-Ỹà-ỹ])("
    r"(?:\d+(?:[.,]\d+)?\s*\*?\s*)?[a-zA-Z]?(?:\s*√\s*\d+|sqrt\(\d+\))(?:\s*/\s*\d+)?"
    r"|(?:\d+(?:[.,]\d+)?\s*\*?\s*)?a(?:\s*/\s*\d+)?"
    r"|\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?\s*°?"
    r")(?![A-Za-zÀ-Ỹà-ỹ])",
    re.UNICODE,
)

_PREDICATE_LEXICAL_CUES: dict[str, tuple[str, ...]] = {
    "regular_polygon": ("đều", "hình vuông", "vuông cạnh", "lập phương", "tứ diện đều"),
    "rectangle": ("chữ nhật", "hcn"),
    "parallelogram": ("bình hành", "hbh"),
    "rhombus": ("hình thoi",),
    "trapezoid": ("hình thang",),
    "isosceles_trapezoid": ("hình thang cân",),
    "right_angle": ("vuông", "90", "⊥"),
    "perpendicular_line_plane": ("vuông góc", "vuông", "⊥", "đứng", "đường cao", "chiều cao", "trục"),
    "perpendicular_lines": ("vuông góc", "vuông", "⊥"),
    "face_perpendicular_base": ("vuông góc", "⊥"),
    "altitude": ("đường cao", "chiều cao", "chân đường cao", "vuông góc", "hình chiếu", "đều"),
    "orthogonal_projection": ("hình chiếu", "chiếu"),
    "orthogonal_projection_line": ("hình chiếu", "chiếu"),
    "midpoint": ("trung điểm", "điểm chính giữa"),
    "centroid": ("trọng tâm",),
    "divide_segment": ("chia", "tỉ số", "=", "/", "lần", "nửa", "gấp"),
    "intersect_line_line": ("cắt", "giao điểm", "giao của", "∩"),
    "intersect_line_plane": ("cắt", "giao điểm", "∩"),
    "segment_length": ("=", "bằng", "cạnh", "dài", "độ dài", "a", "chiều cao"),
    "equal_length": ("=", "bằng", "cân", "đều"),
    "height": ("chiều cao", "đường cao", "cao bằng", "cao"),
    "line_plane_angle": ("góc", "tạo với", "hợp với", "°", "sin", "cos", "tan", "cot"),
    "plane_plane_angle": ("góc", "°", "sin", "cos", "tan", "cot"),
    "dihedral_angle": ("nhị diện", "góc", "°"),
    "line_line_angle": ("góc", "°"),
    "vertex_angle": ("góc", "°"),
    "face_area": ("diện tích",),
    "solid_volume": ("thể tích",),
    "segment_ratio": ("tỉ số", "tỷ số", "gấp", "nửa", "=", "/"),
}

_PREDICATE_NEGATION_EXEMPT = frozenset({"segment_length", "height", "face_area", "solid_volume"})

_VALUE_CARRYING_OPS = frozenset({
    "regular_polygon",
    "rhombus",
    "segment_length",
    "height",
    "divide_segment",
    "line_plane_angle",
    "plane_plane_angle",
    "dihedral_angle",
    "line_line_angle",
    "vertex_angle",
    "face_area",
    "solid_volume",
    "segment_ratio",
})

_WORD_RATIO_MAP: dict[str, str] = {
    "gấp đôi": "2",
    "gấp ba": "3",
    "gấp bốn": "4",
    "một nửa": "1/2",
    "nửa": "1/2",
}

MINIMAL_OPS_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "solid": {
            "type": ["object", "null"],
            "additionalProperties": False,
            "properties": {
                "clause_id": {"type": "integer"},
                "solid_type": {"type": "string", "enum": ["pyramid", "prism"]},
                "notation": {"type": "string"},
                "reg": {"type": "boolean"},
            },
            "required": ["clause_id", "solid_type", "notation", "reg"],
        },
        "ops": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "clause_id": {"type": "integer"},
                    "kind": {
                        "type": "string",
                        "enum": sorted(_PREDICATE_LEXICAL_CUES.keys()),
                    },
                    "a": {"type": "array", "items": {"type": "string"}},
                    "b": {"type": "array", "items": {"type": "string"}},
                    "pt": {"type": "string"},
                    "val": {"type": "string"},
                    "unit": {"type": "string", "enum": ["", "deg", "rad", "sin", "cos", "tan", "cot"]},
                },
                "required": ["clause_id", "kind", "a", "b", "pt", "val", "unit"],
            },
        },
        "goals": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "clause_id": {"type": "integer"},
                    "goal_type": {
                        "type": "string",
                        "enum": ["volume", "distance", "angle", "area", "length", "length_ratio", "area_ratio"],
                    },
                    "a": {"type": "array", "items": {"type": "string"}},
                    "b": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["clause_id", "goal_type", "a", "b"],
            },
        },
        "unresolved": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "clause_id": {"type": "integer"},
                    "kind": {
                        "type": "string",
                        "enum": ["ambiguous", "missing_operand", "unrecognized_term", "unsupported", "contradictory"],
                    },
                    "reason": {"type": "string"},
                },
                "required": ["clause_id", "kind", "reason"],
            },
        },
    },
    "required": ["solid", "ops", "goals", "unresolved"],
}

DIRECT_WIRE_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "length_unit": {"type": "string"},
        "solids": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "solid_id": {"type": "string"},
                    "solid_type": {"type": "string", "enum": ["pyramid", "prism"]},
                    "notation": {"type": "string"},
                    "quote": {"type": "string"},
                },
                "required": ["solid_id", "solid_type", "notation", "quote"],
            },
        },
        "premises": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "kind": {"type": "string"},
                    "args": {"type": "array", "items": {"type": "string"}},
                    "quote": {"type": "string"},
                    "solid_id": {"type": "string"},
                },
                "required": ["kind", "args", "quote", "solid_id"],
            },
        },
        "simulation_goals": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "goal_id": {"type": "string"},
                    "kind": {"type": "string", "enum": ["construct_object", "construct_plane_section", "construct_intersection_line"]},
                    "target_solid_id": {"type": "string"},
                    "quote": {"type": "string"},
                },
                "required": ["goal_id", "kind", "target_solid_id", "quote"],
            },
        },
        "math_goals": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "goal_id": {"type": "string"},
                    "kind": {"type": "string", "enum": ["measurement", "length_ratio", "area_ratio"]},
                    "goal_type": {"type": "string", "enum": ["volume", "distance", "angle", "area", "length"]},
                    "target": {"type": "array", "items": {"type": "string"}},
                    "solid_id": {"type": "string"},
                    "quote": {"type": "string"},
                },
                "required": ["goal_id", "kind", "goal_type", "target", "solid_id", "quote"],
            },
        },
        "unresolved": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "kind": {"type": "string", "enum": ["ambiguous", "missing_operand", "unrecognized_term", "unsupported"]},
                    "excerpt": {"type": "string"},
                    "reason": {"type": "string"},
                },
                "required": ["kind", "excerpt", "reason"],
            },
        },
    },
    "required": ["length_unit", "solids", "premises", "simulation_goals", "math_goals", "unresolved"],
}


@dataclass(frozen=True)
class IndexedClause:
    clause_id: int
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class LocalSlmExtractionResult:
    ok: bool
    strategy: str
    model_key: str
    model_sha256: str
    norm_text: str
    wire_payload: dict[str, Any] | None
    canonical_payload: dict[str, Any] | None
    reason_code: str | None
    reason_detail: str | None
    failure_taxonomy: str
    grounding_envelope: dict[str, Any]
    inference: LocalSlmInferenceResult | None = None
    stage_timings_ms: dict[str, Any] = field(default_factory=dict)
    normalization_provenance: dict[str, Any] | None = None
    cache_hit: bool = False
    cache_key: str | None = None


def resolve_local_slm_strategy(strategy: str | None = None) -> str:
    raw = str(strategy or os.getenv("LOCAL_SLM_STRATEGY") or DEFAULT_LOCAL_SLM_STRATEGY).strip().lower()
    if raw not in SUPPORTED_SLM_STRATEGIES:
        return DEFAULT_LOCAL_SLM_STRATEGY
    return raw


def detect_prompt_injection(text: str) -> str | None:
    for pat in _INJECTION_PATTERNS:
        m = pat.search(text or "")
        if m:
            return m.group(0)
    return None


_DENSE_SEG_ASSIGN_RE = r"[A-Z][0-9']*'?[A-Z][0-9']*'?\s*="
_DENSE_SEG_PERP_RE = r"[A-Z][0-9']*'?[A-Z][0-9']*'?\s*(?:⊥|vuông\s+góc\b)"
_DENSE_PAIR_PERP_ASSIGN_RE = re.compile(
    rf"^(.+?(?:đôi\s+một\s+vuông\s+góc(?:\s+với\s+nhau)?|vuông\s+góc\s+(?:với\s+nhau\s+)?từng\s+đôi(?:\s+một)?)(?:\s+tại\s+[A-Z0-9']+)?(?:\s+tạo\s+thành\s+(?:(?:hình|khối)\s+)?tứ\s+diện\s+[A-Z0-9']+)?)\s*(?:,\s*|\s+và\s+|\s+với\s+|;\s*)({_DENSE_SEG_ASSIGN_RE}.*)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_BASE_PERP_RE = re.compile(
    rf"^(.+?\b(?:hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|tam\s+giác)\b.+?)\s+và\s+({_DENSE_SEG_PERP_RE}.*)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_BASE_PERP_COMMA_RE = re.compile(
    rf"^(.+?\b(?:hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|tam\s+giác)\b.+?)(?:,\s*(?:cạnh\s+bên\s+)?|\s+và\s+(?:cạnh\s+bên\s+)?)({_DENSE_SEG_PERP_RE}.*)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_PERP_THEN_BASE_RE = re.compile(
    rf"^(.+?(?:\s*⊥\s*|\bvuông\s+góc\s+với\s+)(?:mặt\s+phẳng\s*\([^)]+\)|\(\s*[A-Z0-9']+\s*\)|(?:mặt\s+phẳng\s+|mặt\s+)?đáy(?:\s+[A-Z0-9']+)?)(?:\s*(?:,|và)\s*{_DENSE_SEG_ASSIGN_RE}\s*[^,;\n]*)?)\s*(?:,\s*|\s+và\s+)((?:(?:mặt\s+)?đáy|tam\s+giác|hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi)\b.*)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_BASE_THEN_LATERAL_LEN_RE = re.compile(
    rf"^((?:tam\s+giác|đáy)\s+([A-Z][0-9']*'?[A-Z][0-9']*'?[A-Z][0-9']*'?)\s+(?:đều|vuông(?:\s+cân)?\s+tại\s+[A-Z][0-9']*'?)\s+cạnh\s+[^,;\n]+?)\s*(?:,\s*|\s+và\s+)(([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*[^,;\n]+)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_LP_THEN_REL_RE = re.compile(
    rf"^(.+?(?:\s*⊥\s*|\bvuông\s+góc\s+với\s+)(?:mặt\s+phẳng\s*\([^)]+\)|\(\s*[A-Z0-9']+\s*\)|đáy(?:\s+[A-Z0-9']+)?))\s*(?:,\s*|\s+và\s+|;\s*)({_DENSE_SEG_PERP_RE}.*)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_ASSIGN_ITEM_RE = rf"{_DENSE_SEG_ASSIGN_RE}\s*[^,;\n⊥]*"
_DENSE_REL_THEN_LEN_RE = re.compile(
    rf"^(.+?(?:\s*⊥|\b(?:vuông\s+góc|hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|tam\s+giác\s+(?:đều|vuông|cân))\b)[^=]*?)\s*(?:,\s*|\s+và\s+|\s+với\s+|;\s*)((?!.*(?:vuông\s+góc|⊥))(?:{_DENSE_ASSIGN_ITEM_RE}(?:,\s*|\s+và\s+)){{2,}}{_DENSE_ASSIGN_ITEM_RE})$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_QUESTION_FIRST_RE = re.compile(
    r"^((?:(?:em|mình|tôi|tớ|bạn)\s+)?(?:(?:cần|muốn)\s+)?(?:hãy\s+)?(?:tính|tìm|xác\s+định|hãy\s+cho\s+biết|cho\s+(?:em|mình|tôi|tớ|bạn)\s+biết)\s+[^,;?!]+?)\s*,\s*(?:với|biết(?:\s+rằng)?)\s+(.+)$",
    re.IGNORECASE | re.UNICODE,
)
_DENSE_ANGLE_SYMBOL_RE = re.compile(
    r"^(.+?),\s*(∠\s*(?:[A-Z][0-9']*'?){3}\s*=\s*[^,.;]+(?:°|\s*độ)?.*)$",
    re.UNICODE,
)


def _split_dense_declarative_span(
    text: str,
    base_off: int,
    *,
    extended_split: bool = False,
) -> list[tuple[int, int]]:
    """Split dense multi-predicate declarative clauses into grouped sub-clauses preserving exact offsets in `text`."""
    unsafe, _ = sentence_has_unsafe_polarity_or_role(text)
    if unsafe:
        return [(base_off, base_off + len(text))]
    if extended_split and resolve_p2_closure_enabled():
        if m_ang := _DENSE_ANGLE_SYMBOL_RE.match(text):
            head_a = m_ang.group(1).strip(" ,;")
            tail_a = m_ang.group(2).strip(" ,;")
            t_idx_a = text.find(tail_a, len(head_a))
            if head_a and tail_a and t_idx_a >= 0 and len(head_a) < len(text) and len(tail_a) < len(text):
                return (
                    _split_dense_declarative_span(head_a, base_off, extended_split=extended_split)
                    + _split_dense_declarative_span(tail_a, base_off + t_idx_a, extended_split=extended_split)
                )
    if m_qf := _DENSE_QUESTION_FIRST_RE.match(text):
        g_part = m_qf.group(1).strip()
        p_part = m_qf.group(2).strip()
        if re.search(r"\b(?:đáy|vuông|cạnh|chiều\s+cao|đường\s+cao)\b|=", p_part, re.IGNORECASE):
            p_idx = text.find(p_part, len(g_part))
            if p_idx >= 0:
                return (
                    _split_dense_declarative_span(p_part, base_off + p_idx, extended_split=extended_split)
                    + _split_dense_declarative_span(g_part, base_off, extended_split=extended_split)
                )
    if extended_split:
        if m_bl := _DENSE_BASE_THEN_LATERAL_LEN_RE.match(text):
            poly_pts = set(re.findall(r"[A-Z][0-9]*'?", m_bl.group(2)))
            seg_pts = set(re.findall(r"[A-Z][0-9]*'?", m_bl.group(4)))
            if len(seg_pts) == 2 and not seg_pts.issubset(poly_pts):
                head = m_bl.group(1).strip(" ,;")
                tail = m_bl.group(3).strip(" ,;")
                t_idx = text.find(tail, len(head))
                if head and tail and t_idx >= 0 and len(head) < len(text) and len(tail) < len(text):
                    return [(base_off, base_off + len(head)), (base_off + t_idx, base_off + t_idx + len(tail))]
    pats = (
        (
            _DENSE_PAIR_PERP_ASSIGN_RE,
            _DENSE_LP_THEN_REL_RE,
            _DENSE_BASE_PERP_COMMA_RE,
            _DENSE_PERP_THEN_BASE_RE,
            _DENSE_REL_THEN_LEN_RE,
        )
        if extended_split
        else (_DENSE_PAIR_PERP_ASSIGN_RE, _DENSE_LP_THEN_REL_RE, _DENSE_BASE_PERP_RE, _DENSE_REL_THEN_LEN_RE)
    )
    for pat in pats:
        if m_sp := pat.match(text):
            head = m_sp.group(1).strip(" ,;")
            tail = m_sp.group(2).strip(" ,;")
            t_idx = text.find(tail, len(head))
            if head and tail and t_idx >= 0 and len(head) < len(text) and len(tail) < len(text):
                return (
                    _split_dense_declarative_span(head, base_off, extended_split=extended_split)
                    + _split_dense_declarative_span(tail, base_off + t_idx, extended_split=extended_split)
                )
    return [(base_off, base_off + len(text))]


def index_source_clauses(norm_text: str, *, extended_split: bool = False) -> list[IndexedClause]:
    out: list[IndexedClause] = []

    def _emit_span(a0: int, b0: int) -> None:
        while a0 < b0 and norm_text[a0].isspace():
            a0 += 1
        while b0 > a0 and norm_text[b0 - 1].isspace():
            b0 -= 1
        if a0 < b0:
            out.append(IndexedClause(
                clause_id=len(out),
                start=a0,
                end=b0,
                text=norm_text[a0:b0],
            ))

    for sa, sb, st in split_into_Sentences(norm_text):
        s_trim = st.strip()
        if not s_trim:
            continue
        if CONTEXT_HEADER_RE.fullmatch(s_trim) or META_NO_CALC_RE.fullmatch(s_trim.strip(" .;!?")):
            continue
        cur_a, cur_b = sa, sb
        sub = norm_text[cur_a:cur_b]
        if m_eh := INLINE_EXAM_HEADER_PREFIX_RE.match(sub):
            if sub[m_eh.end():].strip():
                cur_a += m_eh.end()
                sub = norm_text[cur_a:cur_b]
        if m_lm := INLINE_LEADING_META_RE.match(sub):
            if sub[m_lm.end():].strip():
                cur_a += m_lm.end()
                sub = norm_text[cur_a:cur_b]
        if m_tm := INLINE_TRAILING_META_RE.search(sub):
            if sub[:m_tm.start()].strip():
                cur_b = cur_a + m_tm.start()
                sub = norm_text[cur_a:cur_b]
        raw_hits = [] if _SIM_REQUEST_RE.match(sub) else list(_TRAILING_GOAL_SPLIT_RE.finditer(sub))
        # Guard: never split compound single-metric goal verbs ("Hãy xác định và tính góc...")
        split_hits = [
            m_sp
            for m_sp in raw_hits
            if not re.match(
                r"^\s*(?:(?:em|mình|tôi|tớ|bạn)\s+)?(?:hãy\s+)?(?:xác\s+định|tìm)\s*$",
                sub[: m_sp.start()],
                re.IGNORECASE | re.UNICODE,
            )
        ]
        if split_hits:
            pos = 0
            for m_sp in split_hits:
                l_end = m_sp.start()
                while l_end > pos and sub[l_end - 1] in " \t,;:":
                    l_end -= 1
                l_start = pos
                while l_start < l_end and sub[l_start].isspace():
                    l_start += 1
                if l_start < l_end:
                    for da, db in _split_dense_declarative_span(sub[l_start:l_end], cur_a + l_start, extended_split=extended_split):
                        _emit_span(da, db)
                pos = m_sp.end()
            t_a, t_b = pos, len(sub)
            while t_a < t_b and sub[t_a].isspace():
                t_a += 1
            while t_b > t_a and sub[t_b - 1] in " \t":
                t_b -= 1
            if t_a < t_b:
                for da, db in _split_dense_declarative_span(sub[t_a:t_b], cur_a + t_a, extended_split=extended_split):
                    _emit_span(da, db)
        else:
            for da, db in _split_dense_declarative_span(sub, cur_a, extended_split=extended_split):
                _emit_span(da, db)
    return out


def extract_geometry_points(text: str) -> set[str]:
    pts: set[str] = set()
    for s_match in _SOLID_RE.finditer(text or ""):
        pts.update(re.findall(r"[A-Z][0-9]*'*", s_match.group(0)))
    for m in re.finditer(r"(?<![A-Za-zÀ-Ỹà-ỹ])([A-Z][0-9]*'*)(?=[A-Z0-9'\.)\]\s,;:/=-]|$)", text or ""):
        pts.add(m.group(1))
    # Remove trailing empty artifacts and add any multi-cap contiguous vertices (like "SA" -> S, A; "ABC" -> A, B, C)
    expanded: set[str] = set()
    for p in list(pts):
        parts = re.findall(r"[A-Z][0-9]*'*", p)
        if parts:
            expanded.update(parts)
    # Catch contiguous uppercase vertex runs such as "S.ABCD" or "(SBC)" or "SA"
    for m_run in re.finditer(r"(?<![a-zà-ỹ])[A-Z][A-Z0-9'\.]{1,12}(?![a-zà-ỹ])", text or ""):
        expanded.update(re.findall(r"[A-Z][0-9]*'*", m_run.group(0)))
    return expanded


def _strip_conversational_prefix(span: str, *, closure_mode: str = DEFAULT_CLOSURE_MODE) -> str:
    rx = _CONVERSATIONAL_PREFIX_V6_RE if closure_mode == "v6" else _CONVERSATIONAL_PREFIX_RE
    cleaned = rx.sub("", span).strip()
    return cleaned if cleaned else span


def _cand_has_contiguous(cand: str, label: str) -> bool:
    """True when `label` (or its 2-vertex reversal) appears contiguously at proper label boundaries inside `cand`."""
    if "." in label:
        return bool(re.search(rf"(?<![A-Z0-9']){re.escape(label)}(?![A-Z0-9'])", cand))
    if re.search(rf"(?<![A-Z0-9'.]){re.escape(label)}(?![A-Z0-9'.])", cand):
        return True
    pts = re.findall(r"[A-Z][0-9]*'*", label)
    if len(pts) == 2:
        rev = f"{pts[1]}{pts[0]}"
        return bool(re.search(rf"(?<![A-Z0-9'.]){re.escape(rev)}(?![A-Z0-9'.])", cand))
    return False


def _cand_has_token(cand: str, tok: str) -> bool:
    """Boundary-aware token presence so scalar `2a` never substring-matches `2a√2`."""
    if re.search(r"[0-9√]", tok) or re.fullmatch(r"a(?:/\d+)?", tok, re.IGNORECASE):
        return bool(
            re.search(
                rf"(?<![A-Za-zÀ-Ỹà-ỹ0-9√]){re.escape(tok)}(?![A-Za-zÀ-Ỹà-ỹ0-9√'^])",
                cand,
                re.IGNORECASE | re.UNICODE,
            )
        )
    return tok.lower() in cand.lower()


def select_clean_quote(
    clause_text: str,
    required_tokens: list[str],
    norm_text: str,
    *,
    required_contiguous: list[str] | None = None,
    required_cues: tuple[str, ...] | None = None,
    closure_mode: str = DEFAULT_CLOSURE_MODE,
) -> str:
    """Pick the tightest verbatim substring of `norm_text` carrying all required tokens."""
    use_v7 = closure_mode != "v6"
    use_v9 = closure_mode == V9_CLOSURE_MODE
    req = [t for t in required_tokens if t]
    contig_req = (
        [
            lbl
            for lbl in (required_contiguous or ())
            if lbl and _cand_has_contiguous(clause_text, lbl)
        ]
        if use_v7
        else []
    )
    clause_low = clause_text.lower()
    active_cues = tuple(c for c in (required_cues or ()) if c and c.lower() in clause_low) if use_v7 else ()

    candidates: list[str] = []
    trimmed = _strip_conversational_prefix(clause_text, closure_mode=closure_mode)
    if trimmed and trimmed in norm_text:
        candidates.append(trimmed)

    # First split strictly on major punctuation in v7 (preserving "và" inside compound clauses),
    # while preserving exact /6 splitting in v6 ablation mode.
    if use_v7:
        for piece in re.split(r"\s*[,;]\s*", trimmed):
            seg = piece.strip(" ,;:")
            if seg and seg in norm_text:
                candidates.append(seg)
    for sep_pat in (r"\s*,\s*|\s+đồng\s+thời\s+|\s+và\s+|\s+còn\s+|\s+trong\s+đó\s+",):
        for piece in re.split(sep_pat, trimmed, flags=re.IGNORECASE):
            seg = piece.strip(" ,;:")
            if seg and seg in norm_text:
                candidates.append(seg)

    candidates.append(clause_text)

    # Prefer shortest candidate containing all required vertex/scalar tokens, contiguous labels, and active cues
    valid: list[str] = []
    for cand in candidates:
        if cand not in norm_text:
            continue
        cand_pts = extract_geometry_points(cand)
        ok = True
        for tok in req:
            if re.fullmatch(r"[A-Z][0-9]*'*", tok):
                if use_v9:
                    if tok not in cand_pts:
                        ok = False
                        break
                elif tok not in cand_pts and tok not in cand:
                    ok = False
                    break
            elif not (_cand_has_token(cand, tok) if resolve_p2_closure_enabled() else (tok.lower() in cand.lower())):
                ok = False
                break
        if ok and contig_req:
            if not all(_cand_has_contiguous(cand, lbl) for lbl in contig_req):
                ok = False
        if ok and active_cues:
            cand_low = cand.lower()
            if not any(cue.lower() in cand_low for cue in active_cues):
                ok = False
        if ok:
            valid.append(cand)
    if valid:
        valid.sort(key=len)
        return valid[0]
    if trimmed in norm_text and len(trimmed) >= 4:
        return trimmed
    return clause_text


def _try_eval_qty(raw: str) -> str | None:
    s = _canon_val(str(raw or "").strip().rstrip("°"))
    if not s:
        return None
    try:
        expr = parse_quantity_expr(s, allow_signed=False, allow_unit=False)
        return repr(expr)
    except ExprParseError:
        return None


def _normalize_scalar_str(raw: str) -> str:
    s = _canon_val(str(raw or "").strip())
    s = re.sub(r"\s+", "", s)
    s = s.rstrip(".,;:")
    return s


def is_value_grounded_in_clause(slm_value: str, clause_text: str, *, allow_unit_default_a: bool = False) -> tuple[bool, str]:
    raw_val = str(slm_value or "").strip()
    if not raw_val:
        return False, ""

    norm_slm = _normalize_scalar_str(raw_val)
    slm_eval = _try_eval_qty(raw_val)

    # Collect candidate quantity tokens from clause_text
    candidates: list[str] = [m.group(1) for m in _TOKEN_QTY_RE.finditer(clause_text)]
    clow = clause_text.lower()
    for word, mapped in _WORD_RATIO_MAP.items():
        if word in clow:
            candidates.append(mapped)

    # Reject pure numberless standalone "a" unless "a" truly appears as a quantity/length symbol in clause_text
    for cand in candidates:
        norm_c = _normalize_scalar_str(cand)
        if not norm_c:
            continue
        if norm_c.lower() == norm_slm.lower():
            return True, cand.strip().rstrip(".,;:")
        cand_eval = _try_eval_qty(cand)
        if slm_eval is not None and cand_eval is not None and slm_eval == cand_eval:
            return True, cand.strip().rstrip(".,;:")

    # Handle implicit "đều cạnh a" style expressions where whitespace separated multiplier or √
    if norm_slm.rstrip("°").isdigit():
        deg_re = re.compile(rf"(?<!\d){re.escape(norm_slm.rstrip('°'))}\s*°?")
        if deg_re.search(clause_text):
            return True, norm_slm.rstrip("°")

    if allow_unit_default_a and norm_slm == "a" and re.search(r"\bcạnh\s+a\b|\bbằng\s+a\b", clause_text, re.IGNORECASE):
        return True, "a"

    return False, ""


def _parse_solid_vertices(solid_type: str, notation: str) -> tuple[str, ...]:
    s = str(notation or "").strip()
    if "." not in s:
        return ()
    left, right = s.split(".", 1)
    if solid_type == "pyramid":
        apex = re.findall(r"[A-Z][0-9]*'*", left)
        base = re.findall(r"[A-Z][0-9]*'*", right)
        if len(apex) != 1 or len(base) < 3 or apex[0] in base or len(set(base)) != len(base):
            return ()
        return (apex[0], *base)
    if solid_type == "prism":
        b1 = re.findall(r"[A-Z][0-9]*'*", left)
        b2 = re.findall(r"[A-Z][0-9]*'*", right)
        if len(b1) < 3 or len(b1) != len(b2) or set(b1) & set(b2):
            return ()
        return (*b1, *b2)
    return ()


def _solid_base_vertices(solid_info: dict[str, Any] | None) -> list[str]:
    if not solid_info:
        return []
    notation = solid_info["notation"]
    stype = solid_info["solid_type"]
    _, right = notation.split(".", 1)
    if stype == "pyramid":
        return re.findall(r"[A-Z][0-9]*'*", right)
    left, _ = notation.split(".", 1)
    return re.findall(r"[A-Z][0-9]*'*", left)


def _infer_length_unit(premises: list[dict[str, Any]]) -> str:
    for p in premises:
        args = p.get("args") or {}
        for k in ("side", "value"):
            v = str(args.get(k) or "").strip()
            if "a" in v:
                return "a"
    return "1"


def _local_parser_segment_lengths(local_res_payload: dict[str, Any] | None) -> dict[frozenset[str], str]:
    out: dict[frozenset[str], str] = {}
    if not local_res_payload:
        return out
    for p in local_res_payload.get("premises") or ():
        if p.get("kind") == "segment_length":
            seg = (p.get("args") or {}).get("segment") or []
            val = (p.get("args") or {}).get("value")
            if len(seg) == 2 and val:
                out[frozenset(seg)] = _normalize_scalar_str(str(val))
    return out


def _clause_supports_op(
    clause: IndexedClause,
    kind: str,
    pts1: list[str],
    pts2: list[str],
    tpt: str,
    raw_val: str,
    solid_info: dict[str, Any] | None,
    all_points: set[str],
) -> tuple[bool, str | None]:
    ctext = clause.text
    clow = ctext.lower()
    if _PURE_QUESTION_RE.match(ctext) and not _PREMISE_MARKERS_IN_CLAUSE_RE.search(clow):
        return False, f"GOAL_CLAUSE_USED_AS_PREMISE:clause_{clause.clause_id}"
    if kind not in _PREDICATE_NEGATION_EXEMPT and _NEGATED_PREDICATE_RE.search(clow):
        return False, f"NEGATED_PREDICATE_CLAUSE:{kind}"
    cues = _PREDICATE_LEXICAL_CUES[kind]
    if not any(cue in clow for cue in cues):
        return False, f"PREDICATE_CUE_MISSING:{kind}"
    if _AMBIGUOUS_LATERAL_SINGLE_RE.search(clow) and not _UNIVERSAL_LATERAL_RE.search(clow):
        if not re.findall(r"\b[A-Z][0-9]*'*[A-Z][0-9]*'*\b", ctext):
            return False, "AMBIGUOUS_REFERENCE:lateral_edge_not_unique"
    if _AMBIGUOUS_FACE_SINGLE_RE.search(clow) and "(" not in ctext:
        if not re.findall(r"\b[A-Z][0-9]*'*[A-Z][0-9]*'*[A-Z][0-9]*'*\b", ctext):
            return False, "AMBIGUOUS_REFERENCE:lateral_face_not_unique"
    all_op_pts = pts1 + pts2 + ([tpt] if tpt else [])
    clause_pts = extract_geometry_points(ctext)
    base_pts = set(_solid_base_vertices(solid_info))
    for pt in all_op_pts:
        if not re.fullmatch(r"[A-Z][0-9]*'*", pt):
            return False, f"INVALID_POINT_TOKEN:{pt}"
        in_clause = pt in clause_pts
        in_base_indirect = ("đáy" in clow or "mặt đáy" in clow) and solid_info is not None and pt in base_pts
        if not (in_clause or in_base_indirect or (pt in all_points and len(all_points) <= 12 and in_clause)):
            if not (in_base_indirect or in_clause):
                return False, f"UNGROUNDED_POINT:{pt}"
    if kind == "segment_length" and len(pts1) == 2:
        seg_ab = f"{pts1[0]}{pts1[1]}"
        seg_ba = f"{pts1[1]}{pts1[0]}"
        if seg_ab not in ctext and seg_ba not in ctext:
            return False, f"UNGROUNDED_SEGMENT_PAIR:{seg_ab}"
    if raw_val:
        ok, gval = is_value_grounded_in_clause(raw_val, ctext, allow_unit_default_a=True)
        if not ok:
            return None if False else False, f"UNGROUNDED_VALUE:{kind}:{raw_val}"
        if kind == "segment_length" and len(pts1) == 2:
            seg_ab = f"{pts1[0]}{pts1[1]}"
            seg_ba = f"{pts1[1]}{pts1[0]}"
            esc_v = re.escape(gval)
            near_pat = re.compile(
                rf"(?:{re.escape(seg_ab)}|{re.escape(seg_ba)})[^.;!?]{{0,40}}{esc_v}"
                rf"|{esc_v}[^.;!?]{{0,25}}(?:{re.escape(seg_ab)}|{re.escape(seg_ba)})",
                re.IGNORECASE | re.UNICODE,
            )
            if not near_pat.search(ctext):
                return False, f"UNGROUNDED_VALUE:segment_length_proximity:{seg_ab}:{raw_val}"
    return True, None


def _convert_op_to_premise(
    op: dict[str, Any],
    clauses: list[IndexedClause],
    norm_text: str,
    solid_info: dict[str, Any] | None,
    all_points: set[str],
) -> tuple[dict[str, Any] | None, str | None]:
    """Validate and lower one Approach-B minimal op into a grounded premise dict."""
    cid = op.get("clause_id")
    kind = str(op.get("kind") or "").strip()
    if kind not in _PREDICATE_LEXICAL_CUES:
        return None, f"UNSUPPORTED_OP_KIND:{kind}"

    pts1 = [str(x).strip() for x in (op.get("a") if "a" in op else op.get("points") or []) if str(x).strip()]
    pts2 = [str(x).strip() for x in (op.get("b") if "b" in op else op.get("points2") or []) if str(x).strip()]
    tpt = str(op.get("pt") if "pt" in op else op.get("target_point") or "").strip()
    raw_val = str(op.get("val") if "val" in op else op.get("value") or "").strip()
    unit = str(op.get("unit") or "").strip()

    all_op_pts = pts1 + pts2 + ([tpt] if tpt else [])
    for pt in all_op_pts:
        if not re.fullmatch(r"[A-Z][0-9]*'*", pt):
            return None, f"INVALID_POINT_TOKEN:{pt}"
        if pt not in all_points:
            return None, f"UNGROUNDED_POINT:{pt}"

    ordered_clauses: list[IndexedClause] = []
    if isinstance(cid, int) and 0 <= cid < len(clauses):
        ordered_clauses.append(clauses[cid])
    for cl in clauses:
        if cl not in ordered_clauses:
            ordered_clauses.append(cl)
    if not ordered_clauses:
        return None, f"UNGROUNDED_CLAUSE_ID:{cid}"

    clause: IndexedClause | None = None
    first_err: str | None = None
    for cand_cl in ordered_clauses:
        ok_cl, err_cl = _clause_supports_op(cand_cl, kind, pts1, pts2, tpt, raw_val, solid_info, all_points)
        if err_cl in ("NEGATED_PREDICATE_CLAUSE:" + kind,) or (err_cl or "").startswith("AMBIGUOUS_REFERENCE:"):
            # Wait: check if negated predicate specifically mentions ALL op points or primary cue
            cand_pts = extract_geometry_points(cand_cl.text)
            if not all_op_pts or any(p in cand_pts for p in all_op_pts):
                return None, err_cl
        if ok_cl:
            clause = cand_cl
            break
        if first_err is None:
            first_err = err_cl

    if clause is None:
        return None, first_err or f"UNGROUNDED_CLAUSE_ID:{cid}"
    ctext = clause.text
    clow = ctext.lower()

    # 5. Build exact TypedFactNext /2 premise args + value grounding
    args: dict[str, Any] = {}
    quote_tokens = list(all_op_pts)

    if kind == "regular_polygon":
        if len(pts1) < 3:
            return None, "INVALID_PREMISE_ARGS:regular_polygon"
        args["vertices"] = pts1
        if raw_val:
            ok, gval = is_value_grounded_in_clause(raw_val, ctext, allow_unit_default_a=True)
            if not ok:
                return None, f"UNGROUNDED_VALUE:regular_polygon:{raw_val}"
            args["side"] = gval
            quote_tokens.append(gval)
    elif kind == "rectangle":
        if len(pts1) != 4:
            return None, "INVALID_PREMISE_ARGS:rectangle"
        args["vertices"] = pts1
    elif kind == "parallelogram":
        if len(pts1) != 4:
            return None, "INVALID_PREMISE_ARGS:parallelogram"
        args["vertices"] = pts1
    elif kind == "rhombus":
        if len(pts1) != 4:
            return None, "INVALID_PREMISE_ARGS:rhombus"
        args["vertices"] = pts1
        if raw_val:
            ok, gval = is_value_grounded_in_clause(raw_val, ctext, allow_unit_default_a=True)
            if not ok:
                return None, f"UNGROUNDED_VALUE:rhombus:{raw_val}"
            args["side"] = gval
            quote_tokens.append(gval)
    elif kind in ("trapezoid", "isosceles_trapezoid"):
        if len(pts1) != 4 or len(pts2) != 2:
            return None, f"INVALID_PREMISE_ARGS:{kind}"
        rem = [v for v in pts1 if v not in pts2]
        if len(rem) != 2:
            return None, f"INVALID_PREMISE_ARGS:{kind}"
        args = {"vertices": pts1, "base_a": pts2, "base_b": rem}
    elif kind == "right_angle":
        if len(pts1) >= 3 and not tpt:
            v = pts1[1] if "vuông tại" not in clow else next((x for x in pts1 if f"vuông tại {x.lower()}" in clow or f"tại {x.lower()}" in clow), pts1[0])
            rays = [x for x in pts1 if x != v][:2]
            tpt = v
            pts1 = rays
        if not tpt or len(pts1) != 2:
            return None, "INVALID_PREMISE_ARGS:right_angle"
        args = {"vertex": tpt, "rays": pts1}
    elif kind == "segment_length":
        if len(pts1) != 2 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:segment_length"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext, allow_unit_default_a=True)
        if not ok:
            return None, f"UNGROUNDED_VALUE:segment_length:{raw_val}"
        args = {"segment": pts1, "value": gval}
        quote_tokens.append(gval)
    elif kind == "equal_length":
        if len(pts1) != 2 or len(pts2) != 2:
            return None, "INVALID_PREMISE_ARGS:equal_length"
        args = {"segment_a": pts1, "segment_b": pts2}
    elif kind == "height":
        ok, gval = is_value_grounded_in_clause(raw_val, ctext, allow_unit_default_a=True)
        if not ok:
            return None, f"UNGROUNDED_VALUE:height:{raw_val}"
        args = {"value": gval}
        quote_tokens.append(gval)
    elif kind == "perpendicular_line_plane":
        if len(pts1) != 2 or len(pts2) < 3:
            if len(pts1) == 2 and ("đáy" in clow) and len(base_pts := _solid_base_vertices(solid_info)) >= 3:
                pts2 = base_pts
            else:
                return None, "INVALID_PREMISE_ARGS:perpendicular_line_plane"
        args = {"line": pts1, "plane": pts2}
    elif kind == "perpendicular_lines":
        if len(pts1) != 2 or len(pts2) != 2:
            return None, "INVALID_PREMISE_ARGS:perpendicular_lines"
        args = {"line1": pts1, "line2": pts2}
    elif kind == "face_perpendicular_base":
        if len(pts1) < 3:
            return None, "INVALID_PREMISE_ARGS:face_perpendicular_base"
        if len(pts2) < 3:
            pts2 = _solid_base_vertices(solid_info)
        if len(pts2) < 3:
            return None, "INVALID_PREMISE_ARGS:face_perpendicular_base"
        args = {"face": pts1, "base": pts2}
    elif kind == "altitude":
        apex = tpt or (pts1[0] if len(pts1) >= 1 else "")
        foot = pts2[0] if len(pts2) >= 1 else (pts1[1] if len(pts1) >= 2 else "")
        if not apex or not foot or apex == foot:
            return None, "INVALID_PREMISE_ARGS:altitude"
        args = {"apex": apex, "foot": foot}
    elif kind == "orthogonal_projection":
        img = tpt or (pts1[1] if len(pts1) >= 2 else "")
        src_pt = pts1[0] if len(pts1) >= 1 else ""
        if not img or not src_pt or len(pts2) < 3:
            if img and src_pt and ("đáy" in clow) and len(bverts := _solid_base_vertices(solid_info)) >= 3:
                pts2 = bverts
            else:
                return None, "INVALID_PREMISE_ARGS:orthogonal_projection"
        args = {"point": src_pt, "image": img, "plane": pts2}
    elif kind == "orthogonal_projection_line":
        img = tpt
        src_pt = pts1[0] if len(pts1) >= 1 else ""
        if not img or not src_pt or len(pts2) != 2:
            return None, "INVALID_PREMISE_ARGS:orthogonal_projection_line"
        args = {"point": src_pt, "image": img, "line": pts2}
    elif kind == "midpoint":
        if not tpt or len(pts1) != 2:
            return None, "INVALID_PREMISE_ARGS:midpoint"
        args = {"point": tpt, "segment": pts1}
    elif kind == "centroid":
        if not tpt or len(pts1) < 3:
            return None, "INVALID_PREMISE_ARGS:centroid"
        args = {"point": tpt, "polygon": pts1}
    elif kind == "divide_segment":
        if not tpt or len(pts1) != 2 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:divide_segment"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:divide_segment:{raw_val}"
        args = {"point": tpt, "segment": pts1, "ratio": gval}
        quote_tokens.append(gval)
    elif kind == "intersect_line_line":
        if not tpt or len(pts1) != 2 or len(pts2) != 2:
            return None, "INVALID_PREMISE_ARGS:intersect_line_line"
        args = {"point": tpt, "line1": pts1, "line2": pts2}
    elif kind == "intersect_line_plane":
        if not tpt or len(pts1) != 2 or len(pts2) < 3:
            return None, "INVALID_PREMISE_ARGS:intersect_line_plane"
        args = {"point": tpt, "line": pts1, "plane": pts2}
    elif kind == "line_plane_angle":
        if len(pts1) != 2 or len(pts2) < 3 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:line_plane_angle"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:line_plane_angle:{raw_val}"
        args = {"line": pts1, "plane": pts2, "value": gval}
        if unit:
            args["unit"] = unit
        quote_tokens.append(gval)
    elif kind == "plane_plane_angle":
        if len(pts1) < 3 or len(pts2) < 3 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:plane_plane_angle"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:plane_plane_angle:{raw_val}"
        args = {"plane1": pts1, "plane2": pts2, "value": gval}
        if unit:
            args["unit"] = unit
        quote_tokens.append(gval)
    elif kind == "dihedral_angle":
        if len(pts1) < 2 or len(pts2) != 2 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:dihedral_angle"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:dihedral_angle:{raw_val}"
        args = {"point_a": pts1[0], "edge": pts2, "point_b": pts1[1], "value": gval}
        if unit:
            args["unit"] = unit
        quote_tokens.append(gval)
    elif kind == "line_line_angle":
        if len(pts1) != 2 or len(pts2) != 2 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:line_line_angle"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:line_line_angle:{raw_val}"
        args = {"line1": pts1, "line2": pts2, "value": gval}
        if unit:
            args["unit"] = unit
        quote_tokens.append(gval)
    elif kind == "vertex_angle":
        if not tpt or len(pts1) != 2 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:vertex_angle"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:vertex_angle:{raw_val}"
        args = {"vertex": tpt, "rays": pts1, "value": gval}
        if unit:
            args["unit"] = unit
        quote_tokens.append(gval)
    elif kind == "face_area":
        if len(pts1) < 3 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:face_area"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:face_area:{raw_val}"
        args = {"polygon": pts1, "value": gval}
        quote_tokens.append(gval)
    elif kind == "solid_volume":
        if not raw_val:
            return None, "INVALID_PREMISE_ARGS:solid_volume"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:solid_volume:{raw_val}"
        args = {"value": gval}
        quote_tokens.append(gval)
    elif kind == "segment_ratio":
        if len(pts1) != 2 or len(pts2) != 2 or not raw_val:
            return None, "INVALID_PREMISE_ARGS:segment_ratio"
        ok, gval = is_value_grounded_in_clause(raw_val, ctext)
        if not ok:
            return None, f"UNGROUNDED_VALUE:segment_ratio:{raw_val}"
        args = {"segment_a": pts1, "segment_b": pts2, "ratio": gval}
        quote_tokens.append(gval)

    quote = select_clean_quote(ctext, quote_tokens, norm_text)
    premise: dict[str, Any] = {
        "kind": kind,
        "args": args,
        "quote": quote,
    }
    if solid_info is not None:
        premise["solid_id"] = solid_info["solid_id"]
    return premise, None


def _convert_goal(
    goal: dict[str, Any],
    idx: int,
    clauses: list[IndexedClause],
    norm_text: str,
    solid_info: dict[str, Any] | None,
    all_points: set[str],
) -> tuple[dict[str, Any] | None, str | None]:
    cid = goal.get("clause_id")
    ordered_goal_clauses: list[IndexedClause] = []
    if isinstance(cid, int) and 0 <= cid < len(clauses):
        ordered_goal_clauses.append(clauses[cid])
    for cl in clauses:
        if cl not in ordered_goal_clauses and _STRICT_GOAL_ASK_RE.search(cl.text):
            ordered_goal_clauses.append(cl)
    for cl in clauses:
        if cl not in ordered_goal_clauses and _GOAL_MARKERS_RE.search(cl.text):
            ordered_goal_clauses.append(cl)
    if not ordered_goal_clauses:
        return None, f"UNGROUNDED_GOAL_CLAUSE_ID:{cid}"

    # Collect target tokens cleanly first before picking the exact verbatim goal clause
    gtype = str(goal.get("goal_type") or "").strip()
    gid = f"q{idx + 1}"
    quote_tokens: list[str] = []
    if "a" in goal or "b" in goal:
        ga = [str(x).strip() for x in (goal.get("a") or []) if str(x).strip()]
        gb = [str(x).strip() for x in (goal.get("b") or []) if str(x).strip()]
        pt = ga[0] if gtype == "distance" and len(ga) == 1 and len(gb) >= 2 else ""
        seg = ga if gtype in ("length", "length_ratio") or (gtype == "distance" and len(ga) == 2 and not gb) else []
        line = ga if (gtype == "angle" and len(ga) == 2) or (gtype == "distance" and len(ga) == 2 and len(gb) >= 2) else (gb if gtype in ("distance", "angle") and len(gb) == 2 and len(ga) != 2 else [])
        line2 = gb if len(ga) == 2 and len(gb) == 2 else []
        plane = gb if len(gb) >= 3 and len(ga) < 3 else (ga if gtype in ("distance", "angle") and len(ga) >= 3 else [])
        plane2 = gb if len(ga) >= 3 and len(gb) >= 3 else []
        poly = ga if gtype in ("area", "area_ratio") else []
        if gtype == "angle" and len(ga) >= 3 and len(gb) == 2:
            line, plane = gb, ga
        if gtype == "distance" and len(ga) >= 3 and len(gb) == 1:
            pt, plane = gb[0], ga
        if gtype == "distance" and len(ga) == 2 and len(gb) == 1:
            pt, line = gb[0], ga
    else:
        pt = str(goal.get("point") or "").strip()
        seg = [str(x).strip() for x in (goal.get("segment") or []) if str(x).strip()]
        line = [str(x).strip() for x in (goal.get("line") or []) if str(x).strip()]
        line2 = [str(x).strip() for x in (goal.get("line2") or []) if str(x).strip()]
        plane = [str(x).strip() for x in (goal.get("plane") or []) if str(x).strip()]
        plane2 = [str(x).strip() for x in (goal.get("plane2") or []) if str(x).strip()]
        poly = [str(x).strip() for x in (goal.get("polygon") or []) if str(x).strip()]

    for vtok in [x for x in ([pt] if pt else []) + seg + line + line2 + plane + plane2 + poly]:
        if vtok not in all_points:
            return None, f"UNGROUNDED_GOAL_POINT:{vtok}"

    req_pts = [x for x in ([pt] if pt else []) + seg + line + line2 + plane + plane2 + poly]
    is_solid_height_goal = False
    if gtype == "distance" and pt and len(plane) >= 3 and solid_info and solid_info.get("solid_type") == "pyramid" and "." in str(solid_info.get("notation") or ""):
        s_apex, s_base_raw = str(solid_info["notation"]).split(".", 1)
        s_base_pts = re.findall(r"[A-Z][0-9]*'*", s_base_raw)
        if pt == s_apex and set(plane) <= set(s_base_pts):
            is_solid_height_goal = True
    ctext = ""
    for gcl in ordered_goal_clauses:
        if not _GOAL_MARKERS_RE.search(gcl.text):
            continue
        gcl_pts = extract_geometry_points(gcl.text)
        gcl_low = gcl.text.lower()
        if gtype == "volume" and "thể tích" not in gcl_low and not re.search(r"\bv\s*[_(\[]", gcl_low):
            continue
        if not req_pts or all(rp in gcl_pts for rp in req_pts):
            ctext = gcl.text
            break
        if is_solid_height_goal and ("chiều cao" in gcl_low or "đường cao" in gcl_low):
            ctext = gcl.text
            break
    if not ctext:
        return None, f"UNGROUNDED_GOAL_CLAUSE_TOKENS:{gtype}"

    sid = solid_info["solid_id"] if solid_info is not None else None
    if gtype == "volume":
        if sid is None:
            return None, "MISSING_SOLID_FOR_VOLUME_GOAL"
        quote = select_clean_quote(ctext, ["thể tích"], norm_text)
        return {
            "goal_id": gid,
            "kind": "measurement",
            "goal_type": "volume",
            "target": {"solid_id": sid},
            "solid_id": sid,
            "quote": quote,
        }, None

    if gtype == "distance":
        target: dict[str, Any] = {}
        if pt and len(plane) >= 3:
            target = {"point": pt, "plane": plane[:3] if is_solid_height_goal else plane}
            if is_solid_height_goal and not all(tok in extract_geometry_points(ctext) for tok in [pt, *plane]):
                quote_tokens = ["chiều cao"] if "chiều cao" in ctext.lower() else ["đường cao"]
            else:
                quote_tokens = [pt, *plane, "".join(plane)]
        elif pt and len(line) == 2:
            target = {"point": pt, "line": line}
            quote_tokens = [pt, *line, "".join(line)]
        elif len(line) == 2 and len(line2) == 2:
            target = {"line1": line, "line2": line2}
            quote_tokens = [*line, *line2, "".join(line), "".join(line2)]
        elif len(line) == 2 and len(plane) >= 3:
            target = {"line": line, "plane": plane}
            quote_tokens = [*line, *plane, "".join(line), "".join(plane)]
        elif len(plane) >= 3 and len(plane2) >= 3:
            target = {"plane1": plane, "plane2": plane2}
            quote_tokens = [*plane, *plane2, "".join(plane), "".join(plane2)]
        elif len(seg) == 2:
            target = {"segment": seg}
            quote_tokens = [*seg, "".join(seg)]
        else:
            return None, "INVALID_DISTANCE_GOAL_TARGET"
        mg: dict[str, Any] = {
            "goal_id": gid,
            "kind": "measurement",
            "goal_type": "distance",
            "target": target,
            "quote": select_clean_quote(ctext, quote_tokens, norm_text),
        }
        if sid is not None:
            mg["solid_id"] = sid
        return mg, None

    if gtype == "angle":
        target = {}
        if len(line) == 2 and len(plane) >= 3:
            target = {"line": line, "plane": plane}
            quote_tokens = [*line, *plane, "".join(line), "".join(plane)]
        elif len(line) == 2 and len(line2) == 2:
            target = {"line1": line, "line2": line2}
            quote_tokens = [*line, *line2, "".join(line), "".join(line2)]
        elif len(plane) >= 3 and len(plane2) >= 3:
            target = {"plane1": plane, "plane2": plane2}
            quote_tokens = [*plane, *plane2, "".join(plane), "".join(plane2)]
        else:
            return None, "INVALID_ANGLE_GOAL_TARGET"
        mg = {
            "goal_id": gid,
            "kind": "measurement",
            "goal_type": "angle",
            "target": target,
            "quote": select_clean_quote(ctext, quote_tokens, norm_text),
        }
        if sid is not None:
            mg["solid_id"] = sid
        return mg, None

    if gtype == "area":
        if len(poly) < 3:
            return None, "INVALID_AREA_GOAL_TARGET"
        mg = {
            "goal_id": gid,
            "kind": "measurement",
            "goal_type": "area",
            "target": {"polygon": poly},
            "quote": select_clean_quote(ctext, poly, norm_text),
        }
        if sid is not None:
            mg["solid_id"] = sid
        return mg, None

    if gtype == "length":
        if len(seg) != 2:
            return None, "INVALID_LENGTH_GOAL_TARGET"
        mg = {
            "goal_id": gid,
            "kind": "measurement",
            "goal_type": "distance",
            "target": {"segment": seg},
            "quote": select_clean_quote(ctext, seg, norm_text),
        }
        if sid is not None:
            mg["solid_id"] = sid
        return mg, None

    if gtype == "length_ratio":
        if len(seg) != 2 or len(line2) != 2:
            return None, "INVALID_LENGTH_RATIO_TARGET"
        mg = {
            "goal_id": gid,
            "kind": "length_ratio",
            "numerator_segment": seg,
            "denominator_segment": line2,
            "quote": select_clean_quote(ctext, [*seg, *line2], norm_text),
        }
        if sid is not None:
            mg["solid_id"] = sid
        return mg, None

    if gtype == "area_ratio":
        if len(poly) < 3 or len(plane2) < 3:
            return None, "INVALID_AREA_RATIO_TARGET"
        mg = {
            "goal_id": gid,
            "kind": "area_ratio",
            "numerator_polygon": poly,
            "denominator_polygon": plane2,
            "quote": select_clean_quote(ctext, [*poly, *plane2], norm_text),
        }
        if sid is not None:
            mg["solid_id"] = sid
        return mg, None

    return None, f"UNSUPPORTED_GOAL_TYPE:{gtype}"


def validate_and_lower_minimal_ops(
    *,
    norm_text: str,
    clauses: list[IndexedClause],
    raw_slm_json: dict[str, Any],
    local_parser_payload: dict[str, Any] | None = None,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Deterministically verify every SLM emission against source text & parser facts."""
    all_points = extract_geometry_points(norm_text)
    accepted_ops: list[dict[str, Any]] = []
    rejected_ops: list[dict[str, str]] = []

    raw_unresolved = raw_slm_json.get("unresolved") or []
    unresolved_items: list[dict[str, Any]] = []
    for item in raw_unresolved:
        if not isinstance(item, dict):
            continue
        cid = item.get("clause_id")
        ukind = str(item.get("kind") or "ambiguous").strip()
        reason = str(item.get("reason") or "Unspecified uncertainty").strip()
        if isinstance(cid, int) and 0 <= cid < len(clauses):
            excerpt = select_clean_quote(clauses[cid].text, [], norm_text)
        else:
            excerpt = clauses[0].text if clauses else norm_text
        unresolved_items.append({"kind": ukind, "excerpt": excerpt, "reason": reason})

    if unresolved_items:
        # Check if contradiction vs missing/ambiguous
        has_contra = any(u.get("kind") == "contradictory" for u in unresolved_items)
        reason_code = "INCONSISTENT_FACTS" if has_contra else "AMBIGUOUS_FACT"
        if any(u.get("kind") == "unsupported" for u in unresolved_items) and len(unresolved_items) == 1:
            reason_code = "OUT_OF_SCOPE"
        return None, {
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "grounding_status": "SLM_REPORTED_UNRESOLVED",
            "reason_code": reason_code,
            "failure_taxonomy": "CONTRADICTION_OR_UNGROUNDED" if has_contra else "SLM_UNRESOLVED",
            "accepted_ops": [],
            "rejected_ops": [{"op": "unresolved", "reason": u["reason"]} for u in unresolved_items],
            "unresolved": unresolved_items,
        }

    # Validate solid
    solid_raw = raw_slm_json.get("solid")
    solids_list: list[dict[str, Any]] = []
    solid_info: dict[str, Any] | None = None
    solid_quote = ""
    if isinstance(solid_raw, dict):
        cid = solid_raw.get("clause_id")
        stype = str(solid_raw.get("solid_type") or "").strip()
        notation = str(solid_raw.get("notation") or "").strip()
        if not isinstance(cid, int) or cid < 0 or cid >= len(clauses):
            rejected_ops.append({"op": "solid", "reason": f"UNGROUNDED_SOLID_CLAUSE:{cid}"})
        else:
            verts = _parse_solid_vertices(stype, notation)
            if not verts:
                rejected_ops.append({"op": "solid", "reason": f"INVALID_SOLID_NOTATION:{notation}"})
            else:
                ctext = clauses[cid].text
                # Ground all vertices in clause text
                cpts = extract_geometry_points(ctext)
                if not all(v in cpts for v in verts):
                    rejected_ops.append({"op": "solid", "reason": f"UNGROUNDED_SOLID_VERTICES:{notation}"})
                else:
                    # Handle "tứ diện ABCD" where text doesn't have dot literal: quote clause cleanly
                    solid_quote = select_clean_quote(ctext, list(verts), norm_text)
                    solid_info = {
                        "solid_id": "s1",
                        "solid_type": stype,
                        "notation": notation,
                        "quote": solid_quote,
                    }
                    solids_list.append(solid_info)

    if not solids_list:
        return None, {
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "grounding_status": "REJECTED_MISSING_OR_INVALID_SOLID",
            "reason_code": "MISSING_DIMENSION" if not rejected_ops else "SOURCE_OBJECT_MISMATCH",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": [],
            "rejected_ops": rejected_ops or [{"op": "solid", "reason": "NO_GROUNDED_SOLID"}],
        }

    # Check Local Parser vs SLM solid conflict
    if local_parser_payload and local_parser_payload.get("solids"):
        lp_solid = local_parser_payload["solids"][0]
        if lp_solid.get("notation") and lp_solid.get("notation") != solid_info["notation"]:
            return None, {
                "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                "grounding_status": "REJECTED_PARSER_SLM_CONFLICT",
                "reason_code": "PARSER_SLM_CONFLICT",
                "failure_taxonomy": "PARSER_SLM_CONFLICT",
                "accepted_ops": [],
                "rejected_ops": [{"op": "solid", "reason": f"CONFLICT_LOCAL={lp_solid.get('notation')}_SLM={solid_info['notation']}"}],
            }

    premises: list[dict[str, Any]] = []
    # Add implicit regular_pyramid / right_prism structural premise if grounded in clause text
    is_reg = bool(solid_raw.get("reg", solid_raw.get("is_regular_pyramid")))
    if is_reg and solid_info["solid_type"] == "pyramid":
        ctext_s = clauses[solid_raw["clause_id"]].text
        if "đều" in ctext_s.lower():
            apex = solid_info["notation"].split(".", 1)[0]
            base = _solid_base_vertices(solid_info)
            premises.append({
                "kind": "regular_pyramid",
                "args": {"apex": apex, "base": base},
                "quote": solid_quote,
                "solid_id": "s1",
            })
            accepted_ops.append({"kind": "regular_pyramid", "clause_id": solid_raw["clause_id"]})
    elif (
        is_reg or any(k in clauses[solid_raw["clause_id"]].text.lower() for k in ("đứng", "lập phương", "hộp chữ nhật"))
    ) and solid_info["solid_type"] == "prism":
        ctext_s = clauses[solid_raw["clause_id"]].text
        if "xiên" not in ctext_s.lower() and any(k in ctext_s.lower() for k in ("đứng", "lập phương", "hộp chữ nhật")):
            left_s, right_s = solid_info["notation"].split(".", 1)
            b_verts = re.findall(r"[A-Z][0-9]*'*", left_s)
            t_verts = re.findall(r"[A-Z][0-9]*'*", right_s)
            premises.append({
                "kind": "right_prism",
                "args": {"base": b_verts, "top": t_verts},
                "quote": solid_quote,
                "solid_id": "s1",
            })
            accepted_ops.append({"kind": "right_prism", "clause_id": solid_raw["clause_id"]})

    # Validate each premise op
    lp_lengths = _local_parser_segment_lengths(local_parser_payload)
    for op in raw_slm_json.get("ops") or ():
        if not isinstance(op, dict):
            continue
        prem, err = _convert_op_to_premise(op, clauses, norm_text, solid_info, all_points)
        if err is not None:
            rejected_ops.append({"op": str(op.get("kind") or "unknown"), "reason": err})
            if err.startswith("AMBIGUOUS_REFERENCE"):
                return None, {
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "grounding_status": "REJECTED_AMBIGUOUS_REFERENCE",
                    "reason_code": "AMBIGUOUS_REFERENCE",
                    "failure_taxonomy": "AMBIGUOUS_REFERENCE",
                    "accepted_ops": accepted_ops,
                    "rejected_ops": rejected_ops,
                }
            if err.startswith("NEGATED_PREDICATE_CLAUSE"):
                return None, {
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "grounding_status": "REJECTED_NEGATED_FACT",
                    "reason_code": "INCONSISTENT_FACTS",
                    "failure_taxonomy": "GROUNDING_REJECTED",
                    "accepted_ops": accepted_ops,
                    "rejected_ops": rejected_ops,
                }
            continue
        assert prem is not None
        # Conflict check against Local Parser scalar lengths
        if prem["kind"] == "segment_length":
            seg_fs = frozenset(prem["args"]["segment"])
            slm_norm_val = _normalize_scalar_str(str(prem["args"]["value"]))
            if seg_fs in lp_lengths and lp_lengths[seg_fs] != slm_norm_val:
                return None, {
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "grounding_status": "REJECTED_PARSER_SLM_CONFLICT",
                    "reason_code": "PARSER_SLM_CONFLICT",
                    "failure_taxonomy": "PARSER_SLM_CONFLICT",
                    "accepted_ops": accepted_ops,
                    "rejected_ops": [*rejected_ops, {"op": "segment_length", "reason": f"CONFLICT_LOCAL={lp_lengths[seg_fs]}_SLM={slm_norm_val}"}],
                }
        # Avoid exact duplicates
        if not any(existing["kind"] == prem["kind"] and existing["args"] == prem["args"] for existing in premises):
            premises.append(prem)
            accepted_ops.append({"kind": prem["kind"], "clause_id": op.get("clause_id")})

    # Merge any Local Parser verified premises not already present (parser-first preservation)
    if local_parser_payload and local_parser_payload.get("premises"):
        for lp_p in local_parser_payload["premises"]:
            if not any(ep["kind"] == lp_p.get("kind") and ep["args"] == lp_p.get("args") for ep in premises):
                premises.append(lp_p)

    # Validate goals
    math_goals: list[dict[str, Any]] = []
    for idx, g in enumerate(raw_slm_json.get("goals") or ()):
        if not isinstance(g, dict):
            continue
        mg, gerr = _convert_goal(g, idx, clauses, norm_text, solid_info, all_points)
        if gerr is not None:
            rejected_ops.append({"op": f"goal:{g.get('goal_type')}", "reason": gerr})
            continue
        assert mg is not None
        math_goals.append(mg)
        accepted_ops.append({"kind": f"goal:{g.get('goal_type')}", "clause_id": g.get("clause_id")})

    if not math_goals:
        return None, {
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "grounding_status": "REJECTED_NO_GROUNDED_GOAL",
            "reason_code": "AMBIGUOUS_FACT" if rejected_ops else "MISSING_DIMENSION",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": accepted_ops,
            "rejected_ops": rejected_ops or [{"op": "goal", "reason": "NO_GROUNDED_GOAL"}],
        }

    # If any critical op was rejected due to ungrounded value/point/stray value, fail closed rather than partial guessing
    if any(r["reason"].startswith(("UNGROUNDED_VALUE:", "UNGROUNDED_POINT:", "UNEXPECTED_VALUE_ON_OP:")) for r in rejected_ops):
        return None, {
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "grounding_status": "REJECTED_UNGROUNDED_TOKEN",
            "reason_code": "UNGROUNDED_VALUE",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": accepted_ops,
            "rejected_ops": rejected_ops,
        }

    canon_payload: dict[str, Any] = {
        "schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": norm_text,
        "length_unit": _infer_length_unit(premises),
        "solids": solids_list,
        "premises": premises,
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [
            {
                "goal_id": "sg1",
                "kind": "construct_object",
                "target_solid_id": "s1",
                "quote": solid_quote,
            }
        ],
        "math_goals": math_goals,
    }
    return canon_payload, {
        "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
        "grounding_status": "GROUNDED_AND_LOWERED",
        "reason_code": None,
        "failure_taxonomy": "NONE",
        "accepted_ops": accepted_ops,
        "rejected_ops": rejected_ops,
    }


def _build_minimal_ops_messages(norm_text: str, clauses: list[IndexedClause], local_res: Any) -> list[dict[str, str]]:
    clause_lines = "\n".join(f"[{c.clause_id}] {c.text}" for c in clauses)
    parser_hint = f"Local parser: {local_res.status} ({local_res.reason_code or 'NONE'})."
    system_prompt = (
        "/no_think\n"
        "Trích xuất dữ kiện hình học không gian tiếng Việt sang JSON theo đúng schema.\n"
        "Quy tắc:\n"
        "- Chọn ĐÚNG [clause_id]; KHÔNG tự bịa số đo hay đỉnh.\n"
        "- Tách riêng từng quan hệ và độ dài thành op riêng: perpendicular_line_plane(a=đt,b=mp,val=''), segment_length(a=[P,Q],val='2a'), right_angle(pt=V,a=[X,Y],val=''), midpoint(pt=M,a=[X,Y],val=''), line_plane_angle(a=đt,b=mp,val='60',unit='deg').\n"
        "- Đỉnh có dấu phẩy giữ nguyên (vd \"A'\"). solid.reg=true khi là chóp đều hoặc lăng trụ đứng/hộp chữ nhật/lập phương.\n"
        "- goals: volume(a=[],b=[]), distance điểm tới mp(a=[pt],b=[p1,p2,p3]), angle đt và mp(a=[l1,l2],b=[p1,p2,p3]), length(a=[p1,p2],b=[]).\n"
        "- Thiếu dữ kiện, mơ hồ ('cạnh bên' đơn lẻ), mâu thuẫn ('không vuông góc') hoặc cầu/nón/trụ -> đưa vào unresolved.\n"
        "Ví dụ 1:\n"
        "[0] Cho hình chóp X.PQR có đáy PQR đều cạnh m\n"
        "[1] XP vuông góc với (PQR), XP=3m\n"
        "[2] Tính thể tích X.PQR\n"
        "=> solid:{clause_id:0,solid_type:'pyramid',notation:'X.PQR',reg:false}, "
        "ops:[{clause_id:0,kind:'regular_polygon',a:['P','Q','R'],b:[],pt:'',val:'m',unit:''},"
        "{clause_id:1,kind:'perpendicular_line_plane',a:['X','P'],b:['P','Q','R'],pt:'',val:'',unit:''},"
        "{clause_id:1,kind:'segment_length',a:['X','P'],b:[],pt:'',val:'3m',unit:''}], "
        "goals:[{clause_id:2,goal_type:'volume',a:[],b:[]}], unresolved:[].\n"
        "Ví dụ 2:\n"
        "[0] Xét chóp K.UVW\n"
        "[1] Tam giác UVW đều cạnh 2k\n"
        "[2] KU vuông góc (UVW), KU=k\n"
        "[3] Tìm khoảng cách từ U đến (KVW)\n"
        "=> solid:{clause_id:0,solid_type:'pyramid',notation:'K.UVW',reg:false}, "
        "ops:[{clause_id:1,kind:'regular_polygon',a:['U','V','W'],b:[],pt:'',val:'2k',unit:''},"
        "{clause_id:2,kind:'perpendicular_line_plane',a:['K','U'],b:['U','V','W'],pt:'',val:'',unit:''},"
        "{clause_id:2,kind:'segment_length',a:['K','U'],b:[],pt:'',val:'k',unit:''}], "
        "goals:[{clause_id:3,goal_type:'distance',a:['U'],b:['K','V','W']}], unresolved:[]."
    )
    user_prompt = f"{parser_hint}\nMệnh đề:\n{clause_lines}\nĐề bài:\n{norm_text}"
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _build_direct_wire_messages(norm_text: str) -> list[dict[str, str]]:
    system_prompt = (
        "/no_think\n"
        "Trích xuất đề toán hình học không gian tiếng Việt sang JSON theo đúng wire contract typed-fact-next/2.\n"
        "Chỉ trích quote nguyên văn từ đề bài, không bịa đặt số đo hay đỉnh không có trong đề. "
        "Đóng gói args/target theo danh sách chuỗi 'key=value' (ví dụ 'vertices=A,B,C', 'side=a', 'line=S,A', 'plane=A,B,C', 'solid_id=s1')."
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": norm_text},
    ]


def _repair_direct_wire_quotes(wire: dict[str, Any], norm_text: str, all_points: set[str]) -> tuple[dict[str, Any] | None, str | None]:
    """Verify verbatim quotes & token grounding on Approach-A direct_wire JSON."""
    for s in wire.get("solids") or ():
        q = str(s.get("quote") or "")
        if not q or q not in norm_text:
            return None, f"QUOTE_NOT_IN_SOURCE:solid:{q}"
        stype = str(s.get("solid_type") or "")
        notation = str(s.get("notation") or "")
        verts = _parse_solid_vertices(stype, notation)
        if not verts or not all(v in all_points for v in verts):
            return None, f"UNGROUNDED_SOLID:{notation}"

    for p in wire.get("premises") or ():
        q = str(p.get("quote") or "")
        if not q or q not in norm_text:
            return None, f"QUOTE_NOT_IN_SOURCE:premise:{q}"
        for kv in p.get("args") or ():
            if not isinstance(kv, str) or "=" not in kv:
                return None, f"MALFORMED_WIRE_ARG:{kv}"
            k, _, rhs = kv.partition("=")
            if k.strip() in ("value", "side", "ratio"):
                ok, _ = is_value_grounded_in_clause(rhs.strip(), q, allow_unit_default_a=True)
                if not ok:
                    return None, f"UNGROUNDED_VALUE:direct_wire:{rhs}"

    for g in wire.get("math_goals") or ():
        q = str(g.get("quote") or "")
        if not q or q not in norm_text:
            return None, f"QUOTE_NOT_IN_SOURCE:math_goal:{q}"

    out = {
        "schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": norm_text,
        "length_unit": wire.get("length_unit") or "1",
        "solids": wire.get("solids") or [],
        "premises": wire.get("premises") or [],
        "simulation_goals": wire.get("simulation_goals") or [],
        "math_goals": wire.get("math_goals") or [],
    }
    if wire.get("unresolved"):
        out["unresolved"] = wire["unresolved"]
    return out, None


# ===========================================================================
# AXO HYBRID /6: Clause-Level Compact Extraction, GBNF & Verified Lowering
# ===========================================================================

_COMPACT_PRED_CODES = (
    "reg_poly", "rect", "para", "rhom", "trap", "iso_trap",
    "right_tri", "right_iso_tri", "iso_tri",
    "perp_lp", "perp_ll", "face_perp",
    "mid", "cent", "proj", "alt", "inter_ll", "inter_lp", "div",
    "len", "eq_len", "height",
    "ang_lp", "ang_pp", "dihed", "ang_ll", "ang_vtx",
    "area", "vol", "ratio",
)

_COMPACT_TO_V5_KIND: dict[str, str] = {
    "reg_poly": "regular_polygon",
    "rect": "rectangle",
    "para": "parallelogram",
    "rhom": "rhombus",
    "trap": "trapezoid",
    "iso_trap": "isosceles_trapezoid",
    "right_tri": "right_angle",
    "right_iso_tri": "right_angle",
    "iso_tri": "equal_length",
    "perp_lp": "perpendicular_line_plane",
    "perp_ll": "perpendicular_lines",
    "face_perp": "face_perpendicular_base",
    "mid": "midpoint",
    "cent": "centroid",
    "proj": "orthogonal_projection",
    "alt": "altitude",
    "inter_ll": "intersect_line_line",
    "inter_lp": "intersect_line_plane",
    "div": "divide_segment",
    "len": "segment_length",
    "eq_len": "equal_length",
    "height": "height",
    "ang_lp": "line_plane_angle",
    "ang_pp": "plane_plane_angle",
    "dihed": "dihedral_angle",
    "ang_ll": "line_line_angle",
    "ang_vtx": "vertex_angle",
    "area": "face_area",
    "vol": "solid_volume",
    "ratio": "segment_ratio",
}

_COMPACT_GOAL_CODES: dict[str, str] = {
    "vol": "volume",
    "dist": "distance",
    "dist_pt_plane": "distance",
    "dist_pt_line": "distance",
    "dist_line_line": "distance",
    "dist_line_plane": "distance",
    "dist_planes": "distance",
    "ang": "angle",
    "ang_lp": "angle",
    "ang_ll": "angle",
    "ang_pp": "angle",
    "area": "area",
    "len": "length",
    "lratio": "length_ratio",
    "aratio": "area_ratio",
}

_COMPACT_UNRES_CODES: dict[str, str] = {
    "ambig": "ambiguous",
    "missing": "missing_operand",
    "unsup": "unsupported",
    "contra": "contradictory",
}

# Whitespace-free static fallback GBNF + dynamic per-problem literal-constrained GBNF builder.
COMPACT_CLAUSE_GBNF = r"""root ::= "{\"s\":" solidval ",\"r\":[" rellist "],\"g\":[" goallist "],\"u\":[" unreslist "]}"
solidval ::= "null" | "[" cid "," stype "," tok "," bit "]"
stype ::= "\"pyr\"" | "\"pri\"" | "\"cube\"" | "\"box\""
bit ::= "0" | "1"
cid ::= [0-9] | [1-9][0-9]
tok ::= "\"" [A-Za-z0-9'.°√/*+-]{1,24} "\""
relitem ::= relbaseq | relbasenq | reltript | relpair | relptsrc | relptpair | relptqty | relqty | relpairqty | relvtxqty
relbaseq ::= "{\"c\":" cid ",\"p\":" pbaseq ",\"a\":" tok (",\"q\":" tok)? "}"
pbaseq ::= "\"reg_poly\"" | "\"rhom\""
relbasenq ::= "{\"c\":" cid ",\"p\":" pbasenq ",\"a\":" tok (",\"b\":" tok)? "}"
pbasenq ::= "\"rect\"" | "\"para\"" | "\"trap\"" | "\"iso_trap\""
reltript ::= "{\"c\":" cid ",\"p\":" ptript ",\"a\":" tok ",\"pt\":" tok "}"
ptript ::= "\"right_tri\"" | "\"right_iso_tri\"" | "\"iso_tri\""
relpair ::= "{\"c\":" cid ",\"p\":" ppair ",\"a\":" tok ",\"b\":" tok "}"
ppair ::= "\"perp_lp\"" | "\"perp_ll\"" | "\"face_perp\"" | "\"eq_len\""
relptsrc ::= "{\"c\":" cid ",\"p\":" pptsrc ",\"pt\":" tok ",\"a\":" tok "}"
pptsrc ::= "\"mid\"" | "\"cent\""
relptpair ::= "{\"c\":" cid ",\"p\":" pptpair ",\"pt\":" tok ",\"a\":" tok ",\"b\":" tok "}"
pptpair ::= "\"proj\"" | "\"alt\"" | "\"inter_ll\"" | "\"inter_lp\""
relptqty ::= "{\"c\":" cid ",\"p\":\"div\",\"pt\":" tok ",\"a\":" tok ",\"q\":" tok "}"
relqty ::= "{\"c\":" cid ",\"p\":" pqty ",\"a\":" tok ",\"q\":" tok "}"
pqty ::= "\"len\"" | "\"height\"" | "\"area\"" | "\"vol\""
relpairqty ::= "{\"c\":" cid ",\"p\":" ppairqty ",\"a\":" tok ",\"b\":" tok ",\"q\":" tok "}"
ppairqty ::= "\"ang_lp\"" | "\"ang_pp\"" | "\"dihed\"" | "\"ang_ll\"" | "\"ratio\""
relvtxqty ::= "{\"c\":" cid ",\"p\":\"ang_vtx\",\"a\":" tok ",\"pt\":" tok ",\"q\":" tok "}"
rellist ::= "" | relitem ("," relitem)*
goalitem ::= goalvol | goaldistptpl | goaldistptln | goaldistll | goaldistlp | goaldistplpl | goallen | goalarea | goalanglp | goalangpp | goalangll | goallratio | goalaratio
goalvol ::= "{\"c\":" cid ",\"t\":\"vol\",\"tgt\":" tok "}"
goaldistptpl ::= "{\"c\":" cid ",\"t\":\"dist_pt_plane\",\"a\":" tok ",\"b\":" tok "}"
goaldistptln ::= "{\"c\":" cid ",\"t\":\"dist_pt_line\",\"a\":" tok ",\"b\":" tok "}"
goaldistll ::= "{\"c\":" cid ",\"t\":\"dist_line_line\",\"a\":" tok ",\"b\":" tok "}"
goaldistlp ::= "{\"c\":" cid ",\"t\":\"dist_line_plane\",\"a\":" tok ",\"b\":" tok "}"
goaldistplpl ::= "{\"c\":" cid ",\"t\":\"dist_planes\",\"a\":" tok ",\"b\":" tok "}"
goallen ::= "{\"c\":" cid ",\"t\":\"len\",\"a\":" tok "}"
goalarea ::= "{\"c\":" cid ",\"t\":\"area\",\"a\":" tok "}"
goalanglp ::= "{\"c\":" cid ",\"t\":\"ang_lp\",\"a\":" tok ",\"b\":" tok "}"
goalangpp ::= "{\"c\":" cid ",\"t\":\"ang_pp\",\"a\":" tok ",\"b\":" tok "}"
goalangll ::= "{\"c\":" cid ",\"t\":\"ang_ll\",\"a\":" tok ",\"b\":" tok "}"
goallratio ::= "{\"c\":" cid ",\"t\":\"lratio\",\"a\":" tok ",\"b\":" tok "}"
goalaratio ::= "{\"c\":" cid ",\"t\":\"aratio\",\"a\":" tok ",\"b\":" tok "}"
goallist ::= "" | goalitem ("," goalitem)*
unresitem ::= "{\"c\":" cid ",\"k\":" ukind "}"
ukind ::= "\"ambig\"" | "\"missing\"" | "\"unsup\"" | "\"contra\""
unreslist ::= "" | unresitem ("," unresitem)*
"""

COMPACT_TUPLE_V10_GBNF = r"""root ::= "{\"s\":" solidval ",\"r\":[" rellist "],\"g\":[" goallist "],\"u\":[" unreslist "]}"
solidval ::= "null" | "[" cid "," stype "," tok "," bit "]"
stype ::= "\"pyr\"" | "\"pri\"" | "\"cube\"" | "\"box\""
bit ::= "0" | "1"
cid ::= [0-9] | [1-9][0-9]
tok ::= "\"" [A-Za-z0-9'.°√/*+-]{1,24} "\""
relitem ::= relbaseq | relbasenq | reltript | relpair | relptsrc | relptpair | relptqty | relqty | relpairqty | relvtxqty
relbaseq ::= "[" cid "," pbaseq "," tok ("," tok)? "]"
pbaseq ::= "\"reg_poly\"" | "\"rhom\""
relbasenq ::= "[" cid "," pbasenq "," tok ("," tok)? "]"
pbasenq ::= "\"rect\"" | "\"para\"" | "\"trap\"" | "\"iso_trap\""
reltript ::= "[" cid "," ptript "," tok "," tok "]"
ptript ::= "\"right_tri\"" | "\"right_iso_tri\"" | "\"iso_tri\""
relpair ::= "[" cid "," ppair "," tok "," tok "]"
ppair ::= "\"perp_lp\"" | "\"perp_ll\"" | "\"face_perp\"" | "\"eq_len\""
relptsrc ::= "[" cid "," pptsrc "," tok "," tok "]"
pptsrc ::= "\"mid\"" | "\"cent\""
relptpair ::= "[" cid "," pptpair "," tok "," tok "," tok "]"
pptpair ::= "\"proj\"" | "\"alt\"" | "\"inter_ll\"" | "\"inter_lp\""
relptqty ::= "[" cid ",\"div\"," tok "," tok "," tok "]"
relqty ::= "[" cid "," pqty "," tok "," tok "]"
pqty ::= "\"len\"" | "\"height\"" | "\"area\"" | "\"vol\""
relpairqty ::= "[" cid "," ppairqty "," tok "," tok "," tok "]"
ppairqty ::= "\"ang_lp\"" | "\"ang_pp\"" | "\"dihed\"" | "\"ang_ll\"" | "\"ratio\""
relvtxqty ::= "[" cid ",\"ang_vtx\"," tok "," tok "," tok "]"
rellist ::= "" | relitem ("," relitem)*
goalitem ::= goalvol | goaldistptpl | goaldistptln | goaldistll | goaldistlp | goaldistplpl | goallen | goalarea | goalanglp | goalangpp | goalangll | goallratio | goalaratio
goalvol ::= "[" cid ",\"vol\"," tok "]"
goaldistptpl ::= "[" cid ",\"dist_pt_plane\"," tok "," tok "]"
goaldistptln ::= "[" cid ",\"dist_pt_line\"," tok "," tok "]"
goaldistll ::= "[" cid ",\"dist_line_line\"," tok "," tok "]"
goaldistlp ::= "[" cid ",\"dist_line_plane\"," tok "," tok "]"
goaldistplpl ::= "[" cid ",\"dist_planes\"," tok "," tok "]"
goallen ::= "[" cid ",\"len\"," tok "]"
goalarea ::= "[" cid ",\"area\"," tok "]"
goalanglp ::= "[" cid ",\"ang_lp\"," tok "," tok "]"
goalangpp ::= "[" cid ",\"ang_pp\"," tok "," tok "]"
goalangll ::= "[" cid ",\"ang_ll\"," tok "," tok "]"
goallratio ::= "[" cid ",\"lratio\"," tok "," tok "]"
goalaratio ::= "[" cid ",\"aratio\"," tok "," tok "]"
goallist ::= "" | goalitem ("," goalitem)*
unresitem ::= "[" cid "," ukind "]"
ukind ::= "\"ambig\"" | "\"missing\"" | "\"unsup\"" | "\"contra\""
unreslist ::= "" | unresitem ("," unresitem)*
"""

_T10_REL_ENTITY_ONLY_1 = frozenset({"rect", "para"})
_T10_REL_ENTITY_OPT_QTY = frozenset({"reg_poly", "rhom"})
_T10_REL_ENTITY_OPT_B = frozenset({"trap", "iso_trap"})
_T10_REL_ENTITY_PT = frozenset({"right_tri", "right_iso_tri", "iso_tri", "mid", "cent"})
_T10_REL_ENTITY_ENTITY = frozenset({"perp_lp", "perp_ll", "face_perp", "eq_len"})
_T10_REL_ENTITY_QTY = frozenset({"len", "height", "area", "vol"})
_T10_REL_ENTITY_PT_QTY = frozenset({"div", "ang_vtx"})
_T10_REL_ENTITY_ENTITY_PT = frozenset({"proj", "alt", "inter_ll", "inter_lp"})
_T10_REL_ENTITY_ENTITY_QTY = frozenset({"ang_lp", "ang_pp", "ang_ll", "dihed", "ratio"})
_T10_GOAL_1ARG_A = frozenset({"len", "area"})


def dict_v9_to_compact_tuple_v10(v9_obj: dict[str, Any]) -> dict[str, Any]:
    """Losslessly convert a `v9_dict` compact extraction object into `compact_tuple_v10` positional tuples."""
    if not isinstance(v9_obj, dict):
        return v9_obj
    out_r: list[Any] = []
    for item in v9_obj.get("r") or ():
        if isinstance(item, list):
            out_r.append(list(item))
            continue
        if not isinstance(item, dict):
            continue
        cid = item.get("c")
        p = str(item.get("p") or "").strip()
        a = item.get("a")
        b = item.get("b")
        pt = item.get("pt")
        q = item.get("q")
        if p in _T10_REL_ENTITY_ONLY_1:
            out_r.append([cid, p, a])
        elif p in _T10_REL_ENTITY_OPT_QTY:
            out_r.append([cid, p, a, q] if q not in (None, "", -1) else [cid, p, a])
        elif p in _T10_REL_ENTITY_OPT_B:
            out_r.append([cid, p, a, b] if b not in (None, "", -1) else [cid, p, a])
        elif p in _T10_REL_ENTITY_PT:
            out_r.append([cid, p, a, pt])
        elif p in _T10_REL_ENTITY_ENTITY:
            out_r.append([cid, p, a, b])
        elif p in _T10_REL_ENTITY_QTY:
            out_r.append([cid, p, a, q])
        elif p in _T10_REL_ENTITY_PT_QTY:
            out_r.append([cid, p, a, pt, q])
        elif p in _T10_REL_ENTITY_ENTITY_PT:
            out_r.append([cid, p, a, b, pt])
        elif p in _T10_REL_ENTITY_ENTITY_QTY:
            out_r.append([cid, p, a, b, q])
        else:
            row: list[Any] = [cid, p, a]
            if b not in (None, "", -1):
                row.append(b)
            if pt not in (None, "", -1):
                row.append(pt)
            if q not in (None, "", -1):
                row.append(q)
            out_r.append(row)

    out_g: list[Any] = []
    for g in v9_obj.get("g") or ():
        if isinstance(g, list):
            out_g.append(list(g))
            continue
        if not isinstance(g, dict):
            continue
        cid = g.get("c")
        t = str(g.get("t") or "").strip()
        if t == "vol":
            out_g.append([cid, t, g.get("tgt")])
        elif t in _T10_GOAL_1ARG_A:
            out_g.append([cid, t, g.get("a")])
        else:
            out_g.append([cid, t, g.get("a"), g.get("b")])

    out_u: list[Any] = []
    for u in v9_obj.get("u") or ():
        if isinstance(u, list):
            out_u.append(list(u))
        elif isinstance(u, dict):
            out_u.append([u.get("c"), u.get("k")])

    return {"s": v9_obj.get("s"), "r": out_r, "g": out_g, "u": out_u}


def expand_compact_tuple_v10_to_v9_dict(tuple_obj: dict[str, Any]) -> dict[str, Any]:
    """Deterministically expand `compact_tuple_v10` positional arrays into canonical `v9_dict` records."""
    if not isinstance(tuple_obj, dict):
        return tuple_obj
    out_r: list[Any] = []
    for item in tuple_obj.get("r") or ():
        if isinstance(item, dict):
            out_r.append(item)
            continue
        if not isinstance(item, list) or len(item) < 3:
            continue
        cid = item[0]
        p = str(item[1] or "").strip()
        a = item[2]
        d: dict[str, Any] = {"c": cid, "p": p, "a": a}
        if p in _T10_REL_ENTITY_ONLY_1:
            pass
        elif p in _T10_REL_ENTITY_OPT_QTY:
            if len(item) >= 4 and item[3] not in (None, "", -1):
                d["q"] = item[3]
        elif p in _T10_REL_ENTITY_OPT_B:
            if len(item) >= 4 and item[3] not in (None, "", -1):
                d["b"] = item[3]
        elif p in _T10_REL_ENTITY_PT:
            if len(item) >= 4:
                d["pt"] = item[3]
        elif p in _T10_REL_ENTITY_ENTITY:
            if len(item) >= 4:
                d["b"] = item[3]
        elif p in _T10_REL_ENTITY_QTY:
            if len(item) >= 4:
                d["q"] = item[3]
        elif p in _T10_REL_ENTITY_PT_QTY:
            if len(item) >= 4:
                d["pt"] = item[3]
            if len(item) >= 5:
                d["q"] = item[4]
        elif p in _T10_REL_ENTITY_ENTITY_PT:
            if len(item) >= 4:
                d["b"] = item[3]
            if len(item) >= 5:
                d["pt"] = item[4]
        elif p in _T10_REL_ENTITY_ENTITY_QTY:
            if len(item) >= 4:
                d["b"] = item[3]
            if len(item) >= 5:
                d["q"] = item[4]
        else:
            for idx_extra, val in enumerate(item[3:], start=3):
                if val not in (None, "", -1):
                    d[f"arg{idx_extra}"] = val
        out_r.append(d)

    out_g: list[Any] = []
    for g in tuple_obj.get("g") or ():
        if isinstance(g, dict):
            out_g.append(g)
            continue
        if not isinstance(g, list) or len(g) < 3:
            continue
        cid = g[0]
        t = str(g[1] or "").strip()
        if t == "vol":
            out_g.append({"c": cid, "t": t, "tgt": g[2]})
        elif t in _T10_GOAL_1ARG_A:
            out_g.append({"c": cid, "t": t, "a": g[2]})
        else:
            gd: dict[str, Any] = {"c": cid, "t": t, "a": g[2]}
            if len(g) >= 4 and g[3] not in (None, "", -1):
                gd["b"] = g[3]
            out_g.append(gd)

    out_u: list[Any] = []
    for u in tuple_obj.get("u") or ():
        if isinstance(u, dict):
            out_u.append(u)
        elif isinstance(u, list) and len(u) >= 2:
            out_u.append({"c": u[0], "k": u[1]})

    return {"s": tuple_obj.get("s"), "r": out_r, "g": out_g, "u": out_u}


def _gbnf_str_literal(val: str) -> str:
    esc = val.replace("\\", "\\\\").replace('"', '\\"')
    return f'"\\"{esc}\\""'


def _gbnf_union(items: list[str]) -> str:
    seen: list[str] = []
    for x in items:
        if x not in seen:
            seen.append(x)
    return " | ".join(_gbnf_str_literal(x) for x in seen)


def build_compact_grammar_for_context(
    ctx: "CompactClauseContext",
    *,
    clause_subset: list[IndexedClause] | None = None,
    closure_mode: str = DEFAULT_CLOSURE_MODE,
    allow_sim_carrier: bool = False,
    wire_format: str = "v9_dict",
) -> str:
    """Build a per-problem, clause-scoped, arity-safe whitespace-free GBNF grammar over exact source literals."""
    eff_wf = "compact_tuple_v10" if str(wire_format).strip().lower() == "compact_tuple_v10" else "v9_dict"
    if resolve_runtime_profile() not in ("b2", "p2", "p3", "p4"):
        return _build_compact_grammar_for_context_uncached(
            ctx,
            clause_subset=clause_subset,
            closure_mode=closure_mode,
            allow_sim_carrier=allow_sim_carrier,
            wire_format=eff_wf,
        )
    active_clauses = clause_subset if clause_subset is not None else ctx.clauses
    cache_key = (
        eff_wf,
        str(closure_mode),
        bool(allow_sim_carrier),
        _b1_closure_enabled(),
        bool(resolve_p2_closure_enabled()),
        bool(resolve_p3_expansion_enabled()),
        bool(SIM_ONLY_UNRESOLVED_WITHOUT_FACTS),
        ctx.working_text,
        tuple((c.clause_id, c.start, c.end, c.text) for c in active_clauses),
        tuple((e.kind, e.label, e.vertices, e.clause_ids, e.solid_subtype, e.is_regular_solid) for e in ctx.entities),
        tuple((q.raw_token, q.canon_expr, q.implied_unit, q.clause_ids) for q in ctx.quantities),
    )
    with _GRAMMAR_LRU_LOCK:
        cached = _GRAMMAR_LRU_CACHE.get(cache_key)
        if cached is not None:
            _GRAMMAR_LRU_CACHE.move_to_end(cache_key)
            _GRAMMAR_LRU_STATS["hits"] += 1
            return cached
    grammar = _build_compact_grammar_for_context_uncached(
        ctx,
        clause_subset=clause_subset,
        closure_mode=closure_mode,
        allow_sim_carrier=allow_sim_carrier,
        wire_format=eff_wf,
    )
    with _GRAMMAR_LRU_LOCK:
        if cache_key not in _GRAMMAR_LRU_CACHE:
            _GRAMMAR_LRU_STATS["misses"] += 1
        _GRAMMAR_LRU_CACHE[cache_key] = grammar
        _GRAMMAR_LRU_CACHE.move_to_end(cache_key)
        while len(_GRAMMAR_LRU_CACHE) > _GRAMMAR_LRU_MAX_ENTRIES:
            _GRAMMAR_LRU_CACHE.popitem(last=False)
    return grammar


def _build_compact_grammar_for_context_uncached(
    ctx: "CompactClauseContext",
    *,
    clause_subset: list[IndexedClause] | None = None,
    closure_mode: str = DEFAULT_CLOSURE_MODE,
    allow_sim_carrier: bool = False,
    wire_format: str = "v9_dict",
) -> str:
    """Uncached GBNF builder for `build_compact_grammar_for_context`."""
    is_t10 = str(wire_format).strip().lower() == "compact_tuple_v10"
    use_v7 = closure_mode != "v6"
    use_v9 = closure_mode == V9_CLOSURE_MODE
    active_clauses = clause_subset if clause_subset is not None else ctx.clauses
    target_cids = [str(c.clause_id) for c in active_clauses]
    target_cid_set = {c.clause_id for c in active_clauses}
    cid_rule = " | ".join(f'"{c}"' for c in target_cids) or '"0"'

    all_solids = [e for e in ctx.entities if e.kind == "solid"]
    base_polys_from_solids: list[str] = []
    top_polys_from_solids: list[str] = []
    for se in all_solids:
        left_s, right_s = se.label.split(".", 1)
        base_lbl = right_s if se.solid_subtype == "pyr" else left_s
        if base_lbl and base_lbl not in base_polys_from_solids:
            base_polys_from_solids.append(base_lbl)
        if se.solid_subtype != "pyr" and right_s and right_s not in top_polys_from_solids:
            top_polys_from_solids.append(right_s)

    lines: list[str] = [
        f"cid ::= {cid_rule}",
        'bit ::= "0" | "1"',
    ]

    # 1. Anchor each extracted solid to its valid clause_ids and deterministic subtype
    solid_rule_names: list[str] = []
    for idx_s, se in enumerate(all_solids):
        scids = [str(c) for c in se.clause_ids if c in target_cid_set]
        if not scids:
            continue
        scid_rule = " | ".join(f'"{c}"' for c in scids)
        stype_val = se.solid_subtype if se.solid_subtype in ("pyr", "pri", "cube", "box") else "pyr"
        is_oblique = any("xiên" in c.text.lower() for c in ctx.clauses if c.clause_id in se.clause_ids)
        bit_rule = '"0"' if is_oblique else ('"1"' if (se.is_regular_solid or stype_val in ("cube", "box")) else '"0"')
        rname = f"solid{idx_s}"
        lines.append(
            rf'{rname} ::= "[" ({scid_rule}) "," {_gbnf_str_literal(stype_val)} "," {_gbnf_str_literal(se.label)} "," {bit_rule} "]"'
        )
        solid_rule_names.append(rname)

    if solid_rule_names:
        lines.append("solidreq ::= " + " | ".join(solid_rule_names))
        lines.append('solidval ::= "null" | solidreq')
    else:
        lines.append('solidval ::= "null"')

    # 2. Clause-local relation rules (relc{cid})
    poly_verts_len = {e.label: len(e.vertices) for e in ctx.entities if e.kind == "poly"}

    rel_clause_rules: list[str] = []
    for cl in active_clauses:
        cid = cl.clause_id
        clow = cl.text.lower()
        # Exclude pure question clauses from relation rules (enforced by GOAL_CLAUSE_USED_AS_PREMISE)
        if _PURE_QUESTION_RE.match(cl.text) and not _PREMISE_MARKERS_IN_CLAUSE_RE.search(clow):
            continue

        c_polys: list[str] = []
        for e in ctx.entities:
            if e.kind != "poly" or cid not in e.clause_ids:
                continue
            # Only include base polygons in a clause if explicitly referenced outside solid notation, "đáy" is present, or v9 cube/box clause
            allow_implicit_solid_base = (
                "đáy" in clow
                or (use_v9 and ("lập phương" in clow or "hộp chữ nhật" in clow))
            )
            if e.label in top_polys_from_solids:
                if not re.search(rf"(?<![A-Z0-9'.]){re.escape(e.label)}(?![A-Z0-9'])", cl.text) and not any(
                    w in clow for w in ("hai đáy", "mặt trên", "đáy trên")
                ):
                    continue
            if e.label in base_polys_from_solids and not allow_implicit_solid_base:
                if not re.search(rf"(?<![A-Z0-9'.]){re.escape(e.label)}(?![A-Z0-9'])", cl.text):
                    continue
            if e.label not in c_polys:
                c_polys.append(e.label)
        if "đáy" in clow or (use_v9 and ("lập phương" in clow or "hộp chữ nhật" in clow)):
            for bp in base_polys_from_solids:
                if bp not in c_polys:
                    c_polys.append(bp)

        c_tris = [p for p in c_polys if poly_verts_len.get(p, 3) == 3]
        c_quads = [p for p in c_polys if poly_verts_len.get(p, 3) >= 4]
        c_segs = [e.label for e in ctx.entities if e.kind == "seg" and cid in e.clause_ids]
        c_pts = [e.label for e in ctx.entities if e.kind == "point" and cid in e.clause_ids]
        c_len_qtys = [q.raw_token for q in ctx.quantities if cid in q.clause_ids and q.implied_unit == ""]
        c_ratio_qtys = [
            q.raw_token
            for q in ctx.quantities
            if cid in q.clause_ids and q.implied_unit == "" and "a" not in q.canon_expr.lower()
        ]
        c_ang_qtys = [
            q.raw_token
            for q in ctx.quantities
            if cid in q.clause_ids and q.implied_unit in ("deg", "sin", "cos", "tan", "cot")
        ]
        c_reg_pyr = [
            e.label
            for e in all_solids
            if (
                (e.is_regular_solid and e.solid_subtype == "pyr" and ("cạnh bên" in clow or "tứ diện đều" in clow or cid in e.clause_ids))
                or (use_v9 and any(w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh")))
            )
        ]
        c_len_tgts = list(dict.fromkeys(c_segs if c_segs else c_reg_pyr))
        c_solids = [e.label for e in all_solids if cid in e.clause_ids] or [e.label for e in all_solids]

        pfx = f"rc{cid}"
        if c_polys:
            lines.append(f"{pfx}poly ::= {_gbnf_union(c_polys)}")
        if c_tris:
            lines.append(f"{pfx}tri ::= {_gbnf_union(c_tris)}")
        if c_quads:
            lines.append(f"{pfx}quad ::= {_gbnf_union(c_quads)}")
        if c_segs:
            lines.append(f"{pfx}seg ::= {_gbnf_union(c_segs)}")
        if c_pts:
            lines.append(f"{pfx}pt ::= {_gbnf_union(c_pts)}")
        if c_len_qtys:
            lines.append(f"{pfx}lqty ::= {_gbnf_union(c_len_qtys)}")
        if c_ratio_qtys:
            lines.append(f"{pfx}rqty ::= {_gbnf_union(c_ratio_qtys)}")
        if c_ang_qtys:
            lines.append(f"{pfx}aqty ::= {_gbnf_union(c_ang_qtys)}")
        if c_len_tgts:
            lines.append(f"{pfx}lentgt ::= {_gbnf_union(c_len_tgts)}")
        if c_solids:
            lines.append(f"{pfx}sol ::= {_gbnf_union(c_solids)}")

        def _cue(v5_kind: str) -> bool:
            return any(c in clow for c in _PREDICATE_LEXICAL_CUES[v5_kind])

        ang_spans = [
            sp
            for sp in re.split(r"[,;]", cl.text)
            if re.search(r"(?<!vuông\s)\bgóc\b|\b(?:sin|cos|tan|cot)\b|°", sp.lower())
        ]

        def _span_has_poly(sp: str) -> bool:
            return bool(
                any(re.search(rf"(?<![A-Z0-9'.]){re.escape(p)}(?![A-Z0-9'])", sp) for p in c_polys)
                or ("đáy" in sp.lower() and len(c_polys) >= 1)
            )

        def _span_poly_count(sp: str) -> int:
            hits = {p for p in c_polys if re.search(rf"(?<![A-Z0-9'.]){re.escape(p)}(?![A-Z0-9'])", sp)}
            if "đáy" in sp.lower() and base_polys_from_solids:
                hits.update(p for p in base_polys_from_solids if p in c_polys)
            return len(hits)

        def _span_segs(sp: str) -> list[str]:
            return [s for s in c_segs if re.search(rf"(?<![A-Z0-9']){re.escape(s)}(?![A-Z0-9'])", sp)]

        allow_ang_lp = (
            bool(c_polys and c_segs and c_ang_qtys and _cue("line_plane_angle"))
            and (
                not ang_spans
                or any(_span_has_poly(sp) and len(_span_segs(sp)) >= 1 for sp in ang_spans)
            )
        )
        allow_ang_pp = (
            bool(len(c_polys) >= 2 and c_ang_qtys and _cue("plane_plane_angle"))
            and (
                not ang_spans
                or any(_span_poly_count(sp) >= 2 for sp in ang_spans)
            )
        )
        allow_ang_ll = (
            bool(len(c_segs) >= 2 and c_ang_qtys and _cue("line_line_angle"))
            and (
                not ang_spans
                or any(len(_span_segs(sp)) >= 2 and not _span_has_poly(sp) for sp in ang_spans)
            )
        )
        has_ratio_cue = any(w in clow for w in ("chia", "tỉ số", "tỷ số", "gấp", "nửa", "lần", "/")) or bool(
            re.search(r"\b[A-Z][0-9']*=[0-9]+\s*\*?\s*[A-Z][0-9']*\b", cl.text)
        )

        c_rels: list[str] = []
        has_sspair = False
        if c_polys:
            if _cue("regular_polygon"):
                reg_tgt = f"{pfx}poly"
                if use_v7:
                    has_quad_reg = any(w in clow for w in ("hình vuông", "tứ giác đều", "ngũ giác đều", "lục giác đều", "đa giác đều", "lập phương"))
                    has_tri_reg = "tam giác đều" in clow
                    if has_tri_reg and not has_quad_reg and c_tris:
                        reg_tgt = f"{pfx}tri"
                    elif has_quad_reg and not has_tri_reg and c_quads:
                        reg_tgt = f"{pfx}quad"
                if resolve_p2_closure_enabled() and not re.search(r"\bđáy\b[^.;,?!]*?(?:tam\s+giác\s+đều|hình\s+vuông|tứ\s+giác\s+đều)", clow):
                    explicit_lat_regs = [
                        ml.group(1)
                        for ml in re.finditer(r"\bmặt\s+bên\s+([A-Z][0-9']*'(?:[A-Z][0-9']*'){2,5})\s+(?:là\s+)?(?:tam\s+giác\s+đều|hình\s+vuông)", cl.text)
                        if ml.group(1) in c_polys
                    ]
                    if explicit_lat_regs:
                        lines.append(f"{pfx}reglat ::= {_gbnf_union(explicit_lat_regs)}")
                        reg_tgt = f"{pfx}reglat"
                if c_len_qtys:
                    lines.append(
                        rf'{pfx}regp ::= "[{cid},\"reg_poly\"," {reg_tgt} ("," {pfx}lqty)? "]"'
                        if is_t10
                        else rf'{pfx}regp ::= "{{\"c\":{cid},\"p\":\"reg_poly\",\"a\":" {reg_tgt} (",\"q\":" {pfx}lqty)? "}}"'
                    )
                else:
                    lines.append(
                        rf'{pfx}regp ::= "[{cid},\"reg_poly\"," {reg_tgt} "]"'
                        if is_t10
                        else rf'{pfx}regp ::= "{{\"c\":{cid},\"p\":\"reg_poly\",\"a\":" {reg_tgt} "}}"'
                    )
                c_rels.append(f"{pfx}regp")
            if c_quads:
                if _cue("rhombus"):
                    if c_len_qtys:
                        lines.append(
                            rf'{pfx}rhom ::= "[{cid},\"rhom\"," {pfx}quad ("," {pfx}lqty)? "]"'
                            if is_t10
                            else rf'{pfx}rhom ::= "{{\"c\":{cid},\"p\":\"rhom\",\"a\":" {pfx}quad (",\"q\":" {pfx}lqty)? "}}"'
                        )
                    else:
                        lines.append(
                            rf'{pfx}rhom ::= "[{cid},\"rhom\"," {pfx}quad "]"'
                            if is_t10
                            else rf'{pfx}rhom ::= "{{\"c\":{cid},\"p\":\"rhom\",\"a\":" {pfx}quad "}}"'
                        )
                    c_rels.append(f"{pfx}rhom")
                quad_kinds = [
                    name
                    for name, vkind in (("rect", "rectangle"), ("para", "parallelogram"), ("trap", "trapezoid"), ("iso_trap", "isosceles_trapezoid"))
                    if _cue(vkind)
                ]
                if quad_kinds:
                    qk_rule = " | ".join(f'"\\"{q}\\""' for q in quad_kinds)
                    if c_segs and any(q in ("trap", "iso_trap") for q in quad_kinds):
                        lines.append(
                            rf'{pfx}basenq ::= "[{cid}," ({qk_rule}) "," {pfx}quad ("," {pfx}seg)? "]"'
                            if is_t10
                            else rf'{pfx}basenq ::= "{{\"c\":{cid},\"p\":" ({qk_rule}) ",\"a\":" {pfx}quad (",\"b\":" {pfx}seg)? "}}"'
                        )
                    else:
                        lines.append(
                            rf'{pfx}basenq ::= "[{cid}," ({qk_rule}) "," {pfx}quad "]"'
                            if is_t10
                            else rf'{pfx}basenq ::= "{{\"c\":{cid},\"p\":" ({qk_rule}) ",\"a\":" {pfx}quad "}}"'
                        )
                    c_rels.append(f"{pfx}basenq")
            if c_tris and c_pts:
                tri_pts = [pt for pt in c_pts if any(pt in t for t in c_tris)]
                if tri_pts:
                    lines.append(f"{pfx}tript ::= {_gbnf_union(tri_pts)}")
                    tri_shapes: list[str] = []
                    if _cue("right_angle") and ("tam giác" in clow or "vuông tại" in clow or "vuông ở" in clow or "vuông cân" in clow or "90" in clow):
                        tri_shapes.append('"\\"right_tri\\""')
                        if "vuông cân" in clow:
                            tri_shapes.append('"\\"right_iso_tri\\""')
                    if _cue("equal_length") and ("cân" in clow):
                        tri_shapes.append('"\\"iso_tri\\""')
                    if tri_shapes:
                        lines.append(
                            rf'{pfx}triptr ::= "[{cid}," ({" | ".join(tri_shapes)}) "," {pfx}tri "," {pfx}tript "]"'
                            if is_t10
                            else rf'{pfx}triptr ::= "{{\"c\":{cid},\"p\":" ({" | ".join(tri_shapes)}) ",\"a\":" {pfx}tri ",\"pt\":" {pfx}tript "}}"'
                        )
                        c_rels.append(f"{pfx}triptr")
                    if c_ang_qtys and _cue("vertex_angle"):
                        ang_pt_rule = f"{pfx}tript"
                        if resolve_p2_closure_enabled():
                            m_sym_ang = re.search(r"∠\s*([A-Z][0-9']*')([A-Z][0-9']*')([A-Z][0-9']*')", cl.text)
                            if m_sym_ang and m_sym_ang.group(2) in tri_pts:
                                lines.append(f"{pfx}angvpt ::= {_gbnf_str_literal(m_sym_ang.group(2))}")
                                ang_pt_rule = f"{pfx}angvpt"
                        lines.append(
                            rf'{pfx}angvtx ::= "[{cid},\"ang_vtx\"," {pfx}tri "," {ang_pt_rule} "," {pfx}aqty "]"'
                            if is_t10
                            else rf'{pfx}angvtx ::= "{{\"c\":{cid},\"p\":\"ang_vtx\",\"a\":" {pfx}tri ",\"pt\":" {ang_pt_rule} ",\"q\":" {pfx}aqty "}}"'
                        )
                        c_rels.append(f"{pfx}angvtx")
            if len(c_polys) >= 2 and (_cue("face_perpendicular_base") or allow_ang_pp):
                if len(c_polys) <= 5:
                    pp_alts = [
                        (rf'"\"{a}\",\"{b}\""' if is_t10 else rf'"\"{a}\",\"b\":\"{b}\""')
                        for a in c_polys for b in c_polys if a != b
                    ]
                    lines.append(f"{pfx}pppair ::= " + " | ".join(pp_alts))
                if _cue("face_perpendicular_base"):
                    if len(c_polys) <= 5:
                        lines.append(
                            rf'{pfx}facep ::= "[{cid},\"face_perp\"," {pfx}pppair "]"'
                            if is_t10
                            else rf'{pfx}facep ::= "{{\"c\":{cid},\"p\":\"face_perp\",\"a\":" {pfx}pppair "}}"'
                        )
                    else:
                        lines.append(
                            rf'{pfx}facep ::= "[{cid},\"face_perp\"," {pfx}poly "," {pfx}poly "]"'
                            if is_t10
                            else rf'{pfx}facep ::= "{{\"c\":{cid},\"p\":\"face_perp\",\"a\":" {pfx}poly ",\"b\":" {pfx}poly "}}"'
                        )
                    c_rels.append(f"{pfx}facep")
                if allow_ang_pp:
                    if len(c_polys) <= 5:
                        lines.append(
                            rf'{pfx}angpp ::= "[{cid},\"ang_pp\"," {pfx}pppair "," {pfx}aqty "]"'
                            if is_t10
                            else rf'{pfx}angpp ::= "{{\"c\":{cid},\"p\":\"ang_pp\",\"a\":" {pfx}pppair ",\"q\":" {pfx}aqty "}}"'
                        )
                    else:
                        lines.append(
                            rf'{pfx}angpp ::= "[{cid},\"ang_pp\"," {pfx}poly "," {pfx}poly "," {pfx}aqty "]"'
                            if is_t10
                            else rf'{pfx}angpp ::= "{{\"c\":{cid},\"p\":\"ang_pp\",\"a\":" {pfx}poly ",\"b\":" {pfx}poly ",\"q\":" {pfx}aqty "}}"'
                        )
                    c_rels.append(f"{pfx}angpp")
            if c_len_qtys and _cue("face_area"):
                lines.append(
                    rf'{pfx}area ::= "[{cid},\"area\"," {pfx}poly "," {pfx}lqty "]"'
                    if is_t10
                    else rf'{pfx}area ::= "{{\"c\":{cid},\"p\":\"area\",\"a\":" {pfx}poly ",\"q\":" {pfx}lqty "}}"'
                )
                c_rels.append(f"{pfx}area")
            if len(c_segs) >= 2 and c_ang_qtys and _cue("dihedral_angle"):
                if len(c_segs) <= 5:
                    ss_alts = [
                        (rf'"\"{a}\",\"{b}\""' if is_t10 else rf'"\"{a}\",\"b\":\"{b}\""')
                        for a in c_segs for b in c_segs if a != b
                    ]
                    lines.append(f"{pfx}sspair ::= " + " | ".join(ss_alts))
                    has_sspair = True
                    lines.append(
                        rf'{pfx}dihed ::= "[{cid},\"dihed\"," {pfx}sspair "," {pfx}aqty "]"'
                        if is_t10
                        else rf'{pfx}dihed ::= "{{\"c\":{cid},\"p\":\"dihed\",\"a\":" {pfx}sspair ",\"q\":" {pfx}aqty "}}"'
                    )
                else:
                    lines.append(
                        rf'{pfx}dihed ::= "[{cid},\"dihed\"," {pfx}seg "," {pfx}seg "," {pfx}aqty "]"'
                        if is_t10
                        else rf'{pfx}dihed ::= "{{\"c\":{cid},\"p\":\"dihed\",\"a\":" {pfx}seg ",\"b\":" {pfx}seg ",\"q\":" {pfx}aqty "}}"'
                    )
                c_rels.append(f"{pfx}dihed")
        if c_segs:
            perp_lp_ok = (
                any(w in clow for w in ("vuông góc", "⊥", "đường cao", "trục"))
                if use_v7
                else _cue("perpendicular_line_plane")
            )
            if c_polys and perp_lp_ok:
                lp_pairs = (
                    [
                        (rf'"\"{s}\",\"{p}\""' if is_t10 else rf'"\"{s}\",\"b\":\"{p}\""')
                        for s in c_segs
                        for p in c_polys
                        if not set(re.findall(r"[A-Z][0-9]*'*", s)).issubset(set(re.findall(r"[A-Z][0-9]*'*", p)))
                    ]
                    if _b1_closure_enabled()
                    else []
                )
                if lp_pairs and len(lp_pairs) <= 16:
                    lines.append(f"{pfx}lppair ::= " + " | ".join(lp_pairs))
                    lines.append(
                        rf'{pfx}perplp ::= "[{cid},\"perp_lp\"," {pfx}lppair "]"'
                        if is_t10
                        else rf'{pfx}perplp ::= "{{\"c\":{cid},\"p\":\"perp_lp\",\"a\":" {pfx}lppair "}}"'
                    )
                    c_rels.append(f"{pfx}perplp")
                elif lp_pairs or not _b1_closure_enabled():
                    lines.append(
                        rf'{pfx}perplp ::= "[{cid},\"perp_lp\"," {pfx}seg "," {pfx}poly "]"'
                        if is_t10
                        else rf'{pfx}perplp ::= "{{\"c\":{cid},\"p\":\"perp_lp\",\"a\":" {pfx}seg ",\"b\":" {pfx}poly "}}"'
                    )
                    c_rels.append(f"{pfx}perplp")
            if len(c_segs) >= 2:
                pair_ll_preds: list[str] = []
                if _cue("perpendicular_lines"):
                    pair_ll_preds.append('"\\"perp_ll\\""')
                eq_len_ok = _cue("equal_length")
                if eq_len_ok and resolve_p2_closure_enabled():
                    has_seg_eq_seg = bool(
                        re.search(
                            r"\b[A-Z][0-9']*'?[A-Z][0-9']*'?\s*=\s*[A-Z][0-9']*'?[A-Z][0-9']*'?(?![A-Z0-9'])",
                            cl.text,
                        )
                    )
                    has_congruence_cue = any(
                        w in clow
                        for w in (
                            "bằng nhau",
                            "cân",
                            "đều",
                            "hình vuông",
                            "hình thoi",
                            "hình chữ nhật",
                            "hình bình hành",
                            "lập phương",
                        )
                    )
                    eq_len_ok = has_seg_eq_seg or has_congruence_cue
                if eq_len_ok:
                    pair_ll_preds.append('"\\"eq_len\\""')
                if pair_ll_preds:
                    if len(c_segs) <= 5:
                        if not has_sspair:
                            ss_alts = [
                                (rf'"\"{a}\",\"{b}\""' if is_t10 else rf'"\"{a}\",\"b\":\"{b}\""')
                                for a in c_segs for b in c_segs if a != b
                            ]
                            lines.append(f"{pfx}sspair ::= " + " | ".join(ss_alts))
                            has_sspair = True
                        lines.append(
                            rf'{pfx}pairll ::= "[{cid}," ({" | ".join(pair_ll_preds)}) "," {pfx}sspair "]"'
                            if is_t10
                            else rf'{pfx}pairll ::= "{{\"c\":{cid},\"p\":" ({" | ".join(pair_ll_preds)}) ",\"a\":" {pfx}sspair "}}"'
                        )
                    else:
                        lines.append(
                            rf'{pfx}pairll ::= "[{cid}," ({" | ".join(pair_ll_preds)}) "," {pfx}seg "," {pfx}seg "]"'
                            if is_t10
                            else rf'{pfx}pairll ::= "{{\"c\":{cid},\"p\":" ({" | ".join(pair_ll_preds)}) ",\"a\":" {pfx}seg ",\"b\":" {pfx}seg "}}"'
                        )
                    c_rels.append(f"{pfx}pairll")
            if c_pts:
                if _cue("midpoint"):
                    lines.append(
                        rf'{pfx}mid ::= "[{cid},\"mid\"," {pfx}seg "," {pfx}pt "]"'
                        if is_t10
                        else rf'{pfx}mid ::= "{{\"c\":{cid},\"p\":\"mid\",\"pt\":" {pfx}pt ",\"a\":" {pfx}seg "}}"'
                    )
                    c_rels.append(f"{pfx}mid")
                if len(c_segs) >= 2 and _cue("intersect_line_line"):
                    lines.append(
                        rf'{pfx}interll ::= "[{cid},\"inter_ll\"," {pfx}seg "," {pfx}seg "," {pfx}pt "]"'
                        if is_t10
                        else rf'{pfx}interll ::= "{{\"c\":{cid},\"p\":\"inter_ll\",\"pt\":" {pfx}pt ",\"a\":" {pfx}seg ",\"b\":" {pfx}seg "}}"'
                    )
                    c_rels.append(f"{pfx}interll")
                if c_polys and _cue("intersect_line_plane"):
                    lines.append(
                        rf'{pfx}interlp ::= "[{cid},\"inter_lp\"," {pfx}seg "," {pfx}poly "," {pfx}pt "]"'
                        if is_t10
                        else rf'{pfx}interlp ::= "{{\"c\":{cid},\"p\":\"inter_lp\",\"pt\":" {pfx}pt ",\"a\":" {pfx}seg ",\"b\":" {pfx}poly "}}"'
                    )
                    c_rels.append(f"{pfx}interlp")
                if c_ratio_qtys and has_ratio_cue:
                    lines.append(
                        rf'{pfx}div ::= "[{cid},\"div\"," {pfx}seg "," {pfx}pt "," {pfx}rqty "]"'
                        if is_t10
                        else rf'{pfx}div ::= "{{\"c\":{cid},\"p\":\"div\",\"pt\":" {pfx}pt ",\"a\":" {pfx}seg ",\"q\":" {pfx}rqty "}}"'
                    )
                    c_rels.append(f"{pfx}div")
            if allow_ang_lp:
                lines.append(
                    rf'{pfx}anglp ::= "[{cid},\"ang_lp\"," {pfx}seg "," {pfx}poly "," {pfx}aqty "]"'
                    if is_t10
                    else rf'{pfx}anglp ::= "{{\"c\":{cid},\"p\":\"ang_lp\",\"a\":" {pfx}seg ",\"b\":" {pfx}poly ",\"q\":" {pfx}aqty "}}"'
                )
                c_rels.append(f"{pfx}anglp")
            if allow_ang_ll:
                lines.append(
                    rf'{pfx}angll ::= "[{cid},\"ang_ll\"," {pfx}seg "," {pfx}seg "," {pfx}aqty "]"'
                    if is_t10
                    else rf'{pfx}angll ::= "{{\"c\":{cid},\"p\":\"ang_ll\",\"a\":" {pfx}seg ",\"b\":" {pfx}seg ",\"q\":" {pfx}aqty "}}"'
                )
                c_rels.append(f"{pfx}angll")
            if len(c_segs) >= 2 and c_ratio_qtys and has_ratio_cue:
                lines.append(
                    rf'{pfx}ratio ::= "[{cid},\"ratio\"," {pfx}seg "," {pfx}seg "," {pfx}rqty "]"'
                    if is_t10
                    else rf'{pfx}ratio ::= "{{\"c\":{cid},\"p\":\"ratio\",\"a\":" {pfx}seg ",\"b\":" {pfx}seg ",\"q\":" {pfx}rqty "}}"'
                )
                c_rels.append(f"{pfx}ratio")
        if c_pts:
            has_poly_center_cue = (
                use_v9
                and bool(re.search(r"\btâm\b", clow))
                and "trọng tâm" not in clow
                and not any(w in clow for w in ("mặt cầu", "khối cầu", "hình cầu", "nội tiếp", "ngoại tiếp", "đường tròn"))
            )
            if has_poly_center_cue and c_polys:
                lines.append(
                    rf'{pfx}cent ::= "[{cid},\"cent\"," {pfx}poly "," {pfx}pt "]"'
                    if is_t10
                    else rf'{pfx}cent ::= "{{\"c\":{cid},\"p\":\"cent\",\"pt\":" {pfx}pt ",\"a\":" {pfx}poly "}}"'
                )
                c_rels.append(f"{pfx}cent")
            elif c_tris and _cue("centroid"):
                lines.append(
                    rf'{pfx}cent ::= "[{cid},\"cent\"," {pfx}tri "," {pfx}pt "]"'
                    if is_t10
                    else rf'{pfx}cent ::= "{{\"c\":{cid},\"p\":\"cent\",\"pt\":" {pfx}pt ",\"a\":" {pfx}tri "}}"'
                )
                c_rels.append(f"{pfx}cent")
        if len(c_pts) >= 2 and ("chiếu" in clow or "đường cao" in clow or "chân đường cao" in clow):
            proj_preds = []
            if "chiếu" in clow:
                proj_preds.append('"\\"proj\\""')
            if "đường cao" in clow or "chân đường cao" in clow or "vuông góc" in clow:
                proj_preds.append('"\\"alt\\""')
            if proj_preds:
                p_rule = " | ".join(proj_preds)
                if c_segs and c_polys:
                    lines.append(rf'{pfx}projtgt ::= {pfx}seg | {pfx}poly')
                    lines.append(
                        rf'{pfx}proj ::= "[{cid}," ({p_rule}) "," {pfx}pt "," {pfx}projtgt "," {pfx}pt "]"'
                        if is_t10
                        else rf'{pfx}proj ::= "{{\"c\":{cid},\"p\":" ({p_rule}) ",\"pt\":" {pfx}pt ",\"a\":" {pfx}pt ",\"b\":" {pfx}projtgt "}}"'
                    )
                    c_rels.append(f"{pfx}proj")
                elif c_segs:
                    lines.append(
                        rf'{pfx}proj ::= "[{cid}," ({p_rule}) "," {pfx}pt "," {pfx}seg "," {pfx}pt "]"'
                        if is_t10
                        else rf'{pfx}proj ::= "{{\"c\":{cid},\"p\":" ({p_rule}) ",\"pt\":" {pfx}pt ",\"a\":" {pfx}pt ",\"b\":" {pfx}seg "}}"'
                    )
                    c_rels.append(f"{pfx}proj")
                elif c_polys:
                    lines.append(
                        rf'{pfx}proj ::= "[{cid}," ({p_rule}) "," {pfx}pt "," {pfx}poly "," {pfx}pt "]"'
                        if is_t10
                        else rf'{pfx}proj ::= "{{\"c\":{cid},\"p\":" ({p_rule}) ",\"pt\":" {pfx}pt ",\"a\":" {pfx}pt ",\"b\":" {pfx}poly "}}"'
                    )
                    c_rels.append(f"{pfx}proj")
        if c_len_tgts and c_len_qtys and _cue("segment_length"):
            lines.append(
                rf'{pfx}len ::= "[{cid},\"len\"," {pfx}lentgt "," {pfx}lqty "]"'
                if is_t10
                else rf'{pfx}len ::= "{{\"c\":{cid},\"p\":\"len\",\"a\":" {pfx}lentgt ",\"q\":" {pfx}lqty "}}"'
            )
            c_rels.append(f"{pfx}len")
        if c_solids and c_len_qtys:
            solidq_preds: list[str] = []
            if _cue("height"):
                solidq_preds.append('"\\"height\\""')
            if _cue("solid_volume"):
                solidq_preds.append('"\\"vol\\""')
            if solidq_preds:
                lines.append(
                    rf'{pfx}solidq ::= "[{cid}," ({" | ".join(solidq_preds)}) "," {pfx}sol "," {pfx}lqty "]"'
                    if is_t10
                    else rf'{pfx}solidq ::= "{{\"c\":{cid},\"p\":" ({" | ".join(solidq_preds)}) ",\"a\":" {pfx}sol ",\"q\":" {pfx}lqty "}}"'
                )
                c_rels.append(f"{pfx}solidq")

        if c_rels:
            lines.append(f"relc{cid} ::= " + " | ".join(c_rels))
            raw_qty_occ = len(_TOKEN_QTY_RE.findall(cl.text))
            struct_cues = sum(
                1
                for k in (
                    "regular_polygon", "rectangle", "parallelogram", "rhombus", "trapezoid",
                    "right_angle", "perpendicular_line_plane", "perpendicular_lines",
                    "face_perpendicular_base", "midpoint", "centroid", "orthogonal_projection",
                )
                if _cue(k)
            )
            k_max = min(6, max(2, raw_qty_occ + struct_cues))
            require_reg_and_facep = (
                _b1_closure_enabled()
                and use_v9
                and f"{pfx}regp" in c_rels
                and f"{pfx}facep" in c_rels
                and ("mặt bên" in clow or "nằm trong mặt phẳng" in clow)
            )
            if require_reg_and_facep:
                lines.append(f"rseq{cid} ::= {pfx}regp \",\" {pfx}facep (\",\" relc{cid})?")
            else:
                seq_expr = f"relc{cid}"
                for _ in range(k_max - 1):
                    seq_expr = f'relc{cid} ("," {seq_expr})?'
                lines.append(f"rseq{cid} ::= {seq_expr}")
            rel_clause_rules.append((cid, f"rseq{cid}"))

    solid_cids = {c for se in all_solids for c in se.clause_ids}
    clause_by_id = {c.clause_id: c for c in active_clauses}
    req_rel_cids: set[int] = set()
    for cid_r, _rname in rel_clause_rules:
        cl_r = clause_by_id.get(cid_r)
        if cl_r is None:
            continue
        if _SIM_REQUEST_RE.match(cl_r.text) or _GOAL_VERB_RE.search(cl_r.text):
            continue
        if cid_r not in solid_cids:
            req_rel_cids.add(cid_r)
        elif re.search(r"đôi\s+một\s+vuông\s+góc|vuông\s+góc(?:\s+với\s+nhau)?\s+từng\s+đôi|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|vuông\s+(?:cân\s+)?(?:tại|ở)", cl_r.text, re.IGNORECASE):
            req_rel_cids.add(cid_r)

    if rel_clause_rules:
        rule_names = [rn for _, rn in rel_clause_rules]
        if len(rule_names) == 1:
            lines.append(f"rellistreq ::= {rule_names[0]}")
        else:
            lines.append(f"rtail{len(rule_names) - 1} ::= {rule_names[-1]}")
            for i in range(len(rule_names) - 2, -1, -1):
                cur_name = "rellistreq" if i == 0 else f"rtail{i}"
                nxt_name = f"rtail{i + 1}"
                lines.append(f'{cur_name} ::= {rule_names[i]} ("," {nxt_name})? | {nxt_name}')
        lines.append('rellist ::= "" | rellistreq')

        if use_v9 and req_rel_cids and clause_subset is None:
            n_rc = len(rel_clause_rules)
            if n_rc == 1:
                lines.append(f"rellistall ::= {rule_names[0]}")
            else:
                has_req_from = [any(rel_clause_rules[j][0] in req_rel_cids for j in range(i + 1, n_rc)) for i in range(n_rc)]
                last_c, last_r = rel_clause_rules[-1]
                lines.append(f"ratl{n_rc - 1} ::= {last_r}")
                for i in range(n_rc - 2, -1, -1):
                    c_i, r_i = rel_clause_rules[i]
                    cur_name = "rellistall" if i == 0 else f"ratl{i}"
                    nxt_name = f"ratl{i + 1}"
                    if c_i in req_rel_cids and has_req_from[i]:
                        lines.append(f'{cur_name} ::= {r_i} "," {nxt_name}')
                    elif c_i in req_rel_cids:
                        lines.append(f'{cur_name} ::= {r_i} ("," {nxt_name})?')
                    elif has_req_from[i]:
                        lines.append(f'{cur_name} ::= {r_i} "," {nxt_name} | {nxt_name}')
                    else:
                        lines.append(f'{cur_name} ::= {r_i} ("," {nxt_name})? | {nxt_name}')
        else:
            lines.append("rellistall ::= rellistreq")
    else:
        lines.append('rellist ::= ""')
        lines.append('rellistall ::= ""')

    # 3. Goal-clause scoped goal rules (goalc{cid})
    def _is_non_metric_clause(text: str) -> bool:
        return bool(_b1_closure_enabled() and _NON_METRIC_GOAL_CLAUSE_RE.search(text) and not _METRIC_ASK_IN_CLAUSE_RE.search(text))

    has_non_metric_goal_clause = any(_is_non_metric_clause(cl.text) for cl in active_clauses)
    marked_goal_clauses = [
        cl for cl in active_clauses
        if _GOAL_VERB_RE.search(cl.text) and not _is_non_metric_clause(cl.text)
    ]
    # /11: a simulation-only source has NO goal clause (a show request is not a metric question); the root below then
    # admits facts with `g:[]`, so the model is never forced to invent a metric goal or report the clause ambiguous.
    sim_only = clause_subset is None and not marked_goal_clauses and not has_non_metric_goal_clause and is_simulation_only_source(ctx)
    if clause_subset is None and not marked_goal_clauses and not sim_only and not has_non_metric_goal_clause:
        marked_goal_clauses = [cl for cl in active_clauses if _GOAL_MARKERS_RE.search(cl.text)] or list(active_clauses)

    all_solid_lbls = [e.label for e in all_solids]
    all_poly_lbls = [e.label for e in ctx.entities if e.kind == "poly"]
    all_seg_lbls = [e.label for e in ctx.entities if e.kind == "seg"]
    all_pt_lbls = [e.label for e in ctx.entities if e.kind == "point"]

    goal_clause_rules: list[str] = []
    for gcl in marked_goal_clauses:
        cid = gcl.clause_id
        glow = gcl.text.lower()
        g_polys = [e.label for e in ctx.entities if e.kind == "poly" and cid in e.clause_ids]
        if "đáy" in glow or "chiều cao" in glow or "đường cao" in glow:
            for bp in base_polys_from_solids:
                if bp not in g_polys:
                    g_polys.append(bp)
        g_segs = [e.label for e in ctx.entities if e.kind == "seg" and cid in e.clause_ids]
        g_pts = [e.label for e in ctx.entities if e.kind == "point" and cid in e.clause_ids]
        if ("chiều cao" in glow or "đường cao" in glow) and not g_pts:
            g_pts = list(all_pt_lbls)
        if not (g_polys or g_segs or g_pts):
            g_polys, g_segs, g_pts = all_poly_lbls, all_seg_lbls, all_pt_lbls

        gpfx = f"gc{cid}"
        if all_solid_lbls:
            lines.append(f"{gpfx}sol ::= {_gbnf_union(all_solid_lbls)}")
        if g_polys:
            lines.append(f"{gpfx}poly ::= {_gbnf_union(g_polys)}")
        if g_segs:
            lines.append(f"{gpfx}seg ::= {_gbnf_union(g_segs)}")
        if g_pts:
            lines.append(f"{gpfx}pt ::= {_gbnf_union(g_pts)}")

        g_alts: list[str] = []
        has_dist_cue_g = any(w in glow for w in ("khoảng cách", "cách ", "k/c", "chiều cao", "đường cao"))
        dist_between_only = _b1_closure_enabled() and has_dist_cue_g and ("giữa" in glow or "chéo nhau" in glow) and not any(w in glow for w in ("từ ", "đến", "tới"))
        p3_goal_filter = bool(use_v9 and resolve_p3_expansion_enabled())
        has_vol_cue_g = ("thể tích" in glow) or bool(re.search(r"\bv\s*[_(\[]", glow))
        has_area_cue_g = any(w in glow for w in ("diện tích", "thiết diện", "xung quanh", "toàn phần"))
        has_ang_cue_g = any(w in glow for w in ("góc", "sin", "cos", "côsin", "tan", "tang", "cot", "nhị diện", "tạo với", "hợp với"))
        has_ratio_cue_g = any(w in glow for w in ("tỉ số", "tỷ số", "tỉ lệ", "tỷ lệ"))
        has_len_cue_g = (
            any(w in glow for w in ("độ dài", "đoạn", "cạnh", "đường chéo", "chiều cao", "đường cao", "chu vi", "bằng bao nhiêu", "là bao nhiêu", "bằng mấy"))
            and not has_dist_cue_g
            and not has_vol_cue_g
            and not has_area_cue_g
            and not has_ang_cue_g
            and "bán kính" not in glow
            and "giao tuyến" not in glow
            and not has_ratio_cue_g
        )
        specific_goal_cue_g = any((has_vol_cue_g, has_dist_cue_g, has_area_cue_g, has_ang_cue_g, has_ratio_cue_g, has_len_cue_g))

        def _append_goal_alts(*, enforce_cues: bool) -> None:
            if all_solid_lbls and (not enforce_cues or has_vol_cue_g):
                lines.append(
                    rf'{gpfx}vol ::= "[{cid},\"vol\"," {gpfx}sol "]"'
                    if is_t10
                    else rf'{gpfx}vol ::= "{{\"c\":{cid},\"t\":\"vol\",\"tgt\":" {gpfx}sol "}}"'
                )
                g_alts.append(f"{gpfx}vol")
            if g_pts and g_polys and (not use_v9 or has_dist_cue_g) and not dist_between_only:
                lines.append(
                    rf'{gpfx}dpp ::= "[{cid},\"dist_pt_plane\"," {gpfx}pt "," {gpfx}poly "]"'
                    if is_t10
                    else rf'{gpfx}dpp ::= "{{\"c\":{cid},\"t\":\"dist_pt_plane\",\"a\":" {gpfx}pt ",\"b\":" {gpfx}poly "}}"'
                )
                g_alts.append(f"{gpfx}dpp")
            if g_pts and g_segs and (not use_v9 or has_dist_cue_g) and not dist_between_only:
                lines.append(
                    rf'{gpfx}dpl ::= "[{cid},\"dist_pt_line\"," {gpfx}pt "," {gpfx}seg "]"'
                    if is_t10
                    else rf'{gpfx}dpl ::= "{{\"c\":{cid},\"t\":\"dist_pt_line\",\"a\":" {gpfx}pt ",\"b\":" {gpfx}seg "}}"'
                )
                g_alts.append(f"{gpfx}dpl")
            if p3_goal_filter and g_segs and g_polys and has_dist_cue_g and not dist_between_only:
                lines.append(
                    rf'{gpfx}dlp ::= "[{cid},\"dist_line_plane\"," {gpfx}seg "," {gpfx}poly "]"'
                    if is_t10
                    else rf'{gpfx}dlp ::= "{{\"c\":{cid},\"t\":\"dist_line_plane\",\"a\":" {gpfx}seg ",\"b\":" {gpfx}poly "}}"'
                )
                g_alts.append(f"{gpfx}dlp")
            if p3_goal_filter and len(g_polys) >= 2 and has_dist_cue_g:
                lines.append(
                    rf'{gpfx}dplpl ::= "[{cid},\"dist_planes\"," {gpfx}poly "," {gpfx}poly "]"'
                    if is_t10
                    else rf'{gpfx}dplpl ::= "{{\"c\":{cid},\"t\":\"dist_planes\",\"a\":" {gpfx}poly ",\"b\":" {gpfx}poly "}}"'
                )
                g_alts.append(f"{gpfx}dplpl")
            if g_segs:
                if len(g_segs) >= 2 and (not enforce_cues or has_dist_cue_g or has_ang_cue_g or has_ratio_cue_g):
                    if enforce_cues:
                        seg_ops: list[str] = []
                        if has_dist_cue_g:
                            seg_ops.append('"\\"dist_line_line\\""')
                        if has_ang_cue_g:
                            seg_ops.append('"\\"ang_ll\\""')
                        if has_ratio_cue_g:
                            seg_ops.append('"\\"lratio\\""')
                        seg_op_union = "(" + " | ".join(seg_ops) + ")"
                    else:
                        seg_op_union = '("\\"dist_line_line\\"" | "\\"ang_ll\\"" | "\\"lratio\\"")'
                    lines.append(
                        rf'{gpfx}pll ::= "[{cid}," {seg_op_union} "," {gpfx}seg "," {gpfx}seg "]"'
                        if is_t10
                        else rf'{gpfx}pll ::= "{{\"c\":{cid},\"t\":" {seg_op_union} ",\"a\":" {gpfx}seg ",\"b\":" {gpfx}seg "}}"'
                    )
                    g_alts.append(f"{gpfx}pll")
                if not enforce_cues or has_len_cue_g:
                    lines.append(
                        rf'{gpfx}len ::= "[{cid},\"len\"," {gpfx}seg "]"'
                        if is_t10
                        else rf'{gpfx}len ::= "{{\"c\":{cid},\"t\":\"len\",\"a\":" {gpfx}seg "}}"'
                    )
                    g_alts.append(f"{gpfx}len")
                if g_polys and (not enforce_cues or has_ang_cue_g):
                    lines.append(
                        rf'{gpfx}alp ::= "[{cid},\"ang_lp\"," {gpfx}seg "," {gpfx}poly "]"'
                        if is_t10
                        else rf'{gpfx}alp ::= "{{\"c\":{cid},\"t\":\"ang_lp\",\"a\":" {gpfx}seg ",\"b\":" {gpfx}poly "}}"'
                    )
                    g_alts.append(f"{gpfx}alp")
            if g_polys:
                if not enforce_cues or has_area_cue_g:
                    lines.append(
                        rf'{gpfx}area ::= "[{cid},\"area\"," {gpfx}poly "]"'
                        if is_t10
                        else rf'{gpfx}area ::= "{{\"c\":{cid},\"t\":\"area\",\"a\":" {gpfx}poly "}}"'
                    )
                    g_alts.append(f"{gpfx}area")
                if len(g_polys) >= 2 and (not enforce_cues or has_ang_cue_g or has_ratio_cue_g):
                    if enforce_cues:
                        ply_ops: list[str] = []
                        if has_ang_cue_g:
                            ply_ops.append('"\\"ang_pp\\""')
                        if has_ratio_cue_g:
                            ply_ops.append('"\\"aratio\\""')
                        ply_op_union = "(" + " | ".join(ply_ops) + ")"
                    else:
                        ply_op_union = '("\\"ang_pp\\"" | "\\"aratio\\"")'
                    lines.append(
                        rf'{gpfx}ppp ::= "[{cid}," {ply_op_union} "," {gpfx}poly "," {gpfx}poly "]"'
                        if is_t10
                        else rf'{gpfx}ppp ::= "{{\"c\":{cid},\"t\":" {ply_op_union} ",\"a\":" {gpfx}poly ",\"b\":" {gpfx}poly "}}"'
                    )
                    g_alts.append(f"{gpfx}ppp")

        _append_goal_alts(enforce_cues=bool(p3_goal_filter and specific_goal_cue_g))
        if p3_goal_filter and not g_alts:
            _append_goal_alts(enforce_cues=False)

        if g_alts:
            lines.append(f"goalc{cid} ::= " + " | ".join(g_alts))
            goal_clause_rules.append(f"goalc{cid}")

    use_carrier_gbnf = bool(use_v9 and sim_only and allow_sim_carrier and len(all_solids) == 1)
    if goal_clause_rules:
        lines.append("goalitem ::= " + " | ".join(goal_clause_rules))
        if use_v9:
            lines.append('goallistreq ::= goalitem ("," goalitem ("," goalitem ("," goalitem)?)?)?')
        else:
            lines.append('goallistreq ::= goalitem ("," goalitem)?')
        lines.append('goallist ::= "" | goallistreq')
    elif use_carrier_gbnf:
        carrier_cid = len(ctx.clauses)
        lines.append(
            rf'gcarrier ::= "[{carrier_cid},\"vol\"," {_gbnf_str_literal(all_solids[0].label)} "]"'
            if is_t10
            else rf'gcarrier ::= "{{\"c\":{carrier_cid},\"t\":\"vol\",\"tgt\":" {_gbnf_str_literal(all_solids[0].label)} "}}"'
        )
        lines.append('goallist ::= "" | gcarrier')
    else:
        lines.append('goallist ::= ""')

    lines.extend([
        (r'unresitem ::= "[" cid "," ukind "]"' if is_t10 else r'unresitem ::= "{\"c\":" cid ",\"k\":" ukind "}"'),
        r'ukind ::= "\"ambig\"" | "\"missing\"" | "\"unsup\"" | "\"contra\""',
        'unresreq ::= unresitem ("," unresitem)?',
        'unreslist ::= "" | unresreq',
    ])

    if clause_subset is None:
        if solid_rule_names and sim_only:
            r_expr = ("rellistall" if req_rel_cids else "rellistreq") if (use_v9 and rel_clause_rules) else ("rellistreq" if rel_clause_rules else "rellist")
            # SIM_ONLY_UNRESOLVED_WITHOUT_FACTS: an unresolved item is admitted only with an EMPTY relation list (the model
            # cannot extract facts and then flag the clause by habit; unread facts are still refused by the Source Gate).
            r_unres = '""' if SIM_ONLY_UNRESOLVED_WITHOUT_FACTS else "rellist"
            if use_carrier_gbnf:
                root_ok = rf'"{{\"s\":" solidreq ",\"r\":[" {r_expr} "],\"g\":[" goallist "],\"u\":[]}}"'
            else:
                root_ok = rf'"{{\"s\":" solidreq ",\"r\":[" {r_expr} "],\"g\":[],\"u\":[]}}"'
            root_unres = rf'"{{\"s\":" solidval ",\"r\":[" {r_unres} "],\"g\":[],\"u\":[" unresreq "]}}"'
            lines.insert(0, f"root ::= {root_ok} | {root_unres}")
        elif solid_rule_names and goal_clause_rules:
            r_expr = ("rellistall" if req_rel_cids else "rellistreq") if (use_v9 and rel_clause_rules) else ("rellistreq" if rel_clause_rules else "rellist")
            # Consistent with SIM_ONLY_UNRESOLVED_WITHOUT_FACTS (/11): in v9, an unresolved item is admitted only with
            # empty `r` and `g` so the model cannot emit partial facts + goal and fall into `u` by greedy habit;
            # any missing/unread/contradictory/negated premise is still enforced fail-closed by Source Gate & Exact Kernel.
            if use_v9 and SIM_ONLY_UNRESOLVED_WITHOUT_FACTS:
                lines.insert(
                    0,
                    rf'root ::= "{{\"s\":" solidreq ",\"r\":[" {r_expr} "],\"g\":[" goallistreq "],\"u\":[]}}" | "{{\"s\":" solidval ",\"r\":[],\"g\":[],\"u\":[" unresreq "]}}"',
                )
            else:
                lines.insert(
                    0,
                    rf'root ::= "{{\"s\":" solidreq ",\"r\":[" {r_expr} "],\"g\":[" goallistreq "],\"u\":[]}}" | "{{\"s\":" solidval ",\"r\":[" rellist "],\"g\":[" goallist "],\"u\":[" unresreq "]}}"',
                )
        else:
            lines.insert(0, r'root ::= "{\"s\":" solidval ",\"r\":[" rellist "],\"g\":[" goallist "],\"u\":[" unresreq "]}"')
    else:
        lines.insert(0, r'root ::= "{\"s\":" solidval ",\"r\":[" rellist "],\"g\":[" goallist "],\"u\":[" unreslist "]}"')

    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class CandidateEntity:
    entity_id: int
    kind: str  # "solid" | "poly" | "seg" | "point"
    label: str
    vertices: tuple[str, ...]
    clause_ids: tuple[int, ...]
    solid_subtype: str = ""  # "pyr" | "pri" | "cube" | "box" | ""
    is_regular_solid: bool = False


@dataclass(frozen=True)
class CandidateQuantity:
    qty_id: int
    raw_token: str
    canon_expr: str
    implied_unit: str  # "" | "deg" | "rad" | "sin" | "cos" | "tan" | "cot"
    clause_ids: tuple[int, ...]


@dataclass(frozen=True)
class CompactClauseContext:
    working_text: str
    clauses: list[IndexedClause]
    entities: list[CandidateEntity]
    quantities: list[CandidateQuantity]
    local_parser_status: str
    local_parser_reason: str | None
    local_parser_payload: dict[str, Any] | None

    def format_entity_table(self) -> str:
        return " ".join(
            f"{e.entity_id}:{e.label}({e.kind[0]})" for e in self.entities
        ) or "none"

    def format_quantity_table(self) -> str:
        return " ".join(
            f"{q.qty_id}:{q.raw_token}" for q in self.quantities
        ) or "none"


def _compact_schema_sha256(wire_format: str = "v9_dict") -> str:
    if wire_format == "compact_clause_refs_v2":
        from app.ai.local_clause_refs_wire import build_grammar as build_r2_grammar

        return hashlib.sha256(build_r2_grammar().encode("utf-8")).hexdigest()
    raw = COMPACT_TUPLE_V10_GBNF if wire_format == "compact_tuple_v10" else COMPACT_CLAUSE_GBNF
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _detect_solid_subtype(text_low: str) -> tuple[str, bool]:
    if "lập phương" in text_low:
        return "cube", True
    if "hộp chữ nhật" in text_low:
        return "box", True
    if "lăng trụ" in text_low or "hình hộp" in text_low:
        return "pri", ("đứng" in text_low or "đều" in text_low)
    return "pyr", bool(re.search(r"chóp\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều|tứ\s+diện\s+đều", text_low))


def _dedup_ordered_pts(seq: list[str]) -> tuple[str, ...]:
    out: list[str] = []
    for p in seq:
        if p and p not in out:
            out.append(p)
    return tuple(out)


def build_compact_clause_context(
    working_text: str,
    *,
    split_dense_clauses: bool = False,
    precomputed_local_res: Any = None,
    precomputed_clauses: list[IndexedClause] | None = None,
) -> CompactClauseContext:
    """Deterministically index clauses, geometric entities (E), and quantities (Q)."""
    clauses = (
        precomputed_clauses
        if precomputed_clauses is not None
        else index_source_clauses(working_text, extended_split=split_dense_clauses)
    )
    local_res = precomputed_local_res if precomputed_local_res is not None else parse_geometry_problem_locally(working_text)

    entities: list[CandidateEntity] = []
    ent_key_to_idx: dict[tuple[str, str], int] = {}

    def _add_entity(
        kind: str,
        label: str,
        verts: tuple[str, ...],
        cid: int,
        *,
        solid_subtype: str = "",
        is_reg: bool = False,
    ) -> int:
        key = (kind, label)
        if key in ent_key_to_idx:
            idx = ent_key_to_idx[key]
            existing = entities[idx]
            if cid not in existing.clause_ids:
                entities[idx] = CandidateEntity(
                    entity_id=existing.entity_id,
                    kind=existing.kind,
                    label=existing.label,
                    vertices=existing.vertices,
                    clause_ids=(*existing.clause_ids, cid),
                    solid_subtype=existing.solid_subtype or solid_subtype,
                    is_regular_solid=existing.is_regular_solid or is_reg,
                )
            return idx
        idx = len(entities)
        ent_key_to_idx[key] = idx
        entities.append(
            CandidateEntity(
                entity_id=idx,
                kind=kind,
                label=label,
                vertices=verts,
                clause_ids=(cid,),
                solid_subtype=solid_subtype,
                is_regular_solid=is_reg,
            )
        )
        return idx

    # 1. Extract Entities per clause in textual order
    for cl in clauses:
        ctext = cl.text
        clow = ctext.lower()
        cid = cl.clause_id
        # 1a. Dotted solids S.ABC / ABC.A'B'C'
        for sm in _SOLID_RE.finditer(ctext):
            s_lbl = sm.group(0)
            subtype, is_reg = _detect_solid_subtype(clow)
            left, right = s_lbl.split(".", 1)
            lpts = re.findall(r"[A-Z][0-9]*'*", left)
            rpts = re.findall(r"[A-Z][0-9]*'*", right)
            if len(lpts) >= 3 and len(lpts) == len(rpts):
                if subtype == "pyr":
                    subtype = "pri"
                all_v = tuple([*lpts, *rpts])
                _add_entity("solid", s_lbl, all_v, cid, solid_subtype=subtype, is_reg=is_reg)
                _add_entity("poly", left, tuple(lpts), cid)
                _add_entity("poly", right, tuple(rpts), cid)
                # Regular/explicit cube, box, or right prism with universal edge/height/lateral-edge cues needs AA' anchor if not explicitly named in text
                if (
                    subtype in ("cube", "box", "pri")
                    and len(lpts) >= 1
                    and len(rpts) >= 1
                    and (
                        (subtype == "cube" and (not _b1_closure_enabled() or not re.search(r"\b[A-Z][0-9]*'?[A-Z][0-9']*'?\s*=", ctext)))
                        or subtype == "box"
                        or (is_reg and "cạnh bên" in clow)
                        or any(w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh", "chiều cao", "đường cao"))
                    )
                ):
                    _add_entity("seg", f"{lpts[0]}{rpts[0]}", (lpts[0], rpts[0]), cid)
            elif len(lpts) == 1 and len(rpts) >= 3:
                all_v = tuple([*lpts, *rpts])
                _add_entity("solid", s_lbl, all_v, cid, solid_subtype="pyr", is_reg=is_reg)
                _add_entity("poly", right, tuple(rpts), cid)
                if (is_reg and _AMBIGUOUS_LATERAL_SINGLE_RE.search(clow)) or any(
                    w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh", "tứ diện đều")
                ):
                    _add_entity("seg", f"{lpts[0]}{rpts[0]}", (lpts[0], rpts[0]), cid)

        # 1b. Tetrahedron created from 3 segments or without dot ("Ba đoạn thẳng AB, AC, AD ... tạo thành tứ diện ABCD" / "tứ diện ABCD")
        ba_tet_covered = False
        for btm in re.finditer(
            r"(?:Ba|3)\s+(?:đoạn\s+thẳng|cạnh|tia)\s+([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*,\s*([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*(?:,\s*|\s+và\s+)([A-Z][0-9]*'?[A-Z][0-9']*'?)\s+(?:đôi\s+một\s+vuông\s+góc(?:\s+với\s+nhau)?|vuông\s+góc\s+(?:với\s+nhau\s+)?từng\s+đôi(?:\s+một)?)\s+tạo\s+thành\s+(?:(?:hình|khối)\s+)?tứ\s+diện\s+((?:[A-Z][0-9]*'*){4})\b",
            ctext,
            re.IGNORECASE | re.UNICODE,
        ):
            e_sets = [set(re.findall(r"[A-Z][0-9]*'*", btm.group(i))) for i in (1, 2, 3)]
            pts = re.findall(r"[A-Z][0-9]*'*", btm.group(4))
            common = set.intersection(*e_sets) if all(len(s) == 2 for s in e_sets) else set()
            if len(common) == 1 and len(pts) == 4 and len(set(pts)) == 4 and set().union(*e_sets) == set(pts):
                apex = next(iter(common))
                base = [p for p in pts if p != apex]
                s_lbl = f"{apex}.{''.join(base)}"
                _add_entity("solid", s_lbl, (apex, *base), cid, solid_subtype="pyr", is_reg=False)
                _add_entity("poly", "".join(base), tuple(base), cid)
                ba_tet_covered = True
        if not ba_tet_covered:
            for tm in re.finditer(r"tứ\s+diện(?:\s+đều)?\s+((?:[A-Z][0-9]*'*){4})\b", ctext, re.IGNORECASE | re.UNICODE):
                pts = re.findall(r"[A-Z][0-9]*'*", tm.group(1))
                if len(pts) == 4 and len(set(pts)) == 4:
                    is_reg = "đều" in tm.group(0).lower()
                    s_lbl = f"{pts[0]}.{''.join(pts[1:])}"
                    _add_entity("solid", s_lbl, tuple(pts), cid, solid_subtype="pyr", is_reg=is_reg)
                    _add_entity("poly", "".join(pts[1:]), tuple(pts[1:]), cid)
                    if is_reg or any(w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh")):
                        _add_entity("seg", f"{pts[0]}{pts[1]}", (pts[0], pts[1]), cid)

        # 1c. Parenthesized planes (SBC), (ABCD) & named triangles / faces / angles
        for pm in re.finditer(r"\(\s*((?:[A-Z][0-9]*'*){3,6})\s*\)", ctext):
            plbl = pm.group(1)
            pts = _dedup_ordered_pts(re.findall(r"[A-Z][0-9]*'*", plbl))
            if len(pts) >= 3:
                _add_entity("poly", "".join(pts), pts, cid)

        for nm in re.finditer(
            r"\b(?:đáy|mặt\s+bên|mặt\s+phẳng|tam\s+giác|tứ\s+giác|hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|hình\s+thang|góc)\s+([A-Z][0-9]*'*(?:[A-Z][0-9]*'*){2,5})(?![A-Za-zÀ-Ỹà-ỹ0-9'])",
            ctext,
            re.IGNORECASE | re.UNICODE,
        ):
            plbl = nm.group(1)
            pts = _dedup_ordered_pts(re.findall(r"[A-Z][0-9]*'*", plbl))
            if len(pts) >= 3:
                _add_entity("poly", "".join(pts), pts, cid)
        if resolve_p2_closure_enabled():
            for am in re.finditer(r"∠\s*((?:[A-Z][0-9]*'*){3})(?![A-Z0-9'])", ctext):
                plbl = am.group(1)
                pts = _dedup_ordered_pts(re.findall(r"[A-Z][0-9]*'*", plbl))
                if len(pts) == 3:
                    _add_entity("poly", "".join(pts), pts, cid)

        # 1d. Standalone 2-vertex segments/lines (SA, BC, AA', CD, AH, ...) + point-to-point distance pairs ("hai điểm S và C")
        for lm in re.finditer(r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'])([A-Z][0-9]*'?)([A-Z][0-9]*'?)(?![A-Z0-9'a-zà-ỹ])", ctext):
            p1, p2 = lm.group(1), lm.group(2)
            if p1 != p2:
                _add_entity("seg", f"{p1}{p2}", (p1, p2), cid)
        for p2m in re.finditer(
            r"\b(?:hai\s+điểm\s+([A-Z][0-9']*'?)\s+và\s+([A-Z][0-9']*'?)|từ\s+điểm\s+([A-Z][0-9']*'?)\s+(?:đến|tới)\s+điểm\s+([A-Z][0-9']*'?))(?![\w'])",
            ctext,
            re.IGNORECASE | re.UNICODE,
        ):
            p1 = p2m.group(1) or p2m.group(3)
            p2 = p2m.group(2) or p2m.group(4)
            if p1 and p2 and p1 != p2:
                _add_entity("seg", f"{p1}{p2}", (p1, p2), cid)

        # 1e. Single vertices in clause
        for vp in sorted(extract_geometry_points(ctext), key=lambda x: (ctext.find(x), x)):
            if re.fullmatch(r"[A-Z][0-9]*'*", vp):
                _add_entity("point", vp, (vp,), cid)

    # 2. Extract Quantities per clause in textual order
    quantities: list[CandidateQuantity] = []
    qty_key_to_idx: dict[tuple[str, str], int] = {}

    def _add_qty(raw_tok: str, canon_expr: str, implied_unit: str, cid: int) -> int:
        key = (raw_tok, implied_unit)
        if key in qty_key_to_idx:
            idx = qty_key_to_idx[key]
            ex = quantities[idx]
            if cid not in ex.clause_ids:
                quantities[idx] = CandidateQuantity(
                    qty_id=ex.qty_id,
                    raw_token=ex.raw_token,
                    canon_expr=ex.canon_expr,
                    implied_unit=ex.implied_unit,
                    clause_ids=(*ex.clause_ids, cid),
                )
            return idx
        idx = len(quantities)
        qty_key_to_idx[key] = idx
        quantities.append(
            CandidateQuantity(
                qty_id=idx,
                raw_token=raw_tok,
                canon_expr=canon_expr,
                implied_unit=implied_unit,
                clause_ids=(cid,),
            )
        )
        return idx

    for cl in clauses:
        ctext = cl.text
        clow = ctext.lower()
        cid = cl.clause_id
        for qm in _TOKEN_QTY_RE.finditer(ctext):
            raw_tok = qm.group(1).strip().rstrip(".,;:")
            if not raw_tok:
                continue
            eval_ok = _try_eval_qty(raw_tok)
            if eval_ok is None and not re.fullmatch(r"\d+(?:[.,]\d+)?°?", raw_tok):
                continue
            # Detect degree or trig context in window preceding match
            win = clow[max(0, qm.start() - 35): qm.start()]
            if raw_tok.endswith("°") or re.match(r"^\s*độ\b", clow[qm.end(): qm.end() + 6]):
                u = "deg"
                canon = raw_tok.rstrip("°").strip()
            elif re.search(r"\b(sin|cos|tan|cot)\b", win):
                m_trig = re.findall(r"\b(sin|cos|tan|cot)\b", win)
                u = m_trig[-1]
                canon = _canon_val(raw_tok)
            else:
                u = ""
                canon = _canon_val(raw_tok)
            _add_qty(raw_tok, canon, u, cid)

        for wphrase, mapped in _WORD_RATIO_MAP.items():
            if wphrase in clow:
                _add_qty(wphrase, mapped, "", cid)

    return CompactClauseContext(
        working_text=working_text,
        clauses=clauses,
        entities=entities,
        quantities=quantities,
        local_parser_status=local_res.status,
        local_parser_reason=local_res.reason_code,
        local_parser_payload=local_res.payload,
    )


_VALUE_ROLE_KINDS = frozenset({"regular_polygon", "rhombus", "segment_length", "height"})
_KEEP_CLAUSE_KINDS = frozenset({
    "midpoint", "centroid", "orthogonal_projection", "orthogonal_projection_line",
    "divide_segment", "intersect_line_line", "intersect_line_plane",
    "right_angle", "altitude", "face_perpendicular_base",
})


def _select_source_gate_quote(
    clause_text: str,
    required_tokens: list[str],
    working_text: str,
    kind: str,
    role_val: str | None = None,
    *,
    required_contiguous: list[str] | None = None,
    required_cues: tuple[str, ...] | None = None,
    closure_mode: str = DEFAULT_CLOSURE_MODE,
) -> str:
    """Pick a verbatim substring that respects both clause grounding and Registry `_lien_ket_cau`."""
    use_v7 = closure_mode != "v6"
    use_v9 = closure_mode == V9_CLOSURE_MODE
    req = [t for t in required_tokens if t]
    if not use_v7 and kind in _KEEP_CLAUSE_KINDS and clause_text in working_text:
        return clause_text

    # In v7, for construction/shape clauses keep tightest valid comma/sentence sub-clause containing cues + contiguous labels
    qty_in_clause = len(_TOKEN_QTY_RE.findall(clause_text)) if resolve_p2_closure_enabled() else 0
    if use_v7 and kind in _KEEP_CLAUSE_KINDS and clause_text in working_text and not (resolve_p2_closure_enabled() and role_val and qty_in_clause > 1):
        if not required_contiguous and not required_cues:
            return clause_text
        return select_clean_quote(
            clause_text,
            req,
            working_text,
            required_contiguous=required_contiguous,
            required_cues=required_cues,
            closure_mode=closure_mode,
        )

    # On multi-value clauses (e.g. regular pyramid base side AND lateral edge), isolate sub-clause with fewest extra numbers
    if kind in _VALUE_ROLE_KINDS and role_val:
        pieces: list[str] = []
        split_pat = (
            r"\s*[,;]\s*|\s+và\s+|\s+với\s+|\s+đồng\s+thời\s+|\s+còn\s+|\s+trong\s+đó\s+"
            if resolve_p2_closure_enabled()
            else r"\s*,\s*|\s+và\s+|\s+với\s+|\s+đồng\s+thời\s+"
        )
        for piece in re.split(split_pat, clause_text, flags=re.IGNORECASE):
            seg = piece.strip(" ,;:")
            if seg and seg in working_text:
                pieces.append(seg)
        pieces.append(clause_text)
        contig_req = (
            [lbl for lbl in (required_contiguous or ()) if lbl and _cand_has_contiguous(clause_text, lbl)]
            if use_v7
            else []
        )
        valid_cands: list[tuple[int, int, str]] = []
        for cand in pieces:
            cpts = extract_geometry_points(cand)
            tok_ok = all(
                (t in cpts or t in cand)
                if re.fullmatch(r"[A-Z][0-9]*'*", t)
                else (_cand_has_token(cand, t) if resolve_p2_closure_enabled() else (t.lower() in cand.lower()))
                for t in req
            )
            if not tok_ok:
                continue
            if contig_req and not all(_cand_has_contiguous(cand, lbl) for lbl in contig_req):
                continue
            if resolve_p2_closure_enabled() and required_cues:
                cand_low = cand.lower()
                if any(c.lower() in clause_text.lower() for c in required_cues) and not any(c.lower() in cand_low for c in required_cues):
                    continue
            qty_hits = len(_TOKEN_QTY_RE.findall(cand))
            # Prefer sub-clause containing role_val uniquely (fewest numbers) and tightest length
            valid_cands.append((abs(qty_hits - 1), len(cand), cand))
        if valid_cands:
            valid_cands.sort()
            return valid_cands[0][2]

    return select_clean_quote(
        clause_text,
        req,
        working_text,
        required_contiguous=required_contiguous if use_v7 else None,
        required_cues=required_cues if use_v7 else None,
        closure_mode=closure_mode,
    )


def _expand_compact_relation(
    rel: dict[str, Any],
    ctx: CompactClauseContext,
    solid_info: dict[str, Any] | None,
    *,
    closure_mode: str = DEFAULT_CLOSURE_MODE,
    prior_premises: list[dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], str | None]:
    """Validate entity/quantity indices + source cues and lower into typed-fact-next/2 premises."""
    use_v7 = closure_mode != "v6"
    use_v9 = closure_mode == V9_CLOSURE_MODE
    cid = rel.get("c")
    pcode = str(rel.get("p") or "").strip()
    if pcode not in _COMPACT_TO_V5_KIND:
        return [], f"UNSUPPORTED_OP_KIND:{pcode}"
    if not isinstance(cid, int) or cid < 0 or cid >= len(ctx.clauses):
        return [], f"UNGROUNDED_CLAUSE_ID:{cid}"

    clause = ctx.clauses[cid]
    ctext = clause.text
    clow = ctext.lower()
    v5_kind = _COMPACT_TO_V5_KIND[pcode]

    # Pre-check clause-level safety invariants BEFORE expanding
    if _PURE_QUESTION_RE.match(ctext) and not _PREMISE_MARKERS_IN_CLAUSE_RE.search(clow):
        return [], f"GOAL_CLAUSE_USED_AS_PREMISE:clause_{cid}"
    if v5_kind not in _PREDICATE_NEGATION_EXEMPT and _NEGATED_PREDICATE_RE.search(clow):
        return [], f"NEGATED_PREDICATE_CLAUSE:{v5_kind}"
    if _AMBIGUOUS_LATERAL_SINGLE_RE.search(clow) and not _UNIVERSAL_LATERAL_RE.search(clow):
        if not re.findall(r"\b[A-Z][0-9]*'*[A-Z][0-9]*'*\b", ctext):
            return [], "AMBIGUOUS_REFERENCE:lateral_edge_not_unique"
    if _AMBIGUOUS_FACE_SINGLE_RE.search(clow) and "(" not in ctext:
        if not re.findall(r"\b[A-Z][0-9]*'*[A-Z][0-9]*'*[A-Z][0-9]*'*\b", ctext):
            return [], "AMBIGUOUS_REFERENCE:lateral_face_not_unique"

    def _resolve_entity(val: Any, preferred_kinds: tuple[str, ...]) -> tuple[CandidateEntity | None, str | None]:
        if val is None or val == -1 or val == "":
            return None, None
        if isinstance(val, int):
            if val < 0 or val >= len(ctx.entities):
                return None, f"OUT_OF_RANGE_ENTITY_ID:{val}"
            return ctx.entities[val], None
        sval = str(val).strip()
        for pk in preferred_kinds:
            for e in ctx.entities:
                if e.kind == pk and e.label == sval:
                    return e, None
        for e in ctx.entities:
            if e.label == sval:
                return e, None
        return None, f"OUT_OF_RANGE_ENTITY_LABEL:{sval}"

    _KIND_BY_SLOT: dict[tuple[str, str], tuple[str, ...]] = {
        ("reg_poly", "a"): ("poly",), ("rhom", "a"): ("poly",),
        ("rect", "a"): ("poly",), ("para", "a"): ("poly",),
        ("trap", "a"): ("poly",), ("trap", "b"): ("seg",),
        ("iso_trap", "a"): ("poly",), ("iso_trap", "b"): ("seg",),
        ("right_tri", "a"): ("poly",), ("right_tri", "pt"): ("point",),
        ("right_iso_tri", "a"): ("poly",), ("right_iso_tri", "pt"): ("point",),
        ("iso_tri", "a"): ("poly",), ("iso_tri", "pt"): ("point",),
        ("perp_lp", "a"): ("seg",), ("perp_lp", "b"): ("poly",),
        ("perp_ll", "a"): ("seg",), ("perp_ll", "b"): ("seg",),
        ("face_perp", "a"): ("poly",), ("face_perp", "b"): ("poly",),
        ("mid", "pt"): ("point",), ("mid", "a"): ("seg",),
        ("cent", "pt"): ("point",), ("cent", "a"): ("poly",),
        ("proj", "pt"): ("point",), ("proj", "a"): ("point",), ("proj", "b"): ("seg", "poly"),
        ("alt", "pt"): ("point",), ("alt", "a"): ("point",), ("alt", "b"): ("seg", "poly"),
        ("inter_ll", "pt"): ("point",), ("inter_ll", "a"): ("seg",), ("inter_ll", "b"): ("seg",),
        ("inter_lp", "pt"): ("point",), ("inter_lp", "a"): ("seg",), ("inter_lp", "b"): ("poly",),
        ("div", "pt"): ("point",), ("div", "a"): ("seg",),
        ("len", "a"): ("seg", "solid"),
        ("eq_len", "a"): ("seg",), ("eq_len", "b"): ("seg",),
        ("height", "a"): ("solid", "seg"),
        ("ang_lp", "a"): ("seg",), ("ang_lp", "b"): ("poly",),
        ("ang_pp", "a"): ("poly",), ("ang_pp", "b"): ("poly",),
        ("dihed", "a"): ("seg", "point"), ("dihed", "b"): ("seg",),
        ("ang_ll", "a"): ("seg",), ("ang_ll", "b"): ("seg",),
        ("ang_vtx", "a"): ("poly",), ("ang_vtx", "pt"): ("point",),
        ("area", "a"): ("poly",), ("vol", "a"): ("solid",),
        ("ratio", "a"): ("seg",), ("ratio", "b"): ("seg",),
    }

    ea, err = _resolve_entity(rel.get("a"), _KIND_BY_SLOT.get((pcode, "a"), ("seg", "poly", "point", "solid")))
    if err:
        return [], err
    eb, err = _resolve_entity(rel.get("b"), _KIND_BY_SLOT.get((pcode, "b"), ("poly", "seg", "point")))
    if err:
        return [], err
    ept, err = _resolve_entity(rel.get("pt"), _KIND_BY_SLOT.get((pcode, "pt"), ("point",)))
    if err:
        return [], err

    qty_entry: CandidateQuantity | None = None
    q_ref = rel.get("q")
    if q_ref is not None and q_ref != -1 and q_ref != "":
        if isinstance(q_ref, int):
            if q_ref < 0 or q_ref >= len(ctx.quantities):
                return [], f"OUT_OF_RANGE_QTY_ID:q={q_ref}"
            qty_entry = ctx.quantities[q_ref]
        else:
            qs = str(q_ref).strip()
            for qe in ctx.quantities:
                if qe.raw_token == qs or qe.canon_expr == qs:
                    qty_entry = qe
                    break
            if qty_entry is None:
                return [], f"OUT_OF_RANGE_QTY_LABEL:q={qs}"
        ok_q, _ = is_value_grounded_in_clause(qty_entry.raw_token, ctext, allow_unit_default_a=True)
        if not ok_q:
            return [], f"UNGROUNDED_VALUE:{v5_kind}:{qty_entry.canon_expr}"

    has_poly_center_cue = (
        pcode == "cent"
        and use_v9
        and bool(re.search(r"\btâm\b", clow))
        and "trọng tâm" not in clow
        and not any(w in clow for w in ("mặt cầu", "khối cầu", "hình cầu", "nội tiếp", "ngoại tiếp", "đường tròn"))
    )
    cues = _PREDICATE_LEXICAL_CUES[v5_kind]
    if not any(cue in clow for cue in cues) and not has_poly_center_cue:
        return [], f"PREDICATE_CUE_MISSING:{v5_kind}"

    # Verify all referenced entity points appear grounded in working text / base context
    cpts = extract_geometry_points(ctext)
    bpts = set(_solid_base_vertices(solid_info))
    all_pts = extract_geometry_points(ctx.working_text)
    is_reg_cube_or_lat = bool(
        solid_info
        and (
            (
                solid_info.get("_is_reg")
                and (
                    "cạnh bên" in clow
                    or "lập phương" in ctx.working_text.lower()
                    or (use_v7 and "tứ diện đều" in ctx.working_text.lower())
                )
            )
            or (use_v9 and any(w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh")))
            or (use_v9 and solid_info.get("solid_type") == "prism" and any(w in clow for w in ("chiều cao", "đường cao", "lập phương", "hộp chữ nhật")))
        )
    )
    for ent in (ea, eb, ept):
        if ent is None:
            continue
        for pt in ent.vertices:
            if pt not in all_pts:
                return [], f"UNGROUNDED_POINT:{pt}"
            in_base_indirect = ("đáy" in clow or "mặt đáy" in clow) and pt in bpts
            if pt not in cpts and not in_base_indirect:
                poly_is_implicit_base = ent.kind == "poly" and set(ent.vertices) == bpts and "đáy" in clow
                if not (ent.kind == "solid" and solid_info is not None) and not poly_is_implicit_base and not (is_reg_cube_or_lat and ent.kind == "seg"):
                    return [], f"UNGROUNDED_POINT:{pt}"

    sid = solid_info["solid_id"] if solid_info is not None else "s1"
    out_premises: list[dict[str, Any]] = []

    def _pts(e: CandidateEntity | None) -> list[str]:
        return list(e.vertices) if e is not None else []

    def _poly_contig(pts: list[str]) -> list[str]:
        return ["".join(pts)] if use_v7 and len(pts) >= 3 else []

    if pcode == "reg_poly":
        verts = _pts(ea)
        if len(verts) < 3:
            return [], "INVALID_PREMISE_ARGS:regular_polygon"
        if use_v7 and len(verts) >= 4 and "tam giác đều" in clow and not any(
            w in clow for w in ("hình vuông", "tứ giác đều", "ngũ giác đều", "lục giác đều", "đa giác đều", "lập phương")
        ):
            return [], "INVALID_PREMISE_ARGS:regular_polygon_vertex_count_mismatch"
        args: dict[str, Any] = {"vertices": verts}
        req = list(verts)
        rv: str | None = None
        if qty_entry is not None:
            args["side"] = qty_entry.canon_expr
            req.append(qty_entry.canon_expr)
            rv = qty_entry.canon_expr
        q_str = _select_source_gate_quote(
            ctext, req, ctx.working_text, "regular_polygon", role_val=rv,
            required_contiguous=_poly_contig(verts),
            required_cues=("đều", "hình vuông", "lập phương", "tứ diện đều") if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "regular_polygon", "args": args, "quote": q_str, "solid_id": sid})

    elif pcode in ("rect", "para"):
        verts = _pts(ea)
        if len(verts) != 4:
            return [], f"INVALID_PREMISE_ARGS:{v5_kind}"
        q_str = _select_source_gate_quote(
            ctext, verts, ctx.working_text, v5_kind,
            required_contiguous=_poly_contig(verts),
            required_cues=(("chữ nhật", "hcn") if pcode == "rect" else ("bình hành", "hbh")) if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": v5_kind, "args": {"vertices": verts}, "quote": q_str, "solid_id": sid})

    elif pcode == "rhom":
        verts = _pts(ea)
        if len(verts) != 4:
            return [], "INVALID_PREMISE_ARGS:rhombus"
        args = {"vertices": verts}
        req = list(verts)
        rv = None
        if qty_entry is not None:
            args["side"] = qty_entry.canon_expr
            req.append(qty_entry.canon_expr)
            rv = qty_entry.canon_expr
        q_str = _select_source_gate_quote(
            ctext, req, ctx.working_text, "rhombus", role_val=rv,
            required_contiguous=_poly_contig(verts),
            required_cues=("hình thoi",) if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "rhombus", "args": args, "quote": q_str, "solid_id": sid})

    elif pcode in ("trap", "iso_trap"):
        verts, base_a = _pts(ea), _pts(eb)
        if len(verts) != 4 or len(base_a) != 2:
            return [], f"INVALID_PREMISE_ARGS:{v5_kind}"
        rem = [v for v in verts if v not in base_a]
        if len(rem) != 2:
            return [], f"INVALID_PREMISE_ARGS:{v5_kind}"
        trap_cues: tuple[str, ...] | None = ("hình thang",) if use_v7 else None
        if resolve_p2_closure_enabled():
            m_trap_rv = re.search(r"hình\s+thang\s+vuông\s+tại\s+[A-Z][0-9']*'?(\s+và\s+[A-Z][0-9']*'?)", ctext, re.IGNORECASE | re.UNICODE)
            if m_trap_rv:
                trap_cues = (m_trap_rv.group(0),)
        q_str = _select_source_gate_quote(
            ctext, verts, ctx.working_text, v5_kind,
            required_contiguous=_poly_contig(verts),
            required_cues=trap_cues,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": v5_kind, "args": {"vertices": verts, "base_a": base_a, "base_b": rem}, "quote": q_str, "solid_id": sid})

    elif pcode in ("right_tri", "right_iso_tri"):
        poly_pts = _pts(ea)
        vtx = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        if not vtx or len(poly_pts) != 3 or vtx not in poly_pts:
            return [], f"INVALID_PREMISE_ARGS:{pcode}"
        rays = [x for x in poly_pts if x != vtx]
        # /11 (Q10 of /10): "vuông" alone let the shortest piece "SA vuông góc với (ABC)" win over "đáy ABC là tam giác
        # vuông tại A"; when the clause states the right angle AT the vertex, the quote must contain that statement.
        at_vtx = tuple(f"vuông{c} {w} {vtx}" for c in ("", " cân") for w in ("tại", "ở"))
        cues = at_vtx if any(c.lower() in clow for c in at_vtx) else ("vuông", "90")
        q_str = _select_source_gate_quote(
            ctext, poly_pts, ctx.working_text, "right_angle",
            required_contiguous=_poly_contig(poly_pts),
            required_cues=cues if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "right_angle", "args": {"vertex": vtx, "rays": rays}, "quote": q_str, "solid_id": sid})
        if pcode == "right_iso_tri" or "vuông cân" in clow:
            out_premises.append({"kind": "equal_length", "args": {"segment_a": [vtx, rays[0]], "segment_b": [vtx, rays[1]]}, "quote": q_str, "solid_id": sid})

    elif pcode == "iso_tri":
        poly_pts = _pts(ea)
        vtx = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        if not vtx or len(poly_pts) != 3 or vtx not in poly_pts:
            return [], "INVALID_PREMISE_ARGS:iso_tri"
        rays = [x for x in poly_pts if x != vtx]
        q_str = _select_source_gate_quote(
            ctext, poly_pts, ctx.working_text, "equal_length",
            required_contiguous=_poly_contig(poly_pts),
            required_cues=("cân",) if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "equal_length", "args": {"segment_a": [vtx, rays[0]], "segment_b": [vtx, rays[1]]}, "quote": q_str, "solid_id": sid})

    elif pcode == "perp_lp":
        line = _pts(ea)
        plane = _pts(eb) if eb is not None else _solid_base_vertices(solid_info)
        if len(plane) < 3 and "đáy" in clow:
            plane = _solid_base_vertices(solid_info)
        if len(line) != 2 or len(plane) < 3:
            return [], "INVALID_PREMISE_ARGS:perpendicular_line_plane"
        if _b1_closure_enabled() and set(line).issubset(set(plane)):
            return [], "INVALID_PREMISE_ARGS:line_lies_in_plane"
        # In v7, filter out spurious right-prism lateral-edge perp_lp when clause has no explicit "vuông góc"/"⊥"
        if use_v7 and not any(w in clow for w in ("vuông góc", "⊥", "đường cao")):
            if solid_info and solid_info.get("solid_type") == "prism" and any(w in clow for w in ("đứng", "đều", "hộp chữ nhật", "lập phương")):
                return [], "PREDICATE_CUE_MISSING:perpendicular_line_plane"
        q_str = _select_source_gate_quote(
            ctext, [*line, *plane], ctx.working_text, "perpendicular_line_plane",
            required_contiguous=["".join(line)] if use_v7 else None,
            required_cues=("vuông góc", "⊥", "đường cao") if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "perpendicular_line_plane", "args": {"line": line, "plane": plane}, "quote": q_str, "solid_id": sid})

    elif pcode == "perp_ll":
        l1, l2 = _pts(ea), _pts(eb)
        if len(l1) != 2 or len(l2) != 2:
            return [], "INVALID_PREMISE_ARGS:perpendicular_lines"
        q_str = _select_source_gate_quote(
            ctext, [*l1, *l2], ctx.working_text, "perpendicular_lines",
            required_contiguous=["".join(l1), "".join(l2)] if use_v7 else None,
            required_cues=("vuông góc", "⊥") if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "perpendicular_lines", "args": {"line1": l1, "line2": l2}, "quote": q_str, "solid_id": sid})

    elif pcode == "face_perp":
        face = _pts(ea)
        base = _pts(eb) if eb is not None else _solid_base_vertices(solid_info)
        if len(base) < 3 and "đáy" in clow:
            base = _solid_base_vertices(solid_info)
        if len(face) < 3 or len(base) < 3:
            return [], "INVALID_PREMISE_ARGS:face_perpendicular_base"
        q_str = _select_source_gate_quote(
            ctext, [*face, *base], ctx.working_text, "face_perpendicular_base",
            required_contiguous=_poly_contig(face),
            required_cues=("vuông góc", "⊥") if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "face_perpendicular_base", "args": {"face": face, "base": base}, "quote": q_str, "solid_id": sid})

    elif pcode == "mid":
        pt = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        seg = _pts(ea)
        if not pt or len(seg) != 2:
            return [], "INVALID_PREMISE_ARGS:midpoint"
        if pt in seg:
            return [], "INVALID_PREMISE_ARGS:endpoint_cannot_divide_segment"
        q_str = _select_source_gate_quote(
            ctext, [pt, *seg], ctx.working_text, "midpoint",
            required_contiguous=["".join(seg)] if use_v7 else None,
            required_cues=("trung điểm", "chính giữa") if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "midpoint", "args": {"point": pt, "segment": seg}, "quote": q_str, "solid_id": sid})

    elif pcode == "cent":
        pt = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        poly = _pts(ea)
        if not pt or len(poly) < 3:
            return [], "INVALID_PREMISE_ARGS:centroid"
        has_poly_center_cue = (
            use_v9
            and bool(re.search(r"\btâm\b", clow))
            and "trọng tâm" not in clow
            and not any(w in clow for w in ("mặt cầu", "khối cầu", "hình cầu", "nội tiếp", "ngoại tiếp", "đường tròn"))
        )
        if has_poly_center_cue:
            all_prems = list(prior_premises or ()) + list((ctx.local_parser_payload or {}).get("premises") or ())
            poly_set = set(poly)
            if "hình thang" in ctx.working_text.lower() or any(
                p.get("kind") in ("trapezoid", "isosceles_trapezoid")
                and set(p.get("args", {}).get("vertices") or ()) == poly_set
                for p in all_prems
            ):
                return [], "UNPROVED_POLYGON_CENTER"
            prover = next(
                (
                    p
                    for p in all_prems
                    if p.get("kind") in ("regular_polygon", "rectangle", "rhombus", "parallelogram")
                    and set(p.get("args", {}).get("vertices") or ()) == poly_set
                ),
                None,
            )
            if prover is None:
                for prism_p in all_prems:
                    if prism_p.get("kind") not in ("prism", "right_prism"):
                        continue
                    p_args = prism_p.get("args") or {}
                    b_pts = list(p_args.get("base") or ())
                    t_pts = list(p_args.get("top") or ())
                    if len(b_pts) < 3 or len(b_pts) != len(t_pts):
                        continue
                    v_map: dict[str, str] | None = None
                    opp_set: set[str] = set()
                    if poly_set == set(t_pts):
                        v_map = dict(zip(b_pts, t_pts))
                        opp_set = set(b_pts)
                    elif poly_set == set(b_pts):
                        v_map = dict(zip(t_pts, b_pts))
                        opp_set = set(t_pts)
                    if v_map is None:
                        continue
                    opp_prover = next(
                        (
                            p
                            for p in all_prems
                            if p.get("kind") in ("regular_polygon", "rectangle", "rhombus", "parallelogram")
                            and set(p.get("args", {}).get("vertices") or ()) == opp_set
                        ),
                        None,
                    )
                    if opp_prover is not None:
                        mapped_v = [
                            v_map[x]
                            for x in (opp_prover.get("args", {}).get("vertices") or ())
                            if x in v_map
                        ]
                        if len(mapped_v) == len(opp_set):
                            prover = {
                                "kind": opp_prover.get("kind"),
                                "args": {"vertices": mapped_v},
                            }
                            break
            if prover is None:
                return [], "UNPROVED_POLYGON_CENTER"
            v = list(prover.get("args", {}).get("vertices") or ())
            if prover.get("kind") == "regular_polygon" and len(v) == 3:
                q_str = _select_source_gate_quote(
                    ctext, [pt], ctx.working_text, "centroid",
                    required_cues=("tâm",),
                    closure_mode=closure_mode,
                )
                out_premises.append({"kind": "centroid", "args": {"point": pt, "polygon": v}, "quote": q_str, "solid_id": sid})
            elif len(v) >= 4 and len(v) % 2 == 0:
                q_str = _select_source_gate_quote(
                    ctext, [pt], ctx.working_text, "midpoint",
                    required_cues=("tâm",),
                    closure_mode=closure_mode,
                )
                out_premises.append({"kind": "midpoint", "args": {"point": pt, "segment": [v[0], v[len(v) // 2]]}, "quote": q_str, "solid_id": sid})
            else:
                return [], "UNPROVED_POLYGON_CENTER"
        else:
            q_str = _select_source_gate_quote(
                ctext, [pt, *poly], ctx.working_text, "centroid",
                required_contiguous=_poly_contig(poly),
                required_cues=("trọng tâm",) if use_v7 else None,
                closure_mode=closure_mode,
            )
            out_premises.append({"kind": "centroid", "args": {"point": pt, "polygon": poly}, "quote": q_str, "solid_id": sid})

    elif pcode in ("proj", "alt"):
        img = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        src_p = _pts(ea)[0] if ea and len(ea.vertices) == 1 else ""
        tgt = _pts(eb)
        if not img or not src_p:
            return [], f"INVALID_PREMISE_ARGS:{pcode}"
        if len(tgt) == 2:
            q_str = _select_source_gate_quote(
                ctext, [src_p, img, *tgt], ctx.working_text, "orthogonal_projection_line",
                required_contiguous=["".join(tgt)] if use_v7 else None,
                required_cues=("chiếu", "đường cao") if use_v7 else None,
                closure_mode=closure_mode,
            )
            out_premises.append({"kind": "orthogonal_projection_line", "args": {"point": src_p, "image": img, "line": tgt}, "quote": q_str, "solid_id": sid})
        elif len(tgt) >= 3:
            q_str = _select_source_gate_quote(
                ctext, [src_p, img, *tgt], ctx.working_text, "orthogonal_projection",
                required_contiguous=_poly_contig(tgt),
                required_cues=("chiếu", "đường cao") if use_v7 else None,
                closure_mode=closure_mode,
            )
            out_premises.append({"kind": "orthogonal_projection", "args": {"point": src_p, "image": img, "plane": tgt}, "quote": q_str, "solid_id": sid})
        elif "đáy" in clow and len(bverts := _solid_base_vertices(solid_info)) >= 3:
            q_str = _select_source_gate_quote(
                ctext, [src_p, img], ctx.working_text, "orthogonal_projection",
                required_cues=("chiếu", "đường cao") if use_v7 else None,
                closure_mode=closure_mode,
            )
            out_premises.append({"kind": "orthogonal_projection", "args": {"point": src_p, "image": img, "plane": bverts}, "quote": q_str, "solid_id": sid})
        else:
            return [], f"INVALID_PREMISE_ARGS:{pcode}"

    elif pcode == "inter_ll":
        pt = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        l1, l2 = _pts(ea), _pts(eb)
        if not pt or len(l1) != 2 or len(l2) != 2:
            return [], "INVALID_PREMISE_ARGS:intersect_line_line"
        q_str = _select_source_gate_quote(ctext, [pt, *l1, *l2], ctx.working_text, "intersect_line_line")
        out_premises.append({"kind": "intersect_line_line", "args": {"point": pt, "line1": l1, "line2": l2}, "quote": q_str, "solid_id": sid})

    elif pcode == "inter_lp":
        pt = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        line, plane = _pts(ea), _pts(eb)
        if not pt or len(line) != 2 or len(plane) < 3:
            return [], "INVALID_PREMISE_ARGS:intersect_line_plane"
        q_str = _select_source_gate_quote(ctext, [pt, *line, *plane], ctx.working_text, "intersect_line_plane")
        out_premises.append({"kind": "intersect_line_plane", "args": {"point": pt, "line": line, "plane": plane}, "quote": q_str, "solid_id": sid})

    elif pcode == "div":
        pt = _pts(ept)[0] if ept and len(ept.vertices) == 1 else ""
        seg = _pts(ea)
        if not pt or len(seg) != 2 or qty_entry is None:
            return [], "INVALID_PREMISE_ARGS:divide_segment"
        if pt in seg:
            return [], "INVALID_PREMISE_ARGS:endpoint_cannot_divide_segment"
        q_str = _select_source_gate_quote(ctext, [pt, *seg, qty_entry.canon_expr], ctx.working_text, "divide_segment")
        out_premises.append({"kind": "divide_segment", "args": {"point": pt, "segment": seg, "ratio": qty_entry.canon_expr}, "quote": q_str, "solid_id": sid})

    elif pcode == "len":
        seg = _pts(ea)
        if qty_entry is None:
            return [], "INVALID_PREMISE_ARGS:segment_length"
        is_all_edges_cl = use_v9 and (
            any(w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh", "mỗi cạnh"))
            if resolve_p2_closure_enabled()
            else any(w in clow for w in ("tất cả các cạnh", "tất cả cạnh", "mọi cạnh"))
        )
        is_reg_lat = bool(solid_info and solid_info.get("_is_reg") and "cạnh bên" in clow)
        is_reg_tet_all = bool(use_v7 and solid_info and (solid_info.get("_is_reg") and "tứ diện đều" in clow or (is_all_edges_cl and solid_info["solid_type"] == "pyramid")))
        if is_all_edges_cl and solid_info and solid_info.get("solid_type") == "prism" and "." in str(solid_info.get("notation") or ""):
            bverts = _solid_base_vertices(solid_info)
            tverts = _parse_solid_vertices("prism", solid_info["notation"])[len(bverts):]
            q_pri_all = ctext if (ctext in ctx.working_text and solid_info["notation"] in ctext) else solid_info.get("quote") or ctext
            if q_pri_all not in ctx.working_text or qty_entry.canon_expr not in q_pri_all:
                q_pri_all = select_clean_quote(ctext, [*bverts, qty_entry.canon_expr], ctx.working_text, closure_mode=closure_mode)
            out_premises.append({"kind": "regular_polygon", "args": {"vertices": bverts, "side": qty_entry.canon_expr}, "quote": q_pri_all, "solid_id": sid})
            out_premises.append({"kind": "segment_length", "args": {"segment": [bverts[0], tverts[0]], "value": qty_entry.canon_expr}, "quote": q_pri_all, "solid_id": sid})
            return out_premises, None
        if len(seg) != 2:
            # Height of regular/general pyramid or prism when SLM binds `len` to the solid entity ("đường cao bằng 6")
            if (
                use_v9
                and ea is not None
                and ea.kind == "solid"
                and solid_info is not None
                and ("đường cao" in clow or "chiều cao" in clow)
                and "cạnh bên" not in clow
                and not is_all_edges_cl
                and qty_entry.canon_expr in ctext
            ):
                q_h = _select_source_gate_quote(
                    ctext, [qty_entry.canon_expr], ctx.working_text, "height",
                    role_val=qty_entry.canon_expr, required_cues=("chiều cao", "đường cao"), closure_mode=closure_mode,
                )
                out_premises.append({"kind": "height", "args": {"solid": sid, "value": qty_entry.canon_expr}, "quote": q_h, "solid_id": sid})
                return out_premises, None
            # Allow solid entity for regular pyramid lateral edge ("cạnh bên bằng 2a"), regular tetrahedron, or all-edges-equal
            if ea is not None and ea.kind == "solid" and solid_info and solid_info["solid_type"] == "pyramid" and (solid_info.get("_is_reg") or is_all_edges_cl):
                apex = solid_info["notation"].split(".", 1)[0]
                bverts = _solid_base_vertices(solid_info)
                seg = [apex, bverts[0]]
                if is_reg_tet_all:
                    q_tet = ctext if ctext in ctx.working_text else _select_source_gate_quote(ctext, [*bverts, qty_entry.canon_expr], ctx.working_text, "regular_polygon", role_val=qty_entry.canon_expr, closure_mode=closure_mode)
                    out_premises.append({"kind": "regular_polygon", "args": {"vertices": bverts, "side": qty_entry.canon_expr}, "quote": q_tet, "solid_id": sid})
                    out_premises.append({"kind": "segment_length", "args": {"segment": seg, "value": qty_entry.canon_expr}, "quote": q_tet, "solid_id": sid})
                    return out_premises, None
            else:
                return [], "INVALID_PREMISE_ARGS:segment_length"
        else:
            seg_ab, seg_ba = f"{seg[0]}{seg[1]}", f"{seg[1]}{seg[0]}"
            seg_token_in_ctext = (
                bool(re.search(rf"(?<![A-Z0-9'])(?:{re.escape(seg_ab)}|{re.escape(seg_ba)})(?![A-Z0-9'])", ctext))
                if resolve_p2_closure_enabled()
                else (seg_ab in ctext or seg_ba in ctext)
            )
            is_v9_cube_side = bool(
                use_v9
                and solid_info is not None
                and "lập phương" in clow
                and "cạnh" in clow
                and not _NON_EDGE_SOLID_METRIC_RE.search(clow)
                and qty_entry.canon_expr in ctext
                and set(seg).issubset(set(_parse_solid_vertices("prism", solid_info["notation"])))
            )
            if is_v9_cube_side and not seg_token_in_ctext:
                q_cube = solid_info["quote"] if solid_info.get("quote") else ctext
                b_verts = _solid_base_vertices(solid_info)
                if resolve_p2_closure_enabled():
                    m_named_cube_edge = re.search(
                        rf"\b([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*{re.escape(qty_entry.canon_expr)}(?![A-Za-z0-9√/])",
                        ctext,
                    )
                    if m_named_cube_edge:
                        named_seg = _canon_seg(re.findall(r"[A-Z][0-9]*'?", m_named_cube_edge.group(1)))
                        named_str = m_named_cube_edge.group(1)
                        out_premises.append({"kind": "regular_polygon", "args": {"vertices": b_verts}, "quote": q_cube, "solid_id": sid})
                        out_premises.append({"kind": "equal_length", "args": {"segment_a": seg, "segment_b": list(named_seg) if len(named_seg) == 2 else re.findall(r"[A-Z][0-9]*'?", named_str)}, "quote": q_cube, "solid_id": sid})
                        return out_premises, None
                out_premises.append({"kind": "regular_polygon", "args": {"vertices": b_verts, "side": qty_entry.canon_expr}, "quote": q_cube, "solid_id": sid})
                out_premises.append({"kind": "segment_length", "args": {"segment": seg, "value": qty_entry.canon_expr}, "quote": q_cube, "solid_id": sid})
                return out_premises, None
            if (
                use_v9
                and solid_info is not None
                and solid_info.get("solid_type") in ("prism", "pyramid")
                and ("chiều cao" in clow or "đường cao" in clow)
                and "cạnh bên" not in clow
                and seg_ab not in ctext
                and seg_ba not in ctext
                and qty_entry.canon_expr in ctext
                and set(seg).issubset(set(_parse_solid_vertices(solid_info["solid_type"], solid_info["notation"])))
            ):
                q_h = _select_source_gate_quote(
                    ctext, [qty_entry.canon_expr], ctx.working_text, "height",
                    role_val=qty_entry.canon_expr, required_cues=("chiều cao", "đường cao"), closure_mode=closure_mode,
                )
                out_premises.append({"kind": "height", "args": {"solid": sid, "value": qty_entry.canon_expr}, "quote": q_h, "solid_id": sid})
                return out_premises, None
            # Right/regular prism lateral edge ("lăng trụ đứng ... cạnh bên bằng 7") -> height/lateral edge AA'
            if (
                use_v9
                and solid_info is not None
                and solid_info.get("solid_type") == "prism"
                and solid_info.get("_is_reg")
                and "cạnh bên" in clow
                and seg_ab not in ctext
                and seg_ba not in ctext
                and qty_entry.canon_expr in ctext
                and set(seg).issubset(set(_parse_solid_vertices("prism", solid_info["notation"])))
            ):
                q_plat = _select_source_gate_quote(
                    ctext, ["cạnh bên", qty_entry.canon_expr], ctx.working_text, "segment_length",
                    role_val=qty_entry.canon_expr, required_cues=("cạnh bên",), closure_mode=closure_mode,
                )
                out_premises.append({"kind": "segment_length", "args": {"segment": seg, "value": qty_entry.canon_expr}, "quote": q_plat, "solid_id": sid})
                return out_premises, None
            if (is_all_edges_cl or (resolve_p2_closure_enabled() and is_reg_tet_all)) and solid_info and solid_info.get("solid_type") == "pyramid" and not seg_token_in_ctext and qty_entry.canon_expr in ctext:
                apex = solid_info["notation"].split(".", 1)[0]
                bverts = _solid_base_vertices(solid_info)
                q_tet = ctext if (ctext in ctx.working_text and solid_info["notation"] in ctext) else _select_source_gate_quote(ctext, [*bverts, qty_entry.canon_expr], ctx.working_text, "regular_polygon", role_val=qty_entry.canon_expr, closure_mode=closure_mode)
                out_premises.append({"kind": "regular_polygon", "args": {"vertices": bverts, "side": qty_entry.canon_expr}, "quote": q_tet, "solid_id": sid})
                out_premises.append({"kind": "segment_length", "args": {"segment": [apex, bverts[0]], "value": qty_entry.canon_expr}, "quote": q_tet, "solid_id": sid})
                return out_premises, None
            if not is_reg_lat and seg_ab not in ctext and seg_ba not in ctext:
                return [], f"UNGROUNDED_SEGMENT_PAIR:{seg_ab}"
            if not is_reg_lat:
                esc_s = rf"(?:{re.escape(seg_ab)}|{re.escape(seg_ba)})"
                m_eq = re.search(rf"(?<![A-Z0-9']){esc_s}(?![A-Z0-9'])\s*=\s*([^\s,.;!?]+)", ctext)
                if m_eq:
                    rhs = m_eq.group(1)
                    if not re.fullmatch(r"(?:[A-Z][0-9']*'?){2,}", rhs) and _canon_val(rhs) != qty_entry.canon_expr:
                        return [], f"UNGROUNDED_VALUE:segment_length_conflict:{seg_ab}:{rhs}!={qty_entry.canon_expr}"
                esc_v = re.escape(qty_entry.canon_expr)
                # Check within comma/conjunction sub-clauses first to avoid binding across adjacent segments
                pieces_v = [p.strip() for p in re.split(r"[,;]|\bvà\b|\bđồng\s+thời\b", ctext, flags=re.IGNORECASE) if p.strip()]
                seg_pat = re.compile(rf"(?<![A-Z0-9']){esc_s}(?![A-Z0-9'])")
                val_pat = re.compile(rf"(?<![A-Za-z0-9]){esc_v}(?![A-Za-z0-9√/])")
                same_piece_ok = any(seg_pat.search(p) and val_pat.search(p) for p in pieces_v)
                if not same_piece_ok:
                    # Allow explicit shared list ("AB, AC cùng bằng a") or long subject clause ("đường cao SA ... có độ dài a√3")
                    between_pat = re.compile(
                        rf"(?<![A-Z0-9']){esc_s}(?![A-Z0-9'])[^.;!?=]{{0,64}}(?:=|bằng|(?:có\s+)?(?:độ\s+)?dài(?:\s*(?:=|bằng|là))?)\s*{esc_v}(?![A-Za-z0-9√/])",
                        re.IGNORECASE | re.UNICODE,
                    )
                    if not between_pat.search(ctext):
                        return [], f"UNGROUNDED_VALUE:segment_length_proximity:{seg_ab}:{qty_entry.canon_expr}"
        req_len = ["cạnh bên", qty_entry.canon_expr] if is_reg_lat else [*seg, qty_entry.canon_expr]
        q_str = _select_source_gate_quote(
            ctext, req_len, ctx.working_text, "segment_length", role_val=qty_entry.canon_expr,
            required_contiguous=(None if (is_reg_lat or not use_v7) else ["".join(seg)]),
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "segment_length", "args": {"segment": seg, "value": qty_entry.canon_expr}, "quote": q_str, "solid_id": sid})

    elif pcode == "eq_len":
        s1, s2 = _pts(ea), _pts(eb)
        if len(s1) != 2 or len(s2) != 2:
            return [], "INVALID_PREMISE_ARGS:equal_length"
        if resolve_p2_closure_enabled():
            m_q1 = re.search(rf"\b(?:{re.escape(s1[0]+s1[1])}|{re.escape(s1[1]+s1[0])})\s*=\s*([^\s,.;!?]+)", ctext)
            m_q2 = re.search(rf"\b(?:{re.escape(s2[0]+s2[1])}|{re.escape(s2[1]+s2[0])})\s*=\s*([^\s,.;!?]+)", ctext)
            if m_q1 and m_q2 and _canon_val(m_q1.group(1)) != _canon_val(m_q2.group(1)):
                if not re.search(rf"\b(?:{re.escape(s1[0]+s1[1])}|{re.escape(s1[1]+s1[0])})\s*=\s*(?:{re.escape(s2[0]+s2[1])}|{re.escape(s2[1]+s2[0])})\b", ctext):
                    return [], f"CONFLICTING_LENGTHS_FOR_EQ_LEN:{s1}:{s2}"
        q_str = _select_source_gate_quote(ctext, [*s1, *s2], ctx.working_text, "equal_length", closure_mode=closure_mode)
        out_premises.append({"kind": "equal_length", "args": {"segment_a": s1, "segment_b": s2}, "quote": q_str, "solid_id": sid})

    elif pcode == "height":
        if qty_entry is None:
            return [], "INVALID_PREMISE_ARGS:height"
        if resolve_p2_closure_enabled() and "cạnh bên" not in clow:
            m_named_h = re.search(
                rf"\b(?:đường|chiều)\s+cao\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*{re.escape(qty_entry.canon_expr)}(?![A-Za-z0-9√/])",
                ctext,
                re.IGNORECASE | re.UNICODE,
            )
            if m_named_h:
                h_pts = re.findall(r"[A-Z][0-9]*'?", m_named_h.group(1))
                if len(h_pts) == 2:
                    q_h_seg = _select_source_gate_quote(
                        ctext, [*h_pts, qty_entry.canon_expr], ctx.working_text, "segment_length",
                        role_val=qty_entry.canon_expr, required_contiguous=[m_named_h.group(1)], closure_mode=closure_mode,
                    )
                    out_premises.append({"kind": "segment_length", "args": {"segment": h_pts, "value": qty_entry.canon_expr}, "quote": q_h_seg, "solid_id": sid})
                    return out_premises, None
        q_str = _select_source_gate_quote(
            ctext,
            [qty_entry.canon_expr],
            ctx.working_text,
            "height",
            role_val=qty_entry.canon_expr,
            required_cues=("chiều cao", "đường cao") if use_v9 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": "height", "args": {"solid": sid, "value": qty_entry.canon_expr}, "quote": q_str, "solid_id": sid})

    elif pcode in ("ang_lp", "ang_pp", "dihed", "ang_ll", "ang_vtx"):
        if qty_entry is None:
            return [], f"INVALID_PREMISE_ARGS:{v5_kind}"
        val_str = qty_entry.canon_expr.rstrip("°")
        unit_str = qty_entry.implied_unit or ("deg" if "°" in qty_entry.raw_token or "độ" in clow else "")
        a_pts = _pts(ea)
        b_pts = _pts(eb)
        contig_ang: list[str] | None = None
        if pcode == "ang_lp":
            if len(b_pts) < 3 and "đáy" in clow:
                b_pts = _solid_base_vertices(solid_info)
            if len(a_pts) != 2 or len(b_pts) < 3:
                return [], "INVALID_PREMISE_ARGS:line_plane_angle"
            args = {"line": a_pts, "plane": b_pts, "value": val_str}
            req = [*a_pts, *b_pts, val_str]
            contig_ang = ["".join(a_pts)] if use_v7 else None
        elif pcode == "ang_pp":
            if len(b_pts) < 3 and "đáy" in clow:
                b_pts = _solid_base_vertices(solid_info)
            if len(a_pts) < 3 or len(b_pts) < 3:
                return [], "INVALID_PREMISE_ARGS:plane_plane_angle"
            args = {"plane1": a_pts, "plane2": b_pts, "value": val_str}
            req = [*a_pts, *b_pts, val_str]
            contig_ang = [x for x in ("".join(a_pts), "".join(b_pts)) if _cand_has_contiguous(ctext, x)] if use_v7 else None
        elif pcode == "dihed":
            if len(a_pts) < 2 or len(b_pts) != 2:
                return [], "INVALID_PREMISE_ARGS:dihedral_angle"
            args = {"point_a": a_pts[0], "edge": b_pts, "point_b": a_pts[1], "value": val_str}
            req = [*a_pts[:2], *b_pts, val_str]
        elif pcode == "ang_ll":
            if len(a_pts) != 2 or len(b_pts) != 2:
                return [], "INVALID_PREMISE_ARGS:line_line_angle"
            args = {"line1": a_pts, "line2": b_pts, "value": val_str}
            req = [*a_pts, *b_pts, val_str]
            contig_ang = ["".join(a_pts), "".join(b_pts)] if use_v7 else None
        else:
            vtx = _pts(ept)[0] if ept and len(ept.vertices) == 1 else (a_pts[1] if len(a_pts) == 3 else "")
            rays = [x for x in a_pts if x != vtx][:2]
            if resolve_p2_closure_enabled():
                m_sym = re.search(r"∠\s*([A-Z][0-9']*')([A-Z][0-9']*')([A-Z][0-9']*')", ctext)
                if m_sym and {m_sym.group(1), m_sym.group(2), m_sym.group(3)} == set(a_pts):
                    vtx = m_sym.group(2)
                    rays = [m_sym.group(1), m_sym.group(3)]
            if not vtx or len(rays) != 2:
                return [], "INVALID_PREMISE_ARGS:vertex_angle"
            args = {"vertex": vtx, "rays": rays, "value": val_str}
            req = [vtx, *rays, val_str]
        if unit_str:
            args["unit"] = unit_str
        q_str = _select_source_gate_quote(
            ctext, req, ctx.working_text, v5_kind,
            required_contiguous=contig_ang,
            required_cues=("góc", "°", "sin", "cos", "tan", "cot") if use_v7 else None,
            closure_mode=closure_mode,
        )
        out_premises.append({"kind": v5_kind, "args": args, "quote": q_str, "solid_id": sid})

    elif pcode == "area":
        poly = _pts(ea)
        if len(poly) < 3 or qty_entry is None:
            return [], "INVALID_PREMISE_ARGS:face_area"
        q_str = _select_source_gate_quote(ctext, [*poly, qty_entry.canon_expr], ctx.working_text, "face_area")
        out_premises.append({"kind": "face_area", "args": {"polygon": poly, "value": qty_entry.canon_expr}, "quote": q_str, "solid_id": sid})

    elif pcode == "vol":
        if qty_entry is None:
            return [], "INVALID_PREMISE_ARGS:solid_volume"
        q_str = _select_source_gate_quote(ctext, [qty_entry.canon_expr], ctx.working_text, "solid_volume")
        out_premises.append({"kind": "solid_volume", "args": {"value": qty_entry.canon_expr}, "quote": q_str, "solid_id": sid})

    elif pcode == "ratio":
        s1, s2 = _pts(ea), _pts(eb)
        if len(s1) != 2 or len(s2) != 2 or qty_entry is None:
            return [], "INVALID_PREMISE_ARGS:segment_ratio"
        q_str = _select_source_gate_quote(ctext, [*s1, *s2, qty_entry.canon_expr], ctx.working_text, "segment_ratio")
        out_premises.append({"kind": "segment_ratio", "args": {"segment_a": s1, "segment_b": s2, "ratio": qty_entry.canon_expr}, "quote": q_str, "solid_id": sid})

    return out_premises, None


def _b1_closure_enabled() -> bool:
    return str(os.getenv("LOCAL_SLM_B1_CLOSURE", "1")).strip().lower() not in ("0", "false", "no", "off")


def _convert_compact_goal(
    goal: dict[str, Any],
    idx: int,
    ctx: CompactClauseContext,
    solid_info: dict[str, Any] | None,
) -> tuple[dict[str, Any] | None, str | None]:
    cid = goal.get("c")
    gcode = str(goal.get("t") or "").strip()
    v5_gtype = _COMPACT_GOAL_CODES.get(gcode)
    if v5_gtype is None:
        return None, f"UNSUPPORTED_GOAL_TYPE:{gcode}"
    if (
        _b1_closure_enabled()
        and isinstance(cid, int)
        and 0 <= cid < len(ctx.clauses)
        and _NON_METRIC_GOAL_CLAUSE_RE.search(ctx.clauses[cid].text)
        and not _METRIC_ASK_IN_CLAUSE_RE.search(ctx.clauses[cid].text)
    ):
        return None, f"NON_METRIC_GOAL_CLAUSE:clause_{cid}"

    ordered_goal_clauses: list[IndexedClause] = []
    if isinstance(cid, int) and 0 <= cid < len(ctx.clauses):
        ordered_goal_clauses.append(ctx.clauses[cid])
    for cl in ctx.clauses:
        if cl not in ordered_goal_clauses and _GOAL_MARKERS_RE.search(cl.text):
            ordered_goal_clauses.append(cl)
    if not ordered_goal_clauses:
        return None, f"UNGROUNDED_GOAL_CLAUSE_ID:{cid}"

    def _ent_pts(slot: str, preferred_kinds: tuple[str, ...]) -> tuple[list[str], str | None]:
        raw_val = goal.get(slot)
        if raw_val is None or raw_val == -1 or raw_val == "":
            return [], None
        if isinstance(raw_val, int):
            if raw_val < 0 or raw_val >= len(ctx.entities):
                return [], f"OUT_OF_RANGE_GOAL_ENTITY:{slot}={raw_val}"
            return list(ctx.entities[raw_val].vertices), None
        sval = str(raw_val).strip()
        for pk in preferred_kinds:
            for e in ctx.entities:
                if e.kind == pk and e.label == sval:
                    return list(e.vertices), None
        for e in ctx.entities:
            if e.label == sval:
                return list(e.vertices), None
        return [], f"OUT_OF_RANGE_GOAL_ENTITY:{slot}={sval}"

    pref_a: tuple[str, ...] = ("solid", "point", "seg", "poly")
    pref_b: tuple[str, ...] = ("poly", "seg", "point")
    if gcode in ("ang_pp", "area", "aratio"):
        pref_a = ("poly", "seg", "point")
        pref_b = ("poly", "seg", "point")
    elif gcode in ("len", "ang_ll", "dist_line_line", "lratio"):
        pref_a = ("seg", "poly", "point")
        pref_b = ("seg", "poly", "point")
    elif gcode in ("ang_lp", "dist_line_plane"):
        pref_a = ("seg", "poly", "point")
        pref_b = ("poly", "seg", "point")
    elif gcode == "dist_planes":
        pref_a = ("poly", "seg", "point")
        pref_b = ("poly", "seg", "point")
    elif gcode in ("dist_pt_plane", "dist_pt_line"):
        pref_a = ("point", "seg", "poly")

    ga, err_a = _ent_pts("tgt" if gcode == "vol" else "a", pref_a)
    if err_a:
        return None, err_a
    gb, err_b = _ent_pts("b", pref_b)
    if err_b:
        return None, err_b

    req_pts = [*ga, *gb]
    # For solid volume / full-solid area, req_pts may be empty or solid vertices
    if gcode == "vol":
        req_pts = []
    is_solid_height_goal = bool(
        gcode == "dist_pt_plane"
        and len(ga) == 1
        and len(gb) >= 3
        and solid_info
        and solid_info.get("solid_type") == "pyramid"
        and "." in str(solid_info.get("notation") or "")
        and ga[0] == str(solid_info["notation"]).split(".", 1)[0]
        and set(gb) <= set(_solid_base_vertices(solid_info))
    )
    ctext = ""
    matched_cid: int | None = None
    for gcl in ordered_goal_clauses:
        if not _GOAL_MARKERS_RE.search(gcl.text):
            continue
        gcl_pts = extract_geometry_points(gcl.text)
        gcl_low = gcl.text.lower()
        if gcode == "vol" and "thể tích" not in gcl_low and not re.search(r"\bv\s*[_(\[]", gcl_low):
            continue
        if not req_pts or all(rp in gcl_pts for rp in req_pts):
            ctext = gcl.text
            matched_cid = gcl.clause_id
            break
        if is_solid_height_goal and ("chiều cao" in gcl_low or "đường cao" in gcl_low):
            ctext = gcl.text
            matched_cid = gcl.clause_id
            gb = gb[:3]
            break
    if not ctext or matched_cid is None:
        return None, f"UNGROUNDED_GOAL_CLAUSE_TOKENS:{v5_gtype}"

    # Reuse _convert_goal target mapping cleanly by building normalized dict
    goal_proxy: dict[str, Any] = {
        "clause_id": matched_cid,
        "goal_type": v5_gtype,
        "a": ga,
        "b": gb,
    }
    return _convert_goal(goal_proxy, idx, ctx.clauses, ctx.working_text, solid_info, extract_geometry_points(ctx.working_text))


def _premise_dedup_key(prem: dict[str, Any]) -> tuple[Any, ...]:
    """Canonical signature so set-equivalent segment/polygon vertices don't duplicate."""
    kind = str(prem.get("kind") or "")
    args = prem.get("args") or {}
    norm_items: list[tuple[str, Any]] = []
    for k in sorted(args.keys()):
        v = args[k]
        if k in ("vertices", "base", "top", "segment", "segment_a", "segment_b", "line", "line1", "line2", "plane", "plane1", "plane2", "face", "polygon", "rays") and isinstance(v, list):
            norm_items.append((k, tuple(sorted(str(x).strip().upper() for x in v))))
        elif k in ("value", "side", "ratio", "distance"):
            norm_items.append((k, _normalize_scalar_str(str(v or ""))))
        else:
            norm_items.append((k, str(v).strip().upper() if isinstance(v, str) else str(v)))
    return (kind, tuple(norm_items))


def simulation_request_span(clauses: list[IndexedClause], working_text: str) -> tuple[int, int] | None:
    """Span in `working_text` of the show request (rule 7b grammar or nested lead-in verb + solid head)."""
    for cl in clauses:
        m = _SIM_REQUEST_RE.match(cl.text)
        if m is not None:
            sim = m.group("sim").strip()
            p = working_text.find(sim, cl.start)
            if p >= 0:
                return p, p + len(sim)
        if m_lead := SIMULATION_LEAD_VERB_RE.match(cl.text):
            tail = cl.text[m_lead.end():]
            if m_head := _EMBEDDED_SOLID_HEAD_RE.match(tail):
                rel_a = len(cl.text) - len(cl.text.lstrip())
                rel_b = m_lead.end() + m_head.end("head")
                return cl.start + rel_a, cl.start + rel_b
    return None


def is_simulation_only_source(ctx: "CompactClauseContext") -> bool:
    """/12: simulation-only check strips leading/trailing meta_no_calc clauses and supports nested simulation lead-ins."""
    if any(_GOAL_VERB_RE.search(cl.text) for cl in ctx.clauses):
        return False
    comp = analyze_compositional_geometry(ctx.working_text)
    if comp.is_simulation_only_intent:
        return True
    return simulation_request_span(ctx.clauses, ctx.working_text) is not None


def count_expected_source_goals(ctx: "CompactClauseContext") -> int:
    """Count distinct explicit goal clauses in `ctx`."""
    solid_cids = {c for e in ctx.entities if e.kind == "solid" for c in e.clause_ids}
    count = 0
    for cl in ctx.clauses:
        if not _STRICT_GOAL_ASK_RE.search(cl.text):
            continue
        # Only count clause containing the solid declaration if it genuinely has a question mark or trailing ask outside premise
        if cl.clause_id in solid_cids and not _PURE_QUESTION_RE.match(cl.text) and "?" not in cl.text and not re.search(r"\b(?:tính|tìm|bao\s+nhiêu|bằng\s+mấy)\b", cl.text, re.I):
            continue
        count += 1
    return count


def classify_multi_goal_status(
    expected_goal_count: int,
    grounded_goals: list[dict[str, Any]],
    unresolved_items: list[dict[str, Any]] | None = None,
) -> str:
    """Classify multi-goal completeness cleanly without silent partial-drop serving."""
    if expected_goal_count <= 1:
        return "COMPLETE_SINGLE_GOAL" if len(grounded_goals) >= 1 else "INCOMPLETE_EXTRACTION_REFUSED"
    if len(grounded_goals) >= expected_goal_count:
        return "COMPLETE_MULTI_GOAL"
    if unresolved_items:
        return "PARTIAL_UNSUPPORTED_SUBGOAL_REFUSED"
    return "INCOMPLETE_EXTRACTION_REFUSED"


def validate_and_lower_compact_clause(
    *,
    ctx: CompactClauseContext,
    raw_slm_json: dict[str, Any],
    closure_mode: str = DEFAULT_CLOSURE_MODE,
    allow_parser_reconcile: bool = True,
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Deterministically validate compact slot-filled SLM output and lower to `typed-fact-next/2`."""
    use_v7 = closure_mode != "v6"
    use_v9 = closure_mode == V9_CLOSURE_MODE
    val_ver = SLM_GROUNDING_VALIDATOR_V9_VERSION if use_v9 else SLM_GROUNDING_VALIDATOR_VERSION
    if not isinstance(raw_slm_json, dict):
        return None, {
            "validator_version": val_ver,
            "grounding_status": "REJECTED_INVALID_COMPACT_OP",
            "reason_code": "INVALID_JSON_TYPE",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": [],
            "rejected_ops": [{"op": "root", "reason": f"EXPECTED_DICT_GOT:{type(raw_slm_json).__name__}"}],
        }
    accepted_ops: list[dict[str, Any]] = []
    rejected_ops: list[dict[str, str]] = []

    raw_unresolved = raw_slm_json.get("u") or []
    unresolved_items: list[dict[str, Any]] = []
    for item in raw_unresolved:
        if not isinstance(item, dict):
            continue
        cid = item.get("c")
        uk = _COMPACT_UNRES_CODES.get(str(item.get("k") or "ambig"), "ambiguous")
        excerpt = ctx.clauses[cid].text if isinstance(cid, int) and 0 <= cid < len(ctx.clauses) else ctx.working_text
        unresolved_items.append({"kind": uk, "excerpt": excerpt, "reason": f"SLM marked clause {cid} as {uk}."})

    if unresolved_items:
        has_contra = any(u["kind"] == "contradictory" for u in unresolved_items)
        reason_code = "INCONSISTENT_FACTS" if has_contra else "AMBIGUOUS_FACT"
        if any(u["kind"] == "unsupported" for u in unresolved_items) and len(unresolved_items) == 1:
            reason_code = "OUT_OF_SCOPE"
        return None, {
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "grounding_status": "SLM_REPORTED_UNRESOLVED",
            "reason_code": reason_code,
            "failure_taxonomy": "CONTRADICTION_OR_UNGROUNDED" if has_contra else "SLM_UNRESOLVED",
            "accepted_ops": [],
            "rejected_ops": [{"op": "unresolved", "reason": u["reason"]} for u in unresolved_items],
            "unresolved": unresolved_items,
        }

    # 1. Validate solid slot [cid, stype, eid_or_label, reg]
    solid_raw = raw_slm_json.get("s")
    solid_info: dict[str, Any] | None = None
    solids_list: list[dict[str, Any]] = []
    solid_quote = ""
    solid_subtype = ""
    solid_reg_bit = 0

    if isinstance(solid_raw, list) and len(solid_raw) >= 4:
        scid, stype_code, sref, reg_bit = solid_raw[0], str(solid_raw[1]), solid_raw[2], int(solid_raw[3])
        s_ent: CandidateEntity | None = None
        if isinstance(sref, int) and 0 <= sref < len(ctx.entities):
            s_ent = ctx.entities[sref]
        elif isinstance(sref, str):
            s_ent = next((e for e in ctx.entities if e.kind == "solid" and e.label == sref.strip()), None)
        if isinstance(scid, int) and 0 <= scid < len(ctx.clauses) and s_ent is not None:
            v5_stype = "pyramid" if stype_code == "pyr" else "prism"
            if s_ent.kind == "solid" and _parse_solid_vertices(v5_stype, s_ent.label):
                ctext_s = ctx.clauses[scid].text
                cpts_s = extract_geometry_points(ctext_s)
                if all(v in cpts_s for v in s_ent.vertices):
                    # Preserve solid quote up through its solid symbol/qualifier
                    if use_v7:
                        s_cues = (
                            ("lăng trụ đứng", "lăng trụ đều", "hộp chữ nhật", "lập phương", "lăng trụ", "hộp")
                            if v5_stype == "prism"
                            else ("tứ diện đều", "chóp", "tứ diện")
                        )
                        m_tight_sol = re.search(
                            rf"(?:(?:hình|khối)\s+)?(?:chóp|lăng\s+trụ|hộp(?:\s+chữ\s+nhật)?|lập\s+phương|tứ\s+diện)"
                            rf"(?:\s+(?:đứng|đều|xiên|tam\s+giác|tứ\s+giác|ngũ\s+giác|lục\s+giác|chữ\s+nhật))*"
                            rf"\s+{re.escape(s_ent.label)}(?![A-Z0-9'])",
                            ctext_s,
                            re.IGNORECASE,
                        )
                        if m_tight_sol and m_tight_sol.group(0) in ctx.working_text:
                            solid_quote = m_tight_sol.group(0)
                        else:
                            solid_quote = select_clean_quote(
                                ctext_s,
                                list(s_ent.vertices),
                                ctx.working_text,
                                required_contiguous=[s_ent.label] if s_ent.label in ctext_s else None,
                                required_cues=s_cues,
                                closure_mode=closure_mode,
                            )
                    else:
                        solid_quote = select_clean_quote(ctext_s, list(s_ent.vertices), ctx.working_text, closure_mode=closure_mode)
                    if stype_code == "cube" and ctext_s in ctx.working_text:
                        solid_quote = ctext_s
                    solid_subtype = stype_code
                    solid_reg_bit = reg_bit
                    solid_info = {
                        "solid_id": "s1",
                        "solid_type": v5_stype,
                        "notation": s_ent.label,
                        "quote": solid_quote,
                        "_is_reg": bool(reg_bit or s_ent.is_regular_solid),
                    }
                    solids_list.append({
                        "solid_id": "s1",
                        "solid_type": v5_stype,
                        "notation": s_ent.label,
                        "quote": solid_quote,
                    })
                else:
                    rejected_ops.append({"op": "solid", "reason": f"UNGROUNDED_SOLID_VERTICES:{s_ent.label}"})
            else:
                rejected_ops.append({"op": "solid", "reason": f"INVALID_SOLID_ENTITY:{sref}"})
        else:
            rejected_ops.append({"op": "solid", "reason": f"OUT_OF_RANGE_SOLID_REF:{solid_raw}"})

    if not solids_list or solid_info is None:
        return None, {
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "grounding_status": "REJECTED_MISSING_OR_INVALID_SOLID",
            "reason_code": "MISSING_DIMENSION" if not rejected_ops else "SOURCE_OBJECT_MISMATCH",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": [],
            "rejected_ops": rejected_ops or [{"op": "solid", "reason": "NO_GROUNDED_SOLID"}],
        }

    # Check Local Parser vs SLM solid conflict
    if ctx.local_parser_payload and ctx.local_parser_payload.get("solids"):
        lp_solid = ctx.local_parser_payload["solids"][0]
        if lp_solid.get("notation") and lp_solid.get("notation") != solid_info["notation"]:
            return None, {
                "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                "grounding_status": "REJECTED_PARSER_SLM_CONFLICT",
                "reason_code": "PARSER_SLM_CONFLICT",
                "failure_taxonomy": "PARSER_SLM_CONFLICT",
                "accepted_ops": [],
                "rejected_ops": [{"op": "solid", "reason": f"CONFLICT_LOCAL={lp_solid.get('notation')}_SLM={solid_info['notation']}"}],
            }

    premises: list[dict[str, Any]] = []
    ctext_s = ctx.clauses[solid_raw[0]].text
    cs_low = ctext_s.lower()
    if solid_info["solid_type"] == "pyramid" and _detect_solid_subtype(cs_low)[1]:
        apex = solid_info["notation"].split(".", 1)[0]
        base = _solid_base_vertices(solid_info)
        premises.append({"kind": "regular_pyramid", "args": {"apex": apex, "base": base}, "quote": solid_quote, "solid_id": "s1"})
        accepted_ops.append({"kind": "regular_pyramid", "clause_id": solid_raw[0]})
        if use_v7 and "tứ diện đều" in cs_low and not _NEGATED_PREDICATE_RE.search(cs_low):
            c_q_tet = [q for q in ctx.quantities if solid_raw[0] in q.clause_ids and q.implied_unit == ""]
            has_non_edge_tet_metric = bool(_NON_EDGE_SOLID_METRIC_RE.search(cs_low))
            is_explicit_tet_edge = bool(
                len(c_q_tet) == 1
                and "cạnh" in cs_low
                and not has_non_edge_tet_metric
                and not re.search(r"\bcạnh\s+bằng\s+nhau\b", cs_low)
            )
            if is_explicit_tet_edge:
                side_val = c_q_tet[0].canon_expr
                premises.append({"kind": "regular_polygon", "args": {"vertices": base, "side": side_val}, "quote": ctext_s, "solid_id": "s1"})
                premises.append({"kind": "segment_length", "args": {"segment": [apex, base[0]], "value": side_val}, "quote": ctext_s, "solid_id": "s1"})
                accepted_ops.append({"kind": "tetrahedron_expansion", "clause_id": solid_raw[0]})
            else:
                premises.append({"kind": "regular_polygon", "args": {"vertices": base}, "quote": solid_quote, "solid_id": "s1"})
                premises.append({"kind": "equal_length", "args": {"segment_a": [apex, base[0]], "segment_b": [base[0], base[1]]}, "quote": solid_quote, "solid_id": "s1"})
                accepted_ops.append({"kind": "tetrahedron_unitless_expansion", "clause_id": solid_raw[0]})
    elif solid_info["solid_type"] == "prism" and "xiên" not in cs_low and re.search(
        r"lăng\s+trụ\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều|lăng\s+trụ\s+đứng|lập\s+phương|hộp\s+chữ\s+nhật",
        cs_low,
    ):
        left_s, right_s = solid_info["notation"].split(".", 1)
        b_verts = re.findall(r"[A-Z][0-9]*'*", left_s)
        t_verts = re.findall(r"[A-Z][0-9]*'*", right_s)
        premises.append({"kind": "right_prism", "args": {"base": b_verts, "top": t_verts}, "quote": solid_quote, "solid_id": "s1"})
        accepted_ops.append({"kind": "right_prism", "clause_id": solid_raw[0]})
        if solid_subtype == "box" or "hộp chữ nhật" in cs_low:
            premises.append({"kind": "rectangle", "args": {"vertices": b_verts}, "quote": solid_quote, "solid_id": "s1"})
            accepted_ops.append({"kind": "rectangle", "clause_id": solid_raw[0]})
        if solid_subtype == "cube" or "lập phương" in cs_low:
            # Find side length quantity in solid clause ONLY when the clause actually specifies a cube edge ("cạnh"),
            # NEVER when the sole quantity belongs to a space/face diagonal ("đường chéo"), area, volume, or radius!
            c_q = [q for q in ctx.quantities if solid_raw[0] in q.clause_ids and q.implied_unit == ""]
            has_non_edge_cube_metric = bool(_NON_EDGE_SOLID_METRIC_RE.search(cs_low))
            has_explicit_named_cube_seg = bool(
                resolve_p2_closure_enabled()
                and re.search(r"\b[A-Z][0-9']*'?[A-Z][0-9']*'?\s*=", ctext_s)
            )
            if (
                len(c_q) == 1
                and "cạnh" in cs_low
                and not has_non_edge_cube_metric
                and not has_explicit_named_cube_seg
                and not _NEGATED_PREDICATE_RE.search(cs_low)
            ):
                side_val = c_q[0].canon_expr
                premises.append({"kind": "regular_polygon", "args": {"vertices": b_verts, "side": side_val}, "quote": ctext_s, "solid_id": "s1"})
                premises.append({"kind": "segment_length", "args": {"segment": [b_verts[0], t_verts[0]], "value": side_val}, "quote": ctext_s, "solid_id": "s1"})
                accepted_ops.append({"kind": "cube_expansion", "clause_id": solid_raw[0]})
            elif not _NEGATED_PREDICATE_RE.search(cs_low):
                premises.append({"kind": "regular_polygon", "args": {"vertices": b_verts}, "quote": solid_quote, "solid_id": "s1"})
                premises.append({"kind": "equal_length", "args": {"segment_a": [b_verts[0], t_verts[0]], "segment_b": [b_verts[0], b_verts[1]]}, "quote": solid_quote, "solid_id": "s1"})
                accepted_ops.append({"kind": "cube_unitless_expansion", "clause_id": solid_raw[0]})

    # 2. Expand relations deterministically (shape predicates before polygon-center relations)
    lp_lengths = _local_parser_segment_lengths(ctx.local_parser_payload)
    ordered_rels = sorted(
        (r for r in (raw_slm_json.get("r") or ()) if isinstance(r, dict)),
        key=lambda r: 1 if r.get("p") == "cent" else 0,
    )
    for rel in ordered_rels:
        expanded, err = _expand_compact_relation(
            rel,
            ctx,
            solid_info,
            closure_mode=closure_mode,
            prior_premises=premises,
        )
        if err is not None:
            rejected_ops.append({"op": str(rel.get("p") or "unknown"), "reason": err})
            if err.startswith("AMBIGUOUS_REFERENCE"):
                return None, {
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "grounding_status": "REJECTED_AMBIGUOUS_REFERENCE",
                    "reason_code": "AMBIGUOUS_REFERENCE",
                    "failure_taxonomy": "AMBIGUOUS_REFERENCE",
                    "accepted_ops": accepted_ops,
                    "rejected_ops": rejected_ops,
                }
            if err.startswith("NEGATED_PREDICATE_CLAUSE"):
                return None, {
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "grounding_status": "REJECTED_NEGATED_FACT",
                    "reason_code": "INCONSISTENT_FACTS",
                    "failure_taxonomy": "GROUNDING_REJECTED",
                    "accepted_ops": accepted_ops,
                    "rejected_ops": rejected_ops,
                }
            if err.startswith(("OUT_OF_RANGE_", "UNGROUNDED_")):
                return None, {
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "grounding_status": "REJECTED_UNGROUNDED_TOKEN",
                    "reason_code": "UNGROUNDED_VALUE",
                    "failure_taxonomy": "GROUNDING_REJECTED",
                    "accepted_ops": accepted_ops,
                    "rejected_ops": rejected_ops,
                }
            continue
        for prem in expanded:
            if prem["kind"] == "segment_length":
                seg_fs = frozenset(prem["args"]["segment"])
                slm_norm_val = _normalize_scalar_str(str(prem["args"]["value"]))
                if seg_fs in lp_lengths and lp_lengths[seg_fs] != slm_norm_val:
                    return None, {
                        "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                        "grounding_status": "REJECTED_PARSER_SLM_CONFLICT",
                        "reason_code": "PARSER_SLM_CONFLICT",
                        "failure_taxonomy": "PARSER_SLM_CONFLICT",
                        "accepted_ops": accepted_ops,
                        "rejected_ops": [*rejected_ops, {"op": "segment_length", "reason": f"CONFLICT_LOCAL={lp_lengths[seg_fs]}_SLM={slm_norm_val}"}],
                    }
            if not any(ep["kind"] == prem["kind"] and ep["args"] == prem["args"] for ep in premises):
                premises.append(prem)
                accepted_ops.append({"kind": prem["kind"], "clause_id": rel.get("c")})

    # Pairwise 3-pair closure (`v9`): if an explicit unnegated/unconditional pairwise-perp clause yielded >= 2 pairs, close the 3rd pair deterministically.
    if use_v9:
        for cl_pp in ctx.clauses:
            if sentence_has_unsafe_polarity_or_role(cl_pp.text)[0]:
                continue
            m_pp3 = re.search(
                r"(?<![A-Za-zÀ-Ỹà-ỹ])([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*,\s*([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*(?:,\s*|\s+và\s+)([A-Z][0-9]*'?[A-Z][0-9']*'?)\s+(?:đôi\s+một\s+vuông\s+góc(?:\s+với\s+nhau)?|vuông\s+góc\s+(?:với\s+nhau\s+)?từng\s+đôi(?:\s+một)?)",
                cl_pp.text,
                re.IGNORECASE | re.UNICODE,
            )
            if not m_pp3:
                continue
            segs3 = [re.findall(r"[A-Z][0-9]*'?", m_pp3.group(i)) for i in (1, 2, 3)]
            if not all(len(s) == 2 for s in segs3) or len({frozenset(s) for s in segs3}) != 3:
                continue
            existing_pp = {
                frozenset((frozenset(ep["args"]["line1"]), frozenset(ep["args"]["line2"])))
                for ep in premises
                if ep.get("kind") == "perpendicular_lines"
            }
            all_3_pairs = [(segs3[0], segs3[1]), (segs3[0], segs3[2]), (segs3[1], segs3[2])]
            hit_n = sum(
                1 for la, lb in all_3_pairs
                if frozenset((frozenset(la), frozenset(lb))) in existing_pp
            )
            if hit_n >= 2 and hit_n < 3:
                for la, lb in all_3_pairs:
                    pk = frozenset((frozenset(la), frozenset(lb)))
                    if pk not in existing_pp:
                        q_pp = _select_source_gate_quote(
                            cl_pp.text,
                            [*la, *lb],
                            ctx.working_text,
                            "perpendicular_lines",
                            required_contiguous=["".join(la), "".join(lb)],
                            required_cues=("vuông góc", "⊥"),
                            closure_mode=closure_mode,
                        )
                        premises.append({"kind": "perpendicular_lines", "args": {"line1": la, "line2": lb}, "quote": q_pp, "solid_id": solid_info["solid_id"]})
                        accepted_ops.append({"kind": "perpendicular_lines", "clause_id": cl_pp.clause_id})

    # Phase 3 deterministic regression guards (`AxoV10` failure classes & edge recovery; P3-gated)
    if resolve_p3_expansion_enabled() and solid_info is not None:
        sid_g = solid_info["solid_id"]
        solid_base_g = _solid_base_vertices(solid_info)
        solid_base_set = set(solid_base_g)
        solid_top_set: set[str] = set()
        if solid_info.get("solid_type") in ("prism", "cube", "rectangular_box") and "." in str(solid_info.get("notation") or ""):
            _, _top_part = str(solid_info["notation"]).split(".", 1)
            solid_top_set = set(re.findall(r"[A-Z][0-9]*'*", _top_part))

        repaired_prems: list[dict[str, Any]] = []
        for p in premises:
            if p.get("kind") == "face_perpendicular_base":
                pargs = dict(p.get("args") or {})
                f_pts = [str(x).strip() for x in (pargs.get("face") or [])]
                b_pts = [str(x).strip() for x in (pargs.get("base") or [])]
                if solid_base_set and solid_top_set and (
                    (set(f_pts) == solid_base_set and set(b_pts) == solid_top_set)
                    or (set(f_pts) == solid_top_set and set(b_pts) == solid_base_set)
                ):
                    rejected_ops.append({"op": "face_perpendicular_base", "reason": "PARALLEL_BASE_SELF_PERP_GUARD"})
                    continue
                if solid_base_set and set(f_pts) == solid_base_set and len(b_pts) >= 3 and set(b_pts) != solid_base_set:
                    p = {**p, "args": {**pargs, "face": b_pts, "base": f_pts}}
            repaired_prems.append(p)
        premises = repaired_prems

        if not any(p.get("kind") == "height" for p in premises):
            for cl_h in ctx.clauses:
                if _CONDITIONAL_MARKER_RE.search(cl_h.text) or _NEGATED_SPAN_RE.search(cl_h.text):
                    continue
                m_hc = re.search(
                    r"(?i:\bchiều\s+cao(?:\s+của\s+(?:hình|khối)\s+[^,.;!?=]+?)?(?:\s+(?:bằng|là))?\s*(?:=\s*)?)([^\s,.;!?]+)",
                    cl_h.text,
                )
                if not m_hc:
                    continue
                raw_hv = m_hc.group(1).strip().rstrip(".,;:")
                if re.match(r"^[A-Z][0-9]*'?[A-Z]", raw_hv):
                    continue
                ok_h, gval_h = is_value_grounded_in_clause(raw_hv, cl_h.text, allow_unit_default_a=True)
                if not ok_h:
                    continue
                if any(
                    (
                        p.get("kind") in ("perpendicular_line_plane", "altitude")
                        and (str(p.get("quote") or "") in cl_h.text or cl_h.text in str(p.get("quote") or ""))
                    )
                    or _normalize_scalar_str(str((p.get("args") or {}).get("value") or "")) == gval_h
                    for p in premises
                ):
                    continue
                premises.append(
                    {
                        "kind": "height",
                        "args": {"value": gval_h},
                        "quote": m_hc.group(0).strip().rstrip(".,;:"),
                        "solid_id": sid_g,
                    }
                )
                accepted_ops.append({"kind": "height", "clause_id": cl_h.clause_id})
                break

        existing_seg_keys = {
            frozenset(str(x).strip() for x in ((p.get("args") or {}).get("segment") or []))
            for p in premises
            if p.get("kind") == "segment_length"
        }
        all_pts_work = extract_geometry_points(ctx.working_text)
        for cl_d in ctx.clauses:
            if _CONDITIONAL_MARKER_RE.search(cl_d.text) or _NEGATED_SPAN_RE.search(cl_d.text):
                continue
            for m_diag in re.finditer(
                r"(?i:\bđường\s+chéo\s+(?P<seg>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*(?:=|bằng|là)\s*(?P<val>[^\s,.;!?]+))",
                cl_d.text,
            ):
                d_pts = re.findall(r"[A-Z][0-9]*'*", m_diag.group("seg"))
                if len(d_pts) != 2 or d_pts[0] == d_pts[1] or not all(pt in all_pts_work for pt in d_pts):
                    continue
                if frozenset(d_pts) in existing_seg_keys:
                    continue
                raw_dv = m_diag.group("val").strip().rstrip(".,;:")
                ok_d, gval_d = is_value_grounded_in_clause(raw_dv, cl_d.text, allow_unit_default_a=True)
                if ok_d:
                    premises.append(
                        {
                            "kind": "segment_length",
                            "args": {"segment": d_pts, "value": gval_d},
                            "quote": m_diag.group(0).strip().rstrip(".,;:"),
                            "solid_id": sid_g,
                        }
                    )
                    existing_seg_keys.add(frozenset(d_pts))
                    accepted_ops.append({"kind": "segment_length", "clause_id": cl_d.clause_id})

        if not rejected_ops and not raw_slm_json.get("u"):
            solid_pts = set(re.findall(r"[A-Z][0-9]*'*", str(solid_info.get("notation") or "")))
            for cl_s in ctx.clauses:
                if _CONDITIONAL_MARKER_RE.search(cl_s.text) or _NEGATED_SPAN_RE.search(cl_s.text):
                    continue
                if re.search(r"^\s*(?:tính|tìm|xác\s+định|hỏi)\b|\?\s*$", cl_s.text, re.IGNORECASE):
                    continue
                for m_se in re.finditer(
                    r"(?<![\w'./])(?P<seg>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*(?P<val>[^\s,.;!?]+)(?=$|[\s,.;!?])",
                    cl_s.text,
                ):
                    if re.search(r"/\s*$", cl_s.text[: m_se.start()]):
                        continue
                    s_pts = re.findall(r"[A-Z][0-9]*'*", m_se.group("seg"))
                    if (
                        len(s_pts) != 2
                        or s_pts[0] == s_pts[1]
                        or (solid_pts and not all(pt in solid_pts for pt in s_pts))
                        or frozenset(s_pts) in existing_seg_keys
                    ):
                        continue
                    if re.match(r"\s*[A-Z][0-9]*'?[A-Z][0-9]*'?", cl_s.text[m_se.end() :]):
                        continue
                    raw_sv = m_se.group("val").strip().rstrip(".,;:")
                    if any(ch in raw_sv for ch in ("°", "+", "-", "(", ")")) or re.search(r"[A-Z]", raw_sv):
                        continue
                    ok_sv, gval_sv = is_value_grounded_in_clause(raw_sv, cl_s.text, allow_unit_default_a=True)
                    if ok_sv:
                        premises.append(
                            {
                                "kind": "segment_length",
                                "args": {"segment": s_pts, "value": gval_sv},
                                "quote": m_se.group(0).strip().rstrip(".,;:"),
                                "solid_id": sid_g,
                            }
                        )
                        existing_seg_keys.add(frozenset(s_pts))
                        accepted_ops.append({"kind": "segment_length", "clause_id": cl_s.clause_id})

    # Reconcile verified Local Parser premises from normalized working text when full parse succeeded cleanly (`v7`)
    if allow_parser_reconcile and use_v7 and ctx.local_parser_status == LOCAL_PARSE_COMPLETE and ctx.local_parser_payload and not rejected_ops and not raw_slm_json.get("u"):
        lp_prems = [dict(p) for p in (ctx.local_parser_payload.get("premises") or ()) if isinstance(p, dict)]
        lp_keys = {_premise_dedup_key(p) for p in lp_prems}
        if lp_prems and not _CONDITIONAL_MARKER_RE.search(ctx.working_text) and not _NEGATED_SPAN_RE.search(ctx.working_text):
            parsed_lp_qtys: set[str] = set()
            for lp_p in lp_prems:
                largs = lp_p.get("args") or {}
                for qk in ("side", "value", "ratio", "distance"):
                    if largs.get(qk) is not None:
                        ev = _try_eval_qty(str(largs[qk]))
                        if ev is not None:
                            parsed_lp_qtys.add(ev)
            unconsumed_lp = any(
                (ev := _try_eval_qty(qm.group(1))) is not None and ev not in parsed_lp_qtys
                for qm in _TOKEN_QTY_RE.finditer(ctx.working_text)
            )
            if not unconsumed_lp:
                # Local Parser completely parsed every clause with 0 unconsumed quantities:
                # adopt its Source-Gate-aligned quotes for all parsed kinds, while preserving any
                # non-overlapping valid SLM premise kinds (e.g. right_angle/equal_length on compound face_perp clauses)
                # unless Local Parser already covers the entire clause set.
                lp_kinds = {str(p.get("kind") or "") for p in lp_prems}
                kept_extra: list[dict[str, Any]] = []
                seen_extra: set[tuple[Any, ...]] = set(lp_keys)
                for ep in premises:
                    ek = _premise_dedup_key(ep)
                    ekind = str(ep.get("kind") or "")
                    if ekind not in lp_kinds and ek not in seen_extra:
                        kept_extra.append(ep)
                        seen_extra.add(ek)
                premises = [*lp_prems, *kept_extra]
                accepted_ops = [{"kind": p.get("kind"), "clause_id": "parser_reconciled"} for p in lp_prems] + [
                    {"kind": p.get("kind"), "clause_id": "slm_preserved"} for p in kept_extra
                ]
            else:
                # Upgrade matching keys to Local Parser's Source-Gate-aligned quote and append any omitted premises
                lp_by_key = {_premise_dedup_key(p): p for p in lp_prems}
                premises = [lp_by_key.get(_premise_dedup_key(ep), ep) for ep in premises]
                existing_keys = {_premise_dedup_key(ep) for ep in premises}
                for lp_k, lp_p in lp_by_key.items():
                    if lp_k not in existing_keys:
                        premises.append(lp_p)
                        existing_keys.add(lp_k)
                        accepted_ops.append({"kind": lp_p.get("kind"), "clause_id": "parser_merged"})
        else:
            existing_keys = {_premise_dedup_key(ep) for ep in premises}
            for lp_p in lp_prems:
                if _premise_dedup_key(lp_p) not in existing_keys:
                    premises.append(lp_p)
                    existing_keys.add(_premise_dedup_key(lp_p))
                    accepted_ops.append({"kind": lp_p.get("kind"), "clause_id": "parser_merged"})

    # 3. Validate goals
    math_goals: list[dict[str, Any]] = []
    for idx, g in enumerate(raw_slm_json.get("g") or ()):
        if not isinstance(g, dict):
            continue
        mg, gerr = _convert_compact_goal(g, idx, ctx, solid_info)
        if gerr is not None:
            rejected_ops.append({"op": f"goal:{g.get('t')}", "reason": gerr})
            continue
        assert mg is not None
        math_goals.append(mg)
        accepted_ops.append({"kind": f"goal:{g.get('t')}", "clause_id": g.get("c")})

    # /11: a simulation-only source legitimately has no math goal (construct_object only); a goal the model emitted and
    # the validator rejected still refuses.
    sim_only = is_simulation_only_source(ctx)
    goal_rejected = any(str(r.get("op", "")).startswith("goal") for r in rejected_ops)
    if not math_goals and not (sim_only and not goal_rejected):
        return None, {
            "validator_version": val_ver,
            "grounding_status": "REJECTED_NO_GROUNDED_GOAL",
            "reason_code": "AMBIGUOUS_FACT" if rejected_ops else "MISSING_DIMENSION",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": accepted_ops,
            "rejected_ops": rejected_ops or [{"op": "goal", "reason": "NO_GROUNDED_GOAL"}],
        }

    expected_goals = count_expected_source_goals(ctx)
    mg_status = ("SIMULATION_ONLY" if sim_only and not math_goals
                 else classify_multi_goal_status(expected_goals, math_goals, unresolved_items))

    if use_v9 and expected_goals >= 2 and len(math_goals) < expected_goals:
        return None, {
            "validator_version": val_ver,
            "grounding_status": "INCOMPLETE_EXTRACTION_REFUSED",
            "reason_code": "REQUEST_NOT_ANSWERED",
            "failure_taxonomy": "MULTI_GOAL_INCOMPLETE",
            "multi_goal_status": mg_status,
            "expected_goal_count": expected_goals,
            "extracted_goal_count": len(math_goals),
            "accepted_ops": accepted_ops,
            "rejected_ops": rejected_ops or [{"op": "multi_goal", "reason": f"EXTRACTED_{len(math_goals)}_OF_{expected_goals}"}],
        }

    if rejected_ops:
        return None, {
            "validator_version": val_ver,
            "grounding_status": "REJECTED_INVALID_COMPACT_OP",
            "reason_code": "UNGROUNDED_VALUE",
            "failure_taxonomy": "GROUNDING_REJECTED",
            "accepted_ops": accepted_ops,
            "rejected_ops": rejected_ops,
        }

    # /11: the construct_object goal quotes the show request itself when the source has one (the Source Gate then reads
    # that clause as the request), exactly as rule 7b of the deterministic parser does; else the solid declaration.
    req = simulation_request_span(ctx.clauses, ctx.working_text)
    sim_quote = ctx.working_text[req[0]:req[1]] if req else solid_quote
    canon_payload: dict[str, Any] = {
        "schema_version": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "problem_text": ctx.working_text,
        "length_unit": _infer_length_unit(premises),
        "solids": solids_list,
        "premises": premises,
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [
            {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": sim_quote}
        ],
        "math_goals": math_goals,
    }
    return canon_payload, {
        "validator_version": val_ver,
        "grounding_status": "GROUNDED_AND_LOWERED",
        "reason_code": None,
        "failure_taxonomy": "NONE",
        "multi_goal_status": mg_status,
        "accepted_ops": accepted_ops,
        "rejected_ops": [],
    }


_PROMPT_SEG_PAIR_RE = re.compile(
    r"^(?:Ba|3)\s+(?:đoạn\s+thẳng|cạnh|tia)\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*,\s*([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*(?:,|và)\s*([A-Z][0-9']*'?[A-Z][0-9']*'?)\s+đôi\s+một\s+vuông\s+góc\s+tạo\s+thành\s+(?:(?:hình|khối)\s+)?tứ\s+diện\s+([A-Z0-9']+)(.*)$",
    re.IGNORECASE | re.UNICODE,
)
_PROMPT_PT_SPLIT_RE = re.compile(r"[A-Z][0-9']*'*")


def _rewrite_segments_create_tetrahedron(m: re.Match[str]) -> str:
    s1, s2, s3, tet, tail = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
    seg_sets = [set(_PROMPT_PT_SPLIT_RE.findall(s)) for s in (s1, s2, s3)]
    tet_verts = _PROMPT_PT_SPLIT_RE.findall(tet)
    shared = set.intersection(*seg_sets) if all(len(st) == 2 for st in seg_sets) else set()
    if len(tet_verts) == 4 and len(shared) == 1:
        apex = next(iter(shared))
        if apex in tet_verts:
            dotted = f"{apex}.{''.join(v for v in tet_verts if v != apex)}"
            return f"Cho hình chóp {dotted} có {s1}, {s2}, {s3} đôi một vuông góc{tail}"
    return f"Cho tứ diện {tet} có ba cạnh {s1}, {s2}, {s3} đôi một vuông góc{tail}"


def _prompt_clause_text(text: str) -> str:
    """Canonicalize phrasings for AxoV9 prompt ONLY (never alters ctx.working_text or Source Gate; guarded against unsafe polarity/role)."""
    unsafe_orig, _ = sentence_has_unsafe_polarity_or_role(text)
    if unsafe_orig:
        return text
    out = text
    if STANDALONE_SIM_CLAUSE_RE.match(out):
        if m_sim := _SIM_REQUEST_RE.match(out.strip()):
            if not (m_sim.group("rest") or "").strip():
                return "Vẽ hình."
    if m_lead := SIMULATION_LEAD_VERB_RE.match(out):
        tail = out[m_lead.end():]
        if _EMBEDDED_SOLID_HEAD_RE.match(tail):
            cleaned_tail = re.sub(r"^(?:(?:mô\s+hình|hình)\s+3D\s+của\s+)", "", tail, flags=re.IGNORECASE)
            out = f"Cho {cleaned_tail}"
    unsafe, _ = sentence_has_unsafe_polarity_or_role(out)
    if unsafe:
        return out
    out = re.sub(r"^(?:Đề\s+bài|Bài\s+toán)\s*:\s*(?:cho\s+)?", "Cho ", out, flags=re.IGNORECASE | re.UNICODE)
    out = re.sub(r"^(?:Yêu\s+cầu(?:\s+bài\s+toán)?|Nhiệm\s+vụ)\s*:\s*", "", out, flags=re.IGNORECASE | re.UNICODE)
    out = re.sub(r"vuông\s+góc\s+(?:với\s+nhau\s+)?từng\s+đôi(?:\s+một)?", "đôi một vuông góc", out, flags=re.IGNORECASE | re.UNICODE)
    out = re.sub(r"\bđôi\s+một\s+vuông\s+góc\s+với\s+nhau\b", "đôi một vuông góc", out, flags=re.IGNORECASE | re.UNICODE)
    out = re.sub(r"^(?:Trong\s+không\s+gian\s*,\s*)?(?:cho\s+)?tứ\s+diện\b", "Cho tứ diện", out, flags=re.IGNORECASE | re.UNICODE)
    out = _PROMPT_SEG_PAIR_RE.sub(_rewrite_segments_create_tetrahedron, out)
    out = re.sub(
        r"^(?:Cho\s+)?khối\s+(chóp|lăng\s+trụ(?:\s+đứng)?)\s+([A-Z0-9'.]+)\s+với\s+đáy\b",
        r"Cho hình \1 \2 có đáy",
        out,
        flags=re.IGNORECASE | re.UNICODE,
    )
    out = re.sub(r"^(?:hình|khối)\s+(chóp|lăng\s+trụ|hộp|lập\s+phương)\b", r"Cho hình \1", out, flags=re.IGNORECASE | re.UNICODE)
    return out


def _build_compact_clause_messages(
    ctx: CompactClauseContext,
    *,
    clause_subset: list[IndexedClause] | None = None,
    include_sim_carrier: bool = False,
    wire_format: str = "v9_dict",
) -> list[dict[str, str]]:
    """Build static-prefix-cacheable prompt with typed symbol tables and worked JSON examples."""
    target_clauses = clause_subset if clause_subset is not None else ctx.clauses
    clause_lines = [f"[{c.clause_id}] {_prompt_clause_text(c.text)}" for c in target_clauses]
    all_solids = [e for e in ctx.entities if e.kind == "solid"]
    if include_sim_carrier and clause_subset is None and len(all_solids) == 1:
        se = all_solids[0]
        carrier_cid = len(ctx.clauses)
        kind_vn = (
            "tứ diện"
            if se.solid_subtype == "pyr" and len(se.vertices) == 4
            else ("lăng trụ" if se.solid_subtype == "pri" else "chóp")
        )
        clause_lines.append(f"[{carrier_cid}] Tính thể tích khối {kind_vn} {se.label}.")
    clause_block = "\n".join(clause_lines)

    def _lbls(kind: str) -> str:
        vals = [e.label for e in ctx.entities if e.kind == kind]
        return ", ".join(vals) if vals else "none"

    qty_vals = ", ".join(q.raw_token for q in ctx.quantities) or "none"
    if wire_format == "compact_tuple_v10":
        system_prompt = (
            "/no_think\n"
            "Trích xuất hình học không gian tiếng Việt thành 1 dòng JSON tuple:\n"
            "{\"s\":[cid,stype,solid,reg],\"r\":[[cid,p,...]],\"g\":[[cid,t,...]],\"u\":[[cid,k]]}\n"
            "- s: [cid,\"pyr\"|\"pri\"|\"cube\"|\"box\",solid,0|1]\n"
            "- r: [cid,\"reg_poly\"|\"rhom\",a,q?] | [cid,\"rect\"|\"para\",a] | "
            "[cid,\"right_tri\"|\"right_iso_tri\"|\"iso_tri\"|\"mid\"|\"cent\",a,pt] | "
            "[cid,\"perp_lp\"|\"perp_ll\"|\"face_perp\"|\"eq_len\",a,b] | [cid,\"trap\"|\"iso_trap\",a,b?] | "
            "[cid,\"len\"|\"height\"|\"area\"|\"vol\",a,q] | [cid,\"div\"|\"ang_vtx\",a,pt,q] | "
            "[cid,\"proj\"|\"alt\"|\"inter_ll\"|\"inter_lp\",a,b,pt] | [cid,\"ang_lp\"|\"ang_pp\"|\"ang_ll\"|\"dihed\"|\"ratio\",a,b,q]\n"
            "- g: [cid,\"vol\",tgt] | [cid,\"len\"|\"area\",a] | "
            "[cid,\"dist_pt_plane\"|\"dist_pt_line\"|\"dist_line_line\"|\"ang_lp\"|\"ang_pp\"|\"ang_ll\"|\"lratio\"|\"aratio\",a,b]\n"
            "- u: [cid,\"ambig\"|\"missing\"|\"contra\"|\"unsup\"] khi mơ hồ, thiếu số đo, phủ định hoặc ngoài phạm vi.\n"
            "- Trích xuất ĐỦ MỌI giả thiết và MỌI câu hỏi; giữ đúng nhãn đề.\n"
            "Ví dụ 1:\n"
            "[0] Cho hình chóp P.UVW có đáy UVW là tam giác vuông tại V, UV=a, VW=2a.\n"
            "[1] PU vuông góc với đáy (UVW) và góc giữa PV và (UVW) bằng 45°.\n"
            "[2] Tính khoảng cách từ U đến (PVW).\n"
            "-> {\"s\":[0,\"pyr\",\"P.UVW\",0],\"r\":[[0,\"right_tri\",\"UVW\",\"V\"],[0,\"len\",\"UV\",\"a\"],[0,\"len\",\"VW\",\"2a\"],[1,\"perp_lp\",\"PU\",\"UVW\"],[1,\"ang_lp\",\"PV\",\"UVW\",\"45°\"]],\"g\":[[2,\"dist_pt_plane\",\"U\",\"PVW\"]],\"u\":[]}\n"
            "Ví dụ 2:\n"
            "[0] Cho lăng trụ đứng XYZ.X'Y'Z' có đáy XYZ là tam giác đều cạnh 2a, XX'=2a.\n"
            "[1] Gọi M là trung điểm XZ, mặt bên XYY'X' là hình vuông và vuông góc với đáy XYZ, góc giữa (X'YZ) và (XYZ) bằng 60°.\n"
            "[2] Tính thể tích khối lăng trụ XYZ.X'Y'Z'.\n"
            "-> {\"s\":[0,\"pri\",\"XYZ.X'Y'Z'\",1],\"r\":[[0,\"reg_poly\",\"XYZ\",\"2a\"],[0,\"len\",\"XX'\",\"2a\"],[1,\"mid\",\"XZ\",\"M\"],[1,\"reg_poly\",\"XYY'X'\"],[1,\"face_perp\",\"XYY'X'\",\"XYZ\"],[1,\"ang_pp\",\"X'YZ\",\"XYZ\",\"60°\"]],\"g\":[[2,\"vol\",\"XYZ.X'Y'Z'\"]],\"u\":[]}"
        )
    else:
        system_prompt = (
            "/no_think\n"
            "Trích xuất bài toán hình học không gian tiếng Việt thành đúng 1 dòng JSON:\n"
            "{\"s\":[cid,stype,solid,reg],\"r\":[...],\"g\":[...],\"u\":[]}\n"
            "Quy tắc:\n"
            "- s: [cid, \"pyr\"|\"pri\"|\"cube\"|\"box\", solid, 0|1].\n"
            "- r: trích xuất MỌI giả thiết theo từng mệnh đề c=0,1,2... (KHÔNG bỏ sót dữ kiện):\n"
            "  * Hình đáy/mặt: reg_poly(a,q?), rhom(a,q?), rect(a), para(a), right_tri(a,pt), right_iso_tri(a,pt), iso_tri(a,pt)\n"
            "  * Vuông góc/điểm/chiếu: perp_lp(a,b), perp_ll(a,b), face_perp(a,b), mid(pt,a), cent(pt,a), proj(pt,a,b), div(pt,a,q)\n"
            "  * Độ dài/góc: len(a,q), eq_len(a,b), height(a,q), ang_lp(a,b,q), ang_pp(a,b,q), ang_ll(a,b,q), ang_vtx(a,pt,q), area(a,q)\n"
            "- g: trích xuất MỌI câu hỏi: vol(tgt), dist_pt_plane(a,b), dist_pt_line(a,b), dist_line_line(a,b), len(a), ang_lp(a,b), ang_pp(a,b), ang_ll(a,b), area(a)\n"
            "- u: chỉ dùng [{\"c\":cid,\"k\":\"ambig|missing|contra|unsup\"}] nếu mệnh đề mơ hồ ('cạnh bên' trên chóp thường), thiếu kích thước, phủ định ('không vuông góc'), hoặc mặt cầu/nón/trụ.\n"
            "- BẮT BUỘC dùng đúng tên hình/điểm/số của đề hiện tại.\n\n"
            "Ví dụ 1:\n"
            "[0] Cho hình chóp P.UVW có đáy UVW là tam giác vuông tại V, UV=a, VW=2a.\n"
            "[1] PU vuông góc với đáy (UVW) và góc giữa PV và (UVW) bằng 45°.\n"
            "[2] Tính khoảng cách từ U đến (PVW).\n"
            "-> {\"s\":[0,\"pyr\",\"P.UVW\",0],\"r\":[{\"c\":0,\"p\":\"right_tri\",\"a\":\"UVW\",\"pt\":\"V\"},{\"c\":0,\"p\":\"len\",\"a\":\"UV\",\"q\":\"a\"},{\"c\":0,\"p\":\"len\",\"a\":\"VW\",\"q\":\"2a\"},{\"c\":1,\"p\":\"perp_lp\",\"a\":\"PU\",\"b\":\"UVW\"},{\"c\":1,\"p\":\"ang_lp\",\"a\":\"PV\",\"b\":\"UVW\",\"q\":\"45°\"}],\"g\":[{\"c\":2,\"t\":\"dist_pt_plane\",\"a\":\"U\",\"b\":\"PVW\"}],\"u\":[]}\n\n"
            "Ví dụ 2:\n"
            "[0] Cho lăng trụ đứng XYZ.X'Y'Z' có đáy XYZ là tam giác đều cạnh 2a, XX'=2a.\n"
            "[1] Gọi M là trung điểm XZ, mặt bên XYY'X' là hình vuông và vuông góc với đáy XYZ, góc giữa (X'YZ) và (XYZ) bằng 60°.\n"
            "[2] Tính thể tích khối lăng trụ XYZ.X'Y'Z'.\n"
            "-> {\"s\":[0,\"pri\",\"XYZ.X'Y'Z'\",1],\"r\":[{\"c\":0,\"p\":\"reg_poly\",\"a\":\"XYZ\",\"q\":\"2a\"},{\"c\":0,\"p\":\"len\",\"a\":\"XX'\",\"q\":\"2a\"},{\"c\":1,\"p\":\"mid\",\"pt\":\"M\",\"a\":\"XZ\"},{\"c\":1,\"p\":\"reg_poly\",\"a\":\"XYY'X'\"},{\"c\":1,\"p\":\"face_perp\",\"a\":\"XYY'X'\",\"b\":\"XYZ\"},{\"c\":1,\"p\":\"ang_pp\",\"a\":\"X'YZ\",\"b\":\"XYZ\",\"q\":\"60°\"}],\"g\":[{\"c\":2,\"t\":\"vol\",\"tgt\":\"XYZ.X'Y'Z'\"}],\"u\":[]}"
        )
    user_prompt = (
        f"Mệnh đề cần trích xuất:\n{clause_block}\n"
        f"Solids: {_lbls('solid')} | Planes: {_lbls('poly')} | Segs: {_lbls('seg')} | Pts: {_lbls('point')} | Qtys: {qty_vals}\n"
        "JSON:"
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]


def _build_compact_tuple_v10_messages(
    ctx: CompactClauseContext,
    *,
    clause_subset: list[IndexedClause] | None = None,
    include_sim_carrier: bool = False,
) -> list[dict[str, str]]:
    """Build compact_tuple_v10 prompt with reduced system prompt token footprint."""
    return _build_compact_clause_messages(
        ctx,
        clause_subset=clause_subset,
        include_sim_carrier=include_sim_carrier,
        wire_format="compact_tuple_v10",
    )


def compute_local_slm_capability_identity() -> dict[str, str]:
    return {
        "registry_version": registry.REGISTRY_VERSION,
        "planner_version": planner.PLANNER_VERSION,
        "engine_version": engine.ENGINE_VERSION,
        "typed_fact_next": TYPED_FACT_NEXT_V2_SCHEMA_VERSION,
        "adapter_version": ADAPTER_V4_VERSION,
        "envelope_version": ROUTE_D_SIMULATION_V4_SCHEMA_VERSION,
    }


DEFAULT_V9_SLM_MAX_TOKENS = 256
SUPPORTED_GRAMMAR_MODES = ("gbnf", "retry_on_invalid")
_V9_INFLIGHT_LOCK = threading.Lock()
_V9_INFLIGHT_EVENTS: dict[str, threading.Event] = {}

RECOVERY_MIN_REMAINING_DEADLINE_S = 2.0
RETRYABLE_RECOVERY_FAILURE_TAXONOMIES: frozenset[str] = frozenset({
    "GROUNDING_REJECTED",
    "SCHEMA_VALIDATION_FAILED",
    "SCHEMA_VALIDATION_ERROR",
    "JSON_PARSE_FAILED",
    "EMPTY_PAYLOAD",
    "LOCAL_SLM_OUTPUT_TRUNCATED",
    "STRUCTURED_FORMAT_FAILURE",
    "SOURCE_GATE_REJECTED",
    "MISSING_RELATION_EXTRACTION",
})
RETRYABLE_RECOVERY_SOURCE_GATE_CODES: frozenset[str] = frozenset({
    "QUOTE_NOT_IN_SOURCE",
    "SOURCE_PREMISE_UNREAD",
    "SOURCE_OBJECT_MISMATCH",
    "ROLE_NOT_IN_QUOTE",
    "UNGROUNDED_VALUE",
    "PREDICATE_NOT_IN_QUOTE",
    "PLANE_NOT_IN_QUOTE",
    "OBJECT_NOT_IN_QUOTE",
})
NON_RETRYABLE_RECOVERY_CODES: frozenset[str] = frozenset({
    "OUT_OF_SCOPE",
    "AMBIGUOUS_FACT",
    "MISSING_DIMENSION",
    "CONDITIONAL_CLAUSE",
    "INCONSISTENT_FACTS",
    "DEGENERATE_SOLID",
    "NON_POSITIVE_LENGTH",
    "COLLINEAR_POINTS",
    "NON_COPLANAR_POINTS",
    "PARALLEL_NO_INTERSECTION",
    "PLANE_DOES_NOT_CUT",
    "NO_CIRCUMSCRIBED_SPHERE",
    "NO_INSCRIBED_SPHERE",
    "NEGATED_CLAUSE",
    "GOAL_CLAUSE_NOT_PREMISE",
    "QUESTION_CLAUSE_NOT_PREMISE",
    "PROMPT_INJECTION_REJECTED",
    "TYPO_REQUIRES_CONFIRMATION",
    "AMBIGUOUS_DISPLAY_METRIC",
})
NON_RETRYABLE_RUNTIME_CODES: frozenset[str] = frozenset({
    "LOCAL_SLM_CIRCUIT_OPEN",
    "LOCAL_SLM_TIMEOUT",
    "LOCAL_SLM_QUEUE_FULL",
    "MODEL_CHECKSUM_MISMATCH",
    "INVALID_LOCAL_SLM_MODEL",
})


def _run_source_gate_precheck(canon_payload: dict[str, Any]) -> str | None:
    """Read-only bridge + planner + Source Gate check returning refusal code or None."""
    from app.simulation.geometry_functions import TuChoi
    from app.simulation.geometry_functions.planner import lap_ke_hoach
    from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

    try:
        wire = to_wire_typed_fact_next_v2(canon_payload)
        b = bridge_v2(wire)
        k = lap_ke_hoach(b["facts"], b["bridge"]["problem_text"])
        calls = registry.doc_ke_hoach({"calls": k.calls})
        doc = tuple(q for g in (*k.goals, *k.negated) if g.get("call") for q in g["call"]["source"]["quotes"])
        registry.kiem_nguon(
            calls,
            b["bridge"]["problem_text"],
            tuple(k.auxiliary),
            doc,
            output_policies=b["bridge"].get("output_policies"),
        )
        return None
    except TuChoi as exc:
        return str(exc.code or "")
    except Exception:
        return None


def _classify_recovery_trigger(
    *,
    primary_exc: LocalSlmRuntimeError | None,
    canon_payload: dict[str, Any] | None,
    val_diag: dict[str, Any],
    raw_merged: dict[str, Any] | None,
    recovery_mode: str,
) -> str | None:
    """Strictly classify whether a primary extraction outcome is eligible for bounded recovery."""
    if primary_exc is not None:
        if primary_exc.reason_code in NON_RETRYABLE_RUNTIME_CODES:
            return None
        if primary_exc.output_truncated or primary_exc.finish_reason.lower() == "length":
            return "LOCAL_SLM_OUTPUT_TRUNCATED"
        if primary_exc.reason_code == "LOCAL_SLM_RESPONSE_INVALID":
            return "STRUCTURED_FORMAT_FAILURE"
        return None

    if canon_payload is None:
        if val_diag.get("grounding_status") == "REFUSED_UNRESOLVABLE":
            return None
        rc = str(val_diag.get("reason_code") or "").strip()
        ft = str(val_diag.get("failure_taxonomy") or "").strip()
        if rc in NON_RETRYABLE_RECOVERY_CODES or ft in NON_RETRYABLE_RECOVERY_CODES:
            return None
        if isinstance(raw_merged, dict) and raw_merged.get("u"):
            return None
        if ft in RETRYABLE_RECOVERY_FAILURE_TAXONOMIES:
            return ft
        return None

    if recovery_mode != "off":
        sg_code = _run_source_gate_precheck(canon_payload)
        if sg_code is not None:
            if sg_code in NON_RETRYABLE_RECOVERY_CODES:
                return None
            if sg_code in RETRYABLE_RECOVERY_SOURCE_GATE_CODES:
                return f"SOURCE_GATE:{sg_code}"
    return None


def _compact_grounding_policy_version(
    use_verified_normalizer: bool,
    *,
    closure_mode: str = DEFAULT_CLOSURE_MODE,
    normalizer_version: str = "v2",
    grammar_mode: str = "gbnf",
    allow_parser_reconcile: bool = True,
    wire_format: str = "v9_dict",
    recovery_mode: str = "off",
) -> str:
    if not use_verified_normalizer:
        norm_id = "none"
    elif normalizer_version == "v1":
        norm_id = SLM_VERIFIED_NORMALIZER_V1_VERSION
    elif normalizer_version == "v3":
        norm_id = SLM_VERIFIED_NORMALIZER_V3_VERSION
    elif normalizer_version == "v4":
        norm_id = SLM_VERIFIED_NORMALIZER_V4_VERSION
    else:
        norm_id = SLM_VERIFIED_NORMALIZER_VERSION
    val_ver = SLM_GROUNDING_VALIDATOR_V9_VERSION if closure_mode == V9_CLOSURE_MODE else SLM_GROUNDING_VALIDATOR_VERSION
    suffix = f"|gm={grammar_mode}" if closure_mode == V9_CLOSURE_MODE and grammar_mode != "gbnf" else ""
    if not allow_parser_reconcile:
        suffix += "|apr=0"
    if resolve_p2_closure_enabled():
        suffix += "|p2c=1"
    if resolve_p3_expansion_enabled():
        suffix += "|p3e=1"
    if wire_format == "compact_tuple_v10":
        suffix += "|wf=compact_tuple_v10"
    elif wire_format == "compact_clause_refs_v2":
        suffix += "|wf=compact_clause_refs_v2"
    if recovery_mode and recovery_mode != "off":
        suffix += f"|rec={recovery_mode}"
    return f"{val_ver}|norm={norm_id}|closure={closure_mode}{suffix}"


def run_local_slm_extraction(
    problem_text: str,
    *,
    model_key: str | None = None,
    strategy: str | None = None,
    runtime: LocalSlmRuntime | None = None,
    allow_download: bool = False,
    threads: int | None = None,
    max_tokens: int | None = None,
    use_verified_normalizer: bool | None = None,
    closure_mode: str | None = None,
    normalizer_version: str | None = None,
    grammar_mode: str | None = None,
    use_cache: bool = True,
    cache_prompt: bool = True,
    capture_debug_raw: bool = False,
    allow_parser_reconcile: bool = True,
    split_dense_clauses: bool | None = None,
    timeout_s: float | None = None,
    deadline_monotonic: float | None = None,
    precomputed_norm: VerifiedNormalizationResult | None = None,
    precomputed_local_res: LocalParseResult | None = None,
    wire_format: str | None = None,
    recovery_mode: str | None = None,
) -> LocalSlmExtractionResult:
    """Run local SLM semantic extraction + deterministic source grounding."""
    norm_raw = normalize_problem_text(problem_text or "")
    eff_strategy = resolve_local_slm_strategy(strategy)
    spec = resolve_local_slm_model_spec(model_key)
    eff_wire_format = resolve_local_slm_wire_format(wire_format, model_key=spec.model_key)
    eff_recovery_mode = resolve_local_slm_recovery_mode(recovery_mode)
    eff_closure = str(closure_mode or DEFAULT_CLOSURE_MODE).strip().lower()
    if eff_closure not in SUPPORTED_CLOSURE_MODES:
        eff_closure = DEFAULT_CLOSURE_MODE
    is_v9_mode = eff_closure == V9_CLOSURE_MODE
    eff_grammar_mode = str(grammar_mode or "gbnf").strip().lower()
    if eff_grammar_mode not in SUPPORTED_GRAMMAR_MODES:
        eff_grammar_mode = "gbnf"
    eff_env_ver = SLM_GROUNDING_ENVELOPE_V9_VERSION if is_v9_mode else SLM_GROUNDING_ENVELOPE_VERSION
    eff_val_ver = SLM_GROUNDING_VALIDATOR_V9_VERSION if is_v9_mode else SLM_GROUNDING_VALIDATOR_VERSION
    eff_norm_ver = str(normalizer_version or ("v4" if is_v9_mode else ("v1" if eff_closure == "v6" else "v2"))).strip().lower()
    eff_use_norm = (
        (eff_strategy in ("compact_clause", "compact_clause_per_clause"))
        if use_verified_normalizer is None
        else bool(use_verified_normalizer)
    )

    t_prep0 = time.perf_counter()
    inj = detect_prompt_injection(problem_text or "")
    if inj is not None:
        return LocalSlmExtractionResult(
            ok=False,
            strategy=eff_strategy,
            model_key=spec.model_key,
            model_sha256=spec.sha256,
            norm_text=norm_raw,
            wire_payload=None,
            canonical_payload=None,
            reason_code="UNGROUNDED_VALUE",
            reason_detail=f"Rejected adversarial instruction pattern: {inj!r}",
            failure_taxonomy="PROMPT_INJECTION_REJECTED",
            grounding_envelope={
                "envelope_version": SLM_GROUNDING_ENVELOPE_VERSION,
                "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                "strategy": eff_strategy,
                "model_key": spec.model_key,
                "model_sha256": spec.sha256,
                "slm_invoked": False,
                "grounding_status": "REJECTED_PROMPT_INJECTION",
                "failure_taxonomy": "PROMPT_INJECTION_REJECTED",
            },
            stage_timings_ms={"preprocessing_ms": round((time.perf_counter() - t_prep0) * 1000.0, 3)},
        )

    # Phase B2 (/12): reject A3 visualization-metric ambiguity before invoking SLM; project diacritic-free text 1-1
    comp_analysis = analyze_compositional_geometry(norm_raw)
    if comp_analysis.ambiguous_visualization_clauses:
        prep_ms = round((time.perf_counter() - t_prep0) * 1000.0, 3)
        amb_reasons = [c.ambiguity_reason for c in comp_analysis.ambiguous_visualization_clauses if c.ambiguity_reason]
        return LocalSlmExtractionResult(
            ok=False,
            strategy=eff_strategy,
            model_key=spec.model_key,
            model_sha256=spec.sha256,
            norm_text=norm_raw,
            wire_payload=None,
            canonical_payload=None,
            reason_code="AMBIGUOUS_FACT",
            reason_detail=f"Refused A3 ambiguous display-metric wording without explicit query/construction target: {amb_reasons}",
            failure_taxonomy="AMBIGUOUS_DISPLAY_METRIC",
            grounding_envelope={
                "envelope_version": eff_env_ver,
                "validator_version": eff_val_ver,
                "strategy": eff_strategy,
                "closure_mode": eff_closure,
                "model_key": spec.model_key,
                "model_sha256": spec.sha256,
                "slm_invoked": False,
                "grounding_status": "REJECTED_AMBIGUOUS_DISPLAY_METRIC",
                "failure_taxonomy": "AMBIGUOUS_DISPLAY_METRIC",
            },
            stage_timings_ms={"preprocessing_ms": prep_ms},
        )

    # Phase C: span-audited Verified Normalization (only when enabled)
    norm_res: VerifiedNormalizationResult | None = None
    norm_input = normalize_problem_text(comp_analysis.mapped.normalized_text) if comp_analysis.mapped.diacritic_projected else norm_raw
    working_text = norm_input
    t_norm0 = time.perf_counter()
    if eff_use_norm:
        if (
            precomputed_norm is not None
            and not comp_analysis.mapped.diacritic_projected
            and precomputed_norm.canonical_text == norm_input
        ):
            norm_res = precomputed_norm
        else:
            norm_res = normalize_for_slm_grounding(norm_input, normalizer_version=eff_norm_ver)
        working_text = norm_res.canonical_text
        if norm_res.typo_detected:
            prep_ms = round((time.perf_counter() - t_prep0) * 1000.0, 3)
            norm_ms = round((time.perf_counter() - t_norm0) * 1000.0, 3)
            return LocalSlmExtractionResult(
                ok=False,
                strategy=eff_strategy,
                model_key=spec.model_key,
                model_sha256=spec.sha256,
                norm_text=working_text,
                wire_payload=None,
                canonical_payload=None,
                reason_code="AMBIGUOUS_FACT",
                reason_detail=f"Conservative ambiguity refusal on diacritic typo: {norm_res.ambiguity_flags}",
                failure_taxonomy="TYPO_REQUIRES_CONFIRMATION",
                grounding_envelope={
                    "envelope_version": eff_env_ver,
                    "validator_version": eff_val_ver,
                    "strategy": eff_strategy,
                    "closure_mode": eff_closure,
                    "normalizer_version": eff_norm_ver,
                    "model_key": spec.model_key,
                    "model_sha256": spec.sha256,
                    "slm_invoked": False,
                    "grounding_status": "REJECTED_TYPO_AMBIGUITY",
                    "failure_taxonomy": "TYPO_REQUIRES_CONFIRMATION",
                    "normalization_provenance": norm_res.to_provenance_dict(),
                },
                stage_timings_ms={"preprocessing_ms": prep_ms, "normalizer_ms": norm_ms},
                normalization_provenance=norm_res.to_provenance_dict(),
            )
    normalizer_ms = round((time.perf_counter() - t_norm0) * 1000.0, 3)

    # Build 9-field deterministic cache identity (`§7.D3`) and check in-memory cache BEFORE redundant local parsing
    if eff_strategy in ("compact_clause", "compact_clause_per_clause"):
        if eff_wire_format == "compact_clause_refs_v2":
            schema_ver = "local-clause-refs/2"
        else:
            schema_ver = SLM_COMPACT_TUPLE_V10_SCHEMA_VERSION if eff_wire_format == "compact_tuple_v10" else SLM_COMPACT_SCHEMA_VERSION
        schema_hash = _compact_schema_sha256(eff_wire_format)
    elif eff_strategy == "minimal_ops":
        schema_ver = "slm-minimal-ops/1"
        schema_hash = hashlib.sha256(json.dumps(MINIMAL_OPS_JSON_SCHEMA, sort_keys=True).encode("utf-8")).hexdigest()
    else:
        schema_ver = "slm-direct-wire/1"
        schema_hash = hashlib.sha256(json.dumps(DIRECT_WIRE_JSON_SCHEMA, sort_keys=True).encode("utf-8")).hexdigest()

    cache_key, _cache_meta = build_local_slm_cache_identity(
        exact_input_text=norm_raw,
        model_key=spec.model_key,
        model_sha256=spec.sha256,
        runtime_version=LOCAL_SLM_RUNTIME_V9_VERSION if is_v9_mode else LOCAL_SLM_RUNTIME_VERSION,
        strategy=eff_strategy,
        schema_version=schema_ver,
        schema_sha256=schema_hash,
        grounding_policy_version=_compact_grounding_policy_version(
            eff_use_norm,
            closure_mode=eff_closure,
            normalizer_version=eff_norm_ver,
            grammar_mode=eff_grammar_mode,
            allow_parser_reconcile=allow_parser_reconcile,
            wire_format=eff_wire_format,
            recovery_mode=eff_recovery_mode,
        ),
        parser_version=LOCAL_GEOMETRY_PARSER_VERSION,
        capability_identity=compute_local_slm_capability_identity(),
        namespace=LOCAL_SLM_CACHE_V9_NAMESPACE if is_v9_mode else LOCAL_SLM_CACHE_NAMESPACE,
    )
    cache_allowed = bool(use_cache and (is_v9_mode or runtime is None))

    def _hit_result(cached_res: LocalSlmExtractionResult, lookup_ms: float) -> LocalSlmExtractionResult:
        return LocalSlmExtractionResult(
            ok=cached_res.ok,
            strategy=cached_res.strategy,
            model_key=cached_res.model_key,
            model_sha256=cached_res.model_sha256,
            norm_text=cached_res.norm_text,
            wire_payload=cached_res.wire_payload,
            canonical_payload=cached_res.canonical_payload,
            reason_code=cached_res.reason_code,
            reason_detail=cached_res.reason_detail,
            failure_taxonomy=cached_res.failure_taxonomy,
            grounding_envelope={**{k: v for k, v in cached_res.grounding_envelope.items() if k != "debug_raw_output"}, "cache_hit": True},
            inference=cached_res.inference,
            stage_timings_ms={
                "cache_lookup_ms": lookup_ms,
                "cache_hit_ms": round((time.perf_counter() - t_prep0) * 1000.0, 3),
            },
            normalization_provenance=cached_res.normalization_provenance,
            cache_hit=True,
            cache_key=cache_key,
        )

    t_cl0 = time.perf_counter()
    inflight_evt: threading.Event | None = None
    inflight_owner = False
    if cache_allowed:
        cached_res = get_shared_local_slm_extraction_cache().get(cache_key)
        if cached_res is not None:
            return _hit_result(cached_res, round((time.perf_counter() - t_cl0) * 1000.0, 3))
        if is_v9_mode:
            wait_evt: threading.Event | None = None
            with _V9_INFLIGHT_LOCK:
                wait_evt = _V9_INFLIGHT_EVENTS.get(cache_key)
                if wait_evt is None:
                    inflight_evt = threading.Event()
                    _V9_INFLIGHT_EVENTS[cache_key] = inflight_evt
                    inflight_owner = True
            if wait_evt is not None:
                wait_timeout = 45.0
                if deadline_monotonic is not None:
                    rem_wait = deadline_monotonic - time.perf_counter()
                    if rem_wait <= 0.05:
                        raise LocalSlmRuntimeError(
                            "LOCAL_SLM_TIMEOUT",
                            "Local SLM request deadline exhausted before coalescing in-flight request.",
                            status_code=504,
                        )
                    wait_timeout = min(wait_timeout, rem_wait)
                wait_evt.wait(timeout=wait_timeout)
                cached_after = get_shared_local_slm_extraction_cache().get(cache_key)
                if cached_after is not None:
                    return _hit_result(cached_after, round((time.perf_counter() - t_cl0) * 1000.0, 3))
                if deadline_monotonic is not None and (deadline_monotonic - time.perf_counter()) <= 0.05:
                    raise LocalSlmRuntimeError(
                        "LOCAL_SLM_TIMEOUT",
                        "Local SLM request deadline exhausted while waiting for in-flight request.",
                        status_code=504,
                    )
                with _V9_INFLIGHT_LOCK:
                    if _V9_INFLIGHT_EVENTS.get(cache_key) is None:
                        inflight_evt = threading.Event()
                        _V9_INFLIGHT_EVENTS[cache_key] = inflight_evt
                        inflight_owner = True
    cache_lookup_ms = round((time.perf_counter() - t_cl0) * 1000.0, 3)

    _budget_kw: dict[str, Any] = {}
    if timeout_s is not None:
        _budget_kw["timeout_s"] = timeout_s
    if deadline_monotonic is not None:
        _budget_kw["deadline_monotonic"] = deadline_monotonic

    eff_runtime = runtime or get_shared_local_slm_runtime()
    eff_split_dense = (
        bool(split_dense_clauses)
        if split_dense_clauses is not None
        else bool(is_v9_mode and isinstance(eff_runtime, LocalSlmRuntime))
    )

    t_lp0 = time.perf_counter()
    if precomputed_local_res is not None and working_text == norm_raw:
        local_res = precomputed_local_res
    else:
        local_res = parse_geometry_problem_locally(working_text)
    clauses = index_source_clauses(working_text, extended_split=eff_split_dense)
    local_parser_ms = round((time.perf_counter() - t_lp0) * 1000.0, 3)
    if not clauses:
        if inflight_owner and inflight_evt is not None:
            with _V9_INFLIGHT_LOCK:
                if _V9_INFLIGHT_EVENTS.get(cache_key) is inflight_evt:
                    _V9_INFLIGHT_EVENTS.pop(cache_key, None)
            inflight_evt.set()
        return LocalSlmExtractionResult(
            ok=False,
            strategy=eff_strategy,
            model_key=spec.model_key,
            model_sha256=spec.sha256,
            norm_text=working_text,
            wire_payload=None,
            canonical_payload=None,
            reason_code="MISSING_DIMENSION",
            reason_detail="Empty problem text after normalization.",
            failure_taxonomy="EMPTY_INPUT",
            grounding_envelope={
                "envelope_version": eff_env_ver,
                "validator_version": eff_val_ver,
                "strategy": eff_strategy,
                "model_key": spec.model_key,
                "model_sha256": spec.sha256,
                "slm_invoked": False,
                "grounding_status": "EMPTY_INPUT",
                "failure_taxonomy": "EMPTY_INPUT",
            },
        )

    try:
        if eff_strategy in ("compact_clause", "compact_clause_per_clause"):
            t_ctx0 = time.perf_counter()
            ctx = build_compact_clause_context(
                working_text,
                split_dense_clauses=eff_split_dense,
                precomputed_local_res=local_res,
                precomputed_clauses=clauses,
            )
            clause_context_ms = round((time.perf_counter() - t_ctx0) * 1000.0, 3)
            prep_ms = round((time.perf_counter() - t_prep0) * 1000.0, 3)
            eff_max_tok = max_tokens or (DEFAULT_V9_SLM_MAX_TOKENS if is_v9_mode else DEFAULT_COMPACT_SLM_MAX_TOKENS)
            eff_ctx_size = resolve_compact_slm_ctx_size()
            eff_prof = resolve_runtime_profile()
            if eff_prof in ("p3", "p4"):
                goal_hint_count = sum(
                    1
                    for c in ctx.clauses
                    if re.search(r"\b(?:tính|tìm|xác\s+định|hỏi|bao\s+nhiêu|bằng\s+mấy)\b", c.text, re.IGNORECASE)
                )
                eff_ctx_size, eff_max_tok = resolve_adaptive_inference_budget(
                    clause_count=len(ctx.clauses),
                    text_chars=len(working_text),
                    goal_count=goal_hint_count,
                    relation_hint_count=len(ctx.quantities),
                    base_ctx_size=eff_ctx_size,
                    base_max_tokens=max_tokens,
                    profile=eff_prof,
                )
            elif resolve_p2_closure_enabled() and len(ctx.clauses) >= 7:
                eff_ctx_size = max(eff_ctx_size, 2048)
                eff_max_tok = max(int(eff_max_tok), 384)

            def _infer_with_adaptive_ctx(**call_kw: Any) -> tuple[LocalSlmInferenceResult, dict[str, Any]]:
                cur_ctx = int(call_kw.pop("ctx_size"))
                cur_max_tok = int(call_kw.pop("max_tokens"))
                ladders_active = resolve_runtime_profile() in ("p3", "p4") or resolve_p3_expansion_enabled()
                ctx_ladder = P3_ADAPTIVE_CTX_LADDER if ladders_active else ()
                tok_ladder = () if eff_wire_format == "compact_clause_refs_v2" else (P3_ADAPTIVE_N_PREDICT_LADDER if ladders_active else ())
                ctx_escalations = 0
                tok_escalations = 0
                while True:
                    try:
                        res_i = eff_runtime.chat_completion_json(ctx_size=cur_ctx, max_tokens=cur_max_tok, **call_kw)
                    except LocalSlmRuntimeError as exc:
                        if exc.reason_code == "LOCAL_SLM_CONTEXT_OVERFLOW":
                            next_ctx = [step for step in ctx_ladder if int(step) > cur_ctx]
                            if not next_ctx:
                                raise LocalSlmRuntimeError(
                                    "LOCAL_SLM_CONTEXT_OVERFLOW",
                                    f"Local SLM context ceiling exhausted (max_ctx={cur_ctx}): {exc}",
                                    status_code=422,
                                ) from exc
                            if deadline_monotonic is not None and (deadline_monotonic - time.perf_counter()) <= 0.5:
                                raise
                            cur_ctx = int(next_ctx[0])
                            ctx_escalations += 1
                            continue
                        if getattr(exc, "output_truncated", False) or str(getattr(exc, "finish_reason", "")).lower() == "length":
                            next_tok = [step for step in tok_ladder if int(step) > cur_max_tok]
                            if next_tok and (deadline_monotonic is None or (deadline_monotonic - time.perf_counter()) > 0.5):
                                cur_max_tok = int(next_tok[0])
                                tok_escalations += 1
                                continue
                        raise
                    if str(getattr(res_i, "finish_reason", "")).lower() == "length":
                        next_tok = [step for step in tok_ladder if int(step) > cur_max_tok]
                        if next_tok and (deadline_monotonic is None or (deadline_monotonic - time.perf_counter()) > 0.5):
                            cur_max_tok = int(next_tok[0])
                            tok_escalations += 1
                            continue
                    return res_i, {
                        "adaptive_ctx_escalations": ctx_escalations,
                        "adaptive_n_predict_escalations": tok_escalations,
                        "final_ctx_size": cur_ctx,
                        "final_max_tokens": cur_max_tok,
                    }

            def _unpack_raw_slm_json(parsed: Any, *, wire_fmt: str) -> Any:
                raw_out = (
                    expand_compact_tuple_v10_to_v9_dict(parsed)
                    if (wire_fmt == "compact_tuple_v10" and isinstance(parsed, dict))
                    else parsed
                )
                if carrier_cid is not None and isinstance(raw_out, dict):
                    raw_out = {
                        **raw_out,
                        "g": [g for g in (raw_out.get("g") or ()) if isinstance(g, dict) and g.get("c") != carrier_cid],
                    }
                return raw_out

            t_pb0 = time.perf_counter()
            grammar_build_ms = 0.0
            grammar_retry_used = False
            grammar_retry_ms = 0.0
            carrier_cid: int | None = None
            ctx_meta: dict[str, Any] = {
                "adaptive_ctx_escalations": 0,
                "adaptive_n_predict_escalations": 0,
                "final_ctx_size": eff_ctx_size,
                "final_max_tokens": eff_max_tok,
            }
            primary_exc: LocalSlmRuntimeError | None = None
            inf_res: LocalSlmInferenceResult | None = None
            raw_merged: Any = None
            if eff_strategy == "compact_clause":
                if eff_wire_format == "compact_clause_refs_v2":
                    from app.ai import local_clause_refs_wire as w2

                    eff_max_tok = max_tokens or 220
                    ctx_meta["final_max_tokens"] = eff_max_tok
                    messages = w2.build_messages(working_text)
                    prompt_build_ms = round((time.perf_counter() - t_pb0) * 1000.0, 3)
                    t_gb0 = time.perf_counter()
                    dyn_grammar = w2.build_grammar_for_source(working_text)
                    grammar_build_ms = round((time.perf_counter() - t_gb0) * 1000.0, 3)
                    eff_grammar_mode = "dynamic_r2_source_conditioned"
                    eff_cache_prompt = False
                else:
                    eff_cache_prompt = cache_prompt
                    solids_in_ctx = [e for e in ctx.entities if e.kind == "solid"]
                    use_carrier = bool(is_v9_mode and is_simulation_only_source(ctx) and len(solids_in_ctx) == 1)
                    if use_carrier:
                        carrier_cid = len(ctx.clauses)
                    messages = _build_compact_clause_messages(ctx, include_sim_carrier=use_carrier, wire_format=eff_wire_format)
                    prompt_build_ms = round((time.perf_counter() - t_pb0) * 1000.0, 3)
                    t_gb0 = time.perf_counter()
                    dyn_grammar = build_compact_grammar_for_context(
                        ctx,
                        closure_mode=eff_closure,
                        allow_sim_carrier=use_carrier,
                        wire_format=eff_wire_format,
                    )
                    grammar_build_ms = round((time.perf_counter() - t_gb0) * 1000.0, 3)
                try:
                    if eff_grammar_mode == "retry_on_invalid":
                        inf_res, ctx_meta = _infer_with_adaptive_ctx(
                            messages=messages,
                            json_schema={"type": "object"},
                            schema_name="compact_clause_loose",
                            cache_prompt=eff_cache_prompt,
                            model_key=spec.model_key,
                            ctx_size=eff_ctx_size,
                            max_tokens=eff_max_tok,
                            threads=threads,
                            allow_download=allow_download,
                            **_budget_kw,
                        )
                    else:
                        inf_res, ctx_meta = _infer_with_adaptive_ctx(
                            messages=messages,
                            grammar=dyn_grammar,
                            cache_prompt=eff_cache_prompt,
                            model_key=spec.model_key,
                            ctx_size=eff_ctx_size,
                            max_tokens=eff_max_tok,
                            threads=threads,
                            allow_download=allow_download,
                            **_budget_kw,
                        )
                    raw_merged = _unpack_raw_slm_json(inf_res.parsed_json, wire_fmt=eff_wire_format)
                except LocalSlmRuntimeError as exc:
                    if (
                        eff_recovery_mode == "off"
                        or exc.reason_code in NON_RETRYABLE_RUNTIME_CODES
                        or (exc.reason_code != "LOCAL_SLM_RESPONSE_INVALID" and not getattr(exc, "output_truncated", False))
                    ):
                        raise
                    primary_exc = exc
            else:
                # Per-clause batching ablation: one call per clause, then merge s/r/g/u
                merged: dict[str, Any] = {"s": None, "r": [], "g": [], "u": []}
                last_inf: LocalSlmInferenceResult | None = None
                total_infer_ms = 0.0
                total_prompt_tok = 0
                total_comp_tok = 0
                for cl in ctx.clauses:
                    messages = _build_compact_clause_messages(ctx, clause_subset=[cl], wire_format=eff_wire_format)
                    t_gb0 = time.perf_counter()
                    dyn_grammar = build_compact_grammar_for_context(ctx, clause_subset=[cl], closure_mode=eff_closure, wire_format=eff_wire_format)
                    grammar_build_ms += (time.perf_counter() - t_gb0) * 1000.0
                    inf_i, ctx_meta_i = _infer_with_adaptive_ctx(
                        messages=messages,
                        grammar=dyn_grammar,
                        cache_prompt=cache_prompt,
                        model_key=spec.model_key,
                        ctx_size=eff_ctx_size,
                        max_tokens=eff_max_tok,
                        threads=threads,
                        allow_download=allow_download,
                        **_budget_kw,
                    )
                    ctx_meta["adaptive_ctx_escalations"] += ctx_meta_i["adaptive_ctx_escalations"]
                    ctx_meta["adaptive_n_predict_escalations"] += ctx_meta_i["adaptive_n_predict_escalations"]
                    ctx_meta["final_ctx_size"] = max(ctx_meta["final_ctx_size"], ctx_meta_i["final_ctx_size"])
                    ctx_meta["final_max_tokens"] = max(ctx_meta["final_max_tokens"], ctx_meta_i["final_max_tokens"])
                    last_inf = inf_i
                    total_infer_ms += inf_i.inference_time_ms
                    total_prompt_tok += inf_i.prompt_tokens or 0
                    total_comp_tok += inf_i.completion_tokens or 0
                    pj = expand_compact_tuple_v10_to_v9_dict(inf_i.parsed_json) if eff_wire_format == "compact_tuple_v10" else inf_i.parsed_json
                    if merged["s"] is None and pj.get("s") is not None:
                        merged["s"] = pj["s"]
                    merged["r"].extend(pj.get("r") or ())
                    merged["g"].extend(pj.get("g") or ())
                    merged["u"].extend(pj.get("u") or ())
                grammar_build_ms = round(grammar_build_ms, 3)
                prompt_build_ms = round((time.perf_counter() - t_pb0) * 1000.0 - grammar_build_ms, 3)
                assert last_inf is not None
                inf_res = LocalSlmInferenceResult(
                    raw_content=json.dumps(merged, ensure_ascii=False),
                    parsed_json=merged,
                    model_key=last_inf.model_key,
                    model_sha256=last_inf.model_sha256,
                    runtime_version=last_inf.runtime_version,
                    server_load_time_ms=last_inf.server_load_time_ms,
                    inference_time_ms=round(total_infer_ms, 2),
                    prompt_tokens=total_prompt_tok,
                    completion_tokens=total_comp_tok,
                    thinking_stripped=last_inf.thinking_stripped,
                    server_restarted=last_inf.server_restarted,
                    python_rss_mib=last_inf.python_rss_mib,
                    server_rss_mib=last_inf.server_rss_mib,
                    combined_rss_mib=last_inf.combined_rss_mib,
                    server_peak_rss_mib=last_inf.server_peak_rss_mib,
                    threads=last_inf.threads,
                    ctx_size=last_inf.ctx_size,
                    queue_wait_ms=last_inf.queue_wait_ms,
                    prompt_eval_ms=last_inf.prompt_eval_ms,
                    token_gen_ms=round(total_infer_ms, 2),
                    tokens_per_sec=last_inf.tokens_per_sec,
                    cached_prompt_tokens=last_inf.cached_prompt_tokens,
                    json_decode_ms=last_inf.json_decode_ms,
                    cache_prompt_enabled=bool(cache_prompt),
                    model_path=last_inf.model_path,
                    model_size_bytes=last_inf.model_size_bytes,
                    server_pid=last_inf.server_pid,
                    server_log_path=last_inf.server_log_path,
                    finish_reason=last_inf.finish_reason,
                )
                raw_merged = merged

            t_val0 = time.perf_counter()
            if primary_exc is not None:
                canon_payload = None
                val_diag = {
                    "grounding_status": "LOCAL_SLM_OUTPUT_TRUNCATED" if primary_exc.output_truncated else "STRUCTURED_FORMAT_FAILURE",
                    "failure_taxonomy": "LOCAL_SLM_OUTPUT_TRUNCATED" if primary_exc.output_truncated else "JSON_PARSE_FAILED",
                    "reason_code": primary_exc.reason_code,
                    "accepted_ops": [],
                    "rejected_ops": [primary_exc.detail],
                }
            elif eff_wire_format == "compact_clause_refs_v2":
                from app.ai import local_clause_refs_wire as w2

                def _lower_r2_output(raw_str: str) -> tuple[dict[str, Any] | None, dict[str, Any]]:
                    try:
                        lowered = w2.lower(working_text, raw_str)
                        accepted = [{"kind": p.get("kind")} for p in (lowered.get("premises") or ())]
                        status_tag = "UNRESOLVED_FORWARDED" if lowered.get("unresolved") else "GROUNDED_AND_LOWERED"
                        return lowered, {
                            "validator_version": eff_val_ver,
                            "grounding_status": status_tag,
                            "reason_code": None,
                            "failure_taxonomy": "NONE",
                            "multi_goal_status": None,
                            "accepted_ops": accepted,
                            "rejected_ops": [],
                        }
                    except (w2.WireV2Error, TypedFactNextValidationError, ValueError) as exc:
                        return None, {
                            "validator_version": eff_val_ver,
                            "grounding_status": "WIRE_V2_REJECTED",
                            "reason_code": "WIRE_V2_REJECTED",
                            "failure_taxonomy": type(exc).__name__,
                            "accepted_ops": [],
                            "rejected_ops": [{"op": "wire_v2", "reason": str(exc)[:240]}],
                        }

                canon_payload, val_diag = _lower_r2_output(inf_res.raw_content if inf_res is not None else "")
            else:
                canon_payload, val_diag = validate_and_lower_compact_clause(
                    ctx=ctx,
                    raw_slm_json=raw_merged,
                    closure_mode=eff_closure,
                    allow_parser_reconcile=allow_parser_reconcile,
                )
            if (
                primary_exc is None
                and eff_grammar_mode == "retry_on_invalid"
                and eff_strategy == "compact_clause"
                and canon_payload is None
                and val_diag.get("grounding_status") != "REFUSED_UNRESOLVABLE"
            ):
                t_ret0 = time.perf_counter()
                inf_retry, _retry_ctx_meta = _infer_with_adaptive_ctx(
                    messages=messages,
                    grammar=dyn_grammar,
                    cache_prompt=cache_prompt,
                    model_key=spec.model_key,
                    ctx_size=eff_ctx_size,
                    max_tokens=eff_max_tok,
                    threads=threads,
                    allow_download=allow_download,
                    **_budget_kw,
                )
                retry_json = _unpack_raw_slm_json(inf_retry.parsed_json, wire_fmt=eff_wire_format)
                if eff_wire_format == "compact_clause_refs_v2":
                    canon_payload, val_diag = _lower_r2_output(inf_retry.raw_content)
                else:
                    canon_payload, val_diag = validate_and_lower_compact_clause(
                        ctx=ctx,
                        raw_slm_json=retry_json,
                        closure_mode=eff_closure,
                        allow_parser_reconcile=allow_parser_reconcile,
                    )
                grammar_retry_used = True
                grammar_retry_ms = round((time.perf_counter() - t_ret0) * 1000.0, 3)
                inf_res = inf_retry
                raw_merged = retry_json
            val_lower_ms = round((time.perf_counter() - t_val0) * 1000.0, 3)

            mapped = comp_analysis.mapped
            norm_mapped = mapped.normalized_text if mapped.diacritic_projected else norm_raw

            def _orig_quote_slm(q_val: Any) -> Any:
                if not isinstance(q_val, str) or not q_val or q_val in norm_raw:
                    return q_val
                cand = q_val
                if norm_res is not None and getattr(norm_res, "steps", None) and cand not in norm_mapped:
                    for st in reversed(norm_res.steps):
                        if st.normalized_excerpt and st.normalized_excerpt in cand and st.original_excerpt:
                            cand = cand.replace(st.normalized_excerpt, st.original_excerpt)
                if cand in norm_raw:
                    return cand
                if norm_res is not None and hasattr(norm_res, "original_span_for_canonical"):
                    pc = norm_res.canonical_text.find(q_val)
                    if pc >= 0:
                        m0, m1 = norm_res.original_span_for_canonical(pc, pc + len(q_val))
                        if 0 <= m0 < m1 <= len(norm_mapped):
                            mapped_sub = norm_mapped[m0:m1]
                            if mapped_sub in norm_raw:
                                return mapped_sub
                            if mapped.diacritic_projected:
                                oq2 = mapped.orig_quote(m0, m1)
                                if oq2 and oq2 in norm_raw:
                                    return oq2
                if mapped.diacritic_projected:
                    p0 = norm_mapped.find(cand)
                    if p0 < 0 and len(cand) > 1:
                        for alt in (cand[0].lower() + cand[1:], cand[0].upper() + cand[1:]):
                            p0 = norm_mapped.find(alt)
                            if p0 >= 0:
                                break
                    if p0 < 0:
                        m_ci = re.search(re.escape(cand), norm_mapped, re.IGNORECASE | re.UNICODE)
                        if m_ci:
                            p0 = m_ci.start()
                    if p0 >= 0:
                        oq = mapped.orig_quote(p0, p0 + len(cand))
                        if oq and oq in norm_raw:
                            return oq
                return cand if cand in norm_raw else q_val

            def _apply_diacritic_projection(payload_obj: dict[str, Any] | None) -> dict[str, Any] | None:
                if payload_obj is None:
                    return None
                if mapped.diacritic_projected:
                    payload_obj["problem_text"] = norm_raw
                    for key in ("solids", "premises", "derived_sections", "relations", "simulation_goals", "math_goals", "unresolved", "described_points"):
                        for item in payload_obj.get(key) or ():
                            if isinstance(item, dict) and "quote" in item:
                                item["quote"] = _orig_quote_slm(item["quote"])
                return payload_obj

            canon_payload = _apply_diacritic_projection(canon_payload)

            # Phase D bounded 1-attempt recovery (`off` | `same_model_bounded` | `v9_fallback_experimental`)
            primary_infer_ms = float(inf_res.inference_time_ms) if inf_res is not None else 0.0
            recovery_attempted = False
            recovery_trigger: str | None = None
            recovery_succeeded = False
            recovery_latency_ms = 0.0
            recovery_model_key: str | None = None
            if eff_strategy == "compact_clause" and eff_recovery_mode != "off" and eff_wire_format != "compact_clause_refs_v2":
                recovery_trigger = _classify_recovery_trigger(
                    primary_exc=primary_exc,
                    canon_payload=canon_payload,
                    val_diag=val_diag,
                    raw_merged=raw_merged if isinstance(raw_merged, dict) else None,
                    recovery_mode=eff_recovery_mode,
                )
                rem_rec_s = (deadline_monotonic - time.perf_counter()) if deadline_monotonic is not None else 999.0
                eligible_model = (
                    (eff_recovery_mode == "same_model_bounded")
                    or (eff_recovery_mode == "v9_fallback_experimental" and spec.model_key != V9_LOCAL_SLM_MODEL_KEY)
                )
                if recovery_trigger is not None and eligible_model and rem_rec_s >= RECOVERY_MIN_REMAINING_DEADLINE_S:
                    recovery_attempted = True
                    t_rec0 = time.perf_counter()
                    try:
                        if eff_recovery_mode == "v9_fallback_experimental":
                            rec_model = V9_LOCAL_SLM_MODEL_KEY
                            rec_wire_fmt = "v9_dict"
                            rec_msgs = _build_compact_clause_messages(ctx, include_sim_carrier=use_carrier, wire_format="v9_dict")
                            rec_grammar = build_compact_grammar_for_context(
                                ctx,
                                closure_mode=eff_closure,
                                allow_sim_carrier=use_carrier,
                                wire_format="v9_dict",
                            )
                            rec_ctx = max(int(ctx_meta["final_ctx_size"]), 2048)
                            rec_tok = max(int(ctx_meta["final_max_tokens"]), 384)
                        else:
                            rec_model = spec.model_key
                            rec_wire_fmt = eff_wire_format
                            rec_msgs = messages
                            rec_grammar = dyn_grammar
                            next_rec_ctx = [c for c in P3_ADAPTIVE_CTX_LADDER if c > int(ctx_meta["final_ctx_size"])]
                            next_rec_tok = [t for t in P3_ADAPTIVE_N_PREDICT_LADDER if t > int(ctx_meta["final_max_tokens"])]
                            rec_ctx = int(next_rec_ctx[0]) if next_rec_ctx else max(int(ctx_meta["final_ctx_size"]), 2048)
                            rec_tok = int(next_rec_tok[0]) if next_rec_tok else max(int(ctx_meta["final_max_tokens"]), 384)
                        recovery_model_key = rec_model
                        rec_budget_kw: dict[str, Any] = {}
                        if deadline_monotonic is not None:
                            rec_rem = max(0.25, deadline_monotonic - time.perf_counter())
                            rec_budget_kw["timeout_s"] = rec_rem
                            rec_budget_kw["deadline_monotonic"] = deadline_monotonic
                        elif timeout_s is not None:
                            rec_budget_kw["timeout_s"] = timeout_s
                        inf_rec, rec_ctx_meta = _infer_with_adaptive_ctx(
                            messages=rec_msgs,
                            grammar=rec_grammar,
                            cache_prompt=False,
                            model_key=rec_model,
                            ctx_size=rec_ctx,
                            max_tokens=rec_tok,
                            threads=threads,
                            allow_download=allow_download,
                            **rec_budget_kw,
                        )
                        ctx_meta["adaptive_ctx_escalations"] += rec_ctx_meta["adaptive_ctx_escalations"]
                        ctx_meta["adaptive_n_predict_escalations"] += rec_ctx_meta["adaptive_n_predict_escalations"]
                        ctx_meta["final_ctx_size"] = max(ctx_meta["final_ctx_size"], rec_ctx_meta["final_ctx_size"])
                        ctx_meta["final_max_tokens"] = max(ctx_meta["final_max_tokens"], rec_ctx_meta["final_max_tokens"])
                        rec_raw = _unpack_raw_slm_json(inf_rec.parsed_json, wire_fmt=rec_wire_fmt)
                        rec_canon, rec_diag = validate_and_lower_compact_clause(
                            ctx=ctx,
                            raw_slm_json=rec_raw,
                            closure_mode=eff_closure,
                            allow_parser_reconcile=allow_parser_reconcile,
                        )
                        rec_canon = _apply_diacritic_projection(rec_canon)
                        rec_ok = rec_canon is not None
                        if rec_ok and str(recovery_trigger).startswith("SOURCE_GATE:"):
                            if _run_source_gate_precheck(rec_canon) is not None:
                                rec_ok = False
                        if rec_ok:
                            canon_payload = rec_canon
                            val_diag = rec_diag
                            inf_res = inf_rec
                            raw_merged = rec_raw
                            primary_exc = None
                            recovery_succeeded = True
                    except LocalSlmRuntimeError:
                        pass
                    recovery_latency_ms = round((time.perf_counter() - t_rec0) * 1000.0, 3)

            if primary_exc is not None:
                raise primary_exc
            assert inf_res is not None

            wire_normalize_ms = 0.0
            if canon_payload is not None:
                t_wn0 = time.perf_counter()
                if eff_wire_format == "compact_clause_refs_v2":
                    # `w2.lower()` already emitted validated canonical typed-fact-next/2; keep nested goal fields intact.
                    wire_payload = raw_merged if isinstance(raw_merged, dict) else None
                    norm_canon = canon_payload
                else:
                    wire_payload = to_wire_typed_fact_next_v2(canon_payload)
                    norm_canon = _normalize_transport_payload(wire_payload)
                wire_normalize_ms = round((time.perf_counter() - t_wn0) * 1000.0, 3)
            else:
                wire_payload = None
                norm_canon = None

            stage_timings = {
                "preprocessing_ms": prep_ms,
                "normalizer_ms": normalizer_ms,
                "local_parser_ms": local_parser_ms,
                "cache_lookup_ms": cache_lookup_ms,
                "clause_context_ms": clause_context_ms,
                "prompt_build_ms": prompt_build_ms,
                "grammar_build_ms": grammar_build_ms,
                "queue_wait_ms": inf_res.queue_wait_ms,
                "prompt_eval_ms": inf_res.prompt_eval_ms,
                "token_gen_ms": inf_res.token_gen_ms,
                "json_decode_ms": inf_res.json_decode_ms,
                "grounding_and_lowering_ms": val_lower_ms,
                "wire_normalize_ms": wire_normalize_ms,
                "server_load_time_ms": inf_res.server_load_time_ms,
                "slm_inference_ms": round(primary_infer_ms + recovery_latency_ms, 2) if recovery_attempted else inf_res.inference_time_ms,
                "primary_slm_inference_ms": round(primary_infer_ms, 2),
                "grammar_retry_ms": grammar_retry_ms,
                "grammar_retry_used": grammar_retry_used,
                "recovery_mode": eff_recovery_mode,
                "recovery_attempted": recovery_attempted,
                "recovery_trigger": recovery_trigger,
                "recovery_succeeded": recovery_succeeded,
                "recovery_latency_ms": recovery_latency_ms,
                "recovery_model_key": recovery_model_key,
                "adaptive_ctx_escalations": ctx_meta["adaptive_ctx_escalations"],
                "adaptive_n_predict_escalations": ctx_meta["adaptive_n_predict_escalations"],
                "final_ctx_size": ctx_meta["final_ctx_size"],
                "final_max_tokens": ctx_meta["final_max_tokens"],
                "prompt_tokens": inf_res.prompt_tokens,
                "completion_tokens": inf_res.completion_tokens,
                "cached_prompt_tokens": inf_res.cached_prompt_tokens,
                "tokens_per_sec": inf_res.tokens_per_sec,
            }
            norm_prov = norm_res.to_provenance_dict() if norm_res is not None else None
            sys_prompt_sha = hashlib.sha256(messages[0]["content"].encode("utf-8")).hexdigest() if messages else ""
            usr_prompt_sha = hashlib.sha256(messages[-1]["content"].encode("utf-8")).hexdigest() if messages else ""
            grammar_sha = hashlib.sha256(dyn_grammar.encode("utf-8")).hexdigest()
            sim_only_flag = bool(is_simulation_only_source(ctx))
            gbnf_root_mode = (
                "sim_only_goal_carrier"
                if carrier_cid is not None
                else (
                    "sim_only_zero_goal"
                    if sim_only_flag and not any(_GOAL_VERB_RE.search(cl.text) for cl in ctx.clauses)
                    else ("standard_goal" if any(_GOAL_VERB_RE.search(cl.text) or _GOAL_MARKERS_RE.search(cl.text) for cl in ctx.clauses) else "fallback_clause_goal")
                )
            )
            unresolved_codes = [
                str(item.get("k") or "ambig") if isinstance(item, dict) else str(item[1] if isinstance(item, list) and len(item) >= 2 else "ambig")
                for item in (raw_merged or {}).get("u") or ()
                if isinstance(item, (dict, list))
            ] if isinstance(raw_merged, dict) else []
            decoding_cfg = {
                "temperature": 0.0,
                "top_k": 1,
                "seed": 42,
                "max_tokens": int(ctx_meta["final_max_tokens"]),
                "ctx_size": int(ctx_meta["final_ctx_size"]),
                "grammar_mode": eff_grammar_mode,
            }
            envelope = {
                "envelope_version": eff_env_ver,
                "validator_version": eff_val_ver,
                "schema_version": schema_ver,
                "wire_format": eff_wire_format,
                "strategy": eff_strategy,
                "closure_mode": eff_closure,
                "grammar_mode": eff_grammar_mode,
                "grammar_retry_used": grammar_retry_used,
                "recovery_mode": eff_recovery_mode,
                "recovery_attempted": recovery_attempted,
                "recovery_trigger": recovery_trigger,
                "recovery_succeeded": recovery_succeeded,
                "recovery_latency_ms": recovery_latency_ms,
                "recovery_model_key": recovery_model_key,
                "adaptive_ctx_escalations": ctx_meta["adaptive_ctx_escalations"],
                "adaptive_n_predict_escalations": ctx_meta["adaptive_n_predict_escalations"],
                "normalizer_version": eff_norm_ver if eff_use_norm else "none",
                "runtime_profile": eff_prof,
                "model1_semantic_fingerprint": compute_model1_semantic_fingerprint(),
                "split_dense_clauses": eff_split_dense,
                "allow_parser_reconcile": bool(allow_parser_reconcile),
                "model_key": inf_res.model_key,
                "model_sha256": inf_res.model_sha256,
                "slm_invoked": True,
                "cache_hit": False,
                "cache_key": cache_key,
                "parser_status": local_res.status,
                "grounding_status": val_diag.get("grounding_status"),
                "multi_goal_status": val_diag.get("multi_goal_status"),
                "accepted_ops": val_diag.get("accepted_ops", []),
                "rejected_ops": val_diag.get("rejected_ops", []),
                "failure_taxonomy": val_diag.get("failure_taxonomy", "NONE"),
                "normalization_provenance": norm_prov,
                "prompt_sha256": usr_prompt_sha,
                "system_prompt_sha256": sys_prompt_sha,
                "grammar_sha256": grammar_sha,
                "clause_count": len(ctx.clauses),
                "sim_only_mode": sim_only_flag,
                "unresolved_codes": unresolved_codes,
                "gbnf_root_mode": gbnf_root_mode,
                "decoding_config": decoding_cfg,
                "stage_timings_ms": stage_timings,
                "server_load_time_ms": inf_res.server_load_time_ms,
                "inference_time_ms": inf_res.inference_time_ms,
                "combined_rss_mib": inf_res.combined_rss_mib,
            }
            if canon_payload is None:
                res_out = LocalSlmExtractionResult(
                    ok=False,
                    strategy=eff_strategy,
                    model_key=inf_res.model_key,
                    model_sha256=inf_res.model_sha256,
                    norm_text=working_text,
                    wire_payload=None,
                    canonical_payload=None,
                    reason_code=val_diag.get("reason_code") or "AMBIGUOUS_FACT",
                    reason_detail=str(val_diag.get("rejected_ops") or val_diag.get("grounding_status")),
                    failure_taxonomy=str(val_diag.get("failure_taxonomy") or "GROUNDING_REJECTED"),
                    grounding_envelope=envelope,
                    inference=inf_res,
                    stage_timings_ms=stage_timings,
                    normalization_provenance=norm_prov,
                    cache_hit=False,
                    cache_key=cache_key,
                )
            else:
                effective_norm_text = str(norm_canon.get("problem_text") or working_text) if isinstance(norm_canon, dict) else working_text
                res_out = LocalSlmExtractionResult(
                    ok=True,
                    strategy=eff_strategy,
                    model_key=inf_res.model_key,
                    model_sha256=inf_res.model_sha256,
                    norm_text=effective_norm_text,
                    wire_payload=wire_payload,
                    canonical_payload=norm_canon,
                    reason_code=None,
                    reason_detail=None,
                    failure_taxonomy="NONE",
                    grounding_envelope=envelope,
                    inference=inf_res,
                    stage_timings_ms=stage_timings,
                    normalization_provenance=norm_prov,
                    cache_hit=False,
                    cache_key=cache_key,
                )
            if cache_allowed:
                get_shared_local_slm_extraction_cache().put(cache_key, res_out)
            if capture_debug_raw:
                return LocalSlmExtractionResult(
                    ok=res_out.ok,
                    strategy=res_out.strategy,
                    model_key=res_out.model_key,
                    model_sha256=res_out.model_sha256,
                    norm_text=res_out.norm_text,
                    wire_payload=res_out.wire_payload,
                    canonical_payload=res_out.canonical_payload,
                    reason_code=res_out.reason_code,
                    reason_detail=res_out.reason_detail,
                    failure_taxonomy=res_out.failure_taxonomy,
                    grounding_envelope={**envelope, "debug_raw_output": raw_merged},
                    inference=res_out.inference,
                    stage_timings_ms=res_out.stage_timings_ms,
                    normalization_provenance=res_out.normalization_provenance,
                    cache_hit=res_out.cache_hit,
                    cache_key=res_out.cache_key,
                )
            return res_out
    finally:
        if inflight_owner and inflight_evt is not None:
            with _V9_INFLIGHT_LOCK:
                if _V9_INFLIGHT_EVENTS.get(cache_key) is inflight_evt:
                    _V9_INFLIGHT_EVENTS.pop(cache_key, None)
            inflight_evt.set()

    # Legacy /5 strategies preserved verbatim for Config B & ablation reproducibility
    if eff_strategy == "direct_wire":
        messages = _build_direct_wire_messages(working_text)
        schema = DIRECT_WIRE_JSON_SCHEMA
        schema_name = "typed_fact_next_wire"
    else:
        messages = _build_minimal_ops_messages(working_text, clauses, local_res)
        schema = MINIMAL_OPS_JSON_SCHEMA
        schema_name = "slm_minimal_ops"

    inf_res = eff_runtime.chat_completion_json(
        messages=messages,
        json_schema=schema,
        schema_name=schema_name,
        cache_prompt=cache_prompt,
        model_key=spec.model_key,
        max_tokens=max_tokens or DEFAULT_LOCAL_SLM_MAX_TOKENS,
        threads=threads,
        allow_download=allow_download,
        **_budget_kw,
    )

    if eff_strategy == "direct_wire":
        all_pts = extract_geometry_points(working_text)
        repaired_wire, err = _repair_direct_wire_quotes(inf_res.parsed_json, working_text, all_pts)
        if err is not None or repaired_wire is None:
            return LocalSlmExtractionResult(
                ok=False,
                strategy=eff_strategy,
                model_key=inf_res.model_key,
                model_sha256=inf_res.model_sha256,
                norm_text=working_text,
                wire_payload=None,
                canonical_payload=None,
                reason_code="QUOTE_NOT_IN_SOURCE" if str(err).startswith("QUOTE_") else "UNGROUNDED_VALUE",
                reason_detail=err,
                failure_taxonomy="GROUNDING_REJECTED",
                grounding_envelope={
                    "envelope_version": SLM_GROUNDING_ENVELOPE_VERSION,
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "strategy": eff_strategy,
                    "model_key": inf_res.model_key,
                    "model_sha256": inf_res.model_sha256,
                    "slm_invoked": True,
                    "grounding_status": "REJECTED_DIRECT_WIRE",
                    "error": err,
                    "failure_taxonomy": "GROUNDING_REJECTED",
                },
                inference=inf_res,
                cache_key=cache_key,
            )
        try:
            canon = _normalize_transport_payload(repaired_wire)
        except Exception as exc:
            return LocalSlmExtractionResult(
                ok=False,
                strategy=eff_strategy,
                model_key=inf_res.model_key,
                model_sha256=inf_res.model_sha256,
                norm_text=working_text,
                wire_payload=repaired_wire,
                canonical_payload=None,
                reason_code="INVALID_TYPED_FACT_NEXT",
                reason_detail=str(exc),
                failure_taxonomy="SCHEMA_VALIDATION_ERROR",
                grounding_envelope={
                    "envelope_version": SLM_GROUNDING_ENVELOPE_VERSION,
                    "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
                    "strategy": eff_strategy,
                    "model_key": inf_res.model_key,
                    "model_sha256": inf_res.model_sha256,
                    "slm_invoked": True,
                    "grounding_status": "REJECTED_WIRE_UNPACK",
                    "error": str(exc),
                    "failure_taxonomy": "SCHEMA_VALIDATION_ERROR",
                },
                inference=inf_res,
                cache_key=cache_key,
            )
        envelope = {
            "envelope_version": SLM_GROUNDING_ENVELOPE_VERSION,
            "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
            "strategy": eff_strategy,
            "model_key": inf_res.model_key,
            "model_sha256": inf_res.model_sha256,
            "slm_invoked": True,
            "grounding_status": "GROUNDED_DIRECT_WIRE",
            "failure_taxonomy": "NONE",
            "server_load_time_ms": inf_res.server_load_time_ms,
            "inference_time_ms": inf_res.inference_time_ms,
            "combined_rss_mib": inf_res.combined_rss_mib,
        }
        return LocalSlmExtractionResult(
            ok=True,
            strategy=eff_strategy,
            model_key=inf_res.model_key,
            model_sha256=inf_res.model_sha256,
            norm_text=working_text,
            wire_payload=repaired_wire,
            canonical_payload=canon,
            reason_code=None,
            reason_detail=None,
            failure_taxonomy="NONE",
            grounding_envelope=envelope,
            inference=inf_res,
            cache_key=cache_key,
        )

    # Approach B: minimal_ops -> validate_and_lower_minimal_ops
    canon_payload, val_diag = validate_and_lower_minimal_ops(
        norm_text=working_text,
        clauses=clauses,
        raw_slm_json=inf_res.parsed_json,
        local_parser_payload=local_res.payload,
    )
    norm_prov = norm_res.to_provenance_dict() if norm_res is not None else None
    envelope = {
        "envelope_version": SLM_GROUNDING_ENVELOPE_VERSION,
        "validator_version": SLM_GROUNDING_VALIDATOR_VERSION,
        "strategy": eff_strategy,
        "model_key": inf_res.model_key,
        "model_sha256": inf_res.model_sha256,
        "slm_invoked": True,
        "parser_status": local_res.status,
        "grounding_status": val_diag.get("grounding_status"),
        "accepted_ops": val_diag.get("accepted_ops", []),
        "rejected_ops": val_diag.get("rejected_ops", []),
        "failure_taxonomy": val_diag.get("failure_taxonomy", "NONE"),
        "normalization_provenance": norm_prov,
        "server_load_time_ms": inf_res.server_load_time_ms,
        "inference_time_ms": inf_res.inference_time_ms,
        "combined_rss_mib": inf_res.combined_rss_mib,
    }
    if canon_payload is None:
        return LocalSlmExtractionResult(
            ok=False,
            strategy=eff_strategy,
            model_key=inf_res.model_key,
            model_sha256=inf_res.model_sha256,
            norm_text=working_text,
            wire_payload=None,
            canonical_payload=None,
            reason_code=val_diag.get("reason_code") or "AMBIGUOUS_FACT",
            reason_detail=str(val_diag.get("rejected_ops") or val_diag.get("grounding_status")),
            failure_taxonomy=str(val_diag.get("failure_taxonomy") or "GROUNDING_REJECTED"),
            grounding_envelope=envelope,
            inference=inf_res,
            normalization_provenance=norm_prov,
            cache_key=cache_key,
        )

    wire_payload = to_wire_typed_fact_next_v2(canon_payload)
    norm_canon = _normalize_transport_payload(wire_payload)
    return LocalSlmExtractionResult(
        ok=True,
        strategy=eff_strategy,
        model_key=inf_res.model_key,
        model_sha256=inf_res.model_sha256,
        norm_text=working_text,
        wire_payload=wire_payload,
        canonical_payload=norm_canon,
        reason_code=None,
        reason_detail=None,
        failure_taxonomy="NONE",
        grounding_envelope=envelope,
        inference=inf_res,
        normalization_provenance=norm_prov,
        cache_key=cache_key,
    )


class LocalSlmExtractor:
    """Adapter implementing ``Extractor.extract(source_text)`` via local CPU SLM."""

    def __init__(
        self,
        *,
        model_key: str | None = None,
        strategy: str | None = None,
        runtime: LocalSlmRuntime | None = None,
        allow_download: bool = False,
        threads: int | None = None,
        use_verified_normalizer: bool | None = None,
        closure_mode: str | None = None,
        normalizer_version: str | None = None,
        grammar_mode: str | None = None,
        use_cache: bool = True,
        recovery_mode: str | None = None,
    ) -> None:
        self.model_key = resolve_local_slm_model_spec(model_key).model_key
        self.strategy = resolve_local_slm_strategy(strategy)
        self.runtime = runtime
        self.allow_download = bool(allow_download)
        self.threads = threads
        self.use_verified_normalizer = use_verified_normalizer
        self.closure_mode = closure_mode
        self.normalizer_version = normalizer_version
        self.grammar_mode = grammar_mode
        self.use_cache = bool(use_cache)
        self.recovery_mode = recovery_mode
        self.last_result: LocalSlmExtractionResult | None = None

    def extract(self, source_text: str) -> dict[str, Any] | None:
        res = run_local_slm_extraction(
            source_text,
            model_key=self.model_key,
            strategy=self.strategy,
            runtime=self.runtime,
            allow_download=self.allow_download,
            threads=self.threads,
            use_verified_normalizer=self.use_verified_normalizer,
            closure_mode=self.closure_mode,
            normalizer_version=self.normalizer_version,
            grammar_mode=self.grammar_mode,
            use_cache=self.use_cache,
            recovery_mode=self.recovery_mode,
        )
        self.last_result = res
        return res.canonical_payload


__all__ = [
    "COMPACT_CLAUSE_GBNF",
    "CandidateEntity",
    "CandidateQuantity",
    "CompactClauseContext",
    "DEFAULT_CLOSURE_MODE",
    "DEFAULT_COMPACT_SLM_CTX_SIZE",
    "DEFAULT_COMPACT_SLM_MAX_TOKENS",
    "DEFAULT_V9_SLM_MAX_TOKENS",
    "DEFAULT_LOCAL_SLM_STRATEGY",
    "DIRECT_WIRE_JSON_SCHEMA",
    "IndexedClause",
    "LOCAL_SLM_EXTRACTOR_V9_VERSION",
    "LOCAL_SLM_EXTRACTOR_VERSION",
    "LocalSlmExtractionResult",
    "LocalSlmExtractor",
    "MINIMAL_OPS_JSON_SCHEMA",
    "SLM_COMPACT_SCHEMA_VERSION",
    "SLM_GROUNDING_ENVELOPE_V9_VERSION",
    "SLM_GROUNDING_ENVELOPE_VERSION",
    "SLM_GROUNDING_VALIDATOR_V9_VERSION",
    "SLM_GROUNDING_VALIDATOR_VERSION",
    "SUPPORTED_CLOSURE_MODES",
    "SUPPORTED_GRAMMAR_MODES",
    "SUPPORTED_SLM_STRATEGIES",
    "V9_CLOSURE_MODE",
    "build_compact_clause_context",
    "build_compact_grammar_for_context",
    "classify_multi_goal_status",
    "clear_grammar_cache",
    "compute_local_slm_capability_identity",
    "detect_prompt_injection",
    "extract_geometry_points",
    "get_grammar_cache_stats",
    "index_source_clauses",
    "is_value_grounded_in_clause",
    "resolve_compact_slm_ctx_size",
    "resolve_local_slm_strategy",
    "run_local_slm_extraction",
    "select_clean_quote",
    "validate_and_lower_compact_clause",
    "validate_and_lower_minimal_ops",
]
