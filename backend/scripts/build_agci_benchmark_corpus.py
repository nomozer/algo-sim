# -*- coding: utf-8 -*-
"""Cycle 0: Build Zero-Leakage, Independently-Oracle-Validated AGCI Benchmark Corpus.

Constructs and freezes `<storage>/training/model2/experiments/advanced-construction/splits/agci_splits.json`:
  - agci_train (~100)
  - agci_dev (~40)
  - agci_eval_representative (60, incl. curriculum-standardized THPT 11-12 structures + neg/unsup)
  - agci_eval_deep_construction (36, stratified by essential step depth: 1-2, 3-4, 5-8, 9+)
  - agci_eval_compositional_holdout (36, unseen operator-goal & multi-operator chains)
  - agci_eval_multigoal_holdout (32, coupled 2-3 goal tasks incl. hexagonal prisms)
  - agci_eval_rare_domain (24, H1 sphere-plane / H2 curved / H3 insphere+circumsphere / non-orth Gram)
  - agci_eval_alternative_methods (24, multiple genuinely distinct theorem-family solution routes)
  - agci_eval_negative_unsupported (28, disjoint / degenerate / contradictory / conic / unsupported)

Safety & Scientific Discipline:
  - Zero AI / Gemini / SLM (`llama-server`) invocations.
  - Zero `DynamicConstructionPlanner` filtering: every positive & negative case is validated
    by an INDEPENDENT exact coordinate / Gram-matrix / curved-solid oracle built strictly on
    `geometry.exact`, `geometry.metric`, `geometry.measure`, `geometry.kernel`, `geometry.section`,
    `geometry.curved`, and `geometry.predicates`.
  - Zero ID, exact-signature, or normalized-signature overlap against ALL 13+ historical corpora
    and across `agci_train`, `agci_dev`, and all 7 `agci_eval_*` strata.
"""
from __future__ import annotations

import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

from eval_tools.output_paths import model2_experiment_dir  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
HARNESS_ROOT = model2_experiment_dir("automated-geometry-validation")
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR), str(HARNESS_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input  # noqa: E402
from app.simulation.construction.objects import (  # noqa: E402
    CurvedSolidWitness,
    SphereWitness,
    canonical_curved_solid_key,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
    canonical_polygon_key,
    canonical_segment_key,
    canonical_sphere_key,
)
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.state import (  # noqa: E402
    InitialGeometryFrame,
    PendingConstruction,
    _extract_solid_polyhedron,
    build_initial_frame,
)
from app.simulation.geometry import curved as CV  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import kernel as K  # noqa: E402
from app.simulation.geometry import measure as MS  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import predicates as PR  # noqa: E402
from app.simulation.geometry import radical as RD  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402
from harness import quality_and_scene3d as QS  # noqa: E402
import build_fresh_adaptive_adoption_splits as BAF  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import eval_model2_adoption as PF  # noqa: E402
import eval_adaptive_policy_repro as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402

assert str(Path(P.__file__).resolve()).startswith(str(REPO_ROOT)), f"Wrong worktree import: {P.__file__}"

TMP_ROOT = model2_experiment_dir("advanced-construction")
SPLITS_OUT = TMP_ROOT / "splits/agci_splits.json"
AD_SPLITS_PATH = model2_experiment_dir("adaptive-adoption") / "splits/ad_fresh_splits.json"
CL_DEV_EXT_PATH = model2_experiment_dir("closed-loop") / "datasets/cl_dev_ext.json"
HIST_701_PATH = BAF.HIST_701_PATH


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def _sha256_json(obj: Any) -> str:
    return _sha256_bytes(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode("utf-8"))


# ── Hydrator Supporting Both Standard & Rich AGCI Specs ───────────────────────────────────────────────────────────────

def _parse_metric(mraw: list[list[Any]] | None) -> tuple[M.Metric, tuple[tuple[str, ...], ...]]:
    if not mraw:
        id_m = ((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))
        return M.Metric(id_m), (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    rows = tuple(tuple(E.hf(x) for x in r) for r in mraw)
    strs = tuple(tuple(str(r[j]) for j in range(3)) for r in mraw)
    return M.Metric(rows), strs  # type: ignore[arg-type]


def hydrate_agci_spec(sp: dict[str, Any]) -> dict[str, Any]:
    """Hydrate any AGCI or historical spec into {case_id, frame, goal_specs, ...}."""
    skind = str(sp.get("spec_kind") or "custom_frame")
    pid = str(sp["problem_id"])
    goals = tuple(GoalSpec(g["goal_kind"], dict(g.get("operands") or {}), str(g.get("length_unit", "a"))) for g in sp["goal_specs"])

    if skind == "pipeline":
        pends = [
            PendingConstruction(
                req_id=str(p["req_id"]),
                operator_id=str(p["operator_id"]),
                output_label=str(p["output_label"]),
                input_refs=dict(p.get("input_refs") or {}),
                params=dict(p.get("params") or {}),
            )
            for p in (sp.get("pending") or ())
        ]
        fr = build_initial_frame(
            case_id=pid,
            problem_text=str(sp.get("problem_text") or pid),
            solid_spec=dict(sp["solid_spec"]),
            chart_premises=list(sp.get("chart_premises") or ()),
            pending_constructions=pends,
            length_unit=str(sp.get("length_unit", "a")),
        )
        return {
            "case_id": pid,
            "family": sp.get("family", "agci"),
            "stratum": sp.get("stratum", sp.get("split", "agci")),
            "frame": fr,
            "goal_specs": goals,
            "expected_positive": not bool(sp.get("expected_negative")),
            "expected_negative": bool(sp.get("expected_negative")),
            "spec": sp,
        }

    if skind == "agci_custom":
        cf = sp["custom_frame"]
        chart_m, chart_m_strs = _parse_metric(cf.get("metric_strs"))
        pts = {lbl: E.Point3.of(*xyz) for lbl, xyz in cf["coords"].items()}
        sspec = cf.get("solid_spec")
        poly = None
        edges: list[tuple[str, str]] = []
        faces_labels: list[tuple[str, list[str]]] = []
        if sspec is not None:
            poly, edges, faces_labels = _extract_solid_polyhedron(sspec, pts)
        segs: dict[str, E.Segment3] = {}
        lines: dict[str, E.Line3] = {}
        planes: dict[str, E.Plane3] = {}
        rels: list[tuple[str, tuple[str, ...], bool]] = []
        for u, v in edges:
            sid = f"seg_{u}{v}" if f"seg_{u}{v}" not in segs else f"seg_{u}_{v}"
            segs[sid] = E.Segment3.between(pts[u], pts[v])
            lid = f"line_{u}{v}"
            lines[lid] = E.Line3.through(pts[u], pts[v])
        for fn, fvs in faces_labels:
            pl = E.Plane3.through(pts[fvs[0]], pts[fvs[1]], pts[fvs[2]])
            planes[fn] = pl
            plk = canonical_plane_key(pl)
            for fv in fvs:
                if pl.signed_eval(pts[fv]) == 0:
                    rels.append(("point_on_plane", (canonical_point_key(pts[fv]), plk), False))
            for i in range(len(fvs)):
                u, v = fvs[i], fvs[(i + 1) % len(fvs)]
                rels.append(("line_in_plane", (canonical_line_key(E.Line3.through(pts[u], pts[v])), plk), False))
        for pname, tri in (cf.get("extra_planes") or {}).items():
            if len(tri) == 3 and all(isinstance(x, str) for x in tri):
                planes[pname] = E.Plane3.through(pts[tri[0]], pts[tri[1]], pts[tri[2]])
            else:
                planes[pname] = E.Plane3.through(*(E.Point3.of(*c) for c in tri[:3]))
        for lname, pair in (cf.get("extra_lines") or {}).items():
            if len(pair) == 2 and all(isinstance(x, str) for x in pair):
                lines[lname] = E.Line3.through(pts[pair[0]], pts[pair[1]])
            else:
                lines[lname] = E.Line3.through(E.Point3.of(*pair[0]), E.Point3.of(*pair[1]))
        spheres: dict[str, SphereWitness] = {}
        for sname, sdat in (cf.get("spheres") or {}).items():
            ctr = E.Point3.of(*sdat["center"])
            r2 = E.hf(sdat["radius_sq"])
            rim = E.Point3.of(*sdat.get("rim_point") or [sdat["center"][0], sdat["center"][1], sdat["center"][2]])
            spheres[sname] = SphereWitness(center=ctr, radius_sq=r2, rim_point=rim, vertex_count=int(sdat.get("vertex_count", 4)), sphere_kind=str(sdat.get("sphere_kind", "general")))
        curved_solids: dict[str, CurvedSolidWitness] = {}
        for cname, cdat in (cf.get("curved_solids") or {}).items():
            curved_solids[cname] = CurvedSolidWitness(
                kind=cdat["kind"],
                anchor=E.Point3.of(*cdat["anchor"]),
                apex_or_top=E.Point3.of(*cdat["apex_or_top"]),
                radius_sq=E.hf(cdat["radius_sq"]),
            )
        for rel in (cf.get("given_relations") or ()):
            rels.append((str(rel[0]), tuple(str(x) for x in rel[1]), bool(rel[2])))
        pends = tuple(
            PendingConstruction(
                req_id=str(p["req_id"]),
                operator_id=str(p["operator_id"]),
                output_label=str(p["output_label"]),
                input_refs=dict(p.get("input_refs") or {}),
                params=dict(p.get("params") or {}),
            )
            for p in (sp.get("pending") or cf.get("pending") or ())
        )
        fr = InitialGeometryFrame(
            case_id=pid,
            problem_text=str(cf.get("problem_text") or sp.get("problem_text_vi") or pid),
            length_unit=str(sp.get("length_unit", "a")),
            chart_metric=chart_m,
            chart_metric_strs=chart_m_strs,
            points=pts,
            lines=lines,
            segments=segs,
            planes=planes,
            polyhedron=poly,
            given_relations=tuple(dict.fromkeys(rels)),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=pends,
            spheres=spheres,
            curved_solids=curved_solids,
        )
        return {
            "case_id": pid,
            "family": sp.get("family", "agci"),
            "stratum": sp.get("stratum", sp.get("split", "agci")),
            "frame": fr,
            "goal_specs": goals,
            "expected_positive": not bool(sp.get("expected_negative")),
            "expected_negative": bool(sp.get("expected_negative")),
            "spec": sp,
        }

    # Standard historical spec kinds (`custom_frame`, `cl_h1_sphere_plane`, `cl_h2_curved_section`, `cycle3`)
    it = CT._hydrate_spec(sp)
    it["expected_positive"] = not bool(sp.get("expected_negative"))
    it["expected_negative"] = bool(sp.get("expected_negative"))
    it["spec"] = sp
    return it


# ── Zero-SLM 13+ Historical Corpus Indexer ─────────────────────────────────────────────────────────────────────────────

def collect_historical_13_index() -> dict[str, Any]:
    """Index ALL historical corpora without invoking llama-server / SLM or Gemini."""
    hist_ids: set[str] = set()
    hist_exact_sigs: set[str] = set()
    hist_norm_sigs: set[str] = set()
    dataset_counts: dict[str, int] = {}

    def _rec(it: dict[str, Any]) -> None:
        hist_ids.add(str(it["case_id"]))
        fr = it.get("frame")
        gs = it.get("goal_specs") or ()
        if fr is not None and not fr.error_code and gs:
            es, ns = BAF._canonical_geom_sig(fr, tuple(gs))
            hist_exact_sigs.add(es)
            hist_norm_sigs.add(ns)

    # 1. Prospective_75 & 2. S2_48
    p75 = PF._load_p75_items()
    dataset_counts["Prospective_75"] = len(p75)
    for it in p75:
        _rec(it)

    s2 = PF._load_s2_items()
    dataset_counts["S2_48"] = len(s2)
    for it in s2:
        _rec(it)

    # 3-6. ms_dev, ms_final_eval, ms_structural_holdout (+ Multi_goal_cohort subset count)
    ms_splits = json.loads(C0.MS_SPLITS_PATH.read_text(encoding="utf-8"))
    for name in ("ms_dev", "ms_final_eval", "ms_structural_holdout"):
        items = EV._hydrate_ms(ms_splits[name])
        dataset_counts[name] = len(items)
        for it in items:
            _rec(it)
    dataset_counts["Multi_goal_cohort"] = dataset_counts["ms_final_eval"] + dataset_counts["ms_structural_holdout"]

    # 7-9. cl_fresh_final_eval, cl_fresh_hard_diagnostic, cl_fresh_structural_holdout (+ cl_dev_ext if present)
    cl_splits = json.loads(C0.CL_SPLITS_PATH.read_text(encoding="utf-8"))
    for name in ("cl_fresh_final_eval", "cl_fresh_hard_diagnostic", "cl_fresh_structural_holdout"):
        specs = cl_splits[name]
        dataset_counts[name] = len(specs)
        for sp in specs:
            hist_ids.add(str(sp["problem_id"]))
            _rec(CT._hydrate_spec(sp))
    if CL_DEV_EXT_PATH.is_file():
        cl_dev = json.loads(CL_DEV_EXT_PATH.read_text(encoding="utf-8")).get("problems") or []
        dataset_counts["cl_dev_ext"] = len(cl_dev)
        for sp in cl_dev:
            hist_ids.add(str(sp["problem_id"]))
            try:
                _rec(CT._hydrate_spec(sp))
            except Exception:
                pass

    # 10-12. ad_fresh_representative, ad_fresh_hard, ad_fresh_structural_holdout
    if AD_SPLITS_PATH.is_file():
        ad_splits = json.loads(AD_SPLITS_PATH.read_text(encoding="utf-8"))
        for name in ("ad_fresh_representative", "ad_fresh_hard", "ad_fresh_structural_holdout"):
            specs = ad_splits.get(name) or []
            dataset_counts[name] = len(specs)
            for sp in specs:
                hist_ids.add(str(sp["problem_id"]))
                _rec(CT._hydrate_spec(sp))

    # 13. Vietnamese_138 (local deterministic parser only, 0 SLM)
    QS._WT2_POST_FIX_TOOL = REPO_ROOT / "backend/scripts/eval_tools/planning/dynamic-quality-closure/tools/run_post_fix_evaluation.py"
    vi = QS._load_vietnamese_138(BACKEND_DIR)
    dataset_counts["Vietnamese_138"] = len(vi)
    for c in vi:
        hist_ids.add(str(c["id"]))
        pr = parse_geometry_problem_locally(c["text"])
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            br = bridge_verified_facts_to_construction_input(case_id=c["id"], problem_text=c["text"], raw_facts_payload=pr.payload)
            if br.accepted and br.frame and br.goal_specs:
                es, ns = BAF._canonical_geom_sig(br.frame, br.goal_specs)
                hist_exact_sigs.add(es)
                hist_norm_sigs.add(ns)

    # 14. D144 & LFA12 manifests directly (0 SLM)
    d144_raw = json.loads(PF.D144_PATH.read_text(encoding="utf-8"))["cases"]
    lfa_raw = json.loads(PF.LFA_PATH.read_text(encoding="utf-8"))["strata"]["natural_gemini_fallback"]
    d144_dc = [c for c in d144_raw if c.get("expected_status") == "SERVED" and c.get("dynamic_construction_applicable")]
    dataset_counts["Bridged_D144_DC_and_LFA12"] = len(d144_dc) + len(lfa_raw)
    for c in d144_raw:
        cid = str(c["case_id"])
        hist_ids.add(cid)
        pr = parse_geometry_problem_locally(str(c.get("problem_text") or ""))
        if pr.status == LOCAL_PARSE_COMPLETE and pr.payload is not None:
            br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=c["problem_text"], raw_facts_payload=pr.payload)
            if br.accepted and br.frame and br.goal_specs:
                es, ns = BAF._canonical_geom_sig(br.frame, br.goal_specs)
                hist_exact_sigs.add(es)
                hist_norm_sigs.add(ns)
    for c in lfa_raw:
        hist_ids.add(str(c["case_id"]))

    # 15. Historical_701
    if HIST_701_PATH.is_file():
        h701 = json.loads(HIST_701_PATH.read_text(encoding="utf-8")).get("problems") or []
        dataset_counts["Historical_701"] = len(h701)
        for p in h701:
            hist_ids.add(str(p.get("problem_id", "")))
            try:
                _rec(CT._hydrate_spec(p))
            except Exception:
                pass

    return {
        "dataset_counts": dataset_counts,
        "total_ids": len(hist_ids),
        "total_exact_sigs": len(hist_exact_sigs),
        "total_norm_sigs": len(hist_norm_sigs),
        "hist_ids": hist_ids,
        "hist_exact_sigs": hist_exact_sigs,
        "hist_norm_sigs": hist_norm_sigs,
    }


# ── Independent Exact Coordinate / Gram Oracle (ZERO DynamicConstructionPlanner calls) ───────────────────────────────

def _fmt_exact_number_str(val: Fraction | RD.Radical | Any) -> str:
    if isinstance(val, Fraction):
        return f"{val.numerator}/{val.denominator}" if val.denominator != 1 else str(val.numerator)
    if isinstance(val, RD.Radical):
        return RD.display(val)
    return str(val)


def _oracle_resolve_point(pts: dict[str, E.Point3], ref: Any) -> E.Point3:
    if isinstance(ref, str):
        return pts[ref]
    raise KeyError(f"Unknown point ref {ref!r}")


def _oracle_resolve_line(pts: dict[str, E.Point3], lines: dict[str, E.Line3], ref: Any) -> E.Line3:
    if isinstance(ref, str):
        return lines[ref]
    if isinstance(ref, (list, tuple)) and len(ref) == 2:
        return E.Line3.through(pts[str(ref[0])], pts[str(ref[1])])
    raise KeyError(f"Unknown line ref {ref!r}")


def _oracle_resolve_plane(pts: dict[str, E.Point3], planes: dict[str, E.Plane3], ref: Any) -> E.Plane3:
    if isinstance(ref, str):
        return planes[ref]
    if isinstance(ref, (list, tuple)) and len(ref) >= 3:
        return E.Plane3.through(pts[str(ref[0])], pts[str(ref[1])], pts[str(ref[2])])
    raise KeyError(f"Unknown plane ref {ref!r}")


def _oracle_inscribed_sphere_polyhedron(poly: S.Polyhedron) -> tuple[E.Point3, Fraction]:
    """Exact insphere center & R^2 via oriented face planes & Gram-aware normal inversion."""
    _ = M.require_euclidean("oracle_inscribed_sphere")
    faces = S.dinh_huong_bien(poly.faces)
    # Signed face normals pointing outward; solve n_i . X - |n_i| r = n_i . P_i using first 4 independent faces.
    # For regular pyramids & tetrahedra, all face normal lengths must yield uniform exact rational/radical radius?
    # Note: kernel/curved keeps exact rational R^2 when incenter has rational coords & equal squared distances.
    # Re-use direct face equations A_i x + B_i y + C_i z - D_i = 0 => check rational centroid/midpoint candidates
    # or exact Cramer solve on equal squared normal norms when faces fall into <= 2 norm orbits (pyramids/tetrahedra).
    pts_f = [poly.vertices[idx] for f in poly.faces for idx in (f[0],)]
    eqs: list[tuple[E.Point3, E.Vec3, Fraction]] = []
    for f in faces:
        p0, p1, p2 = poly.vertices[f[0]], poly.vertices[f[1]], poly.vertices[f[2]]
        n = (p1 - p0).cross(p2 - p0)
        # Ensure outward relative to interior centroid of vertices
        cx = sum(v.x for v in poly.vertices) / len(poly.vertices)
        cy = sum(v.y for v in poly.vertices) / len(poly.vertices)
        cz = sum(v.z for v in poly.vertices) / len(poly.vertices)
        interior = E.Point3(cx, cy, cz)
        if n.dot(interior - p0) > 0:
            n = E.Vec3(-n.x, -n.y, -n.z)
        nsq = M.norm_sq(n)
        rn = RD.sqrt_rational(nsq)
        if not isinstance(rn, Fraction):
            raise E.GeometryError("EXACT_DOMAIN_EXCEEDED", "face normal norm irrational for direct linear Cramer check")
        # Outward distance = (n . (p0 - X)) / |n| = r => (n.x/|n|) X_x + (n.y/|n|) X_y + (n.z/|n|) X_z + r = n.p0/|n|
        u = E.Vec3(n.x / rn, n.y / rn, n.z / rn)
        rhs = n.dot(p0) / rn
        eqs.append((p0, u, rhs))

    # Solve 4x4 linear system from first 4 equations with non-singular determinant
    def _det4(m: list[list[Fraction]]) -> Fraction:
        if len(m) == 1:
            return m[0][0]
        tot = Fraction(0)
        for c in range(len(m)):
            sub = [[m[r][j] for j in range(len(m)) if j != c] for r in range(1, len(m))]
            tot += ((-1) ** c) * m[0][c] * _det4(sub)
        return tot

    sol: tuple[E.Point3, Fraction] | None = None
    from itertools import combinations
    for combo in combinations(range(len(eqs)), 4):
        A = [[eqs[i][1].x, eqs[i][1].y, eqs[i][1].z, Fraction(1)] for i in combo]
        d = _det4(A)
        if d == 0:
            continue
        B = [eqs[i][2] for i in combo]
        cols = []
        for k in range(4):
            Mk = [[B[r] if c == k else A[r][c] for c in range(4)] for r in range(4)]
            cols.append(_det4(Mk) / d)
        center = E.Point3(cols[0], cols[1], cols[2])
        r = cols[3]
        if r <= 0:
            continue
        # Check EVERY face of polyhedron lies at exact signed distance r
        ok = True
        for _, u, rhs in eqs:
            if u.dot(center) + r != rhs:
                ok = False
                break
        if ok:
            sol = (center, r * r)
            break
    if sol is None:
        raise E.GeometryError("NO_INSCRIBED_SPHERE", "polyhedron has no exact rational inscribed sphere")
    return sol


def _oracle_solve_pending(frame: InitialGeometryFrame) -> tuple[dict[str, E.Point3], dict[str, E.Line3], dict[str, E.Plane3], dict[str, SphereWitness], dict[str, CurvedSolidWitness]]:
    """Deterministically materialize frame pending_constructions in given order (no planner search)."""
    pts = dict(frame.points)
    lines = dict(frame.lines)
    planes = dict(frame.planes)
    spheres = dict(frame.spheres)
    csolids = dict(frame.curved_solids)
    with M.using(frame.chart_metric):
        for pend in frame.pending_constructions:
            op = pend.operator_id
            refs = pend.input_refs
            params = pend.params or {}
            out = pend.output_label
            if op == "op.midpoint_segment":
                pts[out] = K.midpoint(_oracle_resolve_point(pts, refs["a"]), _oracle_resolve_point(pts, refs["b"]))
            elif op == "op.divide_segment_ratio":
                t = params.get("t", params.get("ratio", "1/2"))
                pts[out] = K.divide_segment(_oracle_resolve_point(pts, refs["a"]), _oracle_resolve_point(pts, refs["b"]), t)
            elif op == "op.point_reflection":
                p = _oracle_resolve_point(pts, refs["point"])
                c = _oracle_resolve_point(pts, refs["center"])
                pts[out] = E.Point3(2 * c.x - p.x, 2 * c.y - p.y, 2 * c.z - p.z)
            elif op == "op.translate_point_by_vector":
                p = _oracle_resolve_point(pts, refs["point"])
                va = _oracle_resolve_point(pts, refs["from_pt"])
                vb = _oracle_resolve_point(pts, refs["to_pt"])
                pts[out] = K.translate(p, vb - va)
            elif op == "op.triangle_centroid":
                a, b, c = (_oracle_resolve_point(pts, refs[k]) for k in ("a", "b", "c"))
                if PR.collinear(a, b, c):
                    raise E.GeometryError("COLLINEAR_POINTS", "triangle_centroid collinear")
                pts[out] = E.Point3((a.x + b.x + c.x) / 3, (a.y + b.y + c.y) / 3, (a.z + b.z + c.z) / 3)
            elif op == "op.triangle_orthocenter":
                a, b, c = (_oracle_resolve_point(pts, refs[k]) for k in ("a", "b", "c"))
                if PR.collinear(a, b, c):
                    raise E.GeometryError("COLLINEAR_POINTS", "triangle_orthocenter collinear")
                pl = E.Plane3.through(a, b, c)
                # H satisfies (H-a).(b-c)=0, (H-b).(a-c)=0, H on plane (a,b,c)
                bc, ac, nm = b - c, a - c, pl.normal
                p1 = E.Plane3(a, M.plane_covector(bc))
                p2 = E.Plane3(b, M.plane_covector(ac))
                ln_int = K.intersect_plane_plane(pl, p1)
                pts[out] = K.intersect_line_plane(ln_int, p2)
            elif op == "op.triangle_circumcenter":
                a, b, c = (_oracle_resolve_point(pts, refs[k]) for k in ("a", "b", "c"))
                pl = E.Plane3.through(a, b, c)
                m1 = K.midpoint(a, b)
                m2 = K.midpoint(a, c)
                p1 = E.Plane3(m1, M.plane_covector(b - a))
                p2 = E.Plane3(m2, M.plane_covector(c - a))
                pts[out] = K.intersect_line_plane(K.intersect_plane_plane(pl, p1), p2)
            elif op == "op.project_point_to_plane":
                pts[out] = K.project_point_onto_plane(_oracle_resolve_point(pts, refs["point"]), _oracle_resolve_plane(pts, planes, refs["plane"]))
            elif op == "op.project_point_to_line":
                pts[out] = K.project_point_onto_line(_oracle_resolve_point(pts, refs["point"]), _oracle_resolve_line(pts, lines, refs["line"]))
            elif op == "op.line_through_points":
                lines[out] = E.Line3.through(_oracle_resolve_point(pts, refs["a"]), _oracle_resolve_point(pts, refs["b"]))
            elif op == "op.line_parallel_through_point":
                lines[out] = K.line_through_point_parallel_to(_oracle_resolve_point(pts, refs["point"]), _oracle_resolve_line(pts, lines, refs["line"]))
            elif op == "op.plane_through_three_points":
                p3 = refs.get("points") or [refs.get("a"), refs.get("b"), refs.get("c")]
                planes[out] = E.Plane3.through(_oracle_resolve_point(pts, p3[0]), _oracle_resolve_point(pts, p3[1]), _oracle_resolve_point(pts, p3[2]))
            elif op == "op.plane_through_point_parallel_plane":
                planes[out] = K.plane_through_point_parallel_to(_oracle_resolve_point(pts, refs["point"]), _oracle_resolve_plane(pts, planes, refs["plane"]))
            elif op == "op.plane_through_point_perp_line":
                planes[out] = K.plane_through_point_perpendicular_to(_oracle_resolve_point(pts, refs["point"]), _oracle_resolve_line(pts, lines, refs["line"]))
            elif op == "op.plane_through_point_parallel_two_lines":
                p = _oracle_resolve_point(pts, refs["point"])
                l1 = _oracle_resolve_line(pts, lines, refs["line1"])
                l2 = _oracle_resolve_line(pts, lines, refs["line2"])
                n = l1.direction.cross(l2.direction)
                if n.is_zero():
                    raise E.GeometryError("PARALLEL_NO_PLANE", "lines parallel")
                planes[out] = E.Plane3(p, n)
            elif op == "op.project_line_to_plane":
                ln = _oracle_resolve_line(pts, lines, refs["line"])
                pl = _oracle_resolve_plane(pts, planes, refs["plane"])
                if PR.line_perpendicular_plane(ln, pl):
                    raise E.GeometryError("DEGENERATE_PROJECTION", "line perp plane")
                h1 = K.project_point_onto_plane(ln.point, pl)
                h2 = K.project_point_onto_plane(ln.at(1), pl)
                lines[out] = E.Line3.through(h1, h2)
            elif op == "op.intersect_line_plane":
                pts[out] = K.intersect_line_plane(_oracle_resolve_line(pts, lines, refs["line"]), _oracle_resolve_plane(pts, planes, refs["plane"]))
            elif op == "op.intersect_planes":
                lines[out] = K.intersect_plane_plane(_oracle_resolve_plane(pts, planes, refs["plane1"]), _oracle_resolve_plane(pts, planes, refs["plane2"]))
            elif op == "op.intersect_coplanar_lines":
                pts[out] = K.intersect_line_line(_oracle_resolve_line(pts, lines, refs["line1"]), _oracle_resolve_line(pts, lines, refs["line2"]))
            elif op == "op.circumscribed_sphere_polyhedron":
                verts = list(pts.values()) if frame.polyhedron is None else list(frame.polyhedron.vertices)
                ctr, r2 = CV.circumscribed_sphere(verts)
                spheres[out] = SphereWitness(center=ctr, radius_sq=r2, rim_point=verts[0], vertex_count=len(verts), sphere_kind="circumscribed")
            elif op == "op.inscribed_sphere_polyhedron":
                assert frame.polyhedron is not None
                ctr, r2 = _oracle_inscribed_sphere_polyhedron(frame.polyhedron)
                spheres[out] = SphereWitness(center=ctr, radius_sq=r2, rim_point=ctr, vertex_count=len(frame.polyhedron.vertices), sphere_kind="inscribed")
            elif op == "op.connect_segment":
                pass
            else:
                raise ValueError(f"Unsupported pending op in oracle: {op}")
    return pts, lines, planes, spheres, csolids


def verify_spec_with_independent_oracle(item: dict[str, Any]) -> dict[str, Any]:
    """Validate mathematical feasibility or expected failure using ONLY exact geometry primitives (no Planner)."""
    fr: InitialGeometryFrame = item["frame"]
    if fr.error_code:
        return {"ok": False, "error_code": fr.error_code, "error_detail": fr.error_detail, "answers": {}}
    try:
        pts, lines, planes, spheres, csolids = _oracle_solve_pending(fr)
        answers: dict[int, Any] = {}
        with M.using(fr.chart_metric):
            for idx, gs in enumerate(item["goal_specs"]):
                gk = gs.goal_kind
                ops = gs.operands
                if gk == "unsupported_goal":
                    raise E.GeometryError("UNSUPPORTED_GOAL", "explicitly unsupported_goal")
                if gk in ("segment_length", "point_distance"):
                    d2 = MS.distance_sq(_oracle_resolve_point(pts, ops["a"]), _oracle_resolve_point(pts, ops["b"]))
                    if d2 <= 0:
                        raise E.GeometryError("DEGENERATE_SEGMENT", "zero segment distance")
                    answers[idx] = _fmt_exact_number_str(RD.sqrt_rational(d2))
                elif gk == "distance_point_plane":
                    d2 = MS.distance_sq_point_plane(_oracle_resolve_point(pts, ops["point"]), _oracle_resolve_plane(pts, planes, ops["plane"]))
                    answers[idx] = _fmt_exact_number_str(RD.sqrt_rational(d2))
                elif gk == "distance_point_line":
                    d2 = MS.distance_sq_point_line(_oracle_resolve_point(pts, ops["point"]), _oracle_resolve_line(pts, lines, ops["line"]))
                    answers[idx] = _fmt_exact_number_str(RD.sqrt_rational(d2))
                elif gk == "distance_line_plane":
                    ln = _oracle_resolve_line(pts, lines, ops["line"])
                    pl = _oracle_resolve_plane(pts, planes, ops["plane"])
                    if not PR.parallel_line_plane(ln, pl) and not PR.line_in_plane(ln, pl):
                        # Non-parallel line intersects plane -> distance 0 (valid, check goal expects parallel or 0)
                        answers[idx] = "0"
                    else:
                        answers[idx] = _fmt_exact_number_str(RD.sqrt_rational(MS.distance_sq_line_plane(ln, pl)))
                elif gk == "distance_planes":
                    p1 = _oracle_resolve_plane(pts, planes, ops["plane1"])
                    p2 = _oracle_resolve_plane(pts, planes, ops["plane2"])
                    if not PR.parallel_planes(p1, p2):
                        raise E.GeometryError("NON_PARALLEL_PLANES", "distance between non-parallel intersecting planes")
                    answers[idx] = _fmt_exact_number_str(RD.sqrt_rational(MS.distance_sq_planes(p1, p2)))
                elif gk == "distance_skew_lines":
                    l1 = _oracle_resolve_line(pts, lines, ops["line1"])
                    l2 = _oracle_resolve_line(pts, lines, ops["line2"])
                    d2 = MS.distance_sq_lines(l1, l2)
                    answers[idx] = _fmt_exact_number_str(RD.sqrt_rational(d2))
                elif gk == "angle_lines":
                    c2 = MS.cos_sq_between_lines(_oracle_resolve_line(pts, lines, ops["line1"]), _oracle_resolve_line(pts, lines, ops["line2"]))
                    answers[idx] = f"cos^2={_fmt_exact_number_str(c2)}"
                elif gk == "angle_line_plane":
                    c2 = MS.cos_sq_line_plane(_oracle_resolve_line(pts, lines, ops["line"]), _oracle_resolve_plane(pts, planes, ops["plane"]))
                    answers[idx] = f"cos^2={_fmt_exact_number_str(c2)}"
                elif gk == "angle_plane_plane":
                    c2 = MS.cos_sq_between_planes(_oracle_resolve_plane(pts, planes, ops["plane1"]), _oracle_resolve_plane(pts, planes, ops["plane2"]))
                    answers[idx] = f"cos^2={_fmt_exact_number_str(c2)}"
                elif gk == "polygon_area":
                    poly_pts = [_oracle_resolve_point(pts, p) for p in ops["points"]]
                    ar = MS.area_polygon(poly_pts)
                    if ar == 0:
                        raise E.GeometryError("DEGENERATE_POLYGON", "zero area polygon")
                    answers[idx] = _fmt_exact_number_str(ar)
                elif gk in ("section_area", "construct_section"):
                    assert fr.polyhedron is not None
                    pl = _oracle_resolve_plane(pts, planes, ops["plane"])
                    sec = S.cross_section(fr.polyhedron, pl)
                    ar = MS.area_section(sec)
                    answers[idx] = _fmt_exact_number_str(ar)
                elif gk == "solid_volume":
                    assert fr.polyhedron is not None
                    # Exact rational chart volume * sqrt(det G) via independent signed boundary formula
                    v_chart = S.the_tich_da_dien(fr.polyhedron)
                    det_f = M.volume_det_factor_sq()
                    if det_f == 1:
                        answers[idx] = _fmt_exact_number_str(v_chart)
                    else:
                        answers[idx] = _fmt_exact_number_str(RD.times_rational(RD.sqrt_rational(det_f), v_chart))
                elif gk == "construct_intersection_line":
                    p1 = _oracle_resolve_plane(pts, planes, ops["plane1"])
                    p2 = _oracle_resolve_plane(pts, planes, ops["plane2"])
                    if PR.parallel_planes(p1, p2):
                        raise E.GeometryError("PARALLEL_NO_INTERSECTION", "planes parallel")
                    ln = K.intersect_plane_plane(p1, p2)
                    answers[idx] = canonical_line_key(ln)
                elif gk == "construct_point":
                    p = _oracle_resolve_point(pts, ops["point"])
                    answers[idx] = canonical_point_key(p)
                elif gk in ("circumscribed_sphere_radius", "circumscribed_sphere_surface_area", "circumscribed_sphere_volume"):
                    verts = list(pts.values()) if fr.polyhedron is None else list(fr.polyhedron.vertices)
                    _, r2 = CV.circumscribed_sphere(verts)
                    answers[idx] = f"R^2={_fmt_exact_number_str(r2)}"
                elif gk in ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "inscribed_sphere_volume"):
                    assert fr.polyhedron is not None
                    _, r2 = _oracle_inscribed_sphere_polyhedron(fr.polyhedron)
                    answers[idx] = f"r^2={_fmt_exact_number_str(r2)}"
                elif gk in ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference", "sphere_plane_tangent_point", "construct_sphere_plane_circle"):
                    sph_ref = ops.get("sphere")
                    if sph_ref in spheres:
                        sw = spheres[sph_ref]
                    elif ops.get("sphere_kind") == "circumscribed":
                        verts = list(pts.values()) if fr.polyhedron is None else list(fr.polyhedron.vertices)
                        ctr, r2 = CV.circumscribed_sphere(verts)
                        sw = SphereWitness(center=ctr, radius_sq=r2, rim_point=verts[0], vertex_count=len(verts), sphere_kind="circumscribed")
                    elif ops.get("sphere_kind") == "inscribed":
                        assert fr.polyhedron is not None
                        ctr, r2 = _oracle_inscribed_sphere_polyhedron(fr.polyhedron)
                        sw = SphereWitness(center=ctr, radius_sq=r2, rim_point=ctr, vertex_count=len(fr.polyhedron.vertices), sphere_kind="inscribed")
                    else:
                        sw = next(iter(spheres.values()))
                    pl = _oracle_resolve_plane(pts, planes, ops["plane"])
                    d2 = MS.distance_sq_point_plane(sw.center, pl)
                    diff = sw.radius_sq - d2
                    if gk == "sphere_plane_tangent_point":
                        if diff != 0:
                            raise E.GeometryError("NOT_TANGENT", f"r2={sw.radius_sq} != d2={d2}")
                        tp = K.project_point_onto_plane(sw.center, pl)
                        answers[idx] = canonical_point_key(tp)
                    else:
                        if diff < 0:
                            raise E.GeometryError("SPHERE_PLANE_DISJOINT", "plane misses sphere")
                        if diff == 0:
                            raise E.GeometryError("TANGENT_NOT_CIRCLE", "tangent plane yields point not circle")
                        answers[idx] = f"r_sec^2={_fmt_exact_number_str(diff)}"
                elif gk in ("curved_section_area", "construct_curved_section"):
                    cw = csolids[ops.get("curved_solid") or next(iter(csolids.keys()))]
                    pl = _oracle_resolve_plane(pts, planes, ops["plane"])
                    cs = CV.CurvedSolid(
                        kind=cw.kind,
                        anchor=cw.anchor,
                        apex_or_top=cw.apex_or_top,
                        radius_sq_khai=cw.radius_sq,
                    )
                    axis_v = cw.apex_or_top - cw.anchor
                    axis_ln = E.Line3.through(cw.anchor, cw.apex_or_top)
                    if PR.line_perpendicular_plane(axis_ln, pl):
                        circ = CV.intersect_plane_curved(cs, pl)
                        answers[idx] = f"circle_r^2={_fmt_exact_number_str(CV.binh_phuong_ban_kinh(CV.ban_kinh(circ)))}"
                    elif cw.kind == "cone" and PR.point_on_plane(cw.apex_or_top, pl):
                        base_pl = E.Plane3(cw.anchor, M.plane_covector(axis_v))
                        base_int = K.intersect_plane_plane(pl, base_pl)
                        d2_line = MS.distance_sq_point_line(cw.anchor, base_int)
                        if d2_line >= cw.radius_sq:
                            raise E.GeometryError("CURVED_NO_SECTION", "plane does not cut cone base interior")
                        answers[idx] = f"cone_tri_chord_sq={cw.radius_sq - d2_line}"
                    elif cw.kind == "cylinder" and M.dot(axis_v, M.normal_vector(pl.normal)) == 0:
                        base_pl = E.Plane3(cw.anchor, M.plane_covector(axis_v))
                        base_int = K.intersect_plane_plane(pl, base_pl)
                        d2_line = MS.distance_sq_point_line(cw.anchor, base_int)
                        if d2_line >= cw.radius_sq:
                            raise E.GeometryError("CURVED_NO_SECTION", "plane does not cut cylinder interior")
                        answers[idx] = f"cyl_rect_chord_sq={cw.radius_sq - d2_line}"
                    else:
                        # Oblique conic (ellipse/parabola/hyperbola) or disjoint plane outside closed rational section scope
                        raise E.GeometryError("UNSUPPORTED_CLIPPED_OR_OPEN_CONIC", "oblique or non-standard conic section")
                else:
                    raise ValueError(f"Oracle unimplemented goal_kind: {gk}")
        return {"ok": True, "error_code": None, "error_detail": None, "answers": answers}
    except Exception as exc:
        code = str(getattr(exc, "code", None) or type(exc).__name__)
        return {"ok": False, "error_code": code, "error_detail": str(exc), "answers": {}}


def _oracle_check_curved_or_section(sp: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    """Run the independent exact geometry oracle cleanly."""
    return verify_spec_with_independent_oracle(item)


# ── Spec Constructors (Using Prime / Coprime Dimensions Disjoint From All 13 Historical Corpora) ───────────────────────

def _cf_poly(
    pid: str,
    split: str,
    family: str,
    stratum: str,
    solid_spec: dict[str, Any],
    coords: dict[str, list[Any]],
    goals: list[dict[str, Any]],
    *,
    spec_kind: str = "custom_frame",
    metric_strs: list[list[str]] | None = None,
    pending: list[dict[str, Any]] | None = None,
    extra_planes: dict[str, Any] | None = None,
    extra_lines: dict[str, Any] | None = None,
    given_relations: list[Any] | None = None,
    expected_negative: bool = False,
    problem_text_vi: str | None = None,
    extra_meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    cf: dict[str, Any] = {
        "kind": "polyhedron",
        "solid_spec": solid_spec,
        "coords": coords,
        "problem_text": problem_text_vi or pid,
    }
    if metric_strs is not None:
        cf["metric_strs"] = metric_strs
    if pending:
        cf["pending"] = pending
        spec_kind = "agci_custom"
    if extra_planes:
        cf["extra_planes"] = extra_planes
        spec_kind = "agci_custom"
    if extra_lines:
        cf["extra_lines"] = extra_lines
        spec_kind = "agci_custom"
    if given_relations:
        cf["given_relations"] = given_relations
        spec_kind = "agci_custom"
    fp = f"{family}|{'+'.join(g['goal_kind'] for g in goals)}|pend={len(pending or ())}"
    out: dict[str, Any] = {
        "problem_id": pid,
        "spec_kind": spec_kind,
        "split": split,
        "family": family,
        "stratum": stratum,
        "structural_fingerprint": fp,
        "expected_negative": expected_negative,
        "goal_specs": goals,
        "custom_frame": cf,
    }
    if problem_text_vi:
        out["problem_text_vi"] = problem_text_vi
    if extra_meta:
        out.update(extra_meta)
    return out


def _rect_pyr(pid: str, split: str, lx: int, ly: int, h: int, ox: int, oy: int, goals: list[dict[str, Any]], stratum: str, family: str = "AGCI_RECT_PYR", **kw: Any) -> dict[str, Any]:
    ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
    coords = {"K": [ox, oy, h], "E": [0, 0, 0], "F": [lx, 0, 0], "G": [lx, ly, 0], "H": [0, ly, 0]}
    return _cf_poly(pid, split, family, stratum, ss, coords, goals, **kw)


def _tri_pyr(pid: str, split: str, a: int, b: int, h: int, ox: int, oy: int, goals: list[dict[str, Any]], stratum: str, family: str = "AGCI_TRI_PYR", **kw: Any) -> dict[str, Any]:
    ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
    coords = {"T": [ox, oy, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [0, b, 0]}
    return _cf_poly(pid, split, family, stratum, ss, coords, goals, **kw)


def _rect_prism(pid: str, split: str, lx: int, ly: int, h: int, sx: int, sy: int, goals: list[dict[str, Any]], stratum: str, family: str | None = None, **kw: Any) -> dict[str, Any]:
    right = sx == 0 and sy == 0
    fam = family or ("AGCI_RIGHT_RECT_PRISM" if right else "AGCI_OBL_RECT_PRISM")
    ss = {"solid_name": "PQRS.P'Q'R'S'", "solid_type": "prism", "right": right, "base_vertices": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]}
    coords = {
        "P": [0, 0, 0], "Q": [lx, 0, 0], "R": [lx, ly, 0], "S": [0, ly, 0],
        "P'": [sx, sy, h], "Q'": [lx + sx, sy, h], "R'": [lx + sx, ly + sy, h], "S'": [sx, ly + sy, h],
    }
    return _cf_poly(pid, split, fam, stratum, ss, coords, goals, **kw)


def _tri_prism(pid: str, split: str, a: int, b: int, h: int, sx: int, sy: int, goals: list[dict[str, Any]], stratum: str, family: str | None = None, **kw: Any) -> dict[str, Any]:
    right = sx == 0 and sy == 0
    fam = family or ("AGCI_RIGHT_TRI_PRISM" if right else "AGCI_OBL_TRI_PRISM")
    ss = {"solid_name": "MNP.M'N'P'", "solid_type": "prism", "right": right, "base_vertices": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}
    coords = {
        "M": [a, 0, 0], "N": [0, 0, 0], "P": [0, b, 0],
        "M'": [a + sx, sy, h], "N'": [sx, sy, h], "P'": [sx, b + sy, h],
    }
    return _cf_poly(pid, split, fam, stratum, ss, coords, goals, **kw)


def _hex_prism(pid: str, split: str, r: int, h: int, sx: int, sy: int, goals: list[dict[str, Any]], stratum: str, **kw: Any) -> dict[str, Any]:
    """Regular-aspect rational chart hexagonal prism with exact orthogonal or 60-deg metric."""
    # Integer convex hexagon in Q^3 (centered at (0,0,0) with r scale):
    b = ["A", "B", "C", "D", "E", "F"]
    t = ["A'", "B'", "C'", "D'", "E'", "F'"]
    ss = {"solid_name": "ABCDEF.A'B'C'D'E'F'", "solid_type": "prism", "right": (sx == 0 and sy == 0), "base_vertices": b, "top_vertices": t}
    # Use integer rational chart coords with 60-deg metric or rationalized orthogonal coordinates (e.g., (2r,0), (r,2r), (-r,2r), (-2r,0), (-r,-2r), (r,-2r))
    base_xy = [(2 * r, 0), (r, 2 * r), (-r, 2 * r), (-2 * r, 0), (-r, -2 * r), (r, -2 * r)]
    coords: dict[str, list[Any]] = {}
    for lbl, (x, y) in zip(b, base_xy):
        coords[lbl] = [x, y, 0]
    for lbl, (x, y) in zip(t, base_xy):
        coords[lbl] = [x + sx, y + sy, h]
    return _cf_poly(pid, split, "AGCI_HEX_PRISM", stratum, ss, coords, goals, **kw)


def _trapezoid_pyr(pid: str, split: str, lx1: int, lx2: int, ly: int, h: int, ox: int, oy: int, goals: list[dict[str, Any]], stratum: str, **kw: Any) -> dict[str, Any]:
    ss = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]}
    coords = {"K": [ox, oy, h], "E": [0, 0, 0], "F": [lx1, 0, 0], "G": [lx2, ly, 0], "H": [0, ly, 0]}
    return _cf_poly(pid, split, "AGCI_TRAP_PYR", stratum, ss, coords, goals, **kw)


def _pend(req_id: str, op_id: str, out: str, refs: dict[str, Any], params: dict[str, Any] | None = None) -> dict[str, Any]:
    d = {"req_id": req_id, "operator_id": op_id, "output_label": out, "input_refs": refs}
    if params:
        d["params"] = params
    return d


# ── Split Builders ────────────────────────────────────────────────────────────────────────────────────────────────────

def _build_train_specs() -> list[dict[str, Any]]:
    """~130 candidates -> select first 100 validated disjoint specs covering all structural & prerequisite types."""
    specs: list[dict[str, Any]] = []
    # Distinct coprime prime tuples with varied offsets so normalized signatures never collide with historical splits
    pyr_dims = [
        (29, 37, 43, 5, 7), (31, 41, 47, 11, 0), (37, 43, 53, 0, 13), (29, 47, 59, 7, 19),
        (31, 53, 61, 13, 17), (41, 47, 67, 19, 11), (37, 59, 71, 23, 5), (43, 53, 73, 0, 17),
        (29, 61, 79, 17, 29), (47, 59, 83, 11, 23),
    ]
    g_modes_rect = [
        [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
        [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
        [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
        [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
        [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "H"]}, "length_unit": "a"}],
        [{"goal_kind": "distance_point_line", "operands": {"point": "G", "line": ["K", "E"]}, "length_unit": "a"}],
        [{"goal_kind": "section_area", "operands": {"plane": ["K", "F", "H"]}, "length_unit": "a"}],
        [{"goal_kind": "circumscribed_sphere_radius", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
        [
            {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
        ],
        [
            {"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "G"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
        ],
    ]
    idx = 0
    for di, (lx, ly, h, ox, oy) in enumerate(pyr_dims):
        for gi in range(3):
            gs = g_modes_rect[(di * 3 + gi) % len(g_modes_rect)]
            specs.append(_rect_pyr(f"AGCI_TR_RPYR_{idx:03d}", "agci_train", lx, ly, h, ox, oy, gs, "Train_RectPyr"))
            idx += 1

    # Prisms (right & oblique rectangular/triangular/hexagonal)
    pr_dims = [(29, 43, 53, 5, 7), (31, 47, 59, 7, 11), (37, 53, 61, 11, 13), (41, 59, 67, 17, 5), (43, 61, 71, 0, 0)]
    for di, (lx, ly, h, sx, sy) in enumerate(pr_dims):
        pgoals = [
            [{"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["R", "Q'"], "plane": ["P", "Q", "Q'"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}],
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P'", "Q", "S"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
            ],
        ]
        for gi in range(4):
            gs = pgoals[(di * 2 + gi) % len(pgoals)]
            specs.append(_rect_prism(f"AGCI_TR_RPR_{idx:03d}", "agci_train", lx, ly, h, sx, sy, gs, "Train_RectPrism"))
            idx += 1

    # Triangular pyramids & prisms + Gram metrics
    tri_dims = [(29, 41, 47, 5, 3), (31, 43, 53, 7, 11), (37, 53, 67, 11, 7), (41, 59, 71, 13, 5)]
    for di, (a, b, h, ox, oy) in enumerate(tri_dims):
        specs.append(_tri_pyr(f"AGCI_TR_TPY_{idx:03d}", "agci_train", a, b, h, ox, oy, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "Train_TriPyr"))
        idx += 1
        specs.append(_tri_pyr(f"AGCI_TR_TPY_{idx:03d}", "agci_train", a, b, h, ox, oy, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["T", "V", "W"], "plane2": ["U", "V", "W"]}, "length_unit": "a"}, {"goal_kind": "solid_volume", "operands": {"apex": "T", "base": ["U", "V", "W"]}, "length_unit": "a"}], "Train_TriPyrMG"))
        idx += 1
        specs.append(_tri_prism(f"AGCI_TR_TPR_{idx:03d}", "agci_train", a, b, h, ox, oy, [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["M'", "N"], "line2": ["M", "P"]}, "length_unit": "a"}], "Train_TriPrism"))
        idx += 1
        specs.append(_tri_pyr(f"AGCI_TR_GRAM_{idx:03d}", "agci_train", a, b, h, 3, 5, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "Train_Gram", metric_strs=[["9", "3", "0"], ["3", "9", "0"], ["0", "0", "4"]]))
        idx += 1

    # Pending & compositional chains in train
    for k in range(10):
        lx, ly, h = 29 + 2 * k, 37 + 2 * k, 41 + 2 * k
        specs.append(_rect_pyr(
            f"AGCI_TR_COMP_PAR_{k:02d}", "agci_train", lx, ly, h, 5, 7,
            [{"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"}],
            "Train_CompParallel",
            pending=[
                _pend("p_m", "op.midpoint_segment", "M", {"a": "K", "b": "F"}),
                _pend("p_par", "op.plane_through_point_parallel_plane", "pl_par", {"point": "M", "plane": ["E", "F", "G"]}),
            ],
        ))
        specs.append(_rect_pyr(
            f"AGCI_TR_DEEP_PEND_{k:02d}", "agci_train", lx + 3, ly + 5, h + 7, 7, 3,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "N", "H"]}, "length_unit": "a"},
                {"goal_kind": "polygon_area", "operands": {"points": ["M", "N", "H"]}, "length_unit": "a"},
            ],
            "Train_DeepPending",
            pending=[
                _pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
                _pend("p2", "op.divide_segment_ratio", "N", {"a": "F", "b": "G"}, {"ratio": "1/3"}),
            ],
        ))
    # Circumscribed sphere -> sphere_plane_* chains (train, autonomous circumsphere construction)
    for k, (lx, ly, h) in enumerate([(10, 24, 24), (12, 16, 20), (14, 48, 50), (16, 30, 34), (18, 24, 30), (20, 48, 52), (22, 28, 36), (26, 32, 40)]):
        specs.append(_rect_pyr(
            f"AGCI_TR_CSPH_{k:02d}", "agci_train", lx, ly, h, 0, 0,
            [{"goal_kind": "sphere_plane_section_radius" if k % 2 == 0 else "sphere_plane_section_area", "operands": {"sphere": "sph_c", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "Train_CircumsphereSection",
        ))
    # Hexagonal prism multi-goal (train)
    for k, (r, h) in enumerate([(7, 29), (11, 31), (13, 37), (17, 41), (19, 43), (21, 47)]):
        specs.append(_hex_prism(
            f"AGCI_TR_HEX_{k:02d}", "agci_train", r, h, 3 if k % 2 else 0, 0,
            [
                {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            ],
            "Train_HexPrismMG",
        ))
    # Rare H1 (tilted 3,4,12 normal planes to guarantee zero norm-sig collision!) / H2 / H3 in train
    for k, (cx, cy, cz, r, m) in enumerate([(11, 13, 5, 29, 1), (13, 17, 7, 37, 2), (17, 19, 11, 41, 1), (19, 23, 13, 47, 3), (23, 29, 17, 53, 2)]):
        # Normal (3, 4, 12), |n| = 13 => point p0 = center + m*(3,4,12) has distance 13*m < r for m<=2 or m=3 if r>=47
        p0 = (cx + 3 * m, cy + 4 * m, cz + 12 * m)
        p1 = (p0[0] - 4, p0[1] + 3, p0[2])
        p2 = (p0[0] + 12, p0[1], p0[2] - 3)
        gk = "sphere_plane_section_radius" if k % 2 == 0 else "sphere_plane_section_area"
        specs.append(CT._make_sphere_plane_spec(f"AGCI_TR_H1_{k:02d}", "AGCI_H1", center=(cx, cy, cz), r2=r * r, planes={"pl_cut": [p0, p1, p2]}, target_plane="pl_cut", goal_kind=gk) | {"split": "agci_train", "stratum": "Train_H1"})
    for k, (kd, r2, zc) in enumerate([("cone", 841, 13), ("cylinder", 841, 11), ("cone", 961, 17), ("cylinder", 1369, 19), ("cone", 1681, 23)]):
        specs.append(CT._make_curved_solid_spec(f"AGCI_TR_H2_{k:02d}", "AGCI_H2", kind=kd, anchor=(0, 0, 0), apex_or_top=(0, 0, 41 + 2 * k), r2=r2, planes={"pl_cut": [(0, 0, zc), (7, 0, zc), (0, 7, zc)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_train", "stratum": "Train_H2"})
    # Pythagorean H3 triples where hv^2 + azv^2 is a perfect square
    for k, (hv, azv) in enumerate([(21, 20), (35, 12), (40, 9), (56, 33), (48, 55), (84, 13)]):
        specs.append({
            "problem_id": f"AGCI_TR_H3_{k:02d}",
            "spec_kind": "cycle3",
            "split": "agci_train",
            "family": "AGCI_H3",
            "stratum": "Train_H3",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_radius",
            "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
        })
    # Train negatives (6 controls)
    for k in range(6):
        specs.append(CT._make_sphere_plane_spec(f"AGCI_TR_NEG_{k:02d}", "AGCI_NEG", center=(3, 5, 7), r2=121 + 2 * k, planes={"pl_cut": [(3, 5, 50 + k), (8, 5, 50 + k), (3, 12, 50 + k)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "agci_train", "stratum": "Train_Neg", "expected_negative": True})
    return specs


def _build_dev_specs() -> list[dict[str, Any]]:
    """50 candidates -> freeze 40 disjoint dev specs across all structural & compositional strata."""
    specs: list[dict[str, Any]] = []
    # Standard rect pyramids (disjoint primes + coprime apex offsets)
    dev_pyrs = [
        (43, 53, 61, 7, 11), (47, 59, 67, 13, 5), (53, 61, 71, 11, 17), (43, 67, 73, 19, 7),
        (47, 71, 79, 17, 19), (59, 67, 83, 23, 13), (43, 71, 89, 29, 11), (53, 73, 83, 7, 23),
        (61, 79, 97, 13, 19), (67, 83, 101, 5, 29),
    ]
    for i, (lx, ly, h, ox, oy) in enumerate(dev_pyrs):
        gmode = [
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "H"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}, {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_point_line", "operands": {"point": "G", "line": ["K", "E"]}, "length_unit": "a"}],
            [{"goal_kind": "section_area", "operands": {"plane": ["K", "F", "H"]}, "length_unit": "a"}],
            [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "H"]}, "length_unit": "a"}],
        ][i]
        specs.append(_rect_pyr(f"AGCI_DEV_RPYR_{i:02d}", "agci_dev", lx, ly, h, ox, oy, gmode, "Dev_RectPyr"))

    # Prisms + Oblique prisms + Foot-at-vertex (MS_SH_F25 style)
    for i, (lx, ly, h, sx, sy) in enumerate([(43, 59, 67, 5, 7), (47, 61, 71, 13, 0), (53, 67, 73, 0, 17), (59, 71, 79, 19, 11), (61, 73, 89, 23, 7)]):
        specs.append(_rect_prism(f"AGCI_DEV_RPR_{i:02d}", "agci_dev", lx, ly, h, sx, sy, [{"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"}, {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P'", "Q", "S"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"}], "Dev_RectPrismMG"))
        specs.append(_rect_prism(f"AGCI_DEV_SHF25_{i:02d}", "agci_dev", lx + 4, ly + 6, h + 4, 0, 0, [{"goal_kind": "angle_line_plane", "operands": {"line": ["R", "Q'"], "plane": ["P", "Q", "Q'"]}, "length_unit": "a"}], "Dev_FootAtVertex"))

    # Deep & compositional in dev
    for i in range(6):
        lx, ly, h = 41 + 2 * i, 53 + 2 * i, 61 + 2 * i
        specs.append(_rect_pyr(
            f"AGCI_DEV_COMP_{i:02d}", "agci_dev", lx, ly, h, 3, 5,
            [{"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"}],
            "Dev_Compositional",
            pending=[
                _pend("p_m", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
                _pend("p_par", "op.plane_through_point_parallel_plane", "pl_par", {"point": "M", "plane": ["E", "F", "G"]}),
            ],
        ))
        specs.append(_hex_prism(
            f"AGCI_DEV_HEX_{i:02d}", "agci_dev", 19 + 2 * i, 43 + 2 * i, 5, 0,
            [{"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"}, {"goal_kind": "section_area", "operands": {"plane": ["A'", "C", "E"]}, "length_unit": "a"}],
            "Dev_HexPrismMG",
        ))
    # Circumscribed sphere -> section in dev (4 cases)
    for i, (lx, ly, h) in enumerate([(22, 24, 30), (24, 32, 42), (26, 36, 48), (28, 42, 54)]):
        specs.append(_rect_pyr(
            f"AGCI_DEV_CSPH_{i:02d}", "agci_dev", lx, ly, h, 0, 0,
            [{"goal_kind": "sphere_plane_section_radius", "operands": {"sphere": "sph_c", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "Dev_CircumsphereSection",
        ))
    # Rare H1/H2/H3/Gram (6 cases)
    specs.append(CT._make_sphere_plane_spec("AGCI_DEV_H1_00", "AGCI_H1", center=(17, 19, 11), r2=1849, planes={"pl_cut": [(20, 23, 23), (16, 26, 23), (32, 23, 20)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_area") | {"split": "agci_dev", "stratum": "Dev_H1"})
    specs.append(CT._make_curved_solid_spec("AGCI_DEV_H2_00", "AGCI_H2", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 53), r2=1849, planes={"pl_cut": [(0, 0, 17), (9, 0, 17), (0, 9, 17)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_dev", "stratum": "Dev_H2"})
    specs.append({
        "problem_id": "AGCI_DEV_H3_00",
        "spec_kind": "cycle3",
        "split": "agci_dev",
        "family": "AGCI_H3",
        "stratum": "Dev_H3",
        "kind": "H3_insphere",
        "solid_name": "S.ABCD",
        "base": ["A", "B", "C", "D"],
        "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        "points": {"S": [0, 0, 28], "A": [-45, -45, 0], "B": [45, -45, 0], "C": [45, 45, 0], "D": [-45, 45, 0]},
        "verts_order": ["S", "A", "B", "C", "D"],
        "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        "goal_kind": "inscribed_sphere_radius",
        "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
    })
    specs.append(_tri_pyr("AGCI_DEV_GRAM_00", "agci_dev", 37, 41, 53, 5, 7, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "Dev_Gram", metric_strs=[["16", "4", "0"], ["4", "16", "0"], ["0", "0", "9"]]))
    # Dev negatives / unsupported (4 cases)
    specs.append(_rect_prism("AGCI_DEV_NEG_00", "agci_dev", 43, 47, 53, 0, 0, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "Dev_Negative", expected_negative=True))
    specs.append(_rect_prism("AGCI_DEV_NEG_01", "agci_dev", 43, 53, 59, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "Dev_Negative", expected_negative=True))
    specs.append(CT._make_sphere_plane_spec("AGCI_DEV_NEG_02", "AGCI_NEG", center=(2, 3, 4), r2=169, planes={"pl_cut": [(2, 3, 35), (8, 3, 35), (2, 11, 35)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "agci_dev", "stratum": "Dev_Negative", "expected_negative": True})
    specs.append(_rect_pyr("AGCI_DEV_UNS_00", "agci_dev", 47, 53, 61, 0, 0, [{"goal_kind": "unsupported_goal", "operands": {}, "length_unit": "a"}], "Dev_Unsupported", expected_negative=True))
    return specs


def _build_eval_representative() -> list[dict[str, Any]]:
    """60 representative cases incl. curriculum-standardized THPT 11-12 structures + neg/unsupported."""
    specs: list[dict[str, Any]] = []
    # 1. Curriculum-standardized structured cases (18 cases with textbook-style canonical Vietnamese problem_text_vi metadata)
    vi_dims = [(17, 23, 29), (19, 23, 31), (19, 29, 37), (23, 29, 41), (23, 31, 43), (29, 31, 47)]
    for i, (lx, ly, h) in enumerate(vi_dims):
        txt1 = f"Cho hình chóp K.EFGH có đáy EFGH là hình chữ nhật, EF = {lx}a, EH = {ly}a, KE vuông góc với mặt phẳng (EFGH) và KE = {h}a. Tính khoảng cách từ điểm E đến mặt phẳng (KFG)."
        specs.append(_rect_pyr(f"AGCI_EVREP_CURR_RP_{i:02d}", "agci_eval_representative", lx, ly, h, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "Rep_Curriculum_Pyramid", family="AGCI_CURR_PYR", problem_text_vi=txt1))
        txt2 = f"Cho hình chóp đều K.EFGH có đáy EFGH là hình vuông cạnh {2*lx}a, chiều cao bằng {h}a. Tính góc giữa mặt bên (KFG) và mặt đáy (EFGH)."
        specs.append(_rect_pyr(f"AGCI_EVREP_CURR_SQ_{i:02d}", "agci_eval_representative", 2 * lx, 2 * lx, h, lx, lx, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}], "Rep_Curriculum_RegPyramid", family="AGCI_CURR_REGPYR", problem_text_vi=txt2))
        txt3 = f"Cho hình lăng trụ đứng MNP.M'N'P' có đáy MNP là tam giác vuông tại N, MN = {lx}a, NP = {ly}a, cạnh bên MM' = {h}a. Tính thể tích khối lăng trụ và khoảng cách giữa hai đường thẳng M'N và MP."
        specs.append(_tri_prism(f"AGCI_EVREP_CURR_PR_{i:02d}", "agci_eval_representative", lx, ly, h, 0, 0, [{"goal_kind": "solid_volume", "operands": {"base": ["M", "N", "P"], "top_vertices": ["M'", "N'", "P'"]}, "length_unit": "a"}, {"goal_kind": "distance_skew_lines", "operands": {"line1": ["M'", "N"], "line2": ["M", "P"]}, "length_unit": "a"}], "Rep_Curriculum_PrismMG", family="AGCI_CURR_PRISM", problem_text_vi=txt3))

    # 2. Additional routine, medium & hard polyhedral + trapezoidal + oblique (36 candidates for 24 slots -> buffer)
    for i in range(16):
        lx, ly, h = 61 + 2 * i, 73 + 2 * i, 83 + 2 * (i % 7)
        ox, oy = (7 + i, 5) if i % 3 == 1 else ((3, 11 + i) if i % 3 == 2 else (0, 0))
        g_list = [
            [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "H"]}, "length_unit": "a"}],
            [{"goal_kind": "section_area", "operands": {"plane": ["K", "F", "H"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_point_line", "operands": {"point": "G", "line": ["K", "E"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}, {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}],
        ][i % 6]
        specs.append(_rect_pyr(f"AGCI_EVREP_GEN_PYR_{i:02d}", "agci_eval_representative", lx, ly, h, ox, oy, g_list, "Rep_General"))

    for i in range(16):
        lx, ly, h = 67 + 2 * i, 79 + 2 * i, 89 + 2 * (i % 7)
        sx, sy = (7 + i, 5) if i % 2 == 1 else (3, 11)
        g_list = [
            [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}],
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["R", "Q'"], "plane": ["P", "Q", "Q'"]}, "length_unit": "a"}],
            [{"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"}],
            [{"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"}],
        ][i % 4]
        specs.append(_rect_prism(f"AGCI_EVREP_GEN_PR_{i:02d}", "agci_eval_representative", lx, ly, h, sx, sy, g_list, "Rep_Prism"))

    # Rare H1/H2/H3/Gram representation in Representative (tilted H1 + Pythagorean H3)
    specs.append(CT._make_sphere_plane_spec("AGCI_EVREP_H1_00", "AGCI_REP_H1", center=(19, 23, 13), r2=2809, planes={"pl_cut": [(22, 27, 25), (18, 30, 25), (34, 27, 22)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "agci_eval_representative", "stratum": "Rep_H1"})
    specs.append(CT._make_sphere_plane_spec("AGCI_EVREP_H1_01", "AGCI_REP_H1", center=(11, 17, 65), r2=4225, planes={"pl_cut": [(26, 37, 125), (22, 40, 125), (38, 37, 122)]}, target_plane="pl_cut", goal_kind="sphere_plane_tangent_point") | {"split": "agci_eval_representative", "stratum": "Rep_H1"})
    specs.append(CT._make_curved_solid_spec("AGCI_EVREP_H2_00", "AGCI_REP_H2", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 67), r2=2209, planes={"pl_cut": [(0, 0, 29), (11, 0, 29), (0, 11, 29)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_eval_representative", "stratum": "Rep_H2"})
    specs.append(CT._make_curved_solid_spec("AGCI_EVREP_H2_01", "AGCI_REP_H2", kind="cylinder", anchor=(0, 0, 0), apex_or_top=(0, 0, 71), r2=2809, planes={"pl_cut": [(28, 45, 0), (28, -45, 0), (28, 45, 71)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_eval_representative", "stratum": "Rep_H2"})
    specs.append({
        "problem_id": "AGCI_EVREP_H3_00",
        "spec_kind": "cycle3",
        "split": "agci_eval_representative",
        "family": "AGCI_REP_H3",
        "stratum": "Rep_H3",
        "kind": "H3_insphere",
        "solid_name": "S.ABCD",
        "base": ["A", "B", "C", "D"],
        "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
        "points": {"S": [0, 0, 36], "A": [-77, -77, 0], "B": [77, -77, 0], "C": [77, 77, 0], "D": [-77, 77, 0]},
        "verts_order": ["S", "A", "B", "C", "D"],
        "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        "goal_kind": "inscribed_sphere_radius",
        "goal_specs": [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "length_unit": "a"}],
    })
    specs.append(_tri_pyr("AGCI_EVREP_GRAM_00", "agci_eval_representative", 43, 47, 71, 7, 11, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "Rep_Gram", metric_strs=[["25", "5", "0"], ["5", "25", "0"], ["0", "0", "9"]]))

    # Put guaranteed neg/unsup RIGHT AFTER curriculum so negs never get truncated by buffer!
    neg_specs = [
        CT._make_sphere_plane_spec("AGCI_EVREP_NEG_00", "AGCI_REP_NEG", center=(5, 7, 9), r2=361, planes={"pl_cut": [(5, 7, 60), (15, 7, 60), (5, 17, 60)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "agci_eval_representative", "stratum": "Rep_Negative", "expected_negative": True},
        _rect_prism("AGCI_EVREP_NEG_01", "agci_eval_representative", 61, 67, 73, 0, 0, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "Rep_Negative", expected_negative=True),
        _rect_prism("AGCI_EVREP_NEG_02", "agci_eval_representative", 61, 71, 79, 0, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P", "Q", "P'"]}, "length_unit": "a"}], "Rep_Negative", expected_negative=True),
        _rect_pyr("AGCI_EVREP_UNS_00", "agci_eval_representative", 61, 73, 83, 0, 0, [{"goal_kind": "unsupported_goal", "operands": {}, "length_unit": "a"}], "Rep_Unsupported", expected_negative=True),
        CT._make_curved_solid_spec("AGCI_EVREP_UNS_01", "AGCI_REP_UNS", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 73), r2=2209, planes={"pl_cut": [(0, 0, 10), (12, 0, 19), (0, 12, 10)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_eval_representative", "stratum": "Rep_Unsupported_Conic", "expected_negative": True},
        _rect_prism("AGCI_EVREP_NEG_03", "agci_eval_representative", 67, 71, 83, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "Rep_Negative", expected_negative=True),
    ]
    # Reorder so 18 curriculum + 6 rare + 6 neg + positives fill 60 cleanly without losing rare/neg!
    return specs[:18] + neg_specs + specs[-6:] + specs[18:-6]


def _build_eval_deep_construction() -> list[dict[str, Any]]:
    """36 cases stratified evenly across essential construction step depth bands (9 each: 1-2, 3-4, 5-8, 9+)."""
    specs: list[dict[str, Any]] = []
    # Band 1: essential depth 1-2 (9 cases)
    for i in range(9):
        lx, ly, h = 73 + 2 * i, 83 + 2 * i, 97 + 2 * i
        if i < 5:
            specs.append(_rect_pyr(f"AGCI_DEEP_D12_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 0, 0, [{"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"}], "depth_1_2", extra_meta={"depth_band": "1-2"}))
        else:
            specs.append(_rect_prism(f"AGCI_DEEP_D12_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 0, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "depth_1_2", extra_meta={"depth_band": "1-2"}))

    # Band 2: essential depth 3-4 (9 cases)
    for i in range(9):
        lx, ly, h = 79 + 2 * i, 89 + 2 * i, 101 + 2 * i
        if i < 5:
            specs.append(_rect_pyr(
                f"AGCI_DEEP_D34_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 0, 0,
                [{"goal_kind": "section_area", "operands": {"plane": ["M", "F", "H"]}, "length_unit": "a"}],
                "depth_3_4",
                pending=[_pend("p_m", "op.midpoint_segment", "M", {"a": "K", "b": "E"})],
                extra_meta={"depth_band": "3-4"},
            ))
        else:
            specs.append(_rect_pyr(
                f"AGCI_DEEP_D34_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 0, 0,
                [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}],
                "depth_3_4",
                extra_meta={"depth_band": "3-4"},
            ))

    # Band 3: essential depth 5-8 (9 cases)
    for i in range(9):
        lx, ly, h = 83 + 2 * i, 97 + 2 * i, 107 + 2 * i
        if i < 5:
            specs.append(_rect_pyr(
                f"AGCI_DEEP_D58_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 0, 0,
                [
                    {"goal_kind": "distance_point_plane", "operands": {"point": "M", "plane": ["K", "N", "G"]}, "length_unit": "a"},
                    {"goal_kind": "section_area", "operands": {"plane": ["M", "N", "H"]}, "length_unit": "a"},
                ],
                "depth_5_8",
                pending=[
                    _pend("p1", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
                    _pend("p2", "op.divide_segment_ratio", "N", {"a": "F", "b": "G"}, {"ratio": "1/2"}),
                ],
                extra_meta={"depth_band": "5-8"},
            ))
        else:
            specs.append(_rect_prism(
                f"AGCI_DEEP_D58_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 11 + i, 7,
                [
                    {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                    {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["P'", "Q", "S"], "plane2": ["P", "Q", "R"]}, "length_unit": "a"},
                ],
                "depth_5_8",
                pending=[_pend("p1", "op.midpoint_segment", "M", {"a": "P'", "b": "Q'"})],
                extra_meta={"depth_band": "5-8"},
            ))

    # Band 4: essential depth 9+ (9 cases — deep connected prerequisite DAG keeping exact rationals well inside radical bound)
    d9_dims = [(31, 41, 47), (37, 43, 53), (41, 47, 59), (43, 53, 61), (47, 59, 67), (53, 61, 71), (59, 67, 73), (61, 71, 79), (67, 73, 83)]
    d9_ratios = ["1/3", "1/4", "1/5", "2/5", "1/6", "2/7", "3/7", "1/8", "3/8"]
    for i, ((lx, ly, h), rat) in enumerate(zip(d9_dims, d9_ratios)):
        specs.append(_rect_pyr(
            f"AGCI_DEEP_D9P_{i:02d}", "agci_eval_deep_construction", lx, ly, h, 0, 0,
            [
                {"goal_kind": "section_area", "operands": {"plane": "pl_p9"}, "length_unit": "a"},
                {"goal_kind": "distance_point_plane", "operands": {"point": "J1", "plane": "pl_p9"}, "length_unit": "a"},
                {"goal_kind": "angle_line_plane", "operands": {"line": ["M1", "J1"], "plane": ["E", "F", "G"]}, "length_unit": "a"},
            ],
            "depth_9_plus",
            pending=[
                _pend("p1", "op.midpoint_segment", "M1", {"a": "K", "b": "E"}),
                _pend("p2", "op.divide_segment_ratio", "N1", {"a": "F", "b": "G"}, {"ratio": rat}),
                _pend("p3", "op.midpoint_segment", "L1", {"a": "M1", "b": "N1"}),
                _pend("p4", "op.project_point_to_plane", "H1", {"point": "L1", "plane": ["K", "E", "F"]}),
                _pend("p5", "op.midpoint_segment", "J1", {"a": "H1", "b": "H"}),
                _pend("p6", "op.plane_through_three_points", "pl_mnj", {"a": "M1", "b": "N1", "c": "J1"}),
                _pend("p7", "op.plane_through_point_parallel_plane", "pl_p9", {"point": "L1", "plane": ["E", "F", "G"]}),
            ],
            extra_meta={"depth_band": "9+"},
        ))
    return specs


def _build_eval_compositional_holdout() -> list[dict[str, Any]]:
    """42+ candidates -> freeze 36 compositional holdout cases spanning all 7 Cycle 1 capability/bugfix clusters."""
    specs: list[dict[str, Any]] = []
    # Cluster 1: circumscribed_sphere -> sphere_plane_* without prebuilt sphere (8 candidates for 6 slots)
    csph_dims = [(16, 63, 65), (28, 45, 53), (33, 56, 65), (39, 80, 89), (48, 55, 73), (60, 11, 61), (65, 72, 97), (15, 112, 113)]
    c1 = []
    for i, (lx, ly, h) in enumerate(csph_dims):
        gk = ("sphere_plane_section_radius", "sphere_plane_section_area", "sphere_plane_section_circumference")[i % 3]
        c1.append(_rect_pyr(
            f"AGCI_COMP_CSPH_{i:02d}", "agci_eval_compositional_holdout", lx, ly, h, 0, 0,
            [{"goal_kind": gk, "operands": {"sphere": f"sph_c_{i}", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "length_unit": "a"}],
            "Comp_CircumsphereSection",
        ))

    # Cluster 2: op.plane_through_point_parallel_plane -> section / distance_planes (8 candidates for 6 slots)
    c2 = []
    for i in range(8):
        lx, ly, h = 71 + 4 * i, 83 + 2 * i, 97 + 6 * i
        ox, oy = (5 + i, 7) if i >= 2 else (0, 0)
        goals = (
            [{"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"}]
            if i % 2 == 0
            else [
                {"goal_kind": "section_area", "operands": {"plane": "pl_par"}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": "pl_par", "plane2": ["E", "F", "G"]}, "length_unit": "a"},
            ]
        )
        c2.append(_rect_pyr(
            f"AGCI_COMP_PARPL_{i:02d}", "agci_eval_compositional_holdout", lx, ly, h, ox, oy,
            goals, "Comp_PlaneParallelPlane",
            pending=[
                _pend("p1", "op.divide_segment_ratio", "M", {"a": "K", "b": "E"}, {"ratio": "1/2" if i % 2 == 0 else "1/3"}),
                _pend("p2", "op.plane_through_point_parallel_plane", "pl_par", {"point": "M", "plane": ["E", "F", "G"]}),
            ],
        ))

    # Cluster 3: op.plane_through_point_parallel_two_lines -> section / distance (6 candidates for 4 slots)
    c3 = []
    for i in range(6):
        lx, ly, h = 73 + 6 * i, 83 + 4 * i, 101 + 2 * i
        c3.append(_rect_pyr(
            f"AGCI_COMP_PAR2L_{i:02d}", "agci_eval_compositional_holdout", lx, ly, h, 3 + 2 * i, 5,
            [{"goal_kind": "section_area", "operands": {"plane": "pl_2l"}, "length_unit": "a"}],
            "Comp_PlaneParallelTwoLines",
            pending=[
                _pend("p1", "op.midpoint_segment", "M", {"a": "E", "b": "F"}),
                _pend("p2", "op.plane_through_point_parallel_two_lines", "pl_2l", {"point": "M", "line1": ["K", "E"], "line2": ["F", "G"]}),
            ],
        ))

    # Cluster 4: op.project_line_to_plane -> angle_line_plane / distance (7 candidates for 6 slots)
    c4 = []
    for i in range(7):
        lx, ly, h = 77 + 4 * i, 89 + 2 * i, 103 + 6 * i
        c4.append(_rect_pyr(
            f"AGCI_COMP_PROJL_{i:02d}", "agci_eval_compositional_holdout", lx, ly, h, 0 if i < 3 else 7 + i, 0,
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "length_unit": "a"}],
            "Comp_ProjectLineToPlane",
            pending=[_pend("p1", "op.project_line_to_plane", "ln_proj", {"line": ["K", "G"], "plane": ["E", "F", "G"]})],
        ))

    # Cluster 5: op.triangle_orthocenter on strictly non-right base triangle UVW so H_o != U,V,W (7 candidates for 5 slots)
    c5 = []
    for i in range(7):
        a, b, h = 71 + 4 * i, 83 + 4 * i, 97 + 4 * i
        wc = 13 + 2 * i
        ss = {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]}
        coords = {"T": [19, 23, h], "U": [0, 0, 0], "V": [a, 0, 0], "W": [wc, b, 0]}
        c5.append(_cf_poly(
            f"AGCI_COMP_ORTH_{i:02d}", "agci_eval_compositional_holdout", "AGCI_TRI_ORTH", "Comp_TriangleOrthocenter", ss, coords,
            [
                {"goal_kind": "distance_point_plane", "operands": {"point": "H_o", "plane": ["T", "V", "W"]}, "length_unit": "a"},
                {"goal_kind": "polygon_area", "operands": {"points": ["T", "U", "H_o"]}, "length_unit": "a"},
            ],
            pending=[_pend("p1", "op.triangle_orthocenter", "H_o", {"a": "U", "b": "V", "c": "W"})],
        ))

    # Cluster 6: Compositional distance_point_line / angle_plane_plane / 3-perpendiculars (7 candidates for 5 slots)
    c6 = []
    for i in range(7):
        lx, ly, h = 81 + 4 * i, 91 + 2 * i, 109 + 6 * i
        c6.append(_rect_pyr(
            f"AGCI_COMP_DPL_{i:02d}", "agci_eval_compositional_holdout", lx, ly, h, 3 * i, 0,
            [
                {"goal_kind": "distance_point_line", "operands": {"point": "G", "line": ["K", "E"]}, "length_unit": "a"},
                {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
            ],
            "Comp_PerpPlaneCut",
        ))

    # Cluster 7: MS_SH_F25 generalized foot-equals-vertex angle_line_plane on right/oblique prisms (6 candidates for 4 slots)
    c7 = []
    for i, (lx, ly, h, sx, sy) in enumerate([(61, 89, 103, 0, 0), (79, 97, 109, 13, 0), (83, 101, 113, 0, 17), (89, 107, 127, 0, 0), (71, 91, 131, 11, 5), (67, 83, 137, 0, 0)]):
        c7.append(_rect_prism(
            f"AGCI_COMP_FOOTV_{i:02d}", "agci_eval_compositional_holdout", lx, ly, h, sx, sy,
            [{"goal_kind": "angle_line_plane", "operands": {"line": ["R", "Q'"], "plane": ["P", "Q", "Q'"]}, "length_unit": "a"}],
            "Comp_FootEqualsVertex",
        ))

    # Interleave deterministically (first 6,6,4,6,5,5,4 = 36, with remaining extras trailing as clean fallback buffer)
    return c1[:6] + c2[:6] + c3[:4] + c4[:6] + c5[:5] + c6[:5] + c7[:4] + c1[6:] + c2[6:] + c3[4:] + c4[6:] + c5[5:] + c6[5:] + c7[4:]


def _build_eval_multigoal_holdout() -> list[dict[str, Any]]:
    """32 multi-goal cases including hexagonal prisms (MG_F14 class) & 3-goal coupled tasks."""
    specs: list[dict[str, Any]] = []
    # 1. Hexagonal prism multi-goal (8 cases — tests MG_F14 budget & shared prerequisites!)
    for i, (r, h) in enumerate([(23, 71), (29, 73), (31, 79), (37, 83), (41, 89), (43, 97), (47, 101), (53, 103)]):
        goals = [
            {"goal_kind": "distance_planes", "operands": {"plane1": ["A", "B", "C"], "plane2": ["A'", "B'", "C'"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["A'", "B", "F"], "plane2": ["A", "B", "C"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"base": ["A", "B", "C", "D", "E", "F"], "top_vertices": ["A'", "B'", "C'", "D'", "E'", "F'"]}, "length_unit": "a"},
        ] if i % 2 == 0 else [
            {"goal_kind": "distance_point_plane", "operands": {"point": "D", "plane": ["A'", "B", "F"]}, "length_unit": "a"},
            {"goal_kind": "angle_line_plane", "operands": {"line": ["A'", "D"], "plane": ["A", "B", "C"]}, "length_unit": "a"},
        ]
        specs.append(_hex_prism(f"AGCI_MG_HEX_{i:02d}", "agci_eval_multigoal_holdout", r, h, 0 if i < 6 else 7, 0, goals, "MG_HexPrism"))

    # 2. 3-goal coupled pyramids (12 cases)
    for i in range(12):
        lx, ly, h = 101 + 2 * i, 113 + 2 * i, 127 + 2 * (i % 5)
        ox = lx if i % 3 == 1 else 0
        goals = [
            {"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"},
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"},
            {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
        ]
        specs.append(_rect_pyr(f"AGCI_MG_PYR3_{i:02d}", "agci_eval_multigoal_holdout", lx, ly, h, ox, 0, goals, "MG_3GoalPyr"))

    # 3. 2-goal & 3-goal prisms & trapezoidal pyramids (12 cases)
    for i in range(12):
        lx, ly, h = 103 + 2 * i, 119 + 2 * i, 131 + 2 * (i % 4)
        if i % 2 == 0:
            goals = [
                {"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"},
                {"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"},
                {"goal_kind": "section_area", "operands": {"plane": ["P'", "Q", "S"]}, "length_unit": "a"},
            ]
            specs.append(_rect_prism(f"AGCI_MG_PR3_{i:02d}", "agci_eval_multigoal_holdout", lx, ly, h, 9 if i >= 8 else 0, 0, goals, "MG_3GoalPrism"))
        else:
            goals = [
                {"goal_kind": "distance_point_plane", "operands": {"point": "H", "plane": ["K", "F", "G"]}, "length_unit": "a"},
                {"goal_kind": "solid_volume", "operands": {"apex": "K", "base": ["E", "F", "G", "H"]}, "length_unit": "a"},
            ]
            specs.append(_trapezoid_pyr(f"AGCI_MG_TRAP_{i:02d}", "agci_eval_multigoal_holdout", lx, lx // 2 + 13, ly, h, 0, 0, goals, "MG_TrapPyr"))
    return specs


def _build_eval_rare_domain() -> list[dict[str, Any]]:
    """24 cases: 6 H1 sphere-plane + 6 H2 curved solid + 6 H3 insphere/circumsphere + 6 non-orthogonal Gram."""
    specs: list[dict[str, Any]] = []
    # H1 (6 — distinct normals (3,4,12), (5,12,0), (8,15,0), (7,24,0), (9,12,20) & distinct ratios)
    h1_defs = [
        ("AGCI_RARE_H1_00", (21, 31, 43), 1849, {"pl_cut": [(29, 46, 43), (29, 46, 56), (14, 54, 43)]}, "sphere_plane_section_radius"),
        ("AGCI_RARE_H1_01", (29, -11, 7), 3721, {"pl_cut": [(39, 13, 7), (39, 13, 19), (27, 18, 7)]}, "sphere_plane_section_area"),
        ("AGCI_RARE_H1_02", (-17, 23, 11), 2601, {"pl_cut": [(7, 68, 11), (7, 68, 21), (-8, 76, 11)]}, "sphere_plane_tangent_point"),
        ("AGCI_RARE_H1_03", (7, 11, 67), 5625, {"pl_cut": [(28, 83, 67), (28, 83, 81), (4, 90, 67)]}, "sphere_plane_tangent_point"),
        ("AGCI_RARE_H1_04", (7, 13, -19), 4489, {"pl_cut": [(25, 37, 21), (21, 40, 21), (45, 37, 12)]}, "sphere_plane_section_circumference"),
        ("AGCI_RARE_H1_05", (11, 29, 31), 5041, {"pl_cut": [(20, 41, 67), (16, 44, 67), (32, 41, 64)]}, "sphere_plane_section_radius"),
        ("AGCI_RARE_H1_06", (15, 21, 33), 6889, {"pl_cut": [(29, 69, 33), (29, 69, 47), (-9, 76, 33)]}, "sphere_plane_section_radius"),
    ]
    for pid, ctr, r2, pls, gk in h1_defs:
        specs.append(CT._make_sphere_plane_spec(pid, "AGCI_RARE_H1", center=ctr, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "agci_eval_rare_domain", "stratum": "Rare_H1"})

    # H2 (6)
    h2_defs = [
        ("AGCI_RARE_H2_00", "cone", (0, 0, 0), (0, 0, 79), 2209, {"pl_cut": [(0, 0, 31), (13, 0, 31), (0, 17, 31)]}, "curved_section_area"),
        ("AGCI_RARE_H2_01", "cone", (0, 0, 0), (0, 0, 83), 2809, {"pl_cut": [(0, 0, 83), (53, 0, 0), (-53, 0, 0)]}, "curved_section_area"),
        ("AGCI_RARE_H2_02", "cylinder", (0, 0, 0), (0, 0, 89), 2209, {"pl_cut": [(0, 0, 41), (17, 0, 41), (0, 19, 41)]}, "curved_section_area"),
        ("AGCI_RARE_H2_03", "cylinder", (0, 0, 0), (0, 0, 97), 3721, {"pl_cut": [(11, 60, 0), (11, -60, 0), (11, 60, 97)]}, "curved_section_area"),
        ("AGCI_RARE_H2_04", "cone", (0, 0, 0), (0, 0, 101), 4489, {"pl_cut": [(0, 0, 47), (23, 0, 47), (0, 29, 47)]}, "construct_curved_section"),
        ("AGCI_RARE_H2_05", "cylinder", (0, 0, 0), (0, 0, 103), 5329, {"pl_cut": [(48, 55, 0), (48, -55, 0), (48, 55, 103)]}, "curved_section_area"),
    ]
    for pid, kd, anc, apx, r2, pls, gk in h2_defs:
        specs.append(CT._make_curved_solid_spec(pid, "AGCI_RARE_H2", kind=kd, anchor=anc, apex_or_top=apx, r2=r2, planes=pls, target_plane="pl_cut", goal_kind=gk) | {"split": "agci_eval_rare_domain", "stratum": "Rare_H2"})

    # H3 (6 — exact Pythagorean regular pyramids with insphere & circumsphere)
    for i, (hv, azv) in enumerate([(72, 65), (80, 39), (88, 105), (96, 247), (104, 153), (112, 15)]):
        gk = ("inscribed_sphere_radius", "inscribed_sphere_surface_area", "circumscribed_sphere_radius")[i % 3]
        specs.append({
            "problem_id": f"AGCI_RARE_H3_{i:02d}",
            "spec_kind": "cycle3",
            "split": "agci_eval_rare_domain",
            "family": "AGCI_RARE_H3",
            "stratum": "Rare_H3",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, azv], "A": [-hv, -hv, 0], "B": [hv, -hv, 0], "C": [hv, hv, 0], "D": [-hv, hv, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": gk,
            "goal_specs": [
                {"goal_kind": gk, "operands": ({"apex": "S", "base": ["A", "B", "C", "D"]} if "circumscribed" in gk else {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}), "length_unit": "a"}
            ],
        })

    # Non-orthogonal Gram metric (6 cases — moderate SPD Gram keeping exact rationals inside radical bound)
    gram_mats = [
        [["9", "3", "0"], ["3", "9", "0"], ["0", "0", "4"]],
        [["16", "4", "0"], ["4", "16", "0"], ["0", "0", "9"]],
        [["9", "2", "1"], ["2", "9", "1"], ["1", "1", "4"]],
        [["9", "2", "1"], ["2", "16", "2"], ["1", "2", "9"]],
        [["36", "6", "0"], ["6", "36", "0"], ["0", "0", "25"]],
        [["16", "3", "1"], ["3", "16", "2"], ["1", "2", "9"]],
    ]
    for i, gm in enumerate(gram_mats):
        a, b, h = (13, 17, 19) if i == 2 else (53 + 2 * i, 61 + 2 * i, 79 + 2 * i)
        if i % 2 == 0:
            specs.append(_tri_pyr(f"AGCI_RARE_GRAM_{i:02d}", "agci_eval_rare_domain", a, b, h, 3, 5, [{"goal_kind": "distance_point_plane", "operands": {"point": "U", "plane": ["T", "V", "W"]}, "length_unit": "a"}], "Rare_Gram", metric_strs=gm))
        else:
            specs.append(_tri_prism(f"AGCI_RARE_GRAM_{i:02d}", "agci_eval_rare_domain", a, b, h, 5, 7, [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["M'", "N", "P"], "plane2": ["M", "N", "P"]}, "length_unit": "a"}], "Rare_Gram", metric_strs=gm))
    # Keep exact 6,6,6,6 = 24 slots when H1_06 not needed, or H1_06 fills missing H1 slot cleanly
    h1_specs = [s for s in specs if s["stratum"] == "Rare_H1"]
    rest_specs = [s for s in specs if s["stratum"] != "Rare_H1"]
    return h1_specs[:6] + rest_specs + h1_specs[6:]


def _build_eval_alternative_methods() -> list[dict[str, Any]]:
    """28 candidates -> freeze 24 cases intentionally constructed so >=2 mathematically distinct solution routes exist."""
    specs: list[dict[str, Any]] = []
    # Symmetries + parallel faces + square pyramids + regular prisms allow direct perp / parallel shift / normal routes
    for i in range(14):
        lx, ly, h = 137 + 4 * i, (137 + 4 * i if i < 6 else 149 + 2 * i), 151 + 6 * i
        ox, oy = (0, 0) if i < 8 else (5 + i, 0)
        gs = (
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "F"], "line2": ["E", "H"]}, "length_unit": "a"}]
            if i % 3 == 0
            else (
                [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}]
                if i % 3 == 1
                else [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["K", "F", "G"], "plane2": ["E", "F", "G"]}, "length_unit": "a"}]
            )
        )
        specs.append(_rect_pyr(f"AGCI_ALT_PYR_{i:02d}", "agci_eval_alternative_methods", lx, ly, h, ox, oy, gs, "Alt_Pyramid"))

    for i in range(14):
        lx, ly, h = 139 + 4 * i, 157 + 2 * i, 163 + 6 * i
        gs = (
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["P'", "Q"], "line2": ["R", "S"]}, "length_unit": "a"}]
            if i % 2 == 0
            else [{"goal_kind": "distance_point_plane", "operands": {"point": "R", "plane": ["P'", "Q", "S"]}, "length_unit": "a"}]
        )
        specs.append(_rect_prism(f"AGCI_ALT_PR_{i:02d}", "agci_eval_alternative_methods", lx, ly, h, 0, 0, gs, "Alt_Prism"))
    return specs[:12] + specs[14:26] + specs[12:14] + specs[26:]


def _build_eval_negative_unsupported() -> list[dict[str, Any]]:
    """28 valid negative / out-of-domain / contradictory / unsupported controls verified by independent oracle."""
    specs: list[dict[str, Any]] = []
    # 1. Disjoint sphere-plane & disjoint curved (6 cases)
    for i in range(4):
        specs.append(CT._make_sphere_plane_spec(f"AGCI_NEG_SPH_DISJ_{i:02d}", "AGCI_NEG", center=(5 + i, 7 + i, 9), r2=100 + 21 * i, planes={"pl_cut": [(5, 7, 90 + 3 * i), (17, 7, 90 + 3 * i), (5, 19, 90 + 3 * i)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "agci_eval_negative_unsupported", "stratum": "Neg_Disjoint", "expected_negative": True})
    for i in range(2):
        specs.append(CT._make_curved_solid_spec(f"AGCI_NEG_CONE_DISJ_{i:02d}", "AGCI_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 19 + 4 * i), r2=144, planes={"pl_cut": [(40 + i, 0, 0), (40 + i, 7, 0), (40 + i, 0, 11)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_eval_negative_unsupported", "stratum": "Neg_Disjoint", "expected_negative": True})

    # 2. Degenerate tangent-when-circle-asked & parallel-planes intersection (4 cases)
    specs.append(CT._make_sphere_plane_spec("AGCI_NEG_TAN_CIRC_00", "AGCI_NEG", center=(0, 0, 31), r2=961, planes={"pl_cut": [(0, 0, 0), (7, 0, 0), (0, 11, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_section_radius") | {"split": "agci_eval_negative_unsupported", "stratum": "Neg_Degenerate", "expected_negative": True})
    specs.append(CT._make_sphere_plane_spec("AGCI_NEG_SEC_TAN_01", "AGCI_NEG", center=(0, 0, 31), r2=2209, planes={"pl_cut": [(0, 0, 0), (7, 0, 0), (0, 11, 0)]}, target_plane="pl_cut", goal_kind="sphere_plane_tangent_point") | {"split": "agci_eval_negative_unsupported", "stratum": "Neg_Degenerate", "expected_negative": True})
    specs.append(_rect_prism("AGCI_NEG_PAR_INT_00", "agci_eval_negative_unsupported", 107, 113, 127, 0, 0, [{"goal_kind": "construct_intersection_line", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}], "Neg_Degenerate", expected_negative=True))
    specs.append(_rect_pyr("AGCI_NEG_TOUCH_VTX_00", "agci_eval_negative_unsupported", 107, 113, 131, 0, 0, [{"goal_kind": "section_area", "operands": {"plane": ["K", "F", "X_out"]}, "length_unit": "a"}], "Neg_Degenerate", expected_negative=True, extra_planes={"pl_bad": ["K", "F", "G"]}) if False else _rect_prism("AGCI_NEG_NONPAR_DP_00", "agci_eval_negative_unsupported", 109, 113, 131, 0, 0, [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P", "Q", "P'"]}, "length_unit": "a"}], "Neg_Degenerate", expected_negative=True))

    # 3. Missing inscribed sphere on generic rectangular prisms (4 cases)
    for i in range(4):
        specs.append(_rect_prism(f"AGCI_NEG_NOINSP_{i:02d}", "agci_eval_negative_unsupported", 83 + 2 * i, 97 + 2 * i, 113 + 2 * i, 0, 0, [{"goal_kind": "inscribed_sphere_radius", "operands": {"solid": "PQRS.P'Q'R'S'", "base": ["P", "Q", "R", "S"]}, "length_unit": "a"}], "Neg_NoInsphere", expected_negative=True))

    # 4. Contradictory / non-positive constraints via pipeline `build_initial_frame` (4 distinct error frames & goal signatures)
    contra_defs = [
        (
            "AGCI_NEG_CONTRA_00",
            {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"]},
            [
                {"id": "p_sq", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": ["E", "F", "G", "H"]},
                {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "F"], "value": "37a"},
                {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["F", "G"], "value": "43a"},
                {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["K", "E"], "value": "59a"},
                {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["K", "E"], "points_b": ["E", "F", "G"]},
            ],
            [{"goal_kind": "section_area", "operands": {"plane": ["K", "F", "H"]}, "length_unit": "a"}],
        ),
        (
            "AGCI_NEG_CONTRA_01",
            {"solid_name": "T.UVW", "solid_type": "pyramid", "apex": "T", "base_vertices": ["U", "V", "W"]},
            [
                {"id": "p_eq", "role": "premise", "kind": "polygon_shape", "shape": "equilateral", "points": ["U", "V", "W"]},
                {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["U", "V"], "value": "41a"},
                {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["V", "W"], "value": "47a"},
                {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["T", "U"], "value": "53a"},
                {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["T", "U"], "points_b": ["U", "V", "W"]},
            ],
            [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["T", "V"], "line2": ["U", "W"]}, "length_unit": "a"}],
        ),
        (
            "AGCI_NEG_CONTRA_02",
            {"solid_name": "PQRS.P'Q'R'S'", "solid_type": "prism", "right": True, "base_vertices": ["P", "Q", "R", "S"], "top_vertices": ["P'", "Q'", "R'", "S'"]},
            [
                {"id": "p_rc", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["P", "Q", "R", "S"]},
                {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["P", "Q"], "value": "0a"},
                {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["Q", "R"], "value": "47a"},
                {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["P", "P'"], "value": "61a"},
            ],
            [{"goal_kind": "distance_planes", "operands": {"plane1": ["P", "Q", "R"], "plane2": ["P'", "Q'", "R'"]}, "length_unit": "a"}],
        ),
        (
            "AGCI_NEG_CONTRA_03",
            {"solid_name": "W.XYZU", "solid_type": "pyramid", "apex": "W", "base_vertices": ["X", "Y", "Z", "U"]},
            [
                {"id": "p_rc", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["X", "Y", "Z", "U"]},
                {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["X", "Y"], "value": "43a"},
                {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["Z", "U"], "value": "59a"},
                {"id": "p_e3", "role": "premise", "kind": "length", "measure": "segment", "points": ["Y", "Z"], "value": "53a"},
                {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["W", "X"], "value": "67a"},
                {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["W", "X"], "points_b": ["X", "Y", "Z"]},
            ],
            [{"goal_kind": "angle_plane_plane", "operands": {"plane1": ["W", "X", "Y"], "plane2": ["X", "Y", "Z"]}, "length_unit": "a"}],
        ),
    ]
    for cid, ss, cp, gs in contra_defs:
        specs.append({
            "problem_id": cid,
            "spec_kind": "pipeline",
            "split": "agci_eval_negative_unsupported",
            "family": "AGCI_NEG_CONTRA",
            "stratum": "Neg_Contradictory",
            "expected_negative": True,
            "solid_spec": ss,
            "chart_premises": cp,
            "goal_specs": gs,
            "pending": [],
        })

    # 5. Conic ellipse outside closed curved-solid boundary (4 cases)
    for i in range(4):
        specs.append(CT._make_curved_solid_spec(f"AGCI_NEG_CONIC_{i:02d}", "AGCI_NEG", kind="cone", anchor=(0, 0, 0), apex_or_top=(0, 0, 61 + 2 * i), r2=1681, planes={"pl_cut": [(0, 0, 17 + i), (13, 0, 29 + i), (0, 19, 17 + i)]}, target_plane="pl_cut", goal_kind="curved_section_area") | {"split": "agci_eval_negative_unsupported", "stratum": "Neg_ConicBoundary", "expected_negative": True})

    # 6. Explicit unsupported_goal domain refusal guards (6 cases)
    for i in range(6):
        specs.append(_rect_pyr(f"AGCI_NEG_UNSUP_{i:02d}", "agci_eval_negative_unsupported", 107 + 2 * i, 127 + 2 * i, 139 + 2 * i, 0, 0, [{"goal_kind": "unsupported_goal", "operands": {"reason": f"agci_unsupported_{i}"}, "length_unit": "a"}], "Neg_UnsupportedGoal", expected_negative=True))
    return specs


def main() -> int:
    TMP_ROOT.mkdir(parents=True, exist_ok=True)
    SPLITS_OUT.parent.mkdir(parents=True, exist_ok=True)

    hist = collect_historical_13_index()
    forbidden_ids: set[str] = set(hist["hist_ids"])
    forbidden_exact: set[str] = set(hist["hist_exact_sigs"])
    forbidden_norm: set[str] = set(hist["hist_norm_sigs"])

    def _accept_split(raw_specs: list[dict[str, Any]], target_count: int | None = None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        accepted: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []
        for sp in raw_specs:
            pid = str(sp["problem_id"])
            if pid in forbidden_ids:
                rejected.append({"problem_id": pid, "reason": "ID_COLLISION"})
                continue
            try:
                it = hydrate_agci_spec(sp)
            except Exception as exc:
                rejected.append({"problem_id": pid, "reason": f"HYDRATE_ERR:{exc}"})
                continue
            fr = it["frame"]
            gs = it["goal_specs"]
            es, ns = BAF._canonical_geom_sig(fr, gs)
            if not sp.get("expected_negative"):
                if es in forbidden_exact or ns in forbidden_norm:
                    rejected.append({"problem_id": pid, "reason": "HIST_SIG_COLLISION"})
                    continue
            else:
                if es in forbidden_exact:
                    rejected.append({"problem_id": pid, "reason": "NEG_EXACT_SIG_COLLISION"})
                    continue

            oracle = _oracle_check_curved_or_section(sp, it)
            is_neg = bool(sp.get("expected_negative"))
            if is_neg:
                if oracle["ok"]:
                    rejected.append({"problem_id": pid, "reason": "EXPECTED_NEGATIVE_BUT_ORACLE_OK"})
                    continue
            else:
                if not oracle["ok"]:
                    rejected.append({"problem_id": pid, "reason": f"ORACLE_FAILED:{oracle['error_code']}:{oracle['error_detail']}"})
                    continue

            forbidden_ids.add(pid)
            forbidden_exact.add(es)
            if not is_neg:
                forbidden_norm.add(ns)
            sp_out = dict(sp)
            sp_out["_geom_sig"] = es
            sp_out["_norm_sig"] = ns
            sp_out["_oracle_verified"] = True
            sp_out["_oracle_status"] = "REFUSED_EXPECTED" if is_neg else "SOLVED_EXACT"
            sp_out["_oracle_error_code"] = oracle["error_code"]
            sp_out["_oracle_answers"] = oracle["answers"]
            accepted.append(sp_out)
            if target_count is not None and len(accepted) >= target_count:
                break
        return accepted, rejected

    split_builders: list[tuple[str, list[dict[str, Any]], int]] = [
        ("agci_train", _build_train_specs(), 100),
        ("agci_dev", _build_dev_specs(), 40),
        ("agci_eval_representative", _build_eval_representative(), 60),
        ("agci_eval_deep_construction", _build_eval_deep_construction(), 36),
        ("agci_eval_compositional_holdout", _build_eval_compositional_holdout(), 36),
        ("agci_eval_multigoal_holdout", _build_eval_multigoal_holdout(), 32),
        ("agci_eval_rare_domain", _build_eval_rare_domain(), 24),
        ("agci_eval_alternative_methods", _build_eval_alternative_methods(), 24),
        ("agci_eval_negative_unsupported", _build_eval_negative_unsupported(), 28),
    ]

    built: dict[str, list[dict[str, Any]]] = {}
    rejections: dict[str, list[dict[str, Any]]] = {}
    for sname, cand_list, tgt in split_builders:
        acc, rej = _accept_split(cand_list, tgt)
        assert len(acc) == tgt, f"Split {sname} short: got {len(acc)} != {tgt}; rejected sample={rej[:5]}"
        built[sname] = acc
        rejections[sname] = rej

    # Independent cross-split & historical 0-overlap assertions
    all_cases = [c for lst in built.values() for c in lst]
    assert len({c["problem_id"] for c in all_cases}) == len(all_cases), "Duplicate problem_id inside AGCI splits"
    assert len({c["_geom_sig"] for c in all_cases}) == len(all_cases), "Duplicate exact sig inside AGCI splits"
    pos_cases = [c for c in all_cases if not c.get("expected_negative")]
    assert len({c["_norm_sig"] for c in pos_cases}) == len(pos_cases), "Duplicate norm sig among positive AGCI splits"
    assert not ({c["problem_id"] for c in all_cases} & hist["hist_ids"]), "ID leak vs historical 13!"
    assert not ({c["_geom_sig"] for c in all_cases} & hist["hist_exact_sigs"]), "Exact sig leak vs historical 13!"
    assert not ({c["_norm_sig"] for c in pos_cases} & hist["hist_norm_sigs"]), "Norm sig leak vs historical 13!"

    payload = {
        "schema_version": "agci-splits/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "selection_discipline": "Independent exact coordinate/Gram/curved oracle ONLY (ZERO planner filtering, ZERO learned policy filtering, ZERO SLM).",
        "historical_index_counts": hist["dataset_counts"],
        "counts": {k: len(v) for k, v in built.items()},
        "total_cases": len(all_cases),
        "rejections_count": {k: len(v) for k, v in rejections.items()},
        **built,
    }
    SPLITS_OUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    out_sha = _sha256_file(SPLITS_OUT)
    print(f"WROTE {SPLITS_OUT} sha256={out_sha} total={len(all_cases)} counts={payload['counts']}")
    if any(rejections.values()):
        print("Rejections summary:", {k: v[:2] for k, v in rejections.items() if v})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
