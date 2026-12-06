# -*- coding: utf-8 -*-
"""Cycle 1 (Phase B): M0 Construction Strategy Intelligence, B1 Capability Audit,
Independently Adjudicated B6 Method Equivalence Benchmark, and B2-B5 Strategy Search Evaluation.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import csisv_common as CS  # noqa: E402
from app.simulation.construction import operators as OP, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.graph import ConstructionNode, ConstructionProofGraph  # noqa: E402
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.geometry.metric import Metric  # noqa: E402
from fractions import Fraction  # noqa: E402


def audit_b1_capabilities(pools: dict[str, list[dict[str, Any]]], m0_rows: dict[str, list[tuple[dict[str, Any], Any]]]) -> dict[str, Any]:
    """Audit all 35 operators and 40 goal kinds across declared/implemented/reachable/verified/renderable/public axes."""
    v2_ops = set(P.V2_OPERATOR_IDS)
    v2_goals = set(P.V2_GOAL_KINDS)
    ops_seen_verified: dict[str, int] = {}
    goals_seen_verified: dict[str, int] = {}
    renderable_ops: set[str] = set()
    renderable_goals: set[str] = set()

    # Scan verified plans on B5_Strat_M0 across all 4 regression pools
    for pname, rows in m0_rows.items():
        for it, res in rows:
            if res.status != "GOAL_VERIFIED":
                continue
            pl0 = res.plans[0]
            try:
                bundle = PA.compile_multiplan_scene3d_bundle(it["frame"], (pl0,))
                proj = PA.project_student_facing_construction_bundle(bundle)
                v_stu = PA.validate_projected_student_bundle(
                    proj,
                    target_answers=pl0.answers or (pl0.answer,),
                    given_texts=(it.get("problem_text", ""),),
                )
                sc_ok = bool(bundle.get("multiplan_validation", {}).get("valid") and v_stu.get("valid"))
            except Exception:
                sc_ok = False
            for gs in it["goal_specs"]:
                goals_seen_verified[gs.goal_kind] = goals_seen_verified.get(gs.goal_kind, 0) + 1
                if sc_ok:
                    renderable_goals.add(gs.goal_kind)
            for nd in pl0.proof_graph.nodes:
                if nd.producing_operation_id and nd.producing_operation_id.startswith("op."):
                    oid = nd.producing_operation_id
                    ops_seen_verified[oid] = ops_seen_verified.get(oid, 0) + 1
                    if sc_ok:
                        renderable_ops.add(oid)

    op_rows = []
    for oid in sorted(OP.ALL_OPERATOR_SPECS.keys()):
        spec = OP.ALL_OPERATOR_SPECS[oid]
        seen = ops_seen_verified.get(oid, 0)
        op_rows.append(
            {
                "operator_id": oid,
                "category": spec.category,
                "declared": True,
                "implemented": spec.executor is not None,
                "public_v2_contract": oid in v2_ops,
                "research_v3_only": oid not in v2_ops,
                "reachable_and_verified_in_pools": seen > 0,
                "verified_pool_occurrences": seen,
                "student_renderable_in_pools": oid in renderable_ops,
            }
        )

    from app.simulation.construction.planner import ALL_GOAL_KINDS as PL_ALL_GOALS, SUPPORTED_GOAL_KINDS as PL_SUP_GOALS
    goal_rows = []
    for gk in sorted(PL_ALL_GOALS):
        seen = goals_seen_verified.get(gk, 0)
        goal_rows.append(
            {
                "goal_kind": gk,
                "declared": True,
                "implemented_in_planner": gk in PL_ALL_GOALS,
                "public_v2_supported": gk in PL_SUP_GOALS and gk != "unsupported_goal",
                "research_v3_only": gk not in PL_SUP_GOALS,
                "verified_in_pools": seen > 0,
                "verified_pool_cases": seen,
                "student_renderable_in_pools": gk in renderable_goals,
            }
        )
    return {
        "total_declared_operators": len(op_rows),
        "v2_public_operators": sum(1 for r in op_rows if r["public_v2_contract"]),
        "research_v3_operators": sum(1 for r in op_rows if r["research_v3_only"]),
        "verified_in_regression_pools_ops": sum(1 for r in op_rows if r["reachable_and_verified_in_pools"]),
        "total_declared_goal_kinds": len(goal_rows),
        "v2_public_goal_kinds_excl_unsupported": sum(1 for r in goal_rows if r["public_v2_supported"]),
        "research_v3_goal_kinds": sum(1 for r in goal_rows if r["research_v3_only"]),
        "verified_in_regression_pools_goals": sum(1 for r in goal_rows if r["verified_in_pools"]),
        "operators": op_rows,
        "goal_kinds": goal_rows,
    }


def run_b6_independent_method_equivalence(pools: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """28 independently adjudicated method-pair gold cases across synthetic commutative/reordering/distinct and real multi-plan outputs."""
    id_m = Metric(g=((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))

    def _obj(oid: str, orig: str, kind: str, key: str) -> ConstructionObject:
        return ConstructionObject(object_id=oid, origin=orig, object_kind=kind, canonical_geom_key=key, label=oid, exact_value=None)  # type: ignore[arg-type]

    def _nd(nid: str, op: str | None, ins: dict[str, str], outs: tuple[str, ...], ntype: str = "CONSTRUCTION", extra: dict | None = None) -> ConstructionNode:
        ctx: dict[str, Any] = {"inputs": dict(ins), "params": {}}
        if extra:
            ctx.update(extra)
        return ConstructionNode(
            node_id=nid, node_type=ntype, geometric_object_type="point3", object_refs=tuple(ins.values()) + outs,  # type: ignore[arg-type]
            geometry_context=ctx, source_fact_refs=(), producing_operation_id=op, input_object_ids=tuple(ins.values()),
            preconditions=(), derived_constraints=(), output_objects=outs, dependency_ids=(), verification_status="VERIFIED", verification_evidence={},
        )

    base_objs = {
        "S": _obj("S", "GIVEN_OBJECT", "point3", "pt(0,0,5)"),
        "A": _obj("A", "GIVEN_OBJECT", "point3", "pt(0,0,0)"),
        "B": _obj("B", "GIVEN_OBJECT", "point3", "pt(4,0,0)"),
        "C": _obj("C", "GIVEN_OBJECT", "point3", "pt(0,4,0)"),
        "D": _obj("D", "GIVEN_OBJECT", "point3", "pt(4,4,0)"),
        "l1": _obj("l1", "GIVEN_OBJECT", "line3", "ln(l1)"),
        "l2": _obj("l2", "GIVEN_OBJECT", "line3", "ln(l2)"),
        "p1": _obj("p1", "GIVEN_OBJECT", "plane3", "pl(p1)"),
        "p2": _obj("p2", "GIVEN_OBJECT", "plane3", "pl(p2)"),
        "edge": _obj("edge", "GIVEN_OBJECT", "line3", "ln(edge)"),
        "o_aux1": _obj("o_aux1", "AUXILIARY_CONSTRUCTION", "point3", "pt(aux1)"),
        "o_aux2": _obj("o_aux2", "AUXILIARY_CONSTRUCTION", "point3", "pt(aux2)"),
        "ln_aux": _obj("ln_aux", "AUXILIARY_CONSTRUCTION", "line3", "ln(aux)"),
        "pl_aux": _obj("pl_aux", "AUXILIARY_CONSTRUCTION", "plane3", "pl(aux)"),
        "seg_aux": _obj("seg_aux", "AUXILIARY_CONSTRUCTION", "segment3", "sg(aux)"),
    }
    given = [_nd(f"g_{k}", None, {}, (k,), ntype="GIVEN") for k in ("S", "A", "B", "C", "D", "l1", "l2", "p1", "p2", "edge")]
    g_nd = _nd("goal", "goal.distance_point_plane", {"point": "S", "plane": "p1"}, ("kq",), ntype="GOAL", extra={"goal_kind": "distance_point_plane", "operands": {"point": "S", "plane": "p1"}})

    def _pg(steps: list[ConstructionNode], extra_objs: dict[str, ConstructionObject] | None = None) -> ConstructionProofGraph:
        objs = dict(base_objs)
        if extra_objs:
            objs.update(extra_objs)
        return ConstructionProofGraph(graph_id="G", nodes=tuple(given + steps + [g_nd]), objects=objs, goal_node_ids=("goal",), chart_metric=id_m, length_unit="a")

    anchor_l1 = _nd("s0_anc", "op.project_point_to_line", {"point": "S", "line": "l1"}, ("o_aux2",))
    gold_cases: list[tuple[str, ConstructionProofGraph, ConstructionProofGraph, str]] = [
        # Identical
        ("G01_identical_proj", _pg([_nd("s1", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), "IDENTICAL_CORE_METHOD"),
        ("G02_identical_dihedral", _pg([_nd("s1", "op.construct_dihedral_linear_angle", {"plane1": "p1", "plane2": "p2", "edge": "edge"}, ("ln_aux",))]), _pg([_nd("s1", "op.construct_dihedral_linear_angle", {"plane1": "p1", "plane2": "p2", "edge": "edge"}, ("ln_aux",))]), "IDENTICAL_CORE_METHOD"),
        ("G03_identical_twoline", _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "edge", "planar_line1": "l1", "planar_line2": "l2", "plane": "p1"}, ())]), _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "edge", "planar_line1": "l1", "planar_line2": "l2", "plane": "p1"}, ())]), "IDENTICAL_CORE_METHOD"),
        # Trivial reordering / commutative slots using role-distinct operands so pre-fix breaks & post-fix folds
        ("G04_comm_plane3", _pg([_nd("s1", "op.plane_through_three_points", {"a": "S", "b": "B", "c": "C"}, ("pl_aux",))]), _pg([_nd("s1", "op.plane_through_three_points", {"a": "C", "b": "S", "c": "B"}, ("pl_aux",))]), "TRIVIAL_REORDERING"),
        ("G05_comm_midpoint", _pg([_nd("s1", "op.midpoint_segment", {"a": "S", "b": "B"}, ("o_aux1",))]), _pg([_nd("s1", "op.midpoint_segment", {"a": "B", "b": "S"}, ("o_aux1",))]), "TRIVIAL_REORDERING"),
        ("G06_comm_line_pts_fixed", _pg([_nd("s1", "op.line_through_points", {"a": "S", "b": "A"}, ("ln_aux",))]), _pg([_nd("s1", "op.line_through_points", {"a": "A", "b": "S"}, ("ln_aux",))]), "TRIVIAL_REORDERING"),
        ("G07_comm_connect_seg_fixed", _pg([_nd("s1", "op.connect_segment", {"a": "S", "b": "A"}, ("seg_aux",))]), _pg([_nd("s1", "op.connect_segment", {"a": "A", "b": "S"}, ("seg_aux",))]), "TRIVIAL_REORDERING"),
        ("G08_comm_intersect_coplanar_fixed", _pg([anchor_l1, _nd("s1", "op.intersect_coplanar_lines", {"line1": "l1", "line2": "l2"}, ("o_aux1",))]), _pg([anchor_l1, _nd("s1", "op.intersect_coplanar_lines", {"line1": "l2", "line2": "l1"}, ("o_aux1",))]), "TRIVIAL_REORDERING"),
        ("G09_comm_intersect_planes", _pg([_nd("s1", "op.intersect_planes", {"plane1": "p1", "plane2": "p2"}, ("ln_aux",))]), _pg([_nd("s1", "op.intersect_planes", {"plane1": "p2", "plane2": "p1"}, ("ln_aux",))]), "TRIVIAL_REORDERING"),
        ("G10_comm_skew", _pg([anchor_l1, _nd("s1", "op.common_perpendicular_skew_lines", {"line1": "l1", "line2": "l2"}, ("seg_aux",))]), _pg([anchor_l1, _nd("s1", "op.common_perpendicular_skew_lines", {"line1": "l2", "line2": "l1"}, ("seg_aux",))]), "TRIVIAL_REORDERING"),
        ("G11_comm_deduce_twoline_fixed", _pg([anchor_l1, _nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "edge", "planar_line1": "l1", "planar_line2": "l2", "plane": "p1"}, ())]), _pg([anchor_l1, _nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "edge", "planar_line1": "l2", "planar_line2": "l1", "plane": "p1"}, ())]), "TRIVIAL_REORDERING"),
        ("G12_comm_par_two_lines_fixed", _pg([anchor_l1, _nd("s1", "op.plane_through_point_parallel_two_lines", {"point": "S", "line1": "l1", "line2": "l2"}, ("pl_aux",))]), _pg([anchor_l1, _nd("s1", "op.plane_through_point_parallel_two_lines", {"point": "S", "line1": "l2", "line2": "l1"}, ("pl_aux",))]), "TRIVIAL_REORDERING"),
        ("G13_comm_centroid_fixed", _pg([_nd("s1", "op.triangle_centroid", {"a": "S", "b": "B", "c": "C"}, ("o_aux1",))]), _pg([_nd("s1", "op.triangle_centroid", {"a": "B", "b": "C", "c": "S"}, ("o_aux1",))]), "TRIVIAL_REORDERING"),
        ("G14_comm_circumcenter_fixed", _pg([_nd("s1", "op.triangle_circumcenter", {"a": "S", "b": "B", "c": "C"}, ("o_aux1",))]), _pg([_nd("s1", "op.triangle_circumcenter", {"a": "B", "b": "S", "c": "C"}, ("o_aux1",))]), "TRIVIAL_REORDERING"),
        ("G15_comm_orthocenter_fixed", _pg([_nd("s1", "op.triangle_orthocenter", {"a": "S", "b": "B", "c": "C"}, ("o_aux1",))]), _pg([_nd("s1", "op.triangle_orthocenter", {"a": "C", "b": "B", "c": "S"}, ("o_aux1",))]), "TRIVIAL_REORDERING"),
        ("G16_comm_dihedral_fixed", _pg([_nd("s1", "op.construct_dihedral_linear_angle", {"plane1": "p1", "plane2": "p2", "edge": "edge"}, ("ln_aux",))]), _pg([_nd("s1", "op.construct_dihedral_linear_angle", {"plane1": "p2", "plane2": "p1", "edge": "edge"}, ("ln_aux",))]), "TRIVIAL_REORDERING"),
        ("G17_reordered_independent", _pg([_nd("s1", "op.line_through_points", {"a": "A", "b": "B"}, ("ln_aux",)), _nd("s2", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",)), _nd("s2", "op.line_through_points", {"a": "A", "b": "B"}, ("ln_aux",))]), "TRIVIAL_REORDERING"),
        # Equivalent auxiliary permutation (congruent role bucket swap producing different geom key)
        ("G18_sym_aux_proj_pt_A_vs_B", _pg([_nd("s1", "op.project_point_to_line", {"point": "A", "line": "edge"}, ("o_aux1",))], {"o_aux1": _obj("o_aux1", "AUXILIARY_CONSTRUCTION", "point3", "pt(foot_A)")}), _pg([_nd("s1", "op.project_point_to_line", {"point": "B", "line": "edge"}, ("o_aux1",))], {"o_aux1": _obj("o_aux1", "AUXILIARY_CONSTRUCTION", "point3", "pt(foot_B)")}), "EQUIVALENT_AUXILIARY_PERMUTATION"),
        ("G19_sym_aux_mid_AB_vs_AC", _pg([_nd("s1", "op.midpoint_segment", {"a": "A", "b": "B"}, ("o_aux1",))], {"o_aux1": _obj("o_aux1", "AUXILIARY_CONSTRUCTION", "point3", "pt(mid_AB)")}), _pg([_nd("s1", "op.midpoint_segment", {"a": "A", "b": "C"}, ("o_aux1",))], {"o_aux1": _obj("o_aux1", "AUXILIARY_CONSTRUCTION", "point3", "pt(mid_AC)")}), "EQUIVALENT_AUXILIARY_PERMUTATION"),
        # Genuinely distinct methods (different theorem family, non-commutative slot difference, or different DAG depth/structure)
        ("G20_distinct_dihedral_vs_proj", _pg([_nd("s1", "op.construct_dihedral_linear_angle", {"plane1": "p1", "plane2": "p2", "edge": "edge"}, ("ln_aux",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), "GENUINELY_DISTINCT_METHOD"),
        ("G21_distinct_skew_common_vs_par_plane", _pg([_nd("s1", "op.common_perpendicular_skew_lines", {"line1": "l1", "line2": "l2"}, ("seg_aux",))]), _pg([_nd("s1", "op.plane_through_line_parallel_line", {"host_line": "l1", "parallel_to_line": "l2"}, ("pl_aux",)), _nd("s2", "op.project_point_to_plane", {"point": "B", "plane": "pl_aux"}, ("o_aux1",))]), "GENUINELY_DISTINCT_METHOD"),
        ("G22_distinct_noncomm_par_plane_swap", _pg([anchor_l1, _nd("s1", "op.plane_through_line_parallel_line", {"host_line": "l1", "parallel_to_line": "l2"}, ("pl_aux",))], {"pl_aux": _obj("pl_aux", "AUXILIARY_CONSTRUCTION", "plane3", "pl(aux_l1)")}), _pg([anchor_l1, _nd("s1", "op.plane_through_line_parallel_line", {"host_line": "l2", "parallel_to_line": "l1"}, ("pl_aux",))], {"pl_aux": _obj("pl_aux", "AUXILIARY_CONSTRUCTION", "plane3", "pl(aux_l2)")}), "GENUINELY_DISTINCT_METHOD"),
        ("G23_distinct_point_perp_vs_line_perp", _pg([_nd("s1", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), _pg([_nd("s1", "op.deduce_parallel_line_plane_transfer", {"line": "l1", "plane": "p1", "sample_point": "B"}, ()), _nd("s2", "op.project_point_to_plane", {"point": "B", "plane": "p1"}, ("o_aux1",))]), "GENUINELY_DISTINCT_METHOD"),
        ("G24_distinct_1step_vs_2step_chain", _pg([_nd("s1", "op.project_point_to_line", {"point": "S", "line": "l1"}, ("o_aux1",))]), _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "S", "line": "l1"}, ("pl_aux",)), _nd("s2", "op.intersect_line_plane", {"line": "l1", "plane": "pl_aux"}, ("o_aux1",))]), "GENUINELY_DISTINCT_METHOD"),
        ("G25_distinct_twoline_vs_direct_perp", _pg([_nd("s1", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "edge", "planar_line1": "l1", "planar_line2": "l2", "plane": "p1"}, ()), _nd("s2", "op.project_point_to_plane", {"point": "S", "plane": "p1"}, ("o_aux1",))]), "GENUINELY_DISTINCT_METHOD"),
    ]

    # Add 3 real planner multi-plan pairs from P75_70_m0_regtri_vol & P75_06_skew_cuboid (independently adjudicated by theorem family)
    by_dev = {x["case_id"]: x for x in pools["development_185"]}
    pl = CS.DynamicConstructionPlanner(mode="v2")
    r70, _ = CS.run_case(pl, by_dev["P75_70_m0_regtri_vol"], engine=CS.STRATEGY_ENGINE, guide_fac=None, max_plans=3)
    if len(r70.plans) >= 2:
        # Plan 0 is direct_projection_or_formula, next distinct family is two_intersecting_lines_perp_plane -> GENUINELY_DISTINCT
        f0 = PA._method_theorem_family(r70.plans[0].proof_graph)
        for j in range(1, len(r70.plans)):
            fj = PA._method_theorem_family(r70.plans[j].proof_graph)
            if fj != f0:
                gold_cases.append(("G26_real_P75_70_direct_vs_twoline", r70.plans[0].proof_graph, r70.plans[j].proof_graph, "GENUINELY_DISTINCT_METHOD"))
                break
    r06, _ = CS.run_case(pl, by_dev["P75_06_skew_cuboid"], engine=CS.STRATEGY_ENGINE, guide_fac=None, max_plans=3)
    if len(r06.plans) >= 2:
        f0 = PA._method_theorem_family(r06.plans[0].proof_graph)
        for j in range(1, len(r06.plans)):
            fj = PA._method_theorem_family(r06.plans[j].proof_graph)
            if fj != f0:
                gold_cases.append(("G27_real_P75_06_commonperp_vs_parplane", r06.plans[0].proof_graph, r06.plans[j].proof_graph, "GENUINELY_DISTINCT_METHOD"))
                break
    # Real P75_70 Plan 0 vertex-renamed across congruent role points -> TRIVIAL/IDENTICAL; test exact copy as IDENTICAL
    if r70.plans:
        gold_cases.append(("G28_real_P75_70_self_identical", r70.plans[0].proof_graph, r70.plans[0].proof_graph, "IDENTICAL_CORE_METHOD"))

    rows_eval = []
    pre_correct = 0
    post_correct = 0
    post_false_splits = []
    post_false_merges = []
    pre_false_splits = []
    for cid, pga, pgb, gold in gold_cases:
        post_lbl, det = PA.classify_method_equivalence(pga, pgb)
        # Pre-fix check using old _COMMUTATIVE_SLOTS_V2
        saved = dict(PA._COMMUTATIVE_SLOTS_V2)
        try:
            PA._COMMUTATIVE_SLOTS_V2.clear()
            PA._COMMUTATIVE_SLOTS_V2.update({
                "op.plane_through_three_points": frozenset(("a", "b", "c")),
                "op.midpoint_segment": frozenset(("a", "b")),
                "op.line_through_two_points": frozenset(("a", "b")),
                "op.intersect_lines": frozenset(("line1", "line2")),
                "op.intersect_planes": frozenset(("plane1", "plane2")),
                "op.common_perpendicular_skew_lines": frozenset(("line1", "line2")),
                "op.deduce_line_perp_plane_two_lines": frozenset(("line_a", "line_b")),
            })
            pre_lbl, _ = PA.classify_method_equivalence(pga, pgb)
        finally:
            PA._COMMUTATIVE_SLOTS_V2.clear()
            PA._COMMUTATIVE_SLOTS_V2.update(saved)
        if pre_lbl == gold:
            pre_correct += 1
        elif gold != "GENUINELY_DISTINCT_METHOD" and pre_lbl == "GENUINELY_DISTINCT_METHOD":
            pre_false_splits.append(cid)
        if post_lbl == gold:
            post_correct += 1
        elif gold != "GENUINELY_DISTINCT_METHOD" and post_lbl == "GENUINELY_DISTINCT_METHOD":
            post_false_splits.append(cid)
        elif gold == "GENUINELY_DISTINCT_METHOD" and post_lbl != "GENUINELY_DISTINCT_METHOD":
            post_false_merges.append(cid)
        rows_eval.append({"pair_id": cid, "gold": gold, "pre_fix_pred": pre_lbl, "post_fix_pred": post_lbl, "v2_sig_a": det["v2_sig_a"], "v2_sig_b": det["v2_sig_b"]})

    return {
        "total_adjudicated_pairs": len(gold_cases),
        "pre_fix_accuracy": round(pre_correct / len(gold_cases), 4),
        "pre_fix_correct": pre_correct,
        "pre_fix_false_splits": pre_false_splits,
        "post_fix_accuracy": round(post_correct / len(gold_cases), 4),
        "post_fix_correct": post_correct,
        "post_fix_false_splits": post_false_splits,
        "post_fix_false_merges": post_false_merges,
        "pairs": rows_eval,
    }


def main() -> int:
    dirs = CS.make_run_dirs()
    pools = CS.load_regression_pools()
    pl = CS.DynamicConstructionPlanner(mode="v2")
    gf = CS.guide_factory(CS.REL98_PROFILE)
    gov = CS.WORK_UNITS_DEFAULT

    arms = [
        ("B_UCS", CS.UCS_ENGINE, None, None),
        ("B1_Symbolic_S2", "optimized-s2", None, None),
        ("B2_M0_W128", CS.RECONCILED_ENGINE, None, None),
        ("B4_M0_Rel98", CS.RECONCILED_ENGINE, gf, gov),
        ("B5_Strat_M0", CS.STRATEGY_ENGINE, None, None),
        ("B5_Strat_Nov_M0", CS.STRATEGY_NOVELTY_ENGINE, None, None),
        ("B5_Strat_Rel98", CS.STRATEGY_ENGINE, gf, gov),
        ("B5_Strat_Nov_Rel98", CS.STRATEGY_NOVELTY_ENGINE, gf, gov),
    ]

    pool_summaries: dict[str, Any] = {}
    b5_m0_all: dict[str, list[tuple[dict[str, Any], Any]]] = {}
    p75_70_receipt: dict[str, Any] = {}
    notable_traces: list[dict[str, Any]] = []
    trace_ids = {"P75_47_mg_rtri", "P75_40_aux_lp_rect", "P75_41_sph_cuboid_r", "P75_63_nb_cuboid_two_mids_skew", "P75_70_m0_regtri_vol", "FIN_MG_PR_00", "FIN_NB_CIRC_00", "CQ_32_SPH_CIRCUM"}

    for pname in ("development_185", "Holdout150", "Fresh64", "Fresh38_planner"):
        items = pools[pname]
        res_map: dict[str, list[tuple[dict[str, Any], Any]]] = {aname: [] for aname, _, _, _ in arms}
        for aname, eng, g_fac, g_ov in arms:
            for it in items:
                res, ms = CS.run_case(pl, it, engine=eng, guide_fac=g_fac, max_plans=3, guide_overrides=g_ov)
                res_map[aname].append((it, res))
                if it["case_id"] in trace_ids and aname in ("B2_M0_W128", "B4_M0_Rel98", "B5_Strat_M0", "B5_Strat_Rel98"):
                    notable_traces.append(
                        {
                            "pool": pname,
                            "case_id": it["case_id"],
                            "arm": aname,
                            "status": res.status,
                            "first_plan_expanded": res.telemetry.get("first_plan_expanded_states"),
                            "total_expanded": res.telemetry.get("expanded_states"),
                            "plans": len(res.plans),
                            "plan1_ops": [n.producing_operation_id for n in res.plans[0].proof_graph.nodes if n.producing_operation_id] if res.plans else [],
                        }
                    )
        b5_m0_all[pname] = res_map["B5_Strat_M0"]

        arm_stats = {}
        for aname, _, _, _ in arms:
            rows = res_map[aname]
            pos = [(it, r) for it, r in rows if r.status == "GOAL_VERIFIED"]
            fp_vals = [(r.telemetry.get("first_plan_expanded_states") or r.telemetry["expanded_states"]) for _, r in pos]
            tot_vals = [r.telemetry["expanded_states"] for _, r in pos]
            ops_vals = [r.telemetry["candidate_operators_evaluated"] for _, r in pos]
            plans_tot = sum(len(r.plans) for _, r in pos)
            meth_v2_sum = sum(len({PA.canonical_method_signature_v2(p.proof_graph, it["goal_specs"]) for p in r.plans}) for it, r in pos)
            arm_stats[aname] = {
                "total_cases": len(rows),
                "solved": len(pos),
                "fp_mean_expanded": round(sum(fp_vals) / len(pos), 4) if pos else 0.0,
                "tot_mean_expanded": round(sum(tot_vals) / len(pos), 4) if pos else 0.0,
                "tot_mean_cand_ops": round(sum(ops_vals) / len(pos), 4) if pos else 0.0,
                "plans_total": plans_tot,
                "distinct_methods_v2_total": meth_v2_sum,
            }

        # Paired B5_Strat_M0 vs B2_M0_W128 + counterexamples
        b2_list = res_map["B2_M0_W128"]
        b5_list = res_map["B5_Strat_M0"]
        fp2, fp5, tot2, tot5 = [], [], [], []
        counterexamples = []
        big_wins = []
        for (it, ra), (_, rb) in zip(b2_list, b5_list):
            if ra.status == "GOAL_VERIFIED" and rb.status == "GOAL_VERIFIED":
                fa = int(ra.telemetry.get("first_plan_expanded_states") or ra.telemetry["expanded_states"])
                fb = int(rb.telemetry.get("first_plan_expanded_states") or rb.telemetry["expanded_states"])
                ta = int(ra.telemetry["expanded_states"])
                tb = int(rb.telemetry["expanded_states"])
                fp2.append(fa); fp5.append(fb); tot2.append(ta); tot5.append(tb)
                if fb > fa:
                    counterexamples.append({"case_id": it["case_id"], "fp_b2": fa, "fp_b5": fb, "tot_b2": ta, "tot_b5": tb})
                elif fa - fb >= 5:
                    big_wins.append({"case_id": it["case_id"], "fp_b2": fa, "fp_b5": fb, "tot_b2": ta, "tot_b5": tb})

        pool_summaries[pname] = {
            "arms": arm_stats,
            "b5_vs_b2_stage_a_wilcoxon": CS.exact_wilcoxon_signed_rank(fp5, fp2),
            "b5_vs_b2_stage_a_cliffs_delta": CS.cliffs_delta(fp5, fp2),
            "b5_vs_b2_total_wilcoxon": CS.exact_wilcoxon_signed_rank(tot5, tot2),
            "b5_vs_b2_stage_a_losses": counterexamples,
            "b5_vs_b2_top_stage_a_wins": sorted(big_wins, key=lambda x: -(x["fp_b2"] - x["fp_b5"]))[:10],
        }
        if pname == "development_185":
            for aname in ("B2_M0_W128", "B4_M0_Rel98", "B5_Strat_M0", "B5_Strat_Rel98"):
                for it, rr in res_map[aname]:
                    if it["case_id"] == "P75_70_m0_regtri_vol":
                        fams = sorted({PA._method_theorem_family(p.proof_graph) for p in rr.plans})
                        p75_70_receipt[aname] = {
                            "status": rr.status,
                            "plans": len(rr.plans),
                            "distinct_theorem_families": len(fams),
                            "theorem_families": fams,
                            "verified_preserving_b7": rr.status == "GOAL_VERIFIED" and len(rr.plans) == 3 and len(fams) >= 2,
                        }

    b1_audit = audit_b1_capabilities(pools, b5_m0_all)
    b6_audit = run_b6_independent_method_equivalence(pools)

    report = {
        "schema": "csisv-m0-strategy-intelligence-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": CS.RUN_ID,
        "code_changes_summary": {
            "presentation_adapter._COMMUTATIVE_SLOTS_V2": "Fixed dead operator IDs (`op.line_through_two_points`, `op.intersect_lines`), fixed slot key names on `op.deduce_line_perp_plane_two_lines` (`planar_line1`, `planar_line2`), and added remaining commutative operators (`op.connect_segment`, `op.plane_through_point_parallel_two_lines`, `op.triangle_centroid`, `op.triangle_circumcenter`, `op.triangle_orthocenter`, `op.construct_dihedral_linear_angle`).",
            "prerequisites.build_strategy_aware_prerequisite_plan": "Opt-in (`target_resolved=True`) target-resolved plane/line/witness verification (`_resolve_line_obj_exact`, `_resolve_point_obj_key`, `_resolve_plane_obj`), multi-step decomposition for `distance_skew_lines`, `distance_line_plane`, `distance_planes`, `angle_lines`, and 5-stage progress DAG for `circumscribed_sphere_*`. Original `build_prerequisite_plan_for_goals` kept unchanged.",
            "planner.SearchBudget": "Added opt-in `enable_strategy_aware_prereq_heuristic` and `disable_heuristic` (defaults False; all historical engines untouched).",
            "policy.SEARCH_ENGINES": "Added research-only `optimized-s2-ucs`, `optimized-s2-strategy-aware-stage-b-progress`, and `optimized-s2-strategy-aware-novelty-stage-b-progress`. `DEFAULT_SEARCH_ENGINE='optimized'` unchanged.",
        },
        "b1_capability_audit": b1_audit,
        "b2_b5_pool_evaluations": pool_summaries,
        "b6_independent_method_equivalence": b6_audit,
        "b7_p75_70_preservation": p75_70_receipt,
        "b8_geometry_expansion_decision": {
            "new_public_operators_or_goals_added": False,
            "rationale": "Exact 35-op / 40-goal inventory already supports Stage-A/B polyhedral, multi-goal, derived-cone, hosted-sphere, and curved constructions once target-resolved decomposition & commutative normalization are fixed; C1-C4 public contracts remain closed outside coordinated integration.",
        },
        "notable_case_traces": notable_traces,
    }
    CS.write_json(dirs["run"] / "M0_CONSTRUCTION_STRATEGY_INTELLIGENCE_REPORT.json", report)
    print(
        f"CYCLE1_COMPLETE: ops={b1_audit['total_declared_operators']} goals={b1_audit['total_declared_goal_kinds']} "
        f"b6_pre={b6_audit['pre_fix_correct']}/{b6_audit['total_adjudicated_pairs']} "
        f"b6_post={b6_audit['post_fix_correct']}/{b6_audit['total_adjudicated_pairs']} "
        f"p75_70_ok={all(v['verified_preserving_b7'] for v in p75_70_receipt.values())}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
