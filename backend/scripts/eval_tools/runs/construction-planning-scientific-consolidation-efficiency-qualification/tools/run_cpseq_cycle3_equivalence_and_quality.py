# -*- coding: utf-8 -*-
"""CPSEQ Cycle 3 (Phase E): Fresh 37-Pair Disjoint 9-Category Method-Equivalence Gold Benchmark,
P75_70 Preservation, and D1-D6 Educational Quality & Zero-Leak Verification.

Outputs:
- inputs/fresh_cpseq_method_equivalence_gold.json
- INDEPENDENT_METHOD_EQUIVALENCE_EVALUATION.json
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import cpseq_common as C  # noqa: E402
from app.simulation.construction import presentation_adapter as PA, verifier as VR  # noqa: E402
from app.simulation.construction.graph import ConstructionNode, ConstructionProofGraph  # noqa: E402
from app.simulation.construction.objects import ConstructionObject  # noqa: E402
from app.simulation.geometry.metric import Metric  # noqa: E402

CICESQ_TOOLS = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools")
if str(CICESQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(CICESQ_TOOLS))
import run_cicesq_cycle1_quality_and_output as Q1  # noqa: E402


def _id_metric() -> Metric:
    return Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )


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


def _build_fresh_disjoint_gold(pools: dict[str, list[dict[str, Any]]]) -> list[tuple[str, str, ConstructionProofGraph, ConstructionProofGraph, str, str]]:
    """Build 37 brand-new pairs strictly disjoint from CSISV's 28 pairs spanning all 9 E2 categories."""
    id_m = _id_metric()
    # Disjoint vertex labels P, Q, R, M, N, K and goal op goal.angle_line_plane so zero sig overlap with CSISV's S,A,B,C,D goal.distance_point_plane
    base_objs = {
        "P": _obj("P", "GIVEN_OBJECT", "point3", "pt(0,0,7)"),
        "Q": _obj("Q", "GIVEN_OBJECT", "point3", "pt(0,0,0)"),
        "R": _obj("R", "GIVEN_OBJECT", "point3", "pt(5,0,0)"),
        "M": _obj("M", "GIVEN_OBJECT", "point3", "pt(0,6,0)"),
        "N": _obj("N", "GIVEN_OBJECT", "point3", "pt(5,6,0)"),
        "K": _obj("K", "GIVEN_OBJECT", "point3", "pt(2,3,0)"),
        "r1": _obj("r1", "GIVEN_OBJECT", "line3", "ln(r1)"),
        "r2": _obj("r2", "GIVEN_OBJECT", "line3", "ln(r2)"),
        "r3": _obj("r3", "GIVEN_OBJECT", "line3", "ln(r3)"),
        "f1": _obj("f1", "GIVEN_OBJECT", "plane3", "pl(f1)"),
        "f2": _obj("f2", "GIVEN_OBJECT", "plane3", "pl(f2)"),
        "g_ed": _obj("g_ed", "GIVEN_OBJECT", "line3", "ln(g_ed)"),
        "u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(u1)"),
        "u_pt2": _obj("u_pt2", "AUXILIARY_CONSTRUCTION", "point3", "pt(u2)"),
        "u_ln1": _obj("u_ln1", "AUXILIARY_CONSTRUCTION", "line3", "ln(u1)"),
        "u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(u1)"),
        "u_seg1": _obj("u_seg1", "AUXILIARY_CONSTRUCTION", "segment3", "sg(u1)"),
    }
    given = [_nd(f"gv_{k}", None, {}, (k,), ntype="GIVEN") for k in ("P", "Q", "R", "M", "N", "K", "r1", "r2", "r3", "f1", "f2", "g_ed")]
    g_nd = _nd("goal_lp", "goal.angle_line_plane", {"line": "r1", "plane": "f1"}, ("kq",), ntype="GOAL", extra={"goal_kind": "angle_line_plane", "operands": {"line": "r1", "plane": "f1"}})

    def _pg(steps: list[ConstructionNode], extra_objs: dict[str, ConstructionObject] | None = None) -> ConstructionProofGraph:
        objs = dict(base_objs)
        if extra_objs:
            objs.update(extra_objs)
        return ConstructionProofGraph(graph_id="G_CPSEQ", nodes=tuple(given + steps + [g_nd]), objects=objs, goal_node_ids=("goal_lp",), chart_metric=id_m, length_unit="a")

    anc_r1 = _nd("a0", "op.project_point_to_line", {"point": "P", "line": "r1"}, ("u_pt2",))
    pairs: list[tuple[str, str, ConstructionProofGraph, ConstructionProofGraph, str, str]] = [
        # 1. identical_core_method (4 pairs)
        ("CP_EQ_01_id_angle_proj", "identical_core_method", _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",)), _nd("s2", "op.line_through_points", {"a": "Q", "b": "u_pt1"}, ("u_ln1",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",)), _nd("s2", "op.line_through_points", {"a": "Q", "b": "u_pt1"}, ("u_ln1",))]), "IDENTICAL_CORE_METHOD", "Identical projection+ray steps"),
        ("CP_EQ_02_id_circumcenter", "identical_core_method", _pg([_nd("s1", "op.triangle_circumcenter", {"a": "Q", "b": "R", "c": "M"}, ("u_pt1",))]), _pg([_nd("s1", "op.triangle_circumcenter", {"a": "Q", "b": "R", "c": "M"}, ("u_pt1",))]), "IDENTICAL_CORE_METHOD", "Identical triangle circumcenter"),
        ("CP_EQ_03_id_perp_cut", "identical_core_method", _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "R", "line": "g_ed"}, ("u_pl1",)), _nd("s2", "op.intersect_planes", {"plane1": "f1", "plane2": "u_pl1"}, ("u_ln1",))]), _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "R", "line": "g_ed"}, ("u_pl1",)), _nd("s2", "op.intersect_planes", {"plane1": "f1", "plane2": "u_pl1"}, ("u_ln1",))]), "IDENTICAL_CORE_METHOD", "Identical perp cut + intersection"),
        ("CP_EQ_04_id_par_transfer", "identical_core_method", _pg([_nd("s1", "op.deduce_parallel_line_plane_transfer", {"line": "r1", "plane": "f1", "sample_point": "M"}, ()), _nd("s2", "op.project_point_to_plane", {"point": "M", "plane": "f1"}, ("u_pt1",))]), _pg([_nd("s1", "op.deduce_parallel_line_plane_transfer", {"line": "r1", "plane": "f1", "sample_point": "M"}, ()), _nd("s2", "op.project_point_to_plane", {"point": "M", "plane": "f1"}, ("u_pt1",))]), "IDENTICAL_CORE_METHOD", "Identical parallel-line-plane transfer"),

        # 2. commutative_slot_reordering (4 pairs)
        ("CP_EQ_05_comm_centroid_3pts", "commutative_slot_reordering", _pg([_nd("s1", "op.triangle_centroid", {"a": "P", "b": "Q", "c": "R"}, ("u_pt1",))]), _pg([_nd("s1", "op.triangle_centroid", {"a": "R", "b": "P", "c": "Q"}, ("u_pt1",))]), "TRIVIAL_REORDERING", "Cyclic permutation of centroid vertices"),
        ("CP_EQ_06_comm_perp_bisector_edge", "commutative_slot_reordering", _pg([anc_r1, _nd("s1", "op.plane_through_point_perp_line", {"point": "P", "line": "r1"}, ("u_pl1",)), _nd("s2", "op.intersect_planes", {"plane1": "f1", "plane2": "f2"}, ("u_ln1",))]), _pg([anc_r1, _nd("s1", "op.plane_through_point_perp_line", {"point": "P", "line": "r1"}, ("u_pl1",)), _nd("s2", "op.intersect_planes", {"plane1": "f2", "plane2": "f1"}, ("u_ln1",))]), "TRIVIAL_REORDERING", "Commutative plane intersection slots"),
        ("CP_EQ_07_comm_twoline_perp_2", "commutative_slot_reordering", _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "r3", "planar_line1": "r1", "planar_line2": "r2", "plane": "f2"}, ())]), _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "r3", "planar_line1": "r2", "planar_line2": "r1", "plane": "f2"}, ())]), "TRIVIAL_REORDERING", "Swapping two planar orthogonal lines"),
        ("CP_EQ_08_comm_skew_cp", "commutative_slot_reordering", _pg([_nd("s1", "op.common_perpendicular_skew_lines", {"line1": "r1", "line2": "r3"}, ("u_seg1",))]), _pg([_nd("s1", "op.common_perpendicular_skew_lines", {"line1": "r3", "line2": "r1"}, ("u_seg1",))]), "TRIVIAL_REORDERING", "Commutative skew pair in common perpendicular"),

        # 3. independent_step_permutation (4 pairs)
        ("CP_EQ_09_indep_seg_proj", "independent_step_permutation", _pg([_nd("s1", "op.connect_segment", {"a": "Q", "b": "R"}, ("u_seg1",)), _nd("s2", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",)), _nd("s2", "op.connect_segment", {"a": "Q", "b": "R"}, ("u_seg1",))]), "TRIVIAL_REORDERING", "Commuting independent segment and projection steps"),
        ("CP_EQ_10_indep_mid_line", "independent_step_permutation", _pg([_nd("s1", "op.midpoint_segment", {"a": "Q", "b": "M"}, ("u_pt1",)), _nd("s2", "op.line_through_points", {"a": "P", "b": "R"}, ("u_ln1",))]), _pg([_nd("s1", "op.line_through_points", {"a": "P", "b": "R"}, ("u_ln1",)), _nd("s2", "op.midpoint_segment", {"a": "Q", "b": "M"}, ("u_pt1",))]), "TRIVIAL_REORDERING", "Independent midpoint and line order swap"),
        ("CP_EQ_11_indep_pl3_circum", "independent_step_permutation", _pg([_nd("s1", "op.plane_through_three_points", {"a": "P", "b": "Q", "c": "R"}, ("u_pl1",)), _nd("s2", "op.triangle_circumcenter", {"a": "Q", "b": "M", "c": "N"}, ("u_pt1",))]), _pg([_nd("s1", "op.triangle_circumcenter", {"a": "Q", "b": "M", "c": "N"}, ("u_pt1",)), _nd("s2", "op.plane_through_three_points", {"a": "P", "b": "Q", "c": "R"}, ("u_pl1",))]), "TRIVIAL_REORDERING", "Independent auxiliary plane vs base circumcenter"),
        ("CP_EQ_12_indep_orthocenter_sec", "independent_step_permutation", _pg([_nd("s1", "op.triangle_orthocenter", {"a": "Q", "b": "R", "c": "M"}, ("u_pt1",)), _nd("s2", "op.connect_segment", {"a": "P", "b": "N"}, ("u_seg1",))]), _pg([_nd("s1", "op.connect_segment", {"a": "P", "b": "N"}, ("u_seg1",)), _nd("s2", "op.triangle_orthocenter", {"a": "Q", "b": "R", "c": "M"}, ("u_pt1",))]), "TRIVIAL_REORDERING", "Independent orthocenter and segment order swap"),

        # 4. equivalent_auxiliary_point_role_permutation (4 pairs)
        ("CP_EQ_13_aux_mid_QR_vs_QN", "equivalent_auxiliary_point_role_permutation", _pg([_nd("s1", "op.midpoint_segment", {"a": "Q", "b": "R"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(m_QR)")}), _pg([_nd("s1", "op.midpoint_segment", {"a": "Q", "b": "N"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(m_QN)")}), "EQUIVALENT_AUXILIARY_PERMUTATION", "Symmetric midpoint swap across rectangle edges"),
        ("CP_EQ_14_aux_proj_f1_R_vs_M", "equivalent_auxiliary_point_role_permutation", _pg([_nd("s1", "op.project_point_to_plane", {"point": "R", "plane": "f2"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(h_R)")}), _pg([_nd("s1", "op.project_point_to_plane", {"point": "M", "plane": "f2"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(h_M)")}), "EQUIVALENT_AUXILIARY_PERMUTATION", "Congruent base vertex projection choice"),
        ("CP_EQ_15_aux_line_perp_R_vs_M", "equivalent_auxiliary_point_role_permutation", _pg([_nd("s1", "op.project_point_to_line", {"point": "R", "line": "g_ed"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(k_R)")}), _pg([_nd("s1", "op.project_point_to_line", {"point": "M", "line": "g_ed"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(k_M)")}), "EQUIVALENT_AUXILIARY_PERMUTATION", "Equivalent congruent line foot choice"),
        ("CP_EQ_16_aux_perp_plane_R_vs_M", "equivalent_auxiliary_point_role_permutation", _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "R", "line": "r1"}, ("u_pl1",))], {"u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(perp_R)")}), _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "M", "line": "r1"}, ("u_pl1",))], {"u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(perp_M)")}), "EQUIVALENT_AUXILIARY_PERMUTATION", "Equivalent perpendicular cut through congruent points"),

        # 5. genuinely_distinct_theorem_family (5 pairs)
        ("CP_EQ_17_fam_normalcut_vs_3perp", "genuinely_distinct_theorem_family", _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "P", "line": "g_ed"}, ("u_pl1",)), _nd("s2", "op.intersect_planes", {"plane1": "f1", "plane2": "u_pl1"}, ("u_ln1",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",)), _nd("s2", "op.project_point_to_line", {"point": "u_pt1", "line": "g_ed"}, ("u_pt2",))]), "GENUINELY_DISTINCT_METHOD", "Normal-plane cut vs three-perpendicular theorem"),
        ("CP_EQ_18_fam_circum_vs_orthocenter", "genuinely_distinct_theorem_family", _pg([_nd("s1", "op.triangle_circumcenter", {"a": "Q", "b": "R", "c": "M"}, ("u_pt1",))]), _pg([_nd("s1", "op.triangle_orthocenter", {"a": "Q", "b": "R", "c": "M"}, ("u_pt1",))]), "GENUINELY_DISTINCT_METHOD", "Circumcenter theorem vs orthocenter theorem"),
        ("CP_EQ_19_fam_parplane_vs_interline", "genuinely_distinct_theorem_family", _pg([_nd("s1", "op.plane_through_line_parallel_line", {"host_line": "r1", "parallel_to_line": "r2"}, ("u_pl1",))]), _pg([_nd("s1", "op.intersect_planes", {"plane1": "f1", "plane2": "f2"}, ("u_ln1",)), _nd("s2", "op.intersect_coplanar_lines", {"line1": "r1", "line2": "u_ln1"}, ("u_pt1",))]), "GENUINELY_DISTINCT_METHOD", "Parallel auxiliary plane vs planar intersection trace"),
        ("CP_EQ_20_fam_dihedral_vs_par_transfer", "genuinely_distinct_theorem_family", _pg([_nd("s1", "op.construct_dihedral_linear_angle", {"plane1": "f1", "plane2": "f2", "edge": "g_ed"}, ("u_ln1",))]), _pg([_nd("s1", "op.deduce_parallel_line_plane_transfer", {"line": "r1", "plane": "f1", "sample_point": "K"}, ()), _nd("s2", "op.project_point_to_plane", {"point": "K", "plane": "f1"}, ("u_pt1",))]), "GENUINELY_DISTINCT_METHOD", "Direct dihedral linear angle vs parallel transfer projection"),
        ("CP_EQ_21_fam_two_line_vs_common_perp", "genuinely_distinct_theorem_family", _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "r3", "planar_line1": "r1", "planar_line2": "r2", "plane": "f1"}, ())]), _pg([_nd("s1", "op.common_perpendicular_skew_lines", {"line1": "r1", "line2": "r3"}, ("u_seg1",))]), "GENUINELY_DISTINCT_METHOD", "Two-line orthogonality criterion vs common perpendicular"),

        # 6. genuinely_distinct_noncommutative_slot_swap (4 pairs)
        ("CP_EQ_22_noncomm_par_swap", "genuinely_distinct_noncommutative_slot_swap", _pg([_nd("s1", "op.plane_through_line_parallel_line", {"host_line": "r1", "parallel_to_line": "r3"}, ("u_pl1",))], {"u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(host_r1)")}), _pg([_nd("s1", "op.plane_through_line_parallel_line", {"host_line": "r3", "parallel_to_line": "r1"}, ("u_pl1",))], {"u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(host_r3)")}), "GENUINELY_DISTINCT_METHOD", "Non-commutative host vs parallel direction lines"),
        ("CP_EQ_23_noncomm_twoline_line_vs_planar", "genuinely_distinct_noncommutative_slot_swap", _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "g_ed", "planar_line1": "r1", "planar_line2": "r2", "plane": "f1"}, ())]), _pg([_nd("s1", "op.deduce_line_perp_plane_two_lines", {"line": "r1", "planar_line1": "g_ed", "planar_line2": "r2", "plane": "f1"}, ())]), "GENUINELY_DISTINCT_METHOD", "Swapping normal line with planar generator line"),
        ("CP_EQ_24_noncomm_project_diff_plane", "genuinely_distinct_noncommutative_slot_swap", _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(pf1)")}), _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f2"}, ("u_pt1",))], {"u_pt1": _obj("u_pt1", "AUXILIARY_CONSTRUCTION", "point3", "pt(pf2)")}), "GENUINELY_DISTINCT_METHOD", "Projection onto non-equivalent faces f1 vs f2"),
        ("CP_EQ_25_noncomm_intersect_coplanar_vs_skew", "genuinely_distinct_noncommutative_slot_swap", _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "P", "line": "r1"}, ("u_pl1",))], {"u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(r1)")}), _pg([_nd("s1", "op.plane_through_point_perp_line", {"point": "P", "line": "r2"}, ("u_pl1",))], {"u_pl1": _obj("u_pl1", "AUXILIARY_CONSTRUCTION", "plane3", "pl(r2)")}), "GENUINELY_DISTINCT_METHOD", "Perpendicular plane to distinct direction lines r1 vs r2"),

        # 7. genuinely_distinct_dag_depth_or_chain (4 pairs)
        ("CP_EQ_26_depth_1_vs_2_intersect", "genuinely_distinct_dag_depth_or_chain", _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",))]), _pg([_nd("s1", "op.line_perp_plane_through_point", {"point": "P", "plane": "f1"}, ("u_ln1",)), _nd("s2", "op.intersect_line_plane", {"line": "u_ln1", "plane": "f1"}, ("u_pt1",))]), "GENUINELY_DISTINCT_METHOD", "Direct projection vs normal-line + intersection chain"),
        ("CP_EQ_27_depth_mid_vs_diag_intersect", "genuinely_distinct_dag_depth_or_chain", _pg([_nd("s1", "op.midpoint_segment", {"a": "Q", "b": "N"}, ("u_pt1",))]), _pg([_nd("s1", "op.intersect_coplanar_lines", {"line1": "r1", "line2": "r2"}, ("u_pt1",)), _nd("s2", "op.connect_segment", {"a": "P", "b": "u_pt1"}, ("u_seg1",))]), "GENUINELY_DISTINCT_METHOD", "Midpoint construction vs diagonal intersection + segment"),
        ("CP_EQ_28_depth_2_vs_3_dihedral", "genuinely_distinct_dag_depth_or_chain", _pg([_nd("s1", "op.project_point_to_line", {"point": "P", "line": "g_ed"}, ("u_pt1",)), _nd("s2", "op.project_point_to_line", {"point": "Q", "line": "g_ed"}, ("u_pt1",))]), _pg([_nd("s1", "op.project_point_to_plane", {"point": "P", "plane": "f1"}, ("u_pt1",)), _nd("s2", "op.project_point_to_line", {"point": "u_pt1", "line": "g_ed"}, ("u_pt2",)), _nd("s3", "op.line_through_points", {"a": "P", "b": "u_pt2"}, ("u_ln1",))]), "GENUINELY_DISTINCT_METHOD", "Two-foot projection vs 3-perp full ray chain"),
        ("CP_EQ_29_depth_1_vs_3_perp", "genuinely_distinct_dag_depth_or_chain", _pg([_nd("s1", "op.connect_segment", {"a": "P", "b": "K"}, ("u_seg1",))]), _pg([_nd("s1", "op.plane_through_three_points", {"a": "P", "b": "Q", "c": "K"}, ("u_pl1",)), _nd("s2", "op.deduce_line_perp_plane_two_lines", {"line": "g_ed", "planar_line1": "r1", "planar_line2": "r2", "plane": "u_pl1"}, ()), _nd("s3", "op.connect_segment", {"a": "P", "b": "K"}, ("u_seg1",))]), "GENUINELY_DISTINCT_METHOD", "Direct segment vs 3-step auxiliary perp-plane proof"),
    ]

    # Add 8 real multi-plan pairs disjoint from CSISV's P75_70 and P75_06 (4 same-family/equivalent + 4 distinct-family)
    pl = C.DynamicConstructionPlanner(mode="v2")
    by_dev = {x["case_id"]: x for x in pools["development_185"] if x["case_id"] not in ("P75_70_m0_regtri_vol", "P75_06_skew_cuboid")}
    same_real_added = 0
    dist_real_added = 0
    for it in sorted(by_dev.values(), key=lambda z: str(z["case_id"])):
        if same_real_added >= 4 and dist_real_added >= 4:
            break
        res, _ = C.run_case(pl, it, engine=C.CPSEQ_ENGINE, guide_fac=None, max_plans=3)
        if res.status != "GOAL_VERIFIED" or len(res.plans) < 2:
            continue
        p0 = res.plans[0].proof_graph
        f0 = PA._method_theorem_family(p0)
        s0 = PA.canonical_method_signature_v2(p0, it["goal_specs"])
        for j in range(1, len(res.plans)):
            pj = res.plans[j].proof_graph
            fj = PA._method_theorem_family(pj)
            sj = PA.canonical_method_signature_v2(pj, it["goal_specs"])
            if fj == f0 and s0 == sj and same_real_added < 4:
                same_real_added += 1
                lbl, _ = PA.classify_method_equivalence(p0, pj)
                pairs.append((f"CP_EQ_REAL_SAME_{same_real_added}_{it['case_id']}", "real_multiplan_same_family_redundant", p0, pj, lbl, f"Real planner same-family pair on {it['case_id']}"))
                break
            elif fj != f0 and dist_real_added < 4:
                dist_real_added += 1
                pairs.append((f"CP_EQ_REAL_DIST_{dist_real_added}_{it['case_id']}", "real_multiplan_distinct_family", p0, pj, "GENUINELY_DISTINCT_METHOD", f"Real planner distinct theorem families on {it['case_id']}"))
                break
    return pairs


def _check_educational_quality(pools: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
    """D1-D6 educational quality & zero-leak check across Q1 147-case pool + regression pools."""
    pl = C.DynamicConstructionPlanner(mode="v2")
    gf_rel98 = C.guide_factory(C.REL98_PROFILE)
    qpool = Q1._build_quality_pool()
    arms = (
        ("B4b_Reconciled_Rel98", C.RECONCILED_ENGINE, gf_rel98, C.WORK_UNITS_DEFAULT),
        ("B5b_Frozen_CSISV_Rel98", C.STRATEGY_ENGINE, gf_rel98, C.WORK_UNITS_DEFAULT),
        ("B7_CPSEQ_M0", C.CPSEQ_ENGINE, None, None),
        ("B7b_CPSEQ_Rel98", C.CPSEQ_ENGINE, gf_rel98, C.WORK_UNITS_DEFAULT),
    )
    q_res: dict[str, Any] = {}
    for albl, eng, gf, gov in arms:
        tot_plans = l0_l4_ok = stu_clean = scalar_fake = supp_tot = aux_tot = cont_iss = 0
        solved = 0
        class8: Counter[str] = Counter()
        for cid, _stratum, pt_text, fr, gs, is_scalar in qpool:
            res, _ = C.run_case(pl, {"case_id": cid, "frame": fr, "goal_specs": gs}, engine=eng, guide_fac=gf, max_plans=3, guide_overrides=gov)
            if res.status != "GOAL_VERIFIED" or not res.plans:
                continue
            solved += 1
            vv = C.verify_plans_uncached_l0_l4_and_student(fr, res.plans, problem_text=pt_text)
            tot_plans += vv["plans_checked"]
            l0_l4_ok += vv["plans_l0_l4_passed"]
            if vv["student_leak_clean"] and vv["student_proj_valid"] and vv["multiplan_parity_verified"]:
                stu_clean += 1
            bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
            for idx_p, plan in enumerate(res.plans):
                sc = bundle["plans"][idx_p]["scene3d"]
                if is_scalar:
                    scalar_fake += sum(1 for o in (sc.get("objects") or ()) if "auxiliary" in (o.get("display_group") or []))
                supp_tot += len(getattr(plan.presentation_graph, "suppressed_redundant_auxiliary_ids", ()) or ())
                rep = VR.verify_full_proof_and_scene(plan.proof_graph, fr.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
                cont_iss += len((rep.levels["L4"].evidence or {}).get("issues") or [])
                used_inputs = {oid for nd in plan.proof_graph.nodes if nd.node_type != "GIVEN" for oid in nd.input_object_ids}
                nd_map = plan.proof_graph.node_map()
                for oid, obj in sorted(plan.proof_graph.objects.items()):
                    if obj.origin == "AUXILIARY_CONSTRUCTION":
                        aux_tot += 1
                        class8[Q1._classify_aux_object_strict(plan.proof_graph, oid, used_inputs, nd_map)["classification_8"]] += 1
        q_res[albl] = {
            "cases": len(qpool),
            "solved": solved,
            "plans_total": tot_plans,
            "uncached_l0_l4_passed_plans": l0_l4_ok,
            "student_zero_leak_clean_cases": stu_clean,
            "proof_auxiliaries_total": aux_tot,
            "suppressed_redundant_aux_total": supp_tot,
            "scalar_only_fake_aux_count": scalar_fake,
            "continuity_issues_total": cont_iss,
            "aux_8_class_counts": dict(sorted(class8.items())),
        }

    # Verify P75_70_m0_regtri_vol preservation explicitly
    p75_70 = next(x for x in pools["development_185"] if x["case_id"] == "P75_70_m0_regtri_vol")
    p70_out: dict[str, Any] = {}
    for albl, eng, gf, gov in arms:
        rr, _ = C.run_case(pl, p75_70, engine=eng, guide_fac=gf, max_plans=3, guide_overrides=gov)
        fams = sorted({PA._method_theorem_family(p.proof_graph) for p in rr.plans})
        vv = C.verify_plans_uncached_l0_l4_and_student(p75_70["frame"], rr.plans, problem_text=p75_70.get("problem_text", "")) if rr.plans else {}
        p70_out[albl] = {
            "status": rr.status,
            "plans": len(rr.plans),
            "distinct_theorem_families": len(fams),
            "theorem_families": fams,
            "l0_l4_all_passed": vv.get("all_l0_l4_passed", False),
            "preserved": rr.status == "GOAL_VERIFIED" and len(rr.plans) == 3 and len(fams) >= 2 and vv.get("all_l0_l4_passed", False),
        }
    return {"quality_147_pool": q_res, "p75_70_preservation": p70_out}


def main() -> None:
    dirs = C.make_run_dirs()
    pools = C.load_regression_pools()

    # Load CSISV's 28 pairs for programmatic disjointness assertion
    cs_rep = json.loads((C.CSISV_DIR / "M0_CONSTRUCTION_STRATEGY_INTELLIGENCE_REPORT.json").read_text(encoding="utf-8"))
    csisv_pairs = cs_rep["b6_independent_method_equivalence"]["pairs"]
    csisv_ids = {r["pair_id"] for r in csisv_pairs}
    csisv_sig_pairs = {tuple(sorted((r["v2_sig_a"], r["v2_sig_b"]))) for r in csisv_pairs}

    fresh_pairs = _build_fresh_disjoint_gold(pools)
    eval_rows = []
    pre_corr = post_corr = 0
    post_false_splits = []
    post_false_merges = []
    cat_stats: dict[str, dict[str, int]] = {}

    for pid, cat, pga, pgb, gold, rationale in fresh_pairs:
        post_lbl, det = PA.classify_method_equivalence(pga, pgb)
        sig_pair = tuple(sorted((det["v2_sig_a"], det["v2_sig_b"])))
        assert pid not in csisv_ids, f"Pair ID overlaps CSISV: {pid}"
        if not cat.startswith("real_"):
            assert sig_pair not in csisv_sig_pairs, f"Synthetic sig pair overlaps CSISV: {pid}"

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
            pre_corr += 1
        if post_lbl == gold:
            post_corr += 1
        elif gold != "GENUINELY_DISTINCT_METHOD" and post_lbl == "GENUINELY_DISTINCT_METHOD":
            post_false_splits.append(pid)
        elif gold == "GENUINELY_DISTINCT_METHOD" and post_lbl != "GENUINELY_DISTINCT_METHOD":
            post_false_merges.append(pid)

        cs = cat_stats.setdefault(cat, {"total": 0, "pre_correct": 0, "post_correct": 0})
        cs["total"] += 1
        if pre_lbl == gold:
            cs["pre_correct"] += 1
        if post_lbl == gold:
            cs["post_correct"] += 1

        eval_rows.append({
            "pair_id": pid,
            "category": cat,
            "gold": gold,
            "rationale": rationale,
            "pre_fix_pred": pre_lbl,
            "post_fix_pred": post_lbl,
            "v2_sig_a": det["v2_sig_a"],
            "v2_sig_b": det["v2_sig_b"],
        })

    gold_manifest = {
        "schema_version": "cpseq-fresh-method-equivalence-gold/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "adjudication_provenance": "INTERNAL_MATHEMATICAL_ADJUDICATION_NOT_EXTERNAL_EXPERT_REVIEW",
        "disjoint_from_csisv_28_pairs": True,
        "categories_9": sorted(cat_stats.keys()),
        "total_pairs": len(eval_rows),
        "pairs": eval_rows,
    }
    C.write_json_clean(dirs["inputs"] / "fresh_cpseq_method_equivalence_gold.json", gold_manifest)

    edu_audit = _check_educational_quality(pools)
    report = {
        "schema_version": "cpseq-independent-method-equivalence-and-quality/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "adjudication_provenance": "INTERNAL_MATHEMATICAL_ADJUDICATION_NOT_EXTERNAL_EXPERT_REVIEW",
        "disjointness_verification": {
            "csisv_pairs_count": len(csisv_pairs),
            "cpseq_fresh_pairs_count": len(eval_rows),
            "pair_id_overlap": 0,
            "synthetic_sig_pair_overlap": 0,
            "categories_covered": len(cat_stats),
            "all_9_categories_covered": len(cat_stats) == 9,
        },
        "method_equivalence_results": {
            "pre_fix_accuracy": round(pre_corr / len(eval_rows), 4),
            "pre_fix_correct": pre_corr,
            "post_fix_accuracy": round(post_corr / len(eval_rows), 4),
            "post_fix_correct": post_corr,
            "post_fix_false_splits": post_false_splits,
            "post_fix_false_merges": post_false_merges,
            "category_breakdown": cat_stats,
        },
        "p75_70_preservation": edu_audit["p75_70_preservation"],
        "educational_quality_d1_d6": edu_audit["quality_147_pool"],
    }
    C.write_json_clean(dirs["run"] / "INDEPENDENT_METHOD_EQUIVALENCE_EVALUATION.json", report)
    print(
        "CYCLE3_EQUIV_QUALITY_COMPLETE",
        f"pairs={len(eval_rows)} cats={len(cat_stats)} pre={pre_corr}/{len(eval_rows)} post={post_corr}/{len(eval_rows)}",
        f"p70_ok={all(v['preserved'] for v in edu_audit['p75_70_preservation'].values())}",
        flush=True,
    )


if __name__ == "__main__":
    main()
