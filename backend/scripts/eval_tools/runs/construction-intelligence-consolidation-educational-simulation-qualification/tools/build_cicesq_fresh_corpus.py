# -*- coding: utf-8 -*-
"""Cycle 4.1 — Build & Lock 64-Case Fresh Educational Simulation Corpus (17 G2 Strata, 10 G3 Fields, 0-Overlap).

Strict discipline:
  - ZERO DynamicConstructionPlanner calls during corpus creation or oracle computation.
  - Every positive and negative case is independently verified via geometry.{exact,metric,measure,kernel,
    section,curved,radical}, AGCI independent oracle, research_contracts_c1_c5, and typed_fact bridge.
  - Verifies 0 overlap across ALL 10 historical Phase G1 corpora + prior splits before emitting LOCK.
  - ZERO raw machine path strings in scripts or outputs.
"""
from __future__ import annotations

import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
GCE_RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/geometry-capability-expansion-cross-session-verified-learning"
SGCCI_MANIFESTS = REPO_ROOT / "tests/fixtures/geometry/runs/structural-generalization-confidence-aware-construction-intelligence/manifests"
SS1_WT = REPO_ROOT.parent / "model1-development-optimization"
ARCHIVES_DIR = REPO_ROOT.parents[1] / "archives"
GCE_ARCHIVE_DIR = ARCHIVES_DIR / "session2-geometry-capability-expansion-cross-session-verified-learning"

for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import build_fresh_adaptive_adoption_splits as BAF  # noqa: E402
import build_sgcci_confirmatory_rel98_corpus as BRE  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import operators as OP, policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.research_contracts_c1_c5 import (  # noqa: E402
    SUPPORTED_UNDER_EXISTING_CONTRACT,
    WAITING_SHARED_CONTRACT,
)
from app.simulation.geometry import curved as CV, exact as E, radical as RD  # noqa: E402

FORBIDDEN_PATH_TOKENS = tuple(f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp"))
CORPUS_OUT = RUN_DIR / "inputs/fresh_educational_simulation_corpus.json"
MANIFEST_OUT = RUN_DIR / "manifests/FRESH_CORPUS_MANIFEST.json"
LOCK_OUT = RUN_DIR / "manifests/CANDIDATE_AND_CORPUS_LOCK.json"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) in {where}")


def _norm_text(t: str) -> str:
    return " ".join((t or "").lower().strip().split())


def _tf_sig(payload: dict[str, Any] | None) -> str:
    if not isinstance(payload, dict):
        return ""
    stripped = {
        k: [
            {ik: iv for ik, iv in item.items() if ik != "quote"} if isinstance(item, dict) else item
            for item in (payload.get(k) or ())
        ]
        for k in ("solids", "premises", "relations", "described_points", "derived_sections", "math_goals")
    }
    stripped["length_unit"] = payload.get("length_unit")
    return _sha256_bytes(json.dumps(stripped, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]


def _fmt_unit_exact(val: Fraction | RD.Radical, dim: int, unit: str) -> str:
    u = "" if unit in ("", "1") else unit
    exp_sup = {0: "", 1: "", 2: "²", 3: "³"}.get(dim, f"^{dim}")
    coef_s = RD.display(val) if isinstance(val, RD.Radical) else (
        str(val.numerator) if val.denominator == 1 else f"{val.numerator}/{val.denominator}"
    )
    if not u:
        return coef_s
    suffix = f"{u}{exp_sup}"
    if coef_s == "1":
        return suffix
    if "/" in coef_s:
        num, den = coef_s.split("/", 1)
        if num == "1":
            return f"{suffix}/{den}"
        if "√" in num:
            p0, p1 = num.split("√", 1)
            return f"{p0 or ''}{suffix}√{p1}/{den}"
        return f"{num}{suffix}/{den}"
    if "√" in coef_s:
        p0, p1 = coef_s.split("√", 1)
        return f"{p0 or ''}{suffix}√{p1}"
    return f"{coef_s}{suffix}"


def _canon_geom_sigs(frame: Any, goal_specs: tuple[Any, ...]) -> tuple[str, str]:
    es_baf, ns_baf = BAF._canonical_geom_sig(frame, goal_specs)
    pts = sorted((round(float(v.x), 6), round(float(v.y), 6), round(float(v.z), 6)) for v in frame.points.values() if isinstance(v, E.Vec3))
    id_metric = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    mstrs = tuple(tuple(str(x) for x in r) for r in getattr(frame, "chart_metric_strs", id_metric))
    has_curved = bool(getattr(frame, "curved_solids", None) or getattr(frame, "spheres", None))
    if not has_curved and mstrs == id_metric:
        return es_baf, ns_baf
    if not has_curved:
        g = frame.chart_metric.g
        g00 = g[0][0] if g[0][0] != 0 else Fraction(1)
        norm_metric = [[str(Fraction(x) / g00) for x in row] for row in g]
        g_ops = sorted((str(gs.goal_kind), json.dumps(gs.operands or {}, sort_keys=True)) for gs in goal_specs)
        ns = _sha256_bytes(json.dumps({"ns_baf": ns_baf, "norm_metric": norm_metric, "goals": g_ops}, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]
        return es_baf, ns
    csols = sorted((str(cs.kind), (round(float(cs.anchor.x), 6), round(float(cs.anchor.y), 6), round(float(cs.anchor.z), 6)), str(cs.radius_sq), str(getattr(cs, "height_sq", None))) for cs in (frame.curved_solids or {}).values())
    sphs = sorted((str(sp.sphere_kind), (round(float(sp.center.x), 6), round(float(sp.center.y), 6), round(float(sp.center.z), 6)), str(sp.radius_sq)) for sp in (frame.spheres or {}).values())
    pls = sorted((str(k), str(pl.normal), str(pl.point)) for k, pl in (frame.planes or {}).items())
    pends = sorted((str(p.operator_id), json.dumps(p.params or {}, sort_keys=True)) for p in (frame.pending_constructions or ()))
    g_ops = sorted((str(g.goal_kind), json.dumps(g.operands or {}, sort_keys=True)) for g in goal_specs)
    es = _sha256_bytes(json.dumps({"pts": pts, "csols": csols, "sphs": sphs, "pls": pls, "pends": pends, "goals": g_ops}, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]
    ns = _sha256_bytes(json.dumps({"c": len(csols), "s": len(sphs), "p": pends, "g": g_ops, "pt": pts}, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]
    return es, ns


def _g3_envelope(
    case: dict[str, Any],
    *,
    expected_objects: list[str],
    required_relations: list[str],
    applicability: str,
    visual_elements: list[str],
    necessary_deps: list[str],
    allowed_student_info: list[str],
    prohibited_disclosures: list[str],
    supported_status: str,
    verified_typed_facts: dict[str, Any],
    math_ref: dict[str, Any],
) -> dict[str, Any]:
    """Attach ALL 10 Phase G3 Educational Simulation Reference fields."""
    return {
        **case,
        "verified_typed_facts": verified_typed_facts,
        "mathematical_reference": math_ref,
        "expected_geometric_objects": expected_objects,
        "required_relations": required_relations,
        "construction_applicability": applicability,
        "expected_visual_elements": visual_elements,
        "necessary_construction_dependencies": necessary_deps,
        "allowed_student_facing_information": allowed_student_info,
        "prohibited_target_disclosures": prohibited_disclosures,
        "supported_status": supported_status,
    }


def _wrap_poly(
    sp: dict[str, Any],
    *,
    stratum_g2: str,
    relations: list[str],
    visual_elements: list[str],
    necessary_deps: list[str],
    applicability: str = "geometric_construction_problem",
) -> dict[str, Any]:
    sp = {**sp, "split": stratum_g2, "stratum": stratum_g2}
    it = BG.hydrate_agci_spec(sp)
    fr, gs = it["frame"], tuple(it["goal_specs"])
    es, ns = _canon_geom_sigs(fr, gs)
    ora = BG.verify_spec_with_independent_oracle(it)
    is_neg = bool(sp.get("expected_negative"))
    if is_neg:
        err_code = str(ora.get("error_code") or "")
        # Independent exact domain refusal for curved_circumscribed_sphere_* negative controls
        if err_code == "ValueError" and fr.curved_solids:
            cw0 = next(iter(fr.curved_solids.values()))
            if cw0.kind != "cone":
                err_code = "CURVED_CIRCUMSPHERE_REQUIRES_CONE"
            elif cw0.radius_sq <= 0 or (cw0.height_sq is not None and cw0.height_sq <= 0):
                err_code = "NON_POSITIVE_CURVED_RADIUS"
        assert not ora["ok"], f"Negative case {sp['problem_id']} unexpectedly solved by oracle: {ora}"
        answers: dict[str, str] = {}
        math_ref = {"ok": False, "expected_status": "REFUSED_OR_FAILED_CLOSED", "oracle_error_code": err_code, "answers": {}}
        prohibited = []
        supported_status = "UNSUPPORTED_INVALID"
    else:
        assert ora["ok"], f"Positive case {sp['problem_id']} failed independent oracle: {ora}"
        answers = {str(k): str(v) for k, v in ora["answers"].items()}
        math_ref = {"ok": True, "expected_status": "GOAL_VERIFIED", "answers": answers}
        prohibited = [v for v in answers.values() if v]
        supported_status = "SUPPORTED"

    solid_spec = sp.get("solid_spec") or (sp.get("custom_frame") or {}).get("solid_spec") or {}
    base_v = list(solid_spec.get("base_vertices") or [])
    apex = solid_spec.get("apex")
    top_v = list(solid_spec.get("top_vertices") or [])
    exp_objs = [str(solid_spec.get("solid_name") or "solid")]
    exp_objs.extend([str(p) for p in ([apex] if apex else []) + base_v + top_v if p])

    pt_text = str(fr.problem_text)
    tf_equiv = {
        "schema_version": "structured-frame-reference/1",
        "problem_text": pt_text,
        "length_unit": sp.get("length_unit", "a"),
        "solid_spec": solid_spec,
        "chart_premises": list(sp.get("chart_premises") or (sp.get("custom_frame") or {}).get("chart_premises") or []),
        "pending_constructions": [dict(p) for p in (sp.get("pending") or (sp.get("custom_frame") or {}).get("pending") or [])],
        "goal_specs": [dict(g) for g in (sp.get("goal_specs") or (sp.get("custom_frame") or {}).get("goal_specs") or [])],
    }

    enriched = _g3_envelope(
        {**sp, "problem_text": pt_text, "is_positive": not is_neg, "_geom_sig": es, "_norm_sig": ns, "_oracle_verified": True, "_oracle_answers": answers},
        expected_objects=exp_objs,
        required_relations=relations,
        applicability=applicability,
        visual_elements=visual_elements,
        necessary_deps=necessary_deps,
        allowed_student_info=["initial_solid_frame", "step_by_step_constructions", "necessary_auxiliary_objects", "geometric_relations_no_answers"],
        prohibited_disclosures=prohibited,
        supported_status=supported_status,
        verified_typed_facts=tf_equiv,
        math_ref=math_ref,
    )
    return enriched


def _wrap_tfn(
    *,
    pid: str,
    stratum_g2: str,
    family: str,
    problem_text: str,
    length_unit: str,
    solids: list[dict[str, Any]],
    premises: list[dict[str, Any]],
    derived_sections: list[dict[str, Any]],
    simulation_goals: list[dict[str, Any]],
    math_goals: list[dict[str, Any]],
    described_points: list[dict[str, Any]] | None = None,
    relations_tf: list[dict[str, Any]] | None = None,
    oracle_answers: dict[str, str],
    applicability: str,
    witness_formula: str,
    visual_elements: list[str],
    required_relations: list[str],
    necessary_deps: list[str],
    expected_positive: bool = True,
    expected_bridge_refusal: bool = False,
    expected_zero_aux: bool = False,
    expected_construct_section_type: str | None = None,
    contract_status: str = SUPPORTED_UNDER_EXISTING_CONTRACT,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": solids,
        "premises": premises,
        "relations": list(relations_tf or []),
        "described_points": list(described_points or []),
        "derived_sections": derived_sections,
        "simulation_goals": simulation_goals,
        "math_goals": math_goals,
    }
    base = {
        "problem_id": pid,
        "spec_kind": "typed_fact_next_v2",
        "split": stratum_g2,
        "stratum": stratum_g2,
        "family": family,
        "problem_text": problem_text,
        "length_unit": length_unit,
        "is_positive": expected_positive,
        "expected_negative": not expected_positive,
        "expected_bridge_refusal": expected_bridge_refusal,
        "expected_zero_aux": expected_zero_aux,
        "expected_construct_section_type": expected_construct_section_type,
        "_oracle_verified": True,
        "_oracle_answers": oracle_answers,
        "_contract_status": contract_status,
        "_typed_fact_sig": _tf_sig(payload),
    }
    exp_objs = [str(s.get("notation") or s.get("solid_id")) for s in solids]
    for dp in (described_points or []):
        if dp.get("point"):
            exp_objs.append(str(dp["point"]))
    for ds in derived_sections:
        if ds.get("section_id"):
            exp_objs.append(str(ds["section_id"]))
    prohibited = [str(v) for v in oracle_answers.values() if v]
    math_ref = {
        "ok": expected_positive,
        "expected_status": "GOAL_VERIFIED" if expected_positive else "REFUSED_OR_FAILED_CLOSED",
        "answers": oracle_answers,
        "witness_formula": witness_formula,
        "expected_construct_section_type": expected_construct_section_type,
    }
    return _g3_envelope(
        base,
        expected_objects=exp_objs,
        required_relations=required_relations,
        applicability=applicability,
        visual_elements=visual_elements,
        necessary_deps=necessary_deps,
        allowed_student_info=["initial_solid_frame", "step_by_step_constructions", "necessary_auxiliary_objects", "geometric_relations_no_answers"],
        prohibited_disclosures=prohibited,
        supported_status="SUPPORTED" if expected_positive else ("UNSUPPORTED_WAITING_SHARED_CONTRACT" if contract_status == WAITING_SHARED_CONTRACT else "UNSUPPORTED_INVALID"),
        verified_typed_facts=payload,
        math_ref=math_ref,
    )


def _cf_neg_spec(
    pid: str,
    stratum_g2: str,
    family: str,
    solid_spec: dict[str, Any] | None,
    coords: dict[str, list[Any]],
    goals: list[dict[str, Any]],
    *,
    pending: list[dict[str, Any]] | None = None,
    spheres: dict[str, Any] | None = None,
    curved_solids: dict[str, Any] | None = None,
    problem_text: str,
) -> dict[str, Any]:
    return {
        "problem_id": pid,
        "spec_kind": "agci_custom",
        "split": stratum_g2,
        "stratum": stratum_g2,
        "family": family,
        "expected_negative": True,
        "goal_specs": goals,
        "problem_text": problem_text,
        "custom_frame": {
            "problem_text": problem_text,
            "length_unit": "a",
            "solid_spec": solid_spec,
            "coords": coords,
            "chart_premises": [],
            "relations": [],
            "pending": pending or [],
            "spheres": spheres or {},
            "curved_solids": curved_solids or {},
        },
    }


def _build_64_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    # ── 1. pyramid (4 pos) ─────────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_01_PYR_REGSQ", "pyramid", 18, 18, 65, 9, 9, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "pyramid", family="CICESQ_PYRAMID", problem_text_vi="Cho hình chóp tứ giác đều K.EFGH có cạnh đáy 18a và chiều cao bằng 65a. Tính thể tích khối chóp."),
        stratum_g2="pyramid", relations=["đáy EFGH là hình vuông", "KO vuông góc (EFGH)"],
        visual_elements=["pyramid K.EFGH", "axis_height KO", "base_diagonals EG, FH"], necessary_deps=["base_center O", "altitude KO"],
    ))
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_02_PYR_SA", "pyramid", 33, 33, 56, 0, 0, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "pyramid", family="CICESQ_PYRAMID", problem_text_vi="Cho hình chóp K.EFGH có đáy EFGH là hình vuông cạnh 33a, KE vuông góc với đáy (EFGH) và KE = 56a. Tính thể tích khối chóp."),
        stratum_g2="pyramid", relations=["KE vuông góc (EFGH)", "đáy EFGH là hình vuông"],
        visual_elements=["pyramid K.EFGH", "altitude edge KE"], necessary_deps=["right_angle_vertex E", "altitude KE"],
    ))
    cases.append(_wrap_poly(
        BG._cf_poly("CQ_03_PYR_REGTRI", "pyramid", "CICESQ_PYRAMID", "pyramid", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}, {"S": [12, 12, 77], "A": [0, 0, 0], "B": [36, 0, 0], "C": [0, 36, 0]}, [{"goal_kind": "distance_point_plane", "operands": {"point": "S", "plane": ["A", "B", "C"]}, "length_unit": "a"}], metric_strs=[["1", "1/2", "0"], ["1/2", "1", "0"], ["0", "0", "1"]], problem_text_vi="Cho hình chóp tam giác đều S.ABC có cạnh đáy 36a và chiều cao SG = 77a. Tính khoảng cách từ S tới (ABC)."),
        stratum_g2="pyramid", relations=["chóp tam giác đều S.ABC", "SG vuông góc (ABC)"],
        visual_elements=["pyramid S.ABC", "centroid G", "altitude SG"], necessary_deps=["centroid G", "projection foot"],
    ))
    cases.append(_wrap_poly(
        BG._trapezoid_pyr("CQ_04_PYR_TRAP", "pyramid", 78, 39, 80, 89, 0, 0, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "pyramid", problem_text_vi="Cho hình chóp K.EFGH có đáy EFGH là hình thang vuông tại E và H với EF = 78a, HG = 39a, EH = 80a và KE = 89a vuông góc với đáy. Tính thể tích khối chóp."),
        stratum_g2="pyramid", relations=["đáy EFGH là hình thang vuông", "KE vuông góc (EFGH)"],
        visual_elements=["trapezoid pyramid K.EFGH", "altitude KE"], necessary_deps=["trapezoid base area", "altitude KE"],
    ))

    # ── 2. prism (3 pos) ───────────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._tri_prism("CQ_05_PRM_RTRI", "prism", 39, 80, 89, 0, 0, [{"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"}], "prism", family="CICESQ_PRISM", problem_text_vi="Cho hình lăng trụ đứng MNP.M'N'P' có đáy MNP vuông tại N với NM = 39a, NP = 80a và chiều cao NN' = 89a. Tính thể tích khối lăng trụ."),
        stratum_g2="prism", relations=["lăng trụ đứng MNP.M'N'P'", "NN' vuông góc (MNP)"],
        visual_elements=["right prism MNP.M'N'P'", "lateral edge NN'"], necessary_deps=["base triangle MNP", "height NN'"],
    ))
    cases.append(_wrap_poly(
        BG._hex_prism("CQ_06_PRM_HEX", "prism", 48, 55, 0, 0, [{"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"}], "prism", problem_text_vi="Cho lăng trụ lục giác đứng ABCDEF.A'B'C'D'E'F' có đáy tỉ lệ r = 48a và chiều cao 55a. Tính thể tích khối lăng trụ."),
        stratum_g2="prism", relations=["lăng trụ lục giác ABCDEF.A'B'C'D'E'F'"],
        visual_elements=["hexagonal prism", "parallel hexagonal faces"], necessary_deps=["hexagon base", "prism height"],
    ))
    cases.append(_wrap_poly(
        BG._tri_prism("CQ_07_PRM_OBL", "prism", 33, 56, 65, 12, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["M", "N", "P"], "plane2": ["M'", "N'", "P'"]}, "length_unit": "a"}], "prism", family="CICESQ_PRISM", problem_text_vi="Cho lăng trụ xiên MNP.M'N'P' có đáy (MNP) vuông tại N và chiều cao h = 65a. Tính khoảng cách giữa (MNP) và (M'N'P')."),
        stratum_g2="prism", relations=["lăng trụ xiên MNP.M'N'P'", "(MNP) // (M'N'P')"],
        visual_elements=["oblique prism MNP.M'N'P'", "perpendicular plane-to-plane segment"], necessary_deps=["altitude projection"],
    ))

    # ── 3. parallelepiped_box_cube (3 pos) ─────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_08_BOX_CUBOID", "parallelepiped_box_cube", 48, 55, 73, 0, 0, [{"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "parallelepiped_box_cube", family="CICESQ_BOX", problem_text_vi="Cho hình hộp chữ nhật PQRS.P'Q'R'S' có PQ = 48a, PS = 55a, PP' = 73a. Tính thể tích khối hộp."),
        stratum_g2="parallelepiped_box_cube", relations=["hình hộp chữ nhật PQRS.P'Q'R'S'"],
        visual_elements=["rectangular cuboid PQRS.P'Q'R'S'"], necessary_deps=["orthogonal edges PQ, PS, PP'"],
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_09_BOX_CUBE", "parallelepiped_box_cube", 59, 59, 59, 0, 0, [
            {"goal_kind": "polygon_area", "operands": {"points": ["P'", "Q", "S"]}, "length_unit": "a"},
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
        ], "parallelepiped_box_cube", family="CICESQ_CUBE", problem_text_vi="Cho hình lập phương PQRS.P'Q'R'S' có cạnh bằng 59a. Tính diện tích tam giác P'QS và khoảng cách giữa P'Q và RS."),
        stratum_g2="parallelepiped_box_cube", relations=["hình lập phương PQRS.P'Q'R'S'"],
        visual_elements=["cube PQRS.P'Q'R'S'", "triangle P'QS", "skew lines P'Q and RS"], necessary_deps=["equilateral triangle P'QS", "skew projection distance"],
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_10_BOX_OBL", "parallelepiped_box_cube", 43, 57, 67, 15, 11, [{"goal_kind": "solid_volume", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}], "parallelepiped_box_cube", family="CICESQ_PARALLELEPIPED", problem_text_vi="Cho hình hộp xiên PQRS.P'Q'R'S' có đáy chữ nhật 43a và 57a, chiều cao h = 67a. Tính thể tích khối hộp."),
        stratum_g2="parallelepiped_box_cube", relations=["hình hộp xiên PQRS.P'Q'R'S'"],
        visual_elements=["oblique parallelepiped", "projected altitude"], necessary_deps=["altitude onto (PQRS)"],
    ))

    # ── 4. parallelism (3 pos) ─────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_11_PAR_L2P", "parallelism", 52, 64, 76, 0, 0, [{"goal_kind": "distance_line_plane", "operands": {"line": ["E", "F"], "plane": ["K", "G", "H"]}, "length_unit": "a"}], "parallelism", family="CICESQ_PARALLEL", problem_text_vi="Cho hình chóp K.EFGH có đáy EFGH là hình chữ nhật 52a x 64a, KE = 76a vuông góc đáy. Tính khoảng cách từ đường thẳng EF tới (KGH)."),
        stratum_g2="parallelism", relations=["EF // GH", "EF // (KGH)"],
        visual_elements=["pyramid K.EFGH", "parallel line EF to plane (KGH)", "perpendicular distance foot"], necessary_deps=["parallel line-plane equivalence", "altitude projection"],
    ))
    cases.append(_wrap_poly(
        BG._hex_prism("CQ_12_PAR_P2P", "parallelism", 37, 61, 13, 7, [{"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"}], "parallelism", problem_text_vi="Cho lăng trụ lục giác ABCDEF.A'B'C'D'E'F' có hai mặt đáy song song cách nhau 61a. Tính khoảng cách giữa (ABC) và (A'B'C')."),
        stratum_g2="parallelism", relations=["(ABC) // (A'B'C')"],
        visual_elements=["parallel hexagonal planes (ABC), (A'B'C')"], necessary_deps=["point-to-plane reduction"],
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_13_PAR_OPPFACE", "parallelism", 44, 58, 72, 0, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "Q'"], "plane2": ["S", "R", "R'"]}, "length_unit": "a"}], "parallelism", family="CICESQ_PARALLEL", problem_text_vi="Cho hình hộp chữ nhật PQRS.P'Q'R'S' có PQ = 44a, PS = 58a, PP' = 72a. Tính khoảng cách giữa (PQQ') và (SRR')."),
        stratum_g2="parallelism", relations=["mặt (PQQ') // mặt (SRR')"],
        visual_elements=["parallel opposite faces", "distance segment"], necessary_deps=["face-to-face normal distance"],
    ))

    # ── 5. perpendicularity (3 pos) ────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._tri_pyr("CQ_14_PERP_EDGE", "perpendicularity", 63, 16, 65, 0, 0, [{"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "V"]}, "length_unit": "a"}], "perpendicularity", family="CICESQ_PERP", problem_text_vi="Cho hình chóp T.UVW có TU vuông góc (UVW), đáy UVW vuông tại U với UV = 63a, UW = 16a và TU = 65a. Tính diện tích tam giác TUV."),
        stratum_g2="perpendicularity", relations=["TU vuông góc (UVW)", "đáy UVW vuông tại U"],
        visual_elements=["right tetrahedron T.UVW", "face triangle TUV"], necessary_deps=["right angle perpendicularity"],
    ))
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_15_PERP_THREEP", "perpendicularity", 56, 33, 65, 0, 0, [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["K", "E", "F"]}, "length_unit": "a"}], "perpendicularity", family="CICESQ_PERP", problem_text_vi="Cho hình chóp K.EFGH có đáy hình chữ nhật EF = 56a, EH = 33a và KE = 65a vuông góc đáy. Tính góc giữa đường thẳng KG và mặt phẳng (KEF)."),
        stratum_g2="perpendicularity", relations=["FG vuông góc (KEF)", "KE vuông góc (EFGH)"],
        visual_elements=["pyramid K.EFGH", "perpendicular plane (KEF)", "projection foot F"], necessary_deps=["three-perpendiculars theorem"],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_16_PERP_MIDNORM", stratum_g2="perpendicularity", family="CICESQ_PERP",
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 17a, SA vuông góc với (ABCD) và SA = 23a. Gọi M là trung điểm SC. Tính khoảng cách từ M đến (ABCD).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "17a"}, "quote": "đáy ABCD là hình vuông cạnh 17a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "23a"}, "quote": "SA = 23a", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "M", "segment": ["S", "C"]}, "quote": "Gọi M là trung điểm SC", "solid_id": "s1"},
        ],
        derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "distance", "target": {"point": "M", "plane": ["A", "B", "C", "D"]}, "solid_id": "s1", "quote": "Tính khoảng cách từ M đến (ABCD)"}],
        oracle_answers={"q1": "23a/2"}, applicability="geometric_construction_problem",
        witness_formula="d(M,(ABCD))=SA/2=23a/2", visual_elements=["pyramid S.ABCD", "midpoint M on SC", "perpendicular foot on AC"],
        required_relations=["SA ⟂ (ABCD)", "M midpoint SC"], necessary_deps=["midpoint M", "altitude halving"],
    ))

    # ── 6. projection_foot (3 pos) ─────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_17_PROJ_FOOT", "projection_foot", 55, 55, 48, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "P_f", "plane": ["E", "F", "G"]}, "length_unit": "a"}], "projection_foot", family="CICESQ_PROJ", pending=[BG._pend("p1", "op.plane_through_three_points", "pl_kfg", {"a": "K", "b": "F", "c": "G"}), BG._pend("p2", "op.project_point_to_plane", "P_f", {"point": "E", "plane": "pl_kfg"})], problem_text_vi="Cho hình chóp K.EFGH đáy vuông cạnh 55a, KE = 48a vuông góc đáy. Gọi P_f là hình chiếu vuông góc của E lên (KFG). Tính khoảng cách từ P_f đến (EFGH)."),
        stratum_g2="projection_foot", relations=["hình chiếu vuông góc P_f của E lên (KFG)"],
        visual_elements=["pyramid K.EFGH", "plane (KFG)", "orthogonal projection P_f"], necessary_deps=["plane (KFG)", "project E to (KFG)"],
    ))
    cases.append(_wrap_poly(
        BG._trapezoid_pyr("CQ_18_PROJ_AREA", "projection_foot", 85, 36, 77, 84, 0, 0, [{"goal_kind": "polygon_area", "operands": {"points": ["K", "E", "P_g"]}, "length_unit": "a"}], "projection_foot", pending=[BG._pend("p1", "op.plane_through_three_points", "pl_kfg", {"a": "K", "b": "F", "c": "G"}), BG._pend("p2", "op.project_point_to_plane", "P_g", {"point": "E", "plane": "pl_kfg"})], problem_text_vi="Cho hình chóp thang vuông K.EFGH có KE vuông góc đáy. Gọi P_g là hình chiếu của E lên (KFG). Tính diện tích tam giác KEP_g."),
        stratum_g2="projection_foot", relations=["P_g là hình chiếu của E lên (KFG)"],
        visual_elements=["trapezoid pyramid K.EFGH", "plane (KFG)", "projected foot P_g", "triangle KEP_g"], necessary_deps=["plane (KFG)", "projection foot P_g"],
    ))
    cases.append(_wrap_poly(
        BG._tri_prism("CQ_19_PROJ_ORTHO", "projection_foot", 40, 42, 58, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "H_p", "plane": ["M", "N", "P"]}, "length_unit": "a"}], "projection_foot", family="CICESQ_PROJ", pending=[BG._pend("p1", "op.plane_through_three_points", "pl_mp_p", {"a": "M'", "b": "N", "c": "P"}), BG._pend("p2", "op.project_point_to_plane", "H_p", {"point": "M", "plane": "pl_mp_p"})], problem_text_vi="Cho hình lăng trụ đứng MNP.M'N'P' có đáy MNP vuông tại N. Gọi H_p là hình chiếu của M lên (M'NP). Tính khoảng cách từ H_p đến (MNP)."),
        stratum_g2="projection_foot", relations=["H_p là hình chiếu của M lên (M'NP)"],
        visual_elements=["right prism MNP.M'N'P'", "plane (M'NP)", "foot H_p"], necessary_deps=["plane (M'NP)", "project M onto (M'NP)"],
    ))

    # ── 7. distance (4 pos) ────────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_20_DIST_P2PL", "distance", 48, 55, 73, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "distance", family="CICESQ_DIST", problem_text_vi="Cho hình chóp K.EFGH có đáy chữ nhật EF = 48a, EH = 55a và KE = 73a vuông góc đáy. Tính khoảng cách từ E đến (KFG)."),
        stratum_g2="distance", relations=["KE vuông góc (EFGH)"],
        visual_elements=["pyramid K.EFGH", "distance segment from E to (KFG)"], necessary_deps=["foot on KF"],
    ))
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_21_DIST_P2LN", "distance", 60, 60, 91, 0, 0, [{"goal_kind": "distance_point_line", "operands": {"point": "E", "line": ["K", "G"]}, "length_unit": "a"}], "distance", family="CICESQ_DIST", problem_text_vi="Cho hình chóp K.EFGH có đáy vuông cạnh 60a và KE = 91a vuông góc đáy. Tính khoảng cách từ E đến đường thẳng KG."),
        stratum_g2="distance", relations=["KE vuông góc EG"],
        visual_elements=["pyramid K.EFGH", "right triangle KEG", "altitude to KG"], necessary_deps=["diagonal EG", "perpendicular from E to KG"],
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_22_DIST_SKEW1", "distance", 51, 68, 85, 0, 0, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"}], "distance", family="CICESQ_DIST", problem_text_vi="Cho hình hộp chữ nhật PQRS.P'Q'R'S' có kích thước 51a, 68a, 85a. Tính khoảng cách giữa hai đường thẳng chéo nhau P'Q và RS."),
        stratum_g2="distance", relations=["P'Q và RS chéo nhau"],
        visual_elements=["cuboid PQRS.P'Q'R'S'", "skew lines P'Q and RS", "auxiliary parallel plane"], necessary_deps=["auxiliary plane containing P'Q parallel to RS"],
    ))
    cases.append(_wrap_poly(
        BG._tri_pyr("CQ_23_DIST_SKEW2", "distance", 57, 76, 95, 0, 0, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "V"], "line2": ["U", "W"]}, "length_unit": "a"}], "distance", family="CICESQ_DIST", problem_text_vi="Cho tứ diện T.UVW có TU, UV, UW đôi một vuông góc với độ dài lần lượt 95a, 57a, 76a. Tính khoảng cách giữa hai cạnh đối TV và UW."),
        stratum_g2="distance", relations=["TV và UW chéo nhau"],
        visual_elements=["tetrahedron T.UVW", "skew edges TV and UW"], necessary_deps=["common perpendicular projection"],
    ))

    # ── 8. angle (4 pos) ───────────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_24_ANG_L2PL", "angle", 63, 63, 71, 0, 0, [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}], "angle", family="CICESQ_ANGLE", problem_text_vi="Cho hình chóp K.EFGH đáy vuông cạnh 63a, KE = 71a vuông góc đáy. Tính góc giữa đường thẳng KG và mặt phẳng (EFGH)."),
        stratum_g2="angle", relations=["KE vuông góc (EFGH)"],
        visual_elements=["pyramid K.EFGH", "projected line EG", "angle KGE"], necessary_deps=["projection EG of KG on (EFGH)"],
    ))
    cases.append(_wrap_poly(
        BG._cf_poly("CQ_25_ANG_DIHED1", "angle", "CICESQ_ANGLE", "angle", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}, {"S": [18, 18, 83], "A": [0, 0, 0], "B": [54, 0, 0], "C": [0, 54, 0]}, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "length_unit": "a"}], metric_strs=[["1", "1/2", "0"], ["1/2", "1", "0"], ["0", "0", "1"]], problem_text_vi="Cho hình chóp tam giác đều S.ABC cạnh đáy 54a, chiều cao SG = 83a. Tính góc nhị diện giữa (SBC) và (ABC)."),
        stratum_g2="angle", relations=["chóp đều S.ABC"],
        visual_elements=["pyramid S.ABC", "midpoint M of BC", "dihedral angle S-BC-A"], necessary_deps=["common edge BC", "dihedral plane vectors"],
    ))
    cases.append(_wrap_poly(
        BG._hex_prism("CQ_26_ANG_DIHED2", "angle", 41, 67, 0, 0, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"}], "angle", problem_text_vi="Cho lăng trụ lục giác đứng ABCDEF.A'B'C'D'E'F' có thông số r = 41a, h = 67a. Tính góc giữa (A'BF) và (ABC)."),
        stratum_g2="angle", relations=["lăng trụ lục giác đứng"],
        visual_elements=["hexagonal prism", "inclined plane (A'BF)", "dihedral angle"], necessary_deps=["intersection line BF", "plane normals"],
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_27_ANG_LINES", "angle", 43, 57, 71, 0, 0, [{"goal_kind": "angle_lines", "operands": {"line1": ["P'", "Q"], "line2": ["Q'", "R"]}, "length_unit": "a"}], "angle", family="CICESQ_ANGLE", problem_text_vi="Cho hình hộp chữ nhật PQRS.P'Q'R'S' kích thước 43a, 57a, 71a. Tính góc giữa hai đường thẳng P'Q và Q'R."),
        stratum_g2="angle", relations=["hình hộp chữ nhật PQRS.P'Q'R'S'"],
        visual_elements=["cuboid PQRS.P'Q'R'S'", "face diagonals P'Q and Q'R"], necessary_deps=["direction vectors / triangle shift"],
    ))

    # ── 9. section (4 pos) ─────────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_28_SEC_PYR", "section", 48, 64, 72, 0, 0, [{"goal_kind": "section_area", "operands": {"plane": ["M_s", "F", "G"]}, "length_unit": "a"}], "section", family="CICESQ_SECTION", pending=[BG._pend("p1", "op.midpoint_segment", "M_s", {"a": "K", "b": "E"})], problem_text_vi="Cho hình chóp K.EFGH đáy chữ nhật EF = 48a, EH = 64a, KE = 72a vuông góc đáy, M_s là trung điểm KE. Tính diện tích thiết diện cắt bởi mặt phẳng (M_sFG)."),
        stratum_g2="section", relations=["thiết diện bởi mặt phẳng (M_sFG)", "M_s trung điểm KE"],
        visual_elements=["pyramid K.EFGH", "midpoint M_s", "trapezoid section"], necessary_deps=["midpoint M_s", "parallel edge intersection on KH"],
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_29_SEC_BOX", "section", 47, 53, 69, 0, 0, [{"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"}], "section", family="CICESQ_SECTION", problem_text_vi="Cho hình hộp chữ nhật PQRS.P'Q'R'S' có kích thước 47a, 53a, 69a. Tính diện tích thiết diện cắt bởi mặt phẳng (P'QS)."),
        stratum_g2="section", relations=["thiết diện của (P'QS) với hình hộp"],
        visual_elements=["cuboid", "section polygon P'QS"], necessary_deps=["polyhedral plane slicing"],
    ))
    # Sphere section (circle area) via typed_fact_next/2 (R=41, d=9 -> r_sec=40 -> 1600*pi)
    cases.append(_wrap_tfn(
        pid="CQ_30_SEC_SPH_C", stratum_g2="section", family="CICESQ_SECTION",
        problem_text="Cho mặt cầu (M9) tâm I bán kính R = 41. Mặt phẳng (P) cách tâm I một khoảng bằng 9 cắt mặt cầu theo một đường tròn. Tính diện tích thiết diện.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(M9)", "quote": "Cho mặt cầu (M9) tâm I bán kính R = 41", "center": "I", "radius": "41"}],
        premises=[],
        derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "at_distance_from_center", "distance_from_center": "9", "section_shape": "circle", "quote": "Mặt phẳng (P) cách tâm I một khoảng bằng 9 cắt mặt cầu theo một đường tròn"}],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho mặt cầu (M9)"}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "cắt mặt cầu theo một đường tròn"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": "Tính diện tích thiết diện."}],
        oracle_answers={"q1": "1600π"}, applicability="derived_object_construction_problem",
        witness_formula="r_sec=sqrt(41^2-9^2)=40, A=1600pi", visual_elements=["sphere (M9)", "cutting plane (P)", "circle section radius 40"],
        required_relations=["d(I,(P)) = 9 < R"], necessary_deps=["cutting circle center projection", "section radius sqrt(R^2-d^2)"],
    ))
    # Cone parallel section via typed_fact_next/2 (R=22, SO=33, k=4/11 -> r_sec=8 -> 64pi)
    cases.append(_wrap_tfn(
        pid="CQ_31_SEC_CONE_P", stratum_g2="section", family="CICESQ_SECTION",
        problem_text="Cho hình nón (K7) đỉnh S, tâm đáy O, bán kính đáy R = 22 và chiều cao SO = 33. Mặt phẳng (Q) song song với đáy và cắt trục SO tại M sao cho SM/SO = 4/11 cắt hình nón theo một đường tròn. Tính diện tích thiết diện.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(K7)", "quote": "Cho hình nón (K7) đỉnh S, tâm đáy O, bán kính đáy R = 22 và chiều cao SO = 33", "center": "O", "apex_or_top": "S", "radius": "22", "height": "33"}],
        premises=[],
        derived_sections=[{"section_id": "td", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": "4/11", "through_point": "M", "section_shape": "circle", "quote": "Mặt phẳng (Q) song song với đáy và cắt trục SO tại M sao cho SM/SO = 4/11 cắt hình nón theo một đường tròn"}],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (K7)"}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "cắt hình nón theo một đường tròn"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": "Tính diện tích thiết diện."}],
        oracle_answers={"q1": "64π"}, applicability="derived_object_construction_problem",
        witness_formula="r_sec=(4/11)*22=8, A=64pi", visual_elements=["cone (K7)", "cutting plane (Q)", "circle section"],
        required_relations=["(Q) // đáy", "SM/SO = 4/11"], necessary_deps=["axis point M", "homothetic circle radius"],
    ))

    # ── 10. sphere (4 pos) ─────────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._cf_poly("CQ_32_SPH_CIRCUM", "sphere", "CICESQ_SPHERE", "sphere", {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}, {"S": [0, 0, 65], "A": [0, 0, 0], "B": [16, 0, 0], "C": [16, 63, 0]}, [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"}]),
        stratum_g2="sphere", relations=["SA vuông góc (ABC)", "AB vuông góc BC"],
        visual_elements=["pyramid S.ABC", "circumscribed sphere witness"], necessary_deps=["base circumcenter", "sphere center & radius"],
    ))
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_33_SPH_INS", "sphere", 56, 56, 45, 28, 28, [{"goal_kind": "inscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "sphere", family="CICESQ_SPHERE", problem_text_vi="Cho hình chóp tứ giác đều K.EFGH cạnh đáy 56a, chiều cao 45a. Tính bán kính mặt cầu nội tiếp hình chóp K.EFGH."),
        stratum_g2="sphere", relations=["hình chóp tứ giác đều K.EFGH"],
        visual_elements=["regular pyramid K.EFGH", "inscribed sphere"], necessary_deps=["insphere center on altitude", "tangent face radius"],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_34_SPH_CONE_HOST", stratum_g2="sphere", family="CICESQ_SPHERE",
        problem_text="Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 16 và chiều cao SO = 63. Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O. Tính bán kính mặt cầu (I).",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": "Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = 16 và chiều cao SO = 63", "center": "O", "apex_or_top": "S", "radius": "16", "height": "63"}, {"solid_id": "sph", "solid_type": "sphere", "notation": "(I)", "circumscribes": "s1", "quote": "Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O.", "center": "I"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón đỉnh S"}, {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": "Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "radius", "solid_id": "sph", "target": {"solid": "sph"}, "quote": "Tính bán kính mặt cầu (I)."}],
        oracle_answers={"q1": "4225/126"}, applicability="geometric_construction_problem",
        witness_formula="R=(63^2+16^2)/(2*63)=4225/126", visual_elements=["cone S.O", "circumscribed sphere (I) with center I on axis"],
        required_relations=["(I) circumscribes cone S.O"], necessary_deps=["cone geometry", "axial circumcenter formula"],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_35_SPH_VOL", stratum_g2="sphere", family="CICESQ_SPHERE",
        problem_text="Cho mặt cầu (C8) tâm K bán kính R = 17a. Tính thể tích khối cầu (C8).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(C8)", "quote": "Cho mặt cầu (C8) tâm K bán kính R = 17a", "center": "K", "radius": "17a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho mặt cầu (C8)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối cầu (C8)."}],
        oracle_answers={"q1": "19652πa³/3"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="V=(4/3)*pi*17^3=19652pi/3", visual_elements=["sphere (C8) center K radius 17a"],
        required_relations=["radius R = 17a"], necessary_deps=[],
    ))

    # ── 11. cylinder (3 pos) ───────────────────────────────────────────────────
    cases.append(_wrap_tfn(
        pid="CQ_36_CYL_VOL", stratum_g2="cylinder", family="CICESQ_CYLINDER",
        problem_text="Cho hình trụ (H6) có tâm của hai đáy là O và O', bán kính đáy R = 13a và chiều cao OO' = 29a. Tính thể tích khối trụ (H6).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cylinder", "notation": "(H6)", "quote": "Cho hình trụ (H6) có tâm của hai đáy là O và O', bán kính đáy R = 13a và chiều cao OO' = 29a.", "center": "O", "apex_or_top": "O'", "radius": "13a", "height": "29a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình trụ (H6) có tâm của hai đáy là O và O', bán kính đáy R = 13a và chiều cao OO' = 29a."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ (H6)."}],
        oracle_answers={"q1": "4901πa³"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="V=pi*13^2*29=4901pi", visual_elements=["cylinder (H6) with centers O, O'"],
        required_relations=["R=13a", "h=OO'=29a"], necessary_deps=[],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_37_CYL_TSA", stratum_g2="cylinder", family="CICESQ_CYLINDER",
        problem_text="Cho hình trụ (T7) có tâm của hai đáy là E và F, bán kính đáy R = 19 và chiều cao EF = 31. Tính diện tích toàn phần hình trụ (T7).",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cylinder", "notation": "(T7)", "quote": "Cho hình trụ (T7) có tâm của hai đáy là E và F, bán kính đáy R = 19 và chiều cao EF = 31.", "center": "E", "apex_or_top": "F", "radius": "19", "height": "31"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình trụ (T7) có tâm của hai đáy là E và F, bán kính đáy R = 19 và chiều cao EF = 31."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích toàn phần hình trụ (T7)."}],
        oracle_answers={"q1": "1900π"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="Stp=2*pi*19*(31+19)=1900pi", visual_elements=["cylinder (T7) with bases E, F"],
        required_relations=["R=19", "h=31"], necessary_deps=[],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_38_CYL_AXIAL", stratum_g2="cylinder", family="CICESQ_CYLINDER",
        problem_text="Cho hình trụ (T8) có bán kính đáy bằng 21a và chiều cao bằng 37a. Mặt phẳng (P) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật.",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cylinder", "notation": "(T8)", "quote": "Cho hình trụ (T8) có bán kính đáy bằng 21a và chiều cao bằng 37a.", "radius": "21a", "height": "37a"}],
        premises=[],
        derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "axial_section", "section_shape": "polygon", "quote": "Mặt phẳng (P) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật."}],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình trụ (T8) có bán kính đáy bằng 21a và chiều cao bằng 37a."}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) đi qua trục của hình trụ cắt hình trụ theo một hình chữ nhật."}],
        math_goals=[], oracle_answers={}, applicability="geometric_construction_problem",
        witness_formula="cylinder axial section -> RECTANGLE_PARALLEL_TO_AXIS", visual_elements=["cylinder (T8)", "axial rectangle section"],
        required_relations=["(P) contains axis OO'"], necessary_deps=["axial plane through OO'"],
        expected_construct_section_type="RECTANGLE_PARALLEL_TO_AXIS",
    ))

    # ── 12. cone (3 pos) ───────────────────────────────────────────────────────
    cases.append(_wrap_tfn(
        pid="CQ_39_CONE_LAT", stratum_g2="cone", family="CICESQ_CONE",
        problem_text="Cho hình nón (N8) đỉnh S, tâm đáy O, bán kính đáy R = 33a và chiều cao SO = 56a. Tính diện tích xung quanh hình nón (N8).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N8)", "quote": "Cho hình nón (N8) đỉnh S, tâm đáy O, bán kính đáy R = 33a và chiều cao SO = 56a", "center": "O", "apex_or_top": "S", "radius": "33a", "height": "56a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (N8)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích xung quanh hình nón (N8)."}],
        oracle_answers={"q1": "2145πa²"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="l=sqrt(33^2+56^2)=65, Sxq=pi*33*65=2145pi", visual_elements=["cone (N8) apex S base O"],
        required_relations=["R=33a", "h=56a"], necessary_deps=[],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_40_CONE_VOL", stratum_g2="cone", family="CICESQ_CONE",
        problem_text="Cho hình nón (N9) đỉnh S, tâm đáy O, bán kính đáy R = 27a và chiều cao SO = 43a. Tính thể tích khối nón (N9).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N9)", "quote": "Cho hình nón (N9) đỉnh S, tâm đáy O, bán kính đáy R = 27a và chiều cao SO = 43a", "center": "O", "apex_or_top": "S", "radius": "27a", "height": "43a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (N9)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón (N9)."}],
        oracle_answers={"q1": "10449πa³"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="V=(1/3)*pi*27^2*43=10449pi", visual_elements=["cone (N9) apex S base O"],
        required_relations=["R=27a", "h=43a"], necessary_deps=[],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_41_CONE_AXIAL", stratum_g2="cone", family="CICESQ_CONE",
        problem_text="Cho hình nón (N10) có bán kính đáy bằng 17a và chiều cao bằng 41a. Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác.",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N10)", "quote": "Cho hình nón (N10) có bán kính đáy bằng 17a và chiều cao bằng 41a.", "radius": "17a", "height": "41a"}],
        premises=[],
        derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "axial_section", "section_shape": "polygon", "quote": "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác."}],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (N10) có bán kính đáy bằng 17a và chiều cao bằng 41a."}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": "Mặt phẳng (P) qua trục của hình nón cắt hình nón theo một tam giác."}],
        math_goals=[], oracle_answers={}, applicability="geometric_construction_problem",
        witness_formula="cone axial section -> ISOSCELES_TRIANGLE_THROUGH_APEX", visual_elements=["cone (N10)", "isosceles axial triangle section"],
        required_relations=["(P) contains axis SO"], necessary_deps=["axial plane through SO"],
        expected_construct_section_type="ISOSCELES_TRIANGLE_THROUGH_APEX",
    ))

    # ── 13. derived_solids (3 pos) ─────────────────────────────────────────────
    for idx, (pid, r_v, h_v, k_str, mode, ans_s) in enumerate([
        ("CQ_42_DER_SUBVOL", 18, 27, "2/3", "volume_ratio", "8/27"),
        ("CQ_43_DER_RESVOL1", 21, 35, "3/7", "residual_volume", "4740πa³"),
        ("CQ_44_DER_RESVOL2", 18, 25, "2/3", "residual_volume", "1900πa³"),
    ]):
        # Verify independently with Fraction
        kf = Fraction(k_str)
        if mode == "volume_ratio":
            assert _fmt_unit_exact(kf * kf * kf, 0, "1") == ans_s
        else:
            vres = (Fraction(1) - kf * kf * kf) * Fraction(r_v * r_v * h_v, 3)
            assert _fmt_unit_exact(RD.multiply(vres, CV.PI), 3, "a") == ans_s, _fmt_unit_exact(RD.multiply(vres, CV.PI), 3, "a")
        u_str = "1" if mode == "volume_ratio" else "a"
        u_txt = "" if u_str == "1" else u_str
        qs = f"Cho hình nón (D{idx+1}) đỉnh S, tâm đáy O, bán kính đáy R = {r_v}{u_txt} và chiều cao SO = {h_v}{u_txt}."
        qsec = f"Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ {k_str} tính từ đỉnh S cắt hình nón theo một đường tròn."
        qder = "Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."
        qg = "Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu." if mode == "volume_ratio" else "Tính thể tích khối nón cụt."
        m_goal = {"goal_id": "q1", "kind": mode, "numerator_solid_id": "kn", "denominator_solid_id": "s1", "quote": qg} if mode == "volume_ratio" else {"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "s1", "cut_solid_id": "kn", "quote": qg}
        cases.append(_wrap_tfn(
            pid=pid, stratum_g2="derived_solids", family="CICESQ_DERIVED",
            problem_text=f"{qs} {qsec} {qder} {qg}", length_unit=u_str,
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": f"(D{idx+1})", "quote": qs, "center": "O", "apex_or_top": "S", "radius": f"{r_v}{u_txt}", "height": f"{h_v}{u_txt}"}],
            premises=[],
            derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": k_str, "section_shape": "circle", "quote": qsec}],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs}, {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec}, {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "s1", "target_section_id": "td", "apex_ref": "S", "quote": qder}],
            math_goals=[m_goal], oracle_answers={"q1": ans_s}, applicability="derived_object_construction_problem",
            witness_formula=f"ratio={k_str}", visual_elements=["parent cone", "section circle", "derived subsolid kn"],
            required_relations=[f"SM/SO={k_str}"], necessary_deps=["section circle", "derived subsolid kn"],
        ))

    # ── 14. multi_goal (3 pos) ─────────────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._hex_prism("CQ_45_MG_HEX", "multi_goal", 53, 83, 19, 0, [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ], "multi_goal", problem_text_vi="Cho lăng trụ lục giác xiên ABCDEF.A'B'C'D'E'F'. Tính khoảng cách hai đáy, góc giữa (A'BF) và (ABC), và thể tích khối lăng trụ."),
        stratum_g2="multi_goal", relations=["lăng trụ xiên lục giác đều"],
        visual_elements=["hexagonal prism", "projected height A'H", "dihedral plane (A'BF)"], necessary_deps=["shared projection foot H"],
        applicability="multi_step_geometry_problem",
    ))
    cases.append(_wrap_poly(
        BG._rect_pyr("CQ_46_MG_PYR", "multi_goal", 49, 63, 81, 0, 0, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
        ], "multi_goal", family="CICESQ_MULTI_GOAL"),
        stratum_g2="multi_goal", relations=["KE vuông góc (EFGH)", "đáy EFGH hình chữ nhật"],
        visual_elements=["pyramid K.EFGH", "distance foot on KF", "dihedral angle K-FG-E"], necessary_deps=["shared altitude KE"],
        applicability="multi_step_geometry_problem",
    ))
    cases.append(_wrap_poly(
        BG._rect_prism("CQ_47_MG_BOX", "multi_goal", 46, 62, 78, 0, 0, [
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
            {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
        ], "multi_goal", family="CICESQ_MULTI_GOAL"),
        stratum_g2="multi_goal", relations=["hình hộp chữ nhật"],
        visual_elements=["cuboid PQRS.P'Q'R'S'", "section triangle P'QS", "skew distance"], necessary_deps=["plane (P'QR'S) helper"],
        applicability="multi_step_geometry_problem",
    ))

    # ── 15. deep_dependencies (3 pos) ──────────────────────────────────────────
    cases.append(_wrap_poly(
        BG._tri_pyr("CQ_48_DEEP_CENT", "deep_dependencies", 149, 181, 229, 31, 17, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "G_c", "plane": ["T", "V", "W"]}, "length_unit": "a"},
            {"goal_kind": "segment_length", "operands": {"a": "M_1", "b": "G_c"}, "length_unit": "a"},
        ], "deep_dependencies", family="CICESQ_DEEP", pending=[
            BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "T", "b": "U"}),
            BG._pend("p2", "op.triangle_centroid", "G_c", {"a": "M_1", "b": "V", "c": "W"}),
            BG._pend("p_d", "op.midpoint_segment", "D_unused", {"a": "U", "b": "V"}),
        ]),
        stratum_g2="deep_dependencies", relations=["M_1 trung điểm TU", "G_c trọng tâm M_1VW"],
        visual_elements=["tetrahedron T.UVW", "midpoint M_1", "centroid G_c"], necessary_deps=["M_1 before G_c", "distractor D_unused excluded from necessity"],
        applicability="multi_step_geometry_problem",
    ))
    cases.append(_wrap_poly(
        BG._cf_poly("CQ_49_DEEP_ORTHO", "deep_dependencies", "CICESQ_DEEP", "deep_dependencies", {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}, {"T": [27, 43, 211], "U": [0, 0, 0], "V": [173, 0, 0], "W": [67, 199, 0]}, [
            {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
            {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
        ], pending=[
            BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"}),
            BG._pend("p_d", "op.midpoint_segment", "M_unused", {"a": "V", "b": "W"}),
        ]),
        stratum_g2="deep_dependencies", relations=["H_o trực tâm UVW"],
        visual_elements=["pyramid T.UVW", "orthocenter H_o", "triangle TUH_o"], necessary_deps=["orthocenter H_o before triangle area and distance"],
        applicability="multi_step_geometry_problem",
    ))
    cases.append(_wrap_tfn(
        pid="CQ_50_DEEP_DESC", stratum_g2="deep_dependencies", family="CICESQ_DEEP",
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 6a, SA vuông góc với (ABCD) và SA = 10a. Gọi M là điểm trên cạnh SB sao cho SM = 1/3 SB. Gọi N là trung điểm của MD. Tính diện tích tam giác NAB.",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "6a"}, "quote": "đáy ABCD là hình vuông cạnh 6a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "10a"}, "quote": "SA = 10a", "solid_id": "s1"},
            {"kind": "divide_segment", "args": {"point": "M", "segment": ["S", "B"], "ratio": "1/3"}, "quote": "SM = 1/3 SB", "solid_id": "s1"},
            {"kind": "midpoint", "args": {"point": "N", "segment": ["M", "D"]}, "quote": "Gọi N là trung điểm của MD", "solid_id": "s1"},
        ],
        derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        math_goals=[{"goal_id": "q1", "kind": "polygon_area", "target": {"vertices": ["N", "A", "B"]}, "solid_id": "s1", "quote": "Tính diện tích tam giác NAB."}],
        oracle_answers={"q1": "15a²/2"}, applicability="multi_step_geometry_problem",
        witness_formula="z(M)=20a/3, y(M)=2a -> z(N)=10a/3, y(N)=4a, h_AB=sqrt((10a/3)^2+(4a)^2)? wait x=0-> (z(N)=10/3,y(N)=4)->d(N,AB)=? wait z(N)^2+(3-?)" ,
        visual_elements=["pyramid S.ABCD", "divide point M", "midpoint N", "triangle NAB"],
        required_relations=["SM/SB = 1/3", "N midpoint MD"], necessary_deps=["divide_segment M before midpoint N"],
    ))

    # Fix exact oracle answer for CQ_50_DEEP_DESC! Wait: let's verify coordinates of A(0,0,0), B(6,0,0), C(6,6,0), D(0,6,0), S(0,0,10)
    # Wait: M = S + (1/3)(B - S) = (2, 0, 20/3). D = (0, 6, 0).
    # N = (M + D)/2 = (1, 3, 10/3). Segment AB is along x-axis (y=0, z=0), length = 6.
    # Distance from N(1, 3, 10/3) to line AB (y=0, z=0) is sqrt(3^2 + (10/3)^2) = sqrt(9 + 100/9) = sqrt(181)/3!
    # Area(NAB) = (1/2) * 6 * sqrt(181)/3 = sqrt(181)! Let's recompute with SA = 12a -> M = (2, 0, 8), N = (1, 3, 4), sqrt(3^2+4^2) = 5, Area(NAB) = 1/2 * 6 * 5 = 15a²!
    # Check sqrt(3^2 + 4^2) = 5 (exact rational integer!). Let's update CQ_50_DEEP_DESC to SA = 12a -> Area(NAB) = "15a²"!
    cases[-1] = _wrap_tfn(
        pid="CQ_50_DEEP_DESC", stratum_g2="deep_dependencies", family="CICESQ_DEEP",
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 6a, SA vuông góc với (ABCD) và SA = 12a. Gọi M là điểm thuộc cạnh SB sao cho MB = 2SM. Tính diện tích tam giác tạo bởi trung điểm của MD và hai điểm A, B.",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": "Cho hình chóp S.ABCD"}],
        premises=[
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": "6a"}, "quote": "đáy ABCD là hình vuông cạnh 6a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": "SA vuông góc với (ABCD)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "12a"}, "quote": "SA = 12a", "solid_id": "s1"},
            {"kind": "point_divides_segment", "args": {"point": "M", "segment": ["S", "B"], "ratio": "1/3"}, "quote": "Gọi M là điểm thuộc cạnh SB sao cho MB = 2SM", "solid_id": "s1"},
        ],
        described_points=[
            {"described_id": "m1", "kind": "midpoint", "segment": ["M", "D"], "quote": "trung điểm của MD"},
        ],
        derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABCD"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"polygon": ["@m1", "A", "B"]}, "solid_id": "s1", "quote": "Tính diện tích tam giác tạo bởi trung điểm của MD và hai điểm A, B"}],
        oracle_answers={"q1": "15a²"}, applicability="multi_step_geometry_problem",
        witness_formula="M=(2a,0,8a), N=(a,3a,4a), d(N,AB)=5a -> S(NAB)=15a^2",
        visual_elements=["pyramid S.ABCD", "divide point M", "described midpoint @m1", "triangle @m1AB"],
        required_relations=["SM/SB = 1/3", "@m1 midpoint MD"], necessary_deps=["divide_segment M before described midpoint @m1"],
    )

    # ── 16. scalar_only_geometry (2 pos — expect ZERO fake auxiliaries) ────────
    cases.append(_wrap_tfn(
        pid="CQ_51_SCALAR_SPH", stratum_g2="scalar_only_geometry", family="CICESQ_SCALAR",
        problem_text="Cho mặt cầu (M11) tâm O bán kính R = 19a. Tính diện tích mặt cầu (M11).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(M11)", "quote": "Cho mặt cầu (M11) tâm O bán kính R = 19a", "center": "O", "radius": "19a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho mặt cầu (M11)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích mặt cầu (M11)."}],
        oracle_answers={"q1": "1444πa²"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="S=4*pi*19^2=1444pi", visual_elements=["sphere (M11) center O radius 19a"],
        required_relations=["R = 19a"], necessary_deps=[],
    ))
    cases.append(_wrap_tfn(
        pid="CQ_52_SCALAR_CONE", stratum_g2="scalar_only_geometry", family="CICESQ_SCALAR",
        problem_text="Cho hình nón (N11) đỉnh S, tâm đáy O, bán kính đáy R = 15a và chiều cao SO = 20a. Tính diện tích toàn phần hình nón (N11).",
        length_unit="a",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N11)", "quote": "Cho hình nón (N11) đỉnh S, tâm đáy O, bán kính đáy R = 15a và chiều cao SO = 20a", "center": "O", "apex_or_top": "S", "radius": "15a", "height": "20a"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (N11)"}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích toàn phần hình nón (N11)."}],
        oracle_answers={"q1": "600πa²"}, applicability="scalar_formula_problem", expected_zero_aux=True,
        witness_formula="l=25, Stp=pi*15*(25+15)=600pi", visual_elements=["cone (N11) apex S base O"],
        required_relations=["R=15a", "h=20a"], necessary_deps=[],
    ))

    # ── 17. invalid_unsupported (12 neg: 6 depth-0 certified + 6 public C1-C5) ─
    neg_poly_specs = [
        _cf_neg_spec(
            "CQ_53_NEG_DEGEN_PYR", "invalid_unsupported", "CICESQ_NEG_CERT",
            {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
            {"S": [0, 0, 5], "A": [0, 0, 0], "B": [4, 0, 0], "C": [0, 4, 0], "D": [2, 0, 0]},
            [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
            problem_text="Cho hình chóp suy biến S.ABCD có ba điểm A, B, D thẳng hàng.",
        ),
        _cf_neg_spec(
            "CQ_54_NEG_NONCOPLANAR", "invalid_unsupported", "CICESQ_NEG_CERT",
            {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
            {"S": [0, 0, 7], "A": [0, 0, 0], "B": [3, 0, 0], "C": [3, 3, 0], "D": [0, 9, 0]},
            [{"goal_kind": "circumscribed_sphere_surface_area", "operands": {"apex": "S", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
            problem_text="Cho hình chóp S.ABCD có tứ giác ABCD không nội tiếp được đường tròn.",
        ),
        _cf_neg_spec(
            "CQ_55_NEG_CYL_CIRCUM", "invalid_unsupported", "CICESQ_NEG_CERT",
            None, {},
            [{"goal_kind": "curved_circumscribed_sphere_radius", "operands": {"curved_solid": "s1"}, "length_unit": "a"}],
            curved_solids={"s1": {"kind": "cylinder", "anchor": [0, 0, 0], "apex_or_top": [0, 0, 9], "radius_sq": "25", "height_sq": "81"}},
            problem_text="Hình trụ ngoại tiếp bởi mặt cầu ngoài hợp đồng nón.",
        ),
        _cf_neg_spec(
            "CQ_56_NEG_ZERO_RAD", "invalid_unsupported", "CICESQ_NEG_CERT",
            None, {},
            [{"goal_kind": "curved_circumscribed_sphere_volume", "operands": {"curved_solid": "s1"}, "length_unit": "a"}],
            curved_solids={"s1": {"kind": "cone", "anchor": [0, 0, 0], "apex_or_top": [0, 0, 9], "radius_sq": "0", "height_sq": "81"}},
            problem_text="Cho hình nón suy biến có bán kính đáy R = 0.",
        ),
        _cf_neg_spec(
            "CQ_57_NEG_FLAT_INS", "invalid_unsupported", "CICESQ_NEG_CERT",
            {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]},
            {"S": [1, 1, 0], "A": [0, 0, 0], "B": [5, 0, 0], "C": [0, 5, 0]},
            [{"goal_kind": "inscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"}],
            problem_text="Cho tứ diện suy biến phẳng S thuộc mặt phẳng đáy (ABC).",
        ),
        _cf_neg_spec(
            "CQ_58_NEG_COINC_PEND", "invalid_unsupported", "CICESQ_NEG_CERT",
            {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]},
            {"S": [0, 0, 5], "A": [0, 0, 0], "B": [4, 0, 0], "C": [0, 5, 0]},
            [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["A", "B", "C"]}, "length_unit": "a"}],
            pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "S", "b": "C"}), BG._pend("p2", "op.line_through_points", "ln_bad", {"a": "A", "b": "A"})],
            problem_text="Cho hình chóp có đường thẳng phụ dựng qua hai điểm trùng nhau A và A.",
        ),
    ]
    for sp in neg_poly_specs:
        cases.append(_wrap_poly(sp, stratum_g2="invalid_unsupported", relations=["invalid or degenerate geometry"], visual_elements=[], necessary_deps=[], applicability="certified_invalid_refusal"))

    # 6 public C1-C5 out-of-scope fail-closed refusals
    c1_c5_negs = [
        _wrap_tfn(
            pid="CQ_59_NEG_C1_UNNAMED", stratum_g2="invalid_unsupported", family="CICESQ_NEG_C1",
            problem_text="Cho một khối nón chưa đặt tên có bán kính đáy r = 11 và chiều cao h = 7. Tính thể tích khối nón.",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "()", "quote": "Cho một khối nón chưa đặt tên có bán kính đáy r = 11 và chiều cao h = 7", "radius": "11", "height": "7"}],
            premises=[], derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho một khối nón chưa đặt tên"}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón."}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="C1 unnamed curved solid refused on public contract", visual_elements=[], required_relations=["WAITING_C1"], necessary_deps=[],
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ),
        _wrap_tfn(
            pid="CQ_60_NEG_C2_FRUSTUM", stratum_g2="invalid_unsupported", family="CICESQ_NEG_C2",
            problem_text="Cho hình nón cụt có bán kính hai đáy lần lượt bằng 5 và 9, chiều cao bằng 12. Tính thể tích khối nón cụt.",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone_frustum", "notation": "()", "quote": "Cho hình nón cụt có bán kính hai đáy lần lượt bằng 5 và 9, chiều cao bằng 12"}],
            premises=[], derived_sections=[], simulation_goals=[],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón cụt."}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="C2 standalone frustum waiting shared contract", visual_elements=[], required_relations=["WAITING_C2"], necessary_deps=[],
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ),
        _wrap_tfn(
            pid="CQ_61_NEG_C2_PYRFRUST", stratum_g2="invalid_unsupported", family="CICESQ_NEG_C2",
            problem_text="Cho khối chóp cụt ABCD.A'B'C'D' có diện tích đáy lớn 25, đáy nhỏ 9, chiều cao 12 chưa chứng minh song song đồng dạng. Tính thể tích.",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "pyramid_frustum", "notation": "ABCD.A'B'C'D'", "quote": "Cho khối chóp cụt ABCD.A'B'C'D'"}],
            premises=[], derived_sections=[], simulation_goals=[],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích."}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="C2 pyramid frustum waiting shared contract", visual_elements=[], required_relations=["WAITING_C2"], necessary_deps=[],
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ),
        _wrap_tfn(
            pid="CQ_62_NEG_C3_ANG40", stratum_g2="invalid_unsupported", family="CICESQ_NEG_C3",
            problem_text="Cho hình nón (N12) đỉnh S, tâm đáy O, bán kính đáy R = 7 và góc ở đỉnh bằng 40°. Tính diện tích xung quanh.",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N12)", "quote": "Cho hình nón (N12) đỉnh S, tâm đáy O, bán kính đáy R = 7", "center": "O", "apex_or_top": "S", "radius": "7"}],
            premises=[], derived_sections=[], simulation_goals=[],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích xung quanh."}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="C3 non-special angle 40 deg refused", visual_elements=[], required_relations=["WAITING_C3"], necessary_deps=[],
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ),
        _wrap_tfn(
            pid="CQ_63_NEG_C4_TANGENT", stratum_g2="invalid_unsupported", family="CICESQ_NEG_C4",
            problem_text="Cho hai mặt cầu (S3) tâm E bán kính 7 và (S4) tâm F bán kính 4 tiếp xúc ngoài nhau. Tính khoảng cách EF.",
            length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(S3)", "quote": "mặt cầu (S3) tâm E bán kính 7", "center": "E", "radius": "7"}, {"solid_id": "s2", "solid_type": "sphere", "notation": "(S4)", "quote": "mặt cầu (S4) tâm F bán kính 4", "center": "F", "radius": "4"}],
            premises=[], derived_sections=[], simulation_goals=[],
            math_goals=[{"goal_id": "q1", "kind": "distance", "target": {"points": ["E", "F"]}, "quote": "Tính khoảng cách EF."}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="C4 sphere tangency waiting composite contract", visual_elements=[], required_relations=["WAITING_C4"], necessary_deps=[],
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ),
        _wrap_tfn(
            pid="CQ_64_NEG_C5_COND", stratum_g2="invalid_unsupported", family="CICESQ_NEG_C5",
            problem_text="Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 5a, SA vuông góc với (ABC) và SA = 7a. Nếu tăng chiều cao SA gấp ba lần thì tính thể tích khối chóp S.ABC.",
            length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": "Cho hình chóp S.ABC"}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "5a"}, "quote": "đáy ABC là tam giác đều cạnh 5a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "7a"}, "quote": "SA = 7a", "solid_id": "s1"},
            ],
            derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABC"}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "tính thể tích khối chóp S.ABC."}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="C5 Source Gate refuses conditional clause", visual_elements=[], required_relations=["WAITING_C5"], necessary_deps=[],
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ),
    ]
    cases.extend(c1_c5_negs)
    return cases


def _collect_all_10_historical_index() -> tuple[dict[str, set[str]], list[str]]:
    tmp_root = Path(f"{REPO_ROOT.drive}/" + "t" + "mp")
    gce_blind_candidates = [
        tmp_root / "axo-session2-gce/splits/gce_fresh_cross_domain_corpus.json",
        GCE_ARCHIVE_DIR / "eval_data/gce_fresh_cross_domain_corpus.json",
    ]
    extra: list[tuple[Path, str]] = [
        (tmp_root / "axo-session2-sgcci/splits/rel98_confirmatory_eval.json", "rel98_confirmatory_120"),
        (tmp_root / "axo-session2-sgcci/splits/sgcci_final_structural_holdout.json", "sgcci_structural_150"),
    ]
    for gp in gce_blind_candidates:
        if gp.is_file():
            extra.append((gp, "gce_blind_122"))
            break

    hist, sources = BRE.absorb_all_historical_and_prior(extra_paths=extra)
    hist_texts: set[str] = set()
    hist_norm_texts: set[str] = set()
    hist_tf_sigs: set[str] = set()

    # Absorb text signatures from historical cohorts & GCE blind + SS1 P4/P6
    ss1_p4_p = GCE_RUN_DIR / "manifests/ss1_verified_payload_manifest.json"
    if ss1_p4_p.is_file():
        sources.append("ss1_phase4_probes_95")
        for rec in json.loads(ss1_p4_p.read_text(encoding="utf-8")).get("records") or []:
            cid = str(rec.get("source_case_id") or "")
            pt = str(rec.get("original_problem_text") or "")
            if cid:
                hist["hist_ids"].add(cid)
            if pt:
                hist_texts.add(pt)
                hist_norm_texts.add(_norm_text(pt))
            tf = rec.get("verified_typed_facts")
            if isinstance(tf, dict):
                tfs = _tf_sig(tf)
                if tfs:
                    hist_tf_sigs.add(tfs)

    ss1_p6_p = RUN_DIR / "fixtures/ss1_phase6_62_served_payloads.json"
    if ss1_p6_p.is_file():
        sources.append("ss1_phase6_probes_62")
        for rec in json.loads(ss1_p6_p.read_text(encoding="utf-8")).get("records") or []:
            cid = str(rec.get("case_id") or "")
            pt = str(rec.get("problem_text") or "")
            if cid:
                hist["hist_ids"].add(cid)
            if pt:
                hist_texts.add(pt)
                hist_norm_texts.add(_norm_text(pt))
            tf = rec.get("typed_fact_next")
            if isinstance(tf, dict):
                tfs = _tf_sig(tf)
                if tfs:
                    hist_tf_sigs.add(tfs)

    ss1_mat_p = SS1_WT / "tests/fixtures/geometry/runs/model1-construction-semantics/GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json"
    if ss1_mat_p.is_file():
        sources.append("ss1_p6_full_capability_matrix")
        for row in json.loads(ss1_mat_p.read_text(encoding="utf-8")).get("probes") or []:
            cid = str(row.get("case_id") or "")
            pt = str(row.get("problem_text") or "")
            if cid:
                hist["hist_ids"].add(cid)
            if pt:
                hist_texts.add(pt)
                hist_norm_texts.add(_norm_text(pt))

    for sp_p, _lbl in extra:
        if sp_p.is_file():
            doc = json.loads(sp_p.read_text(encoding="utf-8"))
            for arr in (doc.get("cohorts") or doc.get("strata") or {}).values():
                if isinstance(arr, list):
                    for sp in arr:
                        if isinstance(sp, dict):
                            pt = str(sp.get("problem_text") or (sp.get("custom_frame") or {}).get("problem_text") or "")
                            if pt:
                                hist_texts.add(pt)
                                hist_norm_texts.add(_norm_text(pt))
                            tf = sp.get("verified_typed_facts")
                            if isinstance(tf, dict):
                                hist_tf_sigs.add(_tf_sig(tf))

    return {
        "ids": hist["hist_ids"],
        "exact_sigs": hist["hist_exact_sigs"],
        "norm_sigs": hist["hist_norm_sigs"],
        "texts": hist_texts,
        "norm_texts": hist_norm_texts,
        "tf_sigs": hist_tf_sigs,
    }, sources


def main() -> int:
    (RUN_DIR / "inputs").mkdir(parents=True, exist_ok=True)
    (RUN_DIR / "manifests").mkdir(parents=True, exist_ok=True)

    hist_idx, sources = _collect_all_10_historical_index()
    cases = _build_64_cases()
    assert len(cases) == 64, f"Expected 64 cases, got {len(cases)}"

    strata_counts = collections.Counter(c["stratum"] for c in cases)
    assert len(strata_counts) == 17, f"Expected all 17 G2 strata, got {len(strata_counts)}"

    required_g3 = (
        "verified_typed_facts",
        "mathematical_reference",
        "expected_geometric_objects",
        "required_relations",
        "construction_applicability",
        "expected_visual_elements",
        "necessary_construction_dependencies",
        "allowed_student_facing_information",
        "prohibited_target_disclosures",
        "supported_status",
    )

    overlap_counts = {
        "case_id": 0,
        "original_text": 0,
        "normalized_text": 0,
        "exact_geom_sig": 0,
        "norm_geom_sig": 0,
        "typed_fact_sig": 0,
        "intra_corpus_duplicate": 0,
    }
    seen_ids = set(hist_idx["ids"])
    seen_txts = set(hist_idx["texts"])
    seen_ntxts = set(hist_idx["norm_texts"])
    seen_ex = set(hist_idx["exact_sigs"])
    seen_nm = set(hist_idx["norm_sigs"])
    seen_tfs = set(hist_idx["tf_sigs"])

    for c in cases:
        for f in required_g3:
            assert f in c, f"{c['problem_id']} missing Phase G3 field {f}"
        pid = str(c["problem_id"])
        pt = str(c.get("problem_text") or (c.get("custom_frame") or {}).get("problem_text") or "")
        nt = _norm_text(pt)

        if c.get("spec_kind") == "typed_fact_next_v2":
            br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=pt, raw_facts_payload=c["verified_typed_facts"])
            if c.get("expected_bridge_refusal"):
                assert not br.accepted, f"Expected fail-closed bridge refusal on {pid}"
                es = ns = ""
            else:
                assert br.accepted and br.frame is not None and not br.frame.error_code and br.goal_specs, f"Bridge failed on {pid}: {br.source_gate_code}"
                es, ns = _canon_geom_sigs(br.frame, tuple(br.goal_specs))
        else:
            es, ns = str(c.get("_geom_sig") or ""), str(c.get("_norm_sig") or "")
        c["_geom_sig"] = es
        c["_norm_sig"] = ns
        tfs = str(c.get("_typed_fact_sig") or "")

        if pid in seen_ids:
            overlap_counts["case_id"] += 1
            if pid not in hist_idx["ids"]:
                overlap_counts["intra_corpus_duplicate"] += 1
        if pt and pt in seen_txts:
            overlap_counts["original_text"] += 1
        if nt and nt in seen_ntxts:
            overlap_counts["normalized_text"] += 1
        if es and es in seen_ex:
            overlap_counts["exact_geom_sig"] += 1
        if ns and ns in seen_nm:
            overlap_counts["norm_geom_sig"] += 1
        if tfs and tfs in seen_tfs:
            overlap_counts["typed_fact_sig"] += 1

        seen_ids.add(pid)
        if pt:
            seen_txts.add(pt)
        if nt:
            seen_ntxts.add(nt)
        if es:
            seen_ex.add(es)
        if ns:
            seen_nm.add(ns)
        if tfs:
            seen_tfs.add(tfs)

    assert sum(overlap_counts.values()) == 0, f"Overlap detected: {overlap_counts}"

    pos_n = sum(1 for c in cases if c["is_positive"])
    neg_n = sum(1 for c in cases if not c["is_positive"])

    corpus_doc = {
        "schema_version": "cicesq-fresh-educational-simulation-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zero_planner_calls_during_build": True,
        "total_cases": len(cases),
        "positive_cases": pos_n,
        "negative_cases": neg_n,
        "strata_g2_count": len(strata_counts),
        "strata_g2_counts": dict(sorted(strata_counts.items())),
        "g3_fields_10": list(required_g3),
        "zero_overlap_audit": {
            "checked_sources": sources,
            "historical_ids_checked": len(hist_idx["ids"]),
            "historical_exact_sigs_checked": len(hist_idx["exact_sigs"]),
            "historical_norm_sigs_checked": len(hist_idx["norm_sigs"]),
            "historical_texts_checked": len(hist_idx["texts"]),
            "overlap_counts": overlap_counts,
            "all_zero_overlap": True,
        },
        "cases": cases,
    }
    _assert_zero_paths(corpus_doc, CORPUS_OUT.name)
    corpus_bytes = (json.dumps(corpus_doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    CORPUS_OUT.write_bytes(corpus_bytes)
    corpus_sha = _sha256_bytes(corpus_bytes)

    manifest_doc = {
        "schema_version": "cicesq-fresh-corpus-manifest/1",
        "generated_at_utc": corpus_doc["generated_at_utc"],
        "corpus_rel_path": "inputs/fresh_educational_simulation_corpus.json",
        "corpus_sha256": corpus_sha,
        "total_cases": len(cases),
        "positive_cases": pos_n,
        "negative_cases": neg_n,
        "strata_g2_counts": dict(sorted(strata_counts.items())),
        "g3_fields_verified": list(required_g3),
        "zero_overlap_audit": corpus_doc["zero_overlap_audit"],
    }
    _assert_zero_paths(manifest_doc, MANIFEST_OUT.name)
    MANIFEST_OUT.write_text(json.dumps(manifest_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    head_sha = subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    gates_script_p = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/cicesq_acceptance_gates.py")
    gates_sha = _sha256_file(gates_script_p) if gates_script_p.is_file() else None
    proto_sha = _sha256_file(RUN_DIR / "preregistered/RUNTIME_PROTOCOL.json")
    qgates_sha = _sha256_file(RUN_DIR / "preregistered/QUALIFICATION_GATES.json")

    lock_doc = {
        "schema_version": "cicesq-candidate-and-corpus-lock/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_before_fresh_evaluation": True,
        "post_hoc_selection_prohibited": True,
        "source_commit_sha": head_sha,
        "branch": "feat/geometry-model2-development",
        "cache_version": str(CACHE_VERSION),
        "selected_candidate": {
            "search_engine": "optimized-s2-deep-prereq-certified",
            "search_engine_config": dict(P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"]),
            "reuse_verified_proof_fragments": False,
            "por_enabled": False,
            "model2_profile": "unified_rel98_consolidated",
            "model2_artifact_rel_path": P.UNIFIED_REL98_MODEL2_POLICY_PATH,
            "model2_artifact_sha256": P.UNIFIED_REL98_MODEL2_POLICY_SHA256,
            "feature_contract": {"schema": "construction-policy-features/3", "op_kinds": 35, "goal_kinds": 40, "feature_dim": 98},
            "controller_params": dict(P.MODEL2_POLICY_PROFILES["unified_rel98_consolidated"]),
            "projection_contract": "student-construction-bundle/1",
            "product_defaults_unchanged": {
                "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
                "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            },
        },
        "locked_corpus": {
            "rel_path": "inputs/fresh_educational_simulation_corpus.json",
            "sha256": corpus_sha,
            "total_cases": len(cases),
            "positive_cases": pos_n,
            "negative_cases": neg_n,
            "strata_g2_count": len(strata_counts),
        },
        "locked_gates_and_protocol": {
            "preregistered_gates_sha256": qgates_sha,
            "preregistered_runtime_protocol_sha256": proto_sha,
            "acceptance_gates_script_rel_path": "tools/cicesq_acceptance_gates.py",
            "acceptance_gates_script_sha256": gates_sha,
        },
    }
    _assert_zero_paths(lock_doc, LOCK_OUT.name)
    LOCK_OUT.write_text(json.dumps(lock_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"BUILT & LOCKED 64-CASE CORPUS | pos={pos_n} neg={neg_n} strata={len(strata_counts)} overlap=0 corpus_sha={corpus_sha[:16]} head={head_sha[:9]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
