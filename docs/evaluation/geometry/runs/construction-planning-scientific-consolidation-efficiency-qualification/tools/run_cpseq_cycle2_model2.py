# -*- coding: utf-8 -*-
"""CPSEQ Cycle 2 (Phase D): Model 2 Non-Circular Counterfactual Audit, Long-Horizon Slice,
Genuine Curved Multi-Action Branching, 98D Feature Audit, and Conditional Training Decision.

Outputs:
- MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json
- raw/counterfactual_supervision_receipts.json
"""
from __future__ import annotations

from collections import Counter
from dataclasses import replace
from datetime import datetime, timezone
from fractions import Fraction
import json
import math
from pathlib import Path
import random
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
import build_agci_benchmark_corpus as BG  # noqa: E402
from app.simulation.construction import operators as OP, planner as PL, policy as P, presentation_adapter as PA, state as ST, verifier as VR  # noqa: E402
from app.simulation.construction.graph import trace_dependencies  # noqa: E402
from app.simulation.construction.objects import (  # noqa: E402
    CurvedSolidWitness,
    SphereWitness,
    canonical_line_key,
    canonical_plane_key,
    canonical_point_key,
)
from app.simulation.geometry import exact as E, metric as M, section as SEC  # noqa: E402


def _id_metric() -> M.Metric:
    return M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


def _mstrs_id() -> tuple[tuple[str, ...], ...]:
    return (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))


def _feature_group(fname: str) -> str:
    if fname.startswith("cat="):
        return "cat_object_types"
    if fname.startswith("rel="):
        return "rel_predicate_state"
    if fname.startswith("g6_"):
        return "g6_prerequisite_dag"
    if fname.startswith(("g1_", "g2_", "g3_", "g4_")):
        return "g1_to_g4_goal_heuristic"
    if fname.startswith("v5_"):
        return "v5_domain_and_metric"
    if fname.startswith("v3_"):
        return "v3_structural"
    return "base_op_and_search"


def _build_genuine_curved_multiaction_suite() -> list[dict[str, Any]]:
    """D4: Build 10 genuine, non-cloned curved/hosted multi-action cases across cone, frustum, cylinder, and sphere-hosted."""
    m_id = _id_metric()
    m_s = _mstrs_id()
    cases: list[dict[str, Any]] = []

    # Family A (4 Cone section + volume ratio + circumsphere + distance_point_plane)
    for idx, (r, h) in enumerate([(Fraction(3), Fraction(4)), (Fraction(4), Fraction(6)), (Fraction(6), Fraction(8)), (Fraction(5), Fraction(12))], start=1):
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h),
            "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "A": E.Vec3(r, Fraction(0), Fraction(0)),
            "B": E.Vec3(Fraction(0), r, Fraction(0)),
            "C": E.Vec3(-r, Fraction(0), Fraction(0)),
            "M": E.Vec3(r / 2, Fraction(0), h / 2),
            "N": E.Vec3(Fraction(0), r / 2, h / 2),
            "K": E.Vec3(-r / 2, Fraction(0), h / 2),
        }
        cone = CurvedSolidWitness(kind="cone", anchor=pts["O"], apex_or_top=pts["S"], radius_sq=r * r, height_sq=None)
        pl_base = E.Plane3.through(pts["O"], pts["A"], pts["B"])
        pl_q = E.Plane3.through(pts["M"], pts["N"], pts["K"])
        pl_base_k, pl_q_k = canonical_plane_key(pl_base), canonical_plane_key(pl_q)
        ln_so = E.Line3.through(pts["O"], pts["S"])
        rels = (
            ("point_on_plane", (canonical_point_key(pts["O"]), pl_base_k), False),
            ("point_on_plane", (canonical_point_key(pts["A"]), pl_base_k), False),
            ("point_on_plane", (canonical_point_key(pts["B"]), pl_base_k), False),
            ("perp_line_plane", (canonical_line_key(ln_so), pl_base_k), False),
            ("perp_point_plane_witness", (canonical_point_key(pts["S"]), pl_base_k, canonical_point_key(pts["O"])), False),
            ("parallel_plane_plane", (pl_q_k, pl_base_k), False),
            ("point_on_plane", (canonical_point_key(pts["M"]), pl_q_k), False),
            ("point_on_line", (canonical_point_key(pts["M"]), canonical_line_key(E.Line3.through(pts["S"], pts["A"]))), False),
        )
        goals = (
            OP.GoalSpec("curved_section_area", {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "section_kind": "parallel_to_base_at_ratio"}, "a"),
            OP.GoalSpec("curved_volume_ratio", {"curved_solid": "csolid_main", "plane": "pl_Q", "section_id": "td", "derived_id": "kn", "numerator_role": "sub"}, "a"),
            OP.GoalSpec("curved_circumscribed_sphere_radius", {"curved_solid": "csolid_main", "solid_ref": "S.O", "center_label": "I"}, "a"),
            OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_CURVED_CONE_{idx}",
            problem_text=f"Hình nón đỉnh S, đáy tâm O bán kính {r}, chiều cao {h}; mặt (Q) song song đáy qua MNK ở độ cao {h/2}; các điểm A, B, C trên đường tròn đáy.",
            length_unit="a", chart_metric=m_id, chart_metric_strs=m_s, points=pts,
            lines={"ln_SO": ln_so, "ln_SB": E.Line3.through(pts["S"], pts["B"]), "ln_BC": E.Line3.through(pts["B"], pts["C"]), "ln_CS": E.Line3.through(pts["C"], pts["S"])},
            segments={"seg_SO": E.Segment3(pts["O"], pts["S"]), "seg_OA": E.Segment3(pts["O"], pts["A"])},
            planes={"pl_base": pl_base, "pl_Q": pl_q},
            polyhedron=None, curved_solids={"csolid_main": cone}, given_relations=rels,
            source_fact_refs={"curved_solid": ("s1",)}, pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "cone_section_circumsphere", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    # Family B (2 Cone frustum / residual volume + radius + full cone volume)
    for idx, (r, h, zcut) in enumerate([(Fraction(6), Fraction(9), Fraction(3)), (Fraction(9), Fraction(12), Fraction(4))], start=1):
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h),
            "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "A": E.Vec3(r, Fraction(0), Fraction(0)),
            "B": E.Vec3(Fraction(0), r, Fraction(0)),
            "M": E.Vec3(r * (h - zcut) / h, Fraction(0), zcut),
            "N": E.Vec3(Fraction(0), r * (h - zcut) / h, zcut),
            "P": E.Vec3(-r * (h - zcut) / h, Fraction(0), zcut),
        }
        cone = CurvedSolidWitness(kind="cone", anchor=pts["O"], apex_or_top=pts["S"], radius_sq=r * r, height_sq=None)
        pl_base = E.Plane3.through(pts["O"], pts["A"], pts["B"])
        pl_cut = E.Plane3.through(pts["M"], pts["N"], pts["P"])
        ln_so = E.Line3.through(pts["O"], pts["S"])
        rels = (
            ("parallel_plane_plane", (canonical_plane_key(pl_cut), canonical_plane_key(pl_base)), False),
            ("perp_line_plane", (canonical_line_key(ln_so), canonical_plane_key(pl_base)), False),
            ("point_on_plane", (canonical_point_key(pts["M"]), canonical_plane_key(pl_cut)), False),
        )
        goals = (
            OP.GoalSpec("curved_residual_volume", {"curved_solid": "csolid_main", "plane": "pl_cut", "derived_id": "kn_top"}, "a"),
            OP.GoalSpec("curved_section_radius", {"curved_solid": "csolid_main", "plane": "pl_cut"}, "a"),
            OP.GoalSpec("curved_solid_volume", {"curved_solid": "csolid_main"}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_CURVED_FRUSTUM_{idx}",
            problem_text=f"Hình nón đỉnh S đáy tâm O bán kính {r}, cao {h}; cắt bởi mặt phẳng song song đáy tại cao độ {zcut}. Tính bán kính thiết diện, thể tích nón cụt phần dưới và thể tích nón.",
            length_unit="a", chart_metric=m_id, chart_metric_strs=m_s, points=pts,
            lines={"ln_SO": ln_so}, segments={"seg_SO": E.Segment3(pts["O"], pts["S"])},
            planes={"pl_base": pl_base, "pl_cut": pl_cut},
            polyhedron=None, curved_solids={"csolid_main": cone}, given_relations=rels,
            source_fact_refs={"curved_solid": ("s1",)}, pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "cone_frustum_residual", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    # Family C (2 Cylinder parallel/axial section + surface/volume/point-plane)
    for idx, (r, h, xoff) in enumerate([(Fraction(5), Fraction(8), Fraction(3)), (Fraction(10), Fraction(14), Fraction(6))], start=1):
        # Cylinder axis O(0,0,0) -> Op(0,0,h), vertical section at x=xoff (rectangular strip section inside cylinder since xoff < r)
        y_half = Fraction(4) if idx == 1 else Fraction(8)
        pts = {
            "O": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "Op": E.Vec3(Fraction(0), Fraction(0), h),
            "A": E.Vec3(xoff, -y_half, Fraction(0)),
            "B": E.Vec3(xoff, y_half, Fraction(0)),
            "C": E.Vec3(xoff, y_half, h),
            "D": E.Vec3(r, Fraction(0), Fraction(0)),
        }
        cyl = CurvedSolidWitness(kind="cylinder", anchor=pts["O"], apex_or_top=pts["Op"], radius_sq=r * r, height_sq=None)
        pl_base = E.Plane3.through(pts["O"], pts["D"], E.Vec3(Fraction(0), r, Fraction(0)))
        pl_sec = E.Plane3.through(pts["A"], pts["B"], pts["C"])
        ln_ax = E.Line3.through(pts["O"], pts["Op"])
        rels = (
            ("perp_line_plane", (canonical_line_key(ln_ax), canonical_plane_key(pl_base)), False),
            ("point_on_plane", (canonical_point_key(pts["A"]), canonical_plane_key(pl_sec)), False),
        )
        goals = (
            OP.GoalSpec("curved_section_area", {"curved_solid": "csolid_main", "plane": "pl_sec"}, "a"),
            OP.GoalSpec("curved_solid_lateral_area", {"curved_solid": "csolid_main"}, "a"),
            OP.GoalSpec("distance_point_plane", {"point": "O", "plane": ["A", "B", "C"]}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_CURVED_CYL_{idx}",
            problem_text=f"Hình trụ trục OO' bán kính {r}, cao {h}; thiết diện song song trục tại khoảng cách {xoff} qua A,B,C. Tính diện tích thiết diện, diện tích xung quanh và khoảng cách từ O tới (ABC).",
            length_unit="a", chart_metric=m_id, chart_metric_strs=m_s, points=pts,
            lines={"ln_axis": ln_ax}, segments={"seg_axis": E.Segment3(pts["O"], pts["Op"])},
            planes={"pl_base": pl_base, "pl_sec": pl_sec},
            polyhedron=None, curved_solids={"csolid_main": cyl}, given_relations=rels,
            source_fact_refs={"curved_solid": ("s1",)}, pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "cylinder_section_and_distance", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    # Family D (2 Sphere-hosted pyramid: circumscribed sphere + sphere-plane section + distance_point_plane)
    for idx, (r_py, h_py) in enumerate([(Fraction(6), Fraction(8)), (Fraction(3), Fraction(4))], start=1):
        # Right pyramid S.ABC with SA perp ABC, AB=2*r_py, AC=2*(r_py+2), SA=2*h_py -> rational sphere center!
        a_l, b_l, h_s = Fraction(2) * r_py, Fraction(2) * (r_py + 2), Fraction(2) * h_py
        pts = {
            "S": E.Vec3(Fraction(0), Fraction(0), h_s),
            "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
            "B": E.Vec3(a_l, Fraction(0), Fraction(0)),
            "C": E.Vec3(Fraction(0), b_l, Fraction(0)),
        }
        poly = SEC.Polyhedron(vertices=(pts["S"], pts["A"], pts["B"], pts["C"]), faces=((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1)))
        pl_abc = E.Plane3.through(pts["A"], pts["B"], pts["C"])
        plk = canonical_plane_key(pl_abc)
        lns = {"ln_SA": E.Line3.through(pts["S"], pts["A"]), "ln_AB": E.Line3.through(pts["A"], pts["B"]), "ln_BC": E.Line3.through(pts["B"], pts["C"]), "ln_CA": E.Line3.through(pts["C"], pts["A"])}
        rels = (
            ("point_on_plane", (canonical_point_key(pts["A"]), plk), False),
            ("point_on_plane", (canonical_point_key(pts["B"]), plk), False),
            ("point_on_plane", (canonical_point_key(pts["C"]), plk), False),
            ("perp_line_plane", (canonical_line_key(lns["ln_SA"]), plk), False),
            ("perp_point_plane_witness", (canonical_point_key(pts["S"]), plk, canonical_point_key(pts["A"])), False),
        )
        goals = (
            OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C"]}, "a"),
            OP.GoalSpec("sphere_plane_section_area", {"plane": ["A", "B", "C"], "sphere_kind": "circumscribed", "base": ["A", "B", "C"]}, "a"),
            OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        )
        fr = ST.InitialGeometryFrame(
            case_id=f"CPSEQ_HOSTED_SPH_{idx}",
            problem_text=f"Hình chóp S.ABC có SA={h_s} vuông góc (ABC), AB={a_l}, AC={b_l}; tính R mặt cầu ngoại tiếp, diện tích đường tròn giao tuyến với (ABC), và d(A,(SBC)).",
            length_unit="a", chart_metric=m_id, chart_metric_strs=m_s, points=pts,
            lines=lns, segments={f"seg_{k[3:]}": E.Segment3(pts[k[3]], pts[k[4]]) for k in lns},
            planes={"day_ABC": pl_abc}, polyhedron=poly, given_relations=rels,
            source_fact_refs={"polyhedron": ("s1",)}, pending_constructions=(),
        )
        cases.append({"case_id": fr.case_id, "uid": f"curved::{fr.case_id}", "subfamily": "sphere_hosted_pyramid_secant", "frame": fr, "goal_specs": goals, "problem_text": fr.problem_text})

    return cases


def _mine_noncircular_counterfactuals(
    items: list[dict[str, Any]],
    pol: P.ConstructionPolicy,
    *,
    domain_tag: str,
    max_groups: int,
) -> list[dict[str, Any]]:
    """D2-D3 Non-circular deterministic M0 oracle (`guide=None`, `CPSEQ_ENGINE`) classifying into 6 explicit classes."""
    pl = C.DynamicConstructionPlanner(mode="v2")
    bd_root = PL.SearchBudget(**{"max_plans": 1, "max_depth": 7, "max_expanded_states": 120, "max_candidate_operators": 320, "max_wall_clock_ms": 1500.0, **P.SEARCH_ENGINES[C.CPSEQ_ENGINE]})
    bd_sub = PL.SearchBudget(**{"max_plans": 1, "max_depth": 7, "max_expanded_states": 85, "max_candidate_operators": 240, "max_wall_clock_ms": 1200.0, **P.SEARCH_ENGINES[C.CPSEQ_ENGINE]})
    cols = [P.V5_FEATURE_INDEX[fn] for fn in pol.artifact["feature_names"]]
    groups: list[dict[str, Any]] = []

    for it in items:
        if len(groups) >= max_groups:
            break
        fr = it["frame"]
        gs = tuple(it["goal_specs"])
        if fr.error_code is not None or it.get("expected_negative"):
            continue
        cur = ST.make_initial_search_state(fr)
        seen_parent_sigs: set[str] = {cur.canonical_state_signature()}
        frontier_states: list[ST.PlannerSearchState] = [cur]

        for step_depth in range(3):
            if not frontier_states or len(groups) >= max_groups:
                break
            st = frontier_states.pop(0)
            pts_, lns_, pls_, segs_, secs_, sols_ = PL._collect_typed_views(st)
            unmet = []
            cands = []
            seen_ek: set[Any] = set()
            for g in gs:
                ev = OP.evaluate_goal_if_witnessed(
                    g, points_by_id=pts_, lines_by_id=lns_, planes_by_id=pls_, segments_by_id=segs_,
                    sections_by_id=secs_, solids_by_id=sols_,
                    spheres_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "sphere3"},
                    circles_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "circle3"},
                    curved_solids_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_solid3"},
                    curved_sections_by_id={oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "curved_section3"},
                    relations=st.relations, key_to_ids=st.key_to_ids, chart_metric=fr.chart_metric, label_aliases=st.label_aliases,
                )
                if ev is None:
                    unmet.append(g)
                    for c in PL._generate_candidates(st, fr, g, mode="v2", typed_views=(pts_, lns_, pls_, segs_, secs_, sols_), enable_advanced_compositions=True):
                        c["goal_kind"] = g.goal_kind
                        ek = PL._action_equivalence_key(st, c)
                        if ek not in seen_ek:
                            seen_ek.add(ek)
                            cands.append(c)
            if len(cands) < 2 or not unmet:
                continue

            # Pure M0 evaluation (guide=None) from current state st for reference shortest step count
            h_cur = PL.compute_strategy_aware_heuristic(st, gs)
            feats = P.candidate_features_v5_batch(st, fr.chart_metric, gs, unmet, cands[:10], state_heuristic=h_cur)
            scores = pol.score(feats)

            eval_rows: list[dict[str, Any]] = []
            nxt_by_idx: dict[int, ST.PlannerSearchState] = {}
            for idx_c, c in enumerate(cands[:10]):
                try:
                    nxt = PL._apply_candidate_step(
                        st, fr,
                        operator_id=c["operator_id"], input_id_map=c["inputs"],
                        output_label_overrides=c.get("overrides"), params=c.get("params"),
                        pending_resolved_id=c.get("pending_id"), origin=c.get("origin", "AUXILIARY_CONSTRUCTION"),
                        learner_hint="", step_seq=idx_c + 1,
                    )
                except (VR.VerificationError, Exception):
                    nxt = None
                if nxt is None:
                    eval_rows.append({"cand_idx": idx_c, "op": c["operator_id"], "solved": False, "status": "STEP_VERIFICATION_FAILED", "raw_class": "DEAD_END_OR_UNSOLVED", "steps_via_c": None, "child_exp": None, "used_in_closure": False})
                    continue

                sig_n = nxt.canonical_state_signature()
                if sig_n in seen_parent_sigs:
                    eval_rows.append({"cand_idx": idx_c, "op": c["operator_id"], "solved": False, "status": "DUPLICATE_SIGNATURE", "raw_class": "DUPLICATE_STATE", "steps_via_c": None, "child_exp": None, "used_in_closure": False})
                    continue

                pts2, lns2, pls2, segs2, secs2, sols2 = PL._collect_typed_views(nxt)
                all_met = (not nxt.pending) and all(
                    OP.evaluate_goal_if_witnessed(
                        gg, points_by_id=pts2, lines_by_id=lns2, planes_by_id=pls2, segments_by_id=segs2,
                        sections_by_id=secs2, solids_by_id=sols2,
                        spheres_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "sphere3"},
                        circles_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "circle3"},
                        curved_solids_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "curved_solid3"},
                        curved_sections_by_id={oid: o.exact_value for oid, o in nxt.objects.items() if o.object_kind == "curved_section3"},
                        relations=nxt.relations, key_to_ids=nxt.key_to_ids, chart_metric=fr.chart_metric, label_aliases=nxt.label_aliases,
                    ) is not None
                    for gg in gs
                )
                if all_met:
                    eval_rows.append({"cand_idx": idx_c, "op": c["operator_id"], "solved": True, "status": "IMMEDIATE_GOAL", "steps_via_c": 1, "remaining_steps": 0, "child_exp": 1, "used_in_closure": True})
                    nxt_by_idx[idx_c] = nxt
                    continue

                h_nxt = PL.compute_strategy_aware_heuristic(nxt, gs)
                ckpt = PL.ContinuationCheckpoint(
                    frame=fr, goals=gs, init_state=st, deferred_pending=(),
                    frontier=((nxt.cost + h_nxt, nxt.depth, 0, sig_n, nxt),),
                    visited_sigs={s_: step_depth for s_ in seen_parent_sigs} | {sig_n: nxt.depth},
                    path_nll={}, next_seq=1, seen_solution_sigs=frozenset(), root_projection_keys=frozenset(),
                    goal_op_cache={}, collected_solutions=(), op_cache={}, base_expanded_states=0, base_candidate_operators_evaluated=0, base_wall_ms=0.0,
                )
                # Pure M0 (policy_guide=None strictly)
                sub_r = pl.plan(frame=fr, goal_specs=gs, budget=bd_sub, policy_guide=None, resume_checkpoint=ckpt)
                if sub_r.status == "GOAL_VERIFIED" and sub_r.plans:
                    pl0 = sub_r.plans[0]
                    # Non-circular dependency-closure check: did this candidate's added node(s) contribute to goal closure?
                    new_nids = {nd.node_id for nd in nxt.nodes[len(st.nodes):]}
                    closure_ids = set(trace_dependencies(pl0.proof_graph, pl0.proof_graph.goal_node_ids))
                    used_in_closure = bool(new_nids & closure_ids) if new_nids else True
                    rem_steps = max(1, len(pl0.proof_graph.nodes) - len([n for n in nxt.nodes]) - 1)
                    # Cleaner: count CONSTRUCTION + DERIVED_RELATION nodes after st
                    post_step_ops = sum(1 for n in pl0.proof_graph.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION")) - sum(1 for n in st.nodes if n.node_type in ("CONSTRUCTION", "DERIVED_RELATION"))
                    steps_via = max(1, post_step_ops)
                    cexp = int(sub_r.telemetry["expanded_states"]) + 1
                    eval_rows.append({
                        "cand_idx": idx_c, "op": c["operator_id"], "solved": True, "status": "GOAL_VERIFIED",
                        "steps_via_c": steps_via, "remaining_steps": max(1, steps_via - 1), "child_exp": cexp,
                        "used_in_closure": used_in_closure,
                    })
                    nxt_by_idx[idx_c] = nxt
                else:
                    raw_cls = "UNKNOWN_BUDGET_EXHAUSTED" if sub_r.status == "SEARCH_RESOURCE_LIMIT" else "DEAD_END_OR_UNSOLVED"
                    eval_rows.append({"cand_idx": idx_c, "op": c["operator_id"], "solved": False, "status": sub_r.status, "raw_class": raw_cls, "steps_via_c": None, "child_exp": None, "used_in_closure": False})

            # Assign deterministic 6-class label across candidates in this state
            used_solved = [x for x in eval_rows if x["solved"] and x["used_in_closure"]]
            if not used_solved or len(eval_rows) < 2:
                continue
            min_steps = min(int(x["steps_via_c"]) for x in used_solved)
            max_steps = max(int(x["steps_via_c"]) for x in used_solved)
            min_exp_at_min = min(int(x["child_exp"]) for x in used_solved if x["steps_via_c"] == min_steps)
            max_exp_at_min = max(int(x["child_exp"]) for x in used_solved if x["steps_via_c"] == min_steps)
            has_worse = any((not x["solved"]) or (not x["used_in_closure"]) or (int(x["steps_via_c"] or 999) > min_steps) for x in eval_rows)

            for x in eval_rows:
                if not x["solved"]:
                    x["class_6"] = x["raw_class"] if x["raw_class"] in ("DUPLICATE_STATE", "DEAD_END_OR_UNSOLVED") else "DEAD_END_OR_UNSOLVED"
                elif not x["used_in_closure"]:
                    x["class_6"] = "NON_GOAL_DISTRACTOR"
                elif x["steps_via_c"] > min_steps:
                    x["class_6"] = "LENGTHENS_SOLVABLE"
                elif has_worse or max_exp_at_min > min_exp_at_min:
                    if x["child_exp"] == min_exp_at_min:
                        x["class_6"] = "SHORTENS_TO_GOAL"
                    else:
                        x["class_6"] = "NEUTRAL_SOLVABLE"
                else:
                    x["class_6"] = "NEUTRAL_SOLVABLE"

            min_remaining = max(0, min_steps - 1)
            groups.append({
                "case_id": it["case_id"],
                "domain": domain_tag,
                "depth": st.depth,
                "min_remaining_steps": min_remaining,
                "goal_kinds": [g.goal_kind for g in unmet],
                "n_candidates": len(eval_rows),
                "features_v5": [[row[ci] for ci in cols] for row in feats[:len(eval_rows)]],
                "rel98_scores": [round(float(scores[x["cand_idx"]]), 6) for x in eval_rows],
                "candidates": eval_rows,
            })

            # Advance deterministically to one non-terminal optimal child for depth + 1 exploration
            best_nxt_cands = [x["cand_idx"] for x in eval_rows if x.get("class_6") == "SHORTENS_TO_GOAL" and x.get("remaining_steps", 0) >= 1 and x["cand_idx"] in nxt_by_idx]
            if not best_nxt_cands:
                best_nxt_cands = [x["cand_idx"] for x in used_solved if x.get("remaining_steps", 0) >= 1 and x["cand_idx"] in nxt_by_idx]
            if best_nxt_cands:
                nxt_state = nxt_by_idx[best_nxt_cands[0]]
                seen_parent_sigs.add(nxt_state.canonical_state_signature())
                frontier_states.append(nxt_state)

    return groups


def _score_groups(groups: list[dict[str, Any]], w: list[float], mean: list[float], std: list[float], *, mask: list[bool] | None = None) -> dict[str, Any]:
    """Compute strict ordered pairwise ranking metrics (preferred SHORTENS_TO_GOAL vs strictly worse classes)."""
    pairs_total = corr = ties = coll = 0
    for g in groups:
        cands = g["candidates"]
        feats = g["features_v5"]
        n_dim = len(w)
        # Re-score cleanly from weights
        scores = []
        for row in feats:
            z = 0.0
            for j in range(n_dim):
                if mask is not None and not mask[j]:
                    continue
                z += w[j] * ((row[j] - mean[j]) / max(1e-6, std[j]))
            scores.append(z)
        for i in range(len(cands)):
            for k in range(i + 1, len(cands)):
                ci, ck = cands[i]["class_6"], cands[k]["class_6"]
                worse_classes = {"LENGTHENS_SOLVABLE", "NON_GOAL_DISTRACTOR", "DEAD_END_OR_UNSOLVED", "DUPLICATE_STATE"}
                if ci == "SHORTENS_TO_GOAL" and ck in worse_classes:
                    a, b = i, k
                elif ck == "SHORTENS_TO_GOAL" and ci in worse_classes:
                    a, b = k, i
                elif ci == "SHORTENS_TO_GOAL" and ck == "NEUTRAL_SOLVABLE" and cands[i]["child_exp"] < cands[k]["child_exp"]:
                    a, b = i, k
                elif ck == "SHORTENS_TO_GOAL" and ci == "NEUTRAL_SOLVABLE" and cands[k]["child_exp"] < cands[i]["child_exp"]:
                    a, b = k, i
                else:
                    continue
                pairs_total += 1
                if max(abs(feats[a][j] - feats[b][j]) for j in range(n_dim)) < 1e-9:
                    coll += 1
                if scores[a] > scores[b] + 1e-12:
                    corr += 1
                elif abs(scores[a] - scores[b]) <= 1e-12:
                    ties += 1
    return {
        "groups": len(groups),
        "pairs": pairs_total,
        "correct": corr,
        "ties": ties,
        "accuracy": round(corr / pairs_total, 4) if pairs_total else None,
        "feature_collisions": coll,
        "collision_rate": round(coll / pairs_total, 4) if pairs_total else 0.0,
    }


def _deep_feature_audit_d6(groups: list[dict[str, Any]], pol: P.ConstructionPolicy, curved_cases: list[dict[str, Any]]) -> dict[str, Any]:
    art = pol.artifact
    fnames = list(art["feature_names"])
    w = [float(x) for x in art["weights"]["w"]]
    mean = [float(x) for x in art["normalization"]["mean"]]
    std = [max(1e-6, float(x)) for x in art["normalization"]["std"]]
    n_dim = len(fnames)
    cols = [P.V5_FEATURE_INDEX[fn] for fn in fnames]

    state_var_cnt = [0] * n_dim
    nonzero_cnt = [0] * n_dim
    total_rows = 0
    for g in groups:
        feats = g["features_v5"]
        if len(feats) >= 2:
            for j in range(n_dim):
                col = [r[j] for r in feats]
                if max(col) - min(col) > 1e-12:
                    state_var_cnt[j] += 1
        for r in feats:
            total_rows += 1
            for j in range(n_dim):
                if abs(r[j]) > 1e-12:
                    nonzero_cnt[j] += 1

    group_stats: dict[str, Any] = {}
    grp_names = sorted({_feature_group(fn) for fn in fnames})
    base_score_all = _score_groups(groups, w, mean, std)
    lh_groups = [g for g in groups if g["min_remaining_steps"] >= 2]
    base_score_lh = _score_groups(lh_groups, w, mean, std)

    for grp in grp_names:
        idxs = [j for j, fn in enumerate(fnames) if _feature_group(fn) == grp]
        l2 = math.sqrt(sum(w[j] * w[j] for j in idxs))
        l1 = sum(abs(w[j]) for j in idxs)
        active_in_states = sum(1 for j in idxs if state_var_cnt[j] > 0)
        mean_firing = sum(nonzero_cnt[j] for j in idxs) / max(1, total_rows * len(idxs))
        mask = [_feature_group(fn) != grp for fn in fnames]
        abl_all = _score_groups(groups, w, mean, std, mask=mask)
        abl_lh = _score_groups(lh_groups, w, mean, std, mask=mask)
        group_stats[grp] = {
            "dims": len(idxs),
            "weight_l2": round(l2, 4),
            "weight_l1": round(l1, 4),
            "state_varying_dims": active_in_states,
            "mean_firing_rate": round(mean_firing, 4),
            "ablation_delta_acc_all": round((abl_all["accuracy"] or 0.0) - (base_score_all["accuracy"] or 0.0), 4) if base_score_all["accuracy"] is not None else None,
            "ablation_delta_acc_long_horizon": round((abl_lh["accuracy"] or 0.0) - (base_score_lh["accuracy"] or 0.0), 4) if base_score_lh["accuracy"] is not None else None,
        }

    # Scaling invariance k=3 on both Polyhedral (P75_47) and Cone Curved (CPSEQ_CURVED_CONE_1)
    wl185, _ = C.load_cicesq_workloads()
    p47 = next(x for x in wl185 if x["case_id"] == "P75_47_mg_rtri")
    c0 = curved_cases[0]

    def _scale_diff_check(it: dict[str, Any]) -> float:
        fr, gs = it["frame"], tuple(it["goal_specs"])
        st0 = ST.make_initial_search_state(fr)
        ca0 = PL._generate_candidates(st0, fr, gs[0])
        for c in ca0:
            c["goal_kind"] = gs[0].goal_kind
        if not ca0:
            return 0.0
        fv0 = P.candidate_features_v5_batch(st0, fr.chart_metric, gs, list(gs), ca0, state_heuristic=PL.compute_strategy_aware_heuristic(st0, gs))
        k3 = Fraction(3)
        kmap: dict[str, str] = {}
        s_pts = {pid: pv.scale(k3) for pid, pv in fr.points.items()}
        for pid, pv in fr.points.items():
            kmap[canonical_point_key(pv)] = canonical_point_key(s_pts[pid])
        s_lns = {lid: E.Line3(point=lv.point.scale(k3), direction=lv.direction) for lid, lv in fr.lines.items()}
        for lid, lv in fr.lines.items():
            kmap[canonical_line_key(lv)] = canonical_line_key(s_lns[lid])
        s_segs = {sid: E.Segment3(sv.point_a.scale(k3), sv.point_b.scale(k3)) for sid, sv in fr.segments.items()}
        s_pls = {plid: E.Plane3(point=plv.point.scale(k3), normal=plv.normal) for plid, plv in fr.planes.items()}
        for plid, plv in fr.planes.items():
            kmap[canonical_plane_key(plv)] = canonical_plane_key(s_pls[plid])
        s_poly = SEC.Polyhedron(vertices=tuple(v.scale(k3) for v in fr.polyhedron.vertices), faces=fr.polyhedron.faces) if fr.polyhedron else None
        s_csol = {cid: CurvedSolidWitness(kind=cw.kind, anchor=cw.anchor.scale(k3), apex_or_top=cw.apex_or_top.scale(k3) if cw.apex_or_top is not None else None, radius_sq=cw.radius_sq * 9, height_sq=(cw.height_sq * 9 if cw.height_sq is not None else None)) for cid, cw in (fr.curved_solids or {}).items()}
        s_rels = tuple((rk, tuple(kmap.get(a, a) for a in args), neg) for rk, args, neg in fr.given_relations)
        fr_sc = replace(fr, points=s_pts, lines=s_lns, segments=s_segs, planes=s_pls, polyhedron=s_poly, curved_solids=s_csol, given_relations=s_rels)
        st1 = ST.make_initial_search_state(fr_sc)
        ca1 = PL._generate_candidates(st1, fr_sc, gs[0])
        for c in ca1:
            c["goal_kind"] = gs[0].goal_kind
        fv1 = P.candidate_features_v5_batch(st1, fr_sc.chart_metric, gs, list(gs), ca1, state_heuristic=PL.compute_strategy_aware_heuristic(st1, gs))
        r0_98 = [[row[ci] for ci in cols] for row in fv0]
        r1_98 = [[row[ci] for ci in cols] for row in fv1]
        return max((abs(a - b) for x, y in zip(r0_98, r1_98) for a, b in zip(x, y)), default=0.0)

    always_const = [fnames[j] for j in range(n_dim) if state_var_cnt[j] == 0]
    always_zero = [fnames[j] for j in range(n_dim) if nonzero_cnt[j] == 0]
    return {
        "schema_dims": n_dim,
        "groups_audited": len(groups),
        "state_rows_audited": total_rows,
        "state_varying_dims": sum(1 for c in state_var_cnt if c > 0),
        "always_state_constant_dims_count": len(always_const),
        "always_zero_dims_count": len(always_zero),
        "semantic_group_audit": group_stats,
        "scale_invariance_k3_poly_max_abs_diff": _scale_diff_check(p47),
        "scale_invariance_k3_curved_max_abs_diff": _scale_diff_check(c0),
    }


def _train_proximal_rel98_if_triggered(train_groups: list[dict[str, Any]], base_pol: P.ConstructionPolicy) -> tuple[dict[str, Any], dict[str, Any]]:
    art0 = base_pol.artifact
    bw = [float(x) for x in art0["weights"]["w"]]
    mean = [float(x) for x in art0["normalization"]["mean"]]
    std = [max(1e-6, float(x)) for x in art0["normalization"]["std"]]
    n_dim = len(bw)
    pairs: list[list[float]] = []
    worse_classes = {"LENGTHENS_SOLVABLE", "NON_GOAL_DISTRACTOR", "DEAD_END_OR_UNSOLVED", "DUPLICATE_STATE"}
    for g in train_groups:
        cands, feats = g["candidates"], g["features_v5"]
        for i in range(len(cands)):
            for k in range(i + 1, len(cands)):
                ci, ck = cands[i]["class_6"], cands[k]["class_6"]
                if ci == "SHORTENS_TO_GOAL" and ck in worse_classes:
                    a, b = i, k
                elif ck == "SHORTENS_TO_GOAL" and ci in worse_classes:
                    a, b = k, i
                else:
                    continue
                pairs.append([(feats[a][j] - feats[b][j]) / std[j] for j in range(n_dim)])
    w = list(bw)
    lr = 0.04
    l2_anchor = 0.30
    epochs = 25
    rng = random.Random(C.SEED)
    order = list(range(len(pairs)))
    for _ in range(epochs):
        rng.shuffle(order)
        for pid in order:
            dx = pairs[pid]
            z = max(-20.0, min(20.0, sum(w[j] * dx[j] for j in range(n_dim))))
            err = (1.0 / (1.0 + math.exp(-z))) - 1.0
            for j in range(n_dim):
                if dx[j] != 0.0 or w[j] != bw[j]:
                    w[j] -= lr * (err * dx[j] + l2_anchor * (w[j] - bw[j]))
    artifact = {
        "schema_version": art0["schema_version"],
        "model_id": "axo-cpseq-bounded-rel98-candidate",
        "model_version": "cpseq_c2_bounded",
        "feature_schema": art0["feature_schema"],
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"hidden": 0},
        "feature_names": list(art0["feature_names"]),
        "normalization": {"mean": mean, "std": std},
        "weights": {"b": 0.0, "w": [round(x, 8) for x in w]},
        "weights_sha256": "",
        "trained_ops": list(art0["trained_ops"]),
        "trained_goals": list(art0["trained_goals"]),
    }
    artifact["weights_sha256"] = P.weights_payload_sha256(artifact)
    return artifact, {"training_pairs": len(pairs), "epochs": epochs, "lr": lr, "l2_anchor": l2_anchor}


def main() -> None:
    dirs = C.make_run_dirs()
    rel98_path = C.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = C.sha256_file(rel98_path)
    assert rel98_sha == C.REL98_SHA256, f"Frozen Rel98 SHA drifted: {rel98_sha}"
    pol = P._load_pinned_policy(str(rel98_path), C.REL98_SHA256)
    gf_rel98 = C.guide_factory(C.REL98_PROFILE)
    w = [float(x) for x in pol.artifact["weights"]["w"]]
    mean = [float(x) for x in pol.artifact["normalization"]["mean"]]
    std = [max(1e-6, float(x)) for x in pol.artifact["normalization"]["std"]]

    pools = C.load_regression_pools()
    dev_items = [it for it in pools["development_185"] if not it.get("expected_negative")]
    hold_items = [it for it in pools["Holdout150"] if not it.get("expected_negative")]
    curved_suite = _build_genuine_curved_multiaction_suite()

    print("CYCLE2_M2_MINING_CF_START", flush=True)
    # Focus polyhedral mining on multi-step dev cases so D3 non-terminal min_remaining >= 2 is richly sampled
    pl_m0 = C.DynamicConstructionPlanner(mode="v2")
    hard_poly_seed = []
    for it in dev_items:
        r0, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=1)
        if r0.status == "GOAL_VERIFIED" and int(r0.telemetry.get("first_plan_expanded_states") or 0) >= 2:
            hard_poly_seed.append(it)
    poly_cf = _mine_noncircular_counterfactuals(hard_poly_seed[:55], pol, domain_tag="polyhedral_dev", max_groups=40)
    curved_cf = _mine_noncircular_counterfactuals(curved_suite, pol, domain_tag="curved_multi_action", max_groups=20)
    all_cf = poly_cf + curved_cf

    lh_ge2_cf = [g for g in all_cf if g["min_remaining_steps"] >= 2]
    lh_ge3_cf = [g for g in all_cf if g["min_remaining_steps"] >= 3]

    score_all = _score_groups(all_cf, w, mean, std)
    score_poly = _score_groups(poly_cf, w, mean, std)
    score_curved = _score_groups(curved_cf, w, mean, std)
    score_lh2 = _score_groups(lh_ge2_cf, w, mean, std)
    score_lh3 = _score_groups(lh_ge3_cf, w, mean, std)

    cls_counts: Counter[str] = Counter(c["class_6"] for g in all_cf for c in g["candidates"])
    print(f"CYCLE2_M2_CF_DONE: groups={len(all_cf)} lh2={len(lh_ge2_cf)} curved={len(curved_cf)} acc_all={score_all['accuracy']} acc_lh2={score_lh2['accuracy']} acc_curved={score_curved['accuracy']}", flush=True)

    # D4-D5 End-to-End Curved Coverage vs Learned Guidance on genuine 10 curved/hosted multi-action problems
    curved_e2e = []
    for it in curved_suite:
        r_b4, _ = C.run_case(pl_m0, it, engine=C.RECONCILED_ENGINE, guide_fac=None, max_plans=3)
        r_cp_m0, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)
        r_cp_rel, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
        pg_info = r_cp_rel.telemetry.get("policy_guidance") or {}
        vv = C.verify_plans_uncached_l0_l4_and_student(it["frame"], r_cp_rel.plans, problem_text=it.get("problem_text", "")) if r_cp_rel.plans else {"all_l0_l4_passed": False, "student_leak_clean": False}
        curved_e2e.append({
            "case_id": it["case_id"],
            "subfamily": it["subfamily"],
            "b4_m0_solved": r_b4.status == "GOAL_VERIFIED",
            "cpseq_m0_solved": r_cp_m0.status == "GOAL_VERIFIED",
            "cpseq_rel98_solved": r_cp_rel.status == "GOAL_VERIFIED",
            "b4_fp": int(r_b4.telemetry.get("first_plan_expanded_states") or r_b4.telemetry.get("expanded_states") or 0),
            "cpseq_m0_fp": int(r_cp_m0.telemetry.get("first_plan_expanded_states") or r_cp_m0.telemetry.get("expanded_states") or 0),
            "cpseq_rel98_fp": int(r_cp_rel.telemetry.get("first_plan_expanded_states") or r_cp_rel.telemetry.get("expanded_states") or 0),
            "cpseq_m0_tot": int(r_cp_m0.telemetry.get("expanded_states") or 0),
            "cpseq_rel98_tot": int(r_cp_rel.telemetry.get("expanded_states") or 0),
            "policy_calls": int(pg_info.get("calls") or 0),
            "policy_skipped_calls": int(pg_info.get("skipped_calls") or 0),
            "l0_l4_ok": vv["all_l0_l4_passed"],
            "student_zero_leak": vv["student_leak_clean"],
        })

    # D3 End-to-End Stratified Non-Terminal Deep Cases across dev185 & Holdout150 (CPSEQ M0 vs CPSEQ Rel98)
    strat_long_horizon = {}
    for pname, pitems in (("development_185", dev_items), ("Holdout150", hold_items)):
        bins: dict[str, list[tuple[int, int, int, int, int]]] = {}
        for it in pitems:
            r0, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)
            r1, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
            if r0.status != "GOAL_VERIFIED" or r1.status != "GOAL_VERIFIED":
                continue
            fp0 = int(r0.telemetry.get("first_plan_expanded_states") or r0.telemetry["expanded_states"])
            fp1 = int(r1.telemetry.get("first_plan_expanded_states") or r1.telemetry["expanded_states"])
            t0 = int(r0.telemetry["expanded_states"])
            t1 = int(r1.telemetry["expanded_states"])
            calls = int((r1.telemetry.get("policy_guidance") or {}).get("calls") or 0)
            tags = ["all_solved"]
            if fp0 >= 4:
                tags.append("non_trivial_fp_ge4")
            if fp0 >= 6:
                tags.append("deep_horizon_fp_ge6")
            if calls > 0:
                tags.append("policy_invoked_multiaction")
            for tg in tags:
                bins.setdefault(tg, []).append((fp0, fp1, t0, t1, calls))
        strat_long_horizon[pname] = {
            tg: {
                "cases": len(rows),
                "m0_fp_mean": round(sum(r[0] for r in rows) / len(rows), 4),
                "rel98_fp_mean": round(sum(r[1] for r in rows) / len(rows), 4),
                "m0_tot_mean": round(sum(r[2] for r in rows) / len(rows), 4),
                "rel98_tot_mean": round(sum(r[3] for r in rows) / len(rows), 4),
                "mean_policy_calls": round(sum(r[4] for r in rows) / len(rows), 4),
                "stage_a_wtl": C.paired_win_tie_loss([r[1] for r in rows], [r[0] for r in rows]),
            }
            for tg, rows in sorted(bins.items())
        }

    # D6 98D Representation Audit
    d6_audit = _deep_feature_audit_d6(all_cf, pol, curved_suite)

    # D7-D8 Conditional Training Trigger Check
    acc_all = score_all["accuracy"]
    acc_lh2 = score_lh2["accuracy"]
    acc_curv = score_curved["accuracy"]
    d7_triggered = bool(
        (acc_all is not None and acc_all < 0.90)
        or (acc_lh2 is not None and acc_lh2 < 0.90)
        or (acc_curv is not None and acc_curv < 0.90)
    )
    d8_verdict = "FROZEN_REL98_REMAINS_PREFERRED"
    d7_exp: dict[str, Any] = {
        "triggered": d7_triggered,
        "trigger_threshold": 0.90,
        "observed_accuracies": {"all_cf": acc_all, "long_horizon_ge2": acc_lh2, "curved_multi_action": acc_curv},
    }
    if d7_triggered and len(all_cf) >= 6:
        # Strict disjoint split within counterfactuals: train on first 60% poly + first 50% curved, validate on held-out 40% poly + 50% curved + dev[:40]
        tr_cf = poly_cf[: max(1, int(len(poly_cf) * 0.6))] + curved_cf[: max(1, len(curved_cf) // 2)]
        va_cf = poly_cf[max(1, int(len(poly_cf) * 0.6)) :] + curved_cf[max(1, len(curved_cf) // 2) :]
        art_cand, tr_meta = _train_proximal_rel98_if_triggered(tr_cf, pol)
        cand_p = dirs["artifacts"] / "cpseq_rel98_conditional_candidate.json"
        C.write_json_clean(cand_p, art_cand)
        cand_sha = C.sha256_file(cand_p)
        wc = [float(x) for x in art_cand["weights"]["w"]]
        va_frozen = _score_groups(va_cf, w, mean, std)
        va_cand = _score_groups(va_cf, wc, mean, std)
        # End-to-end validation check on held-out dev + curved val
        pol_c = P._load_pinned_policy(str(cand_p), cand_sha)
        prof = P.MODEL2_POLICY_PROFILES[C.REL98_PROFILE]
        gf_c = lambda _f=None, _g=None, _m=3, **ov: P.PolicyGuide(
            policy=pol_c, beta=float(prof["beta"]), first_plan_only=bool(prof["first_plan_only"]),
            goal_scoped_first_plan_only=bool(prof["goal_scoped_first_plan_only"]),
            rekey_frontier_on_stop=bool(prof["rekey_frontier_on_stop"]),
            post_first_plan_max_calls=prof["post_first_plan_max_calls"], stall_expansions=prof["stall_expansions"],
            warmup_m0_expansions=int(prof["warmup_m0_expansions"]), share_operator_results=bool(prof["share_operator_results"]),
            fast_linear_scoring=bool(prof["fast_linear_scoring"]), skip_single_candidate=bool(prof["skip_single_candidate"]),
            local_offset_only=bool(prof["local_offset_only"]), calibrated_adaptive_gate=bool(prof["calibrated_adaptive_gate"]),
            min_candidates=int(prof["min_candidates"]), m0_ambiguity_margin=prof["m0_ambiguity_margin"],
            enforce_trained_domain_guard=False, mixed_domain_mode=str(prof["mixed_domain_mode"]),
            **{**C.WORK_UNITS_DEFAULT, **ov},
        )
        dev_slice = dev_items[55:115]
        fp_rel_sum = fp_cand_sum = tot_rel_sum = tot_cand_sum = s_rel = s_cand = 0
        for it in dev_slice:
            rr, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=gf_rel98, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
            rc, _ = C.run_case(pl_m0, it, engine=C.CPSEQ_ENGINE, guide_fac=gf_c, max_plans=3, guide_overrides=C.WORK_UNITS_DEFAULT)
            if rr.status == "GOAL_VERIFIED":
                s_rel += 1
                fp_rel_sum += int(rr.telemetry.get("first_plan_expanded_states") or rr.telemetry["expanded_states"])
                tot_rel_sum += int(rr.telemetry["expanded_states"])
            if rc.status == "GOAL_VERIFIED":
                s_cand += 1
                fp_cand_sum += int(rc.telemetry.get("first_plan_expanded_states") or rc.telemetry["expanded_states"])
                tot_cand_sum += int(rc.telemetry["expanded_states"])
        promote = (
            (va_cand["accuracy"] or 0.0) > (va_frozen["accuracy"] or 0.0) + 0.02
            and s_cand >= s_rel
            and fp_cand_sum <= fp_rel_sum
            and tot_cand_sum <= tot_rel_sum
        )
        d7_exp.update({
            "training_meta": tr_meta,
            "val_cf_frozen": va_frozen,
            "val_cf_candidate": va_cand,
            "e2e_dev_slice_check": {"cases": len(dev_slice), "solved_rel98": s_rel, "solved_cand": s_cand, "fp_sum_rel98": fp_rel_sum, "fp_sum_cand": fp_cand_sum, "tot_sum_rel98": tot_rel_sum, "tot_sum_cand": tot_cand_sum},
            "promoted": promote,
            "decision_note": "Candidate did not improve strictly across validation splits without regression; retain Frozen Rel98." if not promote else "Promoted per D7 gate.",
        })
        if promote:
            d8_verdict = "CPSEQ_BOUNDED_REL98_ADOPTED"
    else:
        d7_exp["promoted"] = False
        d7_exp["decision_note"] = "All counterfactual accuracy thresholds >= 0.90 under non-circular M0 oracle; no additional training justified."

    # Emit compact raw receipts (zero dense vectors bloated, full per-group action classes)
    receipts = {
        "schema_version": "cpseq-counterfactual-supervision-receipts/1",
        "oracle_mode": "PURE_M0_CPSEQ_NO_POLICY_GUIDE",
        "class_6_counts": dict(cls_counts),
        "groups": [
            {
                "case_id": g["case_id"],
                "domain": g["domain"],
                "depth": g["depth"],
                "min_remaining_steps": g["min_remaining_steps"],
                "goal_kinds": g["goal_kinds"],
                "n_candidates": g["n_candidates"],
                "rel98_scores": g["rel98_scores"],
                "candidates": g["candidates"],
            }
            for g in all_cf
        ],
    }
    C.write_json_clean(dirs["raw"] / "counterfactual_supervision_receipts.json", receipts)

    report = {
        "schema_version": "cpseq-model2-long-horizon-and-curved-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "d1_frozen_rel98_integrity": {
            "sha256": rel98_sha,
            "matches_expected": rel98_sha == C.REL98_SHA256,
            "architecture": dict(pol.artifact["architecture"]),
            "terminology_note": "Rel98 is a 98-feature linear pairwise ranking function (hidden=0), not a deep neural network.",
            "feature_schema": pol.artifact["feature_schema"],
        },
        "d2_non_circular_counterfactual_oracle": {
            "oracle_engine": C.CPSEQ_ENGINE,
            "guide": None,
            "six_classes": ["SHORTENS_TO_GOAL", "NEUTRAL_SOLVABLE", "LENGTHENS_SOLVABLE", "DEAD_END_OR_UNSOLVED", "DUPLICATE_STATE", "NON_GOAL_DISTRACTOR"],
            "class_counts": dict(cls_counts),
            "overall_summary": score_all,
            "polyhedral_dev_summary": score_poly,
        },
        "d3_long_horizon_non_terminal_audit": {
            "min_remaining_ge_2": score_lh2,
            "min_remaining_ge_3": score_lh3,
            "e2e_stratified_m0_vs_rel98": strat_long_horizon,
        },
        "d4_d5_genuine_curved_multi_action_domain": {
            "cases_total": len(curved_suite),
            "subfamilies": dict(Counter(x["subfamily"] for x in curved_suite)),
            "zero_cloned_distractors": True,
            "counterfactual_learned_ranking": score_curved,
            "e2e_coverage_vs_learned_calls": curved_e2e,
            "coverage_summary": {
                "b4_m0_solved": sum(1 for r in curved_e2e if r["b4_m0_solved"]),
                "cpseq_m0_solved": sum(1 for r in curved_e2e if r["cpseq_m0_solved"]),
                "cpseq_rel98_solved": sum(1 for r in curved_e2e if r["cpseq_rel98_solved"]),
                "cases_where_policy_was_actually_invoked": sum(1 for r in curved_e2e if r["policy_calls"] > 0),
                "total_policy_calls_across_10_cases": sum(r["policy_calls"] for r in curved_e2e),
                "l0_l4_all_passed": sum(1 for r in curved_e2e if r["l0_l4_ok"]),
                "student_zero_leak_all": sum(1 for r in curved_e2e if r["student_zero_leak"]),
            },
        },
        "d6_98d_feature_audit": d6_audit,
        "d7_d8_conditional_training_and_selection": d7_exp,
        "final_model2_selection_verdict": d8_verdict,
        "no_additional_training_justified": d8_verdict == "FROZEN_REL98_REMAINS_PREFERRED",
    }
    C.write_json_clean(dirs["run"] / "MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json", report)
    print(f"CYCLE2_MODEL2_COMPLETE verdict={d8_verdict} d7_triggered={d7_triggered} lh2_acc={score_lh2['accuracy']} curved_acc={score_curved['accuracy']}", flush=True)


if __name__ == "__main__":
    main()
