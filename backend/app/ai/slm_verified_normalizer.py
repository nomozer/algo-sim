# -*- coding: utf-8 -*-
"""Span-audited conservative surface canonicalizer (`slm-verified-normalizer/2`).

Operates strictly *upstream* of SLM extraction and Source Gate (`registry.kiem_nguon`)
inside opt-in ``HYBRID_ROUTE_MODE=local-slm`` (`/6` & `/7` ``compact_clause``). Every rule:
  - Preserves 10-field span-audited provenance (original text, original span in
    source text, original clause ID, normalized text, rule ID, original entity refs,
    scope, polarity, semantic equivalence evidence, and validation status).
  - Refuses / leaves intact ambiguous Vietnamese diacritic typos (`TYPO_REQUIRES_CONFIRMATION`)
    instead of guessing user intent (`§6.C2`).
  - Never turns conditionals (`Nếu ... thì`, `Khi ...`, `Giả sử ...`), negations
    (`không vuông góc`), or singular underspecified references (`cạnh bên bằng ...`
    on non-regular pyramids) into universal or affirmative premises.
  - Supports ``normalizer_version="v1"`` (exact `/6` rule table for Config B ablations)
    and ``normalizer_version="v2"`` (default `/7` deterministic language closure).
"""

from __future__ import annotations

from dataclasses import dataclass
import difflib
import os
from typing import Any
import unicodedata

from app.ai._cached_regex import cached_re as re
from app.ai.local_geometry_parser import normalize_problem_text

SLM_VERIFIED_NORMALIZER_V1_VERSION = "slm-verified-normalizer/1"
SLM_VERIFIED_NORMALIZER_VERSION = "slm-verified-normalizer/2"
SLM_VERIFIED_NORMALIZER_V3_VERSION = "slm-verified-normalizer/3"
SLM_VERIFIED_NORMALIZER_V4_VERSION = "slm-verified-normalizer/4"

_TYPO_CHECKS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("TYPO_VUONG_GOC_TONE", re.compile(r"\bvuôg\s+g[oóòỏõọ]c\b|\bvuông\s+goc\b", re.IGNORECASE | re.UNICODE)),
    ("TYPO_CHOP_TONE", re.compile(r"\b(?:hình|khối)\s+chop\b", re.IGNORECASE | re.UNICODE)),
    ("TYPO_DEN_TONE", re.compile(r"\bchóp\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đên\b", re.IGNORECASE | re.UNICODE)),
    ("TYPO_TRUNG_DIEM", re.compile(r"\btrung\s+điêm\b", re.IGNORECASE | re.UNICODE)),
    ("TYPO_LANG_TRU", re.compile(r"\blăng\s+tru\b", re.IGNORECASE | re.UNICODE)),
)

_TYPO_CHECKS_V2_EXTRA: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("TYPO_MAT_PHANG_TONE", re.compile(r"\bmặt\s+phăng\b", re.IGNORECASE | re.UNICODE)),
    ("TYPO_TU_DIEN_DEU_TONE", re.compile(r"\btứ\s+diên\s+(?:đêu|đều)\b|\btứ\s+diện\s+đêu\b", re.IGNORECASE | re.UNICODE)),
)

_BENIGN_SIM_TAIL_RE = re.compile(
    r"\b(?:không|chưa|đừng|chớ)\s+cần\s+(?:tính(?:\s+toán)?|tìm|giải|chứng\s+minh|(?:cho|biết)(?:\s+thêm)?\s+(?:độ\s+dài(?:\s+(?:các\s+)?cạnh)?|kích\s+thước(?:\s+(?:cạnh|hình))?))\b",
    re.IGNORECASE | re.UNICODE,
)
_CONDITIONAL_MARKER_RE = re.compile(
    r"\b(?:nếu|giả\s+sử(?!\s+(?:ta\s+)?có\s+(?:một\s+)?(?:hình|khối)\s+(?:chóp|tứ\s+diện|lăng\s+trụ|lập\s+phương|hộp|nón|trụ|cầu)\b)|giả\s+thiết\s+rằng|giả\s+định|trong\s+trường\s+hợp|xét\s+trường\s+hợp|"
    r"với\s+điều\s+kiện|trừ\s+khi|hễ|thay\s+đổi|coi\s+như)\b"
    r"|\bkhi(?!\s+(?:đó|(?:bị\s+|đã\s+)?cắt|bỏ|loại\s+bỏ|lấy\s+đi|dựng|quay|chiếu))\b",
    re.IGNORECASE | re.UNICODE,
)
_NEGATED_SPAN_RE = re.compile(
    r"\b(?:không|chẳng|chưa)\s+(?:hề\s+)?(?:(?:đôi\s+một|từng\s+đôi(?:\s+một)?|cùng|hoàn\s+toàn|hẳn|đều|nhất\s+thiết)\s+)*"
    r"(?:vuông\s+góc|⊥|vuông|cắt|song\s+song|∥|bằng|đều|cân|trùng|thuộc|nằm\s+trong|dài|là\b)"
    r"|\bkhông\s+đúng(?:\s+(?:là|rằng))?\b"
    r"|\bkhông\s+phải(?:\s+(?:là|rằng))?(?:\s+(?:cả|mọi|tất\s+cả))?\b"
    r"|\bsai\s+khi\s+(?:nói|cho)\s+rằng\b|\bvô\s+l[ií]\b|\blà\s+(?:điều\s+)?sai\b"
    r"|\b(?:chưa\s+chắc|đừng|chớ|không\s+bao\s+giờ|không\s+thể|không\s+còn|đâu\s+có)\b",
    re.IGNORECASE | re.UNICODE,
)
_YES_NO_RE = re.compile(
    r"(?:\bcó\s+phải\b|\bphải\s+chăng\b|\bliệu\b|\bkiểm\s+tra\s+xem\b|"
    r"\b(?:phải|hay|đúng)\s+không\s*(?:\?|$)|\bhay\s+chưa\s*(?:\?|$)|"
    r"\bcó\b[^.!?;]{1,100}\b(?:không|chưa)\s*(?:\?|$))",
    re.IGNORECASE | re.UNICODE,
)
_PROOF_GOAL_RE = re.compile(
    r"(?:^\s*(?:(?:câu|bài)\s+\d+\s*[:.)]\s*|[a-d][.)]\s*)?cm\s*:\s*\S)|"
    r"\b(?:chứng\s+minh(?:\s+rằng)?|chứng\s+tỏ(?:\s+rằng)?|cmr|c\s*/\s*m(?:\s+rằng)?|chỉ\s+ra(?:\s+rằng)?|"
    r"giải\s+thích|kiểm\s+chứng|vì\s+sao|tại\s+sao)\b",
    re.IGNORECASE | re.UNICODE,
)
_SOLID_TOKEN_V1_RE = re.compile(r"\b([A-Z][0-9]*'*)\.([A-Z][0-9']*){3,6}\b")
_SOLID_TOKEN_RE = re.compile(r"(?<![A-Z0-9'])((?:[A-Z][0-9]*'*){1,6})\.((?:[A-Z][0-9]*'*){3,6})(?![A-Z0-9'])")
_ENTITY_REF_RE = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'])([A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']*))(?![A-Za-zÀ-Ỹà-ỹ0-9'])")
_QTY_CHAR = r"[^\s,.;:!?]+"

_SAFE_TYPOGRAPHY_RULES: frozenset[str] = frozenset({
    "VN01_PARENS",
    "VN01_SOLID_DOT_SPACE",
    "VN01_PUNCT_SPACE",
    "VN01_DEG_WORD",
    "VN06_CLEAN_DOUBLE_PUNCT",
    "VN01_COLLAPSE_SPACES",
    "VN01_SPACE_AFTER_SEPARATOR",
    "P2_CAP_SENTENCE_START",
})
_SINGLE_SOLID_BINDING_RULES: frozenset[str] = frozenset({
    "VN18_DAY_BARE_SQUARE",
    "VN18_DAY_BARE_EQUILATERAL",
    "VN18_DAY_SHAPE_LABEL_AFTER",
    "VN18_PERP_SYMBOL_BARE_BASE",
    "VN18_BARE_VOLUME_IN_GOAL_LIST",
    "VN04_NHAN_IMPLICIT_BASE",
    "VN06_IMPLICIT_BASE_LABEL_SHAPE",
    "VN06_COLLOQUIAL_DAY_SHAPE",
    "VN07_IMPLICIT_MAT_DAY_PERP",
    "VN07_IMPLICIT_MAT_DAY_GOAL",
    "VN06_IMPLICIT_VOLUME_SOLID",
    "VN10_UNIQUE_SOLID_ANAPHORA_VOL",
    "VN10_UNIQUE_SOLID_ANAPHORA_SIM",
    "VN10_COLLOQUIAL_BARE_VOL_GOAL",
    "VN10_NONCOND_THI_QUESTION",
    "VN12_EDGES_FROM_VERTEX_PAIRWISE_PERP",
    "VN13_PYRAMID_HEIGHT_WITH_FOOT",
    "VN16_BARE_SIMULATION_REQUEST",
    "VN16_EMBEDDED_SIM_WITH_PREMISES",
    "P2_PROJ_ON_BASE_VERTEX_TO_PERP",
    "P2_CUBE_REDUNDANT_FILLER",
    "P2_BOX_PARALLEL_BASES",
    "P2_RIGHT_PRISM_LAT_FACE_PERP",
    "P2_REG_PYR_DUPLICATE_PREP",
    "P2_ENTAILED_PRISM_LAT_RECT",
    "P3_LEN_MAT_DAY_IMPLICIT",
    "P4_DINH_CO_HINH_CHIEU",
    "P4_PRISM_ENTAILED_PARALLEL_BASES",
    "P4_RIGHT_PRISM_ENTAILED_LATERAL_PERP",
    "P4_QUESTION_FIRST_BIET_SOL_LA",
})
_DERIVED_POINT_RULES: frozenset[str] = frozenset({
    "VN09_CENTROID_DISTANCE_TO_NAMED",
    "VN09_CENTROID_DISTANCE_TO_NAMED_REV",
    "VN09_RIGHT_PRISM_FACE_CENTER",
})
_VN_NON_GEOM_CAPS: frozenset[str] = frozenset({
    "Cho", "Xét", "Trong", "Một", "Hình", "Khối", "Lăng", "Tứ", "Tam", "Đáy", "Mặt",
    "Độ", "Đường", "Góc", "Khoảng", "Thể", "Diện", "Tính", "Tìm", "Vẽ", "Dựng",
    "Hãy", "Gọi", "Biết", "Với", "Cạnh", "Chiều", "Hai", "Ba", "Các", "Ngoài", "Từ",
    "Điểm", "Đoạn", "Đề", "Yêu", "Câu", "Bài", "Nếu", "Khi", "Giả", "Hỏi", "Liệu",
    "Em", "Mình", "Tôi", "Tớ", "Bạn", "Anh", "Chị", "Thầy", "Cô", "Mô",
})


def _strip_benign_sim_tail(text: str) -> str:
    return _BENIGN_SIM_TAIL_RE.sub(" ", text or "")


def sentence_has_unsafe_polarity_or_role(sent: str) -> tuple[bool, str | None]:
    """Return `(True, tag)` when `sent` contains negation, conditional, yes/no question, or proof-goal markers."""
    cleaned = _strip_benign_sim_tail(sent)
    if _CONDITIONAL_MARKER_RE.search(cleaned):
        return True, "CONDITIONAL_OR_DYNAMIC"
    if _NEGATED_SPAN_RE.search(cleaned):
        return True, "NEGATIVE_POLARITY"
    if _YES_NO_RE.search(cleaned):
        return True, "YES_NO_QUESTION"
    if _PROOF_GOAL_RE.search(cleaned):
        return True, "PROOF_GOAL"
    return False, None


_TWO_SOLIDS_PHRASE_RE = re.compile(
    r"\b(?:hai|ba|những|các)\s+(?:hình\s+|khối\s+)?(?:tứ\s+diện|chóp|lăng\s+trụ|hộp(?:\s+chữ\s+nhật)?|lập\s+phương)\b",
    re.IGNORECASE | re.UNICODE,
)


def _has_unique_declared_solid(text: str) -> bool:
    """True only when `text` declares exactly one solid without plural multi-solid markers."""
    if _TWO_SOLIDS_PHRASE_RE.search(text or ""):
        return False
    dotted = {m.group(0).replace(".", "") for m in _SOLID_TOKEN_RE.finditer(text or "")}
    if len(dotted) > 1:
        return False
    declared = _declared_solids(text or "")
    return len(declared) == 1 and (not dotted or dotted == declared)


def verify_rewrite_step_safety(
    original_sentence: str,
    excerpt: str,
    replacement: str,
    full_text: str,
    rule_id: str,
    *,
    require_polarity_guard: bool = True,
    prior_verified_text: str = "",
) -> tuple[bool, str, tuple[str, ...]]:
    """Layer-1 rewrite invariant verifier executed prior to accepting any canonical replacement."""
    checks: list[str] = []
    if require_polarity_guard and rule_id not in _SAFE_TYPOGRAPHY_RULES:
        unsafe_ex, tag_ex = sentence_has_unsafe_polarity_or_role(excerpt)
        if unsafe_ex:
            return False, f"blocked_by_{tag_ex.lower()}", ("polarity_invariance",)
        unsafe_s, tag_s = sentence_has_unsafe_polarity_or_role(original_sentence)
        if unsafe_s:
            return False, f"blocked_by_sentence_{tag_s.lower()}", ("polarity_invariance",)
        checks.append("polarity_invariance")

    if rule_id in _SINGLE_SOLID_BINDING_RULES and not _has_unique_declared_solid(full_text):
        return False, "blocked_by_multi_or_missing_solid_ambiguity", tuple(checks + ["unique_solid_precondition"])
    if rule_id in _SINGLE_SOLID_BINDING_RULES:
        checks.append("unique_solid_precondition")

    # Entity label conservation: replacement cannot hallucinate point/solid labels outside original context
    # (or entities introduced in this same sentence by an already Layer-1-verified prior rewrite step).
    allowed_labels: set[str] = set()
    for src_chunk in (original_sentence, prior_verified_text):
        if not src_chunk:
            continue
        for m_ent in _ENTITY_REF_RE.finditer(src_chunk):
            tok = m_ent.group(1)
            if tok not in _VN_NON_GEOM_CAPS:
                allowed_labels.add(tok)
                allowed_labels.update(re.findall(r"[A-Z][0-9]*'?", tok))
    if rule_id in _SINGLE_SOLID_BINDING_RULES or rule_id in ("VN04_NHAN_IMPLICIT_BASE", "VN13_PYRAMID_HEIGHT_WITH_FOOT", "VN12_EDGES_FROM_VERTEX_PAIRWISE_PERP", "VN09_ANAPHORA_TWO_LINES_GOALS", "VN09_ANAPHORA_TWO_LINES_NAME"):
        for m_ent in _ENTITY_REF_RE.finditer(full_text):
            tok = m_ent.group(1)
            if tok not in _VN_NON_GEOM_CAPS:
                allowed_labels.add(tok)
                allowed_labels.update(re.findall(r"[A-Z][0-9]*'?", tok))
    if rule_id in _DERIVED_POINT_RULES:
        for m_new in re.finditer(r"\bGọi\s+([A-Z][0-9']*'?)\s+là\b", replacement):
            allowed_labels.add(m_new.group(1))
    for m_rep in _ENTITY_REF_RE.finditer(replacement):
        tok = m_rep.group(1)
        if tok in _VN_NON_GEOM_CAPS:
            continue
        if tok not in allowed_labels and not all(ch_tok in allowed_labels for ch_tok in re.findall(r"[A-Z][0-9]*'?", tok)):
            return False, f"blocked_by_unconserved_entity:{tok}", tuple(checks + ["entity_conservation"])
    checks.append("entity_conservation")

    # Quantity conservation: numbers/radicals in replacement must originate from excerpt (or prior verified rewrite)
    ex_nums = set(re.findall(r"(?:\d+(?:[.,/]\d+)?|√\d+)", f"{excerpt} {prior_verified_text}"))
    rep_nums = set(re.findall(r"(?:\d+(?:[.,/]\d+)?|√\d+)", replacement))
    if not rep_nums.issubset(ex_nums):
        return False, f"blocked_by_unconserved_quantity:{sorted(rep_nums - ex_nums)}", tuple(checks + ["quantity_conservation"])
    checks.append("quantity_conservation")
    return True, "layer1_verified", tuple(checks)


REWRITE_RULE_CATALOG: dict[str, dict[str, Any]] = {
    "VN01_PARENS": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["typography"], "forbidden_fact_kinds": []},
    "VN01_SOLID_DOT_SPACE": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["solid_notation"], "forbidden_fact_kinds": []},
    "VN01_PUNCT_SPACE": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["typography"], "forbidden_fact_kinds": []},
    "VN01_DEG_WORD": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["angle_unit"], "forbidden_fact_kinds": []},
    "VN06_CLEAN_DOUBLE_PUNCT": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["typography"], "forbidden_fact_kinds": []},
    "VN20_PROJECTION_CANH_TO_LINE": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["orthogonal_projection_line"], "forbidden_fact_kinds": ["conditional", "negated"]},
    "VN20_MIDPOINT_BETWEEN_EQUIDISTANT": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["midpoint"], "forbidden_fact_kinds": ["bare_equidistant_without_collinearity", "conditional", "negated"]},
    "VN20_META_NO_NUMERIC_LENGTH": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["meta_no_calc"], "forbidden_fact_kinds": ["negated_command", "numeric_invention"]},
    "VN20_EXISTENTIAL_OPENER": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["solid_declaration"], "forbidden_fact_kinds": ["conditional_hypothesis"]},
    "VN20_KHI_DO_ASK": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["goal_connector"], "forbidden_fact_kinds": ["conditional_hypothesis"]},
    "VN20_SECTION_KHI_CAT": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["section"], "forbidden_fact_kinds": ["conditional"]},
    "VN21_BASE_SIDE_BEFORE_CENTER": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["base_polygon", "polygon_center"], "forbidden_fact_kinds": ["trapezoid", "circle", "sphere", "conditional", "negated"]},
    "VN21_ISOSCELES_APEX_ANGLE": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["vertex_angle"], "forbidden_fact_kinds": ["conditional", "negated"]},
    "VN21_DIST_XUONG_TO_DEN": {"classification": "SAFE_EQUIVALENT", "allowed_fact_kinds": ["distance_goal"], "forbidden_fact_kinds": ["conditional", "negated"]},
}


@dataclass(frozen=True)
class VerifiedNormalizationStep:
    rule_id: str
    original_span: tuple[int, int]
    original_excerpt: str
    normalized_excerpt: str
    validation_result: str
    ambiguity_status: str
    original_clause_id: int = 0
    original_entity_refs: tuple[str, ...] = ()
    scope: str = "LOCAL_CLAUSE"
    polarity: str = "AFFIRMATIVE"
    semantic_equivalence_evidence: str = "deterministic_surface_equivalence"
    preconditions_checked: tuple[str, ...] = ()
    allowed_fact_kinds: tuple[str, ...] = ()
    forbidden_fact_kinds: tuple[str, ...] = ()
    layer1_verified: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "transformation_rule_id": self.rule_id,
            "original_text": self.original_excerpt,
            "original_span": [self.original_span[0], self.original_span[1]],
            "original_clause_id": self.original_clause_id,
            "normalized_text": self.normalized_excerpt,
            "original_excerpt": self.original_excerpt,
            "normalized_excerpt": self.normalized_excerpt,
            "original_entity_refs": list(self.original_entity_refs),
            "scope": self.scope,
            "polarity": self.polarity,
            "semantic_equivalence_evidence": self.semantic_equivalence_evidence,
            "preconditions_checked": list(self.preconditions_checked),
            "allowed_fact_kinds": list(self.allowed_fact_kinds),
            "forbidden_fact_kinds": list(self.forbidden_fact_kinds),
            "layer1_verified": self.layer1_verified,
            "validation_status": self.validation_result,
            "validation_result": self.validation_result,
            "ambiguity_status": self.ambiguity_status,
        }


@dataclass(frozen=True)
class VerifiedNormalizationResult:
    normalizer_version: str
    original_text: str
    canonical_text: str
    changed: bool
    typo_detected: bool
    ambiguity_flags: tuple[dict[str, Any], ...]
    steps: tuple[VerifiedNormalizationStep, ...]
    char_orig_map: tuple[int, ...] = ()

    def original_span_for_canonical(self, canon_start: int, canon_end: int) -> tuple[int, int]:
        """Map `[canon_start, canon_end)` in `canonical_text` back to `[orig_start, orig_end)` in `original_text`."""
        if not self.char_orig_map or canon_start >= canon_end:
            return (0, 0)
        n = len(self.char_orig_map) - 1
        a = max(0, min(int(canon_start), n))
        b = max(a, min(int(canon_end), n))
        return (self.char_orig_map[a], self.char_orig_map[b])

    def to_provenance_dict(self) -> dict[str, Any]:
        return {
            "normalizer_version": self.normalizer_version,
            "changed": self.changed,
            "typo_detected": self.typo_detected,
            "ambiguity_flags": list(self.ambiguity_flags),
            "applied_rule_ids": [s.rule_id for s in self.steps if s.validation_result == "VALIDATED_MEANING_PRESERVING"],
            "has_char_span_map": bool(self.char_orig_map),
            "steps": [s.to_dict() for s in self.steps],
        }


def _clause_id_for_orig_pos(norm0: str, orig_pos: int) -> int:
    """Return 0-based sentence/clause index in baseline text for an original offset."""
    prefix = norm0[: max(0, min(orig_pos, len(norm0)))]
    return len(re.findall(r"[.?!;\n]+", prefix))


def _update_pos_map(
    pos_map: list[int],
    edits: list[tuple[int, int, str]],
    *,
    source_text: str | None = None,
) -> list[int]:
    """Map current string character positions monotonically back to `norm0` positions."""
    if not edits:
        return pos_map
    new_map: list[int] = []
    last = 0
    for s0, s1, repl in edits:
        new_map.extend(pos_map[last:s0])
        if source_text is not None and len(repl) > 0:
            sub_orig = source_text[s0:s1]
            if sub_orig == repl:
                new_map.extend(pos_map[s0:s1])
            else:
                for tag, a1, a2, b1, b2 in difflib.SequenceMatcher(None, sub_orig, repl, autojunk=False).get_opcodes():
                    if tag == "equal":
                        new_map.extend(pos_map[s0 + a1 + t] for t in range(a2 - a1))
                    elif tag in ("replace", "insert"):
                        o0 = pos_map[s0 + a1]
                        o1 = pos_map[s0 + a2]
                        k = b2 - b1
                        for j in range(k):
                            new_map.append(o0 if j == 0 else o0 + round((o1 - o0) * j / k))
        else:
            orig_s0 = pos_map[s0]
            orig_s1 = pos_map[s1]
            k = len(repl)
            if k > 0:
                new_map.append(orig_s0)
                for j in range(1, k):
                    interp = orig_s0 + round((orig_s1 - orig_s0) * j / k)
                    new_map.append(interp)
        last = s1
    new_map.extend(pos_map[last:])
    return new_map


def _build_norm0_to_raw_map(raw_text: str, norm0: str) -> list[int]:
    """Map every boundary `0..len(norm0)` in `norm0` monotonically back to `raw_text` offsets."""
    raw_len = len(raw_text)
    norm_len = len(norm0)
    if raw_text == norm0:
        return list(range(raw_len + 1))
    if norm_len == 0:
        return [0]

    # Track combining-mark clusters through NFC + 1-to-1 symbol mapping
    nfc_chars: list[str] = []
    nfc_to_raw: list[int] = []
    i = 0
    while i < raw_len:
        j = i + 1
        while j < raw_len and unicodedata.combining(raw_text[j]) != 0:
            j += 1
        nfc_chunk = unicodedata.normalize("NFC", raw_text[i:j]).replace("\u2032", "'").replace("⟂", "⊥")
        k_len = len(nfc_chunk)
        for k_idx, ch in enumerate(nfc_chunk):
            nfc_chars.append(ch)
            nfc_to_raw.append(i if k_idx == 0 else i + round((j - i) * k_idx / k_len))
        i = j
    nfc_to_raw.append(raw_len)
    s1 = "".join(nfc_chars)
    if s1 == norm0:
        return nfc_to_raw

    opcodes = difflib.SequenceMatcher(None, s1, norm0, autojunk=False).get_opcodes()
    norm0_to_raw: list[int] = []
    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "equal":
            norm0_to_raw.extend(nfc_to_raw[i1 + k] for k in range(j2 - j1))
        elif tag in ("replace", "insert"):
            m = j2 - j1
            r0 = nfc_to_raw[i1]
            r1 = nfc_to_raw[i2]
            for k in range(m):
                norm0_to_raw.append(r0 if k == 0 else r0 + round((r1 - r0) * k / m))

    end_offset = nfc_to_raw[opcodes[-1][1]] if (opcodes and opcodes[-1][0] == "delete") else nfc_to_raw[len(s1)]
    norm0_to_raw.append(end_offset)

    # Enforce monotonic bounds within [0, raw_len]
    prev = 0
    for idx, val in enumerate(norm0_to_raw):
        clamped = max(prev, min(raw_len, int(val)))
        norm0_to_raw[idx] = clamped
        prev = clamped
    return norm0_to_raw


def _sentence_bounds(text: str, s0: int, s1: int) -> tuple[int, int]:
    """Return real sentence start/end around `text[s0:s1]`, ignoring dots inside `S.ABC` or `A.B'C'`."""
    boundary_re = re.compile(r"(?:[;?!]|(?<![A-Z0-9'])\.(?![A-Z0-9'])|\.(?=\s|$))")
    sent_start = 0
    for bm in boundary_re.finditer(text, 0, s0):
        sent_start = bm.end()
    m_end = boundary_re.search(text, s1)
    sent_end = m_end.start() if m_end else len(text)
    return sent_start, sent_end


def _apply_safe_sub(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    rule_id: str,
    pattern: re.Pattern[str],
    repl: Any,
    steps: list[VerifiedNormalizationStep],
    count: int = 0,
    skip_if_cond_or_neg: bool = False,
    skip_if_sentence_neg: bool = False,
    scope: str = "LOCAL_CLAUSE",
    evidence: str = "deterministic_surface_equivalence",
) -> tuple[str, list[int]]:
    """Apply a regex substitution while tracking exact original spans and enforcing Layer-1 rewrite safety."""
    is_safe_typo = rule_id in _SAFE_TYPOGRAPHY_RULES
    REWRITE_RULE_CATALOG.setdefault(
        rule_id,
        {
            "classification": "SAFE_EQUIVALENT" if is_safe_typo else "GUARDED_EQUIVALENT",
            "allowed_fact_kinds": [scope.lower()],
            "forbidden_fact_kinds": ([] if is_safe_typo else ["conditional", "negated", "yes_no_question", "proof_goal", "multi_solid_ambiguous"]),
            "requires_polarity_guard": not is_safe_typo,
            "requires_unique_solid": rule_id in _SINGLE_SOLID_BINDING_RULES,
        },
    )
    matches = list(pattern.finditer(cur))
    if not matches:
        return cur, pos_map
    if count > 0:
        matches = matches[:count]

    out_parts: list[str] = []
    edits: list[tuple[int, int, str]] = []
    last = 0
    changed_any = False
    eff_polarity_guard = (not is_safe_typo) or skip_if_cond_or_neg or skip_if_sentence_neg
    allowed_kinds = tuple(REWRITE_RULE_CATALOG[rule_id]["allowed_fact_kinds"])
    forbidden_kinds = tuple(REWRITE_RULE_CATALOG[rule_id]["forbidden_fact_kinds"])

    for m in matches:
        s0, s1 = m.start(), m.end()
        excerpt = m.group(0)
        orig_s0 = pos_map[s0]
        orig_s1 = pos_map[s1]
        orig_excerpt = norm0[orig_s0:orig_s1] or excerpt
        clause_id = _clause_id_for_orig_pos(norm0, orig_s0)
        ent_refs = tuple(dict.fromkeys(_ENTITY_REF_RE.findall(orig_excerpt)))

        sent_start, sent_end = _sentence_bounds(cur, s0, s1)
        sent_slice = cur[sent_start:sent_end]
        orig_sent_start, orig_sent_end = _sentence_bounds(norm0, orig_s0, orig_s1)
        orig_sent_slice = norm0[orig_sent_start:orig_sent_end] or sent_slice

        if eff_polarity_guard:
            unsafe_cur, unsafe_tag = sentence_has_unsafe_polarity_or_role(sent_slice)
            unsafe_orig, orig_tag = sentence_has_unsafe_polarity_or_role(orig_sent_slice)
            if unsafe_cur or unsafe_orig:
                tag = unsafe_tag or orig_tag or "CONDITIONAL_OR_NEGATIVE"
                steps.append(
                    VerifiedNormalizationStep(
                        rule_id=rule_id,
                        original_span=(orig_s0, orig_s1),
                        original_excerpt=orig_excerpt,
                        normalized_excerpt=orig_excerpt,
                        validation_result="REJECTED_CONSERVATIVE",
                        ambiguity_status="AMBIGUOUS_REQUIRES_CONFIRMATION",
                        original_clause_id=clause_id,
                        original_entity_refs=ent_refs,
                        scope=scope,
                        polarity=tag,
                        semantic_equivalence_evidence="blocked_by_sentence_polarity_or_role_guard",
                        preconditions_checked=("polarity_invariance",),
                        allowed_fact_kinds=allowed_kinds,
                        forbidden_fact_kinds=forbidden_kinds,
                        layer1_verified=False,
                    )
                )
                continue

        replacement = repl(m) if callable(repl) else m.expand(repl)
        if replacement == excerpt:
            continue

        prior_verified_sent = " ".join(
            st.normalized_excerpt
            for st in steps
            if st.layer1_verified
            and st.validation_result == "VALIDATED_MEANING_PRESERVING"
            and st.original_span[0] >= orig_sent_start
            and st.original_span[1] <= orig_sent_end
        )
        ok_l1, reason_l1, checks_l1 = verify_rewrite_step_safety(
            orig_sent_slice,
            orig_excerpt,
            replacement,
            cur,
            rule_id,
            require_polarity_guard=eff_polarity_guard,
            prior_verified_text=prior_verified_sent,
        )
        if not ok_l1:
            steps.append(
                VerifiedNormalizationStep(
                    rule_id=rule_id,
                    original_span=(orig_s0, orig_s1),
                    original_excerpt=orig_excerpt,
                    normalized_excerpt=orig_excerpt,
                    validation_result="REJECTED_CONSERVATIVE",
                    ambiguity_status="AMBIGUOUS_REQUIRES_CONFIRMATION",
                    original_clause_id=clause_id,
                    original_entity_refs=ent_refs,
                    scope=scope,
                    polarity="UNSAFE_REWRITE_BLOCKED",
                    semantic_equivalence_evidence=reason_l1,
                    preconditions_checked=checks_l1,
                    allowed_fact_kinds=allowed_kinds,
                    forbidden_fact_kinds=forbidden_kinds,
                    layer1_verified=False,
                )
            )
            continue

        out_parts.append(cur[last:s0])
        out_parts.append(replacement)
        edits.append((s0, s1, replacement))
        last = s1
        changed_any = True
        steps.append(
            VerifiedNormalizationStep(
                rule_id=rule_id,
                original_span=(orig_s0, orig_s1),
                original_excerpt=orig_excerpt,
                normalized_excerpt=replacement,
                validation_result="VALIDATED_MEANING_PRESERVING",
                ambiguity_status="UNAMBIGUOUS",
                original_clause_id=clause_id,
                original_entity_refs=ent_refs,
                scope=scope,
                polarity="AFFIRMATIVE",
                semantic_equivalence_evidence=evidence,
                preconditions_checked=checks_l1,
                allowed_fact_kinds=allowed_kinds,
                forbidden_fact_kinds=forbidden_kinds,
                layer1_verified=True,
            )
        )
    if not changed_any:
        return cur, pos_map
    out_parts.append(cur[last:])
    new_cur = "".join(out_parts)
    new_map = _update_pos_map(pos_map, edits, source_text=cur)
    return new_cur, new_map


def _implicit_solid_base_in_sentence(sent: str, *, use_v2: bool = True) -> str | None:
    rx = _SOLID_TOKEN_RE if use_v2 else _SOLID_TOKEN_V1_RE
    m = rx.search(sent)
    if not m:
        return None
    left, right = m.group(0).split(".", 1)
    if len(re.findall(r"[A-Z][0-9]*'*", left)) == 1 and len(re.findall(r"[A-Z][0-9]*'*", right)) >= 3:
        return right
    if len(re.findall(r"[A-Z][0-9]*'*", left)) >= 3:
        return left
    return None


def _is_matching_prism_lateral_edge(seg: str, sentence: str) -> bool:
    """True only when `seg` pairs a base vertex and its corresponding prime vertex on a declared prism."""
    pts = re.findall(r"[A-Z][0-9]*'*", seg)
    if len(pts) != 2:
        return False
    m_solid = _SOLID_TOKEN_RE.search(sentence)
    if not m_solid:
        return False
    left, right = m_solid.group(0).split(".", 1)
    lpts = re.findall(r"[A-Z][0-9]*'*", left)
    rpts = re.findall(r"[A-Z][0-9]*'*", right)
    if len(lpts) < 3 or len(lpts) != len(rpts):
        return False
    return any({a, b} == {pts[0], pts[1]} for a, b in zip(lpts, rpts))


def _unused_point_label(text: str, preferred: tuple[str, ...] = ("G", "I", "K", "P", "Q", "H", "M", "N")) -> str:
    """Pick a single uppercase point letter guaranteed absent from `text`."""
    used = set(re.findall(r"[A-Z][0-9]*'*", text))
    for cand in preferred:
        if cand not in used and not any(u.startswith(cand) for u in used):
            return cand
    return "P0"


# ── /15 composition rules (`VN12`–`VN17`, run `grounded-geometry-language-recovery`) ──────────────────────────────────
# Each rule rewrites one closed Vietnamese construction into a canonical form the local parser AND the Source Gate already
# read and verify ("IJ, IK, IL đôi một vuông góc", "SA = 4 và SA vuông góc với đáy", "đường cao SA = 4", "Vẽ hình.", "Cho …
# có …. Tính …"). Nothing is inferred: a rule leaves the text unchanged when its precondition (one matching solid, equal
# list lengths, the same segment on both sides, no yes/no question) does not hold, and `_apply_safe_sub` blocks it in a
# conditional or negated sentence. The Source Gate then verifies the canonical text exactly as it verifies typed input.
_SEG = r"[A-Z][0-9]*'?[A-Z][0-9]*'?"
_VAL = r"(?:(?:\d+(?:,\d+)?(?:√\d+)?|√\d+)a?|a(?:√\d+)?)(?![\w'√])"
_SEG_LIST = rf"{_SEG}(?:\s*,\s*{_SEG})*(?:\s*,?\s*và\s+{_SEG})"
_VAL_LIST = rf"{_VAL}(?:\s*,\s*{_VAL})*(?:\s*,?\s*và\s+{_VAL})"
_PERP_PAIRWISE = r"(?:đôi\s+một\s+vuông\s+góc(?:\s+với\s+nhau)?|vuông\s+góc\s+(?:với\s+nhau\s+)?từng\s+đôi(?:\s+một)?)"
_PERP_TARGET = r"(?:(?:mặt\s+phẳng\s+)?\([A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,3}\)|mặt\s+phẳng\s+đáy|(?:mặt\s+)?đáy)"
_SOLID_PHRASE = (r"(?:(?:khối|hình)\s+)?(?:tứ\s+diện|chóp|lăng\s+trụ(?:\s+đứng)?|hộp(?:\s+chữ\s+nhật)?|lập\s+phương)(?:\s+(?:tam\s+giác|tứ\s+giác))?"
                 r"\s+[A-Z][0-9]*'?(?:\.?[A-Z][0-9]*'?)+")


def _items(s: str, item: str) -> list[str]:
    return re.findall(item, s)


def _tetra_labels(text: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(
        r"(?i:tứ\s+diện(?:\s+đều)?)\s+([A-Z]\.?[A-Z]{3})(?:\s*(?:,|và)\s*(?:(?:hình|khối)\s+)?(?:tứ\s+diện\s+)?([A-Z]\.?[A-Z]{3}))?(?![A-Z0-9'])",
        text,
    ):
        out.append(m.group(1).replace(".", ""))
        if m.group(2):
            out.append(m.group(2).replace(".", ""))
    return out


def _declared_solids(text: str) -> set[str]:
    out: set[str] = set()
    for m in re.finditer(
        r"(?i:tứ\s+diện(?:\s+đều)?|tu\s+dien(?:\s+deu)?|"
        r"chóp(?:\s+(?:tam\s+giác|tứ\s+giác|đều))*|chop(?:\s+(?:tam\s+giac|tu\s+giac|deu))*|"
        r"lăng\s+trụ(?:\s+(?:đứng|đều|xiên|tam\s+giác|tứ\s+giác))*|lang\s+tru(?:\s+(?:dung|deu|xien|tam\s+giac|tu\s+giac))*|"
        r"(?:hình|khối|hinh|khoi)\s+(?:hộp(?:\s+chữ\s+nhật)?|hop(?:\s+chu\s+nhat)?)|"
        r"lập\s+phương|lap\s+phuong)\s+"
        r"([A-Z][0-9]*'?(?:\.?[A-Z0-9']+){3,7})(?:\s*(?:,|và|va)\s*([A-Z][0-9]*'?(?:\.?[A-Z0-9']+){3,7}))?(?![A-Z0-9'])",
        text,
    ):
        out.add(m.group(1).replace(".", ""))
        if m.group(2):
            out.add(m.group(2).replace(".", ""))
    return out


def _unique_solid_descriptor(text: str) -> tuple[str, str] | None:
    """Return `(kind_vn, notation)` when `text` declares exactly one solid unambiguously."""
    if not _has_unique_declared_solid(text):
        return None
    m = re.search(
        r"(?P<kind>(?i:tứ\s+diện(?:\s+đều)?|chóp(?:\s+(?:tam\s+giác|tứ\s+giác|đều))*"
        r"|lăng\s+trụ(?:\s+(?:đứng|đều|xiên|tam\s+giác|tứ\s+giác))*"
        r"|hộp(?:\s+chữ\s+nhật)?|lập\s+phương))\s+"
        r"(?P<not>[A-Z][0-9]*'?(?:\.?[A-Z0-9']+){3,7})(?![A-Z0-9'])",
        text,
    )
    if not m:
        return None
    k_low = re.sub(r"\s+", " ", m.group("kind").lower()).strip()
    if "lập phương" in k_low:
        kind_vn = "lập phương"
    elif "hộp chữ nhật" in k_low:
        kind_vn = "hộp chữ nhật"
    elif "hộp" in k_low:
        kind_vn = "hộp"
    elif "lăng trụ" in k_low:
        kind_vn = "lăng trụ"
    elif "tứ diện" in k_low:
        kind_vn = "tứ diện"
    else:
        kind_vn = "chóp"
    return kind_vn, m.group("not")


def _apply_v15_composition(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
    use_v4: bool = False,
) -> tuple[str, list[int]]:
    """`VN12`–`VN17`: closed compositional constructions → canonical premises / requests (see block comment above)."""
    text = cur

    # VN12a "ba cạnh xuất phát từ (đỉnh) P đôi một vuông góc" in the ONE declared tetrahedron that contains P
    def _repl_edges_from(m: re.Match[str]) -> str:
        if not _has_unique_declared_solid(text):
            return m.group(0)
        p = m["p"]
        tets = sorted({t for t in _tetra_labels(text) if p in t})
        if len(tets) != 1:
            return m.group(0)
        others = [x for x in re.findall(r"[A-Z][0-9]*'?", tets[0]) if x != p]
        return f"{p}{others[0]}, {p}{others[1]}, {p}{others[2]} đôi một vuông góc"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN12_EDGES_FROM_VERTEX_PAIRWISE_PERP",
        pattern=re.compile(rf"(?:ba|các)\s+cạnh\s+(?:xuất\s+phát\s+)?từ\s+(?:đỉnh\s+)?(?P<p>[A-Z][0-9]*'?)\s+{_PERP_PAIRWISE}",
                           re.UNICODE),
        repl=_repl_edges_from, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="three_edges_from_one_vertex_of_the_declared_tetrahedron")

    # VN12b "các góc XPY, YPZ, ZPX (đều) (là góc) vuông" — three angles at P covering the three pairs of {X, Y, Z}
    def _repl_right_angles(m: re.Match[str]) -> str:
        angs = re.findall(r"([A-Z])([A-Z])([A-Z])", m["angs"])
        if len(angs) != 3 or len({a[1] for a in angs}) != 1:
            return m.group(0)
        p = angs[0][1]
        pairs = {frozenset((a[0], a[2])) for a in angs}
        legs = sorted({x for pr in pairs for x in pr})
        if len(pairs) != 3 or len(legs) != 3 or p in legs:
            return m.group(0)
        return f"{p}{legs[0]}, {p}{legs[1]}, {p}{legs[2]} đôi một vuông góc"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN12_THREE_RIGHT_ANGLES_AT_VERTEX",
        pattern=re.compile(r"(?:các|ba)\s+góc\s+(?P<angs>[A-Z]{3}\s*,\s*[A-Z]{3}\s*,?\s*(?:và\s+)?[A-Z]{3})\s+"
                           r"(?:đều\s+)?(?:là\s+)?(?:(?:các\s+)?góc\s+)?vuông(?![\w])", re.UNICODE),
        repl=_repl_right_angles, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="three_right_angles_at_one_vertex")

    # VN13 one segment, two predicates (length and perpendicularity) — the SAME segment carries both
    def _len_perp(seg: str, val: str, tgt: str) -> str:
        return f"{seg} = {val} và {seg} vuông góc với {tgt}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN13_SEG_LENGTH_AND_PERP",
        pattern=re.compile(
            rf"(?:cạnh\s+(?:bên\s+)?)?(?P<s>{_SEG})\s+"
            + (r"(?:=\s*|(?:dài|có\s+độ\s+dài)\s+(?:bằng\s+|là\s+)?)" if use_v4 else r"(?:dài|có\s+độ\s+dài)\s+(?:bằng\s+|là\s+)?")
            + rf"(?P<v>{_VAL})\s+và\s+vuông\s+góc\s+với\s+(?P<t>{_PERP_TARGET})",
            re.UNICODE,
        ),
        repl=lambda m: _len_perp(m["s"], m["v"], m["t"]), steps=steps, skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY", evidence="coordinated_predicates_of_one_segment")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN13_SEG_PERP_AND_LENGTH",
        pattern=re.compile(rf"(?:cạnh\s+(?:bên\s+)?)?(?P<s>{_SEG})\s+(?:vừa\s+)?vuông\s+góc\s+với\s+(?P<t>{_PERP_TARGET})"
                           rf"\s*(?:,\s*)?(?:và|vừa|đồng\s+thời)\s+(?:có\s+)?(?:độ\s+dài|dài)\s+(?:bằng\s+|là\s+)?(?P<v>{_VAL})",
                           re.UNICODE),
        repl=lambda m: f"{m['s']} vuông góc với {m['t']} và {m['s']} = {m['v']}", steps=steps,
        skip_if_cond_or_neg=True, scope="LOCAL_ENTITY", evidence="coordinated_predicates_of_one_segment")

    def _repl_same_seg_eq(m: re.Match[str]) -> str:
        if m["s"] != m["s2"]:
            return m.group(0)
        return f"{m['s']} vuông góc với {m['t']} và {m['s']} = {m['v']}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN13_SEG_PERP_DONG_THOI_EQ",
        pattern=re.compile(rf"(?P<s>{_SEG})\s+vuông\s+góc\s+với\s+(?P<t>{_PERP_TARGET})\s*,\s*đồng\s+thời\s+"
                           rf"(?P<s2>{_SEG})\s*=\s*(?P<v>{_VAL})", re.UNICODE),
        repl=_repl_same_seg_eq, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="coordinated_predicates_of_one_segment")

    def _repl_altitude_named(m: re.Match[str]) -> str:
        s2 = m.groupdict().get("s2")
        if s2 is not None and s2 != m["s"]:
            return m.group(0)
        return f"đường cao {m['s']} = {m['v']}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN13_SEG_IS_ALTITUDE_WITH_LENGTH",
        pattern=re.compile(rf"(?P<s>{_SEG})\s+là\s+(?:đường\s+cao|chiều\s+cao)\s*(?:(?:,\s*|\s+và\s+)(?P<s2>{_SEG})\s*=\s*"
                           rf"|\s+(?:dài|có\s+độ\s+dài|bằng)\s+(?:là\s+)?)(?P<v>{_VAL})", re.UNICODE),
        repl=_repl_altitude_named, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="named_altitude_with_its_length")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN13_ALTITUDE_IS_SEG_WITH_LENGTH",
        pattern=re.compile(rf"đường\s+cao\s+(?:của\s+(?:hình|khối)\s+chóp\s+)?là\s+(?P<s>{_SEG})\s*(?:,\s*|\s+và\s+)"
                           rf"(?P<s2>{_SEG})\s*=\s*(?P<v>{_VAL})", re.UNICODE),
        repl=_repl_altitude_named, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="named_altitude_with_its_length")

    # VN13c "chiều cao (hình) chóp bằng V và chân đường cao trùng với (điểm) P" — apex of the ONE declared pyramid with P
    def _repl_height_foot(m: re.Match[str]) -> str:
        pyr = [x for x in re.findall(r"chóp\s+([A-Z][0-9]*'?)\.([A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,5})", text)
               if m["p"] in re.findall(r"[A-Z][0-9]*'?", x[1])]
        if len(pyr) != 1:
            return m.group(0)
        return f"đường cao {pyr[0][0]}{m['p']} = {m['v']}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN13_PYRAMID_HEIGHT_WITH_FOOT",
        pattern=re.compile(rf"chiều\s+cao\s+(?:của\s+)?(?:(?:hình|khối)\s+)?chóp\s+(?:bằng|là)\s+(?P<v>{_VAL})\s+và\s+"
                           r"chân\s+đường\s+cao\s+trùng\s+với\s+(?:điểm\s+)?(?P<p>[A-Z][0-9]*'?)(?![\w'])", re.UNICODE),
        repl=_repl_height_foot, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="pyramid_altitude_from_its_stated_foot")

    # VN14 values distributed over a list, in order; unequal lengths ⇒ unchanged (never guessed)
    def _assign(segs: list[str], vals: list[str]) -> str | None:
        return ", ".join(f"{s} = {v}" for s, v in zip(segs, vals)) if len(segs) == len(vals) >= 2 else None

    def _repl_respective(m: re.Match[str]) -> str:
        segs, vals = _items(m["segs"], _SEG), _items(m["vals"], _VAL)
        out = _assign(segs, vals)
        if out is None:
            return m.group(0)
        if m.groupdict().get("legs"):
            # "hai cạnh góc vuông X, Y" is dropped only when the text states the right angle at their common vertex
            common = set(segs[0]) & set(segs[1]) if len(segs) == 2 else set()
            if len(common) != 1 or not re.search(
                    rf"vuông(?:\s+cân)?\s+(?:tại|ở)\s+(?:đỉnh\s+)?{re.escape(next(iter(common)))}(?![\w'])", text):
                return m.group(0)
        mid = m.groupdict().get("mid")
        return f"{m['segs']} đôi một vuông góc, {out}" if mid else out

    resp = r"(?:lần\s+lượt|tương\s+ứng|theo\s+thứ\s+tự)"
    resp_verb_pat = (
        rf"(?:{resp}\s+(?:là\s+|bằng\s+|dài\s+)?|(?:là|bằng)\s+{resp}\s+)"
        if use_v4
        else rf"(?:{resp}\s+(?:là\s+|bằng\s+)?|(?:là|bằng)\s+{resp}\s+)"
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN14_RESPECTIVE_VALUES",
        pattern=re.compile(
            rf"(?:(?P<legs>hai\s+cạnh\s+góc\s+vuông)\s+|(?:độ\s+dài|các\s+cạnh|các\s+đoạn(?:\s+thẳng)?|ba\s+cạnh|hai\s+cạnh)\s+)?"
            rf"(?P<segs>{_SEG_LIST}|{_SEG}(?:\s*,\s*{_SEG})+)"
            rf"(?:\s+(?P<mid>{_PERP_PAIRWISE}))?\s*(?:,\s*|\s+và\s+)?(?:\s*có\s+)?"
            rf"(?:\s*(?:độ\s+dài|dài))?\s*{resp_verb_pat}"
            rf"(?P<vals>{_VAL_LIST}|{_VAL}(?:\s*,\s*{_VAL})+)", re.UNICODE),
        repl=_repl_respective, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY_LIST",
        evidence="ordered_list_value_alignment_with_equal_lengths")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN14_LIST_LENGTHS_IN_ORDER",
        pattern=re.compile(
            rf"(?:(?P<legs>hai\s+cạnh\s+góc\s+vuông)\s+)?(?P<segs>{_SEG}(?:\s*,\s*|\s+và\s+){_SEG})\s+(?:dài|có\s+độ\s+dài)\s+"
            rf"(?P<vals>{_VAL}(?:\s*,\s*|\s+và\s+){_VAL})(?![\w'])", re.UNICODE),
        repl=_repl_respective, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY_LIST",
        evidence="two_segments_two_lengths_in_order")

    def _repl_legs_assigned(m: re.Match[str]) -> str:
        pts1 = re.findall(r"[A-Z][0-9]*'?", m["s1"])
        pts2 = re.findall(r"[A-Z][0-9]*'?", m["s2"])
        common = set(pts1) & set(pts2) if len(pts1) == 2 and len(pts2) == 2 and pts1 != pts2 else set()
        if len(common) != 1 or not re.search(
                rf"vuông(?:\s+cân)?\s+(?:tại|ở)\s+(?:đỉnh\s+)?{re.escape(next(iter(common)))}(?![\w'])", text):
            return m.group(0)
        return f"{m['s1']} = {m['v1']} và {m['s2']} = {m['v2']}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN14_LEGS_ASSIGNED_IN_ORDER",
        pattern=re.compile(
            rf"hai\s+cạnh\s+góc\s+vuông\s+(?:(?:lần\s+lượt|tương\s+ứng|theo\s+thứ\s+tự)\s+)?"
            rf"(?:có\s+độ\s+dài|độ\s+dài|dài|là|bằng)\s+"
            rf"(?P<s1>{_SEG})\s*=\s*(?P<v1>{_VAL})\s*(?:,\s*|\s+và\s+)(?P<s2>{_SEG})\s*=\s*(?P<v2>{_VAL})(?![\w'])",
            re.UNICODE,
        ),
        repl=_repl_legs_assigned, steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY_LIST",
        evidence="right_triangle_leg_assignments_with_right_angle_witness",
    )

    # VN15 "chiều cao (của) (hình/khối) lăng trụ (đứng …) bằng/là/= V" → the form the parser reads
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN15_PRISM_HEIGHT_FORM",
        pattern=re.compile(r"chiều\s+cao\s+(?:của\s+)?(?:(?:hình|khối)\s+)?lăng\s+trụ(?:\s+đứng)?"
                           r"(?:\s+[A-Z][0-9]*'?(?:\.?[A-Z][0-9]*'?)+)?\s*(?:bằng|là|=)\s*(?=" + _VAL + ")", re.UNICODE),
        repl="chiều cao của lăng trụ là ", steps=steps, skip_if_cond_or_neg=True, scope="LOCAL_ENTITY",
        evidence="prism_height_surface_form")

    # VN16 a sentence that is only a bare drawing request, when exactly one solid is declared
    def _repl_bare_request(m: re.Match[str]) -> str:
        return f"{m['pre']}Vẽ hình." if len(_declared_solids(text)) == 1 else m.group(0)

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN16_BARE_SIMULATION_REQUEST",
        pattern=re.compile(r"(?P<pre>(?:^|(?<=[.!?;])\s*))(?:em\s+)?(?:hãy\s+)?(?:mô\s+phỏng|dựng(?:\s+hình)?|vẽ(?:\s+hình)?)"
                           r"(?:\s+(?:giúp|cho)\s+(?:em|mình|tôi))?(?:\s+theo\s+(?:lời\s+)?đề(?:\s+bài)?)?"
                           r"(?:\s+(?:nhé|nha|ạ|với))?\s*[.!]?\s*$", re.IGNORECASE | re.UNICODE | re.MULTILINE),
        repl=_repl_bare_request, steps=steps, skip_if_cond_or_neg=True, scope="REQUEST",
        evidence="bare_request_bound_to_the_only_declared_solid")

    # VN17 a request whose object is followed by the solid and its premises → "Cho <solid> <lead> P. <request>."
    def _repl_question_first(m: re.Match[str]) -> str:
        if _YES_NO_RE.search(m.group(0)) or re.search(r"\bthay\s+đổi\b|\bbất\s+kì\b|\bbất\s+kỳ\b", m.group(0)):
            return m.group(0)
        req, obj, prep, solid, lead, prem = m["req"], m["obj"].strip(), m["prep"], m["solid"], m["lead"], m["prem"].strip()
        if re.fullmatch(_SEG, obj):  # a bare segment asked first ("tính SB biết …") asks for its length
            obj, prep = f"độ dài {obj}", "bare_segment"
        elif use_v4 and re.fullmatch(rf"đường\s+chéo\s+{_SEG}", obj, re.IGNORECASE):
            obj = re.sub(r"^đường\s+chéo\s+", "độ dài ", obj, flags=re.IGNORECASE)
        if re.match(r"(?i:chóp|hộp|lập\s+phương)\b", solid):  # the declaration needs its noun ("Cho hình chóp S.ABCD")
            solid = f"hình {solid}"
        asked = f"{obj} {solid}" if not prep else obj
        req_c = req[0].upper() + req[1:]
        return f"Cho {solid} {lead} {prem}. {req_c} {asked}."

    vn17_obj_nouns = (
        r"thể\s+tích|diện\s+tích|độ\s+dài|khoảng\s+cách|đường\s+chéo"
        if use_v4
        else r"thể\s+tích|diện\s+tích|độ\s+dài|khoảng\s+cách"
    )
    if use_v4:
        def _repl_biet_sol_la(m: re.Match[str]) -> str:
            if _YES_NO_RE.search(m.group(0)) or re.search(r"\bthay\s+đổi\b|\bbất\s+kì\b|\bbất\s+kỳ\b", m.group(0)):
                return m.group(0)
            req = m["req"].strip()
            obj = m["obj"].strip()
            kind = re.sub(r"\s+", " ", m["kind"].strip())
            if not re.match(r"^(?:hình|khối)\b", kind, re.IGNORECASE):
                kind = f"hình {kind}"
            solid = f"{kind} {m['not'].strip()}"
            req_c = req[0].upper() + req[1:]
            return f"Cho {solid} {m['conj']} {m['prem'].strip()}. {req_c} {obj}."

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map, rule_id="P4_QUESTION_FIRST_BIET_SOL_LA",
            pattern=re.compile(
                r"(?:^|(?<=[.!?]\s))(?P<req>(?:(?:em\s+)?hãy\s+)?(?:tính|tìm|xác\s+định|cho\s+biết))\s+"
                r"(?P<obj>(?:(?!\.\s)[^?!])+?)\s+\bbiết(?:\s+rằng)?\s+"
                r"(?P<not>[A-Z][0-9]*'?(?:\.?[A-Z0-9']+){2,})\s+là\s+"
                r"(?P<kind>(?:(?:hình|khối)\s+)?(?:chóp(?:\s+(?:tam\s+giác|tứ\s+giác|đều))*|tứ\s+diện(?:\s+(?:đều|vuông))?|lăng\s+trụ(?:\s+(?:đứng|đều|xiên|tam\s+giác|tứ\s+giác))*|hộp(?:\s+chữ\s+nhật)?|lập\s+phương))\s+"
                r"(?P<conj>có|với)\s+(?P<prem>(?:(?!\.\s)[^?!])+?)\s*[.!]?\s*$",
                re.IGNORECASE | re.UNICODE | re.MULTILINE,
            ),
            repl=_repl_biet_sol_la, steps=steps, skip_if_cond_or_neg=True, scope="CLAUSE_REORDER",
            evidence="question_first_biet_solid_la_reordered_premises_first",
        )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN17_QUESTION_FIRST_WITH_PREMISES",
        pattern=re.compile(
            rf"(?:^|(?<=[.!?]\s))(?:(?:giúp|giùm)\s+(?:em|mình|tôi|tớ)\s+|(?:em|mình|tôi|tớ)\s+(?:cần|muốn)\s+)?"
            rf"(?P<req>(?:(?:em\s+)?hãy\s+)?(?:tính|tìm|xác\s+định|cho\s+biết))(?:\s+(?:giùm|giúp|hộ)(?:\s+(?:em|mình|tôi|tớ))?)?\s+"
            rf"(?P<obj>(?:{vn17_obj_nouns})[^.!?]*?|{_SEG}(?=\s+(?:biết|với)\b))\s*,?\s*(?:(?P<prep>của|trong)\s+|biết\s+(?={_SOLID_PHRASE}\s+có\b))?"
            rf"(?P<solid>{_SOLID_PHRASE})\s*,?\s+(?P<lead>có|biết(?:\s+rằng)?|với)\s+(?P<prem>[^.!?]+?)\s*[.!]?\s*$",
            re.IGNORECASE | re.UNICODE | re.MULTILINE),
        repl=_repl_question_first, steps=steps, skip_if_cond_or_neg=True, scope="SENTENCE_ORDER",
        evidence="question_first_sentence_reordered_premises_first")
    return cur, pos_map


def _apply_v3_pre_closure(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
    use_v4: bool = False,
) -> tuple[str, list[int]]:
    """Pre-v2 AXO HYBRID /9 closure rules (`VN06`–`VN11`), strictly non-conditional & non-negated."""
    if use_v4:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN02_COLLOQUIAL_HELP_OPENER",
            pattern=re.compile(
                r"^\s*(?:Mọi\s+người\s+ơi(?:\s*[,:!-])?\s*)?(?:giúp|giùm)\s+(?:em|mình|tôi|tớ)(?:\s+với)?\s*[,:]\s*",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="",
            steps=steps,
            count=1,
            skip_if_cond_or_neg=True,
            scope="CONVERSATIONAL_OPENER",
            evidence="strip_leading_help_opener",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_DROP_HELP_AFTER_VERB",
            pattern=re.compile(
                r"\b(Tính|Tìm|Xác\s+định)\s+(?:giúp|giùm|hộ)(?:\s+(?:mình|em|tôi|tớ))?\s+",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"\1 ",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="CONVERSATIONAL_OPENER",
            evidence="strip_polite_help_after_goal_verb",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN02_PEDAGOGICAL_PAREN_NOTE",
            pattern=re.compile(
                r"\s*\(\s*(?i:hình\s+vẽ\s+minh\s+họa|như\s+hình\s+vẽ|hình\s+minh\s+họa|minh\s+họa|giả\s+thiết\s+chuẩn\s+bị|tham\s+khảo)[^()A-Z0-9=⊥∥√°/]*\)",
                re.UNICODE,
            ),
            repl="",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="CONVERSATIONAL_OPENER",
            evidence="strip_non_mathematical_pedagogical_parenthetical",
        )
    # General conversational/classroom wrappers & trailing polite discourse particles (strictly non-conditional/non-negated)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_COLLOQUIAL_OPENER",
        pattern=re.compile(
            r"^\s*(?:Trong\s+không\s+gian(?!\s+(?:tọa\s+độ|Oxyz))\s*(?:,\s*|\s+(?=(?:cho|xét)\b))"
            r"|(?:Mình|Em|Tôi|Tớ)\s+có\s+bài(?:\s+(?:toán|tập|này))?\s*[:,-]\s*"
            r"|(?:Thầy|Cô)\s+(?:cho|giao)\s+bài(?:\s+này)?\s*[:,-]\s*"
            r"|(?:Bạn|Anh|Chị|Thầy|Cô|Axo|Mọi\s+người)\s+ơi(?:\s*[,:!-])?\s*"
            r"|(?:Ai|Bạn\s+nào|Mọi\s+người)\s+(?:giải|giúp)[^:.?!]{0,30}:\s*"
            r"|Bài\s+này[^:.?!]{0,30}:\s*"
            r"|Đề(?:\s+bài)?\s*:\s*"
            r"|(?:Giúp|Giùm)\s+(?:mình|em|tôi|tớ)(?:\s+với)?\s*:\s*"
            r"|Cho\s+(?:mình|em|tôi|tớ)\s+hỏi\s*[:,-]\s*)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CONVERSATIONAL_OPENER",
        evidence="strip_non_mathematical_colloquial_opener",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_SPATIAL_EXISTENTIAL_OPENER",
        pattern=re.compile(
            r"^\s*Trong\s+không\s+gian(?!\s+(?:tọa\s+độ|Oxyz))\s+có\s+"
            r"(?=(?:một\s+)?(?:(?:hình|khối)\s+)?(?:chóp|lăng\s+trụ|hộp|lập\s+phương|tứ\s+diện|nón|trụ|cầu)(?!\w))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="Cho ",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CONVERSATIONAL_OPENER",
        evidence="normalize_spatial_existential_opener_to_cho",
    )

    def _repl_declaration(m: re.Match[str]) -> str:
        noun = re.sub(r"\s+", " ", m.group("noun"))
        kind = m.group("kind") or ("" if noun in ("lăng trụ", "tứ diện") else "hình")
        return f"Cho {kind + ' ' if kind else ''}{noun}"

    # run local-first-cutover-acceptance: a solid declared without "Cho" ("lập phương ABCD.A'B'C'D' cạnh 6 …",
    # "Cho em hỏi lăng trụ đứng …") is the same declaration; only the sentence-initial solid noun is touched.
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_DECLARATION_WITHOUT_CHO",
        pattern=re.compile(
            r"^\s*(?:Cho\s+(?:mình|em|tôi|tớ)\s+hỏi\s+|Có\s+(?:cái|một)\s+)?(?:(?P<kind>hình|khối)\s+)?(?P<noun>chóp|lăng\s+trụ|hộp|lập\s+phương|tứ\s+diện)"
            r"(?=\s+(?:đứng\s+|đều\s+|chữ\s+nhật\s+|tam\s+giác\s+|tứ\s+giác\s+)*[A-Z])",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_declaration,
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="solid_declaration_without_cho",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_CAPITALIZE_OPENER",
        pattern=re.compile(
            r"^(cho)\s+(?=(?:hình|khối|lăng\s+trụ|tứ\s+diện|hộp|lập\s+phương|chóp)\b)",
            re.UNICODE,
        ),
        repl="Cho ",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="capitalize_sentence_initial_cho",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_COLLOQUIAL_PARTICLE_TAIL",
        pattern=re.compile(
            r"(?:\s+(?:giúp\s+(?:mình|em|tôi|tớ|thầy|cô|bạn|con)(?:\s+với)?|vậy\s+ạ|nhỉ|nha|nhé|ạ|vậy))+(?=\s*(?:[,.;?!]|$))"
            if use_v4
            else r"(?:\s+(?:giúp\s+(?:mình|em|tôi|tớ)(?:\s+với)?|vậy\s+ạ|nha|nhé|ạ|vậy))+(?=\s*(?:[,.;?!]|$))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CONVERSATIONAL_OPENER",
        evidence="strip_non_mathematical_polite_discourse_particle",
    )
    if use_v4:
        def _repl_final_voi(m: re.Match[str]) -> str:
            body = m.group("body")
            if re.search(r"(?:góc|song\s+song|trùng|cắt|bằng|vuông)\s*$", body, re.IGNORECASE | re.UNICODE):
                return m.group(0)
            return f"{body}{m.group('end')}"

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_COLLOQUIAL_FINAL_VOI",
            pattern=re.compile(
                r"(?P<body>(?:^|(?<=[.!?]\s))(?:(?:Em|Mình|Tôi|Tớ)\s+)?(?:Hãy\s+)?(?:Vẽ|Dựng|Mô\s+phỏng|Tính|Tìm)\b(?:[^!?]|\.(?=[A-Z0-9']))*?)\s+với(?P<end>\s*(?:[.!?](?=\s|$)|$))",
                re.IGNORECASE | re.UNICODE | re.MULTILINE,
            ),
            repl=_repl_final_voi,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="CONVERSATIONAL_OPENER",
            evidence="strip_sentence_final_voi_particle_on_request",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_CUBE_EDGE_BEFORE_NAME",
            pattern=re.compile(
                rf"\b((?:hình|khối)\s+lập\s+phương)\s+(?:có\s+)?cạnh\s+(?:bằng\s+|là\s+|=\s*)?(?P<val>{_VAL})\s+"
                rf"(?:có\s+)?(?:tên(?:\s+là)?|gọi\s+là|kí\s+hiệu(?:\s+là)?)\s+(?P<lbl>(?:[A-Z][0-9]*'*){{4}}\.(?:[A-Z][0-9]*'*){{4}})(?![\w'])",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"\1 \g<lbl> có cạnh bằng \g<val>",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="LOCAL_ENTITY",
            evidence="reorder_cube_edge_before_solid_label",
        )

        def _repl_unwrap_paren_base(m: re.Match[str]) -> str:
            solid = m.group("solid")
            base = m.group("base")
            p0, p1 = solid.split(".", 1)
            if base not in (p0, p1):
                return m.group(0)
            return f"{solid} có {m.group('inner').strip()}, "

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_UNWRAP_PAREN_BASE",
            pattern=re.compile(
                r"(?P<solid>(?:[A-Z][0-9]*'*){3,6}\.(?:[A-Z][0-9]*'*){3,6})\s*\(\s*"
                r"(?P<inner>(?:mặt\s+)?đáy\s+(?P<base>(?:[A-Z][0-9]*'*){3,6})\s+là\s+[^()]+?)\s*\)\s*(?:có|với)\s+",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=_repl_unwrap_paren_base,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="unwrap_parenthesized_base_shape_matching_solid",
        )
    # Pairwise perpendicular colloquial variants ("ba cạnh AB, AC, AD đôi một vuông góc với nhau" / "vuông góc đôi một")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN12_PAIRWISE_PERP_CANON",
        pattern=re.compile(
            rf"(?:(?:ba|các)\s+cạnh\s+)?(?P<e1>{_SEG})\s*,\s*(?P<e2>{_SEG})\s*(?:,\s*|\s+và\s+)(?P<e3>{_SEG})\s+"
            r"(?:đôi\s+một\s+vuông\s+góc\s+với\s+nhau|vuông\s+góc\s+(?:với\s+nhau\s+)?đôi\s+một)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\g<e1>, \g<e2>, \g<e3> đôi một vuông góc",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="canonical_pairwise_perpendicular_wording",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN12_DROP_BA_CANH_PAIRWISE",
        pattern=re.compile(
            rf"\b(?:ba|các)\s+cạnh\s+(?=(?:{_SEG})\s*,\s*(?:{_SEG})\s*(?:,\s*|\s+và\s+)(?:{_SEG})\s+đôi\s+một\s+vuông\s+góc\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="drop_redundant_ba_canh_before_pairwise_perp",
    )
    # Premise lead "Cho biết AB = 1, ..." (strictly requires `=` assignment — never touches "Cho biết thể tích...")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_CHO_BIET_PREMISE",
        pattern=re.compile(
            rf"(?:^|(?<=[.!?]\s))Cho\s+biết\s+(?={_SEG}\s*=)",
            re.UNICODE,
        ),
        repl="Biết ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="canonical_premise_lead_biet_before_equality",
    )
    # Embedded simulation declaration with colloquial lead/premises ("Vẽ giúp mình hình lập phương ABCD.A'B'C'D' cạnh 6.")
    def _repl_embedded_sim(m: re.Match[str]) -> str:
        if re.search(r"\b(?:tính|tìm|xác\s+định|bao\s+nhiêu|bằng\s+mấy)\b", m.group(0), re.IGNORECASE):
            return m.group(0)
        solid_np = m.group("solid").strip()
        prem_np = m.group("prem").strip().rstrip(".! ")
        if prem_np.lower().startswith("cạnh ") and not prem_np.lower().startswith("cạnh bên"):
            prem_np = f"có {prem_np}"
        return f"Cho {solid_np} {prem_np}. Vẽ {solid_np}."

    emb_help = (
        r"(?:(?:cho|giúp|giùm)(?:\s+(?:mình|em|tôi|tớ))?\s+)?"
        if use_v4
        else r"(?:giúp(?:\s+(?:mình|em|tôi|tớ))?\s+)?"
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN16_EMBEDDED_SIM_WITH_PREMISES",
        pattern=re.compile(
            r"^(?:(?:Em|Mình|Tôi|Tớ)\s+)?(?:Hãy\s+)?(?:Vẽ|Dựng|Mô\s+phỏng)\s+"
            + emb_help
            + r"(?P<solid>(?:hình|khối)\s+(?:lập\s+phương|hộp(?:\s+chữ\s+nhật)?|"
            r"chóp(?:\s+(?:tam\s+giác|tứ\s+giác|đều))*|"
            r"lăng\s+trụ(?:\s+(?:đứng|đều|tam\s+giác|tứ\s+giác))*|"
            r"tứ\s+diện(?:\s+đều)?)\s+[A-Z0-9'.]+)\s+"
            r"(?P<prem>(?:có|với|cạnh)\s+[^.?!]+?)\s*[.!]?\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_embedded_sim,
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="REQUEST",
        evidence="decompose_embedded_simulation_declaration_into_premise_and_request",
    )

    if use_v4:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_CON_ADDITIVE",
            pattern=re.compile(
                r",\s*còn\s+(?=(?:(?:ba|các|hai)\s+(?:cạnh|đoạn(?:\s+thẳng)?)|cạnh(?:\s+bên)?|đoạn(?:\s+thẳng)?|[A-Z][0-9']*'?[A-Z][0-9']*'?)\b)",
                re.UNICODE,
            ),
            repl=", ",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="CONTRASTIVE_FACT",
            evidence="non_conditional_additive_con_clause",
        )
    cur, pos_map = _apply_v15_composition(cur, norm0=norm0, pos_map=pos_map, steps=steps, use_v4=use_v4)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_STRIP_COURTESY_HEADER_COLON",
        pattern=re.compile(
            r"^(?:Thưa\s+(?:thầy|cô|bạn)[^:]{0,40}|Câu\s+hỏi[^:]{0,40}|Bài\s+(?:toán|tập)[^:]{0,30}|Nhờ\s+giải[^:]{0,30}):\s*(?=(?:Cho|Một|Hình|Lăng|Tứ)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="TYPOGRAPHY",
        evidence="strip_conversational_prefix_header",
    )
    # Guard whole-text safety for structural reordering (`Nếu`, negation)
    # 1. Question-first reordering (`VN10`): "... , biết <SOLID is ...>?"
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_QUESTION_FIRST_DISTANCE",
        pattern=re.compile(
            r"^(?:Hỏi\s+)?(?:điểm\s+)?([A-Z][0-9']*'?)\s+cách\s+(?:mặt\s+phẳng\s+)?\(([A-Z0-9']{3,6})\)\s+(?:một\s+khoảng\s+)?(?:bằng\s+)?bao\s+nhiêu\s*,\s*biết\s+((?:[A-Z][0-9']*'?){3,6}\.(?:[A-Z][0-9']*'?){3,6})\s+là\s+(hình\s+lập\s+phương|hình\s+hộp\s+chữ\s+nhật)(?:\s+có)?\s+cạnh(?:\s+bằng)?\s+([^\s,.;:!?]+)\s*\??$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \4 \3 có cạnh bằng \5. Tính khoảng cách từ điểm \1 đến mặt phẳng (\2).",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="canonical_premise_before_question",
    )

    def _repl_q_first_general(m: re.Match[str]) -> str:
        goal_part = m.group(1).strip().rstrip(".? ")
        prem_part = m.group(2).strip().rstrip(".? ")
        prem_part = re.sub(r"^(?:hãy\s+)?cho\s+", "", prem_part, flags=re.IGNORECASE | re.UNICODE)
        if not re.match(r"^(?:Tứ\s+diện|Hình\s+|Khối\s+|Lăng\s+trụ|Cho\s+)", prem_part, re.IGNORECASE | re.UNICODE):
            return m.group(0)
        if not re.match(r"^Cho\s+", prem_part, re.IGNORECASE | re.UNICODE) and not re.match(r"^Tứ\s+diện\b", prem_part, re.IGNORECASE | re.UNICODE):
            prem_part = f"Cho {prem_part[0].lower()}{prem_part[1:]}"
        return f"{prem_part}. Tính {goal_part}."

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_QUESTION_FIRST_GENERAL",
        pattern=re.compile(
            r"^(?:(?:Em|Mình|Tôi|Tớ)\s+)?(?:(?:cần|muốn)\s+)?(?:Hãy\s+)?(?:tính|tìm|xác\s+định)\s+((?:[A-Z0-9']+\.[A-Z0-9']+|[^.?!])+?)\s*,\s*biết\s+(?:rằng\s+)?([^?!]*?(?:hình\s+chóp|khối\s+chóp|lăng\s+trụ|hình\s+hộp|khối\s+hộp|hình\s+lập\s+phương|khối\s+lập\s+phương|tứ\s+diện)[^?!]+?)\s*[.?]?\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_q_first_general,
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="canonical_premise_before_question",
    )

    # 2. Casual question forms handled BEFORE v2 `VN05_SEG_BANG` eats `bằng mấy`
    # Non-conditional colloquial discourse "thì <metric question>?" (strictly blocked if ANY conditional/negation/yes-no exists)
    def _repl_noncond_thi(m: re.Match[str]) -> str:
        if re.search(
            r"\b(?:nếu|giả\s+sử|giả\s+định|trong\s+trường\s+hợp|xét\s+trường\s+hợp|với\s+điều\s+kiện|trừ\s+khi|hễ|thay\s+đổi|coi\s+như|phải\s+không|có\s+phải|liệu)\b|\bkhi\b",
            cur,
            re.IGNORECASE | re.UNICODE,
        ):
            return m.group(0)
        metric = m.group("metric").strip()
        if "=" in metric:
            return m.group(0)
        m_diag = re.fullmatch(r"đường\s+chéo\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)", metric, re.IGNORECASE | re.UNICODE)
        if m_diag:
            return f". Tính độ dài đoạn {m_diag.group(1)}."
        m_seg = re.fullmatch(r"(?:độ\s+dài\s+)?(?:đoạn(?:\s+thẳng)?\s+)?([A-Z][0-9']*'?[A-Z][0-9']*'?)", metric, re.IGNORECASE | re.UNICODE)
        if m_seg:
            return f". Tính độ dài đoạn {m_seg.group(1)}."
        if re.fullmatch(r"thể\s+tích(?:\s+(?:của\s+)?(?:nó|hình|khối))?", metric, re.IGNORECASE | re.UNICODE):
            desc = _unique_solid_descriptor(cur)
            if desc is not None:
                return f". Tính thể tích khối {desc[0]} {desc[1]}."
            return m.group(0)
        return f". Tính {metric[0].lower()}{metric[1:]}."

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_NONCOND_THI_QUESTION",
        pattern=re.compile(
            r"(?:,\s*|\s+)thì\s+(?P<metric>(?:thể\s+tích|diện\s+tích|khoảng\s+cách|độ\s+dài|đường\s+chéo|góc)\b(?:[A-Z0-9']+\.[A-Z0-9']+|[^.?!;=])*?)\s+"
            r"(?:(?:có\s+độ\s+dài\s+)?(?:dài|là|bằng)\s+(?:bao\s+nhiêu|mấy)|bao\s+nhiêu)(?:\s*độ)?\s*\??\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_noncond_thi,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="non_conditional_colloquial_discourse_thi_question_to_tinh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_BANG_MAY",
        pattern=re.compile(
            r"(?:,\s*thì\s+|\s+thì\s+|\.\s*)(?:độ\s+dài\s+)?(?:đoạn\s+(?:thẳng\s+)?)?([A-Z][0-9']*'?[A-Z][0-9']*'?)\s+(?:dài\s+)?(?:bằng|là)\s+mấy\s*\??(?=\s*$)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r". Tính độ dài đoạn \1.",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="casual_colloquial_bang_may_to_tinh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN07_SEMICOLON_TO_COMMA",
        pattern=re.compile(r"\s*;\s*(?=[A-Z]|hệ\s+|SA|OA|AB|OB|góc|cạnh|đáy)", re.UNICODE),
        repl=", ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="TYPOGRAPHY",
        evidence="normalize_semicolon_clause_separator",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_DUONG_CHEO_DAI_BAO_NHIEU",
        pattern=re.compile(
            r"\bĐường\s+chéo\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s+(?:có\s+độ\s+dài\s+)?dài\s+bao\s+nhiêu\s*\??",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Tính độ dài đoạn \1.",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="colloquial_diagonal_length_question",
    )

    # 3. `VN06` Implicit openers & compact shorthands
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_IMPLICIT_MOT_HINH",
        pattern=re.compile(
            r"^(?:Một|Cho\s+một)\s+(hình\s+(?:chóp|lăng\s+trụ|hộp|lập\s+phương)|lăng\s+trụ(?:\s+đứng|\s+đều)?)\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"Cho {m.group(1)[0].lower()}{m.group(1)[1:]}",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="canonical_solid_opener_cho",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_IMPLICIT_BARE_SOLID",
        pattern=re.compile(
            r"^(?:[Cc]ó\s+)?(Hình\s+(?:chóp|lăng\s+trụ|hộp|lập\s+phương)|hình\s+(?:chóp|lăng\s+trụ|hộp|lập\s+phương)|"
            r"Khối\s+(?:chóp|lăng\s+trụ|hộp|lập\s+phương|tứ\s+diện)|khối\s+(?:chóp|lăng\s+trụ|hộp|lập\s+phương|tứ\s+diện)|"
            r"Lăng\s+trụ(?:\s+đứng|\s+đều)?|lăng\s+trụ(?:\s+đứng|\s+đều)?|[Cc]hóp(?=\s+[A-Z]))\b",
            re.UNICODE,
        ),
        repl=lambda m: (
            "Cho hình chóp"
            if m.group(1).lower() == "chóp"
            else f"Cho {m.group(1)[0].lower()}{m.group(1)[1:]}"
        ),
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="canonical_solid_opener_cho",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_SOLID_SEP_DAY",
        pattern=re.compile(
            r"((?:[A-Z][0-9]*'*){1,6}\.(?:[A-Z][0-9]*'*){3,6})(?:\s*:\s*|\s+(?=đáy\b|mặt\s+đáy\b))",
            re.UNICODE,
        ),
        repl=r"\1 có ",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="explicit_co_connector_after_solid",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_BA_KICH_THUOC",
        pattern=re.compile(r"\bcó\s+ba\s+kích\s+thước\s+(?=[A-Z])", re.IGNORECASE | re.UNICODE),
        repl="có ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="cuboid_three_dimensions_shorthand",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_VOI_DIMENSIONS",
        pattern=re.compile(
            r"((?:[A-Z][0-9]*'*){3,6}\.(?:[A-Z][0-9]*'*){3,6})\s+với\s+(?=[A-Z][0-9']*'?[A-Z][0-9']*'?=)",
            re.UNICODE,
        ),
        repl=r"\1 có ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="prism_dimensions_co_connector",
    )

    def _repl_chained_eq(m: re.Match[str]) -> str:
        segs = [m.group(1), m.group(2)]
        if m.group(3):
            segs.append(m.group(3))
        val = m.group(4)
        # Reject if val looks like another 2-vertex segment (all caps >=2) rather than scalar
        if re.fullmatch(r"(?:[A-Z][0-9']*'?){2,}", val):
            return m.group(0)
        return ", ".join(f"{s} = {val}" for s in segs)

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_CHAINED_SEGMENT_EQ",
        pattern=re.compile(
            r"(?<![A-Z0-9'])([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*([A-Z][0-9']*'?[A-Z][0-9']*'?)(?:\s*=\s*([A-Z][0-9']*'?[A-Z][0-9']*'?))?\s*=\s*([^\s,.;:!?]+)",
            re.UNICODE,
        ),
        repl=_repl_chained_eq,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="expand_chained_segment_equality",
    )

    def _repl_cube_canh(m: re.Match[str]) -> str:
        prefix = m.group(1).strip()
        val = m.group(2)
        if not re.search(r"(?:\d|a|√)", val):
            return m.group(0)
        return f"{prefix} có cạnh bằng {val}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_CUBE_CANH_BANG",
        pattern=re.compile(
            r"((?:hình\s+lập\s+phương|hình\s+vuông|tam\s+giác\s+đều|lục\s+giác\s+đều)\s+(?:[A-Z0-9'.]+))\s+(?:có\s+)?cạnh\s+(?!bên\b|đáy\b|bằng\b|=)([^\s,.;:!?]+)(?!\s*(?:bằng|=))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_cube_canh,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="explicit_co_canh_bang",
    )

    # 4. `VN07` clause cleanups (mp(SBC), mặt phẳng SBC, filler 'cạnh bên' before perpendicularity, semicolon split)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN07_MP_PAREN",
        pattern=re.compile(
            r"(?<![A-Za-zÀ-Ỹà-ỹ])(?:mp\s*\(\s*([A-Z0-9']{3,6})\s*\)|mặt\s+phẳng\s+([A-Z0-9']{3,6}))(?![A-Za-zÀ-Ỹà-ỹ0-9'])",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"mặt phẳng (\1\2)",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="ENTITY_SYNTAX",
        evidence="canonical_parenthesized_plane",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN07_CANH_BEN_PERP_PREFIX",
        pattern=re.compile(
            r",\s*cạnh\s+bên\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*(?:⊥|vuông\s+góc)",
            re.UNICODE,
        ),
        repl=lambda m: f", {m.group(1)} vuông góc" if "⊥" not in m.group(0) else f", {m.group(1)} ⊥",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="remove_redundant_canh_ben_before_perp",
    )

    def _repl_canh_ben_prism(m: re.Match[str]) -> str:
        seg = m.group(1)
        val = m.group(2)
        s_a, s_b = _sentence_bounds(cur, m.start(), m.end())
        sent = cur[s_a:s_b]
        if re.search(r"lăng\s+trụ\s+(?:đứng|đều)|hộp\s+chữ\s+nhật|lập\s+phương", sent, re.IGNORECASE) and _is_matching_prism_lateral_edge(seg, sent):
            return f"{seg} = {val}"
        return m.group(0)

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_RIGHT_PRISM_CANH_BEN",
        pattern=re.compile(r"\bcạnh\s+bên\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*([^\s,.;:!?]+)", re.IGNORECASE | re.UNICODE),
        repl=_repl_canh_ben_prism,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="PRISM_LATERAL_EDGE",
        evidence="right_prism_named_lateral_edge",
    )

    # 5. `VN08` Construction imperatives ("Lấy trung điểm ...", "Hãy dựng hình chiếu ...")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN08_LAY_PT_LA_TRUNG_DIEM",
        pattern=re.compile(
            r"\bLấy\s+([A-Z][0-9']*'?)\s+là\s+trung\s+điểm\b",
            re.UNICODE,
        ),
        repl=r"Gọi \1 là trung điểm",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="AUXILIARY_POINT",
        evidence="imperative_lay_point_la_trung_diem_to_goi",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN08_LAY_TRUNG_DIEM",
        pattern=re.compile(
            r"\bLấy\s+trung\s+điểm\s+(?:của\s+)?(?:(?:đoạn\s+thẳng|đoạn|cạnh)\s+)?([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*(?:,\s*)?(?:rồi|sau\s+đó)?\s*đặt\s+tên\s+(?:nó\s+)?là\s+([A-Z][0-9']*'?)\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Gọi \2 là trung điểm của cạnh \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="AUXILIARY_POINT",
        evidence="imperative_midpoint_to_canonical_goi",
    )

    def _repl_dung_hinh_chieu(m: re.Match[str]) -> str:
        src_p = m.group(1)
        tgt = m.group(2)
        img_p = m.group(3)
        tail = m.group(4).strip()
        if tail:
            tail = re.sub(r"^(?:và|rồi|sau\s+đó)\s+", "", tail, flags=re.IGNORECASE | re.UNICODE).strip()
            tail = f" {tail[0].upper()}{tail[1:]}" if tail else ""
        return f"Gọi {img_p} là hình chiếu vuông góc của {src_p} lên {tgt}.{tail}"

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN08_DUNG_HINH_CHIEU",
            pattern=re.compile(
                r"\b(?:Hãy\s+)?(?:dựng|kẻ|hạ)\s+hình\s+chiếu\s+vuông\s+góc\s+của\s+(?:điểm\s+)?([A-Z][0-9']*'?)\s+(?:lên|trên|xuống)\s+(đường\s+thẳng\s+[A-Z0-9']{2,4}|mặt\s+phẳng\s*\([A-Z0-9']{3,6}\))\s*,\s*gọi\s+(?:điểm\s+đó\s+)?là\s+([A-Z][0-9']*'?)(?:\s*,\s*(?:rồi|sau\s+đó)|\s+(?:rồi|sau\s+đó))?\s*(.*?)$",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=_repl_dung_hinh_chieu,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="AUXILIARY_POINT",
            evidence="imperative_projection_to_canonical_goi",
        )
    if use_v4:
        # Resolve "tam giác ABC cân tại A ... góc ở đỉnh [tại A] bằng X°" BEFORE comma-goal splitters separate clauses
        def _repl_iso_apex_angle(m: re.Match[str]) -> str:
            verts = m.group("verts")
            apex = m.group("apex")
            apex2 = m.group("apex2")
            mid = m.group("mid")
            ang = m.group("ang")
            pts = re.findall(r"[A-Z][0-9]*'*", verts)
            if len(pts) != 3 or len(set(pts)) != 3 or apex not in pts:
                return m.group(0)
            if apex2 and apex2 != apex:
                return m.group(0)
            if re.search(r"tam\s+giác", mid, re.IGNORECASE | re.UNICODE):
                return m.group(0)
            others = [p for p in pts if p != apex]
            return f"tam giác {verts} cân tại {apex}{mid}góc {others[0]}{apex}{others[1]} bằng {ang}"

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN21_ISOSCELES_APEX_ANGLE",
            pattern=re.compile(
                r"tam\s+giác\s+(?P<verts>(?:[A-Z][0-9]*'*){3})\s+cân\s+tại\s+(?P<apex>[A-Z][0-9]*'*)"
                r"(?P<mid>[^.!?]*?)"
                r"\bgóc\s+ở\s+đỉnh(?:\s+tại\s+(?P<apex2>[A-Z][0-9]*'*))?\s*(?:bằng|=)\s*(?P<ang>\d+(?:[.,]\d+)?\s*(?:°|độ))",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=_repl_iso_apex_angle,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="VERTEX_ANGLE",
            evidence="isosceles_named_apex_angle_to_three_point_angle",
        )
    return cur, pos_map


def _apply_phase1_b1_surface_closure(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
) -> tuple[str, list[int]]:
    """Phase 1 B1 provenance-safe Layer-1 surface closure (`v4` only).

    Strictly preserves polarity, conditionals, negations, math assignments (`SEG = VAL`),
    solid notations, and `char_orig_map`. Never simplifies contradictory or ambiguous text.
    """
    unique_solid = _has_unique_declared_solid(cur)
    base_lbl = _implicit_solid_base_in_sentence(cur, use_v2=True) if unique_solid else None

    # 1. Strip non-semantic diagram hint ONLY when explicit measurements are present
    if re.search(r"=\s*[^\s,.;]+|\bcạnh\s+(?:bằng\s+)?[0-9a]|(?:bằng|dài)\s+[0-9a]", cur, re.IGNORECASE):
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_STRIP_BENIGN_DIAGRAM_NOTE",
            pattern=re.compile(r"\s*\(\s*(?:minh\s+họa\s+như\s+hình\s+vẽ|hình\s+vẽ\s+minh\s+họa)\s*\)", re.IGNORECASE | re.UNICODE),
            repl="",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="BENIGN_DISCOURSE",
            evidence="strip_non_semantic_diagram_parenthetical_when_explicit_dims",
        )

    # 2. Benign classroom / framing intro normalization
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_STRIP_CLASSROOM_LEAD",
        pattern=re.compile(
            r"^(?:Thưa\s+(?:cô|thầy)(?:\s*[:,]\s*|\s+)|Trong\s+một\s+bài\s+toán\s+hình(?:\s+học)?\s+không\s+gian\s*,\s*ta\s+có\s+|Trong\s+không\s+gian\s*,\s*)(?=(?:[Cc]ho|[Xx]ét)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BENIGN_DISCOURSE",
        evidence="strip_classroom_or_story_prefix_before_cho_xet",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_CLASSROOM_WRAP_TO_CHO",
        pattern=re.compile(
            r"^(?:Trong\s+một\s+bài\s+toán\s+hình(?:\s+học)?\s+không\s+gian\s*,\s*ta\s+có|Khảo\s+sát)\s+(?=(?:(?:hình|khối)\s+)?(?:chóp|lăng\s+trụ|hộp|lập\s+phương|tứ\s+diện)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="Cho ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BENIGN_DISCOURSE",
        evidence="normalize_wrapped_solid_lead_to_cho",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_LEAD_BARE_KHOI",
        pattern=re.compile(r"^Khối\s+(lập\s+phương|hộp(?:\s+chữ\s+nhật)?|lăng\s+trụ|chóp|tứ\s+diện)\b", re.UNICODE),
        repl=r"Cho khối \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_HEADER",
        evidence="normalize_leading_khoi_solid_to_cho_khoi",
    )

    # 3. Paraphrased solid / base / lateral edge phrasing
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_TUNG_DOI_MOT",
        pattern=re.compile(r"\btừng\s+đôi\s+một\s+vuông\s+góc\b", re.IGNORECASE | re.UNICODE),
        repl="đôi một vuông góc",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="normalize_tung_doi_mot_to_doi_mot",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_DO_DAI_MOI_CANH",
        pattern=re.compile(
            r"\b((?:tứ\s+diện\s+đều|hình\s+lập\s+phương|khối\s+lập\s+phương)\s+[A-Z0-9'.]+)\s+(?:có\s+)?độ\s+dài\s+(?:mỗi|các)\s+cạnh\s+(?:đều\s+)?(?:bằng|=)\s+([^\s,.;:!?]+)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 cạnh \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_HEADER",
        evidence="normalize_do_dai_moi_canh_bang_to_canh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_NHAN_LAM_DAY",
        pattern=re.compile(
            r"\bnhận\s+(?:một\s+)?(tam\s+giác(?:\s+(?:đều|vuông(?:\s+cân)?(?:\s+tại\s+[A-Z][0-9']*'?)|cân(?:\s+tại\s+[A-Z][0-9']*'?)))?|hình\s+(?:vuông|chữ\s+nhật|thoi|bình\s+hành|thang(?:\s+vuông)?(?:\s+tại\s+[^\s,.;]+(?:\s+và\s+[^\s,.;]+)?)?))\s+([A-Z0-9']{3,6})([^.,;?!]*?)\s+làm\s+(?:mặt\s+)?đáy\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"có đáy \2 là \1\3",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="normalize_nhan_shape_lam_day",
    )
    if base_lbl:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_TRONG_DO_BASE_LABEL",
            pattern=re.compile(
                rf"\btrong\s+đó\s+({re.escape(base_lbl)})\s+là\s+(hình\s+(?:vuông|chữ\s+nhật|thoi|bình\s+hành)|tam\s+giác(?:\s+(?:đều|vuông(?:\s+cân)?|cân))?)\b",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"có đáy \1 là \2",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="normalize_trong_do_unique_base_to_co_day",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_IMPLICIT_DAY_HINH_VUONG",
            pattern=re.compile(r"\bcó\s+đáy\s+(hình\s+(?:vuông|chữ\s+nhật|thoi))\b(?!\s+[A-Z])", re.UNICODE),
            repl=rf"có đáy {base_lbl} là \1",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="bind_unique_base_to_day_hinh_vuong",
        )

    # 4. Inline segment = value + perp / regular edge / cube diagonal / right prism height
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_REG_POLY_EDGE_EQ_COMMA",
        pattern=re.compile(
            r"\b((?:[A-Z0-9']{3,6}\s+là\s+(?:một\s+)?(?:tam\s+giác\s+(?:đều|cân|vuông)|hình\s+(?:vuông|thoi))|(?:tam\s+giác|hình\s+vuông|hình\s+thoi)\s+(?:đều\s+)?(?:[A-Z0-9']{3,6})\s*(?:đều\s+)?))\s+(?:có\s+)?cạnh\s+([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*=",
            re.UNICODE,
        ),
        repl=r"\1, \2 =",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="separate_regular_polygon_from_named_segment_assignment",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_CUBE_DIAGONAL_FILLER",
        pattern=re.compile(
            r"\b((?:lập\s+phương|hình\s+vuông)\s+(?:[A-Z0-9']+\.)?[A-Z0-9']+\s+có\s+)đường\s+chéo(?:\s+(?:mặt\s+)?(?:đáy|bên))?\s+([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*=",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1\2 =",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="unwrap_named_face_diagonal_filler",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_INLINE_SEG_VAL_PERP",
        pattern=re.compile(
            r"\b(?:(?:cạnh(?:\s+bên)?|đường\s+cao|chiều\s+cao)\s+)?([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*=\s*([^\s,.;:!?]+)\s+(?:nằm\s+theo\s+phương\s+)?vuông\s+góc\s+với\b",
            re.UNICODE,
        ),
        repl=r"\1 = \2 và \1 vuông góc với",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="split_inline_segment_eq_val_perpendicular",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_NAM_THEO_PHUONG_PERP",
        pattern=re.compile(
            r"\b([A-Z][0-9]*'?[A-Z][0-9']*'?)\s+nằm\s+theo\s+phương\s+vuông\s+góc\s+với\b",
            re.UNICODE,
        ),
        repl=r"\1 vuông góc với",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="canonicalize_nam_theo_phuong_vuong_goc",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_DONG_THOI_CHIEU_CAO",
        pattern=re.compile(
            r",\s*(?:đồng\s+thời|và)\s+(?:có\s+)?(?:chiều\s+cao|đường\s+cao|cạnh\s+bên)\s+([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*=",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r", \1 =",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="strip_redundant_height_label_before_named_edge_eq",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_REG_PYR_BASE_SEG_FILLER",
        pattern=re.compile(
            r"((?:chóp\s+(?:tứ|tam)\s+giác\s+đều)\s+[A-Z0-9'.]+)\s+(?:có\s+)?cạnh\s+đáy\s+([A-Z][0-9]*'?[A-Z][0-9']*'?)\s*=\s*([^\s,.;:!?]+)(?:\s+(?:và|còn)\s+cạnh\s+bên\s+|\s+(?:và|còn)\s+)?",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"{m.group(1)} có {m.group(2)} = {m.group(3)}, ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="canonicalize_regular_pyramid_named_base_edge",
    )

    # 5. Projection onto vertex / face-perp phrasing / compound base sentence split
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_DINH_CHIEU_TRUNG",
        pattern=re.compile(
            r"\bđỉnh\s+([A-Z][0-9']*'?)\s+chiếu\s+vuông\s+góc\s+xuống\s+(?:mặt\s+(?:phẳng\s+)?)?(đáy|\([A-Z0-9']{3,6}\))\s+(?:là|trùng\s+với)\s+",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"hình chiếu vuông góc của đỉnh \1 lên \2 là ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="AUXILIARY_POINT",
        evidence="canonicalize_dinh_chieu_vuong_goc_trung_voi",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_FACE_PERP_EXPAND_NAM_TRONG",
        pattern=re.compile(
            r"\b(?:[Bb]iết\s+)?[Mm]ặt\s+bên\s+([A-Z0-9']{3})\s+(là\s+tam\s+giác\s+(?:đều|cân(?:\s+tại\s+[A-Z0-9']*)?|vuông(?:\s+cân)?(?:\s+tại\s+[A-Z0-9']*)?))\s+và\s+vuông\s+góc\s+với\b",
            re.UNICODE,
        ),
        repl=r"Mặt bên \1 \2 và nằm trong mặt phẳng vuông góc với",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="expand_face_perp_to_nam_trong_mat_phang_vuong_goc",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_SPLIT_BASE_LATERAL_FACE",
        pattern=re.compile(
            r"(\bđáy\s+[A-Z0-9']{3,6}\s+là\s+[^.;?!]+?\bcạnh\s+(?:bằng\s+)?[^\s,.;]+)\s*,\s*(?=(?:mặt\s+bên|tam\s+giác\s+[A-Z0-9']{3}\s+(?:là|vuông|cân|đều))\b[^.;?!]*?vuông\s+góc)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1. ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_BOUNDARY",
        evidence="split_compound_base_and_perpendicular_lateral_face_sentence",
    )

    # 6. Strictly entailed redundant clause simplification (ONLY when unique solid is declared & no '=' inside removed span)
    if unique_solid:
        right_solid_m = re.search(
            r"\b(?:hình|khối)\s+(?:lập\s+phương|hộp\s+chữ\s+nhật|lăng\s+trụ\s+(?:đứng|đều))\s+([A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,5})\.([A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,5})(?![A-Z0-9'])",
            cur,
            re.IGNORECASE | re.UNICODE,
        )
        if right_solid_m is not None:
            _b_face, _t_face = right_solid_m.group(1), right_solid_m.group(2)
            _entailed_base_re = rf"(?:mặt\s+)?(?:đáy|\((?:{re.escape(_b_face)}|{re.escape(_t_face)})\))"
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="VN14_ENTAILED_CUBE_FILLER",
                pattern=re.compile(
                    rf"(?<=\S)\s*(?:,\s*)?(?:các\s+mặt\s+đều\s+là\s+hình\s+vuông\s+và\s+các\s+cạnh\s+bên(?:\s+[A-Z0-9']{{2,4}}(?:\s*,\s*[A-Z0-9']{{2,4}})*)?\s+vuông\s+góc\s+với\s+{_entailed_base_re}|các\s+cạnh\s+bên(?:\s+[A-Z0-9']{{2,4}}(?:\s*,\s*[A-Z0-9']{{2,4}})*)?\s+vuông\s+góc\s+với\s+{_entailed_base_re})(?=\s*[.,;?!])",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl="",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="ENTAILED_REDUNDANT",
                evidence="drop_entailed_right_prism_cube_perpendicular_filler_without_values",
            )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_ENTAILED_REG_PYR_FILLER",
            pattern=re.compile(
                r",\s*(?:biết\s+)?các\s+cạnh\s+bên(?:\s+[A-Z0-9']{2,4}(?:\s*,\s*[A-Z0-9']{2,4})*)?\s+đều\s+bằng\s+nhau\s+và\s+có\s+",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=", có ",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="simplify_entailed_regular_pyramid_equal_lateral_edges_preamble",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_ENTAILED_SQUARE_FOUR_SIDES",
            pattern=re.compile(
                r",\s*đáy\s+[A-Z0-9']{3,6}\s+là\s+hình\s+vuông\s+có\s+(?:bốn|4)\s+cạnh\s+bằng\s+nhau(?=\s*[.,;?!])",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="drop_entailed_square_four_equal_sides_on_regular_pyramid",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_ENTAILED_PRISM_LAT_RECT",
            pattern=re.compile(
                r"\bcó\s+các\s+mặt\s+bên\s+là\s+hình\s+chữ\s+nhật\s*,\s*hai\s+đáy\s+là\s+(tam\s+giác\s+đều|hình\s+vuông|hình\s+chữ\s+nhật)\s+bằng\s+nhau\s+với\b",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f"có đáy {base_lbl} là {m.group(1)} với" if base_lbl else f"có đáy là {m.group(1)} với",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="simplify_entailed_right_prism_lateral_rects_and_congruent_bases",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_ENTAILED_BOX_PAR_BASES",
            pattern=re.compile(
                r",?\s*mặt\s+đáy\s+trên\s+song\s+song\s+với\s+mặt\s+đáy\s+dưới(?=\s+(?:và|,)|[.,;?!])",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="drop_entailed_box_parallel_bases_filler",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN14_ENTAILED_ISO_EQUAL_SIDES",
            pattern=re.compile(
                r"\b(tam\s+giác\s+cân\s+tại\s+[A-Z][0-9']*'?)\s*,\s*hai\s+cạnh\s+bên(?:\s+đáy)?\s+bằng\s+nhau\s+và\s+có\s+",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"\1, ",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="drop_entailed_isosceles_equal_sides_preamble",
        )

    # 7. Metric goal phrasing normalization (non-yes/no, non-proof)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_GOC_HOP_TAO_BOI",
        pattern=re.compile(r"\bgóc\s+(?:hợp|tạo)\s+bởi\b", re.IGNORECASE | re.UNICODE),
        repl="góc giữa",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_PHRASE",
        evidence="canonicalize_goc_hop_tao_boi_to_goc_giua",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_GOAL_ROI_SUY_RA",
        pattern=re.compile(
            r"\s+rồi\s+suy\s+ra\s+(?=(?:thể\s+tích|diện\s+tích|khoảng\s+cách|góc|độ\s+dài|tỉ\s+số|bán\s+kính)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=" và tính ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_PHRASE",
        evidence="canonicalize_roi_suy_ra_chained_goal_to_va_tinh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN14_GOAL_LA_BANG_BAO_NHIEU",
        pattern=re.compile(
            r"(?:^|(?<=[.?!;\n]\s))((?:Khoảng\s+cách|Góc|Thể\s+tích|Diện\s+tích|Độ\s+dài)\s+(?!.*\b(?:có\b[^.?!]*\bkhông|liệu)\b)[^.?!;\n]*?)\s+(?:là|bằng)\s+bao\s+nhiêu\s*\??(?=\s*(?:$|[.?!;\n]))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"Tính {m.group(1)[0].lower()}{m.group(1)[1:]}.",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_PHRASE",
        evidence="canonicalize_metric_la_bang_bao_nhieu_to_tinh",
    )
    return cur, pos_map


def _p2_closure_enabled() -> bool:
    try:
        from app.ai.local_slm_runtime import resolve_p2_closure_enabled
        return bool(resolve_p2_closure_enabled())
    except Exception:
        return str(os.getenv("LOCAL_SLM_P2_CLOSURE", "1")).strip().lower() not in ("0", "false", "no", "off")


def _apply_phase2_p2_surface_closure(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
) -> tuple[str, list[int]]:
    """Phase 2 (`LOCAL_SLM_P2_CLOSURE=1`) general lossless surface closure (`v4` only).

    Fixes residual phrasing, redundant entailed descriptions, interrogative goal tails,
    goal-first `biết` splits, and unambiguous base-vertex orthogonal projections.
    """
    unique_solid = _has_unique_declared_solid(cur)
    base_lbl = _implicit_solid_base_in_sentence(cur, use_v2=True) if unique_solid else None

    # 1. Clean interrogative metric questions & trailing "là/bằng bao nhiêu?" after Tính/Tìm/Xác định
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_STRIP_GOAL_BAO_NHIEU_TAIL",
        pattern=re.compile(
            r"\b((?:Tính|Tìm|Xác\s+định)\s+(?:thể\s+tích|diện\s+tích|khoảng\s+cách|góc|số\s+đo\s+góc|độ\s+dài|tỉ\s+số)\b[^.?!=]*?)\s+(?:là|bằng)\s+bao\s+nhiêu(?:\s+độ)?\s*\??(?=\s*(?:$|[.?!;\n]))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1.",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="strip_redundant_bao_nhieu_after_imperative_goal",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_BARE_METRIC_BAO_NHIEU_TO_TINH",
        pattern=re.compile(
            r"(?:^|(?<=[.?!;\n]\s))((?:Khoảng\s+cách|Góc|Số\s+đo\s+góc|Thể\s+tích|Diện\s+tích|Độ\s+dài|Tỉ\s+số)\s+(?!.*\b(?:có\b[^.?!]*\bkhông|liệu|phải\s+không)\b)[^.?!;\n]*?)\s+(?:là|bằng)\s+bao\s+nhiêu(?:\s+độ)?\s*\??(?=\s*(?:$|[.?!;\n]))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"Tính {m.group(1)[0].lower()}{m.group(1)[1:]}.",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="canonicalize_bare_interrogative_metric_to_tinh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_TINH_QUESTION_MARK_TO_DOT",
        pattern=re.compile(
            r"\b((?:Tính|Tìm|Xác\s+định)\s+(?:thể\s+tích|diện\s+tích|khoảng\s+cách|góc|số\s+đo\s+góc|độ\s+dài|tỉ\s+số)\b[^.?!]*?)\s*\?",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1.",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="normalize_imperative_goal_question_mark_to_period",
    )

    # 2. Split unambiguous goal-first "Tính <metric solid ...> biết <premises>."
    def _repl_goal_first_biet(m: re.Match[str]) -> str:
        verb = m.group("verb")
        gbody = m.group("gbody").strip()
        solid_phrase = m.group("solid").strip()
        prem = m.group("prem").strip()
        prem = re.sub(
            r"\bcạnh\s+đáy\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*([^\s,.;]+)\s*(?:,?\s*(?:và|còn)\s+cạnh\s+bên\s+|\s*,\s*|\s+và\s+|\s+còn\s+)",
            r"\1 = \2, ",
            prem,
            flags=re.IGNORECASE | re.UNICODE,
        )
        prem = re.sub(r"\bcạnh\s+(?:bên|đáy)\s+(?=[A-Z][0-9']*'?[A-Z][0-9']*'?\s*=)", "", prem, flags=re.IGNORECASE | re.UNICODE)
        return f"Cho {solid_phrase} có {prem}. {verb[0].upper()}{verb[1:]} {gbody}."

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_SPLIT_GOAL_FIRST_BIET",
        pattern=re.compile(
            r"^(?:Hãy\s+)?(?P<verb>Tính|Tìm|Xác\s+định)\s+(?P<gbody>(?:thể\s+tích|diện\s+tích|khoảng\s+cách|góc|độ\s+dài)\s+[^.?!;]*?(?P<solid>(?:(?:hình|khối)\s+)?(?:chóp(?:\s+(?:tam\s+giác|tứ\s+giác))?(?:\s+đều)?|lăng\s+trụ(?:\s+(?:đứng|đều|xiên))?|hộp(?:\s+chữ\s+nhật)?|lập\s+phương|tứ\s+diện(?:\s+đều)?)\s+[A-Z0-9'.]+)(?:\s*[^.?!;]*?))\s*,?\s+biết(?:\s+rằng)?\s+(?P<prem>[^.?!]+?)[.?!]?\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_goal_first_biet,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_BOUNDARY",
        evidence="split_goal_first_biet_into_premises_then_goal",
    )

    # 3. Surface canonicalizations (`mặt phẳng đáy (X)`, `Lấy P là`, `đường cao EF = 5` before `EF vuông góc`)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_MAT_PHANG_DAY_PAREN",
        pattern=re.compile(r"\bmặt\s+phẳng\s+đáy\s+(?=\(\s*(?:[A-Z][0-9]*'*){3,6}\s*\))", re.IGNORECASE | re.UNICODE),
        repl="mặt phẳng ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="strip_day_from_mat_phang_day_before_parenthesized_base",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_LAY_POINT_TO_GOI",
        pattern=re.compile(r"\bLấy\s+([A-Z][0-9']*'?)\s+là\s+(trung\s+điểm|trọng\s+tâm|tâm|hình\s+chiếu|điểm)\b", re.UNICODE),
        repl=r"Gọi \1 là \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="AUXILIARY_POINT",
        evidence="canonicalize_lay_point_la_to_goi_point_la",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_DUONG_CAO_SEG_EQ_WITH_PERP",
        pattern=re.compile(
            r"\b(?:đường|chiều)\s+cao\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*=\s*([^\s,.;:!?]+)(?=\s*(?:,|và)\s*\1\s*(?:vuông\s+góc|⊥))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 = \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="strip_duong_cao_filler_when_explicit_named_segment_has_perp",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_SPLIT_PROJ_DONG_THOI",
        pattern=re.compile(
            r"(\b(?:Biết\s+)?[Hh]ình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+(?:(?:đỉnh|điểm)\s+)?[A-Z][0-9]*'?\s+lên\s+[^.?!;]+?\s+(?:là|trùng\s+với)\s+[^,.;?!]+)\s*,\s*đồng\s+thời\s+(?=góc\s+giữa|(?:độ\s+dài\s+)?[A-Z][0-9']*'?[A-Z][0-9']*'?\s*=)",
            re.UNICODE,
        ),
        repl=r"\1. ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_BOUNDARY",
        evidence="split_compound_projection_and_concurrent_metric_clause",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_REG_SHAPE_VOI_SEG_EQ",
        pattern=re.compile(
            r"\b((?:tam\s+giác\s+đều|hình\s+vuông|hình\s+thoi)(?:\s+[A-Z0-9']{3,6})?)\s+với\s+(?=(?:[A-Z][0-9']*'?){2}\s*=)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1, ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="separate_shape_noun_from_named_edge_assignment_with_voi",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_STRIP_LEADING_BIET_HINH_CHIEU",
        pattern=re.compile(
            r"(?:^|(?<=[.?!;\n]\s))Biết\s+hình\s+chiếu\b",
            re.UNICODE,
        ),
        repl="Hình chiếu",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="AUXILIARY_POINT",
        evidence="strip_non_binding_biet_before_orthogonal_projection_clause",
    )

    # Recompute base_lbl after split_goal_first
    unique_solid = _has_unique_declared_solid(cur)
    base_lbl = _implicit_solid_base_in_sentence(cur, use_v2=True) if unique_solid else None

    if unique_solid and base_lbl:
        base_pts = re.findall(r"[A-Z][0-9]*'?", base_lbl)

        def _repl_proj_vertex(m: re.Match[str]) -> str:
            src_p = m.group("src")
            img_p = m.group("img")
            if img_p in base_pts and src_p not in base_pts:
                return f"{src_p}{img_p} vuông góc với ({base_lbl})"
            return m.group(0)

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="P2_PROJ_ON_BASE_VERTEX_TO_PERP",
            pattern=re.compile(
                rf"\b(?:Biết\s+)?[Hh]ình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+(?:(?:đỉnh|điểm)\s+)?(?P<src>[A-Z][0-9']*'?)\s+(?:lên|xuống|trên)\s+(?:mặt\s+phẳng\s+)?(?:đáy|\({re.escape(base_lbl)}\))\s+(?:là|trùng\s+với)\s+(?:điểm\s+)?(?P<img>[A-Z][0-9']*'?)(?![\w'])",
                re.UNICODE,
            ),
            repl=_repl_proj_vertex,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="orthogonal_projection_of_apex_onto_declared_base_vertex_equals_perpendicular_edge",
        )

    # 4. Redundant entailed geometric restatements under unique declared solid
    if unique_solid:
        if base_lbl:
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P2_ENTAILED_PRISM_LAT_RECT",
                pattern=re.compile(
                    r"\bcó\s+các\s+mặt\s+bên\s+là\s+hình\s+chữ\s+nhật\s*,\s*hai\s+đáy(?:\s+(?:[A-Z][0-9']*'?){3,6})?\s+là\s+(tam\s+giác\s+đều|hình\s+vuông|hình\s+chữ\s+nhật)\s+bằng\s+nhau\s*(?:với\s+|,\s*)",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl=lambda m: f"có đáy {base_lbl} là {m.group(1)}, ",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="ENTAILED_REDUNDANT",
                evidence="simplify_entailed_right_prism_lateral_rects_with_resolved_base_label",
            )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="P2_CUBE_REDUNDANT_FILLER",
            pattern=re.compile(
                r"(?<=\S)\s*(?:,\s*)?các\s+mặt\s+đều\s+là\s+hình\s+vuông\s+và\s+các\s+cạnh\s+bên(?:\s+[A-Z0-9']{2,4}(?:\s*,\s*[A-Z0-9']{2,4})*)?\s+vuông\s+góc\s+với\s+(?:mặt\s+)?(?:phẳng\s+)?(?:đáy\s*)?(?:\([A-Z0-9']+\))?(?=\s*[.,;?!])",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="drop_entailed_cube_square_faces_and_lateral_perp_with_day_paren",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="P2_BOX_PARALLEL_BASES",
            pattern=re.compile(
                r",?\s*mặt\s+đáy\s+trên\s+song\s+song\s+với\s+mặt\s+(?:đáy|phẳng\s*\([A-Z0-9']+\))\s+dưới(?=\s+(?:và|,)|[.,;?!])",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="drop_entailed_box_parallel_bases_after_vn07",
        )
        if re.search(r"lăng\s+trụ\s+đứng|hộp\s+chữ\s+nhật|lập\s+phương", cur, re.IGNORECASE | re.UNICODE):
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P2_RIGHT_PRISM_LAT_FACE_PERP",
                pattern=re.compile(
                    r"\b([Mm]ặt\s+bên\s+(?:[A-Z][0-9']*'?){4}\s+là\s+hình\s+(?:vuông|chữ\s+nhật))\s+và\s+(?:nằm\s+trong\s+mặt\s+phẳng\s+)?vuông\s+góc\s+với\s+(?:mặt\s+phẳng\s+)?(?:đáy(?:\s+[A-Z0-9']+)?|\([A-Z0-9']+\))(?:\s*\([A-Z0-9']+\))?",
                    re.UNICODE,
                ),
                repl=r"\1",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="ENTAILED_REDUNDANT",
                evidence="right_prism_lateral_face_is_inherently_perpendicular_to_base",
            )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="P2_REG_PYR_DUPLICATE_PREP",
            pattern=re.compile(
                r"\b(có\s+cạnh\s+đáy\s+bằng\s+[^\s,.;]+),\s*có\s+([A-Z][0-9']*'?[A-Z][0-9']*'?\s*=\s*[^\s,.;]+)",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"\1 và \2",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ENTAILED_REDUNDANT",
            evidence="merge_duplicate_co_clause_in_regular_pyramid",
        )

    # 5. Clean punctuation & capitalize sentence starts after `. `
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P2_CAP_SENTENCE_START",
        pattern=re.compile(r"(?<=\.\s)([a-zà-ỹđ][a-zà-ỹđ]+)", re.UNICODE),
        repl=lambda m: f"{m.group(1)[0].upper()}{m.group(1)[1:]}",
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="capitalize_lowercase_sentence_start_after_period",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_CLEAN_DOUBLE_PUNCT",
        pattern=re.compile(r"\.\s*\.|,\s*\."),
        repl=".",
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="deduplicate_sentence_period",
    )
    return cur, pos_map


def _apply_v3_post_closure(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
) -> tuple[str, list[int]]:
    """Post-v2 AXO HYBRID /9 closure rules (`VN07`, `VN09`, `VN10`, `VN11`)."""
    # Resolve remaining bare `mặt đáy` / `đáy` in perpendicularity or angle-to-base ONLY when solid is unique
    unique_solid = _has_unique_declared_solid(cur)
    base_lbl = _implicit_solid_base_in_sentence(cur, use_v2=True) if unique_solid else None
    solid_desc = _unique_solid_descriptor(cur) if unique_solid else None
    m_sol_all = _SOLID_TOKEN_RE.search(cur) if unique_solid else None
    solid_lbl = (solid_desc[1] if solid_desc is not None else (m_sol_all.group(0) if m_sol_all else None))
    if base_lbl:
        base_v_count = len(re.findall(r"[A-Z][0-9]*'*", base_lbl))
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_COLLOQUIAL_DAY_SHAPE",
            pattern=re.compile(
                rf"\bđáy\s+chữ\s+nhật(?:\s+{re.escape(base_lbl)})?(?:\s+(?=[A-Z][0-9']*'?[A-Z][0-9']*'?\s*=))?",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f"đáy {base_lbl} là hình chữ nhật, " if m.group(0).endswith(" ") else f"đáy {base_lbl} là hình chữ nhật",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="expand_colloquial_day_chu_nhat_with_unique_base",
        )
        if base_v_count == 3:
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="VN06_COLLOQUIAL_DAY_SHAPE",
                pattern=re.compile(
                    rf"\bđáy(?:\s+{re.escape(base_lbl)})?\s+vuông(\s+cân)?\s+tại\s+([A-Z][0-9']*'?)(?![\w'])",
                    re.UNICODE,
                ),
                repl=lambda m: f"đáy {base_lbl} là tam giác vuông{m.group(1) or ''} tại {m.group(2)}",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="SOLID_BASE",
                evidence="expand_colloquial_triangular_base_right_angle_with_3v_guard",
            )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_IMPLICIT_BASE_LABEL_SHAPE",
            pattern=re.compile(
                r"\bđáy\s+(hình\s+(?:vuông|chữ\s+nhật|thoi|bình\s+hành)|tam\s+giác(?:\s+(?:vuông|đều|cân|vuông\s+cân))?)\b(?!\s+[A-Z])",
                re.UNICODE,
            ),
            repl=rf"đáy {base_lbl} là \1",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="bind_unique_solid_base_label_to_shape",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN07_IMPLICIT_MAT_DAY_PERP",
            pattern=re.compile(
                r"(?i:\bvuông\s+góc\s+(?:với\s+)?(?:mặt\s+đáy|đáy)\b)(?!\s*\(?[A-Z])",
                re.UNICODE,
            ),
            repl=f"vuông góc với ({base_lbl})",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="resolve_unique_base_in_perpendicular",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN07_IMPLICIT_MAT_DAY_GOAL",
            pattern=re.compile(
                r"((?i:\b(?:và|với|tạo\s+với)\s+))(?i:mặt\s+đáy|đáy)\b(?!\s*(?:lớn|nhỏ|của|là|nếu|\(?[A-Z]))",
                re.UNICODE,
            ),
            repl=rf"\1mặt phẳng ({base_lbl})",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_BASE",
            evidence="resolve_unique_base_in_goal_or_angle",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN07_EXPLICIT_DAY_PAREN_PLANE",
            pattern=re.compile(
                r"((?i:\b(?:và|với|tạo\s+với|đến|tới)\s+))(?i:mặt\s+đáy|đáy)\s*(\(\s*(?:[A-Z][0-9]*'*){3,6}\s*\))",
                re.UNICODE,
            ),
            repl=r"\1mặt phẳng \2",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="LOCAL_LEXICAL",
            evidence="expand_explicit_parenthesized_base_plane_shorthand",
        )
    if solid_lbl:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN06_IMPLICIT_VOLUME_SOLID",
            pattern=re.compile(
                r"(?i:\b(thể\s+tích\s+(?:khối\s+)?(?:chóp|lăng\s+trụ|hộp|tứ\s+diện|lập\s+phương)))(?=\s*(?:[.,;?!]|$))",
                re.UNICODE,
            ),
            repl=rf"\1 {solid_lbl}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="GOAL_MARKER",
            evidence="bind_unique_solid_notation_to_volume_goal",
        )
    if solid_desc is not None:
        skind, snot = solid_desc
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN10_UNIQUE_SOLID_ANAPHORA_VOL",
            pattern=re.compile(
                r"\bthể\s+tích\s+của\s+nó\b",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=f"thể tích khối {skind} {snot}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ANAPHORA_RESOLUTION",
            evidence="bind_unique_solid_anaphora_cua_no_to_volume_goal",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN10_UNIQUE_SOLID_ANAPHORA_SIM",
            pattern=re.compile(
                r"\b(?:(?:Em|Mình|Tôi|Tớ)\s+)?(?:(?:muốn|cần)\s+xem|cho\s+(?:em|mình|tôi|tớ)\s+xem|xem)\s+(?:mô\s+)?hình\s+3D\s+của\s+nó\b",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=f"Vẽ hình {skind} {snot}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ANAPHORA_RESOLUTION",
            evidence="bind_unique_solid_anaphora_cua_no_to_simulation_request",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN10_COLLOQUIAL_BARE_VOL_GOAL",
            pattern=re.compile(
                r"(?:(?<=^)|(?<=[.!?]\s))(?:(?i:tính|tìm|xác\s+định|hỏi)\s+)?[Tt]hể\s+tích(?:\s+(?:bằng|là)\s+(?:mấy|bao\s+nhiêu))?\s*[.?]?\s*$",
                re.UNICODE,
            ),
            repl=f"Tính thể tích khối {skind} {snot}.",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="GOAL_MARKER",
            evidence="bind_unique_solid_to_bare_or_colloquial_volume_question",
        )
    # Point-to-point distance synonym ("khoảng cách giữa hai điểm S và C" -> "độ dài đoạn thẳng SC")
    def _repl_pt_to_pt_dist(m: re.Match[str]) -> str:
        p1, p2 = m.group(1), m.group(2)
        if p1 == p2:
            return m.group(0)
        return f"độ dài đoạn thẳng {p1}{p2}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_POINT_TO_POINT_DISTANCE",
        pattern=re.compile(
            r"\bkhoảng\s+cách\s+(?:giữa\s+hai\s+điểm\s+([A-Z][0-9']*'?)\s+và\s+([A-Z][0-9']*'?)|từ\s+điểm\s+([A-Z][0-9']*'?)\s+(?:đến|tới)\s+điểm\s+([A-Z][0-9']*'?))(?![\w'])",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: (
            m.group(0)
            if (m.group(1) or m.group(3)) == (m.group(2) or m.group(4))
            else f"độ dài đoạn thẳng {m.group(1) or m.group(3)}{m.group(2) or m.group(4)}"
        ),
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="point_to_point_distance_equals_segment_length",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN07_DUONG_CHEO_TO_DUONG_THANG",
        pattern=re.compile(
            r"(?i:\bđường\s+chéo\s+)([A-Z][0-9']*'?[A-Z][0-9']*'?)(?=\s*(?:và|với)\s+(?:mặt\s+phẳng|\())",
            re.UNICODE,
        ),
        repl=r"đường thẳng \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="diagonal_segment_between_angle_operands",
    )

    # `VN10` Colloquial goal stems & `VN11` trig goal canonicalization
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_HOI_CACH_MAT_PHANG",
        pattern=re.compile(
            r"\bHỏi\s+điểm\s+([A-Z][0-9']*'?)\s+cách\s+mặt\s+phẳng\s*\(([A-Z0-9']{3,6})\)\s+(?:một\s+khoảng\s+)?bằng\s+bao\s+nhiêu\s*\??",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Tính khoảng cách từ điểm \1 đến mặt phẳng (\2).",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="colloquial_cach_to_khoang_cach",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_KC_BAO_NHIEU_VAY_A",
        pattern=re.compile(
            r"\bkhoảng\s+cách\s+từ\s+([A-Z][0-9']*'?)\s+(?:tới|đến)\s+mặt\s+phẳng\s*\(([A-Z0-9']{3,6})\)\s+(?:là|bằng)\s+bao\s+nhiêu(?:\s+vậy\s+ạ)?\s*\??",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Tính khoảng cách từ \1 đến mặt phẳng (\2).",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="colloquial_toi_bao_nhieu_to_tinh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN10_TAO_VOI_GOC",
        pattern=re.compile(
            r"\bĐường\s+thẳng\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s+tạo\s+với\s+mặt\s+phẳng\s*\(([A-Z0-9']{3,6})\)\s+một\s+góc\s+bằng\s+bao\s+nhiêu(?:\s*độ)?\s*\??",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Tính góc giữa đường thẳng \1 và mặt phẳng (\2).",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="colloquial_tao_voi_mot_goc_to_tinh_goc",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN11_COS2_TO_COSIN",
        pattern=re.compile(
            r"\bcos(?:\s*²|\s*\^\s*2)\s+(?:của\s+)?góc\s+(?=giữa|tạo\s+bởi)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="cosin góc ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="canonical_cos2_question_to_cosin",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_SPLIT_ENUM_GOALS",
        pattern=re.compile(r"\s+[a-d]\)\s*(?=(?:Tính|Tìm|Xác\s+định)\b)", re.UNICODE),
        repl=" ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="MULTI_GOAL",
        evidence="drop_enumerator_before_standalone_goal",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_SPLIT_COORDINATED_GOALS",
        pattern=re.compile(
            r"(?:,\s*(?:và|rồi(?:\s+suy\s+ra)?|sau\s+đó)?\s*|\s+(?:rồi(?:\s+suy\s+ra)?|sau\s+đó)\s+)(?=(?:tính|diện\s+tích|khoảng\s+cách|thể\s+tích|góc)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: ". " if "tính" in m.group(0).lower() else ". ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="MULTI_GOAL",
        evidence="split_coordinated_multi_goals",
    )
    # Ensure split sentences starting directly with `diện tích`/`khoảng cách`/`thể tích`/`góc` have `Tính `
    # STRICT GUARD: only when sentence has NO value assignment (`là 60°`, `bằng 2`, `= 3`)!
    # Lowercase the noun phrase after `Tính ` so `split_into_Sentences` never splits an orphan `Tính` clause!
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_CAPITALIZE_SPLIT_GOALS",
        pattern=re.compile(
            r"(\.\s+)(?:tính\s+(?=diện\s+tích|khoảng\s+cách|thể\s+tích|góc|độ\s+dài|[A-Z])|(?![^.]*?(?:\bbằng\b|\blà\b|=)\s*[^\s.]*(?:\d|°|√|\ba\b))(diện\s+tích\s+tam\s+giác|khoảng\s+cách\s+từ|thể\s+tích\s+|góc\s+giữa))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: (
            f". Tính {m.group(2)[0].lower()}{m.group(2)[1:]}"
            if m.group(2)
            else ". Tính "
        ),
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="MULTI_GOAL",
        evidence="ensure_explicit_tinh_on_split_goals",
    )
    # Expand shorthand `Tính SC`, `Tính BD'` (protect `SC²`, `SA+SB`, etc.)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_SHORTHAND_TINH_SEG",
        pattern=re.compile(
            r"\bTính\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)(?=\s*(?:[.,;?!]|$))(?![²^0-9])",
            re.UNICODE,
        ),
        repl=r"Tính độ dài đoạn \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="expand_shorthand_tinh_segment_to_length",
    )

    # Resolve unambiguous 2-line anaphora only when exactly ONE distinct 2-line pair is declared
    two_line_matches = re.findall(
        r"hai\s+đường\s+thẳng\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)\s+và\s+([A-Z][0-9']*'?[A-Z][0-9']*'?)",
        cur,
        re.IGNORECASE | re.UNICODE,
    )
    if len({tuple(sorted(pair)) for pair in two_line_matches}) == 1:
        l1, l2 = two_line_matches[0]
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN09_ANAPHORA_TWO_LINES_GOALS",
            pattern=re.compile(
                r"(?:Ngoài\s+ra\s*,\s*)?hai\s+đường\s+thẳng\s+(?:đó|này)\s+hợp\s+với\s+nhau\s+một\s+góc\s+bao\s+nhiêu\s*\??",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=f"Tính góc giữa hai đường thẳng {l1} và {l2}.",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ANAPHORA_RESOLUTION",
            evidence="unique_immediately_preceding_line_pair",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN09_ANAPHORA_TWO_LINES_NAME",
            pattern=re.compile(r"\bhai\s+đường\s+thẳng\s+(?:đó|này)\b", re.IGNORECASE | re.UNICODE),
            repl=f"hai đường thẳng {l1} và {l2}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="ANAPHORA_RESOLUTION",
            evidence="unique_immediately_preceding_line_pair",
        )

    # `VN09` Described centroid / face-center / foot-distance equivalents
    def _repl_centroid_from_to(m: re.Match[str]) -> str:
        tri, pt = m.group(1), m.group(2)
        if pt in re.findall(r"[A-Z][0-9]*'*", tri):
            return m.group(0)
        g_lbl = _unused_point_label(cur)
        return f"Gọi {g_lbl} là trọng tâm tam giác {tri}. Tính độ dài đoạn {g_lbl}{pt}"

    def _repl_centroid_to_from(m: re.Match[str]) -> str:
        pt, tri = m.group(1), m.group(2)
        if pt in re.findall(r"[A-Z][0-9]*'*", tri):
            return m.group(0)
        g_lbl = _unused_point_label(cur)
        return f"Gọi {g_lbl} là trọng tâm tam giác {tri}. Tính độ dài đoạn {pt}{g_lbl}"

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_CENTROID_DISTANCE_TO_NAMED",
        pattern=re.compile(
            r"\bTính\s+khoảng\s+cách\s+từ\s+trọng\s+tâm\s+(?:của\s+)?tam\s+giác\s+([A-Z0-9']{3,6})\s+(?:đến|tới)\s+(?:(?:đỉnh|điểm)\s+)?([A-Z][0-9']*'?)\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_centroid_from_to,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="DERIVED_POINT",
        evidence="introduce_fresh_named_centroid_for_distance",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_CENTROID_DISTANCE_TO_NAMED_REV",
        pattern=re.compile(
            r"\bTính\s+khoảng\s+cách\s+từ\s+(?:(?:đỉnh|điểm)\s+)?([A-Z][0-9']*'?)\s+(?:đến|tới)\s+trọng\s+tâm\s+(?:của\s+)?tam\s+giác\s+([A-Z0-9']{3,6})\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=_repl_centroid_to_from,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="DERIVED_POINT",
        evidence="introduce_fresh_named_centroid_for_distance",
    )

    if re.search(r"lăng\s+trụ\s+(?:đứng|đều)|hộp\s+chữ\s+nhật|lập\s+phương", cur, re.IGNORECASE):
        def _repl_face_center(m: re.Match[str]) -> str:
            pt = m.group(1)
            face = m.group(2)
            verts = re.findall(r"[A-Z][0-9]*'*", face)
            if len(verts) != 4:
                return m.group(0)
            o_lbl = _unused_point_label(cur, ("O", "I", "K", "P", "Q"))
            return f"Gọi {o_lbl} là trung điểm của cạnh {verts[0]}{verts[2]}. Tính độ dài đoạn {pt}{o_lbl}"

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN09_RIGHT_PRISM_FACE_CENTER",
            pattern=re.compile(
                r"(?i:\bTính\s+khoảng\s+cách\s+từ\s+(?:(?:đỉnh|điểm)\s+)?)([A-Z][0-9']*'?)(?i:\s+(?:đến|tới)\s+tâm\s+(?:của\s+)?mặt\s+bên\s+)((?:[A-Z][0-9]*'*){4})(?![A-Za-zÀ-Ỹà-ỹ0-9'])",
                re.UNICODE,
            ),
            repl=_repl_face_center,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="DERIVED_POINT",
            evidence="center_of_rectangular_side_face_is_diagonal_midpoint",
        )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN09_PROJECTION_FOOT_DISTANCE",
        pattern=re.compile(
            r"\bTính\s+độ\s+dài\s+đoạn(?:\s+thẳng)?\s+nối\s+([A-Z][0-9']*'?)\s+với\s+chân\s+đường\s+vuông\s+góc\s+hạ\s+từ\s+\1\s+(?:xuống|lên)\s+mặt\s+phẳng\s*\(([A-Z0-9']{3,6})\)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Tính khoảng cách từ \1 đến mặt phẳng (\2)",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="distance_to_orthogonal_foot_equals_point_plane_distance",
    )
    # Clean stray double punctuation like `..`
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN06_CLEAN_DOUBLE_PUNCT",
        pattern=re.compile(r"\.\s*\."),
        repl=".",
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="deduplicate_sentence_period",
    )
    return cur, pos_map


_SOLID_NOUN_AHEAD = r"(?=(?:hình\s+|khối\s+)?(?:chóp|lăng\s+trụ|hộp|lập\s+phương|tứ\s+diện)\b)"


def _apply_v3_spacing(cur: str, *, norm0: str, pos_map: list[int], steps: list[VerifiedNormalizationStep],
                      collapse_only: bool = False) -> tuple[str, list[int]]:
    """Run local-first-cutover-acceptance: whitespace typos that hid known phrases ("Cho  hình  hộp", "B,AB=3", "OC=3.Tính").
    Pure typography: no word, number or label changes; a decimal comma (digit,digit) and dotted solids (S.ABCD) are kept."""
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN01_COLLAPSE_SPACES",
        pattern=re.compile(r"[ \t ]{2,}"), repl=" ", steps=steps, scope="TYPOGRAPHY",
        evidence="collapse_repeated_spaces")
    if collapse_only:
        return cur, pos_map
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map, rule_id="VN01_SPACE_AFTER_SEPARATOR",
        pattern=re.compile(r"[,;](?=[A-Za-zÀ-ỹĐđ])|(?<=[0-9)'])\.(?=[A-ZÀ-ỸĐ][a-zà-ỹđ])", re.UNICODE),
        repl=lambda m: m.group(0) + " ", steps=steps, scope="TYPOGRAPHY",
        evidence="space_after_clause_separator")
    return cur, pos_map


def _apply_v3_short_forms(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
) -> tuple[str, list[int]]:
    """Run local-first-cutover-acceptance: elliptical classroom forms rewritten to the full form the parser and the
    Source Gate already read. Every rewrite keeps the same objects, numbers and relation; none adds a fact."""
    unique_solid = _has_unique_declared_solid(cur)
    base_lbl = _implicit_solid_base_in_sentence(cur, use_v2=True) if unique_solid else None
    base_n = len(re.findall(r"[A-Z][0-9]*'*", base_lbl)) if base_lbl else 0

    def sub(rule_id: str, pattern: str, repl: Any, scope: str, evidence: str, flags: int = re.UNICODE) -> None:
        nonlocal cur, pos_map
        cur, pos_map = _apply_safe_sub(cur, norm0=norm0, pos_map=pos_map, rule_id=rule_id,
                                       pattern=re.compile(pattern, flags), repl=repl, steps=steps,
                                       skip_if_cond_or_neg=True, scope=scope, evidence=evidence)

    if base_lbl:
        b = re.escape(base_lbl)
        if base_n == 4:   # "đáy vuông" of a quadrilateral base can only be the square ("đáy vuông góc/tại" excluded)
            sub("VN18_DAY_BARE_SQUARE", rf"\bđáy(?:\s+{b})?\s+vuông\b(?!\s+(?:góc|tại|cân))",
                f"đáy {base_lbl} là hình vuông", "SOLID_BASE", "elliptical_square_base_of_quadrilateral")
        if base_n == 3:
            sub("VN18_DAY_BARE_EQUILATERAL", rf"\bđáy(?:\s+{b})?\s+đều\b",
                f"đáy {base_lbl} là tam giác đều", "SOLID_BASE", "elliptical_equilateral_base_of_triangle")

        def _repl_shape_after(m: re.Match[str]) -> str:
            shape = re.sub(r"\s+", " ", m.group(1))
            tail = "," if m.group(2) and shape == "chữ nhật" else ""
            return f"đáy {base_lbl} là hình {shape}{tail}"

        sub("VN18_DAY_SHAPE_LABEL_AFTER", rf"\bđáy\s+(?:là\s+)?hình\s+(vuông|chữ\s+nhật)\s+{b}(?![\w'])(\s+(?:có|với)(?=\s))?",
            _repl_shape_after, "SOLID_BASE", "base_label_after_shape_noun")
        sub("VN18_PERP_SYMBOL_BARE_BASE", r"⊥\s*(?:mặt\s+)?đáy\b(?!\s*\(?[A-Z])", f"⊥ ({base_lbl})", "SOLID_BASE",
            "resolve_unique_base_after_perp_symbol")
    desc = _unique_solid_descriptor(cur)
    if desc is not None:
        sub("VN18_BARE_VOLUME_IN_GOAL_LIST", r"\b([Tt]ính)\s+thể\s+tích(?=\s+(?:và|theo\s+a)\b)",
            lambda m: f"Tính thể tích khối {desc[0]} {desc[1]}", "GOAL_MARKER", "bind_unique_solid_to_bare_volume_goal")
    sub("VN18_PERP_WITHOUT_VOI", r"\bvuông\s+góc\s+(?=(?:mặt\s+phẳng\s+)?\(\s*(?:[A-Z][0-9]*'?){3,6}\s*\))", "vuông góc với ",
        "LOCAL_ENTITY", "missing_preposition_before_plane")
    sub("VN18_PLANE_NOUN", r"\bmặt\s+(?=\(\s*(?:[A-Z][0-9]*'?){3,6}\s*\))", "mặt phẳng ", "LOCAL_ENTITY",
        "mat_before_parenthesized_plane_is_the_plane")
    sub("VN18_EXCLAMATION_END", r"\s*!+\s*$", ".", "TYPOGRAPHY", "sentence_final_exclamation")
    sub("VN18_SQUARE_EDGE_FORM", rf"(là\s+hình\s+vuông)\s+(?:có\s+)?cạnh\s+(?:bằng\s+)?({_VAL})", r"\1 cạnh \2",
        "SOLID_BASE", "square_edge_surface_form")
    sub("VN18_REGULAR_TETRA_EDGE", rf"\b(tứ\s+diện\s+đều\s+(?:[A-Z][0-9]*'?){{4}})\s+(?:có\s+)?cạnh\s+(?:bằng\s+)?({_VAL})",
        r"\1 có cạnh bằng \2", "LOCAL_ENTITY", "regular_tetrahedron_edge_surface_form")
    sub("VN18_PAREN_EDGE", rf"((?:[A-Z][0-9]*'*){{3,6}}\.(?:[A-Z][0-9]*'*){{3,6}}|(?:[A-Z][0-9]*'?){{4}})\s*\(\s*cạnh(?:\s+bằng)?\s+({_VAL})\s*\)",
        r"\1 có cạnh bằng \2", "LOCAL_ENTITY", "parenthesized_edge_to_copula")
    sub("VN18_EDGE_VALUE_COPULA", rf"\b(cạnh\s+(?:đáy|bên))\s+({_VAL})", r"\1 bằng \2", "LOCAL_ENTITY",
        "missing_copula_before_edge_value")
    sub("VN18_GOAL_VERTEX_WORD", r"\btừ\s+đỉnh\s+([A-Z][0-9]*'?)\s+(đến|tới)\b", r"từ \1 \2", "GOAL_MARKER",
        "drop_vertex_noun_before_point_label")
    sub("VN18_PRISM_TRIANGLE_WORD", r"\b(lăng\s+trụ(?:\s+đứng)?)\s+tam\s+giác\s+(?=(?:[A-Z][0-9]*'?){3}\.)", r"\1 ",
        "SOLID_OPENER", "triangle_word_redundant_with_three_vertex_label")
    sub("VN18_GOAL_LEAD_WANT", r"(?:^|(?<=[.!?]\s)|(?P<comma>,\s*))(?:(?:mình|em|tôi|tớ)\s+)?(?:muốn|cần)\s+(?:tính|biết)\s+"
        r"(?=(?:thể\s+tích|diện\s+tích|độ\s+dài|khoảng\s+cách|góc)\b)",
        lambda m: ". Tính " if m.group("comma") else "Tính ", "GOAL_MARKER",
        "wish_lead_is_the_request", re.IGNORECASE | re.UNICODE)
    sub("VN18_HOI_BANG_BAO_NHIEU", r"(?:^|(?<=[.!?]\s))Hỏi\s*:\s*((?:góc|khoảng\s+cách|độ\s+dài|thể\s+tích)\b[^.?!=]*?)\s+"
        r"(?:bằng|là)\s+bao\s+nhiêu(?:\s+độ)?\s*\?", r"Tính \1.", "GOAL_MARKER", "hoi_question_to_request")
    sub("VN18_TINH_LA_BAO_NHIEU", r"\b(Tính\s+(?:góc|khoảng\s+cách|độ\s+dài|thể\s+tích)\b[^.?!=]*?)\s+(?:là|bằng)\s+bao\s+nhiêu"
        r"(?:\s+độ)?\s*\?", r"\1.", "GOAL_MARKER", "redundant_question_tail_after_request")

    def _repl_seg_goals(m: re.Match[str]) -> str:
        segs = re.findall(_SEG, m.group("lst"))
        items = [f"độ dài {s}" for s in segs]
        if m.group("more"):
            return "Tính " + ", ".join(items) + " và "
        return "Tính " + (", ".join(items[:-1]) + " và " + items[-1] if len(items) > 1 else items[0])

    sub("VN18_BARE_SEGMENT_GOAL_LIST",
        rf"\bTính\s+(?:độ\s+dài\s+)?(?:(?:các|hai|ba)\s+(?:cạnh|đoạn(?:\s+thẳng)?)\s+)?"
        rf"(?P<lst>{_SEG}(?:\s*,\s*{_SEG})*(?:\s*,?\s*và\s+{_SEG})?)"
        rf"(?:(?=\s*(?:[.?!]|$))|(?P<more>\s*,?\s+và\s+)(?=(?:góc|thể\s+tích|khoảng\s+cách|diện\s+tích)\b))",
        _repl_seg_goals, "GOAL_MARKER", "bare_segment_goal_is_its_length")
    return cur, pos_map


def _apply_v4_p13_surface_closure(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
) -> tuple[str, list[int]]:
    """v4-only surface closure (run `production-runtime-default-cutover`, Phase C). Every rewrite is a paraphrase into a
    form the deterministic parser already reads; facts are never added: the base label must be the unique declared
    solid's own base, compact distances keep their two operands, and conditional / negated sentences are skipped."""
    # Existential textbook opener ("Giả sử ta có khối chóp T.KLMN...") — strictly NOT a hypothetical relation condition!
    steps_before_ex = len(steps)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN20_EXISTENTIAL_OPENER",
        pattern=re.compile(
            r"^\s*Giả\s+sử\s+(?:ta\s+)?có\s+(?:một\s+)?(hình|khối)\s+(chóp|tứ\s+diện|lăng\s+trụ|lập\s+phương|hộp|nón|trụ|cầu)\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"Cho {m.group(1).lower()} {m.group(2).lower()}",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=False,
        scope="SOLID_DECLARATION",
        evidence="existential_textbook_opener_to_cho",
    )
    if len(steps) > steps_before_ex:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN20_KHI_DO_ASK",
            pattern=re.compile(
                r"(?:(?<=^)|(?<=[.!?]\s))Khi\s+đó\s*,?\s+(?=(?:hãy\s+)?(?:tính|tìm|xác\s+định|dựng)\b)",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="Hãy ",
            steps=steps,
            skip_if_cond_or_neg=False,
            scope="GOAL_MARKER",
            evidence="existential_followed_by_khi_do_goal_verb",
        )
    # Benign similarity/scale meta-note ("Không cần cho/biết/cung cấp độ dài cạnh/kích thước cạnh, hãy xác định...")
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN20_META_NO_NUMERIC_LENGTH",
        pattern=re.compile(
            r"(?:(?<=^)|(?<=[.!?]\s))(?:Không|Chưa)\s+cần\s+(?:cho|biết|cung\s+cấp|nêu|ghi)(?:\s+thêm)?\s+"
            r"(?:độ\s+dài(?:\s+(?:các\s+)?cạnh)?|kích\s+thước(?:\s+(?:các\s+)?cạnh|\s+hình)?)\s*(?:,\s*|\.\s+)"
            r"(?=(?:hãy\s+)?(?:tính|tìm|xác\s+định|dựng|vẽ)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="strip_benign_no_numeric_length_meta_note",
    )
    # B3 projection operand phrasing: "lên cạnh SB" -> "lên đường thẳng SB" (line projection source-gate alignment)
    pt = r"[A-Z][0-9]*'*"
    seg = rf"(?:{pt}){{2}}"
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN20_PROJECTION_CANH_TO_LINE",
        pattern=re.compile(
            rf"(hình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+(?:(?:điểm|đỉnh)\s+)?{pt}\s+(?:lên|trên)\s+)cạnh\s+(?={seg}(?![\w']))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"{m.group(1)}đường thẳng ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="projection_onto_edge_to_line",
    )
    # B3 midpoint equivalence WITH strict non-equivalence guard:
    # ONLY rewrite when BOTH explicit on-segment/between AND equal distances to endpoints co-occur!
    # NEVER rewrites bare "SM = MA" without collinearity/on-segment.
    def _mid_equiv_repl(m: re.Match[str]) -> str:
        a_pt, b_pt, mid_pt = m.group("a"), m.group("b"), m.group("m")
        e1_pts = re.findall(pt, m.group("e1"))
        e2_pts = re.findall(pt, m.group("e2"))
        b1, b2 = m.group("b1"), m.group("b2")
        if b1 and b2 and {b1, b2} != {a_pt, b_pt}:
            return m.group(0)
        if len(e1_pts) == 2 and len(e2_pts) == 2 and {frozenset(e1_pts), frozenset(e2_pts)} == {frozenset((mid_pt, a_pt)), frozenset((mid_pt, b_pt))}:
            return f"Gọi {mid_pt} là trung điểm của đoạn thẳng {a_pt}{b_pt}"
        return m.group(0)

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN20_MIDPOINT_BETWEEN_EQUIDISTANT",
        pattern=re.compile(
            rf"\b[Tt]rên\s+đoạn(?:\s+thẳng)?\s+(?P<a>{pt})(?P<b>{pt})\s+lấy\s+(?:điểm\s+)?(?P<m>{pt})\s+"
            rf"(?:nằm\s+giữa\s+(?P<b1>{pt})\s+và\s+(?P<b2>{pt})\s+)?sao\s+cho\s+(?P<e1>{seg})\s*=\s*(?P<e2>{seg})(?![\w'])",
            re.UNICODE,
        ),
        repl=_mid_equiv_repl,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="on_segment_and_equidistant_implies_midpoint",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN20_MIDPOINT_BETWEEN_EQUIDISTANT",
        pattern=re.compile(
            rf"\b(?:[Gg]ọi\s+)?(?P<m>{pt})\s+là\s+điểm\s+(?:nằm\s+trên|thuộc)\s+đoạn(?:\s+thẳng)?\s+(?P<a>{pt})(?P<b>{pt})\s+"
            rf"(?:nằm\s+giữa\s+(?P<b1>{pt})\s+và\s+(?P<b2>{pt})\s+)?sao\s+cho\s+(?P<e1>{seg})\s*=\s*(?P<e2>{seg})(?![\w'])",
            re.UNICODE,
        ),
        repl=_mid_equiv_repl,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="point_on_segment_and_equidistant_implies_midpoint",
    )
    # Avoid spurious conditional marker "khi" inside "thiết diện [của khối ...] khi cắt [khối] bởi mặt phẳng (...)"
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN20_SECTION_KHI_CAT",
        pattern=re.compile(
            r"(thiết\s+diện|mặt\s+cắt)((?:\s+của\s+(?:hình|khối)[^,.;?!]{0,36})?)\s+khi\s+cắt(?:\s+(?:hình|khối)(?:\s+đó)?)?\s+(?=bởi\s+(?:mặt\s+phẳng|mp)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1\2 cắt ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="strip_redundant_khi_in_section_cut_phrase",
    )
    # Separate "đáy <poly> là <central_poly> [có] cạnh [bằng] <side>, tâm <P>" into two clauses ONLY for centrally symmetric polygons
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN21_BASE_SIDE_BEFORE_CENTER",
        pattern=re.compile(
            rf"(?P<head>đáy\s+(?P<v>(?:{pt}){{3,6}})\s+là\s+(?P<shape>hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|tam\s+giác\s+đều)\s+(?:có\s+)?cạnh\s+(?:bằng\s+)?(?P<side>[^\s,.;!?()]+))\s*,\s*(?:có\s+)?tâm\s+(?:là\s+)?(?P<ctr>{pt})(?![\w'])",
            re.UNICODE,
        ),
        repl=lambda m: f"{m.group('head')}. Gọi {m.group('ctr')} là tâm của {m.group('shape')} {m.group('v')}",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BASE_POLYGON",
        evidence="split_base_side_and_centrally_symmetric_polygon_center",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN21_DIST_XUONG_TO_DEN",
        pattern=re.compile(
            rf"(khoảng\s+cách\s+(?:từ\s+)?(?:(?:điểm|đỉnh)\s+)?{pt}\s+)xuống(\s+(?:(?:mặt\s+phẳng|mp|đường\s+thẳng|cạnh)\s+)?\(?[A-Z])",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1đến\2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="distance_point_plane_xuong_synonym_of_den",
    )
    # "hộp chữ nhật ABCD.A'B'C'D'" without "hình/khối" (the parser declares only "hình|khối hộp chữ nhật").
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_BARE_CUBOID_NOUN",
        pattern=re.compile(r"(?<![\w])(?<!hình )(?<!khối )(?<!Hình )(?<!Khối )hộp\s+chữ\s+nhật\s+(?=(?:[A-Z][0-9]*'*){4}\.(?:[A-Z][0-9]*'*){4}(?![\w']))", re.UNICODE),
        repl="hình hộp chữ nhật ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_NOTATION",
        evidence="bare_cuboid_noun_to_hinh_hop_chu_nhat",
    )
    # Compact distance goals: d(XY; ZT) segment–segment, d(P; (XYZ)) point–plane, d(P; XY) point–line.
    pt = r"[A-Z][0-9]*'*"
    seg = rf"(?:{pt}){{2}}"
    opt_kc = r"(?:(?i:khoảng\s+cách|k/c)\s+)?"
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_COMPACT_DISTANCE",
        pattern=re.compile(rf"(?<![\w']){opt_kc}d\s*\(\s*({seg})\s*[;,]\s*({seg})\s*\)", re.UNICODE),
        repl=r"khoảng cách giữa \1 và \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="compact_distance_two_lines",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_COMPACT_DISTANCE",
        pattern=re.compile(rf"(?<![\w']){opt_kc}d\s*\(\s*({pt})\s*[;,]\s*\(\s*((?:{pt}){{3,6}})\s*\)\s*\)", re.UNICODE),
        repl=r"khoảng cách từ \1 đến (\2)",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="compact_distance_point_plane",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_COMPACT_DISTANCE",
        pattern=re.compile(rf"(?<![\w']){opt_kc}d\s*\(\s*({pt})\s*[;,]\s*({seg})\s*\)", re.UNICODE),
        repl=r"khoảng cách từ \1 đến đường thẳng \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="compact_distance_point_line",
    )
    desc = _unique_solid_descriptor(cur)
    if desc is None or "." not in desc[1]:
        return cur, pos_map
    kind, name = desc
    left, right = name.split(".", 1)
    base = left if re.search(r"lăng\s+trụ|hộp|lập\s+phương", kind, re.IGNORECASE) else right
    if not re.fullmatch(rf"(?:{pt}){{3,6}}", base):
        return cur, pos_map
    shape = r"(?:hình\s+(?:vuông|chữ\s+nhật|thoi|bình\s+hành|thang)|tam\s+giác)\b"
    # "đáy ABCD hình vuông" → "đáy ABCD là hình vuông" (only the solid's own base label).
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_BASE_LABEL_SHAPE_COPULA",
        pattern=re.compile(rf"\bđáy\s+{re.escape(base)}\s+(?={shape})", re.UNICODE),
        repl=f"đáy {base} là ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="insert_copula_between_unique_base_label_and_shape",
    )
    # "biết đáy là tam giác đều …" → "biết đáy ABC là tam giác đều …" (unique solid ⇒ its base).
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_UNNAMED_BASE_IS_SHAPE",
        pattern=re.compile(rf"\bđáy\s+là\s+(?={shape})", re.UNICODE),
        repl=f"đáy {base} là ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="bind_unique_solid_base_label_to_unnamed_base_shape",
    )
    # "<solid> (minh họa …) với ABC là tam giác đều" → "<solid> có đáy ABC là tam giác đều" (ABC = the solid's base).
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_VOI_BASE_IS_SHAPE",
        pattern=re.compile(rf"(?<={re.escape(name)})(\s*\([^()]*\))?\s+với\s+{re.escape(base)}\s+là\s+(?={shape})", re.UNICODE),
        repl=lambda m: f"{m.group(1) or ''} có đáy {base} là ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="voi_base_label_is_shape_to_co_day",
    )
    # "cạnh SA = 3 vuông góc với (mặt phẳng) (ABC)" → "SA = 3 và SA vuông góc với (ABC)".
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_EDGE_LENGTH_AND_PERP",
        pattern=re.compile(rf"\bcạnh\s+(?P<s>{_SEG})\s*=\s*(?P<v>{_VAL})\s+vuông\s+góc\s+với\s+(?:mặt\s+phẳng\s+|mặt\s+|đáy\s+)?\((?P<pl>(?:{pt}){{3,6}})\)", re.UNICODE),
        repl=lambda m: f"{m['s']} = {m['v']} và {m['s']} vuông góc với ({m['pl']})",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="split_edge_length_and_perpendicular",
    )
    # "PE = 4a√3 vuông góc với mặt phẳng (EFGH)" (inline length + perpendicular without leading "cạnh ").
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_INLINE_LEN_PERP_SPLIT",
        pattern=re.compile(
            rf"(?<![\w'])(?P<s>{_SEG})\s*=\s*(?P<v>{_QTY_CHAR})\s+"
            rf"(?:vuông\s+góc(?:\s+với)?|⊥)\s+"
            rf"(?P<pl>(?:(?:mặt\s+phẳng|mp)\s+)?\((?:{pt}){{3,6}}\)|(?:mặt\s+phẳng\s+|mặt\s+)?đáy)(?![\w'])",
            re.UNICODE,
        ),
        repl=lambda m: f"{m['s']} = {m['v']}, {m['s']} vuông góc với {m['pl']}",
        steps=steps,
        skip_if_cond_or_neg=True,
        skip_if_sentence_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="split_inline_segment_length_and_perpendicularity",
    )
    # "các cạnh DE = 4a, HD vuông góc..." (plural marker preceding ONE segment equality, not a list).
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_PLURAL_CAC_CANH_SINGLE_SEG",
        pattern=re.compile(
            rf"\bcác\s+cạnh\s+(?P<s>{_SEG})\s*=\s*(?P<v>{_QTY_CHAR})(?=$|[\s,.;:!?])(?!\s*(?:,|và)\s*{_SEG}\s*=)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"{m['s']} = {m['v']}",
        steps=steps,
        skip_if_cond_or_neg=True,
        skip_if_sentence_neg=True,
        scope="LOCAL_ENTITY",
        evidence="strip_redundant_plural_cac_canh_before_single_segment_equality",
    )
    labels = re.findall(pt, base)
    base_edges = {frozenset((labels[i], labels[(i + 1) % len(labels)])) for i in range(len(labels))}

    def _is_base_edge(s: str) -> bool:
        return frozenset(re.findall(pt, s)) in base_edges

    # "với các kích thước của hai cạnh đáy lần lượt là AB = x, AD = y" → "có AB = x, AD = y" (both must be base edges).
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN19_BASE_EDGE_DIMENSIONS",
        pattern=re.compile(rf"\bvới\s+các\s+kích\s+thước\s+(?:của\s+)?(?:hai\s+)?cạnh\s+đáy\s+(?:lần\s+lượt\s+)?là\s+"
                           rf"(?P<s1>{_SEG})\s*=\s*(?P<v1>{_VAL})\s*(?:,|\s+và)\s*(?P<s2>{_SEG})\s*=\s*(?P<v2>{_VAL})", re.UNICODE),
        repl=lambda m: (f"có {m['s1']} = {m['v1']}, {m['s2']} = {m['v2']}"
                        if _is_base_edge(m["s1"]) and _is_base_edge(m["s2"]) and m["s1"] != m["s2"] else m.group(0)),
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY_LIST",
        evidence="named_base_edge_dimensions",
    )
    # "còn đường cao AA' có độ dài z" → ", AA' = z" only on a RIGHT prism whose lateral edge AA' is its height.
    if re.search(r"lăng\s+trụ\s+(?:đứng|đều)|hộp\s+chữ\s+nhật|lập\s+phương", cur, re.IGNORECASE) and "." in name:
        def _lateral(s: str) -> bool:
            a, b = (re.findall(pt, s) + ["", ""])[:2]
            return (a in labels and b == a + "'") or (b in labels and a == b + "'")

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN19_RIGHT_PRISM_HEIGHT_EDGE",
            pattern=re.compile(rf"\s*,?\s+còn\s+đường\s+cao\s+(?P<s>{_SEG})\s+(?:có\s+độ\s+dài|dài|bằng)\s+(?P<v>{_VAL})", re.UNICODE),
            repl=lambda m: f", {m['s']} = {m['v']}" if _lateral(m["s"]) else m.group(0),
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="LOCAL_ENTITY",
            evidence="right_prism_height_is_lateral_edge",
        )
    return cur, pos_map


def _resolve_normalizer_flags(normalizer_version: str) -> tuple[bool, bool, bool, str]:
    norm_req = str(normalizer_version or "v2").strip().lower()
    use_v4 = norm_req in ("v4", "4", SLM_VERIFIED_NORMALIZER_V4_VERSION)
    use_v3 = use_v4 or (norm_req in ("v3", "3", SLM_VERIFIED_NORMALIZER_V3_VERSION))
    use_v2 = use_v3 or (norm_req not in ("v1", "1", SLM_VERIFIED_NORMALIZER_V1_VERSION))
    out_ver = (
        SLM_VERIFIED_NORMALIZER_V4_VERSION
        if use_v4
        else (
            SLM_VERIFIED_NORMALIZER_V3_VERSION
            if use_v3
            else (SLM_VERIFIED_NORMALIZER_VERSION if use_v2 else SLM_VERIFIED_NORMALIZER_V1_VERSION)
        )
    )
    return use_v2, use_v3, use_v4, out_ver


def _find_typo_flags(norm0: str, *, use_v2: bool) -> list[dict[str, Any]]:
    checks = _TYPO_CHECKS + (_TYPO_CHECKS_V2_EXTRA if use_v2 else ())
    ambiguity_flags: list[dict[str, Any]] = []
    for tag, pat in checks:
        for m in pat.finditer(norm0):
            ambiguity_flags.append(
                {
                    "code": "TYPO_REQUIRES_CONFIRMATION",
                    "tag": tag,
                    "excerpt": m.group(0),
                    "span": [m.start(), m.end()],
                }
            )
    return ambiguity_flags


def _p3_expansion_enabled() -> bool:
    try:
        from app.ai.local_slm_runtime import resolve_p3_expansion_enabled

        return bool(resolve_p3_expansion_enabled())
    except Exception:
        return str(os.getenv("LOCAL_SLM_P3_EXPANSION", "1")).strip().lower() not in ("0", "false", "no", "off")


def _apply_phase3_p3_surface_closure(
    cur: str,
    *,
    norm0: str,
    pos_map: list[int],
    steps: list[VerifiedNormalizationStep],
) -> tuple[str, list[int]]:
    """Phase 3 (`LOCAL_SLM_P3_EXPANSION=1`) compositional Vietnamese surface canonicalization (`v4` only).

    Strictly preserves negation/conditional polarity, entity/point labels, and scalar quantities.
    """
    _NOT_SENT_END = r"(?:(?!\.\s)[^?!])"

    # 1. Strip benign pedagogical task wrapper and accidental double commas
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_PEDAGOGICAL_PREFIX",
        pattern=re.compile(
            r"^\s*(?:Trong\s+bài\s+thực\s+hành\s+sau|Xét\s+bài\s+toán\s+sau)\s*:\s*",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="DISCOURSE",
        evidence="strip_benign_pedagogical_prefix",
    )

    # 1b. Goal-first reordering MUST run BEFORE comma/sentence splitting (note `(?!\.\s)` preserves `N.BCDF` dots)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_GOAL_FIRST_DOI_VOI",
        pattern=re.compile(
            rf"^\s*((?:Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+{_NOT_SENT_END}+?)\s+(?:đối\s+với|trong)\s+((?:(?:hình|khối)\s+)?(?:chóp|lăng\s+trụ|hộp|tứ\s+diện|lập\s+phương){_NOT_SENT_END}*?\bcó\b{_NOT_SENT_END}+?)\s*[.?!]?\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \2. \1.",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="reorder_goal_first_doi_voi_solid",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_GOAL_FIRST_BIET",
        pattern=re.compile(
            rf"^\s*((?:Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+{_NOT_SENT_END}+?)\s*,\s*biết\s+([A-Z][A-Za-z0-9'.]+\s+là\s+(?:hình|khối)\s+{_NOT_SENT_END}+?)\s*[.?!]?\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \2. \1.",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="reorder_goal_first_biet_solid",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_NOT_LA_SOLID_TYPE",
        pattern=re.compile(
            r"\bCho\s+([A-Z0-9']+\.[A-Z0-9']+)\s+là\s+((?:(?:hình|khối)\s+)?(?:lăng\s+trụ(?:\s+(?:đứng|đều|xiên))?|chóp(?:\s+(?:đều|tam\s+giác\s+đều|tứ\s+giác\s+đều))?|hộp(?:\s+chữ\s+nhật)?|lập\s+phương))\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \2 \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="canonicalize_solid_type_before_notation",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_BARE_REG_TET_VOL_BANG_MAY",
        pattern=re.compile(
            r"^\s*(?:thể\s+tích(?:\s+của)?\s+)?((?:khối|hình)\s+tứ\s+diện\s+đều\s+[A-Z0-9']+)\s+(có\s+[^?]+?)\s+bằng\s+(?:mấy|bao\s+nhiêu)\s*\??\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \1 \2. Tính thể tích \1.",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="canonicalize_bare_regular_tetrahedron_volume_question",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_QUESTION_TRONG_SOLID",
        pattern=re.compile(
            rf"^\s*((?:Khoảng\s+cách|Góc|Thể\s+tích|Diện\s+tích|Độ\s+dài){_NOT_SENT_END}+?)\s+trong\s+((?:hình|khối)\s+(?:chóp|lăng\s+trụ|hộp|tứ\s+diện|lập\s+phương)[^?]+?)\s+(?:là|bằng)\s+(?:bao\s+nhiêu|mấy)\s*\??\s*$",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"Cho {m.group(2)}. Tính {m.group(1)[0].lower()}{m.group(1)[1:]}.",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="reorder_question_in_solid_to_cho_tinh",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_DAT_LAM_DAY_DUNG",
        pattern=re.compile(
            r"\bđặt\s+(hình\s+(?:thoi|vuông|chữ\s+nhật|bình\s+hành|thang)|tam\s+giác(?:\s+(?:đều|vuông(?:\s+cân)?|cân))?)\s+([A-Z0-9']+)\s+([^,]+?)\s+làm\s+đáy\s+cho\s+((?:hình|khối)\s+(?:chóp|lăng\s+trụ)[^,;]*?)\s*,\s*dựng\s+",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \4 có đáy \2 là \1 \3. ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="dat_base_lam_day_cho_solid_dung",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_MOT_HOP_DUNG_VOI",
        pattern=re.compile(
            r"^\s*Một\s+((?:hình|khối)\s+hộp\s+chữ\s+nhật\s+[^,;]+?)\s+được\s+dựng\s+với\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Cho \1 có",
        steps=steps,
        count=1,
        skip_if_cond_or_neg=True,
        scope="SOLID_OPENER",
        evidence="canonicalize_box_construction_opener",
    )

    # 2. Safe lexical equivalences (never alters negations/conditionals/roles)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_THANG_GOC_SYNON",
        pattern=re.compile(r"\bthẳng\s+góc\b", re.IGNORECASE | re.UNICODE),
        repl="vuông góc",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="thang_goc_synonym_vuong_goc",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_GOAL_DUONG_CHEO_LEN",
        pattern=re.compile(
            r"((?:Tính|Tìm|Xác\s+định)\s+(?:độ\s+dài\s+)?)\bđường\s+chéo\s+([A-Z][0-9]*'?[A-Z][0-9]*'?)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1đoạn thẳng \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="diagonal_length_goal_equals_segment_length",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_PROJECTION_DINH_SRC",
        pattern=re.compile(
            r"(hình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+)đỉnh\s+([A-Z][0-9]*'?)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1\2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="drop_dinh_before_projection_source",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P4_DINH_CO_HINH_CHIEU",
        pattern=re.compile(
            r"\b[Đđ]ỉnh\s+(?P<src>[A-Z][0-9]*'?)\s+có\s+hình\s+chiếu(?:\s+vuông\s+góc)?\s+"
            r"(?P<prep>lên|trên|xuống)\s+(?P<pl>(?:mặt\s+phẳng\s+)?\([^)]+\)|(?:mặt\s+phẳng\s+|mặt\s+)?đáy)\s+"
            r"(?P<verb>là|trùng\s+với)\s+(?:(?:tâm|điểm)\s+)?(?P<img>[A-Z][0-9]*'?)(?![\w'])",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"Hình chiếu vuông góc của \g<src> \g<prep> \g<pl> \g<verb> \g<img>",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_CLAUSE",
        evidence="canonicalize_dinh_co_hinh_chieu_for_source_gate",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_PROJECTION_XUONG_LEN",
        pattern=re.compile(
            r"(hình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+[A-Z][0-9]*'?)\s+xuống\s+(?=(?:mặt\s+phẳng\s+)?\(|mặt\s+đáy|đáy)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 lên ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="normalize_orthogonal_projection_xuong_to_len",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_TRUNG_VOI_POINT",
        pattern=re.compile(
            r"(hình\s+chiếu\s+vuông\s+góc\s+[^.?!]{1,80}?)\b(?:trùng\s+với|là)\s+điểm\s+(?=[A-Z][0-9]*'*)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1là ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="projection_coincides_with_point",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_TRUNG_VOI_PLAIN",
        pattern=re.compile(
            r"(hình\s+chiếu\s+vuông\s+góc\s+[^.?!]{1,80}?)\btrùng\s+với\s+(?=[A-Z][0-9]*'*)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1là ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="projection_coincides_plain",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_DUONG_CHEO_INTERSECTION",
        pattern=re.compile(
            r"\bgiao\s+điểm\s+của\s+(?:hai\s+)?(?:đường\s+chéo|đường\s+thẳng)\s+([A-Z][0-9]*'?[A-Z][0-9]*'?)\s+và\s+(?:(?:đường\s+thẳng|đường\s+chéo)\s+)?([A-Z][0-9]*'?[A-Z][0-9]*'?)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"giao điểm của \1 và \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="intersection_clean_segment_operands_for_source_gate",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_LAY_INTERSECTION_CLEAN",
        pattern=re.compile(r"\bLấy\s+([A-Z][0-9]*'?)\s+(?=là\s+giao\s+điểm\b)", re.UNICODE),
        repl=r"Gọi \1 ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="lay_to_goi_intersection",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_COMMA_GOI_SPLIT",
        pattern=re.compile(r",\s*(?=Gọi\s+[A-Z][0-9]*'?\s+là\s+)", re.UNICODE),
        repl=". ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="split_comma_before_goi_definition",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_BIET_DIEM_MID",
        pattern=re.compile(r"\bBiết\s+điểm\s+([A-Z][0-9]*'?)\s+là\b", re.IGNORECASE | re.UNICODE),
        repl=r"Gọi \1 là",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="biet_diem_to_goi",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_SPLIT_COMMA_HEIGHT_PERP",
        pattern=re.compile(
            r",\s*(?:đường|chiều)\s+cao\s+([A-Z][0-9]*'?[A-Z][0-9]*'?)\s+(vuông\s+góc\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r". \1 \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="split_height_segment_perpendicular",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_SPLIT_CON_MAT_BEN",
        pattern=re.compile(r",\s*còn\s+(?=(?:mặt\s+bên|tam\s+giác)\b)", re.IGNORECASE | re.UNICODE),
        repl=". ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="split_con_lateral_face_clause",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_SPLIT_BIET_THEM",
        pattern=re.compile(r"([A-Za-z0-9'()]+),\s*biết\s+thêm\s+(?=[A-Z])", re.IGNORECASE | re.UNICODE),
        repl=r"\1. Biết ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="split_biet_them_premise",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_REVERSED_MIDPOINT",
        pattern=re.compile(
            r"\btrung\s+điểm\s+(?:cạnh\s+|đoạn\s+)?([A-Z][0-9]*'?[A-Z][0-9]*'?)\s+là\s+(?:điểm\s+)?([A-Z][0-9]*'?)(?![\w'])",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"gọi \2 là trung điểm cạnh \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_REORDER",
        evidence="canonical_reversed_midpoint",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_NHAN_LAM_DAY",
        pattern=re.compile(
            r"\bnhận\s+((?:hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|hình\s+bình\s+hành|hình\s+thang[^.;]*?|tam\s+giác[^.;]*?)\s+[A-Z0-9']+[^.;]*?)\s+làm\s+đáy\b",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"có đáy \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="nhan_polygon_lam_day_to_co_day",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_TRONG_DO_TAM_GIAC_DAY",
        pattern=re.compile(
            r"(?:,\s*|\s+)trong\s+đó\s+tam\s+giác\s+đáy\s+([A-Z0-9']+)\s+vuông\s+(?:tại|ở)\s+([A-Z][0-9]*'*)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r" có đáy \1 là tam giác vuông tại \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="trong_do_tam_giac_day_vuong",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_CHOP_COMMA_DAY",
        pattern=re.compile(r"\b(chóp\s+[A-Z][A-Za-z0-9']*\.?[A-Z0-9']*)\s*,\s*(?=đáy\b)", re.IGNORECASE | re.UNICODE),
        repl=r"\1 có ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="restore_co_before_day",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_HAI_DAY_TO_DAY",
        pattern=re.compile(r"\bcó\s+hai\s+đáy\s+([A-Z0-9']+)\s+là\b", re.IGNORECASE | re.UNICODE),
        repl=r"có đáy \1 là",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="SOLID_BASE",
        evidence="single_base_phrase_for_box",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_PERP_DAI_LEN",
        pattern=re.compile(
            r"([A-Z][0-9]*'?[A-Z][0-9]*'?)\s+(?:vuông\s+góc(?:\s+với)?|⊥)\s+((?:(?:mặt\s+phẳng|mp)\s+)?\([^)]+\)|(?:mặt\s+)?đáy)\s+(?:dài|và\s+có\s+độ\s+dài)\s+([^\s,.;!?]+)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 vuông góc với \2. \1 = \3",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="EDGE_LENGTH_PERP",
        evidence="split_perpendicular_edge_and_length",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_CHIEU_CAO_HOP_LA_SEG",
        pattern=re.compile(
            r"\b(?:chiều\s+cao\s+của\s+(?:hình|khối)\s+hộp(?:\s+chữ\s+nhật)?\s+là|độ\s+dài\s+cạnh\s+đứng)\s+([A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 =",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="canonicalize_box_height_edge_label",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_CHIEU_CAO_DAY_SEG",
        pattern=re.compile(r"\bchiều\s+cao\s+đáy\s+([A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=", re.IGNORECASE | re.UNICODE),
        repl=r"\1 =",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="canonicalize_trapezoid_altitude_edge_label",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_CANH_BEN_THREE_EQ",
        pattern=re.compile(
            r"\b(?:ba|bốn|3|4)\s+cạnh\s+bên\s+[A-Z0-9']+(?:\s*,\s*[A-Z0-9']+)+\s+đều\s+bằng\s+nhau\s+và\s+(?:đều\s+)?bằng\s+([^\s,.;!?]+)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"các cạnh bên bằng \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="ALL_SOLID_EDGES",
        evidence="canonicalize_named_lateral_edge_equal_list",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_GOC_TAO_BOI_VOI",
        pattern=re.compile(
            r"(?<=góc\s)tạo\s+bởi\s+([^.;?!]+?)\s+với\s+([^.;?!]+?)(?=\s+(?:và|với|,|\.)|\s*[.?]?\s*$)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"giữa \1 và \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="canonicalize_tao_boi_voi_to_giua_va",
    )

    # 3. Context-verified Base Center / Centroid / Chained Equality & Safe Tautology Cleanups
    solid_desc = _unique_solid_descriptor(cur)
    if solid_desc is not None:
        base_tok = _implicit_solid_base_in_sentence(cur) or ""
        bverts = re.findall(r"[A-Z][0-9]*'*", base_tok)
        low_cur = cur.lower()
        if bverts:
            bname_all = "".join(bverts)
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_LEN_MAT_DAY_IMPLICIT",
                pattern=re.compile(
                    r"(hình\s+chiếu\s+vuông\s+góc\s+[^.?!]{1,60}?\blên\s+)(?:mặt\s+đáy|đáy)\b(?!(?-i:\s*\(?[A-Z]))",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl=rf"\1mặt phẳng ({bname_all})",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="SOLID_BASE",
                evidence="resolve_len_mat_day_to_explicit_base",
            )
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_PROJ_AND_EDGE_SPLIT",
                pattern=re.compile(
                    r"(hình\s+chiếu\s+vuông\s+góc\s+[^.?!]{1,80}?\blà\s+[A-Z][0-9]*'*)\s+và\s+(?:cạnh\s+bên\s+)?(?=[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=)",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl=r"\1. Cạnh ",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="CLAUSE_SPLIT",
                evidence="split_projection_and_lateral_edge",
            )
        if len(bverts) == 4:
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_RECT_SQUARE_CENTER_VOI",
                pattern=re.compile(
                    r"\b(hình\s+(?:chữ\s+nhật|vuông|thoi))\s+tâm\s+([A-Z][0-9]*'?)\s+với\s+([^.?!]+?)(?=\.)",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl=rf"\1 với \3. Gọi \2 là giao điểm của {bverts[0]}{bverts[2]} và {bverts[1]}{bverts[3]}",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="CENTER_RESOLUTION",
                evidence="quad_center_moved_to_clean_intersection_sentence",
            )
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_CONJ_CENTER_TAIL",
                pattern=re.compile(
                    r"\s+và\s+([A-Z][0-9]*'?)\s+là\s+tâm\s+hình\s+(?:vuông|chữ\s+nhật|thoi)\s+[A-Z0-9']+(?=\.)",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl=rf". Gọi \1 là giao điểm của {bverts[0]}{bverts[2]} và {bverts[1]}{bverts[3]}",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="CENTER_RESOLUTION",
                evidence="split_conjunctive_quad_center_clause",
            )
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_QUAD_CENTER_TO_DIAG",
                pattern=re.compile(r",?\s*\btâm\s+(?:của\s+)?đáy\s+là\s+(?:điểm\s+)?([A-Z][0-9]*'?)(?![\w'])", re.IGNORECASE | re.UNICODE),
                repl=rf". Gọi \1 là giao điểm của {bverts[0]}{bverts[2]} và {bverts[1]}{bverts[3]}",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="CENTER_RESOLUTION",
                evidence="quad_base_center_as_diagonal_intersection",
            )
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_PROJECTION_TAM_LABEL",
                pattern=re.compile(r"(hình\s+chiếu\s+vuông\s+góc\s+[^.?!]{1,80}?\blà\s+)tâm\s+(?=[A-Z][0-9]*'*)", re.IGNORECASE | re.UNICODE),
                repl=r"\1",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="LOCAL_LEXICAL",
                evidence="strip_tam_noun_before_named_center_point",
            )
            if re.search(r"\blà\s+hình\s+vuông\b", low_cur):
                cur, pos_map = _apply_safe_sub(
                    cur, norm0=norm0, pos_map=pos_map,
                    rule_id="P3_ENTAILED_SQUARE_RIGHT_ANGLE",
                    pattern=re.compile(rf",?\s*góc\s+vuông\s+tại\s+(?:{'|'.join(re.escape(v) for v in bverts)})\b", re.IGNORECASE | re.UNICODE),
                    repl="",
                    steps=steps,
                    skip_if_cond_or_neg=True,
                    scope="ENTAILED_REDUNDANT",
                    evidence="square_already_implies_vertex_right_angles",
                )
        elif len(bverts) == 3:
            bname = "".join(bverts)
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_TRI_CENTROID_TO_CALL",
                pattern=re.compile(r",?\s*\btrọng\s+tâm\s+đáy\s+là\s+(?:điểm\s+)?([A-Z][0-9]*'?)(?![\w'])", re.IGNORECASE | re.UNICODE),
                repl=rf". Gọi \1 là trọng tâm tam giác {bname}",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="CENTER_RESOLUTION",
                evidence="triangle_base_centroid_resolution",
            )

        if re.search(r"\b(?:hình|khối)\s+lập\s+phương\b", low_cur):
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_CUBE_ENTAILED_FACES",
                pattern=re.compile(
                    r",\s*sáu\s+mặt\s+đều\s+là\s+hình\s+vuông\s+bằng\s+nhau(?:\s+và\s+các\s+cạnh\s+bên\s+[^.?!]+)?",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl="",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="ENTAILED_REDUNDANT",
                evidence="cube_implies_six_equal_square_faces_and_vertical_edges",
            )
        if re.search(r"\b(?:hình|khối)\s+(?:lăng\s+trụ\s+đứng|hộp\s+chữ\s+nhật)\b", low_cur):
            base_top_m = re.search(
                r"\b([A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,5})\.([A-Z][0-9]*'?(?:[A-Z][0-9]*'?){2,5})(?![A-Z0-9'])",
                solid_desc[1],
            )
            if base_top_m is not None:
                b_not, t_not = base_top_m.group(1), base_top_m.group(2)
                cur, pos_map = _apply_safe_sub(
                    cur, norm0=norm0, pos_map=pos_map,
                    rule_id="P4_PRISM_ENTAILED_PARALLEL_BASES",
                    pattern=re.compile(
                        rf"\s*,\s*hai\s+đáy\s+\((?:{re.escape(b_not)}|{re.escape(t_not)})\)\s+và\s+\((?:{re.escape(t_not)}|{re.escape(b_not)})\)\s+song\s+song(?:\s+với\s+nhau)?(?=\s*,|\s+và\b|\.)",
                        re.IGNORECASE | re.UNICODE,
                    ),
                    repl="",
                    steps=steps,
                    skip_if_cond_or_neg=True,
                    scope="ENTAILED_REDUNDANT",
                    evidence="right_prism_opposite_bases_are_parallel_by_definition",
                )
                cur, pos_map = _apply_safe_sub(
                    cur, norm0=norm0, pos_map=pos_map,
                    rule_id="P4_RIGHT_PRISM_ENTAILED_LATERAL_PERP",
                    pattern=re.compile(
                        rf"\s*,\s*(?:tất\s+cả\s+)?(?:các\s+)?cạnh\s+bên(?:\s+đều)?\s+vuông\s+góc\s+với\s+(?:(?:mặt\s+phẳng\s+)?\({re.escape(b_not)}\)|(?:mặt\s+phẳng\s+|mặt\s+)?đáy)(?=\s*(?:,|\s+và\s+|\.))",
                        re.IGNORECASE | re.UNICODE,
                    ),
                    repl="",
                    steps=steps,
                    skip_if_cond_or_neg=True,
                    scope="ENTAILED_REDUNDANT",
                    evidence="right_prism_lateral_edges_are_perpendicular_to_base",
                )
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_PRISM_TWO_BASES_EQUAL_TRI",
                pattern=re.compile(
                    r"hai\s+đáy\s+([A-Z0-9']+)\s+và\s+[A-Z0-9']+\s+là\s+hai\s+tam\s+giác\s+đều\s+bằng\s+nhau\s+(?:cạnh\s+)?([A-Z0-9']+\s*=\s*[^\s,.;!?]+)\s*(?:,\s*các\s+mặt\s+bên\s+đều\s+là\s+hình\s+chữ\s+nhật)?",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl=r"đáy \1 là tam giác đều có \2",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="ENTAILED_REDUNDANT",
                evidence="right_prism_two_congruent_equilateral_bases",
            )
            cur, pos_map = _apply_safe_sub(
                cur, norm0=norm0, pos_map=pos_map,
                rule_id="P3_BOX_ENTAILED_LATERAL_EDGES",
                pattern=re.compile(
                    r"(?:^|(?<=[.!?]\s))Biết\s+(?:bốn|4)\s+cạnh\s+bên\s+[A-Z0-9']+(?:\s*,\s*[A-Z0-9']+)+\s+đều\s+bằng\s+nhau\s+và\s+vuông\s+góc\s+với\s+(?:mặt\s+phẳng\s+)?(?:\([^)]+\)|(?:mặt\s+)?đáy)\s*\.",
                    re.IGNORECASE | re.UNICODE,
                ),
                repl="",
                steps=steps,
                skip_if_cond_or_neg=True,
                scope="ENTAILED_REDUNDANT",
                evidence="rectangular_box_implies_equal_vertical_lateral_edges",
            )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_REGULAR_PYR_LATERAL_EQ_CHAIN",
        pattern=re.compile(
            r",?\s*(?:đồng\s+thời\s+)?các\s+cạnh\s+bên\s+[A-Z0-9']+(?:\s*=\s*[A-Z0-9']+)+\s+và\s+có\s+([A-Z][0-9]*'?[A-Z][0-9]*'?\s*=\s*[^\s,.;!?]+)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r". Cạnh bên \1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="ENTAILED_REDUNDANT",
        evidence="regular_pyramid_lateral_edges_chain_with_explicit_side",
    )

    def _expand_chain_eq(m: re.Match[str]) -> str:
        chain = m.group(1)
        val = m.group(2)
        segs = [s.strip() for s in chain.split("=") if s.strip()]
        if not segs or not all(re.fullmatch(r"[A-Z][0-9]*'?[A-Z][0-9]*'?", s) for s in segs):
            return m.group(0)
        return ", ".join(f"{s} = {val}" for s in segs[:2])

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_EXPAND_CHAIN_EQUALITY",
        pattern=re.compile(
            r"\b((?:[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=\s*)+[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*([^\s,.;!?]+)",
            re.UNICODE,
        ),
        repl=_expand_chain_eq,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_LEXICAL",
        evidence="expand_chained_segment_equality",
    )

    # 4. Split mixed multi-value sentences cleanly (`có đáy X cạnh 2a, KU = 2a√3` or `và cạnh bên FF' = 3a` or `và đường cao bằng 2a√3`)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_SPLIT_COMMA_HEIGHT_EDGE",
        pattern=re.compile(
            r"(\bcạnh\s+[^\s,.;!?]{1,16})(?:\s*,\s*|\s+và\s+)(?=(?:[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=|cạnh\s+bên\s+[A-Z]|độ\s+dài\s+cạnh\s+bên|đường\s+cao\s+(?:bằng|=)|chiều\s+cao\s+(?:bằng|=)|cạnh\s+[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=))",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1. ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="separate_base_edge_value_and_height_edge_sentence",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_SPLIT_CENTER_HEIGHT_SEG",
        pattern=re.compile(
            r"(Gọi\s+([A-Z][0-9]*'?)\s+là\s+giao\s+điểm[^.?!]+?)\s+và\s+chiều\s+cao\s+([A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*([^\s,.;!?]+)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1. \3 = \4",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="split_regular_pyramid_center_and_height_segment",
    )

    # 5. Punctuation cleanup + goal normalization
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_TRAILING_DOI_VOI_SOLID",
        pattern=re.compile(
            r"((?:(?<=^)|(?<=[.!?]\s))(?:Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+[^.?!]+?)\s+đối\s+với\s+(?:hình|khối)\s+(?:chóp|lăng\s+trụ|hộp|tứ\s+diện|lập\s+phương)(?:\s+(?:đều|đứng|chữ\s+nhật|xiên))*\s+[A-Z0-9'.]+\s*(?=[.?!]?$)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="strip_redundant_solid_suffix_in_goal",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P4_SPLIT_SEG_EQ_AND_SAME_SEG_PERP",
        pattern=re.compile(
            r"\b(?P<s1>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s*=\s*(?P<v>[^\s,.;!?]+)\s+và\s+(?P<s2>[A-Z][0-9]*'?[A-Z][0-9]*'?)\s+(?=vuông\s+góc\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"{m.group('s1')} = {m.group('v')}. {m.group('s2')} " if m.group("s1") == m.group("s2") else m.group(0),
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="split_same_segment_length_and_perpendicularity_into_two_sentences",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P4_SPLIT_SOLID_CO_MULTI_SEG",
        pattern=re.compile(
            r"((?:^|(?<=[.!?]\s))(?:Cho|Xét)\s+(?:hình|khối)\s+(?:hộp\s+chữ\s+nhật|lăng\s+trụ(?:\s+(?:đứng|đều|tam\s+giác|tứ\s+giác))?|chóp(?:\s+(?:đều|tam\s+giác|tứ\s+giác))?)\s+[A-Z][0-9]*'?(?:\.?[A-Z0-9']+){2,})\s+có\s+(?=(?:[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=\s*[^\s,.;!?]+\s*,\s*){2}[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=)",
            re.IGNORECASE | re.UNICODE | re.MULTILINE,
        ),
        repl=r"\1. Biết ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_SPLIT",
        evidence="separate_solid_declaration_from_three_segment_equalities",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_SPLIT_MULTI_GOAL_VA",
        pattern=re.compile(
            r"((?:(?<=^)|(?<=[.!?]\s))(?:Hãy\s+)?(?:Tính|Tìm|Xác\s+định)\s+(?!.*?\bbiết\b)(?!.*?\b(?:nội|ngoại)\s+tiếp\s+(?:và|cùng)\b)[^.?!]+?)\s+và\s+(?=(?:góc|khoảng\s+cách|độ\s+dài|thể\s+tích|diện\s+tích|bán\s+kính|côsin|cos|sin)\b)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1. Tính ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="GOAL_MARKER",
        evidence="split_compound_va_goals",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_CAPITALIZE_SPLIT_EDGE_PREFIX",
        pattern=re.compile(
            r"(\.\s+)(cạnh\s+bên\s+[A-Z]|độ\s+dài\s+cạnh\s+bên|đường\s+cao\s+(?:bằng|=)|chiều\s+cao\s+(?:bằng|=)|cạnh\s+[A-Z][0-9]*'?[A-Z][0-9]*'?\s*=)",
            re.UNICODE,
        ),
        repl=lambda m: f"{m.group(1)}{m.group(2)[0].upper()}{m.group(2)[1:]}",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="TYPOGRAPHY",
        evidence="capitalize_sentence_start_after_edge_height_split",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="P3_PUNCTUATION_CLEANUP",
        pattern=re.compile(r"(?:\.\s*,\s*|,\s*,)", re.UNICODE),
        repl=". ",
        steps=steps,
        skip_if_cond_or_neg=False,
        scope="TYPOGRAPHY",
        evidence="collapse_stray_period_comma_or_double_comma",
    )
    return cur, pos_map


def detect_ambiguous_typos(
    raw_text: str,
    *,
    normalizer_version: str = "v4",
) -> tuple[dict[str, Any], ...]:
    """Detect non-autocorrectable Vietnamese geometry typos without running full normalization or SequenceMatcher."""
    use_v2, _use_v3, _use_v4, _out_ver = _resolve_normalizer_flags(normalizer_version)
    norm0 = normalize_problem_text(raw_text or "")
    return tuple(_find_typo_flags(norm0, use_v2=use_v2))


def normalize_for_slm_grounding(
    raw_text: str,
    *,
    normalizer_version: str = "v2",
) -> VerifiedNormalizationResult:
    """Apply conservative, span-audited Vietnamese geometry surface canonicalization.

    Pass ``normalizer_version="v1"`` for frozen AXO HYBRID /6, ``"v2"`` (default)
    for AXO HYBRID /7, or ``"v3"`` for AXO HYBRID /9 deterministic language closure.
    """
    use_v2, use_v3, use_v4, out_ver = _resolve_normalizer_flags(normalizer_version)

    norm0 = normalize_problem_text(raw_text or "")
    norm0_to_raw = _build_norm0_to_raw_map(raw_text or "", norm0)
    steps: list[VerifiedNormalizationStep] = []

    # 1. Typo detection guard (§6.C2): detect and NEVER auto-rewrite
    ambiguity_flags = _find_typo_flags(norm0, use_v2=use_v2)
    if ambiguity_flags:
        return VerifiedNormalizationResult(
            normalizer_version=out_ver,
            original_text=raw_text or "",
            canonical_text=norm0,
            changed=False,
            typo_detected=True,
            ambiguity_flags=tuple(ambiguity_flags),
            steps=(),
            char_orig_map=tuple(norm0_to_raw),
        )

    cur = norm0
    pos_map = list(range(len(norm0) + 1))

    if use_v3:
        # Controlled 1-1 diacritic projection for pure diacritic-free geometry inputs (never runs on accented typo text!)
        from app.ai.compositional_clause_analysis import normalize_with_spans

        mapped_df = normalize_with_spans(norm0, project_diacritic_free=True)
        if mapped_df.diacritic_projected and mapped_df.normalized_text != norm0:
            unsafe_df, _ = sentence_has_unsafe_polarity_or_role(mapped_df.normalized_text)
            if not unsafe_df:
                proj_text = mapped_df.normalized_text
                steps.append(
                    VerifiedNormalizationStep(
                        rule_id="VN00_DIACRITIC_FREE_PROJECTION",
                        original_span=(0, len(norm0)),
                        original_excerpt=norm0,
                        normalized_excerpt=proj_text,
                        validation_result="VALIDATED_MEANING_PRESERVING",
                        ambiguity_status="UNAMBIGUOUS",
                        original_clause_id=0,
                        original_entity_refs=tuple(dict.fromkeys(_ENTITY_REF_RE.findall(norm0))),
                        scope="DIACRITIC_PROJECTION",
                        polarity="AFFIRMATIVE",
                        semantic_equivalence_evidence="controlled_1to1_diacritic_free_geometry_projection",
                        preconditions_checked=("diacritic_free_only", "non_geometry_decoy_guard", "polarity_invariance"),
                        allowed_fact_kinds=("diacritic_projection",),
                        forbidden_fact_kinds=("accented_typo", "conditional", "negated", "yes_no_question", "proof_goal"),
                        layer1_verified=True,
                    )
                )
                cur = proj_text
                pos_map = [*mapped_df.char_orig_start, len(norm0)]
        cur, pos_map = _apply_v3_spacing(cur, norm0=norm0, pos_map=pos_map, steps=steps, collapse_only=True)
        cur, pos_map = _apply_v3_pre_closure(cur, norm0=norm0, pos_map=pos_map, steps=steps, use_v4=use_v4)

    # VN01: Whitespace inside parens / around punctuation / explicit degree word
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN01_PARENS",
        pattern=re.compile(r"\(\s+([A-Z0-9']+)\s*\)|\(\s*([A-Z0-9']+)\s+\)"),
        repl=lambda m: f"({m.group(1) or m.group(2)})",
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="strip_redundant_paren_spaces",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN01_SOLID_DOT_SPACE",
        pattern=re.compile(r"\b([A-Z][0-9]*'*)\s*\.\s+([A-Z][0-9']*(?:[A-Z0-9']*){2,})\b"),
        repl=lambda m: f"{m.group(1)}.{m.group(2)}",
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="normalize_solid_dot_notation",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN01_PUNCT_SPACE",
        pattern=re.compile(r"\s+([,.;:!?])"),
        repl=lambda m: m.group(1),
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="normalize_punctuation_spacing",
    )
    if use_v3:
        cur, pos_map = _apply_v3_spacing(cur, norm0=norm0, pos_map=pos_map, steps=steps)
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN01_DEG_WORD",
        pattern=re.compile(r"(\d+)\s*độ\b", re.IGNORECASE | re.UNICODE),
        repl=lambda m: f"{m.group(1)}°",
        steps=steps,
        scope="TYPOGRAPHY",
        evidence="morphological_degree_unit_equivalence",
    )

    # VN02: Non-mathematical conversational / polite classroom / textbook openers
    if use_v2:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN02_THUA_THAY_OPENER",
            pattern=re.compile(
                r"^\s*(?:(?:Dạ|Em\s+chào|Chào)\s+)?Thưa\s+(?:thầy|cô)(?:\s+(?:ạ|ơi))?\s*[,:]\s*(?:(?:bài\s+(?:toán\s+)?|đề\s+)?(?:cho|hỏi)\s+)?",
                re.IGNORECASE | re.UNICODE,
            ),
            repl="Cho ",
            steps=steps,
            count=1,
            scope="CONVERSATIONAL_OPENER",
            evidence="strip_non_mathematical_vocative_opener",
        )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_CONV_PREFIX",
        pattern=re.compile(
            r"^\s*(?:(?:Em\s+đang|Mình\s+đang|Nhờ|Chào|Xin\s+hỏi|Thưa\s+thầy|Thưa\s+cô|Cho\s+(?:em|mình)\s+hỏi|Bài\s+tập(?:\s+hình)?(?:\s+\d+)?|Câu\s+\d+|Ví\s+dụ(?:\s+\d+)?)[^:.!?]{0,100}[:])\s*(?:bài\s+cho\s+|đề\s+cho\s+)?",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="Cho ",
        steps=steps,
        count=1,
        scope="CONVERSATIONAL_OPENER",
        evidence="strip_non_mathematical_prefix_before_colon",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_DEDUP_OPENER",
        pattern=re.compile(r"^\s*Cho\s+(?:cho|xét|bài\s+cho)\s+", re.IGNORECASE | re.UNICODE),
        repl="Cho ",
        steps=steps,
        count=1,
        scope="CONVERSATIONAL_OPENER",
        evidence="deduplicate_problem_opener",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN02_CASE_OPENER",
        pattern=re.compile(r"^\s*Cho\s+(Hình|Khối|Lăng|Tứ)\s+", re.UNICODE),
        repl=lambda m: f"Cho {m.group(1).lower()} ",
        steps=steps,
        count=1,
        scope="CONVERSATIONAL_OPENER",
        evidence="normalize_noun_case_after_opener",
    )

    # VN03: Solid openers
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN03_TRONG_XET",
        pattern=re.compile(r"^\s*(?:Trong|Xét)\s+(hình|khối|lăng)\s+", re.IGNORECASE | re.UNICODE),
        repl=lambda m: f"Cho {m.group(1).lower()} ",
        steps=steps,
        count=1,
        scope="SOLID_DECLARATION",
        evidence="canonical_solid_declaration_opener",
    )
    if use_v2:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN03_CHO_TRUOC_OPENER",
            pattern=re.compile(
                r"^\s*(?:Cho\s+trước|Xét\s+bài\s+toán\s+cho|Bài\s+toán\s+cho)\s+(hình|khối|lăng|tứ\s+diện)\s+",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f"Cho {m.group(1).lower()} ",
            steps=steps,
            count=1,
            scope="SOLID_DECLARATION",
            evidence="canonical_solid_declaration_opener",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN03_XET_TU_DIEN",
            pattern=re.compile(r"^\s*(?:Trong|Xét)\s+(tứ\s+diện(?:\s+đều)?)\s+", re.IGNORECASE | re.UNICODE),
            repl=lambda m: f"Cho {m.group(1).lower()} ",
            steps=steps,
            count=1,
            scope="SOLID_DECLARATION",
            evidence="canonical_tetrahedron_declaration_opener",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN03_TU_DIEN_POST_DEU",
            pattern=re.compile(
                r"\b((?:(?:hình|khối)\s+)?tứ\s+diện)\s+([A-Z][0-9]*'?(?:\.(?:[A-Z][0-9]*'?){3}|(?:[A-Z][0-9]*'?){3}))\s+đều(?!\s*(?:bằng|là|thuộc|nằm|vuông\s+góc|song\s+song|cắt|đi\s+qua|=))\b",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f"{m.group(1)} đều {m.group(2)}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="SOLID_DECLARATION",
            evidence="canonical_regular_tetrahedron_modifier_order",
        )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN03_BARE_CHOP",
        pattern=re.compile(r"^Cho\s+chóp\s+", re.IGNORECASE | re.UNICODE),
        repl="Cho hình chóp ",
        steps=steps,
        count=1,
        scope="SOLID_DECLARATION",
        evidence="insert_implicit_hinh_noun_before_chop",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN03_BARE_PRISM",
        pattern=re.compile(r"^(?:Cho\s+)?(lăng\s+trụ\s+(?:đứng|đều)\b)", re.IGNORECASE | re.UNICODE),
        repl=lambda m: f"Cho hình {m.group(1).lower()}",
        steps=steps,
        count=1,
        scope="SOLID_DECLARATION",
        evidence="insert_implicit_hinh_noun_before_lang_tru",
    )
    if use_v2:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN03_SOLID_COMMA_DAY",
            pattern=re.compile(
                r"(hình\s+(?:chóp|lăng\s+trụ(?:\s+đứng|\s+đều)?)\s+(?:[A-Z][0-9]*'*)+\.(?:[A-Z][0-9]*'*)+)\s*,\s*(?=(?:mặt\s+)?đáy\b)",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"\1 có ",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="BASE_POLYGON",
            evidence="canonical_solid_to_base_connector",
        )

    # VN04: Inverted / elliptical base assignments
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_NHAN_SHAPE_POLY_DAY",
        pattern=re.compile(
            rf"nhận\s+(hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|tam\s+giác\s+(?:đều|vuông(?:\s+cân)?(?:\s+tại\s+[A-Z0-9']+)?))\s+([A-Z0-9']+)\s+(?:có\s+)?(?:(?:độ\s+dài\s+)?cạnh\s+(?:bằng\s+)?({_QTY_CHAR})\s+)?làm\s+(?:mặt\s+)?đáy",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"có đáy {m.group(2)} là {m.group(1)}" + (f" cạnh {m.group(3)}" if m.group(3) else ""),
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BASE_POLYGON",
        evidence="nhan_shape_poly_lam_day_equivalence",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_NHAN_POLY_SHAPE",
        pattern=re.compile(
            rf"nhận\s+([A-Z0-9']+)\s+làm\s+(?:đáy\s+là\s+)?(hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|tam\s+giác\s+(?:đều|vuông(?:\s+cân)?(?:\s+tại\s+[A-Z0-9']+)?))(?:\s+(?:có\s+)?cạnh\s*(?:bằng\s+)?({_QTY_CHAR}))?",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=lambda m: f"có đáy {m.group(1)} là {m.group(2)}" + (f" cạnh {m.group(3)}" if m.group(3) else ""),
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BASE_POLYGON",
        evidence="nhan_poly_lam_shape_equivalence",
    )

    def _repl_implicit_base(m: re.Match[str]) -> str:
        prefix = m.group(1)
        shape = m.group(2)
        side = m.group(3)
        explicit_poly = m.group(4)
        base_poly = explicit_poly or _implicit_solid_base_in_sentence(prefix, use_v2=use_v2)
        if not base_poly:
            return m.group(0)
        return f"{prefix} có đáy {base_poly} là {shape}" + (f" cạnh {side}" if side else "")

    impl_base_rx = (
        rf"((?:(?:hình|khối)\s+)?(?:chóp|lăng\s+trụ(?:\s+đứng|\s+đều)?)\s+(?:[A-Z][0-9]*'*)+\.(?:[A-Z][0-9]*'*)+),?\s+nhận\s+(hình\s+vuông|tam\s+giác\s+(?:đều|vuông(?:\s+cân)?(?:\s+tại\s+[A-Z0-9']+)?)|hình\s+chữ\s+nhật|hình\s+thoi)(?:\s+(?:có\s+)?cạnh\s*(?:bằng\s+)?({_QTY_CHAR}))?\s+làm\s+(?:mặt\s+)?đáy(?:\s+([A-Z0-9']+))?"
        if use_v2
        else rf"((?:chóp|lăng\s+trụ\s+đứng)\s+[A-Z0-9']+\.[A-Z0-9']+),?\s+nhận\s+(hình\s+vuông|tam\s+giác\s+đều|hình\s+chữ\s+nhật|hình\s+thoi)(?:\s+(?:có\s+)?cạnh\s*(?:bằng\s+)?({_QTY_CHAR}))?\s+làm\s+(?:mặt\s+)?đáy(?:\s+([A-Z0-9']+))?"
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_NHAN_IMPLICIT_BASE",
        pattern=re.compile(impl_base_rx, re.IGNORECASE | re.UNICODE),
        repl=_repl_implicit_base,
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BASE_POLYGON",
        evidence="bind_base_vertices_from_same_clause_solid_notation",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_SOLID_BASE_MISSING_DAY_WORD",
        pattern=re.compile(
            r"((?:chóp|lăng\s+trụ(?:\s+đứng)?)\s+[A-Z0-9']+\.([A-Z0-9']+))\s+có\s+\2\s+là\s+(hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|tam\s+giác)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 có đáy \2 là \3",
        steps=steps,
        scope="BASE_POLYGON",
        evidence="insert_missing_day_role_noun_for_explicit_base",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_MAT_DAY_DO_DAI",
        pattern=re.compile(
            rf"(?:mặt\s+)?đáy\s+([A-Z0-9']+)\s+là\s+(tam\s+giác\s+đều|hình\s+vuông)\s+độ\s+dài\s+cạnh\s+(?:bằng\s+)?({_QTY_CHAR})",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"đáy \1 là \2 cạnh \3",
        steps=steps,
        scope="BASE_EDGES",
        evidence="compact_side_length_descriptor",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_DAY_DEU_CANH",
        pattern=re.compile(rf"\b(đ|Đ)áy\s+([A-Z0-9']+)\s+đều\s+cạnh\s+({_QTY_CHAR})", re.UNICODE),
        repl=lambda m: f"{m.group(1)}áy {m.group(2)} là tam giác đều cạnh {m.group(3)}",
        steps=steps,
        scope="BASE_POLYGON",
        evidence="expand_elliptical_triangular_base_noun",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN04_REG_PYR_BASE",
        pattern=re.compile(
            rf"(chóp\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều\s+[A-Z0-9']+\.[A-Z0-9']+),?\s*(?:(?:có|với)\s+)?(?:mặt\s+)?đáy(?:\s+[A-Z0-9']+)?\s+(?:có\s+)?cạnh\s*(?:bằng\s+|=|là\s+)?(?!bên\b)({_QTY_CHAR})",
            re.IGNORECASE | re.UNICODE,
        ) if use_v2 else re.compile(
            rf"(chóp\s+(?:tam\s+giác\s+|tứ\s+giác\s+)?đều\s+[A-Z0-9']+\.[A-Z0-9']+),?\s*(?:có\s+)?đáy\s+[A-Z0-9']+\s+(?:có\s+)?cạnh\s*(?:bằng\s+|=|là\s+)?({_QTY_CHAR})",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1 có cạnh đáy bằng \2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="BASE_EDGES",
        evidence="canonical_regular_pyramid_base_edge",
    )

    # VN05 Group A: Universal Quantifiers (NEVER match singular "cạnh bên" or partial quantifiers)
    if use_v2:
        all_lat_rx = re.compile(
            rf"(?<![\w])(?:tất\s+cả\s+(?:các\s+)?|mọi\s+|mỗi\s+|các\s+)cạnh\s+bên(?:\s+đều)?\s+(?:có\s+độ\s+dài\s+)?(?:=|bằng|dài)\s*({_QTY_CHAR})"
            rf"|(?<![\w])cạnh\s+bên\s+đều\s+(?:có\s+độ\s+dài\s+)?(?:=|bằng|dài)\s*({_QTY_CHAR})",
            re.IGNORECASE | re.UNICODE,
        )

        def _repl_all_lat(m: re.Match[str]) -> str:
            pre = cur[: m.start()].lower()
            if re.search(r"(?:một\s+số|vài|một\s+vài|trong|hai|ba|bốn)\s+$", pre):
                return m.group(0)
            return f"các cạnh bên bằng {m.group(1) or m.group(2)}"

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_ALL_LATERAL",
            pattern=all_lat_rx,
            repl=_repl_all_lat,
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="LATERAL_EDGES",
            evidence="universal_lateral_edge_quantifier_to_canonical_plural",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_TETRA_ALL_EDGES",
            pattern=re.compile(
                rf"(tứ\s+diện\s+đều\s+(?:[A-Z][0-9]*'*){{4}})\s+(?:có|với)\s+(?:tất\s+cả\s+(?:các\s+)?|các\s+|mọi\s+|mỗi\s+)cạnh(?:\s+đều)?\s+(?:có\s+độ\s+dài\s+)?(?:=|bằng|dài)\s*({_QTY_CHAR})",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"\1 có cạnh bằng \2",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="ALL_SOLID_EDGES",
            evidence="regular_tetrahedron_universal_edge_quantifier",
        )
    else:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_ALL_LATERAL",
            pattern=re.compile(
                rf"(?:tất\s+cả\s+)?(?:các\s+|mọi\s+)?cạnh\s+bên\s+đều\s+(?:có\s+độ\s+dài\s+)?(?:bằng|dài)\s+({_QTY_CHAR})",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"các cạnh bên bằng \1",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="LATERAL_EDGES",
        )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_LAT_EDGE_DO_DAI",
        pattern=re.compile(
            rf"cạnh\s+bên\s+([A-Z0-9']+)\s+có\s+độ\s+dài\s+bằng\s+({_QTY_CHAR})",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1=\2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="canonical_named_segment_length_assignment",
    )

    # VN05 Group C: Contrastive non-conditional "còn <SEG> thì ..."
    if use_v2:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_CON_THI",
            pattern=re.compile(
                r",\s*còn\s+(?:(?:cạnh(?:\s+bên)?|đoạn(?:\s+thẳng)?)\s+)?([A-Z][0-9]*'*[A-Z][0-9]*'*)\s+thì\s+(?:(vuông\s+góc\s+(?:với\s+)?)|(?:có\s+độ\s+dài\s+)?(?:=|bằng|dài)\s*(?=[a-zA-Z0-9√]))",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f", {m.group(1)} {m.group(2)}" if m.group(2) else f", {m.group(1)}=",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="CONTRASTIVE_FACT",
            evidence="non_conditional_contrastive_conjunction_con_thi",
        )
    else:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_CON_THI",
            pattern=re.compile(
                r",\s*còn\s+([A-Z0-9']+)\s+thì\s+(vuông\s+góc\s+(?:với\s+)?|=)",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f", {m.group(1)} {m.group(2)}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="CONTRASTIVE_FACT",
        )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_DONG_THOI",
        pattern=re.compile(r",?\s*đồng\s+thời\s+(?:cạnh\s+bên\s+|độ\s+dài\s+đoạn\s+)?", re.IGNORECASE | re.UNICODE),
        repl=", ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="CLAUSE_CONNECTOR",
        evidence="canonical_additive_clause_connector",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_THANG_DUNG",
        pattern=re.compile(r"thẳng\s+đứng\s+vuông\s+góc", re.IGNORECASE | re.UNICODE),
        repl="vuông góc",
        steps=steps,
        scope="LOCAL_ENTITY",
        evidence="remove_pleonastic_vertical_modifier",
    )

    # VN05 Group B: Face-plane & base-plane perpendicularity (ONLY 3+ vertex face/triangle, NEVER 2-vertex line)
    if use_v2:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_SPLIT_MAT_BEN_CLAUSE",
            pattern=re.compile(
                r"(đáy\s+[A-Z0-9']{3,}\s+là\s+(?:hình\s+vuông|hình\s+chữ\s+nhật|hình\s+thoi|tam\s+giác(?:\s+đều|\s+vuông(?:\s+cân)?)?)(?:\s+cạnh\s+" + _QTY_CHAR + r")?)\s*,\s*(mặt\s+bên\s+(?:[A-Z][0-9]*'*){3,}\b)",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=lambda m: f"{m.group(1)}. {m.group(2)[0].upper()}{m.group(2)[1:]}",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="FACE_PLANE",
            evidence="split_comma_joined_lateral_face_clause_to_sentence",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_NAM_VUONG_GOC_FACE",
            pattern=re.compile(
                r"((?:[Mm]ặt\s+bên|[Tt]am\s+giác)\s+(?:[A-Z][0-9]*'*){3,}[^.;!?]*?)\s+nằm\s+vuông\s+góc\s+với\s+((?:mặt\s+phẳng\s+|mặt\s+)?đáy(?:\s*\(?(?:[A-Z][0-9]*'*){3,}\)?)?)",
                re.UNICODE,
            ),
            repl=r"\1 và nằm trong mặt phẳng vuông góc với \2",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="FACE_PLANE",
            evidence="face_nam_vuong_goc_to_nam_trong_mat_phang_vuong_goc",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_NAM_TRONG_FACE_PERP",
            pattern=re.compile(
                r"([Mm]ặt\s+bên\s+[A-Z0-9']+)\s+(?:là\s+tam\s+giác\s+)?đều\s+và\s+nằm\s+trong\s+mặt\s+phẳng\s+vuông\s+góc\s+với\s+(?:mặt(?:\s+phẳng)?\s+)?đáy\s+\(?([A-Z0-9']{3,})\)?",
                re.UNICODE,
            ),
            # v4 (run production-runtime-default-cutover): the v2/v3 target "… và vuông góc với đáy X" is a form the
            # deterministic parser cannot read; v4 keeps the parser-readable "nằm trong mặt phẳng vuông góc với (X)".
            repl=(r"\1 là tam giác đều và nằm trong mặt phẳng vuông góc với (\2)" if use_v4
                  else r"\1 là tam giác đều và vuông góc với đáy \2"),
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="FACE_PLANE",
            evidence="canonical_equilateral_face_perpendicular_base",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_VUONG_GOC_MAT_DAY_PAREN",
            pattern=re.compile(
                r"vuông\s+góc(?:\s+với)?\s+mặt(?:\s+phẳng)?\s+đáy\s+(\([A-Z0-9']{3,}\))",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"vuông góc với \1",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="LOCAL_CLAUSE",
            evidence="canonical_perpendicular_base_parenthesized_plane",
        )
    else:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_NAM_TRONG_FACE_PERP",
            pattern=re.compile(
                r"([Mm]ặt\s+bên\s+[A-Z0-9']+)\s+(?:là\s+tam\s+giác\s+)?đều\s+và\s+nằm\s+trong\s+mặt\s+phẳng\s+vuông\s+góc\s+với\s+(?:mặt\s+)?đáy\s+([A-Z0-9']+)",
                re.UNICODE,
            ),
            repl=r"\1 là tam giác đều và vuông góc với đáy \2",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="FACE_PLANE",
            evidence="canonical_equilateral_face_perpendicular_base",
        )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_GOC_TAO_BOI",
        pattern=re.compile(r"góc\s+tạo\s+bởi\s+", re.IGNORECASE | re.UNICODE),
        repl="góc giữa ",
        steps=steps,
        scope="LOCAL_CLAUSE",
        evidence="synonym_angle_between_planes_or_lines",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_DO_DUOC",
        pattern=re.compile(r"đo\s+được\s+(?=\d)", re.IGNORECASE | re.UNICODE),
        repl="bằng ",
        steps=steps,
        scope="LOCAL_CLAUSE",
        evidence="synonym_angle_value_assignment",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_BIET_CENTROID",
        pattern=re.compile(
            r"\bBiết\s+([A-Z][0-9']*)\s+là\s+trọng\s+tâm\s+tam\s+giác\s+([A-Z0-9']+)\s+và\s+",
            re.UNICODE,
        ),
        repl=r"Gọi \1 là trọng tâm tam giác \2, ",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="canonical_centroid_clause_opener",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_DAT_MID",
        pattern=re.compile(
            r"Đặt\s+([A-Z][0-9']*)\s+là\s+điểm\s+chính\s+giữa\s+(?:cạnh\s+)?([A-Z0-9']+)\s+trong\s+(hình\s+chóp\s+[A-Z0-9']+\.[A-Z0-9']+)\.",
            re.UNICODE,
        ),
        repl=r"Cho \3, gọi \1 là trung điểm \2.",
        steps=steps,
        scope="LOCAL_ENTITY",
        evidence="reorder_declared_solid_before_midpoint",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_DUONG_CAO_VDI",
        pattern=re.compile(
            r"Đường\s+cao\s+([A-Z0-9']+)\s+vuông\s+góc\s+với\s+(\([A-Z0-9']+\))\s+với\s+độ\s+dài\s+([A-Z0-9']+=[^\s,.;]+)",
            re.UNICODE,
        ),
        repl=r"\1 vuông góc với \2, \3",
        steps=steps,
        scope="LOCAL_ENTITY",
        evidence="split_altitude_relation_and_length",
    )

    # VN05 Group E: Compound orthogonal projection onto midpoint ("Hình chiếu ... lên đáy (KLM) là trung điểm I của KL")
    if use_v2:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_PROJ_MIDPOINT",
            pattern=re.compile(
                r"[Hh]ình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+([A-Z][0-9]*'*)\s+(?:lên|trên)\s+(?:(?:mặt\s+phẳng|mặt)\s+đáy|mặt\s+phẳng|đáy)\s*\(([A-Z0-9']{3,})\)\s+(?:là|trùng\s+với)\s+trung\s+điểm\s+([A-Z][0-9]*'*)\s+của\s+(?:cạnh\s+|đoạn(?:\s+thẳng)?\s+)?([A-Z0-9']{2,})",
                re.UNICODE,
            ),
            repl=r"Gọi \3 là trung điểm của \4. Hình chiếu vuông góc của \1 lên mặt phẳng (\2) là \3",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="PROJECTION_COMPOUND",
            evidence="decompose_projection_onto_midpoint_into_atomic_clauses",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_PROJ_INTERSECTION",
            pattern=re.compile(
                r"[Hh]ình\s+chiếu(?:\s+vuông\s+góc)?\s+của\s+(?:điểm\s+)?([A-Z][0-9]*'*)\s+(?:lên|trên|xuống)\s+"
                r"(?:(?:mặt\s+phẳng|mp|mặt)\s+đáy|mặt\s+phẳng|mp|đáy)?\s*\(([A-Z0-9']{3,})\)\s+"
                r"(?:là|trùng\s+với)\s+(?:điểm\s+)?giao\s+điểm\s+([A-Z][0-9]*'*)\s+của\s+"
                r"(?:hai\s+)?(?:đường\s+chéo\s+|đường\s+thẳng\s+|cạnh\s+|đoạn(?:\s+thẳng)?\s+)?"
                r"([A-Z][0-9]*'?[A-Z][0-9]*'?)\s*(?:,|và)\s*([A-Z][0-9]*'?[A-Z][0-9]*'?)",
                re.UNICODE,
            ),
            repl=r"Gọi \3 là giao điểm của \4 và \5. Hình chiếu vuông góc của \1 lên mặt phẳng (\2) là \3",
            steps=steps,
            skip_if_cond_or_neg=True,
            skip_if_sentence_neg=True,
            scope="PROJECTION_COMPOUND",
            evidence="decompose_projection_onto_intersection_into_atomic_clauses",
        )

    use_p2_vn05 = _p2_closure_enabled() if use_v4 else False
    _vn05_qguard = r"(?!(?:[Bb]ao|[Mm]ấy|[Gg]ì|[Nn]hiêu)\b)" if use_p2_vn05 else ""
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_DO_DAI_SEG_BANG",
        pattern=re.compile(
            rf"(?:độ\s+dài\s+(?:đoạn\s+(?:thẳng\s+)?)?|cạnh\s+)([A-Z0-9']{{2,4}})\s+(?:có\s+độ\s+dài\s+)?bằng\s+{_vn05_qguard}({_QTY_CHAR})",
            re.IGNORECASE | re.UNICODE,
        ),
        repl=r"\1=\2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="compact_named_segment_equality",
    )

    if use_v2:
        def _repl_prism_height(m: re.Match[str]) -> str:
            seg = m.group(2)
            qty = m.group(3)
            s_a, s_b = _sentence_bounds(cur, m.start(), m.end())
            sent = cur[s_a:s_b]
            if re.search(r"lăng\s+trụ\s+(?:đứng|đều)", sent, re.IGNORECASE) and _is_matching_prism_lateral_edge(seg, sent):
                return f", {seg}={qty}"
            return m.group(0)

        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_CHIEU_CAO_PRISM",
            pattern=re.compile(
                rf"(\s*,\s*|\s+và\s+|\s+với\s+)chiều\s+cao\s+([A-Z][0-9]*'*[A-Z][0-9]*'*)\s*(?:=|(?:có\s+độ\s+dài\s+)?bằng|là)\s*({_QTY_CHAR})",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=_repl_prism_height,
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="PRISM_HEIGHT",
            evidence="right_prism_lateral_height_edge_equivalence",
        )
    else:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_CHIEU_CAO_PRISM",
            pattern=re.compile(r",\s*chiều\s+cao\s+([A-Z0-9']+=[^\s,.;]+)", re.IGNORECASE | re.UNICODE),
            repl=r", \1",
            steps=steps,
            scope="PRISM_HEIGHT",
        )

    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_SEG_BANG",
        pattern=re.compile(
            rf"(?<![A-Za-zÀ-Ỹà-ỹ0-9'/])([A-Z][0-9']*'?[A-Z][0-9']*'?)(?!/)\s+(?:có\s+độ\s+dài\s+)?bằng\s+(?!\d+\s*°){_vn05_qguard}({_QTY_CHAR})",
            re.UNICODE,
        ),
        repl=r"\1=\2",
        steps=steps,
        skip_if_cond_or_neg=True,
        scope="LOCAL_ENTITY",
        evidence="compact_segment_bang_to_equals",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_YEU_CAU_GOAL",
        pattern=re.compile(r"Yêu\s+cầu\s+(?:xác\s+định|tính)\b", re.IGNORECASE | re.UNICODE),
        repl="Tính",
        steps=steps,
        scope="GOAL_MARKER",
        evidence="canonical_goal_verb",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_HAY_TIM_GOAL",
        pattern=re.compile(
            r"\b(?:(?:Các\s+em|Em|Bạn)\s+hãy\s+(?:xác\s+định|tìm|tính|cho\s+biết)|Hãy\s+(?:xác\s+định|tìm|tính|cho\s+biết)|Tìm)\s+(?=thể\s+tích|khoảng\s+cách|góc|diện\s+tích|độ\s+dài|tỉ\s+số|bán\s+kính)",
            re.IGNORECASE | re.UNICODE,
        ),
        repl="Tính ",
        steps=steps,
        scope="GOAL_MARKER",
        evidence="canonical_goal_verb",
    )
    cur, pos_map = _apply_safe_sub(
        cur, norm0=norm0, pos_map=pos_map,
        rule_id="VN05_GOAL_DA_CHO",
        pattern=re.compile(r"thể\s+tích\s+của\s+khối\s+(chóp|lăng\s+trụ|hộp|tứ\s+diện)\s+đã\s+cho", re.IGNORECASE | re.UNICODE),
        repl=r"thể tích khối \1",
        steps=steps,
        scope="GOAL_MARKER",
        evidence="compact_goal_noun_phrase",
    )
    if use_v4:
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_GOAL_CUA_KHOI",
            pattern=re.compile(
                r"\bthể\s+tích\s+của\s+(?:khối|hình)\s+"
                r"(chóp(?:\s+(?:đều|tam\s+giác\s+đều|tứ\s+giác\s+đều|lục\s+giác\s+đều))?|"
                r"lăng\s+trụ(?:\s+(?:đứng|đều))?|"
                r"hộp(?:\s+chữ\s+nhật)?|"
                r"tứ\s+diện(?:\s+đều)?|"
                r"lập\s+phương)"
                r"(?:\s+(?:tam\s+giác|tứ\s+giác|lục\s+giác))*"
                r"\s+(?=[A-Z][A-Za-z0-9']*\.?[A-Z0-9']+)",
                re.IGNORECASE | re.UNICODE,
            ),
            repl=r"thể tích khối \1 ",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="GOAL_MARKER",
            evidence="compact_goal_cua_solid_phrase",
        )
        cur, pos_map = _apply_safe_sub(
            cur, norm0=norm0, pos_map=pos_map,
            rule_id="VN05_RATIO_QUOTIENT_TO_PRODUCT",
            pattern=re.compile(
                r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'/])([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*/\s*([A-Z][0-9']*'?[A-Z][0-9']*'?)\s*(?:=|bằng)\s*(\d+\s*/\s*\d+)(?![A-Za-z0-9'])",
                re.UNICODE,
            ),
            repl=lambda m: f"{m.group(1)} = {''.join(m.group(3).split())} {m.group(2)}",
            steps=steps,
            skip_if_cond_or_neg=True,
            scope="LOCAL_ENTITY",
            evidence="segment_quotient_ratio_to_scalar_multiple",
        )

    if use_v3:
        cur, pos_map = _apply_v3_short_forms(cur, norm0=norm0, pos_map=pos_map, steps=steps)
        cur, pos_map = _apply_v3_post_closure(cur, norm0=norm0, pos_map=pos_map, steps=steps)
        if use_v4:
            cur, pos_map = _apply_v4_p13_surface_closure(cur, norm0=norm0, pos_map=pos_map, steps=steps)
            if str(os.getenv("LOCAL_SLM_B1_CLOSURE", "1")).strip().lower() not in ("0", "false", "no", "off"):
                cur, pos_map = _apply_phase1_b1_surface_closure(cur, norm0=norm0, pos_map=pos_map, steps=steps)
            if _p2_closure_enabled():
                cur, pos_map = _apply_phase2_p2_surface_closure(cur, norm0=norm0, pos_map=pos_map, steps=steps)
            if _p3_expansion_enabled():
                cur, pos_map = _apply_phase3_p3_surface_closure(cur, norm0=norm0, pos_map=pos_map, steps=steps)
            desc_v4 = _unique_solid_descriptor(cur)
            if desc_v4 is not None:
                sk_v4, sn_v4 = desc_v4
                cur, pos_map = _apply_safe_sub(
                    cur, norm0=norm0, pos_map=pos_map,
                    rule_id="VN10_COLLOQUIAL_BARE_VOL_GOAL",
                    pattern=re.compile(
                        r"(?:(?<=^)|(?<=[.!?]\s))(?:(?i:tính|tìm|xác\s+định|hỏi)\s+)?[Tt]hể\s+tích(?:\s+(?:bằng|là)\s+(?:mấy|bao\s+nhiêu))?\s*[.?]?\s*$",
                        re.UNICODE,
                    ),
                    repl=f"Tính thể tích khối {sk_v4} {sn_v4}.",
                    steps=steps,
                    skip_if_cond_or_neg=True,
                    scope="GOAL_MARKER",
                    evidence="bind_unique_solid_to_bare_or_colloquial_volume_question",
                )

    return VerifiedNormalizationResult(
        normalizer_version=out_ver,
        original_text=raw_text or "",
        canonical_text=cur,
        changed=(cur != norm0),
        typo_detected=False,
        ambiguity_flags=(),
        steps=tuple(steps),
        char_orig_map=tuple(norm0_to_raw[min(max(0, p), len(norm0))] for p in pos_map),
    )


__all__ = [
    "REWRITE_RULE_CATALOG",
    "SLM_VERIFIED_NORMALIZER_V1_VERSION",
    "SLM_VERIFIED_NORMALIZER_V3_VERSION",
    "SLM_VERIFIED_NORMALIZER_V4_VERSION",
    "SLM_VERIFIED_NORMALIZER_VERSION",
    "VerifiedNormalizationResult",
    "VerifiedNormalizationStep",
    "detect_ambiguous_typos",
    "normalize_for_slm_grounding",
    "sentence_has_unsafe_polarity_or_role",
    "verify_rewrite_step_safety",
]
