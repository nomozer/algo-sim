# -*- coding: utf-8 -*-
"""SBRC mandatory Stage-B controller tests (stage-b-search-budget-runtime-closure).

Covers: Stage A unaffected, Stage B only after verified Plan 1, shared global budget accounting, continuation budget
exhaustion, progress-aware stopping, max-plans semantics, frontier exhaustion, P75_70 method preservation, same-frontier
resume, learned-policy fallback, cancellation/timeout, partial verified result preservation, deterministic reproducibility,
student-facing output safety and unchanged product defaults.
"""
from __future__ import annotations

import copy
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
import json
import math
from pathlib import Path

import pytest

from app.main import CACHE_VERSION
from app.simulation.construction import policy as P
from app.simulation.construction.graph import graph_sha256
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget
from app.simulation.construction.presentation_adapter import (
    _method_theorem_family,
    compile_multiplan_scene3d_bundle,
    project_student_facing_construction_bundle,
    validate_projected_student_bundle,
)
from app.simulation.construction.state import InitialGeometryFrame, PendingConstruction, build_initial_frame
from app.simulation.construction.verifier import verify_full_proof_and_scene
from app.simulation.geometry import exact as E, metric as M, section as SEC
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[3]
P75_JSON = REPO_ROOT / "backend/tests/fixtures/integration/local-native-policy-adoption/PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json"
FROZEN = "optimized-s2-deep-prereq-certified"
CAND = "optimized-s2-deep-prereq-certified-stage-b-progress"
_CASES: dict[str, tuple] = {}


def _case(cid: str):
    if not _CASES:
        doc = json.loads(P75_JSON.read_text(encoding="utf-8"))
        for c in doc["cases"]:
            pend = [PendingConstruction(p["req_id"], p["operator_id"], p["output_label"], p["input_refs"], p.get("params") or {}) for p in c["pending"]]
            fr = build_initial_frame(case_id=c["case_id"], problem_text=c["problem_text"], solid_spec=c["solid_spec"], chart_premises=c["chart_premises"], pending_constructions=pend, length_unit="a")
            gs = tuple(GoalSpec(g["goal_kind"], dict(g["operands"]), g.get("length_unit", "a")) for g in c["goal_specs"])
            _CASES[c["case_id"]] = (fr, gs, c["problem_text"])
    return _CASES[cid]


def _budget(engine: str, **kw) -> SearchBudget:
    base = {"max_plans": 3, "max_depth": 8, "max_expanded_states": 250, "max_candidate_operators": 600, "max_wall_clock_ms": 30000.0, **P.SEARCH_ENGINES[engine]}
    base.update(kw)
    return SearchBudget(**base)


def _rel98_guide(**over):
    prof = P.MODEL2_POLICY_PROFILES["unified_rel98_consolidated"]
    pol = P._load_pinned_policy(str(Path(P.__file__).resolve().parents[3] / prof["default_path"]), prof["default_sha256"])
    kw = dict(
        policy=pol, beta=float(prof["beta"]), first_plan_only=False, goal_scoped_first_plan_only=True, rekey_frontier_on_stop=True,
        stall_expansions=36, share_operator_results=True, fast_linear_scoring=True, skip_single_candidate=True, local_offset_only=True,
        calibrated_adaptive_gate=True, min_candidates=2, m0_ambiguity_margin=1.5, enforce_trained_domain_guard=False,
        mixed_domain_mode="selective_normalized", max_call_ms=60000.0,  # timing guard neutralised => deterministic trajectory
    )
    kw.update(over)
    return P.PolicyGuide(**kw)


def _run(cid: str, engine: str, guide=None, **kw):
    fr, gs, _ = _case(cid)
    return DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=gs, budget=_budget(engine, **kw), policy_guide=guide)


def test_product_defaults_and_frozen_engine_unchanged() -> None:
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert_cache_policy_at_least("176")
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert SearchBudget().stage_b_max_expansions is None and SearchBudget().stage_b_progress_window is None
    assert "stage_b_progress_window" not in P.SEARCH_ENGINES[FROZEN] and "stage_b_max_expansions" not in P.SEARCH_ENGINES[FROZEN]
    cand = dict(P.SEARCH_ENGINES[CAND])
    assert cand.pop("stage_b_progress_window") == 128
    assert cand == dict(P.SEARCH_ENGINES[FROZEN])
    assert not cand.get("enable_partial_order_reduction", False)
    assert "stage_b_progress_window" not in SearchBudget().to_dict()
    assert _budget(CAND).to_dict()["stage_b_progress_window"] == 128


def test_stage_a_trajectory_identical_and_stage_b_bounded_on_p75_47() -> None:
    # Run on P75_46: since the circumsphere takes an on-axis midpoint as its centre without a mediator plane, P75_47
    # reaches three plans before Stage B matters (MAX_PLANS_REACHED); P75_46 still drives the frozen engine to the
    # global budget and the candidate to the progress limit, which is what this test guards. (Name kept for history.)
    a = _run("P75_46_mg_cuboid", FROZEN, _rel98_guide())
    b = _run("P75_46_mg_cuboid", CAND, _rel98_guide())
    ta, tb = a.telemetry, b.telemetry
    assert a.status == b.status == "GOAL_VERIFIED"
    assert (ta["first_plan_expanded_states"], ta["first_plan_candidate_operators_evaluated"]) == (tb["first_plan_expanded_states"], tb["first_plan_candidate_operators_evaluated"])
    assert {graph_sha256(p.proof_graph) for p in a.plans} == {graph_sha256(p.proof_graph) for p in b.plans}
    assert ta["stop_reason"] == "GLOBAL_EXPANSION_BUDGET_EXHAUSTED"
    assert tb["stop_reason"] == "CONTINUATION_PROGRESS_LIMIT"
    assert tb["stage_b"]["expanded"] == 128 and tb["stage_b"]["expanded"] < ta["stage_b"]["expanded"]
    assert tb["expanded_states"] <= 250


def test_p75_70_three_plans_two_theorem_families_preserved() -> None:
    r = _run("P75_70_m0_regtri_vol", CAND, _rel98_guide())
    assert r.status == "GOAL_VERIFIED" and len(r.plans) == 3
    assert r.telemetry["stop_reason"] == "MAX_PLANS_REACHED"
    assert len({_method_theorem_family(p.proof_graph) for p in r.plans}) >= 2
    gaps = [b["expanded_states"] - a["expanded_states"] for a, b in zip(r.telemetry["plan_milestones"], r.telemetry["plan_milestones"][1:])]
    assert all(g < 128 for g in gaps)


def test_stage_b_starts_only_after_verified_plan_one() -> None:
    full = _run("P75_70_m0_regtri_vol", CAND, _rel98_guide())
    zero = _run("P75_70_m0_regtri_vol", CAND, _rel98_guide(), stage_b_max_expansions=0)
    assert zero.status == "GOAL_VERIFIED" and len(zero.plans) == 1
    assert zero.telemetry["stop_reason"] == "CONTINUATION_BUDGET_EXHAUSTED"
    assert zero.telemetry["stage_b"]["expanded"] == 0
    assert zero.telemetry["first_plan_expanded_states"] == full.telemetry["first_plan_expanded_states"]
    assert zero.plans[0].verification_report.passed


def test_global_budget_is_shared_not_regranted() -> None:
    r = _run("P75_47_mg_rtri", CAND, _rel98_guide(), max_expanded_states=40)
    t = r.telemetry
    assert t["expanded_states"] <= 40
    assert t["stop_reason"] == "GLOBAL_EXPANSION_BUDGET_EXHAUSTED"
    assert r.status == "GOAL_VERIFIED" and len(r.plans) >= 1


def test_fixed_continuation_budget_exhaustion_keeps_plans() -> None:
    r = _run("P75_70_m0_regtri_vol", CAND, _rel98_guide(), stage_b_max_expansions=50)
    assert r.status == "GOAL_VERIFIED" and len(r.plans) >= 1
    assert r.telemetry["stop_reason"] == "CONTINUATION_BUDGET_EXHAUSTED"
    assert r.telemetry["stage_b"]["expanded"] == 50
    for p in r.plans:
        assert p.verification_report.passed


def test_max_plans_one_never_enters_stage_b() -> None:
    r = _run("P75_47_mg_rtri", CAND, _rel98_guide(), max_plans=1)
    assert r.status == "GOAL_VERIFIED" and len(r.plans) == 1
    assert r.telemetry["stop_reason"] == "MAX_PLANS_REACHED"
    assert r.telemetry["stage_b"]["expanded"] == 0


def test_frontier_exhaustion_reported_before_window() -> None:
    eng_kw = dict(P.SEARCH_ENGINES["optimized"])
    fr, gs, _ = _case("P75_47_mg_rtri")
    bd = SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=30000.0, stage_b_progress_window=128, **eng_kw)
    r = DynamicConstructionPlanner(mode="v2").plan(frame=fr, goal_specs=gs, budget=bd)
    assert r.status == "GOAL_VERIFIED"
    assert r.telemetry["stop_reason"] == "FRONTIER_EXHAUSTED"


def test_same_frontier_resume_respects_window() -> None:
    fr, gs, _ = _case("P75_47_mg_rtri")
    pl = DynamicConstructionPlanner(mode="v2")
    bd = _budget(CAND)
    a = pl.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=_rel98_guide(), stop_after_first_plan=True)
    ck = a.continuation_checkpoint
    assert ck is not None and a.telemetry["stop_reason"] == "STOP_AFTER_FIRST_PLAN"
    r_m0 = pl.plan(frame=fr, goal_specs=gs, budget=bd, resume_checkpoint=ck, rekey_on_resume=True)
    r_l = pl.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=_rel98_guide(), resume_checkpoint=ck, rekey_on_resume=False)
    for r in (r_m0, r_l):
        assert r.status == "GOAL_VERIFIED" and len(r.plans) >= 1
        assert r.telemetry["stop_reason"] in ("CONTINUATION_PROGRESS_LIMIT", "GLOBAL_EXPANSION_BUDGET_EXHAUSTED", "MAX_PLANS_REACHED", "FRONTIER_EXHAUSTED")
        assert r.telemetry["stage_b"]["expanded"] <= 128


def test_learned_policy_fault_falls_back_to_m0_under_candidate_engine() -> None:
    g = _rel98_guide(skip_single_candidate=False)
    bad = copy.deepcopy(g.policy.artifact)
    bad["weights"]["b"] = math.nan
    g.policy = P.ConstructionPolicy(artifact=bad, file_sha256="nan_test")
    r = _run("P75_70_m0_regtri_vol", CAND, g)
    assert r.status == "GOAL_VERIFIED" and len(r.plans) >= 1
    assert g.disabled_reason is not None


def test_cancellation_fails_closed_and_recovers() -> None:
    fr, gs, _ = _case("P75_47_mg_rtri")
    pl = DynamicConstructionPlanner(mode="v2")
    r_to = pl.plan(frame=fr, goal_specs=gs, budget=_budget(CAND, max_wall_clock_ms=0.001))
    assert r_to.status == "SEARCH_TIMEOUT" and not r_to.plans
    r_ok = pl.plan(frame=fr, goal_specs=gs, budget=_budget(CAND), policy_guide=_rel98_guide())
    assert r_ok.status == "GOAL_VERIFIED" and r_ok.plans


def test_deterministic_reproducibility() -> None:
    sigs = []
    for _ in range(2):
        r = _run("P75_70_m0_regtri_vol", CAND, _rel98_guide())
        t = r.telemetry
        sigs.append((r.status, t["expanded_states"], t["candidate_operators_evaluated"], tuple(sorted(graph_sha256(p.proof_graph) for p in r.plans)), t["stop_reason"]))
    assert sigs[0] == sigs[1]


def test_all_plans_replay_and_student_projection_safe() -> None:
    fr, gs, pt = _case("P75_70_m0_regtri_vol")
    r = _run("P75_70_m0_regtri_vol", CAND, _rel98_guide())
    bundle = compile_multiplan_scene3d_bundle(fr, r.plans)
    for i, p in enumerate(r.plans):
        rep = verify_full_proof_and_scene(p.proof_graph, fr.chart_metric, scene3d=bundle["plans"][i]["scene3d"], strict_node_replay=True, replay_cache=None)
        assert rep.passed
    sb = project_student_facing_construction_bundle(bundle)
    chk = validate_projected_student_bundle(sb, target_answers=list(r.plans[0].answers.values()), given_texts=[pt])
    assert chk["valid"], chk
    assert all("answer" not in pl and "answers" not in pl for pl in sb["plans"])


def test_cancellation_timeout_recovery_and_concurrent_search_isolation() -> None:
    m_id = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    m_s = (("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1"))
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(3)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(2), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(2), Fraction(2), Fraction(0)),
        "D": E.Vec3(Fraction(0), Fraction(2), Fraction(0)),
    }
    poly = SEC.Polyhedron((pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]), ((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)))
    fr = InitialGeometryFrame(
        case_id="c3_conc",
        problem_text="Cho chóp S.ABCD.",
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
    gs = (GoalSpec("distance_point_plane", {"point": "C", "plane": ["S", "A", "B"]}, "a"),)

    planner = DynamicConstructionPlanner(mode="v2")
    bd_to = SearchBudget(
        max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=0.001,
        **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
    )
    assert planner.plan(frame=fr, goal_specs=gs, budget=bd_to).status != "GOAL_VERIFIED"

    bd_ok = SearchBudget(
        max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified"],
    )
    r_rec = planner.plan(frame=fr, goal_specs=gs, budget=bd_ok)
    assert r_rec.status == "GOAL_VERIFIED" and len(r_rec.plans) >= 1

    pol = P.load_policy_artifact(REPO_ROOT / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH, expected_sha256=P.UNIFIED_REL98_MODEL2_POLICY_SHA256)

    def _job(_idx: int) -> tuple[str, str]:
        lp = DynamicConstructionPlanner(mode="v2")
        g = P.PolicyGuide(policy=pol, beta=0.75, first_plan_only=False, enforce_trained_domain_guard=False)
        r = P.plan_with_policy_fallback(lp, policy_guide=g, frame=fr, goal_specs=gs, budget=bd_ok)
        return r.status, str(r.plans[0].answer)

    with ThreadPoolExecutor(max_workers=4) as ex:
        outs = list(ex.map(_job, range(4)))
    assert all(st == "GOAL_VERIFIED" for st, _ in outs)
    assert len({ans for _, ans in outs}) == 1
