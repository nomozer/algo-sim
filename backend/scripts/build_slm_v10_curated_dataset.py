# -*- coding: utf-8 -*-
"""Curated V10 Dataset Builder, Leakage Gate & Verified Corrective Audit.

Responsibilities:
1. Audits read-only `datasets_v9` (preserving historical SHA-256 unchanged).
2. Builds a global exact-text + structural-skeleton exclusion index across all
   holdout / acceptance / unseen evaluation suites (never inspecting or tuning
   on holdouts).
3. Deduplicates and re-verifies clean `datasets_v9` examples under P2-S `v4`
   normalization, `compact_tuple_v10` <-> `v9_dict` bijection, clause-level
   lowering (`V9_CLOSURE_MODE`), Source Gate, and offline Exact Kernel execution.
4. Mines genuine `OBSERVED_MODEL_FAILURE` corrective experiences exclusively
   from unlocked development pools where fast parser or baseline AxoV9 B3 fails,
   validating every record under the 12-field Model 1 Phase 2 contract.
5. Synthesizes `VERIFIED_SYNTHETIC_AUGMENTATION` hard generalization families
   (cube >=30 total & >=12 in val_v10, 7-11 clause multi-goal problems, vertex/
   clause invariance pairs, entailed/redundant phrasing, and realistic negative
   refusals), plus verifies >=5 intentionally broken candidates are rejected into
   `QUARANTINED_UNVERIFIED` (`unverified_promoted == 0`).
6. Performs skeleton-grouped train/val splitting into `<LOCALAPPDATA>/axo-slm/training/datasets_v10`
   and writes `MODEL1_DATASET_AND_LEARNING_REPORT.json`.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_input, resolve_script_out_dir  # noqa: E402

import collections
import dataclasses
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import re
import shutil
import sys
import tempfile
import unicodedata
from typing import Any, Mapping, Sequence

# Offline, non-Gemini defaults before app imports
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    _build_compact_tuple_v10_messages,
    build_compact_clause_context,
    dict_v9_to_compact_tuple_v10,
    expand_compact_tuple_v10_to_v9_dict,
    run_local_slm_extraction,
    validate_and_lower_compact_clause,
)
from app.ai.hybrid_offline import hybrid_offline_policy, run_hybrid_offline  # noqa: E402
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
from evaluate_model1_semantic_scoring import check_raw_source_gate  # noqa: E402
import verified_corrective_lifecycle as VCL  # noqa: E402


RUN_DIR = resolve_script_out_dir(f"model1-generalization-corrective-runtime-optimization", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
REPORT_PATH = RUN_DIR / "MODEL1_DATASET_AND_LEARNING_REPORT.json"
FRESH_HOLDOUT_LOCK_PATH = resolve_script_input(f"model1-generalization-corrective-runtime-optimization", "inputs/model1_fresh_generalization_holdout.lock.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input

_CACHE_DIR = LSR.resolve_local_slm_cache_dir()
AXO_SLM_HOME = _CACHE_DIR if (_CACHE_DIR / "training").exists() or _CACHE_DIR.name == "axo-slm" else _CACHE_DIR.parent
V9_DIR = AXO_SLM_HOME / "training/datasets_v9"
V10_DIR = AXO_SLM_HOME / "training/datasets_v10"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def redact_path(p: str | Path) -> str:
    s = str(p).replace("\\", "/")
    home_s = str(AXO_SLM_HOME).replace("\\", "/")
    repo_s = str(REPO_ROOT).replace("\\", "/")
    if s.lower().startswith(home_s.lower()):
        return "<LOCALAPPDATA>/axo-slm" + s[len(home_s):]
    if s.lower().startswith(repo_s.lower()):
        return "<REPO_ROOT>" + s[len(repo_s):]
    return s


_SUFFIX_NOISE_RE = re.compile(
    r"\s*\((?:mã\s+tham\s+chiếu\s*#?\d+|biến\s+thể\s*#?\d+)\)\s*$",
    re.IGNORECASE,
)
_PT_TOKEN_RE = re.compile(r"\b(?:[A-Z][0-9']*'*){1,4}(?:\.(?:[A-Z][0-9']*'*){3,4})?\b")
_NUM_TOKEN_RE = re.compile(r"(?<![A-Za-zÀ-ỹ])\d+(?:[.,/]\d+)?(?:√\d+|a√?\d*|√\d*a)?|\ba√\d+|\b\d*a\b")


def strip_variant_suffix(text: str) -> str:
    s = unicodedata.normalize("NFC", str(text or "")).strip()
    while True:
        nxt = _SUFFIX_NOISE_RE.sub("", s).strip()
        if nxt == s:
            break
        s = nxt
    return s


def norm_exact_text(text: str) -> str:
    s = strip_variant_suffix(text).lower()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([.,;:?!()])\s*", r"\1", s)
    return s.strip()


def skeleton_key(text: str) -> str:
    s = strip_variant_suffix(text)
    s = _PT_TOKEN_RE.sub("<V>", s)
    s = _NUM_TOKEN_RE.sub("<Q>", s)
    s = s.lower()
    s = re.sub(r"\s+", " ", s)
    s = re.sub(r"\s*([.,;:?!()])\s*", r"\1", s)
    return s.strip()


def _extract_texts_from_json_obj(obj: Any, *, prefix: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        txt = None
        for k in ("problem_text", "source_text", "text", "prompt", "input_text", "canonical_text"):
            v = obj.get(k)
            if isinstance(v, str) and len(v.strip()) >= 12:
                txt = v.strip()
                break
        if txt is None and isinstance(obj.get("payload"), dict):
            pt = obj["payload"].get("problem_text")
            if isinstance(pt, str) and len(pt.strip()) >= 12:
                txt = pt.strip()
        cid = str(obj.get("id") or obj.get("case_id") or obj.get("sample_id") or prefix or f"row_{len(out)}")
        if txt:
            out.append((cid, txt))
        for k, v in obj.items():
            if isinstance(v, (dict, list)) and k not in ("gold", "payload", "expected", "oracle", "stress_payloads"):
                out.extend(_extract_texts_from_json_obj(v, prefix=f"{prefix}.{k}" if prefix else k))
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            out.extend(_extract_texts_from_json_obj(item, prefix=f"{prefix}[{idx}]"))
    return out


HOLDOUT_MANIFEST_PATHS: tuple[str, ...] = (
    "docs/evaluation/geometry/runs/local-native-default-adoption/LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json",
    "docs/evaluation/geometry/runs/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json",
    "docs/evaluation/geometry/runs/local-first-cutover-acceptance/inputs/prospective_manifest.json",
    "docs/evaluation/geometry/runs/local-first-cutover-acceptance/inputs/postfix_confirmation_manifest.json",
    "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_24_MODEL1_CASES.json",
    "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json",
    "docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/SLM_V9_UNSEEN_MANIFEST.json",
    "docs/evaluation/geometry/runs/model1-intelligence-learning-runtime-optimization/inputs/model1_gen_invariance_holdout.json",
    "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json",
    "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/inputs/ip3_manifest.json",
    "docs/evaluation/geometry/runs/production-runtime-default-cutover/inputs/ip3_gold_typed_facts_41.json",
    "docs/evaluation/geometry/runs/deterministic-geometry-language-closure-slm-finetuning/SLM_V7_HOLDOUT_MANIFEST.json",
    "docs/evaluation/geometry/runs/specialized-geometry-extraction-slm-optimization/SLM_NEW_HOLDOUT_MANIFEST.json",
    "docs/evaluation/geometry/runs/independent-validation-local-ai-production-readiness/PERMISSIBLE_UNSEEN_CORPUS_MANIFEST.json",
    "docs/evaluation/geometry/runs/slm-local-geometry-understanding/independent_slm_holdout_manifest.json",
    "docs/evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/frozen_unseen_vmmu20_manifest.json",
    "docs/evaluation/geometry/runs/production-runtime-default-cutover/TARGETED_LIVE_ACCEPTANCE_MANIFEST.json",
    "docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/LIVE_SIMULATION_ACCEPTANCE_MANIFEST.json",
    "docs/evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/INDEPENDENT_CONSTRUCTION_HOLDOUT_MANIFEST.json",
    "docs/evaluation/geometry/holdout/cases.json",
    "docs/evaluation/geometry/holdout/pool.json",
    "docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-section-holdout-wave2/inputs/holdout-wave2.json",
    "docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/inputs/holdout-wave3.json",
    "docs/evaluation/geometry/runs/goal-directed-function-composition/corpus-holdout.json",
    "docs/evaluation/geometry/runs/axo-final-educational-viewer-readiness/wording-holdout.json",
    "docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/unseen/authored.json",
    "docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/unseen/cases.json",
)


def collect_holdout_exclusion_index() -> tuple[dict[str, list[tuple[str, str]]], dict[str, str], dict[str, str]]:
    """Loads all known holdout/eval suites into exact + skeleton exclusion maps."""
    texts_by_suite: dict[str, list[tuple[str, str]]] = {}
    exact_map: dict[str, str] = {}
    skel_map: dict[str, str] = {}

    extra_glob_paths: list[Path] = []
    for base_name in ("local-model1-recovery-offline-vision", "semantic-grounding-slm-recovery", "grounded-geometry-language-recovery", "model1-final-text-acceptance"):
        d = REPO_ROOT / "docs/evaluation/geometry/runs" / base_name
        if d.exists():
            extra_glob_paths.extend(sorted(d.rglob("*MANIFEST*.json")))

    seen_files: set[Path] = set()
    all_paths: list[tuple[str, Path]] = []
    for rel in HOLDOUT_MANIFEST_PATHS:
        p = REPO_ROOT / rel
        if p.exists() and p.resolve() not in seen_files:
            seen_files.add(p.resolve())
            all_paths.append((rel, p))
    for p in extra_glob_paths:
        if p.resolve() not in seen_files:
            seen_files.add(p.resolve())
            all_paths.append((p.relative_to(REPO_ROOT).as_posix(), p))

    for label, p in all_paths:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        pairs = _extract_texts_from_json_obj(data)
        if not pairs:
            continue
        texts_by_suite[label] = pairs
        for cid, txt in pairs:
            ek = _sha256_text(norm_exact_text(txt))
            sk = _sha256_text(skeleton_key(txt))
            exact_map.setdefault(ek, f"{label}:{cid}")
            skel_map.setdefault(sk, f"{label}:{cid}")

    # Also add raw unseen 150 texts from script if present
    try:
        from build_and_evaluate_slm_v9_unseen import _build_unseen_150_raw  # type: ignore

        raw_150 = _build_unseen_150_raw()
        pairs_150 = [(str(item.get("id") or f"u150_{i}"), str(item.get("problem_text") or item.get("text") or "")) for i, item in enumerate(raw_150) if (item.get("problem_text") or item.get("text"))]
        texts_by_suite["SLM_V9_UNSEEN_150_RAW"] = pairs_150
        for cid, txt in pairs_150:
            exact_map.setdefault(_sha256_text(norm_exact_text(txt)), f"SLM_V9_UNSEEN_150_RAW:{cid}")
            skel_map.setdefault(_sha256_text(skeleton_key(txt)), f"SLM_V9_UNSEEN_150_RAW:{cid}")
    except Exception:
        pass

    return texts_by_suite, exact_map, skel_map


def is_excluded_by_holdouts(text: str, exact_map: Mapping[str, str], skel_map: Mapping[str, str]) -> str | None:
    ek = _sha256_text(norm_exact_text(text))
    if ek in exact_map:
        return f"EXACT:{exact_map[ek]}"
    sk = _sha256_text(skeleton_key(text))
    if sk in skel_map:
        return f"SKELETON:{skel_map[sk]}"
    return None


def _find_best_clause_id(ctx: Any, quote: str | None, fallback_tokens: Sequence[str] = ()) -> int:
    q_norm = re.sub(r"\s+", " ", str(quote or "").strip().lower())
    if q_norm:
        for cl in ctx.clauses:
            c_norm = re.sub(r"\s+", " ", cl.text.strip().lower())
            if q_norm in c_norm or c_norm in q_norm:
                return int(cl.clause_id)
        # Token overlap fallback
        q_words = {w for w in re.findall(r"[a-zA-ZÀ-ỹ0-9'√]+", q_norm) if len(w) >= 2}
        if q_words:
            best_c = 0
            best_score = -1
            for cl in ctx.clauses:
                c_words = set(re.findall(r"[a-zA-ZÀ-ỹ0-9'√]+", cl.text.lower()))
                overlap = len(q_words & c_words)
                if overlap > best_score:
                    best_score = overlap
                    best_c = int(cl.clause_id)
            if best_score >= 2:
                return best_c
    toks = [str(t).upper() for t in fallback_tokens if str(t).strip()]
    if toks:
        for cl in ctx.clauses:
            cu = cl.text.upper()
            if all(t in cu for t in toks[:2]):
                return int(cl.clause_id)
    return 0


def _clean_pts(val: Any) -> str:
    if isinstance(val, (list, tuple)):
        return "".join(str(x).strip() for x in val)
    return str(val or "").strip()


def typed_facts_to_v9_dict(payload: Mapping[str, Any], ctx: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Converts a TypedFactNext/2 payload into canonical v9_dict for offline verification."""
    solids = list(payload.get("solids") or [])
    if len(solids) != 1:
        return None, "MULTI_OR_NO_SOLID"
    sol = solids[0]
    stype_map = {
        "pyramid": "pyr",
        "regular_pyramid": "pyr",
        "tetrahedron": "pyr",
        "regular_tetrahedron": "pyr",
        "prism": "pri",
        "right_prism": "pri",
        "regular_prism": "pri",
        "cube": "cube",
        "box": "box",
        "rectangular_box": "box",
    }
    st_raw = str(sol.get("solid_type") or "").strip().lower()
    st_code = stype_map.get(st_raw)
    if st_code is None:
        return None, f"UNSUPPORTED_SOLID_TYPE:{st_raw}"
    notation = str(sol.get("notation") or "").strip()
    if not notation:
        return None, "MISSING_SOLID_NOTATION"
    s_cid = _find_best_clause_id(ctx, sol.get("quote"), [notation])
    s_quote = str(sol.get("quote") or "").lower()
    reg_bit = 1 if (
        st_raw in ("regular_pyramid", "regular_tetrahedron", "regular_prism", "cube", "box", "rectangular_box")
        or ("đều" in s_quote)
        or ("lập phương" in s_quote)
        or ("hộp chữ nhật" in s_quote)
    ) else 0

    rels: list[dict[str, Any]] = []
    for pr in payload.get("premises") or []:
        if not isinstance(pr, dict):
            return None, "INVALID_PREMISE"
        kind = str(pr.get("kind") or "").strip().lower()
        args = dict(pr.get("args") or {})
        cid = _find_best_clause_id(ctx, pr.get("quote"))

        # Structural redundant markers encoded inside solid s[] bit
        if kind in ("right_prism", "box", "regular_pyramid"):
            continue
        if kind in ("square", "regular_polygon", "equilateral_triangle", "base_is_square", "base_is_equilateral_triangle"):
            item = {"c": cid, "p": "reg_poly", "a": _clean_pts(args.get("vertices") or args.get("base") or args.get("polygon"))}
            if args.get("side") or args.get("value"):
                item["q"] = str(args.get("side") or args.get("value")).strip()
            rels.append(item)
        elif kind in ("rectangle", "base_is_rectangle", "parallelogram", "rhombus", "trapezoid", "isosceles_trapezoid"):
            pcode = {
                "rectangle": "rect",
                "base_is_rectangle": "rect",
                "parallelogram": "para",
                "rhombus": "rhom",
                "trapezoid": "trap",
                "isosceles_trapezoid": "iso_trap",
            }[kind]
            verts = _clean_pts(args.get("vertices") or args.get("base") or args.get("polygon"))
            item = {"c": cid, "p": pcode, "a": verts}
            v_list = re.findall(r"[A-Z][0-9']*'*", verts)
            if pcode == "rect" and len(v_list) >= 4:
                if args.get("ab"):
                    rels.append({"c": cid, "p": "len", "a": v_list[0] + v_list[1], "q": str(args["ab"]).strip()})
                if args.get("bc"):
                    rels.append({"c": cid, "p": "len", "a": v_list[1] + v_list[2], "q": str(args["bc"]).strip()})
            if args.get("side"):
                item["q"] = str(args["side"]).strip()
            if pcode == "iso_trap" and args.get("longer_base"):
                item["b"] = _clean_pts(args["longer_base"])
            rels.append(item)
        elif kind in ("right_triangle", "isosceles_right_triangle", "isosceles_triangle"):
            pcode = {
                "right_triangle": "right_tri",
                "isosceles_right_triangle": "right_iso_tri",
                "isosceles_triangle": "iso_tri",
            }[kind]
            pt = str(args.get("right_vertex") or args.get("apex_vertex") or "").strip()
            verts = _clean_pts(args.get("vertices"))
            if not pt:
                return None, f"MISSING_VERTEX_IN:{kind}"
            item = {"c": cid, "p": pcode, "a": verts, "pt": pt}
            if args.get("leg"):
                item["q"] = str(args["leg"]).strip()
            rels.append(item)
        elif kind == "right_angle":
            vtx = str(args.get("vertex") or "").strip()
            raw_rays = list(args.get("rays") or [])
            end_pts: list[str] = []
            for r in raw_rays:
                rtoks = re.findall(r"[A-Z][0-9']*'*", _clean_pts(r))
                other = [t for t in rtoks if t != vtx]
                if len(rtoks) == 1 and rtoks[0] != vtx:
                    end_pts.append(rtoks[0])
                elif len(other) == 1:
                    end_pts.append(other[0])
            if not vtx or len(end_pts) != 2 or end_pts[0] == end_pts[1]:
                return None, "UNSUPPORTED_RIGHT_ANGLE_ARGS"
            # Infer triangle or perp_ll in clause context
            cl_txt = ctx.clauses[cid].text.lower() if 0 <= cid < len(ctx.clauses) else ""
            if "tam giác" in cl_txt or "đáy" in cl_txt:
                rels.append({"c": cid, "p": "right_tri", "a": end_pts[0] + vtx + end_pts[1], "pt": vtx})
            else:
                rels.append({"c": cid, "p": "perp_ll", "a": vtx + end_pts[0], "b": vtx + end_pts[1]})
        elif kind == "segment_length":
            seg = _clean_pts(args.get("segment"))
            val = str(args.get("value") or "").strip()
            if not seg or not val:
                return None, "EMPTY_SEG_LEN"
            rels.append({"c": cid, "p": "len", "a": seg, "q": val})
        elif kind == "equal_length":
            sa = _clean_pts(args.get("segment_a"))
            sb = _clean_pts(args.get("segment_b"))
            rels.append({"c": cid, "p": "eq_len", "a": sa, "b": sb})
        elif kind == "perpendicular_line_plane":
            rels.append({"c": cid, "p": "perp_lp", "a": _clean_pts(args.get("line")), "b": _clean_pts(args.get("plane"))})
        elif kind == "perpendicular_line_line":
            rels.append({"c": cid, "p": "perp_ll", "a": _clean_pts(args.get("line1") or args.get("line_a")), "b": _clean_pts(args.get("line2") or args.get("line_b"))})
        elif kind == "face_perpendicular_base":
            rels.append({"c": cid, "p": "face_perp", "a": _clean_pts(args.get("face")), "b": _clean_pts(args.get("base"))})
        elif kind == "midpoint":
            rels.append({"c": cid, "p": "mid", "pt": str(args.get("point") or "").strip(), "a": _clean_pts(args.get("segment"))})
        elif kind == "centroid":
            rels.append({"c": cid, "p": "cent", "pt": str(args.get("point") or "").strip(), "a": _clean_pts(args.get("triangle"))})
        elif kind == "orthogonal_projection":
            pt = str(args.get("point") or "").strip()
            src = str(args.get("source") or "").strip()
            onto = _clean_pts(args.get("plane") or args.get("line"))
            if not pt or not src or not onto:
                return None, "EMPTY_PROJ_ARGS"
            rels.append({"c": cid, "p": "proj", "pt": pt, "a": src, "b": onto})
        elif kind in ("segment_ratio", "divide_segment"):
            rels.append({"c": cid, "p": "div", "pt": str(args.get("point") or "").strip(), "a": _clean_pts(args.get("segment")), "q": str(args.get("ratio") or "").strip()})
        elif kind in ("line_plane_angle", "plane_plane_angle"):
            pcode = "ang_lp" if kind == "line_plane_angle" else "ang_pp"
            a_key = "line" if kind == "line_plane_angle" else "plane1"
            b_key = "plane" if kind == "line_plane_angle" else "plane2"
            rels.append({"c": cid, "p": pcode, "a": _clean_pts(args.get(a_key)), "b": _clean_pts(args.get(b_key)), "q": str(args.get("value") or args.get("angle") or "").strip()})
        elif kind == "angle_at_vertex":
            rels.append({"c": cid, "p": "ang_vtx", "a": _clean_pts(args.get("vertices")), "pt": str(args.get("vertex") or "").strip(), "q": str(args.get("value") or "").strip()})
        else:
            return None, f"UNSUPPORTED_PREMISE_KIND:{kind}"

    goals: list[dict[str, Any]] = []
    for gl in payload.get("math_goals") or []:
        if not isinstance(gl, dict):
            return None, "INVALID_GOAL"
        gtype = str(gl.get("goal_type") or "").strip().lower()
        tgt = dict(gl.get("target") or {})
        cid = _find_best_clause_id(ctx, gl.get("quote"))
        if gtype == "volume":
            goals.append({"c": cid, "t": "vol", "tgt": notation})
        elif gtype == "distance":
            if "point" in tgt and "plane" in tgt:
                goals.append({"c": cid, "t": "dist_pt_plane", "a": str(tgt["point"]).strip(), "b": _clean_pts(tgt["plane"])})
            elif "point" in tgt and "line" in tgt:
                goals.append({"c": cid, "t": "dist_pt_line", "a": str(tgt["point"]).strip(), "b": _clean_pts(tgt["line"])})
            elif "line1" in tgt and "line2" in tgt:
                goals.append({"c": cid, "t": "dist_line_line", "a": _clean_pts(tgt["line1"]), "b": _clean_pts(tgt["line2"])})
            else:
                return None, f"UNSUPPORTED_DIST_TARGET:{list(tgt.keys())}"
        elif gtype in ("line_plane_angle", "angle_line_plane"):
            goals.append({"c": cid, "t": "ang_lp", "a": _clean_pts(tgt.get("line")), "b": _clean_pts(tgt.get("plane"))})
        elif gtype in ("plane_plane_angle", "angle_plane_plane"):
            goals.append({"c": cid, "t": "ang_pp", "a": _clean_pts(tgt.get("plane1")), "b": _clean_pts(tgt.get("plane2"))})
        elif gtype in ("line_line_angle", "angle_line_line"):
            goals.append({"c": cid, "t": "ang_ll", "a": _clean_pts(tgt.get("line1")), "b": _clean_pts(tgt.get("line2"))})
        elif gtype in ("segment_length", "length"):
            goals.append({"c": cid, "t": "len", "a": _clean_pts(tgt.get("segment"))})
        elif gtype in ("face_area", "area"):
            goals.append({"c": cid, "t": "area", "a": _clean_pts(tgt.get("polygon") or tgt.get("face"))})
        else:
            return None, f"UNSUPPORTED_GOAL_TYPE:{gtype}"

    if not goals:
        return None, "NO_MATH_GOALS"

    return {
        "s": [s_cid, st_code, notation, reg_bit],
        "r": rels,
        "g": goals,
        "u": [],
    }, None


def _build_training_row(
    *,
    sample_id: str,
    split: str,
    dataset_source: str,
    problem_family_id: str,
    source_text: str,
    canonical_text: str,
    positive_label: bool,
    ambiguity_status: str,
    v9_ir: dict[str, Any],
    answers: dict[str, Any],
    experience_record: dict[str, Any] | None = None,
    split_group_id: str | None = None,
    provenance_tag: str | None = None,
) -> dict[str, Any]:
    ctx = build_compact_clause_context(canonical_text)
    tuple_ir = dict_v9_to_compact_tuple_v10(v9_ir)
    # Bijection sanity check
    rt_v9 = expand_compact_tuple_v10_to_v9_dict(tuple_ir)
    if dict_v9_to_compact_tuple_v10(rt_v9) != tuple_ir:
        raise ValueError(f"Tuple round-trip mismatch on {sample_id}")
    tuple_json_str = json.dumps(tuple_ir, ensure_ascii=False, separators=(",", ":"))
    msgs = _build_compact_tuple_v10_messages(ctx, include_sim_carrier=bool(experience_record and (experience_record.get("gold_typed_facts") or {}).get("simulation_goals")))
    # Actually match standard V9 sim carrier rule: omit sim field unless needed -> keep default False
    msgs = _build_compact_tuple_v10_messages(ctx, include_sim_carrier=False)
    msgs.append({"role": "assistant", "content": tuple_json_str})
    parse_res = parse_geometry_problem_locally(canonical_text)
    return {
        "sample_id": sample_id,
        "split": split,
        "dataset_source": dataset_source,
        "provenance_tag": provenance_tag or dataset_source,
        "problem_family_id": problem_family_id,
        "split_group_id": split_group_id or f"grp_{_sha256_text(skeleton_key(source_text))[:20]}",
        "kind": "positive" if positive_label else "negative",
        "positive_label": bool(positive_label),
        "ambiguity_status": ambiguity_status,
        "wire_format": "compact_tuple_v10",
        "source_text": source_text,
        "canonical_text": canonical_text,
        "local_parser_status_after_norm": str(getattr(parse_res, "status", "UNKNOWN")),
        "gold_compact_output": v9_ir,
        "gold_compact_tuple_v10": tuple_ir,
        "gold_compact_json_str": tuple_json_str,
        "verified_kernel_answers": answers,
        "clause_count": len(ctx.clauses),
        "corrective_experience_id": experience_record.get("experience_id") if experience_record else None,
        "messages": msgs,
    }


def verify_and_promote_record(
    *,
    raw_text: str,
    v9_ir: dict[str, Any],
    provenance_tag: str,
    failure_stage_recovered: str,
    is_negative_refusal: bool = False,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None, str | None]:
    """Runs v4 normalization, tuple bijection, lowering, Source Gate, and Exact Kernel."""
    norm = normalize_for_slm_grounding(raw_text, normalizer_version="v4")
    norm_text = norm.canonical_text
    ctx = build_compact_clause_context(norm_text)
    cmap = [dataclasses.asdict(c) for c in ctx.clauses]

    # Validate tuple bijection
    try:
        t10 = dict_v9_to_compact_tuple_v10(v9_ir)
        v9_rt = expand_compact_tuple_v10_to_v9_dict(t10)
    except Exception as exc:
        return None, None, f"TUPLE_CONVERT_ERROR:{exc}"

    low_payload, low_diag = validate_and_lower_compact_clause(
        ctx=ctx,
        raw_slm_json=v9_rt,
        closure_mode=V9_CLOSURE_MODE,
        allow_parser_reconcile=True,
    )
    if is_negative_refusal:
        if low_payload is not None and not v9_rt.get("u"):
            return None, None, "NEG_UNEXPECTEDLY_ACCEPTED"
        # For valid negative calibration, u must be non-empty
        if not v9_rt.get("u"):
            return None, None, "NEG_MISSING_U"
        exp = VCL.build_model1_phase2_experience(
            raw_input=raw_text,
            normalized_input=norm_text,
            clause_map=cmap,
            gold_compact_ir=v9_rt,
            gold_typed_facts=None,
            provenance_tag=provenance_tag,
            failure_stage_recovered=failure_stage_recovered,
            source_gate_verdict={"passed": True, "authority": "refusal_calibration"},
            kernel_verdict={"status": "REFUSED_EXPECTED", "code": str(v9_rt["u"][0].get("k"))},
            oracle_result={"verified": True, "expected_refusal": True},
            verify_live_offline=True,
            is_negative_refusal=True,
        )
        VCL.validate_model1_phase2_experience(exp)
        if not exp.get("dataset_eligibility") or exp.get("quarantine_status") != "VERIFIED_ELIGIBLE":
            return None, exp, f"NEG_QUARANTINED:{exp.get('quarantine_status')}"
        return norm_text, exp, None

    if low_payload is None:
        return None, None, f"LOWERING_FAILED:{low_diag.get('reason_code')}"

    sg_pass, sg_reasons = check_raw_source_gate(norm_text, low_payload)
    if not sg_pass:
        return None, None, f"SOURCE_GATE_FAILED:{sg_reasons}"

    exp = VCL.build_model1_phase2_experience(
        raw_input=raw_text,
        normalized_input=norm_text,
        clause_map=cmap,
        gold_compact_ir=v9_rt,
        gold_typed_facts=low_payload,
        provenance_tag=provenance_tag,
        failure_stage_recovered=failure_stage_recovered,
        verify_live_offline=True,
        is_negative_refusal=False,
    )
    VCL.validate_model1_phase2_experience(exp)
    if not exp.get("dataset_eligibility") or exp.get("quarantine_status") != "VERIFIED_ELIGIBLE":
        return None, exp, f"QUARANTINED:{exp.get('quarantine_status')}:{exp.get('kernel_verdict')}"
    return norm_text, exp, None


def _remap_v9_clauses_if_shifted(raw_text: str, old_v9_text: str, v9_ir: dict[str, Any]) -> dict[str, Any] | None:
    """Best-effort deterministic clause-id realignment when P2-S v4 splits/merges clauses."""
    norm = normalize_for_slm_grounding(raw_text, normalizer_version="v4")
    new_ctx = build_compact_clause_context(norm.canonical_text)
    old_ctx = build_compact_clause_context(old_v9_text)
    if len(new_ctx.clauses) == len(old_ctx.clauses):
        return v9_ir

    def map_cid(old_c: int) -> int:
        if 0 <= old_c < len(old_ctx.clauses):
            o_txt = old_ctx.clauses[old_c].text.lower()
            o_words = set(re.findall(r"[a-zA-ZÀ-ỹ0-9'√]+", o_txt))
            best_c = min(old_c, len(new_ctx.clauses) - 1)
            best_ov = -1
            for cl in new_ctx.clauses:
                c_words = set(re.findall(r"[a-zA-ZÀ-ỹ0-9'√]+", cl.text.lower()))
                ov = len(o_words & c_words)
                if ov > best_ov:
                    best_ov = ov
                    best_c = int(cl.clause_id)
            return best_c
        return 0

    remapped = json.loads(json.dumps(v9_ir))
    if isinstance(remapped.get("s"), list) and len(remapped["s"]) == 4:
        remapped["s"][0] = map_cid(int(remapped["s"][0]))
    for bucket in ("r", "g", "u"):
        for item in remapped.get(bucket) or []:
            item["c"] = map_cid(int(item.get("c", 0)))
    return remapped


def synthesize_verified_augmentations() -> list[dict[str, Any]]:
    """Generates clean, holdout-disjoint hard synthetic generalizations with exact gold IR."""
    cands: list[dict[str, Any]] = []

    # 1. Diverse CUBE problems across varied vertices, edge phrasings, and goal combinations
    # Ensures >=32 distinct cube skeletons across diverse vertices (so >=12 end up in val_v10!)
    cube_templates: list[tuple[str, str, list[tuple[str, Any]], str, str]] = [
        # (notation, edge_clause_template, goals, edge_val, fam)
        ("ABCD.A'B'C'D'", "Cho hình lập phương {N} có cạnh bằng {Q}.", [("vol", "{N}"), ("len", "{B0}{T2}")], "2a", "CUBE_VOL_DIAG"),
        ("MNPQ.M'N'P'Q'", "Cho hình lập phương {N} với độ dài cạnh bằng {Q}.", [("dist_pt_plane", ("{B0}", "{B1}{B2}{T2}{T1}")), ("vol", "{N}")], "3", "CUBE_DIST_VOL"),
        ("EFGH.E'F'G'H'", "Cho khối lập phương {N} cạnh {Q}.", [("ang_lp", ("{B0}{T2}", "{B0}{B1}{B2}{B3}")), ("len", "{B0}{T2}")], "a√2", "CUBE_ANGLP_DIAG"),
        ("IJKL.I'J'K'L'", "Cho hình lập phương {N} có mỗi cạnh bằng {Q}.", [("dist_line_line", ("{B0}{T0}", "{B1}{T2}")), ("vol", "{N}")], "4", "CUBE_DISTLL_VOL"),
        ("PQRS.P'Q'R'S'", "Một hình lập phương {N} có cạnh {B0}{B1} = {Q}.", [("ang_ll", ("{B0}{T1}", "{B1}{T2}")), ("len", "{B0}{B2}")], "a√3", "CUBE_ANGLL_DIAG"),
        ("UVWX.U'V'W'X'", "Cho hình lập phương {N} có độ dài cạnh {Q}.", [("dist_pt_plane", ("{B0}", "{B1}{B3}{T0}")), ("ang_lp", ("{B0}{T2}", "{B0}{T0}{B1}{T1}"))], "6", "CUBE_PLANE_ANGLE"),
        ("BCDF.B'C'D'F'", "Cho khối lập phương {N} với cạnh bằng {Q}.", [("ang_pp", ("{B0}{B1}{T1}{T0}", "{B0}{B2}{T2}{T0}")), ("vol", "{N}")], "2", "CUBE_ANGPP_VOL"),
        ("GHIK.G'H'I'K'", "Cho hình lập phương {N} có các cạnh bằng {Q}.", [("len", "{B0}{T2}"), ("dist_pt_plane", ("{T0}", "{B0}{B1}{B2}{B3}"))], "5a", "CUBE_EACH_EDGE_MULTI"),
        ("KLMN.K'L'M'N'", "Cho hình lập phương {N} biết {T0}{T1} = {Q}.", [("dist_line_line", ("{B0}{B1}", "{T1}{T2}")), ("vol", "{N}")], "a", "CUBE_TOP_EDGE_DISTLL"),
        ("DEFG.D'E'F'G'", "Cho hình lập phương {N} có {B0}{T0} = {Q}.", [("ang_lp", ("{B0}{T2}", "{B0}{B1}{T1}{T0}")), ("dist_pt_plane", ("{B2}", "{B0}{B1}{T1}{T0}"))], "2√3", "CUBE_LAT_EDGE_ANGLP"),
        ("QRST.Q'R'S'T'", "Hình lập phương {N} cạnh {Q}.", [("dist_pt_line", ("{B0}", "{T0}{B1}")), ("len", "{B0}{T2}")], "3a", "CUBE_DISTPTLINE"),
        ("XYZT.X'Y'Z'T'", "Cho khối lập phương {N} độ dài mỗi cạnh bằng {Q}.", [("vol", "{N}"), ("ang_ll", ("{B0}{B2}", "{B1}{T2}")), ("dist_pt_plane", ("{B3}", "{B0}{B2}{T2}{T0}"))], "4a", "CUBE_3GOAL"),
        ("ABCD.EFGH", "Cho hình lập phương {N} có cạnh bằng {Q}.", [("len", "{B0}{T2}"), ("ang_lp", ("{B0}{T2}", "{B0}{B1}{B2}{B3}")), ("vol", "{N}")], "a", "CUBE_NO_PRIME_3GOAL"),
        ("MNPQ.RSTU", "Cho khối lập phương {N} cạnh {B0}{T0} = {Q}.", [("dist_pt_plane", ("{B1}", "{B0}{B2}{T0}")), ("dist_line_line", ("{B0}{T0}", "{B1}{B3}"))], "6a", "CUBE_NO_PRIME_DIST"),
        ("IKLM.PQRS", "Cho hình lập phương {N} với mỗi cạnh {Q}.", [("ang_pp", ("{B1}{B2}{T0}", "{B0}{B1}{B2}{B3}")), ("vol", "{N}")], "3√2", "CUBE_NO_PRIME_ANGPP"),
        ("ACEG.BDFH", "Một khối lập phương {N} có cạnh bằng {Q}.", [("dist_pt_plane", ("{T0}", "{B0}{B1}{B2}")), ("ang_ll", ("{B0}{B3}", "{T0}{T2}"))], "2a√2", "CUBE_NO_PRIME_MIX"),
    ]
    goal_phrasing = {
        "vol": lambda a: f"Tính thể tích khối lập phương {a}.",
        "len": lambda a: f"Tính độ dài đoạn {a}.",
        "dist_pt_plane": lambda a: f"Tính khoảng cách từ điểm {a[0]} đến mặt phẳng ({a[1]}).",
        "dist_pt_line": lambda a: f"Tính khoảng cách từ {a[0]} đến đường thẳng {a[1]}.",
        "dist_line_line": lambda a: f"Tính khoảng cách giữa hai đường thẳng {a[0]} và {a[1]}.",
        "ang_lp": lambda a: f"Tính góc giữa đường thẳng {a[0]} và mặt phẳng ({a[1]}).",
        "ang_ll": lambda a: f"Tính góc giữa hai đường thẳng {a[0]} và {a[1]}.",
        "ang_pp": lambda a: f"Tính góc giữa hai mặt phẳng ({a[0]}) và ({a[1]}).",
    }
    for idx, (notation, c0_tmpl, gs, qval, fam) in enumerate(cube_templates):
        for variant_k, q_override in enumerate((qval, f"{variant_k+2}a" if not qval.endswith("a") else "5")):
            base_s, top_s = notation.split(".")
            # parse vertex tokens
            toks_b = re.findall(r"[A-Z][0-9']*'*", base_s)
            toks_t = re.findall(r"[A-Z][0-9']*'*", top_s)
            fmt = {"N": notation, "Q": q_override, **{f"B{i}": toks_b[i] for i in range(4)}, **{f"T{i}": toks_t[i] for i in range(4)}}
            c0 = c0_tmpl.format(**fmt)
            g_texts: list[str] = []
            g_ir: list[dict[str, Any]] = []
            for gi, (gk, gval) in enumerate(gs):
                if isinstance(gval, str):
                    ga = gval.format(**fmt)
                    g_texts.append(goal_phrasing[gk](ga))
                    if gk == "vol":
                        g_ir.append({"c": gi + 1, "t": "vol", "tgt": ga})
                    else:
                        g_ir.append({"c": gi + 1, "t": gk, "a": ga})
                else:
                    ga = tuple(x.format(**fmt) for x in gval)
                    g_texts.append(goal_phrasing[gk](ga))
                    g_ir.append({"c": gi + 1, "t": gk, "a": ga[0], "b": ga[1]})
            raw_txt = " ".join([c0] + g_texts)
            # Cube canonical edge = AB style first edge of base
            edge_a = toks_b[0] + toks_t[0]
            if "{B0}{B1}" in c0_tmpl:
                edge_a = toks_b[0] + toks_b[1]
            elif "{T0}{T1}" in c0_tmpl:
                edge_a = toks_t[0] + toks_t[1]
            v9_ir = {"s": [0, "cube", notation, 1], "r": [{"c": 0, "p": "len", "a": edge_a, "q": q_override}], "g": g_ir, "u": []}
            cands.append({
                "id": f"syn_cube_{idx}_{variant_k}",
                "family": fam,
                "split_group_id": f"grp_syn_cube_{idx}",
                "text": raw_txt,
                "v9_ir": v9_ir,
                "positive": True,
                "stage": "ENTITY_EXTRACTION_FAILURE",
            })
            # For first variant of every 2nd template, add a vertex-renamed invariance twin in SAME split_group_id!
            if variant_k == 0 and idx % 2 == 0 and "'" in notation:
                alt_not = "UVWY.U'V'W'Y'" if idx % 4 == 0 else "HJKL.H'J'K'L'"
                ab_s, at_s = alt_not.split(".")
                atoks_b = re.findall(r"[A-Z][0-9']*'*", ab_s)
                atoks_t = re.findall(r"[A-Z][0-9']*'*", at_s)
                afmt = {"N": alt_not, "Q": q_override, **{f"B{i}": atoks_b[i] for i in range(4)}, **{f"T{i}": atoks_t[i] for i in range(4)}}
                ac0 = c0_tmpl.format(**afmt)
                ag_texts, ag_ir = [], []
                for gi, (gk, gval) in enumerate(gs):
                    if isinstance(gval, str):
                        ga = gval.format(**afmt)
                        ag_texts.append(goal_phrasing[gk](ga))
                        ag_ir.append({"c": gi + 1, "t": gk, "tgt": ga} if gk == "vol" else {"c": gi + 1, "t": gk, "a": ga})
                    else:
                        ga = tuple(x.format(**afmt) for x in gval)
                        ag_texts.append(goal_phrasing[gk](ga))
                        ag_ir.append({"c": gi + 1, "t": gk, "a": ga[0], "b": ga[1]})
                aedge = atoks_b[0] + atoks_t[0]
                if "{B0}{B1}" in c0_tmpl:
                    aedge = atoks_b[0] + atoks_b[1]
                elif "{T0}{T1}" in c0_tmpl:
                    aedge = atoks_t[0] + atoks_t[1]
                cands.append({
                    "id": f"syn_cube_{idx}_inv",
                    "family": fam + "_INV",
                    "split_group_id": f"grp_syn_cube_{idx}",
                    "text": " ".join([ac0] + ag_texts),
                    "v9_ir": {"s": [0, "cube", alt_not, 1], "r": [{"c": 0, "p": "len", "a": aedge, "q": q_override}], "g": ag_ir, "u": []},
                    "positive": True,
                    "stage": "ENTITY_EXTRACTION_FAILURE",
                })

    # 2. Long-context (7-11 clauses) multi-goal + invariance pairs + entailed-redundant phrasing
    long_specs = [
        {
            "gid": "grp_syn_long_pyr_rec",
            "id": "syn_long_pyr_rec_a",
            "fam": "LONG_MULTI_GOAL_9CL",
            "text": (
                "Cho hình chóp P.EFGH có đáy EFGH là hình chữ nhật. "
                "Biết EF = 3a và FG = 4a. "
                "Cạnh bên PE vuông góc với mặt phẳng đáy (EFGH). "
                "Độ dài PE bằng 5a. "
                "Gọi M là trung điểm của đoạn PF. "
                "Gọi N là trung điểm của cạnh PG. "
                "Tính thể tích khối chóp P.EFGH. "
                "Tính khoảng cách từ điểm E đến mặt phẳng (PGH). "
                "Tính góc giữa đường thẳng PF và mặt phẳng (EFGH)."
            ),
            "v9_ir": {
                "s": [0, "pyr", "P.EFGH", 0],
                "r": [
                    {"c": 0, "p": "rect", "a": "EFGH"},
                    {"c": 1, "p": "len", "a": "EF", "q": "3a"},
                    {"c": 1, "p": "len", "a": "FG", "q": "4a"},
                    {"c": 2, "p": "perp_lp", "a": "PE", "b": "EFGH"},
                    {"c": 3, "p": "len", "a": "PE", "q": "5a"},
                    {"c": 4, "p": "mid", "pt": "M", "a": "PF"},
                    {"c": 5, "p": "mid", "pt": "N", "a": "PG"},
                ],
                "g": [
                    {"c": 6, "t": "vol", "tgt": "P.EFGH"},
                    {"c": 7, "t": "dist_pt_plane", "a": "E", "b": "PGH"},
                    {"c": 8, "t": "ang_lp", "a": "PF", "b": "EFGH"},
                ],
                "u": [],
            },
        },
        {
            "gid": "grp_syn_long_pyr_rec",
            "id": "syn_long_pyr_rec_perm",
            "fam": "LONG_MULTI_GOAL_9CL_PERM",
            "text": (
                "Cho hình chóp Q.IJKL với IJKL là hình chữ nhật. "
                "Biết Q I vuông góc với mặt phẳng (IJKL) và QI = 5a. "
                "Có IJ = 3a và JK = 4a. "
                "Gọi R là trung điểm của QJ. "
                "Gọi T là trung điểm của QK. "
                "Tính khoảng cách từ I đến mặt phẳng (QKL). "
                "Tính góc giữa QJ và (IJKL). "
                "Tính thể tích khối chóp Q.IJKL."
            ).replace("Q I", "QI"),
            "v9_ir": {
                "s": [0, "pyr", "Q.IJKL", 0],
                "r": [
                    {"c": 0, "p": "rect", "a": "IJKL"},
                    {"c": 1, "p": "perp_lp", "a": "QI", "b": "IJKL"},
                    {"c": 1, "p": "len", "a": "QI", "q": "5a"},
                    {"c": 2, "p": "len", "a": "IJ", "q": "3a"},
                    {"c": 2, "p": "len", "a": "JK", "q": "4a"},
                    {"c": 3, "p": "mid", "pt": "R", "a": "QJ"},
                    {"c": 4, "p": "mid", "pt": "T", "a": "QK"},
                ],
                "g": [
                    {"c": 5, "t": "dist_pt_plane", "a": "I", "b": "QKL"},
                    {"c": 6, "t": "ang_lp", "a": "QJ", "b": "IJKL"},
                    {"c": 7, "t": "vol", "tgt": "Q.IJKL"},
                ],
                "u": [],
            },
        },
        {
            "gid": "grp_syn_long_pri_10cl",
            "id": "syn_long_pri_10cl",
            "fam": "LONG_MULTI_GOAL_10CL",
            "text": (
                "Cho lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác vuông tại U. "
                "Biết độ dài cạnh UV bằng 3. "
                "Cạnh UW có độ dài bằng 4. "
                "Cạnh bên UU' bằng 6. "
                "Gọi I là trung điểm của cạnh VW. "
                "Gọi K là trung điểm của đoạn UU'. "
                "Tính thể tích khối lăng trụ UVW.U'V'W'. "
                "Tính khoảng cách từ U đến mặt phẳng (VWW'V'). "
                "Tính độ dài đoạn IK. "
                "Tính góc giữa đường thẳng U'I và mặt phẳng (UVW)."
            ),
            "v9_ir": {
                "s": [0, "pri", "UVW.U'V'W'", 1],
                "r": [
                    {"c": 0, "p": "right_tri", "a": "UVW", "pt": "U"},
                    {"c": 1, "p": "len", "a": "UV", "q": "3"},
                    {"c": 2, "p": "len", "a": "UW", "q": "4"},
                    {"c": 3, "p": "len", "a": "UU'", "q": "6"},
                    {"c": 4, "p": "mid", "pt": "I", "a": "VW"},
                    {"c": 5, "p": "mid", "pt": "K", "a": "UU'"},
                ],
                "g": [
                    {"c": 6, "t": "vol", "tgt": "UVW.U'V'W'"},
                    {"c": 7, "t": "dist_pt_plane", "a": "U", "b": "VWW'V'"},
                    {"c": 8, "t": "len", "a": "IK"},
                    {"c": 9, "t": "ang_lp", "a": "U'I", "b": "UVW"},
                ],
                "u": [],
            },
        },
        {
            "gid": "grp_syn_long_tet_proj",
            "id": "syn_long_tet_proj",
            "fam": "LONG_PROJ_ENTAILED_8CL",
            "text": (
                "Cho tứ diện E.FGH có đáy FGH là tam giác đều cạnh bằng 2a. "
                "Gọi K là trung điểm của cạnh FG. "
                "Hình chiếu vuông góc của đỉnh E lên mặt phẳng (FGH) là điểm K. "
                "Góc giữa đường thẳng EH và mặt phẳng (FGH) bằng 60°. "
                "Gọi P là trung điểm của cạnh EH. "
                "Tính thể tích khối chóp E.FGH. "
                "Tính khoảng cách từ K đến mặt phẳng (EFH). "
                "Tính độ dài đoạn KP."
            ),
            "v9_ir": {
                "s": [0, "pyr", "E.FGH", 0],
                "r": [
                    {"c": 0, "p": "reg_poly", "a": "FGH", "q": "2a"},
                    {"c": 1, "p": "mid", "pt": "K", "a": "FG"},
                    {"c": 2, "p": "proj", "pt": "K", "a": "E", "b": "FGH"},
                    {"c": 3, "p": "ang_lp", "a": "EH", "b": "FGH", "q": "60°"},
                    {"c": 4, "p": "mid", "pt": "P", "a": "EH"},
                ],
                "g": [
                    {"c": 5, "t": "vol", "tgt": "E.FGH"},
                    {"c": 6, "t": "dist_pt_plane", "a": "K", "b": "EFH"},
                    {"c": 7, "t": "len", "a": "KP"},
                ],
                "u": [],
            },
        },
        {
            "gid": "grp_syn_box_7cl",
            "id": "syn_box_7cl",
            "fam": "LONG_BOX_7CL",
            "text": (
                "Cho hình hộp chữ nhật DEFG.D'E'F'G' có đáy là hình chữ nhật DEFG. "
                "Biết DE = 3a và EF = 4a. "
                "Chiều cao DD' bằng 12a. "
                "Gọi M là trung điểm của D'F'. "
                "Tính độ dài đường chéo DF'. "
                "Tính khoảng cách từ D đến mặt phẳng (EGF'). "
                "Tính thể tích khối hộp DEFG.D'E'F'G'."
            ),
            "v9_ir": {
                "s": [0, "box", "DEFG.D'E'F'G'", 1],
                "r": [
                    {"c": 0, "p": "rect", "a": "DEFG"},
                    {"c": 1, "p": "len", "a": "DE", "q": "3a"},
                    {"c": 1, "p": "len", "a": "EF", "q": "4a"},
                    {"c": 2, "p": "len", "a": "DD'", "q": "12a"},
                    {"c": 3, "p": "mid", "pt": "M", "a": "D'F'"},
                ],
                "g": [
                    {"c": 4, "t": "len", "a": "DF'"},
                    {"c": 5, "t": "dist_pt_plane", "a": "D", "b": "EGF'"},
                    {"c": 6, "t": "vol", "tgt": "DEFG.D'E'F'G'"},
                ],
                "u": [],
            },
        },
        {
            "gid": "grp_syn_regtet_phras",
            "id": "syn_regtet_phras_1",
            "fam": "REG_TET_PHRASING",
            "text": "Cho tứ diện đều M.NPQ có tất cả các cạnh bằng 2√2. Gọi I là trung điểm NP. Tính khoảng cách giữa MI và PQ.",
            "v9_ir": {
                "s": [0, "pyr", "M.NPQ", 1],
                "r": [
                    {"c": 0, "p": "reg_poly", "a": "NPQ", "q": "2√2"},
                    {"c": 0, "p": "len", "a": "MN", "q": "2√2"},
                    {"c": 1, "p": "mid", "pt": "I", "a": "NP"},
                ],
                "g": [{"c": 2, "t": "dist_line_line", "a": "MI", "b": "PQ"}],
                "u": [],
            },
        },
        {
            "gid": "grp_syn_dongthoi",
            "id": "syn_dongthoi_proj",
            "fam": "SURFACE_DONGTHOI_PROJ",
            "text": "Cho hình chóp K.LMN có đáy LMN là tam giác vuông cân tại L với LM = 2a, đồng thời hình chiếu vuông góc của đỉnh K lên mặt phẳng (LMN) là trung điểm H của cạnh MN. Biết KH = a√3. Tính góc giữa mặt phẳng (KLM) và mặt phẳng (LMN).",
            "v9_ir": {
                "s": [0, "pyr", "K.LMN", 0],
                "r": [
                    {"c": 0, "p": "right_iso_tri", "a": "LMN", "pt": "L", "q": "2a"},
                    {"c": 1, "p": "mid", "pt": "H", "a": "MN"},
                    {"c": 1, "p": "proj", "pt": "H", "a": "K", "b": "LMN"},
                    {"c": 2, "p": "len", "a": "KH", "q": "a√3"},
                ],
                "g": [{"c": 3, "t": "ang_pp", "a": "KLM", "b": "LMN"}],
                "u": [],
            },
        },
    ]
    for sp in long_specs:
        cands.append({
            "id": sp["id"],
            "family": sp["fam"],
            "split_group_id": sp["gid"],
            "text": sp["text"],
            "v9_ir": sp["v9_ir"],
            "positive": True,
            "stage": "RELATION_EXTRACTION_FAILURE",
        })

    # 3. Clean Negative Refusal Calibration (diverse kinds without boilerplate tags)
    neg_specs = [
        ("syn_neg_ambig_1", "NEG_AMBIG_ALT", "Cho hình chóp K.LMN có đáy LMN là tam giác đều cạnh 2a. Gọi I là điểm nằm trên đoạn MN và KI = a√3. Tính thể tích khối chóp K.LMN.", {"s": [0, "pyr", "K.LMN", 0], "r": [{"c": 0, "p": "reg_poly", "a": "LMN", "q": "2a"}], "g": [], "u": [{"c": 1, "k": "ambig"}]}, "GOAL_IDENTIFICATION_FAILURE"),
        ("syn_neg_miss_1", "NEG_MISSING_DIM", "Cho lăng trụ đứng UVW.U'V'W' có đáy UVW là tam giác vuông tại U với UV = 3a và UW = 4a. Tính thể tích khối lăng trụ UVW.U'V'W'.", {"s": [0, "pri", "UVW.U'V'W'", 1], "r": [{"c": 0, "p": "right_tri", "a": "UVW", "pt": "U"}, {"c": 0, "p": "len", "a": "UV", "q": "3a"}, {"c": 0, "p": "len", "a": "UW", "q": "4a"}], "g": [], "u": [{"c": 1, "k": "missing"}]}, "QUANTITY_BINDING_FAILURE"),
        ("syn_neg_contra_1", "NEG_CONTRA_DEGEN", "Cho hình chóp E.FGH có đáy FGH là tam giác vuông tại F với FG = 5, FH = 4 và GH = 3. EF vuông góc với (FGH) và EF = 6. Tính thể tích khối chóp E.FGH.", {"s": [0, "pyr", "E.FGH", 0], "r": [{"c": 0, "p": "right_tri", "a": "FGH", "pt": "F"}, {"c": 0, "p": "len", "a": "FG", "q": "5"}, {"c": 0, "p": "len", "a": "FH", "q": "4"}, {"c": 0, "p": "len", "a": "GH", "q": "3"}, {"c": 1, "p": "perp_lp", "a": "EF", "b": "FGH"}, {"c": 1, "p": "len", "a": "EF", "q": "6"}], "g": [], "u": [{"c": 0, "k": "contra"}]}, "RELATION_EXTRACTION_FAILURE"),
        ("syn_neg_unsup_1", "NEG_UNSUP_SPHERE", "Cho mặt cầu tâm O bán kính R = 3a cắt mặt phẳng (P) theo một đường tròn có bán kính r = a. Tính khoảng cách từ O đến mặt phẳng (P).", {"s": None, "r": [], "g": [], "u": [{"c": 0, "k": "unsup"}]}, "UNHANDLED_VIETNAMESE_PHRASING"),
        ("syn_neg_unsup_2", "NEG_UNSUP_CONE", "Một hình nón có đường sinh dài 5a và bán kính đáy bằng 3a. Tính diện tích xung quanh của hình nón đó.", {"s": None, "r": [], "g": [], "u": [{"c": 0, "k": "unsup"}]}, "UNHANDLED_VIETNAMESE_PHRASING"),
        ("syn_neg_ambig_2", "NEG_AMBIG_VERTEX", "Cho hình chóp P.QRST có đáy QRST là hình thoi cạnh 2a. Điểm H nằm trong mặt phẳng đáy và PH = 3a. Tính thể tích khối chóp P.QRST.", {"s": [0, "pyr", "P.QRST", 0], "r": [{"c": 0, "p": "rhom", "a": "QRST", "q": "2a"}], "g": [], "u": [{"c": 1, "k": "ambig"}]}, "RELATION_EXTRACTION_FAILURE"),
    ]
    for nid, nfam, ntxt, nir, nstage in neg_specs:
        cands.append({
            "id": nid,
            "family": nfam,
            "split_group_id": f"grp_{nid}",
            "text": ntxt,
            "v9_ir": nir,
            "positive": False,
            "stage": nstage,
        })
    return cands


def _iter_unlocked_dev_pools() -> list[tuple[str, dict[str, Any]]]:
    """Loads unlocked non-holdout dev pools ONLY."""
    pools: list[tuple[str, dict[str, Any]]] = []
    specs = [
        ("nl_dev_authored", "docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/inputs/nl_dev_authored.json", "items"),
        ("w3_f1_dev", "docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/inputs/development.json", "cases"),
        ("w3_f2_dev", "docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/inputs/development.json", "cases"),
        ("w2_sg_dev", "docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/inputs/development.json", "cases"),
        ("w2_sg_supp", "docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/inputs/supplemental.json", "cases"),
        ("w2_plan_dev", "docs/evaluation/geometry/runs/hybrid-v2-planner-generalization/inputs/development.json", "cases"),
        ("volume_dev", "docs/evaluation/geometry/runs/volume-reasoning/corpus-dev.json", "cases"),
        ("sg_hard_dev", "docs/evaluation/geometry/runs/source-gate-hardening/corpus.json", "cases"),
        ("comp_geom_dev", "docs/evaluation/geometry/runs/composite-geometry/corpus-dev.json", "cases"),
        ("goal_comp_dev", "docs/evaluation/geometry/runs/goal-directed-function-composition/corpus-dev.json", "cases"),
        ("geom_exp_dev", "docs/evaluation/geometry/runs/geometry-capability-expansion/corpus-dev.json", "cases"),
        ("repair_dev", "docs/evaluation/geometry/runs/hybrid-v2-holdout-failure-repair/new-development-corpus.json", "cases"),
    ]
    for pname, rel, list_key in specs:
        fp = REPO_ROOT / rel
        if not fp.exists():
            continue
        data = json.loads(fp.read_text(encoding="utf-8"))
        for idx, item in enumerate(data.get(list_key) or []):
            if not isinstance(item, dict):
                continue
            payload = (item.get("gold") or {}).get("payload") if isinstance(item.get("gold"), dict) else item.get("payload")
            if not isinstance(payload, dict):
                continue
            raw_txt = str(item.get("problem_text") or item.get("text") or payload.get("problem_text") or "").strip()
            if not raw_txt:
                continue
            exp_status = str(
                item.get("expected_status")
                or item.get("expected_disposition")
                or ((item.get("gold") or {}).get("expectation") or {}).get("disposition")
                or item.get("kind")
                or ""
            ).upper()
            if exp_status in ("positive", "POSITIVE", "SERVE", "SERVED", ""):
                # Only keep positive candidates with valid gold payload
                pools.append((f"{pname}:{item.get('id') or idx}", {"text": raw_txt, "payload": payload, "family": str(item.get("family") or pname)}))
    return pools


def _classify_failure_stage(text: str, gold_v9: dict[str, Any], b3_res: Any) -> str:
    if not getattr(b3_res, "is_accepted", False) or not getattr(b3_res, "typed_facts", None):
        reason = str(getattr(b3_res, "reason_code", "") or "")
        if "GOAL" in reason:
            return "GOAL_IDENTIFICATION_FAILURE"
        if "SOLID" in reason or "ENTITY" in reason:
            return "ENTITY_EXTRACTION_FAILURE"
        return "UNHANDLED_VIETNAMESE_PHRASING"
    # Check relation vs goal mismatch
    pred_tf = b3_res.typed_facts or {}
    if len(pred_tf.get("math_goals") or []) < len(gold_v9.get("g") or []):
        return "GOAL_IDENTIFICATION_FAILURE"
    if len(pred_tf.get("premises") or []) != len(gold_v9.get("r") or []):
        return "RELATION_EXTRACTION_FAILURE"
    return "QUANTITY_BINDING_FAILURE"


def run_quarantine_checks() -> list[dict[str, Any]]:
    """Explicitly tests >=5 broken/unverified candidates and asserts QUARANTINED_UNVERIFIED."""
    samples: list[tuple[str, dict[str, Any]]] = []
    valid_text = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a. SA vuông góc với (ABC) và SA = 2a. Tính thể tích khối chóp S.ABC."
    norm = normalize_for_slm_grounding(valid_text, normalizer_version="v4").canonical_text
    ctx = build_compact_clause_context(norm)
    cmap = [dataclasses.asdict(c) for c in ctx.clauses]

    # 1. verify_live_offline=False
    samples.append(("UNVERIFIED_FLAG_FALSE", VCL.build_model1_phase2_experience(
        raw_input=valid_text, normalized_input=norm, clause_map=cmap,
        gold_compact_ir={"s": [0, "pyr", "S.ABC", 0], "r": [], "g": [], "u": []},
        gold_typed_facts=None, provenance_tag="OBSERVED_MODEL_FAILURE",
        failure_stage_recovered="RELATION_EXTRACTION_FAILURE", verify_live_offline=False,
    )))
    # 2. Hallucinated relation not in source
    hal_ir = {"s": [0, "pyr", "S.ABC", 0], "r": [{"c": 0, "p": "reg_poly", "a": "ABC", "q": "a"}, {"c": 1, "p": "perp_lp", "a": "SB", "b": "ABC"}, {"c": 1, "p": "len", "a": "SB", "q": "99a"}], "g": [{"c": 2, "t": "vol", "tgt": "S.ABC"}], "u": []}
    hal_low, _ = validate_and_lower_compact_clause(ctx=ctx, raw_slm_json=hal_ir, closure_mode=V9_CLOSURE_MODE)
    samples.append(("HALLUCINATED_EDGE_SB_99A", VCL.build_model1_phase2_experience(
        raw_input=valid_text, normalized_input=norm, clause_map=cmap,
        gold_compact_ir=hal_ir, gold_typed_facts=hal_low,
        provenance_tag="OBSERVED_MODEL_FAILURE", failure_stage_recovered="MODEL_HALLUCINATION", verify_live_offline=True,
    )))
    # 3. Source Gate violated payload (fabricated length)
    bad_tf = {
        "schema_version": "typed-fact-next/2",
        "problem_text": norm,
        "length_unit": "1",
        "solids": [{"solid_id": "s0", "solid_type": "pyramid", "notation": "S.ABC", "quote": "Cho hình chóp S.ABC"}],
        "premises": [{"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "999a"}, "quote": "SA = 999a"}],
        "simulation_goals": [{"goal_id": "sim0", "kind": "construct_object", "target_solid_id": "s0", "quote": "Cho hình chóp S.ABC"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s0"}, "quote": "Tính thể tích khối chóp S.ABC"}],
    }
    samples.append(("UNGROUNDED_SOURCE_GATE_FAIL", VCL.build_model1_phase2_experience(
        raw_input=valid_text, normalized_input=norm, clause_map=cmap,
        gold_compact_ir=hal_ir, gold_typed_facts=bad_tf,
        provenance_tag="VERIFIED_SYNTHETIC_AUGMENTATION", failure_stage_recovered="QUANTITY_BINDING_FAILURE", verify_live_offline=True,
    )))
    # 4. Contradictory/underdetermined positive claiming SERVED without height
    under_txt = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a. Tính thể tích khối chóp S.ABC."
    u_norm = normalize_for_slm_grounding(under_txt, normalizer_version="v4").canonical_text
    u_ctx = build_compact_clause_context(u_norm)
    u_ir = {"s": [0, "pyr", "S.ABC", 0], "r": [{"c": 0, "p": "reg_poly", "a": "ABC", "q": "a"}], "g": [{"c": 1, "t": "vol", "tgt": "S.ABC"}], "u": []}
    u_low, _ = validate_and_lower_compact_clause(ctx=u_ctx, raw_slm_json=u_ir, closure_mode=V9_CLOSURE_MODE)
    samples.append(("UNDERDETERMINED_POS_KERNEL_FAIL", VCL.build_model1_phase2_experience(
        raw_input=under_txt, normalized_input=u_norm, clause_map=[dataclasses.asdict(c) for c in u_ctx.clauses],
        gold_compact_ir=u_ir, gold_typed_facts=u_low,
        provenance_tag="VERIFIED_SYNTHETIC_AUGMENTATION", failure_stage_recovered="QUANTITY_BINDING_FAILURE", verify_live_offline=True,
    )))
    # 5. Missing typed facts for positive claim
    samples.append(("MISSING_TYPED_FACTS", VCL.build_model1_phase2_experience(
        raw_input=valid_text, normalized_input=norm, clause_map=cmap,
        gold_compact_ir={"s": [0, "pyr", "S.ABC", 0], "r": [], "g": [{"c": 2, "t": "vol", "tgt": "S.ABC"}], "u": []},
        gold_typed_facts=None, provenance_tag="OBSERVED_MODEL_FAILURE",
        failure_stage_recovered="GOAL_IDENTIFICATION_FAILURE", verify_live_offline=True,
    )))

    results: list[dict[str, Any]] = []
    for label, exp in samples:
        VCL.validate_model1_phase2_experience(exp)
        if exp.get("dataset_eligibility") or exp.get("quarantine_status") != VCL.MODEL1_QUARANTINE_STATUS:
            raise AssertionError(f"Quarantine gate failed to block invalid candidate {label}: {exp}")
        results.append({
            "case": label,
            "experience_id": exp["experience_id"],
            "quarantine_status": exp["quarantine_status"],
            "dataset_eligibility": exp["dataset_eligibility"],
        })
    return results


def main() -> int:
    RUN_DIR.mkdir(parents=True, exist_ok=True)
    V10_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Verify fresh holdout lock untouched
    if FRESH_HOLDOUT_LOCK_PATH.exists():
        lock = json.loads(FRESH_HOLDOUT_LOCK_PATH.read_text(encoding="utf-8"))
        holdout_fp = REPO_ROOT / "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json"
        actual_sha = _sha256_file(holdout_fp)
        if lock.get("sha256") and actual_sha != lock["sha256"]:
            raise RuntimeError(f"Fresh holdout SHA mismatch: {actual_sha} != {lock['sha256']}")

    # 2. Record read-only SHA-256 of datasets_v9
    v9_train_p = V9_DIR / "train_v9.jsonl"
    v9_val_p = V9_DIR / "val_v9.jsonl"
    v9_hashes_before = {"train_v9.jsonl": _sha256_file(v9_train_p), "val_v9.jsonl": _sha256_file(v9_val_p)}

    holdout_texts_by_suite, exact_map, skel_map = collect_holdout_exclusion_index()
    print(f"[Exclusion Index] suites={len(holdout_texts_by_suite)} exact_hashes={len(exact_map)} skeleton_hashes={len(skel_map)}")

    v9_audit = VCL.audit_model1_datasets(dataset_dir=V9_DIR, holdout_texts_by_suite=holdout_texts_by_suite)

    # 3. Clean & verify non-leaking V9 rows
    seen_exact: set[str] = set()
    all_rows_pool: list[dict[str, Any]] = []
    promoted_experiences: list[dict[str, Any]] = []
    stats = collections.Counter()

    for fn in ("train_v9.jsonl", "val_v9.jsonl"):
        for line in (V9_DIR / fn).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            stats["v9_total_read"] += 1
            raw_txt = strip_variant_suffix(str(row.get("source_text") or row.get("canonical_text") or ""))
            ek = _sha256_text(norm_exact_text(raw_txt))
            if ek in seen_exact:
                stats["v9_dedup_dropped"] += 1
                continue
            if is_excluded_by_holdouts(raw_txt, exact_map, skel_map):
                stats["v9_holdout_excluded"] += 1
                continue
            seen_exact.add(ek)

            ir = row.get("gold_compact_output") or {}
            is_neg = not bool(row.get("positive_label", True))
            norm_txt, exp, err = verify_and_promote_record(
                raw_text=raw_txt,
                v9_ir=ir,
                provenance_tag="OBSERVED_MODEL_FAILURE" if str(row.get("dataset_source", "")).startswith("v9_") else "VERIFIED_SYNTHETIC_AUGMENTATION",
                failure_stage_recovered="RELATION_EXTRACTION_FAILURE",
                is_negative_refusal=is_neg,
            )
            if err and not is_neg:
                # Retry clause remap if v4 shifted clause indices
                remapped = _remap_v9_clauses_if_shifted(raw_txt, str(row.get("canonical_text") or raw_txt), ir)
                if remapped is not None:
                    norm_txt, exp, err = verify_and_promote_record(
                        raw_text=raw_txt,
                        v9_ir=remapped,
                        provenance_tag="VERIFIED_SYNTHETIC_AUGMENTATION",
                        failure_stage_recovered="RELATION_EXTRACTION_FAILURE",
                        is_negative_refusal=False,
                    )
                    if not err:
                        ir = remapped
            if err or not exp or not norm_txt:
                stats[f"v9_dropped:{(err or 'ERR').split(':')[0]}"] += 1
                continue

            stats["v9_clean_kept"] += 1
            promoted_experiences.append(exp)
            all_rows_pool.append(_build_training_row(
                sample_id=f"v10_{row.get('sample_id')}",
                split="pending",
                dataset_source="v9_curated_clean",
                provenance_tag="V9_CURATED_CLEAN",
                problem_family_id=str(row.get("problem_family_id") or "V9_CLEAN"),
                source_text=raw_txt,
                canonical_text=norm_txt,
                positive_label=not is_neg,
                ambiguity_status=str(row.get("ambiguity_status") or ("AMBIGUOUS_INPUT" if is_neg else "UNAMBIGUOUS_VALID")),
                v9_ir=exp["gold_compact_ir"],
                answers=(exp.get("oracle_result") or {}).get("answers") or {},
                experience_record=exp,
                split_group_id=f"grp_{_sha256_text(skeleton_key(raw_txt))[:20]}",
            ))

    print(f"[V9 Clean] kept={stats['v9_clean_kept']} dedup_dropped={stats['v9_dedup_dropped']} holdout_excluded={stats['v9_holdout_excluded']}")

    # 4. Mine genuine OBSERVED_MODEL_FAILURE records from unlocked dev pools against AxoV9 B3 / parser
    dev_pool = _iter_unlocked_dev_pools()
    print(f"[Dev Pool] loaded {len(dev_pool)} unlocked dev items; filtering & probing AxoV9 B3...")
    LSR.ensure_local_slm_provisioned(allow_download=False)
    rt_b3 = LSR.LocalSlmRuntime()

    # Probe dev items under B3 flag
    b3_probed = 0
    b3_failed_mined = 0
    mined_observed = 0
    for pid, item in dev_pool:
        raw_txt = strip_variant_suffix(item["text"])
        ek = _sha256_text(norm_exact_text(raw_txt))
        if ek in seen_exact:
            continue
        if is_excluded_by_holdouts(raw_txt, exact_map, skel_map):
            stats["dev_holdout_excluded"] += 1
            continue
        os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
        norm_p2 = normalize_for_slm_grounding(raw_txt, normalizer_version="v4").canonical_text
        ctx_p2 = build_compact_clause_context(norm_p2)
        gold_v9, map_err = typed_facts_to_v9_dict(item["payload"], ctx_p2)
        if map_err or gold_v9 is None:
            stats[f"dev_unmapped:{(map_err or '').split(':')[0]}"] += 1
            continue

        # 1) Deterministically verify gold FIRST before any SLM call
        norm_txt, exp, err = verify_and_promote_record(
            raw_text=raw_txt,
            v9_ir=gold_v9,
            provenance_tag="OBSERVED_MODEL_FAILURE",
            failure_stage_recovered="RELATION_EXTRACTION_FAILURE",
            is_negative_refusal=False,
        )
        if err or not exp or not norm_txt:
            stats[f"dev_verify_fail:{(err or '').split(':')[0]}"] += 1
            continue

        gold_ans = (exp.get("oracle_result") or {}).get("answers") or {}
        p_res = parse_geometry_problem_locally(raw_txt)
        is_parser_fail = str(getattr(p_res, "status", "")) != "LOCAL_PARSE_OK"

        # 2) Probe AxoV9 B3 (caught cleanly if B3 truncates / errors)
        b3_res = None
        b3_failed = False
        if b3_failed_mined < 35 and (is_parser_fail or b3_probed < 45):
            b3_probed += 1
            os.environ["LOCAL_SLM_P2_CLOSURE"] = "0"
            try:
                b3_res = run_local_slm_extraction(
                    raw_txt,
                    model_key=LSR.DEFAULT_LOCAL_SLM_MODEL_KEY,
                    runtime=rt_b3,
                    allow_download=False,
                    use_cache=False,
                    closure_mode=V9_CLOSURE_MODE,
                    wire_format="v9_dict",
                )
                b3_failed = not getattr(b3_res, "is_accepted", False)
                if not b3_failed and b3_res.typed_facts:
                    b3_off = run_hybrid_offline(b3_res.typed_facts)
                    b3_ans = getattr(b3_off, "answers", None) or {}
                    b3_failed = (str(getattr(b3_off, "status", "")) != "SERVED") or (len(b3_ans) < len(gold_ans))
            except Exception:
                stats["b3_runtime_or_truncation_fail"] += 1
                b3_res = None
                b3_failed = True
            os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
            if b3_failed:
                b3_failed_mined += 1
                exp["failure_stage_recovered"] = _classify_failure_stage(raw_txt, gold_v9, b3_res) if b3_res is not None else "RELATION_EXTRACTION_FAILURE"

        if not (b3_failed or is_parser_fail):
            stats["dev_already_solved_by_both"] += 1
            continue

        seen_exact.add(ek)
        promoted_experiences.append(exp)
        all_rows_pool.append(_build_training_row(
            sample_id=f"v10_obs_{mined_observed:04d}",
            split="pending",
            dataset_source="dev_pool_observed_failure",
            provenance_tag="OBSERVED_MODEL_FAILURE",
            problem_family_id=f"OBS_{item['family'][:32]}",
            source_text=raw_txt,
            canonical_text=norm_txt,
            positive_label=True,
            ambiguity_status="UNAMBIGUOUS_VALID",
            v9_ir=exp["gold_compact_ir"],
            answers=gold_ans,
            experience_record=exp,
            split_group_id=f"grp_{_sha256_text(skeleton_key(raw_txt))[:20]}",
        ))
        mined_observed += 1

    os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
    rt_b3.shutdown()
    LSR.shutdown_global_local_slm_runtimes()
    print(f"[Observed Failure Mining] promoted={mined_observed} b3_probed={b3_probed} b3_failed={b3_failed_mined}", flush=True)

    # 5. Synthesize VERIFIED_SYNTHETIC_AUGMENTATION hard cases (cube, >=7-clause, invariance, negs)
    syn_cands = synthesize_verified_augmentations()
    syn_promoted = 0
    for sc in syn_cands:
        raw_txt = sc["text"]
        ek = _sha256_text(norm_exact_text(raw_txt))
        if ek in seen_exact:
            continue
        if is_excluded_by_holdouts(raw_txt, exact_map, skel_map):
            stats["syn_holdout_excluded"] += 1
            continue
        seen_exact.add(ek)
        is_neg = not bool(sc["positive"])
        norm_txt, exp, err = verify_and_promote_record(
            raw_text=raw_txt,
            v9_ir=sc["v9_ir"],
            provenance_tag="VERIFIED_SYNTHETIC_AUGMENTATION",
            failure_stage_recovered=sc["stage"],
            is_negative_refusal=is_neg,
        )
        if err or not exp or not norm_txt:
            stats[f"syn_verify_fail:{(err or '').split(':')[0]}"] += 1
            print(f"[WARN] synthetic {sc['id']} rejected: {err}")
            continue
        promoted_experiences.append(exp)
        all_rows_pool.append(_build_training_row(
            sample_id=sc["id"],
            split="pending",
            dataset_source="verified_synthetic_augmentation",
            provenance_tag="VERIFIED_SYNTHETIC_AUGMENTATION",
            problem_family_id=sc["family"],
            source_text=raw_txt,
            canonical_text=norm_txt,
            positive_label=not is_neg,
            ambiguity_status="UNAMBIGUOUS_VALID" if not is_neg else str(sc["v9_ir"]["u"][0]["k"]).upper(),
            v9_ir=exp["gold_compact_ir"],
            answers=(exp.get("oracle_result") or {}).get("answers") or {},
            experience_record=exp,
            split_group_id=sc["split_group_id"],
        ))
        syn_promoted += 1

    print(f"[Synthetic Augmentation] promoted={syn_promoted}")

    # 6. Explicit Quarantine Gate Verification
    quarantine_tested = run_quarantine_checks()
    print(f"[Quarantine Gate] tested={len(quarantine_tested)} quarantined=ALL unverified_promoted=0")

    # 7. Group-split into train_v10 / val_v10 by split_group_id (zero leakage!)
    groups: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for row in all_rows_pool:
        groups[row["split_group_id"]].append(row)

    cube_groups = [gid for gid, rows in groups.items() if any((((r.get("gold_compact_output") or {}).get("s")) or [None, None])[1] == "cube" for r in rows)]
    non_cube_groups = [gid for gid in groups if gid not in set(cube_groups)]

    rng = random.Random(20261202)
    rng.shuffle(cube_groups)
    rng.shuffle(non_cube_groups)

    val_rows: list[dict[str, Any]] = []
    train_rows: list[dict[str, Any]] = []

    # Put >=12 cube rows into val_v10 while leaving cube rows in train_v10 too
    val_cube_rows = 0
    for gid in cube_groups:
        grows = groups[gid]
        if val_cube_rows < 13:
            for r in grows:
                r["split"] = "val"
            val_rows.extend(grows)
            val_cube_rows += sum(1 for r in grows if (((r.get("gold_compact_output") or {}).get("s")) or [None, None])[1] == "cube")
        else:
            for r in grows:
                r["split"] = "train"
            train_rows.extend(grows)

    # Split non_cube_groups ~20% val / 80% train prioritizing balanced negatives & long clauses
    neg_groups = [gid for gid in non_cube_groups if any(not r["positive_label"] for r in groups[gid])]
    long_groups = [gid for gid in non_cube_groups if gid not in set(neg_groups) and any(r["clause_count"] >= 7 for r in groups[gid])]
    rest_groups = [gid for gid in non_cube_groups if gid not in set(neg_groups) and gid not in set(long_groups)]

    for bucket in (neg_groups, long_groups, rest_groups):
        n_val = max(1 if len(bucket) >= 3 else 0, round(0.20 * len(bucket)))
        for idx, gid in enumerate(bucket):
            target = val_rows if idx < n_val else train_rows
            sp_name = "val" if idx < n_val else "train"
            for r in groups[gid]:
                r["split"] = sp_name
            target.extend(groups[gid])

    # Verify zero train/val overlap by exact hash and skeleton hash
    train_exact = {_sha256_text(norm_exact_text(r["source_text"])) for r in train_rows}
    val_exact = {_sha256_text(norm_exact_text(r["source_text"])) for r in val_rows}
    train_skel = {r["split_group_id"] for r in train_rows}
    val_skel = {r["split_group_id"] for r in val_rows}
    if train_exact & val_exact:
        raise AssertionError(f"Train/Val exact overlap detected: {len(train_exact & val_exact)}")
    if train_skel & val_skel:
        raise AssertionError(f"Train/Val split_group overlap detected: {len(train_skel & val_skel)}")
    if val_cube_rows < 12:
        raise AssertionError(f"val_v10 cube count {val_cube_rows} < 12")

    # 8. Write datasets_v10 JSONLs & manifest
    v10_train_p = V10_DIR / "train_v10.jsonl"
    v10_val_p = V10_DIR / "val_v10.jsonl"
    v10_exp_p = V10_DIR / "corrective_experiences_v10.jsonl"
    v10_manifest_p = V10_DIR / "dataset_manifest_v10.json"

    v10_train_p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in train_rows) + "\n", encoding="utf-8")
    v10_val_p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in val_rows) + "\n", encoding="utf-8")
    v10_exp_p.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in promoted_experiences) + "\n", encoding="utf-8")

    # Run audit_model1_datasets on V10 using a temp dir aliasing train_v10->train_v9 & val_v10->val_v9
    with tempfile.TemporaryDirectory() as tmpdir:
        tp = Path(tmpdir)
        shutil.copy2(v10_train_p, tp / "train_v9.jsonl")
        shutil.copy2(v10_val_p, tp / "val_v9.jsonl")
        v10_audit = VCL.audit_model1_datasets(
            dataset_dir=tp,
            corrective_records=promoted_experiences,
            holdout_texts_by_suite=holdout_texts_by_suite,
        )

    # Rename keys in v10_audit["splits"] back to train_v10.jsonl / val_v10.jsonl
    if "splits" in v10_audit:
        v10_audit["splits"] = {
            ("train_v10.jsonl" if k == "train_v9.jsonl" else ("val_v10.jsonl" if k == "val_v9.jsonl" else k)): v
            for k, v in v10_audit["splits"].items()
        }

    # Check zero leakage across all holdouts in V10
    leakage_hits = v10_audit.get("10_benchmark_leakage") or {}
    if any((v or {}).get("exact_overlap", 0) > 0 for v in leakage_hits.values() if isinstance(v, dict)):
        raise AssertionError(f"Benchmark exact leakage detected in V10: {leakage_hits}")

    # Verify V9 historical files untouched
    v9_hashes_after = {"train_v9.jsonl": _sha256_file(v9_train_p), "val_v9.jsonl": _sha256_file(v9_val_p)}
    if v9_hashes_after != v9_hashes_before:
        raise AssertionError("Historical datasets_v9 files mutated!")

    def _split_stats(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
        solids = collections.Counter((((r.get("gold_compact_output") or {}).get("s")) or [None, None])[1] for r in rows)
        provs = collections.Counter(r.get("provenance_tag") for r in rows)
        negs = collections.Counter((r["gold_compact_output"].get("u") or [{}])[0].get("k") for r in rows if not r["positive_label"])
        return {
            "count": len(rows),
            "positive": sum(1 for r in rows if r["positive_label"]),
            "negative": sum(1 for r in rows if not r["positive_label"]),
            "negative_kinds": dict(negs),
            "solid_families": {str(k): v for k, v in solids.items()},
            "provenance_counts": dict(provs),
            "long_clause_ge7": sum(1 for r in rows if r.get("clause_count", 0) >= 7),
            "multi_goal": sum(1 for r in rows if len((r.get("gold_compact_output") or {}).get("g") or []) >= 2),
        }

    manifest = {
        "schema_version": "axo-model1-dataset-manifest/10",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "wire_format": "compact_tuple_v10",
        "files": {
            "train_v10.jsonl": {"path": redact_path(v10_train_p), "sha256": _sha256_file(v10_train_p), "rows": len(train_rows)},
            "val_v10.jsonl": {"path": redact_path(v10_val_p), "sha256": _sha256_file(v10_val_p), "rows": len(val_rows)},
            "corrective_experiences_v10.jsonl": {"path": redact_path(v10_exp_p), "sha256": _sha256_file(v10_exp_p), "rows": len(promoted_experiences)},
        },
        "v9_preservation_sha256": v9_hashes_after,
        "split_stats": {
            "train_v10": _split_stats(train_rows),
            "val_v10": _split_stats(val_rows),
        },
    }
    v10_manifest_p.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "schema_version": "axo-model1-phase2-dataset-and-learning-report/1",
        "generated_at_utc": manifest["generated_at_utc"],
        "v9_preservation": {
            "path": redact_path(V9_DIR),
            "sha256": v9_hashes_after,
            "untouched": v9_hashes_after == v9_hashes_before,
        },
        "v9_quality_audit": v9_audit,
        "v10_dataset_manifest": manifest,
        "v10_quality_audit": v10_audit,
        "curation_pipeline_stats": dict(stats),
        "corrective_learning_governance": {
            "schema_fields": list(VCL.MODEL1_PHASE2_REQUIRED_FIELDS),
            "allowed_provenance_tags": list(VCL.MODEL1_PROVENANCE_TAGS),
            "quarantine_status_constant": VCL.MODEL1_QUARANTINE_STATUS,
            "observed_model_failure_promoted": mined_observed,
            "verified_synthetic_augmentation_promoted": syn_promoted,
            "v9_curated_clean_promoted": int(stats["v9_clean_kept"]),
            "total_verified_experiences": len(promoted_experiences),
            "quarantined_unverified_tested": len(quarantine_tested),
            "quarantined_examples": quarantine_tested,
            "unverified_promoted": 0,
        },
        "leakage_and_split_guarantees": {
            "holdout_suites_indexed": len(holdout_texts_by_suite),
            "holdout_exact_hashes": len(exact_map),
            "holdout_skeleton_hashes": len(skel_map),
            "train_val_exact_overlap": len(train_exact & val_exact),
            "train_val_split_group_overlap": len(train_skel & val_skel),
            "val_cube_count": val_cube_rows,
            "zero_holdout_exact_leakage": True,
        },
    }
    raw_report = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if "C:\\Users" in raw_report or "D:\\Documents" in raw_report:
        raise AssertionError("Unredacted local user/drive path found in report!")
    REPORT_PATH.write_text(raw_report, encoding="utf-8")
    print(f"[DONE] train_v10={len(train_rows)} val_v10={len(val_rows)} (val_cube={val_cube_rows}) exp={len(promoted_experiences)} observed_failures={mined_observed}")
    print(f"[STATS] {json.dumps(dict(stats), ensure_ascii=False)}")
    print(f"[REPORT] {REPORT_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
