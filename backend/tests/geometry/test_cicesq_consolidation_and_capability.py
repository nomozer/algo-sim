# -*- coding: utf-8 -*-
"""Cycle 2 Tests: SS1 Phase 6 Capability Closure (62/62), Provenance & Axial Witness Soundness,
P75_70/POR Guards, 7 Certified Refusal Classes, 9 Model 2 Fallback Fault Scenarios, and Opt-In Profile.
"""
from __future__ import annotations

import copy
from fractions import Fraction
import json
import math
from pathlib import Path

import pytest

from app.ai import adapter4_route as A4
from app.main import CACHE_VERSION
from app.simulation.construction import integration as I, operators as OP, policy as P
from app.simulation.construction.answer_equivalence import compare_answers
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.objects import CurvedSolidWitness
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from app.simulation.construction.state import InitialGeometryFrame, PendingConstruction
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E, metric as M, section as SEC
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
RUN_DIR = REPO_ROOT / "tests/fixtures/geometry/runs/construction-intelligence-consolidation-educational-simulation-qualification"
SS1_P6_FIXTURES = RUN_DIR / "fixtures/ss1_phase6_62_served_payloads.json"
BACKEND_DIR = REPO_ROOT / "backend"


def _simple_pyramid_frame_and_goal() -> tuple[InitialGeometryFrame, tuple[OP.GoalSpec, ...]]:
    m_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(2)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(0), Fraction(2), Fraction(0)),
    }
    poly = SEC.Polyhedron(
        vertices=(pts["S"], pts["A"], pts["B"], pts["C"]),
        faces=((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1)),
    )
    frame = InitialGeometryFrame(
        case_id="cicesq_fault_probe",
        problem_text="Cho hình chóp S.ABC.",
        length_unit="a",
        chart_metric=m_id,
        chart_metric_strs=m_s,
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
    )
    goals = (OP.GoalSpec("solid_volume", {"apex": "S", "base": ["A", "B", "C"]}, "a"),)
    return frame, goals


def test_ss1_phase6_5_newly_closed_and_full_62_served_attached() -> None:
    doc = json.loads(SS1_P6_FIXTURES.read_text(encoding="utf-8"))
    assert doc["count"] == 62
    records = {r["case_id"]: r for r in doc["records"]}
    newly_closed = ("dev-ratio-midpoint-area", "P6_DESC_1", "P6_DESC_2", "P6_AXIAL_1", "P6_AXIAL_2")

    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized"])

    for cid in newly_closed:
        rec = records[cid]
        tfn = rec["typed_fact_next"]
        pt = tfn.get("problem_text") or rec["problem_text"]
        kq = A4.run_typed_fact_next_v2_route(tfn)
        assert kq.status == "SERVED"
        hook = I.verified_construction_for_served_result(raw_facts_payload=tfn, problem_text=pt, authority=kq, case_id=cid)
        assert hook["status"] == "ATTACHED", f"{cid} failed hook: {hook}"

        br = bridge_verified_facts_to_construction_input(case_id=cid, problem_text=pt, raw_facts_payload=tfn)
        assert br.accepted and br.frame is not None
        pr = planner.plan(frame=br.frame, goal_specs=list(br.goal_specs), budget=bd)
        assert pr.status == "GOAL_VERIFIED" and pr.plans
        for pl in pr.plans:
            sc = compile_proof_graph_to_scene3d(br.frame, pl.proof_graph, pl.presentation_graph)
            rep = verify_full_proof_and_scene(pl.proof_graph, br.frame.chart_metric, scene3d=sc, strict_node_replay=True)
            assert rep.passed
            assert validate_construction_continuity(sc) == []
            if cid == "P6_AXIAL_1":
                assert any(o.get("type") == "curved_section3" or ("TRIANGLE" in str(o.get("section_type") or "")) for o in (sc.get("objects") or ()))
            if cid == "P6_AXIAL_2":
                assert any("RECTANGLE" in str(o.get("section_type") or "") for o in (sc.get("objects") or ()))
        bun = compile_multiplan_scene3d_bundle(br.frame, pr.plans)
        sb = project_student_facing_construction_bundle(bun)
        chk = validate_projected_student_bundle(sb, target_answers=list((kq.answers or {}).values()), given_texts=[pt])
        assert chk["valid"], chk


def test_negative_fail_closed_provenance_and_axial_witness() -> None:
    # 1. Wrong midpoint endpoint inside polygon_area provenance -> fails closed
    bad_mid = compare_answers(
        hybrid_calls=[
            {"id": "q1_aux", "fn": "midpoint", "args": {"point": "M1", "segment": ["M", "C"]}},
            {"id": "q1", "fn": "ask_area", "args": {"polygon": ["M1", "A", "B"]}},
        ],
        hybrid_exact={"q1": "1"},
        planner_goals=[{
            "goal_kind": "polygon_area",
            "operands": {"points": ["P3", "A", "B"], "point_provenances": [["midpoint", ["D", "M"]], ["vertex", "A"], ["vertex", "B"]]},
            "exact": {"text": "1", "dim": 2, "unit": ""},
        }],
    )
    assert bad_mid["verdict"] == "UNKNOWN" and bad_mid["reason"] == "PLANNER_GOAL_NOT_MATCHED"

    # 2. Wrong divide_segment ratio inside nested midpoint provenance -> fails closed
    bad_ratio = compare_answers(
        hybrid_calls=[
            {"id": "s1", "fn": "pyramid", "args": {"apex": "S", "base": ["A", "B", "C", "D"]}},
            {"id": "p4", "fn": "divide_segment", "args": {"point": "M", "segment": ["S", "A"], "ratio": "2/3"}},
            {"id": "q1_aux", "fn": "midpoint", "args": {"point": "M1", "segment": ["C", "M"]}},
            {"id": "q1", "fn": "ask_area", "args": {"polygon": ["M1", "A", "B"]}},
        ],
        hybrid_exact={"q1": "1"},
        planner_goals=[{
            "goal_kind": "polygon_area",
            "operands": {
                "points": ["P3", "A", "B"],
                "point_provenances": [["midpoint", ["C", ["divide_segment", "S", "A", "1/3"]]], ["vertex", "A"], ["vertex", "B"]],
            },
            "exact": {"text": "1", "dim": 2, "unit": ""},
        }],
    )
    assert bad_ratio["verdict"] == "UNKNOWN" and bad_ratio["reason"] == "PLANNER_GOAL_NOT_MATCHED"

    # 3. Wrong axial plane name -> GOAL_SETS_DIFFER
    bad_plane = compare_answers(
        hybrid_calls=[
            {"id": "s1", "fn": "curved_solid", "args": {"kind": "cone"}},
            {"id": "td", "fn": "curved_section", "args": {"solid": "(Q)", "section": "td", "kind": "axial_section", "plane": "P"}},
        ],
        hybrid_exact={},
        planner_goals=[{
            "goal_kind": "construct_curved_section",
            "operands": {"section_id": "td", "section_kind": "axial_section", "plane": "pl_R"},
            "exact": {"kind": "curved_section3", "section_type": "ISOSCELES_TRIANGLE_THROUGH_APEX"},
        }],
    )
    assert bad_plane["verdict"] == "UNKNOWN" and bad_plane["reason"] == "GOAL_SETS_DIFFER"

    # 4. Cone axial section claiming rectangle shape -> GOAL_SETS_DIFFER
    bad_shape = compare_answers(
        hybrid_calls=[
            {"id": "s1", "fn": "curved_solid", "args": {"kind": "cone"}},
            {"id": "td", "fn": "curved_section", "args": {"solid": "(Q)", "section": "td", "kind": "axial_section", "plane": "P"}},
        ],
        hybrid_exact={},
        planner_goals=[{
            "goal_kind": "construct_curved_section",
            "operands": {"section_id": "td", "section_kind": "axial_section", "plane": "pl_P"},
            "exact": {"kind": "curved_section3", "section_type": "RECTANGLE_PARALLEL_TO_AXIS"},
        }],
    )
    assert bad_shape["verdict"] == "UNKNOWN" and bad_shape["reason"] == "GOAL_SETS_DIFFER"

    # 5. Missing witness -> SIMULATION_ONLY_WITNESS_MISSING
    missing_w = compare_answers(
        hybrid_calls=[{"id": "td", "fn": "curved_section", "args": {"solid": "(Q)", "section": "td", "kind": "axial_section", "plane": "P"}}],
        hybrid_exact={},
        planner_goals=[{
            "goal_kind": "construct_curved_section",
            "operands": {"section_id": "td", "section_kind": "axial_section", "plane": "pl_P"},
            "exact": None,
        }],
    )
    assert missing_w["verdict"] == "UNKNOWN" and missing_w["reason"] == "SIMULATION_ONLY_WITNESS_MISSING"

    # 6. Empty curved solid without any section/math goal fails closed (EMPTY_SIMULATION_GOALS and construct_object-only MISSING_GOAL)
    br_empty = bridge_verified_facts_to_construction_input(
        case_id="neg_empty_curved",
        problem_text="Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a.",
        raw_facts_payload={
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a.",
            "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(Q)", "radius": "8a", "height": "9a", "quote": "Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a"}],
            "premises": [],
            "described_points": [],
            "derived_sections": [],
            "math_goals": [],
            "simulation_goals": [],
        },
    )
    assert not br_empty.accepted and br_empty.source_gate_status == "REFUSED" and br_empty.source_gate_code == "EMPTY_SIMULATION_GOALS"

    br_no_goal = bridge_verified_facts_to_construction_input(
        case_id="neg_curved_no_section_or_math_goal",
        problem_text="Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a.",
        raw_facts_payload={
            "schema_version": "typed-fact-next/2",
            "problem_text": "Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a.",
            "solids": [{"solid_id": "s1", "solid_type": "cone", "notation": "(Q)", "radius": "8a", "height": "9a", "quote": "Cho hình nón (Q) có bán kính đáy bằng 8a và chiều cao bằng 9a"}],
            "premises": [],
            "described_points": [],
            "derived_sections": [],
            "math_goals": [],
            "simulation_goals": [{"goal_id": "sg1", "kind": "construct_object", "target_solid_id": "s1", "quote": "Cho hình nón (Q)"}],
        },
    )
    assert not br_no_goal.accepted and br_no_goal.source_gate_status == "REFUSED" and br_no_goal.source_gate_code == "MISSING_GOAL"


def test_p75_70_and_por_disabled_across_all_engines() -> None:
    import sys
    sys.path.insert(0, str(REPO_ROOT / "backend/scripts"))
    import run_model2_multistep_eval as EV

    it70 = next(x for x in EV.PF._load_p75_items() if x["case_id"] == "P75_70_m0_regtri_vol")
    planner = DynamicConstructionPlanner(mode="v2")
    for eng in ("optimized", "optimized-s2", "optimized-deep-prereq-certified", "optimized-s2-deep-prereq-certified"):
        bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES[eng])
        assert not bd.enable_partial_order_reduction
        res = planner.plan(frame=it70["frame"], goal_specs=it70["goal_specs"], budget=bd)
        expected_min = 3 if "optimized-s2" in eng else 1
        assert res.status == "GOAL_VERIFIED" and len(res.plans) >= expected_min
        for pl in res.plans:
            sc = compile_proof_graph_to_scene3d(it70["frame"], pl.proof_graph, pl.presentation_graph)
            assert verify_full_proof_and_scene(pl.proof_graph, it70["frame"].chart_metric, scene3d=sc, strict_node_replay=True).passed
    for cfg in P.SEARCH_ENGINES.values():
        assert not cfg.get("enable_partial_order_reduction", False)


def test_seven_certified_early_rejection_classes_and_valid_control() -> None:
    m_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])

    deg_pts = {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(2)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(2), Fraction(0)), "D": E.Vec3(Fraction(1), Fraction(0), Fraction(0))}
    deg_fr = InitialGeometryFrame(case_id="c1", problem_text="x", length_unit="1", chart_metric=m_id, chart_metric_strs=m_s, points=deg_pts, lines={}, segments={}, planes={}, polyhedron=SEC.Polyhedron((deg_pts["S"], deg_pts["A"], deg_pts["B"], deg_pts["C"], deg_pts["D"]), ((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1))), given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=())
    nc_pts = {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(3)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(2), Fraction(2), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(5), Fraction(0))}
    nc_fr = InitialGeometryFrame(case_id="c2", problem_text="x", length_unit="1", chart_metric=m_id, chart_metric_strs=m_s, points=nc_pts, lines={}, segments={}, planes={}, polyhedron=SEC.Polyhedron((nc_pts["S"], nc_pts["A"], nc_pts["B"], nc_pts["C"], nc_pts["D"]), ((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1))), given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=())
    cyl_fr = InitialGeometryFrame(case_id="c3", problem_text="x", length_unit="1", chart_metric=m_id, chart_metric_strs=m_s, points={}, lines={}, segments={}, planes={}, polyhedron=None, given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=(), spheres={}, curved_solids={"s1": CurvedSolidWitness("cylinder", E.Vec3(Fraction(0), Fraction(0), Fraction(0)), E.Vec3(Fraction(0), Fraction(0), Fraction(4)), Fraction(9), Fraction(16))})
    zero_fr = InitialGeometryFrame(case_id="c4", problem_text="x", length_unit="1", chart_metric=m_id, chart_metric_strs=m_s, points={}, lines={}, segments={}, planes={}, polyhedron=None, given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=(), spheres={}, curved_solids={"s1": CurvedSolidWitness("cone", E.Vec3(Fraction(0), Fraction(0), Fraction(0)), E.Vec3(Fraction(0), Fraction(0), Fraction(4)), Fraction(0), Fraction(16))})
    flat_pts = {"S": E.Vec3(Fraction(1), Fraction(1), Fraction(0)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(0), Fraction(2), Fraction(0))}
    flat_fr = InitialGeometryFrame(case_id="c5", problem_text="x", length_unit="1", chart_metric=m_id, chart_metric_strs=m_s, points=flat_pts, lines={}, segments={}, planes={}, polyhedron=SEC.Polyhedron((flat_pts["S"], flat_pts["A"], flat_pts["B"], flat_pts["C"]), ((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1))), given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=())
    coinc_pts = {"S": E.Vec3(Fraction(0), Fraction(0), Fraction(2)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "B": E.Vec3(Fraction(0), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(2), Fraction(0), Fraction(0))}
    coinc_fr = InitialGeometryFrame(
        case_id="c6", problem_text="x", length_unit="1", chart_metric=m_id, chart_metric_strs=m_s, points=coinc_pts, lines={}, segments={}, planes={},
        polyhedron=SEC.Polyhedron((coinc_pts["S"], coinc_pts["A"], coinc_pts["B"], coinc_pts["C"]), ((1, 2, 3), (0, 1, 2), (0, 2, 3), (0, 3, 1))),
        given_relations=(), source_fact_refs={"solid": ("s1",)},
        pending_constructions=(
            PendingConstruction("p_mid", "op.midpoint_segment", "M", {"a": "S", "b": "C"}),
            PendingConstruction("p_ln", "op.line_through_points", "ln_bad", {"a": "A", "b": "B"}),
        ),
    )

    neg_cases = [
        (deg_fr, (OP.GoalSpec("circumscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C", "D"]}, "1"),)),
        (nc_fr, (OP.GoalSpec("circumscribed_sphere_surface_area", {"apex": "S", "base": ["A", "B", "C", "D"]}, "1"),)),
        (cyl_fr, (OP.GoalSpec("curved_circumscribed_sphere_radius", {"curved_solid": "s1"}, "1"),)),
        (zero_fr, (OP.GoalSpec("curved_circumscribed_sphere_volume", {"curved_solid": "s1"}, "1"),)),
        (flat_fr, (OP.GoalSpec("inscribed_sphere_radius", {"apex": "S", "base": ["A", "B", "C"]}, "1"),)),
        (coinc_fr, (OP.GoalSpec("distance_point_plane", {"point": "M", "plane": ["A", "B", "C"]}, "1"),)),
        (nc_fr, (OP.GoalSpec("sphere_plane_section_area", {"apex": "S", "base": ["A", "B", "C", "D"], "plane": ["A", "B", "C"], "sphere_kind": "circumscribed"}, "1"),)),
    ]
    for fr, gs in neg_cases:
        res = planner.plan(frame=fr, goal_specs=gs, budget=bd)
        assert res.status != "GOAL_VERIFIED"
        assert res.telemetry["expanded_states"] == 0
        assert res.telemetry.get("certified_early_rejection") is True

    valid_fr, valid_gs = _simple_pyramid_frame_and_goal()
    ok_res = planner.plan(frame=valid_fr, goal_specs=valid_gs, budget=bd)
    assert ok_res.status == "GOAL_VERIFIED" and ok_res.telemetry.get("certified_early_rejection") is None


def test_nine_model2_fallback_fault_scenarios_and_opt_in_profile(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    frame, goals = _simple_pyramid_frame_and_goal()
    planner = DynamicConstructionPlanner(mode="v2")
    rel98_path = BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_art = json.loads(rel98_path.read_text(encoding="utf-8"))

    # Defaults untouched + opt-in profile distinct cache namespace
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert_cache_policy_at_least("176")
    monkeypatch.delenv("AXO_MODEL2_POLICY_PROFILE", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_SHA256", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_BETA", raising=False)
    default_id = P.trained_policy_cache_identity()
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")
    cons_id = P.trained_policy_cache_identity()
    assert cons_id != default_id and P.UNIFIED_REL98_MODEL2_POLICY_SHA256 in cons_id

    # Telemetry verification on valid consolidated opt-in run
    res_ok = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=3))
    assert res_ok.status == "GOAL_VERIFIED"
    m2_tel = res_ok.telemetry["model2_policy"]
    assert m2_tel["profile"] == "unified_rel98_consolidated"
    assert m2_tel["artifact_sha256"] == P.UNIFIED_REL98_MODEL2_POLICY_SHA256
    assert m2_tel["fallback_classification"] in ("NONE", "PER_STATE_M0_FALLBACK")

    # Fault 1: Missing artifact -> ARTIFACT_FALLBACK
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(tmp_path / "does_not_exist.json"))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", P.UNIFIED_REL98_MODEL2_POLICY_SHA256)
    r1 = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r1.status == "GOAL_VERIFIED" and r1.telemetry["model2_policy"]["fallback_classification"] == "ARTIFACT_FALLBACK" and r1.telemetry["model2_policy"]["load_failure"] == "MISSING_MODEL_ARTIFACT"

    # Fault 2: Corrupt JSON (matching SHA pin so parser executes) -> CORRUPTED_WEIGHTS
    import hashlib
    bad_json = tmp_path / "corrupt.json"
    bad_bytes = b"{not valid json"
    bad_json.write_bytes(bad_bytes)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(bad_json))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", hashlib.sha256(bad_bytes).hexdigest())
    r2 = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r2.status == "GOAL_VERIFIED" and r2.telemetry["model2_policy"]["fallback_classification"] == "ARTIFACT_FALLBACK" and r2.telemetry["model2_policy"]["load_failure"] == "CORRUPTED_WEIGHTS"

    # Fault 3: SHA-256 mismatch -> CHECKSUM_MISMATCH
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(rel98_path))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "0" * 64)
    r3 = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r3.status == "GOAL_VERIFIED" and r3.telemetry["model2_policy"]["load_failure"] == "CHECKSUM_MISMATCH"

    # Fault 4: Incompatible feature schema -> INCOMPATIBLE_FEATURE_SCHEMA
    bad_schema_p = tmp_path / "bad_schema.json"
    bad_schema_art = copy.deepcopy(rel98_art)
    bad_schema_art["feature_schema"] = "construction-policy-features/999"
    bad_schema_bytes = json.dumps(bad_schema_art).encode("utf-8")
    bad_schema_p.write_bytes(bad_schema_bytes)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(bad_schema_p))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", hashlib.sha256(bad_schema_bytes).hexdigest())
    r4 = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r4.status == "GOAL_VERIFIED" and r4.telemetry["model2_policy"]["load_failure"] == "INCOMPATIBLE_FEATURE_SCHEMA"

    # Fault 5: Invalid beta -> INVALID_POLICY_BETA
    monkeypatch.delenv("AXO_MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_SHA256", raising=False)
    monkeypatch.setenv("AXO_MODEL2_POLICY_BETA", "-0.5")
    r5 = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r5.status == "GOAL_VERIFIED" and r5.telemetry["model2_policy"]["load_failure"] == "INVALID_POLICY_BETA"

    # Fault 6: Unknown profile -> INVALID_POLICY_PROFILE
    monkeypatch.delenv("AXO_MODEL2_POLICY_BETA", raising=False)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unknown_experimental_profile")
    r6 = P.plan_for_advisor_mode(planner, "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r6.status == "GOAL_VERIFIED" and r6.telemetry["model2_policy"]["load_failure"] == "INVALID_POLICY_PROFILE"

    # Multi-candidate distance_point_plane goal on square pyramid so PolicyGuide evaluates >=2 candidates
    m_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    sq_pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(3)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(2), Fraction(2), Fraction(0)),
        "D": E.Vec3(Fraction(0), Fraction(2), Fraction(0)),
    }
    sq_poly = SEC.Polyhedron((sq_pts["S"], sq_pts["A"], sq_pts["B"], sq_pts["C"], sq_pts["D"]), ((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)))
    sq_fr = InitialGeometryFrame(case_id="sq_multi", problem_text="Cho chóp S.ABCD.", length_unit="a", chart_metric=m_id, chart_metric_strs=m_s, points=sq_pts, lines={}, segments={}, planes={}, polyhedron=sq_poly, given_relations=(), source_fact_refs={"solid": ("s1",)}, pending_constructions=())
    sq_gs = (OP.GoalSpec("distance_point_plane", {"point": "C", "plane": ["S", "A", "B"]}, "a"),)

    # Fault 7: Runtime non-finite score fault inside PolicyGuide -> POLICY_DISABLED / NON_FINITE_SCORES, M0 solves locally
    pol_ok = P.load_policy_artifact(rel98_path, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)
    nan_art = copy.deepcopy(pol_ok.artifact)
    nan_art["weights"]["b"] = math.nan
    pol_nan = P.ConstructionPolicy(artifact=nan_art, file_sha256="nan_test")
    g_nan = P.PolicyGuide(policy=pol_nan, beta=0.75, max_failures=1, skip_single_candidate=False)
    r7 = planner.plan(frame=sq_fr, goal_specs=sq_gs, budget=SearchBudget(max_plans=3), policy_guide=g_nan)
    assert r7.status == "GOAL_VERIFIED" and g_nan.disabled_reason == "NON_FINITE_SCORES"

    # Fault 8: Calibrated low-confidence / high-margin local per-state skip -> skipped_calls > 0, zero full restart
    g_skip = P.PolicyGuide(policy=pol_ok, beta=0.75, skip_single_candidate=True, confidence_min_margin=999.0, calibrated_adaptive_gate=True)
    r8 = planner.plan(frame=sq_fr, goal_specs=sq_gs, budget=SearchBudget(max_plans=3), policy_guide=g_skip)
    assert r8.status == "GOAL_VERIFIED" and g_skip.skipped_calls > 0 and "policy_fallback" not in r8.telemetry

    # Fault 9: Budget exhaustion (NO_PLAN_FOUND_WITHIN_BUDGET) on guided phase -> FULL_REQUEST_M0_FALLBACK
    class _ExhaustPlanner:
        def plan(self, **kw):
            from app.simulation.construction.planner import DynamicPlannerResult
            if kw.get("policy_guide") is not None:
                return DynamicPlannerResult(planner_version="v2", status="NO_PLAN_FOUND_WITHIN_BUDGET", case_id="c", plans=(), failure_code="NO_PLAN_FOUND_WITHIN_BUDGET", failure_detail="exhausted", telemetry={"expanded_states": 5})
            return DynamicConstructionPlanner(mode="v2").plan(frame=kw["frame"], goal_specs=kw["goal_specs"], budget=kw["budget"])

    g_ok = P.PolicyGuide(policy=pol_ok, beta=0.75)
    r9 = P.plan_with_policy_fallback(_ExhaustPlanner(), policy_guide=g_ok, frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r9.status == "GOAL_VERIFIED" and r9.telemetry["policy_fallback"]["reason"] == "GUIDED_SEARCH_EXHAUSTED_BUDGET"
    # Verify plan_for_advisor_mode wrapper classifies full-request restart cleanly too
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")
    monkeypatch.delenv("AXO_MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_SHA256", raising=False)
    r9b = P.plan_for_advisor_mode(_ExhaustPlanner(), "trained_policy", frame=frame, goal_specs=goals, budget=SearchBudget(max_plans=1))
    assert r9b.status == "GOAL_VERIFIED" and r9b.telemetry["model2_policy"]["fallback_classification"] == "FULL_REQUEST_M0_FALLBACK"
