# -*- coding: utf-8 -*-
"""CIRC Cycle 1 — bounded domain-validation robustness sweep (no uncaught exception may escape the planner).

A fixed, preregistered grid of boundary / degenerate goal configurations across goal kinds that use exact
line/plane/section/solid measurements (line-plane, plane-plane, point projection, angles, sections through
edges/vertices, non-cutting planes, collinear polygons, zero segments, non-cyclic circumsphere bases). Each
case runs on M0 and the frozen Rel98 guide (selected candidate engine). The acceptance criterion is purely
reliability: the planner must return a typed status (GOAL_VERIFIED or a canonical refusal) and must never
let an exception escape. Output: `cycle1/domain_robustness_sweep.<label>.json`.
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import circ_common as C  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402


def _goal(kind: str, **ops: Any) -> dict[str, Any]:
    return {"goal_kind": kind, "operands": ops, "length_unit": "a"}


def build_specs() -> list[dict[str, Any]]:
    R, K = BG._rect_prism, BG._rect_pyr
    base = ["P", "Q", "R", "S"]
    rows: list[tuple[str, dict[str, Any]]] = []

    def box(cid: str, goals: list[dict[str, Any]], *, lx: int = 6, ly: int = 4, h: int = 5, sx: int = 0, sy: int = 0) -> None:
        rows.append((cid, R(cid, "circ", lx, ly, h, sx, sy, goals, "robustness")))

    def pyr(cid: str, goals: list[dict[str, Any]], *, ox: int = 2, oy: int = 1) -> None:
        rows.append((cid, K(cid, "circ", 6, 4, 5, ox, oy, goals, "robustness")))

    box("CIRC_RB_PT_PLANE_INCIDENT", [_goal("distance_point_plane", point="P", plane=["P", "Q", "R"])])
    box("CIRC_RB_PT_PLANE_TOP", [_goal("distance_point_plane", point="P'", plane=["P", "Q", "R"])])
    box("CIRC_RB_PT_LINE_INCIDENT", [_goal("distance_point_line", point="P", line=["P", "Q"])])
    box("CIRC_RB_PT_LINE_COLLINEAR_EXT", [_goal("distance_point_line", point="Q", line=["P", "Q"])])
    box("CIRC_RB_LINE_PLANE_INTERSECTING", [_goal("distance_line_plane", line=["P", "R'"], plane=["P", "Q", "R"])])
    box("CIRC_RB_LINE_PLANE_CONTAINED", [_goal("distance_line_plane", line=["P", "Q"], plane=["P", "Q", "R"])])
    box("CIRC_RB_LINE_PLANE_PARALLEL", [_goal("distance_line_plane", line=["P'", "Q'"], plane=["P", "Q", "R"])])
    box("CIRC_RB_ANGLE_LP_PARALLEL", [_goal("angle_line_plane", line=["P'", "Q'"], plane=["P", "Q", "R"])])
    box("CIRC_RB_ANGLE_LP_CONTAINED", [_goal("angle_line_plane", line=["P", "R"], plane=["P", "Q", "R"])])
    box("CIRC_RB_ANGLE_LP_PERP", [_goal("angle_line_plane", line=["P", "P'"], plane=["P", "Q", "R"])])
    box("CIRC_RB_ANGLE_LINES_PARALLEL", [_goal("angle_lines", line1=["P", "Q"], line2=["S'", "R'"])])
    box("CIRC_RB_ANGLE_LINES_COINCIDENT", [_goal("angle_lines", line1=["P", "Q"], line2=["Q", "P"])])
    box("CIRC_RB_ANGLE_LINES_ZERO_OPERAND", [_goal("angle_lines", line1=["P", "P"], line2=["Q", "R"])])
    box("CIRC_RB_ANGLE_LINES_PERP_SKEW", [_goal("angle_lines", line1=["P", "Q"], line2=["S", "S'"])])
    box("CIRC_RB_ANGLE_PP_PARALLEL", [_goal("angle_plane_plane", plane1=["P", "Q", "R"], plane2=["P'", "Q'", "R'"])])
    box("CIRC_RB_ANGLE_PP_COINCIDENT", [_goal("angle_plane_plane", plane1=["P", "Q", "R"], plane2=["Q", "R", "S"])])
    box("CIRC_RB_ANGLE_PP_PERP", [_goal("angle_plane_plane", plane1=["P", "Q", "R"], plane2=["P", "Q", "Q'"])])
    box("CIRC_RB_ANGLE_PP_COLLINEAR", [_goal("angle_plane_plane", plane1=["P", "Q", "Q"], plane2=["P", "Q", "Q'"])])
    box("CIRC_RB_DIST_PLANES_INTERSECTING", [_goal("distance_planes", plane1=["P", "Q", "R"], plane2=["P", "Q", "Q'"])])
    box("CIRC_RB_INTERSECTION_PARALLEL", [_goal("construct_intersection_line", plane1=["P", "Q", "R"], plane2=["P'", "Q'", "R'"])])
    box("CIRC_RB_SECTION_FACE_PLANE", [_goal("section_area", plane=["P", "Q", "R"])])
    box("CIRC_RB_SECTION_EDGE_TOUCH", [_goal("construct_section", plane=["P", "Q", "P'"])])
    box("CIRC_RB_SECTION_DIAGONAL", [_goal("section_area", plane=["P", "R", "R'"])])
    box("CIRC_RB_SECTION_COLLINEAR", [_goal("section_area", plane=["P", "Q", "Q"])])
    box("CIRC_RB_POLYGON_COLLINEAR", [_goal("polygon_area", points=["P", "Q", "Q"])])
    box("CIRC_RB_SEGMENT_ZERO", [_goal("segment_length", a="P", b="P")])
    box("CIRC_RB_POINT_DISTANCE_ZERO", [_goal("point_distance", a="P", b="P")])
    box("CIRC_RB_RATIO_ZERO_DEN", [_goal("length_ratio", segment1=["P", "Q"], segment2=["R", "R"])])
    box("CIRC_RB_VOLUME_PRISM", [_goal("solid_volume", base=base, top_vertices=["P'", "Q'", "R'", "S'"])])
    box("CIRC_RB_CIRCUM_OBLIQUE", [_goal("circumscribed_sphere_radius", base=base)], sx=2, sy=1)
    pyr("CIRC_RB_PYR_CIRCUM_RECT", [_goal("circumscribed_sphere_radius", base=["E", "F", "G", "H"])], ox=3, oy=2)
    pyr("CIRC_RB_PYR_SECTION_APEX_ONLY", [_goal("section_area", plane=["K", "E", "G"])])
    pyr("CIRC_RB_PYR_PT_PLANE", [_goal("distance_point_plane", point="K", plane=["E", "F", "G"])])
    pyr("CIRC_RB_PYR_SKEW_KE_FG", [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "E"], "line2": ["F", "G"]}, "length_unit": "a"}])
    pyr("CIRC_RB_PYR_INTERSECT_KE_KG", [{"goal_kind": "distance_skew_lines", "operands": {"line1": ["K", "E"], "line2": ["K", "G"]}, "length_unit": "a"}])
    return [{"case_id": cid, "spec": sp} for cid, sp in rows]


ARMS = (("selected_m0", C.SELECTED_ENGINE, None), ("selected_rel98", C.SELECTED_ENGINE, C.SELECTED_PROFILE))


def run() -> dict[str, Any]:
    planner = C.DynamicConstructionPlanner(mode="v2")
    facs = {prof: C.guide_factory(prof) for _a, _e, prof in ARMS if prof}
    rows: list[dict[str, Any]] = []
    for item in build_specs():
        try:
            hyd = BG.hydrate_agci_spec(item["spec"])
        except Exception as exc:  # frame-construction refusal happens before the planner; recorded separately
            rows.append({"case_id": item["case_id"], "arm": "frame", "status": "FRAME_REFUSED", "failure_code": type(exc).__name__, "detail": str(exc)[:160], "plan_count": 0, "answers": [], "uncaught_in_planner": False})
            continue
        for arm, engine, prof in ARMS:
            rec: dict[str, Any] = {"case_id": item["case_id"], "arm": arm}
            try:
                res, _ms = C.run_case(planner, hyd, engine=engine, guide_fac=facs.get(prof) if prof else None, max_plans=3)
                plans = list(res.plans or ())
                rec.update(status=res.status, failure_code=res.failure_code, plan_count=len(plans), answers=sorted({str(p.answer) for p in plans}), uncaught_in_planner=False)
            except Exception as exc:
                rec.update(status="UNCAUGHT_EXCEPTION", failure_code=type(exc).__name__, detail=str(exc)[:160], plan_count=0, answers=[], uncaught_in_planner=True, trace_tail=[ln.strip()[-160:] for ln in traceback.format_exc().splitlines()[-4:] if "File " not in ln])
            rows.append(rec)
    return {
        "schema": "circ-domain-robustness-sweep/1",
        "cases": len(build_specs()),
        "arms": [a for a, _e, _p in ARMS],
        "rows": rows,
        "uncaught_in_planner": sum(1 for r in rows if r.get("uncaught_in_planner")),
        "status_counts": {s: sum(1 for r in rows if r["status"] == s) for s in sorted({r["status"] for r in rows})},
    }


if __name__ == "__main__":
    doc = run()
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv else "postfix"
    doc["source_label"] = label
    for r in doc["rows"]:
        print(f"{r['case_id']:<36} {r['arm']:<15} {r['status']:<28} {str(r['failure_code']):<42} n={r['plan_count']} {r['answers'][:2]} {r.get('detail','')[:90]}")
    print("UNCAUGHT", doc["uncaught_in_planner"], doc["status_counts"])
    if "--write" in sys.argv:
        C.write_json(C.RUN_DIR / "cycle1" / f"domain_robustness_sweep.{label}.json", doc)
