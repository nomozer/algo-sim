# -*- coding: utf-8 -*-
"""Cycle 3 unit & property tests: action equivalence, partial-order safety, P75_70 closure, curved labels, and VerificationReplayCache."""
from __future__ import annotations

import copy
from fractions import Fraction
import json
from pathlib import Path
import sys
from typing import Any

import pytest

from app.simulation.construction import policy as P
from app.simulation.construction.bridge import bridge_verified_facts_to_construction_input
from app.simulation.construction.objects import CurvedSolidWitness
from app.simulation.construction.planner import (
    DynamicConstructionPlanner,
    SearchBudget,
    _action_equivalence_key,
    _should_prune_by_partial_order,
)
from app.simulation.construction.presentation_adapter import (
    classify_method_equivalence,
    compile_multiplan_scene3d_bundle,
    compile_proof_graph_to_scene3d,
    validate_student_facing_no_answer_leakage,
)
from app.simulation.construction.state import make_initial_search_state
from app.simulation.construction.verifier import VerificationReplayCache, verify_full_proof_and_scene
from app.simulation.geometry import exact as E


REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = REPO_ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import run_model2_multistep_eval as EV  # noqa: E402


MANIFEST_PATH = (
    REPO_ROOT
    / "backend/tests/fixtures/planning/cross-session-verified-learning"
    / "manifests/ss1_verified_payload_manifest.json"
)


def _load_manifest_by_id() -> dict[str, dict[str, Any]]:
    return {str(r["source_case_id"]): r for r in json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))["records"]}


def test_action_equivalence_key_soundness_and_provenance_isolation() -> None:
    rec = _load_manifest_by_id()["ENT_PYRAMID"]
    br = bridge_verified_facts_to_construction_input(case_id="ae_test", problem_text=rec["original_problem_text"], raw_facts_payload=rec["verified_typed_facts"])
    assert br.accepted and br.frame is not None
    st = make_initial_search_state(br.frame)

    # Commutative unordered pair collapses ONLY when operator, origin, pending_id, and params agree
    c1 = {"operator_id": "op.connect_segment", "inputs": {"a": "S", "b": "A"}, "params": {}, "pending_id": None, "origin": "AUXILIARY_CONSTRUCTION"}
    c2 = {"operator_id": "op.connect_segment", "inputs": {"a": "A", "b": "S"}, "params": {}, "pending_id": None, "origin": "AUXILIARY_CONSTRUCTION"}
    assert _action_equivalence_key(st, c1) == _action_equivalence_key(st, c2)

    # Distinct provenance origin MUST NOT collapse
    c3 = {"operator_id": "op.connect_segment", "inputs": {"a": "A", "b": "S"}, "params": {}, "pending_id": None, "origin": "DERIVED_OBJECT"}
    assert _action_equivalence_key(st, c1) != _action_equivalence_key(st, c3)

    # Asymmetric operators MUST NOT collapse swapped inputs
    ca1 = {"operator_id": "op.divide_segment_ratio", "inputs": {"a": "S", "b": "A"}, "params": {"ratio": "1/3"}, "pending_id": None, "origin": "AUXILIARY_CONSTRUCTION"}
    ca2 = {"operator_id": "op.divide_segment_ratio", "inputs": {"a": "A", "b": "S"}, "params": {"ratio": "1/3"}, "pending_id": None, "origin": "AUXILIARY_CONSTRUCTION"}
    assert _action_equivalence_key(st, ca1) != _action_equivalence_key(st, ca2)

    # Plane through 3 points commutes all permutations cleanly
    p1 = {"operator_id": "op.plane_through_three_points", "inputs": {"a": "S", "b": "A", "c": "B"}, "params": {}, "pending_id": None, "origin": "AUXILIARY_CONSTRUCTION"}
    p2 = {"operator_id": "op.plane_through_three_points", "inputs": {"a": "B", "b": "S", "c": "A"}, "params": {}, "pending_id": None, "origin": "AUXILIARY_CONSTRUCTION"}
    assert _action_equivalence_key(st, p1) == _action_equivalence_key(st, p2)


def test_partial_order_reduction_preserves_dependent_and_non_disjoint_steps() -> None:
    p75 = EV.PF._load_p75_items()
    item = next(x for x in p75 if x["case_id"] == "P75_57_deep_ratio_dpl")
    dp = DynamicConstructionPlanner(mode="v2")
    bd_off = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
        enable_partial_order_reduction=False,
    )
    bd_on = SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
        enable_partial_order_reduction=True,
    )
    r_off = dp.plan(frame=item["frame"], goal_specs=item["goal_specs"], budget=bd_off)
    r_on = dp.plan(frame=item["frame"], goal_specs=item["goal_specs"], budget=bd_on)
    assert r_off.status == "GOAL_VERIFIED" and r_on.status == "GOAL_VERIFIED"
    assert len(r_on.plans) == len(r_off.plans) == 3
    assert r_on.plans[0].answers == r_off.plans[0].answers == {"q1": "6a√2"}

    # Dependent non-commutative step must never satisfy POR pruning predicate
    it70 = next(x for x in p75 if x["case_id"] == "P75_70_m0_regtri_vol")
    st0 = make_initial_search_state(it70["frame"])
    dep_cand = {"operator_id": "op.project_point_to_plane", "inputs": {"point": "W", "plane": "day_EFG"}, "pending_id": None}
    assert not _should_prune_by_partial_order(st0, dep_cand)


def test_p75_70_has_one_plan_as_its_height_is_given() -> None:
    """The figure is built on WO ⊥ (EFG): a further "method" could only prove that same height again."""
    it70 = next(x for x in EV.PF._load_p75_items() if x["case_id"] == "P75_70_m0_regtri_vol")
    for engine in ("optimized", "optimized-deep-prereq-certified", "optimized-s2-deep-prereq-certified"):
        budget = SearchBudget(max_plans=3, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES[engine])
        res = DynamicConstructionPlanner(mode="v2").plan(frame=it70["frame"], goal_specs=it70["goal_specs"], budget=budget)
        assert res.status == "GOAL_VERIFIED" and [pl.answers for pl in res.plans] == [{"q1": "18a³√2"}], engine


def test_pruned_search_expands_less_for_the_same_methods() -> None:
    p75 = EV.PF._load_p75_items()
    item = next(x for x in p75 if x["case_id"] == "P75_64_nb_rtrap_dpp")
    dp = DynamicConstructionPlanner(mode="v2")

    bd_old = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-deep-prereq-certified"])
    bd_new = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])

    r_old = dp.plan(frame=item["frame"], goal_specs=item["goal_specs"], budget=bd_old)
    r_new = dp.plan(frame=item["frame"], goal_specs=item["goal_specs"], budget=bd_new)
    assert r_old.status == "GOAL_VERIFIED" and len(r_old.plans) == 2
    assert r_new.status == "GOAL_VERIFIED" and len(r_new.plans) == 2
    assert r_new.telemetry["candidate_operators_evaluated"] < 600
    assert r_new.telemetry["expanded_states"] < r_old.telemetry["expanded_states"]

    for pl in r_new.plans:
        assert pl.answers == {"q1": "12a√34/17"}
        sc = compile_proof_graph_to_scene3d(item["frame"], pl.proof_graph, pl.presentation_graph)
        rep = verify_full_proof_and_scene(pl.proof_graph, item["frame"].chart_metric, scene3d=sc, strict_node_replay=True)
        assert rep.passed


@pytest.mark.parametrize("case_id,expected", [
    ("P75_07_skew_sq_pyr", ["EQUIVALENT_AUXILIARY_PERMUTATION", "GENUINELY_DISTINCT_METHOD"]),
    ("P75_42_sph_rtri_r", ["GENUINELY_DISTINCT_METHOD", "EQUIVALENT_AUXILIARY_PERMUTATION"]),
])
def test_method_adjudication_separates_new_methods_from_permutations(case_id: str, expected: list[str]) -> None:
    item = next(x for x in EV.PF._load_p75_items() if x["case_id"] == case_id)
    budget = SearchBudget(max_plans=3, max_wall_clock_ms=2500.0, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
    plans = DynamicConstructionPlanner(mode="v2").plan(frame=item["frame"], goal_specs=item["goal_specs"], budget=budget).plans
    assert [classify_method_equivalence(a, b, goal_specs=item["goal_specs"])[0] for a, b in zip(plans, plans[1:])] == expected


def test_curved_hosted_method_labels_and_zero_leakage() -> None:
    by_id = _load_manifest_by_id()
    dp = DynamicConstructionPlanner(mode="v2")
    for pid, expected_substr in (
        ("P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "mặt cầu ngoại tiếp"),
        ("ENT_HOSTED_INSCRIBED_SPHERE", "mặt cầu nội tiếp"),
        ("P4_C2_AXIS_RATIO_FRUSTUM", "khối nón đồng dạng"),
        ("P4_C2_AXIS_POINT_SECTION", "thiết diện khối tròn xoay"),
    ):
        rec = by_id[pid]
        pt = rec["original_problem_text"]
        br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=pt, raw_facts_payload=rec["verified_typed_facts"])
        assert br.accepted and br.frame is not None
        res = dp.plan(frame=br.frame, goal_specs=br.goal_specs)
        assert res.plans
        bundle = compile_multiplan_scene3d_bundle(br.frame, res.plans)
        mlbl = bundle["plans"][0]["method_label"]
        assert expected_substr in mlbl.lower(), mlbl
        gnodes = [n for n in res.plans[0].proof_graph.nodes if n.node_type == "GOAL"]
        ans_toks = tuple(str(gn.geometry_context.get("answer")) for gn in gnodes if gn.geometry_context.get("answer") is not None)
        leak = validate_student_facing_no_answer_leakage(
            res.plans[0].proof_graph,
            res.plans[0].presentation_graph,
            bundle["plans"][0]["scene3d"],
            target_answers=ans_toks,
            method_label=mlbl,
            given_texts=(pt,),
        )
        assert leak["valid"] and leak["issue_count"] == 0


def test_verification_replay_cache_bound_deepcopy_isolation_and_curved_parity() -> None:
    # 1. Bounded FIFO eviction + deepcopy snapshot isolation
    cache = VerificationReplayCache(max_entries=2)
    cache.put(("k1",), {"outputs": {"x": [1, 2]}, "verification_evidence": {"ok": True}})
    cache.put(("k2",), {"outputs": {"x": [3, 4]}, "verification_evidence": {"ok": True}})
    cache.put(("k3",), {"outputs": {"x": [5, 6]}, "verification_evidence": {"ok": True}})
    assert cache.evictions == 1
    assert cache.get(("k1",)) is None
    got2 = cache.get(("k2",))
    assert got2 is not None
    got2["outputs"]["x"].append(999)
    assert cache.get(("k2",))["outputs"]["x"] == [3, 4]

    # 2. Uncached vs cached strict L0-L4 parity across curved + polyhedral plans (0 mismatches)
    dp = DynamicConstructionPlanner(mode="v2")
    by_id = _load_manifest_by_id()
    for pid in ("P4_C2_AXIS_RATIO_FRUSTUM", "P4_C4_CONE_CIRCUM_EXPLICIT_CENTER", "P4_C4_HOSTED_POLY_EXPLICIT_CENTER"):
        rec = by_id[pid]
        br = bridge_verified_facts_to_construction_input(case_id=pid, problem_text=rec["original_problem_text"], raw_facts_payload=rec["verified_typed_facts"])
        bd_unc = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, reuse_verified_proof_fragments=False, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
        bd_cac = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, reuse_verified_proof_fragments=True, **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"])
        r_unc = dp.plan(frame=br.frame, goal_specs=br.goal_specs, budget=bd_unc)
        r_cac = dp.plan(frame=br.frame, goal_specs=br.goal_specs, budget=bd_cac)
        assert len(r_unc.plans) == len(r_cac.plans) >= 1
        for p_u, p_c in zip(r_unc.plans, r_cac.plans):
            assert p_u.answers == p_c.answers
            sc = compile_proof_graph_to_scene3d(br.frame, p_c.proof_graph, p_c.presentation_graph)
            rep = verify_full_proof_and_scene(p_c.proof_graph, br.frame.chart_metric, scene3d=sc, strict_node_replay=True, replay_cache=None)
            assert rep.passed
