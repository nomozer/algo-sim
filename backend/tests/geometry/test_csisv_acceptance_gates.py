# -*- coding: utf-8 -*-
"""Cycle 5 Acceptance Gates (Gates A-I) & Negative Fault Injections for CSISV."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from app.simulation.construction import operators as OP, planner as PL, policy as P, presentation_adapter as PA, state as ST, verifier as VR
from app.simulation.geometry import exact as E, metric as M, section as SEC
from fractions import Fraction


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _run_dir() -> Path:
    return _repo_root() / "tests/fixtures/geometry/runs/construction-strategy-intelligence-scientific-validation"


def test_gate_a_public_contracts_and_handoff_invariants() -> None:
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    lock_doc = json.loads((_repo_root() / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))
    assert str(lock_doc["cache_version"]) == __import__("app.main", fromlist=["CACHE_VERSION"]).CACHE_VERSION
    rel98_path = _repo_root() / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    assert rel98_path.is_file()


def test_gate_b_tampered_policy_and_invalid_engine_fail_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    bad_art = tmp_path / "tampered_rel98.json"
    bad_art.write_text('{"schema_version":"bad"}', encoding="utf-8")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(bad_art))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "0" * 64)
    guide, reason = P.policy_guide_from_env()
    assert guide is None
    assert reason in ("CHECKSUM_MISMATCH", "INCOMPATIBLE_ARTIFACT_SCHEMA", "CORRUPTED_WEIGHTS", "MISSING_MODEL_ARTIFACT")

    # Missing unknown engine in SEARCH_ENGINES must not silently alias to legacy
    assert "nonexistent-csisv-engine" not in P.SEARCH_ENGINES


def test_gate_c_strategy_aware_engine_opt_in_isolated_from_historical() -> None:
    # Strategy-aware engines are strictly opt-in research profiles
    assert not P.SEARCH_ENGINES["optimized-s2-deep-prereq-certified-stage-b-progress"].get("enable_strategy_aware_prereq_heuristic", False)
    assert P.SEARCH_ENGINES["optimized-s2-strategy-aware-stage-b-progress"]["enable_strategy_aware_prereq_heuristic"] is True
    assert P.SEARCH_ENGINES["optimized-s2-strategy-aware-novelty-stage-b-progress"]["enable_method_novelty_continuation"] is True
    assert P.SEARCH_ENGINES["optimized-s2-ucs"]["disable_heuristic"] is True


def test_gate_d_student_projection_zero_leak_and_uncached_replay() -> None:
    m = M.Metric(g=((Fraction(1), Fraction(0), Fraction(0)), (Fraction(0), Fraction(1), Fraction(0)), (Fraction(0), Fraction(0), Fraction(1))))
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(12)), "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(5), Fraction(0), Fraction(0)), "C": E.Vec3(Fraction(5), Fraction(7), Fraction(0)), "D": E.Vec3(Fraction(0), Fraction(7), Fraction(0)),
    }
    poly = SEC.Polyhedron(vertices=(pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]), faces=((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)))
    fr = ST.InitialGeometryFrame(
        case_id="CSISV_GATE_D_PYR",
        problem_text="Chóp S.ABCD đáy chữ nhật AB=5a, BC=7a, SA=12a vuông đáy; tính d(A,(SBC)).",
        length_unit="a", chart_metric=m, chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts, lines={}, segments={}, planes={}, polyhedron=poly, given_relations=(), source_fact_refs={},
        pending_constructions=(),
    )
    gs = (OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),)
    pl = PL.DynamicConstructionPlanner(mode="v2")
    bd = PL.SearchBudget(max_plans=3, max_depth=8, max_expanded_states=150, max_candidate_operators=400, **P.SEARCH_ENGINES["optimized-s2-strategy-aware-stage-b-progress"])
    res = pl.plan(frame=fr, goal_specs=gs, budget=bd)
    assert res.status == "GOAL_VERIFIED"
    assert res.plans[0].answer == "60a/13"
    bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
    assert bundle["multiplan_validation"]["valid"] and bundle["multiplan_validation"]["answer_parity_verified"]
    safe = PA.project_student_facing_construction_bundle(bundle)
    vp = PA.validate_projected_student_bundle(safe, target_answers=("60a/13",), given_texts=(fr.problem_text,))
    assert vp["valid"]
    rep = VR.verify_full_proof_and_scene(res.plans[0].proof_graph, m, scene3d=bundle["plans"][0]["scene3d"], strict_node_replay=True, replay_cache=None)
    assert rep.passed


def test_gate_e_to_i_csisv_reports_and_zero_path_leaks_when_present() -> None:
    rdir = _run_dir()
    required = [
        "BASELINE_AND_INTEGRATION_HANDOFF_PRESERVATION.json",
        "SCIENTIFIC_EVIDENCE_RECONCILIATION.json",
        "preregistered/CSISV_EVALUATION_PROTOCOL.json",
        "M0_CONSTRUCTION_STRATEGY_INTELLIGENCE_REPORT.json",
        "STRUCTURAL_DATA_PROVENANCE_AND_SPLIT_AUDIT.json",
        "MODEL2_LEARNING_CAPABILITY_AND_SELECTION_REPORT.json",
        "EDUCATIONAL_CONSTRUCTION_STRATEGY_QUALITY_REPORT.json",
        "COMPARATIVE_ALGORITHM_AND_ABLATION_RESULTS.json",
        "manifests/CSISV_CANDIDATE_LOCK.json",
        "manifests/CSISV_FRESH_CORPUS_MANIFEST.json",
        "FRESH_STRUCTURAL_GENERALIZATION_EVALUATION.json",
        "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json",
        "SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json",
        "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json",
        "run.json",
    ]
    bad_tokens = ("C:\\Users\\", "D:\\Documents\\", "D:\\tmp\\")
    for rel in required:
        p = rdir / rel
        if p.name in (
            "SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json",
            "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json",
            "run.json",
        ) and not (rdir / "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json").is_file():
            # Allow intermediate runs prior to Cycle 5 consolidation; once Cycle 5 emits final decision all must exist
            continue
        assert p.is_file(), f"Missing artifact: {rel}"
        txt = p.read_text(encoding="utf-8")
        for tok in bad_tokens:
            assert tok not in txt, f"Path leak {tok} in {rel}"
