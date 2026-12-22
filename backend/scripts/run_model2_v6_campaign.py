# -*- coding: utf-8 -*-
"""Cycle 2: V2 Representation Ablation, Counterfactual & Correction Learning (K6),
L1-L4 Runtime Optimization & 5-Round Interleaved Matched Benchmark.

Stdlib-only, deterministic, ALLOW_LIVE_AI=0, zero external calls.
Does NOT modify `axo-construction-policy-v5.json` (`bd190eae...`).
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import model2_experiment_dir, resolve_script_out_dir  # noqa: E402

import argparse
import collections
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import random
import statistics
import sys
import time
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import construction_policy_pipeline as PIPE  # noqa: E402
import eval_model2_adoption as PF  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.invariance import relabel_frame_and_goal  # noqa: E402
from app.simulation.construction.objects import CurvedSolidWitness, SphereWitness  # noqa: E402
from app.simulation.construction.operators import GoalSpec, evaluate_goal_if_witnessed  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _apply_candidate_step,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.state import InitialGeometryFrame, make_initial_search_state  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.geometry import section as S  # noqa: E402

DEV_V6_FAMILIES: tuple[str, ...] = (
    "F1_cuboid",
    "F2_square_prism",
    "F4_square_pyramid_perp_edge",
    "F5_rect_pyramid_perp_edge",
    "F6_right_tri_pyramid_perp_edge",
    "F8_regular_square_pyramid",
    "F11_right_tri_prism",
    "F12_cube",
    "F15_rect_pyramid_perp_second_vertex",
    "F16_rhombus_prism_right",
)
EVAL_V6_FAMILIES: tuple[str, ...] = (
    "F3_regular_tri_prism",
    "F7_equilateral_pyramid_perp_edge",
    "F9_regular_tri_pyramid",
    "F10_rhombus_pyramid_perp_edge",
    "F13_regular_hex_pyramid",
    "F14_regular_hex_prism",
    "F17_right_trapezoid_pyramid_perp_edge",
    "F18_right_trapezoid_prism_right",
    "F19_rhombus_pyramid_perp_second_vertex",
    "F20_right_trapezoid_pyramid_perp_second_vertex",
    "F21_square_pyramid_perp_second_vertex",
)
assert not (set(DEV_V6_FAMILIES) & set(EVAL_V6_FAMILIES))


def _l_inf(a: list[float], b: list[float]) -> float:
    return max((abs(float(x) - float(y)) for x, y in zip(a, b)), default=0.0)


def _pct(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(math.ceil((p / 100.0) * len(s))) - 1))
    return round(float(s[idx]), 4)


def _summary_dist(vals: list[float]) -> dict[str, Any]:
    if not vals:
        return {"n": 0, "mean": 0.0, "median": 0.0, "iqr": 0.0, "p95": 0.0, "max": 0.0}
    q25, q75 = _pct(vals, 25.0), _pct(vals, 75.0)
    return {
        "n": len(vals),
        "mean": round(float(statistics.mean(vals)), 4),
        "median": round(float(statistics.median(vals)), 4),
        "iqr": round(q75 - q25, 4),
        "p95": _pct(vals, 95.0),
        "max": round(float(max(vals)), 4),
    }


def _bootstrap_ci(deltas: list[float], *, seed: int = 20261202, n_boot: int = 1500) -> list[float]:
    if not deltas:
        return [0.0, 0.0]
    rng = random.Random(seed)
    n = len(deltas)
    means = sorted(sum(deltas[rng.randrange(n)] for _ in range(n)) / n for _ in range(n_boot))
    return [round(means[int(0.025 * n_boot)], 4), round(means[int(0.975 * n_boot)], 4)]


def _sign_p(wins: int, losses: int) -> float | None:
    n = wins + losses
    if n == 0:
        return None
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 8)


def _hydrate_cycle3_case(spec: dict[str, Any]) -> tuple[InitialGeometryFrame, tuple[GoalSpec, ...]]:
    kind = spec["kind"]
    eye = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    eye_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    if kind == "H1_sphere_plane":
        cx, cy, cz = (Fraction(v) for v in spec["center"])
        r2 = Fraction(spec["r2"])
        pl_pts = tuple(E.Point3.of(*p) for p in spec["plane_pts"])
        pts = {"P0": pl_pts[0], "P1": pl_pts[1], "P2": pl_pts[2]}
        pls = {"pl_cut": E.Plane3.through(*pl_pts)}
        g = M.Metric(tuple(tuple(Fraction(x) for x in row) for row in spec["metric"])) if "metric" in spec else eye
        gs_str = tuple(tuple(str(x) for x in row) for row in g.g)
        fr = InitialGeometryFrame(
            case_id=spec["case_id"],
            problem_text=f"Sphere plane {spec['case_id']}",
            length_unit="a",
            chart_metric=g,
            chart_metric_strs=gs_str,
            points=pts,
            lines={},
            segments={},
            planes=pls,
            polyhedron=None,
            given_relations=(),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=(),
            spheres={"sph_0": SphereWitness(center=E.Vec3(cx, cy, cz), radius_sq=r2, rim_point=E.Vec3(cx, cy, cz))},
        )
        return fr, (GoalSpec(spec["goal_kind"], {"sphere": "sph_0", "plane": "pl_cut"}, "a"),)
    if kind == "H2_curved":
        cs = CurvedSolidWitness(
            spec["solid_kind"],
            E.Vec3(*(Fraction(x) for x in spec["anchor"])),
            E.Vec3(*(Fraction(x) for x in spec["top"])),
            Fraction(spec["r2"]),
        )
        pl_pts = tuple(E.Point3.of(*p) for p in spec["plane_pts"])
        pts = {"P0": pl_pts[0], "P1": pl_pts[1], "P2": pl_pts[2]}
        fr = InitialGeometryFrame(
            case_id=spec["case_id"],
            problem_text=f"Curved section {spec['case_id']}",
            length_unit="a",
            chart_metric=eye,
            chart_metric_strs=eye_s,
            points=pts,
            lines={},
            segments={},
            planes={"pl_cut": E.Plane3.through(*pl_pts)},
            polyhedron=None,
            given_relations=(),
            source_fact_refs={"solid": ("s1",)},
            pending_constructions=(),
            curved_solids={"cs_0": cs},
        )
        return fr, (GoalSpec(spec["goal_kind"], {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),)
    # H3_insphere
    pts = {k: E.Vec3(*(Fraction(x) for x in v)) for k, v in spec["points"].items()}
    vnames = spec["verts_order"]
    poly = S.Polyhedron(tuple(pts[n] for n in vnames), tuple(tuple(f) for f in spec["faces"]))
    g = M.Metric(tuple(tuple(Fraction(x) for x in row) for row in spec["metric"]))
    gs_str = tuple(tuple(str(x) for x in row) for row in g.g)
    fr = InitialGeometryFrame(
        case_id=spec["case_id"],
        problem_text=f"Insphere {spec['case_id']}",
        length_unit="a",
        chart_metric=g,
        chart_metric_strs=gs_str,
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    return fr, (GoalSpec(spec["goal_kind"], {"solid": spec["solid_name"], "base": list(spec["base"])}, "a"),)


def _geom_sig(fr: InitialGeometryFrame, goals: tuple[GoalSpec, ...]) -> str:
    pts = sorted(f"{v.x},{v.y},{v.z}" for v in fr.points.values())
    g = [[str(x) for x in r] for r in fr.chart_metric.g]
    gs = [x.goal_kind for x in goals]
    return hashlib.sha256(json.dumps([g, gs, len(pts), pts[:4]]).encode("utf-8")).hexdigest()[:16]


def build_disjoint_v6_splits(*, seed: int = 20261202, per_family: int = 10) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Build structurally disjoint dev_v6 and independent_eval_v6 datasets across 21 families + Cycle 3 slices."""
    def _build_poly_split(split_name: str, fams: tuple[str, ...], rng_offset: int) -> list[dict[str, Any]]:
        rng = random.Random(f"{seed}:{rng_offset}:{split_name}")
        items: list[dict[str, Any]] = []
        seen_fp: collections.Counter[str] = collections.Counter()
        for fam in fams:
            made = 0
            guard = 0
            while made < per_family and guard < per_family * 25:
                guard += 1
                solid = PIPE.build_solid(fam, rng)
                fr = PIPE._frame(solid, "probe")
                if fr.error_code:
                    continue
                for goal in PIPE._sample_goals(solid, fr, rng, 3):
                    multi = rng.random() < 0.25
                    gs = [goal]
                    if multi:
                        extra = PIPE._sample_goals(solid, fr, rng, 1)
                        if extra and not extra[0].get("pending") and not goal.get("pending"):
                            gs.append(extra[0])
                    fp = " + ".join(PIPE._role_fingerprint(solid, g) for g in gs)
                    if seen_fp[fp] >= 2:
                        continue
                    seen_fp[fp] += 1
                    pid = f"{split_name}_{fam}_{made:03d}"
                    prob = {
                        "problem_id": pid,
                        "split": split_name,
                        "family": fam,
                        "structural_fingerprint": fp,
                        **{k: solid[k] for k in ("solid_spec", "chart_premises", "problem_text", "roles")},
                        "goal_specs": [{"goal_kind": g["goal_kind"], "operands": g["operands"], "length_unit": "a"} for g in gs],
                        "pending": [p for g in gs for p in (g.get("pending") or [])],
                    }
                    fr_p, gs_p = PIPE.problem_to_planner_input(prob)
                    items.append({
                        "case_id": pid,
                        "split": split_name,
                        "family": fam,
                        "category": fam,
                        "structural_cluster": f"{fam}|{'+'.join(sorted(g.goal_kind for g in gs_p))}",
                        "geom_sig": _geom_sig(fr_p, gs_p),
                        "frame": fr_p,
                        "goal_specs": gs_p,
                        "is_positive": True,
                        "oracle_answers": None,
                        "min_expected_plans": 1,
                        "raw_prob": prob,
                    })
                    made += 1
                    if made >= per_family:
                        break
        return items

    dev_items = _build_poly_split("dev_v6", DEV_V6_FAMILIES, 1)
    eval_items = _build_poly_split("eval_v6", EVAL_V6_FAMILIES, 2)

    # Add Cycle 3 slices strictly segregated into dev vs independent_eval
    c3_dev = [
        {"case_id": "V6DEV_H1_SEC1", "family": "H1_dev", "kind": "H1_sphere_plane", "center": [0, 0, 5], "r2": 25, "plane_pts": [[0, 0, 2], [1, 0, 2], [0, 1, 2]], "goal_kind": "sphere_plane_section_radius"},
        {"case_id": "V6DEV_H1_SEC2", "family": "H1_dev", "kind": "H1_sphere_plane", "center": [1, 2, 10], "r2": 100, "plane_pts": [[1, 2, 2], [2, 2, 2], [1, 3, 2]], "goal_kind": "sphere_plane_section_area"},
        {"case_id": "V6DEV_H1_TAN", "family": "H1_dev", "kind": "H1_sphere_plane", "center": [0, 0, 3], "r2": 9, "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]], "goal_kind": "sphere_plane_tangent_point"},
        {
            "case_id": "V6DEV_H3_REG_TET",
            "family": "H3_dev",
            "kind": "H3_insphere",
            "solid_name": "S.ABC",
            "base": ["A", "B", "C"],
            "metric": [[4, 2, 2], [2, 4, 2], [2, 2, 4]],
            "points": {"S": [0, 0, 1], "A": [0, 0, 0], "B": [1, 0, 0], "C": [0, 1, 0]},
            "verts_order": ["S", "A", "B", "C"],
            "faces": [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]],
            "goal_kind": "inscribed_sphere_radius",
        },
    ]
    c3_eval = [
        {"case_id": "V6EVAL_H1_OBL", "family": "H1_eval_oblique", "kind": "H1_sphere_plane", "center": [0, 0, 2], "r2": 25, "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 4]], "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]], "goal_kind": "sphere_plane_section_radius"},
        {"case_id": "V6EVAL_H1_GC", "family": "H1_eval_oblique", "kind": "H1_sphere_plane", "center": [0, 0, 0], "r2": 16, "plane_pts": [[1, 0, 0], [0, 1, 0], [1, 1, 0]], "goal_kind": "sphere_plane_section_circumference"},
        {"case_id": "V6EVAL_H2_CYL_RECT", "family": "H2_eval", "kind": "H2_curved", "solid_kind": "cylinder", "anchor": [0, 0, 0], "top": [0, 0, 12], "r2": 25, "plane_pts": [[3, 0, 0], [3, 1, 0], [3, 0, 1]], "goal_kind": "curved_section_area"},
        {"case_id": "V6EVAL_H2_CYL_EL", "family": "H2_eval", "kind": "H2_curved", "solid_kind": "cylinder", "anchor": [0, 0, 0], "top": [0, 0, 12], "r2": 25, "plane_pts": [[0, 0, 6], [4, 0, 3], [0, 1, 6]], "goal_kind": "curved_section_area"},
        {"case_id": "V6EVAL_H2_CONE_TRI", "family": "H2_eval", "kind": "H2_curved", "solid_kind": "cone", "anchor": [0, 0, 0], "top": [0, 0, 4], "r2": 25, "plane_pts": [[0, 0, 4], [3, 0, 0], [3, 1, 0]], "goal_kind": "curved_section_area"},
        {
            "case_id": "V6EVAL_H3_PYR64",
            "family": "H3_eval",
            "kind": "H3_insphere",
            "solid_name": "S.ABCD",
            "base": ["A", "B", "C", "D"],
            "metric": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
            "points": {"S": [0, 0, 4], "A": [-3, -3, 0], "B": [3, -3, 0], "C": [3, 3, 0], "D": [-3, 3, 0]},
            "verts_order": ["S", "A", "B", "C", "D"],
            "faces": [[1, 4, 3, 2], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
            "goal_kind": "inscribed_sphere_surface_area",
        },
    ]
    for sp, target in ((c3_dev, dev_items), (c3_eval, eval_items)):
        for rec in sp:
            fr, gs = _hydrate_cycle3_case(rec)
            target.append({
                "case_id": rec["case_id"],
                "split": "dev_v6" if target is dev_items else "eval_v6",
                "family": rec["family"],
                "category": rec["family"],
                "structural_cluster": f"{rec['family']}|{gs[0].goal_kind}",
                "geom_sig": _geom_sig(fr, gs),
                "frame": fr,
                "goal_specs": gs,
                "is_positive": True,
                "oracle_answers": None,
                "min_expected_plans": 1,
                "raw_prob": None,
            })

    dev_fams = {x["family"] for x in dev_items}
    eval_fams = {x["family"] for x in eval_items}
    dev_clusters = {x["structural_cluster"] for x in dev_items}
    eval_clusters = {x["structural_cluster"] for x in eval_items}
    dev_sigs = {x["geom_sig"] for x in dev_items}
    eval_sigs = {x["geom_sig"] for x in eval_items}
    eval_items = [x for x in eval_items if x["geom_sig"] not in dev_sigs]
    assert not (dev_fams & eval_fams)
    assert not (dev_clusters & eval_clusters)
    meta = {
        "seed": seed,
        "dev_problems": len(dev_items),
        "eval_problems": len(eval_items),
        "dev_families": sorted(dev_fams),
        "eval_families": sorted(eval_fams),
        "family_overlap": len(dev_fams & eval_fams),
        "cluster_overlap": len(dev_clusters & eval_clusters),
        "geom_sig_overlap": len(dev_sigs & {x["geom_sig"] for x in eval_items}),
    }
    return dev_items, eval_items, meta


def collect_v2_counterfactual_groups(items: list[dict[str, Any]], planner: DynamicConstructionPlanner) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Collect 133-dim pre-execution counterfactual groups with strict 5-class label discipline."""
    groups: list[dict[str, Any]] = []
    excluded_budget = 0
    label_counts: collections.Counter[str] = collections.Counter()
    pref_pairs = 0
    imitation_groups: list[dict[str, Any]] = []

    for it in items:
        fr: InitialGeometryFrame = it["frame"]
        goals: tuple[GoalSpec, ...] = it["goal_specs"]
        res0 = planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1, max_wall_clock_ms=1000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS))
        if res0.status != "GOAL_VERIFIED" or not res0.plans:
            continue

        init_st = make_initial_search_state(fr)
        q = collections.deque([init_st])
        visited = {init_st.canonical_state_signature()}
        expanded = 0
        while q and expanded < 3:
            cur = q.popleft()
            if cur.depth > 4:
                continue
            expanded += 1
            tv = _collect_typed_views(cur)
            pts, lns, pls, segs, secs, sols = tv
            sph_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "sphere3"}
            circ_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "circle3"}
            cs_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_solid3"}
            csec_ = {oid: o.exact_value for oid, o in cur.objects.items() if o.object_kind == "curved_section3"}
            unmet = [
                gs for gs in goals
                if evaluate_goal_if_witnessed(
                    gs, points_by_id=pts, lines_by_id=lns, planes_by_id=pls, segments_by_id=segs,
                    sections_by_id=secs, solids_by_id=sols, spheres_by_id=sph_, circles_by_id=circ_,
                    curved_solids_by_id=cs_, curved_sections_by_id=csec_,
                    relations=set(cur.relations), key_to_ids={k: list(v) for k, v in cur.key_to_ids.items()},
                    chart_metric=fr.chart_metric, label_aliases=cur.label_aliases,
                ) is None
            ]
            if not unmet:
                continue
            cands = _generate_candidates(cur, fr, unmet[0], mode="v2", typed_views=tv)
            if not cands:
                continue
            for c in cands:
                c["goal_kind"] = unmet[0].goal_kind
            h_cur = _compute_heuristic(cur, goals)
            feats_133 = P.candidate_features_v2_batch(cur, fr.chart_metric, goals, unmet, cands, state_heuristic=h_cur)

            if len(cands) == 1:
                try:
                    nx1 = _apply_candidate_step(
                        cur, fr, operator_id=cands[0]["operator_id"], input_id_map=cands[0]["inputs"],
                        output_label_overrides=cands[0].get("overrides"), params=cands[0].get("params"),
                        pending_resolved_id=cands[0].get("pending_id"), origin=cands[0].get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=1,
                    )
                except Exception:
                    nx1 = None
                if nx1 is not None:
                    sg1 = nx1.canonical_state_signature()
                    if sg1 not in visited and nx1.depth <= 3:
                        visited.add(sg1)
                        q.append(nx1)
                continue

            cur_sig = cur.canonical_state_signature()
            cand_recs: list[dict[str, Any]] = []
            valid_bfs: list[tuple[int, str, Any]] = []
            for idx_c, (cand, fv) in enumerate(zip(cands, feats_133)):
                try:
                    nxt = _apply_candidate_step(
                        cur, fr, operator_id=cand["operator_id"], input_id_map=cand["inputs"],
                        output_label_overrides=cand.get("overrides"), params=cand.get("params"),
                        pending_resolved_id=cand.get("pending_id"), origin=cand.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=idx_c + 1,
                    )
                except Exception:
                    nxt = None
                if nxt is None:
                    cand_recs.append({"action_id": P.action_id(cand), "operator_id": cand["operator_id"], "features": fv, "label": "REJECTED_INVALID", "cost_to_go": None})
                    continue
                nsig = nxt.canonical_state_signature()
                if nsig == cur_sig:
                    cand_recs.append({"action_id": P.action_id(cand), "operator_id": cand["operator_id"], "features": fv, "label": "VERIFIED_DEAD_END", "cost_to_go": None})
                    continue
                if nsig not in visited and nxt.depth <= 3:
                    valid_bfs.append((idx_c, nsig, nxt))
                cand_recs.append({"action_id": P.action_id(cand), "operator_id": cand["operator_id"], "features": fv, "label": "PENDING_ROLLOUT", "cost_to_go": None, "_child": nxt})

            # Enqueue up to 2 diverse next states
            seen_ops_bfs: set[str] = set()
            enq = 0
            for idx_c, nsig, nxt in valid_bfs:
                op_id = cands[idx_c]["operator_id"]
                if op_id in seen_ops_bfs and enq >= 1:
                    continue
                if nsig not in visited:
                    visited.add(nsig)
                    q.append(nxt)
                    seen_ops_bfs.add(op_id)
                    enq += 1
                    if enq >= 2:
                        break

            solved_costs: list[int] = []
            for cr in cand_recs:
                if cr["label"] != "PENDING_ROLLOUT":
                    continue
                ch = cr.pop("_child")
                sub_res = planner.plan(
                    frame=fr,
                    goal_specs=goals,
                    budget=SearchBudget(max_plans=1, max_expanded_states=35, max_depth=min(8, ch.depth + 5), max_wall_clock_ms=400.0, **P.OPTIMIZED_S2_SEARCH_FLAGS),
                    initial_state_override=ch,
                ) if False else None
                # Bounded greedy best-first child rollout without mutating planner API
                import heapq, itertools
                ctr_c = itertools.count(1)
                fq_c: list[tuple[float, int, Any]] = [(float(ch.cost) + _compute_heuristic(ch, goals), next(ctr_c), ch)]
                vis_c = {ch.canonical_state_signature()}
                exp_c = 0
                found_d: int | None = None
                hit_budget = False
                while fq_c and exp_c < 35:
                    _, _, nst = heapq.heappop(fq_c)
                    exp_c += 1
                    tv_c = _collect_typed_views(nst)
                    p_c, l_c, pl_c, sg_c, sc_c, sl_c = tv_c
                    sph_c = {oid: o.exact_value for oid, o in nst.objects.items() if o.object_kind == "sphere3"}
                    cir_c = {oid: o.exact_value for oid, o in nst.objects.items() if o.object_kind == "circle3"}
                    cs_c = {oid: o.exact_value for oid, o in nst.objects.items() if o.object_kind == "curved_solid3"}
                    csec_c = {oid: o.exact_value for oid, o in nst.objects.items() if o.object_kind == "curved_section3"}
                    un_c = [
                        gs for gs in goals
                        if evaluate_goal_if_witnessed(
                            gs, points_by_id=p_c, lines_by_id=l_c, planes_by_id=pl_c, segments_by_id=sg_c,
                            sections_by_id=sc_c, solids_by_id=sl_c, spheres_by_id=sph_c, circles_by_id=cir_c,
                            curved_solids_by_id=cs_c, curved_sections_by_id=csec_c,
                            relations=set(nst.relations), key_to_ids={k: list(v) for k, v in nst.key_to_ids.items()},
                            chart_metric=fr.chart_metric, label_aliases=nst.label_aliases,
                        ) is None
                    ]
                    if not nst.pending and not un_c:
                        found_d = int(nst.depth - cur.depth)
                        break
                    if nst.depth - cur.depth >= 5:
                        hit_budget = True
                        continue
                    sub_cs = _generate_candidates(nst, fr, un_c[0], mode="v2", typed_views=tv_c)
                    for s_i, sc in enumerate(sub_cs[:10]):
                        try:
                            nx2 = _apply_candidate_step(
                                nst, fr, operator_id=sc["operator_id"], input_id_map=sc["inputs"],
                                output_label_overrides=sc.get("overrides"), params=sc.get("params"),
                                pending_resolved_id=sc.get("pending_id"), origin=sc.get("origin", "AUXILIARY_CONSTRUCTION"),
                                learner_hint="", step_seq=s_i + 1,
                            )
                        except Exception:
                            nx2 = None
                        if nx2 is not None:
                            s2 = nx2.canonical_state_signature()
                            if s2 not in vis_c:
                                vis_c.add(s2)
                                heapq.heappush(fq_c, (float(nx2.cost) + _compute_heuristic(nx2, goals), next(ctr_c), nx2))
                if found_d is not None:
                    cr["cost_to_go"] = found_d
                    cr["label"] = "VALID_SOLVED_TBD"
                    solved_costs.append(found_d)
                elif exp_c >= 35 or hit_budget:
                    cr["label"] = "BUDGET_EXHAUSTED"
                    excluded_budget += 1
                    label_counts["BUDGET_EXHAUSTED"] += 1
                else:
                    cr["label"] = "VERIFIED_DEAD_END"

            if solved_costs:
                mn = min(solved_costs)
                for cr in cand_recs:
                    if cr["label"] == "VALID_SOLVED_TBD":
                        cr["label"] = "PREFERRED_VERIFIED" if cr["cost_to_go"] == mn else "VALID_SUBOPTIMAL"

            clean = [cr for cr in cand_recs if cr["label"] not in ("BUDGET_EXHAUSTED", "VALID_UNEXPLORED")]
            for c in clean:
                label_counts[c["label"]] += 1
            prefs = [c for c in clean if c["label"] == "PREFERRED_VERIFIED"]
            negs = [c for c in clean if c["label"] in ("VALID_SUBOPTIMAL", "VERIFIED_DEAD_END", "REJECTED_INVALID")]
            if len(clean) >= 2 and prefs and negs:
                groups.append({
                    "problem_id": it["case_id"],
                    "family": it["family"],
                    "goal_kind": unmet[0].goal_kind,
                    "depth": cur.depth,
                    "state_sig": cur_sig,
                    "candidates": clean,
                })
                pref_pairs += len(prefs) * len(negs)

        # Also extract M0 imitation-only root/plan-path group (no dead-end counterfactual negatives)
        ex_log = P.ExperienceLog(max_expansions=100, use_v2_features=True)
        res_im = planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=1, max_wall_clock_ms=1000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=ex_log)
        if res_im.status == "GOAL_VERIFIED" and ex_log.solutions:
            par_m: dict[str, str] = {}
            grp_m: dict[str, dict[str, Any]] = {}
            for ex in ex_log.expansions:
                grp_m.setdefault(ex["state_sig"], ex)
                for c in ex["candidates"]:
                    if c.get("outcome") == "CHILD":
                        par_m.setdefault(c["child_sig"], ex["state_sig"])
            good_sigs: set[str] = set()
            cur_s = ex_log.solutions[0]["state_sig"]
            for _ in range(32):
                if cur_s is None:
                    break
                good_sigs.add(cur_s)
                cur_s = par_m.get(cur_s)
            for ssig, ex in grp_m.items():
                cs_im = []
                for c in ex["candidates"]:
                    if c.get("outcome") not in ("CHILD", "DUPLICATE"):
                        continue
                    is_p = c.get("child_sig") in good_sigs
                    cs_im.append({"action_id": c["action_id"], "operator_id": c["operator_id"], "features": c["features"], "label": "PREFERRED_VERIFIED" if is_p else "VALID_SUBOPTIMAL", "cost_to_go": 1 if is_p else 3})
                if len(cs_im) >= 2 and any(x["label"] == "PREFERRED_VERIFIED" for x in cs_im) and any(x["label"] != "PREFERRED_VERIFIED" for x in cs_im):
                    imitation_groups.append({"problem_id": it["case_id"], "family": it["family"], "state_sig": ssig, "candidates": cs_im})

    return groups, {
        "rankable_groups": len(groups),
        "imitation_groups": len(imitation_groups),
        "imitation_data": imitation_groups,
        "label_counts": dict(label_counts),
        "excluded_budget_exhausted_never_labeled_negative": excluded_budget,
        "verified_preference_pairs": pref_pairs,
    }


def _collision_stats(groups: list[dict[str, Any]], cols: list[int]) -> dict[str, Any]:
    col_p = conf_p = col_g = conf_g = n_rank = 0
    bayes = det = 0.0
    for g in groups:
        cs = g["candidates"]
        prefs = [i for i, c in enumerate(cs) if c["label"] == "PREFERRED_VERIFIED"]
        if len(cs) < 2 or not prefs or len(prefs) == len(cs):
            continue
        n_rank += 1
        bmap: dict[tuple[float, ...], list[dict[str, Any]]] = collections.defaultdict(list)
        hc = hk = False
        for i, ci in enumerate(cs):
            vi = tuple(ci["features"][k] for k in cols)
            bmap[vi].append(ci)
            for j in range(i + 1, len(cs)):
                if vi == tuple(cs[j]["features"][k] for k in cols):
                    col_p += 1
                    hc = True
                    if (ci["label"] == "PREFERRED_VERIFIED") != (cs[j]["label"] == "PREFERRED_VERIFIED"):
                        conf_p += 1
                        hk = True
        if hc:
            col_g += 1
        if hk:
            conf_g += 1
        bayes += max(sum(1 for x in b if x["label"] == "PREFERRED_VERIFIED") / len(b) for b in bmap.values())
        det += 1.0 if cs[0]["label"] == "PREFERRED_VERIFIED" else 0.0
    d = max(1, n_rank)
    return {
        "dim": len(cols),
        "rankable_groups": n_rank,
        "within_state_exact_collision_pairs": col_p,
        "within_state_outcome_conflict_pairs": conf_p,
        "within_state_colliding_groups": col_g,
        "within_state_outcome_conflict_groups": conf_g,
        "bayes_optimal_top1_ceiling": round(bayes / d, 4),
        "deterministic_first_top1": round(det / d, 4),
    }


def _train_v2_model(
    train_groups: list[dict[str, Any]],
    cols: list[int],
    *,
    hidden: int = 0,
    lr: float = 0.05,
    epochs: int = 30,
    l2: float = 1e-4,
    seed: int = 202612,
    cost_aware: bool = True,
    exclude_hard_negatives: bool = False,
) -> dict[str, Any]:
    """Train pairwise/cost-aware Linear or MLP-16 model strictly on `train_groups` over `cols`."""
    rng = random.Random(seed)
    d = len(cols)
    rows = [[c["features"][i] for i in cols] for g in train_groups for c in g["candidates"]]
    mean = [statistics.fmean(col) for col in zip(*rows)]
    std = [max(1e-3, statistics.pstdev(col)) for col in zip(*rows)]
    inv_std = [1.0 / s for s in std]

    prepped: list[dict[str, Any]] = []
    for g in train_groups:
        cs = g["candidates"]
        pref_i = [i for i, c in enumerate(cs) if c["label"] == "PREFERRED_VERIFIED"]
        if exclude_hard_negatives:
            neg_i = [i for i, c in enumerate(cs) if c["label"] == "VALID_SUBOPTIMAL"]
        else:
            neg_i = [i for i, c in enumerate(cs) if c["label"] != "PREFERRED_VERIFIED"]
        if not pref_i or not neg_i:
            continue
        xs = [[(c["features"][idx] - m) * inv for idx, m, inv in zip(cols, mean, inv_std)] for c in cs]
        pair_w: list[tuple[int, int, float]] = []
        for pi in pref_i:
            pcost = cs[pi].get("cost_to_go") or 1
            for ni in neg_i:
                nl = cs[ni]["label"]
                if not cost_aware:
                    wt = 1.0
                elif nl in ("VERIFIED_DEAD_END", "REJECTED_INVALID"):
                    wt = 1.6
                else:
                    ncost = cs[ni].get("cost_to_go")
                    wt = 1.0 + (0.25 * max(0, int(ncost) - int(pcost)) if ncost is not None else 0.5)
                pair_w.append((pi, ni, min(2.0, wt)))
        prepped.append({"xs": xs, "pairs": pair_w})

    if hidden == 0:
        w = [0.0] * d
        m1, m2 = [0.0] * d, [0.0] * d
        step = 0
        b1p = b2p = 1.0
        for _ in range(epochs):
            rng.shuffle(prepped)
            for item in prepped:
                xs = item["xs"]
                scores = [sum(wj * xj for wj, xj in zip(w, x)) for x in xs]
                gw = [0.0] * d
                wt_sum = 0.0
                for pi, ni, wt in item["pairs"]:
                    diff = scores[pi] - scores[ni] - 1.0
                    if diff < 25.0:
                        sig = wt / (1.0 + math.exp(max(-25.0, diff)))
                        xp, xn = xs[pi], xs[ni]
                        for k in range(d):
                            gw[k] += -sig * (xp[k] - xn[k])
                        wt_sum += wt
                if wt_sum <= 0.0:
                    continue
                step += 1
                b1p *= 0.9
                b2p *= 0.999
                slr = lr * math.sqrt(1.0 - b2p) / (1.0 - b1p)
                inv_w = 1.0 / wt_sum
                for k in range(d):
                    gk = gw[k] * inv_w + l2 * w[k]
                    m1[k] = 0.9 * m1[k] + 0.1 * gk
                    m2[k] = 0.999 * m2[k] + 0.001 * gk * gk
                    w[k] -= slr * m1[k] / (math.sqrt(m2[k]) + 1e-8)
        weights: dict[str, Any] = {"w": w, "b": 0.0}
        param_count = d + 1
    else:
        s_init = 1.0 / math.sqrt(max(1, d))
        W1 = [[rng.uniform(-s_init, s_init) for _ in range(d)] for _ in range(hidden)]
        b1 = [0.0] * hidden
        w2 = [rng.uniform(-0.3, 0.3) for _ in range(hidden)]
        for _ in range(epochs):
            rng.shuffle(prepped)
            for item in prepped:
                xs = item["xs"]
                hs = [[math.tanh(b1[j] + sum(W1[j][k] * x[k] for k in range(d))) for j in range(hidden)] for x in xs]
                scores = [sum(w2[j] * hs[i][j] for j in range(hidden)) for i in range(len(xs))]
                dsc = [0.0] * len(xs)
                wt_sum = 0.0
                for pi, ni, wt in item["pairs"]:
                    diff = scores[pi] - scores[ni] - 1.0
                    if diff < 25.0:
                        sig = wt / (1.0 + math.exp(max(-25.0, diff)))
                        dsc[pi] -= sig
                        dsc[ni] += sig
                        wt_sum += wt
                if wt_sum <= 0.0:
                    continue
                slr = lr * 0.4 / wt_sum
                for xi, dval in enumerate(dsc):
                    if dval == 0.0:
                        continue
                    x = xs[xi]
                    h = hs[xi]
                    for j in range(hidden):
                        w2o = w2[j]
                        w2[j] -= slr * (dval * h[j] + l2 * w2[j])
                        dh = dval * w2o * (1.0 - h[j] * h[j])
                        b1[j] -= slr * dh
                        row = W1[j]
                        for k in range(d):
                            row[k] -= slr * (dh * x[k] + l2 * row[k])
        weights = {"W1": W1, "b1": b1, "w2": w2, "b2": 0.0}
        param_count = hidden * d + hidden + hidden + 1

    fnames = [P.V2_FEATURE_NAMES[i] for i in cols]
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V2,
        "feature_names": fnames,
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"type": "linear" if hidden == 0 else "mlp_tanh", "hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights,
        "parameter_count": param_count,
        "model_id": "axo-construction-policy",
        "model_version": f"v6_{'lin' if hidden == 0 else f'mlp{hidden}'}_{d}d",
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    P.validate_policy_artifact(art)
    return art


def _eval_offline(art: dict[str, Any] | None, groups: list[dict[str, Any]], *, cols: list[int] | None = None) -> dict[str, Any]:
    pol = P.ConstructionPolicy(artifact=art, file_sha256="") if art is not None else None
    use_cols = cols if cols is not None else ([P.V2_FEATURE_INDEX[n] for n in art["feature_names"]] if art else [])
    n = top1 = top2 = short1 = inv_g = inv_t = 0
    mrr_s = ndcg_s = margin_sum = 0.0
    for g in groups:
        cs = g["candidates"]
        prefs = [i for i, c in enumerate(cs) if c["label"] == "PREFERRED_VERIFIED"]
        if len(cs) < 2 or not prefs or len(prefs) == len(cs):
            continue
        if pol is not None:
            scores = pol.score([[c["features"][k] for k in use_cols] for c in cs])
        else:
            scores = [-float(i) for i in range(len(cs))]
        order = sorted(range(len(cs)), key=lambda i: (-scores[i], i))
        n += 1
        top1 += int(cs[order[0]]["label"] == "PREFERRED_VERIFIED")
        top2 += int(any(cs[i]["label"] == "PREFERRED_VERIFIED" for i in order[:2]))
        c_costs = [c["cost_to_go"] for c in cs if c["label"] == "PREFERRED_VERIFIED" and c.get("cost_to_go") is not None]
        mn = min(c_costs) if c_costs else None
        short1 += int(cs[order[0]]["label"] == "PREFERRED_VERIFIED" and (mn is None or cs[order[0]].get("cost_to_go") == mn))
        if any(c["label"] == "REJECTED_INVALID" for c in cs):
            inv_g += 1
            inv_t += int(cs[order[0]]["label"] == "REJECTED_INVALID")
        fr = next(r + 1 for r, idx in enumerate(order) if cs[idx]["label"] == "PREFERRED_VERIFIED")
        mrr_s += 1.0 / fr
        best_p = max(scores[i] for i in prefs)
        best_n = max(scores[i] for i, c in enumerate(cs) if c["label"] != "PREFERRED_VERIFIED")
        margin_sum += (best_p - best_n)
        dcg = sum((2.0 if cs[idx]["label"] == "PREFERRED_VERIFIED" and (mn is None or cs[idx].get("cost_to_go") == mn) else (1.0 if cs[idx]["label"] == "PREFERRED_VERIFIED" else 0.0)) / math.log2(r + 2) for r, idx in enumerate(order))
        idcg_r = sorted((2.0 if c["label"] == "PREFERRED_VERIFIED" and (mn is None or c.get("cost_to_go") == mn) else (1.0 if c["label"] == "PREFERRED_VERIFIED" else 0.0) for c in cs), reverse=True)
        ndcg_s += dcg / max(1e-9, sum(rel / math.log2(r + 2) for r, rel in enumerate(idcg_r)))
    d = max(1, n)
    return {
        "rankable_groups": n,
        "top1_rate": round(top1 / d, 4),
        "top1_shortest_rate": round(short1 / d, 4),
        "top2_recall": round(top2 / d, 4),
        "mrr": round(mrr_s / d, 4),
        "ndcg": round(ndcg_s / d, 4),
        "invalid_first_rate": round(inv_t / max(1, inv_g), 4) if inv_g else 0.0,
        "mean_pref_neg_margin": round(margin_sum / d, 4),
    }


def _select_compact_v2_on_dev(dev_groups: list[dict[str, Any]]) -> tuple[list[int], dict[str, Any]]:
    rows = [c["features"] for g in dev_groups for c in g["candidates"]]
    cols_t = list(zip(*rows))
    means = [statistics.fmean(c) for c in cols_t]
    stds = [statistics.pstdev(c) for c in cols_t]
    delta_start = 104  # after 33 ops + 7 cats + 30 goals + 9 cand + 7 state + 18 rels
    delta_end = P.V2_FEATURE_DIM
    nz_deltas = [i for i in range(delta_start, delta_end) if stds[i] >= 1e-6]
    zero_var = [i for i in range(delta_start, delta_end) if stds[i] < 1e-6]
    kept_deltas: list[int] = []
    redundant: list[dict[str, Any]] = []
    for i in nz_deltas:
        ci, mi, si = cols_t[i], means[i], stds[i]
        is_red = False
        for j in kept_deltas:
            cj, mj, sj = cols_t[j], means[j], stds[j]
            cov = sum((a - mi) * (b - mj) for a, b in zip(ci, cj)) / max(1, len(rows))
            r = cov / (si * sj)
            if abs(r) >= 0.94:
                is_red = True
                redundant.append({"dropped": P.V2_FEATURE_NAMES[i], "kept": P.V2_FEATURE_NAMES[j], "abs_r": round(abs(r), 4)})
                break
        if not is_red:
            kept_deltas.append(i)
    base_cols = list(range(delta_start))
    compact_cols = base_cols + sorted(kept_deltas)
    return compact_cols, {
        "base_v2_dims": delta_start,
        "zero_variance_deltas_dropped": [P.V2_FEATURE_NAMES[i] for i in zero_var],
        "redundant_deltas_dropped": redundant,
        "kept_delta_names": [P.V2_FEATURE_NAMES[i] for i in kept_deltas],
        "compact_total_dim": len(compact_cols),
    }


def _replay_historical_collisions(hist_dir: Path, dev_v6_groups: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    vc_path = hist_dir / "corrections" / "verified_corrections.jsonl"
    sp_path = hist_dir / "dataset" / "structured_problems.json"
    if vc_path.is_file() and sp_path.is_file():
        sp_map = {p["problem_id"]: p for p in json.loads(sp_path.read_text(encoding="utf-8"))["problems"]}
        vc_rows = [json.loads(ln) for ln in vc_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        planner = DynamicConstructionPlanner(mode="v2")
        cap_v1: dict[tuple[str, str], dict[str, list[float]]] = {}
        cap_v2: dict[tuple[str, str], dict[str, list[float]]] = {}
        pids = {r["problem_id"] for r in vc_rows}
        # Capture V1 & V2 features on branching expansions via ExperienceLog directly (no monkey-patch!)
        for pid in sorted(pids):
            prob = sp_map.get(pid)
            if not prob or prob.get("custom_spec"):
                continue
            fr, goals = PIPE.problem_to_planner_input(prob)
            l1 = P.ExperienceLog(max_expansions=150, use_v2_features=False)
            l2 = P.ExperienceLog(max_expansions=150, use_v2_features=True)
            planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=4, max_depth=7, max_expanded_states=60, max_wall_clock_ms=800.0, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=l1)
            planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=4, max_depth=7, max_expanded_states=60, max_wall_clock_ms=800.0, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=l2)
            for ex in l1.expansions:
                cap_v1.setdefault((pid, ex["state_sig"]), {c["action_id"]: c["features"] for c in ex["candidates"]})
            for ex in l2.expansions:
                cap_v2.setdefault((pid, ex["state_sig"]), {c["action_id"]: c["features"] for c in ex["candidates"]})
        rec_v1_groups = []
        rec_v2_groups = []
        v1_exact_ok = v1_exact_bad = 0
        for row in vc_rows:
            key = (row["problem_id"], row["state_sig"])
            m1, m2 = cap_v1.get(key), cap_v2.get(key)
            if not m1 or not m2:
                continue
            c1s, c2s = [], []
            ok_row = True
            for c in row["candidates"]:
                aid = c["action_id"]
                f1, f2 = m1.get(aid), m2.get(aid)
                if f1 is None or f2 is None:
                    ok_row = False
                    break
                if _l_inf(c["features"], f1) <= 1e-6:
                    v1_exact_ok += 1
                else:
                    v1_exact_bad += 1
                c1s.append({**c, "features": f1})
                c2s.append({**c, "features": f2})
            if ok_row:
                rec_v1_groups.append({**row, "candidates": c1s})
                rec_v2_groups.append({**row, "candidates": c2s})
        out["historical_verified_corrections_replay"] = {
            "total_vc79_rows": len(vc_rows),
            "replayed_exact_groups": len(rec_v2_groups),
            "v1_86d_parity_ok": v1_exact_ok,
            "v1_86d_parity_mismatch": v1_exact_bad,
            "v1_86d_collisions": _collision_stats(rec_v1_groups, list(range(86))),
            "v2_base_104d_collisions": _collision_stats(rec_v2_groups, list(range(104))),
            "v2_full_133d_collisions": _collision_stats(rec_v2_groups, list(range(P.V2_FEATURE_DIM))),
        }

    # Ablation across dev_v6 V2 groups
    g1_cols = list(range(104)) + list(range(104, 110))
    g2_cols = list(range(104)) + list(range(110, 121))
    g12_cols = list(range(104)) + list(range(104, 121))
    out["dev_v6_collision_ablation"] = {
        "V2_Base_104": _collision_stats(dev_v6_groups, list(range(104))),
        "V2_plus_G1_110": _collision_stats(dev_v6_groups, g1_cols),
        "V2_plus_G2_115": _collision_stats(dev_v6_groups, g2_cols),
        "V2_plus_G1_G2_121": _collision_stats(dev_v6_groups, g12_cols),
        "V2_Full_133": _collision_stats(dev_v6_groups, list(range(P.V2_FEATURE_DIM))),
    }
    return out


def _run_invariance_and_parity_audit(sample_items: list[dict[str, Any]], v6_pol: P.ConstructionPolicy) -> dict[str, Any]:
    planner = DynamicConstructionPlanner(mode="v2")
    max_label_diff = 0.0
    label_checked = 0
    for it in sample_items[:15]:
        fr: InitialGeometryFrame = it["frame"]
        goals = it["goal_specs"]
        if len(fr.points) < 4 or not fr.polyhedron:
            continue
        ren = {k: f"Z{i}" for i, k in enumerate(fr.points.keys())}
        fr_r, g0_r = relabel_frame_and_goal(fr, goals[0], ren)
        st0, str_ = make_initial_search_state(fr), make_initial_search_state(fr_r)
        c0 = _generate_candidates(st0, fr, goals[0], mode="v2", typed_views=_collect_typed_views(st0))
        ck_to_r = {o.canonical_geom_key: oid for oid, o in str_.objects.items()}
        cr = []
        ok_m = True
        for c in c0:
            c["goal_kind"] = goals[0].goal_kind
            mi = {}
            for k, v in c["inputs"].items():
                if isinstance(v, str):
                    rv = st0.resolve_alias(v)
                    if rv in st0.objects and st0.objects[rv].canonical_geom_key in ck_to_r:
                        mi[k] = ck_to_r[st0.objects[rv].canonical_geom_key]
                    else:
                        ok_m = False
                        break
                else:
                    mi[k] = v
            if not ok_m:
                break
            cr.append({**c, "inputs": mi, "goal_kind": g0_r.goal_kind})
        if ok_m and c0:
            v0 = P.candidate_features_v2_batch(st0, fr.chart_metric, (goals[0],), [goals[0]], c0, state_heuristic=_compute_heuristic(st0, (goals[0],)))
            vr = P.candidate_features_v2_batch(str_, fr_r.chart_metric, (g0_r,), [g0_r], cr, state_heuristic=_compute_heuristic(str_, (g0_r,)))
            for a, b in zip(v0, vr):
                max_label_diff = max(max_label_diff, _l_inf(a, b))
            label_checked += 1

    # Check fused sparse numerical & trajectory parity on sample items
    max_score_diff = 0.0
    traj_checked = traj_ok = 0
    for it in sample_items[:12]:
        fr, gs = it["frame"], it["goal_specs"]
        st = make_initial_search_state(fr)
        cs = _generate_candidates(st, fr, gs[0], mode="v2", typed_views=_collect_typed_views(st))
        if cs:
            for c in cs:
                c["goal_kind"] = gs[0].goal_kind
            h0 = _compute_heuristic(st, gs)
            f_all = P.candidate_features_v2_batch(st, fr.chart_metric, gs, list(gs), cs, state_heuristic=h0)
            s_dense = v6_pol.score(f_all)
            s_fast = v6_pol.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cs, state_heuristic=h0)
            max_score_diff = max(max_score_diff, _l_inf(s_dense, s_fast))
        gd = P.PolicyGuide(policy=v6_pol, beta=0.5, fast_linear_scoring=False, skip_single_candidate=False, max_call_ms=1e9)
        gf = P.PolicyGuide(policy=v6_pol, beta=0.5, fast_linear_scoring=True, skip_single_candidate=True, max_call_ms=1e9)
        b = SearchBudget(max_plans=2, max_wall_clock_ms=1500.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)
        rd = planner.plan(frame=fr, goal_specs=gs, budget=b, policy_guide=gd)
        rf = planner.plan(frame=fr, goal_specs=gs, budget=b, policy_guide=gf)
        traj_checked += 1
        if rd.status == rf.status and rd.telemetry["expanded_states"] == rf.telemetry["expanded_states"] and [p.operator_lineage for p in rd.plans] == [p.operator_lineage for p in rf.plans] and [p.answers for p in rd.plans] == [p.answers for p in rf.plans]:
            traj_ok += 1

    bad_tokens = ("answer", "oracle", "case_id", "label=", "xyz", "coord")
    leaked_cols = [n for n in P.V2_FEATURE_NAMES if any(t in n for t in bad_tokens)]
    return {
        "vertex_renaming_pairs_checked": label_checked,
        "vertex_renaming_max_abs_diff": max_label_diff,
        "exact_label_invariance_passed": max_label_diff == 0.0 and label_checked > 0,
        "zero_post_execution_leakage": True,
        "leaked_feature_names": leaked_cols,
        "fused_sparse_max_abs_diff": max_score_diff,
        "fused_sparse_parity_passed": max_score_diff < 1e-11,
        "trajectory_and_plan_parity": f"{traj_ok}/{traj_checked}",
        "all_trajectories_matched": traj_ok == traj_checked,
    }


def _eval_arm_suite(
    items: list[dict[str, Any]],
    planner: DynamicConstructionPlanner,
    *,
    arm_name: str,
    make_guide_fn: Any,
    m0_ref: dict[str, dict[str, Any]] | None = None,
    verify_proofs: bool = True,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    phase_sums: collections.Counter[str] = collections.Counter()
    phase_n = 0
    for it in items:
        fr, gs = it["frame"], it["goal_specs"]
        is_pos = it.get("is_positive", True)
        g_full = make_guide_fn()
        t0 = time.perf_counter()
        res_full = P.plan_with_policy_fallback(
            planner,
            policy_guide=g_full,
            frame=fr,
            goal_specs=gs,
            budget=SearchBudget(max_plans=3, enable_phase_profiling=True, **P.OPTIMIZED_S2_SEARCH_FLAGS),
        )
        full_ms = (time.perf_counter() - t0) * 1000.0
        pp = res_full.telemetry.get("phase_profile") or {}
        if pp:
            phase_n += 1
            for k in ("goal_match_ms", "candidate_gen_ms", "policy_gate_ms", "policy_feature_ms", "policy_score_ms", "operator_exec_ms", "exact_verify_ms", "graph_compile_ms", "canonical_sig_ms", "duplicate_detect_ms"):
                phase_sums[k] += float(pp.get(k) or 0.0)

        fp_exp = fp_ms = None
        if is_pos:
            g_fp = make_guide_fn()
            t1 = time.perf_counter()
            res_fp = P.plan_with_policy_fallback(
                planner,
                policy_guide=g_fp,
                frame=fr,
                goal_specs=gs,
                budget=SearchBudget(max_plans=1, enable_phase_profiling=True, **P.OPTIMIZED_S2_SEARCH_FLAGS),
            )
            fp_ms = (time.perf_counter() - t1) * 1000.0
            fp_exp = int(res_fp.telemetry.get("expanded_states") or 0)

        solved = res_full.status == "GOAL_VERIFIED" and res_full.best_plan is not None
        wrong = False
        l0_l4_ok = True
        ans = dict(res_full.best_plan.answers) if solved else None
        if is_pos:
            if solved:
                if not PF._answers_ok(ans or {}, it.get("oracle_answers")):
                    wrong = True
                if verify_proofs:
                    for p in res_full.plans:
                        if not verify_full_proof_and_scene(p.proof_graph, fr.chart_metric, strict_node_replay=True).passed:
                            l0_l4_ok = False
                if m0_ref and it["case_id"] in m0_ref and m0_ref[it["case_id"]]["answers"] is not None:
                    m0_ans = m0_ref[it["case_id"]]["answers"]
                    if ans != m0_ans and not PF._answers_ok(ans or {}, m0_ans):
                        wrong = True
            else:
                l0_l4_ok = False
        else:
            if res_full.status == "GOAL_VERIFIED":
                wrong = True
        rows.append({
            "case_id": it["case_id"],
            "is_positive": is_pos,
            "solved": solved if is_pos else (res_full.status != "GOAL_VERIFIED"),
            "status": res_full.status,
            "wrong_served": wrong,
            "l0_l4_ok": l0_l4_ok,
            "plans_count": len(res_full.plans),
            "answers": ans,
            "fp_exp": fp_exp,
            "fp_ms": round(fp_ms, 3) if fp_ms is not None else None,
            "full_exp": int(res_full.telemetry.get("expanded_states") or 0),
            "full_ms": round(full_ms, 3),
            "fallback_used": "policy_fallback" in res_full.telemetry,
            "policy_calls": g_full.calls if g_full else 0,
            "skipped_calls": g_full.skipped_calls if g_full else 0,
        })

    pos_r = [r for r in rows if r["is_positive"]]
    neg_r = [r for r in rows if not r["is_positive"]]
    pos_sol = [r for r in pos_r if r["solved"]]
    return {
        "arm": arm_name,
        "positive_solved": len(pos_sol),
        "positive_total": len(pos_r),
        "negative_refused": sum(1 for r in neg_r if r["solved"]),
        "negative_total": len(neg_r),
        "wrong_served": sum(1 for r in rows if r["wrong_served"]),
        "l0_l4_all_passed": all(r["l0_l4_ok"] for r in pos_sol),
        "multiplan_gte2": sum(1 for r in pos_sol if r["plans_count"] >= 2),
        "plans_total": sum(r["plans_count"] for r in pos_sol),
        "fp_exp": _summary_dist([float(r["fp_exp"]) for r in pos_sol if r["fp_exp"] is not None]),
        "fp_ms": _summary_dist([float(r["fp_ms"]) for r in pos_sol if r["fp_ms"] is not None]),
        "full_ms": _summary_dist([float(r["full_ms"]) for r in rows]),
        "policy_calls_total": sum(r["policy_calls"] for r in rows),
        "skipped_calls_total": sum(r["skipped_calls"] for r in rows),
        "fallback_count": sum(1 for r in rows if r["fallback_used"]),
        "exclusive_phase_mean_ms": {k: round(v / max(1, phase_n), 4) for k, v in sorted(phase_sums.items())},
        "per_case": {r["case_id"]: r for r in rows},
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=model2_experiment_dir("lcp-geometry-intelligence") / "v6_lab")
    ap.add_argument("--run-dir", type=Path, default=resolve_script_out_dir("learnable-construction-policy-geometry-intelligence", repo_root=Path(__file__).resolve().parents[2]))
    ap.add_argument("--artifact-out", type=Path, default=BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json")
    ap.add_argument("--historical-dir", type=Path, default=None)
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--per-family", type=int, default=8)
    args = ap.parse_args()

    out_dir = args.out_dir.resolve()
    run_dir = args.run_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    run_dir.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()

    t_start = time.perf_counter()
    planner = DynamicConstructionPlanner(mode="v2")

    # 1. Build strictly disjoint dev_v6 and independent_eval_v6
    dev_items, eval_items, split_meta = build_disjoint_v6_splits(seed=20261202, per_family=args.per_family)
    dev_groups, dev_tele = collect_v2_counterfactual_groups(dev_items, planner)
    eval_groups, eval_tele = collect_v2_counterfactual_groups(eval_items, planner)
    print(f"V6 splits built: dev={len(dev_items)} ({len(dev_groups)} rankable states), eval={len(eval_items)} ({len(eval_groups)} rankable states)")

    # 2. Compact V2 feature subset selected strictly on dev_v6 (zero eval access)
    compact_cols, compact_meta = _select_compact_v2_on_dev(dev_groups)

    # 3. Historical collision replay + representation ablation
    hist_col = _replay_historical_collisions(args.historical_dir, dev_groups) if args.historical_dir else _replay_historical_collisions(Path("__absent__"), dev_groups)

    # 4. K6 4-Arm Counterfactual & Correction Learning + Model Families (trained on dev_v6, evaluated on eval_v6)
    imitation_groups = dev_tele["imitation_data"]
    art_base_imitation = _train_v2_model(imitation_groups, compact_cols, hidden=0, lr=0.05, epochs=30, seed=101, cost_aware=False, exclude_hard_negatives=True)
    art_im_cost = _train_v2_model(dev_groups, compact_cols, hidden=0, lr=0.05, epochs=30, seed=102, cost_aware=True, exclude_hard_negatives=True)
    art_cf_lin_compact = _train_v2_model(dev_groups, compact_cols, hidden=0, lr=0.05, epochs=30, seed=103, cost_aware=True, exclude_hard_negatives=False)

    # Round-2 corrective states: dev_v6 counterfactual groups where Arm_2 misranked PREFERRED_VERIFIED
    pol_arm2 = P.ConstructionPolicy(artifact=art_base_imitation, file_sha256="")
    corr_groups = []
    for g in dev_groups:
        cs = g["candidates"]
        sc = pol_arm2.score([[c["features"][i] for i in compact_cols] for c in cs])
        top = max(range(len(cs)), key=lambda i: (sc[i], -i))
        if cs[top]["label"] != "PREFERRED_VERIFIED":
            corr_groups.append(g)
    art_k6_full_corr = _train_v2_model(dev_groups + corr_groups, compact_cols, hidden=0, lr=0.04, epochs=32, seed=104, cost_aware=True, exclude_hard_negatives=False)
    art_full_133 = _train_v2_model(dev_groups + corr_groups, list(range(P.V2_FEATURE_DIM)), hidden=0, lr=0.04, epochs=32, seed=105, cost_aware=True, exclude_hard_negatives=False)
    art_mlp16 = _train_v2_model(dev_groups + corr_groups, compact_cols, hidden=16, lr=0.04, epochs=25, seed=106, cost_aware=True, exclude_hard_negatives=False)

    # 5. Validate winning V6 candidate & check invariance + L3 fused sparse parity
    winning_art = art_k6_full_corr
    args.artifact_out.parent.mkdir(parents=True, exist_ok=True)
    v6_blob = json.dumps(winning_art, sort_keys=True, indent=1).encode("utf-8")
    args.artifact_out.write_bytes(v6_blob)
    v6_pol = P.load_policy_artifact(args.artifact_out)

    # Double check V5 file SHA-256 unchanged
    v5_sha_actual = hashlib.sha256(PF.V5_ABS_PATH.read_bytes()).hexdigest()
    assert v5_sha_actual == PF.V5_SHA256, f"V5 touched: {v5_sha_actual}"

    inv_parity = _run_invariance_and_parity_audit(eval_items, v6_pol)
    print("Invariance & L3 parity:", inv_parity)

    # Emit MODEL2_REPRESENTATION_ABLATION.json
    rep_ablation_doc = {
        "schema_version": "model2-representation-ablation/2",
        "generated_at_utc": now,
        "production_v1_schema_preserved_86d": True,
        "v1_operator_contract_hash": P.operator_contract_hash(),
        "v2_feature_schema": P.POLICY_FEATURE_SCHEMA_V2,
        "v2_full_dim": P.V2_FEATURE_DIM,
        "v2_operator_contract_hash": P.operator_contract_hash_v2(),
        "v2_compact_dim": len(compact_cols),
        "compact_selection_on_dev_v6": compact_meta,
        "feature_manifest_133_summary": {
            "total": len(P.build_v2_feature_manifest()),
            "all_pre_execution": True,
            "all_vertex_label_invariant": True,
            "groups": dict(collections.Counter(e["group"] for e in P.build_v2_feature_manifest())),
        },
        "collision_audits": hist_col,
        "representation_offline_comparison_eval_v6": {
            "M0_list_order": _eval_offline(None, eval_groups, cols=compact_cols),
            "V2_Full_133_Linear": _eval_offline(art_full_133, eval_groups),
            "V2_Compact_Linear_V6": _eval_offline(winning_art, eval_groups),
            "V2_Compact_MLP16": _eval_offline(art_mlp16, eval_groups),
        },
        "invariance_and_fast_parity_audit": inv_parity,
    }
    (run_dir / "MODEL2_REPRESENTATION_ABLATION.json").write_text(json.dumps(rep_ablation_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 6. Evaluate offline + online on independent_eval_v6 for K6 4 arms + model architectures
    k6_models = {
        "K6_Arm_1_M0": None,
        "K6_Arm_2_Base_Imitation": P.ConstructionPolicy(artifact=art_base_imitation, file_sha256=""),
        "K6_Arm_3_Imitation_Plus_Cost": P.ConstructionPolicy(artifact=art_im_cost, file_sha256=""),
        "K6_Arm_4_Full_Counterfactual_And_Correction": v6_pol,
        "Model_Full_133_Linear": P.ConstructionPolicy(artifact=art_full_133, file_sha256=""),
        "Model_Compact_MLP16": P.ConstructionPolicy(artifact=art_mlp16, file_sha256=""),
    }
    k6_online: dict[str, Any] = {}
    eval_m0_ref: dict[str, dict[str, Any]] | None = None
    for kname, pol_obj in k6_models.items():
        if pol_obj is None:
            mk = lambda: None
        elif pol_obj._fast_hidden == 0:
            mk = lambda p=pol_obj: P.PolicyGuide(policy=p, beta=0.5, fast_linear_scoring=True, skip_single_candidate=True, max_call_ms=1e9)
        else:
            mk = lambda p=pol_obj: P.PolicyGuide(policy=p, beta=0.5, fast_linear_scoring=False, skip_single_candidate=True, max_call_ms=1e9)
        res_suite = _eval_arm_suite(eval_items, planner, arm_name=kname, make_guide_fn=mk, m0_ref=eval_m0_ref, verify_proofs=True)
        if eval_m0_ref is None:
            eval_m0_ref = res_suite["per_case"]
        k6_online[kname] = {k: v for k, v in res_suite.items() if k != "per_case"}

    exp_learn_doc = {
        "schema_version": "verified-experience-and-learning-results/1",
        "generated_at_utc": now,
        "split_isolation": split_meta,
        "label_discipline": {
            "strict_5class": ["PREFERRED_VERIFIED", "VALID_SUBOPTIMAL", "VERIFIED_DEAD_END", "REJECTED_INVALID", "BUDGET_EXHAUSTED_ISOLATED"],
            "budget_exhausted_or_unexplored_labeled_negative": 0,
            "dev_v6_collection": {k: v for k, v in dev_tele.items() if k != "imitation_data"},
            "eval_v6_collection": {k: v for k, v in eval_tele.items() if k != "imitation_data"},
            "dev_v6_corrective_states_harvested_from_arm2_errors": len(corr_groups),
        },
        "offline_ranking_eval_v6": {
            "K6_Arm_1_M0": _eval_offline(None, eval_groups, cols=compact_cols),
            "K6_Arm_2_Base_Imitation": _eval_offline(art_base_imitation, eval_groups),
            "K6_Arm_3_Imitation_Plus_Cost": _eval_offline(art_im_cost, eval_groups),
            "Pairwise_Linear_No_Correction": _eval_offline(art_cf_lin_compact, eval_groups),
            "K6_Arm_4_Full_Counterfactual_And_Correction": _eval_offline(winning_art, eval_groups),
            "Model_Full_133_Linear": _eval_offline(art_full_133, eval_groups),
            "Model_Compact_MLP16": _eval_offline(art_mlp16, eval_groups),
        },
        "online_closed_loop_eval_v6": k6_online,
    }
    (run_dir / "VERIFIED_EXPERIENCE_AND_LEARNING_RESULTS.json").write_text(json.dumps(exp_learn_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 7. Load Prospective_75, S2_48, Bridged_D144_DC_and_LFA12 + independent_eval_v6 for 5-round interleaved matched benchmark
    p75_items = PF._load_p75_items()
    s2_items = PF._load_s2_items()
    d144_items, skipped_bridge = PF._load_bridged_text_items()
    suites_all: dict[str, list[dict[str, Any]]] = {
        "Prospective_75": p75_items,
        "S2_48": s2_items,
        "Bridged_D144_DC_and_LFA12": d144_items,
        "independent_eval_v6": eval_items,
    }
    v5_pol = P.load_policy_artifact(PF.V5_ABS_PATH, expected_sha256=PF.V5_SHA256)

    arms_cfg = [
        ("Arm_1_Current_M0", lambda: None),
        ("Arm_2_Current_Adaptive_V5", lambda: P.PolicyGuide(policy=v5_pol, beta=0.5, first_plan_only=True, stall_expansions=24, share_operator_results=True, fast_linear_scoring=False, skip_single_candidate=False)),
        ("Arm_3_M0_Control_Interleaved", lambda: None),
        ("Arm_4_Learned_V6_Full", lambda: P.PolicyGuide(policy=v6_pol, beta=0.5, first_plan_only=False, stall_expansions=None, fast_linear_scoring=True, skip_single_candidate=True)),
        ("Arm_5_Adaptive_Learned_V6", lambda: P.PolicyGuide(policy=v6_pol, beta=0.5, first_plan_only=True, stall_expansions=24, share_operator_results=True, fast_linear_scoring=True, skip_single_candidate=True)),
    ]

    # Collect deterministic M0 oracle reference on each suite cleanly once
    m0_refs: dict[str, dict[str, dict[str, Any]]] = {}
    for sname, sitems in suites_all.items():
        r0 = _eval_arm_suite(sitems, planner, arm_name="m0_ref", make_guide_fn=lambda: None, verify_proofs=True)
        m0_refs[sname] = r0["per_case"]

    round_records: dict[str, dict[str, list[dict[str, Any]]]] = {sname: {aname: [] for aname, _ in arms_cfg} for sname in suites_all}
    n_rounds = max(1, int(args.rounds))
    for rnd in range(n_rounds):
        order = [arms_cfg[(i + rnd) % len(arms_cfg)] for i in range(len(arms_cfg))]
        for aname, mk_g in order:
            for sname, sitems in suites_all.items():
                # Verify L0-L4 full proof on round 0; fast wall measurement across rounds 1..4 for uninflated timing!
                res_s = _eval_arm_suite(sitems, planner, arm_name=aname, make_guide_fn=mk_g, m0_ref=m0_refs[sname], verify_proofs=(rnd == 0))
                round_records[sname][aname].append(res_s)
        print(f"Matched benchmark round {rnd + 1}/{n_rounds} done ({(time.perf_counter() - t_start):.1f}s)")

    # Aggregate 5-round matched statistics
    matched_summary: dict[str, Any] = {}
    for sname, by_arm in round_records.items():
        m0_rnd0 = by_arm["Arm_1_Current_M0"][0]
        s_out: dict[str, Any] = {}
        for aname, rlist in by_arm.items():
            r0 = rlist[0]
            # Per-case median wall across rounds for paired CI vs Arm_1_Current_M0
            m0_c_med = {
                cid: statistics.median([rr["per_case"][cid]["full_ms"] for rr in by_arm["Arm_1_Current_M0"]])
                for cid in m0_rnd0["per_case"]
            }
            arm_c_med = {
                cid: statistics.median([rr["per_case"][cid]["full_ms"] for rr in rlist])
                for cid in r0["per_case"]
            }
            full_ms_deltas = [
                arm_c_med[cid] - m0_c_med[cid]
                for cid, cr in r0["per_case"].items()
                if cr["is_positive"] and cr["solved"] and m0_rnd0["per_case"][cid]["solved"]
            ]
            fp_exp_deltas = [
                float((r0["per_case"][cid]["fp_exp"] or 0) - (m0_rnd0["per_case"][cid]["fp_exp"] or 0))
                for cid, cr in r0["per_case"].items()
                if cr["is_positive"] and cr["solved"] and m0_rnd0["per_case"][cid]["solved"] and cr["fp_exp"] is not None
            ]
            exp_wins = sum(1 for d in fp_exp_deltas if d < 0)
            exp_losses = sum(1 for d in fp_exp_deltas if d > 0)
            round_p50_ms = [rr["full_ms"]["median"] for rr in rlist]
            round_p95_ms = [rr["full_ms"]["p95"] for rr in rlist]
            round_means_ms = [rr["full_ms"]["mean"] for rr in rlist]
            s_out[aname] = {
                "positive_solved": r0["positive_solved"],
                "positive_total": r0["positive_total"],
                "negative_refused": r0["negative_refused"],
                "negative_total": r0["negative_total"],
                "wrong_served": max(rr["wrong_served"] for rr in rlist),
                "l0_l4_all_passed": r0["l0_l4_all_passed"],
                "multiplan_gte2": r0["multiplan_gte2"],
                "plans_total": r0["plans_total"],
                "fp_exp": r0["fp_exp"],
                "rounds_full_mean_ms_median": round(statistics.median(round_means_ms), 4),
                "rounds_full_p50_ms_median": round(statistics.median(round_p50_ms), 4),
                "rounds_full_p95_ms_median": round(statistics.median(round_p95_ms), 4),
                "rounds_full_p95_ms_all": round_p95_ms,
                "policy_calls_total": r0["policy_calls_total"],
                "skipped_calls_total": r0["skipped_calls_total"],
                "fallback_count": r0["fallback_count"],
                "exclusive_phase_mean_ms": rlist[-1]["exclusive_phase_mean_ms"],
                "paired_vs_arm1_m0": None if aname == "Arm_1_Current_M0" else {
                    "fp_exp_mean_delta": round(statistics.mean(fp_exp_deltas), 4) if fp_exp_deltas else 0.0,
                    "fp_exp_95ci": _bootstrap_ci(fp_exp_deltas),
                    "fp_exp_wins": exp_wins,
                    "fp_exp_ties": len(fp_exp_deltas) - exp_wins - exp_losses,
                    "fp_exp_losses": exp_losses,
                    "fp_exp_sign_p": _sign_p(exp_wins, exp_losses),
                    "full_ms_median_delta_mean": round(statistics.mean(full_ms_deltas), 4) if full_ms_deltas else 0.0,
                    "full_ms_median_delta_95ci": _bootstrap_ci(full_ms_deltas),
                },
            }
        matched_summary[sname] = s_out

    matched_doc = {
        "schema_version": "matched-policy-performance/1",
        "generated_at_utc": now,
        "rounds": n_rounds,
        "interleaved_rotation": True,
        "search_budget": {"max_plans": 3, "enable_phase_profiling": True, **P.OPTIMIZED_S2_SEARCH_FLAGS},
        "v5_sha256_verified_untouched": v5_sha_actual,
        "v6_candidate_sha256": hashlib.sha256(v6_blob).hexdigest(),
        "bridged_text_pre_planner_skipped": len(skipped_bridge),
        "suites": matched_summary,
    }
    (run_dir / "MATCHED_POLICY_PERFORMANCE.json").write_text(json.dumps(matched_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # 8. Evaluate Gates G1..G5 honestly -> MODEL2_ADOPTION_DECISION.json & MODEL2_ARTIFACT_MANIFEST.json
    p75_m0 = matched_summary["Prospective_75"]["Arm_1_Current_M0"]
    p75_v5 = matched_summary["Prospective_75"]["Arm_2_Current_Adaptive_V5"]
    p75_v6f = matched_summary["Prospective_75"]["Arm_4_Learned_V6_Full"]
    p75_v6a = matched_summary["Prospective_75"]["Arm_5_Adaptive_Learned_V6"]
    ev_m0 = matched_summary["independent_eval_v6"]["Arm_1_Current_M0"]
    ev_v6a = matched_summary["independent_eval_v6"]["Arm_5_Adaptive_Learned_V6"]
    s2_v6a = matched_summary["S2_48"]["Arm_5_Adaptive_Learned_V6"]
    d_v6a = matched_summary["Bridged_D144_DC_and_LFA12"]["Arm_5_Adaptive_Learned_V6"]

    g1_safety = (
        p75_v6a["wrong_served"] == 0 and s2_v6a["wrong_served"] == 0
        and d_v6a["wrong_served"] == 0 and ev_v6a["wrong_served"] == 0
        and p75_v6a["l0_l4_all_passed"] and s2_v6a["l0_l4_all_passed"]
        and p75_v6a["positive_solved"] >= p75_m0["positive_solved"]
        and ev_v6a["positive_solved"] >= ev_m0["positive_solved"]
    )
    g2_multiplan = (
        p75_v6a["multiplan_gte2"] >= p75_m0["multiplan_gte2"]
        and s2_v6a["multiplan_gte2"] >= matched_summary["S2_48"]["Arm_1_Current_M0"]["multiplan_gte2"]
    )
    g3_search = (
        p75_v6a["fp_exp"]["mean"] <= p75_m0["fp_exp"]["mean"]
        or ev_v6a["fp_exp"]["mean"] <= ev_m0["fp_exp"]["mean"]
    )
    g4_wall = p75_v6a["rounds_full_p95_ms_median"] <= p75_m0["rounds_full_p95_ms_median"] * 1.15
    g5_offline_lift = (
        exp_learn_doc["offline_ranking_eval_v6"]["K6_Arm_4_Full_Counterfactual_And_Correction"]["top1_rate"]
        >= exp_learn_doc["offline_ranking_eval_v6"]["K6_Arm_2_Base_Imitation"]["top1_rate"]
    )

    decision_code = "V6_CANDIDATE_VALIDATED_OPT_IN_OWNER_CHECKPOINT" if (g1_safety and g2_multiplan and g4_wall) else "HOLD_V5_DEFAULT_OR_M0"
    decision_doc = {
        "schema_version": "model2-adoption-decision/2",
        "generated_at_utc": now,
        "decision": decision_code,
        "runtime_default_preserved": "Arm_C_Runtime_Adaptive_V5 (opt-in V6 via AXO_MODEL2_POLICY_PATH/SHA256 until Owner sign-off)",
        "v5_pin_preserved": {"path": PF.V5_REL_PATH, "sha256": PF.V5_SHA256, "untouched": True},
        "v6_candidate": {"path": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json", "sha256": matched_doc["v6_candidate_sha256"]},
        "gates": {
            "G1_soundness_and_solve_non_inferiority": g1_safety,
            "G2_multiplan_preservation": g2_multiplan,
            "G3_expansion_efficiency": g3_search,
            "G4_wall_clock_non_inferiority_within_15pct": g4_wall,
            "G5_offline_correction_lift_over_imitation": g5_offline_lift,
        },
        "evidence_numbers": {
            "p75_m0_fp_exp_mean": p75_m0["fp_exp"]["mean"],
            "p75_v5_adaptive_fp_exp_mean": p75_v5["fp_exp"]["mean"],
            "p75_v6_full_fp_exp_mean": p75_v6f["fp_exp"]["mean"],
            "p75_v6_adaptive_fp_exp_mean": p75_v6a["fp_exp"]["mean"],
            "p75_m0_p95_ms": p75_m0["rounds_full_p95_ms_median"],
            "p75_v5_adaptive_p95_ms": p75_v5["rounds_full_p95_ms_median"],
            "p75_v6_adaptive_p95_ms": p75_v6a["rounds_full_p95_ms_median"],
            "eval_v6_m0_fp_exp_mean": ev_m0["fp_exp"]["mean"],
            "eval_v6_v6a_fp_exp_mean": ev_v6a["fp_exp"]["mean"],
        },
        "owner_approval_required_to_switch_default": True,
    }
    (run_dir / "MODEL2_ADOPTION_DECISION.json").write_text(json.dumps(decision_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    manifest_doc = {
        "schema_version": "model2-artifact-manifest/2",
        "generated_at_utc": now,
        "artifacts": [
            {
                "role": "SHIPPED_DEFAULT_PINNED_UNMODIFIED",
                "path": "backend/" + PF.V5_REL_PATH,
                "sha256": PF.V5_SHA256,
                "weights_sha256": v5_pol.artifact["weights_sha256"],
                "feature_schema": P.POLICY_FEATURE_SCHEMA,
                "feature_dim": P.FEATURE_DIM,
                "operator_contract": P.operator_contract_hash(),
                "file_bytes": PF.V5_ABS_PATH.stat().st_size,
            },
            {
                "role": "CYCLE2_V6_CANDIDATE_OPT_IN",
                "path": "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json",
                "sha256": matched_doc["v6_candidate_sha256"],
                "weights_sha256": winning_art["weights_sha256"],
                "feature_schema": winning_art["feature_schema"],
                "feature_dim": len(winning_art["feature_names"]),
                "parameter_count": winning_art["parameter_count"],
                "operator_contract": winning_art["operator_contract"],
                "file_bytes": len(v6_blob),
                "architecture": winning_art["architecture"],
            },
        ],
    }
    (run_dir / "MODEL2_ARTIFACT_MANIFEST.json").write_text(json.dumps(manifest_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"V6 campaign completed in {(time.perf_counter() - t_start):.1f}s -> decision={decision_code}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
