# -*- coding: utf-8 -*-
"""Comprehensive test suite for Session 2 production package `app.simulation.construction`."""
from __future__ import annotations

import ast
import glob
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.simulation.construction import (
    DYNAMIC_PLANNER_V2_VERSION,
    EXACT_VERIFIER_V2_VERSION,
    MODEL2_STRATEGY_SCHEMA,
)
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.graph import (
    ERR_CYCLIC,
    ERR_DUPLICATE_GEOM,
    ERR_INVALID_REF,
    ERR_MISSING_PRECOND,
    ERR_UNVERIFIED,
    ConstructionNode,
    ConstructionProofGraph,
    project_to_presentation_graph,
    validate_construction_graph,
)
from app.simulation.construction.integration import (
    resolve_dynamic_construction_mode,
    run_with_dynamic_construction_mode,
)
from app.simulation.construction.invariance import (
    graph_structural_isomorphism_signature,
    permute_pending_frame,
    relabel_frame_and_goal,
    scale_frame,
    transform_basis_frame,
    translate_frame,
)
from app.simulation.construction.model2_advisor import (
    DeterministicModel2BaselineSelector,
    DeterministicStrategyAdvisor,
    LocalLlamaModel2Advisor,
    PedagogicalFeatureRankerAdvisor,
    build_model2_observation,
    validate_model2_action,
    validate_strategy_proposal,
)
from app.simulation.construction.operators import OPERATOR_SPECS, GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import (
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    validate_multiplan_switching,
    validate_presentation_step_graph,
)
from app.simulation.construction.state import PendingConstruction, build_initial_frame
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E
from app.simulation.geometry_functions import registry


def _cuboid_frame(*, pending=None, case_id="t_cuboid"):
    text = (
        "Cho hình hộp chữ nhật ABCD.A'B'C'D' có AB = a, AD = 2a, AA' = 2a."
    )
    solid_spec = {
        "fact_id": "s1",
        "solid_name": "ABCD.A'B'C'D'",
        "solid_type": "prism",
        "right": True,
        "base_vertices": ["A", "B", "C", "D"],
        "top_vertices": ["A'", "B'", "C'", "D'"],
        "quote": "Cho hình hộp chữ nhật ABCD.A'B'C'D'",
    }
    premises = [
        {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["A", "B", "C", "D"], "quotes": ["Cho hình hộp chữ nhật ABCD.A'B'C'D'"]},
        {"id": "l1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
        {"id": "l2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "D"], "value": "2a", "quotes": ["AD = 2a"]},
        {"id": "l3", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "A'"], "value": "2a", "quotes": ["AA' = 2a"]},
    ]
    return build_initial_frame(
        case_id=case_id,
        problem_text=text,
        solid_spec=solid_spec,
        chart_premises=premises,
        pending_constructions=pending or [],
        length_unit="a",
    )


def _right_tri_pyramid_frame(*, pending=None, case_id="t_tri"):
    text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "cạnh bên SA vuông góc với (ABC), SA = 2a."
    )
    solid_spec = {
        "fact_id": "s1",
        "solid_name": "S.ABC",
        "solid_type": "pyramid",
        "apex": "S",
        "base_vertices": ["A", "B", "C"],
        "quote": "Cho hình chóp S.ABC",
    }
    premises = [
        {"id": "p1", "role": "premise", "kind": "right_angle", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông tại B"]},
        {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
        {"id": "p3", "role": "premise", "kind": "length", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
        {"id": "p4", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc với (ABC)"]},
        {"id": "p5", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["SA = 2a"]},
    ]
    return build_initial_frame(
        case_id=case_id,
        problem_text=text,
        solid_spec=solid_spec,
        chart_premises=premises,
        pending_constructions=pending or [],
        length_unit="a",
    )


def _reg_sq_pyramid_frame(*, pending=None, case_id="t_reg_sq"):
    text = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng a, cạnh bên bằng 2a."
    solid_spec = {
        "fact_id": "s1",
        "solid_name": "S.ABCD",
        "solid_type": "pyramid",
        "regular": True,
        "apex": "S",
        "base_vertices": ["A", "B", "C", "D"],
        "quote": "Cho hình chóp tứ giác đều S.ABCD",
    }
    premises = [
        {"id": "l1", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["cạnh đáy bằng a"]},
        {"id": "l2", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["cạnh bên bằng 2a"]},
    ]
    return build_initial_frame(
        case_id=case_id,
        problem_text=text,
        solid_spec=solid_spec,
        chart_premises=premises,
        pending_constructions=pending or [],
        length_unit="a",
    )


def test_package_import_isolation_and_registry_backing():
    pkg_dir = Path(__file__).resolve().parents[2] / "app" / "simulation" / "construction"
    py_files = sorted(glob.glob(str(pkg_dir / "*.py")))
    assert len(py_files) >= 13
    for fpath in py_files:
        src = Path(fpath).read_text(encoding="utf-8")
        tree = ast.parse(src, filename=fpath)
        for node in ast.walk(tree):
            mods = []
            if isinstance(node, ast.Import):
                mods = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                mods = [node.module or ""]
            for m in mods:
                assert not m.startswith("experimental"), f"Forbidden experimental import {m} in {fpath}"
                if not fpath.endswith("integration.py"):
                    assert not m.startswith("app.ai"), f"Forbidden app.ai import {m} in {fpath}"

    for op_id, spec in OPERATOR_SPECS.items():
        if spec.registry_backing == "EXISTS_IN_REGISTRY_33":
            assert spec.registry_function_id is not None, f"{op_id} missing registry_function_id"
            assert spec.registry_function_id in registry.REGISTRY, f"{spec.registry_function_id} not in /33 REGISTRY"


def test_post_freeze_v2_bug_fixes_alias_and_pre_bfs():
    dp = DynamicConstructionPlanner(mode="v2")

    # H44: coincident midpoints O1, O2 -> point_distance == "0"
    f44 = _cuboid_frame(
        case_id="H44",
        pending=[
            PendingConstruction("p1", "op.midpoint_segment", "O1", {"a": "A", "b": "C"}),
            PendingConstruction("p2", "op.midpoint_segment", "O2", {"a": "B", "b": "D"}),
        ],
    )
    r44 = dp.plan(frame=f44, goal_spec=GoalSpec("point_distance", {"a": "O1", "b": "O2"}, "a"))
    assert r44.status == "GOAL_VERIFIED"
    assert r44.best_plan is not None
    assert r44.best_plan.answer == "0"
    assert r44.best_plan.verification_report.passed

    # HN05: coincident segment length -> DEGENERATE_CONSTRUCTION
    rn05 = dp.plan(frame=f44, goal_spec=GoalSpec("segment_length", {"a": "O1", "b": "O2"}, "a"))
    assert rn05.status == "DEGENERATE_CONSTRUCTION"

    # H17: midpoint O_ac colliding with given center O in regular square pyramid
    f17 = _reg_sq_pyramid_frame(
        case_id="H17",
        pending=[PendingConstruction("p_o", "op.midpoint_segment", "O_ac", {"a": "A", "b": "C"})],
    )
    r17 = dp.plan(frame=f17, goal_spec=GoalSpec("distance_point_line", {"point": "O_ac", "line": ["S", "D"]}, "a"))
    assert r17.status == "GOAL_VERIFIED"
    assert r17.best_plan is not None
    assert r17.best_plan.answer == "a√7/4"
    assert r17.best_plan.verification_report.passed

    # HN04: missing undeclared operand -> MISSING_PRECONDITION
    f_clean = _cuboid_frame(case_id="HN04")
    rn04 = dp.plan(frame=f_clean, goal_spec=GoalSpec("segment_length", {"a": "A", "b": "Z_MISSING"}, "a"))
    assert rn04.status == "MISSING_PRECONDITION"
    assert rn04.failure_code == "MISSING_PRECONDITION"

    # HN13/HN14: unsupported goal_kind -> pre-BFS UNSUPPORTED_OPERATOR
    rn13 = dp.plan(frame=f_clean, goal_spec=GoalSpec("ellipsoid_volume", {"solid": "ABCD.A'B'C'D'"}, "a"))
    assert rn13.status == "UNSUPPORTED_OPERATOR"
    assert rn13.telemetry["expanded_states"] == 0


def test_multigoal_union_closure_and_prism_volume():
    dp = DynamicConstructionPlanner(mode="v2")

    # Prism solid_volume
    f_prism = _cuboid_frame(case_id="prism_vol")
    r_vol = dp.plan(
        frame=f_prism,
        goal_spec=GoalSpec("solid_volume", {"base": ["A", "B", "C", "D"], "top_vertices": ["A'", "B'", "C'", "D'"]}, "a"),
    )
    assert r_vol.status == "GOAL_VERIFIED"
    assert r_vol.best_plan is not None
    assert r_vol.best_plan.answer == "4a³"
    assert r_vol.best_plan.verification_report.passed

    # Multi-goal planning (distance + segment_length)
    f_tri = _right_tri_pyramid_frame(case_id="multi_goal")
    g1 = GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a")
    g2 = GoalSpec("segment_length", {"a": "S", "b": "C"}, "a")
    r_mg = dp.plan(frame=f_tri, goal_specs=(g1, g2))
    assert r_mg.status == "GOAL_VERIFIED"
    assert r_mg.best_plan is not None
    assert len(r_mg.best_plan.proof_graph.goal_node_ids) == 2
    assert r_mg.best_plan.answers == {"q1": "2a√5/5", "q2": "3a"}
    assert r_mg.best_plan.verification_report.passed


def test_l0_l4_mutation_rejections_and_invariance():
    dp = DynamicConstructionPlanner(mode="v2")
    frame = _right_tri_pyramid_frame(case_id="inv_base")
    goal = GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a")
    res = dp.plan(frame=frame, goal_spec=goal, budget=SearchBudget(max_plans=2))
    assert res.status == "GOAL_VERIFIED"
    bp = res.best_plan
    assert bp is not None
    assert len(res.plans) >= 2
    pg = bp.proof_graph
    scene = compile_proof_graph_to_scene3d(frame, pg, bp.presentation_graph)
    assert verify_full_proof_and_scene(pg, frame.chart_metric, scene3d=scene, strict_node_replay=True).passed

    # Mutate 1: UNVERIFIED node
    bad_nodes = tuple(
        replace(n, verification_status="UNVERIFIED") if n.node_type == "CONSTRUCTION" else n
        for n in pg.nodes
    )
    rep1 = verify_full_proof_and_scene(replace(pg, nodes=bad_nodes), frame.chart_metric)
    assert not rep1.passed and rep1.failure_code == ERR_UNVERIFIED

    # Mutate 2: Invalid object_ref in node
    first_c = next(i for i, n in enumerate(pg.nodes) if n.node_type == "CONSTRUCTION")
    mut_ref_nodes = list(pg.nodes)
    mut_ref_nodes[first_c] = replace(mut_ref_nodes[first_c], object_refs=(*mut_ref_nodes[first_c].object_refs, "NONEXISTENT_REF"))
    dag_rep = validate_construction_graph(replace(pg, nodes=tuple(mut_ref_nodes)))
    assert not dag_rep.valid and ERR_INVALID_REF in dag_rep.failure_codes

    # Mutate 3: Cyclic dependency
    cyc_nodes = list(pg.nodes)
    cyc_nodes[0] = replace(cyc_nodes[0], dependency_ids=(cyc_nodes[-1].node_id,))
    rep_cyc = verify_full_proof_and_scene(replace(pg, nodes=tuple(cyc_nodes)), frame.chart_metric)
    assert not rep_cyc.passed and rep_cyc.failure_code == ERR_CYCLIC

    # Mutate 4: Tampered answer in GOAL
    bad_goal_nodes = tuple(
        replace(n, geometry_context={**n.geometry_context, "answer": "999a"}) if n.node_type == "GOAL" else n
        for n in pg.nodes
    )
    rep_ans = verify_full_proof_and_scene(replace(pg, nodes=bad_goal_nodes), frame.chart_metric)
    assert not rep_ans.passed

    # Geometric invariances: translation, GL(3) shear with Gram covariance, scaling, relabeling
    f_tr = translate_frame(frame, E.Vec3(Fraction(3), Fraction(-2), Fraction(5)))
    assert dp.plan(frame=f_tr, goal_spec=goal).best_plan.answer == "2a√5/5"

    shear = (
        (Fraction(1), Fraction(1, 2), Fraction(0)),
        (Fraction(0), Fraction(1), Fraction(1, 3)),
        (Fraction(0), Fraction(0), Fraction(2)),
    )
    f_gl = transform_basis_frame(frame, shear, suffix="gl3")
    r_gl = dp.plan(frame=f_gl, goal_spec=goal)
    assert r_gl.best_plan.answer == "2a√5/5"
    # `transform_basis_frame` re-derives every incidence/perpendicularity from coordinates, the hand-built base frame
    # lists only some (38 vs 45 relations); compare the shear against the identity image so only the shear differs.
    identity = tuple(tuple(Fraction(int(i == j)) for j in range(3)) for i in range(3))
    pg_id = dp.plan(frame=transform_basis_frame(frame, identity, suffix="id"), goal_spec=goal).best_plan.proof_graph
    assert graph_structural_isomorphism_signature(r_gl.best_plan.proof_graph) == graph_structural_isomorphism_signature(pg_id)

    f_sc, g_sc = scale_frame(frame, goal, Fraction(2), new_unit="cm")
    assert dp.plan(frame=f_sc, goal_spec=g_sc).best_plan.answer == "4cm√5/5"

    f_rel, g_rel = relabel_frame_and_goal(frame, goal, {"S": "P", "A": "Q", "B": "R", "C": "T"})
    assert dp.plan(frame=f_rel, goal_spec=g_rel).best_plan.answer == "2a√5/5"

    f_perm = permute_pending_frame(_cuboid_frame(pending=[
        PendingConstruction("p1", "op.midpoint_segment", "M", {"a": "A", "b": "B"}),
        PendingConstruction("p2", "op.midpoint_segment", "N", {"a": "C", "b": "D"}),
    ]))
    assert len(f_perm.pending_constructions) == 2


def test_source_gate_bridge_and_controlled_integration_modes():
    good_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
    )
    good_payload = {
        "schema": "typed-facts/2",
        "facts": [
            {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
            {"id": "f1", "kind": "right_angle", "role": "premise", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông tại B"]},
            {"id": "f2", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
            {"id": "f3", "kind": "length", "role": "premise", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
            {"id": "f4", "kind": "perpendicular", "role": "premise", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc với (ABC)"]},
            {"id": "f5", "kind": "length", "role": "premise", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["SA = 2a"]},
            {"id": "q1", "kind": "question", "role": "question", "quantity": "distance", "points_a": ["A"], "points_b": ["S", "B", "C"], "quotes": ["Tính khoảng cách từ A đến (SBC)"]},
        ],
    }

    # Forged quote MUST be refused by Source Gate
    bad_payload = {
        **good_payload,
        "facts": [good_payload["facts"][0], {**good_payload["facts"][1], "quotes": ["QUOTE_KHONG_TON_TAI"]}, *good_payload["facts"][2:]],
    }
    refused = bridge_verified_facts_to_construction_input(case_id="forged", problem_text=good_text, raw_facts_payload=bad_payload)
    assert not refused.accepted and refused.source_gate_status == "REFUSED"

    # Controlled modes
    assert resolve_dynamic_construction_mode(None) == "experimental"
    assert resolve_dynamic_construction_mode("off") == "off"
    res_off = run_with_dynamic_construction_mode(case_id="m_off", problem_text=good_text, raw_facts_payload=good_payload, mode="off")
    assert res_off["served_by"] == "LEGACY_PRODUCT_PIPELINE"

    res_sh = run_with_dynamic_construction_mode(case_id="m_sh", problem_text=good_text, raw_facts_payload=good_payload, mode="shadow")
    assert res_sh["served_by"] == "LEGACY_PRODUCT_PIPELINE"
    assert res_sh["shadow_receipt"]["dynamic_l0_l4_verified"] is True
    assert res_sh["shadow_receipt"]["answers_match"] is True

    res_exp = run_with_dynamic_construction_mode(case_id="m_exp", problem_text=good_text, raw_facts_payload=good_payload, mode="experimental")
    assert res_exp["served_by"] == "DYNAMIC_CONSTRUCTION_PLANNER_V2"
    assert res_exp["answer"] == "2a√5/5"
    assert res_exp["multiplan_bundle"]["plans_count"] >= 2

    res_fb = run_with_dynamic_construction_mode(
        case_id="m_fb",
        problem_text=good_text,
        raw_facts_payload=good_payload,
        mode="experimental",
        force_experimental_failure=True,
    )
    assert res_fb["served_by"] == "SAFE_VERIFIED_LEGACY_FALLBACK" and res_fb["fallback_used"] is True


def test_model2_security_gates_and_fastapi_endpoints(monkeypatch):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")  # experimental routes are off (404) by default
    dp = DynamicConstructionPlanner(mode="v2")
    frame = _right_tri_pyramid_frame(case_id="m2_sec")
    res = dp.plan(
        frame=frame,
        goal_spec=GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        budget=SearchBudget(max_plans=2),
        advisor=PedagogicalFeatureRankerAdvisor(),
        advisory_context={"pedagogical_preference": "synthetic_pedagogical"},
    )
    assert res.status == "GOAL_VERIFIED"
    assert res.telemetry["advisory_telemetry"]["accepted"] is True
    # Answers remain exact & invariant regardless of pedagogical plan order
    assert res.best_plan.answer == "2a√5/5"
    bundle = compile_multiplan_scene3d_bundle(frame, res.plans)
    assert bundle["multiplan_validation"]["valid"]
    assert validate_presentation_step_graph(res.best_plan.proof_graph, res.best_plan.presentation_graph)["valid"]

    # Security boundaries on strategy proposal
    bad_strat = validate_strategy_proposal(
        {"schema_version": MODEL2_STRATEGY_SCHEMA, "ranked_indices": [1, 2], "override_answer": "99a"},
        valid_plan_ranks={1, 2},
    )
    assert not bad_strat["accepted"] and bad_strat["reason_code"] == "MODEL2_SECURITY_BOUNDARY_VIOLATION"

    out_of_set = validate_strategy_proposal(
        {"schema_version": MODEL2_STRATEGY_SCHEMA, "ranked_indices": [1, 99], "selected_plan_rank": 99},
        valid_plan_ranks={1, 2},
    )
    assert not out_of_set["accepted"]

    # Security boundaries on Model2Action
    obs0 = build_model2_observation(
        proof_graph=res.best_plan.proof_graph,
        presentation_graph=res.best_plan.presentation_graph,
        completed_step_ids=(),
        requested_goal={"goal_kind": "distance_point_plane"},
    )
    mut_dec = validate_model2_action(obs0, res.best_plan.presentation_graph, {"action_id": "reveal::pstep_0", "mutate_coordinates": [0, 0, 9]})
    assert not mut_dec.accepted and mut_dec.reason_code == "MODEL2_SECURITY_BOUNDARY_VIOLATION"
    dep_dec = validate_model2_action(obs0, res.best_plan.presentation_graph, {"action_id": "reveal::pstep_1", "step_id": "pstep_1"})
    assert not dep_dec.accepted and dep_dec.reason_code == "MODEL2_DEPENDENCY_VIOLATION"

    # LocalLlama fail-closed fallback on dead port
    dead_llm = LocalLlamaModel2Advisor(base_url="http://127.0.0.1:19999", timeout_s=0.3)
    fb_step = dead_llm.propose_next_step(observation=obs0, presentation_graph=res.best_plan.presentation_graph)
    assert fb_step["accepted"] is True and fb_step["fallback_used"] is True and fb_step["step_id"] == "pstep_0"

    # FastAPI endpoints via TestClient
    client = TestClient(app)
    good_text = (
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
        "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
    )
    good_payload = {
        "schema": "typed-facts/2",
        "facts": [
            {"id": "s1", "kind": "solid", "role": "premise", "solid": "S.ABC", "solid_type": "pyramid", "quotes": ["Cho hình chóp S.ABC"]},
            {"id": "f1", "kind": "right_angle", "role": "premise", "at": "B", "points": ["A", "C"], "quotes": ["đáy ABC là tam giác vuông tại B"]},
            {"id": "f2", "kind": "length", "role": "premise", "measure": "segment", "points": ["A", "B"], "value": "a", "quotes": ["AB = a"]},
            {"id": "f3", "kind": "length", "role": "premise", "measure": "segment", "points": ["B", "C"], "value": "2a", "quotes": ["BC = 2a"]},
            {"id": "f4", "kind": "perpendicular", "role": "premise", "points_a": ["S", "A"], "points_b": ["A", "B", "C"], "quotes": ["SA vuông góc với (ABC)"]},
            {"id": "f5", "kind": "length", "role": "premise", "measure": "segment", "points": ["S", "A"], "value": "2a", "quotes": ["SA = 2a"]},
            {"id": "q1", "kind": "question", "role": "question", "quantity": "distance", "points_a": ["A"], "points_b": ["S", "B", "C"], "quotes": ["Tính khoảng cách từ A đến (SBC)"]},
        ],
    }
    resp = client.post("/api/simulation/construction/plan", json={
        "case_id": "api_t1",
        "problem_text": good_text,
        "raw_facts_payload": good_payload,
        "max_plans": 2,
    })
    assert resp.status_code == 200
    assert resp.headers.get("cache-control") == "no-store"
    body = resp.json()
    assert body["status"] == "SERVED"
    assert body["answer"] == "2a√5/5"
    assert body["multiplan_bundle"]["plans_count"] == 1
    assert body["multiplan_bundle"].get("deduplicated_isomorphic_count", 0) >= 1
    assert body["multiplan_bundle"].get("raw_plans_count", 0) >= 2

    # Valid step select via endpoint
    sel_ok = client.post("/api/simulation/construction/step/select", json={
        "observation": body["initial_observation"],
        "presentation_graph": body["presentation_graph"],
        "advisor_mode": "feature_ranker",
    })
    assert sel_ok.status_code == 200
    assert sel_ok.json()["action"]["step_id"] == "pstep_0"

    # Security boundary via endpoint
    sel_bad = client.post("/api/simulation/construction/step/select", json={
        "observation": body["initial_observation"],
        "presentation_graph": body["presentation_graph"],
        "proposed_action": {"action_id": "reveal::pstep_0", "override_answer": "0"},
    })
    assert sel_bad.status_code == 422
    assert sel_bad.json()["reason_code"] == "MODEL2_SECURITY_BOUNDARY_VIOLATION"

    # Source Gate forged quote via endpoint
    forged_resp = client.post("/api/simulation/construction/plan", json={
        "case_id": "api_forged",
        "problem_text": good_text,
        "raw_facts_payload": {
            **good_payload,
            "facts": [good_payload["facts"][0], {**good_payload["facts"][1], "quotes": ["KHONG_CO"]}, *good_payload["facts"][2:]],
        },
    })
    assert forged_resp.status_code == 422


def test_analyze_text_dynamic_construction_endpoint(monkeypatch):
    monkeypatch.setenv("AXO_CONSTRUCTION_ROUTES", "open")  # experimental routes are off (404) by default
    from app.simulation.construction.model2_advisor import resolve_model2_advisor_mode

    monkeypatch.setenv("ALLOW_LIVE_AI", "0")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    assert resolve_dynamic_construction_mode(None) == "experimental"
    assert resolve_dynamic_construction_mode("off") == "off"
    assert resolve_model2_advisor_mode(None) == "trained_policy"
    assert resolve_model2_advisor_mode("off") == "off"

    client = TestClient(app)

    # 1. Valid multi-plan Vietnamese text -> 200 SERVED with Scene3D + alternative_plans
    ok_resp = client.post("/api/simulation/construction/analyze-text", json={
        "problem_text": (
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
            "SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC)."
        ),
        "max_plans": 3,
    })
    assert ok_resp.status_code == 200
    assert ok_resp.headers.get("cache-control") == "no-store"
    ok_body = ok_resp.json()
    assert ok_body["status"] == "SERVED"
    assert ok_body["answer"] == "2a√5/5"
    assert ok_body["multiplan_bundle"]["plans_count"] == 1
    assert ok_body["multiplan_bundle"].get("deduplicated_isomorphic_count", 0) >= 1
    assert ok_body["multiplan_bundle"].get("raw_plans_count", 0) >= 2
    assert ok_body["envelope"]["simulation_id"] == "generic.semantic_program"
    assert len(ok_body["envelope"]["alternative_plans"]) == 1

    # 1b. Genuinely distinct multi-method problem (skew distance) keeps >= 2 distinct serving methods
    skew_resp = client.post("/api/simulation/construction/analyze-text", json={
        "problem_text": (
            "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, "
            "SA vuông góc với đáy và SA = a. Tính khoảng cách giữa hai đường thẳng SA và BC."
        ),
        "max_plans": 3,
    })
    assert skew_resp.status_code == 200
    skew_body = skew_resp.json()
    assert skew_body["status"] == "SERVED"
    assert skew_body["multiplan_bundle"]["plans_count"] >= 2
    assert len(skew_body["envelope"]["alternative_plans"]) >= 2

    # 2. Missing dimension -> 422 fail-closed REFUSED
    miss_resp = client.post("/api/simulation/construction/analyze-text", json={
        "problem_text": (
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, "
            "SA vuông góc với (ABC). Tính khoảng cách từ A đến (SBC)."
        ),
    })
    assert miss_resp.status_code == 422
    miss_body = miss_resp.json()
    assert miss_body["status"] == "REFUSED"
    assert miss_body["failure_code"] == "MISSING_PRECONDITION"
    assert miss_body["envelope"] is None

    # 3. Contradictory premise -> 422 fail-closed REFUSED
    contra_resp = client.post("/api/simulation/construction/analyze-text", json={
        "problem_text": (
            "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, BC = 3a, "
            "SA vuông góc với (ABC), SA = a. Tính thể tích khối chóp S.ABC."
        ),
    })
    assert contra_resp.status_code == 422
    contra_body = contra_resp.json()
    assert contra_body["status"] == "REFUSED"
    assert contra_body["failure_code"] == "CONTRADICTORY_CONSTRAINTS"

    # 4. Unsupported curved solid -> 422 fail-closed REFUSED
    curved_resp = client.post("/api/simulation/construction/analyze-text", json={
        "problem_text": "Cho hình nón có bán kính đáy r = a và chiều cao h = 2a. Tính thể tích khối nón.",
    })
    assert curved_resp.status_code == 422
    assert curved_resp.json()["status"] == "REFUSED"


def test_phase8_bridge_span_merging_four_vertex_plane_and_existing_meet_angle():
    """Verify overlapping premise quotes, 4-vertex base planes, and existing midpoint intersection in angle_line_plane."""
    from app.ai import function_route
    from app.ai.local_geometry_parser import parse_geometry_problem_locally
    from app.simulation.construction.integration import verified_construction_for_served_result
    from app.simulation.geometry_functions.typed_fact_next_bridge import bridge_v2

    # 1. Overlapping premise quotes (regular pyramid + height) preserves O2 premise-only invariance
    t_reg = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6 và chiều cao bằng 4. Tính thể tích khối chóp S.ABCD."
    t_reg_alt_goal = "Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 6 và chiều cao bằng 4. Tính góc giữa SC và (ABCD)."
    p1 = parse_geometry_problem_locally(t_reg)
    p2 = parse_geometry_problem_locally(t_reg_alt_goal)
    br1 = bridge_verified_facts_to_construction_input(case_id="reg1", problem_text=t_reg, raw_facts_payload=p1.payload)
    br2 = bridge_verified_facts_to_construction_input(case_id="reg2", problem_text=t_reg_alt_goal, raw_facts_payload=p2.payload)
    assert br1.accepted and br2.accepted and br1.frame is not None and br2.frame is not None
    assert br1.frame.points == br2.frame.points
    assert br1.frame.chart_metric_strs == br2.frame.chart_metric_strs

    # 2. Existing midpoint M lying on line SM and plane (ABCD) does not trigger DUPLICATE_GEOMETRIC_CONSTRUCTION
    t_mid = "Cho hình chóp S.ABCD có đáy là hình chữ nhật, AB = 2, AD = 4, SA ⊥ (ABCD), SA = 3. Gọi M là trung điểm AD. Tính góc giữa SM và mặt phẳng (ABCD)."
    pm = parse_geometry_problem_locally(t_mid)
    kq = function_route.run_fact_route(t_mid, bridge_v2(pm.payload))
    assert kq.status == "SERVED"
    dc = verified_construction_for_served_result(
        raw_facts_payload=pm.parsed_contract or pm.payload,
        problem_text=t_mid,
        authority=kq,
        case_id="p8_existing_meet",
        mode="experimental",
    )
    assert dc["status"] == "ATTACHED", dc

