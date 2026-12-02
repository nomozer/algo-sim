# -*- coding: utf-8 -*-
"""Unit & parity tests for V2 (`construction-policy-features/2`, 133-dim/compact), L3 fused sparse scoring & L1 exclusive timers."""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import random

import pytest

from app.simulation.construction import policy as P
from app.simulation.construction.invariance import relabel_frame_and_goal
from app.simulation.construction.objects import SphereWitness
from app.simulation.construction.operators import GoalSpec
from app.simulation.construction.planner import (
    DynamicConstructionPlanner,
    SearchBudget,
    _collect_typed_views,
    _compute_heuristic,
    _generate_candidates,
)
from app.simulation.construction.state import InitialGeometryFrame, build_initial_frame, make_initial_search_state
from app.simulation.geometry import exact as E
from app.simulation.geometry import metric as M

REPO_ROOT = Path(__file__).resolve().parents[3]


def _make_v2_artifact(fnames: list[str], *, hidden: int = 0, seed: int = 42) -> dict:
    rng = random.Random(seed)
    d = len(fnames)
    mean = [rng.uniform(-0.1, 0.25) for _ in range(d)]
    std = [rng.uniform(0.3, 1.4) for _ in range(d)]
    if hidden == 0:
        weights = {"w": [rng.uniform(-0.7, 0.7) for _ in range(d)], "b": rng.uniform(-0.15, 0.15)}
        param_count = d + 1
    else:
        s = 1.0 / (d ** 0.5)
        weights = {
            "W1": [[rng.uniform(-s, s) for _ in range(d)] for _ in range(hidden)],
            "b1": [0.0] * hidden,
            "w2": [rng.uniform(-0.4, 0.4) for _ in range(hidden)],
            "b2": 0.0,
        }
        param_count = hidden * d + hidden + hidden + 1
    art = {
        "schema_version": P.POLICY_ARTIFACT_SCHEMA,
        "feature_schema": P.POLICY_FEATURE_SCHEMA_V2,
        "feature_names": fnames,
        "operator_contract": P.operator_contract_hash_v2(),
        "architecture": {"type": "linear" if hidden == 0 else "mlp_tanh", "hidden": hidden},
        "normalization": {"mean": mean, "std": std},
        "weights": weights,
        "parameter_count": param_count,
        "model_id": "test-v2-policy",
        "model_version": "v2-test",
    }
    art["weights_sha256"] = P.weights_payload_sha256(art)
    return art


def _pyramid_frame():
    return build_initial_frame(
        case_id="V2_PYR",
        problem_text="Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc (ABCD), SA = 4a.",
        solid_spec={"solid_name": "S.ABCD", "solid_type": "pyramid", "apex": "S", "base_vertices": ["A", "B", "C", "D"], "quote": "Cho hình chóp S.ABCD"},
        chart_premises=[
            {"id": "p1", "role": "premise", "kind": "polygon_shape", "shape": "square", "points": ["A", "B", "C", "D"], "quotes": ["đáy ABCD là hình vuông"]},
            {"id": "p2", "role": "premise", "kind": "length", "measure": "segment", "points": ["A", "B"], "value": "2a", "quotes": ["cạnh 2a"]},
            {"id": "p3", "role": "premise", "kind": "perpendicular", "points_a": ["S", "A"], "points_b": ["A", "B", "C", "D"], "quotes": ["SA vuông góc (ABCD)"]},
            {"id": "p4", "role": "premise", "kind": "length", "measure": "segment", "points": ["S", "A"], "value": "4a", "quotes": ["SA = 4a"]},
        ],
        pending_constructions=[],
        length_unit="a",
    )


def test_v1_contract_preserved_and_v2_manifest_clean() -> None:
    assert P.FEATURE_DIM == 86
    assert P.operator_contract_hash() == "a6dd514b48a50638"
    assert P.V2_FEATURE_DIM == 133
    assert len(P.V2_OPERATOR_IDS) == 33
    assert len(P.V2_GOAL_KINDS) == 30
    assert len(P.V2_WITNESS_RELATIONS) == 18

    manifest = P.build_v2_feature_manifest()
    assert len(manifest) == 133
    assert all(e["available_pre_execution"] and e["vertex_label_invariant"] for e in manifest)
    for bad_tok in ("answer", "oracle", "case_id", "label=", "xyz", "coord"):
        assert not any(bad_tok in n for n in P.V2_FEATURE_NAMES), bad_tok


def test_v2_vertex_label_invariance_including_cycle3_and_multigoal() -> None:
    fr = _pyramid_frame()
    goals = (
        GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        GoalSpec("distance_skew_lines", {"line1": ["S", "A"], "line2": ["B", "D"]}, "a"),
    )
    mapping = {"S": "Z Apex", "A": "P0", "B": "P1", "C": "P2", "D": "P3"}
    # Clean single-token vertex relabeling
    mapping = {"S": "W", "A": "P", "B": "Q", "C": "R", "D": "U"}
    fr_r, g0_r = relabel_frame_and_goal(fr, goals[0], mapping)
    _, g1_r = relabel_frame_and_goal(fr, goals[1], mapping)
    goals_r = (g0_r, g1_r)

    planner = DynamicConstructionPlanner(mode="v2")
    logs = []
    for f, gs in ((fr, goals), (fr_r, goals_r)):
        log = P.ExperienceLog(use_v2_features=True)
        res = planner.plan(frame=f, goal_specs=gs, budget=SearchBudget(max_plans=1, **P.OPTIMIZED_S2_SEARCH_FLAGS), experience=log)
        assert res.status == "GOAL_VERIFIED"
        feats = [tuple(c["features"]) for ex in log.expansions for c in ex["candidates"]]
        assert all(len(fv) == 133 for fv in feats)
        logs.append(sorted(feats))
    assert logs[0] == logs[1]

    # Cycle 3 H1 sphere-plane frame invariance (with two points on plane relabeled)
    eye = M.Metric(((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    fr_sph = InitialGeometryFrame(
        case_id="H1_INV",
        problem_text="sph",
        length_unit="a",
        chart_metric=eye,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={"A": E.Point3.of(0, 0, 2), "B": E.Point3.of(1, 0, 2), "C": E.Point3.of(0, 1, 2)},
        lines={},
        segments={},
        planes={"pl_cut": E.Plane3.through(E.Point3.of(0, 0, 2), E.Point3.of(1, 0, 2), E.Point3.of(0, 1, 2))},
        polyhedron=None,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
        spheres={"sph_0": SphereWitness(center=E.Point3.of(0, 0, 5), radius_sq=Fraction(25), rim_point=E.Point3.of(0, 0, 5))},
    )
    fr_sph_r = InitialGeometryFrame(
        case_id="H1_INV",
        problem_text="sph",
        length_unit="a",
        chart_metric=eye,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points={"X": E.Point3.of(0, 0, 2), "Y": E.Point3.of(1, 0, 2), "Z": E.Point3.of(0, 1, 2)},
        lines={},
        segments={},
        planes={"pl_cut": E.Plane3.through(E.Point3.of(0, 0, 2), E.Point3.of(1, 0, 2), E.Point3.of(0, 1, 2))},
        polyhedron=None,
        given_relations=(),
        source_fact_refs={"solid": ("s1",)},
        pending_constructions=(),
        spheres={"sph_0": SphereWitness(center=E.Point3.of(0, 0, 5), radius_sq=Fraction(25), rim_point=E.Point3.of(0, 0, 5))},
    )
    st1, st2 = make_initial_search_state(fr_sph), make_initial_search_state(fr_sph_r)
    g_sph = GoalSpec("sphere_plane_section_radius", {"sphere": "sph_0", "plane": "pl_cut"}, "a")
    c1 = _generate_candidates(st1, fr_sph, g_sph, mode="v2", typed_views=_collect_typed_views(st1))
    c2 = _generate_candidates(st2, fr_sph_r, g_sph, mode="v2", typed_views=_collect_typed_views(st2))
    v1 = P.candidate_features_v2_batch(st1, eye, (g_sph,), [g_sph], c1, state_heuristic=1.0)
    v2 = P.candidate_features_v2_batch(st2, eye, (g_sph,), [g_sph], c2, state_heuristic=1.0)
    assert v1 == v2 and len(v1[0]) == 133


def test_v2_fused_sparse_numerical_and_trajectory_parity_plus_l1_timers(tmp_path: Path) -> None:
    fr = _pyramid_frame()
    goals = (GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),)
    st = make_initial_search_state(fr)
    cands = _generate_candidates(st, fr, goals[0], mode="v2", typed_views=_collect_typed_views(st))
    for c in cands:
        c["goal_kind"] = goals[0].goal_kind
    h0 = _compute_heuristic(st, goals)

    compact_names = list(P.V2_FEATURE_NAMES[:104]) + [
        "g1_all_inputs_goal_operand",
        "g1_cand_rel_overlaps_unmet_goal",
        "g1_inputs_on_target_plane_frac",
        "g2_slot0_rel_deg_diff",
        "g2_slot0_perp_lp_diff",
        "g3_top_pending_exact_match",
        "g4_op_estimated_cost_norm",
        "g4_shared_unmet_goals_count",
    ]
    for fnames, tag in ((list(P.V2_FEATURE_NAMES), "full133"), (compact_names, "compact")):
        art = _make_v2_artifact(fnames, hidden=0, seed=11 if tag == "full133" else 22)
        pfile = tmp_path / f"{tag}.json"
        pfile.write_text(json.dumps(art, sort_keys=True), encoding="utf-8")
        pol_dense = P.load_policy_artifact(pfile)
        pol_fast = P.load_policy_artifact(pfile)

        raw_feats = P.candidate_features_v2_batch(st, fr.chart_metric, goals, list(goals), cands, state_heuristic=h0)
        s_dense = pol_dense.score(raw_feats)
        s_fast = pol_fast.score_candidates_fast(st, fr.chart_metric, goals, list(goals), cands, state_heuristic=h0)
        assert len(s_dense) == len(s_fast) == len(cands)
        assert max(abs(a - b) for a, b in zip(s_dense, s_fast)) < 1e-11

        planner = DynamicConstructionPlanner(mode="v2")
        g_d = P.PolicyGuide(policy=pol_dense, beta=0.6, fast_linear_scoring=False, skip_single_candidate=False, max_call_ms=1e9)
        g_f = P.PolicyGuide(policy=pol_fast, beta=0.6, fast_linear_scoring=True, skip_single_candidate=True, max_call_ms=1e9)
        b = SearchBudget(max_plans=2, enable_phase_profiling=True, **P.OPTIMIZED_S2_SEARCH_FLAGS)
        r_d = planner.plan(frame=fr, goal_specs=goals, budget=b, policy_guide=g_d)
        r_f = planner.plan(frame=fr, goal_specs=goals, budget=b, policy_guide=g_f)
        assert r_d.status == r_f.status == "GOAL_VERIFIED"
        assert r_d.telemetry["expanded_states"] == r_f.telemetry["expanded_states"]
        assert [p.operator_lineage for p in r_d.plans] == [p.operator_lineage for p in r_f.plans]
        assert [p.answer for p in r_d.plans] == [p.answer for p in r_f.plans]
        prof = r_f.telemetry["phase_profile"]
        assert {"policy_gate_ms", "policy_feature_ms", "policy_score_ms"}.issubset(prof.keys())


def test_v2_validation_fail_closed(tmp_path: Path) -> None:
    art = _make_v2_artifact(list(P.V2_FEATURE_NAMES[:104]) + ["g1_all_inputs_goal_operand", "g1_all_inputs_goal_operand"], hidden=0)
    p = tmp_path / "dup.json"
    p.write_text(json.dumps(art), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as ei:
        P.load_policy_artifact(p)
    assert ei.value.code == "INCOMPATIBLE_FEATURE_SCHEMA"

    art2 = _make_v2_artifact(list(P.V2_FEATURE_NAMES), hidden=0)
    art2["operator_contract"] = "0000000000000000"
    art2["weights_sha256"] = P.weights_payload_sha256(art2)
    p2 = tmp_path / "badc.json"
    p2.write_text(json.dumps(art2), encoding="utf-8")
    with pytest.raises(P.PolicyLoadError) as ei2:
        P.load_policy_artifact(p2)
    assert ei2.value.code == "INCOMPATIBLE_OPERATOR_CONTRACT"


def test_shipped_v6_candidate_and_v5_pin_preserved() -> None:
    v5_path = REPO_ROOT / "backend" / P.DEFAULT_MODEL2_POLICY_PATH
    v5_pol = P.load_policy_artifact(v5_path, expected_sha256=P.DEFAULT_MODEL2_POLICY_SHA256)
    assert v5_pol.file_sha256 == "bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb"

    v6_path = REPO_ROOT / "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json"
    v6_pol = P.load_policy_artifact(v6_path)
    assert v6_pol.artifact["feature_schema"] == P.POLICY_FEATURE_SCHEMA_V2
    assert v6_pol.artifact["operator_contract"] == P.operator_contract_hash_v2()

    fr = _pyramid_frame()
    goals = (GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),)
    planner = DynamicConstructionPlanner(mode="v2")
    guide = P.PolicyGuide(policy=v6_pol, beta=0.5, fast_linear_scoring=True, skip_single_candidate=True)
    res = planner.plan(frame=fr, goal_specs=goals, budget=SearchBudget(max_plans=2, **P.OPTIMIZED_S2_SEARCH_FLAGS), policy_guide=guide)
    assert res.status == "GOAL_VERIFIED" and res.best_plan is not None

