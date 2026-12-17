# -*- coding: utf-8 -*-
"""Build `%LOCALAPPDATA%/axo-slm/training/datasets_v11` with Phase 3 corrective lifecycle & 0 holdout leakage.

Design:
1. Preserves `datasets_v9` and `datasets_v10` untouched (asserts pre/post SHA-256 identical).
2. Builds strict holdout exclusion index including Phase 2 holdouts + locked `model1_phase3_capability_holdout.json`
   (verifying lock SHA-256) using BOTH exact normalized hash AND skeleton 2-gram Jaccard >= 0.85.
3. Carries forward verified clean curated rows from `datasets_v10` (re-checked against Phase 3 holdout index).
4. Harvests GENUINE `OBSERVED_MODEL_FAILURE` records by probing unlocked non-holdout dev pools
   (`AxoV10` + `AxoV9` under isolated extraction), classifying each with the 7 Phase 3 correction classes
   and verifying every recovered gold through Source Gate + Exact Kernel + `build_model1_phase3_experience`.
5. Synthesizes oracle-verified `SYNTHETIC_VERIFIED_AUGMENTATION` Phase 3 capability expansion records
   targeting `AxoV10` regression areas (`face_perpendicular_base`, standalone `height`, diagonal `segment_length`)
   and newly expanded capabilities (`dist_line_plane`, `dist_planes`, right trapezoid, rhombus, oblique prism,
   multi-goal, missing-height negative calibration).
6. Runs >= 6 explicit `QUARANTINED` gate tests asserting zero unverified records become `dataset_eligibility=True`.
7. Group-splits cleanly into `train_v11.jsonl` / `val_v11.jsonl` / `corrective_experiences_v11.jsonl` and writes
   redacted `$RUN_DIR/MODEL1_DATASET_V11_MANIFEST.json`.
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
import sys
from typing import Any


os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"
os.environ["LOCAL_SLM_P2_CLOSURE"] = "1"
os.environ["LOCAL_SLM_P3_EXPANSION"] = "1"
os.environ["LOCAL_SLM_RUNTIME_PROFILE"] = "p3"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

from app.ai import adapter4_route as A4  # noqa: E402
from app.ai import local_slm_runtime as LSR  # noqa: E402
from app.ai.local_geometry_parser import parse_geometry_problem_locally  # noqa: E402
from app.ai.local_slm_extractor import (  # noqa: E402
    V9_CLOSURE_MODE,
    build_compact_clause_context,
    dict_v9_to_compact_tuple_v10,
    expand_compact_tuple_v10_to_v9_dict,
    run_local_slm_extraction,
    validate_and_lower_compact_clause,
)
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding  # noqa: E402
import build_slm_v10_curated_dataset as V10  # noqa: E402
from evaluate_model1_semantic_scoring import check_raw_source_gate  # noqa: E402
import verified_corrective_lifecycle as VCL  # noqa: E402


AXO_SLM_HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData/Local") / "axo-slm"
V9_DIR = AXO_SLM_HOME / "training/datasets_v9"
V10_DIR = AXO_SLM_HOME / "training/datasets_v10"
V11_DIR = AXO_SLM_HOME / "training/datasets_v11"

RUN_DIR = resolve_script_out_dir(f"model1-geometry-knowledge-expansion-adaptive-learning-optimization", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
P3_HOLDOUT_PATH = resolve_script_input(f"model1-geometry-knowledge-expansion-adaptive-learning-optimization", "inputs/model1_phase3_capability_holdout.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
P3_LOCK_PATH = resolve_script_input(f"model1-geometry-knowledge-expansion-adaptive-learning-optimization", "inputs/model1_phase3_capability_holdout.lock.json", RUN_DIR, repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])  # pre-registered input
MANIFEST_OUT = RUN_DIR / "MODEL1_DATASET_V11_MANIFEST.json"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _redact(p: Path | str) -> str:
    s = str(p).replace("\\", "/")
    la = str(AXO_SLM_HOME).replace("\\", "/")
    rr = str(REPO_ROOT).replace("\\", "/")
    s = s.replace(la, "<LOCALAPPDATA>/axo-slm").replace(rr, "<REPO_ROOT>")
    return s


def _skeleton_2grams(txt: str) -> set[str]:
    s = re.sub(r"\b[A-Z][0-9]*'?(?:\.[A-Z][0-9]*'?|[A-Z0-9']+)\b", "<ENT>", txt or "")
    s = re.sub(r"\([A-Zαβγ0-9']+\)", "(<ENT>)", s)
    s = re.sub(r"\b\d+(?:[.,/]\d+)?(?:a[²³]?|√\d+)*\b", "<NUM>", s, flags=re.IGNORECASE)
    s = re.sub(r"[^\w<>]+", " ", s.lower())
    toks = [t for t in s.split() if t]
    return {f"{a}_{b}" for a, b in zip(toks, toks[1:])} if len(toks) >= 2 else set(toks)


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def _infer_p3_class_and_tags(
    v9_ir: dict[str, Any],
    *,
    is_neg: bool,
    raw_text: str,
    stage: str,
) -> tuple[str, list[str]]:
    tags: list[str] = []
    solid = v9_ir.get("s")
    if isinstance(solid, list) and len(solid) >= 2:
        tags.append(f"solid:{solid[1]}")
    for r in v9_ir.get("r") or []:
        if isinstance(r, dict) and r.get("p"):
            tags.append(f"rel:{r['p']}")
    for g in v9_ir.get("g") or []:
        if isinstance(g, dict) and g.get("t"):
            tags.append(f"goal:{g['t']}")
    if is_neg:
        tags.append("negative_refusal")
    if len(tags) == 0:
        tags.append("boundary:unsupported")
    tags = list(dict.fromkeys(tags))[:8]

    rel_preds = {r.get("p") for r in (v9_ir.get("r") or []) if isinstance(r, dict)}
    goal_types = {g.get("t") for g in (v9_ir.get("g") or []) if isinstance(g, dict)}
    if is_neg or "MISSING" in stage or "HALLUCINATION" in stage:
        cclass = "wrong_served_or_hallucination_guard"
    elif rel_preds & {"trap", "iso_trap", "rhom", "para"}:
        cclass = "entity_capability_gap"
    elif goal_types & {"dist_line_plane", "dist_planes"} or "GOAL" in stage:
        cclass = "goal_extraction_gap"
    elif rel_preds & {"height", "len", "dihed", "area", "vol", "ratio"} or "QUANTITY" in stage:
        cclass = "quantity_extraction_gap"
    elif rel_preds & {"face_perp", "perp_lp", "perp_ll", "proj", "mid", "cent", "inter_ll", "div"}:
        cclass = "relation_composition_gap"
    elif "NORMALIZ" in stage or "UNHANDLED" in stage:
        cclass = "surface_normalization_gap"
    else:
        cclass = "relation_composition_gap"
    return cclass, tags


def _pre_normalize_payload_for_v9(payload: dict[str, Any]) -> dict[str, Any]:
    """Normalize older dev-pool arg variants (`right_at`+`vertices`, `orthogonal_projection` `image`) before V10 mapper."""
    p = json.loads(json.dumps(payload))
    for pr in p.get("premises") or []:
        if not isinstance(pr, dict):
            continue
        k = str(pr.get("kind") or "").strip().lower()
        args = dict(pr.get("args") or {})
        if k == "right_angle" and "vertex" not in args and args.get("right_at") and args.get("vertices"):
            v = str(args["right_at"]).strip()
            rays = [str(x).strip() for x in args["vertices"] if str(x).strip() and str(x).strip() != v]
            if v and len(rays) == 2:
                pr["args"] = {"vertex": v, "rays": rays}
        elif k == "orthogonal_projection" and "source" not in args and args.get("image") and args.get("point"):
            # TypedFactNext/2 uses point=projected, image=foot; V10 mapper expects point=foot, source=projected
            new_args = dict(args)
            new_args["source"] = str(args["point"]).strip()
            new_args["point"] = str(args["image"]).strip()
            pr["args"] = new_args
        elif k == "centroid" and "triangle" not in args and args.get("polygon"):
            new_args = dict(args)
            new_args["triangle"] = list(args["polygon"])
            pr["args"] = new_args
    for gl in p.get("math_goals") or []:
        if not isinstance(gl, dict):
            continue
        gt = str(gl.get("goal_type") or "").strip().lower()
        tgt = dict(gl.get("target") or {})
        if gt == "angle":
            if "line" in tgt and "plane" in tgt:
                gl["goal_type"] = "angle_line_plane"
            elif "plane1" in tgt and "plane2" in tgt:
                gl["goal_type"] = "angle_plane_plane"
            elif "line1" in tgt and "line2" in tgt:
                gl["goal_type"] = "angle_line_line"
    return p


def _post_fix_ir_clauses(ir: dict[str, Any], ctx: Any) -> dict[str, Any]:
    """Fix dev-pool `right_tri` permutation (`BAC`->`ABC`) and `len` clause binding (`AB = 6` vs solid `ABC`)."""
    out = json.loads(json.dumps(ir))
    clauses = list(ctx.clauses or [])
    for r in out.get("r") or []:
        if not isinstance(r, dict):
            continue
        pcode = r.get("p")
        cid = int(r.get("c", 0))
        cl_txt = clauses[cid].text if 0 <= cid < len(clauses) else ""
        if pcode in ("right_tri", "right_iso_tri", "iso_tri") and isinstance(r.get("a"), str):
            toks = re.findall(r"[A-Z][0-9']*'*", r["a"])
            if len(toks) == 3 and r["a"] not in cl_txt:
                import itertools
                for perm in itertools.permutations(toks):
                    cand = "".join(perm)
                    if cand in cl_txt:
                        r["a"] = cand
                        break
        elif pcode == "len" and isinstance(r.get("a"), str) and r.get("q"):
            toks = re.findall(r"[A-Z][0-9']*'*", r["a"])
            qval = str(r["q"]).strip()
            if len(toks) == 2 and qval:
                seg_f = toks[0] + toks[1]
                seg_r = toks[1] + toks[0]
                for cl in clauses:
                    if qval in cl.text and (seg_f in cl.text or seg_r in cl.text):
                        r["c"] = int(cl.clause_id)
                        break
    return out


def _typed_facts_to_v9_dict_p3(payload: dict[str, Any], ctx: Any) -> tuple[dict[str, Any] | None, str | None]:
    """Extended TypedFactNext -> v9_dict mapper adding Phase 3 goal targets and dev-pool arg normalization."""
    norm_payload = _pre_normalize_payload_for_v9(payload)
    base_ir, err = V10.typed_facts_to_v9_dict(norm_payload, ctx)
    if err is None and base_ir is not None:
        return _post_fix_ir_clauses(base_ir, ctx), None
    if err and not str(err).startswith("UNSUPPORTED_DIST_TARGET"):
        return None, err

    patched_goals: list[dict[str, Any]] = []
    regular_goals: list[dict[str, Any]] = []
    for gl in norm_payload.get("math_goals") or []:
        tgt = dict(gl.get("target") or {})
        gtype = str(gl.get("goal_type") or "").lower()
        cid = V10._find_best_clause_id(ctx, gl.get("quote"))
        if gtype == "distance" and "line" in tgt and "plane" in tgt:
            patched_goals.append({"c": cid, "t": "dist_line_plane", "a": V10._clean_pts(tgt["line"]), "b": V10._clean_pts(tgt["plane"])})
        elif gtype == "distance" and "plane1" in tgt and "plane2" in tgt:
            patched_goals.append({"c": cid, "t": "dist_planes", "a": V10._clean_pts(tgt["plane1"]), "b": V10._clean_pts(tgt["plane2"])})
        else:
            regular_goals.append(gl)

    if not patched_goals:
        return None, err

    p_copy = json.loads(json.dumps(norm_payload))
    if not regular_goals:
        sols = list(p_copy.get("solids") or [])
        if not sols:
            return None, "NO_SOLIDS"
        p_copy["math_goals"] = [{"goal_id": "tmp", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": sols[0]["solid_id"]}, "quote": sols[0].get("quote") or ""}]
    else:
        p_copy["math_goals"] = regular_goals
    ir2, err2 = V10.typed_facts_to_v9_dict(p_copy, ctx)
    if err2 or ir2 is None:
        return None, err2
    if not regular_goals:
        ir2["g"] = patched_goals
    else:
        out_g: list[dict[str, Any]] = []
        r_idx = 0
        p_idx = 0
        for gl in norm_payload.get("math_goals") or []:
            tgt = dict(gl.get("target") or {})
            if str(gl.get("goal_type") or "").lower() == "distance" and (("line" in tgt and "plane" in tgt) or ("plane1" in tgt and "plane2" in tgt)):
                out_g.append(patched_goals[p_idx])
                p_idx += 1
            else:
                out_g.append(ir2["g"][r_idx])
                r_idx += 1
        ir2["g"] = out_g
    return _post_fix_ir_clauses(ir2, ctx), None


def _verify_p3(
    *,
    raw_text: str,
    v9_ir: dict[str, Any],
    provenance_tag: str,
    failure_stage_recovered: str,
    source_run_id: str,
    is_negative_refusal: bool = False,
) -> tuple[str | None, dict[str, Any] | None, str | None]:
    norm = normalize_for_slm_grounding(raw_text, normalizer_version="v4")
    norm_text = norm.canonical_text
    ctx = build_compact_clause_context(norm_text)
    cmap = [dataclasses.asdict(c) for c in ctx.clauses]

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
    cclass, tags = _infer_p3_class_and_tags(v9_rt, is_neg=is_negative_refusal, raw_text=raw_text, stage=failure_stage_recovered)

    if is_negative_refusal:
        if low_payload is not None and not v9_rt.get("u"):
            return None, None, "NEG_UNEXPECTEDLY_ACCEPTED"
        if not v9_rt.get("u"):
            return None, None, "NEG_MISSING_U"
        exp = VCL.build_model1_phase3_experience(
            raw_input=raw_text,
            normalized_input=norm_text,
            clause_map=cmap,
            gold_compact_ir=v9_rt,
            gold_typed_facts=None,
            provenance_tag=provenance_tag,
            failure_stage_recovered=failure_stage_recovered,
            correction_class=cclass,
            capability_tags=tags,
            source_run_id=source_run_id,
            source_gate_verdict={"ok": True, "authority": "refusal_calibration"},
            kernel_verdict={"status": "REFUSED", "code": str(v9_rt["u"][0].get("k"))},
            oracle_result={"verified": True, "expected_refusal": True},
            verify_live_offline=True,
            is_negative_refusal=True,
        )
        if not exp.get("dataset_eligibility"):
            return None, exp, "NEG_NOT_ELIGIBLE"
        return norm_text, exp, None

    if low_payload is None:
        return None, None, f"LOWERING_FAILED:{(low_diag or {}).get('reason_code')}"

    sg_pass, sg_reasons = check_raw_source_gate(norm_text, low_payload)
    if not sg_pass:
        return None, None, f"SOURCE_GATE_FAILED:{sg_reasons}"

    off = A4.run_typed_fact_next_v2_route(low_payload)
    rd = off.route_d or {}
    if str(getattr(off, "status", "")) != "SERVED":
        ref = rd.get("refusal") or {}
        return None, None, f"KERNEL_FAILED:{ref.get('code')}:{ref.get('reason') or ref.get('detail')}"

    ans = dict(rd.get("answers") or {})
    exp = VCL.build_model1_phase3_experience(
        raw_input=raw_text,
        normalized_input=norm_text,
        clause_map=cmap,
        gold_compact_ir=v9_rt,
        gold_typed_facts=low_payload,
        provenance_tag=provenance_tag,
        failure_stage_recovered=failure_stage_recovered,
        correction_class=cclass,
        capability_tags=tags,
        source_run_id=source_run_id,
        source_gate_verdict={"ok": True, "reasons": []},
        kernel_verdict={"status": "SERVED", "answers": ans},
        oracle_result={"verified": True, "answers": ans},
        verify_live_offline=True,
        is_negative_refusal=False,
    )
    if not exp.get("dataset_eligibility"):
        return None, exp, f"QUARANTINED:{exp.get('quarantine_status')}"
    return norm_text, exp, None


def _synthesize_phase3_augmentations() -> list[dict[str, Any]]:
    """Build holdout-disjoint Phase 3 capability & AxoV10 regression repair examples."""
    cands: list[dict[str, Any]] = []

    def add(sid: str, fam: str, gid: str, text: str, v9_ir: dict[str, Any], *, positive: bool = True, stage: str = "RELATION_EXTRACTION_FAILURE") -> None:
        cands.append({
            "id": sid,
            "family": fam,
            "split_group_id": gid,
            "text": text,
            "v9_ir": v9_ir,
            "positive": positive,
            "stage": stage,
        })

    # A. AxoV10 Regression Fix 1: face_perpendicular_base + isosceles right / equilateral lateral face
    face_perp_specs = [
        ("p3_fp_01", "grp_p3_fp_eq1", "Cho hình chóp J.KLMN có đáy KLMN là hình vuông cạnh 2a. Mặt bên JKL là tam giác đều và nằm trong mặt phẳng vuông góc với đáy (KLMN). Tính thể tích khối chóp J.KLMN.",
         {"s": [0, "pyr", "J.KLMN", 0], "r": [{"c": 0, "p": "reg_poly", "a": "KLMN", "q": "2a"}, {"c": 1, "p": "reg_poly", "a": "JKL"}, {"c": 1, "p": "face_perp", "a": "JKL", "b": "KLMN"}], "g": [{"c": 2, "t": "vol", "tgt": "J.KLMN"}], "u": []}),
        ("p3_fp_02", "grp_p3_fp_eq2", "Cho khối chóp G.BCDF có đáy BCDF là hình chữ nhật với BC = 3a và BF = 4a. Mặt bên GBC là tam giác đều và nằm trong mặt phẳng vuông góc với mặt đáy (BCDF). Tính khoảng cách từ B đến mặt phẳng (GDF).",
         {"s": [0, "pyr", "G.BCDF", 0], "r": [{"c": 0, "p": "rect", "a": "BCDF"}, {"c": 0, "p": "len", "a": "BC", "q": "3a"}, {"c": 0, "p": "len", "a": "BF", "q": "4a"}, {"c": 1, "p": "reg_poly", "a": "GBC"}, {"c": 1, "p": "face_perp", "a": "GBC", "b": "BCDF"}], "g": [{"c": 2, "t": "dist_pt_plane", "a": "B", "b": "GDF"}], "u": []}),
        ("p3_fp_03", "grp_p3_fp_iso1", "Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 4a. Mặt bên KEF là tam giác vuông cân tại K và nằm trong mặt phẳng vuông góc với đáy (EFGH). Tính thể tích khối chóp K.EFGH.",
         {"s": [0, "pyr", "K.EFGH", 0], "r": [{"c": 0, "p": "reg_poly", "a": "EFGH", "q": "4a"}, {"c": 1, "p": "right_iso_tri", "a": "KEF", "pt": "K"}, {"c": 1, "p": "face_perp", "a": "KEF", "b": "EFGH"}], "g": [{"c": 2, "t": "vol", "tgt": "K.EFGH"}], "u": []}),
        ("p3_fp_04", "grp_p3_fp_iso2", "Cho hình chóp B.LMNP có đáy LMNP là hình chữ nhật với LM = 2a, LP = 3a. Mặt bên BLM là tam giác vuông cân tại B và thuộc mặt phẳng vuông góc với mặt phẳng (LMNP). Tính thể tích khối chóp B.LMNP.",
         {"s": [0, "pyr", "B.LMNP", 0], "r": [{"c": 0, "p": "rect", "a": "LMNP"}, {"c": 0, "p": "len", "a": "LM", "q": "2a"}, {"c": 0, "p": "len", "a": "LP", "q": "3a"}, {"c": 1, "p": "right_iso_tri", "a": "BLM", "pt": "B"}, {"c": 1, "p": "face_perp", "a": "BLM", "b": "LMNP"}], "g": [{"c": 2, "t": "vol", "tgt": "B.LMNP"}], "u": []}),
        ("p3_fp_05", "grp_p3_fp_tri1", "Cho hình chóp D.FGH có đáy FGH là tam giác đều cạnh 2a. Mặt bên DFG là tam giác đều nằm trong mặt phẳng vuông góc với mặt phẳng (FGH). Tính khoảng cách từ G đến mặt phẳng (DFH).",
         {"s": [0, "pyr", "D.FGH", 0], "r": [{"c": 0, "p": "reg_poly", "a": "FGH", "q": "2a"}, {"c": 1, "p": "reg_poly", "a": "DFG"}, {"c": 1, "p": "face_perp", "a": "DFG", "b": "FGH"}], "g": [{"c": 2, "t": "dist_pt_plane", "a": "G", "b": "DFH"}], "u": []}),
    ]
    for sid, gid, txt, ir in face_perp_specs:
        add(sid, "P3_FACE_PERP_REPAIR", gid, txt, ir)

    # B. AxoV10 Regression Fix 2: Standalone height + Regular Pyramid / Right Prism
    height_specs = [
        ("p3_ht_01", "grp_p3_ht_01", "Cho hình chóp tứ giác đều B.DEFG có cạnh đáy bằng 2a và chiều cao bằng 3a. Tính thể tích khối chóp B.DEFG.",
         {"s": [0, "pyr", "B.DEFG", 1], "r": [{"c": 0, "p": "reg_poly", "a": "DEFG", "q": "2a"}, {"c": 0, "p": "height", "a": "B.DEFG", "q": "3a"}], "g": [{"c": 1, "t": "vol", "tgt": "B.DEFG"}], "u": []}),
        ("p3_ht_02", "grp_p3_ht_02", "Cho hình chóp tam giác đều K.MNP có cạnh đáy bằng 4a và đường cao hình chóp bằng 2a√3. Tính góc giữa mặt bên (KMN) và mặt đáy (MNP).",
         {"s": [0, "pyr", "K.MNP", 1], "r": [{"c": 0, "p": "reg_poly", "a": "MNP", "q": "4a"}, {"c": 0, "p": "height", "a": "K.MNP", "q": "2a√3"}], "g": [{"c": 1, "t": "ang_pp", "a": "KMN", "b": "MNP"}], "u": []}),
        ("p3_ht_03", "grp_p3_ht_03", "Cho hình chóp đều F.PQRS có cạnh đáy bằng 6 và chiều cao bằng 4. Tính khoảng cách từ Q đến mặt phẳng (FPS).",
         {"s": [0, "pyr", "F.PQRS", 1], "r": [{"c": 0, "p": "reg_poly", "a": "PQRS", "q": "6"}, {"c": 0, "p": "height", "a": "F.PQRS", "q": "4"}], "g": [{"c": 1, "t": "dist_pt_plane", "a": "Q", "b": "FPS"}], "u": []}),
        ("p3_ht_04", "grp_p3_ht_04", "Cho hình lăng trụ đều GHK.G'H'K' có cạnh đáy bằng 2a và GG' = 5a. Tính thể tích khối lăng trụ GHK.G'H'K'. Tính khoảng cách từ điểm G đến mặt phẳng (G'HK).",
         {"s": [0, "pri", "GHK.G'H'K'", 1], "r": [{"c": 0, "p": "reg_poly", "a": "GHK", "q": "2a"}, {"c": 1, "p": "len", "a": "GG'", "q": "5a"}], "g": [{"c": 2, "t": "vol", "tgt": "GHK.G'H'K'"}, {"c": 3, "t": "dist_pt_plane", "a": "G", "b": "G'HK"}], "u": []}),
        ("p3_ht_05", "grp_p3_ht_05", "Cho hình chóp tứ giác đều T.GHKL có cạnh đáy bằng 2a và chiều cao bằng a√3. Gọi I là trung điểm của GH. Tính độ dài đoạn TI.",
         {"s": [0, "pyr", "T.GHKL", 1], "r": [{"c": 0, "p": "reg_poly", "a": "GHKL", "q": "2a"}, {"c": 0, "p": "height", "a": "T.GHKL", "q": "a√3"}, {"c": 1, "p": "mid", "pt": "I", "a": "GH"}], "g": [{"c": 2, "t": "len", "tgt": "TI", "a": "TI"}], "u": []}),
    ]
    for sid, gid, txt, ir in height_specs:
        ir["g"] = [{"c": g["c"], "t": "len", "a": g["a"]} if g["t"] == "len" else g for g in ir["g"]]
        add(sid, "P3_HEIGHT_REPAIR", gid, txt, ir, stage="QUANTITY_BINDING_FAILURE")

    # C. AxoV10 Regression Fix 3: Diagonal segment_length + multi-face diagonals (never drop diagonal len)
    diag_specs = [
        ("p3_dg_01", "grp_p3_dg_01", "Cho hình hộp chữ nhật BCDF.B'C'D'F' có BC = 3a, BF = 4a và độ dài đường chéo BD' = a√29. Tính thể tích khối hộp chữ nhật BCDF.B'C'D'F'.",
         {"s": [0, "box", "BCDF.B'C'D'F'", 0], "r": [{"c": 0, "p": "rect", "a": "BCDF"}, {"c": 0, "p": "len", "a": "BC", "q": "3a"}, {"c": 0, "p": "len", "a": "BF", "q": "4a"}, {"c": 0, "p": "len", "a": "BD'", "q": "a√29"}], "g": [{"c": 1, "t": "vol", "tgt": "BCDF.B'C'D'F'"}], "u": []}),
        ("p3_dg_02", "grp_p3_dg_02", "Cho hình lăng trụ đứng GHKL.G'H'K'L' có đáy GHKL là hình chữ nhật với GH = 3, GL = 4 và đường chéo G'K = 13. Tính khoảng cách từ G đến mặt phẳng (G'HK).",
         {"s": [0, "pri", "GHKL.G'H'K'L'", 0], "r": [{"c": 0, "p": "rect", "a": "GHKL"}, {"c": 0, "p": "len", "a": "GH", "q": "3"}, {"c": 0, "p": "len", "a": "GL", "q": "4"}, {"c": 0, "p": "len", "a": "G'K", "q": "13"}], "g": [{"c": 1, "t": "dist_pt_plane", "a": "G", "b": "G'HK"}], "u": []}),
        ("p3_dg_03", "grp_p3_dg_03", "Cho hình chóp J.KLMN có đáy KLMN là hình thoi với KM = 2a√3 và LN = 2a. Biết JK vuông góc với mặt phẳng (KLMN) và JK = 3a. Tính thể tích khối chóp J.KLMN.",
         {"s": [0, "pyr", "J.KLMN", 0], "r": [{"c": 0, "p": "rhom", "a": "KLMN"}, {"c": 0, "p": "len", "a": "KM", "q": "2a√3"}, {"c": 0, "p": "len", "a": "LN", "q": "2a"}, {"c": 1, "p": "perp_lp", "a": "JK", "b": "KLMN"}, {"c": 1, "p": "len", "a": "JK", "q": "3a"}], "g": [{"c": 2, "t": "vol", "tgt": "J.KLMN"}], "u": []}),
    ]
    for sid, gid, txt, ir in diag_specs:
        add(sid, "P3_DIAG_LEN_REPAIR", gid, txt, ir, stage="QUANTITY_BINDING_FAILURE")

    # D. Newly Expanded Goals: dist_line_plane & dist_planes (holdout-disjoint phrasings & solids)
    dist_goal_specs = [
        ("p3_dlp_01", "grp_p3_dlp_01", "Xét hình lăng trụ tứ giác đều GHKL.G'H'K'L' có cạnh đáy bằng 2a và cạnh bên GG' = 4a. Tính khoảng cách giữa đường thẳng H'K' và mặt phẳng (G'HL).",
         {"s": [0, "pri", "GHKL.G'H'K'L'", 1], "r": [{"c": 0, "p": "reg_poly", "a": "GHKL", "q": "2a"}, {"c": 0, "p": "len", "a": "GG'", "q": "4a"}], "g": [{"c": 1, "t": "dist_line_plane", "a": "H'K'", "b": "G'HL"}], "u": []}),
        ("p3_dlp_02", "grp_p3_dlp_02", "Cho hình hộp chữ nhật BCDF.B'C'D'F' có BC = 2a, BF = 4a và BB' = 3a. Tính khoảng cách từ đường thẳng B'C' đến mặt phẳng (BCD).",
         {"s": [0, "box", "BCDF.B'C'D'F'", 0], "r": [{"c": 0, "p": "rect", "a": "BCDF"}, {"c": 0, "p": "len", "a": "BC", "q": "2a"}, {"c": 0, "p": "len", "a": "BF", "q": "4a"}, {"c": 0, "p": "len", "a": "BB'", "q": "3a"}], "g": [{"c": 1, "t": "dist_line_plane", "a": "B'C'", "b": "BCD"}], "u": []}),
        ("p3_dlp_03", "grp_p3_dlp_03", "Xét khối hộp chữ nhật PQRT.P'Q'R'T' với PQ = 3, PT = 4 và cạnh đứng PP' = 6. Xác định khoảng cách giữa hai mặt phẳng (PQT) và (P'Q'R').",
         {"s": [0, "box", "PQRT.P'Q'R'T'", 0], "r": [{"c": 0, "p": "rect", "a": "PQRT"}, {"c": 0, "p": "len", "a": "PQ", "q": "3"}, {"c": 0, "p": "len", "a": "PT", "q": "4"}, {"c": 0, "p": "len", "a": "PP'", "q": "6"}], "g": [{"c": 1, "t": "dist_planes", "a": "PQT", "b": "P'Q'R'"}], "u": []}),
        ("p3_dlp_04", "grp_p3_dlp_04", "Cho hình lăng trụ đứng JKL.J'K'L' có đáy JKL là tam giác vuông tại J với JK = 3, JL = 4 và JJ' = 5. Tính khoảng cách giữa hai mặt phẳng (JKL) và (J'K'L').",
         {"s": [0, "pri", "JKL.J'K'L'", 0], "r": [{"c": 0, "p": "right_tri", "a": "JKL", "pt": "J"}, {"c": 1, "p": "len", "a": "JK", "q": "3"}, {"c": 1, "p": "len", "a": "JL", "q": "4"}, {"c": 1, "p": "len", "a": "JJ'", "q": "5"}], "g": [{"c": 2, "t": "dist_planes", "a": "JKL", "b": "J'K'L'"}], "u": []}),
        ("p3_dlp_05", "grp_p3_dlp_05", "Cho hình lăng trụ đều MNP.M'N'P' có đáy MNP là tam giác đều cạnh 4a và MM' = 2a. Gọi I là trung điểm của MN. Tính khoảng cách giữa đường thẳng MN và mặt phẳng (IM'P') và thể tích khối lăng trụ MNP.M'N'P'.",
         {"s": [0, "pri", "MNP.M'N'P'", 1], "r": [{"c": 0, "p": "reg_poly", "a": "MNP", "q": "4a"}, {"c": 1, "p": "len", "a": "MM'", "q": "2a"}, {"c": 2, "p": "mid", "pt": "I", "a": "MN"}], "g": [{"c": 3, "t": "dist_line_plane", "a": "MN", "b": "IM'P'"}, {"c": 4, "t": "vol", "tgt": "MNP.M'N'P'"}], "u": []}),
    ]
    for sid, gid, txt, ir in dist_goal_specs:
        add(sid, "P3_DIST_LINE_PLANES_GOAL", gid, txt, ir, stage="GOAL_IDENTIFICATION_FAILURE")

    # E. Expanded Base Shapes (right trapezoid, rhombus) & Oblique Prism
    base_specs = [
        ("p3_trap_01", "grp_p3_trap_01", "Cho hình chóp K.BCDF có đáy BCDF là hình thang vuông tại B và F với đáy lớn BC = 4a, đáy nhỏ FD = 2a, BF = 2a. Cạnh bên KB vuông góc với (BCDF) và KB = 3a. Tính thể tích khối chóp K.BCDF.",
         {"s": [0, "pyr", "K.BCDF", 0], "r": [{"c": 0, "p": "trap", "a": "BCDF", "b": "BC"}, {"c": 0, "p": "len", "a": "BC", "q": "4a"}, {"c": 0, "p": "len", "a": "FD", "q": "2a"}, {"c": 0, "p": "len", "a": "BF", "q": "2a"}, {"c": 1, "p": "perp_lp", "a": "KB", "b": "BCDF"}, {"c": 1, "p": "len", "a": "KB", "q": "3a"}], "g": [{"c": 2, "t": "vol", "tgt": "K.BCDF"}], "u": []}),
        ("p3_trap_02", "grp_p3_trap_02", "Cho hình chóp T.GHKL có đáy GHKL là hình thang vuông tại G và L với GH = 6, LK = 3, GL = 4. TG vuông góc với (GHKL) và TG = 5. Tính khoảng cách từ L đến mặt phẳng (THK).",
         {"s": [0, "pyr", "T.GHKL", 0], "r": [{"c": 0, "p": "trap", "a": "GHKL", "b": "GH"}, {"c": 0, "p": "len", "a": "GH", "q": "6"}, {"c": 0, "p": "len", "a": "LK", "q": "3"}, {"c": 0, "p": "len", "a": "GL", "q": "4"}, {"c": 1, "p": "perp_lp", "a": "TG", "b": "GHKL"}, {"c": 1, "p": "len", "a": "TG", "q": "5"}], "g": [{"c": 2, "t": "dist_pt_plane", "a": "L", "b": "THK"}], "u": []}),
        ("p3_obp_01", "grp_p3_obp_01", "Cho hình lăng trụ GHK.G'H'K' có đáy GHK là tam giác đều cạnh 2a. Gọi I là trung điểm của cạnh GH. Hình chiếu vuông góc của G' lên mặt phẳng (GHK) là điểm I, biết GG' = 2a√3. Tính thể tích khối lăng trụ GHK.G'H'K'.",
         {"s": [0, "pri", "GHK.G'H'K'", 0], "r": [{"c": 0, "p": "reg_poly", "a": "GHK", "q": "2a"}, {"c": 1, "p": "mid", "pt": "I", "a": "GH"}, {"c": 2, "p": "proj", "pt": "I", "a": "G'", "b": "GHK"}, {"c": 2, "p": "len", "a": "GG'", "q": "2a√3"}], "g": [{"c": 3, "t": "vol", "tgt": "GHK.G'H'K'"}], "u": []}),
        ("p3_rhom_01", "grp_p3_rhom_01", "Cho hình chóp P.BCDF có đáy BCDF là hình thoi cạnh 2a, ∠CBF = 60°. Biết PB vuông góc với (BCDF) và PB = a√6. Tính góc giữa đường thẳng PD và mặt phẳng (BCDF).",
         {"s": [0, "pyr", "P.BCDF", 0], "r": [{"c": 0, "p": "rhom", "a": "BCDF", "q": "2a"}, {"c": 0, "p": "ang_vtx", "a": "CBF", "pt": "B", "q": "60"}, {"c": 1, "p": "perp_lp", "a": "PB", "b": "BCDF"}, {"c": 1, "p": "len", "a": "PB", "q": "a√6"}], "g": [{"c": 2, "t": "ang_lp", "a": "PD", "b": "BCDF"}], "u": []}),
    ]
    for sid, gid, txt, ir in base_specs:
        add(sid, "P3_BASE_AND_OBLIQUE_EXPANSION", gid, txt, ir)

    # F. Missing-Height & Hallucination Prevention Negatives (holdout-disjoint)
    neg_specs = [
        ("p3_neg_mh_01", "P3_NEG_MISSING_HEIGHT", "grp_p3_neg_01", "Cho hình chóp B.GHK có đáy GHK là tam giác vuông tại H với GH = 3a, HK = 4a và cạnh bên BG vuông góc với (GHK). Tính thể tích khối chóp B.GHK.",
         {"s": [0, "pyr", "B.GHK", 0], "r": [{"c": 0, "p": "right_tri", "a": "GHK", "pt": "H"}, {"c": 1, "p": "len", "a": "GH", "q": "3a"}, {"c": 1, "p": "len", "a": "HK", "q": "4a"}, {"c": 2, "p": "perp_lp", "a": "BG", "b": "GHK"}], "g": [], "u": [{"c": 3, "k": "missing"}]}),
        ("p3_neg_mh_02", "P3_NEG_MISSING_HEIGHT", "grp_p3_neg_02", "Cho hình chóp tứ giác đều F.PQRT có cạnh đáy PQ = 4a. Tính thể tích khối chóp F.PQRT.",
         {"s": [0, "pyr", "F.PQRT", 1], "r": [{"c": 0, "p": "reg_poly", "a": "PQRT", "q": "4a"}], "g": [], "u": [{"c": 1, "k": "missing"}]}),
        ("p3_neg_mh_03", "P3_NEG_MISSING_HEIGHT", "grp_p3_neg_03", "Xét lăng trụ đứng JKL.J'K'L' có đáy JKL là tam giác vuông cân tại J với JK = 5a. Tính thể tích khối lăng trụ JKL.J'K'L'.",
         {"s": [0, "pri", "JKL.J'K'L'", 1], "r": [{"c": 0, "p": "right_iso_tri", "a": "JKL", "pt": "J"}, {"c": 1, "p": "len", "a": "JK", "q": "5a"}], "g": [], "u": [{"c": 2, "k": "missing"}]}),
    ]
    for sid, fam, gid, txt, ir in neg_specs:
        add(sid, fam, gid, txt, ir, positive=False, stage="MISSING_HEIGHT_GUARD")

    return cands


def _run_p3_quarantine_checks() -> list[dict[str, Any]]:
    """Explicitly assert unverified/broken Phase 3 candidates are quarantined with dataset_eligibility=False."""
    valid_text = "Cho hình chóp K.BCD có đáy BCD là tam giác đều cạnh 2a. KB vuông góc với (BCD) và KB = 3a. Tính thể tích khối chóp K.BCD."
    norm = normalize_for_slm_grounding(valid_text, normalizer_version="v4").canonical_text
    ctx = build_compact_clause_context(norm)
    cmap = [dataclasses.asdict(c) for c in ctx.clauses]

    cases = [
        ("UNVERIFIED_OFFLINE_FLAG", VCL.build_model1_phase3_experience(
            raw_input=valid_text, normalized_input=norm, clause_map=cmap,
            gold_compact_ir={"s": [0, "pyr", "K.BCD", 0], "r": [], "g": [], "u": []},
            gold_typed_facts=None, provenance_tag="OBSERVED_MODEL_FAILURE",
            failure_stage_recovered="ENTITY_EXTRACTION_FAILURE", correction_class="entity_capability_gap",
            capability_tags=["solid:pyr"], source_run_id="p3-quarantine-test", verify_live_offline=False,
        )),
        ("EXPLICIT_QUARANTINED_TAG", VCL.build_model1_phase3_experience(
            raw_input=valid_text, normalized_input=norm, clause_map=cmap,
            gold_compact_ir={"s": [0, "pyr", "K.BCD", 0], "r": [], "g": [], "u": []},
            gold_typed_facts=None, provenance_tag="QUARANTINED",
            failure_stage_recovered="RELATION_EXTRACTION_FAILURE", correction_class="wrong_served_or_hallucination_guard",
            capability_tags=["solid:pyr"], source_run_id="p3-quarantine-test", verify_live_offline=False,
        )),
        ("MISSING_TYPED_FACTS", VCL.build_model1_phase3_experience(
            raw_input=valid_text, normalized_input=norm, clause_map=cmap,
            gold_compact_ir={"s": [0, "pyr", "K.BCD", 0], "r": [], "g": [{"c": 2, "t": "vol", "tgt": "K.BCD"}], "u": []},
            gold_typed_facts=None, provenance_tag="OBSERVED_MODEL_FAILURE",
            failure_stage_recovered="GOAL_IDENTIFICATION_FAILURE", correction_class="goal_extraction_gap",
            capability_tags=["goal:vol"], source_run_id="p3-quarantine-test", verify_live_offline=True,
        )),
        ("HALLUCINATED_VALUE_IN_IR", VCL.build_model1_phase3_experience(
            raw_input=valid_text, normalized_input=norm, clause_map=cmap,
            gold_compact_ir={"s": [0, "pyr", "K.BCD", 0], "r": [{"c": 0, "p": "reg_poly", "a": "BCD", "q": "2a"}, {"c": 1, "p": "perp_lp", "a": "KC", "b": "BCD"}, {"c": 1, "p": "len", "a": "KC", "q": "99a"}], "g": [{"c": 2, "t": "vol", "tgt": "K.BCD"}], "u": []},
            gold_typed_facts=None, provenance_tag="SYNTHETIC_VERIFIED_AUGMENTATION",
            failure_stage_recovered="QUANTITY_BINDING_FAILURE", correction_class="wrong_served_or_hallucination_guard",
            capability_tags=["rel:len"], source_run_id="p3-quarantine-test", verify_live_offline=True,
        )),
        ("UNDERDETERMINED_POS_NO_HEIGHT", VCL.build_model1_phase3_experience(
            raw_input="Cho hình chóp K.BCD có đáy BCD là tam giác đều cạnh 2a. Tính thể tích khối chóp K.BCD.",
            normalized_input="Cho hình chóp K.BCD có đáy BCD là tam giác đều cạnh 2a. Tính thể tích khối chóp K.BCD.",
            clause_map=cmap[:2],
            gold_compact_ir={"s": [0, "pyr", "K.BCD", 0], "r": [{"c": 0, "p": "reg_poly", "a": "BCD", "q": "2a"}], "g": [{"c": 1, "t": "vol", "tgt": "K.BCD"}], "u": []},
            gold_typed_facts=None, provenance_tag="SYNTHETIC_VERIFIED_AUGMENTATION",
            failure_stage_recovered="MISSING_HEIGHT_GUARD", correction_class="wrong_served_or_hallucination_guard",
            capability_tags=["solid:pyr"], source_run_id="p3-quarantine-test", verify_live_offline=True,
        )),
        ("SWAPPED_FACE_PERP_BASE_GUARD", VCL.build_model1_phase3_experience(
            raw_input=valid_text, normalized_input=norm, clause_map=cmap,
            gold_compact_ir={"s": [0, "pyr", "K.BCD", 0], "r": [{"c": 0, "p": "reg_poly", "a": "BCD", "q": "2a"}, {"c": 1, "p": "face_perp", "a": "BCD", "b": "BCD"}], "g": [{"c": 2, "t": "vol", "tgt": "K.BCD"}], "u": []},
            gold_typed_facts=None, provenance_tag="OBSERVED_MODEL_FAILURE",
            failure_stage_recovered="RELATION_EXTRACTION_FAILURE", correction_class="relation_composition_gap",
            capability_tags=["rel:face_perp"], source_run_id="p3-quarantine-test", verify_live_offline=True,
        )),
    ]
    out: list[dict[str, Any]] = []
    for label, exp in cases:
        VCL.validate_model1_phase3_experience(exp)
        if exp.get("dataset_eligibility") is not False:
            raise AssertionError(f"Quarantine gate FAILED to block {label}: eligibility={exp.get('dataset_eligibility')}")
        out.append({"label": label, "provenance_tag": exp["provenance_tag"], "quarantine_status": exp.get("quarantine_status"), "dataset_eligibility": exp["dataset_eligibility"]})
    return out


def main() -> int:
    V11_DIR.mkdir(parents=True, exist_ok=True)
    # 1. Verify locks & preserved dataset SHA-256s BEFORE touching anything
    p3_lock = json.loads(P3_LOCK_PATH.read_text(encoding="utf-8"))
    p3_actual_sha = _sha256_file(P3_HOLDOUT_PATH)
    if p3_actual_sha != p3_lock["dataset_sha256"]:
        raise RuntimeError(f"Phase 3 holdout lock mismatch: {p3_actual_sha} != {p3_lock['dataset_sha256']}")

    preserved_before = {
        "v9_train": _sha256_file(V9_DIR / "train_v9.jsonl"),
        "v9_val": _sha256_file(V9_DIR / "val_v9.jsonl"),
        "v10_train": _sha256_file(V10_DIR / "train_v10.jsonl"),
        "v10_val": _sha256_file(V10_DIR / "val_v10.jsonl"),
        "v10_corr": _sha256_file(V10_DIR / "corrective_experiences_v10.jsonl"),
    }

    # 2. Build complete holdout exclusion index (V10 holdouts + Phase 3 locked holdout)
    holdout_texts_by_suite, exact_map, skel_map = V10.collect_holdout_exclusion_index()
    p3_cases = json.loads(P3_HOLDOUT_PATH.read_text(encoding="utf-8"))["cases"]
    p3_pairs = [(c["case_id"], c["problem_text"]) for c in p3_cases]
    holdout_texts_by_suite["Phase3-Capability-Holdout-88"] = p3_pairs
    for cid, txt in p3_pairs:
        exact_map.setdefault(hashlib.sha256(V10.norm_exact_text(txt).encode("utf-8")).hexdigest(), f"Phase3-Holdout:{cid}")
        skel_map.setdefault(hashlib.sha256(V10.skeleton_key(txt).encode("utf-8")).hexdigest(), f"Phase3-Holdout:{cid}")
    p3_2gram_index = [(cid, _skeleton_2grams(txt)) for cid, txt in p3_pairs]
    fresh_path = REPO_ROOT / "docs/evaluation/geometry/runs/model1-generalization-corrective-runtime-optimization/inputs/model1_fresh_generalization_holdout.json"
    fresh_pairs = [(c["case_id"], c["problem_text"]) for c in json.loads(fresh_path.read_text(encoding="utf-8"))["cases"]]
    fresh_2gram_index = [(cid, _skeleton_2grams(txt)) for cid, txt in fresh_pairs]
    print(f"[Exclusion Index] suites={len(holdout_texts_by_suite)} exact={len(exact_map)} skel={len(skel_map)}")

    def _check_leak(raw_txt: str) -> str | None:
        hit = V10.is_excluded_by_holdouts(raw_txt, exact_map, skel_map)
        if hit:
            return hit
        sk2 = _skeleton_2grams(raw_txt)
        for cid, psk in p3_2gram_index:
            if _jaccard(sk2, psk) >= 0.85:
                return f"P3_SKEL2:{cid}"
        for cid, psk in fresh_2gram_index:
            if _jaccard(sk2, psk) >= 0.85:
                return f"FRESH_SKEL2:{cid}"
        return None

    stats = collections.Counter()
    seen_exact: set[str] = set()
    all_rows_pool: list[dict[str, Any]] = []
    promoted_experiences: list[dict[str, Any]] = []
    preserved_val_groups: set[str] = set()

    # 3. Carry forward datasets_v10 curated core (re-checking leakage + rebuilding Phase 3 metadata & messages)
    for fn, default_sp in (("train_v10.jsonl", "train"), ("val_v10.jsonl", "val")):
        for line in (V10_DIR / fn).read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            stats["v10_read"] += 1
            raw_txt = V10.strip_variant_suffix(str(row.get("source_text") or row.get("canonical_text") or ""))
            ek = hashlib.sha256(V10.norm_exact_text(raw_txt).encode("utf-8")).hexdigest()
            if ek in seen_exact:
                stats["v10_dedup_dropped"] += 1
                continue
            lk = _check_leak(raw_txt)
            if lk:
                stats["v10_holdout_excluded"] += 1
                continue
            seen_exact.add(ek)
            is_neg = not bool(row.get("positive_label", True))
            ir = row.get("gold_compact_output") or {}
            prov_raw = str(row.get("provenance_tag") or "")
            prov_p3 = "OBSERVED_MODEL_FAILURE" if prov_raw == "OBSERVED_MODEL_FAILURE" else "SYNTHETIC_VERIFIED_AUGMENTATION"
            norm_txt, exp, err = _verify_p3(
                raw_text=raw_txt,
                v9_ir=ir,
                provenance_tag=prov_p3,
                failure_stage_recovered=str(row.get("problem_family_id") or "V10_CARRYOVER"),
                source_run_id="datasets-v10-carryover",
                is_negative_refusal=is_neg,
            )
            if err or not exp or not norm_txt:
                stats[f"v10_drop:{(err or '').split(':')[0]}"] += 1
                continue
            # Preserve exact V10 provenance label for V9 clean carryovers in row metadata
            display_prov = prov_raw if prov_raw in ("V9_CURATED_CLEAN", "OBSERVED_MODEL_FAILURE") else "SYNTHETIC_VERIFIED_AUGMENTATION"
            sgid = str(row.get("split_group_id") or f"grp_{hashlib.sha256(V10.skeleton_key(raw_txt).encode('utf-8')).hexdigest()[:20]}")
            if default_sp == "val":
                preserved_val_groups.add(sgid)
            promoted_experiences.append(exp)
            built = V10._build_training_row(
                sample_id=f"v11_{row.get('sample_id')}",
                split=default_sp,
                dataset_source=str(row.get("dataset_source") or "v10_carryover"),
                provenance_tag=display_prov,
                problem_family_id=str(row.get("problem_family_id") or "V10_CLEAN"),
                source_text=raw_txt,
                canonical_text=norm_txt,
                positive_label=not is_neg,
                ambiguity_status=str(row.get("ambiguity_status") or ("AMBIGUOUS_INPUT" if is_neg else "UNAMBIGUOUS_VALID")),
                v9_ir=exp["gold_compact_ir"],
                answers=(exp.get("oracle_result") or {}).get("answers") or {},
                experience_record=exp,
                split_group_id=sgid,
            )
            built["correction_class"] = exp["correction_class"]
            built["capability_tags"] = exp["capability_tags"]
            all_rows_pool.append(built)
            stats[f"v10_kept:{display_prov}"] += 1

    print(f"[V10 Carryover] kept={sum(v for k, v in stats.items() if k.startswith('v10_kept:'))}, dropped_leak={stats['v10_holdout_excluded']}")

    # 4. Harvest GENUINE OBSERVED_MODEL_FAILURE records from UNUSED unlocked dev pools using BOTH Original AxoV10 & AxoV9
    dev_pool = V10._iter_unlocked_dev_pools()
    LSR.ensure_local_slm_provisioned(allow_download=False)
    rt = LSR.LocalSlmRuntime()

    v10_spec_ok = (AXO_SLM_HOME / "models" / LSR.V10_EXPERIMENTAL_MODEL_KEY / "model_spec.json").is_file()
    # Prioritize unused dev pool items matching harder / regression-prone constructs first
    unused_candidates: list[tuple[int, str, dict[str, Any]]] = []
    for pid, item in dev_pool:
        raw_txt = V10.strip_variant_suffix(item["text"])
        ek = hashlib.sha256(V10.norm_exact_text(raw_txt).encode("utf-8")).hexdigest()
        if ek in seen_exact:
            continue
        if _check_leak(raw_txt):
            stats["dev_holdout_excluded"] += 1
            continue
        norm_p = normalize_for_slm_grounding(raw_txt, normalizer_version="v4").canonical_text
        ctx_p = build_compact_clause_context(norm_p)
        gold_v9, map_err = _typed_facts_to_v9_dict_p3(item["payload"], ctx_p)
        if map_err or gold_v9 is None:
            stats[f"dev_unmapped:{(map_err or '').split(':')[0]}"] += 1
            continue
        preds = {r.get("p") for r in (gold_v9.get("r") or []) if isinstance(r, dict)}
        p_res = parse_geometry_problem_locally(raw_txt)
        is_parser_fail = str(getattr(p_res, "status", "")) != "LOCAL_PARSE_COMPLETE"
        prio = 0
        if is_parser_fail:
            prio -= 10
        if preds & {"face_perp", "height", "trap", "iso_trap", "rhom", "para", "proj", "dihed", "area", "vol"}:
            prio -= 5
        unused_candidates.append((prio, pid, {"item": item, "gold_v9": gold_v9, "is_parser_fail": is_parser_fail}))

    unused_candidates.sort(key=lambda x: x[0])
    print(f"[Dev Pool Unused] verifiable candidates={len(unused_candidates)}; probing AxoV10 + AxoV9 (cap=60)...")

    probed = 0
    obs_harvested = 0
    obs_by_model = collections.Counter()
    for _prio, pid, entry in unused_candidates:
        if probed >= 60 or obs_harvested >= 40:
            break
        raw_txt = V10.strip_variant_suffix(entry["item"]["text"])
        ek = hashlib.sha256(V10.norm_exact_text(raw_txt).encode("utf-8")).hexdigest()
        if ek in seen_exact:
            continue
        gold_v9 = entry["gold_v9"]
        # Verify gold deterministically BEFORE probing SLM
        norm_txt, exp, err = _verify_p3(
            raw_text=raw_txt,
            v9_ir=gold_v9,
            provenance_tag="OBSERVED_MODEL_FAILURE",
            failure_stage_recovered="RELATION_EXTRACTION_FAILURE",
            source_run_id=f"dev_harvest:{pid}",
            is_negative_refusal=False,
        )
        if err or not exp or not norm_txt:
            stats[f"dev_gold_invalid:{(err or '').split(':')[0]}"] += 1
            continue

        gold_ans = (exp.get("oracle_result") or {}).get("answers") or {}
        probed += 1
        failed_models: list[str] = []
        fail_stage = "RELATION_EXTRACTION_FAILURE"

        models_to_probe = [(LSR.V9_LOCAL_SLM_MODEL_KEY, "v9_dict", "AxoV9")]
        if v10_spec_ok:
            models_to_probe.insert(0, (LSR.V10_EXPERIMENTAL_MODEL_KEY, "compact_tuple_v10", "AxoV10"))

        for mkey, wf, mlabel in models_to_probe:
            try:
                slm_res = run_local_slm_extraction(
                    raw_txt,
                    model_key=mkey,
                    runtime=rt,
                    allow_download=False,
                    use_cache=False,
                    closure_mode=V9_CLOSURE_MODE,
                    wire_format=wf,
                )
                m_fail = not getattr(slm_res, "is_accepted", False)
                if not m_fail and slm_res.typed_facts:
                    off = A4.run_typed_fact_next_v2_route(slm_res.typed_facts)
                    ans = (off.route_d or {}).get("answers") or {}
                    m_fail = (str(getattr(off, "status", "")) != "SERVED") or (len(ans) < len(gold_ans))
                else:
                    fail_stage = V10._classify_failure_stage(raw_txt, gold_v9, slm_res)
            except Exception:
                m_fail = True
                fail_stage = "CONTEXT_OR_RUNTIME_FAILURE"
            if m_fail:
                failed_models.append(mlabel)
                obs_by_model[mlabel] += 1

        if not failed_models:
            stats["dev_solved_by_all_probed"] += 1
            continue

        # Re-build exp cleanly with observed stage & provenance tag
        norm_txt, exp, err = _verify_p3(
            raw_text=raw_txt,
            v9_ir=gold_v9,
            provenance_tag="OBSERVED_MODEL_FAILURE",
            failure_stage_recovered=fail_stage,
            source_run_id=f"observed_fail:{'+'.join(failed_models)}:{pid}",
            is_negative_refusal=False,
        )
        if err or not exp or not norm_txt:
            continue
        seen_exact.add(ek)
        promoted_experiences.append(exp)
        sgid = f"grp_{hashlib.sha256(V10.skeleton_key(raw_txt).encode('utf-8')).hexdigest()[:20]}"
        built = V10._build_training_row(
            sample_id=f"v11_obs_{obs_harvested:04d}",
            split="pending",
            dataset_source=f"observed_failure_{'+'.join(failed_models)}",
            provenance_tag="OBSERVED_MODEL_FAILURE",
            problem_family_id=f"OBS_{entry['item']['family'][:32]}",
            source_text=raw_txt,
            canonical_text=norm_txt,
            positive_label=True,
            ambiguity_status="UNAMBIGUOUS_VALID",
            v9_ir=exp["gold_compact_ir"],
            answers=gold_ans,
            experience_record=exp,
            split_group_id=sgid,
        )
        built["correction_class"] = exp["correction_class"]
        built["capability_tags"] = exp["capability_tags"]
        all_rows_pool.append(built)
        obs_harvested += 1
        stats[f"obs_class:{exp['correction_class']}"] += 1

    rt.shutdown()
    LSR.shutdown_global_local_slm_runtimes()
    print(f"[Observed Failure Harvest] probed={probed} harvested={obs_harvested} by_model={dict(obs_by_model)}", flush=True)

    # 5. Synthesize oracle-verified Phase 3 capabilities & AxoV10 regression repair rows
    syn_cands = _synthesize_phase3_augmentations()
    syn_promoted = 0
    for sc in syn_cands:
        raw_txt = sc["text"]
        ek = hashlib.sha256(V10.norm_exact_text(raw_txt).encode("utf-8")).hexdigest()
        if ek in seen_exact:
            continue
        lk = _check_leak(raw_txt)
        if lk:
            print(f"[WARN] synthetic {sc['id']} excluded by holdout {lk}")
            stats["syn_holdout_excluded"] += 1
            continue
        is_neg = not bool(sc["positive"])
        norm_txt, exp, err = _verify_p3(
            raw_text=raw_txt,
            v9_ir=sc["v9_ir"],
            provenance_tag="SYNTHETIC_VERIFIED_AUGMENTATION",
            failure_stage_recovered=sc["stage"],
            source_run_id=f"phase3_synth:{sc['id']}",
            is_negative_refusal=is_neg,
        )
        if err or not exp or not norm_txt:
            print(f"[WARN] synthetic {sc['id']} rejected: {err}")
            stats[f"syn_rejected:{(err or '').split(':')[0]}"] += 1
            continue
        seen_exact.add(ek)
        promoted_experiences.append(exp)
        built = V10._build_training_row(
            sample_id=f"v11_{sc['id']}",
            split="pending",
            dataset_source="synthetic_verified_augmentation_p3",
            provenance_tag="SYNTHETIC_VERIFIED_AUGMENTATION",
            problem_family_id=sc["family"],
            source_text=raw_txt,
            canonical_text=norm_txt,
            positive_label=not is_neg,
            ambiguity_status="UNAMBIGUOUS_VALID" if not is_neg else "MISSING",
            v9_ir=exp["gold_compact_ir"],
            answers=(exp.get("oracle_result") or {}).get("answers") or {},
            experience_record=exp,
            split_group_id=sc["split_group_id"],
        )
        built["correction_class"] = exp["correction_class"]
        built["capability_tags"] = exp["capability_tags"]
        all_rows_pool.append(built)
        syn_promoted += 1
        stats[f"syn_class:{exp['correction_class']}"] += 1

    print(f"[Synthetic P3 Augmentation] promoted={syn_promoted}")

    # 6. Quarantine checks (both V10 legacy & Phase 3 strict quarantine checks)
    q_p2 = V10.run_quarantine_checks()
    q_p3 = _run_p3_quarantine_checks()
    print(f"[Quarantine Gate] p2_tested={len(q_p2)} p3_tested={len(q_p3)} quarantined=ALL unverified_promoted=0")

    # 7. Group-split pending Phase 3 rows cleanly (preserving V10 train/val group boundaries!)
    pending_groups: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    train_rows: list[dict[str, Any]] = []
    val_rows: list[dict[str, Any]] = []

    for r in all_rows_pool:
        if r["split"] == "train":
            train_rows.append(r)
        elif r["split"] == "val":
            val_rows.append(r)
        else:
            if r["split_group_id"] in preserved_val_groups:
                r["split"] = "val"
                val_rows.append(r)
            else:
                pending_groups[r["split_group_id"]].append(r)

    rng = random.Random(20261204)
    p_gids = list(pending_groups.keys())
    rng.shuffle(p_gids)
    # Keep 20% of new groups in val_v11, ensuring both observed and synthetic classes appear in train_v11 & val_v11
    n_new_val = max(1 if len(p_gids) >= 5 else 0, round(0.20 * len(p_gids)))
    for idx, gid in enumerate(p_gids):
        target_list = val_rows if idx < n_new_val else train_rows
        sp = "val" if idx < n_new_val else "train"
        for r in pending_groups[gid]:
            r["split"] = sp
        target_list.extend(pending_groups[gid])

    # 8. Assert ZERO leakage between train/val and ALL holdouts
    train_exact = {hashlib.sha256(V10.norm_exact_text(r["source_text"]).encode("utf-8")).hexdigest() for r in train_rows}
    val_exact = {hashlib.sha256(V10.norm_exact_text(r["source_text"]).encode("utf-8")).hexdigest() for r in val_rows}
    train_skel = {r["split_group_id"] for r in train_rows}
    val_skel = {r["split_group_id"] for r in val_rows}
    assert not (train_exact & val_exact), "Train/Val exact overlap!"
    assert not (train_skel & val_skel), "Train/Val split_group overlap!"
    for r in train_rows + val_rows:
        lk = _check_leak(r["source_text"])
        if lk:
            raise AssertionError(f"Holdout leakage detected in final V11 row {r['sample_id']}: {lk}")

    # 9. Write datasets_v11 files
    v11_train_p = V11_DIR / "train_v11.jsonl"
    v11_val_p = V11_DIR / "val_v11.jsonl"
    v11_corr_p = V11_DIR / "corrective_experiences_v11.jsonl"
    v11_man_p = V11_DIR / "dataset_manifest_v11.json"

    v11_train_p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in train_rows) + "\n", encoding="utf-8")
    v11_val_p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in val_rows) + "\n", encoding="utf-8")
    v11_corr_p.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in promoted_experiences) + "\n", encoding="utf-8")

    # Verify V9 & V10 untouched
    preserved_after = {
        "v9_train": _sha256_file(V9_DIR / "train_v9.jsonl"),
        "v9_val": _sha256_file(V9_DIR / "val_v9.jsonl"),
        "v10_train": _sha256_file(V10_DIR / "train_v10.jsonl"),
        "v10_val": _sha256_file(V10_DIR / "val_v10.jsonl"),
        "v10_corr": _sha256_file(V10_DIR / "corrective_experiences_v10.jsonl"),
    }
    if preserved_before != preserved_after:
        raise RuntimeError("Preserved dataset checksum changed unexpectedly!")

    prov_counts_all = collections.Counter(r["provenance_tag"] for r in train_rows + val_rows)
    class_counts_all = collections.Counter(r.get("correction_class", "unknown") for r in train_rows + val_rows)
    fam_counts = collections.Counter(r["problem_family_id"] for r in train_rows + val_rows)

    manifest = {
        "schema_version": "axo-datasets-v11-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "datasets_v9_and_v10_preserved_unmutated": True,
        "preserved_sha256s": preserved_after,
        "phase3_holdout_lock_verified_sha256": p3_actual_sha,
        "output_paths_redacted": {
            "train_v11": _redact(v11_train_p),
            "val_v11": _redact(v11_val_p),
            "corrective_experiences_v11": _redact(v11_corr_p),
        },
        "counts": {
            "train_rows": len(train_rows),
            "val_rows": len(val_rows),
            "total_rows": len(train_rows) + len(val_rows),
            "unique_split_groups": len({r["split_group_id"] for r in train_rows + val_rows}),
            "unique_problem_families": len(fam_counts),
            "provenance_breakdown": dict(prov_counts_all),
            "correction_class_breakdown": dict(class_counts_all),
            "newly_harvested_observed_failures": obs_harvested,
            "newly_harvested_by_model": dict(obs_by_model),
            "newly_promoted_synthetic_p3": syn_promoted,
            "quarantined_tested_p2_and_p3": len(q_p2) + len(q_p3),
            "quarantined_promoted_to_dataset": 0,
        },
        "leakage_audit": {
            "holdout_suites_checked": sorted(holdout_texts_by_suite.keys()),
            "exact_overlaps": 0,
            "skeleton_overlaps": 0,
            "train_val_overlap": 0,
            "zero_leakage_verified": True,
        },
        "quarantine_receipts": q_p3,
        "pipeline_stats": dict(stats),
    }
    v11_man_p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    MANIFEST_OUT.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("DATASET_V11_BUILT:", json.dumps(manifest["counts"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
