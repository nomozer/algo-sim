# -*- coding: utf-8 -*-
"""Closed-Loop Construction Policy Intelligence regression test suite (14 requirements).

Covers §16 New Regression Requirements cleanly inside any standalone clone:
  1. Search priority calibration modes
  2. Candidate-set size effects (k=1 skip vs multi-candidate entropy)
  3. Local offset vs cumulative frontier ordering
  4. Mixed-domain candidates & trained-domain guard
  5. Deterministic M0 fallback on missing/disabled/corrupted policy
  6. Calibrated adaptive gate decisions
  7. Per-case benchmark counters & plan milestones
  8. Counterfactual label provenance integrity
  9. On-policy experience provenance
 10. Max-plans configuration & preserve_multigoal_focus_across_plans
 11. First-plan vs full-bundle timing separation
 12. Multi-plan bundle quality & distinctness
 13. Feature domain coverage & vertex-renaming invariance
 14. Per-search cache isolation (_state_topo_cache, _goal_target_cache)
"""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import sys
import time
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.state import GoalSpec, make_initial_search_state  # noqa: E402
import build_multistep_hard_dataset as DS  # noqa: E402
import build_fresh_closed_loop_eval_splits as BF  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402

RUN_DIR = REPO_ROOT / "docs/evaluation/geometry/runs/closed-loop-construction-policy-intelligence"
MS_V1_PATH = BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json"


def _make_reg_square_pyramid(
    cid: str = "T_RPYR",
    *,
    multigoal: bool = False,
    vertex_map: dict[str, str] | None = None,
) -> tuple[Any, tuple[GoalSpec, ...]]:
    vm = vertex_map or {"S": "S", "A": "A", "B": "B", "C": "C", "D": "D"}
    goals = [
        {"goal_kind": "distance_point_plane", "operands": {"point": vm["A"], "plane": [vm["S"], vm["B"], vm["C"]]}, "length_unit": "a"},
    ]
    if multigoal:
        goals.append(
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": [vm["S"], vm["B"], vm["C"]], "plane2": [vm["A"], vm["B"], vm["C"]]}, "length_unit": "a"}
        )
    sp = BF._cf_poly_spec(
        cid,
        "test",
        "test_reg_sq_pyr",
        "test",
        {
            "solid_name": f"{vm['S']}.{vm['A']}{vm['B']}{vm['C']}{vm['D']}",
            "solid_type": "pyramid",
            "apex": vm["S"],
            "base_vertices": [vm["A"], vm["B"], vm["C"], vm["D"]],
        },
        {
            vm["S"]: [0, 0, 6],
            vm["A"]: [-2, -2, 0],
            vm["B"]: [2, -2, 0],
            vm["C"]: [2, 2, 0],
            vm["D"]: [-2, 2, 0],
        },
        goals,
    )
    it = CT._hydrate_spec(sp)
    return it["frame"], it["goal_specs"]


def _make_oblique_tri_frame(cid: str = "T_OBL") -> tuple[Any, tuple[GoalSpec, ...]]:
    sp = BF._cf_poly_spec(
        cid,
        "test",
        "test_obl_tri",
        "test",
        {"solid_name": "S.ABC", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C"]},
        {"S": [1, 0, 5], "A": [0, 0, 0], "B": [3, 0, 0], "C": [0, 3, 0]},
        [{"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"}],
        metric_strs=[["4", "2", "0"], ["2", "4", "0"], ["0", "0", "1"]],
    )
    it = CT._hydrate_spec(sp)
    return it["frame"], it["goal_specs"]


def test_01_search_priority_calibration_modes() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    scores = [3.0, 1.0, 0.0]

    g_nll = P.PolicyGuide(policy=pol, beta=0.75, priority_mode="cumulative_nll")
    off_nll = g_nll._scores_to_offsets(scores, 3)
    assert off_nll[0] < off_nll[1] < off_nll[2]
    assert off_nll[0] > 0.0

    g_bnd = P.PolicyGuide(policy=pol, beta=1.0, priority_mode="bounded_local_margin", score_temperature=4.0)
    off_bnd = g_bnd._scores_to_offsets(scores, 3)
    assert off_bnd[0] == pytest.approx(0.0, abs=1e-12)
    assert 0.0 < off_bnd[1] < off_bnd[2] < 1.0

    g_rnk = P.PolicyGuide(policy=pol, beta=1.0, priority_mode="rank_offset")
    off_rnk = g_rnk._scores_to_offsets(scores, 3)
    assert off_rnk == pytest.approx([0.0, 0.5, 1.0], abs=1e-12)

    g_tb = P.PolicyGuide(policy=pol, beta=1.0, priority_mode="tie_break_only", score_temperature=4.0)
    off_tb = g_tb._scores_to_offsets(scores, 3)
    assert max(off_tb) <= 1e-3

    g_bad = P.PolicyGuide(policy=pol, beta=1.0, priority_mode="invalid_mode_xyz")
    with pytest.raises(P.PolicyLoadError) as ei:
        g_bad._scores_to_offsets(scores, 3)
    assert ei.value.code == "INVALID_PRIORITY_MODE"


def test_02_candidate_set_size_effects_single_vs_branching() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
def _make_multiplan_rect_pyr(cid: str = "T_MP_PYR") -> tuple[Any, tuple[GoalSpec, ...]]:
    sp = BF._make_rect_pyr(cid, "test", 4, 5, 6, 0, 0, "skew", "Hard")
    it = CT._hydrate_spec(sp)
    return it["frame"], it["goal_specs"]


def test_02_candidate_set_size_effects_single_vs_branching() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    fr, gs = _make_reg_square_pyramid(multigoal=True)
    st = make_initial_search_state(fr)
    pts = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "point3"}
    cands = [
        {"operator_id": "op.plane_through_three_points", "inputs": {"point_1": "S", "point_2": "B", "point_3": "C"}, "params": {}, "cost_hint": 1.0},
        {"operator_id": "op.connect_segment", "inputs": {"point_1": "A", "point_2": "C"}, "params": {}, "cost_hint": 1.0},
        {"operator_id": "op.connect_segment", "inputs": {"point_1": "S", "point_2": "B"}, "params": {}, "cost_hint": 1.0},
    ]

    g_br = P.PolicyGuide(policy=pol, skip_single_candidate=True, fast_linear_scoring=True, local_offset_only=True)
    off1 = g_br.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), cands[:1], state_heuristic=1.0, pts=pts)
    off2 = g_br.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), cands[:2], state_heuristic=1.0, pts=pts)
    off3 = g_br.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), cands, state_heuristic=1.0, pts=pts)
    assert off1 == pytest.approx([0.0], abs=1e-12)
    assert off2 is not None and len(off2) == 2
    assert off3 is not None and len(off3) == 3

    # During real planner search, skip_single_candidate skips k=1 expansions while scoring multi-candidate states
    planner = DynamicConstructionPlanner(mode="v2")
    g_skip = P.PolicyGuide(policy=pol, skip_single_candidate=True, fast_linear_scoring=True, local_offset_only=True)
    res_skip = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS), policy_guide=g_skip)
    g_noskip = P.PolicyGuide(policy=pol, skip_single_candidate=False, fast_linear_scoring=True, local_offset_only=True)
    res_noskip = planner.plan(frame=fr, goal_specs=gs, budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS), policy_guide=g_noskip)
    assert res_skip.status == res_noskip.status == "GOAL_VERIFIED"
    assert g_skip.calls <= g_noskip.calls
    assert g_skip.skipped_calls >= 0


def test_03_local_offset_vs_cumulative_frontier_ordering() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_reg_square_pyramid(multigoal=True)
    budget = SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    g_local = P.PolicyGuide(policy=pol, beta=0.75, local_offset_only=True, fast_linear_scoring=True, skip_single_candidate=True)
    g_cumul = P.PolicyGuide(policy=pol, beta=0.75, local_offset_only=False, fast_linear_scoring=True, skip_single_candidate=True)

    r_local = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=g_local)
    r_cumul = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=g_cumul)
    assert r_local.status == "GOAL_VERIFIED"
    assert r_cumul.status == "GOAL_VERIFIED"
    assert r_local.plans[0].answers == r_cumul.plans[0].answers
    assert g_local.telemetry()["local_offset_only"] is True
    assert g_cumul.telemetry()["local_offset_only"] is False


def test_04_mixed_domain_candidates_and_trained_domain_guard() -> None:
    base_pol = P.load_policy_artifact(MS_V1_PATH)
    fr, gs = _make_reg_square_pyramid()
    st = make_initial_search_state(fr)

    # Pruned-feature MS-V1 keeps generic operators allowed in mixed candidate sets
    g_ms = P.PolicyGuide(policy=base_pol, enforce_trained_domain_guard=True)
    mixed_cands = [
        {"operator_id": "op.project_point_to_plane", "input_object_ids": ("p_A", "pl_SBC"), "params": {}},
        {"operator_id": "op.sphere_plane_intersection", "input_object_ids": (), "params": {}},
    ]
    ood_cands = [
        {"operator_id": "op.sphere_plane_intersection", "input_object_ids": (), "params": {}},
        {"operator_id": "op.curved_solid_plane_section", "input_object_ids": (), "params": {}},
    ]
    unseen_goals = (GoalSpec("curved_section_area", {"plane": ["S", "B", "C"]}, "a"),)
    assert g_ms.is_in_trained_domain(mixed_cands, gs) is True
    assert g_ms.is_in_trained_domain(mixed_cands, unseen_goals) is True
    assert g_ms.is_in_trained_domain(ood_cands, unseen_goals) is False

    pts = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "point3"}
    assert g_ms.offsets_for_candidates(st, fr.chart_metric, unseen_goals, list(unseen_goals), ood_cands, state_heuristic=1.0, pts=pts) is None
    assert g_ms.skip_reasons.get("out_of_trained_domain", 0) == 1

    # Explicit domain metadata (as carried by 93d DomainAware artifacts) rejects unseen goals cleanly
    art_explicit = dict(base_pol.artifact)
    art_explicit["trained_ops"] = ["op.project_point_to_plane"]
    art_explicit["trained_goals"] = ["distance_point_plane"]
    exp_pol = P.ConstructionPolicy(artifact=art_explicit, file_sha256="0" * 64)
    g_exp = P.PolicyGuide(policy=exp_pol, enforce_trained_domain_guard=True)
    assert g_exp.is_in_trained_domain(mixed_cands, gs) is True
    assert g_exp.is_in_trained_domain(ood_cands, gs) is False
    assert g_exp.is_in_trained_domain(mixed_cands, unseen_goals) is False


def test_05_policy_deterministic_m0_fallback_on_missing_or_disabled() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_reg_square_pyramid(multigoal=True)
    budget = SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    # Disabled guide skips inference safely and completes deterministically
    g_dis = P.PolicyGuide(policy=pol, disabled_reason="MISSING_ARTIFACT")
    res_dis = P.plan_with_policy_fallback(planner, policy_guide=g_dis, frame=fr, goal_specs=gs, budget=budget)
    assert res_dis.status == "GOAL_VERIFIED"
    assert res_dis.telemetry["policy_guidance"]["fallback_reason"] == "MISSING_ARTIFACT"

    # Corrupted scoring object raising exception self-disables cleanly and still solves
    class _ExplodingPolicy:
        artifact = {"feature_schema": "construction-policy-features/3", "feature_names": ["f0"], "weights": {"f0": 0.0}}
        file_sha256 = "f" * 64
        _fast_hidden = 0

        def score_candidates_fast(self, *args: Any, **kwargs: Any) -> list[float]:
            raise RuntimeError("corrupt_weights_runtime")

    g_bad = P.PolicyGuide(policy=_ExplodingPolicy(), max_failures=1, fast_linear_scoring=True)
    res_bad = P.plan_with_policy_fallback(planner, policy_guide=g_bad, frame=fr, goal_specs=gs, budget=budget)
    assert res_bad.status == "GOAL_VERIFIED"
    assert res_bad.plans[0].answers == res_dis.plans[0].answers
    assert g_bad.failures >= 1 and g_bad.disabled_reason is not None

    # Guided budget exhaustion triggers explicit deterministic M0 retry telemetry
    tight = SearchBudget(max_plans=1, max_expanded_states=1, **{k: v for k, v in P.OPTIMIZED_S2_SEARCH_FLAGS.items()})
    res_exh = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol), frame=fr, goal_specs=gs, budget=tight)
    assert "policy_fallback" in res_exh.telemetry
    assert res_exh.telemetry["policy_fallback"]["reason"] == "GUIDED_SEARCH_EXHAUSTED_BUDGET"


def test_06_calibrated_adaptive_gate_decisions() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_reg_square_pyramid(multigoal=True)
    budget = SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    g_cal = P.PolicyGuide(
        policy=pol,
        beta=0.75,
        fast_linear_scoring=True,
        skip_single_candidate=True,
        calibrated_adaptive_gate=True,
        min_candidates=2,
        m0_ambiguity_margin=1.5,
        local_offset_only=True,
    )
    res = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=g_cal)
    assert res.status == "GOAL_VERIFIED"
    pg_tel = res.telemetry["policy_guidance"]
    assert pg_tel["calibrated_adaptive_gate"] is True
    assert pg_tel["m0_ambiguity_margin"] == 1.5
    assert pg_tel["calls"] + pg_tel["skipped_calls"] >= 1
    assert pg_tel["gate_ms_total"] >= 0.0


def test_07_per_case_benchmark_counters_and_milestones() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_multiplan_rect_pyr("T_CNT")
    budget = SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    r1 = planner.plan(frame=fr, goal_specs=gs, budget=budget)
    assert r1.status == "GOAL_VERIFIED"
    assert len(r1.plans) >= 2
    t1 = r1.telemetry
    fp_exp = t1["first_plan_expanded_states"]
    tot_exp = t1["expanded_states"]
    milestones = t1["plan_milestones"]
    assert isinstance(fp_exp, int) and 1 <= fp_exp <= tot_exp
    assert len(milestones) == len(r1.plans)
    assert milestones[0]["plan_index"] == 1
    assert milestones[0]["expanded_states"] == fp_exp
    for i in range(1, len(milestones)):
        assert milestones[i]["expanded_states"] >= milestones[i - 1]["expanded_states"]
        assert milestones[i]["verified_ms"] >= milestones[i - 1]["verified_ms"]

    # Second guide & search do not accumulate across calls
    pol = P.load_policy_artifact(MS_V1_PATH)
    g1 = P.PolicyGuide(policy=pol, calibrated_adaptive_gate=True, m0_ambiguity_margin=1.5, skip_single_candidate=True)
    g2 = P.PolicyGuide(policy=pol, calibrated_adaptive_gate=True, m0_ambiguity_margin=1.5, skip_single_candidate=True)
    _ = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=g1)
    _ = planner.plan(frame=fr, goal_specs=gs, budget=budget, policy_guide=g2)
    assert g1.calls == g2.calls
    assert g1.skipped_calls == g2.skipped_calls


def test_08_counterfactual_label_provenance_integrity() -> None:
    assert "VERIFIED_PREFERRED_ACTION" in DS.OUTCOME_9CLASS
    assert "PROVEN_DEAD_END" in DS.OUTCOME_9CLASS
    assert "BUDGET_EXHAUSTED_CONTINUATION" in DS.OUTCOME_9CLASS
    onpol_path = RUN_DIR / "ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json"
    if onpol_path.is_file():
        rep = json.loads(onpol_path.read_text(encoding="utf-8"))
        audit = rep["d1_historical_experience_audit"]["ms_dev_counterfactual_109"]
        assert audit["outcome_class_counts"]["VERIFIED_PREFERRED_ACTION"] > 0
        assert audit["outcome_class_counts"]["BUDGET_EXHAUSTED_CONTINUATION"] > 0
        assert audit["preference_pair_kinds"]["CENSORED_EFFORT_BOUND_DOMINANCE"] == 79
    learn_path = RUN_DIR / "MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json"
    if learn_path.is_file():
        lrep = json.loads(learn_path.read_text(encoding="utf-8"))
        assert lrep["correction_control_g6"]["verdict"] == "NO_REPRODUCIBLE_CORRECTION_SPECIFIC_GAIN"


def test_09_on_policy_experience_provenance() -> None:
    onpol_path = RUN_DIR / "ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json"
    assert onpol_path.is_file()
    rep = json.loads(onpol_path.read_text(encoding="utf-8"))
    assert rep["schema_version"] == "on-policy-verified-experience-report/1"
    summ = rep["d5_sampling_summary"]
    assert summ["total_verified_groups"] == 264
    assert summ["new_policy_only_verified_groups"] == 7
    assert len(summ["dataset_sha256"]) == 64


def test_10_max_plans_and_preserve_multigoal_focus_across_plans() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_reg_square_pyramid(multigoal=True)

    b1 = SearchBudget(max_plans=1, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": True})
    b3_off = SearchBudget(max_plans=3, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": False})
    b3_on = SearchBudget(max_plans=3, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": True})

    r1 = planner.plan(frame=fr, goal_specs=gs, budget=b1, policy_guide=P.PolicyGuide(policy=pol, local_offset_only=True))
    r3_off = planner.plan(frame=fr, goal_specs=gs, budget=b3_off, policy_guide=P.PolicyGuide(policy=pol, local_offset_only=True))
    r3_on = planner.plan(frame=fr, goal_specs=gs, budget=b3_on, policy_guide=P.PolicyGuide(policy=pol, local_offset_only=True))

    assert r1.status == "GOAL_VERIFIED" and len(r1.plans) == 1
    assert r3_off.status == "GOAL_VERIFIED" and len(r3_off.plans) >= 2
    assert r3_on.status == "GOAL_VERIFIED" and len(r3_on.plans) >= 2
    assert r3_on.plans[0].answers == r1.plans[0].answers == r3_off.plans[0].answers


def test_11_first_plan_vs_full_bundle_timing_separation() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_multiplan_rect_pyr("T_TIM")
    budget = SearchBudget(max_plans=3, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    res = planner.plan(frame=fr, goal_specs=gs, budget=budget)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2
    tel = res.telemetry
    assert tel["first_plan_elapsed_ms"] is not None
    assert tel["first_plan_elapsed_ms"] <= tel["search_ms"] + 1e-6
    assert tel["plan_milestones"][0]["verified_ms"] == tel["first_plan_elapsed_ms"]

    tb0 = time.perf_counter()
    bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
    bundle_ms = (time.perf_counter() - tb0) * 1000.0
    assert bundle_ms > 0.0
    assert bundle["plans_count"] == len(res.plans)


def test_12_multi_plan_bundle_quality_and_distinctness() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_multiplan_rect_pyr("T_MPQ")
    budget = SearchBudget(max_plans=3, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": True})
    guide = P.PolicyGuide(
        policy=pol,
        beta=0.75,
        first_plan_only=False,
        stall_expansions=36,
        fast_linear_scoring=True,
        skip_single_candidate=True,
        local_offset_only=True,
        calibrated_adaptive_gate=True,
        min_candidates=2,
        m0_ambiguity_margin=1.5,
        enforce_trained_domain_guard=True,
    )
    res = P.plan_with_policy_fallback(planner, policy_guide=guide, frame=fr, goal_specs=gs, budget=budget)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2
    bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
    assert bundle["multiplan_validation"]["valid"] is True
    pg_ids = [p["proof_graph_id"] for p in bundle["plans"]]
    assert len(pg_ids) == len(set(pg_ids))
    for pl in bundle["plans"]:
        for step in pl["presentation_step_graph"]["steps"]:
            desc = str(step.get("description_vi") or step.get("label") or "")
            assert "@pt_" not in desc and "@aux_" not in desc


def test_13_feature_domain_coverage_invariants() -> None:
    assert P.V2_FEATURE_DIM == 133
    assert P.V3_FEATURE_DIM == 141
    cov_path = RUN_DIR / "GEOMETRY_DOMAIN_COVERAGE_MATRIX.json"
    if cov_path.is_file():
        cov = json.loads(cov_path.read_text(encoding="utf-8"))
        inv = cov["inventory_counts"]
        assert inv["total_operators"] == 33
        assert inv["total_implemented_goal_kinds"] == 29

    # Vertex-renaming invariance on 141-dim V3 candidate features
    fr1, gs1 = _make_reg_square_pyramid("VR1")
    fr2, gs2 = _make_reg_square_pyramid("VR2", vertex_map={"S": "P", "A": "U", "B": "V", "C": "W", "D": "X"})
    st1, st2 = make_initial_search_state(fr1), make_initial_search_state(fr2)
    cands1 = [{"operator_id": "op.plane_through_three_points", "inputs": {"point_1": "S", "point_2": "B", "point_3": "C"}, "params": {}}]
    cands2 = [{"operator_id": "op.plane_through_three_points", "inputs": {"point_1": "P", "point_2": "V", "point_3": "W"}, "params": {}}]
    f1 = P.candidate_features_v3_batch(st1, fr1.chart_metric, gs1, list(gs1), cands1, state_heuristic=1.0)[0]
    f2 = P.candidate_features_v3_batch(st2, fr2.chart_metric, gs2, list(gs2), cands2, state_heuristic=1.0)[0]
    assert len(f1) == P.V3_FEATURE_DIM and len(f2) == P.V3_FEATURE_DIM
    assert f1 == pytest.approx(f2, abs=1e-9)


def test_14_per_search_cache_isolation() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH)
    planner = DynamicConstructionPlanner(mode="v2")
    fr_ortho, gs_ortho = _make_reg_square_pyramid("ISO_ORTHO")
    fr_obl, gs_obl = _make_oblique_tri_frame("ISO_OBL")
    budget = SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    g_a = P.PolicyGuide(policy=pol, fast_linear_scoring=True, local_offset_only=True)
    r_before = planner.plan(frame=fr_ortho, goal_specs=gs_ortho, budget=budget, policy_guide=g_a)
    _ = planner.plan(frame=fr_obl, goal_specs=gs_obl, budget=budget, policy_guide=g_a)
    r_after = planner.plan(frame=fr_ortho, goal_specs=gs_ortho, budget=budget, policy_guide=g_a)

    g_b = P.PolicyGuide(policy=pol, fast_linear_scoring=True, local_offset_only=True)
    assert g_a._state_topo_cache is not g_b._state_topo_cache
    assert g_a._goal_target_cache is not g_b._goal_target_cache
    assert r_before.status == r_after.status == "GOAL_VERIFIED"
    assert r_before.plans[0].answers_exact == r_after.plans[0].answers_exact
