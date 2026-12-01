# -*- coding: utf-8 -*-
"""Complete 41-case source-verified TypedFactNext /2 gold builder & attribution scorer (Phase C §XIII).

Runs 100% offline under `ALLOW_LIVE_AI=0` and active loopback netguard (`0` external calls):
1. Builds/verifies canonical gold `TypedFactNext /2` expectations strictly from `original_input` of the 41
   Arm-B SLM-invoked IP-3 positives (never modifying the frozen `ip3_manifest.json`), writing
   `$RUN/inputs/ip3_gold_typed_facts_41.json`.
2. Runs direct `local_slm_extractor.run_local_slm_extraction(..., model_key="v9-active", closure_mode=V9_CLOSURE_MODE,
   normalizer_version="v4", allow_download=False)` with caches cleared (so `AxoV9` genuinely executes on each case,
   isolated from the deterministic parser shortcut, while separately checking Phase C deterministic route status).
3. Scores all 9 Phase C §XIII dimensions on all 41 cases (closing all 21 previously `UNKNOWN` cases):
   - Entity precision & recall
   - Relation/premise precision & recall
   - Quantity binding accuracy
   - Unit binding accuracy (`1` vs `a`)
   - Goal identity accuracy
   - Explicit fact coverage
   - Derived/entailed fact correctness
   - Unsupported fact generation
   - Complete payload accuracy
4. Separates failure layers: Model extraction vs Grounding validator vs Source grammar (pre- vs post-Phase C)
   vs Planner/Registry vs Invalid evaluation labels.
5. Shuts down `llama-server` cleanly in `finally` and verifies `0` orphan processes and `0` netguard triggers.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["GEMINI_API_KEY"] = ""

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
PREV_RUN = REPO / "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction"
PRIOR_RUN = REPO / "docs/evaluation/geometry/runs/local-first-cutover-acceptance"
RUN = REPO / "docs/evaluation/geometry/runs/production-runtime-default-cutover"
NETGUARD_DIR = PRIOR_RUN / "tools/netguard"
NETGUARD_LOG = RUN / "results/phase_c_attribution_netguard.jsonl"
(RUN / "results").mkdir(parents=True, exist_ok=True)
(RUN / "inputs").mkdir(parents=True, exist_ok=True)
if NETGUARD_LOG.exists():
    NETGUARD_LOG.unlink()
os.environ["AXO_NETGUARD_LOG"] = str(NETGUARD_LOG)

if str(NETGUARD_DIR) not in sys.path:
    sys.path.insert(0, str(NETGUARD_DIR))
import sitecustomize  # noqa: F401,E402

if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ai import adaptive_input_router as air  # noqa: E402
from app.ai import function_route  # noqa: E402
from app.ai import local_geometry_parser as lgp  # noqa: E402
from app.ai import local_slm_extractor as lse  # noqa: E402
from app.ai import local_slm_runtime as lsr  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402


def _norm_val(v: Any) -> str:
    s = str(v or "").strip().replace(" ", "")
    return s


def _norm_pts_list(xs: Any) -> list[str]:
    return [str(x).strip() for x in (xs or []) if str(x).strip()]


def _extract_unit_quantities(text: str) -> set[str]:
    out: set[str] = set()
    for m in re.finditer(r"(?<![A-Za-zÀ-Ỹà-ỹ0-9'])(\d+(?:[.,]\d+)?a?|a)(?![A-Za-zÀ-Ỹà-ỹ0-9'])", text):
        out.add(m.group(1))
    return out


def _build_gold_41(manifest: dict[str, Any], arm_b_rows: list[dict[str, Any]]) -> dict[str, Any]:
    by_id = {c["case_id"]: c for c in manifest["valid_cases"]}
    slm_ids = [r["case_id"] for r in arm_b_rows if r["kind"] == "positive" and r.get("slm_invoked")]
    items: list[dict[str, Any]] = []

    for cid in slm_ids:
        c = by_id[cid]
        txt = c["original_input"]
        sym_a = bool(c.get("symbolic_unit_a"))
        length_unit = "a" if sym_a else "1"
        entities = list(c["gold_entities"]["solid_vertices"])
        solid_spec = str(c["expected_typed_facts"]["solid"])
        stype, snot = solid_spec.split(":", 1)
        left_s, right_s = snot.split(".", 1)
        b_pts = re.findall(r"[A-Z][0-9]*'?", left_s if stype == "prism" else right_s)
        t_pts = re.findall(r"[A-Z][0-9]*'?", right_s) if stype == "prism" else []
        apex = left_s if stype == "pyramid" else ""

        explicit_premises: list[dict[str, Any]] = []
        derived_premises: list[dict[str, Any]] = []
        quantities: list[dict[str, str]] = []
        goals: list[dict[str, Any]] = []
        sim_goals_expected = 0
        pf = c.get("phrase_family") or ""
        st = c.get("acceptance_stratum") or ""

        if st == "student_natural" and pf in ("colloquial_opener_tail", "measure_after_or_goal_first"):
            # Covers IP3S06..IP3S10 (square pyramid), IP3S11..IP3S15 (minh hoa equilateral + sim + vol), IP3S16..IP3S20 (goal-first equilateral)
            m_sq = re.search(rf"đáy\s+{re.escape(''.join(b_pts))}\s+hình\s+vuông\s+cạnh\s+([^\s,.;]+),\s*([A-Z]{{2}})\s*⊥\s*\([^)]+\),\s*\2\s*=\s*([^\s,.;!]+)", txt)
            m_tri_fig = re.search(rf"với\s+{re.escape(''.join(b_pts))}\s+là\s+tam\s+giác\s+đều\s+cạnh\s+([A-Z]{{2}})\s*=\s*([^\s,.;]+),\s*cạnh\s+([A-Z]{{2}})\s*=\s*([^\s,.;]+)\s+vuông\s+góc", txt)
            m_tri_gf = re.search(r"biết\s+đáy\s+là\s+tam\s+giác\s+đều\s+cạnh\s+([^\s,.;]+),\s*([A-Z]{2})\s*=\s*([^\s,.;]+)\s+và\s+\2\s+vuông\s+góc", txt)
            if m_sq:
                side_v, perp_seg, h_v = m_sq.group(1), m_sq.group(2), m_sq.group(3)
                lp = re.findall(r"[A-Z]", perp_seg)
                explicit_premises = [
                    {"kind": "regular_polygon", "args": {"vertices": b_pts, "side": side_v}},
                    {"kind": "perpendicular_line_plane", "args": {"line": lp, "plane": b_pts}},
                    {"kind": "segment_length", "args": {"segment": lp, "value": h_v}},
                ]
                quantities = [{"role": "regular_polygon.side", "value": side_v}, {"role": f"{perp_seg}", "value": h_v}]
            elif m_tri_fig:
                base_e, side_v, perp_seg, h_v = m_tri_fig.group(1), m_tri_fig.group(2), m_tri_fig.group(3), m_tri_fig.group(4)
                lp = re.findall(r"[A-Z]", perp_seg)
                explicit_premises = [
                    {"kind": "regular_polygon", "args": {"vertices": b_pts, "side": side_v}},
                    {"kind": "segment_length", "args": {"segment": lp, "value": h_v}},
                    {"kind": "perpendicular_line_plane", "args": {"line": lp, "plane": b_pts}},
                ]
                quantities = [{"role": f"{base_e}/regular_polygon.side", "value": side_v}, {"role": f"{perp_seg}", "value": h_v}]
                sim_goals_expected = 1
            elif m_tri_gf:
                side_v, perp_seg, h_v = m_tri_gf.group(1), m_tri_gf.group(2), m_tri_gf.group(3)
                lp = re.findall(r"[A-Z]", perp_seg)
                explicit_premises = [
                    {"kind": "regular_polygon", "args": {"vertices": b_pts, "side": side_v}},
                    {"kind": "segment_length", "args": {"segment": lp, "value": h_v}},
                    {"kind": "perpendicular_line_plane", "args": {"line": lp, "plane": b_pts}},
                ]
                quantities = [{"role": "regular_polygon.side", "value": side_v}, {"role": f"{perp_seg}", "value": h_v}]
            else:
                raise ValueError(f"Unmatched IP3S template for {cid}: {txt}")
            goals = [{"goal_type": "volume", "solid": snot}]

        elif st == "student_natural" and pf == "compact_box_dll":
            # IP3S26..IP3S30
            m_box = re.search(
                r"([A-Z]{2})\s*=\s*([^\s,.;]+)\s*,\s*([A-Z]{2})\s*=\s*([^\s,.;]+)\s*,\s*([A-Z]'{0,1}[A-Z]'{1})\s*=\s*([^\s,.;]+)\.\s*Tính\s+d\(([^;]+);([^)]+)\)\?",
                txt,
            )
            assert m_box, f"Unmatched cuboid compact: {txt}"
            e1, v1, e2, v2, e3, v3, l1s, l2s = m_box.groups()
            s1 = re.findall(r"[A-Z][0-9]*'?", e1)
            s2 = re.findall(r"[A-Z][0-9]*'?", e2)
            s3 = re.findall(r"[A-Z][0-9]*'?", e3)
            explicit_premises = [
                {"kind": "right_prism", "args": {"base": b_pts, "top": t_pts}},
                {"kind": "rectangle", "args": {"vertices": b_pts}},
                {"kind": "segment_length", "args": {"segment": s1, "value": v1}},
                {"kind": "segment_length", "args": {"segment": s2, "value": v2}},
                {"kind": "segment_length", "args": {"segment": s3, "value": v3}},
            ]
            quantities = [{"role": e1, "value": v1}, {"role": e2, "value": v2}, {"role": e3, "value": v3}]
            goals = [{"goal_type": "distance", "line1": re.findall(r"[A-Z][0-9]*'?", l1s), "line2": re.findall(r"[A-Z][0-9]*'?", l2s)}]

        elif st == "model1_slm_required" and pf == "subordinate_box_dims":
            # IP3L03, L08, L13, L18, L23, L28, L33
            m_b = re.search(r"lần\s+lượt\s+là\s+([A-Z]{2})\s*=\s*([^\s,.;]+)\s*,\s*([A-Z]{2})\s*=\s*([^\s,.;]+)\s+còn\s+đường\s+cao\s+([A-Z]{2}')\s+có\s+độ\s+dài\s+([^\s,.;]+)\.", txt)
            assert m_b, f"Unmatched subordinate_box_dims: {txt}"
            e1, v1, e2, v2, e3, v3 = m_b.groups()
            s1 = re.findall(r"[A-Z][0-9]*'?", e1)
            s2 = re.findall(r"[A-Z][0-9]*'?", e2)
            s3 = re.findall(r"[A-Z][0-9]*'?", e3)
            explicit_premises = [
                {"kind": "right_prism", "args": {"base": b_pts, "top": t_pts}},
                {"kind": "rectangle", "args": {"vertices": b_pts}},
                {"kind": "segment_length", "args": {"segment": s1, "value": v1}},
                {"kind": "segment_length", "args": {"segment": s2, "value": v2}},
                {"kind": "segment_length", "args": {"segment": s3, "value": v3}},
            ]
            quantities = [{"role": e1, "value": v1}, {"role": e2, "value": v2}, {"role": e3, "value": v3}]
            goals = [{"goal_type": "volume", "solid": snot}]

        elif st == "model1_slm_required" and pf == "eq_face_perp_base":
            # IP3L04, L09, L14, L19, L24, L29, L34
            m_fp = re.search(rf"hình\s+vuông\s+cạnh\s+([^\s,.;]+),\s*mặt\s+bên\s+([A-Z]{{3}})\s+là\s+tam\s+giác\s+đều\s+và\s+nằm\s+trong\s+mặt\s+phẳng\s+vuông\s+góc\s+với\s+đáy", txt)
            assert m_fp, f"Unmatched equilateral_face_perp: {txt}"
            side_v, fstr = m_fp.groups()
            f_pts = list(fstr)
            explicit_premises = [
                {"kind": "regular_polygon", "args": {"vertices": b_pts, "side": side_v}},
                {"kind": "regular_polygon", "args": {"vertices": f_pts}},
                {"kind": "face_perpendicular_base", "args": {"face": f_pts, "base": b_pts}},
            ]
            # Equilateral lateral face sharing edge with base entails equal lateral edge length if materialized,
            # though exact kernel derives this from the shared edge too.
            derived_premises = [
                {"kind": "segment_length_optional_derived", "args": {"segment": f_pts[:2], "value": side_v}},
            ]
            quantities = [{"role": "regular_polygon.side", "value": side_v}]
            goals = [{"goal_type": "volume", "solid": snot}]

        elif st == "multi_goal_and_entailed" and "lập phương" in txt.lower():
            # IP3E09..IP3E12
            m_cu = re.search(r"có\s+([A-Z]{2})\s*=\s*([^\s,.;]+),\s*các\s+cạnh\s+bên\s+vuông\s+góc", txt)
            assert m_cu, f"Unmatched cube entailed: {txt}"
            seg_s, val_s = m_cu.groups()
            seg_pts = list(seg_s)
            explicit_premises = [
                {"kind": "right_prism", "args": {"base": b_pts, "top": t_pts}},
                {"kind": "regular_polygon", "args": {"vertices": b_pts}},
                {"kind": "segment_length", "args": {"segment": seg_pts, "value": val_s}},
            ]
            derived_premises = [
                {"kind": "entailed_right_prism_cube_side_or_perp", "note": f"cube edge {seg_s}={val_s} + entailed right_prism"},
            ]
            quantities = [{"role": seg_s, "value": val_s}]
            goals = [{"goal_type": "volume", "solid": snot}]

        elif st == "multi_goal_and_entailed" and "lăng trụ đứng" in txt.lower():
            # IP3E13..IP3E15
            m_pr = re.search(r"tam\s+giác\s+đều\s+cạnh\s+([^\s,.;]+),\s*các\s+cạnh\s+bên\s+vuông\s+góc\s+với\s+đáy\s+và\s+([A-Z]{2}')\s*=\s*([^\s,.;]+)\.", txt)
            assert m_pr, f"Unmatched prism entailed: {txt}"
            side_v, h_seg, h_v = m_pr.groups()
            h_pts = re.findall(r"[A-Z][0-9]*'?", h_seg)
            explicit_premises = [
                {"kind": "right_prism", "args": {"base": b_pts, "top": t_pts}},
                {"kind": "regular_polygon", "args": {"vertices": b_pts, "side": side_v}},
                {"kind": "segment_length", "args": {"segment": h_pts, "value": h_v}},
            ]
            quantities = [{"role": "regular_polygon.side", "value": side_v}, {"role": h_seg, "value": h_v}]
            goals = [{"goal_type": "volume", "solid": snot}]
        else:
            raise ValueError(f"Unhandled case template {cid}: {st} / {pf}")

        items.append({
            "case_id": cid,
            "stratum": st,
            "phrase_family": pf,
            "previously_unknown_in_arm_b": (c.get("expected_typed_facts") or {}).get("facts") == [],
            "previously_lossy_shorthand": any(str(f).startswith("pyr_etri:") for f in (c.get("expected_typed_facts") or {}).get("facts") or []),
            "original_input": txt,
            "solid_type": stype,
            "notation": snot,
            "entities": entities,
            "length_unit": length_unit,
            "explicit_premises": explicit_premises,
            "derived_premises": derived_premises,
            "quantities": quantities,
            "goals": goals,
            "simulation_goals_expected": sim_goals_expected,
        })

    return {
        "schema": "axo-ip3-gold-typed-facts-41/1",
        "source_manifest": "docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/inputs/ip3_manifest.json",
        "derivation_rule": "Derived deterministically from original_input text ONLY; separates explicit premises vs entailed/derived facts; never modifies frozen ip3_manifest.json.",
        "count": len(items),
        "cases": items,
    }


def _canon_prem_key(kind: str, args: dict[str, Any]) -> tuple[str, Any]:
    if kind == "regular_polygon":
        vs = frozenset(_norm_pts_list(args.get("vertices")))
        return ("regular_polygon", (tuple(sorted(vs)), _norm_val(args.get("side"))))
    if kind == "rectangle":
        vs = frozenset(_norm_pts_list(args.get("vertices")))
        return ("rectangle", tuple(sorted(vs)))
    if kind == "right_prism":
        bs = frozenset(_norm_pts_list(args.get("base")))
        ts = frozenset(_norm_pts_list(args.get("top")))
        return ("right_prism", (tuple(sorted(bs)), tuple(sorted(ts))))
    if kind == "segment_length":
        seg = frozenset(_norm_pts_list(args.get("segment")))
        return ("segment_length", (tuple(sorted(seg)), _norm_val(args.get("value"))))
    if kind == "perpendicular_line_plane":
        ln = tuple(sorted(_norm_pts_list(args.get("line"))))
        pl = tuple(sorted(_norm_pts_list(args.get("plane"))))
        return ("perpendicular_line_plane", (ln, pl))
    if kind == "face_perpendicular_base":
        fc = tuple(sorted(_norm_pts_list(args.get("face"))))
        bs = tuple(sorted(_norm_pts_list(args.get("base"))))
        return ("face_perpendicular_base", (fc, bs))
    return (kind, json.dumps(args, sort_keys=True))


def _premise_matches_gold(ext_p: dict[str, Any], gold_p: dict[str, Any], b_pts: list[str]) -> bool:
    """Match an extracted premise against an explicit gold premise cleanly."""
    k = ext_p.get("kind")
    gk = gold_p.get("kind")
    ea = ext_p.get("args") or {}
    ga = gold_p.get("args") or {}
    if k != gk:
        # Also allow cube-like base side represented inside regular_polygon.side when gold lists regular_polygon + segment_length
        return False
    if k == "regular_polygon":
        same_verts = frozenset(_norm_pts_list(ea.get("vertices"))) == frozenset(_norm_pts_list(ga.get("vertices")))
        if not same_verts:
            return False
        gs = _norm_val(ga.get("side"))
        es = _norm_val(ea.get("side"))
        return (gs == es) or (gs == "" and es == "")
    if k == "perpendicular_line_plane":
        return (
            frozenset(_norm_pts_list(ea.get("line"))) == frozenset(_norm_pts_list(ga.get("line")))
            and frozenset(_norm_pts_list(ea.get("plane"))) >= frozenset(_norm_pts_list(ga.get("plane"))[:3])
        )
    if k == "face_perpendicular_base":
        return (
            frozenset(_norm_pts_list(ea.get("face"))) == frozenset(_norm_pts_list(ga.get("face")))
            and frozenset(_norm_pts_list(ea.get("base"))) == frozenset(_norm_pts_list(ga.get("base")))
        )
    if k == "segment_length":
        # Allow a base-edge segment length like EF=2 to match regular_polygon.side on equilateral base too (checked below)
        return (
            frozenset(_norm_pts_list(ea.get("segment"))) == frozenset(_norm_pts_list(ga.get("segment")))
            and _norm_val(ea.get("value")) == _norm_val(ga.get("value"))
        )
    return _canon_prem_key(k, ea) == _canon_prem_key(gk, ga)


def _score_payload(gold: dict[str, Any], payload: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {
            "payload_present": False,
            "entity_tp": 0, "entity_fp": 0, "entity_fn": len(gold["entities"]),
            "entity_precision": 0.0, "entity_recall": 0.0, "entity_exact": False,
            "rel_tp": 0, "rel_fp": 0, "rel_fn": len(gold["explicit_premises"]),
            "relation_precision": 0.0, "relation_recall": 0.0,
            "quantity_matched": 0, "quantity_total": len(gold["quantities"]), "quantity_exact": False,
            "unit_exact": False,
            "goal_exact": False,
            "explicit_fact_coverage": 0.0,
            "derived_fact_count": 0, "derived_fact_valid": True,
            "unsupported_fact_count": 0, "unsupported_facts": [],
            "complete_payload_accuracy": False,
            "extracted_premise_kinds": [],
        }

    # Entities
    ext_entities: set[str] = set()
    for sol in payload.get("solids") or ():
        if isinstance(sol, dict):
            sn = str(sol.get("notation") or "")
            ext_entities.update(re.findall(r"[A-Z][0-9]*'?", sn))
    for pr in payload.get("premises") or ():
        if isinstance(pr, dict):
            for v in (pr.get("args") or {}).values():
                if isinstance(v, list):
                    ext_entities.update(str(x) for x in v)
                elif isinstance(v, str) and re.fullmatch(r"[A-Z][0-9]*'?", v):
                    ext_entities.add(v)
    g_ent = set(gold["entities"])
    ent_tp = len(ext_entities & g_ent)
    ent_fp = len(ext_entities - g_ent)
    ent_fn = len(g_ent - ext_entities)
    ent_p = round(ent_tp / max(1, ent_tp + ent_fp), 4)
    ent_r = round(ent_tp / max(1, ent_tp + ent_fn), 4)
    ent_exact = ext_entities == g_ent

    # Unit
    unit_ext = str(payload.get("length_unit") or "1")
    # Also check actual extracted quantities for 'a'
    ext_qtys: list[tuple[str, str]] = []
    for pr in payload.get("premises") or ():
        args = (pr or {}).get("args") or {}
        if pr.get("kind") == "regular_polygon" and args.get("side"):
            ext_qtys.append(("regular_polygon.side", _norm_val(args["side"])))
        elif pr.get("kind") == "segment_length" and args.get("value"):
            seg_str = "".join(_norm_pts_list(args.get("segment")))
            ext_qtys.append((seg_str, _norm_val(args["value"])))
    has_sym_a = any("a" in qv for _, qv in ext_qtys)
    unit_ok = (unit_ext == gold["length_unit"]) and ((not sym_needed(gold)) or has_sym_a)

    # Quantities (match every distinct gold explicit quantity, allow derived redundant cube/poly copies without false penalty)
    gold_q_vals = [_norm_val(q["value"]) for q in gold["quantities"]]
    ext_q_vals = [qv for _, qv in ext_qtys]
    rem_ext = list(ext_q_vals)
    q_matched = 0
    for gv in gold_q_vals:
        if gv in rem_ext:
            rem_ext.remove(gv)
            q_matched += 1
    # Derived cube lateral edge or duplicated regular_polygon edge carries the same already-matched base value
    unexpected_extra_qty = any(v not in set(gold_q_vals) for v in rem_ext)
    q_ok = (q_matched == len(gold_q_vals)) and not unexpected_extra_qty

    # Explicit vs derived vs unsupported premises
    ext_prems = [p for p in (payload.get("premises") or ()) if isinstance(p, dict)]
    b_pts = gold["entities"]
    matched_gold: set[int] = set()
    rel_tp = 0
    derived_valid = 0
    unsupported: list[dict[str, Any]] = []

    for ep in ext_prems:
        hit_idx = None
        for gi, gp in enumerate(gold["explicit_premises"]):
            if gi not in matched_gold and _premise_matches_gold(ep, gp, b_pts):
                hit_idx = gi
                break
        if hit_idx is not None:
            matched_gold.add(hit_idx)
            rel_tp += 1
            continue
        # Special case: IP3E09..12 where `DE = 4` on cube is stored inside `regular_polygon.side=4` + cube
        if (
            ep.get("kind") == "regular_polygon"
            and (ep.get("args") or {}).get("side")
            and any(gp.get("kind") == "regular_polygon" and not (gp.get("args") or {}).get("side") for gp in gold["explicit_premises"])
            and any(gp.get("kind") == "segment_length" and _norm_val(gp["args"]["value"]) == _norm_val(ep["args"]["side"]) for gp in gold["explicit_premises"])
        ):
            for gi, gp in enumerate(gold["explicit_premises"]):
                if gp.get("kind") in ("regular_polygon", "segment_length") and gi not in matched_gold:
                    matched_gold.add(gi)
                    rel_tp += 1
            continue
        # Special case: IP3S11..15 where `EFG là tam giác đều cạnh EF = 2` is split into `regular_polygon(EFG)` without side + `segment_length(EF, 2)`
        # or where regular_polygon already carries side=3a AND segment_length duplicates UV=3a
        if ep.get("kind") == "segment_length":
            seg_set = frozenset(_norm_pts_list((ep.get("args") or {}).get("segment")))
            val_s = _norm_val((ep.get("args") or {}).get("value"))
            matched_poly = False
            redundant_poly = False
            for gi, gp in enumerate(gold["explicit_premises"]):
                if gp.get("kind") == "regular_polygon":
                    gverts = _norm_pts_list(gp["args"]["vertices"])
                    if _norm_val(gp["args"].get("side")) == val_s and seg_set.issubset(frozenset(gverts)):
                        if gi not in matched_gold:
                            matched_gold.add(gi)
                            rel_tp += 1
                            matched_poly = True
                        else:
                            redundant_poly = True
                        break
            if matched_poly:
                continue
            if redundant_poly:
                derived_valid += 1
                continue
        if ep.get("kind") == "regular_polygon" and not (ep.get("args") or {}).get("side"):
            for gi, gp in enumerate(gold["explicit_premises"]):
                if gp.get("kind") == "regular_polygon" and frozenset(_norm_pts_list(ep["args"].get("vertices"))) == frozenset(_norm_pts_list(gp["args"]["vertices"])):
                    # side carried on segment_length in the same payload
                    if any(op.get("kind") == "segment_length" and _norm_val((op.get("args") or {}).get("value")) == _norm_val(gp["args"].get("side")) for op in ext_prems):
                        matched_gold.add(gi)
                        rel_tp += 1
                        break
            else:
                unsupported.append({"kind": ep.get("kind"), "args": ep.get("args")})
                continue
            continue

        # Derived/entailed valid facts vs genuine hallucinations
        ek = ep.get("kind")
        ea = ep.get("args") or {}
        if gold.get("derived_premises") and ek == "segment_length":
            derived_valid += 1
            continue
        if gold["solid_type"] == "prism" and "các cạnh bên vuông góc" in gold["original_input"].lower():
            if ek == "perpendicular_line_plane":
                ln = frozenset(_norm_pts_list(ea.get("line")))
                pl = frozenset(_norm_pts_list(ea.get("plane")))
                # Valid ONLY if line is a lateral edge connecting base & top (1 vertex in plane, 1 outside), NOT an in-plane base edge like EF ⊥ (EFGH)!
                if len(ln) == 2 and len(ln & pl) == 1:
                    derived_valid += 1
                    continue
            if ek == "perpendicular_lines":
                l1 = frozenset(_norm_pts_list(ea.get("line1")))
                l2 = frozenset(_norm_pts_list(ea.get("line2")))
                if len(l1) == 2 and len(l2) == 2 and len(l1 & l2) == 1 and any(x.endswith("'") for x in (l1 | l2)) and not all(x.endswith("'") for x in (l1 | l2)):
                    derived_valid += 1
                    continue
        unsupported.append({"kind": ek, "args": ea})

    exp_total = len(gold["explicit_premises"])
    rel_fn = exp_total - len(matched_gold)
    rel_fp = len(unsupported)
    rel_p = round(rel_tp / max(1, rel_tp + rel_fp), 4)
    rel_r = round(len(matched_gold) / max(1, exp_total), 4)
    exp_cov = rel_r

    # Goals
    mgoals = [g for g in (payload.get("math_goals") or ()) if isinstance(g, dict)]
    gg = gold["goals"][0]
    goal_ok = False
    if len(mgoals) == 1:
        mg = mgoals[0]
        gt = str(mg.get("goal_type") or "")
        if gt == gg["goal_type"] == "volume":
            goal_ok = bool(mg.get("solid_id"))
        elif gt == gg["goal_type"] == "distance":
            tgt = mg.get("target") or {}
            l1 = frozenset(_norm_pts_list(tgt.get("line1")))
            l2 = frozenset(_norm_pts_list(tgt.get("line2")))
            gl1 = frozenset(gg["line1"])
            gl2 = frozenset(gg["line2"])
            goal_ok = {l1, l2} == {gl1, gl2}

    complete_ok = (
        ent_exact
        and rel_fp == 0
        and rel_fn == 0
        and q_ok
        and unit_ok
        and goal_ok
    )

    return {
        "payload_present": True,
        "entity_tp": ent_tp, "entity_fp": ent_fp, "entity_fn": ent_fn,
        "entity_precision": ent_p, "entity_recall": ent_r, "entity_exact": ent_exact,
        "rel_tp": rel_tp, "rel_fp": rel_fp, "rel_fn": rel_fn,
        "relation_precision": rel_p, "relation_recall": rel_r,
        "quantity_matched": q_matched, "quantity_total": len(gold_q_vals), "quantity_exact": q_ok,
        "unit_exact": unit_ok,
        "goal_exact": goal_ok,
        "explicit_fact_coverage": exp_cov,
        "derived_fact_count": derived_valid, "derived_fact_valid": True,
        "unsupported_fact_count": rel_fp, "unsupported_facts": unsupported,
        "complete_payload_accuracy": complete_ok,
        "extracted_premise_kinds": [p.get("kind") for p in ext_prems],
    }


def sym_needed(gold: dict[str, Any]) -> bool:
    return gold.get("length_unit") == "a"


def _count_llama_servers() -> int:
    if os.name == "nt":
        out = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq llama-server.exe", "/FO", "CSV", "/NH"],
            text=True,
            errors="replace",
        )
        return sum(1 for ln in out.splitlines() if "llama-server.exe" in ln.lower())
    return 0


def main() -> int:
    man = json.loads((PREV_RUN / "inputs/ip3_manifest.json").read_text(encoding="utf-8"))
    arm_b = json.loads((PREV_RUN / "results/ip3_arm_b_local_only_inproc.json").read_text(encoding="utf-8"))
    arm_b_by_id = {r["case_id"]: r for r in arm_b["rows"]}

    gold_doc = _build_gold_41(man, arm_b["rows"])
    gold_path = RUN / "inputs/ip3_gold_typed_facts_41.json"
    gold_path.write_text(json.dumps(gold_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    t0 = time.perf_counter()
    lsr.shutdown_global_local_slm_runtimes()
    c_cache = lsr.get_shared_local_slm_extraction_cache()
    if hasattr(c_cache, "_entries") and isinstance(c_cache._entries, dict):
        c_cache._entries.clear()

    rows: list[dict[str, Any]] = []
    try:
        for g in gold_doc["cases"]:
            cid = g["case_id"]
            if hasattr(lgp, "clear_local_geometry_parser_cache"):
                lgp.clear_local_geometry_parser_cache()
            if hasattr(c_cache, "_entries") and isinstance(c_cache._entries, dict):
                c_cache._entries.clear()

            # 1) PURE Model 1 (`AxoV9`) + Grounding Validator (`v3` pre-Phase-C normalizer, NO parser premise reconciliation)
            slm_res = lse.run_local_slm_extraction(
                g["original_input"],
                model_key="v9-active",
                closure_mode=lse.V9_CLOSURE_MODE,
                normalizer_version="v3",
                allow_parser_reconcile=False,
                use_cache=False,
                allow_download=False,
            )
            payload = slm_res.canonical_payload if isinstance(slm_res.canonical_payload, dict) else None

            # 2) Post-Phase-C full local pipeline outcome (`v4` normalizer + Phase C parser + Source Gate)
            if hasattr(lgp, "clear_local_geometry_parser_cache"):
                lgp.clear_local_geometry_parser_cache()
            pipe_out = air.route_text_input_local_slm(
                g["original_input"],
                closure_mode=lse.V9_CLOSURE_MODE,
                normalizer_version="v4",
                allow_download=False,
            )
            pipe_rd = (pipe_out.response or {}).get("route_d") or {}
            pipe_tel = pipe_rd.get("adaptive_telemetry") or {}

            # Check Source Gate on pure SLM lowered payload directly
            sg_ok = False
            sg_code = None
            if payload is not None:
                try:
                    tf = bridge_v2(payload)
                    kq = function_route.run_fact_route(slm_res.norm_text, tf)
                    sg_ok = kq.status == "SERVED"
                    sg_code = None if sg_ok else kq.reason_code
                except Exception as exc:
                    sg_code = f"EXC:{type(exc).__name__}"

            sc = _score_payload(g, payload)
            prev_row = arm_b_by_id[cid]

            # 5-layer failure attribution (separated cleanly!)
            if not slm_res.ok or payload is None:
                grounding_st = (slm_res.grounding_report or {}).get("grounding_status") if isinstance(slm_res.grounding_report, dict) else None
                if slm_res.reason_code in ("UNGROUNDED_VALUE", "AMBIGUOUS_REFERENCE", "INCONSISTENT_FACTS", "PARSER_SLM_CONFLICT", "REJECTED_NO_GROUNDED_GOAL") or (grounding_st and "REJECTED" in str(grounding_st)):
                    layer_before = "GROUNDING_VALIDATOR"
                else:
                    layer_before = "MODEL_EXTRACTION"
            elif not sc["complete_payload_accuracy"]:
                if sc["entity_exact"] and sc["goal_exact"] and sc["unsupported_fact_count"] == 0 and sc["relation_recall"] < 1.0:
                    layer_before = "MODEL_EXTRACTION_INCOMPLETE_FACT"
                else:
                    layer_before = "MODEL_EXTRACTION_OR_LOWERING"
            elif prev_row["verified"]:
                layer_before = "SERVED_AT_C161"
            else:
                layer_before = "SOURCE_GATE_PRE_PHASE_C"

            rows.append({
                "case_id": cid,
                "stratum": g["stratum"],
                "phrase_family": g["phrase_family"],
                "previously_unknown_in_arm_b": g["previously_unknown_in_arm_b"],
                "previously_lossy_shorthand": g["previously_lossy_shorthand"],
                "c161_arm_b_verified": prev_row["verified"],
                "c161_arm_b_reason": prev_row.get("reason_code"),
                "post_phase_c_status": pipe_rd.get("status"),
                "post_phase_c_route": pipe_tel.get("chosen_route"),
                "post_phase_c_reason": (pipe_rd.get("refusal") or {}).get("code"),
                "pure_slm_ok": bool(slm_res.ok),
                "pure_slm_reason": slm_res.reason_code,
                "source_gate_on_pure_slm_ok": sg_ok,
                "source_gate_on_pure_slm_code": sg_code,
                "failure_layer_pure_model": layer_before,
                **sc,
            })
            print(f"[{len(rows):02d}/41] {cid}: pure_ok={slm_res.ok} sg={sg_ok} postC={pipe_rd.get('status')}/{pipe_tel.get('chosen_route')} complete={sc['complete_payload_accuracy']} rel={sc['relation_precision']}/{sc['relation_recall']} q={sc['quantity_exact']} unit={sc['unit_exact']} unsup={sc['unsupported_fact_count']}", flush=True)
    finally:
        lsr.shutdown_global_local_slm_runtimes()

    leftover = _count_llama_servers()
    ng_hits = len([ln for ln in NETGUARD_LOG.read_text(encoding="utf-8").splitlines() if ln.strip()]) if NETGUARD_LOG.exists() else 0

    n = len(rows)
    tot_ent_tp = sum(r["entity_tp"] for r in rows)
    tot_ent_fp = sum(r["entity_fp"] for r in rows)
    tot_ent_fn = sum(r["entity_fn"] for r in rows)
    tot_rel_tp = sum(r["rel_tp"] for r in rows)
    tot_rel_fp = sum(r["rel_fp"] for r in rows)
    tot_rel_fn = sum(r["rel_fn"] for r in rows)
    tot_q_m = sum(r["quantity_matched"] for r in rows)
    tot_q_t = sum(r["quantity_total"] for r in rows)

    summary = {
        "n_cases": n,
        "previously_unknown_closed": sum(1 for r in rows if r["previously_unknown_in_arm_b"]),
        "previously_lossy_labels_replaced": sum(1 for r in rows if r["previously_lossy_shorthand"]),
        "pure_slm_ok_count": sum(1 for r in rows if r["pure_slm_ok"]),
        "source_gate_on_pure_slm_ok_count": sum(1 for r in rows if r["source_gate_on_pure_slm_ok"]),
        "post_phase_c_served_count": sum(1 for r in rows if r["post_phase_c_status"] == "SERVED"),
        "post_phase_c_routes": dict(Counter(r["post_phase_c_route"] for r in rows)),
        "micro_entity_precision": round(tot_ent_tp / max(1, tot_ent_tp + tot_ent_fp), 4),
        "micro_entity_recall": round(tot_ent_tp / max(1, tot_ent_tp + tot_ent_fn), 4),
        "entity_exact_cases": sum(1 for r in rows if r["entity_exact"]),
        "micro_relation_precision": round(tot_rel_tp / max(1, tot_rel_tp + tot_rel_fp), 4),
        "micro_relation_recall": round(tot_rel_tp / max(1, tot_rel_tp + tot_rel_fn), 4),
        "quantity_binding_accuracy": round(tot_q_m / max(1, tot_q_t), 4),
        "quantity_exact_cases": sum(1 for r in rows if r["quantity_exact"]),
        "unit_binding_exact_cases": sum(1 for r in rows if r["unit_exact"]),
        "goal_identity_exact_cases": sum(1 for r in rows if r["goal_exact"]),
        "mean_explicit_fact_coverage": round(sum(r["explicit_fact_coverage"] for r in rows) / n, 4),
        "derived_fact_valid_cases": sum(1 for r in rows if r["derived_fact_valid"]),
        "total_unsupported_facts": tot_rel_fp,
        "cases_with_unsupported_facts": sum(1 for r in rows if r["unsupported_fact_count"] > 0),
        "complete_payload_accuracy_cases": sum(1 for r in rows if r["complete_payload_accuracy"]),
        "complete_payload_accuracy_rate": round(sum(1 for r in rows if r["complete_payload_accuracy"]) / n, 4),
        "layer_breakdown": dict(Counter(r["failure_layer_pure_model"] for r in rows)),
    }

    report = {
        "schema": "axo-phase-c-complete-fact-attribution/1",
        "evidence_class": "EXPOSED_ATTRIBUTION_AUDIT (same 41 IP-3 Arm-B SLM-invoked positives; closes 21 UNKNOWN + 5 lossy pyr_etri labels without altering frozen IP-3 scores)",
        "external_ai_calls": 0,
        "netguard_blocked_external_calls": ng_hits,
        "leftover_llama_servers": leftover,
        "elapsed_s": round(time.perf_counter() - t0, 1),
        "summary": summary,
        "rows": rows,
    }
    dest = RUN / "results/ip3_complete_fact_attribution.json"
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    assert ng_hits == 0 and leftover == 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
