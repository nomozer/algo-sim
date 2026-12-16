# -*- coding: utf-8 -*-
"""Shared harness helpers for Generalized Construction Reliability & Pedagogical Qualification (GCRPQ)."""
from __future__ import annotations

from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "generalized-construction-reliability-pedagogical-qualification"
_RUNS_DIR = Path(__file__).resolve().parents[6] / "backend" / "scripts" / "eval_tools" / "runs"

CRPF_DIR = _FIXTURES_RUNS_DIR / "construction-reasoning-pedagogical-fidelity"
CRPF_TOOLS = _RUNS_DIR / "construction-reasoning-pedagogical-fidelity" / "tools"
UCP_DIR = _FIXTURES_RUNS_DIR / "unified-construction-presentation-final-ss2-qualification"
UCP_TOOLS = _RUNS_DIR / "unified-construction-presentation-final-ss2-qualification" / "tools"

for _p in (str(CRPF_TOOLS), str(UCP_TOOLS), str(TOOLS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import crpf_common as C  # noqa: E402
import crpf_rubric_and_cases as CR  # noqa: E402
import ucp_rubric_and_cases as UR  # noqa: E402
from app.simulation.construction import bridge as B, policy as P, state as ST  # noqa: E402
from app.simulation.construction.operators import GoalSpec  # noqa: E402
from app.simulation.construction.objects import (  # noqa: E402
    CurvedSolidWitness,
    SphereWitness,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
)
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402

RUN_ID = "generalized-construction-reliability-pedagogical-qualification"
REPO_ROOT = C.REPO_ROOT
BACKEND_DIR = C.BACKEND_DIR
FRONTEND_DIR = C.FRONTEND_DIR
FRONTEND_DIST_DIR = C.FRONTEND_DIST_DIR
MAIN_ROOT = C.MAIN_ROOT
WT3_ROOT = C.WT3_ROOT
STORAGE_ROOT = C.STORAGE_ROOT
SS1_P10_STORAGE = C.SS1_P10_STORAGE
AMOCL_DATASET_PATH = C.AMOCL_DATASET_PATH

GCRPQ_WORK_ROOT = Path(
    os.environ.get("AXO_GCRPQ_WORK_ROOT") or str(STORAGE_ROOT / "research" / "SS2" / "gcrpq-working")
)

BASELINE_COMMIT = "96f940810841467df06950a2bed25a6c2897d6b6"
UCPFSQ_COMMIT = "9a7c73c5e11d100fd9c48d951cfd7ba3a0f86099"
CPSEQ_EVAL_COMMIT = C.CPSEQ_EVAL_COMMIT
FROZEN_CPSEQ_APP_TREE = C.FROZEN_CPSEQ_APP_TREE

REL98_PROFILE = C.REL98_PROFILE
REL98_SHA256 = C.REL98_SHA256
REL98_WEIGHTS_SHA256 = C.REL98_WEIGHTS_SHA256
CPSEQ_ENGINE = C.CPSEQ_ENGINE
WORK_UNITS_DEFAULT = dict(C.WORK_UNITS_DEFAULT)
BUDGET_COMMON = dict(C.BUDGET_COMMON)

DynamicConstructionPlanner = C.DynamicConstructionPlanner
SearchBudget = C.SearchBudget
guide_factory = C.guide_factory
run_case = C.run_case
sha256_file = C.sha256_file
sha256_bytes = C.sha256_bytes
run_git = C.run_git
load_regression_pools = C.load_regression_pools
holdout69_fingerprints = C.holdout69_fingerprints
free_disk_gib = C.free_disk_gib
dir_size_mib = C.dir_size_mib
norm_text_key = C.norm_text_key
text_sha256 = C.text_sha256


def make_run_dirs() -> dict[str, Path]:
    subs = {
        "run": RUN_DIR,
        "tools": TOOLS_DIR,
        "preregistered": RUN_DIR / "preregistered",
        "receipts": RUN_DIR / "receipts",
        "screenshots": RUN_DIR / "screenshots",
        "contact_sheets": RUN_DIR / "contact_sheets",
    }
    for d in subs.values():
        d.mkdir(parents=True, exist_ok=True)
    return subs


def _forbidden_regex() -> re.Pattern[str]:
    return C._forbidden_regex()


def sanitize_text(txt: str) -> str:
    replacements = (
        (str(GCRPQ_WORK_ROOT), "<GCRPQ_WORK>"),
        (str(GCRPQ_WORK_ROOT).replace("\\", "/"), "<GCRPQ_WORK>"),
    )
    out = txt
    for src, dst in replacements:
        out = out.replace(src, dst)
    out = C.sanitize_text(out)
    pat = _forbidden_regex()
    if pat.search(out):
        out = pat.sub("<LOCAL_PATH>/", out)
    return out


def write_json_clean(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    clean = sanitize_text(raw)
    if _forbidden_regex().search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def write_text_clean(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = sanitize_text(text)
    if _forbidden_regex().search(clean):
        raise ValueError(f"Host path leak detected writing {path.name}")
    path.write_text(clean, encoding="utf-8")


def materialize_blind_case(spec: dict[str, Any]) -> tuple[str, ST.InitialGeometryFrame | None, tuple[GoalSpec, ...], dict[str, Any]]:
    """Materialize one preregistered independent qualification case from declarative JSON."""
    cid = str(spec["case_id"])
    kind = str(spec["spec_kind"])
    pt = str(spec["problem_text"])
    if kind == "typed_fact_next_v2":
        br = B.bridge_verified_facts_to_construction_input(
            case_id=cid,
            problem_text=pt,
            raw_facts_payload=spec["payload"],
        )
        return cid, br.frame, br.goal_specs, {
            "bridge_accepted": bool(br.accepted),
            "bridge_status": "ACCEPTED" if br.accepted else "REFUSED",
            "bridge_code": str(br.source_gate_code),
        }

    def _make_metric(cfg: dict[str, Any]) -> tuple[M.Metric, tuple[tuple[str, ...], ...]]:
        raw_g = cfg.get("chart_metric")
        if raw_g is not None:
            rows = tuple(tuple(Fraction(str(x)) for x in row) for row in raw_g)
            m_strs = tuple(tuple(str(x) for x in row) for row in rows)
            return M.Metric(g=rows), m_strs
        m_id = M.Metric.euclidean() if hasattr(M.Metric, "euclidean") else M.Metric(
            g=((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))
        )
        return m_id, (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))

    if kind == "poly_frame_v1":
        cfg = spec["poly_config"]
        lu = str(cfg.get("length_unit") or "1")
        pts = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in cfg["points"].items()}
        chart_m, m_strs = _make_metric(cfg)
        poly_verts_order = list(cfg["poly_vertices"])
        v_idx = {lbl: i for i, lbl in enumerate(poly_verts_order)}
        faces_spec: list[tuple[str, list[str]]] = [(str(fn), list(fv)) for fn, fv in cfg["faces"]]
        poly = S.Polyhedron(
            vertices=tuple(pts[l] for l in poly_verts_order),
            faces=tuple(tuple(v_idx[v] for v in fv) for _fn, fv in faces_spec),
        )
        edges = [tuple(e) for e in cfg["edges"]]
        segs: dict[str, E.Segment3] = {}
        lines: dict[str, E.Line3] = {}
        planes: dict[str, E.Plane3] = {}
        rels: list[tuple[str, tuple[str, ...], bool]] = []
        with M.using(chart_m):
            for u, v in edges:
                seg = E.Segment3.between(pts[u], pts[v])
                ln = E.Line3.through(pts[u], pts[v])
                segs[f"seg_{u}_{v}"] = seg
                lines[f"ln_{u}_{v}"] = ln
                lk = canonical_line_key(ln)
                rels.append(("point_on_line", (canonical_point_key(pts[u]), lk), False))
                rels.append(("point_on_line", (canonical_point_key(pts[v]), lk), False))
            for fname, fverts in faces_spec:
                pl = E.Plane3.through(pts[fverts[0]], pts[fverts[1]], pts[fverts[2]])
                planes[fname] = pl
                plk = canonical_plane_key(pl)
                for fv in fverts:
                    if pl.signed_eval(pts[fv]) == 0:
                        rels.append(("point_on_plane", (canonical_point_key(pts[fv]), plk), False))
                for i in range(len(fverts)):
                    u, v = fverts[i], fverts[(i + 1) % len(fverts)]
                    lk = canonical_line_key(E.Line3.through(pts[u], pts[v]))
                    rels.append(("line_in_plane", (lk, plk), False))
            for pl_id, pspec in (cfg.get("extra_planes") or {}).items():
                if "three_points" in pspec:
                    p1, p2, p3 = pspec["three_points"]
                    planes[pl_id] = E.Plane3.through(pts[p1], pts[p2], pts[p3])
                else:
                    planes[pl_id] = E.Plane3(
                        point=E.Vec3(*(Fraction(x) for x in pspec["point"])),
                        normal=E.Vec3(*(Fraction(x) for x in pspec["normal"])),
                    )
            for rk, rargs in (cfg.get("given_relations") or ()):
                mapped_args: list[str] = []
                for atyp, aval in rargs:
                    if atyp == "pt":
                        mapped_args.append(canonical_point_key(pts[aval]))
                    elif atyp == "pl":
                        mapped_args.append(canonical_plane_key(planes[aval]))
                    elif atyp == "ln":
                        ln_obj = lines.get(aval)
                        if ln_obj is None and isinstance(aval, str) and aval.startswith("ln_"):
                            parts = aval.split("_", 2)
                            if len(parts) == 3:
                                ln_obj = lines.get(f"ln_{parts[2]}_{parts[1]}")
                        if ln_obj is None:
                            raise KeyError(aval)
                        mapped_args.append(canonical_line_key(ln_obj))
                rels.append((str(rk), tuple(mapped_args), False))
        pending = tuple(
            ST.PendingConstruction(
                req_id=str(pc["req_id"]),
                operator_id=str(pc["operator_id"]),
                output_label=str(pc["output_label"]),
                input_refs=dict(pc.get("input_refs") or {}),
                params=dict(pc.get("params") or {}),
                source_fact_ref=str(pc.get("source_fact_ref") or ""),
                description=str(pc.get("description") or ""),
            )
            for pc in (cfg.get("pending_constructions") or ())
        )
        fr = ST.InitialGeometryFrame(
            case_id=cid,
            problem_text=pt,
            length_unit=lu,
            chart_metric=chart_m,
            chart_metric_strs=m_strs,
            points=pts,
            lines=lines,
            segments=segs,
            planes=planes,
            polyhedron=poly,
            given_relations=tuple(dict.fromkeys(rels)),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=pending,
        )
        goals = tuple(GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or lu)) for g in cfg["goals"])
        return cid, fr, goals, {"bridge_accepted": True, "bridge_status": "WORKLOAD", "bridge_code": "OK"}

    if kind == "sphere_frame_v1":
        cfg = spec["sphere_config"]
        lu = str(cfg.get("length_unit") or "1")
        pts = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in cfg["points"].items()}
        chart_m, m_strs = _make_metric(cfg)
        c_lbl = str(cfg["center_label"])
        r_val = Fraction(str(cfg["radius"]))
        c_pt = pts[c_lbl]
        sph = SphereWitness(
            center=c_pt,
            radius_sq=r_val * r_val,
            rim_point=E.Vec3(c_pt.x + r_val, c_pt.y, c_pt.z),
            vertex_count=0,
            sphere_kind="given",
        )
        planes: dict[str, E.Plane3] = {}
        for pl_id, pspec in (cfg.get("planes") or {}).items():
            if "three_points" in pspec:
                p1, p2, p3 = pspec["three_points"]
                planes[pl_id] = E.Plane3.through(pts[p1], pts[p2], pts[p3])
            else:
                planes[pl_id] = E.Plane3(
                    point=E.Vec3(*(Fraction(x) for x in pspec["point"])),
                    normal=E.Vec3(*(Fraction(x) for x in pspec["normal"])),
                )
        rels: list[tuple[str, tuple[str, ...], bool]] = []
        for pl_id, pl in planes.items():
            if pl.signed_eval(c_pt) == 0:
                rels.append(("point_on_plane", (canonical_point_key(c_pt), canonical_plane_key(pl)), False))
        fr = ST.InitialGeometryFrame(
            case_id=cid,
            problem_text=pt,
            length_unit=lu,
            chart_metric=chart_m,
            chart_metric_strs=m_strs,
            points=pts,
            lines={},
            segments={},
            planes=planes,
            polyhedron=None,
            spheres={"sph_main": sph},
            given_relations=tuple(rels),
            source_fact_refs={"sphere": ("s1",)},
            pending_constructions=(),
        )
        goals = tuple(GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or lu)) for g in cfg["goals"])
        return cid, fr, goals, {"bridge_accepted": True, "bridge_status": "WORKLOAD", "bridge_code": "OK"}

    if kind == "curved_frame_v1":
        cfg = spec["curved_config"]
        lu = str(cfg.get("length_unit") or "1")
        pts = {k: E.Vec3(Fraction(v[0]), Fraction(v[1]), Fraction(v[2])) for k, v in cfg["points"].items()}
        m_id = M.Metric.euclidean() if hasattr(M.Metric, "euclidean") else M.Metric(
            g=((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))
        )
        m_strs = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
        c_kind = str(cfg["solid_kind"])
        c_lbl = str(cfg["center_label"])
        t_lbl = str(cfg["top_label"])
        r_val = Fraction(cfg["radius"])
        cs = CurvedSolidWitness(
            kind=c_kind,
            anchor=pts[c_lbl],
            apex_or_top=pts[t_lbl],
            radius_sq=r_val * r_val,
            height_sq=None,
        )
        planes: dict[str, E.Plane3] = {}
        for pl_id, pspec in cfg["planes"].items():
            if "three_points" in pspec:
                p1, p2, p3 = pspec["three_points"]
                planes[pl_id] = E.Plane3.through(pts[p1], pts[p2], pts[p3])
            else:
                planes[pl_id] = E.Plane3(
                    point=E.Vec3(*(Fraction(x) for x in pspec["point"])),
                    normal=E.Vec3(*(Fraction(x) for x in pspec["normal"])),
                )
        lines = {
            lid: E.Line3.through(pts[lpts[0]], pts[lpts[1]])
            for lid, lpts in (cfg.get("lines") or {}).items()
        }
        segs = {
            sid: E.Segment3(pts[spts[0]], pts[spts[1]])
            for sid, spts in (cfg.get("segments") or {}).items()
        }
        rels: list[tuple[str, tuple[str, ...], bool]] = []
        for rk, rargs in cfg.get("given_relations") or ():
            mapped_args: list[str] = []
            for a_item in rargs:
                atyp, aval = a_item[0], a_item[1]
                if atyp == "pt":
                    mapped_args.append(canonical_point_key(pts[aval]))
                elif atyp == "pl":
                    mapped_args.append(canonical_plane_key(planes[aval]))
                elif atyp == "ln":
                    mapped_args.append(canonical_line_key(lines[aval]))
            rels.append((str(rk), tuple(mapped_args), False))
        fr = ST.InitialGeometryFrame(
            case_id=cid,
            problem_text=pt,
            length_unit=lu,
            chart_metric=m_id,
            chart_metric_strs=m_strs,
            points=pts,
            lines=lines,
            segments=segs,
            planes=planes,
            polyhedron=None,
            curved_solids={"csolid_main": cs},
            given_relations=tuple(rels),
            source_fact_refs={"curved_solid": ("s1",)},
            pending_constructions=(),
        )
        goals = tuple(GoalSpec(str(g["goal_kind"]), dict(g["operands"]), str(g.get("length_unit") or lu)) for g in cfg["goals"])
        return cid, fr, goals, {"bridge_accepted": True, "bridge_status": "WORKLOAD", "bridge_code": "OK"}

    raise ValueError(f"Unknown blind case spec_kind={kind!r}")
