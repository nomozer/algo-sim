# -*- coding: utf-8 -*-
"""Cycle 3 vertical slices tests (H1, H3, H2, H4/H5 + V1 86-dim pin + independent mathematical cross-checks)."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path

from app.ai.local_geometry_parser import LOCAL_PARSE_COMPLETE, parse_geometry_problem_locally
from app.ai.slm_verified_normalizer import normalize_for_slm_grounding
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.objects import CurvedSolidWitness, SphereWitness
from app.simulation.construction.operators import GoalSpec, OPERATOR_SPECS, SUPPORTED_GOAL_KINDS, verify_operator_contract_compliance
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.policy import (
    DEFAULT_MODEL2_POLICY_PATH,
    DEFAULT_MODEL2_POLICY_SHA256,
    FEATURE_DIM,
    OPTIMIZED_S2_SEARCH_FLAGS,
    PolicyGuide,
    V1_GOAL_COUNT,
    V1_OPERATOR_COUNT,
    load_policy_artifact,
    operator_contract_hash,
)
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d
from app.simulation.construction.state import InitialGeometryFrame, build_initial_frame
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M
from app.simulation.geometry import section as S

REPO_ROOT = Path(__file__).resolve().parents[3]
LFA_PATH = REPO_ROOT / "tests/fixtures/geometry/integration/local-first-cutover-completion/LOCAL_FIRST_ACCEPTANCE_MANIFEST.json"
_EYE = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
_EYE_STR = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))


def _make_sphere_plane_frame(
    *,
    cid: str,
    center: E.Vec3,
    radius_sq: Fraction,
    pl_pts: tuple[E.Vec3, E.Vec3, E.Vec3],
    extra_pts: dict[str, E.Vec3] | None = None,
    chart_metric: M.Metric = _EYE,
) -> InitialGeometryFrame:
    pts = {"A": pl_pts[0], "B": pl_pts[1], "C": pl_pts[2], **(extra_pts or {})}
    pls = {"pl_cut": E.Plane3.through(*pl_pts)}
    strs = tuple(tuple(str(x) for x in row) for row in chart_metric.g)
    return InitialGeometryFrame(
        case_id=cid,
        problem_text=f"Sphere plane test {cid}",
        length_unit="a",
        chart_metric=chart_metric,
        chart_metric_strs=strs,
        points=pts,
        lines={},
        segments={},
        planes=pls,
        polyhedron=None,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
        spheres={"sph_0": SphereWitness(center=center, radius_sq=radius_sq, rim_point=E.Vec3(center.x, center.y, center.z))},
    )


def _make_curved_frame(cid: str, cs: CurvedSolidWitness, pl_pts: tuple[E.Vec3, E.Vec3, E.Vec3]) -> InitialGeometryFrame:
    pts = {"A": pl_pts[0], "B": pl_pts[1], "C": pl_pts[2]}
    pls = {"pl_cut": E.Plane3.through(*pl_pts)}
    return InitialGeometryFrame(
        case_id=cid,
        problem_text=f"Curved section test {cid}",
        length_unit="a",
        chart_metric=_EYE,
        chart_metric_strs=_EYE_STR,
        points=pts,
        lines={},
        segments={},
        planes=pls,
        polyhedron=None,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
        curved_solids={"cs_0": cs},
    )


def test_cycle3_contract_compliance_and_v5_policy_domain_pin() -> None:
    comp = verify_operator_contract_compliance()
    assert comp["compliant"] is True, comp["invalid_contracts"]
    assert comp["operator_count"] == 33
    assert len(SUPPORTED_GOAL_KINDS) == 30
    assert V1_OPERATOR_COUNT == 29
    assert V1_GOAL_COUNT == 20
    assert FEATURE_DIM == 86
    assert operator_contract_hash() == "a6dd514b48a50638"

    art = load_policy_artifact(REPO_ROOT / "backend" / DEFAULT_MODEL2_POLICY_PATH, expected_sha256=DEFAULT_MODEL2_POLICY_SHA256)
    guide = PolicyGuide(policy=art, beta=0.5)
    # Out-of-V1 candidate must cleanly fall back without crashing
    fr = _make_sphere_plane_frame(
        cid="H1_PIN",
        center=E.Point3.of(0, 0, 5),
        radius_sq=Fraction(25),
        pl_pts=(E.Point3.of(0, 0, 2), E.Point3.of(1, 0, 2), E.Point3.of(0, 1, 2)),
    )
    pl = DynamicConstructionPlanner(mode="v2")
    res = pl.plan(
        frame=fr,
        goal_specs=(GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),),
        budget=SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS),
        policy_guide=guide,
    )
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
    assert res.best_plan.answer == "4a"
    assert guide.skip_reasons.get("out_of_v1_action_domain", 0) >= 1


def test_h1_sphere_plane_secant_great_circle_tangency_disjoint_and_oblique() -> None:
    pl = DynamicConstructionPlanner(mode="v2")
    b = SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS)

    # 1. Secant circle: R=5, d=3 -> r = sqrt(25 - 9) = 4a, area = 16πa², circ = 8πa
    fr_sec = _make_sphere_plane_frame(
        cid="H1_SEC",
        center=E.Point3.of(0, 0, 5),
        radius_sq=Fraction(25),
        pl_pts=(E.Point3.of(0, 0, 2), E.Point3.of(1, 0, 2), E.Point3.of(0, 1, 2)),
    )
    for gk, exp in (
        ("sphere_plane_section_radius", "4a"),
        ("sphere_plane_section_area", "16πa²"),
        ("sphere_plane_section_circumference", "8πa"),
    ):
        res = pl.plan(frame=fr_sec, goal_specs=(GoalSpec(gk, {"sphere": "sph_0", "plane": "pl_cut"}, "a"),), budget=b)
        assert res.status == "GOAL_VERIFIED" and res.best_plan is not None
        assert res.best_plan.answer == exp
        sc = compile_proof_graph_to_scene3d(fr_sec, res.best_plan.proof_graph, res.best_plan.presentation_graph)
        rep = verify_full_proof_and_scene(res.best_plan.proof_graph, fr_sec.chart_metric, scene3d=sc, strict_node_replay=True)
        assert rep.passed, rep.failure_detail

    # 2. Great circle (d == 0) with existing center point on plane reused (zero duplicate)
    fr_gc = _make_sphere_plane_frame(
        cid="H1_GC",
        center=E.Point3.of(0, 0, 0),
        radius_sq=Fraction(9),
        pl_pts=(E.Point3.of(1, 0, 0), E.Point3.of(0, 1, 0), E.Point3.of(1, 1, 0)),
        extra_pts={"O_ctr": E.Point3.of(0, 0, 0)},
    )
    res_gc = pl.plan(frame=fr_gc, goal_specs=(GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert res_gc.status == "GOAL_VERIFIED" and res_gc.best_plan.answer == "3a"
    assert len([o for o in res_gc.best_plan.proof_graph.objects.values() if o.object_kind == "point3" and o.exact_value == E.Point3.of(0, 0, 0)]) == 1

    # 3. Tangency (d == R): d=3, R=3 -> foot T_tan = (0,0,3)
    fr_tan = _make_sphere_plane_frame(
        cid="H1_TAN",
        center=E.Point3.of(0, 0, 3),
        radius_sq=Fraction(9),
        pl_pts=(E.Point3.of(1, 0, 0), E.Point3.of(0, 1, 0), E.Point3.of(1, 1, 0)),
    )
    res_tan = pl.plan(frame=fr_tan, goal_specs=(GoalSpec("sphere_plane_tangent_point", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert res_tan.status == "GOAL_VERIFIED"
    assert verify_full_proof_and_scene(res_tan.best_plan.proof_graph, fr_tan.chart_metric, strict_node_replay=True).passed

    # 4. Disjoint refusal (d=6 > R=5)
    fr_dis = _make_sphere_plane_frame(
        cid="H1_DIS",
        center=E.Point3.of(0, 0, 6),
        radius_sq=Fraction(25),
        pl_pts=(E.Point3.of(1, 0, 0), E.Point3.of(0, 1, 0), E.Point3.of(1, 1, 0)),
    )
    res_dis = pl.plan(frame=fr_dis, goal_specs=(GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert res_dis.status == "DEGENERATE_CONSTRUCTION"
    assert res_dis.failure_code == "DEGENERATE_DISJOINT_NO_INTERSECTION"

    # 5. Oblique Gram metric (scale e3 by sqrt(4) -> G = diag(1, 1, 4)): coordinate z=2 has physical distance d = 2*sqrt(4) = 4, R^2 = 25 -> r = sqrt(25 - 16) = 3a!
    g_oblique = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(4))))
    fr_obl = _make_sphere_plane_frame(
        cid="H1_OBL",
        center=E.Point3.of(0, 0, 2),
        radius_sq=Fraction(25),
        pl_pts=(E.Point3.of(1, 0, 0), E.Point3.of(0, 1, 0), E.Point3.of(1, 1, 0)),
        chart_metric=g_oblique,
    )
    res_obl = pl.plan(frame=fr_obl, goal_specs=(GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert res_obl.status == "GOAL_VERIFIED" and res_obl.best_plan.answer == "3a"


def test_h3_polyhedron_insphere_lfa_nf_10_regular_tet_and_refusals() -> None:
    pl = DynamicConstructionPlanner(mode="v2")
    b = SearchBudget(max_plans=2, **OPTIMIZED_S2_SEARCH_FLAGS)

    # 1. End-to-end lfa_nf_10 via local parser + bridge + planner + verifier + Scene3D
    txt10 = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6a và chiều cao bằng 4a. Hãy tìm bán kính mặt cầu nội tiếp hình chóp S.ABCD."
    norm10 = normalize_for_slm_grounding(txt10, normalizer_version="v4")
    pt10 = norm10.canonical_text if norm10.changed else txt10
    pr10 = parse_geometry_problem_locally(pt10)
    assert pr10.status == LOCAL_PARSE_COMPLETE and pr10.payload is not None
    br10 = bridge_verified_facts_to_construction_input(
        case_id="lfa_nf_10",
        problem_text=txt10,
        raw_facts_payload=pr10.payload,
        verified_canonical_source=pt10 if pt10 != txt10 else None,
    )
    assert br10.accepted and br10.frame is not None
    res10 = pl.plan(frame=br10.frame, goal_specs=br10.goal_specs, budget=b)
    assert res10.status == "GOAL_VERIFIED" and res10.best_plan is not None
    # Independent analytical cross-check: V = (1/3)*36*4 = 48, S_total = 36 + 4*(1/2)*6*sqrt(3^2+4^2) = 36+60 = 96 -> r = 3V/S = 144/96 = 3a/2
    assert res10.best_plan.answer == "3a/2"
    sc10 = compile_proof_graph_to_scene3d(br10.frame, res10.best_plan.proof_graph, res10.best_plan.presentation_graph)
    assert verify_full_proof_and_scene(res10.best_plan.proof_graph, br10.frame.chart_metric, scene3d=sc10, strict_node_replay=True).passed

    # 2. Regular tetrahedron side 2a -> r = a√6/6 (3V / S check)
    # Regular tetrahedron chart metric with e1=(2,0,0), e2=(1,sqrt(3),0)->G=(4,2,2; 2,4,2; 2,2,4) on basis edge length 2a
    g_tet = M.Metric(((Fraction(4), Fraction(2), Fraction(2)), (Fraction(2), Fraction(4), Fraction(2)), (Fraction(2), Fraction(2), Fraction(4))))
    pts_tet = {"A": E.Point3.of(0, 0, 0), "B": E.Point3.of(1, 0, 0), "C": E.Point3.of(0, 1, 0), "S": E.Point3.of(0, 0, 1)}
    poly_tet = S.Polyhedron((pts_tet["S"], pts_tet["A"], pts_tet["B"], pts_tet["C"]), ((0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)))
    fr_tet = InitialGeometryFrame(
        case_id="H3_TET_2",
        problem_text="Tứ diện đều cạnh 2a",
        length_unit="a",
        chart_metric=g_tet,
        chart_metric_strs=(("4", "2", "2"), ("2", "4", "2"), ("2", "2", "4")),
        points=pts_tet,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_tet,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    res_tet = pl.plan(frame=fr_tet, goal_specs=(GoalSpec("inscribed_sphere_radius", {"solid": "S.ABC", "base": ["A", "B", "C"]}, "a"),), budget=b)
    assert res_tet.status == "GOAL_VERIFIED" and res_tet.best_plan.answer == "a√6/6"

    # 3. Non-equidistant cuboid 2x3x6 -> fail-closed NO_INSCRIBED_SPHERE
    pts_cub = {
        "A": E.Point3.of(0, 0, 0), "B": E.Point3.of(2, 0, 0), "C": E.Point3.of(2, 3, 0), "D": E.Point3.of(0, 3, 0),
        "A'": E.Point3.of(0, 0, 6), "B'": E.Point3.of(2, 0, 6), "C'": E.Point3.of(2, 3, 6), "D'": E.Point3.of(0, 3, 6),
    }
    poly_cub = S.Polyhedron(
        (pts_cub["A"], pts_cub["B"], pts_cub["C"], pts_cub["D"], pts_cub["A'"], pts_cub["B'"], pts_cub["C'"], pts_cub["D'"]),
        ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)),
    )
    fr_cub = InitialGeometryFrame(
        case_id="H3_CUB_NO",
        problem_text="Cuboid no insphere",
        length_unit="a",
        chart_metric=_EYE,
        chart_metric_strs=_EYE_STR,
        points=pts_cub,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_cub,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    res_cub = pl.plan(frame=fr_cub, goal_specs=(GoalSpec("inscribed_sphere_radius", {"solid": "ABCD.A'B'C'D'", "base": ["A", "B", "C", "D"]}, "a"),), budget=b)
    assert res_cub.status == "CONTRADICTORY_CONSTRAINTS" and res_cub.failure_code == "NO_INSCRIBED_SPHERE"

    # 4. Irrational normal-ratio domain guard: right square pyramid with side 2a, height 1a -> slant = sqrt(2) -> irrational incenter outside Q^3
    pts_irr = {
        "S": E.Point3.of(0, 0, 1),
        "A": E.Point3.of(-1, -1, 0),
        "B": E.Point3.of(1, -1, 0),
        "C": E.Point3.of(1, 1, 0),
        "D": E.Point3.of(-1, 1, 0),
    }
    poly_irr = S.Polyhedron(
        (pts_irr["S"], pts_irr["A"], pts_irr["B"], pts_irr["C"], pts_irr["D"]),
        ((1, 4, 3, 2), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)),
    )
    fr_irr = InitialGeometryFrame(
        case_id="H3_IRR",
        problem_text="Cho chóp tứ giác đều S.ABCD cạnh đáy 2a, chiều cao a.",
        length_unit="a",
        chart_metric=_EYE,
        chart_metric_strs=_EYE_STR,
        points=pts_irr,
        lines={},
        segments={},
        planes={},
        polyhedron=poly_irr,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    res_irr = pl.plan(frame=fr_irr, goal_specs=(GoalSpec("inscribed_sphere_radius", {"solid": "S.ABCD", "base": ["A", "B", "C", "D"]}, "a"),), budget=b)
    assert res_irr.status == "UNSUPPORTED_OPERATOR" and res_irr.failure_code == "EXACT_DOMAIN_EXCEEDED"


def test_h2_finite_cone_cylinder_sections_and_fail_closed_conics() -> None:
    pl = DynamicConstructionPlanner(mode="v2")
    b = SearchBudget(max_plans=1, **OPTIMIZED_S2_SEARCH_FLAGS)

    # Cylinder R=5, H=12 -> z in [0, 12]
    cyl = CurvedSolidWitness("cylinder", E.Point3.of(0, 0, 0), E.Point3.of(0, 0, 12), Fraction(25))
    # 1. Cylinder parallel rectangle at x=3 -> chord = 2*sqrt(25-9)=8, H=12 -> Area = 96a²
    fr_rect = _make_curved_frame("H2_CYL_RECT", cyl, (E.Point3.of(3, 0, 0), E.Point3.of(3, 1, 0), E.Point3.of(3, 0, 1)))
    r_rect = pl.plan(frame=fr_rect, goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert r_rect.status == "GOAL_VERIFIED" and r_rect.best_plan.answer == "96a²"
    sc_rect = compile_proof_graph_to_scene3d(fr_rect, r_rect.best_plan.proof_graph, r_rect.best_plan.presentation_graph)
    assert verify_full_proof_and_scene(r_rect.best_plan.proof_graph, _EYE, scene3d=sc_rect, strict_node_replay=True).passed

    # 2. Cylinder interior oblique ellipse through (0,0,6) with normal (3,0,4): b=5, a=5/(4/5)=25/4 -> Area = π*5*(25/4) = 125πa²/4
    fr_el = _make_curved_frame("H2_CYL_EL", cyl, (E.Point3.of(0, 0, 6), E.Point3.of(4, 0, 3), E.Point3.of(0, 1, 6)))
    r_el = pl.plan(frame=fr_el, goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert r_el.status == "GOAL_VERIFIED" and r_el.best_plan.answer == "125πa²/4"
    sc_el = compile_proof_graph_to_scene3d(fr_el, r_el.best_plan.proof_graph, r_el.best_plan.presentation_graph)
    assert verify_full_proof_and_scene(r_el.best_plan.proof_graph, _EYE, scene3d=sc_el, strict_node_replay=True).passed

    # 3. Cylinder clipped oblique ellipse hitting z=0 cap (through (0,0,1) normal (3,0,4)) -> fail closed!
    r_clip = pl.plan(frame=_make_curved_frame("H2_CYL_CLIP", cyl, (E.Point3.of(0, 0, 1), E.Point3.of(4, 0, -2), E.Point3.of(0, 1, 1))), goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert r_clip.status == "UNSUPPORTED_OPERATOR" and r_clip.failure_code == "UNSUPPORTED_CLIPPED_OR_OPEN_CONIC"

    # Cone R=5, H=12 (base z=0, apex=(0,0,12))
    cone = CurvedSolidWitness("cone", E.Point3.of(0, 0, 0), E.Point3.of(0, 0, 12), Fraction(25))
    # 4. Cone parallel base circle at z=6 -> r = 5/2 -> Area = 25πa²/4
    fr_cc = _make_curved_frame("H2_CONE_CIRC", cone, (E.Point3.of(0, 0, 6), E.Point3.of(1, 0, 6), E.Point3.of(0, 1, 6)))
    r_cc = pl.plan(frame=fr_cc, goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert r_cc.status == "GOAL_VERIFIED" and r_cc.best_plan.answer == "25πa²/4"
    sc_cc = compile_proof_graph_to_scene3d(fr_cc, r_cc.best_plan.proof_graph, r_cc.best_plan.presentation_graph)
    assert verify_full_proof_and_scene(r_cc.best_plan.proof_graph, _EYE, scene3d=sc_cc, strict_node_replay=True).passed

    # 5. Cone apex isosceles triangle through apex(0,0,12), (3,4,0), (3,-4,0): base chord = 8, slant = sqrt(3^2+12^2) = sqrt(153) = 3*sqrt(17) -> Area = 4 * 3*sqrt(17) = 12a²√17
    fr_ct = _make_curved_frame("H2_CONE_TRI", cone, (E.Point3.of(0, 0, 12), E.Point3.of(3, 4, 0), E.Point3.of(3, -4, 0)))
    r_ct = pl.plan(frame=fr_ct, goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert r_ct.status == "GOAL_VERIFIED" and r_ct.best_plan.answer == "12a²√17"
    sc_ct = compile_proof_graph_to_scene3d(fr_ct, r_ct.best_plan.proof_graph, r_ct.best_plan.presentation_graph)
    assert verify_full_proof_and_scene(r_ct.best_plan.proof_graph, _EYE, scene3d=sc_ct, strict_node_replay=True).passed

    # 6. Cone open hyperbola (x = 2) -> fail-closed UNSUPPORTED_CLIPPED_OR_OPEN_CONIC
    r_hyp = pl.plan(frame=_make_curved_frame("H2_CONE_HYP", cone, (E.Point3.of(2, 0, 0), E.Point3.of(2, 1, 0), E.Point3.of(2, 0, 1))), goal_specs=(GoalSpec("curved_section_area", {"curved_solid": "cs_0", "plane": "pl_cut"}, "a"),), budget=b)
    assert r_hyp.status == "UNSUPPORTED_OPERATOR" and r_hyp.failure_code == "UNSUPPORTED_CLIPPED_OR_OPEN_CONIC"
