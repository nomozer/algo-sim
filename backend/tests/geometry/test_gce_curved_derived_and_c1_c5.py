# -*- coding: utf-8 -*-
"""Cycle 1 comprehensive verification for curved solids, derived subsolids, hosted spheres, multi-solids, and C1–C5."""
from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

from app.simulation.construction import operators as OP, policy as P
from app.simulation.construction.answer_equivalence import EQUIVALENT, compare_answers
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.objects import CurvedSectionWitness, CurvedSolidWitness, SphereWitness
from app.simulation.construction.planner import DynamicConstructionPlanner
from app.simulation.construction.presentation_adapter import compile_proof_graph_to_scene3d
from app.simulation.construction.research_contracts_c1_c5 import (
    CONTRACT_C1_UNNAMED_CURVED_SOLIDS,
    CONTRACT_C2_STANDALONE_FRUSTUMS,
    CONTRACT_C3_CURVED_QUANTITIES,
    CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS,
    CONTRACT_C5_SOURCE_GATE_PHRASINGS,
    INTERNAL_RESEARCH_CAPABILITY_READY,
    SUPPORTED_UNDER_EXISTING_CONTRACT,
    WAITING_SHARED_CONTRACT,
    ResearchContractError,
    build_c1_unnamed_curved_solid,
    evaluate_c2_standalone_cone_frustum,
    evaluate_c2_standalone_pyramid_frustum,
    evaluate_c3_curved_quantities,
    export_shared_contract_c1_c5_matrix,
    verify_c4_sphere_pair_tangency,
)
from app.simulation.construction.verifier import VerificationError, verify_full_proof_and_scene
from app.simulation.geometry import exact as E, metric as M
from app.simulation.geometry_functions import engine, planner as P_GF
from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2


REPO_ROOT = Path(__file__).resolve().parents[3]
EUCLIDEAN = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
MANIFEST_PATH = (
    REPO_ROOT
    / "tests/fixtures/geometry/planning/cross-session-verified-learning"
    / "manifests/ss1_verified_payload_manifest.json"
)


def _load_manifest_by_id() -> dict[str, dict[str, Any]]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {str(rec["source_case_id"]): rec for rec in data["records"]}


def test_v2_frozen_contract_and_research_v3_isolation() -> None:
    assert len(OP.OPERATOR_SPECS) == 33
    assert len(OP.SUPPORTED_GOAL_KINDS) == 30
    assert len(P.V2_OPERATOR_IDS) == 33
    assert len(P.V2_GOAL_KINDS) == 30
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert len(OP.RESEARCH_V3_OPERATOR_SPECS) == 5
    assert len(OP.RESEARCH_V3_GOAL_KINDS) == 13
    assert len(OP.ALL_OPERATOR_SPECS) == 38
    assert len(OP.ALL_GOAL_KINDS) == 43


@pytest.mark.parametrize(
    "probe_id,expected_answer,expect_zero_aux",
    [
        ("ENT_CYLINDER_NAMED", "36πa³", True),
        ("ENT_CONE_NAMED", "15π", True),
        ("ENT_SPHERE_NAMED", "36πa²", True),
        ("ENT_MULTI_SOLID", "4a³/3", True),
        ("QTY_SEGMENT_RATIO", "4a³", True),
        ("SEC_CURVED_AXIAL", "24", True),
        ("SEC_CONE_RATIO_SUBSOLID", "1/8", True),
        ("SEC_SPHERE_AT_DIST", "16π", True),
        ("GOAL_LENGTH_RATIO", "1/2", False),
        ("SEC_SPHERE_THROUGH_CENTER", "16π", True),
        ("GOAL_RESIDUAL_VOLUME", "42π", True),
        ("SEC_CURVED_PARALLEL_DIST", "9π", True),
        ("P4_C2_AXIS_POINT_SECTION", "4π", True),
        ("P4_C2_AXIS_RATIO_FRUSTUM", "76π", True),
        ("P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG", "90π", True),
        ("P4_C3_CYLINDER_RIM_HEIGHT_RADIUS_SEG", "350π", True),
        ("P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "25/8", True),
        ("ENT_HOSTED_INSCRIBED_SPHERE", "a", True),
        ("P4_C4_HOSTED_POLY_EXPLICIT_CENTER", "5√2/2", False),
        ("ENT_PYRAMID", "a³√3/6", True),
    ],
)
def test_17_closed_probes_and_baselines_end_to_end(
    probe_id: str,
    expected_answer: str,
    expect_zero_aux: bool,
) -> None:
    by_id = _load_manifest_by_id()
    rec = by_id[probe_id]
    pt = rec["original_problem_text"]
    payload = rec["verified_typed_facts"]

    tf2 = bridge_v2(payload)
    kh = P_GF.lap_ke_hoach(tf2, pt)
    kq = engine.dung_tu_loi_goi(pt, {"calls": kh.calls, "goals": kh.goals, "negated": kh.negated}, auxiliary=tuple(kh.auxiliary))
    assert kq.status == "SERVED"

    br = bridge_verified_facts_to_construction_input(case_id=probe_id, problem_text=pt, raw_facts_payload=payload)
    assert br.accepted and br.frame is not None and br.frame.error_code is None
    planner = DynamicConstructionPlanner()
    res = planner.plan(frame=br.frame, goal_specs=br.goal_specs)
    assert res.plans, f"{probe_id} failed to produce plans: {res.failure_code} / {res.failure_detail}"

    p0 = res.plans[0]
    scene = compile_proof_graph_to_scene3d(br.frame, p0.proof_graph, p0.presentation_graph)
    rep = verify_full_proof_and_scene(p0.proof_graph, br.frame.chart_metric, scene3d=scene, strict_node_replay=True)
    assert rep.passed, f"{probe_id} failed L0–L4: {rep.failure_code} {rep.failure_detail}"

    gnodes = [n for n in p0.proof_graph.nodes if n.node_type == "GOAL"]
    assert gnodes[0].geometry_context.get("answer") == expected_answer

    p_goals = [
        {"goal_kind": gn.geometry_context.get("goal_kind"), "operands": gn.geometry_context.get("operands"), "exact": gn.geometry_context.get("answer_exact")}
        for gn in gnodes
    ]
    eq = compare_answers(hybrid_calls=kq.calls, hybrid_exact=kq.answer_exact, planner_goals=p_goals)
    assert eq["verdict"] == EQUIVALENT, eq

    if expect_zero_aux:
        aux_c = sum(
            1
            for n in p0.proof_graph.nodes
            if n.node_type == "CONSTRUCTION"
            and any((p0.proof_graph.objects.get(oid) and p0.proof_graph.objects[oid].origin == "AUXILIARY_CONSTRUCTION") for oid in n.output_objects)
        )
        assert aux_c == 0, f"{probe_id} fabricated fake auxiliaries (D3 violation): aux_count={aux_c}"


@pytest.mark.parametrize(
    "r_val,h_val,expected_regime,expected_r_sph_sq",
    [
        (Fraction(3), Fraction(4), "inside_axis", Fraction(625, 64)),
        (Fraction(4), Fraction(4), "base_center", Fraction(16, 1)),
        (Fraction(5), Fraction(4), "below_base_outside", Fraction(1681, 64)),
    ],
)
def test_circumscribed_sphere_cone_all_three_center_regimes_and_fail_closed(
    r_val: Fraction,
    h_val: Fraction,
    expected_regime: str,
    expected_r_sph_sq: Fraction,
) -> None:
    cone = CurvedSolidWitness(
        kind="cone",
        anchor=E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        apex_or_top=E.Vec3(Fraction(0), Fraction(0), h_val),
        radius_sq=r_val * r_val,
    )
    out = OP.execute_operator("op.circumscribed_sphere_cone", {"curved_solid": cone}, {}, EUCLIDEAN)
    ev = out["verification_evidence"]
    assert ev["center_regime"] == expected_regime
    assert out["outputs"]["sphere"].radius_sq == expected_r_sph_sq

    bad_cyl = CurvedSolidWitness(
        kind="cylinder",
        anchor=E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        apex_or_top=E.Vec3(Fraction(0), Fraction(0), h_val),
        radius_sq=r_val * r_val,
    )
    with pytest.raises(VerificationError):
        OP.execute_operator("op.circumscribed_sphere_cone", {"curved_solid": bad_cyl}, {}, EUCLIDEAN)


def test_derive_cone_subsolid_metamorphic_scaling_and_invalid_cuts() -> None:
    def _eval_cut(scale: Fraction, k: Fraction) -> tuple[Fraction, str]:
        r_p = Fraction(6) * scale
        h_p = Fraction(9) * scale
        cone = CurvedSolidWitness("cone", E.Vec3(Fraction(0), Fraction(0), Fraction(0)), E.Vec3(Fraction(0), Fraction(0), h_p), r_p * r_p)
        pl = E.Plane3(E.Vec3(Fraction(0), Fraction(0), (Fraction(1) - k) * h_p), E.Vec3(Fraction(0), Fraction(0), Fraction(1)))
        sec = OP.execute_operator("op.curved_solid_plane_section", {"curved_solid": cone, "plane": pl}, {}, EUCLIDEAN)["outputs"]["section"]
        sub = OP.execute_operator("op.derive_cone_subsolid_from_section", {"curved_solid": cone, "section": sec}, {}, EUCLIDEAN)["outputs"]["sub_solid"]
        assert sub.radius_sq == (k * r_p) ** 2
        ev = OP.evaluate_goal_if_witnessed(
            OP.GoalSpec("curved_residual_volume", {"curved_solid": "parent", "plane": "cut"}, "1"),
            points_by_id={},
            lines_by_id={},
            planes_by_id={"cut": pl},
            segments_by_id={},
            sections_by_id={},
            curved_solids_by_id={"parent": cone, "sub": sub},
            curved_sections_by_id={"csec": sec},
            relations={
                ("curved_section_witness", (OP.canonical_curved_solid_key("cone", cone.anchor, cone.apex_or_top, cone.radius_sq), OP.canonical_plane_key(pl), OP.canonical_curved_section_key(sec))),
                ("derived_cone_subsolid_witness", (OP.canonical_curved_solid_key("cone", cone.anchor, cone.apex_or_top, cone.radius_sq), OP.canonical_curved_section_key(sec), OP.canonical_curved_solid_key("cone", sub.anchor, sub.apex_or_top, sub.radius_sq))),
            },
            key_to_ids={},
            chart_metric=EUCLIDEAN,
        )
        assert ev is not None
        return sub.radius_sq, ev["answer"]

    _, ans_1x = _eval_cut(Fraction(1), Fraction(2, 3))
    _, ans_2x = _eval_cut(Fraction(2), Fraction(2, 3))
    assert ans_1x == "76π"
    assert ans_2x == f"{76 * 8}π"  # V scales strictly as 2^3 == 8

    # Reject bad section type (must be CIRCLE_PERP_AXIS with 0 < k < 1)
    cone_w = CurvedSolidWitness("cone", E.Vec3(Fraction(0), Fraction(0), Fraction(0)), E.Vec3(Fraction(0), Fraction(0), Fraction(9)), Fraction(36))
    bad_sec = CurvedSectionWitness(solid_kind="cone", section_type="ISOSCELES_TRIANGLE_THROUGH_APEX")
    with pytest.raises(VerificationError):
        OP.execute_operator("op.derive_cone_subsolid_from_section", {"curved_solid": cone_w, "section": bad_sec}, {}, EUCLIDEAN)


def test_c1_c5_internal_research_contracts_and_public_fail_closed() -> None:
    mat = export_shared_contract_c1_c5_matrix()
    ids = [c["contract_id"] for c in mat["contracts"]]
    assert ids == [
        CONTRACT_C1_UNNAMED_CURVED_SOLIDS,
        CONTRACT_C2_STANDALONE_FRUSTUMS,
        CONTRACT_C3_CURVED_QUANTITIES,
        CONTRACT_C4_TANGENCY_AND_COMPOSITE_RELATIONS,
        CONTRACT_C5_SOURCE_GATE_PHRASINGS,
    ]
    by_c = {c["contract_id"]: c for c in mat["contracts"]}
    assert by_c[CONTRACT_C1_UNNAMED_CURVED_SOLIDS]["public_route_status"] == SUPPORTED_UNDER_EXISTING_CONTRACT
    assert by_c[CONTRACT_C2_STANDALONE_FRUSTUMS]["ss2_readiness_status"] == SUPPORTED_UNDER_EXISTING_CONTRACT

    # C1 internal anonymous curved solid readiness (cylinder + non-Pythagorean cone)
    c1_cyl = build_c1_unnamed_curved_solid(raw_kind="cylinder", radius_sq=Fraction(16), height_sq=Fraction(36))
    assert not c1_cyl.source_named and c1_cyl.readiness_status == INTERNAL_RESEARCH_CAPABILITY_READY
    assert c1_cyl.compute_measures()["volume"] == "96π"
    c1_cone = build_c1_unnamed_curved_solid(raw_kind="cone", radius_sq=Fraction(81), height_sq=Fraction(25))
    c1_cone_m = c1_cone.compute_measures()
    assert c1_cone_m["volume"] == "135π" and c1_cone_m["curved_surface_area"] == "9π√106"
    assert c1_cone_m["total_surface_area"] == "9π√106 + 81π"
    with pytest.raises(ResearchContractError):
        build_c1_unnamed_curved_solid(raw_kind="cylinder", radius_sq=Fraction(16), height_sq=None)

    # C2 standalone frustum math & degenerate / missing-similarity refusals
    f_cone = evaluate_c2_standalone_cone_frustum(r1_sq=Fraction(4), r2_sq=Fraction(25), h_sq=Fraction(16))
    assert f_cone["volume_coef"] == "52π"
    with pytest.raises(ResearchContractError, match="DEGENERATE_FRUSTUM_IS_CYLINDER"):
        evaluate_c2_standalone_cone_frustum(r1_sq=Fraction(9), r2_sq=Fraction(9), h_sq=Fraction(4))
    with pytest.raises(ResearchContractError, match="MISSING_SIMILARITY_AND_PARALLELISM_PROOF"):
        evaluate_c2_standalone_pyramid_frustum(b1=Fraction(4), b2=Fraction(16), h_sq=Fraction(9), bases_proven_similar_and_parallel=False)

    # C3 exact curved quantities & non-special angle domain refusal
    q_c3 = evaluate_c3_curved_quantities(raw_kind="cone", radius_sq=Fraction(25), apex_angle_deg=None, height_sq=Fraction(144))
    assert q_c3["slant_height"] == "13"
    q_c3_ang = evaluate_c3_curved_quantities(raw_kind="cone", height_sq=Fraction(27), apex_angle_deg=60)
    assert q_c3_ang["slant_height"] == "6"
    with pytest.raises(ResearchContractError, match="UNSUPPORTED_MATHEMATICAL_DOMAIN"):
        evaluate_c3_curved_quantities(raw_kind="cone", radius_sq=Fraction(9), apex_angle_deg=40)

    # C4 multi-sphere external tangency + ungrounded coaxial assumption rejection
    s_a = SphereWitness(E.Vec3(Fraction(0), Fraction(0), Fraction(0)), Fraction(9), E.Vec3(Fraction(3), Fraction(0), Fraction(0)))
    s_b = SphereWitness(E.Vec3(Fraction(8), Fraction(0), Fraction(0)), Fraction(25), E.Vec3(Fraction(3), Fraction(0), Fraction(0)))
    assert verify_c4_sphere_pair_tangency(s_a, s_b, mode="external")["verified"]
    with pytest.raises(ResearchContractError, match="CONTRADICTORY_TANGENCY_DISTANCE"):
        verify_c4_sphere_pair_tangency(s_a, SphereWitness(E.Vec3(Fraction(6), Fraction(0), Fraction(0)), Fraction(25), E.Vec3(Fraction(1), Fraction(0), Fraction(0))), mode="external")
    with pytest.raises(ResearchContractError, match="CONTRADICTORY_EXTERNAL_TANGENCY"):
        verify_c4_sphere_pair_tangency(s_a, SphereWitness(E.Vec3(Fraction(2), Fraction(0), Fraction(0)), Fraction(25), E.Vec3(Fraction(3), Fraction(0), Fraction(0))), mode="external")
    with pytest.raises(ResearchContractError, match="UNGROUNDED_COAXIAL_ASSUMPTION"):
        verify_c4_sphere_pair_tangency(s_a, s_b, mode="external", assume_coaxial=True)

    # Verify Source Gate remains fail-closed on public C1 unnamed curved & C5 CONDITIONAL_CLAUSE
    unnamed_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": "Cho hình trụ có bán kính đáy R = 4 và chiều cao h = 6. Tính thể tích khối trụ.",
        "length_unit": "1",
        "solids": [{"solid_id": "s1", "solid_type": "cylinder", "notation": "T_fake", "radius": "4", "height": "6", "quote": "Cho hình trụ"}],
        "premises": [],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình trụ"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid": "s1"}, "solid_id": "s1", "quote": "Tính thể tích khối trụ"}],
    }
    br_unnamed = bridge_verified_facts_to_construction_input(case_id="c1_neg", problem_text=unnamed_payload["problem_text"], raw_facts_payload=unnamed_payload)
    assert not br_unnamed.accepted

    cond_text = "Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh a, SA vuông góc với (ABC) và nếu SA = 2a thì tính thể tích khối chóp S.ABC."
    cond_payload = {
        "schema_version": "typed-fact-next/2",
        "problem_text": cond_text,
        "length_unit": "a",
        "solids": [{"solid_id": "s1", "solid_type": "pyramid", "notation": "S.ABC", "quote": "Cho hình chóp S.ABC"}],
        "premises": [
            {"kind": "regular_polygon", "args": {"vertices": ["A", "B", "C"], "side": "a"}, "quote": "đáy ABC là tam giác đều cạnh a", "solid_id": "s1"},
            {"kind": "perpendicular_line_plane", "args": {"line": ["S", "A"], "plane": ["A", "B", "C"]}, "quote": "SA vuông góc với (ABC)", "solid_id": "s1"},
            {"kind": "segment_length", "args": {"segment": ["S", "A"], "value": "2a"}, "quote": "nếu SA = 2a", "solid_id": "s1"},
        ],
        "relations": [],
        "derived_sections": [],
        "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình chóp S.ABC"}],
        "math_goals": [{"goal_id": "q1", "kind": "measurement", "goal_type": "volume", "target": {"solid_id": "s1"}, "solid_id": "s1", "quote": "tính thể tích khối chóp S.ABC"}],
    }
    br_cond = bridge_verified_facts_to_construction_input(case_id="c5_neg", problem_text=cond_text, raw_facts_payload=cond_payload)
    assert not br_cond.accepted


@pytest.mark.parametrize(
    ("prompt", "expected_answers"),
    [
        (
            "Cho hình trụ có hai đáy là hai hình tròn tâm O và O', bán kính đáy R = 3a và chiều cao OO' = 8a. "
            "Tính diện tích thiết diện qua trục của hình trụ và thể tích khối trụ.",
            {"q1": "48a²", "q2": "72πa³"},
        ),
        (
            "Cho hình trụ có hai đáy là hai hình tròn tâm I và I', bán kính đáy R = 2a và chiều cao h = 5a. "
            "Tính diện tích thiết diện qua trục và thể tích khối trụ.",
            {"q1": "20a²", "q2": "20πa³"},
        ),
        (
            "Một hình nón đỉnh D tâm đáy I có chiều cao DI = 9a và bán kính đáy bằng 6a. "
            "Cắt hình nón bởi mặt phẳng (P) song song với mặt đáy và cách đáy một khoảng 3a. "
            "Tính diện tích thiết diện tạo thành.",
            {"q1": "16πa²"},
        ),
        (
            "Cho hình nón đỉnh K, tâm đáy H có bán kính đáy R = 9a và chiều cao h = 12a. "
            "Cắt hình nón bởi mặt phẳng (Q) song song với mặt đáy và cách đáy một khoảng 4a. "
            "Tính diện tích thiết diện tạo bởi mặt phẳng (Q) và hình nón.",
            {"q1": "36πa²"},
        ),
        (
            "Cho hình nón có đỉnh T, tâm đáy O, bán kính đáy 4a và chiều cao TO = 9a. "
            "Gọi M, N là hai đầu của một đường kính đáy. "
            "Tính diện tích thiết diện của hình nón với mặt phẳng (TMN).",
            {"q1": "36a²"},
        ),
        (
            "Cho hình nón đỉnh S, tâm đáy I có bán kính đáy R = 4a và đường cao h = 5a. "
            "Biết AB là một đường kính của đường tròn đáy. "
            "Tính diện tích thiết diện (SAB) của hình nón.",
            {"q1": "20a²"},
        ),
        (
            "Cho mặt cầu (S) có tâm J và bán kính R = 10a. "
            "Mặt phẳng (Q) cách tâm J một khoảng bằng 6a cắt mặt cầu (S) theo một đường tròn giao tuyến. "
            "Tính bán kính và diện tích của đường tròn giao tuyến đó.",
            {"q1": "8a", "q2": "64πa²"},
        ),
    ],
)
def test_curved_lowering_base_circle_pair_passive_cut_and_cone_diameter_axial(
    prompt: str,
    expected_answers: dict[str, str],
) -> None:
    from app.ai.adapter4_route import run_typed_fact_next_v2_route
    from app.ai.local_curved_sphere_lowering import (
        analyze_unsupported_curved_quantity_request,
        try_lower_curved_or_hosted_sphere_locally,
    )
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity

    assert not analyze_unsupported_curved_quantity_request(prompt)["matched"]
    parsed = parse_geometry_problem_locally(prompt)
    lowered = try_lower_curved_or_hosted_sphere_locally(prompt, parsed)
    assert lowered is not None and lowered.payload is not None
    res = run_typed_fact_next_v2_route(lowered.payload)
    assert res.status == "SERVED", (res.code, res.reason)
    assert res.answers == expected_answers
    assert res.scene3d is not None
    assert validate_construction_continuity(res.scene3d) == []


def test_curved_lowering_base_diameter_and_passive_cut_negative_controls() -> None:
    from app.ai.adapter4_route import run_typed_fact_next_v2_route
    from app.ai.local_curved_sphere_lowering import (
        analyze_unsupported_curved_quantity_request,
        try_lower_curved_or_hosted_sphere_locally,
    )
    from app.ai.local_geometry_parser import parse_geometry_problem_locally

    # Numeric diameter stays strictly fail-closed under CONTRACT_C3_CURVED_QUANTITIES.
    numeric_diam = "Cho hình nón đỉnh S, tâm đáy O có đường kính đáy bằng 8a và chiều cao h = 6a. Tính thể tích khối nón."
    assert analyze_unsupported_curved_quantity_request(numeric_diam)["matched"] is True
    lowered_num = try_lower_curved_or_hosted_sphere_locally(numeric_diam, parse_geometry_problem_locally(numeric_diam))
    assert lowered_num is not None and lowered_num.payload is None
    assert lowered_num.reason_code == "BRIDGE_UNSUPPORTED_CURVED"
    assert lowered_num.fallback_reason == "CONTRACT_C3_CURVED_QUANTITIES"

    # Plane (KMN) using a non-apex vertex K is rejected.
    wrong_apex = (
        "Cho hình nón có đỉnh T, tâm đáy O, bán kính đáy 4a và chiều cao TO = 9a. "
        "Gọi M, N là hai đầu của một đường kính đáy. "
        "Tính diện tích thiết diện của hình nón với mặt phẳng (KMN)."
    )
    assert try_lower_curved_or_hosted_sphere_locally(wrong_apex, parse_geometry_problem_locally(wrong_apex)) is None

    # Distance exceeding height fails closed in the exact kernel.
    out_of_height = (
        "Một hình nón đỉnh D tâm đáy I có chiều cao DI = 9a và bán kính đáy bằng 6a. "
        "Cắt hình nón bởi mặt phẳng (P) song song với mặt đáy và cách đáy một khoảng 12a. "
        "Tính diện tích thiết diện tạo thành."
    )
    lowered_ooh = try_lower_curved_or_hosted_sphere_locally(out_of_height, parse_geometry_problem_locally(out_of_height))
    assert lowered_ooh is not None and lowered_ooh.payload is not None
    res_ooh = run_typed_fact_next_v2_route(lowered_ooh.payload)
    assert res_ooh.status == "REFUSED"
    assert res_ooh.code == "CURVED_PLANE_DOES_NOT_CUT"
