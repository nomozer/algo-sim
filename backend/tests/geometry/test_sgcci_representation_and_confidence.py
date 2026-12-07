# -*- coding: utf-8 -*-
"""SGCCI Cycle 1 Unit Tests: V6 Graph/Interaction Features, Stage Cancellation Break & Confidence Fallback."""
from __future__ import annotations

import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS_DIR = ROOT / "backend/scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_agci_benchmark_corpus as BG  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.planner import (  # noqa: E402
    DynamicConstructionPlanner,
    SearchBudget,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.state import make_initial_search_state  # noqa: E402


def _make_v6_policy(w_map: dict[str, float]) -> P.ConstructionPolicy:
    fnames = list(P.V6_COMPACT_REL_NAMES)
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "model_id": "test-v6-unit",
        "model_version": "u1",
        "operator_contract": P.operator_contract_hash_v2(),
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V6,
        "feature_names": fnames,
        "normalization": {"mean": [0.0] * len(fnames), "std": [1.0] * len(fnames)},
        "architecture": {"hidden": 0},
        "weights": {"b": 0.0, "w": [float(w_map.get(n, 0.0)) for n in fnames]},
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    return P.ConstructionPolicy(artifact=art, file_sha256="0" * 64)


def test_v6_dimensions_and_dense_fast_parity():
    assert P.V6_FEATURE_DIM == 175
    assert len(P.V6_COMPACT_REL_NAMES) == 107
    assert len(P.build_v6_feature_manifest()) == 175
    sp = BG._rect_pyr("TEST_V6_01", "t", 101, 127, 149, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t")
    it = BG.hydrate_agci_spec(sp)
    fr, gs = it["frame"], tuple(it["goal_specs"])
    st = make_initial_search_state(fr)
    cands = _generate_candidates(st, fr, gs[0], mode="v2", typed_views=_collect_typed_views(st), enable_advanced_compositions=True)
    for c in cands:
        c["goal_kind"] = gs[0].goal_kind
    rng = random.Random(42)
    pol = _make_v6_policy({n: rng.uniform(-1.0, 1.0) for n in P.V6_COMPACT_REL_NAMES})
    cols = tuple(P.V6_FEATURE_INDEX[n] for n in P.V6_COMPACT_REL_NAMES)
    sctx = {"solutions_found": 1, "max_plans": 3, "expanded_states": 5, "max_expanded_states": 250, "accepted_op_counts": {cands[0]["operator_id"]: 1}, "accepted_aux_keys": frozenset()}
    dense = pol.score(P.candidate_features_v6_batch(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, active_cols=cols, stage_ctx=sctx))
    fast = pol.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, stage_ctx=sctx)
    assert max(abs(a - b) for a, b in zip(dense, fast)) < 1e-11


def test_state_constant_vs_g9_interaction_stage_shift():
    sp = BG._rect_pyr("TEST_G9_01", "t", 113, 131, 151, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t")
    it = BG.hydrate_agci_spec(sp)
    fr, gs = it["frame"], tuple(it["goal_specs"])
    st = make_initial_search_state(fr)
    cands = _generate_candidates(st, fr, gs[0], mode="v2", typed_views=_collect_typed_views(st), enable_advanced_compositions=True)
    for c in cands:
        c["goal_kind"] = gs[0].goal_kind
    assert len(cands) >= 2
    # Pure state-constant V5 cannot change relative differences between candidates across stages:
    feats_a = P.candidate_features_v5_batch(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, stage_ctx={"solutions_found": 0, "max_plans": 3})
    feats_b = P.candidate_features_v5_batch(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, stage_ctx={"solutions_found": 1, "max_plans": 3})
    idx_sb = P.V5_FEATURE_INDEX["v5_is_stage_b"]
    assert all(row[idx_sb] == 0.0 for row in feats_a) and all(row[idx_sb] == 1.0 for row in feats_b)
    # Whereas G9 candidate x stage interactions vary across candidates when stage changes:
    pol_g9 = _make_v6_policy({"g9_stage_b_x_cost_norm": 2.0, "g9_stage_b_x_all_goal_ops": -1.5})
    sc_a = pol_g9.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, stage_ctx={"solutions_found": 0, "max_plans": 3})
    sc_b = pol_g9.score_candidates_fast(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, stage_ctx={"solutions_found": 1, "max_plans": 3})
    assert all(abs(x) < 1e-12 for x in sc_a) and (max(sc_b) - min(sc_b) > 0.1)


def test_confidence_abstain_preserves_frontier_and_solves_valid():
    sp = BG._rect_pyr("TEST_CONF_01", "t", 107, 137, 157, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t")
    it = BG.hydrate_agci_spec(sp)
    pol = _make_v6_policy({"g4_op_estimated_cost_norm": 1.0})
    prof = P.ConfidenceSupportProfile(op_goal_counts={}, goal_counts={}, total_decisions=10)
    guide = P.PolicyGuide(
        policy=pol,
        fast_linear_scoring=True,
        confidence_mode="deterministic_rules",
        confidence_profile=prof,
        confidence_threshold=0.95,
    )
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=150, max_candidate_operators=400, max_wall_clock_ms=1500.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    res = planner.plan(frame=it["frame"], goal_specs=it["goal_specs"], budget=bd, policy_guide=guide)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 1
    assert guide.confidence_abstained >= 1 and guide.confidence_score_type == "heuristic_confidence_score"


def test_v6_expanded_post_plan1_fast_linear_parity_and_1hot_g3_g9():
    sp = BG._rect_pyr("TEST_V6_EXP_01", "t", 101, 127, 149, 0, 0, [{"goal_kind": "distance_point_plane", "operands": {"point": "E", "plane": ["K", "F", "G"]}, "length_unit": "a"}], "t")
    it = BG.hydrate_agci_spec(sp)
    fr, gs = it["frame"], tuple(it["goal_specs"])
    planner = DynamicConstructionPlanner(mode="v2")
    bd = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=120, max_candidate_operators=400, max_wall_clock_ms=1500.0, **P.SEARCH_ENGINES["optimized-deep-prereq"])
    r_mid = planner.plan(frame=fr, goal_specs=gs, budget=bd, stop_after_first_plan=True)
    assert r_mid.status == "GOAL_VERIFIED" and r_mid.continuation_checkpoint and r_mid.continuation_checkpoint.frontier
    st_b = r_mid.continuation_checkpoint.frontier[0][4]
    cands = _generate_candidates(st_b, fr, gs[0], mode="v2", typed_views=_collect_typed_views(st_b), enable_advanced_compositions=True)
    for c in cands:
        c["goal_kind"] = gs[0].goal_kind
    assert cands
    cols = tuple(P.V6_FEATURE_INDEX[n] for n in P.V6_COMPACT_REL_NAMES)
    sol_pg = r_mid.plans[0].proof_graph
    sctx = {
        "solutions_found": 1,
        "max_plans": 3,
        "expanded_states": 5,
        "max_expanded_states": 250,
        "accepted_op_counts": {str(op).split("(", 1)[0]: 1 for op in r_mid.plans[0].operator_lineage},
        "accepted_aux_keys": frozenset(o.canonical_geom_key for o in sol_pg.objects.values() if o.origin == "AUXILIARY_CONSTRUCTION"),
    }
    for wmap in (
        {"g3_inputs_max_birth_depth": 1.0},
        {"g9_stage_b_x_unmet_goal_prereq": 1.0},
        {n: random.Random(99).uniform(-0.8, 0.8) for n in P.V6_COMPACT_REL_NAMES},
    ):
        pol = _make_v6_policy(wmap)
        dense = pol.score(P.candidate_features_v6_batch(st_b, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, active_cols=cols, stage_ctx=sctx))
        fast = pol.score_candidates_fast(st_b, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, stage_ctx=sctx)
        assert max(abs(a - b) for a, b in zip(dense, fast)) < 1e-11
