# -*- coding: utf-8 -*-
"""Post-Fix M5 Evaluation: 138 Cases + Independent Oracle + Pedagogical/UI Closure + Regression Suites.

Runs strictly offline (`ALLOW_LIVE_AI=0`, `AXO_MODEL2_ADVISOR_MODE=off`, 0 ports) without mutating
product code, Session 1 locked files, policy_artifacts, or the read-only baseline directory in D:\tmp.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["AXO_MODEL2_ADVISOR_MODE"] = "off"
os.environ["AXO_CONSTRUCTION_EXECUTION"] = "inline"

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry"
RUN_DIR = _FIXTURES_RUNS_DIR / "planning" / "dynamic-quality-closure"
WORKTREE = Path(__file__).resolve().parents[6]
BACKEND_DIR = WORKTREE / "backend"
for _p in (str(BACKEND_DIR), str(BACKEND_DIR / "scripts" / "eval_tools")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import common_io as CIO  # noqa: E402

BASELINE_TMP_DIR = CIO.resolve_axo_tmp_root("axo-session2-step-quality-audit", repo_root=WORKTREE)
CORPUS_42_PATH = BASELINE_TMP_DIR / "corpus" / "additional_42_cases.json"
WAVE2_EVAL_PATH = Path(os.environ.get("AXO_WAVE2_EVAL_PATH") or "")
wave2_eval: Any = None
if WAVE2_EVAL_PATH.is_file():
    spec_w2 = importlib.util.spec_from_file_location("wave2_eval_m5", str(WAVE2_EVAL_PATH))
    if spec_w2 and spec_w2.loader:
        wave2_eval = importlib.util.module_from_spec(spec_w2)
        spec_w2.loader.exec_module(wave2_eval)

from app.ai.function_route import run_fact_route  # noqa: E402
from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction.answer_equivalence import EQUIVALENT  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.graph import (  # noqa: E402
    MACHINE_ID_RE,
    derive_section_constituents,
    learner_display_names,
)
from app.simulation.construction.integration import verified_construction_for_served_result  # noqa: E402
from app.simulation.construction.operators import (  # noqa: E402
    OPERATOR_SPECS,
    SUPPORTED_GOAL_KINDS,
    verify_operator_contract_compliance,
)
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.policy import (  # noqa: E402
    FEATURE_DIM,
    OPERATOR_IDS,
    SEARCH_ENGINES,
    operator_contract_hash,
)
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    compile_multiplan_scene3d_bundle,
    validate_presentation_step_graph,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2  # noqa: E402


# ---------------------------------------------------------------------------
# Independent Rational / Gram Geometry Oracle (never calls verifier.py)
# ---------------------------------------------------------------------------

def _v_sub(a: tuple[Fraction, Fraction, Fraction], b: tuple[Fraction, Fraction, Fraction]) -> tuple[Fraction, Fraction, Fraction]:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_add(a: tuple[Fraction, Fraction, Fraction], b: tuple[Fraction, Fraction, Fraction]) -> tuple[Fraction, Fraction, Fraction]:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _v_scale(a: tuple[Fraction, Fraction, Fraction], k: Fraction) -> tuple[Fraction, Fraction, Fraction]:
    return (a[0] * k, a[1] * k, a[2] * k)


def _v_zero(a: tuple[Fraction, Fraction, Fraction]) -> bool:
    return a[0] == 0 and a[1] == 0 and a[2] == 0


def _v_cross(a: tuple[Fraction, Fraction, Fraction], b: tuple[Fraction, Fraction, Fraction]) -> tuple[Fraction, Fraction, Fraction]:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _cov_dot(c: tuple[Fraction, Fraction, Fraction], v: tuple[Fraction, Fraction, Fraction]) -> Fraction:
    return c[0] * v[0] + c[1] * v[1] + c[2] * v[2]


def _g_dot(G: list[list[Fraction]], u: tuple[Fraction, Fraction, Fraction], v: tuple[Fraction, Fraction, Fraction]) -> Fraction:
    return sum(u[i] * G[i][j] * v[j] for i in range(3) for j in range(3))


def _g_norm_sq(G: list[list[Fraction]], u: tuple[Fraction, Fraction, Fraction]) -> Fraction:
    return _g_dot(G, u, u)


def _g_covector(G: list[list[Fraction]], v: tuple[Fraction, Fraction, Fraction]) -> tuple[Fraction, Fraction, Fraction]:
    return (
        sum(G[0][j] * v[j] for j in range(3)),
        sum(G[1][j] * v[j] for j in range(3)),
        sum(G[2][j] * v[j] for j in range(3)),
    )


def _pt_on_line(pt: tuple[Fraction, Fraction, Fraction], lp: tuple[Fraction, Fraction, Fraction], ld: tuple[Fraction, Fraction, Fraction]) -> bool:
    return not _v_zero(ld) and _v_zero(_v_cross(_v_sub(pt, lp), ld))


def _pt_on_plane(pt: tuple[Fraction, Fraction, Fraction], pp: tuple[Fraction, Fraction, Fraction], pn: tuple[Fraction, Fraction, Fraction]) -> bool:
    return not _v_zero(pn) and _cov_dot(pn, _v_sub(pt, pp)) == 0


def independent_oracle_verify_plan(plan: Any, frame: Any) -> dict[str, Any]:
    pg = plan.proof_graph
    G = [[Fraction(x) for x in r] for r in frame.chart_metric.g]
    errors: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    node_by_id = {n.node_id: n for n in pg.nodes}
    seen_nodes: set[str] = set()
    available_objs: set[str] = set()

    canon_by_kind_key: dict[tuple[str, str], list[str]] = defaultdict(list)
    for oid, obj in sorted(pg.objects.items()):
        if obj.object_kind not in ("relation", "quantity") and obj.canonical_geom_key:
            canon_by_kind_key[(obj.object_kind, obj.canonical_geom_key)].append(oid)
    dup_geom_groups = {
        f"{k[0]}:{k[1]}": ids for k, ids in canon_by_kind_key.items() if len(ids) > 1
        and any(pg.objects[i].origin != "GIVEN_OBJECT" for i in ids)
    }
    if dup_geom_groups:
        warnings.append({"code": "DUPLICATE_CONSTRUCTION", "detail": dup_geom_groups})

    pts: dict[str, tuple[Fraction, Fraction, Fraction]] = {}
    lns: dict[str, tuple[tuple[Fraction, Fraction, Fraction], tuple[Fraction, Fraction, Fraction]]] = {}
    pls: dict[str, tuple[tuple[Fraction, Fraction, Fraction], tuple[Fraction, Fraction, Fraction]]] = {}
    secs: dict[str, list[tuple[Fraction, Fraction, Fraction]]] = {}
    spheres: dict[str, tuple[tuple[Fraction, Fraction, Fraction], Fraction]] = {}
    solid_verts: list[tuple[Fraction, Fraction, Fraction]] = []

    for oid, obj in pg.objects.items():
        val = obj.exact_value
        if obj.object_kind == "point3":
            pts[oid] = (Fraction(val.x), Fraction(val.y), Fraction(val.z))
        elif obj.object_kind == "line3":
            lns[oid] = ((Fraction(val.point.x), Fraction(val.point.y), Fraction(val.point.z)),
                        (Fraction(val.direction.x), Fraction(val.direction.y), Fraction(val.direction.z)))
        elif obj.object_kind == "plane3":
            pls[oid] = ((Fraction(val.point.x), Fraction(val.point.y), Fraction(val.point.z)),
                        (Fraction(val.normal.x), Fraction(val.normal.y), Fraction(val.normal.z)))
        elif obj.object_kind == "section":
            secs[oid] = [(Fraction(v.x), Fraction(v.y), Fraction(v.z)) for v in val.polygon]
        elif obj.object_kind == "sphere3":
            spheres[oid] = ((Fraction(val.center.x), Fraction(val.center.y), Fraction(val.center.z)), Fraction(val.radius_sq))
        elif obj.object_kind == "solid":
            solid_verts = [(Fraction(v.x), Fraction(v.y), Fraction(v.z)) for v in val.vertices]

    checked_steps = 0
    for node in pg.nodes:
        checked_steps += 1
        for dep_nid in node.dependency_ids:
            if dep_nid not in node_by_id:
                errors.append({"code": "INCORRECT_DEPENDENCY", "node_id": node.node_id, "detail": dep_nid})
            elif dep_nid not in seen_nodes:
                errors.append({"code": "INCORRECT_STEP_ORDER", "node_id": node.node_id, "detail": dep_nid})
        for in_oid in node.input_object_ids:
            if in_oid not in pg.objects:
                errors.append({"code": "MISSING_PREREQUISITE", "node_id": node.node_id, "detail": in_oid})
            elif in_oid not in available_objs and pg.objects[in_oid].origin != "GIVEN_OBJECT":
                errors.append({"code": "MISSING_PREREQUISITE", "node_id": node.node_id, "detail": in_oid})

        seen_nodes.add(node.node_id)
        for oref in (*node.object_refs, *node.output_objects):
            available_objs.add(oref)
        if node.node_type in ("GIVEN", "VERIFICATION"):
            continue

        op_id = node.producing_operation_id
        ins = dict(node.geometry_context.get("inputs") or {})
        canon_out = dict(node.geometry_context.get("canonical_outputs") or {})
        out_by_slot: dict[str, str] = {}
        for slot, ckey in canon_out.items():
            matched = next(
                (oid for oid in node.output_objects if oid in pg.objects and pg.objects[oid].canonical_geom_key == ckey),
                None,
            ) or next(
                (oid for oid, o in pg.objects.items() if o.canonical_geom_key == ckey and o.object_kind != "relation"),
                None,
            )
            if matched is not None:
                out_by_slot[slot] = matched

        if op_id == "op.midpoint_segment":
            pa, pb, pm = pts[ins["a"]], pts[ins["b"]], pts[out_by_slot["point"]]
            if _v_scale(pm, Fraction(2)) != _v_add(pa, pb) or _v_zero(_v_sub(pa, pb)):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.triangle_centroid":
            pa, pb, pc, pg_pt = pts[ins["a"]], pts[ins["b"]], pts[ins["c"]], pts[out_by_slot["point"]]
            if _v_scale(pg_pt, Fraction(3)) != _v_add(_v_add(pa, pb), pc):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.triangle_circumcenter":
            pa, pb, pc, po = pts[ins["a"]], pts[ins["b"]], pts[ins["c"]], pts[out_by_slot["point"]]
            d1, d2, d3 = _g_norm_sq(G, _v_sub(po, pa)), _g_norm_sq(G, _v_sub(po, pb)), _g_norm_sq(G, _v_sub(po, pc))
            coplanar = _cov_dot(_v_cross(_v_sub(pb, pa), _v_sub(pc, pa)), _v_sub(po, pa)) == 0
            if not (coplanar and d1 == d2 == d3 > 0):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.triangle_orthocenter":
            pa, pb, pc, ph = pts[ins["a"]], pts[ins["b"]], pts[ins["c"]], pts[out_by_slot["point"]]
            coplanar = _cov_dot(_v_cross(_v_sub(pb, pa), _v_sub(pc, pa)), _v_sub(ph, pa)) == 0
            o1 = _g_dot(G, _v_sub(ph, pa), _v_sub(pc, pb)) == 0
            o2 = _g_dot(G, _v_sub(ph, pb), _v_sub(pc, pa)) == 0
            if not (coplanar and o1 and o2):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.project_point_to_line":
            pp, (lp, ld), pf = pts[ins["point"]], lns[ins["line"]], pts[out_by_slot["foot"]]
            if not (_pt_on_line(pf, lp, ld) and _g_dot(G, _v_sub(pf, pp), ld) == 0):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.project_point_to_plane":
            pp, (plp, pln), pf = pts[ins["point"]], pls[ins["plane"]], pts[out_by_slot["foot"]]
            if not (_pt_on_plane(pf, plp, pln) and _v_zero(_v_cross(_g_covector(G, _v_sub(pf, pp)), pln))):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.line_through_points":
            pa, pb, (lp, ld) = pts[ins["a"]], pts[ins["b"]], lns[out_by_slot["line"]]
            if not (_pt_on_line(pa, lp, ld) and _pt_on_line(pb, lp, ld)):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.plane_through_three_points":
            pa, pb, pc, (plp, pln) = pts[ins["a"]], pts[ins["b"]], pts[ins["c"]], pls[out_by_slot["plane"]]
            if not (_pt_on_plane(pa, plp, pln) and _pt_on_plane(pb, plp, pln) and _pt_on_plane(pc, plp, pln)):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.line_perp_plane_through_point":
            pp, (plp, pln), (lp, ld) = pts[ins["point"]], pls[ins["plane"]], lns[out_by_slot["line"]]
            if not (_pt_on_line(pp, lp, ld) and _v_zero(_v_cross(_g_covector(G, ld), pln))):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.plane_through_point_perp_line":
            pp, (lp, ld), (plp, pln) = pts[ins["point"]], lns[ins["line"]], pls[out_by_slot["plane"]]
            if not (_pt_on_plane(pp, plp, pln) and _v_zero(_v_cross(_g_covector(G, ld), pln))):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.intersect_line_plane":
            (lp, ld), (plp, pln), pi = lns[ins["line"]], pls[ins["plane"]], pts[out_by_slot["point"]]
            if not (_pt_on_line(pi, lp, ld) and _pt_on_plane(pi, plp, pln)):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.intersect_coplanar_lines":
            (l1p, l1d), (l2p, l2d), pi = lns[ins["line1"]], lns[ins["line2"]], pts[out_by_slot["point"]]
            if not (_pt_on_line(pi, l1p, l1d) and _pt_on_line(pi, l2p, l2d)):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.intersect_planes":
            (p1p, p1n), (p2p, p2n), (lp, ld) = pls[ins["plane1"]], pls[ins["plane2"]], lns[out_by_slot["line"]]
            pe = _v_add(lp, ld)
            if not (_pt_on_plane(lp, p1p, p1n) and _pt_on_plane(pe, p1p, p1n) and _pt_on_plane(lp, p2p, p2n) and _pt_on_plane(pe, p2p, p2n)):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.common_perpendicular_skew_lines":
            (l1p, l1d), (l2p, l2d) = lns[ins["line1"]], lns[ins["line2"]]
            f1, f2 = pts[out_by_slot["foot1"]], pts[out_by_slot["foot2"]]
            diff = _v_sub(f2, f1)
            if not (_pt_on_line(f1, l1p, l1d) and _pt_on_line(f2, l2p, l2d) and not _v_zero(diff) and _g_dot(G, diff, l1d) == 0 and _g_dot(G, diff, l2d) == 0):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.polyhedron_plane_section":
            (plp, pln), poly = pls[ins["plane"]], secs[out_by_slot["section"]]
            if len(poly) < 3 or not all(_pt_on_plane(v, plp, pln) for v in poly):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.circumscribed_sphere_polyhedron":
            ctr, r_sq = spheres[out_by_slot["sphere"]]
            if not solid_verts or r_sq <= 0 or not all(_g_norm_sq(G, _v_sub(v, ctr)) == r_sq for v in solid_verts):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})
        elif op_id == "op.construct_dihedral_linear_angle":
            (p1p, p1n), (p2p, p2n), (ep, ed) = pls[ins["plane1"]], pls[ins["plane2"]], lns[ins["edge"]]
            (_, r1d), (_, r2d) = lns[out_by_slot["ray1"]], lns[out_by_slot["ray2"]]
            (_, ppn) = pls[out_by_slot["perp_plane"]]
            if not (_v_zero(_v_cross(_g_covector(G, ed), ppn)) and _g_dot(G, r1d, ed) == 0 and _g_dot(G, r2d, ed) == 0 and _cov_dot(p1n, r1d) == 0 and _cov_dot(p2n, r2d) == 0):
                errors.append({"code": "INVALID_GEOMETRIC_CONSTRUCTION", "node_id": node.node_id, "op": op_id})

    return {
        "oracle_passed": len(errors) == 0,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
        "checked_steps_count": checked_steps,
    }


# ---------------------------------------------------------------------------
# Pedagogical & Defect Checks (matching & extending baseline audit checks)
# ---------------------------------------------------------------------------

_WHY_MARKERS = ("để", "vì", "do", "qua", "nên", "xác định", "làm cơ sở", "suy ra", "nhờ", "với", "trung điểm", "vuông góc")
_COMPOSITE_BLACKBOX_OPS = frozenset({
    "op.circumscribed_sphere_polyhedron",
    "op.common_perpendicular_skew_lines",
    "op.polyhedron_plane_section",
    "op.project_line_to_plane",
})
_DOUBLED_NOUN_RE = re.compile(
    r"(?:đường thẳng\s+đường thẳng|mặt phẳng\s+mặt phẳng|mặt cầu\s+mặt cầu|đoạn thẳng\s+đoạn thẳng|trung điểm\s+trung điểm|trực tâm\s+trực tâm|trọng tâm\s+trọng tâm|tâm đường tròn ngoại tiếp\s+tâm đường tròn ngoại tiếp|góc nhị diện\s+góc nhị diện)",
    re.IGNORECASE,
)


def audit_plan_pedagogy_and_sync(plan: Any, frame: Any, scene3d: dict[str, Any], oracle_res: dict[str, Any]) -> dict[str, Any]:
    pg = plan.proof_graph
    pres = plan.presentation_graph
    names = learner_display_names(pg)
    smells: list[str] = []

    s_math = 4 if oracle_res["oracle_passed"] else 0

    step_ids_seen: set[str] = set()
    seq_ok = True
    for i, st in enumerate(pres.steps):
        if i == 0 and st.action_type != "INIT_GIVEN":
            seq_ok = False
        if i < len(pres.steps) - 1 and st.action_type == "MEASURE_GOAL":
            seq_ok = False
        if any(req not in step_ids_seen for req in st.prerequisite_steps):
            seq_ok = False
        step_ids_seen.add(st.step_id)
    if pres.steps and pres.steps[-1].action_type != "MEASURE_GOAL":
        seq_ok = False
    s_seq = 4 if seq_ok else 1

    dup_warn = oracle_res.get("warning_count", 0)
    non_init_steps = [st for st in pres.steps if st.action_type not in ("INIT_GIVEN", "MEASURE_GOAL")]
    zero_obj = [
        st.step_id for st in non_init_steps
        if st.action_type != "ESTABLISH_RELATION"
        and not any(oid in pg.objects and pg.objects[oid].object_kind not in ("relation", "quantity") for oid in st.object_ids)
    ]
    if zero_obj:
        smells.append("zero_object_construction_step")
    s_nec = 4 if (dup_warn == 0 and not zero_obj) else (2 if dup_warn == 0 else 1)

    texts = [st.learner_text for st in pres.steps]
    fsteps = scene3d.get("formation", {}).get("steps", [])
    scene_texts = [str(o.get("label") or "") for o in scene3d.get("objects", [])] + [str(s.get("learner_text") or "") for s in fsteps]
    leaks = [t for t in [*texts, *scene_texts] if MACHINE_ID_RE.search(t) or any(tok in t for tok in ("op.", "n_step_", "n_goal_"))]
    generic_syms = [v for v in names.values() if v in ("d", "d′", "d″", "(P)", "(Q)", "(R)", "(α)", "(β)")]
    if leaks:
        smells.append("raw_machine_id_leak")
    if generic_syms:
        smells.append("generic_fallback_symbol")

    # Symbol collision among distinct non-relation objects (points/lines/planes/sections/spheres)
    sym_to_objs: dict[tuple[str, str], list[str]] = defaultdict(list)
    for oid, obj in pg.objects.items():
        if obj.object_kind in ("point3", "line3", "plane3", "section", "sphere3"):
            sym = names.get(oid, oid)
            sym_to_objs[(obj.object_kind, sym)].append(oid)
    symbol_collisions = {f"{k[0]}:{k[1]}": v for k, v in sym_to_objs.items() if len(v) > 1}
    if symbol_collisions:
        smells.append("duplicate_display_symbol")

    doubled_nouns = [t for t in [*texts, *scene_texts] if _DOUBLED_NOUN_RE.search(t)]
    if doubled_nouns:
        smells.append("doubled_vietnamese_noun")
    doubled_proj_prefixes = [t for t in [*texts, *scene_texts] if re.search(r"đoạn vuông góc ([A-Z])\1[A-Z]", t)]
    if doubled_proj_prefixes:
        smells.append("doubled_projection_segment_prefix")

    s_sym = 1 if leaks else (2 if symbol_collisions else (3 if generic_syms else 4))

    generic_texts = [st.step_id for st in non_init_steps if st.learner_text.endswith("và kiểm chứng điều kiện tồn tại.")]
    missing_why = [st.step_id for st in non_init_steps if not any(m in st.learner_text.lower() for m in _WHY_MARKERS)]
    if generic_texts:
        smells.append("generic_fallback_learner_text")
    if missing_why:
        smells.append("missing_why_rationale")
    if not non_init_steps:
        s_why = 3
    else:
        good_ratio = (len(non_init_steps) - len(generic_texts) - len(missing_why)) / len(non_init_steps)
        s_why = 4 if good_ratio >= 0.99 else (3 if good_ratio >= 0.75 else (2 if good_ratio >= 0.4 else 1))

    goal_steps = [st for st in pres.steps if st.action_type == "MEASURE_GOAL"]
    if pres.steps and pres.steps[0].action_type == "INIT_GIVEN" and len(pres.steps[0].object_ids) > 8:
        smells.append("generic_init_bundle")
    s_goal = 4 if (bool(goal_steps) and all(bool(st.prerequisite_steps) for st in goal_steps)) else 2

    bad_goal_readouts = [
        st.learner_text for st in goal_steps
        if any(tok in st.learner_text for tok in ("kết quả section:", "kết quả intersection_line:", "ln(", "pt("))
    ]
    if bad_goal_readouts:
        smells.append("non_scalar_goal_readout_leak")

    used_ops = [n.producing_operation_id for n in pg.nodes if n.producing_operation_id]
    # Check composite blackbox without substeps in presentation_graph
    undecomposed_sec_sphere = []
    undecomposed_other_composite = []
    for n in pg.nodes:
        if n.producing_operation_id in ("op.polyhedron_plane_section", "op.circumscribed_sphere_polyhedron"):
            related_steps = [st for st in pres.steps if n.node_id in st.construction_graph_refs]
            if len(related_steps) < 2:
                undecomposed_sec_sphere.append(n.producing_operation_id)
        elif n.producing_operation_id in _COMPOSITE_BLACKBOX_OPS:
            related_steps = [st for st in pres.steps if n.node_id in st.construction_graph_refs]
            if len(related_steps) < 2:
                undecomposed_other_composite.append(n.producing_operation_id)
    undecomposed_blackbox = undecomposed_sec_sphere + undecomposed_other_composite
    if undecomposed_sec_sphere:
        smells.append("undecomposed_section_or_circumsphere")
    if undecomposed_other_composite:
        smells.append("composite_other_single_step")
    if any("chart_metric" in t or "gram" in t.lower() for t in texts):
        s_thpt = 2
        smells.append("coordinate_gram_terminology_leak")
    elif len(undecomposed_blackbox) >= 2:
        s_thpt = 2
    elif len(undecomposed_blackbox) == 1:
        s_thpt = 3
    else:
        s_thpt = 4

    pres_valid = validate_presentation_step_graph(pg, pres)
    vis_ok = len(fsteps) == len(pres.steps) and len(fsteps) >= 2
    if vis_ok:
        for i in range(1, len(fsteps)):
            if not set(fsteps[i - 1]["visible_ids"]).issubset(set(fsteps[i]["visible_ids"])):
                vis_ok = False
                break
    if not vis_ok or not pres_valid.get("valid"):
        smells.append("scene3d_step_mismatch_or_non_monotonic")
    s_vis = 4 if (vis_ok and pres_valid.get("valid")) else 2

    # Wrong triangle/base naming check ("đáy ABCD" when solid is triangular pyramid S.ABC or prism ABC.)
    solid_obj = next((o for o in pg.objects.values() if o.object_kind == "solid"), None)
    wrong_day_abcd = False
    if solid_obj is not None:
        base_v = (solid_obj.metadata or {}).get("base_vertices") or []
        is_tri_base = len(base_v) == 3 or (
            not base_v and (
                (solid_obj.label or "").endswith(".ABC")
                or (solid_obj.label or "").startswith("ABC.")
                or (solid_obj.label or "") == "OABC"
            )
        )
        if is_tri_base and any("đáy ABCD" in t for t in [*texts, *scene_texts]):
            wrong_day_abcd = True
            smells.append("wrong_base_abcd_on_triangle")

    total = s_math + s_seq + s_nec + s_sym + s_why + s_goal + s_thpt + s_vis
    return {
        "total_score": total,
        "max_score": 32,
        "smells": smells,
        "criteria": {
            "math_correctness": s_math,
            "sequence_logic": s_seq,
            "step_necessity": s_nec,
            "symbol_clarity": s_sym,
            "why_explanation": s_why,
            "goal_linkage": s_goal,
            "thpt_curriculum_fit": s_thpt,
            "scene3d_visual_traceability": s_vis,
        },
        "pres_steps": len(pres.steps),
        "formation_steps": len(fsteps),
        "symbol_collisions": symbol_collisions,
        "doubled_noun_count": len(doubled_nouns),
        "doubled_proj_prefix_count": len(doubled_proj_prefixes),
        "generic_fallback_text_count": len(generic_texts),
        "generic_fallback_symbol_count": len(generic_syms),
        "missing_why_count": len(missing_why),
        "bad_goal_readouts_count": len(bad_goal_readouts),
        "wrong_day_abcd": wrong_day_abcd,
        "undecomposed_blackbox": undecomposed_blackbox,
    }


def _run_probe(text: str, cid: str, max_plans: int = 3) -> dict[str, Any]:
    p = parse_geometry_problem_locally(text)
    if p.status != LOCAL_PARSE_COMPLETE or p.payload is None:
        return {"case_id": cid, "status": f"PARSE:{p.status}:{p.reason_code}", "plans": []}
    br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=p.payload)
    if not br.accepted or br.frame is None:
        return {"case_id": cid, "status": f"BRIDGE_REFUSED:{br.source_gate_code}", "plans": []}
    dyn = DynamicConstructionPlanner(mode="v2").plan(
        frame=br.frame,
        goal_specs=br.goal_specs,
        budget=SearchBudget(max_plans=max_plans, **SEARCH_ENGINES["optimized-s2"]),
    )
    if dyn.status != "GOAL_VERIFIED" or not dyn.plans:
        return {
            "case_id": cid,
            "status": f"PLANNER:{dyn.status}:{dyn.failure_code}",
            "plans": [],
        }
    bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
    return {
        "case_id": cid,
        "status": dyn.status,
        "plans": [
            {
                "answer": pl.answer,
                "nodes": [
                    {
                        "id": n.node_id,
                        "type": n.node_type,
                        "op": n.producing_operation_id,
                        "inputs": list(n.input_object_ids),
                        "reused": list(n.geometry_context.get("reused_objects") or []),
                    }
                    for n in pl.proof_graph.nodes
                ],
                "steps": [st.learner_text for st in pl.presentation_graph.steps],
                "method_label": bundle["plans"][i].get("method_label"),
                "step_count": bundle["plans"][i].get("step_count"),
            }
            for i, pl in enumerate(dyn.plans)
        ],
    }


def main() -> None:
    t_start = time.perf_counter()
    dev_cases, eval_cases = wave2_eval._build_dev_and_eval_cases()
    hist_96 = list(wave2_eval.WAVE1_CASES) + list(dev_cases) + list(eval_cases)
    c42_data = json.loads(CORPUS_42_PATH.read_text(encoding="utf-8"))
    cases_42 = list(c42_data["cases"])
    all_138 = [(c, "hist_96") for c in hist_96] + [(c, "new_42") for c in cases_42]

    planner = DynamicConstructionPlanner(mode="v2")
    s2_flags = SEARCH_ENGINES["optimized-s2"]

    rows: list[dict[str, Any]] = []
    oracle_total_steps = 0
    oracle_passed_plans = 0
    oracle_total_plans = 0
    l4_passed_plans = 0
    dup_geom_warnings_total = 0

    smell_counts = Counter()
    rubric_scores: list[int] = []
    doubled_noun_plans = 0
    doubled_proj_prefix_plans = 0
    dup_symbol_plans = 0
    wrong_day_abcd_plans = 0
    bad_goal_readout_plans = 0
    generic_text_steps_total = 0
    missing_why_steps_total = 0
    undecomposed_blackbox_plans = 0
    multiplan_cases_total = 0
    multiplan_all_distinct_labels = 0
    step_count_mismatch_plans = 0

    for c, corpus_tag in all_138:
        cid = c["id"]
        text = c["text"]
        exp_neg = bool(c.get("expect_refused")) or (c.get("expected_behavior") == "NEGATIVE_REFUSE")
        parsed = parse_geometry_problem_locally(text)

        hyb_status = None
        hyb_ans = None
        prod_route_verified = False
        if parsed.status == LOCAL_PARSE_COMPLETE and parsed.payload is not None:
            tf = bridge_v2(parsed.payload)
            hyb = run_fact_route(text, tf)
            hyb_status = hyb.status
            hyb_ans = hyb.answers.get("q1")
            if hyb.status == "SERVED":
                vc = verified_construction_for_served_result(
                    raw_facts_payload=parsed.payload,
                    problem_text=text,
                    authority=hyb,
                    case_id=cid,
                    max_plans=int(c.get("max_plans", 2)),
                    mode="experimental",
                )
                prod_route_verified = bool(
                    vc.get("status") == "ATTACHED"
                    and (vc.get("dynamic_construction") or {}).get("answer_agreement") == EQUIVALENT
                )

        if parsed.status != LOCAL_PARSE_COMPLETE or parsed.payload is None:
            rows.append({
                "id": cid, "corpus": corpus_tag, "expect_negative": exp_neg,
                "dynamic_status": f"PARSE_FAILED:{parsed.status}",
                "hybrid_status": hyb_status, "product_route_verified": False,
                "verdict": "TRUE_SAFE_REFUSAL" if exp_neg else "CAPABILITY_GAP_PARSER",
            })
            continue

        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=text, raw_facts_payload=parsed.payload)
        if not br.accepted or br.frame is None:
            rows.append({
                "id": cid, "corpus": corpus_tag, "expect_negative": exp_neg,
                "dynamic_status": f"BRIDGE_REFUSED:{br.source_gate_code}",
                "hybrid_status": hyb_status, "product_route_verified": prod_route_verified,
                "verdict": "TRUE_SAFE_REFUSAL" if exp_neg else "CAPABILITY_GAP_BRIDGE",
            })
            continue

        dyn = planner.plan(
            frame=br.frame,
            goal_specs=br.goal_specs,
            budget=SearchBudget(max_plans=int(c.get("max_plans", 2)), **s2_flags),
        )
        if dyn.status != "GOAL_VERIFIED" or not dyn.plans:
            rows.append({
                "id": cid, "corpus": corpus_tag, "expect_negative": exp_neg,
                "dynamic_status": dyn.status, "failure_code": dyn.failure_code,
                "hybrid_status": hyb_status, "product_route_verified": prod_route_verified,
                "verdict": "TRUE_SAFE_REFUSAL" if exp_neg else f"CAPABILITY_GAP:{dyn.status}",
            })
            continue

        bundle = compile_multiplan_scene3d_bundle(br.frame, dyn.plans)
        if len(dyn.plans) >= 2:
            multiplan_cases_total += 1
            labels = [str(p.get("method_label") or "") for p in bundle["plans"]]
            if len(set(labels)) == len(labels) and all(labels):
                multiplan_all_distinct_labels += 1

        exp_ok = wave2_eval._check_expected_answer(dyn.plans[0].answer, c)
        all_oracle_ok = True
        for i, pl in enumerate(dyn.plans):
            sc = bundle["plans"][i]["scene3d"]
            ora = independent_oracle_verify_plan(pl, br.frame)
            l4 = verify_full_proof_and_scene(pl.proof_graph, br.frame.chart_metric, sc)
            ped = audit_plan_pedagogy_and_sync(pl, br.frame, sc, ora)

            oracle_total_plans += 1
            oracle_total_steps += ora["checked_steps_count"]
            if ora["oracle_passed"]:
                oracle_passed_plans += 1
            else:
                all_oracle_ok = False
            if l4.passed:
                l4_passed_plans += 1
            if ora["warning_count"] > 0:
                dup_geom_warnings_total += 1

            rubric_scores.append(ped["total_score"])
            for sm in ped["smells"]:
                smell_counts[sm] += 1
            if ped["doubled_noun_count"] > 0:
                doubled_noun_plans += 1
            if ped["doubled_proj_prefix_count"] > 0:
                doubled_proj_prefix_plans += 1
            if ped["symbol_collisions"]:
                dup_symbol_plans += 1
            if ped["wrong_day_abcd"]:
                wrong_day_abcd_plans += 1
            if ped["bad_goal_readouts_count"] > 0:
                bad_goal_readout_plans += 1
            generic_text_steps_total += ped["generic_fallback_text_count"]
            missing_why_steps_total += ped["missing_why_count"]
            if ped["undecomposed_blackbox"]:
                undecomposed_blackbox_plans += 1
            if bundle["plans"][i].get("step_count") != ped["formation_steps"] or ped["pres_steps"] != ped["formation_steps"]:
                step_count_mismatch_plans += 1

        verdict = "FALSE_ACCEPT" if exp_neg else ("SOLVED_AND_VERIFIED" if (exp_ok and all_oracle_ok) else "MATH_MISMATCH")
        rows.append({
            "id": cid,
            "corpus": corpus_tag,
            "expect_negative": exp_neg,
            "dynamic_status": dyn.status,
            "dynamic_answer": dyn.plans[0].answer,
            "plan_count": len(dyn.plans),
            "hybrid_status": hyb_status,
            "hybrid_answer": hyb_ans,
            "product_route_verified": prod_route_verified,
            "oracle_passed": all_oracle_ok,
            "verdict": verdict,
        })

    # Session 2 Specific Regression Probes (All 8 Exp-B Premise Reuse Probes)
    exp_b_specs = [
        (
            "EXP-B1_circumsphere_SD_midpoint_M",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
            lambda wp: bool(wp["plans"] and any(n["op"] == "op.plane_through_point_perp_line" and "M" in n["inputs"] for n in wp["plans"][0]["nodes"])),
        ),
        (
            "EXP-B1b_dihedral_BC_midpoint_M",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = 3a. Gọi M là trung điểm của BC. Tính góc nhị diện [S, BC, A].",
            lambda wp: bool(
                wp["plans"]
                and any(n["op"] == "op.construct_dihedral_linear_angle" and "M" in n["inputs"] for p in wp["plans"] for n in p["nodes"])
                and sum(1 for n in wp["plans"][0]["nodes"] if n["op"] == "op.midpoint_segment") <= 1
                and all("SSM" not in st and "xác định hình chiếu SM" not in st for p in wp["plans"] for st in p["steps"])
            ),
        ),
        (
            "EXP-B2_altitude_foot_H_dist_SCD",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi H là hình chiếu vuông góc của A lên SD. Tính khoảng cách từ A đến mặt phẳng (SCD).",
            lambda wp: bool(wp["plans"] and any(n["op"] == "op.deduce_line_perp_plane_two_lines" and ("H" in n["inputs"] or "ln_C_D" in n["inputs"]) for p in wp["plans"] for n in p["nodes"])),
        ),
        (
            "EXP-B3_base_circumcenter_O_square",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi O là tâm của hình vuông ABCD. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.",
            lambda wp: bool(wp["plans"] and "op.triangle_circumcenter" not in [n["op"] for n in wp["plans"][0]["nodes"]] and any(n["op"] == "op.line_perp_plane_through_point" and "O" in n["inputs"] for n in wp["plans"][0]["nodes"])),
        ),
        (
            "EXP-B4_orthocenter_H_given",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = a√2. Gọi H là trực tâm của tam giác ABC. Tính khoảng cách từ H đến mặt phẳng (SBC).",
            lambda wp: bool(wp["plans"] and any(n["op"] == "op.project_point_to_plane" and "H" in n["inputs"] for p in wp["plans"] for n in p["nodes"])),
        ),
        (
            "EXP-B5_right_tri_midpoint_O_AC",
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 2a, BC = 2a, SA vuông góc với đáy và SA = 2a. Gọi O là trung điểm của AC. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
            lambda wp: bool(wp["plans"] and "op.triangle_circumcenter" not in [n["op"] for n in wp["plans"][0]["nodes"]] and any(n["op"] == "op.line_perp_plane_through_point" and "O" in n["inputs"] for n in wp["plans"][0]["nodes"])),
        ),
        (
            "EXP-B6_bisector_plane_explicit_P",
            "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA, mặt phẳng (P) qua M và vuông góc với SA. Dựng thiết diện của hình chóp S.ABC cắt bởi (P).",
            lambda wp: wp["status"] == "GOAL_VERIFIED",
        ),
        (
            "EXP-B7_intersection_O_AC_BD",
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi O là giao điểm của AC và BD. Tìm giao tuyến của (SAC) và (SBD).",
            lambda wp: wp["status"] == "GOAL_VERIFIED",
        ),
    ]
    exp_b_results = {}
    for b_id, b_txt, b_fn in exp_b_specs:
        res_p = _run_probe(b_txt, b_id)
        exp_b_results[b_id] = {
            "status": res_p["status"],
            "reused": bool(b_fn(res_p)),
            "ops_plan0": [n["op"] for n in res_p["plans"][0]["nodes"] if n["type"] in ("CONSTRUCTION", "DERIVED_RELATION")] if res_p["plans"] else [],
        }

    b1b_reused = exp_b_results["EXP-B1b_dihedral_BC_midpoint_M"]["reused"]
    circ_sd_reused = exp_b_results["EXP-B1_circumsphere_SD_midpoint_M"]["reused"]

    # Read-only baseline metrics from D:\tmp for exact Before/After comparison
    base_prod = json.loads((BASELINE_TMP_DIR / "PRODUCT_ROUTE_BOUNDARY_AUDIT.json").read_text(encoding="utf-8"))
    base_ped = json.loads((BASELINE_TMP_DIR / "PEDAGOGICAL_QUALITY_SCORECARD.json").read_text(encoding="utf-8"))
    base_math = json.loads((BASELINE_TMP_DIR / "MATHEMATICAL_STEP_CORRECTNESS.json").read_text(encoding="utf-8"))
    auth_inv = json.loads(
        (WORKTREE / "docs" / "evaluation" / "geometry" / "runs" / "session2-final-evidence-reconciliation" / "AUTHORITATIVE_OPERATOR_INVENTORY.json").read_text(encoding="utf-8")
    )

    pos_rows = [r for r in rows if not r["expect_negative"]]
    neg_rows = [r for r in rows if r["expect_negative"]]
    solved_pos = [r for r in pos_rows if r["verdict"] == "SOLVED_AND_VERIFIED"]
    safe_neg = [r for r in neg_rows if r["verdict"] == "TRUE_SAFE_REFUSAL"]
    aud_d03 = next(r for r in rows if r["id"] == "AUD-D03")
    aud_s05 = next(r for r in rows if r["id"] == "AUD-S05")
    dyn_only_ids = [r["id"] for r in solved_pos if not r.get("product_route_verified")]

    mean_ped = round(sum(rubric_scores) / max(1, len(rubric_scores)), 2)

    closure = {
        "schema_version": "dynamic-construction-correctness-closure/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "allow_live_ai": os.environ["ALLOW_LIVE_AI"],
        "advisor_mode": os.environ["AXO_MODEL2_ADVISOR_MODE"],
        "corpus_counts": {"total": len(rows), "hist_96": 96, "new_42": 42, "positive": len(pos_rows), "negative": len(neg_rows)},
        "before_baseline_read_only": {
            "source_dir": str(BASELINE_TMP_DIR),
            "dynamic_construction_verified": (base_prod.get("flag_totals_across_138") or {}).get("DYNAMIC_CONSTRUCTION_VERIFIED"),
            "product_route_verified": (base_prod.get("flag_totals_across_138") or {}).get("PRODUCT_ROUTE_VERIFIED"),
            "dynamic_only_verified": (base_prod.get("flag_totals_across_138") or {}).get("DYNAMIC_ONLY_VERIFIED"),
            "hybrid_contract_mismatches": [
                *(base_prod.get("four_hybrid_contract_mismatches") or []),
                *(base_prod.get("new_42_hybrid_mismatches") or []),
            ],
            "new_42_capability_gaps": base_prod.get("new_42_capability_gaps") or [],
            "pedagogical_mean_score_32": base_ped.get("mean_score_out_of_32"),
            "pedagogical_smells": base_ped.get("smell_frequency"),
            "oracle_plans_passed": base_math.get("plans_passed_independent_oracle"),
            "oracle_steps_replayed": base_math.get("total_steps_replayed"),
        },
        "after_post_fix": {
            "dynamic_construction_verified": len(solved_pos),
            "negative_safe_refusals": len(safe_neg),
            "false_accepts": len([r for r in neg_rows if r["verdict"] == "FALSE_ACCEPT"]),
            "math_mismatches": len([r for r in pos_rows if r["verdict"] == "MATH_MISMATCH"]),
            "remaining_capability_gaps": [r["id"] for r in pos_rows if r["verdict"].startswith("CAPABILITY_GAP")],
            "dynamic_only_verified_count": len(dyn_only_ids),
            "dynamic_only_verified_ids": dyn_only_ids,
            "aud_d03_status": aud_d03,
            "aud_s05_status": aud_s05,
            "product_route_verified": sum(1 for r in rows if r.get("product_route_verified")),
            "oracle_total_plans": oracle_total_plans,
            "oracle_passed_plans": oracle_passed_plans,
            "oracle_total_steps": oracle_total_steps,
            "l4_verifier_passed_plans": l4_passed_plans,
            "duplicate_canonical_geometry_plan_warnings": dup_geom_warnings_total,
        },
        "pedagogical_and_ui_closure": {
            "total_evaluated_plans": oracle_total_plans,
            "mean_total_score_32": mean_ped,
            "min_total_score_32": min(rubric_scores) if rubric_scores else 0,
            "smell_counts": dict(smell_counts),
            "doubled_noun_plans": doubled_noun_plans,
            "doubled_proj_prefix_plans": doubled_proj_prefix_plans,
            "duplicate_display_symbol_plans": dup_symbol_plans,
            "wrong_day_abcd_plans": wrong_day_abcd_plans,
            "non_scalar_goal_readout_plans": bad_goal_readout_plans,
            "generic_fallback_text_steps": generic_text_steps_total,
            "missing_why_steps": missing_why_steps_total,
            "undecomposed_blackbox_plans": undecomposed_blackbox_plans,
            "step_count_mismatch_plans": step_count_mismatch_plans,
            "multiplan_cases_total": multiplan_cases_total,
            "multiplan_all_distinct_labels": multiplan_all_distinct_labels,
        },
        "session2_premise_reuse_closure": {
            "EXP_B1b_dihedral_midpoint_M_reused": b1b_reused,
            "EXP_B1_circumsphere_SD_midpoint_M_reused": circ_sd_reused,
            "all_8_exp_b_probes": exp_b_results,
            "reused_count": sum(1 for v in exp_b_results.values() if v["reused"]),
            "total_probes": len(exp_b_results),
        },
        "registry_operator_inventory": {
            "registry_33_function_count": auth_inv["counts"]["registry_33_count"],
            "dynamic_operator_count": len(OPERATOR_IDS),
            "deferred_registry_ops_count": auth_inv["counts"]["contract_compliance"]["counts_by_decision"]["DEFER_PROPOSE_REGISTRY_ADDITION"],
            "deferred_registry_ops_ids": [op["operator_id"] for op in auth_inv["wave2_proposal_reconciliation"]["authoritative_9_deferred_operators"]],
            "supported_goal_kinds_excluding_unsupported": len(SUPPORTED_GOAL_KINDS - {"unsupported_goal"}),
            "feature_dim": FEATURE_DIM,
            "operator_contract_hash": operator_contract_hash(),
        },
        "elapsed_sec": round(time.perf_counter() - t_start, 2),
        "cases": rows,
    }

    regression = {
        "schema_version": "session2-geometry-regression-acceptance/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "operator_contract_compliance": verify_operator_contract_compliance(),
        "hist_96": {
            "positive_solved": sum(1 for r in rows if r["corpus"] == "hist_96" and not r["expect_negative"] and r["verdict"] == "SOLVED_AND_VERIFIED"),
            "positive_total": sum(1 for r in rows if r["corpus"] == "hist_96" and not r["expect_negative"]),
            "negative_refused": sum(1 for r in rows if r["corpus"] == "hist_96" and r["expect_negative"] and r["verdict"] == "TRUE_SAFE_REFUSAL"),
            "negative_total": sum(1 for r in rows if r["corpus"] == "hist_96" and r["expect_negative"]),
        },
        "new_42": {
            "positive_solved": sum(1 for r in rows if r["corpus"] == "new_42" and not r["expect_negative"] and r["verdict"] == "SOLVED_AND_VERIFIED"),
            "positive_total": sum(1 for r in rows if r["corpus"] == "new_42" and not r["expect_negative"]),
            "negative_refused": sum(1 for r in rows if r["corpus"] == "new_42" and r["expect_negative"] and r["verdict"] == "TRUE_SAFE_REFUSAL"),
            "negative_total": sum(1 for r in rows if r["corpus"] == "new_42" and r["expect_negative"]),
            "aud_d03_fixed": aud_d03["verdict"] == "SOLVED_AND_VERIFIED",
            "aud_s05_remaining_gap": aud_s05["verdict"],
        },
        "oracle_100pct": oracle_passed_plans == oracle_total_plans and oracle_total_plans > 0,
        "l4_100pct": l4_passed_plans == oracle_total_plans and oracle_total_plans > 0,
        "exp_b1b_closed": b1b_reused,
        "circumsphere_sd_priority_ok": circ_sd_reused,
    }

    (RUN_DIR / "CONSTRUCTION_CORRECTNESS_CLOSURE.json").write_text(json.dumps(closure, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (RUN_DIR / "GEOMETRY_REGRESSION_ACCEPTANCE.json").write_text(json.dumps(regression, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "pos_solved": f"{len(solved_pos)}/{len(pos_rows)}",
        "neg_refused": f"{len(safe_neg)}/{len(neg_rows)}",
        "aud_d03": aud_d03["verdict"],
        "aud_s05": aud_s05["verdict"],
        "oracle": f"{oracle_passed_plans}/{oracle_total_plans} ({oracle_total_steps} steps)",
        "l4": f"{l4_passed_plans}/{oracle_total_plans}",
        "mean_ped_32": mean_ped,
        "smells": dict(smell_counts),
        "dup_geom_warns": dup_geom_warnings_total,
        "b1b_reused": b1b_reused,
        "circ_sd_reused": circ_sd_reused,
        "distinct_labels": f"{multiplan_all_distinct_labels}/{multiplan_cases_total}",
        "elapsed_s": closure["elapsed_sec"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
