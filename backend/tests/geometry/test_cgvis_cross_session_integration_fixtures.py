# -*- coding: utf-8 -*-
"""CGVIS Cross-Session Geometry Validation & Integration Readiness Executable Fixtures Test Suite."""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app import main as M  # noqa: E402
from app import runtime_identity as RI  # noqa: E402
from app.ai.adapter4_route import run_typed_fact_next_v2_route  # noqa: E402
from app.simulation.construction import bridge as B, integration as INT, planner as PL, policy as P, presentation_adapter as PA  # noqa: E402
from app.simulation.construction.verifier import verify_full_proof_and_scene  # noqa: E402
from app.simulation.geometry_functions.construction_continuity import validate_construction_continuity  # noqa: E402
from app.simulation.geometry_functions import typed_fact_next as TFN  # noqa: E402
from tests.cache_policy import assert_cache_policy_at_least  # noqa: E402

CGVIS_DIR = ROOT / "tests" / "fixtures" / "geometry" / "runs" / "cross-session-geometry-validation-integration-support"
FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
CPSEQ_ENGINE = "optimized-s2-cpseq-stage-b-progress"
REL98_PROFILE = "unified_rel98_consolidated"


def _load_json(rel: str) -> dict:
    p = CGVIS_DIR / rel
    assert p.is_file(), f"Missing CGVIS artifact: {p}"
    return json.loads(p.read_text(encoding="utf-8"))


def _eval_http_audit(envelope: dict, target_answers: tuple[str, ...], given_texts: tuple[str, ...]) -> list[str]:
    hits: list[str] = []

    def _walk(node, path: str) -> None:
        if isinstance(node, list):
            for i, it in enumerate(node):
                _walk(it, f"{path}[{i}]")
        elif isinstance(node, dict):
            for k, v in node.items():
                if k in PA._PROHIBITED_STUDENT_ANSWER_KEYS and v not in (None, {}, []):
                    hits.append(f"prohibited_key:{path}.{k}")
                elif k == "solution_steps" and v:
                    hits.append(f"prohibited_solution:{path}.{k}")
                else:
                    _walk(v, f"{path}.{k}")

    _walk(envelope, "http")
    dc = envelope.get("dynamic_construction")
    if isinstance(dc, dict) and isinstance(dc.get("bundle"), dict):
        ba = PA.validate_projected_student_bundle(dc["bundle"], target_answers=target_answers, given_texts=given_texts)
        if not ba["valid"]:
            hits.extend(ba["structural_issues"] + ba["prohibited_keys_found"] + ba["leakage_violations"])
    return hits


def test_cgvis_frozen_ss2_baseline_invariants() -> None:
    lock = json.loads((BACKEND / "cache_identity.lock.json").read_text(encoding="utf-8"))
    assert str(lock["cache_version"]) == M.CACHE_VERSION
    assert_cache_policy_at_least("176")
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.SEARCH_ENGINES[CPSEQ_ENGINE]["stage_b_progress_window"] == 128

    rel98_path = BACKEND / str(P.MODEL2_POLICY_PROFILES[REL98_PROFILE]["default_path"])
    assert hashlib.sha256(rel98_path.read_bytes()).hexdigest() == FROZEN_REL98_SHA256
    rel98_obj = json.loads(rel98_path.read_text(encoding="utf-8"))
    assert len(rel98_obj["feature_names"]) == 98
    assert rel98_obj["weights_sha256"] == "3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca"


def test_cgvis_g1_rel98_effective_config_and_7_drift_detectors(monkeypatch: pytest.MonkeyPatch) -> None:
    fx = _load_json("fixtures/cgvis_integration_readiness_fixtures.json")
    g1 = fx["g1_effective_rel98_config"]
    assert g1["baseline_valid"] is True
    assert g1["drift_detectors_passed"] == 7
    assert g1["drift_detectors_total"] == 7
    assert all(d["detected"] for d in g1["drift_detectors"])

    # Live verification of critical traps: env unset falls back to wall_clock; optimized-s2-cpseq lacks W128
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", REL98_PROFILE)
    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", CPSEQ_ENGINE)
    guide, err = P.policy_guide_from_env()
    assert guide is not None and err is None
    assert guide.timeout_mode == "wall_clock"
    assert P.SEARCH_ENGINES["optimized-s2-cpseq"].get("stage_b_progress_window") is None

    # Live runtime_identity stability
    rt1 = RI.runtime_identity()
    rt2 = RI.runtime_identity()
    assert rt1["cache_version"] == M.CACHE_VERSION
    assert rt1["stable_capability_hash"] == rt2["stable_capability_hash"]


def test_cgvis_g2_student_http_10_leakage_surfaces_and_given_preservation() -> None:
    fx = _load_json("fixtures/cgvis_integration_readiness_fixtures.json")
    g2 = fx["g2_student_http_leakage_audit"]
    assert g2["circ_positive_bundles_reused"] == 6
    assert g2["circ_positive_all_valid"] is True
    assert g2["given_premise_preservation_passed"] is True
    assert g2["adversarial_surfaces_rejected"] == 10
    assert g2["adversarial_surfaces_total"] == 10
    assert g2["http_student_answer_disclosure_release_blocker"] == "OPEN"

    circ_s5 = json.loads(
        (ROOT / "tests/fixtures/geometry/runs/coordinated-integration-reliability-closure/cycle5/fixtures/student_http_projection_fixtures.json").read_text(encoding="utf-8")
    )
    sample_bundle = copy.deepcopy(circ_s5["positive_fixtures"][0]["student_bundle"])
    sample_given = circ_s5["positive_fixtures"][0]["problem_text"]

    # Safe baseline passes + given restatement (6a) passes
    safe_http = {"route_d": {"status": "SERVED", "scene3d": {"objects": []}}, "dynamic_construction": {"status": "ATTACHED", "bundle": sample_bundle}}
    assert _eval_http_audit(safe_http, ("a²√13",), (sample_given,)) == []

    given_bundle = copy.deepcopy(sample_bundle)
    given_bundle["plans"][0]["presentation_step_graph"]["steps"][0]["learner_text"] = "Xác định đáy có cạnh 6a đã cho."
    assert PA.validate_projected_student_bundle(given_bundle, target_answers=("6a",), given_texts=(sample_given,))["valid"] is True

    # Re-verify key adversarial mutations live
    bad_route_ans = copy.deepcopy(safe_http)
    bad_route_ans["route_d"]["answers"] = {"q1": "a²√13"}
    assert _eval_http_audit(bad_route_ans, ("a²√13",), (sample_given,))

    bad_parity = copy.deepcopy(safe_http)
    bad_parity["dynamic_construction"]["bundle"]["multiplan_validation"]["answer_parity_verified"] = False
    assert _eval_http_audit(bad_parity, ("a²√13",), (sample_given,))


def test_cgvis_g3_cache_isolation_contracts(monkeypatch: pytest.MonkeyPatch) -> None:
    fx = _load_json("fixtures/cgvis_integration_readiness_fixtures.json")
    assert fx["g3_cache_isolation_contracts"]["contracts_passed"] == 8

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "off")
    pol_off = M._effective_route_d_cache_policy()
    assert pol_off == f"{M.CACHE_VERSION}:route-d"
    assert INT.dynamic_cache_policy_suffix() == ""

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "shadow")
    assert M._effective_route_d_cache_policy() == f"{M.CACHE_VERSION}:route-d"

    monkeypatch.setenv("AXO_DYNAMIC_CONSTRUCTION_MODE", "experimental")
    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", CPSEQ_ENGINE)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", REL98_PROFILE)
    pol_rel98 = M._effective_route_d_cache_policy()
    assert pol_rel98.startswith(f"{M.CACHE_VERSION}:route-d:dyn:") and pol_rel98 != pol_off

    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", "optimized")
    assert M._effective_route_d_cache_policy() != pol_rel98

    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", CPSEQ_ENGINE)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "v5_shipped")
    assert M._effective_route_d_cache_policy() != pol_rel98

    assert M._dynamic_construction_deferred({"envelope": {"dynamic_construction": {"status": "DEFERRED"}}}) is True
    assert M._dynamic_construction_deferred({"envelope": {"dynamic_construction": {"status": "ATTACHED"}}}) is False


def test_cgvis_g4_and_23_verified_reference_records_live(monkeypatch: pytest.MonkeyPatch) -> None:
    manifest = _load_json("GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json")
    assert manifest["total_training_eligible_records"] == 23
    assert manifest["strict_leakage_policy"]["raw_holdout_texts_exported"] == 0
    buckets = manifest["five_bucket_classification_counts"]
    assert buckets["MODEL1_TRAINING_ELIGIBLE"]["count"] == 23
    assert len(buckets["EVALUATION_PROTECTED"]["holdout69_digest_only"]) == 69

    pkg = _load_json("fixtures/cgvis_verified_geometry_reference_package.json")
    assert pkg["total_records"] == 23
    assert pkg["positive_records_count"] == 19
    assert pkg["negative_records_count"] == 4

    monkeypatch.setenv("AXO_CONSTRUCTION_SEARCH_ENGINE", CPSEQ_ENGINE)
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", REL98_PROFILE)
    monkeypatch.delenv("AXO_MODEL2_POLICY_PATH", raising=False)
    monkeypatch.delenv("AXO_MODEL2_POLICY_SHA256", raising=False)
    g_obj, g_err = P.policy_guide_from_env()
    assert g_obj is not None and g_err is None
    g_obj.timeout_mode = "work_units"
    g_obj.max_call_work_units = 4096

    planner = PL.DynamicConstructionPlanner(mode="v2")
    bd = PL.SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES[CPSEQ_ENGINE],
    )

    for rec in pkg["records"]:
        can = rec["canonical_typed_fact_next_v2"]
        txt = rec["problem_text"]
        assert rec["overlap_audit"]["clean_zero_overlap"] is True
        TFN.parse_typed_fact_next_v2(can)
        l3 = run_typed_fact_next_v2_route(can)
        assert l3.status == rec["expected_status"]

        if rec["expected_status"] == "SERVED":
            br = B.bridge_verified_facts_to_construction_input(case_id=rec["case_id"], problem_text=txt, raw_facts_payload=can)
            assert br.accepted and br.frame is not None
            pr = planner.plan(frame=br.frame, goal_specs=br.goal_specs, budget=bd, policy_guide=g_obj)
            assert pr.status == "GOAL_VERIFIED" and len(pr.plans) >= 1
            pl0 = pr.plans[0]
            sc0 = PA.compile_proof_graph_to_scene3d(br.frame, pl0.proof_graph, pl0.presentation_graph)
            vr = verify_full_proof_and_scene(pl0.proof_graph, br.frame.chart_metric, scene3d=sc0, strict_node_replay=True)
            assert vr.passed, vr.failure_code
            assert validate_construction_continuity(sc0) == []
            bundle = PA.compile_multiplan_scene3d_bundle(br.frame, pr.plans)
            safe = PA.project_student_facing_construction_bundle(bundle)
            sa = PA.validate_projected_student_bundle(safe, target_answers=dict(pl0.answers or {}), given_texts=(txt,))
            assert sa["valid"] is True
        else:
            assert l3.code in rec["expected_refusal_codes"]
