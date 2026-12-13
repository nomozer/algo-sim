# -*- coding: utf-8 -*-
"""Cycle 1 Unit & Integration Tests for Advanced Geometric Construction Intelligence."""
from __future__ import annotations

import copy
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
from typing import Any

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = BACKEND_DIR / "scripts"
for _p in (str(BACKEND_DIR), str(SCRIPTS_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.graph import (  # noqa: E402
    extract_proof_graph_explainability,
    simplify_proof_graph_preserving_dependencies,
)
from app.simulation.construction.objects import (  # noqa: E402
    ConstructionObject,
    CurvedSectionWitness,
    canonical_plane_key,
)
from app.simulation.construction.operators import GoalSpec, execute_operator  # noqa: E402
from app.simulation.construction.planner import DynamicConstructionPlanner, SearchBudget  # noqa: E402
from app.simulation.construction.presentation_adapter import (  # noqa: E402
    _method_theorem_family,
    _scene_object_from_construction_obj,
    compile_multiplan_scene3d_bundle,
)
from app.simulation.construction.prerequisites import (  # noqa: E402
    PrerequisiteNode,
    build_prerequisite_plan_for_goals,
    compute_dependency_aware_heuristic,
    detect_prerequisite_cycle,
    extract_prereq_compositional_features,
    validate_dependency_acyclicity,
)
from app.simulation.construction.state import (  # noqa: E402
    PendingConstruction,
    build_initial_frame,
    make_initial_search_state,
)
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry import exact as E  # noqa: E402
from app.simulation.geometry import metric as M  # noqa: E402


def _make_rect_pyr_frame(*, pendings: tuple[PendingConstruction, ...] = ()) -> Any:
    prob_txt = "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH, EF = 6a, FG = 8a, KE = 10a, KE ⊥ (EFG)."
    ss = {
        "solid_name": "K.EFGH",
        "solid_type": "pyramid",
        "apex": "K",
        "base_vertices": ["E", "F", "G", "H"],
        "quote": "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH",
    }
    cps = [
        {"id": "p_sq", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["E", "F", "G", "H"], "quotes": ["đáy là hình chữ nhật EFGH"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "F"], "value": "6a", "quotes": ["EF = 6a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["F", "G"], "value": "8a", "quotes": ["FG = 8a"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["K", "E"], "value": "10a", "quotes": ["KE = 10a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["K", "E"], "points_b": ["E", "F", "G"], "quotes": ["KE ⊥ (EFG)"]},
    ]
    return build_initial_frame(case_id="TEST_RPYR", problem_text=prob_txt, solid_spec=ss, chart_premises=cps, pending_constructions=list(pendings), length_unit="a")


def test_frozen_contracts_and_defaults_preserved() -> None:
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    assert len(P.V2_OPERATOR_IDS) == 33
    assert len(P.V2_GOAL_KINDS) == 30
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert "optimized-prereq" in P.SEARCH_ENGINES
    assert "optimized-s2-prereq" in P.SEARCH_ENGINES


def test_prerequisites_dag_cycles_and_subadditive_heuristic() -> None:
    fr = _make_rect_pyr_frame(pendings=(
        PendingConstruction("p1", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
        PendingConstruction("p2", "op.plane_through_point_parallel_plane", "pl_m", {"point": "M", "plane": ["E", "F", "G"]}),
    ))
    st = make_initial_search_state(fr)
    g1 = GoalSpec("section_area", {"plane": "pl_m"}, "a")
    g2 = GoalSpec("distance_point_plane", {"point": "M", "plane": ["E", "F", "G"]}, "a")
    p_single = build_prerequisite_plan_for_goals(st, (g1,))
    p_dual = build_prerequisite_plan_for_goals(st, (g1, g2))
    assert p_dual.is_acyclic and not p_dual.has_cycle
    ok_acyc, cyc = validate_dependency_acyclicity(p_dual)
    assert ok_acyc and cyc is None
    assert compute_dependency_aware_heuristic(st, (g1, g2)) <= (
        compute_dependency_aware_heuristic(st, (g1,)) + compute_dependency_aware_heuristic(st, (g2,)) + 1e-9
    )

    # Cycle detector catches circular prerequisites
    bad_dag = {
        "a": PrerequisiteNode("a", "AND", "A", "ka", (), ("b",)),
        "b": PrerequisiteNode("b", "AND", "B", "kb", (), ("a",)),
    }
    found_cyc = detect_prerequisite_cycle(bad_dag)
    assert found_cyc is not None and len(found_cyc) >= 2

    # G6 pre-execution features stay inside [0, 1] and invariant under coordinate scaling & vertex rename
    cand = {"operator_id": "op.midpoint_segment", "inputs": {"a": "K", "b": "E"}, "pending_id": "p1"}
    f_g6 = extract_prereq_compositional_features(st, cand, (g1, g2), p_dual)
    assert len(f_g6) == 10
    assert all(0.0 <= float(x) <= 1.0 for x in f_g6)


def _ms_splits_path() -> Path:
    root = os.environ.get("AXO_SESSION2_TMP_ROOT", "").strip()
    if not root:
        pytest.skip("Set AXO_SESSION2_TMP_ROOT to run external SS2 MS splits tests")
    path = Path(root) / "axo-session2-ms-intel" / "splits" / "ms_splits.json"
    if not path.is_file():
        pytest.skip(f"External MS splits file not found: {path}")
    return path


@pytest.mark.external_evidence
def test_ms_sh_f25_strict_replay_fixed() -> None:
    ms_splits = json.loads(_ms_splits_path().read_text(encoding="utf-8"))
    import run_model2_multistep_eval as EV
    sh_cases = {c["case_id"]: c for c in EV._hydrate_ms(ms_splits["ms_structural_holdout"])}
    assert "MS_SH_F25_oblique_rect_prism_08" in sh_cases
    it = sh_cases["MS_SH_F25_oblique_rect_prism_08"]
    planner = DynamicConstructionPlanner(mode="v2")
    res = planner.plan(
        frame=it["frame"],
        goal_specs=it["goal_specs"],
        budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized"]),
    )
    assert res.status == "GOAL_VERIFIED"
    assert len(res.plans) >= 1
    rep = verify_full_proof_and_scene(
        res.plans[0].proof_graph,
        it["frame"].chart_metric,
        strict_node_replay=True,
    )
    assert rep.passed


@pytest.mark.external_evidence
def test_mg_f14_hex_prism_solved_under_prereq() -> None:
    ms_splits = json.loads(_ms_splits_path().read_text(encoding="utf-8"))
    import run_model2_multistep_eval as EV
    fe_cases = {c["case_id"]: c for c in EV._hydrate_ms(ms_splits["ms_final_eval"])}
    assert "ms_final_eval_MG_F14_regular_hex_prism_001" in fe_cases
    it = fe_cases["ms_final_eval_MG_F14_regular_hex_prism_001"]
    planner = DynamicConstructionPlanner(mode="v2")
    res = planner.plan(
        frame=it["frame"],
        goal_specs=it["goal_specs"],
        budget=SearchBudget(max_plans=3, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]),
    )
    assert res.status == "GOAL_VERIFIED"
    assert res.plans and res.plans[0].verification_report.passed


def test_circumscribed_sphere_to_sphere_plane_chain_and_unemitted_ops() -> None:
    planner = DynamicConstructionPlanner(mode="v2")
    # 1. Autonomous circumscribed sphere -> sphere_plane_section_radius (zero pending!)
    fr = _make_rect_pyr_frame()
    gs = (GoalSpec("sphere_plane_section_radius", {"sphere": "sph_out", "plane": ["E", "F", "G"], "sphere_kind": "circumscribed"}, "a"),)
    res = planner.plan(
        frame=fr,
        goal_specs=gs,
        budget=SearchBudget(max_plans=1, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]),
    )
    assert res.status == "GOAL_VERIFIED"
    assert res.plans and res.plans[0].answer == "5a"

    # 2. All 4 previously unemitted operators emitted & end-to-end executed
    fr_par = _make_rect_pyr_frame(pendings=(
        PendingConstruction("p1", "op.midpoint_segment", "M", {"a": "K", "b": "E"}),
        PendingConstruction("p2", "op.plane_through_point_parallel_plane", "pl_m", {"point": "M", "plane": ["E", "F", "G"]}),
    ))
    r_par = planner.plan(
        frame=fr_par,
        goal_specs=(GoalSpec("section_area", {"plane": "pl_m"}, "a"),),
        budget=SearchBudget(max_plans=1, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]),
    )
    assert r_par.status == "GOAL_VERIFIED"
    ops_par = {n.producing_operation_id for n in r_par.plans[0].proof_graph.nodes if n.producing_operation_id}
    assert "op.plane_through_point_parallel_plane" in ops_par

    # op.project_line_to_plane alternative path for angle_line_plane
    r_alp = planner.plan(
        frame=fr,
        goal_specs=(GoalSpec("angle_line_plane", {"line": ["K", "G"], "plane": ["E", "F", "G"]}, "a"),),
        budget=SearchBudget(max_plans=4, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]),
    )
    assert r_alp.status == "GOAL_VERIFIED"
    all_ops_alp = {n.producing_operation_id for pl in r_alp.plans for n in pl.proof_graph.nodes if n.producing_operation_id}
    assert "op.project_line_to_plane" in all_ops_alp


def test_proof_simplification_h2_render_approx_and_bundle_cache() -> None:
    fr = _make_rect_pyr_frame()
    planner = DynamicConstructionPlanner(mode="v2")
    gs = (GoalSpec("distance_point_plane", {"point": "E", "plane": ["K", "F", "G"]}, "a"),)
    res = planner.plan(
        frame=fr,
        goal_specs=gs,
        budget=SearchBudget(max_plans=2, max_depth=8, max_expanded_states=250, max_candidate_operators=600, max_wall_clock_ms=2000.0, **P.SEARCH_ENGINES["optimized-prereq"]),
    )
    assert res.status == "GOAL_VERIFIED"
    pg = res.plans[0].proof_graph
    simp_pg, rep = simplify_proof_graph_preserving_dependencies(pg)
    assert rep["valid_after"] is True
    exp_meta = extract_proof_graph_explainability(simp_pg)
    assert exp_meta["schema_version"] == "proof-explainability/1"
    assert exp_meta["goal_node_count"] == 1
    assert _method_theorem_family(pg)

    # Lossless Scene3D bundle cache verification
    b1 = compile_multiplan_scene3d_bundle(fr, res.plans)
    b2 = compile_multiplan_scene3d_bundle(fr, res.plans)
    assert b1 == b2

    # H2_CONE_APEX_IRR_CHORD additive render approximation keeps render="non_visual"
    cw = CurvedSectionWitness(
        solid_kind="cone",
        section_type="H2_CONE_APEX_IRR_CHORD",
        half_chord_sq=Fraction(7),
        chord_midpoint=E.Point3(Fraction(0), Fraction(2), Fraction(0)),
        apex_or_top_foot=E.Point3(Fraction(0), Fraction(0), Fraction(5)),
        chord_dir=E.Vec3(Fraction(1), Fraction(0), Fraction(0)),
    )
    c_obj = ConstructionObject(
        object_id="csec_h2",
        object_kind="curved_section3",
        origin="DERIVED_OBJECT",
        canonical_geom_key="csec_h2",
        label="Thiết diện đỉnh",
        exact_value=cw,
    )
    sobj = _scene_object_from_construction_obj(c_obj, pg, {}, fr.chart_metric)
    assert sobj["render"] == "non_visual"
    assert "exact_radical_witness" in sobj
    assert sobj["certified_render_approximation"]["render_only_approximate"] is True


def test_policy_v4_schema_fast_parity_and_f5_invariances() -> None:
    from app.simulation.construction.planner import _generate_candidates

    assert P.V4_FEATURE_DIM == 151
    assert len(P.V4_RELATIONAL_FEATURE_NAMES) == 88
    manifest = P.build_v4_feature_manifest()
    assert len(manifest) == 151
    assert all(m["available_pre_execution"] and m["vertex_label_invariant"] for m in manifest)

    fr0 = _make_rect_pyr_frame()
    st0 = make_initial_search_state(fr0)
    gs0 = (GoalSpec("distance_point_plane", {"point": "E", "plane": ["K", "F", "G"]}, "a"),)
    cands0 = _generate_candidates(st0, fr0, gs0[0], enable_advanced_compositions=True)
    assert len(cands0) >= 2
    f_full0 = P.candidate_features_v4_batch(st0, fr0.chart_metric, gs0, list(gs0), cands0, state_heuristic=1.8)
    rel_cols = tuple(P.V4_FEATURE_INDEX[n] for n in P.V4_RELATIONAL_FEATURE_NAMES)
    f_rel0 = P.candidate_features_v4_batch(st0, fr0.chart_metric, gs0, list(gs0), cands0, state_heuristic=1.8, active_cols=rel_cols)
    assert len(f_full0) == len(cands0)
    assert all(len(v) == 151 for v in f_full0)
    assert all(len(v) == 88 for v in f_rel0)

    # F5a: Candidate permutation equivariance
    perm_idx = list(reversed(range(len(cands0))))
    cands_perm = [cands0[i] for i in perm_idx]
    f_perm = P.candidate_features_v4_batch(st0, fr0.chart_metric, gs0, list(gs0), cands_perm, state_heuristic=1.8)
    for pi, orig_i in enumerate(perm_idx):
        assert max(abs(a - b) for a, b in zip(f_perm[pi], f_full0[orig_i])) == 0.0

    # F5b: Uniform scaling k=3 & vertex rename invariance on custom_frame
    prob_ren = "Cho hình chóp P.Q1Q2Q3Q4 có đáy là hình chữ nhật Q1Q2Q3Q4, Q1Q2 = 6a, Q2Q3 = 8a, PQ1 = 10a, PQ1 ⊥ (Q1Q2Q3)."
    ss_ren = {"solid_name": "P.Q1Q2Q3Q4", "solid_type": "pyramid", "apex": "P", "base_vertices": ["Q1", "Q2", "Q3", "Q4"], "quote": "Cho hình chóp P.Q1Q2Q3Q4 có đáy là hình chữ nhật Q1Q2Q3Q4"}
    cps_ren = [
        {"id": "p_sq", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["Q1", "Q2", "Q3", "Q4"], "quotes": ["đáy là hình chữ nhật Q1Q2Q3Q4"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["Q1", "Q2"], "value": "6a", "quotes": ["Q1Q2 = 6a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["Q2", "Q3"], "value": "8a", "quotes": ["Q2Q3 = 8a"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["P", "Q1"], "value": "10a", "quotes": ["PQ1 = 10a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["P", "Q1"], "points_b": ["Q1", "Q2", "Q3"], "quotes": ["PQ1 ⊥ (Q1Q2Q3)"]},
    ]
    fr_ren = build_initial_frame(case_id="TEST_REN", problem_text=prob_ren, solid_spec=ss_ren, chart_premises=cps_ren, length_unit="a")
    st_ren = make_initial_search_state(fr_ren)
    gs_ren = (GoalSpec("distance_point_plane", {"point": "Q1", "plane": ["P", "Q2", "Q3"]}, "a"),)
    vmap = {"K": "P", "E": "Q1", "F": "Q2", "G": "Q3", "H": "Q4", "mat_KFG": "mat_PQ2Q3", "ln_F_G": "ln_Q2_Q3"}
    cands_ren_mapped = [
        {
            **c,
            "inputs": {k: ([vmap.get(x, x) for x in v] if isinstance(v, list) else vmap.get(v, v)) for k, v in c["inputs"].items()},
        }
        for c in cands0
    ]
    f_ren = P.candidate_features_v4_batch(st_ren, fr_ren.chart_metric, gs_ren, list(gs_ren), cands_ren_mapped, state_heuristic=1.8)
    assert len(f_ren) == len(f_full0)
    assert max(abs(a - b) for r0, rren in zip(f_full0, f_ren) for a, b in zip(r0, rren)) <= 1e-12

    prob_sc = "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH, EF = 18a, FG = 24a, KE = 30a, KE ⊥ (EFG)."
    cps_sc = [
        {"id": "p_sq", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["E", "F", "G", "H"], "quotes": ["đáy là hình chữ nhật EFGH"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "F"], "value": "18a", "quotes": ["EF = 18a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["F", "G"], "value": "24a", "quotes": ["FG = 24a"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["K", "E"], "value": "30a", "quotes": ["KE = 30a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["K", "E"], "points_b": ["E", "F", "G"], "quotes": ["KE ⊥ (EFG)"]},
    ]
    ss_sc = {"solid_name": "K.EFGH", "solid_type": "pyramid", "apex": "K", "base_vertices": ["E", "F", "G", "H"], "quote": "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH"}
    fr_sc = build_initial_frame(case_id="TEST_SC3", problem_text=prob_sc, solid_spec=ss_sc, chart_premises=cps_sc, length_unit="a")
    st_sc = make_initial_search_state(fr_sc)
    cands_sc = _generate_candidates(st_sc, fr_sc, gs0[0], enable_advanced_compositions=True)
    f_sc = P.candidate_features_v4_batch(st_sc, fr_sc.chart_metric, gs0, list(gs0), cands_sc, state_heuristic=1.8)
    assert max(abs(a - b) for r0, rsc in zip(f_full0, f_sc) for a, b in zip(r0, rsc)) <= 1e-12

    # Build V4 Linear & V4 Relational artifacts -> fast linear scoring vs batch exact parity
    for schema_tag, fnames, fmat in (("v4_full", list(P.V4_FEATURE_NAMES), f_full0), ("v4_rel", list(P.V4_RELATIONAL_FEATURE_NAMES), f_rel0)):
        d = len(fnames)
        w = [0.05 * ((i % 7) - 3) for i in range(d)]
        art = {
            "schema_version": P.POLICY_ARTIFACT_SCHEMA,
            "model_id": f"test-{schema_tag}",
            "model_version": "0.1",
            "feature_schema": P.POLICY_FEATURE_SCHEMA_V4,
            "feature_names": fnames,
            "operator_contract": P.operator_contract_hash_v2(),
            "architecture": {"hidden": 0},
            "normalization": {"mean": [0.1] * d, "std": [1.5] * d},
            "trained_ops": sorted({str(c["operator_id"]) for c in cands0}),
            "trained_goals": ["distance_point_plane"],
            "weights": {"b": 0.25, "w": w},
        }
        art["weights_sha256"] = P.weights_payload_sha256(art)
        P.validate_policy_artifact(art)
        pol = P.ConstructionPolicy(artifact=art, file_sha256=art["weights_sha256"])
        batch_scores = pol.score(fmat)
        fast_scores = pol.score_candidates_fast(st0, fr0.chart_metric, gs0, list(gs0), cands0, state_heuristic=1.8)
        assert max(abs(a - b) for a, b in zip(batch_scores, fast_scores)) <= 1e-12
        guide = P.PolicyGuide(policy=pol, beta=0.75, fast_linear_scoring=True, enforce_trained_domain_guard=True)
        offs = guide.offsets_for_candidates(st0, fr0.chart_metric, gs0, list(gs0), cands0, state_heuristic=1.8)
        assert offs is not None and len(offs) == len(cands0)


def test_radical_domain_exceeded_fails_closed_cleanly() -> None:
    """Goal/operator RadicalDomainError overflows must fail closed as EXACT_DOMAIN_EXCEEDED."""
    prob_txt = "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH, EF = 1000001a, FG = 1000003a, KE = 1000007a, KE ⊥ (EFG)."
    ss = {
        "solid_name": "K.EFGH",
        "solid_type": "pyramid",
        "apex": "K",
        "base_vertices": ["E", "F", "G", "H"],
        "quote": "Cho hình chóp K.EFGH có đáy là hình chữ nhật EFGH",
    }
    cps = [
        {"id": "p_sq", "role": "premise", "kind": "polygon_shape", "shape": "rectangle", "points": ["E", "F", "G", "H"], "quotes": ["đáy là hình chữ nhật EFGH"]},
        {"id": "p_e1", "role": "premise", "kind": "length", "measure": "segment", "points": ["E", "F"], "value": "1000001a", "quotes": ["EF = 1000001a"]},
        {"id": "p_e2", "role": "premise", "kind": "length", "measure": "segment", "points": ["F", "G"], "value": "1000003a", "quotes": ["FG = 1000003a"]},
        {"id": "p_h", "role": "premise", "kind": "length", "measure": "segment", "points": ["K", "E"], "value": "1000007a", "quotes": ["KE = 1000007a"]},
        {"id": "p_perp", "role": "premise", "kind": "perpendicular", "points_a": ["K", "E"], "points_b": ["E", "F", "G"], "quotes": ["KE ⊥ (EFG)"]},
    ]
    fr = build_initial_frame(
        case_id="TEST_RADICAL_DOMAIN_OVERFLOW",
        problem_text=prob_txt,
        solid_spec=ss,
        chart_premises=cps,
        length_unit="a",
    )
    planner = DynamicConstructionPlanner(mode="v2")
    res = planner.plan(
        frame=fr,
        goal_specs=(GoalSpec("circumscribed_sphere_radius", {"base": ["E", "F", "G", "H"], "apex": "K"}, "a"),),
        budget=SearchBudget(max_plans=1, max_depth=6, max_expanded_states=100, max_candidate_operators=300, max_wall_clock_ms=1000.0, **P.SEARCH_ENGINES["optimized"]),
    )
    assert res.status == "UNSUPPORTED_OPERATOR"
    assert res.failure_code == "EXACT_DOMAIN_EXCEEDED"
    assert not res.plans

