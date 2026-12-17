# -*- coding: utf-8 -*-
"""CPSEQ Cycle 5 Acceptance Gates (Gates A-J), Fail-Closed Controls & Zero-Leak Checks."""
from __future__ import annotations

from fractions import Fraction
import hashlib

from scripts.eval_tools.legacy_paths import git_show_at
import json
from pathlib import Path
import subprocess

import pytest

from app.simulation.construction import (
    operators as OP,
    planner as PL,
    policy as P,
    presentation_adapter as PA,
    state as ST,
    verifier as VR,
)
from app.simulation.geometry import exact as E, metric as M, section as SEC

FROZEN_REL98_SHA256 = "efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580"
FROZEN_CPSEQ_PUBLICATION = "4be8c6ce27c31cb1b8d8611b63bbc19702e2c00f"
FORBIDDEN_PATH_TOKENS = (
    "C:\\" + "Users\\",
    "D:\\" + "Documents\\",
    "D:\\" + "tmp\\",
    "C:/" + "Users/",
    "D:/" + "Documents/",
    "D:/" + "tmp/",
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _publication_blob(path: Path) -> bytes:
    root = _repo_root()
    return git_show_at(root, FROZEN_CPSEQ_PUBLICATION, path.relative_to(root).as_posix())


def _run_dir() -> Path:
    return (
        _repo_root()
        / "tests/fixtures/geometry/runs/construction-planning-scientific-consolidation-efficiency-qualification"
    )


def _artifact(rdir: Path, rel: str) -> Path:
    """Run data stayed in tests/fixtures; the run's .py tools moved to backend/scripts/eval_tools (C176)."""
    p = rdir / rel
    if rel.endswith(".py") and not p.is_file():
        return _repo_root() / "backend/scripts/eval_tools/runs" / rdir.name / rel
    return p


def test_gate_a_public_contracts_and_frozen_model2_invariants() -> None:
    assert P.DEFAULT_SEARCH_ENGINE == "optimized"
    assert P.DEFAULT_MODEL2_POLICY_PROFILE == "v5_shipped"
    assert P.operator_contract_hash_v2() == "be5d09cbf387319c"
    lock_doc = json.loads((_repo_root() / "backend/cache_identity.lock.json").read_text(encoding="utf-8"))
    assert str(lock_doc["cache_version"]) == __import__("app.main", fromlist=["CACHE_VERSION"]).CACHE_VERSION
    rel98_path = _repo_root() / "backend" / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    assert rel98_path.is_file()
    digest = hashlib.sha256(rel98_path.read_bytes()).hexdigest()
    assert digest == FROZEN_REL98_SHA256


def test_gate_b_tampered_policy_and_invalid_engine_fail_closed(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    bad_art = tmp_path / "tampered_rel98.json"
    bad_art.write_text('{"schema_version":"bad"}', encoding="utf-8")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")
    monkeypatch.setenv("AXO_MODEL2_POLICY_PATH", str(bad_art))
    monkeypatch.setenv("AXO_MODEL2_POLICY_SHA256", "0" * 64)
    guide, reason = P.policy_guide_from_env()
    assert guide is None
    assert reason in (
        "CHECKSUM_MISMATCH",
        "INCOMPATIBLE_ARTIFACT_SCHEMA",
        "CORRUPTED_WEIGHTS",
        "MISSING_MODEL_ARTIFACT",
    )
    assert "nonexistent-cpseq-engine" not in P.SEARCH_ENGINES


def test_gate_c_cpseq_engines_opt_in_and_isolated() -> None:
    cp_w128 = P.SEARCH_ENGINES["optimized-s2-cpseq-stage-b-progress"]
    assert cp_w128["enable_strategy_aware_prereq_heuristic"] is True
    assert cp_w128["enable_multigoal_prereq_sharing"] is True
    assert cp_w128["preserve_multigoal_focus_across_plans"] is True
    assert cp_w128["enable_fast_target_resolution"] is True
    assert cp_w128["enable_fast_strategy_heuristic"] is True
    assert cp_w128["stage_b_progress_window"] == 128

    cp_now128 = P.SEARCH_ENGINES["optimized-s2-cpseq"]
    assert cp_now128["enable_fast_target_resolution"] is True
    assert cp_now128["enable_fast_strategy_heuristic"] is True
    assert "stage_b_progress_window" not in cp_now128

    # Legacy/default shipped optimized engine remains completely untouched
    shipped = P.SEARCH_ENGINES["optimized"]
    assert shipped.get("enable_fast_target_resolution", False) is False
    assert shipped.get("enable_fast_strategy_heuristic", False) is False


def test_gate_d_multigoal_cpseq_uncached_l0_l4_and_student_zero_leak(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    m = M.Metric(
        g=(
            (Fraction(1), Fraction(0), Fraction(0)),
            (Fraction(0), Fraction(1), Fraction(0)),
            (Fraction(0), Fraction(0), Fraction(1)),
        )
    )
    pts = {
        "S": E.Vec3(Fraction(0), Fraction(0), Fraction(13)),
        "A": E.Vec3(Fraction(0), Fraction(0), Fraction(0)),
        "B": E.Vec3(Fraction(5), Fraction(0), Fraction(0)),
        "C": E.Vec3(Fraction(5), Fraction(7), Fraction(0)),
        "D": E.Vec3(Fraction(0), Fraction(7), Fraction(0)),
    }
    poly = SEC.Polyhedron(
        vertices=(pts["S"], pts["A"], pts["B"], pts["C"], pts["D"]),
        faces=((1, 2, 3, 4), (0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 1)),
    )
    fr = ST.InitialGeometryFrame(
        case_id="CPSEQ_GATE_D_MG_PYR",
        problem_text="Chóp S.ABCD đáy chữ nhật AB=5a, BC=7a, SA=13a vuông đáy; tính d(A,(SBC)) và góc ((SBC),(ABC)).",
        length_unit="a",
        chart_metric=m,
        chart_metric_strs=(("1", "0", "0"), ("0", "1", "0"), ("0", "0", "1")),
        points=pts,
        lines={},
        segments={},
        planes={},
        polyhedron=poly,
        given_relations=(),
        source_fact_refs={},
        pending_constructions=(),
    )
    gs = (
        OP.GoalSpec("distance_point_plane", {"point": "A", "plane": ["S", "B", "C"]}, "a"),
        OP.GoalSpec("angle_plane_plane", {"plane1": ["S", "B", "C"], "plane2": ["A", "B", "C"]}, "a"),
    )
    monkeypatch.setenv("AXO_MODEL2_POLICY_PROFILE", "unified_rel98_consolidated")
    guide, reason = P.policy_guide_from_env()
    assert guide is not None and reason is None
    pl = PL.DynamicConstructionPlanner(mode="v2")
    bd = PL.SearchBudget(
        max_plans=3,
        max_depth=8,
        max_expanded_states=250,
        max_candidate_operators=600,
        max_wall_clock_ms=2500.0,
        **P.SEARCH_ENGINES["optimized-s2-cpseq-stage-b-progress"],
    )
    res = pl.plan(frame=fr, goal_specs=gs, budget=bd, policy_guide=guide)
    assert res.status == "GOAL_VERIFIED" and res.plans

    PA._BUNDLE_SCENE_CACHE.clear()
    bundle = PA.compile_multiplan_scene3d_bundle(fr, res.plans)
    assert bundle["multiplan_validation"]["valid"] is True
    assert bundle["multiplan_validation"]["answer_parity_verified"] is True

    safe = PA.project_student_facing_construction_bundle(bundle)
    gnodes = [n for n in res.plans[0].proof_graph.nodes if n.node_type == "GOAL"]
    ans_toks = tuple(
        str(n.geometry_context.get("answer")) for n in gnodes if n.geometry_context.get("answer") is not None
    )
    vp = PA.validate_projected_student_bundle(safe, target_answers=ans_toks, given_texts=(fr.problem_text,))
    assert vp["valid"] is True

    for pl_item, b_pl in zip(res.plans, bundle["plans"]):
        rep = VR.verify_full_proof_and_scene(
            pl_item.proof_graph, m, scene3d=b_pl["scene3d"], strict_node_replay=True, replay_cache=None
        )
        assert rep.passed is True


def test_gate_e_to_j_cpseq_artifacts_invariants_and_zero_path_leaks() -> None:
    rdir = _run_dir()
    pruned_prose_docs = {
        "PRIMARY_SOURCE_RELATED_WORK_AND_NOVELTY_ASSESSMENT.md",
        "PUBLICATION_EVIDENCE_PACKAGE.md",
        "FINAL_MASTER_REPORT.md",
        "SHA256SUMS.txt",
    }
    core_required = [
        "CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json",
        "PRIMARY_SOURCE_RELATED_WORK_AND_NOVELTY_ASSESSMENT.md",
        "STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json",
        "MULTIGOAL_CONSTRUCTION_INTELLIGENCE_REPORT.json",
        "MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json",
        "INDEPENDENT_METHOD_EQUIVALENCE_EVALUATION.json",
        "CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json",
        "FRESH_STRUCTURAL_CONFIRMATORY_EVALUATION.json",
        "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json",
        "manifests/CPSEQ_SOURCE_IDENTITIES.json",
        "manifests/CPSEQ_DATASET_EXPOSURE_MANIFEST.json",
        "manifests/CPSEQ_FRESH_CORPUS_MANIFEST.json",
        "manifests/CPSEQ_CANDIDATE_LOCK.json",
        "preregistered/CPSEQ_EVALUATION_PROTOCOL.json",
        "inputs/fresh_cpseq_method_equivalence_gold.json",
        "inputs/fresh_cpseq_structural_corpus.json",
    ]
    for rel in core_required:
        p = rdir / rel
        if rel in pruned_prose_docs and not p.is_file():
            txt = _publication_blob(p).decode("utf-8")
        else:
            assert p.is_file(), f"Missing CPSEQ artifact: {rel}"
            txt = p.read_text(encoding="utf-8")
        for tok in FORBIDDEN_PATH_TOKENS:
            assert tok not in txt, f"Path leak {tok} in {rel}"

    # Verify Cycle 1-4 core quantitative gates
    eff = json.loads((rdir / "STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json").read_text(encoding="utf-8"))
    assert eff["exact_search_and_method_parity_verified"] is True
    assert eff["exhaustive_heuristic_parity"]["bit_identical"] is True

    conf = json.loads((rdir / "FRESH_STRUCTURAL_CONFIRMATORY_EVALUATION.json").read_text(encoding="utf-8"))
    assert conf["all_arm_verification_and_zero_leak_gate"]["all_7_arms_uncached_l0_l4_clean"] is True
    assert conf["all_arm_verification_and_zero_leak_gate"]["all_7_arms_student_zero_leak_clean"] is True
    assert conf["h6_canonical_operator_sequence_invariance"]["invariant_100pct"] is True
    assert conf["h6_canonical_operator_sequence_invariance"]["exact_operator_lineage_and_work_matches"] == 56
    sel = conf["arm_summaries"]["CPSEQ_SELECTED"]
    assert sel["pos_solved"] == 50 and sel["pos_total"] == 50
    assert sel["pos_analytic_exact"] == 50
    assert sel["neg_fail_closed_refused"] == 6 and sel["neg_total"] == 6

    rt = json.loads((rdir / "MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json").read_text(encoding="utf-8"))
    assert rt["deadline_cancellation_recovery"]["recovery_verified"] is True

    # Cycle 5 publication artifacts check once consolidated (pruned .md prose/manifest verified via immutable git commit)
    cycle5_files = [
        "SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json",
        "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json",
        "PUBLICATION_EVIDENCE_PACKAGE.md",
        "FINAL_MASTER_REPORT.md",
        "run.json",
        "tools/reproduce_cpseq.py",
        "SHA256SUMS.txt",
    ]
    if (rdir / "FINAL_RESEARCH_CANDIDATE_AND_ADOPTION_DECISION.json").is_file():
        for rel in cycle5_files:
            p = _artifact(rdir, rel)
            if rel in pruned_prose_docs and not p.is_file():
                txt = _publication_blob(p).decode("utf-8")
            else:
                assert p.is_file(), f"Missing Cycle 5 deliverable: {rel}"
                txt = p.read_text(encoding="utf-8")
            for tok in FORBIDDEN_PATH_TOKENS:
                assert tok not in txt, f"Path leak {tok} in {rel}"
        manifest = rdir / "SHA256SUMS.txt"
        published_manifest = _publication_blob(manifest)
        if manifest.is_file():
            assert manifest.read_bytes().replace(b"\r\n", b"\n") == published_manifest
        sha_lines = [
            ln.strip()
            for ln in published_manifest.decode("utf-8").splitlines()
            if ln.strip()
        ]
        assert len(sha_lines) >= 20
        for ln in sha_lines:
            expected_hex, rel_path = ln.split("  ", 1)
            target = _artifact(rdir, rel_path)
            if target != rdir / rel_path:
                # Tool relocated to eval_tools (C176): the runnable copy carries the new data paths, so the published
                # artifact itself is verified from its immutable blob at the publication commit.
                assert target.is_file(), f"Relocated tool missing: {rel_path}"
                blob = _publication_blob(target)
                lf_hex = hashlib.sha256(blob).hexdigest()
                crlf_hex = hashlib.sha256(blob.replace(b"\n", b"\r\n")).hexdigest()
                assert expected_hex in (lf_hex, crlf_hex), f"SHA mismatch for {rel_path}"
                continue
            if target.is_file():
                actual = target.read_bytes()
                actual_hex = hashlib.sha256(actual).hexdigest()
                if actual_hex != expected_hex and target.suffix.lower() in {".json", ".md", ".py", ".txt"}:
                    orig = _publication_blob(target)
                    assert actual.replace(b"\r\n", b"\n") == orig, f"Publication content differs for {rel_path}"
                    actual_hex = hashlib.sha256(orig).hexdigest()
            else:
                assert rel_path in pruned_prose_docs, f"SHA256SUMS non-prose target missing: {rel_path}"
                blob = _publication_blob(target)
                lf_hex = hashlib.sha256(blob).hexdigest()
                crlf_hex = hashlib.sha256(blob.replace(b"\n", b"\r\n")).hexdigest()
                assert expected_hex in (lf_hex, crlf_hex), f"SHA mismatch for {rel_path}"
                continue
            assert actual_hex == expected_hex, f"SHA mismatch for {rel_path}"
