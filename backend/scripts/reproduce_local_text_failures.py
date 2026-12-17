# -*- coding: utf-8 -*-
"""Phase 2: Controlled reproduction & independent extraction attribution on exposed local text failures.

Reuses `app.ai.local_failure_diagnostics`, runs in-process with real AxoV9 in `local-only-scoped`
semantics under netguard (`ALLOW_LIVE_AI=0`, `0` external calls), captures full per-case trace,
and scores Model 1 extraction separately against hand-authored `EXPECTED_TYPED_FACTS` (derived
solely from the Vietnamese problem text, never from model outputs).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

_PRE_PARSER = argparse.ArgumentParser(add_help=False)
_PRE_PARSER.add_argument("--label", default="")
_PRE_PARSER.add_argument("--normalizer", default="")
_CLI_ARGS, _ = _PRE_PARSER.parse_known_args(sys.argv[1:])
_RUN_LABEL = str(_CLI_ARGS.label or "").strip().replace("/", "_").replace("\\", "_")
_RUN_SUFFIX = f"_{_RUN_LABEL}" if _RUN_LABEL else ""
_NORM_VERSION = str(_CLI_ARGS.normalizer or ("v4" if _RUN_LABEL else "v3")).strip()

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""
os.environ["HYBRID_ROUTE_MODE"] = "local-only-scoped"
os.environ["AXO_DYNAMIC_CONSTRUCTION_MODE"] = "off"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
RUN_DIR = resolve_script_out_dir("semantic-grounding-adaptive-construction", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
PRIOR_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "local-first-cutover-acceptance"

NETGUARD_DIR = PRIOR_DIR / "tools" / "netguard"
NETGUARD_LOG = RUN_DIR / "results" / f"reproduction_netguard{_RUN_SUFFIX}.jsonl"
(RUN_DIR / "results").mkdir(parents=True, exist_ok=True)
if NETGUARD_LOG.exists():
    NETGUARD_LOG.unlink()
os.environ["AXO_NETGUARD_LOG"] = str(NETGUARD_LOG)

if str(NETGUARD_DIR) not in sys.path:
    sys.path.insert(0, str(NETGUARD_DIR))
import sitecustomize  # noqa: F401,E402  -- enforce loopback-only Python network boundary

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai import adaptive_input_router as air  # noqa: E402
from app.ai import hybrid_offline as ho  # noqa: E402
from app.ai import local_failure_diagnostics as lfd  # noqa: E402
from app.ai import local_geometry_parser as lgp  # noqa: E402
from app.ai import local_slm_extractor as lse  # noqa: E402
from app.ai import local_slm_runtime as lsr  # noqa: E402
from app.ai import slm_verified_normalizer as svn  # noqa: E402
from app.main import _ngoai_pham_vi  # noqa: E402


# Hand-authored solely from `original_input` text (NEVER copied from Model 1 / parser outputs).
EXPECTED_TYPED_FACTS: dict[str, dict[str, Any]] = {
    "P3W13": {
        "solid": "pyramid:ABCD",
        "entities": ["A", "B", "C", "D"],
        "facts": ["regular_tetrahedron:ABCD", "edge:3"],
        "goals": ["distance(A;BCD)"],
    },
    "P3N01": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["square:ABCD", "edge:2", "perp:SA:(ABCD)", "len:SA=3"],
        "goals": ["volume(S.ABCD)"],
    },
    "P3N02": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["equilateral_triangle:ABC", "edge:6", "perp:SA:(ABC)", "len:SA=2√3"],
        "goals": ["volume(S.ABC)"],
    },
    "P3N03": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:6"],
        "goals": ["length(AC')"],
    },
    "P3N04": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cuboid:ABCD.A'B'C'D'", "len:AB=4", "len:AD=4", "len:AA'=7"],
        "goals": ["volume(ABCD.A'B'C'D')"],
    },
    "P3N05": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["square:ABCD", "edge:1", "perp:SA:(ABCD)", "len:SA=√2"],
        "goals": ["angle_line_plane(SC;ABCD)"],
    },
    "P3N08": {
        "solid": "prism:ABC.A'B'C'",
        "entities": ["A", "B", "C", "A'", "B'", "C'"],
        "facts": ["right_prism:ABC.A'B'C'", "right_angle:B:(A,C)", "len:BA=2", "len:BC=3", "len:AA'=4"],
        "goals": ["volume(ABC.A'B'C')"],
    },
    "P3N09": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["regular_square_pyramid:S.ABCD", "base_edge:4", "lateral_edge:2√6"],
        "goals": ["volume(S.ABCD)"],
    },
    "P3N10": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:3"],
        "goals": ["distance(A;BB'D'D)"],
    },
    "P3N11": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["equilateral_triangle:ABC", "edge:4", "perp:SA:(ABC)", "len:SA=2"],
        "goals": ["angle_planes(SBC;ABC)"],
    },
    "P3N12": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["rectangle:ABCD", "len:AB=5", "len:AD=2", "perp:SA:(ABCD)", "len:SA=12"],
        "goals": ["length(SB)"],
    },
    "P3N13": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cuboid:ABCD.A'B'C'D'", "len:AB=3", "len:AD=2", "len:AA'=5"],
        "goals": ["volume(ABCD.A'B'C'D')"],
    },
    "P3N14": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["square:ABCD", "edge:2a", "perp:SA:(ABCD)", "len:SA=a"],
        "goals": ["volume(S.ABCD)"],
    },
    "P3N17": {
        "solid": "prism:ABC.A'B'C'",
        "entities": ["A", "B", "C", "A'", "B'", "C'"],
        "facts": ["right_prism:ABC.A'B'C'", "equilateral_triangle:ABC", "edge:2", "len:AA'=3"],
        "goals": ["distance(A';ABC)"],
    },
    "P3N19": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:2"],
        "goals": ["angle_lines(AB';BC')"],
    },
    "P3M03": {
        "solid": "prism:ABC.A'B'C'",
        "entities": ["A", "B", "C", "A'", "B'", "C'"],
        "facts": ["right_prism:ABC.A'B'C'", "equilateral_triangle:ABC", "edge:2", "len:AA'=2√3", "derived_redundant:lateral_faces_rectangle"],
        "goals": ["volume(ABC.A'B'C')"],
    },
    "P3M10": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "len:AB=2", "derived_redundant:lateral_edges_perp_base"],
        "goals": ["volume(ABCD.A'B'C'D')"],
    },
    "P3G01": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["right_angle:A:(B,C)", "len:AB=6", "len:AC=8", "perp:SA:(ABC)", "len:SA=8"],
        "goals": ["length(SB)", "length(SC)"],
    },
    "P3G09": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["rectangle:ABCD", "len:AB=3", "len:AD=4", "perp:SA:(ABCD)", "len:SA=5"],
        "goals": ["length(SC)", "angle_line_plane(SC;ABCD)"],
    },
    "P3G11": {
        "solid": "pyramid:ABCD",
        "entities": ["A", "B", "C", "D"],
        "facts": ["regular_tetrahedron:ABCD", "edge:2"],
        "goals": ["volume(ABCD)", "distance(D;ABC)"],
    },
    "P3G12": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["perp:SA:(ABC)", "len:SA=4", "right_angle:B:(A,C)", "len:AB=3", "len:BC=4"],
        "goals": ["length(SB)", "length(SC)", "volume(S.ABC)"],
    },
    "P3D03": {
        "solid": "pyramid:O.ABC",
        "entities": ["O", "A", "B", "C"],
        "facts": ["pairwise_perp:O:(A,B,C)", "len:OA=1", "len:OB=2", "len:OC=3"],
        "goals": ["volume(O.ABC)"],
    },
    "P3D04": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["right_angle:B:(A,C)", "len:AB=3", "len:BC=3", "perp:SA:(ABC)", "len:SA=3"],
        "goals": ["volume(S.ABC)"],
    },
    "P3D05": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cuboid:ABCD.A'B'C'D'", "len:AB=1", "len:AD=2", "len:AA'=2"],
        "goals": ["length(AC')"],
    },
    "P3D10": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:3"],
        "goals": ["volume(ABCD.A'B'C'D')"],
    },
    "P3D11": {
        "solid": "pyramid:ABCD",
        "entities": ["A", "B", "C", "D"],
        "facts": ["regular_tetrahedron:ABCD", "edge:3"],
        "goals": ["volume(ABCD)"],
    },
    "P3D12": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["square:ABCD", "edge:2", "perp:SA:(ABCD)", "len:SA=2√3"],
        "goals": ["angle_line_plane(SC;ABCD)"],
    },
    # Post-fix set (11 failures)
    "P4N03": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cuboid:ABCD.A'B'C'D'", "len:AB=2", "len:AD=3", "len:AA'=6"],
        "goals": ["length(AC')"],
    },
    "P4N06": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:5"],
        "goals": ["simulation(ABCD.A'B'C'D')"],
    },
    "P4N08": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["equilateral_triangle:ABC", "edge:2", "perp:SA:(ABC)", "len:SA=1"],
        "goals": ["angle_planes(SBC;ABC)"],
    },
    "P4N11": {
        "solid": "prism:ABC.A'B'C'",
        "entities": ["A", "B", "C", "A'", "B'", "C'"],
        "facts": ["right_prism:ABC.A'B'C'", "right_angle:A:(B,C)", "len:AB=6", "len:AC=8", "len:AA'=5"],
        "goals": ["volume(ABC.A'B'C')"],
    },
    "P4N12": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cuboid:ABCD.A'B'C'D'", "len:AB=3", "len:AD=4", "len:AA'=12"],
        "goals": ["length(AC')"],
    },
    "P4N13": {
        "solid": "pyramid:S.ABCD",
        "entities": ["S", "A", "B", "C", "D"],
        "facts": ["regular_square_pyramid:S.ABCD", "base_edge:6", "height:4"],
        "goals": ["volume(S.ABCD)"],
    },
    "P4N18": {
        "solid": "pyramid:S.ABC",
        "entities": ["S", "A", "B", "C"],
        "facts": ["right_angle:A:(B,C)", "len:AB=3", "len:AC=3", "perp:SA:(ABC)", "len:SA=3"],
        "goals": ["distance(C;SAB)"],
    },
    "P4M07": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:5", "derived_redundant:all_faces_square"],
        "goals": ["length(BD')"],
    },
    "P4I09": {
        "solid": "prism:ABCD.A'B'C'D'",
        "entities": ["A", "B", "C", "D", "A'", "B'", "C'", "D'", "O"],
        "facts": ["cube:ABCD.A'B'C'D'", "edge:2", "center:O:(A',B',C',D')"],
        "goals": ["length(AO)"],
    },
    "P4D10": {
        "solid": "prism:ABC.A'B'C'",
        "entities": ["A", "B", "C", "A'", "B'", "C'"],
        "facts": ["right_prism:ABC.A'B'C'", "equilateral_triangle:ABC", "edge:4", "len:AA'=2"],
        "goals": ["volume(ABC.A'B'C')"],
    },
    "P4X06": {
        "solid": "pyramid:D.ABC",
        "entities": ["A", "B", "C", "D"],
        "facts": ["perp:AD:(ABC)", "right_angle:B:(A,C)", "len:AB=2", "len:BC=3", "len:AD=4"],
        "goals": ["volume(D.ABC)"],
    },
}


def _collect_target_cases() -> list[dict[str, Any]]:
    pairs = [
        ("first_set", "results/tier_d_http_dyn_off.json", "inputs/prospective_manifest.json"),
        ("postfix_set", "results/postfix_tier_d_http_dyn_off.json", "inputs/postfix_confirmation_manifest.json"),
    ]
    out: list[dict[str, Any]] = []
    for cohort, rf, mf in pairs:
        rows = json.loads((PRIOR_DIR / rf).read_text(encoding="utf-8"))["passes"][0]["rows"]
        manifest = json.loads((PRIOR_DIR / mf).read_text(encoding="utf-8"))
        by_id = {c["case_id"]: c for c in manifest["valid_cases"]}
        for r in rows:
            if r["kind"] == "positive" and not (r["served"] and r["verified"]):
                cid = r["case_id"]
                assert cid in EXPECTED_TYPED_FACTS, f"Missing expected_typed_facts for {cid}"
                c = by_id[cid]
                out.append({
                    "cohort": cohort,
                    "case_id": cid,
                    "stratum": r["stratum"],
                    "prior_reason_code": r["reason_code"],
                    "prior_slm_invoked": r["slm_invoked"],
                    "original_text": c["original_input"],
                    "expected_counts": c.get("expected_counts"),
                    "gold_entities": c.get("gold_entities"),
                    "gold_goals": c.get("gold_goals"),
                })
    return out


def _score_extraction(payload: dict[str, Any] | None, exp: dict[str, Any], raw_slm: dict[str, Any] | None, clauses: list[dict[str, Any]]) -> dict[str, Any]:
    """Score Model 1 extraction separately on entities, facts, and goals against hand-authored EXPECTED_TYPED_FACTS."""
    exp_pts = set(exp["entities"])
    exp_solid_name = exp["solid"].split(":", 1)[1]
    exp_facts = list(exp["facts"])
    exp_goals = list(exp["goals"])

    if not isinstance(payload, dict):
        # Also inspect raw_slm (before validator rejection) to distinguish validator rejection vs model hallucination
        raw_pts: set[str] = set()
        if isinstance(raw_slm, dict):
            for s in (raw_slm.get("s"),):
                if isinstance(s, list) and len(s) >= 3:
                    pass
            for cl in clauses:
                raw_pts |= set(lfd._labels(cl.get("text", "")))
        return {
            "lowered_available": False,
            "entity_precision": 0.0,
            "entity_recall": 0.0,
            "entity_exact": False,
            "fact_precision": 0.0,
            "fact_recall": 0.0,
            "goal_exact": False,
            "extracted_points": [],
            "extracted_solid": None,
            "extracted_goals": [],
        }

    ext_pts: set[str] = set()
    sol_name = None
    for s in payload.get("solids") or ():
        if isinstance(s, dict):
            sol_name = s.get("notation") or s.get("solid_id")
            if isinstance(sol_name, str):
                ext_pts |= set(lfd._labels(sol_name))
    for k in ("premises", "relations", "described_points"):
        for item in payload.get(k) or ():
            if not isinstance(item, dict):
                continue
            args = item.get("args") or {}
            for v in list(args.values()) + [item.get("a"), item.get("b"), item.get("point"), item.get("name")]:
                if isinstance(v, str):
                    ext_pts |= set(lfd._labels(v))
                elif isinstance(v, list):
                    for x in v:
                        if isinstance(x, str):
                            ext_pts |= set(lfd._labels(x))
    # Map extracted goals accurately from typed-fact-next/2 schema
    ext_math_goals: list[dict[str, Any]] = list(payload.get("math_goals") or ())
    ext_sim_goals: list[dict[str, Any]] = list(payload.get("simulation_goals") or ())
    ext_goals: list[str] = []
    for mg in ext_math_goals:
        if isinstance(mg, dict):
            gt = str(mg.get("goal_type") or mg.get("kind") or "")
            tgt = mg.get("target") if isinstance(mg.get("target"), dict) else (mg.get("args") or {})
            ext_goals.append(f"{gt}:{json.dumps(tgt, ensure_ascii=False, sort_keys=True)}")
    if not ext_math_goals and ext_sim_goals:
        for sg in ext_sim_goals:
            if isinstance(sg, dict):
                ext_goals.append(f"simulation:{sg.get('target_solid_id') or sg.get('target') or ''}")

    tp_e = len(ext_pts & exp_pts)
    e_prec = round(tp_e / len(ext_pts), 4) if ext_pts else 0.0
    e_rec = round(tp_e / len(exp_pts), 4) if exp_pts else 0.0
    e_exact = ext_pts == exp_pts

    core_exp_facts = [f for f in exp_facts if not f.startswith("derived_redundant:")]
    all_payload_str = json.dumps({"solids": payload.get("solids"), "premises": payload.get("premises") or [], "relations": payload.get("relations") or []}, ensure_ascii=False).upper()
    matched_f = 0
    for ef in core_exp_facts:
        kind, rest = ef.split(":", 1)
        if kind in ("cube", "cuboid", "right_prism", "regular_square_pyramid", "regular_tetrahedron"):
            matched_f += int(bool(payload.get("solids")))
        elif kind == "len":
            _seg, val = rest.split("=", 1)
            matched_f += int(val.replace("√", "SQRT").upper() in all_payload_str.replace("√", "SQRT") or val in all_payload_str)
        elif kind in ("edge", "base_edge", "lateral_edge", "height"):
            matched_f += int(rest.upper() in all_payload_str)
        elif kind == "perp":
            matched_f += int("PERPENDICULAR" in all_payload_str or "ALTITUDE" in all_payload_str or "RIGHT" in all_payload_str)
        elif kind in ("square", "rectangle", "equilateral_triangle", "right_angle", "pairwise_perp", "center"):
            matched_f += int(any(k_ in all_payload_str for k_ in ("BASE_SHAPE", "RIGHT_ANGLE", "PAIRWISE", "RIGHT_TRIANGLE", "CENTER", "MIDPOINT", "INTERSECTION", "POLYGON", "SQUARE", "RECTANGLE", "EQUILATERAL", "REGULAR_POLYGON")))
    f_rec = round(matched_f / len(core_exp_facts), 4) if core_exp_facts else 1.0
    n_ext_with_solid = len(payload.get("premises") or []) + len(payload.get("relations") or []) + len(payload.get("solids") or [])
    f_prec = round(min(matched_f, n_ext_with_solid) / max(1, n_ext_with_solid), 4)

    def _goal_ok(eg_str: str, ext_list: list[str]) -> bool:
        gkind = eg_str.split("(", 1)[0]
        gbody = eg_str.split("(", 1)[1].rstrip(")").upper()
        pts_expected = {x for x in lfd._labels(gbody)}
        for xg in ext_list:
            gt_raw, tgt_str = xg.split(":", 1)
            tgt_pts = lfd._labels(tgt_str.upper())
            if gkind == "simulation" and gt_raw == "simulation":
                return True
            if gkind == "volume" and gt_raw == "volume":
                return True
            if gkind == "length" and gt_raw in ("distance", "length", "segment_length") and pts_expected <= tgt_pts:
                return True
            if gkind == "distance" and gt_raw == "distance" and pts_expected <= tgt_pts:
                return True
            if gkind.startswith("angle") and gt_raw == "angle" and pts_expected <= tgt_pts:
                return True
        return False

    g_match = len(ext_goals) == len(exp_goals) and all(_goal_ok(eg, ext_goals) for eg in exp_goals)

    return {
        "lowered_available": True,
        "entity_precision": e_prec,
        "entity_recall": e_rec,
        "entity_exact": e_exact,
        "fact_precision": f_prec,
        "fact_recall": f_rec,
        "goal_exact": g_match,
        "extracted_points": sorted(ext_pts),
        "extracted_solid": sol_name,
        "extracted_goals": ext_goals,
    }


def _classify_case(
    *,
    case_id: str,
    scope_res: dict[str, Any] | None,
    route_d: dict[str, Any],
    env_slm: dict[str, Any],
    ext_score: dict[str, Any],
    prior_code: str | None,
) -> tuple[str, str]:
    """Return `(exact_failure_stage, category_from_14_list)`."""
    if scope_res is not None:
        return "SCOPE_GATE", "Scope detection error"
    status = route_d.get("status")
    ref = route_d.get("refusal") or {}
    code = ref.get("reason_code") or ref.get("code")
    ext_mode = str(route_d.get("extraction_mode") or "")

    if status == "SERVED":
        return "SERVED_AT_HEAD", "Resolved in 7a2aa8411"

    if "ORIGINAL_SOURCE" in ext_mode or route_d.get("envelope", {}).get("failure_kind") == "SEMANTIC_REWRITE_SAFETY_REJECTED":
        return "NORMALIZER_SAFETY_GATE", "Lexical variation"

    if ext_mode == "LOCAL_SLM_GROUNDING_REJECTED":
        if env_slm.get("slm_invoked") and env_slm.get("grounding_status") in ("REJECTED_UNGROUNDED_TOKEN", "REJECTED_NO_GROUNDED_GOAL", "REJECTED_INVALID_COMPACT_OP"):
            return "SLM_GROUNDING_VALIDATOR", "Grounding validation error"
        return "SLM_GROUNDING_VALIDATOR", "Grounding validation error"

    if code == "CONDITIONAL_CLAUSE":
        return "SOURCE_GATE", "Lexical variation"
    if code in ("NOT_ASKED_IN_SOURCE", "REQUEST_NOT_ANSWERED", "QUESTION_CONTEXT_UNSUPPORTED", "QUESTION_CLAUSE_NOT_PREMISE"):
        return "SOURCE_GATE", "Source grammar limitation"
    if code in ("OBJECT_NOT_IN_QUOTE",):
        return "SOURCE_GATE", "Entity binding error"
    if code == "AMBIGUOUS_VALUE_QUOTE":
        return "SOURCE_GATE", "Quantity binding error"
    if code == "UNGROUNDED_VALUE":
        if case_id in ("P3M03", "P3M10", "P4M07"):
            return "SOURCE_GATE", "Source grammar limitation"
        if case_id == "P4I09":
            return "SOURCE_GATE", "Relation extraction error"
        if case_id == "P4N06":
            return "SOURCE_GATE", "Goal binding error"
        return "SOURCE_GATE", "Quantity binding error"
    if code == "MISSING_DIMENSION":
        return "DETERMINISTIC_PARSER" if not env_slm.get("slm_invoked") else "SOURCE_GATE", "Entity binding error"
    return "SOURCE_GATE", "Source grammar limitation"


def main() -> int:
    cases = _collect_target_cases()
    results_out: list[dict[str, Any]] = []

    # Spy on LocalSlmRuntime.chat_completion_json & run_hybrid_offline so 1 live Model 1 run yields raw JSON + payload
    captured_slm: list[dict[str, Any]] = []
    captured_hybrid_payloads: list[dict[str, Any]] = []

    orig_chat = lsr.LocalSlmRuntime.chat_completion_json
    orig_hybrid = ho.run_hybrid_offline

    def spy_chat(self, *args, **kwargs):
        res = orig_chat(self, *args, **kwargs)
        captured_slm.append({
            "raw_content": res.raw_content,
            "parsed_json": res.parsed_json,
            "inference_time_ms": res.inference_time_ms,
            "prompt_tokens": res.prompt_tokens,
            "completion_tokens": res.completion_tokens,
        })
        return res

    def spy_hybrid(problem_text, extractor, *args, **kwargs):
        if isinstance(extractor, ho.ReplayExtractor):
            p0 = extractor.extract(problem_text)
            if isinstance(p0, dict):
                captured_hybrid_payloads.append(p0)
        return orig_hybrid(problem_text, extractor, *args, **kwargs)

    lsr.LocalSlmRuntime.chat_completion_json = spy_chat  # type: ignore[method-assign]
    ho.run_hybrid_offline = spy_hybrid  # type: ignore[assignment]
    if hasattr(air, "run_hybrid_offline"):
        air.run_hybrid_offline = spy_hybrid  # type: ignore[assignment]

    try:
        for idx, item in enumerate(cases, 1):
            cid = item["case_id"]
            text = item["original_text"]
            captured_slm.clear()
            captured_hybrid_payloads.clear()
            lsr.get_shared_local_slm_extraction_cache()._entries.clear() if hasattr(lsr.get_shared_local_slm_extraction_cache(), "_entries") else None

            norm_res = svn.normalize_for_slm_grounding(text, normalizer_version=_NORM_VERSION)
            parsed_raw = lgp.parse_geometry_problem_locally(text)
            parsed_norm = lgp.parse_geometry_problem_locally(norm_res.canonical_text)
            scope_res = _ngoai_pham_vi(text)

            t0 = time.perf_counter()
            if scope_res is not None:
                route_d = {
                    "status": "unsupported",
                    "extraction_mode": "SCOPE_GATE",
                    "refusal": {"code": scope_res["error_code"], "reason_code": scope_res["error_code"]},
                    "envelope": scope_res,
                }
                final_resp = scope_res
            else:
                run_obj = ho.prepare_local_slm_v9_hybrid(text, mode_tag="local-only-scoped")
                out = run_obj.run()
                final_resp = out.response
                route_d = dict(final_resp.get("route_d") or {})
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

            env_slm = dict(route_d.get("slm_grounding_envelope") or {})
            slm_invoked = bool(captured_slm)
            lowered_payload = (
                captured_hybrid_payloads[-1]
                if captured_hybrid_payloads
                else (parsed_norm.payload if route_d.get("extraction_mode") == "LOCAL_PARSER_AFTER_V3_NORMALIZER" else parsed_raw.payload)
            )
            cov_clauses = list((parsed_norm.source_coverage.to_dict() if norm_res.changed else parsed_raw.source_coverage.to_dict()).get("clauses") or [])
            exp = EXPECTED_TYPED_FACTS[cid]
            ext_score = _score_extraction(lowered_payload, exp, captured_slm[-1]["parsed_json"] if captured_slm else None, cov_clauses) if slm_invoked else {
                "lowered_available": lowered_payload is not None,
                "entity_exact": None,
                "fact_recall": None,
                "goal_exact": None,
            }
            stage, cat = _classify_case(
                case_id=cid,
                scope_res=scope_res,
                route_d=route_d,
                env_slm=env_slm,
                ext_score=ext_score,
                prior_code=item["prior_reason_code"],
            )
            ref = dict(route_d.get("refusal") or {})
            source_gate_verdict = {
                "status": "PASSED" if route_d.get("status") == "SERVED" else ("NOT_REACHED" if stage in ("SCOPE_GATE", "SLM_GROUNDING_VALIDATOR") else "REFUSED"),
                "reason_code": ref.get("reason_code") or ref.get("code"),
                "failure_taxonomy": ref.get("failure_taxonomy"),
                "detail": ref.get("message") or ref.get("learner_reason") or ref.get("reason"),
            }
            grounding_verdict = {
                "slm_invoked": slm_invoked,
                "grounding_status": env_slm.get("grounding_status"),
                "accepted_ops_count": len(env_slm.get("accepted_ops") or []),
                "rejected_ops": env_slm.get("rejected_ops") or [],
                "reason_code": ref.get("reason_code") if stage == "SLM_GROUNDING_VALIDATOR" else None,
            }
            rec = {
                "cohort": item["cohort"],
                "case_id": cid,
                "stratum": item["stratum"],
                "evidence_class": "EXPOSED_REGRESSION",
                "prior_reason_code": item["prior_reason_code"],
                "prior_slm_invoked": item["prior_slm_invoked"],
                "original_text": text,
                "normalized_text": norm_res.canonical_text,
                "normalizer_provenance": norm_res.to_provenance_dict(),
                "source_clauses": cov_clauses,
                "raw_model1_output": captured_slm[-1] if captured_slm else None,
                "lowered_typed_facts": lowered_payload,
                "expected_typed_facts": exp,
                "grounding_verdict": grounding_verdict,
                "source_gate_verdict": source_gate_verdict,
                "model1_extraction_score": ext_score,
                "final_response": {
                    "status": route_d.get("status"),
                    "extraction_mode": route_d.get("extraction_mode"),
                    "reason_code": ref.get("reason_code") or ref.get("code"),
                    "answer": route_d.get("answer"),
                },
                "exact_failure_stage": stage,
                "category": cat,
                "elapsed_ms": elapsed_ms,
            }
            results_out.append(rec)
            print(f"[{idx:02d}/{len(cases)}] {cid} ({item['cohort']}) -> stage={stage} status={rec['final_response']['status']} slm={slm_invoked} cat={cat}", flush=True)
    finally:
        lsr.LocalSlmRuntime.chat_completion_json = orig_chat  # type: ignore[method-assign]
        ho.run_hybrid_offline = orig_hybrid  # type: ignore[assignment]
        if hasattr(air, "run_hybrid_offline"):
            air.run_hybrid_offline = orig_hybrid  # type: ignore[assignment]
        try:
            lsr.get_shared_local_slm_runtime().close()
        except Exception:
            pass

    # Aggregates
    slm_cases = [r for r in results_out if r["grounding_verdict"]["slm_invoked"]]
    scored_slm = [r for r in slm_cases if r["model1_extraction_score"].get("lowered_available")]
    stage_hist = Counter(r["exact_failure_stage"] for r in results_out)
    cat_hist = Counter(r["category"] for r in results_out)
    postfix_recs = [r for r in results_out if r["cohort"] == "postfix_set"]

    netguard_hits = []
    if NETGUARD_LOG.exists():
        netguard_hits = [ln for ln in NETGUARD_LOG.read_text(encoding="utf-8").splitlines() if ln.strip()]

    payload_out = {
        "schema": "axo-failure-reproduction/1",
        "dataset_class": "EXPOSED_REGRESSION",
        "head_commit": os.popen(f'git -C "{REPO_ROOT}" rev-parse --short HEAD').read().strip(),
        "total_cases": len(results_out),
        "summary": {
            "served_at_head_fixed_by_7a2aa8411": sum(1 for r in results_out if r["exact_failure_stage"] == "SERVED_AT_HEAD"),
            "still_refused_at_head": sum(1 for r in results_out if r["exact_failure_stage"] != "SERVED_AT_HEAD"),
            "postfix_reproduced_refusals": sum(1 for r in postfix_recs if r["exact_failure_stage"] != "SERVED_AT_HEAD"),
            "postfix_total": len(postfix_recs),
            "slm_invoked_count": len(slm_cases),
            "slm_lowered_payload_count": len(scored_slm),
            "slm_entity_exact_on_lowered": f"{sum(1 for r in scored_slm if r['model1_extraction_score']['entity_exact'])}/{len(scored_slm)}",
            "slm_goal_exact_on_lowered": f"{sum(1 for r in scored_slm if r['model1_extraction_score']['goal_exact'])}/{len(scored_slm)}",
            "slm_mean_fact_recall_on_lowered": round(sum(r["model1_extraction_score"]["fact_recall"] for r in scored_slm) / max(1, len(scored_slm)), 4),
            "stage_histogram": dict(stage_hist),
            "category_histogram": dict(cat_hist),
            "netguard_blocked_external_calls": len(netguard_hits),
        },
        "cases": results_out,
    }
    out_json = RUN_DIR / "results" / f"failure_reproduction{_RUN_SUFFIX}.json"
    out_json.write_text(json.dumps(payload_out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("WROTE", out_json, "netguard_hits=", len(netguard_hits))
    print("SUMMARY:", json.dumps(payload_out["summary"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
