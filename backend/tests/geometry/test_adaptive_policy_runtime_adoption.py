# -*- coding: utf-8 -*-
"""Adaptive Construction Policy & Runtime Adoption test suite (15 §16 requirements).

Covers all 15 §16 requirements deterministically with ALLOW_LIVE_AI=0:
  1. Goal-count-scoped policy (single-goal stops after Plan 1, multi-goal continues)
  2. Stage-aware / post-first-plan call budget cap (SWITCH_TO_M0_POST_PLAN_BUDGET)
  3. First-plan vs post-first-plan telemetry counters
  4. P75_70_m0_regtri_vol 3-plan regression closure (Option C vs legacy guide-all)
  5. Complex single-goal alternatives preservation
  6. Multi-goal focus preservation (Option B invariance on single-goal + multi-goal reuse)
  7. Mixed-domain guards (permissive_legacy, safe_fallback, selective_normalized on real candidates + malformed fail-closed)
  8. Frontier semantics after policy stop (rekey_frontier_on_stop True vs False)
  9. Controller fallback (exception, timeout, NaN/Inf -> safe deterministic M0)
 10. Policy budget & stall cutoff (SWITCH_TO_M0_ON_STALL, post_first_plan_max_calls)
 11. Per-case plan equivalence & zero-diff validate_multiplan_switching(compiled_scenes=...)
 12. Artifact identity & fail-closed validation (SHA-256 mismatch, corrupted weights, schema mismatch)
 13. Product-path payload parity & Option D compile_single_verified_plan_payload parity
 14. Complete bundle timing boundaries & milestone monotonicity
 15. Per-search cache isolation & CACHE_VERSION ≥ 176 lock preservation
"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path
import sys
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_DIR = REPO_ROOT / "backend"
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction import presentation_adapter as PA  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget, _generate_candidates  # noqa: E402
from app.simulation.construction.state import GoalSpec, make_initial_search_state  # noqa: E402
import build_fresh_closed_loop_eval_splits as BF  # noqa: E402
import collect_and_train_closed_loop_policy as CT  # noqa: E402
import run_adaptive_cycle0_repro_and_option_b as C0  # noqa: E402
import run_model2_multistep_eval as EV  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

V5_PATH = C0.V5_PATH
MS_V1_PATH = C0.MS_V1_PATH


def _opt_c_kw(**overrides: Any) -> dict[str, Any]:
    kw: dict[str, Any] = {
        "beta": 0.75,
        "goal_scoped_first_plan_only": True,
        "rekey_frontier_on_stop": True,
        "stall_expansions": 36,
        "fast_linear_scoring": True,
        "skip_single_candidate": True,
        "local_offset_only": True,
        "calibrated_adaptive_gate": True,
        "min_candidates": 2,
        "m0_ambiguity_margin": 1.5,
        "enforce_trained_domain_guard": True,
    }
    kw.update(overrides)
    return kw


def _make_reg_sq_pyr(cid: str = "T_AD_RPYR", *, multigoal: bool = False) -> tuple[Any, tuple[GoalSpec, ...]]:
    goals = [
        {"goal_kind": "distance_point_plane", "operands": {"point": "A", "plane": ["S", "B", "C"]}, "length_unit": "a"},
    ]
    if multigoal:
        goals.append(
            {"goal_kind": "angle_plane_plane", "operands": {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "length_unit": "a"}
        )
    sp = BF._cf_poly_spec(
        cid,
        "test",
        "test_reg_sq_pyr",
        "test",
        {"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"]},
        {"S": [0, 0, 6], "A": [-2, -2, 0], "B": [2, -2, 0], "C": [2, 2, 0], "D": [-2, 2, 0]},
        goals,
    )
    it = CT._hydrate_spec(sp)
    return it["frame"], it["goal_specs"]


def _make_complex_single_goal_pyr(cid: str = "T_AD_CMPLX") -> tuple[Any, tuple[GoalSpec, ...]]:
    sp = BF._make_rect_pyr(cid, "test", 7, 11, 13, 0, 0, "skew", "Hard")
    it = CT._hydrate_spec(sp)
    return it["frame"], it["goal_specs"]


def _make_oblique_tri_frame(cid: str = "T_AD_OBL") -> tuple[Any, tuple[GoalSpec, ...]]:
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


def _load_93d_or_synthetic_explicit() -> P.ConstructionPolicy:
    try:
        return P.load_policy_artifact(C0._resolve_arm6_path(), expected_sha256=C0.ARM6_SHA)
    except Exception:
        art = copy.deepcopy(P.load_policy_artifact(MS_V1_PATH).artifact)
        art["trained_ops"] = ["op.project_point_to_plane", "op.connect_segment", "op.plane_through_three_points", "op.construct_dihedral_linear_angle"]
        art["trained_goals"] = ["distance_point_plane", "angle_plane_plane", "solid_volume"]
        return P.ConstructionPolicy(artifact=art, file_sha256="a" * 64)


def test_01_goal_count_scoped_policy_behavior() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    fr_sg, gs_sg = _make_complex_single_goal_pyr("T01_SG")
    g_sg = P.PolicyGuide(policy=pol, **_opt_c_kw())
    r_sg = P.plan_with_policy_fallback(planner, policy_guide=g_sg, frame=fr_sg, goal_specs=gs_sg, budget=budget)
    assert r_sg.status == "GOAL_VERIFIED"
    assert len(r_sg.plans) >= 2
    assert g_sg.disabled_reason == "SWITCH_TO_M0_AFTER_FIRST_PLAN"
    assert r_sg.telemetry["policy_calls_after_first_plan"] == 0

    fr_mg, gs_mg = _make_reg_sq_pyr("T01_MG", multigoal=True)
    g_mg = P.PolicyGuide(policy=pol, **_opt_c_kw(skip_single_candidate=False, calibrated_adaptive_gate=False))
    r_mg = P.plan_with_policy_fallback(planner, policy_guide=g_mg, frame=fr_mg, goal_specs=gs_mg, budget=budget)
    assert r_mg.status == "GOAL_VERIFIED"
    assert g_mg.disabled_reason != "SWITCH_TO_M0_AFTER_FIRST_PLAN"
    assert r_mg.telemetry["policy_calls_after_first_plan"] >= 1


def test_02_stage_aware_post_first_plan_call_budget() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    g_unit = P.PolicyGuide(policy=pol, goal_scoped_first_plan_only=True, post_first_plan_max_calls=8)
    assert g_unit.switch_reason(10, 1, goal_count=2, post_first_plan_calls=7) is None
    assert g_unit.switch_reason(10, 1, goal_count=2, post_first_plan_calls=8) == "SWITCH_TO_M0_POST_PLAN_BUDGET"

    planner = DynamicConstructionPlanner(mode="v2")
    fr_mg, gs_mg = _make_reg_sq_pyr("T02_CAP", multigoal=True)
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    g_cap = P.PolicyGuide(policy=pol, **_opt_c_kw(post_first_plan_max_calls=1, skip_single_candidate=False, calibrated_adaptive_gate=False))
    res = P.plan_with_policy_fallback(planner, policy_guide=g_cap, frame=fr_mg, goal_specs=gs_mg, budget=budget)
    assert res.status == "GOAL_VERIFIED"
    assert res.telemetry["policy_calls_after_first_plan"] <= 2


def test_03_first_plan_vs_post_first_plan_telemetry_counters() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T03_TEL")
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    g = P.PolicyGuide(policy=pol, **_opt_c_kw(skip_single_candidate=False, calibrated_adaptive_gate=False))
    res = P.plan_with_policy_fallback(planner, policy_guide=g, frame=fr, goal_specs=gs, budget=budget)
    tel = res.telemetry
    assert res.status == "GOAL_VERIFIED"
    assert tel["policy_calls_before_first_plan"] + tel["policy_calls_after_first_plan"] == g.calls
    assert tel["policy_skipped_calls_before_first_plan"] + tel["policy_skipped_calls_after_first_plan"] == g.skipped_calls
    assert tel["candidate_operators_evaluated_before_first_plan"] + tel["candidate_operators_evaluated_after_first_plan"] == tel["candidate_operators_evaluated"]
    assert tel["first_plan_verification_ms"] >= 0.0
    assert tel["post_first_plan_search_ms"] >= 0.0


def test_04_p75_70_regression_closure_option_c() -> None:
    p75_70 = next(it for it in EV.PF._load_p75_items() if it["case_id"] == "P75_70_m0_regtri_vol")
    planner = DynamicConstructionPlanner(mode="v2")
    budget = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=10000.0, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    pol_ms = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    pol_93 = _load_93d_or_synthetic_explicit()

    # Legacy un-scoped guide-all on MS-V1 drops to 1 plan under cand=600 pressure
    g_leg = P.PolicyGuide(policy=pol_ms, **_opt_c_kw(goal_scoped_first_plan_only=False, max_call_ms=5000.0))
    r_leg = P.plan_with_policy_fallback(planner, policy_guide=g_leg, frame=p75_70["frame"], goal_specs=p75_70["goal_specs"], budget=budget)
    assert len(r_leg.plans) == 1

    # Option C closes the regression cleanly for BOTH MS-V1 and 93d with 0 post-Plan-1 calls
    for pol in (pol_ms, pol_93):
        g_c = P.PolicyGuide(policy=pol, **_opt_c_kw(max_call_ms=5000.0))
        r_c = P.plan_with_policy_fallback(planner, policy_guide=g_c, frame=p75_70["frame"], goal_specs=p75_70["goal_specs"], budget=budget)
        assert r_c.status == "GOAL_VERIFIED"
        assert len(r_c.plans) == 3
        assert r_c.telemetry["policy_calls_after_first_plan"] == 0
        assert g_c.disabled_reason == "SWITCH_TO_M0_AFTER_FIRST_PLAN"


def test_05_complex_single_goal_alternatives_preserved() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T05_CMPLX")
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    r_m0 = planner.plan(frame=fr, goal_specs=gs, budget=b3)
    r_c = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol, **_opt_c_kw()), frame=fr, goal_specs=gs, budget=b3)
    assert r_m0.status == r_c.status == "GOAL_VERIFIED"
    assert len(r_c.plans) == len(r_m0.plans) and len(r_c.plans) >= 2
    assert r_c.plans[0].answers == r_m0.plans[0].answers
    assert len({p.proof_graph.graph_id for p in r_c.plans}) == len(r_c.plans)


def test_06_multigoal_focus_option_b_invariance_and_focus() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    fr_sg, gs_sg = _make_complex_single_goal_pyr("T06_SG")
    b3_off = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": False})
    b3_on = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **{**P.OPTIMIZED_S2_SEARCH_FLAGS, "preserve_multigoal_focus_across_plans": True})

    r_sg_off = planner.plan(frame=fr_sg, goal_specs=gs_sg, budget=b3_off)
    r_sg_on = planner.plan(frame=fr_sg, goal_specs=gs_sg, budget=b3_on)
    assert r_sg_off.telemetry["expanded_states"] == r_sg_on.telemetry["expanded_states"]
    assert len(r_sg_off.plans) == len(r_sg_on.plans)

    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    fr_mg, gs_mg = _make_reg_sq_pyr("T06_MG", multigoal=True)
    r_mg_on = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol, **_opt_c_kw()), frame=fr_mg, goal_specs=gs_mg, budget=b3_on)
    assert r_mg_on.status == "GOAL_VERIFIED" and len(r_mg_on.plans) >= 2


def test_07_mixed_domain_guards_and_real_selective_normalization() -> None:
    pol_base = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    fr, gs = _make_complex_single_goal_pyr("T07_MIX")
    st = make_initial_search_state(fr)
    pts = {oid: o.exact_value for oid, o in st.objects.items() if o.object_kind == "point3"}
    real_cands = _generate_candidates(st, fr, gs[0], mode="v2")
    assert len(real_cands) >= 2

    art_exp = copy.deepcopy(pol_base.artifact)
    art_exp["trained_ops"] = sorted({c["operator_id"] for c in real_cands})
    art_exp["trained_goals"] = [gs[0].goal_kind]
    pol_exp = P.ConstructionPolicy(artifact=art_exp, file_sha256="b" * 64)

    mixed_cands = list(real_cands) + [{"operator_id": "op.sphere_plane_intersection", "inputs": {}, "params": {}}]

    # selective_normalized: real in-domain candidates normalized (>=0), OOD candidate stays exactly 0.0
    g_sel = P.PolicyGuide(policy=pol_exp, enforce_trained_domain_guard=True, mixed_domain_mode="selective_normalized", fast_linear_scoring=True)
    offs_sel = g_sel.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), mixed_cands, state_heuristic=1.0, pts=pts)
    assert offs_sel is not None and len(offs_sel) == len(mixed_cands)
    assert offs_sel[-1] == 0.0
    assert all(x >= 0.0 for x in offs_sel[:-1])
    assert any(x > 0.0 for x in offs_sel[:-1])

    # safe_fallback: rejects mixed set containing any OOD candidate
    g_safe = P.PolicyGuide(policy=pol_exp, enforce_trained_domain_guard=True, mixed_domain_mode="safe_fallback", fast_linear_scoring=True)
    assert g_safe.offsets_for_candidates(st, fr.chart_metric, gs, list(gs), mixed_cands, state_heuristic=1.0, pts=pts) is None
    assert g_safe.skip_reasons.get("out_of_trained_domain", 0) == 1

    # Malformed explicit metadata & unknown mode fail closed
    art_bad = copy.deepcopy(art_exp)
    art_bad["trained_ops"] = []
    g_bad = P.PolicyGuide(policy=P.ConstructionPolicy(artifact=art_bad, file_sha256="c" * 64), enforce_trained_domain_guard=True)
    assert g_bad.is_in_trained_domain(real_cands, gs) is False

    g_bad_mode = P.PolicyGuide(policy=pol_exp, enforce_trained_domain_guard=True, mixed_domain_mode="unsupported_mode")
    assert g_bad_mode.is_in_trained_domain(real_cands, gs) is False


def test_08_frontier_semantics_after_policy_stop() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T08_FR")
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    g_rekey = P.PolicyGuide(policy=pol, **_opt_c_kw(rekey_frontier_on_stop=True))
    g_keep = P.PolicyGuide(policy=pol, **_opt_c_kw(rekey_frontier_on_stop=False))
    r_rekey = P.plan_with_policy_fallback(planner, policy_guide=g_rekey, frame=fr, goal_specs=gs, budget=b3)
    r_keep = P.plan_with_policy_fallback(planner, policy_guide=g_keep, frame=fr, goal_specs=gs, budget=b3)

    assert r_rekey.status == r_keep.status == "GOAL_VERIFIED"
    assert r_rekey.plans[0].answers == r_keep.plans[0].answers
    assert g_rekey.telemetry()["rekey_frontier_on_stop"] is True
    assert g_keep.telemetry()["rekey_frontier_on_stop"] is False


def test_09_controller_fallback_on_exception_timeout_and_nonfinite() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_reg_sq_pyr("T09_FB", multigoal=True)
    budget = SearchBudget(max_plans=1, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    class _NaNPolicy:
        artifact = copy.deepcopy(P.load_policy_artifact(MS_V1_PATH).artifact)
        file_sha256 = "d" * 64
        _fast_hidden = 1
        _v2_cols = ()

        def score(self, feats: list[list[float]]) -> list[float]:
            return [float("nan") for _ in feats]

    g_nan = P.PolicyGuide(policy=_NaNPolicy(), max_failures=1, fast_linear_scoring=False)
    r_nan = P.plan_with_policy_fallback(planner, policy_guide=g_nan, frame=fr, goal_specs=gs, budget=budget)
    assert r_nan.status == "GOAL_VERIFIED"
    assert g_nan.disabled_reason in ("NON_FINITE_SCORES", "POLICY_RUNTIME_FAULT")

    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    g_to = P.PolicyGuide(policy=pol, **_opt_c_kw(max_call_ms=0.0, skip_single_candidate=False, calibrated_adaptive_gate=False))
    r_to = P.plan_with_policy_fallback(planner, policy_guide=g_to, frame=fr, goal_specs=gs, budget=budget)
    assert r_to.status == "GOAL_VERIFIED"
    assert g_to.disabled_reason == "POLICY_TIMEOUT"


def test_10_policy_budget_and_stall_cutoff() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T10_STL")
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    g_stall = P.PolicyGuide(policy=pol, **_opt_c_kw(stall_expansions=1, skip_single_candidate=False, calibrated_adaptive_gate=False))
    r_stall = P.plan_with_policy_fallback(planner, policy_guide=g_stall, frame=fr, goal_specs=gs, budget=b3)
    assert r_stall.status == "GOAL_VERIFIED"
    assert g_stall.disabled_reason == "SWITCH_TO_M0_ON_STALL"


def test_11_per_case_plan_equivalence_and_zero_diff_bundle_validation() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T11_EQ")
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    res = planner.plan(frame=fr, goal_specs=gs, budget=b3)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2

    scenes = [PA.compile_proof_graph_to_scene3d(fr, p.proof_graph, p.presentation_graph) for p in res.plans]
    v_cached = PA.validate_multiplan_switching(fr, res.plans, compiled_scenes=scenes)
    v_fresh = PA.validate_multiplan_switching(fr, res.plans)
    assert json.dumps(v_cached, sort_keys=True) == json.dumps(v_fresh, sort_keys=True)
    assert v_cached["valid"] is True and v_cached["plans_count"] == len(res.plans)


def test_12_artifact_identity_and_fail_closed_validation(tmp_path: Path) -> None:
    with pytest.raises(P.PolicyLoadError) as ei:
        P.load_policy_artifact(MS_V1_PATH, expected_sha256="f" * 64)
    assert ei.value.code == "CHECKSUM_MISMATCH"

    bad_file = tmp_path / "bad_policy.json"
    art = copy.deepcopy(P.load_policy_artifact(MS_V1_PATH).artifact)
    art["weights"]["w"] = art["weights"]["w"][:-1]
    bad_file.write_text(json.dumps(art), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as ei2:
        P.load_policy_artifact(bad_file)
    assert ei2.value.code in ("CHECKSUM_MISMATCH", "CORRUPTED_WEIGHTS")

    art2 = copy.deepcopy(P.load_policy_artifact(MS_V1_PATH).artifact)
    art2["schema_version"] = "unknown-schema/99"
    with pytest.raises(P.PolicyLoadError) as ei3:
        P.validate_policy_artifact(art2)
    assert ei3.value.code == "INCOMPATIBLE_ARTIFACT_SCHEMA"


def test_13_product_path_payload_parity_and_option_d_parity() -> None:
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T13_OPTD")
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    res = P.plan_with_policy_fallback(planner, policy_guide=P.PolicyGuide(policy=pol, **_opt_c_kw()), frame=fr, goal_specs=gs, budget=b3)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2

    bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
    opt_d = PA.compile_single_verified_plan_payload(fr, res.plans[0], plan_index=1)
    assert opt_d["event"] == "FIRST_VERIFIED_PLAN_READY"
    assert opt_d["contract_ready"] is True
    assert json.dumps(opt_d["plan"], sort_keys=True, default=str) == json.dumps(bundle["plans"][0], sort_keys=True, default=str)

    wrapper = {
        "status": "SERVED",
        "answer": res.plans[0].answer,
        "scene3d": opt_d["plan"]["scene3d"],
        "multiplan_bundle": bundle,
    }
    assert wrapper["scene3d"] == bundle["plans"][0]["scene3d"]


def test_14_complete_bundle_timing_boundaries_and_milestones() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    fr, gs = _make_complex_single_goal_pyr("T14_MS")
    b3 = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)
    res = planner.plan(frame=fr, goal_specs=gs, budget=b3)
    assert res.status == "GOAL_VERIFIED" and len(res.plans) >= 2
    tel = res.telemetry
    ms = tel["plan_milestones"]
    assert tel["first_plan_elapsed_ms"] <= tel["search_ms"] + 1e-6
    assert tel["first_plan_verification_ms"] <= sum(m["verification_ms"] for m in ms) + 1e-6
    opt_d = PA.compile_single_verified_plan_payload(fr, res.plans[0], plan_index=1)
    assert opt_d["verification"]["presentation_valid"] is True
    assert opt_d["verification"]["proof_and_scene_passed"] is True


def test_15_per_search_cache_isolation_and_cache_version_intact() -> None:
    from app.main import CACHE_VERSION  # noqa: E402

    assert_cache_policy_at_least("176")
    pol = P.load_policy_artifact(MS_V1_PATH, expected_sha256=C0.MS_V1_SHA)
    planner = DynamicConstructionPlanner(mode="v2")
    fr_ortho, gs_ortho = _make_reg_sq_pyr("T15_ORTHO")
    fr_obl, gs_obl = _make_oblique_tri_frame("T15_OBL")
    b2 = SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600, **P.OPTIMIZED_S2_SEARCH_FLAGS)

    g1 = P.PolicyGuide(policy=pol, **_opt_c_kw())
    g2 = P.PolicyGuide(policy=pol, **_opt_c_kw())
    assert g1._state_topo_cache is not g2._state_topo_cache
    assert g1._goal_target_cache is not g2._goal_target_cache

    r_before = planner.plan(frame=fr_ortho, goal_specs=gs_ortho, budget=b2, policy_guide=g1)
    _ = planner.plan(frame=fr_obl, goal_specs=gs_obl, budget=b2, policy_guide=g1)
    r_after = planner.plan(frame=fr_ortho, goal_specs=gs_ortho, budget=b2, policy_guide=g1)
    assert r_before.status == r_after.status == "GOAL_VERIFIED"
    assert r_before.plans[0].answers_exact == r_after.plans[0].answers_exact
