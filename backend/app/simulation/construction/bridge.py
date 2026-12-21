# -*- coding: utf-8 -*-
"""Source-Gate-enforcing bridge from `typed-facts/2` or `TypedFactNext /2` -> `(InitialGeometryFrame, GoalSpec...)`."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Any
import unicodedata

from app.simulation.geometry import curved as CV
from app.simulation.geometry_functions import engine, planner, registry
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

from . import VERIFIED_INPUT_BRIDGE_VERSION
from .operators import GoalSpec
from .state import (
    InitialGeometryFrame,
    PendingConstruction,
    build_initial_frame,
)



def _prov_sort_key(item: Any) -> Any:
    if isinstance(item, str):
        return (0, item)
    return (1, tuple(_prov_sort_key(x) for x in item))


_BRIDGE_BENIGN_TAIL_RE = re.compile(
    r"\b(?:không|chưa|đừng|chớ)\s+cần\s+(?:tính(?:\s+toán)?|tìm|giải|chứng\s+minh)\b",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_CONDITIONAL_RE = re.compile(
    r"\b(?:nếu|giả\s+sử|giả\s+thiết\s+rằng|giả\s+định|trong\s+trường\s+hợp|xét\s+trường\s+hợp|"
    r"với\s+điều\s+kiện|trừ\s+khi|hễ|thay\s+đổi|coi\s+như)\b"
    r"|\bkhi(?!\s+(?:đó|(?:bị\s+|đã\s+)?cắt|bỏ|loại\s+bỏ|lấy\s+đi|dựng|quay|chiếu))\b",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_NEGATED_RE = re.compile(
    r"\b(?:không|chẳng|chưa)\s+(?:hề\s+)?(?:(?:đôi\s+một|từng\s+đôi(?:\s+một)?|cùng|hoàn\s+toàn|hẳn|đều|nhất\s+thiết)\s+)*"
    r"(?:vuông\s+góc|⊥|vuông|cắt|song\s+song|∥|bằng|đều|cân|trùng|thuộc|nằm\s+trong|dài|là\b)"
    r"|\bkhông\s+đúng(?:\s+(?:là|rằng))?\b"
    r"|\bkhông\s+phải(?:\s+(?:là|rằng))?(?:\s+(?:cả|mọi|tất\s+cả))?\b"
    r"|\bsai\s+khi\s+(?:nói|cho)\s+rằng\b|\bvô\s+l[ií]\b|\blà\s+(?:điều\s+)?sai\b"
    r"|\b(?:chưa\s+chắc|đừng|chớ|không\s+bao\s+giờ|không\s+thể|không\s+còn|đâu\s+có)\b",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_YES_NO_RE = re.compile(
    r"(?:\bcó\s+phải\b|\bphải\s+chăng\b|\bliệu\b|\bkiểm\s+tra\s+xem\b|"
    r"\b(?:phải|hay|đúng)\s+không\s*(?:\?|$)|\bhay\s+chưa\s*(?:\?|$)|"
    r"\bcó\b[^.!?;]{1,100}\b(?:không|chưa)\s*(?:\?|$))",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_PROOF_RE = re.compile(
    r"(?:^\s*(?:(?:câu|bài)\s+\d+\s*[:.)]\s*|[a-d][.)]\s*)?cm\s*:\s*\S)|"
    r"\b(?:chứng\s+minh(?:\s+rằng)?|chứng\s+tỏ(?:\s+rằng)?|cmr|c\s*/\s*m(?:\s+rằng)?|chỉ\s+ra(?:\s+rằng)?|"
    r"giải\s+thích|kiểm\s+chứng|vì\s+sao|tại\s+sao)\b",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_MIXEDCASE_WORD_RE = re.compile(r"\b[A-ZÀ-Ỹ][a-zà-ỹ]+\b", re.UNICODE)
_BRIDGE_GEOM_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9'])(?:[A-Z][0-9]*'*(?:\.[A-Z0-9']+|[A-Z0-9']*))(?![A-Za-z0-9'])")
_BRIDGE_ATOM_RE = re.compile(r"[A-Z][0-9]*'*")
_BRIDGE_QTY_RE = re.compile(
    r"(?<![A-Za-zÀ-Ỹà-ỹ0-9_])(?:\d+(?:[.,/]\d+)?(?:\s*(?:cm|dm|mm|m|a[²³]?|°))?(?:\s*√\s*\d+)?|[a-z]?√\s*\d+)(?![A-Za-zÀ-Ỹà-ỹ0-9_])",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_BINDING_RE = re.compile(
    r"(?<![A-Za-z0-9'])((?:[A-Z][0-9]*'*){1,4})\s*=\s*([^\s,.;:!?]+)"
)
_BRIDGE_GOAL_CLAUSE_RE = re.compile(r"\b(?:tính|hãy\s+tính|tìm|hãy\s+tìm|xác\s+định|chứng\s+minh|cmr)\b", re.IGNORECASE | re.UNICODE)
_BRIDGE_DIHEDRAL_BRACKET_RE = re.compile(
    r"nhị\s+diện\s+\[\s*(?P<pa>[A-Z][0-9]*'*)\s*,\s*(?P<edge>[A-Z][0-9]*'*\s*[A-Z][0-9]*'*)\s*,\s*(?P<pb>[A-Z][0-9]*'*)\s*\]",
    re.IGNORECASE | re.UNICODE,
)
_BRIDGE_GOAL_FAMILIES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("insphere", re.compile(r"\b(?:mặt\s+cầu\s+nội\s+tiếp|hình\s+cầu\s+nội\s+tiếp)\b", re.IGNORECASE | re.UNICODE)),
    ("circum_sph", re.compile(r"\b(?:mặt\s+cầu\s+ngoại\s+tiếp|hình\s+cầu\s+ngoại\s+tiếp)\b", re.IGNORECASE | re.UNICODE)),
    ("sphere_plane_section", re.compile(r"\b(?:thiết\s+diện|cắt\s+mặt\s+cầu|cắt\s+hình\s+(?:nón|trụ)|mặt\s+phẳng\s+cắt)\b", re.IGNORECASE | re.UNICODE)),
    ("volume", re.compile(r"\bthể\s+tích\b", re.IGNORECASE | re.UNICODE)),
    ("surface_area", re.compile(r"\b(?:diện\s+tích\s+(?:xung\s+quanh|toàn\s+phần)|diện\s+tích)\b", re.IGNORECASE | re.UNICODE)),
    ("distance", re.compile(r"\bkhoảng\s+cách\b", re.IGNORECASE | re.UNICODE)),
    ("angle", re.compile(r"\bgóc\b", re.IGNORECASE | re.UNICODE)),
    ("length", re.compile(r"\b(?:độ\s+dài|bán\s+kính|đường\s+cao)\b", re.IGNORECASE | re.UNICODE)),
)


def _norm_canonical_surface(text: str) -> str:
    s = unicodedata.normalize("NFC", text or "")
    s = re.sub(r"(\d+)\s*độ\b", r"\1°", s, flags=re.IGNORECASE | re.UNICODE)
    s = re.sub(r"\bcăn\s+bậc\s+hai\s+(?:của\s+)?(\d+)", r"√\1", s, flags=re.IGNORECASE | re.UNICODE)
    s = re.sub(r"\bcăn\s*(\d+)", r"√\1", s, flags=re.IGNORECASE | re.UNICODE)
    s = s.replace("a^2", "a²").replace("a^3", "a³")
    s = re.sub(r"\s*=\s*", "=", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _polarity_flags(s: str) -> tuple[bool, bool, bool, bool]:
    cleaned = _BRIDGE_BENIGN_TAIL_RE.sub(" ", s or "")
    return (
        bool(_BRIDGE_CONDITIONAL_RE.search(cleaned)),
        bool(_BRIDGE_NEGATED_RE.search(cleaned)),
        bool(_BRIDGE_YES_NO_RE.search(cleaned)),
        bool(_BRIDGE_PROOF_RE.search(cleaned)),
    )


def _extract_qty_and_bindings(s: str) -> tuple[set[str], dict[str, set[str]]]:
    qtys = {re.sub(r"\s+", "", m.group(0)).lower().replace(",", ".") for m in _BRIDGE_QTY_RE.finditer(s)}
    binds: dict[str, set[str]] = {}
    for m in _BRIDGE_BINDING_RE.finditer(s):
        ent = m.group(1)
        val = re.sub(r"\s+", "", m.group(2)).lower().replace(",", ".").rstrip(".")
        atoms = _BRIDGE_ATOM_RE.findall(ent)
        key = "|".join(sorted(atoms)) if len(atoms) == 2 else ent
        binds.setdefault(key, set()).add(val)
    return qtys, binds


def _extract_geom_atoms_and_tokens(s: str) -> tuple[set[str], set[str]]:
    # Mask TitleCase prose words so only geometric point/solid identifiers remain.
    masked = _BRIDGE_MIXEDCASE_WORD_RE.sub(" ", s)
    tokens = set(_BRIDGE_GEOM_TOKEN_RE.findall(masked))
    atoms: set[str] = set()
    for tok in tokens:
        atoms.update(_BRIDGE_ATOM_RE.findall(tok))
    return atoms, tokens


def _goal_clause_tokens(s: str) -> set[str]:
    out: set[str] = set()
    for cl in re.split(r"[.!?;]+", s):
        if _BRIDGE_GOAL_CLAUSE_RE.search(cl):
            atoms, toks = _extract_geom_atoms_and_tokens(cl)
            out.update(atoms)
            for tok in toks:
                if len(tok) <= 6 and "." not in tok:
                    # Normalize 2-vertex segment order for equivalence (KF == FK), keep exact token too.
                    pa = _BRIDGE_ATOM_RE.findall(tok)
                    if len(pa) == 2:
                        out.add("SEG:" + "|".join(sorted(pa)))
    return out


def _goal_family_set(s: str) -> set[str]:
    fams: set[str] = set()
    for name, pat in _BRIDGE_GOAL_FAMILIES:
        if pat.search(s):
            fams.add(name)
    # Remove redundant sub-matches when specific sphere/section goal is present
    if "insphere" in fams or "circum_sph" in fams or "sphere_plane_section" in fams:
        fams.discard("length")
        fams.discard("volume")
        fams.discard("surface_area")
    return fams


def _verify_bridge_canonical_alignment(problem_text: str, canonical_text: str) -> tuple[bool, str | None]:
    """Verify purely from text provenance that canonicalization altered neither polarity, values, units, entities, nor goal semantics."""
    raw_norm = _norm_canonical_surface(problem_text)
    can_norm = _norm_canonical_surface(canonical_text)
    if not can_norm:
        return False, "EMPTY_CANONICAL_SOURCE"
    if raw_norm == can_norm:
        return True, None

    r_flags = _polarity_flags(raw_norm)
    c_flags = _polarity_flags(can_norm)
    if r_flags != c_flags or any(r_flags):
        return False, "POLARITY_OR_CONDITIONAL_DRIFT"

    r_qtys, r_binds = _extract_qty_and_bindings(raw_norm)
    c_qtys, c_binds = _extract_qty_and_bindings(can_norm)
    if r_qtys != c_qtys:
        return False, f"QUANTITY_OR_UNIT_DRIFT:{sorted(r_qtys)}!={sorted(c_qtys)}"
    for ent, r_vals in r_binds.items():
        if ent in c_binds and c_binds[ent] != r_vals:
            return False, f"ENTITY_BINDING_DRIFT:{ent}"

    r_atoms, _ = _extract_geom_atoms_and_tokens(raw_norm)
    c_atoms, _ = _extract_geom_atoms_and_tokens(can_norm)
    low_raw = raw_norm.lower()
    allowed_derived: set[str] = set()
    if "trọng tâm" in low_raw:
        allowed_derived.add("G")
    if any(k in low_raw for k in ("tâm", "giao điểm")):
        allowed_derived.add("O")
    if any(k in low_raw for k in ("trung điểm", "hình chiếu", "đường cao")):
        allowed_derived.update({"I", "H", "M"})
    extra_atoms = c_atoms - r_atoms - allowed_derived
    if extra_atoms:
        return False, f"ENTITY_ATOM_INTRODUCED:{sorted(extra_atoms)}"

    r_goal_toks = _goal_clause_tokens(raw_norm)
    c_goal_toks = _goal_clause_tokens(can_norm)
    missing_goal_toks = r_goal_toks - c_goal_toks
    if missing_goal_toks:
        return False, f"GOAL_ENTITY_DRIFT:{sorted(missing_goal_toks)}"

    r_gfam = _goal_family_set(raw_norm)
    c_gfam = _goal_family_set(can_norm)
    if r_gfam and c_gfam and r_gfam != c_gfam:
        return False, f"GOAL_SEMANTIC_DRIFT:{sorted(r_gfam)}!={sorted(c_gfam)}"

    return True, None


@dataclass(frozen=True)
class VerifiedBridgeOutcome:
    bridge_version: str
    accepted: bool
    source_gate_status: str  # VERIFIED | REFUSED
    source_gate_code: str | None
    source_gate_reason: str | None
    frame: InitialGeometryFrame | None
    goal_spec: GoalSpec | None
    goal_specs: tuple[GoalSpec, ...] = ()
    baseline_calls: tuple[dict[str, Any], ...] = ()
    provenance: dict[str, Any] | None = None


def _infer_source_length_unit(problem_text: str, facts: list[dict[str, Any]] | None = None) -> str:
    """Infer exact source length unit ('cm'/'dm'/'mm'/'m', 'a', or '1') from measured expressions without word collisions."""
    metric_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*(cm|dm|mm|m)(?![A-Za-zÀ-Ỹà-ỹ])")
    sym_a_num_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])\d+(?:[.,/]\d+)?\s*a(?![A-Za-zÀ-Ỹà-ỹ])")
    sym_a_rad_re = re.compile(r"(?<![A-Za-zÀ-Ỹà-ỹ])a\s*(?:√\s*\d+|căn\s*\d+|[²³])")
    sym_a_eq_re = re.compile(
        r"(?:=|bằng|cạnh|dài|bán\s+kính|chiều\s+cao|khoảng\s+cách)\s*a(?![A-Za-zÀ-Ỹà-ỹ])",
        re.IGNORECASE | re.UNICODE,
    )

    values: list[str] = []
    for f in facts or ():
        if not isinstance(f, dict):
            continue
        if f.get("kind") == "length" and f.get("value") is not None:
            values.append(str(f["value"]))
        cp = f.get("curved")
        if isinstance(cp, dict):
            for k in ("radius", "height", "distance"):
                if cp.get(k) is not None:
                    values.append(str(cp[k]))
    norm_pt = _norm_canonical_surface(problem_text or "")
    for txt in (*values, norm_pt):
        if not txt:
            continue
        mm = metric_re.search(txt)
        if mm:
            return mm.group(1)
    for txt in (*values, norm_pt):
        if not txt:
            continue
        if sym_a_num_re.search(txt) or sym_a_rad_re.search(txt) or sym_a_eq_re.search(txt):
            return "a"
        if txt in values and txt.strip() == "a":
            return "a"
    return "1"


def bridge_verified_facts_to_construction_input(
    *,
    case_id: str,
    problem_text: str,
    raw_facts_payload: Any,
    point_distance_semantics: bool = False,
    verified_canonical_source: str | None = None,
    provenance_meta: dict[str, Any] | None = None,
    allow_illustrative_construction: bool = False,
) -> VerifiedBridgeOutcome:
    """Translate verified `typed-facts/2` or `typed-fact-next/2` without bypassing `Source Gate`."""
    # `/api/analyze` hands the validated `TypedFactNextPayloadV2` MODEL (tests and the opt-in routes a dict); `bridge_v2`
    # takes either. Dumping the model is lossy (defaults added; it no longer round-trips through `bridge_v2`).
    if isinstance(raw_facts_payload, dict):
        schema = raw_facts_payload.get("schema") or raw_facts_payload.get("schema_version")
    else:
        schema = getattr(raw_facts_payload, "schema_version", None)
    try:
        if schema == "typed-fact-next/2":
            tf2 = bridge_v2(raw_facts_payload)
        else:
            tf2 = dict(raw_facts_payload)
    except Exception as exc:
        code = str(getattr(exc, "code", None) or "BRIDGE_VALIDATION_ERROR")
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", code, str(exc), None, None, ())

    facts = list(tf2.get("facts") or ())
    if schema == "typed-fact-next/2":
        raw_lu = (
            raw_facts_payload.get("length_unit")
            if isinstance(raw_facts_payload, dict)
            else getattr(raw_facts_payload, "length_unit", None)
        )
        eff_lu = _infer_source_length_unit(problem_text, facts) if raw_lu in (None, "") else str(raw_lu)
        frame_lu = goal_lu = eff_lu
    else:
        explicit_lu = raw_facts_payload.get("length_unit") if isinstance(raw_facts_payload, dict) else None
        if explicit_lu is not None:
            eff_lu = _infer_source_length_unit(problem_text, facts) if str(explicit_lu) == "" else str(explicit_lu)
            frame_lu = goal_lu = eff_lu
        else:
            eff_lu = _infer_source_length_unit(problem_text, facts)
            frame_lu = goal_lu = eff_lu

    has_can = isinstance(verified_canonical_source, str) and bool(verified_canonical_source.strip())
    if has_can:
        align_ok, align_reason = _verify_bridge_canonical_alignment(problem_text, verified_canonical_source or "")
        if not align_ok:
            return VerifiedBridgeOutcome(
                VERIFIED_INPUT_BRIDGE_VERSION,
                False,
                "REFUSED",
                "UNSAFE_CANONICAL_PROVENANCE",
                f"Canonical source rejected by bridge provenance alignment ({align_reason}).",
                None,
                None,
                (),
                provenance=provenance_meta,
            )
    prov_ok = bool(provenance_meta.get("safety_verified", True)) if isinstance(provenance_meta, dict) else True
    source_text = (
        verified_canonical_source
        if (has_can and prov_ok)
        else problem_text
    )

    try:
        kh = planner.lap_ke_hoach({"schema": "typed-facts/2", "facts": facts}, source_text)
    except Exception as exc:
        code = str(getattr(exc, "code", None) or "PLANNER_REFUSED")
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", code, str(exc), None, None, (), provenance=provenance_meta)

    # Strictly run Source Gate (`registry.kiem_nguon`) FIRST
    try:
        ke_hoach = registry.doc_ke_hoach({"calls": kh.calls})
        # Same output policy as the Hybrid route reads (e.g. "số đo góc" asks degrees), so both gate one question alike.
        out_pols = (tf2.get("bridge") or {}).get("output_policies") if isinstance(tf2, dict) else None
        registry.kiem_nguon(
            ke_hoach,
            source_text,
            auxiliary=tuple(kh.auxiliary),
            output_policies=out_pols,
        )
    except registry.TuChoi as exc:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", exc.code, exc.reason, None, None, (), tuple(kh.calls))
    except Exception as exc:
        code = str(getattr(exc, "code", None) or "SOURCE_GATE_ERROR")
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", code, str(exc), None, None, (), tuple(kh.calls))

    premise_solids = [
        f for f in facts
        if isinstance(f, dict)
        and f.get("kind") == "solid"
        and f.get("role", "premise") == "premise"
        and (not isinstance(f.get("curved_part"), dict) or f["curved_part"].get("role") != "derived")
    ]
    solid_fact = next(
        (
            f for f in premise_solids
            if f.get("solid_type") != "sphere"
            and not (isinstance(f.get("curved"), dict) and (f["curved"].get("circumscribes") or f["curved"].get("inscribed_in") or f["curved"].get("kind") == "sphere"))
        ),
        None,
    )
    if solid_fact is None:
        solid_fact = next(
            (
                f for f in premise_solids
                if not (isinstance(f.get("curved"), dict) and (f["curved"].get("circumscribes") or f["curved"].get("inscribed_in")))
            ),
            None,
        )
    if solid_fact is None:
        solid_fact = premise_solids[0] if premise_solids else None
    if solid_fact is None:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "UNSUPPORTED_GOAL", "No base solid premise.", None, None, (), tuple(kh.calls))
    has_circumscribed_sphere = any(
        isinstance(c, dict)
        and c.get("fn") == "curved_solid"
        and isinstance(c.get("args"), dict)
        and c["args"].get("circumscribes")
        for c in kh.calls
    )
    circum_sphere_solids: set[str] = {
        str(c["args"]["solid"])
        for c in kh.calls
        if isinstance(c, dict)
        and c.get("fn") == "curved_solid"
        and isinstance(c.get("args"), dict)
        and c["args"].get("circumscribes")
        and c["args"].get("solid")
    }
    circum_center_label = next(
        (
            str(c["args"]["center"])
            for c in kh.calls
            if isinstance(c, dict)
            and c.get("fn") == "curved_solid"
            and isinstance(c.get("args"), dict)
            and c["args"].get("circumscribes")
            and c["args"].get("center")
        ),
        None,
    )
    inscribed_center_label = next(
        (
            str(c["args"]["center"])
            for c in kh.calls
            if isinstance(c, dict)
            and c.get("fn") == "curved_solid"
            and isinstance(c.get("args"), dict)
            and c["args"].get("inscribed_in")
            and c["args"].get("center")
        ),
        None,
    )
    has_inscribed_sphere = any(
        isinstance(c, dict)
        and c.get("fn") == "curved_solid"
        and isinstance(c.get("args"), dict)
        and c["args"].get("inscribed_in")
        for c in kh.calls
    )
    inscribed_sphere_solids: set[str] = {
        str(c["args"]["solid"])
        for c in kh.calls
        if isinstance(c, dict)
        and c.get("fn") == "curved_solid"
        and isinstance(c.get("args"), dict)
        and c["args"].get("inscribed_in")
        and c["args"].get("solid")
    }

    def _build_poly_or_curved_solid_spec(sf: dict[str, Any]) -> dict[str, Any]:
        st = str(sf.get("solid_type") or (sf.get("curved") or {}).get("kind") or "pyramid")
        rs = str(sf.get("solid") or "")
        spec_out: dict[str, Any] = {
            "fact_id": str(sf.get("id") or "s1"),
            "solid_name": rs,
            "solid_type": "cube" if (st in ("prism", "cube") and rs == "ABCD.A'B'C'D'" and sf.get("right")) else st,
            "regular": bool(sf.get("regular", False)),
            "quote": str((sf.get("quotes") or [""])[0]),
        }
        if isinstance(sf.get("curved"), dict):
            spec_out["curved"] = dict(sf["curved"])
            return spec_out
        if sf.get("right") is not None:
            spec_out["right"] = bool(sf.get("right"))
        if "." in rs:
            top_part, bot_part = rs.split(".", 1)
            if st == "pyramid":
                spec_out["apex"] = top_part
                spec_out["base_vertices"] = _split_vertex_str(bot_part)
            else:
                spec_out["base_vertices"] = _split_vertex_str(top_part)
                spec_out["top_vertices"] = _split_vertex_str(bot_part)
        elif st in ("pyramid", "tetrahedron"):
            vtoks = _split_vertex_str(rs)
            if len(vtoks) == 4:
                spec_out["apex"] = vtoks[0]
                spec_out["base_vertices"] = vtoks[1:]
        return spec_out

    solid_spec = _build_poly_or_curved_solid_spec(solid_fact)
    all_solids_by_name: dict[str, dict[str, Any]] = {}
    solid_verts: set[str] = set()
    for pf in premise_solids:
        pspec = _build_poly_or_curved_solid_spec(pf)
        if pspec.get("solid_name"):
            all_solids_by_name[str(pspec["solid_name"])] = pspec
        if pspec.get("fact_id"):
            all_solids_by_name[str(pspec["fact_id"])] = pspec
        if pspec.get("apex"):
            solid_verts.add(str(pspec["apex"]))
        solid_verts.update(str(v) for v in (pspec.get("base_vertices") or ()))
        solid_verts.update(str(v) for v in (pspec.get("top_vertices") or ()))

    primary_curved = solid_spec.get("curved") if isinstance(solid_spec.get("curved"), dict) else None
    primary_is_curved = isinstance(primary_curved, dict)
    curved_kc = CV.KHOI_CONG.get(CV.LOAI_TU_NGUON.get(str((primary_curved or {}).get("kind") or ""), "")) if primary_is_curved else None
    curved_length_premises: list[dict[str, Any]] = []
    curved_planes: list[dict[str, Any]] = []
    curved_section_info: dict[str, dict[str, Any]] = {}
    derived_subsolids: dict[str, dict[str, Any]] = {}

    chart_premises: list[dict[str, Any]] = []
    layout_premises: list[dict[str, Any]] = []
    pending: list[PendingConstruction] = []
    goal_specs: list[GoalSpec] = []
    seq = 0
    ask_calls = [c for c in kh.calls if isinstance(c, dict) and str(c.get("fn", "")).startswith("ask_")]
    q_idx = 0
    last_section_plane_id: str | None = None

    def _fresh_lbl(preferred: str | None = None) -> str:
        nonlocal seq
        if preferred and preferred not in solid_verts and not any(p.output_label == preferred for p in pending):
            return preferred
        for cand_prefix in ("P", "Q", "R", "K"):
            cand = f"{cand_prefix}{seq + 1}"
            if cand not in solid_verts and not any(p.output_label == cand for p in pending):
                return cand
        seq += 1
        return f"X{seq}"

    def _emit_described_term(term: Any, preferred_lbl: str | None = None) -> str | None:
        nonlocal seq
        if isinstance(term, str):
            return term
        if not isinstance(term, dict) or not term.get("point_kind"):
            return None
        pk = term["point_kind"]
        pts = list(term.get("points") or ())
        pt_tree = term.get("point_tree")
        seq += 1
        sid = seq  # this term's own request id; nested terms below advance `seq` and must not collide with it
        lbl = _fresh_lbl(preferred_lbl)
        arg_items = pt_tree.get("arg_items") if isinstance(pt_tree, dict) and isinstance(pt_tree.get("arg_items"), list) else None
        if arg_items is not None and pk in ("midpoint", "centroid", "orthocenter", "circumcenter"):
            need = 2 if pk == "midpoint" else 3
            if len(pts) < need and len(arg_items) == need:
                nested = [_emit_described_term(x) for x in arg_items]
                if not all(nested):
                    return None
                pts = [str(x) for x in nested]
        if pk == "orthocenter" and len(pts) >= 3:
            pending.append(PendingConstruction(f"pend_{sid}", "op.triangle_orthocenter", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=f"Dựng trực tâm {lbl} của tam giác {''.join(pts[:3])}"))
            return lbl
        if pk == "circumcenter" and len(pts) >= 3:
            pending.append(PendingConstruction(f"pend_{sid}", "op.triangle_circumcenter", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=f"Dựng tâm đường tròn ngoại tiếp {lbl} của tam giác {''.join(pts[:3])}"))
            return lbl
        if pk == "midpoint" and len(pts) >= 2:
            pending.append(PendingConstruction(f"pend_{sid}", "op.midpoint_segment", lbl, {"a": pts[0], "b": pts[1]}, description=f"Dựng trung điểm {lbl} của {pts[0]}{pts[1]}"))
            return lbl
        if pk == "centroid" and len(pts) >= 3:
            pending.append(PendingConstruction(f"pend_{sid}", "op.triangle_centroid", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=f"Dựng trọng tâm {lbl} của tam giác {''.join(pts[:3])}"))
            return lbl
        if pk in ("orthogonal_projection", "orthogonal_projection_line"):
            src_ref = term.get("point")
            if src_ref is None and arg_items is not None:
                need_min = 3 if pk == "orthogonal_projection_line" else 4
                if len(arg_items) < need_min:
                    return None
                resolved = [_emit_described_term(x) for x in arg_items]
                if not all(resolved):
                    return None
                src_ref = str(resolved[0])
                pts = [str(x) for x in resolved[1:]]
            elif src_ref is None and isinstance(pt_tree, dict) and pt_tree.get("point_kind"):
                src_ref = _emit_described_term(pt_tree)
            if not src_ref:
                return None
            if pk == "orthogonal_projection_line" and len(pts) >= 2:
                ln_id = f"ln_{pts[0]}_{pts[1]}_d{sid}"
                pending.append(PendingConstruction(f"pend_{sid}_ln", "op.line_through_points", ln_id, {"a": pts[0], "b": pts[1]}))
                pending.append(PendingConstruction(f"pend_{sid}", "op.project_point_to_line", lbl, {"point": src_ref, "line": ln_id}, description=f"Dựng hình chiếu {lbl} của {src_ref} lên {pts[0]}{pts[1]}"))
                return lbl
            if pk == "orthogonal_projection" and len(pts) >= 3:
                pl_id = f"pl_{''.join(pts[:3])}_d{sid}"
                pending.append(PendingConstruction(f"pend_{sid}_pl", "op.plane_through_three_points", pl_id, {"a": pts[0], "b": pts[1], "c": pts[2]}))
                pending.append(PendingConstruction(f"pend_{sid}", "op.project_point_to_plane", lbl, {"point": src_ref, "plane": pl_id}, description=f"Dựng hình chiếu {lbl} của {src_ref} lên ({''.join(pts[:3])})"))
                return lbl
        if pk == "intersect_line_line":
            resolved_ll = [_emit_described_term(x) for x in arg_items] if arg_items is not None else pts
            if len(resolved_ll) == 4 and all(resolved_ll):
                rp = [str(x) for x in resolved_ll]
                la_id = f"ln_{rp[0]}_{rp[1]}_d{sid}"
                lb_id = f"ln_{rp[2]}_{rp[3]}_d{sid}"
                pending.append(PendingConstruction(f"pend_{sid}_la", "op.line_through_points", la_id, {"a": rp[0], "b": rp[1]}))
                pending.append(PendingConstruction(f"pend_{sid}_lb", "op.line_through_points", lb_id, {"a": rp[2], "b": rp[3]}))
                pending.append(PendingConstruction(f"pend_{sid}", "op.intersect_coplanar_lines", lbl, {"line1": la_id, "line2": lb_id}, description=f"Dựng giao điểm {lbl}"))
                return lbl
        if pk == "intersect_line_plane":
            resolved_lp = [_emit_described_term(x) for x in arg_items] if arg_items is not None else pts
            if len(resolved_lp) >= 5 and all(resolved_lp):
                rp = [str(x) for x in resolved_lp]
                la_id = f"ln_{rp[0]}_{rp[1]}_d{sid}"
                pl_id = f"pl_{''.join(rp[2:5])}_d{sid}"
                pending.append(PendingConstruction(f"pend_{sid}_la", "op.line_through_points", la_id, {"a": rp[0], "b": rp[1]}))
                pending.append(PendingConstruction(f"pend_{sid}_pl", "op.plane_through_three_points", pl_id, {"a": rp[2], "b": rp[3], "c": rp[4]}))
                pending.append(PendingConstruction(f"pend_{sid}", "op.intersect_line_plane", lbl, {"line": la_id, "plane": pl_id}, description=f"Dựng giao điểm {lbl}"))
                return lbl
        return None

    def _point_provenance(lbl: str, _seen: frozenset[str] = frozenset()) -> Any:
        if lbl in solid_verts:
            return ["vertex", lbl]
        if lbl in _seen:
            return ["label", lbl]
        nxt_seen = _seen | {lbl}
        p = next((pc for pc in reversed(pending) if pc.output_label == lbl), None)
        if p is None:
            return ["label", lbl]
        def _ep_prov(x: str) -> Any:
            if x in solid_verts or x in nxt_seen:
                return x
            if next((pc for pc in reversed(pending) if pc.output_label == x), None) is None:
                return x
            return _point_provenance(x, nxt_seen)
        op = p.operator_id
        ir = p.input_refs
        if op == "op.midpoint_segment":
            return ["midpoint", sorted([_ep_prov(str(ir["a"])), _ep_prov(str(ir["b"]))], key=_prov_sort_key)]
        if op == "op.divide_segment_ratio":
            return ["divide_segment", _ep_prov(str(ir["a"])), _ep_prov(str(ir["b"])), str(p.params.get("ratio", "1/2"))]
        if op == "op.triangle_centroid":
            return ["centroid", sorted([_ep_prov(str(ir["a"])), _ep_prov(str(ir["b"])), _ep_prov(str(ir["c"]))], key=_prov_sort_key)]
        if op == "op.triangle_orthocenter":
            return ["orthocenter", sorted([_ep_prov(str(ir["a"])), _ep_prov(str(ir["b"])), _ep_prov(str(ir["c"]))], key=_prov_sort_key)]
        if op == "op.triangle_circumcenter":
            return ["circumcenter", sorted([_ep_prov(str(ir["a"])), _ep_prov(str(ir["b"])), _ep_prov(str(ir["c"]))], key=_prov_sort_key)]
        if op == "op.point_reflection":
            return ["reflection", _point_provenance(str(ir["point"]), nxt_seen), _point_provenance(str(ir["center"]), nxt_seen)]
        if op == "op.project_point_to_line":
            ln_pc = next((pc for pc in reversed(pending) if pc.output_label == str(ir["line"])), None)
            ln_pts = sorted([str(ln_pc.input_refs["a"]), str(ln_pc.input_refs["b"])]) if ln_pc else [str(ir["line"])]
            return ["proj_line", _point_provenance(str(ir["point"]), nxt_seen), ln_pts]
        if op == "op.project_point_to_plane":
            pl_pc = next((pc for pc in reversed(pending) if pc.output_label == str(ir["plane"])), None)
            pl_pts = sorted([str(pl_pc.input_refs["a"]), str(pl_pc.input_refs["b"]), str(pl_pc.input_refs["c"])]) if pl_pc else [str(ir["plane"])]
            return ["proj_plane", _point_provenance(str(ir["point"]), nxt_seen), pl_pts]
        if op == "op.intersect_coplanar_lines":
            la_pc = next((pc for pc in reversed(pending) if pc.output_label == str(ir["line1"])), None)
            lb_pc = next((pc for pc in reversed(pending) if pc.output_label == str(ir["line2"])), None)
            la_pts = sorted([str(la_pc.input_refs["a"]), str(la_pc.input_refs["b"])]) if la_pc else [str(ir["line1"])]
            lb_pts = sorted([str(lb_pc.input_refs["a"]), str(lb_pc.input_refs["b"])]) if lb_pc else [str(ir["line2"])]
            return ["intersect_line_line", sorted([la_pts, lb_pts])]
        if op == "op.intersect_line_plane":
            la_pc = next((pc for pc in reversed(pending) if pc.output_label == str(ir["line"])), None)
            pl_pc = next((pc for pc in reversed(pending) if pc.output_label == str(ir["plane"])), None)
            la_pts = sorted([str(la_pc.input_refs["a"]), str(la_pc.input_refs["b"])]) if la_pc else [str(ir["line"])]
            pl_pts = sorted([str(pl_pc.input_refs["a"]), str(pl_pc.input_refs["b"]), str(pl_pc.input_refs["c"])]) if pl_pc else [str(ir["plane"])]
            return ["intersect_line_plane", la_pts, pl_pts]
        return ["label", lbl]

    emitted_derived_planes: dict[tuple[Any, ...], tuple[str, dict[str, Any]]] = {}

    def _emit_or_reuse_derived_plane(
        *,
        rel_kind: str,
        thru_pt: str,
        pa: list[str] | tuple[str, ...],
        pb: list[str] | tuple[str, ...],
        description: str,
    ) -> tuple[str, dict[str, Any]]:
        nonlocal seq
        pa_s = [str(x) for x in pa]
        pb_s = [str(x) for x in pb]
        thru_prov = _point_provenance(str(thru_pt))
        if rel_kind == "parallel":
            dedup_key: tuple[Any, ...] = ("parallel", repr(thru_prov), tuple(sorted(set(pb_s))))
            if dedup_key in emitted_derived_planes:
                return emitted_derived_planes[dedup_key]
            seq += 1
            sec_pl_id = f"pl_sec_{seq}"
            base_lbls = list(solid_spec.get("base_vertices") or ())
            target_pl_ref: Any = f"day_{''.join(base_lbls)}" if base_lbls and set(pb_s) == set(base_lbls) else pb_s[:3]
            pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_plane", sec_pl_id, {"point": str(thru_pt), "plane": target_pl_ref}, description=description))
            prov = {"kind": "parallel_plane", "point": thru_prov, "ref_plane": sorted(set(pb_s))}
            emitted_derived_planes[dedup_key] = (sec_pl_id, prov)
            return sec_pl_id, prov
        if rel_kind == "perpendicular":
            line_pair = sorted(pb_s[:2])
            dedup_key = ("perpendicular", repr(thru_prov), tuple(line_pair))
            if dedup_key in emitted_derived_planes:
                return emitted_derived_planes[dedup_key]
            seq += 1
            sec_pl_id = f"pl_sec_{seq}"
            ln_id = f"ln_{pb_s[0]}_{pb_s[1]}_sec{seq}"
            pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": pb_s[0], "b": pb_s[1]}))
            pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_perp_line", sec_pl_id, {"point": str(thru_pt), "line": ln_id}, description=description))
            prov = {"kind": "perp_line", "point": thru_prov, "line": line_pair}
            emitted_derived_planes[dedup_key] = (sec_pl_id, prov)
            return sec_pl_id, prov
        # parallel_two_lines
        l1_pair = sorted(pa_s[:2])
        l2_pair = sorted(pb_s[:2])
        lines_sorted = sorted([l1_pair, l2_pair])
        dedup_key = ("parallel_two_lines", repr(thru_prov), tuple(tuple(x) for x in lines_sorted))
        if dedup_key in emitted_derived_planes:
            return emitted_derived_planes[dedup_key]
        seq += 1
        sec_pl_id = f"pl_sec_{seq}"
        la_id, lb_id = f"ln_{pa_s[0]}_{pa_s[1]}_sec{seq}", f"ln_{pb_s[0]}_{pb_s[1]}_sec{seq}"
        pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa_s[0], "b": pa_s[1]}))
        pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": pb_s[0], "b": pb_s[1]}))
        pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_two_lines", sec_pl_id, {"point": str(thru_pt), "line1": la_id, "line2": lb_id}, description=description))
        prov = {"kind": "parallel_two_lines", "point": thru_prov, "lines": lines_sorted}
        emitted_derived_planes[dedup_key] = (sec_pl_id, prov)
        return sec_pl_id, prov

    last_section_prov: dict[str, Any] | None = None

    for f in facts:
        kind = f.get("kind")
        role = f.get("role", "premise")
        if kind == "solid":
            cp_sub = f.get("curved_part") if isinstance(f.get("curved_part"), dict) else None
            if cp_sub is not None and cp_sub.get("role") == "derived":
                layout_premises.append(f)
                derived_subsolids[str(cp_sub.get("derived") or "kn")] = {
                    "section": str(cp_sub.get("section") or "td"),
                    "apex": cp_sub.get("apex"),
                }
            continue
        if primary_is_curved and kind == "section" and isinstance(f.get("curved_part"), dict) and f["curved_part"].get("role") == "section":
            layout_premises.append(f)
            cp = f["curved_part"]
            sec_id = str(f.get("id") or "td")
            ck = str(cp.get("kind") or "")
            pl_raw = str(cp.get("plane") or "P")
            sec_pl_id = f"pl_{pl_raw}"
            q_str = str((f.get("quotes") or [""])[0])
            if curved_kc is not None and curved_kc.co_truc:
                center_lbl = str((primary_curved or {}).get("center") or "O")
                apex_lbl = str(
                    (primary_curved or {}).get("top")
                    or (f"{center_lbl}'" if curved_kc.vai_dinh != "đỉnh" else ("S_ax" if center_lbl != "S_ax" else "T_ax"))
                )
                if ck == "axial_section":
                    curved_planes.append({"plane_id": sec_pl_id, "kind": "axial_section", "plane": pl_raw})
                elif ck == "parallel_to_axis_at_distance":
                    if curved_kc.vai_dinh == "đỉnh":
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "SOURCE_OBJECT_MISMATCH", "Parallel-to-axis section at distance applies to cylinders.", None, None, (), tuple(kh.calls))
                    curved_planes.append({
                        "plane_id": sec_pl_id,
                        "kind": "parallel_to_axis_at_distance",
                        "distance": cp.get("distance"),
                        "plane": pl_raw,
                    })
                elif ck == "parallel_to_base_at_ratio":
                    from fractions import Fraction

                    if curved_kc.vai_dinh != "đỉnh":
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "SOURCE_OBJECT_MISMATCH", "Axis ratio section applies to apex cones.", None, None, (), tuple(kh.calls))
                    ratio_s = str(cp.get("ratio") or "").strip()
                    try:
                        r_val = Fraction(ratio_s)
                    except Exception:
                        r_val = Fraction(-1)
                    if not (Fraction(0) < r_val < Fraction(1)):
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "CURVED_SECTION_IS_A_BASE", f"Cut ratio {ratio_s!r} must be in (0, 1).", None, None, (), tuple(kh.calls))
                    seq += 1
                    pt_lbl = str(cp.get("point") or _fresh_lbl("M"))
                    pending.append(PendingConstruction(f"pend_{seq}_pt", "op.divide_segment_ratio", pt_lbl, {"a": apex_lbl, "b": center_lbl}, params={"ratio": str(r_val)}, description=f"Xác định điểm {pt_lbl} chia trục {apex_lbl}{center_lbl} theo tỉ số {r_val}"))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_plane", sec_pl_id, {"point": pt_lbl, "plane": "pl_base"}, description=q_str))
                elif ck in ("parallel_to_base_at_distance", "parallel_to_base_at_apex_distance"):
                    from fractions import Fraction
                    from app.simulation.geometry import radical as R

                    h_raw = (primary_curved or {}).get("height")
                    d_raw = cp.get("distance")
                    if not h_raw or d_raw is None:
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "MISSING_DIMENSION", "Missing cone height or section distance.", None, None, (), tuple(kh.calls))
                    try:
                        h2_val, h_u = engine.doc_so(str(h_raw))
                        d2_val, d_u = engine.doc_so(str(d_raw))
                    except Exception as exc:
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "MISSING_DIMENSION", str(exc), None, None, (), tuple(kh.calls))
                    if h_u != d_u:
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "NON_HOMOGENEOUS_LENGTHS", "Height and section distance differ in symbolic unit.", None, None, (), tuple(kh.calls))
                    h_ex, d_ex = R.sqrt_rational(h2_val), R.sqrt_rational(d2_val)
                    if not isinstance(h_ex, Fraction) or not isinstance(d_ex, Fraction):
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "CURVED_SECTION_OUTSIDE_V1_CLOSURE", "Height and distance must be rational.", None, None, (), tuple(kh.calls))
                    if d_ex <= 0 or d_ex >= h_ex:
                        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "CURVED_PLANE_DOES_NOT_CUT", f"Section distance {d_ex} outside (0, {h_ex}).", None, None, (), tuple(kh.calls))
                    ratio_from_base = (h_ex - d_ex) / h_ex if ck == "parallel_to_base_at_apex_distance" else (d_ex / h_ex)
                    seq += 1
                    pt_lbl = str(cp.get("point") or _fresh_lbl("H"))
                    desc_pt = (
                        f"Lấy điểm {pt_lbl} trên trục {apex_lbl}{center_lbl} cách đỉnh một khoảng bằng dữ kiện"
                        if ck == "parallel_to_base_at_apex_distance"
                        else f"Lấy điểm {pt_lbl} trên trục {center_lbl}{apex_lbl} cách đáy một khoảng bằng dữ kiện"
                    )
                    pending.append(PendingConstruction(f"pend_{seq}_pt", "op.divide_segment_ratio", pt_lbl, {"a": center_lbl, "b": apex_lbl}, params={"ratio": str(ratio_from_base)}, description=desc_pt))
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_point_parallel_plane", sec_pl_id, {"point": pt_lbl, "plane": "pl_base"}, description=q_str))
            else:
                curved_planes.append({"plane_id": sec_pl_id, "kind": ck, "distance": cp.get("distance"), "plane": pl_raw})
            curved_section_info[sec_id] = {"plane_id": sec_pl_id, "kind": ck, "is_axial_solid": bool(curved_kc and curved_kc.co_truc)}
            continue
        if role == "question" and kind == "question":
            matched_ask = ask_calls[q_idx] if q_idx < len(ask_calls) else None
            q_idx += 1
            if f.get("quantity") == "area" and f.get("plane_relation") in ("parallel", "perpendicular", "parallel_two_lines") and (f.get("point") or f.get("point_kind")) and f.get("points_b"):
                rel_kind = str(f.get("plane_relation"))
                thru_pt = f.get("point") if f.get("point") else _emit_described_term({"point_kind": f["point_kind"], "points": f.get("points") or (), "point_tree": f.get("point_tree")})
                q_str = str((f.get("quotes") or [""])[0])
                if thru_pt and rel_kind == "parallel" and len(f.get("points_b") or ()) >= 3:
                    sec_pl_id, sec_prov = _emit_or_reuse_derived_plane(rel_kind="parallel", thru_pt=str(thru_pt), pa=[], pb=list(f.get("points_b") or ()), description=q_str)
                    last_section_plane_id = sec_pl_id
                    last_section_prov = sec_prov
                    goal_specs.append(GoalSpec("section_area", {"plane": sec_pl_id, "solid": solid_spec["solid_name"], "plane_provenance": sec_prov}, goal_lu))
                elif thru_pt and rel_kind == "perpendicular" and len(f.get("points_b") or ()) >= 2:
                    sec_pl_id, sec_prov = _emit_or_reuse_derived_plane(rel_kind="perpendicular", thru_pt=str(thru_pt), pa=[], pb=list(f["points_b"])[:2], description=q_str)
                    last_section_plane_id = sec_pl_id
                    last_section_prov = sec_prov
                    goal_specs.append(GoalSpec("section_area", {"plane": sec_pl_id, "solid": solid_spec["solid_name"], "plane_provenance": sec_prov}, goal_lu))
                elif thru_pt and rel_kind == "parallel_two_lines" and len(f.get("points_a") or ()) >= 2 and len(f.get("points_b") or ()) >= 2:
                    sec_pl_id, sec_prov = _emit_or_reuse_derived_plane(rel_kind="parallel_two_lines", thru_pt=str(thru_pt), pa=list(f["points_a"])[:2], pb=list(f["points_b"])[:2], description=q_str)
                    last_section_plane_id = sec_pl_id
                    last_section_prov = sec_prov
                    goal_specs.append(GoalSpec("section_area", {"plane": sec_pl_id, "solid": solid_spec["solid_name"], "plane_provenance": sec_prov}, goal_lu))
                else:
                    goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            elif f.get("quantity") == "area" and not f.get("points") and last_section_plane_id and any(w in " ".join(f.get("quotes") or ()).lower() for w in ("thiết diện", "cắt")):
                ops_area: dict[str, Any] = {"plane": last_section_plane_id, "solid": solid_spec["solid_name"]}
                if last_section_prov is not None:
                    ops_area["plane_provenance"] = last_section_prov
                goal_specs.append(GoalSpec("section_area", ops_area, goal_lu))
            elif f.get("point_kind"):
                pref_pt = (matched_ask or {}).get("args", {}).get("point") if isinstance(matched_ask, dict) else None
                desc_lbl = _emit_described_term({"point_kind": f["point_kind"], "points": f.get("points") or (), "point_tree": f.get("point_tree")}, preferred_lbl=pref_pt)
                if desc_lbl:
                    qty = f.get("quantity")
                    pb = list(f.get("points_b") or ())
                    ask_pl = (matched_ask or {}).get("args", {}).get("plane") if isinstance(matched_ask, dict) else None
                    if isinstance(ask_pl, list) and len(ask_pl) >= 3 and set(ask_pl) <= set(pb):
                        pb = list(ask_pl)
                    if qty == "distance" and len(pb) >= 3:
                        goal_specs.append(GoalSpec("distance_point_plane", {"point": desc_lbl, "plane": pb}, goal_lu))
                    elif qty == "distance" and len(pb) == 2:
                        goal_specs.append(GoalSpec("distance_point_line", {"point": desc_lbl, "line": pb}, goal_lu))
                    elif qty == "length" and len(pb) == 1:
                        goal_specs.append(GoalSpec("segment_length", {"a": desc_lbl, "b": pb[0]}, goal_lu))
                    elif qty == "area" and len(pb) >= 2:
                        pts = [desc_lbl, *pb]
                        poly_ops: dict[str, Any] = {"points": pts}
                        if any(p not in solid_verts for p in pts):
                            poly_ops["point_provenances"] = [_point_provenance(p) for p in pts]
                        goal_specs.append(GoalSpec("polygon_area", poly_ops, goal_lu))
                    else:
                        goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
                else:
                    goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            elif isinstance(f.get("goal_trees"), dict):
                gt = f["goal_trees"]
                mode = gt.get("mode")
                pref_pt = (matched_ask or {}).get("args", {}).get("point") if isinstance(matched_ask, dict) else None
                if mode == "distance_point_plane":
                    pt_lbl = _emit_described_term(gt.get("point"), preferred_lbl=pref_pt)
                    pl_pts = list(gt.get("plane") or ())
                    ask_pl = (matched_ask or {}).get("args", {}).get("plane") if isinstance(matched_ask, dict) else None
                    if isinstance(ask_pl, list) and len(ask_pl) >= 3 and set(ask_pl) <= set(pl_pts):
                        pl_pts = list(ask_pl)
                    if pt_lbl and len(pl_pts) >= 3:
                        goal_specs.append(GoalSpec("distance_point_plane", {"point": pt_lbl, "plane": pl_pts}, goal_lu))
                        continue
                elif mode == "distance_point_line":
                    pt_lbl = _emit_described_term(gt.get("point"), preferred_lbl=pref_pt)
                    ln_pts = [_emit_described_term(x) for x in (gt.get("line") or ())]
                    if pt_lbl and len(ln_pts) == 2 and all(ln_pts):
                        goal_specs.append(GoalSpec("distance_point_line", {"point": pt_lbl, "line": ln_pts}, goal_lu))
                        continue
                elif mode == "length" and len(gt.get("points") or ()) == 2:
                    ab = [_emit_described_term(x) for x in gt["points"]]
                    if all(ab):
                        goal_specs.append(GoalSpec("segment_length", {"a": ab[0], "b": ab[1]}, goal_lu))
                        continue
                elif mode == "area" and len(gt.get("polygon") or ()) >= 3:
                    poly = [_emit_described_term(x) for x in gt["polygon"]]
                    if all(poly):
                        poly_ops: dict[str, Any] = {"points": poly}
                        if any(p not in solid_verts for p in poly):
                            poly_ops["point_provenances"] = [_point_provenance(p) for p in poly]
                        goal_specs.append(GoalSpec("polygon_area", poly_ops, goal_lu))
                        continue
                goal_specs.append(_fact_to_goal(f, solid_spec, point_distance_semantics=point_distance_semantics, length_unit=goal_lu))
            else:
                ask_fn = matched_ask.get("fn") if isinstance(matched_ask, dict) else None
                if ask_fn == "ask_length_ratio":
                    a_args = matched_ask.get("args") or {}
                    seg1 = list(a_args.get("numerator_segment") or f.get("points_a") or ())
                    seg2 = list(a_args.get("denominator_segment") or f.get("points_b") or ())
                    if len(seg1) == 2 and len(seg2) == 2:
                        goal_specs.append(GoalSpec("length_ratio", {"segment1": seg1, "segment2": seg2}, "1"))
                        continue
                ask_solid = str(((matched_ask.get("args") or {}).get("solid")) or "") if isinstance(matched_ask, dict) else ""
                targets_circum_sph = has_circumscribed_sphere and (not ask_solid or not circum_sphere_solids or ask_solid in circum_sphere_solids)
                targets_inscribed_sph = has_inscribed_sphere and (not ask_solid or not inscribed_sphere_solids or ask_solid in inscribed_sphere_solids)
                if targets_circum_sph and ask_fn in ("ask_radius", "ask_surface_area", "ask_curved_volume"):
                    if len(solid_spec.get("base_vertices") or ()) >= 3:
                        gk_sph_map = {
                            "ask_radius": "circumscribed_sphere_radius",
                            "ask_surface_area": "circumscribed_sphere_surface_area",
                            "ask_curved_volume": "circumscribed_sphere_volume",
                        }
                        goal_specs.append(GoalSpec(gk_sph_map[ask_fn], {"solid": solid_spec["solid_name"], "base": list(solid_spec["base_vertices"])}, goal_lu))
                        continue
                    if primary_is_curved and curved_kc is not None and curved_kc.co_truc:
                        gk_cc_map = {
                            "ask_radius": "curved_circumscribed_sphere_radius",
                            "ask_surface_area": "curved_circumscribed_sphere_surface_area",
                            "ask_curved_volume": "curved_circumscribed_sphere_volume",
                        }
                        ops_cc: dict[str, Any] = {"curved_solid": "csolid_main", "solid_ref": solid_spec["solid_name"]}
                        if circum_center_label:
                            ops_cc["center_label"] = circum_center_label
                        goal_specs.append(GoalSpec(gk_cc_map[ask_fn], ops_cc, goal_lu))
                        continue
                if targets_inscribed_sph and ask_fn in ("ask_radius", "ask_surface_area", "ask_curved_volume"):
                    if len(solid_spec.get("base_vertices") or ()) >= 3:
                        gk_ins_map = {
                            "ask_radius": "inscribed_sphere_radius",
                            "ask_surface_area": "inscribed_sphere_surface_area",
                            "ask_curved_volume": "inscribed_sphere_volume",
                        }
                        ops_ins: dict[str, Any] = {"solid": solid_spec["solid_name"], "base": list(solid_spec["base_vertices"])}
                        if inscribed_center_label:
                            ops_ins["center_label"] = inscribed_center_label
                        goal_specs.append(GoalSpec(gk_ins_map[ask_fn], ops_ins, goal_lu))
                        continue
                    if primary_is_curved and curved_kc is not None and curved_kc.co_truc:
                        gk_ci_map = {
                            "ask_radius": "curved_inscribed_sphere_radius",
                            "ask_surface_area": "curved_inscribed_sphere_surface_area",
                            "ask_curved_volume": "curved_inscribed_sphere_volume",
                        }
                        ops_ci: dict[str, Any] = {"curved_solid": "csolid_main", "solid_ref": solid_spec["solid_name"]}
                        if inscribed_center_label:
                            ops_ci["center_label"] = inscribed_center_label
                        goal_specs.append(GoalSpec(gk_ci_map[ask_fn], ops_ci, goal_lu))
                        continue
                if primary_is_curved and ask_fn in ("ask_curved_volume", "ask_lateral_area", "ask_surface_area"):
                    gk_c_map = {
                        "ask_curved_volume": "curved_solid_volume",
                        "ask_lateral_area": "curved_solid_lateral_area",
                        "ask_surface_area": "curved_solid_surface_area",
                    }
                    tgt_k, tgt_v = ("curved_solid", "csolid_main") if (curved_kc and curved_kc.co_truc) else ("sphere", "sph_main")
                    goal_specs.append(GoalSpec(gk_c_map[ask_fn], {tgt_k: tgt_v, "solid_ref": solid_spec["solid_name"]}, goal_lu))
                    continue
                if primary_is_curved and ask_fn in ("ask_curved_section_area", "ask_curved_section_radius"):
                    sec_ref = str(((matched_ask or {}).get("args") or {}).get("section") or (f.get("curved_part") or {}).get("section") or "td")
                    sinfo = curved_section_info.get(sec_ref)
                    if sinfo is not None:
                        if sinfo["is_axial_solid"]:
                            gk_sec = "curved_section_area" if ask_fn == "ask_curved_section_area" else "curved_section_radius"
                            goal_specs.append(GoalSpec(gk_sec, {"curved_solid": "csolid_main", "plane": sinfo["plane_id"], "section_id": sec_ref, "section_kind": sinfo["kind"]}, goal_lu))
                        else:
                            gk_sec = "sphere_plane_section_area" if ask_fn == "ask_curved_section_area" else "sphere_plane_section_radius"
                            goal_specs.append(GoalSpec(gk_sec, {"sphere": "sph_main", "plane": sinfo["plane_id"], "section_id": sec_ref, "section_kind": sinfo["kind"]}, goal_lu))
                        continue
                if primary_is_curved and ask_fn in ("ask_curved_volume_ratio", "ask_curved_residual_volume"):
                    a_args = (matched_ask or {}).get("args") or {}
                    first_id = str(a_args.get("first") or "")
                    second_id = str(a_args.get("second") or "")
                    der_id = next((cand_id for cand_id in (first_id, second_id) if cand_id in derived_subsolids), None)
                    dinfo = derived_subsolids.get(der_id or "")
                    sinfo = curved_section_info.get(dinfo["section"]) if dinfo else None
                    if dinfo is not None and sinfo is not None:
                        if ask_fn == "ask_curved_volume_ratio":
                            goal_specs.append(GoalSpec("curved_volume_ratio", {"curved_solid": "csolid_main", "plane": sinfo["plane_id"], "section_id": dinfo["section"], "derived_id": der_id, "numerator_role": ("sub" if first_id == der_id else "parent")}, "1"))
                        else:
                            goal_specs.append(GoalSpec("curved_residual_volume", {"curved_solid": "csolid_main", "plane": sinfo["plane_id"], "section_id": dinfo["section"], "derived_id": der_id}, goal_lu))
                        continue
                gs = _fact_to_goal(f, solid_spec, all_solids_by_name=all_solids_by_name, point_distance_semantics=point_distance_semantics, length_unit=goal_lu)
                if isinstance(matched_ask, dict):
                    ask_pl = (matched_ask.get("args") or {}).get("plane")
                    if gs.goal_kind == "distance_point_plane" and isinstance(ask_pl, list) and len(ask_pl) >= 3 and set(ask_pl) <= set(gs.operands.get("plane") or ()):
                        gs = GoalSpec("distance_point_plane", {"point": gs.operands["point"], "plane": list(ask_pl)}, gs.length_unit)
                if gs.goal_kind == "polygon_area":
                    poly = list(gs.operands.get("points") or ())
                    if poly and any(p not in solid_verts for p in poly) and "point_provenances" not in gs.operands:
                        gs = GoalSpec("polygon_area", {**gs.operands, "point_provenances": [_point_provenance(p) for p in poly]}, gs.length_unit)
                goal_specs.append(gs)
            continue
        if kind == "unsupported" and role == "question":
            goal_specs.append(GoalSpec("unsupported_goal", {"reason": str(f.get("reason") or "Unsupported question")}, goal_lu))
            continue
        if kind in ("polygon_shape", "right_angle", "equal_lengths", "length", "perpendicular", "altitude", "vertex_angle", "line_plane_angle", "dihedral_angle", "face_perpendicular_base", "plane_plane_angle", "line_line_angle", "height", "polygon_area", "solid_volume", "perpendicular_lines", "parallel"):
            chart_premises.append(f)
            layout_premises.append(f)
            if primary_is_curved and kind == "length":
                curved_length_premises.append(f)
        elif kind == "projection" and not f.get("curved_part"):
            src = f.get("point")
            img = f.get("at")
            pts = list(f.get("points") or ())
            base_set = set(solid_spec.get("base_vertices") or ())
            apex_set = {solid_spec.get("apex"), *(solid_spec.get("top_vertices") or ())}
            if src and img and pts and src in apex_set and base_set and set(pts) == base_set:
                chart_premises.append(f)
                layout_premises.append(f)
            elif src and img and len(pts) == 2:
                seq += 1
                ln_id = f"ln_{pts[0]}_{pts[1]}"
                pending.append(PendingConstruction(f"pend_{seq}_ln", "op.line_through_points", ln_id, {"a": pts[0], "b": pts[1]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.project_point_to_line", str(img), {"point": str(src), "line": ln_id}, description=str((f.get("quotes") or [""])[0])))
            elif src and img and len(pts) >= 3:
                seq += 1
                pl_id = f"pl_{''.join(pts[:3])}"
                pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", pl_id, {"a": pts[0], "b": pts[1], "c": pts[2]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.project_point_to_plane", str(img), {"point": str(src), "plane": pl_id}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "point_def":
            if role != "question":
                layout_premises.append(f)
            pk = f.get("point_kind")
            lbl = str(f.get("point") or "")
            seq += 1
            if pk == "midpoint":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.midpoint_segment", lbl, {"a": pts[0], "b": pts[1]}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "centroid":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_centroid", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "circumcenter":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_circumcenter", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "orthocenter":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.triangle_orthocenter", lbl, {"a": pts[0], "b": pts[1], "c": pts[2]}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "divide_segment":
                pts = list(f.get("points") or ())
                pending.append(PendingConstruction(f"pend_{seq}", "op.divide_segment_ratio", lbl, {"a": pts[0], "b": pts[1]}, params={"ratio": str(f.get("value") or "1/2")}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "intersect_line_line":
                pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
                la_id, lb_id = f"ln_{pa[0]}_{pa[1]}", f"ln_{pb[0]}_{pb[1]}"
                pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa[0], "b": pa[1]}))
                pending.append(PendingConstruction(f"pend_{seq}_lb", "op.line_through_points", lb_id, {"a": pb[0], "b": pb[1]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.intersect_coplanar_lines", lbl, {"line1": la_id, "line2": lb_id}, description=str((f.get("quotes") or [""])[0])))
            elif pk == "intersect_line_plane":
                pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
                la_id = f"ln_{pa[0]}_{pa[1]}"
                pl_id = f"pl_{''.join(pb[:3])}"
                pending.append(PendingConstruction(f"pend_{seq}_la", "op.line_through_points", la_id, {"a": pa[0], "b": pa[1]}))
                pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", pl_id, {"a": pb[0], "b": pb[1], "c": pb[2]}))
                pending.append(PendingConstruction(f"pend_{seq}", "op.intersect_line_plane", lbl, {"line": la_id, "plane": pl_id}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "segment_ratio":
            if role != "question":
                layout_premises.append(f)
            pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
            if len(pa) == 2 and len(pb) == 2 and pa[0] == pb[0] and pa[1] not in solid_verts:
                from fractions import Fraction

                try:
                    rv = Fraction(str(f.get("value") or ""))
                except Exception:
                    rv = Fraction(-1)
                if Fraction(0) < rv < Fraction(1):
                    seq += 1
                    pending.append(PendingConstruction(f"pend_{seq}", "op.divide_segment_ratio", pa[1], {"a": pb[0], "b": pb[1]}, params={"ratio": str(rv)}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "point_reflection":
            if role != "question":
                layout_premises.append(f)
            seq += 1
            lbl = str(f.get("at") or "")
            pt = str(f.get("point") or "")
            ctr = str((f.get("points") or [""])[0])
            pending.append(PendingConstruction(f"pend_{seq}", "op.point_reflection", lbl, {"point": pt, "center": ctr}, description=str((f.get("quotes") or [""])[0])))
        elif kind == "section":
            q_str = str((f.get("quotes") or [""])[0])
            target_pl_for_goal: Any = None
            target_pl_prov: dict[str, Any] | None = None
            if f.get("points") and len(f["points"]) >= 3:
                pts_3 = [str(x) for x in list(f["points"])[:3]]
                target_pl_for_goal = pts_3
                target_pl_prov = {"kind": "three_points", "points": sorted([_point_provenance(x) for x in pts_3], key=repr)}
            elif f.get("plane_relation") in ("parallel", "perpendicular", "parallel_two_lines"):
                rel_kind = str(f.get("plane_relation"))
                thru_pt = f.get("point") if f.get("point") else _emit_described_term({"point_kind": f["point_kind"], "points": f.get("points") or (), "point_tree": f.get("point_tree")})
                if thru_pt and rel_kind == "parallel" and len(f.get("points_b") or ()) >= 3:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="parallel", thru_pt=str(thru_pt), pa=[], pb=list(f.get("points_b") or ()), description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
                elif thru_pt and rel_kind == "perpendicular" and len(f.get("points_b") or ()) >= 2:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="perpendicular", thru_pt=str(thru_pt), pa=[], pb=list(f["points_b"])[:2], description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
                elif thru_pt and rel_kind == "parallel_two_lines" and len(f.get("points_a") or ()) >= 2 and len(f.get("points_b") or ()) >= 2:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="parallel_two_lines", thru_pt=str(thru_pt), pa=list(f["points_a"])[:2], pb=list(f["points_b"])[:2], description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
            elif isinstance(f.get("plane_constraints"), list):
                cs = list(f["plane_constraints"])
                resolved_pts: list[str] = []
                par_lines: list[list[str]] = []
                perp_lines: list[list[str]] = []
                par_planes: list[list[str]] = []
                for c in cs:
                    ck = c.get("kind")
                    if ck == "contains_points":
                        items = c.get("point_items") or c.get("points") or ()
                        for it in items:
                            r = _emit_described_term(it)
                            if r:
                                resolved_pts.append(r)
                    elif ck == "parallel_line" and len(c.get("points") or ()) >= 2:
                        par_lines.append(list(c["points"])[:2])
                    elif ck == "perpendicular_line" and len(c.get("points") or ()) >= 2:
                        perp_lines.append(list(c["points"])[:2])
                    elif ck == "parallel_plane" and len(c.get("points") or ()) >= 3:
                        par_planes.append(list(c["points"])[:3])
                if len(resolved_pts) >= 3:
                    seq += 1
                    sec_pl_id = f"pl_sec_{seq}"
                    pending.append(PendingConstruction(f"pend_{seq}_pl", "op.plane_through_three_points", sec_pl_id, {"a": resolved_pts[0], "b": resolved_pts[1], "c": resolved_pts[2]}, description=q_str))
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    target_pl_prov = {"kind": "three_points", "points": sorted([_point_provenance(x) for x in resolved_pts[:3]], key=repr)}
                    last_section_prov = target_pl_prov
                elif len(resolved_pts) == 1 and len(par_lines) == 2:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="parallel_two_lines", thru_pt=resolved_pts[0], pa=par_lines[0], pb=par_lines[1], description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
                elif len(resolved_pts) == 2 and len(par_lines) == 1:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="parallel_two_lines", thru_pt=resolved_pts[0], pa=resolved_pts[:2], pb=par_lines[0], description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
                elif len(resolved_pts) >= 1 and len(perp_lines) == 1:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="perpendicular", thru_pt=resolved_pts[0], pa=[], pb=perp_lines[0], description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
                elif len(resolved_pts) >= 1 and len(par_planes) == 1:
                    sec_pl_id, target_pl_prov = _emit_or_reuse_derived_plane(rel_kind="parallel", thru_pt=resolved_pts[0], pa=[], pb=par_planes[0], description=q_str)
                    target_pl_for_goal = sec_pl_id
                    last_section_plane_id = sec_pl_id
                    last_section_prov = target_pl_prov
            if role == "question" and target_pl_for_goal is not None:
                if not any(isinstance(c, dict) and c.get("fn") == "ask_section_area" for c in ask_calls):
                    sec_ops: dict[str, Any] = {"plane": target_pl_for_goal, "solid": solid_spec["solid_name"]}
                    if target_pl_prov is not None:
                        sec_ops["plane_provenance"] = target_pl_prov
                    goal_specs.append(GoalSpec("construct_section", sec_ops, goal_lu))
        elif kind == "intersection_line" and role == "question":
            pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
            if len(pa) >= 3 and len(pb) >= 3:
                goal_specs.append(GoalSpec("construct_intersection_line", {"plane1": pa, "plane2": pb}, goal_lu))
        elif kind == "common_perpendicular" and role == "question":
            pa, pb = list(f.get("points_a") or ()), list(f.get("points_b") or ())
            if len(pa) >= 2 and len(pb) >= 2:
                goal_specs.append(GoalSpec("distance_skew_lines", {"line1": pa[:2], "line2": pb[:2], "construction_only": True}, goal_lu))

    if not goal_specs and primary_is_curved and curved_section_info and not ask_calls:
        for sec_id, sinfo in curved_section_info.items():
            if sinfo.get("is_axial_solid"):
                goal_specs.append(
                    GoalSpec(
                        "construct_curved_section",
                        {
                            "curved_solid": "csolid_main",
                            "plane": sinfo["plane_id"],
                            "section_id": sec_id,
                            "section_kind": sinfo["kind"],
                        },
                        goal_lu,
                    )
                )
            else:
                goal_specs.append(
                    GoalSpec(
                        "construct_sphere_plane_circle",
                        {
                            "sphere": "sph_main",
                            "plane": sinfo["plane_id"],
                            "section_id": sec_id,
                            "section_kind": sinfo["kind"],
                        },
                        goal_lu,
                    )
                )

    if not goal_specs and not ask_calls:
        # F1 (`BLK-P12-SS2-MIDPOINT-MISSING-GOAL`): map explicit pure-construction point/segment targets from
        # `highlight_geometry` simulation goals or `role == "question"` point/projection facts to frozen `construct_point`
        # GoalSpecs. Never invent goals from bare `construct_object` alone (preserves honest `MISSING_GOAL`).
        pending_point_lbls = {
            p.output_label
            for p in pending
            if p.output_label
            and p.operator_id
            not in (
                "op.line_through_points",
                "op.plane_through_three_points",
                "op.plane_through_point_parallel_plane",
                "op.plane_through_point_perp_line",
                "op.plane_through_point_parallel_two_lines",
            )
        }
        known_target_pts = solid_verts | pending_point_lbls
        target_pt_labels: list[str] = []
        raw_sim_goals = (
            raw_facts_payload.get("simulation_goals")
            if isinstance(raw_facts_payload, dict)
            else getattr(raw_facts_payload, "simulation_goals", None)
        ) or ()
        for sg in raw_sim_goals:
            sg_kind = sg.get("kind") if isinstance(sg, dict) else getattr(sg, "kind", None)
            if sg_kind != "highlight_geometry":
                continue
            refs = (sg.get("target_refs") if isinstance(sg, dict) else getattr(sg, "target_refs", None)) or ()
            hl_pts = [str(r) for r in refs if isinstance(r, str) and r in known_target_pts]
            for r in hl_pts:
                if r not in target_pt_labels:
                    target_pt_labels.append(r)
            q_sg = str((sg.get("quote") if isinstance(sg, dict) else getattr(sg, "quote", None)) or "")
            if len(hl_pts) == 2 and any(tok in q_sg.lower() for tok in ("đoạn", "doan")):
                seq += 1
                pending.append(
                    PendingConstruction(
                        f"pend_{seq}_seg",
                        "op.connect_segment",
                        f"seg_{hl_pts[0]}_{hl_pts[1]}",
                        {"a": hl_pts[0], "b": hl_pts[1]},
                        description=q_sg or f"Nối đoạn thẳng {hl_pts[0]}{hl_pts[1]}",
                    )
                )
        for f_q in facts:
            if not isinstance(f_q, dict) or f_q.get("role") != "question":
                continue
            fk = f_q.get("kind")
            cand_lbl: str | None = None
            if fk == "point_def":
                cand_lbl = f_q.get("point")
            elif fk in ("projection", "point_reflection"):
                cand_lbl = f_q.get("at")
            elif fk == "segment_ratio":
                pa_q = list(f_q.get("points_a") or ())
                if len(pa_q) == 2:
                    cand_lbl = pa_q[1]
            if isinstance(cand_lbl, str) and cand_lbl in known_target_pts and cand_lbl not in target_pt_labels:
                target_pt_labels.append(cand_lbl)
        for t_lbl in target_pt_labels:
            goal_specs.append(
                GoalSpec(
                    "construct_point",
                    {"target_object_id": t_lbl, "construction_only": True},
                    goal_lu,
                )
            )

    if not goal_specs:
        return VerifiedBridgeOutcome(VERIFIED_INPUT_BRIDGE_VERSION, False, "REFUSED", "MISSING_GOAL", "No supported question fact found.", None, None, (), tuple(kh.calls))

    dedup_pending: list[PendingConstruction] = []
    seen_pend_idx: dict[tuple[Any, ...], int] = {}
    for p_item in pending:
        pk_key = (
            p_item.operator_id,
            p_item.output_label,
            tuple(sorted((str(k), repr(v)) for k, v in p_item.input_refs.items())),
            tuple(sorted((str(k), repr(v)) for k, v in p_item.params.items())),
        )
        if pk_key in seen_pend_idx:
            prev_idx = seen_pend_idx[pk_key]
            if len(p_item.description or "") > len(dedup_pending[prev_idx].description or ""):
                dedup_pending[prev_idx] = PendingConstruction(
                    dedup_pending[prev_idx].req_id,
                    dedup_pending[prev_idx].operator_id,
                    dedup_pending[prev_idx].output_label,
                    dedup_pending[prev_idx].input_refs,
                    dedup_pending[prev_idx].params,
                    description=p_item.description,
                )
        else:
            seen_pend_idx[pk_key] = len(dedup_pending)
            dedup_pending.append(p_item)

    premise_quotes = [solid_spec["quote"], *(q for lp in layout_premises for q in (lp.get("quotes") or ()) if q)]
    premise_only_text = _merge_premise_spans(source_text, premise_quotes)

    if primary_is_curved:
        solid_spec["curved_length_premises"] = curved_length_premises
        solid_spec["curved_planes"] = curved_planes
    frame = build_initial_frame(
        case_id=case_id,
        problem_text=premise_only_text,
        solid_spec=solid_spec,
        chart_premises=chart_premises,
        pending_constructions=dedup_pending,
        layout_premises=layout_premises,
        length_unit=frame_lu,
        allow_illustrative_construction=allow_illustrative_construction,
    )
    for g_idx, gs_cur in enumerate(goal_specs):
        if gs_cur.goal_kind != "dihedral_angle":
            continue
        pa_lbl = str(gs_cur.operands.get("point_a") or "")
        edge_ops = tuple(str(x) for x in (gs_cur.operands.get("edge") or ()))
        pb_lbl = str(gs_cur.operands.get("point_b") or "")
        if len(edge_ops) == 2 and _is_certified_non_obtuse_half_plane_dihedral(frame, pa_lbl, (edge_ops[0], edge_ops[1]), pb_lbl):
            # Exact theorem: on [0°, 90°] (certified by rational Gram determinant N_AB >= 0),
            # half-plane dihedral [pa, XY, pb] equals undirected angle_plane_plane((paXY), (pbXY)) identically.
            goal_specs[g_idx] = GoalSpec(
                "angle_plane_plane",
                {"plane1": list(gs_cur.operands["plane1"]), "plane2": list(gs_cur.operands["plane2"])},
                gs_cur.length_unit,
            )
    return VerifiedBridgeOutcome(
        VERIFIED_INPUT_BRIDGE_VERSION,
        True,
        "VERIFIED",
        None,
        None,
        frame,
        goal_specs[0],
        tuple(goal_specs),
        tuple(kh.calls),
        provenance=provenance_meta,
    )


def _merge_premise_spans(problem_text: str, quotes: list[str]) -> str:
    """Merge overlapping or connector-adjacent verbatim premise spans cleanly without leaking goals."""
    spans: list[tuple[int, int]] = []
    unmatched: list[str] = []
    seen_unmatched: set[str] = set()
    for q in quotes:
        if not q:
            continue
        idx = problem_text.find(q)
        if idx >= 0:
            spans.append((idx, idx + len(q)))
        elif q not in seen_unmatched:
            seen_unmatched.add(q)
            unmatched.append(q)
    if not spans:
        return ". ".join(unmatched).rstrip(". ") + "." if unmatched else "."
    spans.sort()
    merged: list[list[int]] = [list(spans[0])]
    for a, b in spans[1:]:
        prev_b = merged[-1][1]
        gap = problem_text[prev_b:a]
        if a <= prev_b or (
            len(gap) <= 6
            and not any(ch in gap for ch in ".?!")
            and gap.strip(" ,;") in ("", "và", "có", "với")
        ):
            merged[-1][1] = max(prev_b, b)
        else:
            merged.append([a, b])
    parts = [problem_text[a:b].strip(" ,;.") for a, b in merged if problem_text[a:b].strip(" ,;.")]
    return ". ".join([*parts, *unmatched]).rstrip(". ") + "."


def _split_vertex_str(s: str) -> list[str]:
    out: list[str] = []
    i = 0
    while i < len(s):
        tok = s[i]
        i += 1
        while i < len(s):
            ch = s[i]
            if ch.isdigit() or ch in ("'", "′", "’") or ("\u2080" <= ch <= "\u2089"):
                tok += ch
                i += 1
            elif ch == "_" and i + 1 < len(s) and s[i + 1].isdigit():
                tok += ch
                i += 1
            else:
                break
        out.append(tok)
    return out


def _extract_bracketed_dihedral_operands(quotes: Any) -> tuple[str, tuple[str, str], str] | None:
    """Extract oriented half-plane `[pa, XY, pb]` operands from question quotes when present."""
    for q in (quotes or ()):
        if not isinstance(q, str):
            continue
        for mb in _BRIDGE_DIHEDRAL_BRACKET_RE.finditer(unicodedata.normalize("NFC", q).replace("′", "'")):
            pa_lbl = mb.group("pa").strip()
            edge_pts = _split_vertex_str(re.sub(r"\s+", "", mb.group("edge")))
            pb_lbl = mb.group("pb").strip()
            if len(edge_pts) == 2 and len({pa_lbl, *edge_pts}) == 3 and len({pb_lbl, *edge_pts}) == 3:
                return pa_lbl, (edge_pts[0], edge_pts[1]), pb_lbl
    return None


def _is_certified_non_obtuse_half_plane_dihedral(
    frame: InitialGeometryFrame,
    pa_lbl: str,
    edge: tuple[str, str],
    pb_lbl: str,
) -> bool:
    """Return True iff exact rational Gram determinant proves `[pa, edge, pb]` is non-degenerate and lies in `[0°, 90°]`.

    Obtuse (`N_AB < 0`, `(90°, 180°]`) or pre-BFS unresolved half-plane dihedrals return False so `GoalSpec("dihedral_angle")`
    is preserved and fails closed with `UNSUPPORTED_OPERATOR` rather than silently coercing `120° -> 60°`.
    """
    if frame.error_code is not None:
        return False
    pts = dict(frame.points)
    req_lbls = (pa_lbl, edge[0], edge[1], pb_lbl)
    if not all(lbl in pts for lbl in req_lbls):
        from .operators import execute_operator

        objs: dict[str, Any] = {**frame.points, **frame.lines, **frame.segments, **frame.planes}
        for p_item in frame.pending_constructions:
            if not all(v in objs for v in p_item.input_refs.values()):
                continue
            try:
                in_objs = {k: objs[v] for k, v in p_item.input_refs.items()}
                out = execute_operator(p_item.operator_id, in_objs, dict(p_item.params), frame.chart_metric)
                outs = out.get("outputs") or {}
                if len(outs) == 1:
                    val = next(iter(outs.values()))
                    objs[p_item.output_label] = val
                    if hasattr(val, "x") and hasattr(val, "y") and hasattr(val, "z"):
                        pts[p_item.output_label] = val
            except Exception:
                break
    if not all(lbl in pts for lbl in req_lbls):
        return False
    from app.simulation.geometry import metric as M

    e_vec = pts[edge[1]] - pts[edge[0]]
    u_a = pts[pa_lbl] - pts[edge[0]]
    u_b = pts[pb_lbl] - pts[edge[0]]
    with M.using(frame.chart_metric):
        gee = M.dot(e_vec, e_vec)
        gua = M.dot(u_a, u_a)
        gub = M.dot(u_b, u_b)
        gea = M.dot(u_a, e_vec)
        geb = M.dot(u_b, e_vec)
        gab = M.dot(u_a, u_b)
    d_a = gee * gua - gea * gea
    d_b = gee * gub - geb * geb
    if gee <= 0 or d_a <= 0 or d_b <= 0:
        return False
    n_ab = gee * gab - gea * geb
    return bool(n_ab >= 0)


def _fact_to_goal(
    f: dict[str, Any],
    solid_spec: dict[str, Any],
    *,
    all_solids_by_name: dict[str, dict[str, Any]] | None = None,
    point_distance_semantics: bool = False,
    length_unit: str = "a",
) -> GoalSpec:
    qty = f.get("quantity")
    if qty == "length":
        pts = list(f.get("points") or ())
        if point_distance_semantics:
            return GoalSpec("point_distance", {"a": pts[0], "b": pts[1]}, length_unit)
        return GoalSpec("segment_length", {"a": pts[0], "b": pts[1]}, length_unit)
    if qty == "distance":
        pa = list(f.get("points_a") or ())
        pb = list(f.get("points_b") or ())
        if len(pa) == 1 and len(pb) >= 3:
            return GoalSpec("distance_point_plane", {"point": pa[0], "plane": pb}, length_unit)
        if len(pa) == 1 and len(pb) == 2:
            return GoalSpec("distance_point_line", {"point": pa[0], "line": pb[:2]}, length_unit)
        if len(pa) == 2 and len(pb) >= 3:
            return GoalSpec("distance_line_plane", {"line": pa[:2], "plane": pb}, length_unit)
        if len(pa) == 2 and len(pb) == 2:
            return GoalSpec("distance_skew_lines", {"line1": pa[:2], "line2": pb[:2]}, length_unit)
        if len(pa) >= 3 and len(pb) >= 3:
            return GoalSpec("distance_planes", {"plane1": pa, "plane2": pb}, length_unit)
    if qty == "angle":
        pa = list(f.get("points_a") or ())
        pb = list(f.get("points_b") or ())
        if len(pa) == 2 and len(pb) >= 3:
            return GoalSpec("angle_line_plane", {"line": pa[:2], "plane": pb}, length_unit)
        if len(pa) == 2 and len(pb) == 2:
            return GoalSpec("angle_lines", {"line1": pa[:2], "line2": pb[:2]}, length_unit)
        if len(pa) >= 3 and len(pb) >= 3:
            dh_ops = _extract_bracketed_dihedral_operands(f.get("quotes") or ())
            if dh_ops is not None:
                pa_dh, edge_dh, pb_dh = dh_ops
                return GoalSpec(
                    "dihedral_angle",
                    {
                        "point_a": pa_dh,
                        "edge": [edge_dh[0], edge_dh[1]],
                        "point_b": pb_dh,
                        "plane1": pa,
                        "plane2": pb,
                        "reason": (
                            f"Half-plane dihedral [{pa_dh}, {edge_dh[0]}{edge_dh[1]}, {pb_dh}] in (90°, 180°] "
                            "cannot be coerced to [0°, 90°] angle_plane_plane; signed dihedral_angle goal is outside frozen ALL_GOAL_KINDS."
                        ),
                    },
                    length_unit,
                )
            return GoalSpec("angle_plane_plane", {"plane1": pa, "plane2": pb}, length_unit)
    if qty == "area":
        if f.get("points"):
            pts = list(f["points"])
            if f.get("solid") or any(w in " ".join(f.get("quotes") or ()).lower() for w in ("thiết diện", "cắt")):
                return GoalSpec("section_area", {"plane": pts}, length_unit)
            return GoalSpec("polygon_area", {"points": pts}, length_unit)
        if f.get("plane_relation") == "parallel" and f.get("point") and f.get("points_b"):
            base_pl = f"day_{''.join(solid_spec.get('base_vertices') or f['points_b'])}"
            return GoalSpec("section_area", {"plane": base_pl}, length_unit)
    if qty == "volume":
        target_spec = (all_solids_by_name or {}).get(str(f.get("solid") or "")) or solid_spec
        apex = target_spec.get("apex")
        base = target_spec.get("base_vertices") or ()
        top = target_spec.get("top_vertices") or ()
        if apex and len(base) >= 3:
            return GoalSpec("solid_volume", {"apex": apex, "base": list(base)}, length_unit)
        if len(base) >= 3 and len(top) == len(base):
            return GoalSpec("solid_volume", {"base": list(base), "top_vertices": list(top)}, length_unit)
    return GoalSpec("unsupported_goal", {"reason": f"Unsupported question fact {qty!r}"}, length_unit)
