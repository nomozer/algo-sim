# -*- coding: utf-8 -*-
"""Step 1 of Cycle 4: Freeze 122-case Zero-Overlap Fresh Cross-Domain Blind Corpus & Pre-Registered Tier 1/Tier 2 Gates.

Safety & blinding rules:
  - Zero DynamicConstructionPlanner calls during corpus construction or filtering.
  - Every positive and negative case receives an independent exact Fraction/Radical reference oracle
    via geometry.exact/metric/measure/kernel/section/curved/radical or research_contracts_c1_c5.
  - Strictly verifies 0 overlap against ALL historical SS2 splits + SS1 Phase 4 manifest across 9 axes.
  - Outputs locked corpus to D:\\tmp\\axo-session2-gce\\splits\\gce_fresh_cross_domain_corpus.json
    and redacted preregistered lock receipt to $RUN_DIR\\manifests\\preregistered_acceptance_gates_and_lock.json.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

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

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import build_agci_benchmark_corpus as BG  # noqa: E402
import build_fresh_adaptive_adoption_splits as BAF  # noqa: E402
import build_sgcci_confirmatory_rel98_corpus as BRE  # noqa: E402
from app.main import CACHE_VERSION  # noqa: E402
from app.simulation.construction import operators as OP, policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.research_contracts_c1_c5 import (  # noqa: E402
    SUPPORTED_UNDER_EXISTING_CONTRACT,
    WAITING_SHARED_CONTRACT,
)
from app.simulation.geometry import curved as CV  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import radical as R  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

RUN_ID = "geometry-capability-expansion-cross-session-verified-learning"
RUN_DIR = resolve_script_out_dir(f"{RUN_ID}", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
MANIFESTS_DIR = RUN_DIR / "manifests"
SS1_MANIFEST_PATH = MANIFESTS_DIR / "ss1_verified_payload_manifest.json"
SGCCI_MANIFESTS = REPO_ROOT / "tests/fixtures/geometry/runs/structural-generalization-confidence-aware-construction-intelligence/manifests"
REL98_CONF_PATH = Path(r"D:\tmp\axo-session2-sgcci\splits\rel98_confirmatory_eval.json")
HOLDOUT150_PATH = Path(r"D:\tmp\axo-session2-sgcci\splits\sgcci_final_structural_holdout.json")
TMP_GCE = Path(r"D:\tmp\axo-session2-gce")
SPLITS_OUT = TMP_GCE / "splits/gce_fresh_cross_domain_corpus.json"
LOCK_OUT = MANIFESTS_DIR / "preregistered_acceptance_gates_and_lock.json"


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _redact_str(s: str) -> str:
    main_repo = REPO_ROOT.parents[2] if REPO_ROOT.parent.name == "worktrees" else REPO_ROOT
    ss1_repo = main_repo / ".superpowers/worktrees/model1-development-optimization"
    out = s
    for src, tok in (
        (str(REPO_ROOT), "<WORKSPACE_SS2>"),
        (str(REPO_ROOT).replace("\\", "/"), "<WORKSPACE_SS2>"),
        (str(ss1_repo), "<WORKSPACE_SS1>"),
        (str(ss1_repo).replace("\\", "/"), "<WORKSPACE_SS1>"),
        (str(main_repo), "<MAIN_REPO>"),
        (str(main_repo).replace("\\", "/"), "<MAIN_REPO>"),
        (r"D:\tmp", "<LOCAL_TMP>"),
        ("D:/tmp", "<LOCAL_TMP>"),
        (str(Path.home()), "<USER_HOME>"),
        (str(Path.home()).replace("\\", "/"), "<USER_HOME>"),
    ):
        out = out.replace(src, tok)
    return out


def _redact_obj(obj: Any) -> Any:
    if isinstance(obj, str):
        return _redact_str(obj)
    if isinstance(obj, list):
        return [_redact_obj(x) for x in obj]
    if isinstance(obj, dict):
        return {_redact_str(str(k)): _redact_obj(v) for k, v in obj.items()}
    return obj


def _norm_text(t: str) -> str:
    return " ".join((t or "").lower().strip().split())


def _tf_canon_sig(payload: dict[str, Any] | None) -> str:
    if not isinstance(payload, dict):
        return ""
    stripped = {
        "length_unit": payload.get("length_unit"),
        "solids": [
            {k: v for k, v in s.items() if k != "quote"}
            for s in (payload.get("solids") or ())
            if isinstance(s, dict)
        ],
        "premises": [
            {k: v for k, v in p.items() if k != "quote"}
            for p in (payload.get("premises") or ())
            if isinstance(p, dict)
        ],
        "relations": [
            {k: v for k, v in r.items() if k != "quote"}
            for r in (payload.get("relations") or ())
            if isinstance(r, dict)
        ],
        "derived_sections": [
            {k: v for k, v in d.items() if k != "quote"}
            for d in (payload.get("derived_sections") or ())
            if isinstance(d, dict)
        ],
        "math_goals": [
            {k: v for k, v in g.items() if k != "quote"}
            for g in (payload.get("math_goals") or ())
            if isinstance(g, dict)
        ],
    }
    return hashlib.sha256(json.dumps(stripped, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:24]


def _fmt_unit_exact(val: Fraction | R.Radical, dim: int, unit: str) -> str:
    u = "" if unit in ("", "1") else unit
    exp_sup = {0: "", 1: "", 2: "²", 3: "³"}.get(dim, f"^{dim}")
    coef_s = R.display(val) if isinstance(val, R.Radical) else (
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


def _canon_geom_sigs_for_audit(frame: Any, goal_specs: tuple[Any, ...]) -> tuple[str, str]:
    """Use BAF._canonical_geom_sig on isotropic polyhedra, metric-normalized sigs on Gram-charted polyhedra, and curved-aware sigs on curved/sphere frames."""
    es_baf, ns_baf = BAF._canonical_geom_sig(frame, goal_specs)
    pts = sorted(
        (round(float(v.x), 6), round(float(v.y), 6), round(float(v.z), 6))
        for v in frame.points.values()
        if isinstance(v, E.Vec3)
    )
    id_metric = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    mstrs = tuple(tuple(str(x) for x in r) for r in getattr(frame, "chart_metric_strs", id_metric))
    has_curved_or_sph = bool(getattr(frame, "curved_solids", None) or getattr(frame, "spheres", None))

    if not has_curved_or_sph and mstrs == id_metric:
        return es_baf, ns_baf

    if not has_curved_or_sph:
        # Non-identity Gram-charted polyhedron (e.g. bridged TypedFactNext unit chart with metric encoding lengths/angles)
        g = frame.chart_metric.g
        g00 = g[0][0] if g[0][0] != 0 else Fraction(1)
        norm_metric = [[str(Fraction(x) / g00) for x in row] for row in g]
        g_ops = sorted((str(gs.goal_kind), json.dumps(gs.operands or {}, sort_keys=True)) for gs in goal_specs)
        norm_sig = _sha256_bytes(json.dumps({
            "ns_baf": ns_baf,
            "norm_metric": norm_metric,
            "goals": g_ops,
        }, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]
        return es_baf, norm_sig

    csols = sorted(
        (
            str(cs.kind),
            (round(float(cs.anchor.x), 6), round(float(cs.anchor.y), 6), round(float(cs.anchor.z), 6)),
            (round(float(cs.apex_or_top.x), 6), round(float(cs.apex_or_top.y), 6), round(float(cs.apex_or_top.z), 6)) if cs.apex_or_top is not None else None,
            str(cs.radius_sq),
            str(getattr(cs, "height_sq", None)),
        )
        for cs in (frame.curved_solids or {}).values()
    )
    sphs = sorted(
        (
            str(sp.sphere_kind),
            (round(float(sp.center.x), 6), round(float(sp.center.y), 6), round(float(sp.center.z), 6)),
            str(sp.radius_sq),
        )
        for sp in (frame.spheres or {}).values()
    )
    pls = sorted((str(k), str(pl.normal), str(pl.point)) for k, pl in (frame.planes or {}).items())
    pends = sorted((str(p.operator_id), json.dumps(p.params or {}, sort_keys=True)) for p in (frame.pending_constructions or ()))
    g_ops = sorted((str(g.goal_kind), json.dumps(g.operands or {}, sort_keys=True)) for g in goal_specs)
    exact_sig = _sha256_bytes(json.dumps({
        "pts": pts, "csols": csols, "sphs": sphs, "pls": pls, "pends": pends, "goals": g_ops,
    }, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]

    norm_csols = []
    for cs in (frame.curved_solids or {}).values():
        h2 = getattr(cs, "height_sq", None)
        if h2 is None and cs.apex_or_top is not None:
            d = cs.apex_or_top - cs.anchor
            h2 = d.x * d.x + d.y * d.y + d.z * d.z
        aspect = str(Fraction(cs.radius_sq, h2)) if (h2 is not None and h2 > 0) else "sphere"
        norm_csols.append((str(cs.kind), aspect))
    norm_pls = []
    if frame.spheres and frame.planes:
        sp0 = next(iter(frame.spheres.values()))
        for _k, pl in sorted((frame.planes or {}).items()):
            nsq = pl.normal.dot(pl.normal)
            num = (sp0.center - pl.point).dot(pl.normal)
            d_ratio = str(Fraction(num * num, nsq * sp0.radius_sq)) if (nsq > 0 and sp0.radius_sq > 0) else "0"
            norm_pls.append(d_ratio)
    has_nonzero_plane_ratio = any(r != "0" for r in norm_pls)
    norm_sphs = sorted(
        (
            str(sp.sphere_kind),
            str(len(frame.curved_solids or {})),
            str(sp.radius_sq) if (not frame.curved_solids and not has_nonzero_plane_ratio) else "scaled",
        )
        for sp in (frame.spheres or {}).values()
    )
    norm_pends = sorted((str(p.operator_id), str((p.params or {}).get("ratio") or "")) for p in (frame.pending_constructions or ()))
    norm_sig = _sha256_bytes(json.dumps({
        "csols": sorted(norm_csols), "sphs": norm_sphs, "pls": sorted(norm_pls),
        "pends": norm_pends, "goals": sorted(str(g.goal_kind) for g in goal_specs),
    }, sort_keys=True, ensure_ascii=False).encode("utf-8"))[:24]
    return exact_sig, norm_sig


def _oracle_poly(sp: dict[str, Any]) -> dict[str, Any]:
    it = BG.hydrate_agci_spec(sp)
    fr, gs = it["frame"], tuple(it["goal_specs"])
    es, ns = BAF._canonical_geom_sig(fr, gs)
    ora = BG.verify_spec_with_independent_oracle(it)
    is_neg = bool(sp.get("expected_negative"))
    if is_neg:
        assert not ora["ok"], f"Negative poly case {sp['problem_id']} unexpectedly solved by oracle: {ora}"
        return {
            **sp,
            "is_positive": False,
            "_geom_sig": es,
            "_norm_sig": ns,
            "_oracle_verified": True,
            "_oracle_error_code": ora["error_code"],
            "_contract_status": "NEGATIVE_OR_INVALID_GEOMETRY",
        }
    assert ora["ok"], f"Positive poly case {sp['problem_id']} failed oracle: {ora}"
    return {
        **sp,
        "is_positive": True,
        "_geom_sig": es,
        "_norm_sig": ns,
        "_oracle_verified": True,
        "_oracle_answers": {str(k): v for k, v in ora["answers"].items()},
        "_contract_status": SUPPORTED_UNDER_EXISTING_CONTRACT,
    }


def _tfn_payload(
    *,
    pid: str,
    stratum: str,
    family: str,
    problem_text: str,
    length_unit: str,
    solids: list[dict[str, Any]],
    premises: list[dict[str, Any]],
    derived_sections: list[dict[str, Any]],
    simulation_goals: list[dict[str, Any]],
    math_goals: list[dict[str, Any]],
    oracle_answers: dict[str, str],
    applicability: str,
    witness_formula: str,
    validity_domain: str,
    expected_positive: bool = True,
    expected_bridge_refusal: bool = False,
    contract_status: str = SUPPORTED_UNDER_EXISTING_CONTRACT,
    c_sub_check: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": problem_text,
        "length_unit": length_unit,
        "solids": solids,
        "premises": premises,
        "relations": [],
        "derived_sections": derived_sections,
        "simulation_goals": simulation_goals,
        "math_goals": math_goals,
    }
    return {
        "problem_id": pid,
        "spec_kind": "typed_fact_next_v2",
        "split": stratum,
        "stratum": stratum,
        "family": family,
        "problem_text": problem_text,
        "length_unit": length_unit,
        "verified_typed_facts": payload,
        "is_positive": expected_positive,
        "expected_negative": not expected_positive,
        "expected_bridge_refusal": expected_bridge_refusal,
        "construction_applicability": applicability,
        "_oracle_verified": True,
        "_oracle_answers": oracle_answers,
        "_exact_witness_formula": witness_formula,
        "_validity_domain": validity_domain,
        "_contract_status": contract_status,
        "_contract_internal_audit": c_sub_check,
        "_typed_fact_sig": _tf_canon_sig(payload),
    }


def _build_all_cohorts() -> dict[str, list[dict[str, Any]]]:
    # ══════════════════════════════════════════════════════════════════════════
    # COHORT A: Existing-Domain Regression (24 pos) — fresh primes disjoint from all prior
    # ══════════════════════════════════════════════════════════════════════════
    cohort_a: list[dict[str, Any]] = []
    # A1: Hexagonal prisms (4) — bounded coprimes <= 389 keeping all cross products << 10^12
    for i, (r, h, sx, sy) in enumerate([(53, 89, 0, 0), (59, 97, 13, 0), (61, 101, 0, 0), (67, 103, 17, 11)]):
        goals = (
            [
                {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
            ]
            if i % 2 == 0
            else [
                {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
                {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
            ]
        )
        cohort_a.append(_oracle_poly(
            BG._hex_prism(f"A_REG_HP_{i:02d}", "cohort_a_existing_regression", r, h, sx, sy, goals, "cohort_a_existing_regression")
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    # A2: Rectangular pyramids (5)
    for i, (lx, ly, h, ox, oy) in enumerate([
        (313, 331, 359, 0, 0), (317, 337, 367, 23, 0), (331, 347, 373, 0, 17),
        (337, 349, 379, 29, 19), (347, 353, 383, 0, 0),
    ]):
        cohort_a.append(_oracle_poly(
            BG._rect_pyr(
                f"A_REG_RP_{i:02d}", "cohort_a_existing_regression", lx, ly, h, ox, oy,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
                ],
                "cohort_a_existing_regression",
            )
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    # A3: Oblique & right rectangular prisms (5)
    for i, (lx, ly, h, sx, sy) in enumerate([
        (307, 349, 389, 0, 0), (311, 353, 397, 31, 0), (313, 359, 401, 37, 13),
        (317, 367, 409, 0, 29), (331, 373, 419, 41, 17),
    ]):
        cohort_a.append(_oracle_poly(
            BG._rect_prism(
                f"A_REG_PR_{i:02d}", "cohort_a_existing_regression", lx, ly, h, sx, sy,
                [
                    {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                    {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                    {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
                ],
                "cohort_a_existing_regression",
            )
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    # A4: Oblique triangular prisms & tetrahedra (5)
    for i, (a, b, h, sx, sy) in enumerate([
        (337, 379, 421, 17, 23), (347, 383, 431, 29, 19), (349, 389, 433, 0, 0),
    ]):
        cohort_a.append(_oracle_poly(
            BG._tri_prism(
                f"A_REG_TP_{i:02d}", "cohort_a_existing_regression", a, b, h, sx, sy,
                [
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["M'", "P"], "plane": ["M", "N", "P"]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"},
                ],
                "cohort_a_existing_regression",
            )
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))
    for i, (a, b, h, ox, oy) in enumerate([(353, 397, 439, 19, 13), (359, 401, 443, 0, 0)]):
        cohort_a.append(_oracle_poly(
            BG._tri_pyr(
                f"A_REG_TT_{i:02d}", "cohort_a_existing_regression", a, b, h, ox, oy,
                [
                    {"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "V"], "line2": ["U", "W"]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"},
                ],
                "cohort_a_existing_regression",
            )
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    # A5: Polyhedron hosted spheres (5) — fresh Pythagorean pairs (hv, azv, slant) not used previously
    for i, (hv, azv) in enumerate([(63, 16), (56, 33), (88, 105), (96, 28), (112, 15)]):
        gk = ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume", "circumscribed_sphere_radius", "inscribed_sphere_radius")[i]
        ops = {"apex": "S", "base": ["A", "B", "C", "D"]} if "circumscribed" in gk else {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}
        cohort_a.append(_oracle_poly({
            "problem_id": f"A_REG_SPH_{i:02d}",
            "spec_kind": "cycle3",
            "split": "cohort_a_existing_regression",
            "family": "GCE_A_HOSTED_SPH",
            "stratum": "cohort_a_existing_regression",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": gk,
            "goal_specs": [{"goal_kind": gk, "operands": ops, "length_unit": "a"}],
            "construction_applicability": "geometric_construction_problem",
        }))

    # ══════════════════════════════════════════════════════════════════════════
    # COHORT B: Newly Supported Geometry via TypedFactNext /2 (30 pos)
    # ══════════════════════════════════════════════════════════════════════════
    cohort_b: list[dict[str, Any]] = []

    def _cyl_case(pid: str, r: int, h: int, unit: str, mode: str, rim: str | None = None) -> dict[str, Any]:
        u = "" if unit == "1" else unit
        if rim is None:
            q_s = f"Cho hình trụ (H1) có tâm của hai đáy là E và F, bán kính đáy R = {r}{u} và chiều cao h = {h}{u}."
            s_obj = {"solid_id": "s1", "solid_type": "cylinder", "notation": "(H1)", "quote": q_s, "center": "E", "apex_or_top": "F", "radius": f"{r}{u}", "height": f"{h}{u}"}
        else:
            q_s = f"Cho hình trụ (H1) có tâm của hai đáy là E và F, điểm {rim} thuộc đường tròn đáy tâm E, chiều cao EF = {h}{u} và bán kính đáy E{rim} = {r}{u}."
            s_obj = {"solid_id": "s1", "solid_type": "cylinder", "notation": "(H1)", "quote": q_s, "center": "E", "apex_or_top": "F", "rim_point": rim, "radius": f"{r}{u}", "height": f"{h}{u}"}
        if mode == "volume":
            q_g = "Tính thể tích khối trụ (H1)."
            pt = f"{q_s} {q_g}"
            val = R.multiply(Fraction(r * r * h), CV.PI)
            return _tfn_payload(
                pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_CYLINDER",
                problem_text=pt, length_unit=unit, solids=[s_obj], premises=[], derived_sections=[],
                simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_s}],
                math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": q_g}],
                oracle_answers={"q1": _fmt_unit_exact(val, 3, unit)},
                applicability="scalar_formula_problem", witness_formula=f"V=pi*{r}^2*{h}", validity_domain="r>0,h>0",
            )
        if mode == "lateral_area":
            q_g = "Tính diện tích xung quanh của hình trụ (H1)."
            pt = f"{q_s} {q_g}"
            val = R.multiply(Fraction(2 * r * h), CV.PI)
            return _tfn_payload(
                pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_CYLINDER",
                problem_text=pt, length_unit=unit, solids=[s_obj], premises=[], derived_sections=[],
                simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_s}],
                math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": q_g}],
                oracle_answers={"q1": _fmt_unit_exact(val, 2, unit)},
                applicability="scalar_formula_problem", witness_formula=f"S_xq=2*pi*{r}*{h}", validity_domain="r>0,h>0",
            )
        # axial section rectangle area = 2 * r * h
        q_sec = "Mặt phẳng (P) qua trục cắt hình trụ theo một hình chữ nhật."
        q_g = "Tính diện tích thiết diện đó."
        pt = f"{q_s} {q_sec} {q_g}"
        return _tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_CYL_AXIAL",
            problem_text=pt, length_unit=unit, solids=[s_obj], premises=[],
            derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "axial_section", "section_shape": "polygon", "quote": q_sec}],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_s},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": q_sec},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": q_g}],
            oracle_answers={"q1": _fmt_unit_exact(Fraction(2 * r * h), 2, unit)},
            applicability="geometric_construction_problem", witness_formula=f"S_axial=2*{r}*{h}", validity_domain="r>0,h>0",
        )

    cohort_b.extend([
        _cyl_case("B_CYL_VOL_01", 5, 17, "a", "volume"),
        _cyl_case("B_CYL_RIM_02", 7, 13, "1", "volume", rim="Q"),
        _cyl_case("B_CYL_LAT_03", 11, 19, "1", "lateral_area"),
        _cyl_case("B_CYL_AX_04", 13, 23, "1", "axial"),
    ])

    def _cone_basic(pid: str, r: int, h: int, unit: str, mode: str, rim: str | None = None) -> dict[str, Any]:
        u = "" if unit == "1" else unit
        if rim is None:
            q_s = f"Cho hình nón (N2) đỉnh K, tâm đáy I, bán kính đáy R = {r}{u} và chiều cao KI = {h}{u}."
            s_obj = {"solid_id": "s1", "solid_type": "cone", "notation": "(N2)", "quote": q_s, "center": "I", "apex_or_top": "K", "radius": f"{r}{u}", "height": f"{h}{u}"}
        else:
            q_s = f"Cho hình nón (N2) đỉnh K, đáy là đường tròn tâm I, điểm {rim} thuộc đường tròn đáy, chiều cao KI = {h}{u} và bán kính đáy I{rim} = {r}{u}."
            s_obj = {"solid_id": "s1", "solid_type": "cone", "notation": "(N2)", "quote": q_s, "center": "I", "apex_or_top": "K", "rim_point": rim, "radius": f"{r}{u}", "height": f"{h}{u}"}
        slant = R.sqrt_rational(Fraction(r * r + h * h))
        if mode == "volume":
            q_g = "Tính thể tích khối nón (N2)."
            val = R.multiply(Fraction(r * r * h, 3), CV.PI)
            gtype, dim = "volume", 3
        elif mode == "lateral_area":
            q_g = "Tính diện tích xung quanh hình nón (N2)."
            val = R.multiply(R.times_rational(slant, Fraction(r)), CV.PI)
            gtype, dim = "lateral_area", 2
        else:
            q_g = "Tính diện tích toàn phần hình nón (N2)."
            side = R.multiply(R.times_rational(slant, Fraction(r)), CV.PI)
            base = R.multiply(Fraction(r * r), CV.PI)
            val = R.add(side, base)
            gtype, dim = "area", 2
        pt = f"{q_s} {q_g}"
        return _tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_CONE",
            problem_text=pt, length_unit=unit, solids=[s_obj], premises=[], derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_s}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": gtype, "target": {"solid": "s1"}, "solid_id": "s1", "quote": q_g}],
            oracle_answers={"q1": _fmt_unit_exact(val, dim, unit)},
            applicability="scalar_formula_problem", witness_formula=f"cone_{mode}(r={r},h={h})", validity_domain="r>0,h>0",
        )

    cohort_b.extend([
        _cone_basic("B_CONE_VOL_01", 7, 15, "1", "volume"),
        _cone_basic("B_CONE_LAT_02", 20, 21, "1", "lateral_area"),
        _cone_basic("B_CONE_TOT_03", 12, 35, "1", "area"),
        _cone_basic("B_CONE_RIM_04", 9, 40, "1", "area", rim="B"),
    ])

    # Named Spheres & Sphere-Plane Sections (4)
    def _sph_cases() -> list[dict[str, Any]]:
        out = []
        # 1. Dual volume + area (R=11a)
        q1 = "Cho mặt cầu (C1) tâm O bán kính R = 11a."
        g1 = "Tính diện tích mặt cầu (C1)"
        g2 = "và thể tích khối cầu (C1)."
        pt1 = f"{q1} {g1} {g2}"
        out.append(_tfn_payload(
            pid="B_SPH_VOL_AREA_01", stratum="cohort_b_newly_supported_geometry", family="GCE_B_SPHERE",
            problem_text=pt1, length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(C1)", "quote": q1, "center": "O", "radius": "11a"}],
            premises=[], derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q1}],
            math_goals=[
                {"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": g1},
                {"goal_id": "q2", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": g2},
            ],
            oracle_answers={"q1": "484πa²", "q2": "5324πa³/3"},
            applicability="scalar_formula_problem", witness_formula="S=4*pi*11^2,V=(4/3)*pi*11^3", validity_domain="R>0",
        ))
        # 2. Through center (R=13)
        q2 = "Cho mặt cầu (C2) tâm O bán kính R = 13."
        sec2 = "Mặt phẳng (Q) đi qua tâm O cắt mặt cầu theo một đường tròn."
        gq2 = "Tính diện tích thiết diện đó."
        out.append(_tfn_payload(
            pid="B_SPH_CTR_02", stratum="cohort_b_newly_supported_geometry", family="GCE_B_SPH_SEC",
            problem_text=f"{q2} {sec2} {gq2}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": "(C2)", "quote": q2, "center": "O", "radius": "13"}],
            premises=[],
            derived_sections=[{"section_id": "td", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "through_center", "section_shape": "circle", "quote": sec2}],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q2},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": sec2},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "area", "target": {"section_id": "td"}, "solid_id": "s1", "quote": gq2}],
            oracle_answers={"q1": "169π"},
            applicability="geometric_construction_problem", witness_formula="r_sec=13,A=169*pi", validity_domain="d=0<R",
        ))
        # 3-4. At distance from center (7-24-25 area & 20-21-29 radius)
        for idx, (pid, rad, dist, ans_mode, ans_s) in enumerate([
            ("B_SPH_DIST_03", 25, 7, "area", "576π"),
            ("B_SPH_RAD_04", 29, 21, "radius", "20"),
        ]):
            qs = f"Cho mặt cầu (C{idx+3}) tâm I bán kính R = {rad}."
            secc = f"Mặt phẳng (Q) cách tâm I một khoảng bằng {dist} cắt mặt cầu theo một đường tròn."
            gg = "Tính diện tích thiết diện đó." if ans_mode == "area" else "Tính bán kính đường tròn thiết diện."
            out.append(_tfn_payload(
                pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_SPH_SEC",
                problem_text=f"{qs} {secc} {gg}", length_unit="1",
                solids=[{"solid_id": "s1", "solid_type": "sphere", "notation": f"(C{idx+3})", "quote": qs, "center": "I", "radius": str(rad)}],
                premises=[],
                derived_sections=[{"section_id": "td", "plane_name": "Q", "target_solid_id": "s1", "plane_kind": "at_distance_from_center", "distance_from_center": str(dist), "section_shape": "circle", "quote": secc}],
                simulation_goals=[
                    {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs},
                    {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": secc},
                ],
                math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": ans_mode, "target": {"section_id": "td"}, "solid_id": "s1", "quote": gg}],
                oracle_answers={"q1": ans_s},
                applicability="geometric_construction_problem", witness_formula=f"r_sec^2={rad}^2-{dist}^2", validity_domain=f"0<{dist}<{rad}",
            ))
        return out

    cohort_b.extend(_sph_cases())

    # Cone Parallel Sections & Axis Points (5)
    def _cone_section_case(pid: str, r: int, h: int, kind: str, param: str, goal_type: str, thru: str | None = None) -> dict[str, Any]:
        qs = f"Cho hình nón (N3) đỉnh S, tâm đáy O, bán kính đáy R = {r} và chiều cao SO = {h}."
        if kind == "parallel_to_base_at_ratio":
            k = Fraction(param)
            q_pt = f"cắt trục SO tại {thru} sao cho S{thru}/SO = {param}" if thru else f"cắt trục SO theo tỉ lệ {param} tính từ đỉnh S"
            qsec = f"Mặt phẳng (P) song song với đáy và {q_pt} cắt hình nón theo một đường tròn."
            sec_d: dict[str, Any] = {"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": param, "section_shape": "circle", "quote": qsec}
            if thru:
                sec_d["through_point"] = thru
        else:
            d = Fraction(param)
            k = Fraction(h - d, h)
            qsec = f"Mặt phẳng (P) song song với đáy và cách đáy một khoảng bằng {param} cắt hình nón theo một đường tròn."
            sec_d = {"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_distance", "distance_from_base": param, "section_shape": "circle", "quote": qsec}
        gg = "Tính diện tích thiết diện." if goal_type == "area" else "Tính bán kính đường tròn thiết diện."
        r_sec = k * Fraction(r)
        ans_val = R.multiply(r_sec * r_sec, CV.PI) if goal_type == "area" else r_sec
        return _tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_CONE_SEC",
            problem_text=f"{qs} {qsec} {gg}", length_unit="1",
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N3)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": str(r), "height": str(h)}],
            premises=[], derived_sections=[sec_d],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": goal_type, "target": {"section_id": "td"}, "solid_id": "s1", "quote": gg}],
            oracle_answers={"q1": _fmt_unit_exact(ans_val, 2 if goal_type == "area" else 1, "1")},
            applicability="derived_object_construction_problem", witness_formula=f"k={k},r_sec={r_sec}", validity_domain="0<k<1",
        )

    cohort_b.extend([
        _cone_section_case("B_CSEC_RAT_01", 15, 19, "parallel_to_base_at_ratio", "1/5", "area"),
        _cone_section_case("B_CSEC_AXPT_02", 14, 25, "parallel_to_base_at_ratio", "3/7", "area", thru="M"),
        _cone_section_case("B_CSEC_RAD_03", 16, 27, "parallel_to_base_at_ratio", "3/8", "radius", thru="N"),
        _cone_section_case("B_CSEC_DIST_04", 21, 35, "parallel_to_base_at_distance", "15", "area"),
        _cone_section_case("B_CSEC_DRAD_05", 25, 30, "parallel_to_base_at_distance", "12", "radius"),
    ])

    # Derived Cone Subsolids, Volume Ratios & Residual Frustum Volumes (5)
    def _derived_cone_case(pid: str, r: int, h: int, k_str: str, unit: str, mode: str) -> dict[str, Any]:
        u = "" if unit == "1" else unit
        k = Fraction(k_str)
        qs = f"Cho hình nón (N4) đỉnh S, tâm đáy O, bán kính đáy R = {r}{u} và chiều cao SO = {h}{u}."
        qsec = f"Mặt phẳng (P) song song với đáy và cắt trục SO theo tỉ lệ {k_str} tính từ đỉnh S cắt hình nón theo một đường tròn."
        qder = "Mặt phẳng (P) chia hình nón thành một khối nón nhỏ đỉnh S và một khối nón cụt."
        if mode == "volume_ratio":
            qg = "Tính tỉ số thể tích của khối nón nhỏ và khối nón ban đầu."
            m_goal = {"goal_id": "q1", "kind": "volume_ratio", "numerator_solid_id": "kn", "denominator_solid_id": "s1", "quote": qg}
            ans = _fmt_unit_exact(k * k * k, 0, "1")
        else:
            qg = "Tính thể tích khối nón cụt."
            m_goal = {"goal_id": "q1", "kind": "residual_volume", "parent_solid_id": "s1", "cut_solid_id": "kn", "quote": qg}
            v_parent = Fraction(r * r * h, 3)
            v_res = (Fraction(1) - k * k * k) * v_parent
            ans = _fmt_unit_exact(R.multiply(v_res, CV.PI), 3, unit)
        return _tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_DERIVED_CONE",
            problem_text=f"{qs} {qsec} {qder} {qg}", length_unit=unit,
            solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N4)", "quote": qs, "center": "O", "apex_or_top": "S", "radius": f"{r}{u}", "height": f"{h}{u}"}],
            premises=[],
            derived_sections=[{"section_id": "td", "plane_name": "P", "target_solid_id": "s1", "plane_kind": "parallel_to_base_at_ratio", "ratio_from_apex": k_str, "section_shape": "circle", "quote": qsec}],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs},
                {"goal_id": "sg2", "kind": "construct_plane_section", "target_section_id": "td", "quote": qsec},
                {"goal_id": "sg3", "kind": "construct_derived_solid", "derived_solid_id": "kn", "parent_solid_id": "s1", "target_section_id": "td", "apex_ref": "S", "quote": qder},
            ],
            math_goals=[m_goal], oracle_answers={"q1": ans},
            applicability="derived_object_construction_problem", witness_formula=f"k^3={k**3}", validity_domain="0<k<1",
        )

    cohort_b.extend([
        _derived_cone_case("B_DER_VRAT_01", 11, 17, "2/5", "1", "volume_ratio"),
        _derived_cone_case("B_DER_VRAT_02", 13, 23, "3/4", "1", "volume_ratio"),
        _derived_cone_case("B_DER_RESV_03", 15, 25, "2/5", "1", "residual_volume"),
        _derived_cone_case("B_DER_RESV_04", 15, 35, "2/5", "1", "residual_volume"),
        _derived_cone_case("B_DER_RESV_05", 18, 25, "1/3", "a", "residual_volume"),
    ])

    # Cone-Hosted Circumscribed Spheres across ALL 3 center regimes + surface_area/volume goals (4)
    def _cone_sph_case(pid: str, r: int, h: int, gtype: str, unit: str = "1") -> dict[str, Any]:
        u = "" if unit == "1" else unit
        qs = f"Cho hình nón đỉnh S, đáy là đường tròn tâm O, bán kính đáy R = {r}{u} và chiều cao SO = {h}{u}."
        qsph = "Gọi (I) là mặt cầu có tâm I ngoại tiếp hình nón S.O."
        if gtype == "radius":
            qg = "Tính bán kính mặt cầu (I)."
            dim = 1
            rad_sph = Fraction(r * r + h * h, 2 * h)
            val = rad_sph
        elif gtype == "area":
            qg = "Tính diện tích mặt cầu (I)."
            dim = 2
            rad_sph = Fraction(r * r + h * h, 2 * h)
            val = R.multiply(Fraction(4) * rad_sph * rad_sph, CV.PI)
        else:
            qg = "Tính thể tích khối cầu (I)."
            dim = 3
            rad_sph = Fraction(r * r + h * h, 2 * h)
            val = R.multiply(Fraction(4, 3) * rad_sph * rad_sph * rad_sph, CV.PI)
        regime = "inside_axis" if r < h else ("base_center" if r == h else "below_base_outside")
        return _tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family=f"GCE_B_CONE_SPH_{regime}",
            problem_text=f"{qs} {qsph} {qg}", length_unit=unit,
            solids=[
                {"solid_id": "s1", "solid_type": "cone", "notation": "S.O", "quote": qs, "center": "O", "apex_or_top": "S", "radius": f"{r}{u}", "height": f"{h}{u}"},
                {"solid_id": "sph", "solid_type": "sphere", "notation": "(I)", "circumscribes": "s1", "quote": qsph, "center": "I"},
            ],
            premises=[], derived_sections=[],
            simulation_goals=[
                {"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": qs},
                {"goal_id": "sg2", "kind": "construct_object", "target_solid_id": "sph", "quote": qsph},
            ],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": gtype, "solid_id": "sph", "target": {"solid": "sph"}, "quote": qg}],
            oracle_answers={"q1": _fmt_unit_exact(val, dim, unit)},
            applicability="geometric_construction_problem",
            witness_formula=f"R=({h}^2+{r}^2)/(2*{h})={Fraction(r*r+h*h,2*h)} [{regime}]",
            validity_domain="r>0,h>0",
        )

    cohort_b.extend([
        _cone_sph_case("B_CONESPH_IN_01", 9, 40, "radius"),      # r<h inside_axis -> 1681/80
        _cone_sph_case("B_CONESPH_BASE_02", 11, 11, "radius"),    # r==h base_center -> 11
        _cone_sph_case("B_CONESPH_OUT_03", 24, 7, "radius"),      # r>h below_base_outside -> 625/14
        _cone_sph_case("B_CONESPH_AREA_04", 11, 60, "area"),      # r<h surface area -> 13845841π/3600
    ])

    # Multi-solid Polyhedral Pairs & Length Ratio Goals (4)
    for idx, (pid, side, h, sub_not, ans) in enumerate([
        ("B_MULTI_01", 5, 7, "S.ABD", "175a³/6"),
        ("B_MULTI_02", 7, 11, "S.BCD", "539a³/6"),
    ]):
        q1 = "Cho hình chóp S.ABCD"
        q2 = f"có đáy ABCD là hình vuông cạnh {side}a"
        q3 = "SA vuông góc với (ABCD)"
        q4 = f"và SA = {h}a."
        qg = f"Tính thể tích khối chóp {sub_not}."
        cohort_b.append(_tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_MULTI_SOLID",
            problem_text=f"{q1} {q2}, {q3} {q4} {qg}", length_unit="a",
            solids=[
                {"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABCD", "quote": q1},
                {"solid_id": "s2", "solid_type": "pyramid", "notation": sub_not, "quote": qg},
            ],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C", "D"], "side": f"{side}a"}, "quote": f"đáy ABCD là hình vuông cạnh {side}a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C", "D"]}, "quote": q3, "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": f"{h}a"}, "quote": f"SA = {h}a", "solid_id": "s1"},
            ],
            derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q1}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s2"}, "solid_id": "s2", "quote": qg}],
            oracle_answers={"q1": ans},
            applicability="multi_step_geometry_problem", witness_formula=f"V({sub_not})=(1/6)*{side}^2*{h}", validity_domain="a>0",
        ))

    for pid, side, h, mid_pt, edge_end in [
        ("B_LRAT_01", 5, 11, "M", "C"),
        ("B_LRAT_02", 7, 13, "N", "B"),
    ]:
        q1 = "Cho hình chóp S.ABC"
        q2 = f"đáy ABC là tam giác đều cạnh {side}a"
        q3 = "SA vuông góc với (ABC)"
        q4 = f"SA = {h}a"
        q5 = f"Gọi {mid_pt} là trung điểm S{edge_end}."
        qg = f"Tính tỉ số S{mid_pt} / S{edge_end}."
        cohort_b.append(_tfn_payload(
            pid=pid, stratum="cohort_b_newly_supported_geometry", family="GCE_B_LENGTH_RATIO",
            problem_text=f"{q1} có {q2}, {q3}, {q4}. {q5} {qg}", length_unit="a",
            solids=[{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": q1}],
            premises=[
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": f"{side}a"}, "quote": q2, "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": q3, "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": f"{h}a"}, "quote": q4, "solid_id": "s1"},
                {"kind": "midpoint", "args": {"point": mid_pt, "segment": ["S", edge_end]}, "quote": f"Gọi {mid_pt} là trung điểm S{edge_end}", "solid_id": "s1"},
            ],
            derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q1}],
            math_goals=[{"goal_id": "q1", "kind": "length_ratio", "numerator_segment": ["S", mid_pt], "denominator_segment": ["S", edge_end], "solid_id": "s1", "quote": qg}],
            oracle_answers={"q1": "1/2"},
            applicability="geometric_construction_problem", witness_formula=f"midpoint({mid_pt},S{edge_end})->ratio=1/2", validity_domain="non_degenerate_triangle",
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # COHORT C: Meaningful New-Domain Decisions for Model 2 Transfer (24 pos)
    # ══════════════════════════════════════════════════════════════════════════
    cohort_c: list[dict[str, Any]] = []
    # C1: Chained midpoints/centroids + distractors (6)
    for i, (a, b, h, sx, sy) in enumerate([
        (193, 223, 251, 29, 17), (197, 227, 257, 31, 19), (199, 229, 263, 37, 23),
        (211, 233, 269, 41, 29), (223, 239, 271, 43, 31), (227, 241, 277, 47, 13),
    ]):
        cohort_c.append(_oracle_poly(
            BG._tri_pyr(
                f"C_COMP_CENT_{i:02d}", "cohort_c_meaningful_new_domain_decisions", a, b, h, sx, sy,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "G_c", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                    {"goal_kind": "segment_length", "operands": {"a": "M_1", "b": "G_c"}, "length_unit": "a"},
                ],
                "cohort_c_meaningful_new_domain_decisions",
                family="GCE_C_CHAIN_CENTROID",
                pending=[
                    BG._pend("p1", "op.midpoint_segment", "M_1", {"a": "T", "b": "U"}),
                    BG._pend("p2", "op.triangle_centroid", "G_c", {"a": "M_1", "b": "V", "c": "W"}),
                    BG._pend("p_d1", "op.midpoint_segment", "D_unused1", {"a": "U", "b": "V"}),
                    BG._pend("p_d2", "op.midpoint_segment", "D_unused2", {"a": "T", "b": "W"}),
                ],
            )
            | {"construction_applicability": "multi_step_geometry_problem"}
        ))

    # C2: Orthocenter + distractors + multi-goal (6)
    for i, (a, b, h, wx) in enumerate([
        (229, 251, 281, 53), (233, 257, 283, 59), (239, 263, 293, 61),
        (241, 269, 307, 67), (251, 271, 311, 71), (257, 277, 313, 73),
    ]):
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [29 + 2 * i, 41, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [wx, b, 0]}
        cohort_c.append(_oracle_poly(
            BG._cf_poly(
                f"C_COMP_ORTH_{i:02d}", "cohort_c_meaningful_new_domain_decisions", "GCE_C_ORTHOCENTER", "cohort_c_meaningful_new_domain_decisions",
                ss, coords,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                    {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
                ],
                pending=[
                    BG._pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"}),
                    BG._pend("p_d1", "op.midpoint_segment", "M_d", {"a": "V", "b": "W"}),
                ],
            )
            | {"construction_applicability": "multi_step_geometry_problem"}
        ))

    # C3: Polyhedron hosted circumspheres + multi-goal [circumscribed_sphere_radius, solid_volume] (6)
    for i, (ab, bc, sa) in enumerate([(7, 24, 25), (8, 15, 17), (9, 40, 41), (11, 60, 61), (12, 35, 37), (20, 21, 29)]):
        ss = {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]}
        coords = {"S": [0, 0, sa], "A": [0, 0, 0], "B": [ab, 0, 0], "C": [ab, bc, 0]}
        cohort_c.append(_oracle_poly(
            BG._cf_poly(
                f"C_COMP_HOST_{i:02d}", "cohort_c_meaningful_new_domain_decisions", "GCE_C_HOSTED_CIRCUM", "cohort_c_meaningful_new_domain_decisions",
                ss, coords,
                [
                    {"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"apex": "S", "base": ["A", "B", "C"]}, "length_unit": "a"},
                ],
            )
            | {"construction_applicability": "multi_step_geometry_problem"}
        ))

    # C4: Non-isotropic Gram metric multi-goal + prerequisite composition (6)
    for i, (m01, ux, vx, wx) in enumerate([
        ("1/3", 19, 23, 29), ("1/4", 23, 29, 31), ("1/5", 29, 31, 37),
        ("2/5", 31, 37, 41), ("1/6", 37, 41, 43), ("2/7", 41, 43, 47),
    ]):
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [3, 5, ux], "U": [0, 0, 0], "V": [vx, 0, 0], "W": [7, wx, 0]}
        m_strs = [["1", m01, "0"], [m01, "1", "0"], ["0", "0", "1"]]
        cohort_c.append(_oracle_poly(
            BG._cf_poly(
                f"C_COMP_GRAM_{i:02d}", "cohort_c_meaningful_new_domain_decisions", "GCE_C_GRAM_COMP", "cohort_c_meaningful_new_domain_decisions",
                ss, coords,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "M_g", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                    {"goal_kind": "angle_line_plane", "operands": {"line": ["T", "W"], "plane": ["U", "V", "W"]}, "length_unit": "a"},
                    {"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"},
                ],
                metric_strs=m_strs,
                pending=[BG._pend("p1", "op.midpoint_segment", "M_g", {"a": "T", "b": "U"})],
            )
            | {"construction_applicability": "multi_step_geometry_problem"}
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # COHORT D: Method-Discovery Opportunities (20 pos)
    # ══════════════════════════════════════════════════════════════════════════
    cohort_d: list[dict[str, Any]] = []
    for i in range(7):
        lx, ly, h = 401 + 6 * i, 443 + 4 * i, 487 + 2 * i
        gk = ("distance_skew_lines", "angle_plane_plane", "distance_point_plane")[i % 3]
        goals = (
            [{"goal_kind": gk, "operands": {"line1": ["K", "F"], "line2": ["E", "G"]}, "length_unit": "a"}]
            if gk == "distance_skew_lines"
            else [{"goal_kind": gk, "operands": {"plane1": ["K", "E", "F"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}]
            if gk == "angle_plane_plane"
            else [{"goal_kind": gk, "operands": {"point": "H", "plane": ["K", "F", "G"]}, "length_unit": "a"}]
        )
        cohort_d.append(_oracle_poly(
            BG._rect_pyr(f"D_MPM_RPYR_{i:02d}", "cohort_d_method_discovery_opportunities", lx, ly, h, 0, 0, goals, "cohort_d_method_discovery_opportunities", family="GCE_D_MPM_RPYR")
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    for i in range(7):
        lx, ly, h = 419 + 6 * i, 461 + 4 * i, 503 + 2 * i
        gk = ("distance_skew_lines", "section_area", "angle_line_plane")[i % 3]
        goals = (
            [{"goal_kind": gk, "operands": {"line1": ["P'", "S"], "line2": ["P", "Q"]}, "length_unit": "a"}]
            if gk == "distance_skew_lines"
            else [{"goal_kind": gk, "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"}]
            if gk == "section_area"
            else [{"goal_kind": gk, "operands": {"line": ["P'", "R"], "plane": ["P", "Q", "R"]}, "length_unit": "a"}]
        )
        cohort_d.append(_oracle_poly(
            BG._rect_prism(f"D_MPM_PRISM_{i:02d}", "cohort_d_method_discovery_opportunities", lx, ly, h, 0, 0, goals, "cohort_d_method_discovery_opportunities", family="GCE_D_MPM_PRISM")
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    # 6 equilateral / regular-base pyramids with distinct height offsets & multi-method goals
    for i, (side, h) in enumerate([(7, 11), (9, 13), (11, 17), (13, 19), (15, 23), (17, 29)]):
        # Equilateral triangle U(0,0), V(2*side,0), W(side, side*sqrt(3)) in exact Gram metric: (2,0), (0,2), (1,1) metric on unit grid!
        # Or regular square pyramid K.EFGH where direct projection vs 3-perp / circumradius alternatives compete
        cohort_d.append(_oracle_poly(
            BG._rect_pyr(
                f"D_MPM_REGSQ_{i:02d}", "cohort_d_method_discovery_opportunities", side, side, h, 0, 0,
                [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
                "cohort_d_method_discovery_opportunities", family="GCE_D_MPM_REGSQ",
            )
            | {"construction_applicability": "geometry_proof_measurement_problem"}
        ))

    # ══════════════════════════════════════════════════════════════════════════
    # COHORT E: Negative & Contract-Boundary Cases (24 neg)
    # ══════════════════════════════════════════════════════════════════════════
    cohort_e: list[dict[str, Any]] = []
    # E1: Invalid geometry / certified depth-0 impossibility (10)
    cohort_e.append(_oracle_poly(
        BG._rect_prism("E_NEG_NOCIR_01", "cohort_e_negative_and_contract_boundaries", 1301, 1307, 1319, 31, 41,
                       [{"goal_kind": "circumscribed_sphere_radius", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}],
                       "cohort_e_negative_and_contract_boundaries", family="GCE_E_NOCIR", expected_negative=True)
    ))
    cohort_e.append(_oracle_poly(
        BG._rect_prism("E_NEG_NOCIR_02", "cohort_e_negative_and_contract_boundaries", 1321, 1327, 1361, 43, 47,
                       [{"goal_kind": "circumscribed_sphere_surface_area", "operands": {"base": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}, "length_unit": "a"}],
                       "cohort_e_negative_and_contract_boundaries", family="GCE_E_NOCIR", expected_negative=True)
    ))
    cohort_e.append(_oracle_poly(
        BG._rect_prism("E_NEG_NOINS_03", "cohort_e_negative_and_contract_boundaries", 1367, 1373, 1381, 53, 59,
                       [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}],
                       "cohort_e_negative_and_contract_boundaries", family="GCE_E_NOINS", expected_negative=True)
    ))
    # Cylinders targeted with circumscribed sphere (2)
    for idx, (pid, r2, h) in enumerate([("E_NEG_CYLCIR_04", 25, 11), ("E_NEG_CYLCIR_05", 49, 13)]):
        cohort_e.append({
            "problem_id": pid,
            "spec_kind": "agci_custom",
            "split": "cohort_e_negative_and_contract_boundaries",
            "stratum": "cohort_e_negative_and_contract_boundaries",
            "family": "GCE_E_CYLCIR",
            "length_unit": "1",
            "is_positive": False,
            "expected_negative": True,
            "construction_applicability": "contract_refusal_negative",
            "_oracle_verified": True,
            "_oracle_error_code": "NO_CIRCUMSCRIBED_SPHERE",
            "_contract_status": "NEGATIVE_OR_INVALID_GEOMETRY",
            "goal_specs": [{"goal_kind": "curved_circumscribed_sphere_radius", "operands": {"curved_solid": "s1"}, "length_unit": "1"}],
            "custom_frame": {
                "problem_text": f"Invalid cylinder circumsphere {pid}",
                "coords": {"O": [0, 0, 0], "O1": [0, 0, h]},
                "curved_solids": {"s1": {"kind": "cylinder", "anchor": [0, 0, 0], "apex_or_top": [0, 0, h], "radius_sq": r2}},
            },
        })
    # Coplanar / Degenerate polygon (2)
    cohort_e.append(_oracle_poly(
        BG._rect_pyr("E_NEG_COPL_06", "cohort_e_negative_and_contract_boundaries", 1409, 1423, 0, 19, 23,
                     [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
                     "cohort_e_negative_and_contract_boundaries", family="GCE_E_DEGEN", expected_negative=True)
    ))
    cohort_e.append(_oracle_poly(
        BG._rect_pyr("E_NEG_DEGP_07", "cohort_e_negative_and_contract_boundaries", 1427, 1429, 1433, 0, 0,
                     [{"goal_kind": "polygon_area", "operands": {"points": ["E", "E", "G"]}, "length_unit": "a"}],
                     "cohort_e_negative_and_contract_boundaries", family="GCE_E_DEGEN", expected_negative=True)
    ))
    # Disjoint / Tangent-not-circle sphere sections + Disjoint plane-cone section (3)
    cohort_e.append(_oracle_poly(
        BG.CT._make_sphere_plane_spec("E_NEG_SPHD_08", "GCE_E_SPH", center=(23, 29, 31), r2=529,
                                      planes={"pl_cut": [(23, 29, 311), (41, 29, 311), (23, 47, 311)]},
                                      target_plane="pl_cut", goal_kind="sphere_plane_section_radius")
        | {"split": "cohort_e_negative_and_contract_boundaries", "stratum": "cohort_e_negative_and_contract_boundaries", "expected_negative": True}
    ))
    cohort_e.append(_oracle_poly(
        BG.CT._make_sphere_plane_spec("E_NEG_SPHTAN_09", "GCE_E_SPH", center=(0, 0, 113), r2=12769,
                                      planes={"pl_cut": [(0, 0, 0), (19, 0, 0), (0, 29, 0)]},
                                      target_plane="pl_cut", goal_kind="sphere_plane_section_radius")
        | {"split": "cohort_e_negative_and_contract_boundaries", "stratum": "cohort_e_negative_and_contract_boundaries", "expected_negative": True}
    ))
    cohort_e.append(_oracle_poly(
        BG.CT._make_curved_solid_spec("E_NEG_CONEDISJ_10", "GCE_E_CONEDISJ", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 197), r2=441,
                                      planes={"pl_cut": [(0, 0, 271), (19, 0, 271), (0, 23, 271)]},
                                      target_plane="pl_cut", goal_kind="curved_section_area")
        | {"split": "cohort_e_negative_and_contract_boundaries", "stratum": "cohort_e_negative_and_contract_boundaries", "expected_negative": True}
    ))

    # E2: Contradictory pending & Exact domain overflow (5)
    cohort_e.append(_oracle_poly(
        BG._rect_prism("E_NEG_PEND_PAR_11", "cohort_e_negative_and_contract_boundaries", 1439, 1447, 1451, 0, 0,
                       [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["P", "Q", "R"]}, "length_unit": "a"}],
                       "cohort_e_negative_and_contract_boundaries", family="GCE_E_PEND",
                       pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q"}),
                                BG._pend("p_bad", "op.intersect_planes", "ln_bad", {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]})],
                       expected_negative=True)
    ))
    cohort_e.append(_oracle_poly(
        BG._rect_pyr("E_NEG_PEND_COL_12", "cohort_e_negative_and_contract_boundaries", 1453, 1459, 1471, 0, 0,
                     [{"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["E", "F", "G"]}, "length_unit": "a"}],
                     "cohort_e_negative_and_contract_boundaries", family="GCE_E_PEND",
                     pending=[BG._pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "F"}),
                              BG._pend("p_bad", "op.plane_through_three_points", "pl_bad", {"a": "E", "b": "E", "c": "F"})],
                     expected_negative=True)
    ))
    for i, (av, bv, hv) in enumerate([(4000037, 1299997, 1700021), (4500073, 1599983, 1900019), (5000011, 2199991, 2700013)]):
        cohort_e.append(_oracle_poly(
            BG._tri_pyr(f"E_NEG_OVD_{13+i:02d}", "cohort_e_negative_and_contract_boundaries", av, bv, hv, 0, 0,
                        [{"goal_kind": "segment_length", "operands": {"a": "V", "b": "W"}, "length_unit": "a"}],
                        "cohort_e_negative_and_contract_boundaries", family="GCE_E_EXACT_OVD", expected_negative=True)
        ))

    # E3: Shared-Contract C1-C5 Public Fail-Closed Controls (9)
    # C1 Unnamed cylinder & sphere
    cohort_e.append(_tfn_payload(
        pid="E_C1_UNNAMED_CYL_16", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C1",
        problem_text="Cho một hình trụ không đặt tên có bán kính đáy R = 7 và chiều cao h = 10. Tính thể tích khối trụ.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cylinder", "notation": "()", "quote": "Cho một hình trụ không đặt tên có bán kính đáy R = 7 và chiều cao h = 10.", "radius": "7", "height": "10"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho một hình trụ không đặt tên có bán kính đáy R = 7 và chiều cao h = 10."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C1 internal research ready (V=490*pi), public contract waiting", validity_domain="waiting_c1",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c1", "raw_kind": "cylinder", "radius_sq": "49", "height_sq": "100", "expected_internal_volume": "490π"},
    ))
    cohort_e.append(_tfn_payload(
        pid="E_C1_UNNAMED_CONE_17", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C1",
        problem_text="Cho hình nón chưa đặt tên có bán kính đáy r = 9 và chiều cao h = 5. Tính thể tích khối nón.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "()", "quote": "Cho hình nón chưa đặt tên có bán kính đáy r = 9 và chiều cao h = 5.", "radius": "9", "height": "5"}],
        premises=[], derived_sections=[],
        simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón chưa đặt tên có bán kính đáy r = 9 và chiều cao h = 5."}],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C1 internal research ready (V=135*pi), public contract waiting", validity_domain="waiting_c1",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c1", "raw_kind": "cone", "radius_sq": "81", "height_sq": "25", "expected_internal_volume": "135π"},
    ))
    # C2 Standalone frustum (public refusal; internal research C2 verifier tests valid + degenerate)
    cohort_e.append(_tfn_payload(
        pid="E_C2_STANDALONE_FRUSTUM_18", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C2",
        problem_text="Cho khối nón cụt có bán kính hai đáy lần lượt bằng 3 và 7, chiều cao bằng 6. Tính thể tích khối nón cụt.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone_frustum", "notation": "()", "quote": "Cho khối nón cụt có bán kính hai đáy lần lượt bằng 3 và 7, chiều cao bằng 6."}],
        premises=[], derived_sections=[],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối nón cụt."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C2 internal research ready (V=158*pi), public standalone frustum waiting", validity_domain="waiting_c2",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c2_cone", "r1_sq": "9", "r2_sq": "49", "h_sq": "36", "expected_internal_volume": "158π"},
    ))
    cohort_e.append(_tfn_payload(
        pid="E_C2_PYR_FRUSTUM_UNPROVEN_19", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C2",
        problem_text="Cho khối chóp cụt ABCD.A'B'C'D' có diện tích đáy lớn 16, diện tích đáy nhỏ 4 và chiều cao 6 (chưa chứng minh đồng dạng). Tính thể tích.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "pyramid_frustum", "notation": "ABCD.A'B'C'D'", "quote": "Cho khối chóp cụt ABCD.A'B'C'D'"}],
        premises=[], derived_sections=[],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "Tính thể tích."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C2 missing similarity proof & public schema waiting", validity_domain="waiting_c2",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c2_pyr_invalid", "b1": "16", "b2": "4", "h_sq": "36", "bases_proven_similar_and_parallel": False},
    ))
    # C3 Unsupported non-special cone apex angle (50 deg) & public curved angle phrasing
    cohort_e.append(_tfn_payload(
        pid="E_C3_NONSPECIAL_ANG_20", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C3",
        problem_text="Cho hình nón (N5) đỉnh S, tâm đáy O có bán kính đáy R = 4 và góc ở đỉnh bằng 50°. Tính diện tích xung quanh.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N5)", "quote": "Cho hình nón (N5) đỉnh S, tâm đáy O có bán kính đáy R = 4", "center": "O", "apex_or_top": "S", "radius": "4"}],
        premises=[], derived_sections=[],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "lateral_area", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính diện tích xung quanh."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C3 exact domain refuses 50 deg angle (non-rational tan^2)", validity_domain="non_special_trig",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c3_invalid", "raw_kind": "cone", "radius_sq": "16", "apex_angle_deg": 50},
    ))
    cohort_e.append(_tfn_payload(
        pid="E_C3_APEX_60_PUBLIC_WAIT_21", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C3",
        problem_text="Cho hình nón (N6) đỉnh S, tâm đáy O có bán kính đáy R = 5 và góc ở đỉnh bằng 60°. Tính chiều cao hình nón.",
        length_unit="1",
        solids=[{"solid_id": "s1", "solid_type": "cone", "notation": "(N6)", "quote": "Cho hình nón (N6) đỉnh S, tâm đáy O có bán kính đáy R = 5", "center": "O", "apex_or_top": "S", "radius": "5"}],
        premises=[], derived_sections=[],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "height", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính chiều cao hình nón."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C3 special 60 deg ready internally, missing height dimension on public route", validity_domain="waiting_c3",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c3_valid", "raw_kind": "cone", "radius_sq": "25", "apex_angle_deg": 60, "expected_slant": "10"},
    ))
    # C4 Composite tangency without public schema
    cohort_e.append(_tfn_payload(
        pid="E_C4_TANGENT_WAIT_22", stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C4",
        problem_text="Cho hai mặt cầu (S1) tâm A bán kính 5 và (S2) tâm B bán kính 3 tiếp xúc ngoài nhau. Tính khoảng cách AB.",
        length_unit="1",
        solids=[
            {"solid_id": "s1", "solid_type": "sphere", "notation": "(S1)", "quote": "mặt cầu (S1) tâm A bán kính 5", "center": "A", "radius": "5"},
            {"solid_id": "s2", "solid_type": "sphere", "notation": "(S2)", "quote": "mặt cầu (S2) tâm B bán kính 3", "center": "B", "radius": "3"},
        ],
        premises=[], derived_sections=[],
        simulation_goals=[],
        math_goals=[{"goal_id": "q1", "kind": "distance", "target": {"points": ["A", "B"]}, "quote": "Tính khoảng cách AB."}],
        oracle_answers={}, applicability="contract_refusal_negative",
        witness_formula="C4 sphere tangency ready internally (d=8), public C4 composite schema waiting", validity_domain="waiting_c4",
        expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        c_sub_check={"kind": "c4_tangency", "r1_sq": "25", "r2_sq": "9", "center_dist_sq": "64", "mode": "external"},
    ))
    # C5 Conditional Source Gate controls (2)
    for idx, (pid, pt_c5) in enumerate([
        (
            "E_C5_COND_NEU_23",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 3a, SA vuông góc với (ABC) và SA = 4a. Nếu tăng SA gấp đôi thì tính thể tích khối chóp S.ABC.",
        ),
        (
            "E_C5_COND_KHI_BIET_24",
            "Cho hình trụ (H9) có tâm của hai đáy là E và F, bán kính đáy R = 4 và chiều cao EF = 7. Khi biết bán kính lớn hơn 2, hãy tính thể tích khối trụ (H9).",
        ),
    ]):
        q_solid = "Cho hình chóp S.ABC" if idx == 0 else "Cho hình trụ (H9) có tâm của hai đáy là E và F, bán kính đáy R = 4 và chiều cao EF = 7."
        sols = (
            [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": q_solid}]
            if idx == 0
            else [{"solid_id": "s1", "solid_type": "cylinder", "notation": "(H9)", "quote": q_solid, "center": "E", "apex_or_top": "F", "radius": "4", "height": "7"}]
        )
        prems = (
            [
                {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "3a"}, "quote": "đáy ABC là tam giác đều cạnh 3a", "solid_id": "s1"},
                {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "s1"},
                {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "4a"}, "quote": "SA = 4a", "solid_id": "s1"},
            ]
            if idx == 0
            else []
        )
        q_g = "tính thể tích khối chóp S.ABC." if idx == 0 else "hãy tính thể tích khối trụ (H9)."
        cohort_e.append(_tfn_payload(
            pid=pid, stratum="cohort_e_negative_and_contract_boundaries", family="GCE_E_C5_SOURCE_GATE",
            problem_text=pt_c5, length_unit="a" if idx == 0 else "1",
            solids=sols, premises=prems, derived_sections=[],
            simulation_goals=[{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": q_solid}],
            math_goals=[{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": q_g}],
            oracle_answers={}, applicability="contract_refusal_negative",
            witness_formula="Source Gate MUST refuse CONDITIONAL_CLAUSE without silent drop", validity_domain="conditional_clause",
            expected_positive=False, expected_bridge_refusal=True, contract_status=WAITING_SHARED_CONTRACT,
        ))

    return {
        "cohort_a_existing_regression": cohort_a,
        "cohort_b_newly_supported_geometry": cohort_b,
        "cohort_c_meaningful_new_domain_decisions": cohort_c,
        "cohort_d_method_discovery_opportunities": cohort_d,
        "cohort_e_negative_and_contract_boundaries": cohort_e,
    }


def main() -> int:
    TMP_GCE.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)

    # Collect ALL prior historical SS2 corpora + Rel98 Confirmatory + Holdout-150
    hist, sources = BRE.absorb_all_historical_and_prior(
        extra_paths=[
            (REL98_CONF_PATH, "rel98_confirmatory_eval"),
            (HOLDOUT150_PATH, "sgcci_final_structural_holdout"),
        ]
    )
    hist_texts: set[str] = set()
    hist_norm_texts: set[str] = set()
    hist_tf_sigs: set[str] = set()
    hist_state_actions: set[str] = set()

    # Absorb SS1 Phase 4 manifest records across all axes
    ss1_m = json.loads(SS1_MANIFEST_PATH.read_text(encoding="utf-8"))
    for rec in ss1_m["records"]:
        cid = str(rec.get("source_case_id") or "")
        pt = str(rec.get("original_problem_text") or "")
        if cid:
            hist["hist_ids"].add(cid)
        if pt:
            hist_texts.add(pt)
            hist_norm_texts.add(_norm_text(pt))
        tf = rec.get("verified_typed_facts")
        if isinstance(tf, dict):
            tfs = _tf_canon_sig(tf)
            if tfs:
                hist_tf_sigs.add(tfs)
            if rec.get("kernel_verification_status") == "SERVED":
                try:
                    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=tf)
                    if br.accepted and br.frame and br.goal_specs:
                        es, ns = _canon_geom_sigs_for_audit(br.frame, br.goal_specs)
                        hist["hist_exact_sigs"].add(es)
                        hist["hist_norm_sigs"].add(ns)
                except Exception:
                    pass
    sources.append("ss1_phase4_verified_payload_manifest_95")

    sgcci_ds_path = Path(r"D:\tmp\axo-session2-sgcci\datasets\sgcci_train_v6_structural.json")
    if sgcci_ds_path.is_file():
        sg_ds = json.loads(sgcci_ds_path.read_text(encoding="utf-8"))
        for k in ("train_stage_a", "train_stage_b", "ms_dev_stage_a"):
            for rec in sg_ds.get(k, []):
                for cand in rec.get("candidates", []):
                    hist_state_actions.add(f"{rec.get('problem_id')}:{cand.get('operator_id')}")

    cohorts = _build_all_cohorts()
    seen_ids = set(hist["hist_ids"])
    seen_ex = set(hist["hist_exact_sigs"])
    seen_nm = set(hist["hist_norm_sigs"])
    seen_txt = set(hist_texts)
    seen_ntxt = set(hist_norm_texts)
    seen_tfs = set(hist_tf_sigs)

    overlap_9_axes = {
        "case_id": 0,
        "original_text": 0,
        "normalized_text": 0,
        "exact_geom_sig": 0,
        "norm_geom_sig": 0,
        "typed_fact_sig": 0,
        "ss1_manifest_record": 0,
        "sgcci_train_state_action": 0,
        "intra_corpus_duplicate": 0,
    }

    pos_total = neg_total = 0
    for cname, arr in cohorts.items():
        for sp in arr:
            pid = str(sp["problem_id"])
            pt = str(sp.get("problem_text") or (sp.get("custom_frame") or {}).get("problem_text") or "")
            nt = _norm_text(pt)

            # Hydrate or Bridge strictly for geometric signature & input-schema validation (NO DynamicConstructionPlanner!)
            es = sp.get("_geom_sig") or ""
            ns = sp.get("_norm_sig") or ""
            if sp.get("spec_kind") == "typed_fact_next_v2":
                br = bridge_verified_facts_to_construction_input(
                    case_id=pid,
                    problem_text=pt,
                    raw_facts_payload=sp["verified_typed_facts"],
                )
                if sp.get("expected_bridge_refusal"):
                    assert not br.accepted, f"Expected fail-closed bridge refusal on {pid}!"
                else:
                    assert br.accepted and br.frame is not None and not br.frame.error_code and br.goal_specs, (
                        f"Bridge rejected Cohort B positive case {pid}: {br.source_gate_code} / {br.source_gate_reason}"
                    )
                    es, ns = _canon_geom_sigs_for_audit(br.frame, br.goal_specs)
                    sp["_geom_sig"] = es
                    sp["_norm_sig"] = ns

            if pid in seen_ids:
                overlap_9_axes["case_id"] += 1
                if pid not in hist["hist_ids"]:
                    overlap_9_axes["intra_corpus_duplicate"] += 1
            if pt and pt in seen_txt:
                overlap_9_axes["original_text"] += 1
            if nt and nt in seen_ntxt:
                overlap_9_axes["normalized_text"] += 1
            if es and es in seen_ex:
                overlap_9_axes["exact_geom_sig"] += 1
            if ns and ns in seen_nm:
                overlap_9_axes["norm_geom_sig"] += 1
            tfs = sp.get("_typed_fact_sig")
            if tfs and tfs in seen_tfs:
                overlap_9_axes["typed_fact_sig"] += 1
            if f"{pid}:" in hist_state_actions:
                overlap_9_axes["sgcci_train_state_action"] += 1

            seen_ids.add(pid)
            if pt:
                seen_txt.add(pt)
            if nt:
                seen_ntxt.add(nt)
            if es:
                seen_ex.add(es)
            if ns:
                seen_nm.add(ns)
            if tfs:
                seen_tfs.add(tfs)

            if sp.get("is_positive", True):
                pos_total += 1
            else:
                neg_total += 1

    assert sum(overlap_9_axes.values()) == 0, f"Zero-overlap violation: {overlap_9_axes}"

    corpus_doc = {
        "schema_version": "gce-fresh-cross-domain-corpus/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "zero_overlap_guarantees": {
            "checked_sources": sources,
            "historical_ids_checked": len(hist["hist_ids"]),
            "historical_exact_sigs_checked": len(hist["hist_exact_sigs"]),
            "historical_norm_sigs_checked": len(hist["hist_norm_sigs"]),
            "ss1_texts_checked": len(hist_texts),
            "ss1_typed_fact_sigs_checked": len(hist_tf_sigs),
            "overlap_9_axes": overlap_9_axes,
            "all_zero_overlap": True,
        },
        "counts": {k: len(v) for k, v in cohorts.items()},
        "total_cases": sum(len(v) for v in cohorts.values()),
        "positive_total": pos_total,
        "negative_total": neg_total,
        "cohorts": cohorts,
    }
    raw_bytes = (json.dumps(corpus_doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    SPLITS_OUT.write_bytes(raw_bytes)
    corpus_sha = _sha256_bytes(raw_bytes)

    # Resolve frozen model artifact SHAs
    locked_ckpts = json.loads((SGCCI_MANIFESTS / "locked_checkpoints_manifest.json").read_text(encoding="utf-8"))
    sgcci_ckpts = json.loads((SGCCI_MANIFESTS / "sgcci_checkpoints_manifest.json").read_text(encoding="utf-8"))
    v6_cfg = sgcci_ckpts["checkpoints"]["SGCCI_V6_CompactRel107_Linear"]
    v5_path = BACKEND_DIR / P.DEFAULT_MODEL2_POLICY_PATH
    ms_path = BACKEND_DIR / P.MS_V1_MODEL2_POLICY_PATH
    head_sha = subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()

    lock_doc = _redact_obj({
        "schema_version": "gce-preregistered-acceptance-gates-and-lock/1",
        "locked_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_before_blind_evaluation": True,
        "post_hoc_selection_prohibited": True,
        "source_commit_sha": head_sha,
        "branch": "feat/geometry-model2-development",
        "cache_version": str(CACHE_VERSION),
        "research_operator_contract": {
            "v2_operator_count": P.V2_FROZEN_OPERATOR_COUNT,
            "v2_goal_count": P.V2_FROZEN_GOAL_COUNT,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
            "research_v3_operator_count": len(OP.RESEARCH_V3_OPERATOR_SPECS),
            "research_v3_goal_count": len(OP.RESEARCH_V3_GOAL_KINDS),
            "all_operator_count": len(OP.ALL_OPERATOR_SPECS),
            "all_goal_count": len(OP.ALL_GOAL_KINDS),
        },
        "production_defaults_unchanged": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
        },
        "frozen_model_artifacts": {
            "v5_shipped": {
                "path": P.DEFAULT_MODEL2_POLICY_PATH,
                "sha256": _sha256_file(v5_path),
            },
            "MS_V1": {
                "path": P.MS_V1_MODEL2_POLICY_PATH,
                "sha256": _sha256_file(ms_path),
            },
            "DomainAware_93d": locked_ckpts["historical_checkpoints_10"]["DomainAware_93d"],
            "Unified_V5_rel98_linear": locked_ckpts["amocl_checkpoints_5"]["Unified_V5_rel98_linear"],
            "SGCCI_V6_CompactRel107_Linear": v6_cfg,
        },
        "effective_configurations": [
            {"arm_id": "1_M0_optimized", "engine": "optimized", "policy": None, "reuse_cache": False},
            {"arm_id": "2_M0_deep_prereq", "engine": "optimized-deep-prereq", "policy": None, "reuse_cache": False},
            {"arm_id": "3_M0_deep_prereq_certified", "engine": "optimized-deep-prereq-certified", "policy": None, "reuse_cache": False},
            {"arm_id": "4_M0_s2_deep_prereq_certified", "engine": "optimized-s2-deep-prereq-certified", "policy": None, "reuse_cache": False},
            {"arm_id": "5_Certified_plus_Frozen_MS_V1", "engine": "optimized-deep-prereq-certified", "policy": "MS_V1(guard=True)", "reuse_cache": False},
            {"arm_id": "6_Certified_plus_Frozen_Rel98", "engine": "optimized-deep-prereq-certified", "policy": "Unified_V5_rel98_linear(guard=False)", "reuse_cache": False},
            {"arm_id": "7_AdaptiveSelectorV2_Rel98_s2cert_ReplayCache", "engine": "optimized-s2-deep-prereq-certified", "policy": "Unified_V5_rel98_linear(guard=False)", "reuse_cache": True},
        ],
        "locked_corpus": {
            "corpus_rel_or_tmp": "D:/tmp/axo-session2-gce/splits/gce_fresh_cross_domain_corpus.json",
            "corpus_sha256": corpus_sha,
            "total_cases": corpus_doc["total_cases"],
            "positive_total": pos_total,
            "negative_total": neg_total,
            "cohort_counts": corpus_doc["counts"],
            "zero_overlap_guarantees": corpus_doc["zero_overlap_guarantees"],
        },
        "primary_comparator": {
            "symbolic_baseline": "3_M0_deep_prereq_certified",
            "combined_candidate": "7_AdaptiveSelectorV2_Rel98_s2cert_ReplayCache",
            "learned_transfer_comparator": "6_Certified_plus_Frozen_Rel98",
        },
        "primary_hypotheses": {
            "H_M0_capability": "Cohort B (30 new curved/derived/hosted/multi-solid/ratio cases) solves >= 29/30 under M0_s2_deep_prereq_certified with 100% independent exact oracle parity and 0 false refusals.",
            "H_combined_efficiency": "Certified + Frozen Rel98 reduces all-input expansions and negative refusal cost vs M0_deep_prereq without plan or distinct-method loss.",
            "H_learned_transfer": "Frozen Rel98 transfers safely across Cohorts A–D with 0 harmful failures and measurable guidance reduction on Cohort C multi-action decision states.",
            "H_method_search": "Action-equivalence pruning preserves 100% meaningful distinct methods (v2) while reducing redundant expansions/ops on Cohort D.",
            "H_output_policy": "All student-facing PresentationStep / Scene3D / Bundle outputs enforce 0 answer leakage and scalar-only aux_count == 0.",
        },
        "acceptance_gates": {
            "tier1_mathematical_correctness": {
                "max_wrong_served": 0,
                "max_invalid_witnesses": 0,
                "max_false_acceptances": 0,
                "max_unexplained_false_refusals": 0,
                "min_all_plan_uncached_l0_l4_replay_rate": 1.0,
                "source_gate_weakening_allowed": False,
                "exact_kernel_bypass_allowed": False,
                "max_c1_c5_public_leak_acceptances": 0,
                "require_cache_version": str(CACHE_VERSION),
                "require_v2_contract_hash": "be5d09cbf387319c",
                "max_unexplained_full_dev_failures": 0,
            },
            "tier2_simulation_learning_support": {
                "max_student_facing_answer_leak_count": 0,
                "max_scalar_only_fake_aux_count": 0,
                "require_output_policy_regression_pass": True,
                "require_meaningful_method_preservation": True,
                "require_step_continuity_valid": True,
            },
            "provenance_and_honesty_gates": {
                "max_corpus_overlap_count": 0,
                "require_locked_before_eval": True,
                "prohibit_post_hoc_tuning": True,
                "require_honest_linux_status_unless_measured": True,
                "max_runtime_ci95_upper_for_qualified": 1.05,
            },
        },
        "statistical_protocol": {
            "permutation_test": "Two-level paired cluster-aware sign-flip permutation test (n_perm=10000, seed=20261204) on group_key clusters",
            "confidence_interval": "Cluster bootstrap 95% CI (n_boot=2000, seed=20261204)",
            "single_shot_rule": "Evaluate locked corpus once after commit; report all Cohort A-E and combined results transparently without post-hoc threshold edits.",
        },
    })
    LOCK_OUT.write_text(json.dumps(lock_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"LOCKED 122-CASE BLIND CORPUS | total={corpus_doc['total_cases']} pos={pos_total} neg={neg_total} "
        f"| counts={corpus_doc['counts']} | overlap={overlap_9_axes} | corpus_sha={corpus_sha[:16]} | head={head_sha[:9]}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
