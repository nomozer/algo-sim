# -*- coding: utf-8 -*-
"""Cycle 2 verification: V3 semantic feature adapter, H2 coverage, H6 dead-end audit, G4-G6 soundness & route parity."""
from __future__ import annotations

import copy
from fractions import Fraction
import json
from pathlib import Path
import sys
from typing import Any

import pytest

from app.ai import adapter4_route
from app.simulation.construction import integration as I, operators as OP, policy as P
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.objects import CurvedSolidWitness
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.state import InitialGeometryFrame, make_initial_search_state
from app.simulation.geometry import exact as E, metric as M


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import dcp_eval_core as DC  # noqa: E402

MANIFEST_PATH = (
    REPO_ROOT
    / "backend/tests/fixtures/planning/cross-session-verified-learning"
    / "manifests/ss1_verified_payload_manifest.json"
)
LOCKED_CKPT_MANIFEST = (
    REPO_ROOT
    / "backend/tests/fixtures/planning/structural-generalization-confidence"
    / "manifests/locked_checkpoints_manifest.json"
)


def _load_manifest_by_id() -> dict[str, dict[str, Any]]:
    data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    return {str(rec["source_case_id"]): rec for rec in data["records"]}


def _load_rel98_or_ms() -> tuple[P.ConstructionPolicy, P.ConstructionPolicy]:
    pol_ms = P.load_policy_artifact(REPO_ROOT / "backend" / P.MS_V1_MODEL2_POLICY_PATH, expected_sha256=P.MS_V1_MODEL2_POLICY_SHA256)
    lm = json.loads(LOCKED_CKPT_MANIFEST.read_text(encoding="utf-8"))
    r98_entry = lm["amocl_checkpoints_5"]["Unified_V5_rel98_linear"]
    try:
        pol_rel98 = DC.load_locked_policy(r98_entry)
    except P.PolicyLoadError:  # research checkpoint: only where the research store is mounted
        pol_rel98 = pol_ms
    return pol_rel98, pol_ms


def test_v2_pin_preservation_and_h2_feature_coverage_35_ops_40_goals() -> None:
    assert P.V2_FROZEN_OPERATOR_COUNT == 33
    assert P.V2_FROZEN_GOAL_COUNT == 30
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"

    pol_rel98, _ = _load_rel98_or_ms()
    cov = P.audit_policy_feature_coverage(pol_rel98)
    assert cov["total_operators"] == 38
    assert cov["covered_operators"] == 38
    assert cov["total_goal_kinds"] == 43
    assert cov["covered_goal_kinds"] == 43
    assert cov["uncovered_operators"] == []
    assert cov["uncovered_goal_kinds"] == []
    assert cov["zero_silent_mapping_verified"] is True

    by_id = _load_manifest_by_id()
    # Check V3 operators extract non-zero semantic features (no silent zero vector)
    rec_cone = by_id["P4_C4_CONE_CIRCUM_EXPLICIT_CENTER"]
    br_cone = bridge_verified_facts_to_construction_input(case_id="h2_cone", problem_text=rec_cone["original_problem_text"], raw_facts_payload=rec_cone["verified_typed_facts"])
    assert br_cone.accepted and br_cone.frame is not None
    st_cone = make_initial_search_state(br_cone.frame)
    cand_cone = {
        "operator_id": "op.circumscribed_sphere_cone",
        "inputs": {"curved_solid": next(iter(br_cone.frame.curved_solids))},
        "params": {},
        "pending_id": None,
        "origin": "DERIVED_OBJECT",
        "goal_kind": br_cone.goal_specs[0].goal_kind,
    }
    vecs = P.candidate_features_v6_batch(
        st_cone,
        br_cone.frame.chart_metric,
        br_cone.goal_specs,
        list(br_cone.goal_specs),
        [cand_cone],
        state_heuristic=1.0,
    )
    assert len(vecs) == 1
    v6 = vecs[0]
    assert v6[P.V6_FEATURE_INDEX["cat=sphere"]] == 1.0
    assert v6[P.V6_FEATURE_INDEX["g1_cand_rel_overlaps_unmet_goal"]] == 1.0
    assert v6[P.V6_FEATURE_INDEX["g2_novel_rel_for_inputs"]] == 1.0
    assert v6[P.V6_FEATURE_INDEX["g4_op_estimated_cost_norm"]] > 0.0
    assert all(P._V2_OP_IDX.get("op.circumscribed_sphere_cone") is None for _ in [0])
    assert all(v6[i] == 0.0 for i in range(len(P.V2_OPERATOR_IDS)))

    # Verify unknown/unsupported operator NEVER silently succeeds with zero vector
    guide = P.PolicyGuide(policy=pol_rel98, fast_linear_scoring=True, enforce_trained_domain_guard=False)
    bad_cand = {"operator_id": "op.unregistered_imaginary_op", "inputs": {}, "params": {}, "goal_kind": "solid_volume"}
    offsets = guide.offsets_for_candidates(
        st_cone,
        br_cone.frame.chart_metric,
        br_cone.goal_specs,
        list(br_cone.goal_specs),
        [bad_cand],
        state_heuristic=1.0,
    )
    assert offsets is None
    assert guide.skip_reasons.get("out_of_semantic_feature_domain", 0) >= 1


def test_h6_strict_dead_end_vs_bounded_unresolved_classification() -> None:
    # Bounded cutoff (budget or depth truncation or unexplored branches) MUST NOT emit PROVEN_DEAD_END
    lbl1, meta1 = P.classify_continuation_outcome(
        status="NO_SOLUTION",
        verified_solved=False,
        rejected_invalid=False,
        exhaustive_search_completed=False,
        unexplored_branches=2,
    )
    assert lbl1 == "BOUNDED_UNRESOLVED"
    assert meta1["proven_dead_end"] is False
    assert meta1["eligible_for_negative_supervision"] is False

    lbl2, meta2 = P.classify_continuation_outcome(
        status="BUDGET_EXCEEDED",
        verified_solved=False,
        rejected_invalid=False,
        exhaustive_search_completed=True,
        budget_exhausted=True,
    )
    assert lbl2 == "BOUNDED_UNRESOLVED" and meta2["subreason"] == "BUDGET_EXHAUSTED_CONTINUATION"

    # True exhaustive completion or certified algebraic impossibility -> PROVEN_DEAD_END
    lbl3, meta3 = P.classify_continuation_outcome(
        status="NO_SOLUTION",
        verified_solved=False,
        rejected_invalid=False,
        exhaustive_search_completed=True,
        budget_exhausted=False,
        depth_truncated=False,
        unexplored_branches=0,
    )
    assert lbl3 == "PROVEN_DEAD_END" and meta3["proven_dead_end"] is True and meta3["eligible_for_negative_supervision"] is True

    lbl4, meta4 = P.classify_continuation_outcome(
        status="NO_SOLUTION",
        verified_solved=False,
        rejected_invalid=False,
        exhaustive_search_completed=False,
        certified_impossibility_reason="NO_CIRCUMSCRIBED_SPHERE",
    )
    assert lbl4 == "PROVEN_DEAD_END" and meta4["subreason"] == "NO_CIRCUMSCRIBED_SPHERE"


def test_g4_and_g5_certified_rejection_soundness_and_learned_independence() -> None:
    by_id = _load_manifest_by_id()
    planner = DynamicConstructionPlanner(mode="v2")
    pol_rel98, pol_ms = _load_rel98_or_ms()

    # Build adversarial inverted-weight copy of Rel98 to prove Model 2 cannot override depth-0 rejection or validity
    adv_art = copy.deepcopy(pol_rel98.artifact)
    adv_art["weights"]["w"] = [-float(x) for x in adv_art["weights"]["w"]]
    adv_art["weights"]["b"] = -float(adv_art["weights"]["b"])
    adv_art["weights_sha256"] = P.weights_payload_sha256(adv_art)
    pol_adv = P.ConstructionPolicy(artifact=adv_art, file_sha256="adversarial_inverted")

    # 1. Valid curved, multi-solid, and hosted polyhedral frames MUST have 0 false refusals under certified engines
    for pid in ("P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "ENT_MULTI_SOLID", "ENT_HOSTED_INSCRIBED_SPHERE", "P4_C4_HOSTED_POLY_EXPLICIT_CENTER"):
        rec = by_id[pid]
        br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=rec["original_problem_text"], raw_facts_payload=rec["verified_typed_facts"])
        assert br.accepted and br.frame is not None
        eng = P.select_adaptive_m0_engine_v2(br.frame, br.goal_specs, max_plans=3)
        bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES[eng])
        res = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=bd)
        assert res.status == "GOAL_VERIFIED" and res.plans, f"False refusal on {pid}: {res.failure_code}"
        assert res.telemetry.get("certified_early_rejection") is None

    # 2. Impossible cylinder target for curved_circumscribed_sphere_radius -> depth-0 rejection even under adversarial learned weights
    cyl_frame = InitialGeometryFrame(
        case_id="neg_cyl_circ",
        problem_text="Test invalid cylinder circumsphere",
        length_unit="1",
        chart_metric=M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1)))),
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={},
        lines={},
        segments={},
        planes={},
        polyhedron=None,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
        spheres={},
        curved_solids={
            "s1": CurvedSolidWitness(
                kind="cylinder",
                anchor=E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
                apex_or_top=E.Vec3(Fraction(0), Fraction(0), Fraction(4)),
                radius_sq=Fraction(9),
                height_sq=Fraction(16),
            )
        },
    )
    cyl_goals = (OP.GoalSpec("curved_inscribed_sphere_radius", {"curved_solid": "s1"}, "1"),)
    bd_cert = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])

    for pol_obj in (None, pol_rel98, pol_ms, pol_adv):
        if pol_obj is None:
            r = planner.plan(frame=cyl_frame, goal_specs=cyl_goals, budget=bd_cert)
        else:
            g = P.PolicyGuide(policy=pol_obj, beta=0.75, first_plan_only=False, fast_linear_scoring=True, enforce_trained_domain_guard=False)
            r = P.plan_with_policy_fallback(planner, policy_guide=g, frame=cyl_frame, goal_specs=cyl_goals, budget=bd_cert)
        assert r.status != "GOAL_VERIFIED"
        assert r.failure_code in ("NO_INSCRIBED_SPHERE", "NO_CIRCUMSCRIBED_SPHERE", "MISSING_PRECONDITION")
        assert r.telemetry["expanded_states"] == 0
        assert r.telemetry.get("certified_early_rejection") is True


def test_g6_route_parity_and_cache_namespace_isolation(monkeypatch: pytest.MonkeyPatch) -> None:
    by_id = _load_manifest_by_id()
    rec = by_id["P4_C4_CONE_CIRCUM_EXPLICIT_CENTER"]
    pt = rec["original_problem_text"]
    kq = adapter4_route.run_typed_fact_next_v2_route(rec["verified_typed_facts"])
    assert kq.status == "SERVED"

    # Inline vs worker / engine cache namespace isolation checks
    monkeypatch.setenv("CONSTRUCTION_EXECUTION", "inline")
    monkeypatch.setenv("CONSTRUCTION_SEARCH_ENGINE", "optimized-deep-prereq-certified")
    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "v5_shipped")
    ns_a = I.dynamic_cache_policy_suffix()
    out_inline = I.verified_construction_for_served_result(raw_facts_payload=rec["verified_typed_facts"], problem_text=pt, authority=kq, mode="experimental")
    assert out_inline["status"] == "ATTACHED"
    assert out_inline["dynamic_construction"]["answer_agreement"] == "EQUIVALENT"

    monkeypatch.setenv("MODEL2_POLICY_PROFILE", "ms_v1_scoped")
    ns_b = I.dynamic_cache_policy_suffix()
    assert ns_a != ns_b

    monkeypatch.setenv("CONSTRUCTION_EXECUTION", "worker")
    out_worker = I.verified_construction_for_served_result(raw_facts_payload=rec["verified_typed_facts"], problem_text=pt, authority=kq, mode="experimental")
    assert out_worker["status"] == "ATTACHED"
    assert out_worker["dynamic_construction"]["answers"] == out_inline["dynamic_construction"]["answers"]
